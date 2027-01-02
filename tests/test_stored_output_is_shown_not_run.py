"""HTML a notebook stored is shown, not run.

A table, a Dataset's repr, a picture or a styled summary goes into the page
byte for byte when nothing in it could run, and without its event handlers,
``javascript:`` addresses, scripts and embeds when something could. The
outputs that are meant to run (a Plotly, Bokeh, Altair or Folium figure, a
matplotlib animation, a YouTube frame: whatever has a <script> or an
<iframe> of its own) are left as they are, unless the notebook is from
someone else, in which case they wait for confirmation.
"""

from __future__ import annotations

import html.parser
import json
import re
import time
from pathlib import Path

import pytest

from junoview.notebook import outputs
from junoview.notebook.outputs import render_outputs

EXAMPLE = (Path(__file__).resolve().parent.parent / "examples"
           / "example_climate_analysis.ipynb")


def _out(markup: str, mime: str = "text/html"):
    got = render_outputs([{"output_type": "display_data",
                           "data": {mime: markup}}])
    assert len(got) < 2
    # (one with nothing in it to look at is no output)
    return got[0] if got else outputs.RenderedOutput("html", "")


class _Seen(html.parser.HTMLParser):
    """What a page would find in a fragment that could run."""

    def __init__(self, markup: str) -> None:
        super().__init__(convert_charrefs=True)
        self.bad: list[str] = []
        self.tags: list[str] = []
        self.feed(markup)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        if tag in ("script", "iframe", "frame", "object", "embed", "applet",
                   "base") or tag == "meta" and "http-equiv" in dict(attrs):
            self.bad.append(tag)
        for k, v in attrs:
            v = re.sub(r"[\x00-\x20]", "", v or "").lower()
            if k.startswith("on") or "javascript:" in v:
                self.bad.append(k)

    handle_startendtag = handle_starttag


# ---------------------------------------------------------------------------
# what shows is shown exactly
# ---------------------------------------------------------------------------

PANDAS = """<div>
<style scoped>
    .dataframe tbody tr > th:only-of-type { vertical-align: middle; }
</style>
<table border="1" class="dataframe">
  <thead><tr style="text-align: right;"><th></th><th>a &lt; b</th></tr></thead>
  <tbody><tr><th>0</th><td>javascript: the good parts, one = 1</td></tr></tbody>
</table>
<p>1 rows × 2 columns</p>
</div>"""

STYLER = """<style type="text/css">
#T_1a_row0_col0 { background: linear-gradient(90deg, #d65f5f 50%, white 50%); }
</style>
<table id="T_1a"><tr><td id="T_1a_row0_col0" class="data row0 col0" ><a \
href="https://example.com/?a=1&b=2" target="_blank">x</a></td></tr></table>"""

DASK = """<table><tr><td>
<svg width="170" height="170" style="stroke:rgb(0,0,0);stroke-width:1" >
  <!-- Horizontal lines -->
  <line x1="0" y1="0" x2="120" y2="0" style="stroke-width:2" />
  <polygon points="0.0,0.0 120.0,0.0" style="fill:#ECB172A0;stroke-width:0"/>
</svg></td></tr></table>"""

SKLEARN = """<style>#sk-container-id-1 {color: black;}</style>\
<div id="sk-container-id-1"><div class="sk-container" hidden>\
<input class="sk-toggleable__control" id="sk-estimator-id-1" type="checkbox" \
checked><label for="sk-estimator-id-1">LinearRegression</label></div></div>"""

MPL_SVG = """<?xml version="1.0" encoding="utf-8" standalone="no"?>
<!DOCTYPE svg PUBLIC "-//W3C//DTD SVG 1.1//EN"
  "http://www.w3.org/Graphics/SVG/1.1/DTD/svg11.dtd">
<svg xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 460 345">
 <defs><style type="text/css">*{stroke-linejoin: round}</style></defs>
 <g id="line2d_1"><defs><path id="m1" d="M 0 0 L 0 3.5"/></defs>
  <use xlink:href="#m1" x="73" y="307"/></g>
</svg>"""


