"""Masters: looks that slides inherit live.

A component is reusable content with instance identity (cmp/ci/cinst, push,
detach); a MASTER is slide-level inheritance:
`pres.masters[id] = {name, bg, cmp, pos}`, worn by `sl.mast`. A master's
furniture is a component, so editing the look everywhere uses the existing
component verbs. Resolution happens at render time, never by stamping, so
there are no copies to migrate, and a deck without `mast` renders as before.

A slide's own bg beats the master's while it still wears the furniture;
recolouring an instance and "Push this look" updates the furniture on every
slide wearing the master on its next paint; everything survives a reload
through normPres and the project file.
"""

from __future__ import annotations

from junoview import assets


def _out() -> str:
    return assets.deck_js()


def test_a_master_is_resolved_at_render_time_never_stamped():
    out = _out()
    assert "function mastOf(s2){" in out
    assert "function mastSynth(m){" in out
    # the render seam: furniture drawn behind everything on every paint
    assert "ml.className='slide-mast';" in out
    assert "var m0=mode;mode='view';" in out
    assert "try{renderAnnots(ml,msyn);}finally{mode=m0;}" in out
    # inert: the editor cannot select into the inherited layer
    css = assets.deck_css()
    assert ".slide-mast{position:absolute;inset:0;pointer-events:none;" in css


def test_background_resolves_slide_then_master_then_deck():
    out = _out()
    # the last fallback is the deck's own Page background token
    assert "    return tokVal((s&&s.bg)||mbg||'@page');" in out


def test_the_deck_and_slide_carry_masters_through_every_normaliser():
    """normPres (both loops), the Python rebuild (parity sentinels pin
    it automatically) and the schema tables all name the two keys."""
    from junoview.notebook.deck_schema import DECK_KEYS, SLIDE_KEYS
    from junoview.notebook.presentations import as_presentations

    assert "masters" in DECK_KEYS and "mast" in SLIDE_KEYS
    out2 = as_presentations([{"name": "d",
        "masters": {"m1": {"name": "Branded", "bg": "#123a2b",
                           "cmp": "c1", "pos": "br"}},
        "slides": [{"layout": "blank", "panes": [], "mast": "m1"}]}])
    assert out2[0]["masters"]["m1"]["bg"] == "#123a2b"
    assert out2[0]["slides"][0]["mast"] == "m1"


def test_the_masters_panel_has_doors_where_layouts_live():
    """Both Layouts menus (Design and Home) and the slide right-click, which
    names what the slide wears."""
    out = _out()
    html = assets.deck_html()
    # Home's Masters button and the Layouts menu's row are gone; Page
    # furniture is the way in
    assert 'id="lay-masters"' not in html and 'id="hm-lay-masters"' not in html
    assert 'id="dsg-masters"' in html
    assert "    var dm2=$('#dsg-masters');" in out
    assert "window.SemDeckMasters=openMasters;" in out
    fn = out[out.index("function openMasters(){"):]
    fn = fn[:fn.index("window.SemDeckMasters")]
    # the verbs: wear one slide / a section / the deck, and the escape
    for label in ("Wear it \\u2014 this slide",
                  "Wear it \\u2014 whole section",
                  "Wear it \\u2014 every slide",
                  "Take the master off this slide",
                  "Delete this master"):
        assert label in fn, label


def test_the_export_bakes_the_inherited_look():
    """PowerPoint gets the right pixels — furniture items under the
    content and the inherited background. Real slideLayout parts per
    master are the recorded cut: the look travels, the linkage does
    not."""
    out = _out()
    assert "if(msyn3) its=pptxItems(msyn3,note,look,null).concat(its);" in out
    assert "||(mm3&&tokVal(mm3.bg))||bg),items:its," in out
