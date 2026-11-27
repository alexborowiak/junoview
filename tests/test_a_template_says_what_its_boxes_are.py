"""A slide template declares what each of its boxes is.

`a.style` (a name from STYLE_DEFAULTS: title / h1 / h2 / h3 / body / small /
caption, plus types a deck invents) is the editor's only vocabulary of
"heading". Each text slot of the LAYOUTS catalogue must carry it, or a Title
placeholder is just 5%-of-page bold text that the outline, "apply to all
headings", the standardiser and the .pptx export cannot tell from a bold
sentence.

Driven over all ten layouts that carry text: each text box arrives typed
title @7.2, h1 @5 or body @3.9 (the 21pt default) as its slot says.
"""

from __future__ import annotations

import re

# the built-in eight, with the size each one means
STYLE_SIZES = {
    "title": 7.2, "subtitle": 3.4, "h1": 5.0, "h2": 3.8, "h3": 3.0,
    "body": 3.9, "small": 2.0, "caption": 1.7,
}


def _slide_layout_block(js: str) -> str:
    """LAYOUTS, up to where the poster templates begin."""
    i = js.index("  var LAYOUTS=[")
    j = js.index("{id:'poster-3col'", i)
    return js[i:j]


def test_every_slide_template_text_slot_declares_its_type(out):
    block = _slide_layout_block(out)
    slots = re.findall(r"\{k:'text',[^}]*\}", block)
    assert len(slots) >= 14, f"only found {len(slots)} text slots"
    untyped = [s for s in slots if "style:'" not in s]
    # none: every slot, the subtitle included, has a type
    assert untyped == [], untyped


def test_a_stamped_box_is_not_born_already_drifting(out):
    """A slot stamped `h1` at 4.4 when Heading 1 is 5.0 is reported as
    drift by stdMatchesStyle the moment the slide is made -- a worse
    answer than being untyped. So the sizes moved onto the style's own
    number in the same edit."""
    block = _slide_layout_block(out)
    for slot in re.findall(r"\{k:'text',[^}]*\}", block):
        m = re.search(r"style:'([a-z0-9]+)'", slot)
        if not m:
            continue
        sid = m.group(1)
        assert sid in STYLE_SIZES, f"unknown type {sid} in {slot}"
        size = re.search(r"size:([0-9.]+)", slot)
        assert size, slot
        want, got = STYLE_SIZES[sid], float(size.group(1))
        # stdMatchesStyle's own tolerance is 1.03
        assert abs(got - want) / want <= 0.03, (
            f"{sid} slot is {got} where {sid} means {want}: {slot}")


def test_apply_layout_stamps_the_type_onto_a_new_box(out):
    """Written straight onto the box, never through applyStyleTo, which
    would overwrite the template's own size, align and weight with the
    style's defaults. The template's look wins; only the name is added.

    The name is the one chosen for that slot. A layout names the base type
    (title, h1, body), and ``pres.slot`` redirects the slot to a variation
    chosen on the type's own page in the Style system, so new slides use it.
    """
    assert "          var sid=it.style;" in out
    assert ("          if(sid&&pres.slot&&pres.slot[sid]"
            "&&styleDef(pres.slot[sid]))") in out
    assert "            sid=pres.slot[sid];" in out
    assert "          if(sid&&styleDef(sid)) nb.style=sid;" in out
    assert "          next.push(nb);" in out


def test_the_reuse_branch_deliberately_does_not_stamp(out):
    """applyLayout's other branch pairs existing boxes to new slots by
    ordinal position (`texts[ti++]`), so stamping there would type a body
    paragraph as a Title merely because it came first. Re-laying a slide
    must not rename what is already on it."""
    i = out.index("  function applyLayout(s,layout){")
    body = out[i:out.index("  function layIcon(layout){", i)]
    reuse = body[body.index("var t=texts[ti++];"):body.index("} else {")]
    assert "style" not in reuse, reuse


def test_the_layout_builders_palette_names_real_types(out):
    """Its buttons are literally called Title, Heading and Body text, so
    a layout designed with them has to produce those."""
    # each slot carries its icon after it
    assert "style:'h1'},'text']," in out
    assert "style:'h2'},'text']," in out
    assert "style:'body'},'text']," in out
    assert "          if(base.style) it.style=base.style;" in out


def test_every_poster_slot_is_typed_at_the_page_scale(out):
    """A poster's type scale is the page's, not the 16:9 ladder's, so each
    template declares its own `scale` (one size per type) and every text slot
    wears a built-in name at exactly that size. applyLayout seeds pres.scale
    from it, styleDef reads the seed under the deck's overrides, and a style
    set keeps it (see test_a_poster_seeds_its_scale)."""
    js = out[out.index("{id:'poster-3col'"):]
    js = js[:js.index("  function applyLayout")]
    tmpls = re.split(r"(?=\{id:'poster-)", js)
    tmpls = [t for t in tmpls if t.startswith("{id:'poster-")]
    assert len(tmpls) == 8, len(tmpls)
    for t in tmpls:
        tid = re.match(r"\{id:'([a-z0-9-]+)'", t).group(1)
        sc = re.search(r"scale:\{([^}]*)\}", t)
        assert sc, f"{tid} declares no scale"
        scale = {k: float(v) for k, v in
                 re.findall(r"([a-z0-9]+):([0-9.]+)", sc.group(1))}
        for slot in re.findall(r"\{k:'text',[^}]*\}", t):
            m = re.search(r"style:'([a-z0-9]+)'", slot)
            assert m, f"{tid}: untyped slot {slot}"
            size = float(re.search(r"size:([0-9.]+)", slot).group(1))
            assert scale.get(m.group(1)) == size, (tid, m.group(1), size, slot)
        # a footer is small print, never a Caption: the built-in caption is
        # italic and coloured, which the slot is not
        assert "style:'caption'" not in t, tid
