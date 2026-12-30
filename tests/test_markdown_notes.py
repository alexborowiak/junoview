"""Prose cells: how markdown is rendered, how untrusted HTML inside it is
sanitized, and how new notes are written back into the notebook. Bullets,
bold and math survive rendering; note chrome stays minimal (no badge, no
"Note" row when untitled, real tables); an inline <h1> opens a section while
the remainder stays an allowlist-sanitized note with a raw-HTML toggle. The
sanitizer test pins every bypass the adversarial review found. The
write-back half covers the per-card pencil UI and the rule for where an
inserted markdown cell lands relative to the card's own cells.
"""

from __future__ import annotations

import re

from helpers import _note_notebook
from junoview.notebook import parse_notebook
from junoview.render.markdown import md_to_html
from junoview.render.sanitize import _sanitize_html
from junoview.server.notebook_edit import insert_note_cell


def test_inline_html_heading_opens_section_and_rest_stays_a_note(doc, out):
    """An <h1> inside a markdown cell still opens a level-1 section.

    The rest of the cell is still a note, allowlist-sanitized, with a
    toggle; inline styles on safe tags survive. The rendered note must not
    contain a live script tag: the escaped source lives separately in the
    note-src <pre>.
    """
    assert any(s.title == "Universal" for s in doc.sections)
    assert any(s.title == "Universal" and s.level == 1 for s in doc.sections)
    assert '<div style="color:cyan">styled block</div>' in out
    assert "<p>plain paragraph</p>" in out
    assert 'class="note-src code"' in out and "htmltoggle" in out
    assert "Show raw HTML" in out


def test_sanitize_html_closes_every_known_bypass():
    """Allowlist reconstruction: only safe tags/attrs come back out, and
    every bypass the adversarial review found must stay closed.
    """
    assert _sanitize_html('<img src=x onerror=alert(1)>') \
        == '<img src="x"/>'
    # every bypass the adversarial review found must be closed:
    assert "script" not in _sanitize_html(     # split-tag reassembly
        '<scr<embed>ipt>alert(1)</scr<embed>ipt>').lower()
    assert _sanitize_html(                      # unquoted js URL
        '<a href=javascript:alert(1)>x</a>') == '<a>x</a>'
    assert _sanitize_html(                      # newline-split scheme
        "<a href='javas\ncript:alert(1)'>x</a>") == '<a>x</a>'
    assert "formaction" not in _sanitize_html(  # non-href URL sink
        '<button formaction="javascript:alert(1)">go</button>')
    assert "srcdoc" not in _sanitize_html(      # iframe + srcdoc
        '<iframe srcdoc="&lt;script&gt;x&lt;/script&gt;"></iframe>')
    assert _sanitize_html('<a href="/rel/ok">y</a>') \
        == '<a href="/rel/ok">y</a>'           # safe URLs kept


def test_markdown_notes_keep_lists_bold_and_math(out):
    """Markdown notes: bullets + bold survive, math left for MathJax."""
    assert "<li>point one</li>" in out and "<strong>two</strong>" in out
    # a raw-HTML lead (<b>Title</b>) does not swallow the "- " bullets under
    # it: the list still renders as a real list
    _mdh = md_to_html("<b>Signal-to-noise</b>\n- Signal is S\n- Noise is N")
    assert "<b>Signal-to-noise</b>" in _mdh
    assert _mdh.count("<li>") == 2 and "<ul>" in _mdh
    assert "- Signal" not in _mdh
    assert "\\bar{z}$" in out  # ' is escaped to &#x27;; DOM text is intact


def test_code_is_what_was_typed():
    """The link and emphasis rules must not run over the <code> the code rule
    has written, so `**bold**` stays literal and a link in backticks is not
    clickable."""
    assert md_to_html("`**bold**` and `*em*`") \
        == "<p><code>**bold**</code> and <code>*em*</code></p>"
    assert md_to_html("`[link](https://example.com)`") \
        == "<p><code>[link](https://example.com)</code></p>"
    assert md_to_html("`![alt](a.png)`") \
        == "<p><code>![alt](a.png)</code></p>"
    # two of them are not the ends of one emphasis
    assert md_to_html("`a*` and `*b`") \
        == "<p><code>a*</code> and <code>*b</code></p>"
    # in a list and a table too
    assert md_to_html("- `**x**`") == "<ul><li><code>**x**</code></li></ul>"
    assert "<td><code>*x*</code></td>" \
        in md_to_html("| a |\n|---|\n| `*x*` |")


