"""Proofread's rules, the parts that need no browser: each is a function
over plain text, run here on the words it is meant to catch and on the
words it must leave alone.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from junoview import assets
from junoview.notebook.deck_schema import validate_deck
from junoview.notebook.presentations import as_presentations


def _run(expr: str):
    from helpers_js import js_engine
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    # the rules only declare, so the whole part runs as it is
    script = (assets.load("js/deck/57q2-logbook-proof-rules.js")
              + "\nconsole.log('@'+JSON.stringify(" + expr + "));\n")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "run.js"
        p.write_text(script, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True,
                           encoding="utf-8", env=env, timeout=60)
        assert r.returncode == 0, r.stderr[:3000]
        line = [ln for ln in r.stdout.splitlines() if ln.startswith("@")][-1]
        return json.loads(line[1:])


def _found(paras, **opt):
    """What Proofread finds in these paragraphs: (kind, words, fix)."""
    ps = [p if isinstance(p, dict) else {"t": p} for p in paras]
    opt.setdefault("lang", "en-GB")
    got = _run(f"lbProofRun({json.dumps(ps)},{json.dumps(opt)})")
    return [(f["k"], f["w"], f.get("fix")) for f in got]


def test_a_sentence_ends_where_a_reader_ends_it():
    text = ("Smith et al. (2020) found it. See Fig. 3 for details. It was "
            "3.5 m high! Done? Yes, e.g. here. J. Smith agreed etc. The end")
    spans = _run(f"lbProofSents({json.dumps(text)})")
    assert [text[a:b] for a, b in spans] == [
        "Smith et al. (2020) found it.", "See Fig. 3 for details.",
        "It was 3.5 m high!", "Done?", "Yes, e.g. here.",
        "J. Smith agreed etc.", "The end"]


def test_a_word_twice_in_a_row_and_what_is_left_to_finish():
    got = _found(["This is is a test of the the system. He had had enough, "
                  "and said that that was that.",
                  "TODO check this ??? and [citation needed] here. Really?? "
                  "XXXL shirts. Error! Reference source not found."])
    assert [g for g in got if g[0] == "rep"] == [
        ("rep", "is is", "is"), ("rep", "the the", "the")]
    assert [g[1] for g in got if g[0] == "todo"] == [
        "TODO", "???", "[citation needed]",
        "Error! Reference source not found."]


def test_a_word_three_times_in_a_row_is_one_finding():
    assert _found(["So The the the end came."]) == [
        ("rep", "The the the", "The")]


def test_cells_and_lines_that_say_the_same_are_no_slip():
    """a tab is between two cells, a line's end between two lines of one"""
    assert _found(["Yes\tYes\tNo", "Low\nLow\nHigh"]) == []


def test_a_or_an_goes_by_the_sound():
    got = _found(["We took an unidentified sample and saw an unintended "
                  "effect, an unimportant one. A urinary marker was found by "
                  "a Ukrainian team, with a herbicide."])
    assert [g for g in got if g[0] == "slip"] == []
    got = _found(["It was an one-off test, an unity and a hour."])
    assert [(g[1].strip("“”"), g[2]) for g in got if g[0] == "slip"] == [
        ("an one", "a"), ("an unity", "a"), ("a hour", "an")]


def test_spacing_and_brackets():
    got = _found(["Two  spaces here , then a comma,like this (and a bracket "
                  "left open.",
                  "A list: a) first b) second. A smile :) and the interval "
                  "[0, 1) are fine.. as is f(x,y) and 1,000."])
    assert [(w, fix) for k, w, fix in got if k == "space"] == [
        ("two spaces", " "), ("a space before “,”", ""),
        ("no space after “,”", ", "), ("“(” that is never closed", None),
        ("“..”", ".")]
    # French sets a space before a colon and a question mark
    fr = _found(["Vraiment ? Oui : ici , non."], lang="fr")
    assert [w for k, w, _ in fr if k == "space"] == ["a space before “,”"]


