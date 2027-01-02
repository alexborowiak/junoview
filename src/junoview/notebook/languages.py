"""What a cell's code is written in, when that is not Python, and its parts.

A notebook says its language once, and a cell in another says so itself
(``%%bash``, ``%%R``). Python is read with its own parser (classify.py,
chains.py). The others are read here by their tokens, which is enough to
colour them (render/highlight.py), to find the title a plot is given, to say
what kind of work a cell does and to follow a name from cell to cell.

A language's name here is lower case; "" is Python. One with no row in
``_LANGS`` is known by its name alone, and its code is left as it is: wrong
colours are worse than none.
"""

from __future__ import annotations

import functools
import re
from typing import NamedTuple

from .outputs import as_dict, as_text


class _Lang(NamedTuple):
    """A language's own words, and patterns for its other parts."""
    words: str                     # keywords, and constants read as ones
    known: str                     # functions every session has
    comment: str
    string: str
    name: str = r"[^\W\d]\w*"
    number: str = (r"(?:0[xX][\da-fA-F_]+|0[bB][01_]+"
                   r"|(?:\d[\d_]*(?:\.(?![.*/^\\'])\d*)?|\.\d+)"
                   r"(?:[eE][-+]?\d+)?)[A-Za-z]*")
    fold: bool = False             # upper and lower case are one
    # what a cell in it does, by the functions it calls
    data: str = ""
    plots: str = ""
    prints: str = ""
    sets: str = ""
    # (the rest only where names are followed from cell to cell)
    imports: str = ""
    assigns: str = ""


_C_COMMENT = r"//[^\n]*|/\*[\s\S]*?(?:\*/|\Z)"
_DQ = r'"(?:\\[\s\S]|[^"\\])*"?'
_SQ = r"'(?:\\[\s\S]|[^'\\])*'?"
_TICKS = r"`(?:\\[\s\S]|[^`\\])*`?"

