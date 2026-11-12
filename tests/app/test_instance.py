from guide2achieve.app.instance import acquire_single_instance


def test_second_instance_is_refused(tmp_path):
    first = acquire_single_instance(tmp_path / "instance.lock")
    assert first is not None
    assert acquire_single_instance(tmp_path / "instance.lock") is None
    first.unlock()
    assert acquire_single_instance(tmp_path / "instance.lock") is not None
