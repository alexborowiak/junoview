"""The deck format, written down, and a ``validate()`` that reports.

:mod:`junoview.notebook.presentations` is the de-facto schema: it rebuilds
a deck field by field and is the reason a deck saved months ago still
opens. But it *coerces*. An unknown key is dropped without a word, a
malformed slide is skipped, a bad annotation is filtered out. That is
right for loading (a deck that half-parses is better than a traceback in
front of an audience) and wrong for finding out what is actually in a
file.

So this module is the other half, and the two are deliberately different
in kind:

* ``as_presentations`` **coerces and never complains**. Loading.
* ``validate_deck`` **complains and never changes anything**. Checking.

Neither raises. A validator that threw on the first problem would tell
you one thing about a file with nine.

The tables below are the schema. ``DECK_KEYS``, ``SLIDE_KEYS`` and
``ANNOT_KINDS`` name every field with a sentence about what it is, and
DECK-FORMAT.md is prose over the same list;
``tests/test_deck_schema.py`` checks the two agree.
"""

from __future__ import annotations

import copy
from typing import Any, NamedTuple, TypeGuard

from .deck_pack import is_packed, unpack

__all__ = ["Problem", "validate_deck", "DECK_KEYS", "SLIDE_KEYS",
           "ANNOT_KINDS", "ANNOT_COMMON", "LAYOUTS"]


class Problem(NamedTuple):
    """One thing wrong, and where.

    ``path`` reads like the JSON it came from ("slides[3].annots[1].k") so
    a report can be pasted straight into a bug. ``level`` separates "this
    will not load as you expect" from "this is unusual but survivable" —
    a deck full of warnings is still a deck.
    """

    path: str
    level: str          # "error" | "warn"
    message: str


# --------------------------------------------------------------------------
# the schema itself: every key, and one sentence on what it is
# --------------------------------------------------------------------------

