import pytest
from app.core.security import create_access_token

@pytest.fixture
def officer_token():
    return create_access_token(subject="2", role="OFFICER")

@pytest.fixture
def admin_token():
    return create_access_token(subject="1", role="ADMIN")

def test_root_endpoint(client):
    res = client.get("/")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "OPERATIONAL"
    assert "hard_boundary" in data

def test_list_applications(client, officer_token):
    headers = {"Authorization": f"Bearer {officer_token}"}
    res = client.get("/api/v1/applications/", headers=headers)
    assert res.status_code == 200
    apps = res.json()
    assert isinstance(apps, list)
    assert len(apps) > 0
    first_app = apps[0]
    assert "application_number" in first_app
    assert "company" in first_app

def test_kb_sources(client, officer_token):
    headers = {"Authorization": f"Bearer {officer_token}"}
    res = client.get("/api/v1/kb/sources", headers=headers)
    assert res.status_code == 200
    sources = res.json()
    assert isinstance(sources, list)
    assert len(sources) > 0
    assert "title" in sources[0]

def test_admin_health(client, admin_token):
    headers = {"Authorization": f"Bearer {admin_token}"}
    res = client.get("/api/v1/admin/health", headers=headers)
    assert res.status_code == 200
    health = res.json()
    assert health["status"] in ["HEALTHY", "DEGRADED"]
    assert "services" in health

def test_admin_metrics(client, admin_token):
    headers = {"Authorization": f"Bearer {admin_token}"}
    res = client.get("/api/v1/admin/metrics", headers=headers)
    assert res.status_code == 200
    metrics = res.json()
    assert "total_applications" in metrics
    assert "average_verification_latency_ms" in metrics
