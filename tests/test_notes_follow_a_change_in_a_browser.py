"""A note follows a change to the notes it shows and links to, and keeps its
own Ctrl+Z while it does.

jnEmbRefresh must change the embed's box in place, or Ctrl+Z history inside a
note breaks where an embedded note changed.

On a notes page of forty-five notes with long titles: ![[Argo floats]] typed
in a note's text, text typed after it, and Argo floats renamed and rewritten
while the note is open: the embed says the new name and text in the same box;
Ctrl+Z takes back the text, then the embed (to the ![[Argo floats]] it was
typed as, with no box left beside it); Argo floats changed again while the
embed is out of the text, Ctrl+Y brings the embed back saying the newest
name; the note is kept with its embed.

A rename of Argo floats in its own note reaches a written note that links to
it, a checklist item that does, and a note on another notes page: all keep
the new name in their text (their Edited times as they were); search finds
them by the new name and not by the old; a note open while Argo floats is
renamed again shows the new name in its link and is kept so without being
changed; Ctrl+Z of that rename brings the old name back to the text, Ctrl+Y
the new. Bold, coloured text dragged into a checklist item becomes the item's
text where it falls, with no look of its own.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``; needs ``playwright`` (or
tests/pwshim) and a Chromium, and skips cleanly without them.
"""

from __future__ import annotations

import json
import os
import time

import pytest

from decks_browser_helpers import (
    INIT,
    ROOT,
    click,
    deck,
    launch,
    ribbon_click,
    serve,
)
from junoview.web import build_web

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

PAGE = "Fieldwork - Notes"
OTHER = "Fieldwork - Reading"


def _library(path):
    cards = [{"id": f"k{i}", "title": f"Note {i}: what the reviewers said "
              f"about the September sea ice figure and the baseline we chose",
              "text": "A line of words.", "made": 1000 + i, "at": 1000 + i}
             for i in range(45)]
    cards[7].update(title="Data sources", text="Where the data comes from.")
    cards[9].update(title="Argo floats", text="Profiles to 2000 m.")
    cards[11].update(title="Mooring recovery", text="In May.")
    # a written note and a checklist that link to Argo floats
    cards[3].update(title="Depths", text="See Argo floats for depth.",
                    html='<p>See <a data-jn="k9">Argo floats</a> for depth.'
                    '</p>')
    cards.insert(0, {"id": "cl1", "title": "Field kit", "items": [
        {"id": "i1", "t": "Read Argo floats first",
         "h": 'Read <a data-jn="k9">Argo floats</a> first'},
        {"id": "i2", "t": "Pack the CTD"}], "made": 5, "at": 5})
    page = {"name": PAGE, "kind": "notes", "cards": cards,
            "slides": [{"layout": "blank", "panes": []}]}
    other = {"name": OTHER, "kind": "notes", "cards": [
        {"id": "r1", "title": "Reading", "text": "Argo: Argo floats",
         "html": '<p>Argo: <a data-jn="k9">Argo floats</a></p>',
         "made": 7, "at": 7}],
        "slides": [{"layout": "blank", "panes": []}]}
    # (with a talk beside it: a file of one page is named after the file)
    path.write_text(json.dumps({"junoview": 1, "presentations": [
        page, other, deck("sea-ice", 2)]}), encoding="utf-8")
    return path


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    build_web(out, example=ROOT / "examples" / "example_climate_analysis.ipynb")
    url, stop = serve(out)
    yield url
    stop()


@pytest.fixture()
def pg(site, tmp_path):
    sync = pytest.importorskip("playwright.sync_api")
    pw = sync.sync_playwright().start()
    browser = launch(pw)
    if browser is None:
        pw.stop()
        pytest.skip("Chromium unavailable")
    ctx = browser.new_context(viewport={"width": 1300, "height": 860})
    ctx.add_init_script(INIT)
    page = ctx.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(site)
    page.wait_for_function("window.SemApp && SemApp.deckLoad", timeout=60000)
    page.evaluate("SemApp.deckLoad()")
    page.wait_for_function("typeof SemApp.notesOf==='function'", timeout=60000)
    time.sleep(1)
    with page.expect_file_chooser() as fc:
        page.evaluate("document.getElementById('deckfile').click()")
    fc.value.set_files(str(_library(tmp_path / "lib.json")))
    time.sleep(2)
    page.evaluate("n => SemApp.deckChoose(n)", PAGE)
    time.sleep(1.5)
    yield page
    assert not errors, errors
    ctx.close()
    browser.close()
    pw.stop()


