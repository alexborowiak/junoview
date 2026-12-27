/* 59f-notes-graph.js: the notes as a graph.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- The graph ----
     A notes page's notes as dots, a line for each link between two of them
     (59e), each dot as big as its links make it and in its note's colour.
     Graph beside Grid and List (a notes page's Home; the bar over File
     control's Notes and the pane) shows it in the cards' place; This
     notes page or Every notes page in the project; a label (a tag and the
     tags under it) or a type narrows it; Notes with no links shows or
     hides the ones on their own.
       It does not move by itself. The places are worked out before the
       first drawing, to rest, and kept (jnGraphPlaces): a note added or
       linked moves the others a little, once, and nothing jiggles, since a
       graph that bounces is hard to read and some users ask for no motion.
       Drag a dot to put it elsewhere (only it moves), drag the paper to
       move round, the wheel or Zoom in and Zoom out to come closer, Fit to
       see it all. A press on a dot opens its note. Pointing at a dot
       lights it, its links and its neighbours, and says its whole name.
       The keys: Tab to the graph, the arrows from dot to dot, Enter opens.
     A note's own graph, its neighbours and theirs between them, stands
     beside its backlinks (jnRefsMount, 59e). */
  /* the graph of some notes: {nodes:[{id,page,note,deg}], edges:[[i,j]]}.
     A line is a link in a note's words or in one of its fields (a
     meeting's People, a task's Assignee). */
  function jnGraphOf(list){
    var at={},nodes=[],edges=[],seen={};
    list.forEach(function(g){
      if(at[g.note.id]!=null) return;
      at[g.note.id]=nodes.length;
      nodes.push({id:g.note.id,page:g.page,note:g.note,deg:0});
    });
    nodes.forEach(function(nd,i){
      var pr=nd.note.props||{};
      Object.keys(pr).reduce(function(l,k){return l.concat(pr[k]);},
        jnLinksOf(nd.note)).forEach(function(t){
        var j=typeof t==='string'?at[t]:null;
        if(j==null||j===i) return;
        var k=i<j?i+'.'+j:j+'.'+i;
        if(seen[k]) return;
        seen[k]=1;edges.push([i,j]);
        nd.deg++;nodes[j].deg++;
      });
    });
    return {nodes:nodes,edges:edges};
  }
  /* where each dot rests: a force layout run to the end before anything is
     drawn. `was` {id: [x,y]} keeps the places a graph had; a new dot starts
     by its neighbours. Deterministic: the same notes give the same picture. */
  function jnGraphPlaces(G,was,fixed){
    var n=G.nodes.length,P=[],i,j,k;
    was=was||{};
    var order=G.nodes.map(function(nd,x){return x;}).sort(function(a,b){
      return G.nodes[a].id<G.nodes[b].id?-1:1;});
    var spot={};
    order.forEach(function(x,r){
      var a=r*2.399963,rad=18*Math.sqrt(r+1);
      spot[x]=[Math.cos(a)*rad,Math.sin(a)*rad];
    });
    var nb=G.nodes.map(function(){return [];});
    G.edges.forEach(function(e){nb[e[0]].push(e[1]);nb[e[1]].push(e[0]);});
    var fresh=0;
    for(i=0;i<n;i++){
      var w=was[G.nodes[i].id];
      if(w){P.push([w[0],w[1]]);continue;}
      fresh++;
      P.push(null);
    }
    for(i=0;i<n;i++){
      if(P[i]) continue;
      var near=nb[i].filter(function(x){return P[x];});
      if(near.length){
        var sx=0,sy=0;
        near.forEach(function(x){sx+=P[x][0];sy+=P[x][1];});
        P[i]=[sx/near.length+spot[i][0]*.15,sy/near.length+spot[i][1]*.15];
      } else P[i]=spot[i].slice();
    }
    /* a graph kept rests already: a few steps settle what is new */
    var iters=fresh===n?(n<120?420:n<400?260:140):(fresh?90:0);
    var L=46,rep=L*L*1.1,grav=.012,maxStep=n<40?18:26;
    for(var it=0;it<iters;it++){
      var F=P.map(function(){return [0,0];}),cool=1-it/iters;
      for(i=0;i<n;i++) for(j=i+1;j<n;j++){
        var dx=P[i][0]-P[j][0],dy=P[i][1]-P[j][1],d2=dx*dx+dy*dy;
        if(d2<.01){dx=(i-j)*.1+.05;dy=.07;d2=dx*dx+dy*dy;}
        if(d2>L*L*64) continue;
        var f=rep/d2,d=Math.sqrt(d2);
        F[i][0]+=dx/d*f;F[i][1]+=dy/d*f;F[j][0]-=dx/d*f;F[j][1]-=dy/d*f;
      }
      G.edges.forEach(function(e){
        var a=P[e[0]],b=P[e[1]],dx2=b[0]-a[0],dy2=b[1]-a[1],
          d3=Math.sqrt(dx2*dx2+dy2*dy2)||.01,f2=(d3-L)*.08;
        F[e[0]][0]+=dx2/d3*f2;F[e[0]][1]+=dy2/d3*f2;
        F[e[1]][0]-=dx2/d3*f2;F[e[1]][1]-=dy2/d3*f2;
      });
      for(k=0;k<n;k++){
        if(fixed&&fixed[G.nodes[k].id]) continue;
        F[k][0]-=P[k][0]*grav;F[k][1]-=P[k][1]*grav;
        var m=Math.sqrt(F[k][0]*F[k][0]+F[k][1]*F[k][1]),s=maxStep*cool;
        if(m>s){F[k][0]*=s/m;F[k][1]*=s/m;}
        P[k][0]+=F[k][0];P[k][1]+=F[k][1];
      }
    }
    var out={};
    G.nodes.forEach(function(nd,x){out[nd.id]=[P[x][0],P[x][1]];});
    return out;
  }
  /* 5 at the least, so a note with no links is still a visible dot on a
     wide paper */
  function jnGraphR(nd){return 5+Math.min(10,Math.sqrt(nd.deg)*2.2);}
  /* ---- the graph, drawn ---------------------------------------------------
     host: where; o.list() the {page,note} it shows; o.open(page,id);
     o.small: a note's own graph (the arrows and Enter, no zoom); o.focus:
     the id in the middle of it; o.ctrlWheel: the wheel scrolls the page
     round it, Ctrl and the wheel zoom. Returns {draw, fit, zoom, paint,
     at, el}. */
  function jnGraphView(host,o){
    var V={host:host,o:o,z:1,x:0,y:0,places:{},G:null,hot:-1,key:-1,
      shown:false};
    var wrap=jnEl('div','jn-graph'+(o.small?' is-small':''));
    var cv=jnEl('canvas','jn-graph-cv');
    cv.tabIndex=0;
    cv.setAttribute('role','img');
    wrap.appendChild(cv);
    var tip=jnEl('div','jn-graph-tip');tip.hidden=true;
    wrap.appendChild(tip);
    host.appendChild(wrap);
    var cx=cv.getContext('2d');
    function css(name,d){
      var v=getComputedStyle(wrap).getPropertyValue(name).trim();
      return v||d;
    }
    function sizeOf(){
      var w=Math.max(120,wrap.clientWidth),h=Math.max(120,wrap.clientHeight);
      return {w:w,h:h};
    }
    /* the graph's own coordinates to the canvas's, and back */
    function toScr(p,S){return [S.w/2+(p[0]+V.x)*V.z,S.h/2+(p[1]+V.y)*V.z];}
    function toG(px,py,S){return [(px-S.w/2)/V.z-V.x,(py-S.h/2)/V.z-V.y];}
    V.fit=function(){
      var G=V.G,S=sizeOf();
      if(!G||!G.nodes.length){V.z=1;V.x=0;V.y=0;return;}
      var x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;
      G.nodes.forEach(function(nd){
        var p=V.places[nd.id];
        x0=Math.min(x0,p[0]);y0=Math.min(y0,p[1]);
        x1=Math.max(x1,p[0]);y1=Math.max(y1,p[1]);
      });
      var pad=o.small?26:60;
      V.z=Math.max(.15,Math.min(o.small?1.4:2.2,
        Math.min((S.w-pad*2)/Math.max(1,x1-x0),(S.h-pad*2)/Math.max(1,y1-y0))));
      V.x=-(x0+x1)/2;V.y=-(y0+y1)/2;
    };
    /* the notes, laid out: kept places, and new ones settled among them */
    V.draw=function(again){
      var list=o.list(),on=V.G&&V.G.nodes[V.key];
      V.G=jnGraphOf(list);
      /* (its places in the list are not what they were) */
      V.hot=-1;tip.hidden=true;
      V.key=on?V.G.nodes.map(function(nd){return nd.id;}).indexOf(on.id):-1;
      var keep={};
      V.G.nodes.forEach(function(nd){
        if(V.places[nd.id]) keep[nd.id]=V.places[nd.id];});
      V.places=jnGraphPlaces(V.G,keep,null);
      if(!V.shown||again){V.fit();V.shown=true;}
      cv.setAttribute('aria-label',(o.small?'The notes linked to this one: '
        :'Graph of ')+V.G.nodes.length+' note'+(V.G.nodes.length===1?'':'s')
        +' and '+V.G.edges.length+' link'+(V.G.edges.length===1?'':'s')
        +'. Arrow keys go from note to note, Enter opens one');
      paint();
    };
    function near(i){
      var out={};out[i]=1;
      V.G.edges.forEach(function(e){
        if(e[0]===i) out[e[1]]=1; else if(e[1]===i) out[e[0]]=1;});
      return out;
    }
    function label(nd){
      var t=jnName(nd.note);
      return t.length>30?t.slice(0,28)+'…':t;
    }
    function paint(){
      var S=sizeOf(),dpr=window.devicePixelRatio||1;
      if(cv.width!==Math.round(S.w*dpr)||cv.height!==Math.round(S.h*dpr)){
        cv.width=Math.round(S.w*dpr);cv.height=Math.round(S.h*dpr);
        cv.style.width=S.w+'px';cv.style.height=S.h+'px';
      }
      cx.setTransform(dpr,0,0,dpr,0,0);
      cx.clearRect(0,0,S.w,S.h);
      var G=V.G;
      if(!G) return;
      var ink=css('--chrome-ink','#ddd'),ink3=css('--chrome-ink-2','#aaa'),
        line=css('--jn-graph-line','rgba(140,140,140,.45)'),
        acc=css('--accent','#d08a2c'),dot=css('--jn-graph-dot','#9aa4ad');
      var on=V.hot>=0?V.hot:V.key,lit=on>=0?near(on):null,
        mid=o.focus?G.nodes.map(function(nd){return nd.id;}).indexOf(o.focus):-1;
      /* the links */
      cx.lineWidth=1;
      G.edges.forEach(function(e){
        var a=toScr(V.places[G.nodes[e[0]].id],S),b=toScr(V.places[G.nodes[e[1]].id],S);
        var hit=lit&&(e[0]===on||e[1]===on);
        cx.globalAlpha=lit&&!hit?.18:1;
        cx.strokeStyle=hit?acc:line;
        cx.lineWidth=hit?1.6:1;
        cx.beginPath();cx.moveTo(a[0],a[1]);cx.lineTo(b[0],b[1]);cx.stroke();
      });
      /* the dots */
      G.nodes.forEach(function(nd,i){
        var p=toScr(V.places[nd.id],S),r=jnGraphR(nd)*Math.max(.7,Math.min(1.5,V.z));
        if(o.small) r=Math.max(3.5,r*.8);
        var c=jnColor(nd.note.color)[2]||dot;
        cx.globalAlpha=lit&&!lit[i]?.25:1;
        cx.fillStyle=c;
        cx.beginPath();cx.arc(p[0],p[1],r,0,Math.PI*2);cx.fill();
        if(i===on||i===mid){
          cx.lineWidth=2;cx.strokeStyle=i===mid&&i!==on?ink:acc;
          cx.beginPath();cx.arc(p[0],p[1],r+3,0,Math.PI*2);cx.stroke();
        }
      });
      /* the names: near enough to read, a lit dot's and its neighbours',
         and the biggest dots' always */
      var big=G.nodes.map(function(nd){return nd.deg;}).sort(function(a,b){
        return b-a;})[Math.min(G.nodes.length-1,4)]||0;
      cx.font='500 '+(o.small?10.5:12)+'px '+css('--sans','sans-serif');
      cx.textAlign='center';cx.textBaseline='top';
      /* the lit one first, then by links: a name that would cover one
         already written is left out (pointing at its dot says it) */
      var put=[],fh=o.small?13:14;
      G.nodes.map(function(nd,i){return i;}).sort(function(a,b){
        var ka=a===on?1e6:lit&&lit[a]?1e5:G.nodes[a].deg,
          kb=b===on?1e6:lit&&lit[b]?1e5:G.nodes[b].deg;
        return kb-ka||a-b;
      }).forEach(function(i){
        var nd=G.nodes[i];
        var show=o.small||V.z>=.8||(lit&&lit[i])||(nd.deg&&nd.deg>=big&&V.z>=.35);
        if(!show) return;
        var p=toScr(V.places[nd.id],S),r=jnGraphR(nd)*Math.max(.7,Math.min(1.5,V.z));
        var t=i===on?jnName(nd.note).slice(0,80):label(nd),w=cx.measureText(t).width;
        /* inside the paper, whole, near its dot */
        var lx=Math.max(w/2+4,Math.min(S.w-w/2-4,p[0]));
        var box=[lx-w/2-2,p[1]+r+3,lx+w/2+2,p[1]+r+3+fh];
        if(i!==on&&put.some(function(q){
          return box[0]<q[2]&&box[2]>q[0]&&box[1]<q[3]&&box[3]>q[1];})) return;
        put.push(box);
        cx.globalAlpha=lit&&!lit[i]?.3:1;
        cx.fillStyle=i===on?ink:ink3;
        cx.fillText(t,lx,p[1]+r+4);
      });
      cx.globalAlpha=1;
    }
    V.paint=paint;
    /* where a note's dot is, in the page's coordinates (the tests) */
    V.at=function(id){
      var p=V.places[id];
      if(!p) return null;
      var q=toScr(p,sizeOf()),r=cv.getBoundingClientRect();
      return [Math.round((r.left+q[0])*100)/100,Math.round((r.top+q[1])*100)/100];
    };
    function hitAt(px,py){
      var S=sizeOf(),best=-1,bd=1e9;
      (V.G?V.G.nodes:[]).forEach(function(nd,i){
        var p=toScr(V.places[nd.id],S),r=jnGraphR(nd)*Math.max(.7,Math.min(1.5,V.z))+5,
          d=Math.hypot(p[0]-px,p[1]-py);
        if(d<=r&&d<bd){bd=d;best=i;}
      });
      return best;
    }
    function local(e){var r=cv.getBoundingClientRect();return [e.clientX-r.left,e.clientY-r.top];}
    /* a press: on a dot, a drag moves it and a press alone opens its note;
       on the paper, a drag moves the view */
    cv.addEventListener('pointerdown',function(e){
      if(e.button!==0||!V.G) return;
      e.preventDefault();
      try{cv.focus({preventScroll:true});}catch(x){}
      var p0=local(e),i=hitAt(p0[0],p0[1]),moved=false,S=sizeOf();
      var start=i>=0?V.places[V.G.nodes[i].id].slice():[V.x,V.y];
      try{cv.setPointerCapture(e.pointerId);}catch(x){}
      function mv(ev){
        var p=local(ev),dx=p[0]-p0[0],dy=p[1]-p0[1];
        if(!moved&&Math.abs(dx)+Math.abs(dy)<5) return;
        moved=true;
        if(i>=0) V.places[V.G.nodes[i].id]=[start[0]+dx/V.z,start[1]+dy/V.z];
        else {V.x=start[0]+dx/V.z;V.y=start[1]+dy/V.z;}
        paint();
      }
      function up(){
        cv.removeEventListener('pointermove',mv);
        cv.removeEventListener('pointerup',up);
        cv.removeEventListener('pointercancel',up);
        if(!moved&&i>=0){
          var nd=V.G.nodes[i];
          o.open(nd.page,nd.id);
        }
      }
      cv.addEventListener('pointermove',mv);
      cv.addEventListener('pointerup',up);
      cv.addEventListener('pointercancel',up);
    });
    cv.addEventListener('mousemove',function(e){
      var p=local(e),i=hitAt(p[0],p[1]);
      cv.style.cursor=i>=0?'pointer':'grab';
      if(i===V.hot) return;
      V.hot=i;paint();
      if(i>=0){
        tip.textContent=jnName(V.G.nodes[i].note);
        tip.hidden=false;
        tip.style.left=Math.round(p[0]+12)+'px';tip.style.top=Math.round(p[1]+12)+'px';
      } else tip.hidden=true;
    });
    cv.addEventListener('mouseleave',function(){V.hot=-1;tip.hidden=true;paint();});
    /* the wheel: closer or further, round the pointer */
    if(!o.small) cv.addEventListener('wheel',function(e){
      /* in a page that scrolls (the pane) the wheel scrolls
         it, and Ctrl and the wheel come closer */
      if(o.ctrlWheel&&!e.ctrlKey&&!e.metaKey) return;
      e.preventDefault();
      var p=local(e),S=sizeOf(),g=toG(p[0],p[1],S);
      V.zoom(V.z*Math.pow(1.0015,-e.deltaY),g,p);
    },{passive:false});
    V.zoom=function(z,g,p){
      var S=sizeOf();
      z=Math.max(.15,Math.min(4,z));
      if(!g){p=[S.w/2,S.h/2];g=toG(p[0],p[1],S);}
      V.z=z;
      V.x=(p[0]-S.w/2)/V.z-g[0];V.y=(p[1]-S.h/2)/V.z-g[1];
      paint();
    };
    cv.addEventListener('keydown',function(e){
      var G=V.G;
      if(!G||!G.nodes.length) return;
      var k=e.key;
      if(/^Arrow/.test(k)){
        e.preventDefault();e.stopPropagation();
        var cur0=V.key>=0?V.key:-1,S=sizeOf();
        if(cur0<0){V.key=0;paint();return;}
        var p=toScr(V.places[G.nodes[cur0].id],S),best=-1,bs=1e9;
        G.nodes.forEach(function(nd,i){
          if(i===cur0) return;
          var q=toScr(V.places[nd.id],S),dx=q[0]-p[0],dy=q[1]-p[1];
          var ok=k==='ArrowRight'?dx>2:k==='ArrowLeft'?dx<-2:k==='ArrowDown'?dy>2:dy<-2;
          if(!ok) return;
          var along=k==='ArrowRight'||k==='ArrowLeft'?Math.abs(dx):Math.abs(dy),
            off=k==='ArrowRight'||k==='ArrowLeft'?Math.abs(dy):Math.abs(dx),
            s=along+off*2.5;
          if(s<bs){bs=s;best=i;}
        });
        if(best>=0){V.key=best;paint();}
      } else if(k==='Enter'&&V.key>=0){
        e.preventDefault();e.stopPropagation();
        var nd=G.nodes[V.key];o.open(nd.page,nd.id);
      } else if(!o.small&&(k==='+'||k==='=')){e.preventDefault();V.zoom(V.z*1.25);}
      else if(!o.small&&k==='-'){e.preventDefault();V.zoom(V.z/1.25);}
    });
    /* (a redraw takes the canvas out of the page and gives it the keys back:
       the note they are on is let go only when they went elsewhere) */
    cv.addEventListener('blur',function(){
      setTimeout(function(){
        if(document.activeElement===cv) return;
        V.key=-1;
        if(wrap.isConnected) paint();
      },0);
    });
    if(typeof ResizeObserver==='function'){
      var ro=new ResizeObserver(function(){
        if(!wrap.isConnected){ro.disconnect();return;}
        paint();});
      ro.observe(wrap);
    }
    V.el=wrap;
    return V;
  }
  /* ---- the graph on a board ----------------------------------------------
     A board shows its notes as a graph while its kind's choice says so
     (jnPref 'graph-page', 'graph-control', 'graph-pane'): drawn in the
     cards' place by the board's own draw (jnGraphBoard, 59b), over a bar
     of its own. */
  function jnGraphOnFor(B){
    return jnPref('graph-'+B.o.kind,'')==='on'
      &&!(B.o.kind==='page'&&jnNoNotes(pres.name));
  }
  function jnGraphSet(B,on){
    jnPrefSet('graph-'+B.o.kind,on?'on':'');
    B.graphFit=true;
    jnBoardsDraw();
  }
  /* Graph beside Grid and List (the pane: in its bar; a notes page: Home's
     View, whose presses are 59c's jnHomeView) */
  function jnGraphSeg(B,seg,bar){
    if(B.o.kind==='page'){B.graphB=document.getElementById('jn-vw-graph');return;}
    var b=jnBtn(bic('graph'),'Graph','The notes as a graph of the links between '
      +'them',function(){jnGraphSet(B,!jnGraphOnFor(B));});
    b.setAttribute('aria-pressed','false');
    B.graphB=b;
    if(!seg){b.classList.add('jn-graph-b');bar.appendChild(b);return;}
    $$('.fdp-viewb',seg).forEach(function(x){
      /* Grid and List are the cards again */
      x.addEventListener('click',function(){
        if(jnGraphOnFor(B)) jnGraphSet(B,false);},true);
    });
    b.classList.add('fdp-viewb');b.dataset.view='graph';
    seg.appendChild(b);
  }
  /* the notes the graph of board B shows, {page, note} */
  function jnGraphNotes(B){
    var ps=(B.o.pages()||[]).filter(function(p){
      return (presFacts(p)||{}).kind==='notes';});
    if(B.o.kind==='pane'&&B.st.page&&ps.indexOf(B.st.page)>=0) ps=[B.st.page];
    var G=B.gst||{};
    if(B.o.kind==='page'&&G.scope==='all'&&ps[0]) ps=jnLinkPages(ps[0]);
    var st={view:B.st.view||'notes',label:B.st.label,
      q:B.st.q,color:B.st.color,tag:B.st.tag,type:B.st.type,
      ntype:B.st.ntype};             /* (Home's Filter > Type, design pass 12) */
    /* (design pass 12: on a notes page Home's Filter is the one filter --
       the graph's own Label and Type, a second pair, are a pane's and File
       control's) */
    if(B.o.kind==='page'){G.label='';G.type='';}
    var out=[];
    ps.forEach(function(p){
      jnPick(jnNotesOf(p),st).forEach(function(n){
        if(G.label&&!(n.labels||[]).some(function(l){
          return l===G.label||l.indexOf(G.label+'/')===0;})) return;
        if(G.type&&n.type!==G.type) return;
        out.push({page:p,note:n});
      });
    });
    if(G.lone===false){
      var Gr=jnGraphOf(out);
      var keep={};
      Gr.nodes.forEach(function(nd){if(nd.deg) keep[nd.id]=1;});
      out=out.filter(function(g){return keep[g.note.id];});
    }
    return out;
  }
  /* the graph's bar: what it shows, and Zoom out, Zoom in and Fit */
  function jnGraphBar(B){
    B.gst=B.gst||{scope:jnPref('graph-scope','page'),label:'',type:'',
      lone:jnPref('graph-lone','on')!=='off'};
    var G=B.gst,el=jnEl('div','jn-gbar'),say=jnEl('span','jn-gsay');
    function sel(lab,opts,cur,fn){
      var w=jnEl('label','',lab),s=jnEl('select','rbn-sel');
      opts.forEach(function(o){
        var op=jnEl('option','',o[1]);op.value=o[0];s.appendChild(op);});
      s.value=cur;
      s.addEventListener('change',function(){fn(s.value);});
      s.addEventListener('keydown',function(e){e.stopPropagation();});
      w.appendChild(s);el.appendChild(w);
      return s;
    }
    function again(){B.graphFit=true;B.drawSoon();}
    return {el:el,draw:function(){
      el.innerHTML='';
      var ps=(B.o.pages()||[]).filter(function(p){
        return (presFacts(p)||{}).kind==='notes';});
      if(B.o.kind==='page'&&ps[0]&&jnLinkPages(ps[0]).length>1)
        sel('Show',[['page','This notes page'],['all','Every notes page in the '
          +'project']],G.scope,function(v){
          G.scope=v;jnPrefSet('graph-scope',v);again();});
      var labs=[],types=[],tname={};
      (G.scope==='all'&&ps[0]?jnLinkPages(ps[0]):ps).forEach(function(p){
        jnNotesOf(p).forEach(function(n){
          (n.labels||[]).forEach(function(l){
            /* a tag under another names its parent too (#project/alpha) */
            var parts=l.split('/');
            for(var i=1;i<=parts.length;i++){
              var x=parts.slice(0,i).join('/');
              if(labs.indexOf(x)<0) labs.push(x);
            }
          });
          if(typeof n.type==='string'&&n.type&&types.indexOf(n.type)<0){
            /* by the name its page gives it (types, 59h) */
            var ty=jnTypeOf(p,n.type);
            tname[n.type]=ty?ty.name:n.type;
            types.push(n.type);
          }
        });
      });
      labs.sort(function(a,b){return a.toLowerCase().localeCompare(b.toLowerCase());});
      if(G.label&&labs.indexOf(G.label)<0) G.label='';
      if(labs.length&&B.o.kind!=='page') sel('Label',[['','Every label']].concat(labs.map(function(l){
        var d=l.split('/').length-1;
        return [l,new Array(d+1).join('\u2003')+l.split('/').pop()];})),
        G.label,function(v){G.label=v;again();});
      if(G.type&&types.indexOf(G.type)<0) G.type='';
      if(types.length&&B.o.kind!=='page') sel('Type',[['','Every type']].concat(types.map(function(t){
        return [t,tname[t]];})),G.type,
        function(v){G.type=v;again();});
      var lw=jnEl('label','jn-glone'),cb=jnEl('input');
      cb.type='checkbox';cb.checked=G.lone!==false;
      cb.addEventListener('change',function(){
        G.lone=cb.checked;jnPrefSet('graph-lone',cb.checked?'on':'off');again();});
      lw.appendChild(cb);lw.appendChild(document.createTextNode('Notes with no links'));
      el.appendChild(lw);
      /* Zoom out, Zoom in and Fit are one group, with how many notes and
         links beside them, rather than the count standing alone at the far
         end of the row */
      var zs=jnEl('span','fdp-viewseg jn-gzoom');
      zs.setAttribute('role','group');zs.setAttribute('aria-label','Zoom');
      zs.appendChild(jnBtn(bic('minus'),'Zoom out','Further away (-)',function(){
        if(B.graphV) B.graphV.zoom(B.graphV.z/1.3);}));
      zs.appendChild(jnBtn(bic('plus'),'Zoom in','Closer (+)',function(){
        if(B.graphV) B.graphV.zoom(B.graphV.z*1.3);}));
      zs.appendChild(jnBtn(bic('expand'),'Fit','The whole graph in view',function(){
        if(B.graphV){B.graphV.fit();B.graphV.paint();}}));
      el.appendChild(zs);
      el.appendChild(say);
    },say:say};
  }
  /* 59b draw's: the graph in the cards' place, when the board shows it.
     True when it drew it. */
  function jnGraphBoard(B,list){
    var on=jnGraphOnFor(B)&&!/^(bin|arch|tpl)$/.test(B.st.view);
    B.host.classList.toggle('jn-graphing',on);
    if(B.graphB){
      B.graphB.setAttribute('aria-pressed',String(on));
      if(on&&B.graphB.parentNode) $$('[data-view]',B.graphB.parentNode).forEach(function(x){
        x.setAttribute('aria-pressed',String(x===B.graphB));});
      if(on) jnViewIcon();
    }
    if(!on) return false;
    if(!B.gbar) B.gbar=jnGraphBar(B);
    list.appendChild(B.gbar.el);
    B.gbar.draw();
    if(!B.graphHold){
      B.graphHold=jnEl('div','jn-graph-hold');
      B.graphV=jnGraphView(B.graphHold,{list:function(){return jnGraphNotes(B);},
        ctrlWheel:B.o.kind!=='page',
        open:function(p,id){
          jnOpen(p,id);}});
    }
    /* with no link among the notes, a message over the paper says what the
       graph is for and how a link is made */
    if(!B.gnone){
      B.gnone=jnEl('div','jn-gnone');
      B.gnone.setAttribute('role','status');
      B.gnone.appendChild(jnEl('h3','','Your notes aren’t linked yet'));
      B.gnone.appendChild(jnEl('p','','Use Link to note, or type [[, to link notes.'));
    }
    list.appendChild(B.gnone);
    list.appendChild(B.graphHold);
    B.graphV.draw(!!B.graphFit);
    B.graphFit=false;
    var G=B.graphV.G;
    /* with no link among the notes the graph is a scatter of names, so the
       line says how a link is made */
    B.gbar.say.textContent=G.nodes.length+' note'+(G.nodes.length===1?'':'s')+', '
      +(G.edges.length?G.edges.length+' link'+(G.edges.length===1?'':'s')
        :'no links');
    B.gnone.hidden=!!G.edges.length||!G.nodes.length;
    return true;
  }
  /* ---- a note's own graph, beside its backlinks ---- */
  function jnRefsSide(R,n,page){
    var side=R.side;
    if(!side) return;
    var mine=jnLinksOf(n),list=[{page:page,note:n}],seen={};
    seen[n.id]=1;
    jnLinkable(page).forEach(function(g){
      if(seen[g.note.id]) return;
      if(mine.indexOf(g.note.id)>=0||jnLinksOf(g.note).indexOf(n.id)>=0
         ||jnFieldsTo(g.note,n.id).length||jnFieldsTo(n,g.note.id).length){
        seen[g.note.id]=1;list.push(g);}
    });
    list=list.slice(0,40);
    side.innerHTML='';
    side.hidden=list.length<2;
    if(side.hidden) return;
    side.appendChild(jnEl('div','jn-refs-h jn-refs-gh','Graph of this note'));
    var V=jnGraphView(side,{small:true,focus:n.id,list:function(){return list;},
      open:function(p,id){
        if(id===n.id) return;
        jnFollowNote(id,{page:page,id:n.id});}});
    /* drawn once it is on the page and has its size */
    setTimeout(function(){if(V.el.isConnected) V.draw(true);},0);
  }
