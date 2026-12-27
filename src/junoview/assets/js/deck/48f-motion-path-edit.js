/* 48f-motion-path-edit.js: giving an object a motion path, and drawing the
   path on the slide while it is edited.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- which path is looked at ------------------------------------------
     A path is on the slide while its object is selected and the Animation
     tab or the Animation panel is open -- one path at a time, the one
     picked last for that object. `mopAt` is that pick, by the object's id;
     nothing about it is saved. */
  var mopAt={},mopDrag=null,mopDraw=null,mopRuns=[],mopRunT=null;
  /* the point the keyboard has (its place in the path), kept while the
     path is drawn again under it */
  var mopKeyAt=null;
  /* {s, idxs, a, i, list, p, j}: the selection, its first object's paths,
     and the one looked at (p null when it has none). Every edit goes to the
     path in the same place of each selected object, so a group moves as
     one. */
  function mopSel(){
    if(mode!=='edit'||!pres||typeof selAnnot!=='number') return null;
    var s=pres.slides[cur],a=annotByIdx(s,selAnnot),idxs=selIdxs();
    if(!a||!idxs.length) return null;
    var list=animPaths(a),hit=null;
    list.forEach(function(o){if(o.j===mopAt[a.oid]) hit=o;});
    if(!hit) hit=list[0]||null;
    return {s:s,idxs:idxs,a:a,i:selAnnot,list:list,
      p:hit?hit.p:null,j:hit?hit.j:-1};
  }
  function mopEach(t,fn){
    var g=t.p&&t.p.g;
    (g?t.s.annots:t.idxs).forEach(function(x,i){
      if(!g){i=x;x=t.s.annots[i];}
      var list=x&&Array.isArray(x.paths)?x.paths:[];
      /* a move given to several objects together is theirs together */
      (g?list.filter(function(p){return p&&p.g===g;}):[list[t.j]])
        .forEach(function(p){if(mopOk(p)) fn(p,x,i);});
    });
  }
  /* an object a path can move. A line joined to something goes where that
     goes, a logbook's running text is not an object, and a fully locked
     object stays where it is. */
  function mopMovable(a){
    return !!a&&!a.flow&&!(a.k==='arrow'&&(a.c1||a.c2))&&!lockedAll(a);
  }
  function mopCommit(){
    markDirty();repaintAnimation();
    if(typeof animRibbonSync==='function') animRibbonSync();
    if(typeof animPaneSync==='function') animPaneSync();
  }
  /* where the paths before the j-th leave an object */
  function mopBase(a,j){
    var x=0,y=0,past=false;
    animPaths(a).forEach(function(o){
      if(o.j===j) past=true;
      if(past) return;
      var r=mopRest(o.p);
      x+=r[0];y+=r[1];
    });
    return [x,y];
  }
  /* the box round the selected objects, page percent */
  function mopBox(t){
    var layer=stage.querySelector('.annot-layer'),b=null;
    t.idxs.forEach(function(i){
      var r=annotRectPct(layer,t.s,i);
      if(!r) return;
      b=b?{l:Math.min(b.l,r.l),r:Math.max(b.r,r.r),
        t:Math.min(b.t,r.t),b:Math.max(b.b,r.b)}:{l:r.l,r:r.r,t:r.t,b:r.b};
    });
    return b;
  }
  /* PURE. A new path of kind k for an object whose middle is at cx, cy
     (page percent): across to the side with more room, a circle or an arch
     up or down to the same */
  function mopBirth(k,cx,cy,asp){
    var w=cx>60?-25:25,h=14,up=cy>45?-1:1;
    if(k==='curve') return [[0,0],[w*0.34,-12*(cy<20?-1:1)],
      [w*0.67,12*(cy>80?-1:1)],[w,0]];
    if(k==='arc') return [[0,0],[w/2,22*up],[w,0]];
    if(k==='circle') return [[0,0],[h/asp*(w>0?1:-1),h*up],[0,2*h*up]];
    if(k==='loop') return [[0,0],[w/2,2*h*up],
      [w/2+(w>0?1:-1)*h/asp,h*up],[w,0]];
    return [[0,0],[w,0]];
  }
  /* give the selection a path: a new one after any it has, on a click of
     its own at the end, looked at and played */
  function mopAdd(k,pts){
    var t=mopSel(); if(!t) return;
    if(k==='free'){mopDrawStart();return;}
    var idxs=t.idxs.filter(function(i){return mopMovable(t.s.annots[i]);});
    if(!idxs.length){
      toast(t.a.k==='arrow'&&(t.a.c1||t.a.c2)
        ?'This line is attached to an object and moves with it'
        :'This is locked, so it stays where it is');
      return;
    }
    var box=mopBox(t),asp=mopAsp(t.s),at=nextAnimOrder(t.s);
    ensureOids(t.s);
    idxs.forEach(function(i){
      var x=t.s.annots[i],b=mopBase(x,-1);
      if(!pts&&box) pts=mopBirth(k,(box.l+box.r)/2+b[0],
        (box.t+box.b)/2+b[1],asp);
      if(!Array.isArray(x.paths)) x.paths=[];
      x.paths.push({at:at,k:k,pts:deep(pts||mopBirth(k,50,50,asp))});
      mopAt[x.oid]=x.paths.length-1;
    });
    mopCommit();
    mopPreview();
  }
  function mopRemove(j){
    var t=mopSel(); if(!t) return;
    if(j==null) j=t.j;
    var was=(t.a.paths||[])[j],off=[];
    if(!was) return;
    mopEach({s:t.s,idxs:t.idxs,p:was,j:j},function(p,x){off.push([x,p]);});
    if(!off.length) return;
    off.forEach(function(q){
      var x=q[0];
      if(q[1].in){animGoes(x);return;}
      x.paths.splice(x.paths.indexOf(q[1]),1);
      if(!x.paths.length) delete x.paths;
      delete mopAt[x.oid];
    });
    mopPreviewStop();
    timelineWrite(t.s,timelineOf(t.s));
    mopCommit();
    toast((was.k==='code'?'Move':'Motion path')+' taken off — '
      +(off.length>1?off.length+' objects are':itemLabel(t.s,t.i)+' is')
      +' still on the slide');
  }
  function mopSet1(key,val){
    var t=mopSel(); if(!t||!t.p) return;
    /* those that go one after another keep their distance */
    var by=key==='dl'&&t.p.g?val-mopOpt(t.p).dl:null;
    mopEach(t,function(p){
      mopPut(p,key,by==null?val:Math.max(0,+(mopOpt(p).dl+by).toFixed(2)));});
    mopCommit();
  }
  function mopLookAt(j){
    var t=mopSel(); if(!t) return;
    t.idxs.forEach(function(i){
      var x=t.s.annots[i]; if(x&&x.oid!=null) mopAt[x.oid]=j;});
    mopPreviewStop();
    if(typeof animRibbonSync==='function') animRibbonSync();
    if(typeof animCfgSync==='function') animCfgSync();
    mopPaint();
  }
  /* PURE. The same path gone along the other way, from the same start */
  function mopTurn(p){
    var q=p.pts,n=q.length,a=q[0],e=q[n-1];
    function shift(v){return [+(v[0]-e[0]+a[0]).toFixed(3),
      +(v[1]-e[1]+a[1]).toFixed(3)];}
    function over(c,v){return [+(2*c[0]-v[0]).toFixed(3),
      +(2*c[1]-v[1]).toFixed(3)];}
    function mid(u,v){return [(u[0]+v[0])/2,(u[1]+v[1])/2];}
    if(p.k==='circle') return [a.slice(),over(mid(q[0],q[2]),q[1]),
      q[2].slice()];
    if(p.k==='loop'){
      var r=[q[3],q[1],over(mid(mid(q[0],q[3]),q[1]),q[2]),q[0]];
      return r.map(shift);
    }
    return q.slice().reverse().map(shift);
  }
  function mopOther(){
    var t=mopSel(); if(!t||!t.p) return;
    mopEach(t,function(p){p.pts=mopTurn(p);});
    mopCommit();mopPreview();
  }
  /* a path with corners rounded off, or a curve's points joined straight */
  function mopSmooth(on){
    var t=mopSel(); if(!t||!t.p) return;
    mopEach(t,function(p){
      if(p.k==='poly'||p.k==='curve') p.k=on?'curve':'poly';});
    mopCommit();
  }
  /* ---- When it starts ----
     On a click of its own, on the click before, or by itself some seconds
     after what is before it: the three Start answers, on the list of
     clicks every animation is in. */
  function mopStart(t){
    var tl=timelineOf(t.s),c=-1,g=t.p&&t.p.g;
    /* what of the list is this path: its own claim on each object that
       goes along it, or the arrival of one that a move brings in */
    function mine(q){
      var x=t.s.annots[q.i]||{};
      return (x.paths||[]).some(function(p,j){
        return !!p&&(g?p.g===g:j===t.j&&t.idxs.indexOf(q.i)>=0)
          &&(p.in&&x.anim?q.k==='in'||q.k==='p'&&!q.j
            :q.k==='path'&&q.j===j);});
    }
    tl.forEach(function(cl,k){cl.forEach(function(q){
      if(c<0&&q.i===t.i&&mine(q)) c=k;});});
    var shared=c>=0&&tl[c].some(function(q){return !mine(q);});
    var after=t.p?mopOpt(t.p).after:0;
    return {tl:tl,c:c,mine:mine,shared:shared,after:after,
      mode:after?'after':(shared?'with':'click')};
  }
  function mopStartSet(how,sec){
    var t=mopSel(); if(!t||!t.p) return;
    var st=mopStart(t); if(st.c<0) return;
    var tl=st.tl.map(function(c){return c.slice();});
    if(how==='with'){
      if(st.c<=0&&!st.shared) return;
      if(!st.shared){
        tl[st.c-1]=tl[st.c-1].concat(tl[st.c]);
        tl.splice(st.c,1);
      }
    } else if(st.shared){
      var mv=tl[st.c].filter(st.mine);
      tl[st.c]=tl[st.c].filter(function(q){return !st.mine(q);});
      tl.splice(st.c+1,0,mv);
    }
    if(how!=='after') mopEach(t,function(p,x){
      delete p.after;
      if(p.in&&x.anim) delete x.anim.after;});
    timelineWrite(t.s,tl);
    if(how==='after') mopEach(t,function(p){
      stopAfterSet(t.s,p.at,animAfterSec(sec)||1);});
    mopCommit();
  }
  /* A wait belongs to its stop: everything on that click has the same
     one, a path and what leaves included */
  function stopAfterSet(s,ord,sec){
    ((s&&s.annots)||[]).forEach(function(x){
      if(!x) return;
      if(x.anim&&(x.anim.order||0)===ord){
        if(sec>0) x.anim.after=sec; else delete x.anim.after;}
      if(animOut(x)===ord){
        if(sec>0) (x.outfx||(x.outfx={type:'fade'})).after=sec;
        else if(x.outfx){delete x.outfx.after;fxTidy(x);}}
      animFocuses(x).forEach(function(q){
        if(q.f.at!==ord) return;
        if(sec>0) q.f.after=sec; else delete q.f.after;});
      animPaths(x).forEach(function(o){
        if(o.p.at!==ord) return;
        if(sec>0) o.p.after=sec; else delete o.p.after;});
    });
  }
  /* a path or a focus that would now come before its object has arrived
     goes on a click of its own; a move that brings it in goes where its
     entrance does */
  function mopLate(s){
    ((s&&s.annots)||[]).forEach(function(x){
      if(!x||!x.anim) return;
      [].concat(x.focus||[]).forEach(function(f){
        if(f&&f.at<(x.anim.order||0)) f.at=nextAnimOrder(s);});
      if(Array.isArray(x.paths)) x.paths.forEach(function(p){
        if(p&&p.in) p.at=x.anim.order||0;
        else if(mopOk(p)&&p.at<(x.anim.order||0)) p.at=nextAnimOrder(s);});
    });
  }
  /* ---- Played on the slide ------------------------------------------------
     The selected objects go along the path that is looked at, then are back
     where they are edited. A press that plays motion plays it, whatever the
     machine asks of a show. A path that goes on until the slide ends plays
     twice. */
  function mopPreviewStop(){
    var had=mopRuns.length;
    if(mopRunT){clearTimeout(mopRunT);mopRunT=null;}
    mopRuns.forEach(function(r){
      try{r.an.cancel();}catch(e){}
      r.el.style.transformOrigin=r.st[0];r.el.style.transform=r.st[1];
      r.el.classList.remove('mop-going');});
    mopRuns=[];
    cdmClock();
    /* (a mark is not measured while what it is on moves) */
    if(had) mkSoon();
  }
  /* Object `i` goes as `m` (mopSpec) says, on the slide, and the marks that
     are on nothing else go with it (48q), each as solid as it is. */
  function mopRunOn(layer,i,m){
    var s=pres.slides[cur],a=s.annots[i];
    function own(x){return x.op!=null&&x.op<1?+x.op:1;}
    [i].concat(mkOn(s,a).filter(function(j){
      return !s.annots[j].paths&&mkHosts(s,s.annots[j]).length===1;}))
      .forEach(function(j){
        var x=s.annots[j],k=!m.o||own(x)===own(a)?m
          :Object.assign({},m,{o:m.o.map(function(v){
            return +(v/own(a)*own(x)).toFixed(3);})});
        $$('.an-item[data-idx="'+j+'"],.an-arrow-line[data-idx="'+j+'"]',
          layer).forEach(function(el){
          var r={el:el,m:k,st:[el.style.transformOrigin,el.style.transform]};
          if(j!==i) mopRide(el,s,j,{a:a,i:i,mark:true},!!(m.t||m.s));
          try{
            r.an=mopMove(el,k,layer.clientWidth,layer.clientHeight,0);
            r.an.effect.updateTiming({fill:'both'});
            el.classList.add('mop-going');
            mopRuns.push(r);
          }catch(e){}
        });
      });
  }
  /* some motion on objects, once: [{i, m}] */
  function mopTry(list){
    mopPreviewStop();
    var layer=stage&&stage.querySelector('.annot-layer'),longest=0;
    if(layer) list.forEach(function(q){
      if(!q.m.n) q.m.n=2;
      mopRunOn(layer,q.i,q.m);
      longest=Math.max(longest,mopLen(q.m));});
    if(mopRuns.length) mopRunT=setTimeout(mopPreviewStop,longest+700);
  }
  function mopPreview(){
    var t=mopSel(),list=[];
    mopPreviewStop();
    if(!t) return;
    /* a move plays with everything that makes it */
    if(t.p&&t.p.k==='code'){cdmPlay(0);return;}
    t.idxs.slice(0,60).forEach(function(i){
      var a=t.s.annots[i],l=animPaths(a);
      l.forEach(function(o){
        /* from how the object is edited */
        if(o.j===t.j) list.push({i:i,m:mopSpec(o.p,mopAsp(t.s),[0,0],
          mopTrBase(a,l[0].j))});});
    });
    mopTry(list);
  }
  /* ---- the path on the slide ---------------------------------------------- */
  function mopLooking(){
    if(mopDraw||cropMode) return null;
    if(typeof seqOn==='function'&&seqOn()) return null;
    if(!['#animpane','#cdmpane'].some(function(id){
      var p=$(id);return p&&!p.hidden;})&&activeTab()!=='animation')
      return null;
    var t=mopSel();
    if(!t||!t.p) return null;
    /* a move of several is drawn for each of them */
    if(t.p.k==='code') return t;
    /* several objects are looked at together when they go the same way */
    var sig=JSON.stringify([t.p.k,t.p.pts]);
    return t.idxs.every(function(i){
      var x=t.s.annots[i],p=x&&Array.isArray(x.paths)?x.paths[t.j]:null;
      return mopOk(p)&&JSON.stringify([p.k,p.pts])===sig;})?t:null;
  }
  /* which of a path's points are dragged, and what each one is */
  function mopPointsOf(p){
    /* where code takes it is changed in the code */
    if(p.k==='code') return [];
    var n=p.pts.length;
    return p.pts.map(function(q,i){
      var what='mid',say='Drag to bend the path. Double-click to take this '
        +'point out';
      if(i===0){what='start';say='Where the motion starts: drag it, and the '
        +'rest of the path stays';}
      else if(i===n-1&&p.k!=='circle'){what='end';say='Where the motion ends';}
      else if(p.k==='circle'){say=i===1?'Drag to make the circle wider or '
        +'narrower':'Drag to make the circle larger, or to turn it';}
      else if(p.k==='arc') say='Drag to make the arch higher';
      else if(p.k==='loop') say=i===1?'The top of the loop'
        :'Drag to make the loop wider or narrower';
      else if(p.k==='bez'&&i%3) {what='ctl';say='Drag to bend the path';}
      else if(n<3) say='Drag to bend the path';
      return {i:i,what:what,say:say};
    });
  }
  /* whether a middle point can be taken out, or one put in */
  function mopFree(p){return p.k==='line'||p.k==='poly'||p.k==='curve';}
  var MOP_NS='http://www.w3.org/2000/svg';
  function mopSvg(tag,at,into){
    var e=document.createElementNS(MOP_NS,tag);
    Object.keys(at).forEach(function(k){e.setAttribute(k,at[k]);});
    if(into) into.appendChild(e);
    return e;
  }
  /* Drawn over the page, not in it: a layer of its own in the stage's
     slide, which nothing that shows, prints or pictures a slide includes */
  function mopPaint(){
    if(mopDrag) return;
    if(mopDraw){
      /* another slide, another selection, or the slide drawn afresh */
      var d=mopDraw,n=mopSel();
      if(!d.over.isConnected||!n||n.s!==d.s||String(n.idxs)!==d.sig)
        mopDrawEnd(false);
      return;
    }
    var host=stage&&stage.querySelector(':scope>.slide');
    var was=host&&host.querySelector(':scope>.mop-over');
    var keyed=!!(was&&document.activeElement&&was.contains(document.activeElement)
      &&document.activeElement.classList.contains('mop-pt'));
    if(was&&!keyed) mopKeyAt=null;
    if(was&&!was.classList.contains('mop-drawing')) was.remove();
    if(!host||mode!=='edit') return;
    var layer=host.querySelector('.annot-layer'),t=layer&&mopLooking();
    if(!t) return;
    var box=mopBox(t); if(!box) return;
    var base=mopBase(t.a,t.j),asp=mopAsp(t.s);
    var ox=(box.l+box.r)/2+base[0],oy=(box.t+box.b)/2+base[1];
    var over=document.createElement('div');
    over.className='mop-over';
    var svg=mopSvg('svg',{viewBox:'0 0 100 100',preserveAspectRatio:'none',
      'aria-hidden':'true'},over);
    var tie=mopSvg('path',{'class':'mop-tie'},svg);
    var edge=mopSvg('path',{'class':'mop-case'},svg);
    var line=mopSvg('path',{'class':'mop-line'},svg);
    var hit=mopSvg('path',{'class':'mop-hit'},svg);
    var ghost=document.createElement('div');
    ghost.className='mop-ghost';ghost.hidden=true;over.appendChild(ghost);
    var p=t.p,pts=mopPointsOf(p).map(function(o){
      var b=document.createElement('span');
      b.className='mop-pt mop-'+o.what;b.title=o.say;
      b.setAttribute('data-n',o.i);
      /* keyboard access: Tab to a point, the arrows move it, Shift by
         more, and Delete removes a middle point */
      b.tabIndex=0;b.setAttribute('role','button');
      b.setAttribute('aria-label',o.say+'. The arrow keys move it');
      over.appendChild(b);
      b.addEventListener('pointerdown',function(e){
        mopKeyAt={oid:t.a.oid,j:t.j,i:o.i};
        try{b.focus({preventScroll:true});}catch(err){}
        mopGrab(e,t,o,layer,show);});
      b.addEventListener('focus',function(){
        mopKeyAt={oid:t.a.oid,j:t.j,i:o.i};});
      b.addEventListener('keydown',function(e){mopKey(e,t,o);});
      b.addEventListener('dblclick',function(e){
        e.preventDefault();e.stopPropagation();
        if(o.what==='mid'&&mopFree(p)&&p.pts.length>2) mopTakeOut(o.i);
      });
      return b;
    });
    function show(dragging){
      var d=p.k==='code'?cdmWays(t,layer):mopD(p,1,1,ox,oy);
      [line,hit,edge].forEach(function(e){e.setAttribute('d',d);});
      pts.forEach(function(b,i){
        b.style.left=(ox+p.pts[i][0])+'%';b.style.top=(oy+p.pts[i][1])+'%';});
      /* the end points the way the object is going as it gets there */
      var w=mopWalk(p,asp),n=w.length,e=w[n-1],f=w[0],k;
      for(k=n-2;k>0;k--) if(e[2]-w[k][2]>0.02) break;
      if(n>1) f=w[Math.max(0,k)];
      var turn=Math.atan2(e[1]-f[1],(e[0]-f[0])*asp)*180/Math.PI;
      pts.forEach(function(b){
        if(b.classList.contains('mop-end'))
          b.style.setProperty('--mop-turn',turn.toFixed(1)+'deg');});
      /* a cubic's own points are joined to the ends they bend */
      var td='';
      if(p.k==='bez') for(var i=1;i+2<p.pts.length;i+=3)
        [[i-1,i],[i+2,i+1]].forEach(function(m){
          td+='M'+(ox+p.pts[m[0]][0])+' '+(oy+p.pts[m[0]][1])
            +'L'+(ox+p.pts[m[1]][0])+' '+(oy+p.pts[m[1]][1]);});
      tie.setAttribute('d',td);
      ghost.hidden=!dragging;
      if(dragging){
        var r=mopEnd(p);
        ghost.style.left=(box.l+base[0]+r[0])+'%';
        ghost.style.top=(box.t+base[1]+r[1])+'%';
        ghost.style.width=(box.r-box.l)+'%';
        ghost.style.height=(box.b-box.t)+'%';
      }
    }
    /* a press on the line keeps the selection; a double-click puts a point
       there */
    ['mousedown','pointerdown','click'].forEach(function(k){
      over.addEventListener(k,function(e){e.stopPropagation();});});
    hit.addEventListener('dblclick',function(e){
      e.preventDefault();e.stopPropagation();
      var r=layer.getBoundingClientRect();
      mopPutIn(t,[(e.clientX-r.left)/r.width*100-ox,
        (e.clientY-r.top)/r.height*100-oy],asp);
    });
    if(mopFree(p)) hit.setAttribute('class','mop-hit can');
    var tip=mopSvg('title',{},hit);
    tip.textContent=mopFree(p)?'Double-click to put a point here':'';
    show(false);
    host.appendChild(over);
    var kk=mopKeyAt;
    if(kk&&kk.oid===t.a.oid&&kk.j===t.j&&pts[kk.i])
      try{pts[kk.i].focus({preventScroll:true});}catch(err){}
  }
  /* A point moved with the keyboard, as an object is nudged: 0.4 of the
     page a press, 2 with Shift, one Ctrl+Z step each. The start moves the
     object with it, as dragging it does. The keys go no further, or the
     editor would move the object. */
  function mopKey(e,t,o){
    var k=e.key,dx=0,dy=0,st=e.shiftKey?2:0.4;
    if(k==='ArrowLeft') dx=-st; else if(k==='ArrowRight') dx=st;
    else if(k==='ArrowUp') dy=-st; else if(k==='ArrowDown') dy=st;
    else if(k==='Escape'){
      e.preventDefault();e.stopPropagation();
      mopKeyAt=null;e.currentTarget.blur();return;
    }
    else if((k==='Delete'||k==='Backspace')&&o.what==='mid'&&mopFree(t.p)
            &&t.p.pts.length>2){
      e.preventDefault();e.stopPropagation();
      mopKeyAt={oid:t.a.oid,j:t.j,i:Math.max(0,o.i-1)};mopTakeOut(o.i);return;
    }
    else return;
    e.preventDefault();e.stopPropagation();
    mopPreviewStop();
    var was=deep(t.p.pts),pts=deep(was);
    function r2(v){return +v.toFixed(2);}
    pts[o.i]=[r2(was[o.i][0]+dx),r2(was[o.i][1]+dy)];
    /* a cubic's end carries the two points that bend it */
    if(t.p.k==='bez'&&o.i%3===0) [o.i-1,o.i+1].forEach(function(n){
      if(pts[n]) pts[n]=[r2(was[n][0]+dx),r2(was[n][1]+dy)];});
    t.p.pts=pts;
    mopEach(t,function(p){if(p!==t.p) p.pts=deep(pts);});
    if(o.i===0) mopSettle(t,was[0]);
    mopKeyAt={oid:t.a.oid,j:t.j,i:o.i};
    mopCommit();
    if(o.i===0) renderSlide();
  }
  /* The start is the object's own place, or where the previous path
     ended. Dragging it moves it, and the rest of the path stays where it
     is on the slide, so an object grabbed by its middle moves rather than
     gaining a jump. A start already off its object (a .pptx's can be), or
     one nothing can follow (a pinned object, a circle before it), is
     dragged as it is. */
  function mopSettle(t,was){
    var d=t.p.pts[0].slice(),k=-1;
    if(was[0]||was[1]||(!d[0]&&!d[1])) return;
    t.list.forEach(function(o,n){if(o.j===t.j) k=n;});
    function r2(v){return +v.toFixed(2);}
    function rest(p){
      p.pts=p.pts.map(function(q,n){
        return n?[r2(q[0]-d[0]),r2(q[1]-d[1])]:[0,0];});
    }
    if(k===0){
      if(t.idxs.some(function(i){return pinned(t.s.annots[i]);})) return;
      mopEach(t,rest);
      dropTiedCaptions(t.s,t.idxs.slice()).forEach(function(i){
        shiftAnnot(t.s.annots[i],d[0],d[1]);});
      return;
    }
    var pv=t.list[k-1];
    if(pv.p.back||pv.p.k==='circle') return;
    mopEach(t,function(p,x){
      var q=x.paths[pv.j].pts,e=q[q.length-1];
      q[q.length-1]=[r2(e[0]+d[0]),r2(e[1]+d[1])];
      rest(p);
    });
  }
  /* a point dragged: the path as it goes, one undo step when it is let go.
     Shift keeps it level, upright or at 45 degrees from the point before
     it; Escape puts it back. */
  function mopGrab(e,t,o,layer,show){
    if(e.button!==0) return;
    e.preventDefault();e.stopPropagation();
    mopPreviewStop();
    var el=e.currentTarget,r=layer.getBoundingClientRect(),asp=mopAsp(t.s);
    var x0=e.clientX,y0=e.clientY,was=deep(t.p.pts),moved=false;
    var ref=was[o.i?o.i-1:(was.length>1?1:0)];
    try{el.setPointerCapture(e.pointerId);}catch(err){}
    mopDrag=true;
    /* the object goes with its start */
    var goes=o.i===0&&t.list[0].j===t.j&&!was[0][0]&&!was[0][1]
      &&!t.idxs.some(function(i){return pinned(t.s.annots[i]);})
      ?t.idxs:[];
    function carry(dx,dy){
      goes.forEach(function(i){
        $$('.an-item[data-idx="'+i+'"],.an-arrow-line[data-idx="'+i+'"]',
          layer).forEach(function(n){
          n.style.translate=(dx||dy)?(dx*layer.clientWidth/100)+'px '
            +(dy*layer.clientHeight/100)+'px':'';});});
    }
    function put(pts){t.p.pts=pts;mopEach(t,function(p){
      if(p!==t.p) p.pts=deep(pts);});}
    function mv(ev){
      var dx=(ev.clientX-x0)/r.width*100,dy=(ev.clientY-y0)/r.height*100;
      if(!moved&&Math.abs(ev.clientX-x0)+Math.abs(ev.clientY-y0)<3) return;
      moved=true;
      var q=[was[o.i][0]+dx,was[o.i][1]+dy];
      if(ev.shiftKey){
        var vx=(q[0]-ref[0])*asp,vy=q[1]-ref[1],len=Math.hypot(vx,vy);
        var an=Math.round(Math.atan2(vy,vx)/(Math.PI/4))*(Math.PI/4);
        q=[ref[0]+len*Math.cos(an)/asp,ref[1]+len*Math.sin(an)];
      }
      var pts=deep(was);
      pts[o.i]=[+q[0].toFixed(2),+q[1].toFixed(2)];
      /* a cubic's end carries the two points that bend it */
      if(t.p.k==='bez'&&o.i%3===0) [o.i-1,o.i+1].forEach(function(n){
        if(pts[n]) pts[n]=[+(was[n][0]+q[0]-was[o.i][0]).toFixed(2),
          +(was[n][1]+q[1]-was[o.i][1]).toFixed(2)];});
      put(pts);show(o.i!==0);
      if(o.i===0) carry(pts[0][0],pts[0][1]);
    }
    function end(keep){
      el.removeEventListener('pointermove',mv);
      el.removeEventListener('pointerup',up);
      el.removeEventListener('pointercancel',up);
      document.removeEventListener('keydown',esc,true);
      mopDrag=null;
      carry(0,0);
      if(!keep){put(was);mopPaint();return;}
      if(moved&&o.i===0) mopSettle(t,was[0]);
      /* (a press that moved nothing leaves the handle where it is, or the
         second press of a double-click would be on another) */
      if(moved){
        mopCommit();
        if(goes.length) renderSlide();
      }
    }
    function up(){end(true);}
    function esc(ev){
      if(ev.key!=='Escape') return;
      ev.preventDefault();ev.stopImmediatePropagation();end(false);
    }
    el.addEventListener('pointermove',mv);
    el.addEventListener('pointerup',up);
    el.addEventListener('pointercancel',up);
    document.addEventListener('keydown',esc,true);
  }
  function mopTakeOut(n){
    var t=mopSel(); if(!t||!t.p) return;
    mopEach(t,function(p){
      if(p.pts.length<3) return;
      p.pts.splice(n,1);
      if(p.pts.length===2) p.k='line';
    });
    mopCommit();
  }
  /* PURE. Which of the path's pieces q is nearest to */
  function mopNear(p,q,asp){
    var at=p.pts[0],best=0,bd=Infinity;
    function see(x,y,n){
      var d=Math.hypot((x-q[0])*asp,y-q[1]);
      if(d<bd){bd=d;best=n;}
    }
    mopSegs(p).forEach(function(g,n){
      var a=at,e=[g[g.length-2],g[g.length-1]];
      for(var i=0;i<=20;i++){
        var u=i/20,m=1-u;
        if(g[0]==='L') see(a[0]+(e[0]-a[0])*u,a[1]+(e[1]-a[1])*u,n);
        else see(m*m*m*a[0]+3*m*m*u*g[1]+3*m*u*u*g[3]+u*u*u*g[5],
          m*m*m*a[1]+3*m*m*u*g[2]+3*m*u*u*g[4]+u*u*u*g[6],n);
      }
      at=e;
    });
    return best;
  }
  function mopPutIn(t,q,asp){
    if(!mopFree(t.p)) return;
    var n=mopNear(t.p,q,asp);
    mopEach(t,function(p){
      p.pts.splice(n+1,0,[+q[0].toFixed(2),+q[1].toFixed(2)]);
      if(p.k==='line') p.k='poly';
    });
    mopCommit();
  }
  /* ---- Draw a path ---------------------------------------------------------
     Drag and it is a curve, drawn in one go; click and each click is a
     corner, ended with Enter, a double-click or Done. Begun on the object
     it is as it was drawn; begun anywhere else the object goes there first.
     Escape leaves everything as it was. */
  function mopDrawStart(){
    if(mopDraw) mopDrawEnd(false);
    var t=mopSel(),host=stage&&stage.querySelector(':scope>.slide');
    var layer=host&&host.querySelector('.annot-layer');
    if(!t||!layer) return;
    if(!t.idxs.some(function(i){return mopMovable(t.s.annots[i]);})){
      mopAdd('line');return;}
    var box=mopBox(t); if(!box) return;
    var old=host.querySelector(':scope>.mop-over'); if(old) old.remove();
    var b=mopBase(t.a,-1),over=document.createElement('div');
    over.className='mop-over mop-drawing';
    var svg=mopSvg('svg',{viewBox:'0 0 100 100',preserveAspectRatio:'none',
      'aria-hidden':'true'},over);
    var D=mopDraw={s:t.s,sig:String(t.idxs),over:over,layer:layer,
      line:mopSvg('path',{'class':'mop-line'},svg),
      pts:[],stroke:null,asp:mopAsp(t.s),
      box:{l:box.l+b[0],r:box.r+b[0],t:box.t+b[1],b:box.b+b[1]},key:null};
    host.appendChild(over);
    var bar=$('#mopbar');
    if(bar) bar.hidden=false;
    deckEl.classList.add('mop-armed');
    function at(e){
      var r=layer.getBoundingClientRect();
      return [+((e.clientX-r.left)/r.width*100).toFixed(2),
        +((e.clientY-r.top)/r.height*100).toFixed(2)];
    }
    function show(more){
      var q=D.stroke||D.pts.concat(more?[more]:[]);
      D.line.setAttribute('d',q.length?('M'+q.map(function(v){
        return v[0]+' '+v[1];}).join('L')):'');
    }
    ['mousedown','click'].forEach(function(k){
      over.addEventListener(k,function(e){e.stopPropagation();});});
    var from=null;
    over.addEventListener('pointerdown',function(e){
      if(e.button!==0) return;
      e.preventDefault();e.stopPropagation();
      from={x:e.clientX,y:e.clientY,q:at(e)};
      try{over.setPointerCapture(e.pointerId);}catch(err){}
    });
    over.addEventListener('pointermove',function(e){
      if(mopDraw!==D) return;
      if(from&&!D.pts.length&&(D.stroke
         ||Math.hypot(e.clientX-from.x,e.clientY-from.y)>5)){
        if(!D.stroke) D.stroke=[from.q];
        D.stroke.push(at(e));
      }
      show(at(e));
    });
    over.addEventListener('pointerup',function(e){
      if(mopDraw!==D||!from) return;
      e.stopPropagation();from=null;
      if(D.stroke){mopDrawEnd(true);return;}
      D.pts.push(at(e));show(null);
    });
    over.addEventListener('dblclick',function(e){
      e.preventDefault();e.stopPropagation();
      D.pts.pop();                    /* its second press was not a corner */
      mopDrawEnd(true);
    });
    D.key=function(e){
      if(e.key!=='Escape'&&e.key!=='Enter') return;
      e.preventDefault();e.stopImmediatePropagation();
      mopDrawEnd(e.key==='Enter');
    };
    document.addEventListener('keydown',D.key,true);
  }
  function mopDrawEnd(keep){
    var D=mopDraw; if(!D) return;
    mopDraw=null;
    document.removeEventListener('keydown',D.key,true);
    D.over.remove();
    var bar=$('#mopbar');if(bar) bar.hidden=true;
    deckEl.classList.remove('mop-armed');
    var q=D.stroke?mopThin(D.stroke,0.5,D.asp):D.pts;
    var t=keep?mopSel():null;
    if(t&&t.s===D.s&&String(t.idxs)===D.sig&&q.length){
      var b=D.box,f=q[0],pad=2,ox=(b.l+b.r)/2,oy=(b.t+b.b)/2;
      var on=f[0]>b.l-pad&&f[0]<b.r+pad&&f[1]>b.t-pad&&f[1]<b.b+pad;
      var pts=on?q.map(function(v){return [+(v[0]-f[0]).toFixed(2),
          +(v[1]-f[1]).toFixed(2)];})
        :[[0,0]].concat(q.map(function(v){return [+(v[0]-ox).toFixed(2),
          +(v[1]-oy).toFixed(2)];}));
      var far=pts.some(function(v){
        return Math.abs(v[0])+Math.abs(v[1])>1;});
      if(pts.length>1&&far){
        mopAdd(pts.length===2?'line':(D.stroke?'curve':'poly'),pts);
        return;
      }
      toast('Nothing drawn: drag across the slide, or click each corner');
    }
    mopPaint();
  }
  /* PURE. A freehand line in the fewest points that keep its shape
     (Ramer-Douglas-Peucker), to within `eps` percent of the page's height */
  function mopThin(q,eps,asp){
    if(q.length<3) return q;
    var a=q[0],b=q[q.length-1],dx=(b[0]-a[0])*asp,dy=b[1]-a[1],
      len=Math.hypot(dx,dy),far=0,at=0;
    for(var i=1;i<q.length-1;i++){
      var x=(q[i][0]-a[0])*asp,y=q[i][1]-a[1];
      var d=len>1e-6?Math.abs(x*dy-y*dx)/len:Math.hypot(x,y);
      if(d>far){far=d;at=i;}
    }
    if(far<=eps) return [a,b];
    return mopThin(q.slice(0,at+1),eps,asp).slice(0,-1)
      .concat(mopThin(q.slice(at),eps,asp));
  }
  /* ---- the ribbon ----------------------------------------------------------- */
  var MOP_REP=[['1','Once'],['2','2 times'],['3','3 times'],['4','4 times'],
    ['5','5 times'],['10','10 times'],['0','Until the slide ends']];
  /* a kind, drawn: its own path, small */
  function mopIcon(k){
    if(k==='code') return bic('moves');
    var p=k==='free'?{k:'curve',pts:[[0,0],[6,-9],[12,2],[18,-7],[26,-1]]}
      :{k:k,pts:mopBirth(k,50,50,1)};
    if(k==='poly'||k==='bez') p={k:'poly',pts:[[0,0],[8,-9],[16,0],[26,-8]]};
    var w=mopWalk(p,1),xs=w.map(function(q){return q[0];}),
      ys=w.map(function(q){return q[1];});
    var l=Math.min.apply(null,xs),r=Math.max.apply(null,xs),
      t=Math.min.apply(null,ys),b=Math.max.apply(null,ys);
    var s=Math.min(26/Math.max(1,r-l),14/Math.max(1,b-t));
    var ox=16-(l+r)/2*s,oy=10-(t+b)/2*s,e=w[w.length-1];
    return '<svg class="mop-ico" viewBox="0 0 32 20" width="32" height="20" '
      +'aria-hidden="true"><path d="'+mopD(p,s,s,ox,oy)+'" fill="none" '
      +'stroke="currentColor" stroke-width="1.5" stroke-linecap="round" '
      +'stroke-linejoin="round"/><circle cx="'+(e[0]*s+ox).toFixed(1)
      +'" cy="'+(e[1]*s+oy).toFixed(1)+'" r="2.2" fill="currentColor"/></svg>';
  }
  /* a path in words: what kind, and the click it is on */
  function mopSay(s,p){
    var sp=mopStop(slideBuildSteps(s),flipPlan(s),p);
    return mopName(p)+(sp==null?'':', click '+(sp+1));
  }
  function mopMenu(btn){
    var t=mopSel(),had=$('#mop-menu');
    if(had){overlayDrop(had);return;}
    if(!t) return;
    var m=document.createElement('div');
    m.className='sh-menu mop-menu';m.id='mop-menu';
    menuHead(m,t.list.length?'Then along another path':'Move it along a path');
    var grid=document.createElement('div');grid.className='mop-kinds';
    MOP_KINDS.forEach(function(k){
      var b=document.createElement('button');
      b.type='button';b.className='sh-opt mop-kind';
      b.setAttribute('data-k',k[0]);
      b.innerHTML=mopIcon(k[0])+'<span>'+esc(k[1])+'</span>';
      b.title=k[2];
      b.addEventListener('click',function(e){
        e.stopPropagation();overlayDrop(m);mopAdd(k[0]);});
      grid.appendChild(b);
    });
    m.appendChild(grid);
    if(t.list.length){
      menuHead(m,t.list.every(cdmIsMove)?'Its moves'
        :t.list.some(cdmIsMove)?'Its paths and moves'
          :t.list.length===1?'Its path':'Its paths');
      t.list.forEach(function(o){
        var r=document.createElement('div');r.className='mop-row';
        var b=document.createElement('button');
        b.type='button';b.className='dbtn sh-opt mop-one';
        b.innerHTML=mopIcon(o.p.k)+'<span>'+esc(mopSay(t.s,o.p))+'</span>';
        b.setAttribute('aria-pressed',o.j===t.j?'true':'false');
        b.title='Look at this path on the slide';
        b.addEventListener('click',function(e){
          e.stopPropagation();overlayDrop(m);mopLookAt(o.j);});
        var x=document.createElement('button');
        x.type='button';x.className='dbtn sh-opt mop-out';
        x.innerHTML=bic('trash')+' Remove';
        x.title='Take this off. The object stays on the slide';
        x.addEventListener('click',function(e){
          e.stopPropagation();overlayDrop(m);mopRemove(o.j);});
        r.appendChild(b);r.appendChild(x);m.appendChild(r);
      });
    }
    overlayMount(btn,m);
  }
  function mopSync(){
    var b=$('#anim-mop'); if(!b) return;
    var t=mopSel(),can=!!t&&t.idxs.some(function(i){
      return mopMovable(t.s.annots[i]);});
    var armed=typeof seqOn==='function'&&seqOn();
    b.disabled=!can||armed;
    b.title=can?'Move this along a path on a click'
      :(t?'This line is attached to an object and moves with it'
        :'Select something on the slide first');
    cdmSync(t,can&&!armed);
    chsSync(t);
    var on=!!(t&&t.p)&&!armed,o=on?mopOpt(t.p):null,
      move=on&&t.p.k==='code';
    b.setAttribute('aria-pressed',on&&!move?'true':'false');
    /* each tile says what the object has of its own */
    var words=[false,true].map(function(m){
      var mine=on?t.list.filter(function(q){return cdmIsMove(q)===m;}):[],
        e=$(m?'#anim-code-say':'#anim-mop-say'),w=mine.length>1
          ?mine.length+(m?' moves':' paths'):mine.length?mopName(mine[0].p):'';
      if(e){
        e.hidden=!w;e.textContent=w;
        e.parentNode.classList.toggle('has-val',!!w);
      }
      return w;}).filter(Boolean).join(', ');
    var grp=$('#anim-mop-group');
    if(grp) grp.setAttribute('data-say',words);
    ['dur','start','rep','back'].forEach(function(k){
      var c=$('#anim-mop-'+k+'cell'); if(c) c.hidden=!on;});
    var wc=$('#anim-mop-waitcell');
    if(!on){if(wc) wc.hidden=true;mopPaint();return;}
    function set(id,v){
      var e=$(id);
      if(e&&document.activeElement!==e) e.value=v;
    }
    set('#anim-mop-dur',o.dur);
    var st=mopStart(t),ss=$('#anim-mop-start');
    if(ss){
      var w=ss.querySelector('[value="with"]');
      if(w) w.disabled=st.c<=0&&!st.shared;
      set('#anim-mop-start',st.mode);
    }
    if(wc) wc.hidden=st.mode!=='after';
    set('#anim-mop-wait',st.after||1);
    var rs=$('#anim-mop-rep');
    if(rs){
      if(!rs.querySelector('[value="'+o.rep+'"]')){
        var op=document.createElement('option');
        op.value=String(o.rep);op.textContent=o.rep+' times';
        rs.insertBefore(op,rs.lastElementChild);
      }
      set('#anim-mop-rep',String(o.rep));
    }
    var bk=$('#anim-mop-back');
    if(bk) bk.setAttribute('aria-pressed',o.back?'true':'false');
    mopPaint();
  }
  function mopBoot(){
    var b=$('#anim-mop'); if(!b) return;
    b.addEventListener('click',function(e){e.stopPropagation();mopMenu(b);});
    var rep=$('#anim-mop-rep');
    if(rep) MOP_REP.forEach(function(o){
      var op=document.createElement('option');
      op.value=o[0];op.textContent=o[1];rep.appendChild(op);});
    function num(id,fn){
      var i=$(id); if(!i) return;
      i.addEventListener('change',function(){fn(parseFloat(i.value),i);});
      i.addEventListener('keydown',function(e){
        e.stopPropagation();
        if(e.key==='Enter'){e.preventDefault();i.blur();}});
    }
    num('#anim-mop-dur',function(v,i){
      v=Math.round(mopNum(v,2,0.1,60)*100)/100;i.value=v;mopSet1('dur',v);});
    num('#anim-mop-wait',function(v,i){
      v=animAfterSec(v)||1;i.value=v;mopStartSet('after',v);});
    function sel(id,fn){
      var s=$(id);
      if(s) s.addEventListener('change',function(){fn(s.value);});
    }
    sel('#anim-mop-start',function(v){
      mopStartSet(v,parseFloat(($('#anim-mop-wait')||{}).value));});
    sel('#anim-mop-rep',function(v){mopSet1('rep',+v);});
    var bk=$('#anim-mop-back');
    if(bk) bk.addEventListener('click',function(e){
      e.stopPropagation();
      var t=mopSel();if(t&&t.p) mopSet1('back',t.p.back?0:1);});
    var dn=$('#mop-done'),cn=$('#mop-cancel');
    if(dn) dn.addEventListener('click',function(e){
      e.stopPropagation();mopDrawEnd(true);});
    if(cn) cn.addEventListener('click',function(e){
      e.stopPropagation();mopDrawEnd(false);});
    mopSync();
  }
  /* ---- the Animation panel's section ------------------------------------------ */
  function cfgPath(host,a){
    cfgHead(host,'moves along a path');
    var row=cfgRow(host,'cfg-mop'),t=mopSel(),can=mopMovable(a);
    MOP_KINDS.forEach(function(k){
      var c=cfgChip(row,mopIcon(k[0]),k[1],false,k[2],function(){mopAdd(k[0]);});
      c.disabled=!can;
    });
    cfgChip(row,mopIcon('code'),'Pick a move',false,'A bounce, a swing, a '
      +'fall and more, with sliders, or your own in code',function(){
        cdmOpen();
        if(cdmSel(t)){cdmWant='new';cdmRender();}}).disabled=!can;
    if(!can&&a.k==='arrow'&&(a.c1||a.c2))
      cfgNote(host,'It is joined to something, so it goes where that goes.');
    if(!t||!t.p) return;
    if(t.list.length>1){
      var which=cfgRow(host);
      t.list.forEach(function(o){
        cfgChip(which,mopIcon(o.p.k),mopSay(t.s,o.p),o.j===t.j,
          'Look at this path on the slide',function(){mopLookAt(o.j);});});
    } else cfgNote(host,mopSay(t.s,t.p)+'.');
    var o=mopOpt(t.p),st=mopStart(t);
    cfgRange(host,'Duration',o.dur,0.1,Math.max(20,o.dur),0.1,
      function(v){return +(+v).toFixed(2)+' s';},
      'How long it takes to go once',function(v){
        mopSet1('dur',Math.round(v*100)/100);});
    cfgSelect(host,'Easing',MOP_EASE,o.ease,function(v){mopSet1('ease',v);});
    cfgHead(host,t.p.k==='code'?'when it makes the move'
      :'when it starts along the path');
    var r2=cfgRow(host);
    [['click','On click','locate','On a click of its own'],
     ['with','With previous','together','On the click before'],
     ['after','After previous','reload','By itself, some seconds after '
       +'what is before it']].forEach(function(p){
      var c=cfgChip(r2,p[2]==='locate'?bic('locate')
        :(p[2]==='together'?bic('together'):bic('reload')),
        p[1],st.mode===p[0],p[3],function(){mopStartSet(p[0],st.after||1);});
      if(p[0]==='with'&&st.c<=0&&!st.shared){
        c.disabled=true;
        c.title='The first click has nothing before it';
      }
    });
    if(st.mode==='after') cfgRange(host,'Wait',st.after||1,0.1,
      Math.max(10,st.after),0.1,function(v){return animAfterSay(v);},
      'Seconds after what is before it',function(v){mopStartSet('after',v);});
    cfgRange(host,'Delay',o.dl,0,Math.max(10,o.dl),0.1,function(v){
      return v?(+(+v).toFixed(2)+' s'):'none';},
      'Seconds to wait after the click before it moves',function(v){
        mopSet1('dl',Math.round(v*100)/100);});
    cfgRange(host,'Repeat',o.rep,0,Math.max(20,o.rep),1,function(v){
      return v?(v+(+v===1?' time':' times')):'until the slide ends';},
      'How many times it goes. 0 keeps going until the slide ends',
      function(v){mopSet1('rep',Math.round(v));});
    var dr=cfgRow(host);
    cfgChip(dr,bic('flyin'),'One way',!o.back,
      'It stays where the path ends',function(){mopSet1('back',0);});
    cfgChip(dr,bic('swap'),'Back and forth',o.back,
      'It goes there and comes back',function(){mopSet1('back',1);});
    if((t.p.k==='poly'||t.p.k==='curve')&&t.p.pts.length>2){
      var sm=cfgRow(host);
      cfgChip(sm,mopIcon('curve'),'Smooth',t.p.k==='curve','',
        function(){mopSmooth(true);});
      cfgChip(sm,mopIcon('poly'),'Corners',t.p.k==='poly','',
        function(){mopSmooth(false);});
    }
    var acts=cfgRow(host,'cfg-acts');
    function act(say,tip,fn){
      var b=document.createElement('button');
      b.type='button';b.className='anim-mini';
      b.textContent=say;b.title=tip;
      b.addEventListener('click',function(e){e.stopPropagation();fn();});
      acts.appendChild(b);
    }
    act('Play it here','Goes along this path on the slide',function(){
      mopPreview();});
    if(t.p.k==='code') act('Change it','Its sliders, another move, or its '
      +'code',function(){cdmOpen();});
    else act('Reverse','The same path, from its end to its start',mopOther);
    act(t.p.k==='code'?'Take it off':'Remove path','The object stays on the '
      +'slide',function(){mopRemove(null);});
  }
