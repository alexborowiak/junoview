"""A project's show in Chromium, as it goes from file to file:

* Present all goes on and back, and never stops on a hidden slide at the
  start or the end of a file; a file with every slide hidden is passed over;
* a custom show of the project shows the slides it names, whichever custom
  show a file was last played as, and says how many they are;
* the next file's first slide comes in with its transition and speaks its
  narration, and a slide that moves on by itself does; Back into the file
  before finds its last slide as it was left, built;
* each file's part of the show is a rehearsal of that file;
* a voice recorded over two files is kept in both;
* Open now lists the project's files by their own names, and the show goes on
  from the one picked, or in a presentation of no project.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import pytest

from app_browser_helpers import app, chromium
from test_clips_in_the_show_and_an_exported_page_in_a_browser import _clip
from test_narration_presents_itself_in_a_browser import SEEN, TONE_MIC

#: file and slide on screen, "end" on the end screen, "" out of the show
AT = """()=>{const s=SemApp.deckState()||{},e=document.querySelector('#show-end');
  if(document.querySelector('.rbn-tabs').offsetParent) return '';
  return e&&!e.hidden?'end':s.name+' '+s.slide;}"""


def _file(name: str, *hidden: int, cuts=()) -> dict:
    d = {"name": name, "slides": [
        {"layout": "blank", "panes": [], "sid": f"{name}{i}",
         **({"hide": 1} if i in hidden else {}),
         **({"cuts": cuts[i]} if cuts else {}),
         "annots": [{"k": "text", "x": 9, "y": 9, "w": 40, "text": name}]}
        for i in range(4)]}
    if cuts:
        d["cuts"] = {"k1": {"name": "Long"}, "k2": {"name": "Brief"}}
    return d


def _run(name: str, **more) -> dict:
    return {"deck": name, "a": name + "0", "b": name + "3", **more}


FILES = [_file("one", 0), _file("gone", 0, 1, 2, 3), _file("two", 0, 3),
         _file("three", cuts=[["k1"], ["k2"], ["k1", "k2"], ["k2"]])]
PROJECT = {"name": "project", "kind": "binder", "slides": [], "at": "one",
           "play": "one", "members": [
               {"deck": d["name"], "own": 1} for d in FILES],
           "shows": [{"id": "s1", "name": "Short", "runs": [
               _run("gone"), _run("three", cut="k1"), _run("two")]}]}


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def _click(pg, words: str) -> None:
    pg.evaluate("""w=>[...document.querySelectorAll('button')].find(
      b=>new RegExp(w).test(b.textContent.trim())).click()""", words)
    pg.wait_for_timeout(900)


def _walk(pg, key: str, n: int) -> list[str]:
    out = []
    for _ in range(n):
        pg.keyboard.press(key)
        pg.wait_for_timeout(350)
        out.append(pg.evaluate(AT))
    return out


def test_present_all_stops_on_no_hidden_slide(browser, tmp_path):
    with app(browser, tmp_path, [*FILES, PROJECT], name="project") as pg:
        pg.evaluate("document.getElementById('pr-fall').click()")
        pg.wait_for_timeout(1000)
        assert pg.evaluate(AT) == "one 1"
        seen = _walk(pg, "ArrowRight", 9)
        assert seen == ["one 2", "one 3", "two 1", "two 2", "three 0",
                        "three 1", "three 2", "three 3", "end"]
        back = _walk(pg, "ArrowLeft", 9)
        assert back == ["three 3", "three 2", "three 1", "three 0", "two 2",
                        "two 1", "one 3", "one 2", "one 1"]


def test_a_projects_custom_show_has_the_slides_it_names(browser, tmp_path):
    with app(browser, tmp_path, [*FILES, PROJECT], name="project") as pg:
        # the file was last played as another show of its own
        pg.evaluate("SemApp.deckChoose('three')")
        pg.wait_for_timeout(900)
        pg.evaluate("""()=>[...document.querySelectorAll(
          '#pr-version-strip button')].find(b=>/Brief/.test(b.textContent))
          .click()""")
        pg.evaluate("document.getElementById('pr-fshows').click()")
        _click(pg, "^Present .Short")
        assert pg.evaluate(AT) == "three 0"
        assert _walk(pg, "ArrowRight", 4) == ["three 2", "two 1", "two 2",
                                              "end"]
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(600)
        pg.evaluate("document.getElementById('pr-fshows').click()")
        _click(pg, "Change the custom shows")
        assert pg.locator(".fdp-show-n").first.inner_text() == "4 slides"
        pg.keyboard.press("Escape")
        # and its own Present goes on playing that one
        pg.evaluate("SemApp.deckChoose('three')")
        pg.wait_for_timeout(900)
        pg.evaluate("document.getElementById('pr-start').click()")
        pg.wait_for_timeout(1000)
        assert pg.evaluate(AT) == "three 1"


def _t(text: str, y: float = 9, **more) -> dict:
    return {"k": "text", "x": 9, "y": y, "w": 40, "text": text, **more}


def _slide(sid: str, *annots, **more) -> dict:
    return {"layout": "blank", "panes": [], "sid": sid, **more,
            "annots": list(annots) or [_t(sid)]}


def _clicks(order: int) -> dict:
    return {"anim": {"type": "fade", "order": order}}


#: `b` starts on a slide that speaks for 1.6 s and moves on by itself
TALKS = [
    {"name": "a", "slides": [
        _slide("a0"), _slide("a1", _t("a1"), _t("A", 30, **_clicks(0)),
                             _t("B", 50, **_clicks(1)))]},
    {"name": "b", "media": {"med:v": {
        "src": _clip(1.6), "mime": "audio/wav", "name": "Narration"}},
     "slides": [_slide("b0", trans="push", narr={
         "vkey": "med:v", "dur": 1.6, "clk": []}), _slide("b1")]},
    {"name": "c", "slides": [_slide("c0"), _slide("c1")]}]
TALK = {"name": "talk", "kind": "binder", "slides": [], "at": "a",
        "play": "a", "members": [{"deck": n, "own": 1} for n in "abc"]}
#: __skew moves the clock on, __said lists the voices that were played
CLOCK = """window.__skew=0;const now=Date.now.bind(Date);
Date.now=()=>now()+window.__skew;window.__said=[];
const play=HTMLMediaElement.prototype.play;
HTMLMediaElement.prototype.play=function(){
  if(this.tagName==='AUDIO') __said.push(this.duration);
  return play.apply(this,arguments);};"""


def _on(pg, secs: int, to: str, key: str = "ArrowRight") -> None:
    """``secs`` on this slide, and then on to ``to``."""
    pg.evaluate("s=>{window.__skew+=s*1000;}", secs)
    for _ in range(8):
        if pg.evaluate(AT) == to:
            return
        pg.keyboard.press(key)
        pg.wait_for_timeout(350)
    raise AssertionError((to, pg.evaluate(AT)))


def test_the_next_file_speaks_moves_and_is_timed(browser, tmp_path):
    with app(browser, tmp_path, [*TALKS, TALK], name="talk",
             init=CLOCK) as pg:
        pg.evaluate("document.getElementById('pr-fall').click()")
        pg.wait_for_timeout(1000)
        _on(pg, 20, "a 1")
        pg.keyboard.press("ArrowRight")
        pg.keyboard.press("ArrowRight")
        pg.wait_for_timeout(500)
        assert pg.evaluate(SEEN) == ["A", "B", "a1"]
        pg.evaluate("window.__skew+=30000")
        pg.keyboard.press("ArrowRight")
        pg.wait_for_timeout(60)
        # both slides are on screen while the one pushes the other out
        assert pg.locator(".trans-ghost").count() == 1
        assert pg.evaluate(AT) == "b 0"
        pg.wait_for_function("__said.length===1", timeout=3000)
        # and once it has spoken the show goes on
        pg.wait_for_function("SemApp.deckState().slide===1", timeout=6000)
        _on(pg, 0, "b 0", "ArrowLeft")
        pg.keyboard.press("ArrowLeft")
        pg.wait_for_timeout(500)
        assert pg.evaluate(AT) == "a 1"
        assert pg.evaluate(SEEN) == ["A", "B", "a1"]
        _on(pg, 0, "b 0")
        _on(pg, 40, "b 1")
        _on(pg, 50, "c 0")
        _on(pg, 60, "c 1")
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(900)
        got = pg.evaluate("""()=>Object.fromEntries(['a','b','c'].map(n=>[n,
          JSON.parse(localStorage[Object.keys(localStorage).find(
            k=>k.startsWith('jvreh:')&&k.endsWith(':'+n))]||'[]')
            .map(r=>r.s)]))""")
        # (each a few seconds over, which the presses took)
        for n, want in {"a": (20, 30), "b": (40, 50), "c": (60, 0)}.items():
            (run,) = got[n]
            assert list(run) == [n + "0", n + "1"], got
            for sec, w in zip(run.values(), want, strict=True):
                assert w <= sec <= w + 9, got


def test_a_voice_recorded_over_two_files_is_kept_in_both(browser, tmp_path):
    with app(browser, tmp_path, [*TALKS, TALK], name="talk",
             init="window.requestFullscreen=0;") as pg:
        pg.evaluate("SemApp.deckChoose('a')")
        pg.wait_for_timeout(900)
        pg.evaluate(TONE_MIC)
        pg.evaluate("SemApp.deckGo(0)")
        pg.evaluate("document.getElementById('pr-narrate').click()")
        pg.wait_for_function("(document.querySelector('.jv-recbar .rec-t')"
                             "||{}).textContent?.indexOf('Recording')===0",
                             timeout=15000)
        pg.wait_for_timeout(1900)
        pg.evaluate("document.getElementById('talkbtn').click()")
        pg.evaluate("""()=>{const s=document.getElementById('talk-part');
          s.value=[...s.options].find(o=>o.textContent==='c').value;
          s.dispatchEvent(new Event('change',{bubbles:true}));}""")
        pg.wait_for_timeout(2100)
        assert pg.evaluate("SemApp.deckState().name") == "c"
        pg.evaluate("document.querySelector('.jv-recbar .rec-end').click()")
        pg.wait_for_selector("#ask-ok", state="visible", timeout=8000)
        assert "2 slides" in pg.locator("#ask-dlg").inner_text()
        pg.evaluate("document.getElementById('ask-ok').click()")
        pg.wait_for_timeout(900)
        for n in "ca":
            pg.evaluate("n=>SemApp.deckChoose(n)", n)
            pg.wait_for_timeout(700)
            narr = pg.evaluate("SemApp.deckPres().slides.map(s=>s.narr)")
            assert 1.5 <= narr[0]["dur"] <= 5 and not narr[1], (n, narr)


def _open_now(pg) -> list[str]:
    """Open now's rows, by heading"""
    pg.mouse.move(700, 3)
    pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('deck-pres-open').click()")
    pg.wait_for_timeout(500)
    return pg.evaluate("""()=>[...document.getElementById('deck-pres-list')
      .children].map(e=>e.classList.contains('deck-pres-sec')
        ?'# '+e.textContent
        :e.querySelector('.deck-pres-row-name').textContent)""")