def test_a_long_sentence_says_how_long_it_is():
    long = ("The ocean takes up most of the extra heat trapped by greenhouse "
            "gases, and how it moves that heat around decides where the "
            "warming shows, which is why the models must get it right.")
    got = _run(f"lbProofRun([{{t:{json.dumps(long)}}},"
               "{t:'A short one. And another short one.'}],{})")
    assert [(f["k"], f["i"], f["say"]) for f in got if f["k"] == "long"] == [
        ("long", 0, "34 words")]
    # a heading, a table's row and a code block are not sentences
    for st in ("h1", "pre", "toc1"):
        assert _found([{"t": long, "st": st}]) == []
    assert _found([{"t": long, "tb": 1}]) == []


def test_wordy_and_vague_words_and_who_did_it():
    got = _found(["In order to test this, we utilize a very large sample. It "
                  "is important to note that the data were collected by hand, "
                  "rather than bought. It is indeed red."], off={})
    assert ("wordy", "In order to", "To") in got
    assert ("wordy", "utilize", "use") in got
    # words that can go take their space with them, and hand on the capital
    assert ("wordy", "It is important to note that", "T") in got
    assert ("vague", "very", "") in got
    assert ("passive", "were collected", None) in got
    # "rather than" compares, and "is indeed" is no passive
    assert not any(w.lower().startswith("rather") or "indeed" in w
                   for _, w, _ in got)
    # none of it in a logbook written in another language
    de = _found(["In order to test this, we utilize a very large sample."],
                lang="de")
    assert de == []


def test_one_term_written_two_ways():
    got = dict((w, fix) for k, w, fix in _found([
        "We organise the data set by colour. The dataset is large; the "
        "dataset is new, and its color varies with the colour.",
        "The runs were cooperative. A co-operative run, and cooperative "
        "work, organize the output.",
        "As shown in Fig. 3 and Figure 4 and Figure 5, the Arctic warms. "
        "The arctic ice in the Arctic and Arctic sea ice. Figure 6 agrees.",
        "Smith et al. found 5 km and 6km and 7 km gaps, e.g. here, eg "
        "there, e.g. again. About 10% or 20 % or 30%.",
        "The North Atlantic and north winds. Section 3 has a section.",
    ]) if k == "two")
    assert got == {
        "data set": "dataset", "color": "colour",
        "co-operative": "cooperative", "organize": "organise",
        "Fig.": "Figure", "arctic": "Arctic", "6km": "6 km", "eg": "e.g.",
        "20 %": "20%"}


def test_a_figure_spelled_out_at_the_start_of_a_sentence_is_no_second_way():
    got = _found(["As in Fig. 1 and Fig. 2. Figure 3 shows the rest."])
    assert not [g for g in got if g[0] == "two"]


def test_abbreviations_are_spelled_out_once_before_they_are_used():
    paras = [
        "The sea surface temperature (SST) is high. SST matters. ENSO also "
        "matters, and ENSO is big.",
        "Later, sea surface temperature (SST) again. Ocean heat content "
        "(OHC) is new. The GCMs are fine: global climate models (GCMs).",
        "CMIP6 (Coupled Model Intercomparison Project Phase 6) is used, and "
        "CMIP6 again. NASA and the UK need no help.",
        {"t": "MATERIALS AND METHODS", "st": "h1"}]
    ps = [p if isinstance(p, dict) else {"t": p} for p in paras]
    got = _run(f"lbProofRun({json.dumps(ps)},{{}})")
    assert [(f["w"], f["say"]) for f in got if f["k"] == "abbr"] == [
        ("ENSO", "Used 2 times and never spelled out"),
        ("SST", "Already spelled out earlier"),
        ("OHC", "Spelled out, then never used"),
        ("GCMs", "Used here before it is spelled out")]
    listed = _run("lbProofAbbrList(lbProofPrep(" + json.dumps(ps) + "))")
    assert listed == [
        {"ab": "CMIP6",
         "full": "Coupled Model Intercomparison Project Phase 6"},
        {"ab": "GCM", "full": "global climate models"},
        {"ab": "OHC", "full": "Ocean heat content"},
        {"ab": "SST", "full": "sea surface temperature"}]


