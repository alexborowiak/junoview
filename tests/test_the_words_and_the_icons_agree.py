"""The words and the icons say the same thing everywhere.

* The filters read On / Fold / Off (`CODE_LABEL`, and what `setTvBtn`
  writes), and every tooltip, the help page and the tour use those words.
  Only display strings changed: the stored state values stay
  'visible'/'collapsed'/'hidden', because saved layouts depend on them.
* Auto-hide on the present bar wears the `autohide` icon, like the other
  three Auto-hide controls, not the pin icon. The page also has a real pin
  on every card that means something else entirely.
* "GitHub" has a `bic()` icon like the rest of its row, not a raw arrow
  glyph.
* The Tree toolbar calls a cell a "cell" in its tooltips, not a "node".
* The reload buttons use one verb: the three full-screen scan views say
  "Check again", "Check again" and "Look again", and the picture list says
  "Read again" for a job that is not a check.
* Ctrl+F is advertised: a chip on the button and a row in Help.
* The rail's Auto-hide does not wrap to two lines. `#pr-auto` must not be
  pinned to a 34px box, which is right for an icon-only button and wrong
  for one carrying the word "Auto-hide". At 1440x900 it is 163px, one line,
  like the Collapse button beside it.
"""

from __future__ import annotations

from junoview import assets


def test_the_filters_are_described_in_the_words_they_show():
    page = assets.load("html/page.html")
    helpdoc = assets.load("html/help.html")
    app = assets.app_js()
    # the buttons' own vocabulary, unchanged
    assert ("  var CODE_LABEL={visible:'On',collapsed:'Fold',hidden:'Off',"
            in app)
    for text in (page, helpdoc):
        assert "Visible -> Collapsed -> Hidden" not in text
        assert "Visible &rarr; Collapsed &rarr; Hidden" not in text
    assert "Show, fold or hide plots" in page
    assert "<i>On</i> to <i>Fold</i> to <i>Off</i>" in helpdoc
    assert "Visible → " not in app.split("TOUR")[-1]
    # the STORED values are untouched -- saved layouts depend on them
    assert "if(v==='visible'||v==='collapsed'||v==='hidden') return v;" in app


def test_auto_hide_wears_the_auto_hide_icon():
    page = assets.load("html/page.html")
    btn = page.split('id="pb-auto"')[1].split("</button>")[0]
    assert 'data-ic="autohide"' in btn
    assert 'data-ic="pin"' not in btn
    # the other three agree, and always did
    assert page.count('data-ic="autohide"') >= 3


def test_github_uses_the_icon_set_like_its_neighbours():
    app = assets.app_js()
    assert "↗ GitHub" not in app
    assert "act(bic('link')+' GitHub'," in app
    # its neighbours in the same list
    assert "act(bic('history')+' Version history'" in app


def test_the_tree_toolbar_calls_a_cell_a_cell():
    page = assets.load("html/page.html")
    tree = page.split('id="ab-tree"')[1].split('id="ab-size"')[0]
    assert "node" not in tree, tree[:400]
    assert "Open every cell" in tree
    assert "Close every cell to its title" in tree


def test_the_scan_panels_use_one_verb():
    deck = assets.load("html/deck.html")
    assert "Look again" not in deck
    assert "Read again" not in deck
    for door in ("reviewpane-rerun", "preflight-rerun", "stdpane-rerun",
                 "tidypane-rerun", "std-ov-rerun", "tidy-ov-rerun",
                 "pf-ov-rerun"):
        b = deck[deck.index(f'id="{door}"'):]
        assert "Check again" in b[:b.index("</button>")], door


def test_ctrl_f_is_advertised_where_the_others_are():
    app = assets.app_js()
    assert "    if(b) b.dataset.kbd='Ctrl+F';" in app
    helpdoc = assets.load("html/help.html")
    assert "<kbd>Ctrl</kbd>+<kbd>F</kbd>" in helpdoc
    # the binding itself is unchanged -- one handler, one advertisement
    assert "      if(!(e.ctrlKey||e.metaKey)||e.key!=='f') return;" in app


def test_a_worded_rail_button_gets_a_row_of_its_own():
    css = assets.load("css/app.css")
    assert (".pr-foot{margin-top:auto;display:flex;flex-direction:column;"
            "gap:6px;\n  align-items:stretch;}") in css
    # the 34px box that squeezed "Auto-hide" into two lines is gone
    assert ".pr-foot #pr-auto{flex:none;width:34px;" not in css
    page = assets.load("html/page.html")
    foot = page.split('class="pr-foot"')[1].split("</div>")[0]
    for word in ("Tabs on top", "Collapse", "Auto-hide"):
        assert word in foot
    assert foot.count("data-ic=") == 3
