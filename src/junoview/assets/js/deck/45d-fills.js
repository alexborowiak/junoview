/* 45d-fills.js holds picture and pattern fills, and blend modes.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- A fill that is a picture or a pattern ----
     One answer for what paints an area, `fp`:
       {k:'pic', src, w, h, c, t, s, x, y}  a picture: its bytes, its own
         size, its average colour; cropped to fit, x and y which part shows
         (-100 to 100, from one side to the other); or `t` tiled, s its size
         in percent of its own on a page 720 tall, x and y how far the tiles
         are moved, in percent of one
       {k:'pat', p, f, b}  one of PowerPoint's patterns by its name there,
         and its two colours
     on a shape or a text box (`a.fp`, while it has a fill), a table's cell
     (the cell's fill says 'fp:id', `a.fps` holds it) and a slide's page
     (`s.bgp`). In a .pptx a picture is a blipFill and a pattern a pattFill;
     both are read back. Background opacity is the fill's, as a colour's. */
  /* PowerPoint's own bitmaps, eight rows of eight, read off PowerPoint's
     drawing of each (a row a byte, 1 the foreground) */
  var FP_PATTERNS=[
    ['pct5','5%','0040000000040000'],['pct10','10%','0008008000080080'],
    ['pct20','20%','0011004400110044'],['pct25','25%','1144114411441144'],
    ['pct30','30%','11aa44aa11aa44aa'],['pct40','40%','2a55aa55a255aa55'],
    ['pct50','50%','aa55aa55aa55aa55'],['pct60','60%','55ee55bb55ee55bb'],
    ['pct70','70%','bbeebbeebbeebbee'],['pct75','75%','ffeeffbbffeeffbb'],
    ['pct80','80%','ffeffffeffeffffe'],['pct90','90%','ffffeffffffffeff'],
    ['ltHorz','Light horizontal','000000ff000000ff'],
    ['ltVert','Light vertical','4444444444444444'],
    ['narHorz','Narrow horizontal','ff00ff00ff00ff00'],
    ['narVert','Narrow vertical','5555555555555555'],
    ['dkHorz','Dark horizontal','ff0000ffff0000ff'],
    ['dkVert','Dark vertical','9999999999999999'],
    ['dashHorz','Dashed horizontal','1e000000e1000000'],
    ['dashVert','Dashed vertical','0404040440404040'],
    ['horz','Horizontal','00000000000000ff'],['vert','Vertical','0808080808080808'],
    ['ltDnDiag','Light downward diagonal','8844221188442211'],
    ['ltUpDiag','Light upward diagonal','2244881122448811'],
    ['dkDnDiag','Dark downward diagonal','cc663399cc663399'],
    ['dkUpDiag','Dark upward diagonal','993366cc993366cc'],
    ['wdDnDiag','Wide downward diagonal','0783c1e070381c0e'],
    ['wdUpDiag','Wide upward diagonal','e0c183070e1c3870'],
    ['dashDnDiag','Dashed downward diagonal','0000008844221100'],
    ['dashUpDiag','Dashed upward diagonal','0000002244881100'],
    ['dnDiag','Downward diagonal','1008040201804020'],
    ['upDiag','Upward diagonal','0810204080010204'],
    ['cross','Cross','08080808ff080808'],['diagCross','Diagonal cross','c0c021120c0c1221'],
    ['smGrid','Small grid','444444ff444444ff'],['lgGrid','Large grid','08080808080808ff'],
    ['dotGrid','Dotted grid','0001000100010055'],
    ['smCheck','Small check','9999666699996666'],
    ['lgCheck','Large check','1ee1e1e1e11e1e1e'],
    ['smConfetti','Small confetti','0420010880100240'],
    ['lgConfetti','Large confetti','0330b18d0cc0d81b'],
    ['horzBrick','Horizontal brick','010101ff101010ff'],
    ['diagBrick','Diagonal brick','0102040c1221c080'],
    ['solidDmnd','Solid diamond','83c7efc783010001'],
    ['openDmnd','Outlined diamond','8850205088050205'],
    ['dotDmnd','Dotted diamond','0400110040001100'],
    ['plaid','Plaid','0f0f0f0faa55aa55'],['sphere','Sphere','ee31f1f1ee131f1f'],
    ['weave','Weave','440a11a8442a11a2'],['divot','Divot','0008100800018001'],
    ['shingle','Shingle','1804020206099060'],['wave','Wave','000c9260000c9260'],
    ['trellis','Trellis','ff66ff99ff66ff99'],['zigZag','Zig zag','0384483003844830']];
  function fpPat(id){
    var L=FP_PATTERNS||[];
    for(var i=0;i<L.length;i++) if(L[i][0]===id) return L[i];
    return null;
  }
  /* the shape a fill is kept in, or null (called from normPres while this
     file is still being read: it uses nothing declared below) */
  function fpNorm(v){
    if(!v||typeof v!=='object'||Array.isArray(v)) return null;
    function n(x,lo,hi,d){
      x=Math.round(+x);return isFinite(x)?Math.max(lo,Math.min(hi,x)):d;}
    function col(x,d){
      return (typeof x==='string'&&/^(#[0-9a-f]{3,8}|@[\w-]{1,40}|rgba?\([\d\s.,%]+\))$/i
        .test(x.trim()))?x.trim():d;}
    if(v.k==='pat'){
      if(!/^[A-Za-z]{3,12}\d{0,2}$/.test(String(v.p||''))) return null;
      return {k:'pat',p:String(v.p),f:col(v.f,'#000000'),b:col(v.b,'#ffffff')};
    }
    if(v.k!=='pic'||typeof v.src!=='string'||!/^data:image\//.test(v.src)) return null;
    var o={k:'pic',src:v.src,w:n(v.w,1,30000,100),h:n(v.h,1,30000,100)};
    if(/^#[0-9a-f]{6}$/i.test(v.c||'')) o.c=v.c;
    if(typeof v.okey==='string'&&v.okey) o.okey=v.okey;
    if(v.t) o.t=1;
    if(o.t&&n(v.s,5,800,100)!==100) o.s=n(v.s,5,800,100);
    if(n(v.x,-100,100,0)) o.x=n(v.x,-100,100,0);
    if(n(v.y,-100,100,0)) o.y=n(v.y,-100,100,0);
    return o;
  }
  /* an object's as they are kept: what is none of them is not */
  function fpTidy(a){
    var p=fpNorm(a.fp),k;
    if(p) a.fp=p; else delete a.fp;
    if(!a.fps) return;
    if(typeof a.fps!=='object'||Array.isArray(a.fps)){delete a.fps;return;}
    for(k in a.fps){
      p=/^[\w-]{1,40}$/.test(k)?fpNorm(a.fps[k]):null;
      if(p) a.fps[k]=p; else delete a.fps[k];
    }
    if(!Object.keys(a.fps).length) delete a.fps;
  }
  /* the fill of an object, if it has one that is drawn */
  function fpOf(a){
    if(!a||!a.fp) return null;
    if(isShp(a)?!(a.fill&&gradDrawn(a)):(a.k!=='text'||a.bg===0)) return null;
    return a.fp;
  }
  /* a table cell's: its fill says which */
  function fpCell(a,own){
    return (typeof own==='string'&&own.indexOf('fp:')===0&&a&&a.fps
      &&a.fps[own.slice(3)])||null;
  }
  /* the one colour a fill is nearest to: its average, for words on it and
     for what has no picture fills */
  function fpFlat(fp){
    if(!fp) return '';
    if(fp.k==='pic') return fp.c||'#888888';
    var p=fpPat(fp.p),on=0;
    var f=parseColor(tokVal(fp.f)),b=parseColor(tokVal(fp.b));
    if(!p||!f||!b) return tokVal(fp.b)||'#888888';
    p[2].replace(/./g,function(ch){
      var v=parseInt(ch,16);while(v){on+=v&1;v>>=1;}});
    var t=on/64;
    return toHex({r:Math.round(b.r+(f.r-b.r)*t),g:Math.round(b.g+(f.g-b.g)*t),
      b:Math.round(b.b+(f.b-b.b)*t)});
  }
  /* a pattern as an SVG of one tile, its runs of one colour as bars (drawn
     edge to edge: no seams between them) */
  function fpTileSvg(fp,op){
    var p=fpPat(fp.p)||FP_PATTERNS[0],d='';
    for(var r=0;r<8;r++){
      var v=parseInt(p[2].slice(r*2,r*2+2),16),c=0;
      while(c<8){
        if(!(v>>(7-c)&1)){c++;continue;}
        var c0=c;
        while(c<8&&(v>>(7-c)&1)) c++;
        d+='M'+c0+' '+r+'h'+(c-c0)+'v1h-'+(c-c0)+'z';
      }
    }
    return '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8" '
      +'viewBox="0 0 8 8" shape-rendering="crispEdges"'
      +(op<1?' opacity="'+op+'"':'')+'><rect width="8" height="8" fill="'
      +esc(tokVal(fp.b)||'#ffffff')+'"/><path d="'+d+'" fill="'
      +esc(tokVal(fp.f)||'#000000')+'"/></svg>';
  }
  function fpUri(svg){
    return 'data:image/svg+xml,'+encodeURIComponent(svg)
      .replace(/'/g,'%27').replace(/\(/g,'%28').replace(/\)/g,'%29');}
  /* a box painted by CSS: k pixels to one of a page 720 tall */
  function fpCss(fp,k,op){
    if(op==null||!(op<1)) op=1;
    if(fp.k==='pat'){
      var t=Math.max(1,8*k).toFixed(3)+'px';
      return {i:'url("'+fpUri(fpTileSvg(fp,op))+'")',z:t+' '+t,p:'0 0',r:'repeat'};
    }
    var src=fp.src;
    if(op<1) src=fpUri('<svg xmlns="http://www.w3.org/2000/svg" width="'+fp.w
      +'" height="'+fp.h+'" viewBox="0 0 '+fp.w+' '+fp.h+'"><image width="'+fp.w
      +'" height="'+fp.h+'" opacity="'+op+'" preserveAspectRatio="none" href="'
      +esc(fp.src)+'"/></svg>');
    if(!fp.t) return {i:'url("'+src+'")',z:'cover',r:'no-repeat',
      p:(50+(fp.x||0)/2)+'% '+(50+(fp.y||0)/2)+'%'};
    var s=(fp.s||100)/100*k,w=Math.max(1,fp.w*s),h=Math.max(1,fp.h*s);
    return {i:'url("'+src+'")',z:w.toFixed(3)+'px '+h.toFixed(3)+'px',r:'repeat',
      p:((fp.x||0)/100*w).toFixed(2)+'px '+((fp.y||0)/100*h).toFixed(2)+'px'};
  }
  function fpPut(el,fp,k,op){
    /* a pattern too small to see is its one colour (a thumbnail's) */
    if(fp.k==='pat'&&8*k<3){
      el.style.background=op<1?colFade(fpFlat(fp),op):fpFlat(fp);return;}
    var c=fpCss(fp,k,op);
    el.style.backgroundImage=c.i;el.style.backgroundSize=c.z;
    el.style.backgroundPosition=c.p;el.style.backgroundRepeat=c.r;
    el.style.backgroundOrigin='border-box';
  }
  /* the size of an object's box, in pixels of a page 720 tall */
  function fpBox(a,s){
    var pg=pageOf(s||paintSlide),mm=(pg&&pg.mm)||[16,9];
    var h=a.h>0?a.h:a.fh>0?a.fh:10;
    return {w:(+a.w||10)/100*720*mm[0]/(mm[1]||1),h:h/100*720};
  }
  /* a drawn shape's: a paint server in its SVG, whose box is vw by vh of its
     own units. The address of it, for `fill`. */
  function fpSvg(svg,fp,a,vw,vh,small){
    if(small&&fp.k==='pat') return fpFlat(fp);
    var id='an-fp-'+(gradIdSeq++),B=fpBox(a),ux=vw/B.w,uy=vh/B.h;
    var defs=document.createElementNS(SVGNS,'defs'),
      p=document.createElementNS(SVGNS,'pattern');
    p.setAttribute('id',id);
    p.setAttribute('patternUnits','userSpaceOnUse');
    function put(n,o){Object.keys(o).forEach(function(k){
      n.setAttribute(k,typeof o[k]==='number'?String(Math.round(o[k]*1e4)/1e4):o[k]);});}
    var im=document.createElementNS(SVGNS,'image');
    if(fp.k==='pat'){
      put(p,{x:0,y:0,width:8*ux,height:8*uy});
      im=document.createElementNS(SVGNS,'g');
      put(im,{transform:'scale('+ux+' '+uy+')','shape-rendering':'crispEdges'});
      im.innerHTML=fpTileSvg(fp,1).replace(/^<svg[^>]*>|<\/svg>$/g,'');
    } else if(fp.t){
      var s=(fp.s||100)/100,tw=fp.w*s,th=fp.h*s;
      put(p,{x:(fp.x||0)/100*tw*ux,y:(fp.y||0)/100*th*uy,width:tw*ux,height:th*uy});
      put(im,{x:0,y:0,width:tw*ux,height:th*uy,preserveAspectRatio:'none',href:fp.src});
    } else {
      var k=Math.max(B.w/fp.w,B.h/fp.h),iw=fp.w*k,ih=fp.h*k;
      put(p,{x:0,y:0,width:vw,height:vh});
      put(im,{x:(B.w-iw)*(50+(fp.x||0)/2)/100*ux,y:(B.h-ih)*(50+(fp.y||0)/2)/100*uy,
        width:iw*ux,height:ih*uy,preserveAspectRatio:'none',href:fp.src});
    }
    p.appendChild(im);defs.appendChild(p);svg.appendChild(defs);
    return 'url(#'+id+')';
  }
  /* ---- a slide's page ------------------------------------------------------ */
  function fpPageOf(s){return (s&&s.bgp)||null;}
  /* its picture or pattern, under everything on it (paintFurniture, and the
     surfaces that have none) */
  function paperPaint(slideEl,s){
    if(!slideEl) return;
    $$('.slide-paper',slideEl).forEach(function(n){
      if(n.parentNode===slideEl) n.remove();});
    var fp=fpPageOf(s);
    if(!fp||(typeof isStarboard==='function'&&isStarboard())) return;
    var d=document.createElement('div');
    d.className='slide-paper';
    var h=slideEl.clientHeight||slideEl.getBoundingClientRect().height||720;
    fpPut(d,fp,h/720,1);
    slideEl.insertBefore(d,slideEl.firstChild);
  }
  /* ---- blend modes ----------------------------------------------------------
     An object mixed with what is under it, as CSS and Photoshop mix: `blend`.
     The page's own layer is a group of its own, where nothing would be under
     the first object, so a slide with a blend on it lets the layer go and
     keeps its furniture below (deck.css .has-blend). */
  var BLENDS=[['','Normal'],['multiply','Multiply'],['screen','Screen'],
    ['overlay','Overlay'],['darken','Darken'],['lighten','Lighten'],
    ['color-dodge','Colour dodge'],['color-burn','Colour burn'],
    ['hard-light','Hard light'],['soft-light','Soft light'],
    ['difference','Difference'],['exclusion','Exclusion'],['hue','Hue'],
    ['saturation','Saturation'],['color','Colour'],['luminosity','Luminosity']];
  function blendOf(a){
    var b=a&&a.blend;
    return (b&&BLENDS.some(function(p){return p[0]===b;}))?b:'';
  }
  function blendPaint(layer,s){
    if(!layer||!s) return;
    var any=false;
    (s.annots||[]).forEach(function(a,i){
      var b=blendOf(a);
      if(!b||a.hide) return;
      $$(':scope>.an-item[data-idx="'+i+'"],:scope>svg [data-idx="'+i+'"]',layer)
        .forEach(function(el){
          any=true;
          /* a selected one's handles keep their own colours, where the thing
             itself can be mixed without them */
          var on=el.classList.contains('sel')&&!a.rot&&a.op==null
            ?el.querySelector(':scope>.an-imgel,:scope>.an-imgwin,:scope>.an-shape-svg')
            :null;
          (on||el).style.mixBlendMode=b;
          /* no group of its own then, or it would mix with nothing */
          el.classList.toggle('an-mix',!!on);
        });
    });
    layer.classList.toggle('has-blend',any);
    var sl=layer.closest('.slide');
    if(!sl) return;
    sl.classList.toggle('has-blend',any);
    /* A board's own colour sits behind its frame, which is moved and
       zoomed and so a group of its own: the colour is drawn under the
       object, where the object is. */
    $$(':scope>.blend-ground',sl).forEach(function(n){n.remove();});
    if(!any||!isStarboard()) return;
    var f=sl.getBoundingClientRect();
    if(!f.width||!f.height) return;
    $$('[data-idx]',layer).forEach(function(el){
      var a=annotByIdx(s,+el.getAttribute('data-idx'));
      if(!blendOf(a)||a.hide||el.parentNode.closest('[data-idx]')) return;
      var r=el.getBoundingClientRect(),g=document.createElement('div');
      g.className='blend-ground';
      g.style.cssText='left:'+((r.left-f.left)/f.width*100)+'%;top:'
        +((r.top-f.top)/f.height*100)+'%;width:'+(r.width/f.width*100)
        +'%;height:'+(r.height/f.height*100)+'%;background:'+pageBgOf(s);
      sl.insertBefore(g,sl.firstChild);
    });
  }
  /* ---- A .pptx's -------------------------------------------------------------
     a fill as the writer takes one: a picture with what is cut off so it
     covers its box (mm wide and high by the slide's own page), or tiled at
     its size; a pattern by PowerPoint's name, or on a page of another size
     than a slide's, where PowerPoint's would be a speck, as a tiled picture */
  function fpPptx(fp,box,note,s){
    if(!fp) return null;
    var pg=pageOf(s),mm=(pg&&pg.mm)||[339,191],k=mm[1]/190.5;
    if(fp.k==='pat'){
      var f=tokVal(fp.f),b=tokVal(fp.b);
      if(Math.abs(k-1)<0.02||!note.orig||!note.orig['jvfp:'+fpTileKey(fp)])
        return {k:'pat',prst:fp.p,f:f,b:b};
      return {k:'pic',src:note.orig['jvfp:'+fpTileKey(fp)],tile:{s:k*100/8,tx:0,ty:0,w:64,h:64}};
    }
    var src=(note.orig&&note.orig['jvfp:'+fp.src])||fp.src;
    if(fp.t) return {k:'pic',src:src,tile:{s:(fp.s||100)*k,tx:(fp.x||0)/100,
      ty:(fp.y||0)/100,w:fp.w,h:fp.h}};
    var B=box||{w:720*mm[0]/mm[1],h:720},ia=fp.w/fp.h,ba=B.w/B.h,c=[0,0,0,0],cut;
    if(ia>ba){cut=1-ba/ia;c[0]=cut*(50+(fp.x||0)/2)/100;c[2]=cut-c[0];}
    else if(ia<ba){cut=1-ia/ba;c[1]=cut*(50+(fp.y||0)/2)/100;c[3]=cut-c[1];}
    return {k:'pic',src:src,crop:c.map(function(v){return Math.max(0,v);})};
  }
  function fpTileKey(fp){return 'tile:'+fp.p+'|'+tokVal(fp.f)+'|'+tokVal(fp.b);}
  /* a table's cells that have one, in the rows the export writes */
  function tableFps(a,off,note,s){
    var out=null,pg=pageOf(s),cols=tableCols(a),rows=tableRows(a),B=fpBox(a,s);
    (a.fills||[]).forEach(function(r,ri){(r||[]).forEach(function(v,ci){
      var fp=fpCell(a,v);
      if(!fp) return;
      out=out||{};
      out[(ri+off)+'|'+ci]=fpPptx(fp,{w:B.w*(cols[ci]||10)/100,
        h:B.h/Math.max(1,rows.length)},note,s);
    });});
    return out;
  }
  /* what a .pptx cannot take as it is: a tile is a PNG with no size of its
     own (a picture's dots an inch would change its tiles), a drawing or a
     WebP a PNG, and a pattern's tile on a poster */
  function fpOriginals(out,jobs){
    function one(fp,s){
      if(!fp) return;
      if(fp.k==='pat'){
        var pg=pageOf(s),k=pg&&pg.mm?pg.mm[1]/190.5:1,key='jvfp:'+fpTileKey(fp);
        if(Math.abs(k-1)<0.02||out[key]!==undefined) return;
        out[key]=null;
        jobs.push(spRaster(fpUri(fpTileSvg(fp,1)),8,8,8).then(function(u){
          out[key]=u;},function(){}));
        return;
      }
      var key2='jvfp:'+fp.src;
      if(out[key2]!==undefined||!(fp.t||!/^data:image\/(png|jpe?g)/.test(fp.src))) return;
      out[key2]=null;
      jobs.push(spRaster(fp.src,fp.w,fp.h,1).then(function(u){out[key2]=u;},function(){}));
    }
    (pres.slides||[]).forEach(function(s){
      if(!s) return;
      one(fpPageOf(s),s);
      (s.annots||[]).forEach(function(a){
        if(!a) return;
        (a.states&&a.k!=='chart'?chsAll(a):[a]).forEach(function(v){
          one(fpOf(v),s);});
        if(a.k==='table'&&a.fps) Object.keys(a.fps).forEach(function(k){one(a.fps[k],s);});
      });
    });
  }
  /* PowerPoint mixes nothing with what is under it: a blended object goes as
     a picture of its place with everything under it, as the slide draws it */
  function blendOriginals(out,jobs){
    var list=[];
    (pres.slides||[]).forEach(function(s,si){
      var on=[];
      ((s&&s.annots)||[]).forEach(function(a,i){if(blendOf(a)&&!a.hide&&!a.priv) on.push(i);});
      if(on.length) list.push([s,si,on]);
    });
    if(!list.length) return;
    jobs.push(spWithin(spCssText().then(function(css){
      return list.reduce(function(p,q){return p.then(function(){
        return blendPictures(q[0],q[1],q[2],css,out);});},Promise.resolve());
    }),30000,null));
  }
  function blendPictures(s,si,on,css,out){
    var root=null;
    return spBuild([{s:s,i:si,f:null}]).then(function(B){
      root=B.root;
      var pg=B.pages[0],L=pg&&pg.querySelector('.annot-layer');
      if(!L) return null;
      var items=$$('[data-idx]',L);
      return on.reduce(function(p,i){return p.then(function(){
        var el=L.querySelector('[data-idx="'+i+'"]');
        if(!el) return null;
        var r=el.getBoundingClientRect(),pr=pg.getBoundingClientRect(),
          lr=L.getBoundingClientRect();
        var x0=Math.max(r.left,pr.left),y0=Math.max(r.top,pr.top),
          x1=Math.min(r.right,pr.right),y1=Math.min(r.bottom,pr.bottom);
        if(x1-x0<1||y1-y0<1) return null;
        var later=items.filter(function(n){
          return +n.getAttribute('data-idx')>i&&!el.contains(n);});
        later.forEach(function(n){n.style.visibility='hidden';});
        return spDraw(pg,css,{k:3,crop:{x:x0-pr.left,y:y0-pr.top,w:x1-x0,h:y1-y0}})
          .then(function(d){
            out['jvblend:'+si+':'+i]={src:d.cv.toDataURL('image/png'),
              x:(x0-lr.left)/lr.width*100,y:(y0-lr.top)/lr.height*100,
              w:(x1-x0)/lr.width*100,h:(y1-y0)/lr.height*100};
          },function(){}).then(function(){
            later.forEach(function(n){n.style.visibility='';});});
      });},Promise.resolve());
    }).then(function(){spDrop(root);},function(){spDrop(root);});
  }
  /* ...in place of what the object would have been: items from `at` on */
  function blendPptx(a,s,items,at,note){
    if(!blendOf(a)||items.length<=at) return;
    var si=(pres.slides||[]).indexOf(s),i=(s.annots||[]).indexOf(a),
      b=note.orig&&note.orig['jvblend:'+si+':'+i];
    if(!b){note.blend=(note.blend|0)+1;return;}
    var first=items[at];
    items.splice(at,items.length-at,{t:'image',x:b.x,y:b.y,w:b.w,h:b.h,src:b.src,
      name:first.name||a.name||'Blended',alt:a.alt||first.alt||first.text||''});
  }
  /* ---- The doors ------------------------------------------------------------ */
  /* one picture for a fill, from this computer: its bytes made small enough
     to carry, its size, its average colour */
  function fpAskPicture(host,cb){
    var inp=document.createElement('input');
    inp.type='file';inp.accept='image/*';inp.style.display='none';
    inp.className='fp-file';
    inp.addEventListener('change',function(){
      var f=inp.files&&inp.files[0];
      inp.remove();
      if(f) readAsDataURL(f).then(function(src){fpFromSrc(src,cb);});
    });
    /* in the menu that asked: its press is not one outside the menu */
    host.appendChild(inp);
    inp.click();
  }
  function fpFromSrc(src,cb){
    var im=new Image();
    im.onload=function(){
      var w=im.naturalWidth||300,h=im.naturalHeight||200;
      var small=/^data:image\/svg/.test(src)?src:shrinkImage(im,src,IMG_VIEW_EDGE);
      var k=Math.min(1,IMG_VIEW_EDGE/Math.max(w,h));
      if(small!==src){w=Math.max(1,Math.round(w*k));h=Math.max(1,Math.round(h*k));}
      cb({k:'pic',src:small,w:w,h:h,c:fpMean(im)});
    };
    im.onerror=function(){toast('That picture could not be read',5000);};
    im.src=src;
  }
  /* one read from a .pptx: its colour, and bytes no larger than any picture
     that is put on a slide (a tile's size is of its own picture's) */
  function fpSettle(fp){
    if(!fp||fp.k!=='pic'||fp.c) return Promise.resolve();
    return spLoad(fp.src).then(function(im){
      var w=im.naturalWidth||fp.w,h=im.naturalHeight||fp.h;
      fp.c=fpMean(im);
      if(!/^data:image\/svg/.test(fp.src)&&Math.max(w,h)>IMG_VIEW_EDGE){
        var k=IMG_VIEW_EDGE/Math.max(w,h),sm=shrinkImage(im,fp.src,IMG_VIEW_EDGE);
        if(sm&&sm!==fp.src){
          fp.src=sm;w=Math.max(1,Math.round(w*k));h=Math.max(1,Math.round(h*k));
          if(fp.t) fp.s=Math.max(5,Math.min(800,Math.round((fp.s||100)/k)));
        }
      }
      fp.w=w;fp.h=h;
    }).catch(function(){});
  }
  function fpMean(im){
    try{
      var cv=document.createElement('canvas');cv.width=cv.height=16;
      var x=cv.getContext('2d',{willReadFrequently:true});
      x.drawImage(im,0,0,16,16);
      var d=x.getImageData(0,0,16,16).data,r=0,g=0,b=0,n=0;
      for(var i=0;i<d.length;i+=4){
        var al=d[i+3]/255;
        r+=d[i]*al+255*(1-al);g+=d[i+1]*al+255*(1-al);b+=d[i+2]*al+255*(1-al);n++;}
      return toHex({r:Math.round(r/n),g:Math.round(g/n),b:Math.round(b/n)});
    }catch(e){return '#888888';}
  }
  /* The block in a fill menu: Picture, Pattern, and the settings of the one
     it is. o: {get, put(fp, commit), say, again, pics: the pictures this
     selection could use}. Rebuilt by `again` when the kind changes. */
  function fpBlock(host,o){
    var fp=o.get(),bb=document.createElement('div');
    bb.className='bx-block fp-block';
    /* (in the Fill menu the tab says so) */
    if(!o.tab){
      var hd=document.createElement('div');hd.className='hd-lab sw-sec';
      hd.textContent='Picture or pattern';bb.appendChild(hd);
    }
    var row=document.createElement('div');row.className='bx-row fp-row';
    bb.appendChild(row);
    function btn(ic,words,on,title,fn){
      var b=document.createElement('button');
      b.type='button';b.className='dbtn etm fp-btn'+(on?' on':'');
      b.innerHTML=ic+' <span></span>';
      b.querySelector('span').textContent=words;
      b.title=title;
      b.setAttribute('aria-pressed',String(!!on));
      b.addEventListener('mousedown',function(e){
        if(activeTextEditable()) e.preventDefault();});
      b.addEventListener('click',function(e){e.stopPropagation();fn();});
      row.appendChild(b);
      return b;
    }
    btn(bic('image'),'Picture',fp&&fp.k==='pic',
      fp&&fp.k==='pic'?'Pick another picture from this computer'
        :'Fill with a picture, cropped or tiled',function(){
        fpAskPicture(bb,function(v){
          var was=o.get();
          if(was&&was.k==='pic'){
            if(was.t) v.t=1;
            if(was.s) v.s=was.s;
          }
          o.put(fpNorm(v),true);o.again();
        });});
    btn(bic('pattern'),'Pattern',fp&&fp.k==='pat','Fill with a pattern of two colours',
      function(){
        o.put(fpNorm({k:'pat',p:'wdUpDiag',f:o.ink||'@accent',b:o.ground||'@page'}),true);
        o.again();});
    if(fp) btn(bic('trash'),'Remove',false,'Remove the picture or pattern; the colour fill returns',function(){o.put(null,true);o.again();});
    host.appendChild(bb);
    if(fp&&fp.k==='pic') fpPicRows(bb,o);
    if(fp&&fp.k==='pat') fpPatRows(bb,o);
    return bb;
  }
  function fpPicRows(bb,o){
    var fp=o.get();
    var seg=document.createElement('div');seg.className='bx-row fp-row';
    [['','Crop to fit','The picture fills the area; the rest is cut off'],
     ['1','Tile','The picture repeated, at the size you give']].forEach(function(p){
      var b=document.createElement('button');
      b.type='button';b.className='dbtn etm fp-btn'+(!!fp.t===!!p[0]?' on':'');
      b.textContent=p[1];b.title=p[2];
      b.setAttribute('aria-pressed',String(!!fp.t===!!p[0]));
      b.addEventListener('click',function(e){
        e.stopPropagation();
        var v=deep(o.get());
        if(p[0]) v.t=1; else {delete v.t;delete v.s;}
        delete v.x;delete v.y;
        o.put(fpNorm(v),true);o.again();
      });
      seg.appendChild(b);
    });
    bb.appendChild(seg);
    function num(id,label,aria,min,max,key,def,unit,tip){
      fxRange(bb,{id:o.id+id,label:label,stack:true,aria:aria,min:min,max:max,step:1,
        unit:unit,words:'percent',tip:tip,
        get:function(){var v=o.get();return v&&v[key]!=null?v[key]:def;},
        put:function(n,commit){
          var v=o.get();
          if(!v) return;
          v=deep(v);v[key]=n;
          o.put(fpNorm(v),commit);}});
    }
    if(fp.t) num('-s','Size','Tile size',5,800,'s',100,'%',
      'How large each tile is: 100% is the picture’s own size');
    num('-x',fp.t?'Move across':'Across',fp.t?'Move the tiles across':'Which part shows, across',
      -100,100,'x',0,'%',fp.t?'How far the tiles are moved across, in tiles'
        :'Which part shows when the picture is wider than the area');
    num('-y',fp.t?'Move down':'Down',fp.t?'Move the tiles down':'Which part shows, down',
      -100,100,'y',0,'%',fp.t?'How far the tiles are moved down, in tiles'
        :'Which part shows when the picture is taller than the area');
  }
  function fpPatRows(bb,o){
    var fp=o.get(),g=document.createElement('div');g.className='fp-pats';
    g.setAttribute('role','group');g.setAttribute('aria-label','Patterns');
    FP_PATTERNS.forEach(function(p){
      var b=document.createElement('button');
      b.type='button';b.className='fp-pat'+(fp.p===p[0]?' on':'');
      b.title=p[1];b.setAttribute('aria-label',p[1]);
      b.setAttribute('aria-pressed',String(fp.p===p[0]));
      fpPut(b,{k:'pat',p:p[0],f:fp.f,b:fp.b},1,1);
      b.addEventListener('click',function(e){
        e.stopPropagation();
        var v=deep(o.get());v.p=p[0];
        o.put(fpNorm(v),true);
        $$('.fp-pat',g).forEach(function(x){
          var on=x===b;x.classList.toggle('on',on);
          x.setAttribute('aria-pressed',String(on));});
      });
      g.appendChild(b);
    });
    bb.appendChild(g);
    function colours(label,key){
      var r=document.createElement('div');r.className='bx-row fp-cols';
      var l=document.createElement('span');l.className='fmt-lab';l.textContent=label;
      r.appendChild(l);
      var t=tokens(),seen={};
      Object.keys(t.c).forEach(function(k){
        var ck=String(t.c[k]).toLowerCase();
        if(seen[ck]) return;
        seen[ck]=1;
        var b=document.createElement('button');
        b.type='button';b.className='fp-sw'+(fp[key]==='@'+k?' on':'');
        b.style.background=tokVal('@'+k);
        b.title=(TOKEN_LABELS[k]||k)+', a theme colour';
        b.setAttribute('aria-label',b.title);
        b.addEventListener('click',function(e){
          e.stopPropagation();set('@'+k);});
        r.appendChild(b);
      });
      var w=document.createElement('input');
      w.type='color';w.className='fp-well';
      w.value=toHex(parseColor(tokVal(fp[key]))||{r:0,g:0,b:0});
      w.title=label+': any other colour';
      w.setAttribute('aria-label',w.title);
      w.addEventListener('click',function(e){e.stopPropagation();});
      w.addEventListener('input',function(){put(w.value,false);});
      w.addEventListener('change',function(){put(w.value,true);});
      r.appendChild(w);
      bb.appendChild(r);
      function put(c,commit){
        var v=o.get();
        if(!v) return;
        v=deep(v);v[key]=c;
        o.put(fpNorm(v),commit);
      }
      function set(c){put(c,true);o.again();}
    }
    colours('Foreground','f');
    colours('Background','b');
  }
  /* the fill menu's, for a shape or a text box (boxStyleBlocks) */
  function fpFillBlock(menu,a){
    if(isShp(a)&&!gradDrawn(a)) return;
    fpBlock(menu,{id:'fmt-fp',tab:1,
      ground:isShp(a)?(a.fillc||'@page'):(a.bgc||'@page'),ink:'@accent',
      get:function(){
        var x=annotByIdx(pres.slides[cur],selAnnot);
        return x?fpOf(x):null;},
      put:function(fp,commit){
        fmtApply(function(x){
          if(isShp(x)){
            if(!gradDrawn(x)) return;
            if(fp){x.fill=1;x.fp=fp;delete x.grad;} else delete x.fp;
          } else if(x.k==='text'){
            if(fp){x.bg=1;x.fp=fp;} else {delete x.fp;if(!x.bgc) x.bg=0;}
          }
        },!commit);},
      again:function(){if(cpDoors.fill) cpDoors.fill.redraw();}});
  }
  /* the table's: the cells picked, else every cell (30's tblFill does the
     same with a colour) */
  function fpTableSet(a,fp,cells){
    if(!a||a.k!=='table') return;
    if(!fp){
      cells.forEach(function(q){
        if(fpCell(a,tableFillAt(a,q[0],q[1]))) tableFillSet(a,q[0],q[1],'');});
    } else {
      var id='p1',n=1;
      a.fps=a.fps||{};
      /* the cells' own one changed in place, when they are all that have it */
      var own=fpCell(a,tableFillAt(a,cells[0][0],cells[0][1]))
        ?tableFillAt(a,cells[0][0],cells[0][1]).slice(3):'';
      var users=own?(a.fills||[]).reduce(function(m,r){
        return m+r.filter(function(v){return v==='fp:'+own;}).length;},0):0;
      if(own&&users===cells.length&&cells.every(function(q){
        return tableFillAt(a,q[0],q[1])==='fp:'+own;})) id=own;
      else while(a.fps[id]) id='p'+(++n);
      a.fps[id]=fp;
      cells.forEach(function(q){tableFillSet(a,q[0],q[1],'fp:'+id);});
    }
    /* what no cell has any more is not kept */
    var used={};
    (a.fills||[]).forEach(function(r){r.forEach(function(v){
      if(String(v).indexOf('fp:')===0) used[v.slice(3)]=1;});});
    if(a.fps) Object.keys(a.fps).forEach(function(k){if(!used[k]) delete a.fps[k];});
    if(a.fps&&!Object.keys(a.fps).length) delete a.fps;
  }
  /* the page's (the Page colour menu) */
  /* (a logbook's pages come and go with its words) */
  function fpPageBlock(menu){
    if(isStarboard()||isLogbook()) return;
    fpBlock(menu,{id:'bg-fp',ink:'@line',
      ground:(pres.slides[cur]&&pres.slides[cur].bg)||'@page',
      get:function(){return fpPageOf(pres.slides[cur]);},
      put:function(fp,commit){fpPutPage(fp,!commit);},
      again:function(){
        var b=document.getElementById('bg-colour-btn');
        overlayHide(menu);
        if(b) setTimeout(function(){bgColourMenu(b);},0);}});
  }
  function fpPutPage(fp,quiet){
    var t=bgTargets();
    if(!t) return;
    t.idx.forEach(function(i){
      var s=pres.slides[i];
      if(!s) return;
      if(fp) s.bgp=deep(fp); else delete s.bgp;});
    if(quiet){
      var sl=stage.querySelector('.slide.sv-live')||stage.querySelector('.slide');
      paperPaint(sl,pres.slides[cur]);
      return;
    }
    bgDone();
  }
  /* ---- Blend, beside Opacity ------------------------------------------------ */
  function blendMenu(m){
    m.innerHTML='';
    var s=pres.slides[cur],a=s&&annotByIdx(s,selAnnot),now=blendOf(a);
    menuHead(m,'how the object mixes with what is under it');
    BLENDS.forEach(function(p){
      var b=document.createElement('button');
      b.type='button';b.className='dc-mi blend-mi'+(now===p[0]?' on':'');
      b.setAttribute('role','menuitemradio');
      b.setAttribute('aria-checked',String(now===p[0]));
      b.textContent=p[1];
      b.addEventListener('mouseenter',function(){
        pvShow(function(x){if(p[0]) x.blend=p[0]; else delete x.blend;});});
      b.addEventListener('click',function(e){
        e.stopPropagation();
        pvEnd(true);
        fmtApply(function(x){if(p[0]) x.blend=p[0]; else delete x.blend;});
        overlayHide(m);
      });
      m.appendChild(b);
    });
  }
  /* ...and in the Fill menu's Opacity, on its line: a text box's row has no
     room for a button more */
  function blendPick(head){
    var s=pres.slides[cur],a=s&&annotByIdx(s,selAnnot);
    if(!a) return;
    head.classList.add('has-blend');
    var l=document.createElement('label');l.className='bx-blend';
    l.appendChild(document.createTextNode('Blend'));
    var w=document.createElement('select');w.className='etm';
    w.title='How the object mixes with what is under it';
    w.setAttribute('aria-label','Blend: how the object mixes with what is under it');
    BLENDS.forEach(function(p){
      var o=document.createElement('option');
      o.value=p[0];o.textContent=p[1];w.appendChild(o);});
    w.value=blendOf(a);
    w.addEventListener('click',function(e){e.stopPropagation();});
    w.addEventListener('change',function(){
      var v=w.value;
      fmtApply(function(x){if(v) x.blend=v; else delete x.blend;});});
    l.appendChild(w);head.appendChild(l);
  }
  function fillsBoot(){
    var b=$('#fmt-blend'),m=$('#fmt-blend-menu');
    if(b&&m){
      b.addEventListener('click',function(e){
        e.stopPropagation();
        if(!m.hidden){overlayHide(m);return;}
        blendMenu(m);overlayShow(b,m);floatMenu(b,m);
        b.setAttribute('aria-expanded','true');
      });
      m.addEventListener('mouseleave',function(){pvEnd(false);});
      new MutationObserver(function(){
        if(m.hidden){pvEnd(false);b.setAttribute('aria-expanded','false');}})
        .observe(m,{attributes:true,attributeFilter:['hidden']});
    }
  }
