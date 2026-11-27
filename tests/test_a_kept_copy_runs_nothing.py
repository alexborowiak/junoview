"""A saved file's kept copies run nothing.

A card's kept copy is HTML from a file that may be untrusted, so every copy
is read through ``keptBody`` (10-decks.js), which removes what ``outputs.py``
``_inert`` removes from stored HTML (``<img onerror>``, ``javascript:``
links, a frame's ``srcdoc``, a ``<meta>`` redirect). The two must answer
alike, value by value. ``test_a_kept_copy_runs_nothing_in_a_browser.py``
opens the files.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets
from junoview.notebook import outputs


def _run(fns: tuple[str, ...], body: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JavaScript engine")
    src = assets.deck_js()
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text("\n".join(lift_fn(src, f) for f in fns) + "\n" + body,
                     encoding="utf-8")
        r = subprocess.run(eng[0] + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=eng[1], timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


ATTRS = [
    ("img", "onerror", "f()"), ("svg", "onload", ""), ("a", "ONCLICK", "f"),
    ("details", "ontoggle", "f()"), ("p", "once", "x"), ("p", "data-on", "x"),
    ("a", "href", "javascript:f()"), ("a", "href", "JavaScript:f()"),
    ("a", "href", " \x01java\nscript:f()"), ("a", "href", "vb\tscript:x"),
    ("a", "xlink:href", "javascript:f()"), ("form", "action", "javascript:f"),
    ("button", "formaction", "javascript:f()"),
    # a button's reference to a form of the page
    ("button", "form", "op-nb-form"), ("input", "FORM", "x"),
    ("button", "formaction", "/x"), ("button", "type", "submit"),
    ("p", "format", "x"), ("p", "data-form", "x"),
    ("animate", "values", "a;javascript:f()"), ("set", "to", "javascript:f"),
    ("p", "title", "see javascript: the good parts"),
    ("p", "style", "background:url(javascript:f())"),
    ("a", "href", "https://example.com/?a=javascript&b=:"),
    ("a", "href", "https://example.com/#x"), ("a", "href", "#x"),
    ("a", "href", "mailto:a@b.c"), ("img", "src", "x.png"),
    ("img", "src", "data:image/png;base64,iVBORw0KGgo="),
    ("a", "href", "data:text/csv;base64,YSxi"), ("p", "class", "a b"),
    ("p", "style", "color:red"), ("input", "type", "checkbox"),
    ("use", "href", "#m1"), ("use", "xlink:href", " #m1"),
    ("use", "href", "x.svg#m"), ("use", "xlink:href", "data:image/svg+xml,x"),
    ("use", "x", "73"), ("iframe", "src", "javascript:f()"),
    ("div", "data-title", "two: one"),
]


def test_an_attribute_is_kept_by_both_or_by_neither():
    js = _run(("keptAttr",), "console.log(JSON.stringify("
              + json.dumps(ATTRS) + ".map(function(a){"
              "return keptAttr(a[0],a[1],a[2]);})));")
    py = [outputs._attr_ok(t, k.lower(), v) for t, k, v in ATTRS]
    assert dict(zip(map(str, ATTRS), js, strict=True)) \
        == dict(zip(map(str, ATTRS), py, strict=True))


def test_the_page_s_own_spec_and_a_picture_are_not_searched():
    long = "A" * 5000
    js = _run(("keptAttr",), "console.log(JSON.stringify(["
              "keptAttr('div','data-plotly','{\"t\":\"javascript: a title\"}'),"
              f"keptAttr('img','src','data:image/png;base64,{long}'),"
              f"keptAttr('img','alt','data:image/png;javascript:{long}'),"
              f"keptAttr('animate','values','data:image/png,x;javascript:{long}'"
              f"),keptAttr('use','href','data:image/svg+xml,{long}'),"
              "keptAttr('template','shadowrootmode','open')]));")
    assert js == [True, True, False, False, False, False]


TAGS = [(t, {}) for t in (
    "p", "img", "table", "style", "svg", "input", "form", "video", "details",
    "math", "a", "link", "template", "noscript", "script", "xmp", "noembed",
    "noframes", "frame", "frameset", "applet", "portal", "fencedframe",
    "base", "object", "embed")] + [
    ("meta", {"charset": "utf-8"}), ("meta", {"http-equiv": "refresh"}),
    ("embed", {"src": "data:application/pdf;base64,JVBERi0="}),
    ("object", {"data": "data:image/png;base64,iVBORw0KGgo="}),
    ("object", {"data": "data:text/html,x"}),
    ("object", {"data": "javascript:f()"}),
    ("embed", {"src": "data:image/svg+xml,x"}),
    ("embed", {"src": "data:image/png,x", "data": "data:text/html,x"}),
]


def test_an_element_is_kept_by_both_or_by_neither():
    js = _run(("keptTag",), "console.log(JSON.stringify("
              + json.dumps(TAGS) + ".map(function(t){return keptTag(t[0],"
              "function(k){return k in t[1]?t[1][k]:null;});})));")
    for (tag, at), got in zip(TAGS, js, strict=True):
        ok = (tag not in outputs._DROP_CONTENT
              and outputs._tag_ok(tag, list(at.items())))
        assert (got == 1) == ok, (tag, at)
        # ...and what goes with its content goes with it in both
        assert (got == -1) == (tag in outputs._DROP_CONTENT), tag
    # a frame is the one thing kept here and not there: sealed off instead
    assert not outputs._tag_ok("iframe", [])
    assert _run(("keptTag",), "console.log(keptTag('iframe',function(){"
                "return null;}));") == 1


def test_a_form_goes_and_what_is_in_it_stays():
    """A form's own handler is removed, as is its button's reference to a
    form elsewhere; its fields and buttons are kept."""
    got = outputs._inert('<div><form action="x" target="_blank"><input '
                         'name="q"/><button form="f" class="b">Go</button>'
                         '</form><b>after</b></div>')
    assert got == ('<div><input name="q"/><button class="b">Go</button>'
                   '<b>after</b></div>')
    # asked of it however it is written, and of a button alone
    assert "form" not in outputs._inert("<FORM\n><p>x</p></FORM>")
    assert outputs._inert('<button form=f>x</button>') == "<button>x</button>"
    # (a word is a word, and so is an attribute of another name)
    for same in ("<p>a form, formed</p>", '<p format="x">y</p>',
                 '<p style="transform: none">x</p>'):
        assert outputs._inert(same) == same


def test_a_frame_that_could_be_this_page_is_sealed():
    here = {"href": "http://127.0.0.1:8731/nb/x.html",
            "origin": "http://127.0.0.1:8731"}
    at = ["https://www.youtube.com/embed/x", "http://127.0.0.1:8050/",
          "//example.com/a", "", "fig.html", "/api/x", "about:blank",
          "http://127.0.0.1:8731/", "data:text/html,x", "blob:http://a/b",
          "javascript:f()", "http://["]
    js = _run(("keptFrameAway",), "console.log(JSON.stringify("
              + json.dumps(at) + ".map(function(u){return keptFrameAway(u,"
              + json.dumps(here) + ");})));")
    assert js == [True, True, True] + [False] * 9
    # a page opened from a file has no origin to share
    js = _run(("keptFrameAway",), "console.log(JSON.stringify([keptFrameAway("
              "'https://a.b/',{href:'file:///c/x.html',origin:'null'}),"
              "keptFrameAway('y.html',{href:'file:///c/x.html',"
              "origin:'null'})]));")
    assert js == [True, False]


def test_every_kept_copy_is_read_through_it():
    js = assets.load("js/deck/10-decks.js")
    # (a copy's own HTML was parsed in a <template> here, and only a copy's)
    assert "createElement('template')" not in js
    for fn, read in (("embBody", "e._node=keptNode(e.html);"),
                     ("frameCode", "var n=keptNode(e.code);"),
                     ("cloneCode", "var n=keptNode(e.code);"),
                     ("frameFromVerCard", "keptBody(card.html)"),
                     ("framePartFromSnap", "var b=keptNode(html);")):
        assert read in lift_fn(js, fn), fn
    col = assets.load("js/deck/64-collections.js")
    assert "keptBody(it.cap).childNodes" in col
    assert "innerHTML=it.cap" not in col
    # into a document that runs and fetches nothing
    body = lift_fn(js, "keptBody")
    assert "new DOMParser().parseFromString(" in body and "keptClean(" in body


def test_a_text_box_is_counted_without_being_drawn():
    """Found beside it: cascCount read a box's own HTML in a <div> of the
    page, where an <img> in it loads."""
    js = lift_fn(assets.load("js/deck/17-text-builds.js"), "cascCount")
    assert "document.createElement('template');d.innerHTML=a.html;" in js
