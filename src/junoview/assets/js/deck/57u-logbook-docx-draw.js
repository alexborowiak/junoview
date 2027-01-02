/* 57u-logbook-docx-draw.js: what Word draws, opened in a logbook.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- A Word file's drawings, equations and page ----
     Read in the page itself, as 57s does:
       - A floating picture (wp:anchor) lands where Word put it: across
         from its paragraph's page, at Word's offset or alignment from the
         page, the margins or the paragraph, with Word's wrapping (Square
         on both sides, one side or the larger, Tight and Through as
         Square, Top and bottom, Behind and In front of text). Its page is
         only known once the words are laid out, so the import keeps where
         it is anchored (lbDxPend) and lbDxPlace puts it there after each
         section's first layout (lbDocxSettleAll).
       - A shape or text box drawn in Word (wps:wsp) becomes the editor's
         own: a rectangle, an ellipse and the other preset outlines as a
         shape with its fill and line, a line or connector as a line, one
         drawn by hand as a drawing or a shape with its outline, a text box
         as a text box with its words, fill and wrap (57u2 reads how each
         of them looks).
       - A group, or a drawing canvas, is each thing in it, where it is in
         the group, held together as the editor's own groups are (dxuGroup).
       - A chart becomes a native chart from the numbers Word keeps with it
         (57j3-logbook-charts.js).
       - An equation (Office Math, m:oMath) becomes LaTeX between $ signs
         ($$ for one on its own line), which the logbook typesets:
         fractions, scripts, roots, delimiters, sums and integrals,
         functions, accents, bars, matrices and equation arrays, and the
         Greek letters and operators by name.
       - A US Letter page comes in as Letter; any other size as the nearest
         of A4 and Letter, said in the question.
     Still listed as left out: SmartArt, old-style VML drawings, a picture
     in a format a browser cannot show. */
  var DXU_WP='http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing';
  var DXU_A='http://schemas.openxmlformats.org/drawingml/2006/main';
  var DXU_WPS='http://schemas.microsoft.com/office/word/2010/wordprocessingShape';
  var DXU_C='http://schemas.openxmlformats.org/drawingml/2006/chart';
  var DXU_M='http://schemas.openxmlformats.org/officeDocument/2006/math';
  /* the floating things of the file just read, by object id: their
     paragraph and Word's place for them, for lbDxPlace */
  var lbDxPend=null;
  function dxuNs(el,ns,name){
    return el?Array.prototype.slice.call(el.getElementsByTagNameNS(ns,name)):[];
  }
  function dxuKid(el,ns,name){
    if(!el) return null;
    for(var c=el.firstElementChild;c;c=c.nextElementSibling)
      if(c.localName===name&&(!ns||c.namespaceURI===ns)) return c;
    return null;
  }
  function dxuKids(el,name){
    var o=[];
    if(el) for(var c=el.firstElementChild;c;c=c.nextElementSibling)
      if(!name||c.localName===name) o.push(c);
    return o;
  }
  /* the page a Word file's size names: A4 or Letter, either way round */
  var DXU_PAGES=[['a4',210,297],['lt',215.9,279.4]];
  function dxuPage(wmm,hmm){
    var land=wmm>hmm,s=Math.min(wmm,hmm),l=Math.max(wmm,hmm),best=null,bd=Infinity;
    DXU_PAGES.forEach(function(p){
      var d=Math.abs(s-p[1])+Math.abs(l-p[2]);
      if(d<bd){bd=d;best=p;}
    });
    return {id:best[0]+(land?'l':'p'),off:bd>8,
      w:land?best[2]:best[1],h:land?best[1]:best[2],
      label:(best[0]==='lt'?'Letter':'A4')+(land?' landscape':' portrait')};
  }
  /* A colour Word names: its own, one of a few by name, or the theme's
     (`theme` is dxiFxTheme's), lighter or darker as its gallery says one.
     '' for none. */
  var DXU_NAMED={black:'#000000',white:'#ffffff',red:'#ff0000',
    green:'#008000',blue:'#0000ff',yellow:'#ffff00',orange:'#ffa500',
    purple:'#800080',gray:'#808080'};
  function dxuColour(el,theme){
    var k=dxuNs(el,DXU_A,'*').filter(function(q){
      return /^(srgb|scheme|sys|prst)Clr$/.test(q.localName);})[0];
    if(!k) return '';
    var n=k.localName,
      v=String(k.getAttribute(n==='sysClr'?'lastClr':'val')||''),
      c=n==='schemeClr'?(theme||{})[DXI_FX_SCH[v]||v]
        :n==='prstClr'?DXU_NAMED[v]
        :/^[0-9a-f]{6}$/i.test(v)?'#'+v.toLowerCase():'';
    return c?dxuShade(c,function(m){
      var q=dxuKid(k,DXU_A,m);
      return q?(+q.getAttribute('val')||0)/100000:null;}):'';
  }
  /* A theme's colour lighter or darker, as Office works one out: lumMod and
     lumOff change its lightness and leave its hue as strong, tint and shade
     mix white and black into the light itself. change(name) is how much of
     one, or null. */
  function dxuShade(c,change){
    var v=(rgbOf(c)||[0,0,0]).map(function(q){return q/255;}),
      lm=change('lumMod'),lo=change('lumOff'),
      ti=change('tint'),sh=change('shade');
    if(lm!=null||lo!=null){
      var l=(Math.max.apply(null,v)+Math.min.apply(null,v))/2,
        to=Math.max(0,Math.min(1,l*(lm==null?1:lm)+(lo||0))),
        room=1-Math.abs(2*l-1),k=room?(1-Math.abs(2*to-1))/room:0;
      v=v.map(function(q){return to+(q-l)*k;});
    }
    if(ti!=null||sh!=null) v=v.map(function(q){
      q=q<=0.04045?q/12.92:Math.pow((q+0.055)/1.055,2.4);
      if(ti!=null) q=q*ti+1-ti;
      if(sh!=null) q*=sh;
      return q<=0.0031308?q*12.92:1.055*Math.pow(q,1/2.4)-0.055;});
    return tblHex(v.map(function(q){return q*255;}));
  }
  /* how solid that colour is, 0 to 1 */
  function dxuSolid(el){
    var q=dxuNs(el,DXU_A,'alpha')[0];
    return q?Math.max(0,Math.min(1,(+q.getAttribute('val')||0)/100000)):1;
  }
  /* the widths of the theme's three lines (EMU), for a shape that wears one */
  function dxuThemeLines(z){
    var th=dxiXml(z,'word/theme/theme1.xml');
    return dxuKids(th&&dxuNs(th.documentElement,DXU_A,'lnStyleLst')[0],'ln')
      .map(function(l){return +l.getAttribute('w')||0;});
  }
  /* ---- where a floating thing is: Word's anchor, read ------------------- */
  /* frames in mm: [start, end] of what an offset or alignment is from */
  function dxuFrame(rel,horiz,cx){
    var m=cx.lbm||{t:25.4,r:25.4,b:25.4,l:25.4};
    if(horiz){
      if(rel==='page') return [0,cx.pw];
      if(rel==='leftMargin'||rel==='insideMargin') return [0,m.l];
      if(rel==='rightMargin'||rel==='outsideMargin') return [cx.pw-m.r,cx.pw];
      return [m.l,cx.pw-m.r];          /* margin, column, character */
    }
    if(rel==='page') return [0,cx.ph];
    if(rel==='topMargin'||rel==='insideMargin') return [0,m.t];
    if(rel==='bottomMargin'||rel==='outsideMargin') return [cx.ph-m.b,cx.ph];
    return [m.t,cx.ph-m.b];            /* margin (paragraph and line: later) */
  }
  function dxuPos(anchor,horiz,size,cx){
    var p=dxuKid(anchor,DXU_WP,horiz?'positionH':'positionV');
    var rel=p?String(p.getAttribute('relativeFrom')||''):'';
    var off=dxuKid(p,DXU_WP,'posOffset'),al=dxuKid(p,DXU_WP,'align');
    var o={rel:rel,off:off?(+off.textContent||0)/DX_EMU_MM:null,
      al:al?String(al.textContent||''):''};
    /* paragraph and line are known only once the words are laid out */
    o.para=!horiz&&(rel==='paragraph'||rel==='line');
    var f=dxuFrame(rel,horiz,cx);
    if(o.para) f=[0,cx.ph];
    var at;
    if(o.off!=null) at=f[0]+o.off;
    else if(o.al==='right'||o.al==='bottom'||o.al==='outside') at=f[1]-size;
    else if(o.al==='center') at=(f[0]+f[1]-size)/2;
    else at=f[0];
    o.mm=at;
    return o;
  }
  /* Word's wrapping, as a logbook's (a.wrap, a.wside) */
  function dxuWrap(anchor){
    var w={wrap:'square'};
    var sq=dxuKid(anchor,DXU_WP,'wrapSquare')||dxuKid(anchor,DXU_WP,'wrapTight')
      ||dxuKid(anchor,DXU_WP,'wrapThrough');
    if(sq){
      var t=String(sq.getAttribute('wrapText')||'bothSides');
      if(t==='left') w.wside='l';
      else if(t==='right') w.wside='r';
      else if(t==='largest') w.wside='big';
      return w;
    }
    if(dxuKid(anchor,DXU_WP,'wrapTopAndBottom')) return {wrap:'tb'};
    if(dxuKid(anchor,DXU_WP,'wrapNone'))
      return {wrap:anchor.getAttribute('behindDoc')==='1'?'behind':'front'};
    return w;
  }
  /* a floating thing's box and wrap, on its section's first page for
     now, and where its paragraph will put it (lbDxPend). `cx.at` is the
     group it is in, and where in that: the group is what is placed. A
     group in line with the words has no anchor, and is a floating thing
     on its paragraph with the words above and below it. */
  function dxuPlace(a,anchor,wmm,hmm,cx){
    var g=cx.at||{x:0,y:0,w:wmm,h:hmm,al:cx.al},m=cx.lbm||{},
      l=m.l||25.4,r=cx.pw-(m.r||25.4)-g.w;
    var H=anchor?dxuPos(anchor,true,g.w,cx)
        :{mm:g.al==='c'?(l+r)/2:g.al==='r'?r:l},
      V=anchor?dxuPos(anchor,false,g.h,cx):{para:true,off:0};
    var x=Math.max(0,Math.min(cx.pw-Math.min(g.w,cx.pw),H.mm))+g.x;
    var y=V.para?(m.t||25.4)+(V.off||0):V.mm;
    y=Math.max(0,Math.min(cx.ph-Math.min(g.h,cx.ph),y))+g.y;
    a.x=Math.round(x/cx.pw*100*1000)/1000;
    a.y=Math.round(y/cx.ph*100*1000)/1000;
    var w=anchor?dxuWrap(anchor):{wrap:'tb'};
    a.wrap=w.wrap;
    if(w.wside) a.wside=w.wside;
    /* until it is on its page it moves no words: the page it belongs on
       is found from where its paragraph falls, and a picture already
       wrapping words on the first page would have pushed that paragraph
       down (lbDxPlace gives the wrap back) */
    if(cx.pend){
      cx.pend.push({oid:a.oid,sec:cx.sec(),pi:cx.pi(),v:V,hmm:g.h,dy:g.y,y:a.y,
        wrap:w.wrap,wside:w.wside||''});
      a.wrap='front';delete a.wside;
    }
    return a;
  }
  /* ---- a group, or a drawing canvas -------------------------------------- */
  /* What it holds: each shape, picture and chart with its box in millimetres
     from the group's corner. A group has its own units inside, its own turn
     and mirroring, and may hold groups; what those make of a thing's own
     turn and mirroring is written into its xfrm, where the readers of a
     shape and of a picture look. */
  function dxuGroup(g,wmm,hmm){
    var out=[];
    function num(el,k){return (el&&+el.getAttribute(k))||0;}
    function box(xf){
      var o=dxuKid(xf,DXU_A,'off'),e=dxuKid(xf,DXU_A,'ext'),
        co=dxuKid(xf,DXU_A,'chOff'),ce=dxuKid(xf,DXU_A,'chExt');
      return {x:num(o,'x'),y:num(o,'y'),w:num(e,'cx'),h:num(e,'cy'),
        rot:num(xf,'rot')/60000,fh:xf.getAttribute('flipH')==='1',
        fv:xf.getAttribute('flipV')==='1',cx:num(co,'x'),cy:num(co,'y'),
        cw:num(ce,'cx'),ch:num(ce,'cy')};
    }
    /* the whole of it is as big as the drawing says; a canvas has no units
       of its own */
    var xf0=g.localName==='wgp'&&g.getElementsByTagNameNS('*','xfrm')[0],
      all=xf0?box(xf0):{rot:0,fh:false,fv:false,cx:0,cy:0,
        cw:wmm*DX_EMU_MM,ch:hmm*DX_EMU_MM};
    all.x=all.y=0;all.w=wmm;all.h=hmm;
    /* a thing of the group G, as what holds G sees it */
    function seen(b,G){
      var sx=G.cw?G.w/G.cw:1,sy=G.ch?G.h/G.ch:1,w=b.w*sx,h=b.h*sy,
        mx=(b.x-G.cx)*sx+(w-G.w)/2,my=(b.y-G.cy)*sy+(h-G.h)/2,
        t=G.rot*Math.PI/180,rot=b.rot;
      if(G.fh){mx=-mx;rot=-rot;}
      if(G.fv){my=-my;rot=-rot;}
      return {x:G.x+(G.w-w)/2+mx*Math.cos(t)-my*Math.sin(t),
        y:G.y+(G.h-h)/2+mx*Math.sin(t)+my*Math.cos(t),
        w:w,h:h,rot:rot+G.rot,fh:b.fh!==G.fh,fv:b.fv!==G.fv};
    }
    (function walk(g,held){
      Array.prototype.forEach.call(g.childNodes,function(el){
        var n=el.localName,grp=n==='grpSp'||n==='wgp';
        if(!grp&&!/^(wsp|pic|graphicFrame)$/.test(n)) return;
        var xf=el.getElementsByTagNameNS('*','xfrm')[0];
        if(!xf) return;
        var b=box(xf);
        if(grp){walk(el,[b].concat(held));return;}
        held.forEach(function(G){b=seen(b,G);});
        xf.setAttribute('rot',Math.round(((b.rot%360+360)%360)*60000));
        xf.setAttribute('flipH',b.fh?'1':'0');
        xf.setAttribute('flipV',b.fv?'1':'0');
        out.push({el:el,x:b.x,y:b.y,w:b.w,h:b.h});
      });
    })(g,[all]);
    return out;
  }
  /* ---- a picture as Word shows it ---------------------------------------- */
  /* Its turn, mirroring and crop, and a frame it is stretched to. A phone's
     photo has a note of which way up it is, which a browser follows and
     Word does not (45-images.js): when Word turns its frame by the same
     turn, the photo keeps its note and its frame lies straight, else the
     note goes. Returns the picture's bytes. */
  function dxuPicture(a,el,bytes,cx){
    var A=DXU_A,sp=dxuNs(el,'http://schemas.openxmlformats.org/drawingml/'
        +'2006/picture','spPr')[0],xf=sp&&dxuKid(sp,A,'xfrm'),
      sr=dxuNs(el,A,'srcRect')[0],c={},cut=false,note=exifNote(bytes);
    var rot=(((xf&&+xf.getAttribute('rot')||0)/60000)%360+360)%360,
      fh=!!xf&&xf.getAttribute('flipH')==='1',
      fv=!!xf&&xf.getAttribute('flipV')==='1',turn=0;
    ['l','t','r','b'].forEach(function(k){
      c[k]=(sr&&+sr.getAttribute(k)||0)/1000;if(c[k]) cut=true;});
    if(note&&note.v>1){
      turn={3:180,6:90,8:270}[note.v]||0;
      if(turn&&!fh&&!fv&&Math.round(rot)===turn){
        rot=0;
        var to={90:'trbl',180:'rblt',270:'bltr'}[turn],c0=c;
        c={};
        'ltrb'.split('').forEach(function(k,i){c[to.charAt(i)]=c0[k];});
        if(turn!==180){
          var w=a.h*cx.ph/cx.pw,h=a.w*cx.pw/cx.ph;
          /* (one in line stays at the start of its line) */
          if(a.wrap!=='inline'){a.x+=(a.w-w)/2;a.y+=(a.h-h)/2;}
          a.w=w;a.h=h;
        }
      } else bytes=exifPlain(bytes);
    }
    if(rot) a.rot=Math.round(rot*100)/100;
    if(fh) a.flipH=1;
    if(fv) a.flipV=1;
    dxuPicLook(a,sp,dxuNs(el,A,'blip')[0],cx);
    if(cut) pptCropped(a,c);
    else {
      var d=picSizeIn(bytes),k=d[1]?d[0]/d[1]/(a.w*cx.pw/(a.h*cx.ph)):1;
      if(Math.abs(k-1)>0.015) a.stretch=1;
    }
    return bytes;
  }
  /* ---- a shape or text box Word drew ------------------------------------ */
  /* Word's shapes are PowerPoint's presets, and so are the editor's
     (13-shapes.js), with the values their handles were left at */
  function dxuAdj(geom){
    var out={};
    (geom?dxuNs(geom,DXU_A,'gd'):[]).forEach(function(g){
      var m=/^val (-?\d+)$/.exec(String(g.getAttribute('fmla')||''));
      if(m) out[String(g.getAttribute('name')||'')]=+m[1];});
    return out;
  }
  /* a line's width in the editor's units (720 is a page's height), or
     `def` (EMU) where it says none */
  function dxuSw(ln,cx,def){
    var w=(ln&&+ln.getAttribute('w'))||def||0;
    var pt=w?w/12700:0.75;
    return Math.max(0.5,Math.round(pt/(cx.ph/25.4*72)*SW_REF_H*10)/10);
  }
  /* How a box holds its words: the room round them, where they stand, and
     its height, unless it grows with them */
  function dxuBody(a,bp,cx){
    a.ins=[['lIns',91440],['tIns',45720],['rIns',91440],['bIns',45720]]
      .map(function(q){
        var v=bp&&bp.getAttribute(q[0]);
        v=v==null||v===''?q[1]:+v||0;
        return Math.round(v/DX_EMU_MM/cx.ph*1e5)/1e3;});
    if(bp&&bp.getAttribute('wrap')==='none') a.nowrap=1;
    if(!(bp&&dxuKid(bp,DXU_A,'spAutoFit'))) a.fh=a.h;
    delete a.h;
    var va={ctr:'m',b:'b'}[(bp&&bp.getAttribute('anchor'))||''];
    if(va&&a.fh) a.va=va;
  }
  /* Pictures in a text box: an editor's box holds only words, so each
     stands on the box where its line was, and the words under it start as
     far down as it is tall. The line below one that is its caption becomes a
     real caption and leaves the words. `ps` are the box's paragraphs,
     `inside` [{im, i: the paragraphs above it, al: its line's side}]. */
  function dxuInBox(a,ps,inside,anchor,wmm,hmm,cx){
    var out=[],pt=25.4/72,held=cx.at||{x:0,y:0,w:wmm,h:hmm},was=cx.at,
      room=a.ins.map(function(v){return v/100*cx.ph;}),
      wide=wmm-room[0]-room[2],gap=(a.paft||0)*cx.base*pt,
      y=room[1],n=0,gone=0;
    function pc(mm){return Math.round(mm/cx.ph*1e5)/1e3;}
    /* a paragraph of words, about */
    function tall(p){
      return Math.max(1,Math.ceil(paraPlain(p.h).length*cx.base*pt/2/wide))
        *(a.lh||1.35)*cx.base*pt+(p.sb||0)*pt+(p.sa!=null?p.sa*pt:gap);
    }
    function put(o,x,w,h){
      cx.at={x:held.x+x,y:held.y+y,w:held.w,h:held.h,al:held.al};
      out.push(dxuPlace(o,anchor,w,h,cx));
    }
    inside.forEach(function(q){
      var im=q.im,w=im.w/100*cx.pw,h=im.h/100*cx.ph,i=q.i-gone,cap;
      for(;n<i;n++) y+=tall(ps[n]);
      put(im,room[0]+(q.al==='c'?(wide-w)/2:q.al==='r'?wide-w:0),w,h);
      y+=h;
      if(ps[i]&&ps[i].cpt&&(cap=dxiCaption(im,ps[i]))){
        ps.splice(i,1);gone++;
        cap.oid=im.oid+'c';
        cap.w=Math.round(wide/cx.pw*1e5)/1e3;
        var line=cx.base*pt*1.6;
        put(cap,room[0],wide,line);
        /* (its picture is what the page's words go round) */
        delete cap.wrap;delete cap.wside;
        if(cx.pend) cx.pend[cx.pend.length-1].wrap='';
        y+=line;h+=line;
      }
      if(!i) a.ins[1]+=pc(h+gap);
      else if(ps[i]) ps[i].sb=Math.round(((ps[i].sb||0)+(h+gap)/pt)*10)/10;
      else a.ins[3]+=pc(h+gap);
      /* (the room above a paragraph is counted with it) */
      y+=i&&ps[i]?-h:gap;
    });
    cx.at=was;
    return out;
  }
  /* (a box's pictures and captions come back in cx.more) */
  function dxuShape(wsp,anchor,wmm,hmm,cx){
    var sp=dxuKid(wsp,DXU_WPS,'spPr');
    var geom=sp&&dxuNs(sp,DXU_A,'prstGeom')[0];
    var prst=geom?String(geom.getAttribute('prst')||'rect'):'rect';
    var ln=sp&&dxuKid(sp,DXU_A,'ln');
    var cust=!geom&&sp&&dxuKid(sp,DXU_A,'custGeom');   /* drawn by hand */
    var noLine=!!(ln&&dxuKid(ln,DXU_A,'noFill'));
    var lineEl=ln&&dxuKid(ln,DXU_A,'solidFill');
    var lineCol=lineEl?dxuColour(lineEl,cx.theme):'';
    /* the style's, for what the shape does not say (Word's default blue
       shape, its words white) */
    var style=dxuKid(wsp,DXU_WPS,'style');
    function worn(n){
      var r=style&&dxuKid(style,DXU_A,n);
      return r&&r.getAttribute('idx')!=='0'?dxuColour(r,cx.theme):'';
    }
    var paint=dxuFill(sp,worn('fillRef'),cx),fill=paint.fill;
    var lineDef=worn('lnRef'),wordDef=worn('fontRef');
    if(wordDef===(cx.theme||{}).dk1) wordDef='';   /* the page's own ink */
    var lineW=(cx.lines||[])[((style&&dxuKid(style,DXU_A,'lnRef'))
      ?+dxuKid(style,DXU_A,'lnRef').getAttribute('idx')||0:0)-1]||0;
    var dash=ln&&dxuKid(ln,DXU_A,'prstDash');
    dash=PPT_DASH[(dash&&dash.getAttribute('val'))||'']||'';
    if(dash==='solid') dash='';
    if(!lineCol&&!lineDef) noLine=true;
    /* an outline a colour shows through */
    if(lineCol&&dxuSolid(lineEl)<1)
      lineCol=shapeFill(lineCol,dxuSolid(lineEl));
    var oid='d'+Date.now().toString(36)+(cx.n());
    /* its turn and mirroring */
    var xf0=sp&&dxuKid(sp,DXU_A,'xfrm'),rot=dxuNum(xf0,'rot')/60000%360,
      fh=dxuNum(xf0,'flipH')===1,fv=dxuNum(xf0,'flipV')===1;
    /* a line from the first of `way` to the last (places in its box, 0 to
       1), as the box is mirrored and turned; `sharp` with corners */
    function lineOf(way,sharp){
      var box=dxuPlace({oid:oid},anchor,wmm,hmm,cx),t=rot*Math.PI/180,
        P=way.map(function(q){
          var x=(q[0]-0.5)*wmm*(fh?-1:1),y=(q[1]-0.5)*hmm*(fv?-1:1);
          return [box.x+(wmm/2+x*Math.cos(t)-y*Math.sin(t))/cx.pw*100,
            box.y+(hmm/2+x*Math.sin(t)+y*Math.cos(t))/cx.ph*100];}),
        z=P.length-1;
      function end(n){return ln&&dxuKid(ln,DXU_A,n);}
      function head(e){return PPT_HEADS[(e&&e.getAttribute('type'))||'']||'none';}
      /* (Word's heads are as many times the line's width as PowerPoint's) */
      var big=end('tailEnd')||end('headEnd');
      big={sm:'sm',lg:'lg'}[(big&&big.getAttribute('w'))||'']||'md';
      var l={k:'arrow',x1:P[0][0],y1:P[0][1],x2:P[z][0],y2:P[z][1],oid:oid,
        color:lineCol||lineDef||'#000000',sw:dxuSw(ln,cx,lineW),
        head:head(end('tailEnd')),tail:head(end('headEnd')),hsz:big,
        hmul:{sm:2,md:3,lg:5}[big]};
      if(z>1){l.mid=P.slice(1,z);if(sharp) l.sharp=1;}
      if(dash) l.style=dash;
      dxuLooks(l,sp,cx);
      return l;
    }
    /* a line or connector: the editor's own elbow goes out sideways first,
       or (one lying on its side in the file) up or down first */
    if(/^(line|straightConnector1|(bent|curved)Connector\d)$/.test(prst)){
      var way=dxuRoute(prst,dxuAdj(geom)),
        own=prst==='bentConnector3'&&!(rot%90)&&way[0][0]===0.5,
        l1=lineOf([[0,0]].concat(own?[]:way,[[1,1]]),/^bent/.test(prst));
      if(own) l1.bend=rot%180?'v':'h';
      return l1;
    }
    /* A freeform: with nothing in it a drawing, or a line when it is one
       stroke with a head on it; a filled one a shape with an outline of its
       own */
    var strokes=cust?dxuOutline(cust,wmm*DX_EMU_MM,hmm*DX_EMU_MM):[],rings=null;
    if(cust){
      var full=fill||paint.grad||paint.fp;
      rings=shbRingsNorm(strokes.filter(function(s){
        return full&&s.filled&&s.pts.length>2;}).map(function(s){return s.pts;}));
      if(!rings&&!dxuNs(wsp,DX_W,'txbxContent').length){
        if(!strokes.length||noLine) return null;
        var one=strokes[0],heads=['headEnd','tailEnd'].some(function(n){
          var e=ln&&dxuKid(ln,DXU_A,n);
          return e&&(e.getAttribute('type')||'none')!=='none';});
        if(heads&&strokes.length===1&&!one.closed&&one.ends.length<40)
          return lineOf(one.ends,one.pts.length===one.ends.length);
        return dxuDrawn(strokes);
      }
    }
    function dxuDrawn(ss){
      var soft=ss.every(function(s){return s.smooth;}),
        ways=ss.map(function(s){
          return (soft?s.ends:s.pts).concat(s.closed?[s.pts[0]]:[])
            .map(function(q){return [fh?1-q[0]:q[0],fv?1-q[1]:q[1]];});}),
        d={k:'draw',oid:oid,w:dxuR(wmm/cx.pw*100,1e3),h:dxuR(hmm/cx.ph*100,1e3),
          pts:ways[0],color:lineCol||lineDef,sw:dxuSw(ln,cx,lineW)};
      if(ways.length>1) d.more=ways.slice(1).map(function(w){return {pts:w};});
      if(!soft) d.sharp=1;
      if(dash) d.style=dash;
      if(rot) d.rot=dxuR((rot+360)%360,100);
      return done(d);
    }
    var a={oid:oid,w:Math.round(wmm/cx.pw*100*1000)/1000,
      h:Math.round(hmm/cx.ph*100*1000)/1000},was=cx.at;
    /* A text box's words: its paragraphs, those in a field of a cover page
       and the cells of a table too (a text box here holds lines), and the
       pictures among them */
    var tb=dxuKid(wsp,DXU_WPS,'txbx'),tc=tb&&dxuNs(tb,DX_W,'txbxContent')[0],
      ps=[],inside=[],bent=tc?dxuWarp(wsp,cx):null;
    if(tc){
      if(dxuNs(tc,DX_W,'tbl').length) cx.lose('table in a text box, kept as lines');
      var al0=cx.al;
      cx.at=null;
      dxuNs(tc,DX_W,'p').forEach(function(p){
        var held=cx.held=[],qs=cx.paragraph(p,wordDef.slice(1));
        cx.held=null;
        held.forEach(function(im){inside.push({im:im,i:ps.length,al:cx.al});});
        /* (a line that held only a picture is the picture's) */
        if(held.length&&!parasText(qs).trim()) return;
        ps=ps.concat(qs);
      });
      cx.rooms(ps);
      /* (the breaks our own lines were ended with) */
      if(bent&&bent.look&&bent.look.cuts) twpFold(ps.map(function(p){
        return p.h;}),bent.look.cuts,1).forEach(function(h,i){ps[i].h=h;});
      cx.at=was;cx.al=al0;
      /* one in line with the page's words, with pictures on it */
      if(inside.length&&!anchor&&!was)
        cx.at={x:0,y:0,w:wmm,h:hmm,al:al0};
    }
    function placed(o){
      if(anchor||cx.at) return dxuPlace(o,anchor,wmm,hmm,cx);
      o.x=((cx.lbm&&cx.lbm.l)||25.4)/cx.pw*100;
      o.y=((cx.lbm&&cx.lbm.t)||25.4)/cx.ph*100;
      o.wrap='inline';
      return o;
    }
    /* its effects, and it is made */
    function done(o,more){
      if(o!==a) placed(o);
      dxuShadow(o,sp,cx);
      dxuLooks(o,sp,cx,more);
      cx.nObj++;
      return o;
    }
    placed(a);
    if(paint.op<1) a.bgop=dxuR(paint.op,100);
    if(rot) a.rot=dxuR((rot+360)%360,100);
    /* (a text box is not mirrored) */
    function mirrored(){if(fh) a.flipH=1;if(fv) a.flipV=1;}
    /* a shape's inside */
    function filled(){
      if(!fill&&!paint.grad&&!paint.fp) return;
      a.fill=1;
      if(paint.grad) a.grad=paint.grad;
      else if(paint.fp) a.fp=paint.fp;
      else a.fillc=fill;
    }
    /* a text box: its words, its fill */
    if(tc){
      var b={h:a.h},tall=a.h;
      cx.norm.box(b,cx.ph,1);
      dxuBody(b,dxuKid(wsp,DXU_WPS,'bodyPr'),cx);
      if(inside.length) cx.more=dxuInBox(b,ps,inside,anchor,wmm,hmm,cx);
      cx.at=was;
      var words=parasText(ps);
      /* a box that only held pictures, and does not show itself */
      if(inside.length&&!words.trim()&&!fill&&noLine) return null;
      if(words.trim()||(prst==='rect'&&!fill&&!inside.length)){
        delete a.h;
        Object.assign(a,b);
        a.k='text';
        a.text=words;
        if(wordDef) a.color=wordDef;
        var said=ps.filter(function(q){return paraPlain(q.h).trim();});
        if(said.length===1&&said[0].cpt) a.__cpt=said[0];
        else dxuWhole(a,ps,cx);
        if(!parasPlain(ps)) a.html=parasHtml(ps);
        /* words in a shape are the shape's own; a rectangle Word calls a
           text box is one here, its corners round or not */
        var cn=dxuKid(wsp,DXU_WPS,'cNvSpPr'),
          boxy=!cust&&/^(rect|roundRect)$/.test(prst)
            &&!!cn&&/^(1|true)$/.test(cn.getAttribute('txBox')||''),
          sid=!boxy&&!!words.trim()&&shpFromPrst(prst),
          rad=boxy&&prst==='roundRect'?dxuRad(geom,wmm,hmm,cx):null;
        if(noLine) a.bdc='none';
        else {
          a.bdc=lineCol||lineDef;a.bw=dxuSw(ln,cx,lineW);
          if(dash) a.bds=dash;
        }
        if(sid){
          a.shape=sid;a.fh=tall;
          a.bg=0;
          mirrored();
          if(!a.align) a.align='left';
          filled();
          var ad=shpAdjNorm(sid,dxuAdj(geom));
          if(ad) a.adj=ad;
          if(rings=rings||shbRingsNorm(strokes.map(function(s){return s.pts;}))){
            a.shape='free';a.rings=rings;}
        } else if(paint.grad) a.grad=paint.grad;
        else if(paint.fp){a.bgc=fill;a.fp=paint.fp;}
        else if(fill) a.bgc=fill;
        else a.bg=0;
        if(bent){
          twpFromPptx(a,{warp:bent,x:a.x,y:a.y,w:a.w,h:dxuR(tall,1e3),
            rot:a.rot,ins:a.ins,nowrap:a.nowrap,align:a.align});
          delete a.h;
        }
        return done(a,{rad:rad});
      }
    }
    a.k='rect';
    a.shape=shpFromPrst(prst)||'rect';
    mirrored();
    if(!shpFromPrst(prst)) cx.lose('shape drawn as a rectangle ('+prst+')');
    var adj=shpAdjNorm(a.shape,dxuAdj(geom));
    if(adj) a.adj=adj;
    a.color=noLine?'none':lineCol||lineDef;
    if(!noLine) a.sw=dxuSw(ln,cx,lineW);
    if(dash&&!noLine) a.style=dash;
    filled();
    if(rings){a.shape='free';a.rings=rings;}
    return done(a);
  }
  /* ---- a chart, from the numbers Word keeps with it --------------------- */
  function dxuCache(el){
    var c=el&&(dxuNs(el,DXU_C,'strCache')[0]||dxuNs(el,DXU_C,'numCache')[0]
      ||dxuNs(el,DXU_C,'strLit')[0]||dxuNs(el,DXU_C,'numLit')[0]);
    if(!c) return [];
    var pc=dxuKid(c,DXU_C,'ptCount');
    var n=pc?(+pc.getAttribute('val')||0):0;
    var out=[];
    dxuKids(c,'pt').forEach(function(pt){
      var i=+pt.getAttribute('idx')||0,v=dxuKid(pt,DXU_C,'v');
      out[i]=v?v.textContent:'';
    });
    for(var i=0;i<Math.max(n,out.length);i++) if(out[i]==null) out[i]='';
    return out;
  }
  /* ---- Office Math as LaTeX ------------------------------------------- */
  var DXU_SYM={'α':'\\alpha','β':'\\beta','γ':'\\gamma','δ':'\\delta',
    'ε':'\\epsilon','ϵ':'\\epsilon','ζ':'\\zeta','η':'\\eta','θ':'\\theta',
    'ϑ':'\\vartheta','ι':'\\iota','κ':'\\kappa','λ':'\\lambda','μ':'\\mu',
    'ν':'\\nu','ξ':'\\xi','π':'\\pi','ρ':'\\rho','σ':'\\sigma','ς':'\\varsigma',
    'τ':'\\tau','υ':'\\upsilon','φ':'\\phi','ϕ':'\\phi','χ':'\\chi','ψ':'\\psi',
    'ω':'\\omega','Γ':'\\Gamma','Δ':'\\Delta','Θ':'\\Theta','Λ':'\\Lambda',
    'Ξ':'\\Xi','Π':'\\Pi','Σ':'\\Sigma','Υ':'\\Upsilon','Φ':'\\Phi','Ψ':'\\Psi',
    'Ω':'\\Omega','×':'\\times','÷':'\\div','±':'\\pm','∓':'\\mp','≤':'\\leq',
    '≥':'\\geq','≠':'\\neq','≈':'\\approx','≡':'\\equiv','∼':'\\sim',
    '≃':'\\simeq','∝':'\\propto','∞':'\\infty','∂':'\\partial','∇':'\\nabla',
    '→':'\\to','←':'\\leftarrow','↔':'\\leftrightarrow','⇒':'\\Rightarrow',
    '⇐':'\\Leftarrow','⇔':'\\Leftrightarrow','∈':'\\in','∉':'\\notin',
    '∋':'\\ni','⊂':'\\subset','⊃':'\\supset','⊆':'\\subseteq','⊇':'\\supseteq',
    '∪':'\\cup','∩':'\\cap','∅':'\\emptyset','∀':'\\forall','∃':'\\exists',
    '¬':'\\neg','∧':'\\wedge','∨':'\\vee','·':'\\cdot','⋅':'\\cdot','∘':'\\circ',
    '…':'\\ldots','⋯':'\\cdots','⋮':'\\vdots','⋱':'\\ddots','′':"'",'″':"''",
    '°':'^{\\circ}','ℏ':'\\hbar','ℓ':'\\ell','∠':'\\angle','⊥':'\\perp',
    '∥':'\\parallel','⊗':'\\otimes','⊕':'\\oplus','√':'\\surd','−':'-',
    '∗':'*','⟨':'\\langle','⟩':'\\rangle','‖':'\\|','ℝ':'\\mathbb{R}',
    'ℕ':'\\mathbb{N}','ℤ':'\\mathbb{Z}','ℚ':'\\mathbb{Q}','ℂ':'\\mathbb{C}'};
  var DXU_NARY={'∑':'\\sum','∏':'\\prod','∐':'\\coprod','∫':'\\int','∬':'\\iint',
    '∭':'\\iiint','∮':'\\oint','⋃':'\\bigcup','⋂':'\\bigcap','⋁':'\\bigvee',
    '⋀':'\\bigwedge'};
  var DXU_ACC={'\u0302':'\\hat','\u0303':'\\tilde','\u0307':'\\dot','\u0308':'\\ddot',
    '\u20d7':'\\vec','\u0304':'\\bar','\u0305':'\\bar','\u0301':'\\acute',
    '\u0300':'\\grave','\u030c':'\\check','\u0306':'\\breve'};
  var DXU_FN={sin:1,cos:1,tan:1,cot:1,sec:1,csc:1,sinh:1,cosh:1,tanh:1,
    arcsin:1,arccos:1,arctan:1,log:1,ln:1,exp:1,lim:1,max:1,min:1,sup:1,
    inf:1,det:1,dim:1,ker:1,deg:1,gcd:1,arg:1,lg:1};
  /* The letters PowerPoint writes its maths in (and Word some): 𝑥 is an
     italic x, 𝐯 a bold v, ℒ a script L. One letter as {c, v}: the letter
     itself, and the command its hand is (an italic one is TeX's own). */
  var DXU_HANDS=[[0x1d400,52,'mathbf'],[0x1d434,52,''],[0x1d468,52,'boldsymbol'],
    [0x1d49c,52,'mathcal'],[0x1d4d0,52,'mathcal'],[0x1d504,52,'mathfrak'],
    [0x1d538,52,'mathbb'],[0x1d56c,52,'mathfrak'],[0x1d5a0,52,'mathsf'],
    [0x1d5d4,52,'mathsf'],[0x1d608,52,'mathsf'],[0x1d63c,52,'mathsf'],
    [0x1d670,52,'mathtt'],[0x1d6a8,58,'boldsymbol'],[0x1d6e2,58,''],
    [0x1d71c,58,'boldsymbol'],[0x1d756,58,'boldsymbol'],[0x1d790,58,'boldsymbol'],
    [0x1d7ce,10,'mathbf'],[0x1d7d8,10,'mathbb'],[0x1d7e2,10,'mathsf'],
    [0x1d7ec,10,'mathsf'],[0x1d7f6,10,'mathtt']];
  var DXU_HOLES={'ℂ':'mathbb','ℍ':'mathbb','ℕ':'mathbb','ℙ':'mathbb','ℚ':'mathbb',
    'ℝ':'mathbb','ℤ':'mathbb','ℬ':'mathcal','ℰ':'mathcal','ℱ':'mathcal',
    'ℋ':'mathcal','ℐ':'mathcal','ℒ':'mathcal','ℳ':'mathcal','ℛ':'mathcal',
    'ℯ':'mathcal','ℊ':'mathcal','ℴ':'mathcal','ℭ':'mathfrak','ℌ':'mathfrak',
    'ℑ':'mathfrak','ℜ':'mathfrak','ℨ':'mathfrak','ℎ':''};
  function dxuLetter(ch){
    var cp=ch.codePointAt(0);
    if(DXU_HOLES[ch]!==undefined) return {c:ch.normalize('NFKC'),v:DXU_HOLES[ch]};
    if(cp<0x1d400||cp>0x1d7ff) return {c:ch,v:null};
    for(var i=0;i<DXU_HANDS.length;i++){
      var h=DXU_HANDS[i];
      if(cp>=h[0]&&cp<h[0]+h[1]) return {c:ch.normalize('NFKC'),v:h[2]};
    }
    return {c:ch.normalize('NFKC'),v:''};
  }
  /* the spaces Office writes in a formula, as TeX's */
  var DXU_SPACE={'\u2003':'\\quad ','\u2002':'\\enspace ','\u2005':'\\;',
    '\u205f':'\\:','\u2004':'\\;','\u2009':'\\,','\u200a':'\\,','\u2006':'\\,',
    '\u00a0':'\\ '};
  /* `hand`: the hand every letter of these words is in ('mathbf', 'mathrm'),
     unless a letter says its own. `amp`: a & here lines rows up. */
  function dxuTexText(s,hand,amp){
    var o='',run='',rv='';
    function flush(){
      if(!run) return;
      o+=rv?'\\'+rv+'{'+run+'}':run;
      run='';
    }
    Array.from(String(s)).forEach(function(ch,k,all){
      var L=dxuLetter(ch),t=DXU_SYM[L.c]||DXU_SYM[ch],nx=all[k+1]||'';
      if(L.v!==null&&DXU_SYM[ch]&&!L.v) t=DXU_SYM[ch];
      var letter=/[A-Za-z0-9]/.test(L.c),v=L.v!==null?L.v:(hand&&letter?hand:'');
      if(letter||(L.v&&t)){
        if(v!==rv){flush();rv=v;}
        run+=t&&!letter?t+' ':L.c;
        return;
      }
      flush();rv='';
      if(/[\u200b\u2061-\u2064\ufeff]/.test(ch)) return;
      if(DXU_SPACE[ch]) o+=DXU_SPACE[ch];
      else if(t) o+=t+(/[a-zA-Z]$/.test(t)&&/[A-Za-z\ud835]/.test(nx)?' ':'');
      else if(ch==='&'&&amp) o+=' & ';
      else if('{}#%&_$'.indexOf(ch)>=0) o+='\\'+ch;
      else if(ch==='\\') o+='\\backslash ';
      else if(ch==='^') o+='\\hat{}';
      else if(ch==='~') o+='\\sim ';
      else o+=ch;
    });
    flush();
    return o;
  }
  function dxuChr(pr,name,def){
    var c=pr&&dxuKid(pr,DXU_M,name);
    if(!c) return def;
    var v=c.getAttributeNS(DXU_M,'val');
    if(v==null) v=c.getAttribute('m:val');
    return v==null?def:v;
  }
  function dxuDelim(ch,left){
    if(ch==='') return '.';
    var M={'(':'(',')':')','[':'[',']':']','{':'\\{','}':'\\}','|':'|',
      '‖':'\\|','⟨':'\\langle','⟩':'\\rangle','⌊':'\\lfloor','⌋':'\\rfloor',
      '⌈':'\\lceil','⌉':'\\rceil'};
    return M[ch]||(left?'(':')');
  }
  /* what is being read: the colour its words are in, and whether a & lines
     rows up (inside an equation array) */
  var dxuAt={col:'',amp:0};
  function dxuColOf(r){
    /* a run's own colour, Word's or PowerPoint's, as RRGGBB */
    var c=r.getElementsByTagNameNS(DXU_A,'srgbClr')[0];
    if(c) return String(c.getAttribute('val')||'').toUpperCase();
    c=r.getElementsByTagNameNS(DXU_WP2,'color')[0];
    var v=c?String(c.getAttributeNS(DXU_WP2,'val')||''):'';
    return /^[0-9a-f]{6}$/i.test(v)?v.toUpperCase():'';
  }
  var DXU_WP2='http://schemas.openxmlformats.org/wordprocessingml/2006/main';
  var DXU_OVER={'\u23de':'\\overbrace','\u23df':'\\underbrace'};
  function dxuMath(el){
    if(!el) return '';
    var ln=el.localName,K=function(n){return dxuKid(el,DXU_M,n);};
    function all(n){return dxuMath(n);}
    function kids(n){
      var o='';
      if(n) dxuKids(n).forEach(function(c){
        var x=dxuMath(c);
        /* a command's name and the letter after it stay two things */
        if(/\\[A-Za-z]+$/.test(o)&&/^[A-Za-z]/.test(x)) o+=' ';
        o+=x;
      });
      return o;
    }
    function g(s){return '{'+s+'}';}
    function yes(v){return v==='1'||v==='on'||v==='true';}
    /* what a script is on: one letter or one symbol needs no braces */
    function on(s){
      s=String(s).trim();
      return /^(?:[A-Za-z0-9]|\\[A-Za-z]+|\\math[a-z]+\{[A-Za-z0-9]\})$/.test(s)?s:g(s);
    }
    /* rows lined up, and their numbers (dxuNumber) */
    function rows(es){
      var was=dxuAt.amp;dxuAt.amp=1;
      var out=es.map(function(e){return dxuMath(e);});
      dxuAt.amp=was;
      return out;
    }
    switch(ln){
      case 'oMathPara':
        return dxuKids(el,'oMath').map(dxuMath).join(' \\\\ ');
      case 'oMath':case 'e':case 'num':case 'den':case 'sub':case 'sup':
      case 'deg':case 'lim':case 'fName':
        return kids(el);
      case 'box':return kids(K('e'));
      case 'phant':{
        var sh=dxuChr(K('phantPr'),'show','1');
        return sh==='0'||sh==='off'?'\\phantom'+g(all(K('e'))):kids(K('e'));
      }
      case 'borderBox':{
        var bp=K('borderBoxPr'),body=all(K('e'));
        var hid=['Top','Bot','Left','Right'].filter(function(s){
          return yes(dxuChr(bp,'hide'+s,'0'));}).length;
        if(yes(dxuChr(bp,'strikeBLTR','0'))) body='\\cancel'+g(body);
        if(yes(dxuChr(bp,'strikeTLBR','0'))) body='\\bcancel'+g(body);
        return hid>=4?body:'\\boxed'+g(body);
      }
      case 'r':{
        var t='';
        dxuKids(el).forEach(function(c){
          if(c.localName==='t') t+=c.textContent;});
        var rp=K('rPr'),col=dxuColOf(el),x;
        if(!t.replace(/[\u200b\u2061-\u2064]/g,'')) return '';
        var sty=rp?dxuChr(rp,'sty',''):'',scr=rp?dxuChr(rp,'scr',''):'';
        var hand={'double-struck':'mathbb',script:'mathcal',fraktur:'mathfrak',
          'sans-serif':'mathsf',monospace:'mathtt'}[scr]
          ||(sty==='b'?'mathbf':sty==='bi'?'boldsymbol':sty==='p'?'mathrm':'');
        if(rp&&dxuKid(rp,DXU_M,'nor'))
          x='\\text{'+t.replace(/[{}\\]/g,'').replace(/([%#&_$])/g,'\\$1')+'}';
        else if(/^[A-Za-z]{2,}$/.test(t)&&DXU_FN[t]) x='\\'+t+' ';
        else if(hand==='mathrm'&&/^[A-Za-z]{2,}$/.test(t)) x='\\operatorname{'+t+'}';
        else x=dxuTexText(t,hand==='mathrm'&&!/[A-Za-z]/.test(t)?'':hand,dxuAt.amp);
        if(col&&dxuAt.col&&col!==dxuAt.col&&x!=='&')
          x='\\textcolor{#'+col+'}{'+x+'}';
        return x;
      }
      case 'f':{
        var ty=dxuChr(K('fPr'),'type','bar');
        var n2=all(K('num')),d=all(K('den'));
        if(ty==='lin'||ty==='skw') return n2+'/'+d;
        if(ty==='noBar') return '\\genfrac{}{}{0pt}{}'+g(n2)+g(d);
        return '\\frac'+g(n2)+g(d);
      }
      case 'sSup':{
        var sb0=all(K('e')),sp0=all(K('sup'));
        /* f' is a prime, not a raised one */
        if(/^'+$/.test(sp0)) return (/^[A-Za-z]$/.test(sb0)?sb0:g(sb0))+sp0;
        return on(sb0)+'^'+g(sp0);
      }
      case 'sSub': return on(all(K('e')))+'_'+g(all(K('sub')));
      case 'sSubSup': return on(all(K('e')))+'_'+g(all(K('sub')))+'^'+g(all(K('sup')));
      case 'sPre': return '{}_'+g(all(K('sub')))+'^'+g(all(K('sup')))+g(all(K('e')));
      case 'rad':{
        var hide=dxuChr(K('radPr'),'degHide','0');
        var dg=all(K('deg'));
        return (yes(hide)||!dg)?'\\sqrt'+g(all(K('e')))
          :'\\sqrt['+dg+']'+g(all(K('e')));
      }
      case 'd':{
        var dp=K('dPr');
        var b=dxuChr(dp,'begChr','('),en=dxuChr(dp,'endChr',')'),sep=dxuChr(dp,'sepChr','|');
        var de=dxuKids(el,'e');
        /* a { over rows with nothing after them is a case split */
        var one=de.length===1?dxuKids(de[0]):[];
        if(b==='{'&&en===''&&one.length===1&&/^(m|eqArr)$/.test(one[0].localName)){
          var cs=one[0].localName==='m'
            ?dxuKids(one[0],'mr').map(function(r){
              return dxuKids(r,'e').map(dxuMath).join(' & ');})
            :rows(dxuKids(one[0],'e'));
          return '\\begin{cases}'+cs.join(' \\\\ ')+'\\end{cases}';
        }
        /* a binomial: a fraction with no bar in brackets */
        if(b==='('&&en===')'&&one.length===1&&one[0].localName==='f'
           &&dxuChr(dxuKid(one[0],DXU_M,'fPr'),'type','bar')==='noBar')
          return '\\binom'+g(all(dxuKid(one[0],DXU_M,'num')))
            +g(all(dxuKid(one[0],DXU_M,'den')));
        if(one.length===1&&one[0].localName==='m'){
          var mx={'(':['pmatrix',')'],'[':['bmatrix',']'],'|':['vmatrix','|'],
            '‖':['Vmatrix','‖']}[b];
          if(mx&&mx[1]===en) return dxuMatrix(one[0],mx[0]);
        }
        var es=de.map(dxuMath);
        return '\\left'+dxuDelim(b,true)+' '+es.join(' \\middle'+(sep==='|'?'|'
          :sep==='‖'?'\\|':dxuDelim(sep,false))+' ')+' \\right'+dxuDelim(en,false);
      }
      case 'nary':{
        var np=K('naryPr');
        var ch=dxuChr(np,'chr','∫');
        var op=DXU_NARY[ch]||dxuTexText(ch);
        var sb=all(K('sub')),sp2=all(K('sup'));
        var ll=dxuChr(np,'limLoc','');
        var s=op+(ll==='undOvr'&&/int/.test(op)?'\\limits':'');
        if(sb&&!yes(dxuChr(np,'subHide','0'))) s+='_'+g(sb);
        if(sp2&&!yes(dxuChr(np,'supHide','0'))) s+='^'+g(sp2);
        var ne=all(K('e'));
        return s+(ne?' '+ne:'');
      }
      case 'func':{
        var fn=kids(K('fName')).trim();
        var bare=fn.replace(/^\\/,'').replace(/\s+$/,'');
        var head=DXU_FN[bare]?'\\'+bare:(/^\\[a-z]+/.test(fn)?fn:'\\operatorname{'+fn+'}');
        return head+' '+g(all(K('e')));
      }
      case 'acc':{
        var ac=dxuChr(K('accPr'),'chr','\u0302'),ae=all(K('e'));
        var am=DXU_ACC[ac]||'\\hat';
        if(/^\\(hat|tilde)$/.test(am)&&ae.replace(/\\[a-z]+|[{}\s]/g,'').length>1)
          am='\\wide'+am.slice(1);
        return am+g(ae);
      }
      case 'bar':
        return (dxuChr(K('barPr'),'pos','bot')==='top'?'\\overline':'\\underline')
          +g(all(K('e')));
      case 'groupChr':{
        var gc=dxuChr(K('groupChrPr'),'chr','\u23df'),ge=all(K('e'));
        if(DXU_OVER[gc]) return DXU_OVER[gc]+g(ge);
        var top=dxuChr(K('groupChrPr'),'pos','bot')==='top';
        return (top?'\\overset':'\\underset')+g(dxuTexText(gc))+g(ge);
      }
      case 'limLow':{
        var base=all(K('e')),lo=all(K('lim'));
        if(/^\\(lim|max|min|sup|inf|det|gcd)$/.test(base.trim())) return base.trim()+'_'+g(lo);
        if(/^\\underbrace/.test(base)) return base+'_'+g(lo);
        if(/^\\operatorname\{/.test(base)) return base.replace('\\operatorname','\\operatorname*')+'_'+g(lo);
        return '\\underset'+g(lo)+g(base);
      }
      case 'limUpp':{
        var ub=all(K('e')),up=all(K('lim'));
        return /^\\overbrace/.test(ub)?ub+'^'+g(up):'\\overset'+g(up)+g(ub);
      }
      case 'eqArr':{
        var es2=rows(dxuKids(el,'e'));
        if(es2.length===1&&es2[0].indexOf(' & ')<0) return es2[0];
        return '\\begin{'+(es2.some(function(x){return x.indexOf(' & ')>=0;})
          ?'aligned':'gathered')+'}'+es2.join(' \\\\ ')+'\\end{'
          +(es2.some(function(x){return x.indexOf(' & ')>=0;})?'aligned':'gathered')+'}';
      }
      case 'm':return dxuMatrix(el,'matrix');
      default:
        /* a property, a control's look: nothing to say */
        if(/Pr$/.test(ln)) return '';
        return kids(el);
    }
  }
  function dxuMatrix(el,env){
    return '\\begin{'+env+'}'+dxuKids(el,'mr').map(function(r){
      return dxuKids(r,'e').map(dxuMath).join(' & ');}).join(' \\\\ ')
      +'\\end{'+env+'}';
  }
  /* A numbered equation, as Word and PowerPoint keep one typed after a #:
     an equation array told to spread out (maxDist), each numbered row its
     formula, a # and its number. {no: the number, rows: [{e, no}]}, or
     null. The numbers are taken out of the array (a copy): they are
     counted here. */
  function dxuNumber(el){
    var m=el.localName==='oMathPara'?dxuKid(el,DXU_M,'oMath'):el;
    var ks=m?dxuKids(m).filter(function(c){return !/Pr$/.test(c.localName);}):[];
    var arr=ks.length===1&&ks[0].localName==='eqArr'?ks[0]:null;
    if(!arr||!/^(1|on|true)$/.test(dxuChr(dxuKid(arr,DXU_M,'eqArrPr'),'maxDist','0')))
      return null;
    var any=false,rs=dxuKids(arr,'e').map(function(e){
      var c=e.cloneNode(true),cut=-1,no='',ch=[].slice.call(c.children);
      ch.forEach(function(x,i){
        if(cut>=0){no+=x.textContent;return;}
        if(x.localName!=='r') return;
        var t=x.textContent,h=t.indexOf('#');
        if(h<0) return;
        cut=i;no=t.slice(h+1);
        var tx=dxuKids(x,'t');
        if(t.slice(0,h)) tx.forEach(function(y,q){y.textContent=q?'':t.slice(0,h);});
        else cut=i-0.5;
      });
      ch.forEach(function(x,i){if(cut!==-1&&i>cut) c.removeChild(x);});
      if(cut!==-1) any=true;
      /* m:d's brackets are its own, not words: a number in one is the number */
      return {e:c,no:cut!==-1?(no.replace(/[()[\]\s]/g,'')||'?'):''};
    });
    return any?{rows:rs,no:rs[0].no}:null;
  }
  /* an equation's place in the words: inline between $, a display one
     between $$. `num`, when given, is told whether the equation is numbered
     (num.eqn); one of several numbered rows has a label on each. */
  function dxuEquation(el,num){
    var was=dxuAt,first=el.getElementsByTagNameNS(DXU_M,'r')[0];
    dxuAt={col:first?dxuColOf(first):'',amp:0};
    var tex='',disp=el.localName==='oMathPara',n=dxuNumber(el);
    try{
      if(n&&n.rows.length>1){
        dxuAt.amp=1;
        var names=(num&&num.lines)||[];
        tex='\\begin{align}'+n.rows.map(function(r){
          return dxuMath(r.e).trim()+(r.no?' \\label{'+(names.shift()||('eq:'
            +r.no.replace(/[^A-Za-z0-9.-]/g,'')))+'}':' \\nonumber');
        }).join(' \\\\ ')+'\\end{align}';
      } else if(n){
        tex=dxuMath(n.rows[0].e);
        if(num) num.eqn=1;
      } else tex=dxuMath(el);
    }finally{dxuAt=was;}
    tex=tex.replace(/\s+/g,' ').trim();
    if(!tex) return '';
    return disp||n?'$$'+tex+'$$':'$'+tex+'$';
  }
  /* a content control's contents; one of ours says an equation's label on
     its tag (omDocx) */
  function dxuLabelled(c,st){
    var tg=dxiKid(dxiKid(c,'sdtPr')||c,'tag'),tv=tg?String(dxiA(tg,'val')||''):'';
    if(tv.indexOf('junoview.label ')===0&&PARA_LBL.test(tv.slice(15)))
      st.lbl=tv.slice(15);
    if(tv.indexOf('junoview.lines ')===0)
      st.eqLines=tv.slice(15).split(' ').filter(function(n){return REF_NAME.test(n);});
    return dxiKid(c,'sdtContent');
  }
  /* ...from its XML, as a .pptx hands one over */
  function dxuFromXml(xml,num){
    var doc=null;
    try{doc=new DOMParser().parseFromString(String(xml),'application/xml');}
    catch(e){return '';}
    var r=doc&&doc.documentElement;
    if(!r||!/^oMath(Para)?$/.test(r.localName)||r.namespaceURI!==DXU_M) return '';
    return dxuEquation(r,num);
  }
  /* ---- after the words are laid out: each floating thing on its page ---- */
  function lbDxPlace(key){
    if(!lbDxPend||lbDxPend.of!==pres.name) return false;
    var mine=lbDxPend.items.filter(function(e){return e.key===key;});
    if(!mine.length) return false;
    var d2=lbLive(),c=d2&&d2._lb,tx=d2&&d2.querySelector('.lb-tx');
    if(!c||!tx) return false;
    var ps=paraEls(tx),top=tx.getBoundingClientRect().top,run=lbRunOf(key);
    var moved=false;
    mine.forEach(function(e){
      var p=ps[Math.min(e.pi,ps.length-1)];
      if(!p) return;
      var L=lbLines(p,top,c.k);
      /* Where its paragraph would be without it: as far under the one
         before, or the top of its page, as when neither was moved. A thing
         that keeps words clear pushes its own paragraph down, and would
         follow it down the page. */
      var under=null;   /* the foot of the line before it, on its page */
      if(e.v&&e.v.para&&!e.at){
        var bef=ps[ps.indexOf(p)-1],
          pg0=Math.floor(L.m/c.pitch)*c.pitch,
          up=bef?Math.max(pg0,lbLines(bef,top,c.k).b):pg0,by;
        if(up>pg0) under=up-pg0;
        if(e.lead==null) e.lead=L.t-up;
        by=up+e.lead-L.t;
        L={t:L.t+by,m:L.m+by};
      }
      /* one in a table's cell lies over it: the cell's own box */
      var td=e.at&&$$('span[data-td]',p)[e.at.cell],box=td&&
        td.getBoundingClientRect(),cy=0;
      if(box){
        cy=(box.top-top)/c.k;
        L={m:cy+Math.min(20,box.height/c.k/2)};
      }
      var pg=Math.max(0,Math.min(run.n-1,Math.floor(L.m/c.pitch)));
      /* the slide it sits on now, and the one its paragraph is on */
      var from=-1,ai=-1;
      for(var j=0;j<run.n&&from<0;j++){
        var an=pres.slides[run.at+j].annots||[];
        for(var q=0;q<an.length;q++) if(an[q]&&an[q].oid===e.oid){from=run.at+j;ai=q;break;}
      }
      if(from<0) return;
      var a=pres.slides[from].annots[ai];
      var was=JSON.stringify([from,a.y,a.y1,a.wrap,a.wside]);
      if(box){
        var mm=c.H/pageOf(pres.slides[from]).mm[1],pad=LB_TD_PAD*mm;
        a.x=Math.round((c.bx+(box.left-tx.getBoundingClientRect().left)/c.k
          +pad+e.at.x*mm)/c.W*1e5)/1e3;
        a.y=Math.round((c.by+cy-pg*c.pitch+(e.at.y<0?box.height/c.k-pad
          :pad)+e.at.y*mm)/c.H*1e5)/1e3;
      } else if(e.v&&e.v.para){
        /* from the paragraph's top on its page, in mm */
        var pgH=pageOf(pres.slides[from]).mm[1];
        var yIn=(c.by+(L.t-pg*c.pitch))/c.H*pgH;
        var y=yIn+(e.v.off||0);
        if(e.v.al==='bottom') y=yIn-(e.hmm||0);
        /* one with words only above and below it leaves the line before it
           where it is: the room it keeps clear starts under that line */
        else if(e.wrap==='tb'&&!(e.v.off<0)&&under!=null)
          y=Math.max(y,(c.by+under)/c.H*pgH+LB_GAP_MM+1);
        y=Math.max(0,Math.min(pgH-(e.hmm||0),y))+(e.dy||0);
        /* (as far from its place as it was read: a line's ends, a photo
           turned about its middle) */
        var yp=Math.round(y/pgH*100*1000)/1000,arr=a.k==='arrow';
        if(!e.off) e.off=(arr?[a.y1,a.y2].concat((a.mid||[]).map(function(q){
          return q[1];})):[a.y]).map(function(v){return v-e.y;});
        if(arr){
          a.y1=yp+e.off[0];a.y2=yp+e.off[1];
          (a.mid||[]).forEach(function(q,i){q[1]=yp+e.off[i+2];});
        } else a.y=yp+e.off[0];
      }
      /* its wrapping, now it is where it belongs */
      if(a.k!=='arrow'&&e.wrap){
        a.wrap=e.wrap;
        if(e.wside) a.wside=e.wside; else delete a.wside;
      }
      var to=run.at+pg;
      if(to!==from){
        pres.slides[from].annots.splice(ai,1);
        pres.slides[to].annots.push(a);
      }
      var now=JSON.stringify([to,a.y,a.y1,a.wrap,a.wside]);
      if(now!==was&&(to!==from||Math.abs((a.y||a.y1||0)-(JSON.parse(was)[1]
         ||JSON.parse(was)[2]||0))>0.15||now.split(',').slice(3).join()
         !==was.split(',').slice(3).join())) moved=true;
    });
    return moved;
  }
  /* the section's floating things are where they stay */
  function lbDxDone(key){
    if(lbDxPend) lbDxPend.items=lbDxPend.items.filter(function(e){
      return e.key!==key;});
  }
