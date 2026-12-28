"""The "Slide 3 of 14" readout, where PowerPoint's status bar says it.

It shows the slide, of how many (mains only, as the strip and the talk
count), the version it is and its section. Clicking it opens the Overview
map. It heads the slide list, beside the Thumbnails chooser, rather than
floating over the canvas, where at a laptop's size it would sit over the
page and the stage would need extra room under it.

Driven at 1440x900: slide 5 of the example deck reads "Slide 5 of 14";
the click opens #deck-overview with slide 5 ringed.
"""

from __future__ import annotations


def test_the_readout_heads_the_slide_list(out):
    head = out.split('<div class="film-head" id="film-head">')[1] \
        .split('<div class="film-list" id="film-list">')[0]
    assert head.index('id="film-view-btn"') \
        < head.index('<span class="deck-where" id="deck-where">')
    wrap = head.split('<span class="deck-where" id="deck-where">')[1]
    assert 'id="where-btn"' in wrap and 'id="where-part"' in wrap
    assert 'id="where-t">Slide 1 of 1</span>' in wrap
    # ...and nothing floats over the canvas's foot any more
    stage = out.split('<div class="deck-stagewrap"')[1] \
        .split('<div class="vfull"')[0]
    assert 'id="deck-where"' not in stage
    assert 'id="deck-zoombar"' not in stage


def test_it_sits_in_the_row_and_only_while_editing(out):
    assert (".deck-where{display:none;flex:0 1 auto;min-width:0;"
            "max-width:100%;}") in out
    assert ".deck-where{position:absolute" not in out
    assert ".deck.editing .deck-where{display:flex;}" in out
    # the column is ~185px on a 1366 laptop: the head wraps, the chooser
    # keeps its word whole and the readout drops under it
    assert ".film-head{display:flex;flex-wrap:wrap;align-items:center;gap:4px;" in out
    chooser = out[out.index("\n.film-view-btn{"):]
    assert "white-space:nowrap;" in chooser[:chooser.index("}")]
    assert (".film-head .deck-where .dbtn.rbn-sm{min-width:0;"
            "font-size:11px;") in out


def test_the_page_gets_the_foot_back(out):
    # with no floating bar the foot is the head's 18px, and sizeSlideTo
    # (which measures this padding) gives the page the rest
    assert (".deck.editing .deck-stage{align-items:center;"
            "justify-content:center;\n  padding:18px 26px 18px;}") in out
    assert "padding:18px 26px 50px" not in out


def test_it_counts_the_way_the_strip_counts(out):
    fn = out.split("  function syncWhere(){")[1].split("\n  }\n")[0]
    assert "txt=n?('Slide '+slideNo(cur)+' of '+n):'No slides';" in fn
    assert "var sl=pres.slides||[],s=sl[cur],n=slideCount();" in fn
    assert "(s.label||('Version '+(cur-ar.at+1)))" in fn
    assert "if(s&&s.sec) txt+=', '+secName(s.sec);" in fn


def test_every_slide_change_updates_it_and_the_click_opens_the_map(out):
    # updateVNav runs on every renderSlide
    nav = out.split("  function updateVNav(){")[1].split("\n  }\n")[0]
    assert nav.rstrip().endswith("syncWhere();")
    assert ("if(b) b.addEventListener('click',function(){openOverview();});"
            in out)
    assert ("    whereBoot();                "
            "/* \"Slide 3 of 14\", atop the slides") in out
