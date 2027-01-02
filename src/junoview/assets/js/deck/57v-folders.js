/* 57v-folders.js: folders: separate files kept together, their front
   page, custom shows across them, and the .junoview folder on disk.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- A folder ----
     A folder is a record of its own: {name, kind:'binder', members:[{deck,
     own}], at, play, shows}. Members are presentations, logbooks and
     starboards. The record keeps the kind 'binder' so folders made earlier
     as binders or groups still open; the interface says "folder". A member
     kept in the folder (own) is a file in it; a linked member lives
     elsewhere and the folder only names it.
     On disk a folder is a directory, like a zarr store: "Name.junoview/"
     holding group.junoview.html (the record; opening it opens every
     member), one .junoview.html per member kept in it (each an ordinary
     file that opens by itself) and a "<name>.link.json" for a linked
     member, saying what it links to. Each member kept in the folder is
     bound to its file (bindFileOf), so editing it on its own saves into
     the folder through the usual file machinery (60-saving-and-export.js).
     folderPage is the folder's front page, shown where Contents is
     (openParts sends a folder here). */
  /* ---- the record: custom shows ------------------------------------------
     A show is an ordered list of RUNS, each a stretch of one member's
     slides: {deck, a, b}, from slide `a` to slide `b` by the slides'
     durable names (sid) -- so slides added, moved or removed inside a
     member leave a run meaning the slides it was made of, and a run whose
     both ends are gone is said, not silently skipped. Pure, and kept the
     same by Python's _binder_entry (the parity rule). */
  function folderShowsNorm(raw){
    var out=[],seen={};
    (Array.isArray(raw)?raw:[]).forEach(function(s){
      if(!s||typeof s!=='object') return;
      var id=(typeof s.id==='string')?s.id:'';
      if(!id||seen[id]) return;
      seen[id]=1;
      var runs=[];
      (Array.isArray(s.runs)?s.runs:[]).forEach(function(r){
        if(!r||typeof r!=='object') return;
        if(typeof r.deck!=='string'||!r.deck) return;
        /* a run that is one file's own custom show (its cut) */
        if(typeof r.cut==='string'&&r.cut){
          runs.push({deck:r.deck,cut:r.cut});return;}
        if(typeof r.a!=='string'||!r.a) return;
        runs.push({deck:r.deck,a:r.a,
          b:(typeof r.b==='string'&&r.b)?r.b:r.a});
      });
      var nm=(typeof s.name==='string'&&s.name.trim())?s.name.trim()
        :'Custom show';
      out.push({id:id,name:nm.slice(0,120),runs:runs});
    });
    return out;
  }
  /* where a run's slides are in a deck: [first, last] by index, or null
     when neither end is there any more. Pure. */
  function folderRunRange(sids,run){
    var ia=sids.indexOf(run.a),ib=sids.indexOf(run.b);
    if(ia<0&&ib<0) return null;
    if(ia<0) ia=ib;
    if(ib<0) ib=ia;
    return ia<=ib?[ia,ib]:[ib,ia];
  }
  /* where a run's slides are in deck `d`: [first, last] -- a run that is
     one of the file's own custom shows spans that show's slides, the
     others between them skipped as they play (folderSkip) */
  function folderRunSpan(d,run){
    if(!d) return null;
    if(run.cut){
      if(!(d.cuts&&d.cuts[run.cut])) return null;
      var lo=-1,hi=-1;
      (d.slides||[]).forEach(function(s,i){
        if(inCut(s,run.cut)){if(lo<0) lo=i;hi=i;}});
      return lo<0?null:[lo,hi];
    }
    return folderRunRange(folderSidsOf(d),run);
  }
  /* the slides of a run that are shown: not a hidden one, nor a version
     beside the one in use */
  function folderRunShown(d,run){
    var g=folderRunSpan(d,run),out=[];
    for(var i=g?g[0]:0;g&&i<=g[1];i++){
      var s=d.slides[i];
      if(s&&!s.hide&&!slideIsAltOf(d,i)&&(!run.cut||inCut(s,run.cut)))
        out.push(i);
    }
    return out;
  }
  function folderRunCount(d,run){return folderRunShown(d,run).length;}
  /* the slides' names, as stored -- '' for a slide not named yet */
  function folderSidsOf(d){
    return ((d&&d.slides)||[]).map(function(s){return (s&&s.sid)||'';});
  }
  /* name every slide that has none (ensureSids' rule, on any deck; `look`:
     by the name it has when its file is only looked at); true when one was
     named. Pure on its argument. */
  function folderMint(slides,look){
    var seen={},hit=false;
    (slides||[]).forEach(function(sl,i){
      if(!sl) return;
      if(!sl.sid||seen[sl.sid]){
        sl.sid=look?sidLooked(sl,i):'s'+Math.random().toString(36).slice(2,8);
        hit=true;}
      seen[sl.sid]=1;
    });
    return hit;
  }
  /* does folder `a` hold `b`, at any depth? */
  function folderContains(a,b,seen){
    seen=seen||{};
    if(seen[a]) return false;
    seen[a]=1;
    var f=presFacts(a);
    if(!f||f.kind!=='binder') return false;
    return (f.members||[]).some(function(d){
      return d===b||folderContains(d,b,seen);});
  }
  /* every file of a folder, folders in it opened, in order: [{deck}] */
  function folderFlat(nm,seen){
    seen=seen||{};
    if(seen[nm]) return [];
    seen[nm]=1;
    var b=binderRec(nm),out=[];
    (b?b.members:[]).forEach(function(m){
      if(folderIsOne(m.deck)) out=out.concat(folderFlat(m.deck,seen));
      else out.push({deck:m.deck});
    });
    return out;
  }
  function folderDeck(name){
    if(!name) return null;
    return (pres&&pres.name===name)?pres:(loadDraft(name)||savedByName(name));
  }
  function folderIsOne(name){
    var f=name&&presFacts(name);
    return !!(f&&f.kind==='binder');
  }
  /* every slide of `name` named, written where the deck is kept; the
     names, in order */
  function folderSids(name){
    if(pres&&pres.name===name){ensureSids();return folderSidsOf(pres);}
    var d=folderDeck(name);
    if(!d) return [];
    if(folderMint(deep(d.slides||[]))){
      closedDeckEdit(name,function(x){return folderMint(x.slides,true);});
      folderOweDeck(name);
      d=folderDeck(name);
    }
    return folderSidsOf(d);
  }
  /* A deck that is not on screen and was changed here is written to its
     file, if it has one (fileOwe), or to the project's (cpsColKept, from
     its browser copy). */
  function folderOweDeck(name){
    if(pres&&pres.name===name) return;
    if(typeof fileOwe==='function'&&deckMeta(name).home==='file') fileOwe(name);
    else if(APP.mode==='app'&&draftGet(name)&&savedDeck(projectPres,name))
      cpsColKept(name);
    if(APP.mode==='app'&&typeof scheduleAutosave==='function')
      scheduleAutosave();
  }
  function folderShowId(b){
    var n=1,have={};
    (b.shows||[]).forEach(function(s){have[s.id]=1;});
    while(have['f'+n]) n++;
    return 'f'+n;
  }
  function folderShowEdit(nm,fn){
    return binderEdit(nm,function(b){
      b.shows=(b.shows||[]).slice();
      if(fn(b)===false) return false;
    });
  }
  /* ---- The folder's tabs ----
     The bar under the slide lists every file of the folder, one tab each. */
  /* One tab per file, as one row per file in File control. A file's own
     headings are parts of that presentation, never tabs. A file holding
     other presentations is split into one file each as the folder opens
     (folderOneEach). */
  function folderTabs(b,onScreen,here){
    return binderTabs(b,onScreen,here);
  }
  /* ---- Playing a folder ----
     A show of one file ends at its last slide. A show of the project goes
     on from file to file: Present all plays every file in order, a custom
     show its runs. advance() and backStep() ask folderPlayOn at the ends of
     what is shown.
     slideSkipped asks folderSkip, so the counter, the presenter and the
     arrows all follow the run. The play state ends with the show
     (setUIModeRun). */
  var folderPlay=null;   /* {folder, show, runs, i} */
  /* the run the file on screen is played as, or null */
  function folderRunNow(){
    var r=folderPlay&&pres&&folderPlay.runs[folderPlay.i];
    return r&&r.deck===pres.name?r:null;
  }
  function folderSkip(i){
    var r=folderRunNow();
    if(!r) return false;
    var g=folderRunSpan(pres,r);
    if(!g||i<g[0]||i>g[1]) return true;
    return !!(r.cut&&!inCut(pres.slides[i],r.cut));
  }
  /* the project's custom show says which slides of this file are shown, so
     the custom show the file was last played as does not (slideSkipped) */
  function folderPicks(){return !!(folderPlay&&folderPlay.show&&folderRunNow());}
  /* the run after (1) or before (-1) the one at `i` that shows anything:
     {j, r, shown}; null where there is none. The presenter window asks
     too, for the file that comes next. */
  function folderRunNext(i,dir){
    for(var j=i+dir;j>=0&&j<folderPlay.runs.length;j+=dir){
      var r=folderPlay.runs[j],d=folderDeck(r.deck),
        shown=d?folderRunShown(d,r):[];
      if(shown.length) return {j:j,r:r,shown:shown};
    }
    return null;
  }
  /* a file gone to by hand, from the Talk panel or Open now: the show goes
     on from there, and not from the file it was in */
  function folderPlayAt(deck){
    if(!folderPlay||folderRunNow()&&deck===pres.name) return;
    var rs=folderPlay.runs,n=rs.length;
    for(var k=1;k<=n;k++){
      var j=(folderPlay.i+k)%n;
      if(rs[j].deck===deck){folderPlay.i=j;return;}
    }
  }
  function folderPlayOn(dir){
    if(!folderPlay||mode!=='view') return false;
    var to=folderRunNext(folderPlay.i,dir);
    if(to){
      var r=to.r,at=to.shown[dir>0?0:to.shown.length-1];
      folderPlay.i=to.j;
      if(binderCtx&&binderHas(binderCtx.name,r.deck))
        binderShow(r.deck,at,dir<0);
      else goFile(function(){
        /* a file of a folder in this one: shown as itself */
        if(r.deck!==pres.name){
          noteOpenSlide(pres.name,cur);
          loadPresentation(r.deck);activePane=-1;
        }
        cur=at;
      },dir<0);
      return true;
    }
    return false;
  }
  /* A show started on File control ends there, with the tabs that were
     open: the files it went through are not opened by it. */
  var folderPlayFrom=null;   /* {nm, tabs, empty, deck, at} */
  function folderPlayEnd(){
    var f=folderPlayFrom;
    folderPlay=null;folderPlayFrom=null;
    if(f) setTimeout(function(){
      if(mode!=='edit'||deckEl.hidden||binderOn()!==f.nm) return;
      if(!f.empty&&pres.name!==f.deck&&binderHas(f.nm,f.deck))
        binderShow(f.deck,f.at);
      projTabsSet(f.nm,f.tabs);
      if(f.empty) projEmptyOpen(f.nm); else folderPage(f.nm);
      renderPresTabs();
    },0);
  }
  /* is there anything of the project for Present > All files to play? */
  function folderShows(nm){
    return folderFlat(nm).some(function(x){
      var f=presFacts(x.deck);
      return !!f&&f.kind!=='notes'&&f.kind!=='binder';});
  }
  /* PRESENT with a page of the project's own up: on File control the
     project is what is shown (pjShowStart); a picture's page has no
     show */
  function folderPresentHere(){
    var nm=fdpName();
    if(projUp()!=='files'||!nm||!pjfAny(nm)) return;
    pjShowStart(nm);
  }
  /* the show starts: `showId` a custom show, '' every file in order,
     or `deck` one file from its start */
  function folderPresent(nm,showId,deck){
    var b=binderRec(nm);
    if(!b) return;
    flushTextEdits();
    /* the custom shows' dialog goes as the show starts: open, its keys
       were the show's arrows */
    folderShowsClose();
    var first=null;
    /* from the first of the runs with something to show */
    function play(runs,show){
      runs.some(function(r,j){
        var d=folderDeck(r.deck),shown=d?folderRunShown(d,r):[];
        if(!shown.length) return false;
        folderPlay={folder:nm,show:show,runs:runs,i:j};
        first={deck:r.deck,at:shown[0]};
        return true;
      });
      return !!first;
    }
    if(showId){
      var sh=(b.shows||[]).filter(function(s){return s.id===showId;})[0];
      if(!sh){toast('That custom show was deleted',5000);return;}
      if(!play(sh.runs.slice(),showId)){
        toast('“'+sh.name+'” has no slides to show yet. Pick slides and choose '
          +'Add to a custom show',7000);
        return;
      }
    } else if(deck){
      folderPlay=null;
      var dd=folderDeck(deck);
      if(dd&&(dd.slides||[]).length) first={deck:deck,at:0};
      if(!first){toast('“'+deck+'” has no slides to show yet',5000);return;}
    } else {
      /* Present all: every file in order, the files of folders in it too,
         each from its first slide to its last */
      var runs=[];
      folderFlat(nm).forEach(function(x){
        var d=folderDeck(x.deck);
        if(!d||!(d.slides||[]).length||isBinderPres(d)
           ||presKind(d)==='notes') return;
        var sids=folderSids(x.deck);
        runs.push({deck:x.deck,a:sids[0],b:sids[sids.length-1]});
      });
      if(!play(runs,'')){
        toast('The project has no slides to show yet',5000);return;}
    }
    folderPlayFrom=$('#deck-folder')?{nm:nm,empty:projPageKey==='empty',
      tabs:projTabsRaw(nm,projRec(nm)),deck:pres.name,at:cur}:null;
    if(projPageKey) projPageClose(true);
    folderPageClose();
    binderCtx={name:nm};
    /* a file in a folder in this one is shown as itself */
    if(!binderHas(nm,first.deck)){
      lsSet(PFX+'last',first.deck);loadPresentation(first.deck);
      cur=first.at;activePane=-1;
      if(deckEl.hidden) openDeck('edit'); else refresh();
    } else binderShow(first.deck,first.at);
    var p=$('#dc-play');
    if(p) p.click();
  }
  /* ---- Moving slides between files ----
     A slide takes with it what it needs: its pictures and figures (emb),
     its clips and plots (media), its master, the sets its linked copies
     belong to, the layout it names, and the values, sources, scripts and
     text styles it uses (55b). A set, a master or a layout that is another
     one there under the same id gets an id of its own. A slide copied from
     a linked part becomes the file's own (partFree); its heading is the one
     it lands under, and it follows a collection only where `dst` is made
     from the same one (cpsCome). `slides` are changed, and `dst` is a file
     they go into. */
  function folderCarry(src,dst,slides){
    slides.forEach(function(s){cpsCome(s,(src.col&&src.col.name)||'',dst);});
    var txt=JSON.stringify(slides);
    if(typeof kitCarryColours==='function')
      kitCarryColours((src.tokens&&src.tokens.c)||{},dst,slides);
    ['emb','media'].forEach(function(k){
      var m=src[k];
      if(!m||typeof m!=='object') return;
      Object.keys(m).forEach(function(key){
        if(txt.indexOf(JSON.stringify(key))<0) return;
        if(!dst[k]||typeof dst[k]!=='object') dst[k]={};
        if(!dst[k][key]) dst[k][key]=deep(m[key]);
      });
    });
    var sc=src.components||{},cmap={};
    function cmp(id){
      if(typeof id!=='string'||!sc[id]) return id;
      if(cmap[id]) return cmap[id];
      if(!dst.components||typeof dst.components!=='object') dst.components={};
      var st=dst.components,want=JSON.stringify(sc[id]),to=id,n=1;
      if(st[id]&&JSON.stringify(st[id])!==want){
        to=Object.keys(st).filter(function(k){
          return JSON.stringify(st[k])===want;})[0]||'';
        while(!to) if(!st['c'+(++n)]) to='c'+n;
      }
      if(!st[to]) st[to]=deep(sc[id]);
      return (cmap[id]=to);
    }
    var sm=src.masters||{},mmap={};
    function mast(id){
      var m=sm[id],to=mmap[id]||'',n=1;
      if(to||!m) return to;
      if(!dst.masters||typeof dst.masters!=='object') dst.masters={};
      m=mastSets(deep(m),cmp);
      var want=JSON.stringify(m);
      Object.keys(dst.masters).forEach(function(k){
        if(!to&&JSON.stringify(dst.masters[k])===want) to=k;});
      if(!to){
        to=id;
        while(dst.masters[to]) to='m'+(++n);
        dst.masters[to]=m;
      }
      return (mmap[id]=to);
    }
    slides.forEach(function(s){
      (s.annots||[]).forEach(function(a){if(a&&a.cmp) a.cmp=cmp(a.cmp);});
      if(s.mast) s.mast=mast(s.mast);
      if(!s.mast) delete s.mast;
      alongLay(alongLayOf(src,s),dst,s,mast);
    });
    alongMarks(src,dst,txt);
    var objs=alongObjs(slides);
    alongPut(alongOf(src,objs),dst,objs);
  }
  /* the slides named `sids` of `from` into `to`, before the slide named
     `before` (its end when none); copied when `copy`. '' when done, else
     why not. */
  var folderMoved=[];   /* the names the last move's slides have now */
  /* ---- Undo across files ----
     A move changes two files, but the editor's undo covers only the file
     on screen. Each move therefore keeps both files as they were, and
     Undo on the folder's page (its button, Ctrl+Z) restores both. A
     rename, a delete and a move within the project are its steps too:
     a step is the files as they were (`snaps`) and as it left them
     (`did`), or a `run` that puts one back. Only what the step changed
     goes back: what was done since stays (folderUndoPuts). What a step
     made (a new file, a copy, files added) is taken away again (`made`:
     57w projUnmake).
     While the page is up, Undo is only this (10-decks.js histOnFiles):
     the file behind it may be another project's. A step undone leaves one
     that does it over again, for Redo (folderUndo). */
  var folderUndos=[],folderRedos=[],folderUndoHold=0,
    folderAgain=0,   /* a step is being done over again: Redo keeps the rest */
    folderStays='';   /* what the last undo left there, and why */
  function folderSnap(name){
    if(pres&&pres.name===name) return JSON.stringify(pres);
    var raw=draftGet(name);
    if(raw) return raw;
    var d=savedByName(name);
    return d?JSON.stringify(d):'';
  }
  /* `files`: the project's own files (by id) that go with it; their bytes
     are read before they are deleted, and put back by the undo */
  function folderUndoPush(label,names,files){
    var snaps={},u={label:label,snaps:snaps};
    names.forEach(function(n){var j=folderSnap(n);if(j) snaps[n]=j;});
    if(files&&files.length) u.bytes=projFilesHold(files);
    folderUndoKeep(u);
  }
  function folderUndoKeep(u){
    if(folderUndoHold) return;
    if(!folderAgain) folderRedos=[];
    folderUndos.push(u);
    if(folderUndos.length>20) folderUndos.shift();
    folderUndoDid(u);
    updateUndoBtns();
  }
  /* The step of `l` (folderUndos or folderRedos) to take next: the last
     one of the project on the page, or of any while no page is up. A step
     is of every project whose list, or whose file, it changed: a move
     between two is of both. -1 for none. */
  function folderUndoNext(l){
    var bn=fdpName(),b=bn&&binderRec(bn),i=l.length-1;
    function here(n){
      return n===bn||b.members.some(function(m){return m.deck===n;});}
    while(b&&i>=0&&!Object.keys(l[i].snaps||{}).concat(l[i].names||[])
      .some(here)) i--;
    return i;
  }
  /* the files as the step leaves them, read once it is done (a delete is
     kept before it is made), and the versions of each one it deleted
     (`vers`: histDrop, 45-images.js) */
  function folderUndoDid(u){
    if(u.snaps) Promise.resolve().then(function(){
      var gone=typeof histGone==='undefined'?{}:histGone;
      u.did={};u.vers={};
      Object.keys(u.snaps).forEach(function(n){
        u.did[n]=folderSnap(n);
        if(!u.did[n]&&gone[n]) u.vers[n]=gone[n];});});
  }
  /* the files a project's record names, renamed: `to` gives a name's new
     one */
  function folderRecNames(r,to){
    (r.members||[]).forEach(function(m){if(m&&m.deck) m.deck=to(m.deck);});
    if(r.at) r.at=to(r.at);
    (r.shows||[]).forEach(function(s){
      (s&&s.runs||[]).forEach(function(x){
        if(x&&x.deck) x.deck=to(x.deck);});});
  }
  /* A file renamed has its new name in the steps kept before that. A
     project's own files are named for it ("Thesis - Plan"). */
  function folderUndoNames(old,nm){
    var pre=folderIsOne(nm)?old+' - ':'';
    function to(n){
      return n===old?nm
        :pre&&n.indexOf(pre)===0?nm+n.slice(old.length):n;}
    var all=folderUndos.concat(folderRedos);
    all.concat(all.map(function(u){return u.again;}).filter(Boolean))
      .forEach(function(u){
      /* (the step deleted the file so called: this is a newer one) */
      if(u.did&&u.did[old]==='') return;
      ['snaps','did'].forEach(function(k){
        var o=u[k];
        if(!o) return;
        u[k]={};
        Object.keys(o).forEach(function(n){
          var d=null;
          try{d=JSON.parse(o[n]);}catch(e){d=null;}
          if(d){if(d.name) d.name=to(d.name);folderRecNames(d,to);}
          u[k][to(n)]=d?JSON.stringify(d):o[n];});
      });
      var vers=u.vers;
      if(vers){
        u.vers={};
        Object.keys(vers).forEach(function(n){u.vers[to(n)]=vers[n];});
      }
      if(u.names) u.names=u.names.map(to);
    });
  }
  /* `was` and `did` are a file, or a part of one, before and after a step,
     and `now` as it is: `now` with the step taken back and what was done
     since left alone. A list is matched by its items' own names (a slide's
     sid, a member's deck, an id, the words themselves). Where one part was
     changed by both, it stays as it is now. */
  function folderUndoPart(was,did,now){
    function key(x){return typeof x==='string'?x
      :(x&&(x.sid||x.deck||x.oid||x.id))||'';}
    function same(a,b){return JSON.stringify(a)===JSON.stringify(b);}
    function plain(o){return !!o&&typeof o==='object'&&!Array.isArray(o);}
    /* {name: item}; null for a list whose items cannot be told apart */
    function named(l){
      var o=Object.create(null);
      return Array.isArray(l)&&l.every(function(x){
        var k=key(x);
        if(!k||k in o) return false;
        o[k]=x;return true;})?o:null;
    }
    if(same(was,did)) return now;
    if(same(did,now)) return was;
    if(plain(was)&&plain(did)&&plain(now)){
      var o=Object.assign({},now);
      Object.keys(Object.assign({},was,did)).forEach(function(k){
        var v=folderUndoPart(was[k],did[k],now[k]);
        if(v===undefined) delete o[k]; else o[k]=v;});
      return o;
    }
    var W=named(was||[]),D=named(did||[]),N=named(now||[]);
    if(!W||!D||!N) return now;
    /* what it added goes, and what it changed goes back */
    var out=(now||[]).filter(function(x){
      var k=key(x);return !(k in D)||k in W;}).map(function(x){
      var k=key(x);
      return k in D?folderUndoPart(W[k],D[k],x):x;});
    /* an order it changed too */
    var ord=(was||[]).map(key).filter(function(k){return k in D;});
    if(!same(ord,(did||[]).map(key).filter(function(k){return k in W;}))){
      var at=named(out);
      ord=ord.filter(function(k){return k in at;});
      out=out.map(function(x){return key(x) in W?at[ord.shift()]:x;});
    }
    /* what it took out comes back, each after the one it followed */
    (was||[]).forEach(function(x,i){
      if(key(x) in D||key(x) in N) return;
      var ks=out.map(key),j=i-1;
      while(j>=0&&ks.indexOf(key(was[j]))<0) j--;
      out.splice(j<0?0:ks.indexOf(key(was[j]))+1,0,x);
    });
    return was===undefined&&!out.length?undefined:out;
  }
  /* What undoing step `u` writes, by file (`now`: the files as they are).
     A file gone since stays gone. A deleted file whose name a newer one
     has comes back under a free name (noted in `ren`), a deleted picture at
     a free path. A slide moved goes back as it now is, and one the step
     added and that was worked on since stays. */
  function folderUndoPuts(u,now,ren){
    var was={},did={},cur={},left={},came={},puts={};
    ren=ren||{};
    function read(t){
      try{return JSON.parse(t)||null;}catch(e){return null;}}
    function to(n){return ren[n]||n;}
    function slides(d){return Array.isArray(d&&d.slides)?d.slides:[];}
    function has(d,s){
      return slides(d).filter(function(x){return x&&s&&x.sid===s.sid;})[0];}
    Object.keys(u.snaps).forEach(function(n){
      was[n]=read(u.snaps[n]);cur[n]=read(now[n]);
      did[n]=u.did?read(u.did[n]):cur[n];
      if(!did[n]&&cur[n]){
        var k=1;
        do{ren[n]=n+' '+(++k);}
        while(u.snaps[ren[n]]||folderSnap(ren[n]));
      }
      if(!was[n]||!did[n]) return;
      slides(was[n]).forEach(function(s){
        if(s&&s.sid&&!has(did[n],s)) left[s.sid]=1;});
      slides(did[n]).forEach(function(s){
        if(s&&s.sid&&!has(was[n],s)) came[s.sid]=[s,has(cur[n],s)];});
    });
    Object.keys(u.snaps).forEach(function(n){
      var w=was[n],d=did[n],c=cur[n];
      if(!w||(d&&!c)) return;
      w.name=to(w.name||n);folderRecNames(w,to);
      if(!d){puts[to(n)]=w;return;}
      if(isBinderPres(w)){
        var r=puts[n]=folderUndoPart(w,d,c);
        (r.files||[]).forEach(function(f){
          if(!(c.files||[]).some(function(x){return x.id===f.id;}))
            f.path=projFreePath(r,f.path,f.id);});
        return;
      }
      w.slides=slides(w).map(function(s){
        var m=s&&left[s.sid]&&!has(d,s)&&came[s.sid];
        return m&&m[1]?folderUndoPart(s,m[0],m[1]):s;});
      d.slides=slides(d).filter(function(s){
        var m=s&&came[s.sid];
        return !m||left[s.sid]||!m[1]
          ||JSON.stringify(m[0])===JSON.stringify(m[1]);});
      puts[n]=Object.assign({},u.did&&u.did[n]===now[n]?w:c,
        {slides:folderUndoPart(w.slides,d.slides,slides(c))});
    });
    return puts;
  }
  /* `step`: the one to take back, when it is not the next (a message's
     Undo). A step undone leaves the one that does it over again, for Redo,
     and that one leaves another for Undo: the files as they are now
     (`snaps`), what takes away what came back (`made`), or the action
     itself (`run`: true, or a promise, once it is done, or the step the
     other way). */
  function folderUndo(redo,step){
    var l=redo?folderRedos:folderUndos,
      i=step?l.indexOf(step):folderUndoNext(l),
      u=i<0?null:l.splice(i,1)[0];
    folderStays='';
    if(!u) return '';
    function other(x){
      if(!x) return;
      (redo?folderUndos:folderRedos).push(x);
      folderUndoDid(x);
      updateUndoBtns();
    }
    updateUndoBtns();
    if(u.made){
      var back=projUnmake(u);
      other(back);
      return back?u.label:'';
    }
    if(u.run){
      var ran=null,over=function(){folderAgain--;};
      folderAgain++;
      try{ran=u.run(u);}catch(e){}
      Promise.resolve(ran).then(over,over);
      if(ran&&ran.run) other(ran);
      return ran?u.label:'';
    }
    if(u.before&&u.before(u)===false) return '';
    var now={},names=Object.keys(u.snaps);
    /* (a slide made since may have no name of its own yet) */
    names.forEach(function(n){folderSids(n);now[n]=folderSnap(n);});
    var ren={},puts=folderUndoPuts(u,now,ren),
      all=names.every(function(n){return puts[n];}),
      came=u.again||u.then?[]:Object.keys(puts).filter(function(n){
        return !now[n];});   /* deleted by the step */
    /* what Undo took away is there again, to be taken away as before
       (under a name a newer file has by now, it is not) */
    if(all&&u.again) other(u.again);
    else if(all&&u.redo)
      other({label:u.label,names:u.names.slice(),run:u.redo});
    else if(all&&!u.then&&!came.length) other({label:u.label,snaps:now});
    else if(!came.length&&!u.again){folderRedos=[];updateUndoBtns();}
    /* the versions of a file it deleted, before its file is written again:
       they go in it */
    Object.keys(u.vers||{}).forEach(function(n){
      var to=ren[n]||n;
      if(puts[to]) histPutBack(to,u.vers[n]);});
    Object.keys(puts).forEach(function(n){
      var d=puts[n];
      if(pres&&pres.name===n){
        pres=normPres(d);pres.name=n;
        cur=Math.max(0,Math.min(cur,(pres.slides||[]).length-1));
        markDirty();refresh();
      } else {
        draftSet(n,JSON.stringify(d),true);
        folderOweDeck(n);
        /* a project kept on disk writes its record, and its files, again */
        if(isBinderPres(d)){
          projDirtyBy(n,now[n]?JSON.parse(now[n]):null,d);
          folderOweFiles(n);folderOwe(n);
        }
      }
    });
    /* The step changed the project's copy of each file as well
       (junoview_project.json, closedDeckEdit): that goes back too. A
       project's own file that is back is in it again, beside the record
       that lists it. */
    Object.keys(puts).forEach(function(n){
      var d=pres&&pres.name===n?null:loadDraft(n);
      if(d&&!isBinderPres(d)&&(savedDeck(projectPres,n)||binderOwnOf(n)))
        projectKeepNew(d);
    });
    if(typeof pvForget==='function') pvForget();
    if(u.bytes) u.bytes.then(projFilesBack);
    if(u.then) u.then(u,ren);
    if(came.length){
      var bn=names.filter(function(n){
        return now[n]&&isBinderPres(puts[n]);})[0];
      if(bn) other(projGoneStep(u.label,bn,came,JSON.parse(now[bn])));
      else {folderRedos=[];updateUndoBtns();}
    }
    return u.label;
  }
  function folderMoveSlides(from,sids,to,before,copy){
    folderMoved=[];
    var src=folderDeck(from),dst=folderDeck(to);
    if(!src||!dst) return 'That file is not in this browser';
    if(isBinderPres(src)||isBinderPres(dst))
      return 'Slides move between files, not into a project';
    var sk=presKind(src)||'',dk=presKind(dst)||'';
    if(sk==='logbook'||dk==='logbook')
      return 'Logbook pages move only within their logbook';
    if(dk==='starboard') return 'A starboard has no slides';
    if(sk==='notes'||dk==='notes') return 'A notes page has no slides';
    var have=folderSidsOf(src),idx=[];
    sids.forEach(function(s){var i=have.indexOf(s);if(i>=0) idx.push(i);});
    idx.sort(function(a,b){return a-b;});
    if(!idx.length) return 'Those slides are no longer in that file';
    /* (each slide named, which is how the undo tells them apart) */
    folderSids(from);folderSids(to);
    src=folderDeck(from);dst=folderDeck(to);
    folderUndoPush((copy?'Copy of ':'Move of ')+idx.length+' slide'
      +(idx.length===1?'':'s')+(from===to?' in “'+from+'”'
        :' from “'+from+'” into “'+to+'”'),from===to?[from]:[from,to]);
    if(from===to&&!copy){
      /* within one file: its own order */
      var tgt=function(d){
        var keep=idx.map(function(i){return d.slides[i];});
        var bi=before?folderSidsOf(d).indexOf(before):-1;
        if(bi>=0&&idx.indexOf(bi)>=0) return false;
        var rest=d.slides.filter(function(s,i){return idx.indexOf(i)<0;});
        var at=bi<0?rest.length:rest.indexOf(d.slides[bi]);
        var sec=at>0?rest[at-1].sec:(rest[0]&&rest[0].sec);
        keep.forEach(function(s){if(sec) s.sec=sec; else delete s.sec;});
        d.slides=rest.slice(0,at).concat(keep,rest.slice(at));
        return true;
      };
      if(pres&&pres.name===from){
        if(!tgt(pres)) return '';
        normSections();markDirty();refresh();
      } else {closedDeckEdit(from,tgt);refForget(from);folderOweDeck(from);}
      return '';
    }
    var moving=idx.map(function(i){
      var c=deep(src.slides[i]);
      delete c.sec;delete c.cuts;delete c.alt;
      if(typeof partFree==='function') partFree(c,src);
      if(copy) delete c.sid;
      /* A copy must not take the labels its source keeps, or every \ref to
         the slide and its figures would point at the copy. Every label is
         stripped, not only those in the index: the file on screen may not
         belong to this project, and then the index does not see the
         source. */
      if(copy) refStripLabels(c);
      return c;
    });
    /* a slide's name is its file's: one already used there (two copies
       of one file) is named afresh, and the pick follows it */
    var taken={};
    folderSidsOf(dst).forEach(function(x){if(x) taken[x]=1;});
    folderMoved=moving.map(function(c){
      if(c.sid&&taken[c.sid]) c.sid='s'+Math.random().toString(36).slice(2,8);
      return c.sid||'';
    });
    folderMint(moving);
    var map=Object.create(null),lost=0;
    moving.forEach(function(c,j){map[have[idx[j]]||'']=c.sid;});
    function into(d){
      /* (run on each copy kept of that file, with the slides as they were) */
      var add=deep(moving);
      folderCarry(src,d,add);
      var list=Array.isArray(d.slides)?d.slides:(d.slides=[]);
      var bi=before?folderSidsOf(d).indexOf(before):-1;
      var at=bi<0?list.length:bi;
      var sec=at>0?list[at-1].sec:(list[0]&&list[0].sec);
      add.forEach(function(s){if(sec) s.sec=sec;capsOfCopy(s,list);});
      /* a copy in the same file goes where the slide it is of does */
      if(from!==to) lost=linksHere(add,map,list);
      d.slides=list.slice(0,at).concat(add,list.slice(at));
      return true;
    }
    function out(d){
      var hs=folderSidsOf(d);
      var gone={};
      sids.forEach(function(s){gone[s]=1;});
      var n=d.slides.length;
      d.slides=d.slides.filter(function(s,i){return !gone[hs[i]];});
      /* a file is never left with no slides */
      if(!d.slides.length){d.slides=[emptySlide()];folderMint(d.slides);}
      return d.slides.length!==n;
    }
    /* In the desktop app a closed file with no draft is edited in place
       (closedDeckEdit). The references index caches each closed file's
       walk until its object changes, so it would still find moved figures
       in the file they left. Each closed file changed here is walked
       again (refForget). */
    if(pres&&pres.name===to){into(pres);normSections();markDirty();}
    else {closedDeckEdit(to,into);refForget(to);folderOweDeck(to);}
    linksLost(lost);
    if(!copy){
      if(pres&&pres.name===from){
        out(pres);
        cur=Math.max(0,Math.min(cur,pres.slides.length-1));
        normSections();markDirty();
      } else {closedDeckEdit(from,out);refForget(from);folderOweDeck(from);}
    }
    /* Half a move is not this file's to undo, so its history ends at the
       move. The move is undone from File control, which restores both
       files. */
    if(!copy&&pres&&(pres.name===to||pres.name===from)) histReset();
    if(pres&&(pres.name===to||pres.name===from)) refresh();
    if(typeof pvForget==='function') pvForget();
    return '';
  }
  /* ---- Files into one ----
     Join into one file makes one file from a folder, a heading per file. */
  /* every piece of words in `v` through `fn`, given the words and their
     key; pictures and figures are left as they are */
  function folderWords(v,fn){
    Object.keys(v).forEach(function(k){
      if(k==='src'||k==='emb'||k==='media') return;
      if(typeof v[k]==='string') v[k]=fn(v[k],k);
      else if(v[k]&&typeof v[k]==='object') folderWords(v[k],fn);
    });
    return v;
  }
  /* the labels and bookmarks in a file: {lbl: {name: 1}, bm: {name: 1}} */
  function folderMarks(d){
    var got={lbl:{},bm:{}};
    folderWords(d,function(t,k){
      if(k==='lbl') refNames(t).forEach(function(n){got.lbl[n]=1;});
      else if(t.indexOf('data-')>=0||t.indexOf('\\label')>=0){
        t.replace(/\bdata-(lbl|bm)="([^"]*)"/g,function(all,at,v){
          v.split(/\s+/).forEach(function(n){if(n) got[at][n]=1;});});
        t.replace(new RegExp(LABEL_RE.source,'g'),function(all,n){
          got.lbl[n]=1;});
      }
      return t;
    });
    return got;
  }
  /* What the words of `d` name goes into `out`, the file `d` is joined
     onto: footnotes, page versions, values, sources and text styles. A name
     both files have for different things is changed in the words of `d`, and
     so is a label or a bookmark both have, so each mark still finds its
     own. Its scripts come too, all of them: any code of its may use one.
     Returns the copy of `d` to join. */
  function folderJoinTake(out,d){
    d=deep(d);
    var to={},mine=folderMarks(d),held=folderMarks(out),vals={},old={};
    function has(m,k){return !!m&&Object.prototype.hasOwnProperty.call(m,k);}
    function put(k,n){return has(to[k],n)?to[k][n]:n;}
    function clash(k,a,b,most,same,sep){
      var m=to[k]={},used={};
      Object.keys(a||{}).forEach(function(n){
        if(!has(b,n)||(same&&same(a[n],b[n]))) return;
        var i=2,t;
        do t=n.slice(0,most-4)+(sep||'-')+(i++);
        while(has(a,t)||has(b,t)||has(used,t));
        used[t]=1;m[n]=t;
      });
    }
    function say(e,f){
      return String((e||{})[f]||'').toLowerCase().replace(/[^a-z0-9]+/g,'');}
    (d.vals||[]).forEach(function(x){vals[x.n]=x.v;});
    (out.vals||[]).forEach(function(x){old[x.n]=x.v;});
    clash('lbfn',d.lbfn,out.lbfn,40);
    clash('lbver',d.lbver,out.lbver,24);
    clash('vals',vals,old,32,function(a,b){return a===b;});
    clash('bib',d.bib,out.bib,120,function(a,b){
      return say(a,'doi')&&say(b,'doi')?say(a,'doi')===say(b,'doi')
        :say(a,'title')===say(b,'title');});
    clash('lbl',mine.lbl,held.lbl,64);
    clash('bm',mine.bm,held.bm,40,null,'_');
    var AT={fn:'lbfn',ver:'lbver',lbl:'lbl',bm:'bm'},
      TOK=new RegExp('\\\\(?:label|'+REF_CMDS+')\\*?\\x7b[^\\x7d]*\\x7d','g');
    folderWords(d,function(t,k){
      if(k==='lbl') return refNames(t).map(function(n){
        return put('lbl',n);}).join(' ')||t;
      if(t.indexOf('data-')>=0)
        t=t.replace(/\bdata-(fn|ver|lbl|bm|to)="([^"]*)"/g,function(all,at,v){
          if(at==='to') v=v.slice(0,2)+put(v.charAt(0)==='b'?'bm':'lbl',v.slice(2));
          else v=v.split(' ').map(function(n){return put(AT[at],n);}).join(' ');
          return 'data-'+at+'="'+v+'"';});
      if(t.indexOf('\\')>=0) t=t.replace(TOK,function(all){
        var i=all.indexOf('\x7b');
        return all.slice(0,i)+all.slice(i).replace(new RegExp(REF_LBL,'g'),
          function(n){return put('lbl',n);});});
      if(t.indexOf('[@')>=0||t.indexOf('\\cite')>=0)
        t=t.replace(new RegExp(CITE_RE.source,'g'),function(all){
          var i=all.indexOf(all.charAt(0)==='['?'@':'\x7b')+1;
          return all.slice(0,i)+all.slice(i).replace(/[^\s;,\]@\x7b\x7d]+/g,
            function(n){return put('bib',n);});});
      if(t.indexOf(VAL_OPEN)>=0){
        var rs=refMathsRanges(t);
        t=t.replace(new RegExp(VAL_RE.source,'g'),function(all,n,off){
          return !has(to.vals,n)||rs.some(function(r){
            return off>=r[0]&&off<r[1];})?all:valTok(to.vals[n]);});
      }
      return t;
    });
    ['lbfn','lbver','bib'].forEach(function(k){
      Object.keys(d[k]||{}).forEach(function(n){
        if(!out[k]||typeof out[k]!=='object') out[k]={};
        if(!has(out[k],put(k,n))) out[k][put(k,n)]=d[k][n];
      });
    });
    var more=(d.vals||[]).filter(function(x){
      return !has(old,x.n)||has(to.vals,x.n);}).map(function(x){
        return {n:put('vals',x.n),v:x.v};});
    if(more.length) out.vals=(out.vals||[]).concat(more).slice(0,VAL_MOST);
    (Array.isArray(d.types)?d.types:[]).forEach(function(t){
      if(!t||!t.id||(out.types||[]).some(function(x){
        return x&&x.id===t.id;})) return;
      out.types=(out.types||[]).concat([t]);
      if(d.styles&&d.styles[t.id]){
        out.styles=out.styles||{};out.styles[t.id]=d.styles[t.id];}
    });
    if(Array.isArray(d.scripts)&&d.scripts.length)
      alongPut({scripts:d.scripts},out,[]);
    return d;
  }
  /* The files Join into one would join: those ticked in File control, else
     every file of the project, notes left out (they stay notes) */
  function folderJoinable(nm){
    var b=binderRec(nm),tk=$('#deck-folder')
      ?fdpTicked().filter(function(t){return t.indexOf('d:')===0;})
        .map(function(t){return t.slice(2);}):[];
    return ((b&&b.members)||[]).filter(function(m){
      var f=presFacts(m.deck);
      return !!f&&f.kind!=='binder'&&f.kind!=='notes'&&f.kind!=='starboard'
        &&(!tk.length||tk.indexOf(m.deck)>=0);});
  }
  function folderJoin(nm){
    var b=binderRec(nm);
    if(!b) return;
    flushTextEdits();
    var got=folderJoinable(nm).map(function(m){
      return {m:m,d:folderDeck(m.deck)};}).filter(function(x){return !!x.d;});
    if(got.length<2){
      toast('Tick two or more presentations, or two or more logbooks, to '
        +'join',6000);return;}
    var k=presKind(got[0].d)||'';
    if(got.some(function(x){return (presKind(x.d)||'')!==k;})){
      toast('A presentation and a logbook cannot be joined: tick files of '
        +'one kind',8000);
      return;
    }
    askText({title:'Join into one file',value:'Joined',
      ok:'Join',what:'A new '+(k==='logbook'?'logbook':'presentation')
        +' in the project, with a heading for each of the '+got.length
        +' files. The files themselves are not changed.'},
    function(v){
      v=(v==null)?'':String(v).trim();
      if(!v) return;
      v=binderFreeName(nm+' - '+v);
      var out=deep(got[0].d);
      ['slides','sections','cuts','flow','flows','group','name','origin',
       'ownName','live','lbpn','lbsp'].forEach(function(key){delete out[key];});
      out.name=v;out.slides=[];out.sections={};
      if(k==='logbook') out.flows={};
      var firstSec='';
      got.forEach(function(x,gi){
        var d=gi?folderJoinTake(out,x.d):x.d;
        var short=binderShort(nm,x.m),secs=d.sections||{},map={};
        /* (a logbook not yet laid out has words and no page) */
        var pgs=d.slides||[];
        if(k==='logbook'&&!pgs.length&&d.flow) pgs=[emptySlide()];
        var slides=pgs.map(function(s){
          var c=deep(s),old=c.sec||'';
          if(!map[old]){
            var id=secId();
            map[old]=id;
            var sn=old&&secs[old]&&secs[old].name;
            out.sections[id]={name:old?(short+': '+(sn||'Section')):short};
            if(k==='logbook'){
              var fl=old?((d.flows||{})[old]):d.flow;
              out.flows[id]=fl?deep(fl):{k:'text',text:''};
              /* keep its page numbers */
              var pn=(d.lbpn||{})[old];
              if(pn) lbPnPut(out,id,pn.f,pn.s);
              /* and its own page set-up (57h7) */
              var sp=(d.lbsp||{})[old];
              if(sp){out.lbsp=out.lbsp||{};out.lbsp[id]=deep(sp);}
            }
            if(!firstSec) firstSec=id;
          }
          c.sec=map[old];
          delete c.cuts;
          if(typeof partFree==='function') partFree(c,d);
          return c;
        });
        if(gi>0) folderCarry(d,out,slides);
        out.slides=out.slides.concat(slides);
      });
      if(k==='logbook'&&firstSec){
        /* the first run's words are the logbook's own (lbSecShape) */
        out.flow=out.flows[firstSec];
      }
      var np=normPres(out);np.name=v;
      if(!draftSet(v,JSON.stringify(np),true)){
        toast('This browser had no room for the joined file',8000);return;}
      projectKeepNew(np);
      binderEdit(nm,function(r){r.members.push({deck:v,own:1});});
      projMade(nm,'Joining '+got.length+' files',['d:'+v]);
      fdpTicks={};
      projTabShow(nm,'d:'+v);
      toast('Joined '+got.length+' files into “'+binderShort(nm,{deck:v})
        +'”, a new file of the project',7000);
    });
  }
  /* ---- A new folder, and groups made into folders ----
     A group (names kept on a document, one document holding others)
     becomes a folder the first time it is opened. The folder holds that
     document and the ones grouped with it, all linked (nothing is copied
     or moved), and the document loses its list. */
  /* `named`: the name typed before the folder window was closed, asked
     again with it */
  /* `why`: said first, when the project is made on the way to something
     else (another file beside the one on screen) */
  function folderNew(withDeck,then,named,why){
    /* the Projects guide's practice project: kept in this browser, with no
       folder, and put away as the guide ends (67 gdProjPractice) */
    var gp=!withDeck&&typeof gdProjPractice==='function'&&gdProjPractice();
    /* Firefox and Safari write no folder: the project is kept where a new
       presentation is */
    var here=!gp&&!window.showDirectoryPicker;
    askText({title:'New project',
      value:named||binderFreeName(withDeck?withDeck+' project':'Project'),
      ok:gp||here?'Create':'Choose location',
      what:gp?'A practice project, put away when the guide ends.'
        :(why?why+' ':'')+(!here?'Choose where to create the project folder. '
          +'Its files are saved inside it.'
          :'This browser cannot write to a folder, so the project is kept in '
          +(APP.mode==='app'?'the notebooks’ folder':'the browser')
          +'. File, Download the project as one file makes a copy of it.'),
      check:function(v){
        v=String(v||'').trim();
        return v&&(presentationByName(v)||draftUnread(v))
          ?'There is already something called “'+v+'”':'';}},
    function(v){
      v=(v==null)?'':String(v).trim();
      if(!v) return;
      if(presentationByName(v)){
        toast('There is already something called “'+v+'”',6000);return;}
      if(gp){
        var prec={name:v,kind:'binder',slides:[],members:[],at:'',one:1};
        if(!draftSet(v,JSON.stringify(prec),true)){
          toast('This browser had no room for the project',8000);return;}
        projectKeepNew(prec);
        gdProjMade(v);
        renderPresentationHub();
        if(then) then(v);
        return;
      }
      /* Never overwrite a project already on disk, even if this browser
         has not opened it yet. */
      var folderName=folderSafe(v)+'.junoview',made='',created=false;
      (here?Promise.resolve(null)
        :window.showDirectoryPicker({mode:'readwrite',id:'junoview-folders'})
        .then(function(parent){
          return parent.getDirectoryHandle(folderName).then(function(){
            throw new Error('A folder called “'+folderName+'” already exists');
          },function(e){
            if(e&&e.name!=='NotFoundError') throw e;
            return parent.getDirectoryHandle(folderName,{create:true});
          });
        })).then(function(h){
          var source=withDeck?folderDeck(withDeck):null,copy=null;
          if(withDeck&&!source) throw new Error('Could not copy the current file');
          if(source){
            made=binderFreeName(v+' - '+withDeck);copy=deep(source);
            copy.name=made;delete copy.origin;
            if(!draftSet(made,JSON.stringify(copy),true))
              throw new Error('Could not keep the copied file');
          }
          var rec={name:v,kind:'binder',slides:[],
            members:made?[{deck:made,own:1}]:[],at:made,one:1};
          if(!draftSet(v,JSON.stringify(rec),true))
            throw new Error('Could not keep the project in this browser');
          created=true;
          return Promise.resolve(h&&folderWriteAll(v,h)).then(function(){
            projectKeepNew(rec);if(copy) projectKeepNew(copy);
            if(h){
              folderDirs[v]=h;folderDiskSet(v,h.name);
              idbPut(folderDirKey(v),h).catch(function(){});
            }
            created=false;made='';
            /* the file the project was made round is its copy there now:
               the original is kept, but its tab gives way to the copy's */
            if(withDeck) closeOpenPresentation(withDeck);
            renderPresentationHub();
            if(then) then(v);
          });
        }).catch(function(e){
          if(created) draftDel(v);
          if(made){draftDel(made);fileForget(made);}
          /* no folder chosen: the name is asked again, as it was typed */
          if(e&&e.name==='AbortError'){folderNew(withDeck,then,v,why);return;}
          toast('Could not create the project'+(here?'':' folder')+': '
            +((e&&e.message)||e),8000);
        });
    });
  }
  /* the project the file on screen is in -- or, when it is in none, a new
     one named after it holding it (its slides moved to a new file):
     `then(name)` */
  function folderEnsure(then){
    var bn=binderOn();
    if(bn&&(binderRec(bn)||{}).group) bn=folderFromGroup(bn)||'';
    if(bn&&isBinderPres(loadDraft(bn)||savedByName(bn))){then(bn);return;}
    if(!pres||!pres.name||isBinderPres(pres)) return;
    var me=pres.name;
    flushTextEdits();
    if(!binderMemberHere(me)) draftSet(me,JSON.stringify(pres),true);
    folderNew(me,function(nm){
      binderCtx={name:nm};
      var b=binderRec(nm),first=b&&b.members[0];
      if(first) binderShow(first.deck);
      renderPresTabs();
      if(!deckEl.hidden) renderFilm();
      then(nm);
    },'','“'+me+'” is a single file. To keep another file beside it, the '
      +'two go into a project.');
  }
  /* Open > From this computer: a .junoview.html file, its presentation
     copied into the folder (read only when `ro`) */
  function folderOpenFromComputer(nm,ro){
    function take(files){
      var chain=Promise.resolve(),added=[];
      files.forEach(function(f){
        chain=chain.then(function(){return f.text();}).then(function(t){
          var d=folderFirstDeck(t);
          if(!d) return;
          var np=normPres(d);
          np.name=binderFreeName(nm+' - '+String(np.name||f.name)
            .replace(/\.junoview(\.html)?$/i,''));
          if(!draftSet(np.name,JSON.stringify(np),true)) return;
          projectKeepNew(np);
          added.push(ro?{deck:np.name,own:1,ro:1}:{deck:np.name,own:1});
        });
      });
      return chain.then(function(){
        if(!added.length){toast('That file holds no presentation',6000);
          return;}
        binderEdit(nm,function(b){b.members=b.members.concat(added);});
        projMadeDecks(nm,added);
        toast(added.length+' file'+(added.length===1?'':'s')+' copied into '
          +'the project “'+nm+'”'+(ro?', read only':''),6000);
        if(binderOn()!==nm) binderOpen(nm,added[0].deck);
        else binderShow(added[0].deck,0);
      });
    }
    if(window.showOpenFilePicker){
      window.showOpenFilePicker({multiple:true,types:[{
        description:'Junoview file',accept:{'text/html':['.html'],
          'application/json':['.junoview']}}]})
        .then(function(hs){
          return Promise.all(hs.map(function(h){return h.getFile();}));
        }).then(take).catch(function(){});
      return;
    }
    var fi=document.createElement('input');
    fi.type='file';fi.multiple=true;fi.accept='.html,.junoview';
    fi.onchange=function(){take([].slice.call(fi.files||[]));};
    fi.click();
  }
  /* Find a linked file: `neu` takes the place of the missing `old` in
     the folder -- its order, the custom shows' runs (whose slides are
     looked for by name in `neu`) and the file shown last */
  function folderRelink(nm,old,neu){
    if(!neu||old===neu) return;
    binderEdit(nm,function(b){
      if(b.members.some(function(x){return x.deck===neu;})) return false;
      b.members=b.members.map(function(x){
        if(x.deck!==old) return x;
        var o=Object.assign({},x);o.deck=neu;return o;
      });
      if(b.at===old) b.at=neu;
      (b.shows||[]).forEach(function(s){s.runs.forEach(function(r){
        if(r.deck===old) r.deck=neu;});});
    });
    fdpSay='“'+neu+'” is linked in place of “'+old+'”';
    folderPageDraw();
  }
  function folderRelinkFromComputer(nm,old){
    /* the file found: its presentation in this browser, saving to that
       file from now on when the browser handed over the file itself */
    function take(f,h){
      if(!f) return;
      f.text().then(function(t){
        var d=folderFirstDeck(t);
        if(!d){toast('That file holds no presentation',6000);return;}
        var np=normPres(d),name=np.name||old;
        var have=loadDraft(name)||savedByName(name);
        if(!(have&&sameDeck(have,np))){
          if(have) name=binderFreeName(name);
          np.name=name;
          draftSet(name,JSON.stringify(np),true);
          projectKeepNew(np);
        }
        if(h){bindFileOf(name,h);folderMemberFh[name]=h;}
        folderRelink(nm,old,name);
      });
    }
    if(window.showOpenFilePicker){
      window.showOpenFilePicker({multiple:false,types:[{
        description:'Junoview file',accept:{'text/html':['.html'],
          'application/json':['.junoview']}}]})
        .then(function(hs){
          var h=hs&&hs[0];
          if(h) return h.getFile().then(function(f){take(f,h);});
        }).catch(function(){});
      return;
    }
    var fi=document.createElement('input');
    fi.type='file';fi.accept='.html,.junoview';
    fi.onchange=function(){take(fi.files&&fi.files[0],null);};
    fi.click();
  }
  /* a copy kept read only in the folder: the slide covered as a linked
     part's is (partShield), a click offering to allow edits */
  function folderRoOf(name){
    var bn=(typeof projMine==='function')?projMine():binderOn();
    var b=bn&&binderRec(bn);
    return !!(b&&b.members.some(function(m){return m.deck===name&&m.ro;}));
  }
  function folderRoSet(nm,deck,ro){
    binderEdit(nm,function(b){
      b.members=b.members.map(function(m){
        if(m.deck!==deck) return m;
        /* everything else about it kept (src, the original, among it) */
        var o=Object.assign({},m);
        if(ro){o.own=1;o.ro=1;} else delete o.ro;
        return o;
      });
    });
    if(typeof refresh==='function') refresh();
    if(typeof winBar==='function') winBar();
  }
  function folderRoShield(slideEl){
    if(!pres||!folderRoOf(pres.name)) return false;
    var nm=projMine(),me=pres.name;
    var shown=(typeof binderShort==='function'&&binderShort(nm,{deck:me}))||me;
    var sh=document.createElement('div');
    sh.className='lk-shield';
    sh.title='“'+shown+'” is read only in the project “'+nm+'”';
    ['pointerdown','mousedown','dblclick','contextmenu'].forEach(function(t){
      sh.addEventListener(t,function(e){
        e.stopPropagation();
        if(t==='dblclick'||t==='contextmenu') e.preventDefault();
      });
    });
    sh.addEventListener('click',function(e){
      var x=e.clientX,y=e.clientY;
      setTimeout(function(){folderRoMenu(x,y);},0);
    });
    slideEl.appendChild(sh);
    return true;
  }
  /* what a read-only file says, by the name its tab shows, and the way to
     allow edits */
  function folderRoMenu(x,y){
    if(!pres||!folderRoOf(pres.name)) return;
    var nm=projMine(),me=pres.name;
    var shown=(typeof binderShort==='function'&&binderShort(nm,{deck:me}))||me;
    var m=document.createElement('div');m.className='sh-menu sht-menu lk-menu';
    var p=document.createElement('div');p.className='lk-say';
    p.textContent='“'+shown+'” is read only in the project “'+nm+'”.';
    m.appendChild(p);
    shtMenuRow(m,'Allow edits to “'+shown+'”',function(){
      folderRoSet(nm,me,false);},'','pen');
    overlayMount(null,m);
    var h=m.offsetHeight||80;
    m.style.position='fixed';m.style.zIndex='240';
    m.style.left=Math.max(8,Math.min(x,innerWidth-(m.offsetWidth||220)-8))+'px';
    m.style.top=Math.max(8,Math.min(y,innerHeight-h-8))+'px';
  }
  function folderFromGroup(root){
    var g=groupOf(root);
    if(!g||!g.length) return '';
    var nm=binderFreeName(root+' project');
    var members=[{deck:root}];
    g.forEach(function(d){
      if(d&&d!==root&&presentationByName(d)) members.push({deck:d});});
    var rec={name:nm,kind:'binder',slides:[],members:members,at:root};
    if(!draftSet(nm,JSON.stringify(rec),true)) return '';
    projectKeepNew(rec);
    groupEdit(root,function(list){list.length=0;});
    toast('“'+root+'” and '+(members.length-1)+' other file'
      +(members.length===2?' is':'s are')+' now in the project “'+nm
      +'”',7000);
    return nm;
  }
  /* ---- On disk ----
     The folder's directory is remembered like a deck's file: its handle
     is kept in IndexedDB's 'handles' store under folddir:<scope>::<name>
     and asked for again on a click when the grant has lapsed. */
  var folderDirs={};
  function folderDirKey(nm){return 'folddir:'+SCOPE+'::'+nm;}
  function folderDirOf(nm){
    if(folderDirs[nm]) return Promise.resolve(folderDirs[nm]);
    return idbGet(folderDirKey(nm)).then(function(h){
      if(h) folderDirs[nm]=h;
      return h||null;
    }).catch(function(){return null;});
  }
  var FOLDER_DISK_KEY='jv-folddisk:'+SCOPE;
  function folderDiskAll(){
    var o=null;
    try{o=JSON.parse(lsGet(FOLDER_DISK_KEY)||'null');}catch(e){o=null;}
    return (o&&typeof o==='object'&&!Array.isArray(o))?o:{};
  }
  function folderDiskName(nm){
    var v=folderDiskAll()[nm];
    return (typeof v==='string')?v:'';
  }
  function folderDiskSet(nm,dir){
    var o=folderDiskAll();
    if(dir) o[nm]=dir; else delete o[nm];
    lsSet(FOLDER_DISK_KEY,JSON.stringify(o),true);
  }
  function folderSafe(n){
    var s=String(n||'').trim().replace(/[\\/:*?"<>|]+/g,'-')
      .replace(/\s+/g,' ').slice(0,60);
    return s?deviceSafe(s):'file';
  }
  /* what each member is called on disk: its name in the folder, made safe
     and told apart. `had`: the file each has there now (folderHad), kept
     while it still fits the name, so that a file taken out or moved never
     hands its own to another. Pure. */
  function folderFileNames(b,isFolder,had){
    var used={},out={};
    function take(m,nm,tail){
      used[nm.toLowerCase()]=1;
      out[m.deck]=projJoin(projPathNorm(m.loc||''),nm+tail);
    }
    /* a folder kept in it is a directory inside its directory */
    function tailOf(m){
      return !m.own?'.link.json'
        :(isFolder&&isFolder(m.deck))?'.junoview':'.junoview.html';
    }
    function baseOf(m){return folderSafe(binderShortDisk(b.name,m));}
    if(had) b.members.forEach(function(m){
      var at=had[m.deck]||'',tail=tailOf(m),cut=at.lastIndexOf('/')+1;
      if(at.slice(-tail.length)!==tail
         ||at.slice(0,cut)!==projJoin(projPathNorm(m.loc||''),'x')
           .slice(0,-1)) return;
      var nm=at.slice(cut,-tail.length),base=baseOf(m).toLowerCase(),
        low=nm.toLowerCase();
      if(!used[low]&&low!=='group'&&(low===base||(low.indexOf(base+' ')===0
         &&/^\d+$/.test(low.slice(base.length+1))))) take(m,nm,tail);
    });
    b.members.forEach(function(m){
      if(out[m.deck]) return;
      var base=baseOf(m),nm=base,k=1;
      while(used[nm.toLowerCase()]||nm.toLowerCase()==='group'){
        k++;nm=base+' '+k;}
      take(m,nm,tailOf(m));
    });
    return out;
  }
  /* {file here: its path in the folder now}: as the folder's project file
     names it (`before`, folderNamedIn). A file whose name changed only in
     capitals is found too, under the capitals its own file has. */
  function folderHad(b,before){
    var out={},here={};
    b.members.forEach(function(m){here[m.deck]=1;});
    b.members.forEach(function(m){
      var x=before.filter(function(y){return y.deck===m.deck;})[0]
        ||before.filter(function(y){return !here[y.deck]
          &&String(y.deck).toLowerCase()===m.deck.toLowerCase();})[0];
      var at=(x&&(x.file||x.dir))||'',h=fileHandles[m.deck];
      if(at&&h&&h.name!==projBase(at)
         &&h.name.toLowerCase()===projBase(at).toLowerCase())
        at=projJoin(projParent(at),h.name);
      if(at) out[m.deck]=at;
    });
    return out;
  }
  /* `was` and `now` are one path but for the capitals: are they two files
     in the folder? A disk that takes capitals for the same has one, and
     gives it for either name. */
  function folderTwo(dh,was,now){
    var a=was.split('/'),z=now.split('/'),i=0;
    while(i<a.length-1&&a[i]===z[i]) i++;
    return projDirAt(dh,a.slice(0,i).join('/'),false).then(folderEntries)
      .then(function(es){return !!es[a[i]]&&!!es[z[i]];},
        function(){return false;});
  }
  /* the record as group.junoview.html holds it: each member with the
     file it is in the folder. Pure. */
  function folderGroupRec(b,isFolder,had){
    var files=folderFileNames(b,isFolder,had);
    var rec={name:b.name,kind:'binder',slides:[],at:b.at,play:b.play,
      one:b.one?1:undefined,
      members:b.members.map(function(m){
        var dir=m.own&&/\.junoview$/i.test(files[m.deck]);
        var o=dir?{deck:m.deck,own:1,dir:files[m.deck]}
          :m.own?{deck:m.deck,own:1,file:files[m.deck]}
          :{deck:m.deck,link:files[m.deck]};
        if(m.own&&m.ro) o.ro=1;
        if(m.hide) o.hide=1;
        /* the project folder the member sits in */
        if(m.loc) o.loc=m.loc;
        return o;
      })};
    if(b.shows&&b.shows.length) rec.shows=deep(b.shows);
    if(b.kit) rec.kit=b.kit;   /* what its new files start with */
    if(b.look) rec.look=b.look;   /* how it is shown to people */
    if(b.about) rec.about=b.about;
    /* the project's folders, and each file by its path in the directory
       (written beside the group file by folderWriteFiles) */
    if(b.dirs&&b.dirs.length) rec.dirs=b.dirs.slice();
    /* its pictures' notes and its photo albums */
    if(b.pnotes) rec.pnotes=deep(b.pnotes);
    if(b.albums&&b.albums.length) rec.albums=deep(b.albums);
    if(b.files&&b.files.length) rec.files=b.files.map(function(f){
      var o={id:f.id,path:f.path,type:f.type};
      ['size','w','h','lbl'].forEach(function(k){if(f[k]!=null) o[k]=f[k];});
      /* where it was taken from, so Refresh from source still works once
         the project is opened from its folder */
      if(f.from) o.from=deep(f.from);
      return o;
    });
    return rec;
  }
  function folderLinkText(m){
    var f=presFacts(m.deck)||{};
    var w=(typeof deckWhere==='function')?deckWhere(m.deck):{};
    return JSON.stringify({junoview:'link',name:m.deck,
      kind:f.kind||'presentation',file:(deckMeta(m.deck).file||''),
      where:(w&&w.text)||''},null,1)+'\n';
  }
  function folderWrite(dh,fname,text){
    return dh.getFileHandle(fname,{create:true}).then(function(fh){
      return fh.createWritable().then(function(w){
        return w.write(text).then(function(){return w.close();});
      }).then(function(){return fh;});
    });
  }
  /* A new project file must not overwrite an unrelated file in its folder. */
  /* `own`: the presentation this file is for. A file already there that
     is that presentation's (its bound file, or one holding it) is its own
     file, written before the group file named it, so it is not a name
     clash. */
  function folderWriteTracked(dh,path,body,tracked,own){
    return projDirAt(dh,projParent(path),true).then(function(parent){
      var name=projBase(path);
      /* (resolves to nothing when the file on disk is newer and the
         presentation here gave way to it) */
      if(tracked&&own) return parent.getFileHandle(name)
        .then(function(fh){return fileElsewhere(own,fh,true);},
          function(e){
            if(e&&e.name!=='NotFoundError') throw e;
            return true;
          })
        .then(function(ok){return ok?folderWrite(parent,name,body):null;});
      if(tracked) return folderWrite(parent,name,body);
      return parent.getFileHandle(name).then(function(fh){
        var bound=own&&fileHandles[own];
        return Promise.resolve(bound&&bound.isSameEntry
          ?bound.isSameEntry(fh):false).then(function(same){
          if(same||!own) return same;
          return fh.getFile().then(function(f){return f.text();})
            .then(function(t){
              var d=null;
              try{d=folderFirstDeck(t);}catch(e){d=null;}
              return !!(d&&d.name===own);
            }).catch(function(){return false;});
        }).then(function(mine){
          if(mine) return folderWrite(parent,name,body);
          throw new Error('“'+path+'” already exists in the project folder');
        });
      },function(e){
        if(e&&e.name!=='NotFoundError') throw e;
        return folderWrite(parent,name,body);
      });
    });
  }
  /* the file names the group file in `dh` names now (none: []) */
  function folderNamedIn(dh){
    return dh.getFileHandle('group.junoview.html').catch(function(e){
      if(e&&e.name==='NotFoundError') return null;
      throw e;
    }).then(function(fh){return fh?folderReadText(fh):null;}).then(function(t){
      if(t===null) return [];
      var o=parseDeckText(t);
      var list=(o&&Array.isArray(o.presentations))?o.presentations:[];
      var r=list.filter(function(p){return p&&p.kind==='binder';})[0];
      if(!r) throw new Error('This folder’s project file could not be read');
      var members=(r.members||[]).map(function(m){
        return {deck:m&&m.deck,file:(m&&(m.file||m.link))||'',
          dir:(m&&m.dir)||''};});
      members.files=(r.files||[]).map(function(f){
        return {id:f&&f.id,path:f&&f.path};});
      members.dirs=(r.dirs||[]).slice();
      return members;
    });
  }
  /* Old files are removed. A file taken out of the folder, or renamed,
     would otherwise stay in the directory as clutter, since the group
     file names what is in the folder. What the group file named before
     this write and does not name now is removed, but only if the folder
     wrote it. A presentation whose own file that was stops saving to it
     and is kept in this browser until it is saved elsewhere. */
  function folderSweep(dh,before,rec,skip){
    var now={},low={};
    rec.members.forEach(function(m){now[m.file||m.link]=1;});
    rec.members.forEach(function(m){if(m.dir) now[m.dir]=1;});
    Object.keys(now).concat((rec.files||[]).map(function(f){return f.path;}),
      rec.dirs||[]).forEach(function(p){low[String(p).toLowerCase()]=p;});
    /* removed -- unless only its capitals changed and the disk has the one
       file for both names */
    function drop(path){
      var as=low[path.toLowerCase()];
      return (as?folderTwo(dh,path,as):Promise.resolve(true))
        .then(function(two){
          return two&&projDirAt(dh,projParent(path),false)
            .then(function(parent){
              return parent.removeEntry(projBase(path));});
        }).catch(function(){});
    }
    var gone=before.filter(function(x){
      return x.file&&!now[x.file]&&projPathNorm(x.file)===x.file
        &&/\.(junoview\.html|junoview|link\.json)$/i.test(x.file);});
    var paths={};
    (rec.files||[]).forEach(function(f){paths[f.path]=1;});
    rec.members.forEach(function(m){paths[m.file||m.link||m.dir]=1;});
    var assets=(before.files||[]).filter(function(f){
      return f.path&&!paths[f.path]&&projPathNorm(f.path)===f.path
        &&!(skip&&f.id&&skip[f.id])
        &&!/\.junoview(\.html)?$/i.test(projBase(f.path));
    });
    var removals=gone.map(function(x){
      var h=x.deck&&fileHandles[x.deck];
      var stays=rec.members.some(function(m){return m.deck===x.deck;});
      if(!stays&&h&&h.name===projBase(x.file)){
        delete fileHandles[x.deck];
        idbDel(HKEYD+x.deck).catch(function(){});
        deckMetaSet(x.deck,{home:'browser',file:null});
      }
      return drop(x.file);
    });
    assets.forEach(function(f){removals.push(drop(f.path));});
    /* Only remove directories recorded by the project, and only when
       empty; untracked user files must never be removed. */
    var keep={};
    function keepParents(path){
      while(path){keep[path]=1;path=projParent(path);}
    }
    (rec.dirs||[]).forEach(keepParents);
    (rec.files||[]).forEach(function(f){keepParents(projParent(f.path));});
    rec.members.forEach(function(m){keepParents(projParent(m.file||m.link||m.dir||''));});
    var dirs=(before.dirs||[]).filter(function(d){
      return d&&projPathNorm(d)===d&&!keep[d];
    }).sort(function(a,b){return b.split('/').length-a.split('/').length;});
    return Promise.all(removals).then(function(){
      return dirs.reduce(function(chain,d){return chain.then(function(){
        return drop(d);});},Promise.resolve());
    }).then(function(){return removals.length;});
    /* (a folder taken out of this one keeps its directory: a whole
       directory is never deleted on the folder's say-so) */
  }
  /* ---- Writing the whole project one way ----
     File size's two settings are read when a file is written, but a
     project's files are written one at a time. So each project remembers
     the two settings its folder was last written whole with
     (folderWriteAll), as two digits: "10" means each picture once and no
     indenting, which is also what a folder with nothing remembered is
     taken to be. When a file of a project is written and the settings
     differ, the rest of the folder follows: every file is written again
     (folderFormFollow, folderOwe's own write). Nothing is asked on an
     autosave: a folder the browser will not let be written stays owed,
     and the next save tries again. One key per page, beside the folders'
     names (FOLDER_DISK_KEY). */
  var FOLDER_FORM_KEY='jv-foldform:'+SCOPE;
  function folderFormAll(){
    var o=null;
    try{o=JSON.parse(lsGet(FOLDER_FORM_KEY)||'null');}catch(e){o=null;}
    return (o&&typeof o==='object'&&!Array.isArray(o))?o:{};
  }
  /* A third character records the versions a file carries, when that
     differs from a browser's default, so "10" still means nothing was
     changed. */
  function folderFormNow(){
    var h=fszHist();
    return (fszOnce()?'1':'0')+(fszIndent()?'1':'0')
      +(h==='all'?'a':h==='none'?'n':'');
  }
  function folderFormOf(nm){
    var v=folderFormAll()[nm];
    return (typeof v==='string')?v:'10';
  }
  function folderFormSet(nm,form){
    var o=folderFormAll(),was=o[nm];
    if(form&&form!=='10') o[nm]=form; else delete o[nm];
    /* (nothing is written for a project whose settings were never
       changed: most have no entry, and need none) */
    if(o[nm]!==was) lsSet(FOLDER_FORM_KEY,JSON.stringify(o),true);
  }
  /* is the folder of the project `nm`, on this computer, written with
     other settings than File size has now? */
  function folderFormDue(nm){
    return !!nm&&!!folderDiskName(nm)&&folderFormOf(nm)!==folderFormNow();
  }
  /* Writes every file of the folder with the versions each carries. A
     file carries its presentation's versions, which are in memory only
     for the presentation on screen. Other writers of an off-screen file
     load them first (fileOwedWrite in 60-saving); folderWriteAll does
     not, so they are loaded here, one presentation at a time, through the
     history's queue. This is not inside folderWriteAll because a first
     Save into a project's folder waits for this write while the version
     that Save keeps waits in that queue, and a load queued behind it
     would wait for itself. */
  function folderFormWrite(bn,h){
    return folderFlat(bn).reduce(function(p,m){
      if(pres&&pres.name===m.deck) return p;
      /* load with the presentation the file is written for, so the
         pictures its versions name are found when it is written */
      return p.then(function(){
        return hfLoad(m.deck,folderDeck(m.deck));})
        .then(null,function(){});
    },Promise.resolve()).then(function(){return folderWriteAll(bn,h);});
  }
  /* `name`, a file of a project, has just been written: each project on
     this computer that holds the file and is owed the settings is written
     whole. `silent`: without asking for the folder (an autosave) */
  function folderFormFollow(name,silent){
    Object.keys(folderDiskAll()).forEach(function(bn){
      if(!folderFormDue(bn)) return;
      if(bn!==name&&!folderFlat(bn).some(function(m){
        return m.deck===name;})) return;
      /* after a write of the folder that is still out (folderOwe keeps
         the same order), and asked again then: that write may have been
         the whole folder */
      var task=(folderWriting[bn]||Promise.resolve()).then(function(){
        if(!folderFormDue(bn)) return null;
        return folderDirOf(bn).then(function(h){
          if(!h) return null;
          return (silent?permOK(h):permAsk(h)).then(function(ok){
            return ok?folderFormWrite(bn,h):null;});
        }).then(function(n){
          /* a save somebody pressed says what the save did besides */
          if(n&&!silent) toast('Every file of “'+bn+'” is being saved again',5000);
          return n;
        });
      }).catch(function(e){
        toast('Could not save the project: '+((e&&e.message)||e),8000);
      });
      folderWriting[bn]=task;
      task.then(function(){
        if(folderWriting[bn]===task) delete folderWriting[bn];});
    });
  }
  /* ---- The file the folder bound ----
     A file of a project kept as a folder names the project's pictures
     instead of holding them (57w projMemberSwap), and only that file. A
     copy saved elsewhere, a download or a file written by Save as holds
     every picture. A save therefore checks whether the file it writes is
     the very handle the folder bound for the presentation. After a reload
     the handle is another object until the folder is read again, and the
     file then holds its pictures (safe, only larger). Returns the
     project's name, or ''. */
  var folderMemberFh={},folderMemberAsked={};
  /* the project kept as a folder on this computer that holds `nm` */
  function folderProjOfDeck(nm){
    var hit='';
    Object.keys(folderDiskAll()).forEach(function(bn){
      if(!hit&&folderDiskName(bn)&&folderFlat(bn).some(function(m){
        return m.deck===nm;})) hit=bn;
    });
    return hit;
  }
  function folderMemberOf(nm,h){
    if(!nm||!h) return '';
    if(folderMemberFh[nm]!==h){folderMemberCheck(nm,h);return '';}
    var bn=folderProjOfDeck(nm);
    /* the pictures it is compared with, ready for the next save */
    if(bn&&typeof projPrefetch==='function') projPrefetch(bn,[nm]);
    return bn;
  }
  /* After a reload the file a presentation saves to is a handle kept in
     this browser, another object than the one the folder bound: asked
     once, in the background, whether that file is inside the project's
     folder (the folder's own resolve, which reads nothing) -- the save
     that asked writes every picture, the saves after it name them */
  function folderMemberCheck(nm,h){
    if(folderMemberAsked[nm]===h) return;
    folderMemberAsked[nm]=h;
    var bn=folderProjOfDeck(nm);
    if(!bn) return;
    folderDirOf(bn).then(function(dh){
      return (dh&&typeof dh.resolve==='function')?dh.resolve(h):null;
    }).then(function(path){
      if(path&&path.length){
        folderMemberFh[nm]=h;
        if(typeof projPrefetch==='function') projPrefetch(bn,[nm]);
      }
    }).catch(function(){});
  }
  /* every file of the folder written into `dh`; the number written */
  /* (`before`: what somebody else put in the folder is in the record, and
     this is what its project file names now) */
  function folderWriteAll(nm,dh,onlyGroup,depth,withFiles,before){
    var b=binderRec(nm);
    if(!b||(depth||0)>8) return Promise.resolve(0);
    if(!before) return folderTakeIn(nm,dh).then(function(){
      return folderNamedIn(dh);
    }).then(function(x){
      return folderWriteAll(nm,dh,onlyGroup,depth,withFiles,x);});
    var rec=folderGroupRec(b,folderIsOne,folderHad(b,before)),n=0,
      chain=Promise.resolve(),out={skip:{},stamps:{}};
    /* read the project's pictures first, so each file names them (57w
       projMemberSwap compares with what is read) */
    if(!onlyGroup&&typeof projPrefetch==='function')
      chain=chain.then(function(){
        return projPrefetch(nm,b.members.map(function(m){return m.deck;}))
          .catch(function(){});
      });
    /* the settings every file below is written with */
    var form=folderFormNow();
    /* stamp each file written (time:size), so a later look at the folder
       can tell it from a change made outside */
    function stamp(path,fh){
      if(!fh||!fh.getFile) return null;
      return fh.getFile().then(function(f){
        out.stamps[path]=folderStampOf(f);
      },function(){});
    }
    if(!onlyGroup) b.members.forEach(function(m,i){
      var fname=rec.members[i].file||rec.members[i].link;
      /* a folder kept in this one: its own directory, written the same */
      if(rec.members[i].dir){
        chain=chain.then(function(){
          var path=rec.members[i].dir;
          return projDirAt(dh,projParent(path),true)
            .then(function(parent){return parent.getDirectoryHandle(projBase(path),
              {create:true});})
            .then(function(sd){return folderWriteAll(m.deck,sd,false,
              (depth||0)+1);})
            .then(function(k){n+=k;});
        });
        return;
      }
      chain=chain.then(function(){
        var d=m.own?folderDeck(m.deck):null;
        if(m.own&&!d) return null;
        var tracked=before.some(function(x){
          return String(x.file).toLowerCase()===fname.toLowerCase();});
        /* the file names the project's pictures, kept once in the folder
           (57w projMemberSwap) */
        var body=m.own?junoviewFileHtml(d,projBase(fname),{member:nm})
          :folderLinkText(m),madeAt=Date.now();
        return folderWriteTracked(dh,fname,body,tracked,
          m.own?m.deck:'').then(function(fh){
            if(!fh) return;   /* changed elsewhere, and newer */
            stamp(fname,fh);
            if(!m.own){n++;return;}
            n++;bindFileOf(m.deck,fh);folderMemberFh[m.deck]=fh;
            /* the file on screen saves there from now on: bindFile names
               its file but leaves where it saves as it was (fileSync runs
               only on a change of file) */
            if(pres&&pres.name===m.deck&&saveTarget!=='file')
              setTarget('file',true);
            return fileNoted(m.deck,fh,body,madeAt);
          });
      });
    });
    /* the pictures, references and text, at their paths */
    if((!onlyGroup||withFiles)&&typeof folderWriteFiles==='function')
      chain=chain.then(function(){return folderWriteFiles(b,dh,before,nm,out);})
        .then(function(k){n+=k||0;});
    /* Stamps of what was written are kept even when a later write fails.
       Kept only at the end, a file written before the group file failed
       would later be taken for a change made on disk, and the disk's older
       copy would be read back over the next edit. */
    function keepStamps(){
      var st=folderStampsAll(),mine=st[nm]||{};
      Object.keys(out.stamps).forEach(function(k){mine[k]=out.stamps[k];});
      st[nm]=mine;
      lsSet(FOLDER_STAMP_KEY,JSON.stringify(st),true);
    }
    /* what was taken out of the project is not known here any more: a file
       found at its path later was put there by somebody else */
    function dropStamps(){
      var st=folderStampsAll(),mine=st[nm]||{},now={};
      rec.members.forEach(function(m){now[m.file||m.link||m.dir]=1;});
      (rec.files||[]).forEach(function(f){now[f.path]=1;});
      before.concat((before.files||[])).forEach(function(x){
        var p=x.file||x.path;
        if(p&&!now[p]&&!(x.id&&out.skip[x.id])) delete mine[p];});
      st[nm]=mine;
      lsSet(FOLDER_STAMP_KEY,JSON.stringify(st),true);
    }
    return chain.then(function(){
      /* a file saved under a free name is named there (folderWriteFiles) */
      (rec.files||[]).forEach(function(f){
        if(out.moved&&out.moved[f.id]) f.path=out.moved[f.id];});
      return folderWrite(dh,'group.junoview.html',
        junoviewFileHtml([rec],'group.junoview.html'));
    }).then(function(fh){return stamp('group.junoview.html',fh);})
      .then(function(){return folderSweep(dh,before,rec,out.skip);})
      .then(function(){
        keepStamps();dropStamps();
        /* every file is now written with these settings (writing the
           group file alone says nothing about the rest) */
        if(!onlyGroup) folderFormSet(nm,form);
        return n+1;
      },function(e){
        keepStamps();
        throw e;
      });
  }
  /* A binder is one folder in the default folder. A binder's own file
     goes into the binder's folder: the one it was saved as (Save the
     binder to this computer), or "<binder>.junoview" made in the default
     folder. It is written as that Save writes it: group.junoview.html and
     a file per file under its own name. Resolves to `nm`'s file there, or
     null when nothing was made (the folder's grant lapsed, and an
     autosave never asks). */
  /* May project `nm` be written into the folder `dh`? Yes when no project
     is in it, or `nm` itself: the folder it is kept in, or that folder
     moved (its project file is the one last written here for `nm`). */
  function folderFreeFor(nm,dh){
    return Promise.all(['group.junoview.html','group.junoview']
      .map(function(n){
        return dh.getFileHandle(n).then(function(h){return h.getFile();},
          function(e){
            if(e&&e.name==='NotFoundError') return null;
            throw e;
          });
      })).then(function(fs){
      var f=fs[0]||fs[1];
      if(!f) return true;
      if((folderStampsAll()[nm]||{})['group.junoview.html']===folderStampOf(f))
        return true;
      return folderDirOf(nm).then(function(old){
        return !!(old&&old.isSameEntry)&&old.isSameEntry(dh);});
    });
  }
  /* `bn`'s folder in the default folder, made as needed: "<name>.junoview",
     or the next "<name> 2.junoview" when another project is in that one */
  function folderHomeDir(bn){
    function at(k){
      return deckDir.getDirectoryHandle(folderSafe(bn)+(k>1?' '+k:'')
        +'.junoview',{create:true}).then(function(sd){
        return folderFreeFor(bn,sd).then(function(ok){
          return ok||k>99?(ok?sd:null):at(k+1);});
      });
    }
    return at(1);
  }
  function folderHomeFile(bn,nm,silent){
    var stop=false;
    return folderDirOf(bn).then(function(h){
      if(!h) return null;
      return (silent?permOK(h):permAsk(h)).then(function(ok){
        if(!ok) stop=true;
        return ok?h:null;
      });
    }).then(function(h){
      if(h||stop||!deckDir) return h;
      return (silent?permOK(deckDir):permAsk(deckDir)).then(function(ok){
        if(!ok) return null;
        return folderHomeDir(bn).then(function(sd){
          if(!sd) return null;
          folderDirs[bn]=sd;
          idbPut(folderDirKey(bn),sd).catch(function(){});
          folderDiskSet(bn,sd.name);
          return sd;
        });
      });
    }).then(function(dh){
      if(!dh) return null;
      return folderWriteAll(bn,dh).then(function(){
        /* The versions of the files not on screen were not loaded for this
           write, which the Save on its way waits for: they are written
           again, with their versions, after it. */
        if(folderFlat(bn).length>1){folderWhole[bn]=1;folderOwe(bn);}
        return fileHandles[nm]||null;});
    }).catch(function(){return null;});
  }
  /* A binder whose files were saved one by one moves into its folder as
     it opens: its files are written there and each saves there from then
     on. The old files are left where they are, and named. */
  function folderHomeMove(bn){
    var b=binderRec(bn);
    if(!b||b.group||!deckDir||folderDiskName(bn)) return Promise.resolve(0);
    var own=b.members.filter(function(m){
      return m.own&&fileHandles[m.deck];});
    if(!own.length) return Promise.resolve(0);
    return permOK(deckDir).then(function(ok){
      if(!ok) return [];
      return Promise.all(own.map(function(m){
        var h=fileHandles[m.deck];
        return deckDir.getFileHandle(h.name).then(function(x){
          return x.isSameEntry(h);
        }).then(function(same){return same?h.name:'';})
          .catch(function(){return '';});
      }));
    }).then(function(old){
      old=(old||[]).filter(Boolean);
      if(!old.length) return 0;
      return folderHomeFile(bn,own[0].deck,true).then(function(h){
        if(!h) return 0;
        var more=old.length>2?' and '+(old.length-2)+' more':'';
        toast('“'+bn+'” now saves as the folder '+folderDiskName(bn)
          +', in '+(deckDirName||'the default folder')+'. Its old files are still '
          +'there: '+old.slice(0,2).join(', ')+more,12000);
        return old.length;
      });
    }).catch(function(){return 0;});
  }
  /* Name the new directory before the system picker asks for its parent. */
  function folderSaveInto(nm){
    askText({title:'Save into folder',label:'New folder name',
      value:folderSafe(nm),ok:'Choose location',alt:'Use existing folder',
      what:'Name a new folder, then choose where to create it.',
      note:'Junoview adds .junoview to the folder name.'},function(v,why){
      if(why==='alt'){folderSaveDisk(nm,true,{existing:true});return;}
      if(v==null||!String(v).trim()) return;
      var name=folderSafe(String(v).trim().replace(/\.junoview$/i,''));
      folderSaveDisk(nm,true,{name:name+'.junoview'});
    });
  }
  function folderSaveDisk(nm,pick,choice){
    if(!window.showDirectoryPicker){
      toast('This browser cannot write to a folder. In File, use Download '
        +'the project as one file',8000);
      return;
    }
    flushTextEdits();
    var dh=null;
    /* `pick`: another folder chosen (Save's Change), never the one it has */
    (pick?Promise.resolve(null):folderDirOf(nm)).then(function(h){
      return h?permAsk(h).then(function(ok){return ok?h:null;}):null;
    }).then(function(h){
      if(h) return h;
      return window.showDirectoryPicker({mode:'readwrite',
        id:'junoview-folders'}).then(function(parent){
        if(choice&&choice.name){
          return parent.getDirectoryHandle(choice.name).then(function(){
            throw new Error('A folder called “'+choice.name+'” already exists');
          },function(e){
            if(e&&e.name!=='NotFoundError') throw e;
            return parent.getDirectoryHandle(choice.name,{create:true});
          });
        }
        if(choice&&choice.existing){
          /* A different project's metadata must never be overwritten. */
          return Promise.all(['group.junoview.html','group.junoview'].map(function(n){
            return parent.getFileHandle(n).then(function(){return true;},function(e){
              if(e&&e.name==='NotFoundError') return false;throw e;});
          })).then(function(found){
            if(!found.some(Boolean)) return parent;
            return folderDirOf(nm).then(function(old){
              if(!old||typeof old.isSameEntry!=='function')
                throw new Error('This folder already contains a project');
              return old.isSameEntry(parent).then(function(same){
                if(!same) throw new Error('This folder already contains a project');
                return parent;
              });
            });
          });
        }
        /* the folder itself picked, or the one to put it in: never one
           with another project in it */
        var self=/\.junoview$/i.test(parent.name||'');
        return (self?Promise.resolve(parent)
          :parent.getDirectoryHandle(folderSafe(nm)+'.junoview',{create:true}))
          .then(function(h){
            return folderFreeFor(nm,h).then(function(ok){
              if(ok) return h;
              throw new Error(self?'This folder already contains a project'
                :'Another project is in \u201c'+h.name+'\u201d there');
            });
          });
      });
    }).then(function(h){
      dh=h;
      return folderFormWrite(nm,h).then(function(n){
        folderDirs[nm]=h;folderDiskSet(nm,h.name);
        idbPut(folderDirKey(nm),h).catch(function(){});
        return n;
      });
    }).then(function(n){
      var b=binderRec(nm),linked=b&&b.members.some(function(m){return !m.own;});
      toast('Saved “'+nm+'” as the folder '+dh.name
        +(linked?'. Its linked files are not in it':''),6000);
      folderPageDraw();
    }).catch(function(e){
      if(e&&e.name==='AbortError') return;
      toast('Could not save the folder: '+((e&&e.message)||e),8000);
    });
  }
  /* a folder's record changed: its group file follows, when the folder
     is on disk and may be written without asking (an autosave never asks) */
  var folderOwed={},folderFilesOwed={},folderWriting={},folderOwedT=0;
  /* {bn:1}: its files on disk lack their versions (folderHomeFile) */
  var folderWhole={};
  /* a project's files changed here and not yet written: {bn:{id:1}}
     (57w projDirty) */
  var folderFilesDirty={};
  function folderOweFiles(nm){folderFilesOwed[nm]=1;}
  function folderOwe(nm){
    if(!folderDiskName(nm)) return;
    folderOwed[nm]=1;
    clearTimeout(folderOwedT);
    folderOwedT=setTimeout(function(){
      var names=Object.keys(folderOwed);folderOwed={};
      names.forEach(function(n){
        /* Keep writes in order when a large project is still saving. */
        var task=(folderWriting[n]||Promise.resolve()).then(function(){
          return folderDirOf(n);
        }).then(function(h){
          if(!h) return null;
          return permOK(h).then(function(ok){
            if(!ok){toast('Allow access to the project folder to save changes',8000);
              return null;}
            /* a member new to the folder gets its file too */
            var b=binderRec(n);
            return folderNamedIn(h).then(function(before){
              var files=b?folderFileNames(b,folderIsOne,folderHad(b,before)):{};
              var fresh=b&&b.members.some(function(m){
                var old=before.filter(function(x){return x.deck===m.deck;})[0];
                var handle=fileHandles[m.deck];
                return !old||(old.file||old.dir)!==files[m.deck]
                  ||(m.own&&!folderIsOne(m.deck)
                    &&(!handle||handle.name!==projBase(files[m.deck])));
              });
              var withFiles=!!folderFilesOwed[n];delete folderFilesOwed[n];
              /* every file is also written when a File size setting has
                 changed since the folder was last written whole; the
                 group file alone would be the only file with the current
                 settings */
              if(folderFormDue(n)) return folderFormWrite(n,h);
              /* so do a new member and a first write (folderHomeFile):
                 every file is written, with its versions */
              if(fresh||folderWhole[n]){
                delete folderWhole[n];
                return folderFormWrite(n,h);
              }
              return folderWriteAll(n,h,true,0,withFiles);
            });
          });
        }).catch(function(e){
          folderFilesOwed[n]=1;
          toast('Could not save the project: '+((e&&e.message)||e),8000);
        });
        folderWriting[n]=task;
        task.then(function(){if(folderWriting[n]===task) delete folderWriting[n];});
      });
    },600);
  }
  /* ---- opening a folder from disk --------------------------------------- */
  function folderOpenDisk(){
    if(!window.showDirectoryPicker){
      toast('This browser cannot open folders. Use Chrome or Edge',8000);
      return;
    }
    window.showDirectoryPicker({mode:'readwrite',id:'junoview-folders'})
      .then(folderOpenDir).catch(function(e){
        if(e&&e.name==='AbortError') return;
        toast('Could not open the folder: '+((e&&e.message)||e),8000);
      });
  }
  function folderEntries(dh){
    var out={},it=dh.values();
    function step(){
      return it.next().then(function(r){
        if(r.done) return out;
        if(r.value) out[r.value.name]=r.value;
        return step();
      });
    }
    return step();
  }
  function folderReadText(fh){
    return fh.getFile().then(function(f){return f.text();});
  }
  /* is this file's text a folder's group file (or a whole folder in one
     file)? Then it names no presentation of its own */
  function folderTextIs(txt){
    var o=null;
    try{o=parseDeckText(txt);}catch(e){o=null;}
    var list=(o&&Array.isArray(o.presentations))?o.presentations
      :Array.isArray(o)?o:[];
    return !!(o&&o.junoviewFolder)||list.some(function(p){
      return p&&p.kind==='binder';});
  }
  /* (`txt`: a file's text, or what it was read as) */
  function folderFirstDeck(txt){
    var o=typeof txt==='string'?parseDeckText(txt):txt;
    var list=(o&&Array.isArray(o.presentations))?o.presentations
      :Array.isArray(o)?o:(o&&Array.isArray(o.slides))?[o]:[];
    return list.filter(function(p){
      return p&&Array.isArray(p.slides)&&p.kind!=='binder';})[0]||null;
  }
  /* the versions a file (`o`, read) carries of its presentation `d` */
  function folderVersionsOf(o,d){
    var h=o&&o.history;
    return (h&&typeof h==='object'&&!Array.isArray(h)&&d
      &&Object.prototype.hasOwnProperty.call(h,d.name))?h[d.name]:null;
  }
  /* the folder's record from the files it holds: group.junoview.html's,
     or -- a directory of .junoview.html files without one -- a member for
     each, in name order. Pure but for reading the record. */
  function folderRecFromFiles(dirName,names,groupObj){
    var base=String(dirName||'Folder').replace(/\.junoview$/i,'')||'Folder';
    var list=(groupObj&&Array.isArray(groupObj.presentations))
      ?groupObj.presentations:Array.isArray(groupObj)?groupObj:[];
    /* the last record: a whole folder in one object lists the folders
       kept in it first (folder_bundle) */
    var recs=list.filter(function(p){return p&&p.kind==='binder';});
    var rec=recs[recs.length-1];
    if(rec){
      rec=deep(rec);
      if(!rec.name) rec.name=base;
      return rec;
    }
    var members=names.filter(function(n){
      return /\.junoview(\.html)?$/i.test(n)&&!/^group\.junoview/i.test(n);
    }).sort().map(function(n){
      return {deck:base+' - '+n.replace(/\.junoview(\.html)?$/i,''),own:1,
        file:n};
    });
    return {name:base,kind:'binder',slides:[],members:members,at:''};
  }
  /* A folder this browser has opened before opens at once from what the
     browser keeps. Its files' times and sizes (folderStampsNow, no file
     read) are compared with those of the last read, and only if one
     differs is the folder read again, quietly. Pictures come last
     (folderImagesSoon). */
  var FOLDER_STAMP_KEY='jv-foldstamp:'+SCOPE;
  function folderStampsAll(){
    var o=null;
    try{o=JSON.parse(lsGet(FOLDER_STAMP_KEY)||'null');}catch(e){o=null;}
    return (o&&typeof o==='object'&&!Array.isArray(o))?o:{};
  }
  function folderStampOf(f){return (+f.lastModified||0)+':'+(+f.size||0);}
  function folderStampsSet(nm,s){
    var o=folderStampsAll();
    if(s) o[nm]=s; else delete o[nm];
    lsSet(FOLDER_STAMP_KEY,JSON.stringify(o),true);
  }
  /* every file under `dh` by its path: "time:size" -- metadata only */
  /* `was`: the stamps kept. A disk that takes capitals for the same lists
     a file as it was first named: it is given under the name kept. */
  function folderStampsNow(dh,was){
    var out={};
    function walk(d,pre,depth){
      return folderEntries(d).then(function(es){
        return Promise.all(Object.keys(es).map(function(n){
          var h=es[n];
          if(h.kind==='directory')
            return depth<8?walk(h,pre+n+'/',depth+1):null;
          return h.getFile().then(function(f){
            out[pre+n]=folderStampOf(f);
          },function(){});
        }));
      });
    }
    return walk(dh,'',0).then(function(){
      var low={};
      Object.keys(out).forEach(function(p){low[p.toLowerCase()]=p;});
      Object.keys(was||{}).forEach(function(p){
        var as=low[p.toLowerCase()];
        if(!as||out[p]||was[as]) return;
        out[p]=out[as];delete out[as];
      });
      return out;
    });
  }
  /* the paths whose stamp differs (added, gone or changed). Pure. */
  function folderStampsDiff(was,now){
    var out={};
    Object.keys(was||{}).concat(Object.keys(now||{})).forEach(function(k){
      if((was||{})[k]!==(now||{})[k]) out[k]=1;});
    return out;
  }
  /* the project this browser keeps for directory `dh`, if any */
  function folderKnownAs(dh){
    var disk=folderDiskAll();
    var names=Object.keys(disk).filter(function(nm){
      return disk[nm]===dh.name&&binderRec(nm)&&folderHasHere(nm);});
    return names.reduce(function(p,nm){
      return p.then(function(hit){
        if(hit) return hit;
        return folderDirOf(nm).then(function(h){
          return h&&h.isSameEntry?h.isSameEntry(dh):false;
        }).then(function(same){return same?nm:'';},function(){return '';});
      });
    },Promise.resolve(''));
  }
  function folderOpenDir(dh){
    return folderKnownAs(dh).then(function(nm){
      if(!nm) return folderReadAll(dh);
      folderDirs[nm]=dh;
      idbPut(folderDirKey(nm),dh).catch(function(){});
      folderOpenNamed(nm);
      folderRecheck(nm,dh);
      return nm;
    });
  }
  /* the first open of a folder: read, adopted, opened; pictures after.
     A folder with nothing of Junoview's in it is made a project only on
     a yes, so a wrong pick leaves no empty project behind. */
  function folderReadAll(dh){
    var stamps=folderStampsNow(dh).catch(function(){return null;});
    return folderReadDir(dh,0).then(function(x){
      var bare=!x.group&&!(x.rec.members||[]).length&&!(x.rec.files||[]).length
        &&!x.subs.length;
      if(!bare) return x;
      return new Promise(function(done){
        askYes({title:'No project in \u201c'+dh.name+'\u201d',
          what:'This folder has no Junoview project in it. Make it a '
            +'project?',
          ok:'Make a project',cancel:'Cancel'},function(y){
          done(y===true?x:null);});
      });
    }).then(function(x){
      var nm=x&&String(x.rec.name||'Folder');
      if(!x||!folderIsOne(nm)) return x;
      return folderMovedTo(nm,dh).then(function(own){
        if(own) return x;
        return new Promise(function(done){
          askYes({title:'\u201c'+nm+'\u201d is already here',
            what:'Replace the project in this browser with this folder, or '
              +'open the folder as another project, under a new name.',
            ok:'Replace',alt:'Keep both',cancel:'Cancel',danger:true},
            function(y){
            if(y==='alt') folderRecAs(x,binderFreeName(nm));
            done(y===true||y==='alt'?x:null);});
        });
      });
    }).then(function(x){
      if(!x) return null;
      var subs=x.subs.map(function(s){
        return {nm:folderAdopt(s.rec,s.decks,s.bind,s.dh,true,s.hist),
          dh:s.dh};});
      var nm=folderAdopt(x.rec,x.decks,x.bind,dh,false,x.hist);
      stamps.then(function(s){if(s) folderStampsSet(nm,s);});
      subs.concat([{nm:nm,dh:dh}]).forEach(function(s){
        /* then put back the pictures each file names */
        folderImagesSoon(s.nm,s.dh,null).then(function(){
          return projHydrate(s.nm);},function(){});});
      return nm;
    });
  }
  /* is the folder `dh` the one project `nm` is kept in, as it is or moved
     on disk? Its project file is as it was left here, or the old place is
     empty. (A project kept in no folder is another one.) */
  function folderMovedTo(nm,dh){
    var G='group.junoview.html';
    return Promise.all([folderDirOf(nm),dh.getFileHandle(G)
      .then(function(h){return h.getFile();}).catch(function(){return null;})])
      .then(function(r){
      if(r[1]&&(folderStampsAll()[nm]||{})[G]===folderStampOf(r[1]))
        return true;
      if(!r[0]) return false;
      return r[0].isSameEntry(dh).then(function(same){
        if(same) return true;
        return permReadOK(r[0]).then(function(ok){
          if(!ok) return false;
          return r[0].getFileHandle(G).then(function(){return false;},
            function(e){return !!(e&&e.name==='NotFoundError');});
        });
      });
    });
  }
  /* {name: its name now} for the files `names` of a project called `was`,
     taken in as the project `to`. They are named for the project ("Thesis -
     Plan"), and one whose name another file here has gets a free name.
     `mine(name)`: the one here is that very file, and keeps it. */
  function folderNamesAs(was,to,names,mine){
    var pre=was+' - ',out={},used={};
    used[to]=1;
    names.forEach(function(n){if(mine&&mine(n)) used[out[n]=n]=1;});
    names.forEach(function(n){
      if(out[n]) return;
      var base=n.indexOf(pre)===0?to+' - '+n.slice(pre.length):n,nm=base,k=1;
      while(used[nm]||binderMemberHere(nm)||draftUnread(nm))
        nm=base+' '+(++k);
      used[out[n]=nm]=1;
    });
    return out;
  }
  /* what folderReadDir read, as project `to` */
  function folderRecAs(x,to){
    var names=folderNamesAs(x.rec.name,to,(x.rec.members||[]).filter(
      function(m){return m&&typeof m.deck==='string'&&m.deck&&m.own;})
      .map(function(m){return m.deck;}));
    function named(o){
      var out={};
      Object.keys(names).forEach(function(n){if(o[n]) out[names[n]]=o[n];});
      return out;
    }
    x.subs.forEach(function(s){
      if(names[s.rec.name]) s.rec.name=names[s.rec.name];});
    folderRecNames(x.rec,function(n){return names[n]||n;});
    x.rec.name=to;
    x.decks=named(x.decks);x.bind=named(x.bind);x.hist=named(x.hist);
  }
  /* a folder opened from what the browser keeps: read again only if a
     file in it changed. A changed file that is on screen is left as it
     is (its edits here are not overwritten) and named. */
  function folderRecheck(nm,dh){
    var was=folderStampsAll()[nm];
    return folderStampsNow(dh,was).then(function(now){
      var changed=folderStampsDiff(was,now);
      if(was&&!Object.keys(changed).length){
        folderImagesSoon(nm,dh,null).then(function(ids){
          folderUsesAgain(nm,ids);projHydrate(nm);});
        return;
      }
      return folderReadDir(dh,0).then(function(x){
        var held='',n=0;
        Object.keys(x.decks).forEach(function(k){
          var np=normPres(x.decks[k]);np.name=k;
          var have=loadDraft(k)||savedByName(k);
          if(have&&sameDeck(have,np)) return;
          if(pres&&pres.name===k){held=k;delete x.decks[k];return;}
          n++;
        });
        x.subs.forEach(function(s){
          folderAdopt(s.rec,s.decks,s.bind,s.dh,true,s.hist);});
        x.rec.name=nm;
        folderAdopt(x.rec,x.decks,x.bind,dh,true,x.hist);
        if(held){
          /* still counted as changed the next time */
          (x.rec.members||[]).forEach(function(m){
            if(m.deck===held&&m.file) delete now[m.file];});
        }
        /* Files put in the folder outside Junoview join the project, but
           only those new since it was last read. Passing every stamp would
           make each picture and note that had sat untracked in the folder
           join the project on the next presentation save. */
        var fresh={};
        if(was) Object.keys(now).forEach(function(p){
          if(!(p in was)) fresh[p]=now[p];});
        folderStampsSet(nm,now);
        return folderAdoptNew(nm,dh,fresh,x.rec).then(function(added){
        folderImagesSoon(nm,dh,was?changed:null).then(function(ids){
          folderUsesAgain(nm,ids);projHydrate(nm);});
        if(!n&&!held) return;
        renderPresentationHub();
        renderPresTabs();
        if($('#deck-folder')) folderPageDraw();
        toast((n?n+' file'+(n===1?'':'s')+' in “'+nm+'” changed on disk'
          +' and '+(n===1?'was':'were')+' loaded again':'')
          +(held?(n?'. ':'')+'“'+held+'” changed on disk. Reopen the folder to '
            +'load it':''),
          8000);
        void added;
        });
      });
    }).catch(function(){});
  }
  /* Looks at the project's own files again when the window returns to the
     front. Pictures, .bib and text changed in the folder are read in (and
     a picture's uses refreshed), and files put there are taken in. Only
     those: a presentation saves to its own file as it is edited, and
     reading it back here would count each save as a change made on disk.
     Stamps only the paths it looked at. */
  var folderBigSaid={};
  function folderRecheckFiles(nm,dh){
    var b=binderRec(nm);
    if(!b||!dh) return Promise.resolve(0);
    var all=folderStampsAll(),was=all[nm]||{};
    return folderStampsNow(dh,was).then(function(now){
      var mine={},dirty=folderFilesDirty[nm]||{};
      (b.files||[]).forEach(function(f){mine[f.path]=f;});
      /* `held`: text changed on disk and here, not yet written. It is
         neither read in nor stamped, so the next write sees the change on
         disk and keeps the disk copy. */
      var changed={},texts=[],held=[];
      Object.keys(mine).forEach(function(p){
        if(!now[p]||now[p]===was[p]) return;
        changed[p]=1;
        var f=mine[p];
        if(projKindOf(f)==='image') return;
        if(dirty[f.id]) held.push(p); else texts.push(f);
      });
      var rec=folderGroupRec(b,folderIsOne);
      var big=[];
      return Promise.all(texts.map(function(f){
        return projDiskEntry(dh,f.path).then(function(fh){
          return fh?fh.getFile():null;
        }).then(function(x){
          if(!x) return null;
          if(x.size>PROJ_TEXT_MAX){big.push(f.path);return null;}
          return x.text();
        }).then(function(t){
          if(typeof t!=='string'||t===(f.text||'')) return;
          projEdit(nm,function(r){
            r.files.forEach(function(x){
              if(x.id===f.id){x.text=t;x.size=t.length;}});});
          projBibMemo=null;
          if(projPageKey==='f:'+f.id){projPageNoKeep=true;projPageDraw();}
        }).catch(function(){});
      })).then(function(){
        /* said once for each change, not at every look */
        var say=big.filter(function(p){
          var k=nm+'|'+p+'|'+now[p],y=!folderBigSaid[k];
          folderBigSaid[k]=1;return y;});
        if(say.length) toast(projNamesSay(say)+' changed on disk and '
          +(say.length===1?'is':'are')+' too large, so the project keeps the '
          +'copy it had',8000);
        return folderAdoptNew(nm,dh,Object.keys(now).filter(function(p){
          return !was[p];}).reduce(function(o,p){o[p]=now[p];return o;},{}),rec);
      }).then(function(){
        var st=folderStampsAll(),m=st[nm]||{};
        Object.keys(now).forEach(function(p){
          /* (a file too big to read in stays "changed": never written over;
             so does one held for its edit here) */
          if((mine[p]||!was[p])&&big.indexOf(p)<0&&held.indexOf(p)<0)
            m[p]=now[p];});
        Object.keys(mine).forEach(function(p){if(!now[p]) delete m[p];});
        st[nm]=m;
        lsSet(FOLDER_STAMP_KEY,JSON.stringify(st),true);
        return folderImagesSoon(nm,dh,changed);
      }).then(function(ids){
        folderUsesAgain(nm,ids);
        return (ids||[]).length;
      });
    }).catch(function(){return 0;});
  }
  /* The pictures read in again from disk are put in every place they are
     used, since the slides keep the old bytes. */
  function folderUsesAgain(nm,ids){
    if(!ids||!ids.length||typeof projRefreshUses!=='function') return;
    var total=0;
    ids.reduce(function(p,id){
      return p.then(function(){
        return projRefreshUses(nm,id,true).then(function(k){total+=k||0;});
      });
    },Promise.resolve()).then(function(){
      if(total) toast(ids.length+' picture'+(ids.length===1?'':'s')
        +' changed on disk and '+(ids.length===1?'was':'were')+' refreshed',6000);
    });
  }
  /* ---- What somebody else put in the project ----
     A project's folder can be on a shared drive, or open in another
     browser. Its project file is then written by somebody else and names
     files this browser has never seen: written again from the record here
     it would not name them, and folderSweep would delete them. So a
     project file that is not as it was left here is read first, and what
     it names without a stamp here joins the record. (A path with a stamp
     was known here: it is not in the record because it was taken out.)
     A file whose name one here has too joins under a free name. Resolves
     to the number that joined. */
  function folderTakeIn(nm,dh){
    var was=folderStampsAll()[nm]||{},G='group.junoview.html',now='';
    return dh.getFileHandle(G).then(function(h){return h.getFile();},
      function(e){
        if(e&&e.name==='NotFoundError') return null;
        throw e;
      }).then(function(f){
      /* No project file in it yet: the stamps are for the folder the
         project was in before, unless this is that folder (one opened from
         presentations alone has no project file until it is written). */
      if(!f) return folderDirOf(nm).then(function(h){
        return !!(h&&h.isSameEntry)&&h.isSameEntry(dh);
      }).then(function(same){
        if(!same) folderStampsSet(nm,null);
        return null;});
      now=folderStampOf(f);
      return now===was[G]?null:folderReadDir(dh,0);
    }).then(function(x){
      var b=x&&binderRec(nm);
      if(!b||b.group) return 0;
      function fresh(p){
        return !!p&&!was[p]&&!was[p+'/'+G];}
      var here={},pre=x.rec.name+' - ',come=[],n=0;
      b.members.forEach(function(m){here[m.deck]=1;});
      (x.rec.members||[]).forEach(function(m){
        if(!m||typeof m.deck!=='string'||!m.deck
           ||!fresh(m.file||m.link||m.dir)) return;
        var d=x.decks[m.deck],to=m.deck;
        if(m.own&&x.rec.name!==nm&&to.indexOf(pre)===0)
          to=nm+' - '+to.slice(pre.length);
        var have=m.own&&d&&folderDeck(to);
        if(here[to]&&!(have&&!sameDeck(have,normPres(d)))) return;
        if(have&&!sameDeck(have,normPres(d))) to=binderFreeName(to);
        come.push({m:m,to:to,d:d});
      });
      var files=(x.rec.files||[]).filter(function(f){
        return f&&fresh(f.path)&&!(b.files||[]).some(function(g){
          return g.id===f.id
            ||g.path.toLowerCase()===String(f.path).toLowerCase();});});
      var ids=folderIdClash(nm,files);
      files=files.map(function(f){
        return ids[f.id]?Object.assign({},f,{id:ids[f.id]}):f;});
      x.subs.forEach(function(s){
        if(come.some(function(c){return c.m.dir&&c.to===s.rec.name;}))
          folderAdopt(s.rec,s.decks,s.bind,s.dh,true,s.hist);});
      come.forEach(function(c){
        if(!c.d) return;
        var np=normPres(c.d);np.name=c.to;
        projEachImage(np,function(a){if(ids[a.pf]) a.pf=ids[a.pf];});
        draftSet(c.to,JSON.stringify(np),true);
        projectKeepNew(np);
        if(x.hist[c.m.deck]) hfAdopt(c.to,x.hist[c.m.deck]);
        var h=c.to===c.m.deck&&x.bind[c.to];
        if(h){
          bindFileOf(c.to,h);folderMemberFh[c.to]=h;
          fileNoted(c.to,h,h.__jvText);
          delete h.__jvText;
        }
      });
      var albs=(x.rec.albums||[]).filter(function(a){
        return a&&!(b.albums||[]).some(function(g){return g.id===a.id;});});
      var shows=(x.rec.shows||[]).filter(function(a){
        return a&&!(b.shows||[]).some(function(g){return g.id===a.id;});});
      var notes=Object.keys(x.rec.pnotes||{}).filter(function(k){
        return !(b.pnotes||{})[k];});
      n=come.length+files.length;
      if(n||albs.length||shows.length||notes.length) binderEdit(nm,function(r){
        come.forEach(function(c){
          var o={deck:c.to};
          if(c.m.own) o.own=1;
          if(c.m.ro) o.ro=1;
          if(c.m.loc) o.loc=c.m.loc;
          r.members.push(o);
        });
        r.files=(r.files||[]).concat(files);
        r.dirs=(r.dirs||[]).concat(x.rec.dirs||[]);
        r.albums=(r.albums||[]).concat(albs);
        r.shows=(r.shows||[]).concat(shows);
        r.pnotes=r.pnotes||{};
        notes.forEach(function(k){
          var id=k.indexOf('f:')===0&&ids[k.slice(2)];
          r.pnotes[id?'f:'+id:k]=x.rec.pnotes[k];});
      });
      /* known from now on (looked at again once: no time is noted) */
      var st=folderStampsAll(),mine=st[nm]||{};
      come.forEach(function(c){mine[c.m.file||c.m.link||c.m.dir]='?';});
      files.forEach(function(f){mine[f.path]='?';});
      mine[G]=now;
      st[nm]=mine;
      lsSet(FOLDER_STAMP_KEY,JSON.stringify(st),true);
      if(!n) return 0;
      folderImagesSoon(nm,dh,null).then(function(){return projHydrate(nm);},
        function(){});
      toast('Added '+n+' file'+(n===1?'':'s')+' found in the project\u2019s '
        +'folder: '+projNamesSay(come.map(function(c){
          return binderShort(nm,{deck:c.to,own:1});})
          .concat(files.map(function(f){return f.path;}))),7000);
      return n;
    });
  }
  /* pictures, .bib and text files put in the project's folders outside
     Junoview, taken in (up to 300 at once, in one change): never a file
     of a folder kept in it, a hidden file, or a presentation's own */
  function folderAdoptNew(nm,dh,now,rec){
    var b=binderRec(nm);
    if(!b||b.group) return Promise.resolve(0);
    var known={},skipDirs=[];
    (b.files||[]).forEach(function(f){known[f.path.toLowerCase()]=1;});
    (rec.members||[]).forEach(function(m){
      [m.file,m.link].forEach(function(x){if(x) known[String(x).toLowerCase()]=1;});
      if(m.dir) skipDirs.push(String(m.dir)+'/');
    });
    var paths=Object.keys(now||{}).filter(function(path){
      if(known[path.toLowerCase()]||projPathNorm(path)!==path) return false;
      if(path.split('/').some(function(seg){return seg.charAt(0)==='.';})) return false;
      if(skipDirs.some(function(d){return path.indexOf(d)===0;})) return false;
      if(/(^|\/)group\.junoview(\.html)?$/i.test(path)) return false;
      if(/\.(junoview(\.html)?|link\.json)$/i.test(path)) return false;
      if(/\.junoview\//i.test(path)) return false;
      return !!PROJ_TYPES[projExt(path)];
    }).sort().slice(0,300);
    if(!paths.length) return Promise.resolve(0);
    var recs=[],big=[];
    return Promise.all(paths.map(function(path){
      var size=+String(now[path]).split(':')[1]||0;
      var o={id:projNewId(),path:path,type:PROJ_TYPES[projExt(path)]};
      if(size) o.size=size;
      if(projKindOf(o)==='image'){recs.push(o);return null;}
      /* text over the upload limit is not read (a 6 MB .csv would be read
         whole into the record) */
      if(size>PROJ_TEXT_MAX){big.push(path);return null;}
      return projDiskEntry(dh,path).then(function(fh){
        return fh?fh.getFile():null;
      }).then(function(f){
        if(!f) return null;
        if(f.size>PROJ_TEXT_MAX){big.push(path);return null;}
        return f.text();
      }).then(function(t){
        if(typeof t==='string'){o.text=t;o.size=t.length;recs.push(o);}
      }).catch(function(){});
    })).then(function(){
      /* one toast for what was added and what was not */
      var no=big.length?'Not added: '+projNamesSay(big)
        +' (too large)':'';
      if(!recs.length){if(no) toast(no,8000);return 0;}
      projEdit(nm,function(r){
        var ds=r.dirs.slice();
        recs.forEach(function(o){
          if(r.files.some(function(f){return f.path.toLowerCase()===o.path.toLowerCase();}))
            return;
          r.files.push(o);
          var d=projParent(o.path);if(d) ds.push(d);
        });
        r.dirs=projDirsNorm(ds);
      });
      toast('Added '+recs.length+' file'+(recs.length===1?'':'s')
        +' found in the project’s folder: '+projNamesSay(recs.map(function(o){
          return o.path;}))+(no?'. '+no:''),no?10000:7000);
      return recs.length;
    });
  }
  /* what a directory holds: its record, its files, the handles to bind,
     and the same for each folder kept in it (`subs`, deepest first) */
  function folderReadDir(dh,depth){
    var files=null;
    return filesReady().then(function(){return folderEntries(dh);})
    .then(function(f){
      files=f;
      var g=files['group.junoview.html']||files['group.junoview'];
      return g?folderReadText(g).then(function(t){return parseDeckText(t);})
        :null;
    }).then(function(gobj){
      var rec=folderRecFromFiles(dh.name,Object.keys(files).filter(
        function(n){return files[n].kind==='file';}),gobj);
      var reads=[],decks={},bind={},hist={},subs=[];
      (rec.members||[]).forEach(function(m){
        if(!m||typeof m.deck!=='string'||!m.deck) return;
        reads.push(Promise.resolve().then(function(){
          function entry(path,kind){
            if(!path||projPathNorm(path)!==path) return Promise.resolve(null);
            return projDirAt(dh,projParent(path),false).then(function(parent){
              return kind==='dir'?parent.getDirectoryHandle(projBase(path))
                :parent.getFileHandle(projBase(path));
            }).catch(function(){return null;});
          }
          if(m.own&&m.dir&&depth<8){
            return entry(m.dir,'dir').then(function(sd){
              if(!sd) return;
              return folderReadDir(sd,depth+1).then(function(x){
                subs=subs.concat(x.subs);x.rec.name=m.deck;
                subs.push({rec:x.rec,decks:x.decks,bind:x.bind,dh:sd,
                  hist:x.hist});
              });
            });
          }
          if(m.own&&m.file){
            return entry(m.file,'file').then(function(fh){
              if(!fh) return;
              return folderReadText(fh).then(function(t){
                var o=parseDeckText(t),d=folderFirstDeck(o);
                if(!d) return;
                decks[m.deck]=d;bind[m.deck]=fh;
                hist[m.deck]=folderVersionsOf(o,d);
                /* noted as read once it is taken in (folderAdopt) */
                fh.__jvText=t;
              });
            });
          }
          if(m.link){
            return entry(m.link,'file').then(function(fh){
              if(!fh) return;
              return folderReadText(fh).then(function(t){
                var o=null;try{o=JSON.parse(t);}catch(e){}
                if(o&&typeof o.name==='string'&&o.name) m.deck=o.name;
              });
            });
          }
          return null;
        }));
      });
      /* read the project's files from their paths, all at once */
      if(Array.isArray(rec.files)&&typeof folderReadFiles==='function')
        reads.push(folderReadFiles(rec,dh));
      return Promise.all(reads).then(function(){
        return {rec:rec,decks:decks,bind:bind,subs:subs,hist:hist,
          group:!!gobj};});
    });
  }
  /* a folder the server read for the desktop app (Python's
     folder_bundle: {junoviewFolder:1, presentations:[files..., record]}) */
  function folderImportObj(obj){
    var list=Array.isArray(obj&&obj.presentations)?obj.presentations:[];
    var rec=folderRecFromFiles(obj.folder||'Folder',[],{presentations:list});
    var decks={};
    list.forEach(function(p){
      if(p&&p.kind!=='binder'&&typeof p.name==='string'&&Array.isArray(p.slides))
        decks[p.name]=p;
    });
    /* the folders kept in it, quietly, before the folder itself */
    list.filter(function(p){return p&&p.kind==='binder'&&p!==list[list.length-1];})
      .forEach(function(p){folderAdopt(p,decks,{},null,true);});
    folderAdopt(rec,decks,{},null);
    return list.length;
  }
  /* the folder's files and record into the library -- each file kept in
     it as the folder has it (the folder is what was opened: no "-2"
     copies of its own files), a linked one named -- bound to its file on
     disk when there is one, and the folder opened on its page */
  /* `hist`: the versions each file carries, by the file's name here */
  function folderAdopt(rec,decks,bind,dh,quiet,hist){
    var nm=String(rec.name||'Folder');
    if(presentationByName(nm)&&!folderIsOne(nm)) nm=binderFreeName(nm);
    var members=[];
    /* what only this browser's record of it holds: the file each copy was
       taken from, and where the project is on Home */
    var was=folderIsOne(nm)?binderRec(nm):null,srcOf={};
    ((was&&was.members)||[]).forEach(function(m){
      if(m.src) srcOf[m.deck]=m.src;});
    /* A file id that another project in this browser already has (the
       same folder opened under two names, or a copy of it) gets a new id.
       Bytes and source handles are stored by id, so they are copied, and
       every use in this project's presentations follows the new id. */
    var remap=folderIdClash(nm,rec.files),moved=Object.keys(remap).length>0;
    folderRecIds(rec,remap);
    (rec.members||[]).forEach(function(m){
      if(!m||typeof m.deck!=='string'||!m.deck) return;
      var d=decks[m.deck];
      if(m.own&&d){
        var np=normPres(d);np.name=m.deck;
        if(moved) projEachImage(np,function(a){
          if(remap[a.pf]) a.pf=remap[a.pf];});
        var have=loadDraft(m.deck)||savedByName(m.deck);
        if(hist&&hist[m.deck]) hfAdopt(m.deck,hist[m.deck]);
        if(!(have&&sameDeck(have,np))){
          /* changed here and not in the file: kept as a version */
          if(have&&typeof folderUnwritten==='function'
             &&folderUnwritten(m.deck))
            histKeepCopy(m.deck,have,'Before the folder was opened')
              .catch(function(){});
          if(pres&&pres.name===m.deck) pres=np;
          draftSet(m.deck,JSON.stringify(np),true);
          projectKeepNew(np);
        }
      }
      var mo=m.own?(m.ro?{deck:m.deck,own:1,ro:1}:{deck:m.deck,own:1})
        :{deck:m.deck};
      if(typeof m.loc==='string'&&m.loc) mo.loc=m.loc;
      if(m.hide) mo.hide=1;
      if(srcOf[m.deck]) mo.src=srcOf[m.deck];
      members.push(mo);
    });
    var r=binderNorm({name:nm,kind:'binder',members:members,at:rec.at,
      play:rec.play,shows:rec.shows,one:rec.one,dirs:rec.dirs,
      files:rec.files,kit:rec.kit,pnotes:rec.pnotes,albums:rec.albums,
      look:rec.look,about:rec.about,
      folder:was&&was.folder,gone:was&&was.gone});
    var have=loadDraft(nm)||savedByName(nm);
    if(!(have&&JSON.stringify(binderNorm(have))===JSON.stringify(r))){
      draftSet(nm,JSON.stringify(r),true);
      projectKeepNew(r);
    }
    Object.keys(bind||{}).forEach(function(k){
      var h=bind[k],t=h.__jvText,note=deckMeta(k).disk;
      delete h.__jvText;
      bindFileOf(k,h);folderMemberFh[k]=h;
      if(decks[k]&&t) fileNoted(k,h,t);
      /* not taken from the folder: its next save still has to find that
         the file changed */
      else if(note) deckMetaSet(k,{disk:note});});
    if(pres&&bind&&bind[pres.name]&&saveTarget!=='file') setTarget('file',true);
    if(dh){
      folderDirs[nm]=dh;
      idbPut(folderDirKey(nm),dh).catch(function(){});
      folderDiskSet(nm,dh.name);
    }
    /* read the project's pictures from disk into the store */
    if(typeof projAbsorb==='function') projAbsorb(nm);
    if(quiet) return nm;
    renderPresentationHub();
    var b=binderRec(nm),here=b&&b.members.filter(function(m){
      return binderMemberHere(m.deck);});
    if(here&&here.length) projOpenOn(nm);
    else {binderCtx=null;choosePresentation(nm);}
    toast('Opened the project “'+nm+'”',4000);
    return nm;
  }
  /* does `nm` hold a change its file has not had? */
  function folderUnwritten(nm){
    var m=deckMeta(nm),n=String(m.disk||'').split(':');
    return !!fileOwed[nm]
      ||(+m.edited||0)>Math.max(+m.saved||0,+n[3]||0);
  }
  /* the record `rec` of a project with its files under the new ids `ids`:
     in its list, the pictures' notes and the photo albums. (projEachImage
     goes through the pictures on slides.) */
  function folderRecIds(rec,ids){
    function to(id){return ids[id]||id;}
    rec.files=(rec.files||[]).map(function(f){
      return f&&ids[f.id]?Object.assign({},f,{id:ids[f.id]}):f;});
    rec.albums=(rec.albums||[]).map(function(a){
      return a&&Array.isArray(a.pics)
        ?Object.assign({},a,{pics:a.pics.map(to)}):a;});
    var notes={};
    Object.keys(rec.pnotes||{}).forEach(function(k){
      notes[k.indexOf('f:')===0?'f:'+to(k.slice(2)):k]=rec.pnotes[k];});
    rec.pnotes=notes;
  }
  /* {old id: new id} for the files of `files` whose id another project
     than `nm` has, and for the ids in `more`. Each new id gets the old
     one's bytes, unless the file brings its own (`data`), and its source
     handle. */
  function folderIdClash(nm,files,more){
    var mine={},theirs=Object.assign({},more),brings={},out={};
    (Array.isArray(files)?files:[]).forEach(function(f){
      if(!f||typeof f.id!=='string') return;
      mine[f.id]=1;
      if(f.data) brings[f.id]=1;});
    if(!Object.keys(mine).length||typeof projNewId!=='function') return out;
    savedNameList().concat(draftNames()).forEach(function(n){
      if(n===nm) return;
      var f=presFacts(n);
      if(!f||f.kind!=='binder') return;
      var b=binderRec(n);
      ((b&&b.files)||[]).forEach(function(x){if(mine[x.id]) theirs[x.id]=1;});
    });
    Object.keys(theirs).forEach(function(id){
      var nid=projNewId();
      out[id]=nid;
      if(!brings[id]) projBlobGet(id).then(function(d){
        if(d) return projBlobPut(nid,d);}).catch(function(){});
      projSrcHandle(id).then(function(h){return projSrcHandlePut(nid,h);})
        .catch(function(){});
    });
    return out;
  }
  /* ---- The front page ----
     The folder's own page, shown where the slide is, as Contents is (the
     ribbon is greyed while it is up). It shows the folder's name and where
     it is kept; actions on the whole folder (Present all, Add, New custom
     show, Save as a folder, Join, Download as one file); every file,
     dragged by the handle into another order, each opening to show its
     slides, which can be picked (click, Ctrl, Shift) and dragged into
     another file (Ctrl copies) or onto a custom show; and the custom
     shows, each a list of runs of slides, played from here. Drags use
     pointer events, because the browser's drag and drop does not work
     with a mouse in a list here. */
  var fdpPick=null,fdpDrag=null,fdpSay='',fdpSayUndo=false,
    fdpSaid={say:'',undo:false,at:0,of:''};   /* what it said last */
  function fdpRedo(){fdpUndo(true);}
  function fdpUndo(redo,step){
    redo=redo===true;
    var l=folderUndo(redo,step),did=redo?'Redone: ':'Undone: ';
    fdpPick=null;
    /* what it undid said something was done that no longer is */
    toastAway();
    var said=[l&&did+l,folderStays].filter(Boolean).join('. ');
    fdpSay=said||'Nothing to '+(redo?'redo':'undo')+' on this page';
    if($('#deck-folder')) folderPageDraw();
    else {
      /* (a picture, an album: the project's own pages, 57w) */
      if(projPageKey) projPageDraw();
      if(said) toast(said);
      fdpSay='';renderPresTabs();
    }
  }
  /* the Undo of a message about the step just kept: that step, whatever
     page is up when it is pressed */
  function fdpUndoThis(){
    var u=folderUndos[folderUndos.length-1];
    return function(){fdpUndo(false,u);};
  }
  function folderPageClose(){
    fdpPeekHide();
    var ov=$('#deck-folder');
    if(ov) ov.remove();
    fdpTicks={};fdpSelSync();
    fdpFor='';
    ssSet(FDP_UP_KEY,'');
    fdpPick=null;fdpDragEnd();
    updateUndoBtns();
    /* the file under it is on screen again, and its file may be newer */
    if(ov) setTimeout(fileLook,0);
    document.removeEventListener('keydown',folderPageKey,true);
    document.removeEventListener('paste',fdpPaste,true);
    window.removeEventListener('resize',folderPageFit);
    folderPageWatch(false);
    pjfWatch(false);
    if(deckEl.classList.contains('fdp-open')){
      deckEl.classList.remove('fdp-open');
      projUpSync();
      if(fdpTabWas&&typeof activeTab==='function'
         &&(activeTab()==='present'||fdpTab(activeTab())))
        setTab(fdpTabWas,true);
      fdpTabWas='';
      folderDoorsSync();
      var ft=$('#film-contents');
      if(ft) ft.setAttribute('aria-pressed','false');
      var st=$('#sht-contents');
      if(st) st.setAttribute('aria-pressed','false');
      if(typeof refresh==='function') refresh();
    }
  }
  /* Covers the thumbnails as well as the slide: the page is about every
     file, and one file's slides beside it would suggest otherwise. */
  /* where a page over the slide ends on the right: at the toolbar, when
     that stands down the side, whose buttons the page needs in reach */
  function pageRightEdge(right){
    var et=$('#edit-tools');
    if(!et||!deckEl.classList.contains('rbn-side')) return right;
    var r=et.getBoundingClientRect();
    return r.width&&r.height?Math.min(right,r.left):right;
  }
  function folderPageFit(){
    var ov=$('#deck-folder'),st=$('#deck-stage');
    if(!ov||!st) return;
    var rs=st.getBoundingClientRect(),left=rs.left,
      top=rs.top,bottom=rs.bottom;
    /* the thumbnails, and a logbook's Pages / Headings pane above them */
    [$('.dc-film'),$('#lb-nav')].forEach(function(fl){
      if(!fl||!fl.offsetParent) return;
      var rf=fl.getBoundingClientRect();
      if(rf.width){left=Math.min(left,rf.left);top=Math.min(top,rf.top);
        bottom=Math.max(bottom,rf.bottom);}
    });
    /* never over the tabs under the slide: File control is one of them */
    var sb=$('#deck-sheets'),rb=null;
    if(sb&&!sb.hidden&&sb.offsetParent){
      rb=sb.getBoundingClientRect();
      if(rb.height) bottom=Math.min(bottom,rb.top);
    }
    ov.style.position='fixed';
    ov.style.left=left+'px';
    ov.style.width=(pageRightEdge(rs.right)-left)+'px';
    ov.style.top=top+'px';ov.style.height=(bottom-top)+'px';
    pjfFit();
  }
  /* Fitted again whenever what it covers moves (the ribbon changing
     height, a shelf, Auto-hide, the tabs under the slide), not only as it
     opens: the ribbon changes height when the tab switches to File
     control, and a strip of the logbook would otherwise show above the
     page. */
  var fdpRO=null;
  function folderPageWatch(on){
    if(fdpRO){fdpRO.disconnect();fdpRO=null;}
    if(!on||typeof ResizeObserver!=='function') return;
    fdpRO=new ResizeObserver(function(){
      if($('#deck-folder')) folderPageFit();});
    ['#edit-tools','#deck-stage','.dc-film','#deck-sheets',
     '#proj-showbar'].forEach(
      function(sel){var e=$(sel);if(e) fdpRO.observe(e);});
  }
  /* Large icons stand in lines: the tile a key goes to from the one at
     `at`. Left and Right are the one before and the one after, Up and Down
     the nearest of the line above or below (a last line is often short),
     Home and End the first and the last. With none picked, the first.
     `boxes` is each tile's left and top, in their order; -1 for none that
     way. */
  function fdpGridNext(boxes,at,key){
    var last=boxes.length-1;
    if(at<0||key==='Home') return last<0?-1:0;
    if(key==='End') return last;
    if(key==='ArrowLeft') return at-1;
    if(key==='ArrowRight') return at<last?at+1:-1;
    var o=boxes[at],d=key==='ArrowDown'?1:-1,line=null,best=-1;
    for(var i=at+d;i>=0&&i<=last;i+=d){
      var b=boxes[i];
      if(Math.abs(b.t-o.t)<2) continue;
      if(line===null) line=b.t;
      else if(Math.abs(b.t-line)>=2) break;
      if(best<0||Math.abs(b.l-o.l)<Math.abs(boxes[best].l-o.l)) best=i;
    }
    return best;
  }
  /* ---- The keys of the picked row ----
     F2 renames it, Delete deletes it (or the ticked files; asked first),
     Enter opens it, Up, Down, Home and End pick another (Large icons: every
     arrow key), Left and Right shut and open a folder of the list, and
     Ctrl+Y or Ctrl+Shift+Z is Redo: wherever on the page the focus is,
     since a press on a row draws the list again and leaves the focus on
     none. True when the key was one of these. */
  /* the row `r` of the list picked and in view; `focus`: the keyboard goes
     with it */
  function fdpRowGo(r,focus){
    var ae=document.activeElement,to=r.tabIndex>=0?r:r.querySelector('.ct-go');
    if(focus&&to) to.focus({preventScroll:true});
    else if(ae&&ae.closest&&ae.closest('#deck-folder [data-key]')) ae.blur();
    fdpPicked(r.dataset.key);
    r.scrollIntoView({block:'nearest'});
  }
  function fdpRowKey(e){
    var t=e.target,k=e.key,nm=fdpName();
    if(!nm||fdpPick||fdpDrag||e.altKey) return false;
    if(t&&t.closest&&t.closest('input:not(.fdp-tick),textarea,select,'
      +'[contenteditable="true"],summary')) return false;
    if(e.ctrlKey||e.metaKey){
      if(k.toLowerCase()==='a'&&!e.shiftKey){
        fdpTickAll(true);fdpTicksShow(nm);return true;}
      if(k.toLowerCase()!==(e.shiftKey?'z':'y')
         ||folderUndoNext(folderRedos)<0) return false;
      fdpRedo();return true;
    }
    if(e.shiftKey) return false;
    /* Large icons, inside a folder: back up to the folder it is in */
    var icons=!!$('#deck-folder .fdp-icons');
    if(k==='Backspace'&&icons&&fdpIconAt.nm===nm&&fdpIconAt.dir){
      fdpIconGo(nm,projParent(fdpIconAt.dir),true);return true;}
    if(k==='Delete'&&fdpTicked().length){fdpTickDelete(nm);return true;}
    /* (a row's tick wears its key too) */
    var rows=$$('#deck-folder .fdp-files [data-key]:not(.fdp-tick)'
      ).filter(function(r){return r.offsetParent;}),
      at=-1,own=t&&t.closest&&t.closest('#deck-folder [data-key]');
    /* a row the Tab key stands on has the keys, not the one picked */
    var key=(own&&own.dataset.key)||pjtSel;
    rows.forEach(function(r,i){if(r.dataset.key===key) at=i;});
    if(icons&&/^(Arrow|Home$|End$)/.test(k)){
      /* (a button's or a tab's arrows are its own) */
      if(!own&&t&&t.closest&&t.closest('button,a,[role="tab"]')) return false;
      var q=rows[fdpGridNext(rows.map(function(x){
        return {l:x.offsetLeft,t:x.offsetTop};}),at,k)];
      if(q){
        q.focus({preventScroll:true});fdpPicked(q.dataset.key);
        q.scrollIntoView({block:'nearest'});
      }
      return true;
    }
    var btn=!!(t&&t.closest&&t.closest('button,a,[role="tab"]')),
      step=/^(Arrow(Down|Up)|Home|End)$/.test(k);
    if(at<0&&(!step||btn)) return false;
    if(step){
      /* (none picked yet: the first, or from the bottom the last) */
      var r=rows[k==='Home'?0:k==='End'?rows.length-1
        :at<0?(k==='ArrowDown'?0:rows.length-1)
        :at+(k==='ArrowDown'?1:-1)];
      if(!r) return at>=0;
      fdpRowGo(r,own||at<0);
      return true;
    }
    var id=key.slice(2),dir=key.indexOf('p:')===0;
    /* The list is a tree: Right opens a folder's row and Left shuts it,
       Left on any other row goes to the folder it is in, and Enter on a
       folder does what a click on it does. */
    if(!icons&&(/^Arrow(Left|Right)$/.test(k)?own||!btn
       :k==='Enter'&&dir&&!btn)){
      var open=rows[at].getAttribute('aria-expanded')==='true';
      if(dir&&(k==='Enter'||open===(k==='ArrowLeft'))){
        pjtShutSet(nm,id,open);pjtSel=key;
        folderPageDraw();
        $$('#deck-folder .fdp-files>[data-key]').forEach(function(x){
          if(x.dataset.key===key) fdpRowGo(x,own);});
      } else if(k==='ArrowLeft'){
        var up=at-1,d=+rows[at].dataset.depth||0;
        while(up>=0&&(+rows[up].dataset.depth||0)>=d) up--;
        if(up>=0) fdpRowGo(rows[up],own);
      }
      return true;
    }
    if(k==='F2'){projRename(nm,key);return true;}
    if(k==='Delete'){
      if(key.indexOf('d:')===0) projDeleteDeck(nm,id);
      else if(key.indexOf('f:')===0) projDeleteFile(nm,id);
      else if(key.indexOf('a:')===0) albDelete(nm,id);
      else if(key.indexOf('p:')===0) projDeleteDir(nm,id);
      else return false;
      return true;
    }
    /* Enter on a button is the button's */
    if(k==='Enter'&&!(t&&t.closest&&t.closest('button,a,[data-key]'))){
      if(dir) fdpIconGo(nm,id); else projTabShow(nm,key);
      return true;
    }
    return false;
  }
  function folderPageKey(e){
    var ov=$('#deck-folder');
    if(!ov) return;
    /* the editor gone from under it: nothing of it is on screen */
    if(deckEl.hidden){folderPageClose();return;}
    var ask=$('#ask-dlg');
    if(ask&&!ask.hidden) return;
    /* words typed in a box off the page (Search, the name in the title
       row) are that box's */
    if(e.target&&e.target.closest&&!ov.contains(e.target)
       &&e.target.closest('input,textarea,select,[contenteditable="true"]'))
      return;
    /* a menu open over the page (a row's More) takes its own
       keys, so Escape closes the menu and not the page */
    if(typeof overlayStack!=='undefined'&&overlayStack.length) return;
    if(sheetHolds(e)) return;
    /* a note being written, or the notes' own search, has its own keys */
    if(e.target&&e.target.closest&&e.target.closest('.jn-ed,.jn-q')) return;
    /* ...and so does a dialog over the page: typing in the Find box of its
       Open must not be taken here */
    if($('#bnd-pick')||(e.target&&e.target.closest&&e.target.closest(
      '.bnd-pick,.deck-dlg,.aa-dlg,[role="dialog"]'))) return;
    /* ...and the menu shut first, by its own handler, which said so */
    if(e.key==='Escape'&&e.defaultPrevented) return;
    /* the project's show: its page has keys of its own (57z2) */
    if(pjShowOn()){pjfKey(e);return;}
    /* F5 shows the project, as it plays a file, and never loads the page
       again from here */
    if(e.key==='F5'&&!e.ctrlKey&&!e.metaKey&&!e.altKey){
      e.preventDefault();e.stopPropagation();folderPresentHere();return;}
    if((e.ctrlKey||e.metaKey)&&!e.altKey&&!e.shiftKey
       &&(e.key||'').toLowerCase()==='f'&&typeof cmdFindWords==='function'){
      e.preventDefault();e.stopPropagation();cmdFindWords('');return;}
    /* Save and Print are the deck's handler's (55) */
    if(fileKey(e)) return;
    /* (a name being typed on the page keeps its keys) */
    if(!(e.target&&e.target.closest&&e.target.closest('input:not(.fdp-tick),'
      +'textarea,[contenteditable="true"]'))&&openKey(e)) return;
    if(e.key!=='Escape'&&fdpRowKey(e)){
      e.preventDefault();e.stopPropagation();return;}
    if(e.key==='Escape'){
      e.preventDefault();e.stopPropagation();
      if(fdpDrag){fdpDragEnd();return;}
      if(fdpPick){fdpPick=null;folderPageDraw();return;}
      if(fdpTicked().length){
        fdpTickAll(false);fdpTicksShow(fdpName());return;}
      /* (with nothing here to leave, Escape is a running guide's: 67) */
      if(fdpHolds()){if(typeof gdStop==='function') gdStop();return;}
      folderPageClose();
    } else if(!ov.contains(e.target)
              &&!(e.target.closest&&e.target.closest('#fsh-dlg'))){
      e.stopPropagation();
      /* Ctrl+V pastes into the project (fdpPaste) wherever the focus is,
         so no default may be refused or no paste event comes */
      var kv=(e.key||'').toLowerCase();
      if((e.ctrlKey||e.metaKey)&&!e.altKey&&kv==='v') return;
      if(e.key!=='Tab') e.preventDefault();
      /* Ctrl+Z with the focus off the page (a menu just closed) */
      var k=(e.key||'').toLowerCase();
      if((e.ctrlKey||e.metaKey)&&!e.altKey&&!e.shiftKey&&k==='z'
         &&folderUndoNext(folderUndos)>=0) fdpUndo();
    }
  }
  /* File control is a place of its own, left by opening a file. Escape
     goes back to the file it was opened over; standing in for "no file
     open" it stays up, since nothing is behind it. */
  function fdpHolds(){
    return typeof projPageKey!=='undefined'&&projPageKey==='empty'
      &&!deckEl.hidden;
  }
  /* the folder the page shows: the one whose file is on screen, or one
     opened with none of its files in this browser (folderPageAlone) */
  var fdpFor='',fdpTabWas='';
  /* how far down each project's list was left, for when it comes back */
  var fdpLeft={};
  /* File control up over a file, or over a page of the project's, comes
     back over it after a reload: the project is noted for the visit while
     File control is up, and read once, by what the address opens first (55
     deckOpen; folderPageNow for a page). */
  var FDP_UP_KEY='sempres-files:'+SCOPE;
  var fdpWas=/^#\/pres\//.test(location.hash)?ssGet(FDP_UP_KEY)||'':'';
  function fdpBackSoon(name){
    if(!fdpWas) return;
    setTimeout(function(){
      if(!fdpWas||deckEl.hidden||deckEl.classList.contains('pj-veil'))
        return;
      var nm=fdpWas;fdpWas='';
      if(mode==='edit'&&pres.name===name&&binderOn()===nm) folderPage();
    },0);
  }
  function fdpName(){return binderOn()||fdpFor;}
  function folderPage(nmFor){
    var nm=(typeof nmFor==='string'&&nmFor)||binderOn();
    if(!nm||!pres) return;
    if($('#deck-folder')) return;
    if(typeof jnShut==='function') jnShut();
    /* a file of several presentations, a file for each (folderOneEach) */
    folderOneEach(nm);
    fdpFor=nm;
    ssSet(FDP_UP_KEY,nm);
    if(typeof partsClose==='function') partsClose();
    overviewClose();
    var ov=document.createElement('div');
    ov.className='deck-parts deck-folder';ov.id='deck-folder';
    ov.setAttribute('role','region');
    ov.setAttribute('aria-label','File control');
    var col=document.createElement('div');col.className='ct-col fdp-col';
    col.id='fdp-col';
    ov.appendChild(col);
    deckEl.appendChild(ov);
    fdpPeekWatch(ov);
    folderPageFit();
    /* the ribbon's editing tabs rest while it is up; File control (the
       folder's own buttons), Present (all the files, the custom shows)
       and File are the folder's */
    deckEl.classList.add('fdp-open');
    projUpSync();
    folderDoorsSync();
    /* switch to the File control tab while the page is up, and back to the
       previous tab when it goes */
    fdpTabWas='';
    if(typeof activeTab==='function'&&typeof setTab==='function'
       &&!fdpTab(activeTab())){
      fdpTabWas=activeTab();setTab('folder',true);}
    /* the ribbon just changed tab, and with it its height */
    folderPageFit();
    folderPageWatch(true);
    var ft=$('#film-contents');
    if(ft) ft.setAttribute('aria-pressed','true');
    var st=$('#sht-contents');
    if(st) st.setAttribute('aria-pressed','true');
    ov.addEventListener('keydown',function(e){
      keysHeld(e,true);
      /* a move between files is undone here, both files at once */
      var k=(e.key||'').toLowerCase();
      if((e.ctrlKey||e.metaKey)&&!e.altKey&&!e.shiftKey&&k==='z'
         &&!(e.target.closest&&e.target.closest('input,select,textarea'))
         &&folderUndoNext(folderUndos)>=0){
        e.preventDefault();fdpUndo();return;
      }
      if(fdpPick&&!(e.target.closest&&e.target.closest('input,select,textarea'))){
        if(e.key==='Delete'||e.key==='Backspace'){e.preventDefault();}
      }
    });
    /* a press on a row leaves the focus on the page, not on the button
       pressed before it, which Enter would press again */
    ov.addEventListener('click',function(e){
      var c=$('#fdp-col'),a=document.activeElement;
      if(c&&a&&!ov.contains(a)&&e.target.closest
         &&e.target.closest('[data-key]')) c.focus({preventScroll:true});
    });
    folderPageDraw();
    if(fdpLeft[nm]) ov.scrollTop=fdpLeft[nm];
    ov.addEventListener('scroll',function(){
      if(fdpFor&&!pjShowOn()) fdpLeft[fdpFor]=ov.scrollTop;},{passive:true});
    updateUndoBtns();
    document.addEventListener('keydown',folderPageKey,true);
    document.addEventListener('paste',fdpPaste,true);
    window.addEventListener('resize',folderPageFit);
    /* the keys start on the page, with no focus ring drawn round a name */
    col.tabIndex=-1;
    try{col.focus({preventScroll:true});}catch(err){}
  }
  /* ---- Pictures into a folder ----
     Ctrl+V on File control puts what was copied (a screenshot, a picture,
     or files copied in Explorer) into the selected folder: a folder's row,
     or the folder of the selected file. With nothing chosen, pictures go
     to the project's images folder. It never reaches the file hidden
     under the page. Files from this computer are added with the ribbon's
     Add files, into the selected folder, and with Add files on a folder's
     right-click. */
  function fdpClipFiles(dt){
    var out=[];
    if(!dt) return out;
    if(dt.files&&dt.files.length) out=[].slice.call(dt.files);
    else [].forEach.call(dt.items||[],function(it){
      if(it.kind!=='file') return;
      var f=it.getAsFile&&it.getAsFile();
      if(f) out.push(f);
    });
    return out;
  }
  /* the project's pictures folder as it is spelt there ("Images" or
     "images"), else images/ */
  function fdpImagesDir(nm){
    var b=projRec(nm),hit='';
    ((b&&b.dirs)||[]).forEach(function(d){
      if(!hit&&/^images$/i.test(d)) hit=d;});
    return hit||'images';
  }
  function fdpPasteDir(nm,files){
    var d=pjtSel?pjtHereDir():'';
    if(d) return d;
    var pics=files.every(function(f){return /^image\//i.test(f.type||'');});
    return pics?fdpImagesDir(nm):'';
  }
  function fdpPaste(e){
    var ov=$('#deck-folder');
    if(!ov||deckEl.hidden) return;
    var t=e.target;
    if(t&&t.closest&&t.closest('input,textarea,[contenteditable="true"],'
      +'.deck-dlg,.aa-dlg,.bnd-pick,#ask-dlg')||keySheet()) return;
    var nm=fdpName();
    if(!nm||!projRec(nm)) return;
    /* the page's, whatever it holds: the slide under it is not pasted on */
    e.preventDefault();e.stopPropagation();
    /* (nor into a project being shown) */
    if(pjShowOn()) return;
    var files=fdpClipFiles(e.clipboardData);
    if(!files.length){
      toast('Nothing to paste. Copy a picture or file first',6000);
      return;
    }
    fdpAddFiles(nm,fdpPasteDir(nm,files),files,true);
  }
  /* files into folder `dir` of project `nm`, said where they went */
  function fdpAddFiles(nm,dir,files,pasted){
    var items=files.map(function(f){
      var n=(typeof pasteNameOf==='function'&&pasteNameOf(f))
        ||(/^image\//i.test(f.type||'')&&typeof projPasteName==='function'
          ?projPasteName(f):'')||f.name;
      if(n&&n!==f.name){
        try{f=new File([f],n,{type:f.type,lastModified:f.lastModified||Date.now()});}
        catch(err){}
      }
      return {file:f};
    });
    return projUploadMany(nm,dir,items,{paste:!!pasted}).then(function(keys){
      keys=(keys||[]).filter(function(k){return k.indexOf('f:')===0;});
      if(keys.length!==1) return keys;
      var f=projFile(nm,keys[0].slice(2));
      if(!f) return keys;
      var msg=(pasted?'Pasted ':'Added ')+'“'+String(f.path).split('/').pop()
        +'” into '+(dir?'“'+dir+'”':'the project');
      if(typeof toastActs==='function')
        toastActs(msg,[['Open',function(){projTabShow(nm,keys[0]);}]],6000);
      else toast(msg);
      return keys;
    });
  }
  function fdpBtn(icon,label,title,fn,cls){
    var b=document.createElement('button');
    b.type='button';b.className='dbtn prt-b'+(cls?' '+cls:'');
    b.innerHTML=bic(icon)+' ';
    b.appendChild(document.createTextNode(label));
    b.title=title;
    b.addEventListener('click',function(e){e.stopPropagation();fn(b);});
    return b;
  }
  function fdpEl(tag,cls,words){
    var e=document.createElement(tag);
    if(cls) e.className=cls;
    if(words!=null) e.textContent=words;
    return e;
  }
  function fdpKindWord(k){
    return k==='logbook'?'logbook':k==='starboard'?'starboard'
      :k==='notes'?'notes page':'presentation';
  }
  /* the Kind column's word */
  function fdpKindName(k){
    if(k==='notes') return 'Notes';
    var w=fdpKindWord(k);
    return w.charAt(0).toUpperCase()+w.slice(1);
  }
  /* A file kept outside the project says so, and its button copies it in:
     everything in it, asked first, and never back again. The words are the
     Open picker's: Copy into project. */
  function fdpLinkedChip(nm,m){
    var c=fdpEl('span','fdp-linked');
    var ic=fdpEl('span','fdp-linked-ic');ic.innerHTML=bic('link');
    c.appendChild(ic);
    c.appendChild(fdpEl('span','fdp-linked-w','Outside this project'));
    c.title='This file is kept outside the project. '
      +'Changes to it show here';
    var x=document.createElement('button');x.type='button';
    x.className='fdp-linked-x';x.innerHTML=bic('copy')+' Copy into project';
    x.title='Copy “'+binderShort(nm,m)+'” into the project';
    x.setAttribute('aria-label',x.title);
    x.addEventListener('click',function(e){
      e.stopPropagation();folderCopyIn(nm,[m.deck]);});
    c.appendChild(x);
    return c;
  }
  /* linked files copied into the folder, after the warning */
  function folderCopyIn(nm,decks){
    var b=binderRec(nm);
    if(!b) return;
    var todo=decks.filter(function(dk){
      return b.members.some(function(x){
        return x.deck===dk&&!x.own&&!folderIsOne(dk)
          &&binderMemberHere(dk);});});
    if(!todo.length){
      fdpSay='Every file is in the project already';
      folderPageDraw();return;
    }
    var one=todo.length===1;
    var names=todo.map(function(dk){
      return '“'+binderShort(nm,{deck:dk})+'”';}).join(', ');
    askYes({title:one?'Copy '+names+' into the project?'
      :'Copy '+todo.length+' files into the project?',
      what:'All of the content of '+names+' will be copied into the project '
        +'“'+nm+'”. Later changes to the '
        +(one?'original':'originals')+' will not show here. '
        +'This cannot be undone.',
      ok:one?'Copy into project':'Copy '+todo.length+' into project',
      cancel:'Cancel'},function(y){
      if(y!==true) return;
      todo.forEach(function(dk){binderOwnIt(nm,dk);});
      fdpSay=(one?names+' is':todo.length+' files are')+' in the project '
        +'now';
      folderPageDraw();
    });
  }
  function fdpCountWords(b){
    var n={presentation:0,logbook:0,starboard:0,'notes page':0},linked=0,
      slides=0,miss=0;
    var pages=0,notes=0;
    var fold=0;
    b.members.forEach(function(m){
      var d=folderDeck(m.deck);
      if(!d){miss++;return;}
      if(isBinderPres(d)){fold++;return;}
      n[fdpKindWord(presKind(d)||'')]++;
      if(!m.own) linked++;
      if(isLogbook(d)) pages+=(d.slides||[]).length;
      else if(presKind(d)==='notes') notes+=jnPick(d.cards,{view:'notes'}).length;
      else if(!isStarboard(d)) slides+=(d.slides||[]).length;
    });
    var bits=[b.members.length+' document'+(b.members.length===1?'':'s')];
    ['presentation','logbook','starboard','notes page'].forEach(function(k){
      if(n[k]) bits.push(n[k]+' '+k+(n[k]===1?'':'s'));});
    if(fold) bits.push(fold+' project'+(fold===1?'':'s'));
    if(linked) bits.push(linked+' outside the project');
    if(slides) bits.push(slides+' slide'+(slides===1?'':'s'));
    if(pages) bits.push(pages+' page'+(pages===1?'':'s'));
    if(notes) bits.push(notes+' note'+(notes===1?'':'s'));
    if(miss) bits.push(miss+' not in this browser');
    /* the project's pictures and references count too */
    var other=(b.files||[]).length;
    if(other) bits.push(other+' other file'+(other===1?'':'s'));
    return bits.join(', ');
  }
  function folderPageDraw(){
    fdpPeekHide();
    folderShowsDraw();
    var col=$('#fdp-col'),nm=fdpName();
    if(!col) return;
    fdpFor=nm||fdpFor;
    if(!nm){folderPageClose();return;}
    var b=binderRec(nm);
    if(!b){folderPageClose();return;}
    /* Present comes with the first file it can show, and goes with the
       last */
    folderDoorsSync();
    /* the project's show has a page of its own for people (57z2) */
    if(pjShowOn()){pjfDraw(col,nm,b);return;}
    pjfOff($('#deck-folder'));
    if(fdpTicksFor!==nm){fdpTicks={};fdpTicksFor=nm;}
    var ticking=!!projRec(nm);
    var keepScroll=($('#deck-folder')||{}).scrollTop||0;
    col.innerHTML='';
    /* the head: as the repository's page has it */
    var head=fdpEl('div','fdp-head');
    var ic=fdpEl('span','fdp-ic');ic.innerHTML=bic('folder');head.appendChild(ic);
    var tt=fdpEl('div','fdp-tt');
    var h=fdpEl('h2','fdp-name',b.name);
    /* where it is saved, shown on hover; the ribbon's Save into folder
       changes it */
    var disk=folderDiskName(nm);
    var kept=disk?'Saved in '+disk:'Kept in this browser, not in a folder';
    h.title=fdpCountWords(b)+'\n'+kept+'\nDouble-click to rename';
    ic.title=kept;
    function renameProject(){
      askText({title:'Rename the project',value:b.name,ok:'Rename',
        check:renameCheck(b.name)},
        function(v){
          v=(v==null)?'':String(v).trim();
          if(!v||v===b.name) return;
          var why=renamePresByName(b.name,v);
          if(typeof why==='string') toast(why,6000);
          folderPageDraw();
        });
    }
    h.addEventListener('dblclick',renameProject);
    tt.appendChild(h);
    /* the folder this folder is in, to go up to */
    var ups=folderOf(nm);
    if(ups.length){
      var up=document.createElement('button');up.type='button';
      up.className='fdp-up';
      up.innerHTML=bic('back')+' ';
      up.appendChild(document.createTextNode('In the project “'+ups[0]+'”'));
      up.title='Open the project “'+ups[0]+'”';
      up.addEventListener('click',function(){
        folderPageClose();folderOpenNamed(ups[0],'');});
      tt.insertBefore(up,h);
    }
    head.appendChild(tt);
    head.appendChild(fdpEl('span','deck-spring'));
    /* short paragraphs, one job each (a blank line parts them) */
    head.appendChild(qBtn('File control lists every file in the project.'
      +' Point at a file to preview it, and double-click to open it.'
      +' Large icons show one folder at a time: double-click a folder to '
      +'open it, and press a name over the files to go back.'
      +'\n\nTick several (or Ctrl+click) to open, move or delete them '
      +'together. Drag a file or folder onto a folder to move it. Ctrl+V '
      +'pastes files into the selected folder. Ctrl+F finds one by name.'
      +'\n\nOutside this project: the file is kept among your files. Copy '
      +'linked files keeps a copy in the project.'
      +'\n\nPin below, on the preview, keeps it under the files, for the '
      +'files picked. There, drag slides onto another file to move them; '
      +'hold Ctrl as you let go to copy them.','File control'));
    /* no back-to-file button: Esc, the file's tab and the File control
       button do that */
    col.appendChild(head);
    /* what was said a moment ago stays, when the page is only drawn again
       after the change it is about */
    if(fdpSay) fdpSaid={say:fdpSay,undo:fdpSayUndo,at:Date.now(),of:nm};
    else if(fdpSaid.of===nm&&Date.now()-fdpSaid.at<1000){
      fdpSay=fdpSaid.say;fdpSayUndo=fdpSaid.undo;}
    var say=fdpEl('div','prt-say',fdpSay);
    say.id='fdp-say';say.hidden=!fdpSay;say.setAttribute('role','status');
    if(fdpSay&&fdpSayUndo&&folderUndos.length){
      var ub=fdpBtn('undo','Undo','Put the slides back (Ctrl+Z)',fdpUndo);
      ub.classList.add('fdp-undo');say.appendChild(ub);
    }
    fdpSayUndo=false;
    col.appendChild(say);
    fdpSay='';
    /* files missing here: the folder on disk brings them */
    var miss=b.members.filter(function(m){return !binderMemberHere(m.deck);});
    if(miss.length){
      var mb=fdpEl('div','fdp-miss');
      mb.appendChild(fdpEl('span','',miss.length+' file'
        +(miss.length===1?' is':'s are')+' not in this browser yet: '
        +miss.map(function(m){return '“'+binderShort(nm,m)+'”';}).join(', ')));
      if(window.showDirectoryPicker) mb.appendChild(fdpBtn('open',
        'Open the folder…','Choose the folder '+folderSafe(nm)+'.junoview',folderOpenDisk));
      col.appendChild(mb);
    }
    /* New, Open, Bring all in, Join and Save belong to the File control
       tab, and the custom shows to the Present tab. */

    /* How the files are shown: List or Large icons, and in the list Show
       details (size, storage and editing). Both are remembered (fdpPref). */
    var view=fdpPref('view')==='icons'?'icons':'list';
    var det=view==='list'&&fdpPref('details')==='1';
    var ovw=$('#deck-folder');
    if(ovw){ovw.classList.toggle('fdp-detailed',det);
      ovw.classList.toggle('fdp-icon-view',view==='icons');}
    /* an empty project has nothing to show, preview or arrange */
    var none=!b.members.length&&!(b.files||[]).length
      &&!(b.albums||[]).length&&!(b.dirs||[]).length;
    if(!none) col.appendChild(fdpViewBar(view,det));
    function foot(){
      fdpPvDraw();
      if(ovw) ovw.scrollTop=keepScroll;
    }
    if(none){
      col.appendChild(fdpEl('p','fdp-none fdp-empty','This project is empty. '
        +'Make a file, or press Add files.'));
      foot();
      return;
    }
    if(view==='icons'){
      col.appendChild(fdpIcons(nm,b));
      fdpTicksSay(nm);
      foot();
      return;
    }
    /* Keep the folder hierarchy and file details in one view. */
    var cols=fdpEl('div','ct-cols fdp-cols');
    col.appendChild(cols);
    var files=fdpFiles(nm,b), byDeck={};
    Array.from(files.children).forEach(function(row){
      if(row.dataset.deck) byDeck[row.dataset.deck]=row;
    });
    var treeRows=pjtRows(nm,true);
    /* the project's files by id, from the record already read, so each
       file's row does not read the whole record again */
    var fileById=Object.create(null);
    (b.files||[]).forEach(function(f){fileById[f.id]=f;});
    if(treeRows.length){
      var empty=files.querySelector('.fdp-none');if(empty) empty.remove();
    }
    treeRows.forEach(function(item){
      if(item.k==='deck'){
        var row=byDeck[item.deck];
        if(row){
          var name=row.querySelector('.ct-c-name');
          if(name){
            name.style.paddingLeft=(FDP_TICK+FDP_CHEV+item.depth*FDP_STEP)+'px';
            if(ticking&&!row.classList.contains('fdp-sub'))
              name.appendChild(fdpTick(nm,item.key,item.name));
          }
          if(item.depth) row.style.setProperty('--fdp-depth',item.depth);
          row.dataset.key=item.key;
          row.dataset.depth=item.depth||0;row.dataset.nm=item.name||'';
          /* the one picked (a file just made is) stays picked when drawn
             again */
          if(pjtSel===item.key) row.classList.add('is-sel');
          row.dataset.folder=(b.members.find(function(m){return m.deck===item.deck;})||{}).loc||'';
          row.addEventListener('contextmenu',function(e){
            e.preventDefault();fdpPicked(item.key);pjtMenu(row,e);});
          files.appendChild(row);
        }
        return;
      }
      var row=pjtRow(item);row.tabIndex=0;
      if(item.k!=='dir') row.removeAttribute('title');
      row.dataset.key=item.key;
      row.dataset.depth=item.depth||0;row.dataset.nm=item.name||'';
      row.style.paddingLeft=(FDP_TICK+item.depth*FDP_STEP)+'px';
      if(item.depth) row.style.setProperty('--fdp-depth',item.depth);
      if(item.k==='album'){
        var am=fdpEl('span','fdp-tree-main');
        while(row.firstChild) am.appendChild(row.firstChild);
        var an=am.querySelector('.rp-n');if(an) an.remove();
        am.style.paddingLeft=(FDP_TICK+item.depth*FDP_STEP)+'px';
        row.style.paddingLeft='0';
        row.classList.add('fdp-tree-file');row.appendChild(am);
        row.appendChild(fdpOpenCell(nm,item.key,item.name));
        row.appendChild(ctCell('ct-c-kind','Photo album'));
        row.appendChild(ctCell('ct-c-n',item.n+' picture'
          +(item.n===1?'':'s')));
        ['ct-c-sz','ct-c-where','ct-c-opt'].forEach(function(c){
          row.appendChild(ctCell(c,''));});
        row.lastChild.appendChild(fdpOptBtn(row,item.key,item.name));
      }
      if(item.k==='file'){
        var main=fdpEl('span','fdp-tree-main');
        while(row.firstChild) main.appendChild(row.firstChild);
        main.style.paddingLeft=(FDP_TICK+item.depth*FDP_STEP)+'px';
        if(ticking) main.appendChild(fdpTick(nm,item.key,item.name));
        row.style.paddingLeft='0';
        row.classList.add('fdp-tree-file');row.appendChild(main);
        row.appendChild(fdpOpenCell(nm,item.key,item.name));
        row.appendChild(ctCell('ct-c-kind',item.kind==='image'?'Image'
          :item.kind==='bib'?'References':kitIsFile(item)?'Brand kit'
            :tplIsFile(item)?'Template':fdpFileKind(item.name)));
        /* its size, and where it was taken from */
        var pf=fileById[item.id]||{};
        row.appendChild(ctCell('ct-c-n',''));
        row.appendChild(ctCell('ct-c-sz',pf.size!=null?projSizeWords(pf.size):''));
        var wc=ctCell('ct-c-where','');
        wc.classList.add('fdp-src');
        /* where it was taken from, when its own name does not say it, and
           what has happened to that since */
        var fnb=pf.from&&pf.from.k==='nb',
          fnm=pf.from&&!fnb&&(pf.from.name||item.name);
        wc.appendChild(fnb||(fnm&&fnm!==item.name)
          ?fdpEl('span','fdp-src-w',fnb
            ?'From the notebook “'+(pf.from.nbtitle||splitRef(pf.from.ref)[0])+'”'
            :'From '+fnm)
          :fdpEl('span','fdp-copied','In this project'));
        if(pf.from){
          var bd=projSrcBadge(item.id);
          if(bd) wc.appendChild(bd);
          wc.title='From '+projSrcWhat(pf);
        }
        row.appendChild(wc);
        var foc=ctCell('ct-c-opt','');
        foc.appendChild(fdpOptBtn(row,item.key,item.name));
        row.appendChild(foc);
      }
      if(item.k!=='gen') row.addEventListener('pointerdown',function(e){
        if(e.button===0&&!e.target.closest('button'))
          fdpDragStart(e,{key:item.key},item.name);});
      function open(){
        if(item.k==='dir'){
          pjtShutSet(nm,item.path,!item.shut);folderPageDraw();
        } else if(!item.missing){
          /* the word a double-click picked would stay lit on the page
             opened in its place */
          try{window.getSelection().removeAllRanges();}catch(x){}
          projTabShow(nm,item.key);
        }
      }
      row.addEventListener('click',function(e){
        if(e.target.closest('input,button')||fdpTickClick(nm,item.key,e)) return;
        if(item.k==='dir'){pjtSel=item.key;open();}
        else fdpPicked(item.key);
      });
      row.addEventListener('dblclick',function(e){
        if(item.k!=='dir'&&!fdpTickKeys(e)) open();});
      row.addEventListener('keydown',function(e){
        if(e.target!==row) return;       /* (its tick's keys are the tick's) */
        if(e.key==='Enter'||e.key===' '){e.preventDefault();open();}
        else if(e.key==='F2'&&item.k!=='gen'){
          e.preventDefault();projRename(nm,item.key);}
      });
      row.addEventListener('contextmenu',function(e){
        e.preventDefault();fdpPicked(item.key);pjtMenu(row,e);});
      files.appendChild(row);
      if(item.k==='dir'&&!item.shut&&!item.n){
        var drop=fdpEl('div','pjt-dropzone','Empty. Drop files here');
        drop.dataset.path=item.path;files.appendChild(drop);
      }
    });
    /* A closed folder must also hide its existing detail rows. */
    Object.keys(byDeck).forEach(function(deck){
      if(!treeRows.some(function(it){return it.k==='deck'&&it.deck===deck;}))
        byDeck[deck].remove();
    });
    fdpSortRows(files);
    /* All images, once the project has a picture to show there */
    if(projImageRows(nm,true).length) files.appendChild(fdpImagesRow(nm));
    /* Delete, with files ticked, deletes the ticked files (asked first) */
    files.addEventListener('keydown',function(e){
      if(e.key!=='Delete'||!fdpTicked().length) return;
      if(e.target.closest&&e.target.closest('input:not(.fdp-tick),textarea')) return;
      e.preventDefault();e.stopPropagation();fdpTickDelete(nm);
    });
    col.appendChild(files);
    fdpColsDraw(cols,nm);
    if(typeof projSrcCheckAll==='function') projSrcCheckAll(nm);
    foot();
  }
  /* ---- Sorting ----
     A click on File, Kind, Contents or Size sorts the list by it, a
     second click the other way, a third back to the project's own order.
     Folders come first and keep their files in them; each folder's files
     are sorted among themselves. Kept as the list's other choices are
     (fdpPref). */
  function fdpSortNow(){
    var m=/^(name|kind|n|sz)([+-])$/.exec(fdpPref('sort'));
    return m?{by:m[1],dir:m[2]==='-'?-1:1}:{by:'',dir:1};
  }
  function fdpSortKey(row,by){
    if(by==='name') return String(row.dataset.nm||'').toLowerCase();
    var c=row.querySelector('.ct-c-'+by),t=c?String(c.textContent||'').trim():'';
    if(by==='n'){
      var m=/[\d,.]+/.exec(t);
      return m?parseFloat(m[0].replace(/,/g,'')):-1;
    }
    if(by==='sz'){
      var z=/([\d.]+)\s*(bytes?|B|KB|kB|MB|GB)\b/i.exec(t);
      if(!z) return -1;
      var u=z[2].charAt(0).toUpperCase();
      return parseFloat(z[1])*(u==='G'?1e9:u==='M'?1e6:u==='K'?1e3:1);
    }
    return t.toLowerCase();
  }
  function fdpSortRows(files){
    var at=fdpSortNow(),by=at.by;
    if(!by) return;
    var root={kids:[]},stack=[{d:-1,u:root}],last=null,lead=[];
    [].slice.call(files.children).forEach(function(n){
      if(n.dataset&&n.dataset.key&&n.dataset.depth!=null){
        var d=+n.dataset.depth,u={el:n,tail:[],kids:[],
          dir:n.classList.contains('pjt-dir')};
        while(stack.length>1&&stack[stack.length-1].d>=d) stack.pop();
        stack[stack.length-1].u.kids.push(u);
        stack.push({d:d,u:u});last=u;
      } else if(last) last.tail.push(n);
      else lead.push(n);
    });
    function cmp(a,b){
      if(a.dir!==b.dir) return a.dir?-1:1;
      var ka=fdpSortKey(a.el,by),kb=fdpSortKey(b.el,by);
      var r=(typeof ka==='number')?ka-kb
        :nameCmp(ka,kb);
      if(!r&&by!=='name') r=nameCmp(fdpSortKey(a.el,'name'),
        fdpSortKey(b.el,'name'));
      return r*at.dir;
    }
    function put(u){
      files.appendChild(u.el);
      u.tail.forEach(function(t){files.appendChild(t);});
      u.kids.sort(cmp).forEach(put);
    }
    lead.forEach(function(t){files.appendChild(t);});
    root.kids.sort(cmp).forEach(put);
  }
  function fdpSortBtn(label,by){
    var b=document.createElement('button');b.type='button';b.className='fdp-sort';
    var at=fdpSortNow(),on=at.by===by,w=label.toLowerCase();
    b.textContent=label;
    if(on) b.appendChild(fdpEl('span','fdp-sort-dir',
      at.dir>0?'\u25B2':'\u25BC'));
    b.title=!on?'Sort by '+w
      :at.dir>0?'Sort the other way':'Back to the project’s own order';
    b.setAttribute('aria-pressed',String(on));
    b.addEventListener('click',function(){
      fdpPrefSet('sort',!on?by+'+':at.dir>0?by+'-':'');
      folderPageDraw();
      var nb=$('#deck-folder .fdp-cols .fdp-sort[data-by="'+by+'"]');
      if(nb) nb.focus({preventScroll:true});
    });
    b.dataset.by=by;
    return b;
  }
  /* ---- Ticks ----
     A box down the side of each file of a project: the files ticked open
     together, or are deleted together, from the bar that takes the column
     heads' place while any is ticked. */
  /* the list's left edge: the ticks, then a folder's arrow, then one step
     in for each folder a row is in */
  var FDP_TICK=34,FDP_CHEV=20,FDP_STEP=26;
  var fdpTicks={},fdpTicksFor='';
  function fdpTick(nm,key,name){
    var t=document.createElement('input');
    t.type='checkbox';t.className='fdp-tick';t.dataset.key=key;
    t.checked=!!fdpTicks[key];
    t.setAttribute('aria-label','Select “'+name+'”');
    t.title='Select “'+name+'”';
    t.addEventListener('pointerdown',function(e){e.stopPropagation();});
    var run=false;
    t.addEventListener('click',function(e){
      e.stopPropagation();run=e.shiftKey;});
    t.addEventListener('dblclick',function(e){e.stopPropagation();});
    /* with Shift, every box from the last one pressed takes its state */
    t.addEventListener('change',function(){
      var keys=fdpTickList();
      fdpTicksPut(fdpTicksRun(keys,fdpTicks,run?keys.indexOf(fdpTickLast):-1,
        keys.indexOf(key),t.checked));
      fdpTickLast=key;
      if(run) try{window.getSelection().removeAllRanges();}catch(x){}
      run=false;
      fdpTicksShow(nm);
    });
    return t;
  }
  var fdpTickLast=null;
  /* the files that can be ticked, in the order the list shows them */
  function fdpTickList(){
    return $$('#deck-folder .fdp-files .fdp-tick').map(function(t){
      return t.dataset.key;});
  }
  function fdpTicksPut(ticks){
    fdpTicks=ticks;
    $$('#deck-folder .fdp-files .fdp-tick').forEach(function(t){
      t.checked=!!ticks[t.dataset.key];});
  }
  /* the ticks with those from `from` (-1 none) to `at` all `on`. Pure. */
  function fdpTicksRun(keys,ticks,from,at,on){
    var out={},k;
    for(k in ticks) out[k]=1;
    if(at<0) return out;
    if(from<0) from=at;
    for(k=Math.min(from,at);k<=Math.max(from,at);k++){
      if(on) out[keys[k]]=1; else delete out[keys[k]];}
    return out;
  }
  /* what says which are ticked: the bar over the list (Large icons has
     none) and the ribbon's group */
  function fdpTicksSay(nm){
    var c=$('#deck-folder .fdp-cols'),ov=$('#deck-folder');
    if(c){fdpColsDraw(c,nm);return;}
    if(ov) ov.classList.toggle('fdp-ticking',fdpTicked().length>0);
    fdpSelSync();
  }
  /* ...after a change of them, with the preview */
  function fdpTicksShow(nm){fdpTicksSay(nm);fdpPvDraw();}
  function fdpTickKeys(e){return e.ctrlKey||e.metaKey||e.shiftKey;}
  /* Ctrl+click adds a file to the ticked ones or takes it out, Shift+click
     ticks every file from the one picked to it. The first of them takes the
     file already picked with it, as a list of files does. True when it was
     such a click. */
  function fdpTickClick(nm,key,e){
    if(!fdpTickKeys(e)) return false;
    var keys=fdpTickList();
    fdpTicksPut(fdpTicksNext(keys,fdpTicks,keys.indexOf(pjtSel),
      keys.indexOf(key),e.shiftKey));
    if(e.shiftKey) try{window.getSelection().removeAllRanges();}catch(x){}
    else if(keys.indexOf(key)>=0) fdpPicked(key);
    fdpTicksShow(nm);
    return true;
  }
  /* the ticks after it: `keys` the files in order, `from` the place of the
     one picked and `at` of the one clicked (-1 none). Pure. */
  function fdpTicksNext(keys,ticks,from,at,run){
    var out={},k;
    if(at<0) return ticks;
    if(run&&from>=0){
      for(k=Math.min(from,at);k<=Math.max(from,at);k++) out[keys[k]]=1;
      return out;
    }
    for(k in ticks) out[k]=1;
    if(from>=0&&from!==at&&!Object.keys(out).length) out[keys[from]]=1;
    if(out[keys[at]]) delete out[keys[at]]; else out[keys[at]]=1;
    return out;
  }
  /* the keys ticked, in the order the list shows them */
  function fdpTicked(){
    return $$('#deck-folder .fdp-files .fdp-tick').filter(function(t){
      return t.checked;}).map(function(t){return t.dataset.key;});
  }
  /* the ids of the ticked files that are pictures */
  function fdpTickedPics(nm){
    return fdpTicked().filter(function(k){
      var f=k.indexOf('f:')===0&&projFile(nm,k.slice(2));
      return f&&projKindOf(f)==='image';
    }).map(function(k){return k.slice(2);});
  }
  function fdpTickCopy(nm){projPicsCopy(nm,fdpTickedPics(nm));}
  function fdpTickAll(on){
    $$('#deck-folder .fdp-files .fdp-tick').forEach(function(t){
      t.checked=on;
      if(on) fdpTicks[t.dataset.key]=1; else delete fdpTicks[t.dataset.key];
    });
  }
  function fdpColsDraw(cols,nm){
    cols.textContent='';
    var ticks=$$('#deck-folder .fdp-files .fdp-tick'),keys=fdpTicked();
    var ov=$('#deck-folder');
    if(ov) ov.classList.toggle('fdp-ticking',keys.length>0);
    cols.classList.toggle('fdp-tickbar',keys.length>0);
    fdpSelSync();
    var name=fdpEl('span','ct-c-name');
    if(ticks.length){
      var all=document.createElement('input');all.type='checkbox';
      all.className='fdp-tick fdp-tick-all';
      all.checked=keys.length===ticks.length;
      all.indeterminate=keys.length>0&&keys.length<ticks.length;
      all.setAttribute('aria-label',all.checked?'Select none':'Select every file');
      all.title=all.getAttribute('aria-label');
      all.addEventListener('change',function(){
        fdpTickAll(all.checked);
        fdpColsDraw(cols,nm);fdpPvDraw();
      });
      name.appendChild(all);
    }
    if(!keys.length){
      name.appendChild(fdpSortBtn('File','name'));
      cols.appendChild(name);
      var SORTS={Kind:'kind',Contents:'n',Size:'sz'};
      ['','Kind','Contents','Size','Storage & editing','Actions']
        .forEach(function(w,i){
        var hc=fdpEl('span',['fdp-open-cell','ct-c-kind',
          'ct-c-n','ct-c-sz','ct-c-where','ct-c-opt'][i],
          SORTS[w]?'':w);
        if(SORTS[w]) hc.appendChild(fdpSortBtn(w,SORTS[w]));
        cols.appendChild(hc);});
      return;
    }
    /* how many; what they can do is the ribbon's Selected group */
    name.appendChild(fdpEl('span','fdp-tick-n',keys.length+' selected'));
    name.appendChild(fdpBtn('none','Clear','Untick all',function(){
      fdpTickAll(false);fdpColsDraw(cols,nm);fdpPvDraw();},'fdp-tick-clear'));
    cols.appendChild(name);
  }
  /* File control's Selected group on the ribbon: there while any file is
     ticked, named for how many */
  function fdpSelSync(){
    var g=document.getElementById('fc-sel');
    if(!g) return;
    var n=$('#deck-folder')&&projRec(fdpName())?fdpTicked().length:0,
      off=!n,changed=g.hidden!==off;
    g.hidden=off;
    /* Copy pictures, only while a picture is among them */
    var nPic=n?fdpTickedPics(fdpName()).length:0,
      nDup=n?fdpTickedDup(fdpName()).length:0;
    $$('button',g).forEach(function(b){
      var hide=off||(b.id==='fc-sel-copy'&&!nPic)
        ||(b.id==='fc-sel-dup'&&!nDup);
      if(b.hidden!==hide){b.hidden=hide;changed=true;}});
    var cpl=document.querySelector('#fc-sel-copy span');
    if(cpl) cpl.textContent=nPic===1?'Copy picture':'Copy pictures';
    var lab=document.getElementById('fc-sel-lab');
    if(lab) lab.textContent=n?n+' selected':'Selected';
    if(changed){
      if(typeof syncRibbonGroups==='function') syncRibbonGroups();
      if(typeof scheduleRibbonFit==='function') scheduleRibbonFit();
    }
  }
  /* the ticked files into folder `dir` ('' the top) */
  function fdpTickMove(nm,dir){
    var keys=fdpTicked(),n=0,was=folderSnap(nm);
    /* the ticked files' moves are one step */
    folderUndoHold++;
    try{keys.forEach(function(k){if(projMoveTo(nm,k,dir)) n++;});}
    finally{folderUndoHold--;}
    if(n&&was){var sn={};sn[nm]=was;
      folderUndoKeep({label:'Move of '+n+' file'+(n===1?'':'s'),snaps:sn});}
    fdpTicks={};
    if(dir) pjtShutSet(nm,dir,false);
    fdpSay=n?('Moved '+n+' file'+(n===1?'':'s')+' to '+(dir?'“'+dir+'”'
      :'the top of the project')):'';
    if(typeof pjtRender==='function') pjtRender();
    folderPageDraw();
  }
  function fdpTickMoveMenu(nm,btn){
    var b=projRec(nm);
    if(!b) return;
    var m=document.createElement('div');m.className='sh-menu sht-menu pj-menu';
    menuHead(m,'Move '+fdpTicked().length+' to');
    pjtMenuRow(m,bic('folder'),'The top of the project',function(){
      fdpTickMove(nm,'');});
    projDirsAll(b).sort(nameCmp).forEach(function(d){
      pjtMenuRow(m,bic('folder'),d,function(){fdpTickMove(nm,d);});});
    /* ...or a folder made for them, which is all there is to offer in a
       project with no folders yet */
    pjtMenuRow(m,bic('plus'),'New folder',function(){fdpTickGroup(nm);});
    pjtMenuAt(m,null,btn);
  }
  /* the row a right-click picked is the lit one, as a click makes it, so
     its menu is not seen beside another row's colour */
  function fdpLightRow(host,row){
    if(!host||!row) return;
    $$('.is-sel',host).forEach(function(x){
      if(x!==row) x.classList.remove('is-sel');});
    row.classList.add('is-sel');
  }
  function fdpTickGroup(nm){
    askText({title:'Put the ticked files in a new folder',label:'Name',
      value:'',ok:'Create',placeholder:'chapter 1',check:projFolderSays},
      function(v){
      var p=projPathNorm(v||'');
      if(!p) return;
      var b=projRec(nm);
      if(!b) return;
      p=projDirAs(b,p);
      /* the folder and what goes in it are one step */
      projStep(nm,'New folder “'+p+'”',function(){
        folderUndoHold++;
        try{
          if((b.dirs||[]).indexOf(p)<0)
            projEdit(nm,function(r){r.dirs=projDirsNorm(r.dirs.concat([p]));});
          fdpTickMove(nm,p);
        } finally{folderUndoHold--;}
        return true;});
    });
  }
  /* the same, as rows of a menu (a ticked row's right-click) */
  function fdpSelRows(m,nm,btn){
    pjtMenuRow(m,bic('open'),'Open',function(){fdpTickOpen(nm);});
    var np=fdpTickedPics(nm).length;
    if(np) pjtMenuRow(m,bic('copy'),np===1?'Copy picture':'Copy '+np
      +' pictures',function(){fdpTickCopy(nm);});
    if(fdpTickedDup(nm).length) pjtMenuRow(m,bic('copy'),'Duplicate',
      function(){fdpTickDup(nm);});
    pjtMenuRow(m,bic('folder'),'Move to',function(){
      fdpTickMoveMenu(nm,btn||document.getElementById('fc-sel-move'));});
    pjtMenuRow(m,bic('plus'),'Into a new folder',function(){
      fdpTickGroup(nm);});
    pjtMenuRow(m,bic('trash'),'Delete',function(){fdpTickDelete(nm);},
      'You will be asked first','warn');
  }
  /* the ticked files duplicated, each beside its original. A file of the
     project only: a linked one's Copy into project, and an album, are
     their own menus'. */
  function fdpTickedDup(nm){
    var b=projRec(nm);
    return fdpTicked().filter(function(k){
      if(k.indexOf('f:')===0) return !!projFile(nm,k.slice(2));
      return k.indexOf('d:')===0&&b.members.some(function(m){
        return m.own&&m.deck===k.slice(2);});});
  }
  function fdpTickDup(nm){
    var keys=fdpTickedDup(nm),n=0,of=[],made=[];
    keys.reduce(function(p,k){
      return p.then(function(){
        return k.indexOf('d:')===0?projDupDeck(nm,k.slice(2),true)
          :projDupFile(nm,k.slice(2),true);
      }).then(function(x){
        if(x){n++;of.push(k);made.push(k.slice(0,2)+x);}});
    },Promise.resolve()).then(function(){
      /* (one step for all of them) */
      projMade(nm,'Duplicate of '+projKeysSay(nm,of),made);
      if(keys.length>1&&n) toast('Duplicated '+n+' file'+(n===1?'':'s')
        +', each beside its original',5000);
      fdpTicks={};
      folderPageDraw();
    });
  }
  function fdpTickOpen(nm){
    var keys=fdpTicked();
    if(!keys.length) return;
    keys.forEach(function(k){projTabAdd(nm,k);});
    fdpTicks={};
    projTabShow(nm,keys[0]);
  }
  function fdpTickDelete(nm){
    var keys=fdpTicked(),b=binderRec(nm);
    if(!keys.length||!b) return;
    var decks=[],files=[],names=[],out=0;
    keys.forEach(function(k){
      if(k.indexOf('d:')===0){
        var m=b.members.filter(function(x){return x.deck===k.slice(2);})[0];
        if(!m) return;
        decks.push(m);names.push(binderShort(nm,m));
        if(!m.own) out++;
      } else if(k.indexOf('f:')===0){
        var f=projFile(nm,k.slice(2));
        if(f){files.push(f);names.push(projBase(f.path));}
      }
    });
    if(!names.length) return;
    var n=names.length;
    askYes({title:'Delete '+(n===1?'“'+names[0]+'”':n+' files')+'?',
      what:(n>1?names.slice(0,5).map(function(x){return '“'+x+'”';}).join(', ')
        +(n>5?' and '+(n-5)+' more':'')+'. ':'')
        +(n===1?'It is':'They are')+' deleted'
        +(out?', here and among your files':'')+'. '
        +'Undo brings '+(n===1?'it':'them')+' back.',
      ok:'Delete',cancel:'Keep '+(n===1?'it':'them'),danger:true},function(y){
      if(y!==true) return;
      flushTextEdits();
      /* the project and its files as they were */
      folderUndoPush('Delete of '+(n===1?'“'+names[0]+'”':n+' files'),
        [nm].concat(decks.map(function(m){return m.deck;})),
        files.map(function(f){return f.id;}));
      projFilesGo(nm,decks.map(function(m){return m.deck;}),function(){
        decks.forEach(function(m){
          binderRemove(nm,m.deck,true);
          deletePresByName(m.deck,binderShort(nm,m));
        });
      });
      projFilesDrop(nm,files.map(function(f){return f.id;}));
      fdpTicks={};
      /* one message for all of them (each file's own named only the last) */
      var said='Deleted '+names.slice(0,4).map(function(x){
        return '“'+x+'”';}).join(', ')+(n>4?' and '+(n-4)+' more':'');
      toastUndo(said,'Undo',fdpUndoThis());
      setTimeout(folderPageDraw,0);
    });
  }
  /* New, whose menu has the three kinds, and Open: two buttons */
  /* a menu row with its icon before its label */
  function fdpMenuRow(m,icon,label,fn,title,cls){
    var r=shtMenuRow(m,label,fn,title,icon);
    r.classList.add('fdp-mi');
    if(cls) r.classList.add(cls);
    return r;
  }
  /* ---- File control's Settings tab ----
     How every project in this browser shows its open files and its
     sections. Each button is lit while its setting is on; the three
     collapse rules are one choice. */
  function fcSetOn(){
    var c=pzCfg(),f=partFoldCfg();
    return {top:projTopTabsOn(),autohide:dockS().auto.bottom,
      bottom:dockUp('openpane')||dockFootOn(),
      look:!APP.tabLookOn||APP.tabLookOn(),
      thumbs:c.thumbs,lines:c.lines,apart:c.apart,
      always:f.rule==='always',big:f.rule==='big',never:f.rule==='never'};
  }
  function fcSetPress(k){
    var on=!fcSetOn()[k],p={};
    p[k]=on;
    if(k==='top') projTopTabsSet(on);
    else if(k==='look') APP.tabLookSet(on);
    else if(k==='autohide'){dockAutoSet('bottom',on);pzSync();}
    else if(k==='bottom'){dockToggle('openpane',on);pzSync();}
    else if(k==='always'||k==='big'||k==='never') partFoldCfgSet({rule:k});
    else pzCfgSet(p);
    fcSetSync();
  }
  function fcSetSync(){
    if(!$('#deck-folder')) return;
    var on=fcSetOn(),f=partFoldCfg(),again=null;
    function shown(e,yes){
      if(e&&e.hidden===yes){e.hidden=!yes;again=e;}
    }
    Object.keys(on).forEach(function(k){
      var b=document.getElementById('fc-set-'+k);
      if(b) b.setAttribute('aria-pressed',String(!!on[k]));
    });
    /* there only while they do something */
    shown($('#fc-set-autohide'),dockFootOn());
    shown($('#fc-set-lims'),on.big);
    ['slides','mb'].forEach(function(k){
      var i=document.getElementById('fc-set-'+k);
      if(i&&document.activeElement!==i) i.value=String(f[k]);
    });
    if(again){rbnRegroupFor(again);fitEditRibbon();}
  }
  function fcSetBoot(){
    Object.keys(fcSetOn()).forEach(function(k){
      var b=document.getElementById('fc-set-'+k);
      if(b) b.addEventListener('click',function(){fcSetPress(k);});
    });
    ['slides','mb'].forEach(function(k){
      var i=document.getElementById('fc-set-'+k);
      if(i) i.addEventListener('change',function(){
        var v=k==='slides'?parseInt(i.value,10):parseFloat(i.value),p={};
        p[k]=v;
        if(v>0) partFoldCfgSet(p);
        i.value=String(partFoldCfg()[k]);
      });
    });
  }
  /* a new, empty logbook, notes page or starboard for project `nm` */
  function folderKindDeck(nm,kind,name){
    var d=kind==='logbook'
      /* Auto: the app's theme on screen, white on paper */
      ?{name:name,kind:'logbook',page:'a4p',
        foot:{text:'{n}',size:1.15,align:'center'},
        flow:{k:'text',text:''},slides:[]}
      :kind==='notes'?{name:name,kind:'notes',cards:[],slides:[emptySlide()]}
      :sbDress({name:name,kind:'starboard',slides:[emptySlide()]});
    if(kind==='starboard') kitStart(d,nm);
    if(kind==='logbook'){
      var keep=pres;pres=d;
      try{d.slides.push(lbPageNew());}finally{pres=keep;}
    }
    return d;
  }
  /* ---- the files ---- */
  function fdpWhere(nm,m){
    if(!binderMemberHere(m.deck)) return 'Not in this browser';
    return m.own?(m.ro?'In this project, read only':'In this project')
      :'Outside this project';
  }
  /* Closing the current file first switches the editor underneath this page. */
  function fdpOpenCell(nm,key,name){
    var cell=fdpEl('span','fdp-open-cell');
    if(projTabs(nm).indexOf(key)<0) return cell;
    cell.appendChild(fdpEl('span','fdp-open-label','Open'));
    var close=document.createElement('button');close.type='button';
    close.className='fdp-open-close';close.textContent='×';
    close.title='Close “'+name+'”';close.setAttribute('aria-label',close.title);
    close.addEventListener('click',function(e){
      e.stopPropagation();
      var active=projCurKey()===key;
      if(active&&$('#deck-folder')) folderPageClose();
      projTabClose(nm,key);
      if(active&&!$('#deck-folder')) folderPage(nm);
      else folderPageDraw();
    });
    cell.appendChild(close);
    return cell;
  }
  /* The collection is a project view, with a quick look before opening it. */
  /* ---- List or large icons, and show details ----
     A choice of this browser's, as File control's settings are, kept in
     localStorage: 'view' is 'list' or 'icons', 'details' is '1' or ''. */
  function fdpPref(k){
    try{return localStorage.getItem('junoview:fdp-'+k)||'';}
    catch(e){return '';}
  }
  function fdpPrefSet(k,v){
    try{localStorage.setItem('junoview:fdp-'+k,v);}catch(e){}
  }
  /* what a kept file is, by its ending, for the Kind column: "File" told
     nothing a name did not */
  var FDP_EXT_KIND={txt:'Text file',md:'Markdown',pdf:'PDF',csv:'CSV file',
    tsv:'TSV file',json:'JSON file',ipynb:'Notebook',py:'Python file',
    r:'R file',tex:'LaTeX file',docx:'Word file',doc:'Word file',
    pptx:'PowerPoint file',xlsx:'Excel file',zip:'Zip file',
    html:'Web page',htm:'Web page',mp4:'Video',webm:'Video',mov:'Video',
    mp3:'Sound',wav:'Sound',ogg:'Sound'};
  function fdpFileKind(name){
    var m=/\.([A-Za-z0-9]+)$/.exec(String(name||''));
    if(!m) return 'File';
    var e=m[1].toLowerCase();
    return FDP_EXT_KIND[e]||(e.toUpperCase()+' file');
  }
  /* the bar over the files: Show details (the list's), then the two views,
     words and an icon each, the one on screen pressed */
  function fdpViewBar(view,det){
    var bar=fdpEl('div','fdp-viewbar');
    bar.setAttribute('role','toolbar');
    bar.setAttribute('aria-label','How the files are shown');
    if(view==='list'){
      var db=fdpBtn('info',det?'Hide details':'Show details',
        (det?'Hide':'Show')+' each file’s size and where it is kept',
        function(){fdpPrefSet('details',det?'':'1');folderPageDraw();});
      db.classList.add('fdp-detbtn');
      db.setAttribute('aria-pressed',String(det));
      bar.appendChild(db);
    }
    var pb=fdpBtn('pin','Pin preview below','Keep the preview under the files',function(){fdpPvPin(!fdpPvPinned());});
    pb.classList.add('fdp-detbtn');pb.id='fdp-pv-btn';
    pb.setAttribute('aria-pressed',String(fdpPvPinned()));
    bar.appendChild(pb);
    bar.appendChild(fdpEl('span','deck-spring'));
    var seg=fdpEl('div','fdp-viewseg');
    seg.setAttribute('role','group');
    seg.setAttribute('aria-label','View');
    [['list','table','List','Show the files as a list, one row each'],
     ['icons','grid','Large icons','Show the files as large icons, each '
      +'with a picture of its first slide or page']].forEach(function(o){
      var b=fdpBtn(o[1],o[2],o[3],function(){
        if(view===o[0]) return;
        fdpPrefSet('view',o[0]);folderPageDraw();});
      b.classList.add('fdp-viewb');
      b.dataset.view=o[0];
      b.setAttribute('aria-pressed',String(view===o[0]));
      seg.appendChild(b);
    });
    bar.appendChild(seg);
    return bar;
  }
  /* a slide or page drawn small, at `h` px high (its words to scale), the
     shape of its page. With `w`, the box it goes in is `w` px wide: a page
     too wide for that is drawn lower, so the whole of it is in the box. */
  function fdpMini(d,i,h,w){
    var keep={p:pres,paint:paintSlide},m=null;
    try{
      if(d!==pres) pres=d;
      var s=d.slides[i],pg=w?pageOf(s):null;
      if(pg) h=Math.min(h,Math.floor(w*pg.ah/pg.aw));
      m=miniOf(s,h);
      if(pg){m.style.aspectRatio=pg.aw+' / '+pg.ah;m.style.height=h+'px';}
    } catch(e){m=fdpEl('span','mini-diagram free');}
    finally{pres=keep.p;paintSlide=keep.paint;}
    return m;
  }
  /* what a file is counted in: slides, or a notes page's notes */
  function fdpCountOf(d,k){
    return !d?0:k==='notes'?jnPick(d.cards,{view:'notes'}).length
      :(d.slides||[]).length;
  }
  function fdpUnit(k,n){
    return k==='logbook'?(n===1?'page':'pages'):k==='starboard'?'board'
      :k==='notes'?(n===1?'note':'notes')
      :(n===1?'slide':'slides');
  }
  /* Large icons: one folder of the project at a time, as a file window
     shows one -- its folders first, each a folder icon with its name
     under, then its files, each a picture of its first slide or page with
     its name under (a picture its picture; references and text, which
     have nothing to picture, their mark). A double-click or Enter opens a
     folder as it opens a file, and the row over the tiles, the project
     and each folder down to this one, goes back up. Click picks a tile,
     a right-click has the list's menu, and a drag onto a folder's tile,
     or onto a name in the row above, moves a file there (each is a
     .pjt-dir with its path, as the list's rows are). */
  /* the folder on screen, whose project's it is, and the tiles it had */
  var fdpIconAt={nm:'',dir:'',had:{}};
  /* `back`: a key went up, and the keys go on from the folder just left */
  function fdpIconGo(nm,dir,back){
    var from=fdpIconAt.nm===nm?fdpIconAt.dir:'';
    fdpIconAt={nm:nm,dir:dir,had:{}};
    /* what is made or pasted next goes in the folder on screen
       (pjtHereDir) */
    pjtSel=dir?'p:'+dir:'';
    folderPageDraw();
    var ov=$('#deck-folder');
    if(!ov) return;
    ov.scrollTop=0;
    if(!back) return;
    var pre=dir?dir+'/':'',
      left=from.indexOf(pre)===0&&from!==dir
        ?'p:'+pre+from.slice(pre.length).split('/')[0]:'';
    $$('.fdp-icon',ov).forEach(function(x){
      if(x.dataset.key===left) try{x.focus();}catch(e){}});
  }
  function fdpIcons(nm,b){
    var wrap=fdpEl('div','fdp-files fdp-icons');
    var open={};
    projTabs(nm).forEach(function(k){open[k]=1;});
    var items=projTreeModel(b,{
      kindOf:function(d){var f=presFacts(d);return f?presKind(f):'';},
      here:binderMemberHere,shut:{},open:open,cur:projCurKey(),q:''});
    /* the folder each row is in: the last one passed a level up */
    var at=[],dirs={'':1},inDir={};
    items.forEach(function(it){
      it.up=it.depth?(at[it.depth-1]||''):'';
      inDir[it.key]=it.up;
      if(it.k==='dir'){at[it.depth]=it.path;dirs[it.path]=1;}
    });
    var was=fdpIconAt.nm===nm?fdpIconAt:{dir:'',had:{}},dir=was.dir;
    /* (the folder shown renamed or deleted: the nearest one left) */
    while(dir&&!dirs[dir]) dir=projParent(dir);
    /* The tile picked is on screen: a file made or shown in another
       folder takes the view there. One that was here and has been moved
       away does not: the view stays, with nothing picked. */
    var sel=pjtSel||'';
    if(sel&&sel!=='p:'+dir&&inDir[sel]!=null&&inDir[sel]!==dir){
      if(was.had[sel]) pjtSel=dir?'p:'+dir:'';
      else dir=inDir[sel];
    }
    var tiles=items.filter(function(it){return it.up===dir;}),had={};
    tiles.forEach(function(it){had[it.key]=1;});
    fdpIconAt={nm:nm,dir:dir,had:had};
    if(dir) wrap.appendChild(fdpIconPath(nm,dir));
    var sec=fdpEl('section','fdp-ig pjt-dir');
    sec.dataset.path=dir;
    var grid=fdpEl('div','fdp-ig-grid');
    grid.setAttribute('role','list');
    if(!tiles.length)
      grid.appendChild(fdpEl('span','fdp-ig-empty','Empty folder. Drop files here.'));
    tiles.forEach(function(it){grid.appendChild(fdpIconTile(nm,it));});
    sec.appendChild(grid);
    wrap.appendChild(sec);
    return wrap;
  }
  /* the row over the tiles: the project, then each folder down to the one
     on screen. A name pressed shows that folder, and takes a tile dropped
     on it. */
  function fdpIconPath(nm,dir){
    var nav=fdpEl('nav','fdp-path'),p='';
    nav.setAttribute('aria-label','Folder');
    function crumb(path,words){
      var here=path===dir,c=document.createElement(here?'span':'button');
      c.className='fdp-crumb'+(here?' is-here':' pjt-dir');
      c.innerHTML=bic(here?'open':'folder')+' ';
      c.appendChild(document.createTextNode(words));
      if(!here){
        c.type='button';
        c.dataset.path=path;
        c.title='Back to \u201c'+words+'\u201d';
        c.addEventListener('click',function(){fdpIconGo(nm,path);});
      } else c.setAttribute('aria-current','page');
      nav.appendChild(c);
    }
    crumb('',nm);
    dir.split('/').forEach(function(w){
      var s=fdpEl('span','fdp-path-sep','\u203a');
      s.setAttribute('aria-hidden','true');
      nav.appendChild(s);
      p=p?p+'/'+w:w;
      crumb(p,w);
    });
    return nav;
  }
  /* A name put in `el` so that a long one breaks where a person would
     break it: after an underscore, a hyphen or a full stop (the one before
     the file's ending apart), and only then anywhere. */
  function fdpNameIn(el,name){
    var parts=String(name).split(/([_.\-]+)/);
    parts.forEach(function(part,i){
      if(!part) return;
      el.appendChild(document.createTextNode(part));
      var ending=i===parts.length-2&&part.slice(-1)==='.';
      if(i%2&&parts[i+1]&&!ending)
        el.appendChild(document.createElement('wbr'));
    });
    return el;
  }
  function fdpIconTile(nm,it){
    var dir=it.k==='dir';
    var t=fdpEl('div','fdp-icon'+(dir?' fdp-icon-dir pjt-dir':'')
      +(it.missing?' missing':'')
      +(it.open?' is-open':'')+(pjtSel===it.key?' is-sel':''));
    t.tabIndex=0;t.setAttribute('role','listitem');
    t.dataset.key=it.key;
    t.dataset.kind=pjtKind(it);   /* its icon's colour, as in the list */
    if(dir) t.dataset.path=it.path;
    if(it.k==='album') t.classList.add('pjt-album');
    if(it.deck) t.dataset.deck=it.deck;
    /* over the name: a picture of what is in the file, or the icon of a
       folder or of a file with nothing to picture (`mark`) */
    var th=fdpEl('span','fdp-icon-th'),mark=false;
    if(dir){th.innerHTML=bic('folder');mark=true;}
    else if(it.k==='deck'){
      var d=folderDeck(it.deck),k=d?(presKind(d)||''):(it.kind||''),
        n=fdpCountOf(d,k);
      if(d&&k==='notes') th.appendChild(jnMini(d,9));
      /* (the room inside a tile's frame: deck.css .fdp-icon-th) */
      else if(d&&n) th.appendChild(fdpMini(d,0,90,160));
      else{th.innerHTML=kindIconOf(k||'pres')||bic('present');mark=true;}
    } else if(it.kind==='image'||(it.k==='album'&&it.n)){
      /* an album shows its first picture */
      var im=document.createElement('img');
      im.alt='';im.loading='lazy';
      projBlobGet(it.k==='album'?albGet(nm,it.id).pics[0]:it.id)
        .then(function(src){if(src) im.src=src;});
      th.appendChild(im);
    } else {th.innerHTML=pjtIcon(it);mark=true;}
    t.appendChild(th);
    /* the name under it, and before the name what kind of file the
       picture is of (an icon above says that already); the space between
       them is one no line breaks at, so the icon is never left alone on a
       line */
    var nmEl=fdpEl('span','fdp-icon-nm');
    if(!mark) nmEl.innerHTML=pjtIcon(it)+'\u00a0';
    nmEl.appendChild(fdpNameIn(fdpEl('span'),it.name));
    t.appendChild(nmEl);
    if(it.open) t.appendChild(fdpEl('span','fdp-open-label','Open'));
    /* (no tooltip otherwise: the preview comes up on hover, and the two at
       once cover each other) */
    if(it.missing) t.title='\u201c'+it.name+'\u201d is not in this browser';
    function openIt(){
      if(it.missing) return;
      try{window.getSelection().removeAllRanges();}catch(x){}
      if(dir){fdpIconGo(nm,it.path);return;}
      if(it.k==='deck') folderPageClose();
      projTabShow(nm,it.key);
    }
    if((it.k==='deck'||it.k==='file')&&projRec(nm))
      t.appendChild(fdpTick(nm,it.key,it.name));
    /* (the press that starts a drag leaves the focus where it was: the
       tile picked takes it, so its keys are not another tile's) */
    t.addEventListener('click',function(e){
      if(!fdpTickClick(nm,it.key,e)) fdpPicked(it.key);
      try{t.focus({preventScroll:true});}catch(x){}
    });
    t.addEventListener('dblclick',function(e){if(!fdpTickKeys(e)) openIt();});
    t.addEventListener('keydown',function(e){
      if(e.target!==t) return;
      if(e.key==='Enter'){e.preventDefault();openIt();}
      else if(e.key==='F2'){e.preventDefault();projRename(nm,it.key);}
    });
    t.addEventListener('contextmenu',function(e){
      e.preventDefault();pjtSel=it.key;
      fdpLightRow(t.closest('.fdp-icons'),t);pjtMenu(t,e);});
    t.addEventListener('pointerdown',function(e){
      if(e.button===0) fdpDragStart(e,{key:it.key},it.name);});
    return t;
  }
  /* A row whose name is a button: a press picks the row,
     a double-click opens it, and Enter on the name opens it too. */
  function fdpRowOpens(row,go,key,open){
    row.addEventListener('click',function(e){
      if(e.target.closest('.ct-go')===go&&!e.detail){open();return;}
      if(!e.target.closest('input,label,button:not(.ct-go)')
         &&!fdpTickClick(fdpName(),key,e)) fdpPicked(key);
    });
    row.addEventListener('dblclick',function(e){
      if(e.target.closest('input,label,button:not(.ct-go)')||go.disabled
         ||fdpTickKeys(e)) return;
      /* the word the double-click picked would stay lit on what opens */
      try{window.getSelection().removeAllRanges();}catch(x){}
      open();
    });
  }
  /* a presentation's row is dragged from anywhere on it but its controls,
     as every other file's is */
  function fdpRowDrag(row,key,words){
    row.addEventListener('pointerdown',function(e){
      if(e.button===0&&!e.target.closest('input,label,button:not(.ct-go)'))
        fdpDragStart(e,{key:key},words);});
  }
  function fdpImagesRow(nm){
    var row=fdpEl('div','ct-row fdp-images pjt-gen');
    row.dataset.key='g:images';row.setAttribute('role','listitem');
    var hd=fdpEl('div','ct-hd'),nc=fdpEl('span','ct-c-name');
    var go=document.createElement('button');go.type='button';go.className='ct-go';
    go.innerHTML=bic('image')+' ';go.appendChild(fdpEl('span','ct-nm','All images'));
    go.title='Double-click to open';
    fdpRowOpens(row,go,'g:images',function(){projTabShow(nm,'g:images');});
    nc.appendChild(go);hd.appendChild(nc);
    hd.appendChild(fdpOpenCell(nm,'g:images','All images'));
    hd.appendChild(ctCell('ct-c-kind','Images'));
    ['ct-c-n','ct-c-sz','ct-c-where'].forEach(function(c){
      hd.appendChild(ctCell(c,''));});
    /* Options and a right-click, as the files' rows have: its menu is the
       one the bar under the slide and File control's panel give it
       (pjtMenu) */
    var oc=ctCell('ct-c-opt','');
    var mo=document.createElement('button');
    mo.type='button';mo.className='ct-chip fdp-more';
    mo.setAttribute('aria-haspopup','true');
    mo.innerHTML=bic('settings')+' Options ';
    var mcv=fdpEl('span','ct-cv');mcv.innerHTML='&#9662;';mo.appendChild(mcv);
    mo.title='See every picture in this project';
    mo.addEventListener('click',function(e){
      e.stopPropagation();
      var r=mo.getBoundingClientRect();
      setTimeout(function(){
        pjtMenu(row,{clientX:r.left,clientY:r.bottom+2,target:mo});},0);
    });
    oc.appendChild(mo);hd.appendChild(oc);
    row.addEventListener('contextmenu',function(e){
      e.preventDefault();pjtMenu(row,e);});
    row.appendChild(hd);
    return row;
  }
  function fdpFiles(nm,b){
    var ul=fdpEl('div','ct-list fdp-files');
    ul.setAttribute('role','list');
    if(!b.members.length){
      var none=fdpEl('p','fdp-none','This project is empty. '
        +'Make a file, or press Add files.');
      /* in line with the files' names, past the tick and the arrow */
      none.style.paddingLeft=(FDP_TICK+FDP_CHEV)+'px';
      ul.appendChild(none);
      return ul;
    }
    /* the ones hidden from the tabs last, in their own order */
    var order=b.members.map(function(m,i){return [m,i];});
    order=order.filter(function(x){return !x[0].hide;})
      .concat(order.filter(function(x){return x[0].hide;}));
    order.forEach(function(x){
      var m=x[0],i=x[1];
      var d=folderDeck(m.deck),k=d?(presKind(d)||''):'';
      if(d&&isBinderPres(d)){ul.appendChild(fdpFolderRow(nm,m,i,d));return;}
      var row=fdpEl('div','ct-row fdp-row'+(pres&&pres.name===m.deck?' on':'')
        +(m.own?'':' linked'));
      row.dataset.deck=m.deck;row.dataset.at=String(i);
      row.dataset.kind=k||'deck';
      row.setAttribute('role','listitem');
      var hd=fdpEl('div','ct-hd');
      var n=fdpCountOf(d,k);
      var go=document.createElement('button');
      go.type='button';go.className='ct-go';
      /* the kind's own mark, the one + Add's rows wear: the same for
         every presentation */
      go.innerHTML=bic(k==='logbook'?'logbook':k==='starboard'?'starboard'
        :k==='notes'?'notes':'present')+' ';
      go.appendChild(fdpEl('span','ct-nm',binderShort(nm,m)));
      /* (nothing more where the preview comes up: two cards at once) */
      if(!d) go.title='“'+m.deck+'” is not in this browser';
      go.disabled=!d;
      fdpRowDrag(row,'d:'+m.deck,binderShort(nm,m));
      /* binderShow alone leaves the "No file is open" page over the editor
         with no tab. The tab's own opener closes both pages and opens the
         file as a tab. */
      fdpRowOpens(row,go,'d:'+m.deck,function(){
        folderPageClose();projTabShow(nm,'d:'+m.deck);});
      var nc=fdpEl('span','ct-c-name');nc.appendChild(go);
      hd.appendChild(nc);
      hd.appendChild(fdpOpenCell(nm,'d:'+m.deck,binderShort(nm,m)));
      hd.appendChild(ctCell('ct-c-kind',fdpKindName(k)));
      var count=ctCell('ct-c-n',String(n));
      count.appendChild(fdpEl('span','fdp-unit',k==='logbook'
        ?(n===1?'page':'pages'):k==='starboard'?'board'
        :k==='notes'?(n===1?'note':'notes'):(n===1?'slide':'slides')));
      hd.appendChild(count);
      hd.appendChild(ctCell('ct-c-sz',d?partFmtBytes(partRowBytes(
        {member:true,deck:m.deck})):''));
      /* Linked, or a copy in the folder: one way only. A linked file can be
         made a copy (the cross, with a warning that all content will be
         copied); a copy cannot become a link again. */
      var wc=fdpEl('span','ct-c-where fdp-how');
      if(!d) wc.appendChild(fdpEl('span','ct-warn','Not in this browser'));
      else if(!m.own) wc.appendChild(fdpLinkedChip(nm,m));
      else wc.appendChild(fdpEl('span','fdp-copied','In this project'));
      hd.appendChild(wc);
      var oc=fdpEl('span','ct-c-opt');
      if(d){
        /* Read only beside where it is kept: it is about the file in the
           binder (the column was too narrow for both and More) */
        if(m.own){
          var rl=document.createElement('label');rl.className='fdp-ro';
          rl.title='Stop “'+m.deck+'” from being changed in this project';
          var rc=document.createElement('input');rc.type='checkbox';
          rc.checked=!!m.ro;
          rc.addEventListener('change',function(){
            folderRoSet(nm,m.deck,rc.checked);folderPageDraw();});
          rl.appendChild(rc);
          rl.appendChild(document.createTextNode(' Read only'));
          wc.appendChild(rl);
        }
        /* whether it is hidden from the tabs: the eye, after read only */
        /* Open project files have their own tabs; no visibility toggle. */
      }
      oc.appendChild(fdpOptBtn(row,'d:'+m.deck,binderShort(nm,m)));
      hd.appendChild(oc);
      row.appendChild(hd);
      ul.appendChild(row);
    });
    return ul;
  }
  /* the files a file's presentations would become: a linked one (a part)
     the presentation it shows, each of the file's own headings a new
     file kept in the folder. `linked` is whether any run is another
     presentation linked in. Pure of the folder: nothing is kept yet */
  function folderSplitPlan(nm,deck){
    var d=folderDeck(deck);
    if(!d||isBinderPres(d)) return null;
    var keep=pres,plan=[],taken={};
    plan.linked=false;
    try{
      pres=d;
      sectionRuns().forEach(function(r){
        var l=r.id&&partLink(r.id);
        if(l&&presentationByName(l.deck)){
          plan.linked=true;plan.push({link:l.deck});return;}
        if(l) plan.linked=true;
        var nmR=r.id?secName(r.id):(d.ownName||binderShort(nm,{deck:deck,
          own:deck.indexOf(nm+' - ')===0}));
        var slides=d.slides.slice(r.at,r.at+r.n).map(function(s){
          var c=deep(s);delete c.sec;delete c.cuts;
          if(typeof partFree==='function') partFree(c);
          return c;});
        /* two headings of one name: two files, never one kept over the
           other */
        var base=nm+' - '+(nmR||'Presentation'),nn=binderFreeName(base),k=1;
        while(taken[nn]){k++;nn=binderFreeName(base+' '+k);}
        taken[nn]=1;
        var nd=partNewDeck(nn,slides);
        delete nd.group;delete nd.flows;delete nd.cuts;delete nd.ownName;
        if(presKind(d)==='logbook'){
          var fl=r.id?((d.flows||{})[r.id]):d.flow;
          nd.flow=fl?deep(fl):{k:'text',text:''};
          lbPnTake(d,r.id,nd);
          if(typeof lbSpTake==='function') lbSpTake(d,r.id,nd);
        }
        plan.push({make:nd});
      });
    } catch(e){plan=[];} finally {pres=keep;}
    return plan;
  }
  /* ...and made: every new file kept, or none (a file that does not fit
     leaves the folder as it was, never short of slides) */
  function folderSplitApply(nm,deck,plan,retire){
    var made=[],kept=[];
    for(var i=0;i<plan.length;i++){
      var x=plan[i];
      if(x.link){made.push({deck:x.link});continue;}
      if(!partKeep(x.make)){
        kept.forEach(function(n){try{deletePresByName(n);}catch(e){}});
        return null;
      }
      kept.push(x.make.name);
      projectKeepNew(x.make);
      made.push({deck:x.make.name,own:1});
    }
    binderEdit(nm,function(b){
      var out=[];
      b.members.forEach(function(x){
        if(x.deck!==deck){out.push(x);return;}
        made.forEach(function(y){
          if(!out.some(function(z){return z.deck===y.deck;})) out.push(y);
        });
      });
      b.members=out;
      if(b.at===deck) b.at=made[0]?made[0].deck:'';
      /* the file they came from is set aside, not left among your
         presentations beside them (folderOneEach) */
      if(retire&&made.every(function(y){return y.deck!==deck;})){
        b.gone=(b.gone||[]).filter(function(g){return g!==deck;});
        b.gone.push(deck);
      }
    });
    return made;
  }
  /* ---- A folder holds files, a file is one presentation ----
     A file in a folder that holds other presentations (an old talk of live
     copies, or a group made into a folder) is split into one file per
     presentation as the folder opens, without asking. Each linked
     presentation is linked into the folder, and each of the file's own
     headings becomes a file kept in the folder, in the file's place. The
     old file is left as it was among your presentations.
     The first time a binder opens, every heading of every file in it
     becomes a file of its own, and the binder is marked (`one`). Headings
     made after that (New section, Split by size) stay parts of their one
     presentation; only a linked presentation is split out again. */
  var folderOneBusy=false;
  function folderOneEach(nm){
    var b=binderRec(nm);
    if(!b||b.group||folderOneBusy) return 0;
    /* a visited project's files stay as they are (57z3) */
    if(typeof visitIs==='function'&&visitIs(nm)) return 0;
    /* a file and its copy in the binder are one first (binderTwins) */
    if(typeof binderTwins==='function'&&binderTwins(nm)) b=binderRec(nm);
    var n=0,says=[],all=!b.one;
    folderOneBusy=true;
    try{
    b.members.slice().forEach(function(m){
      if(!binderMemberHere(m.deck)||folderIsOne(m.deck)) return;
      /* a file kept outside this binder whose home is another binder
         is made one presentation each there, never here */
      if(!m.own){
        var hm=binderHomeOf(m.deck);
        if(hm&&hm!==nm) return;
      }
      var plan=folderSplitPlan(nm,m.deck);
      if(!plan||plan.length<2) return;
      if(!plan.linked&&!all) return;
      var made=folderSplitApply(nm,m.deck,plan,true);
      if(!made){
        toast('This browser had no room to make each presentation in “'
          +binderShort(nm,m)+'” a file of its own',9000);
        return;
      }
      n+=made.length;
      says.push('“'+binderShort(nm,m)+'” is '+made.length+' files');
      if(binderOn()===nm&&pres&&pres.name===m.deck&&made[0])
        binderShow(made[0].deck,0);
    });
      if(all) binderEdit(nm,function(x){x.one=1;});
    } finally {folderOneBusy=false;}
    if(says.length) toast('Each presentation is a file of its own in “'+nm
      +'”: '+says.join(', '),9000);
    return n;
  }

  /* ---- Making a section or picked slides into a new presentation ----
     The slides move: they leave the presentation on screen and become a
     new file kept in the binder right after it. A presentation in no
     binder is first put in a new one, as + Add does. A whole linked
     presentation (a part) is linked into the binder rather than copied.
     In a logbook, a whole section is taken (its pages hold its flowing
     text). Ctrl+Z puts the slides back; the new file stays (File control
     removes it). */
  function folderMakeSection(id){
    if(!pres) return;
    var idxs=folderSecIdxs(id);
    if(idxs.length) folderMakeFrom(idxs,id?secName(id):'',id);
  }
  /* where the slides (or pages) of that section are, in the file on screen */
  function folderSecIdxs(id){
    var lb=typeof isLogbook==='function'&&isLogbook(),out=[];
    ((lb&&typeof lbSecList==='function')?lbSecList():sectionRuns())
      .forEach(function(r){
        if(r.id===id) for(var i=r.at;i<r.at+r.n;i++) out.push(i);});
    return out;
  }
  /* the section the slide on screen is in, made one (Home's button) */
  function folderMakeHere(){
    if(!pres||!pres.slides[cur]) return;
    var r=null;
    sectionRuns().forEach(function(x){
      if(cur>=x.at&&cur<x.at+x.n) r=x;});
    if(!r||!r.id){
      toast('This slide is not in a section. Press Add section first',8000);
      return;
    }
    folderMakeSection(r.id);
  }
  function folderMakeFrom(idxs,name,secId){
    if(!pres||isBinderPres(pres)||isViewPres(pres)
       ||(typeof isColPres==='function'&&isColPres(pres))) return;
    var k=presKind(pres)||'',lb=k==='logbook';
    if(k==='starboard'){
      toast('A starboard has no slides to move',6000);
      return;
    }
    if(k==='notes') return;
    var seen={};
    idxs=(idxs||[]).filter(function(i){
      if(seen[i]||!pres.slides[i]) return false;seen[i]=1;return true;})
      .sort(function(a,b){return a-b;});
    if(!idxs.length) return;
    if(idxs.length>=pres.slides.length){
      toast('Those are all the slides of “'+pres.name+'”. Pick fewer',8000);
      return;
    }
    /* picked slides that are one whole heading are that heading */
    if(!secId){
      ((lb&&typeof lbSecList==='function')?lbSecList():sectionRuns())
        .forEach(function(r){
          if(r.id&&r.at===idxs[0]&&r.n===idxs.length
             &&idxs[idxs.length-1]===r.at+r.n-1) secId=r.id;});
    }
    if(lb&&!secId){
      toast('A whole section of a logbook becomes a new logbook. Right-click '
        +'its heading',7000);
      return;
    }
    var slides=idxs.map(function(i){return pres.slides[i];});
    var lk=null;
    if(slides.some(function(s){return !!partOfSlide(s);})){
      var pid=partOfSlide(slides[0]);
      if(!(pid&&secId===pid&&slides.every(function(s){
          return partOfSlide(s)===pid;}))){
        toast('Slides of a linked presentation move with it. Right-click its '
          +'heading to move the whole presentation',8000);
        return;
      }
      lk=partLink(pid);
    }
    var def=name||(lk&&lk.deck)||slideTitle(slides[0])||'New presentation';
    var what=lb?'logbook':'presentation';
    askText({title:'Make a new '+what+(binderOn()?' in the project':''),
      value:String(def),
      ok:'Create',what:(lk?'“'+lk.deck+'” is linked into the project'
        :'The '+(slides.length===1?'slide moves':slides.length+' '
          +(lb?'pages':'slides')+' move')+' out of “'+pres.name+'” into a '
          +'new '+what+', a file of its own')+', right after “'+pres.name
        +'”. Ctrl+Z puts '+(slides.length===1?'it':'them')+' back here.'},
    function(v){
      v=(v==null)?'':String(v).trim();
      if(!v) return;
      flushTextEdits();
      var me=pres.name,src=pres;
      folderEnsure(function(nm){
        if(!pres) return;
        /* A project made just now keeps a copy of the file, and the copy is
           the one on screen, with the same slides in the same places. Held
           to the file outside the project, this would make the project and
           nothing else. */
        if(pres!==src){
          var made=(binderRec(nm)||{members:[]}).members;
          if(pres.name!==me&&!(made.length===1&&made[0].deck===pres.name))
            return;
          if(secId) idxs=folderSecIdxs(secId);
          slides=idxs.map(function(i){return pres.slides[i];})
            .filter(Boolean);
          if(!slides.length) return;
          me=pres.name;
        }
        var member;
        if(lk&&presentationByName(lk.deck)) member={deck:lk.deck};
        else {
          var nn=binderFreeName(nm+' - '+v);
          var copies=slides.map(function(s){
            var c=deep(s);delete c.sec;delete c.cuts;
            if(typeof partFree==='function') partFree(c);
            return c;});
          linksLost(linksHere(copies,null,copies));
          var nd=partNewDeck(nn,copies);
          delete nd.group;delete nd.flows;delete nd.cuts;delete nd.ownName;
          delete nd.one;
          if(lb){
            var fl=lbFlowOf(secId);
            nd.flow=fl?deep(fl):{k:'text',text:''};
            lbPnTake(pres,secId,nd);
            if(typeof lbSpTake==='function') lbSpTake(pres,secId,nd);
          }
          if(!partKeep(nd)){
            toast('This browser had no room for the new '+what,8000);return;}
          projectKeepNew(nd);
          member={deck:nn,own:1};
        }
        histSettle();
        if(lb) lbSectionDrop(secId);
        else if(secId) removeSection(secId,true);
        else {
          var keep=pres.slides[cur];
          idxs.slice().reverse().forEach(function(i){
            pres.slides.splice(i,1);});
          var at=pres.slides.indexOf(keep);
          cur=at>=0?at:Math.max(0,Math.min(idxs[0],pres.slides.length-1));
          activePane=-1;selAnnot=null;selSet=[];
          normSections();markDirty();refresh();
        }
        /* kept now, so the binder and the file agree at once */
        draftSet(me,JSON.stringify(pres),true);
        binderEdit(nm,function(b){
          b.members=b.members.filter(function(m){
            return m.deck!==member.deck;});
          var at2=-1;
          b.members.forEach(function(m,j){if(m.deck===me) at2=j;});
          b.members.splice(at2<0?b.members.length:at2+1,0,member);
        });
        renderPresTabs();
        if(!deckEl.hidden) renderFilm();
        toast('“'+v+'” is a '+what+' of its own in the project “'+nm
          +'”, after “'+binderShort(nm,{deck:me})+'”',8000);
      });
    });
  }
  /* a folder in this folder: its row opens it */
  function fdpFolderRow(nm,m,i,d){
    var sb=binderNorm(d);
    var row=fdpEl('div','ct-row fdp-row fdp-sub'+(m.own?'':' linked'));
    row.dataset.deck=m.deck;row.dataset.at=String(i);
    row.setAttribute('role','listitem');
    var hd=fdpEl('div','ct-hd');
    var go=document.createElement('button');
    go.type='button';go.className='ct-go';
    go.innerHTML=bic('folder')+' ';
    go.appendChild(fdpEl('span','ct-nm',binderShort(nm,m)));
    go.title='Double-click to open';
    fdpRowDrag(row,'d:'+m.deck,binderShort(nm,m));
    fdpRowOpens(row,go,'d:'+m.deck,function(){
      folderPageClose();folderOpenNamed(m.deck,'');});
    var nc=fdpEl('span','ct-c-name');nc.appendChild(go);
    hd.appendChild(nc);
    hd.appendChild(fdpOpenCell(nm,'d:'+m.deck,binderShort(nm,m)));
    hd.appendChild(ctCell('ct-c-kind','Project, '+sb.members.length+' file'
      +(sb.members.length===1?'':'s')));
    hd.appendChild(ctCell('ct-c-n',''));
    hd.appendChild(ctCell('ct-c-sz',''));
    var chip=document.createElement('button');
    chip.type='button';chip.className='ct-chip'+(m.own?'':' ro');
    chip.setAttribute('aria-haspopup','true');
    chip.textContent=(m.own?'In this project':'Outside this project')+' ';
    var cv=fdpEl('span','ct-cv');cv.innerHTML='&#9662;';chip.appendChild(cv);
    chip.addEventListener('click',function(e){
      e.stopPropagation();
      setTimeout(function(){
        var mm=document.createElement('div');mm.className='sh-menu sht-menu';
        menuHead(mm,'The project “'+m.deck+'”');
        shtMenuRow(mm,'Open the project “'+m.deck+'”',function(){
          folderPageClose();folderOpenNamed(m.deck,'');},'','folder');
        shtMenuRow(mm,'Take the project “'+m.deck+'” out of “'+nm+'”',
          function(){fdpTakeOut(nm,m);},'','minus');
        overlayMount(chip,mm);
      },0);
    });
    var wc=fdpEl('span','ct-c-where');wc.appendChild(chip);
    hd.appendChild(wc);
    hd.appendChild(fdpEl('span','ct-c-opt'));
    row.appendChild(hd);
    return row;
  }
  /* OPTIONS on a row: the row's own menu (the one its right-click opens,
     57w pjtMenu), under the button */
  function fdpOptBtn(row,key,name){
    var b=document.createElement('button');
    b.type='button';b.className='ct-chip fdp-more';
    b.setAttribute('aria-haspopup','true');
    b.innerHTML=bic('settings')+' Options ';
    var cv=fdpEl('span','ct-cv');cv.innerHTML='&#9662;';b.appendChild(cv);
    b.title='Rename, copy, move or delete';
    b.addEventListener('click',function(e){
      e.stopPropagation();
      var r=b.getBoundingClientRect();
      fdpPicked(key);
      setTimeout(function(){
        pjtMenu(row,{clientX:r.left,clientY:r.bottom+2,target:b});},0);
    });
    return b;
  }
  /* Out of the project. One of its own files is a file of its own from
     then on, named as it read here, among the recent files Home lists; one
     linked in only leaves the list. A step of File control's Undo. */
  function fdpTakeOut(nm,m,then){
    var b=binderRec(nm),deck=m.deck,now=deck,snaps={};
    /* a group's own document is the group */
    if(!b||(b.group&&deck===nm)) return;
    flushTextEdits();
    snaps[nm]=folderSnap(nm);
    if(!m.own) binderRemove(nm,deck,true);
    else projFilesGo(nm,[deck],function(){
      if(typeof fileForget==='function') fileForget(deck);
      binderRemove(nm,deck,true);
      now=fdpFreed(nm,deck);
    });
    folderUndoKeep({label:'Taking “'+binderShort(nm,m)+'” out of the project',
      snaps:snaps,names:[nm,now,deck],freed:now,before:fdpTakeBack,
      then:function(){renderPresTabs();},redo:fdpTakeAgain});
    var back=fdpUndoThis();
    toastUndo('“'+(m.own?now:binderShort(nm,m))+'” is out of the project'
      +(m.own?', among your files on Home':''),'Undo',function(){
        back();if(then) then();});
    setTimeout(folderPageDraw,0);
    if(then) then();
  }
  /* ...over again, for Redo: the project, and the file by its name there */
  function fdpTakeAgain(u){
    var b=binderRec(u.names[0]),m=b&&b.members.filter(function(x){
      return x.deck===u.names[1];})[0];
    if(m) fdpTakeOut(u.names[0],m);
    return !!m;
  }
  /* what its Undo does before the project's list goes back: the file has
     the name it had in the project again (the one it was given since, if
     it was), or a free one when that is taken. False when the project or
     the file is gone, or when the file cannot be renamed. */
  function fdpTakeBack(u){
    var bn=u.names[0],now=u.names[1],as=u.names[2];
    if(!folderSnap(bn)||!folderSnap(now)) return false;
    if(now===as) return true;
    if(now!==u.freed) as=bn+' - '+now;
    if(as!==u.names[2]||folderSnap(as)){
      as=binderFreeName(as);
      var r=JSON.parse(u.snaps[bn]);
      folderRecNames(r,function(n){return n===u.names[2]?as:n;});
      u.snaps[bn]=JSON.stringify(r);
    }
    u.names[1]=as;
    return renamePresByName(now,as,true)===true;
  }
  /* a file that was the project's own, now yours: by the name it had in the
     project, and on Home's list. Returns the name. */
  function fdpFreed(nm,deck){
    var to=binderFreeName(binderShort(nm,{deck:deck}));
    if(to!==deck) renamePresByName(deck,to,true);
    var now=(savedByName(to)||draftGet(to))?to:deck;
    noteRecentPresentation(now);
    return now;
  }
  /* Deleted for good, asked first, or only taken out of the project. A
     file kept outside it (linked in) is deleted there too. */
  /* a project's own file deleted from Home or a list of files: out of the
     project's list too, which would otherwise keep a row for a file that
     is nowhere. False when no project has it as its own. */
  function fdpDeleteOwned(deck,then){
    var bn=binderOwnOf(deck),m=bn&&((binderRec(bn)||{}).members||[])
      .filter(function(x){return x.deck===deck&&x.own;})[0];
    if(!m) return false;
    fdpDelete(bn,m,then);
    return true;
  }
  /* `then`: once it is gone, taken out, or back again */
  function fdpDelete(nm,m,then){
    var sn=binderShort(nm,m),d=folderDeck(m.deck);
    var lb=d&&presKind(d)==='logbook',nt=d&&presKind(d)==='notes',
      n=nt?(d.cards||[]).length:d&&presKind(d)==='starboard'?0
        :d?(d.slides||[]).length:0;
    askYes({title:'Delete \u201c'+sn+'\u201d?',
      what:'\u201c'+sn+'\u201d '+(n?'and its '+(n===1?'':n+' ')
        +(nt?'note':lb?'page':'slide')+(n===1?'':'s')+' are':'is')+' deleted'
        +(m.own?'':', here and among your files')
        +'. Undo brings it back.',
      ok:'Delete',alt:'Take out of the project',
      cancel:'Keep '+(nt?'notes page':lb?'logbook':d&&presKind(d)==='starboard'
        ?'starboard':'presentation'),danger:true},
      function(y){
        if(y==='alt'){fdpTakeOut(nm,m,then);return;}
        if(y!==true) return;
        flushTextEdits();
        /* the project and the file as they were: Undo puts both back */
        folderUndoPush('Delete of “'+sn+'”',[nm,m.deck]);
        var back=fdpUndoThis();
        projFilesGo(nm,[m.deck],function(){
          binderRemove(nm,m.deck,true);
          deletePresByName(m.deck,sn);
        });
        toastUndo('Deleted \u201c'+sn+'\u201d','Undo',function(){
          back();if(then) then();});
        setTimeout(folderPageDraw,0);
        if(then) then();
      });
  }
  /* FILE > DELETE in a binder: its own file on screen goes as File
     control's Delete does (taking it out offered); a file linked in
     is a presentation of its own and is asked about as one */
  function fdpDeleteHere(){
    var bn=binderOn(),r=bn&&binderRec(bn);
    if(!r) return false;
    var m=r.members.filter(function(x){return x.deck===pres.name;})[0];
    if(!m||!m.own) return false;
    fdpDelete(bn,m);
    return true;
  }
  /* `then`: called once the question has closed, whatever the answer */
  function fdpRename(nm,m,then,more){
    var sn=binderShort(nm,m);
    askText({title:'Rename “'+sn+'”',value:sn,ok:'Rename',more:more,
      /* a file linked in keeps the name typed for it, which may be taken */
      check:function(v){
        v=String(v||'').trim();
        return !m.own&&v&&v!==sn&&(savedByName(v)||draftGet(v))
          ?'There is already a file called “'+v+'”':'';}},
      function(v,how){
        v=(v==null)?'':String(v).trim();
        if(v&&v!==sn){
          var to=m.own?binderFreeName(nm+' - '+v):v,from=m.deck;
          var why=renamePresByName(from,to,true);
          if(why&&typeof why==='string') toast(why,6000);
          else if(why!==false) toast('Renamed to “'
            +binderShort(nm,{deck:to})+'”');
          if(why===true) folderUndoKeep({label:'Rename of “'+sn+'”',
            names:[to,from],run:fdpNameBack});
          folderPageDraw();
          if(typeof renderPresTabs==='function') renderPresTabs();
        }
        if(then&&how!=='replaced') then(to);
      });
  }
  /* A rename taken back, or done over again: the file with the step's
     first name takes the second. Returns the step the other way, or null
     when it could not be renamed, which the page says. */
  function fdpNameBack(u){
    var from=u.names[0],to=u.names[1],bn=binderOwnOf(from);
    function short(n){
      return '“'+(bn?binderShort(bn,{deck:n}):n)+'”';}
    if(renamePresByName(from,to,true)!==true){
      folderStays=folderSnap(from)&&folderSnap(to)
        ?'Another file is called '+short(to)+' now, so '+short(from)
          +' keeps its name':'';
      return null;
    }
    if(typeof renderPresTabs==='function') renderPresTabs();
    return {label:u.label,names:[to,from],run:fdpNameBack};
  }
  /* A file's slides, as the strip draws them, to pick and drag. The first
     are drawn at once and the rest a few at a time, so picking a long
     presentation does not hold the page. */
  function fdpTiles(nm,m,d){
    var strip=fdpEl('div','ct-tiles fdp-tiles'),kd=presKind(d);
    var sids=folderSidsOf(d);
    /* a tile's width: a starboard is one picture, a logbook's pages tall */
    var W=kd==='starboard'?320:kd==='logbook'?130:156,
      col=$('#fdp-col>.fdp-files');
    /* (as many as fit share the row, so slides fill it edge to edge) */
    if(W===156&&(d.slides||[]).length>1&&col&&col.clientWidth>400){
      var room=col.clientWidth-46,n=Math.max(1,Math.floor((room+10)/(W+10)));
      W=Math.floor((room+10)/n)-10;
    }
    function draw(from){
      var keep={p:pres,paint:paintSlide,h:miniHNow},to=from+12;
      try{
        if(d!==pres) pres=d;
        miniHNow=Math.round(W*9/16);
        (d.slides||[]).slice(from,to).forEach(function(s,i){
          try{strip.children[from+i].appendChild(miniOf(s));}catch(err){}
        });
      } finally {pres=keep.p;paintSlide=keep.paint;miniHNow=keep.h;}
      if(to<strip.children.length) setTimeout(function(){
        if(strip.isConnected) draw(to);},0);
    }
    (d.slides||[]).forEach(function(s,i){
      var tile=document.createElement('button');
      tile.type='button';
      var picked=fdpPick&&fdpPick.deck===m.deck&&sids[i]
        &&fdpPick.sids.indexOf(sids[i])>=0;
      tile.className='ct-tile fdp-tile'+(picked?' picked':'')
        +(s.hide?' hid':'');
      tile.dataset.i=String(i);tile.dataset.deck=m.deck;
      tile.style.width=W+'px';
      tile.appendChild(fdpEl('span','ct-n',String(i+1)));
      tile.title='Double-click to open. Drag to move';
      tile.addEventListener('pointerdown',function(e){
        if(e.button!==0) return;
        fdpTileDown(e,nm,m.deck,i);
      });
      strip.appendChild(tile);
    });
    draw(0);
    return strip;
  }
  /* Two presses on one slide open it there. Picking redraws the tiles, so
     the second press is on a new tile and no dblclick comes: the presses
     are counted here. It opens after the release, whose click would
     otherwise land on the slide that opened. */
  var fdpTilePress=null;
  function fdpTileTwice(e,nm,deck,i){
    var was=fdpTilePress,at=Date.now(),
      plain=!e.shiftKey&&!e.ctrlKey&&!e.metaKey;
    fdpTilePress=plain?{deck:deck,i:i,at:at}:null;
    if(!plain||!was||was.deck!==deck||was.i!==i||at-was.at>500) return false;
    fdpTilePress=null;
    var x=e.clientX,y=e.clientY;
    window.addEventListener('pointerup',function(u){
      if(Math.abs(u.clientX-x)+Math.abs(u.clientY-y)>8) return;
      setTimeout(function(){
        folderPageClose();projTabShow(nm,'d:'+deck);binderShow(deck,i);},0);
    },{once:true,capture:true});
    return true;
  }
  function fdpTileDown(e,nm,deck,i){
    var sids=folderSids(deck),sid=sids[i];
    if(!sid) return;
    if(fdpTileTwice(e,nm,deck,i)) return;
    var was=fdpPick&&fdpPick.deck===deck?fdpPick.sids.slice():[];
    var anchor=fdpPick&&fdpPick.deck===deck?fdpPick.anchor:sid;
    var on=was.indexOf(sid)>=0;
    var next=was;
    if(e.shiftKey&&was.length){
      var a=sids.indexOf(anchor),lo=Math.min(a<0?i:a,i),hi=Math.max(a<0?i:a,i);
      next=sids.slice(lo,hi+1);
    } else if(e.ctrlKey||e.metaKey){
      next=on?was.filter(function(x){return x!==sid;}):was.concat([sid]);
      anchor=sid;
    } else if(!on){next=[sid];anchor=sid;}
    /* pressed on one already picked: the drag takes all of them; a click
       without a drag picks it alone */
    fdpPick=next.length?{deck:deck,sids:next.sort(function(x,y){
      return sids.indexOf(x)-sids.indexOf(y);}),anchor:anchor}:null;
    var plain=!e.shiftKey&&!e.ctrlKey&&!e.metaKey&&on;
    fdpDragStart(e,{slides:true,deck:deck,sids:fdpPick?fdpPick.sids.slice():[],
      clickAlone:plain?sid:''},(fdpPick?fdpPick.sids.length:0)+' slide'
      +(fdpPick&&fdpPick.sids.length===1?'':'s'),true);
  }
  /* the picked slides as one run (from the first to the last picked) */
  function fdpPickRun(){
    var s=fdpPick.sids;
    return {deck:fdpPick.deck,a:s[0],b:s[s.length-1]};
  }
  /* the picked slides, each stretch of neighbours one run */
  function fdpPickRuns(){
    var sids=folderSids(fdpPick.deck),idx=fdpPick.sids.map(function(s){
      return sids.indexOf(s);}).filter(function(i){return i>=0;})
      .sort(function(a,b){return a-b;});
    var runs=[],st=-1,pv=-2;
    idx.forEach(function(i){
      if(i!==pv+1){
        if(st>=0) runs.push({deck:fdpPick.deck,a:sids[st],b:sids[pv]});
        st=i;
      }
      pv=i;
    });
    if(st>=0) runs.push({deck:fdpPick.deck,a:sids[st],b:sids[pv]});
    return runs;
  }
  function fdpPickBar(nm,b){
    var bar=fdpEl('div','fdp-pick');
    var n=fdpPick.sids.length;
    bar.appendChild(fdpEl('span','fdp-pick-t',n+' slide'+(n===1?'':'s')
      +' picked in “'+fdpShort(fdpPick.deck)+'”'));
    bar.appendChild(fdpBtn('stagger','Add to a custom show','Put the picked '
      +'slides in a custom show',function(bt){fdpShowMenu(nm,b,bt);}));
    bar.appendChild(fdpBtn('forward','Move to…','Move the picked slides to '
      +'another file',function(bt){fdpToMenu(nm,b,bt,false);}));
    bar.appendChild(fdpBtn('copy','Copy to…','Copy the picked slides to '
      +'another file',function(bt){fdpToMenu(nm,b,bt,true);}));
    bar.appendChild(fdpBtn('exit','Clear','Pick none (Esc)',function(){
      fdpPick=null;folderPageDraw();}));
    return bar;
  }
  function fdpShowMenu(nm,b,bt){
    var m=document.createElement('div');m.className='sh-menu sht-menu';
    menuHead(m,'Add the picked slides to');
    (b.shows||[]).forEach(function(s){
      shtMenuRow(m,s.name,function(){
        var runs=fdpPickRuns();
        folderShowEdit(nm,function(r){
          r.shows=r.shows.map(function(x){
            if(x.id!==s.id) return x;
            var c=deep(x);c.runs=c.runs.concat(runs);return c;});
        });
        fdpSay='Added to “'+s.name+'”';
        folderPageDraw();
      });
    });
    shtMenuRow(m,'New custom show',function(){
      folderShowNew(nm,fdpPickRuns());},'','plus');
    overlayMount(bt,m);
  }
  function fdpToMenu(nm,b,bt,copy){
    var m=document.createElement('div');m.className='sh-menu sht-menu';
    menuHead(m,(copy?'Copy':'Move')+' the picked slides to');
    var any=false;
    b.members.forEach(function(x){
      if(x.deck===fdpPick.deck&&!copy) return;
      if(!binderMemberHere(x.deck)) return;
      any=true;
      shtMenuRow(m,binderShort(nm,x),function(){
        fdpSlidesInto(x.deck,null,copy);});
    });
    if(!any){
      var p=fdpEl('div','lk-say','There is no other file in the project');
      m.appendChild(p);
    }
    overlayMount(bt,m);
  }
  /* a file of the project by the name its row has, without the project's */
  function fdpShort(deck){
    var nm=fdpName(),b=binderRec(nm),
      m=b&&b.members.filter(function(x){return x.deck===deck;})[0];
    return m?binderShort(nm,m):deck;
  }
  function fdpSlidesInto(to,before,copy){
    if(!fdpPick) return;
    var from=fdpPick.deck,n=fdpPick.sids.length;
    var why=folderMoveSlides(from,fdpPick.sids,to,before,copy);
    if(why){fdpSay=why;folderPageDraw();return;}
    if(!copy&&from!==to){
      var now=folderMoved.filter(function(x){return !!x;});
      fdpPick=now.length?{deck:to,sids:now,anchor:now[0]}:null;
    }
    if(copy) fdpPick=null;
    fdpSayUndo=true;
    fdpSay=n+' slide'+(n===1?'':'s')+' '+(copy?'copied':'moved')
      +(from===to?' within “':' into “')+fdpShort(to)+'”';
    folderPageDraw();
  }
  /* ---- the custom shows ---- */
  function folderShowNew(nm,runs){
    var b=binderRec(nm);
    if(!b) return;
    var taken={};
    (b.shows||[]).forEach(function(s){taken[s.name.toLowerCase()]=1;});
    var n=1;
    while(taken[('Custom show '+n).toLowerCase()]) n++;
    askText({title:'New custom show',value:'Custom show '+n,ok:'Create',
      what:'Slides from any file in “'+nm+'”, in the order you put them.'},
    function(v){
      v=(v==null)?'':String(v).trim();
      if(!v) return;
      folderShowEdit(nm,function(r){
        r.shows.push({id:folderShowId(r),name:v.slice(0,120),
          runs:deep(runs||[])});
      });
      fdpPick=null;
      fdpSay='Made “'+v+'”'+((runs&&runs.length)?'':': Add slides puts '
        +'slides in it');
      /* the show is seen where it is changed */
      folderShowsOpen();
      folderPageDraw();
    });
  }
  /* ---- Custom shows, on the Present tab ----
     File control is the files; custom shows are made, changed and played
     from Present > Folder > Custom shows, in this dialog (#fsh-dlg, inside
     #deck before the question it asks). Its changes redraw it through
     folderPageDraw, as the page's do. */
  function folderShowsOpen(){
    var nm=fdpName(),d=$('#fsh-dlg');
    if(!nm||!d) return;
    d.hidden=false;
    folderShowsDraw();
    var f=$('#fsh-new');
    if(f) try{f.focus();}catch(e){}
  }
  function folderShowsClose(){
    var d=$('#fsh-dlg');
    if(d) d.hidden=true;
  }
  function folderShowsDraw(){
    var d=$('#fsh-dlg'),body=$('#fsh-body');
    if(!d||d.hidden||!body) return;
    var nm=fdpName(),b=nm&&binderRec(nm);
    if(!b){folderShowsClose();return;}
    var t=$('#fsh-dlg-t');
    if(t) t.textContent='Custom shows in “'+nm+'”';
    var keep=body.scrollTop;
    body.innerHTML='';
    body.appendChild(fdpShows(nm,b));
    body.scrollTop=keep;
  }
  function folderShowsBoot(){
    var d=$('#fsh-dlg');
    if(!d) return;
    ['fsh-close','fsh-done'].forEach(function(id){
      var b=document.getElementById(id);
      if(b) b.addEventListener('click',folderShowsClose);
    });
    var nw=document.getElementById('fsh-new');
    if(nw) nw.addEventListener('click',function(){
      var nm=fdpName();if(nm) folderShowNew(nm,[]);});
    /* its keys are its own: never the slide's, never File control's */
    d.addEventListener('keydown',function(e){
      e.stopPropagation();
      if(e.key==='Escape'){
        var ask=$('#ask-dlg');
        if(ask&&!ask.hidden) return;
        e.preventDefault();folderShowsClose();
      }
    });
  }
  function fdpShows(nm,b){
    var box=fdpEl('div','fdp-shows');
    var shows=b.shows||[];
    if(!shows.length){
      box.appendChild(fdpEl('p','fdp-none','No custom shows yet. A custom '
        +'show is slides from any of these files, in any order. Press New '
        +'custom show.'));
      return box;
    }
    shows.forEach(function(s){box.appendChild(fdpShowCard(nm,b,s));});
    return box;
  }
  function fdpShowCard(nm,b,s){
    var card=fdpEl('div','ct-row fdp-show');
    card.dataset.show=s.id;
    var hd=fdpEl('div','fdp-show-hd');
    hd.innerHTML=bic('stagger');
    var t=fdpEl('span','fdp-show-name',s.name);
    t.title='Double-click to rename the show';
    t.addEventListener('dblclick',function(){fdpShowRename(nm,s);});
    hd.appendChild(t);
    var total=0;
    s.runs.forEach(function(r){
      var d=folderDeck(r.deck);
      if(d) total+=folderRunCount(d,r);});
    hd.appendChild(fdpEl('span','fdp-show-n',total+' slide'+(total===1?'':'s')));
    hd.appendChild(fdpEl('span','deck-spring'));
    hd.appendChild(fdpBtn('play','Present','',function(){
      folderPresent(nm,s.id);}));
    hd.appendChild(fdpBtn('plus','Add slides','Add slides from any file',function(){fdpRunAdd(nm,b,s);}));
    hd.appendChild(fdpBtn('text','Rename','',function(){
      fdpShowRename(nm,s);}));
    hd.appendChild(fdpBtn('minus','Delete','Delete this show. The slides stay',function(){
        askYes({title:'Delete the custom show “'+s.name+'”?',
          what:'The slides stay in their files.',
          ok:'Delete the show',cancel:'Keep the show',danger:true},function(y){
          if(y!==true) return;
          folderShowEdit(nm,function(r){
            r.shows=r.shows.filter(function(x){return x.id!==s.id;});});
          folderPageDraw();
        });
      }));
    card.appendChild(hd);
    var list=fdpEl('div','fdp-runs');
    if(!s.runs.length) list.appendChild(fdpEl('p','fdp-none','No slides yet.'));
    s.runs.forEach(function(r,ri){list.appendChild(fdpRunRow(nm,b,s,r,ri));});
    card.appendChild(list);
    return card;
  }
  function fdpShowRename(nm,s){
    askText({title:'Rename the custom show',value:s.name,ok:'Rename'},
      function(v){
        v=(v==null)?'':String(v).trim();
        if(!v||v===s.name) return;
        folderShowEdit(nm,function(r){
          r.shows=r.shows.map(function(x){
            if(x.id!==s.id) return x;
            var c=deep(x);c.name=v.slice(0,120);return c;});
        });
        folderPageDraw();
      });
  }
  function fdpRunSet(nm,showId,ri,fn){
    folderShowEdit(nm,function(r){
      r.shows=r.shows.map(function(x){
        if(x.id!==showId) return x;
        var c=deep(x);
        if(fn(c.runs)===false) return x;
        return c;
      });
    });
    folderPageDraw();
  }
  function fdpRunAdd(nm,b,s){
    var first=b.members.filter(function(m){
      var d=folderDeck(m.deck);
      return d&&(d.slides||[]).length&&presKind(d)!=='logbook'
        &&presKind(d)!=='notes';})[0]
      ||b.members.filter(function(m){return !!folderDeck(m.deck);})[0];
    if(!first){toast('There are no files with slides in the project yet',6000);
      return;}
    var sids=folderSids(first.deck);
    fdpRunSet(nm,s.id,-1,function(runs){
      runs.push({deck:first.deck,a:sids[0],b:sids[sids.length-1]});});
  }
  function fdpRunRow(nm,b,s,r,ri){
    var row=fdpEl('div','fdp-run');
    row.dataset.show=s.id;row.dataset.at=String(ri);
    var grip=fdpEl('span','ct-grip','⠿');
    grip.title='Drag to change the order';
    grip.addEventListener('pointerdown',function(e){
      fdpDragStart(e,{run:ri,show:s.id},'Slides '+(ri+1));});
    row.appendChild(grip);
    var d=folderDeck(r.deck),sids=d?folderSidsOf(d):[];
    var g=d&&folderRunSpan(d,r);
    /* the file */
    var sel=document.createElement('select');sel.className='pz-sel fdp-run-deck';
    sel.setAttribute('aria-label','From the file');
    b.members.forEach(function(m){
      var o=document.createElement('option');o.value=m.deck;
      o.textContent=binderShort(nm,m);
      if(m.deck===r.deck) o.selected=true;
      sel.appendChild(o);
    });
    if(!b.members.some(function(m){return m.deck===r.deck;})){
      var o2=document.createElement('option');o2.value=r.deck;
      o2.textContent=r.deck+' (not in the project)';o2.selected=true;
      sel.appendChild(o2);
    }
    sel.addEventListener('change',function(){
      var ns=folderSids(sel.value);
      fdpRunSet(nm,s.id,ri,function(runs){
        runs[ri]={deck:sel.value,a:ns[0]||'',b:ns[ns.length-1]||''};
        if(!ns.length) return false;
      });
    });
    row.appendChild(sel);
    /* which slides: a stretch, or one of the file's own custom shows
       (Present > Custom show in that file) */
    var cuts=(d&&d.cuts)||{},ck=Object.keys(cuts);
    if(ck.length){
      var what=document.createElement('select');
      what.className='pz-sel fdp-run-what';
      what.setAttribute('aria-label','Which slides of “'+r.deck+'”');
      var o0=document.createElement('option');o0.value='';
      o0.textContent='Slides';what.appendChild(o0);
      ck.forEach(function(k){
        var o=document.createElement('option');o.value=k;
        o.textContent='Custom show: '+String((cuts[k]&&cuts[k].name)||k);
        if(r.cut===k) o.selected=true;
        what.appendChild(o);
      });
      what.addEventListener('change',function(){
        var all=folderSids(r.deck);
        fdpRunSet(nm,s.id,ri,function(runs){
          runs[ri]=what.value?{deck:r.deck,cut:what.value}
            :{deck:r.deck,a:all[0]||'',b:all[all.length-1]||''};
        });
      });
      row.appendChild(what);
    }
    if(!g){
      row.appendChild(fdpEl('span','ct-warn',r.cut
        ?'That custom show has no slides in “'+r.deck+'”'
        :'Those slides are no longer in “'+r.deck+'”'));
    } else if(r.cut){
      var cn=folderRunCount(d,r);
      row.appendChild(fdpEl('span','fdp-run-n',cn+' slide'+(cn===1?'':'s')));
    } else {
      row.appendChild(fdpEl('span','fdp-run-w','slides'));
      function num(v,which){
        var inp=document.createElement('input');
        inp.type='number';inp.min='1';inp.max=String(sids.length);
        inp.value=String(v+1);inp.className='fdp-run-num';
        inp.setAttribute('aria-label',which==='a'?'From slide':'To slide');
        inp.addEventListener('change',function(){
          var k=Math.max(1,Math.min(sids.length,parseInt(inp.value,10)||1))-1;
          var all=folderSids(r.deck);
          fdpRunSet(nm,s.id,ri,function(runs){
            var x=runs[ri];
            x[which]=all[k];
            var ga=all.indexOf(x.a),gb=all.indexOf(x.b);
            if(ga>gb){var t=x.a;x.a=x.b;x.b=t;}
          });
        });
        return inp;
      }
      row.appendChild(num(g[0],'a'));
      row.appendChild(fdpEl('span','fdp-run-w','to'));
      row.appendChild(num(g[1],'b'));
      /* the first and last of them, small */
      var pv=fdpEl('span','fdp-run-pv'),keep={p:pres,paint:paintSlide,h:miniHNow};
      try{
        if(d!==pres) pres=d;
        [g[0],g[1]].forEach(function(i,k){
          if(k&&g[1]===g[0]) return;
          var f=fdpEl('span','fdp-run-mini');
          try{f.appendChild(miniOf(d.slides[i],30));}catch(err){}
          pv.appendChild(f);
        });
      } finally {pres=keep.p;paintSlide=keep.paint;miniHNow=keep.h;}
      row.appendChild(pv);
      row.appendChild(fdpEl('span','fdp-run-n',(g[1]-g[0]+1)+' slide'
        +(g[1]===g[0]?'':'s')));
    }
    var x=fdpBtn('minus','Remove','Take these slides out of the show',function(){
      fdpRunSet(nm,s.id,ri,function(runs){runs.splice(ri,1);});});
    x.classList.add('fdp-run-x');
    row.appendChild(x);
    return row;
  }
  /* ---- the page's drags: the pointer's own ---- */
  function fdpDragEnd(){
    if(!fdpDrag) return;
    if(fdpDrag.edge) fdpDrag.edge();
    deckEl.classList.remove('fdp-moving-files');
    var g=fdpDrag.ghost;
    if(g&&g.parentNode) g.remove();
    $$('.fdp-drop-before,.fdp-drop-after,.fdp-drop-in,.fdp-drop-at').forEach(
      function(x){x.classList.remove('fdp-drop-before','fdp-drop-after',
        'fdp-drop-in','fdp-drop-at');});
    document.removeEventListener('pointermove',fdpDragMove,true);
    document.removeEventListener('pointerup',fdpDragUp,true);
    fdpDrag=null;
  }
  function fdpDragStart(e,what,words,isTile){
    fdpDragEnd();
    /* one of the ticked files takes the others with it */
    var ks=what.key&&fdpTicks[what.key]?fdpTicked():[];
    if(ks.length>1){
      what={key:what.key,keys:ks};words=ks.length+' files';}
    var ov=$('#deck-folder');
    fdpDrag={what:what,x:e.clientX,y:e.clientY,on:false,words:words,
      dirs:what.key?(what.keys||[what.key]).map(fdpDirOf):null,
      tile:!!isTile,target:null,edge:ov?edgeHold(ov,fdpDragMove):null};
    document.addEventListener('pointermove',fdpDragMove,true);
    document.addEventListener('pointerup',fdpDragUp,true);
    if(!isTile) e.preventDefault();
  }
  /* the folder a row of the list is in: '' for the project's own level */
  function fdpDirOf(key){
    var b=projRec(fdpName())||{},k=key.charAt(0),id=key.slice(2);
    if(k==='p') return projParent(id);
    var x=(k==='d'?b.members||[]:k==='a'?b.albums||[]:b.files||[])
      .filter(function(m){return (k==='d'?m.deck:m.id)===id;})[0]||{};
    return k==='f'?projParent(x.path||''):x.loc||'';
  }
  /* Off every row but on the list's page, from its heads down to a little
     under the last row: the project's own level, so a file can leave its
     folder where no file lies outside one. */
  function fdpDropTop(el,y){
    var page=el.closest('#deck-folder'),list=page&&page.querySelector('.fdp-files');
    if(!list) return null;
    var r=list.getBoundingClientRect();
    if(y<r.top||y>r.bottom+80) return null;
    /* (Large icons show one folder: off its tiles is still that folder) */
    var sec=list.querySelector('.fdp-ig');
    return sec?{el:sec,cls:'fdp-drop-in',dir:sec.dataset.path||''}
      :{el:list,cls:'fdp-drop-in',dir:''};
  }
  function fdpDropAt(x,y){
    var t=fdpDropOn(x,y),was=fdpDrag.dirs;
    /* (what is being dragged is there already: it would go nowhere) */
    return t&&was&&was.every(function(d){return d===t.dir;})?null:t;
  }
  function fdpDropOn(x,y){
    var el=document.elementFromPoint(x,y);
    if(!el||!el.closest) return null;
    var w=fdpDrag.what;
    if(w.key){
      var alb=el.closest('.pjt-album');
      if(alb&&alb.closest('.fdp-files')&&(w.keys||[w.key]).every(function(k){
        return k.indexOf('f:')===0;}))
        return {el:alb,cls:'fdp-drop-in',dir:alb.dataset.key};
      var folder=el.closest('.pjt-dir,.pjt-gen,.pjt-dropzone');
      /* (a folder let go on itself goes nowhere) */
      if(folder&&folder.dataset.key===w.key) return null;
      if(folder&&folder.closest('.fdp-files'))
        return {el:folder,cls:'fdp-drop-in',dir:folder.dataset.path||''};
      var item=el.closest('.fdp-row,.pjt-file');
      if(!item||!item.closest('.fdp-files')) return fdpDropTop(el,y);
      /* on a file: into the folder that one is in, whose row says so */
      var dir=item.classList.contains('pjt-file')
        ?projParent(item.dataset.path||''):(item.dataset.folder||''),
        list=item.closest('.fdp-files');
      return {el:dir?$$('.pjt-dir',list).filter(function(r){
        return r.dataset.path===dir;})[0]||item:list,cls:'fdp-drop-in',dir:dir};
    }
    if(w.row){
      var row=el.closest('.fdp-row');
      if(!row||row.dataset.deck===w.row) return null;
      var r=row.getBoundingClientRect();
      return {el:row,cls:y<r.top+r.height/2?'fdp-drop-before':'fdp-drop-after',
        at:(+row.dataset.at)+(y<r.top+r.height/2?0:1)};
    }
    if(w.run!=null){
      var rr=el.closest('.fdp-run');
      if(!rr||rr.dataset.show!==w.show) return null;
      var b2=rr.getBoundingClientRect();
      return {el:rr,cls:y<b2.top+b2.height/2?'fdp-drop-before':'fdp-drop-after',
        at:(+rr.dataset.at)+(y<b2.top+b2.height/2?0:1)};
    }
    if(w.slides){
      var show=el.closest('.fdp-show');
      if(show) return {el:show,cls:'fdp-drop-in',show:show.dataset.show};
      var tile=el.closest('.fdp-tile');
      if(tile) return {el:tile,cls:'fdp-drop-at',deck:tile.dataset.deck,
        i:+tile.dataset.i};
      var frow=el.closest('.fdp-row');
      if(frow) return {el:frow,cls:'fdp-drop-in',deck:frow.dataset.deck,i:-1};
    }
    return null;
  }
  function fdpDragMove(e){
    if(!fdpDrag) return;
    if(!fdpDrag.on){
      if(Math.abs(e.clientX-fdpDrag.x)+Math.abs(e.clientY-fdpDrag.y)<5) return;
      fdpDrag.on=true;
      if(fdpDrag.what.key) deckEl.classList.add('fdp-moving-files');
      var gh=fdpEl('div','fdp-ghost',fdpDrag.words);
      document.body.appendChild(gh);
      fdpDrag.ghost=gh;
    }
    fdpDrag.ghost.style.left=(e.clientX+12)+'px';
    fdpDrag.ghost.style.top=(e.clientY+10)+'px';
    var t=fdpDropAt(e.clientX,e.clientY);
    var was=fdpDrag.target;
    if(was&&(!t||was.el!==t.el||was.cls!==t.cls)) was.el.classList.remove(was.cls);
    if(t) t.el.classList.add(t.cls);
    fdpDrag.target=t;
    if(fdpDrag.edge) fdpDrag.edge(e);
    e.preventDefault();
  }
  function fdpDragUp(e){
    if(!fdpDrag) return;
    var d=fdpDrag,t=d.target,w=d.what,nm=fdpName();
    var copy=e.ctrlKey||e.metaKey||e.altKey;
    fdpDragEnd();
    if(!d.on){
      /* a click: a slide already picked, picked alone */
      if(w.slides&&w.clickAlone&&fdpPick)
        fdpPick={deck:w.deck,sids:[w.clickAlone],anchor:w.clickAlone};
      if(w.slides) folderPageDraw();
      return;
    }
    /* A completed drag must not activate the file under the pointer. */
    /* ...and only that one click: the next is the reader's own, however
       soon it comes (the timer is for a drag that made none) */
    var eat=function(ev){
      ev.preventDefault();ev.stopImmediatePropagation();
      document.removeEventListener('click',eat,true);
    };
    document.addEventListener('click',eat,true);
    setTimeout(function(){document.removeEventListener('click',eat,true);},0);
    if(!t||!nm) {if(w.slides) folderPageDraw();return;}
    if(w.keys){fdpTickMove(nm,t.dir);return;}
    if(w.key){
      if(projMoveTo(nm,w.key,t.dir)&&t.dir) pjtShutSet(nm,t.dir,false);
      folderPageDraw();return;
    }
    if(w.row){binderMoveTo(nm,w.row,t.at);folderPageDraw();return;}
    if(w.run!=null){
      fdpRunSet(nm,w.show,w.run,function(runs){
        var to=t.at;
        if(to===w.run||to===w.run+1) return false;
        var x=runs.splice(w.run,1)[0];
        runs.splice(to>w.run?to-1:to,0,x);
      });
      return;
    }
    if(w.slides){
      if(t.show){
        var runs=fdpPick?fdpPickRuns():[];
        folderShowEdit(nm,function(r){
          r.shows=r.shows.map(function(x){
            if(x.id!==t.show) return x;
            var c=deep(x);c.runs=c.runs.concat(runs);return c;});
        });
        fdpSay='Added '+w.sids.length+' slide'+(w.sids.length===1?'':'s')
          +' to the show';
        folderPageDraw();
        return;
      }
      var before='';
      if(t.i>=0){
        var ts=folderSids(t.deck);
        before=ts[t.i]||'';
      }
      if(t.deck===w.deck&&!copy&&w.sids.indexOf(before)>=0){
        folderPageDraw();return;}
      fdpSlidesInto(t.deck,before||null,copy);
    }
  }
  /* the open page follows the folder: a member added or renamed, a show
     changed from a menu (binderEdit calls) */
  function folderPageFollow(){
    setTimeout(function(){
      if(!$('#deck-folder')) return;
      /* a folder with none of its files here keeps its page */
      var alone=fdpFor&&!binderOn()&&!folderHasHere(fdpFor);
      if(deckEl.hidden||(!binderOn()&&!alone)) folderPageClose();
      else if(!fdpDrag) folderPageDraw();
    },0);
  }
  function folderPageLive(){
    if($('#deck-folder')&&!fdpDrag) folderPageDraw();
  }
  /* ---- Home's hooks (app.js renderWelcomeFolders, the rows' badges) ---- */
  function folderList(){
    var seen={},out=[],times=deckMetaAll();
    var pins=(typeof pinnedPresentationNames==='function')
      ?pinnedPresentationNames():[];
    savedNameList().concat(draftNames()).forEach(function(n){
      if(seen[n]) return;
      seen[n]=1;
      var f=presFacts(n);
      if(!f||f.kind!=='binder') return;
      var ms=f.members||[],disk=folderDiskName(n);
      /* a project was last used when any file in it was */
      var ed=0,op=0;
      [n].concat(ms).forEach(function(k){
        var t=times[k]||{};
        ed=Math.max(ed,+t.edited||0);op=Math.max(op,+t.opened||0);});
      /* and its pictures and references */
      var rec=binderRec(n),other=(rec&&rec.files)?rec.files.length:0;
      out.push({name:n,files:ms.length,pinned:pins.indexOf(n)>=0,
        at:Math.max(op,ed),
        words:(ms.length+other)+' file'+(ms.length+other===1?'':'s')+', '
          +(ed?'edited '+histWhen(ed)+', ':op?'opened '+histWhen(op)+', ':'')
          +(disk?'saved in '+disk:deckWhere(n).kind==='project'
            ?deckWhere(n).text:'in this browser')});
    });
    /* pinned first, then by name */
    return out.sort(function(a,b){
      return (b.pinned-a.pinned)||nameCmp(a.name,b.name);});
  }
  /* Every file kept in a project, for Home's lists. Home lists only the
     twelve files opened last, so a notes page only ever opened inside its
     project would be missing. This returns each file of each project this
     browser holds, as presentationSummary has it, with `proj`, the
     project's name; the row shows it (app.js homeDeckRow). */
  function folderFiles(){
    var out=[],seen={};
    var pins=(typeof pinnedPresentationNames==='function')
      ?pinnedPresentationNames():[];
    folderList().forEach(function(f){
      var b=binderRec(f.name);
      if(!b) return;
      b.members.forEach(function(m){
        if(!m||!m.deck||seen[m.deck]||!binderMemberHere(m.deck)) return;
        var p=presentationSummary(m.deck);
        if(!p||p.binder) return;
        seen[m.deck]=1;
        p.proj=f.name;
        p.pinned=pins.indexOf(m.deck)>=0;
        out.push(p);
      });
    });
    return out.sort(function(a,b){return (b.at||0)-(a.at||0);});
  }
  /* ...and every file of its own kept here, after them: Home's Recent holds
     the twelve opened last, and a thirteenth is still a file. A
     notebook's own presentations are its notebook's. */
  function homeFiles(){
    var out=folderFiles(),seen={},pins=pinnedPresentationNames();
    out.forEach(function(p){seen[p.name]=1;});
    libraryRows().forEach(function(p){
      if(p.binder||p.view||p.whereKind==='notebook'||seen[p.name]
         ||(typeof gdScratchIs==='function'&&gdScratchIs(p.name))) return;
      p.pinned=pins.indexOf(p.name)>=0;
      out.push(p);
    });
    return out.sort(function(a,b){return (b.at||0)-(a.at||0);});
  }
  function folderOpenNamed(nm,member){
    var b=binderRec(nm);
    if(!b) return;
    var here=b.members.filter(function(m){return binderMemberHere(m.deck);});
    if(!here.length){
      /* nothing of it in this browser: the files are on disk; an empty
         project opens as itself, ready for its first file */
      binderCtx=null;
      if(b.members.length) folderPageAlone(nm);
      else projEmptyHand(nm);
      return;
    }
    if(member&&!binderMemberHere(member)) binderOpen(nm);
    else projOpenOn(nm,member);
  }
  /* the Present tab's Folder group: every file, and the custom shows */
  function folderShowsMenu(bt){
    var nm=binderOn();
    if(!nm) return;
    var b=binderRec(nm),m=document.createElement('div');
    m.className='sh-menu sht-menu';
    var shows=b.shows||[];
    shows.forEach(function(s){
      shtMenuRow(m,'Present “'+s.name+'”',function(){
        folderPresent(nm,s.id);},'','present');
    });
    if(shows.length) menuLine(m);
    shtMenuRow(m,'New custom show',function(){folderShowNew(nm,[]);},'',
      'plus');
    if(shows.length)
      shtMenuRow(m,'Change the custom shows',function(){folderShowsOpen();},
        '','settings');
    overlayMount(bt,m);
  }
  /* the folder's doors on the ribbon and in File, there only in a folder */
  function folderDoorsSync(){
    var bn=binderOn()||($('#deck-folder')&&fdpFor)||'';
    var grp=bn&&(binderRec(bn)||{}).group;
    var on=!!bn&&!grp,changed=false,regrp=false;
    /* the File control tab, its buttons and the project's own shows exist
       only while the File control page is up: a file on screen is
       presented by itself */
    var page=on&&!!document.getElementById('deck-folder'),
      any=page&&pjfAny(bn);
    ['pr-folder','pr-look','pr-share','fc-new','fc-files','fc-folder',
     'fc-set-open','fc-set-secs','fc-set-fold','mi-fsave']
      .forEach(function(id){
      var e=document.getElementById(id);
      var mine=/^(fc-|pr-)/.test(id),
        none=id==='pr-folder'?!folderShows(bn)
          :/^pr-(look|share)$/.test(id)&&!any;
      var off=!(mine?page:on)||(id==='mi-fsave'&&!window.showDirectoryPicker)
        /* ...and never a group the open file's kind has put away (a
           logbook is not presented), nor the project's own shows with
           nothing in it to show */
        ||!!(e&&typeof kindHides==='function'&&kindHides(e))
        ||none;
      if(e&&e.hidden!==off){e.hidden=off;changed=true;}
      /* the controls too: a group is shown whenever a control in it is
         (syncRibbonGroups), so a hidden group alone came back */
      if(e&&e.classList.contains('rbn-grp')) $$('button,input',e)
        .forEach(function(b){
        var o=!(mine?page:on)||(id.indexOf('pr-')===0&&off);
        if(b.hidden!==o){b.hidden=o;regrp=true;}
      });
    });
    if(regrp&&typeof syncRibbonGroups==='function') syncRibbonGroups();
    if(page){fcSetSync();pjLookSync();}
    deckEl.classList.toggle('proj-noshow',page&&!any);
    /* Present, with the page up, shows the project (pjShowStart) */
    var pl=document.getElementById('dc-play');
    if(pl){
      if(!pl.dataset.tip0) pl.dataset.tip0=kindTipNow(pl);
      var tip=page?'Show this project full screen':pl.dataset.tip0;
      if(kindTipNow(pl)!==tip){pl.removeAttribute('data-tip');pl.title=tip;}
      pl.dataset.kbd=page?'F5':'Shift+F5';
    }
    /* Join into one, with two files it can join */
    var jn=document.getElementById('pz-join');
    if(jn&&page){
      var jo=folderJoinable(bn).length<2;
      if(jn.hidden!==jo){jn.hidden=jo;rbnRegroupFor(jn);}
    }
    /* where the project is saved, on the button that changes it (none in a
       browser that writes no folder: File downloads it as one file) */
    var sf=document.getElementById('fc-save-folder');
    if(sf&&page&&!window.showDirectoryPicker&&!sf.hidden){
      sf.hidden=true;rbnRegroupFor(sf);}
    if(sf&&on){
      var at=folderDiskName(bn);
      sf.title=at?'Saved in '+at+'. Click to choose another folder'
        :'Save this project into a folder on this computer';
    }
    /* the folder's Copy every file in: there only with something linked
       (a greyed button waiting for a link is no use) */
    var ca=document.getElementById('fc-copyall');
    if(ca&&on){
      var lk=(binderRec(bn)||{members:[]}).members.some(function(m){
        return !m.own&&!folderIsOne(m.deck)&&binderMemberHere(m.deck);});
      if(ca.hidden===lk){ca.hidden=!lk;rbnRegroupFor(ca);}
    }
    var fs=document.getElementById('mi-fsave');
    if(fs&&on){
      var disk=folderDiskName(bn);
      var w=disk?'Save the project “'+bn+'” again':'Save the project “'+bn
        +'” to this computer';
      if(fs.textContent!==w) fs.textContent=w;
    }
    /* the File control tab is in the strip only while its page is up:
       the strip is drawn on a change of tab, so it is told here;
       standing on it as the page goes, Home */
    var ft=document.getElementById('rbn-tab-folder');
    if(ft&&typeof syncTabStrip==='function'){
      if(!page&&typeof activeTab==='function'
         &&fdpTab(activeTab())
         &&typeof setTab==='function') setTab('home',true);
      if(page&&activeTab()==='present'&&!tabHasContent('present'))
        setTab('folder',true);
      syncTabStrip();
    }
    if(changed&&typeof fitEditRibbon==='function') fitEditRibbon();
  }
  function folderBoot(){
    fcSetBoot();
    /* the project's show: its row's two doors */
    var pf=document.getElementById('psb-files');
    if(pf) pf.addEventListener('click',function(){pjShowBack();});
    var pe=document.getElementById('psb-end');
    if(pe) pe.addEventListener('click',function(){pjShowEnd();});
    pjLookBoot();
    var fa=document.getElementById('pr-fall');
    if(fa) fa.addEventListener('click',function(){
      var nm=binderOn();if(nm) folderPresent(nm,'');});
    var fsh=document.getElementById('pr-fshows');
    if(fsh) fsh.addEventListener('click',function(e){
      e.stopPropagation();setTimeout(function(){folderShowsMenu(fsh);},0);});
    var pj=document.getElementById('pz-join');
    if(pj) pj.addEventListener('click',function(){
      var nm=binderOn();if(nm) folderJoin(nm);});
    var ms=document.getElementById('mi-fsave');
    if(ms) ms.addEventListener('click',function(){
      var nm=binderOn();if(nm) folderSaveDisk(nm);});
    /* the File control tab: a new file of each kind, one of yours in,
       every file outside brought in */
    [['fc-new-pres',function(nm){projNewIn(nm,pjtHereDir(),'presentation');}],
     ['fc-new-log',function(nm){projNewIn(nm,pjtHereDir(),'logbook');}],
     ['fc-new-star',function(nm){projNewIn(nm,pjtHereDir(),'starboard');}],
     ['fc-new-notes',function(nm){projNewIn(nm,pjtHereDir(),'notes');}],
     ['fc-new-album',function(nm){albNew(nm,pjtHereDir());}],
     ['fc-new-folder',function(nm){projNewFolder(nm,pjtHereDir());}],
     ['fc-upload',function(nm){projUploadAsk(nm,pjtHereDir());}],
     ['fc-save-folder',function(nm){folderSaveInto(nm);}],
     ['fc-open',function(nm){binderAddDialog(nm,'open');}]]
      .forEach(function(x){
        var b=document.getElementById(x[0]);
        if(b) b.addEventListener('click',function(){
          var nm=binderOn()||fdpName();
          if(nm){if(!binderOn()) binderCtx={name:nm};x[1](nm);}});
      });
    /* the Selected group: the ticked files */
    [['fc-sel-open',function(nm){fdpTickOpen(nm);}],
     ['fc-sel-copy',function(nm){fdpTickCopy(nm);}],
     ['fc-sel-dup',function(nm){fdpTickDup(nm);}],
     ['fc-sel-del',function(nm){fdpTickDelete(nm);}],
     ['fc-sel-group',function(nm){fdpTickGroup(nm);}],
     ['fc-sel-move',function(nm,b){fdpTickMoveMenu(nm,b);}]]
      .forEach(function(x){
        var b=document.getElementById(x[0]);
        if(b) b.addEventListener('click',function(e){
          e.stopPropagation();
          var nm=fdpName();
          if(nm) x[1](nm,b);
        });
      });
    var ca=document.getElementById('fc-copyall');
    if(ca) ca.addEventListener('click',function(){
      var nm=binderOn(),b=nm&&binderRec(nm);
      if(b) folderCopyIn(nm,b.members.map(function(m){return m.deck;}));
    });
    /* Home's Sections: the section on screen, a new presentation */
    var tf=document.getElementById('hm-tofile');
    if(tf) tf.addEventListener('click',folderMakeHere);
    folderShowsBoot();
    if(!window.SemApp) return;
    window.SemApp.deckFolders=folderList;
    window.SemApp.deckProjectFiles=homeFiles;
    window.SemApp.deckRename=deckRenameAsk;
    window.SemApp.deckDuplicate=function(nm,then){
      if(fileDuplicate(nm)&&then) then();};
    window.SemApp.deckFolderOf=folderOf;
    window.SemApp.deckFolderOpen=folderOpenNamed;
    window.SemApp.deckOpenFolderDir=function(h){
      folderOpenDir(h).catch(function(e){
        toast('Could not open the folder: '+((e&&e.message)||e),8000);});
    };
    /* Home's folder rows: rename and delete, each asked first */
    window.SemApp.deckFolderRename=function(nm,then){
      askText({title:'Rename the project “'+nm+'”',value:nm,ok:'Rename',
        check:renameCheck(nm)},
        function(v){
          v=(v==null)?'':String(v).trim();
          if(!v||v===nm) return;
          var why=renamePresByName(nm,v);
          if(typeof why==='string') toast(why,6000);
          if(then) then(v);
        });
    };
    window.SemApp.deckFolderDelete=function(nm,then){
      askDeleteDeck(nm,function(){deletePresByName(nm);if(then) then();});
    };
    window.SemApp.deckFolderNew=function(){
      /* the new project is the one in hand at once, empty, on File
         control */
      folderNew(null,function(v){projEmptyHand(v);});
    };
  }
  /* A file of Home's list or the library renamed: a project's under the
     name it has there */
  function deckRenameAsk(nm,then){
    var bn=folderOf(nm)[0],m=bn&&((binderRec(bn)||{}).members||[])
      .filter(function(x){return x.deck===nm;})[0];
    if(m) fdpRename(bn,m,then); else pjRenameDeck(nm,then);
  }
  /* A file copied where it is kept: one of a project's own beside it in the
     project, any other among the files of this browser. Answers with the
     copy's name, or '' with the reason said. */
  function fileDuplicate(nm){
    var bn=fileOwnProject(nm);
    return bn?projDupDeck(bn,nm):duplicatePresentation(nm);
  }
  function fileOwnProject(nm){
    return folderOf(nm).filter(function(bn){
      return ((binderRec(bn)||{}).members||[]).some(function(m){
        return m.deck===nm&&m.own;});})[0]||'';
  }
  function folderHasHere(nm){
    var b=binderRec(nm);
    return !!(b&&b.members.some(function(m){return binderMemberHere(m.deck);}));
  }
  /* a folder none of whose files is in this browser -- its
     group.junoview.html opened by itself, the files left in its directory
     -- opens on its page all the same, which says so and has Open the
     folder… to bring them in (the editor is opened under it) */
  function folderPageAlone(nm){
    binderCtx=null;
    projEditorUnder(nm);
    setTimeout(function(){
      if($('#deck-folder')) folderPageClose();
      folderPage(nm);
    },0);
  }
  /* a folder opened from a door (Home, the library, a file) lands on its
     page: once the editor is up and the folder's member is on screen */
  /* `keep`: not a project being opened -- the page was up and should stay
     (a file deleted from it: true), or the project was open already and is
     gone back to, its open files still its tabs ('back') */
  function folderPageSoon(nm,keep,tabs){
    /* A project opened shows File control, never the file the editor loaded
       under it: that file is veiled from now, in the same task as it was
       opened (so it is never painted), until the page is up. */
    if(keep!==true) deckEl.classList.add('pj-veil');
    setTimeout(function(){
      try{
        /* the file loaded under the page is no tab of its own */
        if(tabs) projTabsSet(nm,tabs);
        folderPageNow(nm,keep);
      }
      finally{projPageNext='';deckEl.classList.remove('pj-veil');}
    },0);
  }
  function folderPageNow(nm,keep){
    var page=projPageNext,up=fdpWas===nm;
    fdpWas='';
    if(binderOn()!==nm||deckEl.hidden||$('#bnd-pick')) return;
    /* A project opens on File control, with no file open, or on the page
       its address names. */
    if(typeof projOpenBare==='function'&&projRec(nm)){
      if(page&&keep!==true){
        projTabShow(nm,page);
        if(up) folderPage();
      } else if(keep==='back') projEmptyOpen(nm);
      else if(!keep) projOpenBare(nm);
      else if($('#deck-folder')&&fdpFor===nm) folderPageDraw();
      return;
    }
    /* the page already up for another folder shows this one */
    if($('#deck-folder')){
      if(fdpFor!==nm){fdpPick=null;folderPageDraw();}
      return;
    }
    folderPage();
  }
  /* a folder renamed keeps its directory and what it said of it */
  function folderRenamed(old,nm){
    folderUndoNames(old,nm);
    if(fdpFor===old) fdpFor=nm;
    var d=folderDiskName(old);
    if(d){folderDiskSet(old,'');folderDiskSet(nm,d);}
    /* ...and the settings its folder was last written whole with */
    var form=folderFormOf(old);
    folderFormSet(old,'');folderFormSet(nm,form);
    if(folderDirs[old]){folderDirs[nm]=folderDirs[old];delete folderDirs[old];}
    idbGet(folderDirKey(old)).then(function(h){
      if(!h) return;
      idbPut(folderDirKey(nm),h).catch(function(){});
      idbDel(folderDirKey(old)).catch(function(){});
    }).catch(function(){});
    if(folderPlay&&folderPlay.folder===old) folderPlay.folder=nm;
  }
  /* the folders a file is in, by name (Home's badge, the file's menu) */
  function folderOf(name){
    var out=[];
    savedNameList().concat(draftNames()).forEach(function(bn){
      if(out.indexOf(bn)>=0) return;
      var f=presFacts(bn);
      if(!f||f.kind!=='binder') return;
      /* presFacts keeps a folder's members as their names */
      if((f.members||[]).indexOf(name)>=0)
        out.push(bn);
    });
    return out;
  }
