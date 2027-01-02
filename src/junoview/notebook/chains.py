"""Provenance: which cell feeds which.

Edges come from explicit ``#| depends:`` directives where the author gave them,
and otherwise from dataflow -- the names a cell binds, matched against the names
later cells read. Prose notes are attached to the chain they discuss by looking
for those same names in the text, which is what lets an interpretation follow
its figure.
"""

from __future__ import annotations

import ast
import re
from collections.abc import Iterable

from .classify import _UNPARSED, _parse_or_none, _strip_magics, _Unparsed
from .languages import code_names
from .model import Document, Item

#: ``except*`` (Python 3.11) parses to a node of its own
_TRY = (ast.Try, getattr(ast, "TryStar", ast.Try))


class _Scope:
    """One namespace in a cell: the notebook's own ("top"), a function's or
    a lambda's, a class body's, or a comprehension's."""

    __slots__ = ("kind", "up", "name", "names", "glob", "nonl", "steps")

    def __init__(self, kind: str, up: _Scope | None = None,
                 name: str = "") -> None:
        self.kind = kind
        self.up = up
        self.name = name
        self.names: set[str] = set()       # what it binds
        self.glob: set[str] = set()        # its `global` names
        self.nonl: set[str] = set()        # its `nonlocal` names
        # what happens in it, in order. A class body and a comprehension
        # run where they are written, among the steps around them; a
        # function's own wait for its call.
        self.steps: list[_Step] = (
            up.steps if up is not None and kind in ("class", "comp") else [])


#: (what, name, scope it happens in, a "def"'s function)
_Step = tuple[str, str, _Scope, "_Scope | None"]


def _typed(node: ast.AST, scope: _Scope) -> tuple[_Scope, list]:
    """The scope a ``def f[T]``'s, ``class C[T]``'s or ``type X[T]``'s own
    type parameters (Python 3.12) are names in, and their parts."""
    params = getattr(node, "type_params", None)
    if not params:
        return scope, []
    inner = _Scope("comp", scope)
    inner.names.update(p.name for p in params)
    return inner, [(c, inner) for p in params
                   for c in ast.iter_child_nodes(p)]


#: Methods that change what they are called on. A fitted model, a list
#: added to and a figure with a title are not what the cell that made them
#: left. A name that says it is a figure's (`ax`, `axes`, `fig`) is changed
#: by every method called on it, since drawing on it is one.
_CHANGES = frozenset({
    "fit", "fit_transform", "partial_fit", "compile", "train", "append",
    "extend", "insert", "update", "pop", "remove", "clear", "sort",
    "setdefault", "discard", "load_state_dict", "load_weights"})
_FIGURE_NAME_RE = re.compile(r"(?:ax|axs|axes|fig)\d*$|\w+_(?:ax|axs|axes|fig)$")


def _root(node: ast.AST) -> str | None:
    """The name `df` of `df["x"]`, `df.loc[a].b`; None when what the chain
    starts from is no name."""
    while isinstance(node, (ast.Subscript, ast.Attribute)):
        node = node.value
    return node.id if isinstance(node, ast.Name) else None


def _changed_by(node: ast.AST) -> str | None:
    """The name a piece of code changes without binding it: one a part of
    is assigned or deleted, or one a method of _CHANGES is called on."""
    if isinstance(node, (ast.Subscript, ast.Attribute)):
        return None if isinstance(node.ctx, ast.Load) else _root(node)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
        name = _root(node.func)
        if name and (node.func.attr in _CHANGES
                     or _FIGURE_NAME_RE.match(name)
                     or any(k.arg == "inplace"
                            and isinstance(k.value, ast.Constant)
                            and k.value.value is True
                            for k in node.keywords)):
            return name
    return None


