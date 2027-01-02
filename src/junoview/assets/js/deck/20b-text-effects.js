/* 20b-text-effects.js: what words can wear beside their typeface, size and
   colour: spacing, outline, shadow, glow, a gradient, a kind of underline
   and capitals. Part of the deck editor's single IIFE (see 00-page.js); it
   does not parse on its own. */
  /* ---- Text effects ----
     Things words can wear, on the whole box or on some of its words:

       chs  character spacing, in em of the words (so it is the same
            spacing at every size and zoom); 0 is none
       tol  an outline {w, c}: w in px of a page 720 tall, as a border's
            weight is, c a colour or a token
       tsh  a shadow {ang, d, b, a, c}: a box's shadow's own numbers and
            units (shadowNums), the words' alone
       tgl  a glow {b, a, c}: how far in px of a page 720 tall, how solid,
            and its colour
       tgr  a gradient {a, s}: its angle (0 runs to the right, 90 down) and
            2 to 6 colours with their places, [[0, c], [100, c]]; across
            the whole box's words, or the run's
       tul  an underline of its own kind {k, c}: k one of TFX_UL, c a
            colour when it is not the words'. A box's a.u is set with it,
            which is the plain line an older build draws
       tcs  capitals: 'small' or 'all'

     A box keeps them as keys of its own. Words keep theirs on a span's
     data-tfx, as JSON of the same keys, where 0 is "not here", so words can
     leave off what the box wears. All of it is CSS on the words, so the
     editor, the show, a PDF, the standalone page, a slide's picture and its
     SVG draw the one thing. A token is resolved as it is painted, never
     stored. */
  var TFX_KEYS=['chs','tol','tsh','tgl','tgr','tul','tcs'];
  var TFX_SPACE=[['vtight','Very tight',-0.1],['tight','Tight',-0.05],
    ['normal','Normal',0],['loose','Loose',0.1],['vloose','Very loose',0.2]];
  var TFX_LINE=[['none','None',0],['thin','Thin',0.75],['medium','Medium',1.5],
    ['thick','Thick',3]];
  var TFX_SHADE=[['none','None',null],
    ['soft','Soft',{ang:90,d:2,b:4,a:0.5}],
    ['hard','Hard',{ang:45,d:3,b:0,a:0.55}],
    ['lift','Lifted',{ang:90,d:6,b:10,a:0.45}]];
  var TFX_GLOW=[['none','None',0],['small','Small',5],['medium','Medium',10],
    ['large','Large',18]];
  /* an underline's kind: [its name, CSS's word for it, its weight where it
     is not the plain one] */
  var TFX_UL={single:['Single','solid',''],double:['Double','double',''],
    thick:['Thick','solid','.15em'],dotted:['Dotted','dotted',''],
    dashed:['Dashed','dashed',''],wavy:['Wavy','wavy','']};
  /* a logbook's words are a page's, 11 points and not a slide's 18 and more,
     so the presets' lengths are scaled down by these */
  var TFX_LB={tol:0.3,tsh:0.5,tgl:0.5};
  function tfxPreK(k){return (tfxKeep&&tfxKeep.lb&&TFX_LB[k])||1;}
  function tfxPreN(k,v){return Math.round(v*tfxPreK(k)*100)/100;}
  function tfxPreSh(p){
    if(!p) return null;
    var o=deep(p);
    o.d=tfxPreN('tsh',o.d);o.b=tfxPreN('tsh',o.b);
    return o;
  }
  var TFX_COL=/^(@[A-Za-z0-9_-]{1,40}|#[0-9a-f]{3,8}|rgba?\([\d.,%\s\/]{3,40}\))$/i;
  function tfxNum(v,lo,hi,dig){
    v=(typeof v==='number')?v:NaN;
    if(!isFinite(v)) return null;
    var p=Math.pow(10,dig);
    return Math.round(Math.max(lo,Math.min(hi,v))*p)/p;
  }
  /* one effect's value made safe: 0 for none, null for nonsense */
  function tfxClean(k,v){
    if(v===0||v===false) return 0;
    if(k==='chs') return tfxNum(v,-0.5,2,4);
    if(k==='tcs') return v==='small'||v==='all'?v:null;
    if(!v||typeof v!=='object') return null;
    var c=(typeof v.c==='string'&&TFX_COL.test(v.c.trim()))?v.c.trim():'';
    var o={};
    if(k==='tol'){
      var w=tfxNum(v.w,0,40,2);
      if(w===null||!c) return null;
      return w>0?{w:w,c:c}:0;
    }
    if(k==='tsh'){
      ['ang','d','b','a'].forEach(function(q){
        o[q]=tfxNum(v[q],q==='ang'?-3600:0,q==='ang'?3600:q==='a'?1:100,
          q==='ang'?1:2);});
      if(o.ang===null||o.d===null||o.b===null||o.a===null) return null;
      o.ang=Math.round((((o.ang%360)+360)%360)*10)/10;
      if(c&&!/^(#000|#000000)$/i.test(c)) o.c=c;
      return o;
    }
    if(k==='tgl'){
      var b=tfxNum(v.b,0,100,2),a=tfxNum(v.a,0,1,2);
      if(b===null||a===null||!c) return null;
      return b>0?{b:b,a:a,c:c}:0;
    }
    if(k==='tul'){
      if(!TFX_UL.hasOwnProperty(v.k)) return null;
      o.k=v.k;
      if(c) o.c=c;
      return o;
    }
    if(k==='tgr'){
      var at=tfxNum(v.a,-3600,3600,1),s=Array.isArray(v.s)?v.s.slice(0,6):[];
      s=s.map(function(q){
        var n=Array.isArray(q)?tfxNum(q[0],0,100,1):null,
          h=n!==null&&typeof q[1]==='string'?q[1].trim():'';
        return TFX_COL.test(h)?[n,h]:null;
      }).filter(Boolean).sort(function(p,q){return p[0]-q[0];});
      if(s.length<2) return null;
      return {a:Math.round((((at||0)%360+360)%360)*10)/10,s:s};
    }
    return null;
  }
  /* a longer row of stops as the six a gradient has */
  function tfxStops(s){
    return s.length>6?[0,1,2,3,4,5].map(function(i){
      return s[Math.round(i*(s.length-1)/5)];}):s;
  }
  /* what an object (a box, or a span's JSON) says, checked */
  function tfxOf(o){
    var out={};
    if(o) TFX_KEYS.forEach(function(k){
      if(o[k]===undefined) return;
      var v=tfxClean(k,o[k]);
      if(v!==null) out[k]=v;
    });
    return out;
  }
  function tfxParse(attr){
    if(!attr) return {};
    try{return tfxOf(JSON.parse(attr));}catch(e){return {};}
  }
  /* a span's own, as it is stored: '' for nothing to say */
  function tfxAttr(attr){
    var o=(typeof attr==='string')?tfxParse(attr):tfxOf(attr);
    return Object.keys(o).length?JSON.stringify(o):'';
  }
  function tfxHas(a){
    return !!a&&TFX_KEYS.some(function(k){return !!a[k];});
  }
  /* ---- drawn -------------------------------------------------------------- */
  /* the text-shadow a glow and a shadow make together. A glow is four
     shadows with no distance, which is as dense near the letters as
     PowerPoint's and ends where its does. */
  function tfxShadowCss(f,k){
    var out=[],px=function(v){return (v*k).toFixed(2)+'px';};
    if(f.tgl&&f.tgl.a>0){
      var g=shadowRgba(f.tgl.c,f.tgl.a);
      [0.35,0.6,0.6,1].forEach(function(q){
        out.push('0 0 '+px(f.tgl.b*q)+' '+g);});
    }
    if(f.tsh&&f.tsh.a>0){
      var r=f.tsh.ang*Math.PI/180;
      out.push(px(f.tsh.d*Math.cos(r))+' '+px(f.tsh.d*Math.sin(r))+' '
        +px(f.tsh.b)+' '+shadowRgba(f.tsh.c||'#000000',f.tsh.a));
    }
    return out.length?out.join(','):'none';
  }
  /* `f`: the effects to draw; `say`: which of them this element says for
     itself (the rest it has from what it is in) */
  function tfxCss(el,f,k,say){
    say=say||f;
    if(!say||!el.style) return;
    if(say.chs!==undefined) el.style.letterSpacing=f.chs?f.chs+'em':'normal';
    if(say.tol!==undefined){
      el.style.webkitTextStrokeWidth=f.tol?(f.tol.w*k).toFixed(2)+'px':'0px';
      el.style.webkitTextStrokeColor=f.tol?tokVal(f.tol.c):'';
    }
    if(say.tsh!==undefined||say.tgl!==undefined||say.tgr!==undefined){
      /* cut out of a gradient, the words are see-through, and a text shadow
         would show in front of the colours: a filter casts it behind them */
      el.style.textShadow=f.tgr?'none':tfxShadowCss(f,k);
      if(say.tgr!==undefined) tfxInk(el,f,k);
    }
    if(say.tul!==undefined){
      var u=f.tul&&TFX_UL[f.tul.k];
      el.style.textDecorationLine=u?'underline':'';
      el.style.textDecorationStyle=u?u[1]:'';
      el.style.textDecorationThickness=u?u[2]:'';
      el.style.textDecorationColor=u&&f.tul.c?tokVal(f.tul.c):'';
    }
    if(say.tcs!==undefined){
      el.style.fontVariantCaps=f.tcs==='small'?'small-caps':'normal';
      el.style.textTransform=f.tcs==='all'?'uppercase':'none';
    }
  }
  /* ---- Gradient words ----
     The gradient is painted behind the words and cut to their shape, with
     the words themselves see-through: -webkit-text-fill-color, so that
     `color` is still the words' own, for the caret, for a highlighted word
     and for a word with a colour of its own (deck.css, .tfx-grad). Words
     with a marker behind them stay one colour, which the marker would
     otherwise hide. */
  function tfxInk(el,f,k){
    var g=f.tgr,st=el.style,
      on=!!g&&!(el.hasAttribute&&el.hasAttribute('data-hl'));
    st.backgroundImage=on?tfxGradCss(g):'';
    st.webkitBackgroundClip=on?'text':'';
    st.backgroundClip=on?'text':'';
    st.webkitTextFillColor=on?'transparent':f.tgr===0?'currentcolor':'';
    st.filter=on?tfxDrop(f,k):'';
  }
  /* the plain underline and strike of a box whose words are a gradient are
     on the words' own element, where they are cut out of it too */
  function tfxDeco(box,tx,a){
    var u=a.u&&!a.tul,d=((u?'underline ':'')+(a.strike?'line-through':''))
      .trim(),on=a.tgr&&!a.tul;
    (on?tx:box).style.textDecorationLine=d;
  }
  /* `at`: where a stop, 0 to 100, comes on the element; unsaid, as it is */
  function tfxGradCss(g,at){
    return 'linear-gradient('+Math.round((g.a+90)*10)/10+'deg, '
      +g.s.map(function(q){
        return tokVal(q[1])+' '+(at?+at(q[0]).toFixed(2):q[0])+'%';
      }).join(', ')+')';
  }
  /* A box's gradient goes from its first letter to its last, not from one
     side of the box to the other. So the words are measured where they
     stand and the stops moved to them, as shares of the box's own gradient,
     which hold at any size the page is shown. What is outside the words (a
     bullet, a letter typed since) has the colour of the nearer end. */
  function tfxFit(tx){
    var f=tx&&tx._tfx,g=f&&f.tgr;
    if(!g||!tx.isConnected) return;
    var box=tx.parentElement,tr=box?box.style.transform:'',n,e=null,
      w=document.createTreeWalker(tx,NodeFilter.SHOW_TEXT,null),
      r=document.createRange();
    if(tr) box.style.transform='none';
    var b=tx.getBoundingClientRect();
    while((n=w.nextNode())){
      if(!/\S/.test(n.nodeValue)) continue;
      r.selectNodeContents(n);
      var q=r.getBoundingClientRect();
      if(!(q.width>0)) continue;
      e=e?[Math.min(e[0],q.left),Math.min(e[1],q.top),
        Math.max(e[2],q.right),Math.max(e[3],q.bottom)]
        :[q.left,q.top,q.right,q.bottom];
    }
    if(tr) box.style.transform=tr;
    if(!e||!(b.width>0)) return;
    var a=g.a*Math.PI/180,c=Math.cos(a),s=Math.sin(a);
    function half(W,H){return (Math.abs(c)*W+Math.abs(s)*H)/2;}
    var long=half(b.width,b.height)||1,own=half(e[2]-e[0],e[3]-e[1]),
      off=c*((e[0]+e[2])-(b.left+b.right))/2
        +s*((e[1]+e[3])-(b.top+b.bottom))/2;
    tx.style.backgroundImage=tfxGradCss(g,function(p){
      return ((off+(p/50-1)*own)/long+1)*50;});
  }
  /* On paper. Words cut out of a gradient are a mask in a PDF, and readers
     show a hair of the gradient along a mask's edges at some sizes. So on a
     page to be printed those edges are far off it, with the gradient and
     the words where they were. */
  function tfxOnPaper(root){
    var far=6000;
    $$('.tfx-grad,[data-tfx*="tgr"]',root).forEach(function(el){
      var cs=getComputedStyle(el),box=el.closest('.an-text')||el.parentNode,
        st=el.style,turn=box.style.transform;
      /* (with a shadow it is a picture there, and has no mask) */
      if(cs.visibility==='hidden'||cs.filter!=='none'
         ||(cs.webkitBackgroundClip||cs.backgroundClip)!=='text') return;
      box.style.transform='none';
      var z=box.getBoundingClientRect().width/box.offsetWidth||1,w=0,h=0;
      [].forEach.call(el.getClientRects(),function(r){w+=r.width/z;h=r.height/z;});
      box.style.transform=turn;
      var was=['Top','Right','Bottom','Left'].map(function(s){
        return [s,parseFloat(cs['padding'+s])||0,parseFloat(cs['margin'+s])||0];});
      was.forEach(function(x){
        st['padding'+x[0]]=x[1]+far+'px';
        st['margin'+x[0]]=x[2]-far+'px';});
      st.backgroundOrigin='border-box';
      st.backgroundRepeat='no-repeat';
      st.backgroundPosition=far+'px '+far+'px';
      st.backgroundSize=w.toFixed(2)+'px '+h.toFixed(2)+'px';
    });
  }
  /* a box's words: `tx` their element, `a` the box */
  function tfxPaint(tx,a,k){
    var f=tfxOf(a);
    tx._tfx=f;tx._tfxK=k;
    if(Object.keys(f).length) tfxCss(tx,f,k);
    tx.classList.toggle('tfx-grad',!!f.tgr);
    if(f.tgr){
      /* lines set close reach past the element's foot and top */
      tx.style.setProperty('--tg-v',
        (0.15+Math.max(0,(1.35-(+a.lh||1.35))/2)).toFixed(2)+'em');
    }
    tfxRuns(tx);
  }
  /* ...and the words in it with effects of their own (parasDraw asks,
     whenever it has drawn some) */
  function tfxRuns(host){
    var list=host.querySelectorAll('[data-tfx]');
    if(!list.length) return;
    var base=host._tfx||{},k=host._tfxK;
    if(!(k>0)){
      var l=host.closest&&host.closest('.annot-layer');
      k=pageScale(l);
    }
    [].forEach.call(list,function(el){
      var own=tfxParse(el.getAttribute('data-tfx')),up=el.parentNode;
      while(up&&up!==host&&!up._tfx) up=up.parentNode;
      var f={};
      [(up&&up!==host&&up._tfx)||base,own].forEach(function(o){
        Object.keys(o).forEach(function(q){f[q]=o[q];});});
      el._tfx=f;
      tfxCss(el,f,k,own);
    });
  }
  /* the same shadow and glow as a filter, for words that are SVG (in a
     shape) or are cut out of a gradient: '' for none */
  function tfxDrop(f,k){
    var sh=tfxShadowCss(f,k);
    return sh==='none'?'':sh.split(/,(?![^(]*\))/).map(function(s){
      var m=/^(\S+) (\S+) (\S+) (.*)$/.exec(s.trim());
      return 'drop-shadow('+m[1]+' '+m[2]+' '
        +(parseFloat(m[3])/2).toFixed(2)+'px '+m[4]+')';
    }).join(' ');
  }
  /* ---- set ---------------------------------------------------------------- */
  /* a text box, or a title slide's title or subtitle */
  function tfxCan(a){
    var s=pres.slides[cur];
    return !!a&&(a.k==='text'||!!(s&&(a===s.tprops||a===s.sprops)));
  }
  /* The words, kept. The panel's sliders and boxes take the focus, and the
     box being typed in closes, so the highlighted words are kept as the
     characters they are (fontRunKeep's offsets). While the box is still
     open (a preset pressed) a change is made to it as it stands, as a step
     of its own undo; once it has closed, the change goes to the stored
     paragraphs, and the box's undo is told of it when the box is opened
     again (tfxWordsPut). */
  var tfxKeep=null;        /* {idx, o:{s,e}, n: the page, was: its words} */
  function tfxLive(){
    if(tfxKeep&&tfxKeep.lb) return null;
    var el=tfxKeep?activeTextEditable():null;
    var it=el&&el.closest?el.closest('.an-item[data-idx]'):null;
    return it&&it.getAttribute('data-idx')===tfxKeep.idx?el:null;
  }
  /* the paragraphs' words, the characters s to e of them given `fn` (the
     effect as it is there -> as it should be). `base` is the box's own. */
  function tfxRunApply(a,n,o,k,fn){
    if(k==='tul') boxLineDown(a,'u');
    var ps=parasOf(a,n),pos=0,base=tfxOf(a);
    ps.forEach(function(p){
      var t=document.createElement('template');t.innerHTML=p.h||'';
      var len=t.content.textContent.length;
      var s=Math.max(0,o.s-pos),e=Math.min(len,o.e-pos);
      pos+=len;
      if(!(e>s)) return;
      tfxWrap(t.content,s,e,k,fn,base);
      p.h=t.innerHTML;
    });
    parasStore(a,n,ps);
  }
  function tfxAbove(node,root,base){
    var f={},chain=[];
    for(var u=node.parentNode;u&&u!==root;u=u.parentNode)
      if(u.nodeType===1&&u.hasAttribute('data-tfx')) chain.unshift(u);
    [base].concat(chain.map(function(u){
      return tfxParse(u.getAttribute('data-tfx'));})).forEach(function(q){
      Object.keys(q).forEach(function(x){f[x]=q[x];});});
    return f;
  }
  /* FLAT: each piece of text is in one span at most that says its effects,
     and says only what the box does not -- so whatever was done to a run,
     and to parts of it after, is as short as it can be said. */
  function tfxWrap(root,s,e,k,fn,base){
    var list=[];
    /* (a thing that is one piece in a logbook's line, such as a citation
       drawn as what it reads, is in the span whole: hohUnits) */
    hohUnits(root).forEach(function(u){
      list.push({t:u.n,one:!u.t,a:Math.max(s,u.s)-u.s,b:Math.min(e,u.e)-u.s,
        f:tfxAbove(u.n,root,{})});});
    var out=[];
    list.forEach(function(q){
      function put(t,on){
        var own={};
        Object.keys(q.f).forEach(function(x){own[x]=q.f[x];});
        if(on){
          var has=own[k]!==undefined?own[k]:base[k];
          var v=tfxClean(k,fn(has===undefined?0:has,own[k]));
          if(v!==null) own[k]=v;
        }
        out.push([t,own]);
      }
      if(!(q.b>q.a)){put(q.t,false);return;}
      if(q.one){put(q.t,true);return;}
      var t=q.t;
      var tail=q.b<t.nodeValue.length?t.splitText(q.b):null;
      var mid=q.a>0?t.splitText(q.a):t;
      if(mid!==t) put(t,false);
      put(mid,true);
      if(tail) put(tail,false);
    });
    [].slice.call(root.querySelectorAll('[data-tfx]')).forEach(function(sp){
      tfxSpanPut(sp,{});});
    out.forEach(function(q){
      var own=q[1];
      Object.keys(own).forEach(function(x){
        if(JSON.stringify(own[x])
           ===JSON.stringify(base[x]===undefined?0:base[x])) delete own[x];
      });
      var at=tfxAttr(own);
      if(!at) return;
      var sp=document.createElement('span');
      sp.setAttribute('data-tfx',at);
      q[0].parentNode.insertBefore(sp,q[0]);
      sp.appendChild(q[0]);
    });
    tfxJoin(root);
  }
  /* ---- A box's line, and words without it ----
     An underline or a strike of the whole box is drawn under every word in
     it, and none of them can be without. So before some of them are given
     another, or none, the box's goes to the words themselves and the box has
     it no longer. `key`: 'u', in its style and colour (tul), or 'strike'. */
  function boxLineOf(a,key){
    var st=key==='u'&&a&&a.tul?tfxClean('tul',a.tul):0;
    return st?{tul:st}:a&&!a.md&&a[key]?{}:null;
  }
  /* onto the words of one paragraph; `base`: what else the box wears */
  function boxLineOn(root,key,had,base){
    var n=(root.textContent||'').length,tag=key==='u'?'u':'s',w;
    if(!n) return;
    if(had.tul) tfxWrap(root,0,n,'tul',function(h,own){
      return own===undefined?had.tul:own;},base);
    else if(root.querySelector(WORD_MARK[key])) wordsTag(root,0,n,tag,true);
    else {
      /* (in the page first, or the undo of it has an empty one to put back) */
      w=root.insertBefore(document.createElement(tag),root.firstChild);
      while(w.nextSibling) w.appendChild(w.nextSibling);
    }
  }
  /* `el`: the box being typed in, at its page `n`; what it hands back is for
     the undo of that (edAlso). A box that is closed is written as it is
     stored. */
  function boxLineDown(a,key,el,n){
    var had=boxLineOf(a,key),was=a&&[a[key],a.tul],other=[],base,sel,r,ps;
    if(!had) return null;
    function put(u,tul){
      if(u===undefined) delete a[key]; else a[key]=u;
      if(key!=='u') return;
      if(tul) a.tul=tul; else delete a.tul;
    }
    function show(){
      var k=el._tfxK||pageScale(el.closest('.annot-layer'));
      el._tfx=tfxOf(a);
      tfxCss(el,el._tfx,k,{tul:0});
      if(el.parentElement) tfxDeco(el.parentElement,el,a);
      tfxRuns(el);
    }
    put(0);base=tfxOf(a);
    for(var i=0,m=Math.max(1,textPages(a).length);i<m;i++){
      if(el&&i===(n||0)) continue;
      var pg=textPage(a,i);
      ps=parasOf(a,i);
      ps.forEach(function(p){
        var t=document.createElement('template');t.innerHTML=p.h||'';
        boxLineOn(t.content,key,had,base);p.h=t.innerHTML;});
      parasStore(a,i,ps);
      other.push([i,pg,textPage(a,i)]);
    }
    if(!el) return null;
    sel=window.getSelection();
    r=sel&&sel.rangeCount?sel.getRangeAt(0):null;
    r=r&&el.contains(r.startContainer)&&el.contains(r.endContainer)
      ?runOffsets(el,r):null;
    ps=paraEls(el);
    (ps.length?ps:[el]).forEach(function(p){boxLineOn(p,key,had,base);});
    if(r) runRestore(el,r);
    show();
    return function(back){
      if(back) put(was[0],was[1]); else put(0);
      other.forEach(function(q){
        var p=q[back?1:2];textPageSet(a,q[0],p.t,p.h);});
      show();
    };
  }
  /* characters s to e in a tag of their own, or out of it */
  function wordsTag(root,s,e,tag,on){
    hohUnits(root).forEach(function(u){
      var a=Math.max(s,u.s)-u.s,b=Math.min(e,u.e)-u.s,t=u.n,n,up;
      if(!(b>a)) return;
      if(u.t){
        if(b<t.nodeValue.length) t.splitText(b);
        if(a>0) t=t.splitText(a);
      }
      for(n=t.parentNode;n&&n!==root&&n.nodeType===1;n=up){
        up=n.parentNode;
        if(n.tagName!==tag.toUpperCase()) continue;
        if(on) return;
        /* (the words beside these keep it) */
        [].slice.call(n.childNodes).forEach(function(k){
          if(!k.contains(t)&&k.textContent){
            var w=document.createElement(tag);
            n.insertBefore(w,k);w.appendChild(k);}
        });
        while(n.firstChild) up.insertBefore(n.firstChild,n);
        up.removeChild(n);
      }
      if(!on) return;
      n=document.createElement(tag);
      t.parentNode.insertBefore(n,t);n.appendChild(t);
    });
  }
  /* (a span's style is drawn, never kept: one with nothing else to say is
     just its words) */
  function tfxSpanPut(sp,own){
    var at=tfxAttr(own);
    if(at){sp.setAttribute('data-tfx',at);return;}
    sp.removeAttribute('data-tfx');
    ['letterSpacing','webkitTextStrokeWidth','webkitTextStrokeColor',
      'textShadow','filter','backgroundImage','backgroundClip',
      'webkitBackgroundClip','webkitTextFillColor','textDecorationLine',
      'textDecorationStyle','textDecorationThickness','textDecorationColor',
      'fontVariantCaps','textTransform'].forEach(function(p){sp.style[p]='';});
    sp._tfx=null;
    if(!sp.getAttribute('style')) sp.removeAttribute('style');
    if(sp.attributes.length) return;
    while(sp.firstChild) sp.parentNode.insertBefore(sp.firstChild,sp);
    sp.parentNode.removeChild(sp);
  }
  /* two spans side by side that say the same are one */
  function tfxJoin(root){
    [].slice.call(root.querySelectorAll('span[data-tfx]')).forEach(function(sp){
      var nx=sp.nextSibling;
      while(nx&&nx.nodeType===1&&nx.tagName==='SPAN'
            &&nx.attributes.length===sp.attributes.length
            &&sp.attributes.length===1
            &&nx.getAttribute('data-tfx')===sp.getAttribute('data-tfx')){
        while(nx.firstChild) sp.appendChild(nx.firstChild);
        nx.remove();
        nx=sp.nextSibling;
      }
      sp.normalize();
    });
    if(root.normalize) root.normalize();
  }
  /* a whole box given an effect: its words give up theirs of that kind */
  function tfxStrip(a,k){
    if(!a||a.k!=='text') return;
    textPages(a).forEach(function(pg,n){
      if(!pg.h||pg.h.indexOf('data-tfx')<0) return;
      var ps=parasOf(a,n),hit=false;
      ps.forEach(function(p){
        if((p.h||'').indexOf('data-tfx')<0) return;
        var t=document.createElement('template');t.innerHTML=p.h;
        [].slice.call(t.content.querySelectorAll('[data-tfx]'))
          .forEach(function(sp){
            var own=tfxParse(sp.getAttribute('data-tfx'));
            if(!k) own={}; else if(own[k]===undefined) return; else delete own[k];
            hit=true;tfxSpanPut(sp,own);
          });
        tfxJoin(t.content);
        p.h=t.innerHTML;
      });
      if(hit) parasStore(a,n,ps);
    });
  }
  /* ---- A logbook's running text ----
     Its words are nobody's box: they have effects of their own or none. The
     column stays open while the panel is up, because the slider and the
     numbers take the focus and a column that is left is drawn again from
     what it holds, with every citation and formula in it as what it reads
     and not as typed, so words kept as characters would be other words.
     Every change is a step of the words' own undo (one for a drag of a
     slider). */
  function tfxLbKeep(el){
    var s=window.getSelection(),runs=[],r;
    if(!s||!s.rangeCount||!el.contains(s.getRangeAt(0).startContainer)
       ||!el.contains(s.getRangeAt(0).endContainer)) return null;
    /* some of a table's columns, over several rows: each row's cells */
    var K=typeof lbTblPick==='function'?lbTblPick():null;
    if(K&&!K.one&&K.r0!==K.r1&&!(K.c0===0&&K.c1===K.G.n-1)){
      for(r=K.r0;r<=K.r1;r++){
        var row=K.G.cells[r].filter(function(c,i){
          return i>=K.c0&&i<=K.c1&&!c.hasAttribute('data-cv');});
        if(!row.length) continue;
        var rg=document.createRange(),z=row[row.length-1];
        rg.setStart(row[0],0);rg.setEnd(z,z.childNodes.length);
        runs.push(runOffsets(el,rg));
      }
    } else if(!s.isCollapsed) runs.push(runOffsets(el,s.getRangeAt(0)));
    else {
      /* the caret in a word is that word, as Word's is */
      var c0=s.getRangeAt(0),p=paraAt(el,c0.startContainer,c0.startOffset),
        n=c0.startContainer.nodeType===1?c0.startContainer
          :c0.startContainer.parentNode,
        box=(n&&n.closest&&n.closest('span[data-td]'))||p;
      if(!box) return null;
      var pre=document.createRange();pre.selectNodeContents(box);
      pre.setEnd(c0.startContainer,c0.startOffset);
      var at=pre.toString().length,t=box.textContent||'',a=at,b=at;
      while(a>0&&/\S/.test(t.charAt(a-1))) a--;
      while(b<t.length&&/\S/.test(t.charAt(b))) b++;
      if(b<=a) return null;
      var bx=document.createRange();bx.selectNodeContents(box);
      var o0=runOffsets(el,bx).s;
      runs.push({s:o0+a,e:o0+b});
      runRestore(el,runs[0]);
    }
    runs=runs.filter(function(o){return o.e>o.s;});
    return runs.length?{lb:el,runs:runs,
      o:{s:runs[0].s,e:runs[runs.length-1].e}}:null;
  }
  function tfxLbSet(k,fn,commit){
    var K=tfxKeep,el=K.lb;
    if(!el.isConnected) return;
    if(!el.isContentEditable&&el._beginEdit) el._beginEdit();
    if(!K.step) histSettle();
    edOp(el,function(){
      K.runs.forEach(function(o){tfxWrap(el,o.s,o.e,k,fn,{});});
      tfxRuns(el);
    });
    /* a slider dragged is one step */
    var j=el.__jvJ,st=j&&j.st,b=st&&st[st.length-1];
    if(K.step&&K.stepK===k&&b&&st[st.length-2]===K.step&&b!==K.step){
      K.step.recs.push.apply(K.step.recs,b.recs);
      st.pop();
    } else {K.step=b||null;K.stepK=k;}
    if(commit) K.step=null;
    if(el.__jvFlush) el.__jvFlush();
    if(document.activeElement===el) runRestore(el,K.o);
    lbSettleSoon(commit?0:120);
    if(!commit) return;
    markDirty();
    fxSyncAll();
  }
  /* the panel gone: the words highlighted again, or the column left as it
     would have been */
  function tfxLbDone(K,menu,btn){
    var el=K.lb,ae=document.activeElement;
    el.__tfxHold=0;
    if(!el.isConnected||ae===el) return;
    if(!ae||ae===document.body||ae===btn||menu.contains(ae)
       ||(stage&&ae===stage)){
      el.focus({preventScroll:true});runRestore(el,K.o);return;}
    el.focus({preventScroll:true});el.blur();
    if(ae.focus) ae.focus({preventScroll:true});
  }
  /* one effect of every selected box, or of the words kept */
  function tfxMut(k,fn){
    return function(a){
      if(tfxKeep&&tfxKeep.lb) return;
      if(!tfxCan(a)) return;
      if(tfxKeep){
        if(!tfxKeep.was) tfxKeep.was=textPage(a,tfxKeep.n);
        tfxRunApply(a,tfxKeep.n,tfxKeep.o,k,fn);
        return;
      }
      tfxBoxPut(a,k,fn);
    };
  }
  /* one effect of a whole box: fn(as it is) is as it should be */
  function tfxBoxPut(a,k,fn){
    var has=tfxClean(k,a[k]===undefined?0:a[k]);
    var v=tfxClean(k,fn(has||0));
    if(v===null) return;
    if(v) a[k]=v; else delete a[k];
    tfxStrip(a,k);
  }
  function tfxSet(k,fn,commit){
    if(tfxKeep&&tfxKeep.lb){tfxLbSet(k,fn,commit);return;}
    var el=tfxLive();
    if(el&&commit){
      /* (the words highlighted now: the keys may have moved on) */
      var kn=fontRunKeep();
      if(kn&&kn.idx===tfxKeep.idx) tfxKeep.o=kn.o;
      tfxSetLive(el,tfxKeep.o,[k],fn);
      return;
    }
    fmtApply(tfxMut(k,fn),!commit);
    var ae=document.activeElement,m=$('#fmt-tfx-menu');
    /* a slider or a number being used keeps the focus it has */
    if(commit&&tfxKeep&&!(ae&&m&&m.contains(ae)&&ae.tagName==='INPUT'))
      tfxWordsPut(tfxKeep);
  }
  /* the words of the box being typed in: nothing is drawn again, so the
     caret, the highlight and the box's undo are what they were */
  function tfxSetLive(el,o,keys,fn){
    var a=annotByIdx(pres.slides[cur],selAnnot),down=null;
    histSettle();
    edOp(el,function(){
      if(keys.indexOf('tul')>=0)
        down=boxLineDown(a,'u',el,Math.max(0,textAt(pres.slides[cur],a)));
      var base=tfxOf(a);
      keys.forEach(function(k){tfxWrap(el,o.s,o.e,k,fn,base);});
      tfxRuns(el);
    });
    if(down) edAlso(el,down);
    runRestore(el,o);
    if(el.__jvFlush) el.__jvFlush();
    markDirty();
    if(typeof showFmt==='function') showFmt();
  }
  /* the box opened again with its words highlighted, and what was done to
     them meanwhile a step of its undo */
  function tfxWordsPut(k){
    if(!fontRunPut(k)||!k.was) return;
    var el=activeTextEditable(),i=+k.idx,n=k.n,was=k.was;
    var now=textPage(annotByIdx(pres.slides[cur],i),n);
    k.was=null;
    if(!el||(now.t===was.t&&now.h===was.h)) return;
    edSwitch(el,function(back){
      var a=annotByIdx(pres.slides[cur],i),q=back?was:now; if(!a) return;
      if(el.blur) el.blur();
      textPageSet(a,n,q.t,q.h);
      markDirty(true);histTyped(back?-1:1);
      var l=stage.querySelector('.annot-layer');
      if(l){renderAnnots(l,pres.slides[cur]);selectAnnot(l,selAnnot);}
      fontRunPut(k);
    });
  }
  /* the words `o` of an open box given these effects and no others */
  function tfxAs(el,o,f){
    var base=el.classList.contains('lb-tx')?{}:tfxOf(txBoxOf(el));
    edOp(el,function(){
      TFX_KEYS.forEach(function(q){
        tfxWrap(el,o.s,o.e,q,function(){return f[q]||0;},base);});
      tfxRuns(el);
    });
    runRestore(el,o);
    if(el.classList.contains('lb-tx')&&el.__jvFlush) el.__jvFlush();
  }
  /* Clear formatting (Ctrl+Space) of the highlighted words: what the box
     wears is what is left */
  function tfxClearRun(el){
    var k=fontRunKeep();
    if(k&&el.querySelector('[data-tfx]'))
      tfxAs(el,k.o,tfxOf(annotByIdx(pres.slides[cur],selAnnot)));
  }
  /* the highlighted words given a plain colour: no gradient on them */
  function tfxPlain(el,run){
    var base=tfxOf(annotByIdx(pres.slides[cur],selAnnot));
    if(el.classList.contains('lb-tx')) base={};
    if(!base.tgr&&!el.querySelector('[data-tfx*=\'"tgr"\']')) return run();
    edOneStep(el,function(){
      run();
      var k=fontRunKeep(); if(!k) return;
      edOp(el,function(){
        tfxWrap(el,k.o.s,k.o.e,'tgr',function(){return 0;},base);
        tfxRuns(el);});
      runRestore(el,k.o);
    });
  }
  /* ---- read --------------------------------------------------------------- */
  function tfxFirst(){
    var s=pres.slides[cur]; if(!s) return null;
    if(selAnnot==='t'||selAnnot==='s') return titleProps(s,selAnnot);
    var ix=selIdxs().filter(function(i){
      return tfxCan((s.annots||[])[i]);});
    return ix.length?s.annots[ix[0]]:null;
  }
  /* an effect as it is now: the words', at their start, or the box's */
  function tfxNow(k){
    var a=tfxFirst(); if(!a) return 0;
    var f=tfxOf(a);
    if(tfxKeep&&tfxKeep.lb){
      f={};
      hohUnits(tfxKeep.lb).some(function(u){
        if(u.e<=tfxKeep.o.s) return false;
        f=tfxAbove(u.n,tfxKeep.lb,{});
        return true;
      });
      return f[k]||0;
    }
    if(tfxKeep){
      var pos=0,hit=null;
      parasOf(a,tfxKeep.n).some(function(p){
        var t=document.createElement('template');t.innerHTML=p.h||'';
        var w=document.createTreeWalker(t.content,NodeFilter.SHOW_TEXT,null),n;
        while((n=w.nextNode())){
          if(tfxKeep.o.s<pos+n.nodeValue.length){
            hit=tfxAbove(n,t.content,f);return true;}
          pos+=n.nodeValue.length;
        }
        return false;
      });
      if(hit) f=hit;
    }
    return f[k]||0;
  }
  /* the colour the box's own has, for words given one of theirs */
  function tfxCol(k){
    var f=tfxOf(tfxFirst());
    return (f[k]&&f[k].c)||'@accent';
  }
  /* points: of the words' size, and of the page's 720ths */
  function tfxSizePt(){
    /* (a logbook's words at their own size, a heading's a heading's) */
    if(tfxKeep&&tfxKeep.lb){
      var pt=selRunPtOf(tfxKeep.lb,tfxKeep.o.s);
      if(pt>0) return pt;
    }
    var a=tfxFirst();
    return sizePt((a&&a.size)||2.6)||18;
  }
  function tfxPagePt(){return pagePt(pageOf(pres.slides[cur]))/SW_REF_H;}
  /* the size, in points, of the words at a place in a logbook's column */
  function selRunPtOf(el,at){
    var pos=0,w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT,null),n;
    while((n=w.nextNode())){
      pos+=n.nodeValue.length;
      if(at<pos){
        var px=parseFloat(getComputedStyle(n.parentNode).fontSize),
          b=el.closest('.lb-body'),H=b&&b._lb&&b._lb.H;
        return px>0&&H>0?px/H*pagePt(pageOf(pres.slides[cur])):0;
      }
    }
    return 0;
  }
  /* ---- the panel ---------------------------------------------------------- */
  var tfxTab='sp';
  function tfxPanelBuild(menu){
    menu.innerHTML='';
    var who=document.createElement('div');
    who.className='tfx-who';menu.appendChild(who);
    var tabs=document.createElement('div');
    tabs.className='tfx-tabs';tabs.setAttribute('role','tablist');
    menu.appendChild(tabs);
    function sec(id,k,word,icon){
      var t=document.createElement('button');
      t.type='button';t.className='dbtn tfx-tab';t.id='tfx-tab-'+id;
      t.setAttribute('role','tab');t.dataset.k=k;
      t.innerHTML=icon+' <span>'+esc(word)+'</span>';
      if(id==='sp') t.title='Character spacing';
      t.addEventListener('click',function(e){
        e.stopPropagation();
        tfxTab=id;tfxPanelSync();
      });
      tabs.appendChild(t);
      var d=document.createElement('div');d.className='tfx-sec';
      d.id='tfx-sec-'+id;
      d.setAttribute('role','tabpanel');
      menu.appendChild(d);
      return d;
    }
    /* a row of presets: [id, words, what each is drawn with] */
    function presets(host,id,list,draw,pick){
      var r=document.createElement('div');
      r.className='tfx-pre';r.setAttribute('role','group');
      list.forEach(function(p){
        var b=document.createElement('button');
        b.type='button';b.className='dbtn tfx-opt';
        b.id='tfx-'+id+'-'+p[0];
        b.dataset.v=p[0];
        var sm=document.createElement('span');
        sm.className='tfx-sam';sm.textContent='Aa';
        sm.setAttribute('aria-hidden','true');
        tfxCss(sm,tfxOf(draw(p)),0.55);
        b.appendChild(sm);
        var lb=document.createElement('span');lb.textContent=p[1];
        b.appendChild(lb);
        b.addEventListener('click',function(e){
          e.stopPropagation();
          if(typeof fxSettle==='function') fxSettle();
          pick(p);
        });
        r.appendChild(b);
      });
      host.appendChild(r);
      return r;
    }
    function colour(host,id,label,get,set){
      var cr=document.createElement('div');cr.className='fx-row';
      var cl=document.createElement('span');
      cl.className='fx-lab';cl.textContent='Colour';cr.appendChild(cl);
      var btn=document.createElement('button');
      btn.type='button';btn.className='dbtn shd-col';btn.id=id;
      btn.setAttribute('aria-haspopup','true');
      btn.setAttribute('aria-expanded','false');
      btn.title=label;
      var sw=document.createElement('span');
      sw.className='shd-colsw';sw.setAttribute('aria-hidden','true');
      var nm=document.createElement('span');nm.className='shd-colname';
      btn.appendChild(sw);btn.appendChild(nm);
      btn.addEventListener('click',function(e){
        e.stopPropagation();
        if(cpEl&&!cpEl.hidden&&cpTarget==='for'&&cpFor&&cpFor.anchor===btn){
          overlayHide(cpEl);return;}
        var lb=tfxKeep&&tfxKeep.lb;
        cpOpenFor(btn,{head:label,cur:get,fallback:'#000000',
          tokens:true,opaque:true,
          mut:function(c){var q=set(c);return tfxMut(q[0],q[1]);},
          /* a logbook's words, which no object's look is */
          put:lb?function(c){var q=set(c);tfxSet(q[0],q[1],true);}:null,
          pv:lb?function(){}:null});
      });
      cr.appendChild(btn);host.appendChild(cr);
      fxOnSync(btn,function(){
        var c=get()||'#000000',k=tokRef(c);
        sw.style.background=tokVal(c);
        nm.textContent=k?(TOKEN_LABELS[k]||k)
          :(/^#0{3}(0{3})?$/.test(c)?'Black':c);
      });
    }
    fxKeyGuard(menu);
    /* character spacing */
    var s1=sec('sp','chs','Spacing',bic('charspace'));
    presets(s1,'sp',TFX_SPACE,function(p){return {chs:p[2]};},function(p){
      tfxSet('chs',function(){return p[2];},true);});
    fxRange(s1,{id:'tfx-chs',label:'Spacing',aria:'Character spacing',
      min:-0.3,max:1,step:0.01,unit:'pt',words:'points',digits:2,
      tip:'Below 0 is tighter',
      show:function(v){return v*tfxSizePt();},
      read:function(n){return n/tfxSizePt();},
      get:function(){return +tfxNow('chs')||0;},
      put:function(v,commit){tfxSet('chs',function(){
        return Math.abs(v)<0.0005?0:v;},commit);}});
    /* outline */
    var s2=sec('ol','tol','Outline',bic('weight'));
    function olOf(h,w){
      return w>0?{w:w,c:(h&&h.c)||tfxCol('tol')}:0;}
    presets(s2,'ol',TFX_LINE,function(p){
      return p[2]?{tol:{w:p[2]*1.4,c:'@accent'}}:{};},function(p){
      tfxSet('tol',function(h){return olOf(h,tfxPreN('tol',p[2]));},true);});
    colour(s2,'tfx-ol-col','Outline colour',function(){
      return tfxNow('tol').c||tfxCol('tol');},function(c){
      return ['tol',function(h){
        return {w:(h&&h.w)||tfxPreN('tol',TFX_LINE[2][2]),c:c};}];});
    fxRange(s2,{id:'tfx-ol-w',label:'Weight',aria:'Outline weight',
      min:0,max:12,step:0.25,unit:'pt',words:'points',digits:2,
      tip:'How thick the outline is',
      show:function(v){return v*tfxPagePt();},
      read:function(n){return n/tfxPagePt();},
      get:function(){return +(tfxNow('tol').w)||0;},
      put:function(v,commit){tfxSet('tol',function(h){
        return olOf(h,v);},commit);}});
    /* shadow */
    var s3=sec('sh','tsh','Shadow',bic('shadow'));
    function shOf(h){
      return h||tfxPreSh({ang:90,d:2,b:4,a:0.5});}
    function shPut(q){
      return function(v,commit){
        tfxSet('tsh',function(h){
          var o=deep(shOf(h));o[q]=v;return o;},commit);};
    }
    presets(s3,'sh',TFX_SHADE,function(p){
      return p[2]?{tsh:p[2]}:{};},function(p){
      tfxSet('tsh',function(h){
        if(!p[2]) return 0;
        var o=tfxPreSh(p[2]);
        if(h&&h.c) o.c=h.c;              /* a colour of its own is kept */
        return o;},true);});
    colour(s3,'tfx-sh-col','Shadow colour',function(){
      return tfxNow('tsh').c||'#000000';},function(c){
      return ['tsh',function(h){
        var o=deep(shOf(h));o.c=c;return o;}];});
    fxRange(s3,{id:'tfx-sh-op',label:'Opacity',aria:'Text shadow opacity',
      min:0,max:100,step:1,unit:'%',words:'percent',
      tip:'How solid the shadow is',
      get:function(){return Math.round(shOf(tfxNow('tsh')).a*100);},
      put:function(v,commit){shPut('a')(v/100,commit);}});
    [['b','Blur','blur',40],['d','Distance','distance',40]].forEach(function(q){
      fxRange(s3,{id:'tfx-sh-'+q[0],label:q[1],aria:'Text shadow '+q[2],
        min:0,max:q[3],step:0.5,unit:'pt',words:'points',digits:2,
        tip:q[0]==='b'?'How soft the shadow’s edge is, in points on this '
          +'page':'How far the shadow falls from the words, in points on '
          +'this page',
        show:function(v){return v*tfxPagePt();},
        read:function(n){return n/tfxPagePt();},
        get:function(){return shOf(tfxNow('tsh'))[q[0]];},
        put:shPut(q[0])});
    });
    fxRange(s3,{id:'tfx-sh-ang',label:'Angle',aria:'Text shadow angle',
      min:0,max:359,step:1,unit:'°',words:'degrees',
      tip:'Which way the shadow falls',
      get:function(){return shOf(tfxNow('tsh')).ang;},
      put:shPut('ang')});
    /* glow */
    var s4=sec('gl','tgl','Glow',bic('textfx'));
    function glOf(h,b){
      return b>0?{b:b,a:(h&&h.a!=null)?h.a:0.6,
        c:(h&&h.c)||tfxCol('tgl')}:0;}
    presets(s4,'gl',TFX_GLOW,function(p){
      return p[2]?{tgl:{b:p[2]*0.8,a:0.6,c:'@accent'}}:{};},function(p){
      tfxSet('tgl',function(h){return glOf(h,tfxPreN('tgl',p[2]));},true);});
    colour(s4,'tfx-gl-col','Glow colour',function(){
      return tfxNow('tgl').c||tfxCol('tgl');},function(c){
      return ['tgl',function(h){
        var o=glOf(h,(h&&h.b)||tfxPreN('tgl',TFX_GLOW[2][2]));o.c=c;return o;}];});
    fxRange(s4,{id:'tfx-gl-b',label:'Size',aria:'Glow size',
      min:0,max:60,step:0.5,unit:'pt',words:'points',digits:2,
      tip:'How big the glow is',
      show:function(v){return v*tfxPagePt();},
      read:function(n){return n/tfxPagePt();},
      get:function(){return +(tfxNow('tgl').b)||0;},
      put:function(v,commit){tfxSet('tgl',function(h){
        return glOf(h,v);},commit);}});
    fxRange(s4,{id:'tfx-gl-op',label:'Opacity',aria:'Glow opacity',
      min:0,max:100,step:1,unit:'%',words:'percent',
      tip:'How solid the glow is',
      get:function(){
        var g=tfxNow('tgl');return Math.round((g?g.a:0.6)*100);},
      put:function(v,commit){tfxSet('tgl',function(h){
        var o=glOf(h,(h&&h.b)||tfxPreN('tgl',TFX_GLOW[2][2]));o.a=v/100;return o;},commit);}});
    fxOnSync(who,tfxPanelSync);
  }
  /* which preset is on, and what a change is of */
  function tfxPanelSync(){
    var menu=$('#fmt-tfx-menu'); if(!menu||menu.hidden) return;
    var who=menu.querySelector('.tfx-who'),a=tfxFirst();
    if(who){
      var ws=tfxKeep?tfxWords(a):'',n=selIdxs().filter(function(i){
        return tfxCan((pres.slides[cur].annots||[])[i]);}).length;
      who.textContent=ws?'On the highlighted words: “'+ws+'”'
        :n>1?'On the words of '+n+' text boxes':'On all the words in the box';
    }
    $$('.tfx-tab',menu).forEach(function(t){
      var id=t.id.slice(8),now=id===tfxTab;
      t.setAttribute('aria-selected',now.toString());
      t.classList.toggle('has',!!tfxNow(t.dataset.k));
      var d=$('#tfx-sec-'+id);
      if(d) d.hidden=!now;
    });
    function on(id,v){
      $$('#fmt-tfx-menu [id^="tfx-'+id+'-"].tfx-opt').forEach(function(b){
        b.setAttribute('aria-pressed',(b.dataset.v===v).toString());});
    }
    function near(x,y){return Math.abs(x-y)<0.02;}
    function pick(list,fit){
      var hit='';
      list.forEach(function(p){if(!hit&&fit(p)) hit=p[0];});
      return hit;
    }
    var chs=+tfxNow('chs')||0,ol=tfxNow('tol'),sh=tfxNow('tsh'),gl=tfxNow('tgl');
    on('sp',pick(TFX_SPACE,function(p){return Math.abs(p[2]-chs)<0.002;}));
    on('ol',pick(TFX_LINE,function(p){
      return near(tfxPreN('tol',p[2]),ol?ol.w:0);}));
    on('sh',pick(TFX_SHADE,function(p){
      var ps=tfxPreSh(p[2]);
      return ps?!!sh&&['ang','d','b','a'].every(function(q){
        return near(ps[q],sh[q]);}):!sh;}));
    on('gl',pick(TFX_GLOW,function(p){
      return near(tfxPreN('tgl',p[2]),gl?gl.b:0);}));
  }
  /* the kept words, as the panel names them */
  function tfxWords(a){
    if(!tfxKeep||!a) return '';
    if(tfxKeep.lb){
      var lw=(tfxKeep.lb.textContent||'').slice(tfxKeep.o.s,tfxKeep.o.e)
        .replace(/\s+/g,' ').trim();
      return lw.length>28?lw.slice(0,27)+'…':lw;
    }
    var t=document.createElement('template');
    t.innerHTML=parasOf(a,tfxKeep.n).map(function(p){return p.h||'';}).join('');
    var w=t.content.textContent.slice(tfxKeep.o.s,tfxKeep.o.e)
      .replace(/\s+/g,' ').trim();
    return w.length>28?w.slice(0,27)+'…':w;
  }
  function tfxOpen(btn,menu){
    /* the words being typed are the box's before any of them changes */
    tfxKeep=null;
    var k=fontRunKeep(),el=activeTextEditable();
    /* a logbook's own button has the panel under it */
    if(menu.parentNode!==btn.parentNode) btn.parentNode.appendChild(menu);
    if(el&&el.classList.contains('lb-tx')){
      tfxKeep=tfxLbKeep(el);
      if(!tfxKeep){toast('Highlight words or click in a word first');return;}
      el.__tfxHold=1;
    } else if(isLogbook()&&!tfxFirst()){
      toast('Highlight words or click in a word first');return;
    }
    var s=pres.slides[cur],a=annotByIdx(s,selAnnot);
    if(!tfxKeep&&k&&el&&a&&a.k==='text'&&String(selAnnot)===k.idx){
      var n=textAt(s,a); if(!(n>0)) n=0;
      paraCommit(a,n,el);
      k.n=n;tfxKeep=k;
    }
    if(!menu.querySelector('.tfx-sec')) tfxPanelBuild(menu);
    overlayShow(btn,menu);
    fxSyncAll();
    floatMenu(btn,menu);
  }
  function tfxBoot(){
    var btn=$('#fmt-tfx'),menu=$('#fmt-tfx-menu');
    if(!btn||!menu) return;
    [btn,$('#lb-tfx')].forEach(function(b){
      if(!b) return;
      if(b!==btn) b.addEventListener('mousedown',function(e){
        e.preventDefault();});
      b.addEventListener('click',function(e){
        e.stopPropagation();
        if(!menu.hidden){overlayHide(menu);return;}
        tfxOpen(b,menu);
      });
    });
    /* closed, whoever closed it: the words are highlighted again when the
       box is still the one selected and nothing else has been clicked */
    new MutationObserver(function(){
      if(!menu.hidden||!tfxKeep) return;
      var k=tfxKeep,ae=document.activeElement;
      if(k.lb){tfxKeep=null;tfxLbDone(k,menu,$('#lb-tfx'));return;}
      if(String(selAnnot)===k.idx&&(!ae||ae===document.body||ae===btn
        ||menu.contains(ae)||(stage&&ae===stage))) tfxWordsPut(k);
      tfxKeep=null;
    }).observe(menu,{attributes:true,attributeFilter:['hidden']});
  }
