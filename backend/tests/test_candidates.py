import asyncio
import uuid
from datetime import datetime

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

UNKNOWN = "00000000-0000-0000-0000-000000000000"


def ts(value: str) -> datetime:
    return datetime.fromisoformat(value)


@pytest.fixture
async def listing(client, auth):
    r = await client.post("/seen", headers=auth, json={"url": "https://e.test/deal", "address": "1 High St"})
    return r.json()


async def new_listing(client, auth, n):
    return (await client.post("/seen", headers=auth, json={"url": f"https://e.test/{n}"})).json()


async def create(client, auth, **fields):
    r = await client.post("/candidates", headers=auth, json=fields)
    assert r.status_code == 200, r.text
    return r.json()


async def test_create(client, auth, listing):
    body = await create(client, auth, seen_listing_id=listing["id"], property_type="commercial", scout_name="grok-1")
    uuid.UUID(body["id"])
    assert body["status"] == "new"
    assert body["property_type"] == "commercial"
    assert body["analysis"] is None
    assert body["listing"]["id"] == listing["id"]
    assert body["listing"]["url"] == "https://e.test/deal"


async def test_duplicate_create_is_409(client, auth, listing):
    await create(client, auth, seen_listing_id=listing["id"])
    r = await client.post("/candidates", headers=auth, json={"seen_listing_id": listing["id"]})
    assert r.status_code == 409
    assert r.json() == {"detail": "Candidate already exists for this listing"}


async def test_unknown_listing_is_404(client, auth):
    r = await client.post("/candidates", headers=auth, json={"seen_listing_id": 999999})
    assert r.status_code == 404
    assert r.json() == {"detail": "Seen listing not found"}


async def test_concurrent_creates_yield_one_candidate(client, auth, listing):
    payload = {"seen_listing_id": listing["id"]}
    results = await asyncio.gather(
        client.post("/candidates", headers=auth, json=payload),
        client.post("/candidates", headers=auth, json=payload),
    )
    assert sorted(r.status_code for r in results) == [200, 409]
    assert len((await client.get("/candidates", headers=auth)).json()) == 1


async def test_race_past_the_precheck_is_409(client, auth, listing, monkeypatch):
    # Hold both requests at commit so each passes the duplicate pre-check first,
    # forcing the unique constraint (IntegrityError) path rather than the pre-check.
    barrier = asyncio.Barrier(2)
    original_commit = AsyncSession.commit

    async def commit_together(self):
        async with asyncio.timeout(5):
            await barrier.wait()
        return await original_commit(self)

    monkeypatch.setattr(AsyncSession, "commit", commit_together)
    payload = {"seen_listing_id": listing["id"]}
    results = await asyncio.gather(
        client.post("/candidates", headers=auth, json=payload),
        client.post("/candidates", headers=auth, json=payload),
    )
    monkeypatch.undo()

    assert sorted(r.status_code for r in results) == [200, 409]
    assert [r.json() for r in results if r.status_code == 409] == [{"detail": "Candidate already exists for this listing"}]
    assert len((await client.get("/candidates", headers=auth)).json()) == 1


async def test_get(client, auth, listing):
    created = await create(client, auth, seen_listing_id=listing["id"])
    r = await client.get(f"/candidates/{created['id']}", headers=auth)
    assert r.status_code == 200
    assert r.json()["listing"]["address"] == "1 High St"


async def test_get_unknown_and_malformed(client, auth):
    assert (await client.get(f"/candidates/{UNKNOWN}", headers=auth)).status_code == 404
    assert (await client.get("/candidates/not-a-uuid", headers=auth)).status_code == 422


