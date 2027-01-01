from guide2achieve.services.icons import IconCache


def test_icon_downloads_once(tmp_path):
    calls = []
    ic = IconCache(tmp_path, get=lambda u: calls.append(u) or b"JPEG")
    p1 = ic.path_for(10, "abc.jpg"); p2 = ic.path_for(10, "abc.jpg")
    assert p1 == p2 and p1.read_bytes() == b"JPEG" and len(calls) == 1
    assert calls[0] == "https://cdn.cloudflare.steamstatic.com/steamcommunity/public/images/apps/10/abc.jpg"


def test_icon_failure_or_empty_is_none(tmp_path):
    def boom(u): raise OSError("offline")
    assert IconCache(tmp_path, get=boom).path_for(10, "abc.jpg") is None
    assert IconCache(tmp_path, get=lambda u: b"x").path_for(10, "") is None


def test_icon_name_cannot_escape_cache(tmp_path):
    assert IconCache(tmp_path / "c", get=lambda u: b"x").path_for(10, "../../evil.jpg") is None


def test_avatar_cache_only_steam_avatar_hosts(tmp_path):
    from guide2achieve.services.icons import AvatarCache

    calls = []
    c = AvatarCache(tmp_path, get=lambda url: calls.append(url) or b"jpg")
    p = c.path_for(0, "https://avatars.steamstatic.com/abc_full.jpg")
    assert p is not None and p.read_bytes() == b"jpg"
    assert c.path_for(0, "https://avatars.steamstatic.com/abc_full.jpg") == p and len(calls) == 1  # cache
    assert c.path_for(0, "http://avatars.steamstatic.com/abc_full.jpg") is None
    assert c.path_for(0, "https://evil.example/abc.jpg") is None
    assert c.path_for(0, "") is None and len(calls) == 1


def test_temporary_avatars_leave_nothing_behind(tmp_path):
    import gc

    from guide2achieve.services.icons import AvatarCache

    cache = AvatarCache(tmp_path, get=lambda url: b"jpg").temporary()
    path = cache.path_for(0, "https://avatars.steamstatic.com/a_full.jpg")
    assert path.is_file() and tmp_path not in path.parents
    del cache
    gc.collect()
    assert not path.exists() and not list(tmp_path.rglob("*.jpg"))


def test_downloaded_lists_only_what_is_on_disk(tmp_path):
    cache = IconCache(tmp_path, get=lambda url: b"img")
    assert cache.downloaded() == []
    path = cache.path_for(10, "a.jpg")
    assert cache.downloaded() == [path]
    assert cache.downloaded(lambda appid: appid == 11) == []
