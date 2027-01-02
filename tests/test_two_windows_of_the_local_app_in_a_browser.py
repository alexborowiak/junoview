"""The local app open in two windows of one browser, in Chromium against the
real app: a file renamed or deleted from Home in one window is so on Home in
the other, which neither lists it nor writes it back under its old name; and
a save made after the other window wrote the project file leaves one copy of
the file, not a second one "(other window)" that nobody changed. Opt-in like
every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import json

import pytest

from app_browser_helpers import app, chromium


def _talk(name: str) -> dict:
    return {"name": name, "slides": [
        {"layout": "blank", "panes": [], "annots": [
            {"k": "text", "oid": "t1", "x": 4, "y": 6, "w": 40,
             "text": name}]}]}


LISTED = """()=>[...document.querySelectorAll('.recent-i')]
  .filter(e=>e.getClientRects().length)
  .map(e=>e.querySelector('.recent-nm').textContent)"""


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


@pytest.fixture
def two(browser, tmp_path):
    """Beta open in the first window, and Home in the second."""
    with app(browser, tmp_path, [_talk("Alpha"), _talk("Beta")], name="Beta",
             width=1300) as a:
        a.home = tmp_path
        b = a.context.new_page()
        b.goto(a.url.split("#")[0] + "#/home")
        b.wait_for_selector(".recent-i")
        b.wait_for_timeout(600)
        yield a, b


def _on_disk(pg) -> dict:
    text = (pg.home / "junoview_project.json").read_text("utf-8")
    return {r["name"]: r["slides"][0]["annots"][0]["text"]
            for r in json.loads(text)["presentations"]}


def _menu(pg, name: str, what: str):
    """Home's right-click menu on a file."""
    pg.bring_to_front()
    pg.locator(".recent-i:visible", has_text=name).first.click(button="right")
    pg.locator(".tm-menu button", has_text=what).first.click()
    pg.wait_for_selector("#ask-dlg:not([hidden])")


def _home(pg):
    pg.bring_to_front()
    pg.click("#ot-home")
    pg.wait_for_timeout(500)


def _type_and_save(pg, words: str):
    pg.bring_to_front()
    pg.locator("#deck-stage .annot-layer .an-item").first.dblclick()
    pg.wait_for_timeout(300)
    pg.keyboard.press("Control+End")
    pg.keyboard.type(words)
    pg.keyboard.press("Escape")
    pg.keyboard.press("Control+s")
    pg.wait_for_timeout(1200)


def test_home_follows_what_the_other_window_does(two):
    a, b = two
    _home(a)
    assert sorted(a.evaluate(LISTED)) == ["Alpha", "Beta"]
    _menu(b, "Alpha", "Rename")
    b.fill("#ask-in", "Gamma")
    b.keyboard.press("Enter")
    b.wait_for_timeout(900)
    assert sorted(a.evaluate(LISTED)) == ["Beta", "Gamma"]
    # opened and saved there, it is the one file
    a.bring_to_front()
    a.locator(".recent-i:visible", has_text="Gamma").first.click()
    a.wait_for_timeout(900)
    _type_and_save(a, " again")
    assert _on_disk(a) == {"Beta": "Beta", "Gamma": "Alpha again"}
    _home(a)
    _menu(b, "Gamma", "Delete")
    b.locator("#ask-dlg button", has_text="Delete presentation").click()
    b.wait_for_timeout(900)
    assert a.evaluate(LISTED) == ["Beta"]


def test_a_save_after_the_other_window_wrote_keeps_one_copy(two):
    a, b = two
    _type_and_save(a, " one")
    # the second window has the file as it was just saved
    b.reload()
    b.wait_for_selector(".recent-i")
    b.wait_for_timeout(900)
    _menu(b, "Alpha", "Delete")
    b.locator("#ask-dlg button", has_text="Delete presentation").click()
    b.wait_for_timeout(900)
    assert _on_disk(a) == {"Beta": "Beta one"}
    _type_and_save(a, " two")
    assert _on_disk(a) == {"Beta": "Beta one two"}
    _home(a)
    assert a.evaluate(LISTED) == ["Beta"]
