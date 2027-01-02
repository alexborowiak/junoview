"""The front door: an executed notebook in, a :class:`~.model.Document` out.

:func:`parse_notebook` walks the cells once, applying directives where present
and inference where not, folding grouped and stacked cells into single cards,
opening sections on markdown headings, and finally building the provenance
graph. Nothing downstream re-reads the raw notebook.
"""

from __future__ import annotations

import re
from typing import Any

# aliased: parse_notebook grew a `render_raw` keyword of the same name
from ..render.items import card_output_keys
from ..render.items import render_raw as _render_raw
from ..render.markdown import md_words, shows_nothing
from .chains import _build_chains
from .classify import (
    _UNPARSED,
    _classify_code,
    _csv,
    _infer_kind,
    _lead_comment,
    _parse_cell,
    _plot_title_from_code,
    _slug,
    _title_from_code,
)
from .directives import (
    _DISPLAY_TYPES,
    _lead_heading,
    anchors_in,
    cell_words,
    is_directive_line,
    split_directives,
)
from .languages import (
    as_hash_comment,
    cell_language,
    code_kinds,
    notebook_language,
    plot_title,
)
from .model import CodeStep, Document, Item, Section
from .outputs import as_dict, as_dicts, as_text, render_outputs
from .presentations import plain_presentations
from .variables import collect_variables
from .widgets import without_widgets

# An nbformat 3 output names each kind of data by a short key; version 4
# by its MIME type.
_V3_MIME = {"text": "text/plain", "html": "text/html",
            "svg": "image/svg+xml", "png": "image/png",
            "jpeg": "image/jpeg", "latex": "text/latex",
            "json": "application/json",
            "javascript": "application/javascript"}


def _v3_output(o: dict) -> dict | None:
    """One nbformat 3 output in version 4's shape, or None if unknown."""
    kind = o.get("output_type")
    if kind == "stream":
        return {"output_type": "stream", "name": o.get("stream", "stdout"),
                "text": o.get("text", "")}
    if kind == "pyerr":
        return {"output_type": "error", "ename": o.get("ename", ""),
                "evalue": o.get("evalue", ""),
                "traceback": o.get("traceback", [])}
    if kind in ("pyout", "display_data"):
        out = {"output_type": "display_data",
               "data": {m: o[k] for k, m in _V3_MIME.items() if k in o},
               "metadata": o.get("metadata", {})}
        if kind == "pyout":
            out["output_type"] = "execute_result"
            out["execution_count"] = o.get("prompt_number")
        return out
    return None


def upgrade_notebook(nb: dict) -> dict:
    """An nbformat 3 notebook (its cells inside worksheets) in the shape of
    version 4, which is all the parser reads; any other notebook as it is.
    Heading cells become Markdown headings."""
    if "cells" in nb or not isinstance(nb.get("worksheets"), list):
        return nb
    cells: list[dict] = []
    for ws in as_dicts(nb["worksheets"]):
        for c in as_dicts(ws.get("cells")):
            kind = c.get("cell_type")
            if kind == "heading":
                lv = c.get("level")
                lv = min(6, max(1, lv)) if isinstance(lv, int) else 1
                cells.append({"cell_type": "markdown", "metadata": {},
                              "source": "#" * lv + " "
                              + as_text(c.get("source", ""))})
            elif kind == "code":
                outs = [v for v in map(_v3_output,
                                       as_dicts(c.get("outputs"))) if v]
                cells.append({"cell_type": "code",
                              "metadata": c.get("metadata", {}),
                              "source": c.get("input", ""),
                              "outputs": outs,
                              "execution_count": c.get("prompt_number")})
            else:
                cells.append(c)
    return {**nb, "cells": cells, "nbformat": 4}


_HALF_RE = re.compile("[\ud800-\udfff]")


