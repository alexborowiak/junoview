"""The web build's ready presentations, each at an address of its own.

``examples/learn/`` holds them. ``learn.json`` says what each is called and
which belong together as a project. Each presentation has a folder with its
file (``deck.junoview``), a picture of every slide (``1.webp``, ``2.webp``
...) and the picture a shared link shows (``card.jpg``); a project's folder
has that picture alone. tools/learn_shots.py takes the pictures.

:func:`write_learn` puts them beside the page, at ``learn/<id>/``. The page
there has the presentation's own title, words and picture, which is what a
forum or a chat shows for the link, and goes straight on to the slides in
Junoview (``#/learn/<id>``, deck/68-learn.js). ``#7`` on its address is the
seventh slide. A project's page goes on to its files there, to look at and to
copy (deck/57z3-project-visit.js). ``learn/`` itself stays where it is and
shows what there is to open.

Like the home page's stills they are not package data, so ``junoview.zip``
does not carry them, and a build from an installed wheel has none.
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path

from . import assets
from .notebook.deck_pack import dumps, loads

#: where the build is served; a link's preview needs whole addresses
SITE = "https://junoview.com/"

#: what learn/<id>/ may hold: only names of this shape are ever removed
_LEARN_FILE = re.compile(r"^(deck\.json|index\.html|card\.jpg|\d+\.webp)$")
_ID = re.compile(r"^[a-z0-9-]{1,60}$")


def find_learn() -> Path | None:
    """Locate examples/learn/, if this is a source checkout."""
    here = Path(__file__).resolve().parent
    for base in [*here.parents[1:3], Path.cwd()]:
        folder = base / "examples" / "learn"
        if (folder / "learn.json").is_file():
            return folder
    return None


def learn_sets() -> list[str]:
    """The addresses that are projects: several presentations as one."""
    src = find_learn()
    if not src:
        return []
    told = json.loads((src / "learn.json").read_text(encoding="utf-8"))
    return list(told["projects"])


def read_deck(path: Path) -> dict:
    """The presentation in a file: the first Junoview saved there, or a file
    that is the presentation itself."""
    held = loads(path.read_text(encoding="utf-8"))
    return held["presentations"][0] if "presentations" in held else held


def _counter() -> tuple[str, str]:
    """The site's visit counter, as the main page has it
    (html/web-loader.html): its tag, and a script that adds it."""
    found = re.search(
        r"<script type='module' src='([^']+)' data-cf-beacon='([^']+)'>"
        r"</script>", assets.web_loader())
    if not found:
        raise ValueError("web-loader.html has no visit counter")
    src, cfg = found.groups()
    return found.group(0), (
        "var s=document.createElement('script');s.type='module';"
        f"s.src={json.dumps(src)};"
        f"s.setAttribute('data-cf-beacon',{json.dumps(cfg)});"
        "document.head.appendChild(s);")


def _go_on(deck_id: str, project: bool = False) -> str:
    """The script of a presentation's page. In a window of its own the page
    shows the slide's picture and goes on to the slide. Opened by Junoview,
    out of sight, it counts the visit, and nothing else. The first hands the
    second the address the reader came from, which only it is told. A project
    has files where a presentation has slides, and no picture of them."""
    look = ("var c='#100e0b';\n"
            "try{if(localStorage.getItem('plotline-theme')==='light')"
            " c='#fff';}catch(e){}\n"
            "r.style.background=c;\n" if project else
            "r.style.background='#100e0b url('+(n?n[1]:1)"
            "+'.webp) center/contain no-repeat fixed';\n")
    return (
        "<script>\n(function(){\n"
        "var n=/^#s?(\\d{1,3})$/.exec(location.hash),"
        "r=document.documentElement;\n"
        "r.className='on';\n"
        "var K='junoview:from',from=null;\n"
        "if(window===window.top){\n"
        "try{sessionStorage.setItem(K,document.referrer);}catch(e){}\n"
        + look +
        f"location.replace('../../?l={deck_id}#/learn/{deck_id}'"
        "+(n?'/s'+n[1]:''));\nreturn;}\n"
        "try{from=sessionStorage.getItem(K);sessionStorage.removeItem(K);}"
        "catch(e){}\n"
        "if(from!==null) Object.defineProperty(document,'referrer',"
        "{get:function(){return from;}});\n"
        + _counter()[1] + "\n})();\n</script>")


def _page(where: str, title: str, about: str, card: str, head: str,
          body: str) -> str:
    """html/learn.html with its marks filled in."""
    deep = "../" * where.strip("/").count("/") + "../"
    out = assets.learn_html()
    for mark, value in (
            ("__TITLE__", html.escape(title)),
            ("__ABOUT__", html.escape(about)),
            ("__URL__", SITE + where),
            ("__CARD__", SITE + card),
            ("__ROOT__", deep),
            ("__HEAD__", head),
            ("__BODY__", body)):
        if mark not in out:
            raise ValueError(f"learn.html has no {mark}")
        out = out.replace(mark, value)
    return out


def _slide_words(slide: dict) -> str:
    """A slide's heading, for its picture's description."""
    for a in slide.get("annots") or []:
        if a.get("k") == "text" and a.get("style") in ("title", "h1"):
            return " ".join(str(a.get("text") or "").split())
    return ""


def _tiles(ids: list[str], decks: dict[str, dict], up: str) -> str:
    """One tile for each presentation: its picture, name and one line."""
    out = []
    for i in ids:
        d = decks[i]
        out.append(
            f'<li><a href="{up}{i}/"><img src="{up}{i}/card.jpg" '
            f'width="1200" height="630" alt=""><b>{html.escape(d["title"])}</b></a>'
            f'<p>{html.escape(d["about"])}</p></li>')
    return '<ul class="set">\n' + "\n".join(out) + "\n</ul>"


def _put(folder: Path, name: str, data: bytes) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / name
    if not target.exists() or target.read_bytes() != data:
        target.write_bytes(data)


def write_learn(outdir: Path) -> dict[str, str]:
    """Write learn/ beside the page; return {address: presentation's name}.

    A file an earlier build wrote for a presentation that has gone is
    removed, so a rebuilt docs/ holds what learn.json lists.
    """
    src = find_learn()
    if not src:
        return {}
    told = json.loads((src / "learn.json").read_text(encoding="utf-8"))
    decks: dict[str, dict] = told["presentations"]
    projects: dict[str, dict] = told["projects"]
    out = outdir / "learn"
    names: dict[str, str] = {}
    keep: set[Path] = set()

    def put(where: str, name: str, data: bytes) -> None:
        _put(out / where, name, data)
        keep.add(out / where / name)

    def page(where: str, *rest: str) -> None:
        put(where, "index.html", _page(
            f"learn/{where}/" if where else "learn/", *rest).encode("utf-8"))

    for i, d in decks.items():
        if not _ID.match(i):
            raise ValueError(f"learn.json: {i!r} is not an address")
        deck = read_deck(src / i / "deck.junoview")
        names[i] = deck["name"]
        put(i, "deck.json", dumps(deck, once=False).encode("utf-8"))
        put(i, "card.jpg", (src / i / "card.jpg").read_bytes())
        slides = deck.get("slides") or []
        pictures = max(1, len(slides))
        for n in range(1, pictures + 1):
            put(i, f"{n}.webp", (src / i / f"{n}.webp").read_bytes())
        # what a reader without scripts gets, and a search engine
        rows = "\n".join(
            f'<li id="{n}"><img src="{n}.webp" width="1120" height="630" '
            f'loading="lazy" alt="{html.escape(words, quote=True)}"></li>'
            for n, words in enumerate(
                map(_slide_words, slides), 1)) or (
            '<li><img src="1.webp" width="1120" height="630" alt=""></li>')
        page(i, d["title"], d["about"], f"learn/{i}/card.jpg", _go_on(i),
             f'<p><a class="go" href="../../#/learn/{i}">Open it in '
             f"Junoview</a></p>\n<ol>\n{rows}\n</ol>")
    count = _counter()[0]
    for i, s in projects.items():
        if not _ID.match(i) or i in decks:
            raise ValueError(f"learn.json: {i!r} is not an address")
        names[i] = s["name"]
        put(i, "deck.json", json.dumps(
            {"name": s["name"], "about": s["about"],
             "learn": s["files"]}).encode("utf-8"))
        put(i, "card.jpg", (src / i / "card.jpg").read_bytes())
        page(i, s["title"], s["about"], f"learn/{i}/card.jpg",
             _go_on(i, project=True), _tiles(s["files"], decks, "../")
             + f'\n<p class="all"><a class="go" href="../../#/learn/{i}">'
             "Open them in Junoview</a></p>")
    # all of it: each project's presentations under its name, then the rest
    # under theirs
    rest: dict[str, list[str]] = {}
    for i, d in decks.items():
        if not any(i in s["files"] for s in projects.values()):
            rest.setdefault(d["under"], []).append(i)
    body = "\n".join(
        [f'<h2><a href="{i}/">{html.escape(s["name"])}</a></h2>\n'
         + _tiles(s["files"], decks, "") for i, s in projects.items()]
        + [f"<h2>{html.escape(name)}</h2>\n" + _tiles(ids, decks, "")
           for name, ids in rest.items()])
    first = next(iter({**projects, **decks}))
    page("", told["title"], told["about"], f"learn/{first}/card.jpg", count,
         body)
    for old in [*out.glob("*"), *out.glob("*/*")]:
        if old.is_file() and old not in keep and _LEARN_FILE.match(old.name):
            old.unlink()
    for folder in out.glob("*"):
        if folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()
    return names
