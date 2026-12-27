/* 57j3-logbook-charts.js: a logbook's charts in its Word file, and
   Word's charts in a logbook. Part of the deck editor's single IIFE (see
   00-page.js); it does not parse on its own. */
  /* ---- Charts, out ----
     A chart on a logbook's page is Word's own: the same parts a .pptx gets
     (pptx.js chartParts: the chart, the workbook behind Edit Data, and for
     a histogram, a box plot and a waterfall the newer chart beside the
     ordinary one for programs that cannot draw it), in line or anchored as
     a picture is. What the editor keeps of a chart and Word does not
     (colours by their names, a band) rides beside it (junoview/charts.json,
     by the chart's own sum), for this editor opening the file again. A
     chart changed in Word is read as Word left it. */
  var DXC_C='http://schemas.openxmlformats.org/drawingml/2006/chart';
  var DXC_CX='http://schemas.microsoft.com/office/drawing/2014/chartex';
  var DXC_CX1='http://schemas.microsoft.com/office/drawing/2015/9/8/chartex';
  var DXC_MC='http://schemas.openxmlformats.org/markup-compatibility/2006';
  var DXC_PK='http://schemas.openxmlformats.org/package/2006/relationships';
  /* what pptx.js takes, as the chart is drawn now (on paper); null when it
     draws nothing */
  function dxChartItem(o,s){
    if(!window.JunoPptx||!JunoPptx._chart) return null;
    var it=chartSpecItem(chsStart(o),slideLook(s),{});
    return it.series.some(function(se){return se&&!se.hide;})?it:null;
  }
  /* its parts into `book` ({c, x, keep}), and its drawing: `draw` puts the
     graphic in line or in an anchor */
  function dxChartRun(book,it,o,n,emu,draw){
    var p=JunoPptx._chart(it,emu.h/12700);
    if(!p) return '';
    /* Word gives a chart that does not say a border with round corners */
    p.xml=p.xml.replace('<c:chart>','<c:roundedCorners val="0"/><c:chart>')
      .replace('</c:chart>','</c:chart><c:spPr><a:noFill/><a:ln><a:noFill/>'
        +'</a:ln></c:spPr>');
    book.c.push(p);
    var cid='rIdC'+book.c.length,xid='',a={};
    Object.keys(o).forEach(function(k){
      if(!/^(x|y|w|h|rot|oid|wrap|wside|anch|lock|grp|hide|priv)$/.test(k))
        a[k]=o[k];});
    book.keep['chart'+book.c.length]={sum:dxChartSum(p.xml),a:a};
    if(p.ex){
      book.x.push(p.ex);xid='rIdX'+book.x.length;
      book.keep['chartEx'+book.x.length]={sum:dxChartSum(p.ex.xml),a:a};
    }
    function graphic(ex){
      return '<wp:docPr id="'+n+'" name="Chart '+n+'" descr="'
        +dxEsc(o.dec?'':o.alt||o.title||'')+'"/><wp:cNvGraphicFramePr/>'
        +'<a:graphic><a:graphicData uri="'+(ex?DXC_CX:DXC_C)+'">'
        +(ex?'<cx:chart xmlns:cx="'+DXC_CX+'" r:id="'+xid+'"/>'
          :'<c:chart xmlns:c="'+DXC_C+'" r:id="'+cid+'"/>')
        +'</a:graphicData></a:graphic>';
    }
    if(!xid) return draw(graphic(false));
    function bare(x){return x.replace(/^<w:r>/,'').replace(/<\/w:r>$/,'');}
    return '<w:r><mc:AlternateContent xmlns:mc="'+DXC_MC+'"><mc:Choice '
      +'xmlns:cx1="'+DXC_CX1+'" Requires="cx1">'+bare(draw(graphic(true)))
      +'</mc:Choice><mc:Fallback>'+bare(draw(graphic(false)))
      +'</mc:Fallback></mc:AlternateContent></w:r>';
  }
  function dxChartSum(x){
    var b=typeof x==='string'?new TextEncoder().encode(x):x;
    return b.length+':'+JunoPptx._crc32(b);
  }
  /* the parts into the file: {types, rels} to declare them */
  function dxChartParts(zip,book){
    var OO='application/vnd.openxmlformats-officedocument.',types='',rels='';
    function relsOf(list){
      return DX_XML+'<Relationships xmlns="'+DXC_PK+'">'+list.map(function(r,i){
        return '<Relationship Id="rId'+(i+1)+'" Type="'+r[0]+'" Target="'+r[1]
          +'"/>';}).join('')+'</Relationships>';
    }
    book.c.forEach(function(p,i){
      var n=i+1,wb='Junoview_Chart_Data'+n+'.xlsx';
      zip.addText('word/charts/chart'+n+'.xml',p.xml);
      zip.add('word/embeddings/'+wb,p.book);
      zip.addText('word/charts/_rels/chart'+n+'.xml.rels',
        relsOf([[DX_R+'/package','../embeddings/'+wb]]));
      types+='<Override PartName="/word/charts/chart'+n+'.xml" ContentType="'
        +OO+'drawingml.chart+xml"/>';
      rels+='<Relationship Id="rIdC'+n+'" Type="'+DX_R+'/chart" Target="charts/'
        +'chart'+n+'.xml"/>';
    });
    book.x.forEach(function(p,i){
      var n=i+1,wb='Junoview_ChartEx_Data'+n+'.xlsx',at='word/charts/chartEx';
      zip.addText(at+n+'.xml',p.xml);
      zip.addText(at+'Colors'+n+'.xml',p.colors);
      zip.addText(at+'Style'+n+'.xml',p.style);
      zip.add('word/embeddings/'+wb,p.book);
      zip.addText('word/charts/_rels/chartEx'+n+'.xml.rels',relsOf([
        [DX_R+'/package','../embeddings/'+wb],
        ['http://schemas.microsoft.com/office/2011/relationships/chartColorStyle',
          'chartExColors'+n+'.xml'],
        ['http://schemas.microsoft.com/office/2011/relationships/chartStyle',
          'chartExStyle'+n+'.xml']]));
      types+='<Override PartName="/'+at+n+'.xml" ContentType="application/vnd.'
        +'ms-office.chartex+xml"/><Override PartName="/'+at+'Colors'+n
        +'.xml" ContentType="application/vnd.ms-office.chartcolorstyle+xml"/>'
        +'<Override PartName="/'+at+'Style'+n+'.xml" ContentType="application/'
        +'vnd.ms-office.chartstyle+xml"/>';
      rels+='<Relationship Id="rIdX'+n+'" Type="http://schemas.microsoft.com/'
        +'office/2014/relationships/chartEx" Target="charts/chartEx'+n+'.xml"/>';
    });
    if(book.c.length){
      types='<Default Extension="xlsx" ContentType="'+OO
        +'spreadsheetml.sheet"/>'+types;
      zip.addText('junoview/charts.json',JSON.stringify(book.keep));
    }
    return {types:types,rels:rels};
  }
  /* ---- CHARTS, in ---------------------------------------------------------
     A Word chart as the editor's own: what it draws, from the numbers Word
     keeps with it (its caches) or, with none, from its workbook -- the
     series, the axes' titles, limits and scales, a second axis, labels,
     error bars, a trend line, the legend -- and Word 2016's histogram, box
     plot and waterfall. The same answers the .pptx reader gives
     (notebook/pptx_read.py _chart, _chart_ex). */
  function dxcAll(el,path){
    var at=[el];
    path.split('/').forEach(function(nm){
      var nx=[];
      at.forEach(function(e){
        dxuKids(e,nm).forEach(function(k){nx.push(k);});});
      at=nx;
    });
    return at;
  }
  function dxcOne(el,path){return el?dxcAll(el,path)[0]||null:null;}
  function dxcVal(el,path){
    var e=dxcOne(el,path);
    return e?(e.getAttribute('val')||''):'';
  }
  function dxcNum(v){
    var n=parseFloat(v);
    return isFinite(n)?n:null;
  }
  function dxcWords(el){
    if(!el) return '';
    var t='';
    dxuNs(el,DXU_A,'t').forEach(function(x){t+=x.textContent;});
    if(t.trim()) return t.trim();
    var v=dxuNs(el,DXC_C,'v')[0];
    return v?String(v.textContent||'').trim():'';
  }
  function dxcRel(cx,rid,from){
    var rels=from?dxiRels(dxiXml(cx.z,from.replace(/([^\/]+)$/,'_rels/$1.rels')))
      :cx.rels;
    var rel=rid&&rels[rid];
    if(!rel) return '';
    var base=from?from.replace(/[^\/]+$/,''):'word/',t=rel.t;
    if(t.charAt(0)==='/') return t.slice(1);
    var out=[];
    (base+t).split('/').forEach(function(p){
      if(p==='..') out.pop(); else if(p&&p!=='.') out.push(p);});
    return out.join('/');
  }
  function dxuChart(gd,wmm,hmm,cx){
    var ref=dxuNs(gd,DXC_C,'chart')[0]||dxuNs(gd,DXC_CX,'chart')[0];
    var rid=ref&&(ref.getAttributeNS(DX_R,'id')||ref.getAttribute('r:id'));
    var path=dxcRel(cx,rid),a=dxcKept(cx,path);
    if(!a){
      var doc=path&&dxiXml(cx.z,path);
      if(!doc) return null;
      a=ref.namespaceURI===DXC_CX?dxcEx(doc,cx):dxcPlain(doc,cx,path);
    }
    if(!a) return null;
    a.w=Math.round(wmm/cx.pw*100*1000)/1000;
    a.h=Math.round(hmm/cx.ph*100*1000)/1000;
    cx.nObj++;
    return a;
  }
  /* our own, as it was, while nobody has changed it since */
  function dxcKept(cx,path){
    var m=/^word\/charts\/(chart(?:Ex)?\d+)\.xml$/.exec(path||'');
    if(!m||!cx.z['junoview/charts.json']) return null;
    try{
      var k=JSON.parse(new TextDecoder().decode(cx.z['junoview/charts.json']))[m[1]];
      if(!k||!k.a||k.a.k!=='chart'||k.sum!==dxChartSum(cx.z[path])) return null;
      return deep(k.a);
    }catch(e){return null;}
  }
  function dxcPlain(doc,cx,path){
    var root=doc.documentElement,plot=dxcOne(root,'chart/plotArea');
    if(!plot) return null;
    var KIND={barChart:'bar',bar3DChart:'bar',lineChart:'line',line3DChart:'line',
      areaChart:'area',area3DChart:'area',pieChart:'pie',pie3DChart:'pie',
      ofPieChart:'pie',doughnutChart:'doughnut',scatterChart:'scatter',
      bubbleChart:'scatter',radarChart:'line',stockChart:'line'};
    var across=dxuNs(plot,DXC_C,'barDir').some(function(d){
      return d.getAttribute('val')==='bar';});
    var it={title:dxcWords(dxcOne(root,'chart/title/tx')),xlab:'',ylab:'',y2lab:''},
      right={},rev=false,seen=0;
    /* the axes: which is on the right, and what each says */
    dxuKids(plot).forEach(function(ax){
      var t=ax.localName;
      if(t!=='valAx'&&t!=='catAx'&&t!=='dateAx') return;
      var p=dxcVal(ax,'axPos');
      if(across){
        p=t==='valAx'?'l':'b';
        if(t==='valAx'&&++seen>1) return;
        if(t!=='valAx') rev=dxcVal(ax,'scaling/orientation')!=='maxMin';
      }
      if(t==='valAx'&&p==='r') right[dxcVal(ax,'axId')]=1;
      var log=!!dxcOne(ax,'scaling/logBase'),
        k={l:'y',r:'y2',b:'x'}[p];
      if(t==='valAx'&&log){if(p==='l') it.ylog=1; else if(p==='b') it.xlog=1;}
      if(t==='valAx'&&k) ['min','max'].forEach(function(e){
        var v=dxcNum(dxcVal(ax,'scaling/'+e));
        if(v!=null&&it[k+e]==null) it[k+e]=v;});
      var w=dxcWords(dxcOne(ax,'title/tx')),lk={b:'xlab',l:'ylab',r:'y2lab'}[p];
      if(w&&lk&&!it[lk]) it[lk]=w;
    });
    var series=[],cats=[],ct='',stack='',labels=false,hole=0;
    /* the file's theme, for a colour said by its name in it (accent1,
       lighter or darker), and for a series that says none: Word draws
       those in the theme's accents, in turn */
    var theme=(cx&&cx.z&&typeof dxiFxTheme==='function')?dxiFxTheme(cx.z):{};
    function themed(el){
      if(!el) return '';
      var f=dxuNs(el,DXU_A,'solidFill')[0];
      var k=f&&dxuNs(f,DXU_A,'schemeClr')[0];
      if(!k) return dxuColour(el);
      var v=String(k.getAttribute('val')||''),
        c=theme[{bg1:'lt1',tx1:'dk1',bg2:'lt2',tx2:'dk2'}[v]||v]||'';
      if(!c) return dxuColour(el);
      /* lighter or darker, as Word's gallery says one */
      function num(n){var q=dxuNs(k,DXU_A,n)[0];
        return q?(+q.getAttribute('val')||0)/100000:null;}
      var sh=num('shade'),ti=num('tint'),lm=num('lumMod'),lo=num('lumOff');
      if(sh!=null) c=tblMix('#000000',c,1-sh);
      if(ti!=null) c=tblMix('#ffffff',c,1-ti);
      if(lm!=null&&lm<1) c=tblMix('#000000',c,1-lm);
      if(lo!=null&&lo>0) c=tblMix('#ffffff',c,lo);
      return c;
    }
    dxuKids(plot).forEach(function(g){
      var k=KIND[g.localName];
      if(!k) return;
      if(k==='bar'&&across) k='hbar';
      if(k==='doughnut'&&!hole) hole=dxcNum(dxcVal(g,'holeSize'))||0;
      if(!ct||(k==='bar'&&ct==='line')) ct=k;
      var gv=dxcVal(g,'grouping');
      if(/^(bar|hbar|area)$/.test(k)&&!stack)
        stack=gv==='percentStacked'?'pct':gv==='stacked'?'std':'';
      var onRight=!across&&dxcAll(g,'axId').some(function(x){
        return right[x.getAttribute('val')];});
      dxuKids(g,'ser').forEach(function(s){
        var ys=dxuCache(dxcOne(s,'val')||dxcOne(s,'yVal')),
          c=dxuCache(dxcOne(s,'cat')||dxcOne(s,'xVal'));
        if(dxcVal(s,'dLbls/showVal')==='1'||dxcVal(s,'dLbls/showPercent')==='1')
          labels=true;
        if(!ys.length) return;
        if(c.length>cats.length) cats=c.map(String);
        var o={name:dxcWords(dxcOne(s,'tx'))||('Series '+(series.length+1)),
          ys:ys.map(dxcNum)};
        var sp=dxcOne(s,'spPr'),col=sp&&themed(sp);
        if(!col&&sp) col=themed(dxcOne(sp,'ln'));
        if(!col) col=themed(dxcOne(s,'marker/spPr'));
        if(!col) col=theme['accent'+(series.length%6+1)]||'';
        if(col) o.color=col;
        dxuKids(s,'dPt').forEach(function(q){
          var i=dxcNum(dxcVal(q,'idx')),c=themed(dxcOne(q,'spPr'))
            ||themed(dxcOne(q,'marker/spPr'));
          if(!c||c===col||!(i>=0&&i<ys.length)) return;
          o.pts=o.pts||ys.map(function(){return '';});
          o.pts[i]=c;});
        if(onRight) o.axis='y2';
        if(k==='line') o._ln=1;
        if(dxcOne(s,'trendline')) o.trend='linear';
        var er=dxuCache(dxcOne(s,'errBars/plus')).map(dxcNum);
        if(er.length) o.err=er;
        series.push(o);
      });
    });
    if(!ct) return null;
    if(!series.length){
      var got=dxcBook(cx,path,root);
      if(!got) return null;
      cats=got.cats;series=got.series;
    }
    series.forEach(function(o){
      if(o._ln&&ct==='bar') o.ct='line';
      delete o._ln;
    });
    if(!cats.length){
      var n=0;
      series.forEach(function(s){n=Math.max(n,s.ys.length);});
      for(var i=0;i<n;i++) cats.push(String(i+1));
    }
    it.ct=ct;it.cats=cats;it.series=series;it.stack=stack;it.labels=labels;
    if(ct==='hbar'&&rev) it.rev=1;
    if(ct==='doughnut'&&hole) it.hole=hole;
    if(ct!=='scatter') delete it.xlog;
    var leg=dxcOne(root,'chart/legend');
    it.leg=!!leg;
    if(leg) it.legpos=dxcLegend(dxcVal(leg,'legendPos')||'r',
      dxcOne(leg,'overlay')&&!/^(0|false)$/.test(dxcVal(leg,'overlay')));
    return dxcAnnot(it);
  }
  function dxcLegend(pos,over){
    return over?'inside':({t:'top',l:'left',b:'bottom'})[pos]||'right';
  }
  /* an item as the .pptx reader gives one, as the deck's chart */
  function dxcAnnot(it){
    var a={k:'chart',ct:it.ct||'bar',cats:it.cats||[],series:it.series};
    if(it.title) a.title=it.title;
    if(it.leg===false) a.leg=0;
    if(it.stack) a.stack=it.stack==='pct'?'pct':1;
    if(it.ylog) a.ylog=1;
    if(it.labels) a.labels=1;
    ['xlab','ylab','y2lab'].forEach(function(k){if(it[k]) a[k]=String(it[k]);});
    chartFromPptx(a,it);
    return a;
  }
  /* the workbooks of the charts that carry no numbers themselves, unzipped
     before the file is read */
  function dxcBooks(z){
    var jobs=[];
    z.__books={};
    Object.keys(z).forEach(function(nm){
      if(!/^word\/charts\/[^\/]+\.xml$/.test(nm)) return;
      var x=new TextDecoder().decode(z[nm]);
      if(/<(c|cx):pt[ >]/.test(x)||!/externalData/.test(x)) return;
      var rels=dxiRels(dxiXml(z,nm.replace(/([^\/]+)$/,'_rels/$1.rels')));
      Object.keys(rels).forEach(function(id){
        var at=dxcRel({z:z},id,nm);
        if(!/\.xlsx$/i.test(at)||!z[at]) return;
        jobs.push(dxiUnzip(z[at].slice().buffer).then(function(b){
          z.__books[at]=b;}).catch(function(){}));
      });
    });
    return Promise.all(jobs).then(function(){return z;});
  }
  /* the numbers of a chart whose caches were taken out, from its sheet:
     names along row 1, categories down column A */
  function dxcBook(cx,path,root){
    var e=dxcOne(root,'externalData'),
      rid=e&&(e.getAttributeNS(DX_R,'id')||e.getAttribute('r:id'));
    var at=dxcRel(cx,rid,path),book=at&&cx.books&&cx.books[at];
    if(!book) return null;
    var sh=dxiXml(book,'xl/worksheets/sheet1.xml');
    if(!sh) return null;
    var ss=dxiXml(book,'xl/sharedStrings.xml'),
      words=ss?dxuKids(ss.documentElement,'si').map(function(x){
        return x.textContent||'';}):[];
    var rows=[];
    Array.prototype.forEach.call(sh.getElementsByTagName('*'),function(c){
      if(c.localName!=='c') return;
      var m=/^([A-Z]{1,3})(\d+)$/.exec(c.getAttribute('r')||''),n=0,v='';
      if(!m||+m[2]>5000) return;
      m[1].split('').forEach(function(ch){n=n*26+ch.charCodeAt(0)-64;});
      dxuKids(c).forEach(function(x){
        if(x.localName==='v'||x.localName==='is') v=x.textContent;});
      if(c.getAttribute('t')==='s') v=words[+v]||'';
      (rows[m[2]-1]=rows[m[2]-1]||[])[n-1]=v;
    });
    var head=rows[0]||[],out={cats:[],series:[]};
    rows.slice(1).forEach(function(r){
      if(r) out.cats.push(String(r[0]==null?'':r[0]));});
    for(var c=1;c<head.length;c++){
      var ys=rows.slice(1).filter(Boolean).map(function(r){return dxcNum(r[c]);});
      if(ys.some(function(y){return y!=null;}))
        out.series.push({name:String(head[c]||('Series '+c)),ys:ys});
    }
    return out.series.length?out:null;
  }
  /* Word 2016's charts: a histogram, a box plot, a waterfall; null for any
     other (a treemap, a map), which is left to the one beside it */
  function dxcEx(doc){
    var root=doc.documentElement,
      region=dxcOne(root,'chart/plotArea/plotAreaRegion');
    if(!region) return null;
    var sers=dxuKids(region,'series').filter(function(s){
      return !/^(1|true)$/.test(s.getAttribute('hidden')||'');});
    var ids={};
    sers.forEach(function(s){ids[s.getAttribute('layoutId')||'']=1;});
    var one=Object.keys(ids),kind=one.length===1?({boxWhisker:'box',
      waterfall:'waterfall',clusteredColumn:'hist'})[one[0]]||'':'';
    if(!kind||(kind==='hist'&&sers.some(function(s){
      return !dxcOne(s,'layoutPr/binning');}))) return null;
    function pts(lvl){
      var o=[];
      dxuKids(lvl,'pt').forEach(function(p){
        var i=+p.getAttribute('idx');
        if(i>=0&&i<100000) o[i]=p.textContent||'';});
      var n=Math.max(o.length,Math.min(+lvl.getAttribute('ptCount')||0,100000));
      for(var i=0;i<n;i++) if(o[i]==null) o[i]='';
      return o;
    }
    var data={};
    dxcAll(root,'chartData/data').forEach(function(d){
      var got={c:[],y:[]};
      dxuKids(d,'strDim').forEach(function(x){
        var l=dxuKids(x,'lvl')[0];
        if(x.getAttribute('type')==='cat'&&l&&!got.c.length) got.c=pts(l);});
      dxuKids(d,'numDim').some(function(x){
        var l=dxuKids(x,'lvl')[0];
        if(!l||!/^(val|size|y)$/.test(x.getAttribute('type')||'')) return false;
        got.y=pts(l).map(function(v){return v.trim()?dxcNum(v):null;});
        return true;});
      data[d.getAttribute('id')||'0']=got;
    });
    var it={ct:kind,cats:[],series:[],stack:'',labels:false},groups=[];
    sers.forEach(function(s,n){
      var got=data[dxcVal(s,'dataId')||'0'];
      if(!got||!got.y.some(function(v){return v!=null;})) return;
      var tx=dxcOne(s,'tx'),v=tx&&dxuNs(tx,DXC_CX,'v')[0],
        name=String((v&&v.textContent)||dxcWords(tx)||('Series '+(n+1))).trim(),
        col=dxuColour(dxcOne(s,'spPr')),vis=dxcOne(s,'dataLabels/visibility'),
        lay=dxcOne(s,'layoutPr'),ys=got.y.slice();
      if(dxcOne(s,'dataLabels')&&(!vis||!/^(0|false)$/.test(vis.getAttribute('value')||'')))
        it.labels=true;
      function ser(nm,y){
        var o={name:nm,ys:y};
        if(col) o.color=col;
        return o;
      }
      if(kind==='waterfall'){
        if(it.series.length) return;
        var tot=ys.map(function(){return 0;});
        dxcAll(lay,'subtotals/idx').forEach(function(x){
          var i=+x.getAttribute('val');if(i>=0&&i<tot.length) tot[i]=1;});
        /* a total that is only the running total goes on following the steps */
        var run=0,out=ys.map(function(y,i){
          if(!tot[i]){run+=y||0;return y;}
          var same=y!=null&&Math.abs(y-run)<=1e-9*Math.max(1,Math.abs(run));
          if(y!=null) run=y;
          return same&&i?null:y;
        });
        it.cats=got.c;
        it.series.push({name:name,ys:out,tot:tot});
        var wfc={};
        dxuKids(s,'dataPt').forEach(function(p){
          var i=+p.getAttribute('idx'),c=dxuColour(dxcOne(p,'spPr'));
          if(!(i>=0&&i<ys.length)||!c) return;
          var k=tot[i]?'tot':(ys[i]||0)<0?'down':'up';
          if(!wfc[k]) wfc[k]=c;
        });
        if(Object.keys(wfc).length) it.wfc=wfc;
        return;
      }
      if(kind==='hist'){
        [['binSize','binw'],['binCount','bins']].forEach(function(b){
          var e=dxcOne(lay,'binning/'+b[0]),
            w=e&&dxcNum(e.getAttribute('val')||e.textContent);
          if(w>0) it[b[1]]=w;});
        it.series.push(ser(name,ys));
        return;
      }
      var mm=dxcOne(lay,'visibility');
      if(mm&&/^(1|true)$/.test(mm.getAttribute('meanMarker')||'')) it.mean=1;
      var by={},order=[];
      ys.forEach(function(y,i){
        var g=got.c[i]||'';
        if(!by[g]){by[g]=[];order.push(g);}
        by[g].push(y);});
      order.forEach(function(g){
        if(groups.indexOf(g)<0) groups.push(g);
        var o=ser(order.length<2?name:sers.length===1?g:(g+' '+name).trim(),by[g]);
        o._g=g;it.series.push(o);});
    });
    if(!it.series.length) return null;
    if(kind==='box'&&sers.length>1) it.series.sort(function(x,y){
      return groups.indexOf(x._g)-groups.indexOf(y._g);});
    it.series.forEach(function(o){delete o._g;});
    if(kind!=='waterfall'){
      var most=0;
      it.series.forEach(function(o){most=Math.max(most,o.ys.length);});
      for(var i=0;i<most;i++) it.cats.push(String(i+1));
    }
    var val=null,cat=null;
    dxcAll(root,'chart/plotArea/axis').forEach(function(x){
      if(!val&&dxcOne(x,'valScaling')) val=x;
      if(!cat&&dxcOne(x,'catScaling')) cat=x;});
    function ttl(el){return dxcWords(dxcOne(el,'title'))
      ||String((dxcOne(el,'title/tx/txData/v')||{}).textContent||'').trim();}
    var sc=dxcOne(val,'valScaling');
    if(sc) ['min','max'].forEach(function(e){
      var v=dxcNum(sc.getAttribute(e));
      if(v!=null) it['y'+e]=v;});
    it.title=ttl(dxcOne(root,'chart'));
    it.xlab=ttl(cat);it.ylab=ttl(val);
    var leg=dxcOne(root,'chart/legend');
    /* the groups of a box plot are named under their boxes here */
    it.leg=!!leg&&kind!=='box';
    if(it.leg) it.legpos=dxcLegend(leg.getAttribute('pos')||'r',
      /^(1|true)$/.test(leg.getAttribute('overlay')||''));
    return dxcAnnot(it);
  }
