/* 57x-windows.js: one project open in two windows.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- One project, two windows ----
     Without the measures below, two pages of one browser go wrong:
       - every window keeps the drafts in memory (DRAFTS, read once at
         boot) and writes a whole deck or project record at a time, so a
         folder made in one window would be wiped by the other's next
         change to the tree, a file edited in one window would open as it
         was at boot in the other, and a file edited in both would keep
         whichever window wrote last;
       - the open tabs of a project, the file shown last and the file each
         project showed last would be one list for every window, so
         opening a tab in one window would open it in the other.
     So:
       - each window keeps its own tabs and its own file on screen: those
         three are read from this window's sessionStorage first, and
         written there and to localStorage, which seeds a new window
         (lsGet/lsSet, 10-decks.js);
       - every draft written or dropped is told to the other windows of
         this browser over a BroadcastChannel, which put it in their
         DRAFTS, so the tree, the tabs, a file's name and a file opened
         later are the latest in every window; and so is every kept copy
         of a notebook's figure, which a draft only names;
       - one window edits a file at a time. A file already being edited in
         another window opens read only, under a bar with an Edit here
         button, which hands the file over (the other window writes what
         it typed first). The read-only window follows every change made
         in the other, and takes the file over itself when that window
         lets it go (another file, Home, closed).
     Nothing here runs at load time: winSeedBoot() and winBoot() are
     called from the boot sequence. */
  var WIN_ID='w'+Date.now().toString(36)+Math.random().toString(36).slice(2,8);
  var winCh=null;        /* the BroadcastChannel, once booted */
  var winOthers={};      /* window id -> {deck, since}: what each edits */
  var winHold='',winSince=0;   /* the file this window edits, from when */
  var winWatch='';       /* the file shown here read only */
  var winTaking='';      /* Edit here pressed, the other window asked */
  var winBusy=false,winSaidAt=0,winRedrawT=null,winSeed=null,winPageSig='';
  var WIN_BACK_MS=4000;
  function winPost(m){
    if(!winCh||!m) return;
    m.w=WIN_ID;
    try{winCh.postMessage(m);}catch(e){}
  }
  /* A draft written here, told to the other windows. With no other window
     there is nobody to tell, and the message would still be written out
     whole: a picture-heavy file's megabytes at every edit. A window that
     opens later reads the store, and as it says hello it is sent what
     was written here in the moments before (winDraftsAgain), which the
     store may not have had when the window read it. */
  var winWrote={},WIN_LATE_MS=20000;
  function winDraftOut(name,json){
    if(!winCh) return;
    winWrote[name]=Date.now();
    if(Object.keys(winOthers).length)
      winPost({t:'draft',name:name,json:json});
  }
  function winDraftsAgain(){
    var now=Date.now();
    Object.keys(winWrote).forEach(function(nm){
      var raw=now-winWrote[nm]>WIN_LATE_MS?null:draftGet(nm);
      if(raw) winPost({t:'draft',name:nm,json:raw});
      else delete winWrote[nm];
    });
  }
  /* ---- The figures' copies ----
     They are in each window's memory (EMBED) and in one record of the
     browser's store, which the window that writes writes whole. A copy put
     here goes to the other windows as a draft does, so none of them shows
     the figure as missing or writes the record without it. */
  var winCopied={},winCopyT=null;
  var winMet=false;      /* another window has been open at the same time */
  function winCopyOut(key){
    if(!winCh) return;
    winCopied[key]=Date.now();
    if(Object.keys(winOthers).length)
      winPost({t:'copy',key:key,e:embPlain(EMBED[key])});
  }
  function winCopiesAgain(){
    var now=Date.now();
    Object.keys(winCopied).forEach(function(k){
      if(now-winCopied[k]<=WIN_LATE_MS&&EMBED[k])
        winPost({t:'copy',key:k,e:embPlain(EMBED[k])});
      else delete winCopied[k];
    });
  }
  function winCopyIn(key,e){
    if(!key||!e||typeof e.html!=='string'||!e.html) return;
    embSet(key,e,e.was);
    if(!pres||deckEl.hidden||!embRefsOf(pres).some(function(r){
      return embAt(r)===key;})) return;
    /* the figure on screen, drawn again (after words being typed) */
    clearTimeout(winCopyT);
    winCopyT=setTimeout(embRedraw,60);
  }
  /* the file on screen in the editor, or '' (Home, a project's page) */
  function winShown(){
    if(!pres||!pres.name||deckEl.hidden) return '';
    if(typeof projPageKey!=='undefined'&&projPageKey) return '';
    /* (a visited file is this window's alone) */
    if(typeof visitIs==='function'&&visitIs(pres.name)) return '';
    return pres.name;
  }
  /* another window that edits `deck` */
  function winHolderOf(deck){
    var out='';
    Object.keys(winOthers).forEach(function(w){
      if(!out&&deck&&winOthers[w].deck===deck) out=w;});
    return out;
  }
  /* whether this window may not change `name` (the file on screen) */
  function winReadOnly(name){
    return !!winCh&&!!name&&name===winWatch;
  }
  function winTell(t){
    winPost({t:t||'edit',deck:winHold,since:winSince});
  }
  /* ---- Who edits what ---------------------------------------------- */
  /* asked whenever the file on screen may have changed (a file loaded,
     every tab drawn): the file on screen is held here, or watched */
  function winSync(){
    if(!winCh) return;
    var want=winShown();
    if(want&&(want===winHold||want===winWatch)){winBar();return;}
    if(!want&&!winHold&&!winWatch){winBar();return;}
    /* The file is let go with its copy still in memory here (a project's
       page over it, Home): what was typed is written first, so a change
       another window then makes to the stored file is made to this
       window's latest (and winDraftIn takes that change in). */
    if(winHold&&pres&&pres.name===winHold&&want!==winHold){
      try{flushDraftWrite();}catch(e){}
    }
    winHold='';winSince=0;winWatch='';winTaking='';
    if(want){
      if(winHolderOf(want)) winWatch=want;
      else {winHold=want;winSince=Date.now();}
    }
    winTell('edit');
    winBar();
    if(winWatch) winCover();
  }
  /* what the others said: a clash settled (the window that began editing
     first keeps the file), and a file let go taken over */
  function winSettle(from){
    var o=from&&winOthers[from];
    if(winHold&&o&&o.deck===winHold&&(o.since<winSince
       ||(o.since===winSince&&from<WIN_ID))){
      winGive();
      return;
    }
    if(winWatch&&winShown()===winWatch&&!winHolderOf(winWatch)){
      var d=winWatch;
      winWatch='';winTaking='';
      winHold=d;winSince=Date.now();
      winReload();
      winTell('edit');
      winBar();
      if(typeof refresh==='function'&&!deckEl.hidden) refresh();
      toast('“'+winName(d)+'” can be changed in this window now',5000);
    }
  }
  /* this window stops editing its file: what it typed is written first,
     so the window taking it over has it */
  function winGive(){
    var d=winHold;
    if(!d) return;
    try{if(typeof flushTextEdits==='function') flushTextEdits();}catch(e){}
    flushDraftWrite();
    winHold='';winSince=0;
    winWatch=(winShown()===d)?d:'';
    winTell('edit');
    winBar();
    if(winWatch){
      if(typeof refresh==='function'&&!deckEl.hidden) refresh();
      toast('“'+winName(d)+'” is open for editing in another window, so it is read '
        +'only here',6000);
    }
  }
  /* Edit here: the window editing the file is asked to let it go; one
     that does not answer (closed, or stopped by the browser) is taken
     to be gone */
  function winTake(){
    var d=winWatch;
    if(!d) return;
    winTaking=d;
    winPost({t:'take',deck:d});
    winBar();
    setTimeout(function(){
      if(winTaking!==d||winWatch!==d) return;
      Object.keys(winOthers).forEach(function(w){
        if(winOthers[w].deck===d) winOthers[w].deck='';});
      winSettle();
    },1500);
  }
  /* ---- A change for the window that holds a file ----
     Something done here to a file another window is editing (a picture
     refreshed from its source, a label minted for a reference) is done by
     that window, to its own copy, or that window's next save would
     overwrite it. WIN_OPS names what may be asked (name -> fn(args),
     registered by the parts that use it). winOpSend asks the holder, and
     runs `fallback` here at once when no window holds the file, or after
     1.5 s with no answer (as winTake treats silence). */
  var WIN_OPS={},winOpWait={},winOpN=0;
  function winOpSend(deck,name,args,fallback){
    var w=winHolderOf(deck);
    if(!w||!winCh){if(fallback) fallback();return;}
    var id=WIN_ID+'-'+(++winOpN);
    winOpWait[id]=setTimeout(function(){
      delete winOpWait[id];
      if(fallback) fallback();
    },1500);
    winPost({t:'op',op:name,deck:deck,id:id,args:args||{}});
  }
  function winOpIn(m){
    if(!m.deck||m.deck!==winHold) return;
    var fn=WIN_OPS[m.op];
    if(typeof fn!=='function') return;
    try{fn(m.args||{},m.deck);}catch(e){}
    winPost({t:'opok',id:m.id});
  }
  function winOpOk(m){
    if(!m.id||!winOpWait[m.id]) return;
    clearTimeout(winOpWait[m.id]);
    delete winOpWait[m.id];
  }
  /* ---- What the other windows write -------------------------------- */
  /* the file on screen, read again from the store: the other window's
     latest, on the same slide */
  var winReloadAt=0;
  function winReload(){
    if(!pres||!pres.name||winBusy) return;
    /* edited here, with a change still to write: this window's stands */
    if(winHold===pres.name&&draftT) return;
    var nm=pres.name,c=cur,d=loadDraft(nm);
    /* no draft: in the app, the project has it as it was last saved
       (winSavedIn) */
    var kept=!d&&(APP.mode==='app'||roTicked(nm))?savedByName(nm):null;
    if(kept) d=normPres(deep(kept));
    if(!d) return;
    winBusy=true;winReloadAt=Date.now();
    try{
      cancelDraftWrite();
      pres=d;source=kept&&APP.mode==='app'?'saved':'draft';
      selAnnot=null;selSet=[];
      histReset();
      if(typeof mediaWarm==='function') mediaWarm(pres);
      cur=Math.max(0,Math.min(c,(pres.slides||[]).length-1));
      if(typeof refresh==='function'&&!deckEl.hidden) refresh();
    } finally {winBusy=false;}
  }
  var winReloadT=null;
  function winReloadSoon(){
    if(winReloadT) clearTimeout(winReloadT);
    winReloadT=setTimeout(function(){winReloadT=null;winReload();},60);
  }
  function winDraftIn(name,json){
    if(!name||typeof json!=='string') return;
    DRAFTS[name]=json;
    if(pres&&pres.name===name){
      /* read only here: the other window's change shown at once */
      if(winWatch===name) winReloadSoon();
      /* edited here, and changed from another window (its tree, a link):
         taken, unless this window has a change of its own still to write */
      else if(winHold===name&&!draftT) winReloadSoon();
      /* Neither: the file is still loaded here under a project's page (or
         Home). No window held it, so the other window changed the stored
         file (a picture refreshed from its source). This window's copy
         takes the change now, or going back to the file would keep the old
         copy and its next save would write the old picture back. */
      else if(winHold!==name&&winWatch!==name&&!draftT) winReloadSoon();
    }
    /* references to another file read their numbers again */
    if(typeof refOtherChanged==='function') refOtherChanged(name);
    if(typeof partsHeard==='function') partsHeard(name);
    winRedrawSoon();
  }
  /* saved to the project file in another window: the project's copy here
     is that one, and the draft it was made from is done with */
  function winSavedIn(m){
    projSeen[m.name]=Math.max(projSeen[m.name]||0,+m.rev||0);
    var d=null;
    if(m.json){try{d=normPres(JSON.parse(m.json));}catch(e){}}
    if(!d||d.name!==m.name) return;
    var at=-1;
    projectPres.forEach(function(p,i){if(p&&p.name===m.name) at=i;});
    if(at<0) projectPres.push(d); else projectPres[at]=d;
    delete DRAFTS[m.name];
    if(pres&&pres.name===m.name&&winHold!==m.name&&!draftT) winReloadSoon();
    if(typeof refOtherChanged==='function') refOtherChanged(m.name);
    if(typeof partsHeard==='function') partsHeard(m.name);
    winRedrawSoon();
  }
  /* another window gave a presentation its file (or let it go), or chose
     the default folder: the same here, or this window, taking the
     presentation over, would write it somewhere else */
  function winFileIn(m){
    if(m.dir){deckDir=m.dir;deckDirName=m.dir.name||deckDirName;}
    else if(m.name){
      if(m.h) fileHandles[m.name]=m.h; else delete fileHandles[m.name];
      if(fileFor===m.name||(pres&&pres.name===m.name)){
        fileFor='';fileSync();}
    }
    renderTargetBtn();renderSaveBtn();status();
  }
  function winDelIn(name){
    if(!name) return;
    var had=DRAFTS[name];
    delete DRAFTS[name];
    /* the desktop app drops a draft once the project file holds it: what
       the other window wrote last is the project's copy now */
    if(had&&typeof projectPres!=='undefined') projectPres.forEach(function(p,i){
      if(p&&p.name===name){try{projectPres[i]=JSON.parse(had);}catch(e){}}});
    /* a rename drops the old name too, and says so a moment later */
    setTimeout(function(){winGoneCheck(name);},400);
    winRedrawSoon();
  }
  /* deleted in another window: the project file's copy held here goes too,
     or this window would go on listing it and could write it back */
  function winGoneIn(name){
    projectPres=projectPres.filter(function(p){return !p||p.name!==name;});
    winDelIn(name);
  }
  /* the file on screen deleted in another window: its tab closes */
  function winGoneCheck(name){
    if(!pres||pres.name!==name||draftGet(name)||savedByName(name)) return;
    cancelDraftWrite();
    winHold='';winSince=0;winWatch='';winTaking='';
    winTell('edit');
    toast('“'+winName(name)+'” was deleted in another window',6000);
    var bn=binderCtx&&binderCtx.name;
    if(bn&&projRec(bn)){
      projTabsSet(bn,projTabsRaw(bn,projRec(bn)).filter(function(k){
        return k!=='d:'+name;}));
      var t=projTabs(bn).filter(function(k){return k!=='d:'+name;});
      if(t.length) projTabShow(bn,t[0]);
      else projPageOpen(bn,'empty');
      return;
    }
    var A=window.SemApp||{};
    if(A.goHome) A.goHome(true);
  }
  /* a file or a project renamed in another window: this window's tabs,
     its file shown last and the file on screen follow the name */
  function winRenamedIn(old,nm){
    if(!old||!nm||old===nm) return;
    /* the project file's copy held here, unless the new one has come */
    var come=projectPres.some(function(p){return p&&p.name===nm;});
    projectPres=projectPres.filter(function(p){
      return !p||p.name!==old||!come;});
    projectPres.forEach(function(p){if(p&&p.name===old) p.name=nm;});
    if(binderCtx&&binderCtx.name===old)
      binderCtx={name:nm,under:binderCtx.under};
    var at=binderAtAll(),moved=false;
    if(at[old]!=null){at[nm]=at[old];delete at[old];moved=true;}
    Object.keys(at).forEach(function(k){if(at[k]===old){at[k]=nm;moved=true;}});
    if(moved) lsSet(BINDER_AT_KEY,JSON.stringify(at),true);
    if(typeof projRenamed==='function') projRenamed(old,nm);
    if(typeof renameOpenPresentation==='function') renameOpenPresentation(old,nm);
    if(lsGet(PFX+'last')===old) lsSet(PFX+'last',nm,true);
    /* its file goes with it, unless winFileIn has named the new one */
    if(fileHandles[old]!==undefined&&fileHandles[nm]===undefined)
      fileHandles[nm]=fileHandles[old];
    delete fileHandles[old];
    if(pres&&pres.name===old){
      pres.name=nm;fileSync();
      if(winHold===old) winHold=nm;
      if(winWatch===old) winWatch=nm;
      if(winTaking===old) winTaking=nm;
      winTell('edit');
      if(!deckEl.hidden&&typeof renderFilm==='function') renderFilm();
    }
    Object.keys(winOthers).forEach(function(w){
      if(winOthers[w].deck===old) winOthers[w].deck=nm;});
    winRedrawSoon();
  }
  /* the project's tree, the tabs and any page of the project, drawn
     again once the burst of writes is over */
  function winRedrawSoon(){
    if(winRedrawT) return;
    winRedrawT=setTimeout(function(){winRedrawT=null;winRedraw();},80);
  }
  function winRedraw(){
    try{if(typeof renderPresentationHub==='function') renderPresentationHub();}
    catch(e){}
    if(typeof shtWas!=='undefined') shtWas='';
    if(typeof folderPageLive==='function') folderPageLive();
    var bn=(typeof projPageBn!=='undefined')&&projPageBn;
    if(bn&&projPageKey&&projPageKey.indexOf('f:')===0
       &&!projFile(bn,projPageKey.slice(2))){
      /* the file of the page on screen deleted there */
      projTabClose(bn,projPageKey);
    } else if(bn&&projPageKey&&projPageKey!=='empty'){
      var sig=JSON.stringify((projPageKey==='g:images'
        ||projPageKey.indexOf('a:')===0)?projRec(bn)
        :projFile(bn,projPageKey.slice(2)));
      var ov=$('#deck-pfile'),ae=document.activeElement;
      /* never under the words being typed into it */
      if(sig!==winPageSig&&!(ov&&ae&&ov.contains(ae)&&/^(TEXTAREA|INPUT)$/
         .test(ae.tagName))){
        winPageSig=sig;
        projPageDraw();
      }
    }
    renderPresTabs();
    if(typeof pjtRender==='function') pjtRender();
    /* Home's lists, while it is up */
    if(APP.homeLists&&document.body.classList.contains('welcoming'))
      APP.homeLists();
  }
  function winMessage(e){
    var m=e&&e.data;
    if(!m||typeof m!=='object'||!m.w||m.w===WIN_ID) return;
    winMet=true;
    if(m.t==='hi'){
      winOthers[m.w]={deck:'',since:0};
      winTell('here');
      winCopiesAgain();
      winDraftsAgain();
    } else if(m.t==='here'||m.t==='edit'){
      winOthers[m.w]={deck:typeof m.deck==='string'?m.deck:'',
        since:+m.since||0};
      winSettle(m.w);
      winBar();
    } else if(m.t==='bye'){
      delete winOthers[m.w];
      /* a window gone may be a window reloading: it is given a moment to
         come back to its file before this one takes the file over */
      setTimeout(function(){winSettle();winBar();},WIN_BACK_MS);
    } else if(m.t==='take'){
      if(m.deck&&m.deck===winHold) winGive();
    } else if(m.t==='draft') winDraftIn(m.name,m.json);
    else if(m.t==='copy') winCopyIn(m.key,m.e);
    else if(m.t==='del') winDelIn(m.name);
    else if(m.t==='gone') winGoneIn(m.name);
    else if(m.t==='saved') winSavedIn(m);
    else if(m.t==='file') winFileIn(m);
    else if(m.t==='blob'){
      if(typeof projBlobs!=='undefined') delete projBlobs[m.id];
      winPageSig='';winRedrawSoon();
    } else if(m.t==='renamed') winRenamedIn(m.old,m.nm);
    else if(m.t==='op') winOpIn(m);
    else if(m.t==='refs'){if(typeof rlIn==='function') rlIn(m.text);}
    else if(m.t==='opok') winOpOk(m);
  }
  /* ---- Read only here ---------------------------------------------- */
  /* A file on screen that may not be changed here: another window edits
     it, or it is ticked Read only in its project (File control). */
  function roTicked(name){
    return !!name&&!winReadOnly(name)&&typeof folderRoOf==='function'
      &&folderRoOf(name);
  }
  function roHere(){
    return !!pres&&(winReadOnly(pres.name)||roTicked(pres.name));
  }
  /* why, said once in a while */
  function roSay(){
    if(!pres||Date.now()-winSaidAt<3000) return;
    winSaidAt=Date.now();
    toast(roTicked(pres.name)
      ?'“'+winName(pres.name)+'” is read only. Choose Allow edits to change it'
      :'“'+winName(pres.name)+'” is open in another window. Choose Edit here '
        +'to edit it in this one',7000);
  }
  /* markDirty's first question: an edit to a file that is read only here
     is not kept -- the file is put back as it is, and the bar says why
     (the slide's cover stops most of them before they start) */
  function winRefuse(quiet){
    if(!roHere()) return false;
    /* a quiet change (a slide id minted as it is drawn) is only not kept */
    if(winBusy||quiet) return true;
    roSay();
    /* put back as the store has it -- once: never a loop of reloads */
    if(Date.now()-winReloadAt>500) winReloadSoon();
    return true;
  }
  /* the slide drawn again with its cover -- after whatever is opening
     the file has drawn it (winSync runs inside loadPresentation, before
     the slide to show is chosen), and only if the cover is not there */
  function winCover(){
    setTimeout(function(){
      if(!winWatch||winShown()!==winWatch||mode!=='edit'||$('#deck-stage .win-shield'))
        return;
      if(typeof refresh==='function') refresh();
    },0);
  }
  /* the slide covered, as a linked slide's is (partShield) */
  function winShield(slideEl){
    if(!slideEl||!pres||!winReadOnly(pres.name)) return false;
    var me=pres.name;
    var sh=document.createElement('div');
    sh.className='lk-shield win-shield';
    sh.title='“'+me+'” is being changed in another window';
    ['pointerdown','mousedown','dblclick','contextmenu'].forEach(function(t){
      sh.addEventListener(t,function(e){
        e.stopPropagation();
        if(t==='dblclick'||t==='contextmenu') e.preventDefault();
      });
    });
    /* Edit here is not given the focus: the space or Enter of words typed
       at the page would press it, and take the file from the other window */
    sh.addEventListener('click',function(){winRefuse();});
    slideEl.appendChild(sh);
    return true;
  }
  /* the bar over the slide: whose the file is, and the way to take it */
  /* a file's name as the tree and its tab say it ("Intro", not
     "Climate - Intro") */
  function winName(d){
    var bn=(binderCtx&&binderCtx.name)||projMine(),b=projRec(bn),
      m=b&&b.members.filter(function(x){return x.deck===d;})[0];
    /* (one deleted elsewhere is out of the project's list already) */
    return m||(bn&&d.indexOf(bn+' - ')===0)?binderShort(bn,{deck:d}):d;
  }
  function winBar(){
    var bar=$('#win-bar');
    var d=winShown();
    var tick=roTicked(d),on=!!(d&&(winReadOnly(d)||tick));
    deckEl.classList.toggle('win-ro',on);
    if(!on){
      if(bar) bar.hidden=true;
      var nm0=$('#deck-notes .jn-main');
      if(nm0) nm0.style.paddingTop='';
      return;
    }
    if(!bar){
      bar=document.createElement('div');
      bar.id='win-bar';bar.className='win-bar';
      bar.setAttribute('role','status');
      var t=document.createElement('span');t.className='win-bar-t';
      bar.appendChild(t);
      var b=document.createElement('button');
      b.type='button';b.className='dbtn win-bar-take';b.id='win-bar-take';
      b.innerHTML=bic('pen')+' <span>Edit here</span>';
      b.addEventListener('click',function(e){
        e.stopPropagation();
        var dd=winShown();
        if(roTicked(dd)&&typeof folderRoSet==='function'){
          folderRoSet(projMine(),dd,false);winBar();}
        else winTake();
      });
      bar.appendChild(b);
      deckEl.appendChild(bar);
    }
    var nm=winName(d);
    $('.win-bar-t',bar).textContent=tick?'“'+nm+'” is read only.'
      :winTaking===d?'Asking the other window to let go of “'+nm+'”'
      :'“'+nm+'” is open in another window, so it is read only here.';
    var tb=$('#win-bar-take');
    tb.disabled=!tick&&winTaking===d;
    tb.querySelector('span').textContent=tick?'Allow edits':'Edit here';
    tb.title=tick?'Untick Read only for “'+nm+'”'
      :'Change “'+nm+'” in this window instead';
    bar.hidden=false;
    winBarFit();
  }
  function winBarFit(){
    var bar=$('#win-bar'),st=$('#deck-stage');
    if(!bar||bar.hidden||!st) return;
    /* on a notes page, over its notes, with room made for it under the
       bar: over the stage it covered the top of the notes, whose search
       chips and selected notes' bar work read only too */
    var nm=typeof isNotesPage==='function'&&isNotesPage()
      ?$('#deck-notes .jn-main'):null;
    if(nm&&!nm.offsetParent) nm=null;
    if(nm) nm.style.paddingTop='';
    var r=(nm||st).getBoundingClientRect();
    bar.style.left=Math.round(r.left+r.width/2)+'px';
    bar.style.top=Math.round(r.top+6)+'px';
    bar.style.maxWidth=Math.max(240,Math.round(r.width-24))+'px';
    if(nm) nm.style.paddingTop=Math.round(bar.offsetHeight+12)+'px';
  }
  /* ---- Open in a new window (the tree's right-click) ----------------- */
  /* the new window is told what to show by a note left for it under a
     name in its address, read once and removed: its own tabs are that
     file alone */
  function winOpenNew(bn,key){
    if(!bn||!key) return;
    var nonce=Date.now().toString(36)+Math.random().toString(36).slice(2,7);
    var deck=key.indexOf('d:')===0?key.slice(2)
      :(binderAt(bn)||((projRec(bn)||{}).members||[]).map(function(m){
        return m.deck;}).filter(binderMemberHere)[0]||'');
    flushDraftWrite();
    lsSet(PFX+'win-seed:'+nonce,JSON.stringify({bn:bn,key:key,deck:deck,
      t:Date.now()}),true);
    var u;
    try{
      u=new URL(location.href);
      u.searchParams.set('jvwin',nonce);
      u.hash=deck?'#/pres/'+encodeURIComponent(deck):'';
      u=u.href;
    }catch(e){u=location.href.split('#')[0];}
    var w=null;
    try{w=window.open(u,'_blank','noopener');}catch(e){w=null;}
    /* noopener answers null either way: nothing to tell from it */
    void w;
  }
  /* before the first file is read (initFirstPresentation): a window
     opened by Open in a new window starts with its own tabs */
  function winSeedBoot(){
    var q='';
    try{q=new URL(location.href).searchParams.get('jvwin')||'';}catch(e){q='';}
    if(!q||!/^[a-z0-9]{4,40}$/.test(q)) return;
    var key=PFX+'win-seed:'+q,raw=lsGet(key);
    lsDel(key);
    /* the address keeps no trace of it, so a reload is an ordinary one */
    try{
      var u=new URL(location.href);
      u.searchParams.delete('jvwin');
      history.replaceState(history.state,'',u.href);
    }catch(e){}
    var s=null;
    try{s=JSON.parse(raw||'null');}catch(e){s=null;}
    if(!s||typeof s.bn!=='string'||typeof s.key!=='string'
       ||Date.now()-(+s.t||0)>60000) return;
    var tabs={};tabs[s.bn]=s.deck&&s.key!=='d:'+s.deck?['d:'+s.deck,s.key]:[s.key];
    ssSet(PFX+'proj-tabs',JSON.stringify(tabs));
    /* the project is what is open here, so its file opens in it
       (binderTakes) */
    noteSessionOpen(s.bn);
    if(s.deck){
      ssSet(PFX+'last',s.deck);
      var at={};at[s.bn]=s.deck;ssSet(PFX+'binder-at',JSON.stringify(at));
    }
    winSeed=s;
  }
  /* ...and once the drafts are in: a picture, a references file or All
     images opened in its place */
  function winSeedShow(n){
    var s=winSeed;
    if(!s||s.key.indexOf('d:')===0){winSeed=null;return;}
    var A=window.SemApp||{};
    if((A.draftsPending&&A.draftsPending())||(APP.draftsPending&&APP.draftsPending())
       ||projOn()!==s.bn){
      if((n||0)<75) setTimeout(function(){winSeedShow((n||0)+1);},200);
      return;
    }
    winSeed=null;
    projTabShow(s.bn,s.key);
  }
  /* ---- Boot --------------------------------------------------------- */
  function winBoot(){
    if(typeof BroadcastChannel!=='function') return;
    try{winCh=new BroadcastChannel('junoview-windows:'+SCOPE);}
    catch(e){winCh=null;return;}
    winCh.onmessage=winMessage;
    winPost({t:'hi'});
    window.addEventListener('pagehide',function(){
      /* what this window owes the store is written by the last chance
         (20-notes-and-tables.js) before this: the others have it */
      winPost({t:'bye'});
    });
    window.addEventListener('pageshow',function(e){
      /* back from the browser's cache: the others are asked again */
      if(e&&e.persisted){winOthers={};winHold='';winWatch='';winPost({t:'hi'});
        winSync();}
    });
    window.addEventListener('resize',winBarFit);
    winSync();
    if(winSeed) setTimeout(function(){winSeedShow(0);},300);
    var A=window.SemApp;
    if(!A) return;
    /* for the tests */
    A.winState=function(){
      return {id:WIN_ID,hold:winHold,watch:winWatch,taking:winTaking,
        others:JSON.parse(JSON.stringify(winOthers))};
    };
    A.winOpenNew=function(key){var bn=projOn();if(bn) winOpenNew(bn,key);};
  }
