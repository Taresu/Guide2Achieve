import pytest
from PySide6.QtCore import Qt

from guide2achieve import strings
from guide2achieve.ui.gamepad import NavAction
from guide2achieve.ui.sala.window import SalaWindow
from tests.ui.sala.helpers import library
from tests.ui.sala.test_window import ctx


@pytest.fixture
def room(qtbot, tmp_path):
    w = SalaWindow(ctx(tmp_path)[0])
    qtbot.addWidget(w)
    games, achs = library()
    w.overview.set_data(("Fire", None), games, achs)
    w.recent.set_rows([a for a in achs if a.unlocked_at is not None])
    w.next.set_data(games, achs, set())
    w.missing.set_rows(achs)
    w.games.set_data(games, achs)
    w._outer_stack.setCurrentWidget(w._pages)
    w.resize(1200, 800)
    w.show()
    return w


def by_keyboard(qtbot, w, action):
    key = {NavAction.LEFT: Qt.Key_Left, NavAction.RIGHT: Qt.Key_Right, NavAction.UP: Qt.Key_Up,
           NavAction.DOWN: Qt.Key_Down, NavAction.CONFIRM: Qt.Key_Return, NavAction.BACK: Qt.Key_Escape}[action]
    qtbot.keyClick(w.focusWidget() or w, key)


def by_controller(_qtbot, w, action):
    w._active = True
    w._on_pad_nav(action)


@pytest.mark.parametrize("press", [by_keyboard, by_controller])
def test_every_page_is_reachable_and_opens_a_game(qtbot, room, press):
    for page in range(5):
        while not room.in_menu():
            press(qtbot, room, NavAction.BACK)
        for _ in range(5):
            press(qtbot, room, NavAction.UP)
        for _ in range(page):
            press(qtbot, room, NavAction.DOWN)
        assert room.section() == page
        press(qtbot, room, NavAction.RIGHT)
        assert not room.in_menu()
        press(qtbot, room, NavAction.CONFIRM)
        assert room.section() == 4 and room.games.showing_game(), page
        press(qtbot, room, NavAction.BACK)
        assert not room.games.showing_game() and not room.in_menu()


def test_left_edge_goes_to_the_menu(qtbot, room):
    room.handle_nav(NavAction.DOWN)
    room.handle_nav(NavAction.LEFT)
    assert room.in_menu() and room.overview.selected_card() is None   # one highlight at a time
    room.handle_nav(NavAction.CONFIRM)
    assert not room.in_menu() and room.overview.selected_card() is not None


def test_one_click_opens_and_the_bar_is_enough_without_keys(qtbot, room):
    def click(view, index):
        qtbot.mouseClick(view.viewport(), Qt.LeftButton, pos=view.visualRect(index).center())

    room._show_page(room.games)
    click(room.games._grid, room.games._model.index(0))
    assert room.games.showing_game()
    qtbot.mouseClick(room._hints.button(strings.NAV_BACK), Qt.LeftButton)
    assert not room.games.showing_game()
    qtbot.mouseClick(room._hints.button(strings.NAV_PAGES), Qt.LeftButton)
    assert room.section() == 5
    room._show_page(room.recent)
    click(room.recent._list, room.recent._model.index(1))
    assert room.section() == 4 and room.games.showing_game()


def test_bar_follows_the_input_and_the_place(qtbot, room):
    assert "Enter  Open game" in room._hints.texts()
    by_controller(qtbot, room, NavAction.DOWN)
    assert "▼  Open game" in room._hints.texts() and "LB / RB  Switch page" in room._hints.texts()
    by_controller(qtbot, room, NavAction.BACK)
    assert room._hints.texts() == ["✚ ↑ ↓  Choose page", "▼  Enter page"]
    by_keyboard(qtbot, room, NavAction.DOWN)
    assert room._hints.texts() == ["↑ ↓  Choose page", "Enter  Enter page"]


def test_search_field_keeps_typing_and_esc_leaves_it(qtbot, room):
    room._show_page(room.missing)
    qtbot.keyClick(room, Qt.Key_F, Qt.ControlModifier)
    assert room.focusWidget() is room.missing._search
    qtbot.keyClicks(room.missing._search, "nome")
    qtbot.keyClick(room.missing._search, Qt.Key_Escape)
    assert room.missing.query == "nome" and room.focusWidget() is room and not room.in_menu()


def test_ctrl_tab_also_leaves_an_open_game(qtbot, room):
    room.open_game(1)
    qtbot.keyClick(room.games.panel, Qt.Key_Tab, Qt.ControlModifier)
    assert room.section() == 5


def test_no_command_is_cut_in_the_smallest_window(qtbot, room):
    room.resize(room.minimumSize())
    bar = room._hints
    for page in (room.overview, room.recent, room.next, room.missing, room.games, room.friends, room.compare):
        for in_menu in (False, True):
            room._show_page(page)
            room._set_in_menu(in_menu)
            qtbot.wait(20)
            shown = [b for b in bar._buttons if not b.isHidden()]
            assert room.width() == room.minimumWidth()
            assert all(bar.rect().contains(b.geometry()) and b.width() >= b.sizeHint().width() for b in shown)
            assert not any(a.geometry().intersects(b.geometry()) for a in shown for b in shown if a is not b)


def test_about_opens_from_the_menu_with_the_keyboard_and_the_controller(room, qtbot):
    opened = []
    room.ctx.about = lambda: opened.append(1)
    qtbot.keyClick(room, Qt.Key_F2)  # in a page, F2 belongs to the page
    assert opened == []
    room._set_in_menu(True)
    assert "F2  About" in room._hints.texts()
    qtbot.keyClick(room, Qt.Key_F2)
    room.handle_nav(NavAction.REVERSE)
    qtbot.mouseClick(room._hints.button(strings.NAV_ABOUT), Qt.LeftButton)
    assert opened == [1, 1, 1]


def test_my_games_shows_the_list_after_a_game_was_opened_elsewhere(room, qtbot):
    def click(row):
        bar = room._sidebar
        qtbot.mouseClick(bar.viewport(), Qt.LeftButton, pos=bar.visualItemRect(bar.item(row)).center())

    appid = room.games._all[0].appid
    room.open_game(appid)
    assert room.section() == 4 and room.games.showing_game()
    click(4)  # already there, in a game
    assert not room.games.showing_game()
    room.open_game(appid)
    click(0)
    click(4)
    assert room.section() == 4 and not room.games.showing_game()
    room.open_game(appid)
    room.handle_nav(NavAction.PREV_TAB)
    room.handle_nav(NavAction.NEXT_TAB)
    assert room.section() == 4 and not room.games.showing_game()