FIGS = [{"kind": "figure", "n": 1, "w": "Figure 1", "words": "Sea ice",
         "key": "f1", "go": {"cap": "f1"}},
        {"kind": "figure", "n": 2, "w": "Figure 2", "key": "f2"},
        {"kind": "figure", "n": 3, "w": "Figure 3", "key": "f3"},
        {"kind": "table", "n": 1, "w": "Table 1", "key": "t1"}]


def _figs(paras, things=FIGS, **opt):
    ps = [p if isinstance(p, dict) else {"t": p} for p in paras]
    opt["things"] = things
    got = _run(f"lbProofRun({json.dumps(ps)},{json.dumps(opt)})")
    return [(f["k"], f["i"], f["w"], f["say"]) for f in got
            if f["k"] in ("figs", "todo")]


def test_each_figure_is_mentioned_in_the_order_of_its_number():
    got = _figs(["Fig. 2 shows the ice, and Figures 1 and 3 the sea.",
                 "As Figure 7 shows, unlike Smith's Figure 9, Fig. 4 of "
                 "Jones and (Lee 2019, Fig. 8). Table 2.1 is a chapter's."])
    assert got == [
        ("figs", -1, "Table 1", "The text never mentions it"),
        ("figs", 0, "Fig. 2", "Mentioned before Figure 1"),
        ("figs", 1, "Figure 7", "There is no Figure 7; the last is Figure 3")]
    # a figure that is never mentioned says what it shows, and where it is
    never = _run("lbProofRun([{t:'Nothing here.'}],"
                 + json.dumps({"things": FIGS[:1]}) + ")")
    assert [(f["w"], f["go"]) for f in never] == [
        ("Figure 1: Sea ice", {"cap": "f1"})]
    # a range mentions each one in it, and mentions all at once are in order
    assert _figs(["Figures 1-3 are maps. See Table 1."]) == []
    assert _figs(["Figures 3, 1 and 2 are maps, as Table 1 shows."]) == []
    # with no numbered figures, the numbers typed are the writer's own
    assert _figs(["Figure 4 shows it, and Table 9 too."], things=[]) == []


def test_a_reference_counts_as_a_mention_and_one_to_nothing_is_left():
    refs = [{"a": 4, "b": 5, "w": "Figure 1", "to": [0], "miss": []},
            {"a": 10, "b": 11, "w": "[missing fig:gone]", "to": [],
             "miss": ["A reference to nothing: nothing is labelled fig:gone"]}]
    blank = chr(0xFFFC)
    text = ("See " + blank + " and " + blank
            + " here. Figures 2 and 3 and Table 1 too.")
    got = _figs([{"t": text, "refs": refs}])
    assert got == [("todo", 0, "[missing fig:gone]",
                    "A reference to nothing: nothing is labelled fig:gone")]
    assert _figs([{"t": text, "refs": refs}], off={"todo": 1}) == []


def test_headings_go_down_one_level_and_have_words_under_them():
    paras = [{"t": "Introduction", "st": "h1"}, {"t": ""},
             {"t": "Methods", "st": "h1"}, "Words.",
             {"t": "Detail", "st": "h3"}, "More.",
             {"t": "Results", "st": "h2"}, {"t": "", "obj": 1},
             {"t": "Discussion", "st": "h2"},
             {"t": "End", "st": "h1"}]
    ps = [p if isinstance(p, dict) else {"t": p} for p in paras]
    got = _run(f"lbProofRun({json.dumps(ps)},{{}})")
    assert [(f["k"], f["w"], f["say"]) for f in got] == [
        ("heads", "Introduction", "Nothing under it before the next heading"),
        ("heads", "Detail", "Heading 3 straight under Heading 1"),
        ("heads", "Discussion", "Nothing under it before the next heading")]
    # a figure floating on a section's pages may be what is under a heading
    for p in ps:
        p["fl"] = 1
    got = _run(f"lbProofRun({json.dumps(ps)},{{}})")
    assert [f["say"] for f in got] == ["Heading 3 straight under Heading 1"]