async def test_list_filters_and_orders_oldest_first(client, auth):
    a = await create(client, auth, seen_listing_id=(await new_listing(client, auth, 1))["id"], property_type="commercial")
    b = await create(client, auth, seen_listing_id=(await new_listing(client, auth, 2))["id"], property_type="residential")
    c = await create(client, auth, seen_listing_id=(await new_listing(client, auth, 3))["id"], property_type="commercial")
    await client.patch(f"/candidates/{c['id']}", headers=auth, json={"status": "approved"})

    async def ids(**params):
        r = await client.get("/candidates", headers=auth, params=params)
        assert r.status_code == 200
        return [row["id"] for row in r.json()]

    assert await ids() == [a["id"], b["id"], c["id"]]
    assert await ids(property_type="commercial") == [a["id"], c["id"]]
    assert await ids(status="new") == [a["id"], b["id"]]
    assert await ids(status="approved", property_type="commercial") == [c["id"]]
    assert await ids(limit=1, offset=1) == [b["id"]]


async def test_write_analysis(client, auth, listing):
    created = await create(client, auth, seen_listing_id=listing["id"])
    r = await client.put(
        f"/candidates/{created['id']}/analysis",
        headers=auth,
        json={"analysis": {"gdv": 450000, "score": 7}, "analysis_summary": "Strong", "analyst_name": "analyst-1"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["analysis"] == {"gdv": 450000, "score": 7}
    assert body["analysis_summary"] == "Strong"
    assert body["analyst_name"] == "analyst-1"
    assert body["analysed_at"] is not None
    assert body["status"] == "new"


async def test_second_analysis_replaces_the_first(client, auth, listing):
    created = await create(client, auth, seen_listing_id=listing["id"])
    url = f"/candidates/{created['id']}/analysis"
    await client.put(url, headers=auth, json={"analysis": {"score": 7}, "analysis_summary": "x", "analyst_name": "a"})
    body = (await client.put(url, headers=auth, json={"analysis": {"score": 3}})).json()
    assert body["analysis"] == {"score": 3}
    assert body["analysis_summary"] is None
    assert body["analyst_name"] is None


async def test_patch_changes_only_given_fields(client, auth, listing):
    created = await create(client, auth, seen_listing_id=listing["id"], property_type="land", notes="keep")
    r = await client.patch(f"/candidates/{created['id']}", headers=auth, json={"status": "approved"})
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "approved"
    assert body["property_type"] == "land"
    assert body["notes"] == "keep"
    assert ts(body["updated_at"]) > ts(created["updated_at"])


async def test_unknown_id_is_404_everywhere(client, auth):
    assert (await client.put(f"/candidates/{UNKNOWN}/analysis", headers=auth, json={"analysis": {}})).status_code == 404
    assert (await client.patch(f"/candidates/{UNKNOWN}", headers=auth, json={"status": "x"})).status_code == 404


@pytest.mark.parametrize("field,length", [("property_type", 51), ("status", 51), ("scout_name", 101)])
async def test_create_rejects_overlong_fields(client, auth, listing, field, length):
    r = await client.post("/candidates", headers=auth, json={"seen_listing_id": listing["id"], field: "x" * length})
    assert r.status_code == 422


async def test_create_accepts_fields_at_max_length(client, auth, listing):
    await create(client, auth, seen_listing_id=listing["id"], property_type="x" * 50, status="y" * 50, scout_name="z" * 100)


@pytest.mark.parametrize("payload", [{"status": None}, {"status": "x" * 51}, {"property_type": "x" * 51}])
async def test_patch_rejects_invalid_values(client, auth, listing, payload):
    created = await create(client, auth, seen_listing_id=listing["id"])
    r = await client.patch(f"/candidates/{created['id']}", headers=auth, json=payload)
    assert r.status_code == 422


async def test_analysis_rejects_overlong_analyst_name(client, auth, listing):
    created = await create(client, auth, seen_listing_id=listing["id"])
    r = await client.put(f"/candidates/{created['id']}/analysis", headers=auth, json={"analysis": {}, "analyst_name": "x" * 101})
    assert r.status_code == 422


@pytest.mark.parametrize("params", [{"limit": 0}, {"limit": 1001}, {"offset": -1}])
async def test_list_rejects_bad_paging(client, auth, params):
    assert (await client.get("/candidates", headers=auth, params=params)).status_code == 422
