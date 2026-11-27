"""An HTML box on a slide.

A slide can also place a live page by its address (Images > Web page);
an HTML box keeps HTML source in the box itself.

An object of kind ``html`` keeps its source and two switches, ``js`` and
``net``. It is drawn as the browser renders the HTML, in an iframe whose
document is a srcdoc and whose sandbox never says allow-same-origin: an
opaque origin, cut off from the deck, the page, localStorage, IndexedDB
and cookies. Scripts are off and nothing loads from the network unless
the box says so.

The first half of 53d-html-box.js is pure -- the sandbox, the policy, the
document a box is drawn from, its words and its .pptx item -- and is run
here as it ships, in a JS engine (helpers_js). The rest is pinned as text
and driven in a browser by test_html_box_in_a_browser.py.
"""

from __future__ import annotations

import hashlib
import io
import json
import re
import struct
import subprocess
import tempfile
import zipfile
import zlib
from pathlib import Path

import pytest

from helpers_js import build_pptx, js_engine, lift_fn, lift_var
from junoview import assets
from junoview.branding import _ICON_PATHS
from junoview.notebook.deck_schema import ANNOT_KINDS, validate_deck

PART = "js/deck/53d-html-box.js"
CODE = "js/deck/53b-code-box.js"
NO_JS = pytest.mark.skipif(js_engine() is None, reason="no JS engine")


def _pure() -> str:
    """The pure half of the part: from the sandbox to the box."""
    src = assets.load(PART)
    a = src.index("  /* ---- What the frame is allowed")
    b = src.index("  /* ---- The box on the slide")
    return src[a:b]


def _code_pure() -> str:
    """The code box's pure half: its languages and its tokenizer."""
    src = assets.load(CODE)
    return src[src.index("  /* ---- The languages"):
               src.index("  /* ---- The box on the slide")]


def _run(probe: str, *, code: bool = False):
    """Run ``probe`` after the pure half; it console.logs one JSON line."""
    cmd, env = js_engine()
    head = (_code_pure() + "\n" if code else "") + _pure()
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(head + "\n" + probe, encoding="utf-8", newline="\n")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    line = [ln for ln in r.stdout.splitlines() if ln[:1] in "[{\""][-1]
    return json.loads(line)


def _call(fn: str, *args):
    return _run("console.log(JSON.stringify(" + fn + "("
                + ",".join(json.dumps(a) for a in args) + ")));")


# ---- one fragment, one documented kind ----------------------------------

def test_the_kind_is_one_fragment_and_a_documented_kind(out):
    assert "53d-html-box" in assets.DECK_PARTS
    # after the code box's two parts (53c-code-run): its source is typed
    # in the code box's editor
    assert assets.DECK_PARTS.index("53d-html-box") \
        == assets.DECK_PARTS.index("53c-code-run") + 1
    assert "    htmlBoot();" in out
    part = assets.load(PART)
    assert "Part of the deck editor's single IIFE" in part[:300]
    assert "})();" not in part
    assert "html" in ANNOT_KINDS
    deck = {"name": "t", "slides": [{"annots": [
        {"k": "html", "x": 25, "y": 20, "w": 50, "h": 45,
         "html": "<h2>Results</h2>", "js": 1, "net": 1}]}]}
    assert validate_deck(deck) == []
    # written down where the format is
    fmt = (Path(assets.__file__).parents[3] / "DECK-FORMAT.md").read_text(
        encoding="utf-8")
    row = [ln for ln in fmt.splitlines() if ln.startswith("| `html` |")]
    assert row and "allow-same-origin" in row[0] and "`js` 1" in row[0] \
        and "`net` 1" in row[0] and "Content-Security-Policy" in row[0]


# ---- Sealed off: the sandbox and the policy -----------------------------

@NO_JS
def test_the_sandbox_is_scripts_at_most_and_never_the_same_origin():
    got = _run("console.log(JSON.stringify([hbSandbox({}),hbSandbox(null),"
               "hbSandbox({js:1}),hbSandbox({js:1,net:1}),"
               "hbSandbox({net:1})]));")
    assert got == ["", "", "allow-scripts", "allow-scripts", ""]
    for s in got:
        assert "allow-same-origin" not in s
        assert "allow-top" not in s and "allow-popups" not in s
        assert "allow-forms" not in s and "allow-modals" not in s


def test_every_frame_it_draws_takes_that_sandbox(out):
    part = assets.load(PART)
    # every iframe the part makes -- the box's and the .pptx picture's --
    # is sandboxed by hbSandbox and nothing else, and wears the policy, of
    # what RUNS in this browser (hbRunHere), never of what the deck asks
    made = part.count("document.createElement('iframe')")
    assert made == 3
    assert part.count("run=hbRunHere(a)") >= made - 1
    assert part.count("f.setAttribute('sandbox',hbSandbox(run));") \
        == made - 1
    assert part.count("f.setAttribute('csp',hbCsp(run));") == made
    assert "hbSandbox(a)" not in part.replace("function hbSandbox(a)", "")
    # the third is the frame a page's background and ink are read from
    # (hbPageOf): the one this page can read, so allow-same-origin and
    # nothing else -- no script runs in it -- with the scripts-off,
    # internet-off policy whatever the box asks, and no helper in it
    assert part.count("allow-same-origin'") == 1 and \
        'allow-same-origin"' not in part
    bg = part[part.index("  function hbPageOf(a,s){"):
              part.index("  function hbPicOk(svg){")]
    assert "f.setAttribute('sandbox','allow-same-origin');" in bg
    assert "var f=null,run={};" in bg and "hbRunHere" not in bg
    assert "f.srcdoc=hbSrcdoc({html:src},run,look);" in bg
    assert "allow-scripts" not in bg
    # the document is a srcdoc, never a URL the deck could share: the
    # box's frame (set again in place once its ink is known) and the
    # .pptx picture's
    assert part.count("f.srcdoc=hbSrcdoc({html:src},run,look,nonce);") == 1
    assert part.count("f.srcdoc=hbSrcdoc(a,run,hbLook(s),nonce);") == 1
    assert part.count("f.srcdoc=") == made
    assert ".src=" not in part.replace("im.src=", "").replace(
        "live[i].src", "")


@NO_JS
def test_the_policy_allows_only_what_the_box_holds():
    off, js, net, both = _run(
        "console.log(JSON.stringify([hbCsp({}),hbCsp({js:1}),"
        "hbCsp({net:1}),hbCsp({js:1,net:1})]));")
    for p in (off, js, net, both):
        assert p.startswith("default-src 'none'")
        assert "frame-src 'none'" in p and "form-action 'none'" in p
        assert "base-uri 'none'" in p
    # scripts off: none run, nothing connects, nothing from the network
    assert "script-src 'none'" in off and "connect-src 'none'" in off
    assert "https:" not in off
    assert "img-src data: blob:;" in off
    # scripts on, network off: its own scripts, still no network
    assert "script-src 'unsafe-inline'" in js and "https:" not in js
    assert "connect-src 'none'" in js
    # network on, scripts off: pictures, fonts and styles from https
    assert "img-src data: blob: https:" in net
    assert "script-src 'none'" in net and "connect-src 'none'" in net
    # both: scripts may fetch from https too
    assert "connect-src https:" in both