#: Deck-level keys. The value is a (type, prose) pair; the type is what
#: ``isinstance`` is given, and the prose is what DECK-FORMAT.md says.
DECK_KEYS: dict[str, tuple[type | tuple[type, ...], str]] = {
    "name": (str, "What the deck is called."),
    "slides": (list, "The slides, in order. The order IS the story."),
    "kind": (str, 'Absent for a deck; "view" for a saved filtered view of '
                  'one notebook; "collection" for a collection -- cells '
                  "from any notebook and notes of your own; "
                  '"logbook" for a document of running text laid over '
                  "its pages, the way a word processor's is; "
                  '"starboard" for an endless board, one slide whose '
                  "objects may sit anywhere around its frame; "
                  '"notes" for a notes page, whose notes are `cards` '
                  "."),
    "cards": (list, "A notes page's notes, in your order: {id, "
                    "title, text, html} -- words exactly as a text box "
                    "keeps them; a code line (data-st=\"pre\") may say "
                    "data-cb, its block's language and colours as a code "
                    "box's ids and 1 for line numbers, 'python,monokai,1' "
                    "-- or {id, title, items: [{id, t, c, l, h}]} "
                    "for a checklist (c 1 ticked, l 1 under the item "
                    "above, h its words with its links to notes as "
                    "<a data-jn=\"ID\">, when it holds one; a "
                    "link may say data-hd, the label of the heading it goes "
                    "to, and data-as, the other name it was made with; "
                    "a line <a data-nq=\"QUERY\">Notes list</a> is a "
                    "list of the notes QUERY picks, its fields t, l, p, v, "
                    "d1, d2, q, s, r, w, c and pg); and, "
                    "as a note has them, `th` (its title's words with a "
                    "look of their own: bold, italic, a colour, a "
                    "highlight, a face or a size, as a text box's rich "
                    "words; kept only while its words are `title`'s, "
                    "which stays the plain title), `pics` [{id, src, "
                    "w, h}], `color`, `labels`, `pin`, `arch`, `span` "
                    "(1.5 to 6, in halves: how many columns wide it is on "
                    "the page) and "
                    "`ht` (its height in px, 60 to 1600; absent: as tall as "
                    "its words), `bin` (when "
                    "it was put in the bin, ms), `due` ('2026-11-30' or "
                    "'2026-11-30T09:00'), `told` (when its reminder was "
                    "last given, ms), `day` (a daily note's day, "
                    "'2026-11-26'), `type` and `props` (the id of "
                    "its type in `ntypes`, and its properties' values by "
                    "property id: words, a number, 1 for a tick, or the "
                    "ids of the notes it links to), `tpl` and "
                    "`tday` (a template's name, and 1 on the daily notes' "
                    "template: a note with `tpl` is a template, shown only "
                    "under Templates), `aliases` (its other names, "
                    "words, twenty at the most), `fields` (fields "
                    "of its own, as a type's `props` are, their values in "
                    "`props` too) and `fold` (1: its heading only on a "
                    "board), `num` (a note of a type, its number "
                    "among its type's notes, TASK-12), `made` and `at` "
                    "(when it "
                    "was made and last changed, ms)."),
    "labels": (list, "A notes page's labels, by name."),
    "nboard": (dict, "A notes page's board columns' own: {the "
                     "columns' key ('f:<type>:<field>', 'color' or "
                     "'type'): {a column's value: {max, fold, by, old}}}; "
                     "`max` how many notes it should hold, `fold` 1 folded "
                     "to its name, `by` its own order (edited, made, title "
                     "or p:<field>), `old` 1 its notes not changed for two "
                     "weeks put away."),
    "nviews": (list, "A notes page's saved views: [{id, name, "
                     "view, sort, group, board, rows, dt, f, tbl}]; `view` "
                     "grid, list, gallery, board, dates, table or "
                     "graph, Dates' `dt` "
                     "({mode, by, to, zoom}), `sort` its order "
                     "(edited, made, title or due; My order left out), "
                     "`group` 'type', a board's `board` (its columns) and "
                     "`rows` (a field's id), `f` what is shown ({view, "
                     "label, ntype, tag, type, color, q}), a table's `tbl` "
                     "({by, dir, by2, dir2, f}, and its layout {show, w, "
                     "grp} as `ntbl` keeps it)."),
    "ntbl": (dict, "How a notes page's tables are laid out, by type: {a "
                   "type's id: {show, w, grp}}; `show` {a field's id, or "
                   "'text' for the note's words: 1 shown, 0 hidden}, `w` "
                   "{a column (title, text, at or a field's id): its width "
                   "in px, 60 to 2000}, `grp` the choice field its rows are "
                   "grouped by. The order and the filters are not kept."),
    "ntypes": (list, "The types a notes page's notes may be of, made there "
                     "or changed from the starting ones: {id, name, "
                     "ic, color, props: [{id, name, k, opts, oc, many}]}, "
                     "`k` text, num, date, tick, choice (its `opts`, and "
                     "`oc` {choice: a note colour} for the choices that "
                     "have one) or link (`many` 1 for notes)."),
    "flow": (dict, "A logbook's running text: {k: \"text\", text, html}, "
                   "words exactly as a text box keeps them; each page's "
                   "`flow` box shows its share of them."),
    "flows": (dict, "A logbook's further sections' running texts, by "
                    "section id: {id: {k: \"text\", text, html}}. The "
                    "pages of section id (slides whose `sec` is id) show "
                    "its words; pages with no `sec` show `flow`."),
    "lbfn": (dict, "A logbook's footnotes: {id: {t}} -- each note's words, "
                   "by the id its mark in the running text names "
                   "(<sup data-fn=\"id\">); numbered by the marks' order "
                   "."),
    "lbhn": (int, "1 when a logbook numbers its headings 1, 1.1, 1.1.1 "
                  "through every section: the numbers are drawn "
                  "beside the headings, never stored in the words, and a "
                  "reference to a heading reads its number."),
    "lbfont": (dict, "A logbook's typefaces for every page: {t, h}, the "
                     "words' and the headings' (a font id or a family "
                     "name); a page's own `font` comes before `t`."),
    "lbpn": (dict, "A logbook's page numbers, by section id ('' for pages "
                   "with no `sec`): {id: {f, s}} -- f \"i\", \"I\", \"a\" or "
                   "\"A\" for i, ii or I, II or a, b or A, B (absent: 1, 2), "
                   "s the number the section's first page has (absent: one "
                   "more than the page before)."),
    "lbsp": (dict, "A logbook's sections' own page set-up, by section id "
                   "('' for pages with no `sec`): {id: {pg, m, cols, fp}} "
                   "-- pg a page id (absent: `page`), m the margins "
                   "{t, r, b, l} in mm (absent: `lbm`), cols 2 or 3 "
                   "columns of text, fp 1 when the section's first page "
                   "wears the first-page header and footer."),
    "lbeo": (int, "1 when a logbook's even pages have a header and a footer "
                  "of their own, `even` {text, align} on `head` and `foot`; "
                  "the pages whose number is odd wear the header and footer "
                  "themselves."),
    "lbhy": (int, "1 when a logbook's words are hyphenated at the end of a "
                  "line, where `lblang` breaks them."),
    "lbln": (dict, "A logbook's line numbers, {m, n}: m \"doc\" counts its "
                   "lines through the document, \"page\" from 1 on each page, "
                   "\"sec\" in each section; n, every how many lines a number "
                   "is shown."),
    "lblang": (str, "The language a logbook is written in, as a web page "
                    "says it (\"en-GB\", \"de\"): what its words are "
                    "hyphenated by."),
    "lbok": (list, "What Proofread has been told to ignore in a logbook: "
                   "a list of strings, each a kind and the words it was "
                   "about (\"abbr:never:ENSO\"), at most 400."),
    "lbwc": (dict, "What a logbook's word count leaves out, and its "
                   "word limit: {off, no, n, lim} -- off the Heading 1s "
                   "not counted (their words, lower case), no the parts "
                   "not counted (tbl, cite, fn, box, bib, toc), n the "
                   "limit, lim a limit for one heading's words."),
    "vals": (list, "The file's named values, each written once and "
                   "read wherever its name is: [{n, v}] -- n the name "
                   "(a letter, then letters, digits, _ . -; at most "
                   "32), v what it says (one line, at most 200 "
                   "characters). In the words a value is its name "
                   "between two pairs of braces."),
    "lbtrack": (int, "1 when a logbook's changes are tracked: what is "
                     "typed goes in as <ins>, what is deleted stays as "
                     "<del>, each with data-a (who) and data-t (when), "
                     "to accept or reject."),
    "lbver": (dict, "Versions of a logbook's pages: {id: {on, v: [{name, "
                    "html}]}} -- the paragraphs carrying data-ver=id are the "
                    "version on show (v[on]); the others wait in v."),
    "lbm": (dict, "A logbook's margins in millimetres: {t, r, b, l}. "
                  "Every page's running-text box sits inside them."),
    "sbv": (dict, "A starboard's starting point: {x, y, w} -- the top "
                  "left and the width of the view it opens on and "
                  "presents from, in percent of its frame."),
    "sbl": (dict, "A starboard's look, every part of it absent "
                  "when plain: `grid` (\"dots\", \"lines\" or \"graph\"), "
                  "`gs` its spacing (0.5 close, 2 wide), `go` its strength "
                  "(1-100), `gc` its colour, `ge` 1 when the show has no "
                  "grid; `so` 1 for no starting star, `sz` its size (\"s\" "
                  "or \"l\"), `sc` its colour, `sp` \"tl\" for the top left "
                  "of the starting view, not its middle, `sv` 1 to show it "
                  "while presenting. The board's colour is the deck's page "
                  "colour (tokens.c.page)."),
    "group": (list, "The names of the presentations, logbooks and "
                    "starboards grouped with this one: each opens as a "
                    "tab of its own beside it. A "
                    "document with a group becomes a folder the first "
                    "time it is opened, and loses its list."),
    "items": (list, "For a collection: its cells ({k: \"cell\", ref, "
                    "src, title, cap, meta}) and notes ({k: \"note\", "
                    "md}), in order; each may carry `under`, what is "
                    "linked beneath it, and `fold`. At the top level, "
                    "text boxes ({k: \"text\", md, bgc, color}), the "
                    "editor's shapes ({k: \"shape\", shape, color, "
                    "fillc}) and pictures ({k: \"pic\", src, ar, "
                    "title}: a data:image URI, its height over its "
                    "width, the words under it) too. On a canvas a "
                    "top-level item may carry `box` {x, y, w, h}: where "
                    "it sits and how big, in px at 100% (no h: as tall "
                    "as it needs), and `over`, the boxes you put it "
                    "over -- the only ones it may cover; a text box, "
                    "shape or picture put on a box rides it (`on` "
                    "{id, x, y}). Any "
                    "top-level item may carry its own animations: "
                    "`anim`, `motion`, `out`. The order "
                    "stays the reading order."),
    "layout": (str, 'For a collection: "canvas" when it is laid out on a '
                    "canvas you scroll both ways, its boxes placed and "
                    "sized freely; absent is the feed, one column "
                    "you scroll down. Boxes are kept in the feed, so "
                    "going back to the canvas puts everything back."),
    "play": (dict, "For a collection on a canvas: how Play brings its "
                   "boxes in, one at a time in the reading order "
                   "-- {fx, st, w, follow}, each absent when it is the "
                   "default: `fx` the deck's own entrance (appear, fade, "
                   "rise, zoom, slide, turn; rise), `st` 'after' for one "
                   "box after another by itself (a click each), `w` the "
                   "seconds between them by itself (0.2-20; 1.5), "
                   "`follow` 1 for the view to travel to each box as it "
                   "comes."),
    "col": (dict, "The collection this deck was made from, or made into "
                  ": {name, under, sig, known}. `under` is what "
                  "was linked under a box -- 'slides' (its own slides "
                  "after it), 'notes' (its slide's speaker notes) or "
                  "'none'; `sig` a hash of the collection as last taken, "
                  "so the deck can say when it has changed; `known` the "
                  "ids of the boxes it has taken, made into slides or "
                  "left out, so Update calls only the others new. Each "
                  "slide names its box in its `ci`, and so does each "
                  "object made from one."),
    "nb": (str, "For a view: which notebook it is a view of."),
    "style": (dict, "For a view: its saved styling."),
    "view": (dict, "For a view: its saved view state."),
    "filters": (dict, "For a view: its saved filters. Tolerated on read "
                      "and never written back."),
    "folder": (str, "The folder the deck is filed under in the rail."),
    "page": (str, 'Page-size preset id ("16x10", "a4p", "a0l", …), or a '
                  'size of its own, "c250x125": millimetres.'),
    "pageBg": (str, "The page's own background colour."),
    "cropMarks": (int, "1 when trim marks are printed outside the page."),
    "showNums": (int, "1 when slide numbers are drawn."),
    "tapzoom": (int, "1 when tapping an item enlarges it in playback."),
    "hideTrace": (int, "1 when the code trail under the slide is "
                       "suppressed in playback -- the trail, the "
                       "Show code pill and the scroll region all go."),
    "cbIso": (int, "1 when the code boxes run on their own (Code > "
                   "Share variables off); absent, a presentation's "
                   "boxes share their variables, one set for Python "
                   "and one for JavaScript, as a notebook's cells do."),
    "cbLive": (int, "1 when the code boxes can be clicked into, typed in "
                    "and run while presenting (Code > Edit during "
                    "presentation)."),
    "cbShowRun": (int, "1 when runnable code has its Run button while "
                       "presenting, without being typed in (Code > "
                       "Run during presentation); cbLive includes it."),
    "cbBtnOff": (int, "1 when runnable code has no Run button down its "
                      "side (Code > Run button off); absent, it "
                      "has one in the editor, and in the show while "
                      "code can be typed in there."),
    "cbBtnOut": (int, "1 when runnable code's Run button sits on the top "
                      "left of its output instead of down its side "
                      "(Code > Run on output)."),
    "cbDir": (dict, "The folder Python code reads its files from ("
                    "Code > Data folder): {id, name}. Only its name and "
                    "the id the browser keeps the link under -- the "
                    "files themselves are never in the deck."),
    "scripts": (list, "The presentation's scripts (Code > Scripts): "
                      "[{id, name, text, init}], a file's name (its "
                      "extension its language: .py, .js or .R), its "
                      "source, and init 1 when it runs before any other "
                      "code -- the first time code runs after opening, "
                      "and after Restart. A text box links to one with "
                      "{to: 'script', id} to run it when clicked in the "
                      "show."),
    "talkMins": ((int, float), "How long the whole talk should run."),
    "auto": (dict, "The show runs by itself and starts again at its end "
                   ": `on` 1 while it does, `s` the seconds a "
                   "slide with no time of its own (`adv`) stays (absent "
                   "is 10) and `b` the seconds between its clicks "
                   "(absent is 3)."),
    "notes": (str, "Whole-talk speaker notes (per-slide notes live on "
                   "the slide)."),
    "pad": (list, "The scratchpad's notes."),
    "types": (list, "Text types this deck invented, beyond the built-in "
                    "seven."),
    "layouts": (list, "Slide layouts this deck designed: [{id, label, "
                      "items}], each item a slot rect in page percent. "
                      "They join the built-in catalogue in the New "
                      "slide gallery and Change layout; a slide names "
                      "the one it wears in its `lay`."),
    "masters": (dict, "{id: {name, bg, cmp, pos}}: looks slides "
                       "inherit live. `bg` is the wearers' background "
                       "(the slide's own still wins), `cmp` names the "
                       "component drawn behind their content, `pos` its "
                       "corner. Membership is the slide's `mast` tag. "
                       "`lk` marks one a part brought in; it goes "
                       "when no slide wears it."),
    "sections": (dict, "{id: {name, fold, trans, color, link}}. "
                       "Membership is "
                       "the slide's `sec` tag; the ORDER is read back off "
                       "the slide list and never stored. `color` is the "
                       "section's own colour when the author chose one; "
                       "without it a box wearing '@section' takes the "
                       "section's turn in the built-in cycle. `link` makes "
                       "the section a PART: {deck, sig, at, edit} names "
                       "another presentation whose slides this section "
                       "shows, as copies brought up to date when the deck "
                       "opens -- `sig` is a mark of each slide as it was "
                       "copied, `at` when, and `edit` 1 when what is "
                       "changed here is changed there too."),
    "ownName": (str, "What the deck's own slides are called beside the parts "
                     "copied into it, when that is not the deck's name."),
    "pzMark": (dict, "In a deck of several presentations, what each one's "
                     "slides carry: {at, renum}. `at` is the corner its name "
                     "is drawn in ('bl', 'br', 'tl' or 'tr'; absent, "
                     "none); `renum` 1 when its slide numbers start again "
                     "at 1."),
    "xfer": (dict, "In a deck of several presentations, how the show goes "
                   "from one into the next: {tr, card}. `tr` is the "
                   "transition of the first slide of each that has none of "
                   "its own; `card` 1 shows the presentation's name in the "
                   "corner for a few seconds."),
    "guides": (dict, "The guides you drew on this page: {x, y} lists of "
                     "line positions and `b` of [x, y, w, h] boxes, all "
                     "in page percentages. An editing aid -- never "
                     "rendered in present mode or any export."),
    "wmark": (dict, "Watermark across every page."),
    "head": (dict, "Running header; a logbook's may carry `even`, its even "
                  "pages', and `first`, its first page's."),
    "foot": (dict, "Running footer; a logbook's may carry `even`, its even "
                  "pages', and `first`, its first page's."),
    "styles": (dict, "This deck's overrides of the named text types."),
    "slot": (dict, "{type: type}: the text type a layout's box gets "
                   "instead of its own, so a variation chosen for one "
                   "is what the next new slide has."),
    "tstyles": (dict, "This deck's own looks for the word and paragraph "
                      "styles: {id: {b, i, u, color, bg, font, size}}, only "
                      "what it changed. `id` is a word's (em, term, code: "
                      "`data-cs` in the words) or a paragraph's (title, "
                      "subtitle, h1, h2, h3, quote, pre: `data-st`); b, i and "
                      "u 1 or 0, `color` and `bg` a colour or an '@name', "
                      "`size` in em of the box's own size."),
    "scale": (dict, "The page's type scale: {type: size}, in page-height "
                    "percent, seeded by the poster template that made "
                    "the page. Read under `styles`, so a size set by "
                    "hand still wins; a style set keeps it."),
    "tokens": (dict, "The deck's design tokens: {c:{name:colour}, rad, "
                     "gap}. An item referencing one stores '@name'."),
    "animRule": (dict, "The animation rule: how each kind of thing "
                       "on a slide arrives -- `k` maps title, text, "
                       "figure, image, shape, table and code to {fx, st, "
                       "w, dur, by} (`by` 'para' for text a bullet at a "
                       "time, 'all' for every one of a kind on one "
                       "click); `ord` the order the kinds come in, "
                       "or `by` 'place' for top to bottom; `tr` the "
                       "transition it sets; `nw` 1 when New slide gives "
                       "it to the slides it makes."),
    "eqno": (dict, "How the file's numbered equations read: {s, by, "
                   "br}. `s` \"l\" draws the number on the left (absent: on "
                   "the right); `by` \"sec\" counts from 1 again in each "
                   "section, the section's number in front (2.1) -- a "
                   "logbook's Heading 1s (absent: through the file); `br` "
                   "\"sq\" [1] or \"no\" 1 (absent: (1))."),
    "lecs": (list, "The ink kept of its lectures (Present > Lecture "
                   "ink), in the order they were given: {id, at, name, seen, "
                   "b, sl}. `at` is when it ended (ms), `name` a name of your "
                   "own, `seen` the sids of the slides that were shown. `b` "
                   "is its boards, {sid, n, k, ink}: the ink on the slide "
                   "`sid` (number `n` in the file then) up to when it was "
                   "cleared, or to the end, with the slide at its click `k`; "
                   "`ink` is its strokes, {t, c, sw, pts}: `t` \"pen\" or "
                   "\"hl\", its colour, its width in 1/720 of the page's "
                   "height and its points in percent of the page. `sl` is "
                   "each slide with ink as it was then, by sid, without its "
                   "speaker notes, comments and narration."),
    "kit": (dict, "The brand kit the deck uses, whole: {id, name, "
                  "v, colours, fonts, styles, types, pics, rad, np}. `v` is "
                  "which version of the kit it is; `colours` [{k, name, c}], "
                  "`k` one of the ten deck colours or `kit-...` for a colour "
                  "of its own (in `tokens.c` under that name); `fonts` [{r, "
                  "name, fb}], `r` 'title' or 'body', `fb` the families that "
                  "stand in for it; `styles` as the deck's, a `font` of "
                  "'*title' or '*body' being the kit's; `pics` [{id, name, "
                  "src, w, h, logo}]; `np` 1 when the deck kept its own page "
                  "colour."),
    "components": (dict, "{id: {name, w, h, items, links, link, x, y}}. "
                         "Named groups that can be placed repeatedly; "
                         "every instance stays linked to the definition. "
                         "links lists what the clones share, one switch "
                         "each: 'content', 'text' (text style), "
                         "'fill' (fill, border, effects), 'size', 'place' "
                         "(one spot, x/y, on every slide), 'turn' "
                         "(rotation and flips), 'crop' and 'anim', or "
                         " a link's one size or edge: 'w', 'h', "
                         "'x', 'xc', 'xr', 'y', 'yc', 'yb'. A set "
                         "with no links reads its older link: absent or "
                         "'look' (text, fill, size, turn: the look and "
                         "arrangement, each clone wherever it was put), "
                         "'place' (one spot, x/y, on every "
                         "slide; each keeps its own look) or 'both'. "
                         "loose 1 marks LINKED OBJECTS (Object > "
                         "Link): members that began as different "
                         "objects, each keeping its own content and "
                         "shape, sharing only what links says. "
                         "A deck opens with each such set turned "
                         "into links (lnk on its objects). "
                         "An item's `own` is the content (picture, words) "
                         "a master draws once no clone is on a slide."),
    "cuts": (dict, "{id: {name}}. Named subsets of one deck — a "
                   "45-minute version and a 5-minute one in the same "
                   "file. Membership is the slide's `cuts` list."),
    "emb": (dict, "The deck's own copy of every placed card, so it shows "
                  "its figures with no notebook and no network. A ref that "
                  "ends ~v and seven letters or digits is a version of its "
                  "cell: another copy of it, which keeps this name when it "
                  "is updated."),
    "bib": (dict, "{cite key: {type, author, year, title, journal, "
                  "doi, ...}}. The deck's own bibliography, read from a "
                  "BibTeX file or looked up by DOI. A citation `[@key]` "
                  "in any text resolves against it AT PAINT TIME, so "
                  "the numbers come from where the slides sit and "
                  "reordering the deck renumbers everything."),
    "bibg": (dict, "{cite key: entry}. Copies of the GLOBAL references "
                   "(kept once in the browser, every file cites from them) "
                   "this deck cites and does not hold itself, refreshed at "
                   "every draft write, so the deck still reads them on a "
                   "computer whose global references lack them. Looked up "
                   "last: the deck's own `bib`, its project's .bib files and "
                   "the global references all come first."),
    "cite": (dict, "How this deck cites: `style` is 'num' (a number in "
                   "the text, a numbered list at the back), 'ay' "
                   "(author and year) or a house style: 'apa7', "
                   "'harvard', 'chicago', 'mla9', 'nature', 'science', "
                   "'ieee' or 'vancouver'; absent is 'num'. `foot` 1 puts "
                   "the references a slide cites along its bottom edge."),
    "media": (dict, "{key: {src, mime, name}}. The deck's own copy of "
                    "every video and audio clip placed on it, every "
                    "slide's narration and every plot a code box kept "
                    ", so a saved "
                    "deck plays with no file beside it. Written at save "
                    "time; absorbed into the browser's store on load."),
    "live": (dict, "{ref: 1} for the figures the author asked to load "
                   "from the notebook every time instead of showing the "
                   "kept copy. Absence means kept, which is what every "
                   "deck written before this key wants."),
}