def test_markup_goes_round_code_as_before():
    assert md_to_html("**see `x*y` here**") \
        == "<p><strong>see <code>x*y</code> here</strong></p>"
    assert md_to_html("[`f`](#a) `b` 1 `c`") \
        == ('<p><a href="#a"><code>f</code></a> <code>b</code> 1 '
            "<code>c</code></p>")
    # a NUL in the text cannot name one of the pieces set aside
    assert md_to_html("\x000\x00 `x`") \
        == "<p>\ufffd0\ufffd <code>x</code></p>"


def test_an_address_is_never_emphasised():
    """The same fault: two * in an address put an <em> inside the href
    (or the src), and the link went nowhere."""
    assert md_to_html("[a](https://e.com/x*y*z) *em*") \
        == ('<p><a href="https://e.com/x*y*z">a</a> <em>em</em></p>')
    assert md_to_html("![p *q*](i*j*k.png)") \
        == '<p><img src="i*j*k.png" alt="p *q*" loading="lazy"></p>'
    # words in a link are still words
    assert md_to_html("[a **b**](#c)") \
        == '<p><a href="#c">a <strong>b</strong></a></p>'
    # an alt is plain words, and code in an address makes it no address
    assert 'alt="c"' in md_to_html("![`c`](p.png)")
    assert "<a " not in md_to_html("[x](a/`b`)")


def test_emphasis_stays_out_of_maths():
    """And again: an <em> between two $ is an equation MathJax does not
    find. Prices are not maths."""
    for maths in ("$a * b * c$", "$$a*b*c$$", "\\(a*b*c\\)",
                  "\\[a*b*c\\]", "\\begin{align*}x*y\\end{align*}"):
        assert md_to_html(maths + " *em*") \
            == f"<p>{maths} <em>em</em></p>"
    assert md_to_html("$x^*$ and $y^*$ are **both**") \
        == "<p>$x^*$ and $y^*$ are <strong>both</strong></p>"
    assert md_to_html("$5 and *up* to $10") \
        == "<p>$5 and <em>up</em> to $10</p>"
    assert md_to_html("\\$5 *now* and \\$6") \
        == "<p>\\$5 <em>now</em> and \\$6</p>"


def test_markdown_notes_keep_minimal_chrome(out):
    """Markdown notes have minimal chrome: no badge, untitled notes drop the
    "Note" row, a note titled by its section's heading drops the title, the
    raw-HTML toggle floats minimal, and note tables render as tables."""
    assert "note-untitled" in out
    assert 'content:"markdown"' not in out
    assert ".content>.section>.card.note-dup:not(.collapsed)>.cardhead>" \
        ".cardtitle{\n  display:none;}" in out
    # a folded note is its title, so it keeps it; and a card cloned out of
    # the document (a slide, the tree) is under no heading
    assert re.search(r'<article class="card k-note[^"]* note-dup"', out)
    assert ".note table,.rawmd table{border-collapse:collapse" in out
    assert ".htmltoggle{position:absolute" in out
    assert '.card[data-note="1"] .badge{display:none;}' in out


def test_add_note_ui_is_rendered(out):
    """The UI: pencil per card (app mode only), editor dialog, git box."""
    assert 'id="note-dlg"' in out and 'id="doc-toast"' in out
    assert "function wireAddNote" in out and "'/api/addnote'" in out
    assert "'/api/gitstate'" in out and "card-addnote" in out


