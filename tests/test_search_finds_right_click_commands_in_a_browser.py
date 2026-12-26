# ruff: noqa: F811
"""Command search finds the right-click commands, in a browser, and a
command the selection does not allow says what to select.

Turn into a chart, Paste with links, Pinned to, a caption's tie and
reference are right-click only. The search builds the right-click menu for
the selection without showing it and lists its rows; a right-click command
the selection does not offer, or a ribbon control the selection has put
away, is listed greyed with "Select a table first" in place of where it
lives, and choosing it says so in a toast.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)

PIC = {"k": "image", "x": 80, "y": 70, "w": 10, "h": 17, "src": SQUARE}
DECK = [{"layout": "blank", "sid": "s0", "annots": [
    PIC,
    {"k": "table", "x": 5, "y": 20, "w": 40,
     "rows": [["Name", "Value"], ["alpha", "1"], ["beta", "2"]]}]}]

ANNOTS = ("window.SemDeckParse("
          "window.SemDeckFileHtml())"
          ".presentations[0].slides[0].annots")

ROWS = """[...document.querySelectorAll('#rbn-search-list > *')].map(r=>({
  t:(r.querySelector('.rbn-search-t')||r).textContent.trim(),
  w:(r.querySelector('.rbn-search-w')||{textContent:''}).textContent.trim(),
  need:r.classList.contains('is-need')}))"""


def pick(pg, which):
    """Select the picture or the table by a real press on it."""
    test = "e.querySelector('table')" if which == "table" \
        else "e.querySelector('img')"
    pg.evaluate("""(()=>{const t=[...document.querySelectorAll(
      '.annot-layer .an-item')].find(e=>%s);
      const r=t.getBoundingClientRect();
      for(const k of ['mousedown','mouseup','click'])
        t.dispatchEvent(new MouseEvent(k,{bubbles:true,clientX:r.x+5,
          clientY:r.y+5}));})()""".replace("%s", test))
    pg.wait_for_timeout(300)


def search(pg, words):
    pg.click("#rbn-search-in")
    pg.keyboard.type(words)
    pg.wait_for_timeout(400)
    return pg.evaluate(ROWS)


def test_turn_into_a_chart_says_select_a_table_then_runs(open_deck):
    pg = open_deck(DECK)
    rows = search(pg, "turn into a chart")
    assert not any(r["t"] == "No command" for r in rows), rows
    dim = [r for r in rows if r["t"] == "Turn into a chart"]
    assert dim and dim[0]["need"] and dim[0]["w"] == "Select a table first", rows
    # choosing the greyed row says what to do, and changes nothing
    n0 = len(pg.evaluate(ANNOTS))
    i = rows.index(dim[0])
    pg.evaluate(f"document.querySelectorAll('#rbn-search-list > *')[{i}]"
                ".click()")
    pg.wait_for_timeout(300)
    assert "Select a table first" in pg.evaluate(
        "document.getElementById('deck-toast').textContent")
    assert len(pg.evaluate(ANNOTS)) == n0
    pg.keyboard.press("Escape")
    # with the table selected it is the right-click row itself, and works
    pick(pg, "table")
    rows = search(pg, "turn into a chart")
    live = [r for r in rows if r["t"] == "Turn into a chart"]
    assert live and not live[0]["need"], rows
    assert live[0]["w"].startswith("Right-click"), live
    i = rows.index(live[0])
    pg.evaluate(f"document.querySelectorAll('#rbn-search-list > *')[{i}]"
                ".click()")
    pg.wait_for_timeout(600)
    deck = pg.evaluate(ANNOTS)
    assert len(deck) == n0 + 1
    assert deck[-1]["k"] == "chart" and deck[-1]["cats"] == ["alpha", "beta"]


def test_pinned_to_is_found_and_pins(open_deck):
    pg = open_deck(DECK)
    rows = search(pg, "pinned")
    assert any(r["need"] and r["w"] == "Select one object first"
               for r in rows), rows
    pg.keyboard.press("Escape")
    pick(pg, "image")
    rows = search(pg, "bottom right")
    hit = [r for r in rows if r["t"] == "Bottom right" and not r["need"]]
    assert hit and "pinned to" in hit[0]["w"], rows
    for _ in range(rows.index(hit[0])):
        pg.keyboard.press("ArrowDown")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(500)
    assert pg.evaluate(ANNOTS)[0].get("anch") == "br"
    # the real right-click menu still opens after being built unshown
    pg.evaluate("""(()=>{const l=document.querySelector('.annot-layer');
      const r=l.getBoundingClientRect();
      l.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,
        cancelable:true,clientX:r.x+r.width/2,clientY:r.y+r.height/2}));})()""")
    pg.wait_for_timeout(300)
    assert pg.evaluate("!!document.getElementById('canvas-menu')"
                       "&&document.getElementById('canvas-menu').isConnected")


def test_paste_with_links_and_a_put_away_ribbon_control(open_deck):
    pg = open_deck(DECK)
    rows = search(pg, "paste with links")
    hit = [r for r in rows if r["t"] == "Paste with links"]
    assert hit and hit[0]["need"], rows
    assert hit[0]["w"] == "Copy an object first", rows
    pg.keyboard.press("Escape")
    # the Table group's Column types, with a picture selected
    pick(pg, "image")
    rows = search(pg, "column types")
    hit = [r for r in rows if r["t"] == "Column types"]
    assert hit and hit[0]["need"] and hit[0]["w"] == "Select a table first", \
        rows
    # and with the table selected it is an ordinary command
    pg.keyboard.press("Escape")
    pick(pg, "table")
    rows = search(pg, "column types")
    hit = [r for r in rows if r["t"] == "Column types"]
    assert hit and not hit[0]["need"], rows


def test_an_animation_is_found_with_nothing_selected(open_deck):
    pg = open_deck(DECK)
    for name in ("Swing", "Typewriter", "Paint style"):
        rows = search(pg, name)
        assert rows[0] == {"t": name, "need": True,
                           "w": "Select an object first"}, rows
        pg.keyboard.press("Escape")
    # selected, it is the command, and says where it is
    pick(pg, "image")
    rows = search(pg, "Swing")
    assert not rows[0]["need"]
    assert rows[0]["w"] == "Animation panel › Motion", rows
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(500)
    assert pg.evaluate(ANNOTS)[0].get("motion") == "swing"