#: Slide-level keys.
SLIDE_KEYS: dict[str, tuple[type | tuple[type, ...], str]] = {
    "layout": (str, "Which pane arrangement this slide uses."),
    "lay": (str, "The id of the slide template last applied; annotations "
                 "hold its actual geometry."),
    "panes": (list, "One card anchor per pane, or null for an empty one."),
    "title": (str, "Title-slide heading."),
    "sub": (str, "Title-slide subheading."),
    "tprops": (dict, "Geometry and look of the title text."),
    "sprops": (dict, "Geometry and look of the subtitle text."),
    "annots": (list, "Everything placed freely on the slide."),
    "hidden": (list, "Card refs kept out of this slide's code trail."),
    "label": (str, "A name for this version of a slide."),
    "bgp": (dict, "What fills the page, over its colour: a picture, {k: "
                  "\"pic\", src, w, h, c, t, s, x, y}: its bytes, its own size in "
                  "pixels and its average colour, cropped to fit with x and y "
                  "(-100 to 100) saying which part shows, or `t` 1 tiled, `s` "
                  "percent of its size on a page 720 tall, x and y the tiles "
                  "moved by percent of one; or a pattern, {k: \"pat\", p, f, b}: "
                  "PowerPoint's name for it and its two colours."),
    "lbl": (str, "This slide's label: the names, separated by "
                 "spaces and the one in use first, that a reference "
                 "(\\ref{slide:intro}, \\autoref, ...) anywhere in the "
                 "project finds it by. A rename adds a name in front; "
                 "the old ones still resolve. A duplicate slide has none."),
    "page": (str, "This slide's own page-size preset id, when it differs "
                  "from the deck's `page`."),
    "rord": (list, "The authored reading order: annotation oids, "
                    "first-to-last. Absent means automatic (top-to-"
                    "bottom, left-to-right); objects the list does not "
                    "name read last."),
    "mast": (str, "Which master this slide wears -- a look "
                  "inherited live, never stamped."),
    "sec": (str, "Which section this slide belongs to."),
    "lk": (str, "The part this slide was copied from: the id of the "
                "section it came with, whose `link` names the "
                "presentation. Replaced when that presentation changes; "
                "a slide without it in the same section is the deck's "
                "own."),
    "bg": (str, "This slide's own background colour."),
    "notes": (str, "Speaker notes for this slide."),
    "ci": (str, "The collection box this slide shows: the id of "
                "an item in the collection the deck's `col` names."),
    "cs": (str, "A hash of the speaker notes this slide last took from "
                "its collection's linked items: Update replaces "
                "them only when the collection changed them, and adds "
                "to notes you wrote rather than replacing them."),
    "cp": (str, "The parts of its box this slide was given: `t` "
                "a title, `b` a note's words, `n` a note's whole "
                "Markdown in one box, in that order, or '' for none. A "
                "part the box gains gets a box of its own on Update; a "
                "part you deleted is not put back."),
    "comments": (list, "Comments on this slide: [{id, text, t, "
                       "oid?, x?, y?, done?, re?}] -- `t` when (ms since "
                       "1970), `oid` the object it is pinned to, `x`/`y` "
                       "the spot (page percent) when it is on the slide, "
                       "`done` 1 once resolved, `re` the replies [{text, "
                       "t}]. Part of the working deck like the notes; "
                       "never presented, printed or exported."),
    "narr": (dict, "This slide's recorded narration: {vkey, dur} "
                   "-- `vkey` names the recording in the deck's media "
                   "store (its bytes ride in the deck's `media`), `dur` "
                   "its length in seconds. Plays when the slide comes up "
                   "in the show. A take recorded in the show also "
                   "has `clk`, [[seconds, clicks shown], ...] -- when "
                   "each click came -- and `n0`, the clicks shown when "
                   "it began; with `clk` (even empty) the slide makes "
                   "its clicks and moves on by itself when played."),
    "goal": ((int, float), "Minutes this slide should take."),
    "border": (dict, "This slide's own border."),
    "grpmeta": (dict, "Names for the groups on this slide."),
    "sid": (str, "This slide's durable name, minted the first time the "
            "deck is rehearsed. Rehearsal times are keyed by it and live "
            "beside the deck, never inside it."),
    "trans": (str, "How this slide arrives: \"\" (cut), \"fade\", "
                   "\"black\" (a fade through black), \"push\", "
                   "\"wipe\", \"cover\", \"uncover\", \"split\", "
                   "\"zoom\" or \"move\" (matching objects travel), and "
                   "for the kinds that have one, a direction after a colon "
                   ": where the new slide comes from -- push \"l\", "
                   "\"t\", \"b\"; wipe \"r\", \"t\", \"b\" and the "
                   "corners \"lt\", \"rt\", \"lb\", \"rb\"; cover and "
                   "uncover \"l\", \"t\", \"b\" and the corners -- or a "
                   "split's way, \"vi\" (closing from the sides), \"ho\" "
                   "(opening up and down), \"hi\" (closing from top and "
                   "bottom). The bare word is the kind's own: a push, a "
                   "cover and an uncover from the right, a wipe from the "
                   "left, a split opening to the sides. A section may set "
                   "a default for the slides in it."),
    "adv": ((int, float), "Seconds from this slide's last click (from "
            "its coming up, when it has none) until it moves on by itself "
            ": tenths, from 0.1 to 3600. Absent: it waits."),
    "advb": ((int, float), "Seconds between this slide's clicks, when they "
             "happen by themselves. Absent: each waits for you; an "
             "item's own `after` is asked first."),
    "advc": (int, "1 when a press of the mouse does not move this slide "
             "on, as PowerPoint's On Mouse Click unticked: the "
             "time and the keys still do."),
    "tdur": ((int, float), "How long this slide's transition takes, in "
                           "seconds. Absent is its kind's own length."),
    "opt": (int, "1 when this slide is optional — \"Running late\" in "
                 "present mode skips it."),
    "bibAuto": (int, "1 when this slide was made to take the rest of a "
                     "references box that ran past its slide's foot "
                     ": it holds the box continuing the list "
                     "(`bibCont` on the text box) under the first one's "
                     "title and \"(cont.)\", and goes again by itself once "
                     "the list fits on the first slide."),
    "hide": (int, "1 when this slide is hidden: kept in the deck and in "
                  "its .pptx (hidden there too), but never played and "
                  "left out of a PDF — PowerPoint's Hide Slide."),
    "alt": (str, "The version group this slide belongs to. A group is a "
                 "contiguous run of slides sharing it; the FIRST is the "
                 "main -- what the talk, the arrows and every export show "
                 "-- and the rest are alternatives kept under it."),
    "cuts": (list, "Which named cuts this slide is in. A slide naming "
                   "none is in every cut; one naming only `none` is in "
                   "no cut."),
}

#: How many panes each layout has. Mirrors ``_LAYOUT_PANES``.
LAYOUTS: dict[str, int] = {"full": 1, "halves": 2, "rows": 2,
                           "quarters": 4, "title": 0, "blank": 0}

