"""Helpers compartilhados pelos testes do painel (planos 2+)."""

from guide2achieve.core.panel_model import build_rows
from guide2achieve.steam.schema import AchievementDef


def d(api, bit, en, desc="", hidden=False):
    return AchievementDef(api, 1, bit, {"english": en}, {"english": desc} if desc else {}, hidden, f"{api}.jpg", f"{api}_g.jpg")


def rows3():
    defs = [d("G", 0, "Ouro Raro"), d("S", 1, "Prata"), d("B", 2, "Bronze Comum"), d("H", 3, "Secreta", "spoiler", True)]
    return build_rows(defs, {(1, 0): 100, (1, 2): 0}, {"G": 2.0, "S": 20.0, "B": 70.0, "H": 50.0}, "english")


class FakeIcons:
    def path_for(self, appid, icon):
        return None


def data(is_running=True):
    from guide2achieve.app.panel_data import PanelData

    return PanelData(10, "Jogo Teste", rows3(), is_running)
