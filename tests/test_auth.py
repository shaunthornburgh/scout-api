import pytest

PROTECTED = ["/outcodes", "/sources", "/seen", "/candidates"]


@pytest.mark.parametrize("path", PROTECTED)
async def test_wrong_key_is_rejected(client, path):
    r = await client.get(path, headers={"X-API-Key": "wrong"})
    assert r.status_code == 401
    assert r.json() == {"detail": "Invalid API key"}


@pytest.mark.parametrize("path", PROTECTED)
async def test_missing_key_is_rejected(client, path):
    # Current behaviour: the required header fails validation (422) before the key check (401).
    r = await client.get(path)
    assert r.status_code == 422
    assert r.json()["detail"][0]["loc"] == ["header", "X-API-Key"]


@pytest.mark.parametrize("path", PROTECTED)
async def test_correct_key_is_accepted(client, auth, path):
    r = await client.get(path, headers=auth)
    assert r.status_code == 200


async def test_health_needs_no_key(client):
    assert (await client.get("/health")).status_code == 200
