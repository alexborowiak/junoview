/* 30b-format-panel.js: the Format panel, every setting of what is selected
   in one place beside the page. Part of the deck editor's single IIFE (see
   00-page.js); it does not parse on its own. */
  /* ---- The Format panel ----
     One inspector pane with a section for each part of what is selected:
     its dot points, its highlight, its picture. FMP_SECS lists them in the
     order they are shown (and of a list its points come first: fmpSecs):
       id       the section's name in the browser's note of which are shut
       shut     it comes shut: it is not what the object is mostly for
       lit()    ...unless this says there is something of it to change,
                or said so since the object was selected
       name     its heading, or a function of `c` that says it
       on(c)    whether it has anything to set on what is selected
       sig(c)   what its rows depend on. The panel is built again when this
                changes; otherwise its rows only show their new values
       build(host,c)  makes its rows, with fmpKit's pieces
     `c` is what the panel is about (fmpCtx). A row reads the model each
     time it is shown (fxOnSync, as fxRange's rows do) and never keeps a
     value, so it is right after an undo and for the next object too.

     Pressing a slider or a number takes the focus, which closes the box
     being typed in. The words highlighted and the paragraphs the caret was
     in are noted first (fmpNote), so a section is still about them. */
  var FMP_SECS=[
    {id:'picture',name:fmiName,on:fmiOn,sig:fmiSig,build:fmiBuild},
    {id:'cells',name:fmnCellName,on:fmnCellOn,sig:fmnCellSig,
      build:fmnCellBuild,shut:true,lit:fmnCellLit},
    {id:'table',name:'Table',on:fmnOn,sig:fmnSig,build:fmnBuild},
    {id:'lbcells',name:fmuCellName,on:fmuOn,sig:fmuCellSig,
      build:fmuCellBuild,shut:true,lit:fmuLit},
    {id:'lbtable',name:'Table',on:fmuOn,sig:fmuSig,build:fmuBuild,
      shut:true,lit:function(){return false;}},
    {id:'chart',name:'Chart',on:fmcOn,sig:fmcSig,build:fmcBuild},
    {id:'code',name:'Code',on:fmkOn,sig:fmkSig,build:fmkBuild},
    {id:'clip',name:'Clip',on:fmvOn,sig:fmvSig,build:fmvBuild},
    {id:'web',name:'Web page',on:fmvWebOn,sig:fmvWebSig,build:fmvWebBuild},
    {id:'html',name:'HTML',on:fmvHtmlOn,sig:fmvHtmlSig,build:fmvHtmlBuild},
    {id:'words',name:'Words',on:fmwOn,sig:fmwSig,build:fmwBuild},
    {id:'shape',name:'Text shape',on:fmsOn,sig:fmsSig,build:fmsBuild,
      shut:true,lit:fmsLit},
    {id:'para',name:'Paragraph',on:fmqOn,sig:fmqSig,build:fmqBuild},
    {id:'list',name:fmlName,on:fmlOn,sig:fmlSig,build:fmlBuild},
    {id:'lbpoints',name:fmuPointName,on:fmuOn,sig:fmuPointSig,
      build:fmuPointBuild,shut:true,lit:function(){return !!fmuKind();}},
    {id:'highlight',name:'Highlight',on:fmhOn,sig:fmhSig,build:fmhBuild,
      shut:true,lit:fmhLit},
    {id:'form',name:'Shape',on:fmoShapeOn,sig:fmoShapeSig,
      build:fmoShapeBuild},
    {id:'fill',name:'Fill',on:fmbOn,sig:fmbSig,build:fmbBuild},
    {id:'outline',name:fmoName,on:fmoOn,sig:fmoSig,build:fmoBuild},
    {id:'ends',name:'Ends and bends',on:fmoEndsOn,sig:fmoEndsSig,
      build:fmoEndsBuild},
    {id:'effects',name:'Effects',on:fmeOn,sig:fmeSig,build:fmeBuild},
    {id:'place',name:'Size and place',on:fmzOn,sig:fmzSig,build:fmzBuild,
      shut:true}
  ];
  var fmpHeld=null;        /* fmpNote()'s, while a control has the focus */
  var fmpMade='';          /* the signature the rows were built for */
  var FMP_SHUT='jv-format-shut';
  /* Whether a section, or a "More" in one ('section+name'), is shut. The
     browser keeps what was chosen where that is not how it comes: 'id' for
     one shut, '!id' for one opened. A section comes open unless it says
     `shut`, and a "More" comes shut. */
  function fmpShut(id,v){
    var l=String(lsGet(FMP_SHUT)||'').split(' ').filter(Boolean),
      as=id.indexOf('+')>0||FMP_SECS.some(function(x){
        return x.id===id&&!!x.shut&&!(x.lit&&fmpLit(x));});
    if(v===undefined) return l.indexOf(id)>=0||(as&&l.indexOf('!'+id)<0);
    l=l.filter(function(x){return x!==id&&x!=='!'+id;});
    if(!!v!==as) l.push((v?'':'!')+id);
    lsSet(FMP_SHUT,l.join(' '));
    return !!v;
  }
  /* (a section that came open stays so while the same object is selected:
     the caret going from a highlighted word to a plain one shuts nothing) */
  var fmpLitOn={};
  function fmpLit(x){
    var a=fmpCtx().a;
    if(x.lit()) fmpLitOn[x.id]=a;
    return !!a&&fmpLitOn[x.id]===a;
  }
  /* ---- What it is about ----
     {s: the slide, a: the object shown, i: its index, n: its page,
      el: its editor while it is typed in (or, in a logbook, held open),
      lb: whether that is a logbook's running text,
      set: the paragraphs the caret or the highlight is in, or null,
      at: the caret or the highlighted words as runOffsets gives them,
      o: that, when there are words highlighted, or null,
      tbl: in a logbook's table, which cells those are (lbTblKeep),
      runs: ...and where they are a rectangle of them, the words of each
      row's [{s, e}]} */
  function fmpNote(){
    var el=activeTextEditable(),sel=window.getSelection();
    if(!el||txOwnA(el)||!sel||!sel.rangeCount) return null;
    var r=sel.getRangeAt(0);
    if(!el.contains(r.startContainer)||!el.contains(r.endContainer)) return null;
    var h={s:pres.slides[cur],a:txBoxOf(el),i:null,n:0,el:el,
      lb:el.classList.contains('lb-tx'),set:null,o:null};
    if(!h.a) return null;
    if(!h.lb){
      h.i=selAnnot;
      var n=textAt(h.s,h.a);h.n=n>0?n:0;
    }
    var all=paraEls(el);
    h.set=paraTouched(el,true).map(function(e){return all.indexOf(e);});
    h.at=runOffsets(el,r);
    if(!sel.isCollapsed) h.o=h.at;
    if(h.lb) fmpCells(h);
    return h;
  }
  function fmpCells(h){
    var K=lbTblPick(),l=h.o&&lbTblPicked(K);
    h.tbl=lbTblKeep(K);
    if(l) h.runs=l.map(function(x){
      var r=document.createRange();
      r.setStart(x[0],0);r.setEnd(x[1],x[1].childNodes.length);
      return runOffsets(h.el,r);
    });
  }
  /* every row asks, so the answer is kept until something changes, or for
     this turn of the browser at most */
  var fmpWas=null;
  function fmpCtx(){
    if(!fmpWas){fmpWas=fmpLook();Promise.resolve().then(fmpStale);}
    return fmpWas;
  }
  function fmpStale(){fmpWas=null;}
  function fmpLook(){
    var s=pres&&pres.slides[cur],live=s&&mode==='edit'?fmpNote():null;
    if(live) return live;
    var H=fmpHeld;
    if(H&&H.lb&&H.el.isConnected&&H.el.__tfxHold) return Object.assign({},H);
    if(H&&!H.lb&&H.s===s&&H.i===selAnnot&&!activeTextEditable())
      return {s:s,a:H.a,i:H.i,n:H.n,el:null,lb:false,set:H.set,o:H.o,
        at:H.at};
    var a=s&&mode==='edit'&&selAnnot!=null?annotByIdx(s,selAnnot):null,n=0;
    /* (a logbook's writing with no caret in it is no box selected: a
       change would be to all of the document, or to a page's frame) */
    if(a&&(a.flow||lbFlowIs(a))) a=null;
    if(a&&a.k==='text'){n=textAt(s,a);if(!(n>0)) n=0;}
    return {s:s,a:a||null,i:a?selAnnot:null,n:n,el:null,lb:false,set:null,
      o:null,at:null};
  }
  /* the element an object's words are drawn in */
  function fmpTx(c){
    if(c.el) return c.el;
    var l=stage.querySelector('.annot-layer');
    return l&&l.querySelector('.an-item[data-idx="'+c.i+'"] .an-tx');
  }
  /* the word the caret is in, as runOffsets would have it, or the place
     itself between two; null with no caret */
  function fmpWord(c){
    var pos=0,hit=null,at=c.at;
    if(!at||!c.set) return null;
    (c.el?paraEls(c.el).map(function(e){return e.textContent;})
      :parasOf(c.a,c.n).map(function(p){
        var t=document.createElement('template');t.innerHTML=p.h||'';
        return t.content.textContent;})).forEach(function(t,i){
      if(!hit&&c.set.indexOf(i)>=0){
        var u=Math.max(0,at.s-pos),v=u;
        while(u>0&&RUN_WORD_CH.test(t.charAt(u-1))) u--;
        while(v<t.length&&RUN_WORD_CH.test(t.charAt(v))) v++;
        hit={s:u+pos,e:v+pos};
      }
      pos+=t.length;});
    return hit;
  }
  /* the objects a change is made to: everything selected */
  function fmpAll(c){
    if(c.el) return [c.a];
    return selIdxs().map(function(i){return (c.s.annots||[])[i];})
      .filter(Boolean);
  }
  function fmpWho(c){
    if(!c.a) return '';
    if(c.lb) return 'The writing';
    /* (a title slide's own two lines have no name) */
    if(c.i==='t'||c.i==='s') return c.i==='t'?'Title':'Subtitle';
    var l=fmpAll(c);
    return l.length>1?l.length+' objects':annotLabel(c.a)||'';
  }
  /* ---- Writing to words being typed in ----
     A box with its caret in it is changed as it stands, so the caret, the
     highlight and the box's own undo stay. A slider dragged over a
     logbook's words, which stay open under it, is one step of that undo:
     what each move did joins the step the drag began with. */
  var fmpStep=null;                 /* {el, step} while a drag goes on */
  function fmpLive(c,run,commit){
    var el=c.el,K=fmpStep;
    if(!K||K.el!==el){histSettle();K=fmpStep={el:el,step:null};}
    var j=el.__jvJ,st=j?j.st:[],was=st[st.length-1],b;
    /* (a logbook's words are a step of the file's undo as they are written
       down, and a move of a drag is none) */
    if(commit===false) histHeld++;
    try{
      run(el);
      b=st[st.length-1];
      /* (a move that changes nothing makes no step) */
      if(b!==was){
        if(K.step&&st[st.length-2]===K.step){
          K.step.recs.push.apply(K.step.recs,b.recs);
          st.pop();
        } else K.step=b;
      }
      if(el.__jvFlush) el.__jvFlush();
    }finally{if(commit===false) histHeld--;}
    if(c.lb) lbSettleSoon(commit===false?120:0);
    fmpStale();
    if(commit===false) return;
    fmpStep=null;
    if(!c.lb) fmpKeep(c);
    markDirty();
    fmpCaret();
  }
  /* ...and a slide's box is written to its page, as the ribbon's buttons
     do, so the strip and a save have it before the box is left */
  function fmpKeep(c){
    if(c.a) paraCommit(c.a,c.n,c.el);
  }
  /* paragraphs changed: `pick(p,i,n)` says which, of the words typed in or
     of every page of every box selected */
  function fmpParas(c,pick,fn,commit){
    if(c.el){
      var at=[],els=paraEls(c.el).filter(function(e,i){
        return pick(paraAttrs(e),i,c.n)&&at.push(i);});
      if(els.length) fmpLive(c,function(el){
        paraEdit(el,els,function(p,i){fn(p,at[i],c.n);});},commit);
      return;
    }
    fmtApply(fmpParasMut(c,pick,fn),commit===false);
  }
  /* every object selected, as one step (a slider's moves draw and are not
     steps: commit false) */
  function fmpBoxes(fn,commit){fmtApply(fn,commit===false);fmpStale();}
  /* ...those of them that it `fits` */
  function fmpObjs(fits,fn,commit){
    fmpBoxes(function(a){if(a&&fits(a)) fn(a);},commit);
  }
  /* ...paragraphs as what it does to an object, which the picker previews
     with */
  function fmpParasMut(c,pick,fn){
    return function(a){
      if(!a||a.k!=='text'||a.md||(c.set&&a!==c.a)) return;
      parasEdit(a,function(p,i,n){if(pick(p,i,n)) fn(p,i,n);});
    };
  }
  /* ---- Every text of the file ----
     `put(a,s,n)` makes the change in the stored words of page n of a box,
     or of a logbook's section; it is asked of each, as one step. A
     logbook's words being typed in are changed where they are, by
     live(el), and the others go back and come again with them in the
     words' own undo. Whether anything changed. */
  function fmpEvery(c,put,live){
    var hit=[],of=pres,lb=!!(c.el&&c.lb),done=false,did=false;
    function text(a,s,key){
      textPages(a).forEach(function(pg,n){
        put(a,s,n);
        var now=textPage(a,n);
        if(now.h===pg.h&&now.t===pg.t) return;
        if(key===null&&!a.oid) a.oid=mintOid();
        hit.push({key:key,oid:a.oid,n:n,was:pg,now:now});
      });
    }
    function all(){
      if(done) return;
      done=true;
      (pres.slides||[]).forEach(function(s){
        (s.annots||[]).forEach(function(a){
          if(a&&a.k==='text'&&!a.md&&!a.flow&&!isMaths(a)) text(a,s,null);});
      });
      if(isLogbook()) lbSecList().forEach(function(r){
        if(!lb||r.id!==c.el._lbKey) text(lbFlowOf(r.id),pres.slides[r.at],r.id);
      });
    }
    function draw(){
      if(pres!==of) return;
      if(lb) lbRerender();
      svNearSoon();renderFilm();
    }
    function again(back){
      if(pres!==of) return;
      hit.forEach(function(h){
        var a=null,q=back?h.was:h.now;
        if(h.key!==null) a=h.key?(pres.flows||{})[h.key]:pres.flow;
        else pres.slides.some(function(s){
          a=(s.annots||[]).filter(function(x){return x&&x.oid===h.oid;})[0];
          return !!a;});
        if(a) textPageSet(a,h.n,q.t,q.h);
      });
      setTimeout(draw,0);
    }
    if(!lb){
      fmtApply(all);fmpStale();
      if(hit.length) draw();
      return !!hit.length;
    }
    fmpLive(c,function(el){
      var j=el.__jvJ,top=j&&j.st[j.st.length-1];
      all();live(el);
      did=!!j&&j.st[j.st.length-1]!==top;
      if(!hit.length) return;
      if(did) edAlso(el,again);
      else edSwitch(el,function(back){
        again(back);markDirty(true);histTyped(back?-1:1);});
    });
    if(hit.length) draw();
    return did||!!hit.length;
  }
  /* ---- The rows ---- */
  function fmpNamed(names,v){
    var p=names&&parseColor(tokVal(v)),hit='';
    if(p) names.some(function(x){
      var q=parseColor(tokVal(x[0]));
      if(!q||q.r!==p.r||q.g!==p.g||q.b!==p.b||p.a<1) return false;
      hit=x[1];return true;});
    return hit;
  }
  /* what can be drawn only once the rows are on the page: measured words */
  var fmpAfter=[];
  function fmpKit(host,c){
    function add(tag,cls,to){
      var e=document.createElement(tag);
      if(cls) e.className=cls;
      (to||host).appendChild(e);
      return e;
    }
    function lab(t){
      var l=add('div','np-lab fmp-lab');l.textContent=t;return l;
    }
    function row(cls){return add('div','fmp-row'+(cls?' '+cls:''));}
    function btn(to,words,fn,o){
      o=o||{};
      var b=add('button','dbtn fmp-btn',to);
      b.type='button';
      if(o.icon) b.innerHTML=bic(o.icon)+' ';
      b.appendChild(document.createTextNode(words));
      if(o.title) b.title=o.title;
      b.addEventListener('click',function(e){
        e.stopPropagation();fxSettle();fn();});
      if(o.on) fxOnSync(b,function(){
        var v=String(!!o.on());
        if(b.getAttribute('aria-pressed')!==v) b.setAttribute('aria-pressed',v);
      });
      return b;
    }
    /* choices side by side: [[value, words, title]] */
    function seg(list,get,pick,say){
      var r=row('fmp-seg');
      r.setAttribute('role','group');r.setAttribute('aria-label',say);
      list.forEach(function(x){
        btn(r,x[1],function(){pick(x[0]);},
          {title:x[2],on:function(){return get()===x[0];}});});
      return r;
    }
    /* choices as drawn tiles: {id, name, draw(into), title} */
    function tiles(list,get,pick,say,cls){
      var g=add('div','fmp-tiles'+(cls?' '+cls:''));
      g.setAttribute('role','group');g.setAttribute('aria-label',say);
      list.forEach(function(x){
        var b=add('button','fmp-tile',g);
        b.type='button';b.dataset.ck=say+' '+x.id;
        if(x.title) b.title=x.title;
        x.draw(add('span','fmp-pic',b));
        add('span','fmp-name',b).textContent=x.name;
        b.addEventListener('click',function(e){
          e.stopPropagation();fxSettle();pick(x.id,x);});
        fxOnSync(b,function(){
          var v=String(get()===x.id);
          if(b.getAttribute('aria-pressed')!==v) b.setAttribute('aria-pressed',v);
        });
      });
      return g;
    }
    function range(o){return fxRange(o.host||host,o);}
    /* A colour: its button opens the picker with the presentation's own
       colours in it. get() is the colour, '' for none; `none` names the
       button that takes it off and `auto` what is used then. mut(v) is
       what a colour does to an object (fmtApply, and what the picker tries
       it with); set(v) makes the change where that is not all there is to
       it. `names`: [[colour, name]] of those with one here. */
    function colour(o){
      var r=row();
      add('span','fx-lab',r).textContent=o.label||'Colour';
      var b=add('button','dbtn shd-col',r),sw=add('span','shd-colsw',b),
        nm=add('span','shd-colname',b);
      b.type='button';b.title=o.title||o.head;
      b.setAttribute('aria-haspopup','true');
      sw.setAttribute('aria-hidden','true');
      b.addEventListener('click',function(e){
        e.stopPropagation();fxSettle();
        if(cpEl&&!cpEl.hidden&&cpTarget==='for'&&cpFor&&cpFor.anchor===b){
          overlayHide(cpEl);return;}
        fmpHold();
        cpOpenFor(b,{head:o.head,tokens:true,opaque:!o.see,
          cur:function(){return o.get()||o.from||'#000000';},
          fallback:o.from||'#000000',put:o.set||null,mut:o.mut,
          /* (words typed in, or a logbook's, are nobody's look to try) */
          pv:o.mut&&!fmpCtx().el?null:function(){}});
      });
      var off=null;
      if(o.none){
        off=btn(r,o.none,function(){
          if(o.set) o.set(''); else fmtApply(o.mut(''));},
          {title:o.noneTitle||''});
      }
      fxOnSync(b,function(){
        var v=o.get(),k=v&&tokRef(v);
        sw.style.background=v?tokVal(v):'transparent';
        nm.textContent=!v?(o.auto||'None'):k?(TOKEN_LABELS[k]||k)
          :fmpNamed(o.names,v)||colorLabel(v);
        if(off) off.hidden=!v;
      });
      return r;
    }
    function check(words,get,set,title){
      var l=add('label','fmp-check'),i=add('input','',l);
      i.type='checkbox';
      l.appendChild(document.createTextNode(words));
      if(title) l.title=title;
      i.addEventListener('change',function(){fxSettle();set(i.checked);});
      fxOnSync(l,function(){i.checked=!!get();});
      return l;
    }
    /* a short text: applied on Enter or on leaving it */
    function text(to,o){
      var l=add('label','fmp-text',to);
      add('span','fx-lab',l).textContent=o.label;
      var i=add('input','np-goal',l);
      i.type='text';i.placeholder=o.ph||'';
      if(o.title) l.title=o.title;
      if(o.max) i.maxLength=o.max;
      i.addEventListener('keydown',function(e){
        keysHeld(e);
        if(e.key==='Enter'){e.preventDefault();i.blur();}});
      i.addEventListener('change',function(){o.set(i.value);});
      fxOnSync(l,function(){
        if(document.activeElement!==i) i.value=o.get()||'';});
      return l;
    }
    /* Rows few people need, behind a line of their own that says what they
       are. `id` is 'section+name' (fmpShut); build(K) makes them, with a
       kit that writes into the part that opens. say() is what the line
       says of them while they are shut, '' for nothing. */
    function more(id,words,build,say){
      var shut=fmpShut(id),h=add('button','fmp-more');
      h.type='button';h.dataset.ck='more '+id;
      h.setAttribute('aria-expanded',String(!shut));
      h.innerHTML='<span>'+esc(words)+'</span>'+bic('chev');
      if(say){
        var w=document.createElement('span');
        w.className='fmp-say';h.appendChild(w);
        fxOnSync(h,function(){w.textContent=say()||'';});
      }
      h.addEventListener('click',function(e){
        e.stopPropagation();fxSettle();
        fmpShut(id,!fmpShut(id));fmpNext.soon();
      });
      if(!shut) build(fmpKit(add('div','fmp-in'),c));
      return h;
    }
    /* choices in a list */
    function list(o){
      var l=add('label','fmp-text');
      add('span','fx-lab',l).textContent=o.label;
      var i=add('select','fmp-list',l);
      if(o.title) l.title=o.title;
      o.fill(i);
      i.addEventListener('keydown',keysHeld);
      i.addEventListener('change',function(){fxSettle();o.set(i.value);});
      fxOnSync(l,function(){if(document.activeElement!==i) o.show(i);});
      return l;
    }
    return {add:add,lab:lab,row:row,btn:btn,seg:seg,tiles:tiles,range:range,
      colour:colour,check:check,text:text,more:more,list:list,c:c,
      after:function(fn){fmpAfter.push(fn);}};
  }
  /* ---- Keeping it up to date ---- */
  function fmpSecs(c){
    var l=c.a?FMP_SECS.filter(function(x){return x.on(c);}):[];
    if(fmlLeads(c)) l.sort(function(x,y){
      return (y.id==='list')-(x.id==='list');});
    return l;
  }
  /* Where its rows are scrolled to, as the section at the top of the view and
     how far into it: {id, d}, or null at the very top. They are made again
     for another object, or with a section shut, with that one where it was
     (and with nothing selected in between, where it was before). */
  var fmpLeft=null;
  function fmpPlace(body){
    var y=body.getBoundingClientRect().top,l=$$('.fmp-sec',body);
    if(!l.length) return fmpLeft;
    fmpLeft=null;
    if(body.scrollTop) l.some(function(s){
      var r=s.getBoundingClientRect();
      if(r.bottom<=y+1) return false;
      fmpLeft={id:s.dataset.sec,d:y-r.top};return true;});
    return fmpLeft;
  }
  function fmpPlacePut(body,at){
    var s=at&&body.querySelector('.fmp-sec[data-sec="'+at.id+'"]');
    if(!s){body.scrollTop=0;return;}
    /* (no further into a shorter one than its heading and its rule) */
    var r=s.getBoundingClientRect(),
      most=r.height-s.querySelector('.fmp-h').offsetHeight-1;
    body.scrollTop+=r.top-body.getBoundingClientRect().top
      +Math.min(at.d,Math.max(0,most));
  }
  function fmpSig(c,l){
    return (c.a?'':'0')+String(lsGet(FMP_SHUT)||'')+l.map(function(x){
      return x.id+':'+(fmpShut(x.id)?'-':x.sig(c));}).join('|');
  }
  function fmpWhoSay(c){
    var w=$('#fmtpane-who'),t=fmpWho(c);
    if(w.textContent!==t) w.textContent=t;
  }
  function fmpBuild(){
    var p=$('#fmtpane'),body=$('#fmtpane-body');
    if(!p||p.hidden||!body) return;
    fmpStale();
    var c=fmpCtx(),l=fmpSecs(c),at=fmpPlace(body);
    fmpMade=fmpSig(c,l);fmpAfter=[];
    /* (a look is drawn on the page's own colours) */
    var look=slideLook(c.s);
    p.style.setProperty('--fmp-page',look.page);
    p.style.setProperty('--fmp-ink',look.ink);
    p.style.setProperty('--fmp-accent',tokVal('@accent'));
    mediaHome();   /* (a clip's controls are lent: 30q) */
    body.innerHTML='';
    fmpWhoSay(c);
    if(!l.length){
      var no=document.createElement('div');
      no.className='selpane-empty';
      no.textContent=c.a?'Nothing to change here for this yet'
        :isLogbook()?'Click in the writing, or select a picture, to see '
          +'everything you can change about it'
        :'Select something to see everything you can change about it';
      body.appendChild(no);
      return;
    }
    l.forEach(function(x){
      var sec=document.createElement('section'),shut=fmpShut(x.id),
        name=typeof x.name==='function'?x.name(c):x.name;
      sec.className='fmp-sec'+(shut?' shut':'');sec.dataset.sec=x.id;
      var h=document.createElement('button');
      h.type='button';h.className='fmp-h';h.dataset.ck='sec '+x.id;
      h.setAttribute('aria-expanded',String(!shut));
      h.innerHTML='<span>'+esc(name)+'</span>'+bic('chev');
      h.addEventListener('click',function(e){
        e.stopPropagation();
        /* (the other of what is drawn, which is what was pressed) */
        fmpShut(x.id,!shut);fmpNext.soon();
      });
      sec.appendChild(h);
      if(!shut){
        var b=document.createElement('div');b.className='fmp-b';
        sec.appendChild(b);
        x.build(b,c);
      }
      body.appendChild(sec);
    });
    fmpAfter.forEach(function(fn){fn();});fmpAfter=[];
    fxSyncAll();
    fmpPlacePut(body,at);
  }
  var fmpNext=null;            /* paneRebuild's {soon, held}, from boot */
  /* what is selected, or what it is made of, may have changed. The rows
     show their own values (fxSyncAll, from showFmt); they are made again
     only when there are others to show. */
  function fmtPaneSync(){
    fmpStale();
    var p=$('#fmtpane'); if(!p||p.hidden||!fmpNext) return;
    if(fmpPreviewing()) return;
    var c=fmpCtx();
    fmpWhoSay(c);
    if(fmpSig(c,fmpSecs(c))!==fmpMade) fmpNext.soon();
  }
  /* (a slider's preview writes a value, never what there is to set) */
  function fmpPreviewing(){return !!fxPending||fxDrag;}
  /* the caret has moved (30 caretSays) */
  function fmpCaret(){
    var p=$('#fmtpane'); if(!p||p.hidden||!fmpNext) return;
    fmtPaneSync();
    if(!fmpPreviewing()) fxSyncAll();
  }
  /* ---- The words kept while a control is used ---- */
  function fmpHold(){
    var h=fmpNote(); if(!h) return;
    fmpHeld=h;fmpStale();
    /* a logbook's column stays open: left, it would be drawn again from
       what it holds, and its words would not be these (20b) */
    if(h.lb) h.el.__tfxHold=1;
  }
  function fmpLetGo(){
    var h=fmpHeld; fmpHeld=null;fmpStale();
    if(!h||!h.lb||!h.el.__tfxHold) return;
    h.el.__tfxHold=0;
    var ae=document.activeElement;
    if(!h.el.isConnected||ae===h.el) return;
    h.el.focus({preventScroll:true});h.el.blur();
    if(ae&&ae!==document.body&&ae.focus) ae.focus({preventScroll:true});
  }
  /* ...and given back: the ribbon, the small toolbar and the other panels
     are for highlighted words or a caret, which the press before them took
     away. So they find them as they were (and so does Escape). */
  var FMP_DOORS='#rbn-tabs,#edit-tools,#deck-qat,.selpane';
  function fmpDoor(t){
    return !!t.closest(FMP_DOORS)||(!!miniEl&&miniEl.contains(t));
  }
  function fmpBackIn(){
    var h=fmpHeld,at=h&&(h.o||h.at);
    if(!at||activeTextEditable()) return false;
    if(h.lb){
      if(!h.el.isConnected||!h.el.__tfxHold) return false;
      h.el.__tfxHold=0;
      h.el.focus({preventScroll:true});runRestore(h.el,at);
      if(h.tbl) lbTblPickBack(h.tbl);
    } else {
      if(h.s!==pres.slides[cur]||h.i!==selAnnot) return false;
      fontRunPut({idx:String(h.i),o:at});
    }
    fmpHeld=null;fmpStale();
    return true;
  }
  /* ---- Undo while the panel has the focus ----
     A logbook's words held open for it have an undo of their own (20
     edHistory), so the step is taken there and the words stay held. Taken
     from the file's list, it would draw the page again and the panel would
     be about nothing. Whether it was taken. */
  var fmpBacking=false;
  function fmpBack(back){
    var h=fmpHeld,f=document.activeElement;
    if(fmpBacking||!h||!h.lb||!h.el.isConnected||!h.el.__tfxHold)
      return false;
    fmpBacking=true;
    try{
      h.el.focus({preventScroll:true});
      /* (where it stays, for a step that has no place of its own) */
      if(h.at) runRestore(h.el,h.at);
      if(h.tbl) lbTblPickBack(h.tbl);
      edHistory(h.el,back);
    }finally{fmpBacking=false;}
    fmpHeld=null;fmpHold();
    if(f&&f.isConnected&&f!==document.body) f.focus({preventScroll:true});
    fmpCaret();
    return true;
  }
  /* ---- Opening it ---- */
  function fmtPaneOpen(sec){
    var p=$('#fmtpane'); if(!p) return;
    fmpHold();
    if(sec) fmpShut(sec,false);
    paneShow('fmtpane');
    fmpBuild();
    if(sec) fmpPlacePut($('#fmtpane-body'),{id:sec,d:0});
  }
  function fmtPaneBoot(){
    var p=$('#fmtpane'); if(!p) return;
    fmpNext=paneRebuild($('#fmtpane-body'),fmpBuild);
    fxKeyGuard(p);
    $('#fmtpane-close').addEventListener('click',fmpLetGo);
    /* While the pointer is on the panel, or on the picker it opened, the
       selection is a tint over the words, which show what they look like
       (deck.css). A finger's stays so until it touches something else. */
    function judge(e){
      if(e.type==='pointerover'&&e.pointerType!=='mouse') return;
      deckEl.classList.toggle('fmp-judge',p.contains(e.target)
        ||(!!cpFor&&!!cpFor.anchor&&p.contains(cpFor.anchor)
          &&!!cpEl&&cpEl.contains(e.target)));
    }
    document.addEventListener('pointerover',judge,true);
    document.addEventListener('pointerdown',judge,true);
    p.addEventListener('pointerdown',function(e){
      if(!e.target.closest('.fmp-b')) return;
      /* (a button is for a caret in a logbook's words, as the ribbon's are:
         which cells of a table are chosen is read from the highlight) */
      if(fmpHeld&&fmpHeld.lb&&!e.target.closest('input,select,textarea'))
        fmpBackIn();
      fmpHold();
    },true);
    p.addEventListener('keydown',function(e){
      if(e.key!=='Escape'||!fmpHeld) return;
      fxSettle();
      if(fmpBackIn()){e.preventDefault();e.stopPropagation();}
    });
    /* a button leaves the caret where it is, and so do the doors here */
    function stay(e){
      if(!e.target.closest('input,select,textarea')&&activeTextEditable())
        e.preventDefault();
    }
    p.addEventListener('mousedown',stay);
    $$('.pane-tab[data-pane="fmtpane"],#vw-format',deckEl)
      .forEach(function(b){b.addEventListener('mousedown',stay);});
    document.addEventListener('focusin',function(e){
      var h=fmpHeld,t=e.target;
      if(!h||!h.lb) return;
      if(t===h.el){h.el.__tfxHold=0;return;}
      if(!p.contains(t)&&!(cpEl&&cpEl.contains(t))) fmpLetGo();
    });
    document.addEventListener('pointerdown',function(e){
      var h=fmpHeld,t=e.target;
      if(!h||p.contains(t)||(cpEl&&cpEl.contains(t))) return;
      if(fmpDoor(t)){fxSettle();if(fmpBackIn()) return;}
      if(h.lb){if(!h.el.contains(t)) fmpLetGo();return;}
      /* (a box closed by a slider is whole again once anything else is
         pressed) */
      fmpHeld=null;setTimeout(fmpCaret,0);
    },true);
  }
