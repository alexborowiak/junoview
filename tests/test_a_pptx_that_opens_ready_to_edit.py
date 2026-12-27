"""A .pptx that opens ready to edit.

PowerPoint opens a downloaded .pptx in Protected View. The file itself is
valid: every part parses and has a content type, every relationship
resolves and no slide repeats a shape id. Windows marks everything a browser
downloads as from the internet, and no page can download a file without that
mark.

So the local app does not download it: the page sends the bytes and the
server writes them into Downloads, unmarked, then can open the file or show
it in its folder. The route is held to one suffix, a real ZIP, a size cap, a
free name, and files this run wrote. In a browser, the first download on
Windows says why PowerPoint will ask and how to stop it asking.
"""

from __future__ import annotations

import base64
import threading
import zipfile
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path

import pytest

from junoview import assets
from junoview._write import DEVICE_NAMES
from junoview.server import exports
from junoview.server.exports import (
    EXPORT_CAP,
    create_free,
    export_name,
    reveal,
    write_export,
)


def _pptx_bytes() -> bytes:
    # a fixed date: writestr(name, ...) stamps the clock (in two-second
    # steps) into the header, so two calls a tick apart differed at byte
    # 10 and the round trip below failed now and then
    buf = BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(zipfile.ZipInfo("[Content_Types].xml",
                                   date_time=(2026, 1, 1, 0, 0, 0)),
                   "<Types/>")
    return buf.getvalue()


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


# --------------------------------------------------------- the writer


def test_it_is_written_as_the_presentation_is_called(tmp_path):
    p = write_export(tmp_path, "ENSO seminar.pptx", _b64(_pptx_bytes()))
    assert p == tmp_path / "ENSO seminar.pptx"
    assert p.read_bytes() == _pptx_bytes()


def test_an_export_never_replaces_a_file(tmp_path):
    """The earlier one may be open in PowerPoint, or be last week's."""
    slash = write_export(tmp_path, "Q1/Q2: ice.pptx", _b64(_pptx_bytes()))
    assert slash.name == "Q1-Q2- ice.pptx"
    first = write_export(tmp_path, "talk.pptx", _b64(_pptx_bytes()))
    second = write_export(tmp_path, "talk.pptx", _b64(_pptx_bytes()))
    third = write_export(tmp_path, "talk.pptx", _b64(_pptx_bytes()))
    assert [first.name, second.name, third.name] == [
        "talk.pptx", "talk (2).pptx", "talk (3).pptx"]


def test_exports_at_once_each_get_a_name_of_their_own(tmp_path, monkeypatch):
    """The name is found free and then written, and the app answers each
    request on its own thread, so two exports of one name must not both find
    it free and have the second replace the first."""
    n = 8
    gate = threading.Barrier(n)
    real = exports.export_name

    def together(*a):
        got = real(*a)
        gate.wait(timeout=20)       # every one is about to choose its name
        return got
    monkeypatch.setattr(exports, "export_name", together)
    bodies = [_pptx_bytes() + bytes([i]) * 1000 for i in range(n)]
    with ThreadPoolExecutor(n) as pool:
        paths = list(pool.map(
            lambda b: write_export(tmp_path, "talk.pptx", _b64(b)), bodies))
    assert len(set(paths)) == n
    assert [p.read_bytes() for p in paths] == bodies
    assert sorted(p.name for p in tmp_path.iterdir()) == sorted(
        ["talk.pptx"] + [f"talk ({i}).pptx" for i in range(2, n + 1)])


def test_a_name_taken_after_it_was_looked_at_is_not_written_over(
        tmp_path, monkeypatch):
    """The same, one step at a time: the name looks free and is not."""
    (tmp_path / "talk.pptx").write_bytes(b"last week's")
    monkeypatch.setattr(Path, "exists", lambda self: False)
    p = write_export(tmp_path, "talk.pptx", _b64(_pptx_bytes()))
    assert p.name == "talk (2).pptx"
    assert (tmp_path / "talk.pptx").read_bytes() == b"last week's"


def test_a_folder_of_the_name_is_stepped_past(tmp_path):
    (tmp_path / "talk.pptx").mkdir()
    p = write_export(tmp_path, "talk.pptx", _b64(_pptx_bytes()))
    assert p.name == "talk (2).pptx"


