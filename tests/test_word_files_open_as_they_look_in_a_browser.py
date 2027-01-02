"""A Word file opens as a logbook that looks as it does in Word, in a browser.

What a document's styles say (lists, numbered headings, alignment, a new page,
bold and colour) is as good as what its paragraphs say themselves; hidden
words stay hidden, words moved with changes tracked are both a deletion and an
insertion, and letters of the Symbol font are the Greek they show; a picture
keeps its turn, its mirroring, its crop and the shape Word stretched it to,
and one in a table's cell lies over that cell. A shape or text box keeps its
fill, outline, room and height, in the theme's colours where it names those.

Opt-in: set ``JUNOVIEW_BROWSER_TESTS=1``.
"""

from __future__ import annotations

import base64
import os
import time

import pytest

import test_logbook_word_features_in_a_browser as _word
from word_file import THEME, docx, p, picture, run, shape, table

site = _word.site
page = _word.page

pytestmark = pytest.mark.skipif(
    os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1",
    reason="set JUNOVIEW_BROWSER_TESTS=1 for real-browser checks")

LONG = ("Each station was compared with its neighbours before the mean was "
        "taken, so that one faulty sensor could not carry the result. ")
PARAS = """() => [...document.querySelectorAll('.lb-live .lb-tx>p')].map(p=>({
  t:p.textContent.replace(/\\u200b/g,''),h:p.innerHTML,
  st:p.getAttribute('data-st')||'',al:p.getAttribute('data-al')||'',
  list:p.getAttribute('data-list')||'',lvl:+p.getAttribute('data-lvl')||0,
  pb:p.getAttribute('data-pb')||'',sa:p.getAttribute('data-sa'),
  no:p.getAttribute('data-hno')||''}))"""
PICS = """() => SemApp.deckPres().slides.flatMap((s,i)=>s.annots.filter(
  a=>a.k==='image').map(a=>({...a,src:a.src.length,page:i})))"""


def _open(pg, body, says="", **more):
    """The file opened; ``says`` words of the question asked first."""
    name = f"w{time.time_ns()}"
    pg.evaluate("""([b64,n]) => {const s=atob(b64);
      SemApp.deckImportDocx(new File([Uint8Array.from(s,c=>c.charCodeAt(0))],
      n+'.docx'));}""", [base64.b64encode(docx(body, **more)).decode(), name])
    if says:
        pg.wait_for_function("""w => [...document.querySelectorAll('.ask-dlg')]
          .some(d=>d.textContent.includes(w))""", arg=says, timeout=15000)
        pg.evaluate("""() => [...document.querySelectorAll('.ask-dlg button')]
          .find(b=>b.textContent.trim()==='Open it').click()""")
    pg.wait_for_function("n => SemApp.deckPres().name===n", arg=name, timeout=20000)
    time.sleep(1.2)
    return pg.evaluate(PARAS)


def test_lists_alignment_and_new_pages_come_from_the_styles(page):
    pg, _, errors = page
    ps = _open(pg, p("Introduction", "Heading1") + p(LONG) + p("Aims", "Heading2")
               + p("To the left by hand", ppr='<w:jc w:val="left"/>')
               + p("One", "ListBullet") + p("Two", "ListBullet")
               + p("Deeper", "ListBullet2") + p("Step", "ListNumber")
               + p(LONG, "Extract") + p("Method", "Heading1"))
    by = {q["t"].strip(): q for q in ps}
    assert by["Introduction"]["al"] == "c" and by["Aims"]["al"] == ""
    assert by[LONG.strip()]["al"] == "j" and by["To the left by hand"]["al"] == ""
    # its first page is begun already; the next chapter starts one
    assert not by["Introduction"]["pb"] and by["Method"]["pb"] == "1"
    assert pg.evaluate("SemApp.deckPres().slides.length") == 2
    assert [by[t]["list"] for t in ("One", "Two", "Step")] == [
        "bullet", "bullet", "number"]
    assert by["Deeper"]["list"] and by["Deeper"]["lvl"] == 1
    # no room between two items of one list; to another's the usual 8 points,
    # the 2.2 a page has round a list's items among them
    assert by["One"]["sa"] == "0" and by["Two"]["sa"] == "5.8"
    extract = [q for q in ps if q["t"] == LONG][-1]
    assert extract["lvl"] == 2 and "<i>" in extract["h"] and not extract["list"]
    assert not errors, errors