#: Fields any annot may carry, whatever its kind.
ANNOT_COMMON: dict[str, tuple[type | tuple[type, ...], str]] = {
    "hide": (int, "1 when this is hidden: not drawn while editing, in "
                  "playback, in print or in an exported .pptx, and it claims no "
                  "click. A spare kept on the slide."),
    "priv": (int, "1 when only you may see it: drawn on your own screen "
                  "and in the presenter view, never for the audience and "
                  "never in a PDF or a .pptx. Like speaker notes it is "
                  "stored in the deck, so a deck file you hand over "
                  "contains it."),
    "hoh": (str, "What a handout shows of this object (Present > "
                 "Hide in handouts): \"box\" an empty box of its size, "
                 "\"out\" nothing, \"words\" (a text box, a shape with "
                 "words, a title) a line to write on for every word. Absent: "
                 "all of it. Some words of a box say it on a span, "
                 "`data-hh=\"1\"` in its `html`. The slide, the show and an "
                 "ordinary PDF are not changed by it. A .pptx carries both, as "
                 "an extension PowerPoint reads past."),
    "after": ((int, float), "Seconds this build waits after the one "
                            "before it, in tenths, running itself "
                            "instead of waiting for a click. Absent "
                            "means wait for the click."),
    "states": (list, "What a chart, an equation, a shape or a text box "
                     "turns into, "
                     "in order, one on each click once it has arrived. A "
                     "step holds only the keys that differ from the one "
                     "before it, null for one it does without: a chart's "
                     "its numbers and its look, the others' their words, "
                     "their look and their place, size and turn. "
                     "`dur` is the seconds its change takes (1, 0.03 to "
                     "30), `after` the seconds it waits when it comes by "
                     "itself (as `anim.after`), `on` 1 that it runs "
                     "straight on in the click of the one before, `at` the "
                     "click it is on (a build order, as `out` is), when "
                     "something else comes between two of them, and "
                     "`first` 1, on the first step, that the object arrives "
                     "as it: the object itself is then only what the steps "
                     "are made from."),
    "gen": (dict, "The code that made its `states`: {lang, src, eg, of, "
                  "is}, JavaScript or Python, run only when somebody presses "
                  "Run, drags one of its sliders or picks a way for it to "
                  "change; `eg` is which way of the gallery it began as, "
                  "`of` marks the code and what it started from at the last "
                  "run, and `is` the steps that run made, so that steps "
                  "changed by hand since can be told."),
    "oid": (str, "This object's durable name, used to follow it through "
                 "its own history and to match it across slides for a "
                 "\"move\" transition."),
    "lid": (str, "This object's name for links: minted the first "
                 "time another object is linked to match it, unique "
                 "across the deck. A copy of the object does not keep "
                 "it."),
    "note": (dict, "The note this object is linked to (Link in): "
                   "{id, p, s, c} -- the note's id, the notes page it was "
                   "on, and the words and colour it last took -- on a text "
                   "box, whose words are the note's; {id, p, pic} on a "
                   "picture of the note. One object of a note on a slide "
                   "also has `k`, the ids of the note's pictures it has "
                   "taken, and `nw` 1 when the note had no words. "
                   "The notes page holds the note; "
                   "the object shows it. (A linked note's paragraphs in a "
                   "logbook's text carry data-nt, the note's id.)"),
    "lnk": (list, "The links this object follows, as [{of, k}]: "
                  "`of` names the object it matches by that object's "
                  "`lid`, and `k` is the link's type -- 'content', "
                  "'text', 'fill', 'font', 'textSize', 'textColor', "
                  "'textOpacity', 'textFx' (text effects), "
                  "'textAlign', 'textSpace', 'boxFill', "
                  "'bgOpacity', 'border', 'opacity', 'shadow', 'picture', "
                  "'turn', 'w', 'h', 'x', 'xc', 'xr', "
                  "'y', 'yc', 'yb', 'crop' or 'anim'. `x` and `y` are "
                  "the left and top edges, `xc` and `yc` the centres, "
                  "`xr` the right edges and `yb` the bottom edges. A "
                  "change "
                  "to the matched object reaches this one in what each "
                  "link carries, and goes on to the objects matching "
                  "this one."),
    "win": (dict, "Pictures only: a window onto the picture, `{x, y, w, "
                  "h}` in percent of the picture, shown filling the box. "
                  "A zoom callout is a picture wearing a window, and so "
                  "is a picture whose rectangular trim is finished: the "
                  "box is the part kept, as PowerPoint's frame is."),
    "sync": (int, "Pictures and figures that zoom together: every item "
                  "on the slide with the same number is enlarged "
                  "alongside this one in playback."),
    "motion": (str, "A movement that keeps going while the object is on "
                    "the slide: `wobble`, `bob` (float), `pulse`, "
                    "`sway`, `shake`, `spin`, `swing`, `breathe`, "
                    "`jelly`, `drift`, `glow`, `tilt` or `flicker`. "
                    "Absent means still."),
    "mo": (dict, "The numbers on that movement, each absent when it is "
                 "the movement's own: `sp` speed as a multiple of its "
                 "own pace, `amp` how far as a multiple of its own "
                 "travel, `ease` a CSS easing, `dl` seconds it waits "
                 "after arriving, `n` how many cycles (0 is for ever) "
                 "and `dir` -1 to run the cycle backwards."),
    "paths": (list, "The motion paths this object goes along, each on a "
                    "click, in a list of `{at, k, pts, dur, ease, "
                    "back, rep, dl, after}`. `at` is the build order it "
                    "claims a click with, as `out` is. `pts` is its points, "
                    "`[[x, y], ...]` in percent of the page from where the "
                    "object is when the path starts -- its own place, or "
                    "where the path before left it -- the first `[0, 0]` "
                    "unless the object jumps there first. `k` is what they "
                    "say: `line`, `poly` (corners) or `curve` (smooth) "
                    "through all of them; `arc` (start, top, end) and "
                    "`circle` (start, side, opposite), of an ellipse; "
                    "`loop` (start, top of the loop, its side, end); `bez`, "
                    "cubics (start, then two controls and an end, again and "
                    "again); `code`, a move, worked out by the code in "
                    "`src` (`lang` `javascript` or `python`), its points "
                    "evenly spaced in time and `tr` how it turns, grows and "
                    "fades at the same moments: `{turn, sx, sy, op}`, each "
                    "absent or a number a point -- degrees, times as wide, "
                    "times as tall, and times as solid. The points and `tr` "
                    "are what is played; `src` runs only when somebody "
                    "presses Run or drags one of its sliders. A move also "
                    "has `eg`, the one of the gallery it began as; `g`, the "
                    "same words on the path of every object it was given to "
                    "together, which are changed and worked out together; "
                    "and `in` 1 when it brings the object in: it is then on "
                    "the click of the object's `anim`, wherever that goes. "
                    "The rest is absent when it is the default: "
                    "`dur` seconds along it (2, 0.1 to 60), `ease` (absent: "
                    "slow at both ends) `linear`, `ease-in`, `ease-out` or "
                    "`cubic-bezier(.34,1.56,.64,1)` (springy), `back` 1 to "
                    "come back again, `rep` how many times (1; 0 until the "
                    "slide ends, at most 50), `dl` seconds it waits on its "
                    "click, `after` seconds after what is before it when it "
                    "starts by itself (as `anim.after`). The object stays "
                    "where the path ends for the rest of the slide. One "
                    "before its object arrives, and one on a line joined to "
                    "something, moves nothing."),
    "crop": (dict, "How this picture or figure is cropped. `t`/`r`/`b`/"
                   "`l` trim each edge by a percentage; `shape` names one "
                   "of the preset outlines, drawn INSIDE the trim box so "
                   "the same four handles move and size it; `path` is an "
                   "outline you drew yourself, a list of [x, y] points in "
                   "percent of the item's own box, which wins over both. "
                   "The picture itself is never altered -- a crop is a "
                   "mask, so clearing it brings everything back."),
    "md": (int, "1 when this text box's words are Markdown source and "
                "what is drawn is that source rendered -- headings, "
                "bullets, numbers, quotes, code, emphasis and links. "
                "Editing goes through the Markdown editor rather than "
                "the caret, because the face of the box is the output."),
    "lbl": (str, "This object's label: the names, separated by "
                 "spaces and the one in use first, that a reference "
                 "(\\ref{fig:ice}, \\eqref, ...) anywhere in the project "
                 "finds it by -- a figure or a table with a numbered "
                 "caption, or an equation (which one numbers). A copy of "
                 "the object does not keep it while the original is "
                 "there; a cut pasted back does."),
    "fp": (dict, "What fills a shape (with `fill` 1) or a text box (with `bg` 1) "
                 ": a picture, {k: \"pic\", src, w, h, c, t, s, x, y}: "
                 "its bytes, its own size in pixels and its average colour, "
                 "cropped to fit with x and y (-100 to 100) saying which part "
                 "shows, or `t` 1 tiled, `s` percent of its size on a page 720 "
                 "tall, x and y the tiles moved by percent of one; or a pattern, "
                 "{k: \"pat\", p, f, b}: PowerPoint's name for it and its two "
                 "colours."),
    "fps": (dict, "A table's picture and pattern fills by id, each as "
                  "`fp`: a cell of `fills` that says \"fp:id\" has one."),
    "blend": (str, "How the object mixes with what is under it: "
                   "multiply, screen, overlay, darken, lighten, "
                   "color-dodge, color-burn, hard-light, soft-light, "
                   "difference, exclusion, hue, saturation, color or "
                   "luminosity. A .pptx has it as a picture of its place."),
    "eqn": (int, "1 when this equation box is numbered, label or none "
                 ": its number is its place in reading order, drawn "
                 "and never stored, as the file's `eqno` says. An equation "
                 "in a box of words says so on its paragraph (`data-eqn`)."),
    "bib": (int, "1 when this text box is a references box: it draws "
                 "the list of the references the deck cites, worked out "
                 "where it is drawn, and stores no words."),
    "bibCont": (int, "1 when this references box continues the list where "
                     "the references box before it (in reading order) "
                     "stopped, rather than starting it again."),
    "bibN": (int, "How many references a references box followed by a "
                  "continuation draws: the number that fitted on its slide "
                  "when it was last drawn in the editor."),
    "maths": (int, "1 when this text box was built by the equation "
                   "editor: its words are LaTeX between $ or $$ "
                   "delimiters, typeset after every edit."),
    "cmp": (str, "The set of clones this object is in: an id in the "
                 "deck's `components`."),
    "cinst": (str, "Which of the set's clones it is part of: the objects "
                   "of one clone have the same."),
    "ci": ((str, int), "The collection box this object shows: the id of "
                       "an item in the collection the deck's `col` names. "
                       "On a clone (one with `cmp`) it is a number instead: "
                       "which of the set's `items` it is."),
    "cit": (str, "On a clone, the collection box it shows, as `ci` is on "
                 "any other object."),
    "cr": (str, "What of that box it shows: 'title' (its title or a "
                "note's heading), 'text' (a note's words under its "
                "heading), 'note' (a note's whole Markdown), 'cell' (a "
                "collected cell's kept copy), 'name' (the "
                "collection's own name, on a title slide), 'tbox' (a "
                "collection's text box), 'shape' (a collection's "
                "shape) or 'pic' (a collection's picture)."),
    "cs": (str, "A hash of the words this object last took from its "
                "box: Update writes them again only when the collection "
                "changed them, so a title retyped on the slide stays "
                "yours until then."),
    "ct": (str, "A hash of the words this object was GIVEN by its box "
                ": words that no longer hash to it are words you "
                "typed, and Update asks before it replaces them. (A "
                "chart's `ct` is its type.)"),
    "cg": (str, "Where Make or Update put this object: "
                "'x,y,w,h,fh'. One still there is laid out again when its "
                "box gains or loses a part; one you moved or sized stays "
                "where you put it."),
    "lkLock": ((int, str), "Set on an object of a part's slide: the part "
                            "locked it, and this is the lock it had "
                            "before (1 for none, 'pos' for position "
                            "only), given back when the part is "
                            "unlinked."),
    "kp": (str, "Pictures: which picture of the deck's brand kit this is "
                "(`kit.pics`): a picture changed in the kit changes "
                "here while it is still the kit's own."),
    "pfx": (dict, "A picture's corrections, kept as settings over the "
                  "untouched picture: `b` brightness and `c` contrast in "
                  "whole percent from -100 to 100 (0 is the picture as "
                  "taken), `s` colour saturation in whole percent from 0 "
                  "(grey) to 400 (100 is as taken), `g` 1 for greyscale, "
                  "and `bl` blur in pixels of a page 720 tall, `sh` "
                  "sharpen in percent, `du` [dark, light] the two colours a "
                  "recoloured picture is drawn in, `tc` the colour that is "
                  "see-through and `tt` how near to it goes too, in percent. "
                  "A setting at its default is not stored; with no "
                  "settings the picture shows as it came. A .pptx carries "
                  "brightness and contrast as the picture's `lum` and "
                  "greyscale (or a saturation of 0) as `grayscl`, both "
                  "ways; any other saturation stays in the deck, and the "
                  "export says so. A picture PowerPoint has already "
                  "corrected with its newer effects arrives as PowerPoint "
                  "drew the picture."),
    "shadow": ((str, dict), "A shadow under the object. Either a preset "
                            "by name (`soft`, `hard` or `lift`) or the "
                            "shadow's own numbers: `ang` the direction "
                            "the shadow falls in degrees (0 to the right, "
                            "90 straight down, clockwise), `d` how far "
                            "and `b` how soft, both in 1/720 of the "
                            "page's height (the units the presets are "
                            "made of: soft is `ang` 90, `d` 3, `b` 10, "
                            "`a` 0.45; hard is 45, 5.66, 0, 0.55; lift is "
                            "90, 9, 20, 0.42), `a` the shadow's opacity "
                            "from 0 to 1 (0 draws nothing but keeps the "
                            "numbers), and `c` the shadow's colour (any "
                            "colour or a token reference; absent is "
                            "black). Absent is no shadow. A shape, "
                            "picture, notebook figure, table, flip book, "
                            "clip or text box can cast a shadow, and the "
                            "shadow turns with the object. A .pptx "
                            "carries the shadow as PowerPoint's outer "
                            "shadow (direction as drawn on the slide, "
                            "distance, blur, colour and opacity), both "
                            "ways, and numbers that match a preset come "
                            "back as the preset's name."),
    "adj": (dict, "Shapes: the values its yellow handles drag, by "
                  "PowerPoint's own names (`adj`, `adj1`, ...) and in its "
                  "own whole numbers: 100000 is all of the side the value "
                  "is a share of, an angle is in 60000ths of a degree. A "
                  "value the shape starts with is absent, and so is the "
                  "whole of it when every value is. A .pptx carries them "
                  "both ways."),
    "bds": (str, "The dash of a border (`bdc`, `bw`), and of the outline of "
                 "a shape with words in it: dash, dot, dashdot or lgdash, "
                 "as `style` is a shape's. Absent is solid."),
    "rad": ((int, float), "How round the corners are, in 1/720 of the "
                  "page's height, from 0 to 400: of a text box, a picture, "
                  "a figure, a table, a clip, a flip book, a code box, a "
                  "chart with a border, an HTML box, a web page or a "
                  "camera. Absent is as its kind comes. (A shape's are its "
                  "`adj`.)"),
    "glow": (dict, "A halo round the object, {b, a, c}: `b` how far it "
                  "reaches in 1/720 of the page's height, `a` its opacity "
                  "from 0 to 1 (absent is 0.6) and `c` its colour or a "
                  "token reference (absent is @accent)."),
    "soft": ((int, float), "How far the object's edges fade into the page, "
                  "in 1/720 of the page's height, from 0 to 100: of a "
                  "picture, a figure, a clip, a flip book, and a shape or "
                  "a text box with a fill."),
    "refl": (dict, "The object upside down under itself, {s, a, d, b}: "
                  "`s` how much of it shows, from 0 to 1, `a` how solid it "
                  "starts (absent is 0.5), and `d` the gap and `b` the "
                  "blur in 1/720 of the page's height (absent is 0)."),
    "fill": (int, "Shapes: 1 when it has a fill: `grad`, else `fillc`, else a "
                  "tint of its outline."),
    "grad": (dict, "Shapes only: a gradient fill, drawn in place of "
                   "`fillc` (`fill` is 1 beside it). `type` is `linear` "
                   "or `radial`; `ang` is the direction of a linear "
                   "gradient in degrees on the screen (0 runs left to "
                   "right, 90 top to bottom, with the first stop at the "
                   "start); `cx`/`cy` are the centre of a radial gradient "
                   "in percent of the box (absent is 50); `stops` is "
                   "`[{o, c}]`, at least two (the editor makes at most "
                   "ten), `o` from 0 to 1 in increasing order and `c` any "
                   "colour (with its own opacity) or a token reference. "
                   "`a` and `b` repeat the first and last stop's colours "
                   "for older readers, and a gradient with no `stops` is "
                   "read from them. A .pptx carries every stop, the angle "
                   "and the centre as PowerPoint's own gradient, both "
                   "ways."),
    "rings": (list, "A merged shape's outline (`shape` \"free\", made by "
                    "Merge shapes): a list of closed rings, each a list "
                    "of three or more [x, y] points from 0 to 1 across "
                    "and down its box. A ring inside another is a hole "
                    "(drawn even-odd). A .pptx gets it as a freeform "
                    "shape. On any other shape it is dropped."),
    "chs": ((int, float), "Text boxes: character spacing, in em of the "
                  "words: less than 0 is tighter, from -0.5 to 2. Absent is "
                  "the face's own. Words can have their own: a span's "
                  "`data-tfx` in the box's `html` is JSON of `chs`, `tol`, "
                  "`tsh`, `tgl`, `tgr`, `tul` and `tcs`, where 0 is none "
                  "here. A .pptx carries them all, on the box's words and "
                  "on words of their own, both ways."),
    "tol": (dict, "Text boxes: an outline round the letters, {w, "
                  "c}: `w` in 1/720 of the page's height, as a border's "
                  "weight is, and `c` any colour or a token reference."),
    "tsh": (dict, "Text boxes: a shadow the words cast, {ang, d, b, "
                  "a, c}: a `shadow`'s own numbers and units, always as "
                  "numbers."),
    "tgl": (dict, "Text boxes: a glow round the words, {b, a, c}: "
                  "`b` how far in 1/720 of the page's height, `a` its "
                  "opacity from 0 to 1 and `c` its colour or a token "
                  "reference."),
    "tgr": (dict, "Text boxes: words in a gradient, {a, s}: `a` which way it "
                  "runs, in degrees (0 is left to right, 90 top to bottom), "
                  "and `s` two to six [place, colour], the place from 0 to "
                  "100 and the colour any colour or a token reference. It "
                  "goes across all the words of the box, or of the span that "
                  "has it."),
    "tul": (dict, "Text boxes: an underline of its own kind, {k, c}: `k` "
                  "`single`, `double`, `thick`, `dotted`, `dashed` or "
                  "`wavy`, and `c` its colour or a token reference (absent "
                  "is the words'). `u` is 1 beside it, which is the plain "
                  "line of a reader that does not know it."),
    "tcs": (str, "Text boxes: capitals, `small` or `all`. The words are "
                  "kept as they were typed."),
    "arc": ((int, float), "Text boxes: a plain curve, from -100 to 100: over 0 "
                  "the words are an arch, under 0 a valley. Absent is "
                  "straight. Any other shape is `warp`, and a box has one "
                  "or the other. A .pptx carries it as PowerPoint's own "
                  "arch, both ways."),
    "warp": (dict, "Text boxes: the shape its words are in, {k, v, n, p, up, "
                  "gr, ga, sp}: `k` `arch`, `circle`, `wave`, `flag`, "
                  "`rise`, `peak`, `stairs`, `bulge`, `fan` or `persp`, or "
                  "empty when the letters only grow; `v` how much of it, "
                  "from -100 to 100 (under 0 it goes the other way); `n` how "
                  "many waves (absent is 1) and `p` where a wave or a circle "
                  "starts, in degrees; `up` 1 when each letter stays "
                  "upright; `gr` how much bigger the letters are at the far "
                  "end, in percent from -80 to 300, and `ga` which way they "
                  "grow, in degrees (absent is 0, to the right; 90 is down); "
                  "`sp` space added between the letters, in em. A list, a "
                  "formula and words in columns have no shape. A .pptx "
                  "carries the nearest of PowerPoint's own text shapes, both "
                  "ways."),
    "txop": ((int, float), "Text boxes: opacity of the words alone, from "
                            "0 (clear) to 1 (solid)."),
    "bgop": ((int, float), "Text boxes: opacity of the background alone, "
                            "from 0 (clear) to 1 (solid)."),
    "flipH": (int, "1 when what this shows is mirrored left to right — "
                   "a picture, a shape, a notebook figure's picture, a "
                   "flip book's pages, a clip, a camera. The box and a "
                   "text box's "
                   "words are never mirrored. A .pptx carries it as "
                   "PowerPoint's own flipH, both ways."),
    "flipV": (int, "1 when what this shows is mirrored top to bottom, as "
                   "flipH is left to right."),
    "walk": (dict, "Code boxes: a walkthrough, {s, f, r}: `s` its "
                   "steps in order, each a click of the show, {l, t, o} -- "
                   "`l` the lines lit, \"3-5, 8\", counted from 1 (absent "
                   "lights every line), `t` words shown under the code, `o` "
                   "1 for the step that lights the output, which is not on "
                   "the slide before it; `f` 1 when the first step is lit as "
                   "the code arrives, with no click; `r` how many lines are "
                   "shown at once, the code moving to the lit ones (absent "
                   "is all). A .pptx has a text box a step, each arriving on "
                   "its click as the one over it fades."),
    "sliders": (list, "An animated drawing or a code box that runs: the "
                       "values in its code that have a slider on the slide, "
                       "`[{n, lo, hi, step, opts, label}]`: `n` the value's "
                       "name in the code, `lo`, `hi` and `step` what a number "
                       "may be, `opts` the words to pick from and `label` its "
                       "name on the slide, each absent where the comment "
                       "beside the value says it. In the editor a slider "
                       "changes the code; in the show the object is redrawn "
                       "and the file stays as it is. A reader that does not "
                       "know it shows the object as it was made."),
    "film": (dict, "Pictures: an animated drawing, `{lang, src, eg, dur, "
                   "rep, back, hold, still, stops, n, h, s, d, pal, of}`: "
                   "its code (`lang` `javascript` or `python`, `src`; `eg` "
                   "the example it began as) and what the code drew, which "
                   "is all that is ever played. `d` is `n` moments packed "
                   "as text, `s` the words and colours in them, `h` how "
                   "high it is when it is 10000 wide. It lasts `dur` "
                   "seconds, plays `rep` times (0 until its slide is "
                   "left), `back` 1 for there and back; `stops` are how "
                   "far through (0 to 1) it waits for a click, `hold` 1 "
                   "when it waits before it begins. The moment `still` "
                   "stands for it where nothing moves, and `src` of the "
                   "picture is that moment; `of` is that `src`'s length, "
                   "which says the picture is still this drawing, and "
                   "`pal` which colours it is in. A reader that does not "
                   "know it shows the picture."),
    "mmd": (dict, "Pictures: the Mermaid text this one is drawn from, "
                  "{t, k, w, h, c, n}: `t` the text; `k` Mermaid's name for "
                  "the kind of diagram, `w` and `h` the drawing's own size; "
                  "`c` `[[colour, name]]`, the colours in the SVG that are "
                  "the presentation's and which each is (`ink`, `page`, "
                  "`surface`, `accent`, `line`, `quiet`, `warm`, `lift`, "
                  "`on` for words on a chart colour, `s0` to `s5` the chart "
                  "palette, or a mix, `accent%22page`), so the picture is "
                  "drawn in the colours of the slide it is on; `n` the "
                  "length of `src`, which says the picture is still that "
                  "drawing. With `t` alone and no `src` it is drawn when it "
                  "is first shown."),
    "lockar": (int, "1 to keep this item's shape while it is dragged by "
                    "a resize handle: the other side follows, so a logo "
                    "stays square and a plot keeps its proportions. The "
                    "shape itself is not stored -- it is read off the box "
                    "when the drag begins -- and holding Shift during a "
                    "drag does the opposite of whatever this says."),
    "fbtn": (int, "Flip books only: 1 to give the book one button per "
                  "figure instead of the back/forward arrows, so any "
                  "figure is one click away. A named frame names its "
                  "button."),
    "fside": (int, "Flip books only: 1 to turn the pages by clicking the "
                   "picture, its left half back and its right half "
                   "forward, with no buttons shown. Not written together "
                   "with `fbtn`."),
    "pgAt": (list, "Flip books only: the click each page turn is on, "
                   "when the turns were given clicks of their own (the "
                   "Animation pane's Own clicks): the build orders, in the "
                   "order the turns happen, so other builds can sit "
                   "between them. Absent, the pages are a run straight "
                   "after the book arrives."),
    "tie": (dict, "What moment this object belongs to, when something "
                  "else on the slide steps. `to` names the kind of stop "
                  '-- "series" is the one written today, a chart '
                  "revealed one series at a time; `id` is that chart's "
                  "`oid` and `at` is the series NAME, never an index, "
                  "so the tie survives a data refresh that reorders the "
                  'columns; `m` is "from" (arrives with that series and '
                  'stays -- the default), "only" (only while it is the '
                  'newest) or "until" (goes when it arrives). A tie '
                  "that cannot be resolved SHOWS the object and never "
                  "hides it. A flip-book page tie is the same idea in "
                  "older keys (fb/fbf/fbm), kept as it is so a deck "
                  "saved here still opens correctly in an older "
                  "build."),
    "name": (str, "What to call this object in the Objects pane, the "
                  "Selection Pane of an exported .pptx, and anywhere "
                  "else it has to be listed. Absent means the object is "
                  "described by its kind and its content."),
    "fold": (str, "The folder of Layers this object is filed in, by its "
                  "name: a folder is there while an object names it. It "
                  "changes nothing on the slide. On a code box the number 1 "
                  "is its collapse instead (see `code`)."),
    "flow": (int, "1 on a logbook page's text box: it shows that page's "
                  "share of the deck's running text (`flow`), sits in the "
                  "margins and holds no words of its own."),
    "wrap": (str, "On a logbook's page, how the running text goes round "
                  "this object: 'square' (down both its sides, or the "
                  "side `wside` names), 'tb' (above and below only), "
                  "'behind' (the text runs over it) or 'front' (it covers "
                  "the text). Absent: square for a picture, figure, "
                  "chart, table, shape or code box; front for a text box "
                  "."),
    "wside": (str, "With `wrap` 'square': 'l' or 'r', the side the TEXT "
                   "goes, or 'big', whichever side has more room; absent "
                   "is both sides where each has room to read, as Word's "
                   "Square is."),
    "alt": (str, "What this picture SHOWS, for somebody who cannot see "
                 "it: it becomes the image's alt text in every rendered "
                 "page and its description in an exported .pptx. A "
                 "caption says what to think about the figure and is "
                 "read by everyone; alt text says what is in it and is "
                 "read instead of it."),
    "link": (dict, "What happens when this object is clicked while "
                   "presenting. An ALLOW-LISTED action, never a piece of "
                   "script: `to` is either \"url\" with an `href` "
                   "(http, https or mailto only) or \"slide\" with a "
                   "`sid` -- the target slide's durable name, so "
                   "reordering the deck cannot break the link the way a "
                   "slide NUMBER would; or \"script\" with an `id`, one "
                   "of the deck's `scripts`, run on the click."),
    "anim": (dict, "How this item arrives during playback. `type` names "
                   "the effect, one of `EFFECTS` below, and `dir` its "
                   "direction where it has any (a side it comes from, a "
                   "way round); absent is the effect's own first one, and "
                   "an effect the item cannot do, or this version does "
                   "not know, plays as a fade. `order` "
                   "says which build it belongs "
                   "to: items sharing an order arrive together, on one "
                   "click. A TEXT box may add `by` to arrive a piece at "
                   'a time: "para" is one click per bullet, or per line '
                   'you pressed Enter on; "sent" is one click per '
                   "sentence. The words are never split in the file -- "
                   "the pieces are cut when the slide is drawn -- so an "
                   "absent `by` means the whole box on one click, which "
                   "is what every deck written before text builds "
                   "existed already said. There is deliberately no "
                   "unit for a WRAPPED line: a wrapped line depends on "
                   "the box width and would change how many clicks the "
                   "slide takes when the box was resized."
                   " `sync` is the `fid` of a flip book on the same "
                   "slide whose figure k shows with piece k, on the same "
                   "click; the book then has no clicks of its own."
                   " `parts` is a list of build ORDERS, one per piece: "
                   "piece k arrives on the click of order parts[k], so "
                   "a bullet can share a click with a picture or have "
                   "other builds between it and the next bullet. Absent "
                   "means every piece on `order`, one click each; a "
                   "piece past the end of the list takes a click of its "
                   "own straight after the last one it names, and "
                   "`order` stays the earliest of them."
                   " `hl` 1 shows every piece from the start and lights "
                   "the piece each click is about; 2 hides the pieces "
                   "still to come and lights each one as it arrives."
                   " `dur` is how long the entrance takes, in seconds; "
                   "absent is the effect's own length."
                   " `casc` (a text box) is \"word\" or \"letter\": on "
                   "the click it arrives on -- or each piece's click -- "
                   "its words (or letters) arrive one after another by "
                   "themselves, `gap` seconds apart (0.02 to 1; absent "
                   "is 0.12 for a word, 0.04 for a letter), with its own "
                   "effect. It costs no clicks."
                   " `after` is a number of seconds, in tenths from 0.1 "
                   "to 60: this build "
                   "runs that long after the one before it, with no "
                   "click."),
    "out": (int, "The build ORDER on which this object GOES AWAY again. "
                 "Absent -- as in every deck written before it existed "
                 "-- means it stays. A PEER of `anim` rather than part "
                 "of it, because the commonest swap of all is \"this "
                 "picture is simply there, and that one replaces it on "
                 "the first click\", and an object that is simply there "
                 "has no `anim` to hang an exit off. An ORDER rather "
                 "than a stop, so a swap does not drift apart the "
                 "moment a flip book is added earlier on the slide. It "
                 "must be later than this object's own `anim.order` "
                 "when it has one, and one naming a build that no "
                 "longer exists is ignored, leaving the object on the "
                 "slide -- every unresolvable reference on a slide "
                 "fails open, so nothing ever vanishes for good. On a "
                 "code box it is the box's last output, and the click is "
                 "`outfx.at`."),
    "outfx": (dict, "How it leaves, on the click `out` names: `type` the "
                    "effect, one of `EFFECTS`, played going out; `dir` "
                    "the side it goes to, or the way round, as "
                    "`anim.dir`; `dur` seconds; and `after`, seconds "
                    "after what comes before it when it leaves by itself, "
                    "as `anim.after`. Absent is a short fade. `at`, on a "
                    "code box only, is the build order it leaves on."),
    "focus": ((dict, list),
              "What points this object out while it is on the slide, each on "
              "a click: one, or a list of them, of `{at, fx, after, stay, "
              "dur, color, t, w, k, c, r}`. `at` is the build order it "
              "claims a click with, as `out` is, and `fx` what it does: "
              "`zoom` (the page moves in on it), `lens` (Magnify), `spot` "
              "(Blur the rest), `glow`, `shine`, or on a code box `run`, "
              "which runs its code. The rest is absent when it is the "
              "default: `after` seconds after what is before it when it "
              "comes by itself (as `anim.after`), `stay` how many clicks it "
              "lasts (1; 0 is to the end of the slide), `dur` the seconds a "
              "zoom takes, `color` a glow's colour. It is on the whole "
              "object, or on a part of it: `t` `[from, to]`, the characters "
              "of its words, a formula counting as one (`w` the words "
              "themselves, `k` which of its pieces they are in when it "
              "arrives in pieces); `c` `[row, column, row, column]`, cells "
              "of a table, the first and the last; or `r` `[x, y, w, h]`, "
              "in shares of the object's own box. One before its object "
              "arrives does nothing. Afterwards the slide is as it was. A "
              ".pptx is without them."),
    "mk": (dict, "Drawings: this one is a mark, drawn on another object to "
                 "point it out: `{f, on, t, w, k, c, r, d, stay, p, b, q, s, "
                 "z, n}`. `f` is what it is: `circle`, `under`, `hl` (a "
                 "highlighter), `box`, `arrow`, `brace`, `rays`, `tick`, "
                 "`wrong`, `strike`, `cross` or `scrib`. `on` is the `oid` of "
                 "the object it is on, or a list of them for one mark round "
                 "several, and `t`, `w`, `k`, `c` and `r` the part of it, as "
                 "in `focus`. `d` is the side it is on (`l`, `r`, `t`, `b`; "
                 "absent is where there is room), `stay` how many clicks it "
                 "is there for (absent or 0 is to the end of the slide). A "
                 "mark is redrawn wherever what it is on goes, and is gone "
                 "when that is; `p` `[x, y, w, h]`, in shares of its "
                 "object's box, is where one put somewhere by hand stays. "
                 "The rest is the editor's own: `b` where it was last drawn, "
                 "in percent of the page, `q` the turn it has from its "
                 "object, `s` how thick a highlighter worked out to be and "
                 "`z` how many times that it was made, and `n` what its "
                 "unevenness is drawn from. The item is an ordinary drawing "
                 "all the same, and a reader that knows nothing of `mk` "
                 "draws it where it was."),
    "lh": ((int, float), "Text boxes and tables: the space a line takes, "
                         "as a multiple of the type size -- 1 is single, "
                         "1.5, 2 or any typed value from 0.5 to 3. "
                         "Absent is the default. A .pptx carries it as "
                         "lnSpc, both ways."),
    "pspace": ((int, float), "Text boxes: the space before each "
                             "paragraph after the first, in em of the "
                             "box's type size (shown in points), so it "
                             "grows with the type. A .pptx carries it as "
                             "spcBef, both ways."),
    "paft": ((int, float), "Text boxes: the space after each paragraph, "
                           "in em of the box's type size (shown in "
                           "points), added to the next one's space "
                           "before. A .pptx carries it as spcAft, both "
                           "ways."),
    "want": (str, "A figure frame's: what the layout slot it came from "
                  "is for -- picture, logo, bg (a background picture, "
                  "behind everything), table or chart. Empty, it says so, "
                  "and a click puts one there; laying a slide out puts "
                  "the slide's own pictures, tables and charts into the "
                  "slots for them."),
    "role": (str, "A text box's part in its layout: \"footer\" (a "
                  "placeholder footer) or \"num\" (the slide's own "
                  "number: {n} and {N} read the slide it is on). The "
                  "layout's, so a change of layout does not take it for "
                  "a title."),
    "posterT": ((int, float), "A clip's: the second its poster frame was "
                              "taken at, marked on the Clip pane's trim "
                              "bar."),
    "dec": (int, "1 when this picture carries no information -- a rule, "
                 "a texture, a logo already named in the text. It is "
                 "then marked decorative and skipped by a screen reader "
                 "rather than announced as an unlabelled image, which "
                 "is the correct answer for it and the wrong answer for "
                 "everything else."),
}

