/* 05-figures-and-ribbon.js: figures agreeing with each other, standardised text, and the ribbon.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Do the figures agree with each other ----
     The figure counterpart of standardise(); it renders into the same
     pane. It checks only what metadata allows:

       A raster figure carries no font name, point size or margin, so
       nothing can be read from it.

       An SVG figure carries font-family and font-size on its text nodes,
       so differing fonts across figures can be reported.

       Every figure has a size on the page. Figures shown at very
       different scales (45% and 22%) have type at different sizes
       whatever the notebook did.

     Checks run in this order: scale (fixable here), content zoom, then
     fonts for the SVG figures. The font finding has no fix button because
     the fix belongs in the notebook. */
  function figBoxes(){
    var out=[];
    (pres.slides||[]).forEach(function(sl,si){
      (sl.annots||[]).forEach(function(a,ai){
        if(!isFigure(a)||a.hide) return;
        out.push({si:si,ai:ai,a:a});
      });
    });
    return out;
  }
  /* the font faces and sizes an SVG figure actually uses. Read off the
     attributes, not computed style: these nodes are detached clones and
     a detached node has no computed font. */
  function figFonts(a){
    var body=null;
    try{
      var el=cardEl(a.ref);
      /* use the same body the frame renders. figLint picks which frames
         are figures from the kept copy (cellFacets), so their typefaces
         must also come from that copy, not from the notebook. */
      var keptB=refIsLive(a.ref)?null:embBody(a.ref);
      body=keptB||(el?el.querySelector('.cardbody'):embBody(a.ref));
    }catch(e){body=null;}
    if(!body) return null;
    var svg=body.querySelector&&body.querySelector('svg');
    if(!svg) return null;
    var fams={},sizes={},n=0;
    var texts=svg.querySelectorAll('text,tspan');
    for(var i=0;i<texts.length&&i<400;i++){
      var t=texts[i];
      var fam=t.getAttribute('font-family')
        ||(t.style&&t.style.fontFamily)||'';
      var sz=t.getAttribute('font-size')
        ||(t.style&&t.style.fontSize)||'';
      if(fam){fams[String(fam).split(',')[0].replace(/['"]/g,'').trim()]=1;}
      if(sz){sizes[String(sz).trim()]=1;}
      if(fam||sz) n++;
    }
    if(!n) return null;
    return {fams:Object.keys(fams),sizes:Object.keys(sizes)};
  }
  function figMedian(v){
    var a=v.slice().sort(function(p,q){return p-q;});
    return a[Math.floor(a.length/2)];
  }
  /* how far from the median a figure has to sit before it reads as a
     different size rather than a deliberate one. A quarter: two figures
     within 25% of each other look like a pair, and 40% apart looks like
     nobody checked. */
  var FIG_SCALE_TOL=0.25;
  function figLint(){
    var out=[],boxes=figBoxes();
    if(boxes.length<2) return out;

    /* ---- 1. shown at very different sizes ---- */
    var widths=boxes.map(function(p){return p.a.w||0;})
      .filter(function(w){return w>0;});
    if(widths.length>=2){
      var med=figMedian(widths);
      var odd=boxes.filter(function(p){
        var w=p.a.w||0;
        return w>0&&Math.abs(w-med)/med>FIG_SCALE_TOL;});
      if(odd.length&&odd.length<boxes.length){
        out.push({kind:'figscale',sev:'warn',
          head:odd.length+' figure'+(odd.length===1?' is':'s are')
            +' shown at a different size',
          why:'Most of this presentation\u2019s figures are about '
            +med.toFixed(0)+'% of the page wide; '
            +(odd.length===1?'this one is':'these are')+' '
            +odd.map(function(p){
              return (p.a.w||0).toFixed(0)+'%';}).join(', ')
            +'. Their labels come out a different size.',
          list:odd,
          act:'Make '+(odd.length===1?'it':'them')+' '
            +med.toFixed(0)+'% too',
          fix:(function(o,m){return function(){
            o.forEach(function(p){
              var w0=p.a.w||0;
              if(!(w0>0)) return;
              var k=m/w0;
              p.a.w=m;
              if(p.a.h) p.a.h=p.a.h*k;
            });
            return o.length;
          };})(odd,med)});
      }
    }

    /* ---- 2. content zoom set on some frames and not others ---- */
    var zs={};
    boxes.forEach(function(p){
      if(p.a.k!=='cell') return;
      var z=(p.a.ts||1);
      (zs[z]=zs[z]||[]).push(p);});
    var zk=Object.keys(zs);
    if(zk.length>1){
      zk.sort(function(x,y){return zs[y].length-zs[x].length;});
      var most=zk[0],rest=[];
      zk.slice(1).forEach(function(k){
        rest=rest.concat(zs[k]);});
      out.push({kind:'figzoom',sev:'warn',
        head:rest.length+' frame'+(rest.length===1?'':'s')
          +' zoom their contents differently',
        why:'Most are at '+(+most*100).toFixed(0)+'%.',
        list:rest,
        act:'Put '+(rest.length===1?'it':'them')+' at '
          +(+most*100).toFixed(0)+'%',
        fix:(function(r,z){return function(){
          r.forEach(function(p){
            if(+z===1) delete p.a.ts; else p.a.ts=+z;});
          return r.length;
        };})(rest,most)});
    }

    /* ---- 3. the SVG figures that can answer about their type ---- */
    var fams={},sizeSets={},read=0;
    boxes.forEach(function(p){
      var f=figFonts(p.a);
      if(!f) return;
      read++;
      f.fams.forEach(function(nm){(fams[nm]=fams[nm]||[]).push(p);});
      /* the figure's whole set of sizes, as one key: the question is
         whether two figures agree, not which sizes exist */
      var key=f.sizes.slice().sort().join('|');
      if(key) (sizeSets[key]=sizeSets[key]||[]).push(p);
    });
    var fk=Object.keys(fams);
    /* compare font sizes per figure, not per value, because one figure
       legitimately uses several sizes (a title, then ticks). Two figures
       whose type has nothing in common read as careless. */
    var szk=Object.keys(sizeSets);
    if(read>=2&&szk.length>1){
      szk.sort(function(x,y){
        return sizeSets[y].length-sizeSets[x].length;});
      var odds=[];
      szk.slice(1).forEach(function(k){
        odds=odds.concat(sizeSets[k]);});
      out.push({kind:'figsize',sev:'info',
        head:odds.length+' figure'+(odds.length===1?' uses':'s use')
          +' different type sizes from the rest',
        why:'Most are set at '+szk[0].replace(/\|/g,', ')+'. Set one font '
          +'size for every figure in the notebook (matplotlib: rcParams).',
        list:odds,
        act:null});
    }
    if(read>=2&&fk.length>1){
      fk.sort(function(x,y){return fams[y].length-fams[x].length;});
      out.push({kind:'figfont',sev:'info',
        head:'Your figures are set in '+fk.length+' different typefaces',
        why:fk.map(function(nm){
          return nm+' ('+fams[nm].length+')';}).join(', ')
          +'. Read from the '+read+' SVG figure'+(read===1?'':'s')
          +'; PNGs carry no font. Use one typeface for every figure in the '
          +'notebook (matplotlib: rcParams).',
        list:fams[fk[fk.length-1]],
        act:null});
    }
    /* ---- 4. trimmed on some figures and not others ---- */
    /* trim insets need no metadata: a.crop's t/r/b/l are held by the deck.
       Two figures side by side, one trimmed to its axes and one not, have
       different margins even though a PNG's own margins cannot be read. */
    var trimmed=boxes.filter(function(p){
      var c=p.a.crop;
      return !!(c&&(c.t||c.r||c.b||c.l));});
    if(trimmed.length&&trimmed.length<boxes.length){
      var few=(trimmed.length*2<=boxes.length);
      var odd2=few?trimmed:boxes.filter(function(p){
        return trimmed.indexOf(p)<0;});
      out.push({kind:'figtrim',sev:'info',
        head:odd2.length+' figure'+(odd2.length===1?' is':'s are')
          +(few?' trimmed and the rest are not'
               :' untrimmed and the rest are'),
        why:'Trimmed differently from the rest.',
        list:odd2,
        act:few?null:'Clear the trims',
        fix:few?null:(function(o){return function(){
          o.forEach(function(p){delete p.a.crop;});
          return o.length;
        };})(odd2)});
    }
    return out;
  }
  function figRow(f){
    var box=document.createElement('div');
    box.className='std-find std-'+f.sev;
    var h=document.createElement('div');
    h.className='std-h';h.textContent=f.head;box.appendChild(h);
    var w=document.createElement('div');
    w.className='std-why';w.textContent=f.why;box.appendChild(w);
    var who=document.createElement('div');who.className='std-who';
    (f.list||[]).slice(0,12).forEach(function(p){
      var c=document.createElement('button');
      c.className='std-chip';
      c.textContent=slideNo(p.si)+', '+annotLabel(p.a);
      c.title='Go to it';
      c.addEventListener('click',function(){
        go(p.si);
        var l=stage.querySelector('.annot-layer');
        if(l&&typeof p.ai==='number') selectAnnot(l,p.ai);
      });
      who.appendChild(c);
    });
    box.appendChild(who);
    if(f.act&&f.fix){
      var act=document.createElement('button');
      act.className='dbtn std-do';
      act.textContent=f.act;
      act.addEventListener('click',function(){
        var n=f.fix()||0;
        markDirty();refresh();
        toast(n+' figure'+(n===1?'':'s')+' matched \u2014 Ctrl+Z '
          +'undoes it');
        renderStdPane();
      });
      box.appendChild(act);
    }
    return box;
  }
  /* ---- Standardise text ----
     Asks whether the deck agrees with itself, where preflight() asks
     whether this page is safe to print. It must work on a deck with no
     styles, or it would find nothing to disagree and report all fine.

     Two passes. Boxes that wear a style are measured against it. Boxes
     with no style are bucketed by how they look, and each bucket is
     offered a name. Once a band is named, restyleAll, "apply this look to
     all headings" and the Apply dialog's bucketing work on it. */

  /* Tolerances, each anchored to a step the editor can take.
       Size 1.03: below it nothing is visible; well inside the A+/A-
     stepper's 1.12.
       BAND 1.06: half a stepper press; closer sizes were meant as one.
       LUM 0.05: about the gap between the Caption and subtitle greys.
       CHAN 0.10: a hue change at the same tone is invisible to LUM.
       POS 1.0 / W 2.0: 1% of a 16:9 page is under half a character at
     body size. */
  var STD_SIZE_TOL=1.03, STD_BAND_TOL=1.06;
  var STD_LUM_TOL=0.05,  STD_CHAN_TOL=0.10;
  var STD_POS_TOL=1.0,   STD_W_TOL=2.0;
  /* an absent a.color is not "unknown", it is the page ink — resolve it
     before comparing or a deck where half the boxes say #ffffff and half
     say nothing reports a drift that is not on the screen. The same ink
     preflight computes. */
  /* the page's ink is the resolver's answer (tokDefaults follows the
     page), so a box wearing '@ink' and a box wearing nothing are the same
     colour to the check, as on screen */
  function stdInk(){
    return tokVal('@ink');
  }
  function stdSize(a){return (a&&a.size)||2.6;}
  function stdCol(a){return tokVal(a&&a.color)||stdInk();}
  /* two numbers, because "a different colour" is true in two ways and one
     distance hides one behind the other */
  function colDrift(c1,c2){
    var a=rgbOf(tokVal(c1)),b=rgbOf(tokVal(c2));
    if(!a||!b) return String(c1||'')===String(c2||'')?0:1;
    var dl=Math.abs(relLum(a)-relLum(b));
    var dh=Math.max(Math.abs(a[0]-b[0]),Math.abs(a[1]-b[1]),
      Math.abs(a[2]-b[2]))/255;
    if(dl>STD_LUM_TOL) return dl;
    if(dh>STD_CHAN_TOL) return dh;
    return 0;
  }
  /* Every text-bearing thing in the deck, in reading order per slide.
     Title slides are in here on purpose: their title and subtitle are
     text the user thinks of as headings and they honour the same
     properties applyStyleTo writes, so a check that skipped them would
     call a deck consistent while its title slides disagreed. They carry
     no width and are centred, so the geometry checks skip them — that is
     what `fixed` marks. */
  function stdBoxes(){
    var out=[];
    (pres.slides||[]).forEach(function(sl,si){
      if(sl.layout==='title'){
        out.push({si:si,ai:'t',a:titleProps(sl,'t'),fixed:1});
        out.push({si:si,ai:'s',a:titleProps(sl,'s'),fixed:1});
      }
      (sl.annots||[]).map(function(a,ai){return {si:si,ai:ai,a:a};})
        .filter(function(p){return p.a&&p.a.k==='text'&&!p.a.hide;})
        /* the same reading-order sort matchSlide's bucket() uses, so
           "the first heading on the slide" means one thing in this file */
        .sort(function(p,q){
          var dy=(p.a.y||0)-(q.a.y||0);
          return Math.abs(dy)>4?dy:((p.a.x||0)-(q.a.x||0));})
        .forEach(function(p){out.push(p);});
    });
    return out;
  }
  /* the commonest value in a list. `n` against `of` is what decides
     whether there is a majority to fix towards or merely a disagreement
     to report. */
  function stdMode(list,key){
    var seen={},best=null;
    list.forEach(function(p){
      var v=String(key(p));
      if(!seen[v]) seen[v]={v:v,n:0};
      seen[v].n++;
      if(!best||seen[v].n>best.n) best=seen[v];
    });
    return best?{v:best.v,n:best.n,of:list.length}:null;
  }
  /* ---- bucketing the unstyled half -------------------------------------
     Ranks, not absolute sizes. A poster's body is 2.6% of an A0 and a
     slide's body is 2.6% of a 16:9, but a deck built by hand may have
     settled on 4.0 for its body and 6.5 for its headings and be perfectly
     consistent. What matters is how many distinct sizes the deck uses and
     which of them is worn by the most boxes, so the bands are found first
     and named afterwards. */
  function stdBands(boxes){
    var sizes=[],bands=[],cur=null;
    boxes.forEach(function(p){sizes.push(stdSize(p.a));});
    sizes.sort(function(x,y){return x-y;});
    sizes.forEach(function(v){
      /* merge greedily against the band's smallest member, so a long
         string of 3%-apart sizes cannot creep into one band that spans
         two real levels */
      if(cur&&v/cur.lo<=STD_BAND_TOL){cur.hi=v;return;}
      cur={lo:v,hi:v,boxes:[]};bands.push(cur);
    });
    boxes.forEach(function(p){
      var v=stdSize(p.a);
      for(var i=0;i<bands.length;i++)
        if(v>=bands[i].lo/1.0001&&v<=bands[i].hi*1.0001){
          bands[i].boxes.push(p);return;}
    });
    bands=bands.filter(function(b){return b.boxes.length;});
    /* the band's intended size is the one worn by the most boxes, not the
       mean: drift is the minority, and averaging lets two stray large
       headings pull the whole band up */
    bands.forEach(function(b){
      var m=stdMode(b.boxes,function(p){return stdSize(p.a).toFixed(2);});
      b.size=parseFloat(m.v);b.agree=m.n;
    });
    bands.sort(function(x,y){return y.size-x.size;});
    return bands;
  }
  /* does this box sit directly beneath a placed figure? The cheapest
     reliable caption signal in the file, and the one thing size alone
     cannot find. */
  function stdUnderFigure(p){
    var sl=pres.slides[p.si]; if(!sl||p.fixed) return false;
    var y=p.a.y||0,x1=p.a.x||0,x2=x1+(p.a.w||0);
    return (sl.annots||[]).some(function(c){
      if(!c||c.k!=='cell'||c.hide) return false;
      var cb=(c.y||0)+(c.h||0),cx1=c.x||0,cx2=cx1+(c.w||0);
      return y>=cb-1&&y<=cb+6&&x2>cx1&&x1<cx2;
    });
  }
  /* Name a band: nearest style in LOG space, because the ladder is
     multiplicative (~1.3x a step) and a linear "closest" would drag every
     large band towards Title. Styles are consumed as they are used and
     the bands are walked biggest-first, which keeps the naming monotone —
     a bigger band never gets a smaller style. That property is what makes
     the answer legible ("your three sizes are Heading 1, Body, Caption")
     and it matters more than the theoretically closest name for any one
     band. styleOrder(), so a type you invented can be suggested too. */
  function stdName(bands){
    /* a subtitle is the line under a title, a place rather than a size
       band, so size alone must never suggest it: a deck of 3.4% body
       paragraphs is Body, not subtitles. Like caption, only the user
       assigns the name. */
    var left=styleOrder().filter(function(id){return id!=='subtitle';});
    bands.forEach(function(b){
      var best=null,bestD=1e9;
      left.forEach(function(id){
        var d=Math.abs(Math.log(b.size/styleDef(id).size));
        if(d<bestD){bestD=d;best=id;}
      });
      b.suggest=best||'body';
      b.close=bestD<Math.log(1.35);
      left=left.filter(function(id){return id!==b.suggest;});
    });
    /* two cheap signals that beat size alone. A caption is the one the
       user named and the one size cannot find. */
    bands.forEach(function(b){
      var capt=0,bold=0;
      b.boxes.forEach(function(p){
        if(p.a.b) bold++;
        if(stdUnderFigure(p)) capt++;
      });
      if(capt*2>b.boxes.length&&b===bands[bands.length-1]
        &&STYLE_DEFAULTS.caption) b.suggest='caption';
      /* the biggest band, mostly bold, is a heading however near Body its
         size happens to land */
      if(b===bands[0]&&bold*2>b.boxes.length&&b.suggest==='body')
        b.suggest='h1';
    });
    return bands;
  }
  var STD_PROPS=[
    {k:'size', label:'size',
     get:function(a){return stdSize(a).toFixed(2);},
     same:function(x,y){var l=Math.min(+x,+y),h=Math.max(+x,+y);
       return h/l<=STD_SIZE_TOL;}},
    {k:'b',      label:'weight',           get:function(a){return a.b?1:0;}},
    {k:'i',      label:'italics',          get:function(a){return a.i?1:0;}},
    {k:'u',      label:'underlining',      get:function(a){return a.u?1:0;}},
    {k:'strike', label:'strike-through',   get:function(a){return a.strike?1:0;}},
    {k:'font',   label:'typeface',         get:function(a){return a.font||'';}},
    {k:'align',  label:'alignment',        get:function(a){return a.align||'';}},
    {k:'color',  label:'colour', get:stdCol,
     same:function(x,y){return colDrift(x,y)===0;}},
    {k:'lh',     label:'line spacing',     get:function(a){return a.lh||0;},
     same:function(x,y){return Math.abs(x-y)<=0.02;}},
    {k:'pspace', label:'paragraph spacing',get:function(a){return a.pspace||0;},
     same:function(x,y){return Math.abs(x-y)<=0.02;}}
  ];
  /* boxes that disagree with the commonest value. A finding needs a
     majority to fix towards — two boxes disagreeing one-all is a choice,
     not a drift — so anything under two thirds is reported without an
     automatic answer. */
  function stdDrift(list,pr){
    var m=stdMode(list,function(p){return pr.get(p.a);});
    if(!m) return null;
    var same=pr.same||function(x,y){return String(x)===String(y);};
    var odd=list.filter(function(p){return !same(pr.get(p.a),m.v);});
    if(!odd.length) return null;
    return {prop:pr,mode:m.v,odd:odd,
      sev:(m.n*3>=list.length*2)?'warn':'info'};
  }
  /* Geometry is compared ACROSS slides only, one box per slide. Two
     captions side by side on one slide legitimately sit at different x;
     the same heading landing somewhere else on slide 4 does not. Fewer
     than three slides is a layout, not a pattern — say nothing. */
  function stdGeom(list,k,tol){
    var perSlide=[],seenSlide={};
    list.forEach(function(p){
      if(p.fixed||seenSlide[p.si]) return;
      seenSlide[p.si]=1;perSlide.push(p);
    });
    if(perSlide.length<3) return null;
    var m=stdMode(perSlide,function(p){return (p.a[k]||0).toFixed(1);});
    var odd=perSlide.filter(function(p){
      return Math.abs((p.a[k]||0)-parseFloat(m.v))>tol;});
    if(!odd.length||m.n*3<perSlide.length*2) return null;
    return {geom:k,mode:parseFloat(m.v),odd:odd,sev:'warn',all:perSlide};
  }
  /* every property applyStyleTo would have written, still as written.
     Derived from STYLE_FIELDS (declared in 15-annotations.js), the one
     list shared with applyStyleTo, so a new style property is noticed
     here automatically. Do not declare another STYLE_FIELDS in this file:
     the parts share one IIFE and 15 is concatenated after 05, so its list
     would silently replace this one. */
  /* which of a box's properties differ from what the style says. One list,
     read by the check, by the Style system's "differs" column and by a
     style change deciding which boxes follow it */
  function stdDiffs(a,d){
    var out=[];
    if(Math.max(stdSize(a),d.size)/Math.min(stdSize(a),d.size)
      >STD_SIZE_TOL) out.push('size');
    if(!!a.b!==!!d.b) out.push('b');
    if(!!a.i!==!!d.i) out.push('i');
    if((a.font||'')!==(d.font||'')) out.push('font');
    if(colDrift(stdCol(a),d.color||stdInk())) out.push('color');
    /* the default look is not a difference. Every template-born box
       carries align:'left' and bg:0, and a style that says nothing about
       either means the default: left, transparent. A style that asks for
       a ground still catches a box that lost it. */
    if((a.align||'left')!==(d.align||'left')) out.push('align');
    if(Math.abs((a.lh||0)-(d.lh||0))>0.02) out.push('lh');
    if(Math.abs((a.pspace||0)-(d.pspace||0))>0.02) out.push('pspace');
    /* a fill is drawn when bg is not 0 and there is a colour, whether or
       not bg is 1 */
    var abg=a.fp?'picture':((a.bg!==0&&a.bgc)?a.bgc:''),dbg=d.bg||'';
    if(dbg==='none') dbg='';
    if(abg!==dbg) out.push('bg');
    var abd=a.bdc||'',dbd=d.bdc||'';
    if(abd==='none') abd=''; if(dbd==='none') dbd='';
    if(abd!==dbd) out.push('bdc');
    return out;
  }
  function stdMatchesStyle(a,d){return !stdDiffs(a,d).length;}
  /* ...and in words, for a box's row on the Style system */
  function stdSays(a,d){
    return stdDiffs(a,d).map(function(k){
      if(k==='size'){
        var mine=sizePt(stdSize(a)),its=sizePt(d.size);
        var dp=Math.round(mine)===Math.round(its)?1:0;
        return mine.toFixed(dp)+' pt, not '+its.toFixed(dp);
      }
      if(k==='b') return a.b?'bold':'not bold';
      if(k==='i') return a.i?'italic':'not italic';
      if(k==='font') return a.font?(fontLabel(a.font)+' font'):'default font';
      if(k==='color') return a.color?'own colour':'default colour';
      if(k==='align') return a.align==='center'?'centred'
        :a.align==='right'?'right aligned'
        :a.align==='justify'?'justified':'left aligned';
      if(k==='lh') return 'line spacing';
      if(k==='pspace') return 'paragraph spacing';
      if(k==='bg') return a.fp?'picture fill'
        :((a.bg!==0&&a.bgc)?'own fill':'no fill');
      return (a.bdc&&a.bdc!=='none')?'own border':'no border';
    }).join(', ');
  }
  /* shows what the two values are, so the card says more than a count
     like "2 of 7 differ" */
  function stdShow(pr,v){
    if(pr.k==='size') return Math.round(sizePt(parseFloat(v)))+' pt';
    if(pr.k==='b') return +v?'bold':'not bold';
    if(pr.k==='i') return +v?'italic':'not italic';
    if(pr.k==='u') return +v?'underlined':'not underlined';
    if(pr.k==='strike') return +v?'struck through':'not struck through';
    return String(v||'').trim()||'unset';
  }
  /* the odd ones, as their values: "15 pt" or "15 pt and 16 pt" */
  function stdOddShow(pr,odd){
    var seen=[],out=[];
    odd.forEach(function(p){
      var v=stdShow(pr,pr.get(p.a));
      if(seen.indexOf(v)<0){seen.push(v);out.push(v);}
    });
    if(out.length<=2) return out.join(' and ');
    return out.slice(0,2).join(', ')+' and '+(out.length-2)+' more';
  }
  function stdBandWhy(b,d,inner){
    if(inner.length){
      var i0=inner[0];
      var first='Most are '+stdShow(i0.prop,i0.mode)+'; '
        +i0.odd.length+' '+(i0.odd.length===1?'is':'are')+' '
        +stdOddShow(i0.prop,i0.odd)+'.';
      return inner.length===1?first
        :(first+' Their '+(inner.length-1)+' other '
          +'difference'+(inner.length===2?'':'s')+' go too.');
    }
    return 'They match now. Give them the '+d.label
      +' style to change them all in one edit.';
  }
  function standardise(){
    var boxes=stdBoxes(),out=[],named={},loose=[];
    boxes.forEach(function(p){
      if(p.a.style&&STYLE_DEFAULTS[p.a.style])
        (named[p.a.style]=named[p.a.style]||[]).push(p);
      else loose.push(p);
    });
    /* PASS one — boxes measured against the style they claim to wear.
       This one is easy and is not the point; it is here because a deck
       that has been styled and then hand-edited is the other half of the
       same question. */
    styleOrder().forEach(function(id){
      var list=named[id]; if(!list||list.length<2) return;
      var d=styleDef(id),odd=list.filter(function(p){
        return !stdMatchesStyle(p.a,d);});
      if(!odd.length) return;
      out.push({kind:'named',style:id,list:list,odd:odd,sev:'warn',
        head:odd.length+' of '+list.length+' '+d.label+' boxes no '
          +'longer match the style',
        why:'Changed by hand since the style was set.'});
    });
    /* PASS two — the boxes wearing nothing, which on most decks is all of
       them. Bands first, names second, drift within a band third. */
    var bands=stdName(stdBands(loose));
    bands.forEach(function(b){
      if(b.boxes.length<2) return;
      var d=styleDef(b.suggest),inner=[];
      STD_PROPS.forEach(function(pr){
        var r=stdDrift(b.boxes,pr); if(r) inner.push(r);
      });
      out.push({kind:'band',band:b,list:b.boxes,inner:inner,
        sev:inner.length?'warn':'info',
        head:b.boxes.length+' boxes at about '+Math.round(sizePt(b.size))
          +' pt'+(inner.length?(' — '+inner[0].odd.length+' '
            +(inner[0].odd.length===1?'has':'have')+' a different '
            +inner[0].prop.label):', no named style yet'),
        why:stdBandWhy(b,d,inner)});
      ['x','w'].forEach(function(k){
        var g=stdGeom(b.boxes,k,k==='x'?STD_POS_TOL:STD_W_TOL);
        if(g) out.push({kind:'geom',band:b,g:g,sev:'warn',
          head:(k==='x'?'Boxes not lined up between slides'
                       :'Boxes of different widths between slides'),
          why:g.odd.length+' of '+g.all.length+' boxes have a different '
            +(k==='x'?'left edge':'width')+' from the other '
            +(g.all.length-g.odd.length)
            +', so the boxes seem to jump as the slides change.'});
      });
    });
    return {findings:out,boxes:boxes.length,bands:bands,named:named,
      styled:Object.keys(named).length};
  }
  /* ---- The fix ---------------------------------------------------------
     One undo entry, always. Every writer mutates the model directly and
     hands the sweep to stdFix, which calls markDirty exactly once — the
     same contract restyleAll has kept since it was written. Going through
     fmtApply instead would push one entry per box and touch only the
     current slide, which is both halves of wrong. */
  function stdFix(list,fn,note){
    list.forEach(function(p){fn(p.a,p);});
    markDirty();      /* the single histPush for the whole sweep */
    refresh();        /* markDirty repaints one thumbnail; this does the rest */
    renderStdPane();  /* the finding disappears: that is the feedback */
    toast(note+' — Ctrl+Z puts them back');
  }
  /* adopting a band does not stamp STYLE_DEFAULTS' values onto it, which
     would resize and recolour most of the band. The definition is built
     from the band's own commonest values first, so the majority does not
     change and only the strays snap into line. */
  function stdAdopt(band){
    var id=band.suggest,d=styleDef(id),o={label:d.label,size:band.size};
    if(isHeadingStyle(id)&&BUILTIN_STYLE_IDS.indexOf(id)<0) o.head=1;
    [['b',1],['i',1],['font',''],['color',''],['align',''],
     ['lh',0],['pspace',0],['bg',''],['bdc','']].forEach(function(pr){
      var m=stdMode(band.boxes,function(p){
        /* bg is a.bg/a.bgc, read through applyStyleTo's mapping */
        if(pr[0]==='bg') return (p.a.bg===0)?'none':(p.a.bg?(p.a.bgc||''):'');
        return pr[0]==='color'?stdCol(p.a):(p.a[pr[0]]||pr[1]&&0||'');});
      if(!m) return;
      var v=m.v;
      if(pr[0]==='b'||pr[0]==='i'){if(v==='1') o[pr[0]]=1;}
      else if(pr[0]==='lh'||pr[0]==='pspace'){
        if(parseFloat(v)>0) o[pr[0]]=parseFloat(v);}
      else if(v&&v!=='0'&&!(pr[0]==='color'&&v===stdInk())) o[pr[0]]=v;
    });
    deckStyles()[id]=o;
    /* Every box in the band, not only the odd ones: naming the band is
       the point, and half a band wearing a name is not a group */
    stdFix(band.boxes,function(a){applyStyleTo(a,id);},
      band.boxes.length+' box'+(band.boxes.length===1?'':'es')
        +' are now '+o.label);
  }
  /* the quieter half, for someone who does not want the style system:
     make them agree with each other and set no a.style at all */
  function stdFlatten(inner){
    stdFix(inner.odd,function(a){
      var pr=inner.prop;
      if(pr.k==='size') a.size=parseFloat(inner.mode);
      /* the page's own ink is "no colour", never a baked literal that
         vanishes when the page turns light */
      else if(pr.k==='color'){
        if(inner.mode===stdInk()) delete a.color; else a.color=inner.mode;}
      else if(inner.mode==='0'||inner.mode===''||inner.mode==='NaN')
        delete a[pr.k];
      else a[pr.k]=(pr.k==='lh'||pr.k==='pspace')
        ?parseFloat(inner.mode):inner.mode;
    },'Their '+inner.prop.label+' now matches');
  }
  /* a style has no opinion about where a box sits, so this is the one fix
     applyStyleTo cannot do */
  function stdAlign(g){
    stdFix(g.odd,function(a){a[g.geom]=g.mode;},
      g.odd.length+' box'+(g.odd.length===1?'':'es')+' lined up');
  }
  /* the slide number and a specimen of the box's own words, in its own
     colour, ground, face, weight and slant. Shared by the finding cards
     and the "compared, and they match" rows */
  function stdSpecimenInto(c,p){
    var sn=document.createElement('span');
    sn.className='std-chipn';
    sn.textContent=String(slideNo(p.si));
    c.appendChild(sn);
    var sp=document.createElement('span');
    sp.className='std-chiptx';
    var sl0=(pres.slides||[])[p.si]||{};
    var words=p.fixed
      ?String((p.ai==='t'?sl0.title:sl0.sub)||'')
      :String((p.a&&p.a.text)||'');
    words=words.replace(/\s+/g,' ').trim();
    sp.textContent=words
      ||(p.fixed?(p.ai==='t'?'title':'subtitle'):annotLabel(p.a));
    if(!words) sp.className+=' std-chipempty';
    if(!p.fixed&&p.a){
      var st0=(p.a.style&&typeof styleDef==='function')
        ?styleDef(p.a.style):null;
      var col0=p.a.color||(st0&&st0.color);
      var bg0=(p.a.bg!==0)&&(p.a.bgc||(st0&&st0.bg));
      var fam0=p.a.font||(st0&&st0.font);
      if(col0) sp.style.color=tokVal(col0);
      if(bg0&&bg0!=='none') sp.style.background=tokVal(bg0);
      if(fam0) sp.style.fontFamily=fontCss(fam0);
      if(p.a.b||(st0&&st0.b)) sp.style.fontWeight='700';
      if(p.a.i||(st0&&st0.i)) sp.style.fontStyle='italic';
    }
    c.appendChild(sp);
  }
  function stdRow(f){
    var box=document.createElement('div');
    box.className='std-find std-'+f.sev;
    var h=document.createElement('div');
    h.className='std-h';h.textContent=f.head;box.appendChild(h);
    var w=document.createElement('div');
    w.className='std-why';w.textContent=f.why;box.appendChild(w);
    var who=document.createElement('div');who.className='std-who';
    /* which boxes actually disagree. A `named` or `geom` card lists f.odd
       (the offenders only), but a band card has no f.odd and would fall
       through to f.list, drawing every box in the band as identical grey
       chips. f.inner already carries the verdict the head and the reason
       are written from, so nothing is recomputed. */
    var oddSet={},oddWhy={};
    (f.inner||[]).forEach(function(r){
      r.odd.forEach(function(p){
        var k=p.si+':'+p.ai;
        oddSet[k]=1;
        /* the sentence the card already knows, per box: "22 pt, where
           most are 24 pt" -- so the chip answers "what about it?" on
           hover instead of sending you to go and look */
        var line=stdShow(r.prop,r.prop.get(p.a))+', where most are '
          +stdShow(r.prop,r.mode);
        oddWhy[k]=oddWhy[k]?(oddWhy[k]+'; '+line):line;
      });
    });
    var chips=(f.g?f.g.odd:(f.odd||f.list)).slice();
    var anyOdd=Object.keys(oddSet).length>0;
    /* offenders first: the card is an offer to fix them, so they are
       what the eye should land on */
    if(anyOdd) chips.sort(function(p,q){
      return (oddSet[q.si+':'+q.ai]?1:0)-(oddSet[p.si+':'+p.ai]?1:0);});
    chips.slice(0,12).forEach(function(p){
      var k=p.si+':'+p.ai,bad=anyOdd?!!oddSet[k]:true;
      var c=document.createElement('button');
      /* a `named`/`geom` card lists only offenders, so everything on it
         is marked; a band card marks the ones that differ and mutes the
         rest rather than hiding them -- the fix moves the whole band, so
         you still need to see what it will touch */
      c.className='std-chip '+(bad?'std-odd':'std-ok');
      /* each chip is a specimen of its own box (its words, in its own
         colour, ground, face, weight and slant, with the style's answer
         where the box has none), not a label of its type. Same treatment
         as the Style system's Text column. */
      stdSpecimenInto(c,p);
      c.title=bad?((oddWhy[k]||'This is the one that differs')
        +' — click to go to it')
        :'This one matches the rest — click to go to it';
      c.addEventListener('click',function(){
        /* go() clears the selection and re-renders, so the layer this box
           lives on does not exist until after it returns */
        go(p.si);
        if(typeof p.ai==='number'){
          var l=stage.querySelector('.annot-layer');
          if(l) selectAnnot(l,p.ai);
          /* mark the box on the slide, since the ordinary selection ring
             does not say why it was chosen. Do it after the paint: go()
             renders and selectAnnot renders again, and a class added
             between the two is lost. Re-query the element inside the
             timeout, by data-idx and not child index, because renderAnnots
             puts two <svg> layers first, so the layer's children do not
             line up with the annots array. */
          if(bad) setTimeout(function(){
            var l2=stage.querySelector('.annot-layer'); if(!l2) return;
            $$('.an-mismatch',l2).forEach(function(n){
              n.classList.remove('an-mismatch');});
            var el=l2.querySelector('.an-item[data-idx="'+p.ai+'"]');
            if(!el) return;
            el.classList.add('an-mismatch');
            setTimeout(function(){
              el.classList.remove('an-mismatch');},2600);
          },80);
        }
      });
      who.appendChild(c);
    });
    box.appendChild(who);
    var act=document.createElement('button');
    act.className='dbtn std-do';
    if(f.kind==='geom'){
      act.textContent='Line all '+f.g.all.length+' up';
      act.addEventListener('click',function(){stdAlign(f.g);});
    } else if(f.kind==='named'){
      act.textContent='Reset these '+f.odd.length;
      act.title='Put the '+styleDef(f.style).label+' style back on them';
      act.addEventListener('click',function(){
        stdFix(f.odd,function(a){styleReset(a,f.style);},
          f.odd.length+' box'+(f.odd.length===1?'':'es')+' put back');
      });
    } else {
      act.textContent='Give all '+f.band.boxes.length+' the '
        +styleDef(f.band.suggest).label+' style';
      act.title='Give every box here the '+styleDef(f.band.suggest).label
        +' style';
      act.addEventListener('click',function(){stdAdopt(f.band);});
    }
    box.appendChild(act);
    if(f.kind==='band'&&f.inner&&f.inner.length){
      var alt=document.createElement('button');
      alt.className='dbtn std-do std-do2';
      alt.textContent='Just make them match, no style';
      alt.title='Fix the '+f.inner[0].prop.label+' without giving them a '
        +'named style';
      alt.addEventListener('click',function(){stdFlatten(f.inner[0]);});
      box.appendChild(alt);
    }
    return box;
  }
  /* the pane and the full-screen view draw the same cards, so the target
     is a parameter. The pane's renderer also refreshes the view when it
     is open, so a fix pressed there redraws there. */
  function renderStdInto(list,head){
    if(!list) return;
    var r=standardise();
    var figs=figBoxes().length,fl=figLint().length;
    /* A consistency check is a short list of possible problems, not a
       report of every thing that already matches. Suggestions for unnamed
       bands remain available in Style system, where naming a type is the
       task at hand. */
    var bad=r.findings.filter(function(f){return f.sev==='warn';});
    var n=bad.length+fl;
    var what=r.boxes+' text box'+(r.boxes===1?'':'es')
      +(figs?(', '+figs+' figure'+(figs===1?'':'s')):'');
    if(head) head.textContent=n
      ?(n+' to check, '+what):('no differences found, '+what);
    list.innerHTML='';
    if(!bad.length){
      var msg=document.createElement('div');
      msg.className='pf-ok';
      msg.textContent=!r.boxes
        ?'No text boxes yet.'
        :r.styled
        ?'No text formatting differences found.'
        :'No clear differences found. Use Style system to give boxes text styles.';
      list.appendChild(msg);
      /* say what was checked: "No differences found" over an empty screen
         reads as a check that did not run. Show one line per group
         compared (the named styles, then the size bands), each with a live
         specimen, without adding a card for things that already match. */
      var groups=[];
      styleOrder().forEach(function(id){
        var l=r.named&&r.named[id]; if(!l||l.length<2) return;
        groups.push({label:(styleDef(id)||{}).label||id,boxes:l});
      });
      (r.bands||[]).forEach(function(b){
        if(b.boxes.length<2) return;
        groups.push({label:b.boxes.length+' boxes at about '
          +Math.round(sizePt(b.size))+' pt',boxes:b.boxes});
      });
      if(groups.length){
        menuHead(list,'compared, and they match');
        groups.forEach(function(g){
          var row=document.createElement('div');
          row.className='std-find std-checked';
          var h=document.createElement('div');
          h.className='std-h';
          h.textContent=g.label+' \u2014 '+g.boxes.length+' boxes match';
          row.appendChild(h);
          var who=document.createElement('div');who.className='std-who';
          g.boxes.slice(0,12).forEach(function(p){
            var c=document.createElement('button');
            c.className='std-chip std-ok';
            stdSpecimenInto(c,p);
            c.title='Slide '+slideNo(p.si)+' \u2014 click to go to it';
            c.addEventListener('click',function(){
              go(p.si);
              if(typeof p.ai==='number'){
                var l=stage.querySelector('.annot-layer');
                if(l) selectAnnot(l,p.ai);
              }
            });
            who.appendChild(c);
          });
          if(g.boxes.length>12){
            var more=document.createElement('span');
            more.className='std-more';
            more.textContent='and '+(g.boxes.length-12)+' more';
            who.appendChild(more);
          }
          row.appendChild(who);
          list.appendChild(row);
        });
      }
      appendFigLint(list);
      return;
    }
    bad.forEach(function(f){list.appendChild(stdRow(f));});
    appendFigLint(list);
  }
  function renderStdOverview(){
    renderStdInto($('#std-ov-body'),$('#std-ov-sub'));
  }
  function renderStdPane(){
    renderStdInto($('#stdpane-list'),$('#stdpane-count'));
    var ov=$('#std-ov');
    if(ov&&!ov.hidden) renderStdOverview();
  }
  /* the figure half, in the same pane under its own heading: the same
     question asked of a different material. It is appended after the text
     findings whether or not there are any, because "your type is
     consistent" says nothing about the figures. */
  function appendFigLint(list){
    var fl=figLint();
    if(!fl.length) return;
    menuHead(list,'figures across the '
      +(kindWord(presKind(pres))||'presentation'));
    fl.forEach(function(f){list.appendChild(figRow(f));});
  }
  (function(){
    var btn=$('#dsg-std'),pane=$('#stdpane');
    if(!btn||!pane) return;
    function set(open){
      if(open){
        paneShow('stdpane');
        /* rendered on open, on ↻ and after a fix — never from markDirty
           or refresh, or every keystroke would re-survey the deck */
        renderStdPane();
      } else paneHide('stdpane');
    }
    /* the ribbon button opens the full-screen view; the pane is still
       there for the pane owner but nothing on the ribbon opens it */
    var ov=$('#std-ov');
    btn.addEventListener('click',function(e){
      e.stopPropagation();
      if(ov){
        if(!ov.hidden){overlayHide(ov);return;}
        renderStdOverview();overlayShow(btn,ov);return;
      }
      set(pane.hidden);});
    var cl=$('#stdpane-close');
    if(cl) cl.addEventListener('click',function(){set(false);});
    var rr=$('#stdpane-rerun');
    if(rr) rr.addEventListener('click',renderStdPane);
    var oc=$('#std-ov-close');
    if(oc) oc.addEventListener('click',function(){overlayHide(ov);});
    var orr=$('#std-ov-rerun');
    if(orr) orr.addEventListener('click',renderStdOverview);
    /* a slide chip goes to the slide, so the view gets out of the way */
    if(ov) ov.addEventListener('click',function(e){
      if(e.target.closest&&e.target.closest('.std-chip'))
        setTimeout(function(){overlayHide(ov);},0);
    });
  })();
  /* ---- Deck look for future figures ----
     Exports the deck's fonts and colours as a .mplstyle file and as a
     Plotly template, so a figure made later matches the slides. It uses
     the page, ink and heading colours, the quiet grey and rule colour,
     the chart series colours (chartPalette) and the Body text face. */
  function figHex(c){
    var v=String(c||'').trim();
    var m=/^#?([0-9a-f]{6})$/i.exec(v);
    if(m) return m[1].toLowerCase();
    m=/^#([0-9a-f])([0-9a-f])([0-9a-f])$/i.exec(v);
    if(m) return (m[1]+m[1]+m[2]+m[2]+m[3]+m[3]).toLowerCase();
    try{
      var cx=document.createElement('canvas').getContext('2d');
      cx.fillStyle='#000000';cx.fillStyle=v;
      var f=String(cx.fillStyle);
      if(/^#[0-9a-f]{6}$/i.test(f)) return f.slice(1).toLowerCase();
    }catch(e){}
    return '';
  }
  function figLook(){
    var c=tokens().c,pal=chartPalette().map(figHex).filter(Boolean);
    var face=(typeof deckFace==='function')?deckFace('body'):'';
    var fam=face?String(fontPpt(face)||face).replace(/["']/g,''):'';
    return {page:figHex(c.page)||'0b141d',ink:figHex(c.ink)||'d7e3ec',
      heading:figHex(c.heading)||figHex(c.ink)||'ffffff',
      quiet:figHex(c.quiet)||'93a8ba',line:figHex(c.line)||'33414d',
      pal:pal,family:fam};
  }
  function figStyleMpl(){
    var L=figLook(),nm=(pres&&pres.name)||'presentation';
    var fams=(L.family?[L.family]:[]).concat(['DejaVu Sans','Arial',
      'sans-serif']).join(', ');
    return ['# The look of the presentation "'+nm+'", for matplotlib '
        +'(made by Junoview).',
      '# Use it before you draw: import matplotlib.pyplot as plt; '
        +'plt.style.use("'+figSafe(nm)+'.mplstyle")',
      'font.family: sans-serif',
      'font.sans-serif: '+fams,
      'axes.prop_cycle: cycler(\'color\', ['+L.pal.map(function(h){
        return '\''+h+'\'';}).join(', ')+'])',
      'figure.facecolor: '+L.page,
      'axes.facecolor: '+L.page,
      'savefig.facecolor: '+L.page,
      'text.color: '+L.ink,
      'axes.labelcolor: '+L.ink,
      'axes.titlecolor: '+L.heading,
      'axes.edgecolor: '+L.quiet,
      'xtick.color: '+L.quiet,
      'ytick.color: '+L.quiet,
      'grid.color: '+L.line,
      'legend.facecolor: '+L.page,
      'legend.edgecolor: '+L.line,
      'legend.labelcolor: '+L.ink,''].join('\n');
  }
  function figStylePlotly(){
    var L=figLook();
    function h(x){return '#'+x;}
    var ax={gridcolor:h(L.line),linecolor:h(L.quiet),tickcolor:h(L.quiet),
      zerolinecolor:h(L.line),title:{font:{color:h(L.ink)}}};
    return JSON.stringify({layout:{
      font:{family:(L.family?L.family+', ':'')+'sans-serif',color:h(L.ink)},
      title:{font:{color:h(L.heading)}},
      paper_bgcolor:h(L.page),plot_bgcolor:h(L.page),
      colorway:L.pal.map(h),
      xaxis:ax,yaxis:JSON.parse(JSON.stringify(ax)),
      legend:{bgcolor:h(L.page),bordercolor:h(L.line),font:{color:h(L.ink)}}
    }},null,2)+'\n';
  }
  function figSafe(nm){
    return String(nm||'presentation').replace(/[\\/:*?"<>|]+/g,'-').trim()
      ||'presentation';
  }
  function figSave(text,name,type,said){
    var blob=new Blob([text],{type:type});
    var a=document.createElement('a');
    a.href=URL.createObjectURL(blob);a.download=name;a.click();
    setTimeout(function(){URL.revokeObjectURL(a.href);},2000);
    toast(said,9000);
  }
  function figStyleBoot(){
    var m=$('#std-ov-mpl'),p=$('#std-ov-plotly');
    if(m) m.addEventListener('click',function(){
      var nm=figSafe(pres&&pres.name);
      figSave(figStyleMpl(),nm+'.mplstyle','text/plain','Saved '+nm
        +'.mplstyle: call plt.style.use("'+nm+'.mplstyle") before '
        +'plotting');});
    if(p) p.addEventListener('click',function(){
      var nm=figSafe(pres&&pres.name);
      figSave(figStylePlotly(),nm+'.plotly.json','application/json','Saved '
        +nm+'.plotly.json. Load the file as a Plotly template in your '
        +'notebook so Plotly figures match the slides');});
  }
  window.SemDeckFigStyle=function(){
    return {mpl:figStyleMpl(),plotly:figStylePlotly()};};   /* test hook */
  window.SemDeckPreflight=preflight;                 /* test hook */
  window.SemDeckStandardise=standardise;             /* test hook */
  window.SemDeckGuides=function(){return guides;};   /* test hook */

  /* ---- the View group: rulers, grid, side toolbar, full-screen ---- */
  var editFull=false;      /* full screen while EDITING (not presenting) */
  /* the side toolbar is turned on by the user, on any page */
  function wantSide(){return !!guides.side;}
  function applySideRibbon(){
    var on=wantSide();
    /* a shelf open when the ribbon turns sideways is not carried into the
       column */
    if(on&&mode==='edit'&&typeof rbnShelfDismiss==='function') rbnShelfDismiss();
    deckEl.classList.toggle('rbn-side',on&&mode==='edit');
    var b=$('#vw-side');
    if(b) b.setAttribute('aria-pressed',on?'true':'false');
    applyZoom();           /* the stage just changed width */
    /* The layout gallery measures the ribbon it deliberately leaves on
       screen. A side ribbon occupies the right edge instead of the top,
       so an open gallery has to move with it rather than keeping the old
       horizontal-ribbon bounds. */
    fitEditRibbon();
    if(typeof rbnGalleryPlace==='function') rbnGalleryPlace();
  }
  /* ---- Fitting the ribbon by density ----
     The ribbon is fitted by density, never by wrapping, scrolling or
     dropping a word. It does not move the toolbar to the side by itself,
     because that overrides the user's Side button and leaves a
     half-built column. When the row is fuller than the width allows, the
     answer is fewer things in it (the View menu). ---- */
  var ERC=['erc1','erc2','erc3'];
  /* Two ladders, because the ribbon has two halves with different rules.
     ERCW sizes the constant half (File, Slide, View) and is a pure
     function of the ribbon's width — never of what is in it. That is the
     whole point: the width is identical whether or not you have something
     selected, so no rung here can fire on a click. The constant half
     therefore steps only when you resize the window, which is the one
     moment a control moving is not a surprise.
     ERC below sizes the changing half against the content, as before. */
  /* The thresholds are set from the widest state the bar can be asked to
     hold — a text selection, which needs ~90px more than the resting row
     — not from the resting one. Sizing them to the resting row would fit
     beautifully until you clicked a text box, which is the only case that
     matters. */
  var ERCW=[['ercw1',1260],['ercw2',1170],['ercw3',1080],['ercw4',990]];
  /* ---- Custom ribbon ----
     Reorder and hide ribbon buttons, remembered per user.

     What can be customised: individual controls, within the group they
     already live in. Controls cannot move to another tab, because a tab
     is a promise about where things are (see showFmt).

     Where it is stored: an unscoped localStorage key. A ribbon layout is
     a fact about the person, not about the deck, unlike the other
     preferences, which are keyed on +SCOPE.

     How hiding works: the class `.rbn-hid` (display:none), never
     `hidden`, which showFmt and FMT_KINDS own. The two compose, and
     display:none takes no width in the fit ladder.

     Nothing here changes a label or bypasses fitEditRibbon: the row is
     re-fitted after every change. */
  var RIBBON_KEY='jv-ribbon';        /* Not +SCOPE — see above */
  function ribbonPrefs(){
    try{
      var o=JSON.parse(localStorage.getItem(RIBBON_KEY)||'{}');
      return (o&&typeof o==='object')?o:{};
    }catch(e){return {};}
  }
  function ribbonSave(o){
    try{
      if(!o||!Object.keys(o).length) localStorage.removeItem(RIBBON_KEY);
      else localStorage.setItem(RIBBON_KEY,JSON.stringify(o));
    }catch(e){}
  }
  /* a control is addressed by its id. Anything without one cannot be
     customised and is left exactly where it is — which is the right
     answer for the separators and the wrappers, and means the picker
     never offers you a row you cannot act on. */
  /* the generic classes every group wears. Matching the first `rbn-*`
     token gave every group the id `rbn-grp`, so one group's saved order
     was applied to all of them. Groups with no distinguishing class fall
     back to their visible label, which is stable and unique across the
     row. */
  /* `rbn-lay` is generic for the same reason: every group a layout
     generates wears it, so without it here they would share one id. */
  var RBN_GENERIC={'rbn-grp':1,'rbn-fixed':1,'rbn-row':1,'rbn-lab':1,
    'rbn-lay':1};
  function ribbonGroupId(g){
    var hit='';
    String(g.className||'').split(/\s+/).forEach(function(c){
      if(!hit&&c.indexOf('rbn-')===0&&!RBN_GENERIC[c]) hit=c;});
    if(hit) return hit;
    var lab=g.querySelector('.rbn-lab');
    return 'grp-'+((((lab&&lab.textContent)||'').trim().toLowerCase()
      .replace(/[^a-z0-9]+/g,'-'))||'x');
  }
  function ribbonControls(g){
    var row=g.querySelector('.rbn-row')||g;
    return [].slice.call(row.children).filter(function(el){
      return el.id&&!el.classList.contains('rbn-lab');
    });
  }
  function ribbonGroups(){
    return $$('#edit-tools .rbn-grp').filter(function(g){
      return ribbonControls(g).length>1;});
  }
  /* the picker shows the tab being looked at, since all tabs together are
     87 controls in a floating menu. applyRibbonPrefs still walks every
     group, so settings made on one tab keep working on another. */
  function ribbonGroupsHere(){
    return ribbonGroups().filter(function(g){
      return g.offsetParent!==null;});
  }
  /* apply what is remembered: order first, then hiding. Order is written
     by re-appending, which is stable for anything the list does not
     name — a control added by a later version of the app keeps its place
     at the end rather than disappearing because an old saved list has
     never heard of it. */
  function applyRibbonPrefs(){
    var p=ribbonPrefs();
    ribbonGroups().forEach(function(g){
      var gid=ribbonGroupId(g),pref=p[gid];
      var row=g.querySelector('.rbn-row')||g;
      var ctl=ribbonControls(g);
      var byId={};ctl.forEach(function(el){byId[el.id]=el;});
      if(pref&&pref.order) pref.order.forEach(function(id){
        if(byId[id]) row.appendChild(byId[id]);});
      var hid=(pref&&pref.hide)||[];
      ctl.forEach(function(el){
        el.classList.toggle('rbn-hid',hid.indexOf(el.id)>=0);});
    });
    if(typeof fitEditRibbon==='function') fitEditRibbon();
  }
  /* the words a row goes by. A control's own label is the honest name —
     it is what you are looking for when you go hunting for it — and the
     tooltip is the fallback for the handful that are a caret or a
     glyph. */
  function ribbonCtlLabel(el){
    /* the button's own label. Reading its text would include a dropdown's
       whole menu ("Paste, Paste in place Ctr..."), every tile of a
       gallery, and the value under a big button's name ("New slidePanel +
       text"). */
    var gal=el.querySelector('.fx-strip[aria-label]'),
        own=(el.tagName==='BUTTON'||!el.matches('.sh-drop,.dc-menuwrap,'
          +'.tx-split'))?el:(el.querySelector('button')||el),
        tile=own.matches('.fx-tile')&&own.querySelector('span');
    /* several controls in one frame go by the frame's own name */
    if(!gal&&el.matches('.tm-sec[aria-label]')) return el.getAttribute('aria-label');
    var gh=gal&&gal.querySelector('.hd-lab,.lay-sec');
    var t=gal?((gh&&gh.textContent)
        ||gal.getAttribute('aria-label').split(':')[0])
      :((tile||own).textContent||'');
    t=t.replace(/▾/g,'').replace(/\s+/g,' ').trim();
    if(t&&t.length<=28) return t;
    if(t) return t.slice(0,26)+'\u2026';
    return (el.getAttribute('aria-label')||el.title||el.id)
      .split('\n')[0].slice(0,28);
  }
  function openRibbonCustomise(){
    var old=$('#rbn-cust'); if(old) old.remove();
    var m=document.createElement('div');
    m.className='sh-menu canvas-menu rbn-cust';m.id='rbn-cust';
    var head=document.createElement('div');
    head.className='hd-lab';
    head.textContent='your ribbon';
    m.appendChild(head);
    /* the layout comes first: this menu tunes an arrangement, and the
       gallery chooses which arrangement is being tuned */
    var lay=document.createElement('button');
    lay.className='dbtn vw-opt';lay.type='button';
    lay.innerHTML=bic('layouts')+' Ribbon layouts';
    lay.title='Rearrange the ribbon. Current: '
      +((rbnLayoutById(rbnCurrentId())||{}).name||'Default');
    lay.addEventListener('click',function(e){
      e.stopPropagation();overlayDrop(m);openRibbonGallery();});
    m.appendChild(lay);
    var note=document.createElement('div');
    note.className='ff-none';
    var tabB=$('.rbn-tab[data-tab="'+activeTab()+'"]');
    note.textContent='The '+(tabB?tabB.textContent.trim():activeTab())
      +' tab. Untick to put a button '
      +'away; the arrows move it within its group.';
    m.appendChild(note);
    ribbonGroupsHere().forEach(function(g){
      var gid=ribbonGroupId(g);
      menuHead(m,(rbnGroupName(g)||gid).toLowerCase());
      ribbonControls(g).forEach(function(el){
        var row=document.createElement('div');
        row.className='ff-row rbn-crow';
        var l=document.createElement('label');
        l.className='find-ck';
        var b=document.createElement('input');
        b.type='checkbox';
        b.checked=!el.classList.contains('rbn-hid');
        l.appendChild(b);
        var nm=document.createElement('span');
        nm.textContent=ribbonCtlLabel(el);
        l.appendChild(nm);
        row.appendChild(l);
        b.addEventListener('change',function(){
          var pr=ribbonPrefs();
          pr[gid]=pr[gid]||{};
          var h=(pr[gid].hide||[]).filter(function(x){return x!==el.id;});
          if(!b.checked) h.push(el.id);
          if(h.length) pr[gid].hide=h; else delete pr[gid].hide;
          if(!pr[gid].hide&&!pr[gid].order) delete pr[gid];
          ribbonSave(pr);applyRibbonPrefs();
        });
        [['\u2191',-1],['\u2193',1]].forEach(function(dir){
          var mb=document.createElement('button');
          mb.className='dbtn rbn-move';mb.textContent=dir[0];
          mb.title=(dir[1]<0?'Move it earlier':'Move it later')
            +' in this group';
          mb.setAttribute('aria-label',
            (dir[1]<0?'Move earlier':'Move later')+': '
            +ribbonCtlLabel(el));
          mb.addEventListener('click',function(e){
            e.stopPropagation();
            var ids=ribbonControls(g).map(function(x){return x.id;});
            var at=ids.indexOf(el.id),to=at+dir[1];
            if(at<0||to<0||to>=ids.length) return;
            ids.splice(to,0,ids.splice(at,1)[0]);
            var pr=ribbonPrefs();
            pr[gid]=pr[gid]||{};pr[gid].order=ids;
            ribbonSave(pr);applyRibbonPrefs();
            openRibbonCustomise();
          });
          row.appendChild(mb);
        });
        m.appendChild(row);
      });
    });
    menuHead(m,'all of it');
    var rb=document.createElement('button');
    rb.className='dbtn vw-opt';
    rb.textContent='Put the ribbon back to normal';
    rb.addEventListener('click',function(e){
      e.stopPropagation();
      ribbonSave(null);
      $$('#edit-tools .rbn-hid').forEach(function(el){
        el.classList.remove('rbn-hid');});
      overlayDrop(m);
      /* order can be restored: rbnRestoreHome puts the original child
         order back, and applyRibbonLayout re-applies the current
         arrangement and calls applyRibbonPrefs itself */
      applyRibbonLayout(rbnCurrentId(),true);
      toast('Every button is back, in its original order');
    });
    m.appendChild(rb);
    var bar=$('#edit-tools');
    overlayMount(bar,m);               /* on the overlay stack */
  }
  (function(){
    var bar=$('#edit-tools');
    if(!bar) return;
    /* right-click on the ribbon opens the customiser. It costs the row no
       width, which the fit ladder is there to protect. */
    bar.addEventListener('contextmenu',function(e){
      if(mode!=='edit') return;
      e.preventDefault();
      openRibbonCustomise();
    });
  })();
  /* ---- Ribbon tabs ----
     A tab is a filter: each .rbn-grp declares its data-tab, and
     everything not on the showing tab is removed from the row with
     display:none (not visibility), so it takes no width in the fit
     ladder's measurement. The ladder is unchanged, and with fewer groups
     in the row it rarely has to fire.
     Style and Object split everything selection-driven into how it looks
     and what it is. They are contextual, so Home keeps its page-level
     meaning instead of changing whenever the canvas selection changes. */
  /* Animation is a tab of its own: a build is given to a slide after it
     is full, the opposite moment from Insert. */
  /* View is a tab of its own, holding the page-looking tools. */
  /* Insert is split into Images and Text. */
  /* a talk of several presentations has its own tab */
  /* a code box has its own tab, always present, so it comes before the
     two contextual ones */
  var TABS=['home','images','text','design','folder','animation','view',
    'present','code','object','style'];
  /* a logbook has Word's three tabs, Layout, References and Review, after
     Text as Word's come after Insert */
  TABS.splice(3,0,'lblayout','lbrefs','lbreview');
  /* Table, while the caret is in one, goes before Object */
  TABS.splice(TABS.indexOf('object'),0,'lbtable');
  /* a notes page has Organise, before Design */
  TABS.splice(TABS.indexOf('design'),0,'jnorg');
  /* File control has Settings, after Present */
  TABS.splice(TABS.indexOf('code'),0,'fcset');
  /* SCOPE is declared further down the file, so the remembered tab is read
     on first use rather than here — `var` hoisting would otherwise key it
     under the string "undefined" */
  var curTab=null;
  function tabKey(){return 'jv-deck-tab:'+SCOPE;}
  function activeTab(){
    if(curTab===null){
      var t=lsGet(tabKey());
      /* a remembered tab that no longer exists maps to its current one
         (`animate` is now `animation`), so the browser does not land on a
         missing tab */
      if(t==='animate') t='animation';
      /* `insert` was split in two; a remembered one lands on the half
         that kept the galleries */
      if(t==='insert') t='images';
      /* `view` is a real tab, so a remembered `view` is kept */
      /* TABS is the active layout's tabs, which need not include `home`,
         so fall back to the first tab there is, not a name that may not
         exist */
      curTab=TABS.indexOf(t)>=0?t:TABS[0];
    }
    return curTab;
  }
  function tabHasContent(t){
    var bar=$('#edit-tools'); if(!bar) return false;
    /* on a project's page Present holds the project's shows and nothing
       else (deck.css puts the slides' own groups away) */
    if(t==='present'&&deckEl.classList.contains('fdp-open')){
      var fp=$('#pr-folder');
      return !!fp&&!fp.hidden;
    }
    var gs=$$('.rbn-grp[data-tab="'+t+'"]',bar);
    for(var i=0;i<gs.length;i++) if(!gs[i].hidden) return true;
    return false;
  }
  /* the tabs that are File control's own */
  function fdpTab(t){return t==='folder'||t==='fcset';}
  function syncTabStrip(){
    var strip=$('#rbn-tabs'); if(!strip) return;
    /* a binder's page has a binder's tabs, and only those */
    var fdp=deckEl.classList.contains('fdp-open');
    $$('.rbn-tab',strip).forEach(function(b){
      var on=(b.dataset.tab===activeTab());
      b.setAttribute('aria-selected',on.toString());
      if(fdp){
        /* Present with nothing on it, over a logbook or a notes page,
           would be a tab that opens an empty ribbon */
        b.classList.toggle('rbn-tab-off',!fdpTab(b.dataset.tab)
          &&(b.dataset.tab!=='present'||(!on&&!tabHasContent('present'))));
        return;
      }
      /* a tab with nothing on it is removed from the strip, but never the
         one being viewed, which would make the strip jump under the
         pointer */
      b.classList.toggle('rbn-tab-off',!on&&!tabHasContent(b.dataset.tab));
    });
  }
  /* the data-off half of applyTab and nothing else: which tab's groups
     are in the row, without dispatching sem:ribbon-tab or repainting the
     tab strip */
  function tabGroupsOn(t){
    var bar=$('#edit-tools'); if(!bar) return;
    $$('.rbn-grp[data-tab]',bar).forEach(function(g){
      if(g.dataset.tab===t) g.removeAttribute('data-off');
      else if(g.getAttribute('data-off')!=='1') g.setAttribute('data-off','1');
    });
  }
  function applyTab(){
    var bar=$('#edit-tools'); if(!bar) return;
    var t=activeTab();
    /* paths are shown on the Animation tab */
    if(typeof mopPaint==='function') setTimeout(mopPaint,0);
    /* the build numbers show whenever the Animation tab is up, without
       waiting for the order pane or Quick animate */
    deckEl.classList.toggle('tab-animation',t==='animation');
    tabGroupsOn(t);
    syncTabStrip();
    document.dispatchEvent(new CustomEvent('sem:ribbon-tab',
      {detail:{tab:t}}));
  }
  function setTab(t,transient){
    if(TABS.indexOf(t)<0||t===activeTab()) return;
    curTab=t;
    /* a tab the selection switched to is not a tab the user chose. Saving
       the contextual tab as the preference made a reload land on Object
       with nothing selected, an empty row. The deliberate
       setTab('animation') in 48-animation.js is a choice and persists. */
    if(!transient) lsSet(tabKey(),t);
    /* a tab the user chose stays when the selection is cleared (showFmt's
       way back) */
    tabCarriedTo=transient?t:'';
    /* the Story strip is Animation's: a tab chosen for other work shuts it
       rather than leaving it over the slide. Object stays with it, for
       editing the slide at a stop (56-story.js). */
    if(!transient&&t!=='animation'&&t!=='object'
       &&typeof storyOpen==='function'&&storyOpen()) storyShow(false);
    var hadShelf=!!rbnShelfFor;
    rbnTileLines();   /* a name changed since: its tile's two lines */
    applyTab();
    /* the shelf belongs to a group on the tab just left */
    rbnShelfSync();
    /* the row's content just changed wholesale, so its column counts and
       its density both have to be judged again */
    syncRibbonGroups();
    /* the shelf closes with its tab and comes back with it
       (rbnShelfRestore, from the refit above). Either way the bar's
       height changes, so refit as clicks do, or the slide sits under a bar
       that grew 65px */
    if(hadShelf!==!!rbnShelfFor) rbnShelfRefit();
  }
  /* A control of the ribbon come or gone: its row laid out again now if
     its tab is the one on screen. Another tab lays itself out when it is
     opened (setTab), and laying out a row nobody sees moved the page
     under a zoom in progress. */
  function rbnRegroupFor(el){
    var g=el&&el.closest&&el.closest('.rbn-grp[data-tab]');
    if(g&&typeof activeTab==='function'&&g.dataset.tab!==activeTab()) return;
    if(typeof syncRibbonGroups==='function') syncRibbonGroups();
    if(typeof scheduleRibbonFit==='function') scheduleRibbonFit();
  }
  /* ---- Folding the tools away ----
     The ribbon can be folded to give the page more room. The tab strip
     always stays: it is one button high and is how the tools are brought
     back. */
  var FOLDKEY2='jv-deck-fold:';
  /* ---- Auto-hide ----
     The document view's presentations panel has an auto-hide option
     (#pr-auto / initRailAuto, app.js): opt-in, remembered, and the surface
     slides away and returns when the pointer reaches its edge;
     `aria-pressed` means auto-hide is on. The editor's slide column and
     ribbon behave the same way, with the same words and aria. Keys follow
     this file's convention (SCOPE-keyed through lsGet/lsSet), not app.js's.
     Declarations only: initFilmAuto/initRibbonAuto are called from the
     boot sequence in 99-boot.js, never from here. */
  var FILMAUTOKEY='jv-deck-filmauto:',RBNAUTOKEY='jv-deck-rbnauto:';
  var filmAuto=false,rbnAuto=false;
  function filmAutoOn(){return filmAuto;}
  function setFilmSide(right){
    deckEl.classList.toggle('film-right',!!right);
    lsSet('jv-film-side',right?'right':'left');
    applyZoom();fitEditRibbon();
  }
  function setFilmAuto(on){
    filmAuto=!!on;
    deckEl.classList.toggle('film-auto',filmAuto);
    if(!filmAuto) deckEl.classList.remove('film-peek');
    lsSet(FILMAUTOKEY+SCOPE,filmAuto?'1':'0');
    /* the stage just changed width, and the ribbon just stopped (or
       started) sharing the row with a column */
    applyZoom();
    fitEditRibbon();
  }
  function initFilmAuto(){
    deckEl.classList.toggle('film-right',lsGet('jv-film-side')==='right');
    document.addEventListener('mousemove',function(e){
      if(!filmAuto||mode!=='edit'||deckEl.hidden) return;
      var col=$('#deck-create');
      var peek=deckEl.classList.contains('film-peek');
      var right=deckEl.classList.contains('film-right');
      var edge=deckEl.getBoundingClientRect();
      if(!peek){
        if(right?e.clientX>=edge.right-4:e.clientX<=edge.left+4)
          deckEl.classList.add('film-peek');
        return;
      }
      if(!col) return;
      /* the same 40px margin the present bar leaves, so the column does
         not vanish the instant you aim at a control near its edge */
      var cr=col.getBoundingClientRect();
      if(right?e.clientX<cr.left-40:e.clientX>cr.right+40)
        deckEl.classList.remove('film-peek');
    });
  }
  function setRibbonAuto(on){
    rbnAuto=!!on;
    /* one bar, one state: an explicit fold and an auto-hide both claim to
       hide it, so turning auto on clears the fold rather than stacking
       two hidden states the user has to undo twice */
    if(rbnAuto&&ribbonFolded()) setRibbonFold(false);
    deckEl.classList.toggle('rbn-auto',rbnAuto);
    if(!rbnAuto) deckEl.classList.remove('rbn-peek');
    /* the View tile and the button beside the fold are one switch */
    ['#rbn-auto','#rbn-auto-top'].forEach(function(id){
      var b=$(id);
      if(!b) return;
      b.setAttribute('aria-pressed',rbnAuto?'true':'false');
      /* the title says what clicking will do, the way #pb-auto's does */
      b.title=rbnAuto
        ?'Auto-hide is on. Click to keep the tools in place'
        :'Hide the ribbon until you point at the tabs';
    });
    lsSet(RBNAUTOKEY+SCOPE,rbnAuto?'1':'0');
    applyZoom();            /* the stage just changed height */
  }
  /* an open menu that belongs to the bar: opened from a button in it, or
     one of its own menus, or from inside those (the overlay stack keeps
     the outer one while a child is up) */
  function ribbonMenuOpen(bar){
    return overlayStack.some(function(o){
      return (o.btn&&bar.contains(o.btn))||bar.contains(o.menu);});
  }
  function initRibbonAuto(){
    var b=$('#rbn-auto');
    if(b) b.addEventListener('click',function(){setRibbonAuto(!rbnAuto);});
    var bt=$('#rbn-auto-top');
    if(bt) bt.addEventListener('click',function(){setRibbonAuto(!rbnAuto);});
    document.addEventListener('mousemove',function(e){
      if(!rbnAuto||mode!=='edit'||deckEl.hidden) return;
      /* an explicit fold beats a peek -- the same precedence the CSS
         states with :not(.rbn-fold) */
      if(ribbonFolded()) return;
      var strip=$('#rbn-tabs'),bar=$('#edit-tools');
      if(!strip) return;
      var peek=deckEl.classList.contains('rbn-peek');
      var s=strip.getBoundingClientRect();
      if(e.clientY>=s.top-4&&e.clientY<=s.bottom+4
         &&e.clientX>=s.left&&e.clientX<=s.right){
        if(!peek) deckEl.classList.add('rbn-peek');
        return;
      }
      if(!peek||!bar) return;
      /* the bar stays while a menu it opened is open: a dropdown's lower
         rows hang more than 40px below the bar, so it would roll up
         mid-pick and take the menu with it */
      if(ribbonMenuOpen(bar)) return;
      var r=bar.getBoundingClientRect();
      if(e.clientY<s.top-40||e.clientY>r.bottom+40
         ||e.clientX<r.left-40||e.clientX>r.right+40)
        deckEl.classList.remove('rbn-peek');
    });
  }
  /* ---- Compact ribbon ----
     One class on the deck, .rbn-dense, restates the height tokens
     (deck.css): 24px buttons, 50px tiles, a shorter title row and tab row.
     No word, icon or control is removed. It is on by default wherever the
     page is not the app (the web build and an exported page) and off in
     the app. A choice made with View > Compact is remembered unscoped,
     like the ribbon layout, since it is about the screen and not the
     deck. The class is in the fit's key (ribbonFitInput reads the deck's
     classes), so a switch re-fits from scratch. */
  var RBNDENSE_KEY='jv-ribbon-density';
  function ribbonDenseWanted(){
    var v=lsGet(RBNDENSE_KEY);
    if(v==='compact') return true;
    if(v==='comfortable') return false;
    return APP.mode!=='app';
  }
  function applyRibbonDense(on){
    deckEl.classList.toggle('rbn-dense',!!on);
    var b=$('#vw-compact');
    if(b) b.setAttribute('aria-pressed',on?'true':'false');
  }
  function setRibbonDense(on){
    applyRibbonDense(on);
    lsSet(RBNDENSE_KEY,on?'compact':'comfortable');
    fitQat();
    fitEditRibbon();
    applyZoom();            /* the stage just changed height */
  }
  /* boot: the class before anything is drawn (no geometry is read) */
  function initRibbonDense(){
    applyRibbonDense(ribbonDenseWanted());
    var b=$('#vw-compact');
    if(b) b.addEventListener('click',function(){
      setRibbonDense(!deckEl.classList.contains('rbn-dense'));});
  }
  /* the keyboard's half of showing a group's name. The group holding
     keyboard focus wears .rbn-kbd, and deck.css shows its name. A mouse
     press focuses its button too, so the test is :focus-visible, or every
     click would leave a name over the slide. It is a class set by script,
     not :has(:focus-visible), because a descendant :has() on the bar is
     re-evaluated after every change inside it (tests/test_style_recalc.py). */
  function initRibbonNames(){
    var bar=$('#edit-tools');
    if(!bar) return;
    var on=null;
    function mark(g){
      if(on===g) return;
      if(on) on.classList.remove('rbn-kbd');
      on=g;
      if(g) g.classList.add('rbn-kbd');
    }
    bar.addEventListener('focusin',function(e){
      var t=e.target,kb=false;
      try{kb=t.matches(':focus-visible');}catch(err){}
      mark(kb&&t.closest?t.closest('.rbn-grp'):null);
    });
    bar.addEventListener('focusout',function(e){
      if(!e.relatedTarget||!bar.contains(e.relatedTarget)) mark(null);
    });
  }
  /* how the slide column lists its slides, and how wide it is. Both are
     preferences about the tool, not the deck (sending a presentation must
     not send your column width), so they live in localStorage beside the
     ribbon fold and not on `pres`. Keyed on SCOPE, which is declared
     further down this file: reading it at var-declaration time would file
     every preference under the literal string "undefined". */
  var FILMKEY='jv-deck-film:',FILMWKEY='jv-deck-filmw:';
  var FILM_VIEWS=[['thumb','Thumbnails'],
    ['head','Headings'],
    ['both','Thumbnails and headings'],
    /* not a strip mode, but the same question of how to view the deck, so
       it is the same menu */
    ['overview','Overview map'],
    /* the talk as its sections and the presentations linked in */
    ['parts','Contents']];
  var filmView=null;
  function filmMode(){
    if(filmView===null){
      var v=lsGet(FILMKEY+SCOPE);
      filmView=(v==='head'||v==='both')?v:'thumb';
    }
    return filmView;
  }
  function ribbonFolded(){
    return deckEl.classList.contains('rbn-fold');
  }
  function setRibbonFold(on){
    /* A chooser that previews a hidden ribbon has lost the thing it is
       choosing; it would also measure the folded bar at zero on resize. */
    if(on&&typeof rbnGalleryClose==='function') rbnGalleryClose();
    deckEl.classList.toggle('rbn-fold',!!on);
    var b=$('#rbn-fold');
    if(b){
      b.setAttribute('aria-pressed',on?'true':'false');
      b.innerHTML=on?'&#9662;':'&#9652;';
      b.title=on
        ?'Show the tools again (Ctrl+F1)'
        :'Hide the tools (Ctrl+F1). Click a tab to bring them back';
    }
    lsSet(FOLDKEY2+SCOPE,on?'1':'0');
    /* the stage just changed height, so the page has to be re-fitted */
    applyZoom();
    if(!on) fitEditRibbon();
  }
  /* delegated, not wired per button. A ribbon layout rebuilds this strip,
     so per-button listeners would only work on the buttons in the markup
     at boot. */
  (function(){
    var strip=$('#rbn-tabs'); if(!strip) return;
    function tabOf(e){
      var t=e.target;
      return (t&&t.closest)?t.closest('.rbn-tab'):null;
    }
    strip.addEventListener('click',function(e){
      var b=tabOf(e); if(!b||!strip.contains(b)) return;
      /* clicking the tab the selection switched to chooses it */
      tabCarriedTo='';
      /* a click on the tab you are already on, while folded, is a request
         for the tools back - not a no-op */
      if(ribbonFolded()){setRibbonFold(false);setTab(b.dataset.tab);return;}
      setTab(b.dataset.tab);
    });
    /* double-click toggles, the way PowerPoint has trained everyone */
    strip.addEventListener('dblclick',function(e){
      var b=tabOf(e); if(!b||!strip.contains(b)) return;
      e.preventDefault();setRibbonFold(!ribbonFolded());
    });
  })();
  (function(){
    var f=$('#rbn-fold');
    if(f) f.addEventListener('click',function(){
      setRibbonFold(!ribbonFolded());});
  })();
  /* ---- Fitting the row ----
     The fit has three parts, and only the last measures:
     - What goes in (ribbonFitInput): what the fit is given, never what it
       did. That is each group's controls, words and visibility (its fold
       button left out, since that belongs to the fit), kept on the group
       until a MutationObserver reports a change; which groups are on the
       row; the page's classes less the rungs; and the width's bracket (the
       ERCW rungs and the 1600px type step), not the width itself.
     - What each state needs: a set of rungs and folded groups is a state,
       and the row's length in that state depends on the content, not the
       window (every group is flex:none). A state is measured once per
       input, as how far its last group reaches, which answers "does it
       fit?" at any width in the bracket. A width within two pixels of the
       answer is measured rather than guessed.
     - The climb (ribbonFitClimb): the ladder (spacing rungs, the View
       fold, folding from the right, the never-fold groups last, the
       give-back) asked of states instead of the screen. The row is changed
       only to measure a state and once at the end; a fit that ends where
       the row already is writes nothing.
     Results decided without measuring are checked after the frame paints
     (ribbonFitVerify): a row that did not come out as predicted is
     forgotten and fitted again by measuring. */
  var ribbonW=null;
  /* what the fit itself writes on a group, a fold button or the bar. Never
     a reason to fit again, and never part of what goes in. rbn-kbd moves
     nothing either: it only shows a group's name */
  var RBN_FIT_OUT={'rbn-folded':1,'rbn-shelved':1,'rbn-fit':1,'rbn-odd':1,
    'has-val':1,'shelf-open':1,'fmt-open':1,'rbn-kbd':1,'rbn-grow':1,
    'rbn-lone':1};   /* sizeRibbonGroups writes it before the fit */
  function ribbonOutCls(c){return RBN_FIT_OUT[c]===1;}
  function ribbonRungCls(c){return c.indexOf('erc')===0;}
  /* the auto-hides' peeks follow the pointer and move nothing in the bar;
     tab-animation shows the slide's build numbers (its one rule) and comes
     and goes with the Animation tab, which the groups on the row say */
  function ribbonDeckVolatile(c){
    return ribbonRungCls(c)||c==='film-peek'||c==='rbn-peek'
      ||c==='tab-animation'||c==='parked';
  }
  /* the editor's own state on the page: the document behind moved aside
     or covered, its rail and top bar restyled (deck.css, app.css), and
     nothing in the bar. It is left out of the key so that a fit made while
     the editor is parked (Make slides fits it while its dialog
     is up) is the one found when the editor is shown. .parked, above, only
     moves the editor off the page and skips its drawing.
     deck-menu-open is there while a menu is open (overlaySync) and only
     hides the Files pane's tab. In the key it would make the first fit
     under an open menu a new one, and a new fit unfolds the groups to
     measure them, which closes the menu in use. */
  function ribbonBodyVolatile(c){
    return c==='creating-docs'||c==='slide-editing'||c==='deck-open'
      ||c==='deck-menu-open';
  }
  function ribbonClsLess(v,drop){
    var t=String(v||'').split(/\s+/),o=[];
    for(var i=0;i<t.length;i++) if(t[i]&&!drop(t[i])) o.push(t[i]);
    return o.join(' ');
  }
  /* whose change it is: the group a node sits in, or the group whose row
     is on the shelf. null means the bar's own holders, whose `hidden` is
     read live at every fit. */
  function ribbonSigOwner(el){
    if(!el||!el.closest) return null;
    var g=el.closest('.rbn-grp');
    if(g) return g;
    if(rbnShelfFor&&el.closest('#rbn-shelf-body')) return rbnShelfFor;
    return null;
  }
  var ribbonSigObs=null,ribbonSigBar=null,ribbonSigAll=true;
  /* something on the bar moved since the last fit (a click in a
     dropdown's pop-up, a button's label read again), whether or not it is
     part of what goes in. A fit that finds the row already right still
     closes pop-ups (ribbonFitClosePops). */
  var ribbonBarStir=false;
  /* the class changes the fit's key reacts to: a control becoming or
     ceasing to be a group, a cell, a strip or put away */
  var RBN_STIR_CLS=['rbn-grp','rbn-cell','strip-frame','rbn-hid'];
  function ribbonClsStir(a,b){
    var x=' '+String(a||'')+' ',y=' '+String(b||'')+' ';
    for(var i=0;i<RBN_STIR_CLS.length;i++){
      var c=' '+RBN_STIR_CLS[i]+' ';
      if((x.indexOf(c)>=0)!==(y.indexOf(c)>=0)) return true;
    }
    return false;
  }
  function ribbonSigSeen(recs){
    for(var i=0;i<recs.length;i++){
      var r=recs[i],t=r.target;
      var el=(t&&t.nodeType===1)?t:(t&&t.parentNode);
      if(r.type!=='attributes') ribbonBarStir=true;
      else {
        var k=r.attributeName,now=t.getAttribute(k);
        if(now===r.oldValue) continue;
        if(k!=='class'||ribbonClsStir(now,r.oldValue)) ribbonBarStir=true;
        if(k==='class'&&ribbonClsLess(now,ribbonOutCls)
           ===ribbonClsLess(r.oldValue,ribbonOutCls)) continue;
      }
      /* the door and the words on it are the fit's own */
      if(el&&el.closest&&el.closest('.rbn-foldbtn')) continue;
      var g=ribbonSigOwner(el);
      if(g){
        /* whether a group is on the row at all is read live, every fit */
        if(!(r.type==='attributes'&&t===g
             &&(r.attributeName==='hidden'||r.attributeName==='data-off')))
          g._rbnSig=null;
        continue;
      }
      if(r.type==='attributes') continue;
      if(el&&el.closest&&el.closest('#rbn-shelf')) continue;
      /* something outside every group: read them all again */
      ribbonSigAll=true;
    }
  }
  function ribbonSigWatch(bar){
    if(ribbonSigBar===bar) return;
    if(ribbonSigObs) ribbonSigObs.disconnect();
    ribbonSigObs=null;ribbonSigBar=bar;ribbonSigAll=true;
    if(window.MutationObserver){
      ribbonSigObs=new MutationObserver(ribbonSigSeen);
      ribbonSigObs.observe(bar,{subtree:true,childList:true,
        characterData:true,characterDataOldValue:true,
        attributes:true,attributeOldValue:true,
        attributeFilter:['id','hidden','data-off','class','data-say']});
    }
  }
  /* a group's row, wherever it is: in place, in its door, or on the shelf */
  function ribbonGroupRow(g){
    for(var c=g.firstElementChild;c;c=c.nextElementSibling)
      if(c.classList.contains('rbn-row')) return c;
    return rbnFoldRow(g);
  }
  /* one group's share of what goes in, kept on the group until the
     observer says it changed: its row and label, never its fold button.
     The View fold is the fit's too: while it is down, the controls it hid
     are read as they were before it (viewWasHidden), which is how the fit
     gives them back. Interned, so a key holds a number per group and not
     its words. */
  var RBN_SIG_SEL='.rbn-cell,.strip-frame,[hidden],[data-off],.rbn-hid,[data-say]';
  var RBN_VIEW_SEL=null,ribbonSigIds=new Map(),ribbonSigNext=0;
  /* the controls the View fold hides, and its door */
  function ribbonViewSel(){
    if(RBN_VIEW_SEL===null) RBN_VIEW_SEL=VIEW_FOLD.map(function(p){
      return '#'+p[0];}).join(',')+',#vw-morewrap';
    return RBN_VIEW_SEL;
  }
  /* A control's dropdown is not part of the row. A menu (.sh-menu) floats
     over the page, so nothing in it changes what the row needs; reading it
     into the key would refit the row on every change, and a fit folds and
     unfolds groups to measure them. Exception: a dropdown laid flat in the
     row (.opt-drop[data-flat], display:contents, e.g. Source's menu) is
     the row, because showFmt renames and shows its buttons per figure. A
     pop-up (.rbn-foldmenu) holds the row and is never inside it. */
  function ribbonFloats(m){
    return !(m.closest&&m.closest('.opt-drop[data-flat]'));
  }
  function ribbonInMenu(el,n){
    var m=el.closest?el.closest('.sh-menu'):null;
    return !!m&&m!==n&&n.contains(m)&&ribbonFloats(m);
  }
  function ribbonSigText(n){
    if(!n.querySelector('.sh-menu')) return n.textContent;
    var t='',w=document.createTreeWalker(n,
      NodeFilter.SHOW_ELEMENT|NodeFilter.SHOW_TEXT,{acceptNode:function(x){
        return (x.nodeType===1&&x!==n&&x.classList.contains('sh-menu')
          &&ribbonFloats(x))
          ?NodeFilter.FILTER_REJECT:NodeFilter.FILTER_ACCEPT;}});
    for(var x=w.nextNode();x;x=w.nextNode()) if(x.nodeType===3) t+=x.nodeValue;
    return t;
  }
  function ribbonGroupSig(g){
    if(g._rbnSig!=null) return g._rbnSigId;
    var row=ribbonGroupRow(g),nodes=row?[row]:[];
    for(var c=g.firstElementChild;c;c=c.nextElementSibling)
      if(c!==row&&!c.classList.contains('rbn-foldwrap')) nodes.push(c);
    var sel=viewFolded?RBN_SIG_SEL+','+ribbonViewSel():RBN_SIG_SEL;
    var parts=[ribbonClsLess(g.className,ribbonOutCls),
      g.getAttribute('data-tab'),g.getAttribute('data-say'),
      g.getAttribute('data-fold-ic'),g.nextElementSibling?'':'last'];
    for(var i=0;i<nodes.length;i++){
      var n=nodes[i];
      parts.push(ribbonSigText(n));
      var els=[].slice.call(n.querySelectorAll(sel));
      if(n.matches(sel)) els.unshift(n);
      for(var j=0;j<els.length;j++){
        var el=els[j],cl=el.classList,hid=el.hidden;
        if(ribbonInMenu(el,n)) continue;
        if(viewFolded&&el.id){
          if(el.id==='vw-morewrap') hid=true;
          else if(viewWasHidden&&Object.prototype.hasOwnProperty.call(
            viewWasHidden,el.id)) hid=!!viewWasHidden[el.id];
        }
        var off=el.getAttribute('data-off'),say=el.getAttribute('data-say');
        var hc=cl.contains('rbn-hid');
        if(!hid&&off===null&&say===null&&!hc&&!cl.contains('rbn-cell')
           &&!cl.contains('strip-frame')) continue;
        parts.push(el.id+'|'+hid+'|'+off+'|'+hc+'|'+say);
      }
    }
    var s=parts.join('\u0001'),id=ribbonSigIds.get(s);
    if(id===undefined){
      /* a long session's worth of distinct groups: start the table over,
         and the memory keyed by it. A number is never given out twice,
         so a group still holding an old one can never be taken for
         another. */
      if(ribbonSigIds.size>=1500){ribbonSigIds.clear();ribbonFitMemo.clear();}
      id=++ribbonSigNext;ribbonSigIds.set(s,id);
    }
    g._rbnSig=s;g._rbnSigId=id;
    return id;
  }
  /* on the row: neither the group nor anything holding it is hidden or
     off its tab (the selection's groups sit in .et-fmt, hidden whole) */
  function ribbonGrpShown(g,bar){
    for(var n=g;n&&n!==bar;n=n.parentNode)
      if(n.hidden||(n.nodeType===1&&n.hasAttribute('data-off'))) return false;
    return true;
  }
  /* what goes in, as a key, with the groups it read. The key stops short
     of the width, which ribbonFitRun puts in front of it. */
  function ribbonFitInput(bar,head){
    ribbonSigWatch(bar);
    /* the View fold stays down. A control it hid that something showed
       again meanwhile (applyPage un-hides Slides/Versions on every slide
       it draws) would go back behind the fold on the next fit, opening and
       refolding View each time. A fit that keeps the fold where it is must
       put the control back itself, or the control sits in the folded row
       and syncRibbonGroups judges its group by it. */
    if(viewFolded){
      var vfix=[];
      VIEW_FOLD.forEach(function(p){
        var b=document.getElementById(p[0]);
        if(!b||b.hidden) return;
        b.hidden=true;
        var g=b.closest('.rbn-grp');
        if(g&&vfix.indexOf(g)<0) vfix.push(g);
      });
      if(vfix.length) sizeRibbonGroups(vfix);
    }
    if(ribbonSigObs) ribbonSigSeen(ribbonSigObs.takeRecords());
    else ribbonSigAll=true;
    var gs=$$('.rbn-grp',bar);
    if(ribbonSigAll){
      gs.forEach(function(g){g._rbnSig=null;});
      ribbonSigAll=!ribbonSigObs;
    }
    var W=head.w;
    var parts=[document.documentElement.className,
      ribbonClsLess(document.body.className,ribbonBodyVolatile),
      ribbonClsLess(deckEl.className,ribbonDeckVolatile),head.font,head.big,
      window.devicePixelRatio||1,
      ERCW.map(function(r){return W<r[1]?1:0;}).join('')];
    var shown=[],idx=new Map(),calc=new Map();
    gs.forEach(function(g,i){
      idx.set(g,i);
      if(!ribbonGrpShown(g,bar)) return;
      shown.push(g);
      var p=i+':'+ribbonGroupSig(g);
      /* a chooser is a dropdown button at every width, as wide as the
         choice it shows */
      if(g.classList.contains('rbn-compact')){
        var c=rbnReadoutCalc(g);calc.set(g,c);p+=':'+c.fin;
      }
      parts.push(p);
    });
    /* the group an armed tool was picked from (its tile is pressed) keeps
       its row while the tool is armed, so it is part of what is fitted */
    var armed=null;
    if(tool&&tool!=='select') shown.some(function(g){
      if(!g.querySelector('[data-tool][aria-pressed="true"],'
         +'.shape-tile.on,.tx-tile.on')) return false;
      armed=g;return true;
    });
    parts.push('armed:'+(armed?idx.get(armed):''));
    return {key:parts.join('\n'),gs:gs,shown:shown,idx:idx,calc:calc,
      armed:armed};
  }
  /* what can move the bar's width: the classes and inline styles of the
     page, the deck and the bar, less what only rearranges the inside of
     the bar (the rungs, the shelf, the selection's styling hook) */
  function ribbonHeadSig(bar){
    var de=document.documentElement,b=document.body;
    return [de.className,de.getAttribute('style'),b.getAttribute('style'),
      ribbonClsLess(deckEl.className,ribbonDeckVolatile),
      deckEl.getAttribute('style'),deckEl.hidden,
      ribbonClsLess(bar.className,ribbonOutCls),bar.getAttribute('style'),
      bar.hidden].join('|');
  }
  /* the width and the type, read for real only when something that could
     move them has happened: the bar's ResizeObserver and the window's
     resize clear it, and the signature above is checked every time */
  function ribbonFitHead(bar,fresh){
    var sig=ribbonHeadSig(bar);
    if(!fresh&&ribbonW&&ribbonW.bar===bar&&ribbonW.sig===sig) return ribbonW;
    var w=bar.clientWidth;
    var h={bar:bar,sig:sig,w:w,font:window.getComputedStyle(bar).font,
      big:!!(window.matchMedia&&window.matchMedia('(min-width:1600px)').matches)};
    /* a bar with no width (a hidden deck) is never the one trusted */
    ribbonW=(window.ResizeObserver&&w)?h:null;
    return h;
  }
  var ribbonFitFrame=null,qatFitFrame=null,guidesFitFrame=null;
  function scheduleRibbonFit(){
    if(ribbonFitFrame!=null) return;
    ribbonFitFrame=requestAnimationFrame(function(){ribbonFitFrame=null;
      if(!deckEl.hidden){fitEditRibbon();applyZoom();}
    });
  }
  function scheduleQatFit(){
    if(qatFitFrame!=null) return;
    qatFitFrame=requestAnimationFrame(function(){qatFitFrame=null;
      if(!deckEl.hidden) fitQat();
    });
  }
  function scheduleGuidesFit(){
    if(guidesFitFrame!=null) return;
    guidesFitFrame=requestAnimationFrame(function(){guidesFitFrame=null;
      if(!deckEl.hidden) syncGuides();
    });
  }
  /* One fit per mode switch. Opening the editor would otherwise fit the
     ribbon six times (fold restore, showFmt, setTool, the group pass, the
     side layout), each against a bar the next step is about to change.
     While setUIMode holds the fit it is only noted, and the switch fits
     once when every control it shows or hides is in place
     (ribbonFitRelease), before the slide is fitted under the bar. */
  var ribbonFitHold=false,ribbonFitOwed=false;
  function ribbonFitRelease(){
    ribbonFitHold=false;
    if(ribbonFitLater) ribbonFitShow();
    if(!ribbonFitOwed) return;
    ribbonFitOwed=false;
    fitEditRibbon();
  }
  /* ---- Slide first, ribbon a frame later ----
     The ribbon's first fit of a session forces the editor's first layout
     and then climbs its rungs, which dominates the first deck open. On a
     light open whose ribbon has never been fitted, the hold setUIMode puts
     on the fit is kept past the switch, the slide is drawn and painted,
     and the fit runs in its own task after that frame. Until then the
     bar's controls are hidden (rbn-unfit), so an unfitted row is never
     seen cut at the window's edge. The bar's height is a token
     (--rbn-bar-h), so the stage is the same size either way and the slide
     does not move. */
  var ribbonFitLater=false;
  function ribbonFitAfterFrame(){
    var bar=$('#edit-tools');
    if(!bar){ribbonFitRelease();return;}
    ribbonFitLater=true;ribbonFitHold=true;ribbonFitOwed=true;
    bar.classList.add('rbn-unfit');
    requestAnimationFrame(function(){setTimeout(function(){
      /* another switch since has fitted it already: only show it */
      if(ribbonFitLater) ribbonFitRelease();
    },0);});
  }
  function ribbonFitShow(){
    ribbonFitLater=false;
    var bar=$('#edit-tools');
    if(bar) bar.classList.remove('rbn-unfit');
  }
  function fitEditRibbon(){
    if(ribbonFitHold){ribbonFitOwed=true;return;}
    var bar=$('#edit-tools');
    if(!bar||bar.hidden||mode!=='edit') return;
    /* a folded bar has no width to measure: scrollWidth would read 0 and
       the ladder would climb every rung for nothing */
    if(deckEl.classList.contains('rbn-fold')) return;
    /* a width taken on trust that the row turns out not to have (the bar
       moved before its ResizeObserver said so) is read again, once */
    if(!ribbonFitRun(bar,false)) ribbonFitRun(bar,true);
  }
  var ribbonFitLast=null;
  var ribbonFitStats={fits:0,measured:0,guessed:0,verified:0,refit:0,late:0};
  function ribbonFitRun(bar,fresh){
    var head=ribbonFitHead(bar,fresh),W=head.w;
    if(!W) return true;
    var inp=ribbonFitInput(bar,head);
    var side=deckEl.classList.contains('rbn-side');
    var key=W+'\n'+(side?'side':'row')+'\n'+inp.key;
    /* nothing that goes into the fit has changed, and the row is still
       as the last fit left it */
    if(bar._fitKey===key&&ribbonFitIntact(bar,inp)){
      if(ribbonBarStir){ribbonBarStir=false;ribbonFitClosePops(bar);}
      return true;
    }
    ribbonFitStats.fits++;
    var ctx={bar:bar,W:W,gs:inp.gs,shown:inp.shown,idx:inp.idx,
      calc:inp.calc,armed:inp.armed,fam:null,measured:0,guessed:0,
      stale:false};
    ctx.calcOf=function(g){
      var c=ctx.calc.get(g);
      if(!c){c=rbnReadoutCalc(g);ctx.calc.set(g,c);}
      return c;
    };
    ctx.readout=function(g){return ctx.calcOf(g).fin;};
    ribbonGrowClear(bar);
    ribbonFitPrepare(ctx);
    var cl=deckEl.classList,fin,finOver=false;
    if(side){
      /* a column is not short of width and has no rungs at all -- leaving
         one stamped on would shrink the rail's type for no reason */
      fin=ribbonFitBase();
      ERCW.forEach(function(r){if(cl.contains(r[0])) cl.remove(r[0]);});
      ribbonFitApply(fin,ctx,true);
    } else {
      /* the constant half's rungs are a pure function of the width */
      ERCW.forEach(function(r){
        var on=W<r[1]; if(cl.contains(r[0])!==on) cl.toggle(r[0],on);});
      ctx.fam=ribbonFitFamily(inp.key);
      ctx.r={};
      /* what is already known about a state, without measuring it */
      ctx.peek=function(st){
        var m=ctx.fam.m.get(ribbonStateSig(st,ctx));
        var d=m?ribbonFitDecide(m,W,ctx.fam):null;
        if(d!==null){ctx.guessed++;ribbonFitStats.guessed++;}
        return d;
      };
      ctx.over=function(st,quiet){
        if(ctx.stale) return false;
        var sig=ribbonStateSig(st,ctx),m=ctx.fam.m.get(sig),r=null;
        var d=m?ribbonFitDecide(m,W,ctx.fam):null;
        if(m) r=m.r;
        /* a fold state never measured: the row it makes is the row of one
           that was, less each newly folded group's width and plus its
           door's (ribbonFitPredict) */
        if(d===null&&st.F.length&&!ctx.fam.exact){
          r=ribbonFitPredict(st,ctx);
          if(r===null&&ribbonFitDoors(st,ctx)) r=ribbonFitPredict(st,ctx);
          if(ctx.stale) return false;
          d=(r===null)?null:ribbonFitDecideR(r,W);
        }
        if(d===null){
          ribbonFitApply(st,ctx,false);
          m=ribbonFitMeasure(ctx,st);
          if(m.cw!==W){ctx.stale=true;return false;}
          ctx.fam.m.set(sig,m);
          d=ribbonFitDecide(m,W,ctx.fam);r=m.r;
        } else if(!quiet){ctx.guessed++;ribbonFitStats.guessed++;}
        ctx.r[sig]=r;
        return d;
      };
      fin=ribbonFitClimb(ctx);
      /* the answer was asked about on the way up: this is a look-up */
      finOver=ctx.over(fin,true);
      if(ctx.stale){ribbonW=null;bar._fitKey=null;ribbonFitLast=null;return false;}
      ribbonFitApply(fin,ctx,false);
    }
    ribbonFitFinish(fin,ctx);
    if(!side) ribbonGrow(ctx,fin);
    /* a window too narrow for the tightest row: the row slides, so its
       last buttons can be reached. Every group is folded by then, and the
       fold menus are fixed to the window, so the scroll box cuts none. */
    bar.classList.toggle('rbn-slides',!side&&finOver);
    bar._fitKey=key;
    ribbonFitLast={bar:bar,rungs:ribbonFitRungsOn(),view:viewFolded,
      F:fin.F.slice(),over:finOver};
    /* the fit's own changes -- doors built, rows moved, View folded -- are
       what it did, and never a reason to read what goes in again */
    if(ribbonSigObs) ribbonSigObs.takeRecords();
    ribbonBarStir=false;
    var fsig=side?'':ribbonStateSig(fin,ctx);
    ribbonFitVerifyLater(side?null:{key:key,input:inp.key,W:W,
      fam:ctx.fam,fin:fin,idx:ctx.idx,sig:fsig,r:ctx.r[fsig],
      over:finOver,check:ctx.guessed>0});
    return true;
  }
  /* A row that slides follows the wheel: the ribbon (.rbn-slides), the
     tab row (.rt-scroll) and the title row (.qat-scroll). The ribbon
     starts from its beginning on every tab, and the tab row keeps the open
     tab in sight. */
  function ribbonSlideBoot(){
    [['#edit-tools','rbn-slides'],['#rbn-tabs','rt-scroll'],
     ['#deck-qat','qat-scroll']].forEach(function(x){
      var row=$(x[0]); if(!row) return;
      row.addEventListener('wheel',function(e){
        /* (the open files' own strip has taken it) */
        if(e.defaultPrevented||!row.classList.contains(x[1])||e.ctrlKey
           ||Math.abs(e.deltaX)>Math.abs(e.deltaY)
           ||(e.target.closest&&e.target.closest('.sh-menu,.dc-menu')))
          return;
        e.preventDefault();
        row.scrollLeft+=e.deltaMode===1?e.deltaY*30:e.deltaY;
      },{passive:false});
    });
    var bar=$('#edit-tools'),strip=$('#rbn-tabs');
    document.addEventListener('sem:ribbon-tab',function(){
      if(bar) bar.scrollLeft=0;
      if(!strip||!strip.classList.contains('rt-scroll')) return;
      var t=strip.querySelector('.rbn-tab[aria-selected="true"]');
      if(t) t.scrollIntoView({block:'nearest',inline:'nearest'});
    });
  }
  function ribbonFitDecideR(r,W){
    if(r>=W+2.5) return true;
    if(r<=W+0.5) return false;
    return null;
  }
  function ribbonRungKey(st){
    return ''+st.nohint+st.erc+st.nostatus+st.tight;
  }
  /* Folds are arithmetic. Every group is its own flex:none item in one
     row, so folding a group changes the row by exactly that group's width
     less its fold button's width. A state's length is a state measured at
     the same rungs, less the width of each group it folds, plus each fold
     button's width, to the 1/64px the browser lays groups out in. Widths
     are kept per rung (an unfolded group's, and a fold button's for the
     choice it wears) from every measurement. null when one is not known. */
  function ribbonFitPredict(st,ctx){
    var fam=ctx.fam,rk=ribbonRungKey(st),list=fam.byRung.get(rk);
    if(!list) return null;
    var want=new Map();
    st.F.forEach(function(g){want.set(ctx.idx.get(g),g);});
    function door(i,g){return fam.d.get(rk+'|'+i+':'+ctx.readout(g));}
    for(var b=0;b<list.length;b++){
      var base=list[b],r=base.r,ok=!base.wrapped;
      want.forEach(function(g,i){
        if(!ok) return;
        var d=door(i,g);
        if(base.F.has(i)){
          /* folded in both: the door may be wearing another choice now */
          var was=fam.d.get(rk+'|'+i+':'+base.F.get(i));
          if(d===undefined||was===undefined) ok=false; else r+=d-was;
          return;
        }
        var u=fam.u.get(rk+'|'+i);
        if(u===undefined||d===undefined) ok=false; else r+=d-u;
      });
      base.F.forEach(function(said,i){
        if(!ok||want.has(i)) return;
        var u=fam.u.get(rk+'|'+i),was=fam.d.get(rk+'|'+i+':'+said);
        if(u===undefined||was===undefined) ok=false; else r+=u-was;
      });
      if(ok) return r;
    }
    return null;
  }
  /* Every fold button at once: the first fold the climb asks about at a
     set of rungs folds every group that could ever fold and measures them
     all in one layout, so the later folds and the give-back are
     arithmetic. Once per rung set. */
  function ribbonFitDoors(st,ctx){
    var fam=ctx.fam,rk=ribbonRungKey(st);
    if(fam.doors.has(rk)) return false;
    fam.doors.add(rk);
    /* never the group you are in: folding it moves its row into a menu
       and back, which drops the focus and ends a drag (the Opacity
       slider stopped after one step, and the arrow keys went on to nudge
       the selection) -- its door is measured if the climb ever asks */
    var act=document.activeElement;
    var all=ctx.shown.filter(function(g){
      if(g.classList.contains('rbn-compact')||!ribbonGroupRow(g)) return false;
      if(act&&act!==document.body&&g.contains(act)) return false;
      for(var k=0;k<RBN_NEVER_FOLD.length;k++)
        if(RBN_NEVER_FOLD[k]!=='rbn-nofold'&&g.classList.contains(RBN_NEVER_FOLD[k]))
          return false;
      return true;});
    if(!all.length) return false;
    var t={nohint:st.nohint,erc:st.erc,nostatus:st.nostatus,tight:st.tight,F:all};
    var sig=ribbonStateSig(t,ctx);
    if(fam.m.has(sig)) return false;
    ribbonFitApply(t,ctx,false);
    var m=ribbonFitMeasure(ctx,t);
    if(m.cw!==ctx.W){ctx.stale=true;return false;}
    fam.m.set(sig,m);
    return true;
  }
  function ribbonFitBase(){
    return {nohint:0,erc:0,nostatus:0,tight:0,F:[]};
  }
  function ribbonFitCopy(s){
    return {nohint:s.nohint,erc:s.erc,nostatus:s.nostatus,tight:s.tight,
      F:s.F.slice()};
  }
  function ribbonFitRungsOn(){
    var cl=deckEl.classList,s='';
    ['erc-nohint','erc1','erc2','erc3','erc-nostatus','erc-tight']
      .forEach(function(c){s+=cl.contains(c)?'1':'0';});
    return s;
  }
  /* the row is as the last fit left it: someone else (a layout, the
     shelf's own clicks) may have unfolded or folded a group since */
  function ribbonFitIntact(bar,inp){
    var L=ribbonFitLast;
    if(!L||L.bar!==bar||L.view!==viewFolded||L.rungs!==ribbonFitRungsOn())
      return false;
    for(var i=0;i<inp.shown.length;i++){
      var g=inp.shown[i];
      if(g.classList.contains('rbn-folded')
         !==(g.classList.contains('rbn-compact')||L.F.indexOf(g)>=0))
        return false;
    }
    return true;
  }
  /* The row as every fit starts it: choosers folded and wearing their
     choice, a removed chooser given its row back, the shelf's row back on
     the shelf, and every group whose controls changed counted again
     (sizeRibbonGroups). The width folds stay where they are: the answer
     moves only what differs from it. */
  function ribbonFitPrepare(ctx){
    if(rbnShelfFor) rbnShelfWant=rbnShelfFor;
    ctx.gs.forEach(function(g){
      if(!g.classList.contains('rbn-compact')) return;
      var f=g.classList.contains('rbn-folded');
      if(g.hidden){if(f) rbnUnfoldGroup(g);}
      else if(!f) rbnFoldGroup(g);
      /* the door wears the choice the key was made with (a pressed change
         is read onto it a frame later otherwise, rbnReadoutBoot) */
      else if(ctx.calc.has(g)) rbnFoldReadoutWrite(g,ctx.calc.get(g));
    });
    rbnShelfRestore();
    var size=[];
    ctx.gs.forEach(function(g){
      /* the View fold changes the count only of the groups it hides in */
      var want=(g._rbnSigId||0)
        +(viewFolded&&g.querySelector(ribbonViewSel())?'v':'');
      if(g._rbnSized!==want){size.push(g);g._rbnSized=want;}
    });
    if(size.length) sizeRibbonGroups(size);
  }
  /* bring the row to a state, touching only what differs. `all` unfolds
     every width fold, on the row or not (the side rail has none) */
  function ribbonFitApply(st,ctx,all){
    var cl=deckEl.classList;
    function rung(c,on){if(cl.contains(c)!==!!on) cl.toggle(c,!!on);}
    rung('erc-nohint',st.nohint);
    for(var i=0;i<ERC.length;i++) rung(ERC[i],i<st.erc);
    rung('erc-nostatus',st.nostatus);
    rung('erc-tight',st.tight);
    if(viewFolded!==!!st.tight){
      foldViewGroup(!!st.tight);
      /* sizeRibbonGroups counts the controls that are showing, and seven
         of them just stopped (or started) */
      var vg=[];
      ribbonViewSel().split(',').forEach(function(s){
        var el=document.querySelector(s),g=el&&el.closest('.rbn-grp');
        if(g&&vg.indexOf(g)<0) vg.push(g);
      });
      vg.forEach(function(g){g._rbnSized=(g._rbnSigId||0)+(viewFolded?'v':'');});
      if(vg.length) sizeRibbonGroups(vg);
    }
    (all?ctx.gs:ctx.shown).forEach(function(g){
      if(g.classList.contains('rbn-compact')) return;
      var want=st.F.indexOf(g)>=0,is=g.classList.contains('rbn-folded');
      if(is&&!want) rbnUnfoldGroup(g);
      else if(want&&!is) rbnFoldGroup(g);
      /* a door kept from before wears the choice it is measured by */
      else if(want&&ctx.calcOf) rbnFoldReadoutWrite(g,ctx.calcOf(g));
    });
  }
  /* the one place the row is measured: its width, what scrolled past it,
     a group on a second line, and how far the groups really reach, which
     is what a state needs at any width */
  function ribbonFitMeasure(ctx,st){
    var bar=ctx.bar,cw=bar.clientWidth,sw=bar.scrollWidth,fam=ctx.fam;
    var b=bar.getBoundingClientRect(),x0=b.left+bar.clientLeft;
    var top=null,wrapped=false,reach=0,lefts=fam.order?null:[];
    var rk=st?ribbonRungKey(st):null,F=new Map();
    ctx.shown.forEach(function(g){
      var r=g.getBoundingClientRect(),i=ctx.idx.get(g);
      if(lefts) lefts.push([r.left,i]);
      if(!r.width){
        /* a group that stands down altogether (.rbn-alignrow: Arrange
           keeps every one of its rows) has a fold button 0px wide, and is
           known as one, so a state that folds it is arithmetic like any
           other */
        if(rk!==null&&g.classList.contains('rbn-folded')
           &&!g.classList.contains('rbn-compact')){
          var said0=ctx.readout(g);
          F.set(i,said0);fam.d.set(rk+'|'+i+':'+said0,0);
        }
        return;
      }
      if(top===null) top=r.top;
      else if(Math.abs(r.top-top)>1) wrapped=true;
      if(r.right-x0>reach) reach=r.right-x0;
      /* each group's own width at these rungs, folded or not (the
         choosers are doors in every state, and need no keeping) */
      if(rk===null||g.classList.contains('rbn-compact')) return;
      if(g.classList.contains('rbn-folded')){
        var said=ctx.readout(g);
        F.set(i,said);fam.d.set(rk+'|'+i+':'+said,r.width);
      } else fam.u.set(rk+'|'+i,r.width);
    });
    /* the order the groups stand in on screen (flex `order` decides it):
       rightmost first to fold, leftmost first to be given back */
    if(lefts){
      lefts.sort(function(p,q){return p[0]-q[0];});
      fam.order=new Map();
      lefts.forEach(function(p,k){fam.order.set(p[1],k);});
    }
    /* what scrolled past is the row's length when it did. A reach that
       disagrees with it by more than rounding means something other than
       the groups is in the row, and this input is measured, never guessed */
    if(sw>cw+1&&Math.abs(sw-reach)>1.5) fam.exact=true;
    var m={cw:cw,sw:sw,r:reach,wrapped:wrapped,F:F};
    if(rk!==null){
      var list=fam.byRung.get(rk);
      if(!list) fam.byRung.set(rk,list=[]);
      list.push(m);
      ctx.measured++;ribbonFitStats.measured++;
    }
    return m;
  }
  /* Whether a state overflows at width W. Measured at this very width,
     the answer is scrollWidth past clientWidth+1, or a group on a second
     line. Measured at another width, the row's own length answers, but
     only where rounding cannot matter: within two pixels of the edge,
     after a wrap, or for a row with more than groups in it, the answer is
     null and the state is measured again. */
  function ribbonFitDecide(m,W,fam){
    if(m.cw===W) return m.wrapped||m.sw>W+1;
    if(m.wrapped||fam.exact) return null;
    if(m.r>=W+2.5) return true;
    if(m.r<=W+0.5) return false;
    return null;
  }
  /* a state's name: its rungs, and the groups it folds with the choice
     each door would wear -- a door is as wide as its words */
  function ribbonStateSig(st,ctx){
    var s=''+st.nohint+st.erc+st.nostatus+st.tight;
    if(!st.F.length) return s;
    return s+'|'+st.F.map(function(g){
      return ctx.idx.get(g)+':'+ctx.readout(g);}).sort().join('|');
  }
  /* The ladder, asked of states. Below the floor the row does not fit
     even flattened, and the only moves left (clip, scroll, wrap) are all
     forbidden. Standing the toolbar on its end has room, and the Side
     button does that. It is not done automatically, because a toolbar that
     moves by itself overrides a choice the user just made. The floor is
     about 959px, measured by squeezing the resting ribbon 10px at a time.
     Below it the remedy is Guides > Toolbar on the right, and
     rbnOverflowNotice says so once, after the frame. */
  var RBN_NEVER_FOLD=['rbn-fixed',
    /* Keep up to date never folds, so it stays visible */
    'rbn-sources',
    /* the Style system never folds */
    'rbn-stylesys',
    /* Lists are an editing primitive, not an infrequent option: keeping
       Paragraph open leaves List and Numbered direct targets when the
       ribbon is tight */
    'rbn-paragrp',
    /* a group that says so never folds (Build order and Whole slide on
       Animation) until the last resort below */
    'rbn-nofold',
    /* one tile folds into one tile, which gains nothing, and the check
       would wear a chevron for no reason */
    'rbn-check','rbn-cancel'];
  function ribbonFitClimb(ctx){
    var over=ctx.over,st=ribbonFitBase();
    var pos=function(g){
      var p=ctx.fam.order&&ctx.fam.order.get(ctx.idx.get(g));
      return p===undefined||p===null?-1:p;
    };
    var byLeft=function(list){
      return list.sort(function(x,y){return pos(x)-pos(y);});};
    var hasRow=function(g){return !!ribbonGroupRow(g);};
    /* The spacing rungs, in the order they are given up: the reminder
       text before any control tightens; the density rungs; then the save
       readout, which is informative where the hint is decorative but
       still goes before any control shrinks to its last rung or the row
       clips. The answer is the first of these that fits. Every rung only
       takes room away, so the first that fits is found by halving between
       what is known to run over and what is known to fit: after the row
       at rest, three measurements at most. */
    /* A group that is a shortcut stands down after the spacing rungs and
       before the save readout or any other group goes: Equal gaps, then
       Align, whose buttons Arrange keeps one click away (data-spare: the
       higher goes first). Each is a fold like any other (it stands down
       rather than becoming a fold button, deck.css), so the climb and the
       give-back treat it as one. */
    var spare=ctx.shown.filter(function(g){
      return g.classList.contains('rbn-alignrow')&&hasRow(g)
        &&!g.classList.contains('rbn-compact');});
    spare.sort(function(x,y){
      return (+y.getAttribute('data-spare')||0)-(+x.getAttribute('data-spare')||0);});
    var L=[];
    for(var k=0;k<6;k++) L.push({nohint:k>=1?1:0,erc:Math.max(0,Math.min(3,k-1)),
      nostatus:k>=5?1:0,tight:0,F:[]});
    for(k=0;k<spare.length;k++)
      L.splice(5+k,0,{nohint:1,erc:3,nostatus:0,tight:0,F:spare.slice(0,k+1)});
    if(spare.length) L[L.length-1].F=spare.slice();
    var lo=-1,hi=L.length;
    for(k=0;k<L.length;k++){
      var p=ctx.peek(L[k]);
      if(p===true&&k>lo) lo=k;
      if(p===false&&k<hi) hi=k;
    }
    if(lo<hi){
      /* the row at rest first: on most tabs at most widths it fits, and
         asking about a rung before it restyles the whole ribbon twice */
      if(lo<0&&hi>0){if(over(L[0])) lo=0; else hi=0;}
      while(hi-lo>1&&!ctx.stale){
        var mid=(lo+hi)>>1;
        if(over(L[mid])) lo=mid; else hi=mid;
      }
      st=ribbonFitCopy(L[Math.min(hi,L.length-1)]);
    } else {
      /* what is remembered disagrees with itself: ask in order, as the
         ladder always did */
      if(over(st)) st.nohint=1;
      for(var i=0;i<ERC.length;i++){
        if(ctx.stale||!over(st)) break;
        st.erc=i+1;
      }
      for(var si=0;si<spare.length&&over(st);si++) st.F=spare.slice(0,si+1);
      if(over(st)) st.nostatus=1;
    }
    /* still over after every rung: fold the one group that is not about
       the selection (foldViewGroup) rather than let the row clip. Where
       that group is the tab's first (Views, on View), the groups to its
       right go first, one at a time as on every tab; Views folds only
       when they all have */
    var viewLast=ctx.shown.some(function(g){
      return g.classList.contains('rbn-view');});
    if(!viewLast&&over(st)) st.tight=1;
    /* still over: fold the rightmost group into a button that opens its
       row, and repeat until it fits, as PowerPoint collapses a group on a
       narrow window. A rightmost group with no row to fold ends the
       folding. */
    var guard=0;
    while(!ctx.stale&&over(st)&&guard++<12){
      var cand=byLeft(ctx.shown.filter(function(g){
        if(g.classList.contains('rbn-compact')||st.F.indexOf(g)>=0) return false;
        /* the Drawing group's room never comes from the group the tool
           was just picked from: folding it would take the pressed tile
           away and move the whole row */
        if(g===ctx.armed) return false;
        for(var k=0;k<RBN_NEVER_FOLD.length;k++)
          if(g.classList.contains(RBN_NEVER_FOLD[k])) return false;
        return true;}));
      /* a group marked rbn-foldfirst folds before the rest wherever it
         stands (Home's Sections, so This slide and Save version keep
         their row) */
      var ff=cand.filter(function(x){
        return x.classList.contains('rbn-foldfirst')&&hasRow(x);});
      var g=ff.length?ff[ff.length-1]
        :(cand.length?cand[cand.length-1]:null);
      if(!g||!hasRow(g)) break;
      st.F=st.F.concat([g]);
    }
    /* The last resort is a fold button, never the edge. Once every other
       group is folded and the row still does not fit, Whole slide folds,
       then Build order, so the Animation panel stays reachable. The
       give-back below opens either again if it can. */
    if(!ctx.stale&&over(st)){
      /* and after those, Paragraph: in a narrow window it can still stand
         past the edge with every other group folded, because it keeps its
         row for List and Numbered */
      var last=ctx.shown.filter(function(g){
        return (g.classList.contains('rbn-nofold')
          ||g.classList.contains('rbn-paragrp'))&&st.F.indexOf(g)<0
          &&!g.classList.contains('rbn-compact')&&hasRow(g);});
      var lastRank=function(x){
        return x.classList.contains('rbn-paragrp')?2
          :x.classList.contains('rbn-order')?1:0;};
      last.sort(function(x,y){return lastRank(x)-lastRank(y);});
      /* the group the armed tool came from folds last of all, rather
         than the row running past the edge */
      if(ctx.armed&&st.F.indexOf(ctx.armed)<0&&last.indexOf(ctx.armed)<0
         &&hasRow(ctx.armed)
         &&!ctx.armed.classList.contains('rbn-compact'))
        last.push(ctx.armed);
      for(var li=0;li<last.length&&!ctx.stale&&over(st);li++)
        st.F=st.F.concat([last[li]]);
    }
    if(viewLast&&!ctx.stale&&over(st)) st.tight=1;
    /* Give back what the last fold over-bought. Folding from the right
       stops the moment the row fits, and the fold that makes it fit is
       often a wide group whose fold button frees far more than was
       needed. Each folded group is offered its row back, leftmost first
       (the tab's own order of importance), and keeps it if the row still
       fits. */
    byLeft(st.F.slice()).forEach(function(g){
      if(ctx.stale) return;
      var F=st.F.filter(function(x){return x!==g;});
      var t={nohint:st.nohint,erc:st.erc,nostatus:st.nostatus,tight:st.tight,F:F};
      if(!over(t)) st.F=F;
    });
    return st;
  }
  /* what rebuilding the fold buttons used to do, now done only where it
     is due: a button over a group whose controls changed reads its name
     and title again (rbnFoldRefresh), every button on the row wears its
     choice, and a change of fit closes what the old row had open (a
     button's pop-up and the View menu) */
  function ribbonFitClosePops(bar){
    $$('.rbn-foldmenu',bar).forEach(function(m){
      if(!m.hidden&&!ribbonPopInUse(m)) overlayHide(m);});
    if(viewFolded) closeViewMenu();
  }
  /* a fold button's pop-up with a menu of its own open over it is being
     worked in (the Shadow menu, which stays open for its sliders, in a
     folded Appearance group). The pop-up closes with that menu's own
     close (Escape, a press off it), not with the next fit. A menu that
     hangs outside the pop-up (the colour menu, lent to the deck) is its
     own by the button that opened it, while that button shows: once the
     group has left the row, the next fit closes both. */
  function ribbonPopInUse(m){
    return typeof overlayStack!=='undefined'&&overlayStack.some(function(o){
      return o.menu!==m&&(m.contains(o.menu)||(o.btn&&m.contains(o.btn)
        &&o.btn.getClientRects().length>0));});
  }
  function ribbonFitFinish(fin,ctx){
    ribbonFitClosePops(ctx.bar);
    ctx.shown.forEach(function(g){
      if(!g.classList.contains('rbn-folded')) return;
      if(g._rbnDoorSig!==g._rbnSigId){
        g._rbnDoorSig=g._rbnSigId;rbnFoldRefresh(g);}
      else rbnFoldReadoutWrite(g,ctx.calc.get(g)||rbnReadoutCalc(g));
    });
    rbnShelfRestore();
  }
  /* what each state needs, per input: a font and the width's bracket are
     part of the input. The most recently used are kept. */
  var ribbonFitMemo=new Map();
  function ribbonFitFamily(key){
    var f=ribbonFitMemo.get(key);
    if(f){ribbonFitMemo.delete(key);ribbonFitMemo.set(key,f);return f;}
    if(ribbonFitMemo.size>=48)
      ribbonFitMemo.delete(ribbonFitMemo.keys().next().value);
    /* m: state -> what it measured; u/d: each group's width at a set of
       rungs, open and as a door; byRung: the measurements at each set;
       doors: the sets every door has been measured at */
    f={m:new Map(),order:null,exact:false,u:new Map(),d:new Map(),
      byRung:new Map(),doors:new Set()};
    ribbonFitMemo.set(key,f);
    return f;
  }
  /* forget every answer: the next fit measures from the bottom of the
     ladder the way the climb always did (a font arriving, a test) */
  function ribbonFitForget(){
    ribbonFitMemo.clear();ribbonW=null;ribbonFitLast=null;
    var bar=$('#edit-tools'); if(bar) bar._fitKey=null;
  }
  /* After the frame, when layout is done and reading it costs nothing:
     the overflow notice and the shelf's fade, and the check that a row
     decided from memory came out as predicted. One that did not is
     forgotten and fitted again by measuring, at once. A fold button that
     changed its words after the fit (rbnFoldReadouts, a frame later)
     asks for the same check: a row that now runs past the edge is fitted
     again. */
  var ribbonVerifyWant=null,ribbonRecheck=false,ribbonVerifyT=0;
  /* Room is for using. The ladder only takes room away; this is its other
     half. When the row at rest has room to spare, the selection's groups
     stand their buttons two rows tall, left to right while they fit.
     When every one has, the whole row gets roomier (erc-roomy: wider
     tiles and padding, larger type, the same height, so the slide does
     not move when the selection changes). The fit always measures the
     row at rest, so this never causes a fold. */
  var ribbonGrowOn=false;
  function ribbonGrowClear(bar){
    if(!ribbonGrowOn) return;
    ribbonGrowOn=false;
    deckEl.classList.remove('erc-roomy');
    $$('.rbn-grp.rbn-grow',bar).forEach(function(g){
      g.classList.remove('rbn-grow');});
  }
  /* only plain buttons and menus can stand tall, and Opacity (deck.css) */
  function ribbonGrowable(g){
    if(!g.closest('.et-fmt')||g.classList.contains('rbn-folded')) return false;
    /* Align and Equal gaps stay pairs two high: eight related small
       buttons, a shortcut for Arrange's rows, not tiles to fill a wide
       row with */
    if(g.classList.contains('rbn-alignrow')) return false;
    /* nor Text style: its style is a box with a name in it, which as a
       tile cut the name in half */
    if(g.querySelector('.fmt-typebox')) return false;
    var row=g.querySelector('.rbn-row'),kids=row?row.children:[],small=false;
    for(var i=0;i<kids.length;i++){
      var c=kids[i],k=c.classList;
      if(c.hidden||k.contains('rbn-hid')||k.contains('rbn-tall')) continue;
      if(k.contains('sh-drop')||k.contains('dc-menuwrap')){
        var b=c.querySelector('.dbtn');
        if(b&&!b.hidden) small=true;
      } else if(k.contains('dbtn')||c.id==='fmt-opcell') small=true;
      else return false;
    }
    return small;
  }
  function ribbonGrow(ctx,fin){
    if(fin.nohint||fin.erc||fin.nostatus||fin.tight||fin.F.length) return;
    var bar=ctx.bar,memo=ctx.fam.grow||(ctx.fam.grow={}),say=memo[ctx.W];
    function over(){
      var m=ribbonFitMeasure({bar:bar,idx:ctx.idx,fam:{order:true},
        shown:ctx.shown});
      return m.wrapped||m.sw>m.cw+1;
    }
    if(say){
      say.g.forEach(function(g){g.classList.add('rbn-grow');});
      if(say.roomy) deckEl.classList.add('erc-roomy');
    } else {
      say=memo[ctx.W]={g:[],roomy:false};
      var all=true;
      ctx.shown.filter(ribbonGrowable).sort(function(p,q){
        return p.getBoundingClientRect().left-q.getBoundingClientRect().left;
      }).forEach(function(g){
        g.classList.add('rbn-grow');
        if(over()){g.classList.remove('rbn-grow');all=false;}
        else say.g.push(g);
      });
      if(all){
        deckEl.classList.add('erc-roomy');
        if(over()) deckEl.classList.remove('erc-roomy');
        else say.roomy=true;
      }
    }
    ribbonGrowOn=say.g.length>0||say.roomy;
  }
  function ribbonFitVerifyLater(v){
    if(v!==undefined) ribbonVerifyWant=v;
    if(ribbonVerifyT) return;
    ribbonVerifyT=1;
    requestAnimationFrame(function(){
      setTimeout(function(){ribbonVerifyT=0;ribbonFitVerify();},0);});
  }
  function ribbonFitRecheckLater(){
    ribbonRecheck=true;ribbonFitVerifyLater();
  }
  function ribbonFitVerify(){
    var v=ribbonVerifyWant,re=ribbonRecheck;
    ribbonVerifyWant=null;ribbonRecheck=false;
    var bar=$('#edit-tools');
    if(!bar||bar.hidden||mode!=='edit'||deckEl.hidden||ribbonFolded()) return;
    if(typeof rbnOverflowNotice==='function') rbnOverflowNotice(bar);
    rbnShelfScrollSync();
    var L=ribbonFitLast;
    if(ribbonFitHold||!L||L.bar!==bar||deckEl.classList.contains('rbn-side'))
      return;
    /* a row that was grown is longer than the fit's rest length on purpose */
    var own=!!(v&&v.check&&bar._fitKey===v.key&&!ribbonGrowOn);
    if(!own&&!re) return;
    var all=$$('.rbn-grp',bar),idx=new Map();
    all.forEach(function(g,i){idx.set(g,i);});
    var m=ribbonFitMeasure({bar:bar,idx:idx,fam:{order:true},
      shown:all.filter(function(g){return ribbonGrpShown(g,bar);})});
    var now=m.wrapped||m.sw>m.cw+1;
    if(!own){
      if(now&&!L.over){
        ribbonFitStats.late++;
        bar._fitKey=null;ribbonFitLast=null;fitEditRibbon();
      }
      return;
    }
    /* the width moved since: its own fit is on the way */
    if(m.cw!==v.W) return;
    ribbonFitStats.verified++;
    /* the length it was decided by, measured or worked out */
    if(now===v.over&&(typeof v.r!=='number'||Math.abs(v.r-m.r)<=0.75)){
      if(!v.fam.m.has(v.sig)) v.fam.m.set(v.sig,m);
      return;
    }
    /* not what the memory promised. If what goes in changed after the fit
       (a door's choice read again), the fit was only late; otherwise the
       memory is wrong, and all of it for this input goes */
    var head=ribbonFitHead(bar,true);
    var same=ribbonFitInput(bar,head).key===v.input
      &&ribbonStateSig(v.fin,{idx:v.idx,readout:function(g){
        return rbnReadoutCalc(g).fin;}})===v.sig;
    if(same){
      ribbonFitStats.refit++;
      ribbonFitMemo.delete(v.input);
    } else ribbonFitStats.late++;
    bar._fitKey=null;ribbonFitLast=null;
    fitEditRibbon();
  }
  /* for the browser checks */
  window.SemDeckRibbonFit={stats:function(){return ribbonFitStats;},
    forget:ribbonFitForget,
    /* the fit as the climb always did it: nothing remembered */
    refit:function(){ribbonFitForget();fitEditRibbon();}};   /* test hook */
  /* ---- The strip's ceiling ----
     Published to CSS as --film-max so one number drives the rendered
     column, the handle's own position and the drag: 46% of the editor,
     and the 900px the drag stops at. It is not reduced by the ribbon's
     width, because the ribbon spans the window above the strip and the
     handle takes nothing from the tools. */
  function fitFilmMax(){
    var W=deckEl.clientWidth||window.innerWidth||0;
    if(!W) return 900;
    /* 150px is the strip's own minimum and wins the tie */
    var hi=Math.max(150,Math.min(900,Math.round(W*0.46)));
    deckEl.style.setProperty('--film-max',hi+'px');
    return hi;
  }
  /* ---- The thin top bar must never clip ----
     #deck-qat is about 14 fixed-width controls on flex-wrap:nowrap. Below
     roughly 750-800px its right end (Present, the primary action, and
     Help) would clip away unreachable, which the ladder forbids ("clip,
     scroll, wrap are all forbidden", fitEditRibbon). Same shape as
     fitRibbon / fitEditRibbon: reset, measure, escalate.
       rung 1 (.qat-c1)     spacing tightens and the long label shortens
                            ("Autosave" to "Auto"); words are shortened,
                            never hidden
       rung 2 (.qat-c2)     the save readout gives up its text; its words
                            also live in the Save button's tooltip
       floor  (.qat-scroll) the bar scrolls sideways (overflow-x:auto,
                            thin scrollbar) so nothing is unreachable.
                            Safe for the bar's own menus: File, Saved-to
                            and Present all float (floatMenu,
                            position:fixed), so the scroll box cannot cut
                            them off. */
  function fitQat(){
    fitTabStrip();
    var bar=$('#deck-qat');
    if(!bar||bar.hidden) return;
    /* (a row slid along stays there: the fit takes its scroll box away) */
    var cl=bar.classList,at=bar.scrollLeft;
    cl.remove('qat-c1');cl.remove('qat-c2');cl.remove('qat-scroll');
    qatAlign(bar,false);
    /* a hidden or zero-width bar is not a real fit — leave it relaxed */
    if(!bar.clientWidth) return;
    /* no room to line up -- the row is over, or the open files' tabs want
       the room Search gives up -- : the row's own flex and rungs */
    var tabs=$('#top-tabstrip');
    if(bar.scrollWidth>bar.clientWidth+1
       ||(tabs&&bar.contains(tabs)&&tabs.scrollWidth>tabs.clientWidth+1))
      qatAlign(bar,true);
    if(bar.scrollWidth>bar.clientWidth+1) cl.add('qat-c1');
    if(bar.scrollWidth>bar.clientWidth+1) cl.add('qat-c2');
    if(bar.scrollWidth>bar.clientWidth+1) cl.add('qat-scroll');
    if(at) bar.scrollLeft=at;
  }
  /* The title row's right end lines up with the tab row under it, as two
     columns: Search over Autosave and Present, Interactive guides over
     Auto-hide and the ribbon's arrow (Auto-hide widened to the guides'
     words where they are the wider), the gap between them the gap below,
     and both rows ending at one edge. Measured from the row below; `off`
     puts both rows back on their own flex rules. */
  function qatAlign(bar,off){
    var s=$('#rbn-search'),g=$('#rbn-guides'),h=$('#rbn-auto-top');
    if(!s||!g) return;
    [s,g].forEach(function(x){
      x.style.removeProperty('flex');x.style.removeProperty('width');
      x.style.removeProperty('margin-right');
      x.style.removeProperty('box-sizing');});
    bar.style.removeProperty('padding-right');
    if(h){h.style.removeProperty('min-width');
      h.style.removeProperty('box-sizing');}
    var a=$('#dc-save'),p=$('#dc-playmore'),f=$('#rbn-fold');
    /* shared live, the pill comes after the guides: the row's own flex */
    var pill=$('#live-pill');
    if(off||(pill&&!pill.hidden)||!a||!p||!h||!f
       ||deckEl.classList.contains('rbn-side')) return;
    var H=h.getBoundingClientRect(),F=f.getBoundingClientRect(),
      G=g.getBoundingClientRect();
    if(!H.width||!F.width||!G.width) return;
    var more=Math.ceil(G.width-(F.right-H.left));
    if(more>0){h.style.boxSizing='border-box';
      h.style.minWidth=Math.ceil(H.width+more)+'px';}
    var A=a.getBoundingClientRect(),P=p.getBoundingClientRect();
    H=h.getBoundingClientRect();F=f.getBoundingClientRect();
    if(!A.width||!P.width) return;
    /* the widths (of the whole box, as the rects are), then the row's
       end and the gap put right by what is still off */
    [s,g].forEach(function(x){x.style.boxSizing='border-box';x.style.flex='none';});
    g.style.width=Math.round(F.right-H.left)+'px';
    s.style.width=Math.round(P.right-A.left)+'px';
    var pad=parseFloat(getComputedStyle(bar).paddingRight)||0;
    G=g.getBoundingClientRect();
    bar.style.paddingRight=Math.max(0,Math.round(pad+G.right-F.right))+'px';
    /* (an empty readout after it keeps its gap: the last pixels by margin) */
    G=g.getBoundingClientRect();
    if(Math.abs(F.right-G.right)>=1) g.style.marginRight=Math.round(
      (parseFloat(getComputedStyle(g).marginRight)||0)+G.right-F.right)+'px';
    var S=s.getBoundingClientRect(),
      m=parseFloat(getComputedStyle(s).marginRight)||0;
    s.style.marginRight=Math.max(0,Math.round(m+S.right-P.right))+'px';
  }
  /* ---- The tab strip's own rungs ----
     The strip carries File, Find, Full screen and Present, so a narrow
     window runs out of room, more so with the Style and Object tabs
     showing. The same ladder as fitQat's, each rung a step down: tabs and
     buttons pack tighter and the hint goes, then the tab words are set a
     point smaller, and last the strip scrolls sideways. Never a second
     row, never a word lost. */
  /* The armed tool's hint goes before any of that, on a rung of its own:
     it is the one thing in the row that comes and goes, and with no room
     for it the row is as it is without it. Tightened for a hint that
     the same rung then hides, every tab would move for nothing each
     time a tool is armed. */
  function fitTabStrip(){
    var s=$('#rbn-tabs');
    if(!s||s.hidden) return;
    var cl=s.classList,at=s.scrollLeft;
    cl.remove('rt-nohint');
    cl.remove('rt-c1');cl.remove('rt-c2');cl.remove('rt-c3');
    cl.remove('rt-scroll');
    if(!s.clientWidth) return;
    /* over is past the content edge: a row that has only run into its
       own end padding is no wider than its box, so scrollWidth misses
       it, and the buttons at its end would stand that far to the right */
    var edge=s.getBoundingClientRect().left+s.clientLeft+s.clientWidth
      -(parseFloat(getComputedStyle(s).paddingRight)||0);
    var over=function(){
      if(s.scrollWidth>s.clientWidth+1) return true;
      for(var e=s.lastElementChild;e;e=e.previousElementSibling){
        var rs=e.getClientRects();
        if(rs.length) return rs[rs.length-1].right>edge+1;
      }
      return false;
    };
    if(over()) cl.add('rt-nohint');
    if(over()) cl.add('rt-c1');
    if(over()) cl.add('rt-c2');
    if(over()) cl.add('rt-c3');
    if(over()) cl.add('rt-scroll');
    if(at) s.scrollLeft=at;
  }
  function syncViewBtns(){
    var r=$('#vw-rulers'),g=$('#vw-grid'),f=$('#vw-full'),sd=$('#vw-side');
    if(r) r.setAttribute('aria-pressed',guides.rulers?'true':'false');
    if(g) g.setAttribute('aria-pressed',guides.grid?'true':'false');
    /* #vw-guidebox is not here: it is an `et` tool, so setTool owns its
       pressed state along with every other tool's. This one is a view
       toggle like its two neighbours and is owned here. */
    var cgv=$('#vw-guides');
    if(cgv) cgv.setAttribute('aria-pressed',guidesShown()?'true':'false');
    if(f) f.setAttribute('aria-pressed',editFull?'true':'false');
    /* out of the menu and into the row, so it shows its state too */
    if(sd) sd.setAttribute('aria-pressed',
      deckEl.classList.contains('rbn-side')?'true':'false');
    var cp=$('#vw-compact');
    if(cp) cp.setAttribute('aria-pressed',
      deckEl.classList.contains('rbn-dense')?'true':'false');
    if(typeof svSyncBtns==='function') svSyncBtns();
    var os=$('#vw-other-slides');
    /* Ghost fills is Overlay options' Show as (ovlPanelOpen) */
    if(os) os.setAttribute('aria-pressed',otherSlidesOn?'true':'false');
  }
  /* ---- The View group folds when the row runs out of width ----
     The density ladder's last rung drops the one group that is not about
     the selection rather than let the row clip. The bar is overflow-x:clip
     and cannot be scrolled (it must stay that way, or every downward
     dropdown is cut off at the ribbon's edge; see the comment on
     .edit-tools), so anything past the edge is unreachable. The group
     therefore folds instead of vanishing: the full-height tiles become one
     worded button whose menu still drives the real controls. */
  /* the Views group's own controls. Guides, Other slides, Check and Panels
     are groups of their own and fold the ordinary way before this one
     does, on the View tab (ribbonFitClimb) */
  var VIEW_FOLD=[['vw-versions',null],
    ['vw-scroll','Scroll view'],['vw-scroll-lines',null],
    ['vw-scroll-dir','Slides across'],['vw-scroll-rail','Thumbnail row']];
  var viewFolded=false,viewWasHidden=null;
  function foldViewGroup(on){
    on=!!on;
    if(on===viewFolded) return;
    var w=$('#vw-morewrap');
    if(on){
      /* remember what was already hidden for its own reasons, so
         unfolding does not reveal a control this page never had */
      viewWasHidden={};
      VIEW_FOLD.forEach(function(p){
        var b=$('#'+p[0]); if(!b) return;
        viewWasHidden[p[0]]=b.hidden;b.hidden=true;});
      if(w) w.hidden=false;
    } else {
      VIEW_FOLD.forEach(function(p){
        var b=$('#'+p[0]); if(!b) return;
        b.hidden=viewWasHidden?!!viewWasHidden[p[0]]:false;});
      if(w) w.hidden=true;
      closeViewMenu();
      viewWasHidden=null;
    }
    viewFolded=on;
  }
  /* ---- Group folding ----
     A group whose row does not fit becomes one worded button that opens
     the row as a popover: the group's own name on the button, its
     controls untouched inside (the real elements, moved, never copied).
     fitEditRibbon judges every rung with nothing folded and folds from
     the right until the bar fits, so a wider window opens the groups out
     again. Never the fixed groups, never the Drawing or Quick animate
     groups (a mode's exit must stay on the bar), and a layout unfolds all
     before it moves anything. */
  /* ---- The shelf ----
     A chooser group opens its options as a horizontal row in the ribbon
     itself (the shelf), not in a pop-up over the slide. The row is not
     rebuilt: the same element moves between its parked holder and the
     shelf, so every listener, pressed state and readout on it survives,
     and there is exactly one of it. */
  var rbnShelfFor=null,rbnShelfWant=null;
  /* a group's name is its caption's own words, less a readout in it */
  function rbnGroupName(g){
    var lab=g&&g.querySelector('.rbn-lab');
    if(!lab) return '';
    var src=lab.cloneNode(true);
    $$('.rbn-foldval',src).forEach(function(v){v.remove();});
    return src.textContent.replace(/\s+/g,' ').trim();
  }
  /* the row of a folded group, wherever it currently lives */
  function rbnFoldRow(g){
    if(!g) return null;
    var m=g.querySelector('.rbn-foldmenu');
    var r=m&&m.querySelector('.rbn-row');
    if(r) return r;
    if(rbnShelfFor===g){
      var b=$('#rbn-shelf-body');
      return b?b.querySelector('.rbn-row'):null;
    }
    return null;
  }
  /* The user closing it forgets it; everything else is bookkeeping and
     must not, or a measuring pass would dismiss what you are reading. */
  function rbnShelfDismiss(){rbnShelfWant=null;rbnShelfClose();}
  function rbnShelfClose(){
    var sh=$('#rbn-shelf'); if(!sh) return;
    var g=rbnShelfFor;
    rbnShelfFor=null;
    if(g){
      var menu=g.querySelector('.rbn-foldmenu');
      var body=$('#rbn-shelf-body');
      var row=body&&body.querySelector('.rbn-row');
      if(menu&&row) menu.appendChild(row);
      var b=g.querySelector('.rbn-foldbtn');
      if(b) b.setAttribute('aria-expanded','false');
      g.classList.remove('rbn-shelved');
    }
    sh.hidden=true;
    rbnShelfMark(false);
    var nm=$('#rbn-shelf-name'); if(nm) nm.textContent='';
  }
  /* the bar records that a shelf is open (deck.css
     .edit-tools.ribbon.shelf-open, its two-row grid). It is written here,
     beside the shelf's `hidden`, by the only two functions that write it,
     instead of a :has(.rbn-shelf:not([hidden])) on the bar, which makes
     the browser walk the whole bar on every ribbon change. Written only
     when it changes: rbnShelfClose runs on every fitting pass. */
  function rbnShelfMark(on){
    var bar=$('#edit-tools');
    if(bar&&bar.classList.contains('shelf-open')!==on)
      bar.classList.toggle('shelf-open',on);
  }
  /* where an object group sits. deck.css orders the Object tab's groups
     by the control each one holds. Doing that with :has(#fmt-...) rules
     would re-check on every change anywhere in the ribbon, so the order
     is written as data-fmt-ord instead. Which group holds a control
     changes only when a layout moves it (applyRibbonLayout,
     07-ribbon-layouts.js), which calls this once the controls have
     landed. A later entry wins. A row parked on the shelf still belongs
     to its group, which keeps its place. */
  /* Ordered by use: Info 1, Reuse 2 (deck.css), Size & position 3,
     Arrange 4, Source 5, Picture 6. A group folds from the right, so the
     order is also what goes last. */
  var RBN_FMT_ORD=[['fmt-info','1'],['fmt-geom-xy','3'],
    ['fmt-alignwrap','4'],['fmt-srcwrap','5'],['fmt-opwrap','6']];
  function rbnFmtOrder(){
    var bar=$('#edit-tools'); if(!bar) return;
    var shelf=$('#rbn-shelf-body'),want=new Map();
    RBN_FMT_ORD.forEach(function(p){
      var el=document.getElementById(p[0]);
      if(!el||!bar.contains(el)) return;
      var g=el.closest('.rbn-grp');
      if(!g&&shelf&&shelf.contains(el)) g=rbnShelfFor;
      if(g) want.set(g,p[1]);
    });
    $$('.rbn-grp',bar).forEach(function(g){
      var v=want.get(g)||null;
      if(g.getAttribute('data-fmt-ord')===v) return;
      if(v) g.setAttribute('data-fmt-ord',v);
      else g.removeAttribute('data-fmt-ord');
    });
  }
  /* The bar grows a line while the shelf is open and loses it again, so
     the stage is a different height either way and the page is placed
     in it again (a fitted page keeps its size: 00 shelfHold).
     Only the clicks call this. Opening and closing must stay silent in
     themselves, because fitEditRibbon takes the shelf apart and puts it
     back on every pass and a refit from inside that would re-enter it. */
  function rbnShelfRefit(){
    if(typeof applyZoom==='function') applyZoom();
  }
  /* clicking the open door again closes it; clicking another swaps */
  function rbnShelfOpen(g){
    var sh=$('#rbn-shelf'),body=$('#rbn-shelf-body');
    if(!sh||!body||!g) return false;
    if(rbnShelfFor===g){rbnShelfDismiss();return true;}
    rbnShelfClose();
    var menu=g.querySelector('.rbn-foldmenu');
    var row=menu&&menu.querySelector('.rbn-row');
    if(!row) return false;
    body.appendChild(row);
    var nm=$('#rbn-shelf-name');
    if(nm) nm.textContent=rbnGroupName(g)||'Options';
    sh.hidden=false;
    rbnShelfMark(true);
    g.classList.add('rbn-shelved');
    var b=g.querySelector('.rbn-foldbtn');
    if(b) b.setAttribute('aria-expanded','true');
    rbnShelfFor=g;
    /* twenty-two shapes are wider than any window, and a row that
       scrolls with no sign of it hides its last third. The class draws a
       fade at the edge it runs off. */
    rbnShelfScrollSync();
    return true;
  }
  /* measured again at the end of every fit, not only when the shelf
     opened: the ladder narrows the tiles and the window narrows the body
     after that, so a row that runs off the edge at 1050px would show no
     fade if it had fitted at 1500. */
  function rbnShelfScrollSync(){
    var sh=$('#rbn-shelf'),body=$('#rbn-shelf-body');
    if(!sh||!body||sh.hidden) return;
    sh.classList.toggle('can-scroll',body.scrollWidth>body.clientWidth+1);
  }
  /* A row parked in the shelf belongs to one group on one tab. Changing
     tab, or anything that hides that group, has to give it back first or
     the row is stranded in a shelf the tab it came from cannot see. */
  function rbnShelfSync(){
    var g=rbnShelfFor;
    if(!g) return;
    /* `data-off` is how a tab change takes a group away -- it is
       display:none, not `hidden` -- and a row left on the shelf after
       its tab has gone is a row its own tab can never get back */
    if(!document.contains(g)){rbnShelfDismiss();return;}
    /* a tab change is bookkeeping, not the user closing the shelf. The
       row goes back to its group and the wish stays, so rbnShelfRestore
       reopens it when its tab returns, and refuses while the group is off
       or hidden, so nothing opens on the wrong tab. */
    if(g.hidden||g.hasAttribute('data-off')){rbnShelfWant=g;rbnShelfClose();}
  }
  function rbnShelfBoot(){
    var x=$('#rbn-shelf-close');
    if(x) x.addEventListener('click',function(e){
      e.stopPropagation();rbnShelfDismiss();rbnShelfRefit();});
    /* the slim line scrolls with the wheel, since its thin scrollbar is a
       small target */
    var body=$('#rbn-shelf-body');
    if(body) body.addEventListener('wheel',function(e){
      if(Math.abs(e.deltaY)<=Math.abs(e.deltaX)) return;
      if(body.scrollWidth<=body.clientWidth+1) return;
      body.scrollLeft+=e.deltaY;e.preventDefault();
    },{passive:false});
    var bar=$('#edit-tools');
    if(bar) bar.addEventListener('keydown',rbnShelfKey);
  }
  /* the shelf's buttons that Tab can reach, in order */
  function rbnShelfTabbable(){
    var body=$('#rbn-shelf-body');
    if(!body) return [];
    return $$('button,input,select,textarea,[tabindex]',body)
      .filter(function(el){
        return !el.disabled&&el.tabIndex>=0&&el.getClientRects().length>0;
      });
  }
  /* The keys of an open shelf. It stands at the end of the ribbon but
     belongs right after its fold button in the Tab order: Tab on the
     button goes into it, Tab past its last button goes on to the control
     after the fold button, and Shift+Tab walks the same way back.
     Escape closes it and puts the focus on the button again. A menu open
     inside the shelf takes Escape first (overlayBoot). */
  function rbnShelfKey(e){
    var g=rbnShelfFor;
    if(!g||e.ctrlKey||e.metaKey||e.altKey) return;
    var sh=$('#rbn-shelf'),btn=g.querySelector('.rbn-foldbtn');
    if(!sh||!btn) return;
    var t=e.target,inShelf=sh.contains(t);
    if(e.key==='Escape'&&(inShelf||t===btn)){
      e.preventDefault();e.stopPropagation();
      rbnShelfDismiss();rbnShelfRefit();
      btn.focus();
      return;
    }
    if(e.key!=='Tab') return;
    var list=rbnShelfTabbable();
    if(!list.length) return;
    /* the control after the fold button, the shelf left out */
    function after(){
      var all=$$('button,input,select,textarea,[tabindex]',$('#edit-tools'))
        .filter(function(el){
          return !sh.contains(el)&&!el.disabled&&el.tabIndex>=0
            &&el.getClientRects().length>0;
        });
      return all[all.indexOf(btn)+1]||null;
    }
    var go=null;
    if(inShelf){
      if(e.shiftKey&&t===list[0]) go=btn;
      else if(!e.shiftKey&&t===list[list.length-1]) go=after();
    } else if(t===btn&&!e.shiftKey) go=list[0];
    else if(e.shiftKey&&t===after()) go=list[list.length-1];
    if(go){e.preventDefault();go.focus();}
  }
  function rbnFoldTitle(name,compact){
    return compact
      ?(name+' \u2014 click to choose')
      :(name+' \u2014 click to show its buttons');
  }
  /* the fold button's name: the group's, unless the group names it itself
     (data-fold-name: Code > Selected code folds into More) */
  function rbnFoldName(g){
    return g.getAttribute('data-fold-name')||rbnGroupName(g)||'More';
  }
  function rbnFoldGroup(g){
    if(!g||g.classList.contains('rbn-folded')) return false;
    var row=null;
    [].slice.call(g.children).forEach(function(c){
      if(!row&&c.classList.contains('rbn-row')) row=c;});
    if(!row) return false;
    var lab=g.querySelector('.rbn-lab');
    var name=rbnFoldName(g);
    /* the fold button is a tile: the group's icon over its name and a
       chevron, spanning both rows, like every other tall control. A small
       one-row button would leave a hole under it. */
    var wrap=document.createElement('span');
    wrap.className='sh-drop rbn-foldwrap rbn-tall';
    var btn=document.createElement('button');
    btn.type='button';btn.className='fx-tile big-tile rbn-foldbtn';
    btn.setAttribute('aria-haspopup','true');
    btn.setAttribute('aria-expanded','false');
    /* the fold button says what is chosen. The tile carries the group's
       name over its current choice (the pressed tile or button inside),
       and rbnFoldReadouts keeps it true as the selection changes. A
       compact group (rbn-compact) is folded whatever the width; the rest
       fold only when the row runs out of room. */
    var compact=g.classList.contains('rbn-compact');
    btn.innerHTML=bic(g.getAttribute('data-fold-ic')||'menu')
      /* a no-break space before the chevron, so a name that wraps keeps
         its chevron on the last word ("Text sequence" / "▾") */
      +'<span>'+esc(name)+'\u00a0\u25be</span><span class="rbn-foldval"></span>';
    btn.title=rbnFoldTitle(name,compact);
    /* the live title, for the readout to restore after the row was dead */
    btn.setAttribute('data-title',btn.title);
    var menu=document.createElement('div');
    menu.className='sh-menu rbn-foldmenu';menu.hidden=true;
    menu.appendChild(row);
    wrap.appendChild(btn);wrap.appendChild(menu);
    g.insertBefore(wrap,lab||null);
    g.classList.add('rbn-folded');
    /* the door was built from what the group holds now (ribbonFitFinish) */
    g._rbnDoorSig=g._rbnSigId;
    btn.addEventListener('click',function(e){
      e.stopPropagation();
      /* a compact group is one the user chose to keep folded, so its
         options open in the ribbon's shelf. A group folded only because
         the window is narrow keeps the pop-up, since there is no room for
         a shelf on that row. */
      /* a ribbon standing on its side (every portrait poster) has no line
         to give a shelf either: the shelf would be a 711px block at the
         foot of the column */
      if(compact&&!deckEl.classList.contains('rbn-side')&&rbnShelfOpen(g)){
        rbnShelfRefit();
        /* opened from the keyboard (a click with no mouse press): the
           focus goes into the shelf, which stands at the far end of the
           ribbon, so Tab reaches its buttons next and not last */
        if(!e.detail&&rbnShelfFor===g){
          var first=rbnShelfTabbable()[0];
          if(first) first.focus();
        }
        return;}
      if(!menu.hidden){overlayHide(menu);return;}
      overlayShow(btn,menu);floatMenu(btn,menu);
    });
    rbnFoldReadout(g);
    return true;
  }
  /* the current choice of a folded group, read off the pressed control
     inside its row: a tile's word, a button's words, never a chevron or a
     shortcut key. It is worked out, then written only where it changed.
     The answer is a pure reading of the row (rbnReadoutCalc), which the
     fit also asks of a group it is only thinking of folding (a fold
     button is as wide as its words), and rbnFoldReadoutWrite puts it on
     the button. Rewriting the same words, `hidden` and class on every
     pressed or disabled change would restyle every button and wake the
     observers watching them. */
  function rbnReadoutCalc(g){
    /* the row may be sitting in the shelf rather than in this group, and
       the readout is still this group's to keep true */
    var row=ribbonGroupRow(g);
    /* every choice in the row, one per strip or cell, joined. Separate
       strips are separate groups, but custom layouts can still place
       several choosers in one group. */
    var ons=row?$$('[aria-pressed="true"]',row):[];
    var boxes=[],parts=[];
    /* a control inside something hidden is not a choice on show. The
       Familiar ribbon's Drawing button would otherwise read "2.25 pt" off
       a .sh-opt inside a closed line-width menu. The dead check below
       walks the ancestors too. */
    function shown(c){
      for(var n=c;n&&n!==row;n=n.parentNode) if(n.hidden) return false;
      /* nor is one in a control's dropdown, open or shut: a pick in the
         Shadow menu (which stays open) would change a folded button's
         words and refit the row under it */
      if(row&&ribbonInMenu(c,row)) return false;
      return true;
    }
    /* A chooser can report Mixed even though none of its tiles is pressed.
       Keep the answer on that chooser so custom ribbon layouts can move it. */
    if(row) $$('.strip-frame[data-say]',row).forEach(function(box){
      var say=box.getAttribute('data-say');
      if(say&&shown(box)){boxes.push(box);parts.push(say);}
    });
    ons.forEach(function(on){
      if(!shown(on)) return;
      var box=on.closest&&on.closest('.strip-frame,.rbn-cell,.sh-drop');
      /* past the row, the box is the door's own wrap (an .sh-drop), which
         every loose choice in a folded row shares -- and so it is for a
         row the fit is still only thinking of folding, in place. The
         shelf is no wrap: there each loose choice is its own. */
      if(!box||!row.contains(box))
        box=(box||!(row.parentNode&&row.parentNode.id==='rbn-shelf-body'))
          ?g:on;
      if(boxes.indexOf(box)>=0) return;
      boxes.push(box);
      /* the whole control's words, less what is not a word. A tile's
         first <span> can be its page drawing (the page-size tile), so it
         is not taken as the word. A tile's own readout is dropped too, or
         a folded Leaves early would read "Send it away never". */
      var src=on.cloneNode(true);
      $$('kbd,.rbn-foldval,.page-ico,.jn-pn',src).forEach(function(k){k.remove();});
      var t=src.textContent.replace(/[\u25be\u25bc]/g,'').replace(/\s+/g,' ')
        .trim();
      if(t) parts.push(t);
    });
    /* two choices at most. A join suits a group of two strips ("On click
       · By bullet"), but a group of eight unrelated choices would
       give a button too long for its width. Over two, the button says
       nothing and lets what it opens speak. */
    var txt=parts.length>2?'':parts.join(', ');
    /* a group may say its own answer (data-say) when the pressed controls
       are swatches with no words (Background's) */
    if(g.hasAttribute('data-say')) txt=g.getAttribute('data-say')||'';
    var res={row:!!row,txt:txt,fin:txt,dead:false,why:'',picked:false};
    /* a fold button over nothing live is not live. Effect, Timing and
       Motion would look ready with nothing selected and open shelves of
       disabled tiles. A row whose every control is disabled greys its
       button and says why; Transition, whose row is about the slide,
       stays live. A row whose every control is hidden is not live either
       (on a poster the Effect strip is hidden). The readout gives the
       state in the button's own width, since "select something" would be
       cut to "select s…" at the tight rung; the title carries the
       full sentence. */
    if(row){
      var ctl=$$('button,select,input',row).filter(function(c){
        if(c.closest&&c.closest('.strip-nav')) return false;   /* arrows are not choices */
        for(var n=c;n&&n!==row;n=n.parentNode) if(n.hidden) return false;   /* nor hidden ones */
        return true;});
      var dead=ctl.every(function(c){return c.disabled;});
      /* "no selection" must not be said with a figure selected: the row
         is dead for another reason then, and the button says which. Start
         waits for an entrance; anything else does not apply to what was
         picked */
      var picked=(typeof selAnnot!=='undefined'&&selAnnot!==null);
      var own=g.getAttribute('data-dead');   /* its own words for it */
      var why=own?own:!picked?'no selection'
        :(g.classList.contains('rbn-start')
          ||g.classList.contains('rbn-timing'))?'no entrance'
        :'not for this';
      res.dead=dead;res.picked=picked;res.why=why;
      if(dead) res.fin=why;
    }
    return res;
  }
  /* true when the door's words changed */
  function rbnFoldReadoutWrite(g,c){
    var val=g.querySelector('.rbn-foldwrap>.rbn-foldbtn>.rbn-foldval');
    if(!val) return false;
    var btn=val.parentNode,moved=false;
    if(val.textContent!==c.fin){val.textContent=c.fin;moved=true;}
    if(val.hidden!==!c.fin) val.hidden=!c.fin;
    if(btn.classList.contains('has-val')!==!!c.fin)
      btn.classList.toggle('has-val',!!c.fin);
    if(c.row){
      var dead=c.dead,picked=c.picked,why=c.why;
      /* only when it changes: the observer that calls this watches
         `disabled`, and re-setting the same value is still a mutation */
      if(btn.disabled!==dead) btn.disabled=dead;
      var live=btn.getAttribute('data-title')||'';
      var want=dead?(live.split(' \u2014 ')[0]+' \u2014 '
        +(g.hasAttribute('data-dead')?why
          :!picked?'select something on the slide first'
          :why==='no entrance'?'give it an entrance effect first'
          :'not available for what is selected')):live;
      if(live&&btn.title!==want) btn.title=want;
    }
    return moved;
  }
  function rbnFoldReadout(g){
    if(!g.querySelector('.rbn-foldwrap>.rbn-foldbtn>.rbn-foldval')) return false;
    return rbnFoldReadoutWrite(g,rbnReadoutCalc(g));
  }
  /* every folded door, or the ones named; true when any changed its words */
  function rbnFoldReadouts(list){
    var moved=false;
    (list||$$('#edit-tools .rbn-grp.rbn-folded')).forEach(function(g){
      if(g.classList.contains('rbn-folded')&&rbnFoldReadout(g)) moved=true;});
    return moved;
  }
  /* ---- A tile's two lines ----
     A standing tile wraps its name to two lines at most (deck.css "A
     tile's words"). --tw on each ribbon button is the wider line of its
     name split most evenly in two, in em, so the tile is never narrower
     than that and a wrap never makes a third line. Measured once per
     name, on a canvas, so a button on a tab not showing gets its width
     too; set at boot and on each change of tab, never on a selection
     (the ribbon is laid out again on every one). */
  var rbnTwOf={},rbnTwCtx=null;
  function rbnTileName(b){
    var t='';
    [].forEach.call(b.childNodes,function(n){
      if(n.nodeType===3) t+=n.textContent;
      else if(n.nodeType===1&&!n.hidden&&n.tagName!=='svg'&&n.tagName!=='I'
              &&!n.classList.contains('rbn-foldval')) t+=n.textContent;
    });
    /* a ▾ goes with the word before it, never a line of its own */
    return t.replace(/\s+/g,' ').trim()
      .replace(/ ([\u25be\u25b4])$/,'\u00a0$1');
  }
  function rbnTwMeasure(t){
    var w=t.split(' ');
    /* one word and its ▾ are one line, so the tile is as wide as both:
       any narrower, the ▾ would go down to a line of its own */
    if(w.length<2) return /[\u25be\u25b4]$/.test(t)
      ?Math.round(rbnTwCtx.measureText(t).width+10)/100:0;
    var best=Infinity;
    for(var k=1;k<w.length;k++){
      best=Math.min(best,Math.max(
        rbnTwCtx.measureText(w.slice(0,k).join(' ')).width,
        rbnTwCtx.measureText(w.slice(k).join(' ')).width));
    }
    /* measured at 100px; a tenth of an em over for the page's rounding */
    return Math.round(best+10)/100;
  }
  function rbnTileLines(){
    var bar=$('#edit-tools'); if(!bar) return;
    if(!rbnTwCtx){
      var tile=bar.querySelector('.fx-tile');
      var cv=document.createElement('canvas').getContext('2d');
      if(!tile||!cv) return;
      cv.font='100px '+getComputedStyle(tile).fontFamily;
      rbnTwCtx=cv;
    }
    $$('.fx-tile,.dbtn',bar).forEach(function(b){
      var t=rbnTileName(b);
      if(!Object.prototype.hasOwnProperty.call(rbnTwOf,t))
        rbnTwOf[t]=rbnTwMeasure(t);
      var v=rbnTwOf[t]?String(rbnTwOf[t]):'';
      if(b.style.getPropertyValue('--tw')===v) return;
      if(v) b.style.setProperty('--tw',v);
      else b.style.removeProperty('--tw');
    });
  }
  /* the readouts follow every pressed-state change on the bar, of the
     groups it happened in. A change outside every group reads them all.
     A fold button's own `disabled` is the readout's writing, not a reason
     to read again. A button that changed its words may have changed its
     width, so the row is looked at again after the frame. */
  function rbnReadoutBoot(){
    var bar=$('#edit-tools'); if(!bar||!window.MutationObserver) return;
    var pending=false,dirty=new Set(),all=false;
    new MutationObserver(function(recs){
      for(var i=0;i<recs.length;i++){
        var r=recs[i],t=r.target;
        if(t.classList&&t.classList.contains('rbn-foldbtn')) continue;
        /* a write of the value it already had (sizePaneSync sets every
           field's `disabled` on every refresh) changes no choice */
        if(t.getAttribute(r.attributeName)===r.oldValue) continue;
        var g=ribbonSigOwner(t);
        if(g) dirty.add(g); else all=true;
      }
      if(pending||(!all&&!dirty.size)) return;
      pending=true;
      requestAnimationFrame(function(){
        pending=false;
        var list=all?null:Array.from(dirty);
        all=false;dirty.clear();
        if(rbnFoldReadouts(list)) ribbonFitRecheckLater();
      });
    })
      .observe(bar,{subtree:true,attributes:true,attributeOldValue:true,
        attributeFilter:['aria-pressed','disabled','data-say']});
  }
  function rbnUnfoldGroup(g){
    var wrap=null;
    [].slice.call(g.children).forEach(function(c){
      if(!wrap&&c.classList.contains('rbn-foldwrap')) wrap=c;});
    if(!wrap) return;
    /* take the row back off the shelf before unfolding, or the group
       opens out around a row that is somewhere else */
    if(rbnShelfFor===g) rbnShelfClose();
    var menu=wrap.querySelector('.rbn-foldmenu');
    if(menu&&!menu.hidden) overlayHide(menu);
    var row=wrap.querySelector('.rbn-row');
    if(row) g.insertBefore(row,wrap);
    wrap.remove();
    g.classList.remove('rbn-folded');
  }
  /* what refolding would have given the button, without rebuilding it.
     The fit keeps a group folded that it would only have unfolded and
     refolded, and calls this (ribbonFitFinish) when what the group holds
     has changed: the popover is shut and the shelf given up exactly as
     rbnUnfoldGroup and rbnShelfRestore would leave them, and the name,
     title and readout are read again as rbnFoldGroup would write them */
  function rbnFoldRefresh(g){
    var wrap=null;
    [].slice.call(g.children).forEach(function(c){
      if(!wrap&&c.classList.contains('rbn-foldwrap')) wrap=c;});
    if(!wrap) return;
    if(rbnShelfFor===g&&(g.hidden||g.hasAttribute('data-off'))) rbnShelfClose();
    var menu=wrap.querySelector('.rbn-foldmenu');
    if(menu&&!menu.hidden) overlayHide(menu);
    var btn=wrap.querySelector('.rbn-foldbtn');
    if(btn){
      var name=rbnFoldName(g);
      var sp=btn.querySelector(':scope>span:not(.rbn-foldval)');
      if(sp&&sp.textContent!==name+'\u00a0\u25be') sp.textContent=name+'\u00a0\u25be';
      var t=rbnFoldTitle(name,g.classList.contains('rbn-compact'));
      if(btn.getAttribute('data-title')!==t){
        btn.title=t;btn.setAttribute('data-title',t);}
      var ex=(rbnShelfFor===g)?'true':'false';
      if(btn.getAttribute('aria-expanded')!==ex) btn.setAttribute('aria-expanded',ex);
    }
    if(rbnShelfFor===g){
      var nm=$('#rbn-shelf-name'),w=rbnGroupName(g)||'Options';
      if(nm&&nm.textContent!==w) nm.textContent=w;
    }
    rbnFoldReadout(g);
  }
  function rbnUnfoldAll(){
    /* a pass that unfolds the whole bar (a layout moving its controls)
       hands the shelf's row back to its group. Remember whose it was
       here, once, so whoever refolds can put it back. Patching the
       callers one at a time makes the shelf shut on every selection
       change. */
    if(rbnShelfFor) rbnShelfWant=rbnShelfFor;
    $$('#edit-tools .rbn-grp.rbn-folded').forEach(rbnUnfoldGroup);
  }
  /* ...and the other half: called wherever a pass has finished folding */
  function rbnShelfRestore(){
    var g=rbnShelfWant;
    if(!g||rbnShelfFor) return;
    if(g.hidden||g.hasAttribute('data-off')||!document.contains(g)
       ||!g.classList.contains('rbn-folded')) return;
    rbnShelfOpen(g);
  }
  function closeViewMenu(){
    var m=$('#vw-more-menu');
    if(m) overlayHide(m);
  }
  /* the rows drive the real buttons, so each control keeps its one
     implementation and its own state — the same trick the Arrange menu
     uses for front/back/rotate */
  function openViewMenu(){
    var m=$('#vw-more-menu'),btn=$('#vw-more');
    if(!m||!btn) return;
    if(!m.hidden){closeViewMenu();return;}
    m.innerHTML='';
    menuHead(m,'view');
    VIEW_FOLD.forEach(function(p){
      var real=$('#'+p[0]);
      if(!real||(viewWasHidden&&viewWasHidden[p[0]])) return;
      var o=document.createElement('button');
      o.className='dbtn vw-opt';o.type='button';
      /* a tile whose word is its state (Faint line) is named in full by
         its aria-label (Between slides: Faint line) */
      o.textContent=p[1]||(real.getAttribute('aria-label')
        ||real.textContent||'Slides').replace(/\s+/g,' ').trim();
      if(real.getAttribute('aria-pressed')==='true'){
        o.setAttribute('aria-pressed','true');
        o.classList.add('on');
      }
      if(real.disabled) o.disabled=true;
      o.title=real.title||'';
      o.addEventListener('click',function(e){
        e.stopPropagation();closeViewMenu();real.click();});
      m.appendChild(o);
    });
    /* a second entry point. Right-clicking the ribbon is where this kind
       of control lives in other applications, but it is not discoverable
       by itself. */
    menuHead(m,'the ribbon itself');
    var gal=document.createElement('button');
    gal.className='dbtn vw-opt';gal.type='button';
    gal.textContent='Ribbon layouts';
    gal.title='Rearrange the ribbon';
    gal.addEventListener('click',function(e){
      e.stopPropagation();closeViewMenu();openRibbonGallery();});
    m.appendChild(gal);
    overlayShow(btn,m);
    floatMenu(btn,m);
  }
  (function(){
    var b=$('#vw-more');
    if(b) b.addEventListener('click',function(e){
      e.stopPropagation();openViewMenu();});
    document.addEventListener('click',function(e){
      var w=$('#vw-morewrap');
      if(w&&!w.contains(e.target)) closeViewMenu();
    });
  })();
  /* the root element, not the deck. A fullscreen element paints only its
     own subtree, and half this app's overlays (the theme picker, colour
     picker, find & replace, tooltips, the playback spotlight) are
     siblings of .deck rather than children of it, so fullscreening .deck
     would hide them. .deck is position:fixed;inset:0 either way, so it
     looks identical. */
  function fullTarget(){
    return document.documentElement;
  }
  function toggleEditFull(){
    try{
      if(!document.fullscreenElement&&fullTarget().requestFullscreen){
        editFull=true;
        deckEl.classList.add('editfull');
        fullTarget().requestFullscreen().catch(function(){
          editFull=false;deckEl.classList.remove('editfull');syncViewBtns();});
      } else if(document.fullscreenElement){
        document.exitFullscreen().catch(function(){});
      }
    }catch(err){}
    syncViewBtns();
  }
  (function(){
    /* no View menu. Rulers, Grid, Full screen and Side toolbar are four
       buttons in the row: each is a stateful toggle, and a toggle whose
       state is only visible after opening a menu is not trusted. Two of
       them are not guides at all. */
    var vsb=$('#vw-versions');
    if(vsb) vsb.addEventListener('click',function(){
      deckEl.classList.toggle('strip-off');
      syncStripBtn();
      applyZoom();          /* the stage just changed width */
    });
    var r=$('#vw-rulers'),g=$('#vw-grid'),sd=$('#vw-side'),f=$('#vw-full');
    if(r) r.addEventListener('click',function(){
      guides.rulers=!guides.rulers;saveGuides();syncViewBtns();syncGuides();});
    if(g) g.addEventListener('click',function(){
      guides.grid=!guides.grid;saveGuides();syncViewBtns();
      renderSlide();});
    var os=$('#vw-other-slides'),oo=$('#vw-other-opts');
    if(os) os.addEventListener('click',function(){toggleOtherSlides();});
    if(oo) oo.addEventListener('click',function(e){
      e.stopPropagation();ovlPanelOpen();});
    /* show/hide, not delete. Only the hiding half says so out loud,
       because nothing else in the editor makes something invisible
       without also removing it. */
    var cgv=$('#vw-guides');
    if(cgv) cgv.addEventListener('click',function(){
      var on=!guidesShown();
      showCustomGuides(on);
      if(!on) toast('Guides hidden');});
    if(sd) sd.addEventListener('click',function(){
      guides.side=!wantSide();
      saveGuides();applySideRibbon();});
    if(f) f.addEventListener('click',toggleEditFull);
    /* leaving full screen by any route (Esc, F11, the OS) must not leave
       the editor stamped with a full-screen class it no longer has */
    document.addEventListener('fullscreenchange',function(){
      if(document.fullscreenElement) return;
      if(!editFull) return;
      editFull=false;
      deckEl.classList.remove('editfull');
      syncViewBtns();applyZoom();
    });
    /* the pointer's position, shown on both rulers */
    if(stage) stage.addEventListener('mousemove',function(e){
      /* where the pointer is, which is what "Paste here" needs. Store
         client coordinates only: converting to slide percentages needs a
         rect, and getBoundingClientRect on every mousemove is too costly.
         The conversion happens once, at the paste. */
      lastCanvasXY={x:e.clientX,y:e.clientY};
      if(!guides.rulers||mode!=='edit') return;
      var slideEl=stage.querySelector('.slide'); if(!slideEl) return;
      var sr=slideEl.getBoundingClientRect();
      if(!sr.width||!sr.height) return;
      rulerCursor.x=(e.clientX-sr.left)/sr.width;
      rulerCursor.y=(e.clientY-sr.top)/sr.height;
      if(rulerCursor.x<0||rulerCursor.x>1) rulerCursor.x=null;
      if(rulerCursor.y<0||rulerCursor.y>1) rulerCursor.y=null;
      /* the light path: shade the selection's extent (it follows a drag
         live) and move the 1px cursor. Never rebuild the ticks, the grid
         or the custom guides from a mousemove (syncGuides() regenerates
         every tick node). */
      rulerPx.w=sr.width;rulerPx.h=sr.height;
      drawRulerSel();
      drawRulerCursor();
    });
    if(stage) stage.addEventListener('mouseleave',function(){
      lastCanvasXY=null;
      rulerCursor.x=rulerCursor.y=null;
      if(guides.rulers&&mode==='edit') drawRulerCursor();
    });
    if(stage) stage.addEventListener('scroll',function(){syncGuides();});
  })();
  (function(){
    var zi=$('#zoom-in'),zo=$('#zoom-out'),zv=$('#zoom-val');
    if(zi) zi.addEventListener('click',function(){
      zoomStep(1.25);});
    if(zo) zo.addEventListener('click',function(){
      zoomStep(1/1.25);});
    if(zv) zv.addEventListener('click',zoomFit);
    /* zooming must not take focus out of a logbook's text, or the caret is
       lost and the next typing goes nowhere. The press zooms and the caret
       stays (the column is kept over the redraw: applyZoom, 57h
       lbKeeping). A text box on a slide is still left by the press, and so
       committed. */
    [zi,zo,zv].forEach(function(b){
      if(b) b.addEventListener('mousedown',function(e){
        var ae=document.activeElement;
        if(ae&&ae.isContentEditable&&ae.classList.contains('lb-tx'))
          e.preventDefault();
      });
    });
    window.addEventListener('resize',function(){
      ribbonW=null;   /* the fit's trusted head (ribbonFitHead) */
      if(!deckEl.hidden&&typeof lbDockZoom==='function') lbDockZoom();
      if(!deckEl.hidden){fitFilmMax();scheduleRibbonFit();scheduleQatFit();}});
    /* the ribbon's height CHANGES now (the contextual format groups
       leave the layout when hidden), and so does the page picker — any
       toolbar reflow resizes the stage, so the page re-fits itself
       rather than waiting for a window resize */
    if(window.ResizeObserver){
      var et=$('#edit-tools');
      /* the ribbon's own box changing is the one signal that catches every
         way it can get narrower: window resize, the docked panel opening,
         the side rail collapsing, and the first real layout after load.
         Without it the bar can be measured at zero width on open, bail
         out, and never compact. */
      if(et) new ResizeObserver(function(){
        ribbonW=null;
        if(deckEl.hidden) return;
        scheduleRibbonFit();
      }).observe(et);
      /* the thin top bar gets the same treatment for the same reason:
         its box changing (window resize, first real layout on open) is
         the one signal that catches every way it can get narrower */
      var qb=$('#deck-qat');
      if(qb){
        var qro=new ResizeObserver(function(){
          if(deckEl.hidden) return;
          scheduleQatFit();
        });
        qro.observe(qb);
        /* and its contents. The bar's own box does not change when a
           control inside it grows (the Autosave label is rewritten after
           fitQat has measured, leaving the bar past its box with the
           Present chevron clipped). Its children are fixed markup, so
           watching them once at boot watches every label. */
        [].forEach.call(qb.children,function(c){qro.observe(c);});
        /* and the open tabs, which app.js moves into this bar while the
           editor is up and out again after: opening or closing a tab
           changes the row's width without changing the bar's */
        var otr=$('#open-tabs-row'); if(otr) qro.observe(otr);
      }
      /* and the tab strip's contents: Style and Object come and go with
         the selection, and a layout rebuilds the tabs, without the
         strip's box changing. Its own rung classes are ignored, or each
         fit would schedule the next. */
      var ts=$('#rbn-tabs');
      if(ts&&window.MutationObserver) new MutationObserver(function(ms){
        if(deckEl.hidden) return;
        for(var i=0;i<ms.length;i++)
          if(ms[i].target!==ts){scheduleQatFit();return;}
      }).observe(ts,{subtree:true,childList:true,attributes:true,
        attributeFilter:['hidden','class']});
    }
    /* the rulers are drawn at the slide's current position, so anything
       that moves the slide must redraw them. The ribbon observer above
       does not see the docked panel opening, closing or being dragged
       wider, which would leave the rulers stranded beside the page.
       Watching the stage catches all of it. */
    if(window.ResizeObserver&&stage){
      new ResizeObserver(function(){
        if(deckEl.hidden) return;
        scheduleGuidesFit();
      }).observe(stage);
    }
    /* a fit measured against the fallback font sticks, because the bar's
       box never changes when the real font finally arrives -- and every
       length the fit remembers was measured in the old one, so it forgets
       them (ribbonFitForget) */
    try{
      if(document.fonts&&document.fonts.ready)
        document.fonts.ready.then(function(){
          ribbonFitForget();
          if(!deckEl.hidden){fitEditRibbon();fitQat();}});
      /* .ready settles once, for the batch in flight at boot. A face that
         arrives later (the bar's mono, first used when the deck opens)
         can widen the bar past its box with nothing to re-judge it.
         MathJax's own faces (MJX*) arrive throughout a session as
         equations are typeset and never set a word on the ribbon, so they
         are ignored. */
      if(document.fonts&&document.fonts.addEventListener)
        document.fonts.addEventListener('loadingdone',function(e){
          var faces=(e&&e.fontfaces)||[];
          var math=faces.length&&[].every.call(faces,function(f){
            return /^["']?MJX/i.test(String(f.family||''));});
          if(!math) ribbonFitForget();
          if(!deckEl.hidden){fitEditRibbon();fitQat();}});
    }catch(e){}
    /* trackpad pinch and ctrl+scroll zoom the page, not the browser (a
       Windows precision-trackpad pinch arrives as a wheel event with
       ctrlKey=true; macOS Chrome does the same, and meta is accepted like
       the editor's other shortcuts). The point under the cursor stays put
       (zoomGlide). A wheel click is 100 and a pinch a few, so a click is
       capped at a gentler step. */
    stage.addEventListener('wheel',function(e){
      if(!(e.ctrlKey||e.metaKey)||mode!=='edit'||deckEl.hidden) return;
      e.preventDefault();
      var d=Math.max(-70,Math.min(70,e.deltaY));
      zoomGlide(zoomNow()*Math.exp(-d*0.002),e.clientX,e.clientY);
    },{passive:false});
    /* over the rest of the open editor (ribbon, film strip, panes) a
       pinch must not browser-zoom the whole app either — swallow it,
       without zooming the page. The pop-up text bar and its bubble float
       over the page: a pinch on one of them is a pinch on the page under
       it, and zooms it as it would beside them. */
    deckEl.addEventListener('wheel',function(e){
      if(!(e.ctrlKey||e.metaKey)||deckEl.hidden) return;
      var done=e.defaultPrevented;      /* the stage's own, above */
      e.preventDefault();
      var t=e.target;
      if(done||mode!=='edit'||!t||!t.closest
         ||!t.closest('.mini-tb,.mini-bubble')) return;
      var d=Math.max(-70,Math.min(70,e.deltaY));
      zoomGlide(zoomNow()*Math.exp(-d*0.002),e.clientX,e.clientY);
    },{passive:false});
    /* ...nor over what belongs to the editor but is drawn outside it (a
       menu, a dialog, the bar of tabs above): the browser would zoom the
       whole window while the editor is the thing on screen */
    document.addEventListener('wheel',function(e){
      if((e.ctrlKey||e.metaKey)&&!deckEl.hidden&&!deckEl.contains(e.target))
        e.preventDefault();
    },{passive:false});
  })();
  (function(){
    var ps=$('#page-strip');
    if(!ps) return;
    /* tiles drawn at their own proportion (a 16:9 slide is a wide box, an
       A4 portrait a tall one), so the row reads without reading.
       applyPage lights the one in use. */
    PAGE_PRESETS.forEach(function(pg){
      var o=document.createElement('button');
      o.className='fx-tile page-tile';o.type='button';
      o.dataset.page=pg.id;
      var ic=document.createElement('span');ic.className='page-ico';
      var k=Math.min(26/pg.aw,18/pg.ah);
      ic.style.width=Math.max(8,Math.round(pg.aw*k))+'px';
      ic.style.height=Math.max(8,Math.round(pg.ah*k))+'px';
      o.appendChild(ic);
      var t=document.createElement('span');
      t.textContent=pageShort(pg);
      o.appendChild(t);
      o.title=pg.label+', '+pg.mm[0]+'\u00d7'+pg.mm[1]+' mm';
      o.addEventListener('click',function(e){
        e.stopPropagation();
        pagePick(pg.id);
      });
      ps.appendChild(o);
    });
    /* any other size */
    var co=document.createElement('button');
    co.className='fx-tile page-tile page-own';co.type='button';
    co.dataset.page='own';
    co.innerHTML='<span class="page-ico page-ico-own"></span>'
      +'<span>Custom size</span>';
    co.title='Type your own width and height';
    co.addEventListener('click',function(e){
      e.stopPropagation();
      pageOwnAsk();
    });
    /* with the slides, before the paper and the posters: the shelf's end
       is off a small window's row */
    ps.insertBefore(co,ps.querySelector('[data-page="a4p"]'));
    var pb=$('#page-scope');
    if(pb) pb.addEventListener('click',function(){
      pageScopeSet(pageScope()==='slide'?'all':'slide');
      pageScopeSync();
    });
  })();
  /* ---- Objects pane (layers v1): list / select / hide / lock ---- */
  /* a name PowerPoint gives every shape ("TextBox 3", "Title 1", "Content
     Placeholder 2") arrives with a .pptx import; it says less than the
     box's own words, so it does not win over them */
  var AUTO_NAME=/^(text ?box|title|subtitle|(content|text|footer|date|slide number|picture|chart|table|vertical text|body) placeholder|placeholder|rectangle|google shape|shape)( \d+)?$/i;
  /* the first n letters of some words, saying so where there are more */
  function labelCut(t,n){
    t=String(t==null?'':t).trim();
    return t.length>n?t.slice(0,n-1).trim()+'\u2026':t;
  }
  function annotLabel(a){
    if(a.states) a=stpSeen(a);   /* as it arrives: 47f */
    /* a name the user gave wins for every kind, text boxes and figure
       frames included */
    if(a.name&&(a.k!=='text'&&a.k!=='cell'||!AUTO_NAME.test(a.name)))
      return a.name;
    if(a.k==='cell'){
      var it=a.ref?resolveRef(a.ref):null;
      return it?it.title:'Empty frame';
    }
    if(a.k==='text'&&a.maths)
      return 'Equation — '
        +(labelCut(String(a.text||'').replace(/\$/g,''),26)||'(empty)');
    if(a.k==='text')
      return (isShapeText(a)?'Shape':'Text')+' — '
        +(labelCut(a.text,26)||'(empty)');
    /* a name the user gave wins over the guessed kind, since a dozen rows
       saying "Shape - box" cannot be navigated */
    if(a.name) return a.name;
    /* its description or file name, which tell two pictures apart */
    if(a.k==='image'){
      var inm=labelCut(a.alt||a.fname,26);
      return inm?'Image \u2014 '+inm:'Image';
    }
    if(a.k==='video') return mediaLabel(a);
    if(a.k==='web') return 'Web page \u2014 '+webHost(a.url);
    if(a.k==='camera') return 'Camera';
    /* the language and first line, which tell two code boxes apart */
    if(a.k==='code')
      return cbLangName(a.lang)+' code \u2014 '
        +(labelCut(String(a.text||'').trim().split('\n')[0],24)||'(empty)');
    /* the words it shows, which tell two HTML boxes apart */
    if(a.k==='html')
      return 'HTML box — '+(labelCut(hbWords(a.html),24)||'(empty)');
    if(a.k==='flip'){
      var nf=flipFrames(a).length;
      return 'Flip book \u2014 '+(nf?(nf+' figure'+(nf===1?'':'s')):'empty');
    }
    if(a.k==='table')
      return 'Table '+((a.rows||[]).length)+'\u00d7'
        +(((a.rows||[])[0]||[]).length);
    if(a.k==='arrow') return a.nohead?'Line':'Arrow';
    if(a.k==='chart'){            /* what is seen of it: 47c, 47e */
      a=chsStart(a);
      return 'Chart \u2014 '+chartKindName(a).toLowerCase()+', '
        +(a.series||[]).filter(function(se){return se&&!se.hide;}).length
        +' series';
    }
    if(typeof mkOf==='function'&&mkOf(a)) return mkName(mkSlide(a),a);
    if(a.k==='draw') return 'Drawing';
    if(a.k==='rect'&&typeof lineIcon==='function'&&lineIcon(a.shape))
      return 'Icon — '+shpNameOf(a.shape).toLowerCase();
    if(a.k==='rect') return 'Shape — '+shpNameOf(a.shape||'rect').toLowerCase();
    return a.k;
  }
  /* ---- Inspector pane registry ----
     At most one inspector pane is open at a time, enforced here rather
     than by each show function keeping its own list of siblings to hide.
     paneShow(id) hides every other pane, paneHide(id) closes one, and
     both re-derive each registered trigger's aria-pressed from the DOM,
     so a new pane needs no sibling selectors. */
  var PANE_IDS=['selpane','animpane','notespane','linkpane','preflight',
    'imgpane','mediapane','chartpane','tablepane','citepane',
    'stdpane','tidypane','flippane','provpane','objhist',
    'cwpane','cdmpane','stppane','flmpane',
    'proofpane','valpane',
    'reviewpane','a11ypane','compane','scrpane','jnpane'];
  var PANE_BTN={selpane:'#objects-btn',animpane:'#vw-anim',
    imgpane:'#hm-images',citepane:'#lb-refs-tab',
    notespane:'#notes-btn,#pr-notes',linkpane:'#vw-linked-pane',reviewpane:'#vw-check',stdpane:'#dsg-std',
    compane:'#comments-btn,#lb-cmpane',
    scrpane:'#cb-scripts',
    cwpane:'#cb-walk',
    cdmpane:'#anim-code',
    chartpane:'#fmt-chart,#anim-steps',stppane:'#anim-steps',
    flmpane:'#fmt-film',
    proofpane:'#lb-proof',
    valpane:'#lb-vals',
    jnpane:'#et-notes'};
  function paneSyncBtns(){
    var on=[];                   /* a button may open one of two */
    Object.keys(PANE_BTN).forEach(function(p){
      var el=$('#'+p);
      $$(PANE_BTN[p]).forEach(function(b){
        /* (the Chart pane's two buttons open a tab of it each) */
        if(el&&!el.hidden&&(p!=='chartpane'
          ||(b.id==='anim-steps')===(chartTab==='steps'))) on.push(b);
        b.setAttribute('aria-pressed',String(on.indexOf(b)>=0));});
    });
    $$('.pane-tab',deckEl).forEach(function(b){
      var el=$('#'+b.dataset.pane);
      b.setAttribute('aria-pressed',String(!!el&&!el.hidden));});
    /* the Versions strip button repaints itself from the pane state */
    if(typeof syncStripBtn==='function') syncStripBtn();
  }
  /* A pane or a field that keeps its keys from the slide's shortcuts lets
     these through: F5, Save and Find are the file's, and left alone the
     browser would answer them, with a reload or its own windows. */
  function keysHeld(e){
    if(e.key==='F5'||((e.ctrlKey||e.metaKey)&&!e.altKey&&!e.shiftKey
       &&/^[sfh]$/i.test(e.key))) return;
    e.stopPropagation();
  }
  /* A pane that builds its controls again after each change. It waits for
     the press or the key that made the change to be over: a button pressed
     to leave a box would be gone before its click, and so would the box
     that Tab goes to. Then the control in hand has the keyboard again: the
     one named `key` (its data-ck), else the one of the same words.
     held(): a build is waiting or a press is on, so no other door may
     build the pane now. */
  function paneRebuild(body,build){
    var down=false,due=0,want=null;
    function named(){
      var n={};
      return $$('button,input,select,textarea',body).map(function(e){
        var k=e.tagName+'|'+(e.dataset.ck||e.title||e.placeholder
          ||e.textContent);
        n[k]=(n[k]||0)+1;
        return {k:k+'|'+n[k],e:e};});
    }
    function run(){
      if(down) return;
      due=0;
      var at=document.activeElement,was=null,pos=null,to=null,key=want;
      want=null;
      named().forEach(function(x){if(x.e===at) was=x.k;});
      if(was&&at.type==='text') pos=[at.selectionStart,at.selectionEnd];
      build();
      named().forEach(function(x){
        if(was?x.k===was:key!=null&&x.e.dataset.ck===key) to=x.e;});
      if(!to||to===document.activeElement) return;
      to.focus({preventScroll:true});
      if(pos) to.setSelectionRange(pos[0],pos[1]);
    }
    function soon(key){
      if(key!=null) want=key;
      clearTimeout(due);due=setTimeout(run,0);
    }
    body.addEventListener('pointerdown',function(){
      if(down) return;
      down=true;
      function up(){
        document.removeEventListener('pointerup',up,true);
        document.removeEventListener('pointercancel',up,true);
        down=false;if(due) soon();
      }
      document.addEventListener('pointerup',up,true);
      document.addEventListener('pointercancel',up,true);
    },true);
    return {soon:soon,held:function(){return down||!!due;}};
  }
  function paneShow(id){
    /* a folded group's pop-up that opened the pane would lie over it */
    $$('.rbn-foldmenu',deckEl).forEach(function(m){
      if(!m.hidden) overlayHide(m);});
    paneTabVisible(id,true);
    var target=$('#'+id),left=target&&target.classList.contains('dock-left');
    PANE_IDS.forEach(function(p){
      if(p===id) return;
      var el=$('#'+p);
      if(el&&el.classList.contains('dock-left')===!!left) el.hidden=true;
    });
    var el2=$('#'+id); if(el2) el2.hidden=false;
    paneSyncBtns();
    syncPaneDock();
  }
  function paneTabVisible(id,on){
    var tab=deckEl.querySelector('.pane-tab[data-pane="'+id+'"]');
    if(!tab) return;
    var hidden={};
    try{hidden=JSON.parse(lsGet('jv-pane-hidden')||'{}');}catch(e){}
    if(!hidden||typeof hidden!=='object') hidden={};
    if(on) delete hidden[id]; else hidden[id]=1;
    lsSet('jv-pane-hidden',JSON.stringify(hidden));
    if(on&&id==='citepane') lsSet('jv-refs-pane-tab','1');
    if(on&&id==='jnpane') lsSet('jv-notes-pane-tab','1');
    tab.hidden=!on;
    if(tab.parentElement.classList.contains('pane-tab-wrap'))
      tab.parentElement.hidden=!on;
    homeShowSync();
  }
  /* Layers and Speaker notes each have a tab down the edge of the slide.
     Home's two tiles for them are there only where that tab is not on
     screen (the side tabs put away, the one tab hidden, or a kind of file
     with no side tabs), so neither is on screen twice. View has both
     either way. */
  function homeShowSync(){
    var host=$('#pane-tabs'),
      off=deckEl.classList.contains('no-pane-tabs')
        ||(!!host&&getComputedStyle(host).display==='none');
    [['#hm-layers','selpane'],['#hm-notes','notespane']].forEach(function(p){
      var b=$(p[0]),
        tab=deckEl.querySelector('.pane-tab[data-pane="'+p[1]+'"]');
      if(!b) return;
      var edge=!!tab&&!off&&!tab.hidden;
      if(b.hidden!==edge) b.hidden=edge;
    });
    if(typeof syncRibbonGroups==='function') syncRibbonGroups();
  }
  function paneHide(id){
    var el=$('#'+id);
    /* already closed is nothing to do. applyPage closes the Versions pane
       on every render of a deck slide, and writing `hidden` onto a hidden
       pane is still a mutation, which the observer below would answer
       with a second syncPaneDock, re-fitting the page twice per slide
       change. Nothing docked or undocked, so the stage keeps its size,
       unless the strip already disagrees with the panes: a pane left open
       through a talk still docks again on the way back to the editor. */
    if(el&&el.hidden){
      paneSyncBtns();
      if((!!dockedPane()&&mode==='edit')!==deckEl.classList.contains('pane-open'))
        syncPaneDock();
      return;
    }
    if(el) el.hidden=true;
    paneSyncBtns();
    syncPaneDock();
  }
  /* Each file keeps its own side panes for the session. A pane opened in
     one file does not follow into the next file opened, where it would
     take room from a slide it was never opened for; going back puts the
     side tabs' panes back. Called on every arrival (openDeck). */
  var panesFile='',panesOfFile={};
  var PANES_BACK=['selpane','notespane','linkpane','citepane','jnpane',
    'animpane'];
  function panesArriving(nm){
    if(!nm||nm===panesFile) return;
    var open=PANE_IDS.filter(function(p){
      var el=$('#'+p);return !!el&&!el.hidden;});
    if(panesFile) panesOfFile[panesFile]=open;
    panesFile=nm;
    var want=panesOfFile[nm]||[];
    open.forEach(function(p){if(want.indexOf(p)<0) paneHide(p);});
    want.forEach(function(p){
      var el=$('#'+p);
      if(!el||!el.hidden||PANES_BACK.indexOf(p)<0) return;
      /* drawn as its side tab draws it */
      paneShow(p);
      if(p==='selpane') renderSelPane();
      else if(p==='notespane'&&typeof renderNotesPane==='function')
        renderNotesPane();
      else if(p==='linkpane'&&typeof renderLinkPane==='function')
        renderLinkPane();
      else if(p==='citepane'&&typeof rpDraw==='function') rpDraw();
      else if(p==='jnpane'&&typeof jnPaneDraw==='function') jnPaneDraw();
    });
  }
  /* the open pane still in its default place, if any (syncPaneDock) */
  function dockedPane(){
    var docked=null;
    $$('.selpane',deckEl).forEach(function(p){
      if(!p.hidden&&p.style.right!=='auto') docked=p;});
    return docked;
  }
  /* ---- one pane open at a time, and the stage makes room for it -------
     Every pane is an .selpane in the stage wrapper. Rather than have each
     one remember to tell the stage, ask the DOM: if any is open, dock.
     Called after anything that opens or closes one. */
  function syncPaneDock(){
    /* Only a pane still in its default place is docked. wirePane sets
       right:auto the moment one is dragged, and a pane deliberately moved
       is floating, so reserving a strip on the right for it would leave a
       gap beside nothing. Dragging it back to the edge, or reopening it,
       docks it again. */
    var docked=null,left=null;
    $$('.selpane',deckEl).forEach(function(p){
      /* a maximised pane is over the page, not beside it: the page keeps
         its size under it for when it is restored */
      if(p.hidden||p.style.right==='auto'||p.classList.contains('pane-max')) return;
      if(p.classList.contains('dock-left')) left=p; else docked=p;
    });
    var was=paneDockState();
    /* reserve the width the pane actually has: it is resizable, and a
       strip sized to the default would leave a widened pane over the
       page again */
    if(docked) paneWSet(Math.round(docked.offsetWidth||232)+'px',
      docked.classList.contains('own-w'));
    deckEl.classList.toggle('pane-open',!!docked&&mode==='edit');
    deckEl.classList.toggle('pane-left-open',!!left&&mode==='edit');
    var lw=left?Math.round(left.offsetWidth||232)+'px':'';
    var ss=$('#story-strip');
    if(stage.style.getPropertyValue('--pane-left-w')!==lw){
      stage.style.setProperty('--pane-left-w',lw);
      if(ss) ss.style.setProperty('--pane-left-w',lw);
    }
    var lt=$('#pane-tabs-left');
    if(lt) lt.style.setProperty('--pane-left-w',lw);
    /* the page is fitted to the stage's width, so the stage changing size
       has to re-fit it, or the slide keeps the size it had before the
       pane opened and the pane lands on top of it. Only then: every slide
       change hides the already-hidden Versions pane, the observer hears
       the write, and each call would re-render every item twice for a
       stage that had not moved. What the dock does to the stage is the
       input: unchanged by this call and the same as the last one fitted
       is no change. (applyZoom does nothing while the deck is hidden or
       has no page, so neither counts as fitted.) */
    var dock=paneDockState();
    if(deckEl.hidden||!stage.querySelector('.slide')){paneDockWas=null;return;}
    if(dock===was&&dock===paneDockWas) return;
    paneDockWas=dock;
    /* a logbook's page, at the zoom it opened with, fitted to the room left
       beside the pane (57h lbDockZoom, design pass 31) */
    if(typeof lbDockZoom==='function') lbDockZoom();
    applyZoom();
  }
  var paneDockWas=null;
  function paneDockState(){
    return [deckEl.classList.contains('pane-open'),
      deckEl.classList.contains('pane-left-open'),
      stage.style.getPropertyValue('--pane-left-w'),paneWNow,mode].join('|');
  }
  /* The pane's width, written on what reads it. deck.css sizes four
     things by --pane-w: the stage's right padding, a pane's own default
     width, the edge tabs beside an open pane, and the end of the story
     strip that the pane lies over. A custom property on
     the deck is inherited by every element in the editor, so each step of
     dragging a pane's edge would restyle all of them. It is written on
     those elements instead. deck.css's .deck{--pane-w:272px}
     is the value before the first write. `own`: a pane with a width of its
     own (.own-w), wider while it has code in it. The rest of the page makes
     room for it, and no pane takes its width from it. */
  var paneWNow='';
  function paneWSet(v,own){
    if(v===paneWNow) return;
    paneWNow=v;
    $$('.deck-stage,'+(own?'':'.selpane,')+'.pane-tabs,.story-strip',deckEl)
      .forEach(function(el){el.style.setProperty('--pane-w',v);});
  }
  /* Five panes are opened from eight places between them, and one of them
     forgetting to dock would put us straight back to a pane covering the
     page. So WATCH the attribute instead of trusting the call sites. */
  (function(){
    if(!window.MutationObserver) return;
    var t=null;
    var ob=new MutationObserver(function(){
      clearTimeout(t);t=setTimeout(syncPaneDock,0);
    });
    $$('.selpane',deckEl).forEach(function(p){
      ob.observe(p,{attributes:true,attributeFilter:['hidden']});});
  })();
  /* every folder name in use on this slide, in the order items appear */
  function folderNames(s){
    var seen={},out=[];
    ((s&&s.annots)||[]).forEach(function(a){
      if(a&&a.fold&&!seen[a.fold]){seen[a.fold]=1;out.push(a.fold);}});
    return out;
  }
  /* The Layers pane is also the timeline. It is already open while
     editing, already lists everything on the slide, and already carries
     the eye that decides whether a thing is seen. A build is the same
     question asked about a moment rather than the whole slide, and
     answering both in one list makes a swap (this picture, then that one)
     visible. */
  var spByBuild=false;
  /* The actions menu: the pane's twelve verbs as rows of one popover,
     built on open so each row's enabling reflects the current selection,
     and opened through the one transient-menu owner so it closes on
     Escape or a click away. A row that opens a further chooser (Every
     instance, Match) anchors it to the Actions button. */
  var spActMenu=null,spActBtn=null;
  /* The menu closes when its anchor goes. The pane rebuilds its whole
     list on any change, which destroys the button this popover hangs
     under, and the pane's own buttons stop propagation so the owner's
     outside-click never reaches it. Without this the popover would stay
     floating over the canvas, anchored to a detached node. */
  function closeSpActions(){
    var m=spActMenu; if(!m) return;
    spActMenu=null;spActBtn=null;
    overlayHide(m);if(m.parentNode) m.remove();
  }
  function spActionsBoot(){
    var pane=$('#selpane'); if(!pane) return;
    pane.addEventListener('click',function(e){
      if(!spActMenu) return;
      if(spActMenu.contains(e.target)) return;
      if(spActBtn&&(e.target===spActBtn
        ||(spActBtn.contains&&spActBtn.contains(e.target)))) return;
      closeSpActions();
    },true);
  }
  function openSpActions(btn,acts){
    if(spActMenu){
      var was=spActMenu; spActMenu=null;spActBtn=null;
      if(!was.hidden){overlayHide(was);was.remove();return;}
      was.remove();
    }
    var m=document.createElement('div');
    m.className='sh-menu opt-panel opt-list sp-actions';
    acts.forEach(function(x){
      if(!x.on) return;
      if(x.label==='-'){menuHead(m,x.title);return;}
      var b=document.createElement('button');
      b.type='button';b.className='dbtn vw-opt';
      b.innerHTML=x.label;b.title=x.title;
      b.addEventListener('click',function(e){
        e.stopPropagation();
        overlayHide(m);
        x.fn(btn);
      });
      m.appendChild(b);
    });
    /* inside the editor's layer, like every other runtime menu */
    ((typeof deckEl!=='undefined'&&deckEl)||document.body).appendChild(m);
    spActMenu=m;spActBtn=btn;
    overlayShow(btn,m);floatMenu(btn,m);
  }
  function renderSelPane(){
    var pane=$('#selpane'),list=$('#selpane-list');
    if(!pane||pane.hidden||!list) return;
    closeSpActions();          /* its anchor is about to be destroyed */
    list.innerHTML='';
    var s=pres.slides[cur];
    var ann=(s&&s.annots)||[];
    if(!ann.length){
      list.innerHTML='<div class="selpane-empty">Nothing here yet.</div>';
      return;
    }
    /* a board and a logbook have no clicks, so no order and no steps */
    var clicks=!isStarboard()&&!isLogbook();
    /* handlers resolve the current slide's annot at event time (never a
       closure) — the pane can't mutate or repaint a stale slide */
    function liveAnnot(i){
      var s2=pres.slides[cur];
      return (s2&&s2.annots||[])[i]||null;
    }
    /* three states, one button: not locked, position, fully, then back to
       not locked. Two locks are what people mean (see the locks section),
       and a second button for the rarer one would cost this narrow row a
       quarter of its width. The tooltip names the current state and what
       the click does next. */
    function cycleLock(i){
      var a2=liveAnnot(i);
      if(!a2){renderSelPane();return;}
      var m=lockMode(a2);
      if(m==='') a2.lock='pos';
      else if(m==='pos') a2.lock=1;
      else delete a2.lock;
      markDirty();
      var l=stage.querySelector('.annot-layer');
      if(l){renderAnnots(l,pres.slides[cur]);paintSel(l);}
      renderSelPane();
      if(typeof showFmt==='function') showFmt();   /* refreshes the ribbon's readout */
    }
    function toggleFlag(i,flag){
      var a2=liveAnnot(i);
      if(!a2){renderSelPane();return;}
      var s2=pres.slides[cur],was=a2[flag],
        ends=flag==='hide'?tiedEnds(s2):null;
      (flag==='hide'?mkWith(s2,[i]):[i]).forEach(function(j){
        var x=s2.annots[j];
        if(was) delete x[flag]; else x[flag]=1;});
      if(ends) tiesStay(s2,ends);
      markDirty();
      var l=stage.querySelector('.annot-layer');
      /* a hidden thing is not selected: otherwise the contextual bar stays
         up for an object no longer on the canvas, and Duplicate makes a
         hidden copy */
      if(flag==='hide'&&a2.hide&&selSet.indexOf(i)>=0){
        selSet=selSet.filter(function(x){
          return !(liveAnnot(x)||{}).hide;});
        selAnnot=selSet.length?selSet[0]:null;
        if(l){renderAnnots(l,pres.slides[cur]);paintSel(l);}
        if(typeof showFmt==='function') showFmt();
        renderSelPane();
        return;
      }
      if(l){renderAnnots(l,pres.slides[cur]);paintSel(l);}
      renderSelPane();
    }
    function rowEl(a,i){
      var r=document.createElement('div');
      r.className='sp-row'+(selSet.indexOf(i)>=0?' sel':'')
        +(a.hide?' offrow':'');
      var k=document.createElement('span');
      k.className='sp-kind k-'+a.k;r.appendChild(k);
      var t=document.createElement('span');t.className='sp-t';
      t.textContent=annotLabel(a);
      t.title=t.textContent+' \u2014 double-click to rename';
      /* double-click to rename, the way the group folders above already
         work. Clearing it puts the kind-derived name back rather than
         leaving a blank row. */
      t.addEventListener('dblclick',function(e){
        e.stopPropagation();
        var inp=document.createElement('input');
        inp.className='sp-rename';inp.type='text';
        inp.value=(liveAnnot(i)||{}).name||'';
        inp.placeholder=annotLabel(a);
        t.replaceWith(inp);inp.focus();inp.select();
        var done=false;
        function commit(ok){
          if(done) return; done=true;
          var a3=liveAnnot(i);
          if(ok&&a3){
            var v=inp.value.trim();
            if(v) a3.name=v; else delete a3.name;
            markDirty();
          }
          renderSelPane();
        }
        inp.addEventListener('blur',function(){commit(true);});
        inp.addEventListener('keydown',function(e2){
          e2.stopPropagation();
          if(e2.key==='Enter'){e2.preventDefault();commit(true);}
          else if(e2.key==='Escape'){e2.preventDefault();commit(false);}
        });
      });
      r.appendChild(t);
      var eye=document.createElement('button');
      eye.className='sp-act'+(a.hide?' on':'');eye.type='button';
      eye.innerHTML=bic('eye');
      /* hidden means hidden from the editor, the show, the PDF and the
         PowerPoint alike. It is how a spare is kept on a slide. */
      eye.title=a.hide?'Show it again'
        :'Hide it: not shown while editing, presenting or in exports';
      eye.setAttribute('aria-label',a.hide?'Show':'Hide');
      eye.addEventListener('click',function(e){
        e.stopPropagation();toggleFlag(i,'hide');});
      r.appendChild(eye);
      var lm=lockMode(a);
      var lk=document.createElement('button');
      lk.className='sp-act'+(lm?' on':'')+(lm==='pos'?' half':'');
      lk.type='button';
      lk.innerHTML=bic(lm==='pos'?'pin':lm?'lock':'unlock');
      lk.title=lm===''
        ? 'Not locked. Click to lock its position'
        : lm==='pos'
        ? 'Position locked. Click to lock it fully'
        : 'Fully locked. Click to unlock';
      lk.setAttribute('aria-label',
        lm===''?'Lock position':lm==='pos'?'Lock fully':'Unlock');
      lk.addEventListener('click',function(e){
        e.stopPropagation();cycleLock(i);});
      r.appendChild(lk);
      /* the build, on the row: a number readable down the list (which
         click this arrives on) and, when it has one, the click it leaves
         on after an arrow. A dot means "on the slide from the start",
         which is most things. Clicking it opens the one popover that sets
         both ends. */
      if(clicks) r.appendChild(stepBtn(a,i));
      r.addEventListener('click',function(ev){
        if(!liveAnnot(i)){renderSelPane();return;}
        var l=stage.querySelector('.annot-layer');
        /* ctrl-click builds a multi-selection right in the pane, which
           is what makes Group up in the toolbar reachable from here */
        if(l) selectAnnot(l,i,ev.ctrlKey||ev.metaKey);
        renderSelPane();
      });
      /* the object's own menu, or that of all the rows selected when this
         is one of them */
      r.addEventListener('contextmenu',function(ev){
        var l=stage.querySelector('.annot-layer');
        if(!l||!liveAnnot(i)||ev.target.tagName==='INPUT') return;
        ev.preventDefault();
        if(selSet.indexOf(i)<0){selectAnnot(l,i);renderSelPane();}
        openCanvasMenu(l,pres.slides[cur],ev);
      });
      if(i===selAnnot) requestAnimationFrame(function(){
        if(r.isConnected) r.scrollIntoView({block:'nearest'});});
      return r;
    }
    function stepBtn(a,i){
      var inf=spStepInfo(s,a);
      var bg=document.createElement('button');
      bg.className='sp-step'+(inf.n!=null?' on':'')
        +(inf.tie?' tied':'');
      bg.type='button';
      var lab=(inf.n!=null?String(inf.n):'\u00b7')
        +(inf.out!=null?('\u2192'+inf.out):'');
      /* the icon is trusted bic()/fxIcon() markup; the number is a
         number this function computed, never anything typed */
      bg.innerHTML=(inf.tie?bic('flipbook')
        :(inf.type?fxIcon(inf.type):bic('none')))
        +'<span class="sp-stepn">'+lab+'</span>';
      bg.title=spStepTitle(inf);
      bg.setAttribute('aria-label',bg.title);
      bg.setAttribute('data-step',i);
      bg.addEventListener('click',function(e){
        e.stopPropagation();
        var l3=stage.querySelector('.annot-layer');
        if(l3) selectAnnot(l3,i,false);
        renderSelPane();
        openStepMenu(i,spStepAt(i,bg));
      });
      return bg;
    }
    /* pane header actions: group/ungroup/duplicate act on the pane's
       selection, so organising happens where you are looking */
    /* ---- The bar, with a small organising strip ----
       The list is the pane, so the bar over it holds what can be done now:
       the view toggle and pointing mode always, the five organising verbs
       and More with something selected, each only where it applies. More
       holds the less frequent reuse tools. */
    var bar2=document.createElement('div');bar2.className='sp-tools';
    var selN=selSet.filter(function(i){return typeof i==='number';});
    function tool(label,title,on,fn){
      var b=document.createElement('button');
      /* innerHTML: the labels are fixed strings written just below,
         carrying bic() icons before their words */
      b.className='dbtn sp-tool';b.innerHTML=label;b.title=title;
      b.disabled=!on;
      b.addEventListener('click',function(e){e.stopPropagation();fn(b);});
      bar2.appendChild(b);
      return b;
    }
    /* the timeline view. Layers is stacking order, the right default.
       Once every row carries a build number, the same list read in
       playback order does the animation pane's job in place, so it is a
       toggle and not a fourth panel to keep in step. */
    if(clicks) tool(bic(spByBuild?'objects':'play')
      +(spByBuild?' By layer':' By click'),
      spByBuild
        ? 'Show what is in front of what'
        : 'Show in the order things appear, one heading per click',
      true,
      function(){spByBuild=!spByBuild;renderSelPane();});
    /* the click-everything mode, reachable from the list of the things
       you would be clicking */
    if(clicks) tool(bic('appear')+' Quick animate',
      'Click objects in the order they should appear, then Finish',
      ann.length>=1&&typeof seqArmStart==='function',
      function(){seqArmStart();});
    var inGrp=selGroups().length>0;
    /* Folders and groups are both organization only. Groups add a colour
       and whole-group eye/lock controls; folders remain the lighter label. */
    function newFolder(){
      askText({title:'New folder',label:'Call this folder',
        value:'Folder '+(folderNames(s).length+1),ok:'File them'},
      function(nm){
        if(nm===null) return;
        nm=nm.trim(); if(!nm) return;
        selN.forEach(function(i){if(s.annots[i]) s.annots[i].fold=nm;});
        markDirty();renderSelPane();
        toast(selN.length+' item'+(selN.length===1?'':'s')+' filed under '
          +'“'+nm+'”');
      });
    }
    function outFolder(){
      selN.forEach(function(i){
        if(s.annots[i]) delete s.annots[i].fold;});
      markDirty();renderSelPane();
    }
    /* there only while the selection can use it */
    function quickTool(ic,label,title,on,fn){
      if(on) tool(bic(ic)+' '+label,title,true,fn);
    }
    quickTool('group','Group','Group selected items (Ctrl+G)',selN.length>=2,
      function(){groupSel();renderSelPane();});
    quickTool('unlink','Ungroup','Ungroup selected items (Ctrl+Shift+G)',inGrp,
      function(){ungroupSel();renderSelPane();});
    quickTool('copy','Duplicate','Duplicate selected items',selN.length>=1,
      function(){dupAnnots(selN);});
    quickTool('frame','New folder','Put the selected items in a named '
      +'folder',selN.length>=1,newFolder);
    quickTool('exit','Out of folder','Take selected items out of their folder',
      selN.some(function(i){return s.annots[i]&&s.annots[i].fold;}),outFolder);
    /* Everything else is a row of the one menu: these are reuse and
       inspection verbs, not everyday Layers filing. */
    var acts=[];
    function act(label,title,on,fn){
      acts.push({label:label,title:title,on:on,fn:fn});}
    /* ---- Reuse, where the user is already looking ----
       Components, per-object history, the provenance pane and the two
       point-at-it matching verbs are otherwise reachable only from a
       canvas right-click or the contextual Object tab. Every row calls
       the same function its right-click row calls, and a row the selection
       cannot answer is left out. */
    act('-','reuse what is selected',true,null);
    /* the primary selection, the same subject the ribbon and the two
       inspector panes take — a group's last array member is not
       necessarily the item you clicked */
    var prim=(typeof selAnnot==='number')?ann[selAnnot]:null;
    var primInst=(prim&&prim.cmp&&prim.cinst)?prim:null;
    /* the ribbon's split button, as two rows */
    act(bic('plus')+' Add a clone',
      'Clone the selection: change one and the others follow',
      selN.length>=1,
      function(){cmpCloneNow();});
    act(bic('menu')+' Clone options',
      'What the clones share, and where the clone goes',selN.length>=1,
      function(b){cmpAddMenu(b);});
    act(bic('link')+' Link…',
      'Link the selected objects so their size stays the same',
      selN.length>=2&&!primInst,function(b){cmpLinkPop(b);});
    act(bic('unlink')+' Unlink',
      'Make the selected clones or linked objects ordinary objects again',
      !!primInst,function(){cmpUnlinkSel();});
    act(bic('locate')+' Its clones',
      'Every place this clone is; pick one to go there',!!primInst,
      function(b){cmpInstMenu(primInst.cmp,b);});
    act(bic('history')+' History',
      'This object\u2019s earlier states, each with a button to restore '
      +'it',
      !!prim,function(){showObjHist();});
    act(bic('tree')+' Where from',
      'This figure\u2019s notebook, cell and lineage, and whether it has '
      +'changed',
      !!(prim&&provRef(prim)),function(){showProvPane();});
    act(bic('swap')+' Match ▾',
      'Copy one object\u2019s look to others, and what is matched',
      selN.length>=1,function(b){matchMenuAt(b);});
    if(selN.length){
      var more=tool(bic('menu')+' More ▾',
        'Link, clone, inspect, or match what is selected',true,
        function(b){openSpActions(b,acts);});
      more.setAttribute('aria-haspopup','true');
      more.setAttribute('aria-expanded','false');
    }
    list.appendChild(bar2);
    /* in playback order. Folders and groups are ignored here: they answer
       "what is this filed under", and this view answers "when does it
       happen". Everything with no build of its own is listed once at the
       top, under the click it is already there for. */
    if(spByBuild&&clicks){
      var rows=spByStop(s);
      rows.forEach(function(grp){
        var h=document.createElement('div');
        h.className='hd-lab';
        h.textContent=grp.head;
        list.appendChild(h);
        if(!grp.items.length){
          var e2=document.createElement('div');
          e2.className='selpane-empty';
          e2.textContent='Nothing appears on this click';
          list.appendChild(e2);
          return;
        }
        grp.items.forEach(function(i3){
          var r3=rowEl(ann[i3],i3);
          if(grp.leaving.indexOf(i3)>=0) r3.classList.add('sp-leaving');
          list.appendChild(r3);
        });
      });
      return;
    }
    /* Named folders first — filing, not grouping. Renaming one renames
       it on every item in it, because the name is the folder (there is no
       folder object to rename). */
    folderNames(s).forEach(function(fname){
      var fw=document.createElement('div');fw.className='sp-folder sp-fold2';
      var fi=document.createElement('span');fi.className='sp-fico';
      fi.innerHTML=bic('frame');fw.appendChild(fi);
      var fn=document.createElement('span');
      fn.className='sp-t sp-gname';fn.textContent=fname;
      fn.title=fname+' \u2014 double-click to rename this folder';
      fn.addEventListener('dblclick',function(e){
        e.stopPropagation();
        askText({title:'Rename this folder',value:fname,
          note:'Empty takes the items out of it',ok:'Rename'},
        function(nm){
        if(nm===null) return;
        nm=nm.trim();
        (s.annots||[]).forEach(function(a){
          if(a&&a.fold===fname){
            if(nm) a.fold=nm; else delete a.fold;}});
        markDirty();renderSelPane();
        });
      });
      fw.appendChild(fn);
      var fsel=document.createElement('button');
      fsel.className='sp-act';fsel.type='button';
      fsel.innerHTML=bic('locate');
      fsel.title='Select everything in this folder';
      fsel.setAttribute('aria-label','Select everything in this folder');
      fsel.addEventListener('click',function(e){
        e.stopPropagation();
        var hit=[];
        (s.annots||[]).forEach(function(a,i){
          if(a&&a.fold===fname&&!lockedAll(a)) hit.push(i);});
        if(!hit.length) return;
        selSet=hit;selAnnot=hit[hit.length-1];
        var l2=stage.querySelector('.annot-layer');
        if(l2) paintSel(l2);
        lastSelSig='';showFmt();renderSelPane();
      });
      fw.appendChild(fsel);
      list.appendChild(fw);
      (s.annots||[]).forEach(function(a,i){
        if(!a||a.fold!==fname) return;
        var r=rowEl(a,i);r.classList.add('sp-infold');
        list.appendChild(r);
      });
    });
    /* GROUPS come next, as folders: a coloured chip, a name you can
       change, and the members indented under it */
    var seen={},orderG=[];
    ann.forEach(function(a2){
      if(a2&&a2.grp!=null&&!seen[a2.grp]){
        seen[a2.grp]=1;orderG.push(a2.grp);}
    });
    orderG.forEach(function(g){
      var meta=(s.grpmeta||{})[g]||{};
      var f=document.createElement('div');f.className='sp-folder';
      var chip=document.createElement('button');
      chip.className='sp-gcol';chip.type='button';
      chip.style.background=meta.color||GRP_COLORS[0];
      chip.title='Group colour — click to change';
      chip.setAttribute('aria-label','Group colour');
      chip.addEventListener('click',function(e){
        e.stopPropagation();
        var cur2=GRP_COLORS.indexOf(meta.color||GRP_COLORS[0]);
        grpMeta(s,g).color=GRP_COLORS[(cur2+1)%GRP_COLORS.length];
        markDirty();renderSelPane();
      });
      f.appendChild(chip);
      var nm=document.createElement('span');nm.className='sp-t sp-gname';
      nm.textContent=meta.name||('Group '+g);
      nm.title='Double-click to rename';
      nm.addEventListener('dblclick',function(){
        askText({title:'Name this group',value:meta.name||('Group '+g),
          ok:'Rename'},function(v){
          if(v!=null){grpMeta(s,g).name=v.trim();markDirty();renderSelPane();}
        });
      });
      f.appendChild(nm);
      var rn=document.createElement('button');
      rn.className='sp-act';rn.type='button';rn.innerHTML=bic('pen');
      rn.title='Rename this group';
      rn.setAttribute('aria-label','Rename this group');
      rn.addEventListener('click',function(e){
        e.stopPropagation();
        askText({title:'Name this group',value:meta.name||('Group '+g),
          ok:'Rename'},function(v){
          if(v!=null){grpMeta(s,g).name=v.trim();markDirty();renderSelPane();}
        });
      });
      f.appendChild(rn);
      var members=[];ann.forEach(function(a2,i2){
        if(a2&&a2.grp===g) members.push(i2);});
      var allHidden=members.length&&members.every(function(i2){
        return !!ann[i2].hide;});
      var eye=document.createElement('button');
      eye.className='sp-act'+(allHidden?' on':'');eye.type='button';
      eye.innerHTML=bic('eye');
      eye.title=allHidden?'Show every item in this group':'Hide this whole group';
      eye.setAttribute('aria-label',allHidden?'Show group':'Hide group');
      eye.addEventListener('click',function(e){
        e.stopPropagation();
        var ends=tiedEnds(s);
        mkWith(s,members).forEach(function(i2){
          if(allHidden) delete ann[i2].hide; else ann[i2].hide=1;});
        tiesStay(s,ends);
        if(!allHidden){selSet=selSet.filter(function(i2){
          return members.indexOf(i2)<0;});
          selAnnot=selSet.length?selSet[selSet.length-1]:null;}
        markDirty();var l=stage.querySelector('.annot-layer');
        if(l){renderAnnots(l,s);paintSel(l);}showFmt();renderSelPane();
      });
      f.appendChild(eye);
      var modes=members.map(function(i2){return lockMode(ann[i2]);});
      var gm=modes.length&&modes.every(function(m){return m==='all';})?'all'
        :modes.length&&modes.every(function(m){return m==='pos';})?'pos':'';
      var gl=document.createElement('button');
      gl.className='sp-act'+(gm?' on':'')+(gm==='pos'?' half':'');
      gl.type='button';gl.innerHTML=bic(gm==='pos'?'pin':gm?'lock':'unlock');
      gl.title=gm==='all'?'Unlock this whole group'
        :gm==='pos'?'Fully lock this whole group':'Lock this group’s positions';
      gl.setAttribute('aria-label',gl.title);
      gl.addEventListener('click',function(e){
        e.stopPropagation();var next=gm==='all'?'':gm==='pos'?'all':'pos';
        members.forEach(function(i2){
          if(next) ann[i2].lock=next==='all'?1:'pos';else delete ann[i2].lock;});
        markDirty();var l=stage.querySelector('.annot-layer');
        if(l){renderAnnots(l,s);paintSel(l);}showFmt();renderSelPane();
      });
      f.appendChild(gl);
      var dp=document.createElement('button');
      dp.className='sp-act';dp.type='button';dp.innerHTML=bic('copy');
      dp.title='Duplicate the whole group';
      dp.setAttribute('aria-label','Duplicate the whole group');
      dp.addEventListener('click',function(e){
        e.stopPropagation();
        var idxs=[];ann.forEach(function(a2,i2){
          if(a2&&a2.grp===g) idxs.push(i2);});
        dupAnnots(idxs);
      });
      f.appendChild(dp);
      f.addEventListener('click',function(){
        var l=stage.querySelector('.annot-layer');
        var all=[];
        ann.forEach(function(a2,i2){
          if(a2&&a2.grp===g&&!lockedAll(a2)) all.push(i2);});
        if(l&&all.length) selectMany(l,all);
        renderSelPane();
      });
      list.appendChild(f);
      for(var i2=ann.length-1;i2>=0;i2--)
        if(ann[i2]&&ann[i2].grp===g&&!ann[i2].fold){
          var r2=rowEl(ann[i2],i2);
          r2.classList.add('sp-ing');
          r2.style.borderLeftColor=meta.color||GRP_COLORS[0];
          list.appendChild(r2);
        }
    });
    /* and finally everything filed nowhere. An item already listed under
       a named folder above must not appear twice. */
    for(var i=ann.length-1;i>=0;i--)
      if(!ann[i]||(ann[i].grp==null&&!ann[i].fold))
        list.appendChild(rowEl(ann[i],i));
  }
  /* ---- What the build column says ----
     One reader, used by the row badge, its tooltip and the timeline view,
     so they cannot disagree about which click something happens on. It
     counts stops, not build numbers: a flip book with a build of its own
     puts its frames straight after itself, so a build behind one sits
     later in the sequence than its number says. That is the number the
     space bar counts, so it is the one shown. */
  function spStepInfo(s,a){
    var out={n:null,type:null,out:null,tie:null};
    if(!a) return out;
    var bs=slideBuildSteps(s),pl=flipPlan(s);
    function stopOf(order){
      var st=bs.map[order];
      if(st==null) return null;
      var sp=pl.stop[st];
      return ((sp==null?st:sp)|0)+1;
    }
    if(a.anim){
      out.type=a.anim.type||'fade';
      out.n=stopOf(a.anim.order||0);
    }
    var o=animOut(a);
    if(o!=null) out.out=stopOf(o);
    out.tie=tieWhat(s,a);
    /* a tied object still arrives on a click, someone else's, and the
       column must say which. A dot beside a link icon would read as "no
       build". The arithmetic is the reveal's: base plus the series'
       position, so this number and the space bar agree. */
    if(out.n==null&&out.tie){
      var t2=seriesTie(a);
      if(t2){
        var ch=annotByOid(s,t2.id);
        var si=ch?chartSeriesNames(ch).indexOf(t2.at):-1;
        var bb=(si<0)?null:stepBase(s,ch);
        if(bb!=null) out.n=(bb+si)+1;
      } else if(a.fb&&a.fbf!=null){
        var bk=null;
        ((s&&s.annots)||[]).forEach(function(x){
          if(!bk&&x&&x.k==='flip'&&x.fid===a.fb) bk=x;});
        var fb=bk?stepBase(s,bk):null;
        if(fb!=null) out.n=(fb+(a.fbf|0))+1;
      }
    }
    return out;
  }
  function spStepTitle(inf){
    var t=inf.tie
      ? ('Arrives with '+inf.tie)
      : inf.n==null
      ? 'On the slide from the start'
      : ('Arrives on click '+inf.n
         +(inf.type&&inf.type!=='none'?(' \u2014 '+fxName(inf.type)):''));
    if(inf.out!=null) t+=', and goes on click '+inf.out;
    return t+'. Click to change it.';
  }
  /* the slide read as a sequence: one group per stop, plus the things
     that were never given a build and are simply there */
  function spByStop(s){
    var ann=(s&&s.annots)||[];
    var bs=slideBuildSteps(s),pl=flipPlan(s);
    function stopOf(order){
      var st=bs.map[order];
      if(st==null) return null;
      var sp=pl.stop[st];
      return (sp==null?st:sp)|0;
    }
    var n=Math.max(1,pl.count);
    var groups=[];
    var start=[];
    ann.forEach(function(a,i){if(a&&!a.anim) start.push(i);});
    groups.push({head:'on the slide to begin with',items:start,
      leaving:[]});
    for(var k=0;k<n;k++){
      var items=[],leaving=[];
      ann.forEach(function(a,i){
        if(!a) return;
        if(a.anim&&stopOf(a.anim.order||0)===k) items.push(i);
        var o=animOut(a);
        if(o!=null&&stopOf(o)===k&&items.indexOf(i)<0){
          items.push(i);leaving.push(i);}
        /* the click it moves along a path on */
        if(typeof animPaths==='function'&&items.indexOf(i)<0
           &&animPaths(a).some(function(q){return stopOf(q.p.at)===k;}))
          items.push(i);
      });
      groups.push({head:'click '+(k+1),items:items,leaving:leaving});
    }
    return groups;
  }
  /* ---- One popover for both ends of a build ----
     Modelled on the series-tie panel: a floating .canvas-menu of rows
     that re-renders rather than closing, because "arrives on a click" and
     "goes on a click" are two answers to one question, and closing after
     the first would make a swap two visits. It is not the ribbon's effect
     gallery, which is about the selection and lives beside its button;
     this one is about the row clicked and stands next to it. */
  function spStepClose(){
    var p=$('#step-menu'); if(p) p.remove();
  }
  /* The list is drawn again at every change, so the button that was pressed
     is gone: this is the one in its place, for a menu to hang from. */
  function spStepAt(idx,was){
    return $('#selpane .sp-step[data-step="'+idx+'"]')||was;
  }
  function openStepMenu(idx,atEl){
    spStepClose();
    var s=pres.slides[cur];
    var a=s&&(s.annots||[])[idx];
    if(!a) return;
    var m=document.createElement('div');
    m.className='sh-menu canvas-menu';m.id='step-menu';
    function rowIn(label,fn,title,icon,on){
      var b=document.createElement('button');
      b.className='dbtn vw-opt'+(on?' on':'');
      if(icon) b.innerHTML=icon+' ';
      b.appendChild(document.createTextNode(label));
      if(title) b.title=title;
      b.setAttribute('role','menuitem');
      b.addEventListener('click',function(e){e.stopPropagation();fn();});
      m.appendChild(b);
      return b;
    }
    function commit(){
      markDirty();renderSlide();renderFilm();
      if(typeof animPaneSync==='function') animPaneSync();
      renderSelPane();build();
    }
    function live(){return (pres.slides[cur].annots||[])[idx]||{};}
    function build(){
      m.innerHTML='';
      var a2=live();
      menuHead(m,'\u201c'+String(annotLabel(a2)).slice(0,24)+'\u201d arrives');
      var tie=tieWhat(pres.slides[cur],a2);
      if(tie){
        /* a tied object's moment is not this menu's to set -- saying so
           beats offering rows that would silently fight the tie */
        var note=document.createElement('div');
        note.className='selpane-empty';
        note.textContent='with '+tie+'. Change that from its own '
          +'right-click menu.';
        m.appendChild(note);
      } else {
        rowIn('On the slide from the start',function(){
          animGoes(live());commit();
        },'No animation',bic('none'),!a2.anim);
        rowIn('On a click',function(){
          var a3=live();
          if(!a3.anim)
            a3.anim={type:'fade',order:nextAnimOrder(pres.slides[cur])};
          commit();
        },'Arrives on a click of its own',bic('locate'),!!a2.anim);
        if(a2.anim) how(false,fxNow(a2).t);
      }
      var a4=live();
      /* offered even when the object has no build of its own: "simply
         there, then gone" is the commonest half of a swap */
      if(!animSeq(pres.slides[cur]).length&&!animOut(a4)) return;
      menuHead(m,'and then');
      var nowOut=animOut(a4);
      rowIn('Stays on the slide',function(){
        animStays(live());
        commit();
      },'It does not leave until the slide changes',bic('none'),
        nowOut==null);
      /* every click something arrives on, bullets included */
      var s4=pres.slides[cur],ac=arrivalClicks(s4,idx,'out'),hit=false;
      var pl4=flipPlan(s4);
      ac.list.forEach(function(x){
        if(ac.now===x.c) hit=true;
        var n4=pl4.stop[x.c]; if(n4==null) n4=x.c;
        rowIn('Goes when '+x.who.slice(0,34)+' arrives',function(){
          claimSet(s4,ac.tl,idx,'out',x.c);
          commit();
        },'One click swaps them (click '+(n4+1)+')',
          bic('exit'),ac.now===x.c);
      });
      rowIn('Goes on one more click at the end',function(){
        claimSet(s4,ac.tl,idx,'out',null);
        commit();
      },'Adds a click on which only this object leaves',bic('exit'),
        nowOut!=null&&!hit);
      if(nowOut!=null) how(true,fxNow(a4,true).t);
    }
    /* which effect it is, and the way to all of them. They are given to what
       is selected, so this object is. */
    function how(out,t){
      rowIn((out?'Leaves: ':'Arrives: ')+fxName(t,out)+'\u2026',function(){
        var l=stage.querySelector('.annot-layer');
        spStepClose();
        if(l) selectAnnot(l,idx);
        fxpOpen(spStepAt(idx,atEl),out);
      },'Choose how it '+(out?'leaves':'arrives'),fxIcon(t),false);
    }
    build();
    deckEl.appendChild(m);
    overlayShow(atEl,m);
    floatMenu(atEl,m);
  }
  var GRP_COLORS=['#39a9c0','#ff6b57','#f0a848','#46a892','#a07be0',
    '#8ba0b2'];
  function grpMeta(s,g){
    s.grpmeta=s.grpmeta||{};
    return s.grpmeta[g]=s.grpmeta[g]||{};
  }
  /* the pane's own Duplicate. Same clone (see the clones section) with a
     tighter offset, because these rows are read side by side with the
     canvas. cloneAnnots already gives a copied group one fresh id and
     copies its name/colour, so doing that again here would leave orphaned
     grpmeta. A locked item is cloned here: the pane is the only way to
     reach locked items, and refusing would leave no way at all. */
  function dupAnnots(idxs){
    var s=pres.slides[cur]; if(!s||!s.annots) return;
    var added=cloneAnnots(mkWith(s,idxs),2,2);
    if(!added.length) return;
    markDirty();
    var l=stage.querySelector('.annot-layer');
    /* select the whole batch, as Ctrl+D does, so duplicated rows can be
       moved together without selecting them again */
    if(l){renderAnnots(l,s);selectMany(l,added);}
    renderSelPane();
  }
  /* ---- panes can be dragged by the header and resized by the corner;
     both are remembered per pane across sessions. ---- */
  var PANE_KEY='jv-panes';
  function paneStore(){
    try{return JSON.parse(lsGet(PANE_KEY)||'{}');}catch(e){return {};}
  }
  function paneSave(id,box){
    var st=paneStore();st[id]=box;lsSet(PANE_KEY,JSON.stringify(st));
  }
  function wirePane(pane){
    if(!pane||pane._wired) return;pane._wired=1;
    var id=pane.id,h=pane.querySelector('.selpane-h');
    /* a visible resize handle. The native corner grip is a few grey
       pixels on a dark pane, and a docked pane grows left from its right
       edge. This is a full-height strip down the left edge: dragging it
       sets the width, or moves the left edge of a floated pane. The
       ResizeObserver below remembers the result, as it does for the
       corner. */
    if(!pane.querySelector('.selpane-grip')){
      var grip=document.createElement('div');
      grip.className='selpane-grip';grip.title='Drag to resize';
      grip.addEventListener('pointerdown',function(ev){
        ev.preventDefault();ev.stopPropagation();
        var r0=pane.getBoundingClientRect(),right=r0.right;
        var hostR=pane.offsetParent
          ?pane.offsetParent.getBoundingClientRect():{left:0};
        var floating=(pane.style.right==='auto');
        function mv(e2){
          var w=Math.max(190,Math.min(window.innerWidth-40,
            pane.classList.contains('dock-left')?e2.clientX-r0.left
              :right-e2.clientX));
          pane.style.width=w+'px';
          if(floating) pane.style.left=(right-w-hostR.left)+'px';
        }
        function up(){
          document.removeEventListener('pointermove',mv);
          document.removeEventListener('pointerup',up);
          syncPaneDock();
        }
        document.addEventListener('pointermove',mv);
        document.addEventListener('pointerup',up);
      });
      pane.appendChild(grip);
    }
    /* moved and resized are different states. A pane keeps its docked
       right/bottom anchors until it is dragged; resizing by the corner
       grip changes only its size. The ResizeObserver below fires when a
       pane is first shown, so treating the two alike would record an x/y
       for every pane, load it as "moved", and stop it ever docking
       again. */
    function place(box){
      var host=pane.offsetParent;
      var hw=host?host.clientWidth:innerWidth;
      var hh=host?host.clientHeight:innerHeight;
      if(box.moved){
        /* moving is what detaches it from the edge it was docked to */
        pane.style.right='auto';pane.style.bottom='auto';
        pane.style.left=Math.max(0,Math.min(hw-80,box.x))+'px';
        pane.style.top=Math.max(0,Math.min(hh-60,box.y))+'px';
      }
      if(box.w) pane.style.width=Math.min(hw,box.w)+'px';
      if(box.h) pane.style.height=Math.min(hh,box.h)+'px';
    }
    var saved=paneStore()[id];
    if(saved) place(saved);
    if(h){
      h.style.cursor='move';
      h.addEventListener('pointerdown',function(ev){
        if(ev.target.closest('button')) return;
        ev.preventDefault();
        var hostR=pane.offsetParent
          ?pane.offsetParent.getBoundingClientRect()
          :{left:0,top:0};   /* a fixed pane drags in viewport space */
        var r=pane.getBoundingClientRect();
        var dx=ev.clientX-r.left,dy=ev.clientY-r.top;
        /* the height survives the drag. A docked pane is sized by its top
           and bottom anchors, and the first move sets bottom:auto, which
           would collapse the pane to its content. Its measured height is
           written first. */
        if(!pane.style.height) pane.style.height=Math.round(r.height)+'px';
        function mv(e2){
          place({moved:1,x:e2.clientX-hostR.left-dx,
            y:e2.clientY-hostR.top-dy});
        }
        function up(e2){
          document.removeEventListener('pointermove',mv);
          document.removeEventListener('pointerup',up);
          /* letting go at the edge docks the pane: within 28px of the
             right edge (or dropped where a docked pane sits) the anchors
             come back and `moved` is not written */
          var host=pane.offsetParent,hw=host?host.clientWidth:innerWidth;
          var pr=pane.getBoundingClientRect();
          var hr=host?host.getBoundingClientRect():{left:0,top:0};
          var nearEdge=(hw-(pr.right-hr.left))<=40&&(pr.top-hr.top)<=60;
          if(nearEdge){
            pane.style.left='';pane.style.top='';pane.style.right='';
            pane.style.bottom='';pane.style.height='';
            paneSave(id,{w:pane.offsetWidth});   /* the dock sizes its height */
            syncPaneDock();
            return;
          }
          /* `moved` is set here and only here: a drag is the one gesture
             that means "I want this somewhere else" */
          paneSave(id,{moved:1,x:pane.offsetLeft,y:pane.offsetTop,
            w:pane.offsetWidth,h:pane.offsetHeight});
          syncPaneDock();
        }
        document.addEventListener('pointermove',mv);
        document.addEventListener('pointerup',up);
      });
    }
    /* the native resize grip changes width/height; remember those too -
       and only those, so a resize never counts as a move */
    if(window.ResizeObserver) new ResizeObserver(function(){
      if(pane.hidden||!pane.offsetParent) return;
      var st=paneStore()[id]||{};
      if(Math.abs((st.w||0)-pane.offsetWidth)<3
        &&Math.abs((st.h||0)-pane.offsetHeight)<3) return;
      st.w=pane.offsetWidth;st.h=pane.offsetHeight;
      paneSave(id,st);
      /* a widened pane needs a wider strip reserved for it, but not from
         inside the observer callback: syncPaneDock re-fits the page, the
         page reflows, and the browser reports "ResizeObserver loop
         completed with undelivered notifications". One frame later is
         outside the loop. */
      if(!st.moved) requestAnimationFrame(syncPaneDock);
    }).observe(pane);
  }
  /* PANE_IDS is the list of panes to wire, so every inspector pane can be
     dragged and resized */
  PANE_IDS.forEach(function(id){wirePane(document.getElementById(id));});
  function paneTabsBoot(){
    var autos={};
    try{autos=JSON.parse(lsGet('jv-pane-auto')||'{}');}catch(e){}
    var sides={};
    try{sides=JSON.parse(lsGet('jv-pane-sides')||'{}');}catch(e){}
    var rightTabs=$('#pane-tabs'),leftTabs=$('#pane-tabs-left');
    function placeSide(id){
      var p=$('#'+id),tab=deckEl.querySelector('.pane-tab[data-pane="'+id+'"]');
      if(!p||!tab) return;
      var left=sides[id]==='left';
      p.classList.toggle('dock-left',left);
      (left?leftTabs:rightTabs).appendChild(tab.parentElement.classList.contains(
        'pane-tab-wrap')?tab.parentElement:tab);
      var b=p.querySelector('[data-pane-side]');
      if(b){
        b.innerHTML=bic(left?'dockright':'dockleft')+' '+(left?'Move right':'Move left');
        b.title=left?'Move this pane to the right':'Move this pane to the left';
      }
    }
    ['selpane','notespane','animpane','linkpane','citepane','jnpane']
      .forEach(function(id){
      var p=$('#'+id),head=p&&p.querySelector('.pane-head-actions');
      if(!head) return;
      var b=document.createElement('button');
      b.type='button';b.className='dbtn pane-side';b.dataset.paneSide=id;
      b.addEventListener('click',function(e){
        e.stopPropagation();sides[id]=sides[id]==='left'?'right':'left';
        lsSet('jv-pane-sides',JSON.stringify(sides));
        p.style.right='';p.style.left='';p.style.top='';p.style.bottom='';
        p.style.height='';
        paneSave(id,{w:p.offsetWidth});
        placeSide(id);syncPaneDock();
      });
      b.classList.add('rbn-sm');
      var foot=document.createElement('div');foot.className='pane-footer';
      foot.appendChild(b);p.appendChild(foot);
      var hide=document.createElement('button');
      hide.type='button';hide.className='dbtn pane-side pane-tabhide';
      hide.innerHTML=bic('exit')+' Hide tab';
      hide.title='Hide this pane and its tab (View brings it back)';
      hide.addEventListener('click',function(e){
        e.stopPropagation();paneHide(id);paneTabVisible(id,false);
      });
      hide.classList.add('rbn-sm');foot.appendChild(hide);
      var tab=deckEl.querySelector('.pane-tab[data-pane="'+id+'"]');
      if(tab){
        var wrap=document.createElement('span');wrap.className='pane-tab-wrap';
        tab.parentNode.insertBefore(wrap,tab);wrap.appendChild(tab);
        var close=document.createElement('button');close.type='button';
        close.className='pane-tab-close';close.textContent='×';
        close.setAttribute('aria-label','Hide '+tab.textContent.trim()+' tab');
        close.title='Hide tab';
        close.addEventListener('click',function(){paneHide(id);paneTabVisible(id,false);});
        wrap.appendChild(close);
      }
      placeSide(id);
      var hidden={};
      try{hidden=JSON.parse(lsGet('jv-pane-hidden')||'{}');}catch(e){}
      if(tab){tab.hidden=!!(hidden&&hidden[id]);
        /* References has its edge tab once it has been opened, so a file
           that cites nothing gets no extra tab */
        if(id==='citepane'&&lsGet('jv-refs-pane-tab')!=='1') tab.hidden=true;
        if(id==='jnpane'&&lsGet('jv-notes-pane-tab')!=='1') tab.hidden=true;
        tab.parentElement.hidden=tab.hidden;}
    });
    function autoSave(){lsSet('jv-pane-auto',JSON.stringify(autos));}
    var linksDoor=$('#vw-linked-pane');
    if(linksDoor) linksDoor.addEventListener('click',function(){
      var p=$('#linkpane');if(!p) return;
      if(p.hidden){paneShow('linkpane');renderLinkPane();}
      else paneHide('linkpane');
    });
    /* View > Side tabs puts the edge tabs away. It is a per-browser
       choice, like the panes' own places; the panes still open from
       View > Panels. The switch is in View > Window. */
    var vt=$('#vw-panetabs');
    var fs=$('#vw-film-side');
    if(fs) fs.addEventListener('click',function(){
      setFilmSide(!deckEl.classList.contains('film-right'));
    });
    function tabsSet(on,save){
      deckEl.classList.toggle('no-pane-tabs',!on);
      if(vt) vt.setAttribute('aria-pressed',String(on));
      if(save) lsSet('jv-pane-tabs',on?'':'0');
      homeShowSync();
    }
    tabsSet(lsGet('jv-pane-tabs')!=='0',false);
    if(vt) vt.addEventListener('click',function(){
      var on=deckEl.classList.contains('no-pane-tabs');
      tabsSet(on,true);
      /* the stage's right padding changed: fit the page to it */
      if(mode==='edit') applyZoom();
      toast(on?'The Layers, Notes and Links tabs are back down the right'
        :'Side tabs hidden — View › Window › Side tabs brings them back');
    });
    $$('.pane-tab',deckEl).forEach(function(b){
      b.addEventListener('click',function(){
        var id=b.dataset.pane,p=$('#'+id);if(!p) return;
        if(!p.hidden){paneHide(id);return;}
        paneShow(id);
        if(id==='selpane') renderSelPane();
        else if(id==='notespane'&&typeof renderNotesPane==='function'){
          renderNotesPane();notesCaret();}
        else if(id==='linkpane'&&typeof renderLinkPane==='function')
          renderLinkPane();
        else if(id==='citepane'&&typeof rpDraw==='function') rpDraw();
        else if(id==='jnpane'&&typeof jnPaneDraw==='function') jnPaneDraw();
      });
    });
    $$('[data-pane-auto]',deckEl).forEach(function(b){
      var id=b.dataset.paneAuto,p=$('#'+id);if(!p) return;
      function sync(){p.classList.toggle('pane-auto-hide',!!autos[id]);
        b.setAttribute('aria-pressed',String(!!autos[id]));}
      sync();
      b.addEventListener('click',function(e){
        e.stopPropagation();autos[id]=!autos[id];autoSave();sync();});
      p.addEventListener('mouseleave',function(){
        if(autos[id]&&p.style.right!=='auto') paneHide(id);});
    });
    $$('[data-pane-pop]',deckEl).forEach(function(b){
      b.addEventListener('click',function(e){
        e.stopPropagation();var id=b.dataset.panePop,p=$('#'+id);if(!p) return;
        if(p.style.right==='auto'){
          p.style.left='';p.style.top='';p.style.right='';p.style.bottom='';
          p.style.height='';paneSave(id,{w:p.offsetWidth});
          b.title='Pop this pane out';b.setAttribute('aria-label','Pop out '+id);
        } else {
          var r=p.getBoundingClientRect(),h=p.offsetParent
            ?p.offsetParent.getBoundingClientRect():{left:0,top:0};
          p.style.width=Math.round(r.width)+'px';
          p.style.height=Math.round(r.height)+'px';
          p.style.left=Math.max(8,r.left-h.left-18)+'px';
          p.style.top=Math.max(8,r.top-h.top+18)+'px';
          p.style.right='auto';p.style.bottom='auto';
          paneSave(id,{moved:1,x:p.offsetLeft,y:p.offsetTop,
            w:p.offsetWidth,h:p.offsetHeight});
          b.title='Dock this pane at the side';
          b.setAttribute('aria-label','Dock '+id);
        }
        syncPaneDock();
      });
    });
    paneSyncBtns();
  }
  (function(){
    var ob=$('#objects-btn'),pane=$('#selpane'),cl=$('#selpane-close');
    if(!ob||!pane) return;
    function set(open){
      if(open){paneShow('selpane');renderSelPane();}
      else paneHide('selpane');
    }
    ob.addEventListener('click',function(){set(pane.hidden);});
    if(cl) cl.addEventListener('click',function(){set(false);});
  })();
  (function(){
    var lb=$('#lay-btn'),lm=$('#lay-menu'),ld=$('#lay-drop');
    if(!lb||!lm) return;
    lb.addEventListener('click',function(e){
      e.stopPropagation();
      if(lm.hidden){
        /* this menu is 442px wide; opened from a toolbar standing on the
           right-hand edge it would run off the screen. floatMenu clamps it
           into the viewport. */
        overlayShow(lb,lm);floatMenu(lb,lm);
      } else overlayHide(lm);
    });
  })();
  function slideCells(s){
    return (s&&s.annots||[]).map(function(a,i){return {a:a,i:i};})
      .filter(function(p){return p.a.k==='cell';});
  }
