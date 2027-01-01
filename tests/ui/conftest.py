import pytest
from PySide6.QtWidgets import QApplication

from guide2achieve.ui.click_area import ClickArea
from guide2achieve.ui.edge_light import EdgeLight
from guide2achieve.ui.overlay_base import Overlay


@pytest.fixture(autouse=True)
def no_notification_left_behind():
    """A card still playing after its test would slow down the next ones, which wait on timers."""
    yield
    for w in QApplication.topLevelWidgets() if QApplication.instance() else ():
        if isinstance(w, Overlay):
            w._timer.stop()
        if isinstance(w, (Overlay, ClickArea, EdgeLight)):
            w.close()