def test_the_numbers_of_headings(page):
    pg, _, errors = page
    ps = _open(pg, p("First", "Heading1") + p("Inner", "Heading2")
               + p("Second", "Heading1") + p("Again", "Heading2"))
    # all of them, and as ours would be: the logbook numbers its headings
    assert [q["no"] for q in ps] == ["1", "1.1", "2", "2.1"]
    assert [q["t"] for q in ps] == ["First", "Inner", "Second", "Again"]
    ps = _open(pg, p("Preface", "Unnumbered") + p("First", "Heading1")
               + p("Inner", "Heading2"))
    # one with none: the others keep theirs, as words
    assert not pg.evaluate("SemApp.deckPres().lbhn")
    assert [q["t"].split() for q in ps] == [["Preface"], ["1", "First"],
                                            ["1.1", "Inner"]]
    assert ps[1]["st"] == "h1" and not ps[1]["list"]
    assert not errors, errors


def test_words_look_as_their_styles_say(page):
    pg, _, errors = page
    strong, emph = ('<w:rStyle w:val="Strong"/>', '<w:rStyle w:val="Emphasis"/>')
    ps = _open(pg, p(run("Plain ") + run("strong", strong))
               + p(run("Leaning ") + run("upright", emph), "Extract")
               + p(run("Key ") + run("light", '<w:b w:val="0"/>'), "Key")
               + p("shout it", "Shout")
               + p(run("a link", '<w:rStyle w:val="Hyperlink"/>')))
    assert ps[0]["h"] == "Plain <b>strong</b>"
    assert ps[1]["h"] == "<i>Leaning </i>upright"
    assert "<b>" in ps[2]["h"].split("light")[0]
    assert "<b>" not in ps[2]["h"].split("Key")[1].split("</b>", 1)[1]
    assert ps[2]["h"].count("rgb(192, 111, 47)") == 2 and "1.167em" in ps[2]["h"]
    # words in capitals are as they were typed, and drawn as capitals
    assert ps[3]["t"] == "shout it"
    assert '"tcs":"all"' in ps[3]["h"].replace("&quot;", '"')
    assert ps[4]["h"] == "a link"          # a link's look is the logbook's
    assert not errors, errors


def test_symbols_moved_and_hidden_words(page):
    pg, _, errors = page
    sym = '<w:r><w:sym w:font="{}" w:char="{}"/></w:r>'
    who = 'w:id="9" w:author="Ann" w:date="2026-01-02T03:04:05Z"'
    ps = _open(pg, p(run("5 ") + sym.format("Symbol", "F06D") + run("m ")
                     + sym.format("Symbol", "F0B1")
                     + run("ab", '<w:rFonts w:ascii="Symbol" w:hAnsi="Symbol"/>')
                     + sym.format("Wingdings", "F0FC"))
               + p(run("Seen ") + run("secret ", "<w:vanish/>") + run("words"))
               + p(run("Stays. ") + f"<w:moveFrom {who}>{run('Moves.')}</w:moveFrom>")
               + p(run("Here: ") + f"<w:moveTo {who}>{run('Moves.')}</w:moveTo>"),
               says="1 hidden passage")
    assert ps[0]["t"] == "5 \u03bcm \u00b1\u03b1\u03b2\u2713"
    assert ps[1]["t"] == "Seen words"
    assert '<del data-a="Ann"' in ps[2]["h"] and '<ins data-a="Ann"' in ps[3]["h"]
    assert ps[2]["t"] == "Stays. Moves." and ps[3]["t"] == "Here: Moves."
    assert not errors, errors


def test_a_header_set_by_its_style_or_a_tab(page):
    pg, _, errors = page
    tab = "<w:r><w:tab/></w:r>"
    _open(pg, p("Words"), header=p(tab + run("Middle"), "Header"),
          footer=p(tab + tab + run("Right"), "Header"))
    got = pg.evaluate("[SemApp.deckPres().head,SemApp.deckPres().foot]")
    assert [(g["text"], g.get("align")) for g in got] == [
        ("Middle", "center"), ("Right", "right")]
    _open(pg, p("Words"), header=p("By style", "Middle"))
    assert pg.evaluate("SemApp.deckPres().head.align") == "center"
    # a page number in a frame in the middle, over an empty line set right
    number = "".join(
        f"<w:r>{x}</w:r>" for x in (
            '<w:fldChar w:fldCharType="begin"/>',
            "<w:instrText> PAGE </w:instrText>",
            '<w:fldChar w:fldCharType="separate"/>', "<w:t>1</w:t>",
            '<w:fldChar w:fldCharType="end"/>'))
    _open(pg, p("Words"), footer=p(
        number, ppr='<w:framePr w:hAnchor="margin" w:xAlign="center" w:y="1"/>')
        + p(ppr='<w:jc w:val="right"/>'))
    foot = pg.evaluate("SemApp.deckPres().foot")
    assert (foot["text"], foot["align"]) == ("{n}", "center")
    assert not errors, errors


