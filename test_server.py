import pytest
import server

def test_calculate():
    assert server.calculate("(25 * 4) + 10") == 110

def test_calculate_rejects_code():
    with pytest.raises(ValueError):
        server.calculate("__import__('os')")

def test_notes(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "NOTES_FILE", tmp_path / "notes.json")
    server.add_note("Buy milk")
    assert server.search_notes("milk") == ["Buy milk"]