def test_insert_note_cell_lands_after_the_cards_cells():
    """A markdown cell lands right after the card's cells.

    Grouped code cards use their last member cell; a note card maps back
    through its ``cell:<id>`` anchor; unknown/empty anchors append.
    """
    _r, _i, _cid = insert_note_cell(
        _note_notebook(), "figx", "a **note**")
    assert _i == 3 and _r["cells"][3]["cell_type"] == "markdown" \
        and _r["cells"][3]["source"] == "a **note**" \
        and _r["cells"][3]["id"] == _cid
    _r2, _i2, _ = insert_note_cell(
        _note_notebook(), "load", "mid note")
    assert _i2 == 2 and _r2["cells"][2]["source"] == "mid note"
    _r3, _i3, _ = insert_note_cell(
        _note_notebook(), "cell:m0", "x")
    assert _i3 == 1
    _r4, _i4, _ = insert_note_cell(_note_notebook(), "", "x")
    assert _i4 == 3
    _r5, _i5, _ = insert_note_cell(_note_notebook(), "nope", "x")
    assert _i5 == 3
    # cells without ids (older notebooks): found by its place
    nb = {"nbformat": 4, "nbformat_minor": 4, "metadata": {}, "cells": [
        {"cell_type": "markdown", "metadata": {}, "source": f"note {n}"}
        for n in range(3)]}
    first = next(i for s in parse_notebook(nb).sections for i in s.items)
    _r6, _i6, _ = insert_note_cell(
        nb, first.anchor or first.item_id, "x")
    assert _i6 == 1


def test_a_note_has_an_id_where_the_format_has_them():
    """Cells have ids from format 4.5 on. In an older notebook (Colab and
    VS Code write those) one with an id is not valid, and Jupyter says so
    each time it is opened."""
    for minor, has in ((0, False), (2, False), (4, False), (5, True)):
        nb = {"nbformat": 4, "nbformat_minor": minor, "metadata": {},
              "cells": []}
        nb, _, cid = insert_note_cell(nb, "", "x")
        assert nb["cells"] == [{"cell_type": "markdown",
                                **({"id": cid} if has else {}),
                                "metadata": {}, "source": "x"}]
        assert bool(cid) == has


def test_a_note_goes_among_an_old_notebooks_own_cells():
    """Format 3 keeps its cells in worksheets. With a list of its own the
    note would be all that is read of the notebook from then on."""
    def sheet(*names):
        return {"metadata": {}, "cells": [
            {"cell_type": "code", "language": "python", "metadata": {},
             "input": f"{n} = 1", "outputs": []} for n in names]}

    def names(nb):
        return [i.caption or i.steps[0].code
                for s in parse_notebook(nb).sections for i in s.items]

    for after, where, at in (("", (2, 2), 3), ("cell:p0", (3, 1), 1),
                             ("cell:p1", (3, 1), 2), ("cell:p2", (2, 2), 3)):
        nb = {"nbformat": 3, "nbformat_minor": 0, "metadata": {},
              "worksheets": [sheet("a", "b"), sheet("c")]}
        nb, idx, cid = insert_note_cell(nb, after, "words")
        assert "cells" not in nb and cid == "" and idx == at
        assert tuple(len(w["cells"]) for w in nb["worksheets"]) == where
        want = ["a = 1", "b = 1", "c = 1"]
        want.insert(at, "words")
        assert names(nb) == want
    # one with no sheet in it gets one
    nb, _, _ = insert_note_cell({"nbformat": 3, "worksheets": []}, "", "x")
    assert "cells" not in nb and names(nb) == ["x"]


def test_notes_are_a_deliberately_small_markdown(out):
    """There is no build step or bundler, so a markdown library would be the
    first vendored dependency in the frontend, carried on every page for the
    notes pane. Speaker notes need only a short list of features, so a small
    renderer is enough.
    """
    assert "function notesHtml(txt){" in out
    assert "function mdInline(t){" in out
    # emphasis, code, headings, both lists, a quote and a rule
    assert "'<b>$1</b>'" in out and "'<i>$1</i>'" in out
    assert "stash('<code>'+c+'</code>')" in out
    assert "out.push('<ul>');list='ul';" in out
    assert "out.push('<ol>');list='ol';" in out
    assert "out.push('<blockquote>'+mdInline(m[1])+'</blockquote>')" in out


def test_a_note_is_escaped_before_it_is_marked_up(out):
    """Every character goes through esc() before a single tag is added,
    so a note containing <script> is text and never markup. It is the
    same rule render/sanitize.py enforces on the Python side, applied at
    the one place the frontend builds HTML from something a person
    typed -- and it matters because a deck file arrives from other
    people.

    Because esc() runs first, the blockquote rule has to match &gt;
    rather than >, which is the tell that the order is real.
    """
    assert "var lines=esc(src).split('\\n')" in out
    assert "/^\\s*&gt;\\s?(.*)$/" in out
    # the inline pass stashes finished markup behind a sentinel, so a
    # later rule can never reach inside what an earlier one produced
    assert "function stash(html){" in out
    assert "'\\u0000'+(keep.length-1)+'\\u0000'" in out


