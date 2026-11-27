# ruff: noqa: F811
"""Custom shows keep their slides, say their length, and the chosen one is
remembered, in a browser.

A slide naming no shows is in every one, and its menu ticks every one. A
click on one ticked show takes the slide out of that show alone.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    open_deck,
)

DECK = [
    {"layout": "blank", "sid": "s0", "annots": [
        {"k": "image", "x": 70, "y": 60, "w": 10, "h": 17, "src": SQUARE}]},
    {"layout": "blank", "sid": "s1", "annots": []},
    {"layout": "blank", "sid": "s2", "annots": []},
]

SLIDES = ("window.SemDeckParse("
          "window.SemDeckFileHtml())"
          ".presentations[0]")


def film_menu(pg, row):
    pg.evaluate("""(i) => {const r=document.querySelectorAll(
      '#film-list .film-row')[i];r.dispatchEvent(new MouseEvent('contextmenu',
      {bubbles:true,clientX:100,clientY:300}));}""", row)
    pg.wait_for_timeout(400)


def rows(pg):
    return pg.evaluate("[...document.querySelectorAll('#film-menu button')]"
                       ".map(b=>b.textContent.trim())")


def new_show(pg, name):
    pg.evaluate("document.getElementById('rbn-tab-present').click()")
    pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('pr-newversion').click()")
    pg.wait_for_timeout(300)
    pg.evaluate("""(n)=>{const i=[...document.querySelectorAll('input')]
      .filter(x=>x.offsetParent&&x.type!=='hidden').pop();
      i.value=n;i.dispatchEvent(new Event('input',{bubbles:true}));
      i.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}));
    }""", name)
    pg.wait_for_timeout(400)


def test_one_show_out_leaves_the_others_and_a_show_says_its_length(open_deck):
    pg = open_deck(DECK)
    new_show(pg, "Short")
    new_show(pg, "Long")
    cuts = pg.evaluate(SLIDES)["cuts"]
    assert sorted(v["name"] for v in cuts.values()) == ["Long", "Short"]
    short = [k for k, v in cuts.items() if v["name"] == "Short"][0]
    film_menu(pg, 1)
    r = rows(pg)
    assert "✓ Short" in r and "✓ Long" in r
    pg.evaluate("[...document.querySelectorAll('#film-menu button')]"
                ".find(b=>b.textContent.trim()==='✓ Short').click()")
    pg.wait_for_timeout(400)
    sl = pg.evaluate(SLIDES)["slides"][1]
    # out of Short, still in Long
    assert short not in sl.get("cuts", []) and len(sl["cuts"]) == 1
    film_menu(pg, 1)
    r = rows(pg)
    assert "Short" in r and "✓ Long" in r
    # back into Short: in every show again, so naming none
    pg.evaluate("[...document.querySelectorAll('#film-menu button')]"
                ".find(b=>b.textContent.trim()==='Short').click()")
    pg.wait_for_timeout(400)
    assert "cuts" not in pg.evaluate(SLIDES)["slides"][1]
    # take slide 3 out of Short; Short is two slides long, Long three
    film_menu(pg, 2)
    pg.evaluate("[...document.querySelectorAll('#film-menu button')]"
                ".find(b=>b.textContent.trim()==='✓ Short').click()")
    pg.wait_for_timeout(400)
    tips = pg.evaluate("[...document.querySelectorAll('#pr-version-strip "
                       "button')].map(b=>b.title)")
    assert any(t.startswith("Short: 2 slides") for t in tips), tips
    assert any(t.startswith("Long: 3 slides") for t in tips), tips


def test_the_chosen_show_is_remembered(open_deck):
    pg = open_deck(DECK)
    new_show(pg, "Short")          # creating one chooses it
    key = pg.evaluate("Object.keys(localStorage).find(k=>"
                      "k.indexOf('jv-show:')===0)")
    assert key and pg.evaluate(f"localStorage.getItem({key!r})") == "k1"