@NO_JS
def test_the_document_reads_the_policy_before_a_word_of_the_source():
    src = "<h2>Results</h2><script>parent.document.title</script>"
    doc, live = _run(
        "console.log(JSON.stringify([hbDoc(" + json.dumps(src) + ",{},"
        "{ink:'#123456',font:'Georgia,serif'}),hbDoc("
        + json.dumps(src) + ",{js:1},{})]));")
    assert doc.index("Content-Security-Policy") < doc.index("<h2>")
    assert "script-src 'none'" in doc
    assert '<base target="_blank">' in doc
    assert '<meta name="referrer" content="no-referrer">' in doc
    assert "<style>html{font-family:Georgia,serif;" in doc
    assert "<style>html{color:#123456;}</style></head>" in doc
    assert "print-color-adjust:exact" in doc
    assert doc.endswith("<body>" + src + "</body></html>")
    # the helper (keys back to the show, a picture for the .pptx) rides
    # only in a box whose scripts run
    assert "jvHtmlKey" not in doc and "jvHtmlKey" in live
    assert live.index("Content-Security-Policy") < live.index("jvHtmlKey")


@NO_JS
def test_the_decks_look_cannot_break_out_of_the_style():
    """The ink and face come from the deck's tokens, and a deck comes from
    other people: anything that is not a colour or a font list is the
    default, never text in the stylesheet."""
    doc = _call("hbDoc", "<p>x</p>", {}, {
        "ink": "red;}</style><script>alert(1)</script>",
        "font": "x}</style><img src=x onerror=alert(1)>"})
    assert "alert" not in doc
    assert "<style>html{font-family:sans-serif;" in doc
    assert "<style>html{color:#111;}</style>" in doc
    ok = _call("hbDoc", "", {}, {"ink": "rgba(1, 2, 3, .5)",
                                 "font": "'Segoe UI', Arial, sans-serif"})
    assert "<style>html{font-family:'Segoe UI', Arial, sans-serif;" in ok
    assert "<style>html{color:rgba(1, 2, 3, .5);}</style>" in ok


# ---- its words: the Layers pane, Find, a picture's alt text --------------

@NO_JS
def test_its_words_are_what_a_reader_sees():
    got = _run("console.log(JSON.stringify([" + ",".join(
        "hbWords(" + json.dumps(s) + ")" for s in (
            "<h2>Quarterly  results</h2><p>Up&nbsp;4&amp;5 &lt;b&gt;</p>",
            "<style>h2{color:red}</style><script>var a='<b>'</script>Hi",
            "<!-- a note -->Shown<template><p>not</p></template>",
            "", None, "unclosed <b")) + "]));")
    assert got == ["Quarterly results Up 4&5 <b>", "Hi", "Shown", "", "",
                   "unclosed"]


# ---- the .pptx: a picture, or the source said for what it is -------------

def _png() -> str:
    def chunk(k, d):
        return struct.pack(">I", len(d)) + k + d + struct.pack(
            ">I", zlib.crc32(k + d) & 0xFFFFFFFF)
    raw = b"\x00\xff\xcc\x00"
    data = (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw))
            + chunk(b"IEND", b""))
    import base64
    return "data:image/png;base64," + base64.b64encode(data).decode()


@NO_JS
def test_the_pptx_gets_a_picture_or_the_source_never_nothing():
    a = {"k": "html", "x": 10, "y": 10, "w": 40, "h": 30, "rot": 5,
         "html": "<h2>Results</h2>\r\n<p>Up 4%</p>"}
    box = {"x": 10, "y": 10, "w": 40, "h": 30}
    pic, src = _run(
        "console.log(JSON.stringify([hbPptxItem(" + json.dumps(a) + ","
        + json.dumps(box) + "," + json.dumps(_png()) + "),hbPptxItem("
        + json.dumps(a) + "," + json.dumps(box) + ",null)]));")
    assert pic["t"] == "image" and pic["src"].startswith("data:image/png")
    assert pic["alt"] == "Results Up 4%" and pic["rot"] == 5
    assert (pic["x"], pic["y"], pic["w"], pic["h"]) == (10, 10, 40, 30)
    assert src["t"] == "text" and src["name"] == "HTML box (HTML source)"
    assert src["text"].startswith("HTML box — Junoview draws this HTML")
    assert src["text"].endswith("<h2>Results</h2>\n<p>Up 4%</p>")
    # both through the real writer: a picture part, or a text box that
    # carries the source as words
    for item, want in ((pic, "ppt/media/"), (src, None)):
        data, rep = build_pptx({"title": "t", "widthMm": 254,
                                "heightMm": 142.875,
                                "slides": [{"items": [item]}]})
        z = zipfile.ZipFile(io.BytesIO(data))
        xml = z.read("ppt/slides/slide1.xml").decode("utf-8")
        if want:
            assert any(n.startswith(want) for n in z.namelist())
            assert 'descr="Results Up 4%"' in xml
        else:
            assert "&lt;h2&gt;Results&lt;/h2&gt;" in xml
            assert "Junoview draws this HTML" in xml
        assert not rep.get("skipped")


def test_the_export_makes_the_pictures_first_and_says_what_it_could_not(out):
    # the pictures are made with the originals, before the dry run, and a
    # Plotly figure's with them
    assert ("    hbPptxPictures(out,jobs);\n    plotPictures(out,jobs);\n  "
            "  if(!jobs.length)") in out
    assert ("        var hit=hbPptxFor(a,s,box,note);\n"
            "        if(hit) items.push(hit);") in out
    # a box with no picture goes as its source, and the export says so
    # -- without blaming the browser for it
    assert "(as HTML source in a text box: no '" in out
    assert "this browser could not make a picture" not in out
    assert "without what the scripts draw)" in out
    # the picture is the browser's own drawing of the same document, as
    # an SVG image -- which never runs a script or loads a thing
    part = assets.load(PART)
    assert "<foreignObject x=\"0\" y=\"0\" width=\"'" in part
    assert "$$('scr'+'ipt,iframe,object,embed,link,base,meta'" in part


# ---- the code box's tokenizer, reused ------------------------------------

def test_the_source_is_typed_in_the_code_boxs_editor(out):
    part = assets.load(PART)
    # one tokenizer: the code box's HTML colouring, and its keys
    assert "cbHtml(ta.value,'html','')" in part
    assert "cbKey(e,ta,{lang:'html'});" in part
    assert "function hbToks" not in part and "function hbTok" not in part
    # a textarea over a coloured <pre>, with the open editors
    assert "ta.className='an-html-ta';" in part
    assert "    liveEdOn(ta);" in part
    css = assets.load("css/deck.css")
    assert ".an-html-pre,.an-html-ta{position:absolute;inset:0;" in css
    assert "scrollbar-gutter:stable;}" in css


