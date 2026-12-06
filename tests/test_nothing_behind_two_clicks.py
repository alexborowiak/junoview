"""Nothing that matters sits behind two clicks.

The Animation tab's second copy is gone from the Object tab, so controls such
as the text size are always visible. Object history and Object info come
first. Insert is split into Images and Text. What the controls do was driven
in a browser at 1500px; these tests pin where they live.
"""

from __future__ import annotations

import re

from junoview import assets


def _row(html: str, label: str) -> str:
    fmt = html.index('<span class="et-fmt" id="et-fmt" hidden>')
    lab = html.index('<span class="rbn-lab">' + label + "</span>", fmt)
    return html[html.rfind('<span class="rbn-row">', fmt, lab):lab]


def test_the_typeface_the_size_and_the_spacing_are_on_the_row(out):
    """Three controls that were one click into a window each. The size is
    one segmented cell: the number, its unit and the two steppers are one
    decision, so they can never land in different columns."""
    html = assets.deck_html()
    row = _row(html, "Text &amp; colour")
    for cid in ("fmt-font", "fmt-sizecell", "fmt-szwrap", "fmt-size",
                "fmt-smaller", "fmt-bigger"):
        assert f'id="{cid}"' in row, cid
    # spacing is how the block is set, so it sits in Paragraph
    para = _row(html, "Paragraph")
    for cid in ("fmt-lhwrap", "fmt-lh-btn"):
        assert f'id="{cid}"' in para, cid
    assert 'class="rbn-cell rbn-seg" id="fmt-sizecell"' in row
    # the Font window and its door are gone, not merely emptied
    for gone in ('id="fmt-fontwrap"', 'id="fmt-font-btn"', 'id="fmt-font-menu"'):
        assert gone not in out, gone
    # strikethrough is the fourth segment of B I U, not a window's "more" row
    style = row[row.index('id="tx-run-style"'):row.index('id="fmt-txcolwrap"')]
    assert 'id="fmt-strike"' in style
    assert "<s>S</s> Strikethrough</button>" not in out
    # spacing keeps its menu and its id; only the door is new
    assert 'class="sh-menu opt-panel lh-menu" id="fmt-lh-menu"' in out
    assert "if(id==='fmt-lh-menu') return buildSpacingRows;" in out


def test_a_window_that_fills_on_open_is_not_empty(out):
    """syncOptDoors hides a button whose window has nothing live in it. The
    Paragraph window's rows are built when it opens, so the spacing section
    must stay inside it: otherwise the Paragraph button vanishes for every
    text box."""
    assert "if(panel.dataset.built) return;" in out
    html = assets.deck_html()
    # the Corrections window's sliders are built when it opens
    for mid in ("fmt-para-menu", "fmt-lh-menu", "fmt-pic-menu"):
        i = html.index(f'id="{mid}"')
        assert 'data-built="1"' in html[i:i + 160], mid


def test_the_deck_s_six_colours_are_on_the_row(out):
    """Two runs, text and box. They hold the colours you last used, padded
    out with the deck's six tokens so the row is never empty."""
    # the colour buttons and their swatches are in Font, since a colour is
    # how the letters look; the box's run is with Box style in Box & shadow
    for lab, cid in (("Text &amp; colour", "fmt-txquick"),
                     ("Box &amp; shadow", "fmt-bgquick")):
        row = _row(assets.deck_html(), lab)
        assert f'class="rbn-cell rbn-seg qk-cell" id="{cid}"' in row, cid
    assert "function quickSwatchBoot(){" in out
    assert "  quickSwatchBoot();" in out
    assert "b.dataset.c=ref;" in out and "      var row=quickRow();" in out
    assert "if(h.target==='text') applyTextColor(ref);" in out
    assert "      else applyFillColor(ref);" in out
    # they preview on hover through the same machinery the picker uses
    assert "pvColour(h.target,ref);" in out
    # ...and both doors stay, for every other colour
    assert 'id="fmt-txcol-btn"' in out and 'id="fmt-fillcol-btn"' in out
    assert ".qk-sw{width:15px;height:15px;border-radius:50%;" in out
    assert ".deck.erc3 .qk-cell>.qk-sw:nth-child(n+5){display:none;}" in out
    assert ".deck.erc3 #fmt-txquick" not in out


