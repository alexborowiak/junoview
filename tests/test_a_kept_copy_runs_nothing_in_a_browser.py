"""A .junoview file whose kept copies are hostile, in a real browser.

A presentation and two collections are opened with every way of running code
that HTML stored in a notebook has (and some it has not) in their kept
copies: a frame's body, its code, a collected cell's caption. Nothing runs,
nothing that could is in the page, and the page is not navigated away.
Legitimate content is drawn as it was: pictures, SVG, Plotly, Bokeh, Altair,
Folium in its three spellings, a widget's frame, a matplotlib animation,
pandas and xarray. Opt-in (``JUNOVIEW_BROWSER_TESTS=1``); needs no network.
"""

from __future__ import annotations

import base64
import html
import json
import os
import re
from pathlib import Path

import pytest

import test_stored_output_is_shown_not_run as stored
from helpers_js import lift_fn
from junoview import assets
from junoview.notebook import outputs
from junoview.notebook.outputs import render_outputs
from junoview.notebook.parser import parse_notebook
from junoview.render.page import render_page

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

INIT = ("window.__ran=[];window.__said=[];addEventListener('message',"
        "function(e){window.__said.push(e.origin+' '+e.data);});"
        "try{localStorage.setItem('plotline-tour','1');"
        "localStorage.setItem('plotline-tour-editor','1');}catch(e){}")
RAN = "window.parent.__ran.push('%s')"


def _hostile() -> dict[str, str]:
    """Each way in, by a name it would push."""
    page = html.escape("<script>@</script>")
    h = {
        "video": '<video src=x onerror="@"></video>',
        "style": '<style onload="@">a{}</style>',
        "svgimg": '<svg><image href="x:" onerror="@"/></svg>',
        "anim": '<svg><animate attributeName=x dur=1s onbegin="@"/></svg>',
        "cssanim": '<style>@keyframes zz{}</style><p style="animation:zz 1s"'
                   ' onanimationstart="@">x</p>'.replace("@key", "\x00key"),
        "embed": '<script type="text/plotline-embed">@</script>',
        "script": "<script>@</script>",
        "srcdoc": f'<iframe srcdoc="{page}"></iframe>',
        "srcdocsame": '<iframe sandbox="allow-scripts allow-same-origin" '
                      f'srcdoc="{page}"></iframe>',
        "jsframe": '<iframe src="javascript:@"></iframe>',
        "frameload": '<iframe onload="@"></iframe>',
        "shadow": "<template shadowrootmode=open><img src=x onerror=\"@\">"
                  "</template>",
        "link": '<a href="javascript:@">x</a>',
        # a form answers for its fields: these are its own attributes, its
        # parent and the app's document.querySelector
        "clobber": '<form action="javascript:@" onclick="@"><input '
                   "name=attributes><input name=localName><input "
                   "name=parentNode><input name=getAttribute>"
                   "<input name=removeAttribute></form>",
        "named": "<img name=querySelector src=x><form name=getElementById>"
                 "</form><img name=body src=x>",
        "ofpage": '<button form="op-nb-form" formaction="javascript:@">x'
                  "</button>",
    }
    out = {k: v.replace("@", RAN % k).replace("\x00", "@")
           for k, v in h.items()}
    for i, f in enumerate(stored.HOSTILE):
        out[f"h{i}"] = f.replace("alert(1)", f"window.__ran.push(`h{i}`)")
    return out


def _card(inner: str) -> str:
    return ('<div class="cardbody"><div class="cb-fig"><div class="plotframe '
            f'rich ot-result" data-pt="widget">{inner}</div></div></div>')