#: The kinds of thing that can sit on a slide, and what each one needs to
#: be renderable at all. Geometry is in percent of the page — x and w of
#: its width, y and h of its height — so a deck scales to any page size.
ANNOT_KINDS: dict[str, tuple[tuple[str, ...], str]] = {
    "text": (("x", "y"), "A text box. Auto-heights from its words, so it "
                         "has no required h. `bdc`, `bw` and `bds` are its "
                         "border, its weight and its dash, as every kind "
                         "with a border has them. With "
                         "`shape` it is that shape with words in it "
                         ": `fh` is its height, `fill`, `fillc`, "
                         "`grad` and `bgop` its fill, `bdc`, `bw` and `bds` "
                         "its outline (absent is the deck's line colour, "
                         "'none' is none), `adj` its handles, and `fit` is "
                         "'shrink', 'grow' or absent (fixed)."),
    "cell": (("x", "y"), "A frame showing a card from a notebook, named "
                         "by `ref`."),
    "rect": (("x", "y"), "A drawn shape; `shape` picks which one: absent "
                         "is a rectangle, else ellipse, triangle, diamond, "
                         "pentagon, hexagon, star, cross, arrow, heart, "
                         "cloud, bubble, lightning, exclaim, question, or "
                         "an open stroke that takes no fill: langle, "
                         "rangle, lbrace, rbrace, lbracket, rbracket; "
                         "or a line icon, ic-NAME (ic-check, ic-bulb, "
                         "...: the Icons gallery). Or one of "
                         "PowerPoint's preset shapes by PowerPoint's name "
                         "(roundRect, rightArrow, flowChartDecision, "
                         "wedgeRoundRectCallout, star5, ...), where "
                         "isoTriangle, rhombus, pentagonReg, hexagonReg, "
                         "heartShape and cloudShape are its triangle, "
                         "diamond, pentagon, hexagon, heart and cloud (those "
                         "names being the editor's older shapes). Or "
                         "`free`, a shape made by Merge shapes, whose "
                         "outline is its `rings`."),
    "image": (("x", "y"), "A placed picture, carried as a data URI. One "
                          "drawn from Mermaid text has `mmd`, one that "
                          "moves by itself `film`."),
    "video": (("x", "y"), "A video or audio clip. `vkey` names its bytes "
                          "in the deck's media store, `poster` is the "
                          "still shown before it plays (`posterT` the "
                          "second it was taken at, marked on the trim "
                          "bar), `trim` {s, e} the "
                          "seconds it plays between, `audio` 1 for a "
                          "sound-only clip; `ctrl`, `auto`, `loop` and "
                          "`mute` are its playback switches."),
    "web": (("x", "y"), "A live web page: `url` (http or https only) is "
                        "drawn as a sandboxed iframe, live in playback "
                        "and in an exported page; `wz` is the page's "
                        "zoom (25-300, %). `snap` is a picture of it, "
                        "kept in the deck (`snapAt` its date), which "
                        "stands in for it offline, in print and PDF, "
                        "and in a .pptx -- which has no shape for a "
                        "live page and leaves out a box without one."),
    "camera": (("x", "y"), "The computer's camera, live in its box on "
                           "the slide on screen, asked for when the box "
                           "is first shown. Only the box is stored, and "
                           "`flipH`, which mirrors it (a new camera box "
                           "starts mirrored). A thumbnail, a print, a PDF "
                           "and a .pptx draw a box that says Camera."),
    "code": (("x", "y"), "A box of code, coloured as its language: "
                         "`text` is the source and the only copy stored, "
                         "`lang` its language (python, r, julia, matlab, "
                         "sql, javascript and the rest; absent is Python), "
                         "`cth` its colours (jupyter, ghlight, vsdark, "
                         "monokai and the rest; absent is Junoview's own) "
                         "and `size` its type; `bgc`, `bdc` and `bw` its "
                         "box's background, border and border weight "
                         ", and `out` {ok, t, img} what its last "
                         "run printed, kept and drawn under the code -- "
                         "`img` its plots, [{k, w, h}], k a key in the "
                         "deck's `media`. `run` 1 makes it "
                         "runnable code (Insert > Runnable code): "
                         "Run down its side and its output under it; "
                         "without it a box that has an `out` or runs as "
                         "an animation step still runs, as in older "
                         "files, and any other is coloured "
                         "code that does not run. `fold` 1 shows it "
                         "collapsed to its first line with anything "
                         "on it (`foldAll` 1 does "
                         "when `fold` is the name of the folder it is in); "
                         "`folds` the lines, from 0, whose block is "
                         "collapsed under them; `foldOut` 1 "
                         "collapses its output. It "
                         "grows with its lines, so it has no required h, "
                         "and exports as a .pptx text box with a coloured "
                         "run a token."),
    "html": (("x", "y"), "A box of HTML, drawn as it renders: "
                         "`html` is the source and the only copy stored, "
                         "drawn in a sandboxed srcdoc iframe that never "
                         "has allow-same-origin, so it cannot reach the "
                         "deck, its storage or cookies. `js` 1 asks for "
                         "its scripts to run and `net` 1 for it to load "
                         "from https addresses; both are the author's "
                         "request, and they take effect only in a browser "
                         "that allowed that box's HTML (kept in the "
                         "browser, never in the deck). Without `net` a "
                         "Content-Security-Policy allows only what is "
                         "written in it. Sized by `w` and `h` in both "
                         "directions. A .pptx gets a picture of it, or "
                         "its source in a text box when no picture can "
                         "be made."),
    "arrow": (("x1", "y1", "x2", "y2"),
              "A line or arrow — two endpoints, not a box."),
    "draw": (("x", "y"), "A freehand stroke: a box plus points "
                         "normalised inside it (`pts`). `brush` is how it "
                         "is drawn -- `pencil`, `marker` or `hl` "
                         "(highlighter); absent is the pen -- `pw` the "
                         "pen's pressure at each point (0..1, absent for a "
                         "mouse), and `more` the other strokes of a drawing "
                         "joined from several, each `{pts, pw}` in "
                         "the same box. `sharp` draws straight lines "
                         "between the points instead of a curve through "
                         "them (a freeform from PowerPoint)."),
    "table": (("x", "y"), "Rows of plain strings, not HTML. A column "
                          "may say what it HOLDS in `ctype[i]` -- `t` "
                          "('num' or 'text', absent means read it from "
                          "the cells), `dp` decimals, `thou` a "
                          "thousands separator (`sep` its mark), `fmt` "
                          "'pct' or 'sci', `pre`/`suf` around each "
                          "number, `align` -- and from that follows how "
                          "it lines up and reads. `calc[i]` names a "
                          "footer function (sum, mean, min, max, "
                          "count) computed at draw time; `rules[i]` is "
                          "its conditional format ({kind: 'scale' | "
                          "'scale2' | 'above' | 'below' | 'between' | "
                          "'equals' | 'contains', at, to, color, color2, "
                          "fx: fill / 'ink' / 'bold'}); `groups` is "
                          "a spanning row above the header, a list of "
                          "{at, n, text}. `merge` is the merged cells, a "
                          "list of [row, col, rows, cols] regions whose "
                          "words are in the top-left cell; `fills` a "
                          "cell's own fill, rows of colours (or '') the "
                          "shape of `rows`; `inks` and `bolds` its own "
                          "text colour and weight, the same shape; "
                          "`tstyle` the table's look "
                          "(soft, accent, ink, warm or lines; absent is "
                          "plain), drawn from the deck's colours where "
                          "`band` (banded rows) and `first` (the first "
                          "column) say. `grid` 0 draws no lines, and "
                          "`lines` says which are drawn: h those across, "
                          "v those down, box only round it, or ends the "
                          "top, the bottom and under the header (absent "
                          "is all); `line` is their colour. `font` is its "
                          "typeface, `va` m or b sits the words in the "
                          "middle or at the bottom of a cell (absent is "
                          "the top), and `ins` [left, top, right, bottom] "
                          "is the room round them in percent of the "
                          "page's height. Merges, fills, lines, room, "
                          "place, typeface, bold cells and how a column "
                          "lines up travel in a .pptx both ways."),
    "chart": (("x", "y"), "A native chart: `ct` is its type (bar, hbar, "
                          "line, area, scatter, pie, doughnut, hist, box "
                          "or waterfall), "
                          "`cats`, and `series` [{name, ys, color}] "
                          "carry the numbers (`own` 1 marks a colour the "
                          "author picked, which wins even where it equals "
                          "the built-in palette's); `ref` links it to the "
                          "table card it was born from. A series may "
                          "add `axis` ('y2', read against a right-hand "
                          "axis), `trend` ('linear'), `ct` ('line', "
                          "drawn over the bars), `hide`, `err` (one "
                          "error per point), `band` ({lo, hi}) and `cols` "
                          "({category: colour}: the bar, point or slice of "
                          "that category in a colour of its own); the "
                          "chart may add `stack` (1 or 'pct'), `ylog`, "
                          "`labels`, and the axis titles `xlab`, "
                          "`ylab`, `y2lab` (xlab names the categories and "
                          "ylab the values, on a chart across the page "
                          "too). "
                          "`stack` is a bar, hbar or area chart's. A hist "
                          "or box chart's `ys` are raw values, a blank "
                          "cell null, and its `cats` are not drawn; a "
                          "waterfall's are steps, its first series' `tot` "
                          "[0, 1, ...] marking the rows that are totals "
                          "(with a null value, the running total). "
                          "`legpos` is where the legend stands (top, "
                          "right, left, inside; bottom or absent is the "
                          "bottom, `leg` 0 none). `ymin`, `ymax`, "
                          "`y2min`, `y2max`, `xmin`, `xmax` are axis "
                          "limits (absent is automatic), `xlog` a "
                          "scatter's logarithmic horizontal axis. `bins` "
                          "(how many) or `binw` (how wide) is a hist's, "
                          "absent automatic; `hole` a doughnut's, 10 to "
                          "90 per cent; `rev` an hbar's, the first "
                          "category at the bottom; `mean` a box's, a "
                          "cross at each mean; `wfc` {up, down, tot} a "
                          "waterfall's own colours. "
                          "In a step of its `states` a series with no `ys` "
                          "has the numbers of the series of its name in the "
                          "chart before."),
    "flip": (("x", "y"), "A flip book: several figures stepped through "
                         "in place. `frames` is its pages, each {src, "
                         "okey} (a picture), {ref, part} (a notebook "
                         "card) or {own: 1} -- a blank leaf whose "
                         "picture is an object of its own on the slide, "
                         "tied to this page by fb/fbf."),
}