def test_what_is_not_prose_is_not_read():
    text = ("See $x^2  + y$ and `the the` at https://a.b/the,the and "
            "\\ref{fig:x} [@smith2020] here.")
    assert _found([text]) == []
    masked = _run(f"lbProofMask({json.dumps(text)})")
    assert len(masked) == len(text) and masked.startswith("See ")
    assert masked.endswith(" here.") and "the" not in masked
    # an address gives back the full stop that ends its sentence
    two = "lbProofSents(lbProofMask('See https://a.b/c. Then this.'))"
    assert _run(two + ".length") == 2


def test_what_is_ignored_or_switched_off_is_not_listed():
    paras = ["This is is it, and ENSO matters. TODO finish."]
    assert [k for k, _, _ in _found(paras)] == ["rep", "abbr", "todo"]
    assert [k for k, _, _ in _found(paras, off={"rep": 1})] == ["abbr", "todo"]
    assert [k for k, _, _ in _found(
        paras, ok={"abbr:never:ENSO": 1, "todo:todo": 1})] == ["rep"]


def test_the_numbers():
    ps = [{"t": "The cat sat on the mat. It was happy."},
          {"t": "A heading", "st": "h1"}]
    got = _run("lbProofNumbers(" + json.dumps(ps) + ")")
    assert got == {"sents": 2, "per": 5, "longest": 6, "ease": 100}


def test_a_file_keeps_what_is_ignored():
    deck = {"name": "L", "kind": "logbook", "lbok": [
        "abbr:never:ENSO", "two:colour", "two:colour", "", 7, "x" * 121],
        "slides": [{"layout": "blank", "panes": [], "annots": []}]}
    got = as_presentations([deck])[0]
    assert got["lbok"] == ["abbr:never:ENSO", "two:colour"]
    assert validate_deck({**deck, "lbok": ["abbr:never:ENSO"]}) == []
    dk = assets.deck_js()
    # read, kept in the undo's snapshot, and put back by an undo
    assert "if(lok) out.lbok=lok;" in dk
    assert "lbok:(pres.lbok&&pres.lbok.length)?pres.lbok:undefined," in dk
    assert "if(d.lbok) pres.lbok=d.lbok; else delete pres.lbok;" in dk


def test_the_parts_and_the_door():
    parts = assets.DECK_PARTS
    at = parts.index("57q-logbook-review")
    assert parts[at + 1:at + 3] == ("57q2-logbook-proof-rules",
                                    "57q3-logbook-proof")
    html = assets.deck_html()
    assert 'id="lb-proof"' in html and 'id="proofpane"' in html
    assert "lbProofBoot();" in assets.load("js/deck/99-boot.js")


def test_small_slips_are_found_and_labels_are_left_alone():
    got = _found([
        "It was a apple and an university, a a test. we went home. "
        "Use e.g this.",
        "Group A included an hour and a one-off. Send mail ,and wait. "
        "It rose 5 % here.",
        "Smith et al. found it. See Fig. 3, i.e. the end. An MRI and a "
        "NASA probe."])
    fixes = [(k, fix) for k, _w, fix in got if k in ("slip", "rep", "space")]
    assert fixes == [("slip", "an"), ("slip", "a"), ("rep", "a"),
                     ("slip", "W"), ("slip", "e.g."), ("space", ", "),
                     ("space", "")]


def test_may_the_month_is_not_may_the_verb():
    """a word that is two words, one with a capital, is not one word
    written two ways"""
    got = _found(["We sailed in May and in the May of that year, and back "
                  "in May too. It may be so. The march to the Arctic began "
                  "in March. The arctic ice and the Arctic sea and the "
                  "Arctic itself."])
    assert ("Arctic" in [fix for _k, _w, fix in got]
            and not {"May", "March"} & {fix for _k, _w, fix in got})


@pytest.mark.parametrize("lang,flagged", [
    ("en-GB", True), ("it", True), ("de", False), ("sv", False),
    ("fr", False), ("es-ES", False)])
def test_a_space_before_the_per_cent_sign_goes_by_the_language(lang, flagged):
    got = _found(["Es sind 5 % von allen."], lang=lang)
    assert any("%" in w for _k, w, _f in got) is flagged
