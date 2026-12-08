from app.client import build_client


def test_build_client_sets_tenant():
    c = build_client("A")
    assert c["config"]["headers"]["X-Tenant"] == "A"
    assert c["config"]["headers"]["User-Agent"] == "app/1.0"
