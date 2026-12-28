"""File › LaTeX (.tex) on a logbook: its running text written as an article
LaTeX compiles. What is escaped and what is left as typed are functions
over words, run here; the file itself is made in a real browser
(JUNOVIEW_BROWSER_TESTS=1).
"""

from __future__ import annotations

import base64
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path

import pytest

import test_logbook_word_features_in_a_browser as _word
from helpers_js import js_engine, lift_fn
from junoview import assets
from test_endnotes_and_lists_in_a_browser import SAVED
from test_logbook_word_features_in_a_browser import _new_logbook

# the same site and page as the Word-features suite (its fixtures, by name)
site = _word.site
page = _word.page

browser = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

BS = chr(92)


def _run(expr: str):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    # which dollars are maths is the editor's own rule (15), lifted out of
    # the part that needs a page; the LaTeX part only declares
    maths = assets.load("js/deck/15-annotations.js")
    script = ("\n".join(lift_fn(maths, n) for n in (
                  "texIsh", "texInline", "texEnd", "texFrom", "texFind"))
              + "\n" + assets.load("js/deck/57j6-logbook-latex.js")
              + "\nconsole.log('@'+JSON.stringify(" + expr + "));\n")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:3000]
        line = [ln for ln in r.stdout.splitlines() if ln.startswith("@")][-1]
        return json.loads(line[1:])


def _esc(words: str) -> str:
    return _run("lbTexEsc(" + json.dumps(words) + ")")


def test_words_that_need_their_own_fonts_are_found():
    for words in ("\u6d77\u6c34", "\u3042\u306a\u305f", "\ud574\uc218"):
        assert _run("lbTexCjk(" + json.dumps("Ice " + words) + ")")
    for words in ("Ice caf\u00e9 \u2014 \u201c5\u201d", "\u0394T \u2264 3", ""):
        assert not _run("lbTexCjk(" + json.dumps(words) + ")")


def test_latexs_own_characters_are_escaped_and_money_is_money():
    assert _esc("50% of R&D costs $5 and $10 (see #3) in a_b {x} ~ ^") == (
        "50" + BS + "% of R" + BS + "&D costs " + BS + "$5 and " + BS
        + "$10 (see " + BS + "#3) in a" + BS + "_b " + BS + "{x" + BS + "} "
        + BS + "textasciitilde{} " + BS + "textasciicircum{}")
    assert _esc("A path C:" + BS + "temp and a dollar " + BS + "$5.") == (
        "A path C:" + BS + "textbackslash{}temp and a dollar " + BS + "$5.")
    # a no-break space is LaTeX's tie
    assert _esc("Fig." + chr(160) + "3") == "Fig.~3"


def test_maths_references_and_citations_are_latex_already():
    maths = ("Maths $x_1^2$ and $$E=mc^2$$ stay, and " + BS + "(a_b" + BS
             + ") too.")
    assert _esc(maths) == maths
    assert _esc("As shown [@smith2020; @jones_19] and [@lee2021, p. 3] in "
                + BS + "ref{fig:ice_1} and~" + BS + "autoref{sec:m}.") == (
        "As shown " + BS + "cite{smith2020,jones_19} and " + BS
        + "cite[p. 3]{lee2021} in " + BS + "ref{fig:ice_1} and~" + BS
        + "autoref{sec:m}.")
    assert _esc("Cited " + BS + "citep{a_b} here.") \
        == "Cited " + BS + "citep{a_b} here."


def test_a_formula_on_a_line_of_its_own_and_a_web_address():
    got = _run("[lbTexDisplay('$$E=mc^2$$'),lbTexDisplay('See $$x$$ here'),"
               "lbTexDisplay(" + json.dumps(
                   "$$" + BS + "begin{align}a&=b" + BS + "end{align}$$")
               + "),lbTexUrl('https://a.b/c?x=1&y=2#top%20')]")
    assert got[0] == ["E=mc^2", ""]
    assert got[1] is None
    assert got[2] == [BS + "begin{align}a&=b" + BS + "end{align}", "align"]
    assert got[3] == ("https://a.b/c?x=1" + BS + "&y=2" + BS + "#top" + BS
                      + "%20")


def test_a_greek_letter_or_a_sign_typed_as_itself_is_given_to_latex_as_maths():
    """pdfLaTeX has no glyph among words for a letter or sign typed as
    itself: the file would not compile."""
    words = (chr(945) + " = 5 " + chr(177) + " 2 " + chr(176) + "C, "
             + chr(916) + "T " + chr(8804) + " 3 " + chr(181) + "m, and "
             + chr(233) + chr(8211) + chr(8220) + "so" + chr(8221))
    assert _esc(words) == (
        "$" + BS + "alpha$ = 5 $" + BS + "pm$ 2 " + BS + "textdegree{}C, $"
        + BS + "Delta$T $" + BS + "leq$ 3 " + BS + "textmu{}m, and "
        # an accented letter, a dash and curly quotes are LaTeX's already
        + chr(233) + chr(8211) + chr(8220) + "so" + chr(8221))