def _parts(node: ast.AST, sc: _Scope) -> list:
    """What ``node`` does, in the order Python does it: (child node, scope)
    pairs still to be taken apart, and (("bind", name), scope) steps. An
    assignment's value comes before its target, a function's body goes to
    the function's own scope."""
    def steps(what: str, names: Iterable[str | None] = ("",)) -> list:
        return [((what, n), sc) for n in names if n is not None]

    def each(nodes: Iterable[ast.AST | None], scope: _Scope = sc) -> list:
        return [(n, scope) for n in nodes if n is not None]

    if isinstance(node, ast.Name):
        if isinstance(node.ctx, ast.Load):
            return steps("read", [node.id])
        if isinstance(node.ctx, ast.Store):
            return steps("bind", [node.id])
        return steps("local", [node.id])
    if isinstance(node, (ast.Import, ast.ImportFrom)):
        return steps("bind", [(a.asname or a.name).split(".")[0]
                              for a in node.names if a.name != "*"])
    if isinstance(node, ast.Global):
        sc.glob.update(node.names)
        return []
    if isinstance(node, ast.Nonlocal):
        sc.nonl.update(node.names)
        return []
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
        a = node.args
        args = [*a.posonlyargs, *a.args, a.vararg, *a.kwonlyargs, a.kwarg]
        own = [x for x in args if x is not None]
        out: list = []
        around = sc
        if not isinstance(node, ast.Lambda):
            out += each(node.decorator_list)
            around, typed = _typed(node, sc)
            out += typed
        out += each([*a.defaults, *a.kw_defaults])
        if isinstance(node, ast.Lambda):
            fn = _Scope("lambda", sc)
            out += [(("def", fn), sc), (node.body, fn)]
        else:
            out += each([x.annotation for x in own] + [node.returns], around)
            # a decorator may call what it is given at once, so a
            # decorated function's reads are not put off until its call
            fn = _Scope("call" if node.decorator_list else "function",
                        around, node.name)
            out += [(("def", fn), sc), (("bind", node.name), sc),
                    *each(node.body, fn)]
        fn.names.update(x.arg for x in own)
        return out
    if isinstance(node, ast.ClassDef):
        around, out = _typed(node, sc)
        body = _Scope("class", around, node.name)
        return (each(node.decorator_list) + out
                + each([*node.bases, *node.keywords], around)
                + each(node.body, body) + steps("bind", [node.name]))
    if isinstance(node, (ast.ListComp, ast.SetComp, ast.DictComp,
                         ast.GeneratorExp)):
        cp = _Scope("comp", sc)
        out = []
        for i, g in enumerate(node.generators):
            # the first is read where the comprehension stands
            out += each([g.iter], cp if i else sc)
            out += each([g.target, *g.ifs], cp)
        return out + each([node.key, node.value]
                          if isinstance(node, ast.DictComp)
                          else [node.elt], cp)
    if isinstance(node, ast.NamedExpr):
        return each([node.value]) + [(("walrus", node.target.id), sc)]
    if isinstance(node, ast.Assign):
        return each([node.value, *node.targets])
    if isinstance(node, ast.AugAssign):
        if isinstance(node.target, ast.Name):
            return (steps("read", [node.target.id]) + each([node.value])
                    + steps("bind", [node.target.id]))
        return each([node.target, node.value])
    if isinstance(node, ast.AnnAssign):
        out = each([node.value])
        if sc.kind in ("top", "class"):     # never evaluated in a function
            out += each([node.annotation])
        if node.value is None and isinstance(node.target, ast.Name):
            # `x: int` binds nothing; in a function it says x is its own
            return out + steps("local", [node.target.id])
        return out + each([node.target])
    if isinstance(node, (ast.For, ast.AsyncFor)):
        return each([node.iter, node.target, *node.body, *node.orelse])
    if isinstance(node, ast.If):
        return (each([node.test]) + steps("fork") + each(node.body)
                + steps("next") + each(node.orelse) + steps("join"))
    if isinstance(node, _TRY):
        out = each(node.body) + steps("fork") + each(node.orelse)
        for h in node.handlers:
            # `as e` is gone again at the handler's end: no notebook name
            out += steps("next") + each([h.type])
            out += steps("catch", [h.name]) + each(h.body)
            out += steps("drop", [h.name])
        return out + steps("join") + each(node.finalbody)
    if isinstance(node, ast.Match):
        out = each([node.subject]) + steps("fork")
        for c in node.cases:
            out += each([c.pattern, c.guard, *c.body]) + steps("next")
        return out + steps("join")
    if isinstance(node, (ast.MatchAs, ast.MatchStar, ast.MatchMapping)):
        return (each(ast.iter_child_nodes(node))
                + steps("bind", [node.rest if isinstance(
                    node, ast.MatchMapping) else node.name]))
    changed = _changed_by(node)
    if changed:
        return each(ast.iter_child_nodes(node)) + steps("change", [changed])
    if getattr(node, "type_params", None):      # type X[T] = ...
        around, out = _typed(node, sc)
        return (each([getattr(node, "name", None)]) + out
                + each([getattr(node, "value", None)], around))
    return each(ast.iter_child_nodes(node))


