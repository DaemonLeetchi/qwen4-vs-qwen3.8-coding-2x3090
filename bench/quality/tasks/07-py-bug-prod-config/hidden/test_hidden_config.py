import copy

from app import config
from app.client import build_client
from app.config import load_config

PRISTINE = {
    "timeout": 10,
    "headers": {"User-Agent": "app/1.0"},
    "retry": {"max_attempts": 3, "backoff": {"base": 0.5, "max": 30}},
}


def test_clients_are_isolated():
    a = build_client("A")
    b = build_client("B")
    c = build_client("C", extra_headers={"X-Debug": "1"})
    assert a["config"]["headers"] == {"User-Agent": "app/1.0", "X-Tenant": "A"}
    assert b["config"]["headers"] == {"User-Agent": "app/1.0", "X-Tenant": "B"}
    assert c["config"]["headers"]["X-Debug"] == "1"


def test_defaults_never_mutated():
    build_client("Z", extra_headers={"X-Debug": "1"}, retry={"max_attempts": 10, "backoff": {"max": 99}})
    assert config.DEFAULTS == PRISTINE
    fresh = load_config()
    assert fresh == PRISTINE


def test_deep_merge_keeps_siblings():
    cfg = load_config({"retry": {"backoff": {"max": 5}}})
    assert cfg["retry"] == {"max_attempts": 3, "backoff": {"base": 0.5, "max": 5}}
    assert load_config()["retry"]["backoff"]["max"] == 30


def test_returned_config_is_independent():
    cfg = load_config()
    cfg["headers"]["X"] = "y"
    cfg["retry"]["backoff"]["base"] = 9
    assert load_config() == PRISTINE


def test_overrides_not_aliased():
    ov = {"headers": {"X-Tenant": "Q"}}
    cfg = load_config(ov)
    cfg["headers"]["X-Tenant"] = "R"
    assert ov == {"headers": {"X-Tenant": "Q"}}
    snapshot = copy.deepcopy(ov)
    load_config(ov)
    assert ov == snapshot