def test_an_export_that_fails_leaves_no_half_file(tmp_path, monkeypatch):
    real = exports.create_free

    class Full:
        def __init__(self, f):
            self.f = f

        def __enter__(self):
            return self

        def __exit__(self, *a):
            self.f.close()

        def write(self, data):
            self.f.write(data[:5])
            raise OSError(28, "No space left on device")

    def full(*a):
        path, f = real(*a)
        return path, Full(f)
    monkeypatch.setattr(exports, "create_free", full)
    with pytest.raises(OSError, match="No space left"):
        write_export(tmp_path, "talk.pptx", _b64(_pptx_bytes()))
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("raw,want", [
    ("CON", "_CON"), ("nul", "_nul"), ("Com1", "_Com1"),
    ("LPT9", "_LPT9"), ("COM\xb9", "_COM\xb9"), ("CONOUT$", "_CONOUT$"),
    # whatever follows the first dot, and the space before it
    ("aux.v2", "_aux.v2"), ("prn .notes", "_prn .notes"),
    ("CON.", "_CON"), ("-nul-", "_nul"),
    # and the ones that only look like one
    ("CONcert", "CONcert"), ("COM10", "COM10"), ("my CON", "my CON"),
    ("console", "console"),
])
def test_a_name_windows_keeps_for_a_device_is_not_a_file_name(raw, want):
    """CON.pptx is the console and NUL.docx is nothing, whatever the
    extension, so a presentation of that name could not be exported on
    Windows. This is checked on every system, since the file may be taken to
    one."""
    import ntpath

    assert export_name(raw, ".pptx") == want + ".pptx"
    if hasattr(ntpath, "isreserved"):           # Python 3.13
        assert not ntpath.isreserved(want + ".pptx")


def test_the_device_names_are_pythons_own():
    import ntpath

    if not hasattr(ntpath, "isreserved"):
        pytest.skip("Python says which they are from 3.13")
    near = {d + n for d in ("COM", "LPT") for n in "0123456789\xb9\xb2\xb3"}
    for name in DEVICE_NAMES | near | {"CLOCK$", "CON1", "NULL"}:
        assert ntpath.isreserved(name + ".pptx") \
            == (name in DEVICE_NAMES), name


@pytest.mark.parametrize("raw,want", [
    ("../../etc/passwd", "etc-passwd.pptx"),
    ("C:\\Windows\\evil", "C-Windows-evil.pptx"),
    ("   ", "presentation.pptx"),
    ("talk. . .", "talk.pptx"),
    ('a<b>c:"d"|e?f*g', "a-b-c-d-e-f-g.pptx"),
])
def test_a_name_cannot_leave_the_folder(raw, want):
    assert export_name(raw, ".pptx") == want


def test_only_a_real_pptx_is_written(tmp_path):
    """One suffix: a route that wrote any suffix could put a script where
    a double-click runs it. And the bytes must be a ZIP, as a .pptx is."""
    with pytest.raises(ValueError, match="not a file Junoview exports"):
        write_export(tmp_path, "run.bat", _b64(b"echo hi"))
    with pytest.raises(ValueError, match="named like a .pptx but is not"):
        write_export(tmp_path, "talk.pptx", _b64(b"<html>not a zip</html>"))
    with pytest.raises(ValueError, match="arrived damaged"):
        write_export(tmp_path, "talk.pptx", "not base64 !!")
    with pytest.raises(ValueError, match="empty"):
        write_export(tmp_path, "talk.pptx", "")
    assert list(tmp_path.iterdir()) == []


def test_a_huge_export_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(exports, "EXPORT_CAP", 10)
    with pytest.raises(ValueError, match="over the"):
        write_export(tmp_path, "talk.pptx", _b64(_pptx_bytes()))
    assert EXPORT_CAP >= 64 * 1024 * 1024   # a real deck of pictures fits


def test_the_free_name_gives_up_rather_than_overwrite(tmp_path, monkeypatch):
    (tmp_path / "t.pptx").write_bytes(b"x")

    def taken(self, *a, **kw):
        raise FileExistsError(17, "File exists")
    monkeypatch.setattr(Path, "open", taken)
    with pytest.raises(FileExistsError, match="no free name"):
        create_free(tmp_path, "t.pptx")


