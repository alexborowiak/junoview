/* 47i-item-code.js: what the code of an equation's and a shape's steps says.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- An equation and a shape, for steps() ----
     Their code is run, read and kept as a chart's is (47e). What is here is
     what it is given, and what it may answer.

       steps(eq)     is given the equation's LaTeX, in a string. A step is
                     LaTeX, or {tex, size, color, x, y, w, turn, opacity};
                     from Python, whatever a notebook shows as LaTeX will
                     do, such as an equation of SymPy's
       steps(shape)  is given {type, x, y, w, h, turn, fill, line, weight,
                     opacity, text, size, color, points, aspect}. A step is
                     any of those

     Places and sizes are percent of the slide, as in the code that moves an
     object (48g), and a line's weight and a text size are points, as in the
     ribbon. A value that comes back as it was given is the object's own,
     with what the code was not told of it: a gradient, a bold word. */
  var ICD_KEYS={
    equation:'tex size color x y w turn opacity seconds after'.split(' '),
    shape:('type points x y w h turn fill line weight opacity text size '
      +'color aspect seconds after').split(' ')};
  function icdKeys(a){
    if(!isMaths(a)) return ICD_KEYS.shape;
    return !isShp(a)?ICD_KEYS.equation:ICD_KEYS.equation.concat(
      ['type','points','h','fill','line','weight','aspect']);
  }
  /* what the code may be told of the object */
  function icdTell(a){
    var t=a.k==='text',fp=fpOf(a),pg=pageOf(),line=t?a.bdc:a.color,
      rings=a.shape==='free'&&a.rings;
    function hue(c){return c?String(c).replace(/^@/,''):null;}
    return {type:a.shape||'rect',x:+a.x||0,y:+a.y||0,w:+a.w||0,
      h:+(t?a.fh:a.h)||0,turn:+a.rot||0,opacity:a.op==null?1:+a.op,
      fill:a.grad?'gradient':!a.fill?null
        :fp?(fp.k==='pat'?'pattern':'picture'):hue(a.fillc)||'tint',
      line:line==='none'?null:hue(line||defaultLine(a)),
      weight:swShow(swPt(a,pg)),
      text:t?String(a.text||''):'',
      size:t&&a.size?Math.round(sizePt(a.size,pg)*10)/10:null,
      color:t?hue(a.color):null,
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
    var eq=isMaths(base),all=icdTell(base),keys=icdKeys(base),v={};
    if(eq&&/^(string|number)$/.test(typeof st)) st={tex:st};
    if(!st||typeof st!=='object'||Array.isArray(st))
      throw new Error('this is '+JSON.stringify(st)+', not '+(eq
        ?'LaTeX such as "x = 3"':'a shape such as {type: "circle"}'));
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
    } else if(has('text')) icdWords(v,st.text,own('text')?base:null);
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
  /* LaTeX as an equation keeps it, without the dollars and the style that a
     notebook puts round it. A command whose backslash was read as part of a
     letter ("\frac" in quotes is a form feed and "rac") is one to tell of:
     what is left of it would only look odd. LaTeX may be written over several
     lines, and one of them may well begin with a u, an e or, after a tab, an
     o, so those are told by what comes before them. */
  function icdTex(t){
    t=String(t==null?'':t);
    var x=eqUnwrap(t).tex.replace(/^\\displaystyle(?![a-zA-Z])\s*/,'').trim();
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

  /* ---- Examples to start from ----
     [id, name, what it does, JavaScript, Python], as CHC_EG */
  var ICD_EG_EQ=[
    ['lines','Line by line','One line after another, a click at a time',
     ['// The equations it goes through: how it arrives, then one a click.',
      '// eq is the equation it is now, as LaTeX.',
      'function steps(eq) {',
      '  return [',
      '    \'2x + 4 = 10\',',
      '    \'2x = 10 - 4\',',
      '    \'2x = 6\',',
      '    \'x = 3\'',
      '  ];','}'],
     ['# The equations it goes through: how it arrives, then one a click.',
      '# eq is the equation it is now, as LaTeX.',
      'def steps(eq):',
      '    return [',
      '        "2x + 4 = 10",',
      '        "2x = 10 - 4",',
      '        "2x = 6",',
      '        "x = 3",',
      '    ]']],
    ['solve','Solve','A quadratic, solved by completing the square',
     ['function steps(eq) {',
      '  // String.raw keeps the backslashes of LaTeX as they are',
      '  const tex = String.raw;',
      '  return [',
      '    tex`ax^2 + bx + c = 0`,',
      '    tex`x^2 + \\frac{b}{a}x = -\\frac{c}{a}`,',
      '    tex`\\left(x + \\frac{b}{2a}\\right)^2 = \\frac{b^2 - 4ac}{4a^2}`,',
      '    tex`x = \\frac{-b \\pm \\sqrt{b^2 - 4ac}}{2a}`',
      '  ];','}'],
     ['def steps(eq):',
      '    # the r keeps the backslashes of LaTeX as they are',
      '    return [',
      '        r"ax^2 + bx + c = 0",',
      '        r"x^2 + \\frac{b}{a}x = -\\frac{c}{a}",',
      '        r"\\left(x + \\frac{b}{2a}\\right)^2 = \\frac{b^2 - 4ac}{4a^2}",',
      '        r"x = \\frac{-b \\pm \\sqrt{b^2 - 4ac}}{2a}",',
      '    ]']],
    ['expand','Multiply out','(a + b) to a higher and higher power',
     ['function steps(eq) {',
      '  const power = (a, n) => n === 0 ? \'\' : n === 1 ? a : `${a}^{${n}}`;',
      '  const line = n => {',
      '    const terms = [];',
      '    for (let k = 0, times = 1; k <= n; k++) {',
      '      terms.push((times > 1 ? times : \'\')',
      '        + power(\'a\', n - k) + power(\'b\', k));',
      '      times = times * (n - k) / (k + 1);',
      '    }',
      '    return `(a + b)^{${n}} = ${terms.join(\' + \')}`;',
      '  };',
      '  return [1, 2, 3, 4, 5].map(line);','}'],
     ['from math import comb','',
      'def steps(eq):',
      '    def power(a, n):',
      '        return "" if n == 0 else a if n == 1 else f"{a}^{{{n}}}"','',
      '    def line(n):',
      '        terms = [(str(comb(n, k)) if 0 < k < n else "")',
      '                 + power("a", n - k) + power("b", k)',
      '                 for k in range(n + 1)]',
      '        return f"(a + b)^{{{n}}} = " + " + ".join(terms)','',
      '    return [line(n) for n in (1, 2, 3, 4, 5)]']],
    ['count','Count up','A limit, as its n grows on one click',
     ['function steps(eq) {',
      '  const tex = String.raw;',
      '  const at = n => tex`\\left(1 + \\frac{1}{${n}}\\right)^{${n}} = `',
      '    + ((1 + 1 / n) ** n).toFixed(4);',
      '  // a list inside the list plays through on one click',
      '  return [at(1), [2, 5, 10, 100, 1000, 100000].map(at)];','}'],
     ['def steps(eq):',
      '    def at(n):',
      '        return (rf"\\left(1 + \\frac{{1}}{{{n}}}\\right)^{{{n}}} = "',
      '                f"{(1 + 1 / n) ** n:.4f}")','',
      '    # a list inside the list plays through on one click',
      '    return [at(1), [at(n) for n in (2, 5, 10, 100, 1000, 100000)]]']],
    ['colour','In colour','Each letter of this equation, one after another',
     ['function steps(eq) {',
      '  // its letters, but not the ones in the name of a command',
      '  const part = /\\\\(?:begin|end|text|mathrm)\\{.*?\\}|\\\\[a-z]+|[a-z]/gi;',
      '  const letters = new Set((eq.match(part) || [])',
      '    .filter(w => w.length === 1));',
      '  const lit = one => eq.replace(part,',
      '    w => w === one ? `\\\\textcolor{#d0506b}{${w}}` : w);',
      '  return [eq, ...[...letters].map(lit), eq];','}'],
     ['import re','',
      'def steps(eq):',
      '    # its letters, but not the ones in the name of a command',
      '    part = re.compile(r"\\\\(?:begin|end|text|mathrm)\\{.*?\\}"',
      '                      r"|\\\\[a-zA-Z]+|[a-zA-Z]")',
      '    letters = dict.fromkeys(',
      '        w for w in part.findall(eq) if len(w) == 1)','',
      '    def lit(one):',
      '        red = rf"\\textcolor{{#d0506b}}{{{one}}}"',
      '        return part.sub(',
      '            lambda m: red if m[0] == one else m[0], eq)','',
      '    return [eq, *map(lit, letters), eq]']]];
  var ICD_EG_SHP=[
    ['types','Other shapes','Another shape on each click',
     ['// The shapes it goes through: how it arrives, then one a click.',
      '// What a shape leaves out is as it was in the one before.',
      'function steps(shape) {',
      '  return [',
      '    shape,',
      '    { type: \'circle\' },',
      '    { type: \'star\', turn: 36 },',
      '    { type: \'heart\', turn: 0 }',
      '  ];','}'],
     ['# The shapes it goes through: how it arrives, then one a click.',
      '# What a shape leaves out is as it was in the one before.',
      'def steps(shape):',
      '    return [',
      '        shape,',
      '        dict(type="circle"),',
      '        dict(type="star", turn=36),',
      '        dict(type="heart", turn=0),',
      '    ]']],
    ['words','With words','Other words in another shape',
     ['function steps(shape) {',
      '  return [',
      '    { type: \'rounded rectangle\', text: \'An idea\' },',
      '    { type: \'diamond\', text: \'Any good?\' },',
      '    { type: \'circle\', text: \'Yes\', fill: \'calm\' }',
      '  ];','}'],
     ['def steps(shape):',
      '    return [',
      '        dict(type="rounded rectangle", text="An idea"),',
      '        dict(type="diamond", text="Any good?"),',
      '        dict(type="circle", text="Yes", fill="calm"),',
      '    ]']],
    ['sides','More sides','From a triangle to a circle, on one click',
     ['function steps(shape) {',
      '  // points go from [0, 0], the top left of its box, to [1, 1]',
      '  const sides = n => ({',
      '    points: Array.from({ length: n }, (_, i) => {',
      '      const a = 2 * Math.PI * i / n;',
      '      return [0.5 + Math.sin(a) / 2, 0.5 - Math.cos(a) / 2];',
      '    })',
      '  });',
      '  // a list inside the list plays through on one click',
      '  return [sides(3), [4, 5, 6, 8, 12, 60].map(sides)];','}'],
     ['from math import cos, pi, sin','',
      'def steps(shape):',
      '    # points go from [0, 0], the top left of its box, to [1, 1]',
      '    def sides(n):',
      '        turn = [2 * pi * i / n for i in range(n)]',
      '        return dict(points=[[0.5 + sin(a) / 2, 0.5 - cos(a) / 2]',
      '                            for a in turn])','',
      '    # a list inside the list plays through on one click',
      '    return [sides(3), [sides(n) for n in (4, 5, 6, 8, 12, 60)]]']],
    ['flake','Snowflake','Every side grows a point, again and again',
     ['function steps(shape) {',
      '  // a point on the middle third of every side',
      '  const grow = flake => flake.flatMap(([x, y], i) => {',
      '    const [u, v] = flake[(i + 1) % flake.length];',
      '    const dx = (u - x) / 3, dy = (v - y) / 3;',
      '    return [[x, y], [x + dx, y + dy],',
      '      [x + 1.5 * dx + 0.866 * dy, y + 1.5 * dy - 0.866 * dx],',
      '      [x + 2 * dx, y + 2 * dy]];',
      '  });',
      '  const all = [[[0.5, 0], [0.933, 0.75], [0.067, 0.75]]];',
      '  while (all.length < 5) all.push(grow(all[all.length - 1]));',
      '  return all.map(flake => ({ points: flake }));','}'],
     ['def steps(shape):',
      '    # a point on the middle third of every side',
      '    def grow(flake):',
      '        out = []',
      '        for (x, y), (u, v) in zip(flake, flake[1:] + flake[:1]):',
      '            dx, dy = (u - x) / 3, (v - y) / 3',
      '            out += [[x, y], [x + dx, y + dy],',
      '                    [x + 1.5 * dx + 0.866 * dy,',
      '                     y + 1.5 * dy - 0.866 * dx],',
      '                    [x + 2 * dx, y + 2 * dy]]',
      '        return out','',
      '    every = [[[0.5, 0], [0.933, 0.75], [0.067, 0.75]]]',
      '    while len(every) < 5:',
      '        every.append(grow(every[-1]))',
      '    return [dict(points=flake) for flake in every]']],
    ['flower','Flower','A curve from a formula, as the numbers in it change',
     ['function steps(shape) {',
      '  // a circle with so many petals, each so deep',
      '  const flower = (petals, deep) => ({',
      '    points: Array.from({ length: 240 }, (_, i) => {',
      '      const a = 2 * Math.PI * i / 240;',
      '      const r = (1 + deep * Math.cos(petals * a)) / (1 + deep) / 2;',
      '      return [0.5 + r * Math.sin(a), 0.5 - r * Math.cos(a)];',
      '    })',
      '  });',
      '  return [flower(5, 0), flower(5, 0.4), flower(8, 0.4),',
      '    flower(3, 0.7)];','}'],
     ['from math import cos, pi, sin','',
      'def steps(shape):',
      '    # a circle with so many petals, each so deep',
      '    def flower(petals, deep):',
      '        points = []',
      '        for i in range(240):',
      '            a = 2 * pi * i / 240',
      '            r = (1 + deep * cos(petals * a)) / (1 + deep) / 2',
      '            points.append([0.5 + r * sin(a), 0.5 - r * cos(a)])',
      '        return dict(points=points)','',
      '    return [flower(5, 0), flower(5, 0.4), flower(8, 0.4),',
      '            flower(3, 0.7)]']]];

  /* ---- The two kinds (chcKind) ---- */
  var ICD_EQ={one:'equation',a:'an equation',all:'equations',tex:1,
    give:function(a){return icdTell(a).tex;},next:icdNext,eg:ICD_EG_EQ,
    size:function(v){return String(v.text||'').length;},
    hint:['function steps(eq) { return [eq, \'x = 3\']; }',
      'def steps(eq): return [eq, "x = 3"]'],
    ref:'<code>eq</code> is this equation as LaTeX. Each one is LaTeX too, '
      +'or has any of <code>tex</code>, <code>size</code> (points), '
      +'<code>color</code>, <code>x</code>, <code>y</code>, <code>w</code> '
      +'(percent of the slide), <code>turn</code> (degrees) and '
      +'<code>opacity</code>. In Python an equation made with SymPy will do '
      +'as it is.'};
  var ICD_SHP={one:'shape',a:'a shape',all:'shapes',
    give:icdTell,next:icdNext,eg:ICD_EG_SHP,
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
