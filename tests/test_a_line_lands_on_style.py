"""A click on an object opens the Object tab.

Whatever was clicked (a line, a shape, words or a table), a click opens
Object (code has its own tab). When Style is already the active tab,
another click stays on Style.
"""

from __future__ import annotations


def test_a_click_opens_object(out):
    assert "      selTab:'object',fromMarkup:true,family:'default'," in out
    assert "strokeSel" not in out
    # first on the row, in the markup and in the list both
    from junoview import assets
    html = assets.deck_html()
    assert html.index('id="rbn-tab-object"') < html.index('id="rbn-tab-style"')
    assert "    'present','code','object','style'];" in out
    # on Style, Style stays
    assert ("    var ctxNow=(activeTab()==='style'||activeTab()==='object');"
            in out)
    # ...and the tab follows a NEW selection only: a re-render of the same
    # selection (a colour hover's preview, any fmtApply) must not yank the
    # ribbon back to the tab it would have chosen
    assert "    var freshSel=(selSig!==fmtSelSig);" in out
    assert ("    var wantTab=(freshSel&&activeTab()!==selT&&tool==='select'"
            "&&!justDrew") in out


def test_the_line_window_really_is_on_style(out):
    from junoview import assets
    html = assets.deck_html()
    # the group the line lands on is the one that holds its controls
    i = html.index('class="rbn-grp rbn-linegrp" data-tab="style"')
    # six controls on the row, not one window
    j = html.index('id="fmt-stylewrap"')
    assert i < j < html.index('id="fmt-bendwrap"')
    # and a shape's stroke section is on the same window
    assert "'#fmt-stylewrap':'arrow rect draw shaped'" in out