# --------------------------------------------------------------------------
# the validator
# --------------------------------------------------------------------------

def _kind_of(a: Any) -> str:
    k = a.get("k")
    return k if isinstance(k, str) else ""


def _check_keys(obj: dict, table: dict, path: str,
                out: list[Problem]) -> None:
    """Type-check the keys we know, and note the ones we do not.

    An unknown key is a warning, never an error: this format has grown by
    adding keys, older files carry keys that have since been retired, and
    a hand-edited deck with one stray field should still be reported as
    basically fine.
    """
    for key, val in obj.items():
        if not isinstance(key, str):
            out.append(Problem(path, "error",
                               f"key {key!r} is not a string"))
            continue
        spec = table.get(key)
        if spec is None:
            out.append(Problem(f"{path}.{key}", "warn",
                               "not a key this version knows about"))
            continue
        want = spec[0]
        # a bool is an int to isinstance, and never a measurement (a flag,
        # whose type is int alone, may be one)
        if not isinstance(val, want) or (want == (int, float)
                                         and isinstance(val, bool)):
            names = (want.__name__ if isinstance(want, type)
                     else "/".join(t.__name__ for t in want))
            out.append(Problem(f"{path}.{key}", "error",
                               f"should be {names}, "
                               f"got {type(val).__name__}"))


def _check_annot(a: Any, path: str, out: list[Problem]) -> None:
    if not isinstance(a, dict):
        out.append(Problem(path, "error",
                           f"should be an object, got {type(a).__name__}"))
        return
    kind = _kind_of(a)
    if not kind:
        out.append(Problem(f"{path}.k", "error",
                           "every item needs a kind"))
        return
    spec = ANNOT_KINDS.get(kind)
    if spec is None:
        out.append(Problem(f"{path}.k", "warn",
                           f"{kind!r} is not a kind this version draws"))
        return
    for field in spec[0]:
        if not _num(a.get(field)):
            out.append(Problem(f"{path}.{field}", "error",
                               f"a {kind} needs a numeric {field}"))
    # geometry is a percentage of the page. Outside 0..100 is legal --
    # an item parked off-page is a supported state, and the editor marks
    # it rather than forbidding it -- but wildly outside means someone
    # has stored pixels, which is the mistake worth catching.
    for field in ("x", "y", "w", "h", "x1", "y1", "x2", "y2"):
        v = a.get(field)
        if _num(v):
            if v < -1000 or v > 1000:
                out.append(Problem(f"{path}.{field}", "warn",
                                   f"{_said(v)} looks like pixels; geometry "
                                   "is a percentage of the page"))
        elif isinstance(v, bool) and field not in spec[0]:
            out.append(Problem(f"{path}.{field}", "error",
                               "should be a number, got bool"))
    if kind == "cell" and a.get("ref") is not None:
        if not isinstance(a.get("ref"), str):
            out.append(Problem(f"{path}.ref", "error",
                               "a frame's ref names a card, as a string"))
    for field in ("color", "fillc", "bgc", "txcol", "bgcol"):
        v = a.get(field)
        if isinstance(v, str) and v.startswith("@") and len(v) < 2:
            out.append(Problem(f"{path}.{field}", "error",
                               "a token reference needs a name after @"))
    _check_effects(a, path, out)
    _check_pointing(a, path, out)
    if kind == "chart":
        _check_chart(a, path, out)
    if kind in ("chart", "rect", "text"):
        _check_steps(a, path, out)


