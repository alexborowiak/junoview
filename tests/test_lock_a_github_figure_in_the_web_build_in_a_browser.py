"""The web build reads a GitHub notebook's versions for a locked figure,
in a real browser.

A notebook opened from a public GitHub repository has a newest commit
(SemApp.ghLatest, from GitHub's API) and the cards of any commit
(SemApp.ghVersionCards: that commit's file from raw.githubusercontent.com,
read by the Python in the page). GitHub is answered by routes; Pyodide is
fetched for real (skipped without it). Opt-in (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import json
import os

import pytest

from test_repo_trace_in_a_browser import site  # noqa: F401

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

GH = "https://github.com/jv-fixture/lock-repo"
RAWB = "https://raw.githubusercontent.com/jv-fixture/lock-repo/"
OLD = "a1b2c3d4e5" * 4


def _nb(words):
    return json.dumps({"nbformat": 4, "nbformat_minor": 5, "metadata": {},
                       "cells": [{"cell_type": "markdown", "id": "m1",
                                  "metadata": {}, "source": "# Results"},
                                 {"cell_type": "markdown", "id": "m2",
                                  "metadata": {}, "source": words}]})


def test_a_github_notebook_has_a_newest_commit_and_old_cards(site):  # noqa: F811
    sync = pytest.importorskip("playwright.sync_api")
    api: list[str] = []

    def github_api(route):
        u = route.request.url
        api.append(u)
        if u.endswith("/repos/jv-fixture/lock-repo"):
            route.fulfill(json={"default_branch": "main"})
        elif "/git/trees/main" in u:
            route.fulfill(json={"truncated": False, "tree": [
                {"path": "nb.ipynb", "type": "blob", "sha": "s1",
                 "size": 10}]})
        elif "/commits?" in u and "path=nb.ipynb" in u:
            route.fulfill(json=[{"sha": OLD, "commit": {
                "message": "First words\n\nmore",
                "author": {"date": "2026-11-01T09:00:00Z"}}}])
        else:
            route.fulfill(status=404, json={"message": "Not Found"})

    def github_raw(route):
        u = route.request.url.split("?")[0]
        if u == RAWB + "main/nb.ipynb":
            route.fulfill(body=_nb("New words today."),
                          content_type="text/plain")
        elif u == RAWB + OLD + "/nb.ipynb":
            route.fulfill(body=_nb("Old words from then."),
                          content_type="text/plain")
        else:
            route.fulfill(status=404, body="404: Not Found")

    with sync.sync_playwright() as pw:
        try:
            browser = pw.chromium.launch()
        except Exception as e:      # noqa: BLE001 -- no browser here
            pytest.skip(f"Chromium unavailable: {e}")
        ctx = browser.new_context(viewport={"width": 1366, "height": 800})
        ctx.add_init_script(
            "try{delete Navigator.prototype.serviceWorker;}catch(e){}"
            "try{localStorage.setItem('plotline-tour','1');"
            "localStorage.setItem('plotline-tour-editor','1');}catch(e){}")
        ctx.route("https://api.github.com/**", github_api)
        ctx.route(RAWB + "**", github_raw)
        page = ctx.new_page()
        errors: list[str] = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(site, wait_until="load")
        page.wait_for_function("()=>window.SemApp&&SemApp.openRepo")
        page.evaluate(f"void SemApp.openRepo('{GH}')")
        row = ".rtv-tab:not([hidden]) .rp-file[data-p='nb.ipynb']"
        page.wait_for_selector(row, timeout=30000)
        page.click(row)
        try:
            page.wait_for_selector(".nbshell:not([hidden]) .card",
                                   timeout=240000)
        except Exception as e:      # noqa: BLE001 -- no CDN here
            browser.close()
            pytest.skip(f"Python did not start in the page: {e}")
        got = page.evaluate("""async()=>{
          const sh=SemApp.shells[SemApp.active],path=sh.path;
          const an=[...sh.el.querySelectorAll('.card[data-anchor]')]
            .map(c=>c.dataset.anchor);
          const c=await SemApp.ghLatest(path);
          const v=await SemApp.ghVersionCards(path,c.id,an.concat(['nope']));
          const t=document.createElement('template');
          const words=an.map(a=>{const x=v.cards[a];if(!x) return null;
            t.innerHTML=x.html;
            return (t.content.querySelector('.cardbody')||{}).textContent||'';});
          return {path:path,latest:c,anchors:an,words:words,
            nope:v.cards.nope,gh:!!SemApp.ghFromUrl(path),
            local:!!SemApp.ghFromUrl('C:/x/nb.ipynb')};}""")
        browser.close()
    assert got["gh"] and not got["local"], got
    assert got["latest"] == {"id": OLD, "msg": "First words",
                             "date": "2026-11-01"}, got
    assert got["nope"] is None
    assert any("Old words from then." in (w or "") for w in got["words"]), got
    assert not any("New words today." in (w or "") for w in got["words"]), got
    assert not errors, errors
