import pytest

from guide2achieve.app.main import make_schema_loader


def test_schema_loader_caches_and_invalidates_on_mtime(tmp_path, make_schema):
    load = make_schema_loader(tmp_path)
    with pytest.raises(FileNotFoundError):
        load(10)
    make_schema(10, [{"stat": 1, "bit": 0, "name": "A"}])
    first = load(10)
    assert [d.api_name for d in first] == ["A"] and load(10) is first
    make_schema(10, [{"stat": 1, "bit": 0, "name": "A"}, {"stat": 1, "bit": 1, "name": "B"}])
    assert [d.api_name for d in load(10)] == ["A", "B"]
