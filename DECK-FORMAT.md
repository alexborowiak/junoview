# The deck format

[← back to the README](README.md) · [architecture](ARCHITECTURE.md) · [how to write code here](AGENTS.md)

A deck is JSON. It travels in three places — a notebook's
`metadata.semantic.presentations`, a `<notebook>.deck.json` sidecar, or
the app's project file — and `junoview.notebook.presentations`
normalises all three into the one shape described here.

**Two functions, deliberately opposite.** `as_presentations` *coerces*
and never complains: it rebuilds a deck field by field, drops what it
does not recognise and skips what it cannot use, which is why a deck
saved months ago still opens. `deck_schema.validate_deck` *complains*
and never changes anything: it reports every problem it can find and
returns them as a list. Neither raises.

The tables in `src/junoview/notebook/deck_schema.py` are the schema;
this file is prose over the same list, and `tests/test_deck_schema.py`
checks the two agree.

## The file

A saved presentation is `name.junoview.html`: a real HTML page (the
name, what it holds, *Open in Junoview*) with its data in one
`<script type="application/json">` block, whose `id` says the form of
the data: `junoview-data-2` for form 2, `junoview-data` for form 1. A
bare `name.junoview` is the same JSON with no page round it. The data
is one object:

- `junoview` — the form the file is written in: `2`, or `1` for a file
  from before form 2 (or written with *File size › Write each picture
  once* off).
- `presentations` (form 1) or `decks` (form 2) — the decks, each as
  described below. A file holds one; a project's download holds its
  files and then its record.
- `history` — the versions the file carries, by deck name:
  `{v, head, br, versions, pool, big}` — each version's deck with its
  slides taken out, every distinct slide once in `pool`, every string
  over 8192 characters once in `big` and named in the pool by NUL +
  `jvf<n>`. A version's entry `e` is `{id, at, why, n, len}` and, where
  it has them, `p` (the version it comes from), `br` (its branch), `nm`
  (its name), `mk` (a checkpoint) and `mg`: `[{v, s}]`, the
  version `v` that the slide `s` (its `sid`) was merged from to make
  this one. What a file carries of its versions is *File size › The
  versions a file carries*: every version with every picture;
  every version without the pictures that are no longer in the
  presentation (the default); or no `history` at all. Under the default
  a picture the presentation no longer holds is written as a small
  placeholder picture in place of its bytes:
  `data:image/svg+xml;jvp=<name>;base64,<the same SVG every time>`, an
  SVG with no size of its own that says, in words, that the picture was
  not kept with this version of the file. `<name>` is the picture's
  name in the browser's version store (`i` + its length in base 36 +
  `-` + the SHA-256 of its characters), so a browser that still holds
  that picture puts it back when the file's versions are taken in.
  Readers need do nothing with it: it is an ordinary picture, and the
  rest of the version (every box's place, size, crop and words, every
  long string that is not a picture) is written as it was.
- `strings` — form 2 only: the file's long strings, each written once.

