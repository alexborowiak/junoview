"""Home opened out, shapes as tiles, and the Object tab's provenance row.

Covers the bullet marker's place, the slide layouts and match-slide
options on Home, shapes as their own tiles, and, for a selected image,
the object path, Refresh from path and Lock in place in the Object view.
"""

from __future__ import annotations


def test_the_bullet_marker_sits_inside_the_box(out):
    """The bullet marker's gutter is asserted by its unit.

    An outside marker sits about 1em left of its text, so the list needs
    a gutter. A unitless zero is illegal inside calc() even though
    `padding-left:0` is fine on its own, and arriving via var() it is
    invalid at computed-value time, so padding-left computes to 0 and
    every marker is painted outside the box, on the border under the
    dashed selection outline. Pinning the whole declaration as a string
    would pass while the declaration is dead, so this asserts the unit,
    which is the part that has to be right.
    """
    # the gutter is each paragraph's own margin (paraPos: 1.7em at the
    # first level, a step a level), the box indent .an-tx's padding
    assert "if(k) return Math.round((1.7+l*(listIsOrdered(k)?1.25:1.5))*100)/100;" \
        in out
    # a box may say where each level starts (--an-m<level>, a .pptx's
    # marL); the em ladder is the fallback, with its unit
    assert ("if(m.pos) css+=p.list?'margin-left:var(--an-m'+pl+','"
            "+em(m.pos)+');'") in out
    assert ".an-p[data-list]{display:list-item;" in out
    # no calc() anywhere may fall back to a bare 0: that is this bug's shape
    import re
    for m in re.finditer(r"calc\([^)]*var\(--[a-z-]+,\s*0\)", out):
        raise AssertionError("unitless 0 fallback inside calc(): " + m.group(0))


