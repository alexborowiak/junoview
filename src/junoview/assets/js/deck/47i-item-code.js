/* 47i-item-code.js: what the code of an equation's, a shape's and a text
   box's steps says.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- An equation, a shape and a text box, for steps() ----
     Their code is run, read and kept as a chart's is (47e). What is here is
     what it is given, and what it may answer.

       steps(eq)     is given the equation's LaTeX, in a string. A step is
                     LaTeX, or {tex, size, color, x, y, w, turn, opacity};
                     from Python, whatever a notebook shows as LaTeX will
                     do, such as an equation of SymPy's
       steps(shape)  is given {type, x, y, w, h, turn, fill, line, weight,
                     opacity, text, size, color, points, aspect}. A step is
                     any of those
       steps(box)    is given {text, size, color, x, y, w, turn, opacity,
                     fill, line, weight, aspect}. A step is any of those,
                     or words by themselves

     Places and sizes are percent of the slide, as in the code that moves an
     object (48g), and a line's weight and a text size are points, as in the
     ribbon. A value that comes back as it was given is the object's own,
     with what the code was not told of it: a gradient, a bold word. */
  var ICD_KEYS={
    equation:'tex size color x y w turn opacity seconds after'.split(' '),
    shape:('type points x y w h turn fill line weight opacity text size '
      +'color aspect seconds after').split(' '),
    text:('text size color x y w turn opacity fill line weight aspect '
      +'seconds after').split(' ')};
  function icdKeys(a){
    if(!isMaths(a)) return isShp(a)?ICD_KEYS.shape:ICD_KEYS.text;
    return !isShp(a)?ICD_KEYS.equation:ICD_KEYS.equation.concat(
      ['type','points','h','fill','line','weight','aspect']);
  }
  /* what the code may be told of the object */
  function icdTell(a){
    var t=a.k==='text',fp=fpOf(a),pg=pageOf(),line=t?a.bdc:a.color,
      rings=a.shape==='free'&&a.rings;
    if(t&&!isShp(a)&&!isMaths(a)) return {text:String(a.text||''),
      size:a.size?Math.round(sizePt(a.size,pg)*10)/10:null,
      color:chcHueName(a.color),x:+a.x||0,y:+a.y||0,w:+a.w||0,turn:+a.rot||0,
      opacity:a.op==null?1:+a.op,
      fill:!a.fill?null:chcHueName(a.fillc)||'tint',
      line:line==='none'?null:chcHueName(line),weight:swShow(swPt(a,pg)),
      aspect:+(pg.mm[0]/pg.mm[1]).toFixed(4)};
    return {type:a.shape||'rect',x:+a.x||0,y:+a.y||0,w:+a.w||0,
      h:+(t?a.fh:a.h)||0,turn:+a.rot||0,opacity:a.op==null?1:+a.op,
      fill:a.grad?'gradient':!a.fill?null
        :fp?(fp.k==='pat'?'pattern':'picture')
          :chcHueName(a.fillc)||'tint',
      line:line==='none'?null:chcHueName(line||defaultLine(a)),
      weight:swShow(swPt(a,pg)),
      text:t?String(a.text||''):'',
      size:t&&a.size?Math.round(sizePt(a.size,pg)*10)/10:null,
      color:t?chcHueName(a.color):null,
      points:rings?(rings.length===1?rings[0]:rings):null,
      aspect:+(pg.mm[0]/pg.mm[1]).toFixed(4),
      tex:isMaths(a)?eqUnwrap(a.text).tex:undefined};
  }
  /* the object's own keys behind one of those: `t`, one with words in it
     (stpKind) */
  function icdRaw(k,t){
    return {type:['shape','adj','rings'],x:['x'],y:['y'],w:['w'],
      h:[t?'fh':'h'],turn:['rot'],opacity:['op'],
      fill:['fill','fillc','grad','fp'],line:[t?'bdc':'color'],
      weight:[t?'bw':'sw'],size:t?['size']:[],color:t?['color']:[]}[k];
  }

  /* ---- What it answered (pure: tests/test_item_code.py) ----
     One step in full, out of the one before it and what is said of it.
     `_box` and `_pts` are not a file's: the box as the code has it, and its
     outline in that, where the object's own box is larger (icdRings). */
  function icdNext(was,st,base,given){
    var eq=isMaths(base),shp=isShp(base),all=icdTell(base),
      keys=icdKeys(base),v={};
    if((eq||!shp)&&/^(string|number)$/.test(typeof st))
      st=eq?{tex:st}:{text:st};
    if(!st||typeof st!=='object'||Array.isArray(st))
      throw new Error('this is '+JSON.stringify(st)+', not '+(eq
        ?'LaTeX such as "x = 3"':shp?'a shape such as {type: "circle"}'
          :'words such as "And then this"'));
    Object.keys(st).forEach(function(k){
      if(keys.indexOf(k)<0) throw new Error('"'+k+'" is not something '
        +chcKind(base).a+' has. It can have '+keys.filter(function(q){
          return q!=='aspect';}).join(', '));});
    if(typeof given==='string') all.tex=given; else if(given) all=given;
    STP_KEYS.forEach(function(k){if(was[k]!=null) v[k]=was[k];});
    if(was._box){
      Object.assign(v,was._box);
      v._pts=was._pts;
    }
    function has(k){return st[k]!==undefined;}
    function own(k){return chsSame(st[k],all[k]);}
    function none(x){return x==null||x===false||x==='none';}
    function num(k,most){
      var n=chcNum(st[k]);
      if(n==null) throw new Error(k+' is not a number: '
        +JSON.stringify(st[k]));
      if(Math.abs(n)>most) throw new Error(k+' is '+n
        +'. Places and sizes are percent of the slide');
      return +n.toFixed(2);
    }
    /* as the object has it, by itself */
    function back(k){
      var b={},t=v.k==='text';
      STP_KEYS.forEach(function(q){if(base[q]!=null) b[q]=base[q];});
      if(b.k!==v.k) (t?shpWords:shpBare)(b);
      icdRaw(k,t).forEach(function(q){
        if(b[q]==null) delete v[q]; else v[q]=b[q];});
    }
    /* ...or as `put` makes it */
    function take(k,put){
      if(has(k)) if(own(k)) back(k); else put(st[k],v.k==='text');}
    if(eq){
      if(has('tex')){
        v.text=own('tex')?base.text
          :eqWrap(icdTex(st.tex),eqUnwrap(was.text).display);
        delete v.html;
      }
    } else if(has('text')){
      if(shp) icdWords(v,st.text,own('text')?base:null);
      else {
        var said=String(st.text==null?'':st.text);
        if(own('text')&&base.html!=null) v.html=base.html;
        else if(said!==v.text||own('text')) delete v.html;
        v.text=said;
      }
    }
    take('type',function(t){
      if(t==='free'&&st.points) return;
      var id=icdType(t);
      if(v.k==='text'&&(SHAPE_GLYPH[id]||lineIcon(id)))
        throw new Error('a "'+t+'" has no room for words');
      if(id==='rect'&&v.k==='rect') delete v.shape; else v.shape=id;
      delete v.adj;delete v.rings;delete v._pts;
    });
    ['x','y','w','h'].forEach(function(k){
      take(k,function(_,t){
        var n=num(k,1000);
        v[k==='h'&&t?'fh':k]=/[wh]/.test(k)?Math.max(0.1,n):n;});});
    take('turn',function(){v.rot=num('turn',1e6);});
    take('opacity',function(){
      v.op=Math.max(0,Math.min(1,num('opacity',1e6)));});
    take('fill',function(c){
      delete v.fillc;delete v.grad;delete v.fp;
      v.fill=none(c)?0:1;
      if(v.fill&&c!=='tint') v.fillc=chcHue(String(c));
    });
    take('line',function(c,t){
      v[t?'bdc':'color']=none(c)?'none':chcHue(String(c));});
    take('weight',function(_,t){
      v[t?'bw':'sw']=+ptToSw(Math.max(0.1,Math.min(72,num('weight',1e6))))
        .toFixed(2);});
    ['size','color'].forEach(function(k){
      take(k,function(x,t){
        if(!t) throw new Error(k+' is of its words, and this shape has none'
          +(k==='color'?'. It has a fill and a line':''));
        if(k==='size') v.size=+sizeClamp(ptSize(num(k,1e6))).toFixed(3);
        else if(none(x)) delete v.color;
        else v.color=chcHue(String(x));
      });});
    if(has('points')&&st.points){
      if(!own('points')) v._pts=st.points;
      else if(!has('type')||own('type')){back('type');delete v._pts;}
    }
    if(v._pts){
      var h=v.k==='text'?'fh':'h';
      v._box={x:v.x,y:v.y,w:v.w};v._box[h]=v[h];
      v.shape='free';delete v.adj;
      v.rings=icdRings(v,h,v._pts,all.aspect||1);
    }
    return v;
  }
  /* A shape is given words, or loses them. `as`: the object, when they are
     its own */
  function icdWords(v,words,as){
    words=words==null?'':String(words);
    if(!words.trim()){shpBare(v);return;}
    if(v.k!=='text'&&!shpWords(v))
      throw new Error('this shape has no room for words');
    if(as||v.text!==words) delete v.html;
    if(as&&as.html!=null) v.html=as.html;
    v.text=words;
  }
  /* The presentation's colours, which LaTeX knows nothing of, as numbers:
     \textcolor{accent}{x}. (MathJax has the names a browser has.) */
  var ICD_INKS={accent:1,ink:1,quiet:1,warm:1,lift:1,calm:1};
  function icdInk(c){return knobHex(c);}
  /* LaTeX as an equation keeps it, without the dollars and the style that a
     notebook puts round it. A command whose backslash was read as part of a
     letter ("\frac" in quotes is a form feed and "rac") is one to tell of:
     what is left of it would only look odd. LaTeX may be written over several
     lines, and one of them may well begin with a u, an e or, after a tab, an
     o, so those are told by what comes before them. */
  function icdTex(t){
    t=String(t==null?'':t);
    var x=eqUnwrap(t).tex.replace(/^\\displaystyle(?![a-zA-Z])\s*/,'').trim()
      .replace(/(\\(?:text)?color\s*\{)(\w+)(?=\})/g,function(m,a,c){
        return ICD_INKS[c]?a+icdInk(c):m;});
    var m=/([\x07\b\v\f])([a-z]*)/.exec(t)
      ||/(\t)(heta|imes|ext\w*|an|au|ilde|op)\b/.exec(t)
      ||/(\r)(ight\w*|ho|angle|m)\b/.exec(t)||/(\n)(eq|abla|ot)\b/.exec(t)
      ||/[^\s\\] (\n)(e|u)\b/.exec(t)||/[^\n\t](\t)(o)\b/.exec(t);
    if(m){
      var w='abtnvfr'.charAt('\x07\b\t\n\v\f\r'.indexOf(m[1]))+m[2];
      throw new Error('"\\'+w+'" lost its backslash. In quotes write "\\\\'+w
        +'", or put String.raw (JavaScript) or r (Python) before them');
    }
    if(!x) throw new Error('it has no LaTeX');
    return x;
  }
  /* the shape a name is of: as the gallery has it, as a file has it, or an
     everyday word for it */
  var ICD_TYPES={circle:'ellipse',oval:'ellipse',square:'rect',
    rounded:'roundRect',ring:'donut',cylinder:'can',speech:'wedgeRectCallout'};
  function icdType(t){
    function bare(x){return String(x).toLowerCase().replace(/[^a-z0-9]/g,'');}
    function has(o){return Object.prototype.hasOwnProperty.call(o,q)&&o[q];}
    if(lineIcon(t)) return String(t);
    var q=t==null?'':bare(t),ids=shpIds();
    var hit=q&&(has(ICD_TYPES)||has(SHP_OLD)||ids.filter(function(id){
      return bare(id)===q;})[0]||ids.filter(function(id){
      return bare(shpNameOf(id))===q;})[0]);
    if(!hit) throw new Error('there is no shape called '+JSON.stringify(t)
      +'. The names are the ones in the shape gallery, such as "circle", '
      +'"star" or "right arrow"');
    return hit;
  }
  /* An outline's points as a shape has them: fractions of its box, which is
     made larger to hold any that are outside it. A box turns about its
     middle, so where the new one is depends on the turn. `asp`: the
     slide's width over its height. */
  function icdRings(v,h,pts,asp){
    var many=Array.isArray(pts)&&Array.isArray(pts[0])
      &&Array.isArray(pts[0][0]),lo=[0,0],hi=[1,1];
    var rs=(many?pts:[pts]).map(function(r){
      if(!Array.isArray(r)||r.length<3) throw new Error('points is a list '
        +'of three or more [x, y], or several of those');
      return r.map(function(p,i){
        if(!Array.isArray(p)||chcNum(p[0])==null||chcNum(p[1])==null)
          throw new Error('points has '+JSON.stringify(p)+' at place '+(i+1)
            +', not [x, y]');
        [0,1].forEach(function(e){
          lo[e]=Math.min(lo[e],p[e]);hi[e]=Math.max(hi[e],p[e]);});
        return p;});});
    var W=hi[0]-lo[0],H=hi[1]-lo[1];
    if(W>1||H>1){
      var c=(+v.rot||0)*Math.PI/180,x=(lo[0]+W/2-0.5)*v.w*asp,
        y=(lo[1]+H/2-0.5)*v[h];
      if(v.flipH) x=-x;
      if(v.flipV) y=-y;
      x=[v.x+v.w/2+(x*Math.cos(c)-y*Math.sin(c))/asp,
        v.y+v[h]/2+x*Math.sin(c)+y*Math.cos(c)];
      v.w=+(v.w*W).toFixed(3);v[h]=+(v[h]*H).toFixed(3);
      v.x=+(x[0]-v.w/2).toFixed(3);v.y=+(x[1]-v[h]/2).toFixed(3);
    }
    return rs.map(function(r){return r.map(function(p){
      return [+((p[0]-lo[0])/W).toFixed(4),+((p[1]-lo[1])/H).toFixed(4)];
    });});
  }

  /* ---- The kinds (chcKind) ---- */
  var ICD_EQ={one:'equation',a:'an equation',all:'equations',tex:1,bare:1,
    give:function(a){return icdTell(a).tex;},next:icdNext,
    ways:function(){return WAY_EQ;},
    sorts:[['this','This equation'],['example','Others to start from',
      'These put another equation in its place, for you to change.']],
    size:function(v){return String(v.text||'').length;},
    hint:['function steps(eq) { return [eq, \'x = 3\']; }',
      'def steps(eq): return [eq, "x = 3"]'],
    ref:'<code>eq</code> is this equation as LaTeX. Each one is LaTeX too, '
      +'or has any of <code>tex</code>, <code>size</code> (points), '
      +'<code>color</code>, <code>x</code>, <code>y</code>, <code>w</code> '
      +'(percent of the slide), <code>turn</code> (degrees) and '
      +'<code>opacity</code>. In Python an equation made with SymPy will do '
      +'as it is.'};
  var ICD_TXT={one:'text box',a:'a text box',all:'texts',bare:1,
    give:icdTell,next:icdNext,ways:function(){return WAY_TXT;},
    sorts:[['this','These words']],
    size:function(v){return String(v.text||'').length;},
    hint:['function steps(box) { return [box, \'Other words\']; }',
      'def steps(box): return [box, "Other words"]'],
    ref:'<code>box.text</code> has its words. Each step is words too, or has '
      +'any of <code>text</code>, <code>size</code> (points), '
      +'<code>color</code>, <code>x</code>, <code>y</code>, <code>w</code> '
      +'(percent of the slide), <code>turn</code> (degrees), '
      +'<code>opacity</code>, <code>fill</code>, <code>line</code> and '
      +'<code>weight</code> (points). Words that are in both steps go from '
      +'their old place to their new one.'};
  var ICD_SHP={one:'shape',a:'a shape',all:'shapes',
    give:icdTell,next:icdNext,ways:function(){return WAY_SHP;},
    sorts:[['this','This shape'],['formula','Outlines from a formula']],
    size:function(v){return (v.rings||[]).reduce(function(n,r){
      return n+2*r.length;},8);},
    hint:['function steps(shape) { return [shape, { type: \'circle\' }]; }',
      'def steps(shape): return [shape, dict(type="circle")]'],
    ref:'A shape has any of <code>type</code> (its name in the gallery), '
      +'<code>x</code>, <code>y</code>, <code>w</code>, <code>h</code> '
      +'(percent of the slide), <code>turn</code> (degrees), '
      +'<code>fill</code>, <code>line</code>, <code>weight</code> (points), '
      +'<code>opacity</code>, <code>text</code> with its <code>size</code> '
      +'and <code>color</code>, and <code>points</code>, an outline of its '
      +'own as a list of <code>[x, y]</code>, from <code>[0, 0]</code> at '
      +'the top left of its box to <code>[1, 1]</code>. '
      +'<code>shape.aspect</code> is the slide\u2019s width over its '
      +'height.'};
