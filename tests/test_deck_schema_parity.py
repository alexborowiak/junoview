"""Deck schema parity: every key deck.js normPres keeps, Python keeps too.

`as_presentations` rebuilds each deck field by field, so a key it does not
name silently dies on the next project save. Instead of pinning a
hand-written key list that would itself go stale, this test extracts the
kept keys from normPres itself (the `out.KEY=` / `out[k]=` assignments in
deck.js), runs a deck carrying all of them through `as_presentations`, and
demands every one survives.

One-sided keys, excluded on purpose because the extraction runs in the
JS -> Python direction only:

* ``emb`` -- normPres absorbs embedded snapshots into the session store
  instead of writing ``out.emb``; Python keeps the key (see the comment in
  presentations.py: decks must stay self-contained).
* ``filters`` on custom views -- Python tolerates it, normPres never
  writes it back: dead-defensive tolerance, not drift.
"""

from __future__ import annotations

import re

from junoview import assets
from junoview.notebook.deck_schema import DECK_KEYS, SLIDE_KEYS
from junoview.notebook.presentations import as_presentations

# ---------------------------------------------------------------------------
# extraction: the body of normPres, and the keys it copies onto `out` / `o`
# ---------------------------------------------------------------------------


def _norm_pres_body() -> str:
    """The text of normPres in deck.js.

    The function sits at two-space indentation inside the deck IIFE and
    ends before the next function at the same level (registerShell); its
    own nested helpers (`function ns`) are indented deeper, so they do
    not end the slice early.
    """
    js = assets.deck_js()
    start = js.index("function normPres(")
    nxt = re.compile(r"\n  function [A-Za-z_$]").search(js, start)
    assert nxt, "could not find the function following normPres"
    return js[start:nxt.start()]


def _kept_deck_keys(body: str) -> set[str]:
    """Deck-level keys normPres writes: `out.KEY=` plus the
    `['wmark','head','foot','styles'].forEach(... out[k]= ...)` loop."""
    keys = set(re.findall(r"\bout\.([A-Za-z_$][\w$]*)\s*=", body))
    lit_foreach = re.compile(
        r"\[((?:'[\w$]+'\s*,\s*)*'[\w$]+')\]\s*\.forEach\(function\((\w+)\)")
    for m in lit_foreach.finditer(body):
        var = m.group(2)
        # only count the loop if it actually assigns out[<var>] close by
        if re.search(r"\bout\[" + re.escape(var) + r"\]\s*=",
                     body[m.end():m.end() + 300]):
            keys |= set(re.findall(r"'([\w$]+)'", m.group(1)))
    return keys


def _kept_slide_keys(body: str) -> set[str]:
    """Slide-level keys normPres writes inside the slides .map(): `o.KEY=`."""
    start = body.index(".map(function(s){")
    end = body.index("return o;", start)
    return set(re.findall(r"\bo\.([A-Za-z_$][\w$]*)\s*=", body[start:end]))


# ---------------------------------------------------------------------------
# sentinels: a value per key that both normalisers regard as worth keeping
# (truthy, correctly typed, non-empty). A key extracted from deck.js with
# no sentinel here fails loudly: add the sentinel and the Python carry.
# ---------------------------------------------------------------------------