#: what a focus does (15-annotations.js FOCUS_FX) and the marks there are
#: (48q-marks.js MARKS)
FOCUSES = ("zoom", "lens", "spot", "glow", "shine", "run")
MARKS = ("circle", "under", "hl", "box", "arrow", "brace", "rays", "tick",
         "wrong", "strike", "cross", "scrib")


def _check_part(x: dict, path: str, out: list[Problem]) -> None:
    """Which part of an object is pointed out: its words, its cells or a box
    in it."""
    for key, n in (("t", 2), ("c", 4), ("r", 4)):
        v = x.get(key)
        if v is not None and not (isinstance(v, list) and len(v) == n
                                  and all(_num(i) for i in v)):
            out.append(Problem(f"{path}.{key}", "error",
                               f"should be a list of {n} numbers"))
    stay = x.get("stay")
    if stay is not None and (not _num(stay) or stay < 0):
        out.append(Problem(f"{path}.stay", "error",
                           "should be how many clicks it stays, or 0"))


def _check_pointing(a: dict, path: str, out: list[Problem]) -> None:
    """What points an object out (`focus`), and a drawing that is a mark on
    one (`mk`)."""
    f = a.get("focus")
    for i, x in enumerate(f if isinstance(f, list) else [f]):
        if x is None:
            continue
        at = f"{path}.focus[{i}]" if isinstance(f, list) else f"{path}.focus"
        if not isinstance(x, dict):
            if isinstance(f, list):
                out.append(Problem(at, "error", "should be an object, got "
                                   f"{type(x).__name__}"))
            continue
        if not _num(x.get("at")):
            out.append(Problem(f"{at}.at", "error",
                               "should be the build order it comes on"))
        if x.get("fx") not in FOCUSES:
            out.append(Problem(f"{at}.fx", "warn",
                               f"{_said(x.get('fx'))} is not one this "
                               "version has; it does nothing"))
        elif x["fx"] == "run" and _kind_of(a) != "code":
            out.append(Problem(f"{at}.fx", "warn",
                               "only a code box has code to run"))
        for k in ("after", "dur"):
            if k in x and not _num(x[k]):
                out.append(Problem(f"{at}.{k}", "error",
                                   "should be a number of seconds"))
        _check_part(x, at, out)
    m = a.get("mk")
    if not isinstance(m, dict):
        return
    if _kind_of(a) != "draw":
        out.append(Problem(f"{path}.mk", "warn", "only a drawing is a mark"))
        return
    if m.get("f") not in MARKS:
        out.append(Problem(f"{path}.mk.f", "warn",
                           f"{_said(m.get('f'))} is not a mark this version "
                           "draws; it is a drawing like any other"))
    on = m.get("on")
    if not on or not (isinstance(on, str) or isinstance(on, list) and all(
            isinstance(i, str) for i in on)):
        out.append(Problem(f"{path}.mk.on", "error",
                           "should be the oid of what it is on, or a list "
                           "of them"))
    p = m.get("p")
    if p is not None and not (isinstance(p, list) and len(p) == 4
                              and all(_num(i) for i in p)):
        out.append(Problem(f"{path}.mk.p", "error",
                           "should be a list of 4 numbers"))
    _check_part(m, f"{path}.mk", out)


#: how a step of `states` comes, whatever it is a step of
STEP_COMES = frozenset(("dur", "after", "on", "first", "at"))
#: what a step of an equation or a shape may say (47f-item-steps.js)
ITEM_STEP_KEYS = STEP_COMES | frozenset((
    "k", "shape", "adj", "rings", "x", "y", "w", "h", "rot", "flipH",
    "flipV", "op", "fill", "fillc", "grad", "fp", "color", "sw", "style",
    "shadow", "glow", "soft", "refl", "rad", "blend", "text", "html", "md",
    "maths", "size", "font", "b", "i", "u", "strike", "align", "list", "lh",
    "pspace", "paft", "ind",
    "arc", "bg", "bgc", "bgop", "bdc", "bw", "bds", "fh", "fit", "va", "ins",
    "ncol", "cgap", "nowrap", "tab", "mar", "tmar", "mind", "lcol", "lsz",
    "lstart", "txop", "chs", "tol", "tsh", "tgl", "tgr", "tul", "tcs",
    "warp"))
#: the types 47b-chart-types.js draws, and where a legend can stand
CHART_TYPES = ("bar", "hbar", "line", "area", "scatter", "pie", "doughnut",
               "hist", "box", "waterfall")
CHART_LEGENDS = ("top", "right", "bottom", "left", "inside")
#: what a step of a chart may say (47c-chart-steps.js)
CHART_STEP_KEYS = STEP_COMES | frozenset((
    "ct", "cats", "series", "title", "xlab", "ylab", "y2lab", "ylog", "xlog",
    "ymin", "ymax", "y2min", "y2max", "xmin", "xmax", "stack", "labels",
    "leg", "legpos", "bins", "binw", "hole", "rev", "mean", "wfc"))


def _check_steps(a: dict, path: str, out: list[Problem]) -> None:
    """What a chart, an equation, a shape or a text box turns into, and the
    code that made it."""
    chart = _kind_of(a) == "chart"
    keys = CHART_STEP_KEYS if chart else ITEM_STEP_KEYS
    steps = a.get("states")
    if steps is not None and not isinstance(steps, list):
        out.append(Problem(f"{path}.states", "error",
                           f"should be a list, got {type(steps).__name__}"))
    for i, st in enumerate(steps if isinstance(steps, list) else ()):
        at = f"{path}.states[{i}]"
        if not isinstance(st, dict):
            out.append(Problem(at, "error", "should be an object, got "
                               f"{type(st).__name__}"))
            continue
        for k in st:
            if k not in keys:
                out.append(Problem(f"{at}.{k}", "warn",
                                   "not something a step of it says"))
        if chart:
            _check_chart(st, at, out)
        else:
            _check_item_step(st, at, out)
        for k in ("dur", "after", "at"):
            if st.get(k) is not None and not _num(st[k]):
                out.append(Problem(f"{at}.{k}", "error",
                                   "should be a number"))
        if i and st.get("first"):
            out.append(Problem(f"{at}.first", "warn",
                               "only the first step can be the one it "
                               "arrives as"))
    gen = a.get("gen")
    if gen is None:
        return
    if not isinstance(gen, dict) or not isinstance(gen.get("src"), str):
        out.append(Problem(f"{path}.gen", "error",
                           "the code of its steps is an object with its "
                           "`src`"))
    elif gen.get("lang") not in ("javascript", "python"):
        out.append(Problem(f"{path}.gen.lang", "warn",
                           f"{_said(gen.get('lang'))} is not a language "
                           "this version runs"))
    for k in ("eg", "of", "is"):
        if isinstance(gen, dict) and not isinstance(gen.get(k, ""), str):
            out.append(Problem(f"{path}.gen.{k}", "warn",
                               "should be a string"))


def _check_item_step(st: dict, path: str, out: list[Problem]) -> None:
    """A step of anything but a chart: its place and size, where it has
    its own (null for one it does without), and its look."""
    if st.get("k") not in (None, "rect", "text"):
        out.append(Problem(f"{path}.k", "error",
                           f"{_said(st['k'])} is not something a shape, an "
                           "equation or a text box turns into"))
    for k in ("x", "y", "w", "h", "fh", "rot", "size"):
        v = st.get(k)
        if v is not None and not _num(v):
            out.append(Problem(f"{path}.{k}", "error",
                               "should be a number"))
        elif _num(v) and k in "xywh" and abs(v) > 1000:
            out.append(Problem(f"{path}.{k}", "warn",
                               f"{_said(v)} looks like pixels; geometry "
                               "is a percentage of the page"))
    _check_effects(st, path, out)


def _check_chart(a: dict, path: str, out: list[Problem]) -> None:
    """A chart's type, its legend and its axis limits. A type this version
    does not know is drawn as bars, so it is a warning."""
    ct = a.get("ct")
    if ct is not None and ct not in CHART_TYPES:
        out.append(Problem(f"{path}.ct", "warn",
                           f"{_said(ct)} is not a chart type this version "
                           "draws"))
    lp = a.get("legpos")
    if lp is not None and lp not in CHART_LEGENDS:
        out.append(Problem(f"{path}.legpos", "warn",
                           f"{_said(lp)} is not a place for a legend"))
    for k in ("ymin", "ymax", "y2min", "y2max", "xmin", "xmax", "bins",
              "binw", "hole"):
        if a.get(k) is not None and not _num(a[k]):
            out.append(Problem(f"{path}.{k}", "error",
                               "should be a number"))
    for lo, hi in (("ymin", "ymax"), ("y2min", "y2max"), ("xmin", "xmax")):
        if _num(a.get(lo)) and _num(a.get(hi)) and a[lo] >= a[hi]:
            out.append(Problem(f"{path}.{lo}", "warn",
                               f"is not below {hi}, so neither is used"))
    series = a.get("series")
    for i, se in enumerate(series if isinstance(series, list) else ()):
        cols = se.get("cols") if isinstance(se, dict) else None
        if cols is None:
            continue
        at = f"{path}.series[{i}].cols"
        if not isinstance(cols, dict):
            out.append(Problem(at, "error", "should be an object, a colour "
                               "for each category that has its own"))
        elif not all(isinstance(c, str) for c in cols.values()):
            out.append(Problem(at, "warn", "a colour should be a string"))


def _num(v: Any) -> TypeGuard[int | float]:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _said(v: Any) -> str:
    """A value as a message says it. Python refuses to write out an int of
    more than 4,300 digits, and reporting one must not raise."""
    try:
        return repr(v)
    except ValueError:
        return "a number thousands of digits long"


#: the shadow presets the deck draws (20-notes-and-tables.js SHADOWS)
_BLENDS = frozenset((
    "multiply", "screen", "overlay", "darken", "lighten", "color-dodge",
    "color-burn", "hard-light", "soft-light", "difference", "exclusion",
    "hue", "saturation", "color", "luminosity"))
#: The ways in and out (`anim.type`, `outfx.type`), as the editor lists them
#: (48a-effects.js), each with the directions it has, its own first: `l`,
#: `r`, `t`, `b` and the corners are sides, `x` side to side, `y` up and
#: down, `c` clockwise and `a` the other way.
EFFECTS: dict[str, tuple[str, ...]] = {
    "appear": (), "fade": (), "rise": ("b", "t", "l", "r"), "zoom": (),
    "slide": ("l", "r", "t", "b", "tl", "tr", "bl", "br"),
    "wipe": ("l", "r", "t", "b"), "draw": (), "split": ("x", "y"),
    "iris": (), "clock": ("c", "a"),
    "pop": (), "drop": (), "swing": (), "spin": ("c", "a"),
    "roll": ("l", "r"), "flip": ("x", "y"), "turn": ("l", "r", "t", "b"),
    "blur": (), "neon": (), "dust": ("r", "l"), "bits": (),
    "type": (), "code": (), "count": ()}

_SHADOW_NAMES = ("soft", "hard", "lift")


#: the shapes 20c-text-shapes.js draws, the underlines and the capitals
TEXT_SHAPES = ("arch", "circle", "wave", "flag", "rise", "peak", "stairs",
               "bulge", "fan", "persp")
UNDERLINES = ("single", "double", "thick", "dotted", "dashed", "wavy")
CAPITALS = ("small", "all")


def _check_words(a: dict, path: str, out: list[Problem]) -> None:
    """A text box's gradient, underline, capitals and shape."""
    g = a.get("tgr")
    if isinstance(g, dict):
        if not _num(g.get("a")):
            out.append(Problem(f"{path}.tgr.a", "error",
                               "should be a number of degrees"))
        s = g.get("s")
        if not (isinstance(s, list) and 2 <= len(s) <= 6 and all(
                isinstance(q, list) and len(q) == 2 and _num(q[0])
                and isinstance(q[1], str) and q[1] != "@" for q in s)):
            out.append(Problem(f"{path}.tgr.s", "error",
                               "should be 2 to 6 of [place, colour]"))
    u = a.get("tul")
    if isinstance(u, dict):
        if u.get("k") not in UNDERLINES:
            out.append(Problem(f"{path}.tul.k", "warn",
                               f"{_said(u.get('k'))} is not an underline "
                               "this version has; it is drawn plain"))
        if u.get("c", "") == "@" or not isinstance(u.get("c", ""), str):
            out.append(Problem(f"{path}.tul.c", "error",
                               "should be a colour or a token reference"))
    c = a.get("tcs")
    if isinstance(c, str) and c not in CAPITALS:
        out.append(Problem(f"{path}.tcs", "warn",
                           f"{_said(c)} is not a kind of capitals"))
    w = a.get("warp")
    if not isinstance(w, dict):
        return
    if w.get("k") and w["k"] not in TEXT_SHAPES:
        out.append(Problem(f"{path}.warp.k", "warn",
                           f"{_said(w['k'])} is not a shape this version "
                           "draws; the words are straight"))
    for k in ("v", "n", "p", "gr", "ga", "sp"):
        if k in w and not _num(w[k]):
            out.append(Problem(f"{path}.warp.{k}", "error",
                               "should be a number"))


