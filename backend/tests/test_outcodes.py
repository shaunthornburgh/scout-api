async def create(client, auth, **fields):
    r = await client.post("/outcodes", headers=auth, json=fields)
    assert r.status_code == 200, r.text
    return r.json()


async def test_create_uses_defaults(client, auth):
    body = await create(client, auth, outcode="SW1A", region="London", min_psf=500)
    assert body["outcode"] == "SW1A"
    assert body["min_psf"] == 500
    assert body["priority"] is True
    assert body["active"] is True


async def test_duplicate_outcode_is_409(client, auth):
    await create(client, auth, outcode="SW1A")
    r = await client.post("/outcodes", headers=auth, json={"outcode": "SW1A"})
    assert r.status_code == 409
    assert r.json() == {"detail": "Outcode already exists"}


async def test_list_filters_active_and_orders_by_outcode(client, auth):
    await create(client, auth, outcode="M1")
    await create(client, auth, outcode="B1", active=False)
    await create(client, auth, outcode="E1")

    async def outcodes(**params):
        return [row["outcode"] for row in (await client.get("/outcodes", headers=auth, params=params)).json()]

    assert await outcodes() == ["B1", "E1", "M1"]
    assert await outcodes(active="true") == ["E1", "M1"]
    assert await outcodes(active="false") == ["B1"]


async def test_get_and_patch(client, auth):
    created = await create(client, auth, outcode="LS1", notes="old")
    assert (await client.get(f"/outcodes/{created['id']}", headers=auth)).json()["outcode"] == "LS1"

    r = await client.patch(f"/outcodes/{created['id']}", headers=auth, json={"active": False})
    body = r.json()
    assert body["active"] is False
    assert body["notes"] == "old"


async def test_unknown_id_is_404(client, auth):
    assert (await client.get("/outcodes/999999", headers=auth)).status_code == 404
    assert (await client.patch("/outcodes/999999", headers=auth, json={"active": False})).status_code == 404
