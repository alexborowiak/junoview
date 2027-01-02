r"""Equation numbers, their controls and Office maths, in a browser.

Driven in Chromium against the real app server, with a stand-in MathJax
served at the pinned address (it sets $$...$$ as a container with the
MathML it was given a table of, and hands the same MathML back), so no
network is needed. Exports are caught on the page, so nothing reaches
Downloads.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64
import io
import json
import re
import threading
import zipfile
from http.server import ThreadingHTTPServer

import pytest

from junoview.notebook.presentations import as_presentations
from junoview.server.routes import _make_handler
from junoview.server.state import _PROJECT_FILE, _AppState
from test_captions_style_and_match_in_a_browser import browser  # noqa: F401

NS = 'xmlns="http://www.w3.org/1998/Math/MathML"'
E_MC = (f'<math {NS} display="block"><mi>E</mi><mo>=</mo><mi>m</mi><msup><mi>c'
        '</mi><mn>2</mn></msup></math>')
MML = {
    "E=mc^2": E_MC,
    "a=b": f'<math {NS}><mi>a</mi><mo>=</mo><mi>b</mi></math>',
    "x": f'<math {NS}><mi>x</mi></math>',
    r"\sum_{i=1}^n x_i": (
        f'<math {NS}><munderover><mo data-mjx-texclass="OP">&#x2211;</mo>'
        '<mrow data-mjx-texclass="ORD"><mi>i</mi><mo>=</mo><mn>1</mn></mrow>'
        '<mi>n</mi></munderover><msub><mi>x</mi><mi>i</mi></msub></math>'),
    r"\broken": f'<math {NS}><merror><mtext>no</mtext></merror></math>',
}
FAKE = r"""
(function(){
  var T=@TABLE@;
  function mml(t){t=String(t).trim();
    return T[t]||'<math xmlns="http://www.w3.org/1998/Math/MathML"><mi>'
      +t.replace(/[^A-Za-z0-9]/g,'').slice(0,9)+'</mi></math>';}
  function setIn(root){
    var w=document.createTreeWalker(root,NodeFilter.SHOW_TEXT),ns=[],n;
    while((n=w.nextNode())) ns.push(n);
    ns.forEach(function(n){
      var p=n.parentElement;
      if(!p||p.closest('pre,code,script,style,textarea,mjx-container,'
        +'.mathjax_ignore')) return;
      var re=/\$\$([\s\S]+?)\$\$|\$([^$\n]+)\$/g,m,at=0,v=n.nodeValue,
        f=document.createDocumentFragment(),any=false;
      while((m=re.exec(v))){
        any=true;
        f.appendChild(document.createTextNode(v.slice(at,m.index)));
        var c=document.createElement('mjx-container');
        c.setAttribute('jax','CHTML');
        if(m[1]!=null){c.setAttribute('display','true');c.style.display='block';}
        c.style.fontSize='110%';
        var x=document.createElement('mjx-math');
        x.textContent=(m[1]||m[2]).trim();
        c.appendChild(x);
        f.appendChild(c);
        at=m.index+m[0].length;
      }
      if(!any) return;
      f.appendChild(document.createTextNode(v.slice(at)));
      p.replaceChild(f,n);
    });
  }
  window.MathJax={
    startup:{promise:Promise.resolve(),document:{render:function(){}}},
    typeset:function(els){(els||[]).forEach(setIn);},
    typesetPromise:function(els){this.typeset(els);return Promise.resolve();},
    tex2mmlPromise:function(t){return Promise.resolve(mml(t));},
    typesetClear:function(){}
  };
})();
""".replace("@TABLE@", json.dumps(MML))

CAUGHT = """(()=>{const f=window.fetch;window.__exp=[];
  window.fetch=function(u,o){if(String(u).indexOf('/api/export')>=0){
    window.__exp.push(JSON.parse(o.body));
    return Promise.resolve(new Response(JSON.stringify({ok:true,name:'x',
      path:'x'}),{status:200,headers:{'Content-Type':'application/json'}}));}
    return f.apply(this,arguments);};})()"""


@pytest.fixture
def open_file(browser, tmp_path):  # noqa: F811
    made: list = []

    def go(deck, width=1300, more=()):
        decks = as_presentations([{"name": "talk", **deck}, *more])
        (tmp_path / _PROJECT_FILE).write_text(json.dumps(
            {"presentations": decks, "open": [], "recent": []}),
            encoding="utf-8")
        st = _AppState(tmp_path)
        srv = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        ctx = browser.new_context(viewport={"width": width, "height": 800})
        ctx.add_init_script(
            "try{localStorage.setItem('plotline-tour','1');"
            "localStorage.setItem('plotline-tour-editor','1');"
            "localStorage.setItem('jv-mini-pin','1');}catch(e){}")
        ctx.route("https://cdn.jsdelivr.net/**", lambda rt: rt.fulfill(
            status=200, body=FAKE, content_type="text/javascript")
            if "tex-chtml" in rt.request.url
            else rt.fulfill(status=404, body=""))
        page = ctx.new_page()
        errs: list = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        made.append((ctx, srv, errs))
        page.goto(f"http://127.0.0.1:{srv.server_address[1]}/?t={st.token}",
                  wait_until="load")
        page.evaluate(CAUGHT)
        page.evaluate("window.SemApp.deckLoad&&window.SemApp.deckLoad()")
        page.wait_for_function("typeof window.SemApp.deckChoose==='function'")
        page.evaluate("SemApp.deckChoose('talk')")
        page.wait_for_selector(".annot-layer, .lb-tx")
        page.wait_for_timeout(1200)
        return page

    yield go
    for ctx, srv, errs in made:
        ctx.close()
        srv.shutdown()
        srv.server_close()
        assert errs == [], errs


SLIDES = {"sections": {"A": {"name": "One"}, "B": {"name": "Two"}}, "slides": [
    {"layout": "blank", "sid": "s0", "sec": "A", "annots": [
        {"k": "text", "x": 8, "y": 6, "w": 60, "size": 4, "maths": 1,
         "text": "$$E=mc^2$$", "align": "center", "oid": "e1"},
        {"k": "text", "x": 8, "y": 30, "w": 60, "size": 3, "oid": "e2",
         "text": "Words $x$\n$$a=b$$\nmore", "html":
         '<p>Words $x$</p><p data-lbl="eq:ab">$$a=b$$</p><p>more</p>'},
        {"k": "text", "x": 8, "y": 70, "w": 60, "size": 3,
         "text": r"See \eqref{eq:ab} and \autoref{eq:q}."}]},
    {"layout": "blank", "sid": "s1", "sec": "B", "annots": [
        {"k": "text", "x": 8, "y": 6, "w": 60, "size": 4, "maths": 1,
         "text": r"$$\sum_{i=1}^n x_i$$", "lbl": "eq:q", "oid": "e3"}]}]}

NUMS = ("[...document.querySelectorAll('.annot-layer .an-eqno,"
        ".annot-layer p[data-eqno]')].map(e=>e.getAttribute('data-eqno')"
        "||e.textContent)")
TARGETS = ("SemApp.refTargets().filter(t=>t.kind==='equation')"
           ".map(t=>[t.n,t.names.join()])")


def _pick(pg, i):
    xy = pg.evaluate(
        "(i=>{const r=document.querySelector('.annot-layer .an-item"
        "[data-idx=\"'+i+'\"]').getBoundingClientRect();"
        "return [r.x+r.width/2,r.y+r.height/2]})", i)
    pg.mouse.click(*xy)
    pg.wait_for_timeout(400)


def _tab(pg, t):
    pg.evaluate("t=>document.querySelector('.rbn-tab[data-tab='+t+']')"
                ".click()", t)
    pg.wait_for_timeout(400)


def _menu(pg, words):
    if pg.evaluate("document.getElementById('eq-nums-menu').hidden"):
        pg.click("#eq-nums")
        pg.wait_for_timeout(300)
    pg.evaluate("w=>[...document.querySelectorAll('.eqno-mi')].find("
                "b=>b.querySelector('span').textContent===w).click()", words)
    pg.wait_for_timeout(500)


def test_numbers_are_drawn_and_read_and_the_menu_changes_how(open_file):
    pg = open_file(SLIDES)
    assert pg.evaluate(NUMS) == ["(1)"]          # the labelled paragraph's
    assert pg.evaluate("document.querySelectorAll('.annot-layer .an-tx')[2]"
                       ".textContent") == "See (1) and Equation (2)."
    # the selected equation is numbered, from the row it is edited on
    _pick(pg, 0)
    _tab(pg, "style")
    b = pg.evaluate("(()=>{const b=document.getElementById('fmt-eqnum');"
                    "return [!b.hidden,b.innerText.trim(),!!b.querySelector("
                    "'svg')]})()")
    assert b == [True, "Number equation", True]
    pg.click("#fmt-eqnum")
    pg.wait_for_timeout(500)
    assert pg.evaluate(NUMS) == ["(1)", "(2)"]
    assert pg.evaluate("document.getElementById('fmt-eqnum')"
                       ".getAttribute('aria-pressed')") == "true"
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(500)
    assert pg.evaluate(NUMS) == ["(1)"]
    pg.keyboard.press("Control+y")
    pg.wait_for_timeout(500)
    # References > Captions > Equation numbers
    _tab(pg, "lbrefs")
    _menu(pg, "On the left")
    _menu(pg, "1.1, 1.2, 2.1")
    _menu(pg, "[2.1]")
    pg.keyboard.press("Escape")
    assert pg.evaluate("SemApp.deckPres().eqno") == {
        "s": "l", "by": "sec", "br": "sq"}
    assert pg.evaluate(NUMS) == ["[1.1]", "[1.2]"]
    assert pg.evaluate("document.querySelectorAll('.annot-layer .an-tx')[2]"
                       ".textContent") == "See [1.2] and Equation [2.1]."
    # on the left: before the formula, not after
    left = pg.evaluate("(()=>{const i=document.querySelector('.an-item"
                       "[data-idx=\"0\"]'),n=i.querySelector('.an-eqno')"
                       ".getBoundingClientRect(),r=i.getBoundingClientRect();"
                       "return n.left-r.left<r.width/4})()")
    assert left is True
    assert pg.evaluate("document.querySelector('p[data-eqno]')"
                       ".getAttribute('data-eqs')") == "l"
    for _ in range(3):
        pg.keyboard.press("Control+z")
        pg.wait_for_timeout(400)
    assert pg.evaluate("String(SemApp.deckPres().eqno)") == "undefined"
    assert pg.evaluate(NUMS) == ["(1)", "(2)"]
    # a number is never in the words that are saved
    kept = pg.evaluate("JSON.stringify(SemApp.deckPres().slides)")
    assert "eqno" not in kept and "(1)" not in kept


def test_left_centre_and_right_move_an_equation(open_file):
    """MathJax centres a display formula whatever the box round it says, so
    the three buttons changed the box and nothing that could be seen."""
    pg = open_file(SLIDES)
    pg.add_style_tag(content='mjx-container[jax="CHTML"][display="true"]'
                             '{display:block;text-align:center;margin:1em 0}')
    _pick(pg, 0)
    _tab(pg, "style")
    where = ("(()=>{const i=document.querySelector('.annot-layer .an-item"
             "[data-idx=\"0\"]'),b=i.getBoundingClientRect(),"
             "m=i.querySelector('mjx-math').getBoundingClientRect(),"
             "n=i.querySelector('.an-eqno'),"
             "q=n&&n.getBoundingClientRect();"
             "return {at:(m.left+m.right-b.left-b.right)/b.width,"
             "clear:!q||m.right<=q.left||m.left>=q.right}})()")
    lit = ("['left','center','right'].filter(w=>document.getElementById("
           "'fmt-al-'+w).getAttribute('aria-pressed')==='true').join()")

    def press(side):
        pg.evaluate("w=>document.getElementById('fmt-al-'+w).click()", side)
        pg.wait_for_timeout(300)
        assert pg.evaluate(lit) == side
        got = pg.evaluate(where)
        assert got["clear"], (side, got)
        return got["at"]

    assert pg.evaluate(lit) == "center"
    assert press("left") < -0.5
    assert press("right") > 0.5
    assert abs(press("center")) < 0.1
    # clear of its number, which stands at the right
    pg.click("#fmt-eqnum")
    pg.wait_for_timeout(500)
    assert pg.evaluate(where)["clear"]
    assert press("right") > 0.4
    assert press("left") < -0.5


def test_every_equation_at_once_and_none(open_file):
    pg = open_file(SLIDES)
    _tab(pg, "lbrefs")
    _menu(pg, "Number every equation")
    assert pg.evaluate(TARGETS) == [[1, ""], [2, "eq:ab"], [3, "eq:q"]]
    _menu(pg, "Remove every number")
    assert pg.evaluate(TARGETS) == [[0, ""], [0, ""], [0, ""]]
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(500)
    assert pg.evaluate(TARGETS) == [[1, ""], [2, "eq:ab"], [3, "eq:q"]]


def test_a_duplicate_is_numbered_on_its_own(open_file):
    pg = open_file(SLIDES)
    _pick(pg, 1)
    pg.keyboard.press("Control+d")
    pg.wait_for_timeout(700)
    # its number goes on from the original's, its label stays the original's
    assert pg.evaluate(TARGETS) == [[0, ""], [1, "eq:ab"], [2, ""], [3, "eq:q"]]
    assert 'data-eqn="1"' in pg.evaluate(
        "SemApp.deckPres().slides[0].annots[3].html")
    # a duplicated slide: both its equations, with no label taken
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(400)
    pg.evaluate("document.getElementById('hm-dupslide').click()")
    pg.wait_for_timeout(800)
    assert pg.evaluate(TARGETS) == [[0, ""], [1, "eq:ab"], [0, ""], [2, ""],
                                    [3, "eq:q"]]


def test_the_equation_editor_numbers_and_names(open_file):
    pg = open_file(SLIDES)
    pg.evaluate("SemDeckEquation(0)")
    pg.wait_for_timeout(500)
    assert pg.evaluate("document.querySelector('.eq-lblw').hidden") is True
    pg.evaluate("document.querySelector('.eq-num').click()")
    assert pg.evaluate("document.querySelector('.eq-lblw').hidden") is False
    pg.fill(".eq-lbl", "eq:energy")
    pg.click("#eq-ok")
    pg.wait_for_timeout(600)
    a = pg.evaluate("SemApp.deckPres().slides[0].annots[0]")
    assert a["eqn"] == 1 and a["lbl"] == "eq:energy"
    assert pg.evaluate("SemApp.refSay('\\\\eqref{eq:energy}')") == "(1)"
    # several lines: a number on each, as LaTeX gives one
    pg.evaluate("SemDeckEquation(0)")
    pg.wait_for_timeout(400)
    pg.fill("#eq-src", r"\begin{align}a&=b\\c&=d \nonumber\\e&=f\end{align}")
    pg.evaluate("document.querySelector('.eq-lines').click()")
    pg.click("#eq-ok")
    pg.wait_for_timeout(600)
    a = pg.evaluate("SemApp.deckPres().slides[0].annots[0]")
    assert re.findall(r"\\label\{([^}]*)\}", a["text"]) == ["eq:1", "eq:2"]
    assert "lbl" not in a and "eqn" not in a
    assert [t[0] for t in pg.evaluate(TARGETS)] == [1, 2, 3, 4]


LOG = {"kind": "logbook", "page": "a4p", "slides": [
    {"layout": "blank", "sid": "p1", "annots": [
        {"k": "text", "flow": 1, "x": 10, "y": 8, "w": 80, "h": 84}]}],
    "flow": {"k": "text", "text": "One\n$$E=mc^2$$\nTwo\nwords $$a=b$$ and",
             "html": '<p data-st="h1">One</p><p>$$E=mc^2$$</p>'
             '<p data-st="h1">Two</p><p>words $$a=b$$ and</p>'}}
PARAS = ("[...document.querySelectorAll('.lb-body.lb-live .lb-tx p')]"
         ".map(p=>p.getAttribute('data-eqno')||'')")


def _caret(pg, para, off=1):
    pg.evaluate("""([i,o]) => {const tx=document.querySelector(
      '.lb-body.lb-live .lb-tx');
      if(!tx.isContentEditable&&tx._beginEdit) tx._beginEdit();
      const p=tx.querySelectorAll('p')[i],r=document.createRange();
      r.setStart(p.firstChild,o);r.collapse(true);
      const s=getSelection();s.removeAllRanges();s.addRange(r);tx.focus();}""",
                [para, off])
    pg.wait_for_timeout(300)


def test_a_logbooks_paragraph_and_its_own_undo(open_file):
    pg = open_file(LOG)
    _tab(pg, "lbrefs")
    _caret(pg, 3)
    assert pg.evaluate("document.getElementById('eq-number')"
                       ".getAttribute('aria-pressed')") == "false"
    pg.click("#eq-number")
    pg.wait_for_timeout(700)
    assert pg.evaluate(PARAS) == ["", "", "", "(1)"]
    pg.keyboard.press("Control+z")
    pg.wait_for_timeout(2600)
    assert pg.evaluate(PARAS) == ["", "", "", ""]
    pg.keyboard.press("Control+y")
    pg.wait_for_timeout(2600)
    _menu(pg, "Number every equation")
    assert pg.evaluate(PARAS) == ["", "(1)", "", "(2)"]
    _menu(pg, "1.1, 1.2, 2.1")
    assert pg.evaluate(PARAS) == ["", "(1.1)", "", "(2.1)"]
    pg.keyboard.press("Escape")
    html = pg.evaluate("SemApp.deckPres().flow.html")
    assert html.count('data-eqn="1"') == 2 and "eqno" not in html


def test_a_column_being_typed_in_keeps_its_latex(open_file):
    """a page added under the caret typeset the words being typed, and the
    next commit stored "E=mc2" """
    pg = open_file(LOG)
    _caret(pg, 3, 2)
    for _ in range(75):
        pg.keyboard.press("Enter")
    pg.wait_for_timeout(1500)
    pg.keyboard.type("more")
    pg.wait_for_timeout(1800)
    assert pg.evaluate("SemApp.deckPres().slides.length") > 1
    txt = pg.evaluate("SemApp.deckPres().flow.text")
    assert "$$E=mc^2$$" in txt and "$$a=b$$" in txt
    # and left, the equations are set again
    pg.keyboard.press("Escape")
    pg.evaluate("document.activeElement&&document.activeElement.blur()")
    pg.wait_for_timeout(800)
    assert pg.evaluate("document.querySelectorAll('.lb-body.lb-live .lb-tx "
                       "mjx-container').length") >= 2


def test_the_rows_do_not_fold_at_1300(open_file):
    for deck in (SLIDES, LOG):
        pg = open_file(deck)
        _tab(pg, "lbrefs")
        got = pg.evaluate("""(()=>{const g=[...document.querySelectorAll(
          '.rbn-grp')].filter(x=>x.offsetParent);
          return [g.filter(x=>x.classList.contains('folded')).length,
            Math.max(...g.map(x=>x.getBoundingClientRect().right)),
            new Set(g.map(x=>Math.round(x.getBoundingClientRect().top))).size];
          })()""")
        assert got[0] == 0 and got[1] <= 1300 and got[2] == 1, got


# ------------------------------------------------------------- office maths

#: LaTeX's MathML as MathJax gives it, and what of it the m:oMath must hold
CASES = [
    ("<mfrac><mi>a</mi><mi>b</mi></mfrac>", ["<m:f>", "<m:num>", "<m:den>"]),
    ('<mfrac linethickness="0"><mi>n</mi><mi>k</mi></mfrac>',
     ['<m:type m:val="noBar"/>']),
    ("<msqrt><mi>x</mi></msqrt>", ['<m:degHide m:val="1"/>', "<m:deg/>"]),
    ("<mroot><mi>x</mi><mn>3</mn></mroot>", ["<m:deg><m:r>"]),
    ("<msubsup><mi>x</mi><mi>i</mi><mn>2</mn></msubsup>", ["<m:sSubSup>"]),
    ('<mrow data-mjx-texclass="INNER"><mo data-mjx-texclass="OPEN">[</mo>'
     '<mi>a</mi><mo data-mjx-texclass="CLOSE">]</mo></mrow>',
     ['<m:begChr m:val="["/>', '<m:endChr m:val="]"/>']),
    ('<mrow data-mjx-texclass="INNER"><mo data-mjx-texclass="OPEN">{</mo>'
     '<mi>x</mi><mrow data-mjx-texclass="CLOSE"></mrow><mo>|</mo>'
     '<mrow data-mjx-texclass="OPEN"></mrow><mi>y</mi>'
     '<mo data-mjx-texclass="CLOSE">}</mo></mrow>',
     ['<m:sepChr m:val="|"/>', "</m:e><m:e>"]),
    ('<munderover><mo data-mjx-texclass="OP">&#x2211;</mo><mi>i</mi><mi>n</mi>'
     '</munderover><msub><mi>x</mi><mi>i</mi></msub><mo>+</mo><mi>y</mi>',
     ['<m:chr m:val="∑"/>', '<m:limLoc m:val="undOvr"/>', "<m:t>+y</m:t>"]),
    ('<mover><mi>x</mi><mo stretchy="false">^</mo></mover>', ["<m:acc>"]),
    ('<mover><mrow><mi>a</mi></mrow><mo accent="true">&#x2015;</mo></mover>',
     ['<m:pos m:val="top"/>']),
    ('<msup><mi>sin</mi><mn>2</mn></msup><mo>&#x2061;</mo><mi>x</mi>',
     ["<m:func>", "<m:fName><m:sSup>", '<m:sty m:val="p"/>']),
    ('<munder><mo data-mjx-texclass="OP" movablelimits="true">lim</mo>'
     '<mi>x</mi></munder><mi>f</mi>', ["<m:func>", "<m:limLow>"]),
    ('<mtable displaystyle="true" columnalign="right left"><mtr><mtd><mi>a</mi>'
     '</mtd><mtd><mo>=</mo><mi>b</mi></mtd></mtr><mtr><mtd></mtd><mtd><mo>=</mo>'
     '<mi>c</mi></mtd></mtr></mtable>',
     ["<m:eqArr>", "<m:t>&amp;</m:t>", "<m:t>=b</m:t>"]),
    ('<mtable displaystyle="true" columnalign="right left"><mlabeledtr><mtd>'
     '<mtext>(4)</mtext></mtd><mtd><mi>a</mi></mtd><mtd><mi>b</mi></mtd>'
     '</mlabeledtr></mtable>',
     ['<m:maxDist m:val="1"/>', "<m:t>#</m:t>", "<m:t>(4)</m:t>"]),
    ('<mtable columnspacing="1em"><mtr><mtd><mi>a</mi></mtd><mtd><mi>b</mi>'
     '</mtd></mtr></mtable>', ["<m:m>", '<m:count m:val="2"/>']),
    ('<mi mathvariant="double-struck">R</mi><mi mathvariant="bold">v</mi>',
     ["<m:t>ℝ</m:t>", '<m:sty m:val="b"/>']),
    ('<mstyle mathcolor="#ff0000"><mi>x</mi></mstyle>', ["#FF0000\x02"]),
    ('<menclose notation="updiagonalstrike"><mi>x</mi></menclose>',
     ['<m:strikeBLTR m:val="1"/>', '<m:hideTop m:val="1"/>']),
    ('<mtext>&#xA0;if&#xA0;</mtext>', ['<m:nor/>', ' xml:space="preserve"> if ']),
    ('<msub><mrow></mrow><mn>6</mn></msub><mi>C</mi>', ["<m:sPre>"]),
    ('<mi mathvariant="normal">H</mi><msub><mrow><mpadded width="0"><mphantom>'
     '<mi>A</mi></mphantom></mpadded></mrow><mn>2</mn></msub>',
     ["<m:sSub>", "<m:t>H</m:t>"]),
]


def test_mathml_is_written_as_office_maths(open_file):
    pg = open_file(SLIDES)
    for mml, want in CASES:
        x = pg.evaluate("m=>SemApp.omFrom(m)", f"<math {NS}>{mml}</math>")
        assert x, mml
        for w in want:
            assert w in x, (mml, w, x)
        # every run and every control has the mark its file's look goes in
        assert x.count("<m:ctrlPr>") == x.count("</m:ctrlPr>")
        assert "<m:ctrlPr></m:ctrlPr>" not in x
    assert pg.evaluate("m=>SemApp.omFrom(m)",
                       f"<math {NS}><merror><mtext>no</mtext></merror></math>"
                       ) is None


def _pptx(pg):
    pg.evaluate("document.getElementById('mi-pptx').click()")
    for _ in range(40):
        if pg.evaluate("window.__exp.length"):
            break
        pg.evaluate("(()=>{const b=[...document.querySelectorAll('button')]"
                    ".find(x=>x.offsetParent&&x.innerText.trim()"
                    "==='Export .pptx');if(b) b.click();})()")
        pg.wait_for_timeout(400)
    j = pg.evaluate("window.__exp.pop()")
    return base64.b64decode(j["b64"])


def test_a_pptx_has_the_maths_the_numbers_and_the_pictures(open_file):
    deck = json.loads(json.dumps(SLIDES))
    an = deck["slides"][0]["annots"]
    an[0]["eqn"] = 1
    an.append({"k": "text", "x": 8, "y": 82, "w": 30, "size": 3, "maths": 1,
               "text": r"$$\broken$$", "oid": "e9"})
    pg = open_file(deck)
    data = _pptx(pg)
    z = zipfile.ZipFile(io.BytesIO(data))
    xml = z.read("ppt/slides/slide1.xml").decode("utf-8")
    # the box, the words (an inline one and a display one); what has none is
    # a picture of itself
    assert xml.count("<a14:m ") == 3 and xml.count("<m:oMathPara ") == 2
    assert xml.count("<mc:Fallback><p:pic>") == 2
    assert xml.count("<m:t>(1)</m:t>") == 1 and xml.count("<m:t>(2)</m:t>") == 1
    assert 'descr="\\broken"' in xml
    assert "$" not in re.sub(r"<[^>]+>", "", xml)
    # and back: LaTeX, numbered, the words round it as they were
    pg.evaluate(
        """b64=>{const bin=atob(b64),u=new Uint8Array(bin.length);
        for(let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i);
        SemApp.deckImportPptx(new File([u],'back.pptx'));}""",
        base64.b64encode(data).decode())
    pg.wait_for_function("SemApp.deckPres().name==='back'", timeout=20000)
    pg.wait_for_timeout(1200)
    got = pg.evaluate("SemApp.deckPres().slides[0].annots")
    eq = [a for a in got if a.get("maths")]
    assert eq[0]["text"] == "$$E=mc^{2}$$" and eq[0]["eqn"] == 1
    assert abs(eq[0]["size"] - 4) < 0.15
    words = [a for a in got if "Words" in a.get("text", "")][0]
    assert words["text"] == "Words $x$\n$$a=b$$\nmore"
    assert 'data-eqn="1">$$a=b$$' in words["html"]


def test_a_word_file_has_them_too_and_gives_them_back(open_file):
    deck = json.loads(json.dumps(LOG))
    deck["flow"]["html"] = (
        '<p data-st="h1">One</p><p data-lbl="eq:e">$$E=mc^2$$</p>'
        '<p>see \\eqref{eq:e}</p><p data-eqn="1">words $$a=b$$ and $x$</p>')
    deck["flow"]["text"] = ("One\n$$E=mc^2$$\nsee \\eqref{eq:e}\n"
                            "words $$a=b$$ and $x$")
    pg = open_file(deck)
    pg.evaluate("document.getElementById('mi-docx').click()")
    for _ in range(40):
        if pg.evaluate("window.__exp.length"):
            break
        pg.wait_for_timeout(400)
    data = base64.b64decode(pg.evaluate("window.__exp.pop()")["b64"])
    doc = zipfile.ZipFile(io.BytesIO(data)).read(
        "word/document.xml").decode("utf-8")
    assert doc.count("<m:oMathPara ") == 2 and doc.count("<m:oMath ") == 3
    assert "<m:t>(1)</m:t>" in doc and "<m:t>(2)</m:t>" in doc
    assert '<w:tag w:val="junoview.label eq:e"/>' in doc
    # a display formula among words is on a line of its own
    assert re.search(r"words</w:t></w:r><w:r><w:br/></w:r><m:oMathPara", doc)
    pg.evaluate("""async (b64) => {const bin=atob(b64);const u=new Uint8Array(
      bin.length);for(let i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i);
      SemApp.deckImportDocx(new File([u],'roundtrip.docx'));}""",
                base64.b64encode(data).decode())
    pg.wait_for_function("SemApp.deckPres().name==='roundtrip'", timeout=20000)
    pg.wait_for_timeout(800)
    html = pg.evaluate("SemApp.deckPres().flow.html")
    assert '<p data-lbl="eq:e" data-eqn="1">$$E=mc^{2}$$</p>' in html, html
    assert "see \\eqref{eq:e}" in html
    assert "words<br>$$a=b$$<br>and $x$" in html
