/* 30f-format-words.js: the Format panel's words: their typeface and size,
   ready looks, colour, gradient, letters, underline, outline, shadow and
   glow. Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- The Format panel: words ----
     What words wear (20b) and the plainer things about them, of the words
     that are highlighted or of every word in the boxes selected. In a
     logbook, which has no box, a caret is its word.

     A change to highlighted words goes to the page's own words while the
     box is open (fmpLive) and to the stored paragraphs once a slider has
     taken the focus and the box has closed: fmwDo does either. */
  /* ready looks: every one sets all four of FMW_KEYS */
  var FMW_KEYS=['tol','tsh','tgl','tgr'];
  var FMW_CLEAR={a:0,s:[[0,'rgba(128,128,128,0)'],[100,'rgba(128,128,128,0)']]};
  function fmwGr(a,l){return {a:a,s:fmgEven(l)};}
  var FMW_LOOKS=[
    {id:'plain',name:'Plain',f:{}},
    {id:'shadow',name:'Shadow',f:{tsh:{ang:90,d:3,b:5,a:0.6}}},
    {id:'lifted',name:'Lifted',f:{tsh:{ang:90,d:9,b:12,a:0.5}}},
    {id:'block',name:'Block',f:{tsh:{ang:45,d:5,b:0,a:1,c:'@accent'}}},
    {id:'outline',name:'Outline',f:{tol:{w:2,c:'@accent'}}},
    {id:'hollow',name:'Hollow',f:{tol:{w:2,c:'@ink'},tgr:FMW_CLEAR}},
    {id:'glow',name:'Glow',f:{tgl:{b:12,a:0.6,c:'@accent'}}},
    {id:'neon',name:'Neon',f:{tol:{w:1,c:'@warm'},
      tgl:{b:16,a:0.8,c:'@warm'}}},
    {id:'two',name:'Two colours',f:{tgr:fmwGr(0,['@accent','@warm'])}},
    {id:'down',name:'Top down',f:{tgr:fmwGr(90,['@ink','@accent'])}},
    {id:'split',name:'Split',f:{tgr:{a:90,s:[[0,'@ink'],[54,'@ink'],
      [54,'@accent'],[100,'@accent']]}}},
    {id:'three',name:'Three colours',
      f:{tgr:fmwGr(20,['@accent','@lift','@warm'])}},
    {id:'sunset',name:'Sunset',
      f:{tgr:fmwGr(90,['#ffd166','#ff7a59','#c44b8f'])}},
    {id:'rainbow',name:'Rainbow',f:{tgr:fmwGr(0,['#ff5d5d','#ffb340',
      '#f2e14c','#4cd07d','#4aa8ff','#b46cff'])}},
    {id:'gold',name:'Gold',f:{tgr:{a:90,s:[[0,'#fff3c4'],[45,'#e8b33c'],
      [52,'#a8741a'],[100,'#f3d27a']]},tsh:{ang:90,d:2,b:3,a:0.5}}},
    {id:'metal',name:'Metal',f:{tgr:{a:90,s:[[0,'#f6f8fa'],[45,'#a7b3be'],
      [52,'#5f6c78'],[100,'#dde4ea']]},tsh:{ang:90,d:2,b:3,a:0.5}}}];
  /* ---- Which words ---- */
  function fmwOn(c){return tfxCan(c.a)&&!c.a.bib&&!isMaths(c.a);}
  /* {s, e} of the words a change is for, or null for all there are */
  function fmwAt(c){
    if(c.fmwAt===undefined) c.fmwAt=c.o||(c.lb?fmpWord(c):null);
    return c.fmwAt;
  }
  /* the first of those words, {n: the text, root: what it is in} */
  function fmwFirst(c){
    if(c.fmwN!==undefined) return c.fmwN;
    var at=fmwAt(c),pos=0,hit=null;
    if(at) (c.el?[c.el]:parasOf(c.a,c.n).map(function(p){
      var t=document.createElement('template');t.innerHTML=p.h||'';
      return t.content;})).some(function(root){
      hohUnits(root).some(function(u){
        if(pos+u.e<=at.s) return false;
        hit={n:u.n,root:root};return true;});
      pos+=(root.textContent||'').length;
      return !!hit;});
    return c.fmwN=hit;
  }
  /* what is round that word up to its box: fn(element) until it answers */
  function fmwUp(c,fn){
    var q=fmwFirst(c),n=q&&q.n.parentNode,v;
    for(;n&&n!==q.root&&n.nodeType===1;n=n.parentNode)
      if((v=fn(n))) return v;
    return null;
  }
  function fmwFx(){
    var c=fmpCtx();
    if(!c.fmwF){
      var q=fmwFirst(c),base=c.lb?{}:tfxOf(c.a);
      c.fmwF=q?tfxAbove(q.n,q.root,base):base;
    }
    return c.fmwF;
  }
  /* ---- Changing them ----
     `run(root,s,e)` changes characters s to e of what it is given: the box
     being typed in, or one stored paragraph. `box(a)` does the same to a
     whole box. `line`: it changes the underline, and the box's own goes to
     its words first (boxLineDown). */
  function fmwMutOf(run,box,line){
    var c=fmpCtx(),at=fmwAt(c);
    return function(a){
      if(!tfxCan(a)||(at&&a!==c.a)) return;
      if(!at){box(a);return;}
      if(line&&!c.lb) boxLineDown(a,'u');
      var ps=parasOf(a,c.n),pos=0;
      ps.forEach(function(p){
        var t=document.createElement('template');t.innerHTML=p.h||'';
        var n=t.content.textContent.length,s=Math.max(0,at.s-pos),
          e=Math.min(n,at.e-pos);
        pos+=n;
        if(e>s){run(t.content,s,e);p.h=t.innerHTML;}
      });
      parasStore(a,c.n,ps);
    };
  }
  function fmwDo(run,box,commit,line){
    var c=fmpCtx(),at=fmwAt(c);
    if(at&&at.e<=at.s){toast('Highlight some words first');return;}
    if(at&&c.el){
      fmpLive(c,function(el){
        var down=null;
        edOp(el,function(){
          if(line&&!c.lb) down=boxLineDown(c.a,'u',el,c.n);
          (c.runs||[at]).forEach(function(q){run(el,q.s,q.e);});
          /* (in the same step, or the first undo takes only the paint off) */
          tfxRuns(el);});
        if(down) edAlso(el,down);
        if(document.activeElement===el) runRestore(el,c.o||c.at);
      },commit);
      return;
    }
    fmpBoxes(fmwMutOf(run,box,line),commit);
  }
  /* effects: `m` is {key: fn(as it is) that gives it as it should be} */
  function fmwFxRun(m){
    var c=fmpCtx();
    return [function(root,s,e){
      /* (the box's own as it is by now) */
      var base=c.lb?{}:tfxOf(c.a);
      Object.keys(m).forEach(function(k){tfxWrap(root,s,e,k,m[k],base);});
    },function(a){
      Object.keys(m).forEach(function(k){tfxBoxPut(a,k,m[k]);});},!!m.tul];
  }
  function fmwPut(m,commit){var r=fmwFxRun(m);fmwDo(r[0],r[1],commit,r[2]);}
  function fmwMut(m){return fmwMutOf.apply(null,fmwFxRun(m));}
  /* `k` of effect `f` made `v`, or the whole of it */
  function fmwSet(f,k,v,from){
    var m={};
    m[f]=function(h){
      var o=deep(h||from||{});
      if(k) o[k]=v; else o=v;
      return o;};
    return m;
  }
  /* Characters s to e with a size (in em of the box's), a typeface (its id)
     or a colour of their own. Each piece of text has it on one span of its
     own, used again the next time, so that a slider dragged adds one and
     not one for each step. '' takes it off. */
  var FMW_OWN={size:'fontSize',font:'fontFamily',color:'color'};
  function fmwWear(root,s,e,k,v){
    var css=FMW_OWN[k];
    hohUnits(root).forEach(function(u){
      var a=Math.max(s,u.s)-u.s,b=Math.min(e,u.e)-u.s,t=u.n,n,up;
      if(!(b>a)) return;
      if(u.t){
        if(b<t.nodeValue.length) t.splitText(b);
        if(a>0) t=t.splitText(a);
      }
      for(n=t.parentNode;n&&n!==root&&n.nodeType===1
        &&n.textContent===t.textContent;n=up){
        up=n.parentNode;
        if(n.tagName!=='SPAN'||!n.style[css]) continue;
        n.style[css]='';
        if(k==='font') n.removeAttribute('data-font');
        if(!(n.getAttribute('style')||'').trim()) n.removeAttribute('style');
        if(n.attributes.length) continue;
        while(n.firstChild) up.insertBefore(n.firstChild,n);
        up.removeChild(n);
      }
      var has=k==='size'?1:'',em,f;
      for(n=t.parentNode;n&&n!==root&&n.nodeType===1;n=n.parentNode){
        if(k==='size'&&(em=/^([\d.]+)em$/.exec(n.style.fontSize))) has*=+em[1];
        else if(!has&&k==='font') has=n.getAttribute('data-font')||'';
        else if(!has&&k==='color') has=n.style.color;
      }
      if(k==='size'){
        f=Math.round((+v||1)/has*10000)/10000;
        if(Math.abs(f-1)<0.001) return;
      } else if(!v&&!has) return;
      n=document.createElement('span');
      if(k==='size') n.style.fontSize=f+'em';
      else if(k==='color') n.style.color=v?tokVal(v):'inherit';
      else {n.setAttribute('data-font',v||'sans');
        n.style.fontFamily=fontCss(v||'sans');}
      t.parentNode.insertBefore(n,t);n.appendChild(t);
    });
  }
  /* ---- Typeface and size ---- */
  function fmwFont(){
    var c=fmpCtx(),own=(c.a&&c.a.font)||'sans';
    return fmwUp(c,function(n){return n.getAttribute('data-font');})||own;
  }
  function fmwFontPut(v){
    pushRecentFont(v);
    fmwDo(function(root,s,e){fmwWear(root,s,e,'font',v);},function(a){
      if(!wordsTake(a,'font')) return;
      if(v==='sans') delete a.font; else a.font=v;},true);
  }
  function fmwFontList(i){
    var src=$('#fmt-font'),now=fmwFont(),x;
    if(src&&i._from!==src.innerHTML){
      i.innerHTML=i._from=src.innerHTML;
      x=i.querySelector('option[value="__custom"]'); if(x) x.remove();
    }
    if(![].some.call(i.options,function(o){return o.value===now;})){
      x=document.createElement('option');x.value=now;
      x.textContent=fontLabel(now);i.appendChild(x);
    }
    i.value=now;
  }
  function fmwSize(){
    var c=fmpCtx(),em=1,d;
    if(fmwAt(c)){
      fmwUp(c,function(n){
        var m=/^([\d.]+)em$/.exec(n.style.fontSize); if(m) em*=+m[1];});
      return ptShow(sizePt(c.a.size||2.6)*em);
    }
    d=selPts();
    return d?d.lo:0;
  }
  function fmwSizePut(pt,commit){
    fmwDo(function(root,s,e){
      fmwWear(root,s,e,'size',pt/sizePt(fmpCtx().a.size||2.6));
    },function(a){if(wordsTake(a,'size')) a.size=sizeClamp(ptSize(pt));},
    commit);
  }
  /* bold, italic, underline and strike: the ribbon's own buttons, with the
     words highlighted again for them; of a whole box, here */
  function fmwHas(key){
    var c=fmpCtx();
    if(!fmwAt(c)) return selHave(key);
    return !!(!c.lb&&c.a[key])||!!fmwUp(c,function(n){
      return n.matches(WORD_MARK[key]);});
  }
  function fmwMark(key,id){
    if(fmwAt(fmpCtx())){fmwPress(id);return;}
    var on=!selHave(key),put=setFromPrimary(key);
    fmpBoxes(function(a){put(a,on);},true);
  }
  /* One of the ribbon's buttons, for the words a change is for. They are
     highlighted for it, and a caret goes back to its place in them. */
  function fmwPress(id){
    var c=fmpCtx(),at=fmwAt(c),el=c.el;
    if(!el) fontRunPut({idx:String(c.i),o:at});
    else {
      if(document.activeElement!==el) el.focus({preventScroll:true});
      runRestore(el,at.e>at.s?at:c.at||at);
    }
    $(id).click();
    if(el&&!c.o&&c.at&&document.activeElement===el) runRestore(el,c.at);
    fmpStale();fxSyncAll();
  }
  /* ---- Ready looks ----
     The measures are for words 40 points high, and go with the size. */
  function fmwBy(f){
    var k=Math.max(0.3,Math.min(3,fmwSize()/40)),o=deep(f);
    function n(v){return Math.round(v*k*100)/100;}
    if(o.tol) o.tol.w=n(o.tol.w);
    if(o.tsh){o.tsh.d=n(o.tsh.d);o.tsh.b=n(o.tsh.b);}
    if(o.tgl) o.tgl.b=n(o.tgl.b);
    return o;
  }
  /* the same look, whatever its size */
  function fmwLike(f,g){
    return FMW_KEYS.every(function(k){
      var p=tfxClean(k,f[k]||0),q=g[k]||0;
      if(!p||!q) return !p===!q;
      if(k==='tgr') return JSON.stringify(p)===JSON.stringify(q);
      return p.c===q.c&&(k!=='tsh'||(p.ang===q.ang&&!p.b===!q.b
        &&Math.abs(p.a-q.a)<0.02&&(!p.b||Math.abs(p.d/p.b-q.d/q.b)<0.1)))
        &&(k!=='tgl'||Math.abs(p.a-q.a)<0.02);
    });
  }
  function fmwLook(f){
    var m={},g=fmwBy(f);
    FMW_KEYS.forEach(function(k){m[k]=function(){return g[k]||0;};});
    return m;
  }
  function fmwDraw(f){
    return function(into){
      into.className+=' fmw-pic';
      var w=document.createElement('span');
      w.textContent='Abc';
      into.appendChild(w);
      tfxCss(w,tfxOf(f),0.6);
    };
  }
  /* ---- The section ---- */
  function fmwSig(c){
    var f=fmwFx();
    return [fmwAt(c)?1:0,c.lb?1:0].concat(['tgr','tul','tol','tsh','tgl']
      .map(function(k){return f[k]?1:0;})).join();
  }
  function fmwBuild(host,c){
    var K=fmpKit(host,c),run=!!fmwAt(c),f=fmwFx();
    var who=K.add('div','fmp-note');
    fxOnSync(who,function(){who.textContent=fmwWho();});
    K.list({label:'Font',fill:fmwFontList,show:fmwFontList,set:fmwFontPut});
    K.range({label:'Size',aria:'Size of the words',min:6,max:120,step:1,
      most:Math.round(sizePt(sizeMax())),unit:'pt',words:'points',digits:1,
      get:fmwSize,put:fmwSizePut});
    var r=K.row('fmp-seg');
    [['b','Bold','#fmt-bold'],['i','Italic','#fmt-ital'],
      ['u','Underline','#fmt-under'],['strike','Strike','#fmt-strike']]
      .forEach(function(x){
        K.btn(r,x[1],function(){fmwMark(x[0],x[2]);},
          {on:function(){return fmwHas(x[0]);}});});
    K.lab('Look');
    K.tiles(FMW_LOOKS.map(function(x){
      return {id:x.id,name:x.name,draw:fmwDraw(x.f),f:x.f};}),function(){
        var g=fmwFx(),hit='';
        FMW_LOOKS.some(function(x){
          if(!fmwLike(x.f,g)) return false;
          hit=x.id;return true;});
        return hit;
      },function(id,x){fmwPut(fmwLook(x.f),true);},'Look of the words');
    fmwColourRows(K,c,f,run);
    fmwLetterRows(K,run);
    fmwLineRows(K,f);
    fmwEdgeRows(K,f);
    fmwShadeRows(K,f);
    fmwGlowRows(K,f);
  }
  function fmwWho(){
    var c=fmpCtx(),at=c.a&&fmwAt(c);
    if(!c.a) return '';
    if(!at) return fmpAll(c).filter(tfxCan).length>1
      ?'For the words of every box selected':'For all the words in the box';
    if(c.runs) return 'For the words in the cells chosen';
    var w=(c.el?c.el.textContent:parasOf(c.a,c.n).map(function(p){
      var t=document.createElement('template');t.innerHTML=p.h||'';
      return t.content.textContent;}).join('')).slice(at.s,at.e)
      .replace(/\s+/g,' ').trim();
    return 'For \u201c'+(w.length>34?w.slice(0,33)+'\u2026':w)+'\u201d';
  }
  /* ---- Colour: one, or a gradient ---- */
  function fmwColourRows(K,c,f,run){
    K.lab('Colour');
    K.seg([['one','One colour'],['grad','Gradient']],function(){
      return fmwFx().tgr?'grad':'one';},function(v){
      if((v==='grad')===!!fmwFx().tgr) return;
      fmwPut({tgr:function(){
        return v==='grad'?fmwGr(0,[fmwCol()||'@accent','@warm']):0;}},true);
    },'One colour or a gradient');
    if(f.tgr) fmgRows(K,{id:'words',most:6,see:true,
      get:function(){return fmwFx().tgr||null;},
      put:function(g,commit){fmwPut(fmwSet('tgr','',g),commit);},
      mut:function(g){return fmwMut(fmwSet('tgr','',g));}});
    else K.colour({head:'Colour of the words',from:'#888888',
      auto:'As the page',none:run?'':'As the page',get:fmwCol,
      set:function(v){fmwDo.apply(null,fmwDye(v).concat(true));},
      mut:function(v){return fmwMutOf.apply(null,fmwDye(v));}});
    if(!run&&!c.lb) K.range({label:'Opacity',aria:'Opacity of the words',
      min:0,max:100,step:1,unit:'%',words:'percent',
      get:function(){
        var a=fmpCtx().a;return Math.round((a&&a.txop!=null?a.txop:1)*100);},
      put:function(v,commit){
        fmpObjs(tfxCan,function(a){
          if(v>=100) delete a.txop; else a.txop=v/100;},commit);}});
  }
  function fmwCol(){
    var c=fmpCtx();
    return fmwUp(c,function(n){return n.style.color;})
      ||(!c.lb&&c.a&&(c.a.color||c.a.txcol))||'';
  }
  function fmwDye(v){
    return [function(root,s,e){
      fmwWear(root,s,e,'color',v);
      tfxWrap(root,s,e,'tgr',function(){return 0;},
        fmpCtx().lb?{}:tfxOf(fmpCtx().a));
    },function(a){
      if(v) a.color=v; else delete a.color;
      tfxBoxPut(a,'tgr',function(){return 0;});}];
  }
  /* ---- Letters ---- */
  function fmwLetterRows(K,run){
    K.more('words+letters','Spacing and capitals',function(K){
      K.range({label:'Spacing',aria:'Space between the letters',min:-0.1,
        max:0.5,most:2,step:0.005,unit:'%',words:'percent of their size',
        digits:1,tip:'Below 0 is tighter',
        show:function(v){return v*100;},read:function(n){return n/100;},
        get:function(){return fmwFx().chs||0;},
        put:function(v,commit){
          fmwPut({chs:function(){return Math.abs(v)<0.0005?0:v;}},commit);}});
      K.lab('Capitals');
      K.seg([['','As typed'],['small','Small'],['all','All']],function(){
        return fmwFx().tcs||'';},function(v){
        fmwPut({tcs:function(){return v||0;}},true);},'Capitals');
      if(!run) return;
      var r=K.row();
      [['Raised','#fmt-sup','sup'],['Lowered','#fmt-sub','sub']]
        .forEach(function(x){
          K.btn(r,x[0],function(){fmwPress(x[1]);},
            {on:function(){return !!fmwUp(fmpCtx(),function(n){
            return n.matches(x[2]);});}});});
    },function(){
      var g=fmwFx();return g.chs||g.tcs?'Changed':'';});
  }
  /* ---- Underline ---- */
  function fmwLineRows(K,f){
    K.more('words+line','Underline',function(K){
      K.tiles([{id:'',name:'None',draw:fmwLineDraw(null)}]
        .concat(Object.keys(TFX_UL).map(function(k){
          return {id:k,name:TFX_UL[k][0],draw:fmwLineDraw({k:k})};})),
        fmwLineNow,function(id){fmwLinePut(id,(fmwFx().tul||{}).c);},
        'Underline');
      if(!fmwLineNow()) return;
      K.colour({head:'Colour of the line',from:'@accent',auto:'As the words',
        none:'As the words',get:function(){return (fmwFx().tul||{}).c||'';},
        set:function(v){fmwLinePut(fmwLineNow(),v);},
        mut:function(v){return fmwMut({tul:fmwLineOf(fmwLineNow(),v)});}});
    },function(){
      var k=fmwLineNow();return k?TFX_UL[k][0]:'';});
  }
  function fmwLineNow(){
    var u=fmwFx().tul;
    return u?u.k:fmwHas('u')?'single':'';
  }
  /* (a plain line in the words' own colour is the Underline button's) */
  function fmwLineOf(k,c){
    return function(){
      return !k||(k==='single'&&!c)?0:c?{k:k,c:c}:{k:k};};
  }
  function fmwLinePut(k,c){
    var m=fmwFxRun({tul:fmwLineOf(k,c)}),plain=k==='single'&&!c;
    fmwDo(function(root,s,e){
      wordsTag(root,s,e,'u',plain);m[0](root,s,e);
    },function(a){
      setFromPrimary('u')(a,!!k);m[1](a);},true,true);
  }
  function fmwLineDraw(u){
    return function(into){
      into.className+=' fmw-pic fmw-line';
      var w=document.createElement('span');
      w.textContent='Abc';into.appendChild(w);
      if(u) tfxCss(w,{tul:u},1);
    };
  }
  /* ---- Outline, shadow and glow ---- */
  var FMW_FROM={tol:{w:1.5,c:'@accent'},tsh:{ang:90,d:3,b:5,a:0.5},
    tgl:{b:10,a:0.6,c:'@accent'}};
  /* a row of effect `f`: its `k`, in points of this page where `pt` */
  function fmwRow(K,f,k,o,pt){
    K.range(Object.assign({get:function(){
      var g=fmwFx()[f];return g?g[k]:o.off||0;},
      put:function(v,commit){
        fmwPut(fmwSet(f,k,v,fmwBy(FMW_FROM)[f]),commit);}},
      pt?{unit:'pt',words:'points',digits:2,
        show:function(v){return v*tfxPagePt();},
        read:function(n){return n/tfxPagePt();}}:{},o));
  }
  function fmwColRow(K,f,head,from){
    K.colour({head:head,from:from,
      get:function(){var g=fmwFx()[f];return g?g.c||from:'';},
      set:function(v){fmwPut(fmwSet(f,'c',v,fmwBy(FMW_FROM)[f]),true);},
      mut:function(v){
        return fmwMut(fmwSet(f,'c',v,fmwBy(FMW_FROM)[f]));}});
  }
  function fmwPct(k,f,o){
    return Object.assign({min:0,max:1,step:0.01,unit:'%',words:'percent',
      show:function(v){return v*100;},read:function(n){return n/100;}},o);
  }
  function fmwSay(k){return function(){return fmwFx()[k]?'On':'';};}
  function fmwEdgeRows(K,f){
    K.more('words+edge','Outline',function(K){
      fmwRow(K,'tol','w',{label:'Thickness',aria:'Thickness of the outline',
        min:0,max:12,most:40,step:0.25,tip:'0 is no outline'},true);
      if(f.tol) fmwColRow(K,'tol','Colour of the outline','@accent');
    },fmwSay('tol'));
  }
  function fmwShadeRows(K,f){
    K.more('words+shade','Shadow',function(K){
      var on=!!f.tsh;
      K.check('Shadow',function(){return !!fmwFx().tsh;},function(v){
        fmwPut({tsh:function(){return v?fmwBy(FMW_FROM).tsh:0;}},true);});
      if(!on) return;
      fmwColRow(K,'tsh','Colour of the shadow','#000000');
      fmwRow(K,'tsh','a',fmwPct('a','tsh',{label:'Opacity',
        aria:'Opacity of the shadow'}));
      fmwRow(K,'tsh','b',{label:'Blur',aria:'Blur of the shadow',min:0,max:40,
        most:100,step:0.5,tip:'How soft its edge is'},true);
      fmwRow(K,'tsh','d',{label:'Distance',aria:'Distance of the shadow',
        min:0,max:40,most:100,step:0.5,
        tip:'How far it falls from the words'},true);
      fmwRow(K,'tsh','ang',{label:'Angle',aria:'Angle of the shadow',min:0,
        max:359,step:1,unit:'\u00b0',words:'degrees',
        tip:'Which way it falls: 90\u00b0 is down'});
    },fmwSay('tsh'));
  }
  function fmwGlowRows(K,f){
    K.more('words+glow','Glow',function(K){
      fmwRow(K,'tgl','b',{label:'Size',aria:'Size of the glow',min:0,max:60,
        most:100,step:0.5,tip:'0 is no glow'},true);
      if(!f.tgl) return;
      fmwColRow(K,'tgl','Colour of the glow','@accent');
      fmwRow(K,'tgl','a',fmwPct('a','tgl',{label:'Opacity',
        aria:'Opacity of the glow'}));
    },fmwSay('tgl'));
  }
