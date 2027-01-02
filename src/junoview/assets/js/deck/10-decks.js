/* 10-decks.js: every open notebook's cards, saved decks, drafts, undo and redo.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---------- registry: every open notebook's cards ----------
     Refs are namespaced "stem::anchor" so one deck can mix cards from
     every open tab; plain legacy anchors still resolve. */
  var ITEMS={};        /* ns -> item {..., nb, ns} */
  var SHELLITEMS={};   /* stem -> [ns, ...] in document order */
  var nbPres=[];       /* presentations embedded in notebooks (namespaced) */
  function nsKey(stem,anchor){return stem+'::'+anchor;}
  /* [its notebook or null, its cell]. A version (below) is left out: the
     notebook has the one cell */
  function splitRef(ref){
    ref=String(ref).replace(/~(v[0-9a-z]{7}(-\d+)?|live)$/,'');
    var i=ref.indexOf('::');
    return i<0?[null,ref]:[ref.slice(0,i),ref.slice(i+2)];
  }
  /* ---- A version of a cell ----
     A ref names one kept copy (EMBED, below), and files that show the same
     copy share it. A file can also bring a copy of its own: the figure as
     it was when that file was last updated. That copy goes under a ref of
     its own, the cell's with a version at the end
     ("sea_ice::cell:p3~v01k2j3f"), and the file's refs are read as that one
     (embAbsorb; the server does it for the desktop app's project file,
     notebook/deck_copies.py). It is a ref like any other from then on: it goes
     with a slide wherever the slide goes, and is written in the file. What
     asks the notebook asks for its cell (refCell).
     What a live link last showed is a copy too, under the cell's name with
     "~live" at the end: no ref is ever that one (embKeyNow). */
  function refCell(ref){
    var p=splitRef(ref);
    return p[0]==null?p[1]:nsKey(p[0],p[1]);
  }
  function refVer(ref){return String(ref).slice(refCell(ref).length);}
  /* ---------- Embedded snapshots: the deck's own copy of its cards ----
     Saving writes each placed card's rendered body into the file
     (`p.emb`, figures already data: URIs), so a deck opens with its
     figures when the source notebook is not available. This store carries
     those copies at runtime. The live notebook always wins (resolveRef
     tries ITEMS first), so an open tab still drives its frames and the
     embedded copy is the fallback. It is kept out of the pres object on
     purpose: drafts are written to localStorage on every edit, and
     megabytes of figures there would hit the quota and silently stop
     autosave. IndexedDB holds them between sessions. */
  var EMBED={};          /* ns -> {title,kind,html,code} */
  var embItems={};       /* ns -> the virtual item resolveRef hands out */
  var embSums=new WeakMap();   /* copy -> embSum of it */
  var embSaveT=null;
  /* the prepared-frame caches (see the invalidation note above
     dropFrameCache). They are declared here, not beside their functions,
     so that embStore, which dropFrameCache serves, finds them assigned
     whenever a saved deck that carries inline emb is read: declared later
     they would be hoisted but unassigned. Same trap 99-boot.js
     documents. */
  var frameNodeCache={};
  var snapNodeCache=new Map();      /* snapshot html -> {part: node} */
  var verNodeCache=new WeakMap();   /* version card -> {part: node} */
  /* cardEl's memo, which dropFrameCache empties at once, so a closed or
     reloaded notebook's cards are never held. Declared here for
     frameNodeCache's reason: normPres stores copies at eval time through
     embStore and dropFrameCache, and a hoisted `undefined` has no clear().
     (What a placed figure shows is counted by deckViewGen, which
     dropFrameCache bumps too.) */
  var cardElMemo=new Map();
  /* while Update runs, the tab it settled on for each notebook open in
     more than one tab, held for the run: stem -> that tab's key, and what
     Update says of each choice (updUsed; updFromSet in 35-arranging.js).
     Empty at every other time, when nbTabOf asks the tabs. Declared here
     for cardElMemo's reason. */
  var updFrom={},updUsed=[];
  /* the tabs whose file the last Update could not read (stem -> the
     file's name), until a read of that tab succeeds. The Check pane's
     Source freshness says "not read" for them, never "clear". */
  var updUnread={};
  /* the choice Update made for each source whose read then failed: stem ->
     {to: the tab, u: what Update said of it}, held by nbTabOf while that
     tab is in updUnread. Without it, once the run ends every other reader
     (the badge, Source freshness, a figure's Refresh) would rank tabs
     without the disk times Update used and compare the figures with the
     tab Update had ranked older. */
  var updHeld={};
  /* Where what a figure is drawn from changed. deckViewGen (below) counts
     every change to what a placed figure is drawn from; this records where
     each one happened: one notebook (its stem: opened, reloaded, closed, a
     note added), one card (its ref: a copy stored or put back, a link made
     or cut) or everything. A slide strip row is redrawn only when one of
     its figures may have changed (refViewGen, filmRefGens in
     55-sections-and-strip.js). Declared here for cardElMemo's reason:
     dropFrameCache runs at eval time. */
  var viewGens={n:0,all:0,of:Object.create(null)};
  /* ---- Saved decks' copies arrive after the page ----
     The app page does not carry every saved deck's `emb` inline in its
     boot JSON, which would be many megabytes parsed and copied before
     anything could render. The server boots the decks lean and serves
     their copies, each once, from /api/emb (server/state.py emb_payload);
     APP.project.lazyEmb says there is something to fetch.

     Rule: nothing reads or writes a copy before they are here. Every
     reader goes through embKey, which calls embEnsure(): free once they
     have arrived, and before that a same-origin synchronous fetch, so a
     deck opened early renders, captures and saves as if the copies were
     inline. The ordinary path is the idle fetch (embFetch, from the boot
     sequence), and nothing waits for it. Only the boot itself is exempt
     (embBootDone), because normPres runs over the lean decks there and
     fetching then would defeat the purpose.

     Order: a copy absorbed before they arrive (a notebook's own deck) is
     weak and gives way to the project's (embMoved), while anything the
     user did since boot is fresher and stays. IndexedDB's copies come
     after both, and a weak one gives way to them too. A file waits for all
     of them (filesReady). */
  var embLazy=!!(APP.mode==='app'&&APP.project&&APP.project.lazyEmb);
  var embLoaded=!embLazy;      /* the project's copies are in EMBED */
  var embBootDone=false;       /* set by the boot sequence */
  var embAsync=null,embFailedAt=0,embSyncN=0;
  var embMissed=false;         /* a reader went without during the boot */
  /* the clips on the slide on screen that have their bytes to play */
  function embClipsShown(){
    var s=(typeof pres!=='undefined'&&pres&&pres.slides)?pres.slides[cur]:null;
    if(!s||typeof mediaStore!=='function') return 0;
    var n=0,st=mediaStore();
    (s.annots||[]).forEach(function(a){
      if(a&&a.k==='video'&&a.vkey&&st[a.vkey]&&st[a.vkey].src) n++;});
    if(s.narr&&s.narr.vkey&&st[s.narr.vkey]&&st[s.narr.vkey].src) n++;
    return n;
  }
  var embWeak={};              /* keys absorbed before those kept here */
  /* what the project file is known to hold, per deck: {ref: copy} and
     {vkey: 1}. Read off /api/emb, kept current by every embedded save,
     and what the idle consolidation asks before re-sending a deck
     (embNeedsSend). A name with no entry is one the file holds no
     copies for -- a project with none, or a deck it has not seen. */
  var embHeld={},embHeldClips={};
  var embSettle=null,embSettled=new Promise(function(r){embSettle=r;});
  if(embLoaded) embSettle(true);
  /* the IndexedDB copies have been read back (or there were none): the
     whole-store write in embSaveSoon waits for this, so a write made
     before the read cannot replace the stored set with a smaller one */
  var embIdbIn=false,embIdbSettle=null;
  var embIdbDone=new Promise(function(r){embIdbSettle=r;});
  embIdbDone.then(function(){embIdbIn=true;});
  /* the live links whose copy is the notebook's card as it is now
     (embedAssets), until the notebook is read again */
  var embLooked={};
  function embApply(j){
    if(embLoaded) return;
    var snaps=(j&&j.snaps)||[],clips=(j&&j.clips)||[],moved=[];
    ((j&&j.decks)||[]).forEach(function(d){
      if(!d||!d.name) return;
      var p={name:d.name,emb:{},media:{}},held={},heldC={};
      Object.keys(d.emb||{}).forEach(function(r){
        var s=snaps[d.emb[r]];
        if(s&&typeof s.html==='string'&&s.html){p.emb[r]=s;held[r]=s;}
      });
      Object.keys(d.media||{}).forEach(function(k){
        var c=clips[d.media[k]];
        if(c&&typeof c.src==='string'&&c.src){p.media[k]=c;heldC[k]=1;}
      });
      embHeld[d.name]=held;embHeldClips[d.name]=heldC;
      /* under the refs the presentations were read with (a bare one stayed
         as it is: refNamed) */
      var own=typeof projectPres==='undefined'?null
        :projectPres.filter(function(q){return q&&q.name===d.name;})[0];
      var live=(own&&own.live)||{};
      Object.keys(p.emb).forEach(function(k){
        var e=p.emb[k],key=live[k]?refCell(k)+'~live':k;
        if(EMBED[key]&&EMBED[key].html&&!embWeak[key]) return;
        embTakeOver(key,e,moved);
      });
      if(typeof mediaAbsorb==='function') mediaAbsorb(p);
    });
    embLoaded=true;
    embMoved(moved);
    embSettle(true);
    embSaveSoon();
  }
  /* the copy `e` that is kept here, at `key`, where a weak one may be.
     Answers whether it is there now */
  function embTakeOver(key,e,moved){
    var at=EMBED[key],stem=embWeak[key];
    /* (the one there took the place of `e`) */
    if(at&&at.was&&at.was.indexOf(embSum(e))>=0) return false;
    if(at&&typeof stem==='string'&&!embIs(at,e))
      moved.push({key:key,e:at,stem:stem});
    embSet(key,e,e.was);
    return true;
  }
  /* a notebook's own presentation keeps the figure it came with, under a
     version of the cell */
  function embMoved(moved){
    moved.forEach(function(m){
      var n=embKept(m.key,m.e);
      nbPres.concat(typeof pres!=='undefined'?pres:null).forEach(function(d){
        if(d&&d.origin===m.stem) refsAs(d,function(r){
          return r===m.key?n:null;});});
    });
  }
  function embUrl(){
    return '/api/emb?t='+encodeURIComponent(APP.token||'');
  }
  /* the idle fetch (the boot sequence schedules it) */
  function embFetch(){
    if(embLoaded) return Promise.resolve(true);
    if(embAsync) return embAsync;
    embAsync=APP.api('/api/emb').then(function(j){
      var was=embLoaded,clips=embClipsShown();
      embApply(j);
      /* whatever was drawn before they came (only the boot itself can
         draw a figure without asking; a clip's player never asks) is
         drawn again from the kept copies -- and only that: a redraw
         throws the caret out of a box being typed in, and the words
         typed after it went nowhere. A box being typed in redraws
         itself on its blur. */
      if(!was&&(embMissed||embClipsShown()>clips)) embRedraw();
      return true;
    }).catch(function(){
      if(embLoaded) return true;
      embFailedAt=Date.now();embSettle(false);
      return false;
    }).then(function(ok){embAsync=null;return ok;});
    return embAsync;
  }
  function embRedraw(){
    if(typeof deckEl==='undefined'||!deckEl||deckEl.hidden
       ||typeof refresh!=='function') return;
    var ae=document.activeElement;
    if(ae&&ae.isContentEditable&&deckEl.contains(ae)){
      ae.addEventListener('blur',function(){setTimeout(embRedraw,0);},
        {once:true});
      return;
    }
    refresh();
  }
  /* the synchronous door, for a reader that cannot wait. Never during
     the boot, and not again within five seconds of a failure. */
  function embEnsure(){
    if(embLoaded) return true;
    if(!embBootDone){embMissed=true;return false;}
    /* a reader refused here draws without its copies, so the idle
       arrival has to redraw (embFetch) */
    if(embFailedAt&&Date.now()-embFailedAt<5000){embMissed=true;return false;}
    try{
      var x=new XMLHttpRequest();
      x.open('GET',embUrl(),false);
      x.send(null);
      if(x.status!==200) throw new Error('HTTP '+x.status);
      embSyncN++;
      embApply(JSON.parse(x.responseText));
      return true;
    }catch(e){
      embFailedAt=Date.now();embSettle(false);embMissed=true;
      return false;
    }
  }
  function embKey(ref){
    if(!embLoaded) embEnsure();
    return embKeyRaw(ref);
  }
  function embKeyRaw(ref){
    if(!ref) return null;
    if(EMBED[ref]) return ref;
    /* plain legacy anchor: find it under any namespace, like resolveRef */
    if(String(ref).indexOf('::')<0){
      var suf='::'+ref,ks=Object.keys(EMBED);
      for(var i=0;i<ks.length;i++)
        if(ks[i].slice(-suf.length)===suf) return ks[i];
    }
    /* a version whose own copy is not here shows the cell's */
    return refVer(ref)?embKeyRaw(refCell(ref)):null;
  }
  /* The copy a ref shows. A live link is its own file's: what it last
     showed is kept apart (embLiveKey), so the files that keep the figure
     keep the copy they have. A figure with no copy and no notebook to draw
     it shows that one too, which is better than a blank. */
  function embKeyNow(ref){
    var k=embKey(ref),l=refIsLive(ref)||(!k&&!nbItem(ref))
      ?embLiveKey(ref):'';
    return l&&EMBED[l]?l:k;
  }
  function embLiveKey(ref){
    var k=refCell(ref||'')+'~live';
    return EMBED[k]?k:refCell(normRef(ref)||'')+'~live';
  }
  function embFor(ref){var k=embKeyNow(ref);return k?EMBED[k]:null;}
  function embItem(ref){
    var k=embKeyNow(ref); if(!k) return null;
    /* (a version that shows the cell's copy is still that version) */
    var own=refVer(k)===refVer(ref);
    if(own&&embItems[k]) return embItems[k];
    var e=EMBED[k],pr=splitRef(k);
    var it={title:e.title||'',kind:e.kind||'note',
      hasCode:!!e.code,nb:pr[0]||'',anchor:pr[1],
      ns:refCell(k)+refVer(ref),emb:true};
    if(own) embItems[k]=it;
    return it;
  }
  /* ---- The name a file's copy goes by ----
     A file's copies are taken into the store as it is read (embAbsorb).
     Where the store holds another copy of the cell, the file's gets a
     version of its own rather than being dropped, or the file would open
     with another file's figure and be saved with it. */
  /* one copy or two: its card as sameCardHtml tells it, and its code when
     both have it. Two different pictures are told apart first, without
     reading the rest */
  function embIs(a,b){
    if(!a||!b||!a.html||!b.html) return false;
    if(a.code&&b.code&&a.code!==b.code) return false;
    if(a.html===b.html) return true;
    function pic(h){var m=/\ssrc="(data:[^"]*)"/.exec(h);return m?m[1]:'';}
    return pic(a.html)===pic(b.html)&&sameCardHtml(a.html,b.html);
  }
  /* what a copy is, in seven letters: the same in every window and in the
     server (notebook/deck_copies.py) */
  function embSum(e){
    var s=embSums.get(e);
    if(!s) embSums.set(e,s=('000000'+JunoPptx._crc32(new TextEncoder().encode(
      String(e.html||'')+'\u0001'+String(e.code||''))).toString(36)).slice(-7));
    return s;
  }
  /* ...or, with `older`, one copy and what it was before: a figure that is
     updated takes the place of its older self (`was`, embPut) in every file
     that shows it, and what is read next can be a moment behind this
     window (the desktop app's project file, a file on disk) */
  function embSame(a,b,older){
    function was(x,y){return !!x.was&&x.was.indexOf(embSum(y))>=0;}
    return embIs(a,b)||!!(older&&a&&b&&a.html&&b.html&&(was(a,b)||was(b,a)));
  }
  /* The name for copy `e` of the ref `key`: that ref when it is the copy
     kept there or a version nothing else has, else the name the copy has
     here already, else that ref if it is free, else a new version of the
     cell. `older`: embSame's. */
  function embNameFor(key,e,older){
    /* a visited file's figure is never the cell of a notebook of the
       reader's, open here or not: it always goes by its version */
    if(typeof visitTakes==='function'&&visitTakes()){
      var vn=refVer(key)?key:refCell(key)+'~v'+embSum(e);
      while(EMBED[vn]&&EMBED[vn].html&&!embSame(EMBED[vn],e)) vn+='-2';
      return vn;
    }
    var at=EMBED[key];
    if(embSame(at,e,older)||(refVer(key)&&(!at||!at.html))) return key;
    var cell=refCell(key),has=Object.keys(EMBED).filter(function(x){
      return x!==key&&x.slice(0,cell.length)===cell&&refCell(x)===cell
        &&refVer(x)!=='~live'&&embSame(EMBED[x],e,older);})
      .sort(function(x,y){return x.length-y.length;})[0];
    if(has) return has;
    if(!at||!at.html) return key;
    var n=cell+'~v'+embSum(e),k=n,i=1;
    while(EMBED[k]&&EMBED[k].html) k=n+'-'+(++i);
    return k;
  }
  /* ...and `e` kept under it from now on */
  function embKept(key,e){
    var n=embNameFor(key,e);
    if(!EMBED[n]||!EMBED[n].html){embPut(n,e);embSaveSoon();}
    else embCode(n,e);
    return n;
  }
  /* the copy at `n`, if it was kept without any code, takes that of `e`,
     the same figure */
  function embCode(n,e){
    var at=EMBED[n];
    if(!e.code||at.code||!embIs(at,e)) return;
    if(typeof visitTakes==='function'&&visitTakes()) return;
    embPut(n,Object.assign({},at,{code:e.code}),at.was);
    embSaveSoon();
  }
  /* ---- A kept copy runs nothing ----
     A card's kept copy is HTML from a file that may be anybody's: an <img
     onerror>, a javascript: link or a frame's srcdoc could run in this
     page. So every kept copy (a frame's body and code, a locked version,
     the picture before a refresh, a collected cell's caption) is read
     through here, into a document of its own that runs and fetches
     nothing, with what would run taken out before any node reaches the
     page. What goes is what outputs.py _inert takes out of stored HTML:
     event handlers, javascript: addresses, scripts, embeds (a PDF or a
     picture held in the copy stays), and form handlers (a form's fields
     and buttons stay). One thing stays that goes there: a frame, which is
     how a Folium map or a widget is drawn. A frame that could be this
     page's own origin (a srcdoc, a page beside this one) is sealed off
     from it, scripts and all, as an HTML box is (53d). A copy's scripts
     are never run again on a slide (SemActivate draws Plotly's specs
     there and nothing else). Every regex is written where it is used,
     because a copy can be read while the script is still being evaluated
     (normPres). */
  function keptAttr(tag,name,v){
    if(/^(on|shadowroot|form(action)?$)/i.test(name)) return false;
    if(name==='data-plotly') return true;        /* its spec, read as JSON */
    /* a picture's bytes, not searched to their end */
    if(v.length>400&&tag!=='use'&&/^(src|href|xlink:href|poster|data-jvsrc)$/i.test(name)
       &&/^data:image\//i.test(v)) return true;
    if(v.indexOf(':')>=0&&/j[\x00-\x20]*a[\x00-\x20]*v[\x00-\x20]*a[\x00-\x20]*s[\x00-\x20]*c[\x00-\x20]*r[\x00-\x20]*i[\x00-\x20]*p[\x00-\x20]*t[\x00-\x20]*:|v[\x00-\x20]*b[\x00-\x20]*s[\x00-\x20]*c[\x00-\x20]*r[\x00-\x20]*i[\x00-\x20]*p[\x00-\x20]*t[\x00-\x20]*:/i
       .test(v)) return false;
    return !(tag==='use'&&/(^|:)href$/i.test(name)&&!/^\s*#/.test(v));
  }
  /* may an element stay: 1, its content in its place: 0, neither: -1 */
  function keptTag(tag,attr){
    if(/^(script|noscript|xmp|noembed|noframes)$/.test(tag)) return -1;
    if(tag==='meta') return attr('http-equiv')==null?1:0;
    if(tag==='embed'||tag==='object'){
      var v=[attr('src'),attr('data')].filter(function(x){return x!=null;});
      return v.length&&v.every(function(x){
        return /^data:(application\/pdf|image\/(png|jpe?g|gif|webp))[;,]/i
          .test(x);})?1:0;
    }
    return /^(frame|frameset|applet|portal|fencedframe|base|form|plaintext)$/
      .test(tag)?0:1;
  }
  /* does a frame's page belong to another site (and so not to this one) */
  function keptFrameAway(src,here){
    var u=null;
    try{u=new URL(src,here.href);}catch(e){return false;}
    return /^https?:$/.test(u.protocol)&&u.origin!==here.origin;
  }
  function keptFrame(f){
    var on=f.getAttribute('onload')||'',h=f.getAttribute('data-html');
    /* Folium before 0.13 wrote its map into its frame from an onload */
    if(h&&f.getAttribute('srcdoc')==null&&/contentDocument/.test(on))
      try{
        f.setAttribute('srcdoc',/atob/.test(on)?new TextDecoder().decode(
          Uint8Array.from(atob(h),function(c){return c.charCodeAt(0);}))
          :decodeURIComponent(h));
        f.removeAttribute('data-html');
      }catch(e){}
    if(f.getAttribute('srcdoc')!=null
       ||!keptFrameAway(f.getAttribute('src')||'',location))
      f.setAttribute('sandbox','allow-scripts');
  }
  function keptClean(root){
    /* ask the element itself, not what answers for it: a form with a
       field called `attributes` (or parentNode, or getAttribute) hands
       that field over in their place. And a name the page's own document
       answers to is no name in a copy: <img name=querySelector> would
       take it from the app */
    var E=Element.prototype,N=Node.prototype;
    function getter(o,k){
      var f=Object.getOwnPropertyDescriptor(o,k).get;
      return function(n){return f.call(n);};
    }
    var localName=getter(E,'localName'),ns=getter(E,'namespaceURI'),
      parent=getter(N,'parentNode'),first=getter(N,'firstChild'),
      firstEl=getter(E,'firstElementChild');
    [].forEach.call(root.querySelectorAll('*'),function(n){
      var tag=String(localName(n)||'').toLowerCase(),p=parent(n),c;
      var ok=keptTag(tag,function(k){return E.getAttribute.call(n,k);});
      if(ok<1&&p){
        while(!ok&&(c=first(n))) N.insertBefore.call(p,c,n);
        N.removeChild.call(p,n);
        return;
      }
      if(tag==='iframe') keptFrame(n);
      E.getAttributeNames.call(n).forEach(function(k){
        var v=E.getAttribute.call(n,k);
        /* (a sealed frame's page is its own affair) */
        if(tag==='iframe'&&/^(srcdoc|data-html)$/.test(k)) return;
        if(!keptAttr(tag,k,v)||(/^(name|id)$/i.test(k)
           &&(v in document||v in HTMLFormElement.prototype)))
          E.removeAttribute.call(n,k);
      });
      if(tag==='template'&&n.content) keptClean(n.content);
      /* text to one reader and markup to another, where the copy is
         written out again (a saved file, an export): said one way */
      if(ns(n)!=='http://www.w3.org/1999/xhtml'&&firstEl(n)
         &&/^(style|title|textarea|iframe)$/.test(tag))
        n.textContent=n.textContent;
      if(tag==='style'&&n.textContent.indexOf('<')>=0)
        n.textContent=n.textContent.replace(/<!-{2}|-->|<!\[CDATA\[|\]\]>/g,'')
          .replace(/</g,'\\3c ');
    });
    return root;
  }
  /* a kept copy's HTML as nodes that run nothing, in a <body> of their own */
  function keptBody(html){
    return keptClean(new DOMParser().parseFromString(
      '<!doctype html><body>'+String(html||''),'text/html').body);
  }
  /* ...its one element */
  function keptNode(html){return keptBody(html).firstElementChild;}
  /* the drawing in a figure's frame: in the page, or in a picture of its own */
  function figSvg(frame){
    var im=frame&&frame.querySelector('img'),
      x=im?mmdSvgOf(im.getAttribute('src')):'';
    return x?keptBody(x).querySelector('svg')
      :frame&&frame.querySelector('svg');
  }
  /* what a copy looks like as it is shown, when that may differ from how
     it is written: the notebook's card has its scripts, and a copy saved
     since has not (sameCardHtml) */
  function keptText(html){
    if(!/<(script|noscript|xmp|no(embed|frames)|i?frame|object|embed|applet|meta|base|form|style|template)\b|[\s"'\/](on\w+|form(action)?)\s*=|javascript/i
       .test(html)) return html;
    var n=keptNode(html);
    return n?n.outerHTML:'';
  }
  /* the parsed body node, cached — cellFacets asks often */
  function embBody(ref){
    var e=embFor(ref); if(!e||!e.html) return null;
    if(!e._node) e._node=keptNode(e.html);
    return embWhole(ref,e)||e._node;
  }
  /* A copy may have been kept without the names its drawing's parts are used
     by (stripIds). Where the notebook's card is the same figure it is shown
     in place of such a copy, and the next save keeps it. */
  function embWhole(ref,e){
    var n=e._node,c,b;
    if(e._bare===undefined) e._bare=!!n&&!!n.querySelector('svg')
      &&!n.querySelector('svg [id]')&&/\bhref="#|url\([^)]*#/.test(e.html);
    if(!e._bare||!(c=cardEl(ref))) return null;
    if(e._from===c) return e._whole;
    b=cloneBody(ref,1);
    if(!b||$$('.plotly-embed[data-plotly]',b).some(function(d){
      return !d.firstElementChild;})) return null;
    e._from=c;
    e._whole=sameCardHtml(e.html,b.outerHTML)?b:null;
    return e._whole;
  }
  /* What the refresh is about to destroy, kept for one step. This store
     has one slot per ref and no history, and nothing else in the deck can
     put a figure back: histState (the undo snapshot) does not carry
     EMBED, so Ctrl+Z cannot recover one. A resync changes nothing inside
     `pres`, so histPush's `st===histSnap` early return pushes no undo
     entry, and Ctrl+Z would rewind whatever slide edit came before. The
     version timeline is refs-only for the same reason. So the copy is
     kept one step deep, in memory, per ref. It is not a history: it
     undoes the click just made. */
  var EMBPREV={};
  function embStore(key,e){
    delete embWeak[key];   /* written on purpose: fresher than the file's */
    /* the same copy again is not a new copy. Every embedded save
       re-stores what it just read, and a store that discarded the parsed
       body, the virtual item and every frame built from it would make the
       first slide change after each save re-parse and re-decode its
       figures. Same four fields, same entry: keep it. */
    var was=EMBED[key];
    if(was&&was.html===String(e.html||'')
       &&was.code===(typeof e.code==='string'?e.code:'')
       &&was.title===String(e.title||'')&&was.kind===String(e.kind||''))
      return;
    /* a write that changes nothing is not a step to undo: embedAssets
       re-stores what it just read on every deliberate save, and each of
       those would otherwise overwrite the one slot that holds the copy
       a real refresh replaced */
    if(EMBED[key]&&EMBED[key].html
       &&!sameCardHtml(EMBED[key].html,String(e.html||'')))
      EMBPREV[key]={title:EMBED[key].title,kind:EMBED[key].kind,
        html:EMBED[key].html,code:EMBED[key].code||''};
    embPut(key,e,embWas(key,e));
  }
  /* What a copy put at `key` takes the place of: the sums (embSum) of the
     one there and of those before it. Kept with it until the desktop app's
     project file has it (embNoteHeld), so that a window closed before then
     comes back with the new one (embRehydrate). */
  function embWas(key,e){
    var at=EMBED[key];
    if(!at||!at.html) return null;
    var sum=embSum(e),l=[embSum(at)].concat(at.was||[]);
    return l.filter(function(s,i){
      return s!==sum&&l.indexOf(s)===i;}).slice(0,8);
  }
  /* with no step to undo: what embStore does after its EMBPREV
     bookkeeping. This browser's other windows are told (57x-windows.js).
     `was`: embWas's */
  function embPut(key,e,was){
    embSet(key,e,was);
    /* (a visited file's stays in this page: 57z3) */
    if(typeof visitEmb==='function'&&visitEmb(key)) return;
    if(typeof winCopyOut==='function') winCopyOut(key);
  }
  /* the store itself, and how the copies kept here come into it */
  function embSet(key,e,was){
    delete embWeak[key];
    EMBED[key]={title:String(e.title||''),kind:String(e.kind||''),
      html:String(e.html||''),code:typeof e.code==='string'?e.code:''};
    if(was&&was.length) EMBED[key].was=was;
    delete embItems[key];
    /* invalidation point 3 (see frameNodeCache): a frame rendered from
       the OLD embedded copy of this ref must rebuild from the new one */
    dropFrameCache(refVer(key)==='~live'?refCell(key):key);
  }
  /* `e`, which was replaced, at `k` again. Answers how many live links it
     cut: one draws from the notebook, and what it showed (~live) is a kept
     copy of its file from now on */
  function embPutBack(k,e){
    if(refVer(k)!=='~live'){
      embPut(k,e,embWas(k,e));
      if(!refIsLive(k)) return 0;
      setRefLive(k,0);
      return 1;
    }
    var refs=Object.keys((pres&&pres.live)||{}).filter(function(r){
      return embLiveKey(r)===k;});
    refs.forEach(function(r){refKeep(r,e);});
    return refs.length;
  }
  /* the other half: put back what the named refs replaced. Returns
     {n, unlinked}: how many actually had something to go back to (so a
     caller can say nothing rather than claim a restore it did not make),
     and how many stopped being live links on the way.

     The unlinking is deliberate. "Put it back" is a promise about what is
     seen, and a live link renders from the notebook, so restoring the
     snapshot under one would change the store and nothing on screen while
     the toast said it worked. Undo and "always show the notebook's current
     version" conflict; the click just made is the more explicit, and the
     caller says so. */
  function embRestore(keys){
    var n=0,unlinked=0;
    (keys||Object.keys(EMBPREV)).forEach(function(k){
      var p=EMBPREV[k]; if(!p||!p.html) return;
      unlinked+=embPutBack(k,p);
      delete EMBPREV[k];
      n++;
    });
    if(n){
      embSaveSoon();
      var l=stage.querySelector('.annot-layer');
      if(l&&pres.slides[cur]) renderAnnots(l,pres.slides[cur]);
      markDirty();
    }
    return {n:n,unlinked:unlinked};
  }
  /* a plain copy: the cached _node is a DOM element and would make the
     structured clone throw */
  function embPlain(e){
    var p={title:e.title,kind:e.kind,html:e.html,code:e.code||''};
    if(e.was) p.was=e.was;
    return p;
  }
  function embSaveSoon(now){
    /* (a visited file's copies are not kept: 57z3) */
    if(typeof visitTakes==='function'&&visitTakes()) return;
    clearTimeout(embSaveT);
    function all(){
      var out={};
      Object.keys(EMBED).forEach(function(k){
        if(typeof visitEmbIs==='function'&&visitEmbIs(k)) return;
        out[k]=embPlain(EMBED[k]);});
      return out;
    }
    function write(){
      embSaveT=null;
      /* the whole store replaces the stored one, so it waits until the
         stored one has been read back into it (embRehydrate) -- and,
         through that, until the project's copies are in too. Where other
         windows write it as well, one that is in it and not here is read
         back first; a page that is going has no time for that. */
      embIdbDone.then(function(){
        return !now&&typeof winMet!=='undefined'&&winMet
          ?idbEdit('emb:'+SCOPE,function(m){
            embReadBack(m,true);return all();})
          :idbPut('emb:'+SCOPE,all());
      }).catch(function(){});
    }
    if(now) write(); else embSaveT=setTimeout(write,1000);
  }
  /* a page that is going does not wait for that second (lastChance): a
     figure placed or updated a moment before would come back old, or
     missing */
  function embFlush(){if(embSaveT) embSaveSoon(true);}
  /* the open notebooks' card for a ref: a version of a cell is that cell's
     card, under the version's own name, and a bare ref is looked for in
     each of them */
  function nbItem(ref){
    var it=ITEMS[ref]||null;
    if(!it&&refVer(ref)&&ITEMS[refCell(ref)])
      it=Object.assign({},ITEMS[refCell(ref)],{ns:String(ref)});
    if(!it&&String(ref).indexOf('::')<0)
      for(var s=0;s<APP.order.length&&!it;s++)
        it=nbItem(nsKey(APP.order[s],ref));
    return it;
  }
  function resolveRef(ref){
    if(!ref) return null;
    var it=nbItem(ref);
    if(!it) return embItem(ref);
    /* drawn from the copy it has under this very name, if it has one: its
       file was opened before the notebook was */
    return it.ns!==ref&&EMBED[ref]?Object.assign({},it,{ns:String(ref)}):it;
  }
  /* the cell's whole name: in the notebook that is open, or as a copy of
     it is kept */
  function normRef(ref){
    if(!ref) return null;
    var it=nbItem(ref),k=it?null:embKey(ref);
    return it?it.ns:k?refCell(k)+refVer(ref):String(ref);
  }
  /* where the copy a ref shows is kept, and written: a live link's apart,
     another's under the ref itself when it has one there (embKeyRaw looks
     there first) */
  function embAt(ref){
    return refIsLive(ref)?embLiveKey(ref)
      :EMBED[ref]?String(ref):(normRef(ref)||ref);
  }
  /* a bare ref as the open notebook that has the cell names it, for a file
     being read. The copy kept under the bare one goes along, so it stays
     as it is until every copy kept here is in the store */
  function refNamed(ref){
    if(!embIdbIn||(!embLoaded&&!embEnsure())) return ref;
    var n=normRef(ref)||ref,e=n!==ref&&EMBED[ref];
    return e&&e.html?embKept(n,e):n;
  }
  /* `p`, which is to be compared with `to`: its figures by the names `to`
     has for the same copies. `older`: embSame's */
  function refsLike(p,to,older){
    var by=Object.create(null);
    embRefsOf(to).forEach(function(r){
      var c=refCell(r);(by[c]=by[c]||[]).push(r);});
    return refsAs(p,function(r){
      var l=by[refCell(r)],e=l&&l.indexOf(r)<0?embFor(r):null;
      return e&&l.filter(function(m){
        return embSame(embFor(m),e,older);})[0];
    });
  }
  /* A version of `now` that History has, by the names `now` goes by. A
     version holds refs and no pictures, and those of a file whose figures
     were given names as it was read (embAbsorb) still have the plain ones:
     each is the version of the cell that `now` shows, where that is one */
  function refsNow(p,now){
    var by=Object.create(null);
    embRefsOf(now).forEach(function(r){
      var c=refCell(r);by[c]=by[c]==null||by[c]===r?r:'';});
    return refsAs(p,function(r){return refVer(r)?null:by[refCell(r)];});
  }
  /* the cells and flip pages of `p`, each ref read as `fn` names it
     (nothing: as it is). In place */
  function refsAs(p,fn){
    function one(o){var n=o&&o.ref&&fn(o.ref);if(n) o.ref=n;}
    (p.slides||[]).concat(lecSlides(p)).forEach(function(s){
      ((s&&s.annots)||[]).forEach(function(a){
        if(!a) return;
        if(a.k==='cell') one(a);
        else if(a.k==='flip'&&Array.isArray(a.frames)) a.frames.forEach(one);
      });
    });
    (p.items||[]).forEach(function(it){
      one(it);((it&&it.under)||[]).forEach(one);});
    if(p.live&&typeof p.live==='object') Object.keys(p.live)
      .forEach(function(k){
        var n=fn(k);
        if(n&&n!==k){p.live[n]=p.live[k];delete p.live[k];}});
    return p;
  }
  /* The built-in ids are kept here, before the style registry fragment, so
     normPres never reaches an as-yet undefined BUILTIN_STYLE_IDS (and there
     is one canonical list). */
  var BUILTIN_STYLE_IDS=[
    'title','subtitle','h1','h2','h3','body','small','caption'];
  /* ---- A file's parts, made safe to draw ----
     A file may come from a script, another program or a merge done by hand.
     One value of another kind (`"text": 2024`, an object that is null) kept
     the whole file from opening, or its slide from being drawn. So a number
     where words belong is its words, and what cannot be read is left out,
     as the project file's reader leaves out a slide or an object that is
     none (presentations.py). A null says "none" and stays, and a number
     stays whatever it is. What a key holds is deck_schema.py's to say, and a
     test holds these lists to it. */
  var ANN_WORDS=('text html title label name alt style shape color fillc txcol '
      +'font align lang src url ref vkey poster motion blend ct').split(' '),
    ANN_NUMS=('x y w h fh x1 y1 x2 y2 size rot op '
      +'after chs txop bgop lh pspace paft posterT').split(' '),
    ANN_OBJS=('gen note win mo crop fp fps pfx adj grad tol tsh tgl walk film '
      +'mmd tie link anim outfx mk').split(' '),
    ANN_LISTS=('rows cats pts states lnk paths rings sliders pgAt '
      +'series frames more groups').split(' '),
    /* a table's own: a chart's `cols` is a table of colours */
    TBL_LISTS='cols ctype calc rules merge fills inks bolds'.split(' ');
  function isObj(v){return !!v&&typeof v==='object'&&!Array.isArray(v);}
  function fileObjs(v){return Array.isArray(v)?v.filter(isObj):[];}
  function fileWords(v){
    return typeof v==='string'?v
      :typeof v==='number'||typeof v==='boolean'?String(v):'';}
  function annRead(list){
    return fileObjs(list).map(function(a){
      function each(keys,ok,made){
        keys.forEach(function(k){
          if(a[k]==null||ok(a[k])) return;
          var v=made?made(a[k]):'';
          if(v==='') delete a[k]; else a[k]=v;
        });
      }
      function str(v){return typeof v==='string';}
      function num(v){return typeof v==='number';}
      each(ANN_WORDS,str,fileWords);
      each(ANN_NUMS,num,function(v){
        return str(v)&&v.trim()&&isFinite(+v)?+v:'';});
      each(ANN_OBJS,isObj);
      each(ANN_LISTS,Array.isArray);
      if(a.k==='table'){
        each(TBL_LISTS,Array.isArray);
        /* (a row of colours that is none keeps its place) */
        ['fills','inks','bolds'].forEach(function(k){
          if(a[k]) a[k]=a[k].map(function(r){
            return Array.isArray(r)?r:[];});});
      }
      if(a.rows) a.rows=a.rows.filter(Array.isArray).map(function(r){
        return r.map(fileWords);});
      if(a.cats) a.cats=a.cats.map(fileWords);
      ['series','frames','states','paths','sliders','lnk','more','groups']
        .forEach(function(k){if(a[k]) a[k]=annRead(a[k]);});
      if(a.grad&&a.grad.stops) a.grad.stops=fileObjs(a.grad.stops);
      if(a.pts) a.pts=a.pts.filter(function(p){
        return Array.isArray(p)&&num(p[0])&&num(p[1]);});
      return a;
    });
  }
  /* a table of objects by name (the masters, the components), or a list of
     them (the layouts), each with its own `items` or none */
  function fileTable(t){
    Object.keys(t).forEach(function(k){
      if(!isObj(t[k])) delete t[k];
      else if(t[k].items) t[k].items=annRead(t[k].items);
    });
    return t;
  }
  /* the guides drawn on a page: lines at x and y, boxes [x, y, w, h] */
  function guidesRead(g){
    function num(v){return typeof v==='number'&&isFinite(v);}
    ['x','y','b'].forEach(function(k){
      if(!(k in g)) return;
      g[k]=(Array.isArray(g[k])?g[k]:[]).filter(function(v){
        return k!=='b'?num(v):Array.isArray(v)&&v.length>3&&v.every(num);});
    });
    return g;
  }
  function normPres(p,stem,how){
    /* deep-copy a presentation, namespacing plain anchors (against
       `stem` when it came from one notebook, else best-effort);
       folder, title-slide text and free annotations ride along.
       Legacy grid-pane slides convert to preset cell-frame layouts.
       `how`: what embAbsorb makes of its copies. */
    /* A custom view has no slides to normalise — and it must keep kind /
       nb / style / view or it comes back as a plain deck and clicking its
       row opens the slide editor instead (that was the bug where a custom
       view "took you to the presentation below it"). */
    /* a collection is cells and notes, not slides (64-collections) */
    if(p&&p.kind==='collection') return colNorm(p,stem,how);
    /* a binder names presentations and has no slides of its own
       (57d-binders.js; typeof because a test lifts this alone) */
    if(p&&p.kind==='binder'&&typeof binderNorm==='function')
      return binderNorm(p);
    if(p&&p.kind==='view'){
      var v={name:String(p.name||'view'),kind:'view',slides:[],
        nb:typeof p.nb==='string'?p.nb:'',
        style:p.style?deep(p.style):{},
        view:p.view?deep(p.view):{}};
      if(typeof p.folder==='string'&&p.folder) v.folder=p.folder;
      return v;
    }
    /* what its refs are called here, by its own copies: read first */
    var names=null;
    function ns(a){
      if(!a) return null;
      if(names&&names[a]) return names[a];
      if(String(a).indexOf('::')>=0) return a;
      return stem?nsKey(stem,a):refNamed(a);
    }
    names=embAbsorb(p,ns,stem,how);
    /* a length in seconds or minutes: a number above zero, and not the
       Infinity JSON.parse makes of 1e999 (presentations.py _above_zero).
       A talk of Infinity minutes is written as null */
    function len(v){v=+v;return v>0&&isFinite(v)?v:0;}
    var out={name:String(p.name||'presentation'),
      slides:fileObjs(p.slides).map(function(s){
        var o={layout:s.layout,
          panes:(Array.isArray(s.panes)?s.panes:[]).map(ns)};
        /* Applying a template turns the old pane skeleton into free
           annotations (`layout: blank`). `lay` is the template id the
           gallery needs to keep its applied card selected after reload. */
        if(typeof s.lay==='string'&&s.lay) o.lay=s.lay;
        /* the name given to a version. It must be carried here, or it
           survives until the next load and then becomes "empty slide"
           again */
        if(typeof s.label==='string'&&s.label) o.label=s.label;
        /* the slide's label, the names a \ref finds it by */
        if(typeof s.lbl==='string'&&s.lbl) o.lbl=s.lbl;
        /* this slide's own page size */
        if(typeof s.page==='string'&&s.page) o.page=s.page;
        /* which section this slide sits in. The order of the sections is
           not stored: it is read back off the slide list, so reordering
           slides can never desynchronise it */
        if(typeof s.sec==='string'&&s.sec) o.sec=s.sec;
        /* the part this slide was copied from: the section it came in
           with, whose link names the presentation */
        if(typeof s.lk==='string'&&s.lk) o.lk=s.lk;
        /* the collection box this slide shows (an item's id), and what its
           speaker notes last took from the box's linked items (a hash), so
           Update can tell the user's own notes from its own */
        if(typeof s.ci==='string'&&s.ci) o.ci=s.ci;
        if(typeof s.cs==='string'&&s.cs) o.cs=s.cs;
        /* ...and the parts of its box it was given ('' for none: that is
           an answer too), so a part you deleted is not put back */
        if(typeof s.cp==='string'&&o.ci) o.cp=s.cp;
        /* optional, and which named cuts this slide is in. Membership
           lives on the slide so it survives every splice and drag, as
           s.sec does above. */
        if(s.opt) o.opt=1;
        /* hidden: in the deck, never played (PowerPoint's Hide Slide). Not
           the same as optional, which plays unless running late. */
        if(s.hide) o.hide=1;
        /* made for the rest of a references box, and taken away again when
           the list fits (bibFit) */
        if(s.bibAuto) o.bibAuto=1;
        /* which version group this slide belongs to: the first of a
           contiguous run is the main, so nothing else is stored */
        if(typeof s.alt==='string'&&s.alt) o.alt=s.alt;
        /* how this slide arrives. Per slide, because a deck-wide setting
           cannot say "this one flies in from the last". '' is a valid
           answer: Cut inside a section that fades is stored as '', so a
           truthiness test would drop it on every reload and the slide
           would fade again. */
        if(typeof s.trans==='string') o.trans=s.trans;
        /* how long it takes, in seconds; absent is its kind's own */
        if(len(s.tdur)) o.tdur=len(s.tdur);
        /* adv: seconds before it moves on by itself. advb: seconds
           between its clicks, which also happen by themselves. A mouse
           press does not move it on. */
        if(advSec(s.adv)) o.adv=advSec(s.adv);
        if(advSec(s.advb)) o.advb=advSec(s.advb);
        if(s.advc) o.advc=1;
        if(Array.isArray(s.cuts)&&s.cuts.length)
          o.cuts=s.cuts.filter(function(c){
            return typeof c==='string'&&c;});
        /* per-slide look and pane organisation. A field not listed here
           is lost on the next load */
        if(typeof s.bg==='string'&&s.bg) o.bg=s.bg;
        if(s.bgp&&fpNorm(s.bgp)) o.bgp=fpNorm(s.bgp);
        /* speaker notes and the per-slide time goal: the user's, never
           drawn on the page, and lost on every reload unless listed
           here */
        if(typeof s.notes==='string'&&s.notes) o.notes=s.notes;
        /* comments, pinned to the slide or an object: the working deck's,
           like the notes, and never drawn in the talk */
        if(Array.isArray(s.comments)){
          var cms=s.comments.filter(function(c){
            return c&&typeof c==='object'&&typeof c.text==='string'
              &&c.text;}).map(deep);
          if(cms.length) o.comments=cms;
        }
        if(typeof s.goal==='number'&&len(s.goal)) o.goal=s.goal;
        /* the slide's recorded narration: a reference into the media
           store, the bytes riding in p.media like a clip's */
        if(s.narr&&typeof s.narr==='object'&&typeof s.narr.vkey==='string'
           &&s.narr.vkey){
          o.narr={vkey:s.narr.vkey};
          if(len(s.narr.dur)) o.narr.dur=len(s.narr.dur);
          /* the clicks it was recorded with, [seconds, clicks shown] (an
             empty list is kept, since it still means "moves on when the
             voice ends"), and the clicks shown at its start */
          if(Array.isArray(s.narr.clk))
            o.narr.clk=s.narr.clk.filter(function(c){
              return Array.isArray(c)&&typeof c[0]==='number'&&c[0]>=0
                &&isFinite(c[0])&&typeof c[1]==='number'&&c[1]>=0
                &&isFinite(c[1]);
            }).map(function(c){return [c[0],Math.floor(c[1])];});
          if(typeof s.narr.n0==='number'&&s.narr.n0>=1&&len(s.narr.n0))
            o.narr.n0=Math.floor(s.narr.n0);
        }
        /* the slide's durable name. Minted on first rehearsal, it is what
           lets a run made on Tuesday be compared with one made on Friday
           after the deck was reordered. The times are not here on
           purpose: they live beside the deck, because a rehearsal is not
           a property of the document. */
        if(typeof s.sid==='string'&&s.sid) o.sid=s.sid;
        if(s.border) o.border=deep(s.border);
        if(s.grpmeta) o.grpmeta=deep(s.grpmeta);
        /* which master this slide wears: a look it inherits live
           (background and furniture), resolved at render time, never
           stamped. Absent means none, so decks saved before masters
           existed need no migration. */
        if(typeof s.mast==='string'&&s.mast) o.mast=s.mast;
        /* the authored reading order: oids, first to last. Absent means
           automatic (top-to-bottom, left-to-right). Unlisted here it is
           lost on the next load. */
        if(Array.isArray(s.rord)&&s.rord.length){
          var ro=s.rord.filter(function(x){
            return typeof x==='string'&&x;});
          if(ro.length) o.rord=ro;
        }
        if(s.layout==='title'){
          o.title=String(s.title||'');o.sub=String(s.sub||'');
          if(s.tprops) o.tprops=deep(s.tprops);
          if(s.sprops) o.sprops=deep(s.sprops);
          /* where the two stand when the file does not say. Filled in as
             it is read: filled in as the slide is drawn, they would be a
             change to a file that was only looked at (typeof because a
             test lifts this alone) */
          if(typeof titleProps==='function'){
            titleProps(o,'t');titleProps(o,'s');}
        }
        if(Array.isArray(s.annots)&&s.annots.length)
          o.annots=annRead(deep(s.annots));
        (o.annots||[]).forEach(function(a){
          if(a.k==='cell'&&a.ref) a.ref=ns(a.ref);
          /* a flip book's frames hold the same kind of ref, one per
             frame. Missing this line is not a subtle bug: the deck
             reloads with every frame blank. */
          if(a.k==='flip'&&Array.isArray(a.frames))
            a.frames.forEach(function(f){
              if(f&&f.ref) f.ref=ns(f.ref);});
          if(a.fp||a.fps) fpTidy(a);
          if(a.k==='text'&&a.maths) eqTidy(a);
          if(a.states||a.stp) stpNorm(a);   /* its steps (47f) */
          /* a merged shape's rings (35b): kept only on a merged shape, and
             one whose rings are no use is drawn as a rectangle */
          if(a.shape==='free'&&typeof shbRingsNorm==='function'){
            var rg=shbRingsNorm(a.rings);
            if(rg) a.rings=rg; else {a.shape='rect';delete a.rings;}
          } else if('rings' in a&&a.shape!=='free') delete a.rings;
        });
        /* steps hidden in the code trace (namespaced refs) */
        if(Array.isArray(s.hidden)&&s.hidden.length)
          o.hidden=s.hidden.map(ns).filter(Boolean);
        /* legacy pane layouts -> cell frames at the preset rects */
        if(o.layout!=='title'){
          if(PRESETS[o.layout]){
            var rects=PRESETS[o.layout];
            o.annots=o.annots||[];
            for(var i=0;i<rects.length;i++){
              o.annots.push({k:'cell',x:rects[i][0],y:rects[i][1],
                w:rects[i][2],h:rects[i][3],
                ref:o.panes[i]||null});
            }
          }
          o.layout='blank';
        }
        o.panes=[];
        return o;
      })};
    if(typeof p.folder==='string'&&p.folder) out.folder=p.folder;
    /* the collection this deck was made from, or made into. Each slide
       names its box (s.ci); the objects showing it (a.ci) ride in the
       slides' annots. */
    if(p.col&&typeof p.col==='object'&&typeof p.col.name==='string'
       &&p.col.name){
      out.col={name:p.col.name};
      if(/^(slides|notes|none)$/.test(p.col.under||''))
        out.col.under=p.col.under;
      /* ...and what it last took, so a reload can still say "changed",
         and the boxes it has seen, so one left out is not "new" */
      if(typeof p.col.sig==='string'&&p.col.sig) out.col.sig=p.col.sig;
      if(Array.isArray(p.col.known))
        out.col.known=p.col.known.filter(function(x){
          return typeof x==='string'&&x;});
    }
    if(p.showNums) out.showNums=1;   /* keep the slide-numbers preference */
    if(p.tapzoom) out.tapzoom=1;     /* tap-to-enlarge, same rule */
    /* the code trail under the slide, switched off. Same truthy -> 1
       storage as the two flags above; it is a suppression rather than an
       opt-in so an old deck keeps the trail it had. */
    if(p.hideTrace) out.hideTrace=1;
    /* the code boxes run on their own, sharing no variables; absent, they
       share them (Code > Share variables) */
    if(p.cbIso) out.cbIso=1;
    /* the code boxes can be typed in while presenting */
    if(p.cbLive) out.cbLive=1;
    /* runnable code has its Run button in the show */
    if(p.cbShowRun) out.cbShowRun=1;
    /* no Run button down the side of runnable code */
    if(p.cbBtnOff) out.cbBtnOff=1;
    /* Run on the output's top left instead */
    if(p.cbBtnOut) out.cbBtnOut=1;
    /* the folder Python reads: its name and the id the browser keeps the
       link under, never its files */
    if(p.cbDir&&typeof p.cbDir==='object'&&typeof p.cbDir.id==='string'
      &&p.cbDir.id)
      out.cbDir={id:p.cbDir.id,name:String(p.cbDir.name||'')};
    /* the presentation's scripts: each a named file and its source, and
       whether it runs at start; what a run said is never kept */
    if(Array.isArray(p.scripts)){
      var scs=p.scripts.filter(function(x){
        return x&&typeof x==='object'&&typeof x.id==='string'&&x.id
          &&typeof x.name==='string'&&x.name;}).map(function(x){
        var o={id:x.id,name:x.name,text:String(x.text||'')};
        if(x.init) o.init=1;
        return o;
      });
      if(scs.length) out.scripts=scs;
    }
    if(typeof p.page==='string'&&p.page) out.page=p.page;  /* page preset */
    /* A logbook or a starboard is a deck that edits as a document of
       running text (57h) or as an endless board (57i); 57g-kinds.js says
       which. Its running text (`flow`, words like a text box's), its
       margins in mm (`lbm`), a board's starting point (`sbv`, in its
       frame's percent) and the documents grouped with it (`group`, by
       name) ride with it. */
    if(p.kind==='logbook'||p.kind==='starboard') out.kind=p.kind;
    /* a notes page (59-notes.js): its notes and its labels */
    if(p.kind==='notes'){
      out.kind='notes';
      if(typeof jnNormCards==='function') jnNormCards(p,out);
      if(!out.slides.length) out.slides.push(emptySlide());
    }
    if(p.flow&&typeof p.flow==='object'){
      var fl={k:'text',text:String(p.flow.text||'')};
      if(typeof p.flow.html==='string'&&p.flow.html) fl.html=p.flow.html;
      out.flow=fl;
    }
    /* each further section's own running text, by section id */
    if(p.flows&&typeof p.flows==='object'&&!Array.isArray(p.flows)){
      var fls={};
      Object.keys(p.flows).forEach(function(id){
        var f=p.flows[id];
        if(!/^[A-Za-z0-9_-]{1,40}$/.test(id)||!f||typeof f!=='object') return;
        var o={k:'text',text:String(f.text||'')};
        if(typeof f.html==='string'&&f.html) o.html=f.html;
        fls[id]=o;
      });
      if(Object.keys(fls).length) out.flows=fls;
    }
    /* how its equations are numbered */
    var eqn=typeof eqnoNorm==='function'?eqnoNorm(p.eqno):null;
    if(eqn) out.eqno=eqn;
    if(p.lbtrack) out.lbtrack=1;   /* changes are tracked */
    if(p.lbhn) out.lbhn=1;   /* its headings are numbered */
    /* its typefaces: the words' and the headings' */
    if(p.lbfont&&typeof p.lbfont==='object'){
      var lf={};
      ['t','h'].forEach(function(k){
        var v=p.lbfont[k];
        if(typeof v==='string'&&v.trim()) lf[k]=v.trim().slice(0,80);});
      if(lf.t||lf.h) out.lbfont=lf;
    }
    /* its page numbers, by section */
    var lpn=typeof lbPnNorm==='function'?lbPnNorm(p.lbpn):null;
    if(lpn) out.lbpn=lpn;
    /* a section's own paper, margins, columns and first page (57h7) */
    var lsp=typeof lbSpNorm==='function'?lbSpNorm(p.lbsp):null;
    if(lsp) out.lbsp=lsp;
    if(p.lbeo) out.lbeo=1;   /* odd and even pages' headers */
    /* its words hyphenated, and its language */
    if(p.lbhy) out.lbhy=1;
    /* its line numbers */
    var lln=typeof lbLnNorm==='function'?lbLnNorm(p.lbln):null;
    if(lln) out.lbln=lln;
    var lang=typeof lbLangOk==='function'?lbLangOk(p.lblang):'';
    if(lang) out.lblang=lang;
    /* what Proofread has been told to ignore */
    var lok=typeof lbProofOkNorm==='function'?lbProofOkNorm(p.lbok):null;
    if(lok) out.lbok=lok;
    /* what its word count leaves out, and its word limit */
    var lwc=typeof lbWcNorm==='function'?lbWcNorm(p.lbwc):null;
    if(lwc) out.lbwc=lwc;
    /* its named values */
    var vls=typeof valNorm==='function'?valNorm(p.vals):null;
    if(vls) out.vals=vls;
    /* the versions of a logbook's pages, by the group id their paragraphs
       carry */
    if(p.lbver&&typeof p.lbver==='object'&&!Array.isArray(p.lbver)){
      var lv={};
      Object.keys(p.lbver).forEach(function(id){
        var g=p.lbver[id];
        if(!/^[A-Za-z0-9_-]{1,24}$/.test(id)||!g||!Array.isArray(g.v)||g.v.length<2) return;
        var vs=g.v.filter(function(v){return v&&typeof v==='object';}).map(function(v){
          return {name:String(v.name||'Version').slice(0,60),html:String(v.html||'')};});
        if(vs.length<2) return;
        var on=Math.max(0,Math.min(vs.length-1,(+g.on)|0));
        lv[id]={on:on,v:vs};
      });
      if(Object.keys(lv).length) out.lbver=lv;
    }
    /* a logbook's footnotes, by the id their mark names */
    if(p.lbfn&&typeof p.lbfn==='object'&&!Array.isArray(p.lbfn)){
      var fns={};
      Object.keys(p.lbfn).forEach(function(id){
        var f=p.lbfn[id];
        if(/^[A-Za-z0-9_-]{1,40}$/.test(id)&&f&&typeof f==='object')
          fns[id]={t:String(f.t||'')};
      });
      if(Object.keys(fns).length) out.lbfn=fns;
    }
    if(p.lbm&&typeof p.lbm==='object'){
      var lm={};
      ['t','r','b','l'].forEach(function(k){
        var v=p.lbm[k]==null?NaN:+p.lbm[k];   /* null is not 0 */
        if(isFinite(v)&&v>=0&&v<=200) lm[k]=Math.round(v*100)/100;});
      if(Object.keys(lm).length===4) out.lbm=lm;
    }
    if(p.sbv&&typeof p.sbv==='object'&&p.sbv.x!=null&&isFinite(+p.sbv.x)
       &&p.sbv.y!=null&&isFinite(+p.sbv.y)&&len(p.sbv.w))
      out.sbv={x:+p.sbv.x,y:+p.sbv.y,w:+p.sbv.w};
    /* its look: the grid and the star (57i) */
    var sbl=p.sbl&&typeof sbNormLook==='function'?sbNormLook(p.sbl):null;
    if(sbl) out.sbl=sbl;
    if(Array.isArray(p.group)){
      var gp=p.group.filter(function(g,i,a){
        return typeof g==='string'&&g&&a.indexOf(g)===i;});
      if(gp.length) out.group=gp;
    }
    /* the page background survives every load path: normPres dropping it
       would turn saved white posters navy again. It survives as
       tokens.c.page, below, after the tokens object itself has been
       copied in. */
    /* trim marks are a print decision and must be carried across loads */
    if(p.cropMarks) out.cropMarks=1;
    if(typeof p.talkMins==='number'&&len(p.talkMins)) out.talkMins=p.talkMins;
    /* the show runs by itself, round and round */
    if(p.auto&&advAutoNorm(p.auto)) out.auto=advAutoNorm(p.auto);
    /* the name of a talk's own slides, when not the talk's */
    if(typeof p.ownName==='string'&&p.ownName) out.ownName=p.ownName;
    if(typeof p.notes==='string'&&p.notes) out.notes=p.notes;
    if(Array.isArray(p.pad)&&p.pad.length)
      out.pad=deep(p.pad);
    /* the text types this deck invented. Filtered on the way in: an entry
       with no id is unusable, and one claiming a built-in id would
       silently redefine Heading 1 for everybody who opened the file.
       It cannot ride the ['wmark','head','foot','styles'] loop below —
       that loop takes objects and this is a list. */
    /* the slide layouts this deck designed. Filtered like types: an entry
       with no id or no slot list is unusable, and one claiming a built-in
       id would redefine "Title" for everyone who opened the file. */
    if(Array.isArray(p.layouts)&&p.layouts.length){
      var lys=[];
      p.layouts.forEach(function(l){
        if(!l||typeof l!=='object'||!l.id) return;
        if(!Array.isArray(l.items)) return;
        if(LAYOUTBYID&&LAYOUTBYID[l.id]) return;
        l=deep(l);l.items=annRead(l.items);lys.push(l);
      });
      if(lys.length) out.layouts=lys;
    }
    if(Array.isArray(p.types)&&p.types.length){
      var tps=[];
      p.types.forEach(function(t){
        if(!t||typeof t!=='object'||!t.id) return;
        if(BUILTIN_STYLE_IDS.indexOf(t.id)>=0) return;
        tps.push(deep(t));
      });
      if(tps.length) out.types=tps;
    }
    /* the section names, filtered to ids a slide actually uses. A blind
       deep copy (as the wmark/head/foot/styles line does) would hoard
       entries for sections that no longer have a slide, and the key would
       never empty again. Dropping it when it does empty keeps a deck that
       never used sections serialising as before. */
    if(p.sections&&typeof p.sections==='object'){
      var used={},keep={},anySec=false;
      out.slides.forEach(function(s2){if(s2.sec) used[s2.sec]=1;});
      Object.keys(p.sections).forEach(function(k){
        if(!used[k]) return;
        var d=p.sections[k]; if(!d) return;
        keep[k]={name:String(d.name||'Untitled section')};
        if(d.fold) keep[k].fold=1;
        /* a section's default arrival, which makes section transitions
           real */
        if(typeof d.trans==='string'&&d.trans) keep[k].trans=d.trans;
        /* a section's own colour, when the author chose one */
        if(/^#[0-9a-f]{6}$/i.test(d.color||'')) keep[k].color=d.color;
        /* the presentation this section shows, when it is a part */
        if(d.link&&typeof d.link==='object'&&typeof d.link.deck==='string'
           &&d.link.deck){
          keep[k].link={deck:d.link.deck,sig:String(d.link.sig||''),
            at:len(d.link.at)};
          /* its slides edited here, and written back there */
          if(d.link.edit) keep[k].link.edit=1;
        }
        anySec=true;
      });
      if(anySec) out.sections=keep;
    }
    /* deck-level furniture, same rule as the page background: if it is
       forgotten on load, a saved deck loses its footer. `tokens` joins
       them: an item that references '@accent' in a deck that has
       forgotten what accent means renders the fallback, a silent
       failure. */
    /* `guides` joins them. normPres rebuilds `out` field by field, so a
       deck-level key it does not name does not survive. Guides were named
       in histRestore's key list but not here: a guide would survive Ctrl+Z
       and the localStorage draft, then vanish when the deck was re-opened
       from the saved copy, the project file or a loaded JSON. */
    /* `bib` (the deck's own bibliography) and `cite` (how it cites) join
       the list, and `slot`: which type a layout's slot actually gets, so a
       variation the user chose survives into the next new slide. Keep this
       a clean array literal: the schema parity test reads these names
       straight out of it to learn what normPres keeps, and a comment
       between the brackets hides them from it. */
    ['wmark','head','foot','styles','tokens',
     'components','cuts','guides','masters','bib','bibg','cite','slot','scale']
      .forEach(function(k){
      /* an empty one is nothing. Opening the references makes one to put
         them in, and a file only looked at is the file it was */
      if(p[k]&&typeof p[k]==='object'&&!Array.isArray(p[k])
         &&Object.keys(p[k]).length) out[k]=deep(p[k]);
    });
    if(out.guides) guidesRead(out.guides);
    ['masters','components','cuts'].forEach(function(k){
      if(out[k]) fileTable(out[k]);});
    if(out.tokens&&out.tokens.c&&!isObj(out.tokens.c)) delete out.tokens.c;
    if(typeof lbEvenNorm==='function'){lbEvenNorm(out.head);lbEvenNorm(out.foot);}
    /* the deck's word and paragraph styles */
    if(p.tstyles&&typeof p.tstyles==='object'
       &&Object.keys(p.tstyles).length) out.tstyles=deep(p.tstyles);
    /* presenting: the way into each presentation in it */
    if(p.xfer&&typeof p.xfer==='object'){
      var xf={};
      var xt=transCross(p.xfer.tr);           /* its direction too */
      if(xt) xf.tr=xt;
      if(p.xfer.card) xf.card=1;
      if(xf.tr||xf.card) out.xfer=xf;
    }
    /* each presentation's name on its slides, and its numbers */
    if(p.pzMark&&typeof p.pzMark==='object'){
      var pm={};
      if(['bl','br','tl','tr'].indexOf(p.pzMark.at)>=0) pm.at=p.pzMark.at;
      if(p.pzMark.renum) pm.renum=1;
      if(pm.at||pm.renum) out.pzMark=pm;
    }
    /* the animation rule New slide gives the slides it makes */
    if(p.animRule&&typeof p.animRule==='object'
       &&Object.keys(p.animRule).length) out.animRule=deep(p.animRule);
    /* the brand kit it uses, whole */
    var bkit=typeof kitNorm==='function'?kitNorm(p.kit):null;
    if(bkit) out.kit=bkit;
    /* the ink kept of its lectures */
    var lecs=(Array.isArray(p.lecs)&&p.lecs.length
      &&typeof lecNorm==='function')?lecNorm(p.lecs,stem,{names:names}):[];
    if(lecs.length) out.lecs=lecs;
    /* a saved pres.pageBg becomes the page token. It was a second store
       for one colour and won over the token at render time, so it takes
       the token's place here: a deck renders as before and there is one
       answer (deckPageBg). '@page' was a theme's way of saying "the
       token", which is the default. */
    if(typeof p.pageBg==='string'&&p.pageBg&&p.pageBg!=='@page'){
      out.tokens=out.tokens||{};
      out.tokens.c=out.tokens.c||{};
      out.tokens.c.page=p.pageBg;
    }
    /* a logbook's stamped white page is Auto. Every new logbook, and every
       .docx opened as one, was given a white page of its own that nobody
       chose, which kept the page white under every app theme while the
       ribbon said Auto. A logbook whose tokens are that white page and
       nothing else follows the app's theme on screen and prints white. A
       white chosen in Background > Page colour carries tokens.pgSet and
       stays. */
    if(out.kind==='logbook'&&out.tokens&&out.tokens.c
       &&Object.keys(out.tokens).join()==='c'
       &&Object.keys(out.tokens.c).join()==='page'
       &&String(out.tokens.c.page).toLowerCase()==='#ffffff')
      delete out.tokens;
    /* which figures are live links. Ref-keyed and namespaced as the emb
       keys are, so the two agree about what "this figure" means
       after a notebook is re-registered. Absence means kept: decks written
       before live links hold snapshots, and rendering those is the point
       of having them. */
    out.live={};
    if(p.live&&typeof p.live==='object')
      Object.keys(p.live).forEach(function(k){
        if(p.live[k]) out.live[ns(k)||k]=1;});
    /* the clips ride the same rule as `emb`: absorbed into the session
       store and IndexedDB on the way in, never kept on `out` */
    if(p.media&&typeof p.media==='object'&&typeof mediaAbsorb==='function')
      mediaAbsorb(p);
    /* linked sets open as links with a direction */
    if(typeof lnkFromLoose==='function') lnkFromLoose(out);
    /* Size and Position links are two links each */
    if(typeof lnkSplitOld==='function') lnkSplitOld(out);
    return out;
  }
  /* A saved thing's embedded copies into the session store: a deck's
     (normPres) and a collection's (colNorm) by the one rule. They ride the
     file and not the object, so frames still render when the notebook never
     opens, while drafts written on every edit stay ref-sized.
     Answers what its refs are called here, {its ref: the name}, or null
     when they stay as they are. A copy this session holds is never written
     over: EMBED is shared by every file, so another copy of the same cell
     is kept under a version of its own (embNameFor) and the file's refs are
     read as that version.
     `how`: `older`, a copy the one here took the place of counts as that
     one; `first`, the refs keep their names whatever is here, for a live
     session, whose changes name them on every computer; `names`, the names
     settled already, for the slides kept of a deck's lectures. */
  function embAbsorb(p,ns,stem,how){
    how=how||{};
    var names=how.names||null;
    if(!p.emb||typeof p.emb!=='object') return names;
    /* nothing is compared with a store the project's copies are not in */
    if(embBootDone) embEnsure();
    Object.keys(p.emb).forEach(function(k){
      var e=p.emb[k];
      if(!e||typeof e.html!=='string'||!e.html) return;
      var key=ns(k)||k,live=!!(p.live&&p.live[k]);
      /* a bare ref only a kept copy answered for, and with another figure:
         that copy is of some other notebook's cell */
      if(key!==k&&!stem&&!ITEMS[refCell(key)]&&EMBED[key]
         &&!embIs(EMBED[key],e)) key=k;
      var n=how.first?key:live?refCell(key):embNameFor(key,e,how.older);
      if(!names) names=Object.create(null);
      names[k]=names[key]=n;
      if(live) n=refCell(key)+'~live';
      if(EMBED[n]&&EMBED[n].html){embCode(n,e);return;}
      embStore(n,e);
      /* absorbed ahead of the copies kept here: those win when they
         arrive (embApply, embRehydrate) */
      if(!embIdbIn) embWeak[n]=stem||1;
    });
    embSaveSoon();
    return names;
  }
  function registerShell(stem,data){
    deckViewChanged(stem);   /* its cards are what a frame resolves to */
    Object.keys(ITEMS).forEach(function(k){
      if(ITEMS[k].nb===stem) delete ITEMS[k];});
    SHELLITEMS[stem]=[];
    (data.items||[]).forEach(function(it){
      var o={};for(var k in it) o[k]=it[k];
      o.nb=stem;o.ns=nsKey(stem,it.anchor);
      ITEMS[o.ns]=o;SHELLITEMS[stem].push(o.ns);
      /* also resolve by the card slug so decks saved before anchors
         became positional still find their frames (unchanged cards) */
      if(it.card){
        var alias=nsKey(stem,it.card);
        if(alias!==o.ns&&!ITEMS[alias]) ITEMS[alias]=o;
      }
    });
    nbPres=nbPres.filter(function(p){return p.origin!==stem;});
    (data.presentations||[]).forEach(function(p){
      var cp=normPres(p,stem);cp.origin=stem;nbPres.push(cp);
    });
  }
  function unregisterShell(stem){
    deckViewChanged(stem);
    Object.keys(ITEMS).forEach(function(k){
      if(ITEMS[k].nb===stem) delete ITEMS[k];});
    delete SHELLITEMS[stem];
    nbPres=nbPres.filter(function(p){return p.origin!==stem;});
  }
  /* ingest every notebook the page carries. Called from the boot
     sequence at the end of the file — nothing executes here at load. */
  function initShellRegistry(){
    APP.order.forEach(function(stem){
      registerShell(stem,APP.shells[stem].data||{});});
  }

  /* ---------- saved presentations: project file + notebook-embedded --- */
  /* the project revision this page was built from; echoed back on every
     save so the server can refuse a write that has not seen another
     window's changes (see the 409 branch in saveToProject) */
  var projectRev=(APP.project&&typeof APP.project.rev==='number')
    ?APP.project.rev:0;
  var projectPres=[];
  /* The project's saved files, read from the page (the boot sequence). Not
     as this part loads: normPres asks later parts what a named value, a
     word limit or a language is, and until their tables are assigned the
     answer is that the file has none.
     normPres builds every deck afresh and copies each object it keeps, so
     the boot list needs no deep() of its own first. The boot copy is let
     go once read: nothing else reads it, and holding it would keep every
     byte the page arrived with alive for the session. */
  function projectPresRead(){
    if(!APP.project) return;
    if(Array.isArray(APP.project.presentations))
      projectPres=APP.project.presentations.map(function(p){
        return normPres(p);});
    APP.project.presentations=null;
  }
  function allSaved(){
    var out=[],seen={};
    projectPres.forEach(function(p){out.push(p);seen[p.name]=1;});
    nbPres.forEach(function(p){
      var n=p.name;
      if(seen[n]) n=p.name+' ('+p.origin+')';
      if(seen[n]) return;
      var cp=deep(p);cp.name=n;out.push(cp);seen[n]=1;
    });
    return out;
  }
  /* the one allSaved() lists under this name. Only that one is copied: a
     notebook's presentations are whole files, pictures and all, and one
     press of a button asks for a file by name dozens of times. */
  function savedByName(name){
    var p=savedRawByName(name);
    if(!p||projectPres.indexOf(p)>=0) return p;
    var cp=deep(p);cp.name=name;
    return cp;
  }

  /* ---------- draft persistence scope ---------- */
  var SCOPE=APP.mode==='app'?'proj:'+(APP.root||'')
    :APP.mode==='web'?'web:'+location.pathname
    :(APP.order.length>1
      ?'bundle:'+APP.order.slice().sort().join('+')
      :(APP.order[0]||document.title));
  var PFX='sempres:'+SCOPE+':';
  /* what each window keeps for itself (the file shown last, the file each
     project showed last, each project's open tabs) is read from this
     window's sessionStorage first and written there too; the copy in
     localStorage seeds a new window (57x-windows.js) */
  function lsWin(k){
    return k===PFX+'last'||k===PFX+'binder-at'||k===PFX+'proj-tabs';
  }
  function lsGet(k){
    /* what a visit keeps to itself (57z3), here and in lsSet, ssGet, ssSet
       and the drafts below. (typeof: tests lift these alone) */
    if(typeof visitGot==='function'){
      var vg=visitGot(k);if(vg!=null) return vg;}
    if(lsWin(k)){var s=ssGet(k);if(s!=null) return s;}
    try{return localStorage.getItem(k);}catch(e){return null;}
  }
  /* A silent persistence layer is worse than none. QuotaExceededError must
     be reported, not swallowed: once a draft outgrows the ~5MB budget
     every later write is discarded, and the Save button would go on
     saying "Kept in this browser". In the browser and static builds this
     store is the presentation, so what is lost is the only copy. lsFull
     records that it happened so the readout and the Save button can say
     so. */
  var lsFull=false;
  /* `quiet`: the write is a convenience copy (the deck's real home is a
     file or the project), so a full browser does not mean the edit was
     not kept and must not say so. The flag is still recorded, so the
     readout can tell the truth for a deck whose only home is the
     browser. */
  function lsSet(k,v,quiet){
    if(typeof visitPut==='function'&&visitPut(k,v)) return true;
    if(lsWin(k)) ssSet(k,v);
    try{
      localStorage.setItem(k,v);
      if(lsFull){lsFull=false;if(typeof status==='function') status();}
      return true;
    }catch(e){
      /* Firefox reports NS_ERROR_DOM_QUOTA_REACHED, Safari a bare
         QuotaExceededError with code 22, Chrome code 22 with a name.
         Anything that threw here failed to store, whatever it is called. */
      if(!lsFull){
        lsFull=true;
        if(typeof status==='function') status();
        if(!quiet&&typeof toast==='function')
          toast('Not saved: this browser\u2019s storage is full. Use '
            +'File \u203a Download a copy',9000);
      }
      return false;
    }
  }
  function lsIsFull(){return lsFull;}
  function lsDel(k){
    if(typeof visitDrop==='function'&&visitDrop(k)) return;
    try{localStorage.removeItem(k);}catch(e){}
  }
  /* ---- The draft store is IndexedDB ----
     Drafts live in one in-memory map, read synchronously by everything
     that reads drafts, and written through to IndexedDB, which takes
     hundreds of megabytes. localStorage held drafts in a ~5 MB budget
     shared by everything, which a deck with a few pasted pictures
     exceeds, and "no draft" was then treated as "no deck" (Recents
     filtered it out, a rename could not write the new key). localStorage
     now keeps only small things (the last name, the recents list), and
     any draft older code left there is read once at boot, copied into
     IndexedDB and dropped. draftSet always succeeds in memory; a refused
     IndexedDB write (a private window, a full disk) is the only thing
     that makes the readout say "browser full". */
  var DRAFTS={},draftsDbFull=false,draftsLoaded=false;
  var draftsUnsure={},draftsInLs={};   /* draftsLastChance */
  /* The other things kept under PFX: records of the drafts, and what this
     browser shows of a project (the file each showed last, its open tabs,
     the tree's open rows, a window's seed note) and the reference style.
     The boot's sweep below takes every other PFX key for a draft an older
     build left in localStorage and moves it into IndexedDB, so a key
     missing here is deleted at every load. A file may have one of these
     names too, and is kept under a key of its own (draftKey). */
  var DRAFT_META={'last':1,'recent-presentations':1,
    'pinned-presentations':1,'deck-meta':1,
    'binder-at':1,'proj-tabs':1,'pjt-gen-open':1,'proj-albums-open':1,
    'pfp-images':1,'ref-as':1};
  function draftMeta(nm){
    return DRAFT_META.hasOwnProperty(nm)||nm.indexOf('win-seed:')===0;
  }
  /* the key a file's draft is kept under, in either store: its name, and
     for a file called "last" one no file has, since a name never starts
     with a space */
  function draftKey(name){return PFX+(draftMeta(name)?' ':'')+name;}
  /* ...and the name of the file a stored key is for ('': not a file's) */
  function draftKeyName(k){
    var nm=k.slice(PFX.length);
    if(nm.charAt(0)===' '&&draftMeta(nm.slice(1))) return nm.slice(1);
    return draftMeta(nm)?'':nm;
  }
  function draftGet(name){
    var v=DRAFTS[name]; return (v==null)?null:v;
  }
  function draftSet(name,json,quiet){
    if(!name) return false;
    DRAFTS[name]=json;
    /* what was read from the text it replaces is let go (typeof: a test
       lifts this alone) */
    if(typeof draftReadMemo!=='undefined') draftReadMemo.delete(name);
    /* a visited file is in this page's memory and nowhere else */
    if(typeof visitIs==='function'&&visitIs(name)) return true;
    /* a deck the store keeps has a home on record. Until the store has
       answered, the boot's sweep gives every deck its home in one pass
       (deckHomesBoot) */
    if(typeof draftsLoaded!=='undefined'&&draftsLoaded
       &&typeof deckHomeKeep==='function') deckHomeKeep(name);
    draftsUnsure[name]=json;   /* until IndexedDB says it has it */
    delete draftsInLs[name];
    function put(){
      idbPut(draftKey(name),json,'drafts').then(function(){
        if(draftsUnsure[name]===json){
          delete draftsUnsure[name];
          /* the last chance's copy of it is not needed now */
          if(draftsInLs[name]===json){
            delete draftsInLs[name];lsDel(draftKey(name));}
        }
        if(draftsDbFull){draftsDbFull=false;if(typeof status==='function') status();}
      }).catch(function(){
        if(!draftsDbFull){
          draftsDbFull=true;
          if(typeof status==='function') status();
          if(!quiet&&typeof toast==='function')
            toast('Not saved: this browser\u2019s storage is full. Use '
              +'File \u203a Download a copy',9000);
        }
      });
    }
    /* nothing is written before what is stored has been read: a file made
       meanwhile can have the name of one still on its way */
    if(typeof draftsLoaded!=='undefined'&&!draftsLoaded)
      draftsReady().then(function(){if(draftsUnsure[name]===json) put();});
    else put();
    lsDel(draftKey(name));   /* the legacy copy: one source, its quota back */
    /* and the other windows of this browser have it at once */
    if(typeof winDraftOut==='function') winDraftOut(name,json);
    return true;
  }
  function draftDel(name){
    if(!name) return;
    delete DRAFTS[name];
    if(typeof draftReadMemo!=='undefined') draftReadMemo.delete(name);
    if(typeof visitIs==='function'&&visitIs(name)) return;
    delete draftsUnsure[name];delete draftsInLs[name];
    lsDel(draftKey(name));
    idbDel(draftKey(name),'drafts').catch(function(){});
    if(typeof winPost==='function') winPost({t:'del',name:name});
  }
  function draftsFull(){return draftsDbFull;}
  /* ---- The page's last chance: keep what is not kept yet ----
     IndexedDB is asynchronous and a page that is going does not wait for
     it. The debounced draft write (flushDraftWrite) is flushed into
     IndexedDB as the page goes, but the page may be gone before it
     finishes, losing a slide just added or words just typed. So on
     pagehide or the tab being hidden (20-notes-and-tables.js), every
     draft IndexedDB has not yet confirmed is also put into localStorage,
     which is synchronous: the legacy key, which boot already reads first
     (draftsLoadLocal), opens on, moves into IndexedDB and drops. Nothing
     here runs per edit: draftSet only notes the string it was handed
     (draftsUnsure) and drops the note when IndexedDB has it. Any later
     write of the same draft drops the copy too, so the localStorage copy
     is never the older of the two. */
  function draftsLastChance(){
    Object.keys(draftsUnsure).forEach(function(nm){
      var json=draftsUnsure[nm];
      if(draftsInLs[nm]===json) return;   /* hidden twice: there already */
      /* not lsSet: a copy refused here is not "the browser is full"
         for the readout -- IndexedDB may yet have it */
      try{localStorage.setItem(draftKey(nm),json);draftsInLs[nm]=json;}
      catch(e){}
    });
  }
  /* the legacy localStorage drafts, synchronously, so boot can open on
     one; each is moved into IndexedDB and dropped from localStorage */
  function draftsLoadLocal(){
    try{
      for(var i=0;i<localStorage.length;i++){
        var k=localStorage.key(i);
        if(!k||k.indexOf(PFX)!==0) continue;
        var nm=draftKeyName(k);
        if(!nm) continue;
        var raw=lsGet(k);
        if(raw!=null&&DRAFTS[nm]==null) DRAFTS[nm]=raw;
      }
    }catch(e){}
    Object.keys(DRAFTS).forEach(function(nm){
      if(lsGet(draftKey(nm))!=null) draftSet(nm,DRAFTS[nm],true);
    });
  }
  /* ...and the real store, asynchronously. A draft already in memory
     (legacy, or written since boot) wins over the stored one. Resolves
     with the names that were only in IndexedDB.
     A browser slow to open its store is not one with nothing in it: it is
     asked again for half a minute. After that the page goes on without
     the store and says so (draftsMissed), and a name this browser has a
     record of stays taken (draftUnread). */
  function draftIsFile(v){
    try{var o=JSON.parse(v);return !!o&&Array.isArray(o.slides);}
    catch(e){return false;}
  }
  var draftsMissed=false;
  APP.draftsMissed=function(){return draftsMissed;};
  function draftUnread(nm){
    return (!draftsLoaded||draftsMissed)&&DRAFTS[nm]==null
      &&!!deckMetaAll()[nm];
  }
  function draftsLoadDb(n){
    return idbAll('drafts').then(function(rows){
      var fresh=[];
      (rows||[]).forEach(function(r){
        if(!r||typeof r.key!=='string'||r.key.indexOf(PFX)!==0) return;
        var nm=draftKeyName(r.key),raw=r.key.slice(PFX.length);
        if(!raw) return;
        /* one an older sweep moved in by mistake goes; a file of that
           name, kept under it as any other, moves to its own key */
        if(!nm){
          idbDel(r.key,'drafts').catch(function(){});
          if(!draftIsFile(r.value)||DRAFTS[raw]!=null) return;
          nm=raw;
          idbPut(draftKey(nm),r.value,'drafts').catch(function(){});
        }
        if(DRAFTS[nm]!=null) return;
        if(typeof r.value==='string'){DRAFTS[nm]=r.value;fresh.push(nm);}
      });
      draftsAnswered();
      return fresh;
    }).catch(function(e){
      if(/^indexeddb /.test(String(e&&e.message))&&(n||0)<7)
        return new Promise(function(y){setTimeout(y,500);}).then(function(){
          return draftsLoadDb((n||0)+1);});
      draftsMissed=!!Object.keys(deckMetaAll()).length;
      draftsAnswered();
      if(draftsMissed&&typeof toast==='function')
        toast('The files kept in this browser could not be read. Reload the '
          +'page to try again',15000);
      return [];
    });
  }
  /* ---- What has to wait for the store ----
     Until the store has answered, a file kept in it looks like one that
     is not here, and whatever is read in then (the file on disk the last
     visit saved to) is written over it, older words over newer ones.
     draftsReady resolves once the boot has the drafts and has opened the
     file it opens on. */
  var draftsWait=[];
  function draftsAnswered(){
    draftsLoaded=true;
    setTimeout(function(){
      draftsWait.splice(0).forEach(function(f){f();});},0);
  }
  function draftsReady(){
    return new Promise(function(res){
      if(draftsLoaded) res(); else draftsWait.push(res);
    });
  }
  /* ...and a file that is read in waits for the kept copies of figures too
     (the project's, then this browser's own): it is compared with them, and
     where it has another copy of a cell it is given a name of its own
     (embAbsorb). A store that does not answer keeps nobody waiting for
     long. */
  var filesHere=false,filesWait=null;
  function filesReady(){
    if(!filesWait) filesWait=draftsReady().then(function(){
      if(embBootDone) embEnsure();
      return Promise.race([embIdbDone,
        new Promise(function(r){setTimeout(r,4000);})]);
    }).then(function(){filesHere=true;});
    return filesWait;
  }
  /* the router asks this before it gives up on a #/pres route: a
     browser-kept deck is invisible to deckOpen until the store answers */
  APP.draftsPending=function(){return !draftsLoaded;};
  /* ...and this before it opens one that has a file as well. (The one the
     boot opened on is read again by the boot: initFirstPresentation) */
  APP.draftAwaited=function(nm){
    return !draftsLoaded&&draftUnread(nm)&&!(pres&&pres.name===nm);};
  /* ---- IndexedDB, one entry point for every store ----
     The draft store above uses it. Function declarations hoist, `var`
     initialisers do not, and this runs from initFirstPresentation in the
     boot sequence. Version 2 adds the 'drafts' store beside 'handles'. */
  /* One connection is kept. Opening the database afresh for every put,
     get and delete is the slow part. The promise is kept while the
     connection is good and dropped when the browser closes it or another
     tab upgrades it, so the next call opens again; a failed open is not
     kept either. */
  var idbConn=null;
  function idb(){
    if(idbConn) return idbConn;
    var p=idbOpen();
    idbConn=p;
    p.then(function(db){
      function drop(){if(idbConn===p) idbConn=null;}
      db.onclose=drop;
      db.onversionchange=function(){drop();try{db.close();}catch(e){}};
    },function(){if(idbConn===p) idbConn=null;});
    return p;
  }
  /* a kept connection the browser has since closed answers its next
     transaction with InvalidStateError: open a fresh one and try once
     more, rather than report a refused write that was never refused */
  function idbDo(fn){
    return idb().then(fn).catch(function(e){
      if(!(e&&e.name==='InvalidStateError')) throw e;
      idbConn=null;
      return idb().then(fn);
    });
  }
  function idbOpen(){
    return new Promise(function(res,rej){
      var r,done=false;
      function fail(e){if(!done){done=true;rej(e);}}
      /* (one that opens after its time is up is let go of) */
      function okd(v){
        if(!done){done=true;res(v);}
        else try{v.close();}catch(e){}
      }
      /* a blocked or wedged open must never leave the caller hanging */
      setTimeout(function(){fail(new Error('indexeddb timeout'));},4000);
      try{r=indexedDB.open('junoview',2);}catch(e){fail(e);return;}
      r.onupgradeneeded=function(){
        var db=r.result;
        try{if(!db.objectStoreNames.contains('handles'))
          db.createObjectStore('handles');}catch(e){}
        try{if(!db.objectStoreNames.contains('drafts'))
          db.createObjectStore('drafts');}catch(e){}
      };
      r.onsuccess=function(){okd(r.result);};
      r.onerror=function(){fail(r.error);};
      r.onblocked=function(){fail(new Error('indexeddb blocked'));};
    });
  }
  /* Ask the browser to keep what is stored here. Unasked, a browser may
     clear a site's storage when space runs short, and Safari clears a
     site not visited for seven days; for a deck kept "in this browser"
     that storage is the only copy. Asked once a page, at the first write
     to the draft store (Firefox may show its own question then, the
     others decide by themselves). `storeKept` is the answer: null for
     not asked or no way to ask, true for kept, false for the browser may
     still clear it, which the Save button's tip says. */
  var storeKept=null,storeAsked=false;
  function keepStorage(){
    if(storeAsked) return;
    storeAsked=true;
    var st=navigator.storage;
    if(!st||typeof st.persist!=='function') return;
    var was=typeof st.persisted==='function'?st.persisted()
      :Promise.resolve(false);
    Promise.resolve(was).then(function(y){return y||st.persist();})
      .then(function(y){
        storeKept=!!y;
        if(typeof renderSaveBtn==='function') renderSaveBtn();
      },function(){});
  }
  /* (a visited project has nothing in the database: 57z3) */
  function idbShut(k){
    return typeof visitHas==='function'&&typeof k==='string'&&visitHas(k);
  }
  function idbPut(k,v,store){
    if(typeof idbShut==='function'&&idbShut(k)) return Promise.resolve();
    store=store||'handles';
    if(store==='drafts') keepStorage();
    return idbDo(function(db){
      return new Promise(function(res,rej){
        var t=db.transaction(store,'readwrite');
        /* .put can throw synchronously (DataCloneError) */
        try{t.objectStore(store).put(v,k);}catch(e){rej(e);return;}
        t.oncomplete=function(){res();};
        t.onerror=function(){rej(t.error);};
        t.onabort=function(){rej(t.error);};
        /* nothing more is coming: a write begun as the page goes ends
           without waiting for a reply the page will not be there for */
        try{if(t.commit) t.commit();}catch(e){}
      });
    });
  }
  /* what is at `k` written again as `fn` makes it of that, and nothing
     written there by another window in between */
  function idbEdit(k,fn,store){
    if(typeof idbShut==='function'&&idbShut(k)) return Promise.resolve();
    store=store||'handles';
    return idbDo(function(db){
      return new Promise(function(res,rej){
        var t=db.transaction(store,'readwrite'),os=t.objectStore(store);
        var q=os.get(k);
        q.onsuccess=function(){
          try{os.put(fn(q.result),k);}catch(e){rej(e);}};
        t.oncomplete=function(){res();};
        t.onerror=function(){rej(t.error);};
        t.onabort=function(){rej(t.error);};
      });
    });
  }
  function idbDel(k,store){
    if(typeof idbShut==='function'&&idbShut(k)) return Promise.resolve();
    store=store||'handles';
    return idbDo(function(db){
      return new Promise(function(res,rej){
        var t=db.transaction(store,'readwrite');
        try{t.objectStore(store).delete(k);}catch(e){rej(e);return;}
        t.oncomplete=function(){res();};
        t.onerror=function(){rej(t.error);};
        t.onabort=function(){rej(t.error);};
      });
    });
  }
  function idbGet(k,store){
    store=store||'handles';
    return idbDo(function(db){
      return new Promise(function(res,rej){
        var t=db.transaction(store,'readonly');
        var q=t.objectStore(store).get(k);
        q.onsuccess=function(){res(q.result);};
        q.onerror=function(){rej(q.error);};
      });
    });
  }
  /* every row of a store, as [{key,value}] */
  function idbAll(store){
    return idbDo(function(db){
      return new Promise(function(res,rej){
        var t=db.transaction(store,'readonly'),os=t.objectStore(store);
        var out=[],q;
        try{q=os.openCursor();}catch(e){rej(e);return;}
        q.onsuccess=function(){
          var c=q.result;
          if(c){out.push({key:c.key,value:c.value});c.continue();}
          else res(out);
        };
        q.onerror=function(){rej(q.error);};
      });
    });
  }
  /* ---- A stored file, read ----
     A file that is not on screen is read from its stored text, and a
     project's page reads every file it lists several times over: for its
     row, its count of slides, its first slide. Reading a picture-heavy
     file's text costs its megabytes each time, so the text is read once
     and what it holds is kept for as long as that text is the one stored.
     What is kept is never handed out: each caller gets its own copy
     (deep, which shares the pictures' strings). The files read lately are
     kept, up to a weight, and let go once nothing has asked for a
     while. */
  var draftReadMemo=new Map(),draftReadT=null;
  var DRAFT_READ_MAX=128*1024*1024,DRAFT_READ_IDLE=180000;
  function draftRead(name,raw){
    var m=draftReadMemo.get(name),n=0;
    if(m&&m.raw===raw){
      draftReadMemo.delete(name);draftReadMemo.set(name,m);
    } else {
      m={raw:raw,d:JSON.parse(raw)};
      draftReadMemo.delete(name);
      if(raw.length<=DRAFT_READ_MAX) draftReadMemo.set(name,m);
      /* the ones asked for longest ago go first */
      draftReadMemo.forEach(function(x){n+=x.raw.length;});
      draftReadMemo.forEach(function(x,k){
        if(n>DRAFT_READ_MAX&&k!==name){n-=x.raw.length;draftReadMemo.delete(k);}
      });
    }
    if(draftReadT) clearTimeout(draftReadT);
    draftReadT=setTimeout(function(){
      draftReadT=null;draftReadMemo.clear();},DRAFT_READ_IDLE);
    return m.d;
  }
  function loadDraft(name){
    var raw=draftGet(name); if(!raw) return null;
    /* (typeof: a test lifts loadDraft alone) */
    try{var d=(typeof draftRead==='function')?draftRead(name,raw)
        :JSON.parse(raw);
      /* a custom view kept by a build with the Save-as-view bug has no
         `slides` (newCustomView wrote it by hand): normPres gives it
         its []; refused here, it opened as the automatic deck */
      return (d&&(Array.isArray(d.slides)||d.kind==='view'))
        ?normPres(deep(d)):null;
    }catch(e){return null;}
  }
  /* whether there is a draft that loads, asked once per draft written, not
     once per question: loading the whole draft (a parse and a normPres)
     just to throw it away is costly. Memoised on the stored string
     itself, which every write replaces. */
  var draftOkMemo={};
  function draftOk(name){
    var raw=draftGet(name);
    if(!raw){delete draftOkMemo[name];return false;}
    var m=draftOkMemo[name];
    if(m&&m.raw===raw) return m.ok;
    var ok=!!loadDraft(name);
    draftOkMemo[name]={raw:raw,ok:ok};
    return ok;
  }
  /* The draft write is debounced. markDirty runs on every keystroke and
     gesture commit, and JSON.stringify(pres) plus a synchronous write per
     call is the biggest fixed cost of an edit. Only the serialisation
     waits (~300ms trailing, stringifying the current pres when it fires);
     status(), scheduleAutosave and histPush stay immediate.
     flushDraftWrite() runs a pending write now: called wherever a fresh
     draft matters (pagehide/visibilitychange after the text flush,
     entering Present, loading another presentation, and a rename, which
     migrates the draft by key).
     cancelDraftWrite() drops a pending write instead: called where the
     draft was just deleted on purpose (project/notebook save success,
     Discard, Delete). */
  var draftT=null;
  function writeDraftNow(){
    draftT=null;
    if(!pres) return;
    /* the store may hold a newer copy of this file: until it has answered,
       nothing is written over it */
    if(!draftsLoaded){scheduleDraftWrite();return;}
    /* a file another window is editing is never written from here */
    if(typeof winReadOnly==='function'&&winReadOnly(pres.name)) return;
    /* quiet when the browser is not where this deck lives, and only when
       its home holds a copy: for a deck waiting for its home, or one so
       new it has none on record yet, this copy is its only one, and a
       refused write loses the edit */
    var spare=(typeof saveTarget!=='undefined'&&saveTarget!=='browser'
      &&/^(file|project|notebook)$/.test(
        deckWhere(pres.name||'untitled').kind));
    /* linked slides edited here go back to their presentation first, so
       the link's record written below says so */
    if(typeof partsWriteBack==='function') partsWriteBack();
    /* and the global references it cites go with it, as copies */
    if(typeof rlCarry==='function') rlCarry();
    var t0=Date.now(),nm=pres.name||'untitled',json=JSON.stringify(pres);
    draftSet(nm,json,spare);
    /* (typeof: tests lift this alone) */
    if(typeof draftWrote==='function') draftWrote(nm,json,Date.now()-t0);
    lsSet(PFX+'last',nm,spare);
    deckMetaSet(nm,{edited:Date.now(),
      slides:(pres.slides||[]).length});
  }
  /* What a write of the file on screen leaves behind. Its text is a draft
     that loads, so nothing reads the whole of it back to find that out
     (draftOk). And how long the write took is how long the next one
     waits: 300 ms for a file that is quick to write; one that is not
     (pictures pasted in: its whole text is written each time) waits for a
     longer pause in the editing, fifteen times what its last write took
     and three seconds at most, so that typing and nudging are not held
     up by a write between every two keys. */
  var draftCost={of:'',ms:0};
  function draftWrote(nm,json,ms){
    if(pres&&(Array.isArray(pres.slides)||pres.kind==='view'))
      draftOkMemo[nm]={raw:json,ok:true};
    draftCost={of:nm,ms:ms};
  }
  function draftWait(){
    var mine=pres&&draftCost.of===(pres.name||'untitled');
    return Math.min(3000,Math.max(300,mine?draftCost.ms*15:0));
  }
  function scheduleDraftWrite(){
    if(draftT) clearTimeout(draftT);
    draftT=setTimeout(writeDraftNow,
      typeof draftWait==='function'?draftWait():300);
  }
  function flushDraftWrite(){
    /* bookkeeping still owed (notes typed a moment ago, editor #12) is
       counted first, so the write it would have scheduled happens here
       -- a deck switch by address (Back, a link) blurs nothing, and the
       switch flushes the outgoing deck's draft with this */
    if(typeof quietSettle==='function') quietSettle();
    if(draftT){clearTimeout(draftT);writeDraftNow();}
  }
  function cancelDraftWrite(){
    if(draftT){clearTimeout(draftT);draftT=null;}
  }
  function draftNames(){
    /* the map, not a walk of localStorage; a guide's practice file is on
       no list (67-interactive-guides.js), nor is a visited one (57z3) */
    return Object.keys(DRAFTS).filter(function(nm){
      return nm&&!(typeof gdScratchIs==='function'&&gdScratchIs(nm))
        &&!(typeof visitIs==='function'&&visitIs(nm));}).sort();
  }
  /* A browser session is not the saved library. The drawer used while
     presenting answers "what do I have open right now?": the presentation
     on screen plus the open notebooks, read live (pres, APP.order), not a
     list kept here. What is kept here is the handful recently used across
     sessions, for Home and the drawer's Recents button. */
  var PRESENT_RECENT_KEY=PFX+'recent-presentations';
  function presentationByName(name){
    if(pres&&pres.name===name) return pres;
    return loadDraft(name)||savedByName(name)||null;
  }
  /* What a list needs to know about a deck is not the deck. Every tab,
     library and Home row and the drawer would otherwise ask
     presentationByName for each deck it listed (a whole draft parsed and
     normalised, or every notebook deck deep-copied) just to read its
     kind, page, folder and slide count. presFacts reads the same deck
     presentationByName would return and keeps only those facts: memoised
     on the stored draft string itself (every write replaces it), and read
     straight off the saved list, which is never copied for it. Read-only,
     for listing; presentationByName stays the entry point for anything
     that uses the deck. */
  var presFactsMemo={};
  function presFactsOf(p){
    var f={name:p.name,page:p.page||'',kind:p.kind||'',
      slides:(p.slides||[]).length,folder:p.folder||'',
      items:Array.isArray(p.items)?p.items.length:0};
    /* the collection it is linked to, which a collection's own Open as
       slides looks for without opening every deck */
    f.col=(p.col&&p.col.name)||'';
    /* the presentations a talk is made of, which the Files pane lists
       under it (typeof: a test lifts this alone) */
    f.parts=(typeof partLinksOf==='function')?partLinksOf(p):[];
    /* a binder's members, which are its own copies, and how many pictures
       and other files it has beside them */
    f.members=[];f.own=[];
    f.files=(p.kind==='binder'&&Array.isArray(p.files))?p.files.length:0;
    /* the documents grouped with it */
    f.group=Array.isArray(p.group)?p.group.slice():[];
    /* how many notes a notes page shows (not archived, not binned) */
    if(p.kind==='notes') f.notes=(Array.isArray(p.cards)?p.cards:[])
      .filter(function(n){return n&&!n.arch&&!n.bin&&!n.tpl;}).length;
    if(p.kind==='binder'&&Array.isArray(p.members)) p.members.forEach(function(m){
      if(!m||typeof m.deck!=='string') return;
      f.members.push(m.deck);
      if(m.own) f.own.push(m.deck);
    });
    /* the files a binder took the place of (folderOneEach, binderTwins):
       kept, never listed loose, opened as the binder */
    f.gone=(p.kind==='binder'&&Array.isArray(p.gone))
      ?p.gone.filter(function(x){return typeof x==='string'&&x;}):[];
    return f;
  }
  /* the saved deck allSaved() would list under this name, uncopied --
     the project's first, then a notebook's, whose clash with a name
     already taken is listed as "name (notebook)" exactly as there */
  function savedRawByName(name){
    var seen={},i,p,n;
    for(i=0;i<projectPres.length;i++){
      p=projectPres[i];
      if(p.name===name) return p;
      seen[p.name]=1;
    }
    for(i=0;i<nbPres.length;i++){
      p=nbPres[i];n=p.name;
      if(seen[n]) n=p.name+' ('+p.origin+')';
      if(seen[n]) continue;
      if(n===name) return p;
      seen[n]=1;
    }
    return null;
  }
  /* in the app, a notebook's deck changed from a list is the project's
     from then on, under the name it is listed by */
  function nbAdopt(name){
    var p=APP.mode==='app'?savedRawByName(name):null;
    if(!p||nbPres.indexOf(p)<0) return;
    nbPres=nbPres.filter(function(q){return q!==p;});
    delete p.origin;p.name=name;projectPres.push(p);
  }
  /* A change to a deck that is not open (a link following a rename or
     outliving a delete, as parts and collections do) goes into the copy
     that is the deck's home. Putting it into a browser draft each time
     would be wrong, because in the app a draft means "changes not yet in
     junoview_project.json": the deck would read "unsaved, saving..." with
     no save armed to clear it, and leaving the page would ask about
     changes the file already held. A deck the project holds with no draft
     of its own is changed in place, as a folder move is (setPresFolder),
     and the caller's project write carries it. A deck with a draft
     (changes not yet saved anyway), or whose home is this browser or a
     notebook, has its draft changed, and its saved copy is kept in step.
     fn(d) changes d and returns true if it did; so does this. */
  function closedDeckEdit(name,fn){
    var raw=draftGet(name),d=null,hit=false;
    if(raw){try{d=JSON.parse(raw);}catch(e){d=null;}}
    var saved=savedRawByName(name);
    /* (the draft last: it is the one read back, so what `fn` finds as it
       goes, such as a name that is free, is the draft's) */
    if(saved&&fn(saved)) hit=true;
    if(d&&fn(d)){
      draftSet(name,JSON.stringify(d),true);hit=true;
      if(typeof fileStale==='function') fileStale(name);
    }
    if(!d&&saved&&hit&&!(APP.mode==='app'&&projectPres.indexOf(saved)>=0)){
      /* under the name it is listed by (a notebook's deck whose name
         clashes is "name (notebook)", allSaved) */
      var c=deep(saved);c.name=name;
      draftSet(name,JSON.stringify(c),true);
    }
    /* in the app the saved copy may have been changed in place (no
       draft), which the reference index would not see as new */
    if(hit&&typeof refForget==='function') refForget(name);
    return hit;
  }
  /* allSaved()'s names, in its order, with nothing copied */
  function savedNameList(){
    var out=[],seen={};
    projectPres.forEach(function(p){out.push(p.name);seen[p.name]=1;});
    nbPres.forEach(function(p){
      var n=p.name;
      if(seen[n]) n=p.name+' ('+p.origin+')';
      if(seen[n]) return;
      out.push(n);seen[n]=1;
    });
    return out;
  }
  function presFacts(name){
    if(pres&&pres.name===name) return presFactsOf(pres);
    var raw=draftGet(name);
    if(raw){
      var m=presFactsMemo[name];
      if(!m||m.raw!==raw){
        var d=loadDraft(name);
        m=presFactsMemo[name]={raw:raw,f:d?presFactsOf(d):null,
          /* (typeof: a test lifts presFacts without it) */
          pic:(d&&typeof presPicOf==='function')?presPicOf(d):null};
      }
      if(m.f) return m.f;
    } else delete presFactsMemo[name];
    var s=savedRawByName(name);
    if(!s) return null;
    var f=presFactsOf(s);f.name=name;
    return f;
  }
  /* ---- A row's picture ----
     A list draws a presentation's first slide small, in place of an icon:
     among two dozen of them the right one is found by how it looks. It is
     painted from what the list already holds, and the deck is never
     opened for it: a draft's first slide is kept beside its facts (its
     string is parsed once for those anyway), a saved deck's is read off
     the saved list, uncopied. What a slide is painted with (the palette,
     the styles, the page, the masters) comes with it; the other slides do
     not. Only what has a page to show: a presentation, a logbook's first
     page, a board; not a notes page, a project, a collection or a custom
     view. A picture too heavy to keep and decode for a thumbnail the size
     of a word (PIC_SRC_MAX characters of it) is drawn as its box. */
  var PIC_SRC_MAX=1500000;
  function presPicOf(p){
    if(!p||(p.kind&&p.kind!=='logbook'&&p.kind!=='starboard')
       ||!Array.isArray(p.slides)||!p.slides.length) return null;
    var d={},s=p.slides[0];
    Object.keys(p).forEach(function(k){if(k!=='slides') d[k]=p[k];});
    function heavy(a){
      return !!a&&typeof a.src==='string'&&a.src.length>PIC_SRC_MAX;}
    if(s&&Array.isArray(s.annots)&&s.annots.some(heavy)){
      var c={};
      Object.keys(s).forEach(function(k){c[k]=s[k];});
      c.annots=s.annots.map(function(a){
        if(!heavy(a)) return a;
        var b={};
        Object.keys(a).forEach(function(k){if(k!=='src') b[k]=a[k];});
        return b;
      });
      s=c;
    }
    d.slides=[s];
    return d;
  }
  function presPic(name){
    if(pres&&pres.name===name) return presPicOf(pres);
    if(draftGet(name)){
      presFacts(name);
      var m=presFactsMemo[name];
      if(m&&m.f) return m.pic||null;
    }
    return presPicOf(savedRawByName(name));
  }
  function presentationSummary(name){
    var p=presFacts(name);
    if(!p) return null;
    var w=deckWhere(name),m=deckMeta(name);
    /* what kind of deck; a logbook on A4 is never a poster */
    var knd=(p.kind==='logbook'||p.kind==='starboard'||p.kind==='notes')
      ?p.kind:'';
    return {name:name,slides:knd==='notes'?(p.notes||0):p.slides,kind:knd,group:p.group||[],
      poster:!knd&&/^a\d/.test(String(p.page||'')),view:isViewPres(p),
      col:isColPres(p),items:isColPres(p)?p.items:0,
      /* a deck whose home is this browser is not an "unsaved draft" */
      /* nor is a deck kept in a file (the browser copy always stays
         beside it): a browser copy means changes not yet where the deck
         lives only for the project, a notebook, or a deck its home does
         not hold yet ('waiting', whose row says so in words and wears no
         tag on Home) */
      folder:p.folder||'',
      draft:draftOk(name)&&w.kind!=='browser'&&w.kind!=='file',
      where:w.text,whereKind:w.kind,
      parts:p.parts||[],
      binder:p.kind==='binder',members:p.members||[],own:p.own||[],
      files:p.files||0,
      /* when it was last touched (what a list is ordered by), and of that
         when it was changed and when it was only opened (what its row
         says) */
      at:Math.max(m.edited||0,m.saved||0,m.opened||0),
      edited:Math.max(m.edited||0,m.saved||0),opened:m.opened||0};
  }
  /* ---- Where each presentation lives, and when it was touched ----
     Each deck keeps a small record: its home (file / project / browser),
     the name of its file, and when it was last edited, saved and opened.
     It is stored in localStorage beside the recent list (a few hundred
     bytes a deck), and each deck's file handle is remembered under its
     own key (60-saving-and-export.js). This lets Recent and the library
     tell apart two decks with the same name, and lets each deck know its
     own home instead of one global save target. Nothing here is a copy of
     the deck. */
  var DECK_META_KEY=PFX+'deck-meta';
  /* the line a row prints under a deck's name: how long it is, when it
     was last changed, where it lives -- "12 slides, edited 2 h ago,
     talk.junoview.html". When says what happened then: "edited", or, for
     one never changed, "opened" (a bare "just now" on a file only looked
     at read as work done on it). Where it lives comes last: it is the
     longest, it has commas of its own ("this browser, not yet in a
     file"), and it is what a narrow row can lose the end of. */
  function deckRowWords(p){
    if(!p) return '';
    var bits=[];
    /* a binder has no slides of its own, so it must not read "0 slides" */
    if(p.binder){
      var nb=(p.members||[]).length+(p.files||0);
      if(p.members) bits.push(nb+' file'+(nb===1?'':'s'));
    }
    /* nor a collection, which holds items, nor a custom view, which is its
       notebook shown another way and has nothing of its own to count */
    else if(p.col){
      var ni=p.items||0;
      bits.push(ni+' item'+(ni===1?'':'s'));
    } else if(p.view){}
    /* (a logbook's pages are counted once it has been laid out) */
    else if(p.kind&&typeof kindCount==='function'){
      if(p.slides||p.kind!=='logbook')
        bits.push(kindCount(p.kind,p.slides||0));
    }
    else if(p.slides!=null) bits.push(p.slides+' slide'+(p.slides===1?'':'s'));
    /* and what is grouped with it */
    if(p.group&&p.group.length)
      bits.push('group of '+(p.group.length+1));
    if(typeof histWhen==='function'){
      if(p.edited) bits.push('edited '+histWhen(p.edited));
      else if(p.opened) bits.push('opened '+histWhen(p.opened));
      else if(p.at) bits.push(histWhen(p.at));
    }
    if(p.where) bits.push(p.where);
    return bits.join(', ');
  }
  function deckMetaAll(){
    var m=null;
    try{m=JSON.parse(lsGet(DECK_META_KEY)||'{}');}catch(e){m=null;}
    return (m&&typeof m==='object'&&!Array.isArray(m))?m:{};
  }
  function deckMeta(name){return deckMetaAll()[name]||{};}
  /* write fields; a null deletes one. Quiet: this is bookkeeping, and a
     full browser has already said so about the draft it came with. */
  function deckMetaSet(name,patch){
    if(!name||(typeof visitIs==='function'&&visitIs(name))) return;
    var all=deckMetaAll(),m=all[name]||{};
    Object.keys(patch||{}).forEach(function(k){
      if(patch[k]==null) delete m[k]; else m[k]=patch[k];});
    all[name]=m;
    lsSet(DECK_META_KEY,JSON.stringify(all),true);
  }
  function deckMetaMove(oldName,newName){
    var all=deckMetaAll();
    if(!all[oldName]) return;
    all[newName]=all[oldName];delete all[oldName];
    lsSet(DECK_META_KEY,JSON.stringify(all),true);
  }
  function deckMetaDrop(name){
    var all=deckMetaAll();
    if(!all[name]) return;
    delete all[name];
    lsSet(DECK_META_KEY,JSON.stringify(all),true);
  }
  /* where a deck lives, in words a row can print. `kind` is file,
     project, notebook, browser, or waiting: kept in this browser, its home
     (a file, the folder, the project) not holding it yet. */
  function deckWhere(name){
    var h=(typeof fileHandles!=='undefined'&&fileHandles)?fileHandles[name]:null;
    var m=deckMeta(name);
    if((h&&h.name)||m.file)
      return {kind:'file',text:(h&&h.name)||m.file};
    if(projectPres.some(function(p){return p.name===name;}))
      return {kind:'project',text:'in the notebooks\u2019 folder'};
    var nb=nbPres.filter(function(p){return p.name===name;})[0];
    if(nb&&nb.origin) return {kind:'notebook',text:'in '+nb.origin};
    /* the rest are in this browser, and the row says so. Deciding which
       were "not saved yet" from the current default would make choosing a
       folder for one deck (or the folder remembered at the next visit)
       turn every deck kept here into a draft. A deck's home is on its
       record (deckHomeKeep); one with none yet is in this browser, which
       is where its only copy is. */
    var home=m.home||'browser';
    if(home==='file')
      return {kind:'waiting',text:'this browser, not yet in '
        +((typeof deckDirName!=='undefined'&&deckDirName)
          ?deckDirName:'a file')};
    if(home==='project'&&APP.mode==='app')
      return {kind:'waiting',
        text:'this browser, not yet in the notebooks\u2019 folder'};
    return {kind:'browser',text:'this browser'};
  }
  /* ---- Every deck has a home from the moment it is kept ----
     The home a deck is given is the default as it is then, written on its
     record, so a later change of default changes where new decks go,
     never where old ones are. A file default with no folder to make files
     in cannot place a deck without a dialog, which an autosave never
     opens: that deck is kept in this browser and says so, rather than
     waiting on a file nobody has picked. */
  function deckHomeNew(){
    var t=(typeof defaultSaveTarget==='function')?defaultSaveTarget()
      :'browser';
    if(t==='file'&&!(typeof deckDirName!=='undefined'&&deckDirName))
      t='browser';
    return t;
  }
  /* give a deck the home it is to have, unless it has one: on its
     record, its own file, or a place in the project's list. A
     notebook's deck saves where the default is (deckHomeOf) and its
     notebook may not be open next time to say so: it is given one too.
     Returns whether a home was written. */
  function deckHomeKeep(name){
    if(!name) return false;
    var m=deckMeta(name);
    if(m.home||m.file) return false;
    if(typeof fileHandles!=='undefined'&&fileHandles&&fileHandles[name])
      return false;
    if(projectPres.some(function(p){return p.name===name;})) return false;
    deckMetaSet(name,{home:deckHomeNew()});
    return true;
  }
  /* and every deck the store held before this, once it has answered: each
     is given the home the rule above gives a new one. That is this
     browser, unless a folder or (in the app) the project takes it without
     asking anyone, and then it goes there (60-saving deckHomesOwe).
     Nothing is moved out of the store: its copy stays here. */
  function deckHomesBoot(){
    var any=false;
    Object.keys(DRAFTS).forEach(function(nm){
      if(deckHomeKeep(nm)) any=true;});
    if(typeof deckHomesOwe==='function') deckHomesOwe();
    return any;
  }
  /* ---- Pins ----
     A pinned presentation heads Recent, on Home and in the library, and
     never falls off the end of the list however many others are opened
     after it. Kept beside the recent list in localStorage; a rename or a
     delete follows it. */
  var PRESENT_PIN_KEY=PFX+'pinned-presentations';
  function pinnedPresentationNames(){
    var names=[];
    try{names=JSON.parse(lsGet(PRESENT_PIN_KEY)||'[]');}catch(e){}
    return Array.isArray(names)?names:[];
  }
  function isPinnedPresentation(name){
    return pinnedPresentationNames().indexOf(name)>=0;
  }
  function setPinnedPresentation(name,on){
    if(!name) return;
    var names=pinnedPresentationNames().filter(function(n){return n!==name;});
    if(on) names.unshift(name);
    lsSet(PRESENT_PIN_KEY,JSON.stringify(names.slice(0,40)));
    if(typeof renderPresentationHub==='function') renderPresentationHub();
    if(typeof renderDeckPresentationDrawer==='function')
      renderDeckPresentationDrawer();
    if(APP.refreshChrome) APP.refreshChrome();
  }
  function togglePinPresentation(name){
    setPinnedPresentation(name,!isPinnedPresentation(name));
    return isPinnedPresentation(name);
  }
  function savedRecentPresentationNames(){
    var names=[];
    try{names=JSON.parse(lsGet(PRESENT_RECENT_KEY)||'[]');}catch(e){}
    if(!Array.isArray(names)) names=[];
    /* the pinned ones first, then the rest in recent order */
    var pins=pinnedPresentationNames();
    names=pins.concat(names.filter(function(n){return pins.indexOf(n)<0;}));
    return names.filter(function(name){return !!presFacts(name);})
      .map(function(name){
        var p=presentationSummary(name);
        if(p) p.pinned=pins.indexOf(name)>=0;
        return p;
      }).filter(Boolean);
  }
  function notePresentationOpen(name){
    /* (a visited one has no tab and no place among the recent) */
    if(!name||(typeof visitIs==='function'&&visitIs(name))) return;
    /* a guide's practice file has a tab, and no place among the recent */
    if(typeof gdScratchIs==='function'&&gdScratchIs(name)){
      noteSessionOpen(name);return;}
    noteRecentPresentation(name);
    noteSessionOpen(name);
    if(typeof renderDeckPresentationDrawer==='function')
      renderDeckPresentationDrawer();
    if(typeof renderPresentationHub==='function') renderPresentationHub();
  }
  /* first among the recent files, which Home lists, with no tab opened */
  function noteRecentPresentation(name){
    if(typeof visitIs==='function'&&visitIs(name)) return;
    var recent=[];
    try{recent=JSON.parse(lsGet(PRESENT_RECENT_KEY)||'[]');}catch(e){}
    if(!Array.isArray(recent)) recent=[];
    recent=recent.filter(function(n){return n!==name;});
    recent.unshift(name);
    lsSet(PRESENT_RECENT_KEY,JSON.stringify(recent.slice(0,12)));
    deckMetaSet(name,{opened:Date.now()});
  }
  function renameRememberedPresentation(oldName,newName){
    function rename(names){
      return names.map(function(name){
        return name===oldName?newName:name;
      }).filter(function(name,index,all){return all.indexOf(name)===index;});
    }
    var recent=[];
    try{recent=JSON.parse(lsGet(PRESENT_RECENT_KEY)||'[]');}catch(e){}
    if(!Array.isArray(recent)) recent=[];
    lsSet(PRESENT_RECENT_KEY,JSON.stringify(rename(recent).slice(0,12)));
    lsSet(PRESENT_PIN_KEY,JSON.stringify(rename(pinnedPresentationNames())));
    deckMetaMove(oldName,newName);   /* its home goes with it */
    colViewMove(oldName,newName);    /* and a canvas's view */
    renameOpenPresentation(oldName,newName);
    if(typeof renderDeckPresentationDrawer==='function')
      renderDeckPresentationDrawer();
    if(typeof renderPresentationHub==='function') renderPresentationHub();
  }
  /* Home's Remove from Recent: takes the presentation off the Recent list
     and nothing else. The presentation, its pin and its home are
     untouched, and opening it again puts it back. Returns what puts it back
     where it was in the list (Undo). */
  function dropRecentPresentation(name){
    function now(){
      var r=[];
      try{r=JSON.parse(lsGet(PRESENT_RECENT_KEY)||'[]');}catch(e){}
      return Array.isArray(r)?r:[];
    }
    function put(r){
      lsSet(PRESENT_RECENT_KEY,JSON.stringify(r));
      if(typeof renderDeckPresentationDrawer==='function')
        renderDeckPresentationDrawer();
      if(typeof renderPresentationHub==='function') renderPresentationHub();
    }
    var at=now().indexOf(name);
    put(now().filter(function(n){return n!==name;}));
    return function(){
      var r=now();
      if(at<0||r.indexOf(name)>=0) return;
      r.splice(at,0,name);put(r);
    };
  }
  function forgetRememberedPresentation(name){
    var recent=[];
    try{recent=JSON.parse(lsGet(PRESENT_RECENT_KEY)||'[]');}catch(e){}
    if(!Array.isArray(recent)) recent=[];
    recent=recent.filter(function(n){return n!==name;});
    lsSet(PRESENT_RECENT_KEY,JSON.stringify(recent));
    lsSet(PRESENT_PIN_KEY,JSON.stringify(pinnedPresentationNames()
      .filter(function(n){return n!==name;})));
    deckMetaDrop(name);
    colViewForget(name);  /* a canvas's kept view */
    closeOpenPresentation(name);
    if(typeof renderDeckPresentationDrawer==='function')
      renderDeckPresentationDrawer();
    if(typeof renderPresentationHub==='function') renderPresentationHub();
  }
  /* ---- What is open, as distinct from what is recent ----
     Open is a tab list: the presentations opened in this browser tab, in
     the order opened, each closable, kept in sessionStorage so a reload
     keeps them and a new tab starts clean, the same life a notebook tab
     has. Recent and the whole library are the two ways in under it. The
     rail lists only what is open, not every saved presentation, draft and
     deck embedded in an open notebook. */
  var OPEN_PRES_KEY='sempres-open:'+SCOPE;
  function ssGet(k){
    if(typeof visitGot==='function'){
      var vg=visitGot(k);if(vg!=null) return vg;}
    try{return sessionStorage.getItem(k);}catch(e){return null;}
  }
  function ssSet(k,v){
    if(typeof visitPut==='function'&&visitPut(k,v)) return;
    try{sessionStorage.setItem(k,v);}catch(e){}
  }
  function rawOpenNames(){
    var names=[];
    try{names=JSON.parse(ssGet(OPEN_PRES_KEY)||'[]');}catch(e){}
    return Array.isArray(names)?names:[];
  }
  function openPresentationNames(){
    return rawOpenNames().filter(function(n){return !!presFacts(n);});
  }
  function noteSessionOpen(name){
    if(!name||(typeof visitIs==='function'&&visitIs(name))) return;
    var names=rawOpenNames();
    if(names.indexOf(name)<0){
      names.push(name);
      ssSet(OPEN_PRES_KEY,JSON.stringify(names));
    }
  }
  function closeOpenPresentation(name){
    if(typeof histForget==='function') histForget(name);
    /* a guide's practice file closed is gone */
    if(typeof gdScratchIs==='function'&&gdScratchIs(name)){
      if(!(pres&&pres.name===name)) draftDel(name);
      gdScratchGone(name);
    }
    /* out of the tab order; still in its group for next time (typeof: the
       test that runs this lifted has no page) */
    if(typeof APP!=='undefined'&&APP.tabsForget)
      APP.tabsForget('pres:'+name);
    /* a binder's tab closed leaves the binder */
    if(typeof binderCtx!=='undefined'&&binderCtx&&binderCtx.name===name)
      binderCtx=null;
    var names=rawOpenNames().filter(function(n){return n!==name;});
    ssSet(OPEN_PRES_KEY,JSON.stringify(names));
    var at=openSlideMap();
    if(Object.prototype.hasOwnProperty.call(at,name)){
      delete at[name];ssSet(OPEN_SLIDE_KEY,JSON.stringify(at));}
  }
  function renameOpenPresentation(oldName,newName){
    /* the same tab, in the same place and group */
    if(typeof APP!=='undefined'&&APP.tabsRekey)
      APP.tabsRekey('pres:'+oldName,'pres:'+newName);
    /* a notes page keeps its filter, its place and what is open on it under
       its new name */
    if(typeof jnPageRenamed==='function') jnPageRenamed(oldName,newName);
    if(typeof undoKept!=='undefined') undoKept.forEach(function(k){
      if(k.name===oldName) k.name=newName;});
    var names=rawOpenNames().map(function(n){return n===oldName?newName:n;});
    ssSet(OPEN_PRES_KEY,JSON.stringify(names.filter(function(n,i){
      return names.indexOf(n)===i;})));
    var at=openSlideMap();
    if(Object.prototype.hasOwnProperty.call(at,oldName)){
      at[newName]=at[oldName];delete at[oldName];
      ssSet(OPEN_SLIDE_KEY,JSON.stringify(at));}
  }
  /* ---- Where you were in each open deck ----
     Each open deck keeps the slide it was left on, so switching between
     presentations in tabs returns to it instead of the first slide. It is
     kept beside the open list and with its life: sessionStorage, so a
     reload keeps it and a new browser tab starts clean; renamed with the
     deck; dropped when its tab is closed with the X, which comes back
     fresh. Clamped on the way back in, so a deck that lost slides
     meanwhile opens on its last one rather than past its end. */
  var OPEN_SLIDE_KEY='sempres-at:'+SCOPE;
  function openSlideMap(){
    var at=null;
    try{at=JSON.parse(ssGet(OPEN_SLIDE_KEY)||'{}');}catch(e){}
    return (at&&typeof at==='object'&&!Array.isArray(at))?at:{};
  }
  function noteOpenSlide(name,i){
    if(!name) return;
    var at=openSlideMap();
    at[name]=Math.max(0,Math.floor(+i||0));
    ssSet(OPEN_SLIDE_KEY,JSON.stringify(at));
  }
  /* The zoom and where the page was scrolled to are kept beside the slide,
     for this visit, and put back when the deck comes back. */
  var OPEN_VIEW_KEY='sempres-view:'+SCOPE;
  function deckViewAll(){
    var o=null;
    try{o=JSON.parse(ssGet(OPEN_VIEW_KEY)||'{}');}catch(e){}
    return (o&&typeof o==='object'&&!Array.isArray(o))?o:{};
  }
  function deckViewNote(name){
    if(!name||!stage) return;
    var o=deckViewAll();
    o[name]={z:+deckZoom||0,t:Math.round(stage.scrollTop||0),
      l:Math.round(stage.scrollLeft||0)};
    ssSet(OPEN_VIEW_KEY,JSON.stringify(o));
  }
  function deckViewPut(name){
    var v=deckViewAll()[name];
    if(!v||!pres||pres.name!==name) return;
    if(v.z>0&&v.z!==deckZoom) setZoom(v.z);
    /* the page laid out at that zoom first, then scrolled */
    requestAnimationFrame(function(){requestAnimationFrame(function(){
      if(!pres||pres.name!==name) return;
      stage.scrollTop=v.t||0;stage.scrollLeft=v.l||0;
    });});
  }
  function openSlideOf(name,n){
    var at=openSlideMap();
    if(!Object.prototype.hasOwnProperty.call(at,name)) return 0;
    var i=Math.floor(+at[name]);
    if(!(i>0)) return 0;
    return Math.min(i,Math.max(0,(n||0)-1));
  }
  function fullFrame(ref){
    var r=PRESETS.full[0];
    return {k:'cell',x:r[0],y:r[1],w:r[2],h:r[3],ref:ref||null};
  }
  function emptySlide(){
    /* empty. A new slide does not carry a full-page notebook frame by
       default: applyLayout lays its own, the strip's card-click path makes
       one when a slide has none, and the Object tool draws one where it
       is wanted. Nothing downstream needs the frame to exist in
       advance. */
    return {layout:'blank',panes:[],annots:[]};
  }
  function autoSlides(withDocs){
    var out=[];
    APP.order.forEach(function(stem){
      (SHELLITEMS[stem]||[]).forEach(function(ns){
        var it=ITEMS[ns];
        var fig=it.kind==='figure'||it.kind==='diagnostic';
        if(fig||(withDocs&&it.kind==='note'))
          out.push({layout:'blank',panes:[],
            annots:[fullFrame(ns)]});
      });
    });
    return out;
  }
  /* The deck nobody placed still has to keep its pixels. autoSlides builds
     one slide per figure straight out of SHELLITEMS, so a first-time
     user's deck holds N refs and no copies, since the placement paths that
     capture copies are never used here. Without capture, editing one box
     writes a refs-only draft, and closing the notebook or opening the
     page elsewhere leaves every slide blank. Capturing here covers all
     five callers at once, and the notebook is open by construction, since
     autoSlides read it to build these refs. */
  function defaultPres(){
    var p={name:'presentation',slides:autoSlides(false)};
    autoMade=p;
    /* The page's first one is made as the page starts, before what this
       browser keeps is read. Captured then, its figures would be put over
       the copies that files here have from an earlier run. */
    if(embIdbIn) figsKeep(p);
    else embIdbDone.then(function(){if(pres===p) figsKeep(p);});
    return p;
  }
  function figsKeep(p){
    (p.slides||[]).forEach(function(s){
      (s.annots||[]).forEach(function(a){embedIfAbsent(a);});});
  }
  /* The figures of a presentation just made from the open notebooks are the
     cards as they are now, whatever is kept here of them. `shown`:
     refNew's */
  function figsNew(p,shown){
    refsAs(p,function(r){return refNew(r,shown);});
    figsKeep(p);
  }
  /* ...and so are the automatic one's, as it is opened. It is in no list,
     and is made again with the page: a copy that no file shows gives way to
     the new one, or a page made each day would keep each day's. */
  var autoMade=null;      /* the last one made, until it is opened */
  function autoArriving(){
    var p=autoMade,has=null;
    autoMade=null;
    if(!p||p!==pres||source!=='auto') return;
    function take(){
      figsNew(p,function(ref){
        has=has||cellsShown();
        return has[splitRef(ref)[1]];});
    }
    if(embIdbIn){take();return;}
    embIdbDone.then(function(){
      if(p!==pres||source!=='auto') return;
      take();
      histSnap=histState();
      if(!deckEl.hidden) refresh();
    });
  }
  /* the cells that the files kept here show, {cell: 1} */
  function cellsShown(){
    var has=Object.create(null);
    function add(ref){has[splitRef(ref)[1]]=1;}
    projectPres.concat(nbPres).forEach(function(p){
      embRefsOf(p).forEach(add);});
    draftNames().forEach(function(nm){
      var re=/"ref":("(?:[^"\\]|\\.)*")/g,t=String(draftGet(nm)||''),m;
      while((m=re.exec(t))) add(JSON.parse(m[1]));
    });
    return has;
  }

  var pres=null, source='auto', mode='view', cur=0, activePane=0;
  function loadPresentation(name){
    flushDraftWrite();   /* the outgoing deck's last edits reach its draft */
    /* a different deck has a different history: the head and the branch
       belong to the one being closed, and carrying them across would
       parent the new deck's first snapshot onto the old deck's tree */
    histHead=null;histBranch='';
    /* a deck or collection left with edits its home has not had is
       written on its own, not stranded in the drafts */
    if(typeof deckLeaving==='function') deckLeaving(name);
    saveStamp=null;saveKind='';saveWhere='';   /* this deck's, not the last one's */
    deckZoom=0;   /* zoom is per-session, reset per presentation */
    /* then the new deck's stored head is read back, through the history
       queue so any snapshot queued after this waits for it. The nulls
       above stay: they are the safe answer while the read is in flight. */
    histSeed();
    var d=loadDraft(name);
    if(d){pres=d;source='draft';}
    else {
      var s=savedByName(name);
      if(s){pres=normPres(deep(s));source='saved';}
      else {pres=defaultPres();source='auto';}
    }
    histReset();
    /* the deck's clips into the session cache, so a save made before any
       of its slides was looked at still carries them */
    if(typeof mediaWarm==='function') mediaWarm(pres);
    /* its parts as they are now: the state undo starts from */
    if(typeof partsOnLoad==='function'&&partsOnLoad()) histReset();
    histBack();
    /* one gone back to before its own write went out */
    if(typeof deckArriving==='function') deckArriving();
    if(typeof liveArriving==='function') liveArriving();
    if(typeof winSync==='function') winSync();
    /* pictures it names of its project, put back (a copy read from the
       project's folder names them rather than holding them) */
    if(typeof projHydrateHere==='function') projHydrateHere();
  }
  /* A deck opened from a file too big for the draft store still opens,
     from the object in hand, with no browser copy. Its home is the file
     it came from; the caller points Save at it. The same steps as
     loadPresentation, minus the read from localStorage. */
  function loadPresentationObj(np){
    flushDraftWrite();
    if(typeof deckLeaving==='function') deckLeaving(np&&np.name);
    histHead=null;histBranch='';
    deckZoom=0;
    histSeed();
    pres=np;source='draft';
    histReset();
    if(typeof mediaWarm==='function') mediaWarm(pres);
    if(typeof partsOnLoad==='function'&&partsOnLoad()) histReset();
    if(typeof deckArriving==='function') deckArriving();
    /* pictures it names of its project, put back */
    if(typeof projHydrateHere==='function') projHydrateHere();
  }
  /* which presentation the page opens with. Called from the boot sequence
     at the end of the file, never from here: loadPresentation ->
     histReset() -> syncCustomTypes() reaches STYLE_DEFAULTS, which is
     assigned thousands of lines below this point. */
  function initFirstPresentation(){
    /* the legacy localStorage drafts first, synchronously, so the page
       can open on one of them right now... */
    draftsLoadLocal();
    var last=lsGet(PFX+'last');
    /* (a project's record is a list of files: it has no page to open on) */
    var shut=savedNameList().filter(function(n){
      return !isBinderPres(savedRawByName(n));});
    var lastOne=last&&(loadDraft(last)||savedRawByName(last));
    if(lastOne&&!isBinderPres(lastOne)) loadPresentation(last);
    else if(shut.length) loadPresentation(shut[0]);
    /* the other two branches sync via histReset; this one must too —
       "every path that installs a new pres", as syncCustomTypes says */
    else {pres=defaultPres();source='auto';syncCustomTypes();}
    /* ...then the store proper. A deck that was only there -- the big
       one, which is the one that matters -- takes the screen back from
       the default deck the lines above had to open on, and every list
       that names drafts is drawn again. */
    var bootName=(pres&&pres.name)||'';
    /* ...and whether that deck came from the store. The default deck is
       called "presentation", and so is the first deck anyone makes:
       without this check boot would open the notebook's automatic deck
       under the saved one's name, the name test below would read "same
       deck, do nothing", and the saved one would never take the screen
       back. */
    var bootStored=(source==='draft');
    draftsLoadDb().then(function(fresh){
      if(!fresh.length) draftsDbFull=false;
      var want=lsGet(PFX+'last')||'';
      if(fresh.indexOf(want)>=0&&isBinderPres(loadDraft(want))) want='';
      /* the store holds a newer copy of what the page opened on: nothing
         pending from the older one is written over it */
      if(!bootStored&&pres&&pres.name===bootName&&fresh.indexOf(bootName)>=0){
        cancelDraftWrite();
        if(fresh.indexOf(want)<0) want=bootName;
      }
      /* the deck you were on, if the lines above had to open on
         something else and you have not moved since */
      if(fresh.indexOf(want)>=0&&pres&&pres.name===bootName
         &&(bootName!==want||!bootStored)){
        loadPresentation(want);
        cur=0;activePane=-1;
        if(typeof status==='function') status();
        if(typeof refresh==='function'&&!deckEl.hidden) refresh();
        /* ...and a collection open in its tab is drawn again from the
           store's copy. Its feed was drawn from the copy opened above, so
           without this a reordered collection would show its old order
           after a reload, and the next change would go to the copy on
           screen. */
        else if(isColPres(pres)) colRefresh(pres.name);
      }
      /* the URL's #/pres route, which the router held back until now
         because the deck it names could be one of these. It runs before
         the chrome is painted, so Home is judged with the deck open; when
         the store does not hold it either, the router stamps the view
         that is showing. */
      if(typeof APP.tryRoute==='function') APP.tryRoute();
      /* the parts of the talk on screen, now they can be found */
      if(typeof partsAfterDrafts==='function') partsAfterDrafts();
      /* every deck kept here has a home on record, and one its home lacks
         goes there when nobody has to be asked */
      var homed=deckHomesBoot();
      /* Home's lists said Loading... until now (app.js homeListsWait):
         painted again even when the store brought nothing new */
      if(!fresh.length&&!homed){
        if(APP.homeLists) APP.homeLists();
        return;
      }
      if(typeof renderPresTabs==='function') renderPresTabs();
      if(typeof renderPresentationHub==='function') renderPresentationHub();
      if(typeof renderDeckPresentationDrawer==='function')
        renderDeckPresentationDrawer();
      /* and Home. It is painted before the store has answered, and the
         recent list drops every name it cannot find yet, so it must be
         painted again now that the drafts are here. */
      if(APP.refreshChrome) APP.refreshChrome();
    });
  }

  var saveStamp=null,saveKind='',saveSaid=null;
  /* where the last write for this deck went ('project', 'browser' or a
     file's name), not where the next one is set to go. Otherwise File >
     Save to project with the browser as the target would read "saved to
     browser", and the stamp would survive a switch to another deck. */
  var saveWhere='';
  function fmtT(d){
    var h=d.getHours(),m=d.getMinutes();
    return (h<10?'0':'')+h+':'+(m<10?'0':'')+m;
  }
  /* the readout is a Save button when saves only live in this browser */
  function markSaveClickable(el){
    var toBrowser=(saveTarget!=='file'&&saveTarget!=='project');
    el.classList.toggle('clickable',toBrowser);
    /* the readout is ellipsised when the bar is tight, so the sentence it
       shows has to survive somewhere: the tooltip. The click hint must
       not replace it wholesale. */
    el.title=[el.textContent||'',
      toBrowser?'Kept in this browser only. Click to save':'']
      .filter(Boolean).join('. ');
  }
  function whereSaved(){
    if(saveWhere) return saveWhere;   /* the last write, not the target */
    if(saveTarget==='project') return 'project';
    /* which file, and where. An autosave into the default folder writes
       <name>.junoview.html there, not into a file opened from somewhere
       else, so the message must say so. */
    if(saveTarget==='file')
      return (fileName||'file')
        +((typeof deckDirName!=='undefined'&&deckDirName&&!fileHandle)
          ?(' in your '+deckDirName+' folder'):'');
    return 'browser';
  }
  /* where a deck with no file of its own will be written: into the
     folder, which makes its file the first time it can */
  function fileInto(){
    return (typeof deckDirName!=='undefined'&&deckDirName&&!fileHandle)
      ?('into your '+deckDirName+' folder'):'the file';
  }
  /* ---- The name, in the title bar ----
     The name sits in the middle of the top bar, as a title bar shows a
     document's name, and is renamed by clicking it. It commits on Enter
     or blur, never per keystroke. */
  function syncQatName(){
    var b=$('#qat-name');
    if(!b) return;
    var nm=nameOnScreen();   /* a binder's name, inside a binder */
    if(b.textContent!==nm){
      b.textContent=nm;
      /* a longer name widens the bar and nothing re-judges it, so refit on
         the next frame (otherwise the Present chevron can clip at
         1300px) */
      if(typeof fitQat==='function') requestAnimationFrame(fitQat);
    }
    b.title=nm?'Rename this':'Name this';
    if(typeof projNameSync==='function') projNameSync();
  }
  function startQatRename(){
    var b=$('#qat-name'),inp=$('#qat-nameedit');
    if(!b||!inp) return;
    var was=nameOnScreen();
    inp.value=was;
    /* with the open files as tabs the title row shows no name, so the box
       opens over this file's own tab, not in the middle of the row */
    var tab=getComputedStyle(b).display==='none'
      &&document.querySelector('.top-pres-tab.current');
    var tr=tab&&tab.getBoundingClientRect();
    if(tr&&tr.width){
      inp.style.cssText='position:fixed;z-index:60;min-width:0;left:'
        +Math.round(tr.left)+'px;top:'+Math.round(tr.top)+'px;width:'
        +Math.max(90,Math.round(tr.width))+'px;height:'
        +Math.round(tr.height)+'px;';
    }
    b.hidden=true;inp.hidden=false;
    inp.focus();inp.select();
    var done=false;
    /* both listeners are removed when the rename ends, or each rename
       would add the key one again */
    function onBlur(){commit(true);}
    function onKey(e){
      if(e.key==='Enter'){e.preventDefault();commit(true);}
      else if(e.key==='Escape'){e.preventDefault();commit(false);}
      else if(fileKey(e)) commit(true);
    }
    function commit(ok){
      if(done) return; done=true;
      inp.removeEventListener('blur',onBlur);
      inp.removeEventListener('keydown',onKey);
      inp.hidden=true;b.hidden=false;
      var v=inp.value.trim();
      var kept=inp.style.cssText;
      inp.style.cssText='';
      /* a name refused (taken, say: the message says why) stays to be
         changed, not thrown away */
      if(ok&&v&&v!==was&&!renameOnScreen(v)&&nameOnScreen()===was){
        done=false;b.hidden=true;inp.style.cssText=kept;inp.hidden=false;
        inp.value=v;
        inp.addEventListener('blur',onBlur);
        inp.addEventListener('keydown',onKey);
        setTimeout(function(){if(!done){inp.focus();inp.select();}},0);
        return;
      }
      syncQatName();
    }
    inp.addEventListener('blur',onBlur);
    inp.addEventListener('keydown',onKey);
  }
  /* the readout is the Save button's: its words are the button's tooltip,
     with a dot while something is not written yet. The readout itself
     shows only when it needs the user (deck.css: .deck-status.unsaved: a
     full browser, a file waiting on a click) */
  function status(){
    try{statusSay();}finally{saveMirror();}
  }
  function saveMirror(){
    var el=$('#deck-status'),b=$('#dc-save'); if(!el||!b) return;
    var t=el.textContent||'';
    var dirty=/^(unsaved|Not saved)/.test(t);
    if(b.classList.contains('sv-dirty')!==dirty)
      b.classList.toggle('sv-dirty',dirty);
    var say=t?t.charAt(0).toUpperCase()+t.slice(1)+'. ':'';
    /* the reason is the readout's tooltip */
    if(t==='Not saved'&&el.title) say+=el.title+' ';
    var tip=say+'Click to save now (Ctrl+S); \u25be for how often and where';
    if(b.getAttribute('data-tip')!==tip) b.setAttribute('data-tip',tip);
    /* an open note says Saving, Saved or why not under it */
    if(typeof jnSaveSync==='function') jnSaveSync();
    if(saveKind==='manual'&&saveStamp&&saveStamp!==saveSaid){
      saveSaid=saveStamp;
      if(typeof saveFlash==='function') saveFlash();
    }
  }
  function statusSay(){
    if(typeof fileSync==='function') fileSync();   /* this deck's file */
    syncQatName();
    /* the bar names what it belongs to; for a poster this is the only
       place the name is shown, since the panel that normally carries it
       is hidden */
    var ti=$('#deck-title');
    if(ti) ti.textContent=(mode==='edit'&&pres&&pres.name)?pres.name:'';
    var el=$('#deck-status');
    /* every target autosaves, not just the app build's project file, so
       the "saving…" half of the readout depends only on the setting, not
       the mode */
    var auto=(typeof autosaveOn==='undefined'||autosaveOn)
      &&(typeof autoSecs==='undefined'||autoSecs>0);
    /* a full browser outranks every other reading. Once localStorage has
       refused a write, "saved" is false about the only copy there is, so
       the readout says so until a write succeeds. */
    /* and for a deck its home does not hold yet, whose only copy is the
       browser's */
    if(draftsFull()&&(saveTarget==='browser'
       ||(pres&&deckWhere(pres.name).kind==='waiting'))){
      /* short enough for the readout at its narrowest; the why and the
         fix are its tooltip and the message Save gives */
      el.textContent='Not saved';
      el.className='deck-status unsaved lsfull';
      el.title='This browser is full, so your changes are not being kept. '
        +'Download a copy, or choose a default folder in the Save menu';
      return;
    }
    /* the remembered file the browser must be allowed to read again: one
       click, and the deck in it is back */
    if(typeof fileWaits!=='undefined'&&fileWaits==='reopen'){
      var rf=(typeof fileReopen!=='undefined'&&fileReopen&&fileReopen.h
        &&fileReopen.h.name)||'the file';
      el.textContent='click to reopen '+rf;
      /* clickable by its own hand: markSaveClickable only marks a
         browser-kept deck, and this click is a read, not a save */
      el.className='deck-status unsaved clickable';
      el.title='\u201c'+((typeof fileReopen!=='undefined'&&fileReopen
        &&fileReopen.name&&deckShownName(fileReopen.name))
        ||'the presentation')+'\u201d lives in '+rf
        +'. Click to let the browser read it again.';
      return;
    }
    /* a file that is waiting on one click says so, instead of
       "unsaved, saving" for the rest of the session */
    if(saveTarget==='file'&&typeof fileWaits!=='undefined'&&fileWaits
       &&source==='draft'){
      el.textContent=fileWaits==='pick'
        ?'unsaved. Click Save to choose the file'
        :fileWaits==='fail'?'unsaved. Click Save to try again'
        :'unsaved. Click Save to keep writing '+(fileName||fileInto());
      el.className='deck-status unsaved';
      markSaveClickable(el);   /* it sets a tooltip of its own */
      el.title=fileWaits==='pick'
        ?'Press Save to choose a file. After that it saves by itself.'
        :fileWaits==='fail'
        ?(fileName||'The file')+' could not be written'
          +(fileWhy?': '+fileWhy.replace(/\.$/,''):'')
          +'. Your changes are kept in this browser.'
        :'Press Save once to carry on saving '
          +(fileName?('to '+fileName):fileInto())+'.';
      return;
    }
    /* the project file refused the last write */
    if(saveTarget==='project'&&source==='draft'
       &&typeof projWhy!=='undefined'&&projWhy){
      el.textContent='Not saved';
      el.className='deck-status unsaved';
      el.title=projWhy+'.';
      return;
    }
    /* a collection edited outside its own tab (Back to the collection) is
       written to the project file on its own; until it lands, the
       readout does not say everything is saved. The same holds for a deck
       left for another with an edit its home has not had: the project
       file or its own file, which may need a click (wait) */
    var owed=(typeof owedElsewhere==='function')?owedElsewhere():null;
    if(owed){
      var going=auto&&!owed.wait;
      el.textContent=going?'unsaved, saving':'unsaved';
      el.className='deck-status draft'+(going?' pending':'');
      markSaveClickable(el);
      el.title='“'+owed.name+'” is not saved in '+owed.where+' yet'
        +(owed.wait?'. Open it and press Save':'');
      if(el.textContent!==el._lastTxt){
        el._lastTxt=el.textContent;scheduleQatFit();}
      return;
    }
    if(source==='draft'){
      /* web/static Save writes to the browser but keeps source='draft';
         show a plain 'saved' — the Save button tooltip explains where */
      /* in the app too: a browser Save must not leave the readout saying
         "unsaved" after toasting "Saved to this browser" */
      if(saveKind==='manual'&&saveStamp){
        el.textContent='saved to '+whereSaved()+', '+fmtT(saveStamp);
        el.className='deck-status saved';
        markSaveClickable(el);   /* this branch returns before the shared
                                    tail below would run */
        return;
      }
      /* a deck the store holds, untouched since it was opened, is saved.
         Reopening a browser-kept deck after a reload (or switching to it)
         must not read "unsaved — saving…" while unedited: the store is
         this deck's home, so it says so. "saving…" is only promised once
         an edit this visit has armed the autosave. */
      var toBrowser=(saveTarget!=='file'&&saveTarget!=='project');
      if(!deckEdited()&&toBrowser&&pres&&draftGet(pres.name)!=null){
        el.textContent='saved to browser';
        el.className='deck-status saved';
        markSaveClickable(el);
        return;
      }
      el.textContent=(auto&&deckEdited())?'unsaved, saving':'unsaved';
    } else if(source==='saved'){
      /* say where, not just when: a time alone does not say whether the
         save went to the browser, the project or a file */
      el.textContent=saveStamp
        ?((saveKind==='auto'?'autosaved to ':'saved to ')+whereSaved()
          +', '+fmtT(saveStamp))
        :'saved to '+whereSaved();
    } else el.textContent='';

    el.className='deck-status '+source;
    /* an autosave on its way is not a warning. The warning colour is kept
       for the states that need something from the user: autosave off, a
       file waiting on a click, a full browser. */
    if(source==='draft'&&auto&&deckEdited()) el.classList.add('pending');
    /* After the className assignment, which would wipe the class */
    markSaveClickable(el);
    /* the readout renames itself between fits, and a wider readout after
       the last fit can end up printed across other controls. Any text
       change re-judges the bar, which drops the readout whole when the
       row is tight. */
    if(el.textContent!==el._lastTxt){
      el._lastTxt=el.textContent;
      /* the readout lives in the thin bar now, so a wider text has to
         re-judge that row too — fitQat drops it whole when tight */
      scheduleQatFit();
    }
    if(!el.classList.contains('clickable')) el.title=el.textContent;
  }
  (function(){
    var el=$('#deck-status');
    if(el) el.addEventListener('click',function(){
      if(!el.classList.contains('clickable')) return;
      /* the reopen click is a read, not a save */
      if(typeof fileWaits!=='undefined'&&fileWaits==='reopen'
         &&typeof reopenFile==='function'){reopenFile();return;}
      var sb=$('#dc-save'); if(sb) sb.click();
    });
  })();
  /* `quiet` persists without recording an undo step. The debounced commit
     that now runs while you type uses it, so a paragraph still costs one
     undo entry (taken on blur, as before) instead of one per phrase —
     which would evict real slide edits from the 50-deep stack. */
  /* whether anything was edited on this visit: the close guard asks only
     about work done here, never about a deck merely opened */
  var editsThisVisit=false;
  /* ...and which decks, by name, so the readout can tell a deck merely
     switched to from the one that was worked on */
  var editedDecks={};
  /* bumped by every edit: the strip moves only its mark on a slide
     change while this still says what it said when it was built (see
     filmMoveMark, 55-sections-and-strip.js) */
  var filmGen=0;
  /* ...and bumped by everything else that changes what a slide draws
     without being an edit: a notebook opened, reloaded or closed (its
     figures are what the frames show), an embedded copy stored, a
     version's card arriving (dropFrameCache, registerShell and
     unregisterShell bump it, and the hidden-deck branches of their
     callers with them). A deck hidden behind a notebook skips the
     refresh such a change asks for, so the way back (setUIMode's strip,
     filmStampKey) reuses what it drew only while this has not moved. */
  var deckViewGen=0;
  function deckViewChanged(src){
    deckViewGen++;
    /* ...and where (viewGens, beside cardElMemo): a notebook's stem, a
       card's ref, or -- named by nothing -- everything */
    var g=viewGens;g.n++;
    if(src==null) g.all=g.n; else g.of[String(src)]=g.n;
  }
  /* Whether the deck has changed since a save was sent is this counter,
     not a re-serialisation: comparing by deep-copying and stringifying the
     deck twice per save is costly on a large deck. Both paths that change
     the deck for keeps bump it: markDirty, and histRestore, which writes
     without one. A save is "still exact" when the deck on screen is the
     same object at the same count (60-saving stillSaved). A change that
     went through neither was missed by the draft write too. embDirtyAt
     says which deck, for the idle consolidation (embNeedsSend). */
  var deckGen=0,embDirtyAt={},embSentAt={};
  function deckChanged(){
    deckGen++;
    if(pres&&pres.name) embDirtyAt[pres.name]=deckGen;
  }
  function deckEdited(){return !!(pres&&editedDecks[pres.name]);}
  function markDirty(quiet){
    /* a file another window is editing is read only here */
    if(typeof winRefuse==='function'&&winRefuse(quiet)) return;
    /* ...and so is what is on a linked presentation's slide */
    if(!quiet&&typeof partRefuse==='function') partRefuse();
    /* a guide's practice file changed after its guide is a file now */
    if(typeof gdScratchEdit==='function') gdScratchEdit(quiet);
    filmGen++;
    deckChanged();
    /* a thing made while the Story has a click lit arrives on that click,
       before the undo step so it is the same step */
    if(!quiet&&typeof storyAdopt==='function') storyAdopt();
    /* a committed edit to a clone reaches its clones first, so the
       history entry and the draft below hold the synced deck */
    if(!quiet&&typeof cmpFollowSel==='function') cmpFollowSel();
    /* ...and then along every link arrow from the selection */
    if(!quiet&&typeof lnkFollowSel==='function') lnkFollowSel();
    /* a mark is drawn after what it is on has come (48q) */
    if(!quiet&&typeof mkSettle==='function') mkSettle();
    /* the last slide gone leaves an empty one, in the same undo step. One
       added later, as the page is drawn, is a change of its own: undo
       would only ever take that away, and the slide would not come back */
    if(!quiet&&pres&&(!pres.kind||pres.kind==='starboard')
       &&Array.isArray(pres.slides)&&!pres.slides.length)
      pres.slides.push(emptySlide());
    /* 'laid': the pages a logbook's words were laid out on, or the names
       its slides were given as it opened (ensureSids). They are made again
       at every opening, so in a file with no change of its own they are
       nothing to save */
    var laid=quiet==='laid'&&!deckEdited();
    if(!laid){
      source='draft';editsThisVisit=true;
      if(pres&&pres.name) editedDecks[pres.name]=1;
      saveKind='';
      scheduleDraftWrite();   /* the stringify+localStorage cost, debounced */
    }
    if(typeof storyInvalidate==='function') storyInvalidate();
    status();
    /* an edit Ctrl+Z would undo counts toward "after every n" */
    if(!quiet&&typeof autoEditCount==='function') autoEditCount();
    if(!laid) scheduleAutosave();
    if(typeof liveEdited==='function') liveEdited();
    /* every logbook page's box kept right; a board's new objects brought
       to where the user is looking; before the undo step */
    if(typeof kindAfterEdit==='function') kindAfterEdit(quiet);
    if(!quiet) histPush();
    /* what is drawn on an object, once the change is on the page (48q) */
    if(typeof mkSoon==='function') mkSoon();
    if(!quiet&&typeof lbFileStep==='function') lbFileStep();
    /* a version at a natural break in the work, which makes a timeline
       readable (see 46-history.js) */
    if(!quiet) histIdleTick();
    renderSelPane();   /* keep the Objects pane in step (no-op if closed) */
    if(!quiet&&typeof imgPaneKeep==='function') imgPaneKeep();   /* Images */
    if(window.SemDeckFindSync) window.SemDeckFindSync();   /* and Find */
    /* and the numbers, which are the same fact about the same slide. Same
       no-op-when-closed contract. */
    if(typeof sizePaneSync==='function') sizePaneSync();
    /* ...and the steps of an equation or a shape: a drag ends with no slide
       drawn, and is a change to the step that is on it. An edit ends their
       playing. */
    if(!quiet&&typeof chsEnd==='function') chsEnd();
    if(!quiet&&typeof stpPaneSync==='function') stpPaneSync();
    /* Object history is derived on demand from undo plus the live model.
       When its pane is open, a committed edit must redraw that final
       "now" row; quiet slider/typing previews would otherwise parse 24
       whole-deck snapshots per input event. */
    var ohp=$('#objhist');
    if(!quiet&&ohp&&!ohp.hidden) renderObjHist();
    /* ...and the full-screen view, if that is the one open */
    var ohv=$('#oh-ov');
    if(!quiet&&ohv&&!ohv.hidden) renderObjHistOverview();
    if(typeof numsFollowSoon==='function') numsFollowSoon();
    refreshThumb(cur);
  }
  /* A new deck is a change to the project. A deck made and kept (the
     importer's draft) reached junoview_project.json only if something
     marked it dirty. Create slides' decks got slide ids minted as they
     opened, and a deck made with its ids in hand (Make slides)
     never did: it lived in this browser's drafts and the readout said
     "unsaved" until some other save carried it. So the deck on screen,
     just made, counts as edited for the readout, the close guard and the
     autosave, and is written soon, at idle after its first frame
     (scheduleAutosave's `soon`): lean, its kept copies with the
     consolidation, as any edit's are. No undo step and no strip rebuild:
     making the deck is not an edit inside it. Both makers come here
     (11-autodeck autoDeckImport, 64b cpsMadeOpened). */
  function deckMadeNew(){
    if(!pres||!pres.name) return;
    source='draft';editsThisVisit=true;editedDecks[pres.name]=1;
    deckChanged();
    /* this browser's copy is written now: until there is one, a file left
       before its first edit is in no store and is gone */
    scheduleDraftWrite();
    status();
    scheduleAutosave(2000);
  }
  /* A new deck nobody has edited: one the New buttons put on screen
     (source 'auto') that no saved list holds. It starts saving with its
     first edit; until then no project write carries it (60-saving
     mergedPresentations) and opening it is not an edit (55-sections
     openDeck). The deck made above is not one: it is kept. */
  function deckFresh(){
    return source==='auto'&&!!pres&&!savedByName(pres.name);
  }
  /* ---- Keep the current slide's thumbnail live ----
     The strip is rebuilt by refresh() on a slide change, layout or
     reorder, but editing the current slide would leave its thumbnail
     stale. So just that one row is redrawn, debounced: renderFilm()
     rebuilds every row with its drag wiring, which is far too much to do
     on each edit. */
  var thumbT=null;
  function refreshThumb(i){
    clearTimeout(thumbT);
    var deck=pres,slide=pres.slides[i];
    thumbT=setTimeout(function(){
      if(pres!==deck||pres.slides[i]!==slide) return;
      var s=pres.slides[i]; if(!s) return;
      var row=$('#film-list .film-row[data-idx="'+i+'"]');
      if(!row) return;
      /* redrawn here, so no longer what the strip filed it under: the next
         build draws it afresh rather than keeping it (renderFilm), its
         picture included (_fk) */
      row._key=null;row._fk=null;row._pj=null;
      var old=row.querySelector('.mini-diagram');
      /* the current row in notebook view is the big inline pane editor,
         not a thumbnail — leave that alone. In headings mode there is no
         thumbnail at all, and this correctly does nothing. */
      if(old&&old.parentNode){
        miniHNow=miniH();
        filmUnlazy(row);   /* a box still waiting to be drawn is drawn now */
        old.parentNode.replaceChild(miniOf(s),old);
      }
      var tt=row.querySelector('.film-t');
      /* filmText, not slideTitle: in headings mode the row is named by
         the slide's heading, and refreshing it with the other function
         would rename it back on the first edit */
      if(tt) tt.textContent=filmStripText(s);
      row.dataset.lvl=headLevel(s);
      syncFilmBuild(i);
    },140);
  }
  /* ---------- undo / redo (snapshots of the slide content) ---------- */
  var undoStack=[],redoStack=[],histSnap=null,histHeadMarks=[];
  var histOf=null,undoKept=[];
  /* the section names alone, or null when there are none — the same
     empty-is-null trick pres.styles uses, so a deck with no sections
     serialises into the snapshot exactly as it did before they existed */
  function secNames(of){
    var m=arguments.length?of:pres&&pres.sections,out=null;
    if(m) Object.keys(m).forEach(function(k){
      if(!m[k]) return;
      out=out||{};
      /* the name and the arrival are content; whether a section is folded
         is a way of looking at the strip and stays out */
      if(m[k].trans||m[k].color||m[k].link){
        out[k]={name:(m[k].name)||'Untitled section'};
        if(m[k].trans) out[k].trans=m[k].trans;
        if(m[k].color) out[k].color=m[k].color;
        /* linking and unlinking a part are edits like any other */
        if(m[k].link) out[k].link=m[k].link;
      } else out[k]=(m[k].name)||'Untitled section';
    });
    return out;
  }
  /* What undo can see. Anything left out of this object is not merely
     un-undoable: it goes inconsistent, because what is in it is derived
     from what is not. The type scale is an example: scaleStyles() rewrites
     pres.styles and then writes the new sizes into every text box. If only
     the boxes were snapshotted, Ctrl+Z would put the boxes back and leave
     the style definitions scaled, and scale/undo/scale would drift the
     type further each time. Page size and page background are another:
     annots are stored in percentages, so changing either leaves this
     object identical, histPush's "nothing actually changed" guard fires,
     and no undo entry is created. */
  /* ---- A picture is named in the snapshot, not copied ----
     A pasted picture is a data: URL inside the slide, so every snapshot
     (one per committed edit, fifty deep) would carry every picture in the
     deck. A string this long is the same picture from one snapshot to the
     next, so the snapshot carries a short name for it (NUL + "jvpic<n>";
     a NUL is not something a deck's text holds) and histParse puts the
     picture back. V8 caches a string's hash, so naming the same string
     object again is a lookup. Whatever parses a snapshot goes through
     histParse: histRestore and Object history (00-page.js), and nothing
     else reads them. The names are forgotten with the stack (histReset)
     and pruned as the stack moves on. */
  var HIST_BIG=8192,histBig=new Map(),histBigBack=new Map(),histBigN=0;
  function histBigRep(k,v){
    if(typeof v==='string'&&v.length>HIST_BIG){
      var id=histBig.get(v);
      if(!id){
        id='\u0000jvpic'+(++histBigN);histBig.set(v,id);histBigBack.set(id,v);}
      return id;
    }
    return v;
  }
  function histParse(snap){
    if(snap.indexOf('\\u0000jvpic')<0) return JSON.parse(snap);
    return JSON.parse(snap,function(k,v){
      return (typeof v==='string'&&v.charCodeAt(0)===0&&histBigBack.has(v))
        ?histBigBack.get(v):v;});
  }
  function histBigForget(){
    histBig=new Map();histBigBack=new Map();histBigLast=null;}
  /* A deck of words has nothing to name, and a replacer costs every
     snapshot V8's fast path. So the snapshot is written plain and kept
     when no quoted run in it is longer than HIST_BIG: an unescaped quote
     opens and closes every string, so no such run means no string the
     replacer would name, and the plain text is what the replacer writes.
     One that has a run goes through the replacer, and the deck is
     remembered (histBigLast) so its next snapshot goes straight there.
     Either way the same deck gives the same text. */
  var histBigLast=null;
  function histHasBig(s){
    if(s.length<=HIST_BIG) return false;
    var i=-1,j=s.indexOf('"');
    while(j>=0){
      var n=0;
      while(s.charCodeAt(j-1-n)===92) n++;
      if(!(n&1)){if(i>=0&&j-i>HIST_BIG) return true;i=j;}
      j=s.indexOf('"',j+1);
    }
    return false;
  }
  function histJson(o){
    if(histBigLast!==pres){
      var s=JSON.stringify(o);
      if(!histHasBig(s)) return s;
      histBigLast=pres;
    }
    return JSON.stringify(o,histBigRep);
  }
  /* ---- A slide as text, to tell whether it is what it was ----
     The strip asks this of every slide each time it is drawn, and undo
     asks it of every slide of the deck it leaves and the one it brings
     back. A picture pasted into a slide is megabytes of that text, so a
     long string is written as a short name for what it holds: the same
     string, the same name. A slide with no long string is written as
     JSON.stringify writes it, so the text depends only on what the slide
     holds. The names are this page's and only for comparing: nothing
     stored is written with them. They are let go once there are many,
     after whatever is comparing has finished, and a name is never used
     twice, so a text written before then matches none written after. */
  var sameBig=new Map(),sameBigN=0,sameBigT=null,
    sameBigOf=(typeof WeakSet==='function')?new WeakSet():null;
  function sameBigRep(k,v){
    if(typeof v==='string'&&v.length>HIST_BIG){
      var id=sameBig.get(v);
      if(!id){
        id='\u0000jvsame'+(++sameBigN);sameBig.set(v,id);
        if(sameBig.size>200&&!sameBigT) sameBigT=setTimeout(function(){
          sameBigT=null;sameBig.clear();},0);
      }
      return id;
    }
    return v;
  }
  /* a long string among a slide's objects' own values, or one level down
     (a flip book's frames): the cheap look that spares writing the whole
     slide out to find one */
  function slideBigIn(s){
    var an=s&&s.annots,i,j,a,k,v;
    function long(x){return typeof x==='string'&&x.length>HIST_BIG;}
    if(!Array.isArray(an)) return false;
    for(i=0;i<an.length;i++){
      a=an[i];
      if(!a||typeof a!=='object') continue;
      for(k in a){
        v=a[k];
        if(long(v)) return true;
        if(Array.isArray(v)) for(j=0;j<v.length;j++)
          if(v[j]&&typeof v[j]==='object'&&long(v[j].src)) return true;
      }
    }
    return false;
  }
  function slideText(s){
    if(!s||typeof s!=='object') return JSON.stringify(s);
    if(!(sameBigOf&&sameBigOf.has(s))){
      if(!slideBigIn(s)){
        var t=JSON.stringify(s);
        if(typeof t!=='string'||!histHasBig(t)) return t;
      }
      if(sameBigOf) sameBigOf.add(s);
    }
    return JSON.stringify(s,sameBigRep);
  }
  /* names no snapshot still uses are dropped now and then: a picture
     cropped twenty times leaves nineteen it no longer needs */
  function histBigPrune(){
    if(histBigBack.size<=24) return;
    var used={},re=/\\u0000jvpic\d+/g;
    undoStack.concat(redoStack,[histSnap]).forEach(function(s){
      var m=String(s||'').match(re);
      if(m) m.forEach(function(x){used[x]=1;});
    });
    histBigBack.forEach(function(v,id){
      if(used[JSON.stringify(id).slice(1,-1)]) return;
      histBigBack.delete(id);histBig.delete(v);
    });
  }
  function histState(keys){
    /* every object is named before it is snapshotted. A render names what
       it draws (ensureOids), and a slide just made (New slide, a layout's
       slots) is first drawn after the markDirty that took its snapshot, so
       the step Ctrl+Z went back to would hold those objects with no names
       and they would come back under new ones: the selection undo finds by
       name would be dropped, and Object history and a live share's merge
       would lose track of them. Minting is idempotent and invisible, so it
       is not an edit. Nor is writing down where a new title slide's two
       texts stand, which drawing it does too (titleProps). */
    (pres.slides||[]).forEach(function(s){
      ensureOids(s);
      if(s&&s.layout==='title'){titleProps(s,'t');titleProps(s,'s');}
    });
    var st={
      /* how many of the changes others made in a live share it holds
         (histWithOthers). First, as histLv reads it there. */
      lv:(typeof histOthN==='number'&&histOthN)||undefined,
      slides:pres.slides||[],
      layouts:pres.layouts||[],
      talkMins:pres.talkMins||0,auto:pres.auto||null,
      showNums:pres.showNums||0,tapzoom:pres.tapzoom||0,
      pzMark:pres.pzMark||null,
      /* the way into each presentation when presenting (left out when it
         is the usual, as an older step has it) */
      xfer:pres.xfer||undefined,
      hideTrace:pres.hideTrace||0,wmark:pres.wmark||null,
      cbIso:pres.cbIso||0,
      cbLive:pres.cbLive||0,
      cbShowRun:pres.cbShowRun||0,
      cbBtnOff:pres.cbBtnOff||0,
      cbBtnOut:pres.cbBtnOut||0,
      cbDir:pres.cbDir||null,
      /* none and an empty list are the same deck */
      scripts:(pres.scripts&&pres.scripts.length)?pres.scripts:null,
      head:pres.head||null,foot:pres.foot||null,
      /* an empty styles object and no styles object are the same deck —
         serialise them the same way or merely reading a style (which
         lazily creates {}) would record a phantom undo step */
      styles:(pres.styles&&Object.keys(pres.styles).length)
        ?pres.styles:null,
      /* the page's type scale is read under the styles, so it is as
         undoable as they are (a template applied, then Ctrl+Z) */
      scale:pres.scale||null,
      /* the types you invented are as undoable as the boxes wearing
         them, and for the same reason the styles are: delete a type and
         Ctrl+Z must bring back both the type and the a.style tags that
         deleteCustomType stripped. Empty serialises as null on the same
         argument as styles - merely reading the list lazily creates it,
         and a phantom undo step for reading is worse than none. */
      types:(pres.types&&pres.types.length)?pres.types:null,
      /* a token change repaints every item referencing it, so it is an
         edit like any other and Ctrl+Z has to reach it. Empty
         serialises as null on the same argument styles makes: merely
         reading the registry must not record a phantom step. */
      tokens:(pres.tokens&&Object.keys(pres.tokens).length)
        ?pres.tokens:null,
      tstyles:pres.tstyles||null,
      kit:pres.kit||null,
      lecs:(pres.lecs&&pres.lecs.length)?pres.lecs:undefined,
      /* the definitions are as undoable as the instances wearing them:
         Ctrl+Z after a push has to put both back, or the deck is left
         with instances stamped from a definition that no longer says that
         (the same argument styles and types make above) */
      components:(pres.components&&Object.keys(pres.components).length)
        ?pres.components:null,
      /* a master is a look slides inherit live, and sl.mast points at it,
         so it is content exactly as components are. histRestore has
         'masters' in its delete-what-is-absent list, so it must be saved
         here, or every undo would destroy the whole registry and leave
         every wearer tagged at nothing. Empty is null like its neighbours,
         so merely opening the Masters panel (mastStore() creates
         pres.masters={} lazily) does not record a phantom step. */
      masters:(pres.masters&&Object.keys(pres.masters).length)
        ?pres.masters:null,
      /* which figures are live links is an edit. A change that leaves
         `pres` untouched makes histPush's `st===histSnap` return early, so
         no entry is pushed and Ctrl+Z rewinds whatever came before (the
         same trap noted for EMBED). setRefLive mutates pres.live, so
         histState must serialise it, or flipping a figure to Live and
         pressing Ctrl+Z would move back a text box edited earlier while
         the switch stays flipped. Empty serialises as null like its
         neighbours, because setRefLive creates pres.live={} lazily and
         merely turning a link off must not record a phantom step. */
      live:(pres.live&&Object.keys(pres.live).length)?pres.live:null,
      /* a logbook's words are content, as a text box's are (they are in
         `slides`): its running text, its sections' texts, its margins, and
         a board's starting point. If they were not saved here, Ctrl+Z
         would bring the pages back and leave the words as they were, and
         undoing a section break would empty the text. */
      flow:(pres.flow&&(pres.flow.text||pres.flow.html))?pres.flow:null,
      flows:(pres.flows&&Object.keys(pres.flows).length)?pres.flows:null,
      lbm:pres.lbm||null,sbv:pres.sbv||null,sbl:pres.sbl||null,
      lbfn:(pres.lbfn&&Object.keys(pres.lbfn).length)?pres.lbfn:null,
      lbver:(pres.lbver&&Object.keys(pres.lbver).length)?pres.lbver:null,
      /* its page numbers (left out when they are 1, 2, 3) */
      lbpn:(pres.lbpn&&Object.keys(pres.lbpn).length)?pres.lbpn:undefined,
      /* a section's own page set-up */
      lbsp:(pres.lbsp&&Object.keys(pres.lbsp).length)?pres.lbsp:undefined,
      lbeo:pres.lbeo||undefined,
      lbhy:pres.lbhy||undefined,lblang:pres.lblang||undefined,
      lbln:pres.lbln||undefined,
      eqno:pres.eqno||undefined,
      /* the notes about the whole talk, and the scratchpad (padField types
         into them; a slide's own notes are in `slides`) */
      notes:pres.notes||undefined,
      pad:(pres.pad&&pres.pad.length)?pres.pad:undefined,
      /* its two switches. If they were left out, a press of one would make
         no step, and Ctrl+Z after it would take back whatever was done
         before */
      lbhn:pres.lbhn||undefined,lbtrack:pres.lbtrack||undefined,
      lbfont:pres.lbfont||undefined,
      /* what Proofread ignores, so that Ignore can be undone */
      lbok:(pres.lbok&&pres.lbok.length)?pres.lbok:undefined,
      lbwc:pres.lbwc||undefined,
      vals:(pres.vals&&pres.vals.length)?pres.vals:undefined,
      /* a notes page's notes are its content (undefined, and so left out,
         for every other kind: its snapshot is unchanged) */
      cards:(pres.kind==='notes'&&pres.cards)||undefined,
      labels:(pres.kind==='notes'&&pres.labels)||undefined,
      ntypes:(pres.kind==='notes'&&pres.ntypes)||undefined,
      nboard:(pres.kind==='notes'&&pres.nboard)||undefined,
      nviews:(pres.kind==='notes'&&pres.nviews)||undefined,
      ntbl:(pres.kind==='notes'&&pres.ntbl)||undefined,
      /* the cut names are content; which cut is being rehearsed is not,
         and lives in a session variable */
      cuts:(pres.cuts&&Object.keys(pres.cuts).length)?pres.cuts:null,
      /* section names are content and are undoable; whether a section is
         collapsed is a way of looking at the strip, so it is stripped out:
         Ctrl+Z must never open or close one. The tags themselves ride
         inside `slides`. */
      sections:secNames(),
      /* the guides drawn are content: they belong to the deck, are saved
         and re-opened with it, and drawing one is an edit like any other,
         so a mis-drawn guide box or "Clear every guide" is reachable by
         Ctrl+Z. Whether they are shown stays out, on the same argument
         that keeps a section's fold state out: that is a way of looking
         at the page, and lives in the browser's view state. */
      guides:pres.guides||null,
      /* how the deck cites, its library, and which type a slot gets are
         edits like any other: the Citations pane and the "new slides get"
         chooser each call markDirty(). As with pres.live above, if
         pres.cite, pres.bib and pres.slot were not serialised, the
         snapshot would come out identical, histPush's early return would
         fire, and Ctrl+Z after "(Smith 2020)" would put back the box that
         was moved while the style stayed. Deleting a library entry would
         not be undoable at all. Empty is null like their neighbours:
         bibOf() creates pres.bib={} lazily, and merely opening the pane
         must not record a phantom step. */
      cite:(pres.cite&&Object.keys(pres.cite).length)?pres.cite:null,
      bib:(pres.bib&&Object.keys(pres.bib).length)?pres.bib:null,
      slot:(pres.slot&&Object.keys(pres.slot).length)?pres.slot:null,
      /* a collection's content is its items and its layout (the order, the
         notes, what is linked, where each box sits and how big), so a
         collection open as `pres` is undone like a deck. Neither key is
         written for a deck (undefined is left out), so a deck's snapshot
         is unchanged. The folds stay out, as a section's do (colHistItems,
         64-collections.js). */
      items:isColPres(pres)?colHistItems(pres):undefined,
      layout:(isColPres(pres)&&pres.layout)||undefined,
      /* how a canvas plays: if it were not in the snapshot, a change would
         push no step and Ctrl+Z would take back the one before (the same
         trap as pres.live) */
      play:(isColPres(pres)&&pres.play)||undefined,
      /* the animation rule new slides get is the deck's, and keeping or
         forgetting it is an edit Ctrl+Z reaches */
      animRule:pres.animRule||null,
      page:pres.page||null,
      /* linking a deck to a collection (Make as collection) is an edit
         Ctrl+Z takes back, like a part's link */
      col:pres.col||null,
      /* the name of the talk's own slides: a rename is a step */
      ownName:pres.ownName||null,
      cropMarks:pres.cropMarks||0};
    return keys?Object.keys(st):histJson(st);
  }
  /* the same slide, with the identity renderAnnots mints left out: a box
     drawn since the last snapshot carries an oid the snapshot does not,
     and that is not a change to the slide */
  function histSlideSig(s){
    /* (a picture by its name: slideText) */
    return JSON.stringify(s||null,function(k,v){
      return k==='oid'?undefined:sameBigRep(k,histBare(v));});
  }
  /* where the slide at `i` of `a` is in `b`, which has as many: another
     place when the same slides are in another order (its section, which a
     move can change, left out), else its own */
  function histPlace(a,b,i){
    function sig(s){return histSlideSig(Object.assign({},s,{sec:undefined}));}
    var x=a.map(sig),y=b.map(sig);
    if(x.slice().sort().join('\n')!==y.slice().sort().join('\n')) return i;
    for(var k=0;k<y.length;k++) if(y[k]===x[i]&&x[k]!==y[k]) return k;
    return i;
  }
  /* a mark (48q) without where it was drawn, which is worked out from what
     it is on */
  var histDrawn=false;      /* some were drawn since the last step */
  function histBare(v){
    return v&&v.mk&&typeof mkBare==='function'?mkBare(v)
      :v&&v.focus&&typeof focusBare==='function'?focusBare(v):v;}
  /* Settle what is being typed before a format lands on it. Bold, a colour
     swatch and the other keep-the-caret controls mutate the box and push
     their entry first; the words typed in the previous 900 ms would only
     be committed afterwards, by the blur renderAnnots' rebuild fires, so
     the history would read [.., words-less+bold] under [words+bold] and
     the first Ctrl+Z after Bold would remove the sentence and keep the
     bold. The flush is quiet, so the push here gives the typing its own
     entry; it is a no-op when nothing was typed. */
  function histSettle(){
    if(typeof flushTextEdits==='function') flushTextEdits();
    histPush();
  }
  function histReset(){
    /* the one funnel every newly installed `pres` passes through, which
       makes it the only safe place to graft this deck's own text types
       into the shared STYLE_DEFAULTS registry. Miss it and deck A's
       "Quote" is still on the menu after you open deck B. */
    /* armed Match slide/object state belongs to the deck it was started
       in. Its captured slide and object indexes must not follow a switch
       to another presentation, where the same numbers name unrelated
       things and a thumbnail click would be swallowed as a match. */
    if(typeof matchDeckLeave==='function') matchDeckLeave();
    if(typeof lnkPickLeave==='function') lnkPickLeave();
    syncCustomTypes();
    histBigForget();
    /* the notes linked into it are as they are now, before its first
       snapshot: following them is not an edit */
    if(typeof jnLinksOnLoad==='function') jnLinksOnLoad();
    if(typeof mastKeep==='function') mastKeep();
    histOth=[];histOthN=0;
    histSnap=histState();undoStack=[];redoStack=[];histHeadMarks=[];
    histOf=pres;
    updateUndoBtns();
  }
  /* ---- Other people's changes are in no step ----
     In a live share (66-live.js) a colleague's change reaches the deck
     between this page's own steps. A step kept from before it does not hold
     it, and put back as it is would take their work away. So each change is
     written down as it lands, with what was there before it (histOther). A
     snapshot says how many of them it holds (`lv`), and the ones it lacks
     are put on it before it is compared or put back (histWithOthers). */
  var histOth=[],histOthN=0,histKeys=null;
  function histLv(snap){
    snap=String(snap||'');
    return snap.slice(1,6)==='"lv":'?parseInt(snap.slice(6,20),10):0;
  }
  function histOther(op,pre){
    if(op.o==='E') return;     /* a picture's copy is in the stores */
    /* a setting no step holds: only a guide's copy of the file wants it */
    var no=op.o==='d'
      &&(histKeys=histKeys||histState(true)).indexOf(op.f)<0;
    /* a snapshot holds the sections' names and links, not their folds */
    if(op.o==='d'&&op.f==='sections'){
      pre=secNames(pre);
      op=op.x?op:{o:'d',f:op.f,v:secNames(op.v)};
    }
    var k=liveOpKey(op),e=histOth[histOth.length-1];
    /* their typing is a run of changes to one thing: one, while no step
       holds the start of it */
    if(e&&e.k===k&&liveIsField(op)
       &&Math.max(histLv(histSnap),histLv(undoStack[undoStack.length-1]),
         histLv(redoStack[redoStack.length-1]))<e.n){
      e.op=op;return;}
    histOth.push({n:++histOthN,k:k,op:op,pre:pre,no:no});
    /* the ones every step holds are needed no more (a guide keeps steps of
       its own: gdBeforeTake) */
    if(histOth.length>400&&!(typeof gdBefore!=='undefined'&&gdBefore)){
      var held=histLv(undoStack[0]||redoStack[0]||histSnap);
      histOth=histOth.filter(function(x){return x.n>held;});
    }
  }
  /* The changes after the nth, put on the deck `d`, or on a step. What they
     set is as they set it, over whatever this page had there before. */
  function histOthersOn(d,n,step){
    histOth.forEach(function(x){
      if(x.n<=n||(step&&x.no)) return;
      var op=x.op,h=liveIsField(op)&&LIVE_OPS_WORDS[op.f]?liveHost(d,op):null;
      if(h&&typeof h[op.f]==='string'&&typeof x.pre==='string'
        &&typeof op.v==='string') h[op.f]=histSplice(x.pre,op.v,h[op.f]);
      else liveApply(d,op);
    });
    return d;
  }
  /* Words they changed from `pre` to `theirs`, in a step that has `was`.
     Both changes go in when they are apart or side by side. A change they
     made inside words the step does not have (this page wrote them later)
     goes with those words, and where they wrote over this page's words,
     theirs stay. */
  function histSplice(pre,theirs,was){
    if(pre===was||theirs===was) return theirs;
    if(pre===theirs) return was;
    var e=liveSpan(pre,theirs),o=liveSpan(pre,was);
    var after=e.a>=o.z;      /* (at one place, this page's own stand first) */
    if(after||o.a>=e.z){
      var x=after?o:e,y=after?e:o;
      return pre.slice(0,x.a)+x.mid+pre.slice(x.z,y.a)+y.mid+pre.slice(y.z);
    }
    return e.a>=o.a&&e.z<=o.z&&(e.a>o.a||e.z<o.z)?was:theirs;
  }
  function histWithOthers(snap){
    var n=histLv(snap);
    if(typeof snap!=='string'||n>=histOthN) return snap;
    var d=histOthersOn(histParse(snap),n,true),o={lv:histOthN};
    Object.keys(d).forEach(function(k){if(k!=='lv') o[k]=d[k];});
    return histJson(o);
  }
  /* the step the deck is at, with what others have done since it was taken:
     with nothing of this page's own, it is the deck as it is */
  function histCatch(){
    if(histSnap==null||histLv(histSnap)===histOthN) return;
    var st=histState(),up=histWithOthers(histSnap);
    histSnap=histSame(st,up)?st:up;
  }
  /* ---- Undo history stays with its file ----
     A file that is left keeps its undo steps in memory for the rest of the
     visit and gets them back when it returns with the same content
     (histBack). If it changed while away (another window, a linked part) it
     starts a new history, since the old steps would restore a file that no
     longer exists. The file on screen keeps its steps (histArrive). Closing
     a file's tab drops them (histForget). UNDO_KEEP is in characters,
     pictures counted once; the files left longest ago go first. */
  var UNDO_KEEP=48e6;
  function histKeep(){
    if(!pres||!pres.name||histOf!==pres||isColPres(pres)||isViewPres(pres))
      return;
    var nm=pres.name,n=0,i;
    undoKept=undoKept.filter(function(k){return k.name!==nm;});
    if(!undoStack.length&&!redoStack.length) return;
    histAdoptIds();histPush();   /* words still to be a step are one now */
    undoStack.concat(redoStack,[histSnap]).forEach(function(s){n+=s.length;});
    histBigBack.forEach(function(v){n+=v.length;});
    undoKept.push({name:nm,undo:undoStack,redo:redoStack,snap:histSnap,
      marks:histHeadMarks,big:histBig,back:histBigBack,n:n,
      oth:histOth,othN:histOthN});
    for(n=0,i=undoKept.length-1;i>=0;i--){
      n+=undoKept[i].n;
      if(n>UNDO_KEEP) break;
    }
    undoKept=undoKept.slice(i+1);
  }
  function histBack(){
    var k=null,big=histBig,back=histBigBack,st;
    undoKept=undoKept.filter(function(x){
      if(!pres||x.name!==pres.name) return true;
      k=x;return false;});
    if(!k) return;
    /* the pictures by the names its steps call them */
    histBig=k.big;histBigBack=k.back;
    histOth=k.oth||[];histOthN=k.othN||0;
    st=histState();
    if(!histSame(st,k.snap)){
      histBig=big;histBigBack=back;histOth=[];histOthN=0;return;}
    histSnap=st;undoStack=k.undo;redoStack=k.redo;histHeadMarks=k.marks;
    updateUndoBtns();
  }
  function histArrive(){
    if(histOf!==pres||(!undoStack.length&&!redoStack.length)){
      histReset();return;}
    if(typeof matchDeckLeave==='function') matchDeckLeave();
    if(typeof lnkPickLeave==='function') lnkPickLeave();
    var st=histState();
    if(histSame(st,histSnap)) histSnap=st; else histPush();
    updateUndoBtns();
  }
  function histForget(name){
    var f=presFacts(name),of=(f&&f.kind==='binder'&&f.members)||[];
    function its(n){return n===name||of.indexOf(n)>=0;}
    undoKept=undoKept.filter(function(k){return !its(k.name);});
    if(histOf&&its(histOf.name)) histOf=null;
  }
  /* the same file: the same content, less the names a drawing gives
     (oid), the order its keys were written in and what is empty, which
     reading a file back (normPres) settles */
  function histSame(a,b){
    function bare(v){
      if(Array.isArray(v)) return v.map(bare);
      if(!v||typeof v!=='object') return v;
      var o={};
      Object.keys(v).sort().forEach(function(k){
        var x=k==='oid'?null:bare(histLinkBare(k,v[k]));
        if(x&&(typeof x!=='object'||Object.keys(x).length)) o[k]=x;
      });
      return o;
    }
    if(a===b) return true;
    try{return JSON.stringify(bare(JSON.parse(a)))
      ===JSON.stringify(bare(JSON.parse(b)));}
    catch(e){return false;}
  }
  /* the link of a section that shows another presentation, without how that
     was when it was last read: a write of its slides brings that up to date,
     which is no step */
  function histLinkBare(k,v){
    return k==='link'&&v&&typeof v.deck==='string'
      ?{deck:v.deck,edit:v.edit}:v;}
  function histPush(){
    /* what a master draws is kept with the step that changed it, never
       after it: a change of its own would be a step, and end the redo */
    if(typeof mastKeep==='function') mastKeep();
    if(typeof histCatch==='function') histCatch();
    var st=histState();
    if(st===histSnap) return;         /* nothing actually changed */
    /* nor when only names were minted (an oid, a figure's id) or a link
       brought up to date (histLinkBare), or only a logbook's layout moved
       (lbHistSame): a step holding only those was an undo that did
       nothing */
    if(histSnap!=null&&(Math.abs(st.length-histSnap.length)<2000||histDrawn)){
      histDrawn=false;
      try{
        if(histNoIds(st)===histNoIds(histSnap)
           ||(typeof lbHistSame==='function'&&lbHistSame(st,histSnap))){
          histSnap=st;return;}
      }catch(e){}
    }
    undoStack.push(histSnap);
    if(undoStack.length>50){undoStack.shift();histMarksShift();}
    redoStack.length=0;histSnap=st;updateUndoBtns();
    /* the stack moved on -- pruned only now, when the snapshot just
       taken is histSnap: a picture that first appears in it is named
       nowhere else yet, and pruning before would orphan its name */
    if(undoStack.length>=50) histBigPrune();
    /* drops marks for restores that are no longer in the undo stack */
    histHeadMarks=histHeadMarks.filter(function(m){
      return m.depth<undoStack.length;});
  }
  /* ---- A pause in a logbook's typing is a step ----
     Typed words are committed quietly as you go, without adding a step to
     this stack, and become one step when the box is left. For a text box on
     a slide that is a sentence; for a logbook's running text it would be
     everything since the caret went in. So a pause in typing is a step, as
     in Word, and Ctrl+Z from outside the text takes back the last run of
     words.
     The text's own Ctrl+Z (its journal, while the caret is in it; a slide's
     box has one too) is kept in step with this stack rather than pushed
     onto it: words that go back a step are an undo here too, and words that
     come forward again a redo.
     Otherwise leaving the text and pressing Ctrl+Z would bring back what
     was just undone. `walk`: that Ctrl+Z (-1) or its redo (1) is what
     changed the words (histWalk). */
  function histTyped(walk){
    if(typeof histCatch==='function') histCatch();
    var st=histState();
    if(st===histSnap) return;
    /* (a logbook's layout can differ by a hair for the same words, 57h
       lbHistSame: the deck as it is becomes the step it matched) */
    var same=typeof lbHistSame==='function'?lbHistSame:function(a,b){
      return a===b;};
    if(same(st,histSnap)){histSnap=st;return;}
    if(walk){histWalk(st,walk<0,same);return;}
    var n=undoStack.length,m=redoStack.length;
    if(n&&same(st,undoStack[n-1])){
      redoStack.push(histSnap);undoStack.pop();histSnap=st;
      updateUndoBtns();return;
    }
    if(m&&same(st,redoStack[m-1])){
      undoStack.push(histSnap);redoStack.pop();histSnap=st;
      updateUndoBtns();return;
    }
    histPush();
  }
  /* a command writing a logbook's words more than once (Contents: the list,
     then its page numbers) holds the step until it has finished */
  var histHeld=0;
  /* The text's own undo took one step, to `st`. One of its steps can hold
     several of this stack's (a command that wrote the words twice): all of
     them are crossed. Or it can stop between two of them, which is a place
     of its own with the rest still ahead of it. Never a new step: the next
     Ctrl+Z would go to what was just undone. */
  function histWalk(st,back,same){
    var from=back?undoStack:redoStack,to=back?redoStack:undoStack,
      i=from.length-1;
    while(i>=0&&!same(st,from[i])) i--;
    to.push(histSnap);
    if(i>=0){
      while(from.length>i+1) to.push(from.pop());
      from.pop();
    }
    histSnap=st;updateUndoBtns();
  }
  /* ---- Minted ids go into the baseline ----
     renderAnnots names each object it draws (oid) without counting that as
     an edit, and undo finds the selection again by those names. When the
     deck differs from the snapshot by minted names alone, the snapshot
     becomes the deck and no step is pushed. Anything else pending (a typed
     word, a held nudge) is a real difference and is left for its own
     commit. */
  function histNoIds(snap){
    var used=histCapsUsed(snap);
    return JSON.stringify(JSON.parse(snap),function(k,v){
      return k==='oid'||(k==='cap'&&!used[v])?undefined
        :histBare(histLinkBare(k,v));});
  }
  /* The figure ids (cap) a caption or a reference names. Numbering the
     figures gives every picture on screen one as it is drawn
     (figNumbersOf), and one nothing names is a minted name like an oid,
     not an edit. */
  function histCapsUsed(snap){
    var used={},re=/"capOf":"([^"]+)"|\{fig:([A-Za-z0-9_-]+)\}/g,m;
    while((m=re.exec(snap))) used[m[1]||m[2]]=1;
    return used;
  }
  function histAdoptIds(){
    if(!pres||histSnap==null) return;
    if(typeof histCatch==='function') histCatch();
    var st=histState();
    if(st===histSnap) return;
    try{if(histNoIds(st)===histNoIds(histSnap)) histSnap=st;}catch(e){}
  }
  /* ---- A box fitted to its pictures goes into the baseline ----
     A flip book's box is fitted once its pictures have been read (45
     flipHug), after the step that put it there. That is no edit: it goes
     into the snapshot the next step starts from, or undoing that step
     would put the old box back and show the book's slide instead of the
     one that was changed. `was`: the box before, [x, y, w, h], which the
     snapshot must still hold (a resize on its way is an edit). */
  function histAdoptBox(a,was){
    if(!pres||histSnap==null||!a.oid) return;
    var ks=['x','y','w','h'];
    try{
      var d=JSON.parse(histSnap),hit=0;
      (d.slides||[]).forEach(function(s){
        (s&&s.annots||[]).forEach(function(b){
          if(!b||b.oid!==a.oid||ks.some(function(k,i){
            return b[k]!==was[i];})) return;
          ks.forEach(function(k){b[k]=a[k];});hit=1;
        });
      });
      if(hit) histSnap=JSON.stringify(d);
    }catch(e){}
  }
  /* ---- Slide ids from ensureSids go into the baseline ----
     A slide is given an id (sid) the first time something needs one (a
     save, a version, a rehearsal, a slide link, a live share), and that
     naming must not be an undo step. Unlike an oid, a sid is kept, so it is
     written into the snapshot the next step starts from, on the slide it
     was given to (same position in a deck of the same length, with the id
     it had before), and an undo to that snapshot keeps it. Anything else
     pending stays pending. `minted` is ensureSids' [{i, was, sid}]. */
  function histAdoptSids(minted){
    if(!pres||histSnap==null) return;
    try{
      var d=JSON.parse(histSnap),sl=d&&d.slides,hit=0;
      if(!Array.isArray(sl)||sl.length!==(pres.slides||[]).length) return;
      minted.forEach(function(m){
        var s=sl[m.i];
        if(s&&typeof s==='object'&&s.sid===m.was){s.sid=m.sid;hit++;}
      });
      /* parsed and written again it is the text histJson wrote: a
         picture's short name (histBigRep) stays the string it was */
      if(hit) histSnap=JSON.stringify(d);
    }catch(e){}
  }
  /* ---- Head position across an undo ----
     The undo stack survives "Go back to this version": its entries are
     JSON text, not references into the replaced deck, and histRestore
     reads every whole-deck key, so the entry markDirty pushes is the
     previous deck. The entry cannot carry the head pointer, though. A
     restore moves the head to the restored version, and an undo that put
     the content back with the head left there would make the next save a
     child of the wrong version. So a restore leaves a mark at its depth in
     the stack: undo across it moves the head back, redo moves it on. */
  function histMarkHead(from,to){
    histHeadMarks.push({depth:undoStack.length,from:from,to:to});
  }
  function histMarkHeadNow(){
    /* the branch flow takes its own snapshot after the restore, and that
       is where a redo should land the head */
    var m=histHeadMarks[histHeadMarks.length-1];
    if(m&&m.depth===undoStack.length) m.to={h:histHead,br:histBranch};
  }
  function histMarksShift(){
    /* the merge screen's Undo goes back to where the screen opened */
    if(typeof mgNow!=='undefined'&&mgNow&&mgNow.depth) mgNow.depth--;
    histHeadMarks=histHeadMarks.map(function(m){
      return {depth:m.depth-1,from:m.from,to:m.to,emb:m.emb};
    }).filter(function(m){return m.depth>0;});
  }
  /* ---- A step for figures' kept copies ----
     Update replaces figures' kept copies (EMBED), which live beside the
     deck and are in no snapshot. Its figures make one step together: the
     deck as it was before them, and a mark at that depth holding the
     copies before and after, so undo across it puts the old copies back
     and redo the new ones. histEmbBegin is taken before the figures
     change; what they pushed on the stack meanwhile is this one step. */
  function histEmbBegin(){return {snap:histSnap,n:undoStack.length};}
  function histEmbStep(keys,from){
    var was={},now={},any=false;
    function plain(e){
      return {title:e.title,kind:e.kind,html:e.html,code:e.code||''};}
    (keys||[]).forEach(function(k){
      var p=EMBPREV[k],e=EMBED[k];
      if(!p||!p.html||!e) return;
      was[k]=plain(p);now[k]=plain(e);any=true;
    });
    if(!any||!from||from.snap==null||undoStack.length<from.n) return;
    undoStack.length=from.n;
    undoStack.push(from.snap);
    if(undoStack.length>50){undoStack.shift();histMarksShift();}
    redoStack.length=0;histSnap=histState();
    histHeadMarks=histHeadMarks.filter(function(m){
      return m.depth<undoStack.length;});
    histHeadMarks.push({depth:undoStack.length,emb:{was:was,now:now}});
    updateUndoBtns();
  }
  /* copies put back by an undo or redo across that mark, before the deck
     is drawn again */
  function histEmbPut(map){
    Object.keys(map).forEach(function(k){
      embPut(k,map[k],embWas(k,map[k]));});
    embSaveSoon();
  }
  /* ...and once an undo has the deck back: a live link draws from the
     notebook, so one whose figure was put back is a kept copy again, as Put
     the old figures back leaves it (embRestore) */
  function histEmbCut(map){
    var cut=0;
    Object.keys(map).forEach(function(k){cut+=embPutBack(k,map[k]);});
    if(!cut) return;
    histSnap=histState();
    refresh();
  }
  function histHeadTo(p){
    histHead=p.h||null;histBranch=p.br||'';
    histPtrSave(pres.name);
    histBrChip();
  }
  function histRestore(snap){
    var d;try{d=histParse(snap);}catch(e){return;}
    /* a collection has no slides to land on: its items and layout come
       back, and it is drawn again (64-collections.js) */
    if(isColPres(pres)){colHistRestore(d);return;}
    /* Where the change was, and what was selected. Undo moves `cur` to the
       first slide that differs between the current deck and the one coming
       back, as PowerPoint does, so a change on another slide is not undone
       out of sight. When the slide on screen is among those that differ
       (a text style, the equation numbers: many at once), it stays on
       screen, and one that was moved is followed. The selected items are
       remembered by oid and selected again where they survive on the slide
       we land on, so the ribbon stays on the Object tab and arrow keys keep
       nudging them. */
    var was=pres.slides||[],keepOids=[],sWas=was[cur];
    if(sWas&&sWas.annots) selIdxs().forEach(function(i){
      var a=sWas.annots[i]; if(a&&a.oid) keepOids.push(a.oid);});
    var keepTitle=(selAnnot==='t'||selAnnot==='s')?selAnnot:null;
    pres.slides=d.slides||[];
    var jump=-1,nSl=Math.max(was.length,pres.slides.length);
    for(var si=0;si<nSl&&jump<0;si++)
      if(histSlideSig(was[si])!==histSlideSig(pres.slides[si])) jump=si;
    if(jump>=0&&sWas&&was.length===pres.slides.length
       &&histSlideSig(sWas)!==histSlideSig(pres.slides[cur]))
      jump=histPlace(was,pres.slides,cur);
    /* a slide taken away (an added slide undone): back on the slide it
       was added after, where you were */
    var gone=jump>0?was.length-pres.slides.length:0;
    if(gone>0&&was.slice(jump+gone).every(function(w2,k){
      return histSlideSig(w2)===histSlideSig(pres.slides[jump+k]);})) jump--;
    /* what was selected goes back to another slide or page than it is on (it
       was dragged from there): that one */
    if(keepOids.length&&(isLogbook()||was.length===pres.slides.length)){
      var holds=function(s){
        return !!s&&(s.annots||[]).some(function(a){
          return !!a&&a.oid===keepOids[0];});},
        home=pres.slides.findIndex(function(s,k){
          return holds(s)&&!holds(was[k]);});
      if(home>=0) jump=home;
    }
    if(jump>=0) cur=jump;
    if(d.showNums) pres.showNums=1; else delete pres.showNums;
    if(d.pzMark) pres.pzMark=d.pzMark; else delete pres.pzMark;
    if(d.xfer) pres.xfer=d.xfer; else delete pres.xfer;
    if(d.tapzoom) pres.tapzoom=1; else delete pres.tapzoom;
    if(d.hideTrace) pres.hideTrace=1; else delete pres.hideTrace;
    if(d.cbIso) pres.cbIso=1; else delete pres.cbIso;
    if(d.cbLive) pres.cbLive=1; else delete pres.cbLive;
    if(d.cbShowRun) pres.cbShowRun=1; else delete pres.cbShowRun;
    if(d.cbBtnOff) pres.cbBtnOff=1; else delete pres.cbBtnOff;
    if(d.cbBtnOut) pres.cbBtnOut=1; else delete pres.cbBtnOut;
    if(d.cbDir) pres.cbDir=d.cbDir; else delete pres.cbDir;
    if(d.scripts) pres.scripts=d.scripts; else delete pres.scripts;
    var pageWas=pageOf().id,zoomWas=lbZoomHeld();
    /* 'layouts' belongs in this list: histState snapshots it, and without
       reading it back a change to a custom slide layout could not be
       undone. d.layouts is always emitted and [] is truthy, so this assigns
       rather than deletes. */
    /* a logbook's column must not write its old words over the restored
       ones */
    if(typeof lbHistIn==='function') lbHistIn();
    var liveWas=pres.live||{};
    ['wmark','head','foot','styles','tokens','components','cuts',
     'guides','masters','layouts','page','cropMarks','live',
     'scale']
      .forEach(function(k){
        if(d[k]) pres[k]=d[k]; else delete pres[k];});
    liveMoved(liveWas,pres.live).forEach(dropFrameCache);
    if(d.tstyles) pres.tstyles=d.tstyles; else delete pres.tstyles;
    if(d.kit) pres.kit=d.kit; else delete pres.kit;
    if(d.lecs) pres.lecs=d.lecs; else delete pres.lecs;
    if(d.eqno) pres.eqno=d.eqno; else delete pres.eqno;
    ['flows','lbm','sbv','sbl','lbfn','lbver','lbpn','lbeo','lbhy','lblang',
     'lbln','lbhn','lbtrack','lbfont','lbsp'].forEach(function(k){
      if(d[k]) pres[k]=d[k]; else delete pres[k];});
    if(d.lbok) pres.lbok=d.lbok; else delete pres.lbok;
    if(d.lbwc) pres.lbwc=d.lbwc; else delete pres.lbwc;
    if(d.vals) pres.vals=d.vals; else delete pres.vals;
    if(typeof lbReviewSync==='function') lbReviewSync();
    if(pres.kind==='notes'){
      pres.cards=d.cards||[];
      if(d.labels) pres.labels=d.labels; else delete pres.labels;
      if(d.ntypes) pres.ntypes=d.ntypes; else delete pres.ntypes;
      if(d.nboard) pres.nboard=d.nboard; else delete pres.nboard;
      if(d.nviews) pres.nviews=d.nviews; else delete pres.nviews;
      if(d.ntbl) pres.ntbl=d.ntbl; else delete pres.ntbl;
      /* a step kept from before a rename may hold old names in links */
      if(typeof jnNamesSoon==='function') jnNamesSoon();
      if(typeof jnMovesSync==='function') jnMovesSync();
    }
    if(d.flow) pres.flow=d.flow;
    else if(pres.flow) pres.flow={k:'text',text:''};
    /* the collection this deck is linked to: Make as collection and an
       unlink can be undone, like a part's link */
    if(d.col) pres.col=d.col; else delete pres.col;
    /* ...through what happened to collections since the step was taken:
       renamed, the link names the new name; deleted, there is no link */
    if(typeof cpsHistFix==='function') cpsHistFix();
    if(d.talkMins) pres.talkMins=d.talkMins; else delete pres.talkMins;
    if(d.auto) pres.auto=d.auto; else delete pres.auto;
    if(d.ownName) pres.ownName=d.ownName; else delete pres.ownName;
    if(d.notes) pres.notes=d.notes; else delete pres.notes;
    if(d.pad) pres.pad=d.pad; else delete pres.pad;
    /* types are restored separately because the registry has to be
       re-grafted as soon as the list changes: every menu, every specimen
       row and applyStyleTo read STYLE_DEFAULTS, not pres.types, so
       restoring the list without syncing would leave the deck offering a
       type that no longer resolves. */
    if(d.types) pres.types=d.types; else delete pres.types;
    syncCustomTypes();
    /* read back what histState saves (see the note there) */
    ['cite','bib','slot'].forEach(function(k){
      if(d[k]) pres[k]=d[k]; else delete pres[k];});
    /* and the animation rule */
    if(d.animRule) pres.animRule=d.animRule; else delete pres.animRule;
    /* sections get their own merge rather than joining the list above:
       that loop deletes what the snapshot lacks, and the snapshot
       deliberately lacks the fold flags — so it would collapse-or-expand
       every section on every undo. Names come from the snapshot; whether
       a section is open stays exactly as you left it. */
    if(d.sections){
      var secWas=pres.sections||{};
      pres.sections={};
      Object.keys(d.sections).forEach(function(k){
        var v=d.sections[k];
        pres.sections[k]=(v&&typeof v==='object')
          ?{name:v.name||'Untitled section',trans:v.trans,color:v.color,
            link:v.link}
          :{name:v};
        if(!pres.sections[k].trans) delete pres.sections[k].trans;
        if(!pres.sections[k].color) delete pres.sections[k].color;
        if(!pres.sections[k].link) delete pres.sections[k].link;
        if(secWas[k]&&secWas[k].fold) pres.sections[k].fold=1;
      });
    } else delete pres.sections;
    if(cur>=pres.slides.length) cur=Math.max(0,pres.slides.length-1);
    activePane=-1;selAnnot=null;selSet=[];
    if(typeof storyFollow==='function') storyFollow(sWas);
    /* Select by oid on the slide we land on. Set before refresh() so
       renderAnnots' paintSel draws it and showFmt at the end sees the same
       signature: a surviving selection must not read as a fresh one and
       switch the ribbon tab. */
    var sNow=pres.slides[cur],back=[];
    if(sNow&&sNow.annots&&keepOids.length)
      sNow.annots.forEach(function(a,i){
        if(a&&a.oid&&keepOids.indexOf(a.oid)>=0) back.push(i);});
    if(back.length){selSet=back;selAnnot=back[back.length-1];}
    else if(keepTitle&&sNow&&sNow.layout==='title'){
      selAnnot=keepTitle;selSet=[keepTitle];}
    else if(sNow&&sNow.annots&&was[cur]&&was.length===pres.slides.length
            &&!(sNow.sid&&was[cur].sid&&sNow.sid!==was[cur].sid)){
      /* nothing selected survived: what came back is selected, so an
         undone delete leaves the things back in hand, as in PowerPoint.
         Only on the slide that was there, which shares the rest of its
         things (or had none left), never on another slide moved here. */
      var had={},kept=0,came=[],old=was[cur].annots||[];
      old.forEach(function(a){if(a&&a.oid) had[a.oid]=1;});
      sNow.annots.forEach(function(a,i){
        if(!a||!a.oid) return;
        if(had[a.oid]) kept++; else came.push(i);
      });
      if(typeof mkFree==='function') came=mkFree(sNow,came);
      /* Undo shows what it brought back or changed and leaves the ribbon
         on the tab it was pressed from (showFmt reads justDrew once) */
      if(came.length&&(kept||!old.length)){
        selSet=came;selAnnot=came[came.length-1];
        justDrew=undoHeldTab=true;}
      /* ...and with nothing come back, what the step changed: an undone
         move, resize, restyle or typing leaves that thing in hand, even
         from another slide or after a click away */
      else if(!came.length){
        var oldJ={},chg=[];
        old.forEach(function(a){
          if(a&&a.oid) oldJ[a.oid]=JSON.stringify(histBare(stpBare(a)));});
        sNow.annots.forEach(function(a,i){
          if(a&&a.oid&&oldJ[a.oid]
             &&oldJ[a.oid]!==JSON.stringify(histBare(a)))
            chg.push(i);});
        if(chg.length){selSet=chg;selAnnot=chg[chg.length-1];
          justDrew=undoHeldTab=true;}
      }
    }
    /* the styles come back as definitions only. Every text box already
       carries the sizes it had in this snapshot (applyStyleTo writes them
       in), so restyling here would overwrite the restored boxes with the
       restored definitions — the same round trip we are undoing. */
    /* a page size or background is not repainted by refresh(): they are
       applied to the stage, so an undo across one has to re-run the same
       two calls the picker does, and re-fit a ribbon whose column may
       have just changed shape */
    var pageChanged=pageOf().id!==pageWas;
    /* only another size of page is fitted again: a colour coming back
       leaves the zoom where it was */
    if(pageChanged) lbZoomPut(zoomWas);
    /* persist without recording a new history entry */
    source='draft';
    deckChanged();    /* a change all the same: see deckGen */
    /* linked slides edited here: their file goes back too */
    if(typeof partsWriteBack==='function') partsWriteBack();
    draftSet(pres.name||'untitled',JSON.stringify(pres));
    /* a change like any other to a copy that is ahead of its file */
    deckMetaSet(pres.name||'untitled',{edited:Date.now(),
      slides:(pres.slides||[]).length});
    status();scheduleAutosave();
    if(typeof liveEdited==='function') liveEdited();   /* a live share's too */
    if(pageChanged) applyPage();
    if(typeof applyPageBg==='function') applyPageBg();
    if(typeof cropAfterUndo==='function') cropAfterUndo();
    refresh();
    if(pageChanged){
      if(typeof syncTopBar==='function') syncTopBar();
      if(typeof applySideRibbon==='function') applySideRibbon();
    }
    /* the guide layer is not the annot layer: it hangs off the slide and
       caches the signature it last drew, so an undo across a guide edit
       has to ask it again or the restored model is invisible */
    if(typeof syncGuides==='function') syncGuides();
    /* the format bar follows the selection, cleared or surviving; the
       Objects pane reads the same state */
    if(typeof showFmt==='function') showFmt();
    if(typeof renderSelPane==='function') renderSelPane();
    /* a collection made by Make as collection comes and goes with the link
       to it */
    if(typeof cpsHistAfter==='function') cpsHistAfter();
    if(typeof lbFileMark==='function') lbFileMark();
    /* a linked note shows its current text, whatever step was gone back
       to */
    if(typeof jnLinksFollow==='function') jnLinksFollow();
    /* the Style system, when open, shows what has just come back */
    if(typeof dgHistSync==='function') dgHistSync();
    /* ...and so does All text */
    if(typeof atxHistSync==='function') atxHistSync();
    /* ...and the References pane, a source removed or added back */
    if(typeof citePaneSync==='function') citePaneSync();
    selSee();
  }
  /* What is selected comes into view, after an undo (which puts a thing back
     where it was) or when a logbook's picture went on to another page: on a
     zoomed slide, in a logbook or in the scroll view it may be off the part
     on screen. A board goes to it as to anything selected (sbSeeSel). */
  function selSee(){
    if(mode!=='edit'||typeof selAnnot!=='number') return;
    if(isStarboard()){sbSeenSel='';sbSeeSel();return;}
    function look(){
      if(mode!=='edit'||deckEl.hidden) return;
      var v=stage.getBoundingClientRect(),bs=selIdxs().map(function(i){
        return stage.querySelector('.annot-layer .an-item[data-idx="'+i+'"]');
      }).filter(function(e){
        return e&&e.getClientRects().length&&!e.classList.contains('lb-body');
      }).map(function(e){return e.getBoundingClientRect();});
      var to=offView(bs,v);
      if(!to) return;
      svIgnoreUntil=performance.now()+250;
      stage.scrollLeft+=to.x;stage.scrollTop+=to.y;
    }
    requestAnimationFrame(look);
    /* (a picture in line is placed a moment later, with its line) */
    if(isLogbook()) setTimeout(look,200);
  }
  /* how far to scroll the view `v` for the first of `bs` to stand in the
     middle of it, or null with one of them in view already */
  function offView(bs,v){
    function in1(a,z,lo,hi){
      return Math.min(z,hi)-Math.max(a,lo)>=Math.min(12,z-a);}
    if(!bs.length||bs.some(function(b){
      return in1(b.left,b.right,v.left,v.right)
        &&in1(b.top,b.bottom,v.top,v.bottom);})) return null;
    var b=bs[0];
    return {x:in1(b.left,b.right,v.left,v.right)?0
        :(b.left+b.right-v.left-v.right)/2,
      y:in1(b.top,b.bottom,v.top,v.bottom)?0
        :(b.top+b.bottom-v.top-v.bottom)/2};
  }
  /* File control, or a page of the project's own (an album, a picture), on
     screen: Undo is theirs (a move, a rename or a delete there, 57v
     folderUndos), never the file behind it, which may be another
     project's */
  function histOnFiles(){
    return typeof folderUndos!=='undefined'&&!deckEl.hidden
      &&!!(document.getElementById('deck-folder')
        ||document.getElementById('deck-pfile'));
  }
  function undo(){
    if(histOnFiles()){if(folderUndoNext(folderUndos)>=0) fdpUndo();return;}
    if(typeof seqHist==='function'&&seqHist(true)) return;
    /* read only here: a step back is an edit too */
    if(typeof roHere==='function'&&roHere()){roSay();return;}
    if(typeof nudgeSettle==='function') nudgeSettle();
    if(typeof jnSettle==='function') jnSettle();
    /* a deck's first step can be its creation from a collection */
    if(!undoStack.length){
      if(typeof cpsUnmake==='function') cpsUnmake();
      return;
    }
    toastAway();
    histCatch();
    var was=histSnap;
    redoStack.push(histSnap);histSnap=histWithOthers(undoStack.pop());
    /* stepping back over a whole-deck restore moves the head back; over
       an Update, the figures' old copies come back */
    var put=[];
    histHeadMarks.forEach(function(m){
      if(m.depth!==undoStack.length+1) return;
      if(m.emb){put.push(m.emb.was);histEmbPut(m.emb.was);}
      else histHeadTo(m.from);});
    updateUndoBtns();histRestore(histSnap);
    put.forEach(histEmbCut);
    presentRowsSync();
    if(histNoStep(was)&&undoStack.length) undo();
  }
  /* After a step in a live share: the deck as it is now is the step. True
     when it changed nothing (someone else has since changed or deleted what
     it held), and the next one is wanted. */
  function histNoStep(was){
    if(!histOthN) return false;
    histSnap=histState();
    return histSame(histSnap,was);
  }
  function redo(){
    if(histOnFiles()){if(folderUndoNext(folderRedos)>=0) fdpRedo();return;}
    if(typeof seqHist==='function'&&seqHist(false)) return;
    if(typeof roHere==='function'&&roHere()){roSay();return;}
    if(typeof nudgeSettle==='function') nudgeSettle();
    if(typeof jnSettle==='function') jnSettle();
    if(!redoStack.length) return;
    toastAway();
    histCatch();
    var was=histSnap;
    undoStack.push(histSnap);histSnap=histWithOthers(redoStack.pop());
    histHeadMarks.forEach(function(m){
      if(m.depth!==undoStack.length) return;
      if(m.emb) histEmbPut(m.emb.now); else histHeadTo(m.to);});
    updateUndoBtns();histRestore(histSnap);presentRowsSync();
    if(histNoStep(was)&&redoStack.length) redo();
  }
  function updateUndoBtns(){
    var u=$('#dc-undo'),r=$('#dc-redo');
    if(histOnFiles()){
      if(u) u.disabled=folderUndoNext(folderUndos)<0;
      if(r) r.disabled=folderUndoNext(folderRedos)<0;
      return;
    }
    /* (a note being written has steps of its own: 59b; so has a box being
       typed in: edHas) */
    var nt=typeof jnEdNow==='function'?jnEdNow():null,
      can=nt&&nt.__jnCan||function(){return false;};
    if(!nt&&typeof edHas==='function'&&edHas(true)!==null){
      if(u) u.disabled=!edHas(true);
      if(r) r.disabled=!edHas(false);
      return;
    }
    if(u) u.disabled=!undoStack.length&&!can(true)
      &&!(typeof seqOn==='function'&&seqOn())
      &&!(typeof cpsCanUnmake==='function'&&cpsCanUnmake());
    if(r) r.disabled=!redoStack.length&&!can(false);
  }

  /* ---------- DOM cloning from the cards already on the page ---------- */
  /* Remembers the card found for each figure thumbnail, to avoid a
     selector match over the whole notebook on every ask. An answer is
     trusted only while the same shell element is still in the document
     wearing that anchor, and nothing was remounted, closed or re-copied
     (dropFrameCache empties the memo; it is declared beside
     frameNodeCache). Misses are not remembered, since a card may be
     inserted without a remount. */
  /* The tab a notebook's figures are read from. A notebook open in more
     than one tab is read from the tab holding its newest version (app.js
     nbNewestOf), by every consumer: frame cards, the badge, Source
     freshness, taking the notebook's version, live links, and Update
     (which holds its choice for the run: updFrom). The slides' refs keep
     the notebook's own key: a second key such as "sea_ice-2" is only this
     session's name for the second tab and would not resolve when the
     notebook next opens as "sea_ice". The desktop app answers every
     notebook with its own tab. (typeof: a test lifts cardEl alone.) */
  function nbTabOf(stem){
    if(!stem) return stem;
    if(typeof updFrom!=='undefined'&&updFrom[stem]) return updFrom[stem];
    /* a choice whose read failed, until it is read */
    var h=(typeof updHeld!=='undefined')&&updHeld[stem];
    if(h&&APP.shells[h.to]&&typeof updUnread!=='undefined'&&updUnread[h.to])
      return h.to;
    var w=(typeof APP!=='undefined'&&APP&&typeof APP.nbNewest==='function')
      ?APP.nbNewest(stem):null;
    return (w&&w.stem&&w.stem!==stem&&APP.shells[w.stem])?w.stem:stem;
  }
  /* The file a closed tab's key came from. A figure placed from a second
     tab of a notebook names that tab's key ("sea_ice-2", which Python
     gives only while "sea_ice" is taken), but the next session opens the
     notebook as "sea_ice". The figure keeps the file it was placed from
     (a.nbfile, noteSource; a link's nbpath), and a key no open tab has is
     answered through an open tab holding that file (app.js nbTabsOf,
     through APP.nbNewest). The key itself is not rewritten: one ref has
     one kept copy. The map is built from the slides and rebuilt after any
     edit (filmGen) or another presentation. */
  /* And which notebook the slides' figures of each key came from: its
     title where the figure kept one (a.nbtitle, noteSource) and the cells
     the figures name (`seen`, nbSlidesPrint). A key whose tab now holds
     another notebook with the same file name (app.js nbLink's sh.notOf) is
     answered by the tab whose title and cells agree */
  var nbFileMemo=null;
  function nbFileHint(stem){
    if(!stem||!pres) return '';
    if(!nbFileMemo||nbFileMemo.pres!==pres||nbFileMemo.gen!==filmGen){
      var map={},seen={};
      var add=function(ref,h){
        var pr=ref&&h&&splitRef(String(ref)),s=pr&&pr[0];
        if(!s) return;
        var w=seen[s]||(seen[s]={title:'',anchors:[]});
        if(pr[1]!=null&&w.anchors.indexOf(String(pr[1]))<0)
          w.anchors.push(String(pr[1]));
        if(!w.title&&h.nbtitle) w.title=String(h.nbtitle);
        if(map[s]) return;
        var f=h.nbfile||h.nbpath||'';
        if(f) map[s]=String(f);
      };
      (pres.slides||[]).forEach(function(sl){
        ((sl&&sl.annots)||[]).forEach(function(a){
          if(!a) return;
          if(a.k==='flip'&&Array.isArray(a.frames))
            a.frames.forEach(function(f){add(f&&f.ref,f);});
          else if((a.k==='cell'||a.k==='chart')&&a.ref) add(a.ref,a);
        });
      });
      nbFileMemo={pres:pres,gen:filmGen,map:map,seen:seen};
    }
    return nbFileMemo.map[stem]||'';
  }
  /* the title and cells of the notebook the slides' figures of `stem`
     came from (nbFileHint's `seen`); null when the slides name none */
  function nbSlidesPrint(stem){
    nbFileHint(stem);
    return (nbFileMemo&&nbFileMemo.seen&&nbFileMemo.seen[stem])||null;
  }
  if(typeof APP!=='undefined'&&APP) APP.nbFileHint=nbFileHint;
  if(typeof APP!=='undefined'&&APP) APP.nbSlidesPrint=nbSlidesPrint;
  function cardEl(ref){
    var it=resolveRef(ref),nb,anchor;
    if(it){nb=it.nb;anchor=String(it.anchor);}
    else{
      /* no item and no kept copy: only a notebook's other tab can
         answer (the tab the slides name is closed) */
      var pr=splitRef(String(ref||''));
      if(!pr[0]||pr[1]==null) return null;
      nb=pr[0];anchor=String(pr[1]);
    }
    var tab=(typeof nbTabOf==='function')?nbTabOf(nb):nb;
    if(!it&&tab===nb) return null;
    nb=tab;
    var sh=APP.shells[nb]; if(!sh) return null;
    var k=nb+'::'+anchor,m=cardElMemo.get(k);
    if(m&&m.sh===sh.el&&m.el.isConnected
       &&m.el.getAttribute('data-anchor')===anchor) return m.el;
    var el=sh.el.querySelector(
      '.card[data-anchor="'+anchor.replace(/"/g,'\\"')+'"]');
    if(el) cardElMemo.set(k,{sh:sh.el,el:el}); else cardElMemo.delete(k);
    return el;
  }
  function stripIds(node){
    if(node.removeAttribute) node.removeAttribute('id');
    /* (not in a drawing, which uses its own parts by their names: without
       them its letters, its points and what cuts a line off at the axes
       are gone once the notebook is shut) */
    $$('[id]',node).forEach(function(n){
      if(!n.closest('svg')) n.removeAttribute('id');});
    /* a figure the notebook draws smaller (View > Images) goes onto a
       slide, into a kept copy, at its full saved size */
    if(APP.jvqOriginals) APP.jvqOriginals(node);
    return node;
  }
  /* per-frame figure history: every successful live clone is remembered;
     on a notebook reload those become the "previous figure" a frame can
     revert to (session-only — snapshots never enter the saved deck) */
  var frameSnaps={},frameSnapsPrev={};
  var frozenFrames=new WeakMap();   /* annot -> snapshot html it shows */
  /* ---- Frame render caches ----
     renderAnnots would otherwise re-run cloneBody per cell frame per layer
     rebuild: a full cloneNode(true) of a card body that may carry multi-MB
     base64 figures, several stripping passes and an outerHTML
     serialisation. The prepared node is cached and re-cloned on use.
     frameNodeCache: normRef+'::'+requestedPart -> ready-to-insert node.
     A stale frame is a wrong frame, so every event that can change a
     card's rendered body drops the affected entries with dropFrameCache():
       1. the 'sem:shell' handler (a notebook opened or reloaded), per stem;
       2. the 'sem:shellclosed' handler, per stem (frames fall back to the
          deck's embedded copy);
       3. embStore(), per ref (a new embedded copy must show);
       4. setRefLive, and an undo that makes or cuts a live link
          (liveMoved), per ref.
     Not invalidation points:
       - document filter changes (Plots/Code/Outputs menus): cloneBody
         normalises them away, so the clone is filter-invariant;
       - the notebook-side figpager's current page: view state, not content;
       - freeze/unfreeze ("Previous figure"): it switches builders
         (framePartFromSnap vs framePart), with no shared entries;
       - version locks: verNodeCache is keyed by the immutable per-commit
         card object, and locking picks a different code path.
     snapNodeCache is keyed by the snapshot HTML string itself, so it
     cannot go stale. */
  /* the three cache stores are declared far above, beside EMBED: embStore
     -> dropFrameCache reads frameNodeCache, and normPres runs embStore at
     eval time through the projectPres initialiser, so a declaration here
     would come too late when a saved deck arrives carrying inline emb. */
  /* The refs whose live link a step made or cut: their frames and thumbnails
     are drawn again, from the notebook or from the kept copy. Pure. */
  function liveMoved(was,now){
    was=was||{};now=now||{};
    return Object.keys(Object.assign({},was,now)).filter(function(k){
      return !was[k]!==!now[k];});
  }
  /* drop cached frame nodes for one notebook stem, one full ref, or all
     (both key shapes are prefixes of 'stem::anchor::part') */
  function dropFrameCache(stemOrRef){
    /* a frame may draw differently from now on: the frames of this
       notebook, or of this card, or (null) of every one */
    deckViewChanged(stemOrRef);
    cardElMemo.clear();  /* and a card may stand elsewhere: see its
                            declaration beside frameNodeCache */
    if(stemOrRef==null){frameNodeCache={};embLooked={};return;}
    var pfx=stemOrRef+'::';
    [frameNodeCache,embLooked].forEach(function(l){
      Object.keys(l).forEach(function(k){
        if(k.indexOf(pfx)===0) delete l[k];});});
  }
  /* A figure is a kept copy unless a live link is asked for. cloneBody
     reads the deck's own copy first and the open card only as a fallback,
     so re-running a notebook does not rewrite finished slides. The
     notebook is what you go back to deliberately, through Refresh.

     Liveness is per ref rather than per box: two frames showing the same
     cell cannot sensibly disagree about whether it is live, and the
     refresh, the provenance and the git pin are all keyed by ref. */
  function refIsLive(ref){
    if(!ref||!pres||!pres.live) return false;
    if(pres.live[ref]) return true;
    var n=normRef(ref);
    return !!(n&&pres.live[n]);
  }
  function setRefLive(ref,on){
    if(!ref||!pres) return;
    if(!pres.live) pres.live={};
    var k=normRef(ref)||ref;
    if(on) pres.live[k]=1; else {delete pres.live[k];delete pres.live[ref];}
    /* invalidation point 4: the frame is cached by ref, and which SOURCE
       it was built from is exactly what just changed */
    dropFrameCache(k);
    if(k!==ref) dropFrameCache(ref);
  }
  /* A live link cut: from now on the figure is a kept copy, of what it
     shows (refUnlink) or of `e`, and this file's own where others keep
     another (embNameFor) */
  function refUnlink(ref){refKeep(ref,embTaken(ref));}
  function refKeep(ref,e){
    var at=normRef(ref)||ref;
    setRefLive(ref,0);
    var n=e?embKept(at,e):at;
    if(n!==at) refsAs(pres,function(r){return r===ref||r===at?n:null;});
  }
  /* A live link is its file's, so what goes to another file has a kept
     copy of what it showed instead: the ref of each live link on these
     `slides` of presentation `p`, with the name of that copy; or null */
  function liveNames(p,slides){
    var out=null;
    if(!p||!p.live) return out;
    withDeck(p,function(){
      embRefsOf({slides:slides}).forEach(function(r){
        var e=!(out&&out[r])&&refIsLive(r)&&embTaken(r);
        if(e) (out=out||{})[r]=embKept(normRef(r)||r,e);
      });
    });
    return out;
  }
  /* ...and copies of those slides, by those names */
  function liveLeft(slides,names){
    if(names) refsAs({slides:slides},function(r){return names[r];});
  }
  /* A figure as a save writes it: the copy it is drawn from or, for a live
     link and a figure with no copy yet, the notebook's card. */
  function embTaken(ref){
    var it=resolveRef(ref),e;
    if(it&&!it.emb){
      var b=cloneBody(ref); if(!b) return null;
      e={title:it.title||'',kind:it.kind||'',html:b.outerHTML};
      /* html comes from cloneBody (the kept copy), so the code must come
         from the same preference. Otherwise a save advances half the
         snapshot, and embStore's guard, which compares only html, records
         no way back. */
      var cc=it.hasCode?frameCode(ref):null;
      if(cc) e.code=cc.outerHTML;
      return e;
    }
    var had=embFor(ref); if(!had) return null;
    e={title:had.title,kind:had.kind,html:had.html};
    if(had.code) e.code=had.code;
    return e;
  }
  /* `fromLive` asks the notebook, not the frame. The staleness comparison,
     the capture it feeds, and a chart re-reading its table need that and
     only that: answered with the kept copy, nothing would ever be stale
     and "Update figures" would report every figure as matching. */
  function cloneBody(ref,fromLive){
    /* the deck's own copy, already filter-stripped at capture time */
    if(!fromLive&&!refIsLive(ref)){
      var kept=embBody(ref);
      if(kept) return stripIds(kept.cloneNode(true));
    }
    var c=cardEl(ref);
    if(!c){
      /* no live card either: the copy embedded in the deck is all there
         is, and for a live link that is still better than a blank */
      var eb=embBody(ref);
      return eb?stripIds(eb.cloneNode(true)):null;
    }
    /* the notebook typesets its maths as it is read, so a card nobody
       has scrolled to may still hold raw TeX: set it now, before it is
       cloned onto a slide, kept, compared or measured -- the same card
       every one of those always saw once the page had loaded */
    if(window.jvMath) window.jvMath.settle(c);
    var b=$('.cardbody',c); if(!b) return null;
    b=stripIds(b.cloneNode(true));
    /* the DOCUMENT's filter state (hidden plot types, folded/hidden parts)
       must not ride into slides — a placed frame shows its part in full */
    $$('.pt-off,.pt-fold,.ot-off,.ot-fold,.part-off,.part-fold,.code-off',b)
      .forEach(function(n){
        ['pt-off','pt-fold','pt-open','ot-off','ot-fold','ot-open',
         'part-off','part-fold','part-open','code-off']
          .forEach(function(cl){n.classList.remove(cl);});
      });
    /* per-output fold stubs are filter chrome, not content */
    $$('.ot-stub',b).forEach(function(n){n.remove();});
    $$('.figpager-nav',b).forEach(function(n){n.style.display='';});
    /* MathJax's menu numbers each equation in the order this page set
       it -- the reading order, now -- so a kept copy taken from the same
       card read differently came out different bytes on every save. The
       number is the page menu's bookkeeping, not the figure (sameCardHtml) */
    $$('mjx-container[ctxtmenu_counter]',b).forEach(function(n){
      n.removeAttribute('ctxtmenu_counter');});
    /* Only a live clone is a "previous figure". liveCardHtml passes
       fromLive=1 to answer the staleness question, and that must not take
       a snapshot: the probe is not a render and must not leave a trail, or
       Previous figure would show a picture the slide never showed. */
    if(!fromLive&&resolveRef(ref)) frameSnaps[normRef(ref)]=b.outerHTML;
    return b;
  }
  /* The code facet prefers the deck's kept copy, as the figure does, so
     re-running or closing the notebook does not rewrite finished slides.
     The preference lives here and not in cloneCode because cloneCode has
     five callers, and two of them (openVFull and the review step box)
     show a notebook cell's code rather than a deck frame. */
  function frameCode(ref){
    if(!refIsLive(ref)){
      var e=embFor(ref);
      if(e&&e.code){
        var n=keptNode(e.code);
        if(n) return stripIds(n);
      }
    }
    return cloneCode(ref);
  }
  function cloneCode(ref){
    var c=cardEl(ref);
    if(!c){
      var e=embFor(ref);
      if(!e||!e.code) return null;
      var n=keptNode(e.code);
      return n?stripIds(n):null;
    }
    var inner=$('.codeinner',c); if(!inner) return null;
    return stripIds(inner.cloneNode(true));
  }
  /* a cell can contribute several things to a slide: its CODE, its
     FIGURE(s) and its printed output. A frame shows one 'part'. */
  function cellFacets(ref){
    /* Ask the body the frame will actually render. Reading the live card
       while cloneBody renders the kept copy could make the frame choose
       part 'figure' from a snapshot that has no figure in it. */
    var kept=refIsLive(ref)?null:embBody(ref);
    var card=kept?null:cardEl(ref);
    var it=resolveRef(ref);
    var f={code:!!(it&&it.hasCode),figure:false,output:false};
    var body=null;
    if(card){
      if(!f.code&&card.querySelector('.codeinner')) f.code=true;
      body=$('.cardbody',card);
    } else {
      body=kept||embBody(ref);   /* the deck's own copy is a cardbody too */
    }
    if(body){
      /* live embeds (plotly/bokeh/vega/folium) are figures too */
      f.figure=!!body.querySelector('.figframe,.figpager,.plotframe');
      f.output=!!body.querySelector(
        'pre.result,pre.stream,.rich:not(.plotframe),.jv-xr,.note')
        ||(!f.figure&&!!(body.textContent||'').trim());
    }
    return f;
  }
  function autoPart(f){
    return f.figure?'figure':(f.output?'output':(f.code?'code':'body'));
  }
  function hasFacet(f,part){
    return (part==='code'&&f.code)||(part==='figure'&&f.figure)
      ||(part==='output'&&f.output);
  }
  function partOf(a){
    var f=cellFacets(a.ref);
    /* honor the chosen part only if the cell still has it (a refresh may
       have removed the figure/output) — else fall back to auto */
    if(a.part&&a.part!=='auto'&&hasFacet(f,a.part)) return a.part;
    return autoPart(f);
  }
  function applyPartFilter(b,part){
    if(part==='figure'){
      /* the figure part is just the figure — drop outputs and any markdown
         note / caption that rides along in the card body (a .plotframe is
         a live figure, e.g. bokeh/vega/folium — keep it) */
      $$('.cb-out,.jv-xr,pre.result,pre.stream,.rich:not(.plotframe),'
        +'.note,.note-src,.htmltoggle,.caption',b)
        .forEach(function(n){if(n.parentNode) n.parentNode.removeChild(n);});
    } else if(part==='output'){
      $$('.cb-fig,.figframe,.figpager,.plotframe',b).forEach(function(n){
        if(n.parentNode) n.parentNode.removeChild(n);});
    }
    return b;
  }
  function framePart(ref,part){
    /* cached per (ref, requested part): cloneBody — and its frameSnaps
       outerHTML snapshot — now runs only when the cache was dropped,
       i.e. on first sight or after the source card actually changed.
       See the invalidation list on frameNodeCache above. */
    /* by where its copy is kept: a bare ref with a copy of its own is not
       drawn as the notebook's card. A live link is one file's: its frame is
       not the one another file draws from the kept copy */
    var live=refIsLive(ref);
    var key=((live?normRef(ref):embAt(ref))||String(ref||''))+'::'
      +(part||'auto')+(live?'::live':'');
    var hit=frameNodeCache[key];
    if(hit) return hit.cloneNode(true);
    var f=cellFacets(ref);
    if(!part||part==='auto'||!hasFacet(f,part)) part=autoPart(f);
    var b;
    if(part==='code') b=frameCode(ref)||cloneBody(ref);
    else {
      b=cloneBody(ref);
      /* a figure/output frame whose kept body is null falls through to
         the code, and that fallback must obey the same preference */
      b=b?applyPartFilter(b,part):frameCode(ref);
    }
    /* a Plotly figure its notebook has not drawn yet is asked for again
       next time, and is drawn by then */
    if(b&&plotFit(b)&&!$$('.plotly-embed[data-plotly]',b).some(function(d){
      return !d.firstElementChild;})) frameNodeCache[key]=b.cloneNode(true);
    return b;
  }
  /* Makes a Plotly figure scale to its frame instead of being cut off.
     Every layer of the drawing is given a viewBox and the box holding them
     keeps its shape. The kept copy is left untouched, because Update
     compares it with the notebook's. */
  function plotFit(b){
    $$('.plotly-embed[data-plotly]',b).forEach(function(d){
      var box=d.querySelector('.svg-container'),
        ms=box?$$('svg.main-svg',box):[],
        w=ms.length?+ms[0].getAttribute('width'):0,
        h=ms.length?+ms[0].getAttribute('height'):0;
      if(!(w>0)||!(h>0)) return;
      ms.forEach(function(m){
        m.setAttribute('viewBox','0 0 '+(+m.getAttribute('width')||w)+' '
          +(+m.getAttribute('height')||h));
        m.style.width='100%';m.style.height='100%';
      });
      box.style.width='100%';box.style.height='auto';
      box.style.aspectRatio=w+' / '+h;
      d.classList.add('plot-fit');
      d.style.width=d.style.height='';
      d.setAttribute('data-pw',w);d.setAttribute('data-ph',h);
    });
    return b;
  }
  /* ---- figure locks: a frame pinned to a git commit renders that
     commit's card (fetched once, cached) — refresh never touches it, and
     the source notebook doesn't even have to be open ---- */
  var verCards={},verMeta={},verPending={};
  /* the web build reads the versions of a notebook opened from GitHub from
     GitHub (app.js ghVersionCards); every other address still needs the
     app's git */
  function verGh(path){
    return APP.mode==='web'&&/^https?:/i.test(String(path||''))
      &&!!(APP.ghFromUrl&&APP.ghFromUrl(path));
  }
  function lockParts(a){
    var r=normRef(a.ref)||String(a.ref||'');
    var pr=splitRef(r);
    if(!pr[0]) return null;
    var path=nbPathFor(pr[0]);
    if(!path||(/^https?:/i.test(path)&&!verGh(path))) return null;
    return {stem:pr[0],anchor:pr[1],path:path,
      key:path+'@'+a.lockver.commit+'::'+pr[1],
      pkey:path+'@'+a.lockver.commit};
  }
  function fetchVerCards(path,commit,anchors){
    var pkey=path+'@'+commit;
    var pend=verPending[pkey]=verPending[pkey]||{};
    anchors=anchors.filter(function(an){
      return verCards[pkey+'::'+an]===undefined&&!pend[an];});
    if(!anchors.length) return Promise.resolve();
    anchors.forEach(function(an){pend[an]=1;});
    return (verGh(path)?APP.ghVersionCards(path,commit,anchors)
      :APP.api('/api/versioncards',
        {path:path,commit:commit,anchors:anchors}))
    .then(function(j){
      verMeta[pkey]={msg:j.msg||'',date:j.date||''};
      anchors.forEach(function(an){
        verCards[pkey+'::'+an]=(j.cards||{})[an]||null;
        delete pend[an];
      });
      deckViewChanged();   /* a locked frame can be drawn now */
      var l=stage.querySelector('.annot-layer');
      var s=pres.slides[cur];
      if(l&&s&&!deckEl.hidden){renderAnnots(l,s);paintSel(l);}
    }).catch(function(){
      anchors.forEach(function(an){
        verCards[pkey+'::'+an]=null;delete pend[an];});
    });
  }
  /* undefined = loading, null = unavailable, object = the card.
     Asked once per locked frame while a slide renders, so the misses of
     one render are collected and fetched together afterwards: one request
     per notebook version, not one per frame, since each request costs
     several git processes on the server. */
  var verAsk={};
  function verCardFor(a){
    if(!(a.lockver&&a.lockver.commit)) return null;
    var lp=lockParts(a); if(!lp) return null;
    if(APP.mode!=='app'&&!verGh(lp.path)) return null;
    var hit=verCards[lp.key];
    if(hit!==undefined) return hit;
    var q=verAsk[lp.pkey];
    if(!q){
      q=verAsk[lp.pkey]={path:lp.path,commit:a.lockver.commit,anchors:[]};
      Promise.resolve().then(function(){
        delete verAsk[lp.pkey];
        fetchVerCards(q.path,q.commit,q.anchors);
      });
    }
    if(q.anchors.indexOf(lp.anchor)<0) q.anchors.push(lp.anchor);
    return undefined;
  }
  /* resolve the part and filter a snapshot BODY node (snapshots hold no
     code part) — shared by the string and version-card paths */
  function snapPart(b,part){
    var hasFig=!!b.querySelector('.figframe,.figpager,.plotframe');
    if(!part||part==='auto'||part==='code')
      part=hasFig?'figure':'output';
    return applyPartFilter(b,part);
  }
  function frameFromVerCard(card,part){
    /* parsed once per card object (verCards entries are immutable) and
       cached per part, rather than re-parsed per frame per render */
    var byPart=verNodeCache.get(card);
    if(!byPart){byPart={};verNodeCache.set(card,byPart);}
    var pk=part||'auto';
    if(pk in byPart)
      return byPart[pk]?byPart[pk].cloneNode(true):null;
    var b=keptBody(card.html).querySelector('.cardbody');
    var out=b?snapPart(stripIds(b),part):null;
    if(out) plotFit(out);
    byPart[pk]=out?out.cloneNode(true):null;
    return out;
  }
  function lockChip(c,a,ok){
    c.classList.add('an-locked-ver');
    var lp=lockParts(a);
    var meta=(lp&&verMeta[lp.pkey])||{};
    var msg=a.lockver.msg||meta.msg||'';
    var date=a.lockver.date||meta.date||'';
    /* shown in Object info (objLockWords), never on the frame */
    c.classList.toggle('an-lock-miss',!ok);
    c.setAttribute('data-lockwords',(ok?'Locked to commit ':'Locked to commit '
      +'(not found, showing the live figure) ')
      +String(a.lockver.commit).slice(0,10)+(msg?' “'+msg+'”':'')
      +(date?', '+date:''));
  }
  /* render a frame from a remembered body (the pre-refresh figure). Parsed
     once per (html, part) and re-cloned; keyed by the string itself, so the
     cache is content-addressed and cannot go stale. */
  function framePartFromSnap(html,part){
    var byPart=snapNodeCache.get(html);
    if(!byPart){byPart={};snapNodeCache.set(html,byPart);}
    var pk=part||'auto';
    if(pk in byPart)
      return byPart[pk]?byPart[pk].cloneNode(true):null;
    var b=keptNode(html);
    b=b?snapPart(b,part):null;
    if(b) plotFit(b);
    byPart[pk]=b?b.cloneNode(true):null;
    return b;
  }
  function facetList(ref){
    var f=cellFacets(ref),out=[];
    if(f.figure) out.push('figure');
    if(f.output) out.push('output');
    if(f.code) out.push('code');
    return out;
  }
  /* split a frame into two adjacent frames — one per part (e.g. the
     figure beside its code), each labelled */
  function splitFrame(ai){
    var s=pres.slides[cur]; if(!s) return;
    var a=(s.annots||[])[ai]; if(!a||a.k!=='cell'||!a.ref) return;
    var facs=facetList(a.ref); if(facs.length<2) return;
    var cur0=partOf(a);
    var other=facs.filter(function(x){return x!==cur0;})[0];
    a.part=cur0;
    var w=a.w||46,h=a.h||56,x=a.x||6,y=a.y||6;
    /* split within the frame's own bounds so the two never overflow or
       overlap: side by side if wide enough, otherwise stacked */
    var half=(w-2)/2;
    if(half>=16){
      a.w=half;
      s.annots.push({k:'cell',ref:a.ref,part:other,
        x:x+half+2,y:y,w:w-half-2,h:h});
    } else {
      var hh=Math.max(16,(h-2)/2);
      a.h=hh;
      s.annots.push({k:'cell',ref:a.ref,part:other,
        x:x,y:y+hh+2,w:w,h:h-hh-2>=16?h-hh-2:hh});
    }
    markDirty();refresh();
  }
  /* the code/figure/output picker shown on a filled frame (+ split) */
  function buildPartChooser(s,ai){
    var a=(s.annots||[])[ai]; if(!a||!a.ref) return null;
    var facs=facetList(a.ref); if(facs.length<2) return null;
    var curp=partOf(a);
    var box=document.createElement('div');box.className='cellparts';
    /* let draw tools (edit mode) still start a shape over the button;
       in the builder (create) or select tool the button always acts */
    function guardDown(e){if(mode!=='edit'||tool==='select') e.stopPropagation();}
    function armed(){return mode!=='edit'||tool==='select';}
    /* words and icons, like every other button */
    var PART_IC={figure:'plots',code:'code',output:'output'};
    facs.forEach(function(fp){
      var b=document.createElement('button');
      b.className='cellpartbtn'+(fp===curp?' on':'');
      b.innerHTML=(PART_IC[fp]?bic(PART_IC[fp])+' ':'')
        +esc(fp.charAt(0).toUpperCase()+fp.slice(1));
      b.title='Show the '+fp+' in this frame';
      b.addEventListener('mousedown',guardDown);
      b.addEventListener('click',function(e){
        if(!armed()) return;
        e.stopPropagation();
        if(partOf(a)===fp&&a.part) return;
        a.part=fp;markDirty();refresh();});
      box.appendChild(b);
    });
    var sp=document.createElement('button');
    sp.className='cellpartbtn split';sp.innerHTML=bic('outline')+' Split in two';
    sp.title='Put each half in a frame of its own';
    sp.addEventListener('mousedown',guardDown);
    sp.addEventListener('click',function(e){
      if(!armed()) return;
      e.stopPropagation();splitFrame(ai);});
    box.appendChild(sp);
    return box;
  }
  /* through the page's one typesetter (app.js jvMath): synchronous
     whenever MathJax is there -- callers re-fit and measure right after
     -- loaded on first need, a no-op when nothing reads as TeX, and
     serialised with every other MathJax call on the page */
  function typeset(el){
    if(window.jvMath) return window.jvMath.typeset(el);
    if(window.MathJax&&MathJax.typesetPromise)
      return MathJax.typesetPromise([el]).catch(function(){});
  }
  /* MathJax there -- loading it if this page has not needed it yet --
     then ok(); no() when it cannot be had (offline, a blocked CDN) */
  function mathsThen(ok,no){
    var M=window.jvMath;
    (M?M.ensure():Promise.resolve()).then(function(){
      if(window.MathJax&&MathJax.typesetPromise) ok(); else no();
    },no);
  }
  /* A <style>'s rules, as text. MathJax adds most of its glyph rules
     through the CSSOM (insertRule), which textContent never shows, so
     copies of the page's CSS (the HTML export, the presenter window) read
     its sheet rule by rule. */
  function styleText(st){
    /* a sheet written rule by rule with no text of its own (Plotly's,
       without which a figure's layers stack on one another) */
    if(st&&st.sheet&&(st.id==='MJX-CHTML-styles'
       ||!String(st.textContent||'').trim())){
      try{
        return [].map.call(st.sheet.cssRules,function(r){
          return r.cssText;}).join('\n');
      }catch(e){}
    }
    return st.textContent;
  }
  /* the same figure, whatever MathJax did to it: its markup records the
     ORDER this page typeset equations in (ctxtmenu_counter) and the font
     scale it measured at that moment, neither of which is the figure.
     The page typesets as it is read now, so that order follows your
     scrolling -- and a kept copy must not read as "out of date" for it */
  function sameCardHtml(a,b){
    if(a===b) return true;
    a=String(a||'');b=String(b||'');
    /* nor whether the page has measured a note for its Show more yet
       (data-mdclamp, .mdclamp, .mdopen on the body): a notebook re-read
       under the slide editor is not on screen to be measured, and its
       unchanged notes would be offered as figure updates */
    var unclamp=function(h){
      return h.replace(/^<div\b[^>]*>/,function(t){
        return t.replace(/\sdata-mdclamp="[^"]*"/,'')
          .replace(/\s(?:mdclamp|mdopen)(?=[\s"])/g,'');
      })
      /* nor the number of the notebook's cell, which one more cell above
         changes, nor the buttons over the figure */
        .replace(/(<[a-z][^<>]*)\sdata-jvout="[^"]*"/g,'$1')
        /* nor the name an output's own stylesheet knows it by */
        .replace(/\sdata-jvcss="\w+"|\[data-jvcss="\w+"\] /g,'')
        .replace(/<div class="figzoom"[^]*?<\/div>/g,'');
    };
    function same(){
      if(a===b) return true;
      if(a.indexOf('<mjx-container')<0||b.indexOf('<mjx-container')<0)
        return false;
      return mjxNeutral(a)===mjxNeutral(b);
    }
    a=unclamp(a);b=unclamp(b);
    if(same()) return true;
    /* nor what a kept copy is shown without: a save writes the copy as it
       is shown, and the notebook's card has its scripts */
    if(typeof DOMParser!=='function') return false;
    a=keptText(a);b=keptText(b);
    if(same()) return true;
    if(a.indexOf('<svg')<0&&b.indexOf('<svg')<0) return false;
    a=drawnOut(a);b=drawnOut(b);
    return same();
  }
  /* ...nor how a drawing is held: in the page or in a picture of its own,
     with the names of its parts or without them. A Plotly figure is its
     numbers: each page that draws it names the parts anew. */
  function drawnOut(h){
    var n=keptNode(h); if(!n) return h;
    $$('.plotly-embed[data-plotly]',n).forEach(function(d){
      d.textContent='';
      ['class','style'].forEach(function(k){d.removeAttribute(k);});});
    $$('.figframe',n).forEach(function(f){
      var sv=figSvg(f);
      if(sv){f.textContent='';f.appendChild(sv);}
    });
    $$('svg[id],svg [id]',n).forEach(function(s){s.removeAttribute('id');});
    return n.outerHTML;
  }
  function mjxNeutral(h){
    return h.replace(/<mjx-container\b[^>]*>/g,function(t){
      return t.replace(/\sctxtmenu_counter="\d+"/,'')
        .replace(/font-size:\s*[\d.]+%;?\s*/,'');
    });
  }
  /* fn calls MathJax itself: run once it is there, never overlapping the
     page's own typesetting. Rejects when there is no MathJax to be had. */
  function mathsRun(fn){
    var M=window.jvMath;
    if(M) return M.run(fn);
    if(window.MathJax&&MathJax.typesetPromise)
      return Promise.resolve().then(fn);
    return Promise.reject(new Error('No maths renderer'));
  }
  function multiNb(){return APP.order.length>1;}
  function nbChip(cls,stem){
    var c=document.createElement('span');c.className=cls;
    c.textContent=stem;return c;
  }
  /* ---------- view mode: slide rendering + vertical code trail ------
     Horizontal = the story; vertical = how each slide was made. Every
     framed card contributes its full upstream chain (open data ->
     transforms -> plot), deduped, in execution order — one cell per
     screen below the slide. */
  var vGroups=[];
  var traceSel=0;          /* which plot's trace shows (thumbnail pick) */
  var traceView='cells';   /* 'cells' list or 'tree' (docs tree, reused) */
  var TRACE_COLORS=['#39a9c0','#ff6b57','#f0a848','#46a892',
    '#c98fd0','#5b8dd6'];
  /* a hidden step is a cell, whichever version of it a slide shows */
  function hiddenSet(s){
    var h={};
    (s&&s.hidden||[]).forEach(function(r){h[refCell(r)]=1;});
    return h;
  }
  function toggleHidden(s,ns){
    if(!s) return;
    s.hidden=s.hidden||[];
    var i=s.hidden.map(refCell).indexOf(refCell(ns));
    if(i>=0) s.hidden.splice(i,1); else s.hidden.push(ns);
    markDirty();
  }
  /* ---- reusable code trace used by the presentation's slide code-trail
     (the docs "Plot trace" instead opens a tab of cloned docs cards) ----
     spec = { groups:[{it,steps,color}], list:()=>[ns hidden],
              toggle:(ns)=>void (persist), showHiddenRef:{v:bool} } */
  function renderTrace(spec){
    spec.showHiddenRef=spec.showHiddenRef||{v:false};
    function rebuild(oldNode){
      var fresh=traceNode(spec,rebuild);
      if(oldNode&&oldNode.parentNode)
        oldNode.parentNode.replaceChild(fresh,oldNode);
      return fresh;
    }
    return rebuild(null);
  }
  /* the presentation wrapper: groups come from the slide's framed plots */
  function buildTrace(s){
    return renderTrace({
      groups:vGroups,
      list:function(){return (s&&s.hidden)||[];},
      toggle:function(ns){toggleHidden(s,ns);}
    });
  }
  /* one lineage group for a SINGLE plot/item (the docs popup) */
  function lineageForItem(ns){
    var it=nbItem(ns); if(!it) return null;
    var steps=[],seen={};
    (it.chain||[]).forEach(function(anchor){
      var up=ITEMS[nsKey(it.nb,anchor)];
      /* markdown notes that name a lineage variable ride along in the trace */
      if(up&&(up.hasCode||up.kind==='note')&&!seen[up.ns]){
        seen[up.ns]=1;steps.push(up);}
    });
    if(it.hasCode&&!seen[it.ns]) steps.push(it);
    return {it:it,steps:steps,color:TRACE_COLORS[0]};
  }
  /* ---- per-plot dependency graph (the docs popup) ---- */
  /* the code-kind palette: app.js owns the table (window.SemView.kindFill
     — app.js is spliced before this file in page.html). The literal here
     is only the fallback for a page carrying the deck without app.js. */
  var NODE_FILL=(window.SemView&&window.SemView.kindFill)
    ||{figure:'#39a9c0',diagnostic:'#39a9c0',dataset:'#4d90c0',
    transform:'#5b7589',metric:'#46a892',note:'#cf9a4e',text:'#8ba0b2',
    imports:'#a3855c','function':'#46a892',data:'#4d90c0',constant:'#9a7cc0',
    settings:'#5b7589',plotting:'#39a9c0',print:'#cf9a4e',code:'#8ba0b2'};
  function nodeColor(st){
    if(st.kind==='figure'||st.kind==='diagnostic') return NODE_FILL.figure;
    if(st.kind==='note') return NODE_FILL.note;
    var cks=st.codeKinds||[st.codeKind||'code'];
    return NODE_FILL[cks[0]]||NODE_FILL[st.kind]||'#8ba0b2';
  }
  var SVGNS='http://www.w3.org/2000/svg';
  /* ---- shapes for the "+ Shapes" tool. Geometric ones are SVG <path>s in a
     0..100 box (stretched to the frame, non-scaling stroke); !/? are glyphs.
     'rect' + 'ellipse' stay CSS-drawn (see the an-rect renderer). ---- */
  var SHAPE_PATHS={
    triangle:'M50 6 L95 92 L5 92 Z',
    diamond:'M50 4 L96 50 L50 96 L4 50 Z',
    pentagon:'M50 5 L95 39 L77 93 L23 93 L5 39 Z',
    hexagon:'M27 6 H73 L97 50 L73 94 H27 L3 50 Z',
    star:'M50 3 L61 37 H97 L68 59 L79 95 L50 73 L21 95 L32 59 L3 37 H39 Z',
    cross:'M37 5 H63 V37 H95 V63 H63 V95 H37 V63 H5 V37 H37 Z',
    arrow:'M5 36 H60 V18 L96 50 L60 82 V64 H5 Z',
    heart:'M50 90 C6 56 12 16 50 40 C88 16 94 56 50 90 Z',
    cloud:'M30 82 C12 82 6 58 24 52 C20 30 52 22 58 38 '
      +'C72 26 92 40 84 56 C98 58 96 82 78 82 Z',
    bubble:'M8 8 H92 V66 H44 L24 90 V66 H8 Z',
    lightning:'M58 4 L20 56 H46 L38 96 L82 40 H54 Z',
    /* Brackets and braces: open strokes, not outlines. No Z, and
       SHAPE_OPEN keeps the fill off them. Drawn tall and thin, and the box
       stretches them like every other path. */
    langle:'M88 4 L12 50 L88 96',
    rangle:'M12 4 L88 50 L12 96',
    lbracket:'M82 4 H24 V96 H82',
    rbracket:'M18 4 H76 V96 H18',
    lbrace:'M80 4 C56 4 62 22 62 32 C62 44 60 48 30 50 '
      +'C60 52 62 56 62 68 C62 78 56 96 80 96',
    rbrace:'M20 4 C44 4 38 22 38 32 C38 44 40 48 70 50 '
      +'C40 52 38 56 38 68 C38 78 44 96 20 96'
  };
  /* a shape that is a line, not a region: nothing to fill, ends round */
  var SHAPE_OPEN={langle:1,rangle:1,lbracket:1,rbracket:1,lbrace:1,rbrace:1};
  var SHAPE_GLYPH={exclaim:'!',question:'?'};

  /* ---- line styles, arrow heads, gradients ---------------------------
     One table per thing, each carrying both how it draws on the canvas
     (SVG) and what it becomes in PowerPoint (OOXML) — the two cannot
     drift, which is the only way "the poster and the .pptx look the
     same" stays true as this list grows. */
  var LINE_STYLES=[
    {id:'solid',label:'Solid',dash:'',ppt:'solid'},
    {id:'dash',label:'Dashed',dash:'9 7',ppt:'dash'},
    {id:'dot',label:'Dotted',dash:'1 6',ppt:'sysDot'},
    {id:'dashdot',label:'Dash-dot',dash:'12 5 2 5',ppt:'dashDot'},
    {id:'lgdash',label:'Long dash',dash:'20 8',ppt:'lgDash'}];
  var LINE_DASH={},LINE_PPT={};
  LINE_STYLES.forEach(function(s){
    LINE_DASH[s.id]=s.dash;LINE_PPT[s.id]=s.ppt;});
  /* an older poster stored a boolean `dash`; read it as the dashed style */
  function lineStyle(a){
    /* a shape with words in it is a text box, whose `style` is the name of
       its text style, so its outline's dash is `bds` */
    if(isShapeText(a)) return a.bds||'solid';
    return a.style||(a.dash?'dash':'solid');
  }
  function dashFor(a){return LINE_DASH[lineStyle(a)]||'';}

  /* ---- Line weight ----
     Every dimension on a page is page-relative: x/y/w/h are percentages
     and text is a percentage of page height resolved at render time
     (fontPx). `a.sw` means pixels on a page 720px tall, so line weight
     scales with the page like everything else. 720 is the height the 16:9
     print page is built at, within 0.3% of 191mm at 96dpi, so existing
     numbers keep their weight on a slide and mean something sensible on a
     poster. */
  var SW_REF_H=720;
  var SW_DEFAULT=3;
  function swOf(a){
    if(isShapeText(a)) return a.bw>0?a.bw:SW_DEFAULT;
    return (a&&a.sw!=null)?a.sw:SW_DEFAULT;
  }
  /* the layer's height, measured once per render while renderAnnots is
     drawing it (see the note on measuring the page there), and live at any
     other time */
  function layerH(layer){
    var p=layer._hPass;
    if(p&&p.h) return p.h;
    /* (carried by a zoom, 00: what goes on it is sized as the rest was) */
    if(layer._carry) return layer._carry.h;
    /* Every page of an export is the same page. buildPrintRoot lays out
       one .print-page per slide, all the size of the deck's page, so the
       first page measured answers for the rest of that build (printPageH,
       set and cleared by buildPrintRoot, and emptied at each page when the
       slides differ). */
    var h;
    if(printPageH&&printPageH.root.contains(layer)){
      if(!printPageH.h) printPageH.h=layer.getBoundingClientRect().height||0;
      h=printPageH.h;
    } else {
      /* (a picture of a page is that page zoomed out, 54b and 57z: what is
         drawn on it later is still sized by the page) */
      h=(layer.getBoundingClientRect().height||0)/(layer.currentCSSZoom||1);
      /* (a page that is zoomed in on, 48r, is as tall as it was) */
      if(layer._fc) h=parseFloat(getComputedStyle(layer).height)||h;
    }
    if(p) p.h=h;
    return h;
  }
  var printPageH=null;
  function pageScale(layer){
    var h=layer?layerH(layer):0;
    return (h||SW_REF_H)/SW_REF_H;
  }
  function strokePx(a,layer){
    /* the same 0.5px guard fontPx uses: it only stops a collapse to zero,
       it is not a legibility floor */
    return Math.max(0.5,swOf(a)*pageScale(layer));
  }
  /* a dash pattern is measured in the same units as the stroke it dashes,
     so it has to scale with it. Left unscaled, a 9px gap on a stroke that
     had shrunk to 0.5px read as a row of dots, and a different pattern at
     every zoom level. */
  function dashPx(a,layer){
    var d=dashFor(a); if(!d) return '';
    var k=pageScale(layer);
    return d.split(' ').map(function(n){
      return (parseFloat(n)*k).toFixed(2);}).join(' ');
  }
  /* what this weight will actually print, for the controls and preflight */
  function swMm(a,pg){
    return swOf(a)/SW_REF_H*((pg||pageOf()).mm[1]||191);
  }

  /* Head shapes are drawn in a 10x10 marker box. `ppt` is the OOXML
     head type; PowerPoint has no "bar", so it degrades to none there and
     the shape says so in its tooltip. */
  var HEADS=[
    {id:'none',label:'None',ppt:'none'},
    {id:'triangle',label:'Triangle',ppt:'triangle',
     path:'M0 0 L10 5 L0 10 z'},
    {id:'stealth',label:'Stealth',ppt:'stealth',
     path:'M0 0 L10 5 L0 10 L3 5 z'},
    {id:'open',label:'Open',ppt:'arrow',
     path:'M0 0 L10 5 L0 10',open:1},
    {id:'diamond',label:'Diamond',ppt:'diamond',
     path:'M0 5 L5 0 L10 5 L5 10 z'},
    {id:'oval',label:'Round',ppt:'oval',
     path:'M5 0 A5 5 0 1 1 4.99 0 z'},
    {id:'bar',label:'Bar',ppt:'none',
     path:'M9 0 L9 10',open:1}];
  var HEAD_BY={};HEADS.forEach(function(h){HEAD_BY[h.id]=h;});
  var HEAD_SIZES=[
    {id:'sm',label:'Small',mul:4.5,ppt:'sm'},
    {id:'md',label:'Medium',mul:6.5,ppt:'med'},
    {id:'lg',label:'Large',mul:9.5,ppt:'lg'},
    {id:'xl',label:'Huge',mul:13,ppt:'lg'}];
  var HEADSZ_BY={};HEAD_SIZES.forEach(function(s){HEADSZ_BY[s.id]=s;});
  /* the end head: older posters used `nohead` to mean "this is a line" */
  function headEnd(a){
    if(a.head!=null) return a.head;
    return a.nohead?'none':'triangle';
  }
  function headStart(a){return a.tail||'none';}
  function headSize(a){return HEADSZ_BY[a.hsz]||HEADSZ_BY.md;}

  /* ---- attached endpoints --------------------------------------------
     An endpoint can be pinned to an item (`a.c1`/`a.c2` = {i:index}).
     Its coordinates are then derived at render time from where that item
     currently is, which is what makes the arrow follow it around. The
     stored x/y stay as a fallback for when the target goes away. */
  function edgePoint(r,tox,toy){
    /* where a line from the rect's centre towards (tox,toy) leaves it —
       so the arrow stops at the border instead of burying its head in
       the middle of the figure */
    var cx=(r.l+r.r)/2,cy=(r.t+r.b)/2;
    var dx=tox-cx,dy=toy-cy;
    if(!dx&&!dy) return {x:cx,y:cy};
    var hw=(r.r-r.l)/2,hh=(r.b-r.t)/2;
    var sx=dx?hw/Math.abs(dx):Infinity,sy=dy?hh/Math.abs(dy):Infinity;
    var t=Math.min(sx,sy);
    return {x:cx+dx*t,y:cy+dy*t};
  }
  /* ...and where it leaves a box turned by `deg` about its middle, or the
     ellipse in that box (`round`). Worked along the box's own axes, in
     millimetres, because a percent across and a percent down are different
     lengths. */
  function turnedEdge(r,deg,round,far,pg){
    var cx=(r.l+r.r)/2,cy=(r.t+r.b)/2,W=pg.mm[0]||1,H=pg.mm[1]||1;
    var t=deg*Math.PI/180,c=Math.cos(t),n=Math.sin(t);
    var dx=(far.x-cx)*W,dy=(far.y-cy)*H,u=dx*c+dy*n,v=dy*c-dx*n;
    var hw=(r.r-r.l)/2*W,hh=(r.b-r.t)/2*H;
    if((!dx&&!dy)||!hw||!hh) return {x:cx,y:cy};
    var k=round?1/Math.sqrt((u/hw)*(u/hw)+(v/hh)*(v/hh))
      :Math.min(u?hw/Math.abs(u):Infinity,v?hh/Math.abs(v):Infinity);
    return {x:cx+(far.x-cx)*k,y:cy+(far.y-cy)*k};
  }
  /* Where a line meets a shape: its outline as drawn (a star's point, an
     ellipse's curve), not its box. Returns the crossing nearest the other
     end along the line from the shape's middle, or null where there is no
     drawn outline to read (the box is used). */
  function outlinePoint(layer,s,c,r,far){
    var t=c&&(s.annots||[])[c.i];
    if(!t||(t.k!=='rect'&&!(typeof isShapeText==='function'&&isShapeText(t))))
      return null;
    var id=t.shape||'rect';
    if(id==='rect'||id==='square') return null;
    /* an ellipse is drawn by its box's rounded corners: its curve, worked
       out */
    if(id==='ellipse'||id==='circle'||id==='oval')
      return turnedEdge(r,+t.rot||0,true,far,pageOf(s));
    if(!layer||!layer.querySelector) return null;
    var el=layer.querySelector('.an-item[data-idx="'+c.i+'"]');
    var p=el&&el.querySelector('svg path,svg ellipse,svg circle,svg polygon,'
      +'svg polyline');
    if(!p||typeof p.getTotalLength!=='function') return null;
    var lr=layer.getBoundingClientRect(),m=p.getScreenCTM&&p.getScreenCTM();
    if(!m||!lr.width||!lr.height) return null;
    var L=0;
    try{L=p.getTotalLength();}catch(e){return null;}
    if(!(L>0)) return null;
    var N=120,pts=[],k;
    for(k=0;k<=N;k++){
      var q=p.getPointAtLength(L*k/N);
      pts.push([(m.a*q.x+m.c*q.y+m.e-lr.left)/lr.width*100,
        (m.b*q.x+m.d*q.y+m.f-lr.top)/lr.height*100]);
    }
    var cx=(r.l+r.r)/2,cy=(r.t+r.b)/2,dx=far.x-cx,dy=far.y-cy,best=-1,hit=null;
    if(!dx&&!dy) return null;
    for(k=0;k<N;k++){
      var a=pts[k],b=pts[k+1],ex=b[0]-a[0],ey=b[1]-a[1];
      var den=dx*ey-dy*ex;
      if(Math.abs(den)<1e-12) continue;
      var tt=((a[0]-cx)*ey-(a[1]-cy)*ex)/den,
        uu=((a[0]-cx)*dy-(a[1]-cy)*dx)/den;
      if(uu<0||uu>1||tt<0||tt>1) continue;
      if(tt>best){best=tt;hit={x:cx+dx*tt,y:cy+dy*tt};}
    }
    return hit;
  }
  function tiedRect(layer,s,c){
    if(!c||typeof c.i!=='number') return null;
    var t=(s.annots||[])[c.i];
    if(!t||t.hide||t.k==='arrow') return null;
    var r=annotRectPct(layer,s,c.i);
    /* where a motion path has taken it */
    return typeof mopRect==='function'?mopRect(layer,s,c.i,r):r;
  }
  /* An elbow leaves and enters a box at the middle of the side facing the
     other end, as an org chart is drawn and as the diagram dialog's
     preview draws it. Returns null when the other end is not clear of the
     box on that axis. */
  function elbowPoint(r,bend,far){
    var cx=(r.l+r.r)/2,cy=(r.t+r.b)/2;
    if(bend==='v'){
      if(far.y>=r.b) return {x:cx,y:r.b};
      if(far.y<=r.t) return {x:cx,y:r.t};
    } else {
      if(far.x>=r.r) return {x:r.r,y:cy};
      if(far.x<=r.l) return {x:r.l,y:cy};
    }
    return null;
  }
  /* An end can be joined to another line's end: {i: its index, end: '1' or
     '2'}. The join is written through to the stored x and y, so whatever
     reads them (the Angle field, a move, a box round the selection) sees
     where the line is drawn. A chain of joins is walked a few ends at
     most, and a ring of them stops at a stored place. */
  function joinedEnd(s,c,depth){
    if(!c||!c.end) return null;
    var t=(s.annots||[])[c.i];
    if(!t||t.k!=='arrow'||t.hide) return null;
    var next=t['c'+c.end];
    if(next&&next.end&&(depth||0)<4){
      var q=joinedEnd(s,next,(depth||0)+1);
      if(q) return q;
    }
    return {x:t['x'+c.end],y:t['y'+c.end]};
  }
  function arrowEnds(layer,s,a,idx){
    var j1=joinedEnd(s,a.c1),j2=joinedEnd(s,a.c2);
    if(j1){a.x1=j1.x;a.y1=j1.y;}
    if(j2){a.x2=j2.x;a.y2=j2.y;}
    var e={x1:a.x1,y1:a.y1,x2:a.x2,y2:a.y2};
    var r1=tiedRect(layer,s,a.c1),r2=tiedRect(layer,s,a.c2);
    /* aim each attached end at the other end, so both slide around their
       item's border as either one moves */
    var far1=r2?{x:(r2.l+r2.r)/2,y:(r2.t+r2.b)/2}:{x:a.x2,y:a.y2};
    var far2=r1?{x:(r1.l+r1.r)/2,y:(r1.t+r1.b)/2}:{x:a.x1,y:a.y1};
    /* corners dragged in by hand win over the canned route (arrowPath) */
    var bd=((a.bend==='v'||a.bend==='h')&&!arrowMids(a).length)?a.bend:'';
    if(r1){var p1=tiedPoint(layer,s,a.c1,r1,bd,far1);e.x1=p1.x;e.y1=p1.y;}
    if(r2){var p2=tiedPoint(layer,s,a.c2,r2,bd,far2);e.x2=p2.x;e.y2=p2.y;}
    return e;
  }
  /* where an end stands on what it is tied to (`r`, tiedRect), turned as
     that is: on its border, on the way to the other end, and for an elbow
     straight out of its middle */
  function tiedPoint(layer,s,c,r,bd,far){
    var deg=+s.annots[c.i].rot||0;
    if(deg){
      /* the box itself, where `r` is (a motion path may have moved it) */
      var b=annotBoxPct(layer,s,c.i)||r,mx=(r.l+r.r)/2,my=(r.t+r.b)/2,
        w=(b.r-b.l)/2,h=(b.b-b.t)/2;
      r={l:mx-w,r:mx+w,t:my-h,b:my+h};
    }
    far=(bd&&elbowPoint(deg?turnedBounds(r,deg,pageOf(s)):r,bd,far))||far;
    return outlinePoint(layer,s,c,r,far)
      ||(deg?turnedEdge(r,deg,false,far,pageOf(s)):edgePoint(r,far.x,far.y));
  }
  /* An end (1 or 2) that stands on what it is joined to. Its stored place
     is only what it falls back to, so writing that moves nothing. */
  function endHeld(s,a,n){
    var c=a&&a['c'+n],t=(s&&c&&typeof c.i==='number')
      ?(s.annots||[])[c.i]:null;
    return !!t&&!t.hide&&(c.end?t.k==='arrow':t.k!=='arrow');
  }
  function bothHeld(s,a){return endHeld(s,a,1)&&endHeld(s,a,2);}
  /* attached at both ends and with no corner of its own, a line goes where
     those two go and nowhere else */
  function lineHeld(s,a){
    return !!a&&a.k==='arrow'&&!arrowMids(a).length&&bothHeld(s,a);
  }
  /* what the one held end of a line stands on: which end, the thing's index
     and the place the line points away from (a box's middle, or another
     line's end). Null when neither end is held, or both are. */
  function lineHold(s,a){
    var n=endHeld(s,a,1)?1:endHeld(s,a,2)?2:0;
    if(!n||bothHeld(s,a)) return null;
    var c=a['c'+n],r=c.end?null
      :tiedRect(stage.querySelector('.annot-layer'),s,c);
    return {n:n,i:c.i,x:r?(r.l+r.r)/2:a['x'+n],y:r?(r.t+r.b)/2:a['y'+n]};
  }
  var LINE_HELD='This line is attached at both ends. Move the objects at its '
    +'ends, or drag an end off';
  /* a line with its ends where it is drawn, for whatever measures or copies
     it: the line itself when neither end is joined */
  function lineDrawn(layer,s,a,i){
    if(!a||a.k!=='arrow'||!(a.c1||a.c2)) return a;
    return Object.assign({},a,arrowEnds(layer,s,a,i));
  }
  /* ...and stored so, before its points are turned, mirrored or scaled */
  function lineSettle(s,a){
    var l=stage.querySelector('.annot-layer');
    if(l&&s&&(a.c1||a.c2)&&(s.annots||[]).indexOf(a)>=0)
      Object.assign(a,arrowEnds(l,s,a));
  }
  /* straight, curved (quadratic through an offset midpoint) or elbowed.
     Coordinates are percentages of the page and are converted to pixels
     here, because path data has no units ("M20 50" means 20px,50px).
     Scaling here rather than with a viewBox keeps stroke width and
     arrowheads circular instead of stretched. */
  /* the corners a line is dragged through, if any, as percentages of the
     page in the order they are walked. An arrow without them has just two
     endpoints, and code that ignores corners is unaffected. */
  function arrowMids(a){
    return (a&&Array.isArray(a.mid))?a.mid:[];
  }
  function arrowPath(e,a,W,H){
    W=W||100;H=H||100;
    var x1=e.x1/100*W,y1=e.y1/100*H,x2=e.x2/100*W,y2=e.y2/100*H;
    /* Corners win over every canned route: once one has been dragged in,
       "curved" and "elbowed" no longer describe the line. Smoothed with
       the same Catmull-Rom as the freehand tool so a corner reads as a
       bend, unless a.sharp says the kink is wanted. */
    var mids=arrowMids(a);
    if(mids.length){
      var pts=[[x1,y1]].concat(mids.map(function(m){
        return [m[0]/100*W,m[1]/100*H];}),[[x2,y2]]);
      if(a.sharp)
        return 'M'+pts.map(function(q){return q[0]+' '+q[1];}).join(' L');
      var f=function(n){return Math.round(n*100)/100;};
      var d2='M'+f(pts[0][0])+' '+f(pts[0][1]);
      for(var k=0;k<pts.length-1;k++){
        var q0=pts[k-1]||pts[k],q1=pts[k],q2=pts[k+1],q3=pts[k+2]||pts[k+1];
        d2+='C'+f(q1[0]+(q2[0]-q0[0])/6)+' '+f(q1[1]+(q2[1]-q0[1])/6)
          +','+f(q2[0]-(q3[0]-q1[0])/6)+' '+f(q2[1]-(q3[1]-q1[1])/6)
          +','+f(q2[0])+' '+f(q2[1]);
      }
      return d2;
    }
    var bend=a.bend||'none';
    if(bend==='h')      /* out sideways first, then down/up */
      return 'M'+x1+' '+y1+' L'+((x1+x2)/2)+' '+y1
        +' L'+((x1+x2)/2)+' '+y2+' L'+x2+' '+y2;
    if(bend==='v')
      return 'M'+x1+' '+y1+' L'+x1+' '+((y1+y2)/2)
        +' L'+x2+' '+((y1+y2)/2)+' L'+x2+' '+y2;
    var cv=+a.curve||0;
    if(!cv) return 'M'+x1+' '+y1+' L'+x2+' '+y2;
    /* bow the line out perpendicular to itself; `curve` is a percentage of
       the page, so it scales to pixels like the endpoints do */
    var mx=(x1+x2)/2,my=(y1+y2)/2;
    var dx=x2-x1,dy=y2-y1,len=Math.sqrt(dx*dx+dy*dy)||1;
    var nx=-dy/len,ny=dx/len;
    var bow=cv/100*Math.min(W,H);
    return 'M'+x1+' '+y1+' Q'+(mx+nx*bow)+' '+(my+ny*bow)+' '+x2+' '+y2;
  }
  /* menu order + short labels */
  var SHAPE_LIST=[
    ['rect','Rectangle'],['ellipse','Ellipse'],['triangle','Triangle'],
    ['diamond','Diamond'],['pentagon','Pentagon'],['hexagon','Hexagon'],
    ['star','Star'],['cross','Plus'],['arrow','Arrow'],['heart','Heart'],
    ['cloud','Cloud'],['bubble','Speech'],['lightning','Bolt'],
    ['exclaim','Exclaim'],['question','Question'],
    ['langle','Angle \u2039'],['rangle','Angle \u203a'],
    ['lbrace','Brace {'],['rbrace','Brace }'],
    ['lbracket','Bracket ['],['rbracket','Bracket ]']];
  /* the fill a shape actually paints: none, a tint of its own line
     colour (the original behaviour, kept for existing posters), a solid
     colour, or a gradient — linear at an angle, or radiating from the
     centre */
  /* ---- Gradients ----
     A gradient is a list of stops: [{o:0..1, c:'#rrggbb'}, ...].
     `a`/`b` (two colours) are still read on the way in so older decks keep
     their gradient, and every paint boundary projects the resolved
     first/last stops back onto them so the two-colour PowerPoint writer
     need not understand multi-stop gradients. */
  function gradStops(g){
    if(!g) return [];
    if(Array.isArray(g.stops)&&g.stops.length>=2) return g.stops;
    return [{o:0,c:g.a||'#39a9c0'},{o:1,c:g.b||'transparent'}];
  }
  /* Resolve a gradient at a paint boundary without baking its token
     references back into the deck. Keeping the legacy a/b projection in
     step with the resolved stop list matters to PowerPoint, whose writer
     deliberately supports two stops while the canvas supports any number. */
  function tokenGradient(g,col){
    if(!g) return g;
    var out=deep(g),fallback=tokVal(col)||'#39a9c0';
    out.stops=gradStops(g).map(function(st){
      var cp=deep(st);
      cp.c=tokVal(st.c)||fallback;
      return cp;
    });
    out.a=out.stops[0].c;
    out.b=out.stops[out.stops.length-1].c;
    return out;
  }
  function gradCss(g,col){
    var st=tokenGradient(g,col).stops.map(function(s2){
      return s2.c+' '+Math.round((s2.o||0)*100)+'%';
    }).join(', ');
    if(g.type==='radial')
      return 'radial-gradient(circle at '
        +(g.cx==null?50:g.cx)+'% '+(g.cy==null?50:g.cy)+'%, '+st+')';
    /* CSS measures its angle from "up" and clockwise; the model keeps the
       maths convention the SVG paint server uses, so the two differ by 90 */
    return 'linear-gradient('+((+g.ang||0)+90)+'deg, '+st+')';
  }
  function cssFill(a,col){
    if(!a.fill&&!a.grad) return 'transparent';
    /* Opacity > Background (bgop) for a shape */
    var k=(a.bgop!=null&&+a.bgop<1)?Math.max(0,+a.bgop||0):1;
    if(a.grad){
      if(k===1) return gradCss(a.grad,col);
      var g=tokenGradient(a.grad,col);
      g.stops=g.stops.map(function(st){
        return {o:st.o,c:colFade(st.c,k)};});
      return gradCss(g,col);
    }
    if(a.fillc) return k===1?tokVal(a.fillc):colFade(tokVal(a.fillc),k);
    return shapeFill(col,0x26/255*k);
  }
  /* a colour, so many times as solid */
  function colFade(col,k){
    var c=parseColor(tokVal(col));
    return c?('rgba('+clamp255(c.r)+', '+clamp255(c.g)+', '+clamp255(c.b)
      +', '+(Math.round(c.a*k*1000)/1000)+')'):String(col);
  }
  /* `sw` arrives already resolved to screen pixels by strokePx, and the
     dash has to be resolved against the same page so the two agree */
  /* ---- Freehand ------------------------------------------------------
     A drawn stroke is stored the way a shape is — a box in page
     percentages — with its points normalised to 0..1 inside that box. So
     moving, resizing, rotating, opacity, lock, hide, the Objects pane and
     the selection handles all work on it without knowing it exists: they
     only ever touch x/y/w/h. Keeping raw page coordinates instead would
     have meant a special case in every one of those.
     Catmull-Rom through the points, converted to cubics: a hand-drawn
     line has to read as a curve, not as the polygon the mouse reported. */
  function drawRound(n){return Math.round(n*100)/100;}
  /* one cubic of the Catmull-Rom through P (points 0..100), from point i
     to point i+1, as the C command that draws it */
  function drawSegC(P,i){
    var f=drawRound;
    var p0=P[i-1]||P[i],p1=P[i],p2=P[i+1],p3=P[i+2]||P[i+1];
    return 'C'+f(p1[0]+(p2[0]-p0[0])/6)+' '+f(p1[1]+(p2[1]-p0[1])/6)
      +','+f(p2[0]-(p3[0]-p1[0])/6)+' '+f(p2[1]-(p3[1]-p1[1])/6)
      +','+f(p2[0])+' '+f(p2[1]);
  }
  /* `sharp`: straight lines between the points (a PowerPoint freeform),
     not the curve a pen stroke is drawn as */
  function drawPathD(pts,sharp){
    if(!pts||!pts.length) return '';
    var P=pts.map(function(q){return [q[0]*100,q[1]*100];});
    var f=drawRound;
    if(P.length===1) return 'M'+f(P[0][0])+' '+f(P[0][1])+'l0 0';
    var d='M'+f(P[0][0])+' '+f(P[0][1]);
    for(var i=0;i<P.length-1;i++)
      d+=sharp?'L'+f(P[i+1][0])+' '+f(P[i+1][1]):drawSegC(P,i);
    return d;
  }
  /* ---- The paintbrush ----
     Three keys carry it. `brush` says how a stroke is drawn (absent is the
     pen). `pw` is a stylus's pressure at each point: the stroke is drawn a
     piece at a time, each as thick as the pressure there, with a
     non-scaling stroke so resizing never fattens it. `more` holds the other
     strokes of a drawing joined from several, in the same box. Smoothing
     happens as a stroke is kept (25-selecting.js) and only changes the
     points. The three functions below are pure; tests/test_paintbrush.py
     runs them. */
  var BRUSHES={pen:1,pencil:1,marker:1,hl:1};
  function brushOf(a){return (a&&BRUSHES[a.brush])?a.brush:'pen';}
  /* how a brush looks: its width beside the pen's, how solid, its ends */
  function brushLook(b){
    return b==='hl'?{k:3,op:0.38,cap:'butt'}
      :b==='marker'?{k:1.35,op:0.92,cap:'round'}
      :b==='pencil'?{k:0.6,op:0.85,cap:'round',grain:1}
      :{k:1,op:1,cap:'round'};
  }
  /* pressure to width: a light touch a third, a firm one half as much
     again as the pen; half-way (what a mouse reports) is the pen itself */
  function pressK(p){
    p=+p;
    if(!(p>=0)) p=0.5;
    return 0.35+1.3*Math.min(1,p);
  }
  /* every stroke of a drawing: its own, then the ones joined to it */
  function drawStrokes(a){
    var out=[{pts:(a&&a.pts)||[],pw:a&&a.pw}];
    ((a&&Array.isArray(a.more))?a.more:[]).forEach(function(m){
      if(m&&Array.isArray(m.pts)&&m.pts.length) out.push({pts:m.pts,pw:m.pw});});
    return out;
  }
  var drawGrainN=0;
  function drawFreeSvg(a,layer,s){
    var svg=document.createElementNS(SVGNS,'svg');
    svg.setAttribute('class','an-shape-svg');
    svg.setAttribute('viewBox','0 0 100 100');
    /* stretched to the box like a shape, so the stroke needs the same
       non-scaling-stroke or it would thicken as you widen the drawing */
    svg.setAttribute('preserveAspectRatio','none');
    var look=brushLook(brushOf(a));
    /* a colourless drawing follows the deck (defaultLine) */
    var col=strokeCol(a,s),base=strokePx(a,layer)*look.k;
    var dsh=dashPx(a,layer);
    /* one group, see-through as a whole, so where a highlighter's pieces
       overlap it is not darker */
    var g=document.createElementNS(SVGNS,'g');
    if(look.op<1) g.setAttribute('opacity',String(look.op));
    if(look.grain){
      /* a pencil's grain: the stroke's own alpha, speckled */
      var id='jv-grain-'+(++drawGrainN);
      var defs=document.createElementNS(SVGNS,'defs');
      defs.innerHTML='<filter id="'+id+'"><feTurbulence type="fractalNoise" '
        +'baseFrequency="0.9" numOctaves="1" result="n"/><feColorMatrix '
        +'in="n" type="matrix" values="0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 '
        +'-2.4 1.7" result="m"/><feComposite in="SourceGraphic" in2="m" '
        +'operator="in"/></filter>';
      svg.appendChild(defs);
      g.setAttribute('filter','url(#'+id+')');
    }
    function stroke(d,sw){
      var p=document.createElementNS(SVGNS,'path');
      p.setAttribute('d',d);
      p.setAttribute('fill','none');
      p.setAttribute('stroke',col);
      p.setAttribute('stroke-width',Math.max(0.5,sw));
      p.setAttribute('vector-effect','non-scaling-stroke');
      p.setAttribute('stroke-linecap',look.cap);
      p.setAttribute('stroke-linejoin','round');
      if(dsh) p.setAttribute('stroke-dasharray',dsh);
      g.appendChild(p);
    }
    drawStrokes(a).forEach(function(st){
      var pts=st.pts,pw=st.pw;
      if(Array.isArray(pw)&&pw.length===pts.length&&pts.length>1&&!dsh
         &&pw.every(function(p){return +p===+pw[0];}))
        stroke(drawPathD(pts,!!a.sharp),base*pressK(pw[0]));
      else if(Array.isArray(pw)&&pw.length===pts.length&&pts.length>1&&!dsh){
        /* pressed: a piece at a time, each as thick as the pen was
           pressed there (round ends make the joins) */
        var P=pts.map(function(q){return [q[0]*100,q[1]*100];});
        for(var i=0;i<P.length-1;i++)
          stroke('M'+drawRound(P[i][0])+' '+drawRound(P[i][1])+drawSegC(P,i),
            base*pressK((+pw[i]+(+pw[i+1]))/2));
      } else stroke(drawPathD(pts,!!a.sharp),base);
    });
    svg.appendChild(g);
    return svg;
  }
  /* A linear gradient's line on a box whose width over height is ar, in
     the 0..100 units of a viewBox stretched over that box. The colour
     runs through the middle at `ang` on the screen, corner to corner, as
     CSS and PowerPoint draw it. SVG draws bands square to the line in the
     viewBox's units and the stretch leans them, so the line is drawn at
     the angle whose bands, once stretched, are square to `ang`: along
     (cos*ar, sin), scaled so the box's corners are the two ends. */
  function gradLine(ang,ar){
    var r=(+ang||0)*Math.PI/180,c=Math.cos(r),s=Math.sin(r);
    ar=ar>0?ar:1;
    var k=50*(Math.abs(c)*ar+Math.abs(s))/(c*c*ar*ar+s*s);
    return {x1:50-k*c*ar,y1:50-k*s,x2:50+k*c*ar,y2:50+k*s};
  }
  /* ...and in a viewBox that is the box's own shape, where nothing is
     stretched */
  function gradLineIn(ang,W,H){
    var r=(+ang||0)*Math.PI/180,c=Math.cos(r),s=Math.sin(r);
    var k=(Math.abs(c)*W+Math.abs(s)*H)/2;
    return {x1:W/2-k*c,y1:H/2-k*s,x2:W/2+k*c,y2:H/2+k*s};
  }
  /* every paint server its own id. The print root, the PDF, the
     HTML export and the presenter view draw several slides into one
     document, and two path shapes at the same index on two slides shared
     an id -- url(#...) found the first slide's gradient for both. */
  var gradIdSeq=0;
  function drawShapeSvg(shp,col,sw,a,idx,layer){
    col=tokVal(col)||defaultLine(a);
    var dash=dashPx(a,layer);
    var svg=document.createElementNS(SVGNS,'svg');
    svg.setAttribute('class','an-shape-svg');
    svg.setAttribute('viewBox','0 0 100 100');
    var licon=(typeof lineIcon==='function')?lineIcon(shp):null;
    if(licon){
      /* an icon, on its 24-unit grid, kept in proportion, its lines the
         shape's own colour and weight */
      svg.setAttribute('viewBox','0 0 24 24');
      svg.setAttribute('preserveAspectRatio','xMidYMid meet');
      var ip=document.createElementNS(SVGNS,'path');
      ip.setAttribute('d',lineIconD(licon[3]));
      ip.setAttribute('fill',a.fill?(tokVal(a.fillc)||shapeFill(col,0x2b/255))
        :'none');
      ip.setAttribute('stroke',col);
      ip.setAttribute('stroke-width',sw);
      ip.setAttribute('vector-effect','non-scaling-stroke');
      ip.setAttribute('stroke-linecap','round');
      ip.setAttribute('stroke-linejoin','round');
      if(dash) ip.setAttribute('stroke-dasharray',dash);
      svg.appendChild(ip);
      return svg;
    }
    if(SHAPE_GLYPH[shp]){
      svg.setAttribute('preserveAspectRatio','xMidYMid meet');
      var tx=document.createElementNS(SVGNS,'text');
      tx.setAttribute('x','50');tx.setAttribute('y','54');
      tx.setAttribute('text-anchor','middle');
      tx.setAttribute('dominant-baseline','central');
      tx.setAttribute('font-size','104');tx.setAttribute('font-weight','800');
      tx.setAttribute('fill',col);   /* font comes from CSS (.an-shape-svg text) */
      tx.textContent=SHAPE_GLYPH[shp];
      svg.appendChild(tx);
    } else {
      svg.setAttribute('preserveAspectRatio','none');
      /* one of PowerPoint's shapes, worked out for this box rather than
         stretched over it: a corner stays round and a head keeps its
         angle */
      var geo=shpHas(shp)&&shp!=='rect'&&shp!=='ellipse'
        ?shpGeoOf(shp,a):null;
      var p=document.createElementNS(SVGNS,'path');
      /* The canvas draws a rectangle and an ellipse as a CSS box, so
         neither is in SHAPE_PATHS. Thumbnails draw every shape through
         here, so their outlines are supplied for callers that need a
         path. */
      p.setAttribute('d',SHAPE_PATHS[shp]||(shp==='ellipse'
        ?'M1 50 A49 49 0 1 0 99 50 A49 49 0 1 0 1 50 Z'
        :shp==='rect'?'M1 1 H99 V99 H1 Z'
        :(shp==='free'&&typeof shbRingsD==='function')?shbRingsD(a.rings):''));
      /* a merged shape (35b): its rings, a hole inside an outline left
         unfilled */
      if(shp==='free') p.setAttribute('fill-rule','evenodd');
      var fillVal='none';
      if(SHAPE_OPEN[shp]){
        /* a bracket is a stroke; a fill would paint between its arms */
        p.setAttribute('stroke-linecap','round');
      } else if(a.grad){
        /* SVG cannot take a CSS gradient string, so the same gradient is
           declared as a paint server and referenced */
        var gid='an-grad-'+(idx==null?'x':idx)+'-'+(gradIdSeq++);
        var gd=document.createElementNS(SVGNS,'defs');
        var g=tokenGradient(a.grad,col);
        var gel=document.createElementNS(SVGNS,
          g.type==='radial'?'radialGradient':'linearGradient');
        gel.setAttribute('id',gid);
        if(g.type!=='radial'){
          /* in the viewBox's own units (it is stretched over the
             box, preserveAspectRatio none), along gradLine for the box's
             shape on the page -- so the angle on the screen is the angle
             a CSS box and PowerPoint draw */
          var pg=pageOf(paintSlide),aH=a.h>0?a.h:a.fh,
            ar=(a.w>0&&aH>0&&pg&&pg.mm)
            ?(a.w*pg.mm[0])/(aH*pg.mm[1]):1;
          var gl=geo?gradLineIn(g.ang,geo.W,geo.H):gradLine(g.ang,ar);
          gel.setAttribute('gradientUnits','userSpaceOnUse');
          ['x1','y1','x2','y2'].forEach(function(k){
            gel.setAttribute(k,String(Math.round(gl[k]*1000)/1000));});
        } else {
          gel.setAttribute('cx',(g.cx==null?50:g.cx)+'%');
          gel.setAttribute('cy',(g.cy==null?50:g.cy)+'%');
          gel.setAttribute('r','62%');
        }
        g.stops.forEach(function(st){
          var s2=document.createElementNS(SVGNS,'stop');
          s2.setAttribute('offset',st.o==null?0:st.o);
          s2.setAttribute('stop-color',st.c);
          gel.appendChild(s2);
        });
        gd.appendChild(gel);svg.appendChild(gd);
        fillVal='url(#'+gid+')';
      } else if(fpOf(a)){   /* a picture, or a pattern */
        fillVal=fpSvg(svg,fpOf(a),a,geo?geo.W:100,geo?geo.H:100,!layer);
      } else if(a.fill){
        fillVal=tokVal(a.fillc)||shapeFill(col,0x2b/255);
      }
      p.setAttribute('fill',fillVal);
      p.setAttribute('stroke',col);
      p.setAttribute('stroke-width',sw);
      /* the shape SVG is preserveAspectRatio="none", so without this the
         outline would stretch with the box instead of staying round */
      p.setAttribute('vector-effect','non-scaling-stroke');
      p.setAttribute('stroke-linejoin','round');
      if(dash) p.setAttribute('stroke-dasharray',dash);
      if(geo) shpPaths(svg,geo,p,fillVal,a,shp);
      else {
        if(a.bgop!=null&&+a.bgop<1) p.setAttribute('fill-opacity',a.bgop);
        svg.appendChild(p);
      }
    }
    return svg;
  }
  /* ---- text on a curved baseline -------------------------------------
     `a.arc` bows the baseline: positive arches up, negative sags down,
     and the magnitude is how far in percent of the box's width. The flat
     span stays in the DOM (hidden) because it is what carries selection,
     editing and the stored text — the SVG is a rendering of it. */
  function applyTextArc(box,span,a,idx){
    var r=box.getBoundingClientRect();
    var w=r.width,h=r.height;
    if(!w||!h) return;
    var txt=String(a.text||'');
    if(!txt.trim()) return;
    var cs=window.getComputedStyle(span);
    var fs=parseFloat(cs.fontSize)||16;
    var arc=Math.max(-95,Math.min(95,+a.arc||0));
    /* The bow is bounded by the box's own height, not its width: scaled
       off the width, an arch on a wide title peaked hundreds of px above
       a one-line box and drew itself off the page. The box is given room
       to hold the arch (see the min-height set before measuring), so a
       deeper curve makes the box taller rather than escaping it. */
    var pad=fs*0.3;
    var avail=Math.max(0,h-fs-2*pad);
    var bow=avail*Math.min(1,Math.abs(arc)/55)*(arc>=0?1:-1);
    var baseY=(arc>=0)?(h-pad):(pad+fs*0.85);
    var svg=document.createElementNS(SVGNS,'svg');
    svg.setAttribute('class','an-arcsvg');
    svg.setAttribute('viewBox','0 0 '+w+' '+h);
    svg.setAttribute('width',w);svg.setAttribute('height',h);
    var defs=document.createElementNS(SVGNS,'defs');
    var pid='an-arcp-'+idx;
    var p=document.createElementNS(SVGNS,'path');
    p.setAttribute('id',pid);
    p.setAttribute('fill','none');
    p.setAttribute('d','M '+pad+' '+baseY+' Q '+(w/2)+' '+(baseY-2*bow)
      +' '+(w-pad)+' '+baseY);
    defs.appendChild(p);svg.appendChild(defs);
    var t=document.createElementNS(SVGNS,'text');
    t.setAttribute('font-size',fs);
    t.setAttribute('font-family',cs.fontFamily);
    t.setAttribute('font-weight',cs.fontWeight);
    t.setAttribute('font-style',cs.fontStyle);
    t.setAttribute('fill',cs.color);
    var tp=document.createElementNS(SVGNS,'textPath');
    tp.setAttribute('href','#'+pid);
    tp.setAttributeNS('http://www.w3.org/1999/xlink','xlink:href','#'+pid);
    tp.setAttribute('startOffset','50%');
    tp.setAttribute('text-anchor','middle');
    tp.textContent=txt.replace(/\n+/g,' ');
    tfxArc(t,a,pageScale(box.closest('.annot-layer')));
    t.appendChild(tp);svg.appendChild(t);
    box.classList.add('an-arced');
    box.appendChild(svg);
  }
  function plotGraph(group,onNode){
    if(!group) return null;
    /* the dependency graph is CODE lineage — linked markdown notes ride along
       in the trace's card list but are not graph nodes (they aren't
       computational deps, and mixing them in creates note<->definer cycles
       that the transitive reduction can't lay out) */
    var steps=group.steps.filter(function(s){return s.kind!=='note';});
    if(steps.length<2) return null;                 /* nothing to draw */
    var n=steps.length,idx={},i;
    for(i=0;i<n;i++) idx[steps[i].ns]=i;
    /* each step's ancestors that are also in this plot's set (from chain) */
    var anc=steps.map(function(s){
      var set={};
      (s.chain||[]).forEach(function(a){
        var ns=nsKey(s.nb,a); if(idx[ns]!==undefined) set[ns]=1;});
      return set;
    });
    /* direct parents = transitive reduction (drop ancestors reachable
       through another ancestor) */
    var parents=steps.map(function(s,i2){
      var a=Object.keys(anc[i2]);
      return a.filter(function(p){
        return !a.some(function(q){
          return q!==p&&anc[idx[q]]&&anc[idx[q]][p];});
      });
    });
    var depth=[]; for(i=0;i<n;i++) depth.push(-1);
    function dep(i2){
      if(depth[i2]>=0) return depth[i2];
      depth[i2]=0;   /* cycle guard */
      var m=0; parents[i2].forEach(function(p){
        m=Math.max(m,dep(idx[p])+1);});
      depth[i2]=m; return m;
    }
    for(i=0;i<n;i++) dep(i);
    var maxD=0; depth.forEach(function(v){if(v>maxD)maxD=v;});
    var layers=[],L; for(L=0;L<=maxD;L++) layers.push([]);
    for(i=0;i<n;i++) layers[depth[i]].push(i);
    /* a layer wider than MAXC nodes wraps onto rows of its own: ten or more
       nodes on one row would scale every label down to about 5 px */
    var NW=152,NH=30,GX=20,GY=52,GW=12,PADX=14,PADY=14,MAXC=4,maxCols=0;
    var wraps=false;
    var rows=[];          /* {L: its layer, k: its row in the layer, nodes} */
    layers.forEach(function(l,Ld){
      for(var s0=0,k=0;s0<l.length;s0+=MAXC,k++)
        rows.push({L:Ld,k:k,wide:l.length>MAXC,nodes:l.slice(s0,s0+MAXC)});
      if(l.length>MAXC) wraps=true;
    });
    rows.forEach(function(r){if(r.nodes.length>maxCols)maxCols=r.nodes.length;});
    /* with three or fewer side by side there is room for longer names */
    if(maxCols<4) NW=230;
    var HALF=(NW+GX)/2,FITS=Math.floor((NW-16)/6.2);
    /* a wrapped layer's rows are staggered by half a node, so an edge
       from its first row runs down between the nodes of the next */
    var W=PADX*2+maxCols*NW+(maxCols-1)*GX+(wraps?HALF:0),pos={},y=PADY;
    rows.forEach(function(r,ri){
      /* rows of one layer sit close; a new layer is a step down */
      if(ri) y+=NH+(r.L===rows[ri-1].L?GW:GY);
      var x0;
      if(r.wide) x0=(W-(MAXC*NW+(MAXC-1)*GX+HALF))/2+(r.k%2?HALF:0);
      else x0=(W-(r.nodes.length*NW+(r.nodes.length-1)*GX))/2;
      r.nodes.forEach(function(i2,k){pos[i2]={x:x0+k*(NW+GX),y:y};});
    });
    var H=y+NH+PADY;
    var svg=document.createElementNS(SVGNS,'svg');
    svg.setAttribute('class','plotgraph');
    svg.setAttribute('viewBox','0 0 '+W+' '+H);
    svg.setAttribute('preserveAspectRatio','xMidYMin meet');
    svg.style.maxHeight=Math.min(H,560)+'px';
    steps.forEach(function(s,i2){
      parents[i2].forEach(function(p){
        var a=pos[idx[p]],b=pos[i2];
        var x1=a.x+NW/2,y1=a.y+NH,x2=b.x+NW/2,y2=b.y,mid=(y1+y2)/2;
        var path=document.createElementNS(SVGNS,'path');
        path.setAttribute('class','pg-edge');
        path.setAttribute('d','M'+x1+' '+y1+' C'+x1+' '+mid+' '
          +x2+' '+mid+' '+x2+' '+y2);
        svg.appendChild(path);
      });
    });
    steps.forEach(function(s,i2){
      var p=pos[i2];
      var g=document.createElementNS(SVGNS,'g');
      /* a file of the repository that the cells bring in (app.js
         rtAugment) is drawn with a dashed edge and named in full */
      g.setAttribute('class','pg-node'+(s.repo?' pg-repo':''));
      var label=s.title||splitRef(s.ns)[1];
      if(s.repo||label.length>FITS){
        var tip=document.createElementNS(SVGNS,'title');
        tip.textContent=s.repo?s.repo+' (a file of the repository)':label;
        g.appendChild(tip);
      }
      g.setAttribute('transform','translate('+p.x+','+p.y+')');
      g.setAttribute('tabindex','0');g.setAttribute('role','button');
      var r=document.createElementNS(SVGNS,'rect');
      r.setAttribute('width',NW);r.setAttribute('height',NH);
      r.setAttribute('rx',7);r.setAttribute('fill',nodeColor(s));
      g.appendChild(r);
      var t=document.createElementNS(SVGNS,'text');
      t.setAttribute('x',NW/2);t.setAttribute('y',NH/2+4);
      t.setAttribute('text-anchor','middle');
      if(label.length>FITS) label=label.slice(0,FITS-1)+'…';
      t.textContent=label;g.appendChild(t);
      var open=function(){onNode?onNode(s):openVFull(s);};
      g.addEventListener('click',open);
      g.addEventListener('keydown',function(e){
        if(e.key==='Enter'||e.key===' '){e.preventDefault();open();}});
      svg.appendChild(g);
    });
    var wrap=document.createElement('div');wrap.className='plotgraph-wrap';
    var lbl=document.createElement('div');lbl.className='pg-eyebrow';
    lbl.textContent='dependency graph';
    wrap.appendChild(lbl);wrap.appendChild(svg);
    return wrap;
  }
  function traceItemFor(stem,anchor){
    return resolveRef(stem?nsKey(stem,anchor):anchor)||resolveRef(anchor);
  }
  function lineageFor(s){
    /* one group per framed card, ordered like the frames sit on the
       slide (row by row, left to right); each group = that card's full
       chain + its own code */
    var frames=[],seen={};
    (s.annots||[]).forEach(function(a){
      if(a.k!=='cell'||!a.ref) return;
      var it=resolveRef(a.ref);
      if(it&&!seen[it.ns]){seen[it.ns]=1;frames.push({a:a,it:it});}
    });
    frames.sort(function(p,q){
      var ry=Math.round((p.a.y||0)/12)-Math.round((q.a.y||0)/12);
      return ry!==0?ry:((p.a.x||0)-(q.a.x||0));
    });
    var groups=[];
    frames.forEach(function(f){
      /* a framed markdown note carries no code trail of its own — its chain
         now names its variables' cards (docs feature), but the presentation
         must stay note-free */
      if(f.it.kind==='note') return;
      var steps=[],seen2={};
      (f.it.chain||[]).forEach(function(anchor){
        var ns=nsKey(f.it.nb,anchor);
        var up=ITEMS[ns];
        if(up&&up.hasCode&&!seen2[ns]){seen2[ns]=1;steps.push(up);}
      });
      if(f.it.hasCode&&!seen2[refCell(f.it.ns)]) steps.push(f.it);
      if(steps.length)
        groups.push({it:f.it,steps:steps,
          color:TRACE_COLORS[groups.length%TRACE_COLORS.length]});
    });
    var flat=[];
    groups.forEach(function(g){
      g.steps.forEach(function(st,k){
        flat.push({it:st,g:g,num:k+1});
      });
    });
    return {groups:groups,flat:flat};
  }
  /* the SELECTED plot's lineage as the docs dependency tree: a pseudo-
     shell (hidden card clones + a .treeview) fed to the docs builder, so
     zoom / width / expand / resize all behave exactly like the Tree view */
  function traceTreeNode(g){
    var wrap=document.createElement('div');
    wrap.className='deck-tracetree';
    var store=document.createElement('div');store.hidden=true;
    var items=[];
    (g.steps||[]).forEach(function(st){
      items.push(st);
      var c=cardEl(st.ns);
      if(c&&window.jvMath) window.jvMath.settle(c);
      if(c) store.appendChild(c.cloneNode(true));  /* ids kept: the tree
        builder looks nodes up by card id within this wrapper */
    });
    var tv=document.createElement('div');tv.className='treeview';
    wrap.appendChild(store);wrap.appendChild(tv);
    if(window.SemView&&window.SemView.buildTree)
      window.SemView.buildTree({el:wrap,
        data:{stem:g.it.nb,items:items}});
    /* and the repository files the cells bring in, as the plot trace's own
       Tree has them: drawn again once app.js has followed the imports
       (SemApp.repoTrace, asked once for the trail's list and this) */
    var A=window.SemApp;
    if(A&&A.repoTrace&&A.rtAugment&&A.rtCard&&g.it)
      A.repoTrace(g.it.nb,items.map(function(s){return s.card;}))
        .then(function(o){
          var res=o.res||{};
          if(!res.repo||!((res.files||[]).length||(res.runs||[]).length))
            return;
          var src=A.shells&&A.shells[g.it.nb];
          var all=(src&&src.data&&src.data.items)||[];
          (res.runs||[]).forEach(function(id){
            var it=itemByCard(g.it.nb,id),c=it&&cardEl(it.ns);
            if(c) store.appendChild(c.cloneNode(true));
          });
          var label=A.rtRepoName(o);
          (res.files||[]).forEach(function(f,n){
            store.appendChild(A.rtCard(f,n,label));});
          tv.textContent='';delete tv.dataset.built;
          if(window.SemView&&window.SemView.buildTree)
            window.SemView.buildTree({el:wrap,data:{stem:g.it.nb,
              items:A.rtAugment(items,res,g.it.nb,all)}});
        },function(){});
    return wrap;
  }
  /* a notebook's item by its card id (the trace's %run cells) */
  function itemByCard(nb,card){
    for(var k in ITEMS){
      if(ITEMS[k].nb===nb&&ITEMS[k].card===card) return ITEMS[k];
    }
    return null;
  }
  function plotThumb(g,glow){
    var w=document.createElement('div');w.className='vo-plot';
    if(glow){
      w.style.borderColor=g.color;
      w.style.boxShadow='0 0 16px '+g.color+'66';
    }
    var src=paneImgSrc(g.it.ns);
    if(src){
      var im=document.createElement('img');
      /* a thumbnail is a picture of something already named beside it, so
         it is decorative: aria-hidden says so instead of leaving a screen
         reader to guess from an empty alt */
      im.src=src;im.alt='';im.setAttribute('aria-hidden','true');
      w.appendChild(im);
    }
    var tl=document.createElement('span');tl.className='vo-plot-t';
    tl.textContent=g.it.title;w.appendChild(tl);
    return w;
  }
  function openVFull(st){
    var vf=$('#vfull'); if(!vf) return;
    var b=$('#vfull-badge'); if(b) b.textContent=st.kind;
    var t=$('#vfull-t'); if(t) t.textContent=st.title;
    var body=$('#vfull-body');
    if(body){
      body.innerHTML='';
      var c=cloneCode(st.ns);
      if(c) body.appendChild(c);
    }
    vf.hidden=false;
  }
  function closeVFull(){
    var vf=$('#vfull'); if(vf) vf.hidden=true;
    closeSpot();
  }
