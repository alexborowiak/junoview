/* 47e-chart-code.js: steps written as JavaScript or Python, and what a
   chart's say.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Steps from code ----
     The chart carries the code its steps came from (a.gen = {lang, src,
     of}). The code is one function,

       steps(chart)

     given the chart and answering with the charts it goes through: how it
     arrives, and then one for each click. A list among them plays through
     in one click, or as the slide opens when it is the first. A chart says
     only what is not as it was in the one before.

     Like the code that moves an object (48g), it runs once, on Run, where a
     code box's does, and what it said is kept: `states`, as if each step
     had been made by hand (47c). So the show, an exported page and
     PowerPoint have the charts and run nothing. The chart's own numbers
     stay its own, whatever the code draws from them, so running it again is
     always from those.

     It is run beside the presentation's code boxes: what they have made is
     there by name, and Python reads the data folder.

     An equation's and a shape's steps are made in the same way. What is
     different about a kind is in one place, for a chart CHC_CHART and for
     the others in 47i-item-code.js:

       one, a, all    what it is called: chart, a chart, charts
       give(a)        what steps() is given
       next(was, st, base, given)   the next one in full: `st` is what the
                      code said of it, `was` the one before
       size(v)        how much of a file it is
       eg, hint, ref  its examples, what an empty box shows (JavaScript,
                      Python), and what is said under it
       tex            1 for one whose steps may be bare words */
  function chcKind(a){
    return a.k==='chart'?CHC_CHART:isMaths(a)?ICD_EQ:ICD_SHP;}

  /* ---- What it is given, and run with (pure: tests/test_chart_code.py) */
  var CHC_MARK='@@junoview-chart:',CHC_MOST=600,CHC_NUMS=200000;
  var CHC_TYPES={column:'bar',barh:'hbar',donut:'doughnut',
    histogram:'hist',boxplot:'box',points:'scatter'};
  var CHC_KEYS=('type x y title xlabel ylabel xlim ylim xlog ylog stack '
    +'labels legend colors hide bins seconds after').split(' ');
  /* a series' names, a second one of the same name told from the first */
  function chcNames(list){
    var had={};
    return (list||[]).map(function(se,i){
      var n=String((se&&se.name)||('Series '+(i+1)));
      had['$'+n]=(had['$'+n]||0)+1;
      return had['$'+n]>1?n+' ('+had['$'+n]+')':n;});
  }
  /* The chart as its code has it. Every key is there, so that a step which
     is `chart` again is the chart as it began. */
  function chcGive(a){
    var d=chartParse(a),nm=chcNames(a.series),y={},own={},hid=[];
    (a.series||[]).forEach(function(se,i){
      own[nm[i]]=seriesOwn(se,i)?se.color:null;
      if(se&&se.hide) hid.push(nm[i]);
      else y[nm[i]]=chartParse({ct:a.ct,series:[se||{}]}).series
        .map(function(q){return q.ys;})[0]||[];});
    return {type:chartKind(a),
      x:d.cats.every(function(c){return String(+c)===c;})
        ?d.cats.map(Number):d.cats,
      y:y,title:String(a.title||''),xlabel:d.xlab,ylabel:d.ylab,
      xlim:[d.xmin,d.xmax],ylim:[d.ymin,d.ymax],xlog:d.xlog,ylog:!!a.ylog,
      stack:a.stack==='pct'?'percent':!!a.stack,labels:d.labels,
      legend:chartLegendNow(a,Object.keys(y).length)||false,
      colors:own,hide:hid,bins:d.bins};
  }
  /* What is run after the code. It asks steps() and prints the answer as
     JSON on a line of its own. The name is taken away again: these boxes
     share theirs, and one that forgot to write steps() would find the last
     one's. */
  var CHC_JS=[
    ';(function(J){',
    'var f=typeof steps==="function"?steps:null;',
    'try{self.steps=undefined;}catch(e){}',
    'if(!f) throw new Error(J.ask);',
    'function plain(k,v){',
    '  if(typeof v==="bigint") return J.tex?String(v):Number(v);',
    '  if(v instanceof Map) return Object.fromEntries(v);',
    '  if(v instanceof Set||ArrayBuffer.isView(v)) return Array.from(v);',
    '  return v;}',
    'return Promise.resolve(f(J.it)).then(function(v){',
    '  console.log(J.mark+JSON.stringify(v===undefined?null:v,plain));});',
    '})('].join('\n');
  var CHC_PY=[
    'def _jv_steps(J):',
    '    import json, math, sys',
    '    g = globals()',
    '    f = g.pop("steps", None)',
    '    g.pop("_jv_steps", None)',
    '    if not callable(f):',
    '        raise NameError(J["ask"])',
    '    class Given(dict):',
    '        def __getattr__(self, k):',
    '            if k in self:',
    '                return self[k]',
    '            raise AttributeError("%s has no %r" % (J["a"], k))',
    '    def plain(v):',
    /* (SymPy's, and whatever else a notebook shows as LaTeX) */
    '        if J["tex"] and hasattr(v, "_repr_latex_"):',
    '            return v._repr_latex_() or str(v)',
    '        if v is None or isinstance(v, (bool, int, str)):',
    '            return v',
    '        if isinstance(v, float):',
    '            return v if math.isfinite(v) else None',
    '        if isinstance(v, dict) or hasattr(v, "columns"):',
    '            return {str(k): plain(w) for k, w in v.items()}',
    '        if hasattr(v, "isoformat"):',
    '            return v.isoformat()',
    '        if getattr(getattr(v, "dtype", None), "kind", "") == "M":',
    '            return [str(w) for w in v]',
    '        if hasattr(v, "tolist"):',
    '            return plain(v.tolist())',
    '        if hasattr(v, "__iter__"):',
    '            return [plain(w) for w in v]',
    '        try:',
    '            return plain(float(v))',
    '        except (TypeError, ValueError):',
    '            return str(v)',
    '    it = J["it"]',
    '    ans = json.dumps(plain(f(Given(it) if isinstance(it, dict) else it)))',
    '    getattr(sys.stdout, "whole", print)(chr(10) + J["mark"] + ans)',
    '_jv_steps(__import__("json").loads('].join('\n');
  function chcProgram(lang,src,given,K){
    K=K||CHC_CHART;
    var py=lang==='python',j={mark:CHC_MARK,it:given,a:K.a,tex:K.tex|0,
      ask:'Write a function called steps: '+K.hint[py?1:0]};
    return String(src)+'\n\n'+(py
      ?CHC_PY+JSON.stringify(JSON.stringify(j))+'))'
      :CHC_JS+JSON.stringify(j)+');');
  }

  /* ---- What it answered ----
     {views, how}, as chsPut takes them: every chart in full, and how each
     comes. Whatever the code printed is only ever read as words, numbers
     and yes or no. An answer that will not do is an Error that says which
     chart and why: a slip must not draw a chart that looks right. `base`
     is the object by itself, `given` what the code had of it. */
  function chcRead(ans,base,given){
    var K=chcKind(base);
    if(ans!=null&&!Array.isArray(ans)&&(typeof ans==='object'||K.tex))
      ans=[ans];
    if(!Array.isArray(ans)) throw new Error('steps() returned '
      +(ans==null?'nothing':JSON.stringify(ans))+'. Return a list of '
      +K.all);
    var flat=[],views=[],how=[],nums=0,was=base;
    ans.forEach(function(e){
      var run=Array.isArray(e)?e:[e];
      run.forEach(function(st,i){
        flat.push({st:st,at:i,n:run.length,open:!flat.length||(i>0
          &&flat[flat.length-1].open)});});});
    if(!flat.length) throw new Error('steps() returned no '+K.all);
    if(flat.length>CHC_MOST) throw new Error('steps() returned '+flat.length
      +' '+K.all+'. '+chcCap(K.a)+' keeps at most '+CHC_MOST);
    flat.forEach(function(f,i){
      var v;
      try{v=K.next(was,f.st,base,given);}
      catch(e){throw new Error(chcCap(K.one)+' '+(i+1)+': '+e.message);}
      nums+=K.size(v);
      if(nums>CHC_NUMS) throw new Error('That is more than '
        +CHC_NUMS.toLocaleString('en-US')+(K.tex?' letters':' numbers')
        +' for the file to carry. Return fewer '+K.all+(K.tex?''
          :', or '+K.all+' with fewer points'));
      var h={},sec=chcNum((f.st||{}).seconds),aft=chcNum((f.st||{}).after);
      /* a run with no times of its own takes about four seconds */
      if(sec==null) sec=Math.max(0.03,Math.min(1,4/(f.n-(f.open?1:0)||1)));
      if(sec!=null&&sec!==1) h.dur=+Math.max(0.03,Math.min(30,sec)).toFixed(3);
      if(f.at&&!(f.open&&f.at===1)) h.on=1;
      else if(f.at) h.after=0.1;       /* the first run starts by itself */
      else if(aft>0) h.after=aft;
      views.push(v);how.push(h);was=v;
    });
    return {views:views,how:how};
  }
  function chcNum(v){
    return typeof v==='number'&&isFinite(v)?v:null;}
  function chcCap(t){return t.charAt(0).toUpperCase()+t.slice(1);}
  /* one chart, out of the one before it and what is said of it */
  function chcChart(was,st){
    if(!st||typeof st!=='object'||Array.isArray(st))
      throw new Error('this is '+JSON.stringify(st)+', not a chart such as '
        +'{type: "line"}');
    var v={};
    CHS_KEYS.forEach(function(k){if(was[k]!=null) v[k]=was[k];});
    v.series=(v.series||[]).map(function(se){return Object.assign({},se);});
    Object.keys(st).forEach(function(k){
      if(CHC_KEYS.indexOf(k)<0) throw new Error('"'+k+'" is not something a '
        +'chart has. It can have '+CHC_KEYS.join(', '));});
    function has(k){return st[k]!==undefined;}
    function put(k,val){if(val) v[k]=val; else delete v[k];}
    function word(x){return x==null?'':String(x).slice(0,500);}
    function names(l){return (Array.isArray(l)?l:l==null||l===false?[]:[l])
      .map(String);}
    if(has('type')){
      var ty=word(st.type).toLowerCase();
      ty=CHC_TYPES[ty]||ty;
      if(!CHART_GALLERY.some(function(g){return g[1]===ty;}))
        throw new Error('there is no chart type "'+st.type+'". There are '
          +CHART_GALLERY.map(function(g){return g[1];}).filter(
            function(g,i,l){return l.indexOf(g)===i;}).join(', '));
      v.ct=ty;
    }
    if(has('stack')) put('stack',!st.stack?0
      :/^(pct|percent|100%)$/.test(st.stack)?'pct':1);
    [['title','title'],['xlabel','xlab'],['ylabel','ylab']].forEach(
      function(k){if(has(k[0])) put(k[1],word(st[k[0]]));});
    ['xlog','ylog','labels'].forEach(function(k){
      if(has(k)) put(k,st[k]?1:0);});
    ['x','y'].forEach(function(k){
      if(!has(k+'lim')) return;
      var l=st[k+'lim']||[null,null];
      if(!Array.isArray(l)||l.length!==2) throw new Error(k+'lim is the '
        +'lowest and the highest, such as [0, 10]');
      ['min','max'].forEach(function(e,i){
        delete v[k+e];
        if(chcNum(l[i])!=null) v[k+e]=l[i];});});
    if(has('bins')) put('bins',Math.max(0,Math.round(chcNum(st.bins)||0)));
    /* the numbers */
    var raw=chartRaw(v.ct||'bar'),
      blank=raw||/^(line|scatter|waterfall)$/.test(v.ct);
    var nm=chcNames(v.series),hid=has('hide')?names(st.hide):null;
    if(has('x')){
      if(!Array.isArray(st.x)) throw new Error('x is a list, one for each '
        +'number of y');
      v.cats=st.x.map(function(c){
        return typeof c==='number'?String(+c.toPrecision(12))
          :word(c).replace(/[T ]00:00:00(\.0+)?Z?$/,'');});
    }
    if(has('y')){
      var y=st.y;
      if(Array.isArray(y)){            /* one list is the one series' */
        var at=v.series.map(function(se){return !se.hide;}).indexOf(true);
        y={};y[at<0?'Value':nm[at]]=st.y;
      }
      if(!y||typeof y!=='object') throw new Error('y is a list of numbers, '
        +'or one for each series by its name');
      v.series.forEach(function(se,i){if(!(nm[i] in y)) se.hide=1;});
      Object.keys(y).forEach(function(n){
        var ys=y[n],i=nm.indexOf(n),se=v.series[i];
        if(!Array.isArray(ys)) throw new Error('"'+n+'" is not a list of '
          +'numbers');
        ys=ys.map(function(q,j){
          if(typeof q==='boolean') q=+q;
          if(chcNum(q)!=null) return +q.toPrecision(8);
          if(q==null&&blank) return null;
          throw new Error('"'+n+'" has '+(q==null?'no number'
            :JSON.stringify(q))+(v.cats&&v.cats[j]!=null&&!raw
              ?' at '+v.cats[j]:' at place '+(j+1)));});
        if(!se){v.series.push({name:n,ys:ys});nm.push(n);return;}
        delete se.hide;
        if(chsSame(ys,(se.ys||[]).map(function(q){
          return typeof q==='number'?+q.toPrecision(8):q;}))) return;
        delete se.err;delete se.band;
        if((se.tot||[]).length!==ys.length) delete se.tot;
        se.ys=ys;
      });
    }
    if(hid){
      hid.forEach(function(n){if(nm.indexOf(n)<0) throw new Error(
        'it has no series "'+n+'" to hide');});
      v.series.forEach(function(se,i){
        if(hid.indexOf(nm[i])>=0) se.hide=1;
        else if(!has('y')) delete se.hide;});
    }
    var on=v.series.filter(function(se){return !se.hide;});
    if(!on.length) throw new Error('it has no numbers to draw');
    if(raw){                           /* its rows are only numbered */
      v.cats=[];
      on.forEach(function(se){while(v.cats.length<se.ys.length)
        v.cats.push(String(v.cats.length+1));});
    } else on.forEach(function(se){
      var n=(v.cats||[]).length;
      if(se.ys.length!==n) throw new Error('"'+nm[v.series.indexOf(se)]
        +'" has '+se.ys.length+' number'+(se.ys.length===1?'':'s')
        +' and x has '+n);});
    /* what is hidden must not name categories the rest does not have */
    v.series.forEach(function(se){
      if(se.hide&&(se.ys||[]).length>v.cats.length) se.ys=[];});
    if(has('colors')){
      var c=st.colors||{};
      if(typeof c==='string') c=[c];
      if(Array.isArray(c)) c=c.reduce(function(o,q,i){
        if(on[i]) o[nm[v.series.indexOf(on[i])]]=q;
        return o;},{});
      Object.keys(c).forEach(function(n){
        var se=v.series[nm.indexOf(n)];
        if(!se) throw new Error('it has no series "'+n+'" to colour');
        delete se.color;delete se.own;
        if(c[n]){se.color=chcHue(String(c[n]));se.own=1;}
      });
    }
    if(has('legend')){
      var lg=st.legend===true?'bottom':st.legend||'';
      if(!/^(none|top|right|bottom|left|inside)?$/.test(lg))
        throw new Error('legend is top, right, bottom, left, inside or '
          +'false');
      chartLegendSet(v,on.length,lg==='none'?'':lg);
    }
    return v;
  }
  /* a colour as a deck keeps one: a deck colour by name, #rrggbb, or any
     other the browser knows */
  function chcHue(c){
    if(/^(accent|warm|lift|calm|quiet)$/.test(c)) return '@'+c;
    if(/^#[0-9a-f]{3}$/i.test(c)) c=c.replace(/[^#]/g,'$&$&');
    if(/^#[0-9a-f]{6}$/i.test(c)) return c.toLowerCase();
    if(typeof document!=='undefined'){
      var x=document.createElement('canvas').getContext('2d');
      x.fillStyle='#000000';x.fillStyle=c;
      var one=x.fillStyle;
      x.fillStyle='#ffffff';x.fillStyle=c;
      if(x.fillStyle===one&&/^#/.test(one)) return one;
    }
    throw new Error('"'+c+'" is not a colour');
  }
  /* the answer, on its chart. The first chart is the chart itself when it
     is no different, and otherwise a step it arrives as. */
  function chcPut(a,got){
    stpOff(a);
    var v=got.views,how=got.how,same=!Object.keys(chsDiff(a,v[0])).length;
    if(same) chsPut(a,[a].concat(v.slice(1)),how);
    else chsPut(a,[a].concat(v),[null].concat(how),1);
  }
  /* What its code and its numbers were at the last run, in a few letters.
     Of an equation or a shape, what its steps change counts (`keys`, kept in
     front): steps that say nothing of a place go along with one that is
     moved, and are still right. `was`: the object as it was then. */
  function chcMark(a,was,keys){
    var chart=a.k==='chart',of=was||stpBare(a),g=chart?chcGive(of):null;
    keys=chart?[]:keys||STP_KEYS.filter(function(q){
      return chsOf(a).some(function(st){return st&&q in st;});});
    var t=JSON.stringify([a.gen&&a.gen.lang,a.gen&&a.gen.src].concat(
      chart?[g.x,g.y]:keys.map(function(q){return of[q];}))),h=5381;
    for(var i=0;i<t.length;i++) h=((h*33)^t.charCodeAt(i))>>>0;
    return keys.concat(h.toString(36)).join(' ');
  }
  function chcStale(a){
    var of=a.gen&&a.gen.of;
    return !!(of&&chsOf(a).length
      &&of!==chcMark(a,null,String(of).split(' ').slice(0,-1)));}
  /* ...which is said of it */
  function chcStaleSays(a){
    return 'Its code or '+(a.k==='chart'?'its numbers have'
      :'the '+chcKind(a).one+' it starts from has')
      +' changed since these steps were made. Run the code again to make '
      +'them anew.';}

  /* ---- Examples to start from ----
     [id, name, what it does, JavaScript, Python]. They draw whatever chart
     they are given. */
  var CHC_EG=[
    ['turn','Change type','The same numbers as another chart on each click',
     ['// The charts it goes through: how it arrives, then one a click.',
      '// What a chart leaves out is as it was in the one before.',
      'function steps(chart) {',
      '  return [',
      '    chart,',
      '    { type: \'line\' },',
      '    { type: \'hbar\', title: \'The same numbers, on their side\' }',
      '  ];','}'],
     ['# The charts it goes through: how it arrives, then one a click.',
      '# What a chart leaves out is as it was in the one before.',
      'def steps(chart):',
      '    return [',
      '        chart,',
      '        dict(type="line"),',
      '        dict(type="hbar", title="The same numbers, on their side"),',
      '    ]']],
    ['grow','Build up','One point after another, on one click',
     ['function steps(chart) {',
      '  // the chart with only its first n points',
      '  const first = n => {',
      '    const y = {};',
      '    for (const name in chart.y) y[name] = chart.y[name].slice(0, n);',
      '    return { x: chart.x.slice(0, n), y: y };',
      '  };',
      '  const rest = [];',
      '  for (let n = 2; n <= chart.x.length; n++) rest.push(first(n));',
      '  // a list inside the list plays through on one click',
      '  return [first(1), rest];','}'],
     ['def steps(chart):',
      '    # the chart with only its first n points',
      '    def first(n):',
      '        return dict(x=chart.x[:n],',
      '                    y={name: ys[:n] for name, ys in chart.y.items()})','',
      '    size = len(chart.x)',
      '    # a list inside the list plays through on one click',
      '    return [first(1), [first(n) for n in range(2, size + 1)]]']],
    ['one','One at a time','Each series alone, and then all of them again',
     ['function steps(chart) {',
      '  // a series that y leaves out is hidden, and keeps its colour',
      '  const alone = Object.keys(chart.y).map(name => ({',
      '    title: name, y: { [name]: chart.y[name] }',
      '  }));',
      '  return [chart, ...alone, chart];','}'],
     ['def steps(chart):',
      '    # a series that y leaves out is hidden, and keeps its colour',
      '    alone = [dict(title=name, y={name: ys})',
      '             for name, ys in chart.y.items()]',
      '    return [chart, *alone, chart]']],
    ['race','Race','Running totals, the largest first, changing places',
     ['function steps(chart) {',
      '  // the totals so far, after the i-th category',
      '  const at = i => {',
      '    const sums = Object.keys(chart.y).map(name => [name,',
      '      chart.y[name].slice(0, i + 1).reduce((a, b) => a + b, 0)]);',
      '    sums.sort((a, b) => b[1] - a[1]);',
      '    return {',
      '      type: \'hbar\', labels: true, title: String(chart.x[i]),',
      '      x: sums.map(s => s[0]), y: { Total: sums.map(s => s[1]) }',
      '    };','  };',
      '  const all = chart.x.map((_, i) => at(i));',
      '  return [all[0], all.slice(1)];','}'],
     ['def steps(chart):',
      '    # the totals so far, after the i-th category',
      '    def at(i):',
      '        sums = {name: sum(ys[:i + 1]) for name, ys in chart.y.items()}',
      '        order = sorted(sums, key=sums.get, reverse=True)',
      '        return dict(type="hbar", labels=True, title=str(chart.x[i]),',
      '                    x=order,',
      '                    y=dict(Total=[sums[n] for n in order]))','',
      '    every = [at(i) for i in range(len(chart.x))]',
      '    return [every[0], every[1:]]']],
    ['wave','Turn a dial','A curve from a formula, as a number in it changes',
     ['// Nothing here comes from the chart: the curve is made of a formula',
      'function steps(chart) {',
      '  const x = Array.from({ length: 81 }, (_, i) => i / 10);',
      '  const wave = k => ({',
      '    type: \'line\', x: x, y: { wave: x.map(v => Math.sin(k * v)) },',
      '    title: \'sin(kx), k = \' + k.toFixed(1), ylim: [-1, 1],',
      '    legend: false',
      '  });',
      '  // from one k to another in ten small steps, on one click',
      '  const turn = (a, b) => Array.from({ length: 10 },',
      '    (_, i) => wave(a + (b - a) * (i + 1) / 10));',
      '  return [wave(1), turn(1, 3), turn(3, 1)];','}'],
     ['from math import sin','',
      '# Nothing here comes from the chart: the curve is made of a formula',
      'def steps(chart):',
      '    x = [i / 10 for i in range(81)]','',
      '    def wave(k):',
      '        return dict(type="line", x=x,',
      '                    y=dict(wave=[sin(k * v) for v in x]),',
      '                    title=f"sin(kx), k = {k:.1f}", ylim=[-1, 1],',
      '                    legend=False)','',
      '    # from one k to another in ten small steps, on one click',
      '    def turn(a, b):',
      '        return [wave(a + (b - a) * i / 10) for i in range(1, 11)]','',
      '    return [wave(1), turn(1, 3), turn(3, 1)]']],
    ['sample','Samples','A histogram that fills up with random numbers',
     ['function steps(chart) {',
      '  // the mean of six random numbers, 2,000 times',
      '  const mean = () => {',
      '    let sum = 0;',
      '    for (let i = 0; i < 6; i++) sum += Math.random();',
      '    return sum / 6;',
      '  };',
      '  const all = Array.from({ length: 2000 }, mean);',
      '  return [10, 100, 500, 2000].map(n => ({',
      '    type: \'hist\', y: { Mean: all.slice(0, n) }, bins: 15,',
      '    title: n + \' samples\', legend: false',
      '  }));','}'],
     ['from random import random','',
      'def steps(chart):',
      '    # the mean of six random numbers, 2,000 times',
      '    every = [sum(random() for _ in range(6)) / 6',
      '             for _ in range(2000)]',
      '    return [dict(type="hist", y=dict(Mean=every[:n]), bins=15,',
      '                 title=f"{n} samples", legend=False)',
      '            for n in (10, 100, 500, 2000)]']]];
  function chcSrc(g,lang){return g[lang==='python'?4:3].join('\n')+'\n';}
  function chcIs(src,lang,K){
    return K.eg.filter(function(g){
      return chcSrc(g,lang).trim()===String(src||'').trim();})[0]||null;
  }
  var CHC_CHART={one:'chart',a:'a chart',all:'charts',
    give:chcGive,next:chcChart,eg:CHC_EG,
    size:function(v){return v.series.reduce(function(n,se){
      return n+(se.ys||[]).length;},0);},
    hint:['function steps(chart) { return [chart, { type: \'line\' }]; }',
      'def steps(chart): return [chart, dict(type="line")]'],
    ref:'A chart has any of <code>type</code>, '
      +'<code>x</code>, <code>y</code> (a list, or one for each series by '
      +'name), <code>title</code>, <code>xlabel</code>, <code>ylabel</code>, '
      +'<code>xlim</code>, <code>ylim</code>, <code>xlog</code>, '
      +'<code>ylog</code>, <code>stack</code> (or <code>"percent"</code>), '
      +'<code>labels</code>, <code>legend</code>, <code>colors</code>, '
      +'<code>hide</code> and <code>bins</code>. No number (<code>null'
      +'</code>, <code>None</code>) is a gap in a line.'};

  /* ---- Run ----
     The run outlives the selection, so it names its object {s, sid, oid} and
     looks it up again when it has something to write (cdmSlide). chcJob is
     the last one, as cdmJob is. */
  var chcJob=null;
  function chcFor(s,a){
    ensureOids(s);
    return {s:s,sid:s.sid,oid:a.oid};}
  function chcFind(w){
    var s=cdmSlide(w);
    return s&&(s.annots||[]).filter(function(a){
      return a&&(a.k==='chart'||stpHas(a))&&a.oid===w.oid;})[0]||null;
  }
  function chcStop(){
    var J=chcJob,R=J&&J.busy&&cbRunners[J.lang];
    if(R&&R.jobs[J.id]) cbRunnerStop(R,J.id,'Stopped.');
  }
  function chcBusy(w){
    return !!(chcJob&&chcJob.busy&&chcJob.w.oid===w.oid);}
  function chcRun(w){
    var a=chcFind(w); if(!a||!a.gen) return;
    var lang=a.gen.lang==='python'?'python':'javascript';
    var src=String(a.gen.src||''),K=chcKind(a),was=deep(stpBare(a)),
      given=K.give(was);
    chcStop();chsHalt();
    var J=chcJob={w:w,lang:lang,busy:true,
      t:lang==='python'?'Starting Python\u2026':'Running\u2026'};
    function say(text){if(chcJob===J){J.t=text;chcPaintOut();}}
    scrInitFor(lang);
    var run=cbRunCode(lang,chcProgram(lang,src,given,K),function(){
      say('Running\u2026');},cbNs(),say,lang==='python'?cbDataPrep:null);
    J.id=run.id;
    cdmRender(true);
    run.done.then(chsThen(function(r){
      var got=cdmSaid(r.out,CHC_MARK,src.split('\n').length),out=null;
      J.busy=false;J.t=got.said;J.ok=false;
      /* the object may have been changed, or taken away, while it ran */
      var now=chcFind(w);
      if(r.ok) try{out=chcRead(got.ans,stpBare(now||a),given);J.ok=true;}
      catch(e){J.t+=(J.t?'\n':'')+e.message;}
      if(out&&now&&now.gen&&now.gen.src===src){
        /* numbers being typed for a step are of one about to go; for the
           chart itself they are let be, and nothing plays over them */
        var typed=chsTyped(now);
        if(typed>0) chartDlgClose();
        if(typeof histSettle==='function') histSettle();
        chcPut(now,out);
        now.gen.of=chcMark(now,was);
        if(typed===0) chsOn[now.oid]=0; else delete chsOn[now.oid];
        if(!J.t) J.t=chsClicks(now)?'Done. The '+K.all+' are kept with it, '
          +'so presenting it runs no code.'
          :'One '+K.one+', so there is nothing to click for. Return a list.';
        markDirty();renderFilm();
        if(typeof animRibbonSync==='function') animRibbonSync();
        if(typeof animPaneSync==='function') animPaneSync();
        if(mode==='edit'&&pres.slides[cur]===cdmSlide(w)){
          if(typed!==0&&chsClicks(now)&&chsPicked(now)) chsPlayAll(now);
          else{renderSlide();chsRedraw();}
        }
      } else if(now) markDirty();      /* its code is kept all the same */
      chcPaintOut();
    }));
  }
  function chcTake(w,src,lang){
    var a=chcFind(w); if(!a) return;
    if(typeof histSettle==='function') histSettle();
    a.gen={lang:lang,src:src};
    chcRun(w);
  }

  /* ---- In the code pane ----
     The pane is the one that says how an object moves (48g). For one that
     can have steps it has two halves, and this is the second. */
  var chcOn={};                 /* which half, by the object's own name */
  /* the one object it can be about */
  function chcSel(t){
    var a=chsSel(t);
    return a&&chsNoun(a)!=='text'?a:null;}
  /* is the pane on its steps? */
  function chcHere(t){
    var a=chcSel(t);
    return !!a&&(a.oid in chcOn?chcOn[a.oid]:!!a.gen&&!cdmOf(a));
  }
  function chcOpen(){
    var t=mopSel(),a=chcSel(t); if(!a) return;
    ensureOids(t.s);
    chcOn[a.oid]=true;
    paneShow('cdmpane');
    cdmRender(true);
  }
  function chcTabs(body,t){
    if(!chcSel(t)) return;
    var r=document.createElement('div'),here=chcHere(t);
    r.className='cdm-lang';r.setAttribute('role','group');
    r.setAttribute('aria-label','What the code says');
    [['How it moves',false],['What it turns into',true]].forEach(
      function(q){cfgChip(r,'',q[0],here===q[1],'',function(){
        cdmFlush();
        ensureOids(t.s);
        chcOn[t.a.oid]=q[1];
        cdmRender(true);});});
    body.appendChild(r);
  }
  function chcRender(body,t){
    var a=t.a,w=chcFor(t.s,a),had=a.gen,lang=cdmLang,K=chcKind(a);
    function note(text,cls){
      var p=document.createElement('p');p.className=cls||'scr-note';
      p.innerHTML=text;body.appendChild(p);
    }
    cdmLangs(body,function(l){
      cdmFlush();
      cdmLang=l;
      if(had&&had.lang!==l){
        var g=chcIs(had.src,had.lang,K);
        if(typeof histSettle==='function') histSettle();
        had.lang=l;
        if(g) had.src=chcSrc(g,l);
        markDirty();
      }
      cdmRender(true);});
    var h=document.createElement('div');h.className='cdm-h';
    h.textContent='Start from an example';body.appendChild(h);
    var eg=document.createElement('div');eg.className='cdm-eg';
    var is=had?chcIs(had.src,lang,K):null;
    K.eg.forEach(function(g){
      cfgChip(eg,'',g[1],g===is,g[2],function(){
        chcTake(w,chcSrc(g,lang),lang);});});
    body.appendChild(eg);
    if(!had){
      note('Pick one and it plays on the slide, with its code here to '
        +'change.'+(chsOf(a).length?' It takes the place of the steps this '
          +K.one+' has now.':''));
      return;
    }
    var acts=document.createElement('div');acts.className='scr-acts';
    var run=scrBtn('play','Run','Run the code and play what the '+K.one
      +' turns into (Shift+Enter while typing in it)',function(){
      if(chcBusy(w)) chcStop(); else{cdmFlush();chcRun(w);}});
    run.classList.add('scr-run');
    acts.appendChild(run);
    acts.appendChild(scrBtn('exit','Remove code','Take the code off. The '
      +K.one+' keeps its steps, to change by hand',function(){
      chcStop();
      delete a.gen;
      markDirty();chsRedraw();cdmRender(true);}));
    body.appendChild(acts);
    var st=document.createElement('div');st.className='cdm-lang chs-row';
    st.setAttribute('role','group');st.setAttribute('aria-label','Steps');
    body.appendChild(st);
    chcChips();
    var ed=scrTextarea({value:had.src,lang:lang,
      label:'What it turns into, '+(lang==='python'?'Python':'JavaScript')
        +' code',
      hint:K.hint[lang==='python'?1:0],
      keep:function(v){
        var now=chcFind(w);
        if(now&&now.gen) now.gen.src=v;
        return !!(now&&now.gen);
      },
      key:function(e,box){cdmKey(e,box,function(){chcRun(w);});}});
    ed.querySelector('.scr-ta').__cdmFor=chcKeyOf(a);
    body.appendChild(ed);
    var out=document.createElement('div');out.className='scr-out';
    out.setAttribute('role','status');
    body.appendChild(out);
    chcPaintOut();
    note('<code>'+/steps\(\w+\)/.exec(K.hint[0])[0]+'</code> returns the '
      +K.all+' it goes through: how it arrives, then one for each click. A '
      +'list inside the list plays through on one click. '+K.ref
      +' <code>seconds</code> is how long the change takes, and <code>after'
      +'</code> starts it by itself. What the code boxes have made is there '
      +'by name, and Python can read the data folder.','cdm-ref');
  }
  /* the steps it has made, to look at each: the ones its own pane has; and
     over them what it is called, by the step it arrives as */
  function chcChips(){
    var r=$('#cdmpane-body .chs-row'),t=mopSel(),a=chcSel(t);
    if(!r) return;
    r.textContent='';
    if(!a) return;
    $('#cdmpane-body .cdm-h').textContent=itemLabel(t.s,t.i);
    chsChips(a,r,function(row,words,on,fn,tip,key){
      var b=cfgChip(row,'',words,on,tip,fn);
      b.setAttribute('data-ck',key);
      return b;},chsFirst(a));
  }
  function chcKeyOf(a){return a.oid+':steps';}
  function chcPaintOut(){
    var t=mopSel(),a=chcSel(t);
    if(!a||!chcHere(t)) return;
    cdmShow(chcJob&&chcJob.w.oid===a.oid?chcJob:null);
  }