@NO_JS
def test_the_tokenizer_colours_html():
    got = _run("console.log(JSON.stringify(cbHtml("
               + json.dumps('<div style="color:red">Hi</div>')
               + ",'html','')));", code=True)
    assert got.count("<span style=") >= 4
    assert "Hi" in got and "&lt;" in got


# ---- the doors, and what is not a door -----------------------------------

def test_the_door_is_text_html_words_and_an_icon_in_every_layout(out):
    html = assets.deck_html()
    # a tool like Code (armed, then placed by a click or a drag on the
    # slide: startDraw)
    m = re.search(r'<button class="fx-tile big-tile rbn-tall et" '
                  r'id="dc-html" data-tool="html"([^>]*)>(.*?)</button>',
                  html, re.S)
    assert m, "no HTML button"
    assert '<i data-ic="html"></i><span>HTML</span>' == m.group(2)
    assert "table:1,flip:1,guide:1,code:1,html:1,runcode:1};" in out
    assert ("      :(kind==='html')\n"
            "      ?{k:'html',x:p0.x,y:p0.y,w:0,h:0,html:''}") in out
    assert "html" in _ICON_PATHS
    # beside Code in every ribbon layout that has Code
    lay = assets.load("js/deck/07-ribbon-layouts.js")
    groups = re.findall(r"items:\[([^\]]*)\]", lay)
    with_code = [g for g in groups if "'dc-code'" in g]
    assert with_code and all("'dc-html'" in g for g in with_code)
    # and found by the command search by the words people use
    assert "'dc-html':'html box embed iframe" in out


def test_a_paste_never_makes_one(out):
    """HTML pasted onto a slide stays words or a code box, as it always
    was: a box that renders what it is given is made only by asking."""
    # the one place an HTML box is made is the tool (startDraw)
    assert out.count("k:'html'") == 1
    assert "placeHtmlBox" not in out


def test_it_opens_on_a_double_click_enter_and_closes_on_esc(out):
    assert "        hbEditOpen(layer,i);" in out
    assert "      if(a&&a.k==='html') return hbEditOpen(layer,selAnnot);" \
        in out
    # Esc and a click away close it the way they close a code box: the
    # textarea's blur commits, one undo step for the visit
    assert "    if(e.key==='Escape'){e.preventDefault();ta.blur();return;}" \
        in out
    assert "      markDirty();\n      hbRedraw(layer,box,a);" in out
    # the tab's toggle, named for what it does
    assert "+(editing?'Show rendered HTML':'Edit HTML')+'</span>';" in out
    assert "hbCheck('an-html-js','Run scripts'," in out
    # the tooltip says what Run scripts cannot seal
    part = assets.load(PART)
    tip = part[part.index("hbCheck('an-html-js','Run scripts',"):]
    tip = tip[:tip.index("!!run.js")]
    tip = "".join(re.findall(r"'([^']*)'", tip))
    assert "The scripts run sealed off from the presentation" in tip
    assert ("A script can still send this HTML box to a web address, even "
            "with Load from the internet off") in tip, tip
    assert "hbCheck('an-html-net','Load from the internet'," in out
    # a fully locked box is not typed into, and a code box neither
    for fn in ("function hbEditOpen(", "function codeEditOpen("):
        body = out[out.index(fn):]
        body = body[:body.index("var box=layer.querySelector")]
        assert "if(lockedAll(a)){" in body and "is locked" in body, fn


def test_it_resizes_both_ways_and_is_drawn_everywhere(out):
    # both directions: not a box that grows with its lines
    assert "  function autoTall(a){return !!a&&(a.k==='text'||a.k==='code');}" \
        in out
    assert "      d.appendChild(mkResize('Drag to resize the HTML box'));" \
        in out
    # the canvas, the show, the presenter view, a print, the scrolling
    # page and an export: renderAnnots
    assert "        placeAnnot(htmlBoxEl(layer,s,a,i,editing));" in out
    # the strip's thumbnail is a picture of it
    assert "      if(a.k==='html'){miniHtml(d,a,s);return;}" in out
    # named in the Layers pane, found by Find, fenced in the review,
    # an animation kind and a Move transition's signature
    assert "      return 'HTML box — '+(hbWords(a.html).slice(0,24)" in out
    assert "      else if(a.k==='html') bits.push(hbWords(a.html));" in out
    assert "words.push(mdFenced('html',a.html));" in out
    assert "k==='web'||k==='html') return 'image';" in out
    assert "    if(a.k==='html') return 'html:'+String(a.html||'')" in out
    # a print waits for the frames to draw
    assert "    var framed=hbFramesReady(root).then(function(){" in out
    assert "    try{return useOriginals(root).then(go);}catch(e){}" in out


def test_the_keyboard_guard_runs_everywhere_a_box_is_drawn(out):
    """The guard is installed in the app's window, the presenter's popup
    and the standalone export (as its own text), and the old rule -- a key
    counts while the frame has the focus -- is gone: a frame can give
    itself the focus (the review's finding). What the guard does is run
    below, in a JS engine."""
    assert "    hbKeyGuard(window,{wake:1});" in out
    assert "    hbKeyGuard(w,{});" in out
    assert ("+'<scr'+'ipt>('+String(hbKeyGuard)+')(window,{wake:1});"
            "</scr'+'ipt>';") in out
    assert "if(document.activeElement!==f) return;" not in out
    assert "      if(w&&w.f.contentWindow===e.source)" in out
    # it is carried as text, so nothing in it may close a script element
    src = lift_fn(assets.load(PART), "hbKeyGuard")
    assert "</" not in src and "<!" not in src


# ---- The viewer decides: what this browser allowed ----

@NO_JS
def test_the_grant_is_the_sha256_of_the_html():
    """What a browser allowed is kept as a SHA-256 of the box's HTML, per
    switch -- checked against Python's own, across the padding edges and
    in UTF-8."""
    texts = ["", "abc", "a" * 55, "a" * 56, "b" * 64, "c" * 119,
             "<h2>Résumé — ✓</h2>", "x" * 5000]
    got = _run("console.log(JSON.stringify([" + ",".join(
        "hbSha256(" + json.dumps(t) + ")" for t in texts)
        + "].concat([hbGrantKey('js','<p>x</p>'),hbGrantKey('net','')])));")
    want = [hashlib.sha256(t.encode("utf-8")).hexdigest() for t in texts]
    assert got[:len(texts)] == want
    assert got[-2] == "js:" + hashlib.sha256(
        b"js\n<p>x</p>").hexdigest()
    assert got[-1] == "net:" + hashlib.sha256(b"net\n").hexdigest()