def _scan(tree: ast.Module) -> _Scope:
    """A cell's code as scopes with the steps in each. A loop, not a
    recursion: the parser hands over expressions, and runs of ``elif``,
    three times as deep as Python can recurse."""
    top = _Scope("top")
    todo: list[tuple] = [(st, top) for st in reversed(tree.body)]
    while todo:
        x, sc = todo.pop()
        if isinstance(x, ast.AST):
            todo.extend(reversed(_parts(x, sc)))
            continue
        if x[0] == "def":
            sc.steps.append(("def", "", sc, x[1]))
            continue
        what, name = x
        if what == "walrus":       # binds outside its comprehensions
            what = "bind"
            while sc.kind == "comp" and sc.up is not None:
                sc = sc.up
        if what in ("bind", "local", "catch"):
            if name not in sc.glob and name not in sc.nonl:
                sc.names.add(name)
        elif (what == "read" and sc.kind == "class"
                and name not in sc.names and name not in sc.glob):
            # not the class's yet: read from outside every class body
            while sc.kind == "class" and sc.up is not None:
                sc = sc.up
        if what != "local":
            sc.steps.append((what, name, sc, None))
    return top


def _at_top(name: str, scope: _Scope) -> bool:
    """Whether ``name``, said in ``scope``, is the notebook's own."""
    s = scope
    while s.up is not None:
        if name in s.glob:
            return True
        # a class body's names are not seen from the functions in it
        if name in s.names and (s is scope or s.kind != "class"):
            return False
        s = s.up
    return True


def _cell_names(code: str,
                tree: ast.Module | None | _Unparsed = _UNPARSED
                ) -> tuple[set[str], set[str]]:
    """Best-effort (defined, externally-read) names for one cell's code:
    see :func:`_cell_effects`, which has the names it changes too."""
    return _cell_effects(code, tree)[:2]


