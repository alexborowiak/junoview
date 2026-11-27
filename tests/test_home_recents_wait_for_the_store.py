"""Home's Recent presentations is painted again once the drafts land.

Home is painted before the IndexedDB draft store has answered, and the
recent list drops every name it cannot find yet, so it would show "No
recent presentations" while the library dialog's Recent column lists
them. The library re-renders after the load, and so does Home.
"""

from __future__ import annotations


def test_home_is_repainted_after_the_drafts_load(out):
    fn = out.split("    draftsLoadDb().then(function(fresh){")[1].split("\n    });")[0]
    assert ("      if(typeof renderPresentationHub==='function') "
            "renderPresentationHub();") in fn
    assert "      if(APP.refreshChrome) APP.refreshChrome();" in fn
