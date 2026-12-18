"""The equation window's keys say the symbol they put in, not its LaTeX.

The keys are set by the maths renderer, which is fetched when it is first
needed. Until it has arrived, and for good where it cannot be reached,
each key says its symbol in plain characters. The real palette goes
through the real function here.
"""

from __future__ import annotations

import json
import re
import subprocess

import pytest

from helpers_js import js_engine
from junoview import assets


def test_no_key_shows_latex(tmp_path):
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine here")
    js = assets.load("js/deck/40-captions-and-components.js")
    # the palette, the symbols and the function, as they stand in the part
    i = js.index("  var EQ_PAL=[")
    j = js.index("  (function(){", i)
    run = tmp_path / "keys.js"
    run.write_text(js[i:j] + """
var out=[];
EQ_PAL.forEach(function(g){g[1].forEach(function(k){
  if(/[\\\\^_]/.test(k[0])) out.push([k[0],eqUni(k[0])]);});});
console.log(JSON.stringify(out));
""", encoding="utf-8")
    cmd, env = eng
    r = subprocess.run([*cmd, str(run)], capture_output=True, text=True,
                       encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:2000]
    got = json.loads([x for x in r.stdout.splitlines()
                      if x.startswith("[")][-1])
    says = {k: re.sub(r"^<span>|</span>$", "", v) for k, v in got}
    assert len(says) > 90
    for key, label in says.items():
        plain = re.sub(r"</?su[bp]>", " ", label)
        assert plain.strip(), key
        assert not re.search(r"[\\^_]", plain), (key, label)
        # a name left over from the LaTeX means a symbol is missing
        words = re.findall(r"[A-Za-z]{2,}", plain)
        assert words in ([], ["lim"], ["if"], ["mc"]), (key, label)
    assert says["\\frac{a}{b}"] == "a\u2044b"
    assert says["a_{b}"] == "a<sub>b</sub>"
    assert says["E=mc^2"] == "E=mc<sup>2</sup>"
    assert says["\\{\\;\\}"] == "{ }"
