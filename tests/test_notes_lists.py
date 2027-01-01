"""A list of notes that keeps itself up to date.

In a note opened as a page, Insert > Notes list (and /list at the start of a
line) puts a block that lists the notes matching what it is set to: a type, a
label or tag, a property's value, a day range, words; sorted by a chosen
property; shown as a list, cards or a table with chosen columns. It is
redrawn as notes change, opens a note on a press, and Paste in / Link in
carry it as its list at that moment.

A list is kept as a line of the note's text, <a data-nq="QUERY">Notes
list</a>, its query the fields of a web address, checked as it is read. The
pure pieces (the query read and written, the notes picked and sorted) run
under the JS engine; the wiring is pinned as text;
tests/test_notes_lists_in_a_browser.py exercises it in a browser.
"""

from __future__ import annotations

import json

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets

needs_js = pytest.mark.skipif(js_engine() is None, reason="no JS engine")

PURE = ("jnIdOk", "jnLabelOf", "jnNqParse", "jnNqStr", "jnNqStrRaw", "jnNqDay",
        "jnNqProp", "jnNqPick", "jnLive", "jnMatch", "jnWords", "jnName",
        "jnPad", "jnDueStr", "jnNqRewrite", "nameCmp")


def _run(body: str):
    from test_collections import _node
    js = assets.deck_js()
    src = ("var JN_NQ_KEYS=['t','l','p','v','x','d1','d2','q','s','r','w','b',"
           "'c','pg'];\n")
    src += "\n".join(lift_fn(js, f) for f in PURE)
    return _node("function jnPropSay(p,v){return v==null?'':String(v);}\n"
                 + src + "\n" + body)


@needs_js
def test_a_query_is_read_and_written_checked():
    qs = ["t=book&l=Paper&p=year&v=%3E1960&d1=2026-11-01&d2=2026-11-30"
          "&q=sea%20ice&s=year&r=1&w=table&c=author.year&pg=all",
          # unknown fields, bad values and a second of a field go
          "t=bad%20id&x=1&s=nope&w=grid&d1=2026-1-1&r=2&c=a.b%20c&t=idea",
          "", "q=++spaced+++words++&s=title"]
    out = _run("console.log(JSON.stringify(" + json.dumps(qs)
               + ".map(function(s){return [jnNqParse(s),jnNqStr(jnNqParse(s))];})));")
    assert out[0][0] == {"t": "book", "l": "Paper", "p": "year", "v": ">1960",
                         "d1": "2026-11-01", "d2": "2026-11-30",
                         "q": "sea ice", "s": "year", "r": 1, "w": "table",
                         "c": ["author", "year"], "pg": "all"}
    assert out[0][1] == ("t=book&l=Paper&p=year&v=%3E1960&d1=2026-11-01"
                         "&d2=2026-11-30&q=sea%20ice&s=year&r=1&w=table"
                         "&c=author.year&pg=all")
    # (s may be any property's id: an unknown one sorts nothing)
    assert out[1][0] == {"s": "nope", "c": ["a"]}
    assert out[2] == [{}, ""]
    assert out[3][0] == {"q": "spaced words", "s": "title"}
    # written again, read the same
    again = _run("console.log(JSON.stringify(jnNqParse(" + json.dumps(out[0][1])
                 + ")));")
    assert again == out[0][0]


@needs_js
def test_a_renamed_label_is_followed_by_lists_and_saved_views():
    """A list in a note's words and a saved view ask for a label by its name:
    both follow it when it is renamed. Deleted, the list keeps its words and
    the view is of every label."""
    html = ('<p>x</p><div class="jn-nq" data-nq="t=book&amp;l=Sea"></div>'
            '<div class="jn-nq" data-nq="l=Ice"></div>')
    d = {"cards": [{"id": "a", "labels": ["Sea"], "html": html}],
         "labels": ["Sea", "Ice"],
         "nviews": [{"n": "One", "f": {"view": "label", "label": "Sea"}},
                    {"n": "Two", "f": {"tag": "Sea", "q": "x"}}]}
    js = assets.deck_js()
    out = _run(lift_fn(js, "jnOp") + lift_fn(js, "jnNumber")
               + "\nvar d=" + json.dumps(d)
               + ";jnOp(d,{k:'relabel',from:'Sea',to:'Ocean'});"
               "var one=JSON.parse(JSON.stringify(d));"
               "jnOp(d,{k:'relabel',from:'Ocean',to:''});"
               "console.log(JSON.stringify([one,d]));")
    one, gone = out
    assert one["cards"][0]["html"] == html.replace("l=Sea", "l=Ocean")
    assert one["cards"][0]["labels"] == ["Ocean"]
    assert one["labels"] == ["Ocean", "Ice"]
    assert [v["f"] for v in one["nviews"]] == [
        {"view": "label", "label": "Ocean"}, {"tag": "Ocean", "q": "x"}]
    assert gone["labels"] == ["Ice"] and "labels" not in gone["cards"][0]
    assert gone["nviews"] == [{"n": "One"}, {"n": "Two", "f": {"q": "x"}}]


