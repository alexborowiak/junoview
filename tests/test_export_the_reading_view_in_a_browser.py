"""The reader's Export view, in a browser.

Export view writes what is showing as one .html page: a hidden cell and a
filtered-out kind are not in it, and neither are the reader's buttons.
Print or PDF hands the same page to the print dialog.

Opt-in (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

from test_reader_and_app_keep_what_you_did_in_a_browser import (  # noqa: F401
    _ctx,
    _md,
    _nb,
    _open,
    browser,
    served,
)

CELLS = [
    _md(0, "# Report"), _md(1, "Keep this opening note."),
    _md(2, "Hide this note please."),
    {"cell_type": "code", "id": "c0", "metadata": {}, "execution_count": 1,
     "source": "total_rows = 41 + 1\nprint(total_rows)",
     "outputs": [{"output_type": "stream", "name": "stdout",
                  "text": "42\n"}]},
    _md(3, "And a closing note."),
]


def _export(pg):
    return pg.evaluate("window.SemReaderExport()")


def test_the_page_is_what_shows(served):  # noqa: F811
    url, _ = _nb(served, "report", CELLS)
    ctx = _ctx(served)
    errors: list[str] = []
    pg = _open(ctx, url, errors)
    whole = _export(pg)
    assert "Keep this opening note." in whole and "total_rows" in whole
    assert whole.startswith("<!doctype html>") and "<button" not in whole
    # hide one note with its eye, and code off in Show
    pg.evaluate("""()=>{const c=[...document.querySelectorAll('.nbshell .card')]
      .find(c=>c.textContent.includes('Hide this note'));
      c.querySelector('.cell-eye').click();}""")
    pg.wait_for_timeout(300)
    pg.evaluate("document.querySelector('#tv-code').click()")
    pg.wait_for_timeout(600)
    view = _export(pg)
    assert "Keep this opening note." in view, view[:400]
    assert "And a closing note." in view
    assert "Hide this note please." not in view
    assert "total_rows" not in view
    # the menu's two rows, and the print frame carries the same page
    pg.click("#ab-export")
    assert pg.is_visible("#vx-html") and pg.is_visible("#vx-print")
    pg.keyboard.press("Escape")
    assert pg.is_hidden("#ab-export-menu")
    txt = pg.evaluate("""async()=>{const f=await window.SemReaderExport('print');
      return f.contentDocument.body.innerText;}""")
    assert "Keep this opening note." in txt and "Hide this note" not in txt
    # Ctrl+P is the same print, not the window with its ribbon. No dialog
    # here: the frame's own print is put out of the way
    pg.evaluate("""()=>{document.querySelector('#jv-vxprint').remove();
      new MutationObserver(ms=>ms.forEach(m=>m.addedNodes.forEach(n=>{
        if(n.id==='jv-vxprint') n.addEventListener('load',()=>{
          n.contentWindow.print=()=>{};},true);})))
        .observe(document.body,{childList:true});}""")
    pg.keyboard.press("Control+p")
    pg.wait_for_function(
        "()=>{const f=document.querySelector('#jv-vxprint'),"
        "b=f&&f.contentDocument.body;"      # none while its head is read
        "return b&&b.innerText.includes('closing');}")
    txt = pg.evaluate("document.querySelector('#jv-vxprint')"
                      ".contentDocument.body.innerText")
    assert "Keep this opening note." in txt and "Export view" not in txt
    # on paper the words are dark, whatever the scheme
    assert pg.evaluate("document.querySelector('#jv-vxprint')"
                       ".contentDocument.body.classList.contains('light')")
    # the download: a file named for the notebook
    with pg.expect_download() as dl:
        pg.click("#ab-export")
        pg.click("#vx-html")
    assert dl.value.suggested_filename == "report (view).html"
    ctx.close()
    assert not errors, errors

