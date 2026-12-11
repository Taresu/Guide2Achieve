"""Shared scroll bar styling; Qt sizes the handle in proportion to the visible content."""

SCROLLBAR_STYLE = """
QScrollBar:vertical { background: rgba(255,255,255,0.04); width: 12px; border-radius: 6px; }
QScrollBar::handle:vertical { background: rgba(180,195,225,0.40); border-radius: 6px; min-height: 36px; }
QScrollBar::handle:vertical:hover { background: rgba(180,195,225,0.65); }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
"""