def test_the_colour_picker_is_a_pad_not_a_letter_t(out):
    """It was swept in with the drawn line-style menu, whose rule stacks
    its rows in a column. With the deck-colour row across the top and
    every preset chip in a column beneath it, the popup was literally
    T-shaped."""
    assert ".sh-menu.style-menu{display:flex;flex-direction:column;" in out
    assert ".sh-menu.style-menu,.sh-menu.sw-menu{" not in out
    assert (".sh-menu.sw-menu{display:flex;flex-wrap:wrap;align-items:center;\n"
            "  gap:7px;width:198px;padding:10px 11px;}") in out
    assert (".sw-menu>.sw-tokrow,.sw-menu>.sw-recrow,\n"
            ".sw-menu>.sw-tokshades{flex:0 0 100%;}") in out
    # the headings inside it are visible again, and hidden still hides
    assert ".sw-menu .fmt-lab{display:block;flex:0 0 100%;" in out
    assert ".sw-menu [hidden]{display:none!important;}" in out


def test_history_is_a_button_not_a_menu_in_a_pane(out):
    """The per-object history is a button on the Object tab, opening the
    full-screen view the other reviews use, and the Layers pane's Actions
    popover and the canvas right-click keep working."""
    # it has a section of its own, because in Arrange it read as a fifth way
    # to move something
    row = _row(assets.deck_html(), "Info")   # beside Object info
    assert 'id="fmt-hist"' in row
    assert 'id="fmt-hist"' not in _row(assets.deck_html(), "Arrange")
    assert "show('#fmt-hist',false);" in out
    assert 'class="img-ov" id="oh-ov"' in out
    for cid in ("oh-ov-t", "oh-ov-sub", "oh-ov-close", "oh-ov-body"):
        assert f'id="{cid}"' in out, cid
    # one renderer, two hosts
    assert "function renderObjHistInto(list,head,ttl){" in out
    assert ("    renderObjHistInto($('#objhist-list'),$('#objhist-count'),\n"
            "      $('#objhist-t'));") in out
    assert ("    renderObjHistInto($('#oh-ov-body'),$('#oh-ov-sub'),"
            "$('#oh-ov-t'));") in out
    assert "function ohOverviewBoot(){" in out
    assert "  ohOverviewBoot();" in out
    # the door sets the object itself, so it does not depend on the pane
    assert "      ensureOids(s);\n      ohOid=a.oid;" in out
    # an edit redraws whichever of the two is open
    assert "    if(!quiet&&ohv&&!ohv.hidden) renderObjHistOverview();" in out
    assert ".oh-list{display:grid;" in out