def _note(pg, nid):
    return [n for n in pg.evaluate("n => SemApp.notesOf(n)", PAGE)
            if n["id"] == nid][0]


def _open(pg, nid):
    click(pg, f'#deck-notes .jn-card[data-id="{nid}"] .jn-title')
    time.sleep(.8)


def _end(pg, sel):
    pg.evaluate("""q => {const t=document.querySelector(q);t.focus();
      const s=getSelection();s.selectAllChildren(t);s.collapseToEnd();}""", sel)


def _set(pg, nid, **f):
    pg.evaluate("([p,id,f]) => SemApp.notesDo(p,[{k:'set',ids:[id],f:f}])",
                [PAGE, nid, f])
    time.sleep(.6)


BODY = """(()=>{const b=document.querySelector('.jn-modal .jn-ed-body');
  const c=b.cloneNode(true);c.querySelectorAll('.jn-emb').forEach(e=>
    e.replaceWith('[embed '+e.getAttribute('data-jn')+': '
      +e.querySelector('.jn-emb-t span').textContent+' / '
      +e.querySelector('.jn-emb-b').textContent+']'));
  return c.textContent.replace(/\\u00a0/g,' ');})()"""


def test_an_embed_changes_in_place_and_ctrl_z_still_works(pg):
    _open(pg, "k2")
    _end(pg, ".jn-modal .jn-ed-body")
    pg.keyboard.press("Enter")
    pg.keyboard.type("See ")
    pg.keyboard.type("![[Argo floats]]")
    time.sleep(.6)
    pg.keyboard.type("Then more words")
    time.sleep(.5)
    assert pg.evaluate(BODY).endswith(
        "See [embed k9: Argo floats / Profiles to 2000 m.]Then more words")
    pg.evaluate("window.__box=document.querySelector('.jn-modal .jn-emb')")
    # the embedded note changes while this one is open
    _set(pg, "k9", title="Argo floats, renamed",
         text="Profiles to 2000 m, changed.")
    assert pg.evaluate(BODY).endswith(
        "See [embed k9: Argo floats, renamed / Profiles to 2000 m, changed.]"
        "Then more words")
    # the same box, drawn again inside
    assert pg.evaluate(
        "window.__box===document.querySelector('.jn-modal .jn-emb')")
    # Ctrl+Z takes back the words typed after it (in one step, or two where
    # the browser kept a pause between them as two)
    for _ in range(3):
        pg.keyboard.press("Control+z")
        time.sleep(.5)
        if "Then" not in pg.evaluate(BODY):
            break
    assert pg.evaluate(BODY).endswith(
        "See [embed k9: Argo floats, renamed / Profiles to 2000 m, changed.]")
    pg.keyboard.press("Control+z")
    time.sleep(.5)
    # back to the words it was typed as, and no box left beside them
    assert pg.evaluate(BODY).endswith("See ![[Argo floats]]")
    assert "[embed" not in pg.evaluate(BODY)
    # changed again while the embed is out of the words: Ctrl+Y brings the
    # embed back as its note is now
    _set(pg, "k9", title="Argo floats, again")
    pg.keyboard.press("Control+y")
    time.sleep(.5)
    assert pg.evaluate(BODY).endswith(
        "See [embed k9: Argo floats, again / Profiles to 2000 m, changed.]")
    for _ in range(3):
        pg.keyboard.press("Control+y")
        time.sleep(.5)
        if pg.evaluate(BODY).endswith("Then more words"):
            break
    assert pg.evaluate(BODY).endswith("Then more words")
    # the box drawn again still opens its note, and the note is kept with
    # its embed
    click(pg, ".jn-modal .jn-emb .jn-emb-t")
    time.sleep(.8)
    assert pg.evaluate("document.querySelector('.jn-modal .jn-ed-title')"
                       ".value") == "Argo floats, again"
    html = _note(pg, "k2").get("html") or ""
    assert '<a data-jn="k9" data-em="1">' in html
    assert "Then more words" in _note(pg, "k2")["text"]


