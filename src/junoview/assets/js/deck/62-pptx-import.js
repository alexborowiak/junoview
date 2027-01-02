  /* ================================================================
     62-pptx-import.js: .pptx import

     Part of the deck editor's single IIFE (see 00-page.js); it does not
     parse on its own, so check the assembled file.

     The reader is Python (notebook/pptx_read.py, the same stdlib zipfile
     and ElementTree that reads a workbook) and it answers in the spec
     pptx.js writes, so the round trip is one seam and one test can drive
     a deck out and back. This file turns that spec into slides
     (specToPres), settles the pictures into the original store the way a
     paste does, and says what was lost before the deck lands (the export
     dialog's twin). It also opens the entry points: the Open dialog's
     Import .pptx, the launcher's New > Import a .pptx file, a .pptx
     dropped on the window, a .pptx row or path in the Open dialog, and a
     .pptx URL in the web build.

     A rendered export has no Python behind it, so there the entry point
     says so. Nothing here runs at load time: pptxImportBoot() is called
     from the boot sequence. */

  /* ---- SPEC -> PRES ------------------------------------------------ */
  var PPT_HEADS={triangle:'triangle',stealth:'stealth',arrow:'open',
    diamond:'diamond',oval:'oval',none:'none'};
  var PPT_DASH={solid:'solid',dash:'dash',sysDot:'dot',dashDot:'dashdot',
    lgDash:'lgdash',dot:'dot',sysDash:'dash',sysDashDot:'dashdot',
    sysDashDotDot:'dashdot',lgDashDot:'dashdot',lgDashDotDot:'dashdot'};
  /* PowerPoint's typeface names back onto the picker's ids. A name the
     picker does not know is used as typed, which a.font already allows.
     Calibri stays Calibri: it is what the deck's sans exports as, but the
     deck's sans is IBM Plex Sans, a wider face, so "follow the deck" would
     put line breaks where PowerPoint had none. */
  function pptFontId(name){
    var nm=String(name||'').trim();
    if(!nm) return '';
    var low=nm.toLowerCase(),hit='';
    FONTS.forEach(function(f){if(!hit&&f.id===low) hit=f.id;});
    if(!hit) FONTS.forEach(function(f){
      if(hit||f.id==='sans'||f.id==='serif'||f.id==='mono'
         ||f.id==='system') return;
      if(String(f.ppt).toLowerCase()===low) hit=f.id;
    });
    return hit||nm;
  }
  /* the page preset nearest the deck's own size, by aspect ratio; a
     size that is not one of ours is reported, not silently reshaped */
  function pptPagePreset(wmm,hmm){
    var r=(wmm||339)/(hmm||191),best=null,bd=Infinity;
    PAGE_PRESETS.forEach(function(p){
      var d=Math.abs(Math.log(r/(p.mm[0]/p.mm[1])));
      if(d<bd){bd=d;best=p;}
    });
    /* a page that is none of ours is its own size */
    var own=bd>0.02&&wmm>0&&hmm>0?pageOwn(pageOwnId(wmm,hmm)):null;
    if(own&&Math.abs(own.aw-wmm)<0.1&&Math.abs(own.ah-hmm)<0.1)
      return {id:own.id,label:own.label,off:false};
    return {id:best?best.id:'16x9',label:best?best.label:'',off:bd>0.02};
  }
  /* PowerPoint's single line spacing is 1.2 times the size of the words,
     whatever the face (Calibri and Arial alike), not the editor's 1.35.
     Using 1.35 would make a list stand taller than PowerPoint draws it. */
  var PPT_LH=1.2;
  function pptLh(){return PPT_LH;}
  /* four insets in percent of the page height, as the reader measured
     them (PowerPoint's default is a tenth of an inch at the sides) */
  function pptIns(v){
    if(!Array.isArray(v)||v.length!==4) return null;
    var o=v.map(function(x){return Math.max(0,Math.round((+x||0)*1000)/1000);});
    return o;
  }
  function pptEsc(s){
    return String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;')
      .replace(/>/g,'&gt;');
  }
  /* a run's size against its box's, as em, or '' when they agree */
  function pptRunEm(r,box){
    var rs=+r.sizePct||0,bs=+box.sizePct||0;
    if(!(rs>0&&bs>0)) return '';
    var em=Math.round(rs/bs*10000)/10000;
    return (Math.abs(em-1)>0.01&&em>=0.05&&em<=20)?String(em):'';
  }
  /* a run's effects where they are not the box's, as they are stored ('' when
     they agree). Words with a colour or a highlight of their own have none of
     the box's gradient as it is. */
  function pptRunFx(r,box){
    var mine=tfxOf(r.fx),all=tfxOf(box.fx),own={};
    TFX_KEYS.forEach(function(k){
      var m=mine[k]||0,b=all[k]||0;
      if(k==='tgr'&&!m&&(r.color||r.hl||r.hs)) return;
      if(JSON.stringify(m)!==JSON.stringify(b)) own[k]=m;
    });
    return tfxAttr(own);
  }
  /* One run as rich HTML, wearing only what the whole box does not. A link
     on the words stays a link on the words: a web address, or a slide by
     the sid the import gives it. */
  function pptRunHtml(r,box,sids){
    var h=pptEsc(r.t).replace(/\n/g,'<br>');
    if(!h) return '';
    if(r.b&&!box.b) h='<b>'+h+'</b>';
    if(r.i&&!box.i) h='<i>'+h+'</i>';
    /* (an underline of a kind of its own is one of its effects) */
    if(r.u&&!box.u&&!(r.fx&&r.fx.tul)) h='<u>'+h+'</u>';
    if(r.strike&&!box.strike) h='<s>'+h+'</s>';
    /* a run's own size rides as sized words, in em of the box's */
    var rem=pptRunEm(r,box);
    if(rem) h='<span style="font-size:'+rem+'em">'+h+'</span>';
    if(r.sup) h='<sup>'+h+'</sup>';
    else if(r.sub) h='<sub>'+h+'</sub>';
    var rfx=pptRunFx(r,box);
    if(rfx) h='<span data-tfx="'+pptEsc(rfx).replace(/"/g,'&quot;')+'">'
      +h+'</span>';
    if(r.hh) h='<span data-hh="1">'+h+'</span>';
    /* (the style of a highlight written here, over what PowerPoint showed
       of it) */
    var hs=hlsOf(r.hs||'');
    if(hs&&hs.c)
      h='<span data-hl="1" data-hs="'+pptEsc(hlsAttr(hs)).replace(/"/g,'&quot;')
        +'" style="background-color:'+hlsBack(hs)+'">'+h+'</span>';
    else if(r.hl&&/^#[0-9a-f]{6}$/i.test(r.hl))
      h='<span data-hl="1" style="background-color:'+r.hl+'">'+h+'</span>';
    /* (but not the colour that came with the highlight) */
    if(r.color&&r.color!==(box.color||'')
       &&!(hs&&hs.i&&tokVal(hs.i).toLowerCase()===r.color.toLowerCase()))
      h='<span style="color:'+r.color+'">'+h+'</span>';
    var wh=r.href?mdHref(String(r.href)):'';
    if(wh&&wh.charAt(0)!=='#') h='<a href="'+pptEsc(wh)+'">'+h+'</a>';
    else if(r.jump!=null&&sids&&sids[r.jump])
      h='<a data-sid="'+sids[r.jump]+'">'+h+'</a>';
    return h;
  }
  /* a text item -> a text annot. PLAIN when every run agrees with the
     box; RICH (a.html) when bold, italic, colour or bullets differ
     inside it, which is the deck's own model for exactly that
     (sanitizeRich, the PARAGRAPH) -- so "then bold and red" stays bold and red
     and stays editable, rather than arriving as Markdown source. */
  function pptTextAnnot(it,sids){
    var a={k:'text',x:it.x,y:it.y,w:it.w,h:it.h,
      text:String(it.text||''),size:it.sizePct||2.6};
    if(it.color) a.color=it.color;
    if(it.b) a.b=1;
    if(it.i) a.i=1;
    if(it.u) a.u=1;
    if(it.strike) a.strike=1;
    var bfx=tfxOf(it.fx);
    Object.keys(bfx).forEach(function(k){if(bfx[k]) a[k]=bfx[k];});
    /* Justify too: the reader reads "just", and the editor has a button
       for it */
    if(it.align==='center'||it.align==='right'||it.align==='justify')
      a.align=it.align;
    /* a box anchored to its middle or foot keeps that: its height becomes
       the fit line the words sit in */
    if((it.anchor==='ctr'||it.anchor==='b')&&it.h>0){
      a.va=it.anchor==='ctr'?'m':'b';a.fh=Math.round(it.h*100)/100;}
    /* Shrink text on overflow becomes AutoFit's Shrink the words, in the
       box's own height. The reader has already set the words at the scale
       PowerPoint drew them, so they fit on arrival and shrink further only
       if more are added. */
    if(it.fit==='shrink'&&it.h>0){
      a.fit='shrink';if(!a.fh) a.fh=Math.round(it.h*100)/100;}
    /* columns come across, the gap as the reader measured it in em of the
       words (PowerPoint's own default gap is none at all) */
    if(it.ncol>1){
      a.ncol=Math.min(3,Math.round(it.ncol));
      var cge=+it.colGapEm||0;
      if(cge!==COL_GAP_DEF) a.cgap=Math.round(cge*10)/10;
    }
    /* the spacing a paragraph said for itself: before and after in em of
       the words, and the line spacing, PowerPoint's percent of its single
       (about 1.2 times the size) as the multiple the editor keeps */
    /* said even when it is none, because the deck's own list keeps .18em
       between its items and PowerPoint's lists do not */
    a.pspace=(+it.befEm>0)?Math.round(+it.befEm*100)/100:0;
    if(+it.aftEm>0) a.paft=Math.round(+it.aftEm*100)/100;
    var f=pptFontId(it.font);
    if(f) a.font=f;
    /* A PowerPoint text box has no ground unless it says so. Left unset,
       every box would take the editor's default card (a pale fill and an
       edge) and draw a white panel over the pictures under it. bg:0 is the
       deck's own "no fill". */
    if(it.bgc){a.bg=1;a.bgc=it.bgc;}
    else a.bg=0;
    if(it.fp&&!it.shape&&fpNorm(it.fp)){
      a.bg=1;a.fp=fpNorm(it.fp);delete a.bgc;
    }
    if(a.bg&&it.bgop<1) a.bgop=it.bgop;
    var ins=pptIns(it.ins);
    if(ins) a.ins=ins;
    /* a text box's own gradient and border (a shape's are shpFromPptx's).
       The border takes its room from the words' on the slide. */
    if(!it.shape&&it.grad){a.bg=1;a.grad=it.grad;delete a.bgc;}
    if(!it.shape&&it.line){
      pptEdge(a,it.line);
      if(ins) a.ins=pptIns(ins.map(function(v){return v-a.bw/SW_REF_H*100;}));
    }
    /* a box that shows its edges is as tall as it is, whatever is in it */
    if(it.keep&&it.h>0&&!a.fh) a.fh=Math.round(it.h*100)/100;
    if(it.nowrap) a.nowrap=1;
    /* each level's margin (PowerPoint's marL), in percent of the page
       height: where that level's words start */
    function levels(o){
      var mm={};
      if(o&&typeof o==='object') Object.keys(o).forEach(function(k){
        var v=+o[k];
        if(/^[0-8]$/.test(k)&&v>=0&&v<100) mm[k]=Math.round(v*1000)/1000;
      });
      return Object.keys(mm).length?mm:null;
    }
    var lm=levels(it.mar),tm=levels(it.tmar);
    if(lm) a.mar=lm;
    /* ...a plain paragraph's, where a level's lists and lines differ */
    if(tm) a.tmar=tm;
    /* ...and its first line's offset from there (PowerPoint's indent,
       negative under a marker): where a NUMBER sits */
    if(it.indent&&typeof it.indent==='object'){
      var mi={};
      Object.keys(it.indent).forEach(function(k){
        var v=+it.indent[k];
        if(/^[0-8]$/.test(k)&&v>-100&&v<100) mi[k]=Math.round(v*1000)/1000;
      });
      if(Object.keys(mi).length) a.mind=mi;
    }
    if(+it.tabPct>0) a.tab=Math.round(+it.tabPct*1000)/1000;
    /* single spacing is the face's height; a percentage is of that */
    var lhb=pptLh(it.font);
    if(+it.lnEm>0) a.lh=Math.max(0.5,Math.min(3,Math.round(+it.lnEm*100)/100));
    else a.lh=Math.max(0.5,Math.min(3,
      Math.round((+it.lnPct>0?+it.lnPct:100)/100*lhb*100)/100));
    var paras=(it.paras||[]).filter(function(p){
      return p&&Array.isArray(p.runs);});
    var eqs=pptMaths(it,paras);
    var full=paras.filter(function(p){
      return p.runs.some(function(r){return String(r.t||'').trim();});});
    var anyList=full.some(function(p){return p.bullet;});
    var anyLvl=paras.some(function(p){return (p.lvl|0)>0;});
    /* the line spacing most of the box has, and a paragraph's own */
    function pitch(o){return +o.lnPct>0?+o.lnPct:100;}
    function ownLh(p){
      return !p.lnPt&&!it.lnEm&&Math.abs(pitch(p)-pitch(it))>1;}
    function ownAl(p){
      return p.align&&p.align!==(it.align||'left')
        ?{center:'c',right:'r',justify:'j'}[p.align]||'':'';}
    var rich=paras.some(function(p){
      return ownLh(p)||ownAl(p)||p.runs.some(function(r){
        return (!!r.b!==!!it.b)||(!!r.i!==!!it.i)||(!!r.u!==!!it.u)
          ||(!!r.strike!==!!it.strike)||!!r.sup||!!r.sub||!!r.hl||!!r.hs||!!r.hh
          ||!!r.href||r.jump!=null||!!pptRunEm(r,it)||!!pptRunFx(r,it)
          ||((r.color||'')!==(it.color||''));
      });
    });
    /* (`at`: a point's words can have a size and a colour of their own) */
    function line(p,at){
      var box=at.wz||at.wc?Object.assign({},it,{color:at.wc||it.color,
        sizePct:(+it.sizePct||0)*(at.wz||1)}):it;
      return p.runs.map(function(r){return pptRunHtml(r,box,sids);}).join('');
    }
    function plain(p){
      return p.runs.map(function(r){return String(r.t||'');}).join('');
    }
    /* Each paragraph as itself (THE PARAGRAPH): its level and, if it has
       one, its own marker: the kind (by buAutoNum type or buChar character,
       Wingdings' tick and arrow included), colour, size and start. The kind
       a paragraph shows at its level is stored as the kind it wears at the
       first (paraBaseKind), so it draws the same. Written here from the
       runs, with no page to parse them in. */
    /* a box that is one equation and nothing else is an equation */
    if(eqs.sole){
      a.text=eqs.sole;a.maths=1;a.size=it.sizePct||a.size;
      if(eqs.eqn) a.eqn=1;
      if(!it.align||it.align==='left') a.align='center';
      delete a.html;
      return a;
    }
    if(eqs.n) a.text=paras.map(plain).join('\n');
    if(anyList||anyLvl||rich||eqs.num){
      var ps=[],txt=[];
      paras.forEach(function(p){
        var lvl=Math.max(0,Math.min(PARA_LVL_MAX,p.lvl|0)),at={lvl:lvl};
        if(p.eqn) at.eqn=1;
        /* a paragraph whose words are another size than the box's keeps
           its line pitch (a browser line is as tall as the box's type
           however small the words in it): the box's spacing scaled, as a
           paragraph's own line spacing (paraLh, in single lines) */
        var pr0=(+p.sizePct>0&&+it.sizePct>0)?(+p.sizePct)/(+it.sizePct):1;
        /* (a point whose own look says the size is that tall already) */
        if(p.bullet&&p.look&&p.look.wz) pr0/=p.look.wz;
        if((Math.abs(pr0-1)>0.01||ownLh(p))&&a.lh>0)
          at.lh=(ownLh(p)?pitch(p)/100:a.lh/1.2)*pr0;
        if(ownAl(p)) at.al=ownAl(p);
        /* an empty paragraph is a blank line, and PowerPoint draws no
           bullet on it */
        if(p.bullet&&plain(p).trim()){
          var k=(p.lkind&&listKind(p.lkind)&&listIsOrdered(p.lkind)===!!p.num)
            ?p.lkind:(p.num?'number':'bullet');
          at.list=paraBaseKind(k,lvl);
          if(p.lcol&&PARA_LC.test(p.lcol)) at.lc=p.lcol;
          if(p.lsz&&p.lsz!==1&&p.lsz>=0.5&&p.lsz<=3) at.ls=p.lsz;
          if(p.num&&p.lstart>1) at.start=Math.min(999,p.lstart|0);
          if(p.look){
            if(listKind(p.look.k)&&listIsOrdered(p.look.k)===!!p.num)
              at.list=p.look.k;
            PARA_LOOK.forEach(function(q){
              var v=q[1](p.look[q[0]]);
              if(v!=null&&v!=='') at[q[0]]=v;});
          }
        }
        /* a lone line break is an empty paragraph's mark, not words */
        var lh=plain(p).trim()?line(p,at):'';
        ps.push(paraNew(at,lh));txt.push(plain(p));
      });
      /* empty plain paragraphs at the end are not words (parasTrim) */
      while(ps.length&&!ps[ps.length-1].list&&!ps[ps.length-1].lvl
            &&!txt[txt.length-1].trim()){ps.pop();txt.pop();}
      a.text=txt.join('\n');
      a.html=parasHtml(ps);
    }
    return a;
  }
  /* A .pptx's equations, as the LaTeX they say. The reader hands each
     formula over as its XML (`run.om`), and it becomes the run's words
     between dollars. A formula is a little larger in the face PowerPoint
     sets one in, and the editor sizes its own to the words it is among, so
     a formula takes the size of the box, and a box that is one formula its
     own. */
  function pptMaths(it,paras){
    var o={n:0,num:0,sole:'',eqn:0},runs=0;
    paras.forEach(function(p){
      p.runs.forEach(function(r){
        if(String(r.t||'').trim()) runs++;
        if(!r.om) return;
        var q={},tex=dxuFromXml(r.om,q);
        delete r.om;
        if(!tex) return;
        o.n++;
        r.t=tex;
        if(q.eqn){p.eqn=1;o.num++;o.eqn=1;}
        if(it.sizePct){
          r.sizePct=it.sizePct;
          if(p.sizePct) p.sizePct=it.sizePct;
        }
        if(/^\$\$/.test(tex)) o.sole=tex;
      });
    });
    if(!(o.n===1&&runs===1&&o.sole)) o.sole='';
    if(o.sole&&+it.sizePct>0) it.sizePct=Math.round(+it.sizePct/1.0745*1000)/1000;
    return o;
  }
  /* an outline, as every kind but a plain shape keeps one: its colour,
     faint where PowerPoint's is, its weight and its dash */
  function pptEdge(a,l){
    a.bdc=l.color||'#000000';
    if(l.alpha<1&&/^#[0-9a-f]{6}$/i.test(a.bdc))
      a.bdc+=('0'+Math.round(l.alpha*255).toString(16)).slice(-2);
    a.bw=pptSw(l.swPct);
    var st=PPT_DASH[l.dash];
    if(st&&st!=='solid') a.bds=st;
  }
  /* the rest of what an object wears (45f), where its kind can: its border
     and corners, a glow, soft edges and a reflection */
  function pptLooks(a,it){
    var g=olkGlowNorm(it.glow),r=olkReflNorm(it.refl);
    if(it.t!=='text'&&it.line&&it.line.color&&olkCan('edge',a))
      pptEdge(a,it.line);
    if(it.rad>=0&&olkCan('rad',a)) a.rad=it.rad;
    if(it.soft>0&&olkCan('soft',a)) a.soft=it.soft;
    if(g&&olkCan('glow',a)) a.glow=g;
    if(r&&olkCan('refl',a)) a.refl=r;
  }
  /* line weight arrives as a percentage of the page height, the same
     currency the writer uses; a.sw is pixels on a 720px page */
  function pptSw(pct,noline){
    if(noline) return 0.5;
    var v=(pct||0)/100*SW_REF_H;
    return Math.max(0.5,Math.round(v*10)/10);
  }
  /* a shape with an outline of its own (a freeform, a merged shape) */
  function pptRings(a,it){
    var r=it.shape==='free'?shbRingsNorm(it.rings):null;
    if(r){a.shape='free';a.rings=r;}
    else if(a.shape==='free') a.shape='rect';
  }
  /* The click of each piece of a box that arrives by paragraph, from its
     paragraphs' (`animParas`). One with no entrance in PowerPoint comes
     with the one before it, and a paragraph with a line break in it is two
     pieces here. */
  function pptParts(a,it){
    var at=it.animParas,ks=[],now=null;
    if(!Array.isArray(at)) return;
    at.forEach(function(v){if(now==null&&v!=null) now=v;});
    if(now==null) return;
    (it.paras||[]).forEach(function(p,i){
      if(at[i]!=null) now=at[i];
      p.runs.map(function(r){return String(r.t||'');}).join('').split('\n')
        .forEach(function(w){if(w.trim()) ks.push(now);});
    });
    if(ks.length<2) return;
    a.anim.order=Math.min.apply(null,ks);a.anim.parts=ks;
  }
  /* Bullets that come one after another with nothing among them are a plain
     bullet by bullet box, which has no clicks of its own to keep. */
  function pptPartsTidy(annots){
    function on(b){
      var o=(b.paths||[]).map(function(q){return q.at;});
      if(b.anim) o=o.concat(b.anim.parts||[],b.anim.order);
      return b.out!=null?o.concat(b.out):o;
    }
    annots.forEach(function(a){
      var ks=a.anim&&a.anim.parts;
      if(!ks||!ks.every(function(k,j){return k===ks[0]+j;})) return;
      if(annots.some(function(b){
        return (b===a?[a.out]:on(b)).some(function(k){
          return k>ks[0]&&ks.indexOf(k)>0;});})) return;
      delete a.anim.parts;
    });
  }
  /* Office's box is the part of a picture you see, filled with what its
     crop leaves, which is a window onto the picture here (a.win). A side
     cut by less than nothing puts the picture inside its box, with room
     round it: the box is then the picture's own. */
  function pptCropped(a,c){
    function cut(k){return Math.max(-900,Math.min(100,+c[k]||0));}
    var l=cut('l'),t=cut('t'),r=cut('r'),b=cut('b'),
      w=100-l-r,h=100-t-b;
    if(w>0&&h>0&&(l||t||r||b)){
      var L=Math.max(0,l),T=Math.max(0,t),R=Math.max(0,r),B=Math.max(0,b),
        W=100-L-R,H=100-T-B,ar=a.w,ah=a.h;
      if(W>0&&H>0){
        if(W!==w||H!==h){
          a.x+=(L-l)/w*ar;a.y+=(T-t)/h*ah;a.w=ar*W/w;a.h=ah*H/h;
        }
        if(L||T||R||B) a.win={x:L,y:T,w:W,h:H};
      }
    }
    if(c.shape) a.crop={shape:c.shape};
  }
  function pptAnnot(it,sids){
    if(!it||!it.t) return null;
    var a=null,st;
    if(it.t==='text'){
      /* a code box of ours comes back a code box, and the boxes a
         walkthrough's steps were drawn as do not come back at all */
      if(it.jvstep) return null;
      a=pptCodeOf(it);
      if(!a){
        a=pptTextAnnot(it,sids);
        shpFromPptx(a,it);
        if(isShapeText(a)) pptRings(a,it);
        if(it.txop<1) a.txop=it.txop;
      }
    } else if(it.t==='rect'){
      a={k:'rect',x:it.x,y:it.y,w:it.w,h:it.h,shape:it.shape||'rect',
        color:it.color||'#000000',sw:pptSw(it.swPct,it.noline)};
      pptRings(a,it);
      var sadj=shpAdjNorm(a.shape,it.adj);
      if(sadj) a.adj=sadj;
      var rfp=fpNorm(it.fp);
      if(it.grad){a.fill=1;a.grad=it.grad;}
      else if(rfp){a.fill=1;a.fp=rfp;}
      else if(it.fill){a.fill=1;a.fillc=it.fill;}
      if(a.fill&&it.bgop<1) a.bgop=it.bgop;
      st=PPT_DASH[it.dash];
      if(st&&st!=='solid') a.style=st;
    } else if(it.t==='video'){
      /* the bytes ride on `src` until pptxSettleImages moves them into the
         media store and leaves a vkey behind */
      if(!it.src) return null;
      a={k:'video',x:it.x,y:it.y,w:it.w,h:it.h,src:it.src,
        mime:it.mime||'',poster:it.poster||''};
      if(it.audio) a.audio=1;
      if(!it.name&&it.clipName)
        a.name=String(it.clipName).replace(/\.[A-Za-z0-9]+$/,'');
      if(it.alt) a.alt=String(it.alt);
    } else if(it.t==='image'){
      if(!it.src) return null;
      a={k:'image',x:it.x,y:it.y,w:it.w,h:it.h,src:it.src};
      if(it.alt) a.alt=String(it.alt);
      if(it.crop) pptCropped(a,it.crop);
      if(it.stretch) a.stretch=1;
    } else if(it.t==='line'){
      a={k:'arrow',x1:it.x1,y1:it.y1,x2:it.x2,y2:it.y2,
        color:it.color||'#000000',sw:pptSw(it.swPct),
        head:PPT_HEADS[it.head]||'none',tail:PPT_HEADS[it.tail]||'none',
        hsz:it.hsz||'md'};
      /* PowerPoint draws a head 2, 3 or 5 times the line's width (small,
         medium, large), and the deck's own sizes run larger. The multiple
         rides as a.hmul until the size is chosen by hand. */
      a.hmul={sm:2,md:3,lg:5}[it.hsz]||3;
      if(it.curve) a.curve=1;
      if(it.bend) a.bend=it.bend==='v'?'v':'h';
      if(it.mid&&it.mid.length){a.mid=it.mid;if(it.sharp) a.sharp=1;}
      st=PPT_DASH[it.dash];
      if(st&&st!=='solid') a.style=st;
    } else if(it.t==='draw'){
      if(!it.pts||it.pts.length<2) return null;
      /* a drawing has no mirror of its own: its points are mirrored */
      var over=function(v,on){return on?Math.round((1-v)*1e5)/1e5:v;},
        way=function(p){return p.map(function(q){
          return [over(q[0],it.flipH),over(q[1],it.flipV)];});};
      a={k:'draw',x:it.x,y:it.y,w:it.w,h:it.h,pts:way(it.pts),
        color:it.color||'#000000',sw:pptSw(it.swPct)};
      if(it.more) a.more=it.more.map(function(p){return {pts:way(p)};});
      if(it.sharp) a.sharp=1;
      st=PPT_DASH[it.dash];
      if(st&&st!=='solid') a.style=st;
    } else if(it.t==='table'){
      if(!it.rows||!it.rows.length) return null;
      a={k:'table',x:it.x,y:it.y,w:it.w,h:it.h,rows:it.rows,grid:1,
        size:it.sizePct||1.6};
      if(it.cols&&it.cols.length===it.rows[0].length) a.cols=it.cols;
      if(it.thead) a.thead=1;
      if(it.color) a.color=it.color;
      /* merged cells as regions and each cell's own fill, as the reader
         found them. tableMerges drops a region that no longer fits, so a
         malformed one cannot draw a cell twice. */
      if(Array.isArray(it.merge)&&it.merge.length) a.merge=it.merge;
      if(Array.isArray(it.fills)&&it.fills.length) a.fills=it.fills;
      if(it.fps&&typeof it.fps==='object') Object.keys(it.fps).forEach(function(k){
        var cfp=fpNorm(it.fps[k]);
        if(cfp) (a.fps=a.fps||{})[k]=cfp;});
      if(it.first) a.first=1;
      /* the table style's words (white on the header) and weight, cell by
         cell; its rules; PowerPoint's cell margins */
      if(Array.isArray(it.inks)&&it.inks.length) a.inks=it.inks;
      if(Array.isArray(it.bolds)&&it.bolds.length) a.bolds=it.bolds;
      if(it.line) a.line=it.line;
      if(it.line||it.swPct) a.sw=pptSw(it.swPct);
      if(it.grid===0) a.grid=0;
      else if(TBL_LINES.indexOf(it.lines)>=0) a.lines=it.lines;
      if(it.va==='m'||it.va==='b') a.va=it.va;
      if(it.tstyle==='lines') a.tstyle='lines';
      if(it.font) a.font=pptFontId(it.font);
      /* how its words line up, where a column would not do so by itself */
      if(it.align) a.align=it.align;
      else if(Array.isArray(it.aligns)) tableAlignCols(a,it.aligns);
      var tins=pptIns(it.ins);
      if(tins) a.ins=tins;
      a.lh=pptLh(it.font||'calibri');
    } else if(it.t==='chart'){
      if(!it.series||!it.series.length) return null;
      a={k:'chart',x:it.x,y:it.y,w:it.w,h:it.h,ct:it.ct||'bar',
        cats:it.cats||[],series:it.series.map(function(se){
          var o={name:String(se.name||''),ys:se.ys||[]};
          if(se.color) o.color=se.color;
          /* a series' own switches, as the reader found them */
          if(se.axis==='y2') o.axis='y2';
          if(se.trend) o.trend='linear';
          if(se.ct==='line') o.ct='line';
          if(Array.isArray(se.err)&&se.err.length) o.err=se.err;
          if(Array.isArray(se.tot)) o.tot=se.tot;
          return o;})};
      if(it.title) a.title=String(it.title);
      if(it.leg===false) a.leg=0;
      if(it.stack) a.stack=(it.stack==='pct')?'pct':1;
      if(it.ylog) a.ylog=1;
      if(it.labels) a.labels=1;
      ['xlab','ylab','y2lab'].forEach(function(k){
        if(it[k]) a[k]=String(it[k]);});
      chartFromPptx(a,it);
    }
    if(!a) return null;
    if(it.rot&&a.k!=='arrow') a.rot=it.rot;
    twpFromPptx(a,it);
    /* a picture's corrections */
    if(it.pfx&&a.k==='image') a.pfx=pfxTidy(it.pfx);
    /* its shadow, for what can cast one: a preset's name as it is, or the
       shadow's own numbers, normalised */
    if(it.shadow&&SHADOWABLE[a.k]){var sv=shadowNorm(it.shadow);if(sv) a.shadow=sv;}
    pptLooks(a,it);
    /* mirrored, for what can be (a text box never is) */
    if(a.k==='image'||a.k==='rect'||a.k==='video'){
      if(it.flipH) a.flipH=1;
      if(it.flipV) a.flipV=1;
    }
    if(it.op!=null&&it.op<1) a.op=it.op;
    if(it.name) a.name=String(it.name);
    if(it.grp>0) a.grp=it.grp|0;
    if(it.hoh&&hohOf({k:a.k,hoh:it.hoh})) a.hoh=it.hoh;
    if(it.link&&it.link.to==='url'&&it.link.href)
      a.link={to:'url',href:String(it.link.href)};
    else if(it.link&&it.link.to==='slide'&&sids[it.link.si])
      a.link={to:'slide',sid:sids[it.link.si]};
    /* builds: the click each shape arrives on, exactly as PowerPoint had
       it, and the click it leaves on (`out`) */
    if(it.animStep!=null){
      a.anim=fxRead(a,{type:'fade',order:it.animStep},it.animType,
        it.animDir,it.animDur);
      if(it.animBy==='para'&&a.k==='text'){
        a.anim.by='para';pptParts(a,it);}
      if(it.after) a.anim.after=animAfterSec(it.after);
      /* Animate text by word or by letter */
      if((it.casc==='word'||it.casc==='letter')&&a.k==='text'){
        a.anim.casc=it.casc;
        if(+it.cascGap>0)
          a.anim.gap=Math.max(0.02,Math.min(1,Math.round(+it.cascGap*100)/100));
      }
    }
    /* (a walkthrough's code leaves with its steps' boxes in a .pptx: the
       code box has the steps) */
    if(it.outStep!=null&&!(a.k==='code'&&a.walk)){
      var ox=fxRead(a,{},it.outType,it.outDir,it.outDur,true);
      if(it.outAfter) ox.after=animAfterSec(it.outAfter);
      if(ox.type!=='fade'||ox.dur||ox.after) a.outfx=ox;
      animOutPut(a,it.outStep);
    }
    /* the paths it moves along */
    if(it.paths){
      var mops=mopFromList(it.paths);
      if(mops.length) a.paths=mops;
      /* a move it appears with is what brings it in */
      mops.some(function(p){
        if(p.k!=='code'||p.dl||p.after||!a.anim||a.anim.type!=='appear'
          ||p.at!==(a.anim.order||0)) return false;
        p.in=1;return true;});
    }
    return a;
  }
  /* a code box from what pptx.js kept of it (53b cbJvOf), or null */
  function pptCodeOf(it){
    var d=it.jvcode;
    if(!d||typeof d!=='object'||d.k!=='code'||typeof d.text!=='string')
      return null;
    var a={k:'code',x:it.x,y:it.y,w:it.w,text:d.text};
    ['lang','cth','bgc','bdc','bds'].forEach(function(k){
      if(typeof d[k]==='string'&&d[k]&&d[k].length<80) a[k]=d[k];});
    ['size','bw','h','rad'].forEach(function(k){
      if(isFinite(+d[k])&&+d[k]>0) a[k]=+d[k];});
    ['run','fold','foldOut'].forEach(function(k){if(d[k]) a[k]=1;});
    /* (the lines collapsed under others) */
    var fl=Array.isArray(d.folds)?d.folds.filter(function(n){
      return typeof n==='number'&&n>=0&&n%1===0;}):[];
    if(fl.length) a.folds=fl;
    if(d.out&&typeof d.out==='object'&&typeof d.out.t==='string')
      a.out={ok:d.out.ok!==false,t:d.out.t.slice(0,10000)};
    if(d.walk&&typeof d.walk==='object'&&Array.isArray(d.walk.s))
      a.walk=JSON.parse(JSON.stringify(d.walk));
    if(Array.isArray(d.sliders)&&d.sliders.length)
      a.sliders=JSON.parse(JSON.stringify(d.sliders));
    return a;
  }
  /* A line that something drawn later covers keeps its place in the
     stacking order (a.zk). PowerPoint hides it there, where the deck
     draws every arrow on top. */
  function pptStackArrows(annots){
    function box(a){
      if(a.k==='arrow') return {l:Math.min(a.x1,a.x2),r:Math.max(a.x1,a.x2),
        t:Math.min(a.y1,a.y2),b:Math.max(a.y1,a.y2)};
      return {l:+a.x||0,t:+a.y||0,r:(+a.x||0)+(+a.w||0),
        b:(+a.y||0)+(+a.h||0)};
    }
    annots.forEach(function(a,i){
      if(!a||a.k!=='arrow') return;
      var ab=box(a),pad=0.3;
      for(var j=i+1;j<annots.length;j++){
        var o=annots[j];
        if(!o||o.k==='arrow') continue;
        if(o.k==='text'&&o.bg===0) continue;     /* nothing to cover with */
        var ob=box(o);
        if(ob.l<ab.r+pad&&ob.r>ab.l-pad&&ob.t<ab.b+pad&&ob.b>ab.t-pad){
          a.zk=1;return;}
      }
    });
  }
  function sids0(spec){
    return (spec.slides||[]).map(function(_,i){return 'ppt'+(i+1);});
  }
  /* The slide master. The furniture a layout draws behind its slides (a
     band across the top, a logo, a rule) becomes one of the deck's own
     masters: a component holding the pieces at their places on the whole
     page (100 by 100, centred, so they sit exactly where PowerPoint had
     them) and a master that wears it, which every slide of that layout
     wears in turn. Changing the master changes every slide, as in
     PowerPoint. */
  function pptMastersInto(pr,list,sids){
    var ids=[];
    if(!Array.isArray(list)||!list.length) return ids;
    pr.components=pr.components||{};pr.masters=pr.masters||{};
    var n=0;
    list.forEach(function(m,mi){
      var items=[];
      (m&&m.items||[]).forEach(function(it){
        var a=pptAnnot(it,sids);
        if(!a) return;
        var props={},rel;
        Object.keys(a).forEach(function(k){
          if(k==='x'||k==='y'||k==='w'||k==='h'||k==='x1'||k==='y1'
             ||k==='x2'||k==='y2'||k==='anim'||k==='out'||k==='outfx'
             ||k==='paths') return;
          props[k]=a[k];
        });
        if(a.k==='arrow') rel={x1:a.x1/100,y1:a.y1/100,x2:a.x2/100,
          y2:a.y2/100};
        else rel={x:(a.x||0)/100,y:(a.y||0)/100,w:(a.w||0)/100,
          h:((isShapeText(a)?a.fh:a.h)||0)/100};
        var mem={k:a.k,props:props,rel:rel};
        if(a.shape) mem.shape=a.shape;
        if(a.adj) mem.adj=a.adj;
        items.push(mem);
      });
      if(!items.length){ids.push('');return;}
      n++;
      var cid='pm'+n,mid='m'+n,name=String(m.name||('Layout '+n));
      pr.components[cid]={name:name+' (master)',w:100,h:100,items:items,
        links:[]};
      pr.masters[mid]={name:name,cmp:cid,pos:'c'};
      if(m.bg&&m.bg!==pr.pageBg) pr.masters[mid].bg=m.bg;
      ids[mi]=mid;
    });
    return ids;
  }
  /* The theme. Its colours become the deck's palette: the words' colour is
     Body text and Heading text (words written in it arrive unset and
     follow the deck, so they match it exactly), and the first accents are
     Accent, Warm, Calm and Lift. Its two faces become the deck's Body text
     and Title typefaces, so a box added later looks like the slides beside
     it. */
  function pptThemeInto(pr,th){
    if(!th||!th.colors) return;
    var c=th.colors,tc={},hex=/^#[0-9a-f]{6}$/i;
    function put(k,v){if(hex.test(v||'')) tc[k]=String(v).toLowerCase();}
    put('ink',th.ink);put('heading',th.ink);
    put('accent',c.accent1);put('warm',c.accent2);put('calm',c.accent3);
    put('lift',c.accent6);
    if(Object.keys(tc).length) pr.tokens={c:tc};
    var st={},bf=pptFontId(th.minor),tf=pptFontId(th.major);
    if(bf) st.body={font:bf};
    if(tf) st.title={font:tf};
    if(Object.keys(st).length) pr.styles=st;
  }
  /* the whole spec -> a plain presentation object, ready for normPres.
     `lost` is appended to: the page size is the one thing the reader
     cannot know about, because the presets are this file's. */
  function specToPres(spec,name,lost){
    lost=lost||[];
    var pg=pptPagePreset(spec.widthMm,spec.heightMm);
    if(pg.off) lost.push('a '+Math.round(spec.widthMm||0)+'×'
      +Math.round(spec.heightMm||0)+' mm page (as '+pg.label+')');
    var nm=String(name||spec.title||'presentation')
      .replace(/\.[A-Za-z0-9]+$/,'');
    var pr={name:nm||'presentation',page:pg.id,slides:[]};
    if(spec.bg) pr.pageBg=spec.bg;
    pptThemeInto(pr,spec.theme);
    var mids=pptMastersInto(pr,spec.masters,sids0(spec));
    var sids=(spec.slides||[]).map(function(_,i){return 'ppt'+(i+1);});
    var secIds={},secs={},nsec=0;
    (spec.slides||[]).forEach(function(sl,i){
      var s={layout:'blank',annots:[],sid:sids[i]};
      if(sl.bg&&sl.bg!==pr.pageBg) s.bg=sl.bg;
      if(fpNorm(sl.bgp)) s.bgp=fpNorm(sl.bgp);
      if(sl.notes) s.notes=String(sl.notes);
      if(sl.trans) s.trans=sl.trans;
      if(sl.trans&&+sl.tdur>0) s.tdur=+sl.tdur;
      /* PowerPoint's After and On Mouse Click */
      ['adv','advb'].forEach(function(k){
        if(+sl[k]>0) s[k]=+sl[k];});
      if(sl.advc) s.advc=1;
      if(sl.hidden) s.hide=1;
      if(sl.master!=null&&mids[sl.master]) s.mast=mids[sl.master];
      if(sl.section){
        if(!secIds[sl.section]){
          nsec++;secIds[sl.section]='ps'+nsec;
          secs[secIds[sl.section]]={name:String(sl.section)};
        }
        s.sec=secIds[sl.section];
      }
      (sl.items||[]).forEach(function(it){
        var a=pptAnnot(it,sids);
        if(a) s.annots.push(a);
      });
      Object.keys(sl.groups||{}).forEach(function(g){
        if(sl.groups[g]) grpMeta(s,g).name=String(sl.groups[g]);});
      pptStackArrows(s.annots);
      pptPartsTidy(s.annots);
      pr.slides.push(s);
    });
    if(nsec) pr.sections=secs;
    /* the header, footer and numbers every slide has */
    ['head','foot'].forEach(function(k){
      if(spec[k]&&spec[k].text) pr[k]=spec[k];});
    if(spec.nums) pr.showNums=1;
    if(spec.loop) pr.auto={on:1};
    return pr;
  }

  /* ---- Landing it --------------------------------------------------- */
  /* What this import will cost, said before it happens, the export
     dialog's twin (pptxConfirmLosses). Nothing to lose means no dialog. A
     Word file's question is a Word file's (`word`): it is opened as a
     logbook, and it is the .docx that is not changed. */
  function pptxConfirmImport(name,lost,word){
    if(!lost.length) return Promise.resolve(true);
    return new Promise(function(res){
      askYes({title:(word?'Open':'Import')+' \u201c'+name+'\u201d?',
        what:'Not everything comes across as it is:\n\n\u2022 '
          +lost.join('\n\u2022 '),
        note:word?'The Word file itself is not changed.'
          :'The .pptx itself is not changed.',
        help:word?'A Word file can hold things a logbook does not have, so '
          +'these arrive simplified or are left out. Everything else comes '
          +'across editable, in a new logbook.\n\nA chart or a drawing '
          +'this cannot read comes across if you save it as a picture in '
          +'Word first.'
          :'A .pptx can hold things this editor does not have, so these '
          +'arrive simplified or are left out. Everything else comes '
          +'across editable.\n\nA chart of a kind this cannot read comes '
          +'across if you save it as a picture in PowerPoint first.',
        ok:word?'Open it':'Import it',cancel:'Not now'},
        function(y){res(y===true);});
    });
  }
  /* Every picture settles the way a pasted one does: a display copy on the
     slide and the full bytes in the original store, so the deck stays small
     and a re-export gets the real pixels back. */
  function pptxSettleImages(pr){
    var jobs=[];
    (pr.slides||[]).forEach(function(sl){
      if(sl.bgp) jobs.push(fpSettle(sl.bgp));
      (sl.annots||[]).forEach(function(a){
        if(a&&a.fp) jobs.push(fpSettle(a.fp));
        if(a&&a.fps) Object.keys(a.fps).forEach(function(k){
          jobs.push(fpSettle(a.fps[k]));});
        if(a&&a.k==='video'&&a.src){
          /* into the store, off the item. The probe fills in what the .pptx
             did not say (length, and a poster if none came). */
          var key=mediaKeyNew(),vsrc=a.src,kind=a.audio?'audio':'video';
          mediaPut(key,{src:vsrc,mime:String(a.mime||''),
            name:String(a.name||'')});
          a.vkey=key;delete a.src;delete a.mime;
          jobs.push(mediaProbe(vsrc,kind).then(function(info){
            if(info.dur) a.dur=Math.round(info.dur*100)/100;
            if(!a.poster&&info.poster) a.poster=info.poster;
          }).catch(function(){}));
          if(a.poster) jobs.push(shrinkDataUrl(a.poster).then(function(sm){
            if(sm) a.poster=sm;}).catch(function(){}));
          return;
        }
        if(!a||a.k!=='image'||!a.src) return;
        var full=a.src;
        jobs.push(shrinkDataUrl(full).then(function(small){
          if(!small||small===full) return null;
          a.src=small;
          var k=okeyNew();
          return idbPut(k,full).then(function(){a.okey=k;})
            .catch(function(){});
        }).catch(function(){}));
      });
    });
    return Promise.all(jobs);
  }
  function importPptxSpec(got,name){
    toastAway();   /* read: what comes next is a question or its result */
    if(!got||!got.spec||!Array.isArray(got.spec.slides)){
      toast('That file does not look like a .pptx presentation');
      return;
    }
    var lost=(got.lost||[]).slice();
    var nm=String(name||got.name||got.spec.title||'presentation');
    var pr=specToPres(got.spec,nm,lost);
    /* returned, so several files land one after another */
    return pptxConfirmImport(pr.name,lost).then(function(go){
      if(!go) return false;
      return pptxSettleImages(pr).then(function(){return true;});
    }).then(function(settled){
      if(!settled) return 0;
      return importDeckTextAsk(JSON.stringify({presentations:[pr]}));
    }).then(function(n){
      if(!n) return;
      /* the file you opened was a .pptx; the one you will save is not,
         so the destination is "a file on your computer" the way the
         .junoview door sets it, and the first Save asks where once */
      bindFile(pres.name,null);
      fileName=pr.name+'.junoview.html';
      if(canPickFile) setTarget('file');
      toast('Imported '+pr.slides.length+' slide'
        +(pr.slides.length===1?'':'s')
        +(lost.length?'. '+lost.length+' thing'+(lost.length===1?'':'s')
          +' could not be brought in':''),6000);
    });
  }
  function pptxFileB64(file){
    return file.arrayBuffer().then(function(buf){
      var u8=new Uint8Array(buf),out='',CH=0x8000;
      for(var i=0;i<u8.length;i+=CH)
        out+=String.fromCharCode.apply(null,u8.subarray(i,i+CH));
      return btoa(out);
    });
  }
  /* a .pptx the browser holds: picked, dropped or fetched. The app
     hands the bytes to its server; the web build hands them to
     Pyodide; a rendered export has neither and says so. */
  function importPptxFile(file){
    if(!file) return false;
    var name=file.name||'presentation.pptx';
    var web=!!(window.semPy&&window.semPy.importPptx);
    if(APP.mode!=='app'&&!web){
      toast('.pptx import needs the Junoview app or web build',6000);
      return true;
    }
    /* up until the file is read, which the first time brings Python in */
    toast('Reading '+name+'…',600000);
    return pptxFileB64(file).then(function(b64){
      if(APP.mode==='app')
        return APP.api('/api/importpptx',{name:name,b64:b64});
      return Promise.resolve(window.semPy.importPptx(name,b64)).then(function(j){
        return (typeof j==='string')?JSON.parse(j):j;
      });
    }).then(function(got){
      return importPptxSpec(got,name);
    }).catch(function(e){
      toast(deckOpenFail(name,e),6000);
    });
  }
  /* Several files at once. Picked together, they are read and land one
     after another, each its own presentation with its own
     won't-come-across question, so one slow file never races another. */
  function importPptxFiles(files){
    var list=[].slice.call(files||[]).filter(Boolean);
    if(!list.length) return Promise.resolve(0);
    var n=0;
    return list.reduce(function(p,f){
      return p.then(function(){
        return Promise.resolve(importPptxFile(f)).then(function(){n++;});
      });
    },Promise.resolve()).then(function(){
      if(list.length>1) toast(n+' PowerPoint files read',5000);
      return n;
    });
  }
  /* a path on this computer, from the Open dialog (app only) */
  function importPptxPath(path){
    if(APP.mode!=='app'){
      toast('Opening a path needs the Junoview app');
      return;
    }
    toast('Reading '+path+'…',600000);
    APP.api('/api/readpptx',{path:path}).then(function(got){
      importPptxSpec(got,got&&got.name||path);
    }).catch(function(e){
      toast('Could not import: '+((e&&e.message)||e),6000);
    });
  }
  function openPptxFile(){
    if(window.showOpenFilePicker){
      var accept={};
      accept['application/vnd.openxmlformats-officedocument'
        +'.presentationml.presentation']=['.pptx','.potx','.ppsx','.pptm'];
      window.showOpenFilePicker({
        types:[{description:'.pptx presentation',accept:accept}],
        multiple:true
      }).then(function(hs){
        return Promise.all((hs||[]).map(function(h){return h.getFile();}))
          .then(importPptxFiles);
      }).catch(function(){});
      return;
    }
    var fi=document.getElementById('pptxfile');
    if(fi) fi.click();
  }
  /* ---- Entry points, called from the boot sequence ---- */
  function pptxImportBoot(){
    var fi=document.getElementById('pptxfile');
    if(fi){
      fi.multiple=true;
      fi.addEventListener('change',function(){
        var fs=[].slice.call(this.files||[]);
        this.value='';
        if(fs.length) importPptxFiles(fs);
      });
    }
    /* app.js's window drop and its Open dialog call these; the tests
       and a browser check reach the seam the same way */
    window.SemApp.deckImportPptx=importPptxFile;
    window.SemApp.deckImportPptxPath=importPptxPath;
    window.SemDeckImportPptx=importPptxFile;
    window.SemDeckImportPptxFiles=importPptxFiles;
    window.SemDeckImportPptxSpec=importPptxSpec;
  }