def test_insert_is_images_and_text(out):
    """One tab held four galleries and eleven doors. Images keeps the
    figures, shapes and lines; Text gets the boxes, the table and the two
    notations -- and the room to show one tile per kind of box again."""
    html = assets.deck_html()
    assert 'id="rbn-tab-images" role="tab" data-tab="images"' in html
    assert 'id="rbn-tab-text" role="tab" data-tab="text"' in html
    assert 'id="rbn-tab-insert"' not in html
    # a talk of several presentations has a tab
    assert ("var TABS=['home','images','text','design','folder','animation',"
            "'view',\n    'present','code','object','style'];") in out
    # a browser that remembers the old tab lands on the half with the
    # galleries rather than on Home
    assert "      if(t==='insert') t='images';" in out
    assert ("      tabs:[{id:'home',label:'Home'},{id:'images',label:'Objects'},\n"
            "            {id:'text',label:'Text'},") in out

    def group(label):
        i = html.index(f">{label}</span>")
        return html[html.rindex('<span class="rbn-grp', 0, i):i]

    for cid in ("et-image", "et-flip"):
        assert f'id="{cid}"' in group("Pictures"), cid
    assert 'id="et-cell"' in group("Notebooks and notes")
    for cid in ("tx-strip", "et-table", "dc-maths", "dc-md"):
        assert f'id="{cid}"' in group("Write"), cid
    # Text types and its three other ways to write are full-height tiles,
    # the same visual language as Animation, not two rows of tiny pills.
    for cid in ("dc-maths", "dc-md"):
        assert f'class="fx-tile big-tile rbn-tall" id="{cid}"' in html
    assert 'class="fx-tile big-tile rbn-tall et" id="et-table"' in html
    assert (".strip-frame>.fx-strip.tx-strip{flex-wrap:nowrap;align-content:initial;\n"
            "  overflow-x:hidden;overflow-y:hidden;}") in out
    # a text tile is its name's width, never narrower than the tile
    assert (".strip-frame .tx-strip .fx-tile{height:var(--rbn-tile-h);\n"
            "  flex:0 0 auto;width:min-content;min-width:var(--rbn-tile-w);") in out
    assert ".tx-tile-n{display:block;line-height:1.1;font-family:var(--sans);\n" \
        "  white-space:nowrap;}" in out
    assert "var horizontal=strip.classList.contains('tx-strip');" in out
    for cid in ("dc-line", "et-arrow", "dc-draw"):
        assert f'id="{cid}"' in group("Draw"), cid
    # the Drawing group follows whichever half armed the tool
    assert 'class="rbn-grp rbn-cancel" data-tab="images"' in html
    assert "    var cg=$('.rbn-grp.rbn-cancel',$('#edit-tools')||deckEl);" in out
    assert "if(at==='images'||at==='text') cg.setAttribute('data-tab',at);" in out


def test_a_text_box_can_be_inserted_by_kind_again(out):
    """Text is its own tab, with a tile per named type, in a frame with the
    same arrows every other gallery has."""
    assert 'class="rbn-tall strip-frame" id="tx-strip-frame"' in out
    assert 'class="fx-strip tx-strip" id="tx-strip"' in out
    assert ("      var rows=[['','Text box',null]];\n"
            "      styleOrder().forEach(function(id){\n"
            "        rows.push([id,styleDef(id).label,styleDef(id)]);});") in out
    # the tile arms the tool for that kind, and textBorn honours it
    assert "          pendingStyle=r[0];\n          setTool('text');" in out
    assert ("applyStyleTo(a,pendingStyle&&styleDef(pendingStyle)"
            "?pendingStyle:'body');") in out
    # a type of your own still gets a tile
    assert "if(typeof txStripSync==='function') txStripSync(true);" in out


def test_the_qr_code_feature_is_gone_whole(out):
    """Door, handler, ~240-line encoder, icon and every catalogue mention.
    A capability with no door is dead code that looks alive, so it went
    together rather than leaving the generator stranded."""
    for gone in ('id="dc-qr"', "QR code</button>", "var QR_M_TAB=",
                 "function qrMatrix", "function qrSvgData",
                 "window.SemDeckQr", "'dc-qr'", 'data-ic="qr"'):
        assert gone not in out, gone


def test_the_contextual_tabs_keep_all_of_their_groups(out):
    """Losing Animation must not take any contextual format group."""
    # nine, since Clones share
    assert len(re.findall(
        r'class="rbn-grp[^\"]*" data-tab="object"', out
    )) == 11  # includes Shape; a flip book's pages and its Insert
    assert len(re.findall(
        r'class="rbn-grp[^\"]*" data-tab="style"', out
    )) == 6   # Text style; a code box's size and box left
    #           for Code > Style; Appearance;
    #           Picture's Crop, Corrections and zooms
    assert 'class="rbn-grp rbn-tbl" data-tab="object"' in out
    html = assets.deck_html()
    for lab in ("Arrange", "Info", "Size &amp; position", "Source",
                "Picture",
                "Box &amp; shadow", "Text style", "Reuse", "Table",
                "Text &amp; colour", "Paragraph",
                "Line &amp; shape"):
        assert f'<span class="rbn-lab">{lab}</span>' in html, lab
    assert '<span class="rbn-lab">Colour</span>' not in html
    # every id the two rows name is still exactly one control
    for lab in ("Text &amp; colour", "Paragraph"):
        ids = re.findall(r'\bid="([a-z0-9-]+)"', _row(html, lab))
        assert len(ids) == len(set(ids)), (lab, ids)
