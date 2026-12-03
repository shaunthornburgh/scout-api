import pytest

from tests.conftest import assert_test_database


async def test_health(client):
    r = await client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "service": "scout-api"}


@pytest.mark.parametrize("url", [
    "postgresql+asyncpg://scout:scout@db:5432/scout",
    "postgresql+asyncpg://u:p@prod.example:5432/scout_testing",
])
def test_guard_rejects_non_test_database(url):
    with pytest.raises(RuntimeError, match="must end in '_test'"):
        assert_test_database(url)
