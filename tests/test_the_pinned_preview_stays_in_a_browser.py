"""File control's preview, once it is pinned below, is there whatever is
picked: with nothing picked it says what to do, and for a file with nothing in
it, it says so under that file's name. Unpin, and a second press of the
button, take it away.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import pytest

from app_browser_helpers import app, chromium


def _pres(name, *words):
    return {"name": name, "slides": [{"layout": "blank", "panes": [],
            "annots": [{"k": "text", "x": 10, "y": 10, "w": 50, "size": 6,
                        "text": w} for w in words]}]}


PROJECT = {"name": "Climate", "kind": "binder", "slides": [],
           "members": [{"deck": "Climate - Intro", "own": 1},
                       {"deck": "Climate - Draft", "own": 1}],
           "files": [{"id": "f1", "path": "empty.txt", "type": "text/plain",
                      "text": ""},
                     {"id": "f2", "path": "plan.txt", "type": "text/plain",
                      "text": "Three things to do"}]}
RECORDS = [PROJECT, _pres("Climate - Intro", "Hello"),
           _pres("Climate - Draft")]
#: the pinned preview as it reads, or None: [its headings, the rest, buttons]
SAYS = """()=>{const p=document.querySelector('#fdp-pv');if(!p) return null;
  const t=q=>[...p.querySelectorAll(q)].map(e=>e.textContent.trim());
  return {heads:t('.fdp-pv-h b'),kinds:t('.fdp-pv-h .fdp-pv-say'),
    none:t('.fdp-none'),slides:p.querySelectorAll('.fdp-tile').length,
    open:t('.fdp-pv-h button').filter(b=>b==='Open').length};}"""


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def _pick(pg, key):
    """one press of the mouse on that row: two would open the file"""
    x, y = pg.evaluate("""k=>{const r=document.querySelector(
      '#deck-folder :is(.ct-row,.pjt-row)[data-key="'+k+'"]');
      const b=(r.querySelector('.ct-go')||r).getBoundingClientRect();
      return [b.x+Math.min(60,b.width/2),b.y+b.height/2];}""", key)
    pg.mouse.click(x, y)
    pg.wait_for_timeout(600)
    return pg.evaluate(SAYS)


def test_pinned_it_stays_whatever_is_picked(browser, tmp_path):
    with app(browser, tmp_path, RECORDS, name="Climate",
             wait="#deck-folder") as pg:
        assert pg.evaluate(SAYS) is None
        pg.click("#fdp-pv-btn")
        pg.wait_for_timeout(300)
        assert pg.evaluate(SAYS) == {
            "heads": [], "none": [], "slides": 0, "open": 0,
            "kinds": ["Pick a file to see what is in it."]}
        got = {k: _pick(pg, k) for k in (
            "d:Climate - Intro", "d:Climate - Draft", "f:f1", "f:f2")}
        assert got["d:Climate - Intro"]["heads"] == ["Intro"]
        assert got["d:Climate - Intro"]["slides"] == 1
        assert got["d:Climate - Draft"] == {
            "heads": ["Draft"], "kinds": ["Presentation"], "slides": 0,
            "none": ["Nothing in it yet."], "open": 1}
        assert got["f:f1"]["heads"] == ["empty.txt"]
        assert got["f:f1"]["none"] == ["Nothing in it yet."]
        assert got["f:f2"]["heads"] == ["plan.txt"]
        assert got["f:f2"]["none"] == []
        # a second press of its button takes it away, and so does Unpin
        pg.click("#fdp-pv-btn")
        pg.wait_for_timeout(200)
        assert pg.evaluate(SAYS) is None
        pg.click("#fdp-pv-btn")
        pg.wait_for_timeout(200)
        assert pg.evaluate(SAYS)["heads"] == ["plan.txt"]
        pg.click("#fdp-pv .fdp-pv-unpin")
        pg.wait_for_timeout(200)
        assert pg.evaluate(SAYS) is None
        assert pg.evaluate("document.getElementById('fdp-pv-btn')"
                           ".getAttribute('aria-pressed')") == "false"
