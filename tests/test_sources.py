async def create(client, auth, **fields):
    r = await client.post("/sources", headers=auth, json=fields)
    assert r.status_code == 200, r.text
    return r.json()


async def names(client, auth, **params):
    r = await client.get("/sources", headers=auth, params=params)
    assert r.status_code == 200
    return [row["name"] for row in r.json()]


async def test_create_uses_defaults(client, auth):
    body = await create(client, auth, name="NovaLoca", type="portal")
    assert body["priority"] == 3
    assert body["active"] is True


async def test_list_orders_by_priority_then_name(client, auth):
    await create(client, auth, name="Zoopla", type="portal", priority=2)
    await create(client, auth, name="LoopNet", type="portal", priority=1)
    await create(client, auth, name="Auction House", type="auction", priority=2)
    assert await names(client, auth) == ["LoopNet", "Auction House", "Zoopla"]


async def test_list_filters(client, auth):
    await create(client, auth, name="NovaLoca", type="portal", category="Commercial portal")
    await create(client, auth, name="AuctionRadar", type="auction", category="Aggregator")
    await create(client, auth, name="RSM", type="receiver", category="IP property list", active=False)

    assert await names(client, auth, type="auction") == ["AuctionRadar"]
    assert await names(client, auth, category="Commercial portal") == ["NovaLoca"]
    assert await names(client, auth, active="false") == ["RSM"]
    assert sorted(await names(client, auth, active="true")) == ["AuctionRadar", "NovaLoca"]


async def test_get_and_patch(client, auth):
    created = await create(client, auth, name="Kroll", type="receiver")
    assert (await client.get(f"/sources/{created['id']}", headers=auth)).json()["name"] == "Kroll"

    body = (await client.patch(f"/sources/{created['id']}", headers=auth, json={"priority": 1})).json()
    assert body["priority"] == 1
    assert body["type"] == "receiver"


async def test_unknown_id_is_404(client, auth):
    assert (await client.get("/sources/999999", headers=auth)).status_code == 404
    assert (await client.patch("/sources/999999", headers=auth, json={"priority": 1})).status_code == 404