BOOK = {"id": "book", "name": "Book", "props": [
    {"id": "author", "name": "Author", "k": "text"},
    {"id": "year", "name": "Year", "k": "num"},
    {"id": "read", "name": "Read", "k": "tick"}]}


def _g(nid, title, **kw):
    n = {"id": nid, "title": title, "text": kw.pop("text", ""),
         "made": kw.pop("made", 1), "at": kw.pop("at", 1)}
    n.update(kw)
    return {"page": "P", "note": n}


LIST = [_g("d", "Dune", type="book", props={"author": "Herbert", "year": 1965,
                                            "read": 1}, at=5, labels=["Paper"]),
        _g("f", "Foundation", type="book", props={"author": "Asimov",
                                                  "year": 1951}, at=9),
        _g("h", "Hyperion", type="book", props={"author": "Simmons",
                                                "year": 1989, "read": 1}, at=7,
           labels=["Paper/sf"]),
        _g("x", "Ideas", text="sea ice ideas", at=8, day="2026-11-20"),
        _g("y", "Gone", type="book", bin=3, at=10),
        _g("t", "A template", type="book", tpl="Book", at=11),
        _g("me", "The list's own note", type="book", at=12)]


def _pick(q):
    return _run("console.log(JSON.stringify(jnNqPick(" + json.dumps(LIST) + ","
                + json.dumps(q) + ",'me'," + json.dumps([BOOK])
                + ").map(function(g){return g.note.id;})));")


@needs_js
def test_the_notes_a_list_shows_in_its_order():
    # a type, the last edited first; none in the bin, no template, not its
    # own note
    assert _pick({"t": "book"}) == ["f", "h", "d"]
    # a property's value: a number compared, a tick, words
    assert _pick({"t": "book", "p": "year", "v": ">1960"}) == ["h", "d"]
    assert _pick({"t": "book", "p": "read", "v": "no"}) == ["f"]
    assert _pick({"t": "book", "p": "author", "v": "simm"}) == ["h"]
    # a label, and the tags under it
    assert _pick({"l": "Paper"}) == ["h", "d"]
    # sorted by a property, reversed; by title
    assert _pick({"t": "book", "s": "year"}) == ["f", "d", "h"]
    assert _pick({"t": "book", "s": "year", "r": 1}) == ["h", "d", "f"]
    assert _pick({"s": "title"}) == ["d", "f", "h", "x"]
    # words, and days (a daily note's day, else the day it was made)
    assert _pick({"q": "sea ice"}) == ["x"]
    assert _pick({"d1": "2026-11-01", "d2": "2026-11-30"}) == ["x"]


def test_the_wiring():
    deck, parts = assets.deck_js(), assets.DECK_PARTS
    assert parts.index("59j-notes-lists") == parts.index("59i-notes-goto") + 1
    san = deck.split("  function sanitizeRich(html){")[1].split("\n  }\n")[0]
    assert "if(!/^[A-Za-z0-9*._~%+=&-]{0,2000}$/.test(aNq)) aNq='';" in san
    assert "else if(aNq) n.setAttribute('data-nq',aNq);" in san
    # drawn on a card, in a note being written and on a page; kept as its
    # line; drawn again as notes change
    assert "jnNqDress(el,null,false);" in lift_fn(deck, "jnLinkify")
    assert "if(!o.item) jnNqDress(body,{page:o.page(),self:o.self()},true);" \
        in lift_fn(deck, "jnEdLinks")
    out = lift_fn(deck, "jnBodyOut")
    assert "a.setAttribute('data-nq',b.getAttribute('data-nq')||'');" in out
    assert "if(typeof jnNqRefresh==='function') jnNqRefresh();" in lift_fn(
        deck, "jnChanged")
    assert "box.replaceChildren.apply(box,kids);" in lift_fn(deck, "jnNqFill")
    # the entry points: Insert's Notes list, /list and Enter, and Change on
    # the box
    assert "['#jn-nq',jnRibbonNq]" in lift_fn(deck, "jnLinksBoot")
    assert "if(jnNqSlash(body,{page:o.page(),self:o.self()},e)) return;" in \
        lift_fn(deck, "jnEdPage")
    assert "jnBtn(bic('settings'),'Change','Choose what this list shows'," in \
        lift_fn(deck, "jnNqFill")
    # inserted by the browser's own insert (Ctrl+Z takes it back)
    assert ("document.execCommand('insertHTML',false,jnBoxHtml(body,"
            "made.outerHTML));") in lift_fn(deck, "jnNqPut")
    # carried into a document as its list at that moment
    assert "ps=jnNqExpand(ps,gq&&gq.page,n.id);" in lift_fn(deck, "jnParas")
    # a box linked in (Link in) follows the notes it picks: they are in the
    # note's signature, which a linked box is drawn again by
    assert "+(typeof jnNqSig==='function'?jnNqSig(n):'')" in lift_fn(
        deck, "jnSig")
    sig = lift_fn(deck, "jnNqSig")
    assert "jnNqExpand(parasFrom({k:'text'},n.text||'',h),gq&&gq.page,n.id)" \
        in sig
    assert "if(h.indexOf('data-nq=')<0) return '';" in sig


