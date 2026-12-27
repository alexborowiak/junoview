/* 42-links.js: links between objects, each an arrow with a type.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Links with a direction ----
     A link is one arrow between two objects.
     * The object at the tail is matched and the one at the head matches it,
       in what the link carries: its type, one of LNK_TYPES, each drawn in a
       colour of its own (LNK_COL). Two objects can be joined by several
       links, one a type.
     * An object can be matched by any number of objects and match any
       number, so many objects linked to one is a star of arrows.
     * Which object is matched decides who takes whose values when the link
       is made. From then on a change to any linked object goes both ways
       along its links, as far as they go (lnkPushFrom), and the arrow
       stays a mark of the object the others were matched to.

     It is stored on the object that matches: `lnk`, a list of {of, k}. `of`
     names the matched object by its `lid`, a name of its own minted the
     first time it is linked and unique across the deck (`oid` is unique
     only within one slide, and a copied slide carries its copies' oids).
     Each object's links travel with it: a copy of an object that matches
     another matches it too (independentCopies keeps `lnk`), and a copy of a
     matched object is a new object and drops the `lid`. A link naming an
     object no longer in the deck is not read (lnkScan); Ctrl+Z brings the
     object and the link back together.

     Older linked sets (clone sets marked `loose`) are turned into links
     when a deck opens (lnkFromLoose, from normPres): the first member in the
     deck becomes the matched object and every other member matches it in
     what the set shared. Clone sets stay as they are in the file, but on the
     page they are links like any other: an arrow from the first clone in
     the deck to each of the others, and the same menu. */
  var LNK_COL={content:'#f2c94c',text:'#56ccf2',fill:'#f2994a',
    font:'#67e8f9',textSize:'#38bdf8',textColor:'#0ea5e9',
    textOpacity:'#7dd3fc',textFx:'#5eead4',textAlign:'#22d3ee',textSpace:'#06b6d4',
    boxFill:'#fb923c',bgOpacity:'#fdba74',border:'#f97316',
    opacity:'#facc15',shadow:'#a78bfa',picture:'#34d399',
    w:'#6fcf97',h:'#a3e635',x:'#c58af0',xc:'#c58af0',xr:'#c58af0',
    y:'#818cf8',yc:'#818cf8',yb:'#818cf8',turn:'#ff6b6b',
    crop:'#2dd4bf',anim:'#ff8fc7'};
  var LNK_NS='http://www.w3.org/2000/svg';
  var LNK_LINES_KEY='jv-link-lines';
  var LNK_COLOURS_KEY='jv-link-colours';
  var LNK_GROUP_KEY='jv-link-group',LNK_ALL_KEY='jv-link-all',
    LNK_ONLY_KEY='jv-link-only';
  var lnkLinesOn=false,lnkColoursOn=false,lnkSnipOn=false,lnkSeq=0;
  /* every link on the slide, and which types are shown (null is all of
     them; a list holds type keys, the group's for X and Y) */
  var lnkGroupOn=false,lnkAllOn=false,lnkOnly=null,lnkConsolidating=false;
  function lnkTypeOf(k){
    for(var i=0;i<LNK_TYPES.length;i++)
      if(LNK_TYPES[i][0]===k) return LNK_TYPES[i];
    return null;
  }
  /* a group's row says its group: "Centres" alone is not a type */
  function lnkTypeName(k){
    var t=lnkTypeOf(k);
    if(!t) return String(k);
    return t[3]?(LNK_AXES[t[3]]+', '+t[1].toLowerCase()):t[1];
  }
  function lnkTypesSay(ks){
    return LNK_TYPES.filter(function(r){return ks.indexOf(r[0])>=0;})
      .map(function(r){return lnkTypeName(r[0]);}).join(', ');
  }
  /* the rows of the X and Y groups, moved out of the grid they were built
     in and set side by side under their names. They are moved, not rebuilt,
     so each keeps what it was wired to. */
  function lnkAxesLay(grid,rows){
    var box=document.createElement('div');box.className='cmp-axes';
    Object.keys(LNK_AXES).forEach(function(ax){
      var col=document.createElement('div');col.className='cmp-axis';
      col.setAttribute('role','group');
      col.setAttribute('aria-label',LNK_AXES[ax]);
      var h=document.createElement('div');h.className='cmp-axis-h';
      /* the axis as an icon in its line colour, as every type is */
      h.innerHTML='<span class="lnk-ic'+(ax==='y'?' lnk-ic-turn':'')
        +'" style="--lnk:'+LNK_COL[ax]+'">'+bic('width')+'</span> <span>'
        +esc(LNK_AXES[ax])+'</span>';
      col.appendChild(h);
      LNK_TYPES.forEach(function(r){
        if(r[3]===ax&&rows[r[0]]) col.appendChild(rows[r[0]]);});
      box.appendChild(col);
    });
    grid.parentNode.insertBefore(box,grid.nextSibling);
  }
  /* (normPres runs while the script is still being read, before the
     vars of this part are set -- so nothing here may lean on one) */
  function lnkMint(){
    lnkSeq=(lnkSeq||0)+1;
    return 'l'+lnkSeq.toString(36)+Math.random().toString(36).slice(2,6);
  }
  /* A whole-slide copy is a new little link graph. Object copy keeps its
     links to the originals deliberately; slide copy instead gives every
     matched object on that slide a fresh name and turns only links to those
     names inward. A link leaving the slide still leaves it. */
  function lnkRemapSlideCopy(sl){
    var ids={};
    (sl.annots||[]).forEach(function(a){
      if(a&&a.lid) ids[a.lid]=lnkMint();});
    (sl.annots||[]).forEach(function(a){
      if(!a) return;
      if(a.lid) a.lid=ids[a.lid];
      (a.lnk||[]).forEach(function(l){
        if(l&&ids[l.of]) l.of=ids[l.of];});
    });
  }
  /* A linked slide clone is an ordinary copied slide. The only difference
     is the links between the object pairs that existed when it was cloned.
     Later objects have no pair and stay local. Precise properties avoid
     storing the broad Text/Appearance aliases beside the switches they
     contain. */
  var LNK_SLIDE_KEYS=['content','font','textSize','textColor','textOpacity',
    'textFx','textAlign','textSpace','boxFill','bgOpacity','border','opacity','shadow',
    'picture','turn','w','h','x','y','crop','anim'];
  /* `keys`: what the pairs are linked in (an empty clone: all but what is
     in them); every kind a clone links in when not given */
  function lnkLinkSlideCopies(fromSi,toSi,keys){
    var from=pres.slides[fromSi],to=pres.slides[toSi];
    if(!from||!to) return 0;
    var sc=lnkScan(),n=0,N=Math.min((from.annots||[]).length,
      (to.annots||[]).length);
    for(var i=0;i<N;i++){
      var a=from.annots[i],b=to.annots[i];
      if(!a||!b) continue;
      (keys||LNK_SLIDE_KEYS).forEach(function(k){
        if(lnkTypeRelevant(k,[a,b])
          &&lnkAdd(sc,{si:fromSi,i:i,a:a},{si:toSi,i:i,a:b},k)) n++;
      });
    }
    return n;
  }
  /* an object, named for a menu or a label: "Text — Caption one" */
  function lnkName(a){return String((a&&annotLabel(a))||'Object');}
  /* ...and in quotes, by its words alone when it has some: "Caption one" */
  function lnkShort(a){
    var w=String((a&&a.k==='text'&&a.text)||'').trim().split('\n')[0];
    return (w||lnkName(a)).slice(0,40);
  }
  function lnkKey(x){return x.si+'|'+x.i;}
  /* The deck's links, read in one pass. by: lid -> {si, i, a}, the first
     object carrying each name (a copied slide's copies carry it too and are
     not that object). edges: one a link, {from, to, k}, `from` the matched
     object and `to` the one matching it. */
  function lnkScan(){
    var by={},fol=[],edges=[];
    (pres.slides||[]).forEach(function(sl,si){
      (sl.annots||[]).forEach(function(a,i){
        if(!a) return;
        if(a.lid&&!by[a.lid]) by[a.lid]={si:si,i:i,a:a};
        if(Array.isArray(a.lnk)&&a.lnk.length) fol.push({si:si,i:i,a:a});
      });
    });
    fol.forEach(function(f){
      var seen={};
      f.a.lnk.forEach(function(l){
        var L=l&&by[l.of];
        if(!L||L.a===f.a||!lnkTypeOf(l.k)||seen[l.of+'|'+l.k]) return;
        seen[l.of+'|'+l.k]=1;
        edges.push({from:L,to:f,k:l.k});
      });
    });
    return {by:by,edges:edges};
  }
  /* an object's own name, minted the first time it is linked -- or anew
     when the one it carries belongs to another object (a copy's) */
  function lnkIdOf(sc,x){
    var a=x.a;
    if(a.lid&&sc.by[a.lid]&&sc.by[a.lid].a===a) return a.lid;
    a.lid=lnkMint();
    sc.by[a.lid]=x;
    return a.lid;
  }
  /* Paste with links. The copy joins whatever its original was linked to.
     A copy of an object that matches something matches it too
     (independentCopies keeps `lnk`). A copy of a matched object has a new
     name that no link points at, so it would arrive linked to nothing: it
     matches its original instead, in whatever the others match it in, and a
     change then reaches all of them. Links between two objects copied
     together stay between the copies. An original that is gone was cut, so
     the copy is that object and takes its name back. */
  function lnkPasteJoin(copies,srcs){
    var sc=lnkScan();
    srcs.forEach(function(src,n){
      var cp=copies[n];
      if(!src||!src.lid) return;
      var L=sc.by[src.lid];
      if(!L){
        /* the copy takes its original's name back, and the copies pasted
           with it that were linked to it are pointed at that name too. They
           were re-pointed at the copy's fresh name (independentCopies), so
           after a cut, or a paste into another presentation, the link
           between the two copies would name nothing. */
        var fresh=cp.lid;cp.lid=src.lid;
        if(fresh&&fresh!==src.lid) copies.forEach(function(o){
          (o&&o.lnk||[]).forEach(function(l){
            if(l&&l.of===fresh) l.of=src.lid;});});
        return;
      }
      sc.edges.forEach(function(e){
        if(e.from.a!==L.a) return;
        var within=srcs.some(function(o){
          return (o.lnk||[]).some(function(l){
            return l&&l.of===src.lid&&l.k===e.k;});});
        if(within) return;
        cp.lnk=Array.isArray(cp.lnk)?cp.lnk:[];
        if(!cp.lnk.some(function(l){return l.of===src.lid&&l.k===e.k;}))
          cp.lnk.push({of:src.lid,k:e.k});
      });
    });
  }
  /* the links an object is at either end of */
  function lnkEdgesOf(sc,a){
    return sc.edges.filter(function(e){return e.from.a===a||e.to.a===a;});
  }
  /* the other objects, once each, however many links join them */
  function lnkOthers(sc,a){
    var out=[];
    lnkEdgesOf(sc,a).forEach(function(e){
      var o=e.from.a===a?e.to:e.from,hit=null;
      out.forEach(function(x){if(x.o.a===o.a) hit=x;});
      if(!hit){hit={o:o,ks:[]};out.push(hit);}
      if(hit.ks.indexOf(e.k)<0) hit.ks.push(e.k);
    });
    return out;
  }
  /* Every object in the undirected connected component. Explicit links
     and linked-copy sets both count, so "connected group" means the whole
     family the author sees rather than only the selected object's arrows. */
  function lnkConnected(sc,sel){
    var joins=sc.edges.slice(),seen=(sel||[]).slice(),more=true,done={};
    (pres.slides||[]).forEach(function(sl,si){
      lnkClonePairs(si).forEach(function(p){
        var key=lnkKey(p.from)+'>'+lnkKey(p.to);
        if(!done[key]){done[key]=1;joins.push(p);}
      });
    });
    while(more){
      more=false;
      joins.forEach(function(e){
        var f=seen.indexOf(e.from.a)>=0,t=seen.indexOf(e.to.a)>=0;
        if(f&&!t){seen.push(e.to.a);more=true;}
        else if(t&&!f){seen.push(e.from.a);more=true;}
      });
    }
    return seen;
  }
  /* "Linked to one object", "x objects linked" */
  function lnkCountSay(n){
    return n===1?'Linked to one object':(n+' objects linked');
  }
  function lnkIsLinked(a){
    return !!a&&lnkEdgesOf(lnkScan(),a).length>0;
  }
  function lnkAdd(sc,L,F,k){
    if(!L||!F||L.a===F.a||!lnkTypeOf(k)) return false;
    /* two objects line up one way across and one way down. This goes before
       anything else: dropping the last link takes a name with it. */
    var grp=lnkTypeOf(k)[3];
    if(grp) LNK_TYPES.forEach(function(r){
      if(r[3]!==grp||r[0]===k) return;
      lnkDrop(sc,L,F,r[0]);lnkDrop(sc,F,L,r[0]);
    });
    var lid=lnkIdOf(sc,L);
    var list=Array.isArray(F.a.lnk)?F.a.lnk:[];
    if(list.some(function(l){return l.of===lid&&l.k===k;})) return false;
    list.push({of:lid,k:k});F.a.lnk=list;
    sc.edges.push({from:L,to:F,k:k});
    return true;
  }
  /* k null takes every link from L to F */
  function lnkDrop(sc,L,F,k){
    var lid=L.a.lid;
    if(!lid||!Array.isArray(F.a.lnk)) return 0;
    var n0=F.a.lnk.length;
    F.a.lnk=F.a.lnk.filter(function(l){
      return !(l.of===lid&&(k==null||l.k===k));});
    var n=n0-F.a.lnk.length;
    if(!F.a.lnk.length) delete F.a.lnk;
    sc.edges=sc.edges.filter(function(e){
      return !(e.from.a===L.a&&e.to.a===F.a&&(k==null||e.k===k));});
    lnkTidy(sc,L);
    return n;
  }
  /* a name nothing points at any more is no name at all */
  function lnkTidy(sc,L){
    if(!L.a.lid||sc.edges.some(function(e){return e.from.a===L.a;})) return;
    if(sc.by[L.a.lid]&&sc.by[L.a.lid].a===L.a) delete sc.by[L.a.lid];
    delete L.a.lid;
  }
  /* every link an object is at either end of, gone (Unlink) */
  function lnkDropAll(sc,x){
    var n=0;
    lnkEdgesOf(sc,x.a).slice().forEach(function(e){
      n+=lnkDrop(sc,e.from,e.to,e.k);});
    return n;
  }
  /* the box in page percent: measured when it is on the slide in front
     of you (a text box's height is its words'), else as stored */
  function lnkBoxOf(x){
    var a=x.a;
    if(x.si===cur){
      var layer=stage.querySelector('.annot-layer'),s=pres.slides[cur];
      if(layer&&s&&(s.annots||[])[x.i]===a){
        var r=annotRectPct(layer,s,x.i);
        if(r) return r;
      }
    }
    return lnkModelBox(a);
  }
  function lnkModelBox(a){
    if(a.k==='arrow') return {l:Math.min(a.x1,a.x2),r:Math.max(a.x1,a.x2),
      t:Math.min(a.y1,a.y2),b:Math.max(a.y1,a.y2)};
    return {l:a.x||0,t:a.y||0,r:(a.x||0)+(a.w||0),b:(a.y||0)+(a.h||0)};
  }
  /* The box as drawn, for an edge a stored box cannot answer. A text box's
     height is its words', and on another slide those cannot be measured, so
     there it is reckoned from its lines. */
  function lnkDrawnBox(x){
    var b=lnkBoxOf(x),a=x.a;
    if(b.b>b.t||a.k!=='text') return b;
    var sz=a.size||2.6,across=Math.max(4,(a.w||30)*16/9/(sz*0.5)),n=0;
    String(a.text||'').split('\n').forEach(function(l){
      n+=Math.max(1,Math.ceil(l.length/across));});
    return {l:b.l,r:b.r,t:b.t,b:b.t+n*sz*(+a.lh||1.35)+sz*0.7};
  }
  /* how far F moves to bring its edge to L's: l, c, r across, t, m, b down.
     The left and top are stored, exactly; the rest are as drawn, so a
     rounding must not count as a move, or every commit would be a change */
  function lnkGap(L,F,e){
    var exact=e==='l'||e==='t';
    var p=exact?lnkModelBox(L.a):lnkDrawnBox(L);
    var q=exact?lnkModelBox(F.a):lnkDrawnBox(F);
    function at(b){
      return e==='l'?b.l:e==='r'?b.r:e==='c'?(b.l+b.r)/2
        :e==='t'?b.t:e==='b'?b.b:(b.t+b.b)/2;
    }
    var d=at(p)-at(q);
    return (exact||Math.abs(d)>0.02)?d:0;
  }
  /* One object takes what its links to another carry. The look, crop,
     animation and content are a clone's own rules (cmpCarry, loose: an
     object never takes another's shape). Height on a text box that grows
     with its words leaves it growing. X position is an edge or the centres
     across, Y position an edge or the centres down. A line's ends are not a
     box's corners, so neither takes the other's width or height. (Called
     with the object that changed as L, whichever end of the arrow that is.)
     Answers with the other size, 'w' or 'h', when an object scaled to the
     one it took. */
  function lnkApply(L,F,keys){
    var X=L.a,a=F.a,on={},held=null;
    keys.forEach(function(k){on[k]=true;});
    /* two shapes, one with words in it */
    if(on.content&&isShp(X)&&isShp(a)) shpKind(a,X);
    X=shpAs(X,a);
    /* two objects linked in both sizes take both, or a picture would
       scale to the one that came and leave the other behind */
    if(on.w&&!on.h) on.h=lnkJoins(L,F,'h');
    if(on.h&&!on.w) on.w=lnkJoins(L,F,'w');
    on.size=!!(on.w||on.h);    /* a line's curve is its size, as a clone's */
    var sl=pres.slides[F.si];
    var capI=(on.size&&a.cap)?capOfFig(sl,a):-1;
    var cap=capI>=0?sl.annots[capI]:null,capO=cap&&deep(cap),figO=cap&&deep(a);
    var own=on.size?lnkPicFit(F):null,w0=a.w,h0=a.h;
    cmpCarry(a,{k:X.k,props:cmpLookOf(X)},X,on,
      function(){return nextAnimOrder(sl);},true);
    if(on.size&&X.k!=='arrow'&&a.k!=='arrow'){
      /* the stored size where there is one -- a measured one is a
         rounding away from it -- and the drawn height of a box that
         grows with its words */
      var tall=function(o){return typeof autoTall==='function'&&autoTall(o);};
      var r=lnkBoxOf(L),pic=lnkPicFit(L);
      if(on.w) a.w=pic?pic.w:(typeof X.w==='number')?X.w:(r.r-r.l);
      if(on.h){
        var h=pic?pic.h:(typeof X.h==='number'&&!tall(X))?X.h:(r.b-r.t);
        if(!tall(a)) a.h=h;
        else if(X.k==='text'&&!(X.fh>0)&&!isShapeText(a)) delete a.fh;
        else a.fh=Math.round(((X.k==='text'&&X.fh>0)?X.fh:h)*100)/100;
      }
      /* (linked in Content too, it is the other's picture from here on) */
      held=lnkHoldShape(a,on,on.content?pic:own,w0,h0);
      /* the picture stays where it was drawn, as a drag snaps it, when
         its box had padding round it */
      if(held&&own&&(Math.abs(own.w-w0)>0.01||Math.abs(own.h-h0)>0.01))
        anchorSet(a,own.x,own.y,a.w,a.h);
    }
    var xe=on.x?'l':on.xc?'c':on.xr?'r':'',ye=on.y?'t':on.yc?'m':on.yb?'b':'';
    if(xe||ye) cmpShift(a,xe?lnkGap(L,F,xe):0,ye?lnkGap(L,F,ye):0);
    if(cap) lnkCapFollow(cap,capO,figO,a);
    return held;
  }
  /* a link of type k between two objects, whichever way it runs */
  function lnkJoins(P,Q,k){
    function has(p,q){
      return !!q.a.lid&&(p.a.lnk||[]).some(function(l){
        return l.of===q.a.lid&&l.k===k;});
    }
    return has(P,Q)||has(Q,P);
  }
  /* A picture is as big as the picture. A picture is fitted whole inside
     its box, so a box that took another's width and kept its own height
     would only grow padding on both sides. What holds its shape (a picture,
     a figure, a flip book, a video, anything under Lock aspect ratio)
     scales to the size it took, by its top left corner, and with both sizes
     linked there is no shape left to hold.
     The shape is the picture's own where it can be read, so a box that
     already has padding comes back to the picture, as a drag does. A crop
     is its box's shape, and so is any picture on another slide, where
     nothing is drawn to read it from. */
  function lnkHoldShape(a,on,pic,w0,h0){
    if(!!on.w===!!on.h||autoTall(a)||!(a.lockar||isFigure(a))) return null;
    var hPerW=pic?pic.hPerW:(w0>0&&h0>0)?h0/w0:0;
    if(!hPerW) return null;
    var o=on.w?'h':'w',v=on.w?a.w*hPerW:a.h/hPerW;
    /* a rounding away is no change: a commit should not repaint for it */
    if(Math.abs(v-(a[o]||0))>0.01) a[o]=cropRound(v);
    return o;
  }
  /* a picture on the slide in front of you, as drawn inside its box: the
     stored box of a figure frame or a box with padding is not it */
  function lnkPicFit(x){
    if(x.si!==cur) return null;
    var a=x.a,s=pres.slides[cur],layer=stage.querySelector('.annot-layer');
    if(!layer||!s||(s.annots||[])[x.i]!==a||a.crop||a.win) return null;
    var el=layer.querySelector('.an-item[data-idx="'+x.i+'"]');
    if(!el) return null;
    var img=a.k==='image'?el.querySelector('.an-imgel')
      :el.classList.contains('an-figonly')?figImg(el):null;
    var f=img?figFit(layer,a,img):null;
    if(!f) return null;
    return {x:cropRound(f.x),y:cropRound(f.y),w:cropRound(f.w),h:cropRound(f.h),
      hPerW:layer.clientWidth/layer.clientHeight/f.ratio};
  }
  /* a tied caption keeps the picture's width, as under a drag, and one
     below the picture moves with its foot or the picture would grow over
     the words */
  function lnkCapFollow(cap,capO,figO,a){
    capFollowResize(cap,capO,figO,a);
    if(pinned(cap)) return;
    var f0=anchorPos(figO,figO.w,figO.h),f1=anchorPos(a,a.w,a.h);
    var c=anchorPos(cap,cap.w,cap.h);
    var d=(f1.y+(a.h||0))-(f0.y+(figO.h||0));
    if(d&&c.y>=f0.y+(figO.h||0)/2) anchorSet(cap,c.x,c.y+d,cap.w,cap.h);
  }
  /* object -> [{to, keys}]: what each object is linked to and in what,
     whichever end of the arrow it is at */
  function lnkNearOf(sc){
    var m=new Map();
    function one(x,o,k){
      var list=m.get(x.a),hit=null;
      if(!list){list=[];m.set(x.a,list);}
      list.forEach(function(n){if(n.to.a===o.a) hit=n;});
      if(!hit){hit={to:o,keys:[]};list.push(hit);}
      if(hit.keys.indexOf(k)<0) hit.keys.push(k);
    }
    sc.edges.forEach(function(e){one(e.from,e.to,e.k);one(e.to,e.from,e.k);});
    return m;
  }
  /* on a link at all, at either end */
  function lnkOnALink(a){
    return !!a&&(!!a.lid||(Array.isArray(a.lnk)&&a.lnk.length>0));
  }
  /* the other clones of a clone that carry a name, as {si, i, a} */
  function lnkCloneMates(a){
    var out=[];
    if(!a.cmp||!a.cinst||!cmpStore()[a.cmp]) return out;
    cmpInstances(a.cmp).forEach(function(g){
      if(g.inst===a.cinst) return;
      var sl=pres.slides[g.si];
      g.idxs.forEach(function(i){
        var b=(sl.annots||[])[i];
        if(lnkOnALink(b)) out.push({si:g.si,i:i,a:b});});
    });
    return out;
  }
  /* A change goes both ways along the links, as far as they go. What
     travels is by type: an object takes each type once, from the first link
     to bring it, so links in a ring end instead of going round for ever,
     and a type no link of the way carries stops where it is. The objects
     that changed take nothing: `got` marks them with null. An object that
     is a clone takes its clones with it (cmpPush), and the objects linked
     to those follow. */
  function lnkPushFrom(sc,starts,only){
    var near=lnkNearOf(sc),got=new Map(),q=[],out={n:0,onCur:false};
    function fresh(a,ks){
      var had=got.get(a);
      if(had===null) return [];
      if(!had){had=[];got.set(a,had);}
      var add=ks.filter(function(k){return had.indexOf(k)<0;});
      add.forEach(function(k){had.push(k);});
      return add;
    }
    starts.forEach(function(x){
      if(got.get(x.a)!==null){got.set(x.a,null);q.push({x:x,ks:only||null});}});
    while(q.length){
      var c=q.shift();
      (near.get(c.x.a)||[]).forEach(function(e){
        var b=e.to.a,ks=fresh(b,c.ks?e.keys.filter(function(k){
          return c.ks.indexOf(k)>=0;}):e.keys);
        if(!ks.length) return;
        /* every commit on a linked object comes here, and a repaint for
           nothing would take a text box out from under the caret */
        var was=JSON.stringify(b);
        var also=lnkApply(c.x,e.to,ks);
        if(JSON.stringify(b)!==was){
          out.n++;
          if(e.to.si===cur) out.onCur=true;
        }
        /* a picture that took a width has a new height too, and what is
           linked to that height goes with it */
        if(also) ks=ks.concat(fresh(b,[also]));
        q.push({x:e.to,ks:ks});
        if(b.cmp&&b.cinst&&cmpStore()[b.cmp]){
          cmpPush(b.cmp,e.to.si,b.cinst,true);
          lnkCloneMates(b).forEach(function(x){
            var ks2=fresh(x.a,ks);
            if(!ks2.length) return;
            if(x.si===cur) out.onCur=true;
            q.push({x:x,ks:ks2});
          });
        }
      });
    }
    return out;
  }
  /* Live following, as for clones: markDirty calls this on every committed
     edit, after the clones have synced, so the history entry and the draft
     hold the deck with every link carried. */
  var lnkFollowing=false;
  function lnkFollowSel(){
    if(lnkFollowing||mode!=='edit') return;
    var s=pres.slides[cur]; if(!s) return;
    var starts=[];
    selIdxs().forEach(function(i){
      var a=(typeof i==='number')?(s.annots||[])[i]:null;
      if(!a) return;
      if(lnkOnALink(a)) starts.push({si:cur,i:i,a:a});
      lnkCloneMates(a).forEach(function(x){starts.push(x);});
    });
    if(!starts.length) return;
    var sc=lnkScan();
    if(!sc.edges.length) return;
    lnkFollowing=true;
    try{
      /* a repaint shuts the box being typed in, so what hangs on how tall
         its words are waits for the box to close */
      var r=stpBareFor(function(){return lnkPushFrom(sc,starts,
        activeTextEditable()?lnkStored():null);});
      if(r.n) cmpRepaint(r.onCur);
    }finally{lnkFollowing=false;}
    lnkAlignSoon(starts);
  }
  /* The same for one object that need not be the selection, nor on the
     slide in front of you: the caller repaints and makes the step. */
  function lnkFollowOne(si,a){
    if(!a||!pres.slides[si]) return;
    if(a.cmp&&a.cinst&&cmpStore()[a.cmp]) cmpPush(a.cmp,si,a.cinst,true);
    var starts=lnkCloneMates(a);
    if(lnkOnALink(a)) starts.push({si:si,a:a,
      i:(pres.slides[si].annots||[]).indexOf(a)});
    if(starts.length) lnkPushFrom(lnkScan(),starts,null);
  }
  /* The edges that hang on what is drawn. A commit reaches here before the
     slide is drawn again, so a box that A+ just made taller was measured at
     its old height. These are carried once more when the drawing is done,
     and the history's last state takes the result rather than growing a
     step, so Ctrl+Z undoes the one thing the user did. */
  var LNK_DRAWN=['xc','xr','yc','yb'],lnkAlignRaf=0;
  function lnkStored(){
    return LNK_TYPES.map(function(r){return r[0];}).filter(function(k){
      return LNK_DRAWN.indexOf(k)<0;});
  }
  function lnkAlignSoon(starts){
    if(lnkAlignRaf) return;
    lnkAlignRaf=requestAnimationFrame(function(){
      lnkAlignRaf=0;
      if(mode!=='edit'||activeTextEditable()) return;
      var sc=lnkScan();
      if(!sc.edges.some(function(e){return LNK_DRAWN.indexOf(e.k)>=0;}))
        return;
      lnkFollowing=true;
      try{
        var r=lnkPushFrom(sc,starts,LNK_DRAWN);
        if(r.n){cmpRepaint(r.onCur);markDirty(true);histSnap=histState();}
      }finally{lnkFollowing=false;}
    });
  }
  /* Older linked sets, as links (normPres). The first member in the deck is
     matched; every other member matches it in what the set shared. The set
     itself is forgotten. normPres first runs while the script is still being
     read, when LNK_TYPES is not set yet, so the types are named here, in
     their order. */
  function lnkFromLoose(p){
    var st=p&&p.components; if(!st) return;
    Object.keys(st).forEach(function(id){
      var def=st[id]; if(!def||!def.loose) return;
      var on=cmpLinks(def),keys=['content','text','fill','turn','w','h','x',
        'y','crop','anim'].filter(function(k){
          return on[(k==='w'||k==='h')?'size':(k==='x'||k==='y')?'place':k];
        }),mem=[];
      (p.slides||[]).forEach(function(sl){
        (sl.annots||[]).forEach(function(a){
          if(a&&a.cmp===id) mem.push(a);});
      });
      if(mem.length>1&&keys.length){
        var L=mem[0],lid=lnkMint();
        L.lid=lid;
        mem.slice(1).forEach(function(b){
          var list=Array.isArray(b.lnk)?b.lnk:[];
          keys.forEach(function(k){list.push({of:lid,k:k});});
          b.lnk=list;
        });
      }
      mem.forEach(function(a){delete a.cmp;delete a.ci;delete a.cinst;});
      delete st[id];
    });
  }
  /* a link made before Width, Height, X and Y were links of their own
     (normPres): Size is the two sizes, Position the two positions */
  function lnkSplitOld(p){
    ((p&&p.slides)||[]).forEach(function(sl){
      ((sl&&sl.annots)||[]).forEach(function(a){
        if(!a||!Array.isArray(a.lnk)) return;
        var list=[];
        a.lnk.forEach(function(l){
          var to=!l?null:l.k==='size'?['w','h']:l.k==='place'?['x','y']:null;
          if(!to){list.push(l);return;}
          to.forEach(function(k){list.push({of:l.of,k:k});});
        });
        a.lnk=list;
      });
    });
  }
  /* ---- Linking the selection ----
     The Link pop-up's button: the object picked as "Match to" is matched,
     and every other selected object matches it in each type ticked.
     Nothing already linked is refused (a link already there is simply
     there), and one undo step makes them all.
     It is also where links come off. With objects already linked, the
     pop-up opens on the links among the selected objects, and what it is
     left with is what they are linked in. `keep`: the types that join only
     some of them (a row saying "some") and were not touched. `rematch`:
     Match to was changed, so the ticked types are made again from that
     object, and the others take its values. */
  /* Link, then point. The ordinary button keeps the full pop-up for an
     existing multi-selection. With zero or one selected it is a picker
     instead: click the missing object(s), then use the properties and
     direction remembered by that same pop-up. */
  var lnkPickArm=null;
  function lnkPickOn(){return !!lnkPickArm;}
  function lnkPickSync(){
    var b=$('#fmt-cmp-link'),w=$('#fmt-cmp-linkwrap'),
      c=$('#fmt-cmp-link-caret');
    if(!b) return;
    /* With nothing selected Link is there only while a pick is under way
       (pressed, and a press stops the pick): the Object tab is not kept in
       the strip by a button waiting for a selection. */
    var bare=!lnkPickArm&&!cmpSelIdxs().length,was=b.hidden;
    [w,b,c].forEach(function(x){if(x&&x.hidden!==bare) x.hidden=bare;});
    /* (the tab comes and goes with it: a pick stopped by Esc) */
    if(was!==bare&&typeof syncRibbonGroups==='function') syncRibbonGroups();
    b.classList.toggle('on',!!lnkPickArm);
    b.setAttribute('aria-pressed',lnkPickArm?'true':'false');
    b.title=lnkPickArm
      ?(lnkPickArm.first==null
        ?'Click the first object, then the second. Esc stops'
        :'Click the other object. Esc stops')
      :'Link the selected objects, or one and the next you click';
  }
  function lnkPickCancel(quiet){
    if(!lnkPickArm) return;
    lnkPickArm=null;deckEl.classList.remove('link-picking');lnkPickSync();
    if(!quiet) toast('Link cancelled');
  }
  function lnkPickStart(btn){
    if(lnkPickArm){lnkPickCancel(false);return;}
    var idxs=cmpSelIdxs();
    if(idxs.length>=2){cmpLinkPop(btn);return;}
    if(typeof matchArm!=='undefined'&&matchArm) cancelMatch();
    lnkPickArm={slide:cur,first:idxs.length?idxs[0]:null};
    deckEl.classList.add('link-picking');lnkPickSync();
    toast(idxs.length?'Click the other object to link'
      :'Click the first object to link, then the second',6000);
  }
  function lnkPickHit(idx){
    if(!lnkPickArm) return false;
    if(cur!==lnkPickArm.slide){
      toast('Finish this link on slide '+slideNo(lnkPickArm.slide)
        +', or press Esc to stop');return true;}
    var s=pres.slides[cur],layer=stage.querySelector('.annot-layer');
    if(!s||!s.annots[idx]||!layer) return true;
    if(lnkPickArm.first==null){
      lnkPickArm.first=idx;selectMany(layer,[idx]);lnkPickSync();
      toast('Now click the other object to link',6000);return true;
    }
    if(idx===lnkPickArm.first){
      toast('Click a different object to link');return true;}
    var first=lnkPickArm.first;
    lnkPickArm=null;deckEl.classList.remove('link-picking');
    selectMany(layer,[first,idx]);lnkPickSync();cmpLinkNow();
    return true;
  }
  function lnkPickLeave(){lnkPickCancel(true);}
  function lnkAmong(sc,sel){
    return sc.edges.filter(function(e){
      return sel.indexOf(e.from.a)>=0&&sel.indexOf(e.to.a)>=0;});
  }
  /* {type: 'on'} when its links reach every selected object, by way of
     any of them, {type: 'some'} when they reach only some */
  function lnkStateOf(edges,sel){
    var st={};
    edges.forEach(function(e){st[e.k]='some';});
    Object.keys(st).forEach(function(k){
      var seen=[sel[0]],more=true;
      while(more){
        more=false;
        edges.forEach(function(e){
          if(e.k!==k) return;
          var f=seen.indexOf(e.from.a)>=0,t=seen.indexOf(e.to.a)>=0;
          if(f!==t){seen.push(f?e.to.a:e.from.a);more=true;}
        });
      }
      if(seen.length===sel.length) st[k]='on';
    });
    return st;
  }
  /* the objects those links are between, counted once each */
  function lnkObjCount(edges){
    var seen=[];
    edges.forEach(function(e){
      [e.from.a,e.to.a].forEach(function(a){
        if(seen.indexOf(a)<0) seen.push(a);});
    });
    return seen.length;
  }
  /* which end of the selection the others were matched to, if either */
  function lnkCentre(edges,first,last){
    function n(a){
      return edges.filter(function(e){return e.from.a===a;}).length;}
    return n(first)>n(last)?'first':n(last)>n(first)?'last':null;
  }
  function lnkLinkSel(keys,from,keep,rematch){
    var s=pres.slides[cur]; if(!s) return;
    var idxs=cmpSelIdxs();
    if(idxs.length<2){toast('Select two or more objects to link');return;}
    keys=(keys||[]).filter(lnkTypeOf);
    keep=keep||[];
    var sel=idxs.map(function(i){return s.annots[i];});
    var sc=lnkScan(),st=lnkStateOf(lnkAmong(sc,sel),sel);
    if(!keys.length&&!Object.keys(st).length){
      toast('Choose what to match');return;}
    var src=cmpLinkOrder(idxs)[from==='first'?'first':'last'];
    var L={si:cur,i:src,a:s.annots[src]},made=0,got={},gone=[];
    function drop(k){
      lnkAmong(sc,sel).forEach(function(e){
        if(e.k===k) lnkDrop(sc,e.from,e.to,k);});
    }
    var add=keys.filter(function(k){return rematch||st[k]!=='on';});
    Object.keys(st).forEach(function(k){
      if(keep.indexOf(k)>=0) return;
      if(keys.indexOf(k)<0){drop(k);gone.push(k);}
      else if(rematch) drop(k);
    });
    idxs.forEach(function(i){
      if(i===src) return;
      var F={si:cur,i:i,a:s.annots[i]};
      /* linked either way already: a change goes both ways as it is */
      var news=add.filter(function(k){
        return !lnkJoins(L,F,k)&&lnkAdd(sc,L,F,k);});
      if(!news.length) return;
      news.forEach(function(k){got[k]=1;});
      lnkApply(L,F,news);made++;
    });
    if(!made&&!gone.length){
      toast('Already linked: '+lnkTypesSay(keys)+' \u2014 nothing changed');
      return;
    }
    markDirty();refresh();
    var say=[];
    if(made) say.push(made+(made===1?' object now matches ':' objects now match ')
      +'\u201c'+lnkShort(L.a)+'\u201d: '+lnkTypesSay(Object.keys(got)));
    if(gone.length) say.push((gone.length===1?'Link removed: ':'Links removed: ')
      +lnkTypesSay(gone)+'. Each object keeps its current look');
    toast(say.join('. '));
    if(typeof showFmt==='function') showFmt();
  }
  /* the selected objects' links, all of them, either end (Unlink) */
  function lnkUnlinkSel(){
    var s=pres.slides[cur]; if(!s) return 0;
    var sc=lnkScan(),n=0;
    cmpSelIdxs().forEach(function(i){
      n+=lnkDropAll(sc,{si:cur,i:i,a:s.annots[i]});});
    return n;
  }
  /* ---- Link lines ----
     One line between two objects, for the selected object alone: a line
     from the selected object to each object linked to it, however many
     types join them, with both objects outlined. It runs edge to edge, the
     arrowhead on the edge of what the object is linked to (the object it
     matches). An object on another slide is a small "Slide 2" label beside
     the box, a click away; several on one slide share a label. A click on a
     line says which types it carries. Snipping with nothing selected shows
     the whole slide's lines, so there is something to cut. Clones are
     dashed, with no triangle. Editor only, drawn by paintSel, never in a
     thumbnail, the show or an export. */
  function lnkSvg(tag,attrs){
    var e=document.createElementNS(LNK_NS,tag);
    Object.keys(attrs||{}).forEach(function(k){e.setAttribute(k,attrs[k]);});
    return e;
  }
  function lnkMarkers(svg,pre){
    var defs=lnkSvg('defs');
    Object.keys(LNK_COL).forEach(function(k){
      var mk=lnkSvg('marker',{id:pre+k,viewBox:'0 0 10 10',refX:'8.5',
        refY:'5',markerWidth:'11',markerHeight:'11',orient:'auto',
        markerUnits:'userSpaceOnUse'});
      mk.appendChild(lnkSvg('path',{d:'M0,0 L10,5 L0,10 z',
        fill:LNK_COL[k],stroke:'rgba(0,0,0,.55)',
        'stroke-width':'.8'}));
      defs.appendChild(mk);
    });
    svg.appendChild(defs);
  }
  /* where a line from the middle of a box leaves it, heading (dx, dy) */
  function lnkEdgePt(b,dx,dy,pad){
    var cx=(b.l+b.r)/2,cy=(b.t+b.b)/2,hw=(b.r-b.l)/2,hh=(b.b-b.t)/2;
    var len=Math.sqrt(dx*dx+dy*dy)||1,ux=dx/len,uy=dy/len;
    var t=Math.min(ux?hw/Math.abs(ux):1e9,uy?hh/Math.abs(uy):1e9);
    if(!isFinite(t)) t=0;
    return {x:cx+ux*(t+pad),y:cy+uy*(t+pad)};
  }
  /* a line ending at q, coming from p, stopped short of box b when q is
     under it. The label below the selected object sits just where an
     arrowhead on that object's bottom edge lands, and would hide the
     head. */
  function lnkClearOf(q,p,b){
    if(!b||q.x<b.l||q.x>b.r||q.y<b.t||q.y>b.b) return q;
    var dx=p.x-q.x,dy=p.y-q.y,t=1;
    if(dx) t=Math.min(t,((dx>0?b.r:b.l)-q.x)/dx);
    if(dy) t=Math.min(t,((dy>0?b.b:b.t)-q.y)/dy);
    return t<1?{x:q.x+dx*t,y:q.y+dy*t}:q;
  }
  /* one link drawn: a dark halo under the colour so it reads on a light
     page and a dark one, and a wide clear line on top to click */
  function lnkStroke(svg,x1,y1,x2,y2,col,mk,dash,data,pre){
    var g=lnkSvg('g',{'class':'lnk-ln'});
    var d='M'+x1.toFixed(1)+','+y1.toFixed(1)+' L'+x2.toFixed(1)+','
      +y2.toFixed(1);
    g.appendChild(lnkSvg('path',{d:d,'class':'lnk-halo'}));
    var ln=lnkSvg('path',{d:d,'class':'lnk-col',stroke:col});
    if(mk) ln.setAttribute('marker-end','url(#'+pre+mk+')');
    if(dash) ln.setAttribute('stroke-dasharray',dash);
    g.appendChild(ln);
    var hit=lnkSvg('path',{d:d,'class':'lnk-hit'});
    g.appendChild(hit);
    g.__lnk=data;
    svg.appendChild(g);
    (svg.__segs=svg.__segs||[]).push({x1:x1,y1:y1,x2:x2,y2:y2,d:data});
    return g;
  }
  /* two links, or two clones: the pairs a slide's lines are drawn for */
  function lnkPairs(sc,si){
    var pairs=[],by={};
    sc.edges.forEach(function(e){
      if(e.from.si!==si&&e.to.si!==si) return;
      var key=lnkKey(e.from)+'>'+lnkKey(e.to);
      var p=by[key];
      if(!p){p=by[key]={kind:'lnk',from:e.from,to:e.to,ks:[]};pairs.push(p);}
      p.ks.push(e.k);
    });
    pairs.forEach(function(p){
      p.ks.sort(function(x,y){
        return lnkTypeIdx(x)-lnkTypeIdx(y);});});
    return pairs;
  }
  function lnkTypeIdx(k){
    for(var i=0;i<LNK_TYPES.length;i++) if(LNK_TYPES[i][0]===k) return i;
    return 99;
  }
  /* the clones touching one slide, as link pairs: the first clone in the
     deck to each other, object by object, carrying what they share */
  function lnkClonePairs(si){
    var out=[];
    Object.keys(cmpStore()).forEach(function(id){
      var gs=cmpInstances(id),ks=cmpTypesOf(cmpStore()[id]),first=gs[0];
      gs.slice(1).forEach(function(g){
        if(first.si!==si&&g.si!==si) return;
        var A=pres.slides[first.si].annots,B=pres.slides[g.si].annots;
        g.idxs.forEach(function(i){
          first.idxs.forEach(function(j){
            if(A[j].ci!==B[i].ci) return;
            out.push({kind:'lnk',ks:ks,
              from:{si:first.si,i:j,a:A[j]},to:{si:g.si,i:i,a:B[i]},
              clone:{id:id,si:g.si,a:first,b:g}});
          });
        });
      });
    });
    return out;
  }
  var LNK_LINE='#e8860c';
  /* the arrowhead at a line's end, on what the object is linked to */
  function lnkTri(g,x1,y1,x2,y2){
    var dx=x2-x1,dy=y2-y1,len=Math.sqrt(dx*dx+dy*dy)||1,ux=dx/len,uy=dy/len;
    var L=13,B=6.5,bx=x2-ux*L,by=y2-uy*L;
    g.insertBefore(lnkSvg('path',{'class':'lnk-tri',fill:LNK_LINE,
      d:'M'+x2.toFixed(1)+','+y2.toFixed(1)
        +' L'+(bx-uy*B).toFixed(1)+','+(by+ux*B).toFixed(1)
        +' L'+(bx+uy*B).toFixed(1)+','+(by-ux*B).toFixed(1)+' Z'}),
      g.lastChild);
  }
  function lnkPaint(layer){
    if(!layer||!stage||layer!==stage.querySelector('.annot-layer')) return;
    $$('.an-lnk,.an-lnkstub',layer).forEach(function(e){e.remove();});
    $$('.an-lnktarget,.an-lnkfollow',layer).forEach(function(e){
      e.classList.remove('an-lnktarget','an-lnkfollow');});
    if(mode!=='edit'||!(lnkLinesOn||lnkColoursOn||lnkGroupOn
      ||lnkSnipOn||lnkAllOn)) return;
    var s=pres.slides[cur]; if(!s) return;
    var lr=layer.getBoundingClientRect(),W=lr.width,H=lr.height;
    if(!W||!H) return;
    var sc=lnkScan(),pairs=lnkPairs(sc,cur).concat(lnkClonePairs(cur));
    var sel=selIdxs().filter(function(i){return typeof i==='number';})
      .map(function(i){return (s.annots||[])[i];}).filter(Boolean);
    if(lnkGroupOn&&sel.length&&!lnkAllOn){
      var connected=lnkConnected(sc,sel);
      pairs=pairs.filter(function(p){
        return connected.indexOf(p.from.a)>=0||connected.indexOf(p.to.a)>=0;});
    } else if(sel.length&&!lnkAllOn){
      pairs=pairs.filter(function(p){
        return sel.indexOf(p.from.a)>=0||sel.indexOf(p.to.a)>=0;});
    } else if(!lnkSnipOn&&!lnkAllOn) return;
    /* Show only. A line left standing by a type stands for that type alone,
       so snipping it takes what is visible and no more. */
    if(lnkOnly){
      pairs=pairs.map(function(p){
        var ks=p.ks.filter(lnkShown);
        return ks.length===p.ks.length?p
          :{kind:p.kind,from:p.from,to:p.to,ks:ks,only:ks,clone:p.clone};
      }).filter(function(p){return p.ks.length;});
    }
    /* The arrow points from the follower to what it follows. Those roles
       are coloured differently, whether arrows are on or the quiet
       colour-only view is chosen. */
    var targets={},followers={};
    pairs.forEach(function(p){
      if(p.from.si===cur) targets[p.from.i]=1;
      if(p.to.si===cur) followers[p.to.i]=1;
    });
    Object.keys(targets).forEach(function(i){
      var el=layer.querySelector('.an-item[data-idx="'+i+'"]');
      if(el) el.classList.add('an-lnktarget');});
    Object.keys(followers).forEach(function(i){
      var el=layer.querySelector('.an-item[data-idx="'+i+'"]');
      if(el) el.classList.add('an-lnkfollow');});
    if(!(lnkLinesOn||lnkGroupOn||lnkSnipOn||lnkAllOn)) return;
    if(!pairs.length&&!lnkSnipOn) return;
    var pre='jvlnk-',svg=lnkSvg('svg',{'class':'an-lnk'+(lnkSnipOn?' snip':''),
      viewBox:'0 0 '+W+' '+H,preserveAspectRatio:'none'});
    svg.__segs=[];
    function px(b){return {l:b.l*W/100,r:b.r*W/100,t:b.t*H/100,b:b.b*H/100};}
    function boxAt(x){
      var r=annotRectPct(layer,s,x.i);
      return r?px(r):null;
    }
    var both={},stubs={},order=[];
    pairs.forEach(function(p){both[lnkKey(p.from)+'>'+lnkKey(p.to)]=1;});
    var chip=layer.querySelector('.an-cmpchip'),cb=null;
    if(chip){
      var cr=chip.getBoundingClientRect();
      cb={l:cr.left-lr.left-4,r:cr.right-lr.left+4,
        t:cr.top-lr.top-4,b:cr.bottom-lr.top+4};
    }
    pairs.forEach(function(p){
      var here0=p.from.si===cur,here1=p.to.si===cur;
      if(here0&&here1){
        var b0=boxAt(p.from),b1=boxAt(p.to); if(!b0||!b1) return;
        var c0x=(b0.l+b0.r)/2,c0y=(b0.t+b0.b)/2,c1x=(b1.l+b1.r)/2,
          c1y=(b1.t+b1.b)/2,dx=c1x-c0x,dy=c1y-c0y;
        var len=Math.sqrt(dx*dx+dy*dy)||1,nx=-dy/len,ny=dx/len;
        /* 5: past the 2px outline, 3px off the box (.an-lnklit) */
        var p0=lnkEdgePt(b0,dx,dy,5),p1=lnkEdgePt(b1,-dx,-dy,5);
        /* boxes that overlap: from middle to middle */
        var over=(p1.x-p0.x)*dx+(p1.y-p0.y)*dy<=0;
        if(over){p0={x:c0x,y:c0y};p1={x:c1x,y:c1y};}
        var e0=lnkClearOf(p0,p1,cb),e1=lnkClearOf(p1,p0,cb);
        p0=e0;p1=e1;
        /* linked both ways: two lines, side by side */
        var o=both[lnkKey(p.to)+'>'+lnkKey(p.from)]?5:0;
        var g=lnkStroke(svg,p1.x+nx*o,p1.y+ny*o,p0.x+nx*o,p0.y+ny*o,
          LNK_LINE,'','',{pair:p,k:null},pre);
        lnkTri(g,p1.x+nx*o,p1.y+ny*o,p0.x+nx*o,p0.y+ny*o);
        /* a line from middle to middle runs across both objects, and since
           the lines are on until turned off its wide clear line would take
           the click meant for the object under it. It is drawn and not
           clicked, except while snipping. */
        if(over&&!lnkSnipOn){
          var hz=g.querySelector('.lnk-hit'); if(hz) hz.remove();}
        return;
      }
      /* one end on another slide: a label, one a slide and a direction */
      var mine=here0?p.from:p.to,other=here0?p.to:p.from;
      var key=lnkKey(mine)+'|'+other.si+'|'+(here0?'o':'i');
      if(!stubs[key]){
        stubs[key]={mine:mine,si:other.si,out:here0,list:[]};
        order.push(key);
      }
      stubs[key].list.push({p:p,o:other});
    });
    /* a short arrow at the box's middle, off its outline, to a label in the
       line's own colour; several stack round the middle. Into the box when
       the object over there follows this one, out to the label when this one
       is linked to that one. */
    var nth={},cnt={};
    order.forEach(function(key){
      var ck=lnkKey(stubs[key].mine);cnt[ck]=(cnt[ck]||0)+1;});
    order.forEach(function(key){
      var st=stubs[key],bb=boxAt(st.mine); if(!bb) return;
      var mk=lnkKey(st.mine),n=nth[mk]=(nth[mk]||0)+1;
      var right=bb.r+110<W,sx=right?bb.r+5:bb.l-5,sy=Math.min(H-14,Math.max(14,
        (bb.t+bb.b)/2+(n-1-(cnt[mk]-1)/2)*30));
      var ex=right?sx+30:sx-30;
      var x0=st.out?ex:sx,x1=st.out?sx:ex;
      var d={pair:st.list[0].p,k:null,
        pairs:st.list.map(function(q){return q.p;}),list:st.list};
      var sg=lnkStroke(svg,x0,sy,x1,sy,LNK_LINE,'','',d,pre);
      lnkTri(sg,x0,sy,x1,sy);
      var one=st.list.length===1;
      var lb=document.createElement('button');
      lb.type='button';lb.className='an-lnkstub';
      lb.textContent='Slide '+slideNo(st.si)
        +(one?'':(', '+st.list.length+' objects'));
      lb.title=st.list.map(function(q){return lnkShort(q.o.a);}).join(', ')
        +' \u2014 click to go there';
      lb.style.top=(sy/H*100)+'%';
      if(right) lb.style.left=(ex/W*100)+'%';
      else {lb.style.right=((W-ex)/W*100)+'%';lb.classList.add('left');}
      ['pointerdown','dblclick'].forEach(function(t){
        lb.addEventListener(t,function(e){e.stopPropagation();});});
      /* snipping, a press on the label is a cut that starts there -- a
         click snips this link, a drag whatever it crosses */
      lb.addEventListener('mousedown',function(e){
        e.stopPropagation();
        if(lnkSnipOn) lnkSvgDown(layer,svg,e,sg);
      });
      lb.addEventListener('click',function(e){
        e.stopPropagation();
        if(lnkSnipOn) return;
        if(one) lnkGoTo(st.list[0].o);
        else lnkStubMenu(st.list,e.clientX,e.clientY);
      });
      layer.appendChild(lb);
    });
    svg.addEventListener('mousedown',function(e){lnkSvgDown(layer,svg,e);});
    ['pointerdown','dblclick','contextmenu'].forEach(function(t){
      svg.addEventListener(t,function(e){
        if(lnkSnipOn||(e.target&&e.target.classList
           &&e.target.classList.contains('lnk-hit'))) e.stopPropagation();
      });
    });
    svg.addEventListener('click',lnkSvgClick);
    layer.appendChild(svg);
  }
  /* several objects behind one "Slide 2" label: each a click away */
  function lnkStubMenu(list,cx,cy){
    var old=$('#lnk-menu'); if(old) overlayDrop(old);
    var m=document.createElement('div');
    m.className='sh-menu match-menu cmp-menu lnk-menu';m.id='lnk-menu';
    list.forEach(function(q){
      lnkActRow(m,'locate',lnkShort(q.o.a),'Go to slide '+slideNo(q.o.si)
        +' with this object selected',function(){
          overlayDrop(m);lnkGoTo(q.o);});
    });
    lnkMenuMount(m,cx,cy);
  }
  /* a clone's box on the slide, in the layer's pixels */
  function lnkInstPx(si,id,inst,W,H){
    var b=cmpInstBox(si,id,inst); if(!b) return null;
    return {l:b.l*W/100,r:b.r*W/100,t:b.t*H/100,b:b.b*H/100};
  }
  function lnkRepaint(){
    var l=stage&&stage.querySelector('.annot-layer');
    /* the label too, which says what Show only hid and names what its click
       does (cmpChipPaint draws the lines after it) */
    if(l) cmpChipPaint(l);
  }
  /* The label and the lines follow what they are on. Both are drawn by
     paintSel, where the box is at that moment, and a box grows without one:
     words typed, a size changed, a picture loading, a drag. So the boxes
     they are drawn on are watched, only those, and only while there is a
     label or a line, so nothing watches a plain slide. The redraw is a
     frame later, not inside the observer: this draws in the layer, and a
     size changed by what an observer does is the browser's loop error. */
  var lnkRO=null,lnkRORaf=0;
  function lnkWatch(layer){
    if(typeof ResizeObserver==='undefined') return;
    if(lnkRO) lnkRO.disconnect();
    if(!layer||!layer.querySelector('.an-cmpchip,svg.an-lnk')) return;
    if(!lnkRO) lnkRO=new ResizeObserver(lnkResized);
    $$('.an-item.sel,.an-item.an-lnktarget,.an-item.an-lnkfollow',layer)
    .forEach(function(el){
      el.__lnkW=el.offsetWidth;el.__lnkH=el.offsetHeight;
      lnkRO.observe(el);
    });
  }
  function lnkResized(list){
    var grew=list.some(function(en){
      var el=en.target;
      return el.__lnkW!==el.offsetWidth||el.__lnkH!==el.offsetHeight;});
    if(!grew||lnkRORaf) return;
    lnkRORaf=requestAnimationFrame(function(){
      lnkRORaf=0;
      var l=stage&&stage.querySelector('.annot-layer');
      if(l&&mode==='edit') cmpChipPaint(l);
    });
  }
  function lnkGoTo(x){
    if(!x||!pres.slides[x.si]) return;
    cmpGoTo({si:x.si,idxs:[x.i]});
  }
  /* A press on the lines. Snipping, it starts a cut. Otherwise a press on
     a line is only kept from the slide, which would take it for a press on
     what is under the line; the click that follows opens what the line is
     (lnkSvgClick). */
  function lnkSvgDown(layer,svg,e,g0){
    var onHit=!!(e.target&&e.target.classList
      &&e.target.classList.contains('lnk-hit'));
    if(!lnkSnipOn&&!onHit) return;
    if(e.button!==0) return;
    e.preventDefault();e.stopPropagation();
    if(!lnkSnipOn) return;
    var g=g0||(onHit?e.target.parentNode:null);
    var sr=svg.getBoundingClientRect(),
      sx=svg.viewBox.baseVal.width/(sr.width||1),
      sy=svg.viewBox.baseVal.height/(sr.height||1);
    var x0=(e.clientX-sr.left)*sx,y0=(e.clientY-sr.top)*sy;
    var cut=lnkSvg('path',{'class':'lnk-cut'});
    svg.appendChild(cut);
    var x1=x0,y1=y0;
    function mm(ev){
      x1=(ev.clientX-sr.left)*sx;y1=(ev.clientY-sr.top)*sy;
      cut.setAttribute('d','M'+x0+','+y0+' L'+x1+','+y1);
    }
    function mu(){
      document.removeEventListener('mousemove',mm,true);
      document.removeEventListener('mouseup',mu,true);
      cut.remove();
      var hits=[];
      if(Math.abs(x1-x0)+Math.abs(y1-y0)<4){
        if(g&&g.__lnk) hits.push(g.__lnk);
      } else (svg.__segs||[]).forEach(function(sg){
        if(lnkCross(x0,y0,x1,y1,sg.x1,sg.y1,sg.x2,sg.y2)) hits.push(sg.d);
      });
      if(hits.length) lnkSnip(hits);
    }
    document.addEventListener('mousemove',mm,true);
    document.addEventListener('mouseup',mu,true);
  }
  /* A click on a line opens what that line is. On the click, not the
     press: a menu the press had opened would be open already when its own
     click is weighed (45-images pressBoot), and be closed as one the click
     was outside of. */
  function lnkSvgClick(e){
    e.stopPropagation();
    var t=e.target,
      g=t&&t.classList&&t.classList.contains('lnk-hit')?t.parentNode:null;
    if(lnkSnipOn||!g||!g.__lnk) return;
    if(g.__lnk.list&&g.__lnk.list.length>1)
      lnkStubMenu(g.__lnk.list,e.clientX,e.clientY);
    else lnkLineMenu(g.__lnk,e.clientX,e.clientY);
  }
  /* do two segments cross? */
  function lnkCross(ax,ay,bx,by,cx,cy,dx,dy){
    function side(px,py,qx,qy,rx,ry){
      return (qx-px)*(ry-py)-(qy-py)*(rx-px);}
    var d1=side(cx,cy,dx,dy,ax,ay),d2=side(cx,cy,dx,dy,bx,by),
      d3=side(ax,ay,bx,by,cx,cy),d4=side(ax,ay,bx,by,dx,dy);
    return ((d1>0)!==(d2>0))&&((d3>0)!==(d4>0));
  }
  /* Snip: every line cut goes, as one undo step. A clone's line lets
     that clone go, as Unlink does. */
  function lnkSnip(hits){
    var sc=lnkScan(),n=0,done=[],all=[];
    /* a label for several objects cuts each of them */
    hits.forEach(function(h){
      if(h.pairs) h.pairs.forEach(function(p){all.push({pair:p,k:null});});
      else all.push(h);
    });
    all.forEach(function(h){
      /* a clone's line lets that clone go */
      if(h.pair&&h.pair.clone) h={clone:h.pair.clone};
      if(h.clone){
        var c=h.clone,sl=pres.slides[c.si],key='c'+c.b.inst;
        if(done.indexOf(key)>=0) return;
        done.push(key);
        (sl.annots||[]).forEach(function(a){
          if(a&&a.cmp===c.id&&a.cinst===c.b.inst){
            delete a.cmp;delete a.ci;delete a.cinst;}});
        n++;
        return;
      }
      var p=h.pair,k2=lnkKey(p.from)+'>'+lnkKey(p.to)+'|'+(h.k||'*');
      if(done.indexOf(k2)>=0) return;
      done.push(k2);
      /* the scan this pair came from may be older: find its ends again */
      var L=lnkFind(sc,p.from.a),F=lnkFind(sc,p.to.a);
      if(L&&F) (h.k||!p.only?[h.k]:p.only).forEach(function(k){
        n+=lnkDrop(sc,L,F,k);});
    });
    if(!n){toast('No link there');return;}
    if(typeof cmpDoorSync==='function') cmpDoorSync();
    markDirty();refresh();
    toast('Removed '+n+' link'+(n===1?'':'s'));
    if(typeof showFmt==='function') showFmt();
  }
  function lnkFind(sc,a){
    var hit=null;
    (pres.slides||[]).forEach(function(sl,si){
      (sl.annots||[]).forEach(function(b,i){
        if(b===a&&!hit) hit={si:si,i:i,a:b};});
    });
    return hit;
  }
  /* ---- Snip mode ----
     While it is on, the slide is a cutting board: drag across a line to cut
     it, or click one. The lines show for as long as it is on, Esc or the
     button again ends it, and nothing on the slide is moved. */
  function lnkSnipKey(e){
    if(e.key!=='Escape'||!lnkSnipOn) return;
    e.preventDefault();e.stopPropagation();
    lnkSnipSet(false);
  }
  function lnkSnipSet(on){
    on=!!on;
    if(on===lnkSnipOn) return;
    lnkSnipOn=on;
    if(on){
      document.addEventListener('keydown',lnkSnipKey,true);
      toast('Drag across a link line to remove it. Esc stops',6000);
    } else document.removeEventListener('keydown',lnkSnipKey,true);
    if(typeof deckEl!=='undefined'&&deckEl)
      deckEl.classList.toggle('lnk-snipping',on);
    lnkRepaint();
    lnkBarSync();
  }
  /* Link lines are on until turned off. The choice is kept by the browser,
     and a selected linked object always shows its lines and outline unless
     this browser turned them off, kept as '0'. An old '' (off, or never
     set) reads as on. */
  function lnkLinesSet(on){
    lnkLinesOn=!!on;
    lsSet(LNK_LINES_KEY,lnkLinesOn?'1':'0',true);
    lnkRepaint();
    lnkBarSync();
  }
  function lnkColoursSet(on){
    lnkColoursOn=!!on;
    lsSet(LNK_COLOURS_KEY,lnkColoursOn?'1':'',true);
    lnkRepaint();lnkBarSync();
  }
  /* ---- Show all links, and Show only ----
     Link lines are the selected object's; this is every link on the slide,
     selected or not. Show only applies to both and filters by type. The
     rows are built into whichever menu is opening, so they always say what
     is on. */
  function lnkShown(k){
    var t=lnkTypeOf(k);
    return !lnkOnly||lnkOnly.indexOf((t&&t[3])||k)>=0;
  }
  function lnkAllSet(on){
    lnkAllOn=!!on;
    if(lnkAllOn){lnkGroupOn=false;lsSet(LNK_GROUP_KEY,'',true);}
    lsSet(LNK_ALL_KEY,lnkAllOn?'1':'',true);
    lnkRepaint();
    lnkBarSync();
  }
  function lnkGroupSet(on){
    lnkGroupOn=!!on;
    if(lnkGroupOn){lnkAllOn=false;lsSet(LNK_ALL_KEY,'',true);}
    lsSet(LNK_GROUP_KEY,lnkGroupOn?'1':'',true);
    lnkRepaint();lnkBarSync();
  }
  /* Show only lasts while the page is open. It is forgotten on a reload,
     and one kept by an older build is cleared at boot (lnkBoot), so a
     stale filter cannot hide every link line while the label still says
     "2 objects linked". */
  function lnkOnlySet(list){
    lnkOnly=(list&&list.length)?list:null;
    lnkRepaint();
    lnkBarSync();
  }
  function lnkTypeRow(k){
    for(var i=0;i<LNK_TYPES.length;i++) if(LNK_TYPES[i][0]===k)
      return LNK_TYPES[i];
    return null;
  }
  function lnkTypeLabel(r){
    if(r[0]==='text') return 'All text settings';
    if(r[0]==='fill') return 'All fill and border settings';
    return r[3]?LNK_AXES[r[3]]:r[1];
  }
  /* A broad link carries all its narrower rows. Do not store both: that
     made a list which looked duplicated also behave ambiguously. */
  var LNK_OVERLAPS={
    text:['font','textSize','textColor','textOpacity','textFx','textAlign',
      'textSpace'],
    fill:['boxFill','bgOpacity','border','opacity','shadow','picture']};
  function lnkOverlapKeys(k){
    if(LNK_OVERLAPS[k]) return LNK_OVERLAPS[k].slice();
    var out=[];
    Object.keys(LNK_OVERLAPS).forEach(function(parent){
      if(LNK_OVERLAPS[parent].indexOf(k)>=0) out.push(parent);});
    return out;
  }
  function lnkShowRows(host,withSel){
    $$('.lnk-show',host).forEach(function(o){o.remove();});
    var box=document.createElement('div');box.className='lnk-show';
    function again(){lnkShowRows(host,withSel);}
    if(withSel) lnkCheckRow(box,lnkColoursOn,'#22c55e','Colour only',
      'Colour linked objects instead of drawing arrows',
      function(){lnkColoursSet(!lnkColoursOn);again();});
    if(withSel) lnkCheckRow(box,lnkLinesOn,LNK_LINE,'Selected object',
      'An arrow for each link on the selected object',function(){
        lnkLinesSet(!lnkLinesOn);again();});
    if(withSel) lnkCheckRow(box,lnkGroupOn,'#a78bfa','Connected group',
      'All objects linked to the selected one, directly or through '
        +'others',function(){
        lnkGroupSet(!lnkGroupOn);again();});
    var all=lnkCheckRow(box,lnkAllOn,LNK_LINE,
      isStarboard()?'Entire board':'Entire slide',
      'An arrow for every link on this slide, whatever is selected',
      function(){lnkAllSet(!lnkAllOn);again();});
    all.id='lnk-show-all';
    var consolidate=lnkActRow(box,'route','Consolidate links',
      'Link every copy straight to the original',
      lnkConsolidateStart);
    consolidate.id='lnk-consolidate';
    menuHead(box,'Show only');
    var allGrid=document.createElement('div');allGrid.className='cmp-grid';
    box.appendChild(allGrid);
    lnkCheckRow(allGrid,!lnkOnly,LNK_LINE,'All types',
      'Link lines of every type',function(){lnkOnlySet(null);again();});
    LNK_TYPE_GROUPS.forEach(function(group){
      var rows=[];
      group[1].forEach(function(k){
        var r=lnkTypeRow(k);
        if(k==='anim'&&(isLogbook()||isStarboard())) return;
        if(r&&(!r[3]||r[0]===r[3])) rows.push(r);
      });
      var active=rows.filter(function(r){
        return !!lnkOnly&&lnkOnly.indexOf((r[3]||r[0]))>=0;});
      var fold=document.createElement('details');fold.className='lnk-filter';
      fold.open=active.length>0;
      var sum=document.createElement('summary');
      sum.textContent=lnkGroupName(group)+(active.length?', '+active.length:'');
      fold.appendChild(sum);
      var grid=document.createElement('div');grid.className='cmp-grid';
      fold.appendChild(grid);
      rows.forEach(function(r){
        var key=r[3]||r[0],on=!!lnkOnly&&lnkOnly.indexOf(key)>=0;
        var fr=lnkCheckRow(grid,on,LNK_COL[key],lnkTypeLabel(r),
          'Show only this type of link line',function(){
            var now=(lnkOnly||[]).filter(function(k){return k!==key;});
            if(!on) now.push(key);
            lnkOnlySet(now);again();
          });
        if(!r[3]) lnkTypeMark(fr,key);
        });
      box.appendChild(fold);
    });
    host.appendChild(box);
  }
  /* Replace a same-property chain A -> B -> C with A -> B and A -> C.
     Intermediate objects keep their own link; only the downstream link is
     shortened. Cycles stop where they started and are left untouched. */
  function lnkConsolidatePlan(sc){
    var out=[];
    sc.edges.forEach(function(edge){
      var src=edge.from,seen=[edge.to.a],next=null;
      while(seen.indexOf(src.a)<0){
        seen.push(src.a);next=null;
        for(var i=0;i<sc.edges.length;i++){
          if(sc.edges[i].to.a===src.a&&sc.edges[i].k===edge.k){
            next=sc.edges[i].from;break;
          }
        }
        if(!next) break;
        src=next;
      }
      if(next&&seen.indexOf(src.a)>=0) return; /* a cycle */
      if(src.a!==edge.from.a) out.push({edge:edge,src:src});
    });
    return out;
  }
  function lnkConsolidateStart(){
    if(lnkConsolidating) return;
    var sc=lnkScan(),plan=lnkConsolidatePlan(sc);
    if(!plan.length){toast('Links are already consolidated');return;}
    lnkConsolidating=true;
    lnkAllOn=true;lnkGroupOn=false;
    lsSet(LNK_ALL_KEY,'1',true);lsSet(LNK_GROUP_KEY,'',true);
    if(deckEl) deckEl.classList.add('lnk-consolidating');
    lnkRepaint();lnkBarSync();
    toast('Consolidating links…',1400);
    setTimeout(function(){
      var changed=0;
      plan.forEach(function(p){
        if(!lnkDrop(sc,p.edge.from,p.edge.to,p.edge.k)) return;
        if(lnkAdd(sc,p.src,p.edge.to,p.edge.k)) changed++;
      });
      if(changed){markDirty();refresh();}
      setTimeout(function(){
        if(deckEl) deckEl.classList.remove('lnk-consolidating');
        lnkConsolidating=false;lnkRepaint();lnkBarSync();
        toast(changed+' link'+(changed===1?'':'s')
          +' connected directly to '+(changed===1?'its':'their')+' source. '
          +'Ctrl+Z undoes it.');
      },500);
    },800);
  }
  /* the one switch, from the label, Object info and Link's menu */
  function lnkLinesToggle(){
    lnkLinesSet(!lnkLinesOn);
    toast(lnkLinesOn?'Link lines on. Click a line to change it':'Link lines off');
  }
  /* ---- Click a line: what it is ----
     Every type, ticked for each link between the two objects this way
     round; Reverse direction; Snip; and the other slide, when one end is
     there. A line between clones says what the clones share and lets that
     clone go. Changes are made at once and the lines are drawn again under
     the menu. */
  function lnkMenuMount(m,cx,cy,host){
    (host||((typeof deckEl!=='undefined'&&deckEl)||document.body))
      .appendChild(m);
    m.hidden=true;
    overlayShow(null,m);
    new MutationObserver(function(){
      if(m.hidden&&m.parentNode) m.remove();
    }).observe(m,{attributes:true,attributeFilter:['hidden']});
    m.style.position='fixed';m.style.zIndex='250';
    m.style.right='auto';m.style.bottom='auto';
    var mw=m.offsetWidth||260,mh=m.offsetHeight||200;
    m.style.left=Math.round(Math.max(8,Math.min(cx+8,
      window.innerWidth-mw-8)))+'px';
    m.style.top=Math.round(Math.max(8,Math.min(cy+8,
      window.innerHeight-mh-8)))+'px';
  }
  function lnkSwatch(col,dash){
    return '<span class="lnk-sw'+(dash?' dash':'')+'" style="--lnk:'+col
      +'"></span>';
  }
  /* a type's icon, in its line colour, in place of the bare stroke
     (LNK_TYPE_IC). A type with no icon keeps the stroke. */
  function lnkTypeMark(row,k){
    var ic=LNK_TYPE_IC[k],sw=row.querySelector('.lnk-sw'),svg=ic&&bic(ic);
    if(!sw||!svg) return;
    var span=document.createElement('span');
    span.className='lnk-ic'+(k==='h'?' lnk-ic-turn':'');
    span.style.setProperty('--lnk',LNK_COL[k]);
    span.innerHTML=svg;
    row.replaceChild(span,sw);
  }
  function lnkCheckRow(m,on,col,label,tip,fn){
    var b=document.createElement('button');
    b.type='button';b.className='dbtn vw-opt cmp-chk'+(on?' on':'');
    b.setAttribute('role','checkbox');
    b.setAttribute('aria-checked',String(!!on));
    b.innerHTML=lnkSwatch(col)+' <span>'+esc(label)+'</span>';
    b.title=tip;
    b.addEventListener('click',function(e){e.stopPropagation();fn(b);});
    m.appendChild(b);
    return b;
  }
  function lnkActRow(m,ic,label,tip,fn){
    var b=document.createElement('button');
    b.type='button';b.className='dbtn vw-opt';
    b.innerHTML=bic(ic)+' <span>'+esc(label)+'</span>';
    b.title=tip;
    b.addEventListener('click',function(e){e.stopPropagation();fn(b);});
    m.appendChild(b);
    return b;
  }
  var lnkMenuAfter=null;   /* the link graph redraws itself after a change */
  /* the rows of a link and of a set of clones, one grid: `now` says what is
     on, `set` turns one on or off. Choosing a row of the X or the Y group
     turns the group's other off, wherever that is written, so every row is
     read back from `now`. */
  function lnkTypeGrid(m,now,set,objects,anyRelevant){
    var grid=document.createElement('div');grid.className='cmp-grid';
    m.appendChild(grid);
    var axisRows={};
    LNK_TYPE_GROUPS.forEach(function(group){
      var rows=group[1].map(lnkTypeRow).filter(function(r){
        /* Existing broad links remain removable after granular relevance
           rules make them unavailable for this particular object mix. */
        return r&&(lnkTypeRelevant(r[0],objects,anyRelevant)
          ||now().indexOf(r[0])>=0);
      });
      if(!rows.length) return;
      var head=document.createElement('div');head.className='hd-lab cmp-group-h';
      head.textContent=lnkGroupName(group);grid.appendChild(head);
      rows.forEach(function(r){
        /* an edge row sits under its axis's own heading, so it says which
           edge ("Left edges"), not the axis again */
        var row=lnkCheckRow(grid,now().indexOf(r[0])>=0,LNK_COL[r[0]],
          r[3]?r[1]:lnkTypeLabel(r),r[2],function(){
            var on=now().indexOf(r[0])<0;
            if(on) lnkOverlapKeys(r[0]).forEach(function(k){
              if(now().indexOf(k)>=0) set(k,false);});
            set(r[0],on);
            var have=now();
            [].forEach.call(m.querySelectorAll('.cmp-chk[data-k]'),function(o){
              var hit=have.indexOf(o.dataset.k)>=0;
              o.classList.toggle('on',hit);
              o.setAttribute('aria-checked',String(hit));
            });
          });
        row.dataset.k=r[0];
        if(r[3]){
          row.removeChild(row.querySelector('.lnk-sw'));
          row.insertAdjacentHTML('afterbegin',arIc(LNK_AXIS_IC[r[0]]));
          axisRows[r[0]]=row;
        } else lnkTypeMark(row,r[0]);
      });
    });
    lnkAxesLay(grid,axisRows);
  }
  function lnkLineMenu(d,cx,cy,host){
    var old=$('#lnk-menu'); if(old) overlayDrop(old);
    if(d.clone) return lnkCloneMenu(d.clone,cx,cy,host);
    if(d.pair&&d.pair.clone) return lnkCloneMenu(d.pair.clone,cx,cy,host);
    var p=d.pair,sc=lnkScan(),L=lnkFind(sc,p.from.a),F=lnkFind(sc,p.to.a);
    if(!L||!F) return;
    var m=document.createElement('div');
    m.className='sh-menu match-menu cmp-menu cmp-pop lnk-menu';m.id='lnk-menu';
    var h=document.createElement('div');h.className='cmp-pop-h';
    h.textContent='\u201c'+lnkShort(F.a)+'\u201d is linked to \u201c'
      +lnkShort(L.a)+'\u201d';
    m.appendChild(h);
    function now(){
      return lnkEdgesOf(lnkScan(),F.a).filter(function(e){
        return e.from.a===L.a&&e.to.a===F.a;}).map(function(e){return e.k;});
    }
    function changed(){
      markDirty();refresh();
      if(lnkMenuAfter) lnkMenuAfter();
      if(typeof showFmt==='function') showFmt();
    }
    menuHead(m,'link type');
    lnkTypeGrid(m,now,function(k,on){
      var sc2=lnkScan(),L2=lnkFind(sc2,L.a),F2=lnkFind(sc2,F.a);
      if(!L2||!F2) return;
      if(on){lnkAdd(sc2,L2,F2,k);lnkApply(L2,F2,[k]);}
      else lnkDrop(sc2,L2,F2,k);
      changed();
    },[L.a,F.a]);
    menuHead(m,'this link');
    lnkActRow(m,'swap','Reverse direction','\u201c'+lnkShort(L.a)
      +'\u201d is linked to \u201c'+lnkShort(F.a)+'\u201d instead, and takes '
      +'its '+lnkTypesSay(now()).toLowerCase()+' now',function(){
        overlayDrop(m);
        var sc2=lnkScan(),L2=lnkFind(sc2,L.a),F2=lnkFind(sc2,F.a);
        if(!L2||!F2) return;
        var ks=now();
        ks.forEach(function(k){lnkDrop(sc2,L2,F2,k);});
        ks.forEach(function(k){lnkAdd(sc2,F2,L2,k);});
        lnkApply(F2,L2,ks);
        changed();
        toast('Reversed: \u201c'+lnkShort(L.a)+'\u201d is now linked to \u201c'
          +lnkShort(F.a)+'\u201d');
      });
    var nk=now().length;
    lnkActRow(m,'cut','Snip '+(nk===1?'this link':('these '+nk+' links')),
      'Remove '+(nk===1?'the link':'every link')+' between \u201c'
      +lnkShort(L.a)+'\u201d and \u201c'+lnkShort(F.a)+'\u201d. Each keeps '
      +'its current look',function(){
        overlayDrop(m);
        lnkSnip([{pair:{from:L,to:F},k:null}]);
        if(lnkMenuAfter) lnkMenuAfter();
      });
    [L,F].forEach(function(x){
      if(x.si===cur) return;
      lnkActRow(m,'locate','Go to slide '+slideNo(x.si),'Go to slide '+slideNo(x.si)
        +' with \u201c'+lnkShort(x.a)+'\u201d selected',function(){
          overlayDrop(m);
          var g=$('#lnk-graph'); if(g) overlayDrop(g);
          lnkGoTo(x);
        });
    });
    lnkMenuMount(m,cx,cy,host);
  }
  function lnkCloneMenu(c,cx,cy,host){
    var def=cmpStore()[c.id]; if(!def) return;
    var m=document.createElement('div');
    m.className='sh-menu match-menu cmp-menu cmp-pop lnk-menu';m.id='lnk-menu';
    var h=document.createElement('div');h.className='cmp-pop-h';
    h.textContent='Clones of \u201c'+(def.name||'Clones')+'\u201d';
    m.appendChild(h);
    menuHead(m,'clones share');
    function now(){return cmpTypesOf(cmpStore()[c.id]||def);}
    lnkTypeGrid(m,now,function(k,on){
      var keys=now().filter(function(q){return q!==k;}),t=lnkTypeOf(k);
      /* one row of a group: the group's others go off */
      if(on&&t[3]) LNK_TYPES.forEach(function(r){
        if(r[3]===t[3]) keys=keys.filter(function(q){return q!==r[0];});});
      if(on) keys.push(k);
      cmpTypesSet(c.id,keys,c.si,c.a.inst);
      refresh();
      if(lnkMenuAfter) lnkMenuAfter();
    },def.items,true);
    menuHead(m,'this clone');
    lnkActRow(m,'unlink','Unlink this clone','This clone becomes an '
      +'ordinary object and keeps its current look; the other clones stay '
      +'clones',function(){
        overlayDrop(m);
        lnkSnip([{clone:c}]);
        if(lnkMenuAfter) lnkMenuAfter();
      });
    lnkMenuMount(m,cx,cy,host);
  }
  /* ---- The link graph ----
     "Show link graph" opens a pop-up with the object clicked on at the
     left, every object linked to it in the next column, and the objects
     linked to those in the one after. These are the Tree view's lanes, each
     lane ordered by the places of its neighbours in the lane before
     (barycenter), so the lines cross less. Links are the slide's coloured
     arrows; clones are dashed grey. A click on an object goes to it; a
     click on a line is the same menu as on the slide. */
  function lnkGraphOf(sc,root){
    var nodes=[],at=new Map(),adj=new Map();
    function node(x){
      var n=at.get(x.a);
      if(!n){n={x:x,id:nodes.length,d:-1,nb:[]};nodes.push(n);at.set(x.a,n);}
      return n;
    }
    var rels=[];
    sc.edges.forEach(function(e){
      rels.push({kind:'lnk',a:e.from,b:e.to,k:e.k});});
    Object.keys(cmpStore()).forEach(function(id){
      var gs=cmpInstances(id);
      if(gs.length<2) return;
      var first=gs[0],sl0=pres.slides[first.si];
      gs.slice(1).forEach(function(g){
        var sl=pres.slides[g.si];
        g.idxs.forEach(function(i){
          var b=sl.annots[i],m=null;
          first.idxs.forEach(function(j){
            var a=sl0.annots[j];if(a&&b&&a.ci===b.ci) m=j;});
          if(m==null) return;
          rels.push({kind:'clone',a:{si:first.si,i:m,a:sl0.annots[m]},
            b:{si:g.si,i:i,a:b},
            c:{id:id,a:first,b:g,si:g.si}});
        });
      });
    });
    rels.forEach(function(r){
      var ka=r.a.a,kb=r.b.a;
      if(!adj.has(ka)) adj.set(ka,[]);
      if(!adj.has(kb)) adj.set(kb,[]);
      adj.get(ka).push(r.b);adj.get(kb).push(r.a);
    });
    var r0=node(root);r0.d=0;
    var q=[r0];
    while(q.length&&nodes.length<80){
      var n=q.shift();
      (adj.get(n.x.a)||[]).forEach(function(y){
        var m=node(y);
        if(m.d<0){m.d=n.d+1;q.push(m);}
      });
    }
    nodes=nodes.filter(function(n){return n.d>=0;});
    var inG=new Map();nodes.forEach(function(n){inG.set(n.x.a,n);});
    var links=[],byPair={};
    rels.forEach(function(r){
      var na=inG.get(r.a.a),nb=inG.get(r.b.a);
      if(!na||!nb) return;
      na.nb.push(nb);nb.nb.push(na);
      if(r.kind==='clone'){links.push({kind:'clone',a:na,b:nb,c:r.c});return;}
      var key=na.id+'>'+nb.id,p=byPair[key];
      if(!p){p=byPair[key]={kind:'lnk',a:na,b:nb,ks:[],
        pair:{from:r.a,to:r.b}};links.push(p);}
      p.ks.push(r.k);
    });
    links.forEach(function(l){
      if(l.ks) l.ks.sort(function(x,y){return lnkTypeIdx(x)-lnkTypeIdx(y);});});
    /* the lanes, each ordered by its neighbours in the lane before */
    var lanes=[];
    nodes.forEach(function(n){(lanes[n.d]=lanes[n.d]||[]).push(n);});
    lanes.forEach(function(lane,d){
      if(d>0) lane.forEach(function(n){
        var ps=n.nb.filter(function(y){return y.d===d-1;});
        n.bc=ps.length?ps.reduce(function(s2,y){return s2+y.row;},0)/ps.length
          :1e9;
      });
      if(d>0) lane.sort(function(p2,q2){return p2.bc-q2.bc;});
      lane.forEach(function(n,r){n.row=r;});
    });
    return {nodes:nodes,links:links,lanes:lanes};
  }
  var LNK_GW=210,LNK_GH=46,LNK_GX=96,LNK_GY=16,LNK_GP=18;
  function lnkGraphOpen(root){
    var old=$('#lnk-graph'); if(old) overlayDrop(old);
    if(!root){
      var s=pres.slides[cur],i=selAnnot;
      var a=(s&&typeof i==='number')?(s.annots||[])[i]:null;
      if(!a){toast('Select an object first');return;}
      root={si:cur,i:i,a:a};
    }
    var m=document.createElement('div');
    m.className='sh-menu lnk-graph';m.id='lnk-graph';
    m.setAttribute('role','dialog');
    m.setAttribute('aria-label','Link graph');
    var rootA=root.a;
    function draw(){
      /* a line's menu open over the graph stays open while it redraws */
      var keep=m.querySelector('#lnk-menu');
      if(keep) keep.remove();
      drawGraph();
      if(keep) m.appendChild(keep);
    }
    function drawGraph(){
      m.innerHTML='';
      var sc=lnkScan(),r0=lnkFind(sc,rootA);
      if(!r0){overlayDrop(m);return;}
      var G=lnkGraphOf(sc,r0);
      var hd=document.createElement('div');hd.className='lnk-g-head';
      var tt=document.createElement('div');tt.className='cmp-pop-h';
      tt.textContent='Link graph \u2014 \u201c'+lnkShort(rootA)+'\u201d';
      hd.appendChild(tt);
      var nl=0;G.links.forEach(function(l){nl+=l.ks?l.ks.length:1;});
      var sub=document.createElement('span');sub.className='lnk-g-sub';
      sub.textContent=(G.nodes.length-1)+' linked object'
        +(G.nodes.length===2?'':'s')+', '+nl+' link'+(nl===1?'':'s');
      hd.appendChild(sub);
      var cl=document.createElement('button');
      cl.type='button';cl.className='dbtn lnk-g-close';
      cl.innerHTML=bic('exit')+' Close';
      cl.title='Close the link graph';
      cl.addEventListener('click',function(e){
        e.stopPropagation();overlayDrop(m);});
      hd.appendChild(cl);
      m.appendChild(hd);
      if(G.nodes.length<2){
        var none=document.createElement('div');none.className='lnk-g-none';
        none.textContent='\u201c'+lnkShort(rootA)+'” is not linked to anything';
        m.appendChild(none);
        return;
      }
      var cols=G.lanes.length,rows=0;
      G.lanes.forEach(function(l){rows=Math.max(rows,l.length);});
      var W=LNK_GP*2+cols*LNK_GW+(cols-1)*LNK_GX,
        H=LNK_GP*2+rows*LNK_GH+(rows-1)*LNK_GY;
      var box=document.createElement('div');box.className='lnk-g-box';
      var pane=document.createElement('div');pane.className='lnk-g-pane';
      pane.style.width=W+'px';pane.style.height=H+'px';
      var pre='jvlnkg-',svg=lnkSvg('svg',{'class':'lnk-g-svg',width:W,
        height:H,viewBox:'0 0 '+W+' '+H});
      lnkMarkers(svg,pre);
      G.nodes.forEach(function(n){
        n.b={l:LNK_GP+n.d*(LNK_GW+LNK_GX),t:LNK_GP+n.row*(LNK_GH+LNK_GY)};
        n.b.r=n.b.l+LNK_GW;n.b.b=n.b.t+LNK_GH;
      });
      G.links.forEach(function(l){
        var b0=l.a.b,b1=l.b.b,dx=(b1.l+b1.r-b0.l-b0.r)/2,
          dy=(b1.t+b1.b-b0.t-b0.b)/2,len=Math.sqrt(dx*dx+dy*dy)||1,
          nx=-dy/len,ny=dx/len;
        /* pointing to what an object is linked to, as on the slide */
        var p0=lnkEdgePt(b0,dx,dy,3),p1=lnkEdgePt(b1,-dx,-dy,2);
        if(l.kind==='clone'){
          var g0=lnkStroke(svg,p0.x,p0.y,p1.x,p1.y,LNK_LINE,'','',
            {clone:l.c},pre);
          lnkGraphHit(g0,m);
          return;
        }
        l.ks.forEach(function(k,j){
          var o=(j-(l.ks.length-1)/2)*6;
          var g1=lnkStroke(svg,p1.x+nx*o,p1.y+ny*o,p0.x+nx*o,p0.y+ny*o,
            LNK_COL[k],k,'',{pair:l.pair,k:k},pre);
          lnkGraphHit(g1,m);
        });
      });
      pane.appendChild(svg);
      G.nodes.forEach(function(n){
        var b=document.createElement('button');
        b.type='button';b.className='lnk-g-node'+(n.d===0?' root':'');
        b.style.left=n.b.l+'px';b.style.top=n.b.t+'px';
        b.style.width=LNK_GW+'px';b.style.height=LNK_GH+'px';
        var nm=lnkName(n.x.a);
        b.innerHTML='<span class="lnk-g-sl"></span><span class="lnk-g-nm">'
          +'</span>';
        b.firstChild.textContent='Slide '+slideNo(n.x.si)
          +(n.d===0?', selected':'');
        b.lastChild.textContent=nm;
        b.title='Go to slide '+slideNo(n.x.si)+' with \u201c'+nm+'\u201d selected';
        b.addEventListener('click',function(e){
          e.stopPropagation();overlayDrop(m);lnkGoTo(n.x);});
        pane.appendChild(b);
      });
      box.appendChild(pane);
      m.appendChild(box);
      /* the colours, named: only the types this graph has */
      var lg=document.createElement('div');lg.className='lnk-g-legend';
      var seen={},clone=false;
      G.links.forEach(function(l){
        if(l.ks) l.ks.forEach(function(k){seen[k]=1;}); else clone=true;});
      LNK_TYPES.forEach(function(r){
        if(!seen[r[0]]) return;
        var sp=document.createElement('span');
        sp.innerHTML=lnkSwatch(LNK_COL[r[0]])+' '+esc(lnkTypeName(r[0]));
        lg.appendChild(sp);
      });
      if(clone){
        var sp2=document.createElement('span');
        sp2.innerHTML=lnkSwatch(LNK_LINE)+' Clone';
        lg.appendChild(sp2);
      }
      var tip=document.createElement('span');tip.className='lnk-g-tip';
      tip.textContent='Each arrow points to what the object is linked to. '
        +'Click a line '
        +'to change or snip that link; click an object to go to it';
      lg.appendChild(tip);
      m.appendChild(lg);
    }
    draw();
    ((typeof deckEl!=='undefined'&&deckEl)||document.body).appendChild(m);
    m.hidden=true;
    overlayShow(null,m);
    new MutationObserver(function(){
      if(m.hidden&&m.parentNode){m.remove();lnkMenuAfter=null;}
    }).observe(m,{attributes:true,attributeFilter:['hidden']});
    lnkMenuAfter=function(){if(m.parentNode&&!m.hidden) draw();};
  }
  function lnkGraphHit(g,m){
    g.querySelector('.lnk-hit').addEventListener('click',function(e){
      e.stopPropagation();
      lnkLineMenu(g.__lnk,e.clientX,e.clientY,m);
    });
  }
  /* ---- The ribbon's buttons (showFmt) ------------------------------------ */
  function lnkBarSync(){
    var ln=$('#fmt-lnk-lines'),co=$('#fmt-lnk-colours'),
      sn=$('#fmt-lnk-snip'),vw=$('#vw-links');
    if(co) co.setAttribute('aria-pressed',lnkColoursOn?'true':'false');
    if(ln) ln.setAttribute('aria-pressed',lnkLinesOn?'true':'false');
    if(sn) sn.setAttribute('aria-pressed',lnkSnipOn?'true':'false');
    if(vw) vw.setAttribute('aria-pressed',
      (lnkLinesOn||lnkColoursOn||lnkGroupOn||lnkAllOn)?'true':'false');
  }
  /* anything in the deck to draw a line for: a link, or a set of clones */
  function lnkAnyInDeck(){
    return lnkScan().edges.length>0||cmpList().length>0;
  }
  function lnkBoot(){
    lnkLinesOn=lsGet(LNK_LINES_KEY)!=='0';   /* on unless turned off */
    lnkColoursOn=lsGet(LNK_COLOURS_KEY)==='1';
    lnkGroupOn=lsGet(LNK_GROUP_KEY)==='1';
    lnkAllOn=lsGet(LNK_ALL_KEY)==='1';
    if(lnkAllOn) lnkGroupOn=false;
    lnkOnly=null;   /* never from an earlier visit */
    try{localStorage.removeItem(LNK_ONLY_KEY);}catch(e){}
    /* the rows, each time either menu opens. Capture, so they are there
       before the menu is measured. */
    var cc=$('#fmt-cmp-link-caret'),cm=$('#fmt-cmp-link-menu');
    if(cc&&cm) cc.addEventListener('click',function(){
      if(cm.hidden) lnkShowRows(cm,false);},true);
    var vb=$('#vw-links'),vm=$('#vw-links-menu');
    if(vb&&vm) vb.addEventListener('click',function(e){
      e.stopPropagation();
      if(!vm.hidden){overlayHide(vm);return;}
      lnkShowRows(vm,true);
      overlayShow(vb,vm);floatMenu(vb,vm);
    });
    lnkBarSync();
    var co=$('#fmt-lnk-colours');
    if(co) co.addEventListener('click',function(e){
      e.stopPropagation();lnkColoursSet(!lnkColoursOn);});
    var ln=$('#fmt-lnk-lines');
    if(ln) ln.addEventListener('click',function(e){
      e.stopPropagation();
      lnkLinesToggle();
    });
    var gr=$('#fmt-lnk-graph');
    if(gr) gr.addEventListener('click',function(e){
      e.stopPropagation();lnkGraphOpen(null);});
    var sn=$('#fmt-lnk-snip');
    if(sn) sn.addEventListener('click',function(e){
      e.stopPropagation();lnkSnipSet(!lnkSnipOn);});
    lnkBarSync();lnkPickSync();
  }