@NO_JS
def test_what_runs_is_what_this_browser_allowed():
    """The deck asks; the browser allows. A switch nobody here allowed is
    held -- drawn off -- and a box whose HTML changed is held again,
    because the grant was for the HTML it had."""
    got = _run("""
var ok={};function has(k,src){return !!ok[k+'|'+src];}
var a={k:'html',html:'<p>1</p>',js:1,net:1};
var r=[hbRun(a,has)];
ok['js|<p>1</p>']=1;r.push(hbRun(a,has));
ok['net|<p>1</p>']=1;r.push(hbRun(a,has));
a.html='<p>changed by someone else</p>';r.push(hbRun(a,has));
r.push(hbRun({k:'html',html:'<p>1</p>'},has));
console.log(JSON.stringify(r));""")
    off = {"js": 0, "net": 0}
    assert got[0] == dict(off, heldJs=True, heldNet=True)
    assert got[1] == {"js": 1, "net": 0, "heldJs": False, "heldNet": True}
    assert got[2] == {"js": 1, "net": 1, "heldJs": False, "heldNet": False}
    assert got[3] == dict(off, heldJs=True, heldNet=True)
    assert got[4] == dict(off, heldJs=False, heldNet=False)


def test_the_choice_is_kept_in_the_browser_never_in_the_deck(out):
    part = assets.load(PART)
    # read and written in this browser's storage, under one key
    assert "var HB_OK_KEY='jv-html-allowed'" in part
    assert "localStorage.setItem(HB_OK_KEY,JSON.stringify(L))" in part
    # ticking a switch on the box allows it here; what you type into an
    # allowed box stays allowed; a held box's button allows the deck's
    assert "if(on){x.js=1;hbAllow(x,['js']);} else delete x.js;" in part
    assert "if(on){x.net=1;hbAllow(x,['net']);} else delete x.net;" in part
    assert "      if(was.js) hbAllow(a,['js']);" in part
    assert "e.stopPropagation();e.preventDefault();hbAllowDeck();" in part
    # the deck file never carries it
    assert "jv-html-allowed" not in assets.load("js/deck/60-saving-and-export.js")
    # the held box says so on its face, in the editor, in full words
    assert "'Run scripts in this presentation’s HTML boxes'" in part
    assert ".deck.editing .an-html-held{display:flex;}" in assets.load(
        "css/deck.css")


# ---- what a box's document holds -------------------------------------------

@NO_JS
def test_the_document_shuts_dns_and_carries_the_helper_only_with_scripts():
    off, net, js = _run(
        "console.log(JSON.stringify([hbDoc('<p>x</p>',{},{}),"
        "hbDoc('<p>x</p>',{net:1},{}),"
        "hbDoc('<p>x</p>',{js:1},{},'n0nce')]));")
    pre = '<meta http-equiv="x-dns-prefetch-control" content="off">'
    assert pre in off and pre in js and pre not in net
    assert off.index("Content-Security-Policy") < off.index(pre) \
        < off.index("<p>x</p>")
    assert "jvHtml" not in off and "jvHtml" not in net
    # the helper, before the source: WebRTC out, frames in the box out,
    # focus held still until a wake, keys (Space too) to the show, a hello
    helper = js[js.index("<script>"):js.index("</script>")]
    assert js.index("<script>") < js.index("<p>x</p>")
    for word in ('"RTCPeerConnection"', '"webkitRTCPeerConnection"',
                 '"RTCDataChannel"', "new MutationObserver",
                 '"HTMLElement","focus"', '"HTMLInputElement","select"',
                 '"HTMLDialogElement","showModal"', 'hold.push([W,"focus"',
                 "jvHtmlWake", "jvHtmlSleep", 't.closest("label")',
                 '{jvHtmlHello:N}', 'N="n0nce"', "D.currentScript.remove()",
                 "| |Escape)$/.test(e.key)"):
        assert word in helper, word


FAKE_PAGE = """
function css(o){return {getPropertyValue:function(p){
  return o[p]!==undefined?o[p]:({'background-color':'rgba(0, 0, 0, 0)',
    'background-image':'none'})[p]||('['+p+']');}};}
function el(style){var at={style:style||''},kids=[];return {
  setAttribute:function(k,v){at[k]=v;},
  getAttribute:function(k){return at[k]===undefined?null:at[k];},
  querySelector:function(q){return q==='body'?kids[0]||null:null;},
  kids:kids,at:at};}
function page(h,b){var H=el(),B=el();H.kids.push(B);
  return {W:{document:{documentElement:H,body:B},
    getComputedStyle:function(x){return css(x===H?h:b);}},H:H,B:B};}
"""


@NO_JS
def test_a_pictures_root_takes_the_pages_background_as_a_page_does():
    """A body's background fills the box in its frame, in its thumbnail
    and in its .pptx picture, not only the body's own lines. As in any
    page, the body's background is the page's when the html element has
    none of its own, and is then painted once, by the page."""
    got = _run(FAKE_PAGE + """
var out={};
function bg(W){return hbPage(W).bg;}
var p=page({},{'background-color':'rgb(255, 232, 204)'});
out.body=bg(p.W);hbRoot(p.H,out.body);
out.rootStyle=p.H.at.style;out.bodyStyle=p.B.at.style;
// opaque yellow is not transparent, though its blue is 0
out.yellow=bg(page({},{'background-color':'rgb(255, 204, 0)'}).W);
out.image=bg(page({},{'background-image':'linear-gradient(red, blue)'}).W);
// the html element's own background fills the picture: the body keeps its
var q=page({'background-color':'rgb(1, 2, 3)'},{'background-color':'rgb(9, 9, 9)'});
out.own=bg(q.W);hbRoot(q.H,out.own);
out.ownRoot=q.H.at.style;out.ownBody=q.B.at.style;
out.neither=bg(page({},{}).W);
out.clear=bg(page({},{'background-color':'rgba(10, 20, 30, 0)'}).W);
var e=page({},{});e.H.at.style='color:red';hbRoot(e.H,'');
out.kept=e.H.at.style;
console.log(JSON.stringify(out));""")
    body = got["body"]
    assert body.startswith(
        "background-color:rgb(255, 232, 204)!important;"
        "background-image:none!important;"), body
    for p in ("repeat", "position-x", "position-y", "size", "origin",
              "clip", "attachment"):
        assert "background-" + p + ":[background-" + p + "]!important;" \
            in body, p
    assert got["rootStyle"] == ";height:100%;" + body
    assert got["bodyStyle"] == ";background:none!important;"
    assert got["yellow"].startswith("background-color:rgb(255, 204, 0)")
    assert "background-image:linear-gradient(red, blue)!important;" \
        in got["image"]
    assert got["own"] == "" and got["ownRoot"] == ";height:100%;"
    assert got["ownBody"] == ""
    assert got["neither"] == "" and got["clear"] == ""
    # a style the root already had is kept
    assert got["kept"] == "color:red;height:100%;"


@NO_JS
def test_a_box_whose_scripts_run_is_pictured_by_the_same_rule():
    js = _call("hbDoc", "<p>x</p>", {"js": 1}, {}, "n0nce")
    helper = js[js.index("<script>"):js.index("</script>")]
    assert "var PG=function hbPage(W){" in helper
    assert ",RT=function hbRoot(h,bg){" in helper
    # applied to the copy it posts, after its scripts are taken out
    assert helper.index("q[i].parentNode.removeChild(q[i]);") \
        < helper.index("try{RT(c,PG(W).bg);}catch(x){}") \
        < helper.index("P.postMessage({jvHtmlSnapOf:id,")
    # and the picture made from the source takes it too
    part = assets.load(PART)
    assert "    hbRoot(h,pg?pg.bg:'');\n    return new XMLSerializer()" in part
    assert "h.setAttribute('style','height:100%;');" not in part