LOOK = r"""()=>{
  const out=[],all=[...document.querySelectorAll('.an-cell *,.col-card *')];
  all.forEach(n=>{
    const t=n.localName;
    if(/^(script|meta|base|object|embed|form)$/.test(t)) out.push(t);
    if(t==='iframe'&&(!n.hasAttribute('sandbox')
       ||n.sandbox.contains('allow-same-origin'))) out.push('open frame');
    [...Object.getOwnPropertyDescriptor(Element.prototype,'attributes')
      .get.call(n)].forEach(a=>{
      if(/^on/i.test(a.name)) out.push(t+' '+a.name);
      if(t!=='iframe'&&/j\s*a\s*v\s*a\s*s\s*c\s*r\s*i\s*p\s*t\s*:/i
         .test(a.value)) out.push(t+' '+a.name+'=javascript');});
  });
  if(typeof document.querySelector!=='function'
     ||typeof document.getElementById!=='function'
     ||document.body.localName!=='body') out.push('document');
  return {n:all.length,out:out,ran:window.__ran};}"""


@pytest.fixture
def page(tmp_path: Path):
    sync = pytest.importorskip("playwright.sync_api")
    with sync.sync_playwright() as pw:
        try:
            browser = pw.chromium.launch()
        except Exception as e:      # noqa: BLE001 -- no browser here
            pytest.skip(f"Chromium unavailable: {e}")
        ctx = browser.new_context(viewport={"width": 1300, "height": 800})
        ctx.add_init_script(INIT)
        ctx.route("https://**", lambda r: r.abort())
        pg = ctx.new_page()
        errors: list[str] = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        f = tmp_path / "page.html"
        f.write_text(render_page([parse_notebook({
            "cells": [{"cell_type": "markdown", "id": "a", "metadata": {},
                       "source": "# A\n\nwords"}],
            "metadata": {}, "nbformat": 4, "nbformat_minor": 5})]),
            encoding="utf-8")
        pg.goto(f.as_uri(), wait_until="load")
        pg.wait_for_function("()=>!!window.SemDeckImport")
        yield pg, errors
        browser.close()


def _open(pg, record: dict) -> None:
    pg.evaluate("t=>{window.SemDeckImport(t,false);return 1}", json.dumps(
        {"junoview": 1, "presentations": [record]}))
    pg.wait_for_timeout(1000)
    pg.evaluate("n=>{SemApp.deckChoose(n);return 1}", record["name"])
    pg.wait_for_timeout(1000)


def test_a_hostile_file_runs_nothing(page):
    pg, errors = page
    bad = _hostile()
    emb, slides, items = {}, [], []
    for k, v in bad.items():
        ref = "nb::" + k
        emb[ref] = {"title": k, "kind": "figure", "html": _card(v),
                    "code": f'<div class="codeinner">{v}</div>'}
        slides.append({"layout": "blank", "panes": [], "annots": [
            {"k": "cell", "ref": ref, "part": p, "x": x, "y": 5, "w": 40,
             "h": 60} for p, x in (("figure", 5), ("code", 50))]})
        items.append({"id": "i" + k, "k": "cell", "ref": ref, "title": k,
                      "cap": v})
    _open(pg, {"name": "Hostile", "slides": slides, "emb": emb})
    for i in range(len(slides)):
        pg.evaluate(f"SemApp.deckGo({i})")
        pg.wait_for_timeout(200)
        got = pg.evaluate(LOOK)
        assert got["n"] and not got["out"] and not got["ran"], (
            list(bad)[i], got)
    for layout in ("feed", "canvas"):
        _open(pg, {"name": "C " + layout, "kind": "collection", "slides": [],
                   "layout": layout, "items": items, "emb": emb})
        got = pg.evaluate(LOOK)
        assert got["n"] > 1000 and not got["out"] and not got["ran"], got
    # a kept frame is shut in a sandbox: its own script is refused the page,
    # and a browser may report that refusal here
    refused = 'Blocked a frame with origin "null" from accessing a cross-origin'
    assert pg.url.startswith("file:")
    assert [e for e in errors if refused not in e] == []


