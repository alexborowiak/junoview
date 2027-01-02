"""The phone remote in Chromium: one window presents, a phone's page drives.

* the phone shows the slide, the click it is on and the notes as they read,
  with no Markdown signs in them, and never as HTML;
* Next and Back on it are the show's own, to the end screen and out.

The remote's own server is run on 127.0.0.1 here, never on the network.
Opt-in like every browser suite here (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import pytest

from app_browser_helpers import app, chromium
from junoview.server import remote


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


@pytest.fixture
def here(monkeypatch):
    """The remote listens on this computer only."""
    real = remote.start_remote
    monkeypatch.setattr(remote, "network_address", lambda: "127.0.0.1")
    monkeypatch.setattr(remote, "start_remote",
                        lambda host, address: real("127.0.0.1", address))
    yield
    remote.remote_stop()


NOTES = ("# Opening\n\n"
         "- Say **why** first\n"
         "- Then $E=mc^2$, by [Einstein](https://example.org)\n"
         "1. `a_*b*`\n"
         "> quoted <b>x</b>\n"
         "***\n"
         "```python\n"
         "# run it\n"
         "```\n"
         "It cost $5 and $10.")
READ = ["Opening", "", "• Say why first", "• Then E=mc², by Einstein",
        "1. a_*b*", "quoted <b>x</b>", "", "# run it", "It cost $5 and $10."]


def _slide(*orders, **more):
    return {"layout": "blank", "panes": [], **more, "annots": [
        {"k": "text", "x": 8, "y": 9 + 20 * i, "w": 50, "text": f"Box {i}",
         "anim": {"type": "appear", "order": n}}
        for i, n in enumerate(orders)]}


def test_a_phone_drives_the_show_and_reads_its_notes(browser, tmp_path, here):
    talk = {"name": "talk", "slides": [_slide(0, 1, notes=NOTES), _slide()]}
    with app(browser, tmp_path, [talk]) as pg:
        pg.keyboard.press("F5")
        pg.wait_for_timeout(600)
        pg.mouse.move(700, 3)
        pg.wait_for_timeout(300)
        pg.evaluate("document.getElementById('deck-phone').click()")
        pg.get_by_role(
            "button", name="Let a phone on this network connect").click()
        pg.wait_for_selector(".prm-url")
        url = pg.inner_text(".prm-url")
        ctx = browser.new_context(viewport={"width": 390, "height": 760})
        try:
            ph = ctx.new_page()
            ph.goto(url)

            def says(count, clicks, notes):
                """the phone comes to say this, within a few of its asks"""
                ph.wait_for_function(
                    """w=>{const t=i=>document.getElementById(i).textContent;
                      return t('count')===w[0]&&t('clicks')===w[1]
                        &&t('notes').startsWith(w[2]);}""",
                    arg=[count, clicks, notes], timeout=8000)

            says("1 / 2", "click 0 of 2", "Opening")
            assert ph.inner_text("#notes").split("\n") == READ
            assert ph.locator("#notes *").count() == 0
            ph.click("#next")
            says("1 / 2", "click 1 of 2", "Opening")
            ph.click("#back")
            says("1 / 2", "click 0 of 2", "Opening")
            for _ in range(3):
                ph.click("#next")
                ph.wait_for_timeout(300)
            says("2 / 2", "", "No speaker notes")
            assert pg.evaluate("SemApp.deckState().slide") == 1
            ph.click("#next")
            says("2 / 2", "", "The end of the show")
            ph.click("#next")
            says("–", "", "Not presenting now")
            assert ph.is_disabled("#next")
            assert pg.is_visible(".rbn-tabs")
        finally:
            ctx.close()
