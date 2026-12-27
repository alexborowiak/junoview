"""The steps of the selected object in its pane (47n) and the gallery of ways
it may change (47m), for the browser tests. A chart's steps are in a tab of
the Chart pane, anything else's in the Steps pane, and both are the same
box."""

from __future__ import annotations

from test_motion_paths_in_a_browser import _tab

BOX = ".selpane:not([hidden]) .chs-box "


def tile(pg):
    """the pane of what is selected, by its tile on the Animation tab"""
    _tab(pg, "animation")
    if not pg.locator(BOX).count():
        pg.evaluate("document.getElementById('anim-steps').click()")
    pg.wait_for_selector(BOX)
    pg.wait_for_timeout(250)


def press(pg, key, wait=300):
    pg.click(f"{BOX}[data-ck='{key}']")
    pg.wait_for_timeout(wait)


def says(pg):
    """the words of the pane that is open"""
    return pg.inner_text(".selpane:not([hidden])")


def shown(pg, sel):
    return pg.locator(BOX + sel).filter(visible=True).count()


def cards(pg):
    """[what a step is called, how it comes, is it lit] of each picture"""
    return pg.evaluate("""q=>[...document.querySelectorAll(q)].map(c=>[
      c.querySelector('b').textContent,
      c.querySelector('.chs-cap span').textContent,
      c.getAttribute('aria-pressed')==='true'])""",
                       BOX + ".chs-card:not(.chs-more)")


def ways(pg):
    """open the gallery; the ways it has for this object, once they ran"""
    first = shown(pg, "[data-ck='chs-pick']")
    press(pg, "chs-pick" if first else "chs-pick2", wait=0)
    pg.wait_for_selector("#wpk-dlg .fpk-tile")
    return pg.evaluate("[...document.querySelectorAll('#wpk-dlg .fpk-tile')]"
                       ".map(b=>b.dataset.way)")


def take(pg, way):
    """pick one, and wait until its steps are there"""
    ways(pg)
    if way == "own":
        pg.click("#wpk-dlg button:has-text('Write your own')")
    else:
        pg.click(f"#wpk-dlg .fpk-tile[data-way={way}]")
    made(pg)


def made(pg):
    """until the last run is over, whether its code is open or not"""
    pg.wait_for_function("""q=>{const b=document.querySelector(q);if(!b)
      return false;const s=SemApp.deckPres().slides[0].annots,
      o=b.querySelector('.scr-out'),w=b.querySelector('.fpn-bad');
      if(w&&w.classList.contains('busy')&&!w.hidden) return false;
      if(o&&!o.hidden) return !o.classList.contains('busy');
      return s.some(a=>a.gen&&a.gen.is);}""", arg=BOX)
    pg.wait_for_timeout(150)


def code(pg):
    """its code, open"""
    if shown(pg, "[data-ck='chs-code']"):
        press(pg, "chs-code")
    if not shown(pg, ".scr-ta"):
        press(pg, "chs-fold")
    pg.wait_for_selector(BOX + ".scr-ta")


def type_code(pg, src, wait=True):
    pg.fill(BOX + ".scr-ta", src)
    pg.press(BOX + ".scr-ta", "Shift+Enter")
    if wait:
        return done(pg)
    return None


def done(pg):
    """what is said under the code once it has run"""
    pg.wait_for_function(
        "q=>{const o=document.querySelector(q);"
        "return o&&!o.hidden&&!o.classList.contains('busy');}",
        arg=BOX + ".scr-out")
    pg.wait_for_timeout(150)
    return pg.inner_text(BOX + ".scr-out")


def knob(pg, name):
    """the slider, list or colour of that name (its first control)"""
    return pg.locator(f"{BOX}[data-knob='{name}']")
