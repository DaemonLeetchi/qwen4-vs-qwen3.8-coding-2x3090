import sqlite3

import pytest

from repo import UserRepo


@pytest.fixture
def repo():
    r = UserRepo(sqlite3.connect(":memory:"))
    r.add("Alice", "alice@ex.fr", "2025-01-03")
    r.add("O'Brien", "obrien@ex.fr", "2025-01-01")
    r.add("Bob", "bob_50%@ex.fr", "2025-01-02")
    r.add("Carla", "carla@ex.fr", "2025-01-04")
    r.add("bobby", "b2@ex.fr", "2025-01-05")
    return r


def test_apostrophe(repo):
    assert repo.find_by_name("O'Brien") == [(2, "O'Brien", "obrien@ex.fr")]


def test_injection_find(repo):
    assert repo.find_by_name("x' OR '1'='1") == []


def test_injection_add_is_stored_literally(repo):
    evil = "z'); DROP TABLE users; --"
    rid = repo.add(evil, "e@ex.fr", "2025-02-01")
    assert repo.find_by_name(evil) == [(rid, evil, "e@ex.fr")]
    assert len(repo.list_users(limit=100)) == 6


def test_search_literal_wildcards(repo):
    assert [r[1] for r in repo.search("50%")] == ["Bob"]
    assert [r[1] for r in repo.search("%")] == ["Bob"]  # « % » littéral, pas un joker
    assert repo.search("_") == [(3, "Bob", "bob_50%@ex.fr")]
    assert [r[1] for r in repo.search("bob")] == ["Bob", "bobby"]


def test_search_injection(repo):
    assert repo.search("' OR 1=1 --") == []


def test_list_users_default_and_pagination(repo):
    names = [r[1] for r in repo.list_users()]
    assert names == sorted(names)
    page = repo.list_users(limit=2, offset=1, order_by="created_at")
    assert [r[1] for r in page] == ["Bob", "Alice"]
    assert [r[1] for r in repo.list_users(limit=2, order_by="id", desc=True)] == ["bobby", "Carla"]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"order_by": "name; DROP TABLE users"},
        {"order_by": "password"},
        {"limit": 0},
        {"limit": 101},
        {"offset": -1},
    ],
)
def test_list_users_validation(repo, kwargs):
    with pytest.raises(ValueError):
        repo.list_users(**kwargs)
