"""Sala de Troféus — Visão geral: perfil, nível e três faixas de cartões."""

from __future__ import annotations

from PySide6.QtCore import QRect, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPixmap
from PySide6.QtWidgets import QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QVBoxLayout, QWidget

from guide2achieve import strings
from guide2achieve.core.collection import closest_to_platinum, easiest_to_platinum, profile_stats, rarest_unlocked
from guide2achieve.core.tiers import Tier, format_percent
from guide2achieve.ui.icon_loader import IconLoader
from guide2achieve.ui.sala.common import LINK, STYLE, CoverIcons
from guide2achieve.ui.trophies import trophy_pixmap

ROW_LIMIT = 12


class _Header(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setFixedHeight(96)
        self.name = ""
        self.avatar: QPixmap | None = None
        self.stats = None

    def _counts(self):
        return ((Tier.PLATINUM, self.stats.platinums), (Tier.GOLD, self.stats.by_tier[Tier.GOLD]),
                (Tier.SILVER, self.stats.by_tier[Tier.SILVER]), (Tier.BRONZE, self.stats.by_tier[Tier.BRONZE]))

    def counts_right(self) -> int:
        f = QFont()
        f.setPixelSize(14)
        from PySide6.QtGui import QFontMetrics
        fm = QFontMetrics(f)
        x = 96
        for _t, n in self._counts():
            x += 26 + fm.horizontalAdvance(str(n)) + 22
        return x

    def level_left(self) -> int:
        return max(self.width() - 260, self.counts_right() + 16)

    def paintEvent(self, _e) -> None:  # noqa: N802
        if self.stats is None:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        av = QRect(0, 8, 80, 80)
        if self.avatar is not None and not self.avatar.isNull():
            p.drawPixmap(av, self.avatar)
        else:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#1b2f6e"))
            p.drawEllipse(av)
        f = QFont()
        f.setPixelSize(22)
        f.setWeight(QFont.Bold)
        p.setFont(f)
        p.setPen(QColor(238, 240, 246))
        p.drawText(QRect(96, 8, 600, 30), Qt.AlignLeft | Qt.AlignVCenter, self.name)
        f.setPixelSize(14)
        f.setWeight(QFont.Normal)
        p.setFont(f)
        x = 96
        for tier, n in self._counts():
            p.drawPixmap(QRect(x, 46, 22, 22), trophy_pixmap(tier, 44))
            p.drawText(QRect(x + 26, 46, 60, 22), Qt.AlignLeft | Qt.AlignVCenter, str(n))
            x += 26 + p.fontMetrics().horizontalAdvance(str(n)) + 22
        lvl = strings.OV_LEVEL.format(level=self.stats.level)
        lx = self.level_left()
        lw = max(120, min(240, self.width() - lx - 8))
        p.drawText(QRect(lx, 12, lw, 24), Qt.AlignRight | Qt.AlignVCenter, lvl)
        track = QRect(lx, 44, lw, 6)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(62, 66, 74))
        p.drawRoundedRect(track, 3, 3)
        p.setBrush(QColor("#9fb4ff"))
        p.drawRoundedRect(QRect(track.left(), track.top(), int(track.width() * self.stats.level_progress), 6), 3, 3)
        p.end()


class OverviewView(QWidget):
    see_all = Signal(str)
    open_game = Signal(int)

    def __init__(self, icons, covers) -> None:
        super().__init__()
        self.setStyleSheet(STYLE)
        self._icons = IconLoader(icons, 48)
        self._covers = IconLoader(CoverIcons(covers), 160)
        self._header = _Header()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 16, 24, 16)
        lay.addWidget(self._header)
        self._rows: dict[str, QListWidget] = {}
        self._see_all_links: dict[str, QLabel] = {}
        self._header_text = ""
        for key, title in (("closest", strings.OV_CLOSEST), ("easiest", strings.OV_EASIEST),
                           ("rarest", strings.OV_RAREST)):
            head = QHBoxLayout()
            t = QLabel(f"<b>{title}</b>")
            t.setTextFormat(Qt.RichText)
            link = QLabel(f'<a href="{key}" style="{LINK}">{strings.OV_SEE_ALL} →</a>')
            link.setTextFormat(Qt.RichText)
            link.linkActivated.connect(self.see_all.emit)
            head.addWidget(t)
            head.addStretch(1)
            head.addWidget(link)
            lay.addLayout(head)
            lst = QListWidget()
            lst.setViewMode(QListWidget.IconMode)
            lst.setFlow(QListWidget.LeftToRight)
            lst.setWrapping(False)
            lst.setFixedHeight(150)
            lst.setIconSize(QSize(160, 75) if key != "rarest" else QSize(48, 48))
            lst.setGridSize(QSize(190, 130))
            lst.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
            lst.itemActivated.connect(lambda item: self.open_game.emit(int(item.data(Qt.UserRole))))
            lay.addWidget(lst)
            self._rows[key] = lst
            self._see_all_links[key] = link
        lay.addStretch(1)
        self._icons.ready.connect(self._refresh_icons)
        self._covers.ready.connect(self._refresh_icons)

    def header_text(self) -> str:
        return self._header_text

    def row_items(self, key: str) -> list[str]:
        lst = self._rows[key]
        return [lst.item(i).data(Qt.UserRole + 1) for i in range(lst.count())]

    def set_data(self, profile: tuple[str, QPixmap | None], games, achs) -> None:
        name, avatar = profile
        stats = profile_stats(games)
        self._header.name, self._header.avatar, self._header.stats = name, avatar, stats
        self._header_text = f"{name} · {strings.OV_LEVEL.format(level=stats.level)}"
        self._header.update()
        self._fill("closest", [(g.appid, g.name, f"{g.name}\n{g.unlocked}/{g.total} · {int(g.percent)}%", None)
                               for g in closest_to_platinum(games, ROW_LIMIT)])
        self._fill("easiest", [(g.appid, g.name, f"{g.name}\n{g.unlocked}/{g.total}", None)
                               for g, _e in easiest_to_platinum(games, achs, ROW_LIMIT)])
        self._fill("rarest", [(a.appid, a.name, f"{a.name}\n{a.game} · {format_percent(a.percent)}", a.icon)
                              for a in rarest_unlocked(achs, ROW_LIMIT)])

    def _fill(self, key: str, entries) -> None:
        lst = self._rows[key]
        lst.clear()
        for appid, label, text, icon in entries:
            item = QListWidgetItem(text)
            item.setData(Qt.UserRole, appid)
            item.setData(Qt.UserRole + 1, label)
            item.setData(Qt.UserRole + 2, icon or "")
            item.setTextAlignment(Qt.AlignHCenter | Qt.AlignTop)
            lst.addItem(item)
        self._refresh_icons()

    def _refresh_icons(self) -> None:
        for key, lst in self._rows.items():
            for i in range(lst.count()):
                item = lst.item(i)
                appid, icon = int(item.data(Qt.UserRole)), item.data(Qt.UserRole + 2)
                pm = self._icons.get(appid, icon) if key == "rarest" else self._covers.get(appid, "cover")
                if pm is not None:
                    item.setIcon(pm)
