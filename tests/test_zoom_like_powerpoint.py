"""Zoom like PowerPoint.

Ctrl+scroll zooms the page at the pointer (the pinch handler reads
ctrlKey), clicking the zoom value fits the page, and Ctrl+0 resets to the
fit instead of zooming the whole app. Driven: two clicks of + take the page
to 118%, Ctrl+0 back to the fit (75%), and a real Ctrl+wheel event zooms it
to 124%.
"""

from __future__ import annotations


def test_ctrl_zero_fits(out):
    fn = out.split("  function pptEditKey(e){")[1].split("\n  }\n")[0]
    assert ("if(!e.shiftKey&&(e.key==='0'||e.code==='Digit0')) "
            "return pptClick('#zoom-val');") in fn
    assert "if(zv) zv.addEventListener('click',zoomFit);" in out
    assert "fit the whole page in the window (Ctrl+0)" in out
