# ruff: noqa: F811
"""Readable file controls, kind-specific guidance and save scope."""

from __future__ import annotations

import os
import time

import pytest

from decks_browser_helpers import answer_name, click, ribbon_click
from test_folders_in_a_browser import _on_page, page, site  # noqa: F401

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")


def test_binder_controls_fit_and_do_what_they_say(page, tmp_path):
    pg = page
    _on_page(pg)
    for light in (False, True):
        pg.evaluate("""light=>{
          [...document.body.classList].filter(c=>c.startsWith('th-'))
            .forEach(c=>document.body.classList.remove(c));
          document.body.classList.toggle('light',light);
        }""", light)
        for width in (1320, 1280, 1200, 1100):
            pg.set_viewport_size({"width": width, "height": 860})
            pg.wait_for_timeout(150)
            # Measure the actual controls, not just the outer container:
            # overflow:hidden could conceal a broken layout.
            bad = pg.evaluate("""()=>{
              const out=[];
              document.querySelectorAll('.fdp-row .ct-hd').forEach(row=>{
                const r=row.getBoundingClientRect();
                row.querySelectorAll('button,label,.ct-c-n,.ct-c-kind')
                  .forEach(e=>{if(!e.offsetParent) return;
                    const b=e.getBoundingClientRect();
                    if(b.left<r.left||b.right>r.right+1
                      ||e.scrollWidth>e.clientWidth+2) out.push(e.className);
                  });
              });
              const tabs=document.getElementById('sht-tabs');
              const r=tabs.getBoundingClientRect();
              tabs.querySelectorAll('.sht-tab:not([hidden])').forEach(e=>{
                const b=e.getBoundingClientRect();
                if(b.height<30) out.push('tab');
              });
              return out;
            }""")
            assert not bad, (light, width, bad)
            pg.screenshot(path=str(tmp_path / f"binder-{light}-{width}.png"))
    row = '.fdp-row[data-deck="Climate - Methods"] '
    click(pg, row + ".ct-go")
    time.sleep(.6)
    assert pg.evaluate("document.querySelectorAll('#fdp-pv .fdp-tile')"
                       ".length") == 5
    # Open files have close buttons; rows no longer need a tab toggle.
    assert not pg.evaluate(f"!!document.querySelector('{row}.fdp-eye')")
    click(pg, row + ".fdp-ro input")
    assert pg.evaluate(f"document.querySelector('{row}.fdp-ro input').checked")
    click(pg, "#dc-target")
    assert pg.evaluate("document.querySelector('#sv-name-label').textContent"
                       ) == "Project"
    # the project and the file in hand, a row each, with no sentence over
    # them; there is no default folder
    assert pg.evaluate("document.querySelector('#sv-proj').hidden")
    assert pg.evaluate("document.querySelector('#sv-file').textContent")
    assert pg.evaluate("document.querySelector('#tg-dhead').hidden")
    assert pg.evaluate("document.querySelector('.sv-now-label').textContent"
                       ) == "Save project now"
    pg.keyboard.press("Escape")


def test_logbook_and_starboard_keep_their_own_words(page, tmp_path):
    pg = page
    _on_page(pg)
    click(pg, "#fc-new-log")
    answer_name(pg)
    pg.wait_for_function(
        "!!document.querySelector('.lb-live .lb-tx[contenteditable=true]')")
    pg.keyboard.type("Notes from the design review")
    assert "Notes from the design review" in pg.evaluate(
        "document.querySelector('.lb-live .lb-tx').textContent")
    click(pg, "#sht-contents")
    assert pg.evaluate("""()=>[...document.querySelectorAll('.fdp-row')]
      .find(r=>r.querySelector('.ct-c-kind').textContent==='Logbook')
      .querySelector('.fdp-unit').textContent""") == "page"
    click(pg, "#fc-new-star")
    answer_name(pg)
    # an empty board shows the starting star, no words and no outline
    pg.wait_for_function("!!document.querySelector('.sb-star .bic')")
    assert pg.evaluate(
        "document.querySelector('.sb-star').textContent.trim()") == ""
    pg.screenshot(path=str(tmp_path / "starboard-empty.png"))
    click(pg, "#rbn-tab-text")
    ribbon_click(pg, "#tx-strip button")
    mid = pg.evaluate("""()=>{const r=document.getElementById('deck-stage')
      .getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2];}""")
    pg.mouse.click(*mid)
    pg.wait_for_function("!!document.querySelector('.an-tx[contenteditable=true]')")
    pg.keyboard.type("An idea")
    pg.keyboard.press("Escape")
    assert pg.evaluate("SemApp.deckPres().slides[0].annots.some(a=>a.text==='An idea')")
    click(pg, "#sht-contents")
    assert pg.evaluate("""()=>[...document.querySelectorAll('.fdp-row')]
      .find(r=>r.querySelector('.ct-c-kind').textContent==='Starboard')
      .querySelector('.fdp-unit').textContent""") == "board"


def test_home_explains_the_file_types_without_widening_the_switch(page, tmp_path):
    pg = page
    click(pg, "#ot-home")
    pg.evaluate("SemApp.homeSide('')")
    # with nothing chosen the view is All: the seven filters over one list
    assert pg.evaluate("!document.getElementById('wj-all').hidden")
    assert pg.evaluate("document.querySelectorAll('.wk-door').length") == 7
    for light in (False, True):
        pg.evaluate("light=>document.body.classList.toggle('light',light)", light)
        for width in (1320, 1280, 1200, 1100):
            pg.set_viewport_size({"width": width, "height": 860})
            pg.wait_for_timeout(150)
            assert pg.evaluate("""()=>{
              const w=document.getElementById('welcome');
              return w.scrollWidth<=w.clientWidth+1;
            }""")
            pg.screenshot(path=str(tmp_path / f"home-{light}-{width}.png"))
    for side, words in (("log", "Write a document"), ("star", "endless board")):
        click(pg, "#welcome-side-" + side)
        assert words in pg.evaluate(
            "document.querySelector('#wj-pres-intro').textContent")
        assert pg.evaluate("""()=>[...document.querySelectorAll('.wk-door')]
          .every(e=>e.scrollWidth<=e.clientWidth+1)""")
