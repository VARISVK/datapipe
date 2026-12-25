import pytest
from fastapi.testclient import TestClient

import api_server
from config.api_settings import APISettings

KEY = "test-key-not-a-real-secret"
DATA_PATHS = ["/stats", "/orderbook", "/trades"]


@pytest.fixture
def client(database, monkeypatch):
    monkeypatch.setattr(APISettings, "API_KEY", KEY)
    api_server.limiter.reset()
    return TestClient(api_server.app)


@pytest.mark.parametrize("path", DATA_PATHS)
def test_data_endpoints_require_the_key(client, path):
    assert client.get(path).status_code == 401
    assert client.get(path, headers={"X-API-Key": "wrong"}).status_code == 401
    assert client.get(path, headers={"X-API-Key": KEY}).status_code == 200


def test_endpoints_stay_open_without_a_configured_key(client, monkeypatch):
    monkeypatch.setattr(APISettings, "API_KEY", None)
    assert client.get("/trades").status_code == 200


def test_failed_key_attempts_are_rate_limited(client):
    statuses = [client.get("/stats").status_code for _ in range(8)]
    assert 429 in statuses


def test_cross_origin_access_is_not_allowed_by_default(client):
    response = client.get("/", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in response.headers


def test_errors_do_not_leak_internals(client, monkeypatch):
    def fail():
        raise RuntimeError("/secret/path/db")

    monkeypatch.setattr(api_server, "get_db_connection", fail)
    response = client.get("/trades", headers={"X-API-Key": KEY})
    assert response.status_code == 500
    assert "secret" not in response.text
