/* 30h-format-paragraph.js: the Format panel's paragraphs: how they line up,
   their spacing, columns and the room round them. Part of the deck editor's
   single IIFE (see 00-page.js); it does not parse on its own. */
  /* ---- The Format panel: paragraphs ----
     In a logbook these are the paragraphs the caret is in, as a word
     processor has it. In a text box they are all of its paragraphs, until
     the ones the caret is in are picked (fmqOne, the box they were picked
     in): those can line up their own way and have their own line spacing,
     and the rest is the box's. */
  var fmqOne=null,fmqSame=null;
  var FMQ_AL={left:'',center:'c',right:'r',justify:'j'};
  function fmqOn(c){
    return !!c.a&&(c.lb||(c.a.k==='text'&&!lbFlowIs(c.a)));}
  /* are there paragraphs beside the caret's */
  function fmqSome(c){
    if(c.lb||!c.set||!c.set.length||c.a.md||isMaths(c.a)) return false;
    return c.set.length<(c.el?paraEls(c.el):parasOf(c.a,c.n)).length;
  }
  function fmqOwn(c){return c.lb||(!!c.a&&fmqOne===c.a&&fmqSome(c));}
  function fmqPick(c){
    return function(p,i,n){return n===c.n&&!!c.set&&c.set.indexOf(i)>=0;};}
  /* the first of the caret's paragraphs, when they are what this is about */
  function fmqP(c){
    if(!fmqOwn(c)||!c.set||!c.set.length) return null;
    return c.el?paraAttrs(paraEls(c.el)[c.set[0]])
      :parasOf(c.a,c.n)[c.set[0]]||null;
  }
  function fmqSig(c){
    var a=c.a;
    return [c.lb?1:0,fmuK(c)?1:0,fmqSome(c)?1:0,fmqOwn(c)?1:0,a.ncol>1?1:0,a.md?1:0,
      isMaths(a)?1:0,isShapeText(a)?1:0,fmqIsSame()?1:0].join();}
  /* ---- How they line up ---- */
  function fmqAl(){
    var c=fmpCtx(),p=fmqP(c),cell=fmuCell(),
      al=cell&&cell.getAttribute('data-ca')||p&&p.al,
      box=c.a&&!c.lb&&(c.a.align||(isShapeText(c.a)?'center':''))||'left';
    return al&&al!=='l'?{c:'center',r:'right',j:'justify'}[al]:box;
  }
  function fmqAlign(v){
    var c=fmpCtx(),on=fmqPick(c),x=FMQ_AL[v];
    if(fmuK(c)){fmuDo(function(K){lbTblAlign(x||'l',K);});return;}
    if(c.lb){fmpParas(c,on,function(p){p.al=x;},true);return;}
    if(!fmqOwn(c)){paraApply('a:'+v);fmpStale();return;}
    /* A paragraph says how it lines up where its box does not. One to the
       left in a box that is not makes the box the left one, and the others
       say what they were. */
    var box=c.a.align||(isShapeText(c.a)?'center':'left');
    if(v==='left'&&box!=='left') fmpBoxes(function(a){
      if(a!==c.a) return;
      parasEvery(a,function(p,i,n){p.al=on(p,i,n)?'':p.al||FMQ_AL[box];});
      a.align='left';
    },true);
    else fmpParas(c,on,function(p){p.al=v===box?'':x;},true);
  }
  /* ---- Spacing ---- */
  function fmqPt(){
    var c=fmpCtx();
    return sizePt((c.a&&c.a.size)||(c.lb?LB_SIZE:2.6));}
  /* what the page gives where nothing is said: {lh: times the type's size,
     sb, sa: points, of a logbook's paragraph} */
  function fmqDrawn(c){
    var t=fmpTx(c),d={lh:1.3,sb:0,sa:0},e=t&&c.set&&paraEls(t)[c.set[0]]||t;
    if(!e||!e.getClientRects().length) return d;
    var s=getComputedStyle(e),z=parseFloat(s.fontSize)||1,
      k=sizePt(LB_SIZE)/(parseFloat(getComputedStyle(t).fontSize)||1);
    if(parseFloat(s.lineHeight)) d.lh=parseFloat(s.lineHeight)/z;
    d.sb=(parseFloat(s.marginTop)||0)*k;
    d.sa=(parseFloat(s.paddingBottom)||0)*k;
    return d;
  }
  /* (a paragraph's own line spacing is of a single line, 1.2 of the type: a
     logbook shows that, as a word processor does, and a box its own) */
  function fmqLines(K,own,lb){
    var k=lb?1:1.2;
    K.range({label:'Lines',aria:'Line spacing',min:lb||!own?0.5:0.6,max:3,
      most:own?5:3,step:0.05,unit:'\u00d7',digits:2,
      tip:lb?'Line spacing: 1 is single':'Line spacing',
      get:function(){
        var c=fmpCtx(),p=fmqP(c);
        if(p&&paraLh(p.lh)) return paraLh(p.lh)*k;
        return !p&&c.a&&c.a.lh||fmqDrawn(c).lh/(lb?1.2:1);},
      put:function(v,commit){
        var c=fmpCtx();
        if(fmqOwn(c)) fmpParas(c,fmqPick(c),function(p){
          p.lh=paraLh(v/k)||'';},commit);
        else fmpObjs(function(a){return wordsTake(a,'lh');},function(a){
          a.lh=Math.round(v*100)/100;},commit);}});
  }
  function fmqGap(K,label,aria,tip,pk,bk){
    K.range({label:label,aria:aria,tip:tip,min:0,max:48,most:200,step:1,
      unit:'pt',words:'points',digits:1,
      get:function(){
        var c=fmpCtx(),p=fmqP(c),a=c.a||{};
        if(c.lb) return p&&p[pk]!=null?p[pk]:fmqDrawn(c)[pk];
        return (a[bk]!=null?+a[bk]:bk==='pspace'&&boxHasList(a)?0.18:0)
          *fmqPt();},
      put:function(v,commit){
        var c=fmpCtx();
        if(c.lb){
          fmpParas(c,fmqPick(c),function(p){p[pk]=paraPt(v);},commit);
          return;
        }
        fmpObjs(function(a){return a.k==='text';},function(a){
          var e=Math.round(v/sizePt(a.size||2.6)*1000)/1000;
          /* (none said is a list's own small gap, so none is said) */
          if(e||(bk==='pspace'&&boxHasList(a))) a[bk]=e; else delete a[bk];
        },commit);}});
  }
  /* ---- The section ---- */
  function fmqBuild(host,c){
    var K=fmpKit(host,c),own=fmqOwn(c),a=c.a,cell=fmuK(c);
    if(fmqSome(c)) K.seg([['box','All the box'],
      ['one',c.set.length>1?'These paragraphs':'This paragraph']],function(){
        return fmqOwn(fmpCtx())?'one':'box';},function(v){
        fmqOne=v==='one'?fmpCtx().a:null;
        fmpNext.soon();fxSyncAll();},'Which paragraphs');
    K.seg([['left','Left'],['center','Centre'],['right','Right'],
      ['justify','Justify','Straight at both sides']],fmqAl,fmqAlign,
      'How the lines line up');
    if(!isMaths(a)){
      fmqLines(K,own,c.lb);
      /* (a table's row has its cells' own room above and below) */
      if(!cell&&(!own||c.lb)){
        fmqGap(K,'Above','Space above each paragraph',
          'Space above each paragraph','sb','pspace');
        fmqGap(K,'Below','Space below each paragraph',
          'Space below each paragraph','sa','paft');
      }
    }
    if(c.lb){fmqKeeps(K,cell);return;}
    function apply(v){paraApply(v);fmpStale();}
    K.lab('Place in the box');
    K.seg([['t','Top','The box grows, words at the top'],
      ['m','Middle','Fixed height, words in the middle'],
      ['b','Bottom','Fixed height, words at the bottom']],function(){
        var x=fmpCtx().a||{};
        return (x.fh&&x.va)||(isShapeText(x)?'m':'t');},
      function(v){apply('v:'+v);},'Where the words sit in the box');
    K.lab('When they do not fit');
    K.seg([['g','Grow box'],['s','Shrink words'],
      ['x','Neither','Long words run over the edge']],function(){
        var x=fmpCtx().a||{};
        return (!x.fh||x.fit==='grow')?'g':x.fit==='shrink'?'s':'x';},
      function(v){apply('f:'+v);},'When the words do not fit');
    if(!a.md&&!isMaths(a)) fmqColumns(K,apply);
    fmqRoom(K);
  }
  /* ---- A logbook's: staying together, and a page of its own ----
     (a table's row is never split, whatever is said) */
  function fmqKeeps(K,cell){
    var L=[['kn','Stay with the next one',cell
        ?'On the same page as the row below'
        :'On the same page as the next paragraph'],
      ['kl','Keep its lines together','Never split across two pages'],
      ['pb','Start on a new page','']].filter(function(x){
        return !cell||x[0]!=='kl';});
    K.more('para+page','Pages',function(K){
      L.forEach(function(x){
        K.check(x[1],function(){var p=fmqP(fmpCtx());return !!p&&!!p[x[0]];},
          function(on){
            var c=fmpCtx();
            fmpParas(c,fmqPick(c),function(p){p[x[0]]=on?1:0;},true);},x[2]);
      });
    },function(){
      var p=fmqP(fmpCtx());
      return p&&(p.kn||p.kl||p.pb)?'Changed':'';});
  }
  /* ---- Columns, and how far in ---- */
  function fmqColumns(K,apply){
    K.more('para+cols','Columns and indent',function(K){
      K.seg([[1,'One'],[2,'Two'],[3,'Three']],function(){
        var x=fmpCtx().a;return x&&x.ncol>1?Math.min(3,x.ncol):1;},
        function(v){apply('n:'+v);},'Columns');
      function em(label,aria,tip,max,get,put){
        K.range({label:label,aria:aria,tip:tip,min:0,max:max,step:0.05,
          unit:'pt',words:'points',digits:1,
          show:function(v){return v*fmqPt();},
          read:function(n){return n/fmqPt();},get:get,
          put:function(v,commit){
            v=Math.round(v*1000)/1000;
            fmpObjs(function(a){return a.k==='text';},function(a){
              put(a,v);},commit);}});
      }
      if(fmpCtx().a.ncol>1) em('Gap','Gap between the columns',
        'Between one column and the next',6,function(){
          var x=fmpCtx().a;
          return x&&x.cgap!=null?+x.cgap:COL_GAP_DEF;},function(a,v){
          if(!(a.ncol>1)||v===COL_GAP_DEF) delete a.cgap; else a.cgap=v;});
      em('Indent','Indent of every line','How far in every line is',
        IND_STEP*4,function(){var x=fmpCtx().a;return x&&x.ind||0;},
        function(a,v){if(v) a.ind=v; else delete a.ind;});
    },function(){
      var x=fmpCtx().a||{},l=[];
      if(x.ncol>1) l.push(Math.min(3,x.ncol)+' columns');
      if(x.ind) l.push('indented');
      return l.join(', ');});
  }
  /* ---- The room between the box's edge and its words ----
     Kept in percent of the page's height (boxIns), shown in points. */
  var FMQ_SIDES=[['Left',0],['Top',1],['Right',2],['Bottom',3]];
  function fmqIsSame(){
    var c=fmpCtx(),i=c.a&&Array.isArray(c.a.ins)?c.a.ins:null;
    return fmqSame===null?!i||i.every(function(v){return v===i[0];}):fmqSame;
  }
  function fmqRoom(K){
    K.more('para+room','Space inside the box',function(K){
      function row(label,at){
        K.range({label:label,aria:'Space inside the box: '
            +label.toLowerCase(),min:0,max:10,most:45,step:0.1,unit:'pt',
          words:'points',digits:1,
          show:function(v){return v*pagePt()/100;},
          read:function(n){return n/pagePt()*100;},
          get:function(){var x=fmpCtx().a;return x?+boxIns(x)[at]||0:0;},
          put:function(v,commit){
            v=Math.round(v*1000)/1000;
            var one=!fmqIsSame();
            fmpObjs(function(a){return a.k==='text';},function(a){
              var i=boxIns(a).map(function(q){
                return Math.round((+q||0)*1000)/1000;});
              a.ins=one?i:[v,v,v,v];
              if(one) a.ins[at]=v;
            },commit);}});
      }
      K.check('The same on every side',fmqIsSame,function(on){
        fmqSame=on;
        var x=fmpCtx().a,i=x&&boxIns(x);
        if(on&&Array.isArray(x.ins)&&!i.every(function(v){return v===i[0];}))
          fmpObjs(function(a){return a===x;},function(a){
            a.ins=[i[0],i[0],i[0],i[0]];},true);
        fmpNext.soon();});
      if(fmqIsSame()) row('Every side',0);
      else FMQ_SIDES.forEach(function(s){row(s[0],s[1]);});
      K.check('Keep on one line',function(){
        var x=fmpCtx().a;return !!x&&!!x.nowrap;},function(on){
        fmpObjs(function(a){return a.k==='text';},function(a){
          if(on) a.nowrap=1; else delete a.nowrap;},true);},
        'The words do not break at the side of the box');
      var r=K.row(),b=K.btn(r,'As it comes',function(){
        fmqSame=null;
        fmpObjs(function(a){return a.k==='text';},function(a){
          delete a.ins;},true);},{icon:'reset'});
      fxOnSync(b,function(){
        var x=fmpCtx().a;r.hidden=!(x&&Array.isArray(x.ins));});
    },function(){
      var x=fmpCtx().a;
      return x&&(Array.isArray(x.ins)||x.nowrap)?'Changed':'';});
  }