DECK_SENTINELS = {
    "folder": "Talks/2026",
    "page": "a4",
    "pageBg": "#ffffff",
    "showNums": 1,
    "tapzoom": 1,
    # the code trail under the slide, switched off from the Present menu. A
    # deck key like any other, and one the field-by-field Python rebuild
    # would shed without this.
    "hideTrace": 1,
    "cbIso": 1,
    "cbLive": 1,
    "cbShowRun": 1,
    "cbBtnOff": 1,
    "cbBtnOut": 1,
    # the data folder's name and link id, never its files
    "cbDir": {"id": "dir:abc", "name": "sales"},
    # the presentation's scripts, a file each, never their output
    "scripts": [{"id": "sc1", "name": "helpers.py",
                 "text": "def f():\n    return 1\n", "init": 1}],
    "cropMarks": 1,
    "talkMins": 25,
    "auto": {"on": 1, "s": 8, "b": 2.5},
    # a talk's own slides named apart from the talk
    "ownName": "sea-ice",
    # a logbook or a starboard: its running text, margins, starting point,
    # and the documents grouped with it
    "kind": "logbook",
    "flow": {"k": "text", "text": "Hello", "html": "<p data-st=\"h1\">Hello</p>"},
    "lbm": {"t": 25.4, "r": 25.4, "b": 25.4, "l": 25.4},
    "flows": {"s1": {"k": "text", "text": "Chapter two"}},
    "lbfn": {"n1": {"t": "A note"}},
    "lbtrack": 1,
    "lbhn": 1,
    "lbfont": {"t": "georgia", "h": "arial"},
    # its page numbers, i, ii and from a number, by section
    "lbpn": {"": {"f": "i"}, "s1": {"s": 1}},
    # a section's own paper, margins, columns and first page
    "lbsp": {"s1": {"pg": "a4l", "m": {"t": 12.7, "r": 12.7, "b": 12.7,
                                       "l": 12.7}, "cols": 2, "fp": 1}},
    "lbeo": 1,
    "lbhy": 1, "lblang": "en-GB",
    "lbln": {"m": "page", "n": 5},
    # what Proofread has been told to ignore
    "lbok": ["abbr:never:ENSO"],
    # what its word count leaves out, and its limit
    "lbwc": {"n": 3000, "off": ["references"], "no": ["cite"],
             "lim": {"abstract": 250}},
    # its named values
    "vals": [{"n": "n_ships", "v": "42"}],
    "lbver": {"v1": {"on": 1, "v": [{"name": "Version 1", "html": "<p>A</p>"},
                                    {"name": "Version 2", "html": "<p>B</p>"}]}},
    "sbv": {"x": -20, "y": 10, "w": 140},
    "sbl": {"grid": "dots", "gs": 2, "go": 40, "gc": "@accent", "ge": 1,
            "sz": "l", "sc": "#ff0000", "sp": "tl", "sv": 1},
    "group": ["Field notes"],
    # presenting: the way into each presentation in it
    "xfer": {"tr": "fade", "card": 1},
    # each presentation's name on its slides, and its numbers
    "pzMark": {"at": "bl", "renum": 1},
    "notes": "whole-talk notes",
    "pad": [{"t": "scratch"}],
    "types": [{"id": "quote", "name": "Quote"}],
    # the slide layouts a deck designed: a list like "types", and lost the
    # same way if the Python rebuild does not carry it
    "layouts": [{"id": "my1", "label": "Panel over notes",
                 "items": [{"k": "cell", "x": 6, "y": 20,
                            "w": 44, "h": 50}]}],
    "sections": {"s1": {"name": "Introduction"}},
    "masters": {"m1": {"name": "Branded", "bg": "#112233"}},
    "wmark": {"text": "DRAFT"},
    "head": {"text": "left header"},
    "foot": {"text": "right footer"},
    "styles": {"h1": {"size": 44}},
    # the page's type scale a poster template seeds, read under the styles
    # and lost the same way without the Python side
    "scale": {"title": 3.1, "body": 1.35},
    "tokens": {"c": {"accent": "#39a9c0"}, "rad": 8},
    # the deck's word and paragraph styles (Term, Heading 1...)
    "tstyles": {"term": {"color": "@warm"}, "h1": {"font": "serif"}},
    # (with the switches a set shares, which ride inside it)
    "components": {"c1": {"name": "FigureCaption", "w": 30, "h": 10,
                          "items": [], "links": ["text", "fill"]}},
    "cuts": {"k1": {"name": "20-min"}},
    # the lines and boxes drawn on a poster. An editing aid that is never
    # ink, but it is the author's work and belongs to the deck, so it has to
    # survive the rebuild like any other deck key.
    "guides": {"x": [25], "y": [50], "b": [[10, 10, 30, 20]]},
    # which figures are live links instead of the deck's kept copy. Keyed by
    # ref; absence means kept.
    "live": {"demo::clim": 1},
    # the deck's own bibliography and how it cites. A citation resolves
    # against `bib` at paint time, so losing the key on a save would turn
    # every reference in the deck into "?key".
    "bib": {"smith2020": {"type": "article", "author": "Smith, J.",
                          "year": "2020", "title": "On blocking"}},
    "cite": {"style": "ay", "foot": 1},
    # the copies a deck carries of the global references it cites
    "bibg": {"doe2019": {"type": "book", "author": "Doe, A.",
                         "year": "2019", "title": "Ice"}},
    # which type a layout slot actually gets, so a variation that was chosen
    # survives into the next new slide
    "slot": {"h1": "t7"},
    # the animation rule New slide gives the slides it makes
    "animRule": {"k": {"text": {"fx": "fade", "st": "click"}}, "nw": 1},
    # how its equations are numbered
    "eqno": {"s": "l", "by": "sec", "br": "sq"},
    # the ink kept of its lectures
    "lecs": [{"id": "l1", "at": 1795600000000, "name": "Week 3",
              "seen": ["s0", "s1"],
              "b": [{"sid": "s1", "n": 1, "k": 2, "ink": [
                  {"t": "pen", "c": "#ff3b30", "sw": 4,
                   "pts": [[10.5, 20], [30, 40.25]]}]}],
              "sl": {"s1": {"layout": "full", "panes": [None],
                            "sid": "s1"}}}],
    # the brand kit it uses, whole
    "kit": {"id": "bk1", "name": "University", "v": 2,
            "colours": [{"k": "accent", "name": "Red", "c": "#aa0000"}],
            "fonts": [{"r": "title", "name": "Inter", "fb": ["Arial"]}],
            "styles": {"h1": {"size": 5, "font": "*title"}}},
    # the collection the deck was made from; without it every box's link
    # (a.ci) points at nothing after a project save
    "col": {"name": "my collection", "under": "notes", "sig": "1a.2b",
            "known": ["c1", "c2"]},
}

