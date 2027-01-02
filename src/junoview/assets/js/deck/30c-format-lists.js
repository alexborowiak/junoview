/* 30c-format-lists.js: the Format panel's dot points. Part of the deck
   editor's single IIFE (see 00-page.js); it does not parse on its own. */
  /* ---- The Format panel: dot points ----
     Everything a list can be told, for all its points, one level of them,
     or the ones highlighted (fmlWhich). A point's look is kept on its own
     paragraph (PARA_LOOK, 20), so a list has no settings to keep in step.
     A row reads and writes what fmpCtx() is now, never what it was when
     the row was made. */
  var fmlScope='all',fmlFor='';  /* 'all', a level or 'sel'; picked for
                                    the highlight fmlFor names */
  /* marks beside the gallery's six kinds: a point keeps one as a symbol
     of its own (lm) */
  var FML_MARKS=('\u25cf\u25cb\u25c9\u25a0\u25a1\u25c6\u25c7\u25b6\u25b7\u27a4'
    +'\u279c\u2192\u00bb\u203a\u2714\u2717\u2610\u2611\u2605\u2606\u2726'
    +'\u2731\u2665\u261e\u2691\u2014').split('');
  /* the words round a number: what is kept (lf), and '' for the plain 1. */
  var FML_PATS=['','#)','(#)','#:','#','Step #'];
  /* Ready-made looks. `by` is the look of each level, the last of them for
     the deeper ones; `list` is the kind it is drawn from. */
  var FML_DOTS=[
    {id:'plain',name:'Plain',by:[{list:'bullet'}]},
    {id:'accent',name:'Accent',by:[{list:'bullet',lc:'@accent',ls:1.3}]},
    {id:'tick',name:'Ticks',by:[{list:'bullet',lm:'\u2714',lc:'@accent',lg:0.5,
      li:1.3},{list:'dash',lc:'@accent',li:2.8,lg:0.4}]},
    {id:'arrow',name:'Arrows',by:[{list:'bullet',lm:'\u279c',lc:'@accent',
      lg:0.5,li:1.3},{list:'bullet',lm:'\u203a',lc:'@accent',li:2.6,lg:0.45}]},
    {id:'block',name:'Blocks',by:[{list:'bullet',lm:'\u25a0',lc:'@accent',
      ls:0.7,lg:0.6,li:0.8},{list:'bullet',lm:'\u25a1',lc:'@accent',ls:0.7,
      lg:0.6,li:2.2}]},
    {id:'dash',name:'Dashes',by:[{list:'dash'}]},
    {id:'airy',name:'Roomy',by:[{list:'bullet',lc:'@accent',lg:0.8,lt:0.9,
      li:0.5},{list:'bullet',lc:'@accent',lg:0.7,lt:0.35,li:2.3}]},
    {id:'steps',name:'Fading',by:[{list:'bullet',lt:0.6},
      {list:'bullet',wz:0.85,wc:'@quiet'},{list:'bullet',wz:0.75,wc:'@quiet'}]}];
  var FML_NUMS=[
    {id:'n-plain',name:'Plain',by:[{list:'number'}]},
    {id:'n-paren',name:'Brackets',by:[{list:'number',lf:'(#)',li:1.7,lg:0.4}]},
    {id:'n-accent',name:'Accent',by:[{list:'number',lc:'@accent',ls:1.15}]},
    {id:'n-big',name:'Big',by:[{list:'number',lf:'#',lc:'@accent',ls:2,li:1.4,
      lg:0.6,lt:0.5},{list:'number',lc:'@accent'}]},
    {id:'n-step',name:'Steps',by:[{list:'number',lf:'Step #',lc:'@accent',
      li:3.1,lg:0.6},{list:'number',lc:'@accent',li:4.9,lg:0.4}]},
    {id:'n-roman',name:'Roman',by:[{list:'roman-upper'},{list:'alpha'}]}];
  /* ---- What it is about ---- */
  /* the paragraphs to read, {ps, at: the first one's index}, or null. In a
     logbook only the list the caret is in: its words are one long box. */
  function fmlRead(c){
    return c.fml===undefined?c.fml=fmlReadNow(c):c.fml;
  }
  function fmlReadNow(c){
    var a=c.a;
    if(!a||a.k!=='text'||a.md||isMaths(a)) return null;
    if(!c.lb) return a.flow?null
      :{at:0,ps:c.el?paraEls(c.el).map(paraAttrs):parasOf(a,c.n)};
    var els=paraEls(c.el),i=c.set[0],j=c.set[c.set.length-1];
    function on(k){return els[k]&&els[k].hasAttribute('data-list');}
    /* (a row of a table is no point: its cells have the ribbon's) */
    if(i==null||!els[i]||els[i].hasAttribute('data-tbl')) return null;
    while(on(i)&&on(i-1)) i--;
    while(on(j)&&on(j+1)) j++;
    return {at:i,ps:els.slice(i,j+1).map(paraAttrs)};
  }
  /* Whether that is a list, whose points come first in the panel: as it was
     when it was selected, or as the ribbon or a key has made it since. What
     the panel itself makes a list of, or no list, leaves the order as it is,
     or its rows would go from under the pointer. */
  var fmlLed={};
  function fmlLeads(c){
    var r=fmlRead(c),p=$('#fmtpane'),of=[cur,c.i,c.lb?c.set:''].join('|'),
      has=!!r&&r.ps.some(function(q){return q.list;});
    if(fmlLed.of!==of||(fmlLed.has!==has
       &&!p.matches(':hover')&&!p.contains(document.activeElement)))
      fmlLed.on=has;
    fmlLed.of=of;fmlLed.has=has;
    return fmlLed.on;
  }
  function fmlLevels(r){
    var l=[];
    r.ps.forEach(function(p){
      if(p.list&&l.indexOf(p.lvl||0)<0) l.push(p.lvl||0);});
    return l.sort(function(x,y){return x-y;});
  }
  /* the points the caret or the highlight is in, when that is not all */
  function fmlSel(c,r){
    var all=r.ps.filter(function(p){return p.list;}).length,
      on=(c.set||[]).filter(function(i){
        var p=r.ps[i-r.at];return p&&p.list;});
    return on.length&&on.length<all?on:[];
  }
  /* Which points a change is for. Several highlighted are the ones meant
     until another choice is made; a caret alone is not a choice. */
  function fmlWhich(c,r){
    var sel=fmlSel(c,r),hi=sel.length>1&&c.o?sel.join():'';
    if(hi&&hi!==fmlFor) return 'sel';
    if(fmlScope==='sel') return sel.length?'sel':'all';
    return fmlScope==='all'||fmlLevels(r).indexOf(fmlScope)<0?'all':fmlScope;
  }
  function fmlPick(c,r){
    var w=fmlWhich(c,r);
    return function(p,i,n){
      if(!p.list||(c.lb&&(i<r.at||i>=r.at+r.ps.length))) return false;
      return w==='all'||(w==='sel'?n===c.n&&c.set.indexOf(i)>=0
        :(p.lvl||0)===w);
    };
  }
  /* the first of them, which the rows show: {p, i} */
  function fmlShown(c,r){
    var on=r&&fmlPick(c,r),k=-1;
    if(r) r.ps.some(function(p,i){
      if(!on(p,i+r.at,c.n)) return false;
      k=i;return true;});
    return k<0?null:{p:r.ps[k],i:k+r.at};
  }
  function fmlNow(){
    var c=fmpCtx(),r=fmlRead(c);
    return {c:c,r:r,s:fmlShown(c,r)};
  }
  function fmlHas(k,d){
    var s=fmlNow().s,v=s&&s.p[k];
    return v==null||v===''?d:v;
  }
  function fmlSet(fn,commit){
    var w=fmlNow();
    if(w.r) fmpParas(w.c,fmlPick(w.c,w.r),fn,commit);
  }
  /* ---- As it is drawn ----
     A distance nothing says comes from the page, a theme's or a
     PowerPoint file's too, so a slider starts where the point is. In em of
     the box's type: li and lg (PARA_LOOK), lt, and lh, its lines'. */
  function fmlDrawn(w){
    var e=w.s&&fmpTx(w.c),d={li:1.45,lg:PARA_GAP,lt:0.18,lh:1};
    e=e&&paraEls(e)[w.s.i];
    if(!e||!e.getClientRects().length) return d;
    var cs=getComputedStyle(e),fs=parseFloat(cs.fontSize)/(w.s.p.wz||1),
      up=e.previousElementSibling,q=up&&getComputedStyle(up);
    function em(v){return (parseFloat(v)||0)/(fs||1);}
    d.li=Math.max(0,em(cs.marginLeft)+em(cs.paddingLeft)
      -(w.s.p.lg!=null?w.s.p.lg:PARA_GAP));
    if(q) d.lt=Math.max(em(cs.marginTop),em(q.marginBottom))+em(q.paddingBottom);
    if(parseFloat(cs.lineHeight))
      d.lh=parseFloat(cs.lineHeight)/parseFloat(cs.fontSize)/1.2;
    return d;
  }
  /* points to an em of the box's type */
  function fmlPt(){
    var c=fmpCtx();
    return sizePt((c.a&&c.a.size)||(c.lb?LB_SIZE:2.6));
  }
  /* ---- Ready-made looks ---- */
  function fmlLookOf(k,p){
    var o=k.by[Math.min(p.lvl||0,k.by.length-1)],q={},d;
    for(d in o) q[d]=o[d];
    /* deeper than the look says: as far in again a level */
    if(q.li!=null) q.li=paraEm(Math.min(24,
      q.li+1.5*Math.max(0,(p.lvl||0)-k.by.length+1)),0,24);
    return q;
  }
  function fmlLookPut(k){
    return function(p){
      var q=fmlLookOf(k,p);
      paraListSet(p,q.list);
      p.lc=q.lc||'';p.ls=q.ls||0;
      PARA_LOOK.forEach(function(x){
        if(q[x[0]]!=null) p[x[0]]=q[x[0]]; else delete p[x[0]];});
    };
  }
  function fmlLookIs(k){
    var w=fmlNow(),on=w.r&&fmlPick(w.c,w.r),any=false;
    return !!w.r&&w.r.ps.every(function(p,i){
      if(!on(p,i+w.r.at,w.c.n)) return true;
      any=true;
      var q=fmlLookOf(k,p);
      return p.list===q.list&&(p.lc||'')===(q.lc||'')&&(p.ls||1)===(q.ls||1)
        &&PARA_LOOK.every(function(x){
          return (p[x[0]]==null?'':p[x[0]])===(q[x[0]]==null?'':q[x[0]]);});
    })&&any;
  }
  /* three lines with the marks they would draw, the middle one a level in */
  function fmlDraw(k){
    return function(into){
      into.className+=' ls-prev';
      [0,1,0].forEach(function(l,n){
        var q=fmlLookOf(k,{lvl:l}),row=document.createElement('span'),
          m=document.createElement('span'),bar=document.createElement('span');
        row.className='ls-row';m.className='ls-mark';bar.className='ls-bar';
        if(l) row.style.paddingLeft='9px';
        m.textContent=paraOwnMark(q,paraDrawKind(q.list,l),n?n:1)
          ||paraMarkText(paraDrawKind(q.list,l),n?n:1);
        if(q.lc) m.style.color=tokVal(q.lc);
        if(q.ls) m.style.fontSize=Math.round(11*Math.min(1.5,q.ls))+'px';
        row.appendChild(m);row.appendChild(bar);into.appendChild(row);
      });
    };
  }
  function fmlTiles(K,list,say){
    K.tiles(list.map(function(k){
      return {id:k.id,name:k.name,draw:fmlDraw(k),k:k};}),function(){
        var hit='';
        list.some(function(k){if(!fmlLookIs(k)) return false;
          hit=k.id;return true;});
        return hit;
      },function(id,x){fmlTake(x.k);},say);
  }
  /* a look picked, and a list made of lines that were not one */
  function fmlTake(k){
    var w=fmlNow();
    if(!w.r) return;
    if(w.s){fmlSet(fmlLookPut(k));return;}
    var many=w.r.ps.length>1;
    fmpParas(w.c,function(p,i,n){
      if(w.c.set) return n===w.c.n&&w.c.set.indexOf(i)>=0;
      return !many||!!plainOf(p.h).trim();},fmlLookPut(k));
  }
  /* ---- The section ---- */
  function fmlOn(c){return !!fmlRead(c);}
  function fmlName(c){
    var s=fmlShown(c,fmlRead(c));
    return s&&listIsOrdered(s.p.list)?'Numbered points':'Dot points';
  }
  function fmlSig(c){
    var r=fmlRead(c),s=fmlShown(c,r);
    return [s?listIsOrdered(s.p.list)?'n':'d':'',fmlLevels(r).join('.'),
      fmlSel(c,r).length,fmlWhich(c,r),fmlInLine(c,s)?1:0,c.lb?1:0].join();
  }
  /* whether the marker of the point shown is in the line, beside its words */
  function fmlInLine(c,s){
    return paraInLine(s?s.p:{},/^(center|right)$/.test(c.a.align||''));}
  function fmlBuild(host,c){
    var K=fmpKit(host,c),r=fmlRead(c),s=fmlShown(c,r);
    if(!s){
      K.lab('Make a list');
      fmlTiles(K,FML_DOTS.slice(0,4).concat(FML_NUMS[0],FML_NUMS[2],
        FML_NUMS[3],FML_NUMS[4]),'List');
      return;
    }
    var ord=listIsOrdered(s.p.list);
    fmlScopes(K,c,r);
    K.seg([['d','Dots',''],['n','Numbers','']],function(){
      var w=fmlNow().s;return w&&listIsOrdered(w.p.list)?'n':'d';
    },function(v){
      if((v==='n')===ord) return;
      fmlSet(function(p){
        paraListSet(p,v==='n'?'number':'bullet');});
    },'Dots or numbers');
    K.lab('Ready-made');
    fmlTiles(K,ord?FML_NUMS:FML_DOTS,'Look');
    if(ord) fmlNumRows(K); else fmlMarkRows(K);
    fmlMarkLook(K,ord);
    fmlSpaceRows(K,c,ord);
    fmlWordRows(K);
    if(ord) fmlStartRows(K);
    fmlFoot(K,c,ord);
  }
  function fmlScopes(K,c,r){
    var l=fmlLevels(r),sel=fmlSel(c,r).length,list=[['all','All points','']];
    if(l.length>1) l.forEach(function(v){
      list.push([v,'Level '+(v+1),'Every point at level '+(v+1)]);});
    if(sel) list.push(['sel',sel>1?'These '+sel:'This point',
      sel>1?'The points you have highlighted':'The point the caret is in']);
    if(list.length<2) return;
    K.lab('Change');
    K.seg(list,function(){var w=fmlNow();return w.r?fmlWhich(w.c,w.r):'';},
      function(v){
        var w=fmlNow();
        fmlScope=v;fmlFor=w.r?fmlSel(w.c,w.r).join():'';
        fmpNext.soon();fxSyncAll();
      },'Which points to change');
  }
  /* ---- Its marker ---- */
  function fmlMarkRows(K){
    K.lab('Marker');
    var list=LIST_KINDS.filter(function(k){return !k[3];}).map(function(k){
      return {id:'k:'+k[0],ch:k[2],name:k[1]};}).concat(
      FML_MARKS.map(function(ch){return {id:ch,ch:ch,name:'Use '+ch};}));
    var g=K.add('div','fmp-marks');
    g.setAttribute('role','group');g.setAttribute('aria-label','Marker');
    list.forEach(function(x){
      var b=K.add('button','fmp-mark',g);
      b.type='button';b.textContent=x.ch;b.title=x.name;
      b.setAttribute('aria-label',x.name);
      b.addEventListener('click',function(e){
        e.stopPropagation();fxSettle();fmlMark(x.id);});
      fxOnSync(b,function(){
        var w=fmlNow().s,v=String(!!w&&(w.p.lm||'k:'
          +paraDrawKind(w.p.list,w.p.lvl||0))===x.id);
        if(b.getAttribute('aria-pressed')!==v) b.setAttribute('aria-pressed',v);
      });
    });
    K.text(null,{label:'Any other',ph:'Type or paste one',max:24,
      title:'A symbol, an emoji or a few letters',
      get:function(){
        var m=fmlHas('lm','');return FML_MARKS.indexOf(m)<0?m:'';},
      set:function(v){
        v=paraLm(v);
        if(v) fmlMark(v); else if(fmlHas('lm','')) fmlMark('k:bullet');}});
  }
  function fmlMark(id){
    var w=fmlNow(),one=!!w.r&&fmlWhich(w.c,w.r)!=='all';
    fmlSet(function(p){
      var k=id.indexOf('k:')===0?id.slice(2):'',was=p.lm;
      /* the dot for a whole list takes the levels' turns; for one level
         it is a dot there */
      paraListSet(p,k||'bullet');
      if(k&&one) p.list=paraBaseKind(k,p.lvl||0);
      if(!k) p.lm=id;
      fmlRoom(p,p.lm,w.c.a,was);
    });
  }
  /* A marker of words, `t`, ends far enough in to start inside the box. The
     room that `was`, the marker before it, was given goes with it. */
  function fmlRoom(p,t,a,was){
    function need(x){
      return paraEm(Math.ceil(textEm(x,a.font)*(p.ls||1)*(p.wz||1)*20)/20,
        0,24);}
    if(was&&p.li!=null&&p.li===need(was)) delete p.li;
    if(t&&need(t)>paraMarkEnd(p,a)) p.li=need(t);
  }
  function fmlNumRows(K){
    K.lab('Number');
    K.seg(LIST_KINDS.filter(function(k){return k[3]&&k[0]!=='paren';})
      .map(function(k){
        return [k[0],k[1].replace(/\./g,''),''];}),function(){
      var w=fmlNow().s,k=w?paraDrawKind(w.p.list,w.p.lvl||0):'';
      return k==='paren'?'number':k;
    },function(v){
      var w=fmlNow(),one=!!w.r&&fmlWhich(w.c,w.r)!=='all';
      fmlSet(function(p){
        var f=p.lf||(p.list==='paren'?'#)':'');
        paraListSet(p,v);
        if(one) p.list=paraBaseKind(v,p.lvl||0);
        if(f) p.lf=f;
      });
    },'Kind of number');
    K.seg(FML_PATS.map(function(f){
      return [f,(f||'#.').replace('#','1'),''];}),fmlPat,fmlPatPut,
      'What goes round the number');
    K.text(null,{label:'Your own',ph:'Part # of 4',max:24,
      title:'The words round each number. # is where the number goes',
      get:function(){var f=fmlPat();return FML_PATS.indexOf(f)<0?f:'';},
      set:function(v){
        v=v.trim();
        if(v&&v.indexOf('#')<0) v+=' #';
        if(v&&!paraLf(v)){toast('Use # once, where the number goes');return;}
        fmlPatPut(v);}});
  }
  function fmlPat(){
    var w=fmlNow().s;
    return w?w.p.lf||(w.p.list==='paren'?'#)':''):'';
  }
  function fmlPatPut(f){
    var w=fmlNow(),mk=w.r?parasMarks(w.r.ps):[],now=fmlPat(),was;
    /* the longest of the list's numbers, so that they all end together */
    function widest(f){
      return f?mk.reduce(function(t,m){
        var x=m.ord?f.replace('#',paraMarkText(m.k,m.n).slice(0,-1)):'';
        return x.length>t.length?x:t;},''):'';
    }
    f=paraLf(f);was=widest(now);now=widest(f);
    fmlSet(function(p){
      if(p.list==='paren') p.list='number';
      if(f) p.lf=f; else delete p.lf;
      fmlRoom(p,now,w.c.a,was);
    });
  }
  function fmlMarkLook(K,ord){
    var nm=ord?'Number':'Marker';
    fmlColour(K,'lc',nm+' colour');
    K.range({label:'Size',aria:nm+' size',min:0.5,max:3,step:0.05,unit:'%',
      words:'percent',tip:'Beside the size of the words',
      show:function(v){return v*100;},read:function(n){return n/100;},
      get:function(){return +fmlHas('ls',0)||1;},
      put:function(v,commit){
        fmlSet(function(p){
          p.ls=Math.abs(v-1)<0.005?0:Math.round(v*100)/100;},commit);}});
  }
  function fmlColour(K,k,head){
    function put(v){return function(p){
      if(v) p[k]=v; else if(k==='lc') p.lc=''; else delete p[k];};}
    K.colour({head:head,none:'Clear',noneTitle:'The words\u2019 usual colour',
      auto:'Automatic',from:'@accent',see:true,
      get:function(){return fmlHas(k,'');},
      set:function(v){fmlSet(put(v));},
      mut:function(v){
        var w=fmlNow();
        return w.r?fmpParasMut(w.c,fmlPick(w.c,w.r),put(v)):function(){};}});
  }
  /* ---- Distances, in points on this page ---- */
  function fmlSpaceRows(K,c,ord){
    K.lab('Spacing');
    function em(label,aria,k,max,tip,get,put){
      K.range({label:label,aria:aria,min:0,max:max,step:0.02,unit:'pt',
        words:'points',digits:1,tip:tip,
        show:function(v){return v*fmlPt();},
        read:function(n){return n/fmlPt();},
        get:get||function(){
          var w=fmlNow();
          return !w.s?0:w.s.p[k]!=null?w.s.p[k]:fmlDrawn(w)[k];},
        put:put||function(v,commit){
          fmlSet(function(p){p[k]=paraEm(v,0,24);},commit);}});
    }
    /* centred points have their marker in the line, where there is no
       distance to set */
    if(!fmlInLine(c,fmlNow().s)){
      em('Indent',(ord?'Number':'Marker')+' indent','li',12,
        'How far in the '+(ord?'number':'marker')+' is');
      em('To the words','Space before the words','lg',6,
        'From the '+(ord?'number':'marker')+' to the words');
    }
    if(c.lb) em('Above','Space above each point','sb',6,
      'Space above each point',function(){
        var w=fmlNow();
        return !w.s?0:w.s.p.sb!=null?w.s.p.sb/fmlPt():fmlDrawn(w).lt;
      },function(v,commit){
        fmlSet(function(p){p.sb=Math.round(v*fmlPt()*10)/10;},commit);});
    else em('Above','Space above each point','lt',6,'Space above each point');
    /* (in a box as its Paragraph has it, in a logbook as a word processor) */
    var k=c.lb?1:1.2;
    K.range({label:'Lines',aria:'Line spacing',min:0.7,max:3,step:0.05,
      unit:'\u00d7',digits:2,tip:'Line spacing inside a point',
      get:function(){
        var w=fmlNow();
        return k*(!w.s?1:paraLh(w.s.p.lh)||fmlDrawn(w).lh);},
      put:function(v,commit){
        fmlSet(function(p){p.lh=paraLh(v/k)||'';},commit);}});
  }
  /* ---- Its words ---- */
  function fmlWordRows(K){
    K.lab('Words');
    fmlColour(K,'wc','Words\u2019 colour');
    K.range({label:'Size',aria:'Size of the words',min:0.5,max:2,step:0.05,
      unit:'%',words:'percent',tip:'Beside the size of the box\u2019s type',
      show:function(v){return v*100;},read:function(n){return n/100;},
      get:function(){return +fmlHas('wz',1);},
      put:function(v,commit){
        fmlSet(function(p){
          v=paraEm(v,0.3,3);
          if(v==null||v===1) delete p.wz; else p.wz=v;},commit);}});
  }
  /* ---- Where the numbers start ---- */
  function fmlStartRows(K){
    function n(){
      var w=fmlNow();
      return w.s?parasMarks(w.r.ps)[w.s.i-w.r.at].n:1;
    }
    K.range({label:'Start at',aria:'Start numbering at',min:1,max:50,
      most:999,step:1,get:n,put:function(v,commit){
        fmlStart('at',Math.round(v),commit);}});
    var b=K.row();
    K.btn(b,'Restart at 1',function(){fmlStart('restart',0);});
    K.btn(b,'Continue the list above',function(){fmlStart('continue',0);});
  }
  /* a number for the first of the points, or for the one the caret is in.
     The list it makes keeps its name while its number goes on changing: a
     new one at every step of the slider would be a change of its own, and
     two undos for one drag. */
  var fmlStartId='';
  function fmlStart(how,n,commit){
    var w=fmlNow();
    if(!w.s) return;
    var at=w.c.set&&fmlWhich(w.c,w.r)==='sel'?w.c.set[0]:w.s.i,
      ps=w.r.ps,k=at-w.r.at;
    if(!fmlStartId||!ps[k]||ps[k].ln!==fmlStartId||ps.slice(0,k).some(
      function(p){return p.ln===fmlStartId;}))
      fmlStartId='l'+Date.now().toString(36)
        +Math.floor(Math.random()*1296).toString(36);
    var set=listRenumber(ps,k,how,n,fmlStartId);
    if(!set){toast('There is no numbered list above');return;}
    fmpParas(w.c,function(p,i,pg){return !!set[i-w.r.at]&&pg===w.c.n;},
      function(p,i){
        var v=set[i-w.r.at];
        p.ln=v.ln;p.start=v.start;
        if(v.list) p.list=v.list;
      },commit);
  }
  /* ---- The list as a whole ---- */
  function fmlFoot(K,c,ord){
    if(!c.lb) K.check('One point at a time in the show',function(){
      var a=fmpCtx().a;return !!(a&&a.anim&&a.anim.by==='para');
    },function(on){animSetBy(on?'para':'');},
      'Each click brings in the next point');
    var b=K.row();
    K.btn(b,'Use on every list',fmlEverywhere,{icon:'inherit',
      title:'Give every '+(ord?'numbered list':'list of dots')
        +' in this file this look'});
    var plain=ord?FML_NUMS[0]:FML_DOTS[0],
      back=K.btn(b,'Back to plain',function(){fmlSet(fmlLookPut(plain));},
        {icon:'reset',title:'Take off everything set here'});
    fxOnSync(back,function(){back.hidden=fmlLookIs(plain);});
  }
  /* every list of this family, here and everywhere in the file, takes the
     look of this one's level */
  function fmlEverywhere(){
    var w=fmlNow(); if(!w.s) return;
    var ord=listIsOrdered(w.s.p.list),by={};
    w.r.ps.forEach(function(p){
      if(p.list&&listIsOrdered(p.list)===ord&&!by[p.lvl||0]) by[p.lvl||0]=p;});
    function of(p){return p.list&&listIsOrdered(p.list)===ord&&by[p.lvl||0];}
    function look(p){paraLookCopy(p,of(p));}
    /* whether it changes p, which has the look already if not */
    function dull(p){
      var was=paraKey(p);
      look(p);
      return paraKey(p)===was;
    }
    var did=fmpEvery(w.c,function(a,s,n){
      var ps=parasOf(a,n);
      if(!ps.filter(of).every(dull)) parasStore(a,n,ps);
    },function(el){
      paraEdit(el,paraEls(el).filter(function(e){
        return of(paraAttrs(e));}),look);
    });
    toast('Every '+(ord?'numbered list':'list of dots')+' has this look '
      +(did?'now':'already'));
  }