def _whole_text(v: Any) -> Any:
    """``v`` with every half emoji in its strings as the replacement
    character. A print cut through an emoji leaves one in the notebook's
    JSON as an escape, and no UTF-8 page can hold it. What has none comes
    back as the same object."""
    if isinstance(v, str):
        if v.isascii() or not _HALF_RE.search(v):
            return v
        return _HALF_RE.sub("\ufffd", v)
    if isinstance(v, list):
        li = [_whole_text(x) for x in v]
        return li if any(a is not b for a, b in
                         zip(li, v, strict=True)) else v
    if isinstance(v, dict):
        d = {_whole_text(k): _whole_text(x) for k, x in v.items()}
        return d if any(d.get(k) is not x for k, x in v.items()) else v
    return v


def _finalize_item(item: Item, used_slugs: set[str],
                   cell_by_id: dict[str, dict], anchors: set[str]) -> None:
    """Resolve a card from its grouped member cells plus any stacked cells.
    ``anchors`` holds the ones already given to a card."""
    members = sorted(item.members, key=lambda m: (m["order"], m["idx"]))
    multi = len(members) > 1

    def has_img(m):
        # a live embed (plotly/bokeh/…) is a figure face, same as an image
        return any(o.has_image or o.has_interactive for o in m["outputs"])

    # the card's face: the cell that draws the figure (or the last with output)
    primary = next(
        (m for m in members
         if m["d"].get("display", "").lower() in ("figure", "diagnostic")), None)
    if primary is None:
        primary = next((m for m in reversed(members) if has_img(m)), None)
    if primary is None:
        primary = next(
            (m for m in reversed(members)
             if any(not o.unseen for o in m["outputs"])), None)
    if primary is None:
        primary = members[-1]

    # this card's own code chunks (from its grouped members)
    own_steps: list[CodeStep] = []
    for m in members:
        d = m["d"]
        label = (d.get("step") or d.get("label")
                 or (d.get("subsection", "") if multi else "")).strip()
        own_steps.append(CodeStep(label=label, code=m["code"],
                                 outputs=m["outputs"], is_primary=(m is primary),
                                 lang=m["lang"]))

    # cells pulled in by `stack:` (referenced by id), folded in front
    stack_ids: list[str] = []
    for m in members:
        for sid in _csv(m["d"].get("stack", "")):
            if sid not in stack_ids:
                stack_ids.append(sid)
    own_idx = {m["idx"] for m in members}
    stacked_steps: list[CodeStep] = []
    for sid in stack_ids:
        cm = cell_by_id.get(sid)
        if cm is None or cm["idx"] in own_idx:
            continue
        label = (cm["d"].get("step") or cm["d"].get("label")
                 or cm["d"].get("title") or sid)
        stacked_steps.append(CodeStep(label=label.strip(), code=cm["code"],
                                      outputs=cm["outputs"], is_primary=False,
                                      lang=cm["lang"]))

    item.steps = stacked_steps + own_steps
    item.outputs = primary["outputs"]

    # display kind: first explicit non-code display wins, else infer from face
    display = ""
    for m in members:
        cand = m["d"].get("display", "").lower()
        if cand == "hidden":
            display = "hidden"
            break
        if cand in _DISPLAY_TYPES and cand != "code":
            display = cand
            break
    item.kind = display or _infer_kind(primary["outputs"])

    # give the face a default step label once it shares the fold with others
    if len(item.steps) > 1:
        for s in item.steps:
            if s.is_primary and not s.label:
                s.label = {"figure": "plot", "dataset": "load data",
                           "transform": "transform",
                           "metric": "compute"}.get(item.kind, "")

    explicit = next(
        (m["d"]["title"] for m in members if m["d"].get("title")), "")
    lang = primary["lang"]
    lead = [as_hash_comment(ln.strip(), lang)
            for ln in primary["code"].splitlines()
            if ln.strip() and not is_directive_line(ln)]
    commented = bool(_lead_comment(lead))
    # a figure that titles itself in code — fig.suptitle("…"),
    # ax.set_title("…"), title= — names its card when the author gave
    # neither a `#| title:` nor a leading `#` comment heading: the plot's
    # own name beats a function name or an echoed code line
    named = ""
    ptree = primary.get("tree", _UNPARSED)   # raw ast, cached at parse time
    if item.kind == "figure" or any(
            o.has_image or o.has_interactive
            for m in members for o in m["outputs"]):
        named = (plot_title(primary["code"], lang) if lang
                 else _plot_title_from_code(primary["code"], ptree))
    if explicit:
        item.title = explicit
    elif named and not commented:
        item.title = named
    else:
        item.title, item.title_echo = _title_from_code(
            primary["code"], ptree, lang)
    item.code_kinds = (code_kinds(primary["code"], lang) if lang
                       else _classify_code(primary["code"], ptree))
    item.code_kind = item.code_kinds[0]
    item.caption = (primary["d"].get("caption")
                    or next((m["d"]["caption"] for m in members
                             if m["d"].get("caption")), ""))
    # an AUTHOR-added label: explicit `#| title:`, a caption, a leading
    # `#` comment heading, or a title written into the plot call itself.
    # A title derived from function names or code lines is bookkeeping,
    # not labelling — the labelled/unlabelled filters key on this.
    item.labelled = bool(explicit or item.caption or commented or named)
    item.node_id = next(
        (m["d"]["id"].strip() for m in members if m["d"].get("id", "").strip()), "")

    member_ids = {m["d"].get("id", "").strip() for m in members}
    depends, seen = [], set()
    for m in members:
        for dep in _csv(m["d"].get("depends", "")):
            if dep not in seen and dep not in member_ids:
                seen.add(dep)
                depends.append(dep)
    item.depends = depends
    item.code_visible = any(
        m["d"].get("code", "").lower() in ("show", "shown", "visible", "true")
        for m in members)
    item.item_id = _slug(item.node_id or item.title or "item", used_slugs)
    # What a slide, a pin and a link know the card by: its `#| id:`, else its
    # cell's id. A name already taken is the first card's. With no stable
    # identity the anchor is the position, not the title-derived slug:
    # editing a figure changes its code-derived title but not its place in
    # the notebook, so a deck frame keeps pointing at it across a refresh.
    cid = primary.get("cell_id", "")
    item.anchor = next(
        (a for a in (item.node_id, f"cell:{cid}" if cid else "")
         if a and a not in anchors), f"cell:p{primary.get('idx', 0)}")
    anchors.add(item.anchor)