def test_a_picture_keeps_its_turn_crop_and_shape(page):
    pg, _, errors = page
    _open(pg, p("Pictures") + p(
        picture("wide", 160, 80, ' rot="1800000"', at=(60, 330))
        + picture("wide", 160, 80, ' flipH="1"', at=(60, 520))
        + picture("wide", 120, 80, "", '<a:srcRect l="25000"/>', at=(320, 520))
        + picture("wide", 160, 40, at=(320, 330))
        # a phone's photo: Word turns its frame, a browser the photo
        + picture("phone", 160, 80, ' rot="5400000"', at=(60, 640))
        + picture("phone", 160, 80, at=(320, 640))))
    turned, flipped, cut, flat, phone, asleep = pg.evaluate(PICS)
    assert turned["rot"] == 30 and "stretch" not in turned
    assert flipped["flipH"] == 1 and "rot" not in flipped
    assert cut["win"] == {"x": 25, "y": 0, "w": 75, "h": 100}
    assert abs(cut["w"] - 120 / 595.3 * 100) < 0.05 and "crop" not in cut
    assert flat["stretch"] == 1
    # upright where Word shows it, its frame tall: 80 by 160 on one middle
    assert "rot" not in phone and "stretch" not in phone
    assert abs(phone["w"] - 80 / 595.3 * 100) < 0.05
    assert abs(phone["x"] - 100 / 595.3 * 100) < 0.05
    assert abs(phone["y"] - 600 / 841.9 * 100) < 0.05
    # and on its side where Word shows it so
    size = pg.evaluate("""() => {const a=SemApp.deckPres().slides[0].annots
      .filter(a=>a.k==='image').slice(-2);return Promise.all(a.map(x=>new Promise(
      y=>{const i=new Image();i.onload=()=>y([i.naturalWidth,i.naturalHeight]);
      i.src=x.src})))}""")
    assert size == [[16, 32], [32, 16]] and "rot" not in asleep
    assert not errors, errors


def test_pictures_in_a_table_lie_over_their_cells(page):
    pg, _, errors = page
    mid = '<w:jc w:val="center"/>'
    _open(pg, p(LONG) + table([
        [p(picture("wide", 150, 75), ppr=mid) + p("(a) under it"),
         p("Words over it") + p(picture("photo", 150, 75))],
        [p("Left") + p(picture("wide", 90, 45) + picture("photo", 90, 45)),
         p("Only words")]]) + p("After") + p(LONG))
    pics = pg.evaluate(PICS)
    assert [a["wrap"] for a in pics] == ["front"] * 4
    # each inside its cell, and clear of the cell's words
    got = pg.evaluate("""() => {const k=[0,1,2,2],out=[];
      const td=[...document.querySelectorAll('.lb-live .lb-tx span[data-td]')];
      const im=[...document.querySelectorAll('.an-item.an-image,.an-item')].filter(
        e=>e.querySelector('img')&&!e.closest('#lb-pics,.dt-row'));
      k.forEach((c,i)=>{const b=td[c].getBoundingClientRect(),
        p=im[i].getBoundingClientRect(),r=document.createRange();
        r.selectNodeContents(td[c]);const w=[...r.getClientRects()].filter(
          q=>q.width>2);
        out.push({in:p.left>=b.left-1&&p.right<=b.right+1&&p.top>=b.top-1
          &&p.bottom<=b.bottom+1,off:(p.left+p.right-b.left-b.right)/2,
          clear:w.every(q=>q.bottom<=p.top+2||q.top>=p.bottom-2),
          over:w.every(q=>q.bottom<=p.top+2)});});
      return out;}""")
    assert all(g["in"] and g["clear"] for g in got), got
    assert abs(got[0]["off"]) < 3 and got[1]["off"] < -10
    assert not got[0]["over"] and got[1]["over"] and got[2]["over"]
    assert not errors, errors


def test_a_picture_first_in_its_paragraph_stays_first(page):
    pg, _, errors = page
    br = "<w:r><w:br/></w:r>"
    ps = _open(pg, p(picture("wide", 100, 50) + br + run("Words after it"))
               + p(run("Words before it ") + picture("photo", 100, 50))
               + p(picture("wide", 100, 50), ppr="<w:pageBreakBefore/>"))
    pics = [a["oid"] for a in pg.evaluate(PICS)]
    lines = pg.evaluate("""() => [...document.querySelectorAll(
      '.lb-live .lb-tx>p')].map(p=>p.getAttribute('data-obj')||p.textContent)""")
    # (a logbook keeps a line to type on after a picture that ends it)
    assert lines == [pics[0], "Words after it", "Words before it ", *pics[1:], ""]
    assert ps[0]["al"] == "" and ps[4]["pb"] == "1"
    assert not errors, errors


