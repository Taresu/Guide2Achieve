from guide2achieve.core.tiers import Tier
from guide2achieve.services.library_db import AchRow, GameRow


def game(appid, total, unlocked, name=None, playtime=0, last=0):
    return GameRow(appid, name or f"G{appid}", playtime, last, total > 0, total, unlocked,
                   {Tier.BRONZE: (unlocked, total), Tier.SILVER: (0, 0), Tier.GOLD: (0, 0)})


def ach(appid, api, pct, unlocked_at=None, game_name=None):
    return AchRow(appid, game_name or f"G{appid}", api, f"Nome {api}", f"desc {api}", False, "", "", pct, unlocked_at)


def library():
    games = [game(1, 4, 3, "Quase"), game(2, 4, 1, "Começado"), game(3, 2, 2, "Completo"), game(4, 3, 0, "Novo")]
    achs = [ach(1, "a", 90.0, 1), ach(1, "b", 50.0, 2), ach(1, "c", 30.0, 3), ach(1, "d", 4.0),
            ach(2, "e", 70.0, 4), ach(2, "f", 60.0), ach(2, "g", 20.0), ach(2, "h", 1.0),
            ach(3, "i", 0.5, 5), ach(3, "j", 80.0, 6), ach(4, "k", 95.0), ach(4, "l", 40.0), ach(4, "m", 10.0)]
    names = {g.appid: g.name for g in games}
    achs = [AchRow(a.appid, names[a.appid], *[getattr(a, f) for f in
            ("api_name", "name", "description", "hidden", "icon", "icon_gray", "percent", "unlocked_at")]) for a in achs]
    return games, achs