**A file in a project's folder names the project's pictures**.
A project kept as a folder on disk writes each picture of the project
as its own file (`images/plot.png`), and a presentation's file in that
folder writes, in place of a picture that is exactly a file of the
project (an item with `pf`), a small reference picture:
`data:image/svg+xml;jvpf=<the file's id>;base64,<an SVG>`. The SVG says,
in words, which picture of the project it stands for and where the
project keeps it, so a file opened on its own shows what is missing and
why. Junoview puts the pictures back when the project is opened (from
the folder's own picture files). Only the folder's own files are written
so — a copy saved elsewhere, a download, and every file outside a
project hold every picture — and *File size › Keep each picture of a
project once* turns it off. A reader that does not know the reference
sees an ordinary picture.

**Form 2 writes each long string — each picture — once**. Every
string *value* under `decks` and `history` longer than 1024
characters (UTF-16 units, as the browser counts) is written once in
`strings` and **named** where it was used; so is a `data:` URI over
1024 characters that sits inside a longer string (a kept notebook
card's HTML in `emb`, a text box's `html`), and each stretch over 1024
characters between two of those. A picture on three slides, in a kept
card and in the versions is one entry. Keys are never touched, and the
entries themselves are literal — they are not read for names.

A **name** is the character NUL (U+0000), the entry's index in
`strings` in decimal, and `;` — in the file's JSON, `"\u000012;"`. A NUL
that was in the text itself is written twice. To read a value: where it
holds no NUL it is itself; otherwise, left to right, NUL NUL is one
NUL, NUL *digits* `;` is that entry (an empty string when the entry is
missing or is not a string, or the number has more than twelve digits
— a damaged file never leaves a name where a picture's `src` belongs),
and a NUL followed by anything else is kept as it is. After reading,
the object is exactly what form 1 held: `junoview` 1, no `strings`, and
`decks` named `presentations` again, in the same place. `deckUnpack`
(deck.js, called by `parseDeckText`) and
`junoview.notebook.deck_pack.unpack` do this, and every reader goes
through one of them; `deckPackText` and `deck_pack.dumps` write it, to
the same bytes. What a file unpacks to is its entries times their
names, which the file's own size does not bound: a reader of a file it
has no reason to trust passes `unpack` a `limit` — the most characters
the names may bring back in all, past which it raises
`deck_pack.TooLarge` (a `ValueError`) and changes nothing; `loads`,
`deck_json`, `folder_bundle` and `as_presentations` take the same
`limit` and hand it on. **Every reader in the package passes one** for
a file the app or the command line was handed — `deck_pack.UNPACKED_CAP`,
sixteen times the 64 MB a single file may be: the desktop app's reader
of a project folder, for each file it reads (a file past the limit
stops the read with the file's name, where a file that cannot be read
at all is left for the page to find); the loader, for a deck file
beside a notebook (past the limit, one named after the notebook stops
the open with the reason, and a download that only sits beside the
notebook is left out, as one that cannot be read is); the command
line's `--deck` and `--embed-deck`; and `as_presentations` unless it
is told another. Only a script reading a
file of its own (`Deck`, `validate_deck`, `deck_pack` called bare)
reads with none. **Form 2 is a saved file's form and is read nowhere
else**: a notebook's `metadata.semantic.presentations` and the desktop
app's `junoview_project.json` keep their presentations as a plain list,
a form 2 object found in either is not unpacked — no presentations, as
every Junoview before form 2 found none there (`plain_presentations`) —
and the app's save refuses one in its body (a 400, and the project file
is left as it was). The live server refuses form 2 at its door with a
400 (a live presentation is sent as form 1).

The data is written **compact** (no indentation; *File size › Indent
the file's text* puts it back for comparing two files line by line).
Inside the page's script block only what could end or derail the block
is escaped: `</` as `<\/`, and the `<` of `<!` and of `<script` (any
case) as `\u003c`. Any JSON reader takes both.

**Older and newer.** A form 1 file opens exactly as it always did. A
form 2 file **does not open** in a Junoview from before form 2 — one with
no *File size* in Save's menu — and that is the point of two details
above. That Junoview never looks at `strings`: handed a file whose
decks were under `presentations` in a block with the old `id`, it
opened the file without a word, showed the names where the pictures
were, and its next save wrote the names back, so the file lost every
picture. So form 2's block has an `id` that reader does not match
("no Junoview data in that HTML file"), and its decks are under a key
that importer does not know ("does not look like a saved deck": a bare
`.junoview`, and the text a saved file's *Open in Junoview* hands
over). The older Python package is refused the same two ways: its
`deck_json` finds no data block in a form 2 page (a `ValueError`) and
no presentation in form 2's text alone, so a script run with it is
never handed a name for a picture; and the older desktop app, asked
for a project folder whose own `group.junoview.html` is form 2, stops
at that file. `tests/test_an_older_junoview_refuses_a_new_file.py`
runs that build's own readers against what this one writes. The *Write
each picture once* switch is for a file that has to open there: off, files
are written as form 1 under the old `id` (still compact), which every
Junoview reads. (The first files of form 2, written before this was
settled, kept their decks under `presentations` and the old `id`; both
readers still take them.) The desktop app's `junoview_project.json` is
not this file and is written as it was.

**A folder can hold both forms.** A project's files are written one at
a time — the file on screen by Save and the autosave, another file when
it has changed, `group.junoview.html` when the project's record has —
each in the form the two settings name at that moment. So a folder from
before form 2 has form 2 files only where a presentation has been saved
since, beside a group file that is still form 1. This build reads such
a folder whole. The older browser build refuses it at the first form 2
file ("no Junoview data in that HTML file") and opens nothing. The
older desktop app is the one reader that does not refuse: its folder
reader leaves out a file it cannot read, so it opens the project
without those presentations — showing no name for a picture, and
writing nothing into the folder. **A change to either setting takes
the whole folder with it**: each project remembers the settings its
folder was last written whole with, and when a file of the project is
next written under other settings — a Save, an autosave, the group
file — every file of the folder is written again, the group file with
them (deck.js `folderFormFollow`). So turning *Write each picture once*
off and saving the project makes the folder form 1 throughout, which
every Junoview reads; *File size* says which of the two the next save
of the project does.

## Geometry

Everything placed on a slide is positioned in **percent of the page** —
`x` and `w` of its width, `y` and `h` of its height. That is what lets
one deck render at 16:9, on A4 and on an A0 poster without a single
stored coordinate changing. Text size is a percentage of page *height*.

Values outside 0–100 are legal: an item parked off the page is a
supported state, and the editor marks it rather than forbidding it.

## Deck keys

| key | type | what it is |
| --- | --- | --- |
| `animRule` | dict | The animation rule: how each KIND of thing on a slide arrives -- `k` maps `title`, `text`, `figure`, `image`, `shape`, `table` and `code` to `{fx, st, w, dur, by}` (the entrance or `none`; `click`, `with` or `after` and its `w` seconds; the entrance's length in seconds; `by` `para` for text a bullet at a time, `all` for every one of that kind on one click -- the first starts it as `st` says and the rest join it -- and absent or empty for one at a time); `ord` the order the kinds come in, or `by` `place` for top to bottom; `tr` the slide transition it sets, when it sets one; `nw` 1 when slides made with New slide get it -- and the empty slots a layout change makes -- and when Create slides may offer it, by this deck's name, under Add animations. With `st` `after`, `by` is never `para`: a box that starts by itself arrives whole. Applying it writes ordinary `anim`s; the deck keeps it for the dialog and for new slides. |
| `lecs` | list | The ink kept of its lectures (Present > Lecture ink), in the order they were given: `{id, at, name, seen, b, sl}`. `at` is when it ended (ms), `name` a name of your own, `seen` the sids of the slides that were shown. `b` is its boards, `{sid, n, k, ink}`: the ink on the slide `sid` (number `n` in the file then) up to when it was cleared, or to the end, with the slide at its click `k`; `ink` is its strokes, `{t, c, sw, pts}` — `t` `"pen"` or `"hl"`, its colour, its width in 1/720 of the page's height and its points in percent of the page. `sl` is each slide with ink as it was then, by sid, without its speaker notes, comments and narration. |
| `kit` | dict | The brand kit the deck uses (Design > Brand kit), whole, so the file opens the same anywhere: `{id, name, v, colours, fonts, styles, types, pics, rad, np}`. `v` is which version of the kit it is. `colours` is `[{k, name, c}]`: `k` one of the ten deck colours (`page`, `ink`, `heading`, `surface`, `line`, `accent`, `warm`, `lift`, `calm`, `quiet`) or `kit-…` for a colour of its own, which is in `tokens.c` under that name and referenced as `@kit-…`. `fonts` is `[{r, name, fb}]`: `r` `title` or `body` (absent: another family of the kit), `name` the family and `fb` the families that stand in for it. `styles` is as the deck's own `styles`, with a `font` of `*title` or `*body` meaning the kit's, and `types` as the deck's `types`. `pics` is `[{id, name, src, w, h, logo}]`, each `src` a `data:` image. `rad` is the corner radius. `np` 1 when the deck kept its own page colour. |
| `components` | dict | {id: {name, w, h, items, links, link, x, y}}. Named groups that can be placed repeatedly; every instance stays linked to the definition. `links` lists what the linked copies share, one switch each: `content` (the words, picture or figure), the older broad `text` and `fill` styles, or the precise style keys `font`, `textSize`, `textColor`, `textOpacity`, `textAlign`, `textSpace`, `boxFill`, `bgOpacity`, `border`, `opacity`, `shadow`, and `picture`; plus `size` (width and height, and how the members sit within the set), `place` (one spot on every slide: `x`,`y`, the page corner), `turn` (rotation and flips), `crop` (`crop` and `win`) and `anim` (how each copy arrives, leaves and moves; each keeps its own place in its slide's order), or a link's one size or edge: `w`, `h`, `x`, `xc`, `xr`, `y`, `yc`, `yb`. A set with no `links` is from an older version, and its `link` stands for the same switches: `link` says what the clones share, in the format's older name: absent or `look` is the look and the arrangement (`text`, `fill`, `size`, `turn`), each copy wherever it was put; `place` is one spot on every slide with each copy keeping its own look (`size`, `place`); `both` is both (`text`, `fill`, `size`, `place`, `turn`). `loose` 1 marks linked objects (Object > Link): members that began as different objects, each keeping its own content and shape and sharing only what `links` names (never `content`). A deck opens with each such set turned into links (`lnk` on its objects): the first member is matched, every other member matches it in what the set shared. An item's `own` is the content (picture, words) a master draws once no clone is on a slide. |
| `cropMarks` | int | 1 when trim marks are printed outside the page. |
| `cuts` | dict | {id: {name}}. Named subsets of one deck — a 45-minute version and a 5-minute one in the same file. Membership is the slide's `cuts` list. |
| `live` | dict | `{ref: 1}` for figures the author made LIVE LINKS: they re-read from the notebook every time the deck opens, instead of showing the copy kept in `emb`. Absence means kept. With the notebook not there, a live link shows what it last showed, which `emb` has. |
| `emb` | dict | The deck's own copy of every placed card, so it shows its figures with no notebook and no network: `{ref: {title, kind, html, code}}`. A ref names a cell, `notebook::cell` (or `cell` alone, in a file saved with one notebook open). One that ends in `~v` and seven letters or digits, `notebook::cell~v1a2b3c4`, is a **version** of that cell: another copy of it, in a file of its own. Two presentations of one project can each keep the figure as it was when they were last updated, and this is what tells the two apart. It is only a name: the copy under it can be updated, and keeps it. |
| `media` | dict | The deck's own copy of every video or audio clip placed on it, of every slide's narration and of every plot a code box kept — `{key: {src, mime, name}}` — so a saved deck plays with no file beside it. |
| `bibg` | dict | Copies of the **global references** (one library kept in the browser that every file cites from) this deck cites and does not hold itself, `{cite key: entry}`, refreshed at every draft write. Looked up last -- after `bib`, the project's `.bib` files and the global references -- so it matters only on a computer whose global references lack the key. |
| `bib` | dict | The deck's bibliography, `{cite key: {type, author, year, title, journal, doi, …}}`, read from BibTeX or looked up by DOI. `[@key]` (or `\cite{key}`) in any text resolves against it **at paint time**, so the numbers come from where the slides sit and reordering the deck renumbers everything. |
| `cite` | dict | How this deck cites: `style` is `'num'` (numbered), `'ay'` (author-year) or a house style -- `'apa7'`, `'harvard'`, `'chicago'` (author-date), `'mla9'`, `'nature'`, `'science'`, `'ieee'`, `'vancouver'` -- each with its own citations in the words and its own list; absent is `'num'`. `foot` 1 puts each slide's references along its bottom edge. |
| `filters` | dict | For a view: its saved filters. Tolerated on read and never written back. |
| `folder` | str | The folder the deck is filed under in the rail. |
| `foot` | dict | Running footer. A logbook's may carry `even`, `{text, align}`: the words of its even pages when `lbeo` is 1, and `first`, `{text, align}`: the words of its first page when its `skipFirst` is 1 (absent, the first page has none). |
| `guides` | dict | The guides you drew on this page: {x, y} lists of line positions and `b` of [x, y, w, h] boxes, all in page percentages. An editing aid — never rendered in present mode or any export. |
| `head` | dict | Running header. A logbook's may carry `even` and `first`, as `foot` may. |
| `hideTrace` | int | 1 when the code trail under the slide is suppressed in playback — the trail, the "Show code" pill and the scroll region all go. |
| `cbIso` | int | 1 when the code boxes run on their own (Code > Share variables off). Absent, a presentation's code boxes share their variables — one set for Python, one for JavaScript — as a notebook's cells do. The variables themselves are never stored. |
| `cbLive` | int | 1 when the code boxes can be clicked into, typed in and run while presenting (Code > Edit during presentation). What is typed there is kept, as an edit in the editor is. |
| `cbShowRun` | int | 1 when runnable code has its Run button while presenting, without being typed in (Code > Run during presentation). `cbLive` includes it: turning Edit on turns Run on, and turning Run off turns Edit off. |
| `scripts` | list | The presentation's scripts (Code > Scripts): `[{id, name, text, init}]` — a file's name, whose extension says its language (`.py` Python, `.js` JavaScript, `.R` R), its source, and `init` 1 for *Run at start*: it runs before any other code, the first time code runs after the presentation is opened and again after Restart — never on opening the file. A script runs in the same shared variables as the code boxes (`cbIso` off), so what it defines is there for them. What a run printed is never stored. A text box links to one with `link` `{to: "script", id}`. |
| `cbBtnOff` | int | 1 when runnable code has no Run button down its side (Code > Run button off). Absent, runnable code wears one in the editor, selected or not, and in the show while code can be run there (`cbShowRun` or `cbLive`). |
| `cbBtnOut` | int | 1 when runnable code's Run button sits on the top left of its output -- on the line between the code and what it printed, or the box's bottom edge before it has printed anything -- instead of down its side (Code > Run on output). `cbBtnOff` still turns the button off. |
| `cbDir` | dict | The folder on this computer that Python code reads its files from (Code > Data folder): `{id, name}`, the folder's name and the id the browser keeps the link under (IndexedDB, `cbdir:<id>`). Only the name and id are stored: the files are never in the deck, and on another computer the editor asks for the folder to be linked again. |
| `kind` | str | Absent for a deck; "view" for a saved filtered view of one notebook; "collection" for a collection — cells from any notebook and notes of your own; "logbook" for a document of running text laid over its pages, the way a word processor's is; "starboard" for an endless board, one slide whose objects may sit anywhere around its frame; "notes" for a notes page, whose notes are `cards`. |
| `cards` | list | A notes page's notes, in your order: `{id, title, text, html}` — words exactly as a text box keeps them; a code line (`data-st="pre"`) may say `data-cb`, its block's language and colours as a code box's ids and 1 for line numbers, `python,monokai,1` — or `{id, title, items: [{id, t, c, l, h}]}` for a checklist (`c` 1 ticked, `l` 1 under the item above, `h` the item's words with its links to notes as `<a data-jn="ID">`, when it holds one; a link to a note, here and in `html`, may say `data-hd`, the `data-lbl` of the heading it goes to, and `data-as`, the other name of the note it was made with; a line
`<a data-nq="QUERY">Notes list</a>` in `html` is a list of notes kept up to
date, QUERY the fields of a web address: `t` a type's id, `l` a label (its
tags under it too), `p` and `v` a property and its value (`>3`, `Yes`,
words), `d1` and `d2` a range of days (a daily note's day, else the day it
was made), `q` words, `s` the order (`title`, `edited`, `made`, `day` or a
property's id), `r` 1 the other way, `w` `list`, `cards` or `table`, `c`
the table's columns (property ids with dots between), `pg` `all` for every
notes page of the project); and, as a note has them, `th` (its title's words with a look of their own: bold, italic, a colour, a highlight, a face or a size, as a text box's rich words; kept only while its words are `title`'s, which stays the plain title), `pics` `[{id, src, w, h}]`, `color`, `labels`, `pin`, `arch`, `span` (1.5 to 6, in halves: how many columns wide it is on the page) and `ht` (its height in px, 60 to 1600; absent: as tall as its words), `bin` (when it was put in the bin, ms), `due` (`2026-11-30` or `2026-11-30T09:00`), `told` (when its reminder was last given, ms), `day` (a daily note's day, `2026-11-26`), `type` and `props` (the id of its type in `ntypes`, and its properties' values by property id: words, a number, 1 for a tick, or the ids of the notes it links to), `tpl` and `tday` (a template's name, and 1 on the daily notes' template: a note with `tpl` is a template, shown only under Templates), `aliases` (its other names, words, each once, twenty at the most), `fields` (fields of its own, as a type's `props` are, their values in `props` too) and `fold` (1: its heading only on a board), `num` (a note of a type, its number among its type's notes, TASK-12), `made` and `at` (when it was made and last changed, ms). |
| `labels` | list | A notes page's labels, by name. |
| `nboard` | dict | A notes page's board columns' own: `{the columns' key ('f:<type>:<field>', 'color' or 'type'): {a column's value: {max, fold, by, old}}}`; `max` how many notes it should hold, `fold` 1 folded to its name, `by` its own order (edited, made, title or p:<field>), `old` 1 its notes not changed for two weeks put away. |
| `nviews` | list | A notes page's saved views: `[{id, name, view, sort, group, board, rows, dt, f, tbl}]`; `view` grid, list, gallery, board, dates, table or graph, Dates' `dt` (`{mode, by, to, zoom}`), `sort` its order (edited, made, title or due; My order left out), `group` 'type', a board's `board` (its columns) and `rows` (a field's id), `f` what is shown (`{view, label, ntype, tag, type, color, q}`), a table's `tbl` (`{by, dir, by2, dir2, f}`, and its layout `{show, w, grp}` as `ntbl` keeps it). |
| `ntbl` | dict | How a notes page's tables are laid out, by type: `{a type's id: {show, w, grp}}`; `show` `{a field's id, or 'text' for the note's words: 1 shown, 0 hidden}`, `w` `{a column (title, text, at or a field's id): its width in px, 60 to 2000}`, `grp` the choice field its rows are grouped by. The order and the filters are not kept. |
| `ntypes` | list | The types a notes page's notes may be of, made there or changed from the starting ones: `{id, name, ic, color, props: [{id, name, k, opts, oc, many}]}`, `k` text, num, date, tick, choice (its `opts`, and `oc` `{choice: a note colour}` for the choices that have one) or link (`many` 1 for notes). |
| `eqno` | dict | How the file's numbered equations read: `{s, by, br}`, every part absent when it is the usual. `s` `"l"`, the number on the left (else on the right, as in a paper); `by` `"sec"`, from 1 again in each section with the section's number in front, 2.1 (a presentation's sections, a logbook's Heading 1s; else 1, 2, 3 through the file); `br` `"sq"` for [1] or `"no"` for 1 (else (1)). References to the equations read the same. |
| `flow` | dict | A logbook's running text: `{k: "text", text, html}`, words exactly as a text box keeps them (paragraphs may also say `data-st` — title, subtitle, h1, h2, h3, quote, tcap (the caption of the table under it, which is numbered) —, `data-al` — c, r, j —, `data-pb`, a page break before, `data-kn` kept with the next, `data-kl` lines kept together, `data-nw` no widow and orphan control, `data-nl` left out of the line numbers, `data-ph` what goes in an empty paragraph of a template, drawn faint while typing and nowhere else, `data-eqn` its display equation is numbered, and `data-dc`, a drop cap: `d2`–`d4` dropped into so many lines, `m2`–`m4` in the margin beside them). A row of a table in the text is a paragraph with `data-tbl`, the table's id, `data-cw`, its columns' widths, `data-th` 1 for a header row, `data-ts`, the table's look and switches (`plain`, `rows`, `lines`, `head` or `soft`, none being a grid, then `band`, `first`, `once`), and `data-tb`, its borders: edges `t r b l` round it, `h` between rows, `v` between columns, `u` under the header, each with its weight in points and a colour (`t1.5 u0.75#c00000`, 0 for none). Its cells are `<span data-td="1">`, one for every column of every row: `data-gc` and `data-gr` the columns and rows one is merged over, `data-cv` on the cells it covers (1, or 2 below it in its first column), `data-ca` (l, c, r, j) and `data-va` (m, b) its alignment, `data-sh` its shading, `data-bd` its own borders. A row may also say `data-rh`, its height: `a` (at least) or `x` (exactly) and the points, `a28.5`; and `data-rc`, that it was put in (`i`) or deleted (`d`) with changes tracked, when (ms) and by whom, `i1764000000000:Ann`; a cell says the same of itself, for a column, in `data-cc`. A cell of several paragraphs, or of a list, holds each as `<span data-tp="1">`, with `data-list` its list's kind, `data-lvl` its level and `data-al` (c, r, j) its alignment. A bookmark is `<span data-bm="Name">` round its words, or empty at its place; a link to one is `<a data-to="b:Name">`, and to a heading `<a data-to="h:label">`, the heading's `data-lbl`. Each page's box marked `flow: 1` shows its share of them, in the margins. |
| `flows` | dict | A logbook's further sections, each with its own running text: `{id: {k: "text", text, html}}`, keyed by the section id its pages carry in `sec`. Pages with no `sec` show `flow`; each section starts on a page of its own and is laid out on its own. |
| `lbfn` | dict | A logbook's footnotes: `{id: {t}}`, each note's words by the id its mark names — a `<sup data-fn="id">` in the running text. The marks number themselves in order through every section; each page sets the notes of its marks at its foot. |
| `lbhn` | int | 1 when a logbook numbers its headings 1, 1.1, 1.1.1 through every section: the numbers are drawn beside the headings, never stored in the words; the contents page and the Word file carry them, and a reference to a heading reads its number. |
| `lbfont` | dict | A logbook's typefaces for every page: `{t, h}`, the words' and the headings' (Title to Heading 3), each a font id or a family name. A page's own `font` comes before `t`; a page added later takes them. |
| `lbpn` | dict | A logbook's page numbers, by section id (`""` for pages with no `sec`): `{id: {f, s}}`. `f` is `"i"`, `"I"`, `"a"` or `"A"` for pages numbered i, ii or I, II or a, b or A, B (absent: 1, 2, 3); `s` is the number the section's first page has (absent: one more than the page before it). The `{n}` of a header or footer, the contents, the lists, a page reference and the Word file all read the number from it; `{N}` is the number of pages. |
| `lbsp` | dict | A logbook's sections' own page set-up, by section id (`""` for pages with no `sec`), as a Word section has one: `{id: {pg, m, cols, fp}}`. `pg` is the page id the section's pages are on (`a4l`, `ltp`, or a size of its own such as `c297x420`; each of its pages also carries it as its `page`; absent: the logbook's `page`); `m` its margins `{t, r, b, l}` in mm (absent: `lbm`); `cols` 2 or 3 columns of text (absent: one); `fp` 1 when the section's first page wears the first-page header and footer, `head.first` and `foot.first` or none (Word's Different First Page; the first section's is `skipFirst` on `head` and `foot`). A section split in two keeps it on both halves. Absent: every section has the logbook's. |
| `lbeo` | int | 1 when a logbook's even pages have a header and a footer of their own: the pages whose number (`lbpn`) is even wear `head.even` and `foot.even`, `{text, align}`, in the size and colour of `head` and `foot`; the others wear `head` and `foot` themselves. Absent, every page wears those, and an `even` already there is kept for the next time. |
| `lbhy` | int | 1 when a logbook's words are hyphenated at the end of a line, by the browser's dictionary for `lblang`. Headings, contents, tables and code never are; a soft hyphen (U+00AD) in the words breaks a word with it on or off. |
| `lbln` | dict | A logbook's line numbers, in the margin: `{m, n}`. `m` is `doc` (its lines counted through the document), `page` (from 1 on each page) or `sec` (in each section); `n`, every how many lines a number is shown. A table's rows are never counted, nor a paragraph with `data-nl`. |
| `lblang` | str | The language a logbook is written in, as a web page says it (`en-GB`, `de`), set when hyphenation is turned on. |
| `lbok` | list | What Proofread has been told to ignore in a logbook: a list of strings, each the kind of finding and the words it was about (`abbr:never:ENSO`, `two:colour`). At most 400; absent when nothing is ignored. |
| `lbwc` | dict | What a logbook's word count leaves out, and its word limit: `{off, no, n, lim}`. `off` lists the Heading 1s whose words are not counted, each by its words in lower case (`""` is what stands before the first heading); `no` the parts not counted: `tbl` tables in the text, `cite` citations, `fn` footnotes and endnotes, `box` captions and text boxes, `bib` the reference list, `toc` contents and the lists of figures and tables; `n` the word limit; `lim` a limit for the words under one heading, `{heading: n}`. Absent: everything is counted and there is no limit. |
| `vals` | list | The file's named values, each written once and read wherever its name is: `[{n, v}]`. `n` is the name (a letter, then letters, digits, `_`, `.` or `-`, at most 32 characters, each name once); `v` what it says (one line, at most 200 characters). In the words a value is its name between two pairs of braces, which reads as `v` wherever words are drawn or written out; a name no value has is left as it is written, and a name inside a formula is the formula's own. At most 300. |
| `lbtrack` | int | 1 when a logbook's changes are tracked: what is typed goes into its running text as `<ins data-a data-t>`, what is deleted stays as `<del data-a data-t>` (who, when in ms), until accepted or rejected. A comment on words (`s.comments[]` with `cm` and `q`) marks them `<span data-cm="cm">`. |
| `lbver` | dict | Versions of a logbook's pages: `{id: {on, v: [{name, html}]}}`. The paragraphs of the running text marked `data-ver="id"` are the version on show, `v[on]`; the other versions' paragraphs wait in `v` until switched to. |
| `lbm` | dict | A logbook's margins in millimetres: `{t, r, b, l}`. |
| `sbv` | dict | A starboard's starting point: `{x, y, w}` — the top left and the width of the view it opens on and presents from, in percent of its frame. |
| `sbl` | dict | A starboard's look, every part of it absent when plain: `grid` (`"dots"`, `"lines"` or `"graph"`), `gs` its spacing (0.5 close, 2 wide), `go` its strength (1–100), `gc` its colour, `ge` 1 when the show has no grid; `so` 1 for no starting star, `sz` its size (`"s"` or `"l"`), `sc` its colour, `sp` `"tl"` for the top left of the starting view, not its middle, `sv` 1 to show it while presenting. The board's colour is the deck's page colour (`tokens.c.page`). |
| `group` | list | The names of the presentations, logbooks and starboards grouped with this one: each opens as a tab of its own beside it. A document with a group becomes a folder the first time it is opened, and loses its list. |
| `items` | list | For a collection: its cells ({k: "cell", ref, src, title, cap, meta}) and notes ({k: "note", md}), in order; each may carry `under`, what is linked beneath it, and `fold`. A collected cell's picture travels in `emb`, as a deck's frames do, and its `meta` may name the notebook section it came from (`sec`, its id there, and `secT`, its heading), which the Filters' Apply to offers. At the top level a collection also holds **text boxes** ({k: "text", md, bgc, color}: Markdown words, the fill behind them and their colour, each a `#rrggbb`; no fill when `bgc` is absent, words that read on the fill when `color` is) and **shapes** ({k: "shape", shape, color, fillc}: one of the editor's shapes — `rect`, `ellipse` and the rest `rect` items name in a deck — its line and its fill; the editor's coral line and no fill when absent) and **pictures** ({k: "pic", src, ar, title}: the picture's bytes as a `data:image/` URI, its height over its width, 0.05–20, and the words under it — a slide's picture or chart made into a collection, or one from the computer), never linked under another item. On a canvas a top-level item may carry `box` {x, y, w, h}: where it sits and how big, in CSS px on the plane at 100% (x and y within ±1,000,000; w 200–4000 and h 80–4000 for a cell or a note, w 80–4000 and h 32–4000 for a text box, 24–4000 each for a shape, 40–4000 each for a picture; h absent for a box as tall as its content), and `over`: the ids of the boxes you dropped or nudged it onto, or sized it over by its height (at most 200) — the only ones it may cover (a change of its width alone adds none); the canvas moves any other box it lies on out from under it, and Arrange or moving either box again ends the pair. A text box, shape or picture put on a box **rides** it: `on` {id, x, y} names that box and where on it it sits, in px from its top-left at 100%, and its `box` follows that box wherever it goes — dragged, nudged, moved by the canvas, Arranged (a box that is gone, itself, or rides another is no `on`). Any top-level item may carry its own animations, the deck's own names: `anim` how it comes in when the canvas plays (`appear`, `fade`, `rise`, `zoom`, `slide`, `turn`, or `type`, the typewriter, for words; absent: the canvas's own, `play`'s `fx`), `motion` a movement while it is on (`wobble`, `bob`, `pulse`, `sway`, `shake`, `spin`, `swing`, `breathe`, `jelly`, `drift`, `glow`, `tilt`, `flicker`), `out` 1 to leave when the next box comes. What is linked under an item has no box: it rides in its parent's. The list's order stays the reading order — the outline's, and a presentation's when one is made from it — whatever the boxes say. |
| `layout` | str | For a collection: `"canvas"` when it is laid out on a canvas you scroll both ways, its boxes placed and sized freely; absent is the feed — one column you scroll down. The feed keeps every `box`, so switching back to the canvas puts everything where it was. |
| `play` | dict | For a collection on a canvas: how **Play** brings its boxes in, one at a time in the reading order — the order of `items`, whatever the boxes say. `{fx, st, w, follow}`, each absent when it is the default, so a collection that has never set one carries no `play`: `fx` the entrance, one of the deck's own — `appear`, `fade`, `rise` (Float up, the default), `zoom` (grow), `slide` (fly in) or `turn` (page turn); `st` `after` for one box after another by itself, absent for a click (or Space, or →) each; `w` the seconds between one box arriving and the next by itself, 0.2–20 to a tenth (1.5 when absent); `follow` 1 for the view to travel to each box as it comes, at the zoom it is at. Where a play has got to is not saved. |
| `name` | str | What the deck is called. |
| `col` | dict | The collection this deck was made from, or made into: `{name, under, sig, known}`. `under` is what was linked under a box — `slides` (its own slides after it), `notes` (its slide's speaker notes) or `none`; `sig` a hash of the collection as last taken, so the deck can say when it has changed; `known` the ids of the boxes it has taken, made into slides or left out, so Update calls only the others new. Each slide names its box in its `ci`, and so does each object made from one. |
| `nb` | str | For a view: which notebook it is a view of. |
| `notes` | str | Whole-talk speaker notes (per-slide notes live on the slide). |
| `pad` | list | The scratchpad's notes. |
| `page` | str | Page-size preset id (`"16x10"`, `"a4p"`, `"a0l"`, …), or a size of its own, `"c250x125"`: millimetres. |
| `pageBg` | str | The page's own background colour. |
| `layouts` | list | Slide layouts this deck designed: [{id, label, items}], each item a slot rect in page percent. They join the built-in catalogue in the New slide gallery and Change layout; a slide names the one it wears in its `lay`. |
| `masters` | dict | {id: {name, bg, cmp, pos}}: looks slides inherit live. `bg` is the wearers' background (the slide's own still wins), `cmp` names the component drawn behind their content, `pos` its corner. Membership is the slide's `mast` tag. `lk` marks a master a part brought in with its slides; it goes when no slide wears it. |
| `ownName` | str | What the deck's own slides are called beside the parts copied into it, when that is not the deck's name. |
| `pzMark` | dict | In a deck of several presentations, what each one's slides carry: `{at, renum}`. `at` is the corner its name is drawn in (`bl`, `br`, `tl` or `tr`; absent, none); `renum` 1 when its slide numbers start again at 1. |
| `xfer` | dict | In a deck of several presentations, how the show goes from one into the next: `{tr, card}`. `tr` is the transition of the first slide of each that has none of its own; `card` 1 shows the presentation's name in the corner for a few seconds. |
| `sections` | dict | {id: {name, fold, trans, color, link}}. Membership is the slide's `sec` tag; the ORDER is read back off the slide list and never stored. `color` is the section's own colour when the author chose one; a box wearing `@section` otherwise takes the section's turn in the built-in cycle, resolved when the slide is painted. `link` makes the section a **part**: `{deck, sig, at, edit}` names another presentation whose slides this section shows. They are stored here as copies — so every reader of the deck sees ordinary slides, and a deck whose part cannot be found still has them — and are brought up to date when the deck opens and the part has changed: `sig` is a mark of each slide as it was copied, joined by `/`: the slide's id, a hash of what is on it, and a hash of each setting it has (`m1:1y763cm.27~hide.efwnq4.1`), so a slide hidden in the talk still takes what changes on it; two ids joined by `,` are the talk's and the part's own. An older Junoview wrote one hash for all of them, which is still read. `at` is when they were copied, and `edit` 1 when what is changed here is changed in the part too. |
| `showNums` | int | 1 when slide numbers are drawn. |
| `slides` | list | The slides, in order. The order IS the story. |
| `style` | dict | For a view: its saved styling. |
| `scale` | dict | The page's type scale: {type: size}, in page-height percent, seeded by the poster template that made the page. Read under `styles`, so a size set by hand still wins; a style set keeps it. |
| `slot` | dict | `{type: type}`: the text type a layout's box gets instead of its own, so a variation chosen for one is what the next new slide has. |
| `styles` | dict | This deck's overrides of the named text types. |
| `tstyles` | dict | This deck's own looks for the word and paragraph styles: `{id: {b, i, u, color, bg, font, size}}`, only what it changed. `id` is a word's (`em`, `term`, `code`: `data-cs` in the words) or a paragraph's (`title`, `subtitle`, `h1`, `h2`, `h3`, `quote`, `pre`: `data-st`); `b`, `i` and `u` 1 or 0, `color` and `bg` a colour or an `@name`, `size` in em of the box's own size. |
| `talkMins` | int or float | How long the whole talk should run. |
| `auto` | dict | The show runs by itself and starts again at its end (Present > Run by itself): `on` 1 while it does, `s` the seconds a slide with no time of its own (`adv`) stays (absent is 10) and `b` the seconds between its clicks (absent is 3). |
| `tapzoom` | int | 1 when tapping an item enlarges it in playback. |
| `tokens` | dict | The deck's design tokens: {c:{name:colour}, rad, gap}. An item referencing one stores '@name'. |
| `types` | list | Text types this deck invented, beyond the built-in seven. |
| `view` | dict | For a view: its saved view state. |
| `wmark` | dict | Watermark across every page. |

## Slide keys

| key | type | what it is |
| --- | --- | --- |
| `annots` | list | Everything placed freely on the slide. |
| `bg` | str | This slide's own background colour. |
| `bgp` | dict | A picture or a pattern on this slide's page, over `bg` and under everything on the slide: an object's `fp`. A .pptx carries it as the slide's background, both ways. Not on a starboard. |
| `border` | dict | This slide's own border. |
| `cuts` | list | Which named cuts this slide is in. A slide naming none is in every cut; one naming only `none` is in no cut. |
| `goal` | int or float | Minutes this slide should take. |
| `grpmeta` | dict | Names for the groups on this slide. |
| `hidden` | list | Card refs kept out of this slide's code trail. |
| `label` | str | A name for this version of a slide. |
| `lay` | str | The id of the slide template last applied; annotations hold its actual geometry. |
| `lbl` | str | This slide's label: the names, separated by spaces and the one in use first, that a reference (`\ref{slide:intro}`, `\autoref`, ...) anywhere in the project finds it by. A rename adds a name in front; the old ones still resolve. A duplicated slide has none. |
| `layout` | str | Which pane arrangement this slide uses. |
| `page` | str | This slide's own page-size preset id, when it differs from the deck's `page`. |
| `notes` | str | Speaker notes for this slide. |
| `ci` | str | The collection box this slide shows: the id of an item in the collection the deck's `col` names. |
| `cs` | str | A hash of the speaker notes this slide last took from its collection's linked items: Update replaces them only when the collection changed them, and adds to notes you wrote rather than replacing them. |
| `cp` | str | The parts of its box this slide was given: `t` a title, `b` a note's words, `n` a note's whole Markdown in one box, in that order, or `''` for none. A part the box gains gets a box of its own on Update; a part you deleted is not put back. |
| `narr` | dict | This slide's recorded narration: `{vkey, dur}` — `vkey` names the recording in the deck's media store (its bytes ride in the deck's `media`), `dur` its length in seconds. Plays when the slide comes up in the show. |
| `comments` | list | Comments on this slide: `[{id, text, t, oid?, x?, y?, done?, re?}]` — `t` when (ms since 1970), `oid` the object it is pinned to, `x`/`y` the spot (page percent) when it is on the slide, `done` 1 once resolved, `re` the replies `[{text, t}]`. Part of the working deck like the notes; never presented, printed or exported. |
| `opt` | int | 1 when this slide is optional — "Running late" in present mode skips it. |
| `hide` | int | 1 when this slide is hidden: kept in the deck and in its .pptx (hidden there too), but never played and left out of a PDF — PowerPoint's Hide Slide. |
| `bibAuto` | int | 1 when this slide was made to take the rest of a references box that ran past its slide's foot: it holds the box continuing the list (`bibCont`) under the first one's title and "(cont.)", and goes again by itself once the list fits on the first slide. |
| `alt` | str | The version group this slide belongs to. A group is a contiguous run sharing it; the FIRST is the main — what the talk and every export show — and the rest are alternatives kept under it. Starring one moves it to the head. |
| `panes` | list | One card anchor per pane, or null for an empty one. |
| `rord` | list | The authored reading order: annotation oids, first-to-last. Absent means automatic (top-to-bottom, left-to-right); objects the list does not name read last. |
| `mast` | str | Which master this slide wears — a look inherited live, never stamped. |
| `sec` | str | Which section this slide belongs to. |
| `lk` | str | The part this slide was copied from: the id of the section it came with, whose `link` names the presentation. Replaced when that presentation changes; a slide in the same section without it is the deck's own. |
| `sprops` | dict | Geometry and look of the subtitle text. |
| `sub` | str | Title-slide subheading. |
| `title` | str | Title-slide heading. |
| `tprops` | dict | Geometry and look of the title text. |
| `sid` | str | This slide's durable name, minted the first time the deck is rehearsed. Rehearsal times are keyed by it and live beside the deck, never inside it. |
| `trans` | str | How this slide arrives: "" (cut), "fade", "black" (a fade through black), "push", "wipe", "cover", "uncover", "split", "zoom" or "move" (matching objects travel), and for the kinds that have one, a direction after a colon: where the new slide comes from — push "l", "t", "b"; wipe "r", "t", "b" and the corners "lt", "rt", "lb", "rb"; cover and uncover "l", "t", "b" and the corners — or a split's way, "vi" (closing from the sides), "ho" (opening up and down), "hi" (closing from top and bottom). The bare word is the kind's own: a push, a cover and an uncover from the right, a wipe from the left, a split opening to the sides. A section may set a default for the slides in it. |
| `tdur` | int or float | How long this slide's transition takes, in seconds. Absent is its kind's own length. |
| `adv` | int or float | Seconds from this slide's last click (from its coming up, when it has none) until it moves on by itself (Animation > Slide timing): tenths, from 0.1 to 3600. Absent: it waits. A `.pptx` carries it as PowerPoint's After (`advTm`), counted from the slide's start as PowerPoint counts. |
| `advb` | int or float | Seconds between this slide's clicks, when they happen by themselves. Absent: each waits for you; an item's own `after` is asked first. |
| `advc` | int | 1 when a press of the mouse does not move this slide on, as PowerPoint's On Mouse Click unticked (`advClick="0"`): the time and the keys still do. |

### Layouts

A slide's `layout` fixes how many `panes` it has:

| layout | panes |
| --- | --- |
| `blank` | 0 |
| `full` | 1 |
| `halves` | 2 |
| `quarters` | 4 |
| `rows` | 2 |
| `title` | 0 |

A slide whose `panes` list is the wrong length still loads — it is
padded or truncated — so a mismatch is reported as a warning, not an
error.

## Items on a slide (`annots`)

Each carries a kind in `k`. The required fields are only what it takes
to place the thing at all; everything else about how it looks is
optional and defaulted.

| `k` | must have | what it is |
| --- | --- | --- |
| `arrow` | `x1`, `y1`, `x2`, `y2` | A line or arrow — two endpoints, not a box. |
| `cell` | `x`, `y` | A frame showing a card from a notebook, named by `ref`. |
| `draw` | `x`, `y` | A freehand stroke: a box plus points normalised inside it (`pts`). `brush` is how it is drawn — `pencil`, `marker` or `hl` (highlighter); absent is the pen — `pw` the pen's pressure at each point (0..1, absent for a mouse), and `more` the other strokes of a drawing joined from several, each `{pts, pw}` in the same box. `sharp` draws straight lines between the points instead of a curve through them (a freeform from PowerPoint). |
| `flip` | `x`, `y` | A flip book: several figures stepped through in place. `frames` is its pages, each `{src, okey}` (a picture), `{ref, part}` (a notebook card) or `{own: 1}` — a blank leaf whose picture is an object of its own on the slide, tied to this page by `fb`/`fbf`; a `label` names any of them. `fid` is the book's stable id that ties point at; `at` is the editor's page. |
| `image` | `x`, `y` | A placed picture, carried as a data URI. One drawn from Mermaid text has `mmd`, one that moves by itself `film`. |
| `video` | `x`, `y` | A video or audio clip. `vkey` names its bytes in the deck's `media` store; `poster` is the still shown before it plays; `trim` `{s, e}` the seconds it plays between; `audio` 1 for a sound-only clip; `ctrl`, `auto`, `loop`, `mute` are its playback switches. It exports as a real media shape in a `.pptx`. |
| `rect` | `x`, `y` | A drawn shape; `shape` picks which one: absent is a rectangle, else `ellipse`, `triangle`, `diamond`, `pentagon`, `hexagon`, `star`, `cross`, `arrow`, `heart`, `cloud`, `bubble`, `lightning`, `exclaim`, `question`, or an open stroke that takes no fill — `langle`, `rangle`, `lbrace`, `rbrace`, `lbracket`, `rbracket`; or a line icon, `ic-NAME` — `ic-check`, `ic-bulb` and the rest of the Icons gallery, drawn in proportion in its box. Or one of PowerPoint's preset shapes by PowerPoint's name (`roundRect`, `rightArrow`, `flowChartDecision`, `wedgeRoundRectCallout`, `star5`, …), drawn for its box as PowerPoint draws it; `isoTriangle`, `rhombus`, `pentagonReg`, `hexagonReg`, `heartShape` and `cloudShape` are its triangle, diamond, pentagon, hexagon, heart and cloud, whose names were already the editor's older shapes. `adj` is what its handles have been dragged to. Or `free`, a shape made by Merge shapes, whose outline is its `rings`. |
| `web` | `x`, `y` | A live web page: `url` (http or https only) is drawn as a sandboxed iframe — live in playback and in an exported page, covered by a label while editing so the box can be moved. `wz` is the page's zoom (25–300, %). `snap` is a picture of the page kept in the deck (`snapAt` its date), taken from the screen or from a picture file; it stands in for the page offline, in print and PDF, on a Story card and in a `.pptx`, which has no shape for a live page and leaves out (and says so) a box without one. |
| `camera` | `x`, `y` | The computer's camera, live in its box on the slide on screen (Insert > Camera), in the editor and the show. The browser is asked for the camera when the box is first shown, and the box says plainly when there is no camera or it was not allowed. Only the box is stored, and `flipH`, which mirrors it (a new camera box starts mirrored). A thumbnail, a print, a PDF, a picture of the slide and a `.pptx` draw a box that says Camera. |
| `code` | `x`, `y` | A box of code, coloured as its language: `text` is the source and the only copy stored, `lang` its language — `python` (the default), `r`, `julia`, `matlab`, `sql`, `javascript`, `typescript`, `c`, `cpp`, `csharp`, `java`, `go`, `rust`, `swift`, `kotlin`, `php`, `ruby`, `bash`, `powershell`, `html`, `css`, `json`, `yaml`, `markdown`, `latex`, `fortran` or `plain` — `cth` its colours (`jupyter`, `ghlight`, `ghdark`, `vsdark`, `vslight`, `onedark`, `monokai`, `dracula`, `nord`, `sollight`, `soldark` or `print`; absent is Junoview's own navy) and `size` its type, as a text box's. Its box (the Code tab): `bgc` the background and `bdc` the border, a colour or a deck colour (`@surface`, `@accent` …; `bdc` may be `none`), `bw` the border's weight in pixels on a page 720 tall (absent is 1); absent, each is the code colours' own. `out` is what its last run printed, kept with the deck: `{ok, t, img}`, `ok` false for an error, `t` the text (at most 10,000 characters), `img` the plots it drew: `[{k, w, h}]`, `k` a key in the deck's `media` (the picture's bytes ride there, never on the box) and `w`, `h` its pixels, drawn inside the box under the code in the editor, the show, a print and every export. `run` 1 makes it runnable code (Insert > Runnable code): Run down its side and its output under it. A box without `run` that has an `out`, or runs as an animation step, is from an older version and still runs; any other code box is coloured code that does not run. `fold` 1 shows it collapsed (Code > Collapse code): the first line with anything on it, ending in a ⋯ — in the editor, the show, a print, the thumbnail and the `.pptx` alike; typing in it shows every line. A box filed in a folder of Layers has the folder's name in `fold`, and `foldAll` 1 when it is collapsed as well. `folds` lists the lines, from 0, whose block is collapsed under them. `foldOut` 1 collapses its output (Code > Collapse output) to a ⋯. It grows with its lines, so it has no required h. The colours are drawn from the source every time and never stored. It exports as a real `.pptx` text box, mono, a coloured run a token, its output under a blank line. |
| `html` | `x`, `y` | A box of HTML, drawn as the browser renders it: `html` is the source, as typed, and the only copy stored; `w` and `h` size the box in both directions. It is drawn in an iframe whose document is a `srcdoc` and whose `sandbox` never includes `allow-same-origin` — an opaque origin, so the HTML cannot reach the deck, the page around it, `localStorage`, IndexedDB or cookies — nor `allow-top-navigation`, `allow-popups`, `allow-forms`, `allow-modals` or `allow-downloads`. `js` 1 asks for its scripts to run (`sandbox="allow-scripts"`, still without `allow-same-origin`); `net` 1 asks for it to load pictures, fonts, styles and media — and with scripts, scripts and data — from `https:` addresses. **The two switches travel with the deck, so they are the author's request, not permission:** a box's scripts run, and it loads from the internet, only in a browser that has allowed that box's HTML — by ticking Run scripts or Load from the internet on the box there, or with *Run scripts in this presentation's HTML boxes* on a box whose switches arrived from somewhere else. What a browser allowed is kept in that browser (a SHA-256 of each box's HTML, per switch), never in the deck, so a deck someone hands you, a Live share guest's change or an import runs no scripts until you allow them, and an allowed box whose HTML anyone else changes is held again. Without `net`, a `Content-Security-Policy` written first in its document (and required of the frame by its `csp` attribute) allows only what is in the HTML itself — inline styles, `data:` pictures and fonts — and preconnect, DNS-prefetch, prefetch, prerender and preload links, speculation rules and a meta refresh are taken out of the HTML before it is drawn. With scripts running that is not a seal: no policy stops a script from sending its own frame to a web address, so a box whose scripts run can reach the internet that way even without `net` (a box caught doing it is drawn again without its scripts, which stop until Run scripts is ticked again); WebRTC is removed from its window and frames inside it are removed. A box's scripts cannot move the keyboard: in the show, the scrolling page and a standalone export a box whose scripts run takes the pointer and the keys only after a click on it, and only that box can hand the show a key (the arrows, Page Up and Down, Home, End, Space, Esc). The deck's body face is its default font and its page has no margin; words with no colour of their own take the deck's ink while the box is see-through, and the browser's own ink (black, as any browser draws that HTML) when its `html` element or `body` paints a background of its own — in a box whose scripts run, as its scripts left the page, asked again a moment after it loads, whenever a script changes the `style` or `class` attribute of the `html` element or the `body`, and before it is pictured. A box whose scripts do not run is measured with the internet off, so a background that only a style sheet from the internet sets is not seen there: its words keep the deck's ink unless the HTML gives them a colour. It is drawn the same in the editor, the show, the presenter view, a print, the scrolling page and a standalone export (where its scripts run if they ran in the browser that exported it); a thumbnail and a `.pptx` get a picture of it (a box whose scripts run is pictured after they ran, and its `.pptx` alt text is the words that picture shows), or, in a `.pptx` where no picture can be made, its source in a text box, and the export says so. A Live share link that may change only words cannot change `html`, `js` or `net`. |
| `table` | `x`, `y` | Rows of plain strings, not HTML. A column may say what it **holds** in `ctype[i]` — `t` (`'num'`/`'text'`; absent means read it from the cells), `dp` decimals, `thou` a thousands separator (`sep` its mark: absent a thin space, or `,` `.` `'` — a point puts a comma before the decimals), `fmt` how a number reads (`pct` a percentage, 0.25 as 25%; `sci` scientific, 1.23 × 10⁴), `pre`/`suf` around each number, `align` — and its alignment, its decimals and its units follow from that. `calc[i]` names a footer function (`sum`, `mean`, `min`, `max`, `count`), computed at draw time and never stored; `rules[i]` is its conditional format (`{kind, at, to, color, color2, fx}`: `kind` `scale` (one colour by value), `scale2` (from `color2` at the lowest to `color` at the highest), `above`, `below`, `between` (`at` to `to`), `equals` (a number or the words) or `contains` (words); `fx` is what it changes — absent the cell's fill, `ink` the words' colour, `bold`); `groups` is the spanning row above the header, a list of `{at, n, text}`. `merge` is the merged cells, a list of `[row, col, rows, cols]` regions whose words are in the top-left cell; `fills` is each cell's own fill, rows of colours (or `''`, or `fp:` and a name in `fps`) the shape of `rows`; `inks` is each cell's own text colour (or `''`) and `bolds` its own weight (`true` bold, `false` plain, `null` as the look has it), the same shape; `fps` is {name: a picture or a pattern, as `fp`}; `tstyle` is the table's look (`soft`, `accent`, `ink`, `warm` or `lines`; absent is plain), drawn from the deck's own colours where `band` (banded rows) and `first` (the first column) say. `grid` 0 draws no lines, and `lines` says which are drawn: `h` those across, `v` those down, `box` only round it, or `ends` the top, the bottom and under the header (absent is all); `line` is their colour. `font` is its typeface, `va` `m` or `b` sits the words in the middle or at the bottom of a cell (absent is the top), and `ins` `[left, top, right, bottom]` is the room round them in percent of the page's height. All of it exports as a real `.pptx` table, merged cells and fills included, and a `.pptx` brings its merges, fills, lines, room, place, typeface, bold cells and how its columns line up back. |
| `chart` | `x`, `y` | A native chart: `ct` is its type — `bar`, `hbar` (across the page), `line`, `area`, `scatter`, `pie`, `doughnut`, `hist`, `box` or `waterfall` — and `cats` and `series` [{name, ys, color}] carry the numbers; `ref` links it to the table card it was born from. A series may add `axis` (`'y2'`, read against a right-hand axis), `trend` (`'linear'`), `ct` (`'line'`, drawn over the bars), `hide`, `err` (one error per point), `band` (`{lo, hi}`) and `cols` (`{category: colour}`: the bar, point or slice of that category in a colour of its own, whatever its series'); the chart may add `stack` (1 or `'pct'`), `ylog`, `labels`, and the axis titles `xlab`, `ylab`, `y2lab` (`xlab` names the categories and `ylab` the values, across the page too). `stack` is a bar, hbar or area chart's. A `hist` or `box` chart's `ys` are raw values, a blank cell `null`, and its `cats` are not drawn; a `waterfall`'s are steps, and its first series' `tot` `[0, 1, …]` marks the rows that are totals (with a `null` value, the running total). `legpos` is where the legend stands — `top`, `right`, `left`, `inside`, and `bottom` or absent the bottom — with `leg` 0 none. `ymin`, `ymax`, `y2min`, `y2max`, `xmin`, `xmax` are axis limits (absent is automatic) and `xlog` a scatter's logarithmic horizontal axis. `bins` (how many) or `binw` (how wide) is a histogram's, absent automatic; `hole` a doughnut's, 10–90 per cent; `rev` 1 an hbar's, the first category at the bottom; `mean` 1 a box plot's, a cross at each mean; `wfc` `{up, down, tot}` a waterfall's own colours. Its `states` (below) come once its series have, when they come one at a time, and in a step a series with no `ys` has the numbers of the series of its name in the chart before. It exports as a real `.pptx` chart, switches included (a band has no `.pptx` twin): a histogram of one series, a box plot and a waterfall as PowerPoint 2016's own charts over the raw values, with an ordinary chart of the same picture for a reader that does not know those. |
| `text` | `x`, `y` | A text box. Auto-heights from its words, so it has no required h. `bdc`, `bw` and `bds` are its border, its weight and its dash, as every kind with a border has them. With `shape` it is that shape with words in it: `fh` is its height, `fill`, `fillc`, `grad` and `bgop` its fill, `bdc`, `bw` and `bds` its outline (`bdc` absent is the deck's line colour, `none` is none), `adj` its handles, and `fit` is `shrink`, `grow` or absent (fixed). A shape whose words are all deleted is a `rect` again. |

### Fields any item may carry

Whatever its kind, an item may also carry these.

| key | type | what it means |
| --- | --- | --- |
| `hide` | int | 1 when this is hidden: not drawn while editing, in playback, in print or in an exported `.pptx`, and it claims no click. A spare kept on the slide. |
| `hoh` | str | What a handout shows of this object (Present > Hide in handouts): `box` an empty box of its size, `out` nothing, `words` (a text box, a shape with words, a title) a line to write on for every word. Absent: all of it. Some words of a box say it on a span, `data-hh="1"` in its `html`. The slide, the show and an ordinary PDF are not changed by it. A .pptx carries both, as an extension PowerPoint reads past. |
| `priv` | int | 1 when only you may see it: drawn on your own screen and in the presenter view, never for the audience and never in a PDF or a `.pptx`. Like speaker notes it is stored in the deck, so a deck file you hand over contains it. |
| `out` | The build order on which this object GOES AWAY again — how one picture replaces another. A peer of `anim`, not part of it, so an object that is simply on the slide can still leave. Absent means it stays; one naming a build that no longer exists is ignored. On a code box `out` is its last output, and the click it leaves on is `outfx.at`. |
| `outfx` | dict | How it leaves, on the click `out` names: `{type, dir, dur, after}`, the same as `anim`'s — the effect, played going out; the side it goes to, or the way round; its length in seconds; and the seconds after what comes before it, when it leaves by itself. Absent is a short fade. `at`, on a code box only, is the build order it leaves on. |
| `tie` | What this item's arrival is bound to: `{to, id, at, m}` — `to:'series'` binds it to a chart's named SERIES (`id` the chart's `oid`, `at` the series NAME so it survives a data refresh), and `m` is only/from/until as for a flip book. |
| `anim` | How and when this item arrives: `{type, order}` plus the optional `dir` (which way, below), `by` (`para`/`sent`, for a text box that arrives a bullet or a sentence at a time), `hl` (1 to show every piece from the start — the box is never held back — and light up the piece each click is about instead of hiding the rest; 2 to hide the pieces still to come, as without it, and light each one as it arrives), `sync` (the `fid` of a flip book on the same slide whose figure k shows with piece k, on the same click; the book then has no clicks of its own), `parts` (a list of build orders, one per piece: piece k arrives on the click of order `parts[k]`, so a bullet can share a click with a picture or have other builds between it and the next bullet; absent means every piece on `order`, one click each; a piece past the end of the list takes a click of its own straight after the last one it names; `order` stays the earliest of them) `dur` (how long the entrance takes, in seconds; absent is the effect's own length), `casc` (`word` or `letter`: on the click a text box arrives on, or each piece's, its words or letters arrive one after another by themselves, `gap` seconds apart — 0.02 to 1, absent is 0.12 for a word and 0.04 for a letter; it costs no clicks) and `after` below. `type` is one of `appear`, `fade`, `rise` (Float in), `zoom` (Grow), `slide` (Fly in); `wipe`, `draw`, `split` (Split open), `iris` (Circle), `clock`; `pop`, `drop` (Drop in), `swing`, `spin`, `roll`, `flip`, `turn` (Page turn); `blur`, `neon` (Flicker on), `dust` (From dust), `bits` (Assemble); and for words `type` (Typewriter), `code` (Decode) and `count` (Count up, for words with a number in them). One the item cannot do, or a reader does not know, plays as a fade. `dir` is for those that have a direction, and absent is the first named here: a side it comes from for `rise` (`b`, `t`, `l`, `r`), `slide` (`l`, `r`, `t`, `b`, `tl`, `tr`, `bl`, `br`), `wipe` (`l`, `r`, `t`, `b`), `roll` (`l`, `r`) and `dust` (`r`, `l`); the edge it turns on for `turn` (`l`, `r`, `t`, `b`); `x` side to side or `y` up and down for `split` and `flip`; `c` clockwise or `a` the other way for `clock` and `spin`. |
| `win` | dict | Pictures only: a window onto the picture, `{x, y, w, h}` in percent of the picture, shown filling the box — the picture is scaled so that part fills it. A zoom callout is a picture wearing a window, and so is a picture whose rectangular trim is finished: the box is the part kept, as PowerPoint's frame is, and trimming again puts the whole picture back round it until the trim ends. The picture itself is never altered. |
| `sync` | int | Pictures and figures that zoom together: every item on the slide with the same number is enlarged alongside this one when any of them is enlarged in playback (Z, Alt+click, tap). |
| `motion` | str | A movement that keeps going while the object is on the slide: `wobble`, `bob` (float), `pulse`, `sway`, `shake`, `spin`, `swing`, `breathe`, `jelly`, `drift`, `glow`, `tilt` or `flicker`. Absent means still. |
| `mo` | dict | The numbers on that movement, each absent when it is the movement's own: `sp` speed as a multiple of its own pace, `amp` how far as a multiple of its own travel, `ease` a CSS easing name, `dl` seconds it waits after arriving before it starts, `n` how many cycles it runs (0 is for ever) and `dir` `-1` to run the cycle backwards. The keyframes multiply their travel by `amp`; the rest are the `animation` shorthand's own terms, written onto the element by `motionPaint`. |
| `paths` | list | The motion paths this object goes along, each on a click: `{at, k, pts, dur, ease, back, rep, dl, after}`. `at` is the build order it claims a click with, as `out` is. `pts` is its points, `[[x, y], …]` in percent of the page from where the object is when the path starts (its own place, or where the path before left it), the first `[0, 0]` unless the object jumps there first. `k` is what they say: `line`, `poly` (corners) or `curve` (smooth) through all of them; `arc` (start, top, end) and `circle` (start, side, opposite), of an ellipse; `loop` (start, top of the loop, its side, end); `bez`, cubics (start, then two controls and an end, again and again); `code`, a move, worked out by the code in `src` (`lang` `javascript` or `python`), its points evenly spaced in time and `tr` how it turns, grows and fades at the same moments: `{turn, sx, sy, op}`, each absent or a number a point -- degrees, times as wide, times as tall, and times as solid. The points and `tr` are what is played; `src` runs only when somebody presses Run or drags one of its sliders. A move also has `eg`, the one of the gallery it began as; `g`, the same words on the path of every object it was given to together, which are changed and worked out together; and `in` 1 when it brings the object in: it is then on the click of the object's `anim`, wherever that goes. The rest is absent when it is the default: `dur` seconds along it (2, 0.1 to 60), `ease` (absent: slow at both ends) `linear`, `ease-in`, `ease-out` or `cubic-bezier(.34,1.56,.64,1)` (springy), `back` 1 to come back again, `rep` how many times (1; 0 until the slide ends, at most 50), `dl` seconds it waits on its click, `after` seconds after what is before it when it starts by itself (as `anim.after`). The object stays where the path ends for the rest of the slide. One before its object arrives, and one on a line joined to something, moves nothing. |
| `after` | Seconds this build waits after the one before it, in tenths from 0.1 to 60, running itself instead of waiting for a click. Absent means wait for the click. |
| `focus` | dict or list | What points this object out while it is on the slide, each on a click: one, or a list of them, of `{at, fx, after, stay, dur, color, t, w, k, c, r}`. `at` is the build order it claims a click with, as `out` is, and `fx` what it does: `zoom` (the page moves in on it), `lens` (Magnify), `spot` (Blur the rest), `glow`, `shine`, or on a code box `run`, which runs its code. The rest is absent when it is the default: `after` seconds after what is before it when it comes by itself (as `anim.after`), `stay` how many clicks it lasts (1; 0 is to the end of the slide), `dur` the seconds a zoom takes, `color` a glow's colour. It is on the whole object, or on a part of it: `t` `[from, to]`, the characters of its words, a formula counting as one (`w` the words themselves, `k` which of its pieces they are in when it arrives in pieces); `c` `[row, column, row, column]`, cells of a table, the first and the last; or `r` `[x, y, w, h]`, in shares of the object's own box. One before its object arrives does nothing. Afterwards the slide is as it was. A `.pptx` is without them. |
| `mk` | dict | Drawings: this one is a **mark**, drawn on another object to point it out: `{f, on, t, w, k, c, r, d, stay, p, b, q, s, z, n}`. `f` is what it is: `circle`, `under`, `hl` (a highlighter), `box`, `arrow`, `brace`, `rays`, `tick`, `wrong`, `strike`, `cross` or `scrib`. `on` is the `oid` of the object it is on, or a list of them for one mark round several, and `t`, `w`, `k`, `c` and `r` the part of it, as in `focus`. `d` is the side it is on (`l`, `r`, `t`, `b`; absent is where there is room), `stay` how many clicks it is there for (absent or 0 is to the end of the slide). A mark is redrawn wherever what it is on goes, and is gone when that is. One on words stays on them when what it is on turns into another (`states`), and is not shown in a step that is without them; `p` `[x, y, w, h]`, in shares of its object's box, is where one put somewhere by hand stays. The rest is the editor's own: `b` where it was last drawn, in percent of the page, `q` the turn it has from its object, `s` how thick a highlighter worked out to be and `z` how many times that it was made, and `n` what its unevenness is drawn from. The item is an ordinary drawing all the same, and a reader that knows nothing of `mk` draws it where it was. |
| `states` | list | What a chart, an equation, a shape or a text box turns into, in order, one on each click once it has arrived. A step holds only the keys that differ from the one before it, `null` for one it does without: a chart's its numbers and its look, the others' their words, their look and their place, size and turn (`text`, `shape`, `rings`, `x`, `y`, `w`, `h`, `rot`, `fillc`, `color`, ...; `k` where a shape has words in one step and none in another). Five keys say how it comes: `dur` the seconds its change takes (1; 0.03 to 30), `after` the seconds it waits when it comes by itself (as `anim.after`), `on` 1 that it runs straight on in the click of the one before, `at` the click it is on, and `first` 1, on the first step, that the object arrives as it: the object itself is then only what the steps are made from, and is not shown. `at` is a build order, as `out` is, on the first step of each click, and is there only when something else on the slide comes between two of them: absent, they are a run straight after the object arrives. They come in their own order whatever the numbers say, never before the object is there or after it is gone. A page that shows the slide whole has the last step; a `.pptx` has an object for each click, each taking the place of the one before. |
| `gen` | dict | The code that made its `states`: `{lang, src, eg, of, is}`, `lang` `javascript` or `python`. `states` is what is played, and `src` runs only when somebody presses Run, drags one of its sliders or picks a way for it to change; `eg` is which way of the gallery it began as, `of` marks the code and what it started from at the last run, and `is` the steps that run made, so that steps changed by hand since can be told. |
| `oid` | str | This object's durable name, used to follow it through its own history and to match it across slides for a "move" transition. |
| `lid` | str | This object's name for links: minted the first time another object is linked to match it, unique across the deck. A copy of the object does not keep it. |
| `note` | dict | The note this object is linked to (Link in): `{id, p, s, c}` — the note's id, the notes page it was on, and the words and colour it last took — on a text box, whose words are the note's; `{id, p, pic}` on a picture of the note. One object of a note on a slide also has `k`, the ids of the note's pictures it has taken, and `nw` 1 when the note had no words. The notes page holds the note; the object shows it. A linked note's paragraphs in a logbook's text carry `data-nt`, the note's id. |
| `lnk` | list | The links this object follows, as `[{of, k}]`: `of` names the object it matches by that object's `lid`, and `k` is the link's type — `content`, `text`, `fill`, `turn`, `w`, `h`, `x` (left edges), `xc` (centres in a column), `xr` (right edges), `y` (top edges), `yc` (centres in a row), `yb` (bottom edges), `crop` or `anim`. Two objects share at most one of each three. A link stored with `size` opens as `w` and `h`, and one with `place` as `x` and `y`. The object named by `of` is where the arrow points; a change to either object reaches the other in what each link carries, and goes on along the other links of that type. |
| `crop` | dict | How this picture or figure is cropped. `t`/`r`/`b`/`l` trim each edge by a percentage; `shape` names one of the preset outlines, drawn **inside** the trim box so the same four handles move and size it; `path` is an outline you drew yourself, a list of `[x, y]` points in percent of the item's own box, which wins over both. The picture itself is never altered — a crop is a mask, so clearing it brings everything back. |
| `md` | int | 1 when this text box's words are Markdown source and what is drawn is that source rendered — headings, bullets, numbers, quotes, code, emphasis and links. Editing goes through the Markdown editor rather than the caret, because the face of the box is the output. |
| `lbl` | str | This object's label: the names, separated by spaces and the one in use first, that a reference (`\ref{fig:ice}`, `\eqref`, ...) anywhere in the project finds it by -- a figure or a table with a numbered caption, or an equation (which one numbers). A copy does not keep it while the original is there; a cut pasted back does. A heading of a logbook, and an equation in a logbook's or a box's words, keeps its label on its paragraph (`data-lbl`). |
| `eqn` | int | 1 when this equation box is numbered, label or none: its number is its place in reading order, drawn and never stored, as the file's `eqno` says. A copy is numbered too, with a number of its own. An equation in a box of words, or in a logbook's, says so on its paragraph (`data-eqn="1"`). |
| `maths` | int | 1 when this text box was built by the equation editor: its words are LaTeX between `$` or `$$` delimiters, typeset after every edit. |
| `bib` | int | 1 when this text box is a references box: it draws the list of the references the deck cites, worked out where it is drawn, and stores no words. |
| `bibCont` | int | 1 when this references box continues the list where the references box before it (in reading order) stopped, rather than starting it again. |
| `bibN` | int | How many references a references box followed by a continuation draws: the number that fitted on its slide when it was last drawn in the editor, so the show and every export break the list in the same place. |
| `cmp` | str | The set of clones this object is in: an id in the deck's `components`. |
| `cinst` | str | Which of the set's clones it is part of: the objects of one clone have the same. |
| `ci` | str or int | The collection box this object shows: the id of an item in the collection the deck's `col` names. A slide's box is the box its objects name. On a clone (an object with `cmp`) it is a number instead: which of the set's `items` it is. |
| `cit` | str | On a clone, the collection box it shows, as `ci` is on any other object. |
| `cr` | str | What of that box it shows: `title` (its title, or a note's heading), `text` (a note's words under its heading), `note` (a note's whole Markdown), `cell` (a collected cell's kept copy), `name` (the collection's own name, on a title slide), `tbox` (a collection's text box: its words, fill and colour), `shape` (a collection's shape) or `pic` (a collection's picture): one riding a box is put on that box's slide where it lies on it. |
| `cs` | str | A hash of the words this object last took from its box: Update from the collection writes them again only when the collection changed them, so a title retyped on the slide stays yours until then. Positions, sizes and animations are never taken. |
| `ct` | str | A hash of the words this object was given by its box: words that no longer hash to it are words you typed, and Update asks before it replaces them (keep yours, or take the collection's). (A chart's `ct` is its type.) |
| `cg` | str | Where Make or Update put this object, as `x,y,w,h,fh`: one still there is laid out again when its box gains or loses a part (a heading, its words); one you moved or sized stays where you put it. |
| `lkLock` | int or str | Set on an object of a part's slide: the part locked it, and this is the lock it had before (`1` for none, `"pos"` for position only), given back when the part is unlinked. |
| `kp` | str | Pictures: which picture of the deck's brand kit this is (`kit.pics`). A picture changed in the kit changes here, while the one here is still the kit's own. |
| `pfx` | dict | A picture's corrections, kept as settings over the untouched picture: `b` brightness and `c` contrast in whole percent from -100 to 100 (0 is the picture as taken), `s` colour saturation in whole percent from 0 (grey) to 400 (100 is as taken), `g` 1 for greyscale. Also `bl`, a blur, in pixels of a page 720 tall (0 to 60); `sh` sharpening, 0 to 100; `du` a recolour, `[dark, light]`, two colours or token references the picture is drawn between by how light it is; `tc` the colour that is see-through (`#rrggbb`) and `tt` how near a colour has to be to go with it, in percent (absent is exactly). A setting at its default is not stored; with no settings the picture shows as it came. A .pptx carries a recolour as `duotone` and an exact see-through colour as `clrChange`, both ways; a blur, a sharpening and a `tt` go as the picture drawn with them. A .pptx carries brightness and contrast as the picture's `lum` and greyscale (or a saturation of 0) as `grayscl`, both ways; any other saturation stays in the deck, and the export says so. A picture PowerPoint has already corrected with its newer effects arrives as PowerPoint drew the picture. |
| `shadow` | str or dict | A shadow under the object. Either a preset by name (`soft`, `hard` or `lift`) or the shadow's own numbers: `ang` the direction the shadow falls in degrees (0 to the right, 90 straight down, clockwise), `d` how far and `b` how soft, both in 1/720 of the page's height (the units the presets are made of: soft is `ang` 90, `d` 3, `b` 10, `a` 0.45; hard is 45, 5.66, 0, 0.55; lift is 90, 9, 20, 0.42), `a` the shadow's opacity from 0 to 1 (0 draws nothing but keeps the numbers), and `c` the shadow's colour (any colour or a token reference; absent is black). Absent is no shadow. A shape, picture, notebook figure, table, flip book, clip or text box can cast a shadow, and the shadow turns with the object. A .pptx carries the shadow as PowerPoint's outer shadow (direction as drawn on the slide, distance, blur, colour and opacity), both ways, and numbers that match a preset come back as the preset's name. |
| `chs` | int or float | Text boxes: character spacing, in em of the words: less than 0 is tighter, from -0.5 to 2. Absent is the face's own. Words can have their own: a span's `data-tfx` in the box's `html` is JSON of `chs`, `tol`, `tsh`, `tgl`, `tgr`, `tul` and `tcs`, where 0 is none here. A .pptx carries them all, on the box's words and on words of their own, both ways. |
| `tol` | dict | Text boxes: an outline round the letters, {w, c}: `w` in 1/720 of the page's height, as a border's weight is, and `c` any colour or a token reference. |
| `tsh` | dict | Text boxes: a shadow the words cast, {ang, d, b, a, c}: a `shadow`'s own numbers and units, always as numbers. |
| `tgl` | dict | Text boxes: a glow round the words, {b, a, c}: `b` how far in 1/720 of the page's height, `a` its opacity from 0 to 1 and `c` its colour or a token reference. |
| `tgr` | dict | Text boxes: words in a gradient, `{a, s}`: `a` which way it runs, in degrees (0 is left to right, 90 top to bottom), and `s` two to six `[place, colour]`, the place from 0 to 100 and the colour any colour or a token reference. It goes across all the words of the box, or of the span that has it. |
| `tul` | dict | Text boxes: an underline of its own kind, `{k, c}`: `k` `single`, `double`, `thick`, `dotted`, `dashed` or `wavy`, and `c` its colour or a token reference (absent is the words'). `u` is 1 beside it, which is the plain line of a reader that does not know it. |
| `tcs` | str | Text boxes: capitals, `small` or `all`. The words are kept as they were typed. |
| `arc` | int or float | Text boxes: a plain curve, from -100 to 100: over 0 the words are an arch, under 0 a valley. Absent is straight. Any other shape is `warp`, and a box has one or the other. A .pptx carries it as PowerPoint's own arch, both ways. |
| `warp` | dict | Text boxes: the shape its words are in, `{k, v, n, p, up, gr, ga, sp}`: `k` `arch`, `circle`, `wave`, `flag`, `rise`, `peak`, `stairs`, `bulge`, `fan` or `persp`, or empty when the letters only grow; `v` how much of it, from -100 to 100 (under 0 it goes the other way); `n` how many waves (absent is 1) and `p` where a wave or a circle starts, in degrees; `up` 1 when each letter stays upright; `gr` how much bigger the letters are at the far end, in percent from -80 to 300, and `ga` which way they grow, in degrees (absent is 0, to the right; 90 is down); `sp` space added between the letters, in em. A list, a formula and words in columns have no shape. A .pptx carries the nearest of PowerPoint's own text shapes, both ways. |
| `adj` | dict | Shapes: the values its yellow handles drag, by PowerPoint's own names (`adj`, `adj1`, …) and in its own whole numbers: 100000 is all of the side the value is a share of, and an angle is in 60000ths of a degree. A value the shape starts with is absent, and so is the whole of it when every value is. A .pptx carries them both ways. |
| `bds` | str | The dash of a border (`bdc`, `bw`), and of the outline of a shape with words in it: `dash`, `dot`, `dashdot` or `lgdash`, as `style` is a shape's. Absent is solid. |
| `rad` | int or float | How round the corners are, in 1/720 of the page's height, from 0 to 400: of a text box, a picture, a figure, a table, a clip, a flip book, a code box, a chart with a border, an HTML box, a web page or a camera. Absent is as its kind comes. (A shape's are its `adj`.) |
| `glow` | dict | A halo round the object, `{b, a, c}`: `b` how far it reaches in 1/720 of the page's height, `a` its opacity from 0 to 1 (absent is 0.6) and `c` its colour or a token reference (absent is `@accent`). |
| `soft` | int or float | How far the object's edges fade into the page, in 1/720 of the page's height, from 0 to 100: of a picture, a figure, a clip, a flip book, and a shape or a text box with a fill. |
| `refl` | dict | The object upside down under itself, `{s, a, d, b}`: `s` how much of it shows, from 0 to 1, `a` how solid it starts (absent is 0.5), and `d` the gap and `b` the blur in 1/720 of the page's height (absent is 0). |
| `fill` | int | Shapes: 1 when it has a fill: `fp`, else `grad`, else `fillc`, else a tint of its outline. |
| `fp` | dict | A shape's fill, or a text box's background (while `bg` is not 0), that is a picture or a pattern. `{k:'pic', src, w, h, c}` is a picture: its bytes as a data URI, its own size in pixels and its average colour. It covers the area, cropped, `x` and `y` (-100 to 100, absent is 0) which part shows; with `t` 1 it is tiled, `s` a tile's size in percent of the picture's own on a page 720 tall (5 to 800, absent is 100), `x` and `y` how far the tiles are moved in percent of one. `{k:'pat', p, f, b}` is one of PowerPoint's 54 patterns by its name there (`pct20`, `wdUpDiag`, …), its foreground and background colours or token references. `bgop` is its opacity. A .pptx carries both as PowerPoint's own fills, both ways. |
| `blend` | str | How the object mixes with what is under it: `multiply`, `screen`, `overlay`, `darken`, `lighten`, `color-dodge`, `color-burn`, `hard-light`, `soft-light`, `difference`, `exclusion`, `hue`, `saturation`, `color` or `luminosity`; absent is normal. A .pptx has no such thing, so the object goes as a picture of itself and what is under it, and the export says so. |
| `grad` | dict | Shapes only: a gradient fill, drawn in place of `fillc` (`fill` is 1 beside it). `type` is `linear` or `radial`; `ang` is the direction of a linear gradient in degrees on the screen (0 runs left to right, 90 top to bottom, with the first stop at the start); `cx`/`cy` are the centre of a radial gradient in percent of the box (absent is 50); `stops` is `[{o, c}]`, at least two (the editor makes at most ten), `o` from 0 to 1 in increasing order and `c` any colour (with its own opacity) or a token reference. `a` and `b` repeat the first and last stop's colours for older readers, and a gradient with no `stops` is read from them. A .pptx carries every stop, the angle and the centre as PowerPoint's own gradient, both ways. |
| `rings` | list | A merged shape's outline (`shape` "free", made by Object > Arrange > Merge shapes): a list of closed rings, each a list of three or more `[x, y]` points from 0 to 1 across and down its box. A ring inside another is a hole (drawn even-odd). A .pptx gets it as a freeform shape. On any other shape it is dropped when the file is read. |
| `flipH` | int | 1 when what this shows is mirrored left to right — a picture, a shape, a notebook figure's picture, a flip book's pages, a clip, a camera. The box and a text box's words are never mirrored. A .pptx carries it as PowerPoint's own flipH, both ways. |
| `flipV` | int | 1 when what this shows is mirrored top to bottom, as flipH is left to right. |
| `walk` | dict | Code boxes: a walkthrough, `{s, f, r}`: `s` its steps in order, each a click of the show, `{l, t, o}` — `l` the lines lit, `"3-5, 8"`, counted from 1 (absent lights every line), `t` words shown under the code, `o` 1 for the step that lights the output, which is not on the slide before it; `f` 1 when the first step is lit as the code arrives, with no click; `r` how many lines are shown at once, the code moving to the lit ones (absent is all). A `.pptx` has a text box a step, each arriving on its click as the one over it fades. |
| `sliders` | list | An animated drawing or a code box that runs: the values in its code that have a slider on the slide, `[{n, lo, hi, step, opts, label}]`: `n` the value's name in the code, `lo`, `hi` and `step` what a number may be, `opts` the words to pick from and `label` its name on the slide, each absent where the comment beside the value says it. In the editor a slider changes the code; in the show the object is redrawn and the file stays as it is. A reader that does not know it shows the object as it was made. |
| `film` | dict | Pictures: an animated drawing, `{lang, src, eg, dur, rep, back, hold, still, stops, n, h, s, d, pal, of}`: its code (`lang` `javascript` or `python`, `src`; `eg` the example it began as) and what the code drew, which is all that is ever played. `d` is `n` moments packed as text, `s` the words and colours in them, `h` how high it is when it is 10000 wide. It lasts `dur` seconds, plays `rep` times (0 until its slide is left), `back` 1 for there and back; `stops` are how far through (0 to 1) it waits for a click, `hold` 1 when it waits before it begins. The moment `still` stands for it where nothing moves, and `src` of the picture is that moment; `of` is that `src`'s length, which says the picture is still this drawing, and `pal` which colours it is in. A reader that does not know it shows the picture. |
| `mmd` | dict | Pictures: the Mermaid text this one is drawn from, `{t, k, w, h, c, n}`: `t` the text; `k` Mermaid's name for the kind of diagram, `w` and `h` the drawing's own size; `c` `[[colour, name]]`, the colours in the SVG that are the presentation's and which each is (`ink`, `page`, `surface`, `accent`, `line`, `quiet`, `warm`, `lift`, `on` for words on a chart colour, `s0` to `s5` the chart palette, or a mix, `accent%22page`), so the picture is drawn in the colours of the slide it is on with nothing but the file; `n` the length of `src`, which says the picture is still that drawing (a picture put in its place is not). With `t` alone and no `src` it is drawn when it is first shown. A reader that does not know it shows the picture. |
| `lockar` | int | 1 to keep this item's shape while it is dragged by a resize handle: the other side follows, so a logo stays square and a plot keeps its proportions. The shape itself is not stored — it is read off the box when the drag begins — and holding Shift during a drag does the opposite of whatever this says. |
| `fbtn` | int | Flip books only: 1 to give the book one button per figure instead of the back/forward arrows, so any figure is one click away. A named frame names its button. |
| `pgAt` | list | Flip books only: the click each page turn is on, when the turns were given clicks of their own (the Animation pane's Own clicks): build orders, in the order the turns happen, so other builds can sit between them. Absent, the pages are a run straight after the book arrives. |
| `fside` | int | Flip books only: 1 to turn the pages by clicking the picture, its left half back and its right half forward, with no buttons shown. Not written together with `fbtn`. |
| `lh` | int or float | Text boxes and tables: the space a line takes, as a multiple of the type size — 1 is single, 1.5, 2, or any typed value from 0.5 to 3. Absent is the default. A `.pptx` carries it as `lnSpc`, both ways. |
| `pspace` | int or float | Text boxes: the space before each paragraph after the first, in em of the box's type size (the editor shows it in points), so it grows with the type on a bigger page. A `.pptx` carries it as `spcBef`, both ways. |
| `paft` | int or float | Text boxes: the space after each paragraph, in em of the box's type size (shown in points), added to the next paragraph's space before as PowerPoint adds them. A `.pptx` carries it as `spcAft`, both ways. |
| `name` | str | What to call this object in the Objects pane, in the Selection Pane of an exported `.pptx`, and anywhere else it has to be listed. Absent means the object is described by its kind and its content. |
| `fold` | str | The folder of Layers this object is filed in, by its name: a folder is there while an object names it. It changes nothing on the slide. On a code box the number 1 is its collapse instead (see `code`). |
| `flow` | int | 1 on a logbook page's text box: it shows that page's share of the deck's running text (`flow`), sits in the margins and holds no words of its own. |
| `wrap` | str | On a logbook's page, how the running text goes round this object: `square` (down both its sides, or the side `wside` names), `tb` (above and below only), `behind` (the text runs over it) or `front` (it covers the text). Absent: square for a picture, figure, chart, table, shape or code box; front for a text box. |
| `wside` | str | With `wrap` `square`: `l` or `r`, the side the TEXT goes, or `big`, whichever side has more room; absent is both sides where each has room to read, as Word's Square is. |
| `link` | dict | What happens when this object is clicked while presenting. An **allow-listed action**, never a piece of script: `to` is either `"url"` with an `href` (http, https or mailto only) or `"slide"` with a `sid` — the target slide's durable name, so reordering the deck cannot break the link the way a slide *number* would; or `"script"` with an `id`, one of the deck's `scripts`, run when the object is clicked in the show (Code > Scripts > Add button). |
| `alt` | str | What this picture **shows**, for somebody who cannot see it: the image's alt text in every rendered page, and its description in an exported `.pptx`. A **caption** says what to think about the figure and everyone reads it; **alt text** says what is in it and is read instead of it. |
| `want` | str | A figure frame's: what the layout slot it came from is for — `picture`, `logo`, `bg` (a background picture, behind everything), `table` or `chart`. Empty, it says so, and a click puts one there; laying a slide out puts the slide's own pictures, tables and charts into the slots for them. |
| `role` | str | A text box's part in its layout: `footer` (a placeholder footer) or `num` (the slide's own number — `{n}` and `{N}` read the slide it is on). The layout's, so a change of layout does not take it for a title. |
| `posterT` | int/float | A clip's: the second its poster frame was taken at, marked on the Clip pane's trim bar. |
| `dec` | int | 1 when this picture carries no information — a rule, a texture, a logo already named in the words. It is then marked decorative and skipped by a screen reader, rather than announced as an unlabelled image. Empty alt text is how you set it, because "I have not written this yet" and "there is nothing to write" must not look the same. |

`alt` and `dec` are the two halves of one answer, and a picture with
neither is a picture nobody has decided about yet: it falls back to
whatever the object is already called, because "unlabelled image" helps
nobody.

`hide` and `priv` are two different silences: a hidden object is shown
to **nobody** — not you, not the audience, not a PDF — while a private
one is shown to you and hidden from everyone else.

### A text box's words

`text` is the words of a box, a line for each paragraph, and `html` the same
words with what only some of them wear. A box of plain words has no `html`.
The `html` is one `<p>` for each paragraph, none inside another, and a
paragraph says what it is in attributes:

| attribute | what it is |
| --- | --- |
| `data-lvl` | Its level, 1 to 8. Absent is the first. |
| `data-list` | Its marker: `bullet`, `circle`, `square`, `dash`, `arrow`, `check`, or for a number `number`, `paren`, `alpha`, `alpha-upper`, `roman`, `roman-upper`. Absent is none, and then the rest of a marker's are not read. |
| `data-start` | The number its list starts at. |
| `data-ln` | The list it is in, when a box has several that are numbered apart: points with the same one count on. |
| `data-lm` | A marker of its own in place of the kind's: a symbol, or up to twelve letters. |
| `data-lf` | The words round its number, `#` standing for the number: `#)`, `Step #:`. |
| `data-lc`, `data-ls` | The marker's colour (or a token reference), and its size as a multiple of the words', from 0.5 to 3. |
| `data-li`, `data-lg` | How far in the marker ends, and how far past that the words start, in em of the box's type. |
| `data-lt` | The space above the point, in em of the box's type. |
| `data-wz`, `data-wc` | The size of its words as a multiple of the box's, from 0.3 to 3, and their colour. |
| `data-al` | Its own alignment: `l`, `c`, `r` or `j`. |
| `data-lh` | Its line spacing, a multiple of single. |
| `data-sb`, `data-sa` | The space before and after it, in points. |

A reader that does not know a marker's look draws the kind `data-list` names.
A .pptx and a .docx carry all of it both ways.

Words highlighted are a span with `data-hl="1"` and the colour as its
`background-color`. A highlight with a style of its own says so beside that
in `data-hs`, JSON of what is not as the style comes: `k` what is drawn
(absent a marker; `pen`, `brush`, `fade`, `box`, `hatch`, `dbl`, `wave`,
`dash` or `dot`), `c` its colour or a token reference, `o` how strong it is
from 0 to 1, `i` the colour of the words on it (`own` for the one they have),
`t` how thick and `y` where its middle is, in percent of the letters' height
from their top, `r` how far it reaches past the words in em, `n` how round
its corners are and `w` how thick its lines are in percent, `s` how far its
ends lean in degrees, and `g` the gap or the length of one wave or dash in
em. A reader that does not know a style draws a plain highlight.

### Anchoring

An item may name one **anchor** in `anch` — `tl` `tc` `tr` `cl` `c` `cr`
`bl` `bc` `br` — and then its `x`/`y` are measured from that corner or
edge rather than from the top left. A footer pinned `bl` stays the same
distance off the bottom whatever shape the page becomes; a page number
pinned `br` stays in its corner. Absent, `x`/`y` mean exactly what they
always did.

One anchor per item, deliberately: an anchor per axis is what a
constraint solver grows out of, and this is not one.

### Colours and tokens

A colour field (`color`, `fillc`, `bgc`, `txcol`, `bgcol`) holds a CSS
colour — or a **token reference**: the string `@accent`, naming an
entry in the deck's `tokens.c`. A shadow's `c`, each gradient stop's
`c` (in `grad`), a pattern's two colours (in `fp`) and a recolour's (in
`pfx`) take a token reference too. A reference is not a copy,
so changing the token changes every item wearing it.

A text box may set `txop` for the opacity of its words and `bgop` for the
opacity of its background, each from 0 (clear) to 1 (solid). `op` remains
the opacity of the whole object, words and background together.
A text box's words may have character spacing, an outline, a shadow and a
glow of their own (`chs`, `tol`, `tsh`, `tgl`), and so may some of
them: a span's `data-tfx` in `html`. Some words of a box, or of a logbook's
text, are left blank in handouts by a span's `data-hh="1"`.

## Folders

A folder keeps separate files together -- presentations,
logbooks and starboards, each a file of its own. Its record is a deck
entry of `kind` `"binder"` (the name it had before folders), with no
slides of its own:

- `members` -- `[{deck, own}]`, in order: each file by its name; `own`
  1 for a file kept in the folder, absent for one that is only linked
  (it lives where it lives).
- `at` -- the file shown last.
- `shows` -- custom shows across its files: `[{id, name, runs}]`, each
  run a stretch of one file's slides `{deck, a, b}`, from the slide named
  `a` to the slide named `b` by the slides' `sid`. Slides added, moved
  or removed inside a file leave a run meaning the slides it was made of.

The UI calls a folder a **project**, and its record also holds
the project's file tree (the `kind` is still `"binder"`, so every older
file opens):

- `members[].loc` -- the folder of the project a file sits in, a path
  like `chapters/old`; absent at the top.
- `dirs` -- the project's folders, sorted, so an empty one is kept.
- `kit` -- the id of the brand kit the project's new presentations start
  with. A kit the project keeps is one of its `files`, a text file
  `brand kits/<name>.junoview-kit`: `{"kind": "junoview-brand-kit", "v": 1,
  "kit": {...}}`, as an exported kit is. A template it keeps is
  `templates/<name>.junoview-template`: `{"kind": "junoview-template", "v":
  1, "template": {id, label, when, kind, deck}}`, `kind` `deck`, `poster`,
  `starboard` or `logbook`.
- `look` -- how File control is shown to people when the project is
  presented: `list` or `spot`; absent, as cards.
- `about` -- the line under the project's name there.
- `files` -- what is not a presentation: `[{id, path, type, size, w, h,
  text, data}]`. `id` is the file's own (letters, digits, `_` and `-`);
  `path` its place, `images/map.png`; `text` a references (`.bib`) or text
  file's words. A picture's bytes are kept in the browser's store under its
  id, not in the record; `data` (a `data:` URL) carries them only while the
  record travels -- in a downloaded project, or a project read from disk --
  and the page takes them into its store when the project opens. `lbl` is a picture's label while it is not placed anywhere -- the
  names a reference finds it by, as an object's `lbl` -- and moves onto
  the picture when it is placed.
- `pnotes` -- each picture's notes, as named tabs: `{key: [{id, name,
  text}]}`. The key is `f:` and the id of a picture file of the project,
  or `s:` and a short hash for a picture held only inside a presentation
  (deck.js `picSig`: FNV-1a of its length, a colon and its last 64
  characters, in base 36). A picture has at most twelve tabs, each `id`
  once; a `name` is 1 to 60 characters (`Notes` otherwise). The notes of
  a file the project no longer has are dropped, and a picture's notes
  follow it when it becomes a file of the project.
- `albums` -- the project's photo albums: `[{id, name, loc, pics}]`.
  `pics` are the pictures in the album by file id, in its order, each
  once; a picture in an album stays where it is in the project, is still
  in All images, and may be in several albums. `loc` is the folder of the
  project the album sits in, absent at the top; a `name` is 1 to 80
  characters (`Photo album` otherwise).

A path never holds `..`, an empty part or a character a file name may
not (`junoview.notebook.presentations.project_path` and deck.js
`projPathNorm` make one the same way). A picture put on a slide from the
project keeps `pf`, the file's id, beside its own copy of the bytes, so
the project's All images lists where each file is used and Refresh puts a
replaced file back into every slide using it.

**On disk** a folder is a directory, as a zarr store is:
`Name.junoview/` holds `group.junoview.html` -- the record, each member
with the `file` (kept in it) or `link` (a link file) it is in the folder
-- one `.junoview.html` for each file kept in it, each opening by itself,
and for each linked one a `<name>.link.json`:
`{"junoview": "link", "name", "kind", "file", "where"}`. A directory of
`.junoview.html` files with no group file opens as a folder of all of
them, in name order (`junoview.notebook.presentations.folder_bundle`).
A project's other files are real files at their paths beside the group
file -- `images/map.png`, `references.bib` -- and every folder of it is a
folder there, empty or not; the group file's `files` lists them without
their bytes, which are read back from those paths. The `.junoview.html`
of a presentation stays at the top of the directory whatever folder of
the project it sits in (`loc` says which).

## Editing a deck from Python

The public API is a live view over the file's JSON: it changes the same dicts
the editor reads, so fields added by a newer browser are not lost on save.
The numbered verbs are 1-based, like the numbers on screen; ordinary indexing
through `deck.slides` remains Python's usual zero-based indexing.

```python
from junoview import Deck, open_deck

deck = open_deck("talk.junoview.html", name="Conference talk")
deck.slide(3).figures["toe_map"].place(x=8, w=60)
deck.remove_slide(7)
problems = deck.save("talk.json")   # the explicit target chooses JSON

# Data already in memory uses the same live view.
view = Deck.from_json(deck.raw)
```

`save()` returns the validator's problems and writes unless `strict=True`
finds an error. An `.ipynb` target requires a deck opened from a notebook,
because this API does not invent notebook cells; an `.html` target requires
an existing Junoview HTML wrapper, because the wrapper belongs to the browser
exporter. Any other explicit suffix writes JSON. A suffixless target, or
`save()` with no new path, preserves the source form.

A file that writes each long string once (form 2, above) opens as the
same plain view — `item.raw["src"]` is the picture's `data:` URI, never
a name — and `save()` writes it back the way it came, so a script that
moves a figure does not double the file. `save(pack=True)` writes any
file's own shape that way and `save(pack=False)` the older way, each
under the block `id` of its form; `junoview.notebook.deck_pack`
(`loads`, `dumps`, `unpack`, `pack`) is the format itself, for a script
that reads the JSON without this API.

`save(pack=True)` of a page saved by a Junoview from before form 2
changes one thing in the page besides its data. The script that page
carries (the one behind *Open in Junoview*) finds the data by the
older `id` alone, so under form 2's `id` the button would do nothing
and say nothing: that script's one lookup, `$('junoview-data')`, is
written as `($('junoview-data-2')||$('junoview-data'))`. Nothing else
in the page is touched, a slide's own words that happen to read the
same are in the data and stay as they are, and `save(pack=False)`
afterwards leaves the script finding either `id`. What the page then
hands over is form 2's text, which a Junoview that reads the form
opens and an older one refuses (above).

A save that fails leaves the file as it was: the text is written
beside the file and moved over it once it is whole, half an emoji left
in a text box (a lone surrogate) is written as its `\uXXXX` escape on
every path, and a file marked read-only is refused before anything is
written. Where the move is not allowed — Windows does not move a file
over one that anything still has open (`with open(path) as f: ...
deck.save()`, a viewer, an indexer), and a folder may refuse a new file
while the file in it may be written — the text, written out whole by
then, goes into the file where it is, as every save did before this;
only a disk that fills during that write can then leave the file short.

## Checking a file

```python
from junoview.notebook.deck_schema import validate_deck
from junoview.notebook.presentations import deck_json

for problem in validate_deck(deck_json(text)):
    print(problem.level, problem.path, problem.message)
```

`deck_json` reads a file's text in either form, page or bare, and hands
back the decks with every string where it is used. (`validate_deck` and
`as_presentations` also take a form 2 object as it was parsed, and read
a copy of it unpacked: a picture's `src` is checked, never the name the
file writes in its place. `as_presentations` unpacks under the
package's limit unless it is given another, or `None`.)

An empty list means there is nothing to say. Unknown keys are
**warnings**: the format has grown by adding keys, older files carry
keys since retired, and a hand-edited deck with one stray field is
still basically fine.