SLIDE_SENTINELS = {
    "lay": "title-figure",
    "label": "poster v2",
    # the names a \ref finds the slide by
    "lbl": "slide:intro slide:old",
    "page": "a1l",
    "sec": "s1",
    # the part this slide was copied from
    "lk": "s1",
    # the collection box it shows, and the speaker notes it last took from
    # its collection (a hash)
    "ci": "c1abc",
    "cs": "9z.1c",
    # ...and the parts of its box it was given
    "cp": "tb",
    "bg": "#123456",
    # a picture or a pattern over it
    "bgp": {"k": "pat", "p": "wdUpDiag", "f": "@accent", "b": "#ffffff"},
    "notes": "speaker notes",
    "goal": 3,
    "border": {"w": 2},
    "grpmeta": {"g": [1, 2]},
    "opt": 1,
    "hide": 1,
    # made for the rest of a references box
    "bibAuto": 1,
    # the version group: the first of a run is the main
    "alt": "v1",
    "cuts": ["k1"],
    "trans": "move",
    "tdur": 1.5,
    "adv": 4.5,
    "advb": 2,
    "advc": 1,
    "sid": "sab12cd",
    "rord": ["oid2", "oid1"],
    "mast": "m1",
    "annots": [{"k": "text", "x": 1, "y": 1}],
    # the slide's recorded narration
    "narr": {"vkey": "med:abc", "dur": 12.5},
    # the review comments pinned to the slide
    "comments": [{"id": "c1", "text": "Cite this?", "t": 1}],
    "hidden": ["demo::clim"],
    "title": "The headline",
    "sub": "The subtitle",
    "tprops": {"size": 44},
    "sprops": {"size": 20},
}

# both sides rewrite the slide skeleton rather than copy it (normPres
# converts legacy pane layouts to cell frames and empties `panes`), so
# survival-of-the-key is not the contract for these two
_STRUCTURAL_SLIDE_KEYS = {"layout", "panes"}
# kept by both sides only when the slide is a title slide
_TITLE_ONLY_KEYS = {"title", "sub", "tprops", "sprops"}