def _pick(pg, name: str) -> str:
    pg.click(f"#deck-pres-list .deck-pres-row-name:text-is('{name}')")
    pg.wait_for_timeout(700)
    return pg.evaluate(AT)


def test_the_show_goes_on_from_the_file_picked_in_open_now(browser, tmp_path):
    names = ["one", "two", "three"]
    files = [{**_file(n), "name": f"Trip - {n}"} for n in names]
    notes = {"name": "Trip - list", "kind": "notes", "slides": [],
             "cards": []}
    trip = {"name": "Trip", "kind": "binder", "slides": [], "members": [
        {"deck": d["name"], "own": 1} for d in [*files, notes]]}
    talk = _file("Talk")
    with app(browser, tmp_path, [*files, notes, talk, trip],
             name="Talk") as pg:
        pg.evaluate("SemApp.deckChoose('Trip')")
        pg.wait_for_timeout(1000)
        pg.evaluate("document.getElementById('pr-fall').click()")
        pg.wait_for_timeout(1000)
        assert pg.evaluate(AT) == "Trip - one 0"
        # by their short names, the notes page left out, the open talk under
        # them; no heading over what there is none of
        rows = _open_now(pg)
        assert rows[:6] == ["# the project “Trip”", *names,
                            "# presentations", "Talk"], rows
        assert "# notebooks" not in rows
        # past the second file to the third: back from it is the second
        assert _pick(pg, "three") == "Trip - three 0"
        assert _walk(pg, "ArrowLeft", 1) == ["Trip - two 3"]
        _open_now(pg)
        assert _pick(pg, "one") == "Trip - one 0"
        assert _walk(pg, "ArrowRight", 4)[-1] == "Trip - two 0"
        # out of the project, and still in the show
        _open_now(pg)
        assert _pick(pg, "Talk") == "Talk 0"
        assert _walk(pg, "ArrowRight", 4) == ["Talk 1", "Talk 2", "Talk 3",
                                              "end"]
        pg.keyboard.press("Escape")
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(700)
        assert pg.evaluate("[SemApp.deckState().name,SemApp.projOn()]") \
            == ["Talk", ""]
