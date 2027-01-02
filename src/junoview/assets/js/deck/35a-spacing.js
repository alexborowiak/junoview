/* 35a-spacing.js: Spacing on the Design tab. It changes the gaps between what
   is on a slide and keeps the way it is laid out.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Spacing: a slide as rows and columns ----
     Tight, Normal and Airy change the gaps. The first thing on the slide
     stays where it is, two columns stay two columns, and a thing keeps its
     size unless the slide was full (then the pictures take or give the
     room) or is about to run off the page.

     A slide is read as a page is: cut across, or down, wherever a straight
     gap runs right through it, and each piece cut again until one thing is
     left in each. The tree that gives is laid out again with the wanted
     gap. It is worked in millimetres, so a gap across and a gap down are
     the same size. Everything down to the next banner is pure, and
     tests/test_spacing.py runs it.

     A node is a leaf {r, u}, or {r, dir: 'down' | 'side', kids}, or a pile
     {r, pile}: things on top of each other, which move as one. `r` is
     {l,t,r,b}. u.kind says what may change:
       'text'  its width, and its height follows (u.auto: as wide as its
               words)
       'pic'   its size, in the same shape
       'free'  its width and its height: a chart, a web page
       'wide'  its width, at the height it has: a table, a panel
       'set'   nothing: a small mark, a group, a turned thing */
  function spcW(n){return n.r.r-n.r.l;}
  function spcH(n){return n.r.b-n.r.t;}
  function spcBox(list){
    return list.reduce(function(b,n){
      return {l:Math.min(b.l,n.r.l),t:Math.min(b.t,n.r.t),
        r:Math.max(b.r,n.r.r),b:Math.max(b.b,n.r.b)};
    },{l:Infinity,t:Infinity,r:-Infinity,b:-Infinity});
  }
  /* the pieces straight gaps cut `list` into along one axis (a, b: 't','b'
     down the page, 'l','r' across it), and the smallest of those gaps. Two
     things that run into each other by a little are side by side, not on
     top of each other: a quarter of the smaller one, and never more than
     `slack`. (A heading whose box runs into its words is still over them.) */
  function spcPieces(list,a,b,slack){
    var s=list.slice().sort(function(p,q){
      return p.r[a]-q.r[a]||p.r[b]-q.r[b];});
    var out=[[s[0]]],last=s[0],gap=Infinity;
    function words(n){return !!n.u&&n.u.kind==='text';}
    s.slice(1).forEach(function(n){
      var over=last.r[b]-n.r[a];
      var may=Math.min(slack,(a==='t'&&words(n)&&words(last)?0.45:0.25)
        *Math.min(n.r[b]-n.r[a],last.r[b]-last.r[a]));
      if(over<=may+0.01){gap=Math.min(gap,-over);out.push([n]);}
      else out[out.length-1].push(n);
      if(n.r[b]>last.r[b]) last=n;
    });
    return {list:out,gap:gap};
  }
  /* Both ways can be open (a grid, two columns of a heading and its words).
     Pictures standing in level rows are read as rows. Otherwise the wider
     gap is the one the eye follows; about as wide, rows first. */
  function spcCut(list,slack){
    if(list.length===1) return list[0];
    var d=spcPieces(list,'t','b',slack),s=spcPieces(list,'l','r',slack);
    if(d.list.length<2&&s.list.length<2) return {r:spcBox(list),pile:list};
    var level=list.every(spcFlex)&&d.list.every(function(p){
      return p.every(function(q){return Math.abs(q.r.t-p[0].r.t)<1.5;});});
    var down=d.list.length>1
      &&(s.list.length<2||level||d.gap>=s.gap*0.8);
    return {dir:down?'down':'side',r:spcBox(list),
      kids:(down?d:s).list.map(function(p){return spcCut(p,slack);})};
  }
  /* something in it can be drawn larger or smaller */
  function spcFlex(n){
    return n.u?n.u.kind==='pic'||n.u.kind==='free'
      :!!n.kids&&n.kids.some(spcFlex);
  }
  /* its width is its own, and not a share of a row's */
  function spcStiff(n){
    return n.u?n.u.kind==='set'||(n.u.kind==='text'&&!!n.u.auto)
      :!n.kids||n.kids.every(spcStiff);
  }
  function spcHead(n){
    return n.u?!!n.u.head:!!n.kids&&n.kids.every(spcHead);}
  function spcHolds(n,u){
    return n.u?n.u===u:(n.kids||n.pile).some(function(q){
      return spcHolds(q,u);});}
  /* The gap between two neighbours. A caption stands close under its
     figure, and a heading close over what it heads; the slide's own heading
     has the whole gap. Two things an arrow joins keep room for the arrow
     (o.links, pairs of units, and o.run, that room). */
  function spcGap(p,q,o){
    var g=o.g;
    if(q.u&&q.u.cap||p.u&&p.u.cap&&p.u.over) return g*0.5;
    if((o.links||[]).some(function(l){
      return spcHolds(p,l[0])&&spcHolds(q,l[1])
        ||spcHolds(p,l[1])&&spcHolds(q,l[0]);})) return g+o.run;
    return spcHead(p)&&!(p.u&&p.u.top)?g*0.4:g;
  }
  /* Which rows fill the width they stand in, so that a smaller gap makes
     their things wider. One that does not keeps its sizes. */
  function spcFills(n,w,fills){
    if(!n.kids) return n;
    n.fw=fills&&spcW(n)>=w*0.9;
    n.kids.forEach(function(q){
      spcFills(q,n.dir==='down'?spcW(n):spcW(q),
        n.dir==='down'?fills:n.fw);});
    return n;
  }
  /* A node laid out: `w` is the width it should have, `most` the most it
     may take, `h` the height it should take (null: what it needs). Gives
     {w, h, out}, out the places of its units from its top left.
     o: {g: the gap, tall(u, w): how tall a text box stands at a width, and
     links, run: see spcGap} */
  function spcLay(n,w,most,h,o){
    if(n.u) return spcOne(n,w,most,h,o);
    if(n.pile){
      var out=[];
      (function each(list){list.forEach(function(q){
        if(q.u) out.push({u:q.u,x:q.r.l-n.r.l,y:q.r.t-n.r.t,
          w:spcW(q),h:spcH(q)});
        else each(q.kids||q.pile);});})(n.pile);
      return {w:spcW(n),h:spcH(n),out:out};
    }
    return n.dir==='down'?spcDown(n,w,most,h,o):spcSide(n,w,most,h,o);
  }
  function spcOne(n,w,most,h,o){
    var u=n.u,W=spcW(n),H=spcH(n),w0=W||1;
    if(u.kind==='text'){
      W=Math.min(u.auto?W:w,most);H=o.tall(u,W);
    } else if(u.kind==='pic'){
      W=h==null?Math.min(w,most):Math.min(most,h*w0/(H||1));
      H=H*W/w0;
    } else if(u.kind==='free'){
      var at=H*w/w0;
      W=h==null||h<=at?Math.min(w,most):Math.min(most,w*h/(at||1));
      H=h==null?at:h;
    } else if(u.kind==='wide') W=Math.min(w,most);
    return {w:W,h:H,out:[{u:u,x:0,y:0,w:W,h:H}]};
  }
  /* places from several nodes as one list, its top left at 0,0 */
  function spcJoin(parts){
    var l=Infinity,r=-Infinity,b=0,out=[];
    parts.forEach(function(p){
      l=Math.min(l,p.x);r=Math.max(r,p.x+p.got.w);
      b=Math.max(b,p.y+p.got.h);});
    parts.forEach(function(p){p.got.out.forEach(function(q){
      out.push({u:q.u,x:q.x+p.x-l,y:q.y+p.y,w:q.w,h:q.h});});});
    return {w:r-l,h:b,out:out};
  }
  /* how far along the room beside it a thing stands: 0 at the start, 1 at
     the end. Where the room is too little to tell (`least`), `or`. */
  function spcAt(lo,hi,or,least){return lo+hi>least?lo/(lo+hi):or;}
  /* the same down a row, where things that stand nearly level (`near`) are
     made level: at the top, in the middle, or at the foot of it */
  function spcLevel(lo,hi,near){
    if(lo+hi<=0.5) return 0;
    if(Math.abs(lo-hi)<0.12*(lo+hi)) return 0.5;
    return lo<near&&lo<hi?0:hi<near&&hi<lo?1:lo/(lo+hi);
  }
  /* the side the things in a column keep to, for one as wide as it all */
  function spcKeeps(n){
    /* (level at one side and not at the other, they keep to that one) */
    var most=n.kids.reduce(function(m,q){
      return [Math.max(m[0],q.r.l-n.r.l),Math.max(m[1],n.r.r-q.r.r)];},[0,0]);
    if(Math.min(most[0],most[1])<0.5&&Math.max(most[0],most[1])>0.5)
      return most[0]<most[1]?0:1;
    var at=n.kids.map(function(q){
      return spcAt(q.r.l-n.r.l,n.r.r-q.r.r,0.5,0.1*spcW(n));});
    return at.some(function(v){return v<0.2;})?0
      :at.some(function(v){return v>0.8;})?1:0.5;
  }
  function spcDown(n,w,most,h,o){
    var k=w/(spcW(n)||1),kids=n.kids,sum=0;
    var gaps=kids.map(function(q,i){
      var g=i?spcGap(kids[i-1],q,o):0;sum+=g;return g;});
    /* a caption is as wide beside its figure as it was */
    var fig=n.pair?kids.filter(function(q){return !(q.u&&q.u.cap);})[0]:null;
    var got=[];
    function lay(i,share){
      var q=kids[i],want=spcW(q)*k;
      if(fig&&q!==fig){
        var rel=spcW(q)/(spcW(fig)||1);
        want=got[kids.indexOf(fig)].w*(Math.abs(rel-1)<0.1?1:rel);
        want=Math.max(want,Math.min(o.least||0,most));
      }
      got[i]=spcLay(q,Math.min(want,most),most,share,o);
    }
    if(fig) lay(kids.indexOf(fig),null);
    kids.forEach(function(q,i){if(q!==fig) lay(i,null);});
    var nat=got.map(function(q){return q.h;});
    function total(){
      return got.reduce(function(t,q){return t+q.h;},sum);}
    /* The pictures take what the words leave, each in proportion. One that
       cannot use its share (it is as wide as its column) is left at that,
       and the others share again. */
    var live=kids.map(function(q,i){return i;}).filter(function(i){
      return spcFlex(kids[i]);});
    for(var go=0;h!=null&&go<6&&live.length;go++){
      if(!go&&Math.abs(total()-h)<0.05) break;
      var of=0,rest=h-sum;
      got.forEach(function(q,i){
        if(live.indexOf(i)>=0) of+=nat[i]; else rest-=q.h;});
      var s=Math.max(0.34,Math.min(1.3,rest/(of||1))),held=[];
      live.forEach(function(i){
        lay(i,nat[i]*s);
        if(Math.abs(got[i].h-nat[i]*s)<0.1) held.push(i);});
      if(fig) kids.forEach(function(q,i){if(q!==fig) lay(i,null);});
      else if(held.length===live.length) break;
      else live=held;
    }
    var y=0,keeps=spcKeeps(n);
    var parts=got.map(function(q,i){
      var r=kids[i].r,lo=r.l-n.r.l,hi=n.r.r-r.r;
      y+=gaps[i];
      /* (as wide as it was, it stays where it was) */
      var p={x:Math.abs(q.w-spcW(kids[i])*k)<0.5?lo*k
        :spcAt(lo,hi,keeps,0.1*spcW(n))*(w-q.w),y:y,got:q};
      y+=q.h;
      return p;});
    /* pictures that began level on the left still do: the widest leads */
    var x=parts.map(function(p,i){
      return !spcFlex(kids[i])?p.x:parts.reduce(function(led,q,j){
        return spcFlex(kids[j])&&q.got.w>led.got.w
          &&Math.abs(kids[i].r.l-kids[j].r.l)<1.5?q:led;},p).x;});
    parts.forEach(function(p,i){p.x=x[i];});
    return spcJoin(parts);
  }
  function spcSide(n,w,most,h,o){
    var kids=n.kids,H0=spcH(n)||1,k=w/(spcW(n)||1),near=0.8*(o.run||0);
    /* (n.near: these are as far apart as they were) */
    var gaps=kids.map(function(q,i){
      return !i?0:n.near?q.r.l-kids[i-1].r.r:spcGap(kids[i-1],q,o);});
    var stiff=0,free=0,lo=Infinity,hi=0,kind='',soft=[],words=[];
    kids.forEach(function(q,i){
      var v=spcW(q);
      if(spcStiff(q)){stiff+=v;return;}
      soft.push(i);if(!spcFlex(q)) words.push(i);
      free+=v;lo=Math.min(lo,v);hi=Math.max(hi,v);
      var t=q.u?q.u.kind:q.dir||'pile';
      kind=!kind||kind===t?t:'mixed';});
    function sum(list){return list.reduce(function(t,v){return t+v;},0);}
    /* things that keep their width have smaller gaps before they run over */
    if(!soft.length&&stiff+sum(gaps)>most){
      var fit=Math.max(0.2,(most-stiff)/(sum(gaps)||1));
      gaps=gaps.map(function(g){return g*Math.min(1,fit);});
    }
    /* columns of one kind and nearly one width are made one width */
    var even=kind!=='mixed'&&hi<=lo*1.08,room=(n.fw?w:most)-sum(gaps)-stiff;
    var s=n.fw||free*k>room?Math.max(0.2,room/(free||1)):k;
    var wide=kids.map(function(q,i){
      return spcStiff(q)?spcW(q):(even?free/soft.length:spcW(q))*s;});
    /* width the pictures do not take goes to the words beside them: `to`
       gives how wide each picture is */
    function spare(to){
      var left=0;
      soft.forEach(function(i){
        if(words.indexOf(i)<0){left+=wide[i]-to(i);wide[i]=to(i);}});
      words.forEach(function(i){wide[i]+=left/words.length;});
      return left;
    }
    /* (closing a wide gap does not blow a picture up) */
    if(n.fw) spare(function(i){
      return Math.min(wide[i],Math.max(1,k)*spcW(kids[i])*1.25);});
    function lay(i,share){return spcLay(kids[i],wide[i],wide[i],share,o);}
    var got=kids.map(function(q,i){return lay(i,null);});
    function high(){
      return got.reduce(function(t,q){return Math.max(t,q.h);},0);}
    if(h!=null){
      kids.forEach(function(q,i){
        if(spcFlex(q)&&(got[i].h>h+0.05||spcH(q)>=H0*0.9&&got[i].h<h-0.05))
          got[i]=lay(i,h);});
      if(n.fw&&words.length&&spare(function(i){
        return Math.min(wide[i],got[i].w);})>1)
        words.forEach(function(i){got[i]=lay(i,null);});
    }
    /* Where nothing is as tall as the row (boxes going down like stairs)
       the row keeps its height, and each its place on it. It is never
       taller than the room it is given (`h`). */
    var tall=kids.reduce(function(t,q){return Math.max(t,spcH(q));},0)||1;
    var H=high(),x=0;
    if(H0-tall>=Math.max(near,0.08*H0))
      H=Math.max(H,Math.min(H*H0/tall,h==null?Infinity:h));
    return spcJoin(got.map(function(q,i){
      var r=kids[i].r,u=kids[i].u,h0=spcH(kids[i]);
      /* what was as tall as its row still is */
      if(u&&(u.kind==='wide'||u.kind==='free'||u.tall)&&h0>=H0*0.92
        &&H>=q.h*0.9) q=got[i]={w:q.w,h:H,out:[{u:u,x:0,y:0,w:q.w,h:H}]};
      x+=gaps[i];
      var p={x:x,y:spcLevel(r.t-n.r.t,n.r.b-r.b,near)*(H-q.h),got:q};
      x+=q.w;
      return p;}));
  }
  /* The whole slide, `w` wide. `frame` {l,t,r,b}: where its content may
     stand, `b` the lowest it may reach; fw, fh: whether it filled it. The
     gap comes down when the words alone are too tall for the page. */
  function spcPage(tree,frame,w,o,fw,fh){
    var room=frame.b-frame.t,got=null,most=Math.max(w,frame.r-frame.l);
    spcFills(tree,spcW(tree),fw);
    for(var g=o.g;;g*=0.85){
      var oo={g:g,tall:o.tall,least:o.least,links:o.links,run:o.run};
      got=spcLay(tree,w,most,null,oo);
      if(got.h>room+0.05||(fh&&got.h<room-0.05))
        got=spcLay(tree,w,most,room,oo);
      if(got.h<=room+0.5||g<o.g*0.35) break;
    }
    got.g=g;
    return got;
  }
  /* ---- Spacing: what is on the slide ---- */
  /* How tall a text box stands at another width, in per cent of the page: it
     is given it, measured and put back. With nothing drawn to measure, its
     words take as many more lines as it is narrower. */
  function spcTall(layer,i,r,w){
    var was=r.r-r.l,h=r.b-r.t;
    if(Math.abs(w-was)<0.05) return h;
    var el=layer&&layer.querySelector('.an-item[data-idx="'+i+'"]');
    if(!el||!layer.clientHeight) return w<was?h*was/w:h;
    var st=el.style,old=[st.width,st.maxWidth,st.transform];
    st.width=w+'%';st.maxWidth='none';st.transform='none';
    var got=el.getBoundingClientRect().height
      /(layer.getBoundingClientRect().height||1)*100;
    st.width=old[0];st.maxWidth=old[1];st.transform=old[2];
    return got||h;
  }
  function spcKind(layer,a,i,r){
    if(a.k==='text') return isShapeText(a)?'wide':'text';
    if(a.k==='image'||a.k==='video'||a.k==='flip'||a.k==='draw') return 'pic';
    if(a.k==='cell'){
      var el=layer&&layer.querySelector('.an-item[data-idx="'+i+'"]');
      return (el?el.classList.contains('an-figonly'):!!a.ref&&arHeld(a))
        ?'pic':'free';
    }
    if(a.k==='chart'||a.k==='web'||a.k==='camera') return 'free';
    /* a circle or an icon stays round, a panel need not keep its shape */
    if(a.k==='rect'&&a.shape&&Math.abs((r.r-r.l)/((r.b-r.t)||1)-1)<0.03)
      return 'pic';
    return 'wide';
  }
  /* The caption of each figure: the one tied to it, or a box in the Caption
     style (or, on a slide with no styles, in its smallest type) standing
     just under it. `figs` and `texts` are indices, `rect` gives one's place
     in per cent, `cap(i)` whether a text box reads as a caption. */
  function spcCaptions(A,figs,texts,rect,cap){
    var of={},used={};
    figs.forEach(function(j){
      if(!A[j].cap) return;
      texts.forEach(function(i){
        if(A[i].capOf===A[j].cap&&of[j]==null){of[j]=i;used[i]=1;}});
    });
    var near=[];
    texts.forEach(function(i){
      if(used[i]||!cap(i)) return;
      var r=rect(i);
      figs.forEach(function(j){
        var q=rect(j),d=r.t-q.b;
        if(of[j]==null&&d>=-2&&d<=14&&r.r>q.l&&r.l<q.r
          /* (one line under two figures belongs to neither alone) */
          &&r.r-r.l<(q.r-q.l)*1.8) near.push([Math.abs(d),i,j]);});
    });
    near.sort(function(p,q){return p[0]-q[0];}).forEach(function(c){
      if(used[c[1]]||of[c[2]]!=null) return;
      of[c[2]]=c[1];used[c[1]]=1;});
    return of;
  }
  /* What a text box is for: {head(i), top: the slide's own heading or -1,
     cap(i)}. Its style says; a box with none is read by its size among the
     others with none (inferRoles): the largest is a heading, and so is one
     larger than most of the words are. */
  function textRoles(sl,texts,rect){
    var A=sl.annots||[],roles=inferRoles(sl),least=0,fill={},most=0;
    texts.forEach(function(i){
      var k=roles[i]; if(k==null) return;
      if(k>least) least=k;
      fill[k]=(fill[k]||0)+String(A[i].text||'').length;
      if(fill[k]>(fill[most]||0)) most=k;
    });
    function head(i){
      return roles[i]!=null?least>0&&(!roles[i]||roles[i]<most)
        :isHeadingStyle(A[i].style);}
    /* the one at the top, unless another as large stands beside it: those
       are the headings of two columns */
    var hs=texts.filter(head).sort(function(p,q){return rect(p).t-rect(q).t;});
    var top=hs.length?hs[0]:-1;
    if(hs.slice(1).some(function(i){
      return rect(i).t<rect(top).b&&(+A[i].size||2.6)*1.06>=(+A[top].size||2.6);}))
      top=-1;
    return {head:head,top:top,cap:function(i){
      return roles[i]!=null?least>0&&roles[i]===least
        :styleRoot(A[i].style)==='caption';}};
  }
  /* The diagrams among things that lines join: `links` are pairs of them,
     each with its place `r`. Those standing in one row or one column are not
     given: the gaps between them change as any others do. What is given
     goes as one. */
  function spcDiagrams(links){
    var sets=links.map(function(l){return l.slice();});
    function meet(p,q){
      return p.some(function(b){return q.indexOf(b)>=0;})
        ||(!inLine(p)&&!inLine(q)
          &&overlapArea(spcBox(p),spcBox(q))>0);}
    function inLine(set){
      return [['t','b'],['l','r']].some(function(ax){
        return set.every(function(p){return set.every(function(q){
          return Math.min(p.r[ax[1]],q.r[ax[1]])-Math.max(p.r[ax[0]],q.r[ax[0]])
            >=0.5*Math.min(p.r[ax[1]]-p.r[ax[0]],q.r[ax[1]]-q.r[ax[0]]);});});
      });}
    for(var i=0;i<sets.length;i++) for(var j=i+1;j<sets.length;j++){
      if(!meet(sets[i],sets[j])) continue;
      sets[j].forEach(function(b){
        if(sets[i].indexOf(b)<0) sets[i].push(b);});
      sets.splice(j,1);i=-1;break;
    }
    return sets.filter(function(set){return !inLine(set);});
  }
  /* An object that showed at `r` is put at `q` (per cent of its page), and
     its stored box goes the same way: a cropped picture's frame runs past
     the part that shows, and one pinned to a corner is kept as its distance
     from it. */
  function spcPut(a,r,q,auto){
    function to(v){return Math.round(v*100)/100;}
    var w0=r.r-r.l,h0=r.b-r.t,w1=q.r-q.l,h1=q.b-q.t;
    if([q.l-r.l,q.t-r.t,w1-w0,h1-h0].every(function(d){
      return Math.abs(d)<0.05;})) return false;
    var kx=w0>0?w1/w0:1,ky=h0>0?h1/h0:1;
    if(a.k==='arrow'){
      ['1','2'].forEach(function(e){
        a['x'+e]=to(q.l+(a['x'+e]-r.l)*kx);
        a['y'+e]=to(q.t+(a['y'+e]-r.t)*ky);});
      if(Array.isArray(a.mid)) a.mid=a.mid.map(function(m){
        return [to(q.l+(m[0]-r.l)*kx),to(q.t+(m[1]-r.t)*ky)];});
      return true;
    }
    var own=a.h==null||autoTall(a),w=a.w!=null?a.w:w0,h=own?h0:a.h;
    var at=anchorPos(a,w,h);
    if(Math.abs(w1-w0)>=0.05&&!(auto&&w1>=w0)) a.w=to(w*kx);
    /* words keep the height they need; a shape round words has its own */
    if(!own) a.h=to(h*ky);
    else if(isShapeText(a)&&a.fh>0) a.fh=to(a.fh*ky);
    anchorSet(a,to(q.l+(at.x-r.l)*kx),to(q.t+(at.y-r.t)*ky),w*kx,h*ky);
    return true;
  }
  /* The gaps of a slide made `opt.gap` (arrangeOpts), the layout kept. Gives
     how many objects moved; null when there is no gap, with fewer than two
     things here; -1 when it has no rows or columns to read: things on top
     of each other, which arrangeSlide puts in order. `at` is where each
     object stands (per cent), when it has only just been put there and is
     not drawn yet. */
  function spaceSlide(sl,layer,opt,at){
    var A=sl.annots||[],mm=pageOf(sl).mm,X=mm[0]/100,Y=mm[1]/100;
    var gap=opt.gap*Math.sqrt(X*Y),m=marginPct();
    var page={l:m.x*X,t:m.y*Y,r:(100-m.x)*X,b:(100-m.y)*Y};
    function inMm(r){return {l:r.l*X,t:r.t*Y,r:r.r*X,b:r.b*Y};}
    function inPct(r){return {l:r.l/X,t:r.t/Y,r:r.r/X,b:r.b/Y};}
    function area(r){return (r.r-r.l)*(r.b-r.t);}
    /* every place is measured before anything moves */
    var seen=A.map(function(a,i){
      if(!a||a.hide||a.flow||mkOf(a)) return null;
      if(at) return at[i];
      var r=a.k!=='arrow'&&a.crop&&!turnOf(a)?annotSeenPct(layer,sl,i)
        :annotTurnedPct(layer,sl,i);
      return r||rectOf(a);
    });
    function rect(i){return seen[i];}
    /* ---- each object, or each group, once ---- */
    var blocks=[],groups={},lines=[];
    A.forEach(function(a,i){
      var r=seen[i]; if(!r) return;
      var rule=a.k==='arrow'&&a.nohead&&!arrowMids(a).length
        &&!endHeld(sl,a,1)&&!endHeld(sl,a,2)
        &&Math.min((r.r-r.l)*X,(r.b-r.t)*Y)<1
        &&Math.max((r.r-r.l)/100,(r.b-r.t)/100)>0.25;
      if(a.k==='arrow'&&a.grp==null&&!rule){lines.push(i);return;}
      var b=a.grp!=null&&groups[a.grp];
      if(b){
        b.ids.push(i);b.r=spcBox([{r:b.r},{r:r}]);b.kind='set';
        b.still=b.still||pinned(a);
        return;
      }
      var small=a.k!=='text'&&!rule&&!isMajorKind(a)
        &&area(r)<opt.big*opt.big;
      b={ids:[i],r:r,still:pinned(a)||a.role==='footer'||a.role==='num',
        kind:small||turnOf(a)?'set':rule?((r.r-r.l)*X>(r.b-r.t)*Y?'wide':'set')
          :spcKind(layer,a,i,r)};
      if(rule&&b.kind==='set') b.tall=1;
      if(a.k==='text'&&!isShapeText(a)){b.text=1;b.auto=a.w==null?1:0;}
      if(a.grp!=null) groups[a.grp]=b;
      blocks.push(b);
    });
    blocks.forEach(function(b){
      var r=b.r,pic=A[b.ids[0]].k!=='rect';
      /* what is behind everything, runs to the edge of the page, or stands
         at the very foot of it is the page's, and stays */
      b.back=area(r)>=(pic?8500:4500)&&(area(r)>=8500
        ||blocks.filter(function(c){
          var x=(c.r.l+c.r.r)/2,y=(c.r.t+c.r.b)/2;
          return c!==b&&x>r.l&&x<r.r&&y>r.t&&y<r.b;}).length>1);
      if(b.back||(/^(image|rect|video)$/.test(A[b.ids[0]].k)&&area(r)>=400
          &&(r.l<=0.3||r.r>=99.7||r.t<=0.3||r.b>=99.7))
        ||r.t>=90) b.still=true;
    });
    /* ---- what lies on something goes with it ---- */
    var big=blocks.slice().sort(function(p,q){return area(q.r)-area(p.r);});
    big.forEach(function(b,n){
      if(b.still) return;
      var best=0.5,r=b.r,x=(r.l+r.r)/2,y=(r.t+r.b)/2;
      big.slice(0,n).forEach(function(c){
        /* not on what hides it, nor on another of its own kind and size:
           those are in each other's way */
        var i=b.ids[0],j=c.ids[0],solid=c.kind!=='text'&&!isShp(A[j]);
        if(c.back||(solid&&i<j)
          ||(A[i].k===A[j].k&&!isShp(A[j])&&area(r)>area(c.r)*0.5)) return;
        /* (half of it, or a thing near another would be carried off; a
           ruled line has no area, and is on what its middle is on) */
        var o=area(r)>0.01?overlapArea(r,c.r)/area(r)
          :x>c.r.l&&x<c.r.r&&y>c.r.t&&y<c.r.b?1:0;
        /* (the last of them is the smallest it lies on) */
        if(o>=best*0.99){best=o;b.on=c;}
      });
    });
    var units=blocks.filter(function(b){return !b.still&&!b.on;});
    if(!units.length) return null;
    /* ---- what the lines stand on ----
       An end joined to something follows it by itself. A loose one keeps
       its place on what it points at, or beside what it is nearest to. */
    var run=4*Math.sqrt(X*Y),links=[];
    function home(b){while(b&&b.on) b=b.on;return b;}
    lines=lines.map(function(i){
      var a=A[i],e={};
      ['1','2'].forEach(function(n){
        if(endHeld(sl,a,+n)){
          e[n]={held:1,b:blocks.filter(function(b){
            return !a['c'+n].end&&b.ids.indexOf(a['c'+n].i)>=0;})[0]};
          return;
        }
        var x=a['x'+n],y=a['y'+n],far=1.2*run;
        blocks.forEach(function(b){
          if(b.back||b.r.r-b.r.l<=0) return;
          var d=Math.sqrt(
            Math.pow(Math.max(b.r.l-x,0,x-b.r.r)*X,2)
            +Math.pow(Math.max(b.r.t-y,0,y-b.r.b)*Y,2));
          if(d<far||(d===far&&e[n]&&area(b.r)<area(e[n].b.r))){
            far=d;e[n]={b:b};}
        });
      });
      var p=e[1]&&home(e[1].b),q=e[2]&&home(e[2].b);
      if(p&&q&&p!==q&&!p.back&&!q.back){
        links.push([p,q]);
        /* (the boxes of a diagram keep their size) */
        [p,q].forEach(function(b){
          if(isShp(A[b.ids[0]])&&b.kind==='wide') b.kind='set';});
      }
      return {i:i,e:e};
    });
    /* A diagram is a block with no objects of its own. Its boxes are on it,
       and so is what stands among them. With one of them locked it all
       stays. */
    spcDiagrams(links).forEach(function(set){
      var d={ids:[],r:spcBox(set),kind:'set'};
      var stay=set.some(function(b){return b.still;});
      units=units.filter(function(b){
        if(set.indexOf(b)<0&&overlapArea(b.r,d.r)<0.25*area(b.r)) return true;
        if(stay) b.still=true; else b.on=d;
        return false;});
      if(!stay) units.push(d);
    });
    /* ---- words: headings and captions ---- */
    var texts=units.filter(function(b){return b.text&&b.ids.length===1;})
      .map(function(b){return b.ids[0];});
    var figs=units.filter(function(b){
      return b.ids.length===1&&!b.text&&b.kind!=='set'
        &&A[b.ids[0]].k!=='rect'&&A[b.ids[0]].k!=='arrow'
        &&!isShapeText(A[b.ids[0]]);}).map(function(b){return b.ids[0];});
    var role=textRoles(sl,texts,rect);
    var caps=spcCaptions(A,figs,texts,rect,role.cap),leaf={},inPair={};
    units.forEach(function(b,n){
      var i=b.ids.length?b.ids[0]:'d'+n;
      b.head=!!b.text&&role.head(i);b.top=b.head&&i===role.top;
      b.cap=!!b.text&&role.cap(i);
      leaf[i]={r:inMm(b.r),u:b};
    });
    /* words on end beside a figure name its axis: they stay as near it */
    texts.forEach(function(i){
      if(!onEnd(A[i])) return;
      var r=rect(i),by=null,far=6;
      figs.forEach(function(j){
        var q=rect(j),d=Math.max(q.l-r.r,r.l-q.r);
        if(d<far&&d>-2&&Math.min(r.b,q.b)-Math.max(r.t,q.t)>(r.b-r.t)*0.5){
          far=d;by=j;}});
      if(by==null) return;
      var f=leaf[by],both=(f.near?f.kids:[f]).concat([leaf[i]])
        .sort(function(p,q){return p.r.l-q.r.l;});
      leaf[by]={r:spcBox(both),dir:'side',kids:both,near:1};
      inPair[i]=1;
    });
    Object.keys(caps).forEach(function(j){
      var f=leaf[j],c=leaf[caps[j]];
      /* (a tied caption beside its figure is a column of its own) */
      if(Math.min(f.r.r,c.r.r)-Math.max(f.r.l,c.r.l)<0.3*spcW(c)) return;
      if(c.r.t<f.r.b-3&&c.r.b>f.r.t+3) return;
      c.u.cap=true;c.u.over=c.r.t<f.r.t;
      var two=[f,c].sort(function(p,q){return p.r.t-q.r.t;});
      inPair[j]=inPair[caps[j]]=1;
      leaf['p'+j]={r:spcBox(two),dir:'down',kids:two,pair:1};
    });
    var list=Object.keys(leaf).filter(function(k){return !inPair[k];})
      .map(function(k){return leaf[k];});
    /* ---- where it all may stand ---- */
    var u=spcBox(list),frame={l:Math.max(0,Math.min(u.l,page.l)),
      t:u.t<0?page.t:u.t,r:Math.min(mm[0],Math.max(u.r,page.r)),
      b:Math.min(mm[1]-2,Math.max(u.b,page.b))},from=u.l,to=u.r;
    /* what stays beside them has the same gap */
    var beside=0;
    blocks.forEach(function(b){
      if(!b.still||b.back) return;
      var r=inMm(b.r);
      var x=Math.min(r.r,u.r)-Math.max(r.l,u.l)>0.3*(u.r-u.l),
        y=Math.min(r.b,u.b)-Math.max(r.t,u.t)>0.3*(u.b-u.t);
      if(x&&r.b<=u.t+2){frame.t=r.b+gap;beside++;}
      else if(x&&r.t>=u.b-2) frame.b=Math.min(frame.b,r.t-gap);
      else if(y&&r.r<=u.l+2){frame.l=from=r.r+gap;beside++;}
      else if(y&&r.l>=u.r-2){frame.r=to=r.l-gap;beside++;}
    });
    if(!list.length||list.length+beside<2) return null;
    /* ---- cut, and lay out again ---- */
    var slack=run,tree,top=leaf[role.top];
    var under=top&&list.indexOf(top)>=0?list.filter(function(n){
      return n!==top;}):[];
    if(under.length&&under.every(function(n){
      return n.r.t>=top.r.b-slack;})){
      /* the slide's heading is a row of its own, however short its words */
      var rest=spcCut(under,slack);
      tree={r:spcBox(list),dir:'down',
        kids:[top].concat(rest.dir==='down'&&!rest.pair?rest.kids:[rest])};
      if(rest.pile) return -1;
    } else tree=spcCut(list,slack);
    if(tree.pile) return -1;
    var got=spcPage(tree,frame,Math.max(20,to-from),{g:gap,least:12*X,
      links:links,run:run,
      tall:function(b,w){return spcTall(layer,b.ids[0],b.r,w/X)*Y;}},
      u.r-u.l>=0.9*(page.r-page.l),u.b>=page.b-0.04*mm[1]);
    /* in the middle of the page it stays in the middle, and otherwise its
       left edge stays */
    var x0=Math.abs((from+to)/2-mm[0]/2)<=0.04*mm[0]
      ?(from+to-got.w)/2:from;
    x0=Math.max(frame.l,Math.min(x0,frame.r-got.w));
    /* ---- write it ---- */
    var moved=0;
    function goes(i,r,q,auto){
      if(!spcPut(A[i],r,q,auto)) return;
      moved++;}
    got.out.forEach(function(p){
      var b=p.u,q=inPct({l:x0+p.x,t:frame.t+p.y,r:x0+p.x+p.w,
        b:frame.t+p.y+p.h});
      b.now=q;
      if(b.ids.length>1||b.kind==='set'&&!b.tall){
        var dx=q.l-b.r.l,dy=q.t-b.r.t;
        b.now={l:q.l,t:q.t,r:q.l+b.r.r-b.r.l,b:q.t+b.r.b-b.r.t};
        b.ids.forEach(function(i){
          var r=seen[i];
          goes(i,r,{l:r.l+dx,t:r.t+dy,r:r.r+dx,b:r.b+dy});});
      } else goes(b.ids[0],b.r,q,b.auto);
    });
    /* a mark keeps its place on what it lies on, and its share of it */
    function onto(v,from,to,a,b){
      var n=from[b]-from[a];
      return n>0?to[a]+(v-from[a])/n*(to[b]-to[a]):to[a]+v-from[a];}
    big.forEach(function(b){
      if(!b.on||b.still) return;
      var h=b.on.r,to=b.on.now||h;
      b.now={l:onto(b.r.l,h,to,'l','r'),r:onto(b.r.r,h,to,'l','r'),
        t:onto(b.r.t,h,to,'t','b'),b:onto(b.r.b,h,to,'t','b')};
      b.ids.forEach(function(i){
        var r=seen[i],a=A[i],q={l:onto(r.l,h,to,'l','r'),
          r:onto(r.r,h,to,'l','r'),t:onto(r.t,h,to,'t','b'),
          b:onto(r.b,h,to,'t','b')};
        if(a.k==='text'&&!isShapeText(a)&&!turnOf(a)){
          /* words keep their size: their middle stays on the same part of a
             picture, and their top as far down a panel. A box with a width
             of its own is as much wider or narrower as that is. */
          var w=r.r-r.l,tall=r.b-r.t;
          if(a.w!=null){w=q.r-q.l;tall=spcTall(layer,i,r,w);}
          var x=(q.l+q.r-w)/2,y=(q.t+q.b-tall)/2;
          if(b.on.kind!=='pic'&&b.on.kind!=='free'){
            x=to.l+spcAt(r.l-h.l,h.r-r.r,0.5,0.5)*(to.r-to.l-w);y=q.t;}
          q={l:x,t:y,r:x+w,b:y+tall};
        }
        /* and a picture keeps its shape */
        else if(a.k!=='arrow'&&(arHeld(a)||turnOf(a))){
          var k=turnOf(a)?1:Math.min((q.r-q.l)/((r.r-r.l)||1),
            (q.b-q.t)/((r.b-r.t)||1)),cx=(q.l+q.r)/2,cy=(q.t+q.b)/2;
          q={l:cx-(r.r-r.l)*k/2,r:cx+(r.r-r.l)*k/2,
            t:cy-(r.b-r.t)*k/2,b:cy+(r.b-r.t)*k/2};
        }
        goes(i,r,q,a.w==null);
      });
    });
    /* ---- and the lines between them ---- */
    lines.forEach(function(l){
      var a=A[l.i],by=[],held=[];
      if(pinned(a)) return;
      ['1','2'].forEach(function(n){
        var hit=l.e[n]&&l.e[n].b;
        if(!hit||!hit.now) return;
        var x=a['x'+n],y=a['y'+n],h=hit.r,to=hit.now,
          cx=Math.max(h.l,Math.min(h.r,x)),cy=Math.max(h.t,Math.min(h.b,y));
        if(l.e[n].held){
          held.push({x:(to.l+to.r-h.l-h.r)/2,y:(to.t+to.b-h.t-h.b)/2});return;}
        by.push({e:n,x:onto(cx,h,to,'l','r')+x-cx,
          y:onto(cy,h,to,'t','b')+y-cy});
      });
      /* (the corners of its route go with the things it joins) */
      if(held.length&&!by.length&&arrowMids(a).length){
        var mx=0,my=0;
        held.forEach(function(p){mx+=p.x/held.length;my+=p.y/held.length;});
        if(Math.abs(mx)+Math.abs(my)>=0.05) a.mid=a.mid.map(function(q){
          return [Math.round((q[0]+mx)*100)/100,Math.round((q[1]+my)*100)/100]
            .concat(q.slice(2));});
        return;
      }
      if(by.every(function(p){return Math.abs(p.x-a['x'+p.e])<0.05
        &&Math.abs(p.y-a['y'+p.e])<0.05;})) return;
      /* a level line stays level, and an upright one upright */
      if(by.length===2&&Math.abs(a.y1-a.y2)<0.2)
        by[0].y=by[1].y=(by[0].y+by[1].y)/2;
      if(by.length===2&&Math.abs(a.x1-a.x2)<0.2)
        by[0].x=by[1].x=(by[0].x+by[1].x)/2;
      var dx=0,dy=0;
      by.forEach(function(p){
        dx+=(p.x-a['x'+p.e])/by.length;dy+=(p.y-a['y'+p.e])/by.length;
        a['x'+p.e]=Math.round(p.x*100)/100;
        a['y'+p.e]=Math.round(p.y*100)/100;});
      if(Array.isArray(a.mid)) a.mid=a.mid.map(function(q){
        return [Math.round((q[0]+dx)*100)/100,Math.round((q[1]+dy)*100)/100];});
      moved++;
    });
    return moved;
  }
