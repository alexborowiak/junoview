"""File control's list stays in the order it was put in, in a real Chromium.

A click on a column's head sorts by it, a second the other way, a third goes
back to the project's own order; what was chosen is there after a reload, as
the list's view and its details are.
"""

from __future__ import annotations

import pytest

from app_browser_helpers import app, chromium, need_browser

OWN = ["Beta", "Alpha", "Gamma"]
RECORDS = [*({"name": f"Trip - {n}", "slides": [
    {"layout": "blank", "panes": [], "annots": []} for _ in range(k)]}
    for n, k in (("Beta", 3), ("Alpha", 12), ("Gamma", 1))),
    {"name": "Trip", "kind": "binder", "slides": [],
     "members": [{"deck": f"Trip - {n}", "own": 1} for n in OWN]}]


@pytest.fixture(scope="module")
def browser():
    need_browser()
    with chromium() as b:
        yield b


def _rows(pg) -> list[str]:
    return pg.evaluate("[...document.querySelectorAll('#deck-folder "
                       ".fdp-row')].map(r=>r.dataset.nm)")


def _sort(pg, by: str) -> list[str]:
    pg.click(f'#deck-folder .fdp-sort[data-by="{by}"]')
    return _rows(pg)


def test_the_order_is_there_after_a_reload(browser, tmp_path):
    with app(browser, tmp_path, RECORDS, name="Trip", wait="body") as pg:
        pg.wait_for_selector("#deck-folder .fdp-row")
        own = _rows(pg)
        up = sorted(OWN)
        assert _sort(pg, "name") == up
        assert _sort(pg, "name") == up[::-1]
        # the head pressed has the keyboard still
        assert pg.evaluate("document.activeElement.dataset.by") == "name"
        pg.reload()
        pg.wait_for_selector("#deck-folder .fdp-row", timeout=30000)
        assert _rows(pg) == up[::-1]
        assert _sort(pg, "name") == own
        # by how much is in each: 1, 3, 12, as numbers go
        assert _sort(pg, "n") == ["Gamma", "Beta", "Alpha"]