def _cell_effects(code: str,
                  tree: ast.Module | None | _Unparsed = _UNPARSED
                  ) -> tuple[set[str], set[str], set[str]]:
    """Best-effort (defined, externally-read, changed) names for one
    cell's code. A changed name is one the cell reads and leaves different
    (``df["x"] = ...``, ``model.fit(...)``): see :func:`_changed_by`.

    All are notebook names, resolved as Python resolves them: a
    function's, a lambda's, a class body's or a comprehension's own names
    are its own, neither defined here nor in the way of the notebook's
    name of the same spelling.

    A name counts as externally read when the cell can read it before any
    assignment of its own, in the order the code runs: ``z = z + 1`` reads
    the earlier z, ``x = 1; print(x)`` does not read an external x, and an
    ``else`` does not follow its ``if``. A branch that may not run still
    counts as an assignment. What a function reads, it reads when the cell
    first names it again, or at the cell's end. IPython magic/shell lines
    are stripped before parsing.

    ``tree`` is the cell's pre-parsed magic-stripped ast (a member dict's
    ``"tree_nomagic"``; None if that parse failed); omit it and the code
    is stripped and parsed here.
    """
    if tree is _UNPARSED:
        tree = _parse_or_none(_strip_magics(code))
    if tree is None:
        return set(), set(), set()
    defs: set[str] = set()
    uses: set[str] = set()
    changed: set[str] = set()
    bound: set[str] = set()
    # functions (and classes' methods) not called yet, by that name
    waiting: dict[str, list[_Scope]] = {}
    # (bound before the fork, bound by the branches so far)
    forks: list[tuple[set[str], set[str]]] = []
    main = iter(_scan(tree).steps)
    todo = [main]
    while todo or waiting:
        if not todo:
            todo = [iter(f.steps) for f in waiting.pop(next(iter(waiting)))]
            continue
        step = next(todo[-1], None)
        if step is None:
            todo.pop()
            continue
        what, name, sc, fn = step
        if what == "fork":
            forks.append((set(bound), set()))
        elif what in ("next", "join"):
            before, after = forks[-1]
            after |= bound
            bound = set(before)
            if what == "join":
                forks.pop()
                bound = after
        elif what == "def" and fn is not None:
            own = fn
            while own.up is not None and own.up.kind != "top":
                own = own.up
            if todo[-1] is main and own.kind in ("function", "class"):
                waiting.setdefault(own.name, []).append(fn)
            else:
                todo.append(iter(fn.steps))
        elif not _at_top(name, sc):
            continue
        elif what == "read":
            if name not in bound:
                uses.add(name)
            todo.extend(iter(f.steps) for f in waiting.pop(name, ()))
        elif what == "drop":
            bound.discard(name)
        elif what == "change":
            changed.add(name)
        else:
            bound.add(name)
            if what == "bind":
                defs.add(name)
    return defs, uses, changed


def _code_cards(doc: Document) -> list[tuple[int, Item]]:
    """Every code-backed card with its first cell index, notebook order.

    Shared by chain building and the variables index. Only valid at parse
    time, while cards still carry their build-only `members`.
    """
    cards: list[tuple[int, Item]] = []
    for sec in doc.sections:
        for it in sec.items:
            if it.is_note or not it.members:
                continue
            cards.append((min(m["idx"] for m in it.members), it))
    cards.sort(key=lambda t: t[0])
    return cards


def _mentioned_names(note: Item, all_defs: set[str]) -> set[str]:
    """Variable names a markdown note refers to. An inline-code span (`name`)
    is a strong signal at any length. A BARE word only counts when it is
    "code-shaped" -- snake_case or containing a digit (e.g. ridge_index,
    z500) -- so prose like "warm events" or "seasonal cycle" does not match a
    plain-word variable named `warm` / `seasonal`; those need backticks."""
    text = f"{note.title}\n{note.caption}"
    found: set[str] = set()
    for span in re.findall(r"`([^`]+)`", text):        # `name`, `name.attr`…
        m = re.match(r"[A-Za-z_]\w*", span.strip())
        if m and m.group(0) in all_defs:
            found.add(m.group(0))
    # the note's words looked up among the names, not each name searched
    # for in the note: a long notebook has thousands of both
    for n in all_defs.intersection(re.findall(r"\w+", text)):
        if len(n) >= 3 and ("_" in n or any(c.isdigit() for c in n)):
            found.add(n)
    return found


