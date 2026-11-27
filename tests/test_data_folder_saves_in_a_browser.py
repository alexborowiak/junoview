"""What the code writes is saved into the linked data folder when, and only
when, that is ticked. Runs in Chromium with the real Pyodide.

The folder is the in-memory stand-in of test_data_folder_in_a_browser, given
the calls a write makes (getDirectoryHandle, getFileHandle,
createWritable). Opt-in (``JUNOVIEW_BROWSER_TESTS=1``); downloads Pyodide.
"""

from __future__ import annotations

import pytest

from test_data_folder_in_a_browser import (  # noqa: F401
    PICKER,
    _run,
    _select,
    _serve,
    browser,
)

WRITABLE = PICKER + r"""
window.__writeAsked=0;
var __dh0=__dirHandle;
__dirHandle=function(name,pre){
  var h=__dh0(name,pre);
  h.requestPermission=async function(o){
    if(o&&o.mode==='readwrite') window.__writeAsked++;
    return 'granted';};
  h.getDirectoryHandle=async function(n){return __dirHandle(n,pre+n+'/');};
  h.getFileHandle=async function(n){
    var full=pre+n;
    return {kind:'file',name:n,createWritable:async function(){
      var parts=[];
      return {write:async function(b){parts.push(b);},
        close:async function(){
          window.__dir[full]=await new Blob(parts).text();
          window.__dirMod[full]=Date.now();}};
    }};
  };
  return h;
};
window.__handle=__dirHandle('sales','');
"""

WRITE = ("import os\nos.makedirs('out', exist_ok=True)\n"
         "open('out/result.txt', 'w').write('total 7')\n"
         "open('.secret', 'w').write('no')\n"
         "print('done')")


@pytest.fixture
def app(browser, tmp_path):  # noqa: F811
    srv, ctx, pg, errs = _serve(browser, tmp_path, WRITABLE)
    try:
        yield pg
        assert errs == [], errs
    finally:
        ctx.close()
        srv.shutdown()
        srv.server_close()


def test_written_files_are_saved_only_once_ticked(app):
    pg = app
    _select(pg)
    pg.click("#cb-data")                     # link the folder
    pg.wait_for_timeout(300)
    # the box's code becomes one that writes
    pg.evaluate("""()=>{const b=document.querySelector('.annot-layer .an-code');
      b.dispatchEvent(new MouseEvent('dblclick',{bubbles:true}));}""")
    pg.wait_for_timeout(300)
    pg.keyboard.press("Control+a")
    pg.keyboard.insert_text(WRITE)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    _select(pg)
    # not ticked: the run writes in memory only
    out = _run(pg)
    assert out.strip() == "done", out
    assert pg.evaluate("window.__dir['out/result.txt']||null") is None
    # the door's tick, which asks the browser for leave to write
    pg.click("#cb-data")
    pg.wait_for_selector("#ask-rows .ask-check", state="visible")
    assert "Save what the code writes" in pg.inner_text("#ask-rows")
    pg.click("#ask-rows .ask-check")
    pg.wait_for_timeout(300)
    assert pg.evaluate("window.__writeAsked") == 1
    pg.click("#ask-cancel")
    pg.wait_for_timeout(300)
    _select(pg)
    out = _run(pg)
    assert "Saved into “sales”: out/result.txt." in out, out
    assert pg.evaluate("window.__dir['out/result.txt']") == "total 7"
    # a hidden name is never written; the read-only files are untouched
    assert pg.evaluate("window.__dir['.secret']||null") is None
    assert pg.evaluate("window.__dir['sales.csv']").startswith("region")
    # the tick is this computer's: the deck never carries it
    saved = pg.evaluate("window.SemDeckFileHtml()")
    assert "jv-cbdir-save" not in saved