def test_a_press_in_a_copy_leaves_the_page_where_it_is(page, tmp_path):
    """A button inside a form in a kept copy does not reload the page, on a
    slide, in a collection or in the reader (stored or run). A press on a
    link in a placed cell, which selects the cell, does not navigate either,
    including in a show with tap to enlarge on."""
    pg, errors = page
    inner = ('<form><input name=q value=1><button class="fb1" style="width:'
             '300px;height:60px">Go</button></form><a class="lb1" style='
             '"display:block;width:300px;height:60px" href="gone.html">on</a>'
             '<svg width=300 height=60><a class="lb2" xlink:href='
             '"https://example.com/x"><rect width=300 height=60></rect></a>'
             "</svg>")
    emb = {"nb::f": {"title": "f", "kind": "figure", "html": _card(inner),
                     "code": ""}}
    where = ("s=>{const e=[...document.querySelectorAll(s)].filter(e=>"
             "e.getBoundingClientRect().width>100).pop();"
             "const r=e.getBoundingClientRect();"
             "return [r.left+r.width/2,r.top+r.height/2];}")
    pg.evaluate("()=>{window.__mark=1;return 1}")

    def press(sel: str) -> None:
        pg.mouse.click(*pg.evaluate(where, sel))
        pg.wait_for_timeout(700)
        assert pg.evaluate("()=>window.__mark") == 1, sel

    def slide(name: str, **more) -> None:
        _open(pg, {"name": name, "emb": emb, "slides": [{
            "layout": "blank", "panes": [], "annots": [
                {"k": "cell", "ref": "nb::f", "part": "figure",
                 "x": 5, "y": 5, "w": 60, "h": 80}]}], **more})

    slide("F")
    press(".an-cell .fb1")
    press(".an-cell .lb1")
    # ...and picks it all the same
    assert pg.evaluate("()=>!!document.querySelector('.an-cell.sel')")
    # in a show with tap to enlarge on, a page opens in a tab of its own
    slide("T", tapzoom=1)
    pg.evaluate("()=>{window.__went=[];window.open=u=>{__went.push(u)};}")
    pg.keyboard.press("F5")
    pg.wait_for_timeout(1200)
    press(".an-cell .fb1")
    press(".an-cell .lb1")
    assert pg.evaluate("()=>__went") == []
    press(".an-cell .lb2")
    assert pg.evaluate("()=>__went") == ["https://example.com/x"]
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(600)
    _open(pg, {"name": "C", "kind": "collection", "slides": [],
               "layout": "feed", "emb": emb, "items": [
                   {"id": "i", "k": "cell", "ref": "nb::f", "title": "f"}]})
    press(".col-card .fb1")
    # a notebook's outputs, one of them with a script of its own
    f = tmp_path / "forms.html"
    f.write_text(render_page([parse_notebook({
        "cells": [{"cell_type": "code", "id": i, "metadata": {},
                   "execution_count": 1, "source": i, "outputs": [{
                       "output_type": "execute_result", "metadata": {},
                       "execution_count": 1, "data": {"text/html": h}}]}
                  for i, h in (("stored", inner), ("runs", inner.replace(
                      "fb1", "fb2") + "<script>window.__ran2=1</script>"))],
        "metadata": {}, "nbformat": 4, "nbformat_minor": 5})]),
        encoding="utf-8")
    pg.goto(f.as_uri(), wait_until="load")
    pg.wait_for_function("()=>window.__ran2===1")
    pg.evaluate("()=>{window.__mark=1;return 1}")
    assert pg.evaluate("()=>[!!document.querySelector('.fb1').form,"
                       "!!document.querySelector('.fb2').form]") \
        == [False, True]
    for sel in (".fb1", ".fb2"):
        pg.evaluate("s=>document.querySelector(s).scrollIntoView("
                    "{block:'center'})", sel)
        pg.wait_for_timeout(300)
        press(sel)
    # one that opens a tab of its own is the author's
    assert pg.evaluate("""()=>{
      const f=document.querySelector('.fb2').form,got=[];
      addEventListener('submit',e=>{got.push(e.defaultPrevented);
        e.preventDefault();});
      f.requestSubmit();f.target='_blank';f.requestSubmit();
      return got;}""") == [True, False]
    assert not errors


