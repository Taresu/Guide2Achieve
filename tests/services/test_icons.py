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
