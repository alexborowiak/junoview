"""The Symbol and Wingdings fonts' letters, as the characters they look like.

Office writes a symbol put in from one of these fonts as its place in the
font (U+F061 for Symbol's alpha), or as the plain letter at that place (an
``a`` set in Symbol). Neither shows without the font. The deck's own table
for Word files is in ``57s2-word-styles.js``; a test keeps the two the same.
"""

from __future__ import annotations

#: the characters at 0x21 and on, and at 0xa0 and on
_SYMBOL = (
    "!∀#∃%&∋()∗+,−./0123456789:;<=>?"
    "≅ΑΒΧΔΕΦΓΗΙϑΚΛΜΝΟΠΘΡΣΤΥςΩΞΨΖ[∴]⊥_"
    "‾αβχδεφγηιϕκλμνοπθρστυϖωξψζ{|}∼",
    "€ϒ′≤⁄∞ƒ♣♦♥♠↔←↑→↓°±″≥×∝∂•÷≠≡≈…|—↵"
    "ℵℑℜ℘⊗⊕∅∩∪⊃⊇⊄⊂⊆∈∉∠∇®©™∏√⋅¬∧∨⇔⇐⇑⇒⇓"
    "◊〈®©™∑⎛⎜⎝⎡⎢⎣⎧⎨⎩⎪ 〉∫⌠⎮⌡⎞⎟⎠⎤⎥⎦⎫⎬⎭")
_WINGDINGS = {
    0x21: "✏", 0x22: "✂", 0x28: "☎", 0x2A: "✉", 0x36: "⌛", 0x37: "⌨",
    0x41: "✌", 0x43: "👍", 0x44: "👎", 0x45: "☜", 0x46: "☞", 0x47: "☝",
    0x48: "☟", 0x4A: "☺", 0x4B: "😐", 0x4C: "☹", 0x4E: "☠", 0x51: "✈",
    0x52: "☼", 0x53: "💧", 0x54: "❄", 0x6C: "●", 0x6E: "■", 0x6F: "□",
    0x71: "❑", 0x72: "❒", 0x75: "◆", 0x76: "❖", 0x9F: "•", 0xA7: "▪",
    0xA8: "◻", 0xAB: "★", 0xD8: "➢", 0xDF: "←", 0xE0: "→", 0xE1: "↑",
    0xE2: "↓", 0xE3: "↖", 0xE4: "↗", 0xE5: "↙", 0xE6: "↘", 0xE7: "⬅",
    0xE8: "➔", 0xE9: "⬆", 0xEA: "⬇", 0xEF: "⇦", 0xF0: "⇨", 0xF1: "⇧",
    0xF2: "⇩", 0xF3: "⇔", 0xFB: "✗", 0xFC: "✓", 0xFD: "☒", 0xFE: "☑",
    # numbers in a ring, and in a disc
    **{0x80 + i: c for i, c in enumerate("⓪①②③④⑤⑥⑦⑧⑨⑩")},
    **{0x8B + i: c for i, c in enumerate("⓿❶❷❸❹❺❻❼❽❾❿")},
}


def is_symbol_font(font: str) -> bool:
    return font.strip().lower() in ("symbol", "wingdings")


def symbol(font: str, at: int) -> str:
    """The character at place ``at`` of such a font, "" for none known."""
    if 0xF000 <= at <= 0xF0FF:
        at -= 0xF000
    if at == 0x20:
        return " "
    if font.strip().lower() == "wingdings":
        return _WINGDINGS.get(at, "")
    first, table = (0xA0, _SYMBOL[1]) if at >= 0xA0 else (0x21, _SYMBOL[0])
    return table[at - first] if 0 <= at - first < len(table) else ""


def symbol_words(words: str, font: str, own: str = "") -> str:
    """Words as they look: ``font`` is what they are set in, ``own`` the
    font named for symbols among them. A symbol neither knows stays as it
    is written."""
    plain, inserted = is_symbol_font(font), own if is_symbol_font(own) else font
    if not plain and not is_symbol_font(inserted):
        return words
    return "".join(
        (0xF020 <= ord(c) <= 0xF0FF and symbol(inserted, ord(c)))
        or (plain and ord(c) < 0x100 and symbol(font, ord(c))) or c
        for c in words)
