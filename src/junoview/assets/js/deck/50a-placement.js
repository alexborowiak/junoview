/* 50a-placement.js: Placement, where the boxes of one kind sit on the page.
   Part of the deck editor's single IIFE (see 00-page.js); it does not parse
   on its own. */
  /* ---- Placement ----
     A tab of the Style system: the boxes of a kind, from every slide, drawn
     over one page. Boxes in the same spot are one place. A place has a
     number and a colour, the same on the page and in the list beside it,
     and one of them is chosen: the list says how far the others are from
     it, and a press moves them there. The chosen place itself is moved by
     dragging it on the page, or by typing where it goes, and every box in
     it goes along.

     Two things are never offered. A box beside another of its kind on the
     same slide is there on purpose (two columns, the captions of two
     pictures), so a place that shares a slide with the chosen one is not
     moved onto it. And a locked box, or one on a read-only slide, stays
     where it is whatever is pressed here. */
  /* two boxes this near, in per cent of the page, are in the same spot: half
     a millimetre on a 16:9 slide */
  var PLC_NEAR=0.15;
  /* a place's colour, by its number, on a dark page and on a light one */
  var PLC_COLS=['#f0a848','#4cb8d0','#b79bf0','#62c992','#ff9a86','#86aeff',
    '#e6b0cd','#d3cb58'];
  var PLC_COLS_LIGHT=['#a25b00','#0b7389','#6a42bf','#1b7448','#b93825',
    '#2b57bd','#9c3f78','#686200'];
  /* the chosen place, by one of the boxes in it ({si, ai}): an edit or an
     undo gives the places other numbers, and it is still the same one */
  var plcAt=null;
  /* everything else on the slides drawn on the page as well */
  var plcOthers=false;
  /* a drag on the page under way: what puts it back (Escape) */
  var plcDragOff=null;
  var DG_KIND_COL={text:'#6b9bff',cell:'#f0a848',image:'#a586e8',
    rect:'#46a892',table:'#e0a5c6',flip:'#39a9c0',arrow:'#ff6b57',
    line:'#ff6b57',draw:'#ff6b57',chart:'#7fd7c0'};
  /* each kind by the user's word for it, not the model's ("cell") */
  var DG_KIND_WORD={text:'other text',cell:'figure',image:'picture',
    rect:'shape',table:'table',flip:'flip book',arrow:'arrow',line:'line',
    draw:'drawing',chart:'chart',web:'web page',code:'code box',
    html:'HTML box',video:'film or sound',camera:'camera'};
  function dgKindCol(a){return (a&&DG_KIND_COL[a.k])||'#8aa0b0';}

  /* ---- How tall the words stand ----
     A text box's height is its words', and only the slide in front of you is
     drawn. The boxes of the others are drawn out of sight, as the thumbnails
     draw them, and measured together; dgBox reads the answer. */
  var dgTalls=null;
  function dgMeasure(rows){
    dgTalls=new Map();
    var hosts={},drawn=[],H=500,keep=miniHNow;
    miniHNow=H;
    try{
      rows.forEach(function(r){
        var a=r.a,s=pres.slides[r.si];
        if(a.k!=='text'||a.h!=null||r.si===cur||!s
          ||(isShapeText(a)&&a.fh)) return;
        var pg=pageOf(s),h=hosts[pg.id];
        if(!h){
          h=hosts[pg.id]=document.createElement('div');
          h.className='mini-diagram free plc-sizer';
          h.style.width=Math.round(H*pg.aw/pg.ah)+'px';
          h.style.height=H+'px';
          document.body.appendChild(h);
        }
        var n=h.childNodes.length;
        miniText(h,a,a.maths?texPlain(String(a.text||'')
          .replace(/^\s*\$\$?/,'').replace(/\$\$?\s*$/,'')):miniTok(a),'');
        if(h.childNodes.length>n) drawn.push([a,h.childNodes[n]]);
      });
    }finally{miniHNow=keep;}
    drawn.forEach(function(x){dgTalls.set(x[0],x[1].offsetHeight/H*100);});
    Object.keys(hosts).forEach(function(k){hosts[k].remove();});
  }

  /* ---- The places ---- */
  /* the boxes of the kind that have a place: a logbook's running text has
     none, and a mark drawn on something is wherever that is */
  function plcRows(){
    return dgRows().filter(function(r){return !r.a.flow&&!mkOf(r.a);});
  }
  /* a kind with a place to show: a line has two ends instead */
  function plcHas(){return !dgIsTs()&&dgSel!=='obj:arrow';}
  function plcHeld(r){return pinned(r.a)||slideReadOnly(pres.slides[r.si]);}
  /* PURE: how far one box ({a, b}: the box, and where it is on its page) is
     from another: [further right, lower, wider], in per cent of the page.
     Two pinned to the same corner are compared by how far they are from it,
     for one that is a line taller reaches further the other way. */
  function plcApart(p,q){
    var an=p.a.anch,by=!!an&&an===q.a.anch,u=by?p.a:p.b,v=by?q.a:q.b;
    function d(k,back){return ((u[k]||0)-(v[k]||0))*(by&&back?-1:1);}
    return [d('x',/r$/.test(an)),d('y',/^b/.test(an)),(p.b.w||0)-(q.b.w||0)];
  }
  /* PURE: the two in one spot */
  function plcSame(p,q){
    return plcApart(p,q).every(function(v){return Math.abs(v)<=PLC_NEAR;});
  }
  /* PURE: the places, the fullest first. Each is {n: its number, at: its
     boxes, on: the slides they are on, rep: the one that stands for them}.
     `rep` is where most of them are to the hair, so that moving the others
     here does not carry on one that is a hair off. */
  function plcGroups(list){
    var out=[];
    list.forEach(function(p){
      var g=null;
      out.some(function(o){if(plcSame(o.at[0],p)) g=o;return !!g;});
      if(!g){g={at:[],on:{}};out.push(g);}
      g.at.push(p);g.on[p.si]=1;
    });
    out.sort(function(p,q){
      return q.at.length-p.at.length||p.at[0].si-q.at[0].si
        ||p.at[0].ai-q.at[0].ai;});
    out.forEach(function(g,i){
      var by={},most=null;
      g.at.forEach(function(p){
        var k=[p.b.x,p.b.y,p.b.w].map(function(v){
          return (+v||0).toFixed(2);}).join();
        (by[k]=by[k]||[]).push(p);
        if(!most||by[k].length>most.length) most=by[k];
      });
      g.n=i+1;g.rep=most[0];
    });
    return out;
  }
  /* PURE: the place beside `g` on a slide: the chosen one (`on`), or else
     the fullest of the others. Null where its slides have no other. */
  function plcBeside(gs,g,on){
    var out=null;
    [on].concat(gs).some(function(q){
      if(q!==g&&Object.keys(g.on).some(function(si){return q.on[si];})) out=q;
      return !!out;});
    return out;
  }
  /* PURE: the boxes that belong in `on` and are somewhere else. A slide
     with one there already has what it should, and its others are beside it
     on purpose. On a slide with none there it is the nearest, unless it
     would then lie on another: one of two columns. */
  function plcStrays(gs,on){
    var by={},c=on.rep.b;
    gs.forEach(function(g){g.at.forEach(function(p){
      (by[p.si]=by[p.si]||[]).push(p);});});
    function far(p){
      var d=plcApart(p,on.rep).map(Math.abs);return d[0]+d[1]+d[2]/2;}
    return Object.keys(by).filter(function(si){return !on.on[si];})
      .map(function(si){
        var go=by[si].slice().sort(function(p,q){return far(p)-far(q);})[0];
        return by[si].some(function(p){
          return p!==go&&p.b.x<c.x+c.w&&c.x<p.b.x+p.b.w
            &&p.b.y<c.y+(go.b.h||0)&&c.y<p.b.y+(p.b.h||0);})?null:go;
      }).filter(Boolean);
  }
  /* PURE: of the boxes of a style, the ones a little off from where the rest
     are: the heading that is 3 mm lower on one slide, and seems to jump as
     the slides change. One further off than PLC_NEARLY is there on purpose
     (a title slide's), and so is one that only ends somewhere else. Nothing
     is said of fewer than three slides, or where most of them do not agree:
     that is a layout, not a pattern. */
  var PLC_NEARLY=6;
  function plcSlips(gs){
    var on=gs[0],all={};
    gs.forEach(function(g){
      Object.keys(g.on).forEach(function(si){all[si]=1;});});
    all=Object.keys(all).length;
    if(all<3||Object.keys(on.on).length*3<all*2) return [];
    return plcStrays(gs,on).filter(function(p){
      var d=plcApart(p,on.rep).map(Math.abs);
      return d[0]<=PLC_NEARLY&&d[1]<=PLC_NEARLY
        &&(d[0]>PLC_NEAR||d[1]>PLC_NEAR
          ||(p.a.align||'left')!=='left'&&d[2]<=PLC_NEARLY);
    });
  }
  /* the rows as plcGroups takes them */
  function plcList(rows){
    return rows.map(function(r){
      var q=dgBox(r.a);
      return {si:r.si,ai:r.ai,a:r.a,
        b:{x:q.x,y:q.y,w:r.a.w!=null?r.a.w:30,h:q.h}};
    });
  }
  function plcChosen(gs){
    return plcAt&&gs.filter(function(g){return g.at.some(function(p){
      return p.si===plcAt.si&&p.ai===plcAt.ai;});})[0]||gs[0];
  }

  /* ---- In words ---- */
  function plcMm(v,horiz,si){
    var pg=pageOf(pres.slides[si]);
    return v/100*((horiz?pg.mm[0]:pg.mm[1])||0);
  }
  function plcPct(mm,horiz,si){
    var pg=pageOf(pres.slides[si]),all=(horiz?pg.mm[0]:pg.mm[1])||0;
    return all?mm/all*100:0;
  }
  function plcSayMm(mm){
    mm=Math.abs(mm);
    return (mm<10?Math.round(mm*10)/10:Math.round(mm))+' mm';
  }
  /* how a place differs from the chosen one: "2.3 mm lower, 3 mm further
     right" */
  function plcOff(p,q,si){
    var out=[],d=plcApart(p,q);
    function say(v,more,less){
      if(Math.abs(v)>=0.05) out.push(plcSayMm(v)+' '+(v>0?more:less));}
    say(plcMm(d[1],false,si),'lower','higher');
    say(plcMm(d[0],true,si),'further right','further left');
    say(plcMm(d[2],true,si),'wider','narrower');
    return out.join(', ');
  }
  /* "1 box", "3 pictures" */
  function plcCount(n){return n+' '+dgWord(n);}
  function plcPlaces(n){return n+' place'+(n===1?'':'s');}

  /* ---- Moving them ---- */
  /* a width, its height with it where the object keeps its shape */
  function plcWide(a,w){
    w=Math.max(1,Math.round(w*1000)/1000);
    if(a.w>0&&a.h>0&&arHeld(a)) a.h=Math.round(a.h*w/a.w*1000)/1000;
    a.w=w;
  }
  /* `fn` puts a box somewhere, and its tied caption goes along: as wide as
     it was beside it, and as far under it (or over it) */
  function plcCarry(r,fn){
    var s=pres.slides[r.si],a=r.a,ci=a.cap?capOfFig(s,a):-1,
      cap=ci>=0?s.annots[ci]:null,capO=cap&&deep(cap),was=cap&&deep(a);
    fn();
    if(!cap) return;
    capFollowResize(cap,capO,was,a);
    if(!pinned(cap)){
      var f0=anchorPos(was,was.w,was.h),f1=anchorPos(a,a.w,a.h),
        c0=anchorPos(capO,capO.w,capO.h),c=anchorPos(cap,cap.w,cap.h),
        under=c0.y>=f0.y+(was.h||0)/2;
      anchorSet(cap,c.x,c0.y+f1.y-f0.y+(under?(a.h||0)-(was.h||0):0),
        cap.w,cap.h);
    }
    ['x','y','w'].forEach(function(k){
      if(cap[k]!=null) cap[k]=Math.round(cap[k]*1000)/1000;});
  }
  /* a box at x, y (per cent of its page) and as wide as `w`: what is not
     given stays as it is */
  function plcPut(r,x,y,w){
    function at(v,now){return v==null?now:Math.round(v*1000)/1000;}
    plcCarry(r,function(){
      var q=dgBox(r.a);
      if(w!=null) plcWide(r.a,w);
      anchorSet(r.a,at(x,q.x),at(y,q.y),r.a.w,r.a.h!=null?r.a.h:q.h);
    });
  }
  /* a box where another is: as wide, and as far from the same corner */
  function plcTake(r,src){
    plcCarry(r,function(){
      if(src.a.w!=null) plcWide(r.a,src.a.w);
      if(src.a.anch) r.a.anch=src.a.anch; else delete r.a.anch;
      r.a.x=src.a.x;r.a.y=src.a.y;
    });
  }
  /* what was moved, in one step of undo, and how many had to stay */
  function plcDone(moved,stay){
    dgEdited(moved);
    toast(plcCount(moved.length)+' moved'+(!stay?'':stay===1
      ?'. 1 is locked and stayed':'. '+stay+' are locked and stayed'));
  }
  /* boxes moved onto a place */
  function plcBring(list,on){
    var go=list.filter(function(p){return !plcHeld(p);});
    if(!go.length) return;
    go.forEach(function(p){plcTake(p,on.rep);});
    plcDone(go,list.length-go.length);
  }
  /* a whole place moved, or made another width: one of its boxes goes where
     it is told, and the others to where that one is */
  function plcMove(g,x,y,w){
    var go=g.at.filter(function(p){return !plcHeld(p);});
    if(!go.length) return;
    var lead=go.indexOf(g.rep)>=0?g.rep:go[0];
    plcAt={si:lead.si,ai:lead.ai};
    plcPut(lead,x,y,w);
    go.forEach(function(p){if(p!==lead) plcTake(p,lead);});
    plcDone(go,g.at.length-go.length);
  }

  /* ---- In Check consistency ----
     `list`: the boxes of one style, as stdBoxes gives them. Null where they
     are all where they should be. */
  function plcCheck(id,list){
    list=list.filter(function(p){return !p.fixed&&!p.a.flow&&!mkOf(p.a);});
    var gs=plcGroups(plcList(list)); if(gs.length<2) return null;
    dgMeasure(list);
    gs=plcGroups(plcList(list));
    /* (one locked in place is meant to be there) */
    var odd=plcSlips(gs).filter(function(p){return !pinned(p.a);}),
      n=odd.length;
    if(!n) return null;
    return {kind:'place',style:id,list:list,odd:odd,on:gs[0],sev:'warn',
      head:n+' of '+list.length+' '+styleDef(id).label+' boxes '
        +(n===1?'is':'are')+' a little out of place',
      why:(n===1?'It is':'They are')+' not quite where the rest are, so '
        +(n===1?'it seems':'they seem')+' to jump as the slides change.'};
  }

  /* ---- The view ---- */
  function plcEl(tag,cls,text){
    var e=document.createElement(tag);
    if(cls) e.className=cls;
    if(text!=null) e.textContent=text;
    return e;
  }
  /* PURE: where the numbered tags stand, in px: on top of the corner of
     their box, and along to the right where another is there already. `at`:
     [[left, top, width]], `th`: how tall one is, `wide`: the page. */
  function plcTagSpots(at,th,wide){
    var put=[];
    at.forEach(function(t){
      var x=t[0],y=t[1]>=th+1?t[1]-th-1:t[1]+1,tries=0,hit;
      do{
        hit=put.filter(function(q){
          return x<q[0]+q[2]+2&&q[0]<x+t[2]+2&&y<q[1]+th+1&&q[1]<y+th+1;})[0];
        if(hit) x=hit[0]+hit[2]+2;
        if(x+t[2]>wide&&x>t[0]){x=Math.min(t[0],wide-t[2]);y+=th+2;hit=1;}
      }while(hit&&++tries<400);
      put.push([x,y,t[2]]);
    });
    return put;
  }
  /* the page, and what is drawn on it: {board, outs, tags, paint} */
  function plcPage(host,si){
    var s=pres.slides[si],pg=pageOf(s),
      light=pageIsLight(s?pageBgOf(s):deckPageBg());
    var board=plcEl('div','plc-board'+(light?' plc-light':''));
    board.style.setProperty('--ar',(pg.mm[0]/pg.mm[1]).toFixed(4));
    board.style.background=s?pageBgOf(s):deckPageBg();
    host.appendChild(board);
    var v={board:board,outs:[],tags:[],back:null,backOf:-1,
      cols:light?PLC_COLS_LIGHT:PLC_COLS};
    /* drawn for the size it has, as it is laid out and whenever that
       changes: the slide behind is made of px, and the tags are placed in
       them */
    v.paint=function(){
      if(!board.clientHeight) return;
      plcBehind(v,v.backOf,true);
      var w=board.clientWidth,h=board.clientHeight;
      var spots=plcTagSpots(v.tags.map(function(t){
        return [t.b.x/100*w,t.b.y/100*h,t.el.offsetWidth];}),
        v.tags.length?v.tags[0].el.offsetHeight:0,w);
      v.tags.forEach(function(t,i){
        t.el.style.left=spots[i][0]+'px';t.el.style.top=spots[i][1]+'px';});
    };
    if(window.ResizeObserver) new ResizeObserver(v.paint).observe(board);
    else setTimeout(v.paint,0);
    return v;
  }
  /* The slide shown faintly behind the outlines: -1 is none. Kept, as it was
     last drawn, so that choosing another place does not blink. */
  var plcBacks={};
  function plcBehind(v,si,again){
    if(si===v.backOf&&v.back&&!again) return;
    v.backOf=si;
    var h=v.board.clientHeight; if(!h) return;
    var s=pres.slides[si],k=si+'|'+h+'|'+filmGen,el=plcBacks[k];
    if(s&&!el){
      if(plcBacks.gen!==filmGen+'|'+h) plcBacks={gen:filmGen+'|'+h};
      el=plcBacks[k]=plcEl('div','plc-back');
      el.appendChild(miniAt(h,s));
      el.appendChild(plcEl('span','plc-backn','Slide '+slideNoSay(si)));
    }
    if(el===v.back) return;
    if(v.back) v.back.remove();
    v.back=el||null;
    if(el) v.board.insertBefore(el,v.board.firstChild);
  }
  function plcOutline(v,b,col,cls){
    var o=plcEl('div',cls);
    o.style.left=b.x+'%';o.style.top=b.y+'%';
    o.style.width=b.w+'%';o.style.height=Math.max(1.5,b.h||6)+'%';
    o.style.setProperty('--plc',col);
    v.board.appendChild(o);
    return o;
  }
  /* what is under the pointer, on the page or in the list, lit in both */
  function plcLight(v,host,n){
    v.board.classList.toggle('plc-dim',n!=null);
    $$('[data-plc]',host).forEach(function(e){
      e.classList.toggle('hot',n!=null&&e.dataset.plc===String(n));});
  }
  function plcHover(el,v,host,n,si){
    el.addEventListener('mouseenter',function(){
      if(plcDragOff) return;
      plcLight(v,host,n);
      if(si!=null) plcBehind(v,si);
    });
    el.addEventListener('mouseleave',function(){
      if(plcDragOff) return;
      plcLight(v,host,null);plcBehind(v,v.rest);
    });
  }
  /* the slides a place is on, each a way there; past the first few, the
     rest wait behind a button */
  var PLC_CHIPS=14;
  function plcChips(g,v,host){
    var w=plcEl('div','plc-slides'),by={};
    g.at.forEach(function(p){(by[p.si]=by[p.si]||[]).push(p);});
    var ix=Object.keys(by).map(Number).sort(function(p,q){return p-q;});
    w.appendChild(plcEl('span','plc-lab',ix.length===1?'Slide':'Slides'));
    ix.forEach(function(si,i){
      var held=by[si].every(plcHeld),b=plcEl('button','plc-chip');
      b.type='button';b.textContent=slideNoSay(si);
      if(held) b.insertAdjacentHTML('beforeend',bic('lock'));
      b.title='Go to slide '+slideNoSay(si)
        +(pres.slides[si].hide?', hidden in the show':'')
        +(slideReadOnly(pres.slides[si])?'. It is read only here'
          :held?'. Locked there':'');
      b.hidden=ix.length>PLC_CHIPS+1&&i>=PLC_CHIPS;
      plcHover(b,v,host,g.n,si);
      b.addEventListener('click',function(e){
        e.stopPropagation();plcGo(by[si][0]);});
      w.appendChild(b);
    });
    if(ix.length>PLC_CHIPS+1){
      var m=plcEl('button','plc-chip plc-more',
        (ix.length-PLC_CHIPS)+' more');
      m.type='button';m.title='Show every slide';
      m.addEventListener('click',function(e){
        e.stopPropagation();m.remove();
        $$('.plc-chip',w).forEach(function(c){c.hidden=false;});});
      w.appendChild(m);
    }
    return w;
  }
  /* out of this screen, to a box on its slide, selected */
  function plcGo(p){
    dgClose();go(p.si);
    var l=stage.querySelector('.annot-layer');
    if(l&&!slideReadOnly(pres.slides[p.si])) selectAnnot(l,p.ai);
  }
  function plcChoose(g,ov){
    plcAt={si:g.rep.si,ai:g.rep.ai};dgBodyKeep(ov);
  }
  /* The switch for the rest of each slide, and what its colours mean */
  function plcBar(host,v,ov){
    var bar=plcEl('div','plc-bar'),b=plcEl('button','dbtn dg-b');
    b.type='button';b.innerHTML=bic('eye')+' Show other objects';
    b.title='Outline everything else on these slides too';
    b.setAttribute('aria-pressed',String(plcOthers));
    b.addEventListener('click',function(){
      plcOthers=!plcOthers;dgBodyKeep(ov);});
    bar.appendChild(b);
    host.insertBefore(bar,host.firstChild);
    if(!plcOthers) return;
    var seen={};
    (pres.slides||[]).forEach(function(s,si){
      if(!dgSlideOn(si)) return;
      (s.annots||[]).forEach(function(a){
        if(!a||a.hide||mkOf(a)||dgAnnotMatches(a)) return;
        var b2=plcBounds(s,a); if(!b2) return;
        seen[a.k]=1;
        plcOutline(v,b2,dgKindCol(a),'plc-other');
      });
    });
    Object.keys(seen).forEach(function(k){
      var it=plcEl('span','plc-key',DG_KIND_WORD[k]||k);
      it.style.setProperty('--plc',DG_KIND_COL[k]||'#8aa0b0');
      bar.appendChild(it);
    });
  }
  /* an object's box on its page; a line's is the one round its points */
  function plcBounds(s,a){
    if(a.k!=='arrow'){
      var q=dgBox(a);
      return {x:q.x,y:q.y,w:a.w||10,h:q.h};
    }
    var e=arrowEnds(null,s,a,0),xs=[e.x1,e.x2],ys=[e.y1,e.y2];
    arrowMids(a).forEach(function(m){xs.push(m[0]);ys.push(m[1]);});
    var x=Math.min.apply(null,xs),y=Math.min.apply(null,ys),
      w=Math.max.apply(null,xs)-x,h=Math.max.apply(null,ys)-y;
    return isFinite(x+y+w+h)?{x:x,y:y,w:Math.max(.4,w),h:h}:null;
  }
  function plcNone(host,ov){
    var b=dgShowAll(ov);
    host.appendChild(plcEl('p','plc-none','No '+dgWord(2)
      +(b?' on the slides shown':' in this '
        +(kindWord(presKind(pres))||'presentation')+' yet')+'.'));
    if(b) host.appendChild(b);
  }
  function plcView(body,ov){
    var host=plcEl('div','plc');body.appendChild(host);
    if(dgSel==='obj:text'){plcMap(host,ov);return;}
    var rows=plcRows();
    dgMeasure(rows);
    var gs=plcGroups(plcList(rows));
    if(!gs.length){
      plcNone(host,ov);
      return;
    }
    var on=plcChosen(gs),strays=plcStrays(gs,on);
    var page=plcEl('div','plc-page'),side=plcEl('div','plc-side');
    host.appendChild(page);host.appendChild(side);
    var v=plcPage(page,on.rep.si);
    v.backOf=v.rest=on.rep.si;
    plcBar(page,v,ov);
    /* the chosen one last, so that it is on top and is what is dragged */
    gs.slice().reverse().filter(function(g){return g!==on;}).concat([on])
      .forEach(function(g){
        var tall=Math.max.apply(null,g.at.map(function(p){return p.b.h;}));
        var col=v.cols[(g.n-1)%v.cols.length],
          all=g.at.every(plcHeld);
        var o=plcOutline(v,{x:g.rep.b.x,y:g.rep.b.y,w:g.rep.b.w,h:tall},col,
          'plc-out'+(g===on?' on':'')+(all?' plc-fixed':''));
        o.dataset.plc=g.n;
        o.title=all?'Locked':'Drag to move '+(g.at.length===1?'it'
          :'all '+g.at.length);
        v.outs[g.n]=o;
        plcHover(o,v,host,g.n,null);
        o.addEventListener('pointerdown',function(e){plcGrab(v,g,gs,ov,e,'');});
        if(g===on&&!all) ['l','r'].forEach(function(at){
          var h=plcEl('span','plc-ew plc-ew-'+at);
          h.title='Drag to change the width';
          h.addEventListener('pointerdown',function(e){
            plcGrab(v,g,gs,ov,e,at);});
          o.appendChild(h);
        });
      });
    [on].concat(gs.filter(function(g){return g!==on;})).forEach(function(g){
      var t=plcEl('div','plc-tag',g.n);
      t.style.setProperty('--plc',v.cols[(g.n-1)%v.cols.length]);
      t.dataset.plc=g.n;t.setAttribute('aria-hidden','true');
      v.board.appendChild(t);v.tags.push({el:t,b:g.rep.b,n:g.n});
      plcHover(t,v,host,g.n,null);
      t.addEventListener('pointerdown',function(e){plcGrab(v,g,gs,ov,e,'');});
    });
    plcSide(side,v,host,ov,gs,on,strays);
  }
  function plcSum(side,ov,words){
    var all=dgShowAll(ov),p=plcEl('p','plc-sum',words);
    side.appendChild(p);
    if(all) side.appendChild(all);
  }
  /* the list: how many, the one thing to do about it, and the places */
  function plcSide(side,v,host,ov,gs,on,strays){
    var n=gs.reduce(function(t,g){return t+g.at.length;},0);
    plcSum(side,ov,gs.length>1?plcCount(n)+' in '+plcPlaces(gs.length)
      :n===1?plcCount(1):'All '+plcCount(n)+' are in the same place');
    var go=strays.filter(function(p){return !plcHeld(p);});
    if(go.length){
      /* (the thing to do where most of them are there already) */
      var b=plcEl('button','dbtn plc-all'
        +(on.at.length>go.length?' primary':''));
      b.type='button';
      b.innerHTML=bic('align')+' Move '+plcCount(go.length)+' to place '+on.n;
      b.title='Put the boxes that are somewhere else in place '+on.n;
      b.addEventListener('click',function(){plcBring(strays,on);});
      side.appendChild(b);
    }
    var list=plcEl('div','plc-list');
    gs.forEach(function(g){
      list.appendChild(plcCard(g,gs,v,host,ov,on,strays));});
    side.appendChild(list);
  }
  function plcCard(g,gs,v,host,ov,on,strays){
    var me=g===on,c=plcEl('div','plc-card'+(me?' on':''));
    c.dataset.plc=g.n;
    var head=plcEl('div','plc-head'),pick=plcEl('button','plc-pick');
    pick.type='button';pick.dataset.ck='plc-'+g.rep.si+'-'+g.rep.ai;
    pick.setAttribute('aria-pressed',String(me));
    pick.title=me?'The place the others are compared with'
      :'Compare the others with this place';
    var num=plcEl('span','plc-num',g.n);
    num.style.setProperty('--plc',v.cols[(g.n-1)%v.cols.length]);
    num.classList.toggle('plc-light',v.board.classList.contains('plc-light'));
    pick.appendChild(num);
    pick.appendChild(document.createTextNode(plcCount(g.at.length)));
    head.appendChild(pick);c.appendChild(head);
    plcHover(c,v,host,g.n,me?null:g.rep.si);
    c.addEventListener('click',function(e){
      if(!me&&!e.target.closest('button:not(.plc-pick),input'))
        plcChoose(g,ov);});
    if(me) c.appendChild(plcFields(g,v));
    else {
      var mine=strays.filter(function(p){return g.at.indexOf(p)>=0;}),
        go=mine.filter(function(p){return !plcHeld(p);});
      if(go.length){
        var b=plcEl('button','dbtn plc-mv',(go.length<g.at.length
          ?'Move '+go.length:'Move')+' to place '+on.n);
        b.type='button';
        b.addEventListener('click',function(e){
          e.stopPropagation();plcBring(mine,on);});
        head.appendChild(b);
      }
      c.appendChild(plcEl('div','plc-off',plcOff(g.rep,on.rep,g.rep.si)));
      var by=mine.length?null:plcBeside(gs,g,on);
      if(by) c.appendChild(plcEl('div','plc-off',
        'On the same slide as place '+by.n));
    }
    var held=g.at.filter(plcHeld).length;
    if(held){
      var l=plcEl('div','plc-held');
      l.innerHTML=bic('lock')+' '+(held<g.at.length?held+' locked'
        :g.at.every(function(p){return slideReadOnly(pres.slides[p.si]);})
          ?'Read only':held===1?'Locked':'All locked');
      c.appendChild(l);
    }
    c.appendChild(plcChips(g,v,host));
    return c;
  }
  /* the chosen place, in the ribbon's fields and its millimetres */
  function plcFields(g,v){
    var w=plcEl('div','plc-fields'),b=g.rep.b,si=g.rep.si,
      all=g.at.every(plcHeld);
    v.fields={};
    [['x','X (mm)'],['y','Y (mm)'],['w','Width (mm)']].forEach(function(f){
      var k=f[0],l=plcEl('label','plc-f'),inp=plcEl('input','dgt-n'),
        at=Math.round(plcMm(b[k],k!=='y',si)*10)/10;
      l.appendChild(plcEl('span','',f[1]));
      inp.type='number';inp.step='0.5';inp.value=at;inp.disabled=all;
      inp.dataset.ck='plc-f'+k;
      inp.addEventListener('keydown',function(e){
        dgKeys(e,parseFloat(inp.value)===at);if(e.key==='Enter') inp.blur();});
      inp.addEventListener('change',function(){
        var n=parseFloat(inp.value);
        if(!isFinite(n)||(k==='w'&&n<=0)||Math.abs(n-at)<0.05){
          inp.value=at;return;}
        var to=plcPct(n,k!=='y',si);
        plcMove(g,k==='x'?to:b.x,k==='y'?to:b.y,k==='w'?to:null);
      });
      l.appendChild(inp);w.appendChild(l);v.fields[k]=inp;
    });
    return w;
  }

  /* ---- A drag on the page ----
     A press chooses a place, and moves it once the pointer has gone. It
     snaps to the other places and to the page's edges and middle, as on the
     slide: Alt lets go of that, Shift keeps it straight, Escape puts it
     back. `edge` is the side being pulled when the width is. */
  function plcGrab(v,g,gs,ov,ev,edge){
    if(ev.button) return;
    ev.preventDefault();ev.stopPropagation();
    var still=g.at.every(plcHeld),b=g.rep.b,o=v.outs[g.n],to=null;
    var r=v.board.getBoundingClientRect(),x0=ev.clientX,y0=ev.clientY;
    var tag=v.tags.filter(function(t){return t.n===g.n;})[0],
      tx=parseFloat(tag.el.style.left)||0,ty=parseFloat(tag.el.style.top)||0;
    var xs=[0,50,100],ys=[0,50,100],h=parseFloat(o.style.height)||0;
    gs.forEach(function(q){
      if(q===g) return;
      var c=q.rep.b;
      xs.push(c.x,c.x+c.w/2,c.x+c.w);ys.push(c.y,c.y+(c.h||0));
    });
    function mv(e){
      if(still||(!to&&Math.abs(e.clientX-x0)<4&&Math.abs(e.clientY-y0)<4))
        return;
      if(!to) v.board.classList.add('plc-going');
      var dx=(e.clientX-x0)/r.width*100,dy=edge?0:(e.clientY-y0)/r.height*100,
        sx=null,sy=null,t={x:SNAP_PX/r.width*100,y:SNAP_PX/r.height*100};
      if(!e.altKey){
        var px=edge==='l'?[b.x+dx]:edge?[b.x+b.w+dx]
          :[b.x+dx,b.x+dx+b.w/2,b.x+dx+b.w];
        sx=bestSnap(xs,px,t.x);
        sy=edge?null:bestSnap(ys,[b.y+dy,b.y+dy+h/2,b.y+dy+h],t.y);
        if(sx) dx+=sx.d;
        if(sy) dy+=sy.d;
      }
      if(e.shiftKey&&!edge){
        if(Math.abs(e.clientX-x0)>=Math.abs(e.clientY-y0)){dy=0;sy=null;}
        else {dx=0;sx=null;}
      }
      to=edge==='l'?{x:Math.min(b.x+dx,b.x+b.w-1),y:b.y,
          w:Math.max(1,b.w-dx)}
        :edge?{x:b.x,y:b.y,w:Math.max(1,b.w+dx)}:{x:b.x+dx,y:b.y+dy,w:b.w};
      o.style.left=to.x+'%';o.style.top=to.y+'%';o.style.width=to.w+'%';
      tag.el.style.left=(tx+(to.x-b.x)/100*r.width)+'px';
      tag.el.style.top=(ty+(to.y-b.y)/100*r.height)+'px';
      drawSnapGuides(v.board,sx&&sx.at,sy&&sy.at);
      if(v.fields&&o.classList.contains('on')) ['x','y','w'].forEach(
        function(k){v.fields[k].value=Math.round(
          plcMm(to[k],k!=='y',g.rep.si)*10)/10;});
    }
    function off(){
      document.removeEventListener('pointermove',mv,true);
      document.removeEventListener('pointerup',up,true);
      document.removeEventListener('pointercancel',back,true);
      plcDragOff=null;
    }
    function up(){
      off();
      if(!to){if(!o.classList.contains('on')) plcChoose(g,ov);return;}
      plcMove(g,to.x,to.y,edge?to.w:null);
    }
    function back(){off();if(to) dgBodyKeep(ov);}
    plcDragOff=back;
    document.addEventListener('pointermove',mv,true);
    document.addEventListener('pointerup',up,true);
    document.addEventListener('pointercancel',back,true);
  }

  /* ---- All text on one page ----
     Every text box of the presentation, each style in a colour of its own,
     and how many places the style is in. A style opens on a press, on the
     page or in the list. */
  function plcMap(host,ov){
    var rows=plcRows();
    dgMeasure(rows);
    var was=dgSel,kinds=[];
    styleOrder().filter(function(id){return !parentOf(id);}).concat(
      ['obj:loose']).forEach(function(id){
        dgSel=id;
        var gs=plcGroups(plcList(rows.filter(function(r){
          return dgAnnotMatches(r.a);})));
        if(gs.length) kinds.push({id:id,gs:gs,name:dgKindLabel(),
          n:gs.reduce(function(t,g){return t+g.at.length;},0)});
      });
    dgSel=was;
    if(!kinds.length){
      plcNone(host,ov);
      return;
    }
    var page=plcEl('div','plc-page'),side=plcEl('div','plc-side');
    host.appendChild(page);host.appendChild(side);
    var v=plcPage(page,cur);
    v.rest=-1;
    plcBar(page,v,ov);
    var list=plcEl('div','plc-list');
    plcSum(side,ov,plcCount(rows.length)+' in '
      +kinds.length+' style'+(kinds.length===1?'':'s'));
    side.appendChild(list);
    kinds.forEach(function(k,i){
      var col=v.cols[i%v.cols.length];
      function open(g){
        dgSel=k.id;dgView='place';dgOnlyOdd=false;dgMatchArm=false;
        plcAt=g?{si:g.rep.si,ai:g.rep.ai}:null;
        dgRail(ov);dgBody(ov);
      }
      k.gs.forEach(function(g,gi){
        var tall=Math.max.apply(null,g.at.map(function(p){return p.b.h;}));
        var o=plcOutline(v,{x:g.rep.b.x,y:g.rep.b.y,w:g.rep.b.w,h:tall},col,
          'plc-out plc-of');
        o.dataset.plc=i;
        o.title=k.name+': '+plcCount(g.at.length)+' here';
        plcHover(o,v,host,i,null);
        o.addEventListener('click',function(){open(g);});
        if(gi) return;
        var t=plcEl('div','plc-tag plc-name',k.name);
        t.style.setProperty('--plc',col);
        t.dataset.plc=i;t.setAttribute('aria-hidden','true');
        t.addEventListener('click',function(){open(g);});
        plcHover(t,v,host,i,null);
        v.board.appendChild(t);v.tags.push({el:t,b:g.rep.b,n:i});
      });
      var b=plcEl('button','plc-card plc-kind');
      b.type='button';b.dataset.plc=i;
      var sw=plcEl('span','plc-num');
      sw.style.setProperty('--plc',col);b.appendChild(sw);
      b.appendChild(plcEl('span','plc-kname',k.name));
      b.appendChild(plcEl('span','plc-kn',k.n+' in '+plcPlaces(k.gs.length)));
      b.title='Show the places of '+k.name;
      plcHover(b,v,host,i,null);
      b.addEventListener('click',function(){open(null);});
      list.appendChild(b);
    });
  }
