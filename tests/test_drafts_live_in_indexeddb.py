"""The draft store is IndexedDB, not localStorage.

localStorage holds every draft inside a ~5 MB budget, which a deck with a
few pasted pictures does not fit: Recents would filter it out, a rename
would drop the old key and fail to write the new one, and a reload would
open a default deck in its place.

Drafts live in one in-memory map, read synchronously by everything that
used to read localStorage and written through to IndexedDB (hundreds of
megabytes). Legacy localStorage drafts are read once at boot, copied into
IndexedDB and dropped.
"""

from __future__ import annotations


def test_the_store_is_a_map_written_through_to_indexeddb(out):
    assert "  var DRAFTS={},draftsDbFull=false,draftsLoaded=false;" in out
    assert "  function draftGet(name){" in out
    fn = out.split("  function draftSet(name,json,quiet){")[1].split("\n  }")[0]
    assert "    DRAFTS[name]=json;" in fn
    assert "    idbPut(draftKey(name),json,'drafts').then(function(){" in fn
    # the legacy copy goes, and with it the quota it held
    assert ("    lsDel(draftKey(name));   /* the legacy copy: one source, "
            "its quota back */") in fn
    assert "    return true;" in fn
    fn = out.split("  function draftDel(name){")[1].split("\n  }")[0]
    assert "    delete DRAFTS[name];" in fn
    assert "    idbDel(draftKey(name),'drafts')" in fn
    assert ("  function draftNames(){\n"
            "    /* the map, not a walk of localStorage; a guide's practice "
            "file is on\n       no list (67-interactive-guides.js), nor "
            "is a visited one (57z3) */") in out


def test_one_database_two_stores(out):
    assert "      try{r=indexedDB.open('junoview',2);}catch(e){fail(e);return;}" in out
    assert "db.createObjectStore('drafts');}catch(e){}" in out
    assert "db.createObjectStore('handles');}catch(e){}" in out
    put = out.split("  function idbPut(k,v,store){")[1].split("\n  }")[0]
    assert "    store=store||'handles';" in put
    assert "  function idbAll(store){" in out
    # the save fragment does not carry its own single-store copy
    assert out.count("function idbPut(") == 1


def test_boot_reads_legacy_then_the_store(out):
    fn = out.split("  function initFirstPresentation(){")[1].split("\n  }")[0]
    assert "    draftsLoadLocal();" in fn
    assert "    var bootName=(pres&&pres.name)||'';" in fn
    assert "    draftsLoadDb().then(function(fresh){" in fn
    # the deck you were on takes the screen back, unless you have moved
    assert ("      if(fresh.indexOf(want)>=0&&pres&&pres.name===bootName\n"
            "         &&(bootName!==want||!bootStored)){") in fn
    load = out.split("  function draftsLoadLocal(){")[1].split("\n  }")[0]
    assert ("      if(lsGet(draftKey(nm))!=null) "
            "draftSet(nm,DRAFTS[nm],true);") in load


def test_every_draft_door_goes_through_the_store(out):
    # (draftsLoadLocal's one lsGet(PFX+nm) is the legacy read, on purpose)
    for old in ("lsSet(PFX+nm", "lsDel(PFX+nm",
                "lsDel(PFX+old", "lsDel(PFX+savedName", "lsGet(PFX+name)",
                "lsSet(PFX+(pres.name", "lsDel(PFX+(pres.name"):
        assert old not in out, old
    assert "    if(draftsFull()&&(saveTarget==='browser'" in out
    assert "    return !!(name&&(draftGet(name)||savedByName(name)));" in out
