"""Animated drawings, made without the editor: their code run in Node by the
app's own files and kept as the editor keeps it, for the tests that need one
in a presentation from the start."""

from __future__ import annotations

import base64
import json
import re
from functools import cache

from test_animated_drawings import run

#: a red ball that goes from one side to the other, so that where it is says
#: how far through the drawing is: a tenth of the width in, to nine tenths
BALL = """const size = 0.6;   // 0.2 to 2, how big it is
function draw(t) {
  view(-5, 5, -2.5, 2.5);
  circle(-4 + 8 * t, 0, size, { fill: '#ff0000', line: 'none' });
}"""


@cache
def _made(src: str, dur: float, wide: int, high: int, eg: str) -> str:
    job = json.dumps({"src": src, "dur": dur, "wide": wide, "high": high,
                      "eg": eg})
    got = run(f"const J={job};" + r"""
      const K=filmKit(),e=J.eg&&flmEg(J.eg);
      global.btoa=t=>Buffer.from(t,'latin1').toString('base64');
      if(e){J.src=flmEgSrc(e);J.dur=e[3];J.wide=e[5][0];J.high=e[5][1];}
      const got=drew(J.src,{aspect:J.wide*16/(J.high*9),
        count:flmCount(J.dur),dur:J.dur}),raw=got.raw;
      if(!raw) throw new Error(got.said);
      const f={lang:'javascript',src:J.src,dur:J.dur,rep:e?e[4]:0,
        still:e?e[6]:0.5,n:raw.f.length,h:raw.h,s:raw.s,d:K.pack(raw)};
      if(e) f.eg=e[0];
      if(raw.c.length) f.stops=raw.c;
      const src='data:image/svg+xml;base64,'+btoa(K.svg(
        raw.f[Math.round(f.still*(raw.f.length-1))],raw.h,raw.s,
        K.inks(raw.s,{ink:'#222222',page:'#ffffff',accent:'#1f5fa8'})));
      f.of=src.length;f.pal='';
      say({k:'image',x:10,y:20,w:J.wide,h:J.high,src:src,film:f});
      """)
    return json.dumps(got)


def film(src: str = BALL, dur: float = 4, eg: str = "", wide: int = 40,
         high: int = 36, **over):
    """a drawing as an annotation: its place, and any of its settings"""
    a = json.loads(_made(src, dur, wide, high, eg))
    for k, v in over.items():
        (a if k in ("x", "y", "w", "h", "anim", "name", "out")
         else a["film"])[k] = v
    return a


def ball_is(pg, area: str, n: int = 0):
    """how far across its drawing the red ball is on the `n`th canvas in
    `area`, 0 to 1 from its first place to its last, or None"""
    x = pg.evaluate(
        """([q,n])=>{
          const c=document.querySelectorAll(q+' canvas.an-film')[n];
          if(!c||!c.width) return null;
          const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;
          let sum=0,all=0;
          for(let j=0;j<d.length;j+=4)
            if(d[j]>200&&d[j+1]<90&&d[j+3]>200){sum+=j/4%c.width;all++;}
          return all?sum/all/c.width:null;}""", [area, n])
    return None if x is None else round((x - 0.1) / 0.8, 3)


def still_is(src: str):
    """the same, of the picture a slide is drawn with, from its bytes"""
    svg = base64.b64decode(src.split(",")[1]).decode()
    m = re.search(r'<(?:circle|ellipse)[^>]*\bcx="([-\d.]+)"', svg)
    if not m:
        return None
    w = float(re.search(r'viewBox="0 0 ([\d.]+)', svg).group(1))
    return round((float(m.group(1)) / w - 0.1) / 0.8, 3)
