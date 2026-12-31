/* 57z3-project-visit.js: a project somebody shared, shown and not kept.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- A shared project, visited ----
     A project of the site's (68-learn.js) or one behind a link (60h) opens
     as the project's show (57z2): File control as people see it, its files
     played or read, and nothing to change. It is not put among the
     reader's own files. Copy to my files, in the row under the page, does
     that and opens the copy.

     What is visited is in this page's memory and nowhere else. Its names
     end in visitMark(), two characters drawn as nothing, so none of them
     is the name of a file of the reader's. Each door to a store asks here
     first: what has the mark in its key or its value is held in `kept`
     for as long as the visit lasts (visitPut, for localStorage and
     sessionStorage), or is not written at all (draftSet, idbPut and
     mediaPut, embSaveSoon). A reload of the address is the visit again. */
  /* {nm: the project's name here, from: {id: the site's} or {u: the address
     of its file}, ids: {a file's name here: its id on the site}, pf: {a
     project file's id here: its own}, kept, emb, med: what is held for it
     in the stores' place, blobs: its pictures' ids here, was, cur: the
     reader's file that was in hand, and its slide; and what a copy is made
     from} */
  var visitSt=null;
  var visitTaking=false;     /* its files are being read in (normPres) */
  var visitHolds=false;      /* the address waits for a move to end */
  function visitMark(){return '\u2060\u2060';}
  function visitHas(s){return String(s).indexOf(visitMark())>=0;}
  function visitIs(name){
    var m=visitMark();
    return typeof name==='string'&&name.slice(-m.length)===m;
  }
  function visitPlain(name){return String(name).split(visitMark()).join('');}
  function visitOn(){return !!visitSt;}
  /* is the file in the editor's hands a visited one? */
  function visitHeld(){return !!pres&&visitIs(pres.name);}
  function visitTakes(){return visitTaking;}

  /* ---- What does not reach a store ----
     True: held here, and not to be written. */
  function visitPut(k,v){
    var mine=visitHas(k)||visitHas(v);
    if(visitSt){
      if(mine) visitSt.kept[k]=String(v); else delete visitSt.kept[k];}
    return mine;
  }
  function visitGot(k){
    return visitSt&&Object.prototype.hasOwnProperty.call(visitSt.kept,k)
      ?visitSt.kept[k]:null;
  }
  /* true: `k` was the visit's own, and is gone. The reader's stays. */
  function visitDrop(k){
    var had=visitGot(k)!=null;
    if(had) delete visitSt.kept[k];
    return had;
  }
  /* A figure's copy and a clip: known by the thing itself and not by its
     key, since the reader's own may come to stand there. */
  function visitEmb(key){
    if(!visitTaking||!visitSt) return false;
    visitSt.emb[key]=EMBED[key];
    return true;
  }
  function visitEmbIs(key){
    return !!visitSt&&!!EMBED[key]&&visitSt.emb[key]===EMBED[key];}
  function visitMedia(key,rec){
    if(!visitSt||!(visitTaking||visitHeld())) return false;
    visitSt.med[key]=rec;
    return true;
  }

  /* ---- Taken in ---- */
  /* PURE: the names a project's files have in a visit, {the file's: here}.
     One called after its project ("Climate - Notes") stays so called, and
     is shown by its own part of the name (binderShort). */
  function visitNames(pn,names){
    var m=visitMark(),out={};
    names.forEach(function(n){
      out[n]=(n.indexOf(pn+' - ')===0?pn+m+n.slice(pn.length):n)+m;});
    out[pn]=pn+m;
    return out;
  }
  /* PURE: a project's record under those names. One it names that is not
     among its files is marked too: it is never a file of the reader's. */
  function visitRec(b,to){
    function nm(n){
      return Object.prototype.hasOwnProperty.call(to,n)?to[n]:n+visitMark();}
    b=deep(b);
    b.name=to[b.name];
    b.members.forEach(function(m){m.deck=nm(m.deck);delete m.src;});
    b.at=b.at?nm(b.at):'';
    (b.shows||[]).forEach(function(s){
      s.runs.forEach(function(r){r.deck=nm(r.deck);});});
    delete b.gone;delete b.folder;
    return b;
  }
  /* PURE: the notes page each linked note of a file is on (an object's
     `note.p`), under its name here: it follows that note, and not one of
     the reader's */
  function visitNoted(x,nm){
    if(!x||typeof x!=='object') return;
    if(x.note&&x.note.id&&x.note.p) x.note.p=nm(x.note.p);
    Object.keys(x).forEach(function(k){visitNoted(x[k],nm);});
  }
  /* the files of `list` and their project's record `rec`, as `v` holds
     them. Every name in them is theirs, every figure the copy the file
     carries, every picture of the project one kept for the visit. */
  function visitTake(v,rec,list){
    var b=binderNorm(rec),decks=list.filter(function(p){
        return p&&p!==rec&&Array.isArray(p.slides)&&p.kind!=='binder';}),
      to=visitNames(b.name,decks.map(function(p){
        return String(p.name||'presentation');})),ids={},got={};
    function nm(n){
      return Object.prototype.hasOwnProperty.call(to,n)?to[n]:n+visitMark();}
    v.nm=to[b.name];v.pf={};
    (b.files||[]).forEach(function(f){
      var id=('v_'+f.id).slice(0,40);
      ids[f.id]=id;v.pf[id]=f.id;
      if(!f.data) return;
      projBlobs[id]=got[f.id]=f.data;v.blobs.push(id);
      delete f.data;
    });
    folderRecIds(b,ids);
    DRAFTS[v.nm]=JSON.stringify(visitRec(b,to));
    visitTaking=true;
    try{
      decks.forEach(function(p){
        projRefsSwap(p,got);
        projEachImage(p,function(a){if(ids[a.pf]) a.pf=ids[a.pf];});
        delete p.live;            /* no notebook of the reader's draws it */
        var d=normPres(p);
        d.name=nm(d.name);
        Object.keys(d.sections||{}).forEach(function(k){
          var l=d.sections[k].link;if(l) l.deck=nm(l.deck);});
        if(d.col) d.col.name=nm(d.col.name);
        if(d.group) d.group=d.group.map(nm);
        visitNoted(d.slides,nm);
        DRAFTS[d.name]=JSON.stringify(d);
      });
    } finally {visitTaking=false;}
  }

  /* ---- Opened, and moved about in ---- */
  /* `rec`: the project's record, in `list` with its files. `part` and
     `slide`: what its address says after the project (visitGo). All of it
     is one task, so nothing half open is ever painted. */
  function visitOpen(v,rec,list,part,slide){
    visitHolds=true;
    try{
      if(!deckEl.hidden) closeDeck();
      visitSweep();
      flushDraftWrite();
      v=visitSt=Object.assign({kept:{},emb:{},med:{},blobs:[],
        was:(pres&&pres.name)||'',cur:cur},v);
      visitTake(v,rec,list);
      /* the file loaded under its page is an empty one of its own */
      DRAFTS[visitMark()]=JSON.stringify({name:visitMark(),
        slides:[emptySlide()]});
      binderAlone='';
      binderCtx={name:v.nm,under:visitMark()};
      loadPresentation(visitMark());
      cur=0;activePane=-1;selAnnot=null;selSet=[];
      openDeck('edit');
      projOpenBare(v.nm);
      showWin=true;
      pjShowStart(v.nm);
      visitGo(part,slide);
    } catch(e){
      if(deckEl.hidden) visitSweep(); else closeDeck();
      throw e;
    } finally {visitHolds=false;}
    if(APP.updateHash) APP.updateHash();
  }
  /* is the project from there the one on screen? */
  function visitAt(from){
    var v=visitSt;
    return !!v&&!deckEl.hidden&&binderOn()===v.nm
      &&(from.id?v.from.id===from.id:!!from.u&&v.from.u===from.u);
  }
  /* What its address says after the project: a file, by its id on the site
     or its name, or ~ and the key of any other tab. '' is File control. */
  function visitPart(key){
    var v=visitSt,n=key.slice(2),k=key.slice(0,2);
    if(k==='d:'&&v.ids&&v.ids[n]) return v.ids[n];
    n=visitPlain(k==='f:'?(v.pf||{})[n]||n:n);
    return k==='d:'&&n.charAt(0)!=='~'?n:'~'+k+n;
  }
  function visitKey(part){
    var v=visitSt,b=binderRec(v.nm),note=/^~(n:[^:]*:)([\s\S]+)$/.exec(part);
    if(!part||!b) return '';
    if(note) return b.members.filter(function(m){
      return visitPlain(m.deck)===note[2];}).map(function(m){
      return note[1]+m.deck;})[0]||'';
    return b.members.map(function(m){return 'd:'+m.deck;})
      .concat((b.files||[]).map(function(f){return 'f:'+f.id;}),
        (b.albums||[]).map(function(a){return 'a:'+a.id;}),['g:images'])
      .filter(function(k){return visitPart(k)===part;})[0]||'';
  }
  function visitGo(part,slide){
    var v=visitSt,key=visitKey(part||''),was=visitHolds;
    visitHolds=true;
    try{
      if(!key||!projTabKeyOk(binderRec(v.nm),key)){
        if(!$('#deck-folder')) pjShowBack();
      } else if(key==='d:'+pres.name&&mode==='view'&&!projUp()){
        if(slide!=null&&cur!==slide) window.SemApp.deckGo(slide);
      } else if(projPageKey!==key){
        if(slide!=null) pjShowSt.at={key:key,slide:slide};
        projTabShow(v.nm,key);
      }
    } finally {visitHolds=was;}
    if(!was&&APP.updateHash) APP.updateHash();
  }
  /* where the visit stands, for the address and the window's title
     (deckWhere) */
  function visitWhere(){
    var v=visitSt;
    if(!v||deckEl.hidden||binderOn()!==v.nm) return null;
    var up=!!$('#deck-folder')||projPageKey==='empty',
      key=up?'':projPageKey||'d:'+pres.name,
      base=v.from.id?'#/learn/'+v.from.id:wlHash(v.from.u),
      name=binderShort(v.nm,{deck:key.slice(2)});
    if(key&&key.indexOf('d:')!==0) name=projTabWords(v.nm,key).name;
    return {name:v.nm,title:visitPlain(key?name:v.nm),
      hash:base+(key?(v.from.id?'/':'#')+encodeURIComponent(visitPart(key)):'')
        +(key&&!projPageKey?'/s'+(cur+1):'')};
  }

  /* ---- Over ----
     The editor closed, or another file on screen: what was held is let go,
     and the editor has the reader's own file in hand again. */
  function visitSweep(){
    var v=visitSt;
    if(!v) return;
    if(visitHeld()) cancelDraftWrite();
    if(binderCtx&&visitIs(binderCtx.name)) binderCtx=null;
    visitSt=null;
    if(visitHeld()){
      loadPresentation(v.was);
      cur=pres.name===v.was
        ?Math.max(0,Math.min(v.cur,(pres.slides||[]).length-1)):0;
      activePane=-1;selAnnot=null;selSet=[];
    }
    Object.keys(DRAFTS).filter(visitIs).forEach(function(n){
      histForget(n);
      delete DRAFTS[n];draftReadMemo.delete(n);
      delete presFactsMemo[n];delete draftOkMemo[n];delete editedDecks[n];
    });
    Object.keys(v.emb).forEach(function(k){
      if(EMBED[k]!==v.emb[k]) return;
      delete EMBED[k];delete embItems[k];delete embWeak[k];
      dropFrameCache(k);
    });
    Object.keys(v.med).forEach(function(k){
      if(mediaStore()[k]!==v.med[k]) return;
      delete mediaStore()[k];
      if(MEDIA_URL[k]) URL.revokeObjectURL(MEDIA_URL[k]);
      delete MEDIA_URL[k];
    });
    v.blobs.forEach(function(id){delete projBlobs[id];});
    if(visitIs(pjfAt.nm)) pjfAt={nm:'',key:'',top:0};
  }
  /* its show let go (pjShowDrop): it is over, unless the show of the next
     one has begun by then */
  function visitSoon(){
    if(visitSt) setTimeout(function(){
      if(visitSt&&!pjShowOn()) visitSweep();},0);
  }
  /* Escape on File control, or full screen left. A visit has no editor to
     go back to: it goes on in the window. */
  function visitStay(){
    showWin=true;
    try{
      if(document.fullscreenElement)
        document.exitFullscreen().catch(function(){});
      showFreeEsc();
    }catch(e){}
    pjShowLaid();
  }

  /* ---- A copy among the reader's own files ---- */
  /* the copy made before, if it is still here: its name, or '' */
  function visitMine(){
    var v=visitSt,all;
    if(!v) return '';
    if(v.from.id) return (learnHad(v.from.id)||{}).n||'';
    all=deckMetaAll();
    return Object.keys(all).filter(function(n){
      return all[n]&&all[n].came&&all[n].came.u===v.from.u&&folderIsOne(n);
    })[0]||'';
  }
  /* The visit ends as its copy opens, on File control, where everything can
     be changed. Back is the visit again. */
  function visitCopy(){
    var v=visitSt,mine=visitMine(),asked;
    if(!v) return;
    function left(){visitHolds=true;closeDeck();}
    function done(){
      visitHolds=false;
      if(APP.updateHash) APP.updateHash();
    }
    if(mine||v.from.id){
      left();
      try{
        projOpenOn(mine||learnTakeProject(v));
        if(!mine) toast('Copied to your files. Change what you like',6000);
      } catch(e){toast(deckOpenFail('',e),9000);}
      done();
      return;
    }
    /* (a project of that name here already is asked about first, and with
       Cancel the visit goes on) */
    try{asked=importDeckTextAsk(v.txt,wlFile(v.from.u),left);}
    catch(e){done();toast(deckOpenFail('',e),9000);return;}
    Promise.resolve(asked).then(function(got){
      var bn=binderOn();
      done();
      if(!got||!bn||visitIs(bn)) return;
      deckMetaSet(bn,{came:{u:v.from.u,at:Date.now()}});
      toast('Copied to your files. Change what you like',6000);
    },function(e){done();toast(deckOpenFail('',e),9000);});
  }
  /* The row under the page (pjShowDraw), in a visit: Copy to my files and
     Home where a show of the reader's own has End show. `key`: the tab on
     screen, '' for File control. */
  function visitRow(key){
    var on=visitOn(),c=$('#psb-copy'),h=$('#psb-home'),mine;
    $('#proj-showbar').classList.toggle('is-visit',on);
    $('#psb-end').hidden=on;
    c.hidden=!on;h.hidden=!on||!(APP.mode==='web'||APP.mode==='app');
    if(!on) return;
    if(APP.updateHash) APP.updateHash();   /* what is on screen, in it */
    mine=visitMine();
    c.querySelector('span').textContent=mine?'Open my copy':'Copy to my files';
    c.title=mine?'Open the copy you made, where you can change it'
      :'Make a copy of your own, which you can change';
    if(visitSt.ids&&key.indexOf('d:')===0&&visitSt.ids[key.slice(2)])
      learnCount(visitSt.ids[key.slice(2)]);
  }
  /* where it is from, under its name on the page (pjfDraw) */
  function visitSay(){
    return visitSt&&visitSt.from.u?'From '+wlHost(visitSt.from.u):'';}
  function visitBoot(){
    $('#psb-copy').addEventListener('click',function(){visitCopy();});
    $('#psb-home').addEventListener('click',function(){
      if(APP.goHome) APP.goHome(true);});
  }
