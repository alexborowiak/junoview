# ruff: noqa: F811
"""A table of ours comes back from its .pptx as it went.

Read back, every cell of a table must keep its own word colour (the white
words of an accent header and of a dark cell) and its own rules, which come
from the cells' rules. On the slide a table's rules must not follow the
words' colour where a dark fill makes the words white, since the .pptx
draws them all in one colour.

Opt-in (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64

import pytest

from app_browser_helpers import app, chromium, pptx_of


def _table(x, y, **kw):
    t = {"k": "table", "x": x, "y": y, "w": 40, "h": 30, "size": 2.4,
         "color": "#222222",
         "rows": [["Name", "Days", "Rain"], ["Perth", "12", "3"],
                  ["Hobart", "30", "9"]]}
    t.update(kw)
    return t


TALK = {"name": "talk", "slides": [{"layout": "blank", "sid": "s0",
    "bg": "#ffffff", "annots": [
        _table(4, 4, thead=1, tstyle="accent",
               fills=[["", "", ""], ["", "#10243a", ""], ["", "", ""]],
               # cells with words of their own colour (as a .pptx gives)
               inks=[["", "", ""], ["", "", "#cc0000"],
                     ["#0a7d32", "", ""]]),
        _table(52, 4, grid=0),
        _table(4, 52, line="#cc0000", band=1)]}]}
CELLS = """i=>[...document.querySelectorAll('.annot-layer .an-table')][i]
  .querySelectorAll('td,th')"""
READ = """i=>[...(""" + CELLS + """)(i)].map(c=>{const s=getComputedStyle(c);
  return [s.color,s.borderTopColor,s.borderTopWidth];})"""


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def test_a_dark_cells_rules_are_the_tables(browser, tmp_path):
    with app(browser, tmp_path, [TALK]) as pg:
        got = pg.evaluate(READ, 0)
        dark, plain = got[4], got[3]
        assert dark[0] == "rgb(255, 255, 255)" or dark[0] != plain[0]
        assert dark[1] == plain[1] == "rgb(34, 34, 34)", got
        # the header's words are its own, its rules the table's
        assert got[0][1] == plain[1]


def test_what_went_out_comes_back(browser, tmp_path):
    with app(browser, tmp_path, [TALK]) as pg:
        was = [pg.evaluate(READ, i) for i in range(3)]
        z = pptx_of(pg)
        buf = io_bytes(z)
        n = pg.evaluate("""async b=>{const bin=atob(b),u=new Uint8Array(
          bin.length);for(let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i);
          const n=await window.SemDeckImportPptxFiles([new File([u],
            'back.pptx')]);await new Promise(r=>setTimeout(r,1200));
          return n;}""", base64.b64encode(buf).decode())
        assert n == 1
        pg.wait_for_timeout(800)
        assert pg.evaluate("SemApp.deckPres().name").startswith("back")
        back = [pg.evaluate(READ, i) for i in range(3)]
        for i in range(3):
            assert [c[0] for c in back[i]] == [c[0] for c in was[i]], i
            assert [c[1] for c in back[i]] == [c[1] for c in was[i]], i
            if i != 1:      # (a table with no rules has a weight of none)
                assert [round(float(c[2][:-2]), 1) for c in back[i]] == [
                    round(float(c[2][:-2]), 1) for c in was[i]], i
        tb = pg.evaluate("SemApp.deckPres().slides[0].annots"
                         ".filter(a=>a.k==='table')")
        assert tb[1].get("grid") == 0
        assert tb[2].get("line") == "#cc0000"
        assert "line" not in tb[0] and tb[0].get("grid") != 0
        assert tb[0]["color"] == "#222222"
        pg.screenshot(path=str(tmp_path / "back.png"))


def io_bytes(z):
    import io
    import zipfile
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as w:
        for n in z.namelist():
            w.writestr(z.getinfo(n), z.read(n))
    return out.getvalue()
