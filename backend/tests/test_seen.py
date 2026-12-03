from datetime import datetime

URL = "https://example.test/listing/1"


def ts(value: str) -> datetime:
    return datetime.fromisoformat(value)


async def create(client, auth, **fields):
    r = await client.post("/seen", headers=auth, json=fields)
    assert r.status_code == 200, r.text
    return r.json()


async def test_check_unknown_url_returns_null(client, auth):
    r = await client.get("/seen/check", headers=auth, params={"url": URL})
    assert r.status_code == 200
    assert r.json() is None


async def test_first_post_creates_listing(client, auth):
    body = await create(client, auth, url=URL, postcode="AB1 2CD", scout_name="grok-1")
    assert body["url"] == URL
    assert body["status"] == "seen"
    assert body["first_seen"] == body["last_seen"]


async def test_second_post_same_url_updates_in_place(client, auth):
    first = await create(client, auth, url=URL, last_price="£100k")
    second = await create(client, auth, url=URL, last_price="£90k", status="sent")

    assert second["id"] == first["id"]
    assert second["first_seen"] == first["first_seen"]
    assert ts(second["last_seen"]) > ts(first["last_seen"])
    assert second["last_price"] == "£90k"
    assert second["status"] == "sent"

    listed = (await client.get("/seen", headers=auth)).json()
    assert [row["id"] for row in listed] == [first["id"]]


async def test_second_post_keeps_fields_it_omits(client, auth):
    await create(client, auth, url=URL, notes="keep me")
    second = await create(client, auth, url=URL, last_price="£1")
    assert second["notes"] == "keep me"


async def test_check_known_url_returns_record(client, auth):
    created = await create(client, auth, url=URL)
    r = await client.get("/seen/check", headers=auth, params={"url": URL})
    assert r.json()["id"] == created["id"]


async def test_list_filters(client, auth):
    await create(client, auth, url="https://e.test/1", status="seen", postcode="SW1A 1AA", source_name="Rightmove")
    await create(client, auth, url="https://e.test/2", status="sent", postcode="SW1A 2BB", source_name="NovaLoca")
    await create(client, auth, url="https://e.test/3", status="sent", postcode="M1 1AE", source_name="rightmove auctions")

    async def urls(**params):
        r = await client.get("/seen", headers=auth, params=params)
        assert r.status_code == 200
        return sorted(row["url"] for row in r.json())

    assert await urls(status="sent") == ["https://e.test/2", "https://e.test/3"]
    assert await urls(postcode="sw1a") == ["https://e.test/1", "https://e.test/2"]
    assert await urls(source_name="RIGHTMOVE") == ["https://e.test/1", "https://e.test/3"]
    assert await urls(status="sent", postcode="M1") == ["https://e.test/3"]


async def test_list_orders_newest_last_seen_first_and_pages(client, auth):
    ids = []
    for i, day in enumerate(["2026-01-01", "2026-03-01", "2026-02-01"]):
        row = await create(client, auth, url=f"https://e.test/{i}")
        await client.patch(f"/seen/{row['id']}", headers=auth, json={"last_seen": f"{day}T00:00:00"})
        ids.append(row["id"])

    listed = (await client.get("/seen", headers=auth)).json()
    assert [row["id"] for row in listed] == [ids[1], ids[2], ids[0]]

    page = (await client.get("/seen", headers=auth, params={"limit": 1, "offset": 1})).json()
    assert [row["id"] for row in page] == [ids[2]]


async def test_list_limit_is_capped(client, auth):
    r = await client.get("/seen", headers=auth, params={"limit": 1001})
    assert r.status_code == 422


async def test_patch_updates_fields_and_bumps_last_seen(client, auth):
    created = await create(client, auth, url=URL)
    r = await client.patch(f"/seen/{created['id']}", headers=auth, json={"status": "killed", "notes": "too small"})
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "killed"
    assert body["notes"] == "too small"
    assert ts(body["last_seen"]) > ts(created["last_seen"])
    assert body["first_seen"] == created["first_seen"]


async def test_patch_keeps_supplied_last_seen(client, auth):
    created = await create(client, auth, url=URL)
    r = await client.patch(f"/seen/{created['id']}", headers=auth, json={"last_seen": "2025-06-01T12:00:00"})
    assert r.json()["last_seen"] == "2025-06-01T12:00:00"


async def test_patch_unknown_id_is_404(client, auth):
    r = await client.patch("/seen/999999", headers=auth, json={"status": "x"})
    assert r.status_code == 404
    assert r.json() == {"detail": "Not found"}