def test_no_desktop_to_open_it_is_said_in_words(monkeypatch, tmp_path):
    def boom(*a, **kw):
        raise FileNotFoundError(2, "No such file or directory")
    monkeypatch.setattr(exports.subprocess, "Popen", boom)
    monkeypatch.setattr(exports.sys, "platform", "linux")
    with pytest.raises(ValueError, match="no program set up to open t.pptx"):
        reveal(tmp_path / "t.pptx", "open")


# ------------------------------------------------------------ the routes


@pytest.fixture
def server(tmp_path, monkeypatch):
    from junoview.server import routes
    from junoview.server.routes import _make_handler
    from junoview.server.state import _AppState

    out = tmp_path / "Downloads"
    out.mkdir()
    monkeypatch.setattr(routes, "export_folder", lambda: out)
    opened = []
    monkeypatch.setattr(routes, "reveal",
                        lambda p, how="open": opened.append((p.name, how)))
    root = tmp_path / "root"
    root.mkdir()
    state = _AppState(root)
    handler = _make_handler(state)
    return handler.__new__(handler), state, out, opened


def test_the_app_writes_it_and_can_open_what_it_wrote(server):
    h, state, out, opened = server
    got = h._export({"name": "ENSO seminar.pptx", "b64": _b64(_pptx_bytes())})
    assert got["name"] == "ENSO seminar.pptx"
    assert got["folder"] == "Downloads"
    assert (out / "ENSO seminar.pptx").read_bytes() == _pptx_bytes()
    assert h._reveal({"path": got["path"]}) == {"ok": True}
    assert h._reveal({"path": got["path"], "how": "folder"}) == {"ok": True}
    assert opened == [("ENSO seminar.pptx", "open"),
                      ("ENSO seminar.pptx", "folder")]


def test_it_opens_nothing_it_did_not_write(server, tmp_path):
    """/api/reveal hands a path to the operating system; held to this
    run's own exports, the page cannot use it to launch anything else."""
    h, state, out, opened = server
    other = tmp_path / "other.pptx"
    other.write_bytes(_pptx_bytes())
    with pytest.raises(ValueError, match="only a file Junoview exported"):
        h._reveal({"path": str(other)})
    with pytest.raises(ValueError, match="only a file Junoview exported"):
        h._reveal({"path": "C:\\Windows\\System32\\calc.exe"})
    assert opened == []


def test_the_routes_are_behind_the_token():
    """Every POST is token-guarded before it reaches a route, these two
    included -- the check is once, at the top of do_POST."""
    src = Path(__import__("junoview.server.routes", fromlist=["x"]).__file__)
    text = src.read_text(encoding="utf-8")
    post = text.split("        def do_POST(self):")[1]
    assert post.index("if not self._authed(query):") < post.index(
        'elif url.path == "/api/export":')
    assert 'elif url.path == "/api/reveal":' in post


# -------------------------------------------------------------- the page


def test_the_app_sends_it_to_the_server_and_the_browser_explains(out):
    body = out.split("  function pptxDeliver(blob,fname,msg){")[1] \
        .split("\n  }\n")[0]
    assert "    if(APP.mode==='app'&&APP.api){" in body
    assert "        return APP.api('/api/export',{name:fname," in body
    assert "[['Open it',function(){reveal('open');}]," in body
    # the server failing is not the export failing
    assert "        pptxDownload(blob,fname);" in body
    # once, on Windows, where Protected View is
    assert "    var windows=/Windows/i.test(String(navigator.userAgent||''));" in body
    assert "    if(windows&&lsGet(PV_TOLD_KEY)!=='1'){" in body
    assert "[['Why?',function(){pptxProtectedHelp(app);}]]" in body
    # a Word file names Word
    assert "var app=/\\.docx$/i.test(fname)?'Word':'PowerPoint';" in body
    help_ = out.split("  function pptxProtectedHelp(app){")[1] \
        .split("\n  }\n")[0]
    assert "Trusted Locations" in help_ and "Unblock" in help_
    save = out.split("  function pptxSave(spec,note,fitted,pg){")[1] \
        .split("\n  }\n")[0]
    assert "    pptxDeliver(out.blob,fname,msg);" in save
    assert "a.download=" not in save


def test_the_help_says_so_too():
    help_html = assets.help_html()
    assert "Protected View" in help_html
    assert "Trusted Locations" in help_html
