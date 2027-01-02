/* 35-arranging.js: stacking, arranging, aligning and distributing.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Stacking order ----
     There is no z property: order in s.annots is the order on the page, so
     every one of these is an array move. They act on the whole selection,
     so bringing a group to the front brings every member. `step` moves each
     past its own neighbour instead of all the way, which is what you want
     when three things overlap; both pairs exist, as in Word and
     PowerPoint. */
  function zReorder(front,step){
    var s=pres.slides[cur];
    if(!s||!s.annots) return;
    var idxs=selIdxs(),sel=idxs.map(function(i){return s.annots[i];});
    if(!idxs.length) return;
    /* the marks on it stay over it */
    idxs=mkWith(s,idxs).sort(function(a,b){return a-b;});
    var n=s.annots.length;
    /* already as far as it goes: say so rather than silently doing
       nothing, which reads as a broken button */
    var atEnd=front
      ?idxs[0]===n-idxs.length
      :idxs[idxs.length-1]===idxs.length-1;
    /* say the words promised above, not a bare return */
    if(atEnd){
      toast((front?'Already in front of everything on this '
        :'Already behind everything on this ')+pageWord());
      return;
    }
    var before=s.annots;
    s.annots=zOrder(before,idxs,front,step);
    retieAfter(s,before);   /* ties are indices too */
    /* the selection is a set of indices, so it has to be rebuilt */
    var moved=sel.map(function(a){return s.annots.indexOf(a);});
    selSet=moved;selAnnot=moved[moved.length-1];
    markDirty();
    var l=stage.querySelector('.annot-layer');
    if(l){renderAnnots(l,s);paintSel(l);showFmt();renderSelPane();}
  }
  /* The list with the objects at `idxs` in front of (or behind) all the
     rest, in their own order; or, one step at a time, each past the
     unselected neighbour in front of it (or behind it). Two selected
     objects that are apart stay apart: taken as one block, the further one
     would go the wrong way. */
  function zOrder(list,idxs,front,step){
    var on=list.map(function(a,i){return idxs.indexOf(i)>=0;});
    if(!step){
      var mv=list.filter(function(a,i){return on[i];}),
          rest=list.filter(function(a,i){return !on[i];});
      return front?rest.concat(mv):mv.concat(rest);
    }
    var out=list.slice(),d=front?1:-1,n=out.length;
    for(var k=front?n-2:1;k>=0&&k<n;k-=d){
      if(!on[k]||on[k+d]) continue;
      var a=out[k];out[k]=out[k+d];out[k+d]=a;
      on[k]=false;on[k+d]=true;
    }
    return out;
  }
  function zMove(front){zReorder(front,false);}
  var fwdBtn=$('#fmt-forward');
  if(fwdBtn) fwdBtn.addEventListener('click',function(){
    zReorder(true,true);});
  var bwdBtn=$('#fmt-backward');
  if(bwdBtn) bwdBtn.addEventListener('click',function(){
    zReorder(false,true);});
  var frontBtn=$('#fmt-front');
  if(frontBtn) frontBtn.addEventListener('click',function(){
    zMove(true);});
  var backBtn=$('#fmt-back');
  if(backBtn) backBtn.addEventListener('click',function(){
    zMove(false);});
  /* ---- Row / Grid arrange + "Make same size" (multi-selection) ---- */
  /* the selected, laid-out items with their visual rects (an aspect-fitted
     figure answers with the plot it shows, not its stored box).

     `sizeOnly` names which lock excuses an item. A position lock is about
     position, so only a full lock takes an item out of a resize; filtering
     on pinned() for every caller would make "Match widths to the widest"
     silently skip a position-locked box. */
  /* A line is lined up by the box round its points. Arrows must not be
     dropped here, or Flip and Centre on page would say "Select something
     first" over a selected line, and aligning or spacing would leave every
     line where it was. It has no size to match, so the size-only reading
     still leaves it out.
     Each answer carries two boxes: `r` (with w and h), what the page shows
     (the outline round a turned box, which is what lining up is by), and
     `b`, the object's own box, which is what a corner or a size is
     written back to (placeAt, sameSize). They differ only for a turned
     object (annotBoxPct, 25-selecting.js). */
  function selRectIdxs(sizeOnly){
    var s=pres.slides[cur]; if(!s) return [];
    var l=stage.querySelector('.annot-layer'); if(!l) return [];
    var on=selSet.filter(function(i){return typeof i==='number';});
    return (typeof mkFree==='function'?mkFree(s,on):on)
      .filter(function(i){
        var a=(s.annots||[])[i];
        if(!a||a.hide||(sizeOnly&&a.k==='arrow')) return false;
        if(sizeOnly?lockedAll(a):pinned(a)) return false;
        if(a.k==='arrow') return true;
        if(a.w!=null&&(a.h!=null||(a.k==='text'&&a.fh>0))) return true;
        return !!l.querySelector('.an-item[data-idx="'+i+'"]');
      });
  }
  function selRects(sizeOnly){
    var s=pres.slides[cur]; if(!s) return [];
    var l=stage.querySelector('.annot-layer'); if(!l) return [];
    var out=selRectIdxs(sizeOnly).map(function(i){
        var a=(s.annots||[])[i];
        var b=annotBoxPct(l,s,i);
        if(!b) return null;
        var r=turnOf(a)?turnedBounds(b,turnOf(a)):b;
        return {i:i,a:a,r:r,w:r.r-r.l,h:r.b-r.t,
          b:{l:b.l,t:b.t,w:b.r-b.l,h:b.b-b.t}};
      }).filter(Boolean);
    /* a figure's tied caption goes where the figure goes (placeAt), unless
       it is one of these itself */
    out.forEach(function(x){
      var ci=x.a.cap?capOfFig(s,x.a):-1;
      if(ci>=0&&!out.some(function(y){return y.i===ci;}))
        x.cap=s.annots[ci];
    });
    return out;
  }
  /* How many selRects would answer, without measuring any of them. The
     Arrange menu and the Same-size cell only ask whether there are two,
     and measuring every selected item forces a layout each. The filters
     are the same; a box annotRectPct cannot answer for is one with no
     stored size and nothing drawn to measure, which is asked here of the
     model and the layer's markup instead. (One deliberate difference: a
     layer with no size at all, the editor hidden, counts what is drawn on
     it; the next selection on screen recounts.) */
  function selRectCount(sizeOnly){
    return selRectIdxs(sizeOnly).length;
  }
  function selBBox(items){
    var bb={l:1e9,r:-1e9,t:1e9,b:-1e9};
    items.forEach(function(x){
      bb.l=Math.min(bb.l,x.r.l);bb.r=Math.max(bb.r,x.r.r);
      bb.t=Math.min(bb.t,x.r.t);bb.b=Math.max(bb.b,x.r.b);});
    return bb;
  }
  /* Groups stay organisational everywhere else. Arrange is the one place
     where a fully selected group is a layout unit: its members keep their
     offsets while the group's outer box is lined up or spaced. A partial
     group remains independent, as ordinary selection promises. */
  function arrangeFullGroups(idxs){
    var s=pres.slides[cur],all={},got={},out={};
    (s&&s.annots||[]).forEach(function(a){
      if(a&&a.grp!=null){var k='g'+a.grp;all[k]=(all[k]||0)+1;}});
    idxs.forEach(function(i){
      var a=(s.annots||[])[i];
      if(a&&a.grp!=null){var k='g'+a.grp;got[k]=(got[k]||0)+1;}});
    Object.keys(got).forEach(function(k){
      if(got[k]===all[k]) out[k]=got[k];});
    return out;
  }
  /* Which unit each of these belongs to, by name; '' is a unit of its own.
     A figure and its tied caption are one as well, or lining up the tops
     of two captioned pictures would lay each caption over its picture --
     unless the two are all there is to line up. */
  function arrangeUnits(idxs){
    var an=pres.slides[cur].annots||[],full=arrangeFullGroups(idxs);
    var key=idxs.map(function(i){
      var g='g'+an[i].grp; return full[g]?g:'';});
    if(idxs.length>2) idxs.forEach(function(i,n){
      if(!an[i].capOf||key[n]) return;
      idxs.forEach(function(j,m){
        if(an[j].cap!==an[i].capOf) return;
        key[n]=key[m]=key[m]||('c'+an[j].cap);
      });
    });
    return key;
  }
  /* A line attached at both ends goes where those two go: it is not one of
     the things put in a row, evened out or lined up. */
  function placedByJoins(i){
    var s=pres.slides[cur];
    return lineHeld(s,(s.annots||[])[i]);
  }
  function arrangeRects(){
    var items=selRects().filter(function(x){return !placedByJoins(x.i);}),
      units=[],by={};
    var key=arrangeUnits(items.map(function(x){return x.i;}));
    items.forEach(function(x,n){
      var k=key[n];
      if(!k){units.push(x);return;}
      var u=by[k];
      if(!u){u={members:[],r:{l:1e9,r:-1e9,t:1e9,b:-1e9}};
        by[k]=u;units.push(u);}
      u.members.push(x);
      u.r.l=Math.min(u.r.l,x.r.l);u.r.r=Math.max(u.r.r,x.r.r);
      u.r.t=Math.min(u.r.t,x.r.t);u.r.b=Math.max(u.r.b,x.r.b);
    });
    units.forEach(function(x){
      if(x.members){x.w=x.r.r-x.r.l;x.h=x.r.b-x.r.t;}});
    return units;
  }
  function arrangeRectCount(){
    var seen={};
    return arrangeUnits(selRectIdxs().filter(function(i){
      return !placedByJoins(i);})).filter(function(k){
      if(!k) return true;
      if(seen[k]) return false;
      return (seen[k]=true);
    }).length;
  }
  /* l2/t2 are where the outline's top left goes. The move is that far, and
     it is the object's own corner that is written: writing the outline's
     corner would put a turned text box's top left where its outline
     began, so Align left would move it up the page too. */
  function placeAt(x,l2,t2){
    var dx=l2-x.r.l,dy=t2-x.r.t;
    if(x.members){x.members.forEach(function(m){
      placeAt(m,m.r.l+dx,m.r.t+dy);});return;}
    /* a line is moved by its points */
    if(x.a.k==='arrow'){shiftAnnot(x.a,dx,dy);return;}
    if(x.cap&&!pinned(x.cap)) shiftAnnot(x.cap,dx,dy);
    var b=x.b||{l:x.r.l,t:x.r.t,w:x.w,h:x.h};
    anchorSet(x.a,b.l+dx,b.t+dy,b.w,b.h);
    /* figure frames: pin the model to the visual box so the aspect fit
       re-renders the plot exactly in the slot we computed */
    if(x.a.k==='cell'){x.a.w=b.w;x.a.h=b.h;}
  }
  function rerenderSel(){
    markDirty();
    var s=pres.slides[cur];
    var l=stage.querySelector('.annot-layer');
    if(l&&s){renderAnnots(l,s);paintSel(l);}
    /* the numbers follow an arrange, as they follow a drag */
    if(typeof sizePaneSync==='function') sizePaneSync();
  }
  function arrangeRow(){
    var items=arrangeRects(); if(items.length<2) return;
    var bb=selBBox(items);
    items.sort(function(p,q){return p.r.l-q.r.l;});
    var sum=0;items.forEach(function(x){sum+=x.w;});
    /* keep the selection's horizontal span; if the items cannot fit in it
       side by side, fall back to the deck's own gap, the spacing token, so
       one deck's rhythm is one number rather than a constant repeated in
       three arrange verbs */
    var gap=(bb.r-bb.l>=sum)
      ?((bb.r-bb.l-sum)/(items.length-1)):tokens().gap;
    var cy=(bb.t+bb.b)/2,x0=bb.l;
    items.forEach(function(x){
      placeAt(x,x0,cy-x.h/2);x0+=x.w+gap;});
    rerenderSel();
  }
  function arrangeGrid(){
    var items=arrangeRects(); if(items.length<2) return;
    var bb=selBBox(items);
    /* reading order: rows top-to-bottom, then left-to-right */
    items.sort(function(p,q){return (p.r.t-q.r.t)||(p.r.l-q.r.l);});
    var n=items.length,cols=Math.ceil(Math.sqrt(n)),rows;
    /* the Columns and Rows the Arrange menu asked for, when they were set
       for this many objects */
    var ag=$('#ar-grid'),wantC=0,wantR=0;
    if(ag&&ag._n===n){
      wantC=parseInt($('#ar-cols').value,10)||0;
      wantR=parseInt($('#ar-rows').value,10)||0;
    }
    if(wantC>0) cols=wantC; else if(wantR>0) cols=Math.ceil(n/wantR);
    rows=Math.max(Math.ceil(n/cols),wantR);
    var mw=0,mh=0;
    items.forEach(function(x){mw=Math.max(mw,x.w);mh=Math.max(mh,x.h);});
    /* grid cells at least as big as the largest item, growing past the
       current bounding box when the items started stacked */
    var tg=tokens().gap;
    var cw=Math.max((bb.r-bb.l)/cols,mw+tg);
    var ch=Math.max((bb.b-bb.t)/rows,mh+tg);
    var ox=Math.max(0,Math.min(bb.l,100-cw*cols));
    var oy=Math.max(0,Math.min(bb.t,100-ch*rows));
    items.forEach(function(x,k){
      placeAt(x,
        ox+(k%cols)*cw+(cw-x.w)/2,
        oy+Math.floor(k/cols)*ch+(ch-x.h)/2);
    });
    rerenderSel();
  }
  function sameSize(mode){
    var s=pres.slides[cur],layer=stage.querySelector('.annot-layer');
    var items=selRects(true);
    /* a caption goes with its picture, unless those two are all there is */
    var own=dropTiedCaptions(s,items.map(function(x){return x.i;}));
    if(own.length>1) items=items.filter(function(x){
      return own.indexOf(x.i)>=0;});
    if(items.length<2) return;
    var caps=items.map(function(x){return capHold(layer,s,x.i,own);});
    /* the sizes matched are the objects' own (the W and H the fields
       show), not the outline round a turned one */
    items.forEach(function(x){x.w=x.b.w;x.h=x.b.h;x.r={l:x.b.l,t:x.b.t,
      r:x.b.l+x.b.w,b:x.b.t+x.b.h};});
    var nums=selSet.filter(function(i){return typeof i==='number';});
    var ref=null;
    if(mode==='first'||mode==='last'){
      var want=(mode==='first')?nums[0]:nums[nums.length-1];
      ref=items.filter(function(x){return x.i===want;})[0];
    } else {
      items.forEach(function(x){
        if(!ref||(mode==='smallest'
          ?x.w*x.h<ref.w*ref.h:x.w*x.h>ref.w*ref.h)) ref=x;});
    }
    /* w / h / both take the biggest as the model: matching down to the
       smallest usually crops something, matching up never does */
    if(mode==='w'||mode==='h'||mode==='both'){
      ref=null;
      items.forEach(function(x){
        var v=(mode==='h')?x.h:(mode==='w'?x.w:x.w*x.h);
        var rv=ref?((mode==='h')?ref.h:(mode==='w'?ref.w:ref.w*ref.h)):-1;
        if(v>rv) ref=x;});
    }
    if(!ref) ref=items[items.length-1];  /* the reference was an arrow */
    items.forEach(function(x){
      if(x===ref) return;
      /* (a pinned one is stored as its distance from its corner) */
      if(x.a.k==='cell') anchorSet(x.a,x.r.l,x.r.t,x.w,x.h);
      if(mode!=='h') x.a.w=ref.w;
      if(mode==='w') return;
      /* a text box is as tall as its words until it is given a height to
         keep, as its top and bottom handles give it one; code is always as
         tall as its lines */
      if(x.a.k==='text') x.a.fh=Math.round(ref.h*100)/100;
      else if(!autoTall(x.a)) x.a.h=ref.h;
    });
    capsFollow(layer,s,caps);
    toast(mode==='w'?'Matched widths to the widest'
      :mode==='h'?'Matched heights to the tallest'
      :mode==='both'?'Matched sizes to the biggest'
      :('Same size as the '+
        (mode==='first'?'first selected':mode==='last'
         ?'last selected':mode)));
    rerenderSel();
  }
  /* ---- Centre on the page ----
     Aligning puts items in line with each other; this puts them in line
     with the page. With one item selected the two look the same, but for a
     block of three, aligning centres them on their own average. The
     selection moves as one, so the arrangement inside it is
     preserved. */
  function centreOnPage(how){
    var items=selRects().filter(function(x){return !placedByJoins(x.i);});
    if(!items.length){noneToMove();return;}
    var bb=selBBox(items);
    /* a board has no page: the middle of what the window shows */
    var sb=typeof isStarboard==='function'&&isStarboard()
      &&typeof sbViewRect==='function';
    var vr=sb?sbViewRect():{x:0,y:0,w:100,h:100};
    var dx=(how==='vmiddle')?0:(vr.x+vr.w/2-(bb.l+bb.r)/2);
    var dy=(how==='hcenter')?0:(vr.y+vr.h/2-(bb.t+bb.b)/2);
    items.forEach(function(x){placeAt(x,x.r.l+dx,x.r.t+dy);});
    rerenderSel();
    toast(sb?'Centred on the screen':'Centred on the page');
  }
  /* ---- close the gaps -------------------------------------------------
     The opposite of "space them evenly": push everything up against its
     neighbour, in order, keeping the first one where it is. This is the
     one you want after deleting something out of a row. */
  function closeGaps(axis){
    var items=arrangeRects();
    if(needTwo(items,'push together')) return;
    var horiz=(axis==='h');
    items.sort(function(a,b){
      return horiz?(a.r.l-b.r.l):(a.r.t-b.r.t);});
    /* a hair of air, not a hard butt joint: the deck's own spacing token
       halved, so "close the gaps" is tighter than "space them out" by
       construction */
    var GAP=tokens().gap/2;
    var at=horiz?items[0].r.l:items[0].r.t;
    items.forEach(function(x){
      if(horiz){placeAt(x,at,x.r.t);at+=x.w+GAP;}
      else {placeAt(x,x.r.l,at);at+=x.h+GAP;}
    });
    rerenderSel();
    toast('Pushed together');
  }
  /* ---- flip ------------------------------------------------------------
     Mirror the selection within its own bounding box. With one item that
     is a no-op on its position and only matters to arrows and freehand,
     which carry real geometry to mirror; with several it reverses their
     order, which is the useful case. */
  /* the kinds whose content can be mirrored. A text box, a table, a chart
     and a web page are not: their words would read backwards, and
     PowerPoint does not mirror them either. */
  var FLIPPABLE={image:1,cell:1,flip:1,rect:1,video:1,camera:1};
  /* what a flip can mirror: the kinds above, and the two whose points
     are their geometry -- a freehand stroke and a line */
  function canFlip(a){
    return !!a&&!a.hide&&(!!FLIPPABLE[a.k]||a.k==='draw'||a.k==='arrow'
      ||isShapeText(a));   /* the shape is, its words are not */
  }
  function flipSel(axis){
    /* what is locked in position is mirrored where it stands */
    var items=selRects(),held=selRects(true).filter(function(x){
      return pinned(x.a);});
    if(!items.length&&!held.length){noneToMove();return;}
    /* nothing here mirrors: say so, rather than claim a flip that changed
       nothing */
    if(!items.concat(held).some(function(x){return canFlip(x.a);})){
      toast('Text boxes, tables and charts cannot be flipped');return;}
    /* nor does a line held at both ends, unless its bow has a side */
    if(items.concat(held).every(function(x){
      return placedByJoins(x.i)&&!x.a.curve;})){toast(LINE_HELD);return;}
    var bb=selBBox(items),horiz=(axis==='h');
    items.concat(held).forEach(function(x){
      var a=x.a;
      /* a line's points are its geometry: mirrored about the middle of
         the selection, which puts it in its mirrored place too */
      if(a.k==='arrow'){
        var s0=pres.slides[cur],by=lineHold(s0,a),
          at=horiz?(bb.l+bb.r)/2:(bb.t+bb.b)/2;
        lineSettle(s0,a);
        /* one end on a thing that is not flipped too: it leaves that thing
           on the other side */
        if(by&&!items.some(function(y){return y.i===by.i;}))
          at=horiz?by.x:by.y;
        flipLine(a,horiz,at);
        lineSettle(s0,a);
        return;
      }
      if(held.indexOf(x)>=0){/* stays */}
      else if(horiz) placeAt(x,bb.l+bb.r-x.r.l-x.w,x.r.t);
      else placeAt(x,x.r.l,bb.t+bb.b-x.r.t-x.h);
      if(a.k==='draw'&&Array.isArray(a.pts)){
        var flipPts=function(l){return l.map(function(q){
          return horiz?[1-q[0],q[1]]:[q[0],1-q[1]];});};
        a.pts=flipPts(a.pts);
        /* and every stroke joined to it */
        if(Array.isArray(a.more)) a.more.forEach(function(m){
          if(m&&Array.isArray(m.pts)) m.pts=flipPts(m.pts);});
      } else if(FLIPPABLE[a.k]||isShapeText(a)){
        /* and what it shows is mirrored too */
        var key=horiz?'flipH':'flipV';
        if(a[key]) delete a[key]; else a[key]=1;
        /* a turned thing mirrors about the page's axis, not its own */
        if(a.rot) a.rot=(360-a.rot)%360||undefined;
        if(a.rot===undefined) delete a.rot;
      }
    });
    rerenderSel();
    toast(horiz?'Flipped left to right':'Flipped top to bottom');
  }
  /* Flip's rows are there for what they can change: the two flips for
     something with a mirror image, Straighten for something turned, and the
     button itself while it has a row (from showFmt) */
  function rotMenuSync(){
    var m=$('#fmt-rot-menu'),w=$('#fmt-rotwrap'); if(!m) return;
    var s=pres.slides[cur],objs=selIdxs().map(function(i){
      return typeof i==='number'?(s&&s.annots||[])[i]:null;})
      .filter(Boolean);
    var can=objs.some(canFlip),turned=objs.some(function(a){
      return a.k==='arrow'||(+a.rot||0)%360!==0;});
    $$('[data-rot^="f:"]',m).forEach(function(b){b.hidden=!can;});
    var st=$('#fmt-rot-0'); if(st) st.hidden=!turned;
    if(w&&!can&&!turned) w.hidden=true;
  }
  /* ---- A line, turned and mirrored ----
     A line has no box to turn: it is its two ends and the corners dragged
     into it (arrowMids), so a turn or a flip moves those points, about the
     middle of the box round them, and nothing else is stored. drawArrow
     never reads a.rot. The sums are in millimetres: a percent across and a
     percent down are different lengths on every page but a square one, and
     a line turned in percent would stretch. A curve's bow is perpendicular
     to the line, so it turns with it and changes side in a mirror; an
     elbow out sideways first is an elbow downwards first after a quarter
     turn. An end tied to an object stays on that object; its stored point
     is only the fallback. */
  function lineMapMm(a,fn){
    var pg=pageOf(),W=pg.mm[0]||1,H=pg.mm[1]||1;
    function f(x,y){
      var q=fn(x/100*W,y/100*H);
      return [q[0]/W*100,q[1]/H*100];
    }
    var p1=f(a.x1,a.y1),p2=f(a.x2,a.y2);
    a.x1=p1[0];a.y1=p1[1];a.x2=p2[0];a.y2=p2[1];
    if(Array.isArray(a.mid)) a.mid=a.mid.map(function(m){
      return f(m[0],m[1]);});
  }
  /* the middle of the box round a line's points, in millimetres */
  function lineMidMm(a){
    var pg=pageOf(),W=pg.mm[0]||1,H=pg.mm[1]||1;
    var pts=[[a.x1,a.y1],[a.x2,a.y2]].concat(arrowMids(a));
    var xs=pts.map(function(q){return q[0];}),
        ys=pts.map(function(q){return q[1];});
    return [(Math.min.apply(null,xs)+Math.max.apply(null,xs))/2/100*W,
            (Math.min.apply(null,ys)+Math.max.apply(null,ys))/2/100*H];
  }
  /* turned `deg` clockwise about its middle, or about `at` (page percent):
     what holds one of its ends */
  function turnLine(a,deg,at){
    deg=+deg||0; if(!deg) return;
    var c0=at?[pctMm(at.x,true),pctMm(at.y,false)]:lineMidMm(a);
    var t=deg*Math.PI/180,c=Math.cos(t),sn=Math.sin(t);
    lineMapMm(a,function(x,y){
      var dx=x-c0[0],dy=y-c0[1];
      return [c0[0]+dx*c-dy*sn,c0[1]+dx*sn+dy*c];
    });
    var q=Math.round(deg/90);
    if((a.bend==='h'||a.bend==='v')&&Math.abs(deg-q*90)<1e-6&&q%2)
      a.bend=(a.bend==='h')?'v':'h';
  }
  /* mirrored across the line x=`at` (horiz) or y=`at`, in page percent */
  function flipLine(a,horiz,at){
    function m(v){return 2*at-v;}
    if(horiz){a.x1=m(a.x1);a.x2=m(a.x2);}
    else {a.y1=m(a.y1);a.y2=m(a.y2);}
    if(Array.isArray(a.mid)) a.mid=a.mid.map(function(q){
      return horiz?[m(q[0]),q[1]]:[q[0],m(q[1])];});
    if(a.curve) a.curve=-a.curve;
  }
  /* the way it points, end 1 to end 2: degrees clockwise from pointing
     right, -180..180 -- the number Rotate's angle and the Angle field
     show for a line */
  function lineAngle(a){
    var pg=pageOf(),W=pg.mm[0]||1,H=pg.mm[1]||1;
    var dx=(a.x2-a.x1)/100*W,dy=(a.y2-a.y1)/100*H;
    if(!dx&&!dy) return 0;
    return Math.atan2(dy,dx)*180/Math.PI;
  }
  function setLineAngle(a,deg,at){
    var v=+deg; if(!isFinite(v)) return;
    var d=v-lineAngle(a);
    d=((d%360)+540)%360-180;
    if(Math.abs(d)>1e-9) turnLine(a,d,at);
  }
  /* end to end, in millimetres */
  function lineLength(a){
    var pg=pageOf(),W=pg.mm[0]||1,H=pg.mm[1]||1;
    var dx=(a.x2-a.x1)/100*W,dy=(a.y2-a.y1)/100*H;
    return Math.sqrt(dx*dx+dy*dy);
  }
  /* made `mm` long end to end, its start where it is (or its other end,
     `n` 2, when that is the one held): every point is scaled about it, so a
     bent line keeps its shape */
  function setLineLength(a,mm,n){
    var L=lineLength(a),v=+mm;
    if(!(L>0)||!(v>0)) return false;
    var k=v/L,pg=pageOf(),W=pg.mm[0]||1,H=pg.mm[1]||1;
    n=n||1;
    var x0=a['x'+n]/100*W,y0=a['y'+n]/100*H;
    lineMapMm(a,function(x,y){return [x0+(x-x0)*k,y0+(y-y0)*k];});
    return true;
  }
  /* ---- quarter turns and straighten ----------------------------------- */
  /* the captions of the figures among `ix` that are not selected with them:
     a figure turned stands taller or lower, and its caption keeps its place
     under (or over) it (25 capsFollow) */
  function capsHeld(layer,s,ix){
    return !layer?[]:ix.map(function(i){
      return capHold(layer,s,i,ix);}).filter(Boolean);
  }
  function turnSel(deg){
    var n=0,s=pres.slides[cur],an=(s&&s.annots)||[];
    var ix=selIdxs();
    if(ix.length&&ix.every(function(i){
      return an[i]&&an[i].k==='arrow'&&bothHeld(s,an[i]);})){
      toast(LINE_HELD);return;}
    var layer=stage.querySelector('.annot-layer');
    var caps=capsHeld(layer,s,ix);
    if(caps.length) histSettle();
    fmtApply(function(a){
      /* a line turns its points; one locked in place is not moved, nor one
         that stands on what it is joined to */
      if(a.k==='arrow'){
        if(pinned(a)||bothHeld(s,a)) return;
        lineSettle(s,a);
        var by=lineHold(s,a);
        n++;
        /* Straighten lays a line level or upright, whichever it is
           nearer: it has no angle of its own to take back to 0 */
        if(!deg){var g=lineAngle(a);turnLine(a,Math.round(g/90)*90-g,by);}
        else turnLine(a,deg,by);
        return;
      }
      n++;
      if(!deg){delete a.rot;return;}
      a.rot=(((+a.rot||0)+deg)%360+360)%360;
      if(!a.rot) delete a.rot;
    },caps.length>0);
    if(!n) return;
    if(caps.length){
      capsFollow(layer,s,caps);markDirty();paintSel(layer);}
    toast(!deg?'Straightened':(deg>0?'Turned right':'Turned left'));
  }
  /* ---- align / distribute --------------------------------------------
     Row and Grid RE-ARRANGE a selection into a formation. Aligning is the
     other thing, and the one poster work needs constantly: leave items
     where they are and make one edge agree. Everything is measured off
     the visual rect, so a letterboxed figure aligns by the plot you can
     see rather than by its padded frame. */
  /* Arrange lives in a menu that also holds single-item actions, so it is
     offered whenever anything is selected, which means these four can be
     reached with nothing they are able to move. Say so rather than
     appearing to be broken. */
  function needTwo(items,what){
    if(items.length>=2) return false;
    toast('Select at least two objects');
    return true;
  }
  /* ...and one that found nothing it may move */
  function noneToMove(){
    var ix=selIdxs(),an=pres.slides[cur].annots||[];
    toast(!ix.length?'Select something first'
      :ix.some(function(i){return lockedAll(an[i]);})
      ?'The object is locked. Unlock it from the right-click menu'
      :ix.every(function(i){return placedByJoins(i)&&!pinned(an[i]);})
      ?LINE_HELD
      :'The object is locked in place. Turn off Lock position on the Object tab');
  }
  /* The Arrange menu contains both one-object actions and multi-selection
     actions. Hide the latter until they can do something, so a single
     selected box does not open a wall of disabled-sounding choices. */
  /* One object lines up with the page. With one object selected the align
     rows align it to the page, or to the margins while the grid shows them
     (View > Grid draws them); with two or more, to each other. */
  var ALIGN_EDGES=['left','hcenter','right','top','vmiddle','bottom'];
  function alignFrame(items){
    if(items.length!==1) return selBBox(items);
    /* a logbook's page lines things up with its margins, as Word's does:
       its text column, not the paper's edge */
    var lbc=(typeof isLogbook==='function'&&isLogbook()&&typeof lbLive==='function'
      &&lbLive())?lbLive()._lb:null;
    if(lbc&&lbc.W&&lbc.H) return {l:lbc.bx/lbc.W*100,r:(lbc.bx+lbc.bw)/lbc.W*100,
      t:lbc.by/lbc.H*100,b:(lbc.by+lbc.bh)/lbc.H*100};
    /* a board has no page: the edges of what the window shows */
    if(typeof isStarboard==='function'&&isStarboard()
       &&typeof sbViewRect==='function'){
      var vr=sbViewRect();
      return {l:vr.x,r:vr.x+vr.w,t:vr.y,b:vr.y+vr.h};
    }
    var mg=guides.grid?marginPct():{x:0,y:0};
    return {l:mg.x,r:100-mg.x,t:mg.y,b:100-mg.y};
  }
  function arrangeMenuSync(){
    var menu=$('#fmt-align-menu'); if(!menu) return;
    var n=arrangeRectCount();
    $$('[data-al]',menu).forEach(function(b){
      var v=b.getAttribute('data-al')||'';
      var many=v==='o:row'||v==='o:grid'
        ||v.indexOf('d:')===0||v.indexOf('g:')===0;
      /* lining up and centring need one thing that can move */
      var one=v.indexOf('p:')===0||ALIGN_EDGES.indexOf(v)>=0;
      var three=v.indexOf('d:')===0;
      var hide=many&&(n<(three?3:2));
      /* front and back are buttons on the row, but not in a logbook, which
         gives that room to Align */
      if(v==='o:front'||v==='o:back')
        hide=n<1||!(typeof isLogbook==='function'&&isLogbook());
      if(one&&n<1) hide=true;
      if(b.hidden!==hide) b.hidden=hide;
    });
    /* Columns and Rows start at the square the grid would make, and keep
       what was typed while the count stays the same */
    var ag=$('#ar-grid',menu);
    if(ag){
      if(ag.hidden!==(n<2)) ag.hidden=n<2;
      if(n>=2&&ag._n!==n){
        ag._n=n;
        var c0=Math.ceil(Math.sqrt(n));
        $('#ar-cols').value=c0;$('#ar-rows').value=Math.ceil(n/c0);
      }
    }
    /* a heading says what its rows line up with, and stands down with
       them */
    var ah=$('#ar-h-align',menu);
    if(ah){
      var say=n===1?'Align to the '+alignTo():'Align';
      if(ah.textContent!==say) ah.textContent=say;
    }
    $$('.hd-lab',menu).forEach(function(h){
      var any=false;
      for(var k=h.nextElementSibling;k&&!k.classList.contains('hd-lab');
          k=k.nextElementSibling) if(!k.hidden) any=true;
      if(h.hidden!==!any) h.hidden=!any;
    });
    alignRowSync(n);
  }
  /* The Align group on the row offers the same options as the menu: the
     six alignments from one object (aligned to the page, or to the margins
     while the grid shows them) and the two equal-gap options from three.
     Its name and tooltips say which applies. */
  var ALIGN_SAY={left:'left edges',top:'top edges',right:'right edges',
    bottom:'bottom edges',hcenter:'centres, one above another',
    vmiddle:'middles, side by side'};
  var ALIGN_ONE={left:'Move to the left edge of the ',
    top:'Move to the top edge of the ',
    right:'Move to the right edge of the ',
    bottom:'Move to the bottom edge of the ',
    hcenter:'Centre left to right on the ',
    vmiddle:'Centre top to bottom on the '};
  /* what one thing lines up with: the margins, the page, or on a board
     (which has no page) the screen (alignFrame) */
  function alignTo(){
    if(typeof isStarboard==='function'&&isStarboard()) return 'screen';
    return (guides.grid||(typeof isLogbook==='function'&&isLogbook()))
      ?'margins':'page';
  }
  function alignRowSync(n){
    var lab=$('#al-lab'); if(!lab) return;
    var to=alignTo();
    $$('.al-sm[data-al-do]').forEach(function(b){
      var v=b.getAttribute('data-al-do'),gaps=v.indexOf('d:')===0;
      var hide=n<(gaps?3:1);
      if(b.hidden!==hide) b.hidden=hide;
      if(gaps||hide) return;
      var key=b.getAttribute('aria-keyshortcuts')||'';
      var t=(n===1?ALIGN_ONE[v]+to:'Line up the '+ALIGN_SAY[v])
        +(key?' ('+key+')':'');
      if(b.title!==t) b.title=t;
    });
    var say=n===1?'Align to the '+to:'Align';
    if(lab.textContent!==say) lab.textContent=say;
  }
  /* one door for the row's buttons and their keys: the menu's verbs */
  function alignDo(v){
    if(v.indexOf('d:')===0) distributeSel(v.slice(2));
    else alignSel(v);
  }
  /* Alt+Shift and the edge's first letter; H and V for the gaps */
  var ALIGN_KEYS={KeyL:'left',KeyC:'hcenter',KeyR:'right',KeyT:'top',
    KeyM:'vmiddle',KeyB:'bottom',KeyH:'d:h',KeyV:'d:v'};
  function alignSel(edge){
    /* a logbook's pictures in line align by their lines (57o) */
    if(typeof lbObjAlignSel==='function'&&lbObjAlignSel(edge)) return;
    var items=arrangeRects();
    if(!items.length){noneToMove();return;}
    var bb=alignFrame(items);
    items.forEach(function(x){
      if(edge==='left') placeAt(x,bb.l,x.r.t);
      else if(edge==='right') placeAt(x,bb.r-x.w,x.r.t);
      else if(edge==='hcenter') placeAt(x,(bb.l+bb.r)/2-x.w/2,x.r.t);
      else if(edge==='top') placeAt(x,x.r.l,bb.t);
      else if(edge==='bottom') placeAt(x,x.r.l,bb.b-x.h);
      else if(edge==='vmiddle') placeAt(x,x.r.l,(bb.t+bb.b)/2-x.h/2);
    });
    rerenderSel();
  }
  /* equal gaps, not equal centres: with items of different sizes, even
     centres still look wrong — it is the whitespace between them the eye
     measures. The outermost two stay put and define the span. */
  function distributeSel(axis){
    var items=arrangeRects();
    if(items.length<3){
      toast('Select at least three objects to space them out evenly');
      return;
    }
    var horiz=(axis==='h');
    items.sort(function(p,q){
      return horiz?(p.r.l-q.r.l):(p.r.t-q.r.t);});
    var bb=selBBox(items),sum=0;
    items.forEach(function(x){sum+=horiz?x.w:x.h;});
    var span=horiz?(bb.r-bb.l):(bb.b-bb.t);
    var gap=(span-sum)/(items.length-1);
    var at=horiz?bb.l:bb.t;
    items.forEach(function(x){
      if(horiz) placeAt(x,at,x.r.t); else placeAt(x,x.r.l,at);
      at+=(horiz?x.w:x.h)+gap;
    });
    rerenderSel();
  }
  /* ---- Match another slide ----
     Makes one slide sit like another: the heading in the same place, the
     figure the same size, the caption the same style.
     Items are paired by kind, in reading order: the first heading takes the
     box and look of the other slide's first heading, the first figure
     takes the first figure's, and so on. Content is never moved between
     slides. Nothing is added or deleted; only geometry and styling
     travel. */
  function matchKey(a){
    /* what counts as "the same kind of thing". A text box's role is its
       named style when it has one, so a Heading 1 matches a Heading 1 and
       not just any old text. */
    if(!a) return '';
    if(isShapeText(a)) return 'rect';   /* a shape with words in it */
    if(a.k==='text') return 'text:'+(a.style||'body');
    if(a.k==='cell'){
      /* a placed figure and a placed table are not interchangeable */
      return 'cell:'+(a.part||'auto');
    }
    return a.k;
  }
  /* ---- What counts as "one of these" ----
     matchKey pairs items between two slides. typeKeyOf answers the wider
     question "which objects are of this type", for "apply to all objects
     of this type". They differ in two places, so this is a separate
     function.

     A placed frame is keyed by the part it actually shows (partOf), not by
     the raw a.part, so a figure left on 'auto' and one set to 'figure'
     land in the same bucket. Match slide keeps the raw value because it
     pairs rather than counts.

     An unstyled text box is grouped by its size rather than falling into
     Body. matchKey's 'body' default would push one hand-formatted
     heading's look onto every caption in the deck.
     Sizes are quantised in log space at about 6%, the same bands the
     standardise check uses: sizes within 6% are meant to be one size, and
     sizes 12% apart are a deliberate step. */
  function textBand(a){
    return Math.round(Math.log((a&&a.size)||2.6)/Math.log(1.06));
  }
  function typeKeyOf(a){
    if(!a) return '';
    if(isShapeText(a)) return 'rect';   /* a shape with words in it */
    if(a.k==='text')
      return a.style?('text:'+a.style):('text:~'+textBand(a));
    if(a.k==='cell') return 'cell:'+partOf(a);
    return matchKey(a);
  }
  var TYPE_LABELS={
    'cell:figure':['figure','figures'],
    'cell:output':['output frame','output frames'],
    'cell:code':['code frame','code frames'],
    'cell:body':['placed note','placed notes'],
    table:['table','tables'],rect:['shape','shapes'],
    arrow:['arrow','arrows'],draw:['drawing','drawings'],
    image:['picture','pictures']
  };
  /* the words the dialog puts on its chip. A styled text box is named by
     its STYLE, read live out of the registry, so a type you invented
     yourself gets a correct chip for free and can never disagree with
     what the Styles list calls the same thing. */
  function typeLabel(key,plural,src){
    if(key&&key.indexOf('text:~')===0){
      /* an unstyled box has no name, so it is named by what it is: its
         size, in the same pt the Styles menu prints. Read off the source
         item when there is one — reconstructing it from the quantised
         band would print a number a point or two off the box in front of
         you, which is worse than useless on a label. */
      var pt=src&&src.size
        ?Math.round(sizePt(src.size))
        :Math.round(sizePt(Math.pow(1.06,+key.slice(6))));
      return 'text box'+(plural?'es':'')+' at about '+pt+' pt';
    }
    if(key&&key.indexOf('text:')===0){
      var d=styleDef(key.slice(5));
      if(d) return d.label+(plural?' boxes':' box');
    }
    var p=TYPE_LABELS[key];
    if(p) return plural?p[1]:p[0];
    return plural?'objects':'object';
  }
  /* does this key name a STYLE, as against a size band or another kind?
     Only a styled bucket can drift away from a style definition, so only
     it needs the Re-apply warning. */
  function isStyleKey(key){
    return !!(key&&key.indexOf('text:')===0&&key.indexOf('text:~')!==0);
  }
  /* how many items would change over the slides in scope. The source item
     is not counted, because applying a look to itself changes nothing. */
  function typeCount(key,idxs,src){
    var n=0;
    (idxs||[]).forEach(function(i){
      var sl=(pres.slides||[])[i]; if(!sl) return;
      (sl.annots||[]).forEach(function(a){
        if(a&&a!==src&&!a.hide&&!lockedAll(a)&&typeKeyOf(a)===key) n++;
      });
    });
    return n;
  }
  /* every distinct type present over these slides: named styles in the
     deck's style order first, then unnamed size bands biggest first, then
     everything else.

     This lets the user choose the type. An unstyled box is grouped by its
     size, so once one heading is made bigger it is alone in its band and
     "apply to all of this type" would have nothing to apply to. */
  function deckTypeKeys(idxs,src){
    var seen={},list=[];
    (idxs||[]).forEach(function(i){
      var sl=(pres.slides||[])[i]; if(!sl) return;
      (sl.annots||[]).forEach(function(a){
        if(!a||a.hide||(lockedAll(a)&&a!==src)) return;
        var k=typeKeyOf(a);
        if(!seen[k]){seen[k]={key:k,n:0,sample:a};list.push(seen[k]);}
        if(a!==src) seen[k].n++;
      });
    });
    var ord=styleOrder();
    function rank(e){
      if(e.key.indexOf('text:~')===0)
        return 1000-(e.sample.size||2.6);       /* biggest type first */
      if(e.key.indexOf('text:')===0){
        var at=ord.indexOf(e.key.slice(5));
        return at<0?900:at;
      }
      return 2000;
    }
    list.sort(function(x,y){return rank(x)-rank(y);});
    return list;
  }
  /* ---- Selecting by what things are ----
     "Select all caption text boxes", "select everything using this font,
     size or colour".

     A criterion is one named question about an object, answered from a
     reference object: key 'font', value 'georgia'. It is kept as a value
     rather than a closure so that find and replace can run the same
     question over every slide while the selection runs it over one.

     `type` reuses typeKeyOf / typeLabel, which already name the kind of an
     object in the deck's own vocabulary, including user-defined styles
     read from the registry. Every other row is an appearance: one field,
     read raw, with the default folded in so two untouched boxes count as
     the same. */
  var SELECT_CRIT=[
    /* key,   read(a) -> value, or null when the question does not apply
                to this kind of object
              say(v,a) -> the whole menu row, minus its count */
    ['type',function(a){return typeKeyOf(a)||null;},
      function(v,a){return 'Every '+typeLabel(v,false,a);}],
    ['font',function(a){return a.k==='text'?(a.font||''):null;},
      function(v){return 'Everything in '+fontLabel(v);}],
    ['size',function(a){
        return (a.k==='text'||a.k==='table')?(a.size||2.6):null;},
      function(v){return 'Everything at '+Math.round(sizePt(v))+' pt';}],
    ['color',function(a){
        return (a.k==='text'||a.k==='arrow'||a.k==='rect'||a.k==='draw')
          ?(a.color||''):null;},
      function(){return 'Everything in this colour';}],
    ['fillc',function(a){return isShp(a)?(a.fillc||''):null;},
      function(){return 'Every shape with this fill';}],
    ['sw',function(a){
        return (a.k==='arrow'||isShp(a)||a.k==='draw')
          ?(isShapeText(a)?swOf(a):(a.sw||SW_DEFAULT)):null;},
      function(){return 'Every stroke at this thickness';}]
  ];
  /* does an object answer every criterion in the set? The set is an
     and, and an empty set matches nothing — "change everything" is a
     thing you should have to say another way. */
  function critsMatch(a,crit){
    if(!a||!crit||!crit.length) return false;
    for(var i=0;i<crit.length;i++)
      if(critRead(crit[i].key,a)!==crit[i].val) return false;
    return true;
  }
  function critRead(key,a){
    if(!a) return null;
    for(var i=0;i<SELECT_CRIT.length;i++)
      if(SELECT_CRIT[i][0]===key) return SELECT_CRIT[i][1](a);
    return null;
  }
  /* every index on one slide that answers a criterion the same way.

     Hidden items are out: they are not on the page you are looking at.
     Fully locked ones are out too — the same rule the marquee follows
     (T3), and the count in the menu is taken from this same function, so
     "Every Caption (4)" always selects exactly four. Position-locked
     items are ordinary here, as they are everywhere else. */
  function annotsBy(sl,key,val){
    var out=[];
    (sl&&sl.annots||[]).forEach(function(a,i){
      if(!a||a.hide||lockedAll(a)) return;
      if(critRead(key,a)===val) out.push(i);
    });
    return out;
  }
  /* the rows worth offering for the current selection: every criterion
     the reference object can answer, that more than one object on this
     slide answers the same way. A row that would select the one thing
     you already have selected is a row that does nothing. */
  function selectByRows(){
    var s2=pres.slides[cur];
    var idxs=selIdxs();
    var ref=s2&&(s2.annots||[])[idxs[idxs.length-1]];
    if(!ref) return [];
    var out=[];
    SELECT_CRIT.forEach(function(c){
      var v=c[1](ref);
      if(v==null) return;
      var hit=annotsBy(s2,c[0],v);
      if(hit.length<2) return;
      out.push({key:c[0],val:v,n:hit.length,idxs:hit,
        label:c[2](v,ref)});
    });
    return out;
  }
  function selectBy(key,val){
    var s2=pres.slides[cur]; if(!s2) return;
    var hit=annotsBy(s2,key,val);
    if(!hit.length) return;
    selectMany(stage.querySelector('.annot-layer'),hit);
    toast(hit.length+' selected');
  }
  /* the standalone menu, for the Arrange row. The canvas menu lists the
     same rows inline instead — it is already a menu, and burying them one
     level deeper there would cost a click for nothing. */
  function openSelectByMenu(anchor,ev){
    var l=cmList('selby-menu'),rows=selectByRows();
    if(!rows.length)
      l.row('Nothing else here is like this object').disabled=true;
    rows.forEach(function(r){
      l.row(r.label,function(){selectBy(r.key,r.val);},null,'',
        String(r.n));});
    if(ev) l.open(ev);
    else overlayMount(anchor,l.m);        /* on the overlay stack */
  }
  /* the geometry and look that travel; content never does.

     A line is not an x/y/w/h box. It is stored as its two endpoints
     (x1,y1,x2,y2) plus any corners dragged into it, so those, the corner
     route, the curve and the heads are all listed.
     Not listed on purpose: `c1`/`c2` (which item each end is tied to; they
     name items on the other slide, and arrowEnds places an attached end
     from the tie); `pts` (a freehand stroke's points are its content);
     `shape` and `crop` (what a thing is, not how it is laid out); and
     `anim`, which is behaviour rather than layout.
     `anch`, the corner an object is pinned to, goes with x and y, which
     are measured from it, and goes before them. */
  var MATCH_PROPS=['anch','x','y','w','h','rot','size','b','i','u','strike',
    'align','font','color','bg','bgc','bgop','txop','op','blend','style','sw','fill','fillc','fp',
    'grad','ts','txcol','bgcol','arc','list','thead','grid','cols',
    'lh','pspace','paft','ind',
    /* a text box's border, a shadow, a picture's corrections */
    'bdc','bw','bds','shadow','pfx',
    /* text effects */
    'chs','tol','tsh','tgl',
    /* lines and arrows */
    'x1','y1','x2','y2','mid','curve','bend','head','tail','nohead',
    'hsz','dash'];
  /* The copy rule, in one place. An undefined property on the model
     deletes it on the target, except `style`. A named style is a name the
     target chose, not a look: stripping it while keeping the baked-on look
     leaves a box that reads as a heading but is no longer one, which the
     outline, "apply to all headings" and the standardiser cannot see. So a
     model with no style name leaves the target's alone. Three loops share
     this. */
  function matchProp(from,to,p){
    /* one of the two alone, measured from another corner: the place it has
       on the page */
    if((p==='x'||p==='y')&&(from.anch||'')!==(to.anch||'')){
      var fp=anchorPos(from,from.w,from.h),tp=anchorPos(to,to.w,to.h);
      anchorSet(to,p==='x'?fp.x:tp.x,p==='y'?fp.y:tp.y,to.w,to.h);
      return;
    }
    /* a shape with words keeps its height as its fit line */
    if(p==='h'&&isShapeText(to)){
      var sh=from&&(from.fh>0&&from.k==='text'?from.fh:from.h);
      if(sh>0) to.fh=Math.round(sh*100)/100;
      return;
    }
    /* Bullets and numbering belong to the paragraphs. A box is a list when
       every paragraph with words carries a marker (boxListKind). The
       target's paragraphs take the source's kind, each keeping its own
       level, or lose theirs. a.list is only an older deck's form, read by
       parasFrom. */
    if(p==='list'&&from&&to&&from.k==='text'&&to.k==='text'&&!to.md){
      var base='';
      if(boxListKind(from)) parasOf(from,0).some(function(q){
        if(q.list){base=q.list;return true;}
        return false;});
      parasEdit(to,function(q){
        if(!base) paraListSet(q,'');
        else if(q.list!==base){q.list=base;
          if(!listIsOrdered(base)) q.start=0;}
      });
      return;
    }
    if(from[p]===undefined){
      if(p!=='style') delete to[p];
      return;
    }
    to[p]=(typeof from[p]==='object'&&from[p])?deep(from[p]):from[p];
  }
  /* ---- Which properties travel ----
     Every row starts ticked, and the list is the vocabulary the dialog
     speaks in.

     A row is a user-facing idea, not a model field: "Bold, italic,
     underline" is one row and three fields. `kinds` says which objects a
     row applies to. Rows that do not fit the selected item are greyed and
     explained rather than hidden, so the list does not reshuffle when the
     selection changes.

     Every field named here must also appear in MATCH_PROPS, the list the
     copy loop walks. A field missing there is a checkbox that does
     nothing. */
  var APPLY_PROPS=[
    /* key      label                        group        kinds                              fields */
    ['size',   'Text size',                 'Type',      'text table',                      ['size']],
    ['font',   'Typeface',                  'Type',      'text',                            ['font']],
    ['emph',   'Bold, italic, underline',   'Type',      'text',                            ['b','i','u','strike']],
    ['style',  'Named style',               'Type',      'text',                            ['style']],
    ['tbl',    'Table rules and header row','Type',      'table',                           ['thead','grid','cols']],
    ['lh',     'Line spacing',              'Spacing',   'text table',                      ['lh']],
    ['pspace', 'Space between paragraphs',  'Spacing',   'text table',                      ['pspace','paft']],
    ['ind',    'Indentation',               'Spacing',   'text',                            ['ind']],
    ['align',  'Alignment',                 'Spacing',   'text',                            ['align']],
    ['list',   'Bullets and numbering',     'Spacing',   'text',                            ['list']],
    ['arc',    'Curve',                     'Spacing',   'text',                            ['arc']],
    ['w',      'Width',                     'Size',      'text cell rect image table draw', ['w']],
    /* Height is not a text property. A text box auto-heights: the renderer
       reads a.w and never a.h for one, and sameSize excludes text from
       height. A ticked Height on a heading would do nothing. */
    ['h',      'Height',                    'Size',      'cell rect image table draw',      ['h']],
    ['rot',    'Rotation',                  'Size',      '*',                               ['rot']],
    ['ts',     'Content zoom',              'Size',      'cell',                            ['ts']],
    ['x',      'Left / right position',     'Position',  'text cell rect image table draw', ['x']],
    ['y',      'Up / down position',        'Position',  'text cell rect image table draw', ['y']],
    /* an arrow is its two ends, not a box: the same row of the picker, a
       completely different set of fields — the bug where Match slide
       reported an arrow moved and left it exactly where it was */
    ['ends',   'Where the line runs',       'Position',  'arrow',                           ['x1','y1','x2','y2','mid','curve','bend']],
    ['color',  'Text colour',               'Colour',    'text arrow rect',                 ['color']],
    ['txcol',  'Note text colour',          'Colour',    'cell',                            ['txcol']],
    ['tfx',    'Text effects',              'Type',      'text',                            ['chs','tol','tsh','tgl']],
    ['stroke', 'Line style and thickness',  'Colour',    'arrow rect draw table',           ['sw','style','dash','head','tail','nohead','hsz']],
    ['fill',   'Shape fill',                'Background','rect',                            ['fill','fillc','grad','fp']],
    ['bg',     'Box background',            'Background','text table',                      ['bg','bgc','fp']],
    ['bdc',    'Box border',                'Background','text',                            ['bdc','bw','bds']],
    ['bgcol',  'Note background',           'Background','cell',                            ['bgcol']],
    ['op',     'Opacity',                   'Background','*',                               ['op']]
  ];
  var APPLY_GROUPS=['Type','Spacing','Size','Position','Colour','Background'];
  /* everything ticked except "Named style". Ticking that one re-tags the
     target boxes, which is a bigger claim than "make these look alike" —
     it changes what they are, and the next Re-apply would then move them.
     Everything the user actually listed is on by default. */
  function applyPickAll(){
    var o={};
    APPLY_PROPS.forEach(function(r){if(r[0]!=='style') o[r[0]]=1;});
    return o;
  }
  /* Starts with the look alone. Size and position on by default would move
     every caption onto the one copied from; a look is how a thing looks,
     not where it is. All ticks everything. */
  function applyPickLook(){
    var o=applyPickAll();
    APPLY_PROPS.forEach(function(r){
      if(r[2]==='Size'||r[2]==='Position') delete o[r[0]];});
    return o;
  }
  /* SESSION-LOCAL, deliberately. This is a preference about the tool, not
     a property of the deck: sending someone a presentation must not send
     them my checkbox state, and everything on `pres` has to be argued
     into normPres and then into or out of the undo snapshot. Ticking a
     box is not an edit and must never become an undo step — but it must
     survive until the tab closes, because the complaint this answers is
     repetition, and re-ticking six boxes every time is that same tax in a
     new coat. deckZoom is session-local for the same reason. */
  var applyPick=applyPickLook();
  function applyRowFits(row,kind){
    /* ('text rect' is a shape with words in it) */
    return row[3]==='*'||kind.split(' ').some(function(k){
      return row[3].split(' ').indexOf(k)>=0;});
  }
  /* the object handed to the action: keyed by model field, not by row, so
     the copy loop is the one matchSlide already uses with one guard
     added. Narrowed to what this kind can carry, so a ticked row that
     does not apply cannot smuggle a field through. */
  function applyFieldsFor(pick,kind){
    var out={};
    APPLY_PROPS.forEach(function(r){
      if(!pick[r[0]]||!applyRowFits(r,kind)) return;
      r[4].forEach(function(f){out[f]=1;});
    });
    if(out.x&&out.y) out.anch=1;
    /* a shape with words: Line style is its outline's, and its `style` is
       the name of a text style, which has a row of its own */
    if(kind==='text rect'){
      if(!pick.style) delete out.style;
      if(pick.stroke) ['bdc','bw','bds'].forEach(function(f){out[f]=1;});
    }
    return out;
  }
  /* ---- Which slides ----
     The default is all slides; slides and sections can be unticked. This is
     an exclusion set: a slide absent from scopeOff is in scope, so a deck
     whose picker was never touched needs no state.

     It is keyed on the slide object, not its index. pres.slides is spliced
     by move, delete, duplicate and the strip's drop handler, and
     histRestore replaces the array wholesale, so an index would re-point at
     whatever slid into the slot. Object identity survives all of those,
     and a WeakMap empties itself on undo and when the deck changes. */
  var scopeOff=new WeakMap();
  function scopeHas(s){return !!s&&!scopeOff.has(s)&&!slideReadOnly(s);}
  function scopeSet(s,on){
    if(!s) return;
    if(on) scopeOff['delete'](s); else scopeOff.set(s,1);
  }
  function scopeAll(){
    (pres.slides||[]).forEach(function(s){scopeOff['delete'](s);});
  }
  /* Always an array, never null. A bug that produced null would have to
     mean "the whole deck", which is the most destructive reading
     available — so the interface simply has no way to say it. */
  function scopeIdxs(){
    var out=[];
    (pres.slides||[]).forEach(function(s,i){if(scopeHas(s)) out.push(i);});
    return out;
  }
  function scopeNoun(n){
    return n===1?'slide':'slides';
  }
  function scopeWords(){
    var all=slidesOwn().length,idxs=scopeIdxs(),n=idxs.length;
    if(!n) return 'No '+scopeNoun(0)+' chosen';
    if(n===all) return 'All '+all+' '+scopeNoun(all);
    if(n===1&&idxs[0]===cur) return 'This '+scopeNoun(1)+' only';
    return n+' of '+all+' '+scopeNoun(all);
  }
  /* ---- The action -----------------------------------------------------
     One source item, one type key, one property set, one list of slides.
     The loop walks MATCH_PROPS rather than the caller's own keys so that
     undefined-means-delete and the deep copy of a.grad / a.cols are
     handled in exactly one place, the same place Match slide handles
     them.
     One markDirty() and one refresh() at the end, never per item: a sweep
     over forty slides has to be a single undo step, and markDirty only
     repaints the current slide's thumbnail, so the other thirty-nine need
     the refresh to catch up. */
  function applyToType(key,src,want,idxs){
    var n=0;
    (idxs||[]).forEach(function(i){
      var sl=(pres.slides||[])[i]; if(!sl) return;
      (sl.annots||[]).forEach(function(a){
        if(!a||a===src||lockedAll(a)||typeKeyOf(a)!==key) return;
        var as=shpAs(src,a),w2=shpWant(a,want,src);   /* a shape with words in it */
        var still=pinned(a);   /* its place is what the lock holds */
        MATCH_PROPS.forEach(function(p){
          if(w2[p]&&!(still&&MATCH_GEOM[p])) matchProp(as,a,p);
        });
        n++;
      });
    });
    markDirty();refresh();
    return n;
  }
  /* ---- What an unstyled text box is for ----
     matchKey keys text by its named style, which is useless on decks that
     never used one: every box came back 'text:body', so a heading and a
     caption were paired by position alone and a heading could land where a
     caption belonged.

     inferRoles reads the role a box plays instead, from its rank within
     its own slide rather than its absolute size. The biggest text is the
     heading, the next the body, the next the caption. Rank holds for decks
     formatted by hand that disagree about how big a heading is.

     Sizes within ROLE_TOL of each other share a rank, so two paragraphs of
     the same size stay in one bucket and pair in reading order. */
  var ROLE_TOL=1.06;
  function inferRoles(sl){
    var list=[],out={};
    ((sl&&sl.annots)||[]).forEach(function(a,i){
      if(a&&a.k==='text'&&!a.hide&&!isShapeText(a)   /* a shape with words in it */
        &&!(a.style&&STYLE_DEFAULTS[a.style]))
        list.push({i:i,size:(a.size||2.6)});
    });
    if(!list.length) return out;
    list.sort(function(x,y){return y.size-x.size;});
    var rank=0,prev=null;
    list.forEach(function(e){
      if(prev!==null&&prev/e.size>ROLE_TOL) rank++;
      prev=e.size;
      out[e.i]=rank;
    });
    return out;
  }
  /* the bucket key one slide's items pair on. A box wearing a real style
     keeps it — a name you chose beats a rank we inferred — and everything
     that is not text is unchanged. */
  function slideRoleKey(sl){
    var roles=inferRoles(sl);
    return function(a,i){
      if(a&&a.k==='text'&&!a.style&&roles[i]!=null)
        return 'text:~'+roles[i];
      return matchKey(a);
    };
  }
  /* A linked presentation's slide is read only in the talk unless its
     edits are enabled here. Writing into it would mark the part "changed
     here", stop its updates, and the next Update would discard the
     work. (`d`: the presentation it is in, where that is not the open
     one.) */
  function slideReadOnly(sl,d){
    if(d&&d!==pres){
      var l=sl&&sl.lk&&sl.sec===sl.lk&&((d.sections||{})[sl.lk]||{}).link;
      return !!(l&&l.deck&&!l.edit);
    }
    var pid=(typeof partOfSlide==='function')?partOfSlide(sl):'';
    return !!(pid&&!(typeof partEditable==='function'&&partEditable(pid)));
  }
  /* the slides a command for the whole presentation writes on: every one
     but those */
  function slidesOwn(){
    return (pres.slides||[]).filter(function(s){
      return s&&!slideReadOnly(s);});
  }
  var MATCH_GEOM={anch:1,x:1,y:1,w:1,h:1,rot:1,x1:1,y1:1,x2:1,y2:1};
  function matchSlide(fromIdx,toIdx){
    var src=pres.slides[fromIdx],dst=pres.slides[toIdx];
    if(!src||!dst) return null;
    if(slideReadOnly(dst)){
      toast('Slide '+(typeof slideNo==='function'?slideNo(toIdx):toIdx+1)
        +' is read only. Right-click its tab to allow edits');
      return null;
    }
    /* buckets by kind, in reading order down the page then across */
    function bucket(sl){
      var m={},keyOf=slideRoleKey(sl);
      (sl.annots||[]).map(function(a,i){
        return {a:a,i:i,at:a&&anchorPos(a,a.w,a.h)};})
        .filter(function(p2){return p2.a&&!p2.a.hide;})
        .sort(function(p2,q2){
          var dy=p2.at.y-q2.at.y;
          return Math.abs(dy)>4?dy:(p2.at.x-q2.at.x);})
        .forEach(function(p2){
          var k=keyOf(p2.a,p2.i);
          (m[k]=m[k]||[]).push(p2);});
      return m;
    }
    var sb=bucket(src),db=bucket(dst);
    var moved=0,missing=[];
    Object.keys(db).forEach(function(k){
      var from=sb[k]||[],to=db[k];
      if(!from.length){missing.push(k);return;}
      to.forEach(function(p2,n){
        /* run out of models? reuse the last one, so three bullets on this
           slide all take the styling of the one bullet on that one */
        var m=from[Math.min(n,from.length-1)].a;
        /* a locked object keeps what its lock holds: everything, or (a
           position lock) its place, size and rotation */
        var lk=lockMode(p2.a);
        if(lk==='all') return;
        var mas=shpAs(m,p2.a);   /* a shape with words in it */
        MATCH_PROPS.forEach(function(prop){
          if(lk==='pos'&&MATCH_GEOM[prop]) return;
          matchProp(mas,p2.a,prop);});
        moved++;
      });
    });
    return {moved:moved,missing:missing,
      spare:Object.keys(sb).filter(function(k){return !db[k];})};
  }
  /* ---- Arrange this slide ----
     The twin of the arrangement library: it needs no saved layout, because
     it reads the slide and works one out. A slide that stands in rows and
     columns keeps them, and only its gaps change (35a-spacing.js). One with
     things on top of each other is put in order here, and keeps its sense:
     what is over, under or beside something else stays so. Objects are
     treated in these ways.

       Stays   a band across the page with what is on it, the background,
               a heading at the top, a footer, what is locked. The rest is
               laid out in the room these leave.
       Major   figures, images, tables, flip books, and any shape big
               enough to be scenery. These are placed. What belongs
               together (thingsJoined) is placed as one and keeps its
               shape.
       TEXT    placed by its role: the heading by its style or its size, a
               caption by its style or as the smallest under a figure.
       Minor   a circle round part of a plot, a tick, words on a figure or
               a box. These are not placed. Each is recorded as a fraction
               of whatever it sits on and put back on top of it afterwards,
               so it still marks the same point of the same plot. Words on
               end beside a figure (an axis label) stay beside it.

     A free end of an arrow that points into a figure is kept by fraction
     too, one end at a time. An end that is tied stays tied. */
  var ARRANGE_PRESETS=[
    ['tight','Tight',{gap:1.6,big:7,textShare:0.30}],
    ['normal','Normal',{gap:3.0,big:9,textShare:0.34}],
    ['airy','Airy',{gap:5.0,big:12,textShare:0.38}]
  ];
  function arrangeOpts(id){
    var o=ARRANGE_PRESETS[1][2];
    ARRANGE_PRESETS.forEach(function(p){if(p[0]===id) o=p[2];});
    return o;
  }
  function rectOf(a){
    if(!a) return null;
    if(a.k==='arrow')
      return {l:Math.min(a.x1,a.x2),r:Math.max(a.x1,a.x2),
              t:Math.min(a.y1,a.y2),b:Math.max(a.y1,a.y2)};
    if(a.w==null||a.h==null) return null;
    return {l:a.x,r:a.x+a.w,t:a.y,b:a.y+a.h};
  }
  function rectArea(r){
    return r?Math.max(0,r.r-r.l)*Math.max(0,r.b-r.t):0;
  }
  function overlapArea(p,q){
    if(!p||!q) return 0;
    var w=Math.min(p.r,q.r)-Math.max(p.l,q.l);
    var h=Math.min(p.b,q.b)-Math.max(p.t,q.t);
    return (w>0&&h>0)?w*h:0;
  }
  /* is this item scenery or a mark? Size is the signal the user named,
     and it is configurable per preset because "big" on an A0 poster and
     "big" on a 16:9 slide are not the same number of percent. */
  function isMajorKind(a){
    return a&&(a.k==='cell'||a.k==='image'||a.k==='flip'||a.k==='table');
  }
  /* PURE: many things in columns, as a poster reads: down one, then the
     next. `items` in reading order: {i, h: its height at the column's
     width, fig: it can be made smaller, tie: it stays with the next one
     (a heading)}. Gives {i, c: its column, y, h}. Figures shrink, never
     below a third, when all of it is taller than the page has room for. */
  function columnFlow(items,cols,room,gap){
    var got=[],k=1,g=gap;
    /* figures smaller first, then the gaps closer, until it all fits */
    while(true){
      got=columnTry(items,cols,k,g);
      if(columnFoot(got)<=room+0.01) break;
      if(k>0.34) k=Math.max(0.34,k*0.93);
      else if(g>gap*0.35) g*=0.85;
      else break;
    }
    return got;
  }
  function columnFoot(got){
    return got.reduce(function(n,q){return Math.max(n,q.y+q.h);},0);
  }
  function columnTry(items,cols,k,gap){
    var runs=[],hold=[];
    items.forEach(function(q){
      /* (a heading stands close over what it heads) */
      hold.push({i:q.i,h:q.fig?q.h*k:q.h,g:q.tie?gap*0.4:gap});
      if(!q.tie){runs.push(hold);hold=[];}
    });
    if(hold.length) runs.push(hold);
    function tall(run){
      return run.reduce(function(n,q){return n+q.h+q.g;},0);}
    function fill(limit){
      var out=[],c=0,y=0,over=false;
      runs.forEach(function(run){
        if(y>0&&y+tall(run)-gap>limit+0.01){
          if(c<cols-1){c++;y=0;} else over=true;
        }
        run.forEach(function(q){out.push({i:q.i,c:c,y:y,h:q.h});y+=q.h+q.g;});
      });
      return {out:out,over:over};
    }
    /* the shortest columns that hold it all, so they end nearly level */
    var all=runs.reduce(function(n,run){return n+tall(run);},0);
    var got=null;
    for(var lim=all/cols;lim<=all+1;lim+=Math.max(0.5,all/200)){
      got=fill(lim);
      if(!got.over) break;
    }
    return got?got.out:[];
  }
  /* words that stand on end, as an axis label does */
  function onEnd(a){
    return Math.abs(Math.sin(turnOf(a)*Math.PI/180))>0.7;
  }
  /* is (nearly) all of `p` on `q`? */
  function liesOn(p,q){return overlapArea(p,q)>rectArea(p)*0.95;}
  /* What goes as one when a slide is arranged: a group, things joined by an
     arrow, a figure on its panel and the caption of a figure that is in one
     of these. `free` are the indexes that may move, `majors` those of them
     that are placed, `rects` where each is seen. Lists of two or more. */
  function thingsJoined(annots,free,majors,rects){
    var up={},byGrp={},lots={};
    function top(i){while(up[i]!=null) i=up[i];return i;}
    function join(i,j){
      i=top(i);j=top(j);
      if(i!==j) up[Math.max(i,j)]=Math.min(i,j);}
    free.forEach(function(i){
      var a=annots[i];
      if(a.grp){
        if(byGrp[a.grp]!=null) join(byGrp[a.grp],i); else byGrp[a.grp]=i;}
      if(a.k!=='arrow'||!a.c1||!a.c2) return;
      var ends=[a.c1.i,a.c2.i].filter(function(j){return free.indexOf(j)>=0;});
      if(ends.length===2){join(i,ends[0]);join(i,ends[1]);}
    });
    majors.forEach(function(j){
      majors.forEach(function(h){
        /* (on it, or framed by a shape drawn over it) */
        if(j!==h&&liesOn(rects[j],rects[h])&&(j>h||annots[h].k==='rect'
          ||annots[h].k==='draw')) join(j,h);});});
    function size(i){
      var t=top(i);
      return free.filter(function(j){return top(j)===t;}).length;}
    free.forEach(function(i){
      var id=annots[i].capOf,f=id?free.filter(function(j){
        return annots[j].cap===id;})[0]:null;
      if(f!=null&&size(f)>1) join(f,i);});
    free.forEach(function(i){
      var t=top(i);(lots[t]=lots[t]||[]).push(i);});
    return Object.keys(lots).map(function(t){return lots[t];})
      .filter(function(l){return l.length>1;});
  }
  function arrangeSlide(sl,layer,opt){
    if(!sl) return 0;
    opt=opt||arrangeOpts('normal');
    var spaced=spaceSlide(sl,layer,opt);
    if(spaced!==-1) return spaced;
    var m=marginPct(),gap=opt.gap,pgA=pageOf(sl);
    var annots=sl.annots||[];
    /* Every rect is measured before anything moves. Text auto-heights and
       a figure frame hugs its plot, so the live layer is the only honest
       source for those — and it goes stale the moment we write. */
    var rects=annots.map(function(a,i){
      var r=(layer?annotBoxPct(layer,sl,i):null)||rectOf(a);
      return r;
    });
    /* ...and the outline each is seen with, turned as it is */
    var seen=rects.map(function(r,i){
      return turnedBounds(r,turnOf(annots[i]),pgA);});
    function tallAt(i,w){
      return Math.max(1,spcTall(layer,i,rects[i],w||rects[i].r-rects[i].l));}
    /* ---- what stays where it is ----
       A band across the page, or down it, stays with what is on it, and
       the rest goes beside it. What covers the page is its background. */
    var L=m.x,T=m.y,R=100-m.x,B=100-m.y,stays={};
    /* (the room left, should that be enough to lay anything out in) */
    function leave(l,t,r,b){
      if(r-l>=30&&b-t>=30){L=l;T=t;R=r;B=b;}}
    /* words or things at the top or the foot of the page, and the rest
       under or over them */
    function past(q){
      if((q.t+q.b)/2<50) leave(L,Math.max(T,q.b+gap),R,B);
      else leave(L,T,R,Math.min(B,q.t-gap));}
    annots.forEach(function(a,i){
      var q=seen[i];
      if(!a||a.hide||!q||(a.k!=='rect'&&a.k!=='image'&&!isShapeText(a))) return;
      var wide=q.l<=1&&q.r>=99,high=q.t<=1&&q.b>=99;
      if(!wide&&!high) return;
      stays[i]=1;
      if(wide&&high) return;
      annots.forEach(function(x,j){
        if(j>i&&seen[j]&&liesOn(seen[j],q)) stays[j]=1;});
      if(wide) past(q);
      else if((q.l+q.r)/2<50) leave(Math.max(L,q.r+gap),T,R,B);
      else leave(L,T,Math.min(R,q.l-gap),B);
    });
    var majors=[],texts=[],minors=[],arrows=[],free=[];
    annots.forEach(function(a,i){
      if(!a||a.hide||stays[i]) return;
      /* a logbook's running words are laid out by its pages, never moved,
         a mark goes where what it is on goes, a footer and a slide number
         keep the foot of the page, and a locked object stays where it is */
      if(a.flow||a.role||mkOf(a)||pinned(a)) return;
      var r=rects[i]; if(!r) return;
      free.push(i);
      if(a.k==='arrow'){arrows.push(i);return;}
      if(a.k==='text'&&!isShapeText(a)){texts.push(i);return;}
      if(isMajorKind(a)||rectArea(r)>=opt.big*opt.big) majors.push(i);
      else minors.push(i);
    });
    /* ---- who is the heading ----
       The one that wears the highest of the heading styles, or the biggest
       where none does, or the only words there are, over the figures. Of
       several, the one over the others. (Ranked among all of the slide's
       words, whatever style they wear.) */
    var roles=inferRoles({annots:annots.map(function(a){
      return a&&a.style?Object.assign({},a,{style:''}):a;})});
    var maxRank=0,head=-1,hs=headingStyles();
    function level(i){
      var n=hs.indexOf(annots[i].style||'');
      return n<0?hs.length:n;}
    var words=texts.filter(function(i){return !annots[i].capOf;});
    words.forEach(function(i){
      if(roles[i]!=null&&roles[i]>maxRank) maxRank=roles[i];});
    var lv=words.reduce(function(n,i){return Math.min(n,level(i));},hs.length);
    words.filter(function(i){
      if(lv<hs.length) return level(i)===lv;
      return !roles[i]&&(maxRank>0||(words.length<2&&majors.length>0
        &&majors.every(function(j){return seen[i].b<=seen[j].t+1;})));
    }).sort(function(p,q){return seen[p].t-seen[q].t;})
      .forEach(function(i,n,all){
        if(!n&&(all.length<2||seen[i].b<=seen[all[1]].t+1)) head=i;});
    /* ---- what goes as one ---- */
    var lots={};
    function without(list,is){
      return list.filter(function(i){return is.indexOf(i)<0;});}
    thingsJoined(annots,free,majors,seen).forEach(function(is){
      var q=is.reduce(function(n,i){
        var r=seen[i];
        return n?{l:Math.min(n.l,r.l),r:Math.max(n.r,r.r),
          t:Math.min(n.t,r.t),b:Math.max(n.b,r.b)}:r;},null);
      majors=without(majors,is);texts=without(texts,is);
      minors=without(minors,is);arrows=without(arrows,is);
      /* a heading and what is joined to it (a rule, a logo) stay */
      if(is.indexOf(head)>=0){head=-1;past(q);return;}
      lots[rects.length]=is;majors.push(rects.length);
      rects.push(q);seen.push(q);
    });
    if(!majors.length&&!texts.length) return null;
    /* a figure is placed by the outline it is seen with */
    majors.forEach(function(j){rects[j]=seen[j];});
    /* one that keeps its shape wherever it is put */
    function shaped(j){
      var a=annots[j];
      return !a||a.k==='image'||!!turnOf(a);}
    /* ---- record what rides on what, before anything moves ---- */
    function hostOf(r){
      var best=-1,bo=0;
      majors.forEach(function(j){
        var o=overlapArea(r,rects[j]);
        if(o>bo){bo=o;best=j;}
      });
      /* half of it has to be over the host, or a shape merely near a
         figure would be dragged across the slide with it */
      return (best>=0&&bo>=rectArea(r)*0.5)?best:-1;
    }
    function frac(r,h){
      var hw=(h.r-h.l)||1,hh=(h.b-h.t)||1;
      return {x:(r.l-h.l)/hw,y:(r.t-h.t)/hh,
              w:(r.r-r.l)/hw,h:(r.b-r.t)/hh};
    }
    var ride=[];
    minors.forEach(function(i){
      var h=hostOf(rects[i]);
      if(h>=0) ride.push({i:i,host:h,f:frac(rects[i],rects[h])});
    });
    /* words that are a figure's or a box's and not for reading down: a few
       on it, more when all of them are on it, and words on end beside it */
    var labels=[];
    texts=texts.filter(function(i){
      var a=annots[i],r=seen[i],on=onEnd(a),side=0;
      if(a.capOf||i===head) return true;
      var h=hostOf(r);
      if(h>i&&annots[h]||h>=0&&!on&&!liesOn(r,rects[h])
         &&(rectArea(r)>=opt.big*opt.big||level(i)<hs.length)) h=-1;
      if(h<0&&on) majors.forEach(function(j){
        var q=rects[j],off=Math.max(q.l-r.r,r.l-q.r);
        var along=Math.min(r.b,q.b)-Math.max(r.t,q.t);
        if(off<6&&along>(r.b-r.t)*0.5){h=j;side=r.r<(q.l+q.r)/2?-1:1;}});
      if(h>=0) labels.push({i:i,host:h,side:side});
      /* (on end and by no figure, it is not moved) */
      return h<0&&!on;
    });
    function pointHost(x,y){
      var best=-1;
      majors.forEach(function(j){
        var r=rects[j];
        if(x>=r.l&&x<=r.r&&y>=r.t&&y<=r.b) best=j;
      });
      return best;
    }
    var tips=[];
    arrows.forEach(function(i){
      var a=annots[i],h1=pointHost(a.x1,a.y1),h2=pointHost(a.x2,a.y2);
      /* (the other end of one that points into a figure goes along) */
      [['1',a.x1,a.y1,h1<0?h2:h1],['2',a.x2,a.y2,h2<0?h1:h2]].forEach(function(e){
        /* an end tied to something goes where that goes */
        var h=e[3];
        if(h<0||endHeld(sl,a,+e[0])) return;
        var r=rects[h];
        tips.push({i:i,end:e[0],host:h,
          fx:(e[1]-r.l)/((r.r-r.l)||1),
          fy:(e[2]-r.t)/((r.b-r.t)||1)});
      });
    });
    /* ---- who is a caption ---- */
    var caps={},bodies=[];
    /* a caption tied to its figure says so itself */
    texts=texts.filter(function(i){
      var id=annots[i].capOf,j=id?majors.filter(function(m1){
        return annots[m1]&&annots[m1].cap===id;})[0]:null;
      if(j==null||caps[j]!=null) return true;
      caps[j]=i;return false;});
    texts.forEach(function(i){
      var rk=roles[i],st=annots[i].style;
      if(i===head) return;
      /* a caption is the smallest text that sits under a figure and
         overlaps it across — the same signal the standardise check uses —
         or one in a caption's style there */
      if(st&&STYLE_DEFAULTS[st]?st==='caption':rk===maxRank&&maxRank>0){
        var r=rects[i],hit=-1,most=0;
        majors.forEach(function(j){
          var q=rects[j],over=Math.min(r.r,q.r)-Math.max(r.l,q.l);
          if(r.t>=q.b-2&&r.t<=q.b+14&&over>most){most=over;hit=j;}});
        if(hit>=0&&caps[hit]==null){caps[hit]=i;return;}
      }
      bodies.push(i);
    });
    /* as they are read: along each row, and then the next row down */
    function asRead(list){
      var rows=[];
      list.slice().sort(function(p,q){return seen[p].t-seen[q].t;})
        .forEach(function(i){
          var row=rows[rows.length-1],r=seen[i];
          if(row&&(r.t+r.b)/2<seen[row[0]].b) row.push(i);
          else rows.push([i]);});
      return [].concat.apply([],rows.map(function(row){
        return row.sort(function(p,q){return seen[p].l-seen[q].l;});}));
    }
    majors=asRead(majors);bodies=asRead(bodies);
    /* ---- the regions ---- */
    var put={};
    function setBox(i,x,y,w,h){put[i]={x:x,y:y,w:w,h:h};}
    if(head>=0){
      var hr=seen[head];
      if(hr.t<=Math.max(T,8)&&majors.concat(bodies).every(function(i){
        return seen[i].t>=(hr.t+hr.b)/2;})){
        /* at the top already, where the other slides have theirs: it stays,
           and the rest lines up with it */
        if(Math.abs(hr.l-L)<3) leave(hr.l,T,Math.max(R,100-hr.l),B);
        past(hr);
      } else {
        setBox(head,L,T,R-L,null);
        T+=tallAt(head,R-L)+gap;
      }
    }
    var capH=Math.max(4,(maxRank>0?5:0));
    function capsIn(w){
      majors.forEach(function(j){
        if(caps[j]!=null) capH=Math.max(capH,tallAt(caps[j],w));});}
    var nb=bodies.length,nm=majors.length;
    /* Texts are stacked by their own height with the preset's gap between
       them. Sharing the page height among the boxes made all three presets
       the same arrangement on a text slide. A box keeps its own width,
       within the margins. */
    function stackTexts(idxs,x,w,y0){
      var y=y0;
      idxs.forEach(function(i){
        var r=rects[i]||{};
        var bw=w!=null?w:Math.min(R-L,Math.max(10,(r.r||0)-(r.l||0)));
        setBox(i,x,y,bw,null);
        y+=tallAt(i,bw)+gap;
      });
    }
    function wide(i){return rects[i].r-rects[i].l>(R-L)*0.6;}
    var beside=false;
    if((pgA.poster&&nb+nm>3)||(nm&&nb>4)){
      /* more than a column beside the figures or a row under them holds */
      var rest=majors.concat(bodies);
      function byTop(p,q){return rects[p].t-rects[q].t;}
      /* a heading: by its style, or by being bigger than most of the
         words are */
      var fill={},most=0;
      bodies.forEach(function(i){
        var k=roles[i];
        fill[k]=(fill[k]||0)+rectArea(rects[i]);
        if(fill[k]>(fill[most]||0)) most=k;});
      function heads(i){
        var a=annots[i];
        if(!a||a.k!=='text') return false;
        return a.style&&STYLE_DEFAULTS[a.style]
          ?/^(h\d|title|subtitle)$/.test(a.style):roles[i]<most;
      }
      /* the lines across the top (authors, a summary) stay across it */
      rest.sort(byTop);
      var top=[];
      while(rest.length&&bodies.indexOf(rest[0])>=0&&wide(rest[0]))
        top.push(rest.shift());
      top.forEach(function(i){
        setBox(i,L,T,R-L,null);T+=tallAt(i,R-L)+gap;});
      /* and one across the foot (the references) stays at the foot */
      var low=0,foot=[];
      while(rest.length>1&&bodies.indexOf(rest[rest.length-1])>=0
          &&wide(rest[rest.length-1])){
        var ft=rest.pop();
        B-=tallAt(ft,R-L);foot.push([ft,B]);B-=gap;
      }
      var nc=Math.min(rest.length||1,pgA.mm&&pgA.mm[1]>pgA.mm[0]&&rest.length<9?2:3);
      var colw=(R-L-gap*(nc-1))/nc;
      capsIn(colw);
      function colOf(i){
        return wide(i)?0:Math.max(0,Math.min(nc-1,Math.floor(
          ((rects[i].l+rects[i].r)/2-L)/((R-L)/nc))));
      }
      rest.sort(function(p,q){return colOf(p)-colOf(q)||byTop(p,q);});
      columnFlow(rest.map(function(i,n){
        var r=rects[i],w=Math.max(1,r.r-r.l),h=r.b-r.t,nx=rest[n+1];
        var fig=majors.indexOf(i)>=0;
        return {i:i,fig:fig,
          /* a figure keeps its shape; words take fewer lines when wider */
          h:fig?h*colw/w+(caps[i]!=null?capH+gap*0.5:0):tallAt(i,colw),
          tie:!fig&&nx!=null&&heads(i)&&!heads(nx)};
      }),nc,B-T,gap).forEach(function(q){
        low=Math.max(low,T+q.y+q.h);
        var x=L+q.c*(colw+gap),y=T+q.y,cp=caps[q.i];
        if(majors.indexOf(q.i)<0){setBox(q.i,x,y,colw,null);return;}
        var mh=q.h-(cp!=null?capH+gap*0.5:0);
        setBox(q.i,x,y,colw,mh);
        if(cp!=null) setBox(cp,x,y+mh+gap*0.5,colw,null);
      });
      /* (below them, should they run longer than the page) */
      var down=Math.max(0,low-B);
      foot.forEach(function(f){setBox(f[0],L,f[1]+down,R-L,null);});
    } else if(!nm){
      /* text only: stacked, in the columns they stand in */
      var tcols=[];
      bodies.slice().sort(function(p,q){return seen[p].l-seen[q].l;})
        .forEach(function(i){
          var q=seen[i],c=tcols.filter(function(k){
            return Math.min(k.r,q.r)-Math.max(k.l,q.l)
              >Math.min(k.r-k.l,q.r-q.l)*0.3;})[0];
          if(!c) tcols.push(c={l:q.l,r:q.r,is:[]});
          c.r=Math.max(c.r,q.r);c.is.push(i);});
      tcols.forEach(function(c,k){
        var n=tcols.length,w=(R-L-gap*(n-1))/n;
        stackTexts(asRead(c.is),L+k*(w+gap),n>1?w:null,T);});
    } else {
      /* a line across the top (the authors, a summary) stays there */
      function over(i){return majors.every(function(j){
        return seen[i].b<=seen[j].t+1;});}
      while(nb&&over(bodies[0])
          &&(wide(bodies[0])||annots[bodies[0]].style==='subtitle')){
        setBox(bodies[0],L,T,R-L,null);
        T+=tallAt(bodies[0],R-L)+gap;
        bodies.shift();nb--;
      }
      var fx=L,fw=R-L;
      /* words in a row under the figures: how wide each is, and the height
         that takes */
      var eachB=(R-L-gap*Math.max(0,nb-1))/Math.max(1,nb);
      var bandH=Math.min((B-T)*0.45,bodies.reduce(function(n,i){
        return Math.max(n,tallAt(i,eachB));},8));
      var tw=(R-L)*opt.textShare;
      function midOf(list){return list.reduce(function(n,i){
        return n+(seen[i].l+seen[i].r)/2;},0)/list.length;}
      /* how large the figures are in a room so wide and so high */
      function sizeIn(w,h){
        return majors.reduce(function(n,j){
          var q=rects[j],k=Math.min((w-gap*(nm-1))/nm/(q.r-q.l),h/(q.b-q.t));
          return n+k*k*rectArea(q);},0);}
      /* a short slide reads best as text beside the figure. With three
         or more figures the text goes underneath instead — a 30% column
         beside a 2x2 grid is a gutter, not a paragraph — and so it does
         where it stands across the foot already, or when a figure is so
         wide that it would be small beside it. */
      var under=nb>0&&(nm>2||bodies.every(function(i){
        return wide(i)&&majors.every(function(j){
          return seen[j].b<=seen[i].t+1;});})||(majors.every(shaped)
        &&sizeIn(R-L,B-T-bandH-gap)>1.6*sizeIn(R-L-tw-gap,B-T)));
      beside=nb>0&&!under;
      if(beside){
        /* (on the side of the figures it is on) */
        fw=(R-L)-tw-gap;
        if(midOf(bodies)<=midOf(majors)) fx=L+tw+gap;
        stackTexts(bodies,fx>L?L:L+fw+gap,tw,T);
      }
      var fb=B;
      if(under){
        fb=B-bandH-gap;
        bodies.forEach(function(i,k){
          setBox(i,L+k*(eachB+gap),fb+gap,eachB,null);});
      }
      var cols=nm<=1?1:(nm<=4?2:Math.ceil(Math.sqrt(nm)));
      var rows=Math.ceil(nm/cols);
      var cw=(fw-gap*(cols-1))/cols;
      var ch=(fb-T-gap*(rows-1))/rows;
      capsIn(cw);
      /* the caption strip is reserved for the whole row, not just the cell
         that has a caption, so figures side by side keep the same
         height */
      var rowCap={};
      majors.forEach(function(i,k){
        if(caps[i]!=null) rowCap[Math.floor(k/cols)]=1;});
      majors.forEach(function(i,k){
        var c=k%cols,r2=Math.floor(k/cols);
        var x=fx+c*(cw+gap),y=T+r2*(ch+gap);
        var mh=ch-(rowCap[r2]?(capH+gap*0.5):0);
        setBox(i,x,y,cw,mh);
        if(caps[i]!=null) setBox(caps[i],x,y+mh+gap*0.5,cw,null);
      });
    }
    /* room is given up for the words on end at a figure's sides */
    labels.forEach(function(e){
      var b=put[e.host],q=rects[e.host],r=seen[e.i];
      if(!e.side||!b) return;
      var off=Math.max(e.side<0?q.l-r.l:r.r-q.r,0);
      if(e.side<0) b.x+=off;
      b.w=Math.max(5,b.w-off);});
    /* a picture, what is turned and what goes as one keep their own shape
       inside their place, a table keeps its height, and a caption stands
       under its figure */
    majors.forEach(function(i){
      var a=annots[i],b=put[i],q=rects[i];
      if(!b||b.h==null) return;
      if(!shaped(i)){
        if(a.k!=='table') return;
        b.h=Math.min(b.h,q.b-q.t);
        if(caps[i]!=null) put[caps[i]].y=b.y+b.h+gap*0.5;
        return;
      }
      var f={k:'image',x:0,y:0,w:q.r-q.l,h:q.b-q.t};
      if(a&&+a.w&&+a.h&&!turnOf(a)){f.w=a.w;f.h=a.h;}
      var was={w:f.w,h:f.h};
      slotFit(f,{k:'cell',x:b.x,y:b.y,w:b.w,h:b.h},sl);
      /* words keep their size where there is room for them */
      if(f.w>was.w&&(lots[i]||[]).some(function(j){
        return typeof annots[j].size==='number';})){
        f.x+=(f.w-was.w)/2;f.y+=(f.h-was.h)/2;f.w=was.w;f.h=was.h;}
      /* (level with the top of the words beside it) */
      if(beside&&put[i].y<T+1) f.y=b.y;
      setBox(i,f.x,f.y,f.w,f.h);
      if(caps[i]!=null) setBox(caps[i],f.x,f.y+f.h+gap*0.5,Math.max(12,f.w),null);
    });
    /* ---- write it ---- */
    var moved=0;
    function r1(v){return Math.round(v*10)/10;}
    /* (one pinned to a corner is kept as its distance from it) */
    function goes(i,x,y){
      var a=annots[i],h=a.k==='text'?rects[i].b-rects[i].t:a.h;
      anchorSet(a,r1(x),r1(y),a.w,h);
    }
    Object.keys(put).forEach(function(k){
      var i=+k,a=annots[i],b=put[i],q=rects[i];
      moved+=(lots[i]||[i]).length;
      /* in its place already: it stays to the last digit, with what is on
         it, and a second press finds nothing to do */
      if([b.x-q.l,b.y-q.t,b.w-q.r+q.l,b.h==null?0:b.h-q.b+q.t]
        .every(function(v){return Math.abs(v)<0.2;})){delete put[i];return;}
      if(lots[i]||(turnOf(a)&&a.k!=='text')){
        /* as much smaller or larger as the outline it is seen with */
        var by=b.w/((q.r-q.l)||1);
        (lots[i]||[i]).forEach(function(j){
          scaleOne(annots[j],deep(annots[j]),{x:q.l,y:q.t},
            {x:b.x,y:b.y},by,by);});
        return;
      }
      a.w=r1(b.w);
      /* a text box auto-heights: writing a height on one would fix it at
         a size its words do not need (the rule MATCH_PROPS keeps too) */
      if(b.h!=null&&!autoTall(a)) a.h=r1(b.h);
      goes(i,b.x,b.y);
    });
    /* ---- and put the marks back where they were, relative ---- */
    function newRect(i){
      var b=put[i];
      if(b) return {l:b.x,t:b.y,r:b.x+b.w,
        b:b.y+(b.h!=null?b.h:(rects[i].b-rects[i].t))};
      return rects[i];
    }
    ride.forEach(function(e){
      moved++;
      if(!put[e.host]) return;
      var h=newRect(e.host),a=annots[e.i];
      var hw=(h.r-h.l),hh=(h.b-h.t);
      a.w=r1(e.f.w*hw);
      a.h=r1(e.f.h*hh);
      goes(e.i,h.l+e.f.x*hw,h.t+e.f.y*hh);
    });
    /* (by the middle of their box: words keep their size) */
    labels.forEach(function(e){
      moved++;
      if(!put[e.host]) return;
      var h=newRect(e.host),o=rects[e.host],a=annots[e.i],q=rects[e.i];
      var kx=(h.r-h.l)/((o.r-o.l)||1),ky=(h.b-h.t)/((o.b-o.t)||1);
      var cx=(q.l+q.r)/2,cy=h.t+((q.t+q.b)/2-o.t)*ky;
      cx=e.side<0?h.l-(o.l-cx):e.side>0?h.r+(cx-o.r):h.l+(cx-o.l)*kx;
      var w=(a.w||0)*(onEnd(a)?ky:kx)||q.r-q.l;
      var tall=a.w?tallAt(e.i,w):q.b-q.t;
      if(a.w) a.w=r1(w);
      anchorSet(a,r1(cx-w/2),r1(cy-tall/2),w,tall);
    });
    tips.forEach(function(e){
      moved++;
      if(!put[e.host]) return;
      var h=newRect(e.host),a=annots[e.i];
      a['x'+e.end]=r1(pageKeep(h.l+e.fx*(h.r-h.l),0,100));
      a['y'+e.end]=r1(pageKeep(h.t+e.fy*(h.b-h.t),0,100));
    });
    /* In rows and columns now, its gaps are made exact, as those of any
       other slide are: the same button again has nothing to do. */
    spaceSlide(sl,layer,opt,annots.map(function(a,i){
      var q=rects[i];
      if(!a||!q||a.k!=='text'||isShapeText(a)||turnOf(a))
        return a?annotTurnedPct(null,sl,i)||seen[i]:null;
      var w=a.w!=null?a.w:q.r-q.l,h=tallAt(i,w),at=anchorPos(a,w,h);
      return {l:at.x,t:at.y,r:at.x+w,b:at.y+h};
    }));
    return moved;
  }
  /* ---- Arrangements ----
     An arrangement is a saved slide. There is no separate matching
     language: matchSlide already buckets items by kind and pairs them in
     reading order, so applying an arrangement is matchSlide from a stored
     slide instead of another slide in the deck. Creating one means making
     a slide look right and saving it.

     They live in localStorage, not on the deck, so they are available to
     every presentation.

     There is deliberately no automatic application. Whether a paragraph is
     "small" is a consequence of the layout not yet applied, so a rule
     keyed on it would be circular and would rearrange slides that were
     fine. The pane only suggests: every slide, its best match, a thumbnail
     and a tick that can be cleared. */
  var ARRKEY='jv-deck-arr:';
  /* The three rows in the Layouts menu. Wired from the boot sequence,
     never mid-file: this walks the DOM, whose markup is only guaranteed to
     exist at the tail.

     Saving is done here because arrList / arrFromSlide / arrSave are
     file-scope and the dialog's #ar-save handler is not. The dialog
     re-seeds on open, so a layout saved from the menu is in the library
     the next time it is shown. */
  function initReuseDoors(){
    function shut(){
      ['#lay-menu','#hm-lay-make-menu'].forEach(function(id){
        var lm=$(id);if(lm) overlayHide(lm);});
    }
    /* One split control makes, records and reopens custom layouts. The
       three real buttons remain so their handlers and command-search
       entries are not duplicated. */
    wireMenuToggle('hm-lay-makewrap','hm-lay-make-caret',
      'hm-lay-make-menu');
    /* each row exists twice, on Home and in the editor: same handler, both
       ids */
    function both(idA,idB,fn){
      [idA,idB].forEach(function(id){
        var el=id?$(id):null; if(!el) return;
        el.addEventListener('click',function(e){
          e.stopPropagation();shut();fn();});
      });
    }
    /* One id each. The Layouts menu's rows are gone; the same actions are
       the Layout group on Design. `both` wires one id, and Masters' only
       entry is Page furniture's. */
    both('#hm-lay-arrs',null,function(){
      if(typeof window.SemDeckArrange==='function') window.SemDeckArrange();
    });
    both('#hm-lay-give',null,function(){
      if(typeof window.SemDeckMatchMany==='function')
        window.SemDeckMatchMany();
    });
    both('#hm-lay-ideas',null,function(){openLayoutIdeas();});
    /* the same actions, on the ribbon */
    var dm2=$('#dsg-masters');
    if(dm2) dm2.addEventListener('click',function(e){
      e.stopPropagation();
      if(window.SemDeckMasters) window.SemDeckMasters();
    });
    /* There is no Chart button on the ribbon. The feature is reached from
       a placed table's right-click, Turn into a chart. */
    var sv=null;
    ['#hm-lay-arrsave'].forEach(function(id){
      var el=$(id); if(!el) return;
      el.addEventListener('click',function(e){
      e.stopPropagation();shut();
      var sl=pres.slides[cur];
      if(!sl||!(sl.annots||[]).length){
        toast('Lay something out on this slide first');return;}
      /* the ribbon's word for it is layout, not arrangement */
      askText({title:'Save this slide\u2019s layout',label:'Name',
        value:slideTitle(sl).slice(0,30)||'Layout',ok:'Save',
        note:'Kept in this browser, for every presentation you open here'},
      function(nm){
      if(nm==null) return;
      nm=nm.trim(); if(!nm) return;
      var l=arrList();
      l.push(arrFromSlide(sl,nm));
      arrSave(l);
      toast('“'+nm+'” saved');
      });
    });
    });
  }
  /* what Spacing did, in words: `n` is arrangeSlide's answer */
  function spacedSay(id,n){
    if(n===null) return typeof isLogbook==='function'&&isLogbook()
      ?'There are no gaps to change on this page'
      :'There are no gaps to change on this slide';
    if(!n) return 'Already spaced like that';
    return 'Spaced '+({tight:'closely',airy:'widely'}[id]||'evenly')+'. '
      +n+' object'+(n===1?'':'s')+' moved';
  }
  /* ---- Layout ideas ----
     Computes several candidate layouts for this slide's objects and shows
     them to pick from. The candidates are the three spacings run on a
     clone of the slide, plus the best-fitting saved arrangements
     simulated on a clone: previews of the actual content, not wireframes.

     The simulation is withDeck over a shallow copy whose slides array
     holds only the clone, so arrangeSlide and arrApply run exactly the
     code a click would run and the live deck cannot be touched. Built-in
     templates and the deck's own layouts are previewed by
     ideaPreviewLayout. */
  /* (null where a click would change nothing) */
  function ideaPreviewTidy(id,sl){
    var c=deep(sl),n=0;
    var scratch=Object.assign({},pres,{slides:[c]});
    /* measured on the slide as it is drawn, as a click measures it: words
       have no height of their own to go by */
    var live=sl===pres.slides[cur]&&stage
      ?stage.querySelector('.annot-layer'):null;
    withDeck(scratch,function(){
      n=arrangeSlide(c,live,arrangeOpts(id));});
    return n&&JSON.stringify(c.annots)!==JSON.stringify(sl.annots)?c:null;
  }
  function ideaPreviewArr(arr,sl){
    var c=deep(sl);
    var scratch=Object.assign({},pres,{slides:[c]});
    withDeck(scratch,function(){arrApply(arr,0);});
    return c;
  }
  /* ---- The layouts, tried on this slide ----
     Built-in layouts and the deck's own are previewed on this slide's
     content. applyLayout is one function on a slide object, so it runs on a
     clone inside withDeck exactly as arrApply does, and each card shows
     the slide as a click would leave it. */
  function ideaPreviewLayout(layout,sl){
    var c=deep(sl);
    var scratch=Object.assign({},pres,{slides:[c]});
    withDeck(scratch,function(){applyLayout(c,layout);});
    return c;
  }
  /* PURE: how well a slide's things go into a layout's slots, 0..1.
     What finds a slot of its kind counts for; what is left over on the
     slide, and -- at half weight -- a slot left empty, count against. */
  function layoutFitCounts(annots,items){
    var have={t:0,c:0,p:0,tab:0,ch:0},room={t:0,c:0,p:0,tab:0,ch:0};
    /* anything else on the slide (a shape, a line, a code box) has no
       slot, stays where it was and lands across the new ones */
    var other=0;
    /* a caption that goes with its figure needs no slot */
    var ride=capsRiding(annots,items).map(function(r){return r.c;});
    (annots||[]).forEach(function(a){
      if(!a||a.hide||ride.indexOf(a)>=0) return;
      if(a.k==='text'&&!a.ph&&!a.role&&!isShapeText(a)
         &&String(a.text||a.html||'').trim()) have.t++;
      else if(a.k==='cell'&&a.ref) have.c++;
      else if(a.k==='image') have.p++;
      else if(a.k==='table') have.tab++;
      else if(a.k==='chart') have.ch++;
      else if(a.k!=='text'||isShapeText(a)) other++;
    });
    (items||[]).forEach(function(it){
      if(!it) return;
      var w=it.k==='cell'?it.want:'';
      if(it.k==='text'){if(!it.role) room.t++;}
      else if(w==='table') room.tab++;
      else if(w==='chart') room.ch++;
      else if(w) room.p++;
      else room.c++;
    });
    var got=0,left=0,empty=0;
    Object.keys(have).forEach(function(k){
      got+=Math.min(have[k],room[k]);
      left+=Math.max(0,have[k]-room[k]);
      empty+=Math.max(0,room[k]-have[k]);
    });
    /* a figure panel left over takes a picture, chart or table left
       over, as applyLayout does */
    var spare=Math.max(0,room.c-have.c),
      over=Math.max(0,have.p-room.p)+Math.max(0,have.tab-room.tab)
        +Math.max(0,have.ch-room.ch),
      both=Math.min(spare,over);
    got+=both;left-=both;empty-=both;
    left+=other;
    if(!got) return 0;
    return got/(got+left+empty*0.5);
  }
  /* the layouts worth offering for this slide, best first */
  function layoutIdeasFor(sl){
    var pg=pageOf(sl),isPoster=!!pg.poster;
    return allLayouts().filter(function(l){
      return !!l.poster===isPoster&&l.id!=='blank'&&l.id!==sl.lay
        &&(l.items||[]).length;})
      .map(function(l){return {l:l,fit:layoutFitCounts(sl.annots,l.items)};})
      /* 0.8: everything on the slide finds a slot, at most a slot or
         so left empty. A thing left where it was sits across the new
         slots, and a card showing that is a broken slide, not an idea */
      .filter(function(o){return o.fit>=0.8;})
      .sort(function(x,y){
        /* yours first among equals: you made it for decks like this */
        var mx=(pres.layouts||[]).indexOf(x.l)>=0,my=(pres.layouts||[]).indexOf(y.l)>=0;
        return (y.fit-x.fit)||((my?1:0)-(mx?1:0));})
      .slice(0,6);
  }
  function closeLayoutIdeas(){
    var p=$('#lay-ideas');
    if(p){if(!p.hidden) overlayHide(p); p.remove();}
    document.removeEventListener('keydown',ideasKey,true);
  }
  function ideasKey(e){
    if(e.key!=='Escape') return;
    if(!$('#lay-ideas')) return;
    e.preventDefault();e.stopPropagation();closeLayoutIdeas();
  }
  function openLayoutIdeas(){
    closeLayoutIdeas();
    var sl=pres.slides[cur];
    if(!sl||!(sl.annots||[]).length){
      toast('Put something on this slide first');
      return;
    }
    /* full screen: a header like the other full-screen views, cards a third
       of the window wide, on the overlay stack so Escape and an outside
       click close it like the others */
    var p=document.createElement('div');
    p.className='sh-menu lay-ideas';p.id='lay-ideas';
    var h=document.createElement('div');h.className='img-ov-h';
    var ht=document.createElement('span');ht.className='img-ov-t';
    ht.textContent='Layout ideas';h.appendChild(ht);
    /* no sub-line: the cards are plainly ideas to click, and Ctrl+Z undoes
       one like any other change */
    var hc=document.createElement('button');hc.className='dbtn rbn-sm';
    hc.innerHTML=bic('exit')+' Close';hc.title='Close (Esc)';
    hc.addEventListener('click',function(e){
      e.stopPropagation();closeLayoutIdeas();});
    h.appendChild(hc);
    p.appendChild(h);
    var grid=document.createElement('div');
    grid.className='li-grid';
    p.appendChild(grid);
    var pg=pageOf();
    var ratio=pg.mm[1]/pg.mm[0];
    function card(prev,label,note,apply){
      var b=document.createElement('button');
      b.className='dbtn li-card';
      b.title=note||'';
      /* three to a row of the sheet (1180px at most, 24px off each edge),
         less its padding, the cards' padding and two gaps */
      var W=Math.max(220,Math.min(420,Math.floor(
        (Math.min(1180,window.innerWidth-48)-160)/3)));
      var H=Math.round(W*ratio);
      /* Drawn at the card's own scale. miniDiagram sizes type and strokes
         from miniHNow, the film strip's thumbnail height (66px), which
         would draw text on a larger card as tiny specks. The card's height
         is used while it is drawn and the strip's is put back after. */
      var mh=miniHNow;miniHNow=H;
      var mini;
      try{mini=miniDiagram(prev);}finally{miniHNow=mh;}
      mini.style.width=W+'px';
      mini.style.height=H+'px';
      b.appendChild(mini);
      var t=document.createElement('span');
      t.className='li-lab';t.textContent=label;
      b.appendChild(t);
      b.addEventListener('click',function(e){
        e.stopPropagation();closeLayoutIdeas();apply();});
      grid.appendChild(b);
    }
    [['tight','Tight','small, even gaps'],['normal','Normal','even gaps'],
     ['airy','Airy','wide, even gaps']]
      .forEach(function(t){
        var prev=ideaPreviewTidy(t[0],sl);
        if(prev) card(prev,'Spacing: '+t[1],
          'This slide with '+t[2]+'. Ctrl+Z undoes it.',
          function(){
            var s2=pres.slides[cur],was=JSON.stringify(s2.annots||[]);
            var n=arrangeSlide(s2,
              stage.querySelector('.annot-layer'),arrangeOpts(t[0]));
            if(n){markDirty();refresh();}
            toast(spacedSay(t[0],n));
          });
      });
    /* the best of your own library, best fit first; a poor fit is an
       honest offer as long as the number says so */
    arrList().map(function(arr){
      return {arr:arr,fit:arrScore(arr,sl)};
    }).sort(function(x,y){return y.fit-x.fit;})
      .slice(0,3)
      .forEach(function(o){
        card(ideaPreviewArr(o.arr,sl),
          o.arr.label||o.arr.name||'Saved layout','',
          function(){
            var n=arrApply(o.arr,cur);
            markDirty();refresh();
            toast(n?(n+' object'+(n===1?'':'s')+' laid out like “'
                +(o.arr.label||o.arr.name||'Arrangement')+'”')
              :'Nothing matched “'+(o.arr.label||o.arr.name||'Arrangement')+'”');
          });
      });
    /* and the layouts, built-in and the deck's own, on this slide's
       objects, best fit first */
    layoutIdeasFor(sl).forEach(function(o){
      var mine=(pres.layouts||[]).indexOf(o.l)>=0;
      card(ideaPreviewLayout(o.l,sl),
        (mine?'Your layout: ':'Layout: ')+(o.l.label||o.l.id),
        'This slide laid out as \u201c'+(o.l.label||o.l.id)+'”. Ctrl+Z undoes it.',
        function(){
          var s=pres.slides[cur]; if(!s) return;
          var had=(s.annots||[]).slice();
          applyLayout(s,o.l);
          if(typeof animRuleFresh==='function') animRuleFresh(s,had);
          activePane=-1;markDirty();refresh();
          toast('Laid out as “'+(o.l.label||o.l.id)+'”');
        });
    });
    if(!grid.firstChild){
      var none=document.createElement('p');none.className='li-none';
      none.textContent='No other layout has a place for everything on this '
        +'slide.';
      grid.appendChild(none);
    }
    ((typeof deckEl!=='undefined'&&deckEl)||document.body).appendChild(p);
    p.hidden=true;
    overlayShow($('#hm-lay-ideas'),p);
    new MutationObserver(function(){
      if(p.hidden&&p.parentNode) p.remove();
    }).observe(p,{attributes:true,attributeFilter:['hidden']});
  }
  function arrList(){
    try{
      var l=JSON.parse(lsGet(ARRKEY+SCOPE)||'[]');
      if(!Array.isArray(l)) return [];
      /* A layout saved before words were scrubbed may still hold the first
         18 characters of a slide's text. It is read through the same
         generic-word rule arrFromSlide writes with, so an old store stops
         leaking without being rewritten. An entry without an id gets a
         stable one, because a tile is remembered by id. */
      l.forEach(function(arr,i){
        if(!arr) return;
        if(!arr.id) arr.id='arr'+i;
        (arr.annots||[]).forEach(function(a){
          if(a&&a.k==='text') a.text=arrWord(a);
        });
      });
      return l;
    }catch(e){return [];}
  }
  /* The word a saved slot shows: the slot's kind, never the slide's own
     text. Saved layouts keep only the shape, with no words or figures. */
  function arrWord(a){
    return {title:'Title',h1:'Title',h2:'Heading',h3:'Heading',
      subtitle:'Subtitle',body:'Body text',small:'Small text',
      caption:'Caption'}[a&&a.style]||'Text';
  }
  function arrSave(list){
    lsSet(ARRKEY+SCOPE,JSON.stringify(list));
    if(typeof xtraOwe==='function') xtraOwe();
    syncSavedTiles();
  }
  /* ---- Saved layouts in the strip ----
     Each saved layout is a tile after the built-in ones, drawn by the same
     miniDiagram the Saved layouts dialog uses. Rebuilt whenever the store
     is written and whenever the picker is. Picking one lays this slide out
     the way that layout was (arrApply, the dialog's own function). */
  function syncSavedTiles(){
    var strip=$('#layout-strip'); if(!strip) return;
    $$('.lay-saved',strip).forEach(function(t){t.remove();});
    arrList().forEach(function(arr,i){
      var b=document.createElement('button');
      b.type='button';b.className='dbtn lay lay-saved';
      /* the tile is identified by the arrangement's id, not its index, so
         forgetting an earlier layout does not shift the remembered
         'arr:N' name onto the wrong one */
      b.dataset.arrId=arr.id;
      var th=document.createElement('span');th.className='layico2 lay-savedth';
      th.appendChild(miniAt(22,{layout:'blank',panes:[],annots:arr.annots||[]}));
      b.appendChild(th);
      var lb=document.createElement('span');lb.className='lay-lb';
      lb.textContent=arr.label||('Saved '+(i+1));
      b.appendChild(lb);
      b.title='New slide laid out like your saved \u201c'+(arr.label||'')
        +'\u201d';
      b.addEventListener('click',function(e){
        e.stopPropagation();
        /* chosen for the next New slide; the dialog's Apply is what lays
           an existing slide out like one */
        lsSet(newLayKey(),'arr:'+b.dataset.arrId);
        if(typeof syncNewSlideMarks==='function') syncNewSlideMarks();
      });
      strip.appendChild(b);
    });
    /* rebuilt tiles are re-lit, so forgetting or renaming a layout in the
       Saved layouts dialog leaves the chosen one lit and New slide's
       readout accurate */
    if(typeof syncNewSlideMarks==='function') syncNewSlideMarks();
  }
  function arrById(id){
    var hit=null;
    arrList().forEach(function(a){if(a&&a.id===id) hit=a;});
    return hit;
  }
  /* the shape of a slide, with the content stripped out. Only what
     matchSlide would ever copy is kept, so an arrangement cannot smuggle
     someone else's words or someone else's figure onto your slide. */
  function arrFromSlide(sl,name){
    var keep=[];
    (sl.annots||[]).forEach(function(a){
      if(!a||a.hide) return;
      var o={k:a.k};
      if(a.k==='text'&&a.style) o.style=a.style;
      if(a.k==='cell') o.part=a.part;
      MATCH_PROPS.forEach(function(p){
        if(a[p]===undefined) return;
        o[p]=(typeof a[p]==='object'&&a[p])
          ?deep(a[p]):a[p];
      });
      /* a placeholder word, so the saved slide can be drawn as a thumbnail
         without carrying the real text. The word is the slot's kind
         ("Title", "Body text"), never the slide's own words: the store is
         project-wide, and New slide places these as real text on every
         slide made from the layout, in every deck. */
      if(a.k==='text') o.text=arrWord(o);
      keep.push(o);
    });
    return {id:'ar'+Date.now().toString(36),
      label:name||'Arrangement',
      page:pageOf().poster?'poster':'slide',
      annots:keep};
  }
  /* how well an arrangement fits a slide: the fraction of the slide's
     items it has somewhere to put. Reported, never acted on by itself. */
  function arrScore(arr,sl){
    /* the same key the pairing uses, or the percentage describes a
       different match from the one that would happen */
    function counts(sl){
      var m={},keyOf=slideRoleKey(sl);
      ((sl&&sl.annots)||[]).forEach(function(a,i){
        if(!a||a.hide) return;
        var k=keyOf(a,i);m[k]=(m[k]||0)+1;});
      return m;
    }
    var want=counts(sl),have=counts({annots:arr.annots});
    var nw=0,nh=0,hit=0;
    Object.keys(want).forEach(function(k){
      nw+=want[k];
      hit+=Math.min(want[k],have[k]||0);
    });
    Object.keys(have).forEach(function(k){nh+=have[k];});
    /* divided by the bigger of the two counts, so a mismatch is penalised
       in both directions. Dividing by the slide's own count alone would
       make a one-box slide a perfect fit for a three-item arrangement. */
    var tot=Math.max(nw,nh);
    return tot?(hit/tot):0;
  }
  function arrBest(sl){
    var best=null,bs=0;
    arrList().forEach(function(a){
      var s=arrScore(a,sl);
      if(s>bs){bs=s;best=a;}
    });
    return best?{arr:best,score:bs}:null;
  }
  /* applying one is matchSlide from the stored slide. It is spliced in as
     a temporary slide rather than matchSlide being re-signed, because
     matchSlide's pairing is characterised by tests and is the one thing
     here that must not change. */
  function arrApply(arr,idx){
    var sl=pres.slides[idx]; if(!sl||!arr) return 0;
    pres.slides.push({layout:'blank',panes:[],
      annots:deep(arr.annots||[])});
    var r=matchSlide(pres.slides.length-1,idx);
    pres.slides.pop();
    return r?r.moved:0;
  }
  /* ---- Matching one object to another ----
     Match slide makes a whole slide look like another and pairs items by
     guessing. This needs no guessing: the user points at both objects. It
     covers cases the bucket heuristic cannot, such as two paragraphs that
     belong the other way round, an item whose counterpart is a different
     kind, or a look wanted from three slides away.

     There are two directions, depending on which end is selected:
       'to'   the selection is the model; click things to change them.
              Stays armed, so one look can be pushed to many objects.
       'from' the selection is what changes; click the model once.
     Armed with nothing selected, the first object clicked is the model
     and the next is changed. Armed state lives here only; the canvas reads
     it at the top of its mousedown handler, and the bar at the foot of the
     editor (matchDockSync) says what is being matched while it waits. */
  var matchArm=null;
  function matchLabelOf(sl,i){
    var a=(sl&&sl.annots||[])[i];
    return a?annotLabel(a):'object';
  }
  /* ---- The Match button and what it matches ----
     Match is a split button, like Add a clone. The button always works
     one way, as a format painter does: the next object clicked takes the
     selected one's look. It stays pressed until that object has been
     matched, or, with Multi-select, until it is pressed again or Esc is
     pressed. The slide can change in between. The caret holds the other
     way round (this takes the next object's look) for that one match,
     never remembered for the button, so the button cannot quietly turn
     round; and Multi-select, what is matched, and the other ways to make
     things alike. The pressed button is what shows a match is waiting.

     What the button matches is Link's list (LNK_TYPES), each row applied
     once as a link applies it (lnkApply), and only the look is on until
     more are ticked. Starting with every row ticked would move the
     clicked object onto the model. MATCH_WHAT and MATCH_FIELDS are the
     clone's words, which Paint style and Copy look carry. */
  var MATCH_WHAT=[
    /* key      label              icon        what it carries */
    ['text',  'Text style',      'textcase',
     'Font, size, colour, bold, italic, alignment, spacing, bullets'],
    ['fill',  'Fill and border', 'fill',
     'Fill and background, the border or line, opacity and shadow'],
    ['size',  'Size',            'width',  'Width and height'],
    ['place', 'Position',        'locate', 'Distance from the left and top edges'],
    ['turn',  'Rotation',        'rotr',   '']];
  var MATCH_FIELDS={
    text:['size','font','b','i','u','strike','align','lh','pspace','paft',
      'ind','list','arc','color','txcol','thead','grid','cols','ts',
      'chs','tol','tsh','tgl'],
    fill:['bg','bgc','bgcol','fill','fillc','grad','fp','op','blend','sw','dash','head',
      'tail','nohead','hsz','bdc','bw','bds','shadow','pfx'],
    size:['w','h'],
    place:['anch','x','y','x1','y1','x2','y2','mid','curve','bend'],
    turn:['rot']};
  var MATCH_LAST_KEY='jv-match-last';
  /* the clone's words as Link's rows, for ticks remembered before Match
     took Link's list */
  var MATCH_OLD_KEYS={text:['text'],fill:['fill'],size:['w','h'],
    place:['x','y'],turn:['turn']};
  function matchLast(){
    var v={dir:'to',multi:false,what:['text','fill'],keys:['text','fill']};
    try{
      var j=JSON.parse(lsGet(MATCH_LAST_KEY)||'{}')||{};
      if(j.dir==='to'||j.dir==='from') v.dir=j.dir;
      if(typeof j.multi==='boolean') v.multi=j.multi;
      if(Array.isArray(j.what)) v.what=j.what.filter(function(k){
        return !!MATCH_FIELDS[k];});
      if(Array.isArray(j.keys)) v.keys=j.keys.filter(function(k){
        return CMP_LINKABLE.indexOf(k)>=0;});
      else if(Array.isArray(j.what)){
        v.keys=[];
        v.what.forEach(function(g){
          (MATCH_OLD_KEYS[g]||[]).forEach(function(k){
            if(v.keys.indexOf(k)<0) v.keys.push(k);});
        });
      }
    }catch(e){}
    return v;
  }
  function matchLastSet(k,val){
    var v=matchLast();v[k]=val;
    lsSet(MATCH_LAST_KEY,JSON.stringify(v),true);
  }
  /* the fields one click copies onto an object of this kind. A shape's,
     an arrow's or a drawing's colour is its LINE, so it goes with Fill
     and border there, and with Text style everywhere else. Copy look
     (Ctrl+Shift+C / V) pastes the same list. */
  /* `what` is the groups to copy. If omitted, it is the waiting match's
     own (Format painter carries text and fill without touching Match's
     remembered ticks), else what Match last had ticked. */
  function matchFieldsFor(kind,what){
    var out={};
    what=what||(matchArm&&matchArm.what)||matchLast().what;
    what.forEach(function(g){
      (MATCH_FIELDS[g]||[]).forEach(function(f){out[f]=1;});});
    if(kind==='rect'||kind==='arrow'||kind==='draw'){
      if(what.indexOf('fill')>=0) out.color=1; else delete out.color;
    }
    return out;
  }
  /* the button wears the state: pressed while a match waits, and its
     readout says which way the next click goes. Kept on screen while it
     is pressed, even with nothing selected -- changing slides clears the
     selection, and the button is what says the match is still waiting. */
  function matchBtnSync(){
    var b=$('#fmt-match'),w=$('#fmt-matchwrap');
    if(!b) return;
    var on=!!(matchArm&&!matchArm.what
      &&(matchArm.dir==='to'||matchArm.dir==='from'));
    if(b.getAttribute('aria-pressed')!==String(on))
      b.setAttribute('aria-pressed',String(on));
    b.classList.toggle('on',on);
    /* one way only, so the button says no direction of its own */
    var val=b.querySelector('.rbn-foldval');
    if(val) val.remove();
    b.classList.remove('has-val');
    b.title=on
      ?(!matchArm.idxs.length
        ?'Click the object to copy from, then the object to change'
        :matchArm.dir==='to'
        ?'The next object you click gives its look to “'+matchArm.name+'”'
        :'“'+matchArm.name+'” gives its look to the next object you click')
        +' (Esc to stop)'
      :'Give this look to the next object you click';
    if(on){
      if(w&&w.hidden) w.hidden=false;
      if(b.hidden) b.hidden=false;
      var c=$('#fmt-match-caret'); if(c&&c.hidden) c.hidden=false;
    }
    if(typeof paintBtnSync==='function') paintBtnSync();
  }
  /* the button: the next object clicked takes this look, or, pressed
     again, stop */
  function matchToggle(){
    if(matchArm&&!matchArm.what
       &&(matchArm.dir==='to'||matchArm.dir==='from')){
      cancelMatch();return;}
    if(matchArm) cancelMatch();
    armMatch('to');
  }
  /* What Match carries: Link's rows (lnkTypeGrid), for the objects in
     question, ticked as remembered. A change is kept for the next match
     and goes to the one waiting. */
  function matchKeysNow(){
    return (matchArm&&!matchArm.what&&matchArm.keys)||matchLast().keys;
  }
  function matchKeysGrid(m,objs){
    lnkTypeGrid(m,matchKeysNow,function(k,on){
      var ks=matchKeysNow().filter(function(x){return x!==k;});
      if(on) ks.push(k);
      matchLastSet('keys',ks);
      if(matchArm&&!matchArm.what) matchArm.keys=ks;
      matchDockSync();
    },objs,true,true);
  }
  /* the ticked rows in words, for the bar */
  function matchKeysSaid(){
    var ks=matchKeysNow(),names=[];
    LNK_TYPES.forEach(function(r){
      if(ks.indexOf(r[0])<0) return;
      names.push(r[3]?LNK_AXES[r[3]]+': '+r[1].toLowerCase():r[1]);
    });
    if(!names.length) return 'nothing yet';
    return names.length>2
      ?names.slice(0,2).join(', ')+' and '+(names.length-2)+' more'
      :names.join(', ');
  }
  /* Every "make these match" action lives here, named for what it does.
     Laying several objects out like a group needs two or more, so it is
     not offered for one.
     This is the caret's menu. The two directions arm at once and are
     remembered for the button; Multi-select and what is matched stay
     open, as the clone's choices do. */
  function matchMenuAt(btn){
    var old=$('#objmatch-menu'); if(old){overlayDrop(old);return;}
    var m=document.createElement('div');
    m.className='sh-menu match-menu cmp-menu cmp-pop';m.id='objmatch-menu';
    var L=matchLast();
    var s=pres.slides[cur],a0=s&&annotByIdx(s,selAnnot);
    var several=selIdxs().filter(function(i){
      return typeof i==='number';}).length>=2;
    /* a row that is only ticked (`stay`) leaves the menu up */
    function row(txt,tip,ic,fn,stay){
      var b=document.createElement('button');
      b.type='button';b.className='dbtn vw-opt';
      /* the icon is trusted bic() markup; the LABEL stays a text node */
      b.innerHTML=bic(ic)+' ';
      b.appendChild(document.createTextNode(txt));
      b.title=tip;
      b.addEventListener('click',function(e){
        e.stopPropagation();if(!stay) overlayDrop(m);fn();});
      m.appendChild(b);
      return b;
    }
    row('Copy this look to the next object',
      'Then click the object to change','swap',function(){armMatch('to');});
    row('Copy the next object’s look to this',
      'Then click the object to copy from','swap',function(){armMatch('from');});
    var many=row('Multi-select','Match every object you click, until Esc',
      'checklist',function(){
        var on=!matchLast().multi;
        matchLastSet('multi',on);
        if(matchArm) matchArm.multi=on;
        cmOn(many,on);
      },true);
    cmOn(many,L.multi);
    menuHead(m,'what is matched');
    matchKeysGrid(m,a0?[a0]:[]);
    menuHead(m,'more ways to match');
    var kind=a0?typeLabel(typeKeyOf(a0),false,a0):'object of this kind';
    row('Make every '+kind+' match this','Choose what to match and on which slides','inherit',
      function(){
        if(typeof window.SemDeckApplyDlg==='function')
          window.SemDeckApplyDlg();
      });
    if(several)
      row('Arrange these like a group you click','Copy the spacing of another group','group',function(){
          armMatch('layout');});
    row('Select objects like this on this slide','Choose by kind, style or colour',
      'objects',function(){openSelectByMenu(btn);});
    overlayMount(btn,m);               /* on the overlay stack */
  }
  function armMatch(dir,opts){
    opts=opts||{};
    if(typeof lnkPickOn==='function'&&lnkPickOn()) lnkPickCancel(true);
    var s=pres.slides[cur],idxs=selIdxs().filter(function(i){
      return (s&&s.annots||[])[i];});
    /* nothing selected: the first object clicked is the model */
    if(!idxs.length&&dir!=='layout'&&!opts.what) dir='to';
    else if(!idxs.length){
      toast('Select the object you want to match first');
      return;
    }
    /* 'to' pushes one look outwards, so it takes the primary selection —
       three models and one target is a question with no answer. 'from'
       genuinely wants the lot: several objects can all take one model. */
    if(dir==='to'&&idxs.length>1){
      idxs=[(typeof selAnnot==='number')?selAnnot:idxs[0]];
      /* and it alone stays outlined, so the slide shows which one it is */
      var lay=stage.querySelector('.annot-layer');
      if(lay) selectMany(lay,idxs);
    }
    if(dir==='layout'&&idxs.length<2){
      toast('Select two or more objects first');
      return;
    }
    var name=idxs.length?matchLabelOf(s,idxs[0]):'';
    if(idxs.length>1) name=idxs.length+' objects';
    matchArm={dir:dir,slide:cur,idxs:idxs,ids:matchIds(s,idxs),n:0,name:name,
      multi:dir!=='layout'&&(typeof opts.multi==='boolean'?opts.multi
        :matchLast().multi),
      what:opts.what||null,keys:opts.what?null:matchLast().keys};
    deckEl.classList.add('matching');
    syncMatchBar();matchBtnSync();miniSoon();
    if(!idxs.length)
      toast('Click the object to match from, then the object to change',6000);
    else if(dir==='to')
      toast(matchArm.multi
        ?'Click each object that should look like “'+name+'”. Esc stops'
        :'Click the object that should look like “'+name+'”, on any '
          +'slide',6000);
    else if(dir==='from')
      toast('Click the object that “'+name+'” should look like, on any '
        +'slide',6000);
  }
  /* What Match holds, by its own ids: slides and objects are numbered, and
     the numbers change as others are added, deleted or brought forward
     before the next click. matchFind puts the numbers right, and is false
     when one of them has gone. */
  function matchIds(s,idxs){
    /* (a copied slide's objects have the ids of the first one's) */
    ensureSids();
    var o=idxs.map(function(i){return ((s&&s.annots||[])[i]||{}).oid;});
    return o.length&&o.every(Boolean)?{sid:s.sid,o:o}:null;
  }
  function matchFind(){
    var h=matchArm.ids; if(!h) return true;
    return pres.slides.some(function(sl,si){
      if(!sl||sl.sid!==h.sid) return false;
      var at=h.o.map(function(o){
        for(var i=0;i<(sl.annots||[]).length;i++)
          if(sl.annots[i]&&sl.annots[i].oid===o) return i;
        return -1;});
      if(at.indexOf(-1)>=0) return false;
      matchArm.slide=si;matchArm.idxs=at;
      return true;
    });
  }
  function cancelMatch(){
    if(!matchArm) return;
    var n=matchArm.n;
    matchArm=null;
    deckEl.classList.remove('matching');
    syncMatchBar();matchBtnSync();miniSoon();
    var mo=$('#objmatch-dock-menu');if(mo) overlayDrop(mo);
    /* the button was kept on screen while it waited */
    if(typeof showFmt==='function') showFmt();
    if(n) toast(n+' object'+(n===1?'':'s')+' matched');
  }
  /* ---- Matching slides by pointing ----
     The slide to match can be picked from a menu that lists it by number
     and title, which is fastest when the number is known. This arms the
     pointing version: click a slide's thumbnail instead. It has the same
     shape as matchArm: same bar, same Esc, same running count, both
     directions.
       'from' this slide takes the layout of the thumbnail you click. One
              shot; a slide has one layout, so a second click would only
              undo the first.
       'to'   the thumbnails you click take this slide's layout. Stays
              armed, which is the one that scales. */
  var slideArm=null;
  function armSlideMatch(dir){
    if((pres.slides||[]).length<2){
      toast('Add another slide first');
      return;
    }
    ensureSids();
    slideArm={dir:dir,slide:cur,sid:pres.slides[cur].sid,n:0};
    deckEl.classList.add('matching','slide-matching');
    syncMatchBar();
    renderFilm();
  }
  /* the slide it started from, by its own id: numbers change as slides are
     moved, added or deleted. False when that slide has gone. */
  function slideArmFind(){
    return pres.slides.some(function(s,k){
      if(!s||s.sid!==slideArm.sid) return false;
      slideArm.slide=k;
      return true;
    });
  }
  function cancelSlideMatch(){
    if(!slideArm) return;
    var n=slideArm.n;
    slideArm=null;
    deckEl.classList.remove('matching','slide-matching');
    syncMatchBar();
    renderFilm();
    if(n) toast(n+' slide'+(n===1?'':'s')+' matched. Ctrl+Z undoes it');
  }
  /* ---- A match belongs to one presentation ----
     The editor is one long-lived IIFE, so these arms outlive a `pres`
     assignment unless the deck handoff clears them. A slide armed from
     deck A would otherwise make B's next thumbnail click call matchSlide
     with A's indexes. histReset is the one handoff every installed
     presentation uses, and it calls this quiet reset after assigning the
     new deck. There is no completion toast and no repaint of the old
     strip, because the new deck renders its own. */
  function matchDeckLeave(){
    matchArm=null;slideArm=null;
    deckEl.classList.remove('matching','slide-matching');
    var bar=$('#matchbar');if(bar) bar.hidden=true;
    var dock=$('#match-dock');if(dock) dock.hidden=true;
    var dlg=$('#ms-dlg');if(dlg) dlg.hidden=true;
    ['#match-menu','#objmatch-menu','#objmatch-dock-menu'].forEach(function(sel){
      var m=$(sel);if(m) overlayDrop(m);});
    if(typeof paintBtnSync==='function') paintBtnSync();
  }
  /* one click on one thumbnail. Returns true when it consumed the click,
     which is what stops the strip from also navigating to that slide. */
  function slideMatchHit(i){
    if(!slideArm) return false;
    if(!slideArmFind()){
      cancelSlideMatch();
      toast('The slide to match is no longer in this file');
      return true;
    }
    var from=(slideArm.dir==='from')?i:slideArm.slide;
    var to=(slideArm.dir==='from')?slideArm.slide:i;
    if(from===to){
      toast('That is the slide you started from');
      return true;
    }
    var r=matchSlide(from,to);
    if(!r) return true;
    if(!r.moved){
      toast('Nothing on those slides matched');
      return true;
    }
    slideArm.n+=1;
    markDirty();
    var note='Matched '+r.moved+' object'+(r.moved===1?'':'s')
      +' on slide '+(typeof slideNo==='function'?slideNo(to):to+1);
    if(r.missing.length)
      note+='. '+r.missing.length+' kind'
        +(r.missing.length===1?'':'s')+' had nothing to match';
    if(slideArm.dir==='from'){
      cancelSlideMatch();
      refresh();
      toast(note);
    } else {
      syncMatchBar();
      refresh();
      toast(note+'. Click more, or press Esc');
    }
    return true;
  }
  /* the copy loop, once: matchProp's rule (undefined on the model means
     delete on the target, a name is never deleted) over the wanted keys */
  function matchCopy(from,to,want){
    if(!from||!to||from===to) return false;
    from=shpAs(from,to);   /* a shape with words in it */
    MATCH_PROPS.forEach(function(p){
      if(want[p]) matchProp(from,to,p);
    });
    return true;
  }
  function matchHit(idx){
    if(!matchArm) return;
    if(!matchFind()){
      var lost=matchArm.name;
      cancelMatch();
      toast('“'+lost+'” is no longer in this file');
      return;
    }
    var s=pres.slides[cur];
    var hit=(s&&s.annots||[])[idx];
    var src=pres.slides[matchArm.slide];
    if(!hit||!src) return;
    var n=0;
    if(matchArm.dir==='layout'){
      /* A layout pattern needs the armed objects' rendered rectangles.
         The stage only contains the current slide, so matching elsewhere
         would apply their old array indexes to unrelated live objects.
         Keep the mode armed: going back to the named slide is the safe,
         predictable way to finish the gesture. */
      if(matchArm.slide!==cur){
        toast('Match layout works on one slide. Go back to slide '
          +slideNo(matchArm.slide));
        return;
      }
      /* the reference is the group (or the run) the clicked object is
         part of, and the selection is what gets tidied to match it */
      var layer2=stage.querySelector('.annot-layer');
      var ref=refGroupAt(layer2,s,idx);
      var pat=readPattern(layer2,s,ref);
      if(!pat){
        toast('Click an object that is in a row or group');
        return;
      }
      n=applyPattern(layer2,s,matchArm.idxs,pat);
      if(!n){toast('Nothing to lay out');return;}
      matchArm.n+=n;
      markDirty();refresh();
      cancelMatch();
      toast(n+' laid out like the '+pat.n+' you clicked');
      return;
    }
    /* armed with nothing selected, this is the model */
    if(!matchArm.idxs.length){
      matchArm.idxs=[idx];matchArm.slide=cur;matchArm.ids=matchIds(s,[idx]);
      matchArm.name=matchLabelOf(s,idx);
      var lay0=stage.querySelector('.annot-layer');
      if(lay0) selectMany(lay0,[idx]);
      syncMatchBar();matchBtnSync();
      toast('Now click the object that should match “'+matchArm.name+'”',
        6000);
      return;
    }
    if(matchArm.slide===cur&&matchArm.idxs.indexOf(idx)>=0){
      toast(matchArm.dir==='to'
        ?'That is “'+matchArm.name+'”. Click the object that should match it'
        :'That is “'+matchArm.name+'”. Click the object it should match');
      return;
    }
    /* one object takes another's ticked rows. Link's rows go as a link
       carries them (lnkApply); Paint style's are the clone's words. Only
       a real change counts. */
    var keys=matchArm.what?null:(matchArm.keys||[]);
    var one=function(msi,mi,M,tsi,ti,T){
      if(!M||!T||M===T) return;
      var was=JSON.stringify(T);
      if(keys) lnkApply({si:msi,i:mi,a:M},{si:tsi,i:ti,a:T},keys);
      else matchCopy(M,T,matchFieldsFor(T.k));
      if(JSON.stringify(T)!==was) n++;
    };
    if(matchArm.dir==='to'){
      var mi0=matchArm.idxs[0];
      /* the KIND of the thing being changed decides which properties are
         meaningful — pushing a text size onto a shape is a control that
         does nothing, and applyFieldsFor already knows that */
      one(matchArm.slide,mi0,(src.annots||[])[mi0],cur,idx,hit);
    } else {
      matchArm.idxs.forEach(function(i){
        one(cur,idx,hit,matchArm.slide,i,(src.annots||[])[i]);
      });
    }
    if(!n){
      toast(!keys?'Nothing changed: those already look alike'
        :!keys.length?'Tick what to match first'
        :'Nothing changed: the objects already match',5000);
      return;
    }
    matchArm.n+=n;
    markDirty();refresh();
    /* one click, one match, and the button comes back up, unless
       Multi-select is on, which keeps it pressed until it is pressed again
       or Esc is pressed */
    if(!matchArm.multi) cancelMatch();
    else {matchBtnSync();
      toast(matchArm.n+' matched. Click more, or press Esc');}
  }
  /* ---- Matching a layout, not a look -----------------------------------
     "Make these three look like the four above". Which is a
     third question, and none of the three neighbours above answers it:

       Match slide     copies a whole slide's arrangement, item for item.
       Match object    copies one object's properties onto another.
       Arrangements    apply a saved slide's shape.

     This one copies neither properties nor positions. It copies the
     pattern — the axis a group runs along, the edge or centre its
     members agree on, the rhythm of the gaps between them, and where the
     run starts. Nothing about size or colour travels: two rows can look
     alike in the only sense that matters here while holding completely
     different things, and the counts need not even match, which is why
     "these three" can be laid out like "those four".

     The cross-axis position is not copied. Adopting it would drop the
     selection on top of the reference; what is adopted is the RULE (tops
     agree / centres agree / bottoms agree), applied to where the
     selection already is, so it tidies into its own band.

     Gaps are taken as the median of the reference's gaps. One odd gap in
     a row of five is a mistake being copied, not a rhythm. */
  function patSpread(v){
    return Math.max.apply(null,v)-Math.min.apply(null,v);
  }
  function readPattern(layer,s,idxs){
    var rs=[];
    idxs.forEach(function(i){
      var r=annotTurnedPct(layer,s,i);
      if(r) rs.push(r);
    });
    if(rs.length<2) return null;
    /* the axis is whichever way the group actually runs */
    var cx=rs.map(function(r){return (r.l+r.r)/2;});
    var cy=rs.map(function(r){return (r.t+r.b)/2;});
    var horiz=patSpread(cx)>=patSpread(cy);
    rs.sort(function(p,q){return horiz?(p.l-q.l):(p.t-q.t);});
    var gaps=[];
    for(var k=1;k<rs.length;k++)
      gaps.push(horiz?(rs[k].l-rs[k-1].r):(rs[k].t-rs[k-1].b));
    gaps.sort(function(a,b){return a-b;});
    var gap=gaps[Math.floor(gaps.length/2)];
    /* which edge they agree on: the one they disagree about least */
    var near=rs.map(function(r){return horiz?r.t:r.l;});
    var mid=rs.map(function(r){
      return horiz?(r.t+r.b)/2:(r.l+r.r)/2;});
    var far=rs.map(function(r){return horiz?r.b:r.r;});
    var sn=patSpread(near),sm=patSpread(mid),sf=patSpread(far);
    var align=(sn<=sm&&sn<=sf)?'near':((sf<=sm)?'far':'mid');
    return {horiz:horiz,gap:gap,align:align,n:rs.length,
      start:horiz?rs[0].l:rs[0].t};
  }
  /* the value the TARGETS should agree on, read off where they are now
     by the reference's own rule — so they line up with each other, in
     their own band, rather than jumping onto the reference */
  function patCross(rs,pat){
    var v=rs.map(function(r){
      return pat.align==='near'?(pat.horiz?r.t:r.l)
        :pat.align==='far'?(pat.horiz?r.b:r.r)
        :(pat.horiz?(r.t+r.b)/2:(r.l+r.r)/2);});
    if(pat.align==='near') return Math.min.apply(null,v);
    if(pat.align==='far') return Math.max.apply(null,v);
    return v.reduce(function(a,b){return a+b;},0)/v.length;
  }
  function applyPattern(layer,s,idxs,pat){
    var rs=[];
    /* a pinned object is not moved by anything else on the canvas and is
       not moved by this either; nor is a line held at both ends */
    dropTiedCaptions(s,idxs.filter(function(i){
      var b=(s.annots||[])[i];
      return b&&!pinned(b)&&!lineHeld(s,b);})).forEach(function(i){
      var a=s.annots[i];
      var r=annotTurnedPct(layer,s,i);
      if(r) rs.push({i:i,a:a,r:r});
    });
    if(!rs.length) return 0;
    rs.sort(function(p,q){
      return pat.horiz?(p.r.l-q.r.l):(p.r.t-q.r.t);});
    var cross=patCross(rs.map(function(x){return x.r;}),pat);
    var pos=pat.start,n=0;
    rs.forEach(function(x){
      var len=pat.horiz?(x.r.r-x.r.l):(x.r.b-x.r.t);
      var da=pos-(pat.horiz?x.r.l:x.r.t);
      var now=pat.align==='near'?(pat.horiz?x.r.t:x.r.l)
        :pat.align==='far'?(pat.horiz?x.r.b:x.r.r)
        :(pat.horiz?(x.r.t+x.r.b)/2:(x.r.l+x.r.r)/2);
      var dc=cross-now;
      /* Deltas, never absolute coordinates. A turned object, an
         auto-sized text box and an aspect-fitted figure frame all answer
         with the outline they show, which is not a.x/a.y — so moving by the
         difference is the only arithmetic that is right for every kind
         (the same reason snapping works on the bounding box). */
      shiftAnnot(x.a,pat.horiz?da:dc,pat.horiz?dc:da);
      pos+=len+pat.gap;
      n++;
    });
    return n;
  }
  /* The reference group when one object is clicked. A real group wins.
     Otherwise it is the run the object belongs to: the items sharing its
     band, using the same "is this next to that" test as equal-gap
     snapping, so what looks like a row is read as one. */
  function bandMates(layer,s,idx,horiz){
    var r0=annotTurnedPct(layer,s,idx); if(!r0) return [];
    var out=[];
    (s.annots||[]).forEach(function(a,i){
      if(!a||a.hide||a.k==='arrow') return;
      var r=annotTurnedPct(layer,s,i); if(!r) return;
      if(i===idx){out.push(i);return;}
      /* ACROSS the run, they must overlap generously — enough that a
         person would call them the same row */
      var ov=horiz?(Math.min(r.b,r0.b)-Math.max(r.t,r0.t))
                  :(Math.min(r.r,r0.r)-Math.max(r.l,r0.l));
      var ext=horiz?Math.min(r.b-r.t,r0.b-r0.t)
                   :Math.min(r.r-r.l,r0.r-r0.l);
      if(!(ext>0&&ov>=ext*0.5)) return;
      /* Along the run, items must sit beside it rather than over it. A
         slide-wide background or the empty cell frame of a new slide
         overlaps every row's band and would otherwise be read as a member
         of all of them. */
      var al=horiz?(Math.min(r.r,r0.r)-Math.max(r.l,r0.l))
                  :(Math.min(r.b,r0.b)-Math.max(r.t,r0.t));
      var alen=horiz?Math.min(r.r-r.l,r0.r-r0.l)
                    :Math.min(r.b-r.t,r0.b-r0.t);
      if(al>alen*0.5) return;
      out.push(i);
    });
    return out;
  }
  function refGroupAt(layer,s,idx){
    var mem=groupMembers(s,idx);
    if(mem.length>1) return mem;
    var row=bandMates(layer,s,idx,true);
    var col=bandMates(layer,s,idx,false);
    return (row.length>=col.length?row:col);
  }
  function syncMatchBar(){
    matchDockSync();
    var bar=$('#matchbar'); if(!bar) return;
    /* not for a match of looks, either way; the pressed Match button
       shows that one is waiting */
    bar.hidden=!(matchArm&&matchArm.dir==='layout')&&!slideArm;
    if(slideArm){
      slideArmFind();
      var w0=$('#match-what');
      if(w0) w0.innerHTML=(slideArm.dir==='to')
        ? (bic('swap')+' Click the thumbnails that should be laid out '
          +'like <b>slide '+slideNo(slideArm.slide)+'</b>'
          +(slideArm.n?(', '+slideArm.n+' done'):''))
        : (bic('swap')+' Click the thumbnail whose layout <b>slide '
          +slideNo(slideArm.slide)+'</b> should take');
      return;
    }
    if(!matchArm) return;
    var w=$('#match-what');
    var src=pres.slides[matchArm.slide];
    var name=matchLabelOf(src,matchArm.idxs[0]);
    if(matchArm.idxs.length>1) name=matchArm.idxs.length+' objects';
    if(w&&matchArm.dir==='layout')
      w.innerHTML=bic('align')+' <b>'+esc(name)
        +'</b> will copy the layout (not the look) of the group you click';
  }
  /* ---- The Match bar ----
     While Match waits for a click, a bar over the tabs at the foot of the
     editor says what is being matched, and holds what is matched (Link's
     rows), which way it goes, Multi-select and Stop, so the choices can
     change mid-match. Built on first use. Paint style says itself on its
     own button and has no bar. */
  function matchDockSync(){
    var d=$('#match-dock');if(!d) return;
    var on=!!(matchArm&&!matchArm.what
      &&(matchArm.dir==='to'||matchArm.dir==='from'));
    if(d.hidden===on) d.hidden=!on;
    if(!on) return;
    if(!d.firstChild) matchDockBuild(d);
    var pick=!matchArm.idxs.length,nm='“'+matchArm.name+'”';
    var say=$('#md-say');
    say.textContent=pick
      ?'Match: click the object to match from, then the object to change'
      :matchArm.dir==='to'
      ?'Click '+(matchArm.multi?'each object':'the object')
        +' that should take the look of '+nm
      :nm+' takes the look of the next object you click';
    $('#md-keys-t').textContent='What is matched: '+matchKeysSaid();
    $('#md-swap').hidden=pick;
    $('#md-multi').checked=!!matchArm.multi;
  }
  function matchDockBuild(d){
    function btn(id,ic,txt,tip,fn){
      var b=document.createElement('button');
      b.type='button';b.className='dbtn';b.id=id;b.title=tip;
      b.innerHTML=bic(ic)+' ';
      var t=document.createElement('span');t.className='fmt-lbl';
      t.id=id+'-t';t.textContent=txt;b.appendChild(t);
      b.addEventListener('click',function(e){e.stopPropagation();fn(b);});
      d.appendChild(b);
      return b;
    }
    var say=document.createElement('span');
    say.className='md-say';say.id='md-say';d.appendChild(say);
    var k=btn('md-keys','tick','What is matched','Choose what to copy',function(b){
        var old=$('#objmatch-dock-menu'); if(old){overlayDrop(old);return;}
        var m=document.createElement('div');
        m.className='sh-menu match-menu cmp-menu cmp-pop';
        m.id='objmatch-dock-menu';
        menuHead(m,'what is matched');
        var src=matchArm&&pres.slides[matchArm.slide];
        matchKeysGrid(m,(src&&matchArm.idxs.length)
          ?[(src.annots||[])[matchArm.idxs[0]]]:[]);
        overlayMount(b,m);
      });
    k.setAttribute('aria-haspopup','true');
    k.setAttribute('aria-expanded','false');
    btn('md-swap','swap','Swap','Swap which object matches which',
      function(){
        if(!matchArm) return;
        /* for this match only: the button always goes one way */
        matchArm.dir=matchArm.dir==='to'?'from':'to';
        matchBtnSync();matchDockSync();
      });
    var lab=document.createElement('label');
    lab.className='find-ck match-ck';
    lab.title='Match more than one object';
    var ck=document.createElement('input');
    ck.type='checkbox';ck.id='md-multi';
    ck.addEventListener('change',function(){
      matchLastSet('multi',ck.checked);
      if(matchArm) matchArm.multi=ck.checked;
      matchDockSync();
    });
    lab.appendChild(ck);
    lab.appendChild(document.createTextNode(' Multi-select'));
    d.appendChild(lab);
    var sp=document.createElement('span');sp.className='deck-spring';
    d.appendChild(sp);
    btn('md-stop','stop','Stop','Stop matching (Esc)',function(){
      cancelMatch();});
  }
  (function(){
    var mc=$('#match-cancel');
    if(mc) mc.addEventListener('click',function(e){
      e.stopPropagation();cancelSlideMatch();cancelMatch();});
  })();
  (function(){
    /* both copies of the Layouts menu, so the same-named button does the
       same work on either tab */
    var hosts=['#hm-lay-tidy'].map(function(sel){
      return $(sel);}).filter(Boolean);
    if(!hosts.length) return;
    var host={querySelectorAll:function(q){
      var out=[];hosts.forEach(function(h){
        out=out.concat([].slice.call(h.querySelectorAll(q)));});
      return out;}};
    $$('[data-tidy]',host).forEach(function(b){
      b.addEventListener('click',function(e){
        e.stopPropagation();
        var s=pres.slides[cur]; if(!s) return;
        var lm=$('#lay-menu'); if(lm) overlayHide(lm);
        var id=b.getAttribute('data-tidy'),was=JSON.stringify(s.annots||[]);
        var n=arrangeSlide(s,stage.querySelector('.annot-layer'),
          arrangeOpts(id));
        /* nothing moved: no step of undo */
        if(n&&JSON.stringify(s.annots||[])===was) n=0;
        if(n){markDirty();refresh();}
        toast(spacedSay(id,n));
      });
    });
  })();
  /* Reading order, computed once for everyone who needs it. The array is
     draw order, which is not a sequence: a caption drawn first would
     animate first and be Figure 1. A 4% band counts as the same line, so a
     row of items reads across before the next row down. Figure numbering
     needs the same order as animation, so both use this one function. */
  function orderedIdx(s2){
    var base=(s2.annots||[])
      .map(function(a,i){return {a:a,i:i};})
      .filter(function(p2){return p2.a&&!p2.a.hide;})
      .sort(function(p2,q2){
        var ay=(p2.a.k==='arrow')?Math.min(p2.a.y1,p2.a.y2):(p2.a.y||0);
        var by=(q2.a.k==='arrow')?Math.min(q2.a.y1,q2.a.y2):(q2.a.y||0);
        var ax=(p2.a.k==='arrow')?Math.min(p2.a.x1,p2.a.x2):(p2.a.x||0);
        var bx=(q2.a.k==='arrow')?Math.min(q2.a.x1,q2.a.x2):(q2.a.x||0);
        return Math.abs(ay-by)>4?(ay-by):(ax-bx);
      })
      .map(function(p2){return p2.i;});
    /* The authored order. `s2.rord` is a list of oids, first to last,
       written by the Reading order panel; if absent the sweep above is
       the answer. It is resolved here so builds, figure numbers, flip
       matching, the review export and its heading all inherit it from the
       one function they call.
       Objects the list does not name (added after the order was set, or
       unhidden since) read last, in sweep order among themselves. A listed
       oid that no longer exists is ignored.
       DOM order stays storage order on purpose: the annots array is
       z-order (Bring forward is a splice), and reading order must not
       reshuffle what overlaps what. */
    var rord=s2.rord;
    if(!Array.isArray(rord)||!rord.length) return base;
    var pos={};
    rord.forEach(function(id,n2){
      if(typeof id==='string'&&!(id in pos)) pos[id]=n2;});
    var ranked=[],rest=[];
    base.forEach(function(i){
      var a=(s2.annots||[])[i];
      var r=(a&&a.oid!=null)?pos[a.oid]:undefined;
      if(r!=null) ranked.push({i:i,r:r}); else rest.push(i);
    });
    ranked.sort(function(x,y){return x.r-y.r;});
    return ranked.map(function(x){return x.i;}).concat(rest);
  }
  /* ---- Where this figure came from ----
     A frame names a card by anchor, chains.py computes the lineage at
     parse time, the trace view draws it, and the deck keeps a saved copy
     of every placed card. This section links a frame on a slide to all of
     that.

     Staleness. The format has no timestamp on a card or an embedded
     snapshot, so staleness is not judged by date. Instead the live card
     and the deck's saved copy are compared: a stale snapshot is one that
     differs. If the notebook is not open there is nothing to compare
     against, and the pane says so.

     Re-sync takes the live version for one figure. A frame resolves its
     content by ref at render time, so a re-executed notebook shows
     through when reopened; re-sync replaces the deck's saved copy and
     leaves position, crop and size alone, since those live on the
     annotation, not the snapshot. The renderer never executes anything:
     the user re-runs the notebook. */
  /* Which reference this object is showing. A placed cell has one; a flip
     book has one per frame and shows the frame it is on. isFigure counts a
     flip book as a figure, the save path treats its frames as refs like a
     placed cell, and figure numbering numbers it, so provenance has to
     answer for it too. */
  function provRef(a){
    if(!a) return '';
    if(a.k==='cell') return a.ref||'';
    /* a chart made from a table card keeps the card's ref, so every
       "does this have a source" check says yes for it */
    if(a.k==='chart') return a.ref||'';
    if(a.k==='flip'){
      var fr=flipFrames(a),sel=fr[a.at||0]||fr[0];
      return (sel&&sel.ref)||'';
    }
    return '';
  }
  /* Every source this annotation has, not just the one on show. provRef
     answers for a flip book with whichever page `a.at` is on, so Update
     figures on a multi-page book would refresh one page and leave the
     others stale. embedIfAbsent also keeps pixels for one page only. */
  function provRefs(a){
    if(!a) return [];
    if(a.k==='flip'){
      var out=[];
      flipFrames(a).forEach(function(f){
        if(f&&f.ref&&out.indexOf(f.ref)<0) out.push(f.ref);});
      return out;
    }
    var r=provRef(a);
    return r?[r]:[];
  }
  function provOf(a){
    var ref=provRef(a);
    if(!ref) return null;
    /* the notebook's own cell, whichever version of it the ref is */
    var pr0=splitRef(ref),tab0=pr0[0]?nbTabOf(pr0[0]):'';
    var live=pr0[0]?ITEMS[nsKey(pr0[0],pr0[1])]||null:null;
    if(!live&&!pr0[0]){
      for(var i=0;i<APP.order.length;i++){
        var k=nsKey(APP.order[i],pr0[1]);
        if(ITEMS[k]){live=ITEMS[k];break;}
      }
    }
    /* the card of the tab holding the notebook's newest version (nbTabOf);
       the ref itself keeps the notebook's own name */
    if(tab0&&tab0!==pr0[0]) live=ITEMS[nsKey(tab0,pr0[1])]||null;
    var saved=embFor(ref)||null;
    var it=resolveRef(ref);
    /* the tab read from is open but unloaded (asleep: its page was let go).
       `asleep` and its key are answered by provState before "not open" */
    var tabA=tab0||pr0[0],shA=tabA&&APP.shells&&APP.shells[tabA];
    return {live:live,saved:saved,it:it,ref:ref,
      asleep:(shA&&shA.asleep)?tabA:''};
  }
  /* Every figure in the deck whose notebook has moved on. provState answers
     for one annotation only, so this gives a deck-wide staleness list and
     update. */
  /* `only` is a slide index, or undefined/-1 for the whole deck. */
  function staleFigures(only){
    var out=[];
    (pres.slides||[]).forEach(function(sl,si){
      if(only>=0&&si!==only) return;
      (sl.annots||[]).forEach(function(a,ai){
        if(!a||a.hide) return;
        /* A native chart keeps its source in the annotation rather than
           EMBED. Ask the chart for a non-mutating candidate so it joins
           the same approval window instead of changing before the
           snapshots are shown. */
        if(a.k==='chart'){
          if(slideReadOnly(sl)) return;
          if(typeof chartSourceVersion==='function'&&chartSourceVersion(a))
            out.push({si:si,ai:ai,a:a,st:'stale',ref:a.ref});
          return;
        }
        /* one entry per source, so a refresh covers every page of a flip
           book */
        provRefs(a).forEach(function(ref){
          var st=provState(provOf({k:'cell',ref:ref}));
          if(st==='stale'||st==='nosaved')
            out.push({si:si,ai:ai,a:a,st:st,ref:ref});
        });
      });
    });
    return out;
  }
  /* every source stem a placed frame points at, whatever kind of file it
     is; provRef answers "does this annot have a source" for cells and flip
     frames alike */
  function refSourceStems(only){
    var stems={};
    (pres.slides||[]).forEach(function(sl,si){
      if(only>=0&&si!==only) return;
      (sl.annots||[]).forEach(function(a){
        var ref=a&&provRef(a); if(!ref) return;
        var pr=splitRef(normRef(ref)||String(ref||''));
        if(pr[0]) stems[pr[0]]=1;
        if(a.k==='flip'&&Array.isArray(a.frames))
          a.frames.forEach(function(f){
            if(!f||!f.ref) return;
            var fr=splitRef(normRef(f.ref)||String(f.ref||''));
            if(fr[0]) stems[fr[0]]=1;
          });
      });
    });
    return Object.keys(stems);
  }
  /* The stem in a provenance ref is a display identity, not a path. The
     path is kept on the placed annotation beside it so a closed notebook
     can be reopened for an explicit refresh. */
  function refSourcePaths(only){
    var paths={};
    (pres.slides||[]).forEach(function(sl,si){
      if(only>=0&&si!==only) return;
      (sl.annots||[]).forEach(function(a){
        function add(ref,holder){
          if(!ref||!holder||!holder.nbpath) return;
          var pr=splitRef(normRef(ref)||String(ref||''));
          if(pr[0]&&!paths[pr[0]]) paths[pr[0]]=String(holder.nbpath);
        }
        if(a&&a.k==='flip'){
          flipFrames(a).forEach(function(f){add(f&&f.ref,f);});
        } else if(a){
          add(provRef(a),a);
        }
      });
    });
    return paths;
  }
  /* The toast, and it has to be true in all four outcomes (JVR-01):
     everything current, some updated, some failed, all failed. The
     failure clause comes first and NAMES the sources, because "6
     figures updated" sitting beside a source that was never read is
     exactly the sentence that misleads — and because "a source" with no
     name is not enough to go and look at. `read` is how many sources
     the disk actually gave back, `bad` the stems whose read threw, `n`
     the figures updated, `tried` how many stale ones were found. Note
     what is not claimed when anything failed: "every figure matches its
     source" is narrowed to "the sources that could be read", and with
     nothing read at all it becomes "nothing was checked against disk". */
  /* A figure taken from a source that could not be read again is reported
     by updSays alone, for both the Check pane and Home > Update. This
     sentence is for a run with nothing more to say. */
  function resyncMsg(read,bad,n,tried){
    var fail=bad.length?('Could not read '+bad.length+' source'
      +(bad.length===1?'':'s')+': '+bad.join(', ')):'';
    var rest;
    if(n) rest=n+' figure'+(n===1?'':'s')+' updated from '
      +(n===1?'its source':'their sources');
    else if(tried) rest='Could not read the figures. Are their notebooks open?';
    else if(fail) rest=read
      ?('The '+read+' source'+(read===1?'':'s')
        +' that could be read already match')
      :'Nothing was checked against disk';
    else rest=read
      ?('Re-read '+read+' source'+(read===1?'':'s')
        +'. Every figure already matches')
      :'Every figure in this file already matches its source';
    return fail?(fail+'. '+rest):rest;
  }
  /* `only` limits it to one slide. `quiet` leaves the reporting to the
     merged action, which has a picture half to report as well and only
     one #deck-toast to report in. Both default to reporting. */
  function resyncAllFigures(only,quiet){
    /* One action. Each referenced tab reloads in place from disk, then the
       comparison runs against what the disk says. Web mode skips the reload
       where the browser left no handle to re-read a file with
       (APP.reloadTab, localRead). */
    var sourcePaths=refSourcePaths(only);
    /* A notebook open in two tabs, or a closed tab's notebook open in
       another, is read and compared in the tab holding its newest version
       (nbTabOf, held fixed for the run: updFrom). Each tab is read once,
       however many slide names lead to it. Newest is ranked by each tab's
       file saved time now (APP.nbDiskTimes, read without parsing). */
    var stems=refSourceStems(only),used=[],asRead=[],tabs=[];
    var disk=(APP&&typeof APP.nbDiskTimes==='function')
      ?APP.nbDiskTimes(stems):null;
    return Promise.resolve(disk).then(null,function(){return null;})
    .then(function(dt){
      used=updFromSet(stems,sourcePaths,dt,true);
      stems.forEach(function(s0){
        var st=updFrom[s0]||s0;
        if(tabs.indexOf(st)<0) tabs.push(st);
      });
      return Promise.all(tabs.map(function(st){
        return (APP.reloadTab?APP.reloadTab(st,sourcePaths[st])
          :Promise.resolve({stem:st,ok:false,reason:'notapp'}));
      }));
    }).then(function(res){
      /* a notebook opened from this computer that the browser cannot read
         again (no file handle, or no permission) is compared as last read,
         and reported as such, never as "matches" */
      res.forEach(function(r){
        if(r&&(r.reason==='nohandle'||r.reason==='noperm'))
          asRead.push({stem:r.stem,file:updFileOf(r.stem,sourcePaths),
            reason:r.reason});
      });
      /* What the disk actually said. A failed read must not be counted
         like a declined URL: if every read threw, the saved copies would be
         compared against the same cached cards they came from and reported
         as matching. Only reason 'failed' is a failure; 'notapp', 'url' and
         'closed' are declines and stay silent. */
      var reread=0,bad=[];
      res.forEach(function(r){
        if(!r) return;
        if(r.ok){reread++;return;}
        if(r.reason==='failed') bad.push(r.stem);
      });
      /* a failed read of a file from this computer is named by its file,
         with how to read it again (updNote) */
      var badAt=bad.map(function(st){
        var sh=APP.shells[st];
        return {stem:st,file:updFileOf(st,sourcePaths),
          local:APP.mode==='web'&&!!(sh&&sh.local)};
      });
      /* in the desktop app too: the file is named, not the tab's key */
      var badNames=badAt.map(function(x){return x.file||x.stem;});
      /* what Source freshness says until a read succeeds */
      res.forEach(function(r){if(r&&r.ok) delete updUnread[r.stem];});
      badAt.forEach(function(x){updUnread[x.stem]=x.file||x.stem;});
      /* the chosen tab, whose read failed, stays the tab every action reads
         those figures from until it is read (updHold) */
      updHold(stems,bad,used);
      /* what could not be compared at all (a tab that is not open, a cell
         a tab no longer has, a source not read) is reported rather than
         called a match. updSeen counts the figures that were compared. */
      var seen=updSeen(only,tabs,sourcePaths,bad);
      function out(o){
        o.reread=reread;o.bad=bad;o.badAt=badAt;o.used=used;
        o.asRead=asRead;
        o.closed=seen.closed;o.gone=seen.gone;o.compared=seen.compared;
        o.cmp=seen.cmp;o.sleeping=seen.sleeping;
        return o;
      }
      var list=staleFigures(only);
      if(!list.length){
        var r0=out({n:0,tried:0}),said=updNote(r0);
        /* with nothing more to say than what was read and what failed, use
           resyncMsg. Otherwise use the sentence Home > Update gives
           (updSays), which names a failed read first and calls nothing
           from it a match. */
        if(!quiet&&(said||bad.length))
          toast(updSays(r0,null,'the presentation'),9000);
        else if(!quiet) toast(resyncMsg(reread,bad,0,0),0);
        return r0;
      }
      /* Re-reading sources is harmless; replacing the kept copies is not.
         The old and new renderings are shown side by side before this loop
         writes either EMBED or chart data. */
      /* the review names a source that could not be read again: what
         its column shows is the tab as Junoview last read the file */
      var unread={};
      badAt.forEach(function(x){unread[x.stem]=x.file||x.stem;});
      return reviewFigureUpdates(list,unread).then(function(accepted){
        if(!accepted){
          var rc=out({n:0,tried:list.length,cancelled:true});
          /* a source not read is named here too, as Home > Update names
             it */
          if(!quiet) toast(bad.length?updSays(rc,null,'the presentation')
            :'Kept the current figure copies',bad.length?9000:0);
          return rc;
        }
        /* each copy is taken from the tab compared (nbTabOf) under the
           figure's own ref, the notebook's name, so its live link, kept
           copy and Put them back are unaffected */
        var n=0,touched=[],old=0,hfrom=histEmbBegin();
        list.forEach(function(p){
          if(!resyncFigure(p.a,p.ref)) return;
          n++;
          if(p.a&&p.a.k==='chart') return;
          var k=embAt(p.ref||provRef(p.a));
          if(k&&touched.indexOf(k)<0) touched.push(k);
          var s0=splitRef(k||'')[0];
          if(s0&&unread[nbTabOf(s0)]) old++;
        });
      /* the whole update is one step of Ctrl+Z */
      if(touched.length) histEmbStep(touched,hfrom);
      /* `touched`: what Home > Update's own sentence offers to put back,
         as this action does */
      var r1=out({n:n,tried:list.length,old:old,touched:touched});
      var tail=updNote(r1);
      /* One sentence from both entry points. With a source not read, or
         more to say, the Check pane says what Home > Update says (updSays,
         for example "1 figure updated on the presentation from
         sea_ice.ipynb as Junoview last read the file."). With nothing
         more, resyncMsg. */
      var said1=(bad.length||tail)?updSays(r1,null,'the presentation')
        :resyncMsg(reread,badNames,n,list.length);
      /* This rewrites every stale figure in the deck at once, one step of
         Ctrl+Z (histEmbStep); the message announcing it also ends with
         the way back */
      if(!quiet){
        if(touched.length)
          toastUndo(said1,
            'Put the old figures back',
            function(){figsPutBack(touched);},bad.length?12000:9000);
        else toast(said1,(bad.length||tail)?7000:0);
      }
      return r1;
      });
    }).then(function(r){
      updFromClear();
      updPaneAgain();
      return r;
    },function(e){updFromClear();updPaneAgain();throw e;});
  }
  /* what putting figures back did (embRestore): how many, and which of
     them stopped following their notebook */
  function putBackSays(back){
    var n=back.n,u=back.unlinked;
    if(!n) return 'Nothing left to put back';
    return (n===1?'Figure':n+' figures')+' put back'+(!u?''
      :'. '+(u<n?u+(u===1?' figure is':' figures are')
        :n===1?'The figure is':'The figures are')
        +' no longer '+(u===1?'a live link':'live links'));
  }
  /* Puts back the copies that Update replaced (embRestore). Used by both
     the Check pane's Source freshness and Home > Update. The Check pane is
     redrawn afterwards so its count for a figure that is stale again is
     right. */
  function figsPutBack(touched){
    var back=embRestore(touched);
    /* embRestore unlinks what it restores, so a switch still reading "Live
       link" would turn the live link on when pressed. renderImgPane does
       nothing on a closed pane. */
    if(typeof imgPaneRefresh==='function') imgPaneRefresh();
    updPaneAgain();
    toast(putBackSays(back));
    return back;
  }
  /* redraws the Check pane, if open, with what this run found; its Source
     freshness row was drawn before the run */
  function updPaneAgain(){
    var rp=document.getElementById('reviewpane');
    if(rp&&!rp.hidden&&typeof renderReviewPane==='function')
      renderReviewPane();
    /* ...and Where the figure came from, whose words say whether the figure is
       in step with its notebook */
    var pp=document.getElementById('provpane');
    if(pp&&!pp.hidden) renderProvPane();
  }
  /* the sources the last Update could not read that the slides still
     name, by file (Source freshness, deck/00 renderReviewPane) */
  function updUnreadNames(){
    var want={},out=[];
    refSourceStems(-1).forEach(function(s){want[nbTabOf(s)]=1;want[s]=1;});
    Object.keys(updUnread).forEach(function(st){
      if(want[st]&&out.indexOf(updUnread[st])<0) out.push(updUnread[st]);});
    return out;
  }
  /* the unloaded tabs the slides' figures are read from (updSeen's
     `sleeping`), and how many figures each */
  function updAsleep(){
    return updSeen(-1,[],null,null).sleeping;
  }
  /* Update's tabs. For each source stem, the open tab holding the newest
     version of its notebook (app.js nbNewestOf), held fixed for the run
     (updFrom): another tab of the same notebook, the tab a closed tab's
     notebook is open in, or the slides' own tab. What Update reports for
     each choice (another tab used, or a notebook open in more than one)
     comes back as [{from, to, of, why, closed, file}] (updUsed, which the
     review also reads). */
  /* `fresh` is Update's own run: the tabs are ranked again, with the
     disk's times. Every other entry point keeps a choice whose read failed
     (updHeld, updHold). */
  function updFromSet(stems,paths,disk,fresh){
    updFromClear();
    var used=updUsed;
    if(!(APP&&typeof APP.nbNewest==='function')) return used;
    (stems||[]).forEach(function(st){
      var h=!fresh&&updHeldOf(st);
      if(h){updFrom[st]=h.to;if(h.u) used.push(h.u);return;}
      var w=APP.nbNewest(st,disk);
      if(!w||!w.stem||!APP.shells[w.stem]) return;
      /* every choice is held, including the slides' own tab. Otherwise the
         disk's times could pick one tab, its read fail, and other entry
         points (ranking without those times) read a different tab while
         the sentence named the first. */
      updFrom[st]=w.stem;
      /* answered through the file its figures came from (a key from
         another session, `via` 'file'): the tab used is reported only when
         the notebook is open in more than one, and never as "the tab
         sea_ice-2 is closed", a key this session never had */
      var byFile=w.via==='file';
      if(w.of>1||(w.stem!==st&&!byFile))
        used.push({from:st,to:w.stem,of:w.of,why:w.why||'',
          closed:!APP.shells[st]&&!byFile,file:updFileOf(w.stem,paths)});
    });
    return used;
  }
  function updFromClear(){
    Object.keys(updFrom).forEach(function(k){delete updFrom[k];});
    updUsed=[];
    cardElMemo.clear();
  }
  /* The choice kept after a failed read. If Update ranks the slides' own
     tab first by the disk's times and cannot read it, the choice must not
     be dropped when the run ends: the badge, Source freshness's count and
     a figure's own Refresh rank without those times and would compare
     against an older tab. Each source whose chosen tab could not be read is
     held to that tab (and what Update said of the choice) until a read of
     it succeeds: updUnread, which a later Update and the tab's own Reload
     clear. */
  function updHold(stems,bad,used){
    (stems||[]).forEach(function(s0){
      delete updHeld[s0];
      var t=updFrom[s0];
      if(!t||(bad||[]).indexOf(t)<0) return;
      updHeld[s0]={to:t,u:(used||[]).filter(function(u){
        return u.from===s0;})[0]||null};
    });
  }
  function updHeldOf(st){
    var h=updHeld[st];
    return (h&&APP.shells[h.to]&&updUnread[h.to])?h:null;
  }
  /* the file a tab holds, by name: the open tab's own, else the file
     the placed figure remembers its notebook by (nbpath) */
  function updFileOf(st,paths){
    var n=(APP&&typeof APP.nbFileName==='function')?APP.nbFileName(st):'';
    if(!n&&paths&&paths[st]) n=String(paths[st]).split(/[\\\/]/).pop();
    return n||'';
  }
  /* What Update could not compare. `tabs` are the tabs it read (after
     updFrom): one that is not open is `closed` (its figures show their
     kept copies and nothing was compared). `gone` counts, for each open
     tab, the placed figures that name a cell the tab no longer has.
     `compared` is how many tabs were open to compare with. `cmp` is how
     many placed figures were compared: not one whose tab is closed, whose
     cell is gone, or whose source could not be read (`bad`), so Update's
     sentence never says "every figure" of fewer. */
  /* `sleeping`: for each open tab that is unloaded (its page let go,
     nothing on it to compare), how many placed figures name it. Those
     figures were not compared, so they are not counted in `cmp`. */
  function updSeen(only,tabs,paths,bad){
    var closed=[],gone={},compared=0,cmp=0,sleeping={};
    (tabs||[]).forEach(function(st){
      if(APP.shells[st]) compared++;
      else closed.push({stem:st,file:updFileOf(st,paths)});
    });
    (pres.slides||[]).forEach(function(sl,si){
      if(only>=0&&si!==only) return;
      (sl.annots||[]).forEach(function(a){
        if(!a||a.hide) return;
        provRefs(a).forEach(function(ref){
          var pr=splitRef(normRef(ref)||String(ref||''));
          if(!pr[0]) return;
          var st=nbTabOf(pr[0]),sh=APP.shells[st];
          if(!sh||(bad&&bad.indexOf(st)>=0)) return;
          if(sh.asleep){sleeping[st]=(sleeping[st]||0)+1;return;}
          if(!ITEMS[nsKey(st,pr[1])]){
            gone[st]=(gone[st]||0)+1;return;}
          cmp++;
        });
      });
    });
    function list(m){
      return Object.keys(m).map(function(k){return {stem:k,n:m[k]};});}
    return {closed:closed,compared:compared,cmp:cmp,gone:list(gone),
      sleeping:list(sleeping)};
  }
  /* Why Update used the tab u.to, in words (u from updFromSet; its `why`
     from app.js nbNewestOf, whose nbWhySays says the same when the second
     tab opens). "The newest" is said only where a file's saved time, or a
     link read again with changed figures, shows it. A file from this
     computer chosen before a link is described as that. */
  function updWhy(u){
    var fl=u.file||u.from;
    if(u.why==='file') return ', which holds '+fl+' from this computer, '
      +'not '+(u.of===2?'the tab':'a tab')+' that reads a link';
    if(u.why==='same') return ', the tab the slides name: nothing shows '
      +'which of the '+u.of+' tabs of '+fl+' holds the newer version';
    return ', the newest of the '+u.of+' tabs of '+fl;
  }
  /* the same, in the few words the "as last read" sentence has room for */
  function updWhyShort(u){
    return u.why==='file'?'the tab from this computer, not the link'
      :u.why==='same'?'the tab the slides name, of '+u.of+' tabs'
      :'the newest of '+u.of+' tabs';
  }
  /* every tab compared was compared as Junoview last read it -- and
     some figure was (updSays opens with that file then) */
  function updAsReadAll(f){
    var n=(f.asRead||[]).length,bad=(f.bad||[]).length;
    if(bad||(f.closed||[]).length||(f.gone||[]).length
       ||(f.sleeping||[]).length){
      if(!(+f.cmp)) return false;
    }
    return !f.tried&&!!f.compared&&n>0&&n>=f.compared-bad;
  }
  /* the sentences after Update: which tab each notebook was compared in,
     how to compare a notebook this browser cannot read again by itself
     (choose the file again, or allow reading it where reading was
     refused), which notebook is not open, and which figures name a cell
     their tab no longer has */
  function updNote(f){
    f=f||{};
    var out=[],read={};
    /* a file from this computer that could not be read (moved, deleted,
       unreadable): says how to read it again */
    (f.badAt||[]).forEach(function(x){
      if(x&&x.local) out.push('Press Info › Reload in the tab '+x.stem
        +' to read '+(x.file||x.stem)+' again, then Update');
    });
    (f.asRead||[]).forEach(function(x){read[x.stem]=1;});
    var head=updAsReadAll(f);
    (f.used||[]).forEach(function(u){
      /* the "as last read" sentence already names this tab */
      if(head&&read[u.to]&&!u.closed) return;
      /* nothing was compared with a tab whose file could not be read; the
         Reload sentence above names it */
      if((f.bad||[]).indexOf(u.to)>=0) return;
      out.push(u.closed
        ?'The tab '+u.from+' is closed, so the slides were compared with '
          +'the tab '+u.to+', which holds '+(u.file||u.to)
        :'Compared with the tab '+u.to+updWhy(u));
    });
    if(!f.tried) (f.asRead||[]).forEach(function(x){
      out.push('To compare with a re-run, press Info › Reload in the tab '
        +x.stem+(x.reason==='noperm'?' and allow reading ':' and choose ')
        +(x.file||x.stem)+', then Update');
    });
    /* named by its file where that is known, since a tab's key is a name
       for one session only */
    (f.closed||[]).forEach(function(x){
      out.push('The notebook '+(x.file||x.stem)+' is not open: open '
        +(x.file||'the notebook again')+', then Update');
    });
    (f.gone||[]).forEach(function(g){
      out.push(g.n===1
        ?'One figure names a cell the tab '+g.stem+' no longer has, so '
          +'that figure keeps its saved copy'
        :g.n+' figures name cells the tab '+g.stem+' no longer has, so '
          +'those figures keep their saved copies');
    });
    /* a tab unloaded to save memory has no cards to compare */
    (f.sleeping||[]).forEach(function(g){
      out.push('The tab '+g.stem+' is unloaded, so '+(g.n===1
        ?'one figure was':g.n+' figures were')+' not compared: open the '
        +'tab '+g.stem+', then Update');
    });
    return out.join('. ');
  }
  window.SemDeckStaleFigures=staleFigures;   /* test hook */
  /* every source ref the slides name (test hook: after Update the figures
     still name the notebook's own tab, never a second tab's key that only
     this session gives it) */
  window.SemDeckFigureRefs=function(){
    var out=[];
    (pres.slides||[]).forEach(function(sl){
      (sl.annots||[]).forEach(function(a){
        provRefs(a).forEach(function(r){out.push(r);});});});
    return out;
  };
  /* the only staleness question this format can answer honestly: does
     the deck's saved copy still say what the notebook says? */
  function provState(p){
    if(!p) return 'none';
    if(!p.live&&!p.saved) return 'missing';
    /* open but unloaded: nothing on its page to compare */
    if(p.asleep) return 'asleep';
    if(!p.live) return 'nolive';
    if(!p.saved) return 'nosaved';
    var a=liveCardHtml(p.ref),b=(p.saved&&p.saved.html)||'';
    if(!a) return 'nolive';
    return sameCardHtml(a,b)?'same':'stale';   /* MathJax-neutral */
  }
  /* the LIVE card's body, in exactly the shape the save path captures
     it (cloneBody(...).outerHTML) — so "has the notebook moved on" is a
     comparison of like with like, not of one rendering against another.

     cloneBody falls back to the deck's own copy when the notebook is
     shut, which would make every figure look permanently in step. So
     the presence of a real card is checked first, and no card means no
     answer rather than a wrong one. */
  function liveCardHtml(ref){
    try{
      if(!cardEl(ref)) return '';
      var b=cloneBody(ref,1);      /* the notebook's answer */
      return b?b.outerHTML:'';
    }catch(e){return '';}
  }
  /* The decision before the write. This native dialog shows the exact saved
     and live bodies (or the two chart drawings) side by side, and resolves
     true only from the worded acceptance button. Escape, the backdrop and
     Keep current all decline.

     It is built on demand because it holds live figure DOM, often
     megabytes, which should not be kept after the choice. */
  /* The line under the review's title says what the right column is, from
     the same map as the columns' captions (`stale`, tab -> file): "the
     source now", or the notebook as Junoview last read a file that could
     not be read again. `tabs` are each row's tab. */
  function figReviewNote(tabs,stale){
    var files=[],now=0;
    (tabs||[]).forEach(function(t){
      var f=t&&stale&&stale[t];
      if(!f) now++;
      else if(files.indexOf(f)<0) files.push(f);
    });
    var keep=' Position, size and crop stay unchanged.';
    if(!files.length) return 'Left: saved in this file. Right: the '
      +'source now.'+keep;
    var nm=files.length===1?files[0]
      :files.slice(0,-1).join(', ')+' and '+files[files.length-1];
    return 'Left: saved in this file. Right: '+(now
      ?'the source now, or for '+nm+', the notebook as Junoview last read '
        +(files.length===1?'the file':'the files')
      :'the notebook as Junoview last read '+nm)+'.'+keep;
  }
  /* The files that show the same kept copy share it, so a new version of
     it is a new version in each: their names, for the question asked
     first. A draft is read only when its text has the figure's name. */
  function figAlsoIn(refs){
    /* (a live link's copy is its own file's: embAt) */
    var out=[],here=pres.name,want=refs.filter(function(r){
      return !refIsLive(r);}).map(function(r){
        return JSON.stringify(embAt(r));});
    function shows(p){
      return embRefsOf(p).some(function(r){
        return !(p.live&&p.live[r])
          &&want.indexOf(JSON.stringify(embAt(r)))>=0;});
    }
    draftNames().forEach(function(nm){
      var raw=nm===here?'':String(draftGet(nm)||'');
      if(raw&&want.some(function(w){return raw.indexOf(w)>=0;})
         &&shows(loadDraft(nm)||{})) out.push(nm);
    });
    projectPres.forEach(function(p){
      if(p&&p.name!==here&&out.indexOf(p.name)<0&&shows(p)) out.push(p.name);
    });
    return out;
  }
  function figAlsoSays(names,n){
    if(!names.length) return '';
    var q=names.slice(0,3).map(function(x){return '\u201c'+x+'\u201d';}),
      more=names.length-q.length,many=names.length>1;
    if(more) q.push(more+' more');
    return ' '+(q.length>1?q.slice(0,-1).join(', ')+' and '+q[q.length-1]
      :q[0])+(many?' show ':' shows ')+(n===1?'this figure':'these figures')
      +' too and '+(many?'change':'changes')+' with '
      +(n===1?'the new version.':'the new versions.');
  }
  /* `unread` (Update): tab -> file, for each source that could not be read
     again. Its column is the tab as Junoview last read the file, never
     "Source now". */
  function reviewFigureUpdates(list,unread){
    unread=unread||{};
    var rows=[],stale={};
    (list||[]).forEach(function(p){
      if(!p||!p.a) return;
      if(p.a.k==='chart'){
        var newer=(typeof chartSourceVersion==='function')
          ?chartSourceVersion(p.a):null;
        if(newer) rows.push({p:p,old:p.a,newer:newer,chart:true});
        return;
      }
      var live=liveCardHtml(p.ref),saved=embFor(p.ref);
      if(!live||sameCardHtml(saved&&saved.html,live)) return;
      rows.push({p:p,old:saved&&saved.html||'',newer:live,chart:false});
    });
    if(!rows.length) return Promise.resolve(false);
    return new Promise(function(done){
      var dlg=document.createElement('dialog');
      dlg.className='fig-review';
      var head=document.createElement('div');head.className='fig-review-h';
      var title=document.createElement('div');title.className='fig-review-t';
      title.id='fig-review-title';dlg.setAttribute('aria-labelledby',title.id);
      title.textContent=rows.length===1?'Review figure update'
        :'Review '+rows.length+' figure updates';
      head.appendChild(title);
      var sub=document.createElement('div');sub.className='fig-review-sub';
      sub.textContent='Nothing changes until you use the new version.';
      /* which tab the new versions come from, when it is not the tab the
         slides name, and why that tab (updWhy) */
      var from=updUsed.filter(function(u){return u.to!==u.from;})
        .map(function(u){
        return (rows.length===1?'The new version is':'The new versions are')
          +' from the tab '+u.to+(u.closed?', which holds '
            +(u.file||u.from)+' (the tab '+u.from+' is closed)'
            :updWhy(u))+'.';}).join(' ');
      if(from) sub.textContent+=' '+from;
      /* which sources were not read again, by file */
      rows.forEach(function(r){
        var pr=splitRef(r.p.ref||''),t=pr[0]?nbTabOf(pr[0]):'';
        if(t&&unread[t]) stale[t]=unread[t];
      });
      Object.keys(stale).forEach(function(t){
        sub.textContent+=' '+stale[t]+' could not be read again, so this shows tab '+t
          +' as last read.';
      });
      head.appendChild(sub);
      var keep=document.createElement('button');
      keep.type='button';keep.className='dbtn';
      keep.innerHTML=bic('none')+' Keep current';head.appendChild(keep);
      var use=document.createElement('button');
      use.type='button';use.className='dbtn primary';
      use.innerHTML=bic('reload')+' Use '+(rows.length===1
        ?'new version':('all '+rows.length+' new versions'));
      head.appendChild(use);dlg.appendChild(head);
      var intro=document.createElement('div');intro.className='fig-review-note';
      intro.textContent=figReviewNote(rows.map(function(r){
        var pr=splitRef(r.p.ref||'');return pr[0]?nbTabOf(pr[0]):'';}),
        stale);
      var shared=rows.filter(function(r){return !r.chart;}).map(function(r){
        return r.p.ref;});
      if(shared.length&&typeof draftNames==='function')
        intro.textContent+=figAlsoSays(figAlsoIn(shared),shared.length);
      dlg.appendChild(intro);
      var body=document.createElement('div');body.className='fig-review-list';
      function frame(label,node,empty){
        var col=document.createElement('div');col.className='fig-review-col';
        var cap=document.createElement('div');cap.className='fig-review-cap';
        cap.textContent=label;col.appendChild(cap);
        var box=document.createElement('div');box.className='fig-review-frame';
        if(node) box.appendChild(node);
        else {
          var miss=document.createElement('div');
          miss.className='fig-review-empty';miss.textContent=empty;
          box.appendChild(miss);
        }
        col.appendChild(box);return col;
      }
      rows.forEach(function(r){
        var item=document.createElement('section');
        item.className='fig-review-item';
        var lab=document.createElement('div');lab.className='fig-review-label';
        var pr=splitRef(r.p.ref||''),tb=pr[0]?nbTabOf(pr[0]):'';
        var it=pr[1]?resolveRef(r.p.ref):null;
        lab.textContent='Slide '+slideNoSay(r.p.si)+', '
          +(tb?tb+', ':'')+((it&&it.title)||pr[1]||'chart');
        var now=stale[tb]?'As Junoview last read '+stale[tb]:'Source now';
        item.appendChild(lab);
        var pair=document.createElement('div');pair.className='fig-review-pair';
        if(r.chart){
          pair.appendChild(frame('Saved in the file',chartSvg(r.old),''));
          pair.appendChild(frame(now,chartSvg(r.newer),''));
        } else {
          var part=r.p.a.k==='cell'?partOf(r.p.a):'figure';
          pair.appendChild(frame('Saved in the file',r.old
            ?framePartFromSnap(r.old,part):null,'No copy has been kept yet'));
          pair.appendChild(frame(now,
            framePartFromSnap(r.newer,part),'Nothing to show'));
        }
        item.appendChild(pair);body.appendChild(item);
      });
      dlg.appendChild(body);document.body.appendChild(dlg);
      var settled=false;
      function finish(ok){
        if(settled) return;settled=true;
        if(dlg.open) dlg.close();
        if(dlg.parentNode) dlg.parentNode.removeChild(dlg);
        done(ok);
      }
      keep.addEventListener('click',function(){finish(false);});
      use.addEventListener('click',function(){finish(true);});
      dlg.addEventListener('cancel',function(e){
        e.preventDefault();finish(false);});
      dlg.addEventListener('click',function(e){
        if(e.target!==dlg) return;
        var r=dlg.getBoundingClientRect();
        if(e.clientX<r.left||e.clientX>r.right
           ||e.clientY<r.top||e.clientY>r.bottom) finish(false);
      });
      dlg.showModal();
      if(typeof typeset==='function') typeset(dlg);
      /* a kept copy may hold a Plotly figure's numbers and no drawing */
      if(window.SemActivate) window.SemActivate(body,true);
      /* Enter must not accept a destructive update by accident. */
      keep.focus();
    });
  }
  /* One figure is compared with the tab Update would use. The Images
     panel's Refresh and the provenance pane's "Take the notebook's
     version" both go through updFromSet (the tab nbTabOf gives, held fixed
     while the question is up), so they agree with Home > Update. The copy
     is taken under the figure's own ref, and `used` says which tab it
     was. */
  /* The tab compared is also reported as Update reports it: `tab`;
     `unread` {stem, file, local} when the last Update could not read that
     tab's file (updUnread: the review's column is the tab as Junoview last
     read the file, never "Source now", and nothing was re-read); `asleep`,
     the tab's key when it is unloaded; `chart` for a chart. figOneSays
     words each. */
  function reviewOneFigure(a,ref){
    if(!a) return Promise.resolve({n:0,missing:true});
    var p={si:cur,ai:selAnnot,a:a,ref:ref||provRef(a)};
    var pr=splitRef(normRef(p.ref)||String(p.ref||''));
    var used=pr[0]?updFromSet([pr[0]]):[];
    var tab=pr[0]?nbTabOf(pr[0]):'',unread={},sh=tab&&APP.shells[tab];
    var x=tab&&updUnread[tab]?{stem:tab,file:updUnread[tab],
      local:APP.mode==='web'&&!!(sh&&sh.local)}:null;
    if(x) unread[tab]=x.file;
    function fin(r){
      r.used=used;r.tab=tab;
      if(x) r.unread=x;
      if(a.k==='chart') r.chart=true;
      updFromClear();return r;
    }
    var pv=provOf(a.k==='chart'?a:(ref?{k:'cell',ref:ref}:a));
    if(pv&&pv.asleep) return Promise.resolve(fin({n:0,asleep:pv.asleep}));
    if(a.k==='chart'){
      if(!cardEl(p.ref)) return Promise.resolve(fin({n:0,missing:true}));
      if(typeof chartSourceVersion!=='function'||!chartSourceVersion(a))
        return Promise.resolve(fin({n:0,same:true}));
    } else {
      var st=provState(pv);
      if(st==='same') return Promise.resolve(fin({n:0,same:true}));
      if(st!=='stale'&&st!=='nosaved')
        return Promise.resolve(fin({n:0,missing:true}));
    }
    return reviewFigureUpdates([p],unread).then(function(ok){
      if(!ok) return fin({n:0,cancelled:true});
      return fin({n:resyncFigure(a,p.ref)});
    },function(e){updFromClear();throw e;});
  }
  /* What a figure's own entry points say. The Images panel's Refresh and
     the provenance pane's "Take the notebook's version" share one builder,
     in Home > Update's words (updNote's sentences for the Reload, the
     unloaded tab, the tab not open and the cell gone). `r` comes from
     reviewOneFigure. */
  function figAsleepSays(st){
    return 'The tab '+st+' is unloaded, so the figure was not compared: '
      +'open the tab '+st+', then Update';
  }
  function figOneSays(r){
    r=r||{};
    if(r.asleep) return figAsleepSays(r.asleep);
    if(r.cancelled) return 'Kept the current figure';
    var x=r.unread,msg;
    var lastRead=x?x.file+' as Junoview last read the file':'';
    if(r.n) msg=r.chart
      ?(x?'Updated the chart data from '+lastRead
        :'Re-read the chart data from the notebook')
      :'Updated from '+(x?lastRead:'the notebook');
    else if(r.same) msg=x?'This figure matches '+lastRead
      :'This figure already matches the notebook';
    else {
      /* nothing to compare with: the tab gone, or the cell */
      var t=r.tab||'',open=t&&APP.shells&&APP.shells[t];
      return t?updNote(open?{gone:[{stem:t,n:1}]}
        :{closed:[{stem:t,file:updFileOf(t)}]})
        :'Could not read the figure in its notebook';
    }
    var more=[];
    (r.used||[]).forEach(function(u){
      /* never "the newest" of a tab whose file could not be read again
         (updNote's rule): the Reload sentence names that tab */
      if(x&&u.to===x.stem) return;
      more.push(u.closed?'The tab '+u.from+' is closed, so the figure was '
        +'compared with the tab '+u.to+', which holds '+(u.file||u.to)
        :'Compared with the tab '+u.to+updWhy(u));
    });
    if(x){var again=updNote({badAt:[x]});if(again) more.push(again);}
    return more.length?msg+'. '+more.join('. '):msg;
  }
  /* reports the result, with the way back when a figure's copy was
     replaced, and redraws the panes that show it (`after`; the Check pane
     by updPaneAgain) */
  function figOneDone(r,a,ref,after){
    r=r||{};
    var msg=figOneSays(r),k=embAt(ref||provRef(a));
    var long=/\. /.test(msg);
    function again(){
      if(typeof after==='function') after();
      updPaneAgain();
    }
    if(r.n&&!r.chart&&k)
      toastUndo(msg,'Put the old figure back',function(){
        var back=embRestore([k]);
        toast(putBackSays(back));
        again();
      },long?12000:9000);
    else toast(msg,long?9000:0);
    again();
  }
  function renderProvPane(){
    var list=$('#provpane-list'),head=$('#provpane-count');
    var ttl=$('#provpane-t');
    if(!list) return;
    var s2=pres.slides[cur];
    /* The clicked item is the inspector's subject. A group's last member
       can be a different annotation with different provenance. */
    var a=s2&&typeof selAnnot==='number'&&(s2.annots||[])[selAnnot];
    list.innerHTML='';
    var p=provOf(a);
    if(!p){
      if(head) head.textContent='';
      if(ttl) ttl.textContent='Where the figure came from';
      var g=document.createElement('div');
      g.className='pf-ok';
      g.textContent='Select a figure from a notebook.';
      list.appendChild(g);
      return;
    }
    var st=provState(p);
    if(ttl) ttl.textContent=(p.it&&p.it.title)||'This figure';
    var pr=splitRef(p.ref);
    if(head) head.textContent=(pr[0]||'?')+', '+(pr[1]||'?');

    function line(cls,h,w){
      var d=document.createElement('div');
      d.className='std-find std-'+cls;
      var t1=document.createElement('div');
      t1.className='std-h';t1.textContent=h;d.appendChild(t1);
      if(w){var t2=document.createElement('div');
        t2.className='std-why';t2.textContent=w;d.appendChild(t2);}
      list.appendChild(d);
      return d;
    }
    var msg={
      same:['Same as the notebook',
        'The notebook and the saved copy match.'],
      stale:['The notebook has changed',
        'The notebook differs from the saved copy. Re-run it, or press '
          +'Take the notebook\u2019s version below.'],
      nolive:['Showing the saved copy',
        'The notebook is not open. This is the copy saved in this file.'],
      /* the tab is open, only unloaded */
      asleep:['Showing the saved copy',
        figAsleepSays(p.asleep)+'. This is the copy saved in this file.'],
      nosaved:['Live from the notebook',
        'Not saved in this file yet. The next save keeps a copy.'],
      missing:['Nothing to show',
        'Neither the notebook nor a saved copy was found.']
    }[st]||['Unknown',''];
    line(st==='stale'?'warn':(st==='missing'?'warn':'info'),
      msg[0],msg[1]);

    /* The lineage, from the chains the parser already computed */
    var group=p.it?lineageForItem(p.it.ns):null;
    var steps=(group&&group.steps)||[];
    if(steps.length){
      var lh=document.createElement('div');
      lh.className='hd-lab';lh.textContent='made by';
      list.appendChild(lh);
      var madeBy=function(stp){
        var b=document.createElement('button');
        b.className='dbtn vw-opt';
        b.innerHTML=bic('locate')+' ';
        b.appendChild(document.createTextNode(
          stp.title||stp.card||'a cell'));
        b.title='Open this cell in its notebook';
        b.addEventListener('click',function(){
          /* Leave the deck first. `.deck` is an opaque full-window
             overlay, so scrolling a card into view behind it has no visible
             effect. */
          provJumpOut(function(){
            if(window.SemApp&&window.SemApp.traceGoto)
              window.SemApp.traceGoto(stp.card);
          });
        });
        return b;
      };
      var mbBtn={};
      steps.forEach(function(stp){
        mbBtn[stp.card]=list.appendChild(madeBy(stp));});
      /* and the files of the repository those cells bring in, asked of
         app.js as the plot trace asks it (SemApp.repoTrace) and shown when
         it answers. Each opens the plot trace, which shows the file's
         code. */
      var rp=document.createElement('div');rp.className='prov-repo';
      rp.hidden=true;list.appendChild(rp);
      if(window.SemApp&&window.SemApp.repoTrace&&p.it)
        window.SemApp.repoTrace(p.it.nb,steps.map(function(s){
          return s.card;})).then(function(o){
          if(!rp.isConnected) return;
          var res=o.res||{},files=res.files||[];
          /* a cell whose %run brings in what the lineage reads made it
             too, though the notebook's chains never saw the names bound
             (the plot trace and the Code trail show it as well) */
          (res.runs||[]).forEach(function(id){
            if(steps.some(function(s){return s.card===id;})) return;
            var it=itemByCard(p.it.nb,id);
            if(!it) return;
            /* in the notebook's order, as the plot trace has it: ahead of
               the first cell after it -- else of the first that reads
               what it brings in */
            var pos=window.SemApp.rtNotebookOrder
              ?window.SemApp.rtNotebookOrder(p.it.nb):{},at=null;
            if(pos[id]!==undefined) steps.forEach(function(s){
              if(!at&&mbBtn[s.card]&&pos[s.card]>pos[id]) at=mbBtn[s.card];});
            at=at||((res.readers||{})[id]||[]).map(function(c){
              return mbBtn[c];}).filter(Boolean)[0]||rp;
            list.insertBefore(madeBy(it),at);
          });
          var probs=res.repo?(res.problems||[]):[];
          if(res.repo&&(files.length||probs.length)){
            var rl=document.createElement('div');
            rl.className='hd-lab';rl.textContent='from the repository';
            rp.appendChild(rl);
            files.forEach(function(f){
              var b=document.createElement('button');
              b.className='dbtn vw-opt';
              b.innerHTML=bic('repo')+' ';
              b.appendChild(document.createTextNode(f.path));
              var span=window.SemApp.rtLines(f);
              b.title=span.charAt(0).toUpperCase()+span.slice(1)
                +' of '+f.path;
              b.addEventListener('click',function(){
                provJumpOut(function(){
                  if(!(window.SemTrace&&pr[0])) return;
                  var key=window.SemTrace.open(pr[0],pr[1]);
                  /* at the file's own card, as Made by lands on a cell */
                  if(key&&window.SemApp.traceGotoRepo)
                    window.SemApp.traceGotoRepo(key,f.path);
                });
              });
              rp.appendChild(b);
            });
            /* what could not be followed, as the plot trace says it */
            probs.forEach(function(t){
              var nt=document.createElement('div');
              nt.className='pf-ok prov-repo-bad';nt.textContent=t;
              rp.appendChild(nt);
            });
            rp.hidden=false;
          } else if(!res.repo&&window.SemApp.rtHintText){
            /* the trace tab's own sentence, naming where it would show */
            var say=window.SemApp.rtHintText(o,'the plot trace');
            if(!say) return;
            var nt=document.createElement('div');nt.className='pf-ok';
            nt.textContent=say;
            rp.appendChild(nt);rp.hidden=false;
          }
        },function(){});
    }
    var ah=document.createElement('div');
    ah.className='hd-lab';ah.textContent='go to';
    list.appendChild(ah);
    var jump=document.createElement('button');
    jump.className='dbtn vw-opt';
    jump.innerHTML=bic('route')+' Open the plot trace';
    jump.title='The cells that made this figure';
    jump.addEventListener('click',function(){
      provJumpOut(function(){
        if(window.SemTrace&&pr[0]) window.SemTrace.open(pr[0],pr[1]);
      });
    });
    list.appendChild(jump);

    /* take the live version for this figure */
    if(st==='stale'||st==='nosaved'){
      var uh=document.createElement('div');
      uh.className='hd-lab';uh.textContent='update';
      list.appendChild(uh);
      var up=document.createElement('button');
      up.className='dbtn vw-opt';
      up.innerHTML=bic('reload')
        +' Take the notebook\u2019s version of this figure';
      up.title='Put the new figure here, at the same place and size';
      up.addEventListener('click',function(){
        /* the tab it was compared with, when not the slides' own, reported
           as the Images panel's Refresh reports it (figOneDone), with the
           same way back */
        reviewOneFigure(a).then(function(r){
          figOneDone(r,a,null,renderProvPane);
        });
      });
      list.appendChild(up);
    }
  }
  /* The snapshot is replaced; the annotation is not touched, so position,
     crop and size survive without being copied back. */
  /* The one place a live card becomes a kept copy. EMBED is written on a
     deliberate save (embedAssets) or an import, so a deck that has only
     autosaved would carry references and no pixels, and closing the
     notebook or moving the file would blank every figure.

     embStore writes memory only; embSaveSoon is what reaches IndexedDB.
     Both halves live here, so there is one answer to "is this kept". */
  function embedCapture(ref,live){
    var e=embedRecord(ref,live);
    if(!e) return 0;
    var at=embAt(ref),was=embFor(ref);
    /* (one that shows another name's copy so far has it to go back to) */
    if(was&&!EMBED[at]) embPut(at,was);
    embStore(at,e);
    embSaveSoon();
    return 1;
  }
  /* the card `live` of `ref`, in the same record shape the save path
     writes: one snapshot format, not two */
  function embedRecord(ref,live){
    var html=ref&&live?liveCardHtml(ref):'';
    if(!html) return null;
    var e={title:live.title||'',kind:live.kind||'',html:html};
    var cc=live.hasCode?cloneCode(ref):null;
    if(cc) e.code=cc.outerHTML;
    return e;
  }
  /* Placement, and every other moment the deck first learns of a ref.
     Deliberately does not overwrite a copy we already hold: dropping
     the same figure onto a second slide must not silently re-read the
     notebook underneath the first one. Re-reading is what the explicit
     refresh is for, and it asks first. */
  /* Where the notebook was, kept on the figure itself. A notebook's
     location lives only in APP.shells[stem].path while its tab is open. It
     is not in the deck payload, and a ref's stem half is a display name
     that stem_for disambiguates with -2/-3 by tab-open order, so it is not
     an identity either.

     It is stored per annotation rather than as a deck-level stem->path
     map, for the same reason, and because annots pass through normPres and
     as_presentations wholesale (a deep copy and an isinstance filter,
     neither of which looks at keys). It is the same idea as `a.fname`,
     which the picture half records at placement.

     Absent means "never known", never "". `force` is for a refresh, which
     is the moment to learn that the notebook has moved. */
  function noteSource(a,force){
    if(!a) return;
    function put(o,ref){
      if(!o||!ref||(o.nbpath&&!force)) return;
      var pr=splitRef(normRef(ref)||String(ref));
      /* The tab the figure is read from, never the key's tab by its key
         alone. On a refresh it is the tab the new copy was just taken from
         (nbTabOf, held fixed by updFrom). Where the key's tab holds another
         notebook (sh.notOf, nbLink), it is the tab that answers for the
         key's figures; otherwise another notebook's title could be written
         onto the figure (nbSlidesPrint). At placement the key's own tab is
         the one the figure was dragged from. The desktop app answers every
         key with its own tab (typeof: a test lifts this alone). */
      var key=pr[0],own=key&&APP.shells&&APP.shells[key];
      var tab=(key&&typeof nbTabOf==='function')?nbTabOf(key):key;
      var from=(force||(own&&own.notOf))?tab:key;
      /* a notebook from this computer has no path, so its file's name is
         kept: a later session's tab holding that file answers for this
         tab's key (nbFileHint) */
      var sh=from&&APP.mode==='web'&&APP.shells&&APP.shells[from];
      if(sh&&sh.local&&sh.local.name&&(force||!o.nbfile))
        o.nbfile=String(sh.local.name);
      /* and the notebook's title, since the key may later be a tab of
         another notebook with the same file name (nbSlidesPrint) */
      if(sh&&sh.data&&sh.data.title&&(force||!o.nbtitle))
        o.nbtitle=String(sh.data.title);
      var p=(from&&typeof nbPathFor==='function')?nbPathFor(from):null;
      if(p) o.nbpath=String(p);
    }
    if(a.k==='flip'){
      flipFrames(a).forEach(function(f){put(f,f&&f.ref);});
      return;
    }
    put(a,provRef(a));
  }
  /* The name a cell goes by as it is put on a slide of the presentation on
     screen. A cell the presentation shows already is the figure its other
     slides have: the version of it, where they show one (10-decks.js, "A
     version of a cell"). */
  function refHere(ref){
    if(!ref||refVer(ref)) return ref;
    var cell=refCell(normRef(ref)||ref),ver='',plain=false;
    embRefsOf(pres).forEach(function(r){
      if(refCell(normRef(r)||r)!==cell) return;
      if(refVer(r)) ver=ver||r; else plain=true;
    });
    return plain?ref:ver||refNew(ref);
  }
  /* ...and one that is new to it, or to a presentation being made from the
     notebooks, is the card as it is now. A copy kept here from an earlier
     run is some other file's, and stays that file's (embKept), unless
     `shown`, a function of the ref, says that none has it. */
  function refNew(ref,shown){
    var p=provOf({k:'cell',ref:ref}),e=p&&embedRecord(p.ref,p.live);
    if(!e) return ref;
    var at=normRef(ref)||ref;
    if(!shown||!EMBED[at]||embIs(EMBED[at],e)||shown(at)) return embKept(at,e);
    embPut(at,e);embSaveSoon();
    return at;
  }
  function embedIfAbsent(a){
    noteSource(a);
    /* a flip book is N figures and every one must be kept, or closing the
       notebook empties every page but the one showing when it was
       placed */
    var n=0;
    provRefs(a).forEach(function(ref){
      if(!ref||embFor(ref)) return;
      var p=provOf({k:'cell',ref:ref});
      if(p&&p.live) n+=embedCapture(p.ref,p.live);
    });
    return n;
  }
  /* A figure placed after its notebook was run again shows the copy kept
     before, as every slide that has it does: that is said, with the way to
     the new version. */
  function figPlacedOld(a){
    if(!a||a.k!=='cell'||!a.ref||refIsLive(a.ref)
       ||provState(provOf(a))!=='stale') return false;
    toastUndo('This figure is the copy kept before its notebook was run '
      +'again','Use the new version',function(){
        reviewOneFigure(a).then(function(r){
          figOneDone(r,a,null,typeof imgPaneRefresh==='function'
            ?imgPaneRefresh:null);});
      },12000);
    return true;
  }
  function resyncFigure(a,ref){
    /* A chart is not its table. provRef returns the source table card's
       ref, so this would store a snapshot of the table and report an update
       while the chart on screen had not changed. If that card were also
       placed as a cell frame on another slide, that figure would be
       refreshed instead. The chart's numbers live in a.cats/a.series and
       only chartResyncOne reads them. */
    if(a&&a.k==='chart'){
      var cn=(typeof chartResyncOne==='function')?chartResyncOne(a):0;
      if(cn){markDirty();refresh();}
      return cn;
    }
    /* `ref` names which source, because a flip book has one per page and
       provRef only answers for the page on show. Absent, it means the
       annot's own single source. */
    var p=ref?provOf({k:'cell',ref:ref}):provOf(a);
    if(!p||!p.live) return 0;
    if(!embedCapture(p.ref,p.live)) return 0;
    /* a refresh is the moment to learn the notebook has moved */
    noteSource(a,1);
    markDirty();
    var l=stage.querySelector('.annot-layer');
    if(l) renderAnnots(l,pres.slides[cur]);
    return 1;
  }
  /* One way out of the deck, used by both jumps. The editor is closed
     rather than merely hidden so that coming back is the ordinary
     "open the presentation" path and nothing is left half-torn-down. */
  function provJumpOut(fn){
    try{if(typeof closeDeck==='function') closeDeck();}catch(e){}
    setTimeout(fn,60);
  }
  function showProvPane(){
    var pane=$('#provpane'); if(!pane) return;
    paneShow('provpane');
    syncInspectorPanes(true);
  }
  (function(){
    var pb=$('#fmt-prov');
    if(pb) pb.addEventListener('click',showProvPane);
    var source=$('#fmt-src');
    if(source) source.addEventListener('click',showProvPane);
  })();
  /* ---- Size and position, in numbers ----
     Shown in millimetres, because a percentage of an A0 page means nothing
     to anyone. The model stays in page percent and this pane is a lens
     over it, not a second coordinate system.

     It always writes through anchorSet. The four fields are page
     coordinates of the item's top-left corner, but a pinned item stores an
     offset from its own corner, so assigning a.x/a.y directly from a text
     field would make the item jump.

     It describes the primary selection, the same subject the ribbon and
     the two inspector panes use. Group expansion belongs to bulk
     actions, not to a readout. What is typed reaches everything selected,
     as the angle does (sizePaneWrite). */
  function sizeSubject(){
    var s=pres.slides[cur];
    var a=(s&&typeof selAnnot==='number')?(s.annots||[])[selAnnot]:null;
    return (a&&a.k!=='arrow')?a:null;
  }
  /* ...and a line, which has a length and an angle instead of a box */
  function lineSubject(){
    var s=pres.slides[cur];
    var a=(s&&typeof selAnnot==='number')?(s.annots||[])[selAnnot]:null;
    return (a&&a.k==='arrow')?a:null;
  }
  function sizeIdx(a){
    var s=pres.slides[cur];
    return ((s&&s.annots)||[]).indexOf(a);
  }
  /* the box in page percent. annotRectPct is the one reader that answers
     correctly for an auto-height text box and an aspect-fitted figure
     frame, both of which have no stored h. annotBoxPct reads the object's
     own box from it, unturned: a turned text box's outline is not its
     width. */
  function sizeRect(a){
    var s=pres.slides[cur];
    var layer=stage.querySelector('.annot-layer');
    var i=sizeIdx(a);
    var r=(i>=0)?annotBoxPct(layer,s,i):null;
    if(r) return r;
    var ap=anchorPos(a,a.w||0,a.h||0);
    return {l:ap.x,t:ap.y,r:ap.x+(a.w||0),b:ap.y+(a.h||0)};
  }
  /* is this item's shape held? Either because you said so, or because it
     is one of the two kinds startResize fits to its picture anyway. */
  function sizeArLocked(a){
    if(!a||a.lockar===0) return false;
    if(a.lockar) return true;
    if(a.k==='image'&&!a.crop&&!a.stretch) return true;
    var layer=stage.querySelector('.annot-layer');
    var i=sizeIdx(a);
    var el=(layer&&i>=0)
      ?layer.querySelector('.an-item[data-idx="'+i+'"]'):null;
    return !!(el&&el.classList.contains('an-figonly'));
  }
  /* fills the ribbon's fields (#rb-x/y/w/h on the Object tab). The typed
     angle is #rb-rot. */
  var GEO_HOSTS=['#rb-'];
  function geoEach(k,fn){
    GEO_HOSTS.forEach(function(pre){var el=$(pre+k); if(el) fn(el);});
  }
  /* Numbers nobody can see are not worked out. Measuring the item
     (sizeRect, a forced layout) on every edit, selection and resize
     mousemove to fill fields on a shut pane or a hidden ribbon tab is
     wasted work. A field is out of sight when something between it and
     the editor says so: a `hidden` (the pane, the cell showFmt hides, a
     fold's shut menu, the shelf) or a `data-off` (another tab's group).
     Anything else, a mode or a class, counts as showing and is filled.
     What is skipped is owed (geoOwed), and when a field comes back into
     sight, by whichever path, the watcher below pays it before the browser
     paints (a MutationObserver runs at the end of the task that made the
     change). */
  var geoOwed=false;
  function geoHiddenField(el){
    for(var n=el;n&&n!==deckEl&&n!==document.body;n=n.parentElement){
      if(n.hidden||(n.hasAttribute&&n.hasAttribute('data-off'))) return true;
    }
    return false;
  }
  function geoInSight(){
    var any=false;
    /* the Angle field counts: a line shows it with X and Y hidden */
    GEO_HOSTS.forEach(function(pre){
      ['x','rot'].forEach(function(k){
        var el=$(pre+k); if(el&&!geoHiddenField(el)) any=true;});});
    return any;
  }
  var geoWatch=null;
  function geoWatchBoot(){
    if(geoWatch||!window.MutationObserver) return;
    geoWatch=new MutationObserver(function(){
      if(geoOwed&&geoInSight()) sizePaneSync();
    });
    var bar=$('#edit-tools');
    if(bar) geoWatch.observe(bar,{subtree:true,childList:true,
      attributes:true,attributeFilter:['hidden','data-off']});
  }
  /* written only when it changed: a same-value `disabled` write still
     tells the ribbon's readout watcher something changed (rbnFoldReadouts
     ran 22 times per resize gesture), and a same-value text write is a
     new text node to restyle */
  function geoSet(el,prop,v){if(el[prop]!==v) el[prop]=v;}
  /* ...and paid at once by a path that has just unhidden the fields
     itself (showFmt, a new selection), so they are filled before it fits
     the ribbon rather than in the watcher's microtask after the fit */
  function geoPay(){if(geoOwed&&geoInSight()) sizePaneSync();}
  function sizePaneSync(){
    if(geoWatch&&!geoInSight()){geoOwed=true;return;}
    geoOwed=false;
    var a=sizeSubject();
    var keys=['w','h','x','y'];
    var rotEl=$('#rb-rot'),lenEl=$('#rb-len');
    if(rotEl||lenEl) geoTurnSync(a,rotEl,lenEl);
    if(!a){
      keys.forEach(function(k){
        geoEach(k,function(el){geoSet(el,'value','');geoSet(el,'disabled',true);});});
      return;
    }
    var r=sizeRect(a);
    var v={w:r.r-r.l,h:r.b-r.t,x:r.l,y:r.t};
    var all=lockedAll(a),pos=pinned(a);
    /* a text box has a height to type; a code box, which grows with its
       lines, shows its height read-only */
    var hFree=!autoTall(a)||a.k==='text';
    keys.forEach(function(k){
      var horiz=(k==='w'||k==='x');
      geoEach(k,function(el){
        geoSet(el,'disabled',!!(all||(k==='h'&&!hFree)||((k==='x'||k==='y')&&pos)));
        /* never overwrite the field you are typing in -- the rule every
           input in the notes pane already keeps */
        if(document.activeElement!==el)
          geoSet(el,'value',String(Math.round(pctMm(v[k],horiz)*10)/10));
      });
    });
  }
  /* the angle as the selection has it (-180..180): a box's rotation, or
     the way a line points; and a line's length end to end, in mm */
  function geoTurnSync(a,rotEl,lenEl){
    var ln=a?null:lineSubject(),o=a||ln,s=pres.slides[cur];
    /* measured as it is drawn; between two things it is joined to, its
       length and angle are theirs to give */
    var stuck=!!ln&&(pinned(ln)||bothHeld(s,ln));
    if(ln) ln=lineDrawn(stage.querySelector('.annot-layer'),s,ln);
    if(rotEl){
      var ro=!o?0:(ln?lineAngle(ln):(+o.rot||0));
      ro=((ro%360)+360)%360;
      geoSet(rotEl,'disabled',!o||lockedAll(o)||stuck);
      /* and the - and + beside it */
      $$('.geo-step',rotEl.closest('.rbn-geom')||rotEl).forEach(function(b){
        geoSet(b,'disabled',rotEl.disabled);});
      if(document.activeElement!==rotEl)
        geoSet(rotEl,'value',o?String(Math.round((ro>180?ro-360:ro)*10)/10)
          :'');
    }
    if(lenEl){
      geoSet(lenEl,'disabled',!ln||lockedAll(ln)||stuck);
      if(document.activeElement!==lenEl)
        geoSet(lenEl,'value',ln?String(Math.round(lineLength(ln)*10)/10):'');
    }
  }
  /* Each digit is applied as it is typed, and the "1" of "120" leaves a box
     a millimetre wide with its words metres tall. So every digit is worked
     out from the box as it was when the typing began: {r} for each object,
     and `now`, how the last digit left it (moved by anything else since, it
     is measured again). */
  var geoFrom={k:'',m:new Map()};
  function geoAt(a){return [a.x,a.y,a.w,a.h,a.fh,a.rot,a.anch].join();}
  function geoStart(a,k){
    if(geoFrom.k!==k) geoFrom={k:k,m:new Map()};
    var f=geoFrom.m.get(a);
    if(!f||f.now!==geoAt(a)) geoFrom.m.set(a,f={r:sizeRect(a)});
    return f;
  }
  /* One object given the width or the height that was typed. A held shape
     keeps its shape, so a picture is never letterboxed by a number; a text
     box's height is what the handles drag (a.fh); a line has neither, and
     code is as tall as its lines. */
  function sizeOne(a,k,val){
    if(a.k==='arrow'||lockedAll(a)) return;
    if(k==='h'&&autoTall(a)&&a.k!=='text') return;
    var f=geoStart(a,k),r=f.r,w=r.r-r.l,h=r.b-r.t,hSet=(k==='h');
    if(w>0&&h>0&&sizeArLocked(a)){
      if(hSet) w=w*(val/h); else {h=h*(val/w);hSet=true;}
    }
    if(k==='w') w=val; else h=val;
    a.w=w;
    if(!autoTall(a)) a.h=h;
    else if(a.k==='text'&&hSet) a.fh=Math.round(h*100)/100;
    anchorSet(a,r.l,r.t,w,h);
    f.now=geoAt(a);
  }
  /* One write, whichever field you typed in. With several selected, each
     is given the number, as each is given an angle; a complete group is
     moved as one (arrangeRects), by the member the field describes. A
     tied caption goes with its figure either way. */
  function sizePaneWrite(k,mm){
    var a=sizeSubject(); if(!a||lockedAll(a)) return;
    var s=pres.slides[cur];
    var layer=stage.querySelector('.annot-layer');
    var horiz=(k==='w'||k==='x'),val=mmPct(mm,horiz);
    if(!isFinite(val)) return;
    var caps=[];
    if(k==='x'||k==='y'){
      if(pinned(a)) return;
      arrangeRects().forEach(function(u){
        var m=(u.members||[]).filter(function(x){return x.a===a;})[0]||u;
        /* an object's own corner, not that of the outline round it turned */
        var by=val-(horiz?(m.b||m.r).l:(m.b||m.r).t);
        placeAt(u,u.r.l+(horiz?by:0),u.r.t+(horiz?0:by));
      });
    } else {
      if(!(val>0)) return;
      var each=dropTiedCaptions(s,selIdxs());
      caps=each.map(function(i){return capHold(layer,s,i);});
      each.forEach(function(i){
        if(s.annots[i]) sizeOne(s.annots[i],k,val);});
    }
    /* quiet while typing, with one undo entry when the field is left */
    markDirty(true);
    geoWrote=true;
    if(layer){
      capsFollow(layer,s,caps);
      renderAnnots(layer,s);paintSel(layer);
    }
    sizePaneSync();
  }
  function toggleAspectLock(v){
    var s=pres.slides[cur];
    var idxs=selIdxs().filter(function(i){return typeof i==='number';});
    if(!idxs.length){toast('Select an object first');return;}
    /* the opposite of what the button shows, which is the primary's */
    var a0=(s.annots||[])[typeof selAnnot==='number'?selAnnot:idxs[0]];
    var on=(v===undefined)?!arHeld(a0):!!v;
    var layer=stage.querySelector('.annot-layer');
    var lr=layer?layer.getBoundingClientRect():null;
    idxs.forEach(function(i){
      var a=(s.annots||[])[i];
      if(!a||a.k==='arrow') return;
      if(on) a.lockar=1;
      else if(AR_HELD_KINDS[a.k]) a.lockar=0;   /* held by default */
      else delete a.lockar;
      /* a stretched picture locked goes back to its own shape, as wide as
         it is: locked, a picture keeps its shape */
      if(on&&a.k==='image'&&a.stretch){
        delete a.stretch;
        var img=layer&&layer.querySelector('.an-item[data-idx="'+i
          +'"] .an-imgel');
        if(img&&img.naturalWidth&&lr&&lr.height&&a.w>0){
          var ap=anchorPos(a,a.w,a.h);
          var h=a.w*lr.width/lr.height*img.naturalHeight/img.naturalWidth;
          a.h=h;anchorSet(a,ap.x,ap.y,a.w,h);
        }
      }
    });
    if(layer) renderAnnots(layer,s);
    markDirty();showFmt();sizePaneSync();
    /* nothing is stored about what the shape is: the ratio is read off
       the box when a drag starts, so locking never resizes anything */
    /* the Shift tip is the button's tooltip */
    toast(on?'Aspect ratio locked':'Aspect ratio free');
  }
  /* A field left unchanged is not an edit. Committing on every blur would
     make tabbing through X, Y, W and H four edits, four steps of the
     "after every N edits" autosave and four Live share saves. What a
     keystroke wrote is noted, and the blur commits that once. */
  var geoWrote=false;
  function geoCommit(){
    geoFrom.k='';
    if(!geoWrote) return;
    geoWrote=false;
    /* a committed edit, like the end of a drag: markDirty pushes the
       clones of a place-linked set along (cmpFollowSel) before it records
       history. A bare histPush would move this one alone and the next drag
       in the set would snap it back. */
    markDirty();
  }
  /* the canvas owns arrows, Delete and every single-letter tool key; a
     number field has to keep its own keystrokes, and Enter commits */
  /* The angle's step: whole degrees, so 37.3 steps to 38, then 39. Shift
     steps by 15 and fine (Alt) by a tenth, for truing up a line. */
  function rotStep(v,dir,big,fine){
    if(big) return Math.round((v+dir*15)*10)/10;
    if(fine) return Math.round((v+dir*0.1)*10)/10;
    return dir>0?Math.floor(v+1e-9)+1:Math.ceil(v-1e-9)-1;
  }
  function geoKeys(el){
    el.addEventListener('keydown',function(e){
      keysHeld(e);
      if(e.key==='Enter'||fileKey(e)) el.blur();
      else if(e.key==='Escape'){
        /* what was typed is taken back: leaving the field makes it a step,
           when it changed anything */
        e.preventDefault();
        var top=undoStack[undoStack.length-1];
        el.blur();
        if(undoStack[undoStack.length-1]!==top) undo();
      }
    });
    el.addEventListener('blur',geoCommit);
  }
  (function(){
    var lk=$('#fmt-lockar');
    if(lk) lk.addEventListener('click',function(){toggleAspectLock();});
    /* the angle, typed: the selection rotates as you type (a box about its
       middle, a line by its points) and leaving the field is one undo
       entry */
    var rot=$('#rb-rot');
    if(rot){
      geoKeys(rot);
      rot.addEventListener('keydown',function(e){
        if(e.key!=='ArrowUp'&&e.key!=='ArrowDown') return;
        e.preventDefault();
        rot.value=String(rotStep(parseFloat(rot.value)||0,
          e.key==='ArrowUp'?1:-1,e.shiftKey,e.altKey));
        rot.dispatchEvent(new Event('input',{bubbles:true}));
      });
      rot.addEventListener('input',function(){
        var v=parseFloat(rot.value); if(!isFinite(v)) return;
        var any=false,s0=pres.slides[cur];
        var l0=stage.querySelector('.annot-layer');
        var caps=capsHeld(l0,s0,selIdxs());
        fmtApply(function(a){
          if(lockedAll(a)) return;
          if(a.k==='arrow'){
            var s=pres.slides[cur];
            if(pinned(a)||bothHeld(s,a)) return;
            lineSettle(s,a);
            setLineAngle(a,v,lineHold(s,a));any=true;
            return;
          }
          var w=((v%360)+360)%360;
          if(w) a.rot=w; else delete a.rot;
          any=true;
        },true);
        if(any&&caps.length){capsFollow(l0,s0,caps);paintSel(l0);}
        if(any){geoWrote=true;markDirty(true);}
      });
    }
    /* a line's length, end to end: its start stays where it is */
    var len=$('#rb-len');
    if(len){
      geoKeys(len);
      len.addEventListener('input',function(){
        var v=parseFloat(len.value),any=false; if(!(v>0)) return;
        /* (each line selected, as each is given an angle) */
        fmtApply(function(a){
          var s=pres.slides[cur];
          if(a.k!=='arrow'||pinned(a)||bothHeld(s,a)) return;
          lineSettle(s,a);
          if(!setLineLength(a,v,(lineHold(s,a)||{}).n)) return;
          any=true;
        },true);
        if(any){geoWrote=true;markDirty(true);}
      });
    }
    ['w','h','x','y'].forEach(function(k){
      geoEach(k,function(el){
        geoKeys(el);
        el.addEventListener('input',function(){
          var n=parseFloat(el.value);
          if(isFinite(n)) sizePaneWrite(k,n);
        });
      });
    });
  })();
  (function(){
    var cl=$('#provpane-close');
    if(cl) cl.addEventListener('click',function(){
      var pn=$('#provpane'); if(pn) pn.hidden=true;
      syncPaneDock();
    });
  })();
  /* ---- Figure numbers, and references to them ----
     "Figure 7" is numbered by deck order, and "see Figure 7" in a sentence
     renumbers itself when the slides move.

     A number is never stored. It is derived on every render from where the
     figure sits in the deck. Writing "Figure 7" into the caption's text
     would be wrong everywhere once a slide moved. Nothing here writes a
     number into any text.

     A caption says `{fig}` and a sentence says `{fig:id}`. Both are
     resolved at render, the way the header and footer resolve `{n}` and
     `{N}` (furnText). Deleting a figure renumbers the rest on the next
     repaint.

     Numbers follow reading order, not array order, which is draw order.
     orderedIdx gives the order for build steps, and figure numbers use the
     same one so a figure's number and build order cannot disagree.

     A reference names a figure by its `cap` id, the opaque id that ties a
     caption on, so it survives the figure being moved, restyled or given a
     different caption. It breaks only if the figure is deleted, and then
     it says so in words rather than showing a wrong number.

     A number belongs to a numbered caption, not to a picture. Only a
     figure whose caption shows a number (a tied, visible caption holding
     `{fig}`) counts, as Word's caption numbers and LaTeX's \caption do, so
     numbers run 1, 2, 3 with no gaps. A caption without a number
     ("Source: NASA") takes none, and a figure with no numbered caption has
     no number to refer to. */
  function figNumbered(sl){
    var on={};
    ((sl&&sl.annots)||[]).forEach(function(c){
      if(c&&c.k==='text'&&c.capOf&&!c.hide
         &&((c.text||'')+(c.html||'')).indexOf('{fig}')>=0) on[c.capOf]=1;
    });
    return on;
  }
  /* a reference to a figure that is still there but has no number says
     that, not "missing" */
  function figShown(id){
    return (pres.slides||[]).some(function(sl){
      return (sl.annots||[]).some(function(a){
        return capTarget(a)&&!a.hide&&a.cap===id;});});
  }
  /* tables are counted on their own ("Table 2"), pictures and charts as
     figures. A cap is minted only for something captioned, so a table or
     chart with no caption is left as it was. */
  function figNumbers(){return figNumbersOf(pres,true);}
  /* Any deck's numbers, for references into another file of the project.
     `mint` is the deck on screen (a cap is minted for each visible
     picture). A closed deck is only read: nothing is minted, and a figure
     from a notebook is a figure when it has a cap. A draft keeps no copy
     of the cell (emb), so asking the cell what it shows (cellFacets) would
     drop it and the numbers would differ from the same deck open. `live`
     reads the deck on screen without minting (the index: nothing changes
     the deck while it is drawn). */
  function figNumbersOf(d,mint,live){
    var map={},n=0,nt=0,nl=0;   /* listings counted on their own */
    var tabs=[];                /* a logbook's tables: [cap, section] */
    var from=[0,0,0],to=null;
    ((d&&d.slides)||[]).forEach(function(sl,si){
      if(!sl) return;
      /* a slide's versions are numbered from where the slide began, and
         the next slide from where the slide ended (as equations are) */
      var isAlt=!!sl.alt&&slideIsAltOf(d,si);
      if(isAlt){
        if(!to) to=[n,nt,nl];
        n=from[0];nt=from[1];nl=from[2];
      } else {
        if(to){n=to[0];nt=to[1];nl=to[2];}
        to=null;from=[n,nt,nl];
      }
      var on=figNumbered(sl);
      orderedIdx(sl).forEach(function(i){
        var a=(sl.annots||[])[i];
        if(!a||a.hide) return;
        if(!capTarget(a)&&!(!mint&&!live&&a.k==='cell'&&a.cap)) return;
        if(!a.cap){
          if(!mint||!isFigure(a)) return;
          a.cap=figId();
        }
        if(!on[a.cap]) return;
        var ck=capKind(a);
        if(ck==='table') nt++; else if(ck==='listing') nl++; else n++;
        /* (a version's own copy of a figure has the slide's number) */
        if(isAlt&&map[a.cap]) return;
        map[a.cap]={n:ck==='table'?nt:ck==='listing'?nl:n,si:si,kind:ck};
        if(ck==='table') tabs.push({k:a.cap,oid:a.oid||'',sec:sl.sec||''});
      });
    });
    if(d&&d.kind==='logbook') tcapNumber(d,map,tabs);
    return map;
  }
  /* A logbook's tables are mostly in its words, each with its caption in
     the line over it (style tcap). They are counted with the tables that
     are objects, in the order the words have them: an object in line where
     its line is, one that floats after its section's words. A caption in
     the words goes in `map` as "#section|nth in that section". */
  function tcapNumber(d,map,tabs){
    var all=[];
    refLbSections(d).forEach(function(sec,s){
      var f=sec.key?(d.flows&&d.flows[sec.key]):d.flow,
        h=String((f&&f.html)||''),at={},k=0,m,re=/<p\b[^>]*>/g;
      if(h.indexOf('"tcap"')>=0) while((m=re.exec(h))){
        var o=/ data-obj="([^"]+)"/.exec(m[0]);
        if(o) at[o[1]]=m.index;
        if(m[0].indexOf(' data-st="tcap"')<0) continue;
        var id='#'+sec.key+'|'+(k++);
        map[id]={n:0,si:sec.sis[0],kind:'table'};
        all.push([s,m.index,id]);
      }
      tabs.forEach(function(t){
        if(t.sec===sec.key) all.push([s,at[t.oid]!=null?at[t.oid]:h.length,t.k]);});
    });
    all.sort(function(a,b){return a[0]-b[0]||a[1]-b[1];})
      .forEach(function(t,i){map[t[2]].n=i+1;});
  }
  /* the words a figure token resolves to. `{fig}` in a caption means
     "the number of the figure I am tied to"; `{fig:id}` anywhere means
     "the number of that one". A reference to a figure that has gone
     says so — a silently wrong number is the failure this replaces.
     `html`: `txt` is markup (a box's html, an element's innerHTML), so
     the words a reference reads go in escaped (refSubst) */
  function figSubst(txt,a,map,html){
    var t=String(txt||'');
    /* a layout's slide number box ({n} of {N}) reads the slide it is on,
       as the deck's own number does (furnText) */
    if(a&&a.role==='num'&&t.indexOf('{')>=0&&typeof slideNo==='function'){
      var si=-1;
      (pres.slides||[]).forEach(function(s9,k){
        if(si<0&&s9&&(s9.annots||[]).indexOf(a)>=0) si=k;});
      if(si>=0) t=t.replace(/\{n\}/g,(typeof isLogbook==='function'&&isLogbook())
          ?lbPageNoOf(si).text:String(slideNo(si)))
        .replace(/\{N\}/g,String(slideCount()));
    }
    /* a citation resolves wherever a figure number does. Both are
       paint-time substitutions of a marker into a number that comes from
       order, so they share one funnel: every text box, note, caption and
       flip page already comes through here. */
    if(typeof citeSubst==='function') t=citeSubst(t);
    /* and a named value as what it says */
    if(typeof valSubst==='function') t=valSubst(t,!!html);
    /* and a reference (\ref, \autoref...) to anything numbered in the
       project, before the {fig} pass below: \ref{fig:ice} must never meet
       that regex ("[missing figure]") */
    if(typeof refSubst==='function'&&t.indexOf('\\')>=0) t=refSubst(t,a,null,!!html);
    if(t.indexOf('{fig')<0) return t;
    map=map||figNumbers();
    return t.replace(/\{fig(?::([A-Za-z0-9_]+))?\}/g,function(_,id){
      var key=id||(a&&a.capOf)||(a&&a.cap);
      var hit=key?map[key]:null;
      if(hit) return String(hit.n);
      /* three kinds of miss are told apart: a caption whose figure was
         deleted or hidden is still a caption, so it must not read "[not a
         caption]" */
      if(id) return figShown(id)?'[figure has no numbered caption]'
        :'[missing figure]';
      return key?'[figure not shown]':'[not a caption]';
    });
  }
  /* ---- Object info ----
     One pop-up, Object > Info > Object info: what the selected object is
     and is called, where it is on the page and how big, where it came
     from, what it is linked to (each one a click away), and whether it is
     locked, grouped, filed or animated. Object history, Where from and
     Unlink are buttons. It is read-only: the ribbon is where each thing
     is changed. */
  var OBJ_KINDS={text:'Text box',image:'Picture',cell:'Figure from a notebook',
    rect:'Shape',draw:'Drawing',table:'Table',chart:'Chart',video:'Clip',
    web:'Web page',html:'HTML box',flip:'Flip book'};
  function objKindName(a){
    if(a.k==='code') return cbExe(a)?'Runnable code':'Code box';
    if(a.k==='arrow') return a.nohead?'Line':'Arrow';
    if(isMmd(a)) return 'Mermaid diagram';   /* a Mermaid diagram */
    if(isFilm(a)) return 'Animated drawing';
    return OBJ_KINDS[a.k]||a.k;
  }
  /* where it came from: a picture's file, or the notebook a figure was
     placed from (the Object tab's path row says the same) */
  function objFrom(a){
    if(a.k==='image')
      return (typeof picAddr==='function'&&picAddr(a))||a.fname||a.psrc
        ||(isMmd(a)?'Drawn from Mermaid text'
          :isFilm(a)?'Drawn by code':'Pasted or dropped in');
    var pref=provRef(a);
    if(!pref) return '';
    var ci2=resolveRef(pref),po=provOf(a);
    var ff=(a.k==='flip')?(flipFrames(a)[a.at||0]||{}):{};
    return a.nbpath||ff.nbpath||(ci2&&(ci2.nbpath||ci2.stem||ci2.nb))
      ||(po&&po.saved&&po.saved.nbpath)||refCell(pref);
  }
  /* Shows what the object is, then only what is true of this object: a row
     saying "Locked: no" or "Animation: none" is noise. Links are shown as a
     count, with the linked objects each a click away, and Show link
     lines. */
  function objInfoOpen(btn){
    var old=$('#obj-info'); if(old){overlayDrop(old);return;}
    var s=pres.slides[cur];
    var a=s&&typeof selAnnot==='number'&&(s.annots||[])[selAnnot];
    if(!a){toast('Select an object first');return;}
    var m=document.createElement('div');
    m.className='sh-menu obj-info';m.id='obj-info';
    function el(cls,txt,host){
      var e=document.createElement('div');e.className=cls;
      if(txt) e.textContent=txt;
      (host||m).appendChild(e);
      return e;
    }
    var kind=objKindName(a),N=slideCount();
    var own=a.name||(a.k==='text'?figSubst(lnkShort(a),a):'');
    el('oi-title',own||kind);
    var pgw=isLogbook()?'page ':'slide ';
    el('oi-sub',(own?kind+', '+pgw:pgw.charAt(0).toUpperCase()+pgw.slice(1))
      +slideNo(cur)+' of '+N);
    if(selIdxs().length>1) el('oi-sub','The last picked of '
      +selIdxs().length+' selected objects');
    var tb=el('oi-rows');
    function row(k,v){
      if(v==null||v==='') return;
      el('oi-k',k,tb);
      el('oi-v',String(v),tb).title=String(v);
    }
    function mm(v,horiz){return Math.round(pctMm(v,horiz));}
    if(a.k==='arrow'){
      var ln=lineDrawn(stage.querySelector('.annot-layer'),s,a);
      var ax=pctMm(ln.x2-ln.x1,true),ay=pctMm(ln.y2-ln.y1,false);
      row('Length',Math.round(Math.sqrt(ax*ax+ay*ay))+' mm');
    } else {
      var r=sizeRect(a);
      row('Size',mm(r.r-r.l,true)+' \u00d7 '+mm(r.b-r.t,false)+' mm');
      row('Position',mm(r.l,true)+' mm across, '+mm(r.t,false)+' mm down');
    }
    if(+a.rot) row('Angle',(Math.round(+a.rot*10)/10)+'\u00b0');
    /* the name a \ref finds it by (and the older ones) */
    if(a.lbl&&typeof refNames==='function') row('Label',refNames(a.lbl).join(', '));
    if(a.k==='code') row('Language',cbLangName(a.lang));
    var from=objFrom(a);
    row('From',from);
    /* what the frame says on itself */
    var fe=stage.querySelector('.annot-layer [data-idx="'+selAnnot+'"]');
    if(fe){
      var dpi=(typeof figDpiOf==='function')
        ?figDpiOf(fe,fe.closest('.slide'),null):0;
      if(dpi) row('Prints at','≈'+dpi+' dpi at this size'+(dpi<150
        ?'. It may print blurred: 200 or more is better':''));
      if(fe.getAttribute('data-lockwords')) row('Version',fe.getAttribute('data-lockwords'));
      if(fe.classList.contains('an-frozen'))
        row('Figure','Older than the notebook. Press Live figure to update');
      if(fe.classList.contains('an-embedded'))
        row('Figure','A saved copy. Its notebook is not open');
    }
    if((a.k==='video')&&typeof mediaLabel==='function') row('Clip',mediaLabel(a));
    if(lockedAll(a)) row('Locked','Fully');
    else if(pinned(a)) row('Locked','Position');
    if(a.grp!=null) row('Group','In a group');
    if(layFolder(a)) row('Folder',layFolder(a));
    if(a.hide) row('Hidden','Hidden on the '+pageWord());
    if(hohOf(a)) row('In '+hohWhere(),hohSay(hohOf(a)));   /* handouts */
    if(a.op!=null&&+a.op<1) row('Opacity',Math.round(+a.op*100)+'%');
    var an=[];
    if(a.anim) an.push('arrives on a click ('+fxName(fxNow(a).t)+')');
    if(animOut(a)!=null)
      an.push('leaves on a click ('+fxName(fxNow(a,true).t,true)+')');
    animFocuses(a).forEach(function(q){
      an.push(q.f.fx==='run'?'runs on a click'
        :'on a click: '+focusName(q.f).toLowerCase());});
    animPaths(a).forEach(function(q){             /* animation paths */
      an.push(q.p.k!=='code'?'moves along a path'
        :(q.p.in?'comes in: ':'moves: ')+mopName(q.p));});
    if(an.length) row('Animation',an.join(', '));
    /* each object a click away */
    function goRow(host,txt,tip,fn){
      var b=document.createElement('button');
      b.type='button';b.className='dbtn oi-go';
      b.innerHTML=bic('locate')+' <span></span>';
      b.lastChild.textContent=txt;b.title=tip;
      b.addEventListener('click',function(e){
        e.stopPropagation();overlayDrop(m);fn();});
      host.appendChild(b);
    }
    var lsc=lnkScan(),others=lnkOthers(lsc,a);
    if(others.length){
      var sec=el('oi-sec');
      var hd=el('oi-sechd','',sec);
      el('oi-count',lnkCountSay(others.length),hd);
      var sh=document.createElement('button');
      sh.type='button';sh.className='dbtn oi-lines';
      sh.innerHTML=bic('route')+' '+(lnkLinesOn?'Hide':'Show')+' link lines';
      sh.title='Draw a line to everything this is linked to';
      sh.addEventListener('click',function(e){
        e.stopPropagation();overlayDrop(m);lnkLinesToggle();});
      hd.appendChild(sh);
      var ol=el('oi-list','',sec);
      others.forEach(function(x){
        goRow(ol,'Slide '+slideNoSay(x.o.si)+', '
          +figSubst(lnkShort(x.o.a),x.o.a),lnkTypesSay(x.ks)
          +'. Go to this object',function(){lnkGoTo(x.o);});
      });
    }
    var def=a.cmp&&a.cinst&&cmpStore()[a.cmp];
    if(def){
      var list=cmpInstances(a.cmp).filter(function(g){
        return !(g.si===cur&&g.idxs.indexOf(selAnnot)>=0);});
      var cs=el('oi-sec');
      el('oi-count','\u201c'+(def.name||'Clones')+'”: '
        +(list.length?(list.length+' other clone'
          +(list.length===1?'':'s')):'no other clones yet'),
        el('oi-sechd','',cs));
      var cl=el('oi-list','',cs);
      list.forEach(function(g){
        var sl=pres.slides[g.si],o=(sl.annots||[])[g.idxs[0]];
        goRow(cl,'Slide '+slideNoSay(g.si)+', '
          +(o?figSubst(lnkShort(o),o):''),
          'Go to this clone',function(){cmpGoTo(g);});
      });
    }
    /* the buttons: its history, where it came from, and letting it go */
    var bar=el('oi-btns');
    function btnOf(ic,txt,tip,fn){
      var b=document.createElement('button');
      b.type='button';b.className='dbtn';
      b.innerHTML=bic(ic)+' '+esc(txt);b.title=tip;
      b.addEventListener('click',function(e){
        e.stopPropagation();overlayDrop(m);fn();});
      bar.appendChild(b);
    }
    btnOf('history','Object history','See earlier versions of this object',showObjHist);
    if(provRef(a))
      btnOf('tree','Where from','See which notebook and cell made this',showProvPane);
    if(a.k==='image'&&picAddr(a))
      btnOf('copy','Copy path','Copy where this picture is read from',
        function(){
          try{navigator.clipboard.writeText(from);
            toast('Path copied');}catch(e){toast(from);}
        });
    if(def||others.length)
      btnOf('tree','Link graph','See everything linked to this object',function(){
          lnkGraphOpen({si:cur,i:selAnnot,a:a});});
    if(def||others.length)
      btnOf('unlink','Unlink','Remove every link this object has',cmpUnlinkSel);
    overlayMount(btn,m);
  }
