"""A logbook's own chrome can be read in a light theme: its pressed tiles
(Portrait, Navigation) and the Navigation pane's quieter words, measured
against what they sit on.

Opt-in like the other browser suites: JUNOVIEW_BROWSER_TESTS=1.
"""

from __future__ import annotations

import os
import time

import pytest

import test_logbook_word_features_in_a_browser as _word
from test_logbook_word_features_in_a_browser import _new_logbook

# the same site and page as the Word-features suite (its fixtures, by name)
site = _word.site
page = _word.page

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

# the words' colour against the first fill under them that is not see-through
RATIO = """(sel) => {const b=document.querySelector(sel);
  if(!b||!b.getClientRects().length) return 0;
  const nums=c=>c.match(/[\\d.]+/g).map(Number);
  const rgb=c=>{const m=nums(c);
    return c.indexOf('srgb')>=0?m.slice(0,3).map(v=>v*255):m.slice(0,3);};
  const alpha=c=>{const m=nums(c);return m.length>3?m[3]:1;};
  const lum=c=>{const [r,g,bb]=rgb(c).map(v=>{v/=255;
    return v<=0.03928?v/12.92:Math.pow((v+0.055)/1.055,2.4);});
    return 0.2126*r+0.7152*g+0.0722*bb;};
  let e=b,bg=getComputedStyle(e).backgroundColor;
  while(alpha(bg)<0.5&&e.parentElement){
    e=e.parentElement;bg=getComputedStyle(e).backgroundColor;}
  const a=lum(getComputedStyle(b).color),c=lum(bg);
  return Math.round((Math.max(a,c)+0.05)/(Math.min(a,c)+0.05)*10)/10;}"""

SCHEME = """(cls) => {document.body.className=document.body.className
  .replace(/\\bth-\\S+/g,'').replace(/\\blight\\b/g,'')+' '+cls;}"""


def test_pressed_tiles_and_the_navigation_pane_read_in_every_light_theme(page):
    pg, _ctx, errors = page
    _new_logbook(pg)
    pg.keyboard.type("Methods", delay=0)
    pg.evaluate("document.querySelector('.lb-st[data-st=h1]').click()")
    pg.keyboard.press("End")
    pg.keyboard.press("Enter")
    pg.keyboard.type("We sailed in May. The sea was calm.", delay=0)
    time.sleep(0.6)
    pg.evaluate("document.querySelector('.lb-nav-tab[data-navtab=heads]')"
                ".click()")
    time.sleep(0.3)
    pg.evaluate("document.querySelector('#lb-nav .lb-nav-first').click()")
    time.sleep(0.5)
    for scheme in ("light", "light th-paper", "light th-lforest", "", "th-ink"):
        pg.evaluate(SCHEME, scheme)
        time.sleep(0.3)
        for tab, sel in (("lblayout", "#lb-portrait"), ("view", "#lb-headings")):
            pg.evaluate("(t) => document.querySelector("
                        "'.rbn-tabs [data-tab=\"'+t+'\"]').click()", tab)
            time.sleep(0.3)
            assert pg.evaluate(
                "(s) => document.querySelector(s).getAttribute('aria-pressed')",
                sel) == "true"
            assert pg.evaluate(RATIO, sel) >= 4.5, (scheme, sel)
        # the pane's tab that is not chosen, its tick and a first sentence
        for sel in (".lb-nav-tab[aria-selected=false]", ".lb-nav-opt",
                    ".lb-nav-p"):
            assert pg.evaluate(RATIO, sel) >= 4.5, (scheme, sel)
    assert not errors, errors
