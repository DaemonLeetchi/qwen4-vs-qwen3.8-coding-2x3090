import json

import pytest

import todo


@pytest.fixture(autouse=True)
def store(tmp_path, monkeypatch):
    f = tmp_path / "todo.json"
    monkeypatch.setenv("TODO_FILE", str(f))
    return f


def run(capsys, *argv):
    rc = todo.main(list(argv))
    out = capsys.readouterr()
    return rc, out.out.strip().splitlines(), out.err


def test_add_with_priority_and_list(capsys):
    assert run(capsys, "add", "Payer le loyer", "--priority", "high")[0] == 0
    assert run(capsys, "add", "Lire")[0] == 0
    rc, lines, _ = run(capsys, "list")
    assert rc == 0
    assert lines == ["[ ] 1: Payer le loyer [high]", "[ ] 2: Lire"]


def test_sort_by_priority_then_id(capsys):
    run(capsys, "add", "a", "--priority", "low")
    run(capsys, "add", "b")
    run(capsys, "add", "c", "--priority", "high")
    run(capsys, "add", "d", "--priority", "high")
    _, lines, _ = run(capsys, "list")
    assert lines == ["[ ] 3: c [high]", "[ ] 4: d [high]", "[ ] 2: b", "[ ] 1: a [low]"]


def test_done_and_pending(capsys):
    run(capsys, "add", "a")
    run(capsys, "add", "b")
    assert run(capsys, "done", "1")[0] == 0
    _, lines, _ = run(capsys, "list")
    assert lines == ["[x] 1: a", "[ ] 2: b"]
    _, lines, _ = run(capsys, "list", "--pending")
    assert lines == ["[ ] 2: b"]


def test_done_unknown_id(capsys):
    run(capsys, "add", "a")
    rc, _, err = run(capsys, "done", "99")
    assert rc == 1
    assert err.strip() != ""


def test_filter_priority_combined(capsys):
    run(capsys, "add", "a", "--priority", "high")
    run(capsys, "add", "b", "--priority", "high")
    run(capsys, "add", "c", "--priority", "low")
    run(capsys, "done", "1")
    _, lines, _ = run(capsys, "list", "--priority", "high")
    assert lines == ["[x] 1: a [high]", "[ ] 2: b [high]"]
    _, lines, _ = run(capsys, "list", "--priority", "high", "--pending")
    assert lines == ["[ ] 2: b [high]"]


def test_legacy_file_without_priority(capsys, store):
    store.write_text(json.dumps([{"id": 1, "title": "vieux", "done": False}]), encoding="utf-8")
    run(capsys, "add", "urgent", "--priority", "high")
    _, lines, _ = run(capsys, "list")
    assert lines == ["[ ] 2: urgent [high]", "[ ] 1: vieux"]
    data = json.loads(store.read_text(encoding="utf-8"))
    assert data[1]["priority"] == "high"


def test_invalid_priority_rejected(capsys):
    with pytest.raises(SystemExit):
        todo.main(["add", "x", "--priority", "urgent"])
