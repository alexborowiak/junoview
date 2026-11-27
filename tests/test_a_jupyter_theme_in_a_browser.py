# ruff: noqa: F811
"""A Jupyter theme: JupyterLab Light, which Notebook 7 shares.

White pages, Jupyter's blue, its content font for markdown, and a code cell
in its grey input box with its code font and CodeMirror colours. Inline code
is drawn as Jupyter's markdown draws it, and the slide code box's Jupyter
light theme uses the same values.

The browser half is opt-in (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

from junoview import assets
from test_a_theme_reaches_everything_in_a_browser import (  # noqa: F401
    _page,
    app,
    browser,
)


def test_it_is_in_the_theme_list_and_paints_jupyter_s_values():
    app_js = assets.load("js/app.js")
    assert ("['jupyter','light th-jupyter','Jupyter','Everyday',\n"
            "      ['#ffffff','#ffffff','#212121','#1976d2']]") in app_js
    css = assets.load("css/core.css")
    assert "body.light.th-jupyter{" in css
    assert ("body.th-jupyter pre.code{background:#f5f5f5;color:#212121;\n"
            "  border:1px solid #e0e0e0;") in css
    assert "body.th-jupyter pre.code .kw{color:#008000;font-weight:bold;}" in css
    assert "body.th-jupyter pre.code .st{color:#ba2121;}" in css
    assert "body.th-jupyter pre.code .co{color:#3d7b7b;font-style:italic;}" in css
    # the slide code box's Jupyter light theme, on the same values
    deck = assets.deck_js()
    assert ("{id:'jupyter',name:'Jupyter light',bg:'#f5f5f5',fg:'#212121',\n"
            "     edge:'#e0e0e0',") in deck


def test_a_notebook_in_the_jupyter_theme(app):
    ctx, pg, errs = _page(app, "jupyter", 1320, 800)
    pg.evaluate("(()=>{const b=document.querySelector('.codetoggle');"
                "if(b)b.click();})()")
    pg.wait_for_timeout(400)
    got = pg.evaluate(
        "(()=>{const p=document.querySelector('pre.code'),"
        "n=document.querySelector('.note'),k=p.querySelector('.kw'),"
        "c=getComputedStyle(p);return {bg:c.backgroundColor,"
        "edge:c.borderTopColor,size:c.fontSize,code:c.fontFamily,"
        "note:getComputedStyle(n).fontFamily,"
        "kw:k?getComputedStyle(k).color:null,"
        "kwb:k?getComputedStyle(k).fontWeight:null,"
        "page:getComputedStyle(document.body).getPropertyValue('--paper')"
        ".trim()}})()")
    assert got["bg"] == "rgb(245, 245, 245)"
    assert got["edge"] == "rgb(224, 224, 224)"
    assert got["size"] == "13px"
    assert got["code"].startswith("menlo")
    assert got["note"].startswith("system-ui")
    assert got["kw"] == "rgb(0, 128, 0)" and int(got["kwb"]) >= 700
    assert got["page"] == "#ffffff"
    assert errs == []
    ctx.close()