def parse_notebook(nb: dict, title: str | None = None,
                   render_raw: bool = True) -> Document:
    """Parse one executed notebook (its JSON dict) into a Document.

    ``render_raw=False`` skips building ``doc.raw_html`` (the linear
    "raw notebook" view) — for structural parses that only need the
    card/section model, like resolving a note-insertion target, where
    the raw view is rendered again by the real parse moments later.
    """
    used_slugs: set[str] = set()
    nb = without_widgets(_whole_text(upgrade_notebook(nb)))
    meta = as_dict(nb.get("metadata"))
    nb_lang = notebook_language(nb)
    nb_title = title or as_text(meta.get("title")) or None
    # an explicit --title or a notebook metadata title wins over an H1
    title_locked = nb_title is not None

    doc = Document(title=nb_title or "Untitled analysis")
    sem_meta = meta.get("semantic")
    if isinstance(sem_meta, dict):
        # plain: a notebook keeps its presentations as a list, and a packed
        # form found here is not unpacked
        doc.presentations = plain_presentations(
            sem_meta.get("presentations") or sem_meta.get("deck"))
    cur_section: Section | None = None
    cur_subsection = ""
    # the synthetic bucket holding content that appears before any heading; a
    # real heading of the same name may later claim it instead of duplicating
    auto_overview: Section | None = None
    group_index: dict[str, Item] = {}
    cell_by_id: dict[str, dict] = {}   # id -> member cell (for `stack:` lookup)
    pending_names: list[str] = []      # anchors in cells of their own
    all_members: list[dict] = []       # every code cell, to find stacked ids

    def ensure_section() -> Section:
        nonlocal cur_section, auto_overview
        if cur_section is None:
            # section slugs live in a "sec " namespace so a heading can never
            # steal a card's title slug (deck refs point at card ids)
            cur_section = Section("Overview",
                                  _slug("sec overview", used_slugs))
            auto_overview = cur_section
            doc.sections.append(cur_section)
        return cur_section

    nb_ids: set[str] = set()
    for idx, cell in enumerate(as_dicts(nb.get("cells"))):
        ctype = cell.get("cell_type")
        source = as_text(cell.get("source"))
        # an id met twice (a cell copied as text, two branches merged) is the
        # first cell's, and the other goes by its place as if it had none
        nb_id = str(cell.get("id") or "")
        nb_id = "" if nb_id in nb_ids else nb_id
        nb_ids.add(nb_id)

        if ctype == "markdown":
            handled_heading = False
            md_anchor = f"cell:{nb_id}" if nb_id else ""
            stripped = cell_words(source)
            lead = _lead_heading(source)
            if not lead:
                names, bare = anchors_in(stripped)
                if names and not bare.strip():
                    # a cell that is only an anchor names what comes next
                    pending_names += names
                    continue
            if lead:
                level, text, rest = lead
                names = anchors_in(
                    stripped[:len(stripped) - len(rest)])[0]
                text = anchors_in(text)[1].strip()
                text = md_words(text) or text
                if level <= 3:
                    # Every #/##/### heading opens its own REAL section (three
                    # tiers, each collapsible + hideable), in document order.
                    # Markdown headings are positional: two headings that share
                    # a title (e.g. a `## Summary` under each model) are two
                    # distinct sections, unlike the declarative `#| section:`
                    # directive which groups by name. The first h1 also names
                    # the document. #### and deeper stay lightweight kicker
                    # labels within their section.
                    if level == 1 and not title_locked:
                        doc.title = text
                        title_locked = True
                    if auto_overview is not None and auto_overview.title == text:
                        # a real heading claims the synthetic pre-heading
                        # "Overview" bucket rather than spawning a twin
                        cur_section = auto_overview
                        cur_section.level = level
                        cur_section.from_heading = True
                    else:
                        cur_section = Section(
                            text, _slug("sec " + text, used_slugs))
                        cur_section.level = level
                        cur_section.from_heading = True
                        doc.sections.append(cur_section)
                    cur_section.names += pending_names + names
                    pending_names = []
                    # the claim window closes at the first heading either way:
                    # a later "### Overview" deep in the document must not
                    # teleport its content into the preamble bucket
                    auto_overview = None
                    cur_subsection = ""
                    handled_heading = True
                else:  # level >= 4 -> in-section kicker label
                    cur_subsection = text
                    handled_heading = True
                # prose after the heading becomes a note
                if rest:
                    sec = ensure_section()
                    nid = _slug("note", used_slugs)
                    sec.items.append(Item(
                        kind="note", title=text if handled_heading else "Note",
                        caption=rest, is_note=True, subsection=cur_subsection,
                        item_id=nid, anchor=md_anchor or nid,
                        note_index=idx,
                        attachments=as_dict(cell.get("attachments"))))
            else:
                if stripped:
                    nid = _slug("note", used_slugs)
                    if shows_nothing(stripped):   # a comment, kept for later
                        continue
                    sec = ensure_section()
                    sec.items.append(Item(
                        kind="note", title="Note", caption=stripped,
                        is_note=True, subsection=cur_subsection,
                        item_id=nid, anchor=md_anchor or nid,
                        note_index=idx,
                        attachments=as_dict(cell.get("attachments"))))
            continue

        if ctype != "code":
            continue

        directives, code = split_directives(source)
        group_key = (directives.get("group") or directives.get("tag") or "").strip()
        seen_before = bool(group_key) and group_key in group_index

        # only the first cell of a group steers section / subsection context
        if not seen_before:
            if "section" in directives:
                sec_name = directives["section"]
                # group-by-name stays a TIER-2 concept: a positional ###
                # sub-heading that happens to share the name must not
                # capture directive-declared cells
                existing = next(
                    (s for s in doc.sections
                     if s.title == sec_name and s.level <= 2), None)
                if existing is None:
                    cur_section = Section(
                        sec_name, _slug("sec " + sec_name, used_slugs))
                    doc.sections.append(cur_section)
                else:
                    cur_section = existing
                cur_subsection = ""
            if "subsection" in directives:
                cur_subsection = directives["subsection"]

        # keyed by cell position: the same rendered fragments serve the cards
        # and the raw view (see the render_raw call below), and the data-jvout
        # stamp is how a raw-view placeholder finds its card's copy
        outputs = render_outputs(as_dicts(cell.get("outputs")),
                                 key=f"c{idx}")
        try:
            order_val = float(directives.get("order", idx))
        except ValueError:
            order_val = float(idx)
        member = {"d": directives, "code": code, "outputs": outputs,
                  "order": order_val, "idx": idx, "cell_id": nb_id,
                  "lang": cell_language(code, nb_lang)[0]}
        # parse the cell's code once, here; classify (title / plot title /
        # code kinds), chains and the variables index all reuse these two
        # trees instead of each running ast.parse again. Code that is not
        # Python has none: languages.py reads it for each of them
        member["tree"], member["tree_nomagic"] = (
            (None, None) if member["lang"] else _parse_cell(code))
        all_members.append(member)
        cell_id = directives.get("id", "").strip()
        if cell_id:
            cell_by_id.setdefault(cell_id, member)

        if seen_before:
            group_index[group_key].members.append(member)
            continue

        sec = ensure_section()
        item = Item(kind="", title="", subsection=cur_subsection, members=[member])
        sec.items.append(item)
        if group_key:
            group_index[group_key] = item

    # cells named in any `stack:` list are consumed (folded into figures,
    # not shown as their own card)
    consumed_ids: set[str] = set()
    for m in all_members:
        consumed_ids.update(_csv(m["d"].get("stack", "")))

    # resolve every code-derived card from its member cell(s) + stacked cells
    anchors: set[str] = set()
    for sec in doc.sections:
        for item in sec.items:
            if not item.is_note and item.members:
                _finalize_item(item, used_slugs, cell_by_id, anchors)

    # drop consumed standalone cards, hidden cards, and empty sections
    for sec in doc.sections:
        sec.items = [
            it for it in sec.items
            if (it.is_note or it.kind not in ("", "hidden"))
            and not (it.node_id and it.node_id in consumed_ids)
        ]
    # keep authored headings even when nothing lands under them
    doc.sections = [s for s in doc.sections if s.items or s.from_heading]
    # name any unnamed plot "Plot 1", "Plot 2", … (a figure with no explicit
    # title just echoes its first code line — give it a real name instead)
    plot_n = 0
    for s in doc.sections:
        for it in s.items:
            if (it.kind in ("figure", "diagnostic")
                    and (it.title_echo or not it.title.strip())):
                plot_n += 1
                it.title = f"Plot {plot_n}"
                it.title_echo = False
    # outline numbers ("2", "2.1", "2.1.3") make the three section tiers
    # unmistakable in the doc eyebrows. A tier the document never uses is
    # dropped from every number (# + ### with no ## reads "1.1", not
    # "1.0.1"); a tier that exists but hasn't opened yet stays as an
    # honest 0 ("0.1" for a ## before the first #) so two different
    # sections can never share a number.
    present = {max(1, min(3, s.level)) for s in doc.sections}
    counters = [0, 0, 0]
    for s in doc.sections:
        lv = max(1, min(3, s.level))
        counters[lv - 1] += 1
        for i in range(lv, 3):
            counters[i] = 0
        s.number = ".".join(str(counters[i]) for i in range(lv)
                            if (i + 1) in present)
    _build_chains(doc)
    # while the cards still hold their member cells (`members` is
    # build-only): the sidebar's Variables view needs the raw code
    doc.variables = collect_variables(doc)
    if render_raw:
        # the raw view reuses this parse's rendered outputs (no second
        # render_outputs pass over multi-MB figures), and any output whose
        # payload a card already embeds becomes a lightweight placeholder
        # that app.js fills by cloning the card's node on first open
        cards = [it for s in doc.sections for it in s.items]
        doc.raw_html = _render_raw(
            nb,
            outputs_by_idx={m["idx"]: m["outputs"] for m in all_members},
            card_keys=card_output_keys(doc),
            anchors={idx: it.anchor for it in cards for idx in
                     ([it.note_index] if it.is_note
                      else [m["idx"] for m in it.members])})
    return doc
