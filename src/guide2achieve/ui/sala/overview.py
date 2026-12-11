"""Trophy Room — Overview: profile, level and three rows of cards."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, QRect, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QStyle, QStyledItemDelegate,
                               QVBoxLayout, QWidget)

from guide2achieve import strings
from guide2achieve.core.collection import closest_to_platinum, easiest_to_platinum, profile_stats, rarest_unlocked
from guide2achieve.core.tiers import Tier, format_percent
from guide2achieve.ui.icon_loader import IconLoader
from guide2achieve.ui.sala.common import LINK, STYLE, CoverIcons
from guide2achieve.ui.trophies import trophy_pixmap

ROW_LIMIT = 12
GRID = QSize(190, 130)
CARD = QSize(182, 124)  # grid minus a gap, so neighbours never touch


class _CardDelegate(QStyledItemDelegate):
    """Draws every card the same way on every platform: cover on top, two elided lines below.

    The platform style used to lay the card out around its label, so on Windows 11 cards had
    different widths and covers overlapped their neighbours.
    """

    def __init__(self, icon: QSize, parent=None) -> None:
        super().__init__(parent)
        self._icon = icon

    def sizeHint(self, _option, _index) -> QSize:  # noqa: N802
        return CARD

    def paint(self, p: QPainter, option, index) -> None:
        r = option.rect
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        if option.state & QStyle.State_MouseOver:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, 18))
            p.drawRoundedRect(r, 8, 8)
        icon = index.data(Qt.DecorationRole)
        box = QRect(r.x() + (r.width() - self._icon.width()) // 2, r.y() + 4, self._icon.width(), self._icon.height())
        if icon is not None and not icon.isNull():
            pm = icon.pixmap(self._icon, p.device().devicePixelRatioF())
            size = pm.deviceIndependentSize().toSize().scaled(self._icon, Qt.KeepAspectRatio)
            target = QRect(0, 0, size.width(), size.height())
            target.moveCenter(box.center())
            p.drawPixmap(target, pm)
        p.setPen(option.palette.color(option.palette.ColorRole.Text))
        fm = option.fontMetrics
        y = box.bottom() + 6
        for line in str(index.data(Qt.DisplayRole) or "").split("\n")[:2]:
            text = fm.elidedText(line, Qt.ElideRight, r.width() - 8)
            p.drawText(QRect(r.x() + 4, y, r.width() - 8, fm.height()), Qt.AlignHCenter | Qt.AlignVCenter, text)
            y += fm.height()
        p.restore()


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
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#1b2f6e"))
        p.drawEllipse(av)
        if self.avatar is not None and not self.avatar.isNull():
            clip = QPainterPath()
            clip.addEllipse(av)
            p.save()
            p.setClipPath(clip)
            p.drawPixmap(av, self.avatar)
            p.restore()
        elif self.name:  # sem foto: a inicial do nome
            f0 = QFont()
            f0.setPixelSize(34)
            f0.setWeight(QFont.Bold)
            p.setFont(f0)
            p.setPen(QColor(238, 240, 246))
            p.drawText(av, Qt.AlignCenter, self.name[:1].upper())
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
        f.setPixelSize(12)
        p.setFont(f)
        p.setPen(QColor(255, 255, 255, 150))
        nxt = strings.OV_LEVEL_NEXT.format(pct=int(self.stats.level_progress * 100), next=self.stats.level + 1)
        p.drawText(QRect(lx, 56, lw, 20), Qt.AlignRight | Qt.AlignVCenter, nxt)
        p.end()


class _WheelToHorizontal(QObject):
    """Roda do mouse rola a faixa para os lados (a faixa não tem rolagem vertical)."""

    def eventFilter(self, obj, e) -> bool:  # noqa: N802
        if e.type() == QEvent.Wheel:
            bar = obj.parent().horizontalScrollBar()
            delta = e.angleDelta().y() or e.angleDelta().x()
            bar.setValue(bar.value() - delta)
            return True
        return False


class OverviewView(QWidget):
    see_all = Signal(str)
    open_game = Signal(int)

    def __init__(self, icons, covers, avatars=None) -> None:
        super().__init__()
        self.setStyleSheet(STYLE)
        self._icons = IconLoader(icons, 48)
        self._covers = IconLoader(CoverIcons(covers), 160)
        self._avatars = IconLoader(avatars, 160) if avatars is not None else None
        self._avatar_url = ""
        self._wheel = _WheelToHorizontal(self)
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
            icon_size = QSize(160, 75) if key != "rarest" else QSize(48, 48)
            lst.setIconSize(icon_size)
            lst.setGridSize(GRID)
            lst.setUniformItemSizes(True)
            lst.setItemDelegate(_CardDelegate(icon_size, lst))
            # sem barra de rolagem (parecia uma barra de progresso vazia): roda do mouse, teclado e controle
            lst.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            lst.setHorizontalScrollMode(QListWidget.ScrollPerPixel)
            lst.viewport().installEventFilter(self._wheel)
            # capas e ícones não se arrastam
            lst.setMovement(QListWidget.Static)
            lst.setDragEnabled(False)
            lst.setAcceptDrops(False)
            lst.setDragDropMode(QListWidget.NoDragDrop)
            # cartão é um link: um clique abre o jogo; sem seleção/moldura presa no item
            lst.setSelectionMode(QListWidget.NoSelection)
            lst.setFocusPolicy(Qt.NoFocus)
            lst.viewport().setCursor(Qt.PointingHandCursor)
            lst.itemClicked.connect(lambda item: self.open_game.emit(int(item.data(Qt.UserRole))))
            lay.addWidget(lst)
            self._rows[key] = lst
            self._see_all_links[key] = link
        lay.addStretch(1)
        self._icons.ready.connect(self._refresh_icons)
        self._covers.ready.connect(self._refresh_icons)
        if self._avatars is not None:
            self._avatars.ready.connect(self._refresh_avatar)

    def _refresh_avatar(self) -> None:
        pm = self._avatars.get(0, self._avatar_url) if self._avatars and self._avatar_url else None
        if pm is not None:
            self._header.avatar = pm
            self._header.update()

    def header_text(self) -> str:
        return self._header_text

    def row_items(self, key: str) -> list[str]:
        lst = self._rows[key]
        return [lst.item(i).data(Qt.UserRole + 1) for i in range(lst.count())]

    def set_data(self, profile: tuple[str, QPixmap | str | None], games, achs) -> None:
        """`profile` = (nome, foto): a foto pode vir pronta (QPixmap) ou como URL a baixar."""
        name, avatar = profile
        stats = profile_stats(games)
        if isinstance(avatar, str):
            self._avatar_url, avatar = avatar, None
        self._header.name, self._header.stats = name, stats
        if avatar is not None or not self._avatar_url:
            self._header.avatar = avatar
        self._refresh_avatar()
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