def test_deck_level_keys_normpres_keeps_survive_the_python_rebuild():
    body = _norm_pres_body()
    kept = _kept_deck_keys(body)
    # extraction sanity: a plain assignment, the truthy flag this test was
    # written for, and one key from the forEach loop must all be found --
    # if deck.js is restyled and the regexes go blind, fail here, not by
    # quietly asserting nothing
    assert {"folder", "tapzoom", "styles"} <= kept, (
        f"normPres key extraction looks broken; got {sorted(kept)}")
    unknown = kept - set(DECK_SENTINELS)
    assert not unknown, (
        f"normPres now keeps deck key(s) {sorted(unknown)} this test has no "
        "sentinel for. Add a sentinel above AND carry the key in "
        "as_presentations (presentations.py), or the key will silently "
        "die on every project save.")
    deck = {"name": "parity", "slides": [], **DECK_SENTINELS}
    out = as_presentations([deck])
    assert len(out) == 1
    entry = out[0]
    dropped = sorted(k for k in kept if k not in entry)
    assert not dropped, (
        f"as_presentations dropped deck-level key(s) {dropped} that "
        "deck.js normPres preserves -- the sixth instance of the "
        "field-by-field rebuild shedding a saved setting.")
    # the flags share normPres's truthy -> 1 storage form
    assert entry["showNums"] == 1 and entry["tapzoom"] == 1 \
        and entry["cropMarks"] == 1


def test_slide_level_keys_normpres_keeps_survive_the_python_rebuild():
    body = _norm_pres_body()
    kept = _kept_slide_keys(body) - _STRUCTURAL_SLIDE_KEYS
    assert {"label", "notes", "tprops"} <= kept, (
        f"normPres slide-key extraction looks broken; got {sorted(kept)}")
    unknown = kept - set(SLIDE_SENTINELS)
    assert not unknown, (
        f"normPres now keeps slide key(s) {sorted(unknown)} this test has "
        "no sentinel for. Add a sentinel above AND carry the key in the "
        "slide rebuild in as_presentations (presentations.py).")
    title_slide = {"layout": "title", "panes": [], **SLIDE_SENTINELS}
    blank_slide = {"layout": "blank", "panes": [],
                   **{k: v for k, v in SLIDE_SENTINELS.items()
                      if k not in _TITLE_ONLY_KEYS}}
    out = as_presentations(
        [{"name": "parity", "slides": [title_slide, blank_slide]}])
    slides = out[0]["slides"]
    assert len(slides) == 2
    dropped = sorted(
        k for k in kept
        if k not in slides[0 if k in _TITLE_ONLY_KEYS else 1])
    assert not dropped, (
        f"as_presentations dropped slide-level key(s) {dropped} that "
        "deck.js normPres preserves.")


def test_the_written_format_names_every_key_the_loader_keeps():
    """A key of the app's own that DECK-FORMAT.md and `validate_deck` do not
    know is one the validator calls unknown in a file the app has saved."""
    body = _norm_pres_body()
    deck = (_kept_deck_keys(body) | set(DECK_SENTINELS)) - set(DECK_KEYS)
    assert not deck, f"add {sorted(deck)} to DECK_KEYS and DECK-FORMAT.md"
    slide = (_kept_slide_keys(body) | set(SLIDE_SENTINELS)) - set(SLIDE_KEYS)
    assert not slide, f"add {sorted(slide)} to SLIDE_KEYS and DECK-FORMAT.md"


def test_the_loader_keeps_every_slide_key_of_the_written_format():
    """...and one it does not keep is lost the next time the file is
    opened, whatever the server saved."""
    kept = _kept_slide_keys(_norm_pres_body())
    lost = set(SLIDE_KEYS) - kept
    assert not lost, f"normPres drops {sorted(lost)} when a file is opened"


def _function(name: str) -> str:
    js = assets.deck_js()
    start = js.index(f"  function {name}(")
    end = re.compile(r"\n  function [A-Za-z_$]").search(js, start)
    assert end, name
    return js[start:end.start()]


def test_undo_reaches_every_setting_a_file_keeps():
    """A setting that is no part of an undo step makes none when it is
    changed, and Ctrl+Z then takes back whatever was done before it."""
    # what is no edit of the open file: the folder it is in, the documents
    # it was once grouped with (read once, as it is opened) and the copies
    # of the global references, which follow the words that cite them
    not_edits = {"folder", "group", "bibg"}
    kept = _kept_deck_keys(_norm_pres_body())
    step, back = _function("histState"), _function("histRestore")
    out = {k for k in kept if not re.search(rf"\b{re.escape(k)}:", step)}
    assert out == not_edits, f"no part of an undo step: {sorted(out)}"
    lost = {k for k in kept - out
            if not re.search(rf"\b{re.escape(k)}\b", back)}
    assert not lost, f"in the step and not put back: {sorted(lost)}"