PNG = ("iVBORw0KGgoAAAANSUhEUgAAAAoAAAAKCAYAAACNMs+9AAAAFUlEQVR42mNk+M9Qz0AE"
       "YBxVSF+FAAhKDveksOjmAAAAAElFTkSuQmCC")
#: what a map's frame does: draws, and tries the page it is in
MAP = ("<!DOCTYPE html><body><h1 id=m></h1><script>var s='drawn é ';"
       "try{parent.document.title;s+='open';}catch(e){s+='sealed';}"
       "document.getElementById('m').textContent=s;"
       "parent.postMessage('%s '+s,'*');</script></body>")


def _kinds() -> dict[str, dict]:
    old = ("<div style=\"width:100%;\"><iframe src=\"about:blank\" data-html="
           "\"{}\" onload=\"this.contentDocument.open();this.contentDocument"
           ".write({}(this.getAttribute('data-html')));this.contentDocument"
           ".close();\" allowfullscreen></iframe></div>")
    from urllib.parse import quote
    return {
        "png": {"image/png": PNG},
        "svg": {"image/svg+xml": stored.MPL_SVG},
        "plotly": {"application/vnd.plotly.v1+json": {
            "data": [], "layout": {"title": {"text": "javascript: a"}}}},
        "pandas": {"text/html": stored.PANDAS},
        "styler": {"text/html": stored.STYLER},
        "dask": {"text/html": stored.DASK},
        "sklearn": {"text/html": stored.SKLEARN},
        "pdf": {"text/html": '<embed src="data:application/pdf;base64,JVBERi0'
                '=" width="600" type="application/pdf">'},
        "folium": {"text/html": '<div><iframe srcdoc="' + html.escape(
            MAP % "folium") + '" allowfullscreen></iframe></div>'},
        "folium64": {"text/html": old.format(base64.b64encode(
            (MAP % "folium64").encode()).decode(), "atob")},
        "foliumpc": {"text/html": old.format(
            quote(MAP % "foliumpc"), "decodeURIComponent")},
        "foliumdata": {"text/html": '<iframe src="data:text/html;charset='
                       'utf-8;base64,' + base64.b64encode(
                           (MAP % "foliumdata").encode()).decode()
                       + '"></iframe>'},
        "youtube": {"text/html": '<iframe width="400" src="https://www.youtub'
                    'e.com/embed/x" allowfullscreen></iframe>'},
        "bokeh": {"text/html": stored.LIVE["bokeh"]},
        "vega": {"text/html": stored.LIVE["vega"]},
        "animation": {"text/html": stored.LIVE["widget"].replace(
            '<div class="animation">', '<div class="animation"><img src="data'
            ':image/png;base64,' + PNG + '">')},
        "text": {"text/plain": "array([1, 2, 3])"},
    }


def test_what_kept_copies_are_for_is_drawn(page):
    pg, errors = page
    emb, slides = {}, []
    for k, d in _kinds().items():
        r = render_outputs([{"output_type": "display_data", "data": d}], k)[0]
        emb["nb::" + k] = {"title": k, "kind": "figure", "html": (
            '<div class="cardbody"><div class="cb-'
            + ("fig" if r.has_image or r.has_interactive else "out")
            + f'">{r.payload}</div></div>')}
        slides.append({"layout": "blank", "panes": [], "annots": [
            {"k": "cell", "ref": "nb::" + k, "x": 5, "y": 5, "w": 60,
             "h": 80}]})
    _open(pg, {"name": "Kinds", "slides": slides, "emb": emb})
    seen = {}
    for i, k in enumerate(_kinds()):
        pg.evaluate(f"SemApp.deckGo({i})")
        pg.wait_for_timeout(500)
        seen[k] = pg.evaluate("""k=>{const b=document.querySelector(
          '.an-cell [data-jvout="'+k+'o0"]').closest('.cb-fig,.cb-out');
          return [b.querySelectorAll('img,svg,table,embed,iframe,pre,'
            +'.plotly-embed[data-plotly],input').length,b.innerHTML];}""", k)
    for k, (n, markup) in seen.items():
        assert n or k in ("bokeh", "vega"), (k, markup)
        assert "<script" not in markup, k
        assert not re.search(r"<[^>]* on\w+=", markup), k
    assert 'data-pt="plotly"' in seen["plotly"][1]
    assert "javascript: a" in seen["plotly"][1]      # its spec is its own
    assert "data:application/pdf" in seen["pdf"][1]
    assert 'class="animation"' in seen["animation"][1]
    assert "sandbox" not in seen["youtube"][1]       # that site's already
    # each map is drawn, in a frame that cannot reach the page it is in
    said = sorted(set(pg.evaluate("()=>window.__said")))
    assert said == sorted(f"null {k} drawn é sealed" for k in (
        "folium", "folium64", "foliumpc", "foliumdata"))
    assert not [e for e in errors if "cross-origin" not in e]


