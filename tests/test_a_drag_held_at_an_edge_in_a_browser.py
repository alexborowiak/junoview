# ruff: noqa: F811
"""What is dragged to an edge scrolls what it is in, and files ticked in File
control go together, in Chromium.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

from workspace_browser_helpers import (  # noqa: F401
    app,
    board,
    browser,
    middle,
    notes,
    project,
    rect,
    show,
    talk,
)


def _grab(pg, x, y):
    pg.mouse.move(x, y)
    pg.mouse.down()
    pg.mouse.move(x + 8, y + 6, steps=3)


def test_a_note_held_at_the_foot_scrolls_the_page(app):
    pg = app([notes("Notes")])
    show(pg, "Notes", ".jn-card")
    top = "document.querySelector('.jn-main').scrollTop"
    x, y = middle(pg, ".jn-card", 4)
    _grab(pg, x, y)
    pg.mouse.move(x, 500, steps=4)
    pg.wait_for_timeout(300)
    assert pg.evaluate(top) == 0, "it scrolled in the middle of the page"
    pg.mouse.move(x, 793, steps=4)
    pg.wait_for_timeout(800)
    down = pg.evaluate(top)
    assert down > 200, "held at the foot, the page did not move"
    pg.mouse.move(x, 500, steps=3)
    pg.wait_for_timeout(100)
    still = pg.evaluate(top)
    pg.wait_for_timeout(300)
    assert pg.evaluate(top) == still
    pg.keyboard.press("Escape")
    pg.mouse.up()


def test_an_object_held_at_the_edge_moves_a_board(app):
    pg = app([board("Ideas")])
    show(pg, "Ideas")
    at = ("() => {const r=document.querySelector('#deck-stage .slide')"
          ".getBoundingClientRect();return [r.x,r.y];}")
    was = pg.evaluate(at)
    x, y = middle(pg, ".annot-layer .an-item", 5)
    pg.mouse.click(x, y)
    pg.wait_for_timeout(300)
    _grab(pg, x, y)
    sx, sy, sw, sh = rect(pg, ".deck-stage")
    pg.mouse.move(sx + sw - 4, y, steps=5)
    pg.wait_for_timeout(700)
    now = pg.evaluate(at)
    box = rect(pg, ".annot-layer .an-item.sel")
    pg.mouse.up()
    pg.wait_for_timeout(300)
    assert now[0] < was[0] - 150, (was, now)
    assert abs(now[1] - was[1]) < 2
    # it is under the hand that holds it, not left behind by the board
    assert box[0] < sx + sw - 4 < box[0] + box[2], box


# --------------------------------------------------- files, several at once


FILES = ("() => [...document.querySelectorAll('#deck-folder .fdp-files "
         ".fdp-tick')].filter(t=>t.checked)"
         ".map(t=>t.dataset.key.replace('d:Climate - ',''))")
IN = """() => [...document.querySelectorAll(
  '#deck-folder .fdp-files .fdp-row[data-folder]')]
  .filter(e=>e.dataset.folder).map(e=>e.dataset.nm)"""


def _file(pg, name):
    x, y, w, h = rect(pg, f'#deck-folder .fdp-row[data-nm="{name}"]')
    return [x + min(200, w / 2), y + h / 2]


def _project(app):
    pg = app(project("Climate", [talk(f"Talk {i}", 2) for i in range(1, 9)]))
    show(pg, "Climate", "#deck-folder .fdp-row")
    return pg


def _with(pg, key, name):
    if key:
        pg.keyboard.down(key)
    pg.mouse.click(*_file(pg, name))
    if key:
        pg.keyboard.up(key)
    pg.wait_for_timeout(250)


def test_ctrl_and_shift_click_tick_files(app):
    pg = _project(app)
    _with(pg, None, "Talk 2")
    assert pg.evaluate(FILES) == [], "one file picked is not ticked"
    _with(pg, "Control", "Talk 4")
    assert pg.evaluate(FILES) == ["Talk 2", "Talk 4"]
    _with(pg, None, "Talk 3")
    _with(pg, "Shift", "Talk 6")
    assert pg.evaluate(FILES) == ["Talk 3", "Talk 4", "Talk 5", "Talk 6"]
    pg.keyboard.press("Control+a")
    pg.wait_for_timeout(250)
    assert len(pg.evaluate(FILES)) == 8
    # Escape is the ticks' first, and File control's after that
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    assert pg.evaluate(FILES) == []
    assert pg.evaluate("!!document.querySelector('#deck-folder')")


def test_shift_on_a_tick_box_ticks_the_run(app):
    pg = _project(app)

    def box(name, shift=False):
        x, y, w, h = rect(pg, "#deck-folder .fdp-tick"
                              f"[data-key='d:Climate - {name}']")
        if shift:
            pg.keyboard.down("Shift")
        pg.mouse.click(x + w / 2, y + h / 2)
        if shift:
            pg.keyboard.up("Shift")
        pg.wait_for_timeout(250)

    box("Talk 2")
    box("Talk 5", shift=True)
    assert pg.evaluate(FILES) == ["Talk 2", "Talk 3", "Talk 4", "Talk 5"]
    # taken off the same way, and the ticks outside the run stay
    box("Talk 4")
    box("Talk 3", shift=True)
    assert pg.evaluate(FILES) == ["Talk 2", "Talk 5"]


def test_ticked_files_are_dragged_together(app):
    pg = _project(app)
    pg.evaluate("""() => {[...document.querySelectorAll('button')].find(b=>
      /^\\+?\\s*Folder$/.test(b.textContent.trim())
      &&b.getClientRects().length).click();}""")
    pg.wait_for_timeout(500)
    pg.keyboard.type("Old")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(800)
    _with(pg, None, "Talk 2")
    _with(pg, "Control", "Talk 5")
    x, y = _file(pg, "Talk 5")
    _grab(pg, x, y)
    says = pg.evaluate("document.querySelector('.fdp-ghost').textContent")
    # over a file beside them, nothing is marked: they are there already
    pg.mouse.move(*_file(pg, "Talk 7"), steps=4)
    pg.wait_for_timeout(100)
    marked = pg.evaluate("document.querySelectorAll('.fdp-drop-in').length")
    fx, fy = middle(pg, "#deck-folder .fdp-files .pjt-dir")
    pg.mouse.move(fx, fy, steps=5)
    pg.wait_for_timeout(100)
    on = pg.evaluate("document.querySelector('.fdp-drop-in').dataset.key")
    pg.mouse.up()
    pg.wait_for_timeout(700)
    assert says == "2 files" and marked == 0 and on == "p:Old"
    assert pg.evaluate(IN) == ["Talk 2", "Talk 5"]
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(700)
    assert pg.evaluate(IN) == [], "not one step"


def test_find_on_file_control_opens_a_file_by_its_name(app):
    pg = _project(app)
    pg.keyboard.press("Control+f")
    pg.wait_for_timeout(400)
    pg.keyboard.type("talk 7")
    pg.wait_for_timeout(400)
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(1200)
    assert pg.evaluate("SemApp.deckState().name") == "Climate - Talk 7"


def test_back_leaves_file_control_for_the_file_before_it(app):
    pg = _project(app)
    for name in ("Climate - Talk 2", "Climate - Talk 3"):
        show(pg, name)
    show(pg, "Climate", "#deck-folder .fdp-row")
    pg.evaluate("history.back()")
    pg.wait_for_timeout(1200)
    assert pg.evaluate(
        "[SemApp.deckState().name,!!document.querySelector("
        "'#deck-folder:not([hidden])')]") == ["Climate - Talk 3", False]
