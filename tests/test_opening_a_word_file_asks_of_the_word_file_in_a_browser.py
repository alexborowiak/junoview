# ruff: noqa: F811
"""Opening a Word file asks a question that is about the Word file.

The dialog says "Open ...?" and that the Word file is not changed, and its
"?" speaks of a logbook and of Word. A .pptx asks as before.

Opt-in like every Chromium check: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import base64
import io
import zipfile

import pytest

from app_browser_helpers import app, chromium

W = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
     'xmlns:v="urn:schemas-microsoft-com:vml"')
TALK = {"name": "talk", "slides": [{"layout": "blank", "sid": "s0",
                                    "annots": [{"k": "text", "x": 5, "y": 5,
                                                "w": 40, "text": "Words"}]}]}


def _docx():
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("word/document.xml",
                   f'<?xml version="1.0"?><w:document {W}><w:body>'
                   "<w:p><w:r><w:t>Before the drawing</w:t></w:r></w:p>"
                   "<w:p><w:r><w:pict><v:rect/></w:pict></w:r></w:p>"
                   '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/></w:sectPr>'
                   "</w:body></w:document>")
    return base64.b64encode(b.getvalue()).decode()


QUESTION = """()=>{const d=document.getElementById('ask-dlg')
  ||document.getElementById('ask-t').closest('[id]');
  return {shown:!!document.getElementById('ask-t').offsetParent,
    title:document.getElementById('ask-t').textContent,
    note:document.getElementById('ask-note').textContent,
    ok:document.getElementById('ask-ok').textContent.trim(),
    help:document.getElementById('ask-q').getAttribute('data-q')};}"""


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def test_a_word_file_is_opened_and_is_not_changed(browser, tmp_path):
    with app(browser, tmp_path, [TALK]) as pg:
        pg.evaluate("""b=>{const s=atob(b),u=new Uint8Array(s.length);
          for(let i=0;i<s.length;i++) u[i]=s.charCodeAt(i);
          SemApp.deckImportDocx(new File([u],'Field notes.docx'));}""",
                    _docx())
        pg.wait_for_function("!!document.getElementById('ask-t')"
                             ".offsetParent", timeout=15000)
        q = pg.evaluate(QUESTION)
        assert q["title"] == "Open “Field notes.docx”?"
        assert q["note"] == "The Word file itself is not changed."
        assert q["ok"] == "Open it"
        assert ".pptx" not in q["help"] and "PowerPoint" not in q["help"]
        assert "logbook" in q["help"] and "Word" in q["help"]
        assert "old-style drawing" in pg.evaluate(
            "document.getElementById('ask-what').textContent")
        pg.screenshot(path=str(tmp_path / "ask.png"))
        pg.evaluate("document.getElementById('ask-ok').click()")
        pg.wait_for_function("SemApp.deckPres().kind==='logbook'",
                             timeout=15000)
        pg.wait_for_timeout(800)
        assert "Before the drawing" in pg.evaluate(
            "JSON.stringify(SemApp.deckPres())")