_LANGS = {
    "r": _Lang(
        "if else repeat while function for in next break return TRUE FALSE "
        "NULL Inf NaN NA NA_integer_ NA_real_ NA_character_",
        "abs aggregate apply as.character as.Date as.factor as.integer "
        "as.numeric c cat ceiling colnames cor data.frame dim do.call exp "
        "factor file.path floor format gsub head identical ifelse is.na "
        "is.null lapply length levels library list lm log mapply matrix max "
        "mean median merge min names ncol nrow options order paste paste0 "
        "plot print quantile range rbind cbind Reduce rep require round "
        "rownames sapply sd seq seq_along set.seed setdiff sort source "
        "split sprintf sqrt stop stopifnot str strsplit subset sum summary "
        "t.test table tail tapply tryCatch unique unlist var vapply vector "
        "warning which with",
        r"#[^\n]*",
        rf'[rR]"\([\s\S]*?\)"|{_DQ}|{_SQ}|{_TICKS}',
        name=r"(?:[^\W\d]|\.(?![\d.]))[\w.]*",
        data="read.csv read.table read.delim readRDS load read_csv read_tsv "
             "read_delim read_excel read_rds read_parquet fread nc_open "
             "read_sf st_read",
        plots="ggplot qplot plot hist barplot boxplot pairs curve matplot "
              "ggsave pheatmap Heatmap plot_ly facet_wrap facet_grid "
              "wrap_plots",
        prints="print cat message",
        sets="options theme_set set.seed par",
        imports="library require requireNamespace suppressPackageStartupMessages",
        assigns="<- <<- ="),
    "julia": _Lang(
        "function end if elseif else for while return break continue module "
        "baremodule using import export struct mutable begin let do try catch "
        "finally true false nothing missing macro quote abstract primitive "
        "const global local in isa where",
        "abs append! ceil collect convert cos count eachindex eltype exp "
        "fill filter findall first floor haskey hcat isempty isnothing keys "
        "last length log map mapreduce max maximum minimum min mod ndims "
        "ones parse pop! print println push! rand randn range reduce "
        "reshape round sin size sort sort! sqrt string sum typeof unique "
        "values vcat zeros zip",
        r"#=[\s\S]*?(?:=#|\Z)|#[^\n]*",
        r'"""[\s\S]*?(?:"""|\Z)|' + _DQ
        + r"|(?<![\w)\].'])'(?:\\[^']*|[^'\\\n])'|" + _TICKS,
        name=r"@?[^\W\d]\w*(?:!(?!=))*",
        data="CSV.read CSV.File readdlm load jldopen h5open NCDataset "
             "Dataset Arrow.Table",
        plots="plot plot! scatter scatter! lines lines! heatmap heatmap! bar "
              "bar! histogram histogram! contour contourf surface savefig "
              "Figure Axis save",
        prints="print println display show @show @printf",
        sets="gr pyplot plotly default theme set_theme!",
        imports="using import",
        assigns="= += -= *= /= ^="),
    "matlab": _Lang(
        "function end if elseif else for while switch case otherwise return "
        "break continue try catch global persistent parfor classdef "
        "properties methods events true false endif endfor endwhile "
        "endfunction",
        "abs arrayfun axis ceil cellfun cos disp eye exp figure find floor "
        "fprintf grid hold isempty legend length linspace load log max mean "
        "min num2str numel ones plot rand randn round save sin size sprintf "
        "sqrt std str2num subplot sum title xlabel ylabel zeros",
        r"%\{[\s\S]*?(?:%\}|\Z)|%[^\n]*|(?:^|(?<=\s))#[^\n]*",
        r"""(?<![\w)\]}.'])'(?:[^'\n]|'')*'?|"(?:[^"\n]|"")*"?""",
        data="load readtable readmatrix csvread ncread xlsread",
        plots="plot scatter figure subplot surf mesh contour contourf "
              "imagesc histogram bar semilogx semilogy loglog",
        prints="disp fprintf printf"),
    "bash": _Lang(
        "if then else elif fi for while until do done case esac in function "
        "return exit export local readonly set unset source",
        "apt awk cat cd chmod conda cp curl cut date echo find git grep head "
        "jupyter kill ls make mkdir mv pip printf ps pwd python python3 rm "
        "sed sort sudo tail tar tee touch tr uniq wc wget which xargs",
        r"(?:^|(?<=[\s;(]))#[^\n]*",
        rf"{_DQ}|'[^']*'?|\$\{{[^}}\n]*\}}?|\$(?:\w+|[@#?*!$-])",
        name=r"[^\W\d][\w-]*", number=r"(?<![\w./-])\d+(?![\w./-])"),
    "sql": _Lang(
        "select from where and or not in is null as join inner left right "
        "full outer cross on group by order having limit offset insert into "
        "values update set delete create table view index drop alter add "
        "column primary key foreign references distinct union all case when "
        "then else end exists between like ilike with recursive returning "
        "asc desc default unique check constraint if begin commit rollback "
        "over partition true false",
        "count sum avg min max coalesce nullif round upper lower length "
        "substr substring trim now date_trunc extract row_number rank "
        "dense_rank lag lead concat cast int integer bigint numeric real "
        "float double varchar char text date time timestamp boolean",
        r"--[^\n]*|/\*[\s\S]*?(?:\*/|\Z)",
        r"""'(?:[^']|'')*'?|"[^"]*"?|`[^`]*`?""", fold=True),
    "javascript": _Lang(
        "async await break case catch class const continue default delete do "
        "else export extends finally for from function if import in "
        "instanceof interface let new null of return static super switch "
        "this throw true false try type typeof undefined var void while yield "
        "NaN Infinity",
        "Array Boolean Date Error JSON Map Math Number Object Promise RegExp "
        "Set String console document fetch module parseFloat parseInt "
        "process require setInterval setTimeout window",
        _C_COMMENT, rf"{_TICKS}|{_DQ}|{_SQ}", name=r"(?:[^\W\d]|\$)[\w$]*"),
}

_ALIASES = {
    **dict.fromkeys(("python", "python2", "python3", "py", "py3", "ipython",
                     "ipython2", "ipython3", "pycon", "cython", "sage",
                     "pyspark"), ""),
    **dict.fromkeys(("ir", "rscript", "splus"), "r"),
    "jl": "julia", "octave": "matlab", "m": "matlab",
    **dict.fromkeys(("sh", "shell", "zsh", "ksh", "script bash",
                     "script sh"), "bash"),
    **dict.fromkeys(("sqlite", "postgresql", "postgres", "mysql",
                     "bigquery"), "sql"),
    **dict.fromkeys(("js", "jsx", "ts", "tsx", "typescript", "json",
                     "node"), "javascript"),
    "tex": "latex", "svg": "html",
}