def test_homes_layout_system_is_groups_and_a_strip(out):
    """The Layouts dropdown is Layout (tiles), Arrange this slide, Saved
    layouts and Sources. Every row keeps its id and its wiring; the picker
    renders into the strip as its third home; the sweep lights the one
    this slide wears."""
    # grouped by what you are doing: make a slide, lay it out (built-in
    # and saved layouts as one strip), arrange what is on it, keep the
    # sources fresh, push a layout to other slides. A tile on Home makes a
    # slide, This slide holds what you do to it, Keep up to date is three
    # tall tiles, and Masters live on Design. The layout groups are on
    # Design, not Home; Home is three things.
    for lab in ("New slide", "This slide", "Keep up to date",
                "Layout", "Apply to other slides"):
        assert f'<span class="rbn-lab">{lab}</span>' in out, lab
    for gone in ("Saved layouts", "Slides", "Arrange this slide"):
        assert f'<span class="rbn-lab">{gone}</span>' not in out, gone
    # Home's Sources (a notebook's) is gone; the one "Sources" left is
    # References › Sources, what a file cites
    lab = '<span class="rbn-lab">Sources</span>'
    assert out.count(lab) == 1
    at = out.index(lab)
    grp = out.rfind('class="rbn-grp', 0, at)
    assert grp == out.rfind('class="rbn-grp rbn-refsrc"', 0, at)
    assert 'id="hm-lay-masters"' not in out
    assert "function syncSavedTiles(){" in out
    assert "b.type='button';b.className='dbtn lay lay-saved';" in out
    assert "if(typeof syncSavedTiles==='function') syncSavedTiles();" in out
    # the strip's tile makes a slide; the Design menu's changes this one
    assert "if(sel==='#layout-strip'){" in out
    assert "function newVersion(lay,arr){" in out
    # (a saved tile is chosen for the next New slide, like the built-in
    # tiles; newVersion reads the choice back)
    assert "lsSet(newLayKey(),'arr:'+b.dataset.arrId);" in out
    assert "ns.annots=deep(arr.annots).map(function(a){" in out
    for tile in ("hm-update", "hm-images"):
        assert f'class="fx-tile big-tile" id="{tile}"' in out, tile
    assert ".big-strip .fx-tile{height:var(--rbn-tile-h);}" in out  # one tile
    # ...and it never folds: the point of it is to be seen
    assert "\n    'rbn-sources',\n" in out.split("  var RBN_NEVER_FOLD=[")[1] \
        .split("];")[0]
    # the All images pane
    assert 'class="selpane imgpane" id="imgpane" hidden' in out
    assert "function renderImgPane(){" in out
    assert "imgpane:'#hm-images'," in out
    assert "if(lockMode(a2)) delete a2.lock; else a2.lock='pos';" in out
    assert 'id="layout-strip"' in out
    assert "['#layout-row','#layout-menu-grid','#layout-strip']" in out
    # the slide's own sweep leaves the strip alone: the strip lights the
    # layout the next slide takes
    assert "var lays=['#layout-row','#layout-menu-grid'].map(" in out
    assert "if(typeof syncNewSlideMarks==='function') syncNewSlideMarks();" in out
    for cid in ("hm-lay-ideas", "hm-lay-tidy", "hm-lay-arrs", "hm-lay-arrsave",
                "hm-lay-give"):
        assert f'id="{cid}"' in out, cid
    for gone in ('id="hm-lay"', 'id="hm-laywrap"', 'id="hm-lay-menu"',
                 'id="layout-home-grid"'):
        assert gone not in out, gone
    # the two refresh-all doors press the File menu rows
    # one door with a scope menu, not two tiles differing only in their
    # noun. The old ids are gone on purpose.
    assert 'id="hm-update"' in out and 'id="hm-upd-menu"' in out
    assert 'id="hm-refresh-figs"' not in out
    assert 'id="hm-refresh-img"' not in out
    # they call the verb directly; the File rows are gone
    assert "  function updateFromSources(slideOnly){" in out
    assert "            overlayHide(hum);updateFromSources(r[1]);});" in out
    # the rarer two sit last, so they fold first and View stays in sight
    assert ".rbn-layout,.rbn-this,.rbn-arrange{order:1;}" in out
    assert ".rbn-sources{order:2;}" in out and ".rbn-apply{order:1;}" in out
    # on the Object tab, Info and Reuse lead, not Source
    assert '.rbn-grp.rbn-sources[data-tab="object"]{order:-1;}' not in out
    assert ".lay-strip>.hd-lab,.lay-strip>.lay-sec{display:none;}" in out


def test_shapes_are_a_strip_of_their_own(out):
    """Fifteen tiles by the same shapeIcon the Object tab's Shape menu
    uses; the armed one lit; click again to put the tool down."""
    assert '<span class="rbn-lab">Shapes</span>' in out
    assert 'id="shape-strip"' in out
    assert "function shapeStripBoot(){" in out
    assert "  shapeStripBoot();" in out
    assert "b.className='fx-tile shape-tile';" in out
    assert "if(tool==='rect'&&pendingShape===id){setTool('select');return;}" in out
    assert "if(typeof shapeStripSync==='function') shapeStripSync();" in out
    for gone in ('id="sh-btn"', 'id="sh-menu"', 'id="sh-drop"'):
        assert gone not in out, gone


def test_where_it_came_from_is_on_the_row(out):
    """From, Refresh from file and Lock in place in the Object group."""
    # the by-bullet trio is on the Animation tab
    for cid in ("fmt-path", "fmt-lock", "fmt-imgrefresh"):
        assert f'id="{cid}"' in out, cid
    assert ("      if(kind==='image'){\n"
            "        from=(typeof picAddr==='function'&&picAddr(a))") in out
    assert "||a.fname||a.psrc||'';" in out
    assert "from=a.nbpath||ff.nbpath" in out
    # pressed for the position lock alone; a full lock disables it
    assert "show('#fmt-lock',isNum,isNum&&lockMode(a)==='pos');" in out
    assert "      if(pin) a.lock='pos'; else delete a.lock;});" in out
    # governed, so the completeness audit stays quiet
    assert "#fmt-path #fmt-lock " in out