def test_a_floating_picture_goes_by_its_own_paragraph_past_a_caption(page):
    pg, _, errors = page
    # a caption goes with its picture, and is no paragraph of the text here
    v = '<wp:positionV relativeFrom="%s">'
    near = picture("wide", 60, 30, at=(400, 0)).replace(v % "page", v % "paragraph")
    _open(pg, p(picture("wide", 200, 100), "Middle")
          + p("Figure 1. A caption.", "Caption") + p(LONG)
          + p(run("Beside it. ") + near) + p(LONG) + p(LONG))
    off = pg.evaluate("""() => {const p=[...document.querySelectorAll(
        '.lb-live .lb-tx>p')].find(p=>/^Beside it/.test(p.textContent)),
      a=SemApp.deckPres().slides[0].annots.find(a=>a.k==='image'&&a.w<15),
      c=document.querySelector('.lb-body.lb-live')._lb,
      t=p.parentNode.getBoundingClientRect().top;
      return (p.getBoundingClientRect().top-t)/c.k+c.by-a.y/100*c.H;}""")
    assert abs(off) < 8
    assert not errors, errors


def test_shapes_and_text_boxes_keep_their_look(page):
    pg, _, errors = page
    centred = '<w:jc w:val="center"/>'
    white = '<a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill>'
    _open(pg, p("Shapes") + p(
        shape((72, 110), p("Blue", ppr=centred))
        # one word black by hand on a paler accent, its outline dashed
        + shape((220, 110), p(run("Pale", '<w:color w:val="000000"/>'),
                              ppr=centred),
                sp='<a:solidFill><a:schemeClr val="accent2"><a:lumMod val="40000"/>'
                '<a:lumOff val="60000"/></a:schemeClr></a:solidFill><a:ln w="38100">'
                '<a:solidFill><a:srgbClr val="C00000"/></a:solidFill>'
                '<a:prstDash val="sysDash"/></a:ln>')
        + shape((370, 110), prst="ellipse",
                sp='<a:solidFill><a:srgbClr val="2F9E44"><a:alpha val="50000"/>'
                '</a:srgbClr></a:solidFill><a:ln><a:noFill/></a:ln>')
        # a text box as Word draws it, one with nothing round its words, and
        # one that grows with them
        + shape((72, 250), p("Boxed"), sp=white + '<a:ln w="6350"><a:solidFill>'
                '<a:prstClr val="black"/></a:solidFill></a:ln>', style="", box=True,
                body='<wps:bodyPr lIns="360000" anchor="b"/>')
        + shape((220, 250), p("Bare"), sp="<a:noFill/><a:ln><a:noFill/></a:ln>",
                style="", box=True, body="<wps:bodyPr/>")
        + shape((370, 250), p("Grows"), sp=white, style="", box=True,
                body="<wps:bodyPr><a:spAutoFit/></wps:bodyPr>")
        # a cover page's title, a field in a box; a table is its cells' lines
        + shape((72, 350), "<w:sdt><w:sdtContent>" + p("A title")
                + "</w:sdtContent></w:sdt>" + table([[p("one"), p("two")]])
                + p(""), sp=white, style="", box=True, body="<wps:bodyPr/>")),
        says="1 table in a text box, kept as lines", theme=THEME)
    got = {a.get("text") or a["shape"]: a for a in pg.evaluate(
        "SemApp.deckPres().slides[0].annots.filter(a=>!a.flow)")}
    blue, pale, see, boxed, bare, grows = (
        got[k] for k in ("Blue", "Pale", "ellipse", "Boxed", "Bare", "Grows"))
    assert (blue["shape"], blue["fillc"], blue["color"]) == (
        "rect", "#156082", "#ffffff")
    assert blue["bdc"] == "#042433" and blue["align"] == "center"
    assert blue["va"] == "m" and abs(blue["fh"] - 50 / 841.9 * 100) < 0.05
    # what all of a shape's words have is the shape's own
    assert (pale["fillc"], pale["color"]) == ("#f6c6ad", "#000000")
    assert "html" not in pale
    assert (pale["bdc"], pale["bds"]) == ("#c00000", "dash")
    assert abs(pale["bw"] - 3 / 841.9 * 720) < 0.06
    assert (see["fillc"], see["bgop"], see["color"]) == ("#2f9e44", 0.5, "none")
    assert "shape" not in boxed and boxed["bgc"] == "#ffffff"
    assert (boxed["bdc"], boxed["va"]) == ("#000000", "b") and boxed["fh"] > 5.9
    assert abs(boxed["ins"][0] - 10 / 297 * 100) < 0.02
    assert bare["bg"] == 0 and bare["bdc"] == "none"
    assert "fh" not in grows and "h" not in grows
    assert any(k.split() == ["A", "title", "one", "two"] for k in got)
    # the document's own typeface, not a presentation's
    assert {a.get("font") for a in got.values() if a["k"] == "text"} == {blue["font"]}
    assert not errors, errors