def test_ticks_arrows_and_powers_typed_as_themselves_compile():
    got = _esc(chr(0x2611) + " a " + chr(0x2191) + " b " + chr(0x222B)
               + " 10" + chr(0x207B) + chr(0xB3))
    # (a raised three is in the font already)
    assert all(ord(c) < 128 or ord(c) == 0xB3 for c in got), got
    for name in ("uparrow", "int"):
        assert BS + name in got, got


def test_the_part_and_its_door():
    assert "57j6-logbook-latex" in assets.DECK_PARTS
    assert 'id="mi-tex" data-kinds="logbook"' in assets.load("html/deck.html")
    assert "menuAction('#mi-tex',function(){lbTexExport();});" in assets.load(
        "js/deck/55-sections-and-strip.js")


WANT = """% The sources: References > Export .bib in Junoview, saved beside \
this file as references.bib.
BSdocumentclass{article}
BSusepackage[T1]{fontenc}
BSusepackage{amsmath}
BSusepackage{booktabs}
BSusepackage{hyperref}
BSsetcounter{secnumdepth}{0}

BStitle{Warm seasBSBS[0.4em]BSlarge A logbook}
BSauthor{}
BSdate{}

BSbegin{document}
BSmaketitle

BSsection{Methods}

We sampled 42 ships, 50BS% of them BStextbf{twice} BScite{smith2020}, at \
$x_1^2$ BSemph{knots}.BSfootnote{Counted by hand BS& eye.}

BSbegin{itemize}
  BSitem first point
  BSitem second point
BSend{itemize}

BSbegin{enumerate}
  BSitem step one
BSend{enumerate}

BSbegin{quote}
A quoted line.
BSend{quote}

BS[
E=mc^2
BS]

BSbegin{center}
BSbegin{tabular}{ll}
BStoprule
Ship & Tons BSBS
BSmidrule
Anna & 12 BSBS
BSbottomrule
BSend{tabular}
BSend{center}

BSbibliographystyle{plain}
BSbibliography{references}

BSend{document}
""".replace("BS", BS)


def _end_of_text(pg):
    pg.evaluate("""() => {const tx=document.querySelector(
      '.lb-body.lb-live .lb-tx');const ps=tx.querySelectorAll(':scope > p');
      const r=document.createRange();r.selectNodeContents(ps[ps.length-1]);
      r.collapse(false);if(!tx.isContentEditable&&tx._beginEdit) tx._beginEdit();
      const s=getSelection();s.removeAllRanges();s.addRange(r);tx.focus();}""")
    time.sleep(0.3)


@browser
def test_a_logbook_is_written_as_an_article(page):
    pg, _ctx, errors = page
    _new_logbook(pg)

    def style(st):
        pg.evaluate("(st) => document.querySelector("
                    "'.lb-st[data-st=\"'+st+'\"]').click()", st)
        pg.keyboard.press("End")

    pg.keyboard.type("Warm seas", delay=0)
    style("title")
    pg.keyboard.press("Enter")
    pg.keyboard.type("A logbook", delay=0)
    style("subtitle")
    pg.keyboard.press("Enter")
    pg.keyboard.type("Methods", delay=0)
    style("h1")
    pg.keyboard.press("Enter")
    pg.keyboard.type("We sampled 42 ships, 50% of them ", delay=0)
    pg.keyboard.press("Control+b")
    pg.keyboard.type("twice", delay=0)
    pg.keyboard.press("Control+b")
    pg.keyboard.type(" [@smith2020], at $x_1^2$ ", delay=0)
    pg.keyboard.press("Control+i")
    pg.keyboard.type("knots", delay=0)
    pg.keyboard.press("Control+i")
    pg.keyboard.type(".", delay=0)
    pg.evaluate("document.getElementById('lb-fn').click()")
    time.sleep(0.8)
    pg.keyboard.type("Counted by hand & eye.", delay=0)
    pg.keyboard.press("Escape")
    time.sleep(0.5)
    _end_of_text(pg)
    pg.keyboard.press("Enter")
    pg.keyboard.type("- first point", delay=0)
    pg.keyboard.press("Enter")
    pg.keyboard.type("second point", delay=0)
    pg.keyboard.press("Enter")
    pg.keyboard.press("Enter")
    pg.keyboard.type("1. step one", delay=0)
    pg.keyboard.press("Enter")
    pg.keyboard.press("Enter")
    pg.keyboard.type("A quoted line.", delay=0)
    style("quote")
    pg.keyboard.press("Enter")
    style("")       # Normal
    pg.keyboard.type("$$E=mc^2$$", delay=0)
    time.sleep(0.6)
    pg.keyboard.press("Enter")
    pg.evaluate("document.getElementById('lb-tbl').click()")
    time.sleep(0.5)
    pg.evaluate("document.querySelectorAll('.lb-tblg-c')[11].click()")
    time.sleep(0.8)
    for cell in ("Ship", "Tons", "Anna"):
        pg.keyboard.type(cell, delay=0)
        pg.keyboard.press("Tab")
    pg.keyboard.type("12", delay=0)
    time.sleep(1.0)
    pg.evaluate(SAVED)
    pg.evaluate("document.getElementById('mi-tex').click()")
    pg.wait_for_function("!!window.__saved", timeout=20000)
    saved = pg.evaluate("window.__saved")
    assert saved["name"].endswith(".tex")
    tex = base64.b64decode(saved["b64"]).decode("utf-8")
    assert tex == WANT, tex
    said = pg.evaluate("document.getElementById('deck-toast').textContent")
    assert said == ("Saved the .tex file. For the sources, use References "
                    "› Export .bib and call the file references.bib")
    assert not errors, errors


