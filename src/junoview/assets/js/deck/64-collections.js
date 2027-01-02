/* 64-collections.js: Collections, cells from any notebook kept in one view
   with notes of your own.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Collections ----
     A collection is a fourth kind of saved thing beside a presentation, a
     poster and a custom view: kind:'collection' in the same store, so it
     is saved, listed, opened as a tab, renamed and deleted the same way.
     It reads like a notebook: a feed of cards in your order, each saying
     which notebook it came from, and the notebook's own filters work on
     it.

       items: [{id, k:'cell', ref, src, title, cap, meta, under, fold, box}
               {id, k:'note', md, under, fold, box}
               {id, k:'text', md, bgc, color, box, on}
               {id, k:'shape', shape, color, fillc, box, on}
               {id, k:'pic', src, ar, title, box, on}]
       layout: absent (the feed) or 'canvas' (see the canvas below)
       play: how a canvas plays its boxes in (colPlayNorm)
       and on any top-level item, its own animations: anim, motion, out
       (64d-presentation-tools.js)

     A collected cell is a ref, exactly as a placed slide frame is, and
     its picture is the deck's kept copy (EMBED, embedAssets). The copy is
     taken when the cell is collected and saved with the collection, so it
     opens with no notebook and does not change when a notebook is re-run
     ("Update from notebooks" takes the new copies on purpose). `meta`
     carries what the card itself said about the cell (its kind classes and
     data-*), so the filters read a collected card as they read the
     original. A note is your own markdown cell. `under` is what is linked
     to an item (notes, its code via the cells Plot trace finds, other
     cells), shown beneath it in a drawer that folds. `box` is where a
     top-level item sits when the collection is laid out as a canvas: {x,
     y, w, h} in CSS px on the plane at 100%, with no h for a box as tall
     as its content. The order of `items` stays the reading order (the
     outline's, and a presentation's) whatever the boxes say. */
  function isColPres(p){return !!(p&&p.kind==='collection');}
  var COL_PFX='col::';
  function colKey(name){return COL_PFX+name;}
  function colId(){
    return 'c'+Date.now().toString(36)+Math.random().toString(36).slice(2,6);}
  /* a box, shape-checked: finite numbers only, clamped to sizes a person
     could mean, and rounded. Anything else is no box (the item is placed
     again when the canvas draws it). presentations.py _collection_box
     applies the same clamps on the Python side. */
  function colFin(v){return typeof v==='number'&&isFinite(v);}
  /* the least a box may be, [w, h], by what it holds: a card needs the
     room it is given, while a text box or a shape (64d) can be small, like
     an arrow or a ring round one point of a figure. A function, not a
     table (see colPlayNorm). */
  function colBoxMin(k){
    return k==='shape'?[24,24]:k==='text'?[80,32]:k==='pic'?[40,40]
      :[200,80];}
  function colBoxNorm(b,k){
    if(!b||typeof b!=='object') return null;
    if(!colFin(b.x)||!colFin(b.y)||!colFin(b.w)) return null;
    function cl(v,lo,hi){return Math.round(Math.max(lo,Math.min(hi,v)));}
    var mn=colBoxMin(k);
    var o={x:cl(b.x,-1e6,1e6),y:cl(b.y,-1e6,1e6),w:cl(b.w,mn[0],4000)};
    if(colFin(b.h)&&b.h>0) o.h=cl(b.h,mn[1],4000);
    /* the boxes you put it over by hand (A box never covers another unless
       you PUT it there, below): ids, each once, at most 200 */
    if(Array.isArray(b.over)){
      var ov=[];
      b.over.forEach(function(v){
        if(typeof v==='string'&&v&&ov.indexOf(v)<0&&ov.length<200)
          ov.push(v);});
      if(ov.length) o.over=ov;
    }
    return o;
  }
  /* How a canvas plays: its boxes coming in one at a time, in the reading
     order (PLAYING the canvas, 64c-canvas-play.js). Only what is not the
     default is kept, as a movement's numbers are (moWrite): `fx` the
     deck's own entrance (absent: rise, Float in), `st` 'after' for one box
     after another by itself (absent: a click each), `w` the seconds
     between them by itself (0.2-20, a tenth; absent: 1.5), `follow` 1 for
     the view to travel to each box as it comes. presentations.py
     _collection_play keeps the same.
     The tables are functions, not vars: normPres runs while the script is
     still being evaluated (10-decks.js reads the stored decks as it
     loads), before a var this far down is assigned, so a collection with
     a `play` would stop the editor loading at the next reload. */
  function colPlayFxs(){return ['appear','fade','rise','zoom','slide','turn'];}
  function colPlayDef(){return {fx:'rise',st:'click',w:1.5,follow:0};}
  function colPlayNorm(p){
    if(!p||typeof p!=='object'||Array.isArray(p)) return null;
    var o={},d=colPlayDef();
    if(colPlayFxs().indexOf(p.fx)>=0&&p.fx!==d.fx) o.fx=p.fx;
    if(p.st==='after') o.st='after';
    if(colFin(p.w)){
      var w=Math.round(Math.max(0.2,Math.min(20,p.w))*10)/10;
      if(w!==d.w) o.w=w;
    }
    if(p.follow===1||p.follow===true) o.follow=1;
    return Object.keys(o).length?o:null;
  }
  /* Presentation tools in a collection (64d-presentation-tools.js has the
     whole story). What the store keeps, shape-checked here and in
     presentations.py (_collection_item) the same way:
       a text box  {k:'text', md, bgc, color}: Markdown words, its fill
                   and its words' colour (absent: no fill; words that read
                   on the fill);
       a shape     {k:'shape', shape, color, fillc}: one of the editor's
                   own shapes (SHAPE_LIST), its line and its fill (absent:
                   the editor's coral line; no fill);
       a picture   {k:'pic', src, ar, title}: its bytes as a data:image
                   URI, its height over its width, and a title (a slide's
                   picture or chart, or one from the computer);
     colours as '#rrggbb', nothing else (a collection has no deck colours
     to name). Any of them may ride a box it was put on: `on` {id, x, y}, that
     box's id and where on it it sits, px from its top-left at 100%, so it
     follows that box wherever it goes. Any top-level box may carry its own
     animations, the deck's own: `anim` its entrance (absent: the canvas's,
     play.fx), `motion` a movement while it is on, `out` 1 to leave when
     the next box comes. Tables are functions (see colPlayNorm). */
  function colShapeIds(){
    return ['rect','ellipse','triangle','diamond','pentagon','hexagon',
      'star','cross','arrow','heart','cloud','bubble','lightning','exclaim',
      'question','langle','rangle','lbrace','rbrace','lbracket','rbracket'];}
  function colAnimFxs(){
    return ['appear','fade','rise','zoom','slide','turn','type'];}
  function colMotionIds(){
    return ['wobble','bob','pulse','sway','shake','spin','swing','breathe',
      'jelly','drift','glow','tilt','flicker'];}
  function colHex(v){
    return (typeof v==='string'&&/^#[0-9a-fA-F]{6}$/.test(v))?v.toLowerCase()
      :'';}
  function colIsFurn(it){
    return !!it&&(it.k==='text'||it.k==='shape'||it.k==='pic');}
  function colNormItem(it,ns,top){
    if(!it||typeof it!=='object') return null;
    var o={id:(typeof it.id==='string'&&it.id)?it.id:colId()};
    if(it.k==='note'){
      o.k='note';o.md=typeof it.md==='string'?it.md:'';
    } else if(it.k==='text'||it.k==='shape'||it.k==='pic'){
      /* on the canvas, or in the feed's column, never linked under
         another item */
      if(!top) return null;
      o.k=it.k;
      if(it.k==='text'){
        o.md=typeof it.md==='string'?it.md:'';
        if(colHex(it.bgc)) o.bgc=colHex(it.bgc);
      } else if(it.k==='pic'){
        /* a picture is its own bytes: nothing fetched from anywhere */
        if(typeof it.src!=='string'||it.src.lastIndexOf('data:image/',0)!==0)
          return null;
        o.src=it.src;
        if(typeof it.ar==='number'&&isFinite(it.ar)&&it.ar>0)
          o.ar=Math.round(Math.max(0.05,Math.min(20,it.ar))*1e4)/1e4;
        if(typeof it.title==='string'&&it.title) o.title=it.title;
      } else {
        o.shape=colShapeIds().indexOf(it.shape)>=0?it.shape:'rect';
        if(colHex(it.fillc)) o.fillc=colHex(it.fillc);
      }
      if(colHex(it.color)) o.color=colHex(it.color);
      var on=it.on;
      if(on&&typeof on==='object'&&typeof on.id==='string'&&on.id
         &&colFin(on.x)&&colFin(on.y))
        o.on={id:on.id,x:Math.round(Math.max(-1e6,Math.min(1e6,on.x))),
          y:Math.round(Math.max(-1e6,Math.min(1e6,on.y)))};
    } else if(typeof it.ref==='string'&&it.ref){
      o.k='cell';o.ref=ns(it.ref);
      o.src=(typeof it.src==='string'&&it.src)?it.src
        :(splitRef(o.ref)[0]||'');
      if(typeof it.title==='string') o.title=it.title;
      if(typeof it.cap==='string'&&it.cap) o.cap=it.cap;
      if(it.meta&&typeof it.meta==='object') o.meta=deep(it.meta);
    } else return null;
    /* (a text box or shape has nothing linked under it) */
    if(top&&Array.isArray(it.under)&&!colIsFurn(o)){
      var u=it.under.map(function(x){return colNormItem(x,ns,false);})
        .filter(Boolean);
      if(u.length) o.under=u;
    }
    /* only a top-level item has a place of its own: what is linked
       under it rides in its box */
    if(top){var bx=colBoxNorm(it.box,o.k); if(bx) o.box=bx;}
    /* a box's own animations, the deck's own names */
    if(top){
      if(colAnimFxs().indexOf(it.anim)>=0) o.anim=it.anim;
      if(colMotionIds().indexOf(it.motion)>=0) o.motion=it.motion;
      if(it.out===1||it.out===true) o.out=1;
      /* its speaker notes, shown while the canvas plays */
      if(typeof it.say==='string'&&/\S/.test(it.say)) o.say=it.say.slice(0,4000);
    }
    if(it.fold) o.fold=1;
    if(+it.at>0&&isFinite(it.at)) o.at=+it.at;
    return o;
  }
  /* a box rides only a box that is there, is not itself, and does not ride
     another (one level, as `under` is); otherwise it stands where it is,
     on its own */
  function colRideNorm(items){
    var ids={},riding={};
    items.forEach(function(it){ids[it.id]=1;if(it.on) riding[it.id]=1;});
    items.forEach(function(it){
      var h=it.on&&it.on.id;
      if(it.on&&(!ids[h]||h===it.id||riding[h])) delete it.on;
    });
  }
  /* normPres hands a collection here: the same namespacing of refs, the
     same absorbing of its embedded copies, and nothing a deck carries */
  function colNorm(p,stem,how){
    var names=null;
    function ns(a){
      if(!a) return a;
      if(names&&names[a]) return names[a];
      if(String(a).indexOf('::')>=0) return a;
      return stem?nsKey(stem,a):refNamed(a);
    }
    names=embAbsorb(p,ns,stem,how);
    var out={name:String(p.name||'collection'),kind:'collection',
      slides:[],items:[]};
    (Array.isArray(p.items)?p.items:[]).forEach(function(it){
      var o=colNormItem(it,ns,true); if(o) out.items.push(o);});
    colRideNorm(out.items);
    if(p.layout==='canvas') out.layout='canvas';
    var pl=colPlayNorm(p.play); if(pl) out.play=pl;
    if(typeof p.folder==='string'&&p.folder) out.folder=p.folder;
    return out;
  }
  /* every cell a collection shows, for embedAssets */
  function colRefsOf(p){
    var out=[];
    (p&&p.items||[]).forEach(function(it){
      if(it.k==='cell'&&it.ref) out.push(it.ref);
      (it.under||[]).forEach(function(u){
        if(u.k==='cell'&&u.ref) out.push(u.ref);});
    });
    return out;
  }
  function colNames(){
    var seen={},out=[];
    allSaved().concat(draftNames().map(function(n){
      return loadDraft(n)||{};})).forEach(function(p){
      if(isColPres(p)&&p.name&&!seen[p.name]){seen[p.name]=1;out.push(p.name);}
    });
    if(isColPres(pres)&&pres.name&&!seen[pres.name]) out.push(pres.name);
    /* the one you used last first */
    var meta=deckMetaAll();
    out.sort(function(a,b){
      return ((meta[b]||{}).edited||0)-((meta[a]||{}).edited||0);});
    return out;
  }
  /* ---- the model, current or not ---------------------------------------
     A collection is edited where it is: as `pres` when it is the one open
     (so undo, autosave and the readout see it like any deck), or as its
     stored copy when something is collected into it from a notebook
     while a presentation is the current one -- switching `pres` under an
     open builder to file a figure would be the wrong surprise. */
  function colModel(name){
    if(pres&&pres.name===name&&isColPres(pres)) return pres;
    var p=presentationByName(name);
    return isColPres(p)?normPres(deep(p)):null;
  }
  function colCommit(model){
    colNudgeFlushAll();
    if(model===pres){markDirty();}
    else {
      /* its browser copy, which is what opening it reads first; the
         project file has it a moment later (cpsColKept) */
      draftSet(model.name,JSON.stringify(model));
      deckMetaSet(model.name,{edited:Date.now(),slides:0});
      cpsColKept(model.name);
    }
    colRefresh(model.name);
  }
  /* ---- taking a cell out of a notebook ---------------------------------
     The copy is the live card as it is now (fromLive, so a deck's own kept
     copy of the same ref is not what gets filed), the way embedAssets
     captures a frame; the card's own facts ride in `meta`. */
  function colTaken(ref){
    var it=resolveRef(ref),b=it&&cloneBody(ref,true); if(!b) return null;
    var e={title:it.title||'',kind:it.kind||'',html:b.outerHTML};
    var cc=cloneCode(ref);
    if(cc) e.code=cc.outerHTML;
    return e;
  }
  /* Update from notebooks: in place of the copy kept already */
  function colCapture(ref){
    var e=colTaken(ref); if(!e) return false;
    /* that copy, unchanged: 'same' (still a capture, but not an update
       for colUpdate to count) */
    var was=EMBED[embAt(ref)];
    var same=!!was&&sameCardHtml(was.html,e.html)
      &&(was.code||'')===(e.code||'')&&(was.title||'')===e.title;
    embStore(embAt(ref),e);
    embSaveSoon();
    return same?'same':true;
  }
  function colItemFromCard(stem,card){
    if(!stem||!card||!card.dataset.anchor) return null;
    var ref=nsKey(stem,card.dataset.anchor);
    if(!resolveRef(ref)) return null;
    var e=colTaken(ref),d=card.dataset;
    var keep=[].filter.call(card.classList,function(c){
      return /^(k-|has-|ckmain-)/.test(c);});
    var meta={cls:keep.join(' ')};
    ['kind','role','note','noout','labelled','ck'].forEach(function(k){
      if(d[k]!=null&&d[k]!=='') meta[k]=d[k];});
    var bd=card.querySelector('.cardhead .badge');
    if(bd) meta.badge=bd.textContent.trim();
    var cw=card.querySelector(':scope>.codewrap');
    if(cw){meta.cw=cw.className.replace(/\bcode-off\b/g,'').trim();
      if(cw.classList.contains('bare')) meta.cwOpen=1;}
    /* the section it is in, for the Filters' Apply to (colSecOf) */
    var sec=d.secid||'',se=card.closest('.section');
    if(!sec&&se) sec=se.dataset.sec||'';
    var sh2=se&&se.querySelector('.sectionhead h2');
    if(sec){meta.sec=sec;if(sh2&&sh2.textContent.trim())
      meta.secT=sh2.textContent.trim().slice(0,80);}
    var ti=card.querySelector('.cardhead .cardtitle');
    var o={id:colId(),k:'cell',ref:normRef(ref)||ref,src:stem,
      title:ti?ti.textContent.trim():'',meta:meta,at:Date.now()};
    var cap=card.querySelector(':scope>.caption');
    if(cap&&cap.innerHTML.trim()) o.cap=cap.innerHTML;
    if(e) o.copy=e;   /* until it is in a collection (colAdd) */
    return o;
  }
  /* the cells Plot trace finds behind a figure, minus the figure itself:
     what "its code" means when you attach it */
  function colCodeCards(stem,card){
    if(!card||!card.dataset.anchor) return [];
    var it=traceItemFor(stem,card.dataset.anchor);
    if(!it||it.emb) return [];
    var g=lineageForItem(it.ns); if(!g) return [];
    var out=[];
    g.steps.forEach(function(s){
      if(s.ns===it.ns||!s.hasCode) return;
      var c=cardEl(s.ns); if(c) out.push(c);
    });
    return out;
  }
  /* ---- adding -------------------------------------------------------- */
  function colAdd(name,items,underId){
    var model=colModel(name); if(!model||!items.length) return 0;
    var host=model.items;
    if(underId){
      var par=null;
      model.items.forEach(function(x){if(x.id===underId) par=x;});
      if(!par) return 0;
      par.under=par.under||[];host=par.under;
      delete par.fold;   /* what you just linked is what you want to see */
    }
    var have={},n=0;
    /* a cell is in it once, whichever version */
    host.forEach(function(x){if(x.ref) have[refCell(x.ref)]=1;});
    items.forEach(function(it){
      if(!it) return;
      if(it.ref&&have[refCell(it.ref)]) return;
      if(it.ref) have[refCell(it.ref)]=1;
      /* a collected cell is never an update: a presentation that has the
         figure from an earlier run keeps that one (embNameFor) */
      if(it.copy) it.ref=embKept(it.ref,it.copy);
      delete it.copy;
      host.push(it);n++;
    });
    if(n) colCommit(model);
    return n;
  }
  function newCollection(then){
    var n=1,nm='collection';
    while(presentationByName(nm)){n++;nm='collection '+n;}
    /* what a collection is, behind the title's "?" */
    askText({title:'New collection',label:'Name',
      help:'A collection gathers cells from your notebooks, with notes of your own.',
      value:nm,ok:'Create'},function(v){
      v=String(v==null?'':v).trim();
      if(!v) return;
      if(presentationByName(v)){
        colToast('There is already something called “'+v+'”');
        return;}
      var model={name:v,kind:'collection',slides:[],items:[]};
      draftSet(v,JSON.stringify(model));
      deckMetaSet(v,{edited:Date.now(),slides:0});
      if(then) then(v); else openCollection(v);
    });
  }
  /* ---- saying so, on the document side -------------------------------- */
  function colToast(msg,acts){
    var t=$('#doc-toast'); if(!t){toast(msg);return;}
    t.textContent=msg+' ';delete t.dataset.col;
    (acts||[]).forEach(function(a){
      var b=document.createElement('button');
      b.type='button';b.className='toast-act';b.textContent=a[0];
      b.addEventListener('click',function(){t.hidden=true;a[1]();});
      t.appendChild(b);
    });
    t.hidden=false;
    clearTimeout(t._tm);
    t._tm=setTimeout(function(){t.hidden=true;},acts&&acts.length?9000:4500);
  }
  function colSaid(name,n,what){
    if(!n){colToast('Already in “'+name+'”');return;}
    colToast((what||(n+' cell'+(n===1?'':'s')))+' added to “'
      +name+'”',[['Open',function(){openCollection(name);}]]);
    var t=$('#doc-toast'); if(t) t.dataset.col=name;
  }
  /* ---- The Collect menu ----
     One small menu for every entry point: a cell's Collect, the Filters
     tab's Collect showing, a collection's own Link. Each collection is a
     row, the one used last first. New collection... makes one and files
     into it. `pick(name)` does the filing. */
  var colMenuEl=null;
  function colMenuClose(){
    if(!colMenuEl) return;
    /* closed with the keyboard in it (Escape, or a row chosen), the
       keyboard goes back to the control that opened it (`_back`, else
       `_for`), so Tab does not start from the top of the page */
    var m=colMenuEl,b=m._back||m._for;
    var had=m.contains(document.activeElement);
    m.remove();colMenuEl=null;
    if(had&&b&&b.isConnected&&b.getClientRects().length)
      try{b.focus({preventScroll:true});}catch(e){b.focus();}
  }
  document.addEventListener('click',function(e){
    if(colMenuEl&&!colMenuEl.contains(e.target)) colMenuClose();});
  /* (and a press that stops its click, 45-images pressLate) */
  pressOffAdd(function(){return colMenuEl;},
    function(t){return !!colMenuEl&&colMenuEl.contains(t);},colMenuClose);
  document.addEventListener('keydown',function(e){
    if(!colMenuEl) return;
    if(e.key==='Escape'){e.stopPropagation();colMenuClose();return;}
    /* the arrows move between its rows (round, as the app's scheme menu
       does), and Home and End go to the ends, so the page does not
       scroll */
    var k=e.key,m=colMenuEl;
    if(!/^(ArrowDown|ArrowUp|Home|End)$/.test(k)
       ||!m.contains(document.activeElement)) return;
    /* a number in the menu (Play options' seconds) keeps its own arrows
       and ends */
    if(document.activeElement.tagName==='INPUT') return;
    var bs=Array.prototype.slice.call(
      m.querySelectorAll('button:not(:disabled)'));
    var n=bs.length,at=bs.indexOf(document.activeElement); if(!n) return;
    var to=k==='Home'?0:k==='End'?n-1
      :k==='ArrowDown'?(at+1)%n:(at-1+n)%n;
    e.preventDefault();e.stopPropagation();
    try{bs[to].focus({preventScroll:true});}catch(err){bs[to].focus();}
  },true);
  function colMenu(anchor,o){
    var again=colMenuEl&&colMenuEl._for===anchor;
    colMenuClose();
    if(again) return;
    /* Measured before it is built: reading the button's place after the
       menu went in would make the browser lay out the page with the menu
       half-made, and focusing it would scroll it into view and force a
       second layout. So read first, then write, and focus without
       scrolling (it is placed on screen already). */
    var r=anchor.getBoundingClientRect();
    var m=document.createElement('div');
    m.className='col-menu';m.setAttribute('role','menu');m._for=anchor;
    /* (with no collection to pick, one row says all of it) */
    var names=colNames();
    if(names.length){
      var h=document.createElement('div');h.className='col-menu-h';
      h.textContent=o.head||'Add to a collection';
      m.appendChild(h);
    }
    var withCode=null;
    if(o.code){
      withCode=document.createElement('button');
      withCode.type='button';withCode.className='col-menu-chip';
      var on=false;
      try{on=localStorage.getItem('jv-collect-code')==='1';}catch(e){}
      withCode.setAttribute('aria-pressed',on?'true':'false');
      withCode.innerHTML=bic('code')+' With its code';
      withCode.title='Also collect the cells that make this figure';
      withCode.addEventListener('click',function(e){
        e.stopPropagation();
        var v=withCode.getAttribute('aria-pressed')!=='true';
        withCode.setAttribute('aria-pressed',v?'true':'false');
        try{localStorage.setItem('jv-collect-code',v?'1':'0');}catch(e2){}
      });
      m.appendChild(withCode);
    }
    function wants(){
      return !!(withCode&&withCode.getAttribute('aria-pressed')==='true');}
    names.forEach(function(nm){
      var r=document.createElement('button');
      r.type='button';r.className='col-menu-row';r.setAttribute('role','menuitem');
      r.innerHTML=bic('newcol')+'<span></span>';
      r.querySelector('span').textContent=nm;
      r.addEventListener('click',function(e){
        e.stopPropagation();colMenuClose();o.pick(nm,wants());});
      m.appendChild(r);
    });
    var nw=document.createElement('button');
    nw.type='button';nw.className='col-menu-row col-menu-new';
    nw.setAttribute('role','menuitem');
    nw.innerHTML=bic('plus')+'<span>'+(names.length?'New collection'
      :(o.head||'Add to')+' a new collection')+'…</span>';
    nw.addEventListener('click',function(e){
      e.stopPropagation();
      var w=wants();
      colMenuClose();
      newCollection(function(nm){o.pick(nm,w);});
    });
    m.appendChild(nw);
    document.body.appendChild(m);
    colMenuEl=m;
    var mh=m.offsetHeight,mw=m.offsetWidth;
    var top=r.bottom+4;
    if(top+mh>window.innerHeight-8)
      top=Math.max(8,r.top-4-mh);
    m.style.top=Math.round(top)+'px';
    /* the page's own right edge: its scrollbar's room is not painted on */
    m.style.left=Math.round(Math.max(6,Math.min(r.left,Math.min(
      window.innerWidth,document.body.getBoundingClientRect().right)
      -mw-6)))+'px';
    var first=m.querySelector('.col-menu-row');
    if(first) try{first.focus({preventScroll:true});}
      catch(e){first.focus();}
  }
  /* a notebook card's Collect */
  function colCollectCard(btn,stem,card){
    var fig=!!card.querySelector('.cb-fig');
    colMenu(btn,{code:fig,pick:function(name,withCode){
      var it=colItemFromCard(stem,card);
      if(!it){colToast('That cell could not be read');return;}
      if(withCode){
        var under=colCodeCards(stem,card).map(function(c){
          return colItemFromCard(stem,c);}).filter(Boolean);
        if(under.length) it.under=under;
      }
      var n=colAdd(name,[it]);
      colSaid(name,n,n?('“'+(it.title||'This cell')+'”'
        +(it.under?(' and '+it.under.length+' cell'
          +(it.under.length===1?'':'s')+' of its code'):'')):'');
    }});
  }
  /* the Filters tab's Collect showing: every card the filters leave on
     screen in this notebook, in order -- the setup you keep redoing,
     filed once */
  function colShowingCards(){
    var A=window.SemApp||{};
    var sh=A.active&&A.shells&&A.shells[A.active];
    if(!sh||!sh.el||sh.collection) return null;
    var stem=sh.trace?sh.source:A.active;
    /* (not a card of a cell's own HTML, inside its cell's) */
    var cards=$$('.content .card:not(.card .card)',sh.el).filter(function(c){
      return c.getClientRects().length&&!c.classList.contains('is-hidden');});
    return {stem:stem,cards:cards};
  }
  function colCollectShowing(btn){
    var s=colShowingCards();
    if(!s){
      colToast('Collect showing adds the cells a notebook is showing',
        [['Open a notebook',function(){
          var A=window.SemApp||{}; if(A.openPop) A.openPop(null,'nb');}]]);
      return;
    }
    if(!s.cards.length){colToast('Nothing is showing to collect');return;}
    var k=s.cards.length;
    colMenu(btn,{head:'Add '+k+' cell'+(k===1?'':'s')+' to',
      pick:function(name){
        var items=s.cards.map(function(c){
          return colItemFromCard(s.stem,c);}).filter(Boolean);
        var n=colAdd(name,items);
        colSaid(name,n);
      }});
  }
  /* ---- opening one -------------------------------------------------- */
  function openCollection(name){
    var A=window.SemApp||{};
    name=name||(pres&&pres.name);
    if(!name) return;
    if(!(pres&&pres.name===name&&isColPres(pres))){
      if(A.exitStyling) A.exitStyling();
      lsSet(PFX+'last',name);
      loadPresentation(name);
    }
    if(!isColPres(pres)) return;
    if(!deckEl.hidden) closeDeck();
    notePresentationOpen(name);
    colShow();
    /* "3 cells added. Open", said of this one: it is open now, and the
       toast would lie over its boxes */
    var t=$('#doc-toast');
    if(t&&!t.hidden&&t.dataset.col===name&&t.querySelector('.toast-act'))
      t.hidden=true;
  }
  function colShell(name){
    var A=window.SemApp||{};
    var key=colKey(name),sh=A.shells&&A.shells[key];
    if(sh) return sh;
    var el=document.createElement('div');
    el.className='shell nbshell tracetab coltab';
    el.dataset.nb=key;el.dataset.col=name;
    var rail=document.createElement('aside');rail.className='rail';
    el.appendChild(rail);
    var stage=document.createElement('main');stage.className='stage';
    var content=document.createElement('div');content.className='content';
    stage.appendChild(content);
    var tv=document.createElement('div');tv.className='treeview';
    stage.appendChild(tv);
    el.appendChild(stage);
    ($('#docs')||document.body).appendChild(el);
    sh={el:el,data:{stem:key,items:[]},path:'',title:name,
      trace:true,collection:true,source:null};
    /* applyFilters (app.js) calls this after it has filtered the shell: on
       a canvas, a box goes with its top card */
    sh.afterFilter=function(){colAfterFilter(sh);};
    A.shells[key]=sh;
    if(!A.cols) A.cols=[];
    if(A.cols.indexOf(key)<0) A.cols.push(key);
    return sh;
  }
  /* Going back to a collection is not drawing it again. Every change to a
     collection redraws its shell where it is made (colCommit ->
     colRefresh), open or not, so the shell is drawn again only when it
     was drawn from another copy of the collection, from other items, or
     before a notebook opened, reloaded or closed or a kept copy changed
     (deckViewGen: what a cell's copy is read from). Rebuilding every card
     from the kept copies on each tab switch is slow and grows with the
     list. */
  function colDrawSig(model){
    return [model.name,model.layout||'',JSON.stringify(model.items||[]),
      JSON.stringify(model.live||null)].join('\n');
  }
  function colShow(){
    var A=window.SemApp||{};
    var sh=colShell(pres.name);
    var drawn=sh._colDrawn;
    var fresh=!(drawn&&drawn.model===pres&&drawn.view===deckViewGen
                &&drawn.sig===colDrawSig(pres));
    if(fresh) colRender(sh,pres);
    if(A.activate) A.activate(colKey(pres.name));
    if(A.refilter) A.refilter(sh.el);
    /* what drawing it changed is no change (colStaleDrop). What the
       Filters, applied again to a canvas drawn before, change in it is
       one: they can open again the code of a box that was folded off
       screen, leaving a wrong height. */
    if(fresh) colStaleDrop(sh);
    /* on screen now, so the canvas can be measured: its view is put back
       where it was and anything collected since is placed */
    colAfterDraw(sh);
    renderPresTabs();
  }
  function colClose(key){
    var A=window.SemApp||{};
    var sh=A.shells&&A.shells[key]; if(!sh) return;
    colCanvasDrop(sh);
    if(sh.el.parentNode) sh.el.parentNode.removeChild(sh.el);
    delete A.shells[key];
    if(A.cols) A.cols=A.cols.filter(function(k){return k!==key;});
    if(A.active===key){
      A.active=null;
      var back=(A.order||[]).slice(-1)[0];
      if(back&&A.activate) A.activate(back);
      else if(A.refreshChrome) A.refreshChrome();
    }
  }
  /* an open collection's shell follows its tab: closed, deleted or
     renamed, the shell goes (renderPresTabs calls this) */
  function colSync(){
    var A=window.SemApp||{};
    var open=openPresentationNames();
    (A.cols||[]).slice().forEach(function(key){
      var nm=key.slice(COL_PFX.length);
      if(open.indexOf(nm)<0||!isColPres(presentationByName(nm))) colClose(key);
    });
  }
  function colRefresh(name){
    var A=window.SemApp||{};
    var sh=A.shells&&A.shells[colKey(name)]; if(!sh) return;
    var model=colModel(name); if(!model) return;
    colRender(sh,model);
    if(A.refilter) A.refilter(sh.el);
    colStaleDrop(sh);
    colAfterDraw(sh);
  }
  /* ---- The feed --------------------------------------------------------
     Rebuilt whole on every change: a collection is a page of cards, not
     thousands, and one renderer cannot disagree with itself. */
  var COL_CODETOGGLE='<button class="codetoggle" aria-expanded="false">'
    +'<span class="chev">›</span><span class="ct-show">Show code</span>'
    +'<span class="ct-hide">Hide code</span></button>';
  function colBtn(icon,word,title,fn,cls){
    var b=document.createElement('button');
    b.type='button';b.className='col-btn'+(cls?' '+cls:'');
    b.innerHTML=icon+'<span>'+esc(word)+'</span>';
    b.title=title;
    b.addEventListener('click',function(e){e.stopPropagation();fn(b);});
    return b;
  }
  /* a note's title is its opening heading, if it has one; `nav` asks
     for the outline's row, which says the first line either way */
  function colTitleOf(it,nav){
    if(colIsFurn(it)) return colFurnTitle(it);
    if(it.k==='note'){
      var first=String(it.md||'').split('\n').filter(function(l){
        return l.trim();})[0]||'';
      var head=/^\s*#{1,4}\s+/.test(first);
      if(!head&&!nav) return 'Note';
      first=first.replace(/^\s*#+\s*/,'').replace(/[*_`]/g,'').trim();
      return first.length>70?first.slice(0,68)+'…':(first||'Note');
    }
    return colCellTitle(it)||'Cell';
  }
  /* A collected cell's title: its own, else what its kept copy or its
     notebook calls it, as Make as collection takes one (64b). An item with
     no `title` (valid in the format, written by a script or by hand) would
     otherwise read "Cell" in every box's head, every outline row and every
     box's name for a screen reader, and make slides with no title. One
     answer for every surface: colTitleOf here, and 64b's slide titles. */
  function colCellTitle(it){
    var t=String(it.title||'').trim();
    if(t||!it.ref) return t;
    var e=embFor(it.ref)||{},ri=resolveRef(it.ref)||{};
    return String(e.title||ri.title||'').trim();
  }
  function colCellCard(it){
    /* An item with no `meta` (valid in the format: DECK-FORMAT.md lists it
       and never requires it) is read the way Make as collection reads one
       (64b: the card, or the notebook's item). With none, a Markdown cell
       would have no data-note, and the filters, finding no code, plot or
       output in it, would hide it as an empty cell. */
    var m=it.meta||cpsMetaOf(it.ref);
    var c=document.createElement('article');
    c.className='card in col-card '+(m.cls||'');
    c.id='card-col-'+it.id;
    /* the notebook section it came from, so the Filters' Apply to reaches
       it as it reaches that section */
    c.dataset.col=it.id;c.dataset.secid=colSecId(it);
    ['kind','role','note','noout','labelled','ck'].forEach(function(k){
      if(m[k]!=null&&m[k]!=='') c.dataset[k]=m[k];});
    var head=document.createElement('header');head.className='cardhead';
    var bd=document.createElement('span');bd.className='badge';
    bd.textContent=m.badge||m.kind||'cell';
    var t=document.createElement('h3');t.className='cardtitle';
    t.textContent=colTitleOf(it);
    head.appendChild(bd);head.appendChild(t);
    var src=document.createElement('button');
    src.type='button';src.className='col-src';
    src.innerHTML=bic('open')+'<span></span>';
    src.querySelector('span').textContent=it.src||'notebook';
    src.title='Show this cell in '+(it.src||'its notebook');
    src.addEventListener('click',function(e){
      e.stopPropagation();colGoSource(it);});
    head.appendChild(src);
    c.appendChild(head);
    var b=cloneBody(it.ref);
    if(!b){
      b=document.createElement('div');b.className='cardbody col-missing';
      b.textContent='Open '+(it.src||'its notebook')+', then press Update from '
        +'notebooks.';
    }
    c.appendChild(b);
    if(it.cap){
      var p=document.createElement('p');p.className='caption';
      /* kept with the cell, and shown as its body is */
      p.append.apply(p,[].slice.call(keptBody(it.cap).childNodes));
      c.appendChild(p);
    }
    var code=frameCode(it.ref);
    if(code){
      var cw=document.createElement('div');
      cw.className=m.cw||'codewrap';
      if(m.cwOpen) cw.setAttribute('data-open','1');
      cw.innerHTML=COL_CODETOGGLE;
      var cb=document.createElement('div');cb.className='codebody';
      cb.appendChild(code);cw.appendChild(cb);
      c.appendChild(cw);
    }
    return c;
  }
  function colNoteCard(it,model){
    var c=document.createElement('article');
    c.className='card in k-note col-card col-note';
    c.id='card-col-'+it.id;
    c.dataset.col=it.id;c.dataset.secid='col';
    c.dataset.kind='note';c.dataset.role='markdown';c.dataset.note='1';
    c.dataset.noout='0';c.dataset.labelled='1';
    var head=document.createElement('header');head.className='cardhead';
    var bd=document.createElement('span');bd.className='badge';
    bd.textContent='your note';
    var t=document.createElement('h3');t.className='cardtitle';
    t.textContent=colTitleOf(it);
    head.appendChild(bd);head.appendChild(t);
    c.appendChild(head);
    var body=document.createElement('div');body.className='cardbody';
    var nt=document.createElement('div');nt.className='note';
    /* a note that opens with a heading wears it as its title, once */
    var md=String(it.md||'');
    var lead=/^\s*#{1,4}\s+[^\n]*\n?/.exec(md);
    if(lead) md=md.slice(lead[0].length);
    /* an empty note shows nothing: no words stand in for yours */
    nt.innerHTML=md.trim()?notesHtml(md):'';
    body.appendChild(nt);c.appendChild(body);
    /* a double-click is the quick way in, as on a slide's text */
    nt.addEventListener('dblclick',function(){colEditNote(c,it,model);});
    return c;
  }
  /* Words being typed into an item are in its model as they are typed, so
     drawing the collection again keeps them, and are saved when the typing
     pauses, the box is left or the page goes (colWordsKeep, colBoot). Not
     through liveEds: the editor is in view mode behind a collection's tab,
     and flushes nothing there. The function returned puts the item back as
     it was before the typing, and says whether the words had been saved by
     then. */
  var colWordsKeep=null;
  function colWordsLive(ta,it,model){
    var was=it.md,said=ta.value,stored=false,t=null;
    function keep(){
      clearTimeout(t);
      if(ta.value===said) return;
      said=ta.value;stored=true;colSaveQuiet(model);
    }
    ta.addEventListener('input',function(){
      it.md=ta.value;clearTimeout(t);t=setTimeout(keep,600);});
    ta.addEventListener('blur',keep);
    colWordsKeep=keep;
    return function(){
      clearTimeout(t);said=ta.value;
      if(colWordsKeep===keep) colWordsKeep=null;
      if(was==null) delete it.md; else it.md=was;
      return stored;
    };
  }
  function colEditNote(card,it,model){
    if(card.querySelector('.col-edit')) return;
    var body=card.querySelector('.cardbody');
    var nt=body.querySelector('.note');
    var box=document.createElement('div');box.className='col-edit';
    var ta=document.createElement('textarea');
    ta.value=it.md||'';ta.rows=Math.max(4,Math.min(18,
      String(it.md||'').split('\n').length+2));
    ta.setAttribute('aria-label','Your note, in Markdown');
    ta.title='You can use Markdown, such as **bold**';
    var row=document.createElement('div');row.className='col-edit-row';
    var save=document.createElement('button');save.type='button';
    save.className='col-btn primary';save.textContent='Save';
    save.title='Keep this note (Ctrl+Enter)';
    var cancel=document.createElement('button');cancel.type='button';
    cancel.className='col-btn';cancel.textContent='Cancel';
    cancel.title='Leave the note as it was';
    row.appendChild(cancel);row.appendChild(save);
    box.appendChild(ta);box.appendChild(row);
    if(nt) nt.hidden=true;
    body.appendChild(box);
    var was=it.md||'',bx=null,back=colWordsLive(ta,it,model);
    function done(keep){
      var stored=back();
      if(bx) bx.classList.remove('col-editing');
      if(keep){it.md=ta.value;colCommit(model);return;}
      /* a new note left empty is not left behind */
      var w=!was&&!String(it.md||'').trim()?colWhere(model,it.id):null;
      if(w){
        w.list.splice(w.i,1);
        if(w.parent&&!w.parent.under.length) delete w.parent.under;
        colCommit(model);return;
      }
      if(stored) colSaveQuiet(model,true);
      colRefresh(model.name);
    }
    save.addEventListener('click',function(e){e.stopPropagation();done(true);});
    cancel.addEventListener('click',function(e){e.stopPropagation();done(false);});
    /* Esc keeps what was typed, as a slide's text box does; Cancel is the
       way back to the note as it was */
    ta.addEventListener('keydown',function(e){
      if(e.key==='Enter'&&(e.ctrlKey||e.metaKey)){e.preventDefault();done(true);}
      else if(e.key==='Escape'){e.preventDefault();e.stopPropagation();
        done(ta.value!==was);}
    });
    /* a note the Filters hide is shown while it is written, or it is
       typed into unseen (verify5: Add a note with Markdown Hidden focused
       an editor in a box that was not there): Hidden, it is kept on show
       as a pinned cell is; Fold, it is opened. Kept or not, it is drawn
       again, and the Filters have it as before */
    var A=window.SemApp||{};
    var sh=A.shells&&A.shells[colKey(model.name)];
    if(card.classList.contains('is-hidden')){
      card.classList.add('cell-keep-visible');
      if(A.refilter&&sh) A.refilter(sh.el);
    } else if(card.classList.contains('collapsed'))
      card.classList.add('expanded');
    /* On the canvas the box being written in comes to the front, so a
       note opened under one box does not have its editor under the next.
       While it is written in it pushes nothing (col-editing: the editor
       is not the note's size, and a Cancel would leave the boxes below
       where they were pushed); the focus scrolls the editor into view. */
    bx=sh&&sh._cv&&card.closest('.col-box');
    if(bx){colFront(sh._cv,bx);bx.classList.add('col-editing');}
    if(bx) colEditSee(sh._cv,model,it.id);
    ta.focus();
  }
  /* words are written at a size you can read: zoomed out (Fit all puts a
     long collection at 35%), the canvas goes to 100% at the box */
  function colEditSee(cv,model,id){
    if(cv.z>=0.75) return;
    colZoomAt(cv,1);
    colBringIntoView(model.name,id,{instant:true,quiet:true});
  }
  /* where an item sits: its list and its place in it */
  function colWhere(model,id){
    var hit=null;
    model.items.forEach(function(x,i){
      if(x.id===id) hit={list:model.items,i:i,top:true,item:x};
      (x.under||[]).forEach(function(u,j){
        if(u.id===id) hit={list:x.under,i:j,top:false,item:u,parent:x};});
    });
    return hit;
  }
  function colMove(model,id,dir){
    var w=colWhere(model,id); if(!w) return;
    var j=w.i+dir; if(j<0||j>=w.list.length) return;
    var t=w.list[j];w.list[j]=w.list[w.i];w.list[w.i]=t;
    colCommit(model);
  }
  function colRemove(model,id){
    var w=colWhere(model,id); if(!w) return;
    var gone=w.list.splice(w.i,1)[0];
    if(w.parent&&!w.parent.under.length) delete w.parent.under;
    /* what rode it stays where it is, on its own (its Undo puts them back
       on it) */
    var rode=[];
    model.items.forEach(function(x){
      if(x.on&&x.on.id===id){rode.push([x.id,x.on]);delete x.on;}});
    colCommit(model);
    colToast('Removed “'+colTitleOf(gone,true)+'”',[['Undo',function(){
      var m2=colModel(model.name); if(!m2) return;
      var list=m2.items;
      if(w.parent){
        var par=null;m2.items.forEach(function(x){
          if(x.id===w.parent.id) par=x;});
        if(!par) return;
        par.under=par.under||[];list=par.under;
      }
      /* never twice: an item with its id is back already (an undo, or a
         copy of the collection drawn before the one now open) */
      if(colWhere(m2,gone.id)) return;
      list.splice(Math.min(w.i,list.length),0,gone);
      rode.forEach(function(r){
        var x=colItemById(m2,r[0]); if(x&&!x.on) x.on=r[1];});
      colCommit(m2);
    }]]);
  }
  function colAddNote(model,underId){
    var it={id:colId(),k:'note',md:'',at:Date.now()};
    var A=window.SemApp||{};
    var sh=A.shells&&A.shells[colKey(model.name)];
    var cv=colIsCanvas(model)&&sh&&sh._cv;
    if(underId){
      var w=colWhere(model,underId); if(!w) return;
      w.item.under=w.item.under||[];w.item.under.push(it);
      delete w.item.fold;
    } else {
      /* on the canvas a new note goes where you are looking, in space no
         box takes, not after the last box, which may be a long way off.
         Placing it in the middle of the view over existing boxes would
         cover them and push a column down. */
      if(cv){
        colMeasure(cv,colOwed(cv,{only:cv.model.items.filter(function(x){
          return colOnScreen(cv,x);})}));
        it.box=colFreeSpot(cv,COL_W,COL_NOTE_H);
      }
      model.items.push(it);
    }
    colCommit(model);
    var card=sh&&sh.el.querySelector('#card-col-'+it.id);
    if(card){
      var cv2=sh._cv&&colIsCanvas(model)?sh._cv:null;
      if(!cv2) card.scrollIntoView({block:'center'});
      else if(!underId){
        /* not in view (there was no room in it): the view goes to it */
        var nw=colItemById(cv2.model,it.id);
        if(nw&&nw.box&&!colOnScreen(cv2,nw))
          colBringIntoView(model.name,it.id,{instant:true,quiet:true});
      }
      /* the note in the copy the editor will commit: shown with a deck in
         hand (Back to the collection), each commit draws from a fresh
         stored copy, and the old object's words would go nowhere */
      var m2=colModel(model.name)||model,w2=colWhere(m2,it.id);
      colEditNote(card,w2?w2.item:it,m2);
    }
  }
  /* what "its code" is, read from the notebook it came from */
  function colAttachCode(model,it){
    var card=cardEl(it.ref);
    if(!card){
      colToast('Open '+(it.src||'its notebook')+' to see the code behind this');
      return;
    }
    var stem=(resolveRef(it.ref)||{}).nb||it.src;
    var under=colCodeCards(stem,card).map(function(c){
      return colItemFromCard(stem,c);}).filter(Boolean);
    if(!under.length){
      colToast('Plot trace finds no other code behind this cell');return;}
    var n=colAdd(model.name,under,it.id);
    colToast(n?(n+' cell'+(n===1?'':'s')+' of code linked under “'
      +colTitleOf(it,true)+'”'):'Its code is already linked here');
  }
  /* link any cell from an open notebook under an item */
  function colPick(title,cb){
    var A=window.SemApp||{};
    var rows=[];
    (A.order||[]).forEach(function(stem){
      var sh=A.shells[stem]; if(!sh||!sh.el) return;
      $$('.content .card',sh.el).forEach(function(c){
        if(!c.dataset.anchor) return;
        var ti=c.querySelector('.cardhead .cardtitle');
        var bd=c.querySelector('.cardhead .badge');
        rows.push({stem:stem,card:c,title:ti?ti.textContent.trim():'',
          badge:bd?bd.textContent.trim():''});
      });
    });
    if(!rows.length){
      colToast('Open a notebook to link one of its cells');return;}
    var ov=document.createElement('div');ov.className='col-pick';
    var box=document.createElement('div');box.className='col-pick-box';
    box.setAttribute('role','dialog');box.setAttribute('aria-label',title);
    var h=document.createElement('div');h.className='col-pick-h';
    h.textContent=title;
    var q=document.createElement('input');q.type='search';
    q.className='col-pick-q';q.placeholder='Find a cell by its title or notebook';
    q.setAttribute('aria-label','Find a cell');
    var list=document.createElement('div');list.className='col-pick-list';
    var foot=document.createElement('div');foot.className='col-pick-foot';
    var x=document.createElement('button');x.type='button';
    x.className='col-btn';x.textContent='Cancel';
    foot.appendChild(x);
    box.appendChild(h);box.appendChild(q);box.appendChild(list);
    box.appendChild(foot);ov.appendChild(box);
    document.body.appendChild(ov);
    function shut(){ov.remove();document.removeEventListener('keydown',key,true);}
    function key(e){if(e.key==='Escape'){e.preventDefault();e.stopPropagation();shut();}}
    document.addEventListener('keydown',key,true);
    ov.addEventListener('click',function(e){if(e.target===ov) shut();});
    x.addEventListener('click',shut);
    function paint(){
      var words=q.value.toLowerCase().split(/\s+/).filter(Boolean);
      list.innerHTML='';
      rows.filter(function(r){
        var hay=(r.title+' '+r.stem+' '+r.badge).toLowerCase();
        return words.every(function(w){return hay.indexOf(w)>=0;});
      }).slice(0,200).forEach(function(r){
        var b=document.createElement('button');b.type='button';
        b.className='col-pick-row';
        var bd=document.createElement('span');bd.className='badge';
        bd.textContent=r.badge||'cell';
        var t=document.createElement('span');t.className='col-pick-t';
        t.textContent=r.title||'(untitled cell)';
        var s=document.createElement('span');s.className='col-pick-s';
        s.textContent=r.stem;
        b.appendChild(bd);b.appendChild(t);b.appendChild(s);
        b.addEventListener('click',function(){shut();cb(r.stem,r.card);});
        list.appendChild(b);
      });
      if(!list.children.length){
        var none=document.createElement('div');none.className='col-pick-none';
        none.textContent='No cell matches';list.appendChild(none);
      }
    }
    q.addEventListener('input',paint);
    q.addEventListener('keydown',function(e){
      if(e.key==='Enter'){var f=list.querySelector('.col-pick-row');
        if(f){e.preventDefault();f.click();}}
    });
    paint();q.focus();
  }
  function colLinkCell(model,it){
    colPick('Link a cell under “'+colTitleOf(it,true)+'”',
      function(stem,card){
        var o=colItemFromCard(stem,card); if(!o) return;
        var n=colAdd(model.name,[o],it.id);
        colToast(n?('Linked “'+o.title+'”'):'That cell is already linked here');
      });
  }
  function colGoSource(it){
    var A=window.SemApp||{};
    var ri=resolveRef(it.ref);
    var stem=(ri&&!ri.emb&&ri.nb)||'';
    if(!stem||!A.shells[stem]){
      colToast((it.src||'The notebook')+' is not open. Open it to '
        +'see this cell in place');return;}
    A.activate(stem);
    var c=cardEl(it.ref);
    if(c){c.scrollIntoView({behavior:'smooth',block:'center'});
      c.classList.add('target-flash');
      setTimeout(function(){c.classList.remove('target-flash');},1400);}
  }
  /* "Update from notebooks": every collected cell whose notebook is open
     takes that notebook's current copy -- on purpose, never by itself */
  function colUpdate(model){
    var n=0,miss={},seen=0,refs=colRefsOf(model);
    if(!refs.length){
      colToast('There are no notebook cells here to update');return;}
    refs.forEach(function(ref){
      if(cardEl(ref)){var c=colCapture(ref);
        if(c) seen++;
        if(c===true) n++;}
      else miss[splitRef(ref)[0]||'?']=1;
    });
    colRefresh(model.name);
    /* on a canvas, new copies may be taller off screen too, so every box
       is owed a measuring and the canvas settles (THE CANVAS SETTLES) */
    var A=window.SemApp||{};
    var sh=n&&A.shells&&A.shells[colKey(model.name)],cv=sh&&sh._cv;
    if(cv){colStaleAll(cv);if(cv.stale) colSettleSoon(cv);}
    var m=Object.keys(miss);
    colToast(n?('Updated '+n+' cell'+(n===1?' from its notebook'
      :'s from their notebooks')+(m.length?('. '+m.join(', ')+' '
        +(m.length===1?'is':'are')+' not open'):''))
      :seen?'Every cell is up to date'
      :('Nothing to update. Open the notebooks these cells came '
        +'from first'));
  }
  /* a tab group's page refreshes a collection by its name */
  window.SemApp.colUpdateNamed=function(nm){
    var m=colModel(nm);
    if(m) colUpdate(m);
    return !!m;
  };
  function colBar(model,it,top){
    var bar=document.createElement('footer');bar.className='col-bar';
    if(it.k==='note') bar.appendChild(colBtn(bic('pen'),'Edit','Write this note',function(){
        var A=window.SemApp||{};
        var sh=A.shells[colKey(model.name)];
        var card=sh&&sh.el.querySelector('#card-col-'+it.id);
        if(card) colEditNote(card,it,model);}));
    /* a text box's Edit, Colour; a shape's Colour, Shape; a picture's
       Title (64d) */
    if(colIsFurn(it)) colFurnDoorsOn(bar,model,it);
    else if(top){
      bar.appendChild(colBtn(bic('newnote'),'Note','Add a note under this',function(){colAddNote(model,it.id);}));
      if(it.k==='cell'){
        /* a notebook's own Markdown note has no code behind it */
        if(!(it.meta&&it.meta.note==='1'))
        bar.appendChild(colBtn(bic('code'),'Code','Add the code behind '
          +'this item, underneath',function(){
            colAttachCode(model,it);}));
        bar.appendChild(colBtn(bic('link'),'Link a cell','Add a cell of an open notebook under this',function(){
            colLinkCell(model,it);}));
      }
    }
    /* on the canvas, every box's own animations (64d) */
    if(top&&colIsCanvas(model)) colAnimDoor(bar,model,it);
    /* ...and what you say while it is on screen (64c) */
    if(top&&colIsCanvas(model)) colSayDoor(bar,model,it);
    var sp=document.createElement('span');sp.className='col-bar-sp';
    bar.appendChild(sp);
    /* Earlier and Later move it in the reading order, the one the outline
       reads and a presentation made from the collection follows: one name
       in the feed and on the canvas. On the canvas a box's place is where
       you drag it, so there they change only its order, and say so. In the
       feed, and under a box, the order is the column: it moves up or down. */
    if(top&&colIsCanvas(model)){
      bar.appendChild(colBtn(bic('up'),'Earlier','Move this item up the reading order',
        function(){colMove(model,it.id,-1);}));
      bar.appendChild(colBtn(bic('down'),'Later','Move this item down the reading order',
        function(){colMove(model,it.id,1);}));
    } else {
      bar.appendChild(colBtn(bic('up'),'Earlier','Move this item up',function(){colMove(model,it.id,-1);}));
      bar.appendChild(colBtn(bic('down'),'Later','Move this item down',function(){colMove(model,it.id,1);}));
    }
    bar.appendChild(colBtn(bic('exit'),'Remove','Take this item out of the '
      +'collection',function(){
        colRemove(model,it.id);},'col-rm'));
    return bar;
  }
  function colItemEl(model,it,top){
    var card=colIsFurn(it)?colFurnCard(it,model)
      :it.k==='note'?colNoteCard(it,model):colCellCard(it);
    card.appendChild(colBar(model,it,top));
    if(!top) card.classList.add('col-att');
    return card;
  }
  function colUnderWords(list){
    var notes=list.filter(function(u){return u.k==='note';}).length;
    var cells=list.length-notes,w=[];
    if(notes) w.push(notes+' note'+(notes===1?'':'s'));
    if(cells) w.push(cells+' cell'+(cells===1?'':'s'));
    return w.join(', ');
  }
  function colRender(sh,model){
    var A=window.SemApp||{};
    var el=sh.el,name=model.name;
    sh.title=name;
    colNudgeFlushAll();
    var items=model.items||[];
    var canvas=colIsCanvas(model);
    el.classList.toggle('col-on-canvas',canvas);
    var srcs={};
    colRefsOf(model).forEach(function(r){srcs[splitRef(r)[0]||'?']=1;});
    var nsrc=Object.keys(srcs);
    /* the rail: one row per item, as a notebook's outline has */
    var rail=el.querySelector('.rail');rail.innerHTML='';
    var rh=document.createElement('div');rh.className='railhead';
    var rt=document.createElement('h1');rt.className='railtitle';
    rt.textContent=name;
    var rm=document.createElement('div');rm.className='railmeta';
    rm.textContent=items.length+' item'+(items.length===1?'':'s')
      +(nsrc.length?(', from '+nsrc.join(', ')):'');
    rh.appendChild(rt);rh.appendChild(rm);rail.appendChild(rh);
    var nav=document.createElement('nav');nav.className='nav';
    nav.setAttribute('aria-label','Collection');
    items.forEach(function(it){
      var a=document.createElement('a');
      a.className='navitem '+(it.k==='pic'?'k-figure'
        :colIsFurn(it)?'k-'+it.k:it.k==='note'?'k-note'
        :((it.meta||{}).cls||'').split(' ').filter(function(c){
          return /^k-/.test(c);})[0]||'k-code');
      a.href='#card-col-'+it.id;a.dataset.col=it.id;
      var d=document.createElement('span');d.className='dot';
      var t=document.createElement('span');t.className='navitem-t';
      t.textContent=colTitleOf(it,true);
      a.appendChild(d);a.appendChild(t);nav.appendChild(a);
    });
    /* through the one function that brings a box into view, so the feed
       scrolls to the card and the canvas travels to its box */
    nav.addEventListener('click',function(e){
      var a=e.target.closest?e.target.closest('.navitem'):null;
      if(!a) return;
      e.preventDefault();
      /* while the canvas plays, a row brings in every box up to its own,
         and the view goes to it */
      if(colPlaying(sh)) colPlayGo(sh,'to',a.dataset.col);
      else colBringIntoView(name,a.dataset.col);
    });
    rail.appendChild(nav);
    /* the feed, or the canvas */
    var content=el.querySelector('.content');content.innerHTML='';
    var head=document.createElement('div');
    head.className='tracetab-head col-head'+(canvas?' col-head-c':'');
    var h=document.createElement('h2');h.className='tracetab-t';
    h.textContent=name;
    h.title='Double-click to rename';
    h.addEventListener('dblclick',function(){colRename(model);});
    /* the count, and what it is from: two parts, so the canvas's head can
       show the count whole or not at all (app.css) */
    var sub=document.createElement('span');sub.className='tracetab-sub';
    if(!canvas) sub.appendChild(document.createTextNode('Collection: '));
    var sn=document.createElement('span');sn.className='col-n';
    sn.textContent=items.length
      ?(items.length+' item'+(items.length===1?'':'s')):'empty';
    sub.appendChild(sn);
    if(items.length&&nsrc.length){
      var sf=document.createElement('span');sf.className='col-from';
      sf.textContent=' from '+nsrc.join(', ');sub.appendChild(sf);
    }
    var tools=document.createElement('div');tools.className='col-tools';
    tools.appendChild(colLayoutPair(model));
    if(canvas) colCanvasTools(tools,sh);
    tools.appendChild(colBtn(bic('newnote'),'Add a note',canvas?'Add a note where you are looking'
        :'Add a note at the end',function(){colAddNote(model,null);}));
    colFurnDoors(tools,model);
    tools.appendChild(colBtn(bic('link'),'Add a cell','Add a cell of an open notebook',function(){
        colPick('Add a cell to “'+name+'”',function(stem,card){
          var o=colItemFromCard(stem,card); if(!o) return;
          var n=colAdd(name,[o]);
          colToast(n?('Added “'+o.title+'”'):'Already in this collection');
          /* on the canvas it is placed below everything, which may be far
             from where you are, so the view goes to it */
          if(n) colShowWhenPlaced(name,o.id);
        });}));
    tools.appendChild(colBtn(bic('reload'),'Update from notebooks','Read every cell again from its notebook',function(){
        colUpdate(colModel(name)||model);}));
    tools.appendChild(colBtn(bic('pen'),'Rename','',function(){colRename(model);}));
    cpsTools(tools,model);
    head.appendChild(h);head.appendChild(sub);
    head.appendChild(tools);
    content.appendChild(head);
    var cv=canvas?colCanvasBuild(sh,model):null;
    if(!cv) colCanvasDrop(sh);
    /* what rides what (colBoxStyle moves a rider with its host), and the
       cells' own notebook sections for the Filters' Apply to, asked again
       now the items may have changed */
    if(cv) cv.ride=colRideMap(model);
    sh.secList=function(){return colSecList(model);};
    if(A.invalidateSids) A.invalidateSids();
    var sec=document.createElement('section');
    sec.className='section col-sec';sec.dataset.sec='col';
    sec.id='sec-col';
    /* a text box or a shape is never a card the Filters hide: the section
       stays on show for them when every card in it is hidden (app.js) */
    if(items.some(colIsFurn)) sec.setAttribute('data-keep','');
    if(!items.length){
      var empty=document.createElement('div');empty.className='col-empty';
      empty.innerHTML='<b>Nothing collected yet.</b> Press <b>'
        +bic('collect')+' Collect</b> on a notebook cell.';
      sec.appendChild(empty);
    }
    items.forEach(function(it){
      var g=document.createElement('div');g.className='col-group';
      g.dataset.col=it.id;
      /* on the canvas the group is a box: placed, sized, and holding its
         card and its drawer in a frame that clips and scrolls when it has a
         height of its own */
      var host=g;
      if(cv){
        g.className='col-group col-box';
        g.tabIndex=0;g.setAttribute('role','group');
        g.setAttribute('aria-label',colTitleOf(it,true)+', arrow keys '
          +'move this box, Ctrl+arrow keys resize it');
        host=document.createElement('div');host.className='col-box-in';
        g.appendChild(host);
        var grip=document.createElement('span');grip.className='col-grip';
        grip.title='Drag to resize. Double-click to fit';
        g.appendChild(grip);
        /* a text box or shape is its face, and one riding a box is drawn
           over it; a box with animations of its own says so */
        g.classList.toggle('col-fxbox',colIsFurn(it));
        g.classList.toggle('col-shbox',it.k==='shape');
        g.classList.toggle('col-rider',!!cv.ride.host[it.id]);
        g.classList.toggle('col-own-anim',!!(it.anim||it.motion||it.out));
        colBoxStyle(cv,g,it);
        cv.boxes[it.id]=g;
      }
      var el=colItemEl(model,it,true);
      host.appendChild(el);
      if(cv&&colIsFurn(it)) colFurnBarOut(g,el);
      if(it.under&&it.under.length){
        var u=document.createElement('div');u.className='col-under';
        var open=!it.fold;
        var fb=document.createElement('button');fb.type='button';
        fb.className='col-fold';
        fb.setAttribute('aria-expanded',open?'true':'false');
        fb.innerHTML='<span class="chev">›</span><span></span>';
        fb.querySelector('span:last-child').textContent='Linked: '
          +colUnderWords(it.under);
        fb.title=open?'Fold away what is linked under this'
          :'Show what is linked under this';
        fb.addEventListener('click',function(e){
          e.stopPropagation();
          if(it.fold) delete it.fold; else it.fold=1;
          colCommit(model);
        });
        var ub=document.createElement('div');ub.className='col-under-body';
        ub.hidden=!open;
        it.under.forEach(function(x){ub.appendChild(colItemEl(model,x,false));});
        u.appendChild(fb);u.appendChild(ub);
        host.appendChild(u);
      }
      sec.appendChild(g);
    });
    if(cv){
      cv.plane.appendChild(sec);
      content.appendChild(cv.view);
      if(cv.ro) Object.keys(cv.boxes).forEach(function(id){
        cv.ro.observe(cv.boxes[id]);});
    } else content.appendChild(sec);
    /* the document side's own wiring: code toggles, figure zoom, plots */
    if(A.wireCardBehaviors) A.wireCardBehaviors(sec,colKey(name));
    if(A.activateOutputs) A.activateOutputs(sec,true);
    /* through the page's typesetter (jvMath); on the canvas, maths set
       after it was drawn is a change in its box (WHAT CHANGED) */
    typeset(sec);
    /* drawn again while it plays, it plays on from where it was (the feed
       drawn instead ends it) */
    colPlayDrawn(sh,cv);
    /* what this shell was drawn from (colShow's way back) */
    sh._colDrawn={model:model,view:deckViewGen,sig:colDrawSig(model)};
  }
  function colRename(model){
    askText({title:'Rename collection',value:model.name,ok:'Rename',
      check:renameCheck(model.name)},
      function(v){
        v=String(v==null?'':v).trim();
        if(!v||v===model.name) return;
        var old=model.name;
        if(!(pres&&pres.name===old)) openCollection(old);
        /* the canvas's view is kept under the name before the name moves
           (renameRememberedPresentation carries it across) */
        var A=window.SemApp||{};
        var osh=A.shells&&A.shells[colKey(old)];
        if(osh&&osh._cv) colViewKeep(osh._cv);
        if(renamePresentation(v)){
          colClose(colKey(old));
          openCollection(v);
        }
      });
  }
  /* ---- The canvas ----
     A collection can be laid out as an endless canvas instead of a feed,
     scrolled in both directions, with boxes placed and sized freely.

     The choice is the collection's own `layout`: absent is the feed
     above, 'canvas' is this, set with the Feed | Canvas pair at its head
     as one undoable change and one render. Every top-level item is then a
     box at its `box` {x, y, w, h}: CSS px on a plane at 100%, with no h
     for a box as tall as its content (what is linked under it rides inside,
     its drawer folding in the box). Boxes are kept when you go back to the
     feed, which ignores them. The order of `items` is still the reading
     order (the outline's, and a presentation's): Earlier and Later change
     it, dragging never does.

     The view is its own scroll viewport filling the window under the head
     (no page scroll), holding a spacer sized to the boxes' extent plus a
     viewport of room right and below, so it grows as things are placed
     further out. A box dropped past the left or top edge shifts every box
     back to the margin, with the scroll moved in the same frame so nothing
     on screen jumps. The plane is zoomed by a transform, not by CSS zoom:
     under `zoom` a Plotly figure's hover misses the point under the
     pointer (it reads its own pixels unzoomed against a zoomed pointer),
     while plotly.js already undoes an ancestor's transform. A transform
     does not size what it scales, which is the spacer's job. The zoom and
     scroll are a viewer's convenience, not the document: they are kept per
     collection in this browser (colViewKey), never in the model, and never
     an edit.

     Speed: a move or a resize never redraws the collection. The model and
     that one box's style change in place, and colSaveQuiet marks it,
     records the undo step and tells colShow it is drawn. While a box is
     dragged only a held transform changes (colHold), once a frame, with
     nothing read after the press. A zoom step is one held transform and
     the spacer's size. Placing what has no box is one measure pass (every
     read, then every write), and a box off screen skips its rendering, as
     a card in the feed does. */
  /* COL_ZFIT: how far Fit all may zoom out to show every box, past the
     20% the buttons and the wheel stop at */
  var COL_W=464,COL_GAP=24,COL_M=24,COL_SNAP=8,COL_ZMIN=0.2,COL_ZMAX=2,
    COL_ZFIT=0.05;
  /* how tall a new note is taken to be while it finds its place (its
     card, the editor and the bar at 100%): it is measured once drawn */
  var COL_NOTE_H=280;
  /* how many boxes in view are measured per task: at Fit all every box is
     in view, and measuring them all at once blocks a task for hundreds of
     milliseconds */
  var COL_VIEWN=4;
  /* how many boxes are placed per task once the first viewful is. A box
     measured to be placed is drawn for the first time, which is expensive,
     so one per task keeps each task short. */
  var COL_PLACEN=1;
  var COL_ZSTEPS=[0.2,0.25,0.33,0.5,0.67,0.8,1,1.25,1.5,1.75,2];
  /* the attributes that can change how tall something in a box is (WHAT
     CHANGED): a class (the Filters, a fold), a codewrap's data-open (the
     Code filter's On and Fold), data-math (an equation typeset), and
     what sizes an element of itself */
  var COL_SIZERS=['class','style','hidden','open','data-open','data-math',
    'src','srcset','width','height','rows','cols','colspan','rowspan'];
  var COL_LIFT='0 18px 50px rgba(0,0,0,.35)';
  function colIsCanvas(model){return !!(model&&model.layout==='canvas');}
  function colSnap(v,free){
    return free?Math.round(v):Math.round(v/COL_SNAP)*COL_SNAP;}
  function colClamp(v,lo,hi){return Math.max(lo,Math.min(hi,v));}
  function colItemById(model,id){
    var hit=null;
    (model.items||[]).forEach(function(it){if(it.id===id) hit=it;});
    return hit;
  }
  /* ---- How tall a box is ----
     Used for placing, the extent, Fit all, travelling to a box and the
     PASS (below): its own h, or what it measured (a box the filters hide
     measures nothing, and is not placed until it shows: colPlacePending).
     A box off screen skips its cards' rendering, as the feed's cards do,
     and is then as tall as the browser last drew it, or, never drawn
     since the page loaded, 300px of placeholder a card. So a height is
     taken only from a box drawn in full to be measured (colMeasure):
     cv.hts holds it, cv.real names the ones measured, and what was
     measured is kept with the view in this browser. A box whose content
     may have changed since is owed a measuring (cv.stale, what CHANGED),
     and is measured before anything is decided from it (THE CANVAS
     SETTLES). */
  function colHt(cv,it){return (it.box&&it.box.h)||cv.hts[it.id]||200;}
  /* whether a box's cards are skipping their rendering (off screen), in
     which case what the browser says of its height is what it last drew,
     not news. A card the Filters hide is not skipped, it is gone, so only
     its cards that show are asked. Every one of them is asked: a box half
     in view is drawn where it is in view, and what changes there is news. */
  function colSkipped(g){
    /* which show, by their class (colCards): checkVisibility() without
       the option forces the style of a subtree the browser is skipping,
       55-69ms a switch at 4x, profiled */
    var cs=colCards(g);
    function sk(c){
      var e=c.firstElementChild;
      return !!(e&&e.checkVisibility
        &&!e.checkVisibility({contentVisibilityAuto:true}));
    }
    return !!cs.length&&cs.every(sk);
  }
  /* a box's cards that show: its own, and those linked under it while
     its drawer is open (one the Filters hide is gone, not skipped) */
  function colCards(g){
    var host=g.firstChild,out=[];
    var a=host&&host.firstChild,b=host&&host.lastChild;
    function on(c){return !!(c&&c.classList)
      &&!c.classList.contains('is-hidden')
      &&!c.classList.contains('filtered-out');}
    if(on(a)) out.push(a);
    if(b&&b!==a&&b.classList.contains('col-under')){
      var ub=b.lastChild;
      if(ub&&!ub.hidden)
        for(var c=ub.firstElementChild;c;c=c.nextElementSibling)
          if(on(c)) out.push(c);
    }
    return out;
  }
  /* an item, as far as what its box holds goes: all of it but the box */
  function colItemSig(it){
    /* where it rides is where it is, as its box is */
    return JSON.stringify(it,function(k,v){
      return (k==='box'||k==='on')?undefined:v;});
  }
  /* ---- the view, kept in this browser ----
     The zoom, the scroll, and each box's height as last drawn (above),
     with the filters it was drawn under (f, colFiltersSeen): one owed a
     measuring is not kept. */
  function colViewKey(name){return 'jv-colview:'+SCOPE+':'+name;}
  function colViewGet(name){
    try{
      var v=JSON.parse(localStorage.getItem(colViewKey(name))||'null');
      if(v&&colFin(v.z)&&colFin(v.x)&&colFin(v.y)) return v;
    }catch(e){}
    return null;
  }
  function colViewKeep(cv){
    clearTimeout(cv.vT);cv.vT=null;
    var h={},st=cv.stale||{};
    cv.model.items.forEach(function(it){
      var v=cv.hts[it.id];
      if(cv.real[it.id]&&!(it.id in st)&&colFin(v)&&v>0)
        h[it.id]=Math.round(v);});
    var o={z:+cv.z.toFixed(3),x:Math.round(cv.sx),y:Math.round(cv.sy),h:h};
    if(cv.fsig!=null) o.f=cv.fsig;
    try{localStorage.setItem(colViewKey(cv.name),JSON.stringify(o));}
    catch(e){}
  }
  function colViewSoon(cv){
    clearTimeout(cv.vT);
    cv.vT=setTimeout(function(){colViewKeep(cv);},300);
  }
  /* a renamed collection takes its view with it; a deleted one leaves
     none behind (renameRememberedPresentation and
     forgetRememberedPresentation, 10-decks.js) */
  function colViewMove(a,b){
    try{
      var v=localStorage.getItem(colViewKey(a));
      if(v!=null){localStorage.setItem(colViewKey(b),v);
        localStorage.removeItem(colViewKey(a));}
    }catch(e){}
    if(colStack[a]){colStack[b]=colStack[a];delete colStack[a];}
  }
  function colViewForget(name){
    var A=window.SemApp||{};
    var sh=A.shells&&A.shells[colKey(name)];
    if(sh&&sh._cv){clearTimeout(sh._cv.vT);sh._cv.vT=null;}
    try{localStorage.removeItem(colViewKey(name));}catch(e){}
    delete colStack[name];
  }
  /* the stacking you gave the boxes by pressing them: for the session,
     never the order */
  var colStack={},colZTop=10;
  /* the z a pressed box is given -- written with what the press does
     (held while it is dragged, set when it is let go), so the press
     itself restyles nothing */
  function colFrontZ(cv,box){
    var st=colStack[cv.name]||(colStack[cv.name]={}),id=box.dataset.col;
    if(st[id]!==colZTop) st[id]=++colZTop;
    return st[id];
  }
  function colFront(cv,box){
    var z=String(colFrontZ(cv,box));
    if(box.style.zIndex!==z) box.style.zIndex=z;
    /* what rides it stays over it */
    colRideBoxes(cv,box.dataset.col).forEach(function(x){colFront(cv,x[0]);});
  }
  function colBoxStyle(cv,g,it){
    /* a box that rides another is where its host is, and has no place
       while its host has none (colRideSync) */
    var placed=colRideSync(cv,it);
    var b=it.box,s=g.style;
    if(b&&placed){
      g.classList.remove('col-unplaced');
      s.left=b.x+'px';s.top=b.y+'px';s.width=b.w+'px';
      s.height=b.h?b.h+'px':'';
    } else {s.width=(b?b.w:COL_W)+'px';g.classList.add('col-unplaced');}
    g.classList.toggle('col-hset',!!(b&&b.h));
    var st=colStack[cv.name]||{},hh=cv.ride&&cv.ride.host[it.id];
    /* a rider stays over a host you pressed before it came to ride it */
    if(hh&&st[hh.id]&&!(st[it.id]>st[hh.id])){
      st[it.id]=++colZTop;colStack[cv.name]=st;}
    var zi=st[it.id];
    if(zi) s.zIndex=String(zi);
    /* ...and what rides this box goes with it, wherever it went */
    colRideBoxes(cv,it.id).forEach(function(x){colBoxStyle(cv,x[0],x[1]);});
  }
  /* ---- A style held by an animation that does not move ----
     Every element of the page re-resolves its own --cyan from the accent
     it inherits (core.css, `*{--cyan:var(--accent)}`), so a change to an
     element's own style restyles everything inside it: one inline
     transform on the plane restyled thousands of elements. A value an
     animation holds is applied to that element alone, so the plane's zoom,
     and a box's place and size while it is dragged, are held this way: an
     animation of one value to itself, filled forwards, whose keyframes are
     set again for each new value. Where the browser has no Web Animations
     the inline style does it, more slowly. */
  function colHold(el,props){
    if(!el.animate){
      el.__jvHeld=Object.keys(props);
      el.__jvHeld.forEach(function(k){el.style[k]=props[k];});
      return;
    }
    var an=el.__jvHold;
    if(an&&an.effect&&an.effect.setKeyframes){
      an.effect.setKeyframes([props,props]);return;}
    el.__jvHold=el.animate([props,props],{duration:1,fill:'forwards'});
  }
  function colHoldOff(el){
    if(el.__jvHeld){
      el.__jvHeld.forEach(function(k){el.style[k]='';});el.__jvHeld=null;}
    var an=el.__jvHold; if(!an) return;
    el.__jvHold=null;
    try{an.cancel();}catch(e){}
  }
  /* ---- building it ---- */
  function colCanvasDrop(sh,again){
    var cv=sh&&sh._cv; if(!cv) return;
    /* a press still held on a canvas being drawn again is let go,
       unmoved (its listeners are on the document) */
    if(cv.letGo) cv.letGo();
    if(cv.ro) cv.ro.disconnect();
    /* what changed since it was drawn, to the last record (colChanged) */
    if(cv.mo){colChanged(cv,cv.mo.takeRecords());cv.mo.disconnect();}
    clearTimeout(cv.sT);
    if(cv.pio) cv.pio.disconnect();
    clearTimeout(cv.pT);
    if(cv.vT) colViewKeep(cv);
    if(cv.raf) cancelAnimationFrame(cv.raf);
    clearTimeout(cv.dT);
    /* and what is owed a measuring: a drawing again measures it (THE
       CANVAS SETTLES), or a box that grew just before would be believed
       the height it had */
    sh._colKnow={hts:cv.hts,real:cv.real,stale:cv.stale||null,
      /* and what the heights were measured from (colCanvasBuild), and
         the boxes you moved that the canvas has not settled round yet */
      fsig:cv.fsig,isig:cv.isig,vgen:cv.vgen,hw:cv.hw,chg:cv.chg||null,
      hold:cv.hold||null};
    sh._cv=null;
    if(!again) colGutter();   /* drawn again at once: it stays as it is */
  }
  function colCanvasBuild(sh,model){
    /* a redraw keeps the view it had, and what it knew of the boxes; a
       first drawing takes the view, and the heights, this browser kept */
    var old=sh._cv,kept=old?null:colViewGet(model.name);
    /* what changed in it since it was drawn, to the last record */
    if(old&&old.mo) colChanged(old,old.mo.takeRecords());
    var z=old?old.z:(kept?colClamp(kept.z,COL_ZFIT,COL_ZMAX):1);
    var sx=old?old.sx:(kept?Math.max(0,kept.x):0);
    var sy=old?old.sy:(kept?Math.max(0,kept.y):0);
    var know=old||sh._colKnow||null;
    var hts=know?know.hts:{},real=know?know.real:{},
      stale=know&&know.stale||null,
      fsig=know?know.fsig:null,hw=know&&know.hw||{};
    /* what this browser kept, when nothing on this page knew more: the
       heights to draw the canvas with, each owed a measuring all the same
       -- what a cell's copy is read from, and a figure drawn live or kept,
       may not be what it was when they were measured (WHAT CHANGED) */
    if(!know&&kept){
      if(kept.h&&typeof kept.h==='object')
        Object.keys(kept.h).forEach(function(id){
          var v=kept.h[id];
          if(colFin(v)&&v>0&&v<1e5){hts[id]=v;real[id]=1;
            (stale||(stale={}))[id]=1;}});
      if(typeof kept.f==='string') fsig=kept.f;
    }
    /* What changed while it was not drawn. A box is owed a measuring
       (cv.stale), which the first showing does (colCanvasSettle), when its
       item is not what it was when it was measured (a note undone, a
       drawer folded), its width is not the one it was drawn at, its cell's
       copy is read from somewhere new (deckViewGen: a notebook opened,
       reloaded or closed), or it changed after it was drawn (cv.chg,
       colChanged: drawn again, it is as its item and the Filters make it,
       not as it was measured). The Filters are compared when it is shown
       (colFiltersSeen). */
    var vgen=deckViewGen,isig={};
    model.items.forEach(function(it){
      var s=colItemSig(it),id=it.id,b=it.box;isig[id]=s;
      /* a placed box never measured -- an undo brought it back, say --
         is no height to decide from: it is measured too */
      if(!real[id]){if(b&&!b.h) (stale||(stale={}))[id]=1;return;}
      if(!know) return;
      if((it.k==='cell'&&know.vgen!==vgen)||(know.isig&&know.isig[id]!==s)
         ||(b&&!b.h&&hw[id]&&hw[id]!==b.w+'px')||(know.chg&&know.chg[id]))
        (stale||(stale={}))[id]=1;
    });
    colCanvasDrop(sh,true);
    colSbwMeasure();
    var view=document.createElement('div');view.className='col-view';
    view.tabIndex=0;view.setAttribute('role','region');
    view.setAttribute('aria-label','The canvas of '+model.name+': scroll '
      +'it both ways, or drag where there is no box. The arrow keys pan '
      +'it; Ctrl+wheel zooms');
    var space=document.createElement('div');space.className='col-space';
    var plane=document.createElement('div');plane.className='col-plane';
    view.appendChild(space);view.appendChild(plane);
    var cv={sh:sh,model:model,name:model.name,view:view,space:space,
      plane:plane,boxes:{},hts:hts,real:real,
      stale:stale,fsig:fsig,isig:isig,vgen:vgen,hw:hw,chg:null,
      hold:know&&know.hold||null,pick:old&&old.pick||null,
      z:z,sx:sx,sy:sy,vw:0,vh:0,pw:-1,ph:-1,zW:0,ro:null,raf:0,vT:null,
      g:null,zlab:sh._colZlab||null};
    colHold(plane,{transform:'scale('+z+')'});
    /* What changed, as it changes: a drawn box seen at another size (this
       observer), or anything inside a box added, taken away or restyled in
       a way that sizes it (the next observer), such as the Filters, Show
       code, Its code, a note written or linked, maths typeset or a figure
       drawn live. That marks the box owed a measuring, and the canvas
       settles once nothing has changed for a moment (THE CANVAS
       SETTLES). */
    if(window.ResizeObserver){
      cv.ro=new ResizeObserver(function(es){
        var ext=false,ch=false;
        es.forEach(function(en){
          var t=en.target;
          if(t===view){
            cv.vw=en.contentRect.width;cv.vh=en.contentRect.height;
            /* its own scrollbar: as wide as the window's (colSbw) */
            var vb=en.borderBoxSize&&en.borderBoxSize[0];
            if(vb) colSbw(vb.inlineSize-cv.vw);
            ext=true;return;
          }
          var bs=en.borderBoxSize&&en.borderBoxSize[0];
          var hh=Math.round(bs?bs.blockSize:en.contentRect.height);
          var id=t.dataset.col;
          /* (a box being written in stands in front of the rest and
             pushes nothing: its editor is not its size) */
          if(!hh||hh===cv.hts[id]||t.classList.contains('col-hset')
             ||t.classList.contains('col-editing')
             ||t===cv.wg) return;   /* half drawn: measured when done */
          /* set aside off screen, it is the size it was last drawn at:
             nothing new -- but a box with no height at all takes it,
             to be measured */
          if(colSkipped(t)){
            if(cv.hts[id]) return;
            cv.hts[id]=hh;ext=true;
          }
          (cv.stale||(cv.stale={}))[id]=1;ch=true;
        });
        if(sh._cv!==cv) return;
        if(ch) colSettleSoon(cv);
        if(ext) colExtent(cv);
      });
      cv.ro.observe(view);
    }
    if(window.MutationObserver){
      cv.mo=new MutationObserver(function(rs){
        if(colChanged(cv,rs)) colSettleSoon(cv);});
      cv.mo.observe(plane,{subtree:true,childList:true,attributes:true,
        attributeOldValue:true,attributeFilter:COL_SIZERS});
      /* Text size and figure size are the shell's own --mdscale and --fzall
         (syncShellSizes, app.js), outside the plane, and the Filters'
         signature carries both. A change of the shell's style is a change
         of the heights everything was measured under (colFiltersSeen), on
         the canvas or when it is shown again. */
      cv.mo.observe(sh.el,{attributes:true,attributeFilter:['style']});
    }
    colCanvasWire(cv);
    colPlayWire(cv);
    colPickWire(cv);
    sh._cv=cv;
    if(cv.zlab) colZoomLabel(cv);
    return cv;
  }
  /* What changed in the plane (the observer above): each box that anything
     in it was added to, taken from or restyled in is owed a measuring, and
     is marked changed since it was drawn (cv.chg). Drawn again, its content
     is what its item and the Filters make of it, not what was measured. An
     attribute written as it was is no change: the Filters, applied again,
     write every code fold's data-open as it stands. A change of the
     shell's own style (Text size, Figure size) is a change of the Filters'
     signature (colFiltersSeen). Returns true when anything is owed. */
  function colChanged(cv,rs){
    var sh=cv.sh,ch=false;
    rs.forEach(function(r){
      var t=r.target;
      if(t===sh.el){
        if(sh._cv===cv&&colFiltersSeen(cv)) ch=true;
        return;
      }
      /* inside a drawing: nothing there changes how tall the drawing is
         (a live figure redraws its hover there as the pointer moves) */
      if(t.ownerSVGElement) return;
      if(r.type==='attributes'&&t.getAttribute
         &&r.oldValue===t.getAttribute(r.attributeName)) return;
      var b=t.closest&&t.closest('.col-box');
      if(b&&b!==t){
        var id=b.dataset.col;
        (cv.stale||(cv.stale={}))[id]=1;(cv.chg||(cv.chg={}))[id]=1;
        ch=true;
      }
    });
    return ch;
  }
  /* on screen: measured, the view put back, and what has no box placed
     (colPlacePending) */
  function colCanvasSettle(sh){
    var cv=sh&&sh._cv;
    if(!cv||sh.el.hidden||!cv.view.isConnected) return;
    cv.vw=cv.view.clientWidth;cv.vh=cv.view.clientHeight;
    if(!cv.vw) return;
    /* what changed while it was not on screen is owed a measuring now:
       the Filters (colFiltersSeen), and what its drawing found changed
       (colCanvasBuild) */
    colFiltersSeen(cv);
    /* a box goes with its top card, and one shown again is measured with
       the rest (what has no place yet is placed below, colPlacePending) */
    colGoneSync(sh);
    colZoomLabel(cv);
    /* what is owed, the boxes in view first -- before this is drawn --
       and the rest a few at a time; then the PASS */
    colSettle(cv);
    colExtent(cv);
    colScrollTo(cv,cv.sx*cv.z,cv.sy*cv.z);
    colGutter();
    colPlacePending(cv);
    colLivePlots(cv);
    if(cv.pq&&cv.pq.length) colPlotPump(cv);
  }
  /* ---- What changed while it was not watched ----
     Off screen nothing watches a canvas, so a change to the Filters while
     the collection shows its feed would leave stale heights when the
     canvas is shown again. The Filters a canvas's heights were measured
     under therefore go with them (cv.fsig, and the view kept in this
     browser). A canvas shown under other Filters, or drawn again from
     items or copies that changed (colCanvasBuild), owes every box it
     believed a measuring, which its first showing does. */
  function colFiltersSeen(cv){
    var A=window.SemApp||{};
    if(!A.filterSig) return false;
    var f=A.filterSig(colKey(cv.name)),was=cv.fsig;
    if(f===was) return false;
    cv.fsig=f;
    if(was==null) return false;   /* nothing known to differ from */
    colStaleAll(cv);
    return true;
  }
  /* every box is owed a measuring; one that cannot be measured now (gone,
     not placed, sized by hand) is known for real no longer (colStaleNext) */
  function colStaleAll(cv){
    var st=cv.stale||(cv.stale={});
    cv.model.items.forEach(function(it){
      if(cv.boxes[it.id]) st[it.id]=1;});
    if(!Object.keys(st).length) cv.stale=null;
  }
  /* What draws every box's content anew with nothing in the page changing:
     a font arriving, the browser's own zoom. Every canvas is owed a
     measuring, settled now if it is on screen and when it is shown if not.
     On screen, the boxes in view are drawn and the ResizeObserver sees
     what changed in them, which is owed a measuring too. MathJax's own
     fonts (MJX...) draw nothing but its maths, so they owe only the boxes
     with maths in them. */
  function colRedrawn(e){
    var A=window.SemApp||{},fs=e&&e.fontfaces||[];
    var mj=fs.length>0&&fs.every(function(f){
      return /^["']?MJX/.test(f.family);});
    /* The window changing size. An output is capped at 62% of the window's
       height (core.css), so a box with a long one is as tall as the window
       says. When the window is made taller, a box off screen grows
       unseen and covers the next. Every box is owed a measuring, in view
       too, since one half in view is drawn only there. */
    var every=!!(e&&e.resized);
    (A.cols||[]).forEach(function(key){
      var sh=A.shells&&A.shells[key],cv=sh&&sh._cv;
      /* a canvas not drawn now (its feed shows) is drawn again from what
         it knew: every height it knew is owed a measuring then */
      var kn=!cv&&sh&&sh._colKnow;
      if(kn){
        if(!mj) Object.keys(kn.real||{}).forEach(function(id){
          (kn.stale||(kn.stale={}))[id]=1;});
        return;
      }
      if(!cv) return;
      var all=every||sh.el.hidden;
      cv.model.items.forEach(function(it){
        var g=cv.boxes[it.id];
        if(!g||(!all&&colOnScreen(cv,it))) return;
        if(mj&&!g.querySelector('mjx-container')) return;
        (cv.stale||(cv.stale={}))[it.id]=1;});
      if(cv.stale) colSettleSoon(cv);
    });
  }
  /* the window's size and the browser's zoom, as one string */
  function colWinSize(){
    return window.innerWidth+'x'+window.innerHeight+'@'+window.devicePixelRatio;}
  /* what drawing a canvas, or filtering what was just drawn, changed is
     not a change: it is measured as it is placed and settled */
  function colStaleDrop(sh){
    var cv=sh&&sh._cv; if(cv&&cv.mo) cv.mo.takeRecords();
  }
  /* ---- Placing what has no box ----
     A viewful is placed first and the rest behind it. A box with no place
     is not laid out at all (col-unplaced is display:none). Its pictures
     are fetched (they are lazy, and a figure has no height until it has
     arrived), and boxes are then measured and placed a chunk at a time in
     item order: two rows of columns first, which fill the view, then
     COL_PLACEN boxes a task, each chunk one read pass and then its writes.
     The masonry's column bottoms carry from chunk to chunk, so the result
     is exactly the one pass's. A box the filters hide is not placed:
     measured, it is nothing, and it would be given 200px and sit on the
     next one once it showed. It is placed when it first shows
     (colGoneSync). What is placed is kept quietly, as part of the change
     that drew it (colAdoptPlaced). */
  function colPending(cv){
    var R=cv.ride;
    return cv.model.items.filter(function(it){
      var g=cv.boxes[it.id];
      /* one that rides is placed with its host (colBoxStyle) */
      return !it.box&&g&&!g.classList.contains('col-gone')
        &&!(R&&R.host[it.id]);});
  }
  function colPlacePending(cv){
    var sh=cv.sh;
    if(cv.placing) return;   /* the chain under way picks it up */
    var todo=colPending(cv);
    if(!todo.length) return;
    /* nothing placed yet: once all are, they fill the view (colFillView) */
    var fresh=!cv.model.items.some(function(it){return !!it.box;});
    cv.placing=true;
    /* every picture of what is waiting starts to arrive now */
    todo.forEach(function(it){
      $$('img',cv.boxes[it.id]).forEach(function(im){
        if(im.loading==='lazy') im.loading='eager';});
    });
    var P=colPlaceStart(cv,todo,false),n=2*P.n,total=0;
    function chunk(){
      if(sh._cv!==cv||sh.el.hidden||!cv.view.isConnected){
        cv.placing=false;return;}   /* colAfterDraw starts it again */
      var list=colPending(cv).slice(0,n);
      n=COL_PLACEN;
      if(!list.length){
        cv.placing=false;
        if(total&&fresh) colFillView(cv);
        /* kept, and the canvas worked out with them in it */
        if(total){colAdoptPlaced(cv.model,cv);colSettle(cv);}
        return;
      }
      colImgsReady(list.map(function(it){return cv.boxes[it.id];}),
        function(){
          if(sh._cv!==cv){cv.placing=false;return;}
          list=list.filter(function(it){
            var g=cv.boxes[it.id];
            return !it.box&&g&&!g.classList.contains('col-gone');});
          colMeasure(cv,list.map(function(it){return cv.boxes[it.id];}));
          total+=colPlaceInto(cv,P,list);
          colExtent(cv);
          /* a box something asked to see (Add a cell) is shown once it
             has its place */
          var w=cv.want&&colItemById(cv.model,cv.want);
          if(w&&w.box){cv.want=null;colBringIntoView(cv.name,w.id);}
          setTimeout(chunk,0);
        });
    }
    chunk();
  }
  /* until every picture in these boxes has arrived (a second and a half
     at most): a figure has no height before */
  function colImgsReady(gs,then){
    var wait=[];
    gs.forEach(function(g){$$('img',g).forEach(function(im){
      if(!im.complete) wait.push(im);});});
    if(!wait.length){then();return;}
    var n=wait.length,done=false,tm=setTimeout(fin,1500);
    function fin(){if(done) return;done=true;clearTimeout(tm);then();}
    function one(){if(--n<=0) fin();}
    wait.forEach(function(im){
      im.addEventListener('load',one,{once:true});
      im.addEventListener('error',one,{once:true});
    });
  }
  /* boxes placed while it was drawn are part of the change that drew
     it, not a step of their own: kept quietly, and the undo baseline
     takes them (as histAdoptIds does for a render's minted ids) */
  function colAdoptPlaced(model,cv){
    colNudgeFlushAll();
    colSaveQuiet(model,false);
    if(model===pres&&histSnap!=null) histSnap=histState();
    if(cv) colViewSoon(cv);   /* and the heights it now knows, kept */
  }
  function colAfterDraw(sh){
    colGutter();
    if(!sh||sh.el.hidden||!sh._cv) return;
    colCanvasSettle(sh);
  }
  /* The window's scrollbar gutter is kept for a notebook, so its page does
     not shift when it grows a scrollbar (core.css). A canvas scrolls
     itself and the page under it never does, so while one is the tab on
     screen the gutter goes (app.css, html.col-canvas-on), or it would be an
     empty strip beside the canvas's own scrollbar. Not under the deck,
     which is laid out as it always was (deckIsolate asks again when it
     opens or closes). Written only when it changes, on <html> alone.
     The header keeps its width. Nothing can be drawn in the window's
     gutter while it is kept (a box run into it in the page or fixed, a
     dialog, a popover is cut off at its edge), so to reach the window's
     edge the canvas needs it gone. The header therefore takes the width
     the gutter gave up as padding of its own (app.css: --jv-sbw, a
     scrollbar's width in this browser, measured once, colSbwMeasure), so
     nothing in it moves or is laid out again. So does everything fixed to
     the window's right that can stay open across a switch (Find and the
     Variables pane): each takes the gutter as a margin (app.css), the width
     written on each alone, since on <body> it would restyle the whole
     page. The presenting bar's toggle is not among them: it shows only
     while presenting, with no switch and no scrollbar beside a canvas. */
  var COL_SBW_ON=['.apptop','#docfind','#varspane','#doc-toast'];
  function colGutter(){
    var A=window.SemApp||{};
    var sh=A.active&&A.shells&&A.shells[A.active];
    var deck=document.body.classList.contains('deck-open');
    var on=!!(sh&&sh.collection&&sh._cv&&!sh.el.hidden&&!deck);
    var de=document.documentElement;
    if(de.classList.contains('col-canvas-on')!==on)
      de.classList.toggle('col-canvas-on',on);
    /* and the deck, which never scrolls the page either: the gutter would
       be an empty strip down its right edge (app.css html.deck-on), with
       the header keeping its width as for a canvas */
    if(deck) colSbwMeasure();
    if(de.classList.contains('deck-on')!==deck)
      de.classList.toggle('deck-on',deck);
  }
  /* how wide a scrollbar is here (0 where they lie over the page): once,
     when the first canvas is built -- its tab is not on screen yet, so
     reading it lays out next to nothing -- and again from the canvas's
     own scrollbar when the zoom of the page changes it (the observer in
     colCanvasBuild) */
  var colSbwV=null;
  function colSbw(g){
    g=Math.round(g);
    if(!(g>0)||g===colSbwV) return;
    colSbwV=g;
    COL_SBW_ON.forEach(function(q){
      var t=$(q); if(t) t.style.setProperty('--jv-sbw',g+'px');});
  }
  function colSbwMeasure(){
    if(colSbwV!=null||!document.body) return;
    var d=document.createElement('div');
    d.style.cssText='position:absolute;left:0;top:-200px;width:80px;'
      +'height:80px;overflow:scroll;visibility:hidden';
    document.body.appendChild(d);
    var g=d.offsetWidth-d.clientWidth;
    d.parentNode.removeChild(d);
    colSbwV=0;colSbw(g);
  }
  /* ---- Measuring ----
     A box off screen skips its rendering and is as tall as it was last
     drawn, or 300px of placeholder. One caught in the middle of its code's
     fold is as tall as that frame. Neither is how tall it is. So a box is
     measured drawn in full, with its fold at its end rather than at a
     frame of it (col-measuring, app.css), and boxes are measured together,
     every write before every read. The class stays on through the next
     frame, so the browser records each box's size as it sets it aside
     again: a box set aside before it was ever painted is 300px of
     placeholder. */
  /* the boxes of these items (o.only) owed a measuring -- or, for
     Arrange (o.all), each one it places that is owed one, was never
     measured, or was measured at another width than a column's. The
     rest are what was measured of them: anything that may change how
     tall a box is marks it (WHAT CHANGED), and measuring all 27 again
     cost Arrange 50ms more of long tasks than 9256f7d at 4x */
  function colOwed(cv,o){
    var st=cv.stale,out=[];
    (o.all||o.only).forEach(function(it){
      var id=it.id,g=cv.boxes[id];
      if(!(st&&id in st)
         &&(!o.all||cv.real[id]&&cv.hw[id]===COL_W+'px')) return;
      if(!g||(it.box&&it.box.h)||g.classList.contains('col-gone')) return;
      if(!it.box&&!o.all) return;   /* placed as it is (colPlacePending) */
      out.push(g);
    });
    return out;
  }
  /* boxes `gs`, measured: how many are another height than was known. A box
     with a height of its own (col-hset) is as tall as its h says (colHt).
     What was measured of its content is kept for when it fits its content
     again, not taken from its h, or an undo of the resize would believe it
     still that tall. */
  function colMeasure(cv,gs){
    if(!gs.length) return 0;
    var st=cv.stale||{},n=0;
    if(cv.wg&&gs.indexOf(cv.wg)>=0) cv.wg=null;   /* drawn in full now */
    /* its maths set first, where MathJax is there to set it */
    var wait=gs.map(function(g){return !colMathSet(cv,g);});
    gs.forEach(function(g){g.classList.add('col-measuring');});
    var hs=gs.map(function(g){return g.offsetHeight;});
    gs.forEach(function(g,i){
      var id=g.dataset.col,hh=Math.round(hs[i]);
      /* its maths not set yet: owed a measuring still, and what was
         measured of it before holds -- its TeX source showing is another
         height, and a box moved from that would stay where it went */
      if(wait[i]){
        (cv.stale||(cv.stale={}))[id]=1;
        if(cv.real[id]) return;
      } else delete st[id];
      if(!hh||g.classList.contains('col-hset')
         ||g.classList.contains('col-editing')) return;
      if(cv.hts[id]!==hh) n++;
      cv.hts[id]=hh;cv.real[id]=1;
      /* and the width it was drawn at: a narrower box is a taller one
         (colCanvasBuild) */
      cv.hw[id]=g.style.width;
    });
    if(cv.stale&&!Object.keys(cv.stale).length) cv.stale=null;
    colMeasureDone(gs);
    /* a picture still on its way has no height yet: the box is measured
       again once it has arrived (asked for now, not when scrolled to --
       after a reload the boxes off screen had theirs still to come, and
       a box measured without one sat on the next) */
    gs.forEach(function(g){
      $$('img',g).forEach(function(im){
        if(im.complete||im.__jvW) return;
        im.__jvW=1;
        if(im.loading==='lazy') im.loading='eager';
        function back(){
          im.__jvW=0;
          if(cv.sh._cv!==cv) return;
          (cv.stale||(cv.stale={}))[g.dataset.col]=1;colSettleSoon(cv);
        }
        im.addEventListener('load',back,{once:true});
        im.addEventListener('error',back,{once:true});
      });
    });
    return n;
  }
  /* A box is measured with its maths set. After a reload the maths of a
     box is set as it comes near the view, and a box measured before that,
     with its TeX source showing and 40px taller, would move the column
     under it for good. So what is waiting in a box is set as it is
     measured (jvMath.settle, synchronous). Where MathJax is not there yet,
     the box waits (cv.mw) and the canvas settles again once it is. A box
     drawn from a kept copy has nothing marked waiting, because the canvas
     typesets its plane whole (typeset(sec)), so before MathJax is there,
     text that reads as TeX waits too. MathJax that cannot be had leaves
     the TeX as it is, and the box is measured so. */
  var colMathGone=false;
  function colMathSet(cv,g){
    var M=window.jvMath;
    if(colMathGone||!M||!M.settle) return true;
    if(M.settle(g)&&(!M.hint||M.ready()||!M.hint(g.textContent)))
      return true;
    (cv.mw||(cv.mw={}))[g.dataset.col]=1;
    if(!cv.mwP){
      cv.mwP=M.ensure().then(null,function(){colMathGone=true;})
        .then(function(){cv.mwP=null;cv.mw=null;colSettleSoon(cv);});
    }
    return false;
  }
  var colMeasureN=0;
  function colMeasureDone(gs){
    var n=++colMeasureN;
    gs.forEach(function(g){g.__jvM=n;});
    requestAnimationFrame(function(){requestAnimationFrame(function(){
      gs.forEach(function(g){
        if(g.__jvM!==n) return;
        g.classList.remove('col-measuring');
        colCool(g);
      });});});
  }
  /* Masonry, in item order: columns COL_W wide, as many as the view
     holds at this zoom (1 to 4), each box into the shortest column --
     below everything already placed, or from the top for Arrange. The
     heights are measured ones. colPlaceStart sets the columns up;
     colPlaceInto fills them, and can be called again with the next
     chunk. */
  function colCols(cv){
    return colClamp(Math.floor((cv.vw/cv.z-2*COL_M+COL_GAP)
      /(COL_W+COL_GAP)),1,4);
  }
  function colPlaceStart(cv,list,fromTop,cols){
    var n=cols||colCols(cv),base=COL_M,ys=[],c;
    /* below everything placed: so how tall everything is must be known
       -- what is owed a measuring is measured, and the canvas settled,
       first */
    if(!fromTop){
      colSettle(cv,true);
      cv.model.items.forEach(function(it){
        if(!it.box||list.indexOf(it)>=0) return;
        base=Math.max(base,it.box.y+colHt(cv,it)+COL_GAP);});
    }
    for(c=0;c<n;c++) ys.push(base);
    return {n:n,ys:ys};
  }
  function colPlaceInto(cv,P,list){
    var ys=P.ys,n=P.n,k,c;
    list.forEach(function(it){
      for(k=0,c=1;c<n;c++) if(ys[c]<ys[k]) k=c;
      var y=Math.ceil(ys[k]/COL_SNAP)*COL_SNAP;
      /* a text box or a shape keeps its own size, a column's at most */
      var fz=colIsFurn(it)?(it.box||colFurnSize(it)):null;
      var b={x:COL_M+k*(COL_W+COL_GAP),y:y,w:fz?Math.min(COL_W,fz.w):COL_W};
      if(it.box&&it.box.h) b.h=it.box.h;
      else if(fz&&fz.h) b.h=fz.h;
      it.box=b;
      ys[k]=y+colHt(cv,it)+COL_GAP;
    });
    list.forEach(function(it){
      var g=cv.boxes[it.id]; if(g) colBoxStyle(cv,g,it);});
    return list.length;
  }
  function colPlace(cv,list,fromTop,cols){
    return colPlaceInto(cv,colPlaceStart(cv,list,fromTop,cols),list);}
  /* How many columns lay `list` out to fill the view: as many as the view
     holds at 100% when they all fit there; otherwise the count whose
     layout, fitted to the view, is drawn largest -- more columns, zoomed
     out, so a long collection is not two endless columns. From the
     measured heights, as the masonry would place them. */
  var COL_FILLN=12;
  function colFillCols(cv,list){
    var n0=colClamp(Math.floor((cv.vw-2*COL_M+COL_GAP)/(COL_W+COL_GAP)),1,4);
    var top=Math.max(n0,Math.min(COL_FILLN,list.length)),best=n0,bz=-1,n;
    if(!cv.vw||!cv.vh) return n0;
    for(n=n0;n<=top;n++){
      var ys=[],c,k,h=0;
      for(c=0;c<n;c++) ys.push(COL_M);
      list.forEach(function(it){
        for(k=0,c=1;c<n;c++) if(ys[c]<ys[k]) k=c;
        ys[k]=Math.ceil(ys[k]/COL_SNAP)*COL_SNAP+colHt(cv,it)+COL_GAP;
      });
      for(c=0;c<n;c++) h=Math.max(h,ys[c]);
      var w=2*COL_M+Math.min(n,list.length)*(COL_W+COL_GAP)-COL_GAP;
      var z=Math.min(cv.vw/w,cv.vh/(h-COL_GAP+COL_M));
      if(z>=1) return n;
      if(z>bz+1e-6){bz=z;best=n;}
    }
    return best;
  }
  /* A canvas laid out for the first time, or Arranged: its boxes (those
     that show and ride nothing) in the columns that fill the view, and
     the view fitted to them (colFitAll) */
  function colFillView(cv){
    var R=cv.ride||{host:{}};
    var list=cv.model.items.filter(function(it){
      var g=cv.boxes[it.id];
      return !!it.box&&!!g&&!g.classList.contains('col-gone')
        &&!R.host[it.id];});
    if(!list.length||!cv.vw) return;
    var n=colFillCols(cv,list);
    if(n!==colCols(cv)) colPlace(cv,list,true,n);
    colFitAll(cv);
  }
  /* ---- The canvas settles ----
     Only one thing moves a box the user did not move: the pass (colPass),
     which separates overlapping boxes. Nothing springs back: a box that
     shrinks leaves its gap, and Arrange closes the gaps.
     Anything that may change a box's height marks it as owed a measuring
     (cv.stale). Once nothing has changed for a moment (a fold animates, so
     every frame is a change), but never more than 600 ms after the first
     change, the canvas settles. Boxes in view are measured first, a few
     per task (COL_VIEWN) with the first at once. The rest follow, nearest
     the view first, one box per task and never in the task of the user's
     action. A box off screen is drawn in full to be measured, and two in
     one task made a long task. The pass runs once every height is known
     (and once for the view before the rest). Nothing settles while a box
     is held or a run of keys is moving one: the drop and the end of the
     keys settle it (cv.owe). Off screen nothing is measured: showing the
     canvas settles it (colCanvasSettle). `all` measures every owed box
     now, for callers that need every height at once (placing below
     everything, Fit all). */
  function colSettleSoon(cv){
    cv.owe=1;
    if(cv.g||cv.nT) return;
    var t=Date.now();
    if(!cv.sAt) cv.sAt=t;
    clearTimeout(cv.sT);
    cv.sT=setTimeout(function(){colSettle(cv,false,true);},
      Math.max(0,Math.min(150,cv.sAt+600-t)));
  }
  function colSettle(cv,all,task){
    clearTimeout(cv.sT);cv.sT=0;
    var sh=cv.sh;
    if(sh._cv!==cv) return;
    cv.owe=1;
    if(sh.el.hidden||!cv.view.isConnected||cv.g||cv.nT) return;
    cv.sAt=0;
    var nx=colStaleNext(cv,all),g=nx.off&&nx.gs[0];
    if(cv.wg&&(!nx.gs.length||g&&g!==cv.wg)) colUnwarm(cv);
    /* Boxes off screen are measured in tasks of their own (`task`), never
       in the task of the user's action (a drop, an undo, a showing). The
       pass runs now on what is known, leaving out any box still owed a
       measuring: from a stale height (another width, say) it would move
       what is under it permanently. */
    if(g&&!task){
      colPass(cv,cv.stale);
      cv.sT=setTimeout(function(){colSettle(cv,false,true);},0);
      return;
    }
    /* off screen, one box -- or, a big one, one card of it (colWarm) */
    var n=g&&colWarm(cv,g)?0:colMeasure(cv,g?[g]:nx.gs);
    if(n) colExtent(cv);
    /* more to measure (a box waiting on its maths is not: colMathSet
       settles the canvas again once it can be) */
    var mw=cv.mw,more=cv.stale&&Object.keys(cv.stale).some(function(id){
      return !(mw&&mw[id]);});
    if(more){
      if(n&&!nx.off) colPass(cv,cv.stale);   /* the view first */
      cv.sT=setTimeout(function(){colSettle(cv,false,true);},0);
      return;
    }
    colPass(cv);
  }
  /* the boxes owed a measuring to measure next: those in view, or the
     rest, nearest it first (all of them, `all`) */
  function colStaleNext(cv,all){
    var st=cv.stale,on=[],off=[],by={};
    if(!st) return {gs:[],off:false};
    cv.model.items.forEach(function(it){by[it.id]=it;});
    Object.keys(st).forEach(function(id){
      var it=by[id],g=cv.boxes[id];
      /* A hidden box (gone, not placed or sized by hand) has nothing to
         measure, and its old measurement is no longer trusted. Whatever
         shows, places, arranges or fits it again measures it first
         (colGoneSync, colPlacePending, colOwed, an undo's refit). A
         height from other Filters must not be reused: it could be
         placed over the next box for good. */
      if(!g||!it||!it.box||it.box.h||g.classList.contains('col-gone')){
        delete st[id];delete cv.real[id];return;}
      if(cv.mw&&cv.mw[id]) return;   /* its maths first (colMathSet) */
      (colOnScreen(cv,it)?on:off).push(it);
    });
    if(!Object.keys(st).length) cv.stale=null;
    function els(l){return l.map(function(it){return cv.boxes[it.id];});}
    if(all) return {gs:els(on.concat(off)),off:false};
    var c=colViewCentre(cv);
    function far(it){var b=it.box;
      return Math.abs(b.x+b.w/2-c.x)+Math.abs(b.y+colHt(cv,it)/2-c.y);}
    function near(a,b){return far(a)-far(b);}
    /* in view, the nearest its middle first, COL_VIEWN a task */
    if(on.length) return {gs:els(on.sort(near).slice(0,COL_VIEWN)),off:false};
    off.sort(near);
    return {gs:els(off),off:true};
  }
  /* A big box is drawn one card per task. A box with code linked under it
     has a thousand elements or more, and drawing it in full off screen to
     measure it is a long task. So a box with more than one card to draw
     has its cards drawn one per task, top first (data-warm, app.css; not
     an attribute the change watcher looks at). The last card is drawn as
     the box is measured. Only one box is warmed at a time (cv.wg): a box
     that another overtakes is let go and its cards set aside again.
     Returns true when a card was drawn, meaning the box is not measured
     yet. */
  function colWarm(cv,g){
    var cs=colCards(g).filter(function(c){
      return !c.hasAttribute('data-warm');});
    if(cs.length<2) return false;
    cv.wg=g;cs[0].setAttribute('data-warm','');
    (g.__jvWarm||(g.__jvWarm=[])).push(cs[0]);
    void cs[0].offsetHeight;   /* its style and layout, now */
    return true;
  }
  function colCool(g){
    (g.__jvWarm||[]).forEach(function(c){c.removeAttribute('data-warm');});
    g.__jvWarm=null;
  }
  function colUnwarm(cv){
    var g=cv.wg; if(!g) return;
    cv.wg=null;
    if(!g.classList.contains('col-measuring')) colCool(g);
  }
  /* ---- A box never covers another unless the user put it there ----
     The pass runs whenever the canvas settles. With every height
     measured, the boxes on show are swept from the top down, and a box
     that lies over one above it moves down to sit a gap below it, unless
     the user put one of the two over the other. What it moves stays there
     (pushed boxes stay down until Arrange) and is saved as part of the
     change that caused it.
     A pair belongs to the user when they dropped, nudged or sized one box
     onto the other. The boxes it lies over (measured, and only those it
     really overlaps) are named in its box (`over`, colOver), so the pair
     survives undo, redo and reload, and stops being the user's when
     either box moves again or on Arrange. Changing only a box's width
     names nothing new: what its content then wraps onto, and what it is
     widened across, is moved.
     A box the user moved stays where it was put. The pass after a drop,
     a run of keys or a resize holds those boxes (`fix`): anything else
     lying on one goes below it, never the other way round. Until the
     canvas has settled, a box pushed onto a moved box also goes below it
     (cv.hold), so a growth measured late does not slide the column under
     a dropped box.
     It is one sort and one sweep: each box is checked only against those
     the sweep line still crosses and the held boxes, and nothing on the
     page is read. */
  function colPass(cv,skip,keep,fix){
    var sh=cv.sh;
    if(cv.g||cv.nT||sh._cv!==cv||sh.el.hidden||!cv.view.isConnected){
      cv.owe=1;return 0;}
    cv.owe=0;
    var by={},was={},pin={},k;
    cv.model.items.forEach(function(it){
      by[it.id]=it; if(it.box) was[it.id]=it.box.y;});
    for(k in cv.hold||{}) pin[k]=1;
    for(k in fix||{}) pin[k]=2;
    colKeepApart(cv,by,skip,pin);
    /* settled: what was held is an ordinary box again */
    if(!cv.stale) cv.hold=null;
    var moved=0;
    cv.model.items.forEach(function(it){
      if(!it.box||was[it.id]===it.box.y) return;
      moved++;
      var g=cv.boxes[it.id]; if(g) colBoxStyle(cv,g,it);
    });
    /* kept quietly -- or (`keep`, colOver) as part of the change the
       caller is keeping, its own undo step */
    if(moved){colExtent(cv);if(!keep) colAdoptPlaced(cv.model,cv);}
    return moved;
  }
  function colPair(a,b){return a<b?a+'\n'+b:b+'\n'+a;}
  /* boxes rs [{id,x,y,w,h}], swept: {id: the y it moves down to}, for
     each one that lay over a box above it -- ok(a,b): a pair that may.
     From the top down, each box goes to the first place at or below its
     own that lies on no box already swept (but one of yours): so what
     was in order down a column stays in order, pushed as a column is.
     Each box is checked only against the boxes the sweep line still
     crosses -- a few per column -- plus those a push carried below it.
     pin {id: 2}: a box that does not move -- any other that would lie on
     it goes below it, from above it too; {id: 1}: one that a box already
     pushed goes below rather than lands on (a box that is not pushed
     treats it as any other) */
  function colApart(rs,ok,pin){
    pin=pin||{};
    var q=rs.map(function(r,i){return {r:r,y:r.y,o:i};}).sort(function(a,b){
      return a.y-b.y||a.o-b.o;});
    var held=q.filter(function(a){return !!pin[a.r.id];});
    var on=[],out={};
    q.forEach(function(a){
      var r=a.r,y=r.y,p=pin[r.id],k,n,s,again=true;
      function hit(s){var t=s.r;
        return t.x<r.x+r.w&&r.x<t.x+t.w&&s.y<y+r.h&&y<s.y+t.h&&!ok(r.id,t.id);}
      function under(s){
        y=Math.ceil((s.y+s.r.h+COL_GAP)/COL_SNAP)*COL_SNAP;again=true;}
      /* what ends above this box's top lies on nothing still to come */
      for(k=0,n=0;k<on.length;k++) if(on[k].y+on[k].r.h>r.y) on[n++]=on[k];
      on.length=n;
      while(again){
        again=false;
        /* one that does not move is checked against the others that do
           not, already in place (and, moved off one of those, against
           what is swept); every other box against what is swept */
        if(p!==2||y!==r.y)
          for(k=0;k<on.length;k++) if(hit(on[k])) under(on[k]);
        for(k=0;k<held.length;k++){
          s=held[k];
          if(s===a) continue;
          if(pin[s.r.id]===2?(p===2&&!s.done):(p===2||y===r.y)) continue;
          if(hit(s)) under(s);
        }
      }
      a.y=y;a.done=true;on.push(a);
      if(y!==r.y) out[r.id]=y;
    });
    return out;
  }
  /* A box and the boxes riding it move as one. A text box or shape riding
     a box is not swept on its own: its host is swept as the rectangle
     that holds both. What a rider sticks out over is moved like anything
     a box lies on, and a push moves the host and its riders
     (colBoxStyle). A rider the user moved holds its host, as a moved box
     would be held (pin). */
  function colKeepApart(cv,by,skip,pin){
    var rs=[],ok={},gn=cv.gone,R=cv.ride||{host:{},riders:{}},top={};
    cv.model.items.forEach(function(it){
      var b=it.box;
      if(!b||(gn&&gn[it.id])) return;   /* the Filters hide it */
      if(skip&&skip[it.id]) return;     /* owed a measuring: not known */
      if(R.host[it.id]&&R.host[it.id].box) return;   /* rides its host */
      var r={id:it.id,x:b.x,y:b.y,w:b.w,h:colHt(cv,it)};
      var x0=r.x,y0=r.y,x1=r.x+r.w,y1=r.y+r.h;
      (R.riders[it.id]||[]).forEach(function(q){
        var qb=q.box;
        if(!qb||(gn&&gn[q.id])||(skip&&skip[q.id])) return;
        x0=Math.min(x0,qb.x);y0=Math.min(y0,qb.y);
        x1=Math.max(x1,qb.x+qb.w);y1=Math.max(y1,qb.y+colHt(cv,q));
      });
      if(y0!==r.y||x0!==r.x||x1!==r.x+r.w||y1!==r.y+r.h){
        top[it.id]=r.y-y0;r={id:it.id,x:x0,y:y0,w:x1-x0,h:y1-y0};}
      rs.push(r);
      if(b.over) b.over.forEach(function(o){ok[colPair(it.id,o)]=1;});
    });
    var p2=pin;
    if(pin){
      p2={};
      Object.keys(pin).forEach(function(k){
        var h=R.host[k],id=h&&h.box?h.id:k;
        p2[id]=Math.max(p2[id]||0,pin[k]);});
    }
    var mv=colApart(rs,function(a,b){return !!ok[colPair(a,b)];},p2);
    Object.keys(mv).forEach(function(id){by[id].box.y=mv[id]+(top[id]||0);});
  }
  /* Records the boxes a moved box lies over. Once the user has dropped,
     nudged or sized these boxes, each names the boxes on show it lies
     over now, and no box names them any more. Each is measured first if
     it is owed a measuring or was never measured, so an assumed height
     does not create a pair. `its` is a list of items, or {it, wo:true}
     for a box whose width alone changed: it names nothing new, and of
     the pairs it was in, those that still overlap stay, so what its
     content wraps onto, and what it is widened across, is left to the
     pass. Then the pass runs, holding the moved boxes where they were put
     (colApart's pin), so a growth measured late moves boxes around them,
     never under them. A box still owed a measuring is left out of the
     pass until it is measured; until then a box pushed onto a moved box
     goes below it (cv.hold). The caller saves what changed as part of its
     own change. */
  function colOver(cv,its){
    var st=cv.stale||{},fix={},mine=[];
    function owed(x){
      var g=cv.boxes[x.id],xb=x.box;
      return !!(g&&xb&&!xb.h&&!g.classList.contains('col-gone'))&&g;}
    /* their own heights first -- new ones, read now -- then the others'
       where they may be under one of them: beside it and above its foot,
       and only if not known */
    its.forEach(function(o){
      var it=o.it||o,g=owed(it); if(!it.box) return;
      fix[it.id]=2;
      if(g&&(o.wo||!cv.real[it.id]||it.id in st)) mine.push(g);
    });
    colMeasure(cv,mine);
    var need=[],seen={};
    its.forEach(function(o){
      var it=o.it||o,b=it.box; if(!b) return;
      var bot=b.y+colHt(cv,it);
      cv.model.items.forEach(function(x){
        var xb=x.box,g=owed(x);
        if(!g||seen[x.id]||fix[x.id]
           ||xb.x>=b.x+b.w||b.x>=xb.x+xb.w||xb.y>=bot
           ||(cv.real[x.id]&&!(x.id in st))) return;
        seen[x.id]=1;need.push(g);
      });
    });
    colMeasure(cv,need);
    its.forEach(function(o){
      var it=o.it||o,b=it.box; if(!b) return;
      var h=colHt(cv,it),was=b.over||[];
      cv.model.items.forEach(function(x){
        var xb=x.box,ov=xb&&xb.over,k=ov?ov.indexOf(it.id):-1;
        if(k<0||(o.wo&&colMeet(xb,colHt(cv,x),b,h))) return;
        ov.splice(k,1);if(!ov.length) delete xb.over;
      });
      /* a text box or shape put down rides what it lies on (colRideOn)
         and names nothing: it moves with its host */
      if(!o.wo&&colRideOn(cv,it)){
        var rg=cv.boxes[it.id];
        if(rg) rg.classList.toggle('col-rider',!!it.on);
      }
      if(it.on){delete b.over;return;}
      var on=colUnder(cv,b,h,it);
      if(o.wo) on=on.filter(function(id){return was.indexOf(id)>=0;});
      if(on.length) b.over=on; else delete b.over;
    });
    colPass(cv,cv.stale,true,fix);
    if(cv.stale){var hd=cv.hold||(cv.hold={});for(var id in fix) hd[id]=1;}
  }
  /* whether box a, ha tall, and box b, hb tall, lie on each other */
  function colMeet(a,ha,b,hb){
    return a.x<b.x+b.w&&b.x<a.x+a.w&&a.y<b.y+hb&&b.y<a.y+ha;}
  /* the boxes on show that box b, h tall, lies over (`self` aside) */
  function colUnder(cv,b,h,self){
    var on=[],gn=cv.gone,R=cv.ride||{host:{}};
    cv.model.items.forEach(function(o){
      var ob=o.box;
      if(o===self||!ob||(gn&&gn[o.id])) return;
      /* lying on what rides a box is lying on that box, and what rides
         this box is on it, not under it */
      var id=o.id,hh=R.host[id];
      if(hh&&hh.box){if(hh===self) return;id=hh.id;}
      if(on.indexOf(id)<0&&colMeet(b,h,ob,colHt(cv,o))) on.push(id);
    });
    return on;
  }
  /* the extent: every box, and a viewport of room right and below. It
     is the spacer's size -- the spacer has no children, so sizing it
     restyles nothing else; the plane itself is never sized -- and the
     spacer wears the dot grid, its pitch following the zoom (doubled
     while it would be closer than 12px on screen). */
  function colExtent(cv,run){
    var r=0,b=0,z=cv.z;
    cv.model.items.forEach(function(it){
      var x=it.box; if(!x) return;
      r=Math.max(r,x.x+x.w);b=Math.max(b,x.y+colHt(cv,it));});
    var W=Math.ceil(r+cv.vw/z),H=Math.ceil(b+cv.vh/z);
    var pw=Math.ceil(W*z),ph=Math.ceil(H*z);
    /* A zoom step changes only the plane's transform. That is handled by
       the compositor alone, with no paint or layerize, while a new pitch
       of dots or a new size of the spacer forces layout and repaint. So
       during a run of steps (`run`) the dots keep their pitch and the
       spacer only grows (the room the scroll needs to zoom in about a
       point), and both are put right 160 ms after the last step. A first
       drawing sets them at once. */
    if(z!==cv.zW||run){
      clearTimeout(cv.dT);
      if(cv.zW) cv.dT=setTimeout(function(){colDots(cv);colExtent(cv);},160);
      else colDots(cv);
      cv.zW=z;
    }
    if(run){
      if(pw<=cv.pw&&ph<=cv.ph) return;
      pw=Math.max(pw,cv.pw);ph=Math.max(ph,cv.ph);
    }
    if(pw===cv.pw&&ph===cv.ph) return;
    cv.pw=pw;cv.ph=ph;
    var st=cv.space.style;
    st.width=pw+'px';st.height=ph+'px';
  }
  function colDots(cv){
    cv.dT=0;
    var z=cv.z,p=24*z,st=cv.space.style; while(p<12) p*=2;
    st.backgroundSize=p+'px '+p+'px';
    st.backgroundPosition=(12*z)+'px '+(12*z)+'px';
  }
  /* a box past the left or top edge: everything shifts back to the
     margin, and the scroll with it in the same frame */
  function colNormalise(cv){
    var mx=Infinity,my=Infinity;
    cv.model.items.forEach(function(it){
      if(it.box){mx=Math.min(mx,it.box.x);my=Math.min(my,it.box.y);}});
    var dx=mx<0?COL_M-mx:0,dy=my<0?COL_M-my:0;
    if(!dx&&!dy) return;
    cv.model.items.forEach(function(it){
      if(!it.box) return;
      it.box.x+=dx;it.box.y+=dy;
      var g=cv.boxes[it.id]; if(g) colBoxStyle(cv,g,it);
    });
    colExtent(cv);
    colScrollTo(cv,(cv.sx+dx)*cv.z,(cv.sy+dy)*cv.z);
  }
  function colScrollTo(cv,l,t,smooth){
    l=Math.max(0,l);t=Math.max(0,t);
    cv.sx=l/cv.z;cv.sy=t/cv.z;
    if(smooth) cv.view.scrollTo({left:l,top:t,behavior:'smooth'});
    else {cv.view.scrollLeft=l;cv.view.scrollTop=t;}
    colViewSoon(cv);
  }
  /* whether box `it` is in the view, worked out from the model and the
     scroll last reported -- nothing read: a box in it is drawn */
  function colOnScreen(cv,it){
    var b=it.box,z=cv.z,l=cv.sx*z,t=cv.sy*z;
    return !!b&&b.x*z<l+cv.vw&&(b.x+b.w)*z>l&&b.y*z<t+cv.vh
      &&(b.y+colHt(cv,it))*z>t;
  }
  function colViewCentre(cv){
    return {x:cv.sx+cv.vw/(2*cv.z),y:cv.sy+cv.vh/(2*cv.z)};}
  /* where a new box w x h goes: the place no box on show takes (a gap
     around it) nearest the middle of the view -- in the view where there
     is room, beside it or below it where there is not, and below every
     box at worst. The places tried are the view's own edges and middle
     and the edges of the boxes about it: a gap free of boxes always has
     a box's edge, or the view's, at its left and top */
  function colFreeSpot(cv,w,h){
    var z=cv.z,vx=cv.sx,vy=cv.sy,vw=cv.vw/z,vh=cv.vh/z,G=COL_GAP;
    var c=colViewCentre(cv),gn=cv.gone,rs=[],bot=COL_M;
    /* tried within a view's reach of the view; boxes a place there may
       touch are the ones it is checked against */
    var X0=vx-vw,X1=vx+2*vw,Y0=vy-vh,Y1=vy+2*vh;
    var xs=[vx+G,c.x-w/2],ys=[vy+G,c.y-h/2];
    cv.model.items.forEach(function(it){
      var b=it.box; if(!b||(gn&&gn[it.id])) return;
      var hh=colHt(cv,it);
      bot=Math.max(bot,b.y+hh+G);
      if(b.x+b.w+G<X0||b.x-G>X1+w||b.y+hh+G<Y0||b.y-G>Y1+h) return;
      rs.push({x:b.x-G,y:b.y-G,r:b.x+b.w+G,b:b.y+hh+G});
      xs.push(b.x+b.w+G,b.x-G-w);ys.push(b.y+hh+G,b.y-G-h);
    });
    var best=null;
    xs.forEach(function(x){
      x=Math.max(COL_M,colSnap(x));
      if(x<X0||x>X1) return;
      ys.forEach(function(y){
        y=Math.max(COL_M,colSnap(y));
        if(y<Y0||y>Y1) return;
        var d=Math.abs(x+w/2-c.x)+Math.abs(y+h/2-c.y);
        if(x<vx||x+w>vx+vw||y<vy||y+h>vy+vh) d+=1e7;   /* in view first */
        if(best&&d>=best.d) return;
        for(var k=0;k<rs.length;k++){var r=rs[k];
          if(x<r.r&&r.x<x+w&&y<r.b&&r.y<y+h) return;}
        best={x:x,y:y,d:d};
      });
    });
    if(!best) best={x:Math.max(COL_M,colSnap(vx+G)),
      y:Math.ceil(bot/COL_SNAP)*COL_SNAP};
    return {x:best.x,y:best.y,w:w};
  }
  /* ---- zoom ---- */
  /* the readout, and the size of what the pointer aims at: the corner
     and the focus ring are drawn on the plane, so they shrink with it.
     Below 75% and again below 40% they are drawn bigger (app.css, col-zs
     and col-zxs). A class on the view changes when the zoom crosses one
     of those lines, instead of a write per box per step */
  function colZoomLabel(cv){
    var t=Math.round(cv.z*100)+'%';
    if(cv.zlab&&cv.zlab.textContent!==t) cv.zlab.textContent=t;
    var c=cv.z<0.4?2:cv.z<0.75?1:0;
    if(c!==cv.zc){
      cv.zc=c;
      cv.view.classList.toggle('col-zs',c===1);
      cv.view.classList.toggle('col-zxs',c===2);
    }
  }
  /* about a point of the view (its middle when none is given): the
     plane under it stays under it. Nothing is read -- the scroll is the
     one the view last reported (colScrollTo, the scroll listener). Below
     the buttons' 20%, where only Fit all goes, it zooms in and no
     further out */
  function colZoomAt(cv,z2,px,py){
    z2=colClamp(z2,Math.min(COL_ZMIN,cv.z),COL_ZMAX);
    var z=cv.z; if(Math.abs(z2-z)<1e-4) return;
    if(px==null){px=cv.vw/2;py=cv.vh/2;}
    var ax=cv.sx+px/z,ay=cv.sy+py/z;
    cv.z=z2;
    colHold(cv.plane,{transform:'scale('+z2+')'});
    colExtent(cv,true);colZoomLabel(cv);
    colScrollTo(cv,ax*z2-px,ay*z2-py);
  }
  function colZoomStep(cv,dir){
    var z=cv.z,next=z,i;
    if(dir>0){for(i=0;i<COL_ZSTEPS.length;i++)
      if(COL_ZSTEPS[i]>z+0.005){next=COL_ZSTEPS[i];break;}}
    else {for(i=COL_ZSTEPS.length-1;i>=0;i--)
      if(COL_ZSTEPS[i]<z-0.005){next=COL_ZSTEPS[i];break;}}
    var p=colZoomPoint(cv);
    colZoomAt(cv,next,p[0],p[1]);
  }
  /* the point a zoom button zooms about: the middle of the view, or,
     where the boxes on show do not reach it, the middle of them, so a
     zoom in after Fit all is not into empty canvas */
  function colZoomPoint(cv){
    var x0=Infinity,y0=Infinity,x1=-Infinity,y1=-Infinity,z=cv.z;
    cv.model.items.forEach(function(it){
      var b=it.box,g=cv.boxes[it.id];
      if(!b||(g&&g.classList.contains('col-gone'))) return;
      x0=Math.min(x0,b.x);y0=Math.min(y0,b.y);
      x1=Math.max(x1,b.x+b.w);y1=Math.max(y1,b.y+colHt(cv,it));
    });
    var cx=cv.vw/2,cy=cv.vh/2;
    if(x0===Infinity) return [cx,cy];
    var l=Math.max(0,(x0-cv.sx)*z),t=Math.max(0,(y0-cv.sy)*z),
      r=Math.min(cv.vw,(x1-cv.sx)*z),b2=Math.min(cv.vh,(y1-cv.sy)*z);
    if(r<=l||b2<=t) return [cx,cy];
    return [cx>=l&&cx<=r?cx:(l+r)/2,cy>=t&&cy<=b2?cy:(t+b2)/2];
  }
  /* every box on screen (boxes hidden by the filters aside), no closer
     than 100%: Fit all is for seeing the whole, not for magnifying. A
     box dragged far off asks for less than the buttons' 20%, so Fit all
     goes down to 5% for it, and past even that it centres the whole and
     says some boxes are still off screen. */
  function colFitAll(cv){
    var x0=Infinity,y0=Infinity,x1=-Infinity,y1=-Infinity;
    /* every box is about to be drawn anyway: what is owed a measuring is
       measured first, and the canvas settled */
    colSettle(cv,true);
    cv.model.items.forEach(function(it){
      var b=it.box,g=cv.boxes[it.id];
      if(!b||(g&&g.classList.contains('col-gone'))) return;
      x0=Math.min(x0,b.x);y0=Math.min(y0,b.y);
      x1=Math.max(x1,b.x+b.w);y1=Math.max(y1,b.y+colHt(cv,it));
    });
    if(x0===Infinity||!cv.vw) return;
    var bw=x1-x0+2*COL_M,bh=y1-y0+2*COL_M;
    var want=Math.min(cv.vw/bw,cv.vh/bh,1);
    var z=colClamp(want,COL_ZFIT,COL_ZMAX);
    cv.z=z;
    colHold(cv.plane,{transform:'scale('+z+')'});
    colExtent(cv);colZoomLabel(cv);
    colScrollTo(cv,(x0-COL_M+bw/2)*z-cv.vw/2,(y0-COL_M+bh/2)*z-cv.vh/2);
    if(want<COL_ZFIT) colToast('Some boxes are too far apart to show. '
      +'Try Arrange');
  }
  /* box `id`, shown as soon as it has its place */
  function colShowWhenPlaced(name,id){
    var A=window.SemApp||{};
    var sh=A.shells&&A.shells[colKey(name)],cv=sh&&sh._cv;
    var it=cv&&colItemById(cv.model,id); if(!it) return;
    if(it.box) colBringIntoView(name,id); else cv.want=id;
  }
  /* ---- A figure that fits its box ----
     A collected Plotly figure is the notebook's drawn picture, kept: an
     SVG as wide as the notebook drew it, which a smaller box would cut
     off and no resize would re-fit. It still carries its spec
     (data-plotly), so on the canvas each one is drawn again, live and at
     its box's width, as its box comes near the view: one per task,
     nearest first, with the copy showing until the live plot replaces
     it (APP.plotRedraw). After that a resize, Ctrl+arrows, an undo or
     Arrange re-fits it (resizeEmbeds), and it answers the pointer as in
     the notebook. */
  function colLivePlots(cv){
    var A=window.SemApp||{};
    if(cv.pio||!A.plotRedraw||!window.IntersectionObserver) return;
    var divs=$$('.plotly-embed[data-plotly]',cv.plane).filter(function(d){
      return !d._fullLayout&&!!d.firstElementChild;});
    if(!divs.length) return;
    cv.pq=[];
    cv.pio=new IntersectionObserver(function(es){
      es.forEach(function(e){
        if(!e.isIntersecting) return;
        cv.pio.unobserve(e.target);
        cv.pq.push(e.target);
      });
      colPlotPump(cv);
    },{root:cv.view,rootMargin:'50%'});
    divs.forEach(function(d){cv.pio.observe(d);});
  }
  function colPlotPump(cv){
    if(cv.pT||cv.pBusy||!cv.pq.length) return;
    cv.pT=setTimeout(function(){
      cv.pT=0;
      var d=cv.pq.shift();
      if(!d||cv.sh._cv!==cv) return;
      /* not into a tab that is not on screen: it has no width there
         (colCanvasSettle starts the queue again) */
      if(cv.sh.el.hidden){cv.pq.unshift(d);return;}
      cv.pBusy=true;
      /* drawn live it may be another height: what it draws is a change
         in its box (WHAT CHANGED), measured off screen too */
      (window.SemApp||{}).plotRedraw(d,function(){
        cv.pBusy=false;
        if(cv.sh._cv!==cv) return;
        colPlotPump(cv);
      });
    },0);
  }
  /* ---- Bring a box into view ----
     The one way anything shows an item (the outline, for instance). On
     the canvas it scrolls the box to the middle of the view (its top-left
     when it is bigger than the view), smoothly unless o.instant. In the
     feed it scrolls the card to the middle of the window. Either way the
     card flashes, unless o.quiet. A linked item is shown by the box it
     rides in. */
  function colBringIntoView(name,id,o){
    o=o||{};
    var A=window.SemApp||{};
    var sh=A.shells&&A.shells[colKey(name)]; if(!sh) return false;
    var card=sh.el.querySelector('#card-col-'+id);
    var cv=sh._cv;
    if(cv&&cv.view.isConnected&&!sh.el.hidden){
      var w=colWhere(cv.model,id),top=w&&(w.top?w.item:w.parent);
      var b=top&&top.box;
      if(b){
        /* how tall it is, measured if it is owed a measuring (and the
           canvas settled if it is not what was known) */
        if(colMeasure(cv,colOwed(cv,{only:[top]}))) colSettleSoon(cv);
        var z=cv.z,hh=colHt(cv,top);
        var l=(b.x+b.w/2)*z-cv.vw/2,t=(b.y+hh/2)*z-cv.vh/2;
        if(b.w*z>cv.vw-2*COL_M) l=(b.x-COL_M)*z;
        if(hh*z>cv.vh-2*COL_M) t=(b.y-COL_M)*z;
        colScrollTo(cv,l,t,!o.instant);
      }
    } else if(card)
      card.scrollIntoView({behavior:o.instant?'auto':'smooth',block:'center'});
    if(card&&!o.quiet){
      card.classList.add('target-flash');
      setTimeout(function(){card.classList.remove('target-flash');},1200);
    }
    return !!card;
  }
  /* ---- a box goes with its top card when the filters hide it ----
     A box with no place that shows at last is placed: 2 when one does,
     1 when only boxes with a place came or went (a box back on show may
     lie on one placed meanwhile: the canvas settles), 0 for nothing.
     After the Filters change it is placed once their change is done --
     applyFilters asks here before the Code filter's folds are set
     (applyCodeState), and a box measured then is measured folded the
     old way. */
  function colGoneSync(sh){
    var cv=sh&&sh._cv; if(!cv) return 0;
    var r=0,R=cv.ride||{host:{}};
    /* what rides a box is hidden with it when the Filters hide it (a text
       box or shape is never hidden itself, as it is no card) */
    function hidden(id){
      var g=cv.boxes[id],c=g&&g.firstChild&&g.firstChild.firstChild;
      return !!(c&&c.classList.contains('is-hidden'));
    }
    Object.keys(cv.boxes).forEach(function(id){
      var g=cv.boxes[id],h=R.host[id];
      var gone=hidden(h?h.id:id);
      if(g.classList.contains('col-gone')!==gone){
        g.classList.toggle('col-gone',gone);
        /* and in the model's terms, for the PASS (cv.gone); one shown
           again may have changed while it was gone: owed a measuring */
        if(gone) (cv.gone||(cv.gone={}))[id]=1;
        else {
          if(cv.gone) delete cv.gone[id];
          (cv.stale||(cv.stale={}))[id]=1;
        }
        r=Math.max(r,!gone&&g.classList.contains('col-unplaced')?2:1);
      }
    });
    return r;
  }
  /* applyFilters (app.js) has filtered the shell: a box goes with its
     top card; and the Filters a canvas's heights were measured under
     are not these, so every box is owed a measuring (colFiltersSeen) --
     and the canvas settles */
  function colAfterFilter(sh){
    var cv=sh._cv; if(!cv) return;
    var g=colGoneSync(sh);
    if(g===2) setTimeout(function(){
      if(sh._cv===cv) colPlacePending(cv);},0);
    if(colFiltersSeen(cv)||g) colSettleSoon(cv);
    if(g&&colPlaying(sh)) colPlayCount(sh);
  }
  /* ---- Saving a change without drawing it again ----
     `hist` makes the change a step of its own in undo. The collection
     open as `pres` is marked as any deck edit is (draft, autosave,
     history); a stored copy goes to its draft. Either way colShow is told
     the shell is already drawn from the current model, so it does not
     draw it again. */
  function colSaveQuiet(model,hist){
    if(model===pres) markDirty(!hist);
    else if(model&&model.name){
      draftSet(model.name,JSON.stringify(model));
      deckMetaSet(model.name,{edited:Date.now(),slides:0});
    }
    var A=window.SemApp||{};
    var sh=A.shells&&A.shells[colKey(model.name)];
    if(sh&&sh._colDrawn&&sh._colDrawn.model===model)
      sh._colDrawn.sig=colDrawSig(model);
  }
  /* a run of arrow-key moves is one undo step, kept when the keys stop or
     the moment anything else is pressed (colBoot). The moves are already
     in the model, so without this a drop or a click on Later or Remove
     made within the 450 ms would join the same step. */
  var colNudgeCv=null;
  function colNudgeSoon(cv,box){
    colNudgeCv=cv;cv.nBox=box||null;
    clearTimeout(cv.nT);
    cv.nT=setTimeout(function(){colNudgeFlush(cv);},450);
  }
  function colNudgeFlush(cv){
    if(!cv||!cv.nT) return;
    clearTimeout(cv.nT);cv.nT=null;cv.nBox=null;
    if(colNudgeCv===cv) colNudgeCv=null;
    colNormalise(cv);colExtent(cv);
    /* what the keys moved it onto, or sized it over, is yours (a box
       whose width alone they changed names nothing new) */
    var ids=cv.nIds||{};cv.nIds=null;
    colOver(cv,Object.keys(ids).map(function(k){return ids[k];}));
    colSaveQuiet(cv.model,true);
    colSettle(cv);   /* and what it wraps onto, or was owed, settled */
    var A=window.SemApp||{};
    if(cv.nW&&A.resizeEmbeds) A.resizeEmbeds(cv.nW);
    cv.nW=null;
  }
  function colNudgeFlushAll(){if(colNudgeCv) colNudgeFlush(colNudgeCv);}
  /* ---- the head's controls ---- */
  function colLayoutPair(model){
    var seg=document.createElement('span');seg.className='col-seg';
    seg.setAttribute('role','group');seg.setAttribute('aria-label','Layout');
    var on=colIsCanvas(model);
    [[false,'scrollview','Feed','One column you scroll down'],
     [true,'layouts','Canvas','Boxes you drag by the head and size by '
      +'the corner']]
      .forEach(function(o){
        var b=colBtn(bic(o[1]),o[2],o[3],function(){
          colSetLayout(model,o[0]);},'col-seg-b');
        b.setAttribute('aria-pressed',on===o[0]?'true':'false');
        seg.appendChild(b);
      });
    return seg;
  }
  function colCanvasTools(tools,sh){
    /* on the canvas as it is now: a box still held by the pointer is let
       go first, and the toast says so (colLetGo) */
    function now(fn){return function(){
      var cv=sh._cv; if(!cv) return;
      var held=colLetGo(cv);
      fn(cv,held);
      if(held&&fn!==colArrange) colToast('The box you were '+held
        +' went back');
    };}
    var zg=document.createElement('span');zg.className='col-seg';
    zg.setAttribute('role','group');zg.setAttribute('aria-label','Zoom');
    /* the zoom and Fit all stay on the row while the canvas plays
       (data-play="keep", colPlayBar); every other button stands aside */
    zg.dataset.play='keep';
    zg.appendChild(colBtn(bic('minus'),'Out','Zoom out (Ctrl+wheel)',now(function(cv){colZoomStep(cv,-1);})));
    var zr=colBtn(bic('find'),'100%','Go back to 100%',
      now(function(cv){var p=colZoomPoint(cv);colZoomAt(cv,1,p[0],p[1]);}),
      'col-zoom');
    sh._colZlab=zr.querySelector('span');
    zg.appendChild(zr);
    zg.appendChild(colBtn(bic('plus'),'In','Zoom in (Ctrl+wheel)',now(function(cv){colZoomStep(cv,1);})));
    tools.appendChild(zg);
    var fit=colBtn(bic('expand'),'Fit all','See every box',now(colFitAll));
    fit.dataset.play='keep';
    tools.appendChild(fit);
    tools.appendChild(colBtn(bic('sorter'),'Arrange','Put the boxes in neat columns',now(colArrange)));
    /* Play, and its options */
    colPlayDoors(tools,sh,now);
  }
  /* Re-laying out while a box is held lets it go, as Esc does. Without
     this, Arrange pressed while a box is held (by a second pointer or a
     key) scrolls the canvas under the box and the drop then adds that
     scroll. Arrange, Fit all and the zoom buttons put the box back where
     it was before they act, so the pointer that held it moves nothing
     more and its release is no click, and they say so. Ctrl+Z and a
     redraw already let go the same way. Returns what the box was doing
     ('moving' or 'sizing'), or '' if it had not moved yet. */
  function colLetGo(cv){
    var s=cv.letGo&&cv.letGo();
    return s&&s.on&&s.k!=='pan'?(s.k==='size'?'sizing':'moving'):'';
  }
  /* Feed | Canvas: one undoable change of the document and one render.
     Boxes the canvas places as it draws are part of that change. */
  function colSetLayout(model,canvas){
    if(colIsCanvas(model)===canvas) return;
    colNudgeFlushAll();
    if(canvas) model.layout='canvas'; else delete model.layout;
    var A=window.SemApp||{};
    var sh=A.shells&&A.shells[colKey(model.name)];
    if(!sh||sh.el.hidden){colCommit(model);return;}
    colRender(sh,model);
    if(A.refilter) A.refilter(sh.el);
    colStaleDrop(sh);
    /* the step first -- what the canvas then places joins it
       (colAdoptPlaced) */
    colSaveQuiet(model,true);
    if(canvas) colCanvasSettle(sh);
    else {colGutter();window.scrollTo(0,0);}
  }
  /* Arrange: every box to the column width and back into columns, in
     item order -- one step, with Undo on the toast */
  function colArrange(cv,held){
    colNudgeFlushAll();
    var model=cv.model,before={};
    function hid(it){var g=cv.boxes[it.id];
      return !g||g.classList.contains('col-gone');}
    /* what rides a box is not arranged: it goes with its box */
    var R=cv.ride||{host:{}};
    function rides(it){return !!R.host[it.id];}
    var list=model.items.filter(function(it){return !hid(it)&&!rides(it);});
    if(!list.length) return;
    model.items.forEach(function(it){if(it.box) before[it.id]=deep(it.box);});
    /* what the filters hide has no height to arrange by: it gives up
       its place, and is placed below the others when it shows */
    model.items.forEach(function(it){
      if(!hid(it)||!it.box||rides(it)) return;
      delete it.box;
      var g=cv.boxes[it.id]; if(g) colBoxStyle(cv,g,it);
    });
    /* writes (the width), one read pass (the heights), writes. Every box
       it places that is owed a measuring is measured, drawn in full with
       its fold at its end: a fold the Filters began a moment ago is
       measured where it ends, or boxes under half-open folds would stay
       under them. */
    list.forEach(function(it){
      var g=cv.boxes[it.id];
      if(g) g.style.width=(colIsFurn(it)&&it.box?Math.min(COL_W,it.box.w)
        :COL_W)+'px';});
    colMeasure(cv,colOwed(cv,{all:list}));
    /* every box owed a measuring just measured (one waiting on its
       maths aside), the heights are the ones the Filters and the sizes
       give now. Each box is placed anew, so none is over another of
       yours any more */
    if(cv.mo) cv.mo.takeRecords();
    var A=window.SemApp||{};
    if(A.filterSig) cv.fsig=A.filterSig(colKey(cv.name));
    /* in the columns that fill the view, and the view fitted to them */
    colPlace(cv,list,true,colFillCols(cv,list));
    cv.hold=null;   /* every box placed anew: none is where you put it */
    colExtent(cv);
    colSaveQuiet(model,true);
    colPass(cv);   /* The PASS, as everywhere: here it finds nothing */
    colFitAll(cv);
    if(A.resizeEmbeds) A.resizeEmbeds(cv.plane);
    var after=model===pres?histSnap:null;
    /* every box on show is counted: one riding another went with it */
    var nAll=list.length+model.items.filter(function(it){
      return !hid(it)&&rides(it);}).length;
    colToast('Arranged '+nAll+' box'+(nAll===1?'':'es')
      +(held?'. The box you were '+held+' went back first'
        :' in columns, in their order'),[['Undo',function(){
        /* the step itself when nothing has happened since; otherwise the
           places it had, put back as a change of their own */
        if(after&&pres===model&&histSnap===after){undo();return;}
        var m2=colModel(model.name); if(!m2) return;
        m2.items.forEach(function(it){
          if(before[it.id]) it.box=deep(before[it.id]);});
        colCommit(m2);
      }]]);
  }
  /* ---- The gestures ----
     One set of listeners on the view, per drawing. A press on a box's
     head moves it, on its corner resizes it, and on the plane where
     there is no box pans. Each frame writes what the last move said
     (rAF). Nothing is read after the press: the start is the model's,
     the zoom is cv.z, and the scroll is what the view last reported.

     The pointer is captured only once it moves. If it were captured at
     the press, the browser would send the click (and double-click) that
     a press without movement makes to the view instead of to the pressed
     element, so a folded markdown card's head could no longer open it
     and a double-click on the corner would not fit the box. So a press
     listens on the document (where a release anywhere still ends it) and
     the view captures the pointer once the press has travelled 4px and
     become a drag, whose click is swallowed below anyway. */
  function colCanvasWire(cv){
    var view=cv.view,plane=cv.plane;
    var eat=false;
    function boxOf(t){
      var b=t&&t.closest?t.closest('.col-box'):null;
      return b&&b.parentNode&&b.parentNode.parentNode===plane?b:null;
    }
    function onMove(e){
      var s=cv.g; if(!s||e.pointerId!==s.pid) return;
      s.mx=e.clientX;s.my=e.clientY;s.alt=e.altKey;
      colFrameSoon(s);
    }
    function onUp(e){end(e,false);}
    function onCancel(e){end(e,true);}
    function listen(on){
      var f=on?'addEventListener':'removeEventListener';
      document[f]('pointermove',onMove,true);
      document[f]('pointerup',onUp,true);
      document[f]('pointercancel',onCancel,true);
    }
    function colFrameSoon(s){
      if(!s.raf) s.raf=requestAnimationFrame(function(){
        s.raf=0;if(cv.g===s) frame(s);});
    }
    view.addEventListener('pointerdown',function(e){
      if(e.button!==0||cv.g) return;
      var t=e.target,box=boxOf(t),it=null,s=null;
      /* while it plays a box is shown, not moved or sized: a press on its
         head pans the canvas instead (left alone, the drag would select
         text across the page), and what is in the box still answers */
      if(box&&colPlaying(cv.sh)){
        if(e.pointerType==='touch'||!t.closest('.cardhead,.col-face')
           ||t.closest('button,a,input,textarea,select,summary,'
             +'[contenteditable="true"]')) return;
        box=null;t=view;
      }
      if(box){
        it=colItemById(cv.model,box.dataset.col);
        if(!it||!it.box) return;
      }
      if(box&&t.classList.contains('col-grip')){
        s={k:'size',box:box,it:it,w0:it.box.w,h0:colHt(cv,it),
          hset:!!it.box.h};
        try{box.focus({preventScroll:true});}catch(err){}
      } else if(box){
        /* the box pressed comes to the front, wherever in it the press
           lands (a drag, below, is lifted by its hold instead). A text
           box or a shape moves by its face, as a card moves by its head */
        var head=t.closest('.cardhead,.col-face'),card=head&&head.parentNode;
        if(!card||!card.classList.contains('col-card')
           ||card.parentNode!==box.firstChild
           ||t.closest('button,a,input,textarea,select,summary,'
             +'[contenteditable="true"]')){colFront(cv,box);return;}
        s={k:'move',box:box,it:it,x0:it.box.x,y0:it.box.y,
          rs:colRideBoxes(cv,it.id)};
        try{box.focus({preventScroll:true});}catch(err){}
      } else if(e.pointerType!=='touch'
                &&(t===view||t===cv.space
                   ||(t.classList&&t.classList.contains('col-sec')))){
        s={k:'pan',l0:cv.sx*cv.z,t0:cv.sy*cv.z};
        try{view.focus({preventScroll:true});}catch(err){}
      }
      if(!s) return;
      if(box) s.zi=String(colFrontZ(cv,box));
      /* what rides it is held over it, and goes with it */
      if(s.rs) s.rz=s.rs.map(function(x){return String(colFrontZ(cv,x[0]));});
      e.preventDefault();
      s.pid=e.pointerId;s.cx=e.clientX;s.cy=e.clientY;
      s.mx=e.clientX;s.my=e.clientY;s.z=cv.z;s.on=false;s.raf=0;
      s.sx0=cv.sx;s.sy0=cv.sy;
      cv.g=s;
      listen(true);
    });
    function frame(s,last){
      /* the canvas scrolled under a held box (the wheel, mid-drag): the
         box stays under the pointer */
      var dx=(s.mx-s.cx)/s.z+(cv.sx-s.sx0),dy=(s.my-s.cy)/s.z+(cv.sy-s.sy0);
      var free=s.alt;
      if(!s.on){
        if(Math.abs(s.mx-s.cx)+Math.abs(s.my-s.cy)<4) return;
        s.on=true;
        if(!last) try{view.setPointerCapture(s.pid);s.cap=true;}catch(err){}
        if(s.k==='pan') cv.space.style.cursor='grabbing';
        /* its own layer while it moves: each frame is then the
           compositor's alone, with no re-layering of the page */
        else if(s.k==='move') s.box.style.willChange='transform';
      }
      /* only held values while the pointer is down (colHold): the box
         lifted to the front with a shadow, moved or sized */
      if(s.k==='move'){
        s.nx=colSnap(s.x0+dx,free);s.ny=colSnap(s.y0+dy,free);
        var tr='translate('+(s.nx-s.x0)+'px,'+(s.ny-s.y0)+'px)';
        colHold(s.box,{transform:tr,zIndex:s.zi,boxShadow:COL_LIFT});
        (s.rs||[]).forEach(function(x,i){
          colHold(x[0],{transform:tr,zIndex:s.rz[i]});});
      } else if(s.k==='size'){
        var mn=colBoxMin(s.it.k);
        s.nw=colClamp(colSnap(s.w0+dx,free),mn[0],4000);
        /* the height is yours once you drag it down or up; a sideways
           drag of a box that fits its content leaves it fitting */
        var sz={width:s.nw+'px',zIndex:s.zi};
        if(s.hset||Math.abs(dy)>=COL_SNAP){
          s.nh=colClamp(colSnap(s.h0+dy,free),mn[1],4000);
          if(!s.hset){s.hset=true;s.box.classList.add('col-hset');}
          sz.height=s.nh+'px';
        }
        colHold(s.box,sz);
      } else {
        view.scrollLeft=s.l0-(s.mx-s.cx);view.scrollTop=s.t0-(s.my-s.cy);
      }
    }
    function end(e,cancel){
      var s=cv.g; if(!s||e.pointerId!==s.pid) return;
      cv.g=null;listen(false);
      if(s.raf){cancelAnimationFrame(s.raf);s.raf=0;}
      if(s.cap) try{view.releasePointerCapture(s.pid);}catch(err){}
      if(!cancel&&e.clientX!=null){
        s.mx=e.clientX;s.my=e.clientY;s.alt=e.altKey;frame(s,true);}
      if(s.k==='pan') cv.space.style.cursor='';
      else {
        colHoldOff(s.box);
        (s.rs||[]).forEach(function(x){colHoldOff(x[0]);});
        colFront(cv,s.box);
        if(s.box.style.willChange) s.box.style.willChange='';
      }
      if(s.on){
        eat=true;setTimeout(function(){eat=false;},0);
        var A=window.SemApp||{};
        if(s.k==='move'){
          if(cancel||(s.nx===s.x0&&s.ny===s.y0)) colBoxStyle(cv,s.box,s.it);
          else {
            /* exactly where you put it, and what it lies on is yours */
            colPutAt(cv,s.it,s.nx,s.ny);
            colBoxStyle(cv,s.box,s.it);
            colNormalise(cv);colExtent(cv);
            colOver(cv,[s.it]);
            colSaveQuiet(cv.model,true);
          }
        } else if(s.k==='size'){
          if(cancel) colBoxStyle(cv,s.box,s.it);
          else {
            s.it.box.w=s.nw||s.w0;
            if(s.nh) s.it.box.h=s.nh;
            colBoxStyle(cv,s.box,s.it);
            colExtent(cv);
            /* what you sized it over by its height is yours; a width
               alone names nothing new: what its content wraps onto, and
               what it is widened across, is moved (colOver) */
            colOver(cv,[s.nh&&s.nh!==s.h0?s.it:{it:s.it,wo:true}]);
            colSaveQuiet(cv.model,true);
            if(A.resizeEmbeds) A.resizeEmbeds(s.box);
          }
        } else colScrollTo(cv,view.scrollLeft,view.scrollTop);
      }
      /* what changed while the pointer was down, and what a box made
         narrower now wraps onto, settled now that it is let go */
      if(cv.owe||(s.on&&!cancel&&s.k!=='pan')) colSettle(cv);
    }
    cv.end=end;
    /* let go by something else, as Esc lets go (colLetGo): and the
       release of the pointer that held it is not a click on what it is
       released over */
    cv.letGo=function(){
      var s=cv.g; if(!s) return null;
      end({pointerId:s.pid},true);
      function up(e){
        if(e.pointerId!==s.pid) return;
        document.removeEventListener('pointerup',up,true);
        document.removeEventListener('pointercancel',up,true);
        if(e.type==='pointerup'){eat=true;setTimeout(function(){eat=false;},0);}
      }
      if(s.on){document.addEventListener('pointerup',up,true);
        document.addEventListener('pointercancel',up,true);}
      return s;
    };
    view.addEventListener('lostpointercapture',function(e){
      if(cv.g&&cv.g.pid===e.pointerId) end(e,true);});
    /* the click a drag ends with is not a click on what it ended over */
    view.addEventListener('click',function(e){
      if(eat){e.preventDefault();e.stopPropagation();eat=false;}},true);
    /* the corner, double-clicked: as tall as its content again */
    view.addEventListener('dblclick',function(e){
      var t=e.target;
      if(!t.classList||!t.classList.contains('col-grip')) return;
      if(colPlaying(cv.sh)) return;
      var box=boxOf(t),it=box&&colItemById(cv.model,box.dataset.col);
      /* a shape has no content to be as tall as */
      if(!it||!it.box||!it.box.h||it.k==='shape') return;
      delete it.box.h;
      colBoxStyle(cv,box,it);colExtent(cv);
      colSaveQuiet(cv.model,true);
      /* as tall as its content: measured, and what it now lies over is
         moved down */
      (cv.stale||(cv.stale={}))[it.id]=1;colSettle(cv);
    });
    /* the keyboard: a box with focus moves on the arrows (8px, Shift
       40px) and is sized on Ctrl/Cmd+arrows; the view itself pans on
       them, which a focused scroller does by itself */
    view.addEventListener('keydown',function(e){
      /* Esc while the pointer is down: the box goes back where it was */
      if(e.key==='Escape'&&cv.g){
        e.preventDefault();e.stopPropagation();
        cv.letGo();return;
      }
      /* while it plays the arrows step the play (colPlayKey) */
      if(colPlaying(cv.sh)) return;
      var box=e.target;
      if(!box.classList||!box.classList.contains('col-box')) return;
      /* Delete (or Backspace) on a picked box takes it out, as Remove */
      if((e.key==='Delete'||e.key==='Backspace')&&!e.ctrlKey&&!e.metaKey
         &&!e.altKey&&box.dataset.col){
        e.preventDefault();e.stopPropagation();
        colNudgeFlushAll();
        colRemove(colModel(cv.model.name)||cv.model,box.dataset.col);
        return;
      }
      var d={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],
        ArrowDown:[0,1]}[e.key];
      if(!d||e.altKey) return;
      var it=colItemById(cv.model,box.dataset.col); if(!it||!it.box) return;
      e.preventDefault();e.stopPropagation();
      var step=e.shiftKey?40:COL_SNAP,b=it.box;
      /* the run's record of this box: its width alone changed so far,
         or -- once the keys move it, or give it a height -- its place is
         yours (colOver) */
      var n=(cv.nIds||(cv.nIds={}))[it.id]
        ||(cv.nIds[it.id]={it:it,wo:true});
      var mn=colBoxMin(it.k);
      if(e.ctrlKey||e.metaKey){
        if(d[0]){b.w=colClamp(b.w+d[0]*step,mn[0],4000);cv.nW=box;}
        else {b.h=colClamp((b.h||colHt(cv,it))+d[1]*step,mn[1],4000);
          n.wo=false;}
      } else {colPutAt(cv,it,b.x+d[0]*step,b.y+d[1]*step);n.wo=false;}
      colBoxStyle(cv,box,it);
      colNudgeSoon(cv,box);
    });
    /* Ctrl/Cmd+wheel (and a trackpad's pinch) zooms about the pointer,
       once a frame; any other wheel scrolls, Shift+wheel sideways. Not
       while a box is held: its place is worked out at the zoom it was
       pressed at */
    view.addEventListener('wheel',function(e){
      if(!(e.ctrlKey||e.metaKey)) return;
      e.preventDefault();
      if(cv.g) return;
      var dy=e.deltaMode===1?e.deltaY*16:e.deltaY;
      cv.wz=(cv.wz||cv.z)*Math.exp(-dy*0.0015);
      cv.wx=e.clientX;cv.wy=e.clientY;
      if(!cv.raf) cv.raf=requestAnimationFrame(function(){
        cv.raf=0;
        var r=view.getBoundingClientRect(),z2=cv.wz;cv.wz=0;
        colZoomAt(cv,z2,cv.wx-r.left,cv.wy-r.top);
      });
    },{passive:false});
    view.addEventListener('scroll',function(){
      cv.sx=view.scrollLeft/cv.z;cv.sy=view.scrollTop/cv.z;
      colViewSoon(cv);
      /* a box held while the wheel scrolls the canvas follows the
         pointer (frame adds the scroll since the press) */
      var s=cv.g;
      if(s&&s.on&&s.k!=='pan') colFrameSoon(s);
    },{passive:true});
  }
  /* ---- Undo for a collection ----
     A collection open as `pres` is undone as a deck is (histState in
     10-decks.js takes these two when pres is one): its items and its
     layout. Whether an item's drawer is folded is a way of looking, not
     content, so it stays out: the snapshot drops it and a restore keeps
     the current folds, as with a section's fold. */
  function colHistItems(p){
    return (p.items||[]).map(function(it){
      if(!it.fold) return it;
      var o={};
      Object.keys(it).forEach(function(k){if(k!=='fold') o[k]=it[k];});
      return o;
    });
  }
  /* Undoing a move does not redraw. When what comes back differs from
     what is drawn only in where boxes sit and how big they are, the
     boxes are put there in place, by the same quiet path a drop takes.
     Anything else is drawn again, and the box (or the canvas) that had
     the focus gets it back. Redrawing every box is slow and drops the
     keyboard focus with the box it rebuilt. */
  function colSansBoxes(list){
    return JSON.stringify(list||[],function(k,v){
      return (k==='box'||k==='fold'||k==='on')?undefined:v;});
  }
  function colHistRestore(d){
    var items=Array.isArray(d.items)?d.items:[];
    var canvas=d.layout==='canvas';
    var A=window.SemApp||{};
    var sh=A.shells&&A.shells[colKey(pres.name)],cv=sh&&sh._cv;
    /* how it plays is part of the step (histState) and changes nothing
       drawn except the row's own Follow */
    var pl=colPlayNorm(d.play); if(pl) pres.play=pl; else delete pres.play;
    function keep(){
      /* persist without recording a new history entry, as histRestore
         does */
      source='draft';
      deckChanged();
      draftSet(pres.name||'untitled',JSON.stringify(pres));
      deckMetaSet(pres.name||'untitled',{edited:Date.now()});
      status();scheduleAutosave();
    }
    if(cv&&cv.model===pres&&canvas===colIsCanvas(pres)&&!sh.el.hidden
       &&sh._colDrawn&&sh._colDrawn.model===pres
       &&sh._colDrawn.view===deckViewGen
       &&colSansBoxes(pres.items)===colSansBoxes(items)){
      var moved=[],refit=[];
      pres.items.forEach(function(it,i){
        var nb=items[i].box||null,ob=it.box||null;
        /* and what it rides, which is part of where it is */
        var no=items[i].on||null,oo=it.on||null;
        if(JSON.stringify(ob)===JSON.stringify(nb)
           &&JSON.stringify(oo)===JSON.stringify(no)) return;
        if(nb) it.box=nb; else delete it.box;
        if(no) it.on=no; else delete it.on;
        moved.push(it);
        if(!ob||!nb||ob.w!==nb.w||ob.h!==nb.h) refit.push(it);
      });
      keep();
      cv.ride=colRideMap(pres);
      moved.forEach(function(it){
        var g=cv.boxes[it.id]; if(!g) return;
        g.classList.toggle('col-rider',!!cv.ride.host[it.id]);
        colBoxStyle(cv,g,it);});
      /* a box at a different width than its content was measured at has a
         different height, so it is owed a measuring, in view too. The
         pass from the old width's height would permanently move what is
         under it. Back at the width it was measured at (the undo of a
         resize), the measurement holds unless it is no longer known for
         real (colStaleNext). */
      refit.forEach(function(it){
        var b=it.box;
        if(b&&!b.h&&(cv.hw[it.id]!==b.w+'px'||!cv.real[it.id]))
          (cv.stale||(cv.stale={}))[it.id]=1;});
      /* the places come back, the heights are today's: the canvas
         settles (what the PASS moves is kept as part of this step) */
      colSettle(cv);
      colExtent(cv);
      sh._colDrawn.sig=colDrawSig(pres);
      if(refit.length&&A.resizeEmbeds)
        A.resizeEmbeds(refit.length===1?cv.boxes[refit[0].id]:cv.plane);
      colPlaySync(sh);
      colPlacePending(cv);
      return;
    }
    var folds={};
    (pres.items||[]).forEach(function(it){if(it.fold) folds[it.id]=1;});
    pres.items=items;
    pres.items.forEach(function(it){if(folds[it.id]) it.fold=1;});
    if(canvas) pres.layout='canvas'; else delete pres.layout;
    keep();
    var ae=document.activeElement,fid=null,fview=false;
    if(cv&&ae&&cv.view.contains(ae)){
      var fb=ae.closest&&ae.closest('.col-box');
      if(fb&&fb===ae) fid=fb.dataset.col; else fview=ae===cv.view;
    }
    colRefresh(pres.name);
    var cv2=sh&&sh._cv;
    var back=cv2&&((fid&&cv2.boxes[fid])||((fid||fview)&&cv2.view));
    if(back) try{back.focus({preventScroll:true});}catch(e){}
  }
  /* ---- the doors ------------------------------------------------------ */
  window.SemCollect={
    card:colCollectCard,
    showing:colCollectShowing,
    open:openCollection,
    names:colNames,
    /* show an item: its card in the feed, its box on the canvas */
    show:colBringIntoView,
    /* play a canvas: (name, 'start'|'next'|'back'|'all'|'none'|'to'|
       'stop'|'state', id). Returns where it has got to. */
    play:colPlayDo,
    /* Create slides on a collection's tab: its Make slides */
    slides:function(name){
      if(typeof cpsMakeDialog==='function') cpsMakeDialog(name);},
    /* File's rows on a collection's tab */
    rename:function(name){
      var m=colModel(name); if(m) colRename(m);},
    remove:function(name){
      if(typeof askDeleteDeck!=='function'
         ||typeof deletePresByName!=='function') return;
      askDeleteDeck(name,function(){
        deletePresByName(name);
        renderPresTabs();
      });
    }
  };
  function colBoot(){
    var nb=$('#pr-newcol');
    if(nb) nb.addEventListener('click',function(){newCollection();});
    var cs=$('#ab-collect');
    if(cs) cs.addEventListener('click',function(e){
      e.stopPropagation();colCollectShowing(cs);});
    /* before the editor's own last write (20-notes-and-tables.js) */
    window.addEventListener('pagehide',function(){
      if(colWordsKeep) colWordsKeep();},true);
    /* a run of arrow-key moves ends, and is kept as its own step, before
       the next pointer press or other key can change the collection
       (colNudgeSoon) */
    document.addEventListener('pointerdown',function(){
      if(colNudgeCv) colNudgeFlushAll();},true);
    document.addEventListener('keydown',function(e){
      var cv=colNudgeCv; if(!cv) return;
      if(e.target===cv.nBox&&/^Arrow/.test(e.key)) return;
      if(/^(Shift|Control|Meta|Alt)$/.test(e.key)) return;
      colNudgeFlushAll();
    },true);
    /* the window's own scrollbar gutter, kept for the notebooks, is an
       empty strip beside a canvas, which scrolls itself (colGutter) */
    document.addEventListener('sem:activate',colGutter);
    /* a font arriving, the browser's zoom, or a window resize draws every
       box's content anew (colRedrawn). Not a resize event the page sends
       itself for an embed (resizeEmbeds, app.js), since nothing changed
       size. */
    if(document.fonts&&document.fonts.addEventListener)
      document.fonts.addEventListener('loadingdone',colRedrawn);
    var wsz=colWinSize();
    window.addEventListener('resize',function(){
      var w=colWinSize(); if(w===wsz) return;
      wsz=w;colRedrawn({resized:true});
    });
    /* Ctrl+Z and Ctrl+Y (Ctrl+Shift+Z) in a collection's tab. The
       editor's own keys stand down while it is hidden, so a collection
       open as `pres` would otherwise have an undo history and no key for
       it. Not in a field (a note being written keeps the field's own
       undo), not under a menu or the picker, not at Home. Ctrl+S saves it
       from anywhere in the tab, with the words being typed. */
    document.addEventListener('keydown',function(e){
      if(!(e.ctrlKey||e.metaKey)||e.altKey) return;
      var k=e.key,z=(k==='z'||k==='Z'),y=(k==='y'||k==='Y'),
        s=(k==='s'||k==='S');
      if(!z&&!y&&!s) return;
      if(!deckEl.hidden||!isColPres(pres)) return;
      var A=window.SemApp||{};
      if(A.active!==colKey(pres.name)
         ||document.body.classList.contains('welcoming')) return;
      if(s){
        e.preventDefault();
        if(colWordsKeep) colWordsKeep();
        saveNow();
        return;
      }
      var t=e.target||{},tag=(t.tagName||'').toLowerCase();
      if(tag==='input'||tag==='textarea'||tag==='select'
         ||t.isContentEditable) return;
      if(colMenuEl||keySheet()) return;
      e.preventDefault();
      /* what a toast still offers to undo may be undone by this */
      docToastAway();
      colNudgeFlushAll();
      /* a box held by the pointer is let go where it was first: the
         undo is of what was done before it */
      var sh=A.shells[colKey(pres.name)],cv=sh&&sh._cv;
      if(cv&&cv.letGo) cv.letGo();
      if(y||e.shiftKey) redo(); else undo();
    });
  }