def test_the_page_and_the_parser_take_out_the_same(page):
    """keptBody against outputs.py _inert, as the browser reads what each
    leaves: what is shown byte for byte is untouched by both, and what is
    written out again is the same nodes -- but for markup the two parsers
    read two ways, where all that is asked is that neither leaves a thing
    that runs."""
    pg, _errors = page
    js = assets.deck_js()
    fns = "\n".join(lift_fn(js, f) for f in (
        "keptAttr", "keptTag", "keptFrameAway", "keptFrame", "keptClean",
        "keptBody", "keptNode", "keptText", "sameCardHtml", "mjxNeutral"))
    ex = json.loads(stored.EXAMPLE.read_text(encoding="utf-8"))
    reprs = [outputs.as_text(o["data"]["text/html"])
             for c in ex["cells"] for o in c.get("outputs", [])
             if "text/html" in o.get("data", {})]
    assert reprs
    plain = [stored.PANDAS, stored.STYLER, stored.DASK, stored.SKLEARN,
             *reprs]
    well = [h for h in stored.HOSTILE[:19]
            if h.startswith("<") and h.rstrip().endswith(">")]
    got = pg.evaluate("""([plain,well,inert])=>{%s
      const parse=h=>new DOMParser().parseFromString(
        '<!doctype html><body>'+h,'text/html').body.innerHTML;
      return {plain:plain.map(h=>keptBody(h).innerHTML===parse(h)),
        well:well.map((h,i)=>[keptBody(h).innerHTML,parse(inert[i])])};}"""
                      .replace("%s", fns),
                      [plain, well, [outputs._inert(h) for h in well]])
    assert all(got["plain"])
    for h, (mine, py) in zip(well, got["well"], strict=True):
        assert mine == py, h


def test_a_copy_saved_since_is_the_same_copy(page):
    """A save writes a copy as it is shown; the notebook's card still has
    its scripts, and was offered as a figure that had changed."""
    pg, _errors = page
    js = assets.deck_js()
    fns = "\n".join(lift_fn(js, f) for f in (
        "keptAttr", "keptTag", "keptFrameAway", "keptFrame", "keptClean",
        "keptBody", "keptNode", "keptText", "sameCardHtml", "mjxNeutral"))
    a = _card(stored.LIVE["bokeh"] + stored.LIVE["folium"])
    got = pg.evaluate("""([a,b])=>{%s
      const s=keptText(a);
      return [s!==a,sameCardHtml(a,s),sameCardHtml(s,a),sameCardHtml(a,b),
        sameCardHtml(s,b),keptText('<div><p>1 &lt; 2</p></div>')];}"""
                      .replace("%s", fns),
                      [a, a.replace('id="d0"', 'id="d1"')])
    assert got == [True, True, True, False, False,
                   "<div><p>1 &lt; 2</p></div>"]
    # nor does a button whose `form` attribute names a form
    a = _card('<form><button form="f">Go</button></form>')
    got = pg.evaluate("""([a,b])=>{%s
      const s=keptText(a);
      return [s,sameCardHtml(a,s),sameCardHtml(s,a),sameCardHtml(a,b)];}"""
                      .replace("%s", fns), [a, a.replace("Go", "Stop")])
    assert got == [_card("<button>Go</button>"), True, True, False]
