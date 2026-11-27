"""The Find bar is not hidden under the Variables pane.

Both dock at the top right corner and the pane stacks above the bar, so
with both open the count and the prev/next/close buttons would sit behind
the pane. The bar steps left of the pane while the pane is open and
returns to the corner when it closes.
"""

from __future__ import annotations

from junoview import assets


def test_the_bar_steps_left_of_an_open_pane():
    css = assets.load("css/app.css")
    # body.vars-open is set beside the pane's `hidden` (app.js set())
    assert ("body.vars-open .docfind"
            "{right:calc(14px + 280px + 12px);}") in css
    assert "document.body.classList.toggle('vars-open',!!open);" in \
        assets.app_js()
    # the numbers are the pane's own: right 14px, width 280px
    assert ".selpane.varspane{position:fixed;top:170px;right:14px;" in css
    assert "  height:min(62vh,560px);width:280px;z-index:220;}" in css
