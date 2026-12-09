"""Gera ícones originais de troféus. Uso: QT_QPA_PLATFORM=offscreen uv run python tools/make_trophies.py."""

from math import cos, pi, sin
from pathlib import Path

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QGuiApplication, QImage, QLinearGradient, QPainter, QPainterPath, QPen

DIR = Path(__file__).resolve().parent.parent / "src" / "guide2achieve" / "assets" / "trophies"
COLORS = {
    "source_gold": ("#ffe696", "#d79517", "#8c5411"),
    "silver": ("#f5f7fa", "#a8b0ba", "#687482"),
    "bronze": ("#f1bc85", "#b56631", "#713d24"),
    "platinum": ("#d9edff", "#85aed2", "#4c6b91"),
}


def draw_platinum(path: Path, *, small: bool = False) -> None:
    """Desenha a recompensa de 100%, com silhueta própria e cristal central."""
    image = QImage(256, 256, QImage.Format_ARGB32)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.Antialiasing)

    metal = QLinearGradient(0, 24, 0, 206)
    for position, color in ((0, "#f4fbff"), (0.32, "#bdd6eb"),
                            (0.7, "#7293b4"), (1, "#dceefa")):
        metal.setColorAt(position, QColor(color))
    painter.setPen(QPen(QColor("#4c6988"), 4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    painter.setBrush(metal)

    # As asas ascendentes criam uma silhueta distinta mesmo sem cor.
    wing = QPainterPath()
    wing.moveTo(86, 153)
    wing.cubicTo(42, 141, 27, 99, 30, 47)
    wing.cubicTo(42, 69, 52, 76, 70, 80)
    wing.cubicTo(55, 54, 56, 32, 62, 18)
    wing.cubicTo(70, 50, 86, 63, 100, 70)
    wing.closeSubpath()
    painter.drawPath(wing)
    painter.save()
    painter.translate(256, 0)
    painter.scale(-1, 1)
    painter.drawPath(wing)
    painter.restore()

    stem = QPainterPath()
    stem.moveTo(111, 151)
    stem.lineTo(145, 151)
    stem.cubicTo(140, 168, 146, 181, 157, 187)
    stem.lineTo(99, 187)
    stem.cubicTo(110, 181, 116, 168, 111, 151)
    stem.closeSubpath()
    painter.drawPath(stem)

    cup = QPainterPath()
    cup.moveTo(72, 48)
    cup.quadTo(128, 39, 184, 48)
    cup.cubicTo(182, 112, 166, 145, 128, 160)
    cup.cubicTo(90, 145, 74, 112, 72, 48)
    cup.closeSubpath()
    painter.drawPath(cup)

    crystal = QPainterPath()
    crystal.moveTo(128, 66)
    crystal.lineTo(153, 96)
    crystal.lineTo(128, 132)
    crystal.lineTo(103, 96)
    crystal.closeSubpath()
    painter.setPen(QPen(QColor("#4c799e"), 3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    gem = QLinearGradient(103, 66, 153, 132)
    gem.setColorAt(0, QColor("#f0fcff"))
    gem.setColorAt(0.5, QColor("#9bd8f5"))
    gem.setColorAt(1, QColor("#5193c2"))
    painter.setBrush(gem)
    painter.drawPath(crystal)
    if not small:
        painter.setPen(QPen(QColor("#ecfbff"), 2))
        painter.drawLine(103, 96, 153, 96)
        painter.drawLine(128, 66, 118, 96)
        painter.drawLine(118, 96, 128, 132)
        painter.drawLine(128, 66, 138, 96)
        painter.drawLine(138, 96, 128, 132)
        painter.setPen(QPen(QColor("#f6fcff"), 3, Qt.SolidLine, Qt.RoundCap))
        painter.drawLine(80, 56, 176, 56)

    painter.setPen(QPen(QColor("#263b55"), 3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    painter.setBrush(QColor("#304b68"))
    painter.drawRoundedRect(QRectF(89, 184, 78, 23), 5, 5)
    painter.drawRoundedRect(QRectF(75, 204, 106, 19), 5, 5)
    painter.setPen(QPen(QColor("#c6e0f2"), 3, Qt.SolidLine, Qt.RoundCap))
    painter.drawLine(98, 190, 158, 190)
    painter.end()
    if not image.save(str(path)):
        raise OSError(f"Could not write {path}")


def main() -> None:
    app = QGuiApplication.instance() or QGuiApplication([])
    DIR.mkdir(parents=True, exist_ok=True)
    for name, colors in COLORS.items():
        if name == "platinum":
            draw_platinum(DIR / "platinum.png")
            draw_platinum(DIR / "platinum_small.png", small=True)
            continue
        for small in (False, True):
            image = QImage(256, 256, QImage.Format_ARGB32)
            image.fill(Qt.transparent)
            painter = QPainter(image)
            painter.setRenderHint(QPainter.Antialiasing)
            gradient = QLinearGradient(0, 30, 0, 175)
            for pos, color in zip((0.0, 0.5, 1.0), colors):
                gradient.setColorAt(pos, QColor(color))
            # Formas laterais espelhadas, com abertura crescente por raridade.
            wing = QPainterPath()
            if name == "bronze":
                wing.moveTo(80, 125)
                wing.cubicTo(51, 121, 40, 103, 42, 82)
                wing.cubicTo(52, 94, 64, 98, 75, 98)
                wing.closeSubpath()
            elif name == "silver":
                wing.moveTo(96, 132)
                wing.cubicTo(56, 126, 42, 97, 44, 65)
                wing.cubicTo(55, 82, 67, 89, 81, 90)
                wing.cubicTo(87, 95, 94, 101, 102, 104)
                wing.closeSubpath()
            else:
                wing.moveTo(79, 143)
                wing.cubicTo(43, 135, 25, 104, 29, 64)
                wing.cubicTo(41, 83, 51, 90, 65, 93)
                wing.cubicTo(74, 96, 83, 102, 92, 105)
                wing.closeSubpath()
            painter.setPen(QPen(QColor(colors[2]), 4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            painter.setBrush(gradient)
            painter.drawPath(wing)
            painter.save()
            painter.translate(256, 0)
            painter.scale(-1, 1)
            painter.drawPath(wing)
            painter.restore()

            # A haste fica atrás da taça; o gradiente é compartilhado entre os metais.
            painter.setPen(QPen(QColor(colors[2]), 4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            painter.setBrush(gradient)
            stem = QPainterPath()
            stem.moveTo(113, 144)
            stem.lineTo(143, 144)
            stem.cubicTo(139, 159, 142, 174, 151, 184)
            stem.lineTo(105, 184)
            stem.cubicTo(114, 174, 117, 159, 113, 144)
            stem.closeSubpath()
            painter.drawPath(stem)

            cup = QPainterPath()
            if name == "bronze":
                cup.moveTo(65, 61)
                cup.quadTo(128, 56, 191, 61)
                cup.cubicTo(190, 110, 171, 142, 128, 153)
                cup.cubicTo(85, 142, 66, 110, 65, 61)
            elif name == "silver":
                cup.moveTo(76, 36)
                cup.quadTo(128, 31, 180, 36)
                cup.cubicTo(182, 100, 160, 144, 128, 158)
                cup.cubicTo(96, 144, 74, 100, 76, 36)
            else:
                cup.moveTo(58, 39)
                cup.quadTo(128, 32, 198, 39)
                cup.cubicTo(196, 105, 176, 147, 128, 160)
                cup.cubicTo(80, 147, 60, 105, 58, 39)
            cup.closeSubpath()
            painter.drawPath(cup)
            painter.setPen(QPen(QColor(colors[0]), 3, Qt.SolidLine, Qt.RoundCap))
            painter.drawLine(91, 69 if name == "bronze" else 47, 165, 69 if name == "bronze" else 47)
            shine = QPainterPath()
            if name == "silver":
                shine.moveTo(84, 56)
                shine.cubicTo(85, 72, 88, 86, 92, 97)
            elif name == "bronze":
                shine.moveTo(75, 75)
                shine.cubicTo(77, 88, 81, 100, 87, 110)
            else:
                shine.moveTo(68, 57)
                shine.cubicTo(70, 75, 74, 91, 81, 104)
            if not small:
                painter.drawPath(shine)

            # Estrela discreta gravada na taça, sem logotipos ou texto.
            star = QPainterPath()
            for i in range(10):
                angle = -pi / 2 + i * pi / 5
                radius = 26 if i % 2 == 0 else 12
                x, y = 128 + cos(angle) * radius, 101 + sin(angle) * radius
                if i == 0:
                    star.moveTo(x, y)
                else:
                    star.lineTo(x, y)
            star.closeSubpath()
            star_color = QColor(colors[0])
            star_color.setAlpha(125)
            painter.setPen(Qt.NoPen)
            painter.setBrush(star_color)
            painter.drawPath(star)

            # Pedestal escuro comum a todas as categorias.
            painter.setPen(QPen(QColor("#101e32"), 3))
            base_gradient = QLinearGradient(0, 179, 0, 226)
            base_gradient.setColorAt(0, QColor("#405675"))
            base_gradient.setColorAt(1, QColor("#1c2b42"))
            painter.setBrush(base_gradient)
            painter.drawRoundedRect(QRectF(88, 179, 80, 25), 7, 7)
            painter.drawRoundedRect(QRectF(76, 200, 104, 19), 7, 7)
            painter.setPen(QPen(QColor("#a3b2c6"), 2, Qt.SolidLine, Qt.RoundCap))
            painter.drawLine(95, 184, 161, 184)
            painter.end()
            filename = f"{name}_small.png" if small else f"{name}.png"
            if not image.save(str(DIR / filename)):
                raise OSError(f"Could not write {filename}")


if __name__ == "__main__":
    main()
