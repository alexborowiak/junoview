/* 47e-chart-code.js: steps written as JavaScript or Python, and what a
   chart's say.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Steps from code ----
     The chart carries the code its steps came from (a.gen). The code is one
     function,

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

       a.gen = {lang, src,   the code
                eg,          which of the ways to change it came from (47j)
                of,          what it was run on, in a few letters, to tell
                             when that has changed (chcMark)
                is}          the steps it made, likewise, to tell when they
                             have been changed by hand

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
       ways(), sorts  the ways it may change, to pick from (47j), and what
                      the sorts of them are called
       hint, ref      what an empty box shows (JavaScript, Python), and
                      what is said under it
       bare           1 for one whose steps may be bare words, and `tex`
                      for one whose words are LaTeX */
  function chcKind(a){
    return a.k==='chart'?CHC_CHART:isMaths(a)?ICD_EQ:isShp(a)?ICD_SHP
      :ICD_TXT;}

  /* ---- What it is given, and run with (pure: tests/test_chart_code.py) */
  var CHC_MARK='@@junoview-chart:',CHC_MOST=600,CHC_NUMS=200000;
  var CHC_TYPES={column:'bar',barh:'hbar',across:'hbar',donut:'doughnut',
    ring:'doughnut',histogram:'hist',boxplot:'box',points:'scatter'};
  /* what it is told and cannot set, and what sets it */
  var CHC_TOLD={yaxis:['what its axis runs between now','ylim'],
    palette:['the presentation\u2019s colours for charts','colors']};
  var CHC_KEYS=('type x y title xlabel ylabel xlim ylim xlog ylog stack '
    +'labels legend colors hide bins trend over errors band yaxis palette '
    +'seconds after').split(' ');
  /* a series' names, a second one of the same name told from the first */
  function chcNames(list){
    var had={};
    return (list||[]).map(function(se,i){
      var n=String((se&&se.name)||('Series '+(i+1)));
      had['$'+n]=(had['$'+n]||0)+1;
      return had['$'+n]>1?n+' ('+had['$'+n]+')':n;});
  }
  /* The chart as its code has it. Every key is there, so that a step which
     is `chart` again is the chart as it began. Two are only told: `yaxis`,
     what its values are read against now, for a step that is to keep the
     axis still while they change, and `palette`, the colours its series
     take in turn. */
  function chcGive(a){
    var d=chartParse(a),nm=chcNames(a.series),y={},own={},hid=[],
      more={trend:[],over:[],errors:{},band:{}};
    (a.series||[]).forEach(function(se,i){
      own[nm[i]]=seriesOwn(se,i)?chcHueName(se.color):null;
      /* a bar's too, where that is not the name of a series */
      Object.keys(!se||se.hide?{}:se.cols||{}).forEach(function(c){
        if(nm.indexOf(c)<0&&!own[c]) own[c]=chcHueName(se.cols[c]);});
      if(se&&se.trend) more.trend.push(nm[i]);
      if(se&&se.ct==='line') more.over.push(nm[i]);
      if(se&&se.err) more.errors[nm[i]]=se.err;
      if(se&&se.band) more.band[nm[i]]=[se.band.lo,se.band.hi];
      if(se&&se.hide) hid.push(nm[i]);
      else y[nm[i]]=chartParse({ct:a.ct,series:[se||{}]}).series
        .map(function(q){return q.ys;})[0]||[];});
    return Object.assign({type:chartKind(a),
      x:d.cats.every(function(c){return String(+c)===c;})
        ?d.cats.map(Number):d.cats,
      y:y,title:String(a.title||''),xlabel:d.xlab,ylabel:d.ylab,
      xlim:[d.xmin,d.xmax],ylim:[d.ymin,d.ymax],xlog:d.xlog,ylog:!!a.ylog,
      stack:a.stack==='pct'?'percent':!!a.stack,labels:d.labels,
      legend:chartLegendNow(a,Object.keys(y).length)||false,
      colors:own,hide:hid,bins:d.bins,yaxis:chcAxis(a),
      palette:chcPalette()},more);
  }
  /* by name where the presentation has a name for them, so that they change
     with its theme */
  function chcPalette(){
    var pal=chartPalette();
    return pal===CHART_PALETTE?pal.slice()
      :['accent','warm','lift','calm'].concat(pal.slice(4));
  }
  /* PURE. What a chart's values are read against, lowest and highest, as
     chartSvg has it; null where they are read against nothing, or counted
     first */
  function chcAxis(a){
    var d=chartParse(a),kd=chartKind(a),bars=/^h?bar$/.test(kd),
      stack=d.stack&&kd!=='line'&&kd!=='scatter',vals=[],
      on=d.series.filter(function(se){
        return !se.hide&&(se.axis!=='y2'||!chartY2Ok(kd)||stack&&kd==='area');}),
      piled=stack?on.filter(function(se){
        return kd!=='bar'||se.ct!=='line';}):[];
    if(!on.length||!/^(h?bar|line|scatter|area)$/.test(kd)) return null;
    chartStackTops(piled,d.cats.length,d.stack==='pct').forEach(function(l,i){
      l.forEach(function(q,j){
        var e=d.stack!=='pct'&&piled[i].err?piled[i].err[j]||0:0;
        vals.push(q.y0,q.y1,q.y1-e,q.y1+e);});});
    on.forEach(function(se){
      if(piled.indexOf(se)>=0) return;
      var xs=d.numeric&&!bars&&kd!=='area'?d.cats.map(Number)
        :se.ys.map(function(_,i){return i;}),
        fit=se.trend&&kd!=='hbar'?chartLinFit(xs,se.ys):null;
      se.ys.forEach(function(v,i){
        var e=se.err&&se.err[i]||0;
        vals.push(v);
        if(v!=null) vals.push(v-e,v+e);
        if(se.band&&kd!=='hbar') vals.push(se.band.lo[i],se.band.hi[i]);});
      if(fit) chartTrendEnds(xs).forEach(function(i){
        vals.push(fit.m*xs[i]+fit.b);});});
    if(stack&&d.stack==='pct') vals=vals.map(function(v){
      return Math.round(v*1e9)/1e9;});
    var zero=bars||kd==='area',sc=chartLimit(chartScale(vals,
      {log:d.ylog,zero:zero&&!d.ylog}),vals,d.ymin,d.ymax,zero);
    return [+sc.lo.toPrecision(12),+sc.hi.toPrecision(12)];
  }
  /* What is run after the code. It asks steps() and prints the answer as
     JSON on a line of its own. The name is taken away again: these boxes
     share theirs, and one that forgot to write steps() would find the last
     one's. */
  var CHC_JS=[
    '(function(J){',
    'var f=typeof steps==="function"?steps:null;',
    'try{self.steps=undefined;}catch(e){}',
    'if(!f) throw new Error(J.ask);',
    'function plain(k,v){',
    '  if(typeof v==="bigint") return J.bare?String(v):Number(v);',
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
    return String(src)+'\n\n'+(lang==='python'?'':';')
      +chcAsk(lang,given,K||CHC_CHART,CHC_MARK);}
  function chcAsk(lang,given,K,mark){
    var py=lang==='python',j={mark:mark,it:given,a:K.a,tex:K.tex|0,
      bare:K.bare|0,
      ask:'Write a function called steps: '+K.hint[py?1:0]};
    return py?CHC_PY+JSON.stringify(JSON.stringify(j))+'))'
      :CHC_JS+JSON.stringify(j)+');';
  }

  /* ---- What it answered ----
     {views, how}, as chsPut takes them: every chart in full, and how each
     comes. Whatever the code printed is only ever read as words, numbers
     and yes or no. An answer that will not do is an Error that says which
     chart and why: a slip must not draw a chart that looks right. `base`
     is the object by itself, `given` what the code had of it. */
  function chcRead(ans,base,given){
    var K=chcKind(base);
    if(ans!=null&&!Array.isArray(ans)&&(typeof ans==='object'||K.bare))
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
        +CHC_NUMS.toLocaleString('en-US')+(K.bare?' letters':' numbers')
        +' for the file to carry. Return fewer '+K.all+(K.bare?''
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
  /* One chart, out of the one before it and what is said of it. `base`: the
     chart by itself, and `given` what the code had of it. */
  function chcChart(was,st,base,given){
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
    /* its series said to have something: all of them (true), or by name */
    function those(k){
      var l=st[k]===true?on.map(function(se){return nm[v.series.indexOf(se)];})
        :names(st[k]);
      l.forEach(function(n){if(nm.indexOf(n)<0) throw new Error(k
        +' names "'+n+'", and it has no series of that name');});
      return v.series.map(function(_,i){return l.indexOf(nm[i])>=0;});
    }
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
    if(has('colors')) chcColors(v,st.colors,on,nm,base,
      given&&chsSame(st.colors,given.colors));
    if(has('trend')) those('trend').forEach(function(q,i){
      if(q) v.series[i].trend='linear'; else delete v.series[i].trend;});
    if(has('over')) those('over').forEach(function(q,i){
      if(q) v.series[i].ct='line'; else delete v.series[i].ct;});
    [['errors','err'],['band','band']].forEach(function(k){
      if(!has(k[0])) return;
      var l=st[k[0]]||{};
      if(typeof l!=='object'||Array.isArray(l)) throw new Error(k[0]
        +' is for each series by its name');
      Object.keys(l).forEach(function(n){if(nm.indexOf(n)<0) throw new Error(
        k[0]+' names "'+n+'", and it has no series of that name');});
      v.series.forEach(function(se,i){
        var q=l[nm[i]];
        delete se[k[1]];
        if(q) se[k[1]]=k[1]==='err'?chcList(q,se,k[0]+' of "'+nm[i]+'"')
          :{lo:chcList(q[0],se,'the bottom of the band'),
            hi:chcList(q[1],se,'the top of the band')};});});
    Object.keys(CHC_TOLD).forEach(function(k){
      if(has(k)&&!(given&&chsSame(st[k],given[k]))) throw new Error(k+' is '
        +CHC_TOLD[k][0]+'. To set one, say '+CHC_TOLD[k][1]);});
    if(has('legend')){
      var lg=st.legend===true?'bottom':st.legend||'';
      if(!/^(none|top|right|bottom|left|inside)?$/.test(lg))
        throw new Error('legend is top, right, bottom, left, inside or '
          +'false');
      chartLegendSet(v,on.length,lg==='none'?'':lg);
    }
    return v;
  }
  /* a number for each point, or one for all of them; none is no mark */
  function chcList(l,se,what){
    if(chcNum(l)!=null) return (se.ys||[]).map(function(){return l;});
    if(!Array.isArray(l)||l.length!==(se.ys||[]).length)
      throw new Error(what+' is a number for each of its points, '
        +(se.ys||[]).length+' of them');
    return l.map(function(q){return chcNum(q)==null?null:+q.toPrecision(8);});
  }
  /* What colour things are: {name: colour}, a series', or a category's for
     the bar, point or slice there, or a list with one for each series.
     Naming a series takes its bars back to its own colour; none is the
     colour it would have by itself. `same`: they are the chart's own. */
  function chcColors(v,c,on,nm,base,same){
    if(same){
      var by=chcNames(base.series);
      v.series.forEach(function(se,i){
        var o=(base.series||[])[by.indexOf(nm[i])]||{};
        ['color','own','cols'].forEach(function(k){
          if(o[k]==null) delete se[k]; else se[k]=deep(o[k]);});});
      return;
    }
    c=c||{};
    if(typeof c==='string') c=[c];
    if(Array.isArray(c)) c=c.reduce(function(o,q,i){
      if(on[i]) o[nm[v.series.indexOf(on[i])]]=q;
      return o;},{});
    /* (one that is hidden gives way to a category of its name: a race has its
       series as its bars) */
    var cats=(v.cats||[]).map(String),mine=Object.keys(c).filter(function(n){
      var i=nm.indexOf(n);
      return i>=0&&(!v.series[i].hide||cats.indexOf(n)<0);});
    mine.forEach(function(n){
      var se=v.series[nm.indexOf(n)];
      delete se.color;delete se.own;delete se.cols;
      if(c[n]){se.color=chcHue(String(c[n]));se.own=1;}
    });
    Object.keys(c).forEach(function(n){
      if(mine.indexOf(n)>=0) return;
      var at=cats.indexOf(n);
      if(at<0) at=cats.findIndex(function(q){
        return isFinite(+n)&&n!==''&&+q===+n;});
      if(at<0) throw new Error('it has no series or category "'+n
        +'" to colour');
      var hue=c[n]?chcHue(String(c[n])):'';
      on.forEach(function(se){
        /* what it carried on from the chart before is not to be changed */
        var l=Object.assign({},se.cols);
        if(hue) l[cats[at]]=hue; else delete l[cats[at]];
        if(Object.keys(l).length) se.cols=l; else delete se.cols;});
    });
  }
  /* The colours of the presentation have names, a shade of one with it
     ("accent~l40"), and code has them without the @ a deck writes first */
  var CHC_HUES=new RegExp('^@?(accent|warm|lift|calm|quiet|ink|heading|page'
    +'|surface|line|section|kit-[\\w-]+)(~[ld]\\d{1,2})?$');
  function chcHueName(c){return c?String(c).replace(/^@/,''):null;}
  /* a colour as a deck keeps one: one of its own by name, #rrggbb, or any
     other the browser knows */
  function chcHue(c){
    if(CHC_HUES.test(c)) return '@'+chcHueName(c);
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
    /* (what fits a box depends on how wide it is) */
    keys=chart?[]:keys||STP_KEYS.filter(function(q){
      return chsOf(a).some(function(st){return st&&(q in st
        ||q==='w'&&isMaths(a)&&'size' in st);});});
    return keys.concat(chcHash([a.gen&&a.gen.lang,a.gen&&a.gen.src].concat(
      chart?[g.x,g.y]:keys.map(function(q){return of[q];})))).join(' ');
  }
  function chcHash(v){           /* PURE */
    var t=JSON.stringify(v)||'',h=5381;
    for(var i=0;i<t.length;i++) h=((h*33)^t.charCodeAt(i))>>>0;
    return h.toString(36);
  }
  /* PURE. Some steps likewise, whatever order their keys are in, and
     whatever else comes between them (stepSplit) */
  function chcHashOf(states){
    var is=(states||[]).map(function(st){
      if(!st||st.at==null) return st;
      st=Object.assign({},st);delete st.at;return st;});
    return chcHash(JSON.parse(JSON.stringify(is),function(_,v){
      return !v||typeof v!=='object'||Array.isArray(v)?v
        :Object.keys(v).sort().reduce(function(o,q){
          o[q]=v[q];return o;},{});}));
  }
  function chcStale(a){
    var of=a.gen&&a.gen.of;
    return !!(of&&chsOf(a).length
      &&of!==chcMark(a,null,String(of).split(' ').slice(0,-1)));}
  /* ...which is said of it */
  function chcStaleSays(a){
    return 'Its code or '+(a.k==='chart'?'its numbers have'
      :'the '+chcKind(a).one+' it starts from has')
      +' changed since these steps were made.';}
  /* have its steps been changed since its code made them? */
  function chcByHand(a){
    var g=a.gen,b=g&&g.is&&stpBare(a);
    return !!(b&&b.states&&g.is!==chcHashOf(b.states));}

  var CHC_CHART={one:'chart',a:'a chart',all:'charts',
    give:chcGive,next:chcChart,ways:function(){return WAY_CHART;},
    sorts:[['num','Your numbers'],['formula','From a formula',
      'These examples use their own numbers. Your numbers are kept.']],
    size:function(v){return v.series.reduce(function(n,se){
      return n+(se.ys||[]).length;},0);},
    hint:['function steps(chart) { return [chart, { type: \'line\' }]; }',
      'def steps(chart): return [chart, dict(type="line")]'],
    ref:'A chart has any of <code>type</code>, '
      +'<code>x</code>, <code>y</code> (a list, or one for each series by '
      +'name), <code>title</code>, <code>xlabel</code>, <code>ylabel</code>, '
      +'<code>xlim</code>, <code>ylim</code>, <code>xlog</code>, '
      +'<code>ylog</code>, <code>stack</code> (or <code>"percent"</code>), '
      +'<code>labels</code>, <code>legend</code>, <code>colors</code> (for '
      +'each series, or one bar, by name), <code>hide</code>, '
      +'<code>trend</code>, <code>over</code> (series drawn as a line over '
      +'the bars), <code>errors</code>, <code>band</code> (its bottom and '
      +'its top) and <code>bins</code>. <code>chart.yaxis</code> is what '
      +'the values are read against now, for a <code>ylim</code> that keeps '
      +'the axis still, and <code>chart.palette</code> the '
      +'presentation\u2019s colours for charts. No number '
      +'(<code>null</code>, <code>None</code>) is a gap in a line.'};

  /* ---- Run ----
     The run outlives the selection, so it names its object {s, sid, oid} and
     looks it up again when it has something to write (cdmSlide). chcJob is
     the last one, as cdmJob is, and chcNext what is to be run after it: a
     slider on its way asks again and again, and only the last one asked for
     is of any use. */
  var chcJob=null,chcNext=null;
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
    chcNext=null;
    if(R&&R.jobs[J.id]) cbRunnerStop(R,J.id,'Stopped.');
  }
  function chcBusy(w){
    return !!(chcJob&&chcJob.busy&&chcJob.w.oid===w.oid);}
  /* `look`: only to see what it would be. It is not kept as an edit, and the
     step that is lit stays. */
  function chcRun(w,look){
    chcNext={w:w,look:!!look};
    if(!(chcJob&&chcJob.busy)) chcGo();
  }
  function chcGo(){
    var n=chcNext,w=n&&n.w,look=n&&n.look,a=n&&chcFind(w);
    chcNext=null;
    if(!a||!a.gen) return;
    var lang=a.gen.lang==='python'?'python':'javascript';
    var src=String(a.gen.src||''),K=chcKind(a),was=deep(stpBare(a)),
      given=K.give(was);
    chsEnd();
    var J=chcJob={w:w,lang:lang,busy:true,look:look,
      t:lang==='python'?'Starting Python\u2026':'Running\u2026'};
    function say(text){if(chcJob===J){J.t=text;chcPaintOut();}}
    scrInitFor(lang);
    var run=cbRunCode(lang,chcProgram(lang,src,given,K),function(){
      say('Running\u2026');},cbNs(),say,lang==='python'?cbDataPrep:null);
    J.id=run.id;
    chcPaintOut();
    run.done.then(function(r){
      var got=cdmSaid(r.out,CHC_MARK,src.split('\n').length),b=null;
      J.t=got.said;J.ok=false;
      if(r.ok) try{
        /* on one of its own, for as long as it takes to look at */
        b=deep(stpBare(chcFind(w)||a));
        chcPut(b,chcRead(got.ans,deep(b),given));
        J.ok=true;
      }catch(e){b=null;J.t+=(J.t?'\n':'')+e.message;}
      return b&&picRoom(cdmSlide(w),b).then(function(){return b;});
    }).then(chsThen(function(b){
      J.busy=false;
      /* the object may have been changed, or taken away, while it ran */
      var now=chcFind(w);
      if(b&&now&&now.gen&&now.gen.src===src) chcMade(J,now,b,was,K);
      /* its code is kept all the same, and is not what the steps are of */
      else if(now&&!look){markDirty();chsRedraw();}
      chcPaintOut();
      chcGo();
    },look));
  }
  /* the answer of a run, the steps of `b`, is what the object turns into
     now */
  function chcMade(J,now,b,was,K){
    /* numbers being typed for a step are of one about to go; for the chart
       itself they are let be, and nothing plays over them */
    var typed=chsTyped(now),here=mode==='edit'
      &&pres.slides[cur]===cdmSlide(J.w);
    if(typed>0) chartDlgClose();
    if(typeof flushTextEdits==='function') flushTextEdits();
    var had=J.look&&here&&chsOf(now).length<200?chsAll(now):null,
      lit=chsCur(now);
    stpOff(now);
    /* each on the click that was there before it, as far as there were */
    var clicks=stepSplit(now)||!chsClicks(now);
    function put(){
      var at=clicks?chsGroups(now).map(function(g){
        return (chsOf(now)[g[0]]||{}).at;}):[];
      if(b.states) now.states=b.states; else delete now.states;
      chsGroups(now).forEach(function(g,n){
        if(at[n]!=null) chsOf(now)[g[0]].at=at[n];});
    }
    if(clicks) chsKeep(cdmSlide(J.w),now,put); else put();
    now.gen.of=chcMark(now,was);
    now.gen.is=chcHashOf(now.states);
    if(J.look){
      if(!here) return;
      /* the step on the slide, or the first that is any different */
      var is=had&&chsAll(now),other=is&&is.map(function(v,i){
        return i>=chsFirst(now)&&!(had[i]&&chsKeys(now).every(function(k){
          return chsSame(v[k],had[i][k]);}));});
      if(other&&!other[Math.min(lit,is.length-1)]&&other.indexOf(true)>=0)
        chsOn[now.oid]=other.indexOf(true);
      renderSlide();chsRedraw();
      return;
    }
    if(typed===0) chsOn[now.oid]=0; else delete chsOn[now.oid];
    if(!J.t) J.t=chsClicks(now)?'Done. The '+K.all+' are kept with it, '
      +'so presenting it runs no code.'
      :'One '+K.one+', so there is nothing to click for. Return a list.';
    markDirty();renderFilm();
    if(typeof animRibbonSync==='function') animRibbonSync();
    if(typeof animPaneSync==='function') animPaneSync();
    if(!here) return;
    if(typed!==0&&chsClicks(now)&&chsPicked(now)) chsPlayAll(now);
    else{renderSlide();chsRedraw();}
  }
  /* this code, on this object, and run. `eg`: which of the ways it is. */
  function chcTake(w,src,lang,eg){
    var a=chcFind(w); if(!a) return;
    if(typeof histSettle==='function') histSettle();
    a.gen={lang:lang,src:src};
    if(eg&&eg!=='own') a.gen.eg=eg;
    chcRun(w);
  }

  /* ---- Steps made by hand, written out ----
     PURE. The code that would say them: how the object arrives, and then
     what is different about each step from the one before, as steps() has it
     (tests/test_ways.py). What code has no word for is not in it. */
  function chcSpell(a,lang){
    var K=chcKind(a),py=lang==='python',f=chsFirst(a),chart=a.k==='chart',
      tell=chart?chcGive:icdTell,keys=chart?null:icdKeys(a),
      give=chsAll(a).map(tell),how=chsOf(a),out=[],
      it=/steps\((\w+)\)/.exec(K.hint[0])[1],start,
      in1=py?'    ':'  ',in2=in1+in1,in3=in2+in1;
    function say(g,was,st,pad){
      var d={},n;
      Object.keys(g).forEach(function(k){
        if((chart?CHC_TOLD[k]:k==='aspect'||keys.indexOf(k)<0)
          ||chsSame(g[k],was[k])) return;
        d[k]=g[k]===undefined?null:g[k];});
      if(d.points) delete d.type;
      if(st&&st.dur!=null&&st.dur!==1) d.seconds=st.dur;
      if(st&&!st.on&&animAfterSec(st.after)) d.after=animAfterSec(st.after);
      n=Object.keys(d);
      if(!n.length) return '{}';
      if(K.bare&&n.length===1&&/^(tex|text)$/.test(n[0])) d=d[n[0]];
      return chcLit(d,py,pad.length);
    }
    start=say(give[f],give[0],null,in2);
    out.push(start==='{}'?it:start);
    chsGroups(a).forEach(function(q){
      var run=q.map(function(i){
        return say(give[i+1],give[i],how[i],q.length>1?in3:in2);});
      out.push(run.length>1?'[\n'+in3+run.join(',\n'+in3)+',\n'+in2+']'
        :run[0]);});
    return (py?'def steps('+it+'):':'function steps('+it+') {')
      +'\n'+in1+'return [\n'
      +out.map(function(x){return in2+x+',\n';}).join('')
      +in1+(py?']\n':'];\n}\n');
  }
  /* PURE. A value as it is written in either language, over as many lines as
     it takes. Words with a backslash in them stay as they are read. */
  function chcLit(v,py,ind){
    var step=py?4:2,pad='\n'+new Array(ind+step+1).join(' ');
    if(v==null) return py?'None':'null';
    if(typeof v==='boolean') return py?(v?'True':'False'):String(v);
    if(typeof v==='number') return String(v);
    if(typeof v==='string'){
      if(/\\/.test(v)&&!/[\n\r]/.test(v)){
        if(py&&!/"|\\$/.test(v)) return 'r"'+v+'"';
        if(!py&&!/`|\$\{|\\$/.test(v)) return 'String.raw`'+v+'`';
      }
      return JSON.stringify(v);
    }
    var list=Array.isArray(v),bits=list?v.map(function(x){
        return chcLit(x,py,ind+step);})
      :Object.keys(v).map(function(k){
        var id=/^[A-Za-z_]\w*$/.test(k);
        return (py||!id?JSON.stringify(k):k)+': '
          +chcLit(v[k],py,ind+step);}),
      one=(list?'[':'{')+(list||py?'':' ')+bits.join(', ')
        +(list||py?'':' ')+(list?']':'}');
    if(one.length+ind<76&&one.indexOf('\n')<0) return one;
    /* a long list of numbers fills its lines */
    var lines=[''];
    bits.forEach(function(b){
      var at=lines.length-1;
      if(lines[at]&&(!list||b.indexOf('\n')>=0
        ||lines[at].length+b.length+ind>72)) lines.push(b+',');
      else lines[at]+=(lines[at]?' ':'')+b+',';});
    return (list?'[':'{')+pad+lines.join(pad)+'\n'
      +new Array(ind+1).join(' ')+(list?']':'}');
  }
  /* The code is written beside the steps, which stay as they are until it is
     run. */
  function chcSpellOut(u){
    var a=u.a;
    chsBoxFlush(u.host);
    if(typeof histSettle==='function') histSettle();
    a.gen={lang:cdmLang,src:chcSpell(a,cdmLang)};
    a.gen.of=chcMark(a);
    a.gen.is=chcHashOf(stpBare(a).states);
    chsCodeOpen=true;
    markDirty();chsRedraw();
    u.fold.scrollIntoView();
  }
