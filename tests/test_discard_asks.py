"""The File menu keeps the destructive rows apart, and they ask.

Discard changes and Delete presentation sit at the foot of File under
"Careful -- these lose work". Both ask. Discard must ask even when there is
a saved copy, and in this browser, where Save and the autosave write the
same draft, it must not find no saved copy and offer to delete a deck that
was just saved.
"""
from junoview import assets


def _js():
    return assets.load("js/deck/60-saving-and-export.js")


def _discard():
    js = _js()
    return js.split("menuAction('#mi-discard',function(){")[1].split(
        "\n  });\n")[0]


def test_the_careful_rows_are_last_in_their_own_section():
    html = assets.load("html/deck.html")
    head = html.index("dc-mhead-warn")
    assert head < html.index('id="mi-discard"') < html.index('id="mi-del"')
    # nothing else of File's comes after them
    tail = html[head:].split("</div>")[1]
    assert tail.count('class="dc-mi') == 2


def test_discard_always_asks_and_says_what_it_goes_back_to():
    body = _discard()
    # nothing changed: nothing to ask
    assert "if(saveKind==='manual'||(source==='saved'&&!sp)){" in body
    # (an autosave in this browser is no Save: the last one made by hand is
    # what it is compared with)
    assert "if(sameDeck(JSON.stringify(Object.assign({},then,{name:nm})),pres)" \
        in body
    assert body.count("'Nothing to discard'") == 2
    # a file, this browser, a saved copy, no copy -- four questions
    assert body.count("askYes({") == 4
    assert body.count("ok:'Discard changes',cancel:'Keep editing'") == 3
    # the old unconditional discardNow(nm) at the end is gone
    assert not body.rstrip().endswith("discardNow(nm);")


def test_a_browser_save_names_the_version_discard_goes_back_to():
    js = _js()
    assert "deckMetaSet(snapNm,{savedSnap:e.id});" in js
    body = _discard()
    assert ("var sp=saveTarget==='browser'?deckMeta(nm).savedSnap:null;"
            in body)
    # through the history's own restore, so Ctrl+Z brings it back
    assert "histRestoreDeck(then,sp);" in body
    assert "Ctrl+Z brings the changes back" in body


def test_delete_still_asks():
    js = _js()
    assert ("askDeleteDeck(nm,function(){deletePresByName(nm);});") in js
