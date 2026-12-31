/* 68-learn.js: the ready presentations the site carries, opened by address.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Presentations of the site ----
     #/learn/<id>[/s<n>] opens a presentation from learn/<id>/ beside the
     page, straight into its show, so a link pasted anywhere lands on the
     slide it names. Only the web build has them (web_learn.py puts them
     there), and it says which: APP.web.learn, {id: name}.

     What opens is a file of the reader's own, kept in this browser like any
     other: they can run its code, change it and come back to it. Which file
     came from which address is kept here, not in the file: LEARN_KEY holds
     {id: {n: the file's name, t: the site's text it came from, s: what it
     held then}}, the last two as short hashes. Coming back opens the file
     there is. When the site's has changed since, a file nobody has edited
     makes way for the new one and an edited one stays. Running code is not
     an edit (learnSig).

     A project's address holds {name, about, learn: [ids]}. It opens as a
     visit (57z3): to look at, and kept only by whoever presses Copy to my
     files. In the copy each file is the id it is, so one read before is the
     project's too, and not there twice. #/learn/<project>/<id>[/s<n>] is a
     file of it.

     While the file is on its way the slide's picture stands in the window
     (window.__jvCover, web-runtime.js, which puts it up at the first paint
     and asks for the file beside the page's own scripts). */
  var LEARN_KEY='junoview:learn';
  var learnTurn=0,learnOpening=false,learnSeen={},learnStart={};
  function learnIds(){
    var w=APP.mode==='web'&&APP.web;
    return (w&&w.learn&&typeof w.learn==='object')?w.learn:{};
  }
  /* is the address one of a project's? */
  function learnIsSet(id){return (APP.web&&APP.web.sets||[]).indexOf(id)>=0;}
  function learnMap(){
    try{
      var m=JSON.parse(localStorage.getItem(LEARN_KEY)||'{}');
      return m&&typeof m==='object'&&!Array.isArray(m)?m:{};
    }catch(e){return {};}
  }
  function learnKeep(id,rec){
    var m=learnMap();
    m[id]=rec;
    try{localStorage.setItem(LEARN_KEY,JSON.stringify(m));}catch(e){}
  }
  /* the file an address opened before, if it is still in this browser */
  function learnHad(id){
    var k=learnMap()[id];
    return k&&typeof k.n==='string'&&(savedByName(k.n)||draftGet(k.n)!=null)
      ?k:null;
  }
  /* the address a file came from, or '' */
  function learnIdOf(name){
    if(visitIs(name)) return (visitSt&&visitSt.ids&&visitSt.ids[name])||'';
    var ids=Object.keys(learnIds());
    if(!ids.length) return '';
    var m=learnMap();
    return ids.filter(function(id){return m[id]&&m[id].n===name;})[0]||'';
  }
  /* what a presentation holds, apart from what looking at it writes: its
     objects' ids, what its code printed and stores with nothing in them */
  function learnSig(p){
    var c=deckNoOids(normPres(p));
    delete c.name;delete c.media;
    (c.slides||[]).forEach(function(s){
      (s&&s.annots||[]).forEach(function(a){
        if(a&&a.k==='code'){delete a.out;delete a.run;}});});
    Object.keys(c).forEach(function(k){
      if(c[k]&&typeof c[k]==='object'&&!Object.keys(c[k]).length)
        delete c[k];});
    return partHash(deckSaveSig(c)||'');
  }
  function learnFree(name){
    var nm=name,k=1;
    while(savedByName(nm)||draftGet(nm)!=null){k++;nm=name+'-'+k;}
    return nm;
  }
  function learnFetch(id){
    var early=window.__jvLearn;
    if(early&&early.id===id){
      window.__jvLearn=null;
      return early.file.then(learnText);
    }
    return fetch('learn/'+id+'/deck.json',{cache:'no-cache'}).then(learnText);
  }
  function learnText(r){
    if(!r.ok){
      var e=new Error('HTTP '+r.status);
      e.gone=r.status===404;
      throw e;
    }
    return r.text();
  }
  /* what an address stands for: the name of its file, once that is in this
     browser, or a project to visit (learnVisit) */
  function learnTake(id){
    return learnFetch(id).then(function(txt){
      var o=JSON.parse(txt);
      return Array.isArray(o.learn)?learnVisit(id,o)
        :learnTakeFile(id,txt,o);
    }).catch(function(e){
      var had=learnHad(id);      /* no connection: the one from last time */
      if(had) return had.n;
      throw e;
    });
  }
  function learnTakeFile(id,txt,o){
    var had=learnHad(id),t=partHash(txt);
    learnStart[id]=learnScripts(o);
    if(had&&(had.t===t
       ||learnSig(loadDraft(had.n)||savedByName(had.n))!==had.s))
      return had.n;
    var p=normPres(o),nm=had?had.n:learnFree(p.name||id);
    p.name=nm;
    draftSet(nm,JSON.stringify(p),true);
    learnKeep(id,{n:nm,t:t,s:learnSig(p)});
    if(had&&pres&&pres.name===nm) loadPresentation(nm);
    return nm;
  }
  /* a project of the site's as visitOpen takes one: {v, rec, list} */
  function learnVisit(id,o){
    return Promise.all(o.learn.map(learnFetch)).then(function(txts){
      var ids={},list=txts.map(function(t,i){
          var p=JSON.parse(t);
          p.name=String(p.name||o.learn[i]);
          ids[p.name+visitMark()]=o.learn[i];
          learnStart[o.learn[i]]=learnScripts(p);
          return p;}),
        rec={name:String(o.name||id),kind:'binder',slides:[],about:o.about,
          members:list.map(function(p){return {deck:p.name,own:1};})};
      return {v:{from:{id:id},ids:ids,has:o,txts:txts},rec:rec,
        list:list.concat([rec])};
    });
  }
  /* the project of visit `v` among the reader's own files: its name. A
     file of it read before stays as they have it. */
  function learnTakeProject(v){
    var id=v.from.id,o=v.has,names=o.learn.map(function(i,k){
        return learnTakeFile(i,v.txts[k],JSON.parse(v.txts[k]));}),
      nm=learnFree(String(o.name||id));
    draftSet(nm,JSON.stringify(normPres({name:nm,kind:'binder',slides:[],
      about:o.about,members:names.map(function(n){return {deck:n,own:1};}),
      at:names[0]})),true);
    learnKeep(id,{n:nm,t:'',s:''});
    return nm;
  }
  /* the slide's picture stays until the slide's own pictures can be drawn,
     and no longer than a moment */
  function learnUncover(){
    var ims=[].slice.call(stage?stage.querySelectorAll('img'):[]);
    var late=new Promise(function(r){setTimeout(r,900);});
    Promise.race([late,Promise.all(ims.map(function(im){
      return im.decode?im.decode().catch(function(){}):0;}))])
      .then(function(){
        requestAnimationFrame(function(){requestAnimationFrame(function(){
          if(learnOpening) return;
          learnCover('');
          learnSideways();
        });});
      });
  }
  /* an upright phone shows a slide the size of a business card */
  function learnSideways(){
    if(mode==='view'&&!deckEl.hidden&&innerWidth<600&&innerHeight>innerWidth
       &&matchMedia('(hover:none)').matches)
      toast('Turn your phone sideways for bigger slides',6000);
  }
  /* (a project has none: its page is drawn for the window) */
  function learnCover(id,slide,part){
    var set=learnIsSet(id);
    if(window.__jvCover)
      window.__jvCover(set&&part||id,set&&!part?0:(slide||0)+1);
  }
  /* The visit is counted under the presentation's own address: its page,
     opened out of sight, holds the site's visit counter and nothing else
     that runs (web_learn.py). Once for each while the tab is open. */
  function learnCount(id){
    if(learnSeen[id]) return;
    learnSeen[id]=1;
    var f=document.createElement('iframe');
    f.hidden=true;f.tabIndex=-1;f.setAttribute('aria-hidden','true');
    f.src='learn/'+id+'/';
    document.body.appendChild(f);
    setTimeout(function(){f.remove();},20000);
  }
  /* `part`: of a project, the file its address says (visitGo) */
  function learnOpen(id,slide,part){
    /* the project on screen already: only the place in it changes */
    if(!learnOpening&&visitAt({id:id})){
      visitGo(part,part?slide||0:null);return;}
    slide=slide||0;
    var had=learnHad(id);
    /* already on screen: the slide, in the show */
    if(!learnOpening&&had&&!deckEl.hidden&&pres&&pres.name===had.n
       &&presKind(pres)!=='binder'){
      if(presKind(pres)==='notes') return;
      if(cur!==slide) window.SemApp.deckGo(slide);
      if(mode!=='view') setUIMode('view');
      return;
    }
    var turn=++learnTurn;
    learnOpening=true;
    learnCover(id,slide,part);
    filesReady().then(function(){return learnTake(id);})
      .then(function(nm){
        if(turn!==learnTurn) return;       /* another address since */
        learnOpening=false;
        if(nm.v) visitOpen(nm.v,nm.rec,nm.list,part,part?slide:null);
        else window.SemApp.deckOpen(nm,slide,'view');
        learnUncover();
        learnCount(id);
      }).catch(function(e){
        if(turn!==learnTurn) return;
        learnOpening=false;
        learnCover('');
        /* (over Home the address stays, so that a reload opens it) */
        var gone=!!(e&&e.gone),stays=!gone&&deckEl.hidden;
        if(!stays&&window.SemApp.updateHash) window.SemApp.updateHash();
        toast(gone?'There is no presentation at that address'
          :'That '+(learnIsSet(id)?'project':'presentation')
            +' could not be opened. Check the connection and '
            +(stays?'reload':'try again'),9000);
      });
  }
  /* A link in the show to another of them opens it in the same window: the
     last slide of one leads on to the next, in the same project where both
     are in the one on screen. Anywhere else it is the web address it looks
     like. */
  function learnFollow(href){
    var m=/^https:\/\/junoview\.com\/learn\/([a-z0-9-]+)\/?(?:#s?(\d+))?$/
      .exec(String(href||''));
    if(!m||!Object.prototype.hasOwnProperty.call(learnIds(),m[1]))
      return false;
    var v=visitSt,own=v&&v.from.id!==m[1]&&v.has&&v.has.learn.indexOf(m[1])>=0;
    location.hash='#/learn/'+(own?v.from.id+'/':'')+m[1]
      +(m[2]?'/s'+m[2]:'');
    return true;
  }
  /* On the first slide of the show with code to run, Python starts and the
     presentation's start scripts run, so that the first Run answers at
     once. Only the site's own scripts, letter for letter as its file has
     them now (learnStart): a name proves nothing, and anybody else's code
     runs nothing before a Run. A reader who asked their browser to save
     data waits for the Run as well. */
  function learnScripts(p){
    return (p.scripts||[]).filter(function(x){return x&&x.init;})
      .map(function(x){return x.name+'\n'+x.text;}).join('\n');
  }
  function learnReady(){
    if(mode!=='view'||deckEl.hidden||printAll||!pres) return;
    var net=navigator.connection;
    if(net&&net.saveData) return;
    var s=pres.slides[cur];
    if(!s||!(s.annots||[]).some(function(a){return a&&cbRunnable(a);})) return;
    var id=learnIdOf(pres.name);
    if(!id||!learnStart[id]||learnScripts(pres)!==learnStart[id]) return;
    scrInitFor('python',null,true);
  }
  function learnBoot(){
    window.SemApp.learnOpen=learnOpen;
    /* (and while a visit moves from one file to another) */
    window.SemApp.learnOpening=function(){return learnOpening||visitHolds;};
  }
