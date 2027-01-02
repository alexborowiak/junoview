  /* ================================================================
     47-charts.js: native data-bound charts

     Part of the deck editor's single IIFE (see 00-page.js); it does not
     parse on its own. No code here runs at load beyond declarations and
     the window export.

     A chart annotation carries its numbers, not a picture:
     `{k:'chart', ct, cats, series:[{name,ys,color}]}`. It is drawn here
     as plain SVG (no Plotly, no network, so a rendered deck opens from
     file://) and exported by pptx.js as a real <c:chart> part that
     PowerPoint can restyle, retype and recolour natively.

     A chart born from a placed table keeps the card reference `ref`, as
     a figure keeps its provenance, so "Update figures from their
     sources" re-reads the numbers while the chart's position, type and
     colours stay as they are. The renderer never executes anything: the
     numbers came from a table someone already rendered.

     Limits: per-series colour editing happens in PowerPoint after
     export (the palette here is stable, so re-export keeps colours
     consistent). There is no embedded workbook part: values are cached
     in the chart XML, so PowerPoint renders and restyles it fully, but
     its "Edit Data" sheet needs the workbook. There is no 3D.

     The gallery, the legend's places, axis limits and the later types
     (horizontal bar, area, histogram, box plot, doughnut, waterfall) are
     in 47b-chart-types.js. */

  /* ---- the data model ------------------------------------------------ */
  var CHART_PALETTE=['#4fb3d9','#f0a848','#8fd18a','#e07a9a',
    '#b39ddb','#f2d16b'];
  /* ---- The deck's chart palette ----
     A chart's series take the deck's palette: once a theme has said what
     Accent, Warm, Lift and Calm are, the series are those, in that order.
     Until then they are the built-in six, so an untouched deck's charts
     do not change. A series' own colour still wins. One equal to the
     built-in palette's colour at its own place is treated as the
     palette's, not a choice (older decks have the built-in colours
     written into every series), unless the author picked it: a colour
     chosen in the chart pane's well carries `own`, so picking the amber
     back for series 2 under a theme keeps the amber. */
  function seriesOwn(se,si){
    var c=se&&se.color?String(se.color):'';
    return !!c&&(!!se.own
      ||c.toLowerCase()!==CHART_PALETTE[si%CHART_PALETTE.length]);
  }
  function chartPalette(){
    if(!['accent','warm','lift','calm'].some(function(k){
      return !!tokOwn(k);})) return CHART_PALETTE;
    var c=tokens().c;
    /* the fifth and sixth have no theme name, and the built-in pair is
       for a dark page, so on a light page they are the same two hues'
       light-page partners (SECTION_HUES) */
    var pg=paintSlide?pageBgOf(paintSlide):deckPageBg();
    return [c.accent,c.warm,c.lift,c.calm].concat(pageIsLight(pg)
      ?[SECTION_HUES[4][1],SECTION_HUES[5][1]]:CHART_PALETTE.slice(4,6));
  }
  function seriesColor(se,si,pal){
    if(seriesOwn(se,si)) return tokVal(String(se.color));
    pal=pal||chartPalette();
    return pal[si%pal.length];
  }
  function chartParse(a){
    var cats=(Array.isArray(a&&a.cats)?a.cats:[]).map(function(c){
      return String(c==null?'':c);});
    function nums(arr){
      return (Array.isArray(arr)?arr:[]).map(function(v){
        var n=Number(v);return isFinite(n)?n:0;});
    }
    function numsOrNull(arr){
      return (Array.isArray(arr)?arr:[]).map(function(v){
        if(v==null||v==='') return null;
        var n=Number(v);return isFinite(n)?n:null;});
    }
    /* raw values and a waterfall's steps keep their blanks; in a bar, an
       area or a pie a blank is 0 */
    var kd=(a&&a.ct)||'bar',blanks=/^(hist|box|waterfall)$/.test(kd);
    /* ...but in a line or a scatter a blank is a gap, not a point at 0 */
    var gaps=blanks||kd==='line'||kd==='scatter';
    function lim(v){
      if(v==null||v===''||typeof v==='boolean') return null;
      var n=Number(v);return isFinite(n)?n:null;
    }
    var pal=null;   /* asked once, and only if a series has no colour */
    var series=(Array.isArray(a&&a.series)?a.series:[])
      .map(function(se,si){
        if(!seriesOwn(se,si)&&!pal) pal=chartPalette();
        var o={name:String((se&&se.name)||('Series '+(si+1))),
          ys:gaps?numsOrNull(se&&se.ys):nums(se&&se.ys),
          color:seriesColor(se,si,pal)};
        /* what a series may also carry: a second axis, a trend line, a
           line drawn over a bar chart, error bars, a confidence band, and
           being hidden from the plot */
        if(se&&se.axis==='y2') o.axis='y2';
        if(se&&se.trend) o.trend='linear';
        if(se&&se.ct==='line') o.ct='line';
        if(se&&se.hide) o.hide=1;
        if(se&&se.cols&&typeof se.cols==='object'&&!blanks&&kd!=='area')
          o.cols=se.cols;
        if(se&&Array.isArray(se.err)&&se.err.length) o.err=numsOrNull(se.err);
        if(se&&se.band&&Array.isArray(se.band.lo)&&Array.isArray(se.band.hi))
          o.band={lo:numsOrNull(se.band.lo),hi:numsOrNull(se.band.hi)};
        /* the rows of a waterfall that are totals */
        if(kd==='waterfall'&&se&&Array.isArray(se.tot))
          o.tot=o.ys.map(function(_,i){return se.tot[i]?1:0;});
        return o;
      }).filter(function(se){return se.ys.length;});
    /* the totals are the rows', whichever series is drawn */
    if(kd==='waterfall'&&series.length&&series[0].tot)
      series.forEach(function(se){if(!se.tot) se.tot=series[0].tot;});
    var n=cats.length;
    series.forEach(function(se){n=Math.max(n,se.ys.length);});
    while(cats.length<n) cats.push(String(cats.length+1));
    /* One of a series' bars, points or slices may have a colour of its
       own: `cols`, {category: colour}, by the category's name for the
       reason a series is known by its. `pts` is what they come to, a
       colour or '' for each category. */
    series.forEach(function(o){
      var c=o.cols; if(!c) return;
      delete o.cols;
      var pts=cats.map(function(k){
        return Object.prototype.hasOwnProperty.call(c,k)&&c[k]
          ?tokVal(String(c[k])):'';});
      if(pts.some(Boolean)) o.pts=pts;
    });
    var stack=(a&&a.stack==='pct')?'pct':((a&&a.stack)?'std':'');
    var ylog=!!(a&&a.ylog);
    if((stack&&/^(bar|hbar|area)$/.test(kd))||blanks) ylog=false;
    return {cats:cats,series:series,
      numeric:n>0&&cats.every(function(c){
        return c!==''&&isFinite(Number(c));}),
      /* the chart-wide switches, normalised. Stacking wins over a log
         axis, decided here and nowhere else: a stack is a sum of parts
         and a log axis has no addition on it, so both cannot be honoured.
         Every reader of chartParse gets the same answer, and the pane
         says which lost. */
      stack:stack,
      ylog:ylog,labels:!!(a&&a.labels),
      xlab:String((a&&a.xlab)||''),ylab:String((a&&a.ylab)||''),
      y2lab:String((a&&a.y2lab)||''),
      /* where the legend stands, the axes' limits (null is automatic),
         and what one type or another may say */
      legpos:(a&&/^(top|right|bottom|left|inside)$/.test(a.legpos))
        ?a.legpos:'',
      ymin:lim(a&&a.ymin),ymax:lim(a&&a.ymax),
      y2min:lim(a&&a.y2min),y2max:lim(a&&a.y2max),
      xmin:lim(a&&a.xmin),xmax:lim(a&&a.xmax),
      xlog:!!(a&&a.xlog),
      bins:Math.max(0,Math.round(lim(a&&a.bins)||0)),
      binw:Math.max(0,lim(a&&a.binw)||0),
      hole:Math.max(10,Math.min(90,lim(a&&a.hole)||60)),
      rev:!!(a&&a.rev),mean:!!(a&&a.mean)};
  }
  /* what colour the i-th mark of a series is, and the i-th slice of one */
  function chartHueAt(se,i){return (se.pts&&se.pts[i])||se.color;}
  function chartSliceHue(se,i,pal){
    return (se&&se.pts&&se.pts[i])||pal[i%pal.length];}
  function chartStep(range){
    if(!(range>0)) return 1;
    var raw=range/4,mag=Math.pow(10,Math.floor(Math.log(raw)/Math.LN10));
    var r=raw/mag;
    return (r>=5?10:r>=2?5:r>=1?2:1)*mag;
  }
  /* ---- The arithmetic, pure so a test can run it ---- */
  /* the y scale for a set of values: linear from the data, zero forced
     when asked (a bar's length is its value), or log10 over the positive
     values with the axis snapped to whole decades */
  function chartScale(vals,opts){
    opts=opts||{};
    var lo=Infinity,hi=-Infinity;
    (vals||[]).forEach(function(v){
      if(v==null||!isFinite(v)) return;
      if(opts.log&&v<=0) return;
      if(v<lo) lo=v; if(v>hi) hi=v;
    });
    if(!isFinite(lo)||!isFinite(hi)){lo=opts.log?1:0;hi=opts.log?10:1;}
    if(opts.log){
      var da=Math.floor(Math.log(lo)/Math.LN10+1e-9);
      var db=Math.ceil(Math.log(hi)/Math.LN10-1e-9);
      if(db<=da) db=da+1;
      return {lo:Math.pow(10,da),hi:Math.pow(10,db),step:0,log:true,
        decades:[da,db]};
    }
    if(opts.zero){if(lo>0) lo=0; if(hi<0) hi=0;}
    if(hi===lo){lo-=0.5;hi+=0.5;}
    var step=chartStep(hi-lo);
    lo=Math.floor(lo/step)*step;hi=Math.ceil(hi/step)*step;
    return {lo:lo,hi:hi,step:step,log:false};
  }
  function chartTicks(sc){
    var out=[];
    if(sc.log){
      for(var d=sc.decades[0];d<=sc.decades[1];d++) out.push(Math.pow(10,d));
      /* limits inside one decade: the ends are the ticks */
      if(sc.lim&&out.length<2) out=[sc.lo].concat(out.filter(function(v){
        return v>sc.lo&&v<sc.hi;}),[sc.hi]);
      return out;
    }
    /* an axis given limits still ticks at round numbers */
    if(sc.lim){
      for(var t=Math.ceil(sc.lo/sc.step-1e-9)*sc.step;
        t<=sc.hi+sc.step*1e-9;t+=sc.step)
        out.push(chartTidy(t,sc.step));
      return out;
    }
    for(var g=sc.lo;g<=sc.hi+sc.step/2;g+=sc.step)
      out.push(chartTidy(g,sc.step));
    return out;
  }
  /* a tick without the dust adding steps leaves, however small the step:
     0.30000000000000004 is 0.3, and 2e-9 stays 2e-9 */
  function chartTidy(v,step){
    return Math.abs(v)<step*1e-6?0:Number(v.toPrecision(12));
  }
  /* where a value sits along its axis, 0..1; NaN when it cannot be
     placed (a non-positive value on a log axis) */
  function chartPos(sc,v){
    if(v==null||!isFinite(v)) return NaN;
    if(sc.log){
      if(!(v>0)) return NaN;
      return (Math.log(v)-Math.log(sc.lo))/(Math.log(sc.hi)-Math.log(sc.lo));
    }
    return (v-sc.lo)/(sc.hi-sc.lo);
  }
  /* least squares y = m x + b over the finite pairs, or null */
  function chartLinFit(xs,ys){
    var n=0,sx=0,sy=0,sxx=0,sxy=0;
    for(var i=0;i<xs.length&&i<ys.length;i++){
      if(ys[i]==null) continue;
      var x=+xs[i],y=+ys[i];
      if(!isFinite(x)||!isFinite(y)) continue;
      n++;sx+=x;sy+=y;sxx+=x*x;sxy+=x*y;
    }
    if(n<2) return null;
    var den=n*sxx-sx*sx;
    if(!den) return null;
    var m=(n*sxy-sx*sy)/den;
    return {m:m,b:(sy-m*sx)/n,n:n};
  }
  /* which rows a trend line runs between: the least x and the greatest,
     whatever order the rows are in */
  function chartTrendEnds(xs){
    var a=0,b=0;
    xs.forEach(function(x,i){if(x<xs[a]) a=i;if(x>xs[b]) b=i;});
    return [a,b];
  }
  /* stacked bars: each series' segment per category, positives piling
     up and negatives piling down; `pct` scales every stack to 100 */
  function chartStackTops(series,n,pct){
    var up=[],down=[],tot=[],i;
    for(i=0;i<n;i++){up[i]=0;down[i]=0;tot[i]=0;}
    if(pct) series.forEach(function(se){
      for(i=0;i<n;i++) tot[i]+=Math.abs(+se.ys[i]||0);});
    return series.map(function(se){
      var seg=[];
      for(i=0;i<n;i++){
        var v=+se.ys[i]||0;
        if(pct) v=tot[i]?v/tot[i]*100:0;
        if(v>=0){seg[i]={y0:up[i],y1:up[i]+v,v:v};up[i]+=v;}
        else{seg[i]={y0:down[i],y1:down[i]+v,v:v};down[i]+=v;}
      }
      return seg;
    });
  }
  /* A number is formatted against its neighbour, not against zero. Given
     the spacing it is read at (an axis step), this keeps exactly the
     places that tell one tick from the next, so an axis of 0, 0.005,
     0.01, 0.015 reads as itself rather than 0, 0, 0.01, 0.01. With no
     spacing to go on (a data label, a log decade) it keeps three
     significant figures, and every figure before the point: 1234 is 1234,
     not 1230. A number too long for the axis's margin is a power of ten
     (4e9, 1.5e-6). */
  function chartFmt(v,step){
    if(v==null||!isFinite(v)) return '';
    var s=Math.abs(+step||0);
    function tens(n){return n.toExponential().replace('e+','e');}
    if(s>0&&v&&(s<1e-6||s>=1e7))
      return tens(Number(v.toPrecision(Math.max(1,Math.min(12,
        1+Math.ceil(Math.log(Math.max(Math.abs(v),s)/s)/Math.LN10))))));
    if(s>0){
      var dp=Math.max(0,Math.min(6,
        Math.ceil(-Math.log(s)/Math.LN10)));
      var p=Math.pow(10,dp);
      return String(Math.round(v*p)/p);
    }
    if(v===0) return '0';
    var three=Number(v.toPrecision(3)),big=Math.abs(v);
    if(big<1e-5||(big>=1e8&&three===v)) return tens(three);
    return String(big>=100?Math.round(v):three);
  }
  function svgEl(tag){
    return document.createElementNS('http://www.w3.org/2000/svg',tag);
  }
  function svgText(x,y,str,size,fill,anchor){
    var t=svgEl('text');
    t.setAttribute('x',x);t.setAttribute('y',y);
    t.setAttribute('font-size',size);
    t.setAttribute('fill',fill);
    if(anchor) t.setAttribute('text-anchor',anchor);
    t.textContent=str;
    return t;
  }
  /* the whole picture, sized by viewBox so the box scales it; aspect
     comes from the annot's real page shape so a pie stays round */
  /* how many addressable series this chart has. One number, used by the
     timeline (extraStops) and by the renderer, so they cannot disagree
     about how many clicks a chart is worth. Pie is excluded: its slices
     are categories, and "reveal one category at a time" is a different
     feature. */
  /* Hidden series are not addressable. chartSvg draws no <g> for one, so
     counting it would spend a click of the slow reveal on nothing.
     Hiding a series therefore shortens the build, and a tie naming a
     hidden series stops resolving and fails open, like every other
     unresolvable tie. */
  function chartShownSeries(a){
    return chartParse(a).series.filter(function(se){return !se.hide;});
  }
  function chartSeriesCount(a){
    if(!a||a.k!=='chart'||/^(pie|doughnut|waterfall)$/.test(a.ct)) return 0;
    return chartShownSeries(a).length;
  }
  /* The names, in build order, and the one place they are read off.
     drawChart, the tie picker and seriesShows all address a series by
     name, so one function keeps them agreeing on what a series is
     called. Pie is excluded for the same reason as above: its slices are
     categories, not series. */
  function chartSeriesNames(a){
    if(!a||a.k!=='chart'||/^(pie|doughnut|waterfall)$/.test(a.ct)) return [];
    return chartShownSeries(a).map(function(se){return se.name;});
  }
  function chartSvg(a,s){
    var d=chartParse(a);
    /* the slide's own page, which a thumbnail of another slide may not
       share with the one on screen */
    var pg=pageOf(s||paintSlide||null);
    /* The drawing's units follow the box's real height, three units to
       four points, so a 9-unit label reads at about 12 pt on a big chart
       and 10 pt on a new one, never at 5. Kept between 160 and 300 so a
       small chart still has room to draw in. */
    var hPt=((a.h||24)/100)*pg.mm[1]*72/25.4;
    var H=Math.max(160,Math.min(300,Math.round(hPt*0.75)));
    var W=Math.max(120,Math.min(1200,Math.round(
      H*((a.w||30)*pg.mm[0])/(((a.h||24)||1)*pg.mm[1]))));
    var svg=svgEl('svg');
    svg.setAttribute('viewBox','0 0 '+W+' '+H);
    svg.setAttribute('class','an-chartsvg');
    svg.setAttribute('preserveAspectRatio','none');
    /* What each mark is, for the chart it turns into (47d): its kind, which
       of the categories it is at, and what else says where it goes -- an
       axis's value, the end a bar stands on, a slice's angles. Only a chart
       with steps has them (`key`); any other's markup is as short as ever. */
    var key=chsOf(a).length>0;
    function tag(el,m,c,more){
      if(!key) return el;
      el.setAttribute('data-m',m);
      if(c!=null) el.setAttribute('data-c',c);
      Object.keys(more||{}).forEach(function(k){
        if(more[k]!=null) el.setAttribute('data-'+k,more[k]);});
      return el;
    }
    if(key){
      svg.setAttribute('data-cats',JSON.stringify(d.cats));
      svg.setAttribute('data-log',(d.ylog?'y':'')+(d.xlog?'x':''));
    }
    /* ---- Which marks belong to which series ----
       Each series' marks go into their own `<g data-series="NAME">`, and
       everything that is not a series (title, gridlines, axis labels,
       category labels, the legend) goes into the skeleton group. That is
       the split the slow reveal needs: axes first, then one series at a
       time.

       Keyed by name, never by index. chartResyncAll replaces `a.series`
       wholesale on a refresh and carries the author's per-series colour
       across by matching `se.name`, so a build order keyed the same way
       survives a column being added, removed or reordered upstream.
       PowerPoint's animation list is keyed to shape index, which breaks
       when the data changes. */
    var gSkel=svgEl('g');
    gSkel.setAttribute('data-part','skeleton');
    svg.appendChild(gSkel);
    var gSeries={};
    function seriesG(name){
      var k=String(name==null?'':name);
      if(!gSeries[k]){
        var g=svgEl('g');
        g.setAttribute('data-series',k);
        svg.appendChild(g);
        gSeries[k]=g;
      }
      return gSeries[k];
    }
    /* The same series, cut at the plot's edges. With axis limits a line
       runs past them, and has to stop at the axis rather than over the
       labels; its points and its words are in seriesG and are drawn whole
       or not at all. A nested <svg> is used rather than a clipPath,
       because an id would be the same in the thumbnail, the print and the
       slide, and the first one hidden would blank the others. Without
       limits the two are one group. */
    var clipBox={},clipG={};
    function plotG(name,over){
      if(!lim) return seriesG(name);
      var k=String(name==null?'':name),w=over?'over':'under';
      if(!clipBox[w]){
        var c=clipBox[w]=svgEl('svg');
        c.setAttribute('x',L);c.setAttribute('y',T);
        c.setAttribute('width',Math.max(1,R-L));
        c.setAttribute('height',Math.max(1,B-T));
        c.setAttribute('viewBox',[L,T,Math.max(1,R-L),
          Math.max(1,B-T)].join(' '));
        c.setAttribute('overflow','hidden');
        clipG[w]={};
        /* error bars and trend lines go over the bars, the rest behind
           the points */
        if(over) svg.appendChild(c);
        else svg.insertBefore(c,gSkel.nextSibling);
      }
      if(!clipG[w][k]){
        var g=svgEl('g');
        g.setAttribute('data-series',k);
        clipBox[w].appendChild(g);
        clipG[w][k]=g;
      }
      return clipG[w][k];
    }
    /* The page's ink, not the editor's. Title, axis labels, legend and
       gridlines follow whether the page is light (as buildPrintRoot and
       the pptx exporter do through pageIsLight); the dark chrome's
       colours would be unreadable on a white page such as a poster. */
    /* And the slide's page and the deck's colours. They are chosen from
       the slide's own page (a slide with its own white background gets
       dark labels) and from the theme (Body text, Quiet, Lines and
       edges), not from literals. slideLook answers both, page by page. */
    var lk=slideLook(s||paintSlide||null);
    var ink=lk.chartInk,dim=lk.quiet,grid=lk.grid,axis=lk.axis;
    var pal=chartPalette();
    /* a hidden series keeps its place in the data (ties and builds still
       count it) but draws nothing */
    var shown=d.series.filter(function(se){return !se.hide;});
    var kd=chartKind(a),across=kd==='hbar';
    var hasY2=chartY2Ok(kd)&&!(kd==='area'&&d.stack)
      &&shown.some(function(se){return se.axis==='y2';});
    /* a bar chart on its side still names its categories with xlab and
       its values with ylab; they change edges with the bars */
    var T=(a.title?(d.labels?35:30):12),B=H-30-((across?d.ylab:d.xlab)?14:0);
    var L=46+((across?d.xlab:d.ylab)?16:0);
    var R=W-12-(hasY2?(d.y2lab?56:40):0);
    if(a.title) gSkel.appendChild(
      tag(svgText(W/2,19,String(a.title),15,ink,'middle'),'t'));
    /* what the added chart types put in the frame (47b) */
    var more=shown.length?chartExtra(a,d,shown,pal):null;
    if(!shown.length||(more&&more.none)){
      svg.appendChild(svgText(W/2,H/2,'No numbers yet',12,dim,'middle'));
      return svg;
    }
    /* the legend first: where it stands is room the plot does not have */
    var legF={W:W,H:H,L:L,R:R,T:T,B:B,x0:chartPieLike(kd)?12:L,tag:tag,
      titled:!!a.title,dim:dim,grid:grid,
      paper:/^#[0-9a-f]{6}$/i.test(lk.page||'')?lk.page
        :(lk.light?'#ffffff':'#0b141d')};
    var legPlan=chartLegendOn(a,shown.length)
      ?chartLegendPlan(chartLegendItems(a,d,shown,pal,hasY2),
        d.legpos,legF):null;
    if(legPlan){L=legPlan.L;R=legPlan.R;T=legPlan.T;B=legPlan.B;}
    function legendIn(){
      if(legPlan) chartLegendDraw(legPlan,function(se){
        if(!se) return svg;
        if(!legPlan.panel) return seriesG(se.name);
        /* over the panel, which is over the marks */
        var g=svgEl('g');
        g.setAttribute('data-series',se.name);
        svg.appendChild(g);
        return g;
      },legF);
    }
    var midX=legPlan&&(d.legpos==='left'||d.legpos==='right')?(L+R)/2:W/2;
    /* are there limits to keep the marks inside? (47b, axis LIMITS) */
    var lim=false;
    function lims(a1,a2){if(a1!=null||a2!=null) lim=true;}
    if(kd==='doughnut'){
      chartDrawDoughnut({a:a,d:d,svg:svg,shown:shown,pal:pal,tag:tag,
        L:L,R:R,T:T,B:B,cx:midX});
      legendIn();
      return svg;
    }
    if(across){
      chartDrawHbar({a:a,d:d,svg:svg,gSkel:gSkel,seriesG:seriesG,tag:tag,
        shown:shown,W:W,L:L,R:R,T:T,B:B,ink:ink,dim:dim,grid:grid,axis:axis});
      legendIn();
      return svg;
    }
    if(a.ct==='pie'){
      var ys=shown[0].ys.map(function(v){return Math.max(0,v);});
      var tot=ys.reduce(function(x,y){return x+y;},0)||1;
      var cx=midX,cy=(T+B)/2,r=Math.min(R-L,B-T)/2;
      var a0=-Math.PI/2;
      ys.forEach(function(v,i){
        /* a whole circle is an arc back to where it began, which draws
           nothing: stop a hair short */
        var a1=a0+(v/tot>0.99999?0.99999:v/tot)*2*Math.PI;
        var p=svgEl('path');
        var x0=cx+r*Math.cos(a0),y0=cy+r*Math.sin(a0);
        var x1=cx+r*Math.cos(a1),y1=cy+r*Math.sin(a1);
        p.setAttribute('d','M'+cx+' '+cy+' L'+x0+' '+y0
          +' A'+r+' '+r+' 0 '+((a1-a0)>Math.PI?1:0)+' 1 '
          +x1+' '+y1+' Z');
        p.setAttribute('fill',chartSliceHue(shown[0],i,pal));
        svg.appendChild(tag(p,'v',i,{s:shown[0].name,
          arc:[cx,cy,0,r,a0,a1].join(' ')}));
        /* a slice's share, when labels are on */
        if(d.labels&&v>0){
          var am=(a0+a1)/2,lr=r*0.62;
          svg.appendChild(tag(svgText(cx+lr*Math.cos(am),
            cy+lr*Math.sin(am)+4,Math.round(v/tot*100)+'%',10,'#fff',
            'middle'),'n',i,{s:shown[0].name}));
        }
        a0=a1;
      });
      /* a pie's legend is its categories, one colour each */
      legendIn();
      return svg;
    }
    /* ---- The scales ----
       From the data. A series of 95..105 must not get an axis of 0..105
       and draw as a flat line in the top tenth of the plot. Zero is still
       forced for bars, where it is not a preference: a bar's length is
       its value, and a bar chart cut off above zero misstates every
       comparison. A line or a scatter says where the points are, and
       cropping to them is the honest scale.
       There is a second axis on the right for series that ask for it, a
       log axis when asked, and a stacked scale that is the sum of the
       stack, not the tallest member. Error bars and bands are part of the
       data's extent, so nothing is clipped. */
    /* the x each point sits at, hoisted above the scale: the trend
       line's endpoints depend on it, and the scale has to cover them */
    var isBar=(a.ct==='bar'),isArea=(kd==='area');
    var xsPre=d.numeric&&!isBar&&!isArea&&!more
      ?d.cats.map(function(c){return Number(c);}):null;
    var barSeries=shown.filter(function(se){
      return !(isBar&&se.ct==='line');});
    var lineOver=isBar?shown.filter(function(se){return se.ct==='line';}):[];
    var stacked=(isBar||isArea)&&!!d.stack;   /* d.ylog is false then */
    var n=d.cats.length;
    /* the words along the bottom of the added types, and how deep they
       are: two lines move the plot up, so they are known before anything
       is placed on it */
    var words=null;
    if(isArea||(more&&more.cats)){
      var wcats=isArea?d.cats:more.cats;
      /* an area's first and last names stand inside its ends, half a name
         nearer their neighbours */
      words=chartCatWords(wcats,(R-L)/Math.max(1,isArea
        ?(wcats.length-1)*1.5:wcats.length));
    } else if(!xsPre&&!more&&n&&d.cats.some(function(c){
      return (R-L)/n>=49?c.length>9:Math.min(9,c.length)*5+4>(R-L)/n;})){
      /* also the category words of a bar, a line and a scatter, cut to
         the room each has, and every second or third name where there is
         room for no more */
      words=chartCatWords(d.cats,(R-L)/n);
    }
    if(words&&words.two) B-=10;
    function extent(list){
      var vals=[];
      list.forEach(function(se){
        se.ys.forEach(function(v,i){
          vals.push(v);
          if(v!=null&&se.err&&se.err[i]!=null){vals.push(v-se.err[i]);vals.push(v+se.err[i]);}
          if(se.band){vals.push(se.band.lo[i]);vals.push(se.band.hi[i]);}
        });
        /* the fitted ends too: a regression line runs past the points it
           was fitted to, so an axis sized to the points alone would draw
           it across the category labels */
        if(se.trend&&se.ys.length>1){
          var xv=se.ys.map(function(_,i){return xsPre?xsPre[i]:i;});
          var ft=chartLinFit(xv,se.ys);
          if(ft){
            chartTrendEnds(xv).forEach(function(k){
              vals.push(ft.m*xv[k]+ft.b);});
          }
        }
      });
      return vals;
    }
    /* What a stack cannot show. A band and a trend line both describe a
       series' own values, but a stacked segment is drawn at a running
       total, so drawing them would put a band in data units over an axis
       in cumulative units. They stand down on a stack and the pane says
       so. An error bar can be honest, around the segment's top, except
       on a 100% stack where the segment is a share and the error is
       not. */
    var stackErrOK=stacked&&d.stack!=='pct';
    var prim=shown.filter(function(se){return se.axis!=='y2';});
    var sec=shown.filter(function(se){return se.axis==='y2';});
    var segs=null,pvals;
    if(stacked){
      var stackSeries=barSeries.filter(function(se){
        return isArea||se.axis!=='y2';});
      segs=chartStackTops(stackSeries,n,d.stack==='pct');
      pvals=[];
      segs.forEach(function(sg,si2){
        var es=stackSeries[si2];
        sg.forEach(function(s2,i2){
          pvals.push(s2.y0);pvals.push(s2.y1);
          /* an error bar on a stacked segment is drawn around the
             segment's TOP, so the axis has to reach it */
          if(stackErrOK&&es&&es.err&&es.err[i2]!=null){
            pvals.push(s2.y1-es.err[i2]);pvals.push(s2.y1+es.err[i2]);}
        });
      });
      pvals=pvals.concat(extent(lineOver.filter(function(se){
        return se.axis!=='y2';})));
    } else pvals=extent(prim);
    if(more) pvals=more.vals;
    /* a whole of shares can add up to a hair over 100, which would
       stretch the axis to 150 */
    if(stacked&&d.stack==='pct') pvals=pvals.map(function(v){
      return Math.round(v*1e9)/1e9;});
    var scY=chartScale(pvals,{log:d.ylog,zero:isBar&&!d.ylog});
    var scY2=hasY2?chartScale(extent(sec),{log:false,zero:isBar}):null;
    /* an area and a waterfall are measured from zero as a bar is; then
       the author's limits, if there are any */
    var fromZero=isBar||isArea||!!(more&&more.zero);
    if(fromZero&&!isBar){
      scY=chartScale(pvals,{log:d.ylog,zero:!d.ylog});
      if(scY2) scY2=chartScale(extent(sec),{log:false,zero:true});
    }
    scY=chartLimit(scY,pvals,d.ymin,d.ymax,fromZero);
    lims(d.ymin,d.ymax);
    if(scY2){
      scY2=chartLimit(scY2,extent(sec),d.y2min,d.y2max,fromZero);
      lims(d.y2min,d.y2max);
    }
    function Y(v,se){
      var sc=(se&&se.axis==='y2'&&scY2)?scY2:scY;
      var f=chartPos(sc,v);
      return isFinite(f)?B-f*(B-T):NaN;
    }
    /* inside the limits: a mark held to the plot, and a point drawn or
       not. Both say yes to everything when there are none. */
    function cl(y){return lim?Math.max(T,Math.min(B,y)):y;}
    function inY(y){return !lim||(y>=T-0.5&&y<=B+0.5);}
    var yZero=isFinite(Y(0))?cl(Y(0)):B;
    chartTicks(scY).forEach(function(g){
      var gl=svgEl('line');
      gl.setAttribute('x1',L);gl.setAttribute('x2',R);
      gl.setAttribute('y1',Y(g));gl.setAttribute('y2',Y(g));
      gl.setAttribute('stroke',g===0?axis:grid);
      tag(gl,'g',null,{v:g});
      gSkel.appendChild(gl);
      gSkel.appendChild(tag(svgText(L-5,Y(g)+3,chartFmt(g,scY.step),9,dim,
        'end'),'y',null,{v:g}));
    });
    if(scY2) chartTicks(scY2).forEach(function(g){
      var f=chartPos(scY2,g),yy=B-f*(B-T);
      gSkel.appendChild(tag(svgText(R+5,yy+3,chartFmt(g,scY2.step),9,dim,
        'start'),'y2',null,{v:g}));
    });
    /* axis titles */
    if(d.ylab){
      var yl=svgText(0,0,d.ylab,10,dim,'middle');
      yl.setAttribute('transform','translate('+(L-51)+','+((T+B)/2)
        +') rotate(-90)');
      gSkel.appendChild(tag(yl,'ly'));
    }
    if(d.y2lab&&hasY2){
      var yl2=svgText(0,0,d.y2lab,10,dim,'middle');
      yl2.setAttribute('transform','translate('+(R+56)+','+((T+B)/2)
        +') rotate(90)');
      gSkel.appendChild(tag(yl2,'l2'));
    }
    var xs=xsPre;
    var xlo=xs?Math.min.apply(null,xs):0;
    var xhi=xs?Math.max.apply(null,xs):Math.max(1,n-1);
    if(xhi===xlo) xhi=xlo+1;
    /* a scatter's number axis takes limits and a log scale too */
    var scX=null;
    if(xs&&kd==='scatter'&&(d.xlog||d.xmin!=null||d.xmax!=null)){
      scX=d.xlog&&xs.some(function(v){return v>0;})
        ?chartScale(xs,{log:true})
        :{lo:xlo,hi:xhi,step:chartStep(xhi-xlo),log:false};
      scX=chartLimit(scX,xs,d.xmin,d.xmax,false);
      lims(d.xmin,d.xmax);
    }
    if(d.xlab) gSkel.appendChild(tag(svgText((L+R)/2,
      B+27+(words&&words.two?10:0),d.xlab,10,dim,'middle'),'lx'));
    function X(i){
      if(scX){
        var fx=chartPos(scX,xs[i]);
        return isFinite(fx)?L+fx*(R-L):NaN;
      }
      if(isArea) return n>1?L+i/(n-1)*(R-L):(L+R)/2;
      return xs?L+(xs[i]-xlo)/(xhi-xlo)*(R-L)
        :L+(i+0.5)/n*(R-L);
    }
    function inX(x){
      return isFinite(x)&&(!lim||(x>=L-0.5&&x<=R+0.5));}
    /* category labels (numeric x draws its own ticks) */
    if(scX){
      chartTicks(scX).forEach(function(v){
        gSkel.appendChild(tag(svgText(L+chartPos(scX,v)*(R-L),B+13,
          chartFmt(v,scX.step),9,dim,'middle'),'x',null,{v:v}));});
    } else if(words){
      if(isArea) words.lines.forEach(function(ls,i){
        /* the first and the last stand on the axis's ends, inside it */
        if(ls) ls.forEach(function(t,j){
          gSkel.appendChild(tag(svgText(X(i),B+13+j*10,t,9,dim,
            n<2?'middle':i===0?'start':i===n-1?'end':'middle'),
            'c'+j,i));});
      });
      else {
        /* a box plot's words are its groups', which are its series */
        if(key&&more) svg.setAttribute('data-cats',JSON.stringify(more.cats));
        chartCatDraw(gSkel,words,function(i){
          return L+(i+0.5)/words.lines.length*(R-L);},B+13,dim,tag);
      }
    } else if(more){
      /* a histogram's axis is its own (47b) */
    } else if(xs){
      /* the axis ends at its points, not at round numbers, so a coarse
         step could leave one number on it, or none */
      var xstep=chartStep(xhi-xlo);
      if((xhi-xlo)/xstep<4) xstep=chartStep((xhi-xlo)/2);
      for(var xv=Math.ceil(xlo/xstep)*xstep;xv<=xhi+xstep/2;xv+=xstep){
        var px=L+(xv-xlo)/(xhi-xlo)*(R-L);
        gSkel.appendChild(tag(svgText(px,B+13,chartFmt(xv,xstep),9,dim,
          'middle'),'x',null,{v:+xv.toPrecision(12)}));
      }
    } else {
      d.cats.forEach(function(c,i){
        gSkel.appendChild(tag(svgText(X(i),B+13,
          c.length>9?c.slice(0,8)+'…':c,9,dim,'middle'),'c0',i));
      });
    }
    /* ---- the marks --------------------------------------------------- */
    function band(se){
      if(!se.band||stacked) return;
      var pts=[],back=[],on=[];
      se.ys.forEach(function(v,i){
        var yh=Y(se.band.hi[i],se),ylo=Y(se.band.lo[i],se);
        if(!isFinite(yh)||!isFinite(ylo)) return;
        pts.push(X(i)+','+yh);back.unshift(X(i)+','+ylo);on.push(i);
      });
      if(pts.length<2) return;
      var pg2=svgEl('polygon');
      pg2.setAttribute('points',pts.concat(back).join(' '));
      pg2.setAttribute('fill',se.color);
      pg2.setAttribute('fill-opacity','0.18');
      pg2.setAttribute('stroke','none');
      plotG(se.name).appendChild(tag(pg2,'b',null,{on:on.join(' ')}));
    }
    function errBars(se,xAt){
      if(!se.err) return;
      var g=plotG(se.name,1);
      se.ys.forEach(function(v,i){
        var e=se.err[i];
        if(v==null||e==null||!(e>0)) return;
        var y1=Y(v-e,se),y2=Y(v+e,se),x=xAt(i);
        if(!isFinite(y1)||!isFinite(y2)||!inX(x)) return;
        var ln=svgEl('path');
        ln.setAttribute('d','M'+x+' '+y1+'V'+y2+'M'+(x-4)+' '+y1+'h8'
          +'M'+(x-4)+' '+y2+'h8');
        ln.setAttribute('stroke',ink);ln.setAttribute('stroke-width',1);
        ln.setAttribute('fill','none');ln.setAttribute('opacity','0.8');
        g.appendChild(tag(ln,'e',i));
      });
    }
    function trend(se,xAt){
      if(!se.trend||stacked) return;
      var xv=se.ys.map(function(_,i){return xs?xs[i]:i;});
      var fit=chartLinFit(xv,se.ys);
      if(!fit) return;
      var ends=chartTrendEnds(xv),i0=ends[0],i1=ends[1];
      var ya=Y(fit.m*xv[i0]+fit.b,se),yb=Y(fit.m*xv[i1]+fit.b,se);
      if(!isFinite(ya)||!isFinite(yb)) return;
      if(!scX&&(!isFinite(xAt(i0))||!isFinite(xAt(i1)))) return;
      var ln=svgEl('line');
      /* along a log axis a straight line is a curve */
      if(scX&&scX.log){
        var bits=[],xa=Math.max(scX.lo,Math.min.apply(null,xv)),
          xb=Math.min(scX.hi,Math.max.apply(null,xv));
        for(var q=0;q<=24;q++){
          var qx=xa*Math.pow(xb/xa,q/24),qy=Y(fit.m*qx+fit.b,se);
          if(isFinite(qy)) bits.push((L+chartPos(scX,qx)*(R-L))+','+qy);
        }
        ln=svgEl('polyline');ln.setAttribute('points',bits.join(' '));
        ln.setAttribute('fill','none');
      }
      ln.setAttribute('x1',xAt(i0));ln.setAttribute('y1',ya);
      ln.setAttribute('x2',xAt(i1));ln.setAttribute('y2',yb);
      ln.setAttribute('stroke',se.color);ln.setAttribute('stroke-width',1.5);
      ln.setAttribute('stroke-dasharray','5 3');
      plotG(se.name,1).appendChild(tag(ln,'r'));
    }
    /* `where`: true above the mark, 'mid' on it, false below. The stacked
       branch adds its own +4, so a label can land on the series below for
       a segment shorter than about 30px. */
    function label(se,x,y,v,where,i){
      if(!d.labels||!isFinite(y)) return;
      var yy=where===true?y-4:where==='mid'?y+3:y+11;
      seriesG(se.name).appendChild(
        tag(svgText(x,yy,chartFmt(v),9,ink,'middle'),'n',i));
    }
    function lineOf(se,xAt){
      var gl2=seriesG(se.name);
      /* one run of points to a line: a blank breaks it */
      var runs=[[]];
      se.ys.forEach(function(v,i){
        if(v==null){runs.push([]);return;}
        var y=Y(v,se);
        if(isFinite(y)) runs[runs.length-1].push([xAt(i)+','+y,i]);});
      function part(pts,j){
        return pts.map(function(q){return q[j];}).join(' ');}
      runs.forEach(function(pts,ri){
        if(!pts.length&&ri) return;
        var pl=svgEl('polyline');
        pl.setAttribute('points',part(pts,0));
        pl.setAttribute('fill','none');
        pl.setAttribute('stroke',se.color);
        pl.setAttribute('stroke-width',2);
        (lim?plotG(se.name):gl2).appendChild(pts.length
          ?tag(pl,'l',null,{on:part(pts,1)}):pl);
      });
      se.ys.forEach(function(v,i){
        var y=Y(v,se); if(!isFinite(y)||!inY(y)) return;
        var c=svgEl('circle');
        c.setAttribute('cx',xAt(i));c.setAttribute('cy',y);
        c.setAttribute('r',2.6);c.setAttribute('fill',chartHueAt(se,i));
        gl2.appendChild(tag(c,'v',i));
        label(se,xAt(i),y,v,true,i);
      });
    }
    /* an area, filled down to zero or, stacked, down to the series under
       it */
    function areaOf(se,si){
      var up=[],down=[],on=[],gA=seriesG(se.name);
      se.ys.forEach(function(v,i){
        var y0=stacked?Y(segs[si][i].y0):Y(0,se);
        var y1=stacked?Y(segs[si][i].y1):Y(v,se);
        if(!isFinite(y0)) y0=B;
        if(!isFinite(y1)) return;
        up.push(X(i)+','+y1);down.unshift(X(i)+','+y0);on.push(i);
      });
      if(!up.length) return;
      var at=on.join(' ');
      if(up.length<2){        /* one category is a point, not an area */
        var dot=svgEl('circle'),xy=up[0].split(',');
        dot.setAttribute('cx',xy[0]);dot.setAttribute('cy',xy[1]);
        dot.setAttribute('r',3);dot.setAttribute('fill',se.color);
        gA.appendChild(tag(dot,'v',on[0]));
      }
      var pgA=svgEl('polygon');
      pgA.setAttribute('points',up.concat(down).join(' '));
      pgA.setAttribute('fill',se.color);
      pgA.setAttribute('fill-opacity',stacked?'0.85':'0.4');
      plotG(se.name).appendChild(tag(pgA,'a',null,{on:at}));
      var plA=svgEl('polyline');
      plA.setAttribute('points',up.join(' '));
      plA.setAttribute('fill','none');
      plA.setAttribute('stroke',se.color);
      plA.setAttribute('stroke-width',stacked?1:2);
      plotG(se.name).appendChild(tag(plA,'l',null,{on:at}));
      if(d.labels) se.ys.forEach(function(v,i){
        var y0=stacked?Y(segs[si][i].y0):NaN;
        var y1=stacked?Y(segs[si][i].y1):Y(v,se);
        if(!isFinite(y1)||!inY(y1)) return;
        /* on its own band, where the band holds it */
        if(stacked&&Math.abs(y1-y0)<11) return;
        gA.appendChild(tag(svgText(X(i)+(n<2?0:i===0?4:i===n-1?-4:0),
          stacked?(y0+y1)/2+3:v<0?y1+11:y1-4,
          stacked&&d.stack==='pct'?String(Math.round(segs[si][i].v))
            :chartFmt(v),9,stacked?chartOnInk(se.color):ink,
          n<2?'middle':i===0?'start':i===n-1?'end':'middle'),'n',i));
      });
    }
    if(more){
      more.draw({L:L,R:R,T:T,B:B,ink:ink,dim:dim,Y:Y,cl:cl,
        inY:function(v){return inY(Y(v));},gSkel:gSkel,
        seriesG:seriesG,plotG:plotG,tag:tag});
      legendIn();
      return svg;
    }
    if(isArea){
      shown.forEach(areaOf);
      shown.forEach(function(se){
        if(!stacked){errBars(se,X);trend(se,X);}});
      legendIn();
      return svg;
    }
    shown.forEach(band);                     /* bands sit behind everything */
    if(a.ct==='line'){
      shown.forEach(function(se){lineOf(se,X);errBars(se,X);trend(se,X);});
    } else if(a.ct==='scatter'){
      shown.forEach(function(se){
        var gs=seriesG(se.name);
        se.ys.forEach(function(v,i){
          var y=Y(v,se); if(!isFinite(y)||!inY(y)||!inX(X(i))) return;
          var c=svgEl('circle');
          c.setAttribute('cx',X(i));c.setAttribute('cy',y);
          c.setAttribute('r',3.4);c.setAttribute('fill',chartHueAt(se,i));
          gs.appendChild(tag(c,'v',i));
          label(se,X(i),y,v,true,i);
        });
        errBars(se,X);trend(se,X);
      });
    } else {   /* bar, the default */
      var gw=(R-L)/n;
      if(stacked){
        var stackSeries2=barSeries.filter(function(se){return se.axis!=='y2';});
        var bw0=gw*0.72;
        stackSeries2.forEach(function(se,si){
          var gb=seriesG(se.name);
          var xMid=function(i){return L+i*gw+gw*0.14+bw0/2;};
          segs[si].forEach(function(sg,i){
            var y0=cl(Y(sg.y0)),y1=cl(Y(sg.y1));
            if(!isFinite(y0)||!isFinite(y1)) return;
            if(lim&&y0===y1) return;        /* past the axis's limits */
            var b=svgEl('rect');
            b.setAttribute('x',L+i*gw+gw*0.14);
            b.setAttribute('y',Math.min(y0,y1));
            b.setAttribute('width',Math.max(1,bw0-1));
            b.setAttribute('height',Math.max(0.5,Math.abs(y1-y0)));
            b.setAttribute('fill',chartHueAt(se,i));
            gb.appendChild(tag(b,'v',i,{z:y0}));
            if(sg.v) label(se,xMid(i),(y0+y1)/2,
              d.stack==='pct'?Math.round(sg.v):se.ys[i],'mid',i);
            /* around the segment's top, in the stack's own units */
            if(stackErrOK&&se.err&&se.err[i]!=null&&se.err[i]>0){
              var ea=cl(Y(sg.y1-se.err[i])),eb2=cl(Y(sg.y1+se.err[i]));
              if(isFinite(ea)&&isFinite(eb2)){
                var el2=svgEl('path');
                el2.setAttribute('d','M'+xMid(i)+' '+ea+'V'+eb2
                  +'M'+(xMid(i)-4)+' '+ea+'h8M'+(xMid(i)-4)+' '+eb2+'h8');
                el2.setAttribute('stroke',ink);
                el2.setAttribute('stroke-width',1);
                el2.setAttribute('fill','none');
                el2.setAttribute('opacity','0.8');
                gb.appendChild(tag(el2,'e',i));
              }
            }
          });
        });
        /* a y2 bar in a stacked chart stands beside the stack */
        barSeries.filter(function(se){return se.axis==='y2';})
          .forEach(function(se){
            var gb=seriesG(se.name),bw2=gw*0.2;
            se.ys.forEach(function(v,i){
              var y=cl(Y(v,se)),z=cl(Y(0,se)); if(!isFinite(y)) return;
              var b=svgEl('rect');
              b.setAttribute('x',L+i*gw+gw*0.86-bw2);
              b.setAttribute('y',Math.min(y,z));
              b.setAttribute('width',Math.max(1,bw2-1));
              b.setAttribute('height',Math.max(0.5,Math.abs(y-z)));
              b.setAttribute('fill',chartHueAt(se,i));
              gb.appendChild(tag(b,'v',i,{z:z}));
            });
          });
      } else {
        var ns=barSeries.length||1,bw=gw*0.72/ns;
        barSeries.forEach(function(se,si){
          var gb=seriesG(se.name);
          var xAt=function(i){return L+i*gw+gw*0.14+si*bw+bw/2;};
          se.ys.forEach(function(v,i){
            var y=cl(Y(v,se));
            var z=se.axis==='y2'?cl(Y(0,se)):yZero;
            if(!isFinite(z)) z=B;
            if(!isFinite(y)){
              /* a value the axis cannot place (log, non-positive) */
              if(d.ylog&&!(v>0)) return;
              y=B;
            }
            if(lim&&y===z&&v) return;       /* past the axis's limits */
            var b=svgEl('rect');
            b.setAttribute('x',xAt(i)-bw/2);
            b.setAttribute('y',Math.min(y,z));
            b.setAttribute('width',Math.max(1,bw-1));
            b.setAttribute('height',Math.max(0.5,Math.abs(y-z)));
            b.setAttribute('fill',chartHueAt(se,i));
            gb.appendChild(tag(b,'v',i,{z:z}));
            label(se,xAt(i),Math.min(y,z),v,true,i);
          });
          errBars(se,xAt);trend(se,xAt);
        });
      }
      /* a line drawn over the bars (the combo chart), on its own axis when
         it asks for one */
      lineOver.forEach(function(se){lineOf(se,X);errBars(se,X);trend(se,X);});
    }
    /* the legend entry travels with its series: a key naming a line the
       audience cannot see yet would spoil the slow reveal. The layout is
       still computed for every series, so nothing reflows as they
       arrive. */
    if(clipBox.over) svg.appendChild(clipBox.over);
    legendIn();
    return svg;
  }
  /* The numbers being typed in the pop-up, drawn in place of a chart's own
     while it is open. They are in the presentation only once applied: an
     undo step or a save made meanwhile holds the chart's own numbers. */
  var chartTrial=null;      /* {a, k: which of its steps, cats, series} */
  function chartSeen(a,k){
    var v=chsAt(a,k),t=chartTrial;
    return !t||t.a!==a||t.k!==k?v
      :Object.assign({},v,{cats:t.cats,series:t.series});
  }
  function drawChart(layer,s,a,i,place){
    var d2=document.createElement('div');
    d2.className='an-item an-chart'+(selAnnot===i?' sel':'');
    var ap=anchorPos(a,a.w,a.h);
    d2.style.left=ap.x+'%';d2.style.top=ap.y+'%';
    d2.style.width=(a.w||30)+'%';d2.style.height=(a.h||24)+'%';
    applyCommon(d2,a);
    d2.setAttribute('data-idx',i);
    /* itself, or what it has become (47c) */
    var step=chsNow(s,a,layer),v=chartSeen(a,step),svg=chartSvg(v,s);
    /* The series reveal. The axes are computed from all the data before a
       single mark is drawn, so they are fixed from the first frame: the
       plot does not rescale and jump as you step through it, and the
       lines arrive into a fixed frame. Hidden with visibility, not
       display: a hidden <g> still occupies its place in the layout, so
       nothing reflows as series arrive. */
    var shown=chartSeriesShown(s,a);
    var names=step?[]:chartSeriesNames(v);
    if(shown<names.length){
      names.forEach(function(nm,si){
        if(si<shown) return;
        /* its lines and its words may be in two groups (plotG) */
        [].forEach.call(svg.querySelectorAll('g[data-series="'+String(nm)
          .replace(/"/g,'\\"')+'"]'),function(g){
          g.style.visibility='hidden';});
      });
    }
    d2.appendChild(svg);
    /* the handles every other object has, so the chart can be sized
       without typing W and H */
    if(mode==='edit'){d2.appendChild(mkResize(null,0,a));
      d2.appendChild(mkRotate());}
    if(place) place(d2); else layer.appendChild(d2);
    if(step) chsPlay(layer._mopc,s,a,i,d2,step);
  }

  /* ---- born from a table --------------------------------------------- */
  /* a cell as a number, or null: as a spreadsheet copies one (1,234, £40,
     12%, (5) for -5), with a unit after it or not */
  function chartCellNum(v){
    var s=String(v==null?'':v).trim();
    if(!s) return null;
    if(isFinite(Number(s))) return Number(s);
    var m=/^(\()?\s*([-+\u2212]?)\s*[$\u00a3\u20ac\u00a5]?\s*(\d{1,3}(?:[, \u00a0\u2009\u202f]\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?|\.\d+)\s*(?:%|[a-zA-Z\u00b0\u00b5\/\u00b2\u00b3]{0,6})\s*(\))?$/
      .exec(s);
    if(!m||!m[1]!==!m[4]) return null;
    var n=Number(m[3].replace(/[^\d.]/g,''));
    return (m[1]||m[2]==='-'||m[2]==='\u2212')?-n:n;
  }
  /* rows of strings -> {cats, series}: first row is the header (series
     names), first column the categories. A header the table does not
     have (every cell numeric, and not a row of years or one with its
     corner blank) is invented as Series 1..n. */
  function chartFromRows(rows,ct){
    rows=(rows||[]).filter(function(r){
      return Array.isArray(r)&&r.length;});
    /* a histogram's and a box plot's columns are all values: with no
       column of labels in front (a table of one column, or one whose
       first column has a name and numbers), one is counted out for
       them */
    var raw=/^(hist|box)$/.test(ct||''),steps=ct==='waterfall';
    /* where a blank is no value rather than 0 */
    var gaps=raw||steps||ct==='line'||ct==='scatter';
    function isNum(v){return chartCellNum(v)!=null;}
    if(raw&&rows.length>1&&(rows[0].length===1||(String(rows[0][0]||'')!==''
      &&rows.slice(1).every(function(r){
        return r[0]===''||r[0]==null||isNum(r[0]);}))))
      rows=rows.map(function(r,i){return [i?String(i):''].concat(r);});
    if(rows.length<2||rows[0].length<2) return null;
    var head=rows[0].map(function(v){return String(v==null?'':v);});
    var headIsData=head[0].trim()!==''&&head.slice(1).every(isNum)
      &&!head.slice(1).every(function(v){
        return /^\s*(1[5-9]|2[01])\d\d\s*$/.test(v);});
    var body=headIsData?rows:rows.slice(1);
    var names=headIsData
      ?head.slice(1).map(function(_,i){return 'Series '+(i+1);})
      :head.slice(1);
    /* no colour is stamped: a series with none takes the deck's chart
       palette when it is drawn (chartPalette) */
    var cats=[],series=names.map(function(nm,i){
      return {name:nm||('Series '+(i+1)),ys:[]};});
    body.forEach(function(r,ri){
      cats.push(String(r[0]==null?'':r[0])||(raw?String(ri+1):''));
      series.forEach(function(se,si){
        var v=chartCellNum(r[si+1]);
        se.ys.push(v==null&&!gaps?0:v);
      });
    });
    /* a waterfall's column "Total" marks the rows that are totals (the
       tick boxes of its grid) */
    if(steps&&!headIsData) series=series.filter(function(se,si){
      if(!/^total$/i.test(se.name.trim())||series.length<2) return true;
      var marks=body.map(function(r){
        return String(r[si+1]==null?'':r[si+1]).trim();});
      if(!marks.every(function(m){
        return /^(|yes|y|x|true|total|1|\u2713)$/i.test(m);})) return true;
      series[si?0:1].tot=marks.map(function(m){return m?1:0;});
      return false;
    });
    series=series.filter(function(se){
      return se.ys.some(function(v){return v!==0;})||se.ys.length;});
    /* Helper columns. "Temp ±" is Temp's error bar, "Temp lo" and "Temp
       hi" its confidence band; each folds into the series it names and
       leaves the plot. A helper naming no series stays a series of its
       own, so nothing typed is thrown away. */
    /* a name as it is, with its line breaks and without the spaces at its
       ends (the helper's own space is at the end of it) */
    var byName=Object.create(null);
    series.forEach(function(se){byName[se.name.trim()]=se;});
    function helperOf(se){
      var m=/^([\s\S]*\S)\s*(\u00b1|\+\/-|err|lo|hi)$/i.exec(se.name);
      var base=m?byName[m[1].trim()]:null;
      return (base&&base!==se)?{base:base,kind:m[2].toLowerCase()}:null;
    }
    /* A band needs both halves. Half a band is not a helper: "Name hi"
       alone stays a series, so a column that was typed is never thrown
       away. */
    var pairs=Object.create(null);
    series.forEach(function(se){
      var h=helperOf(se);
      if(!h||(h.kind!=='lo'&&h.kind!=='hi')) return;
      (pairs[h.base.name]=pairs[h.base.name]||{})[h.kind]=1;
    });
    var keep=[];
    series.forEach(function(se){
      var h=helperOf(se);
      if(!h){keep.push(se);return;}
      if(h.kind==='lo'||h.kind==='hi'){
        var p=pairs[h.base.name];
        if(!p||!p.lo||!p.hi){keep.push(se);return;}
        h.base.band=h.base.band||{lo:[],hi:[]};
        h.base.band[h.kind]=se.ys.slice();
        return;
      }
      h.base.err=se.ys.slice();
    });
    series=keep;
    if(!series.length) return null;
    return {cats:cats,series:series};
  }
  /* Where a block from a spreadsheet goes in the grid of numbers, pasted at
     r, c: a first line of names goes to the names' row, and a first column
     of words (or of years, or a scatter's x) to the categories' column,
     when it was pasted one off them, as it is into the cell the grid opens
     on. */
  function chartPasteAt(b,r,c,ct){
    function num(v){return chartCellNum(v)!=null;}
    function word(v){return /\S/.test(v)&&!num(v);}
    var wide=b[0].length>1,body=b.slice(1);
    var years=body.length>0&&body.every(function(l){
      return /^\s*(1[5-9]|2[01])\d\d\s*$/.test(l[0]);});
    var heads=body.length>0&&b[0].slice(wide?1:0).every(word)
      &&body.some(function(l){return l.slice(wide?1:0).some(num);});
    var cats=wide&&(b[heads?1:0]||[]).slice(1).some(num)
      &&(heads?body:b).some(function(l){return word(l[0]);});
    if(wide&&heads&&(years||ct==='scatter')) cats=true;
    if(chartRaw(ct)) cats=false;
    return [r===1&&heads?0:r,c===1&&cats?0:c];
  }
  function chartRowsOfCard(ref){
    /* the live card's table, read off the open shell the same way the
       provenance pane compares bodies */
    try{
      /* No notebook, no source read. cloneBody's no-card branch ignores
         fromLive and hands back the deck's own snapshot, so with the
         notebook shut a "refresh from source" would read the kept table
         and silently revert numbers edited by hand in the chart data
         dialog. liveCardHtml guards the same case. */
      if(!cardEl(ref)) return null;
      var b=cloneBody(ref,1); if(!b) return null;   /* from the live card */
      var t=b.querySelector('table'); if(!t) return null;
      return [].map.call(t.querySelectorAll('tr'),function(tr){
        return [].map.call(tr.querySelectorAll('th,td'),function(c){
          return c.textContent.trim();});
      });
    }catch(e){return null;}
  }
  function chartDataOf(a,ct){
    /* the gallery asks for the rows of a type */
    if(ct&&a.k==='table') return chartFromRows(tableRows(a),ct);
    if(ct&&a.k==='cell'&&a.ref)
      return chartFromRows(chartRowsOfCard(a.ref),ct);
    if(a.k==='table') return chartFromRows(tableRows(a));
    if(a.k==='cell'&&a.ref) return chartFromRows(chartRowsOfCard(a.ref));
    return null;
  }
  function placeChart(data,opts){
    var s=pres.slides[cur]; if(!s) return null;
    s.annots=s.annots||[];
    var o=opts||{};
    var a={k:'chart',ct:o.ct||'bar',
      x:o.x!=null?o.x:34,y:o.y!=null?o.y:30,w:o.w||32,h:o.h||34,
      cats:data.cats,series:data.series};
    /* the shape it has on a wide slide, on any page: on a tall one (a
       logbook's) the same share of each side would be tall and narrow */
    var pgC=pageOf(),rC=pgC.aw/pgC.ah,lbC=typeof isLogbook==='function'&&isLogbook();
    if(!o.w&&!o.h&&(lbC||Math.abs(rC-16/9)>0.05)){
      if(lbC){a.w=60;if(o.x==null) a.x=20;}
      a.h=Math.min(60,Math.round(a.w*rC/1.65*10)/10);
    }
    if(!lbC&&!o.into&&o.x==null&&o.y==null){
      var rm=roomSpot(a.w,a.h);a.x=rm.x;a.y=rm.y;
      a.w=rm.w;a.h=rm.h;}
    if(o.stack) a.stack=o.stack==='pct'?'pct':1;
    if(o.ref) a.ref=o.ref;
    if(o.title) a.title=o.title;
    /* in an empty panel's place, it keeps the panel's slot and motion */
    var at=o.into?s.annots.indexOf(o.into):-1;
    if(at>=0){
      ['w','h'].forEach(function(k){
        if(o.into[k]!=null) a[k]=o.into[k];});
      var pp=anchorPos(o.into,a.w,a.h);
      a.x=pp.x;a.y=pp.y;
      panelInto(a,o.into);
      s.annots[at]=a;
    } else s.annots.push(a);
    markDirty();refresh();
    return a;
  }

  /* ---- editing the numbers ------------------------------------------- */
  /* A row as a line of CSV, and the lines back as rows. A value with a
     comma, a quote, a line break or a space at its end goes in quotes
     ("Rain, mm", its own quotes doubled). A quote that is never closed is
     only a character. */
  function chartCsvLine(r){
    return r.map(function(v){
      v=String(v==null?'':v);
      return /[",\r\n]|^\s|\s$/.test(v)?'"'+v.replace(/"/g,'""')+'"':v;
    }).join(', ');
  }
  function chartCsvRows(t){
    var re=/[^\S\n]*(?:"((?:[^"]|"")*)"[^\S\n]*(?=[,\n]|$)|([^,\n]*))(,|\n|$)/g;
    var rows=[[]],m;
    t=String(t==null?'':t).replace(/\r\n?/g,'\n');
    while((m=re.exec(t))){
      rows[rows.length-1].push(m[1]!=null?m[1].replace(/""/g,'"')
        :m[2].trim());
      if(!m[3]) break;
      if(m[3]==='\n') rows.push([]);
    }
    return rows;
  }
  function chartCsvOf(a){
    var d=chartParse(a);
    /* the helper columns go back out beside their series, so the dialog
       round-trips what the pane shows */
    var head=[''],cols=[];
    d.series.forEach(function(se){
      head.push(se.name);
      cols.push(function(i){return se.ys[i]==null?'':se.ys[i];});
      /* which rows of a waterfall are totals, after its steps */
      if(a.ct==='waterfall'&&se===d.series[0]){
        head.push('Total');
        cols.push(function(i){return se.tot&&se.tot[i]?'yes':'';});
      }
      if(se.err){
        head.push(se.name+' \u00b1');
        cols.push(function(i){return se.err[i]==null?'':se.err[i];});
      }
      if(se.band){
        head.push(se.name+' lo');
        cols.push(function(i){return se.band.lo[i]==null?'':se.band.lo[i];});
        head.push(se.name+' hi');
        cols.push(function(i){return se.band.hi[i]==null?'':se.band.hi[i];});
      }
    });
    var out=[chartCsvLine(head)];
    d.cats.forEach(function(c,i){
      out.push(chartCsvLine([c].concat(cols.map(function(f){return f(i);}))));
    });
    return out.join('\n');
  }
  function chartDlgClose(){
    var p=$('#chart-data'); if(!p) return;
    /* closed any way but Apply, the preview is put back */
    var undoPreview=p._putBack;p._putBack=null;
    p.remove();
    if(typeof undoPreview==='function') undoPreview();
  }
  /* The numbers stand beside the slide their chart is on. Another slide,
     the show, Home or another file: what was typed is kept, as the chart
     already draws it, and the window goes. */
  function chartDlgLeave(){
    var p=$('#chart-data'); if(!p) return;
    if(p._typed&&p._typed()) p._apply();
    chartDlgClose();
  }
  /* The numbers as a grid: a cell per number, the category down the left,
     a series per column with its name at the head, + Row and + Series, a
     cell's x to take its row or column out, Tab and the arrow keys
     between cells, and a block pasted from a spreadsheet spread across the
     cells from the one it lands in. The slide is the preview: every edit
     redraws the chart (nothing is stored until Apply, and Cancel puts it
     back). Text keeps a box of comma-separated values for anyone who
     would rather type commas. Rows in and rows out are the same rows
     chartCsvOf writes and chartFromRows reads, helper columns (Name +-,
     lo, hi) included, so the two views cannot drift. */
  function chartRowsOf(a){return chartCsvRows(chartCsvOf(a));}
  function chartDataDlg(idx,fresh){
    chartDlgClose();
    var s=pres.slides[cur];
    var own=s&&(s.annots||[])[idx];
    if(!own||own.k!=='chart') return;
    /* the numbers are of its step on the slide (47c) */
    var kth=chsCur(own),a=chsView(own,kth);
    var snap={series:deep(a.series||[]),bins:a.bins,binw:a.binw};
    var snap0=histSnap,read0=chartParse(a);
    var rows=chartRowsOf(a),asText=false,previewT=0;
    /* what the grid is for, per type */
    var ct=chartKind(a),raw=chartRaw(ct),steps=ct==='waterfall';
    var p=document.createElement('div');
    p.className='sh-menu chart-data';p.id='chart-data';
    var hd=menuHead(p,'the chart’s numbers'),plain=!chartGridNote(ct);
    /* the less usual columns, behind the heading's "?" */
    if(plain) hd.appendChild(qBtn('Paste a block from a spreadsheet into '
      +'any cell.\n\nNumbers down the first column make a number axis, for '
      +'a line or scatter chart.\n\nError bars: add a column called '
      +'“Name ±”.\n\nA shaded band: add “Name lo” and “Name hi”.',
      'The chart’s numbers'));
    var modes=document.createElement('div');modes.className='cd-modes';
    var gridB=document.createElement('button'),textB=document.createElement('button');
    gridB.type=textB.type='button';
    gridB.className=textB.className='dbtn cd-mode';
    gridB.textContent='Grid';textB.textContent='Text';
    gridB.title='Type the numbers in a grid';
    textB.title='Type the numbers as text, with commas between them';
    modes.appendChild(gridB);modes.appendChild(textB);
    p.appendChild(modes);
    var note=document.createElement('div');note.className='rd-note';
    note.textContent=plain
      ?'Categories go down the first column. Each other column is a series, '
        +'named at its top.'
      :chartGridNote(ct);
    p.appendChild(note);
    if(ct==='hist'){
      var bins=chartBinsRow(a,function(){chsWrite(a);renderSlide();}),
        bl=document.createElement('span');
      bl.className='cd-binlab';bl.textContent='Bins';
      bins.insertBefore(bl,bins.firstChild);
      bins.setAttribute('data-own-enter','1');   /* as the grid's is */
      p.appendChild(bins);
    }
    var host=document.createElement('div');host.className='cd-host';
    /* Enter moves down a column here, as in a spreadsheet; the dialog keys
       leave it to the grid */
    host.setAttribute('data-own-enter','1');
    p.appendChild(host);
    var ta=null;
    function width(){
      return rows.reduce(function(m,r){return Math.max(m,r.length);},2);}
    function pad(){
      var w=width();
      rows.forEach(function(r){while(r.length<w) r.push('');});
      if(!rows.length) rows.push(['','Series 1']);
    }
    /* the page the chart is on now: a logbook's text can carry it on to
       the next page while its numbers are being typed, and an undo makes
       every object anew, the same chart by its `oid` */
    function holder(){
      var all=(pres&&pres.slides)||[];
      if((s.annots||[]).indexOf(own)>=0&&all.indexOf(s)>=0) return s;
      var at=null,b=null;
      [all[cur]].concat(all).some(function(x){
        b=((x&&x.annots)||[]).filter(function(y){
          return y===own||(y&&y.k==='chart'&&own.oid&&y.oid===own.oid
            &&chsOf(y).length>=kth);})[0];
        if(b) at=x;
        return !!b;});
      if(b){own=b;a=chsView(own,kth);}
      return at;
    }
    function preview(){
      clearTimeout(previewT);
      previewT=setTimeout(function(){
        /* the slide moved on under the dialog: nothing to preview on */
        var h=holder();
        if(!h||(h!==pres.slides[cur]&&!isLogbook())){
          chartDlgClose();return;}
        s=h;
        var data=chartFromRows(rows.filter(function(r){
          return r.join('')!=='';}),ct);
        if(!data) return;
        chartTrial={a:own,k:kth,cats:data.cats,
          series:keepLooks(data.series)};
        renderSlide();
      },180);
    }
    /* the series one was, by name; with as many series as before, one with
       a new name in the place of one whose name has gone was renamed */
    function wasSeries(series,se,si){
      var was=snap.series||[],by=was.filter(function(o){
        return o&&o.name===se.name;})[0];
      if(by) return by;
      var o=was.length===series.length?was[si]:null;
      return o&&!series.some(function(x){return x.name===o.name;})?o:null;
    }
    /* each series keeps its colour and its switches */
    function keepLooks(series){
      series.forEach(function(se,si){
        var o=wasSeries(series,se,si); if(!o) return;
        /* only a colour the author chose; the built-in palette's at its
           own place is the palette's (seriesOwn) */
        if(seriesOwn(o,snap.series.indexOf(o))){se.color=o.color;se.own=1;}
        ['axis','trend','ct','hide','cols'].forEach(function(k){
          if(o[k]) se[k]=o[k];});
      });
      return series;
    }
    function cellAt(r,c){
      return host.querySelector('input[data-r="'+r+'"][data-c="'+c+'"]');}
    /* Ctrl+Z and Ctrl+Y are the whole grid's: the rows as they were before
       each change (`at`: the cell typed in, one step while it is), and the
       caret in the first cell that differs */
    var past=[],next=[],stepIn='';
    function cdStep(at){
      if(at&&at===stepIn) return;
      stepIn=at||'';past.push(JSON.stringify(rows));next=[];
      if(past.length>200) past.shift();
    }
    function cdBack(from,onto){
      if(!from.length) return;
      var was=rows,at=null;
      onto.push(JSON.stringify(rows));rows=JSON.parse(from.pop());stepIn='';
      rows.forEach(function(r,i){r.forEach(function(v,j){
        if(!at&&String(v)!==String((was[i]||[])[j])) at=[i,j];});});
      at=at||[Math.max(1,rows.length-1),raw?1:0];
      build(at[0],at[1]);preview();
    }
    host.addEventListener('keydown',function(e){
      var k=(e.key||'').toLowerCase();
      if(asText||!(e.ctrlKey||e.metaKey)||e.altKey||(k!=='z'&&k!=='y')) return;
      e.preventDefault();e.stopPropagation();
      if(k==='y'||e.shiftKey) cdBack(next,past); else cdBack(past,next);
    },true);
    function build(focusR,focusC){
      host.innerHTML='';
      if(asText){
        ta=document.createElement('textarea');
        ta.className='chart-ta';ta.spellcheck=false;
        ta.value=rows.map(chartCsvLine).join('\n');
        ta.addEventListener('input',function(){
          rows=chartCsvRows(ta.value);
          preview();
        });
        /* a spreadsheet's block is tabs: here its cells take commas */
        ta.addEventListener('paste',function(e){
          var b=clipRows((e.clipboardData||window.clipboardData)
            .getData('text'),false);
          if(!b) return;
          e.preventDefault();
          document.execCommand('insertText',false,
            b.map(chartCsvLine).join('\n'));
        });
        host.appendChild(ta);
        ta.focus();
        place();
        return;
      }
      ta=null;pad();
      var w=width();
      var tbl=document.createElement('table');tbl.className='cd-grid';
      rows.forEach(function(r,ri){
        var tr=document.createElement('tr');
        r.forEach(function(v,ci){
          var td=document.createElement(ri===0?'th':'td');
          /* a waterfall's Total column is a tick, not a word */
          if(steps&&ci===totalCol()&&ri>0){
            var tk=document.createElement('input');
            tk.type='checkbox';tk.className='cd-tick';
            tk.checked=/\S/.test(v);
            tk.title='This row is a total';
            tk.setAttribute('aria-label','Total, '+(r[0]||'row '+ri));
            tk.addEventListener('change',function(){
              cdStep();rows[ri][ci]=tk.checked?'yes':'';preview();});
            td.classList.add('cd-tickcell');
            td.appendChild(tk);tr.appendChild(td);
            return;
          }
          var inp=document.createElement('input');
          inp.type='text';inp.spellcheck=false;
          /* (a name's line break: a field has none, and joined the words) */
          inp.value=String(v==null?'':v).replace(/\s*\n\s*/g,' ');
          inp.dataset.r=ri;inp.dataset.c=ci;
          inp.className='cd-in'+(ci===0?' cd-cat':'')+(ri===0?' cd-head':'');
          inp.placeholder=ri===0?(ci===0?'Category':'Series name'):'';
          if(ri===0&&ci===0) inp.disabled=true;
          /* rows of values are counted, not named; the Total column's name
             is what makes it one */
          if(raw&&ci===0){
            inp.disabled=true;inp.value=ri?String(ri):'';
            inp.classList.add('cd-no');inp.placeholder='';
          }
          if(steps&&ri===0&&ci===totalCol()) inp.disabled=true;
          inp.setAttribute('aria-label',ri===0?(ci===0?'':'Name of series '+ci)
            :(ci===0?'Category '+ri:(rows[0][ci]||'Series '+ci)+', '
              +(r[0]||'row '+ri)));
          /* a value cell holding words is left out of the chart: marked,
             with its reason on hover */
          function cdBad(){
            var bad=ri>0&&ci>0&&/\S/.test(inp.value)
              &&chartCellNum(inp.value)==null;
            if(bad){inp.setAttribute('aria-invalid','true');
              inp.title='Not a number, so the chart leaves it out';}
            else if(inp.hasAttribute('aria-invalid')){
              inp.removeAttribute('aria-invalid');inp.removeAttribute('title');}
          }
          cdBad();
          inp.addEventListener('focus',function(){stepIn='';});
          inp.addEventListener('input',function(){
            cdStep(ri+','+ci);
            rows[ri][ci]=inp.value;cdBad();preview();});
          inp.addEventListener('keydown',function(e){
            var to=null;
            if(e.key==='Enter'||e.key==='ArrowDown') to=[ri+1,ci];
            else if(e.key==='ArrowUp') to=[ri-1,ci];
            /* Tab runs along a row and on to the next, as in a
               spreadsheet; past the last cell it makes a row */
            else if(e.key==='Tab'&&!e.ctrlKey&&!e.altKey){
              var cs=[].slice.call(host.querySelectorAll('input.cd-in'))
                .filter(function(x){return !x.disabled;}),
                k=cs.indexOf(inp)+(e.shiftKey?-1:1);
              if(k<0) return;
              e.preventDefault();e.stopPropagation();
              if(k>=cs.length){cdStep();addRow();
                build(rows.length-1,raw?1:0);return;}
              cs[k].focus();cs[k].select();
              return;
            }
            if(!to) return;
            e.preventDefault();e.stopPropagation();
            /* (Enter past the last row makes one, as Tab does) */
            if(to[0]>=rows.length&&e.key==='Enter'){
              cdStep();addRow();build(ri+1,ci);return;}
            var n=cellAt(to[0],to[1]);
            if(n){n.focus();n.select();}
          });
          /* a block from a spreadsheet: tabs between cells, lines
             between rows, spread from here and grown to fit */
          inp.addEventListener('paste',function(e){
            var t=(e.clipboardData||window.clipboardData).getData('text');
            if(!t||!/[\t\n]/.test(t)) return;
            var b=clipRows(t,true)||t.replace(/\r/g,'').replace(/\n$/,'')
              .split('\n').map(function(l){return l.split('\t');});
            e.preventDefault();
            cdStep();
            var at=chartPasteAt(b,ri,ci,ct);
            /* the whole table, and none of the rows that were here */
            if(at[0]===0&&at[1]===0) rows=[];
            b.forEach(function(line,dr){
              line.forEach(function(val,dc){
                var R=at[0]+dr,C=at[1]+dc;
                while(rows.length<=R) rows.push([]);
                while(rows[R].length<=C) rows[R].push('');
                rows[R][C]=val.trim();
              });
            });
            if(at[0]===0&&at[1]===0) rows[0][0]='';
            build(Math.max(raw?1:0,at[0]),Math.max(at[0]?0:1,at[1]));
            preview();
          });
          td.appendChild(inp);
          /* a column's x at its head; a row's x at its end */
          if(ri===0&&ci>0&&w>2&&!(steps&&ci===totalCol())){
            var xc=document.createElement('button');
            xc.type='button';xc.className='cd-x';xc.textContent='\u00d7';
            /* (a click's: Tab goes from cell to cell) */
            xc.tabIndex=-1;
            xc.title='Remove this series';
            xc.setAttribute('aria-label','Remove series '+(r[ci]||ci));
            xc.addEventListener('click',function(e){
              e.stopPropagation();cdStep();
              rows.forEach(function(rr){rr.splice(ci,1);});
              build();preview();});
            td.appendChild(xc);
          }
          tr.appendChild(td);
        });
        var tdx=document.createElement('td');tdx.className='cd-rowx';
        if(ri>0&&rows.length>2){
          var xr=document.createElement('button');
          xr.type='button';xr.className='cd-x';xr.textContent='\u00d7';
          xr.tabIndex=-1;
          xr.title='Remove this row';
          xr.setAttribute('aria-label','Remove row '+(r[0]||ri));
          xr.addEventListener('click',function(e){
            e.stopPropagation();cdStep();
            rows.splice(ri,1);build();preview();});
          tdx.appendChild(xr);
        }
        tr.appendChild(tdx);
        tbl.appendChild(tr);
      });
      host.appendChild(tbl);
      var adds=document.createElement('div');adds.className='cd-adds';
      var ar=document.createElement('button');
      ar.type='button';ar.className='dbtn';ar.textContent='+ Row';
      ar.title='Add a category';
      ar.addEventListener('click',function(e){
        e.stopPropagation();cdStep();addRow();build(rows.length-1,0);});
      var as=document.createElement('button');
      as.type='button';as.className='dbtn';as.textContent='+ Series';
      as.title='Add a column of numbers';
      if(ct==='box'){
        as.textContent='+ Group';as.title='Add a column of values';}
      if(raw) ar.title='Add a row of values';
      as.addEventListener('click',function(e){
        e.stopPropagation();cdStep();
        var n=width();
        rows.forEach(function(rr,i){
          rr.push(i===0?(ct==='box'?'Group ':'Series ')+n:'');});
        build(0,n);preview();});
      adds.appendChild(ar);adds.appendChild(as);
      host.appendChild(adds);
      var f=(focusR!=null)?cellAt(focusR,focusC||0):cellAt(1,1);
      if(f){f.focus();f.select();}
      place();   /* a row more is taller */
    }
    function place(){chartDlgPlace(p,idx);}
    function addRow(){
      var r=[];for(var i=0;i<width();i++) r.push('');
      rows.push(r);
    }
    /* where the Total column is, or -1 (a row of column names pasted over
       the grid may have taken it away) */
    function totalCol(){
      for(var i=2;i<(rows[0]||[]).length;i++)
        if(/^total$/i.test(String(rows[0][i]).trim())) return i;
      return -1;
    }
    function mode(text){
      asText=text;
      gridB.setAttribute('aria-pressed',(!text).toString());
      textB.setAttribute('aria-pressed',text.toString());
      build();
    }
    gridB.addEventListener('click',function(e){e.stopPropagation();mode(false);});
    textB.addEventListener('click',function(e){
      e.stopPropagation();cdStep();mode(true);});
    function putBack(){
      clearTimeout(previewT);
      chartTrial=null;holder();
      ['bins','binw'].forEach(function(k){
        if(snap[k]==null) delete a[k]; else a[k]=snap[k];});
      chsWrite(a);
      renderSlide();
    }
    var rowb=document.createElement('div');rowb.className='chart-btns';
    var ok=document.createElement('button');
    ok.className='dbtn primary';ok.textContent='Apply';
    function typed(){
      return chartFromRows(rows.filter(function(r){
        return r.join('')!=='';}),ct);
    }
    function apply(){
      clearTimeout(previewT);
      var data=typed();
      if(!data){toast('A chart needs a row of series names and at least one row of '
        +'numbers');return;}
      var on=holder();
      if(!on){chartDlgClose();return;}
      s=on;
      keepLooks(data.series);
      var had=[];                /* the ones it had, by their names now */
      data.series.forEach(function(se,si){
        var o=wasSeries(data.series,se,si);
        if(o) had.push(se.name);
        if(o&&o.name!==se.name) chartRenameTies(a,o.name,se.name,s);});
      /* A tie points at a series by name, and a hand edit can
         drop one. The tie then fails open (the item shows all the time
         rather than vanishing), but reverting silently to "always shown"
         is a change worth reporting, and this is the one moment both the
         old names and the new ones are in hand. */
      var old={};(snap.series||[]).forEach(function(se){
        if(se&&se.name) old[se.name]=se;});
      var nowNm={};data.series.forEach(function(se){nowNm[se.name]=1;});
      var orph=0;
      if(!kth) (s.annots||[]).forEach(function(x){
        if(!x||!x.tie||x.tie.to!=='series'||x.tie.id!==a.oid) return;
        if(old[x.tie.at]!==undefined&&!nowNm[x.tie.at]) orph++;});
      /* hand-edited numbers are yours now, not the table's */
      if(chartSourceSig(read0.cats,read0.series)
         !==chartSourceSig(data.cats,data.series)) delete a.ref;
      a.cats=data.cats;a.series=data.series;
      chsWrite(a);
      chsGrow(own,kth,had);
      p._putBack=null;   /* applied: nothing to put back */
      chartTrial=null;
      /* its clones and links, whatever is selected by now */
      if(typeof lnkFollowOne==='function')
        lnkFollowOne(pres.slides.indexOf(s),own);
      markDirty();refresh();chartDlgClose();
      toast('Chart updated'+(orph?'. '+orph+' object'
        +(orph===1?' that arrived with a series now always shows'
          :'s that arrived with a series now always show'):''),orph?7000:undefined);
    }
    ok.addEventListener('click',function(e){e.stopPropagation();apply();});
    p._apply=apply;
    /* the grid's words, less the blanks at the end of a line */
    function said(){
      return rows.map(chartCsvLine).join('\n').replace(/[,\s]+$/gm,'');}
    var said0=said();
    p._typed=function(){
      return !!typed()&&!!holder()&&(said()!==said0
        ||a.bins!==snap.bins||a.binw!==snap.binw);
    };
    p._off=function(){
      var h=holder();
      return !!h&&h!==pres.slides[cur]&&!isLogbook();};
    var no=document.createElement('button');
    no.className='dbtn';no.textContent='Cancel';
    no.addEventListener('click',function(e){
      e.stopPropagation();chartDlgClose();
      /* Cancel on the numbers of a chart just added takes the chart away
         again: the step that added it is undone when nothing came after */
      var h=fresh&&holder();
      if(h){
        if(undoStack.length&&histSnap===snap0) undo();
        else{h.annots.splice(h.annots.indexOf(own),1);
          selAnnot=null;selSet=[];
          markDirty();refresh();}
      }
    });
    /* Cancel on the left and the verb on the right, as in every other
       dialog; Ctrl+Enter applies */
    no.id='chart-data-cancel';
    rowb.appendChild(no);rowb.appendChild(ok);
    p.appendChild(rowb);
    p._putBack=putBack;
    p._gone=function(){return !holder();};
    /* the step of chart x they are for: 0 for the chart itself, and -1
       when they are another chart's */
    p._stepOf=function(x){return holder()&&own===x?kth:-1;};
    document.body.appendChild(p);
    mode(false);
    chartDlgMovable(p);
    place();
  }
  /* The numbers stand beside the chart they draw: to its right, to its
     left, under it or over it, wherever there is room, as narrow as
     340 px; where the chart fills the window, at the edge that covers
     least of it. Dragged by the heading, they stay where they were put. */
  function chartDlgPlace(p,idx){
    if(p._moved||!p.isConnected) return;
    var el=stage.querySelector('.annot-layer .an-item[data-idx="'+idx+'"]'),
      c=el&&el.getBoundingClientRect(),W=window.innerWidth,
      H=window.innerHeight,m=10;
    if(!c||!c.width) return;
    var rr=W-2*m-c.right,ll=c.left-2*m,w=Math.min(620,W*0.94),x=null,y=null;
    if(rr>=w) x=c.right+m;
    else if(ll>=w) x=c.left-m-w;
    else if(Math.max(rr,ll)>=340){
      w=Math.max(rr,ll);x=rr>=ll?c.right+m:m;
    }
    p.style.transform='none';
    p.style.width=w+'px';
    var h=p.offsetHeight;
    if(x==null){
      x=Math.max(m,Math.min(W-m-w,(c.left+c.right-w)/2));
      if(H-2*m-c.bottom>=h) y=c.bottom+m;
      else if(c.top-2*m>=h) y=c.top-m-h;
      else {
        w=Math.min(w,420);
        p.style.width=w+'px';
        h=p.offsetHeight;
        var best=Infinity,by=Math.max(m,Math.min(H-m-h,c.top));
        [[W-m-w,by],[m,by],[W-m-w,H-m-h],[m,H-m-h],[W-m-w,m],[m,m]]
          .forEach(function(q){
            var o=Math.max(0,Math.min(c.right,q[0]+w)-Math.max(c.left,q[0]))
              *Math.max(0,Math.min(c.bottom,q[1]+h)-Math.max(c.top,q[1]));
            if(o<best-1){best=o;x=q[0];y=q[1];}
          });
      }
    }
    if(y==null) y=c.top;
    p.style.left=Math.round(x)+'px';
    p.style.top=Math.round(Math.max(m,Math.min(H-m-h,y)))+'px';
  }
  function chartDlgMovable(p){
    var hd=p.firstElementChild;
    if(!hd) return;
    hd.classList.add('cd-drag');
    hd.title='Drag to move';
    hd.addEventListener('mousedown',function(e){
      if(e.button!==0) return;
      e.preventDefault();e.stopPropagation();
      var r=p.getBoundingClientRect(),dx=e.clientX-r.left,dy=e.clientY-r.top;
      function mv(ev){
        p._moved=1;
        p.style.transform='none';
        p.style.left=Math.round(Math.max(8-r.width/2,Math.min(
          window.innerWidth-r.width/2,ev.clientX-dx)))+'px';
        p.style.top=Math.round(Math.max(4,Math.min(
          window.innerHeight-40,ev.clientY-dy)))+'px';
      }
      function up(){
        document.removeEventListener('mousemove',mv,true);
        document.removeEventListener('mouseup',up,true);
      }
      document.addEventListener('mousemove',mv,true);
      document.addEventListener('mouseup',up,true);
    });
  }

  /* ---- Which series does this belong to ----
     The second route into the object menu's "shows with" section. A flip
     book has a pane listing its figures, but a chart has none, so this
     borrows openTokenPicker's idiom: a floating menu of rows,
     dismissed by clicking away or by Escape.

     It re-renders rather than closing. Every row is one commit and the
     slide behind redraws, so you see the answer as you pick it, and the
     mode rows mean nothing until a series is chosen. */
  function seriesTieClose(){
    var p=$('#series-tie'); if(p) p.remove();
  }
  function openSeriesTie(ci,idxs,ev){
    seriesTieClose();
    var s=pres.slides[cur];
    var ch=s&&(s.annots||[])[ci];
    if(!ch||ch.k!=='chart') return;
    /* idempotent, and the tie needs the chart to have a durable name.
       renderAnnots already calls it on every render; this is belt and
       braces for a chart placed and tied inside one frame. */
    ensureOids(s);
    /* a chart cannot tie to itself, and an item with no annot behind it
       is a stale index */
    var mine=(idxs||[]).filter(function(i){
      return i!==ci&&(s.annots||[])[i];});
    if(!mine.length) return;
    var m=cmMenu('series-tie');
    function rowIn(host,label,fn,title,icon,on){
      var b=cmRow(m,label,'',fn,title,icon);
      b._stay=true;host.appendChild(b);
      return cmOn(b,on);
    }
    function first(){return (s.annots||[])[mine[0]]||{};}
    /* the tie the selection already has to this chart, or null. Read off
       the first item, the way renderTiePanel does: a mixed selection
       shows the first one's answer and one click makes them agree. */
    function tieNow(){
      var t=first().tie;
      return (t&&t.to==='series'&&t.id===ch.oid)?t:null;
    }
    function setTie(name,md){
      mine.forEach(function(i){
        var x=(s.annots||[])[i]; if(!x) return;
        if(name==null) delete x.tie;
        else x.tie={to:'series',id:ch.oid,at:name,m:md||'from'};
      });
      markDirty();renderSlide();build();
    }
    function build(){
      m.innerHTML='';
      menuHead(m,mine.length===1
        ?('“'+annotLabel(first()).slice(0,26)+'” shows with')
        :(mine.length+' objects show with'));
      var now=tieNow();
      rowIn(m,'Nothing',function(){setTie(null);},
        'Appear on a separate click','none',!now);
      /* every series, in a box that scrolls when there are many */
      var box=document.createElement('div');
      box.className='menu-scroll';m.appendChild(box);
      chartSeriesNames(ch).forEach(function(nm){
        var on=!!(now&&now.at===nm);
        rowIn(box,nm,function(){
          setTie(nm,(now&&now.m)||'from');},null,'plots',on);
      });
      if(!now) return;
      menuHead(m,'and then');
      SERIES_MODES.forEach(function(md){
        var on=(now.m||'from')===md[0];
        rowIn(m,md[1],function(){
          setTie(now.at,md[0]);},SERIES_TIPS[md[0]],'stagger',on);
      });
    }
    build();
    floatAt(m,ev);
  }

  /* ---- refresh from the source --------------------------------------- */
  /* the chart half of "Update figures from their sources": a chart that
     still carries `ref` re-reads the table it came from. Type, colours,
     position and size stay; only the numbers move, the same split
     resyncFigure keeps for snapshots. */
  /* One chart, so the Images row's Refresh and the provenance pane can
     offer a chart the verb that actually moves it. The body is
     chartResyncAll's forEach, and that loop calls it. Returns 1 when the
     numbers moved, so a caller can stay silent rather than claim a
     refresh. */
  function chartSourceSig(cats,ss){
    return JSON.stringify([cats,ss.map(function(se){
      return [se.name,se.ys,se.err||null,se.band||null];})]);
  }
  /* A non-mutating rendering of what a chart would become, so the refresh
     review can draw old and new before chartResyncOne writes either cats
     or series. */
  function chartSourceVersion(a){
    if(!a||a.k!=='chart'||!a.ref) return null;
    var data=chartFromRows(chartRowsOfCard(a.ref),a.ct);
    if(!data) return null;
    /* names, error bars and bands count as "the table changed": comparing
       values alone would report no change for a helper-column-only or
       rename-only edit, while the plot still showed the old error
       bars */
    var p0=chartParse(a);
    if(chartSourceSig(p0.cats,p0.series)===
       chartSourceSig(data.cats,data.series)) return null;
    /* the author's per-series choices survive a refresh by name: the
       colour, the axis, the trend line, a line drawn over the bars and
       being hidden. err/band come from the table's own helper columns, so
       they are the table's to give. */
    /* the colour carried is the one the author chose, read off the stored
       series. chartParse's is the resolved one, and carrying that would
       stamp the deck's palette into the chart, where no later theme could
       reach it */
    var raw=a.series||[],old={};
    chartParse(a).series.forEach(function(se,si){
      old[se.name]={own:seriesOwn(raw[si],si)?raw[si].color:'',
        axis:se.axis,trend:se.trend,ct:se.ct,hide:se.hide,
        cols:raw[si]&&raw[si].cols};});
    data.series.forEach(function(se){
      var o=old[se.name]; if(!o) return;
      if(o.own){se.color=o.own;se.own=1;}
      ['axis','trend','ct','hide','cols'].forEach(function(k){
        if(o[k]) se[k]=o[k];});
    });
    var next={};Object.keys(a).forEach(function(k){next[k]=a[k];});
    next.cats=data.cats;next.series=data.series;
    return next;
  }
  function chartResyncOne(a){
    var next=chartSourceVersion(a);if(!next) return 0;
    var had=(a.series||[]).map(function(se){return se&&se.name;});
    a.cats=next.cats;a.series=next.series;
    chsGrow(a,0,had);
    return 1;
  }
  function chartReadSays(a){
    return 'Numbers refreshed from the table'+(chcStale(a)
      ?'. Run its code again to make its steps from them':'');}
  function chartResyncAll(only){          /* a slide, or the deck */
    var nn=0;
    (pres.slides||[]).forEach(function(sl,si){
      if(only>=0&&si!==only) return;
      (sl.annots||[]).forEach(function(a){nn+=chartResyncOne(a);});
    });
    if(nn){markDirty();refresh();}
    return nn;
  }
  /* ---- The chart pane ----
     Everything a chart can be asked beyond its kind and numbers
     (stacking, secondary and log axes, error bars, confidence bands,
     labels, trend lines, per-series editing) lives in this one pane,
     rebuilt from the item on every sync so it cannot disagree with the
     slide. Error bars and bands come in through the numbers (helper
     columns), because they are numbers; the pane says so and shows which
     series carry them. */
  function chartPaneItem(){
    var s=pres.slides[cur];
    var a=(s&&typeof selAnnot==='number')?(s.annots||[])[selAnnot]:null;
    return (a&&a.k==='chart')?a:null;
  }
  function chartCanLog(a){
    return /^(bar|hbar|line|scatter|area)$/.test(chartKind(a));}
  /* how many of its series are drawn */
  function chartShownN(a){
    return chartParse(a).series.filter(function(se){return !se.hide;}).length;}
  /* It has two tabs: `look`, all that a chart can be asked, and `steps`,
     what it turns into (47n). `tab` is the one to open it on. */
  var chartTab='look';
  function showChartPane(on,tab){
    var p=$('#chartpane'); if(!p) return;
    if(tab&&tab!==chartTab){chartTab=tab;chartPaneAt=null;}
    if(on){paneShow('chartpane');chartPaneSync(!!tab);}
    else paneHide('chartpane');
  }
  /* the other charts selected with the one the pane shows */
  function chartPaneOthers(){
    var an=pres.slides[cur].annots||[],a=chartPaneItem();
    return selIdxs().map(function(i){return an[i];}).filter(function(x){
      return x&&x!==a&&x.k==='chart';}).map(function(x){return chsView(x);});
  }
  /* `key` is the control pressed. A press (a tile, a button, a tick) has
     nothing half-typed to keep, so the pane is drawn again at once and
     the keyboard goes back to that control. A typed field passes none and
     waits for the pane to lose the keyboard. `fits` says which of the other
     selected charts the change is also for: what is asked of a whole chart
     goes to every one that can wear it, words and series to the one shown. */
  function chartPaneWrite(fn,key,fits){
    var a=chartPaneItem(); if(!a) return;
    a=chsView(a);
    chartPaneSoon(key);
    fn(a);
    chsWrite(a);
    if(fits) chartPaneOthers().filter(fits).forEach(function(x){
      fn(x);chsWrite(x);});
    markDirty();renderSlide();
  }
  var chartPaneAgain=null;
  function chartPaneNext(){
    if(!chartPaneAgain) chartPaneAgain=paneRebuild($('#chartpane-body'),
      function(){chartPaneSync(true);});
    return chartPaneAgain;
  }
  /* its rows are drawn again, here and in the Format panel (30o) */
  function chartPaneSoon(key){
    chartPaneNext().soon(key);
    if(fmpNext) fmpNext.soon(key);
  }
  /* ---- One bar in a colour of its own ----
     The one a slide is about, picked out of the rest: in the pane, and by a
     right click on the bar itself. */
  /* what one of them is called, or '' where a chart has none */
  function chartMarkWord(ct){
    return {bar:'bar',hbar:'bar',line:'point',scatter:'point',pie:'slice',
      doughnut:'slice'}[ct]||'';}
  /* the bar, point or slice under the pointer, {si, c}: its series and its
     category. The marks of a chart do not say which they are (tag, in
     chartSvg), so the same chart is drawn with them saying it. */
  function chartMarkAt(v,s,ev){
    var t=ev&&ev.target,svg=t&&t.closest&&t.closest('.an-chartsvg');
    if(!svg||!chartMarkWord(chartKind(v))) return null;
    var said=chartSvg(Object.assign({},v,{states:[{}]}),s),
      m=said.querySelectorAll('*')[[].indexOf.call(
        svg.querySelectorAll('*'),t)];
    if(!m||m.getAttribute('data-m')!=='v') return null;
    var g=m.closest('g[data-series]'),c=chartParse(v)
      .cats[+m.getAttribute('data-c')],
      name=m.getAttribute('data-s')||(g?g.getAttribute('data-series'):'');
    var si=chcNames(v.series).indexOf(name);
    if(si<0) si=(v.series||[]).findIndex(function(se,i){
      return ((se&&se.name)||('Series '+(i+1)))===name;});
    return si<0||c==null?null:{si:si,c:c};
  }
  function chartMarkSet(v,si,c,hue){
    var se=(v.series||[])[si]; if(!se) return;
    if(hue){
      if(!se.cols||typeof se.cols!=='object') se.cols={};
      se.cols[c]=hue;
      return;
    }
    if(se.cols) delete se.cols[c];
    if(se.cols&&!Object.keys(se.cols).length) delete se.cols;
  }
  /* a colour well for one of them, which draws as it is dragged */
  function chartMarkWell(v,si,c,wrote){
    var se=v.series[si],d=chartParse(v),i=d.cats.indexOf(c),w=
      document.createElement('input'),at=d.series.filter(function(o){
        return o.name===((se&&se.name)||('Series '+(si+1)));})[0];
    w.type='color';w.className='cp-col';
    w.title='Change the colour';w.setAttribute('aria-label','The colour of '+c);
    var hue=!at?'':/^(pie|doughnut)$/.test(v.ct)
      ?chartSliceHue(at,i,chartPalette()):chartHueAt(at,i);
    w.value=/^#[0-9a-f]{6}$/i.test(hue)?hue:CHART_PALETTE[0];
    var was=se&&se.cols?deep(se.cols):null;
    function draw(){
      chsWrite(v);
      var l=stage.querySelector('.annot-layer'),s=pres.slides[cur];
      if(l&&s) renderAnnots(l,s);
    }
    w.addEventListener('input',function(){
      chartMarkSet(v,si,c,w.value);draw();});
    w.addEventListener('cancel',function(){
      if(was) se.cols=deep(was); else delete se.cols;
      draw();});
    w.addEventListener('change',function(){
      chartMarkSet(v,si,c,w.value);chsWrite(v);wrote();});
    return w;
  }
  /* ...for one that was right-clicked: out of sight under the pointer, for
     the picker to open beside */
  function chartMarkPick(v,si,c,ev){
    $$('.chart-well').forEach(function(x){x.remove();});
    var w=chartMarkWell(v,si,c,function(){
      w.remove();markDirty();renderSlide();chartPaneSync(true);});
    w.className='chart-well';
    w.style.left=ev.clientX+'px';w.style.top=ev.clientY+'px';
    document.body.appendChild(w);
    cpWellOpen(w,w);
  }
  /* in the pane: those that have one, and a list to give another one */
  function chartMarkRows(a,ct,ui){
    var word=chartMarkWord(ct),d=chartParse(a),many=0,list=[];
    if(!word) return;
    (a.series||[]).forEach(function(se,si){
      if(!se||se.hide) return;
      if(ct==='pie'&&many) return;
      many++;
      d.cats.slice(0,300).forEach(function(c){
        list.push({si:si,c:c,name:se.name||('Series '+(si+1)),
          on:!!(se.cols&&se.cols[c])});});
    });
    if(!list.length) return;
    function said(o){return many>1?o.name+': '+o.c:o.c;}
    ui.lab(word==='bar'?'Bars in a colour of their own'
      :word==='slice'?'Slices in a colour of their own'
        :'Points in a colour of their own');
    list.filter(function(o){return o.on;}).forEach(function(o){
      var r=ui.row();r.className+=' cp-mark';
      r.appendChild(chartMarkWell(a,o.si,o.c,function(){
        markDirty();renderSlide();chartPaneSync(true);}));
      var t=document.createElement('span');t.className='cp-markn';
      t.textContent=said(o);r.appendChild(t);
      ui.btn(r,'As the rest',false,function(){
        chartPaneWrite(function(a2){chartMarkSet(a2,o.si,o.c,'');},
          'mk-add');},'Back to the colour it would have','mk-'+o.si+'-'+o.c);
    });
    var r2=ui.row(),sel=document.createElement('select');
    sel.className='kn-sel cp-markadd';sel.dataset.ck='mk-add';
    sel.setAttribute('aria-label','Colour one '+word);
    [['','Colour one '+word+'\u2026']].concat(list.map(function(o,i){
      return o.on?null:[i,said(o)];}).filter(Boolean)).forEach(function(o){
      var x=document.createElement('option');
      x.value=o[0];x.textContent=o[1];sel.appendChild(x);});
    sel.addEventListener('change',function(){
      var o=list[+sel.value]; if(sel.value===''||!o) return;
      chartPaneWrite(function(a2){
        chartMarkSet(a2,o.si,o.c,chartMarkHue(a2,o.si));},'mk-add');
    });
    r2.appendChild(sel);
  }
  /* the colour one is given first: one of the chart's own that its series
     has not */
  function chartMarkHue(v,si){
    var pal=chartPalette(),own=seriesColor(v.series[si],si,pal);
    return pal.filter(function(c){
      return c.toLowerCase()!==String(own).toLowerCase();})[1]||pal[1];
  }
  /* ties and series builds address a series by NAME; a rename moves them */
  function chartRenameTies(a,was,now,on){
    if(!a||!a.oid||was===now) return;
    chsRename(chsOwn(a),chsStepOf(a),was,now);
    if(chsStepOf(a)) return;        /* a build is of the chart as it arrives */
    var s=on||pres.slides[cur]; if(!s) return;
    (s.annots||[]).forEach(function(x){
      if(x&&x.tie&&x.tie.to==='series'&&x.tie.id===a.oid&&x.tie.at===was)
        x.tie.at=now;
    });
  }
  /* The parts of the Chart pane that the Steps pane has too (47h): a
     heading, a row, a button, a box for a number. `write(fn)` changes what
     the pane is about. */
  function cpKit(body,write){
    function lab(t){
      var l=document.createElement('div');l.className='np-lab';
      l.textContent=t;body.appendChild(l);return l;
    }
    function row(){
      var r=document.createElement('div');r.className='np-row cp-row';
      body.appendChild(r);return r;
    }
    /* `key` names the button among its neighbours, so a press redraws the
       pane and keeps the keyboard where it was */
    function btn(host,label,on,fn,title,key){
      var b=document.createElement('button');
      b.className='dbtn cp-btn'+(on?' on':'');b.textContent=label;
      if(key) b.dataset.ck=key;
      if(title) b.title=title;
      b.setAttribute('aria-pressed',(!!on).toString());
      b.addEventListener('click',function(e){e.stopPropagation();fn();});
      host.appendChild(b);return b;
    }
    /* a number, or nothing for automatic */
    function num(host,val,ph,label,fn,fits){
      var i=document.createElement('input');
      i.className='np-goal cp-num';i.type='text';i.inputMode='decimal';
      i.value=val==null?'':String(val);i.placeholder=ph;
      i.setAttribute('aria-label',label);i.title=label;
      i.addEventListener('keydown',function(e){
        keysHeld(e);if(e.key==='Enter') i.blur();});
      i.addEventListener('change',function(){
        var v=i.value.trim();
        if(v!==''&&chartNum(v)==null){
          toast('Type a number, or leave the box empty for automatic');
          i.value=val==null?'':String(val);return;
        }
        write(function(a2){fn(a2,chartNum(v),i);},null,fits);
      });
      host.appendChild(i);return i;
    }
    return {lab:lab,row:row,btn:btn,num:num};
  }
  /* While you are using it, the pane does not rebuild itself. Every write
     renders the slide, renderSlide syncs the inspector panes, and this
     function empties its own body, which would delete the well under the
     pointer during a colour drag, or the button whose click caused a text
     field's blur. A rebuild while the pane holds focus is deferred until
     it loses it, unless the subject changed, in which case what is on
     screen is about the wrong object and must go. The steps (47n) are
     never rebuilt but filled in, whatever holds the focus. */
  var chartPaneAt=null;
  function chartPaneBusy(){
    var p=$('#chartpane');
    return !!(p&&!p.hidden&&p.contains(document.activeElement)
      &&document.activeElement!==document.body);
  }
  function chartPaneSync(now){
    /* the numbers of a chart that is no longer there */
    var nd=$('#chart-data');
    if(nd&&nd._gone&&nd._gone()){
      nd._putBack=null;chartTrial=null;chartDlgClose();}
    /* another slide is in front: once this drawing is done */
    else if(nd&&nd._off&&nd._off()) setTimeout(function(){
      if(mode==='edit'&&nd===$('#chart-data')&&nd._off()) chartDlgLeave();
    },0);
    var p=$('#chartpane'); if(!p||p.hidden) return;
    var body=$('#chartpane-body'); if(!body) return;
    var own=chartPaneItem(),box=body.querySelector('.chs-box');
    if(now!==true&&(chartPaneNext().held()
       ||(own&&own===chartPaneAt&&chartPaneBusy()))){
      if(box&&own&&own===chartPaneAt) chsBox(box,own);
      return;
    }
    chartPaneAt=own;
    /* the step of it that is on the slide (47c) */
    var a=own&&chsView(own),steps=chsOk()&&chartTab==='steps';
    var down=body.scrollTop,at=document.activeElement;
    at=at&&body.contains(at)&&at.getAttribute('data-ck');
    if(box&&!(a&&steps)){chsBoxFlush(box);box=null;down=0;}
    [].slice.call(body.childNodes).forEach(function(n){
      if(n!==box) n.remove();});
    /* no chart selected: the pane goes, rather than standing open empty */
    if(!a||!steps) p.classList.remove('code');
    if(!a){paneHide('chartpane');return;}
    $('#chartpane-tabs').hidden=!chsOk();
    $('#chartpane-tab-look').setAttribute('aria-selected',String(!steps));
    $('#chartpane-tab-steps').setAttribute('aria-selected',String(steps));
    if(steps){
      var many=chartPaneOthers().length;
      if(many) chartManySay(cpKit(body,chartPaneWrite),many,true);
      if(box&&many) body.appendChild(box);
      chsBox(box||body.appendChild(mmdEl('div','chs-box')),own);
      return;
    }
    chartLookRows(body,a,own);
    body.scrollTop=down;
    at=at&&body.querySelector('[data-ck="'+at+'"]');
    if(at) at.focus({preventScroll:true});
  }
  /* with several charts selected, which of them each row is for */
  function chartManySay(ui,more,steps){
    ui.lab((more+1)+' charts selected. '+(steps?'These are the steps of '
      +'the object selected last.':'Title, numbers and series are for the '
      +'last chart selected. The rest is for all '+(more+1)+' charts.'))
      .className='np-lab cp-hint';
  }
  /* All that a chart's look can be asked, into `body`, which has the class
     chartpane or is in something that has. `a` is the chart as the slide
     shows it and `own` what is stored: the two differ on a step (47c). */
  function chartLookRows(body,a,own){
    var kit=cpKit(body,chartPaneWrite),lab=kit.lab,row=kit.row,btn=kit.btn,
      numIn=kit.num;
    function text(host,val,ph,fn){
      var i=document.createElement('input');
      i.className='np-goal cp-text';i.type='text';
      i.value=val||'';i.placeholder=ph||'';
      /* the canvas owns arrows, Delete and the tool keys */
      i.addEventListener('keydown',function(e){
        keysHeld(e);if(e.key==='Enter') i.blur();});
      i.addEventListener('change',function(){
        chartPaneWrite(function(a2){fn(a2,i.value.trim());});});
      host.appendChild(i);return i;
    }
    function check(label,on,fn,fits){
      var l=document.createElement('label');
      l.className='np-lab md-check cp-check';
      var c=document.createElement('input');c.type='checkbox';c.checked=!!on;
      c.dataset.ck='c-'+label.replace(/\W+/g,'-');
      c.addEventListener('change',function(){
        chartPaneWrite(function(a2){fn(a2,c.checked);},c.dataset.ck,fits);});
      l.appendChild(c);l.appendChild(document.createTextNode(' '+label));
      body.appendChild(l);return c;
    }
    function ser(a2,si){return (a2.series||[])[si];}
    /* an axis's least and most, and Automatic, which is neither */
    function limitsRow(words,lk,hk,log,key,fits){
      var head=lab(words),r=row(),auto=null;
      head.className+=' cp-limhead';
      function put(k,v,i){
        return function(a2){
          var lo=k===lk?v:chartNum(a2[lk]),hi=k===hk?v:chartNum(a2[hk]);
          if(lo!=null&&hi!=null&&!(hi>lo)){
            if(a2!==a) return;
            toast('The minimum must be smaller than the maximum');
            i.value=a2[k]==null?'':a2[k];return;
          }
          if((a2===a?log:a2[lk==='xmin'?'xlog':'ylog'])&&v!=null&&!(v>0)){
            if(a2!==a) return;
            toast('A logarithmic axis has no zero or below');
            i.value=a2[k]==null?'':a2[k];return;
          }
          if(v==null) delete a2[k]; else a2[k]=v;
          /* a typed field does not redraw the pane (chartPaneWrite) */
          if(auto){
            var none=a2[lk]==null&&a2[hk]==null;
            auto.classList.toggle('on',none);
            auto.setAttribute('aria-pressed',none.toString());
          }
        };
      }
      [[lk,'Least'],[hk,'Most']].forEach(function(o){
        var l=document.createElement('label');l.className='cp-lim';
        l.appendChild(document.createTextNode(o[1]));
        numIn(l,a[o[0]],'auto',o[1]+', '+words.toLowerCase(),
          function(a2,v,i){put(o[0],v,i)(a2);},fits);
        r.appendChild(l);
      });
      auto=btn(head,'Automatic',a[lk]==null&&a[hk]==null,function(){
        chartPaneWrite(function(a2){delete a2[lk];delete a2[hk];},key,fits);},
        'Fit the axis to the numbers',key);
    }
    var ct=chartKind(a),d=chartParse(a);
    var isBar=ct==='bar',isPie=chartPieLike(ct),isH=ct==='hbar';
    var shownN=chartShownN(a);
    var canLog=chartCanLog(a);
    function kindIs(k){return function(x){return chartKind(x)===k;};}
    function every(){return true;}
    var more=chartPaneOthers().length;
    if(more) chartManySay(kit,more);
    if(chsOk()) chsBar(body,own);
    lab('Title');
    text(row(),a.title,'none',function(a2,v){
      if(v) a2.title=v; else delete a2.title;});
    lab('Chart type');
    var gal=chartGallery(chartKindKey(a),function(k){
      chartPaneWrite(function(a2){chartSetKind(a2,k);},'k-'+k[0],every);});
    [].forEach.call(gal.children,function(t){
      t.dataset.ck='k-'+t.dataset.kind;});
    body.appendChild(gal);
    var br=row();br.classList.add('cp-fill');
    btn(br,'Edit numbers',false,function(){
      if(typeof selAnnot==='number') chartDataDlg(selAnnot);},
      ct==='box'?'One column for each group'
      :ct==='hist'?'One column of values':'One row for each category');
    if(a.ref&&a===own) btn(br,'Refresh from table',false,function(){
      var n=chartResyncOne(a);
      if(n){markDirty();refresh();chartPaneSync();
        toast(chartReadSays(a));}
      else toast('The table has not changed');},
      'Read the numbers from the table again');
    /* ---- what this type alone can be asked ---- */
    if(ct==='hist'){
      lab('Bins');
      body.appendChild(chartBinsRow(a,function(){
        chsWrite(a);markDirty();renderSlide();}));
    }
    if(ct==='box') check('Mean, as a cross',a.mean,function(a2,on){
      if(on) a2.mean=1; else delete a2.mean;},kindIs('box'));
    if(isH) check('First category at the bottom',a.rev,function(a2,on){
      if(on) a2.rev=1; else delete a2.rev;},kindIs('hbar'));
    if(ct==='doughnut'){
      lab('Hole, per cent of the whole');
      numIn(row(),a.hole,'60','How much of the doughnut is hole',
        function(a2,v){
          if(v==null) delete a2.hole;
          else a2.hole=Math.max(10,Math.min(90,Math.round(v)));},
        kindIs('doughnut'));
    }
    if(ct==='waterfall') chartWfWells(body,lab,row,btn,a);
    if(canLog){
      check('Logarithmic value axis',a.ylog,function(a2,on){
        if(on) a2.ylog=1; else delete a2.ylog;},chartCanLog);
      if(a.ylog&&a.stack&&ct!=='line'&&ct!=='scatter')
        lab('A stacked chart cannot use a log '
          +'axis.').className='np-lab cp-hint';
      if(ct==='scatter'&&d.numeric)
        check('Logarithmic horizontal axis',a.xlog,function(a2,on){
          if(on) a2.xlog=1; else delete a2.xlog;},kindIs('scatter'));
    }
    check(isPie?'Slice labels (per cent)':ct==='hist'?'Counts over the bins'
        :ct==='box'?'Medians beside the boxes':'Data labels',a.labels,
      function(a2,on){if(on) a2.labels=1; else delete a2.labels;},every);
    lab('Legend');
    var lr=row(),legNow=chartLegendNow(a,shownN);
    lr.classList.add('ch-three');
    CHART_LEGPOS.forEach(function(o){
      btn(lr,o[1],legNow===o[0],function(){
        chartPaneWrite(function(a2){
          chartLegendSet(a2,chartShownN(a2),o[0]);},'leg-'+o[1],every);},
        o[0]==='inside'?'In the top right corner of the plot'
          :o[0]?'':'No legend','leg-'+o[1]);
    });
    if(!isPie){
      var hasR=chartY2Ok(ct)&&(a.series||[]).some(function(se){
        return se&&se.axis==='y2';});
      limitsRow(isH?'Value axis, left to right':'Value axis','ymin','ymax',
        d.ylog,'lim-y',function(x){return !chartPieLike(chartKind(x));});
      if(hasR) limitsRow('Right axis','y2min','y2max',false,'lim-y2',
        function(x){return chartY2Ok(chartKind(x))
          &&(x.series||[]).some(function(se){return se&&se.axis==='y2';});});
      if(ct==='scatter'&&d.numeric)
        limitsRow('Horizontal axis','xmin','xmax',d.xlog,'lim-x',
          kindIs('scatter'));
      lab('Axis titles');
      var ar=row();
      text(ar,a.xlab,isH?'category axis':'x axis',function(a2,v){
        if(v) a2.xlab=v; else delete a2.xlab;});
      text(ar,a.ylab,isH?'value axis':'y axis',function(a2,v){
        if(v) a2.ylab=v; else delete a2.ylab;});
      if(hasR)
        text(row(),a.y2lab,'right axis',function(a2,v){
          if(v) a2.y2lab=v; else delete a2.y2lab;});
    }
    lab(ct==='box'?'Groups':'Series');
    (a.series||[]).forEach(function(se,si){
      if(!se) return;
      var r=row();r.className+=' cp-series';
      if(isPie){
        /* a pie's slices are categories and take the palette in order,
           so a per-series colour well here would control nothing */
        var pd=document.createElement('span');
        pd.className='cp-tags';
        pd.textContent=ct==='doughnut'
          ?'A ring. Its slices take the chart colours in turn'
          :'Its slices take the chart colours in turn';
        r.appendChild(pd);
      }
      var ci=document.createElement('input');ci.type='color';
      ci.hidden=!!isPie||ct==='waterfall';
      ci.className='cp-col';ci.title='Colour';
      var shownCol=seriesColor(se,si);   /* what the slide draws */
      ci.value=/^#[0-9a-f]{6}$/i.test(shownCol)?shownCol
        :CHART_PALETTE[si%CHART_PALETTE.length];
      /* the drag previews on the slide and the release is what the
         history keeps: one snapshot per colour chosen, not one per
         pointer move */
      /* a colour picked here is the author's, even one equal to the
         built-in palette's at this place (seriesOwn) */
      var drawSeries=function(){
        chsWrite(a);
        var l2=stage.querySelector('.annot-layer'),s2=pres.slides[cur];
        if(l2&&s2) renderAnnots(l2,s2);
      };
      wellHold(ci,se,['color','own'],drawSeries);
      ci.addEventListener('input',function(){
        se.color=ci.value;se.own=1;
        drawSeries();
      });
      ci.addEventListener('change',function(){
        chartPaneWrite(function(a2){
          var s2=ser(a2,si); if(s2){s2.color=ci.value;s2.own=1;}});
      });
      r.appendChild(ci);
      var nm=document.createElement('input');nm.type='text';
      nm.className='np-goal cp-name';nm.value=se.name||('Series '+(si+1));
      nm.title='Rename the series';
      nm.addEventListener('keydown',function(e){
        keysHeld(e);if(e.key==='Enter') nm.blur();});
      nm.addEventListener('change',function(){
        chartPaneWrite(function(a2){
          var s2=ser(a2,si); if(!s2) return;
          var was=s2.name;s2.name=nm.value.trim()||was;
          chartRenameTies(a2,was,s2.name);
        });
      });
      r.appendChild(nm);
      if(chartY2Ok(ct)){
        btn(r,se.axis==='y2'?'Right':'Left',se.axis==='y2',function(){
          chartPaneWrite(function(a2){var s2=ser(a2,si); if(!s2) return;
            if(s2.axis==='y2') delete s2.axis; else s2.axis='y2';},
            'ax-'+si);},
          'Use the left or the right axis','ax-'+si);
        if(isBar) btn(r,'Line',se.ct==='line',function(){
          chartPaneWrite(function(a2){var s2=ser(a2,si); if(!s2) return;
            if(s2.ct==='line') delete s2.ct; else s2.ct='line';},'ln-'+si);},
          'Draw this series as a line','ln-'+si);
        btn(r,'Trend',!!se.trend,function(){
          chartPaneWrite(function(a2){var s2=ser(a2,si); if(!s2) return;
            if(s2.trend) delete s2.trend; else s2.trend='linear';},
            'tr-'+si);},
          'Add a trend line','tr-'+si);
      }
      btn(r,se.hide?'Hidden':'Shown',!se.hide,function(){
        chartPaneWrite(function(a2){var s2=ser(a2,si); if(!s2) return;
          if(s2.hide) delete s2.hide; else s2.hide=1;},'sh-'+si);},
        'Show or hide this series',
        'sh-'+si);
      var tags=[],helpers=chartY2Ok(ct)||isH;
      if(se.err&&helpers) tags.push('\u00b1 error bars');
      if(se.band&&helpers&&!isH&&ct!=='area') tags.push('band');
      if(ct==='box'||ct==='hist') tags.push((se.ys||[]).filter(function(v){
        return v!=null&&v!=='';}).length+' values');
      if(tags.length){
        var tg=document.createElement('span');tg.className='cp-tags';
        tg.textContent=tags.join(', ');r.appendChild(tg);
      }
    });
    chartMarkRows(a,ct,kit);
    if((isBar||ct==='area')&&a.stack&&(a.series||[]).some(function(se){
      return se&&(se.band||se.trend);}))
      lab('Bands and trend lines are not drawn on a stacked '
        +'chart.').className='np-lab cp-hint';
    if(chartY2Ok(ct)||isH)
      lab('Error bars: add a column called “Name ±”. Band: “Name lo” and '
        +'“Name hi”.').className='np-lab cp-hint';
  }
  /* ---- A chart from the ribbon ----
     Objects > Chart, beside Diagram. Command search reads the ribbon, so
     it finds the button by its name and the words in CMD_ALIASES. With a
     table selected it is that table's right-click Turn into a chart (a
     chart of its numbers, beside it, linked); otherwise it is the sample
     chart the right-click placed, selected, with its numbers open to type
     over. */
  var CHART_SAMPLE={cats:['A','B','C'],series:[
    {name:'Series 1',ys:[3,5,2]},{name:'Series 2',ys:[2,3,4]}]};
  /* The gallery comes first. The button opens every type as a picture
     under itself; the one picked is placed as above, with the selected
     table's numbers or a sample of that type's own, its numbers open to
     type over. Right-click > Insert a chart opens the same gallery where
     the pointer is. */
  function chartInsertDoor(at,opts){
    var s=pres&&pres.slides[cur]; if(!s) return null;
    var ca=(!opts&&typeof selAnnot==='number')?(s.annots||[])[selAnnot]:null;
    return chartGalleryPop(at||$('#dc-chart'),'',function(k){
      chartInsert(k,(ca&&(s.annots||[]).indexOf(ca)>=0)?ca:null,opts);});
  }
  function chartInsert(k,ca,opts){
    var s=pres&&pres.slides[cur]; if(!s) return null;
    var data=(ca&&ca.k!=='chart')?chartDataOf(ca,k[1]):null;
    var o=opts||{};
    var na=data
      ?placeChart(data,{x:Math.min(64,(ca.x||10)+6),
        y:Math.min(60,(ca.y||10)+6),ref:ca.k==='cell'?ca.ref:null,
        ct:k[1],stack:k[2]})
      :placeChart(chartSample(k[1]),{x:o.x,y:o.y,ct:k[1],stack:k[2],
        into:opts?null:panelWaiting('chart')});
    if(!na) return null;
    var idx=s.annots.indexOf(na);
    var l=stage.querySelector('.annot-layer');
    if(l&&idx>=0) selectAnnot(l,idx);
    if(data) toast(na.ref?'Chart added, linked to the table'
      :'Chart added from the table');
    else chartDataDlg(idx,true);
    return na;
  }
  function chartBoot(){
    var ib=$('#dc-chart');
    if(ib) ib.addEventListener('click',function(e){
      e.stopPropagation();
      if($('#chart-gallery')) chartGalleryClose();   /* a second press */
      else chartInsertDoor(ib);});
    var fb=$('#fmt-chart'),p=$('#chartpane');
    if(fb&&p) fb.addEventListener('click',function(){
      showChartPane(p.hidden||chartTab!=='look','look');});
    ['look','steps'].forEach(function(t){
      var b=$('#chartpane-tab-'+t);
      if(b) b.addEventListener('click',function(){showChartPane(true,t);});});
    var cl=$('#chartpane-close');
    if(cl) cl.addEventListener('click',function(){showChartPane(false);});
  }
  /* one chart, re-read from its table now (the right-click row) */
  function chartRefreshNow(a){
    if(!a||!a.ref){toast('This chart is not linked to a table');return 0;}
    var n=chartResyncOne(a);
    if(n){markDirty();refresh();toast(chartReadSays(a));}
    else toast('The table has not changed');
    return n;
  }
  window.SemDeckChart={place:placeChart,dataOf:chartDataOf,
    fromRows:chartFromRows,dataDlg:chartDataDlg,resync:chartResyncAll,
    refreshNow:chartRefreshNow,
    seriesCount:chartSeriesCount,seriesNames:chartSeriesNames,
    tieDlg:openSeriesTie,pane:showChartPane,
    gallery:chartGalleryPop,setKind:chartSetKind,kindKey:chartKindKey,
    insert:chartInsertDoor,bins:chartBins,box:chartBox,
    waterfall:chartWaterfall,sample:chartSample,
    scale:chartScale,fit:chartLinFit,stacks:chartStackTops,
    svg:chartSvg};