def _link_notes_to_chains(doc: Document, cards: list, card_defs: dict,
                          anc_of: dict, items_by_id: dict, order: dict) -> None:
    """Link a markdown note into the code trace of every plot whose lineage
    defines a variable the note names -- so the prose that explains a step
    travels with the code into that plot's trace (and its dependency graph).
    Notes are ignored by the presentation trail (it keeps its hasCode filter),
    so this only enriches the docs 'Plot trace'."""
    all_defs: set[str] = set()
    for d in card_defs.values():
        all_defs |= d
    if not all_defs:
        return
    definers: dict[str, list] = {}
    for _, it in cards:
        for n in card_defs[id(it)]:
            definers.setdefault(n, []).append(it)
    anchor_pos: dict[str, int] = {}
    pos = 0
    for sec in doc.sections:
        for it in sec.items:
            anchor_pos[it.anchor or it.item_id] = pos
            pos += 1
    notes: list[tuple] = []
    for sec in doc.sections:
        for it in sec.items:
            if not it.is_note:
                continue
            names = _mentioned_names(it, all_defs)
            if not names:
                continue
            src_ids = {id(c) for n in names for c in definers.get(n, [])}
            it.chain = [items_by_id[i].anchor or items_by_id[i].item_id
                        for i in sorted(src_ids, key=lambda i: order.get(i, 0))]
            notes.append((it, names))
    if not notes:
        return
    for _, it in cards:
        lineage_names = set(card_defs[id(it)])
        for aid in anc_of[id(it)]:
            lineage_names |= card_defs.get(aid, set())
        extra = [nt for (nt, names) in notes if names & lineage_names]
        if not extra:
            continue
        merged = list(it.chain) + [
            (nt.anchor or nt.item_id) for nt in extra
            if (nt.anchor or nt.item_id) not in it.chain]
        it.chain = sorted(merged, key=lambda a: anchor_pos.get(a, 0))


def _build_chains(doc: Document) -> None:
    """Attach to every card the ordered chain of upstream cards feeding it.

    Edges come from two sources, unioned: automatic variable tracing (the
    card that last assigned or changed each name this card reads) and declared
    `depends:` ids. The transitive closure, in document order, becomes
    `item.chain` -- the full "open data -> transform -> plot" story shown
    under a figure's Show code. A final pass also links markdown notes that
    name a variable into the chains that define it.
    """
    cards = _code_cards(doc)
    order = {id(it): i for i, (_, it) in enumerate(cards)}
    by_node = {it.node_id: it for _, it in cards if it.node_id}
    items_by_id = {id(it): it for _, it in cards}

    deps: dict[int, set[int]] = {id(it): set() for _, it in cards}
    card_defs: dict[int, set[str]] = {id(it): set() for _, it in cards}
    # name -> card that last assigned it or changed it
    last: dict[str, Item] = {}
    for _, it in cards:
        for m in sorted(it.members, key=lambda m: m["idx"]):
            if m.get("lang"):
                made, uses, changed = code_names(m["code"], m["lang"])
                defs = {n for n, _ in made}
            else:
                defs, uses, changed = _cell_effects(
                    m["code"], m.get("tree_nomagic", _UNPARSED))
            # stashed for collect_variables, which runs right after this
            # and needs the same per-cell uses — no third parse
            m["names"] = (defs, uses)
            for n in uses:
                src = last.get(n)
                if src is not None and src is not it:
                    deps[id(it)].add(id(src))
            for n in defs:
                last[n] = it
            for n in changed:           # one no card made is not traced
                if n in last:
                    last[n] = it
            card_defs[id(it)] |= defs
        for d in it.depends:
            src = by_node.get(d)
            if src is not None and src is not it:
                deps[id(it)].add(id(src))

    def ancestors(iid: int) -> set[int]:
        """Every card that feeds this one. Never itself: two cards that
        declare they depend on each other are each other's ancestors, not
        their own. A loop, not a recursion: a notebook of a thousand
        cells, each building on the last, is a chain deeper than Python
        recurses."""
        seen: set[int] = set()
        todo = list(deps.get(iid, ()))
        while todo:
            p = todo.pop()
            if p not in seen:
                seen.add(p)
                todo.extend(deps.get(p, ()))
        seen.discard(iid)
        return seen

    anc_of: dict[int, set[int]] = {}
    for _, it in cards:
        seen = ancestors(id(it))
        anc_of[id(it)] = seen
        it.chain = [items_by_id[i].anchor or items_by_id[i].item_id
                    for i in sorted(seen, key=lambda i: order.get(i, 0))]

    _link_notes_to_chains(doc, cards, card_defs, anc_of, items_by_id, order)
