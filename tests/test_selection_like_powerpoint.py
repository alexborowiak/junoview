"""Selection like PowerPoint.

Shift- and Ctrl-click, Tab, Ctrl+A and the drag box select as expected. A
separate click on what is already selected reaches the object underneath.
Layers groups are organizational only.
"""
from helpers_js import lift_fn
from junoview import assets


def _js():
    return assets.load("js/deck/25-selecting.js")


def test_a_click_on_the_selection_is_armed_to_reach_underneath():
    js = _js()
    assert "function clickThroughArm(layer,idx,ev0){" in js
    arm = js.split("function clickThroughArm(layer,idx,ev0){")[1].split(
        "\n  }\n")[0]
    # never the second press of a double-click, which types
    assert "if(ev0.button!==0||ev0.detail>1) return;" in arm
    # never a drag
    assert "Math.abs(ev.clientX-x0)>3" in arm
    # it waits out the double-click, and any press cancels it
    assert "},300);" in arm
    assert "if(ctTimer){clearTimeout(ctTimer);ctTimer=0;}" in js
    # not while typing in the box, nor from its edge, which drags it
    assert ("&&!item.classList.contains('an-editing')\n"
            "             &&!boxEdgeAt(item,ev))") in js


def test_it_walks_down_the_stack_and_round_again():
    js = _js()
    nxt = js.split("function clickThroughNext(layer,idx,x,y){")[1].split(
        "\n  }\n")[0]
    assert "document.elementsFromPoint(x,y)" in nxt
    # an organizational group never hides objects under the pointer
    assert "return 'i:'+i;" in nxt
    assert "var next=units[(at+1)%units.length];" in nxt
    assert "ctLast={x:x,y:y,idx:next};" in nxt
    # the next click at the same spot carries on from there
    assert "if(ctLast&&selSet.indexOf(idx)<0&&selSet.indexOf(ctLast.idx)>=0" \
        in js


def test_the_drag_box_encloses_and_scrolls():
    """The selection box encloses the objects it takes, and scrolls."""
    js = _js()
    assert "if(q.l<l||q.r>r||q.t<t||q.b>b) return;" in js
    assert "stage._marqueeOutside=1;" in js
    # held at the window's edge (edgeHold, as every drag is there)
    assert "var off=dragHold(mm,mu,back,1);" in js
    assert "edge=far?stageEdge(mm):null" in lift_fn(js, "dragHold")
    assert "return edgeHold(stage,then);" in lift_fn(js, "stageEdge")


def test_the_eye_dropper_can_scroll_the_canvas():
    js = assets.load("js/deck/30-format-bar.js")
    eye = js.split("function cpEyeDrop(){")[1].split("\n  }\n")[0]
    assert "window.addEventListener('wheel',wheel" in eye
    assert "stage.scrollBy(dx,dy);" in eye


def test_the_help_lists_the_gestures():
    html = assets.load("html/help.html")
    assert "<span>Click again</span>" in html
    assert "<span><kbd>Shift</kbd>/<kbd>Ctrl</kbd>+click</span>" in html
    # a group is one row of Layers; on the slide its objects stay apart
    assert "<span>Click a group in Layers</span>" in html
