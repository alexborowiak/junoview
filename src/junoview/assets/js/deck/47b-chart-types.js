  /* ================================================================
     47b-chart-types.js: more chart types

     Part of the deck editor's single IIFE (see 00-page.js); it does not
     parse on its own. Nothing here runs at load beyond declarations.

     47-charts.js has the model (`chartParse`), the picture (`chartSvg`),
     the numbers pop-up and the Chart pane. This file adds to each of them
     for the horizontal bar, area, histogram, box plot, doughnut and
     waterfall types:

       - The gallery: every type as a drawn picture with its name, used on
         Insert > Chart, in the Chart pane and from a right click on a
         chart.
       - The legend, laid out wherever the author puts it, and axis
         limits, for every type that has axes.
       - The arithmetic a type needs before it is drawn: bins, quartiles,
         running totals. Pure, so a test runs it (test_more_chart_types).
       - The drawing of the types chartSvg's own four do not cover.

     What a type is in the file: `ct`, and for a histogram and a box plot,
     series whose `ys` are raw values, with null for a blank cell, rather
     than one number per category. Absent keys keep their original
     meaning, so older saved decks draw unchanged. */

  /* ---- The types ------------------------------------------------------
     [key, ct, stack, name, what it shows], in the order the gallery draws
     them, four to a row. A stacked type is a tile of its own rather than
     a switch found afterwards. */
  var CHART_GALLERY=[
    ['bar','bar','','Bar','A bar for each number, side by side'],
    ['bar-s','bar','std','Stacked bar','Each category’s numbers piled into one bar'],
    ['bar-p','bar','pct','100% bar','Each category’s numbers as shares of one bar'],
    ['line','line','','Line','A line for each series'],
    ['hbar','hbar','','Horizontal bar','Bars across the page, with room for long names'],
    ['hbar-s','hbar','std','Stacked horizontal','Horizontal bars, each category piled into one'],
    ['hbar-p','hbar','pct','100% horizontal','Horizontal bars of shares'],
    ['scatter','scatter','','Scatter','A point for each number; numbers in the first column make a number axis'],
    ['area','area','','Area','A line for each series, filled down to zero'],
    ['area-s','area','std','Stacked area','The series piled on one another'],
    ['area-p','area','pct','100% area','The series as shares of the whole'],
    ['waterfall','waterfall','','Waterfall','Steps up and down to a total'],
    ['pie','pie','','Pie','The first series as slices'],
    ['doughnut','doughnut','','Doughnut','A ring of slices for each series'],
    ['hist','hist','','Histogram','How many of the values fall in each range'],
    ['box','box','','Box plot','The median, quartiles, whiskers and outliers of each group']];
  /* the type an item is drawn as: an unknown one (a newer file's) is bars,
     which is what chartSvg has always drawn for it */
  function chartKind(a){
    var c=String((a&&a.ct)||'bar');
    return CHART_GALLERY.some(function(k){return k[1]===c;})?c:'bar';
  }
  /* slices rather than axes */
  function chartPieLike(ct){return ct==='pie'||ct==='doughnut';}
  /* columns of raw values, with blanks, rather than a number a category */
  function chartRaw(ct){return ct==='hist'||ct==='box';}
  function chartKindKey(a){
    var ct=chartKind(a),st=a&&a.stack?(a.stack==='pct'?'pct':'std'):'';
    var hit=CHART_GALLERY.filter(function(k){
      return k[1]===ct&&k[2]===st;})[0]
      ||CHART_GALLERY.filter(function(k){return k[1]===ct;})[0];
    return hit[0];
  }
  function chartKindName(a){
    var key=chartKindKey(a);
    return CHART_GALLERY.filter(function(k){return k[0]===key;})[0][3];
  }
  /* ---- A type, drawn small ---- */
  function chartKindPic(key){
    var p='';
    function r(x,y,w,h,c,o){
      p+='<rect class="ck-'+c+'" x="'+x+'" y="'+y+'" width="'+w+'" height="'
        +h+'"'+(o?' opacity="'+o+'"':'')+'/>';}
    function pl(pts,c){
      p+='<polyline class="ck-l'+c+'" points="'+pts+'"/>';}
    function pg(pts,c,o){
      p+='<polygon class="ck-'+c+'" points="'+pts+'"'
        +(o?' opacity="'+o+'"':'')+'/>';}
    function dot(x,y,c){
      p+='<circle class="ck-'+c+'" cx="'+x+'" cy="'+y+'" r="1.9"/>';}
    function ax(){p+='<path class="ck-ax" d="M4.5 2v27.5H46"/>';}
    function sector(a0,a1,r0,r1,c){
      var x=24,y=16;
      function at(rr,t){return (x+rr*Math.cos(t)).toFixed(2)+' '
        +(y+rr*Math.sin(t)).toFixed(2);}
      var big=(a1-a0)>Math.PI?1:0;
      p+='<path class="ck-'+c+'" d="M'+at(r1,a0)+'A'+r1+' '+r1+' 0 '+big
        +' 1 '+at(r1,a1)+(r0?'L'+at(r0,a1)+'A'+r0+' '+r0+' 0 '+big+' 0 '
        +at(r0,a0):'L'+x+' '+y)+'Z"/>';
    }
    var m=/^(bar|hbar|area)(?:-(s|p))?$/.exec(key);
    if(m&&m[1]==='bar'){
      ax();
      [[12,8,5],[19,14,9],[9,16,12]].forEach(function(v,i){
        var x=8+i*13,f=m[2]==='p'?26/(v[0]+v[1]):0.75;
        if(!m[2]){r(x,29-v[0],4.5,v[0],'a');r(x+5,29-v[1],4.5,v[1],'b');return;}
        r(x,29-v[0]*f,9,v[0]*f,'a');
        r(x,29-(v[0]+v[1])*f,9,v[1]*f,'b');
      });
    } else if(m&&m[1]==='hbar'){
      ax();
      [[22,14],[34,24],[16,26]].forEach(function(v,i){
        var y=3.5+i*8.6,f=m[2]==='p'?39/(v[0]+v[1]):0.62;
        if(!m[2]){r(5,y,v[0],3.4,'a');r(5,y+3.7,v[1],3.4,'b');return;}
        r(5,y,v[0]*f,6.6,'a');r(5+v[0]*f,y,v[1]*f,6.6,'b');
      });
    } else if(m){
      ax();
      if(!m[2]){
        pg('5,29 5,18 16,10 27,15 38,6 45,9 45,29','a','.55');
        pg('5,29 5,25 16,20 27,23 38,17 45,19 45,29','b','.9');
      } else if(m[2]==='s'){
        pg('5,29 5,23 18,19 31,21 45,15 45,29','a');
        pg('5,23 18,19 31,21 45,15 45,6 31,11 18,9 5,16','b');
      } else {
        pg('5,29 5,20 18,15 31,18 45,12 45,29','a');
        pg('5,20 18,15 31,18 45,12 45,3 5,3','b');
      }
    } else if(key==='line'){
      ax();pl('6,24 16,15 26,19 36,8 45,11','a');pl('6,14 16,20 26,11 36,17 45,22','b');
    } else if(key==='scatter'){
      ax();
      [[10,24],[16,18],[22,20],[28,12],[35,13],[41,6]].forEach(function(q){
        dot(q[0],q[1],'a');});
      [[13,12],[24,9],[33,21],[42,17]].forEach(function(q){dot(q[0],q[1],'b');});
    } else if(key==='pie'||key==='doughnut'){
      var ri=key==='pie'?0:7.5;
      sector(-Math.PI/2,0.75,ri,13.5,'a');
      sector(0.75,2.75,ri,13.5,'b');
      sector(2.75,Math.PI*1.5,ri,13.5,'c');
    } else if(key==='hist'){
      ax();
      [4,9,17,24,19,11,5].forEach(function(h,i){
        r(5.5+i*5.7,29-h,5.2,h,'a');});
    } else if(key==='box'){
      ax();
      [[12,9,21,16,5,26],[25,6,17,10,3,24],[38,13,23,19,9,27]].forEach(
        function(b,i){
          p+='<path class="ck-w" d="M'+b[0]+' '+b[4]+'V'+b[5]+'M'+(b[0]-2.5)
            +' '+b[4]+'h5M'+(b[0]-2.5)+' '+b[5]+'h5"/>';
          r(b[0]-4,b[1],8,b[2]-b[1],i===1?'b':'a');
          p+='<path class="ck-m" d="M'+(b[0]-4)+' '+b[3]+'h8"/>';
        });
    } else {   /* waterfall */
      ax();
      [[7,9,20,'c'],[15,4,11,'a'],[23,5,7,'b'],[31,12,6,'b'],[39,18,11,'c']]
        .forEach(function(b){r(b[0],b[1],6.2,b[2],b[3]);});
    }
    return '<svg class="ck-pic" viewBox="0 0 48 32" aria-hidden="true" '
      +'focusable="false">'+p+'</svg>';
  }
  /* ---- The gallery ----------------------------------------------------
     One set of tiles for every door, so a type is found in the same place
     wherever the author asks for one. `now` is the pressed tile's key. */
  function chartGallery(now,pick){
    var g=document.createElement('div');
    g.className='ck-grid';
    g.setAttribute('role','group');g.setAttribute('aria-label','Chart types');
    CHART_GALLERY.forEach(function(k){
      var b=document.createElement('button');
      b.type='button';b.className='ck-tile'+(k[0]===now?' on':'');
      b.dataset.kind=k[0];b.title=k[4];
      b.setAttribute('aria-pressed',(k[0]===now).toString());
      b.innerHTML=chartKindPic(k[0])+'<span>'+k[3]+'</span>';
      b.addEventListener('click',function(e){
        e.stopPropagation();pick(k);});
      g.appendChild(b);
    });
    /* the arrow keys walk the tiles, four to a row, as a gallery's do */
    g.addEventListener('keydown',function(e){
      var step={ArrowLeft:-1,ArrowRight:1,ArrowUp:-4,ArrowDown:4}[e.key];
      if(!step) return;
      var all=[].slice.call(g.children),i=all.indexOf(document.activeElement);
      if(i<0) return;
      e.preventDefault();e.stopPropagation();
      var n=all[i+step]; if(n) n.focus();
    });
    return g;
  }
  function chartGalleryClose(){
    var p=$('#chart-gallery'); if(p) p.remove();
  }
  /* the gallery under the control that asked for it, or at the pointer */
  function chartGalleryPop(at,now,pick){
    chartGalleryClose();
    var m=document.createElement('div');
    m.className='sh-menu chart-gallery';m.id='chart-gallery';
    m.setAttribute('role','dialog');m.setAttribute('aria-label','Chart type');
    menuHead(m,'Chart type');
    var shut=null;
    m.appendChild(chartGallery(now,function(k){
      if(shut) shut(); else m.remove();
      pick(k);}));
    var ev=at&&at.getBoundingClientRect?(function(r){
      return {clientX:r.left,clientY:r.bottom};})(at.getBoundingClientRect())
      :(at&&isFinite(at.clientX)?at:{clientX:200,clientY:200});
    shut=floatAt(m,ev);
    /* a tick later: the Enter that ran the door (command search) is still
       being pressed, and would press the tile */
    var f=m.querySelector('.ck-tile.on')||m.querySelector('.ck-tile');
    setTimeout(function(){if(f&&f.isConnected) f.focus();},0);
    return m;
  }
  /* ---- A type chosen ---------------------------------------------------
     The numbers stay: a bar chart turned into a box plot is a box a
     series of the same numbers. The exception is a chart whose numbers
     are still a sample nobody has typed over, which takes the new type's
     sample -- three numbers are not a histogram of anything. */
  function chartSetKind(a,k){
    var sample=chartIsSample(a);
    a.ct=k[1];
    if(k[2]) a.stack=k[2]==='pct'?'pct':1; else delete a.stack;
    if(sample){
      var d=chartSample(k[1]);
      a.cats=d.cats;a.series=d.series;
    }
  }
  /* numbers to type over, of the shape the type takes */
  var CHART_SAMPLES={
    pie:{cats:['A','B','C'],series:[{name:'Series 1',ys:[3,5,2]}]},
    hist:{cats:[],series:[{name:'Values',ys:[12,15,18,19,21,22,22,23,24,24,
      25,25,26,26,27,27,28,28,29,30,31,31,32,33,35,36,38,41]}]},
    box:{cats:[],series:[
      {name:'Control',ys:[4.1,4.6,5.0,5.2,5.3,5.6,5.9,6.2,6.4,9.1]},
      {name:'Low dose',ys:[5.4,5.9,6.3,6.6,6.8,7.0,7.4,7.7,8.1,8.6]},
      {name:'High dose',ys:[6.0,7.2,7.9,8.3,8.6,8.8,9.1,9.6,10.2,11.0]}]},
    waterfall:{cats:['Opening','Sales','Refunds','Costs','Closing'],
      series:[{name:'Change',ys:[100,45,-12,-38,null],tot:[1,0,0,0,1]}]}
  };
  function chartSample(ct){
    var d=deep(CHART_SAMPLES[ct==='doughnut'?'pie':ct]||CHART_SAMPLE);
    if(!d.cats.length) d.cats=d.series.reduce(function(m,se){
      return se.ys.length>m.length?se.ys.map(function(_,i){
        return String(i+1);}):m;},[]);
    return d;
  }
  function chartIsSample(a){
    function sig(d){
      return JSON.stringify([d.cats,(d.series||[]).map(function(se){
        return [se.name,se.ys];})]);}
    if(!a||a.ref||!Array.isArray(a.cats)||!Array.isArray(a.series)) return false;
    var mine=sig(a);
    return ['bar','pie','hist','box','waterfall'].some(function(ct){
      return sig(chartSample(ct))===mine;});
  }
  /* ---- The legend -------------------------------------------------------
     `leg` 0 is no legend and `legpos` is where it stands: top, right,
     left or inside, with bottom -- where it always was -- the answer of a
     chart that does not say. Asked of a chart that would not have one by
     itself (one series; a box plot, whose groups are named under it), any
     place named is a legend wanted. */
  function chartLegendAuto(ct,n){
    return chartPieLike(ct)||ct==='waterfall'||(n>1&&ct!=='box');
  }
  function chartLegendOn(a,n){
    return a.leg!==0&&(!!a.legpos||chartLegendAuto(chartKind(a),n));
  }
  var CHART_LEGPOS=[['','None'],['top','Top'],['right','Right'],
    ['bottom','Bottom'],['left','Left'],['inside','Inside']];
  function chartLegendNow(a,n){
    return chartLegendOn(a,n)?(a.legpos||'bottom'):'';
  }
  function chartLegendSet(a,n,pos){
    delete a.leg;delete a.legpos;
    if(!pos){if(chartLegendAuto(chartKind(a),n)) a.leg=0;return;}
    if(pos!=='bottom'||!chartLegendAuto(chartKind(a),n)) a.legpos=pos;
  }
  /* the increase, the decrease and the total, in the deck's own order:
     PowerPoint's Accents 1 to 3, as its own waterfall wears them */
  var CHART_WF=[['up','Increase'],['down','Decrease'],['tot','Total']];
  function chartWfColors(a,pal){
    pal=pal||chartPalette();
    var o={},own=(a&&a.wfc)||{};
    CHART_WF.forEach(function(k,i){
      o[k[0]]=own[k[0]]?tokVal(String(own[k[0]])):pal[i%pal.length];});
    return o;
  }
  /* what the legend lists: the slices, the three parts of a waterfall, or
     the series. `se` is the series an entry arrives with. */
  function chartLegendItems(a,d,shown,pal,hasY2){
    var ct=chartKind(a);
    if(chartPieLike(ct)){
      var n=0;
      (ct==='pie'?shown.slice(0,1):shown).forEach(function(se){
        n=Math.max(n,se.ys.length);});
      return d.cats.slice(0,n).map(function(c,i){
        return {text:c,color:chartSliceHue(shown[0],i,pal),min:30,at:i};});
    }
    if(ct==='waterfall'){
      var col=chartWfColors(a,pal);
      var got=chartWaterfall(shown[0].ys,shown[0].tot);
      return CHART_WF.filter(function(k){
        return got.some(function(g){return g.kind===k[0];});
      }).map(function(k){return {text:k[1],color:col[k[0]],min:34};});
    }
    return shown.map(function(se){
      return {text:se.name+(hasY2&&se.axis==='y2'?' (right)':''),
        color:se.color,se:se,min:34};});
  }
  /* which types can read a series against a second axis */
  function chartY2Ok(ct){
    return ct==='bar'||ct==='line'||ct==='scatter'||ct==='area';}
  /* where each entry goes, and what is left for the plot. Along the
     bottom in one row is the default; a row too long for the chart goes
     on to the next rather than off the edge. */
  function chartLegendPlan(items,pos,f){
    var out={L:f.L,R:f.R,T:f.T,B:f.B,items:[],panel:null};
    var wide=items.map(function(it){
      return 14+Math.max(it.min,it.text.length*6)+10;});
    function cut(t,px){
      var n=Math.max(2,Math.floor(px/6));
      return t.length>n?t.slice(0,Math.max(1,n-1))+'…':t;}
    if(pos==='left'||pos==='right'||pos==='inside'){
      var most=Math.max.apply(null,wide.concat([40]))-4;
      var lw=Math.min(most,Math.round(f.W*(pos==='inside'?0.45:0.36)));
      var pitch=pos==='inside'?14
        :Math.min(18,Math.max(11,(f.B-f.T)/Math.max(1,items.length)));
      var y0=pos==='inside'?f.T+10
        :(f.T+f.B)/2-pitch*items.length/2+(pitch-10)/2;
      var x=pos==='left'?6:pos==='right'?f.W-lw-4:f.R-lw-8;
      items.forEach(function(it,i){
        out.items.push({x:x,y:y0+i*pitch,text:cut(it.text,lw-14),it:it});});
      if(pos==='left') out.L+=lw+4;
      if(pos==='right') out.R-=lw+2;
      if(pos==='inside') out.panel={x:x-6,y:f.T+4,w:lw+8,
        h:items.length*pitch+8};
      return out;
    }
    var rows=0,lx=f.x0;
    items.forEach(function(it,i){
      if(lx>f.x0&&lx+wide[i]-10>f.W){rows++;lx=f.x0;}
      out.items.push({x:lx,row:rows,text:cut(it.text,f.W-f.x0-16),it:it});
      lx+=wide[i];
    });
    rows++;
    out.items.forEach(function(p){
      p.y=pos==='top'?(f.titled?28:6)+p.row*14
        :f.H-22-(rows-1-p.row)*14;});
    if(pos==='top') out.T+=rows*14+4;
    else out.B-=18+(rows-1)*14;
    return out;
  }
  function chartLegendDraw(plan,host,f){
    if(plan.panel){
      var r=svgEl('rect');
      ['x','y'].forEach(function(k){r.setAttribute(k,plan.panel[k]);});
      r.setAttribute('width',plan.panel.w);
      r.setAttribute('height',plan.panel.h);
      r.setAttribute('rx',3);
      r.setAttribute('fill',f.paper);r.setAttribute('fill-opacity','0.82');
      r.setAttribute('stroke',f.grid);
      host(null).appendChild(f.tag(r,'kp'));
    }
    plan.items.forEach(function(p){
      var g=host(p.it.se),sw=svgEl('rect');
      sw.setAttribute('x',p.x);sw.setAttribute('y',p.y);
      sw.setAttribute('width',10);sw.setAttribute('height',10);
      sw.setAttribute('fill',p.it.color);
      /* a slice's entry goes by its category, a waterfall's by its words */
      var c=p.it.at,of=p.it.se||c!=null?null:{s:p.it.text};
      g.appendChild(f.tag(sw,'k',c,of));
      g.appendChild(f.tag(svgText(p.x+14,p.y+9,p.text,10,f.dim),'kt',c,of));
    });
  }
  /* ---- Axis limits ------------------------------------------------------
     A number typed for an axis's least or most; absent is automatic. An
     end left automatic is worked out again against the one that was set,
     so "from 90" over 95..105 reads 90 to 105 and not 90 to 150. */
  function chartNum(v){
    if(v==null||v===''||typeof v==='boolean') return null;
    var n=Number(v);
    return isFinite(n)?n:null;
  }
  function chartLimit(sc,vals,mn,mx,zero){
    mn=chartNum(mn);mx=chartNum(mx);
    if(sc.log){if(mn!=null&&!(mn>0)) mn=null;if(mx!=null&&!(mx>0)) mx=null;}
    if(mn!=null&&mx!=null&&!(mx>mn)) mn=mx=null;
    if(mn==null&&mx==null) return sc;
    var dlo=Infinity,dhi=-Infinity;
    (vals||[]).forEach(function(v){
      if(v==null||!isFinite(v)||(sc.log&&!(v>0))) return;
      if(v<dlo) dlo=v;if(v>dhi) dhi=v;});
    if(!isFinite(dlo)){dlo=sc.lo;dhi=sc.hi;}
    if(zero&&!sc.log){dlo=Math.min(0,dlo);dhi=Math.max(0,dhi);}
    var lo=mn!=null?mn:dlo,hi=mx!=null?mx:dhi;
    if(sc.log){
      if(mn==null) lo=Math.pow(10,Math.floor(Math.log(dlo)/Math.LN10+1e-9));
      if(mx==null) hi=Math.pow(10,Math.ceil(Math.log(dhi)/Math.LN10-1e-9));
      if(!(hi>lo)){if(mn!=null) hi=lo*10; else lo=hi/10;}
      return {lo:lo,hi:hi,step:0,log:true,lim:1,
        decades:[Math.ceil(Math.log(lo)/Math.LN10-1e-9),
          Math.floor(Math.log(hi)/Math.LN10+1e-9)]};
    }
    if(!(hi>lo)){
      var room=Math.abs(mn!=null?lo:hi)||1;
      if(mn!=null) hi=lo+room; else lo=hi-room;
    }
    var step=chartStep(hi-lo);
    if(mn==null) lo=Math.floor(lo/step+1e-9)*step;
    if(mx==null) hi=Math.ceil(hi/step-1e-9)*step;
    return {lo:lo,hi:hi,step:step,log:false,lim:1};
  }
  /* ---- A histogram's bins ----------------------------------------------
     `w` a bin width, `n` a number of bins, neither for automatic. A width
     starts at a multiple of itself (tens start at 30, not at 37) and a
     number of bins divides the range of the values evenly; automatic
     takes the width Freedman and Diaconis or Sturges gives (numpy's
     'auto'), rounded to one that reads. A bin holds its least value and
     not its most, but for the last, which holds both. */
  function chartBins(lists,opt){
    opt=opt||{};
    var vals=[];
    (lists||[]).forEach(function(ys){
      (ys||[]).forEach(function(v){
        if(v!=null&&isFinite(v)) vals.push(+v);});});
    if(!vals.length) return null;
    var lo=Math.min.apply(null,vals),hi=Math.max.apply(null,vals);
    var w=+opt.w>0?+opt.w:0,n=Math.round(+opt.n)>0?Math.round(+opt.n):0,start=lo;
    var auto=!w&&!n;
    if(auto) w=chartAutoBin(vals,lo,hi);
    if(hi===lo&&!w){
      w=1;n=Math.max(1,n);start=lo-n*w/2;
    } else if(w){
      start=Math.floor(lo/w+1e-9)*w;
      n=Math.max(1,Math.ceil((hi-start)/w-1e-9));
      if(n>200){n=200;w=(hi-start)/n;}
    } else {
      n=Math.min(200,n);w=(hi-lo)/n;
    }
    var edges=[],i;
    for(i=0;i<=n;i++) edges.push(+(start+i*w).toPrecision(12));
    var counts=(lists||[]).map(function(ys){
      var c=[];for(var j=0;j<n;j++) c.push(0);
      (ys||[]).forEach(function(v){
        if(v==null||!isFinite(v)) return;
        var b=Math.floor((+v-start)/w+1e-9);
        c[Math.max(0,Math.min(n-1,b))]++;
      });
      return c;
    });
    return {edges:edges,counts:counts,w:w,n:n,start:start,auto:auto};
  }
  function chartAutoBin(vals,lo,hi){
    var s=vals.slice().sort(function(x,y){return x-y;}),n=s.length;
    if(!(hi>lo)) return 0;
    var fd=2*(chartQuantile(s,0.75)-chartQuantile(s,0.25))/Math.pow(n,1/3);
    var st=(hi-lo)/(Math.ceil(Math.log(n)/Math.LN2)+1);
    var w=fd>0?Math.min(fd,st):st;
    if((hi-lo)/w>60) w=(hi-lo)/60;
    var mag=Math.pow(10,Math.floor(Math.log(w)/Math.LN10)),r=w/mag;
    return (r>=7?10:r>=3.5?5:r>=1.5?2:1)*mag;
  }
  /* the quantile numpy and R give by default: linear between the two
     values either side, the ends included (PowerPoint's "inclusive") */
  function chartQuantile(sorted,p){
    var n=sorted.length;
    if(!n) return NaN;
    var h=(n-1)*p,i=Math.floor(h);
    return sorted[i]+(h-i)*((i+1<n?sorted[i+1]:sorted[i])-sorted[i]);
  }
  /* ---- A box's five numbers ---------------------------------------------
     The whiskers reach the furthest value within one and a half
     interquartile ranges of the box; what is past them is an outlier. */
  function chartBox(ys){
    var s=(ys||[]).filter(function(v){return v!=null&&isFinite(v);})
      .map(Number).sort(function(x,y){return x-y;});
    if(!s.length) return null;
    var q1=chartQuantile(s,0.25),q3=chartQuantile(s,0.75);
    var iqr=q3-q1,f0=q1-1.5*iqr,f1=q3+1.5*iqr;
    var inside=s.filter(function(v){return v>=f0&&v<=f1;});
    return {n:s.length,q1:q1,med:chartQuantile(s,0.5),q3:q3,
      lo:inside[0],hi:inside[inside.length-1],
      mean:s.reduce(function(x,y){return x+y;},0)/s.length,
      out:s.filter(function(v){return v<f0||v>f1;})};
  }
  /* ---- A waterfall's steps ----------------------------------------------
     Each number is a step up or down from where the last one ended; a row
     marked a total stands on zero. A total with no number is the running
     total; one with a number says what the total is, and the steps after
     it go on from there (as PowerPoint's "Set as total" does). */
  function chartWaterfall(ys,tot){
    var run=0;
    return (ys||[]).map(function(v,i){
      if(tot&&tot[i]){
        var t=v==null?+run.toPrecision(12):v;
        run=t;
        return {a:0,b:t,v:t,kind:'tot'};
      }
      var a=run,n=v==null?0:v;
      run=+(run+n).toPrecision(12);
      return {a:a,b:run,v:n,kind:n<0?'down':'up'};
    });
  }
  /* ---- The words under an axis ----
     For the added types (a bar or a line chart keeps its own nine
     letters): as much of each name as its band holds, on two lines when
     it has two words, and every second (third...) name where a band is
     too narrow to read one in. */
  function chartCatWords(cats,band){
    var px=5,longest=0;
    cats.forEach(function(c){longest=Math.max(longest,c.length);});
    var need=Math.min(longest,8)*px+6;
    var every=band>=need?1:Math.max(1,Math.ceil(need/Math.max(1,band)));
    var most=Math.max(3,Math.floor((band*every-4)/px));
    function cut(t){return t.length>most?t.slice(0,most-1)+'…':t;}
    var two=false;
    var lines=cats.map(function(c,i){
      if(i%every) return null;
      if(c.length<=most||every>1||c.indexOf(' ')<0) return [cut(c)];
      /* the break nearest the middle that lets the first line fit */
      var best=-1;
      for(var j=0;j<c.length;j++) if(c.charAt(j)===' '&&j<=most
        &&(best<0||Math.abs(j-c.length/2)<Math.abs(best-c.length/2))) best=j;
      if(best<0) return [cut(c)];
      two=true;
      return [c.slice(0,best),cut(c.slice(best+1))];
    });
    return {lines:lines,two:two,every:every};
  }
  function chartCatDraw(g,words,at,y,dim,tag){
    words.lines.forEach(function(ls,i){
      if(ls) ls.forEach(function(t,j){
        g.appendChild(tag(svgText(at(i),y+j*10,t,9,dim,'middle'),
          'c'+j,i));});
    });
  }
  /* black or white, whichever reads on a slice of this colour */
  function chartOnInk(col){
    var c=rgbOf(col);
    if(!c) return '#fff';
    return (0.299*c[0]+0.587*c[1]+0.114*c[2])>150?'#0b141d':'#fff';
  }
  function chartRect(x0,y0,x1,y1,col){
    var r=svgEl('rect');
    r.setAttribute('x',Math.min(x0,x1));r.setAttribute('y',Math.min(y0,y1));
    r.setAttribute('width',Math.max(0.5,Math.abs(x1-x0)));
    r.setAttribute('height',Math.max(0.5,Math.abs(y1-y0)));
    r.setAttribute('fill',col);
    return r;
  }
  function chartPath(d,col,w){
    var p=svgEl('path');
    p.setAttribute('d',d);p.setAttribute('fill','none');
    p.setAttribute('stroke',col);p.setAttribute('stroke-width',w||1);
    return p;
  }
  /* ---- The types that share the upright axis ----
     chartSvg draws the frame (the value axis, its titles, the legend) and
     asks this what a waterfall, a histogram or a box plot puts in it:
     `vals` the axis has to reach, whether zero is on it (a bar's length
     is its value), the words along the bottom, and the marks. Returns
     null for the types chartSvg draws itself. */
  function chartExtra(a,d,shown,pal){
    var ct=chartKind(a);
    if(ct==='waterfall') return chartExtraFall(a,d,shown,pal);
    if(ct==='hist') return chartExtraHist(a,d,shown);
    if(ct==='box') return chartExtraBox(a,d,shown);
    return null;
  }
  function chartExtraFall(a,d,shown,pal){
    var st=chartWaterfall(shown[0].ys,shown[0].tot),vals=[0];
    st.forEach(function(s){vals.push(s.a);vals.push(s.b);});
    var col=chartWfColors(a,pal);
    return {vals:vals,zero:true,cats:d.cats.slice(0,st.length),
      draw:function(f){
        var g=f.seriesG(shown[0].name),gw=(f.R-f.L)/st.length,bw=gw*0.68;
        st.forEach(function(s,i){
          var x=f.L+i*gw+(gw-bw)/2,ya=f.Y(s.a),yb=f.Y(s.b);
          /* from this bar's end to the next one's start */
          if(i<st.length-1&&f.inY(s.b))
            g.appendChild(f.tag(chartPath('M'+(x+bw)+' '+yb+'H'+(x+gw),
              f.dim,0.8),'j',i));
          if(f.cl(ya)===f.cl(yb)&&ya!==yb) return;
          g.appendChild(f.tag(chartRect(x,f.cl(ya),x+bw,f.cl(yb),
            col[s.kind]),'v',i,{z:f.cl(ya)}));
          if(!d.labels) return;
          var under=s.kind==='down'||(s.kind==='tot'&&s.b<0);
          var ly=under?f.cl(Math.max(ya,yb))+11:f.cl(Math.min(ya,yb))-4;
          if(ly>f.B-2) ly=f.cl(Math.min(ya,yb))-4;
          g.appendChild(f.tag(svgText(x+bw/2,ly,
            String(Math.round(s.v*100)/100),9,f.ink,'middle'),'n',i));
        });
      }};
  }
  function chartExtraHist(a,d,shown){
    var bins=chartBins(shown.map(function(se){return se.ys;}),
      {w:d.binw,n:d.bins});
    if(!bins) return {vals:[0],zero:true,cats:[],none:true};
    var vals=[0];
    bins.counts.forEach(function(c){vals=vals.concat(c);});
    return {vals:vals,zero:true,bins:bins,
      draw:function(f){
        var x0=bins.edges[0],x1=bins.edges[bins.n],ns=shown.length;
        function X(v){return f.L+(v-x0)/(x1-x0)*(f.R-f.L);}
        shown.forEach(function(se,si){
          var g=f.seriesG(se.name);
          bins.counts[si].forEach(function(c,i){
            if(!c) return;
            var l=X(bins.edges[i]),w=(X(bins.edges[i+1])-l)/ns;
            var ya=f.cl(f.Y(0)),yb=f.cl(f.Y(c));
            if(ya===yb) return;
            var gap=Math.min(1,w*0.1);
            /* a bin goes by its number: it is at no category */
            g.appendChild(f.tag(chartRect(l+si*w+gap/2,ya,
              l+(si+1)*w-gap/2,yb,se.color),'h',null,{v:i,z:ya}));
            if(d.labels) g.appendChild(f.tag(svgText(l+(si+0.5)*w,yb-4,
              String(c),9,f.ink,'middle'),'n',null,{v:i}));
          });
        });
        /* the values along the bottom, at the axis's own steps; the bins
           need not end on one */
        var step=chartStep(x1-x0);
        if((x1-x0)/step<5) step=chartStep((x1-x0)/2);
        var v=Math.ceil(x0/step-1e-9)*step;
        for(;v<=x1+step*1e-6;v+=step)
          f.gSkel.appendChild(f.tag(svgText(X(v),f.B+13,chartFmt(v,step),9,
            f.dim,'middle'),'x',null,{v:+v.toPrecision(12)}));
      }};
  }
  function chartExtraBox(a,d,shown){
    var st=shown.map(function(se){return chartBox(se.ys);}),vals=[];
    st.forEach(function(b){
      if(b) vals=vals.concat([b.lo,b.hi,b.q1,b.q3],b.out);});
    return {vals:vals,zero:false,none:!vals.length,
      cats:shown.map(function(se){return se.name;}),
      draw:function(f){
        var gw=(f.R-f.L)/shown.length,bw=Math.min(gw*0.5,90);
        shown.forEach(function(se,i){
          var b=st[i]; if(!b) return;
          var g=f.seriesG(se.name),p=f.plotG(se.name);
          var x=f.L+(i+0.5)*gw,y1=f.Y(b.q1),y3=f.Y(b.q3),cap=bw*0.28;
          p.appendChild(f.tag(chartPath('M'+x+' '+y3+'V'+f.Y(b.hi)
            +'M'+(x-cap)+' '+f.Y(b.hi)+'h'+(cap*2)+'M'+x+' '+y1
            +'V'+f.Y(b.lo)+'M'+(x-cap)+' '+f.Y(b.lo)+'h'+(cap*2),
            se.color,1.4),'w'));
          var r=chartRect(x-bw/2,y3,x+bw/2,y1,se.color);
          r.setAttribute('fill-opacity','0.38');
          r.setAttribute('stroke',se.color);
          r.setAttribute('stroke-width',1.4);
          p.appendChild(f.tag(r,'q'));
          p.appendChild(f.tag(chartPath('M'+(x-bw/2)+' '+f.Y(b.med)+'h'+bw,
            f.ink,2),'m'));
          b.out.forEach(function(v){
            if(!f.inY(v)) return;
            var c=svgEl('circle');
            c.setAttribute('cx',x);c.setAttribute('cy',f.Y(v));
            c.setAttribute('r',2.6);c.setAttribute('fill','none');
            c.setAttribute('stroke',se.color);
            c.setAttribute('stroke-width',1.3);
            g.appendChild(f.tag(c,'o'));
          });
          if(a.mean&&f.inY(b.mean)){
            var my=f.Y(b.mean);
            g.appendChild(f.tag(chartPath('M'+(x-4)+' '+(my-4)
              +'l8 8m0 -8l-8 8',f.ink,1.2),'u'));
          }
          /* the median, beside the box it is in */
          if(d.labels&&f.inY(b.med))
            g.appendChild(f.tag(svgText(x+bw/2+4,f.Y(b.med)+3,
              chartFmt(b.med),9,f.ink,'start'),'n'));
        });
      }};
  }
  /* ---- Bars across the page ----
     The categories down the left, the values along the bottom. Grouped or
     stacked as the upright bars are, with their error bars, labels and
     log axis. `xlab` still names the categories and `ylab` the values, so
     a chart turned on its side keeps its titles. */
  function chartDrawHbar(f){
    var a=f.a,d=f.d,shown=f.shown,n=d.cats.length,g=f.gSkel;
    var longest=0;
    d.cats.forEach(function(c){longest=Math.max(longest,c.length);});
    var catW=Math.min((f.R-f.L)*0.42,Math.max(16,longest*5.1));
    var L=f.L-46+catW+12,T=f.T,B=f.B,R=f.R;
    var stacked=!!d.stack,pct=d.stack==='pct';
    var segs=stacked?chartStackTops(shown,n,pct):null,vals=[];
    shown.forEach(function(se,si){
      se.ys.forEach(function(v,i){
        var top=stacked?segs[si][i].y1:v;
        if(pct) top=Math.round(top*1e9)/1e9;   /* a hair over 100 */
        vals.push(top);
        if(stacked) vals.push(segs[si][i].y0);
        if(se.err&&se.err[i]!=null&&!pct){
          vals.push(top-se.err[i]);vals.push(top+se.err[i]);}
      });
    });
    var sc=chartLimit(chartScale(vals,{log:d.ylog,zero:!d.ylog}),vals,
      d.ymin,d.ymax,true);
    var ticks=chartTicks(sc),words=ticks.map(function(t){
      return chartFmt(t,sc.step);});
    /* room at the right for half of the last number */
    R-=Math.max(0,(words.length?words[words.length-1].length:0)*2.6-9);
    function V(v){
      var p=chartPos(sc,v);
      return isFinite(p)?L+p*(R-L):NaN;}
    function cl(x){return Math.max(L,Math.min(R,x));}
    var widest=words.reduce(function(m,t){return Math.max(m,t.length);},0)*5+6;
    var every=ticks.length>1?Math.max(1,Math.ceil(
      widest/Math.max(1,Math.abs(V(ticks[1])-V(ticks[0]))))):1;
    ticks.forEach(function(t,i){
      var ln=svgEl('line');
      ln.setAttribute('x1',V(t));ln.setAttribute('x2',V(t));
      ln.setAttribute('y1',T);ln.setAttribute('y2',B);
      ln.setAttribute('stroke',t===0?f.axis:f.grid);
      g.appendChild(f.tag(ln,'g',null,{v:t}));
      if(i%every===0) g.appendChild(f.tag(svgText(V(t),B+13,words[i],9,
        f.dim,'middle'),'y',null,{v:t}));
    });
    if(d.ylab) g.appendChild(f.tag(svgText((L+R)/2,B+27,d.ylab,10,f.dim,
      'middle'),'ly'));
    if(d.xlab){
      var t2=svgText(0,0,d.xlab,10,f.dim,'middle');
      t2.setAttribute('transform','translate('+(f.L-46-5)+','+((T+B)/2)
        +') rotate(-90)');
      g.appendChild(f.tag(t2,'lx'));
    }
    var gh=(B-T)/n,skip=Math.max(1,Math.ceil(11/gh));
    function top(i){return T+(d.rev?n-1-i:i)*gh;}
    d.cats.forEach(function(c,i){
      if(i%skip) return;
      var most=Math.max(3,Math.floor(catW/5));
      g.appendChild(f.tag(svgText(L-6,top(i)+gh/2+3,
        c.length>most?c.slice(0,most-1)+'…':c,9,f.dim,'end'),'c0',i));
    });
    var zero=isFinite(V(0))?cl(V(0)):L;
    function label(host,x,y,t,anchor,ink,i){
      host.appendChild(f.tag(svgText(x,y,t,9,ink||f.ink,anchor),'n',i));}
    /* over every bar, or the next segment of a stack hides half of it */
    var overs={};
    function over(name){
      if(!overs[name]){
        overs[name]=svgEl('g');
        overs[name].setAttribute('data-series',name);
      }
      return overs[name];
    }
    function err(name,v,e,y,i){
      var x1=cl(V(v-e)),x2=cl(V(v+e));
      if(!isFinite(x1)||!isFinite(x2)) return;
      var p=chartPath('M'+x1+' '+y+'H'+x2+'M'+x1+' '+(y-3)+'v6M'+x2+' '
        +(y-3)+'v6',f.ink,1);
      p.setAttribute('opacity','0.8');
      over(name).appendChild(f.tag(p,'e',i));
    }
    var ns=stacked?1:(shown.length||1),bh=gh*0.72/ns;
    shown.forEach(function(se,si){
      var host=f.seriesG(se.name);
      se.ys.forEach(function(v,i){
        /* running upwards, so do the series of a category (as
           PowerPoint's do) */
        var y=top(i)+gh*0.14+(stacked?0:(d.rev?ns-1-si:si)*bh);
        var mid=y+bh/2;
        var v0=stacked?segs[si][i].y0:0,v1=stacked?segs[si][i].y1:v;
        var x0=stacked?cl(V(v0)):zero,x1=V(v1);
        if(!isFinite(x1)) return;            /* a log axis cannot place it */
        x1=cl(x1);
        if(x0!==x1||v1===v0)
          host.appendChild(f.tag(chartRect(x0,y,x1,y+Math.max(1,bh-1),
            chartHueAt(se,i)),'v',i,{z:x0,side:1}));
        var e=se.err&&se.err[i]>0&&!pct?se.err[i]:0;
        if(d.labels&&(!stacked||segs[si][i].v)&&(x0!==x1||!v)){
          var t=pct?String(Math.round(segs[si][i].v)):chartFmt(v);
          /* on its segment, where the segment holds it */
          if(stacked){
            if(Math.abs(x1-x0)>t.length*5+3) label(host,(x0+x1)/2,mid+3,t,
              'middle',chartOnInk(chartHueAt(se,i)),i);
          } else {
            /* past the error bar, when there is one */
            var xe=e?cl(V(v<0?v-e:v+e)):x1;
            if(!isFinite(xe)) xe=x1;
            /* ...or on the bar, where past it is off the chart */
            if(v>=0&&xe+4+t.length*5>f.W&&x1-x0>t.length*5+8)
              label(host,x1-4,mid+3,t,'end',chartOnInk(chartHueAt(se,i)),i);
            else label(host,v<0?xe-4:xe+4,mid+3,t,v<0?'end':'start','',i);
          }
        }
        if(e) err(se.name,v1,e,mid,i);
      });
    });
    Object.keys(overs).forEach(function(k){f.svg.appendChild(overs[k]);});
  }
  /* ---- A doughnut --------------------------------------------------------
     A ring for each series shown, the first innermost, as PowerPoint's
     own; `hole` is how much of the whole is hole, in per cent. */
  function chartDrawDoughnut(f){
    var d=f.d,n=f.shown.length;
    var r=Math.max(4,Math.min(f.R-f.L,f.B-f.T)/2),hole=r*d.hole/100;
    var cx=f.cx,cy=(f.T+f.B)/2,ring=(r-hole)/n;
    f.shown.forEach(function(se,si){
      var r0=hole+si*ring,r1=r0+ring-(si<n-1?1.5:0);
      var ys=se.ys.map(function(v){return Math.max(0,v);});
      var tot=ys.reduce(function(x,y){return x+y;},0);
      if(!(tot>0)) return;
      var a0=-Math.PI/2;
      ys.forEach(function(v,i){
        if(!(v>0)) return;
        /* a whole ring is an arc back to where it began, which draws
           nothing: stop a hair short */
        var a1=a0+Math.min(v/tot,0.99999)*2*Math.PI;
        function at(rr,t){return (cx+rr*Math.cos(t))+' '+(cy+rr*Math.sin(t));}
        var big=(a1-a0)>Math.PI?1:0,p=svgEl('path');
        p.setAttribute('d','M'+at(r1,a0)+' A'+r1+' '+r1+' 0 '+big+' 1 '
          +at(r1,a1)+' L'+at(r0,a1)+' A'+r0+' '+r0+' 0 '+big+' 0 '
          +at(r0,a0)+' Z');
        var col=chartSliceHue(se,i,f.pal);
        p.setAttribute('fill',col);
        f.svg.appendChild(f.tag(p,'v',i,{s:se.name,
          arc:[cx,cy,r0,r1,a0,a1].join(' ')}));
        if(d.labels&&(a1-a0)*(r0+r1)/2>24&&r1-r0>11){
          var am=(a0+a1)/2,lr=(r0+r1)/2;
          f.svg.appendChild(f.tag(svgText(cx+lr*Math.cos(am),
            cy+lr*Math.sin(am)+4,Math.round(v/tot*100)+'%',10,
            chartOnInk(col),'middle'),'n',i,{s:se.name}));
        }
        a0=a1;
      });
    });
  }
  /* ---- The controls of a type ----
     A histogram's bins, for the Chart pane and the numbers pop-up alike:
     automatic, so many of them, or so wide. `wrote` is called when one
     changes. */
  function chartBinsRow(a,wrote){
    var r=document.createElement('div');r.className='np-row cp-row cp-bins';
    function now(){
      return chartNum(a.binw)>0?'w':chartNum(a.bins)>0?'n':'';}
    var inp=document.createElement('input');
    inp.type='number';inp.min='0';inp.step='any';
    inp.className='np-goal cp-num';
    var btns=[['','Automatic','As many bins as the values need'],
      ['n','Number of bins','The range of the values in this many bins'],
      ['w','Bin width','Each bin this wide, from a multiple of it']]
      .map(function(o){
        var b=document.createElement('button');
        b.type='button';b.className='dbtn cp-btn';b.textContent=o[1];
        b.title=o[2];b.dataset.bins=o[0];
        b.addEventListener('click',function(e){
          e.stopPropagation();
          var plan=chartBins(chartParse(a).series.map(function(se){
            return se.ys;}),{w:a.binw,n:a.bins});
          delete a.bins;delete a.binw;
          /* what is drawn now is the number to start from */
          if(o[0]==='n') a.bins=plan?plan.n:10;
          if(o[0]==='w') a.binw=plan?+plan.w.toPrecision(3):1;
          show();wrote();
          if(o[0]) inp.focus();
        });
        r.appendChild(b);
        return b;
      });
    r.appendChild(inp);
    function show(){
      var k=now();
      btns.forEach(function(b){
        var on=b.dataset.bins===k;
        b.classList.toggle('on',on);
        b.setAttribute('aria-pressed',on.toString());});
      inp.hidden=!k;
      inp.value=k==='w'?a.binw:k==='n'?a.bins:'';
      inp.setAttribute('aria-label',k==='w'?'Bin width':'Number of bins');
      inp.title=k==='w'?'How wide each bin is':'How many bins';
    }
    inp.addEventListener('keydown',function(e){
      e.stopPropagation();if(e.key==='Enter') inp.blur();});
    inp.addEventListener('change',function(){
      var v=chartNum(inp.value);
      if(v>0){
        if(now()==='w') a.binw=v;
        else a.bins=Math.max(1,Math.min(200,Math.round(v)));
        wrote();
      }
      show();
    });
    show();
    return r;
  }
  /* a waterfall's three colours: the deck's, or the author's own */
  function chartWfWells(body,lab,row,btn,a){
    lab('Colours');
    var r=row(),now=chartWfColors(a);
    CHART_WF.forEach(function(k){
      var l=document.createElement('label');l.className='cp-lim';
      var ci=document.createElement('input');ci.type='color';
      ci.className='cp-col';ci.title=k[1]+', its colour';
      ci.value=/^#[0-9a-f]{6}$/i.test(now[k[0]])?now[k[0]]:'#4fb3d9';
      var draw=function(){
        chsWrite(a);
        var l2=stage.querySelector('.annot-layer'),s2=pres.slides[cur];
        if(l2&&s2) renderAnnots(l2,s2);
      };
      function put(){
        var o={},was=a.wfc||{};
        Object.keys(was).forEach(function(x){o[x]=was[x];});
        o[k[0]]=ci.value;a.wfc=o;
      }
      wellHold(ci,a,['wfc'],draw);
      ci.addEventListener('input',function(){put();draw();});
      ci.addEventListener('change',function(){
        chartPaneWrite(function(){put();});});
      l.appendChild(ci);l.appendChild(document.createTextNode(k[1]));
      r.appendChild(l);
    });
    btn(r,'Theme colours',!a.wfc,function(){
      chartPaneWrite(function(a2){delete a2.wfc;},'wfc');},
      'The colours this presentation gives its charts','wfc');
  }
  /* ---- What a type takes to PowerPoint ----
     The arithmetic the slide was drawn from, so the .pptx does not do it
     again another way: a histogram's bins (and the counts the fallback
     chart is made of), a box plot's five numbers, a waterfall's
     colours. */
  function chartPptx(a,d,shown){
    var ct=chartKind(a),o={};
    if(ct==='hist'){
      var p=chartBins(shown.map(function(se){return se.ys;}),
        {w:d.binw,n:d.bins});
      if(!p) return o;
      o.edges=p.edges;o.counts=p.counts;
      if(d.bins&&!d.binw&&p.w>0&&p.start===p.edges[0]
        &&!shown.every(function(se){
          return se.ys.every(function(v){
            return v==null||v===p.start;});})) o.bins=p.n;
      else {
        o.binw=p.w;
        /* the first bin starts below the least value: PowerPoint's starts
           at it, so the first one is named by its edge instead */
        var lo=Infinity;
        shown.forEach(function(se){se.ys.forEach(function(v){
          if(v!=null&&v<lo) lo=v;});});
        if(p.start<lo-p.w*1e-9) o.binunder=p.edges[1];
      }
    }
    if(ct==='box') o.boxes=shown.map(function(se){return chartBox(se.ys);});
    if(ct==='waterfall'){
      var c=chartWfColors(a);
      o.wfc=CHART_WF.map(function(k){return c[k[0]];});
    }
    return o;
  }
  /* A chart as pptx.js takes it, wherever it goes: a slide of a .pptx, a
     page of a logbook's Word file. `look` is the page's (slideLook). */
  function chartSpecItem(a,look,note){
    /* the numbers travel, so PowerPoint gets a real chart it can restyle
       and recolour. chartParse resolves palette colours so a re-export
       stays consistent. */
    var cd=chartParse(a);
    /* the switches travel as real chart XML; a confidence band has no
       PowerPoint twin and is counted instead */
    /* the type as it is drawn, and only what that type draws: a switch
       left from another type stays in the deck, not here */
    var ckd=chartKind(a),cy2=chartY2Ok(ckd);
    var cshown=cd.series.filter(function(se){return !se.hide;});
    if(cy2&&ckd!=='area') cd.series.forEach(function(se){
      if(se.band&&!se.hide) note.bands=(note.bands|0)+1;});
    return {t:'chart',
      ct:a.ct?ckd:'bar',cats:cd.cats,
      series:cd.series.map(function(se){
        var o={name:se.name,ys:se.ys,color:se.color};
        if(se.pts) o.pts=se.pts;
        if(se.axis&&cy2) o.axis=se.axis;
        if(se.trend&&cy2&&!(ckd==='area'&&cd.stack)) o.trend='linear';
        if(se.ct&&ckd==='bar') o.ct=se.ct;
        if(se.hide) o.hide=1;
        /* a share of a whole has no error bar on the slide */
        if(se.err&&(cy2||ckd==='hbar')&&!(cd.stack==='pct'
          &&ckd!=='line'&&ckd!=='scatter')) o.err=se.err;
        if(se.tot) o.tot=se.tot;
        /* on a filled segment, the ink that reads on it */
        if(cd.labels&&cd.stack&&(ckd==='hbar'||ckd==='area'))
          o.lblInk=chartOnInk(se.color);
        return o;}),
      numeric:cd.numeric,title:a.title||'',
      leg:chartLegendOn(a,cshown.length),
      legpos:chartLegendNow(a,cshown.length),
      ymin:cd.ymin,ymax:cd.ymax,y2min:cd.y2min,y2max:cd.y2max,
      xmin:cd.xmin,xmax:cd.xmax,xlog:cd.xlog,
      rev:cd.rev,hole:cd.hole,mean:cd.mean,
      more:chartPptx(a,cd,cshown),
      /* the chart's words, rules and face, as the slide's */
      ink:look.chartInk,grid:look.axis,font:fontPpt(look.font),
      rule:look.grid,pal:chartPalette(),
      lblInk:ckd==='doughnut'?chartOnInk(chartPalette()[0])
        :ckd==='pie'?'#ffffff':'',
      stack:cd.stack,ylog:cd.ylog,labels:cd.labels,
      xlab:cd.xlab,ylab:cd.ylab,y2lab:cd.y2lab,
      alt:a.alt,dec:a.dec};
  }
  /* ...and back: what the newer types and the axes say in a file read,
     as the deck says it. An answer that is the deck's own anyway (the bins
     it would pick, the colours it would give) is left out, so the chart
     goes on following them. */
  function chartFromPptx(a,it){
    /* bars, points and slices with a colour of their own (`cols`) */
    var pal=chartPieLike(a.ct)?chartPalette():null;
    (it.series||[]).forEach(function(se,si){
      var pts=se&&se.pts,to=a.series[si],cols={};
      if(!pts||!to) return;
      delete to.pts;
      pts.forEach(function(c,i){
        c=String(c||'').toLowerCase();
        var k=a.cats[i]==null?String(i+1):String(a.cats[i]);
        if(c&&!(pal&&[pal,CHART_PALETTE].some(function(p){
          return String(p[i%p.length]).toLowerCase()===c;}))) cols[k]=c;});
      if(Object.keys(cols).length) to.cols=cols;
    });
    ['ymin','ymax','y2min','y2max','xmin','xmax'].forEach(function(k){
      if(chartNum(it[k])!=null) a[k]=chartNum(it[k]);});
    ['xlog','rev','mean'].forEach(function(k){if(it[k]) a[k]=1;});
    if(it.hole) a.hole=Math.max(10,Math.min(90,Math.round(+it.hole)));
    if(it.wfc){
      var wfc={};
      CHART_WF.forEach(function(k,i){
        var c=String(it.wfc[k[0]]||'').toLowerCase();
        if(c&&c!==CHART_PALETTE[i]) wfc[k[0]]=c;});
      if(Object.keys(wfc).length) a.wfc=wfc;
    }
    if(a.ct==='hist'){
      var auto=chartBins(a.series.map(function(se){return se.ys;}),{});
      if(it.binw>0&&!(auto&&Math.abs(auto.w-it.binw)<auto.w*1e-9))
        a.binw=+it.binw;
      else if(it.bins>0&&!(it.binw>0)) a.bins=Math.round(+it.bins);
    }
    if(it.leg!==false&&it.legpos)
      chartLegendSet(a,a.series.length,it.legpos);
  }
  /* what the numbers pop-up says about the grid, per type */
  function chartGridNote(ct){
    if(ct==='hist') return 'One column per series, its name at the top. Blank '
      +'cells are skipped.';
    if(ct==='box') return 'One column per group, its name at the top. Blank cells '
      +'are skipped.';
    if(ct==='waterfall') return 'One row per step: up if above zero, down if '
      +'below. Tick Total '
      +'for a total bar; left blank, it adds up the steps above.';
    return '';
  }