@pytest.mark.parametrize("markup", [
    PANDAS, STYLER, DASK, SKLEARN,
    '<a download="d.csv" href="data:text/csv;base64,YSxi">Download CSV</a>',
    '<audio controls="controls"><source src="data:audio/wav;base64,UklG" '
    'type="audio/wav" /></audio>',
    '<embed src="data:application/pdf;base64,JVBERi0=" width="600" '
    'type="application/pdf">',
    '<details open><summary>Cluster Info</summary><p>2 workers</p></details>',
    '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8"/>\n'
    '<style>#gt thead > tr { color: red; }</style>\n</head>\n<body><table '
    'id="gt"><tr><td>1</td></tr></table></body>\n</html>',
], ids=["pandas", "styler", "dask", "sklearn", "download", "audio", "pdf",
        "details", "document"])
def test_a_repr_is_kept_byte_for_byte(markup):
    assert markup in _out(markup).payload


def test_a_picture_is_kept_byte_for_byte():
    assert MPL_SVG in _out(MPL_SVG, "image/svg+xml").payload


def test_the_examples_datasets_are_kept_byte_for_byte():
    nb = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    found = 0
    for cell in nb["cells"]:
        for o in cell.get("outputs", []):
            if "text/html" in o.get("data", {}):
                markup = outputs.as_text(o["data"]["text/html"])
                got = _out(markup)
                assert got.has_xarray and markup in got.payload
                found += 1
    assert found


# ---------------------------------------------------------------------------
# what would run is taken away, whatever it is in
# ---------------------------------------------------------------------------

#: each is live in a browser (or was) as it stands
HOSTILE = [
    '<img src=x onerror=alert(1)>',
    '<img src="x"onerror="alert(1)">',
    '<IMG SRC=x OnErRoR\n=\nalert(1)>',
    '<img src=x onerror=alert(1) ',
    '<svg onload=alert(1)></svg>',
    '<details open ontoggle=alert(1)>x</details>',
    '<input autofocus onfocus=alert(1)>',
    '<a href="javascript:alert(1)">x</a>',
    '<a href="java&#115;cript:alert(1)">x</a>',
    '<a href=" \x01java\nscript&colon;alert(1)">x</a>',
    '<svg><a xlink:href="javascript:alert(1)"><text>x</text></a></svg>',
    '<svg><a><animate attributeName=href values="javascript:alert(1)"/></a>'
    '</svg>',
    '<form action="javascript:alert(1)"><input type=submit></form>',
    '<button formaction="javascript:alert(1)">x</button>',
    '<object data="javascript:alert(1)"></object>',
    '<object data="data:text/html,x"></object>',
    '<embed src="javascript:alert(1)">',
    '<meta http-equiv=refresh content="0;url=https://example.com/">',
    '<base href="https://example.com/">',
    # ...and these hide it where one reader sees text and another markup
    '<svg><style><img src=x onerror=alert(1)></style></svg>',
    '<style></style><img title="</style><img src=x onerror=alert(1)>">',
    '<noscript><p title="</noscript><img src=x onerror=alert(1)>"></noscript>',
    '<textarea><p title="</textarea><img src=x onerror=alert(1)>"></textarea>',
    '<!--><img src=x onerror=alert(1)>-->',
    '<!-- --!><img src=x onerror=alert(1)> -->',
    '<![CDATA[><img src=x onerror=alert(1)>]]>',
    '<math><mtext><table><mglyph><style><!--</style>'
    '<img title="--&gt;&lt;img src=1 onerror=alert(1)&gt;">',
    '<a " > <img title=\'> " onerror=alert(1) x=\'>',
]


@pytest.mark.parametrize("bad", HOSTILE, ids=range(len(HOSTILE)))
@pytest.mark.parametrize("around", [
    "%s", '<table class="dataframe"><tr><td>%s</td></tr></table>',
    "<div class='xr-wrap'>%s</div>", "<div class='folium-map'></div>%s"],
    ids=["html", "pandas", "xarray", "container"])