#: The cell magics that say what the rest of the cell is written in. Any
#: other (%%time, %%capture) is about Python.
_MAGIC_RE = re.compile(
    r"%%(script[ \t]+(?:bash|sh)|bash|sh|r|julia|octave|javascript|js|html"
    r"|svg|latex|markdown|sql|bigquery|perl|ruby)\b[^\n]*(?:\n|\Z)", re.I)


def language_id(name: str) -> str:
    """The language a fence, a kernel or a magic means by ``name``."""
    name = " ".join(name.lower().split())
    return _ALIASES.get(name, name)


def notebook_language(nb: dict) -> str:
    """What a notebook's kernel runs, as its metadata says."""
    meta = as_dict(nb.get("metadata"))
    name = as_dict(meta.get("language_info")).get("name") \
        or as_dict(meta.get("kernelspec")).get("language")
    return language_id(as_text(name)) if name else ""


def cell_language(code: str, lang: str = "") -> tuple[str, int]:
    """What a cell of a ``lang`` notebook is written in, and where in it
    that begins: after the magic that says so."""
    m = None if lang else _MAGIC_RE.match(code)
    return (language_id(m.group(1)), m.end()) if m else (lang, 0)


@functools.lru_cache(maxsize=16)
def _reader(lang: str) -> tuple[re.Pattern[str], frozenset, frozenset]:
    of = _LANGS[lang]
    return (re.compile(
        f"(?P<co>{of.comment})|(?P<st>{of.string})|(?P<nu>{of.number})"
        rf"|(?P<id>{of.name})|(?P<op>%[^%\s]*%|[-+*/%=<>!&|^~?:@$.\\]+"
        r"|[()\[\]{},;])", re.M),
        frozenset(of.words.split()), frozenset(of.known.split()))


def code_tokens(code: str, lang: str) -> list[tuple[str, str]]:
    """``code`` in (kind, text) pieces that add back up to it. The kinds
    are the ones a card's code is coloured by: kw a keyword, bn a function
    everyone has, st a string, nu a number, co a comment, op an operator or
    a bracket; id is any other name and "" the space between."""
    if lang not in _LANGS:
        return [("", code)] if code else []
    reader, words, known = _reader(lang)
    fold = _LANGS[lang].fold
    out: list[tuple[str, str]] = []
    at = 0
    for m in reader.finditer(code):
        kind, text = m.lastgroup or "", m.group()
        if not text:
            continue
        if m.start() > at:
            out.append(("", code[at:m.start()]))
        at = m.end()
        if kind == "id":
            said = text.lower() if fold else text
            kind = ("kw" if said in words or said[0] == "@"
                    else "bn" if said in known else "id")
        out.append((kind, text))
    if at < len(code):
        out.append(("", code[at:]))
    return out


# ---- What a cell makes, reads and does ----

class _Tok(NamedTuple):
    kind: str
    text: str
    first: bool                    # stands at the very start of a line
    row: int
    depth: int                     # the brackets it is inside
    caller: str                    # the function whose ( ) it is in


def _toks(code: str, lang: str) -> list[_Tok]:
    """The pieces that are code, each with where it stands."""
    out: list[_Tok] = []
    first, row, inside = True, 0, [""]
    for kind, text in code_tokens(code, lang):
        row += text.count("\n")
        if kind == "":
            first = text.endswith("\n")
            continue
        if kind == "co":
            continue
        if text in (")", "]", "}") and len(inside) > 1:
            inside.pop()
        out.append(_Tok(kind, text, first, row, len(inside) - 1, inside[-1]))
        if text in ("(", "[", "{"):
            before = out[-2] if len(out) > 1 else None
            inside.append(before.text if text == "(" and before
                          and before.kind in ("id", "bn") else text)
        first = False
    return out


class CellNames(NamedTuple):
    """The notebook names in one cell: those it makes, each with a word for
    its type ("" where it says nothing new), those it reads before it has
    made them itself, and those it changes in place."""
    made: list[tuple[str, str]]
    read: set[str]
    changed: set[str]


