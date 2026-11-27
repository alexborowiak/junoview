"""Find a shape by name.

The Shapes gallery's Show all window takes a search, by a shape's own
name or a word people use ("circle" finds the ellipse), and the shapes
drawn last lead the gallery.
"""
from junoview import assets


def _strip():
    return assets.load("js/deck/55-sections-and-strip.js")


def test_shapes_are_found_by_the_words_people_use():
    js = _strip()
    # the search words are the shape's own, in its row of the table
    table = assets.load("js/deck/13-shapes.js")
    assert "ellipse:['Ellipse','basic','oval circle'" in table
    assert "wedgeRectCallout:['Speech bubble','call'," in table
    assert "b.dataset.find=shpFindWords(id);" in js
    assert "strip.setAttribute('data-find','shapes');" in js


def test_show_all_has_a_search_field():
    js = _strip()
    assert "if(strip.hasAttribute('data-find')){" in js
    assert "findIn.type='search';findIn.className='strip-find';" in js
    assert "function findApply(){" in js
    # every word must match; nothing found says so
    assert "q.split(/\\s+/).every(function(w){" in js
    assert "'No shape called \\u201c'+q+'\\u201d'" in js
    # Enter arms the first shape found, and the ribbon shows them all again
    assert "if(first){e.preventDefault();first.click();}" in js
    assert "if(findIn){findIn.value='';findApply();}" in js


def test_the_shapes_you_drew_last_lead():
    js = _strip()
    assert "function shapeUsed(id){" in js
    assert "localStorage.getItem('jv-recent-shapes')" in js
    # then the shapes people most often reach for
    assert "      rec.forEach(put);\n" in js
    assert "if(!full){SHP_FRONT.forEach(put);return;}" in js
    # recorded as a shape is drawn, not as its tile is picked
    sel = assets.load("js/deck/25-selecting.js")
    assert ("if(kind==='rect'&&typeof shapeUsed==='function')\n"
            "      shapeUsed(pendingShape);") in sel
