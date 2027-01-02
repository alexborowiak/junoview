"""The things on a slide, worked with a real mouse and keyboard: shared by
the browser suites about objects. Places are in per cent of the page unless
a name says pixels."""

from __future__ import annotations

import base64
import struct
import zlib

ANNOTS = ("n=>SemDeckParse(SemDeckFileHtml()).presentations[0].slides[n]"
          ".annots||[]")


def png(wide, high):
    """A plain picture of so many pixels."""
    def part(name, data):
        raw = name + data
        return (struct.pack(">I", len(data)) + raw
                + struct.pack(">I", zlib.crc32(raw)))

    row = b"\0" + b"\x28\x6e\x96" * wide
    return "data:image/png;base64," + base64.b64encode(
        b"\x89PNG\r\n\x1a\n"
        + part(b"IHDR", struct.pack(">IIBBBBB", wide, high, 8, 2, 0, 0, 0))
        + part(b"IDAT", zlib.compress(row * high)) + part(b"IEND", b"")
    ).decode()


def box(x, y, w, h, shape=None, **kw):
    """A filled shape (a rectangle when no other is named)."""
    a = {"k": "rect", "x": x, "y": y, "w": w, "h": h, "fill": 1,
         "fillc": "#2277aa", "color": "#2277aa", **kw}
    if shape:
        a["shape"] = shape
    return a


def words(x, y, w, text="Some words", **kw):
    return {"k": "text", "x": x, "y": y, "w": w, "size": 4, "text": text,
            **kw}


def line(x1, y1, x2, y2, **kw):
    return {"k": "arrow", "x1": x1, "y1": y1, "x2": x2, "y2": y2, **kw}


def talk(*slides, **kw):
    """One presentation called talk, a list of objects a slide."""
    return [{"name": "talk", "slides": [
        {"layout": "blank", "sid": f"s{n}", "annots": list(s)}
        for n, s in enumerate(slides)], **kw}]


def annots(pg, n=0):
    """The objects of slide n as they would be saved."""
    return pg.evaluate(ANNOTS, n)


def page_rect(pg):
    return pg.evaluate("""()=>{const r=document.querySelector(
      '#deck-stage .annot-layer').getBoundingClientRect();
      return [r.left,r.top,r.width,r.height];}""")


def at(pg, x, y):
    """A place on the page, in pixels of the window."""
    left, top, w, h = page_rect(pg)
    return left + w * x / 100, top + h * y / 100


def seen(pg, i):
    """{l, t, r, b} of object i as it is drawn, in per cent of the page."""
    return pg.evaluate("""i=>{const e=document.querySelector(
      '#deck-stage .annot-layer .an-item[data-idx="'+i+'"]');
      if(!e) return null;
      const r=e.getBoundingClientRect(),
        o=document.querySelector('#deck-stage .annot-layer')
          .getBoundingClientRect(),
        x=v=>(v-o.left)/o.width*100,y=v=>(v-o.top)/o.height*100;
      return {l:x(r.left),t:y(r.top),r:x(r.right),b:y(r.bottom)};}""", i)


def mid(pg, i):
    """The middle of object i, in pixels."""
    b = seen(pg, i)
    return at(pg, (b["l"] + b["r"]) / 2, (b["t"] + b["b"]) / 2)


def picked(pg):
    """The numbers of the objects selected."""
    return sorted(set(pg.evaluate("""()=>[...document.querySelectorAll(
      '#deck-stage .annot-layer .an-item.sel[data-idx]')]
      .map(e=>+e.dataset.idx)""")))


def drag(pg, a, b, keys=(), steps=8, drop=True):
    """A drag in pixels, `keys` held from the press to the release."""
    for k in keys:
        pg.keyboard.down(k)
    pg.mouse.move(*a)
    pg.mouse.down()
    for k in range(1, steps + 1):
        pg.mouse.move(a[0] + (b[0] - a[0]) * k / steps,
                      a[1] + (b[1] - a[1]) * k / steps)
    if drop:
        pg.mouse.up()
    for k in keys:
        pg.keyboard.up(k)
    pg.wait_for_timeout(120)


def handle(pg, corner, frame=False):
    """A handle of what is selected ('se', 'n', 'rot'), in pixels; `frame`:
    of the frame round several."""
    return pg.evaluate("""([c,f])=>{const e=document.querySelector(
      '#deck-stage .annot-layer '+(f?'.an-selframe ':'.an-item.sel ')
      +(c==='rot'?'.an-rotate':'.an-rs-'+c)); if(!e) return null;
      const r=e.getBoundingClientRect();
      return [r.left+r.width/2,r.top+r.height/2];}""", [corner, frame])


def menu(pg, where, *names):
    """Right-click at `where` (pixels) and take the rows named, one inside
    the other."""
    pg.mouse.click(*where, button="right")
    pg.wait_for_timeout(200)
    for n, name in enumerate(names):
        got = pg.evaluate("""n=>{const t=b=>((b.querySelector('.cm-w')||b)
          .innerText||'').trim();
          const b=[...document.querySelectorAll('.sh-menu button')]
            .filter(b=>b.getBoundingClientRect().width>0)
            .find(b=>t(b)===n); if(!b) return null;
          const r=b.getBoundingClientRect();
          return [r.left+r.width/2,r.top+r.height/2];}""", name)
        assert got, f"no row {name!r} in the menu"
        pg.mouse.move(*got)
        if n < len(names) - 1:
            pg.wait_for_timeout(350)
        pg.mouse.click(*got)
        pg.wait_for_timeout(250)


def go(pg, n):
    """Slide n, nothing selected."""
    pg.keyboard.press("Escape")
    pg.keyboard.press("Escape")
    pg.keyboard.press("Home")
    for _ in range(n):
        pg.keyboard.press("PageDown")
    pg.wait_for_timeout(250)