_TYPES = {
    "data.frame": "DataFrame", "tibble": "DataFrame", "DataFrame": "DataFrame",
    "read.csv": "DataFrame", "read_csv": "DataFrame", "fread": "DataFrame",
    "read.table": "DataFrame", "read_excel": "DataFrame",
    "matrix": "array", "array": "array", "zeros": "array", "ones": "array",
    "rand": "array", "randn": "array", "list": "list", "Dict": "dict",
    "c": "vector", "seq": "vector", "length": "number", "nrow": "number",
}


def _type_word(value: list[_Tok]) -> str:
    """A word for what an assigned value is, as far as its first piece
    tells."""
    if not value:
        return "value"
    v, alone = value[0], len(value) == 1 or value[1].row > value[0].row
    if v.text in ("function", "\\"):
        return "function"
    if v.kind in ("st", "nu"):
        return {"st": "str", "nu": "number"}[v.kind] if alone else "expression"
    if v.text in ("TRUE", "FALSE", "true", "false") and alone:
        return "bool"
    if v.text == "[":
        return "list"
    if v.kind in ("id", "bn") and len(value) > 1 and value[1].text == "(":
        return _TYPES.get(v.text, v.text + "()")
    return "value"


def _shut(toks: list[_Tok], i: int) -> int:
    """Where the bracket opened at ``i`` is closed (the end, if nowhere)."""
    j = i + 1
    while j < len(toks) and toks[j].depth > toks[i].depth:
        j += 1
    return j


def _named(toks: list[_Tok], start: int, end: int) -> set[str]:
    """The names a run of pieces gives: each that stands first in it or
    after a comma."""
    return {t.text for k, t in enumerate(toks[start:end], start)
            if t.kind in ("id", "bn")
            and (k == start or toks[k - 1].text in (",", ";", "("))}


def _set_in(toks: list[_Tok], start: int, end: int, of: _Lang) -> set[str]:
    """The names assigned in a run of pieces: a function's own."""
    sets = of.assigns.split()
    return {t.text for k, t in enumerate(toks[start:end - 1], start)
            if t.kind in ("id", "bn") and toks[k + 1].text in sets
            and toks[k - 1].text not in ("$", ".", "@", ",")}


def _own_names(toks: list[_Tok], lang: str) -> set[str]:
    """The names that belong to the functions, loops and comprehensions in
    a statement, which are not the notebook's."""
    own: set[str] = set()
    of = _LANGS[lang]
    if lang == "julia" and toks[0].text in ("function", "macro", "let",
                                            "struct", "module"):
        own |= _set_in(toks, 1, len(toks), of)
    for i, t in enumerate(toks[:-1]):
        if t.text in ("function", "\\", "macro"):
            j = i + 1 + (lang == "julia" and toks[i + 1].kind in ("id", "bn"))
            if j < len(toks) and toks[j].text == "(":
                end = _shut(toks, j)
                own |= _named(toks, j + 1, end)
                if end + 1 < len(toks) and toks[end + 1].text == "{":
                    own |= _set_in(toks, end + 2, _shut(toks, end + 1), of)
        elif t.text == "do" and lang == "julia":
            own |= _named(toks, i + 1, next(
                (k for k in range(i + 1, len(toks))
                 if toks[k].kind not in ("id", "bn")
                 and toks[k].text != ","), len(toks)))
        elif t.text == "->" and lang == "julia" and i:
            k = i - 1
            if toks[k].text == ")":
                k = next((n for n in range(i - 2, -1, -1)
                          if toks[n].depth == toks[i - 1].depth), 0)
            own |= _named(toks, k, i)
        elif t.text == "for":
            k = i + 1 + (toks[i + 1].text == "(")
            own |= {n.text for n in toks[k:k + 1]}
    return own


def _statements(toks: list[_Tok]) -> list[list[_Tok]]:
    """A cell's code in the pieces that begin at the start of a line, inside
    nothing, or after a semicolon."""
    out: list[list[_Tok]] = []
    fresh = True
    for t in toks:
        if t.depth == 0 and t.text == ";":
            fresh = True
            continue
        if fresh or (t.first and t.depth == 0
                     and t.text not in (")", "]", "}", "end")):
            out.append([])
        out[-1].append(t)
        fresh = False
    return out


