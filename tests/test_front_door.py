"""Three features that stop the editor being a notebook accessory.

Clicking figures or text can enlarge them to full screen, linked images
can be refreshed from their local objects (those that cannot be
refreshed are listed and left as they were), and the default screen
offers something standard like "create new" or open previous.
"""

from __future__ import annotations

from junoview.render.page import render_page

# ------------------------------------------------- tap to enlarge

def test_tapping_an_item_in_playback_can_enlarge_it(out):
    """It reuses the spotlight that Alt+click and Z already open, so there
    is one enlarge and not two."""
    assert "if(pres.tapzoom){" in out
    assert "e.stopPropagation();spotlight(tz);return;}" in out
    assert 'id="pl-tap"' in out


def test_tap_to_enlarge_is_a_setting_not_the_new_default(out):
    """Tap to enlarge conflicts with the standing rule that a plain click
    must still advance, the gesture a talk runs on. So it is off until
    asked for, and even when on it only claims the item itself: the rest
    of the slide still advances.

    Turning it off restores the old behaviour exactly.
    """
    body = out.split("slideEl.addEventListener('click',function(e){")[1]
    body = body.split("\n        });")[0]
    # the guard is on the ITEM, not the slide
    assert "e.target.closest('.an-item')" in body
    # and advance() is still the fall-through for everything else
    assert body.rstrip().endswith("advance();")


def test_the_tap_setting_survives_a_reload_and_an_undo(out):
    """The same three whitelists showNums goes through -- a deck-level
    preference that is not named in all of them dies quietly."""
    assert "if(p.tapzoom) out.tapzoom=1;" in out
    assert "showNums:pres.showNums||0,tapzoom:pres.tapzoom||0," in out
    assert "if(d.tapzoom) pres.tapzoom=1; else delete pres.tapzoom;" in out


# ------------------------------------------ pictures that know their file

def test_a_picture_can_be_re_read_from_the_file_it_came_from(out):
    """The picture itself stays embedded -- a deck has to survive being
    sent to somebody, and a path on your machine means nothing on theirs.

    What is kept beside it is a file handle, which survives a reload, can
    be re-read on demand, and asks permission rather than granting the
    page a filesystem. Handles cannot be JSON, so they go in the same
    IndexedDB store the project handle already uses.
    """
    assert "var FHKEY='imgfile:';" in out
    # takes an optional slide index; undefined is the whole deck
    assert "function linkedImages(only){" in out
    assert "function refreshLinkedImages(list){" in out
    # an address is a source too. It is the only picture in the deck that
    # is re-read on every render, so leaving it out would tell a slide
    # whose only content is a linked picture that it has nothing with a
    # source to re-read.
    assert ("        if(a&&a.k==='image'&&(a.fkey||picState(a)==='link'))\n"
            "          out.push({si:si,ai:ai,a:a});});") in out
    # inserted through showOpenFilePicker, because the <input type=file>
    # can only ever hand back the bytes
    assert ("if(!window.showOpenFilePicker){imgFile.value='';"
            "imgFile.click();return;}") in out
    assert "img.fkey=link.key;img.fname=link.name||'';" in out


def test_a_picture_whose_file_is_gone_is_left_exactly_as_it_was(out):
    """A picture whose file is gone is left exactly as it was.

    Refreshing lists the pictures that could not be refreshed and leaves
    them untouched. Losing a figure because a folder was renamed is worse
    than a stale one, so nothing is written unless the file reads.
    """
    body = out.split("function refreshLinkedImages(list){")[1]
    body = body.split("\n  }")[0]
    assert "lost.push({si:e.si,name:e.a.fname||'a picture'});" in body
    # the only write is inside the success path
    assert "e.a.src=src;ok++;" in body
    assert body.index("if(!h) throw 0;") < body.index("e.a.src=src")
    # ...and the report NAMES them, with the slide they are on
    assert "could not be read and '" in out
    assert "+(r.lost.length===1?'was':'were')+' left exactly as before: '" in out


def test_the_per_picture_refresh_never_shows_when_it_could_only_fail(out):
    """A button offered on a picture that was never linked to a file is a
    button that can only ever report failure."""
    assert "if(xa&&xa.k==='image'&&xa.fkey) anyLinked=true;" in out
    # a path or an address re-reads too
    assert "ir.hidden=!(anyLinked||anyAddr);" in out
    # and it is declared, so the completeness check does not warn
    assert "#fmt-imgrefresh" in out


# ----------------------------------------------------------- front door

