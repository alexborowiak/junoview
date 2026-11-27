/* 57f-split.js: Split: one presentation made into several, the way back
   from Combine.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Split, the other way from Combine ----
     A presentation in a file is a run of the strip (a section is a
     presentation: its heading, its bottom tab), and New presentation
     makes a new one of those (partNewHere). A split cuts a run into
     runs: the slides stay where they are, in this file, and each piece
     after the first becomes a section named after the one it came from,
     "Results (2)", "Results (3)". The first piece keeps its name and
     place, so the talk's own slides stay the talk's own. It is one edit,
     so Ctrl+Z puts it back. A piece can be made a file of its own from
     its bottom tab (Make it a separate file), as any presentation in the
     file can.
       Split... (the Combine tab, a heading's or a bottom tab's menu)
         opens the dialog (#spl-dlg): which presentation, every N slides
         or every N MB, and the pieces it will make, named and listed
         before anything changes. The limits are kept per browser.
       A thumbnail's menu has Split into a new presentation here: this
         slide to the end of its presentation, named as you split it.
     A linked presentation is never split here: its slides belong to
     another file, split there. A slide and its versions are never
     separated: they count as one slide and are weighed together. The
     megabytes are the fold rule's (partBytes): a slide's JSON plus the
     clips and figure copies it carries, a shared one counted once in a
     piece. A slide bigger than the limit is a piece by itself. */
  var SPL_KEY='junoview:split';
  function splCfg(){
    var o=null;
    try{o=JSON.parse(lsGet(SPL_KEY)||'null');}catch(e){o=null;}
    o=(o&&typeof o==='object')?o:{};
    var sl=parseInt(o.slides,10),mb=parseFloat(o.mb);
    return {by:o.by==='mb'?'mb':'slides',
      slides:(sl>=1&&sl<=9999)?sl:10,mb:(mb>0&&mb<=10000)?mb:5};
  }
  function splCfgSet(patch){
    var c=splCfg();
    Object.keys(patch||{}).forEach(function(k){c[k]=patch[k];});
    lsSet(SPL_KEY,JSON.stringify(c),true);
  }
  /* Where the cuts go, pure so a test can run it. `units` are a run's
     slides in order, a slide and its versions being one unit: {b, m}, its
     bytes and what it carries by key ({key: bytes}). `by` is 'slides'
     (cut every `limit` units) or 'mb' (cut before the unit that would take
     a piece over `limit` bytes). The result is each piece's length in
     units, never an empty one. */
  function splitPlan(units,by,limit){
    var out=[],n=0,size=0,seen={};
    function cost(u){
      var c=u.b||0,m=u.m||{};
      Object.keys(m).forEach(function(k){if(!seen[k]) c+=m[k];});
      return c;
    }
    units.forEach(function(u){
      if(n&&(by==='slides'?n>=limit:size+cost(u)>limit)){
        out.push(n);n=0;size=0;seen={};
      }
      size+=cost(u);
      Object.keys(u.m||{}).forEach(function(k){seen[k]=1;});
      n++;
    });
    if(n) out.push(n);
    return out;
  }
  /* the presentations in this file, as the bottom tabs name them */
  function splitRuns(){
    return shtTabs(shtRuns(),cur,partOwnBase());
  }
  function splitRunAt(i){
    var r=null;
    splitRuns().forEach(function(t){if(i>=t.at&&i<t.at+t.n) r=t;});
    return r;
  }
  /* why run `t` cannot be split, or '' */
  function splitRefusal(t){
    if(!pres) return 'Choose a presentation';
    if(!t) return 'Choose a presentation';
    if(t.part) return '“'+t.name+'” is linked from “'+t.deck
      +'”: split it there';
    return '';
  }
  /* the run as units: a slide and its versions together, weighed */
  function splitUnits(t){
    var out=[],i=t.at,end=t.at+t.n,ar,n,k,w,u;
    while(i<end){
      ar=altRun(i);
      n=ar?Math.max(1,Math.min(ar.at+ar.n,end)-i):1;
      u={at:i,n:n,b:0,m:{}};
      for(k=i;k<i+n;k++){
        w=slideWeight(pres.slides[k]);
        u.b+=w.b;
        Object.keys(w.m).forEach(function(key){u.m[key]=w.m[key];});
      }
      out.push(u);
      i+=n;
    }
    return out;
  }
  /* the pieces, in slides: [{at, n, bytes}] */
  function splitPieces(units,lens){
    var out=[],j=0;
    lens.forEach(function(len){
      var part=units.slice(j,j+len),seen={},b=0;
      part.forEach(function(u){
        b+=u.b;
        Object.keys(u.m).forEach(function(k){
          if(!seen[k]){seen[k]=1;b+=u.m[k];}});
      });
      out.push({at:part[0].at,n:part.reduce(function(a,u){return a+u.n;},0),
        bytes:b});
      j+=len;
    });
    return out;
  }
  /* names for `count` new pieces of `name`: "Results (2)", "Results (3)"
     -- never one a presentation here already has, the talk's own runs'
     names included ("talk (2)" is the second run of its own slides) */
  function splitNames(name,count){
    var taken={},stem=String(name||'').replace(/ \(\d+\)$/,'')||'Part';
    Object.keys(pres.sections||{}).forEach(function(k){
      var d=pres.sections[k]; if(d&&d.name) taken[d.name]=1;});
    splitRuns().forEach(function(t){taken[t.name]=1;});
    var out=[],k=2,nm;
    while(out.length<count){
      nm=stem+' ('+(k++)+')';
      if(!taken[nm]){taken[nm]=1;out.push(nm);}
    }
    return out;
  }
  /* The one edit: every piece after the first becomes a section of its
     own, named, arriving as the run's slides did. `pieces` comes from
     splitPieces. */
  function splitApply(t,pieces,names){
    if(!t||pieces.length<2) return 0;
    var d0=t.id?(pres.sections||{})[t.id]:null;
    pieces.slice(1).forEach(function(p,k){
      var id=secId(),d={name:names[k]};
      if(d0&&typeof d0.trans==='string') d.trans=d0.trans;
      secMap()[id]=d;
      for(var i=p.at;i<p.at+p.n;i++) if(pres.slides[i]) pres.slides[i].sec=id;
    });
    normSections();markDirty();refresh();
    return pieces.length;
  }
  /* ---- a thumbnail's menu: from this slide on, a new presentation ---- */
  function splitHere(i){
    var s=(pres.slides||[])[i],t=splitRunAt(i);
    var why=splitRefusal(t);
    if(!why&&s&&partOfSlide(s)) why=partSays(partOfSlide(s));
    if(!why&&i===t.at) why='This is the first slide of “'+t.name+'”';
    if(why){toast(why,6000);return;}
    var last=t.at+t.n-1,a=slideNo(i),b=slideNo(last);
    askText({title:'New section from here',
      value:splitNames(t.name,1)[0],ok:'Make the section',
      what:(a===b?'Slide '+a+' becomes':'Slides '+a+'–'+b+' become')
        +' a section of '+(a===b?'its':'their')+' own, after “'
        +t.name+'”, in this presentation. Ctrl+Z puts it back.'},
    function(v){
      v=(v==null)?'':String(v).trim();
      if(!v) return;
      /* the new one on screen: it is what you made */
      cur=i;activePane=-1;selAnnot=null;selSet=[];
      splitApply(t,[{at:t.at,n:i-t.at},{at:i,n:last-i+1}],[v]);
      toast('“'+v+'” is a section of its own. Ctrl+Z puts it back.',
        5000);
    });
  }
  /* ---- The dialog ----
     Built hidden in deck.html, inside #deck, keyed by DLG_KEYED: Escape
     is Cancel, Enter is Split. The run's units are weighed once as the
     dialog opens, and the limits redraw the list from them. */
  var splNow=null;
  function splEl(id){return document.getElementById(id);}
  function splitOpen(at){
    var d=splEl('spl-dlg'); if(!d||!pres) return;
    var runs=splitRuns(),t=splitRunAt(at==null?cur:at);
    /* on a linked one, the first that can be split */
    if(!t||t.part) t=runs.filter(function(r){return !r.part;})[0]||t;
    splNow={key:t?t.key:'',units:null};
    var sel=splEl('spl-which');
    if(sel){
      sel.innerHTML='';
      runs.forEach(function(r){
        var o=document.createElement('option');
        o.value=r.key;
        o.textContent=r.name+' — '+partCount(r.n)+(r.part?' (linked)':'');
        o.disabled=!!r.part;
        sel.appendChild(o);
      });
      sel.value=splNow.key;
      var row=splEl('spl-which-row'); if(row) row.hidden=runs.length<2;
    }
    var c=splCfg();
    splTick('spl-by-slides',c.by==='slides');splTick('spl-by-mb',c.by==='mb');
    var ns=splEl('spl-slides'),nm=splEl('spl-mb');
    if(ns) ns.value=String(c.slides);
    if(nm) nm.value=String(c.mb);
    splDraw();
    d.hidden=false;
  }
  function splTick(id,on){var i=splEl(id); if(i) i.checked=!!on;}
  function splitClose(){
    var d=splEl('spl-dlg'); if(d) d.hidden=true;
    splNow=null;
  }
  /* the run chosen, its plan, the list and the verb */
  function splPlanNow(){
    if(!splNow) return null;
    var t=null;
    splitRuns().forEach(function(r){if(r.key===splNow.key) t=r;});
    var why=splitRefusal(t);
    if(why) return {t:t,why:why,pieces:[]};
    if(!splNow.units||splNow.unitsFor!==t.at+':'+t.n){
      splNow.units=splitUnits(t);splNow.unitsFor=t.at+':'+t.n;}
    var c=splCfg();
    var lens=splitPlan(splNow.units,c.by,
      c.by==='mb'?c.mb*1048576:c.slides);
    var pieces=splitPieces(splNow.units,lens);
    return {t:t,why:'',c:c,pieces:pieces,
      names:[t.name].concat(splitNames(t.name,pieces.length-1))};
  }
  function splDraw(){
    var p=splPlanNow(); if(!p) return;
    var says=splEl('spl-says'),list=splEl('spl-list'),ok=splEl('spl-ok');
    var ti=splEl('spl-dlg-t');
    if(ti) ti.textContent=p.t?'Split “'+p.t.name+'”':'Split a presentation';
    if(list) list.innerHTML='';
    var n=p.pieces.length;
    if(ok){
      ok.disabled=n<2;
      ok.innerHTML=bic('cut')+' '+(n<2?'Split':'Split into '+n);
    }
    if(!says) return;
    if(p.why){says.textContent=p.why+'.';return;}
    if(n<2){
      says.textContent='“'+p.t.name+'” is '+(p.c.by==='mb'
        ?partFmtBytes(p.pieces[0]?p.pieces[0].bytes:0)+', not over '
          +p.c.mb+' MB'
        :partCount(slideNo(p.t.at+p.t.n-1)-slideNo(p.t.at)+1)+', not over '
          +p.c.slides)+': it stays one presentation.';
      return;
    }
    says.textContent='Makes '+n+' presentations in this file, each with '
      +'its own heading and bottom tab. The first keeps its name. '
      +'Ctrl+Z puts it back.';
    p.pieces.forEach(function(pc,k){
      var li=document.createElement('li');
      var b=document.createElement('b');b.textContent=p.names[k];
      li.appendChild(b);
      var a=slideNo(pc.at),z=slideNo(pc.at+pc.n-1);
      var sm=document.createElement('span');sm.className='spl-meta';
      sm.textContent=(a===z?'slide '+a:'slides '+a+'–'+z)
        +', '+partFmtBytes(pc.bytes);
      li.appendChild(sm);
      list.appendChild(li);
    });
  }
  function splitGo(){
    var p=splPlanNow();
    if(!p||p.why||p.pieces.length<2) return;
    var n=splitApply(p.t,p.pieces,p.names.slice(1));
    splitClose();
    if(n) toast('Split “'+p.t.name+'” into '+n+' sections. Ctrl+Z '
      +'puts it back.',6000);
  }
  function splitBoot(){
    var d=splEl('spl-dlg'); if(!d) return;
    var b=splEl('pz-split');
    if(b) b.addEventListener('click',function(){if(pres) splitOpen();});
    ['spl-close','spl-cancel'].forEach(function(id){
      var x=splEl(id); if(x) x.addEventListener('click',splitClose);});
    d.addEventListener('click',function(e){if(e.target===d) splitClose();});
    var ok=splEl('spl-ok');
    if(ok) ok.addEventListener('click',splitGo);
    var sel=splEl('spl-which');
    if(sel) sel.addEventListener('change',function(){
      if(!splNow) return;
      splNow.key=sel.value;splNow.units=null;splDraw();});
    ['slides','mb'].forEach(function(by){
      var r=splEl('spl-by-'+by);
      if(r) r.addEventListener('change',function(){
        if(r.checked){splCfgSet({by:by});splDraw();}});
      /* a number typed is that way chosen */
      var i=splEl(by==='mb'?'spl-mb':'spl-slides');
      if(!i) return;
      i.addEventListener('input',function(){
        var v=by==='slides'?parseInt(i.value,10):parseFloat(i.value);
        if(!(v>0)) return;
        var o={by:by};o[by]=v;splCfgSet(o);
        splTick('spl-by-'+by,true);splDraw();
      });
      i.addEventListener('change',function(){
        var v=by==='slides'?parseInt(i.value,10):parseFloat(i.value);
        if(!(v>0)) i.value=String(splCfg()[by]);
      });
    });
  }