def _target(line: list[_Tok], k: int, lang: str) -> tuple[str, list[int]]:
    """What the assignment sign at ``k`` gives a value to: the places of the
    names it makes ("made"), of the function it defines ("function"), or of
    the name it changes a part of ("changed")."""
    j, part = k - 1, False
    while j >= 0:
        t = line[j]
        if t.text in (")", "]", "}"):
            o = next((n for n in range(j - 1, -1, -1)
                      if line[n].depth == t.depth), 0)
            called = o > 0 and line[o - 1].kind in ("id", "bn")
            names = [n for n in range(o + 1, j)
                     if line[n].kind in ("id", "bn")]
            if t.text == ")" and not called:             # (a, b) = f()
                return "made", names
            if t.text == ")" and lang == "julia":        # f(x) = x^2
                return "function", [o - 1]
            if t.text == ")":                            # names(x) <- "a"
                return "changed", names[:1]
            part = part or t.text == "]"
            j = o - 1
            continue
        if t.kind not in ("id", "bn"):
            break
        before = line[j - 1].text if j else ""
        if before in ("$", "@", ".") and j > 1:          # x$a <- 1
            part, j = True, j - 2
            continue
        if before == "::" and j > 1:                     # x::Int = 1
            j -= 2
            continue
        if part:
            return "changed", [j]
        places = [j]
        while j > 1 and line[j - 1].text == "," and lang == "julia" \
                and line[j - 2].kind in ("id", "bn"):    # a, b = f()
            j -= 2
            places.append(j)
        return "made", places[::-1]
    return "", []


@functools.lru_cache(maxsize=512)
def code_names(code: str, lang: str) -> CellNames:
    """What a cell in a language other than Python makes, reads and
    changes. Best effort, by its tokens."""
    made: list[tuple[str, str]] = []
    read: set[str] = set()
    changed: set[str] = set()
    of = _LANGS.get(lang)
    if of is None or not of.assigns:
        return CellNames(made, read, changed)
    sets, brings = of.assigns.split(), of.imports.split()
    has: dict[str, int] = {}       # a name made here, and on which row

    def make(t: _Tok, word: str) -> None:
        made.append((t.text, word))
        has.setdefault(t.text, t.row)

    for line in _statements(_toks(code, lang)):
        if line[0].text in brings:
            # library(ggplot2), using Plots, DataFrames: f
            for k, t in enumerate(line[1:], 1):
                before = line[k - 1].text
                if t.text == ":":
                    break
                if t.text not in brings and (
                        before == "(" and t.caller in brings if lang == "r"
                        else before == "," or before in brings):
                    make(t._replace(text=t.text.strip("\"'")), "module")
            continue
        own = _own_names(line, lang)
        skip: set[int] = set()     # its pieces that are no reads
        if line[0].text in ("function", "macro", "struct", "mutable",
                            "module") and lang == "julia":
            k = 1 + (line[0].text == "mutable")
            if k < len(line) and line[k].kind in ("id", "bn"):
                make(line[k], "function" if line[0].text in (
                    "function", "macro") else "class")
                skip.add(k)
        for k, t in enumerate(line):
            if t.kind != "op" or (t.depth and t.caller != "{"):
                continue
            if t.text in ("->", "->>") and lang == "r":    # f(x) -> y
                if k + 1 < len(line) and line[k + 1].kind in ("id", "bn"):
                    make(line[k + 1], "value")
                    skip.add(k + 1)
            elif t.text in sets:
                what, places = _target(line, k, lang)
                names = [line[n] for n in places if line[n].text not in own]
                if what == "changed":
                    changed.update(n.text for n in names)
                    continue
                word = ("function" if what == "function" else
                        _type_word(line[k + 1:]) if len(places) == 1
                        else "value")
                for n in names:
                    make(n, word)
                if what == "function":
                    own |= _named(line, places[0] + 2, k - 1)
                    skip.update(range(places[0], k))
                elif t.text in ("=", "<-", "<<-"):
                    skip.update(places)
        if len(line) > 2 and line[0].text.endswith("!") \
                and line[1].text == "(" and line[2].kind in ("id", "bn"):
            changed.add(line[2].text)                      # push!(x, 1)
        for k, t in enumerate(line):
            words = ({t.text} if t.kind in ("id", "bn") and k not in skip
                     else set(re.findall(r"\$\(?([^\W\d]\w*)", t.text))
                     if t.kind == "st" and lang == "julia" else set())
            before = line[k - 1].text if k else ""
            after = line[k + 1].text if k + 1 < len(line) else ""
            if before in ("$", "@", "::", ":::") and lang == "r":
                continue                   # a column, a package's function
            if lang == "julia" and (before == "." or before == ":" and (
                    k < 2 or line[k - 2].kind in ("op", "kw")
                    and line[k - 2].text not in (")", "]"))):
                continue                   # a field, a :symbol
            if t.depth and after == "=" and before in ("(", ",", ";"):
                continue                   # an argument's own name
            read.update(w for w in words
                        if w not in own and has.get(w, t.row) >= t.row)
    return CellNames(made, read, changed)


