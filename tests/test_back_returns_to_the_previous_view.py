"""The browser's Back button returns to the previous view.

A new view (Home, a notebook, a presentation) is a history entry, so Back
from a presentation does not leave the site. A move between the slides of one
presentation still replaces the entry, so the back stack does not flood.
"""

from __future__ import annotations

from helpers_js import lift_fn, run_json
from junoview import assets


def test_a_new_view_pushes_and_a_slide_move_replaces(out):
    assert "  function viewOf(h){return String(h||'').replace(/\\/s\\d+$/i,'');}" in out
    assert ("    var view=viewOf(h),push=!applyingRoute&&lastView!==null"
            "&&view!==lastView;") in out
    assert ("    try{ if(push&&history.pushState) "
            "history.pushState(null,'',url);") in out
    assert ("         else if(history.replaceState) "
            "history.replaceState(null,'',url);") in out


def test_home_over_open_notebooks_is_a_view_of_its_own(out):
    assert "    if(atHome&&APP.order.length){setHash('#/home');return;}" in out
    assert "    if(parts[0]==='home'){" in out
    assert ("    updateHash();   /* Home is a view, "
            "so Back can come back to it */") in out
    # the initial route accepts it too
    assert "parts[0]==='pres'||parts[0]==='home'\n" in out


def test_back_to_the_first_entry_closes_what_opened_since(out):
    start = out.index("  function applyHash(hash){")
    # (a guide's address, a link to a file online, and a deck or Home typed
    # in before the editor has loaded, come first: app.js jvDeck)
    body = out[start:start + 2800]
    assert "    if(!parts.length){" in body
    assert "      if(open&&APP.deckClose) APP.deckClose();" in body
    assert "      if(atHome&&APP.order.length) goHome(false);" in body


def test_an_address_that_has_just_come_is_not_written_over():
    """A link is followed in two steps: the address changes, and its event
    comes a moment later. Leaving full screen writes the address a frame
    after it, and inside that frame wrote it over the link's, which then
    opened nothing."""
    src = assets.app_js()
    came = src[src.index("  window.addEventListener('hashchange',function(){")
               + len("  window.addEventListener('hashchange',"):]
    came = came[:came.index("\n  });") + 4]
    got = run_json("\n".join(lift_fn(src, n) for n in (
        "hashComing", "setHash", "viewOf", "deckHash", "updateHash")) + """
      var location={hash:'#/pres/Talk/s1',pathname:'/',search:''},timers=[],
        history={replaceState:function(a,b,u){location.hash=u.slice(1);},
          pushState:function(a,b,u){location.hash=u.slice(1);n++;}},n=0,
        hashHad=location.hash,hashWait=0,lastView='#/pres/Talk',
        applyingRoute=false,routeReady=true,routeGoing=false,
        routeOwed=false,pendingRoute=null,slide=0,went=[],
        APP={winsShut:function(){},
          deckState:function(){return {name:'Talk',slide:slide};}};
      function setTimeout(f){return timers.push(f);}
      function clearTimeout(i){if(i) timers[i-1]=null;}
      function later(){timers.splice(0).forEach(function(f){if(f) f();});}
      function nbOverShut(){}
      function routeParse(){return [];}
      function routeTo(h){went.push(h);}
      var came=""" + came + """;
      var out=[];
      slide=1;updateHash();out.push(location.hash);
      /* a link, and the address written before its event */
      location.hash='#/open/x';slide=2;updateHash();
      out.push(location.hash);
      came();later();out.push(location.hash,went);
      /* ...and what the link leaves on screen is written as ever */
      updateHash();out.push(location.hash);
      /* changed in place, with no event: written a moment later */
      location.hash='';updateHash();out.push(location.hash);
      later();out.push(location.hash,n);
      console.log(JSON.stringify(out));""")
    assert got == ["#/pres/Talk/s2", "#/open/x", "#/open/x", ["#/open/x"],
                   "#/pres/Talk/s3", "", "#/pres/Talk/s3", 1]


def test_applying_a_history_entry_never_pushes_another(out):
    """(test_a_shared_project_is_looked_at.py runs routeTo)"""
    came = out.split("  window.addEventListener('hashchange',function(){\n"
                     "    pendingRoute=null;")[1].split("\n  });")[0]
    assert came.index("lastView=viewOf(location.hash||'#/');") \
        < came.index("routeTo(location.hash);")
    assert "hashHad=location.hash;" in came
    to = out.split("  function routeTo(hash){")[1].split("\n  }")[0]
    assert "    applyingRoute=routeGoing=true;" in to
    assert "    }finally{applyingRoute=routeGoing=false;}" in to
