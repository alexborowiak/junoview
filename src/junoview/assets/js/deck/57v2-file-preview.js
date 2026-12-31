/* 57v2-file-preview.js: File control's preview of a file.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Preview ----
     What a file of the project holds, without opening it: a presentation's
     slides, a logbook's pages, a starboard, the notes of a notes page, a
     picture, an album's pictures, a references file's sources, a brand kit,
     a template's slides, and the words of any other file.
     Pointing at a file brings it up in the card Home's lists use
     (APP.pvCard), or nothing for a file with nothing in it. Pinned below, it
     is held at the foot of the page instead and shows the file picked or,
     with several ticked, each of them, so slides can be dragged from one
     into another. It stays there, whatever is picked, until it is unpinned.
       #fdp-pv   the pinned preview, drawn anew by fdpPvDraw (folderPageDraw,
                 and a row or tile picked: fdpPicked)
       State     fdpPref('pvpin') '1' while it is pinned: by the card's Pin
                 below, or Pin preview below over the files; fdpPref('pvh')
                 its height, dragged by its top edge */
  function fdpPvPinned(){return fdpPref('pvpin')==='1';}
  function fdpPvPin(on){
    fdpPrefSet('pvpin',on?'1':'');
    fdpPeekHide();
    var b=$('#fdp-pv-btn');
    if(b) b.setAttribute('aria-pressed',String(!!on));
    fdpPvDraw();
  }
  /* the card over the file pointed at, while the preview is not pinned */
  function fdpPeekHide(){if(APP.pvCard) APP.pvCard.hide();}
  function fdpPeekWatch(ov){
    var at=null;
    function off(){if(at&&APP.pvCard) APP.pvCard.hideSoon();at=null;}
    ov.addEventListener('pointerover',function(e){
      var row=e.target.closest&&e.target.closest(
        ':is(.ct-row,.pjt-row,.fdp-icon)[data-key]');
      if(row===at) return;
      off();
      /* (not under a finger, nor a drag going over the rows) */
      if(!row||e.pointerType==='touch'||e.buttons||fdpPvPinned()
         ||!APP.pvCard) return;
      at=row;
      var nm=fdpName(),key=row.dataset.key;
      APP.pvCard.over(row,'fdp:'+key,function(c){return fdpPeekFill(c,nm,key);});
    });
    ov.addEventListener('pointerleave',off);
  }
  function fdpPeekFill(c,nm,key){
    var deck=key.indexOf('d:')===0?key.slice(2):'',x=deck&&fdpPvDeck(nm,deck),
      o={w:172,
        pin:function(){fdpPicked(key);fdpPvPin(true);},
        open:function(){
          fdpPeekHide();
          if(deck) folderPageClose();
          projTabShow(nm,key);}};
    if(x){
      o.deck=x.d;o.title=x.name;o.sub=x.say;
      renderDeckPreview(c,deck,o);
      return true;
    }
    var p=null;
    try{p=!deck&&fdpPvPart(nm,key);}catch(e){}
    if(!p) return false;
    c.innerHTML='';
    c.appendChild(pvHead(p.name,p.say,o));
    var box=fdpEl('div','pv-part');box.appendChild(p.el);
    c.appendChild(box);
    return true;
  }
  /* the files looked at: the ticked ones when several are, else the one
     picked */
  function fdpPvKeys(){
    var t=fdpTicked();
    return t.length>1?t:pjtSel?[pjtSel]:[];
  }
  /* a row or tile picked, by a press or the keys: lit, and shown in the
     preview while it is pinned. That takes room from the list, so it waits
     until a second press could no longer be the other half of a
     double-click on that row. */
  var fdpPvT=0;
  function fdpPicked(key){
    pjtSel=key;
    if(!$('#deck-folder')) return;
    $$('#deck-folder :is(.ct-row,.pjt-row,.fdp-icon)').forEach(function(r){
      r.classList.toggle('is-sel',r.dataset.key===key);});
    clearTimeout(fdpPvT);
    fdpPvT=setTimeout(fdpPvDraw,350);
  }
  /* a note changed with File control up (a quick note, a reminder): the
     counts and the preview follow */
  var fdpNotesT=0;
  function fdpNotesSoon(){
    clearTimeout(fdpNotesT);
    fdpNotesT=setTimeout(folderPageLive,150);
  }
  /* nothing has been put in it yet: one slide or page with nothing on it */
  function fdpPvBlank(d){
    var s=(d.slides||[])[0];
    if((d.slides||[]).length!==1||!s) return !s;
    if((s.panes||[]).length||s.bg||s.title) return false;
    if(d.flow&&String(d.flow.text||'').trim()) return false;
    return !(s.annots||[]).some(function(a){return !a.flow;});
  }
  /* pictures side by side, each opened by a double-click when it is a file
     of the project */
  function fdpPvPics(nm,srcs){
    var w=fdpEl('div','fdp-pv-pics');
    srcs.slice(0,60).forEach(function(p){
      var im=document.createElement('img');im.alt=p.name||'';im.loading='lazy';
      if(p.name) im.title=p.name;
      if(p.src) im.src=p.src;
      else projBlobGet(p.id).then(function(s){if(s) im.src=s;});
      if(p.id) im.addEventListener('dblclick',function(){
        projTabShow(nm,'f:'+p.id);});
      w.appendChild(im);
    });
    if(srcs.length>60) w.appendChild(fdpEl('span','fdp-none',
      '+'+(srcs.length-60)+' more'));
    return w;
  }
  /* a file's words: a notebook's are its cells', one after another. The
     first `max` of them, or 0 for them all. */
  function fdpPvWords(f,max){
    if(max==null) max=8000;
    var t=String(f.text||'');
    if(/\.ipynb$/i.test(f.path||'')) try{
      t=(JSON.parse(t).cells||[]).map(function(c){
        return [].concat(c.source||'').join('');}).join('\n\n');
    }catch(e){}
    return !t.trim()?'':max&&t.length>max?t.slice(0,max)+'\n\u2026':t;
  }
  /* presentation `id` of the project, to preview: {m, d, k, name, say}, or
     null for one with nothing in it, not here, or a project itself */
  function fdpPvDeck(nm,id){
    var b=projRec(nm)||binderRec(nm),
      m=b&&b.members.filter(function(x){return x.deck===id;})[0],
      d=m&&folderDeck(id);
    if(!d||isBinderPres(d)) return null;
    var k=presKind(d)||'',n=fdpCountOf(d,k);
    if(!n||(k!=='notes'&&fdpPvBlank(d))) return null;
    return {m:m,d:d,k:k,name:binderShort(nm,m),say:fdpKindName(k)
      +(k==='starboard'?'':', '+n+' '+fdpUnit(k,n))};
  }
  /* what is shown for `key`: {name, say, el}, or null for nothing */
  function fdpPvPart(nm,key){
    var b=projRec(nm)||binderRec(nm),id=key.slice(2);
    if(!b) return null;
    if(key==='g:images'){
      var all=projImageRows(nm);
      return all.length?{name:'All images',say:all.length+' picture'
        +(all.length===1?'':'s'),el:fdpPvPics(nm,all.map(function(r){
          return r.k==='file'?{id:r.f.id,name:projBase(r.f.path)}
            :{src:r.src,name:r.fname};}))}:null;
    }
    if(key.indexOf('d:')===0){
      var x=fdpPvDeck(nm,id),el;
      if(!x) return null;
      if(x.k==='notes'){
        el=fdpEl('div','fdp-pv-notes');el.appendChild(jnMini(x.d,60));
      } else el=fdpTiles(nm,x.m,x.d);
      el.dataset.kind=x.k||'deck';
      return {name:x.name,say:x.say,el:el};
    }
    if(key.indexOf('a:')===0){
      var a=albGet(nm,id);
      return a&&a.pics.length?{name:a.name,say:'Photo album, '+a.pics.length
        +' picture'+(a.pics.length===1?'':'s'),
        el:fdpPvPics(nm,a.pics.map(function(p){
          var pf=projFile(nm,p);
          return {id:p,name:pf?projBase(pf.path):''};}))}:null;
    }
    if(key.indexOf('f:')!==0) return null;
    var f=projFile(nm,id),box=fdpEl('div');
    if(!f) return null;
    var name=projBase(f.path),kind=projKindOf(f);
    if(kind==='image')
      return {name:name,say:'Image',el:fdpPvPics(nm,[{id:id,name:name}])};
    if(kind==='bib'){
      var got=bibParse(f.text||'').entries,ks=Object.keys(got).sort();
      if(!ks.length) return null;
      box.className='fdp-pv-refs';
      ks.slice(0,200).forEach(function(k){
        box.appendChild(fdpEl('p','',bibFormat(got[k])));});
      return {name:name,say:'References, '+ks.length+' source'
        +(ks.length===1?'':'s'),el:box};
    }
    var kit=kitIsFile(f)&&kitParse(f.text||'');
    if(kit){
      box.className='fdp-pv-kit';kitPage(box,kit);
      return {name:name,say:'Brand kit',el:box};
    }
    var td=null;
    if(tplIsFile(f)) try{td=tplOne(JSON.parse(f.text||'').template);}catch(e){}
    if(td){
      box.className='fdp-pv-tpl';
      td.deck.slides.slice(0,12).forEach(function(s,i){
        var c=fdpEl('span');c.appendChild(fdpMini(td.deck,i,100));
        box.appendChild(c);});
      return {name:td.label||name,say:'Template',el:box};
    }
    var w=fdpPvWords(f);
    if(!w) return null;
    return {name:name,say:fdpFileKind(name),el:fdpEl('pre','fdp-pv-text',w)};
  }
  /* ...and what the pinned one says for a file it has nothing of to show */
  function fdpPvNone(nm,key){
    var b=projRec(nm)||binderRec(nm),id=key.slice(2),x,name,say='',
      why='Nothing in it yet';
    if(!b) return null;
    if(key==='g:images') name='All images';
    else if(key.indexOf('d:')===0){
      x=b.members.filter(function(m){return m.deck===id;})[0];
      if(!x) return null;
      name=binderShort(nm,x);x=folderDeck(id);
      if(x) say=fdpKindName(presKind(x)||'');
      else why='It is not in this browser yet';
    } else if(key.indexOf('a:')===0){
      x=albGet(nm,id);if(!x) return null;
      name=x.name;say='Photo album';
    } else {
      x=projFile(nm,id);if(!x) return null;
      name=projBase(x.path);say=fdpFileKind(name);
      if(x.text==null) why='This kind of file has no preview';
    }
    return {name:name,say:say,el:fdpEl('p','fdp-none',why+'.')};
  }
  /* the preview's heading: whose it is, what that is, and Open */
  function fdpPvHead(nm,key,p){
    var h=fdpEl('div','fdp-pv-h');
    h.appendChild(fdpEl('b','',p.name));
    h.appendChild(fdpEl('span','fdp-pv-say',p.say));
    h.appendChild(fdpEl('span','deck-spring'));
    h.appendChild(fdpBtn('open','Open','Open \u201c'+p.name+'\u201d',
      function(){
        if(key.indexOf('d:')===0) folderPageClose();
        projTabShow(nm,key);}));
    return h;
  }
  function fdpPvUnpin(){
    return fdpBtn('pin','Unpin','Show the preview only when you point at a file',function(){fdpPvPin(false);},'fdp-pv-unpin');
  }
  function fdpPvDraw(){
    clearTimeout(fdpPvT);fdpPvT=0;
    var ov=$('#deck-folder'),nm=fdpName(),was=$('#fdp-pv');
    if(!ov||!nm) return;
    var pin=fdpPvPinned()&&!!ov.querySelector(
        ':is(.ct-row,.pjt-row,.fdp-icon)[data-key]'),
      keys=pin?fdpPvKeys():[],parts=[];
    keys.forEach(function(k){
      var p=null;
      try{p=fdpPvPart(nm,k);}catch(e){}
      p=p||fdpPvNone(nm,k);
      if(p) parts.push([k,p]);
    });
    /* slides are picked in the preview: with their file gone from it, they
       are not picked out of sight */
    if(fdpPick&&!parts.some(function(p){return p[0]==='d:'+fdpPick.deck;}))
      fdpPick=null;
    if(!pin){if(was) was.remove();fdpPvRoom(ov,null);return;}
    var say=keys.join('\n'),pv=fdpEl('section');
    pv.id='fdp-pv';pv.dataset.keys=say;
    pv.setAttribute('aria-label','Preview');
    var g=fdpEl('div','fdp-pv-grip');
    g.title='Drag to make the preview taller or shorter';
    g.addEventListener('pointerdown',fdpPvSize);
    pv.appendChild(g);
    var box=fdpEl('div','fdp-pv-in');
    if(+fdpPref('pvh')) box.style.maxHeight=fdpPref('pvh')+'px';
    var hd=parts.length===1?fdpPvHead(nm,parts[0][0],parts[0][1])
      :fdpEl('div','fdp-pv-h');
    if(parts.length!==1){
      hd.appendChild(parts.length?fdpEl('b','',parts.length+' files ticked')
        :fdpEl('span','fdp-pv-say','Pick a file to see what is in it.'));
      hd.appendChild(fdpEl('span','deck-spring'));
    }
    hd.appendChild(fdpPvUnpin());
    pv.appendChild(hd);
    parts.forEach(function(x){
      if(parts.length>1) box.appendChild(fdpPvHead(nm,x[0],x[1]));
      x[1].el.classList.add('fdp-pv-el');
      x[1].el.dataset.key=x[0];
      box.appendChild(x[1].el);
    });
    pv.appendChild(box);
    var pk=fdpPick&&binderRec(nm)?pv.appendChild(
      fdpPickBar(nm,binderRec(nm))):null;
    var y=was&&was.dataset.keys===say&&was.querySelector('.fdp-pv-in'),
      top=y?y.scrollTop:0;
    if(was) was.replaceWith(pv);
    else {
      var files=$('#fdp-col>.fdp-files');
      if(!files) return;
      files.after(pv);
    }
    /* until a height is dragged, it takes what a short list leaves free */
    if(!+fdpPref('pvh')){
      var fl=$('#fdp-col>.fdp-files');
      var free=ov.clientHeight-190-(fl?fl.getBoundingClientRect().bottom
        -ov.getBoundingClientRect().top+ov.scrollTop:0);
      if(free>180)
        box.style.maxHeight=Math.round(Math.min(free,ov.clientHeight*.6))+'px';
    }
    if(top) box.scrollTop=top;
    fdpPvRoom(ov,pv);
    /* a message already up does not stand on the buttons just drawn */
    if(pk) toastClearOf(pk);
    /* the picked row is not left under the preview, which grows as its
       pictures load */
    var row=$('#deck-folder .is-sel'),at=Date.now();
    if(!row||(was&&was.dataset.keys===say)) return;
    var clear=function(){
      var over=row.getBoundingClientRect().bottom
        -pv.getBoundingClientRect().top;
      if(over>0&&Date.now()-at<1500) ov.scrollTop+=over+8;
    };
    clear();
    box.addEventListener('load',clear,true);
  }
  /* A row brought into view (the arrow keys, Tab, a file just made) stops
     above the preview, which stands on the foot of the page: its height,
     as it changes, is the page's scroll padding (deck.css). */
  var fdpPvSee=null;
  function fdpPvRoom(ov,pv){
    if(fdpPvSee){fdpPvSee.disconnect();fdpPvSee=null;}
    if(!pv){ov.style.removeProperty('--fdp-pv-h');return;}
    var set=function(){
      ov.style.setProperty('--fdp-pv-h',pv.offsetHeight+8+'px');};
    set();
    if(!window.ResizeObserver) return;
    fdpPvSee=new ResizeObserver(set);
    fdpPvSee.observe(pv);
  }
  /* its top edge dragged */
  function fdpPvSize(e){
    var box=$('#fdp-pv .fdp-pv-in'),ov=$('#deck-folder');
    if(!box||!ov||e.button!==0) return;
    e.preventDefault();
    var g=e.currentTarget,y=e.clientY,h=box.getBoundingClientRect().height,to=0;
    g.setPointerCapture(e.pointerId);
    function move(ev){
      to=Math.round(Math.max(70,Math.min(ov.clientHeight*.75,h+y-ev.clientY)));
      box.style.maxHeight=to+'px';
    }
    function up(){
      g.removeEventListener('pointermove',move);
      g.removeEventListener('pointerup',up);
      g.removeEventListener('pointercancel',up);
      if(to) fdpPrefSet('pvh',String(to));
    }
    g.addEventListener('pointermove',move);
    g.addEventListener('pointerup',up);
    g.addEventListener('pointercancel',up);
  }