# ---- The words' ink, a full cache, a picture's alt text ---------------

@NO_JS
def test_a_page_that_paints_its_own_background_takes_the_browsers_ink():
    """body{background:#ffe8cc} with no colour of its own must not draw the
    deck's near-white words on peach, where a browser draws them black. A
    page that paints its own background (the html element or the body) is
    a web page, and its words take the browser's ink; a see-through box's
    words sit on the slide, and take the deck's."""
    got = _run(FAKE_PAGE + """
var out={};
out.body=hbPage(page({},{'background-color':'rgb(255, 232, 204)'}).W).own;
out.html=hbPage(page({'background-color':'rgb(1, 2, 3)'},{}).W).own;
out.image=hbPage(page({},{'background-image':'url(x.png)'}).W).own;
out.neither=hbPage(page({},{}).W).own;
out.clear=hbPage(page({},{'background-color':'rgba(10, 20, 30, 0)'}).W).own;
var L={ink:'#eeeeee',font:'Georgia'};
out.seeThrough=hbDoc('<p>x</p>',{},L);
out.page=hbDoc('<p>x</p>',{},{ink:'#eeeeee',font:'Georgia',own:1});
out.live=hbDoc('<p>x</p>',{js:1},{ink:'#eeeeee',own:1},'n0nce');
console.log(JSON.stringify(out));""")
    assert [got[k] for k in ("body", "html", "image", "neither", "clear")] \
        == [True, True, True, False, False], got
    see, own, live = got["seeThrough"], got["page"], got["live"]
    head = own[:own.index("<body>")]
    assert "<style>html{color:#eeeeee;}</style>" in see
    assert "color:" not in head.replace("print-color-adjust", ""), head
    assert "font-family:Georgia;" in own
    # a box whose scripts run always carries the deck's ink, in the style
    # element just before its helper -- which decides, in its own frame
    assert "<style>html{color:#eeeeee;}</style><script>(function(){" in live
    # and where the rule cannot see is written down (the follow-up
    # review): the page is measured with the internet off, so a background
    # only a style sheet from the internet sets is not seen there
    fmt = " ".join((Path(assets.__file__).parents[3] / "DECK-FORMAT.md")
                   .read_text(encoding="utf-8").split())
    assert ("a background that only a style sheet from the internet sets "
            "is not seen there: its words keep the deck's ink unless the "
            "HTML gives them a colour") in fmt
    helps = " ".join(assets.load("html/help.html").split())
    assert ("A page background set by a style sheet loaded from the "
            "internet is seen only in an HTML box whose scripts run: in any "
            "other HTML box, give the words a colour in the HTML.") in helps


@NO_JS
def test_the_helper_gives_the_page_the_browsers_ink_as_its_scripts_left_it():
    """hbHelper's text as it ships, run over a frame made of objects: the
    deck's ink (the style element just before the helper) goes once the
    HTML is read if the page then paints its own background (a script may
    have painted it), and stays on a see-through page. Also: a page whose
    own window.onload paints it (the helper's load listener is the page's
    first, so it asks a tick after load, not at it); a page a timer or a
    click paints through the style or class of the html element or the
    body; and a page painted any other way, asked when it is pictured."""
    got = _run(FAKE_PAGE + r"""
// the helper's own code is a Function: it reads the engine's globals
globalThis.XMLSerializer=function(){
  this.serializeToString=function(){return '<x/>';};};
function frame(bodyBg,paintLater){
  var p=page({},bodyBg?{'background-color':bodyBg}:{});
  var head={gone:[],removeChild:function(x){head.gone.push(x);
    x.parentNode=null;}};
  var ink={tagName:'STYLE',parentNode:head};
  var D=p.W.document,ls={},wl={},gl={},mos=[],posted=[];
  D.currentScript={previousElementSibling:ink,remove:function(){}};
  D.addEventListener=function(t,f){(ls[t]=ls[t]||[]).push(f);};
  D.querySelectorAll=function(){return [];};
  p.H.cloneNode=function(){var c=el();c.querySelectorAll=function(){
    return [];};return c;};
  p.B.innerText='Painted later';
  p.W.addEventListener=function(t,f){(wl[t]=wl[t]||[]).push(f);};
  p.W.focus=function(){};
  var P={postMessage:function(m){posted.push(m);}};
  function MO(cb){var o={cb:cb,on:[],off:0,observe:function(t,opt){
    o.on.push([t===p.H?'html':t===p.B?'body':'?',opt]);},
    disconnect:function(){o.off++;}};mos.push(o);return o;}
  var run=new Function('parent','window','document','MutationObserver',
    'addEventListener',hbHelper('n0nce'));
  run(P,p.W,D,MO,function(t,f){(gl[t]=gl[t]||[]).push(f);});
  function inkMo(){return mos.filter(function(o){return o.on.some(
    function(x){return x[1]&&x[1].attributeFilter;});})[0];}
  return {fire:function(){(ls.DOMContentLoaded||[]).forEach(function(f){
      f();});},
    // the page's own load handler, set after the helper's
    onload:function(f){(wl.load=wl.load||[]).push(f);},
    load:function(){(wl.load||[]).forEach(function(f){f();});},
    paint:function(){var g=p.W.getComputedStyle;p.W.getComputedStyle=
      function(x){return x===p.B?css({'background-color':paintLater}):g(x);};},
    mutate:function(){var o=inkMo();o.cb([{type:'attributes',
      attributeName:'style',target:p.B}]);},
    watched:function(){var o=inkMo();return o?{on:o.on.map(function(x){
      return x[0]+':'+x[1].attributeFilter.join(',');}),off:o.off}:null;},
    snap:function(){(gl.message||[]).forEach(function(f){
      f({source:P,data:{jvHtmlSnap:5}});});
      return posted.filter(function(m){return m.jvHtmlSnapOf===5;})[0];},
    gone:function(){return head.gone.length===1&&ink.parentNode===null;}};
}
function tick(){return new Promise(function(r){setTimeout(r,5);});}
var out={};
var a=frame('rgb(255, 232, 204)');a.fire();out.peach=a.gone();
var b=frame('');b.fire();out.seeThrough=b.gone();
var c=frame('','rgb(0, 170, 68)');c.paint();c.fire();out.scripted=c.gone();
// window.onload paints the body: not when the HTML is read, not in the
// helper's own load listener -- a tick later, after the page's
var d=frame('','rgb(204, 230, 255)');d.onload(function(){d.paint();});
d.fire();out.onloadRead=d.gone();d.load();out.onloadAtLoad=d.gone();
// a timer paints the body's style: the attribute is watched
var e=frame('','rgb(255, 214, 231)');e.fire();out.timerRead=e.gone();
out.watched=e.watched();
// a page painted where nothing is watched (a style sheet a script adds)
var f=frame('','rgb(1, 2, 3)');f.fire();f.load();
tick().then(function(){
  out.onloadAfter=d.gone();
  e.paint();e.mutate();out.timer=e.gone();out.unwatched=e.watched().off;
  f.paint();out.unseen=f.gone();
  var m=f.snap();out.snapped=f.gone();out.snapText=m&&m.text;
  // a see-through page loaded keeps the deck's ink
  b.load();return tick();
}).then(function(){out.seeThroughLoaded=b.gone();
  console.log(JSON.stringify(out));});""")
    assert [got[k] for k in ("peach", "seeThrough", "scripted")] \
        == [True, False, True], got
    # window.onload: the helper's load listener runs first, so it asks a
    # tick later, once the page's own handlers have painted
    assert [got[k] for k in ("onloadRead", "onloadAtLoad", "onloadAfter")] \
        == [False, False, True], got
    # the html element from the start, the body once there is one
    assert got["watched"] == {"on": ["html:style,class", "body:style,class"],
                              "off": 0}, got["watched"]
    assert got["timerRead"] is False and got["timer"] is True, got
    assert got["unwatched"] == 1, got  # and it stops watching
    assert got["unseen"] is False and got["snapped"] is True, got
    assert got["snapText"] == "Painted later"
    assert got["seeThroughLoaded"] is False, got


