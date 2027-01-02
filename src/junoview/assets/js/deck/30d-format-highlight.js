/* 30d-format-highlight.js: the Format panel's highlights. Part of the deck
   editor's single IIFE (see 00-page.js); it does not parse on its own. */
  /* ---- The Format panel: highlights ----
     The style, the colour and the measures of a highlight (20d): of the
     words that are highlighted, of the highlight the caret is in, or, with
     the box itself selected, of every highlight in it. A box with none has
     all its words highlighted by the first choice made here, as the
     ribbon's highlighter does. */
  /* ready-made styles; what is not said is as the kind comes */
  var FMH_LOOKS=[
    {id:'none',name:'None',f:null},
    {id:'mark',name:'Marker',f:{}},
    {id:'round',name:'Rounded',f:{n:45,r:0.12}},
    {id:'slant',name:'Slanted',f:{s:14,r:0.18}},
    {id:'pen',name:'Pen',f:{k:'pen'}},
    {id:'brush',name:'Brush',f:{k:'brush'}},
    {id:'fade',name:'Fade',f:{k:'fade'}},
    {id:'hatch',name:'Hatched',f:{k:'hatch'}},
    {id:'half',name:'Half',f:{t:45,y:76,r:0.05}},
    {id:'line',name:'Underline',f:{t:9,y:101,n:100}},
    {id:'dbl',name:'Double',f:{k:'dbl'}},
    {id:'wave',name:'Wavy',f:{k:'wave'}},
    {id:'dash',name:'Dashes',f:{k:'dash'}},
    {id:'dot',name:'Dots',f:{k:'dot'}},
    {id:'box',name:'Outline',f:{k:'box'}},
    {id:'strike',name:'Strike',f:{t:7,y:60,n:100}}];
  function fmhCan(a){
    return !!a&&a.k==='text'&&!a.md&&!a.bib&&!isMaths(a);}
  /* ---- What it is about ----
     {l: the highlights there are, [{n: the page, s, e: characters, f}],
      at: the words a change is for, as runOffsets has them, or null for
      the box as a whole} */
  function fmhNow(){
    var c=fmpCtx();
    if(!c.fmh) c.fmh=fmhRead(c);
    return c;
  }
  function fmhRead(c){
    var l=[],a=c.a;
    if(!fmhCan(a)) return {l:l,at:null};
    if(!c.set){
      fmpAll(c).some(function(b){
        if(fmhCan(b)) l=hlsAllOf(b);
        return !!l.length;});
      return {l:l,at:null};
    }
    /* the paragraphs the caret or the highlight is in, and where each
       begins among all the characters */
    var want=c.o||c.at,ps=[],pos=0;
    if(c.el) paraEls(c.el).forEach(function(e,i){
      var n=e.textContent.length;
      if(c.set.indexOf(i)>=0) ps.push({s:pos,l:hlsList(e)});
      pos+=n;});
    else parasOf(a,c.n).forEach(function(p,i){
      var t=document.createElement('template');t.innerHTML=p.h||'';
      var x=t.content.textContent;
      if(c.set.indexOf(i)>=0) ps.push({s:pos,l:hlsList(t.content)});
      pos+=x.length;});
    ps.forEach(function(p){
      p.l.forEach(function(q){
        q={n:c.n,s:q.s+p.s,e:q.e+p.s,f:q.f};
        if(c.o?(c.runs||[want]).some(function(w){return q.e>w.s&&q.s<w.e;})
          :want&&q.s<=want.s&&q.e>=want.s) l.push(q);
      });
    });
    if(c.o) return {l:l,at:c.o};
    if(!want) return {l:[],at:null};
    /* a caret: the highlight it is in, or its word */
    if(l.length) return {l:[l[0]],at:{s:l[0].s,e:l[0].e}};
    return {l:[],at:fmpWord(c)};
  }
  function fmhShown(){var l=fmhNow().fmh.l;return l.length?l[0].f:null;}
  /* ---- Changing it ----
     fn(the highlight there, or null) is the one there should be. `all`: of
     words that have none too; `as`: the words' colour as fn says (hlsLive) */
  function fmhSet(fn,commit,all,as){
    var c=fmhNow(),at=c.fmh.at;
    if(c.set){
      if(!at||at.e<=at.s){toast('Highlight some words first');return;}
      var run=all?fn:function(f){return f?fn(f):null;};
      if(c.el) fmpLive(c,function(el){edOneStep(el,function(){
        (c.runs||[at]).forEach(function(q){
          hlsLive(el,q,run,c.o||c.at,as);});});},commit);
      else fmtApply(function(a){if(a===c.a) hlsStored(a,c.s,c.n,at,run,as);},
        commit===false);
    } else fmtApply(fmhMut(fn,all,as),commit===false);
    if(commit===false) return;
    /* the next words highlighted from the ribbon take this style */
    var f=fmhShown();
    if(f&&!hlsThin(f)) hlsNext=fmhStyle(f);
  }
  function fmhMut(fn,all,as){
    var c=fmhNow();
    return function(a){
      if(!fmhCan(a)) return;
      if(c.set){
        if(a===c.a&&c.fmh.at) hlsStored(a,c.s,c.n,c.fmh.at,function(f){
          return f||all?fn(f):null;},as);
        return;
      }
      var ps=textPages(a),has=function(pg){
        return String(pg.h||'').indexOf('data-hl')>=0;},none=!ps.some(has);
      ps.forEach(function(pg,n){
        if(!has(pg)&&!(all&&none)) return;
        hlsStored(a,c.s,n,{s:0,e:1e9},function(f){
          return f||(all&&none)?fn(f):null;},as);
      });
    };
  }
  /* the style without its colours */
  function fmhStyle(f){
    var o={},q;
    for(q in f) if(!/^[coi]$/.test(q)) o[q]=f[q];
    return o;
  }
  /* A look put on a highlight, which keeps its colour. Between a line and a
     marker the colour it came with goes too: a marker's yellow is hardly
     seen as a line, and a line's strong colour hides the words. So does
     the strength of one behind part of the words, which was for them
     (hlsSeen). */
  function fmhDress(k,f){
    var o={},q,thin=hlsThin(k),c=f&&f.c;
    for(q in k) o[q]=k[q];
    if(!c) c=thin?'@accent':HL_MARKS[0][0];
    else if(thin&&!hlsThin(f)&&fmpNamed(HL_MARKS,c)) c='@accent';
    else if(!thin&&hlsThin(f)&&c==='@accent') c=HL_MARKS[0][0];
    o.c=c;
    if(f&&f.o!=null&&(hlsThin(f)||hlsWhole(f))) o.o=f.o;
    if(f&&f.i) o.i=f.i;
    return o;
  }
  function fmhIs(k,f){
    if(!k||!f) return !k&&!f;
    return k.k?k.k===f.k
      :JSON.stringify(fmhStyle(hlsOf(k)))===JSON.stringify(fmhStyle(f));
  }
  /* ---- The section ---- */
  function fmhOn(c){
    return fmhCan(c.a)&&(!!c.el||textPages(c.a).some(function(p){
      return !!p.t.trim();}));
  }
  function fmhLit(){return fmhNow().fmh.l.length>0;}
  function fmhSig(){
    var c=fmhNow(),f=fmhShown();
    return [f?'1'+(f.k||''):'0',f&&hlsThin(f)?1:0,
      c.set?0:c.fmh.l.length].join();
  }
  function fmhBuild(host,c){
    var K=fmpKit(host,c),f=fmhShown();
    K.tiles(FMH_LOOKS.map(function(k){
      return {id:k.id,name:k.name,draw:fmhDraw(k.f),k:k};}),function(){
        var g=fmhShown(),hit='';
        FMH_LOOKS.some(function(k){
          if(!fmhIs(k.f,g)) return false;
          hit=k.id;return true;});
        return hit;
      },function(id,x){
        fmhSet(function(g){return x.k.f?fmhDress(x.k.f,g):null;},true,true);
      },'Highlight style');
    if(!f) return;
    var n=c.set?1:fmhNow().fmh.l.length;
    if(n>1) K.add('div','fmp-note').textContent=
      'All '+n+' highlights in this box change together';
    fmhColourRows(K,hlsThin(f));
    fmhSizeRows(K,f);
    var b=K.row();
    K.btn(b,'Use on every highlight',fmhEverywhere,{icon:'inherit',
      title:'Give every highlight in this file this style. Each keeps its colour'});
  }
  /* a word with the look on it, on the page's own colours */
  function fmhDraw(k){
    return function(into){
      into.className+=' fmh-pic';
      var w=document.createElement('span');
      w.textContent='Words';
      if(k){
        var f=hlsOf(fmhDress(k,null));
        hlsPut(w,f);
        if(hlsAttr(f)) hlsDraw(w,f);
      }
      into.appendChild(w);
    };
  }
  function fmhColourRows(K,thin){
    function put(v){return function(f){return hlsAgain(f,v);};}
    K.colour({head:'Highlight colour',from:HL_MARKS[0][0],names:HL_MARKS,
      get:function(){var f=fmhShown();return f?f.c:'';},
      set:function(v){fmhSet(put(v));},
      mut:function(v){return fmhMut(put(v));}});
    /* the marker's five, or for a line the presentation's strong colours */
    var g=K.add('div','fmh-sws');
    g.setAttribute('role','group');g.setAttribute('aria-label','Colours');
    (thin?['@accent','@warm','@lift','@calm','@ink'].map(function(c){
      return [c,TOKEN_LABELS[c.slice(1)]];}):HL_MARKS).forEach(function(m){
      var b=K.add('button','hl-sw',g);
      b.type='button';b.style.background=tokVal(m[0]);b.title=m[1];
      b.setAttribute('aria-label',m[1]);
      b.addEventListener('click',function(e){
        e.stopPropagation();fxSettle();fmhSet(put(m[0]));});
    });
    K.range({label:'Strength',aria:'How strong the colour is',min:0.1,max:1,
      step:0.05,unit:'%',words:'percent',tip:'How solid the colour is',
      show:function(v){return v*100;},read:function(n){return n/100;},
      get:function(){var f=fmhShown();return f&&f.o!=null?f.o:1;},
      put:fmhPut('o')});
    /* (a line is not behind the words) */
    if(!thin) K.colour({label:'Words on it',head:'Colour of the words on it',
      from:HLS_DARK,none:'As they are',auto:'As they are',
      names:[[HLS_DARK,'Dark'],[HLS_WHITE,'White']],
      noneTitle:'Leave the words the colour they have',
      get:function(){
        var f=fmhShown(),i=f&&f.i||'';
        return i==='own'?'':i;},
      set:function(v){fmhSet(ink(v),true,false,true);},
      mut:function(v){return fmhMut(ink(v),false,true);}});
    function ink(v){return function(f){
      return Object.assign({},f,{i:v||'own'});};}
  }
  function fmhPut(k){
    return function(v,commit){
      fmhSet(function(f){
        var o={},q;
        for(q in f) o[q]=f[q];
        o[k]=v;
        return o;
      },commit);
    };
  }
  /* only what the kind shown has */
  function fmhSizeRows(K,f){
    var d=HLS_KINDS[f.k||''],thin=hlsThin(f)&&!/^(box|hatch)$/.test(f.k||'');
    function one(k,label,min,max,step,tip,part,o){
      if(!(k in d)) return;
      K.range(Object.assign({label:label,min:min,max:max,step:step,unit:'%',
        words:'percent',tip:tip,
        show:part?function(v){return v*100;}:null,
        read:part?function(n){return n/100;}:null,
        get:function(){var g=fmhShown();return g?hlsAll(g)[k]:d[k];},
        put:fmhPut(k)},o||{}));
    }
    K.lab('Size and place');
    one('t',/^(box|hatch)$/.test(f.k||'')?'Height':'Thickness',1,thin?40:150,1,
      '100% is as tall as the letters',false,{most:160});
    one('y','Up or down',-20,130,1,
      '0% is the top of the letters, 100% under them');
    one('r','Past the words',0,0.8,0.01,
      'How far it goes on past each end, beside the size of the words',true,
      {most:1.5});
    one('n','Corners',0,100,1,'100% is fully round');
    one('s','Slant',-45,45,1,'How far the ends lean',false,
      {unit:'\u00b0',words:'degrees'});
    one('w','Line',1,20,1,'How thick the line is, beside the letters',false,
      {most:30});
    one('g',{dbl:'Gap',hatch:'Gap',wave:'Wave',dash:'Dash',dot:'Gap'}[f.k],
      0.05,1.2,0.01,{wave:'How long one wave is',dash:'How long one dash is'}
        [f.k]||'How far apart they are',true,{most:2});
  }
  /* every highlight of the file in this style, in the colour it has */
  function fmhEverywhere(){
    var f=fmhShown();
    if(!f) return;
    var c=fmhNow(),k=fmhStyle(f),whole={s:0,e:1e9};
    function put(g){return g?fmhDress(k,g):null;}
    var did=fmpEvery(c,function(a,s,n){
      if(fmhCan(a)&&textPage(a,n).h.indexOf('data-hl')>=0)
        hlsStored(a,s,n,whole,put);
    },function(el){hlsLive(el,whole,put,c.o||c.at);});
    if(!hlsThin(k)) hlsNext=k;
    toast('Every highlight has this style '+(did?'now':'already'));
  }