def code_kinds(code: str, lang: str) -> list[str]:
    """What a cell does, in the words classify.py has for Python's."""
    of = _LANGS.get(lang)
    if of is None:
        return ["code"]
    toks = _toks(code, lang)
    if not toks:
        return ["comments"] if code.strip() else ["code"]
    called: set[str] = set()
    for i, t in enumerate(toks[:-1]):
        if t.kind in ("id", "bn", "kw") and toks[i + 1].text == "(":
            called.add(t.text)
            if i > 1 and toks[i - 1].text == ".":
                called.add(f"{toks[i - 2].text}.{t.text}")
        elif t.text.startswith("@"):
            called.add(t.text)
    made = code_names(code, lang).made
    brings = of.imports.split()
    kinds = []
    if any(t.first and not t.depth and t.text in brings for t in toks):
        kinds.append("imports")
    if any(word == "function" for _, word in made):
        kinds.append("function")
    kinds += [name for name, names in (
        ("data", of.data), ("settings", of.sets), ("plotting", of.plots),
        ("print", of.prints)) if called & set(names.split())]
    if not kinds:
        return ["code"]
    plain = sum(st[0].text not in brings for st in _statements(toks)) \
        - sum(word in ("function", "class") for _, word in made)
    if plain > 0 and set(kinds) <= {"imports", "function"}:
        kinds.append("code")
    return kinds


_TITLES = frozenset({"title", "title!", "ggtitle", "main", "suptitle",
                     "sgtitle"})
_NO_TITLE_RE = re.compile(r"guide|legend|colou?rbar|axis|element", re.I)


def plot_title(code: str, lang: str) -> str:
    """The title a plot is given where it is drawn: ``labs(title = "…")``,
    ``ggtitle("…")``, ``main = "…"``, ``title!("…")``. Only words that stand
    there as they are, and only if there is one: see classify.py's."""
    toks = _toks(code, lang)
    found: dict[str, None] = {}
    for i, t in enumerate(toks):
        if t.text not in _TITLES or _NO_TITLE_RE.search(t.caller):
            continue
        j = i + 1
        if j < len(toks) and toks[j].text in ("=", "("):
            j += 1
            if j + 1 < len(toks) and toks[j].text in ("main", "label") \
                    and toks[j + 1].text == "=":
                j += 2
        else:
            continue
        ends = j + 1 >= len(toks) or toks[j + 1].first \
            or toks[j + 1].text in (",", ")", ";")
        if j < len(toks) and toks[j].kind == "st" and ends:
            words = toks[j].text.strip("\"'").strip()
            if words and not (lang == "julia" and "$" in words):
                found[" ".join(words.split())] = None
    return next(iter(found)) if len(found) == 1 else ""


def as_hash_comment(line: str, lang: str) -> str:
    """A line that is a comment in ``lang``, as Python writes one; any
    other, as it is."""
    for mark, langs in ((r"#=|#'", ("julia", "r")), (r"%+\{?", ("matlab",)),
                        (r"//+|/\*+", ("javascript",)),
                        (r"--+|/\*+", ("sql",))):
        if lang in langs and re.match(mark, line):
            line = re.sub(rf"^(?:{mark})", "#", line)
            return re.sub(r"\s*(?:=#|\*/|%\})\s*$", "", line)
    return line
