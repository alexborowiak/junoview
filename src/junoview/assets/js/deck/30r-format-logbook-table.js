/* 30r-format-logbook-table.js: the Format panel's table of a logbook: the
   cells picked in it, its look and its lines, and the points in a cell.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- The Format panel: a logbook's table ----
     What the Table tab does (57n), for the cells highlighted or the one
     the caret is in. Which those are is noted with the words (fmpNote), so
     a slider, which takes the focus, is about them too. */
  /* {tx, rows, G, r0, c0, r1, c1, one} as lbTblPick has it, or null */
  function fmuK(c){
    if(c.fmuK!==undefined) return c.fmuK;
    var t=c.lb&&c.el?c.tbl:null,p=t&&paraEls(c.el)[t.at],G;
    c.fmuK=null;
    if(p&&p.hasAttribute('data-tbl')){
      G=lbTblGrid(lbTblRows(p));
      if(t.r1<G.nr&&t.c1<G.n)
        c.fmuK=lbTblRect(c.el,G,t.r0,t.c0,t.r1,t.c1);
    }
    return c.fmuK;
  }
  function fmuNow(){return fmuK(fmpCtx());}
  function fmuOn(c){return !!fmuK(c);}
  function fmuLit(){var K=fmuNow();return !!K&&!K.one;}
  function fmuDo(fn,commit){
    var c=fmpCtx(),K=fmuK(c);
    if(K) fmpLive(c,function(){fn(K);},commit);
  }
  /* a command of the tab's, which is about the highlight itself */
  function fmuGo(op){
    fmpBackIn();lbTblOp(op);fmpStale();fxSyncAll();
  }
  /* the first cell of them */
  function fmuCell(){var K=fmuNow(),q=K&&lbTblIn(K)[0];return q?q.el:null;}
  function fmuSays(a){var e=fmuCell();return e&&e.getAttribute(a)||'';}
  function fmuCellName(c){
    var n=lbTblIn(fmuK(c)).length;
    return n>1?n+' cells':'Cell';}
  function fmuCellSig(c){
    var K=fmuK(c);
    return [lbTblIn(K).length,K.r1-K.r0,K.c1-K.c0,K.G.n,
      K.one?1:0,fmuLine(K)?1:0,lbRowRh(K.rows[K.r0])?1:0].join();}
  function fmuCellBuild(host,c){
    var K=fmpKit(host,c),T=fmuK(c);
    K.colour({label:'Fill',head:'Fill of the cell',none:'No fill',
      auto:'As the table',from:LB_TBL_SH[4],
      get:function(){return paraSh(fmuSays('data-sh'));},
      set:function(v){fmuDo(function(K){lbTblShade(K,v,false);});}});
    K.seg([['t','Top'],['m','Middle'],['b','Bottom']],
      function(){return fmuSays('data-va')||'t';},
      function(v){fmuDo(function(K){lbTblVAlign(v,K);});},
      'Where the words sit in the cell');
    K.lab('Borders');
    var g=K.add('div','fmz-do');
    g.setAttribute('role','group');g.setAttribute('aria-label','Borders');
    FMU_EDGES.forEach(function(x){
      if((x[0]==='across'&&T.r1===T.r0)||(x[0]==='down'&&T.c1===T.c0)) return;
      var b=K.btn(g,x[1],function(){fmuEdge(x[0]);},
        {on:function(){return fmuEdgeOn(x[0]);}});
      b.insertAdjacentHTML('afterbegin',lbTblBdPic(x[0])+' ');
    });
    if(fmuLine(T)) fmuLineRows(K,false);
    fmuSize(K,T);
    K.lab('Rows and columns');
    g=K.add('div','fmz-do fmz-two');
    [['row-below','Add row'],['col-right','Add column'],
      ['row-del','Remove row'],['col-del','Remove column']]
      .forEach(function(x){K.btn(g,x[1],function(){fmuGo(x[0]);});});
    g=K.row();
    if(!T.one) K.btn(g,'Merge cells',function(){fmuGo('merge');});
    else {
      var sb=K.btn(g,'Split the cell',function(){
        fmpBackIn();lbTblSplitMenu(sb);});
    }
  }
  /* ---- The lines round some cells, and between them ---- */
  var FMU_EDGES=[['all','All'],['out','Around'],['none','None'],
    ['top','Top'],['bot','Bottom'],['left','Left'],['right','Right'],
    ['across','Across'],['down','Down']];
  /* as they are drawn, {t, r, b, l round them, h and v between: [weight,
     colour]}: the first of each kind, or one that is not drawn */
  function fmuEdges(K){
    if(K.fmuE) return K.fmuE;
    var L=lbTblLookOf(K.rows[0]),heads=lbTblHeads(K.rows),o=K.fmuE={};
    lbTblIn(K).forEach(function(q){
      var E=lbTblEdges(K.G,L,heads,q,lbTblBdOf);
      [['t',q.r===K.r0,'h'],['b',q.r+q.rs-1===K.r1,'h'],
        ['l',q.c===K.c0,'v'],['r',q.c+q.cs-1===K.c1,'v']].forEach(function(d){
        var k=d[1]?d[0]:d[2],e=E[d[0]];
        if(!o[k]||!e[0]) o[k]=e;});
    });
    return o;
  }
  function fmuEdgeOn(op){
    var K=fmuNow(),E=K&&fmuEdges(K),ks;
    if(!E) return false;
    ks=op==='none'?Object.keys(E):op==='all'?Object.keys(E)
      :LB_TBL_EDGES[op].split('').filter(function(k){return !!E[k];});
    return ks.length>0&&ks.every(function(k){
      return op==='none'?!E[k][0]:!!E[k][0];});
  }
  /* a side is put there or taken away; All, Around and None are as said */
  function fmuEdge(op){
    var off=/^(all|out|none)$/.test(op)?op==='none':fmuEdgeOn(op);
    fmuDo(function(K){
      var l=fmuLine(K)||{w:lbTblBdWt,c:lbTblBdCol};
      lbTblBorders(K,op,off?0:l.w,l.c,false);});
  }
  /* the line to go on with: the first drawn of these cells, or of the
     whole table, {w, c}, or null. A look's own hairline is .06 of its
     type. */
  function fmuLine(K,whole){
    var E=whole?lbTblLookOf(K.rows[0]):fmuEdges(K),hit=null;
    'trblhvu'.split('').some(function(k){
      var e=E[k];
      if(!e||!e[0]) return false;
      hit={w:e[0]<0?fmuHair():e[0],c:e[1]||''};
      return true;});
    return hit;
  }
  function fmuHair(){
    return Math.round(sizePt(fmpCtx().a.size||LB_SIZE)*6)/100;}
  function fmuLineRows(K,whole){
    function now(){var T=fmuNow();return T&&fmuLine(T,whole)||{w:0,c:''};}
    K.range({label:'Thickness',aria:'Thickness of the lines',min:0.25,max:6,
      step:0.25,digits:2,unit:'pt',words:'points',
      get:function(){return now().w;},
      put:function(v,commit){fmuLineAs(whole,Math.round(v*100)/100,null,
        commit);}});
    K.colour({label:'Colour',head:'Colour of the lines',
      none:'Clear',noneTitle:'As its words',auto:'As its words',
      get:function(){return now().c;},
      set:function(v){fmuLineAs(whole,null,paraSh(v),true);}});
  }
  /* the lines that are drawn made so thick or so coloured, or left as they
     are in what is null */
  function fmuLineAs(whole,wt,col,commit){
    fmuDo(function(K){
      var hair=fmuHair();
      function to(e){
        return [wt===null?(e[0]<0?hair:e[0]):wt,col===null?e[1]||'':col];}
      if(!whole){lbTblBordersAs(K,to);return;}
      var L=lbTblLookOf(K.rows[0]),t={};
      'trblhvu'.split('').forEach(function(k){t[k]=L[k][0]?to(L[k]):[0,''];});
      lbTblDo(K,function(){fmuTb(K,t);});
    },commit);
  }
  function fmuTb(K,t){
    var s=lbTblBdStr(t);
    K.rows.forEach(function(p){p.setAttribute('data-tb',s);});
  }
  /* ---- How wide and how tall ---- */
  var fmuShares=null;      /* the columns' as a drag began */
  function fmuSize(K,T){
    var o=lbColPick(T),mm=function(pc){return pc*o.mm/100;};
    K.lab('Size');
    if(o.mm&&o.cs.length<T.G.n) K.range({label:'Width',
      aria:'Width of the column',unit:'mm',words:'millimetres',digits:1,
      step:0.5,min:Math.ceil(mm(o.min)),
      max:Math.floor(mm(100-o.min*(T.G.n-o.cs.length))/o.cs.length),
      get:function(){
        var T=fmuNow(),p=T&&lbColPick(T);
        return p?p.mm*p.pc[p.cs[0]]/100:0;},
      put:function(v,commit){
        fmuDo(function(K){
          var p=lbColPick(K);
          fmuShares=fmuShares||p.pc;
          lbColSet(K.tx,K.rows,lbColGive(fmuShares,p.cs,v/p.mm*100,p.min,
            false));},commit);
        if(commit!==false) fmuShares=null;}});
    K.range({label:'Height',aria:'Height of the row',unit:'mm',
      words:'millimetres',digits:1,step:0.5,min:2,max:60,most:558,
      get:function(){var T=fmuNow();return T?lbRowMm(T,T.rows[T.r0]):0;},
      put:function(v,commit){
        fmuRows(Math.max(1,Math.round(v/25.4*720)/10),null,commit);}});
    if(!lbRowRh(T.rows[T.r0])) return;
    K.check('Exactly this tall',function(){
      var T=fmuNow(),h=T&&lbRowRh(T.rows[T.r0]);return !!h&&h.x;},
      function(on){fmuRows(null,on,true);},
      'Words that do not fit are cut off. If not, the row grows for them');
    K.btn(K.row(),'As tall as its words',function(){
      fmuDo(function(K){
        lbRowSet(K.tx,K.rows.slice(K.r0,K.r1+1),'');});},{icon:'reset'});
  }
  function fmuRows(pt,x,commit){
    fmuDo(function(K){
      var h=lbRowRh(K.rows[K.r0])||{x:false,pt:0};
      lbRowSet(K.tx,K.rows.slice(K.r0,K.r1+1),
        ((x===null?h.x:x)?'x':'a')+(pt===null?h.pt:pt));},commit);
  }
  /* ---- The whole table ---- */
  /* the lines, as a slide's table has them (FMN_LINES) */
  var FMU_LINES={all:'trblhvu',h:'hu',v:'v',box:'trbl',ends:'tbu',none:''};
  var FMU_SWITCH=[['head','Header row','The first row is the headings'],
    ['repeat','Repeat it on every page',''],
    ['band','Banded rows','Shade every other row'],
    ['first','First column','The first column bold'],
    ['tight','Tight rows','Take out the room above and below the words']];
  function fmuSwitchOn(k){
    var K=fmuNow(),ts=K&&lbTblTs(K.rows[0]),h=!!K&&lbTblHeads(K.rows)>0;
    return !!K&&(k==='head'?h:k==='repeat'?h&&!ts.once:!!ts[k]);
  }
  function fmuSig(c){
    var K=fmuK(c);
    return [lbTblHeads(K.rows)>0?1:0,fmuLine(K,true)?1:0].join();}
  function fmuLinesAre(){
    var K=fmuNow(),L=K&&lbTblLookOf(K.rows[0]),h=!!K&&lbTblHeads(K.rows)>0,
      hit='';
    function sig(on){
      return 'trblhvu'.split('').filter(function(k){
        return on(k)&&(k!=='u'||h);}).join('');}
    if(L) Object.keys(FMU_LINES).some(function(id){
      if(sig(function(k){return FMU_LINES[id].indexOf(k)>=0;})
        !==sig(function(k){return !!L[k][0];})) return false;
      hit=id;return true;});
    return hit;
  }
  function fmuLinesPut(id){
    fmuDo(function(K){
      var l=fmuLine(K,true)||{w:lbTblBdWt,c:lbTblBdCol},t={};
      'trblhvu'.split('').forEach(function(k){
        t[k]=FMU_LINES[id].indexOf(k)>=0?[l.w,l.c]:[0,''];});
      lbTblDo(K,function(){
        fmuTb(K,t);
        /* (what single cells said of theirs gives way) */
        K.rows.forEach(function(p){lbTblCells(p).forEach(function(q){
          q.removeAttribute('data-bd');});});
      });
    });
  }
  function fmuBuild(host,c){
    var K=fmpKit(host,c),T=fmuK(c);
    K.tiles(LB_TBL_CARDS.map(function(x){
      return {id:x[0]+(x[1]?'+':''),name:x[2],title:x[3],x:x,
        draw:function(into){
          into.className+=' fmn-pic';
          into.appendChild(lbTblCard(x[0],x[1],1));}};
    }),function(){
      var T=fmuNow(),ts=T&&lbTblTs(T.rows[0]);
      return ts?ts.id+(ts.band?'+':''):null;
    },function(id,t){
      fmuDo(function(K){lbTblLookSet(K,t.x[0],t.x[1]);});
    },'Table style','fmo-three');
    FMU_SWITCH.forEach(function(x){
      if(x[0]!=='repeat'||lbTblHeads(T.rows)) K.check(x[1],
        function(){return fmuSwitchOn(x[0]);},
        function(){fmuDo(function(K){lbTblSwitch(x[0],K);});},x[2]);});
    K.lab('Lines');
    K.tiles(FMN_LINES.map(function(x){
      return {id:x[0],name:x[1],title:x[2],draw:function(into){
        fmoPic(into,fmnGrid(x[0]));}};}),
      fmuLinesAre,fmuLinesPut,'Lines','fmo-three fmn-lines');
    if(fmuLine(T,true)) fmuLineRows(K,true);
    K.lab('Every column');
    var r=K.row();
    K.btn(r,'As wide as its words',function(){
      fmuDo(function(K){lbColFit(K,true);});});
    K.btn(r,'All the same',function(){fmuGo('even');});
    K.lab('Sort by this column');
    r=K.row();
    K.btn(r,'A to Z',function(){fmuGo('sort-az');},{icon:'sortaz'});
    K.btn(r,'Z to A',function(){fmuGo('sort-za');},{icon:'sortza'});
  }
  /* ---- The points in a cell ----
     The paragraphs of a cell (57n6) are points of the ribbon's kinds, at a
     level, and have no look of their own. */
  function fmuPoint(c){
    var K=fmuK(c),n,q,l;
    if(!K) return null;
    if(K.one&&c.at&&c.at.p){
      n=runRange(c.el,c.at).startContainer;
      q=(n.nodeType===1?n:n.parentNode).closest('span[data-tp]');
      if(q) return q;
    }
    q=lbTblIn(K)[0];l=q?lbTpOf(q.el):[];
    return l[0]||null;
  }
  function fmuKind(){
    var p=fmuPoint(fmpCtx());return p&&p.getAttribute('data-list')||'';}
  function fmuPointName(c){
    var p=fmuPoint(c);
    return p&&listIsOrdered(p.getAttribute('data-list')||'')
      ?'Numbered points':'Dot points';}
  function fmuPointSig(c){
    var k=fmuKind();return !k?'':listIsOrdered(k)?'n':'d';}
  function fmuPointSet(k){
    fmpBackIn();
    paraCmdL(function(p){paraListSet(p,k);});
    fmpStale();fxSyncAll();
  }
  function fmuPointBuild(host,c){
    var K=fmpKit(host,c),k=fmuKind(),ord=listIsOrdered(k),r;
    K.seg([['','None'],['d','Dots'],['n','Numbers']],function(){
      var k=fmuKind();return !k?'':listIsOrdered(k)?'n':'d';},
      function(v){fmuPointSet(v==='d'?'bullet':v==='n'?'number':'');},
      'Dots or numbers');
    if(!k) return;
    K.lab(ord?'Number':'Marker');
    K.seg(LIST_KINDS.filter(function(x){return !!x[3]===ord;})
      .map(function(x){return [x[0],x[2],x[1]];}),fmuKind,fmuPointSet,
      ord?'Kind of number':'Marker');
    r=K.row();
    K.btn(r,'Outdent',function(){fmuIndent(true);},{icon:'outdent'});
    K.btn(r,'Indent',function(){fmuIndent(false);},{icon:'indent'});
  }
  function fmuIndent(out){fmpBackIn();listIndent(out);fmpStale();fxSyncAll();}