def _picture_half(*names: str) -> str:
    part = assets.load(PART)
    return "\n".join([lift_var(part, "HB_BGS"), lift_var(part, "HB_PICS")]
                     + [lift_fn(part, n) for n in names])


PICTURE_STUBS = r"""
var R0={w:128,h:72};
function hbPicKey(a){return a.html+'|'+(a.w||0);}
function hbRefSize(){return R0;}
function hbLook(){return {ink:'#eeeeee',font:'x'};}
function hbCsp(){return '';}
function hbSrcdoc(a){return 'doc:'+a.html;}
function hbRunHere(a){return {js:a.js?1:0};}
function hbPage(W){return {bg:'background-color:peach!important;',own:true};}
function hbXhtml(a,s,pg){return a.html+'#'+(pg?pg.bg+(pg.own?'own':''):'?');}
function hbSvgOf(x){return x;}
function hbPicOk(){return true;}
function hbPng(url){return Promise.resolve(url);}
var snapped=null;
function hbSnap(){return Promise.resolve(snapped);}
var imgs=[];
function miniBox(){return {appendChild:function(im){imgs.push(im);}};}
var document={body:{appendChild:function(f){f.parentNode=document.body;
    setTimeout(function(){(f.ls.load||[]).forEach(function(g){g();});},0);}},
  createElement:function(tag){return {tag:tag,ls:{},style:{},
    setAttribute:function(){},addEventListener:function(t,g){
      (this.ls[t]=this.ls[t]||[]).push(g);},
    remove:function(){this.parentNode=null;},contentWindow:{}};}};
function settle(){return new Promise(function(r){setTimeout(r,30);})
  .then(function(){return hbBgLine;})
  .then(function(){return new Promise(function(r){setTimeout(r,30);});});}
"""


@NO_JS
def test_a_deck_of_61_html_boxes_keeps_every_pictures_background():
    """The background cache must not be emptied when its 61st entry is
    asked for while the first 60 are still being measured, since both
    callers read the answer back from the cache: otherwise in a deck of 61
    HTML boxes the strip's thumbnails and the .pptx pictures of boxes 1 to
    60 lose the page's background. The real functions, run over a page
    made of objects: every thumbnail and every .pptx picture keeps it, and
    a second pass of the strip measures nothing again."""
    got = _run(_picture_half("hbPageNow", "hbOwnNow", "hbOwnSet",
                             "hbPageOf", "hbPicUrl", "miniHtml",
                             "hbPptxPictures") + PICTURE_STUBS + r"""
var boxes=[];
for(var i=1;i<=61;i++) boxes.push({k:'html',w:10,h:10,
  html:'<style>body{background:#ffe8cc}</style><p>Box '+i+'</p>'});
var pres={slides:[{annots:boxes}]};
var made=0,mk=document.createElement;
document.createElement=function(t){if(t==='iframe') made++;
  return mk.call(document,t);};
function svg(u){return decodeURIComponent(String(u||'').split(',').slice(1)
  .join(','));}
boxes.forEach(function(a){miniHtml({},a,pres.slides[0]);});
var out={};
settle().then(function(){
  out.thumbs=imgs.map(function(im){return svg(im.src);});
  out.measured=made;
  imgs.length=0;
  boxes.forEach(function(a){miniHtml({},a,pres.slides[0]);});
  out.again=made;
  out.second=imgs.map(function(im){return svg(im.src);});
  var o={},jobs=[];
  hbPptxPictures(o,jobs);
  return Promise.all(jobs).then(function(){
    out.pptx=boxes.map(function(a){return svg(o['jvhtml:'+hbPicKey(a)]);});
    out.own=[hbOwnNow(boxes[60].html),hbOwnNow(boxes[0].html)||null];
  });
}).then(function(){console.log(JSON.stringify(out));});""")
    peach = "#background-color:peach!important;own"
    assert got["measured"] == 61 and got["again"] == 61, got["again"]
    for name in ("thumbs", "second", "pptx"):
        bad = [i + 1 for i, u in enumerate(got[name])
               if not (u or "").endswith(peach)]
        assert len(got[name]) == 61 and not bad, (name, bad[:5])
    # the ink a frame is drawn with, kept per source for the 60 sources
    # measured last; a box measured before them is known by its picture's
    # key (hbFrame reads hbPageNow first)
    assert got["own"] == [True, None], got["own"]


