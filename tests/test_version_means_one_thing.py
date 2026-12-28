"""Version means one thing.

A named subset of the deck for a shorter talk is a Custom show, matching
PowerPoint: the Present tab's group, its button, its New button, the Play
menu, the slide menu, every toast and question, and the help page. "Version"
is left for a slide's alternatives and a saved snapshot of the deck, so
"in these versions" no longer sits beside "New version of this slide".
"Cut" is not used because it is the clipboard's word.

Driven: the Present tab shows "Custom show ▾ / Every slide"; New custom
show asks "A new custom show"; the slide menu reads "versions / New
version of this slide" and, lower down, "in these custom shows / ✓ 20-min".
"""

from __future__ import annotations


def test_the_present_tab_says_custom_show(out):
    assert '<span class="rbn-lab">Custom shows</span>' in out
    # the tile in the Custom shows group says "New..."; its full name is its
    # accessible name
    assert 'aria-label="New custom show"' in out
    assert "<span>New</span></button>" in out
    assert 'aria-label="Which custom show to play"' in out
    assert '<span class="rbn-lab">Version</span>' not in out


def test_every_word_about_a_subset_says_custom_show(out):
    for now in ("{fly:'Custom shows',ic:'present',of:['shows'],keep:1}",
                "hd.textContent='Custom shows';",
                "nb.innerHTML=bic('plus')+' <span>New custom show</span>';",
                "askText({title:'New custom show',label:'Name',",
                "toast('Custom show renamed to “'+v+'”');",
                "askText({title:'Name this custom show',value:old,",
                "ok:'Delete custom show',cancel:'Keep custom show',danger:true}",
                "String(name||'').trim()||'Short talk';"):
        assert now in out, now
    for gone in ("'in these versions'", "'which version'",
                 "'A new version of this deck'", "'Short version'"):
        assert gone not in out, gone


def test_the_slide_and_the_snapshot_keep_their_version(out):
    # the user's own words for the other two stay
    assert "'New version of this slide'" in out
    assert '<span class="rbn-lab">Saved versions</span>' in out
