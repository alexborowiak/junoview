"""More colour schemes, Time of day, and Logbook pages.

Eye-friendly and colourblind-friendly schemes, and a dynamic theme that
changes with the time of day. The contrast of every new scheme is held by
test_theme_system.py and test_a_theme_reaches_everything.py
(theme_pairs.SCHEMES); these tests hold the rest.
"""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets
from junoview.render.page import scheme_boot_js


def _run(src: str) -> object:
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "t.js"
        p.write_text(src, encoding="utf-8", newline="\n")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:3000]
    return json.loads(r.stdout.strip().splitlines()[-1])


HOURS = [0, 4, 5, 8, 9, 12, 16, 17, 19, 20, 23]
WANT = ["night", "night", "dawn", "dawn", "day", "day", "day", "dusk",
        "dusk", "night", "night"]
CLASSES = {"dawn": "light th-dawn", "day": "light th-day",
           "dusk": "th-dusk", "night": "th-night"}


def test_time_of_day_has_four_times():
    js = assets.app_js()
    got = _run(lift_fn(js, "timePhase") + "\nconsole.log(JSON.stringify("
               + json.dumps(HOURS) + ".map(timePhase)));\n")
    assert got == WANT
    # the four, and Night is Night reading's own classes
    for k, cls in CLASSES.items():
        assert f"{k}:['{cls}'" in js.replace("\n", "").replace(
            "  ", "") or f"{k}:['{cls}'," in js
    assert "['night','th-night','Night reading','Easy on the eyes'," in js
    assert "['time',null,'Time of day','Changes through the day',null]" in js
    assert "?(systemIsLight()?'light':''):sc[0]==='time'?timeClasses():sc[1];" \
        in js
    assert "setInterval(timeTick,60000);" in js
    assert "if(!document.hidden) timeTick();" in js


def test_the_first_paint_answers_time_of_day_by_the_hour():
    cases = []
    for h in HOURS:
        cases.append(
            "(function(){var store={'plotline-scheme':'time',"
            "'plotline-scheme-picked':'1'};"
            "globalThis.localStorage={getItem:function(k){"
            "return store.hasOwnProperty(k)?store[k]:null;}};"
            "globalThis.window=globalThis;"
            "globalThis.matchMedia=function(){return {matches:false};};"
            "var RD=Date;globalThis.Date=function(){return {getHours:"
            f"function(){{return {h};}}}};}};"
            "globalThis.document={body:{className:'x'}};"
            "(function(){" + scheme_boot_js() + "})();"
            "globalThis.Date=RD;return document.body.className;})()")
    got = _run("console.log(JSON.stringify([" + ",".join(cases) + "]));\n")
    assert got == ["x " + CLASSES[w] for w in WANT]


def test_the_menu_is_grouped_and_has_logbook_pages():
    js = assets.app_js()
    block = js.split("var SCHEMES=[", 1)[1].split("];", 1)[0]
    groups = re.findall(r"\['[a-z-]+',(?:null|'[^']*'),'[^']*',\s*'([^']+)'",
                        block.replace("\n", ""))
    # each group in one run, in the menu's order
    runs = [g for i, g in enumerate(groups) if i == 0 or groups[i - 1] != g]
    assert runs == ["Everyday", "Easy on the eyes", "Colour-blind friendly",
                    "High contrast", "Changes through the day"]
    assert "if(sc[3]!==grpName) group(sc[3]);" in js
    assert "group('Logbook pages');" in js
    assert ("var DOC_PAGES=[['theme','Like the theme'],['soft','Light paper'],"
            "\n    ['white','White']];") in js.replace("\r\n", "\n")
    assert "document.body.classList.toggle('doc-soft',k==='soft');" in js
    css = assets.core_css()
    assert ".jv-scheme-grp{break-inside:avoid;" in css
    assert "column-count:2" in css


def test_a_logbook_page_reads_the_schemes_document_page_first():
    css = assets.core_css()
    # Forest's page is a quieter slate green than its chrome's paper
    m = re.search(r"body\.th-forest,body\.th-forestblue\{([^}]+)\}", css)
    assert m and "--doc-page:#1b2622;" in m.group(1)
    for cls in ("doc-soft", "doc-white"):
        assert f"body.{cls}{{--doc-page:" in css
    # ...and after every scheme, so a choice wins over the scheme's own
    assert css.index("body.doc-white{") > css.index("body.th-dusk{")
    assert css.index("body.doc-soft{") > css.index(
        "body.th-forest,body.th-forestblue{")
    paper = lift_fn(assets.deck_js(), "appPaper")
    assert "page:v('--doc-page',v('--paper','#ffffff'))" in paper
    assert "ink:v('--doc-ink',v('--ink','#16202b'))" in paper