OPEN, SHUT = "{" * 2, "}" * 2
RICH = "".join([
    '<p data-st="title">Warm seas &amp; cold facts</p>',
    '<p data-st="toch">Contents</p>',
    '<p data-st="toc1">Methods 1</p>',
    '<p data-st="h1" data-lbl="sec:methods">Methods</p>',
    '<p>See ' + BS + 'autoref{sec:results} and Eq.~' + BS + 'eqref{eq:e}. We '
    'had ' + OPEN + 'n_ships' + SHUT + ' ships, <s>old</s> new, '
    '<a href="https://example.org/a_b?x=1&amp;y=2">a link</a> and '
    'H<sub>2</sub>O.</p>',
    '<p data-list="bullet">Top</p>',
    '<p data-list="bullet" data-lvl="1">Nested</p>',
    '<p data-list="bullet">Top again</p>',
    '<p data-lbl="eq:e" data-eqn="1">$$E=mc^2$$</p>',
    '<p>$$' + BS + 'begin{align}a&amp;=b' + BS + 'end{align}$$</p>',
    '<p data-st="pre">print(i % 2, "{}")</p>',
    '<p data-st="h2" data-lbl="sec:results">Results</p>',
    '<p>Cited [@smith2020; @lee_21] and ' + BS + 'citet{jones19}.</p>',
    '<p data-st="bibh">References</p>',
    '<p data-st="bib">[1] Smith. 2020.</p>',
])

RICH_BODY = """BSmaketitle

BStableofcontents

BSsection{Methods}BSlabel{sec:methods}

See BSautoref{sec:results} and Eq.~BSeqref{eq:e}. We had 42 BS& more ships, \
BSsout{old} new, BShref{https://example.org/a_b?x=1BS&y=2}{a link} and \
HBStextsubscript{2}O.

BSbegin{itemize}
  BSitem Top
  BSbegin{itemize}
    BSitem Nested
  BSend{itemize}
  BSitem Top again
BSend{itemize}

BSbegin{equation}BSlabel{eq:e}
E=mc^2
BSend{equation}

BSbegin{align}a&=bBSend{align}

BSbegin{verbatim}
print(i % 2, "{}")
BSend{verbatim}

BSsubsection{Results}BSlabel{sec:results}

Cited BScite{smith2020,lee_21} and BScitet{jones19}.

BSbibliographystyle{plainnat}
BSbibliography{references}

BSend{document}
""".replace("BS", BS)


@browser
def test_labels_environments_and_natbib_are_written_as_latex_has_them(page):
    pg, _ctx, errors = page
    _new_logbook(pg)
    pg.keyboard.type("x", delay=0)
    time.sleep(0.5)
    # the words put straight into the file, with the column left first
    pg.evaluate("document.activeElement&&document.activeElement.blur()")
    time.sleep(0.6)
    pg.evaluate("""(h) => {const p=SemApp.deckPres();
      p.vals=[{n:'n_ships',v:'42 & more'}];
      const d=document.createElement('div');d.innerHTML=h;
      p.flow.html=h;
      p.flow.text=[...d.children].map(e=>e.textContent)
        .join(String.fromCharCode(10));}""", RICH)
    pg.evaluate(SAVED)
    pg.evaluate("document.getElementById('mi-tex').click()")
    pg.wait_for_function("!!window.__saved", timeout=20000)
    tex = base64.b64decode(pg.evaluate("window.__saved.b64")).decode("utf-8")
    head, body = tex.split(BS + "begin{document}\n")
    assert body == RICH_BODY, body
    # what the words need, and no more; headings unnumbered as here
    assert [ln for ln in head.split("\n") if ln.startswith(BS + "use")] == [
        BS + "usepackage[T1]{fontenc}", BS + "usepackage{amsmath}",
        BS + "usepackage[normalem]{ulem}", BS + "usepackage{natbib}",
        BS + "usepackage{hyperref}"]
    assert BS + "setcounter{secnumdepth}{0}" in head
    assert BS + "title{Warm seas " + BS + "& cold facts}" in head
    assert not errors, errors