def _notes(*texts: str) -> list[str]:
    """notesHtml over each text, as the page runs it."""
    import json
    import subprocess
    import tempfile
    from pathlib import Path

    import pytest

    from helpers_js import js_engine, lift_fn
    from junoview import assets

    eng = js_engine()
    if eng is None:
        pytest.skip("no JavaScript engine")
    src = assets.deck_js()
    url = re.search(r"^  var MD_URL=.*$", src, re.M)
    assert url
    code = r"""
function figSubst(t){return t;}
function esc(t){return String(t).replace(/&/g,'&amp;').replace(/</g,'&lt;')
  .replace(/>/g,'&gt;');}
function cbLangId(v){v=String(v).trim().toLowerCase();
  return ['python','r','c++','plain text'].indexOf(v)<0?'':v;}
function cbFenceHtml(raw,lang){
  return cbLangId(lang)?'<pre '+cbLangId(lang)+'>'+raw+'</pre>':'';}
""" + url.group(0) + "\n" + "\n".join(
        lift_fn(src, f) for f in ("texIsh", "texInline", "texEnd",
                                  "texFrom", "texFind", "cbUnesc", "mdHref",
                                  "mdInline", "notesHtml", "mdFenced"))
    code += ("\nconsole.log(JSON.stringify(" + json.dumps(texts)
             + ".map(function(t){return t.charAt(0)==='\\u0001'"
             "?mdFenced('py',t.slice(1)):notesHtml(t);})));")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(code, encoding="utf-8")
        r = subprocess.run(eng[0] + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=eng[1], timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_the_words_of_a_link_in_a_note_are_read():
    """A link's text is read as markdown: code in it stays code and **bold**
    is bold."""
    to = '<a href="#3" class="jvn-goto" data-slide="3">'
    assert _notes("[`f(x)`](#3)", "[a **b** *c*](#3) **d**", "**see [a](#3)**",
                  "[`x`](javascript:1) ok", "[a `*b*` $c*d*e$](#3)") == [
        f"<p>{to}<code>f(x)</code></a></p>",
        f"<p>{to}a <b>b</b> <i>c</i></a> <b>d</b></p>",
        f"<p><b>see {to}a</a></b></p>",
        "<p><code>x</code> ok</p>",
        f"<p>{to}a <code>*b*</code> $c*d*e$</a></p>"]
    # an address in a link's words is words, and in an address a * is one
    web = ' target="_blank" rel="noopener noreferrer">'
    assert _notes("[at https://a.com/x*y*z](#3)", "https://a.com/x*y*z *em*",
                  "[a](https://a.com/$x$) `c`", "https://a.com`c`") == [
        f"<p>{to}at https://a.com/x*y*z</a></p>",
        f'<p><a href="https://a.com/x*y*z"{web}https://a.com/x*y*z</a> '
        "<i>em</i></p>",
        f'<p><a href="https://a.com/$x$"{web}a</a> <code>c</code></p>',
        f'<p><a href="https://a.com"{web}https://a.com</a><code>c</code></p>']


def test_emphasis_stays_out_of_maths_in_a_note():
    """As test_emphasis_stays_out_of_maths, in the page."""
    maths = ["$a * b * c$", "$$a*b*c$$", "\\(a*b*c\\)", "\\[a*b*c\\]",
             "\\begin{align*}x*y\\end{align*}", "$f[n](t)$", "$x^*$"]
    assert _notes(*[m + " *em*" for m in maths]) == [
        f"<p>{m} <i>em</i></p>" for m in maths]
    assert _notes("$x^*$ and $y^*$ are **both**", "$5 and *up* to $10",
                  "\\$5 *now* and \\$6", "$$ *a* $", "\\$x*y*z$",
                  "`$a` *b* `c$`") == [
        "<p>$x^*$ and $y^*$ are <b>both</b></p>",
        "<p>$5 and <i>up</i> to $10</p>",
        "<p>\\$5 <i>now</i> and \\$6</p>", "<p>$$ <i>a</i> $</p>",
        "<p>\\$x<i>y</i>z$</p>",
        "<p><code>$a</code> <i>b</i> <code>c$</code></p>"]


def test_a_fence_in_a_note_is_closed_by_a_fence_line():
    """Only a fence line closes a fence: a line of code that starts with
    three backticks, or three backticks inside a four-backtick fence, does not
    end the block."""
    assert _notes("```\na\n``` not a close\nb\n```\nc") == [
        "<pre><code>a\n``` not a close\nb</code></pre><p>c</p>"]
    assert _notes("````\n```\na\n```\n````\nb") == [
        "<pre><code>```\na\n```</code></pre><p>b</p>"]
    # a longer run closes, and so does the end; one line is no fence
    assert _notes("```\na\n`````\nb", "```\na", "```x``` *b*", "``a`b``") == [
        "<pre><code>a</code></pre><p>b</p>", "<pre><code>a</code></pre>",
        "<p><code>x</code> <i>b</i></p>", "<p><code>a`b</code></p>"]
    # the language is the first word, or the whole when that is one
    assert _notes(*["```" + i + "\nx\n```" for i in (
        "python", "{python}", 'python title="a"', "{r, echo=F}", "c++",
        "plain text", ".python", "nothing known", "")]) == [
        f"<pre {g}>x</pre>" for g in (
            "python", "python", "python", "r", "c++", "plain text",
            "python")] + ["<pre><code>x</code></pre>"] * 2
    # and the review's own fences hold code with fences in it
    assert _notes("\x01a\n```\nb\n````x\n```", "\x01a `b`\n") == [
        "`````py\na\n```\nb\n````x\n```\n`````", "```py\na `b`\n```"]


def test_links_are_whitelisted_by_scheme(out):
    """[text](url) accepts http, https, mailto and a bare #N and nothing
    else. Anything else renders as its own label, so a javascript: URL
    in someone else's deck is words on your screen rather than a handler
    on your click.

    Verified in a browser: a note carrying [click me](javascript:...),
    a <script> tag and an <img onerror=...> produced no link, no script
    element and no image -- all three came out as text.
    """
    assert "var MD_URL=/^(?:https?:\\/\\/|mailto:)[^\\s<>\"']+$/i;" in out
    assert "function mdHref(u){" in out
    assert "if(/^#\\d+$/.test(u)) return u;" in out
    assert "return MD_URL.test(u)?u:'';" in out
    # not a scheme we allow -> the label, with no anchor around it
    assert "          put=!h?stash(lab):h.charAt(0)==='#'" in out
    assert "rel=\"noopener noreferrer\"" in out


def test_a_reference_reuses_what_the_deck_already_knows(out):
    """{fig:id} is the deck's figure-numbering syntax, so a note citing a
    figure stays right when figures are renumbered. [the method](#7) jumps to
    slide 7, live in the presenter view, using the existing `goto`
    command."""
    assert "var src=figSubst(" in out
    assert "class=\"jvn-goto\" data-slide=" in out
    # by the number on the thumbnail
    assert "      var at=slideAtNumber(+a.dataset.slide);" in out


def test_the_presenter_view_reads_the_notes_as_markdown(out):
    """The presenter view had them as textContent in a pre-wrap box.
    Same notesHtml as the editor previews, so the two cannot disagree
    about what a note says.
    """
    assert "      nt.innerHTML=(sl.notes||'').trim()\n" in out
    assert "?notesHtml(sl.notes)" in out
    assert "'.jvp-notes ul,.jvp-notes ol{" in out


def test_there_is_room_to_write_a_note_in(out):
    """The notes editor is a roomy overlay, like the spotlight, presenter view
    and overview map, rather than a column beside the stage.

    The slide sits beside the text because a note is about that slide, and
    the preview is live beside the source rather than behind a toggle.

    It writes to the same sl.notes on the same input event as the pane, so
    there is one field and nothing to reconcile.
    """
    assert "function openNotesEditor(i){" in out
    assert "ov.className='deck-notesed'" in out
    # `true`: your own editor is a private render, so an "only me" item is
    # visible while you write the note about it
    assert "var node=buildSlideNode(notesEdIdx,true);" in out
    assert "if(ta.value.trim()) sl.notes=ta.value; else delete sl.notes;" \
        in out
    # Esc closes it, on the capture phase, like the overview map
    assert "document.addEventListener('keydown',notesEdKey,true);" in out
    assert 'id="np-big"' in out
