from guide2achieve.app.instance import acquire_single_instance


def test_second_instance_is_refused(tmp_path):
    first = acquire_single_instance(tmp_path / "instance.lock")
    assert first is not None
    assert acquire_single_instance(tmp_path / "instance.lock") is None
    first.unlock()
    assert acquire_single_instance(tmp_path / "instance.lock") is not None


def test_waits_for_previous_instance_to_release(tmp_path):
    import threading

    first = acquire_single_instance(tmp_path / "instance.lock")
    threading.Timer(0.3, first.unlock).start()
    assert acquire_single_instance(tmp_path / "instance.lock", wait_ms=100) is None
    assert acquire_single_instance(tmp_path / "instance.lock", wait_ms=3000) is not None
