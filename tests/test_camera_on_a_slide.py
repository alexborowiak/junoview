"""A camera on a slide: Insert > Camera.

An object of kind `camera` stores only its box and `flipH`. Its picture is
the computer's camera on the slide on screen; anywhere else it is a box
that says Camera. These checks hold the format, the door, the face's words
for each way the camera can fail, and that saving keeps the object.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

from helpers_js import js_engine, lift_fn
from junoview import assets
from junoview.notebook import deck_schema
from junoview.notebook.deck_schema import validate_deck
from junoview.notebook.presentations import as_presentations

CAMERA = {"k": "camera", "x": 64, "y": 53, "w": 32, "h": 42.67, "flipH": 1}
DOC = Path(__file__).resolve().parent.parent / "DECK-FORMAT.md"


def test_a_camera_is_a_documented_kind_and_a_deck_with_one_is_good():
    assert "camera" in deck_schema.ANNOT_KINDS
    assert "| `camera` |" in DOC.read_text(encoding="utf-8")
    deck = {"name": "talk", "slides": [{"layout": "blank",
                                        "annots": [CAMERA]}]}
    assert validate_deck(deck) == []


def test_saving_keeps_a_camera_as_it_was():
    out = as_presentations([{"name": "talk", "slides": [
        {"layout": "blank", "annots": [dict(CAMERA)]}]}])
    assert out[0]["slides"][0]["annots"] == [CAMERA]


def test_the_face_says_why_there_is_no_picture():
    eng = js_engine()
    if eng is None:
        pytest.skip("no JS engine")
    cmd, env = eng
    src = (lift_fn(assets.deck_js(), "camSays") + "\nconsole.log(JSON."
           "stringify(['NotAllowedError','NotFoundError','NotReadableError',"
           "'none','Odd'].map(camSays)));")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "cam.js"
        p.write_text(src, encoding="utf-8")
        r = subprocess.run(cmd + [str(p)], capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=60)
    assert r.returncode == 0, r.stderr[:1000]
    said = json.loads(r.stdout.strip().splitlines()[-1])
    assert "not allowed" in said[0] and "site settings" in said[0]
    assert said[1] == "No camera was found on this computer."
    assert "in use by another program" in said[2]
    assert said[3] == "This browser cannot use a camera here."
    assert said[4] == "The camera could not start."


def test_the_door_is_on_insert_beside_web_page():
    html = assets.deck_html()
    media = html.split('id="et-media"')[1].split('<span class="rbn-lab">')[0]
    assert 'id="et-web"' in media and 'id="et-camera"' in media
    assert media.index('id="et-web"') < media.index('id="et-camera"')
    assert '<i data-ic="camera"></i><span>Camera</span>' in media
    deck = assets.deck_js()
    assert "camBoot();" in deck
    # drawn by the slide's renderer, mirrored by Flip, small in a thumbnail
    assert "placeAnnot(camBoxEl(layer,s,a,i,editing));" in deck
    assert "rect:1,video:1,camera:1}" in deck
    assert "a.k==='video'||a.k==='web'||a.k==='camera'" in deck


def test_the_camera_is_asked_for_on_the_slide_on_screen_only():
    body = assets.deck_js().split("function camBoxEl(")[1].split(
        "\n  }\n")[0]
    assert "if(stage&&stage.contains(layer)) camLive(d,face,said);" in body
    # and its stream stops once no camera box is on screen
    stop = assets.deck_js().split("function camStopSoon(")[1].split(
        "\n  }\n")[0]
    assert "getTracks().forEach(function(t){t.stop();})" in stop


def test_a_pptx_gets_a_box_that_says_camera():
    deck = assets.deck_js()
    branches = [p.split("} else if(")[0]
                for p in deck.split("} else if(a.k==='camera'){")[1:]]
    branch = next(b for b in branches if "items.push(" in b)
    assert "text:'Camera',geom:'rect'" in branch
    assert "note.cam=(note.cam||0)+1;" in branch
