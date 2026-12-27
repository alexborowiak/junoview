/* 47j-ways.js: the ways an object may change, to pick from: which of them
   one can have, and what each would make of it.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- A way to change ----
     Steps that are written already (47e). In the gallery (47m) each plays
     on the object itself, and the one that is picked has sliders where the
     steps are. A kind of object has a list of them, K.ways() (47k, 47l), of

       [id, name, sort, needs, what it does, [JavaScript], [Python]]

     The two are the same steps and have the same sliders (48k) in the same
     order, so going from one language to the other keeps them. `needs` are
     words of WAY_NEEDS, what the object must have for it to be of any use.
     The last of a list, `own`, is the least there can be, to write one's own
     from: it is not in the gallery as a picture. */
  function wayEg(K,id){
    return K.ways().filter(function(g){return g[0]===id;})[0]||null;}
  function waySrc(g,lang){return g[lang==='python'?6:5].join('\n');}
  /* the way that some code is, but for where its sliders are */
  function wayIs(src,lang,K){
    return K.ways().filter(function(g){
      return knobsLike(src,waySrc(g,lang),lang);})[0]||null;
  }
  /* The way an object's steps were made in, which it stays when its code has
     been changed since. Null for steps made by hand, or by code that came
     from nowhere here. */
  function wayOf(a){
    var g=a&&a.gen,K=g&&chcKind(a);
    return g?g.eg&&wayEg(K,g.eg)||wayIs(g.src,g.lang,K):null;
  }

  /* ---- Which are of use (pure: tests/test_ways.py) ----
     Of `q`, what steps() would be given, and the words for it: with this,
     there would be more to pick from. */
  function wayNums(q){           /* every number of a chart, but for gaps */
    return Object.keys(q.y).reduce(function(l,n){return l.concat(q.y[n]);},[])
      .filter(function(v){return v!=null;});}
  var WAY_NEEDS={
    plain:[function(q){return !/^(hist|box)$/.test(q.type)&&q.x.length>1;},
      'two or more categories'],
    two:[function(q){return Object.keys(q.y).length>1;},
      'two or more series'],
    bars:[function(q){return /^(h?bar|pie|doughnut)$/.test(q.type)
        &&q.x.length>1;},'bars or slices'],
    axes:[function(q){return !!q.yaxis;},'an axis'],
    sums:[function(q){return !!q.yaxis&&q.x.length>1;},
      'an axis and two or more categories'],
    pile:[function(q){return /^(h?bar|area|line)$/.test(q.type)
        &&Math.min.apply(null,wayNums(q))>=0;},
      'bars, areas or lines, and nothing below zero'],
    mean:[function(q){return /^(bar|line|scatter|area)$/.test(q.type)
        &&Object.keys(q.y).length===1&&q.x.length>2;},
      'one series of three or more numbers'],
    many:[function(q){return !!q.yaxis&&q.x.length>7;},
      'eight or more categories'],
    err:[function(q){return Object.keys(q.errors).length>0;},'error bars'],
    race:[function(q){return !/^(hist|box|waterfall)$/.test(q.type)
        &&q.x.length>(Object.keys(q.y).length>1?1:2)
        &&Math.min.apply(null,wayNums(q))>=0;},
      'three or more numbers, none below zero'],
    digits:[function(q){return /\d/.test(q.text);},
      'a number in its words']};
  /* the first thing one asks for that is not there, or '' */
  function wayLacks(g,q){
    return g[3].split(' ').filter(function(w){
      return WAY_NEEDS[w]&&!WAY_NEEDS[w][0](q);})[0]||'';}
  /* those that can be tried */
  function wayFor(K,q){
    return K.ways().filter(function(g){return g[2]&&!wayLacks(g,q);});}
  /* the others, by what the object would need, in a sentence */
  function wayMore(K,q){
    var by=[],at={};
    K.ways().forEach(function(g){
      var w=g[2]&&wayLacks(g,q);
      if(!w) return;
      if(!at[w]) by.push(at[w]=[WAY_NEEDS[w][1],[]]);
      at[w][1].push('\u201c'+g[1]+'\u201d');
    });
    return by.length?'There are more: '+by.map(function(b){
      var l=b[1];
      return 'with '+b[0]+', '+(l.length>1?l.slice(0,-1).join(', ')+' and '
        :'')+l[l.length-1];}).join('; ')+'.':'';
  }

  /* ---- Values that only the object can say ----
     A slider whose own value would say nothing of this object starts where
     this puts it: {way: function(what steps() is given) -> {slider: value}},
     by its name in the JavaScript. */
  var WAY_LETTERS=/\\(?:begin|end|text|mathrm|operatorname)\{.*?\}|\\[a-zA-Z]+|[a-zA-Z]/g,
    WAY_GREEK=new RegExp('^\\\\(alpha|beta|gamma|delta|epsilon|theta|lambda'
      +'|mu|nu|omega|phi|rho|sigma|tau)$');
  /* the letters of some LaTeX that stand for numbers */
  function wayLetters(t){
    return (String(t).match(WAY_LETTERS)||[]).filter(function(w,i,l){
      return (w.length===1&&!/[edi]/.test(w)||WAY_GREEK.test(w))
        &&l.indexOf(w)===i;}).map(function(w){return w.replace('\\','');});
  }
  var WAY_FILL={
    /* another type than the one it has; a ring has room for one series */
    turn:function(q){
      var now={line:'line',bar:'bar',hbar:'across',area:'area',pie:'pie',
        doughnut:'ring',scatter:'points'}[q.type],
        l=(Object.keys(q.y).length>1?['line','area','bar']
          :['line','ring','bar']).filter(function(t){return t!==now;});
      return {then:l[0],last:l[1]};
    },
    /* the largest one, which is what is seen to change */
    whatif:function(q){
      var ys=q.y[Object.keys(q.y)[0]]||[],at=0;
      ys.forEach(function(v,i){if(v>ys[at]) at=i;});
      return {which:at+1};
    },
    /* a number for each letter; for those on the other side, where one is
       all there is on one side */
    numbers:function(eq){
      var s=String(eq).split('='),l=wayLetters(eq);
      if(s.length===2) s.forEach(function(q,i){
        var other=wayLetters(s[1-i]);
        if(wayLetters(q).length<2&&other.length&&other.length<l.length)
          l=other;});
      return l.length?{values:l.slice(0,5).map(function(w,i){
        return w+' = '+(i+2);}).join(', ')}:{};
    }};
  /* its code in this language, for this object */
  function wayCode(g,lang,q){
    var js=waySrc(g,'javascript'),v=WAY_FILL[g[0]]?WAY_FILL[g[0]](q):{};
    Object.keys(v).forEach(function(k){js=knobSet(js,'javascript',k,v[k]);});
    return lang==='python'?knobsCarry(js,'javascript',waySrc(g,lang),lang):js;
  }

  /* ---- All of them at once ----
     The gallery shows what each would do, so each is run on the object, in
     the sandbox, in one program: every one in a function of its own, with
     its answer on a line of its own. One that this object is not for
     answers nothing, or that nothing changes. */
  function wayProgram(K,list,q){
    return 'Promise.all([\n'+list.map(function(g){
      return 'function(){\n'+wayCode(g,'javascript',q)+'\nreturn '
        +chcAsk('javascript',q,K,wayMark(g))+'\n}';}).join(',\n')
      +'].map(function(f){return Promise.resolve().then(f)'
      +'.catch(function(){});})).then(function(){});';
  }
  function wayMark(g){return CHC_MARK+g[0]+':';}
  /* {id: the object with those steps}, of the ones that do something */
  function wayRead(out,list,a,q){
    var got={},lines=String(out||'').split('\n');
    list.forEach(function(g){
      var m=wayMark(g);
      lines.forEach(function(l){
        if(l.indexOf(m)!==0) return;
        try{
          var b=wayBare(a);
          chcPut(b,chcRead(JSON.parse(l.slice(m.length)),wayBare(a),q));
          if(wayMoves(b)) got[g[0]]=b;
        }catch(e){}
      });
    });
    return got;
  }
  /* the object by itself, with no steps and nothing of when it comes */
  function wayBare(a){
    var b=deep(stpBare(a));
    STP_STILL.concat(['states','gen','ref']).forEach(function(q){
      delete b[q];});
    return b;
  }
  /* is there a click, or a start, that makes it anything else? */
  function wayMoves(a){
    var all=chsAll(a).slice(chsFirst(a)),keys=chsKeys(a);
    return chsGroups(a).length>0&&all.some(function(v,i){
      return i&&keys.some(function(k){return !chsSame(v[k],all[i-1][k]);});});
  }
  /* A chart with no more in it than a small picture can show, so that all of
     them can play side by side: the first few series, and of many categories
     every so many */
  function wayThin(a){
    var b=wayBare(a);
    if(b.k!=='chart') return b;
    var n=Math.max.apply(null,[(b.cats||[]).length].concat(
        (b.series||[]).map(function(se){return ((se&&se.ys)||[]).length;}))),
      most=chartRaw(b.ct||'bar')?300:24,by=Math.ceil(n/most);
    function few(l){
      return by>1&&Array.isArray(l)?l.filter(function(_,i){return i%by===0;})
        :l;}
    b.cats=few(b.cats);
    b.series=(b.series||[]).slice(0,6);
    b.series.forEach(function(se){
      if(!se) return;
      ['ys','err','tot'].forEach(function(k){if(se[k]) se[k]=few(se[k]);});
      if(se.band) se.band={lo:few(se.band.lo),hi:few(se.band.hi)};
    });
    return b;
  }
  /* Run them on this object: a promise of {id: the object as it would be}.
     A computer that is asked again for the same object has it still. */
  var wayHad=null;
  function wayTry(a){
    var K=chcKind(a),b=wayThin(a),key=JSON.stringify(b)
      +'|'+chartPalette().join();
    if(wayHad&&wayHad.key===key) return wayHad.p;
    var q=K.give(b),list=wayFor(K,q);
    var had=wayHad={key:key,p:cbRunCode('javascript',wayProgram(K,list,q),
      null,'').done.then(function(r){
        var got=wayRead(r.out,list,b,q);
        if(!r.ok&&!Object.keys(got).length&&wayHad===had) wayHad=null;
        return got;
      })};
    return had.p;
  }
