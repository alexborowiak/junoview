/* 46d-merge-screen.js holds the screen for looking at one slide in two
   branches and choosing what to take.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. What is different: 46c-slide-merge.js and
   46c2-merge-rows.js; the slide made of the two: 46c3-merge-make.js. */
  /* ---- The screen ---------------------------------------------------------
     A sheet over the editor, as History is. Down the left, the slides that
     are not the same on the two branches; over the list, the slide as this
     branch has it, as the other has it, and as it will be; under those, one
     block for each object (and one for the slide itself) with what is
     different about it, a line to choose each. What both branches changed is
     shown side by side and one of the two pressed. Merge puts what was taken
     on the slide, one step of Ctrl+Z, and History has a version of it. */
  var mgNow=null;
  function mgWord(){return isStarboard()?'board':'slide';}
  /* does this presentation have a branch besides the one it is on? what is
     kept ready for a file's versions knows, without asking the store */
  function mgHasBranches(){
    var f=pres&&hfFiles[pres.name],on=histBranch||'';
    return !!(f&&f.ix&&f.ix.some(function(e){return (e.br||'')!==on;}));
  }
  function mgCan(){
    return !!pres&&!isLogbook()&&!isViewPres(pres)&&presKind(pres)!=='notes'
      &&!(typeof isColPres==='function'&&isColPres(pres));
  }
  /* the row a menu has, where there is a branch to take from */
  function mgMenuRow(row,i){
    if(!mgHasBranches()) return;
    row('Merge from another branch',function(){
      mgOpen({sid:((pres.slides||[])[i]||{}).sid,at:i});},
      'Copy this '+mgWord()+' from another branch','merge');
  }
  function mgClose(){
    var st=mgNow;
    mgNow=null;
    if(st&&st.ov) st.ov.remove();
    window.removeEventListener('keydown',mgKeys,true);
  }
  function mgKeys(e){
    if(!mgNow) return;
    var dlg=$('#ask-dlg');
    if(dlg&&!dlg.hidden) return;
    if(e.target&&e.target.tagName==='SELECT'&&e.key!=='Escape'){
      e.stopImmediatePropagation();return;}
    if(e.key==='Escape'){
      e.preventDefault();e.stopImmediatePropagation();mgClose();return;}
    /* what was merged is saved from here as from anywhere */
    if(fileKey(e)&&/^s$/i.test(e.key)) return;
    if((e.ctrlKey||e.metaKey)&&!e.altKey&&/^[zy]$/i.test(e.key)){
      e.preventDefault();e.stopImmediatePropagation();
      mgUndo(/^y$/i.test(e.key)||e.shiftKey);
      return;
    }
    /* nothing typed here reaches the slide behind */
    if(e.key!=='Tab'&&e.key!=='Enter'&&e.key!==' ') e.stopImmediatePropagation();
  }
  /* o: {sid} or {at} the slide to look at, {vid} the version to take from,
     {file} when that version is the copy of a file being merged (60g) */
  function mgOpen(o){
    o=o||{};
    if(!mgCan()){toast('Slides of a presentation can be merged',4000);return;}
    mgClose();
    flushTextEdits();histSettle();
    ensureSids();
    (pres.slides||[]).forEach(function(s){ensureOids(s);});
    var sid=o.sid||((pres.slides||[])[o.at!=null?o.at:cur]||{}).sid||'';
    var ov=document.createElement('div');
    ov.className='deck-history deck-merge';ov.id='deck-merge';
    ov.setAttribute('role','dialog');
    ov.setAttribute('aria-label',o.file?'Merge the file'
      :'Merge from another branch');
    ov.innerHTML='<div class="dh-head"><span class="dh-t" id="mg-t"></span>'
      +'<span class="deck-spring"></span>'
      +'<label class="dh-vs"><span class="dh-vslab">Take from</span>'
      +'<select class="etm dh-vssel" id="mg-from"></select></label>'
      +'<button class="dbtn" id="mg-close">'+bic('exit')+' Close</button></div>'
      +'<div class="mg-main"><div class="mg-rail" id="mg-rail"></div>'
      +'<div class="mg-body"><div class="mg-frames" id="mg-frames"></div>'
      +'<div class="mg-tools" id="mg-tools"></div>'
      +'<div class="mg-list" id="mg-list"></div></div></div>'
      +'<div class="mg-foot"><span class="mg-say" id="mg-say" role="status">'
      +'</span><span class="deck-spring"></span>'
      +'<button class="dbtn" id="mg-undo">'+bic('undo')+' Undo</button>'
      +'<button class="dbtn" id="mg-all" hidden></button>'
      +'<button class="dbtn primary" id="mg-go"></button></div>';
    document.body.appendChild(ov);
    mgNow={ov:ov,sid:sid,pick:{},bases:{},baseOf:{},every:false,only:false,
      done:0,depth:undoStack.length,vid:o.vid||'',ix:[],free:[],
      file:o.file?o.vid||'':''};
    ov.querySelector('#mg-close').addEventListener('click',mgClose);
    ov.querySelector('#mg-undo').addEventListener('click',function(){mgUndo();});
    ov.querySelector('#mg-go').addEventListener('click',mgGo);
    ov.querySelector('#mg-all').addEventListener('click',mgGoAll);
    ov.querySelector('#mg-from').addEventListener('change',function(e){
      mgNow.vid=e.target.value;mgRead();});
    window.addEventListener('keydown',mgKeys,true);
    mgSayIn('Reading the versions…');
    var st=mgNow;
    histIndex().then(function(ix){
      if(mgNow!==st) return;
      st.ix=ix;
      if(!st.vid||!ix.some(function(e){return e.id===st.vid;})){
        var b=mgBranches(ix,histBranch||'').filter(function(x){
          return x.br!==(histBranch||'');})[0];
        st.vid=b?b.tip.id:'';
      }
      mgRead();
    });
    setTimeout(function(){var c=$('#mg-close');if(c) c.focus();},0);
  }
  function mgSayIn(t){
    var l=$('#mg-list');
    if(!l) return;
    $('#mg-frames').textContent='';$('#mg-tools').textContent='';
    l.innerHTML='<div class="selpane-empty" role="status"></div>';
    l.firstChild.textContent=t;
  }
  function mgEnt(id){
    return (mgNow.ix||[]).filter(function(e){return e.id===id;})[0]||null;}
  /* what the other side is called: its branch, or, of this same branch, the
     version by its name. A file being merged is "the file", and what is on
     screen "your copy": its branch is only where it is kept. */
  function mgOfFile(){return !!(mgNow.file&&mgNow.vid===mgNow.file);}
  function mgThere(){
    var e=mgEnt(mgNow.vid);
    if(mgOfFile()) return 'the file';
    if(!e) return 'the other branch';
    return (e.br||'')===(histBranch||'')?histLabel(e):mgBranchName(e.br);
  }
  function mgHere(){return mgOfFile()?'your copy':mgBranchName(histBranch);}
  /* "on" a branch, "in" a file */
  function mgOn(w){return (mgOfFile()?'in ':'on ')+w;}
  /* one of the two at the start of a line (a branch's name stays as it is
     written) */
  function mgFirst(w){
    return mgOfFile()?w.charAt(0).toUpperCase()+w.slice(1):w;}
  function mgFromFill(){
    var sel=$('#mg-from'),st=mgNow,on=histBranch||'';
    sel.textContent='';
    if(!st.vid){
      var o0=document.createElement('option');
      o0.value='';o0.textContent='Pick a version';
      sel.appendChild(o0);
    }
    mgBranches(st.ix,on).sort(function(a,b){
      return (a.br===on)-(b.br===on);}).forEach(function(b){
      var g=document.createElement('optgroup');
      g.label=b.br===on?mgBranchName(b.br)+', the branch you are on'
        :mgBranchName(b.br);
      b.list.forEach(function(e){
        var o=document.createElement('option');
        o.value=e.id;
        o.textContent=mgBranchName(b.br)+', '+histLabel(e)
          +(e===b.tip?' (the newest)':'');
        g.appendChild(o);
      });
      sel.appendChild(g);
    });
    sel.value=st.vid;
  }
  /* the version, and the versions the two come from, read once */
  function mgRead(){
    var st=mgNow;
    if(!st) return;
    mgFromFill();
    st.pick={};st.theirs=null;st.only=false;
    mgHead();
    st.ov.classList.toggle('mg-empty',!st.vid);
    if(!st.vid){
      $('#mg-rail').textContent='';
      mgSayIn('This presentation has one branch, '+mgHere()+'. Make a branch in '
        +'Home › History with Branch from here, or pick an older version above.');
      mgFoot();
      return;
    }
    mgSayIn('Reading this version and the pictures in this version…');
    mgFoot();
    var vid=st.vid;
    mgDeckRead(vid,mgOfFile()).then(function(d){
      if(mgNow!==st||st.vid!==vid) return null;
      if(!d){mgSayIn('That version could not be read.');return null;}
      st.theirs=d;
      return mgBasesRead();
    }).then(function(ok){
      if(mgNow!==st||st.vid!==vid||!ok) return;
      var rows=mgRows();
      /* a file with nothing the presentation here has not */
      if(mgOfFile()&&!rows.some(mgTakes)){
        mgClose();
        toast('Nothing to merge: “'+deckShownName(pres.name)
          +'” already has every '+mgWord()+' change in the file',7000);
        return;
      }
      /* the slide asked for, or, the same on both, the first that is not */
      if(!rows.some(function(r){return r.sid===st.sid;})){
        var f=rows.filter(function(r){return mgTakes(r);})[0]||rows[0];
        st.sid=f?f.sid:'';
      }
      mgDraw();
    });
  }
  /* a version as a deck (mgDeckOf). `own`: a file's copy, kept with the
     names its figures have here. */
  function mgDeckRead(id,own){
    return snapRead(id,own).then(function(d){return d?mgDeckOf(d):null;});
  }
  /* What a merge reads of a file, from its record: the figures and clips it
     carries are taken in, and its pictures of the project are in it, as one
     that names a picture where this branch has the picture is not another
     picture. Nor is a figure's copy under another name, or one a figure
     here had before it was updated. */
  function mgDeckOf(d){
    d=refsLike(normPres(d),pres,true);
    var ids=typeof projRefsIn==='function'?Object.keys(projRefsIn(d,{})):[],
      got={};
    return Promise.all(ids.map(function(x){
      return projBlobGet(x).then(function(s){if(s) got[x]=s;});
    })).then(function(){
      if(ids.length) projRefsSwap(d,got);
      return d;},function(){return d;});
  }
  function mgBasesRead(){
    var st=mgNow,want={};
    st.baseOf={};
    mgSids().forEach(function(sid){
      var id=mgBaseId(st.ix,histHead,st.vid,sid);
      st.baseOf[sid]=id;
      if(id&&id!==st.vid&&!st.bases[id]) want[id]=1;
    });
    if(st.vid) st.bases[st.vid]=st.theirs;
    return vsSeq(Object.keys(want),function(id){
      return mgDeckRead(id).then(function(d){if(d) st.bases[id]=d;});
    }).then(function(){mgGoneAll();return true;},function(){return true;});
  }
  /* ---- A picture a version does not hold ----
     A file can leave out the pictures of its older versions, with a
     placeholder in place of each (hfGone). A placeholder is nobody's
     change: it is the picture it names where this branch, the other or
     the version in common has that picture, and the picture that is here
     otherwise. */
  function mgGoneName(v){
    if(v.length>2000||v.indexOf('data:image/svg+xml;jvp=')!==0) return '';
    var m=hfGoneRe().exec(v);
    return m&&m[0]===v?m[1]:'';
  }
  function mgStrings(o,fn){
    if(!o||typeof o!=='object') return;
    Object.keys(o).forEach(function(k){
      if(typeof o[k]==='string') fn(o,k,o[k]); else mgStrings(o[k],fn);});
  }
  function mgGoneAll(){
    var st=mgNow;
    if(!st||!st.theirs) return;
    var list=[st.theirs];
    Object.keys(st.bases).forEach(function(id){
      if(list.indexOf(st.bases[id])<0) list.push(st.bases[id]);});
    st.gone=mgGoneFill(list,[pres],function(d){return {slides:d.slides};});
  }
  /* each placeholder in the decks of `list` made the picture it names,
     where one of them or of `from` has it (`part(d)`: as much of a deck as
     is looked at). Returns those with a placeholder left. */
  function mgGoneFill(list,from,part){
    var lens={},got={},out=[];
    list.forEach(function(d){
      var has=false;
      mgStrings(part(d),function(o,k,v){
        var n=mgGoneName(v);
        if(n){lens[vsNameLen(n)]=1;has=true;}
      });
      if(has) out.push(d);
    });
    if(!out.length) return out;
    from.concat(list).forEach(function(d){
      var has=hfHas(part(d),lens);
      Object.keys(has).forEach(function(n){got[n]=has[n];});
    });
    return out.filter(function(d){
      var left=false;
      mgStrings(part(d),function(o,k,v){
        var n=mgGoneName(v),s=n&&(got[n]||vsKnownStr(n));
        if(s) o[k]=s; else if(n) left=true;
      });
      return left;
    });
  }
  /* slide `s` with each placeholder left in it as `like` has the same thing */
  function mgGoneAs(d,s,like){
    if(!s||!like||!mgNow.gone||mgNow.gone.indexOf(d)<0) return s;
    var out=deep(s);
    (function pair(o,w){
      if(!o||typeof o!=='object'||!w||typeof w!=='object') return;
      Object.keys(o).forEach(function(k){
        var v=o[k],x=w[k];
        if(Array.isArray(o)&&v&&v.oid)
          x=w.filter(function(y){return y&&y.oid===v.oid;})[0];
        if(typeof v==='string'){
          if(typeof x==='string'&&mgGoneName(v)) o[k]=x;
        } else pair(v,x);
      });
    })(out,like);
    return out;
  }
  function mgSids(){
    var out=[],seen={};
    [pres,mgNow.theirs].forEach(function(d){
      ((d&&d.slides)||[]).forEach(function(s){
        if(s&&s.sid&&!seen[s.sid]){seen[s.sid]=1;out.push(s.sid);}});});
    return out;
  }
  function mgAt(d,sid){
    var n=-1;
    ((d&&d.slides)||[]).forEach(function(s,i){if(s&&s.sid===sid) n=i;});
    return n;
  }
  /* one slide of the three: what mgCompare and mgMake are given. This
     branch's is a copy in the form a version has, so a key written another
     way is not a difference */
  function mgCtx(sid){
    var st=mgNow,base=st.bases[st.baseOf[sid]]||null;
    if(!st.mine||st.mineGen!==deckGen){
      st.mine=normPres(pres);st.mineGen=deckGen;}
    var c={base:base,mine:st.mine,theirs:st.theirs,mi:mgAt(st.mine,sid),
      ti:mgAt(st.theirs,sid),bi:mgAt(base,sid)};
    c.ms=c.mi<0?null:c.mine.slides[c.mi];
    c.ts=c.ti<0?null:c.theirs.slides[c.ti];
    c.bs=c.bi<0?null:base.slides[c.bi];
    c.ts=mgGoneAs(c.theirs,c.ts,c.ms);
    c.bs=mgGoneAs(base,c.bs,c.ms);
    return c;
  }
  /* every slide either has, in this branch's order, with what became of it */
  function mgRows(){
    var st=mgNow,list=[];
    if(!st.theirs) return list;
    mgSids().forEach(function(sid){
      var c=mgCtx(sid),w='',cmp=null;
      if(c.ms&&c.ts){
        w=mgSlideSame(c.ms,c.ts)?'same':!c.bs?'diff'
          :mgSlideSame(c.bs,c.ms)?'theirs':mgSlideSame(c.bs,c.ts)?'mine':'both';
        /* what is not alike and nobody can take is no change of theirs */
        if(w!=='same'&&w!=='mine'){
          cmp=mgCompare(c);
          if(!cmp.take&&!cmp.conflicts)
            w=c.bs&&!mgSlideSame(c.bs,c.ms)?'mine':'same';
        }
      }
      else if(c.ts) w=c.bs?'back':'add';
      else w=c.bs?'del':'here';
      list.push({sid:sid,c:c,cmp:cmp,st:w,
        clash:(w==='back'&&!mgSlideSame(c.bs,c.ts))
          ||(w==='del'&&!mgSlideSame(c.bs,c.ms))});
    });
    /* a slide only the other has, where it would go */
    var out=list.filter(function(r){return r.c.mi>=0;});
    list.forEach(function(r){
      if(r.c.mi>=0) return;
      var prev=-1,T=st.theirs.slides;
      for(var i=r.c.ti-1;i>=0&&prev<0;i--)
        out.forEach(function(x,n){if(x.sid===T[i].sid) prev=n;});
      out.splice(prev+1,0,r);
    });
    return out;
  }
  /* is there anything there to take */
  function mgTakes(r){
    return r.st==='theirs'||r.st==='both'||r.st==='diff'||r.st==='add'
      ||(r.st==='back'&&r.clash)||r.st==='del';
  }
  function mgRowSay(r){
    var T=mgOn(mgThere()),both=mgOn('both');
    return r.st==='same'?'The same '+both
      :r.st==='theirs'?'Changed '+T
      :r.st==='mine'?'Changed here only'
      :r.st==='both'?'Changed '+both
      :r.st==='diff'?'Not the same'
      :r.st==='add'?'Only '+T
      :r.st==='back'?'Deleted here'+(r.clash?', changed '+T:'')
      :r.st==='del'?'Deleted '+T+(r.clash?', changed here':'')
      :'Only here';
  }
  /* what can be taken of a slide with nothing to decide: every change that
     only the other side made. null: nothing, or only what both changed */
  function mgFree(r){
    if(r.st==='add'||(r.st==='del'&&!r.clash)) return {rows:[],open:0};
    if(r.st!=='theirs'&&r.st!=='both') return null;
    var cmp=r.cmp||mgCompare(r.c),all=[].concat.apply([],cmp.objs.map(function(o){
      return o.rows;})).concat(cmp.slide);
    var take=all.filter(function(w){return w.st==='theirs';});
    return take.length?{rows:take,cmp:cmp,open:all.filter(function(w){
      return w.st==='both';}).length}:null;
  }
  function mgDraw(){
    mgHead();
    mgRail();
    mgSlide();
  }
  function mgHead(){
    var st=mgNow,t=$('#mg-t');
    if(!t) return;
    t.textContent=mgOfFile()
      ?'Merge the file into “'+deckShownName(pres.name)+'”'
      :'Merge into “'+(pres.name||'this presentation')+'”, on '+mgHere();
  }
  function mgName(r){
    var d=r.c.mi>=0?r.c.mine:r.c.theirs,s=r.c.ms||r.c.ts;
    return withDeck(d,function(){return slideTitle(s)||'';});
  }
  function mgNo(r){
    return r.c.mi>=0?withDeck(r.c.mine,function(){return slideNo(r.c.mi);})
      :withDeck(r.c.theirs,function(){return slideNo(r.c.ti);});
  }
  function mgRail(){
    var st=mgNow,rail=$('#mg-rail'),rows=mgRows();
    rail.textContent='';
    /* one page in all, a board's or a poster's: nothing to pick */
    st.ov.classList.toggle('mg-one',rows.length<2);
    st.free=rows.length<2?[]:rows.filter(mgFree);
    var lab=document.createElement('label');
    lab.className='dh-every mg-every';
    var cb=document.createElement('input');
    cb.type='checkbox';cb.id='mg-every';cb.checked=st.every;
    cb.addEventListener('change',function(){st.every=cb.checked;mgRail();});
    lab.appendChild(cb);
    lab.appendChild(document.createTextNode(' Every '+mgWord()));
    rail.appendChild(lab);
    var shown=rows.filter(function(r){
      return st.every||r.sid===st.sid||r.st!=='same';});
    if(!shown.length){
      var no=document.createElement('div');
      no.className='selpane-empty';
      no.textContent='Every '+mgWord()+' is the same '+mgOn('both')+'.';
      rail.appendChild(no);
    }
    shown.forEach(function(r){
      var b=document.createElement('button');
      b.type='button';b.className='mg-sl st-'+r.st+(r.sid===st.sid?' on':'');
      b.dataset.sid=r.sid;
      b.setAttribute('aria-pressed',String(r.sid===st.sid));
      var d=r.c.mi>=0?r.c.mine:r.c.theirs,s=r.c.ms||r.c.ts,pic=null;
      /* in its page's own shape, no taller than it is easy to look past */
      var pg=mgPage(d,s),k=Math.min(168/pg.w,104/pg.h),ph=Math.round(pg.h*k);
      try{pic=withDeck(d,function(){return miniOf(s,ph);});}
      catch(e){pic=null;}
      if(pic){
        pic.style.width=Math.round(pg.w*k)+'px';
        pic.style.height=ph+'px';
        b.appendChild(pic);
      }
      var n=document.createElement('span');
      n.className='mg-sln';
      n.textContent=(r.c.mi<0?'':mgNo(r)+'  ')
        +(mgName(r)||'Untitled '+mgWord());
      b.appendChild(n);
      var w=document.createElement('span');
      w.className='mg-slw';w.textContent=mgRowSay(r);
      b.appendChild(w);
      b.addEventListener('click',function(){
        if(st.sid===r.sid) return;
        st.sid=r.sid;st.pick={};st.only=false;st.said='';
        mgRail();mgSlide();});
      rail.appendChild(b);
    });
    var on=rail.querySelector('.mg-sl.on');
    if(on) on.scrollIntoView({block:'nearest'});
  }

  /* ---- The slide, drawn ----
     By the one renderer every preview of a slide uses (buildSlideNode),
     in its page's own shape; a board's as much of it as its objects
     reach. */
  function mgPage(d,s){
    return withDeck(d,function(){
      var p=pageOf(s);
      return {w:Math.round(540*p.aw/p.ah),h:540};});
  }
  function mgRegion(d,s,pg){
    var r={l:0,t:0,r:100,b:100},c=mgNow&&mgNow.c;
    /* (the same of it in every frame) */
    if(presKind(d)==='starboard') (s.annots||[]).concat(
      (c&&c.ms&&c.ms.annots)||[],(c&&c.ts&&c.ts.annots)||[]).forEach(function(a){
      if(!a||a.hide) return;
      var x=a.k==='arrow'?Math.min(a.x1,a.x2):a.x||0,
        y=a.k==='arrow'?Math.min(a.y1,a.y2):a.y||0,
        w=a.k==='arrow'?Math.abs(a.x2-a.x1):a.w||20,
        h=a.k==='arrow'?Math.abs(a.y2-a.y1):(a.h||a.fh||12);
      r.l=Math.min(r.l,x-2);r.t=Math.min(r.t,y-2);
      r.r=Math.max(r.r,x+w+2);r.b=Math.max(r.b,y+h+2);
    });
    return {x:r.l/100*pg.w,y:r.t/100*pg.h,w:(r.r-r.l)/100*pg.w,
      h:(r.b-r.t)/100*pg.h};
  }
  /* the slide `i` of `d` in `box`, no wider than it and no taller than `max`:
     {node, k, pg}. `at` (pixels of the page): that part of it alone */
  function mgPut(box,d,i,max,at){
    var s=d.slides[i],pg=mgPage(d,s),node=null;
    try{node=withDeck(d,function(){
      return buildSlideNode(i,true,null,[pg.w,pg.h]);});}catch(e){node=null;}
    if(!node) return null;
    /* a board goes on past the part of it that is its page */
    box.style.background=presKind(d)==='starboard'?node.style.background:'';
    return mgFit(box,node,pg,at||mgRegion(d,s,pg),max);
  }
  function mgFit(box,node,pg,at,max){
    var w=box.clientWidth||300,k=Math.min(w/at.w,max/at.h);
    box.style.height=Math.round(at.h*k)+'px';
    node.setAttribute('inert','');
    node.setAttribute('aria-hidden','true');
    node.style.position='absolute';
    node.style.left=Math.round((w-at.w*k)/2)+'px';node.style.top='0';
    node.style.transformOrigin='top left';
    node.style.transform='scale('+k.toFixed(4)+') translate('
      +(-at.x).toFixed(2)+'px,'+(-at.y).toFixed(2)+'px)';
    box.appendChild(node);
    return {node:node,k:k,pg:pg,box:box};
  }
  function mgFrame(host,cap,cls){
    var c=document.createElement('div');
    c.className='mg-fr '+cls;
    var t=document.createElement('span');
    t.className='mg-cap';t.textContent=cap;
    c.appendChild(t);
    var b=document.createElement('div');
    b.className='mg-page';
    c.appendChild(b);
    host.appendChild(c);
    return b;
  }
  /* the deck with the slide in it, for the last frame: what the slide needs
     of its deck comes along in a copy */
  function mgWith(c,made){
    var d={};
    Object.keys(c.mine).forEach(function(k){d[k]=c.mine[k];});
    ['masters','components','layouts','types','tokens','cuts','scripts','bib',
      'bibg'].forEach(function(k){if(d[k]) d[k]=deep(d[k]);});
    d.slides=c.mine.slides.slice();
    var s=deep(made.slide);
    if(c.mi>=0) d.slides[c.mi]=s; else d.slides.splice(mgPlaceOf(c,d,s.sid),0,s);
    mgCarry(c,d,s);
    return {deck:d,i:d.slides.indexOf(s)};
  }
  function mgFrames(){
    var st=mgNow,host=$('#mg-frames'),c=st.c;
    host.textContent='';
    st.fr={};
    var max=Math.min(250,Math.round(window.innerHeight*0.27));
    function none(b,t){
      b.classList.add('mg-none');b.style.height=Math.round(max*0.6)+'px';
      b.textContent=t;
    }
    var T=mgOn(mgThere());
    var m=mgFrame(host,mgOfFile()?mgFirst(mgHere())
      :'This branch, '+mgHere(),'mg-mine');
    var t=mgFrame(host,mgFirst(mgThere()),'mg-theirs');
    var a=mgFrame(host,'After merging','mg-after');
    if(c.ms) st.fr.m=mgPut(m,c.mine,c.mi,max);
    else none(m,c.bs?'Deleted here':mgOfFile()?'Not in your copy'
      :'Not on this branch');
    if(c.ts) st.fr.t=mgPut(t,c.theirs,c.ti,max);
    else none(t,(c.bs?'Deleted ':'Not ')+T);
    /* where each line's ends are drawn, for one whose object is not taken */
    c.ends={mi:mgEnds(st.fr.m,c.mine,c.ms),ti:mgEnds(st.fr.t,c.theirs,c.ts)};
    st.afterBox=a;st.max=max;
    ['m','t'].forEach(function(w){
      if(st.fr[w]) st.fr[w].box.addEventListener('click',function(e){
        mgHit(w,e);});});
    mgAfter();
  }
  function mgEnds(f,d,s){
    var out={};
    if(!f||!s) return out;
    var layer=f.node.querySelector('.annot-layer');
    if(!layer) return out;
    (s.annots||[]).forEach(function(a,i){
      if(!a||a.k!=='arrow'||(!a.c1&&!a.c2)) return;
      try{out[i]=withDeck(d,function(){
        return arrowEnds(layer,s,deep(a),i);});}catch(e){}
    });
    return out;
  }
  function mgAfter(){
    var st=mgNow,b=st.afterBox,c=st.c;
    if(!b) return;
    b.textContent='';b.classList.remove('mg-none');
    st.fr.a=null;
    var made=mgMadeNow();
    st.made=made;
    if(!made){
      b.classList.add('mg-none');b.style.height=Math.round(st.max*0.6)+'px';
      b.textContent=(!c.ms||st.pick.del)?'No '+mgWord()+' here':'';
      return;
    }
    var w=mgWith(c,made);
    st.fr.a=mgPut(b,w.deck,w.i,st.max);
  }
  /* what the choices make: null where no slide is left */
  function mgMadeNow(){
    var st=mgNow;
    return mgMadeOf(st.c,st.cmp,st.pick);
  }
  function mgMadeOf(c,cmp,pick){
    if(!c.ms){
      if(!pick.whole) return null;
      var ts=deep(c.ts);
      ['sec','alt','lk','ci','cs','cp'].forEach(function(k){delete ts[k];});
      return {slide:ts,took:1,whole:1,
        list:(ts.annots||[]).map(function(o,i){
          return {r:{bi:-1,mi:-1,ti:i,t:c.ts.annots[i]},o:o,src:'t',got:1,
            links:'t'};})};
    }
    if(!c.ts) return pick.del?null:{slide:deep(c.ms),took:0,list:[]};
    return mgMake(c,cmp,pick);
  }
  /* a press on an object in a frame goes to its block */
  function mgHit(w,e){
    var st=mgNow,f=st.fr[w],hit=-1;
    [].slice.call(f.node.querySelectorAll('.an-item[data-idx]')).forEach(
      function(el){
        var r=el.getBoundingClientRect();
        if(e.clientX>=r.left-2&&e.clientX<=r.right+2&&e.clientY>=r.top-2
           &&e.clientY<=r.bottom+2) hit=+el.dataset.idx;});
    if(hit<0) return;
    var o=st.cmp.objs.filter(function(x){
      return (w==='m'?x.r.mi:x.r.ti)===hit;})[0];
    var el=o&&st.ov.querySelector('.mg-obj[data-key="'+o.key+'"]');
    if(!el){toast('That object is the same on both',2500);return;}
    el.scrollIntoView({block:'nearest'});
    mgShow(o,true);
    var b=el.querySelector('button');
    if(b) b.focus();
  }
  /* the object a block is about, outlined in the frames */
  function mgShow(o,on){
    var st=mgNow;
    if(!st||!st.fr) return;
    ['m','t','a'].forEach(function(w){
      var f=st.fr[w];
      if(!f) return;
      [].slice.call(f.node.querySelectorAll('.mg-hi')).forEach(function(x){
        x.classList.remove('mg-hi');});
      if(!on||!o) return;
      var i=w==='m'?o.r.mi:w==='t'?o.r.ti:mgAfterIdx(o);
      var el=i>=0?f.node.querySelector('.an-item[data-idx="'+i+'"]'):null;
      if(el){
        el.style.setProperty('--mg-w',(2.5/f.k).toFixed(1)+'px');
        el.classList.add('mg-hi');
      }
    });
  }
  function mgAfterIdx(o){
    var made=mgNow.made,hit=-1;
    ((made&&made.list)||[]).forEach(function(e,i){if(e.r===o.r) hit=i;});
    return hit;
  }