def _rename(pg, nid, title):
    _open(pg, nid)
    click(pg, ".jn-modal .jn-ed-title")
    pg.keyboard.press("Control+a")
    pg.keyboard.type(title)
    pg.keyboard.press("Escape")
    time.sleep(1)


def _shown(pg):
    return pg.evaluate("[...document.querySelectorAll('#deck-notes .jn-card')]"
                       ".map(c=>c.dataset.id)")


def test_a_rename_reaches_the_words_as_kept(pg):
    _rename(pg, "k9", "Argo float profiles")
    assert _note(pg, "k9")["title"] == "Argo float profiles"
    # a written note: its words and its link's words, its Edited time kept
    k3 = _note(pg, "k3")
    assert k3["text"] == "See Argo float profiles for depth."
    assert '<a data-jn="k9">Argo float profiles</a>' in k3["html"]
    assert k3["at"] == 1003
    # a checklist item
    cl = _note(pg, "cl1")
    assert cl["items"][0]["t"] == "Read Argo float profiles first"
    assert cl["items"][0]["h"] == ('Read <a data-jn="k9">Argo float '
                                   'profiles</a> first')
    assert cl["at"] == 5
    # a note on another notes page
    r1 = pg.evaluate("n => SemApp.notesOf(n)", OTHER)[0]
    assert r1["text"] == "Argo: Argo float profiles" and r1["at"] == 7
    # search finds them by the new name, and not by the old
    ribbon_click(pg, "#jn-q")
    pg.keyboard.type("profiles")
    time.sleep(.6)
    assert set(_shown(pg)) == {"k9", "k3", "cl1"}
    pg.keyboard.press("Control+a")
    pg.keyboard.type("argo floats")
    time.sleep(.6)
    assert not {"k3", "cl1"} & set(_shown(pg))
    pg.keyboard.press("Escape")
    time.sleep(.3)
    pg.keyboard.press("Escape")
    time.sleep(.3)
    # renamed again while a note that links to it is open: the link there
    # says the new name, and the note is kept so without being changed
    _open(pg, "k3")
    _set(pg, "k9", title="Argo floats again")
    time.sleep(.5)
    assert pg.evaluate("document.querySelector('.jn-modal .jn-ed-body "
                       "a[data-jn=\"k9\"]').textContent") == "Argo floats again"
    pg.keyboard.press("Escape")
    time.sleep(.8)
    k3 = _note(pg, "k3")
    assert k3["text"] == "See Argo floats again for depth." and k3["at"] == 1003
    # Ctrl+Z of that rename: the old name in the words again; Ctrl+Y the new
    pg.evaluate("document.activeElement&&document.activeElement.blur()")
    pg.keyboard.press("Control+z")
    time.sleep(1)
    assert _note(pg, "k9")["title"] == "Argo float profiles"
    assert _note(pg, "k3")["text"] == "See Argo float profiles for depth."
    assert pg.evaluate("n => SemApp.notesOf(n)", OTHER)[0]["text"] == \
        "Argo: Argo float profiles"
    pg.keyboard.press("Control+y")
    time.sleep(1)
    assert _note(pg, "k9")["title"] == "Argo floats again"
    assert _note(pg, "k3")["text"] == "See Argo floats again for depth."
    # on the card, the link says the new name
    assert pg.evaluate("document.querySelector('#deck-notes .jn-card"
                       "[data-id=\"k3\"] a[data-jn]').textContent") == \
        "Argo floats again"


ITEM = '.jn-modal .jn-it[data-id="i2"] .jn-it-t'
RICH = ('<b style="color:#c00">Bold red</b> <i>words</i> and '
        '<a data-jn="k7">Data sources</a>')