@NO_JS
def test_a_pictured_scripts_alt_text_is_what_the_picture_shows():
    """A box whose scripts ran is pictured as they left it, so its .pptx
    alt text must not quote the source ("The script has not run" under a
    picture saying it had). The alt text is the words the frame's helper
    posts with the picture; a picture made from the source keeps the
    source's words; the author's own alt text wins over both."""
    got = _run(_picture_half("hbPageNow", "hbOwnNow", "hbOwnSet",
                             "hbPageOf", "hbPicUrl", "hbPptxPictures",
                             "hbPptxFor", "hbMessage") + PICTURE_STUBS + r"""
var SRC='<p id=t>The script has not run</p><script>t.textContent='
  +'"The script ran"</script>';
var a={k:'html',w:40,h:30,js:1,html:SRC},s={annots:[a]};
var pres={slides:[s]};
var out={},o={},jobs=[];
// what the frame posts arrives through hbMessage, from its own window
var win={},hbSnaps={7:{f:{contentWindow:win},fin:function(v){out.msg=v;}}};
hbMessage({source:{},data:{jvHtmlSnapOf:7,html:'<x/>',text:'forged'}});
out.stranger=out.msg===undefined;
hbMessage({source:win,data:{jvHtmlSnapOf:7,html:'<html/>',
  text:'  The script\n ran  '}});
snapped=out.msg;
hbPptxPictures(o,jobs);
Promise.all(jobs).then(function(){
  var box={x:1,y:2,w:40,h:30};
  out.ran=hbPptxFor(a,s,box,{orig:o});
  out.named=hbPptxFor({k:'html',w:40,h:30,js:1,html:SRC,alt:'Mine'},s,box,
    {orig:o});
  hbMessage({source:win,data:{jvHtmlSnapOf:7,html:'<html/>'}});
  out.noText=out.msg;
  snapped=null;
  var o2={},j2=[],b={k:'html',w:20,h:30,html:SRC};
  pres.slides=[{annots:[b]}];
  hbPptxPictures(o2,j2);
  return Promise.all(j2).then(function(){
    out.source=hbPptxFor(b,pres.slides[0],box,{orig:o2});});
}).then(function(){console.log(JSON.stringify(out));});""")
    assert got["stranger"] is True
    assert got["ran"]["t"] == "image" and \
        got["ran"]["alt"] == "The script ran", got["ran"]
    assert got["named"]["alt"] == "Mine"
    assert got["noText"] == {"html": "<html/>", "text": None}
    assert got["source"]["t"] == "image" and \
        got["source"]["alt"] == "The script has not run", got["source"]
    # and the helper posts the words its page shows, with the picture
    js = _call("hbDoc", "<p>x</p>", {"js": 1}, {}, "n0nce")
    assert 'text:String((D.body&&D.body.innerText)||"")' in js


# a clock of the probe's own: setTimeout runs in virtual time, and each
# step lets the promises settle, so a wait of seconds takes none and the
# order of what happens is exact
CLOCK = r"""
var REAL=setTimeout,NOW=0,TM=[],SEQ=0;
globalThis.setTimeout=function(f,ms){var t={at:NOW+Math.max(0,+ms||0),f:f,
  n:SEQ++};TM.push(t);return t;};
globalThis.clearTimeout=function(t){var i=TM.indexOf(t);if(i>=0)TM.splice(i,1);};
function runClock(until,then){(function step(){
  TM.sort(function(a,b){return a.at-b.at||a.n-b.n;});
  if(!TM.length||TM[0].at>until){NOW=until;then();return;}
  var t=TM.shift();NOW=t.at;t.f();REAL(step,0);})();}
function frame(name,loaded,js){var ls=[];return {name:name,__jvLoaded:loaded,
  getAttribute:function(){return js?'allow-scripts':'';},contentDocument:null,
  addEventListener:function(t,f){ls.push(f);},
  load:function(){this.__jvLoaded=1;ls.forEach(function(f){f();});}};}
function inkOf(f){var r;f.__jvInk=new Promise(function(x){r=x;});
  return function(){f.__jvInk=null;f.__jvLoaded=0;r();};}
"""


@NO_JS
def test_a_print_waits_for_a_frames_ink_and_counts_a_frame_already_drawn():
    """A frame whose page was not measured yet is drawn with the deck's
    ink and set again in place once its ink is known (hbFrame), so a print
    or a standalone export waits for that first, and then for each frame's
    load, a frame that loaded before anyone asked counting at once (an
    opaque frame's document cannot be read to tell). The frame's first
    document, the one with the deck's ink, loads before its ink is known,
    and is not what is printed; a print that waited only for loads would
    pass wrongly."""
    ready = lift_fn(assets.load(PART), "hbFramesReady")
    got = _run(ready + CLOCK + r"""
var log=[];
var drawn=frame('drawn',1),late=frame('late',0),inky=frame('inky',0);
var setInk=inkOf(inky);
var FS=[drawn,late,inky];
function $$(){return FS;}
hbFramesReady({}).then(function(){log.push('ready@'+NOW);});
setTimeout(function(){log.push('late loads@'+NOW);late.load();},20);
setTimeout(function(){log.push('inky loads, deck ink@'+NOW);inky.load();},40);
setTimeout(function(){log.push('ink known@'+NOW);setInk();},60);
setTimeout(function(){log.push('inky loads again@'+NOW);inky.load();},120);
runClock(20000,function(){console.log(JSON.stringify(log));});""")
    assert got == ["late loads@20", "inky loads, deck ink@40",
                   "ink known@60", "inky loads again@120", "ready@150"], got


@NO_JS
def test_a_print_waits_for_every_ink_still_being_measured_within_a_cap():
    """A deck of 140 HTML boxes must not export as soon as it opens: the
    print's wait for the inks still being measured must not be cut at a
    flat three seconds, or light pages are written with the deck's light
    ink. The wait is three seconds and a tenth of a second more for each
    frame still being measured; then each frame's load, up to three
    seconds; then a moment more where scripts run, so it always ends."""
    ready = lift_fn(assets.load(PART), "hbFramesReady")
    got = _run(ready + CLOCK + r"""
var out={},FS=[];
function $$(){return FS;}
// forty frames whose inks come one every tenth of a second: four seconds
var many=[];for(var i=0;i<40;i++) many.push(frame('f'+i,1));
FS=many;
var known=0;
many.forEach(function(f,i){var set=inkOf(f);setTimeout(function(){
  set();known++;setTimeout(function(){f.load();},10);},100*(i+1));});
hbFramesReady({}).then(function(){out.many=NOW;out.known=known;
  out.drawn=many.filter(function(f){return f.__jvLoaded;}).length;
  // five inks that never come, their frames drawn: 3 s + 5 x 0.1 s
  var stuck=[];for(var i=0;i<5;i++){stuck.push(frame('s'+i,1));
    inkOf(stuck[i]);stuck[i].__jvLoaded=1;}
  FS=stuck;var t=NOW;
  return hbFramesReady({}).then(function(){out.stuck=NOW-t;
    // two inks that never come, frames that never load, scripts on:
    // 3.2 s, then 3 s for the loads, then 0.4 s
    var dead=[frame('d0',0,1),frame('d1',0)];
    dead.forEach(function(f){inkOf(f);});
    FS=dead;t=NOW;
    return hbFramesReady({}).then(function(){out.dead=NOW-t;});});
}).then(function(){console.log(JSON.stringify(out));});
runClock(60000,function(){});""")
    assert got["known"] == 40 and got["drawn"] == 40, got
    assert got["many"] == 4000 + 10 + 30, got
    assert got["stuck"] == 3000 + 500 + 30, got
    assert got["dead"] == 3000 + 200 + 3000 + 400, got


