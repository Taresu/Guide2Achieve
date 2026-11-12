"""Atalhos de busca de guia por conquista (etapa A das dicas; spec §10).

Nenhuma API pública dá dicas por conquista: abrimos buscas já filtradas pela conquista.
"""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import quote_plus

from guide2achieve import strings


@dataclass(frozen=True)
class GuideLink:
    label: str
    url: str


def guide_links(appid: int, game: str, achievement: str) -> list[GuideLink]:
    return [
        GuideLink(strings.GUIDE_STEAM,
                  f"https://steamcommunity.com/app/{appid}/guides/?searchText={quote_plus(achievement)}&browsefilter=trend"),
        GuideLink(strings.GUIDE_YOUTUBE,
                  f"https://www.youtube.com/results?search_query={quote_plus(f'{game} {achievement} achievement')}"),
        GuideLink(strings.GUIDE_WEB,
                  f"https://duckduckgo.com/?q={quote_plus(f'{game} \"{achievement}\" achievement guide')}"),
    ]
