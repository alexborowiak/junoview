# ruff: noqa: F811
"""Every type of chart, from the gallery to the .pptx, in a browser.

A real mouse on Objects > Chart at the usual window widths: every type
placed and its picture measured (no overlapping words, none off the chart,
readable on a dark page and a light one), the pane's legend places and axis
limits, the numbers of a waterfall, a histogram and a box plot, the same
drawing in the editor, the strip, the show, the print and the HTML export,
and the .pptx read back.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64
import json
from pathlib import Path

import pytest

from junoview.notebook.pptx_read import read_pptx
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401
from test_linked_pictures_and_the_link_pop_up_in_a_browser import (  # noqa: F401
    SQUARE,
    _click,
    open_deck,
)

PIC = {"k": "image", "x": 97, "y": 95, "w": 2, "h": 3.5, "src": SQUARE}
REG = ["North", "South east", "Yorkshire and the Humber", "Wales"]
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug"]
S3 = [{"name": "Rain", "ys": [12, 30, 18, 25], "err": [1, 2, 1.5, 2]},
      {"name": "Snow", "ys": [5, 8, 2, 4]},
      {"name": "Wind", "ys": [3, 9, 4, 6]}]
A3 = [{"name": "Wind", "ys": [12, 14, 18, 22, 20, 26, 31, 30]},
      {"name": "Solar", "ys": [3, 4, 8, 12, 17, 19, 18, 15]},
      {"name": "Gas", "ys": [30, 28, 24, 20, 17, 12, 11, 14]}]
BOX = [{"name": "Control", "ys": [4.1, 4.6, 5, 5.2, 5.3, 5.6, 5.9, 9.1]},
       {"name": "Low dose", "ys": [5.4, 5.9, 6.3, 6.6, 6.8, None, 7.4, 8.6]},
       {"name": "High dose", "ys": [6, 7.2, 7.9, 8.3, 8.6, 8.8, 11, 2]}]
VALS = [{"name": "Height", "ys": [152, 158, 161, 163, 164, 166, 167, 168, 169,
                                  170, 170, 171, 172, 173, 175, 176, 178,
                                  181, 186, 199]}]
WF = [{"name": "Change", "ys": [100, 45, -12, -38, None],
       "tot": [1, 0, 0, 0, 1]}]
WFC = ["Opening balance", "Sales", "Refunds", "Cost of sales", "Closing"]


def _ch(ct, cats, series, **k):
    a = {"k": "chart", "ct": ct, "x": 3, "y": 4, "w": 92, "h": 88,
         "cats": cats, "series": json.loads(json.dumps(series))}
    a.update(k)
    return a


KINDS = {
    "hbar": _ch("hbar", REG, S3, labels=1, title="Rain by region",
                xlab="Region", ylab="mm"),
    "hbar stacked": _ch("hbar", REG, [S3[1], S3[2]], stack=1, labels=1),
    "hbar shares": _ch("hbar", REG, S3, stack="pct", labels=1,
                       legpos="right"),
    "hbar upwards": _ch("hbar", REG, S3, rev=1, legpos="left"),
    "area": _ch("area", MON, A3, title="Generation", legpos="top"),
    "area stacked": _ch("area", MON, A3, stack=1, labels=1, ylab="GW",
                        xlab="Month"),
    "histogram": _ch("hist", [], VALS, labels=1, title="Heights",
                     xlab="cm", ylab="People"),
    "two histograms": _ch("hist", [], [VALS[0], {
        "name": "Second", "ys": [v + 9 for v in VALS[0]["ys"]]}], binw=10,
        legpos="inside"),
    "box": _ch("box", [], BOX, labels=1, mean=1, ylab="mmol"),
    "waterfall": _ch("waterfall", WFC, WF, labels=1, title="Cash"),
    "doughnut": _ch("doughnut", REG, S3[:1], labels=1, legpos="right"),
    "two rings": _ch("doughnut", REG, S3[:2], labels=1, legpos="left"),
    "limits": _ch("bar", ["A", "B", "C", "D"], S3[:2], ymin=4, ymax=20,
                  legpos="top"),
    "log scatter": _ch("scatter", ["1", "10", "100", "1000"],
                       [{"name": "S", "ys": [1, 3, 9, 30]}], xlog=1, ylog=1),
}


def _deck(keys, bg=None):
    out = []
    for i, k in enumerate(keys):
        s = {"layout": "blank", "sid": f"s{i}",
             "annots": [dict(KINDS[k])] + ([PIC] if not i else [])}
        if bg:
            s["bg"] = bg
        out.append(s)
    return out


ANNOTS = "SemApp.deckPres().slides[0].annots"
MOUSE = """(sel=>{const b=typeof sel==='string'?document.querySelector(sel):sel;
  const r=b.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})"""


def _press(pg, sel):
    pg.mouse.click(*pg.evaluate(MOUSE, sel))
    pg.wait_for_timeout(300)


def _tab(pg, name):
    pg.evaluate(f"document.querySelector('.rbn-tab[data-tab={name}]').click()")
    pg.wait_for_timeout(350)


def _pane(pg, i=0):
    _click(pg, i)
    _tab(pg, "object")
    pg.evaluate("document.getElementById('fmt-chart').click()")
    pg.wait_for_selector("#chartpane-body .ck-tile")
    pg.wait_for_timeout(200)


def _button(pg, words, where="#chartpane"):
    xy = pg.evaluate("""([w,s])=>{const b=[...document.querySelectorAll(
      s+' button')].find(x=>x.textContent.trim()===w&&x.offsetParent!==null);
      if(!b) return null;b.scrollIntoView({block:'center'});
      const r=b.getBoundingClientRect();
      return [r.x+r.width/2,r.y+r.height/2]}""", [words, where])
    assert xy, words
    pg.mouse.click(*xy)
    pg.wait_for_timeout(300)


def _type(pg, label, words):
    sel = f"#chartpane input[aria-label='{label}']"
    pg.evaluate(f"document.querySelector(\"{sel}\").scrollIntoView("
                "{block:'center'})")
    pg.click(sel)
    pg.keyboard.press("Control+a")
    pg.keyboard.type(words) if words else pg.keyboard.press("Delete")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)


def _toast(pg):
    return pg.evaluate("(t=>t.hidden?'':t.textContent)("
                       "document.getElementById('deck-toast'))")


# ------------------------------------------------------------- the gallery


@pytest.mark.parametrize("width", [1300, 1200, 1100])
def test_the_gallery_opens_whole_under_the_ribbons_button(open_deck, width):
    pg = open_deck([{"layout": "blank", "sid": "s0", "annots": [PIC]}])
    pg.set_viewport_size({"width": width, "height": 800})
    pg.evaluate("document.getElementById('rbn-tab-images').click()")
    pg.wait_for_timeout(600)
    rows = pg.evaluate("""new Set([...document.querySelectorAll(
      '#edit-tools .rbn-grp')].filter(g=>g.getClientRects().length)
      .map(g=>Math.round(g.getBoundingClientRect().top))).size""")
    assert rows == 1                       # never a second row
    if not pg.evaluate("document.getElementById('dc-chart')"
                       ".getClientRects().length"):
        pg.evaluate("document.getElementById('dc-chart').click()")
        pg.wait_for_timeout(300)
    else:
        _press(pg, "#dc-chart")
    got = pg.evaluate("""(()=>{const m=document.getElementById(
      'chart-gallery').getBoundingClientRect();
      const t=[...document.querySelectorAll('#chart-gallery .ck-tile')];
      return {box:[m.left,m.top,m.right,m.bottom],w:innerWidth,h:innerHeight,
        n:t.length,words:t.map(b=>b.textContent.trim()),
        pics:t.every(b=>b.querySelector('svg').getBoundingClientRect()
          .width>40),
        cut:t.filter(b=>b.scrollWidth>b.clientWidth+1).length,
        cols:new Set(t.map(b=>Math.round(b.getBoundingClientRect().left)))
          .size}})()""")
    left, top, right, bottom = got["box"]
    assert left >= 0 and top >= 0
    assert right <= got["w"] and bottom <= got["h"]
    assert got["n"] == 16 and got["cols"] == 4 and got["pics"]
    assert got["cut"] == 0 and all(got["words"])
    # the arrows walk the tiles, Escape puts the gallery away
    pg.wait_for_timeout(100)
    pg.keyboard.press("ArrowRight")
    pg.keyboard.press("ArrowDown")
    assert pg.evaluate("document.activeElement.dataset.kind") == "hbar-s"
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)
    assert not pg.evaluate("!!document.getElementById('chart-gallery')")
    assert pg.evaluate(f"{ANNOTS}.length") == 1


def test_every_type_is_placed_with_numbers_of_its_own(open_deck):
    pg = open_deck([{"layout": "blank", "sid": "s0", "annots": [PIC]}])
    pg.evaluate("document.getElementById('rbn-tab-images').click()")
    pg.wait_for_timeout(400)
    kinds = pg.evaluate("""(()=>{document.getElementById('dc-chart').click();
      const k=[...document.querySelectorAll('#chart-gallery .ck-tile')]
        .map(b=>b.dataset.kind);
      document.getElementById('dc-chart').click();return k})()""")
    assert len(kinds) == 16
    # a second press of the button puts the gallery away
    assert not pg.evaluate("!!document.getElementById('chart-gallery')")
    pg.wait_for_timeout(200)
    seen = {}
    for k in kinds:
        pg.evaluate("document.getElementById('dc-chart').click()")
        pg.wait_for_selector(f"#chart-gallery .ck-tile[data-kind='{k}']")
        pg.wait_for_timeout(60)
        _press(pg, f"#chart-gallery .ck-tile[data-kind='{k}']")
        pg.wait_for_function("!!document.getElementById('chart-data')")
        a = pg.evaluate(f"{ANNOTS}.slice(-1)[0]")
        seen[k] = [a["ct"], a.get("stack", "")]
        svg = pg.evaluate("document.querySelector('.annot-layer "
                          ".an-chart:last-of-type svg')?.outerHTML||"
                          "[...document.querySelectorAll('.annot-layer "
                          ".an-chart svg')].pop().outerHTML")
        assert "NaN" not in svg and "undefined" not in svg, k
        assert "No data" not in svg, k
        assert svg.count("<rect") + svg.count("<path") + svg.count(
            "<circle") + svg.count("<polygon") >= 3, k
        # one Escape closes the numbers: the gallery left none behind it
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(150)
        assert not pg.evaluate("!!document.getElementById('chart-data')"), k
        pg.evaluate("document.querySelector('.annot-layer').click()")
        pg.wait_for_timeout(60)
    assert seen["hbar-s"] == ["hbar", 1] and seen["area-p"] == ["area", "pct"]
    assert seen["bar"] == ["bar", ""] and seen["box"] == ["box", ""]
    assert len({tuple(v) for v in seen.values()}) == 16


def test_a_table_becomes_the_type_picked(open_deck):
    pg = open_deck([{"layout": "blank", "sid": "s0", "annots": [PIC, {
        "k": "table", "x": 5, "y": 20, "w": 40, "rows": [
            ["Step", "Cash", "Total"], ["Open", "10", "yes"],
            ["Sales", "5", ""], ["Close", "", "yes"]]}]}])
    pg.evaluate("""(()=>{const t=[...document.querySelectorAll(
      '.annot-layer .an-item')].find(e=>e.querySelector('table'));
      const r=t.getBoundingClientRect();
      for(const k of ['mousedown','mouseup','click'])
        t.dispatchEvent(new MouseEvent(k,{bubbles:true,clientX:r.x+5,
          clientY:r.y+5}));})()""")
    pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('rbn-tab-images').click()")
    pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('dc-chart').click()")
    pg.wait_for_timeout(200)
    _press(pg, "#chart-gallery .ck-tile[data-kind='waterfall']")
    a = pg.evaluate(f"{ANNOTS}.slice(-1)[0]")
    assert a["ct"] == "waterfall" and a["cats"] == ["Open", "Sales", "Close"]
    assert a["series"] == [{"name": "Cash", "ys": [10, 5, None],
                            "tot": [1, 0, 1]}]
    assert not pg.evaluate("!!document.getElementById('chart-data')")


def test_a_right_click_picks_the_type_too(open_deck):
    pg = open_deck([{"layout": "blank", "sid": "s0", "annots": [
        PIC, _ch("bar", ["A", "B"], [{"name": "S", "ys": [1, 9]}], w=60)]}])
    xy = pg.evaluate(MOUSE, ".annot-layer .an-chart")
    pg.mouse.click(*xy)
    pg.wait_for_timeout(300)
    pg.mouse.click(*xy, button="right")
    pg.wait_for_timeout(400)
    _button(pg, "Chart type", "#canvas-menu")
    assert pg.evaluate("document.querySelector('#chart-gallery .ck-tile.on')"
                       ".dataset.kind") == "bar"
    _press(pg, "#chart-gallery .ck-tile[data-kind='hbar']")
    a = pg.evaluate(f"{ANNOTS}[1]")
    assert a["ct"] == "hbar" and a["series"][0]["ys"] == [1, 9]


# ------------------------------------------------------------- the picture

WORDS = """(()=>{const svg=document.querySelector('.annot-layer .an-chart svg');
  const b=svg.getBoundingClientRect();
  const lum=c=>{const m=c.match(/[\\d.]+/g).map(Number);
    const f=m.slice(0,3).map(v=>{v/=255;return v<=.03928?v/12.92
      :Math.pow((v+.055)/1.055,2.4)});return .2126*f[0]+.7152*f[1]+.0722*f[2]};
  const bg=lum(getComputedStyle(document.querySelector(
    '#deck-stage .slide')).backgroundColor);
  return {box:[b.left,b.top,b.right,b.bottom],
    words:[...svg.querySelectorAll('text')].filter(t=>t.textContent.trim())
      .map(t=>{const r=t.getBoundingClientRect(),l=lum(getComputedStyle(t)
        .fill);const hi=Math.max(l,bg),lo=Math.min(l,bg);
        return {t:t.textContent,r:[r.left,r.top,r.right,r.bottom],
          px:parseFloat(getComputedStyle(t).fontSize)*b.height/300,
          skel:!!t.closest('[data-part=skeleton]'),
          c:(hi+.05)/(lo+.05)}}),
    bad:/NaN|undefined/.test(svg.outerHTML)}})()"""


@pytest.mark.parametrize("bg", [None, "#ffffff"])
def test_words_do_not_touch_and_read_on_either_page(open_deck, bg):
    keys = list(KINDS)
    pg = open_deck(_deck(keys, bg))
    for i, k in enumerate(keys):
        pg.evaluate("document.querySelectorAll('#film-list .film-row')"
                    f"[{i}].click()")
        pg.wait_for_timeout(350)
        got = pg.evaluate(WORDS)
        assert not got["bad"], k
        left, top, right, bottom = got["box"]
        ws = got["words"]
        assert ws, k
        for w in ws:
            x0, y0, x1, y1 = w["r"]
            assert x0 >= left - 3 and x1 <= right + 3, (k, w)
            assert y0 >= top - 3 and y1 <= bottom + 3, (k, w)
            assert w["px"] >= 9, (k, w)      # readable at slide size
            if w["skel"]:
                assert w["c"] >= 3, (k, w)   # on this page
        for n, a in enumerate(ws):
            for b in ws[n + 1:]:
                # boxes are the line's, taller than its ink: a real overlap
                # is more than a hair of both
                ox = min(a["r"][2], b["r"][2]) - max(a["r"][0], b["r"][0])
                oy = min(a["r"][3], b["r"][3]) - max(a["r"][1], b["r"][1])
                h = min(a["r"][3] - a["r"][1], b["r"][3] - b["r"][1])
                assert not (ox > 2 and oy > h * 0.4), (k, a, b)


def test_the_colours_are_the_decks(open_deck):
    pg = open_deck(_deck(["waterfall", "doughnut", "box", "hbar"]))
    pg.evaluate("""(()=>{const p=SemApp.deckPres();
      p.tokens={c:{accent:'#aa1111',warm:'#11aa11',lift:'#1111aa',
        calm:'#aa11aa'}};})()""")
    got = pg.evaluate("""SemApp.deckPres().slides.map(s=>{
      const v=SemDeckChart.svg(s.annots[0],s);
      return [...new Set([...v.querySelectorAll('rect,path')].map(e=>
        e.getAttribute('fill')).filter(c=>/^#[0-9a-f]{6}$/.test(c||'')))]})""")
    assert got[0][:3] == ["#1111aa", "#aa1111", "#11aa11"]  # total, up, down
    assert got[1][:4] == ["#aa1111", "#11aa11", "#1111aa", "#aa11aa"]
    for g in got[2:]:
        assert set(g) == {"#aa1111", "#11aa11", "#1111aa"}


def test_the_same_drawing_everywhere(open_deck, tmp_path):
    keys = ["hbar", "area stacked", "histogram", "box", "waterfall",
            "two rings", "limits"]
    pg = open_deck(_deck(keys, "#ffffff"))
    pg.wait_for_timeout(1200)
    want = pg.evaluate("SemApp.deckPres().slides.map(s=>"
                       "SemDeckChart.svg(s.annots[0],s).outerHTML)")
    # the strip
    film = pg.evaluate("[...document.querySelectorAll('#film-list "
                       ".mini-it.is-chart svg')].map(s=>s.outerHTML)")
    assert film[:len(want)] == want
    names = pg.evaluate("[...document.querySelectorAll('#film-list "
                        ".film-row')].map(r=>r.textContent)")
    assert not any("empty slide" in n for n in names)
    # the pages of a PDF or a print
    pr = pg.evaluate("""(()=>{const r=SemDeckPrintRoot();
      const o=[...r.querySelectorAll('svg.an-chartsvg')].map(s=>s.outerHTML);
      r.remove();return o})()""")
    assert pr == want
    # the HTML export, opened on its own
    with pg.expect_download() as dl:
        pg.evaluate("document.getElementById('mi-html').click()")
    dst = tmp_path / "export.html"
    dst.write_bytes(Path(dl.value.path()).read_bytes())
    p2 = pg.context.new_page()
    p2.goto(dst.as_uri())
    p2.wait_for_timeout(1200)
    assert p2.evaluate("[...document.querySelectorAll('#print-root "
                       "svg.an-chartsvg')].map(s=>s.outerHTML)") == want
    p2.close()
    # the show
    pg.evaluate("document.querySelector('#dc-play').click()")
    pg.wait_for_timeout(1300)
    for w in want:
        assert w in pg.evaluate("[...document.querySelectorAll('#deck-stage "
                                ".an-chart svg')].map(s=>s.outerHTML)")
        pg.keyboard.press("ArrowRight")
        pg.wait_for_timeout(700)


# ---------------------------------------------------------------- the pane


def test_the_pane_shows_the_type_just_picked_and_the_legend_moves(open_deck):
    pg = open_deck([{"layout": "blank", "sid": "s0", "annots": [
        PIC, _ch("bar", REG, S3, w=60)]}])
    _pane(pg, 1)
    on = ("[...document.querySelectorAll('#chartpane .ck-tile.on')]"
          ".map(b=>b.dataset.kind).join()")
    assert pg.evaluate(on) == "bar"
    _press(pg, "#chartpane .ck-tile[data-kind='hbar-s']")
    # the type shown must not revert once the pane loses the keyboard
    assert pg.evaluate(on) == "hbar-s"
    assert pg.evaluate("document.activeElement.dataset.kind") == "hbar-s"
    assert pg.evaluate(f"{ANNOTS}[1].ct+{ANNOTS}[1].stack") == "hbar1"
    swatch = ("(()=>{const s=document.querySelector('.annot-layer .an-chart "
              "svg'),b=s.getBoundingClientRect();const r=[...s"
              ".querySelectorAll('rect[width=\"10\"][height=\"10\"]')]"
              ".map(x=>x.getBoundingClientRect());if(!r.length) return '';"
              "return [(r[0].left-b.left)/b.width,(r[0].top-b.top)/b.height,"
              "r.length]})()")
    at = {}
    for word in ("Top", "Right", "Left", "Inside", "None", "Bottom"):
        _button(pg, word)
        at[word] = pg.evaluate(swatch)
        assert pg.evaluate("[...document.querySelectorAll('#chartpane "
                           ".cp-btn.on')].some(b=>b.textContent==="
                           f"'{word}')"), word
    assert at["None"] == "" and at["Bottom"][1] > 0.85 > at["Top"][1]
    assert at["Top"][1] < 0.2 and at["Right"][0] > 0.75
    assert at["Left"][0] < 0.1 and at["Inside"][0] > 0.6
    assert at["Inside"][1] < 0.2 and at["Right"][2] == 3
    assert "legpos" not in pg.evaluate(f"{ANNOTS}[1]")   # where it always was


def test_the_axis_takes_limits_and_keeps_the_bars_inside(open_deck):
    pg = open_deck([{"layout": "blank", "sid": "s0", "annots": [
        PIC, _ch("bar", REG, S3[:2], w=60)]}])
    _pane(pg, 1)
    _type(pg, "Least, value axis", "4")
    _type(pg, "Most, value axis", "20")
    a = pg.evaluate(f"{ANNOTS}[1]")
    assert (a["ymin"], a["ymax"]) == (4, 20)
    got = pg.evaluate("""(()=>{
      const s=document.querySelector('.annot-layer .an-chart svg');
      const g=[...s.querySelectorAll('[data-part=skeleton] line')].map(l=>
        +l.getAttribute('y1'));
      return {top:Math.min(...g),
        bars:[...s.querySelectorAll('g[data-series] rect')].filter(r=>
          r.getAttribute('width')!=='10').map(r=>[+r.getAttribute('y'),
          +r.getAttribute('y')+ +r.getAttribute('height')])}})()""")
    assert got["bars"]
    for y0, y1 in got["bars"]:
        assert y0 >= got["top"] - 0.01 and y1 <= 252.01, got
    # a least that is not below the most is refused, and said
    _type(pg, "Least, value axis", "30")
    assert "must be smaller than the maximum" in _toast(pg)
    assert pg.evaluate(f"{ANNOTS}[1].ymin") == 4
    _type(pg, "Least, value axis", "lots")
    assert "Type a number" in _toast(pg)
    _button(pg, "Automatic")
    a = pg.evaluate(f"{ANNOTS}[1]")
    assert "ymin" not in a and "ymax" not in a


# ------------------------------------------------------------- the numbers


def test_a_waterfalls_totals_are_ticks(open_deck):
    pg = open_deck([{"layout": "blank", "sid": "s0", "annots": [
        PIC, _ch("waterfall", ["Open", "Up", "Close"],
                 [{"name": "Change", "ys": [10, 5, 3]}], w=60, labels=1)]}])
    _pane(pg, 1)
    _button(pg, "Edit numbers")
    ticks = "document.querySelectorAll('#chart-data .cd-tick')"
    assert pg.evaluate(f"{ticks}.length") == 3
    _press(pg, "#chart-data tr:nth-child(4) .cd-tick")
    # the last row a total with no number: worked out from the steps above
    pg.evaluate("""(()=>{const i=document.querySelector(
      '#chart-data input[data-r="3"][data-c="1"]');i.value='';
      i.dispatchEvent(new Event('input',{bubbles:true}));})()""")
    pg.wait_for_timeout(400)
    said = pg.evaluate("[...document.querySelectorAll('.annot-layer .an-chart"
                       " svg g[data-series] text')].map(t=>t.textContent)")
    assert "15" in said, said                 # the preview, on the slide
    pg.evaluate("document.getElementById('chart-data-cancel').click()")
    pg.wait_for_timeout(250)
    assert pg.evaluate(f"{ANNOTS}[1].series[0].ys") == [10, 5, 3]
    _button(pg, "Edit numbers")
    _press(pg, "#chart-data tr:nth-child(4) .cd-tick")
    pg.evaluate("""(()=>{const i=document.querySelector(
      '#chart-data input[data-r="3"][data-c="1"]');i.value='';
      i.dispatchEvent(new Event('input',{bubbles:true}));})()""")
    _button(pg, "Apply", "#chart-data")
    se = pg.evaluate(f"{ANNOTS}[1].series[0]")
    assert se["ys"] == [10, 5, None] and se["tot"] == [0, 0, 1]
    # its colours are three, the deck's own until picked
    cols = pg.evaluate("[...document.querySelectorAll('#chartpane .cp-lim "
                       "input[type=color]')].map(i=>i.value)")
    assert cols == ["#4fb3d9", "#f0a848", "#8fd18a"]


def test_a_histograms_bins_are_set_beside_its_values(open_deck):
    pg = open_deck([{"layout": "blank", "sid": "s0", "annots": [
        PIC, _ch("hist", [], VALS, w=60)]}])
    _pane(pg, 1)
    bars = ("document.querySelectorAll('.annot-layer .an-chart svg "
            "g[data-series] rect').length")
    _button(pg, "Edit numbers")
    # the rows are counted, not named
    assert pg.evaluate("document.querySelector('#chart-data .cd-no').disabled")
    _button(pg, "Bin width", "#chart-data")
    num = "#chart-data .cp-num"
    pg.click(num)
    pg.keyboard.press("Control+a")
    pg.keyboard.type("5")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)
    assert pg.evaluate(f"{ANNOTS}[1].binw") == 5
    pg.evaluate("document.getElementById('chart-data-cancel').click()")
    pg.wait_for_timeout(250)
    assert "binw" not in pg.evaluate(f"{ANNOTS}[1]")   # Cancel puts it back
    _button(pg, "Number of bins")
    pg.evaluate("document.querySelector('#chartpane .cp-bins .cp-num')"
                ".scrollIntoView({block:'center'})")
    pg.click("#chartpane .cp-bins .cp-num")
    pg.keyboard.press("Control+a")
    pg.keyboard.type("3")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(300)
    assert pg.evaluate(f"{ANNOTS}[1].bins") == 3
    assert pg.evaluate(bars) == 3
    _button(pg, "Automatic", "#chartpane .cp-bins")
    assert "bins" not in pg.evaluate(f"{ANNOTS}[1]")


def test_a_box_plots_groups_are_columns_and_a_blank_is_left_out(open_deck):
    pg = open_deck([{"layout": "blank", "sid": "s0", "annots": [
        PIC, _ch("box", [], BOX, w=60)]}])
    _pane(pg, 1)
    _button(pg, "Edit numbers")
    _button(pg, "+ Group", "#chart-data")
    assert pg.evaluate("[...document.querySelectorAll('#chart-data .cd-head')]"
                       ".map(i=>i.value)").count("Group 4") == 1
    pg.evaluate("""(()=>{[[1,'3'],[2,'5'],[4,'9']].forEach(v=>{
      const i=document.querySelector('#chart-data input[data-r="'+v[0]
        +'"][data-c="4"]');i.value=v[1];
      i.dispatchEvent(new Event('input',{bubbles:true}));});})()""")
    _button(pg, "Apply", "#chart-data")
    se = pg.evaluate(f"{ANNOTS}[1].series")
    assert se[3]["name"] == "Group 4"
    assert [v for v in se[3]["ys"] if v is not None] == [3, 5, 9]
    assert se[3]["ys"][2] is None and se[1]["ys"][5] is None
    # four boxes now, a median in each
    assert pg.evaluate("document.querySelectorAll('.annot-layer .an-chart svg"
                       " g[data-series] rect').length") == 4


# ---------------------------------------------------------------- the .pptx


def test_the_pptx_has_every_type_and_reads_back(open_deck):
    keys = list(KINDS)
    pg = open_deck(_deck(keys))
    pg.context.route("**/api/export", lambda r: r.fulfill(
        status=200, content_type="application/json",
        body=json.dumps({"ok": True, "path": "/nonexistent/x.pptx",
                         "name": "x.pptx", "folder": "Downloads"})))
    b64 = pg.evaluate("""async ()=>{const pr=window.SemDeckPptx();
      for(let k=0;k<40;k++){await new Promise(r=>setTimeout(r,200));
        const b=[...document.querySelectorAll('button')].find(b=>
          /^Export \\.pptx$/.test(b.textContent.trim())&&b.offsetParent);
        if(b){b.click();break;}}
      const r=await pr;if(!r||!r.blob) return null;
      const buf=new Uint8Array(await r.blob.arrayBuffer());let s='';
      for(let i=0;i<buf.length;i+=0x8000)
        s+=String.fromCharCode.apply(null,buf.subarray(i,i+0x8000));
      return btoa(s);}""")
    got = read_pptx(base64.b64decode(b64), "x.pptx")
    back = {k: next(it for it in s["items"] if it["t"] == "chart")
            for k, s in zip(keys, got["spec"]["slides"], strict=True)}
    for k, it in back.items():
        want = "bar" if k == "two histograms" else KINDS[k]["ct"]
        assert it["ct"] == want, k
    assert back["hbar shares"]["legpos"] == "right"
    assert back["hbar upwards"]["rev"] is True
    assert back["histogram"]["series"][0]["ys"] == VALS[0]["ys"]
    assert back["box"]["series"][1]["ys"] == BOX[1]["ys"]
    assert back["waterfall"]["series"][0]["tot"] == [1, 0, 0, 0, 1]
    assert back["waterfall"]["series"][0]["ys"][-1] is None
    assert len(back["two rings"]["series"]) == 2
    assert (back["limits"]["ymin"], back["limits"]["ymax"]) == (4, 20)
    assert back["log scatter"]["xlog"] and back["log scatter"]["ylog"]
