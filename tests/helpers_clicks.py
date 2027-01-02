"""The clicks of a slide, run in Node with no page: the list of them and the
stops the space bar counts (15), with what makes a thing take any: bullets
(17), a chart's series and steps (47, 47c), an equation's or a shape's steps
(47f), marks (48q), moves (48e) and a flip book's pages."""

from __future__ import annotations

import json

from helpers_chart_steps import HEAD, JS, PARTS, REAL, node
from helpers_js import lift_fn, lift_var

VARS = "".join(lift_var(JS, v) + ";\n" for v in ("FOCUS_FX", "MARKS"))
REAL_CLICKS = VARS + "var stepAsRun=null;\n" + "\n".join(
    lift_fn(JS, f) for f in (
        "flipFrames", "textPages", "flipsOn", "flipById", "extraStops",
        "pageFigs", "booksWith", "flipSlots", "flipWalk", "stopsFor",
        "flipSplit", "flipTurnClaims", "stepOrders", "stepSplit",
        "stepClaims", "steppersOn", "flipPlan", "autoAfter", "stopClicks",
        "stepBase", "slideStops", "emptySlot", "slideBuildSteps",
        "nextAnimOrder", "animOrders", "pieceClaimsN", "piecePartsOf",
        "pieceClaims", "pieceSteps", "timelineOf", "timelineAll", "tlMove",
        "tlMoveClick", "tlRun", "tlMoveRun", "tlFix", "tlMarks", "tlRight",
        "timelineWrite", "stepWrite", "tlSeen", "stepRuns", "stepJoin",
        "tlJoin", "animOut", "animOutPut", "animFocuses", "focusAdd",
        "textBy", "panelsOf", "pieceCount",
        "ensureOids", "mkDef", "mkOf", "mkIds", "mkHosts", "mkOn", "mkTies",
        "stopAfterSet", "storyPut", "orderedIdx", "arriveOrder",
        "leaveAfter", "tlAnew", "animDeal"))


# what else they ask: a show that plays its animations, no film, no code, and
# a bullet to a line
REST = r"""
var talkNoBuilds=0,oidN=0;
function mintOid(){return 'n'+(++oidN);}
function isFilm(){return false;}
function cwClicks(){return 0;}
function textPieces(a){return String(a.text||'').split('\n');}
function textPieceCount(a){return textBy(a)?textPieces(a).length:1;}
"""


def clicks(expr, pre="", **names):
    """an expression's value, with `names` to use in it, beside the real list
    of clicks"""
    given = "".join(f"var {k}={json.dumps(v)};" for k, v in names.items())
    r = node(HEAD + PARTS + REAL + REAL_CLICKS + REST + pre + given
             + f"console.log(JSON.stringify({expr}));")
    assert r.returncode == 0, r.stderr[:3000]
    return json.loads(r.stdout.strip().splitlines()[-1])