@NO_JS
def test_the_guard_takes_the_keyboard_back_and_wakes_only_on_a_click():
    """hbKeyGuard as it ships, in a JS engine, over a page made of a few
    objects: a frame that takes the keyboard gives it back; a key posted
    by a sleeping box is nothing; a real press on a box whose scripts run
    wakes it (and is not the show's); only then does its key reach the
    show, and the box sleeps again; an editor's box never wakes."""
    guard = lift_fn(assets.load(PART), "hbKeyGuard")
    got = _run(guard + r"""
function L(){var m={};return {on:function(t,f){(m[t]=m[t]||[]).push(f);},
  fire:function(t,e){(m[t]||[]).forEach(function(f){f(e);});}};}
var tasks=[],told=[],sent=[];
var W=L(),D=L();
function El(tag,cls,parent){
  var e={tagName:tag,cls:new Set(cls),parent:parent,isConnected:true,kids:[]};
  e.classList={add:function(c){e.cls.add(c);},remove:function(){
      [].forEach.call(arguments,function(c){e.cls.delete(c);});},
    contains:function(c){return e.cls.has(c);}};
  e.closest=function(sel){
    var want=sel.split('.').filter(Boolean),n=e;
    while(n){if(want.every(function(c){return n.cls.has(c);}))return n;
      n=n.parent;}
    return null;};
  e.querySelector=function(){return e.kids.filter(function(k){
    return k.tagName==='IFRAME';})[0]||null;};
  e.focus=function(){D.activeElement=e;D.fire('focusin',{target:e});};
  e.blur=function(){if(D.activeElement===e)D.activeElement=D.body;};
  if(parent) parent.kids.push(e);
  return e;
}
D.body=El('BODY',[],null);D.activeElement=D.body;
D.addEventListener=function(t,f){D.on(t,f);};
D.dispatchEvent=function(ev){sent.push(ev.key);};
W.document=D;W.addEventListener=function(t,f){W.on(t,f);};
W.setTimeout=function(f){tasks.push(f);};W.setInterval=function(){};
W.focus=function(){};
W.KeyboardEvent=function(t,o){this.type=t;this.key=o.key;};
function run(){var t=tasks.splice(0);t.forEach(function(f){f();});}
var deck=El('DIV',['deck'],null),stage=El('DIV',[],deck);
var box=El('DIV',['an-item','an-html','an-html-live'],stage);
var f=El('IFRAME',['an-htmlframe'],box);
f.contentWindow={postMessage:function(m){told.push(m);}};
var face=El('P',[],box);
var input=El('INPUT',[],deck);
hbKeyGuard(W,{wake:1});
var out={};
// a text field has the keyboard; the frame takes it; the page takes it back
input.focus();D.activeElement=f;W.fire('blur',{});run();
out.back=D.activeElement===input;
// a key posted by the sleeping box
W.fire('message',{data:{jvHtmlKey:'ArrowRight'},source:f.contentWindow});
out.sleepingKey=sent.slice();
// an untrusted press does nothing; a real one wakes the box
function press(t,trusted){var ev={target:t,isTrusted:trusted,stopped:0,
  prevented:0,stopPropagation:function(){ev.stopped=1;},
  preventDefault:function(){ev.prevented=1;}};D.fire('pointerdown',ev);
  return ev;}
var p0=press(face,false);
out.fake=[box.cls.has('an-awake'),p0.stopped];
var p1=press(face,true);
out.wake=[box.cls.has('an-awake'),p1.stopped,p1.prevented,
  D.activeElement===f,JSON.stringify(told)];
// the awake box, with the keyboard, hands a key: the show's; it sleeps
W.fire('blur',{});run();
out.keptAwake=D.activeElement===f;
W.fire('message',{data:{jvHtmlKey:'Tab'},source:f.contentWindow});
W.fire('message',{data:{jvHtmlKey:' '},source:f.contentWindow});
out.key=[sent.slice(),box.cls.has('an-awake'),JSON.stringify(told)];
// in the editor, no box wakes
deck.cls.add('editing');
var p2=press(face,true);
out.editor=[box.cls.has('an-awake'),p2.stopped];
console.log(JSON.stringify(out));""")
    assert got["back"] is True, "the frame kept the keyboard"
    assert got["sleepingKey"] == [], "a sleeping box stepped the show"
    assert got["fake"] == [False, 0]
    awake, stopped, prevented, focused, told = got["wake"]
    assert awake and stopped and prevented and focused, got["wake"]
    assert '"jvHtmlWake":1' in told
    assert got["keptAwake"] is True, "the woken box lost the keyboard"
    keys, still_awake, told = got["key"]
    assert keys == [" "], "only a show key, and only from the woken box"
    assert still_awake is False and '"jvHtmlSleep":1' in told
    assert got["editor"] == [False, 0]


# ---- the source editor's undo (finding: Ctrl+Z took a letter) --------------

@NO_JS
def test_ctrl_z_takes_back_a_run_of_typing_not_a_letter():
    """cbHistory as it ships, over a textarea made of an object: typing a
    run, then a pause, a Backspace run and an Enter, steps back run by run
    and forward again."""
    hist = lift_fn(assets.load(CODE), "cbHistory")
    got = _run(hist.replace("Date.now()", "clock") + r"""
var CB_UNDO_PAUSE=1000,CB_UNDO_MAX=300,clock=0;
var ls={};
var ta={value:'<p>',selectionStart:3,selectionEnd:3,
  addEventListener:function(t,f){(ls[t]=ls[t]||[]).push(f);},
  dispatchEvent:function(e){(ls[e.type]||[]).forEach(function(f){f(e);});},
  setSelectionRange:function(s,e){this.selectionStart=s;this.selectionEnd=e;}};
globalThis.Event=function(t){this.type=t;};
function key(type,data,apply){
  var e={inputType:type,data:data,prevented:0,
    preventDefault:function(){e.prevented=1;}};
  (ls.beforeinput||[]).forEach(function(f){f(e);});
  if(e.prevented) return;
  apply();(ls.input||[]).forEach(function(f){f({});});
}
function typed(s){s.split('').forEach(function(c){clock+=50;
  key('insertText',c,function(){var v=ta.value,p=ta.selectionStart;
    ta.value=v.slice(0,p)+c+v.slice(p);ta.selectionStart=ta.selectionEnd=p+1;});
});}
cbHistory(ta);
typed(' hello world');
clock+=3000;typed('!!');
clock+=50;key('deleteContentBackward',null,function(){
  ta.value=ta.value.slice(0,-1);ta.selectionStart=ta.selectionEnd-=1;});
var out=[ta.value];
ta.__jvHist.undo();out.push(ta.value);
ta.__jvHist.undo();out.push(ta.value);
ta.__jvHist.undo();out.push(ta.value);
ta.__jvHist.undo();out.push(ta.value);
key('historyRedo',null,function(){});out.push(ta.value);
ta.__jvHist.redo();out.push(ta.value);
console.log(JSON.stringify(out));""", code=True)
    assert got == ["<p> hello world!", "<p> hello world!!",
                   "<p> hello world", "<p>", "<p>",
                   "<p> hello world", "<p> hello world!!"], got


def test_the_history_and_the_board_call_it_an_html_box():
    hist = assets.load("js/deck/46-history.js")
    assert "web:'web page',code:'code box',html:'HTML box'};" in hist
    board = assets.load("js/deck/50-review-and-overview.js")
    assert "html:'HTML box'};" in board
