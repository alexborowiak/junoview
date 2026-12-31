"""No native dialogs.

Every confirm(), alert() and prompt() in the editor and the notebook app
asks through the editor's own dialog (askText) instead. It has a yes/no shape
(askYes: verbs on the buttons, red for a verb that destroys) and a notice
shape (askTell: one button), so buttons never mean the opposite of their
words. The dialog moves to the page body while the editor is hidden, so a
question asked from the library or a notebook is asked where you are looking.
"""

from __future__ import annotations

import re
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "src" / "junoview" \
    / "assets" / "js"


def _code(src: str) -> str:
    """The source with block and line comments removed."""
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    return re.sub(r"(?m)^\s*//.*$", "", src)


def test_no_confirm_alert_or_prompt_is_called_anywhere():
    files = [ASSETS / "app.js", ASSETS / "web-runtime.js",
             *sorted((ASSETS / "deck").glob("*.js"))]
    for f in files:
        code = _code(f.read_text(encoding="utf-8"))
        for fn in ("confirm", "alert", "prompt"):
            hits = re.findall(r"(?<![A-Za-z_$.])" + fn + r"\(", code)
            hits += re.findall(r"window\." + fn + r"\(", code)
            assert not hits, f"{f.name} still calls {fn}()"


def test_the_dialog_has_a_yes_no_and_a_notice_shape(out):
    ask = out.split("  function askText(o,cb){")[1].split("\n  }\n")[0]
    assert "askHost(dlg);" in ask
    assert "var yes=!!(o.yes||o.tell);" in ask
    assert "okb.classList.toggle('dbtn-warn',!!o.danger);" in ask
    # each button's words go through askLabel, with its icon when the
    # question names one (o.okIc, o.altIc, o.cancelIc)
    assert ("askLabel(cnb,o.cancel||'Cancel',o.cancelIc);"
            "cnb.hidden=!!o.tell;") in ask
    assert "var field=yes?okb:" in ask
    assert "  function askYes(o,cb){" in out
    assert "cb(why==='alt'||why==='alt2'?why:v!==null);" in out
    assert "  function askTell(o,cb){" in out


def test_the_question_goes_where_you_are_looking(out):
    host = out.split("  function askHost(dlg){")[1].split("\n  }\n")[0]
    assert "var host=(deckEl&&!deckEl.hidden)?deckEl:document.body;" in host
    assert "if(dlg.parentNode!==host) host.appendChild(dlg);" in host
    # and the notebook side reaches it through the deck's exports
    assert "  window.SemAsk=askText;\n  window.SemAskYes=askYes;\n" \
        "  window.SemAskTell=askTell;" in out
    assert "  function jvTell(msg){" in out
    assert "window.SemAskTell({title:title,what:msg});" in out


def test_an_import_asks_before_it_lands_and_never_asks_itself(out):
    assert "  function importDeckTextAsk(txt,file,first){" in out
    assert "alt:'Keep both',cancel:'Cancel'}," in out
    assert "ok:'Replace your copy',danger:true})," in out
    assert "return importDeckText(txt,false,choice);" in out
    assert "function swap(){return take('replace');}" in out
    assert "else if(y==='alt') res(take('keep'));" in out
    assert "        if(choice==='replace'){" in out
    # a deck made from the notebook is always new: never a question
    assert "importDeckText(JSON.stringify({presentations:[pr]}),false,'keep');" \
        in out


def test_deleting_a_presentation_is_one_red_question(out):
    fn = out.split("  function askDeleteDeck(nm,go){")[1].split("\n  }\n")[0]
    # a project is asked about in its own words (binderAskDelete), and any
    # other file by its own kind's word
    assert "binderAskDelete(nm,bf.own,go);return;" in fn
    assert "ok:'Delete '+kw,cancel:'Keep '+kw,danger:true}" in fn
    assert "bf.kind==='collection'?'collection'" in fn
    assert out.count("askDeleteDeck(") >= 4   # declaration + three doors
    assert ".ask-dlg .dbtn.primary.dbtn-warn{background:var(--danger);" in out


def test_the_question_box_is_its_own_width(out):
    assert ".aa-box.ask-box{width:min(460px,94vw);}" in out
    assert ".ask-dlg.ask-yes .aa-what{white-space:pre-line;}" in out