def test_nothing_in_shown_html_runs(bad, around):
    payload = _out(around % bad).payload
    assert outputs._is_inert(payload), payload
    assert not _Seen(payload).bad, payload


@pytest.mark.parametrize("bad", HOSTILE + [
    '<svg><script>alert(1)</script></svg>',
    '<svg><script href="data:text/javascript,alert(1)"/></svg>',
    '<svg><foreignObject><iframe srcdoc="x"></iframe></foreignObject></svg>',
    '<svg><use href="data:image/svg+xml;base64,PHN2Zz4="/></svg>',
], ids=range(len(HOSTILE) + 4))
def test_nothing_in_a_stored_picture_runs(bad):
    payload = _out(bad, "image/svg+xml").payload
    assert outputs._is_inert(payload), payload
    assert not _Seen(payload).bad, payload


def test_what_is_taken_away_is_all_that_is():
    got = _out('<div id="a" onclick="f()" style="color:red">one &amp; <b '
               'class=x>two</b><br/><!-- c --> <input disabled></div>')
    assert got.payload == (
        '<div class="rich ot-result"><div id="a" style="color:red">one &amp; '
        '<b class="x">two</b><br/> <input disabled=""></div></div>')
    svg = _out('<svg viewBox="0 0 1 1" onload="f()"><style>a &gt; b '
               '{content:"<"}</style><path d="M 0 0"/></svg>',
               "image/svg+xml").payload
    assert 'viewbox="0 0 1 1"' in svg and '<path d="M 0 0"/>' in svg
    assert 'content:"\\3c "' in svg


@pytest.mark.parametrize("loose", [
    "<!-- x >", "</p a='>", "<a title='>", "<b", "<a b=c d", "1 < 2",
    '<a title="x"class="y">', '<a b= >', "<p title='<'>"])
def test_only_markup_read_one_way_is_kept_as_it_is(loose):
    """A comment, quote or tag left open would take in what the page puts
    after it, and a "<" in an attribute or a comment is markup to some."""
    assert not outputs._is_inert(loose)
    assert outputs._is_inert(outputs._inert(loose))


def test_markup_that_cannot_be_read_is_shown_as_text(monkeypatch):
    """(An older Python's parser raises on "<![odd[".)"""
    def odd(self, fragment):
        raise AssertionError("unknown status keyword")
    monkeypatch.setattr(outputs._Quieter, "text", odd)
    assert "&lt;img onerror=f()&gt;" in _out("<img onerror=f()>").payload


def test_a_hostile_length_is_read_in_a_moment():
    t = time.perf_counter()
    for part in ("<", "<a ", '<a "', "<!--", "<a b=", "<a x=y/", "<a x ='",
                 "&#", "j a v a"):
        outputs._inert(part * 3000 + " onclick=f()")
    outputs._inert("<a" + " " * 30000 + "onclick=f()")
    assert time.perf_counter() - t < 10


@pytest.mark.parametrize("bad", [
    "<script>" * 20000, "<title>" * 20000, "<!-- " * 20000,
    "<style>&" + "amp;" * 60000 + "lt;img src=x onerror=f()>",
    "<style>a" + "," * 60000 + "{}", "<style>" + "(" * 60000,
    "<style>@media x{" * 20000, "<link " * 20000,
], ids=range(8))
def test_a_hostile_output_is_read_in_a_moment_too(bad):
    t = time.perf_counter()
    _out(bad + "<p>x</p>")
    assert time.perf_counter() - t < 5


def test_a_number_too_long_to_be_a_colour_is_none():
    pre = '<pre class="stream ot-print">'
    got = render_outputs([{"output_type": "stream", "name": "stdout",
                           "text": f"\x1b[{'9' * 5000}mred\x1b[31mred"}])
    assert got[0].payload == (
        f'{pre}red<span class="ansi-red">red</span></pre>')


def test_a_stylesheet_with_half_a_letter_in_it_is_read():
    got = _out('<style>p::after{content:"\ud83d"}</style><p>x</p>')
    assert "data-jvcss" in got.payload and "<p>x</p>" in got.payload