def test_the_front_door_offers_a_presentation_not_only_a_notebook():
    """The welcome screen offered only ways of opening a notebook, so a
    presentation was something you could reach only after loading one --
    and by now the editor stands up perfectly well on its own.
    """
    web = render_page([], mode="web")
    assert 'id="welcome-new"' in web
    # it is the Presentations section's own New, in that section's header,
    # ahead of both notebook doors because Presentations is the first
    # section
    assert web.index('id="welcome-new"') < web.index('id="welcome-open"')
    assert 'class="wj-new" id="welcome-new"' in web
    assert 'class="wj-new" id="welcome-open"' in web
    # making a presentation does not need a notebook
    assert 'id="wj-pres"' in web


def test_the_front_door_is_recent_presentations_and_notebooks():
    """The start screen now shows recents rather than a permanent copy
    of the whole presentation library; Open leads to its folders, poster
    and import actions."""
    web = render_page([], mode="web")
    for sid in ("wj-pres", "wj-nb"):
        assert f'id="{sid}"' in web, sid
    assert web.index('id="wj-pres"') < web.index('id="wj-nb"')
    # Recent work can create a deck or folder, and Open reveals the rest;
    # New folder is in Open's library
    for bid in ("welcome-import", "welcome-new", "welcome-open"):
        assert f'class="wj-new" id="{bid}"' in web, bid
    # the card grid it replaces is gone
    assert 'class="welcome-btns"' not in web
    assert 'id="presentation-hub"' in web
    assert 'id="presentation-hub-poster"' in web


def test_the_tagline_leads_with_presenting():
    web = render_page([], mode="web")
    # no tagline; presentations lead, as a column
    assert 'class="welcome-tag"' not in web
    assert web.index('id="wj-pres"') < web.index('id="wj-nb"')
    assert "Filter, view and present your Jupyter notebooks" not in web


def test_a_deck_can_exist_with_no_notebook_behind_it(out):
    """Every tool except the cell frame works on an empty deck, so this is
    a real way in and not a shortcut to a dead end."""
    # Home's New asks the name first (newAskFirst); the editor's own New
    # opens the deck and asks over it
    assert ("window.SemApp.deckNew=function(o){\n"
            "    if(o&&o.askFirst) newAskFirst('deck'); else newPresentation();};"
            ) in out
    assert "APP.deckNew({askFirst:true})" in out
    # refreshChrome already knew a deck owns the window on its own
    assert "var deckOn=!!(APP.deckState&&APP.deckState());" in out


# ---------------------------------------------------------------------------
# public/private naming
# ---------------------------------------------------------------------------

def test_no_name_crosses_a_subpackage_boundary_wearing_an_underscore():
    """A leading underscore means private to its own subpackage.

    Inside `notebook/`, `classify._parse_or_none` used by `parser` is
    private and stays so. A name imported from another subpackage is not
    private, so it must not wear an underscore.

    `semantic_render.py` is exempt and says so in its own comment: it
    mirrors the old flat module's namespace, so it aliases rather than
    renames.
    """
    import ast
    from pathlib import Path

    src = Path(__file__).resolve().parent.parent / "src"
    offenders = []
    for f in sorted(src.rglob("*.py")):
        if "__pycache__" in f.parts or f.name == "semantic_render.py":
            continue
        parts = f.relative_to(src).parts          # junoview/notebook/x.py
        here = parts[1] if len(parts) > 2 else ""   # "" for top-level
        tree = ast.parse(f.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.ImportFrom):
                continue
            # where the name is coming from, as a subpackage or ""
            mod = (node.module or "")
            if node.level >= 2:                     # "from ..x import"
                there = mod.split(".")[0] if mod else ""
                if there not in ("notebook", "render", "server"):
                    there = ""
            else:                                   # "from .x import"
                there = here
            if there == here:
                continue
            for alias in node.names:
                n = alias.name
                if n.startswith("_") and not n.startswith("__"):
                    offenders.append(
                        f"{f.relative_to(src)} imports {n} from "
                        f"{'.' * node.level}{mod}")
    assert not offenders, (
        "these names cross a subpackage boundary with an underscore, "
        "which claims a privacy they do not have -- drop it, or keep "
        "the caller inside the subpackage:\n  "
        + "\n  ".join(offenders))


def test_the_shim_still_answers_to_every_old_name():
    """A rename that broke the compatibility shim would be a break
    dressed up as tidying. The old spellings are aliases now, so they
    are the same objects.
    """
    import warnings

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        import semantic_render as sr

    from junoview.notebook.loader import (
        is_url,
        normalize_nb_url,
        stem_for,
    )
    from junoview.notebook.presentations import as_presentations

    assert sr._is_url is is_url
    assert sr._stem_for is stem_for
    assert sr._normalize_nb_url is normalize_nb_url
    assert sr._as_presentations is as_presentations
