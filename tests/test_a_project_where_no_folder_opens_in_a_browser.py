"""A project in a browser that cannot open a folder (Firefox, Safari), in
Chromium with its file pickers taken away, on the web build: New project makes
one kept in the browser and says so, nothing offers to write it to a folder,
it is there after a reload, each list counts the same files, and its one file
opens again through Open, Project. Opt-in like every Chromium check
(``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import base64

import pytest

from app_browser_helpers import chromium, need_browser
from decks_browser_helpers import INIT, files_panel, serve
from junoview.web import build_web

NO_PICKERS = ("for(const k of ['showDirectoryPicker','showSaveFilePicker',"
              "'showOpenFilePicker']) delete window[k];")
DOT = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9Qz0AEYBxV"
    "SF+FABJADveWkH6oAAAAAElFTkSuQmCC")
FILES = [{"name": "dot.png", "mimeType": "image/png", "buffer": DOT},
         {"name": "notes.txt", "mimeType": "text/plain", "buffer": b"hello"}]
ROWS = """()=>[...document.querySelectorAll(
  '#deck-folder .fdp-files>[data-key] .nm')].map(e=>e.textContent)"""


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    need_browser()
    out = tmp_path_factory.mktemp("site")
    build_web(out)
    url, stop = serve(out)
    with chromium() as browser:
        yield browser, url
    stop()


@pytest.fixture
def new_page(site):
    """A browser of its own each time it is called, at Home."""
    browser, url = site
    made, errors = [], []

    def page():
        ctx = browser.new_context(viewport={"width": 1300, "height": 820},
                                  accept_downloads=True)
        ctx.add_init_script(INIT + NO_PICKERS)
        made.append(ctx)
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(url)
        pg.wait_for_selector("#welcome-allnew", state="visible",
                             timeout=60000)
        return pg

    yield page
    for ctx in made:
        ctx.close()
    assert not errors, errors


def _pick(page, door: str, row: str):
    """A row of Home's New or Open menu."""
    page.click("#welcome-side-all")
    page.click(door)
    page.locator(".wj-exitem:visible").get_by_text(row, exact=True).click()


def _on_file_control(page):
    page.wait_for_selector("#deck-folder", timeout=30000)
    page.wait_for_timeout(700)


def _project(page, name: str) -> list[str]:
    """A new project with a picture and a text file, and what was asked."""
    _pick(page, "#welcome-allnew", "Project")
    page.wait_for_selector("#ask-in", state="visible", timeout=30000)
    asked = [page.inner_text("#ask-ok"), page.inner_text("#ask-dlg")]
    page.fill("#ask-in", name)
    page.keyboard.press("Enter")
    _on_file_control(page)
    with page.expect_file_chooser() as fc:
        page.click("#fc-upload")
    fc.value.set_files(FILES)
    page.wait_for_selector('#deck-folder [data-key^="f:"]', timeout=15000)
    page.wait_for_timeout(900)
    return asked


def _home(page):
    page.click("#ot-home")
    page.wait_for_selector("#welcome-side-folder", state="visible")
    page.wait_for_timeout(400)


def test_a_project_is_made_and_kept_in_the_browser(new_page):
    pg = new_page()
    ok, words = _project(pg, "Thesis")
    assert ok == "Create"
    assert "the project is kept in the browser" in words
    had = ["dot.png", "notes.txt"]
    assert pg.evaluate(ROWS) == had
    # nothing here offers what this browser cannot do
    assert not pg.is_visible("#fc-save-folder")
    # a picture's page is one place: loading it again adds no step to go back
    # through, and Back is File control
    pg.locator('#deck-folder .fdp-files>[data-key^="f:"]').first.dblclick()
    pg.wait_for_timeout(900)
    at = pg.evaluate("[location.hash,history.length]")
    assert "/files/f:" in at[0].replace("%3A", ":")
    for _ in range(2):
        pg.reload()
        pg.wait_for_selector("#deck-pfile", state="visible", timeout=60000)
        pg.wait_for_timeout(900)
        assert pg.evaluate("[location.hash,history.length]") == at
    pg.evaluate("history.back()")
    _on_file_control(pg)
    assert pg.evaluate(ROWS) == had
    # Home and the Files panel say how many files it has, and agree
    _home(pg)
    assert "2 files" in pg.inner_text(".recent-i:has-text('Thesis')")
    _pick(pg, "#welcome-allnew", "Presentation")
    pg.wait_for_selector("#ask-in", state="visible")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(900)
    files_panel(pg)
    row = pg.locator('#filespane .pj-row[data-name="Thesis"]')
    assert row.locator(".rp-n").inner_text() == "2"
    assert "a project: 2 files" in row.get_attribute("title")


def test_its_one_file_opens_again(new_page, tmp_path):
    pg = new_page()
    _project(pg, "Thesis")
    had = pg.evaluate(ROWS)
    pg.click("#dc-file")
    with pg.expect_download() as got:
        pg.click("#mi-bdl")
    one = tmp_path / got.value.suggested_filename
    got.value.save_as(one)
    assert one.name == "Thesis.junoview.html"
    # from Home's Open
    pg = new_page()
    with pg.expect_file_chooser() as fc:
        _pick(pg, "#welcome-allopen", "Project")
    fc.value.set_files(one)
    _on_file_control(pg)
    assert pg.evaluate(ROWS) == had
    # and from File, over another file
    pg = new_page()
    _pick(pg, "#welcome-allnew", "Presentation")
    pg.wait_for_selector("#ask-in", state="visible", timeout=30000)
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(900)
    pg.click("#dc-file")
    with pg.expect_file_chooser() as fc:
        pg.click("#mi-openproj")
    fc.value.set_files(one)
    _on_file_control(pg)
    assert pg.evaluate(ROWS) == had
