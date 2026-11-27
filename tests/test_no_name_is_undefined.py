"""No script uses a name that is not defined anywhere.

A parameter removed from a function while one use of it is left behind still
parses and can pass every test, then throws ``nm is not defined`` at run
time. A name that does not exist is a mistake whatever the code around it
does, so the whole of each script is checked for one: the deck as assembled,
and app.js.

TypeScript's checker does the looking, reading the plain JavaScript as it is,
and only its "Cannot find name" answers are read. VS Code brings a copy;
where there is none (and where TypeScript is not on the path's node) the test
is skipped.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

from helpers_js import js_engine
from junoview import assets

#: what another script on the page defines: the two pages' own namespaces,
#: the .pptx writer, and the pinned libraries loaded when they are asked for
ELSEWHERE = {"SemApp", "JunoPptx", "MathJax", "Plotly", "loadPyodide"}

_RUNNER = r"""
const ts=require(process.argv[2]),fs=require('fs'),out={};
process.argv.slice(4).forEach(file=>{
  const prog=ts.createProgram([file],{allowJs:true,checkJs:true,noEmit:true,
    target:ts.ScriptTarget.ES2022,types:[],skipLibCheck:true,strict:false,
    moduleDetection:ts.ModuleDetectionKind.Legacy,
    lib:['lib.es2022.d.ts','lib.dom.d.ts','lib.dom.iterable.d.ts',
      'lib.webworker.importscripts.d.ts']});
  const sf=prog.getSourceFile(file),lines=sf.text.split('\n');
  /* 2304 and 2552 are "Cannot find name" (the second with a guess);
     18004 is the same of a { shorthand } */
  out[file]=prog.getSemanticDiagnostics(sf)
    .filter(d=>[2304,2552,18004].includes(d.code)).map(d=>[
      sf.text.substr(d.start,d.length),
      lines[sf.getLineAndCharacterOfPosition(d.start).line].trim()]);
});
fs.writeFileSync(process.argv[3],JSON.stringify(out));
"""


def _typescript() -> Path | None:
    for base in (os.environ.get("LOCALAPPDATA", ""),
                 os.environ.get("ProgramFiles", "")):
        if not base:
            continue
        for root in (Path(base) / "Programs" / "Microsoft VS Code",
                     Path(base) / "Microsoft VS Code"):
            hits = [*root.glob("resources/app/extensions/node_modules/"
                               "typescript/lib/typescript.js"),
                    *root.glob("*/resources/app/extensions/node_modules/"
                               "typescript/lib/typescript.js")]
            if hits:
                return hits[0]
    return None


@pytest.mark.skipif(js_engine() is None or _typescript() is None,
                    reason="no TypeScript to look with")
def test_every_name_the_scripts_use_exists(tmp_path):
    engine = js_engine()
    ts = _typescript()
    assert engine is not None and ts is not None
    cmd, env = engine
    files = {"deck.js": assets.deck_js(), "app.js": assets.app_js()}
    for name, text in files.items():
        (tmp_path / name).write_text(text, encoding="utf-8")
    run, out = tmp_path / "run.js", tmp_path / "out.json"
    run.write_text(_RUNNER, encoding="utf-8")
    r = subprocess.run(
        [*cmd, "--max-old-space-size=4096", str(run), str(ts), str(out),
         *[str(tmp_path / n) for n in files]],
        capture_output=True, text=True, encoding="utf-8", env=env, timeout=240)
    assert r.returncode == 0, r.stderr[:2000]
    got = json.loads(out.read_text(encoding="utf-8"))
    assert len(got) == 2
    missing = {f"{Path(f).name}: {name}  ({line[:100]})"
               for f, found in got.items()
               for name, line in found if name not in ELSEWHERE}
    assert not missing, "\n".join(sorted(missing))
    # the checker is really looking: it does see the names that are
    # defined by another script
    assert {name for found in got.values() for name, _ in found} & ELSEWHERE
