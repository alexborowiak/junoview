"""Pin and mark act on the source cell only.

Tree clones and plot-trace clones drop the pin and mark buttons, along with
the eye and the add-note pencil they already dropped. A press on a clone
would derive "" for an id and could persist a meaningless mark, or repaint
only the clone and leave the source document stale. The source card and its
outline row are where a pin or a mark acts.
"""

from __future__ import annotations

from junoview import assets


def test_a_tree_node_drops_the_pin_and_the_mark():
    app = assets.app_js()
    node = app.split("    function fillNode(el){")[1].split("\n    function ")[0]
    assert ("      $$('.cell-eye,.plot-trace-btn,.card-anchor,.card-addnote,'\n"
            "        +'.cell-pin,.cell-mark,.cell-history-btn',clone)\n"
            "        .forEach(function(x){x.remove();});") in node


def test_a_plot_trace_drops_them_too():
    app = assets.app_js()
    # one function strips a trace's clones, so the cell a %run brings into
    # the trace later is stripped as the lineage's are
    strip = app.split("  function traceStrip(root){")[1].split("\n  }\n")[0]
    assert ("    $$('.cell-eye,.card-addnote,.cell-pin,.cell-mark,'\n"
            "      +'.cell-history-btn',root)\n"
            "      .forEach(function(b){\n"
            "        if(b.parentNode) b.parentNode.removeChild(b);});") in strip
    opener = app.split("  function openTraceTab(")[1].split("\n  }\n")[0]
    assert "    traceStrip(section);" in opener
    paint = app.split("  function rtPaint(")[1].split("\n  }\n")[0]
    assert "      traceStrip(cl);" in paint


def test_the_source_card_keeps_them():
    import inspect

    from junoview.render import items
    code = inspect.getsource(items)
    assert 'class="cell-pin"' in code
    assert 'class="cell-mark" type="button" data-mark=""' in code