def _check_effects(a: dict, path: str, out: list[Problem]) -> None:
    """A picture's corrections (`pfx`), a shadow and a gradient
    (`grad`). Reports only: it never changes the item and never raises."""
    pfx = a.get("pfx")
    if pfx is not None:
        if not isinstance(pfx, dict):
            out.append(Problem(f"{path}.pfx", "error",
                               "a picture's corrections are an object"))
        else:
            for k in ("b", "c"):
                v = pfx.get(k)
                if v is None:
                    continue
                if not _num(v):
                    out.append(Problem(f"{path}.pfx.{k}", "error",
                                       "should be a number"))
                elif v < -100 or v > 100:
                    out.append(Problem(f"{path}.pfx.{k}", "warn",
                                       f"{_said(v)} is outside -100..100"))
            s = pfx.get("s")
            if s is not None and (not _num(s) or s < 0 or s > 400):
                out.append(Problem(f"{path}.pfx.s", "warn",
                                   f"{_said(s)} is outside 0..400"))
            g = pfx.get("g")
            if g is not None and g not in (0, 1):
                out.append(Problem(f"{path}.pfx.g", "warn",
                                   "greyscale is 1, or absent"))
            # blur, sharpen, recolour, the see-through colour
            for k, top in (("bl", 60), ("sh", 100), ("tt", 100)):
                v = pfx.get(k)
                if v is not None and (not _num(v) or v < 0 or v > top):
                    out.append(Problem(f"{path}.pfx.{k}", "warn",
                                       f"{_said(v)} is outside 0..{top}"))
            du = pfx.get("du")
            if du is not None and not (isinstance(du, list) and len(du) == 2
                                       and all(isinstance(c, str)
                                               for c in du)):
                out.append(Problem(f"{path}.pfx.du", "warn",
                                   "a recolour is two colours"))
            tc = pfx.get("tc")
            if tc is not None and not isinstance(tc, str):
                out.append(Problem(f"{path}.pfx.tc", "warn",
                                   "the see-through colour is a colour"))
    # a blend the page knows, and a fill that is a picture or a pattern
    bl = a.get("blend")
    if isinstance(bl, str) and bl not in _BLENDS:
        out.append(Problem(f"{path}.blend", "warn",
                           f"{bl!r} is not a blend this version draws"))
    fps = a.get("fps")
    for at, fp in [("fp", a.get("fp")), *(
            (f"fps.{k}", v) for k, v in (
                fps.items() if isinstance(fps, dict) else ()))]:
        if isinstance(fp, dict) and fp.get("k") not in ("pic", "pat"):
            out.append(Problem(f"{path}.{at}.k", "warn",
                               f"{_said(fp.get('k'))} is not a fill: pic "
                               "or pat"))
    sh = a.get("shadow")
    if isinstance(sh, str):
        if sh not in _SHADOW_NAMES:
            out.append(Problem(f"{path}.shadow", "warn",
                               f"{sh!r} is not a shadow this version draws"))
    elif isinstance(sh, dict):
        for k in ("ang", "d", "b", "a"):
            if k in sh and not _num(sh[k]):
                out.append(Problem(f"{path}.shadow.{k}", "error",
                                   "should be a number"))
        al = sh.get("a")
        if _num(al) and not 0 <= al <= 1:
            out.append(Problem(f"{path}.shadow.a", "warn",
                               f"{_said(al)} is outside 0..1"))
        if sh.get("c") == "@":
            out.append(Problem(f"{path}.shadow.c", "error",
                               "a token reference needs a name after @"))
    elif sh is not None:
        out.append(Problem(f"{path}.shadow", "error",
                           "a shadow is a preset's name or the shadow's "
                           "own numbers"))
    # what a handout shows of it
    hoh = a.get("hoh")
    if isinstance(hoh, str) and hoh not in ("box", "out", "words"):
        out.append(Problem(f"{path}.hoh", "warn",
                           f"{hoh!r} is not a way of hiding this version "
                           "knows"))
    # how it arrives, and how it leaves
    for key in ("anim", "outfx"):
        fx = a.get(key)
        if not isinstance(fx, dict):
            continue
        t, d = fx.get("type"), fx.get("dir")
        if t is not None and t not in EFFECTS:
            out.append(Problem(f"{path}.{key}.type", "warn",
                               f"{t!r} is not an effect this version has; "
                               "it plays as a fade"))
        elif d is not None and d not in EFFECTS[t or "fade"]:
            out.append(Problem(f"{path}.{key}.dir", "warn",
                               f"{t or 'fade'} has no direction {d!r}"))
        for k in ("dur", "after"):
            if k in fx and not _num(fx[k]):
                out.append(Problem(f"{path}.{key}.{k}", "error",
                                   "should be a number of seconds"))
    # the words' effects
    chs = a.get("chs")
    if _num(chs) and not -0.5 <= chs <= 2:
        out.append(Problem(f"{path}.chs", "warn",
                           f"{_said(chs)} is outside -0.5..2"))
    for fx, keys in (("tol", ("w",)), ("tsh", ("ang", "d", "b", "a")),
                     ("tgl", ("b", "a"))):
        got = a.get(fx)
        if not isinstance(got, dict):
            continue
        for k in keys:
            if not _num(got.get(k)):
                out.append(Problem(f"{path}.{fx}.{k}", "error",
                                   "should be a number"))
        if fx != "tsh" and not isinstance(got.get("c"), str):
            out.append(Problem(f"{path}.{fx}.c", "error",
                               "should be a colour or a token reference"))
        if got.get("c") == "@":
            out.append(Problem(f"{path}.{fx}.c", "error",
                               "a token reference needs a name after @"))
    # its glow and its reflection, whose other numbers have a default
    for fx, need in (("glow", "b"), ("refl", "s")):
        got = a.get(fx)
        if not isinstance(got, dict):
            continue
        for k in "basd":
            if (k == need or k in got) and not _num(got.get(k)):
                out.append(Problem(f"{path}.{fx}.{k}", "error",
                                   "should be a number"))
        if got.get("c") == "@":
            out.append(Problem(f"{path}.{fx}.c", "error",
                               "a token reference needs a name after @"))
    _check_words(a, path, out)
    # a code walkthrough's steps
    walk = a.get("walk")
    if isinstance(walk, dict):
        steps = walk.get("s")
        if not isinstance(steps, list):
            out.append(Problem(f"{path}.walk.s", "error",
                               "should be the list of its steps"))
            steps = []
        for i, st in enumerate(steps):
            if not isinstance(st, dict):
                out.append(Problem(f"{path}.walk.s[{i}]", "error",
                                   "a step is an object"))
                continue
            for k in ("l", "t"):
                if k in st and not isinstance(st[k], str):
                    out.append(Problem(f"{path}.walk.s[{i}].{k}", "error",
                                       "should be text"))
        if "r" in walk and not _num(walk["r"]):
            out.append(Problem(f"{path}.walk.r", "error",
                               "should be a number of lines"))
        if a.get("k") != "code":
            out.append(Problem(f"{path}.walk", "warn",
                               "only a code box has a walkthrough"))
    # the text a picture is drawn from
    mmd = a.get("mmd")
    if isinstance(mmd, dict):
        if not isinstance(mmd.get("t"), str) or not mmd["t"].strip():
            out.append(Problem(f"{path}.mmd.t", "error",
                               "should be the diagram's Mermaid text"))
        marks = mmd.get("c")
        if marks is not None and not (isinstance(marks, list) and all(
                isinstance(m, list) and len(m) == 2
                and all(isinstance(v, str) for v in m) for m in marks)):
            out.append(Problem(f"{path}.mmd.c", "error",
                               "should be a list of [colour, name]"))
        if a.get("k") != "image":
            out.append(Problem(f"{path}.mmd", "warn",
                               "only a picture is drawn from Mermaid text"))
    # an animated drawing
    film = a.get("film")
    if isinstance(film, dict):
        if not isinstance(film.get("d"), str) or not film["d"]:
            out.append(Problem(f"{path}.film.d", "error",
                               "should be what was drawn, packed as text"))
        words = film.get("s")
        if not isinstance(words, list) or not all(
                isinstance(w, str) for w in words):
            out.append(Problem(f"{path}.film.s", "error",
                               "should be a list of words and colours"))
        for k in ("n", "h", "dur", "rep", "still"):
            if (k in film or k == "n") and not _num(film.get(k)):
                out.append(Problem(f"{path}.film.{k}", "error",
                                   "should be a number"))
        stops = film.get("stops")
        if stops is not None and not (isinstance(stops, list) and all(
                _num(v) and 0 <= v <= 1 for v in stops)):
            out.append(Problem(f"{path}.film.stops", "error",
                               "should be a list of numbers from 0 to 1"))
        if a.get("k") != "image":
            out.append(Problem(f"{path}.film", "warn",
                               "only a picture is an animated drawing"))
    # the sliders on the slide of a drawing or of code
    rows = a.get("sliders")
    if isinstance(rows, list):
        for i, x in enumerate(rows):
            at = f"{path}.sliders[{i}]"
            if not isinstance(x, dict):
                out.append(Problem(at, "error", "a slider is an object"))
                continue
            if not isinstance(x.get("n"), str) or not x["n"]:
                out.append(Problem(f"{at}.n", "error",
                                   "should be a value's name in the code"))
            for k in ("lo", "hi", "step"):
                if k in x and not _num(x[k]):
                    out.append(Problem(f"{at}.{k}", "error",
                                       "should be a number"))
            opts = x.get("opts")
            if opts is not None and not (isinstance(opts, list) and all(
                    isinstance(v, str) for v in opts)):
                out.append(Problem(f"{at}.opts", "error",
                                   "should be a list of words"))
            if "label" in x and not isinstance(x["label"], str):
                out.append(Problem(f"{at}.label", "error", "should be text"))
        if a.get("k") != "code" and not isinstance(film, dict):
            out.append(Problem(f"{path}.sliders", "warn",
                               "only an animated drawing or a code box has "
                               "sliders"))
    # what a shape's handles were dragged to
    adj = a.get("adj")
    if isinstance(adj, dict):
        for k, v in adj.items():
            if not _num(v):
                out.append(Problem(f"{path}.adj.{k}", "error",
                                   "should be a number"))
    gr = a.get("grad")
    if gr is not None:
        if not isinstance(gr, dict):
            out.append(Problem(f"{path}.grad", "error",
                               "a gradient is an object"))
            return
        stops = gr.get("stops")
        if stops is not None:
            good = (isinstance(stops, list) and len(stops) >= 2
                    and all(isinstance(st, dict) and _num(st.get("o"))
                            and isinstance(st.get("c"), str)
                            for st in stops))
            if not good:
                out.append(Problem(f"{path}.grad.stops", "warn",
                                   "a gradient needs at least two stops, "
                                   "each with a number `o` and a colour "
                                   "`c`"))
            for j, st in enumerate(stops if isinstance(stops, list) else []):
                if isinstance(st, dict) and st.get("c") == "@":
                    out.append(Problem(f"{path}.grad.stops[{j}].c", "error",
                                       "a token reference needs a name "
                                       "after @"))
        t = gr.get("type")
        if t is not None and t not in ("linear", "radial"):
            out.append(Problem(f"{path}.grad.type", "warn",
                               f"{t!r} is not linear or radial"))


def _check_slide(s: Any, path: str, out: list[Problem]) -> None:
    if not isinstance(s, dict):
        out.append(Problem(path, "error",
                           f"should be an object, got {type(s).__name__}"))
        return
    _check_keys(s, SLIDE_KEYS, path, out)
    lay = s.get("layout")
    if isinstance(lay, str) and lay not in LAYOUTS:
        out.append(Problem(f"{path}.layout", "error",
                           f"{lay!r} is not a layout "
                           f"({', '.join(sorted(LAYOUTS))})"))
    elif isinstance(lay, str) and isinstance(s.get("panes"), list):
        want = LAYOUTS[lay]
        got = len(s["panes"])
        if got != want:
            # a warning: as_presentations pads and truncates on load, so
            # this file will open -- it just will not open as written
            out.append(Problem(f"{path}.panes", "warn",
                               f"{lay} has {want} panes, this has {got}; "
                               "it will be padded or truncated on load"))
    # (anything but a list is reported above, and never raised on)
    annots = s.get("annots")
    for i, a in enumerate(annots if isinstance(annots, list) else []):
        _check_annot(a, f"{path}.annots[{i}]", out)


def validate_deck(obj: Any) -> list[Problem]:
    """Report everything wrong with one deck, or with a list of them.

    Accepts the same shapes :func:`as_presentations` does (a list of
    decks, ``{"presentations": [...]}``, or a single deck), because
    whichever of those a file happened to hold is what the caller has.

    Returns an empty list when there is nothing to say. Never raises, and
    never modifies what it is given.

    A saved file's own JSON as it was parsed, with each long string
    written once (``"junoview": 2``), is checked as the decks it holds:
    the strings are put back where they are used in a copy first, so what
    is checked is a picture's ``src``, not the name the file writes in its
    place. A damaged table is reported, never raised.
    """
    out: list[Problem] = []
    if is_packed(obj):
        try:
            obj = unpack(copy.deepcopy(obj))
        except Exception as e:      # "never raises", whatever the file
            return [Problem("", "error",
                            f"the file's long strings cannot be read: {e}")]
    if isinstance(obj, dict) and isinstance(obj.get("presentations"), list):
        decks = obj["presentations"]
        base = "presentations"
    elif isinstance(obj, list):
        decks = obj
        base = ""
    elif isinstance(obj, dict):
        decks = [obj]
        base = ""
    else:
        return [Problem("", "error",
                        "a deck file is an object or a list of them, "
                        f"not {type(obj).__name__}")]

    for i, p in enumerate(decks):
        path = f"{base}[{i}]" if base else f"[{i}]"
        if not isinstance(p, dict):
            out.append(Problem(path, "error",
                               f"should be an object, "
                               f"got {type(p).__name__}"))
            continue
        _check_keys(p, DECK_KEYS, path, out)
        if p.get("kind") in ("view", "collection"):
            # a view or a collection carries no slides by design, and
            # says so with an empty list rather than by omission
            continue
        slides = p.get("slides")
        if not isinstance(slides, list):
            out.append(Problem(f"{path}.slides", "error",
                               "a deck needs a list of slides"))
            continue
        for j, s in enumerate(slides):
            _check_slide(s, f"{path}.slides[{j}]", out)
    return out