def _drag_words(pg, to):
    """Bold, coloured words (and a link to a note) on the page beside the
    note, highlighted and dragged with the mouse to the end of `to`: the
    browser's own drag, taken over DevTools (a headless browser needs that
    to start one), dropped there."""
    pg.evaluate("""h=>{const d=document.createElement('div');d.id='rich';
      d.style.cssText='position:fixed;left:20px;top:120px;z-index:99999;'
        +'background:#fff;color:#000;padding:8px;font-size:18px';
      d.innerHTML=h;document.querySelector('.jn-modal').appendChild(d);
      const r=document.createRange();r.selectNodeContents(d);
      const s=getSelection();s.removeAllRanges();s.addRange(r);}""", RICH)
    a = pg.evaluate("""(()=>{const r=document.querySelector('#rich b')
      .getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2];})()""")
    b = pg.evaluate("""q=>{const r=document.querySelector(q)
      .getBoundingClientRect();return [r.right-4,r.bottom-10];}""", to)
    cdp = pg.context.new_cdp_session(pg)
    data: list = []
    cdp.on("Input.dragIntercepted", lambda p: data.append(p["data"]))
    cdp.send("Input.setInterceptDrags", {"enabled": True})

    def mouse(kind, x, y, **kw):
        cdp.send("Input.dispatchMouseEvent", dict(
            type=kind, x=x, y=y, button="left", **kw))

    mouse("mouseMoved", a[0], a[1], buttons=0)
    mouse("mousePressed", a[0], a[1], buttons=1, clickCount=1)
    for k in range(1, 13):
        mouse("mouseMoved", a[0] + (b[0] - a[0]) * k / 12,
              a[1] + (b[1] - a[1]) * k / 12, buttons=1)
        time.sleep(.04)
        if data:
            break
    assert data, "the drag did not start"
    for kind in ("dragEnter", "dragOver", "drop"):
        cdp.send("Input.dispatchDragEvent", {"type": kind, "x": b[0],
                                             "y": b[1], "data": data[0]})
        time.sleep(.1)
    mouse("mouseReleased", b[0], b[1], buttons=0, clickCount=1)
    cdp.send("Input.setInterceptDrags", {"enabled": False})
    cdp.detach()
    pg.evaluate("document.getElementById('rich').remove()")
    time.sleep(.6)


def test_words_dropped_on_an_item_are_its_words(pg):
    _open(pg, "cl1")
    _drag_words(pg, ITEM)
    got = pg.evaluate(f"document.querySelector('{ITEM}').innerHTML")
    # the words where they fell, the link a link, and no look of their own
    assert pg.evaluate(f"document.querySelector('{ITEM}').textContent") == \
        "Pack the CTDBold red words and Data sources"
    assert "<b" not in got and "<i" not in got and "color" not in got
    assert pg.evaluate(f"document.querySelector('{ITEM} a[data-jn=\"k7\"]')"
                       ".getAttribute('contenteditable')") == "false"
    # words that come with a look by any other way are made words too
    pg.evaluate(f"""(()=>{{const t=document.querySelector('{ITEM}');t.focus();
      const s=getSelection();s.selectAllChildren(t);s.collapseToEnd();
      document.execCommand('insertHTML',false,
        ' <span style="color:red;font-weight:bold">too</span>');}})()""")
    time.sleep(.3)
    got = pg.evaluate(f"document.querySelector('{ITEM}').innerHTML")
    assert got.endswith(" too") and "span" not in got and "color" not in got
    pg.keyboard.press("Escape")
    time.sleep(.7)
    i2 = _note(pg, "cl1")["items"][1]
    assert i2["t"] == "Pack the CTDBold red words and Data sources too"
    assert i2["h"] == ('Pack the CTDBold red words and <a data-jn="k7">'
                       'Data sources</a> too')
    # on the card, as kept
    card = pg.evaluate("""[...document.querySelectorAll('#deck-notes .jn-card'
      +'[data-id="cl1"] li')].map(l=>l.innerHTML).join('|')""")
    assert "<b>" not in card and "<b " not in card and "color" not in card


def test_words_dropped_on_a_notes_words_go_in(pg):
    _open(pg, "k5")
    _drag_words(pg, ".jn-modal .jn-ed-body")
    body = pg.evaluate("document.querySelector('.jn-modal .jn-ed-body')"
                       ".innerHTML")
    # as pasted text goes in: bold and italic kept, not the page's colours.
    # The text is the deck editor's, whose insert may give a link the text's
    # own ink, which the note does not keep (jnReadBody)
    assert "<b>Bold red</b>" in body
    assert "#c00" not in body and "204, 0, 0" not in body
    pg.keyboard.press("Escape")
    time.sleep(.7)
    k5 = _note(pg, "k5")
    assert k5["text"].startswith("A line of words.")
    assert "Bold red words and Data sources" in k5["text"]
    assert "<b>Bold red</b>" in k5["html"]
