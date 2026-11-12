from guide2achieve.steam.account import current_user, steam_language

# Formato real da Steam: uma chave por linha (o parser `vdf` não aceita chaves inline).
LOGIN = '''"users"
{
	"76561197960265729"
	{
		"AccountName"		"a"
		"PersonaName"		"Alice"
		"timestamp"		"100"
	}
	"76561198000000001"
	{
		"AccountName"		"b"
		"PersonaName"		"Bob"
		"timestamp"		"200"
	}
}
'''


def _write(root, txt):
    (root / "config").mkdir()
    (root / "config/loginusers.vdf").write_text(txt)


def test_current_user_without_mostrecent_uses_latest_timestamp(tmp_path):
    _write(tmp_path, LOGIN)
    u = current_user(tmp_path)
    assert u.persona == "Bob"
    assert u.steamid64 == 76561198000000001
    assert u.account_id == 76561198000000001 - 76561197960265728


def test_mostrecent_wins_case_insensitive(tmp_path):
    _write(tmp_path, LOGIN.replace('"Alice"', '"Alice"\n\t\t"mostrecent"\t\t"1"'))
    assert current_user(tmp_path).persona == "Alice"


def test_current_user_none_when_file_missing(tmp_path):
    assert current_user(tmp_path) is None


def test_language_from_registry(tmp_path):
    (tmp_path / ".steam").mkdir()
    (tmp_path / ".steam/registry.vdf").write_text(
        '"Registry"\n{\n"HKCU"\n{\n"Software"\n{\n"Valve"\n{\n"Steam"\n{\n"language"\t\t"brazilian"\n}\n}\n}\n}\n}\n')
    assert steam_language(tmp_path) == "brazilian"


def test_language_defaults_to_english(tmp_path):
    assert steam_language(tmp_path) == "english"