# ---------------------------------------------------------------------------
# what is meant to run is as it was
# ---------------------------------------------------------------------------

LIVE = {
    "plotly": '<div><script type="text/javascript">window.PlotlyConfig = {};'
              '</script><div id="g" class="plotly-graph-div"></div><script '
              'type="text/javascript">Plotly.newPlot("g",[])</script></div>',
    "bokeh": '<div id="d0" data-root-id="p1" style="display: contents;"></div>'
             '<script type="text/javascript">(function(root){Bokeh.embed'
             '})(window);</script>',
    "vega": '<div id="altair-viz-1"></div><script type="text/javascript">'
            '(function(spec){vegaEmbed("#altair-viz-1", spec)})({});</script>',
    "folium": '<div style="width:100%;"><iframe src="about:blank" onload='
              '"this.contentDocument.open();" data-html="PGh0bWw+" '
              'allowfullscreen></iframe><!-- folium --></div>',
    "widget": '<script language="javascript">class Animation{}</script><div '
              'class="animation"><input type="range" oninput="anim1.set_frame'
              '(parseInt(this.value));"><button onclick="anim1.play_animation'
              '()">Play</button></div>',
}


@pytest.mark.parametrize("lib", LIVE)
def test_a_live_embed_is_kept_whole(lib):
    got = _out(LIVE[lib])
    assert got.has_interactive and got.pt == lib
    whole, _ = outputs._defuse_scripts(LIVE[lib])
    assert whole in got.payload
    assert "<script>" not in got.payload        # run by the page, on mount


def test_a_frame_is_kept():
    got = _out('<iframe width="400" src="https://www.youtube.com/embed/x" '
               'frameborder="0" allowfullscreen></iframe>')
    assert got.has_interactive and "youtube.com/embed/x" in got.payload


@pytest.mark.parametrize("also", ["<p>an xarray figure, xr-1</p>", PANDAS])
def test_a_plot_beside_a_table_is_a_plot(also):
    """One that mentioned xarray was taken for a Dataset, its script neither
    run by the page nor stopped."""
    got = _out(also + LIVE["plotly"])
    assert got.has_interactive and got.pt == "plotly"
    assert 'type="text/plotline-embed"' in got.payload


def test_colabs_table_is_a_table():
    """Its script only draws buttons that Colab itself answers."""
    got = _out('<div id="df-1" class="colab-df-container">' + PANDAS
               + '<button class="colab-df-convert" onclick="convert(\'df-1\')" '
               'style="display:none;">x</button><script>const b = document'
               '.querySelector("#df-1 button");</script></div>')
    assert got.ot == "dataframe" and not got.has_interactive
    assert not _Seen(got.payload).bad and "querySelector" not in got.payload
    assert '<table border="1" class="dataframe">' in got.payload
    assert "a &lt; b" in got.payload and "1 rows × 2 columns" in got.payload


# ---------------------------------------------------------------------------
# ...and, from someone else, waits for confirmation
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("lib", LIVE)
def test_from_elsewhere_a_live_embed_waits(lib):
    with outputs.held_outputs():
        got = _out(LIVE[lib])
    assert got.has_interactive and got.pt == lib
    assert 'class="rich ot-result plotframe jv-held"' in got.payload
    assert "has not run." in got.payload
    # what shows runs nothing; the figure's own HTML is in a template
    still, live = got.payload.split('<template class="jv-live">')
    assert not _Seen(still).bad
    whole, _ = outputs._defuse_scripts(LIVE[lib])
    assert live == whole + "</template></div>"
    # outside held_outputs, as it was
    assert "jv-held" not in _out(LIVE[lib]).payload


def test_from_elsewhere_a_table_is_as_it_is():
    with outputs.held_outputs():
        got = _out(PANDAS)
    assert "jv-held" not in got.payload


def test_a_notebook_is_remembered_by_what_it_holds():
    assert outputs.held_key("abc") == outputs.held_key(b"abc")
    assert outputs.held_key("abc").startswith("sha256:")
    assert outputs.held_key("abc") != outputs.held_key("abd")
