"""Find follows the notebook you switch to.

The term is re-run against the newly active document on every activate,
so Next and Previous walk matches in the visible shell and the count
describes the document on screen. Switching to a notebook with no match
reads "nothing found".
"""

from __future__ import annotations

from junoview import assets


def test_activating_a_tab_reruns_an_open_find():
    app = assets.load("js/app.js")
    assert "    document.addEventListener('sem:activate',findAgain);" in app
    again = app.split("  function findAgain(e){")[1].split(
        "\n  function ")[0]
    assert ("    var bar=$('#docfind'),inp=$('#docfind-in');\n"
            "    if(!bar||bar.hidden) return;\n") in again
    # the same term, from the first match, or from the current one when the
    # same notebook is mounted again (a Reload)
    assert "    findRun(((inp&&inp.value)||'').trim(),keep);" in again


def test_the_rerun_marks_the_visible_shell_and_clears_the_rest():
    app = assets.load("js/app.js")
    run = app.split("  function findRun(term,keep){")[1].split(
        "\n  function ")[0]
    # clears first -- wherever the old marks are -- then marks the shell
    # that is showing
    assert run.index("findClear();") < run.index(
        "document.querySelector('.nbshell:not([hidden]) .content')")
    clear = app.split("  function findClear(){")[1].split("\n  function ")[0]
    # its own marks, then any copy of one, wherever it went
    assert "if(marked) findSweep(unwrap,marks);" in clear