def test_the_days_are_days():
    """A list's days are picked from the browser's calendar, and a day half
    typed or the days the wrong way round are reported."""
    deck = assets.deck_js()
    ask = lift_fn(deck, "jnNqAsk")
    assert "rows.push({k:'d1',label:'From the day',type:'date',value:q.d1||''," \
        in ask
    assert "rows.push({k:'d2',label:'To the day',type:'date',value:q.d2||''});" \
        in ask
    assert "?{k:'d2',say:'To the day is before From the day'}:null;}}," in ask
    assert "placeholder:'2026-11-01'" not in ask
    # ...and a day half typed is said by the question itself (askText)
    rows = lift_fn(deck, "askRowsBuild")
    assert "el.type='date';el.className='ask-in ask-date';" in rows
    bad = lift_fn(deck, "askRowsBad")
    assert ("if(x.r.type==='date'&&x.el.validity&&x.el.validity.badInput)\n"
            "        bad={x:x,say:'Not a day: finish the date, or clear it'};"
            ) in bad
    assert "if(askRows&&!rowsEl.hidden&&askRowsBad(askChk)) return;" in \
        lift_fn(deck, "askText")


TASK = {"id": "task", "name": "Task", "props": [
    {"id": "status", "name": "Status", "k": "choice",
     "opts": ["To do", "In progress", "Done"]},
    {"id": "who", "name": "Assignee", "k": "link"},
    {"id": "people", "name": "People", "k": "link", "many": 1}]}
TASKS = [_g("a", "Alpha", type="task", props={"status": "Done", "who": "me"}),
         _g("b", "Beta", type="task", props={"status": "To do", "who": "sam"}),
         _g("c", "Gamma", type="task", props={"status": "In progress",
                                               "people": ["sam", "me"]}),
         _g("d", "Delta", type="task", props={"who": "me"})]


@needs_js
def test_is_not_this_note_and_a_board():
    """"Status is not Done", "Assignee is this note", a board."""
    out = _run("console.log(JSON.stringify(["
               "jnNqParse('t=task&p=status&v=Done&x=1&w=board&b=status'),"
               "jnNqParse('t=task&x=1&b=status&w=list'),"
               "jnNqStr(jnNqParse('w=board&b=status&t=task&x=1&p=status&v=Done'))]));")
    assert out[0] == {"t": "task", "p": "status", "v": "Done", "x": 1,
                      "w": "board", "b": "status"}
    # "is not" only with a field; columns only on a board
    assert out[1] == {"t": "task", "w": "list"}
    assert out[2] == "t=task&p=status&v=Done&x=1&w=board&b=status"

    def pick(q):
        return _run("console.log(JSON.stringify(jnNqPick(" + json.dumps(TASKS)
                    + "," + json.dumps(q) + ",'me'," + json.dumps([TASK])
                    + ").map(function(g){return g.note.id;}).sort()));")
    assert pick({"t": "task", "p": "status", "v": "Done", "x": 1}) == ["b", "c", "d"]
    assert pick({"t": "task", "p": "who", "v": "this note"}) == ["a", "d"]
    assert pick({"t": "task", "p": "people", "v": "this"}) == ["c"]
    assert pick({"t": "task", "p": "who", "v": "this note", "x": 1}) == ["b", "c"]
    # with no value, "is not" is the notes with none
    assert pick({"t": "task", "p": "who", "x": 1}) == ["c"]
