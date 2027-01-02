/* 60c-slide-svg.js: a slide as an SVG of shapes and words.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- The SVG is shapes and words ----
     A page's HTML in a foreignObject is an SVG only a browser draws. This
     reads the page the browser has laid out (60b built it off screen) and
     writes what is on it as SVG: each box as a rect or a path with its
     fill, border, shadow and corners; each line of words as <text> where
     the browser put it; pictures as <image>; a chart, a line, a shape or a
     Plotly figure as the SVG it already is, with its styles written out;
     and an equation's glyphs as outlines read from MathJax's own fonts, so
     no program needs them.

     Where things are: every transform on the page is written down and then
     taken off, so what the browser measures is the layout before any
     turning, and each turned thing is drawn upright in a <g transform>.
     CSS `zoom` (a notebook frame's) stays on: a rectangle is measured
     through it, and a length from a style is multiplied by it (Z).
     What is over what is CSS's own painting order: stacking contexts and
     their negative, zero and positive layers (vgCollect).
     What no shape can say (a mask, a conic gradient, a tick box) is put in
     as a picture of that one thing, drawn as the PNG is (vgRaster).

     Nothing here changes the page for anyone: the page is picBuild's, and
     is dropped when the file is written. */
  function spSvg(page,css,o,note){
    var X={page:page,css:css,o:o||{},note:note||{},defs:[],n:0,ras:[],
      tr:new Map(),zm:new Map(),lay:new Map(),sp:new Map(),ids:{},kept:[]};
    var w=page.offsetWidth,h=page.offsetHeight;
    X.ox=X.oy=0;X.turn=X.rot=false;X.w=w;X.h=h;
    vgPrep(X);
    return vgMathFaces(X).then(function(){return vgSvgPics(X);})
      .then(function(){
        var at=page.getBoundingClientRect();
        X.ox=at.left;X.oy=at.top;
        var body=vgItem(X,{el:page,clips:[]});
        return vgFillRasters(X,body);
      }).then(function(body){
        X.kept.forEach(function(n){n.remove();});
        var s=pres.slides[+page.getAttribute('data-jv-s')]||pres.slides[0];
        var pg=isStarboard()?null:pageOf(s),mm=pg&&pg.id!=='16x9'?pg.mm:null;
        var head='<?xml version="1.0" encoding="UTF-8"?>\n'
          +'<svg xmlns="http://www.w3.org/2000/svg" '
          +'xmlns:xlink="http://www.w3.org/1999/xlink" width="'
          +(mm?vgN(mm[0])+'mm':w)+'" height="'+(mm?vgN(mm[1])+'mm':h)
          +'" viewBox="0 0 '+w+' '+h+'">\n<title>'
          +vgEsc((pres.name||'')+(isStarboard()?'':', '+spWord()+' '
            +((+page.getAttribute('data-jv-s')||0)+1)))+'</title>\n';
        return new Blob([spXmlClean(head
          +(X.defs.length?'<defs>'+X.defs.join('')+'</defs>\n':'')
          +body+'\n</svg>\n')],{type:'image/svg+xml'});
      },function(e){X.kept.forEach(function(n){n.remove();});throw e;});
  }
  /* ---- small words ------------------------------------------------------ */
  function vgN(v){
    v=Math.round((+v||0)*1000)/1000;
    return String(v===0?0:v);
  }
  function vgEsc(t){
    return String(t).replace(/&/g,'&amp;').replace(/</g,'&lt;')
      .replace(/>/g,'&gt;').replace(/"/g,'&quot;');
  }
  function vgId(X,w){X.n++;return 'jv-'+w+X.n;}
  function vgPx(v){var n=parseFloat(v);return isFinite(n)?n:0;}
  /* a computed colour as {c:'#rrggbb', a}, null when nothing is drawn */
  var vgCtx=null,vgCols={};
  function vgCol(v){
    v=String(v||'').trim();
    if(!v||v==='none'||v==='transparent') return null;
    if(vgCols[v]!==undefined) return vgCols[v];
    var m=/^rgba?\(\s*([\d.]+)[\s,]+([\d.]+)[\s,]+([\d.]+)(?:[\s,/]+([\d.]+%?))?\s*\)$/.exec(v);
    var r,g,b,a=1;
    if(m){
      r=+m[1];g=+m[2];b=+m[3];
      if(m[4]) a=/%$/.test(m[4])?parseFloat(m[4])/100:+m[4];
    } else {
      /* color(srgb ...), oklch(): one pixel of it, asked of a canvas */
      if(!vgCtx){
        var cv=document.createElement('canvas');cv.width=cv.height=1;
        vgCtx=cv.getContext('2d',{willReadFrequently:true});
      }
      vgCtx.clearRect(0,0,1,1);vgCtx.fillStyle='#000';vgCtx.fillStyle=v;
      vgCtx.fillRect(0,0,1,1);
      var d=vgCtx.getImageData(0,0,1,1).data;
      r=d[0];g=d[1];b=d[2];a=d[3]/255;
    }
    var h='#'+[r,g,b].map(function(x){
      x=Math.max(0,Math.min(255,Math.round(x))).toString(16);
      return x.length<2?'0'+x:x;}).join('');
    vgCols[v]=a>0.002?{c:h,a:a}:null;
    return vgCols[v];
  }
  function vgFill(k,c){
    if(!c) return ' '+k+'="none"';
    return ' '+k+'="'+c.c+'"'+(c.a<0.999?' '+k+'-opacity="'+vgN(c.a)+'"':'');
  }
  function vgCS(el){return getComputedStyle(el);}
  function vgZoom(X,el){
    if(!el||el===X.page.parentNode||el.nodeType!==1) return 1;
    if(X.zm.has(el)) return X.zm.get(el);
    var z=(parseFloat(vgCS(el).zoom)||1)*vgZoom(X,el.parentElement);
    X.zm.set(el,z);
    return z;
  }
  /* a client rectangle in the page's own units */
  function vgR(X,q,el){
    var k=X.oldZoom&&el?vgZoom(X,el):1;
    return {x:q.left*k-X.ox,y:q.top*k-X.oy,w:q.width*k,h:q.height*k};
  }
  function vgRect(X,el){return vgR(X,el.getBoundingClientRect(),el);}
  /* a box's edges stand on whole pixels, where the browser paints them */
  function vgSnap(r){
    var x=Math.round(r.x),y=Math.round(r.y);
    return {x:x,y:y,w:Math.max(r.w>0?1:0,Math.round(r.x+r.w)-x),
      h:Math.max(r.h>0?1:0,Math.round(r.y+r.h)-y)};
  }
  /* ---- the page made ready to be read ----------------------------------- */
  function vgPrep(X){
    var root=X.page.parentNode;
    /* does a rectangle come back through `zoom`, or before it? */
    var pr=document.createElement('div');
    pr.style.cssText='position:absolute;left:0;top:0;zoom:2;width:10px;height:1px;';
    root.appendChild(pr);
    X.oldZoom=pr.getBoundingClientRect().width<15;
    pr.remove();
    var els=[X.page].concat($$('*',X.page)).filter(function(n){
      return !n.ownerSVGElement;});
    /* ::before and ::after as elements of their own: nothing else of a page
       can be measured */
    var todo=[];
    els.forEach(function(el){
      if(/^(IMG|BR|HR|INPUT|SELECT|TEXTAREA|CANVAS|VIDEO|svg)$/.test(el.tagName)) return;
      ['::before','::after'].forEach(function(p){
        var cs=getComputedStyle(el,p),c=cs.content;
        if(!c||c==='none'||c==='normal'||cs.display==='none') return;
        var words=vgContent(c,el);
        if(words===null) return;
        var st={},k;
        for(k=0;k<cs.length;k++)
          if(cs[k]!=='content') st[cs[k]]=cs.getPropertyValue(cs[k]);
        todo.push({el:el,p:p,t:words,st:st});
      });
    });
    todo.forEach(function(x){
      var sp=document.createElement('span');
      Object.keys(x.st).forEach(function(k){
        sp.style.setProperty(k,x.st[k]);});
      sp.textContent=x.t;
      sp.setAttribute('data-jv-ps','1');
      x.el.setAttribute(x.p==='::before'?'data-jv-nb':'data-jv-na','1');
      if(x.p==='::before') x.el.insertBefore(sp,x.el.firstChild);
      else x.el.appendChild(sp);
      els.push(sp);
    });
    /* every transform written down, then taken off */
    els.forEach(function(el){
      var cs=vgCS(el),m=vgMatrix(cs);
      if(!m) return;
      var og=cs.transformOrigin.split(' ');
      X.tr.set(el,{m:m,ox:vgPx(og[0]),oy:vgPx(og[1])});
    });
    X.tr.forEach(function(v,el){
      ['transform','rotate','scale','translate'].forEach(function(k){
        el.style.setProperty(k,'none','important');});
    });
  }
  /* the words of a `content`, null for what has none to say */
  function vgContent(c,el){
    var t='',ok=false;
    String(c).replace(/"((?:[^"\\]|\\.)*)"|attr\(([\w-]+)\)/g,function(m,q,at){
      ok=true;
      if(at) t+=el.getAttribute(at)||'';
      else t+=q.replace(/\\([0-9a-f]{1,6})\s?/gi,function(x,h){
        return String.fromCodePoint(parseInt(h,16));}).replace(/\\(.)/g,'$1');
      return m;
    });
    return ok?t:null;
  }
  /* a 2D matrix for the transform, rotate, scale and translate together */
  function vgMatrix(cs){
    var M=null;
    function mul(a,b){
      return [a[0]*b[0]+a[2]*b[1],a[1]*b[0]+a[3]*b[1],
        a[0]*b[2]+a[2]*b[3],a[1]*b[2]+a[3]*b[3],
        a[0]*b[4]+a[2]*b[5]+a[4],a[1]*b[4]+a[3]*b[5]+a[5]];
    }
    function add(m){M=M?mul(M,m):m;}
    if(cs.translate&&cs.translate!=='none'){
      var t=cs.translate.split(' ');add([1,0,0,1,vgPx(t[0]),vgPx(t[1])]);}
    if(cs.rotate&&cs.rotate!=='none'){
      var a=vgPx(cs.rotate.split(' ').pop())*Math.PI/180;
      add([Math.cos(a),Math.sin(a),-Math.sin(a),Math.cos(a),0,0]);}
    if(cs.scale&&cs.scale!=='none'){
      var s=cs.scale.split(' ').map(Number);
      add([s[0],0,0,s.length>1?s[1]:s[0],0,0]);}
    var m=/^matrix(3d)?\(([^)]+)\)$/.exec(cs.transform||'');
    if(m){
      var v=m[2].split(',').map(Number);
      add(m[1]?[v[0],v[1],v[4],v[5],v[12],v[13]]:v);
    }
    if(!M) return null;
    return (Math.abs(M[0]-1)+Math.abs(M[1])+Math.abs(M[2])
      +Math.abs(M[3]-1)+Math.abs(M[4])+Math.abs(M[5])<1e-6)?null:M;
  }
  /* ---- what is over what -------------------------------------------------- */
  function vgMakesSC(X,el,cs){
    if(X.tr.has(el)) return true;
    if(+cs.opacity<1) return true;
    if(cs.filter&&cs.filter!=='none') return true;
    if(cs.clipPath&&cs.clipPath!=='none') return true;
    if(cs.maskImage&&cs.maskImage!=='none') return true;
    if(cs.mixBlendMode&&cs.mixBlendMode!=='normal') return true;
    if(cs.isolation==='isolate') return true;
    if(/paint|layout|strict|content/.test(cs.contain||'')) return true;
    if(cs.position==='fixed'||cs.position==='sticky') return true;
    if(cs.zIndex!=='auto'){
      if(cs.position!=='static') return true;
      var p=el.parentElement&&vgCS(el.parentElement).display;
      if(/flex|grid/.test(p||'')) return true;
    }
    return false;
  }
  function vgClips(cs){
    return cs.overflowX!=='visible'||cs.overflowY!=='visible';}
  /* the layers of `root`'s stacking context, in tree order in each */
  function vgCollect(X,root){
    var L={neg:[],zero:[],pos:[]};
    (function walk(el,clips){
      [].slice.call(el.children).forEach(function(c){
        if(c.ownerSVGElement) return;
        var cs=vgCS(c);
        if(cs.display==='none'||vgUnseen(c,cs)) return;
        var sc=vgMakesSC(X,c,cs),pos=cs.position!=='static';
        var mine=clips;
        if(cs.position==='absolute'||cs.position==='fixed'){
          /* only what holds its containing block cuts it */
          var cb=vgHolder(X,c);
          mine=clips.filter(function(q){return q===cb||(cb&&q.contains(cb));});
        }
        if(sc||pos){
          var z=cs.zIndex==='auto'?0:(+cs.zIndex||0);
          var it={el:c,clips:mine,sc:sc,z:z};
          X.lay.set(c,it);
          (z<0?L.neg:z>0?L.pos:L.zero).push(it);
          if(sc) return;
        }
        if(c.tagName==='svg') return;
        walk(c,vgClips(cs)?mine.concat([c]):mine);
      });
    })(root,[]);
    ['neg','pos'].forEach(function(k){
      L[k]=L[k].map(function(x,i){return [x,i];}).sort(function(a,b){
        return a[0].z-b[0].z||a[1]-b[1];}).map(function(x){return x[0];});
    });
    return L;
  }
  /* what an absolute box is placed in (an SVG has no offsetParent) */
  function vgHolder(X,el){
    for(var p=el.parentElement;p&&p!==X.page;p=p.parentElement){
      var cs=vgCS(p);
      if(cs.position!=='static'||X.tr.has(p)
         ||(cs.filter&&cs.filter!=='none')) return p;
    }
    return X.page;
  }
  /* drawn for a screen reader alone */
  function vgUnseen(el,cs){
    if(el.tagName==='MJX-ASSISTIVE-MML') return true;
    var m=/^rect\(([^)]*)\)$/.exec(cs.clip||'');
    if(m&&cs.position!=='static'){
      var v=m[1].split(/[\s,]+/).map(vgPx);
      if((v[1]-v[3])<=1.5||(v[2]-v[0])<=1.5) return true;
    }
    return false;
  }
  /* one layer: its clips round it, then its own effects, then the thing */
  function vgItem(X,it){
    var el=it.el,cs=vgCS(el);
    var out=it.sc===false?vgWhole(X,el,cs,null)
      :vgWhole(X,el,cs,vgCollect(X,el));
    if(!out) return '';
    it.clips.forEach(function(c){
      if(!vgSpills(X,c)) return;
      var id=vgClipBox(X,c);
      out='<g clip-path="url(#'+id+')">'+out+'</g>';
    });
    return out;
  }
  /* A turned or scaled thing is painted from a whole pixel of the page it
     is in, so everything in it is measured from there too, and its words
     are not put on whole pixels a second time. */
  function vgWhole(X,el,cs,L){
    if(!X.tr.has(el)) return vgWhole2(X,el,cs,L);
    var ox=X.ox,oy=X.oy,tn=X.turn,rt=X.rot,r=vgRect(X,el),m=X.tr.get(el).m;
    var sy=X.sy||0,sk=X.sk||1;   /* where it is moved to, down the page */
    X.sy=sy+sk*m[5];X.sk=sk*m[3];
    X.ox-=Math.round(r.x)-r.x;X.oy-=Math.round(r.y)-r.y;
    X.turn=tn||Math.abs(m[0]-1)+Math.abs(m[1])+Math.abs(m[2])
      +Math.abs(m[3]-1)>1e-6;
    X.rot=rt||Math.abs(m[1])+Math.abs(m[2])>1e-6||Math.abs(m[0]-1)>0.1
      ||Math.abs(m[3]-1)>0.1;
    var out=vgWhole2(X,el,cs,L);
    X.ox=ox;X.oy=oy;X.turn=tn;X.rot=rt;X.sy=sy;X.sk=sk;
    return out;
  }
  /* `L`: the layers it paints itself, when it is a stacking context */
  function vgWhole2(X,el,cs,L){
    if(el.classList.contains('an-item')&&vgOffPage(X,el)) return '';
    var fx=vgEffects(X,el,cs);
    if(fx.raster) return fx.open+vgRaster(X,el,fx.whole)+fx.close;
    var box='',inner='';
    if(cs.visibility!=='hidden') box=vgBox(X,el,cs);
    if(vgLeaf(el)) inner=vgLeafDraw(X,el,cs);
    else {
      if(L) L.neg.forEach(function(x){inner+=vgItem(X,x);});
      inner+=vgFlow(X,el,cs);
      if(L){
        L.zero.forEach(function(x){inner+=vgItem(X,x);});
        L.pos.forEach(function(x){inner+=vgItem(X,x);});
      }
      if(inner&&el!==X.page&&vgClips(cs)&&vgSpills(X,el))
        inner='<g clip-path="url(#'+vgClipBox(X,el)+')">'+inner+'</g>';
    }
    var all=box+inner;
    if(!all) return '';
    if(el.classList.contains('an-item')&&!fx.open) return '<g>'+all+'</g>\n';
    return fx.open+all+fx.close;
  }
  /* an object nowhere near the page (a board's, outside its starting view) */
  function vgOffPage(X,el){
    var r=vgRect(X,el),p=60+(X.tr.has(el)?Math.max(r.w,r.h):0);
    if(!r.w&&!r.h) return false;
    return r.x>X.w+p||r.y>X.h+p||r.x+r.w<-p||r.y+r.h<-p;
  }
  /* does anything in `el` come past its edge? A clip nothing needs is left
     out of the file */
  function vgSpills(X,el){
    if(el===X.page) return false;
    if(X.sp.has(el)) return X.sp.get(el);
    var r=vgRect(X,el);
    var yes=vgRound(X,el,vgCS(el),r).any||$$('*',el).some(function(n){
      if(n.ownerSVGElement) return false;
      if(X.tr.has(n)) return true;
      var q=vgRect(X,n);
      return (q.w||q.h)&&(q.x<r.x-0.6||q.y<r.y-0.6||q.x+q.w>r.x+r.w+0.6
        ||q.y+q.h>r.y+r.h+0.6);
    });
    X.sp.set(el,yes);
    return yes;
  }
  function vgClipBox(X,el){
    var id=vgId(X,'c'),cs=vgCS(el),z=vgZoom(X,el),r=vgSnap(vgRect(X,el));
    var q=vgRound(X,el,cs,r),b=vgEdges(cs,z);
    /* the padding box, its corners the border's less the border -- and as
       far as anything goes on a side that is cut in the other way alone */
    var p={x:r.x+b.l,y:r.y+b.t,w:Math.max(0,r.w-b.l-b.r),h:Math.max(0,r.h-b.t-b.b)};
    if(cs.overflowX==='visible'){p.x-=4000;p.w+=8000;}
    if(cs.overflowY==='visible'){p.y-=4000;p.h+=8000;}
    X.defs.push('<clipPath id="'+id+'">'+vgShape(p,vgInner(q,b),'')+'</clipPath>');
    return id;
  }
  /* ---- opacity, turning, filters, outlines, blending ------------------- */
  function vgEffects(X,el,cs){
    var o={open:'',close:'',raster:false,whole:false},st='',at='';
    if(cs.maskImage&&cs.maskImage!=='none'){o.raster=true;o.whole=true;}
    if(cs.backgroundClip==='text'&&cs.backgroundImage!=='none') o.raster=true;
    var r=null;
    if(X.tr.has(el)){
      var t=X.tr.get(el),z=vgZoom(X,el);
      r=vgRect(X,el);
      var m=t.m,cx=r.x+t.ox*z,cy=r.y+t.oy*z;
      var e=cx-m[0]*cx-m[2]*cy+m[4]*z,f=cy-m[1]*cx-m[3]*cy+m[5]*z;
      o.open+='<g transform="matrix('+[m[0],m[1],m[2],m[3],e,f].map(function(v){
        return String(Math.round(v*1e6)/1e6);}).join(' ')+')">';
      o.close='</g>'+o.close;
    }
    var f=cs.filter&&cs.filter!=='none'?cs.filter:'';
    /* a picture's corrections are drawn into the picture (vgSvgPics) */
    if(f&&el.tagName==='IMG') f=vgFilterParts(f).shade;
    if(!o.whole&&f){
      var fid=vgFilter(X,el,f);
      if(fid) at+=' filter="url(#'+fid+')"';
      else{o.raster=true;o.whole=true;}
    }
    if(!o.whole){
      if(+cs.opacity<1) at+=' opacity="'+vgN(cs.opacity)+'"';
      if(cs.mixBlendMode&&cs.mixBlendMode!=='normal')
        st+='mix-blend-mode:'+cs.mixBlendMode+';';
    }
    if(at||st){
      o.open+='<g'+at+(st?' style="'+st+'"':'')+'>';o.close='</g>'+o.close;}
    if(cs.clipPath&&cs.clipPath!=='none'&&!o.whole){
      var cid=vgClipPath(X,el,cs);
      if(cid){o.open+='<g clip-path="url(#'+cid+')">';o.close='</g>'+o.close;}
      else{o.raster=true;o.whole=true;}
    }
    return o;
  }
  /* a picture's shadows, and its other corrections */
  function vgFilterParts(f){
    var o={shade:'',rest:''};
    String(f||'').replace(/([\w-]+)\((?:[^()]|\([^()]*\))*\)/g,function(m,n){
      if(n==='drop-shadow') o.shade+=(o.shade?' ':'')+m;
      else o.rest+=(o.rest?' ':'')+m;
      return m;
    });
    return o;
  }
  /* CSS's filter functions as one SVG filter; '' for one it has no word for */
  function vgFilter(X,el,f){
    var z=vgZoom(X,el),r=vgRect(X,el),parts=[],last='SourceGraphic',n=0,
      pad=20,ok=true;
    $$('*',el).forEach(function(q){
      if(q.ownerSVGElement) return;
      var b=vgRect(X,q);
      if(!b.w&&!b.h) return;
      var x2=Math.max(r.x+r.w,b.x+b.w),y2=Math.max(r.y+r.h,b.y+b.h);
      r.x=Math.min(r.x,b.x);r.y=Math.min(r.y,b.y);r.w=x2-r.x;r.h=y2-r.y;
    });
    function put(t){n++;var id='f'+n;
      parts.push(t.replace('/>',' result="'+id+'"/>').replace('IN',last));
      last=id;}
    function matrix(v){put('<feColorMatrix in="IN" type="matrix" values="'
      +v.map(vgN).join(' ')+'"/>');}
    function each(fn){
      parts.push('<feComponentTransfer in="'+last+'" result="f'+(++n)+'">'
        +['R','G','B'].map(function(c){return '<feFunc'+c+' '+fn+'/>';}).join('')
        +'</feComponentTransfer>');
      last='f'+n;
    }
    f.replace(/([\w-]+)\(((?:[^()]|\([^()]*\))*)\)/g,function(all,name,arg){
      var v=/%$/.test(arg)?parseFloat(arg)/100:parseFloat(arg);
      if(!isFinite(v)) v=1;
      var i=1-v;
      if(name==='grayscale'){
        v=Math.min(1,v);i=1-v;
        matrix([.2126+.7874*i,.7152-.7152*i,.0722-.0722*i,0,0,
          .2126-.2126*i,.7152+.2848*i,.0722-.0722*i,0,0,
          .2126-.2126*i,.7152-.7152*i,.0722+.9278*i,0,0,0,0,0,1,0]);
      } else if(name==='sepia'){
        v=Math.min(1,v);i=1-v;
        matrix([.393+.607*i,.769-.769*i,.189-.189*i,0,0,
          .349-.349*i,.686+.314*i,.168-.168*i,0,0,
          .272-.272*i,.534-.534*i,.131+.869*i,0,0,0,0,0,1,0]);
      } else if(name==='saturate'){
        matrix([.213+.787*v,.715-.715*v,.072-.072*v,0,0,
          .213-.213*v,.715+.285*v,.072-.072*v,0,0,
          .213-.213*v,.715-.715*v,.072+.928*v,0,0,0,0,0,1,0]);
      } else if(name==='hue-rotate'){
        put('<feColorMatrix in="IN" type="hueRotate" values="'
          +vgN(/rad$/.test(arg)?v*180/Math.PI:v)+'"/>');
      } else if(name==='brightness') each('type="linear" slope="'+vgN(v)+'"');
      else if(name==='contrast')
        each('type="linear" slope="'+vgN(v)+'" intercept="'+vgN(.5-.5*v)+'"');
      else if(name==='invert')
        each('type="table" tableValues="'+vgN(v)+' '+vgN(1-v)+'"');
      else if(name==='opacity')
        matrix([1,0,0,0,0,0,1,0,0,0,0,0,1,0,0,0,0,0,v,0]);
      else if(name==='blur'){
        put('<feGaussianBlur in="IN" stdDeviation="'+vgN(v*z)+'"/>');
        pad=Math.max(pad,v*z*3+4);
      } else if(name==='drop-shadow'){
        var ls=(arg.replace(/\([^)]*\)/g,'').match(/-?[\d.]+px/g)||[]).map(vgPx);
        var cm=/(?:rgba?|color|oklch|oklab|hsl)\([^)]*\)|#[0-9a-f]+/i.exec(arg);
        var c=vgCol(cm?cm[0]:'#000');
        if(!c) return all;
        var dx=(ls[0]||0)*z,dy=(ls[1]||0)*z,sd=(ls[2]||0)*z,src=last;
        parts.push('<feGaussianBlur in="'+src+'" stdDeviation="'+vgN(sd)
          +'" result="b'+n+'"/><feOffset in="b'+n+'" dx="'+vgN(dx)+'" dy="'
          +vgN(dy)+'" result="o'+n+'"/><feFlood flood-color="'+c.c
          +'" flood-opacity="'+vgN(c.a)+'" result="d'+n
          +'"/><feComposite in="d'+n+'" in2="o'+n+'" operator="in" result="s'+n
          +'"/><feMerge result="m'+n+'"><feMergeNode in="s'+n
          +'"/><feMergeNode in="'+src+'"/></feMerge>');
        last='m'+n;n++;
        pad=Math.max(pad,sd*3+Math.max(Math.abs(dx),Math.abs(dy))+4);
      } else ok=false;
      return all;
    });
    if(!ok||!parts.length) return '';
    var id=vgId(X,'f');
    X.defs.push('<filter id="'+id+'" filterUnits="userSpaceOnUse" x="'
      +vgN(r.x-pad)+'" y="'+vgN(r.y-pad)+'" width="'+vgN(r.w+2*pad)
      +'" height="'+vgN(r.h+2*pad)+'" color-interpolation-filters="sRGB">'
      +parts.join('')+'</filter>');
    return id;
  }
  /* a length or percentage of `of`, in page units */
  function vgLen(v,of,z){
    v=String(v).trim();
    if(/%$/.test(v)) return parseFloat(v)/100*of;
    var c=/^calc\((-?[\d.]+)% ([+-]) ([\d.]+)px\)$/.exec(v);
    if(c) return +c[1]/100*of+(c[2]==='-'?-1:1)*c[3]*z;
    return vgPx(v)*z;
  }
  function vgClipPath(X,el,cs){
    var v=cs.clipPath,r=vgRect(X,el),z=vgZoom(X,el),m,d='';
    if((m=/^inset\((.*)\)$/.exec(v))){
      var q=m[1].split(/\s+round\s+/),e=q[0].trim().split(/\s+/);
      var t=e[0],ri=e.length>1?e[1]:t,b=e.length>2?e[2]:t,l=e.length>3?e[3]:ri;
      var bx={x:r.x+vgLen(l,r.w,z),y:r.y+vgLen(t,r.h,z)};
      bx.w=Math.max(0,r.x+r.w-vgLen(ri,r.w,z)-bx.x);
      bx.h=Math.max(0,r.y+r.h-vgLen(b,r.h,z)-bx.y);
      var rad=q[1]?vgLen(q[1].split(/[\s/]+/)[0],r.w,z):0;
      var rady=q[1]?vgLen(q[1].split(/[\s/]+/)[0],r.h,z):0;
      d=vgShape(bx,vgFit([[rad,rady],[rad,rady],[rad,rady],[rad,rady]],bx),'');
    } else if((m=/^polygon\((.*)\)$/.exec(v))){
      var pts=m[1].replace(/^(nonzero|evenodd),\s*/,'').split(',').map(function(p){
        var xy=p.trim().match(/calc\([^)]*\)|\S+/g)||[];
        return vgN(r.x+vgLen(xy[0],r.w,z))+','+vgN(r.y+vgLen(xy[1],r.h,z));});
      d='<polygon points="'+pts.join(' ')+'"'
        +(/^evenodd/.test(m[1])?' clip-rule="evenodd"':'')+'/>';
    } else if((m=/^(ellipse|circle)\((.*)\)$/.exec(v))){
      var a=m[2].split(/\s*\bat\b\s*/),rr=a[0].trim().split(/\s+/);
      var c=(a[1]||'50% 50%').trim().split(/\s+/);
      var cx=r.x+vgLen(c[0],r.w,z),cy=r.y+vgLen(c[1]||'50%',r.h,z),rx,ry;
      if(m[1]==='circle'){
        rx=ry=rr[0]&&!/side/.test(rr[0])
          ?vgLen(rr[0],Math.sqrt(r.w*r.w+r.h*r.h)/Math.SQRT2,z)
          :Math.min(cx-r.x,r.x+r.w-cx,cy-r.y,r.y+r.h-cy);
      } else {
        rx=rr[0]&&!/side/.test(rr[0])?vgLen(rr[0],r.w,z):Math.min(cx-r.x,r.x+r.w-cx);
        ry=rr[1]&&!/side/.test(rr[1])?vgLen(rr[1],r.h,z):Math.min(cy-r.y,r.y+r.h-cy);
      }
      d='<ellipse cx="'+vgN(cx)+'" cy="'+vgN(cy)+'" rx="'+vgN(rx)+'" ry="'+vgN(ry)+'"/>';
    } else if((m=/^path\((?:(evenodd|nonzero),\s*)?["'](.*)["']\)$/.exec(v))){
      d='<path transform="translate('+vgN(r.x)+' '+vgN(r.y)+') scale('+vgN(z)+')" d="'
        +vgEsc(m[2])+'"'+(m[1]==='evenodd'?' clip-rule="evenodd"':'')+'/>';
    }
    if(!d) return '';
    var id=vgId(X,'c');
    X.defs.push('<clipPath id="'+id+'">'+d+'</clipPath>');
    return id;
  }
  /* ---- a box: shadow, ground, border ------------------------------------ */
  function vgEdges(cs,z){
    function w(k){
      var s=cs['border'+k+'Style'];
      return (s==='none'||s==='hidden')?0:vgPx(cs['border'+k+'Width'])*z;}
    return {t:w('Top'),r:w('Right'),b:w('Bottom'),l:w('Left')};
  }
  /* four corners [rx, ry], shrunk together when they would meet */
  function vgFit(c,r){
    var k=Math.min(1,r.w/Math.max(1e-6,c[0][0]+c[1][0]),
      r.w/Math.max(1e-6,c[3][0]+c[2][0]),r.h/Math.max(1e-6,c[0][1]+c[3][1]),
      r.h/Math.max(1e-6,c[1][1]+c[2][1]));
    var any=false;
    c=c.map(function(p){
      var q=[Math.max(0,p[0]*k),Math.max(0,p[1]*k)];
      if(!q[0]||!q[1]) q=[0,0];
      if(q[0]) any=true;
      return q;
    });
    c.any=any;
    return c;
  }
  function vgRound(X,el,cs,r){
    var z=vgZoom(X,el);
    return vgFit(['TopLeft','TopRight','BottomRight','BottomLeft'].map(function(k){
      var v=String(cs['border'+k+'Radius']||'0px').split(' ');
      return [vgLen(v[0],r.w,z),vgLen(v[1]||v[0],r.h,z)];
    }),r);
  }
  function vgInner(q,b){
    var c=[[q[0][0]-b.l,q[0][1]-b.t],[q[1][0]-b.r,q[1][1]-b.t],
      [q[2][0]-b.r,q[2][1]-b.b],[q[3][0]-b.l,q[3][1]-b.b]].map(function(p){
      return (p[0]>0&&p[1]>0)?p:[0,0];});
    c.any=c.some(function(p){return p[0]>0;});
    return c;
  }
  function vgGrow(q,d){
    var c=q.map(function(p){return p[0]?[Math.max(0,p[0]+d),Math.max(0,p[1]+d)]:[0,0];});
    c.any=c.some(function(p){return p[0]>0;});
    return c;
  }
  function vgRoundD(r,c){
    var x=r.x,y=r.y,X2=r.x+r.w,Y2=r.y+r.h,n=vgN;
    function arc(p,tx,ty){
      return p[0]?'A'+n(p[0])+' '+n(p[1])+' 0 0 1 '+n(tx)+' '+n(ty):'';}
    return 'M'+n(x+c[0][0])+' '+n(y)+'H'+n(X2-c[1][0])+arc(c[1],X2,y+c[1][1])
      +'V'+n(Y2-c[2][1])+arc(c[2],X2-c[2][0],Y2)+'H'+n(x+c[3][0])
      +arc(c[3],x,Y2-c[3][1])+'V'+n(y+c[0][1])+arc(c[0],x+c[0][0],y)+'Z';
  }
  /* a rectangle with corners, as the plainest element that draws it */
  function vgShape(r,c,attrs){
    if(!c||!c.any) return '<rect x="'+vgN(r.x)+'" y="'+vgN(r.y)+'" width="'
      +vgN(r.w)+'" height="'+vgN(r.h)+'"'+attrs+'/>';
    var same=c.every(function(p){
      return Math.abs(p[0]-c[0][0])<0.01&&Math.abs(p[1]-c[0][1])<0.01;});
    if(same) return '<rect x="'+vgN(r.x)+'" y="'+vgN(r.y)+'" width="'+vgN(r.w)
      +'" height="'+vgN(r.h)+'" rx="'+vgN(c[0][0])+'" ry="'+vgN(c[0][1])+'"'
      +attrs+'/>';
    return '<path d="'+vgRoundD(r,c)+'"'+attrs+'/>';
  }
  function vgBox(X,el,cs){
    if(X.o.clear&&(el===X.page||(el.classList.contains('slide')
       &&el.parentNode===X.page))){
      /* a transparent picture: the ground goes, a border drawn inside the
         slide stays */
      return el===X.page?'':vgShadows(X,el,cs,vgRect(X,el),true);
    }
    var inline=cs.display==='inline'&&el.tagName!=='svg'&&!vgLeaf(el);
    var rs=inline?[].slice.call(el.getClientRects()).map(function(q){
      return vgR(X,q,el);}):[vgRect(X,el)];
    if(inline&&el.classList.contains('hl-fx')) return vgHigh(X,el,cs,rs);
    var out='',last=rs.length-1;
    rs.forEach(function(r,i){
      if(r.w<=0&&r.h<=0) return;
      out+=vgBoxAt(X,el,cs,r,inline?{first:i===0,last:i===last}:null);
    });
    if(cs.display==='list-item') out+=vgMarker(X,el,cs);
    return out;
  }
  /* a highlight with a style (20d): each line's piece as it is drawn at
     that size. Its box has the room a repeated tile is given in it. */
  function vgHigh(X,el,cs,rs){
    var z=vgZoom(X,el),em=vgPx(cs.fontSize)*z,
      f=hlsOf(el.getAttribute('data-hs')),p=['Left','Top','Right','Bottom']
        .map(function(k){return vgPx(cs['padding'+k])*z;});
    if(!f||!f.c||!(em>0)) return '';
    return rs.map(function(r){
      var b={x:r.x+p[0],y:r.y+p[1],w:r.w-p[0]-p[2],h:r.h-p[1]-p[3]};
      return b.w>0&&b.h>0?hlsAt(f,b,em,el.__hlsCut):'';}).join('');
  }
  function vgBoxAt(X,el,cs,r,piece){
    r=vgSnap(r);
    var z=vgZoom(X,el),q=vgRound(X,el,cs,r),b=vgEdges(cs,z),out='';
    if(piece){if(!piece.first) b.l=0;if(!piece.last) b.r=0;}
    /* a table cell's borders are the table's where they are collapsed */
    var tb=/^table/.test(cs.display)&&cs.borderCollapse==='collapse';
    out+=vgShadows(X,el,cs,r,false);
    var clip=String(cs.backgroundClip||'border-box').split(',').map(function(t){
      return t.trim();});
    function boxFor(k){
      if(k==='border-box') return {r:r,q:q};
      var p={x:r.x+b.l,y:r.y+b.t,w:r.w-b.l-b.r,h:r.h-b.t-b.b};
      if(k==='padding-box') return {r:p,q:vgInner(q,b)};
      var pl=vgPx(cs.paddingLeft)*z,pt=vgPx(cs.paddingTop)*z;
      return {r:{x:p.x+pl,y:p.y+pt,w:p.w-pl-vgPx(cs.paddingRight)*z,
        h:p.h-pt-vgPx(cs.paddingBottom)*z},q:vgFit([[0,0],[0,0],[0,0],[0,0]],p)};
    }
    var bc=vgCol(cs.backgroundColor);
    if(bc){
      var g=boxFor(clip[clip.length-1]);
      if(g.r.w>0&&g.r.h>0) out+=vgShape(g.r,g.q,vgFill('fill',bc));
    }
    if(cs.backgroundImage&&cs.backgroundImage!=='none')
      out+=vgGrounds(X,el,cs,r,b,boxFor(clip[0]));
    out+=vgShadows(X,el,cs,r,true);
    if(tb&&cs.display==='table-cell') return out;
    if(tb&&cs.display==='table') return out;
    out+=vgBorder(X,el,cs,r,q,b);
    if(cs.outlineStyle!=='none'&&vgPx(cs.outlineWidth)>0&&!piece){
      var oc=vgCol(cs.outlineColor),ow=vgPx(cs.outlineWidth)*z,
        of=vgPx(cs.outlineOffset)*z+ow/2;
      if(oc&&cs.outlineStyle!=='auto')
        out+=vgShape({x:r.x-of,y:r.y-of,w:r.w+2*of,h:r.h+2*of},vgGrow(q,of),
          ' fill="none"'+vgFill('stroke',oc)+' stroke-width="'+vgN(ow)+'"');
    }
    return out;
  }
  /* box-shadow: the outer ones under the box, the inset ones over its ground */
  function vgShadows(X,el,cs,r,inset){
    var v=cs.boxShadow;
    if(!v||v==='none') return '';
    r=vgSnap(r);
    var z=vgZoom(X,el),q=vgRound(X,el,cs,r),out='';
    v.split(/,(?![^(]*\))/).reverse().forEach(function(s){
      if(/\binset\b/.test(s)!==inset) return;
      var cm=/(?:rgba?|color|oklch|oklab|hsl)\([^)]*\)|#[0-9a-f]+/i.exec(s);
      var c=vgCol(cm?cm[0]:'');
      if(!c) return;
      var n=(s.replace(cm[0],'').match(/-?[\d.]+px/g)||[]).map(function(t){
        return vgPx(t)*z;});
      var dx=n[0]||0,dy=n[1]||0,bl=n[2]||0,sp=n[3]||0;
      if(inset){
        var b=vgEdges(cs,z);
        var p={x:r.x+b.l,y:r.y+b.t,w:r.w-b.l-b.r,h:r.h-b.t-b.b},pq=vgInner(q,b);
        var h={x:p.x+dx+sp,y:p.y+dy+sp,w:Math.max(0,p.w-2*sp),h:Math.max(0,p.h-2*sp)};
        var far=bl*2+Math.abs(dx)+Math.abs(dy)+Math.abs(sp)+20;
        var big={x:p.x-far,y:p.y-far,w:p.w+2*far,h:p.h+2*far};
        var none=vgFit([[0,0],[0,0],[0,0],[0,0]],big);
        var id=vgId(X,'c');
        X.defs.push('<clipPath id="'+id+'">'+vgShape(p,pq,'')+'</clipPath>');
        var path='<path fill-rule="evenodd" d="'
          +vgRoundD(bl?big:p,bl?none:pq)+vgRoundD(h,vgGrow(pq,-sp))+'"'
          +vgFill('fill',c)+(bl?' filter="url(#'+vgBlur(X,big,bl/2)+')"':'')+'/>';
        out+=bl||dx||dy?'<g clip-path="url(#'+id+')">'+path+'</g>':path;
        return;
      }
      var o={x:r.x+dx-sp,y:r.y+dy-sp,w:r.w+2*sp,h:r.h+2*sp};
      if(o.w<=0||o.h<=0) return;
      var f=bl*1.5+2,hole=vgId(X,'c');
      var all={x:Math.min(o.x,r.x)-f,y:Math.min(o.y,r.y)-f};
      all.w=Math.max(o.x+o.w,r.x+r.w)+f-all.x;
      all.h=Math.max(o.y+o.h,r.y+r.h)+f-all.y;
      /* nothing of it shows under the box itself */
      X.defs.push('<clipPath id="'+hole+'"><path clip-rule="evenodd" d="'
        +vgRoundD(all,vgFit([[0,0],[0,0],[0,0],[0,0]],all))+vgRoundD(r,q)
        +'"/></clipPath>');
      out+='<g clip-path="url(#'+hole+')">'+vgShape(o,vgGrow(q,sp),
        vgFill('fill',c)+(bl?' filter="url(#'+vgBlur(X,o,bl/2)+')"':''))+'</g>';
    });
    return out;
  }
  function vgBlur(X,r,sd){
    var id=vgId(X,'f'),p=sd*3+4;
    X.defs.push('<filter id="'+id+'" filterUnits="userSpaceOnUse" x="'+vgN(r.x-p)
      +'" y="'+vgN(r.y-p)+'" width="'+vgN(r.w+2*p)+'" height="'+vgN(r.h+2*p)
      +'"><feGaussianBlur stdDeviation="'+vgN(sd)+'"/></filter>');
    return id;
  }
  /* ---- gradients and pictures behind a box ------------------------------ */
  function vgSplit(t){
    var out=[],d=0,s='';
    String(t).split('').forEach(function(ch){
      if(ch==='(') d++;
      if(ch===')') d--;
      if(ch===','&&!d){out.push(s.trim());s='';} else s+=ch;
    });
    if(s.trim()) out.push(s.trim());
    return out;
  }
  function vgGrounds(X,el,cs,r,b,clip){
    var ims=vgSplit(cs.backgroundImage),z=vgZoom(X,el),out='',bad=false;
    function nth(k,i){var v=vgSplit(cs[k]);return v[i%v.length]||'';}
    for(var i=ims.length-1;i>=0;i--){
      if(ims[i]==='none') continue;
      var orig=nth('backgroundOrigin',i),a=r;
      if(orig!=='border-box') a={x:r.x+b.l,y:r.y+b.t,w:r.w-b.l-b.r,h:r.h-b.t-b.b};
      if(orig==='content-box'){
        var pl=vgPx(cs.paddingLeft)*z,pt=vgPx(cs.paddingTop)*z;
        a={x:a.x+pl,y:a.y+pt,w:a.w-pl-vgPx(cs.paddingRight)*z,
          h:a.h-pt-vgPx(cs.paddingBottom)*z};
      }
      var sz=nth('backgroundSize',i),tw=a.w,th=a.h;
      var url=/^url\("?(data:[^")]+)"?\)$/.exec(ims[i]);
      var nat=url&&X.bgNat&&X.bgNat[url[1]];
      if(sz==='cover'||sz==='contain'||(url&&sz==='auto')){
        if(!nat){bad=true;continue;}
        var k=sz==='cover'?Math.max(a.w/nat[0],a.h/nat[1])
          :sz==='contain'?Math.min(a.w/nat[0],a.h/nat[1]):z;
        tw=nat[0]*k;th=nat[1]*k;
      } else if(sz!=='auto'&&sz!=='auto auto'){
        var ss=sz.split(' ');
        tw=ss[0]==='auto'?tw:vgLen(ss[0],a.w,z);
        th=(!ss[1]||ss[1]==='auto')?(nat&&ss[0]!=='auto'?tw*nat[1]/nat[0]:th)
          :vgLen(ss[1],a.h,z);
      }
      if(!(tw>0&&th>0)) continue;
      var px=vgPos(nth('backgroundPositionX',i),a.w-tw,z),
        py=vgPos(nth('backgroundPositionY',i),a.h-th,z);
      var rep=nth('backgroundRepeat',i);
      var tile={x:a.x+px,y:a.y+py,w:tw,h:th};
      var draw=url?'<image x="X" y="Y" width="'+vgN(tw)+'" height="'+vgN(th)
        +'" preserveAspectRatio="none" href="'+vgEsc(url[1])+'"/>'
        :vgGradient(X,ims[i],tile,z);
      if(draw===null){bad=true;continue;}
      /* a gradient that fills the box inside its border, as one is unless
         it is told otherwise: what would repeat is under the border */
      var fills=!url&&tw===a.w&&th===a.h&&!px&&!py;
      var once=rep==='no-repeat'||fills||(tile.x<=clip.r.x+0.5&&tile.y<=clip.r.y+0.5
        &&tile.x+tile.w>=clip.r.x+clip.r.w-0.5&&tile.y+tile.h>=clip.r.y+clip.r.h-0.5);
      if(once){
        var cid=vgId(X,'c');
        if(url){
          X.defs.push('<clipPath id="'+cid+'">'+vgShape(clip.r,clip.q,'')+'</clipPath>');
          out+='<g clip-path="url(#'+cid+')">'+draw.replace('"X"','"'+vgN(tile.x)+'"')
            .replace('"Y"','"'+vgN(tile.y)+'"')+'</g>';
        } else if(rep==='no-repeat'){
          X.defs.push('<clipPath id="'+cid+'">'+vgShape(clip.r,clip.q,'')+'</clipPath>');
          out+='<g clip-path="url(#'+cid+')">'+vgShape(tile,null,' fill="url(#'+draw+')"')+'</g>';
        } else out+=vgShape(clip.r,clip.q,' fill="url(#'+draw+')"');
        continue;
      }
      /* repeated: a pattern whose tile is the picture or the gradient */
      var pid=vgId(X,'p');
      var inner=url?draw.replace('"X"','"0"').replace('"Y"','"0"')
        :'<rect width="'+vgN(tw)+'" height="'+vgN(th)+'" fill="url(#'
          +vgGradient(X,ims[i],{x:0,y:0,w:tw,h:th},z)+')"/>';
      X.defs.push('<pattern id="'+pid+'" patternUnits="userSpaceOnUse" x="'
        +vgN(tile.x)+'" y="'+vgN(tile.y)+'" width="'+vgN(tw)+'" height="'
        +vgN(th)+'">'+inner+'</pattern>');
      out+=vgShape(clip.r,clip.q,' fill="url(#'+pid+')"');
    }
    /* one that has no SVG word: a picture of the box with nothing in it */
    return bad?vgRaster(X,el,false,true):out;
  }
  function vgPos(v,room,z){
    v=String(v).trim();
    if(/%$/.test(v)) return parseFloat(v)/100*room;
    var c=/^calc\((-?[\d.]+)% ([+-]) ([\d.]+)px\)$/.exec(v);
    if(c) return +c[1]/100*room+(c[2]==='-'?-1:1)*c[3]*z;
    return vgPx(v)*z;
  }
  /* a CSS gradient as an SVG one over `t`: its id, null when it has no
     SVG twin (conic, repeating) */
  function vgGradient(X,g,t,z){
    var m=/^(linear|radial)-gradient\((.*)\)$/.exec(g);
    if(!m) return null;
    var parts=vgSplit(m[2]),x1,y1,x2,y2,len,head=parts[0],cx,cy,rx,ry;
    var hasHead=!/^(?:rgba?|color|oklch|oklab|hsl|#|transparent)/i.test(head)
      ||/^(to |-?[\d.]+(deg|turn|rad))/.test(head);
    if(m[1]==='linear'){
      var ang=180;
      if(hasHead){
        var d=/^(-?[\d.]+)(deg|turn|rad)/.exec(head);
        if(d) ang=d[2]==='turn'?d[1]*360:d[2]==='rad'?d[1]*180/Math.PI:+d[1];
        else if(/^to /.test(head)){
          var up=/top/.test(head),dn=/bottom/.test(head),
            lf=/left/.test(head),rt=/right/.test(head);
          if((up||dn)&&(lf||rt)){
            var base=Math.atan2(t.h,t.w)*180/Math.PI;
            ang=up?(rt?base:360-base):(rt?180-base:180+base);
            ang=up?(rt?90-Math.atan2(t.w,t.h)*180/Math.PI:270+Math.atan2(t.w,t.h)*180/Math.PI)
              :(rt?90+Math.atan2(t.w,t.h)*180/Math.PI:270-Math.atan2(t.w,t.h)*180/Math.PI);
          } else ang=up?0:dn?180:lf?270:90;
        }
        parts=parts.slice(1);
      }
      var a=ang*Math.PI/180,sn=Math.sin(a),cn=Math.cos(a);
      len=Math.abs(t.w*sn)+Math.abs(t.h*cn);
      cx=t.x+t.w/2;cy=t.y+t.h/2;
      x1=cx-sn*len/2;y1=cy+cn*len/2;x2=cx+sn*len/2;y2=cy-cn*len/2;
    } else {
      var shape='ellipse',size='farthest-corner',pos='50% 50%';
      if(hasHead){
        var at=head.split(/\s*\bat\b\s*/);
        if(at[1]) pos=at[1];
        if(/circle/.test(at[0])) shape='circle';
        var rest=at[0].replace(/circle|ellipse/g,'').trim();
        if(rest) size=rest;
        if(!/circle|ellipse/.test(at[0])&&/^[\d.]+px$/.test(rest)) shape='circle';
        parts=parts.slice(1);
      }
      var pp=pos.split(' ');
      cx=t.x+vgPos(pp[0],t.w,z);cy=t.y+vgPos(pp[1]||'50%',t.h,z);
      var L=cx-t.x,R=t.x+t.w-cx,T=cy-t.y,B=t.y+t.h-cy;
      if(/^[\d.]/.test(size)){
        var sv=size.split(' ');
        rx=vgLen(sv[0],t.w,z);ry=sv[1]?vgLen(sv[1],t.h,z):rx;
      } else {
        var far=/farthest/.test(size),corner=/corner/.test(size);
        var ex=far?Math.max(L,R):Math.min(L,R),ey=far?Math.max(T,B):Math.min(T,B);
        if(shape==='circle'){
          rx=ry=corner?Math.sqrt(ex*ex+ey*ey):(far?Math.max(ex,ey):Math.min(ex,ey));
        } else if(corner){rx=ex*Math.SQRT2;ry=ey*Math.SQRT2;}
        else {rx=ex;ry=ey;}
      }
      len=rx;
    }
    var stops=[];
    parts.forEach(function(p){
      var cm=/^((?:rgba?|color|oklch|oklab|hsl)\([^)]*\)|#[0-9a-f]+|transparent)/i.exec(p);
      if(!cm){stops.push({hint:1});return;}
      var c=vgCol(cm[1]),ps=p.slice(cm[1].length).trim();
      var at=ps?ps.split(/\s+(?![^(]*\))/):[null];
      at.forEach(function(q){
        stops.push({c:c,a:c?c.a:0,o:q==null||q===''?null
          :/%$/.test(q)?parseFloat(q)/100:vgPx(q)*z/Math.max(1e-6,len)});
      });
    });
    if(stops.some(function(s){return s.hint;})) return null;
    if(!stops.length) return null;
    if(stops[0].o==null) stops[0].o=0;
    if(stops[stops.length-1].o==null) stops[stops.length-1].o=1;
    var i,j,k;
    for(i=1;i<stops.length;i++) if(stops[i].o!=null)
      stops[i].o=Math.max(stops[i].o,stops.slice(0,i).reduce(function(v,s){
        return s.o==null?v:Math.max(v,s.o);},-1e9));
    for(i=1;i<stops.length;i++) if(stops[i].o==null){
      for(j=i;stops[j].o==null;j++){}
      for(k=i;k<j;k++)
        stops[k].o=stops[i-1].o+(stops[j].o-stops[i-1].o)*(k-i+1)/(j-i+1);
    }
    /* nothing at all blends as the colour beside it (CSS mixes colours
       already weighed by their alpha; an SVG does not) */
    var marks='';
    stops.forEach(function(s,n){
      function mark(c,al){marks+='<stop offset="'+Math.round(s.o*1e5)/1e5+'" stop-color="'+c+'"'
        +(al<0.999?' stop-opacity="'+vgN(al)+'"':'')+'/>';}
      if(s.c) return mark(s.c.c,s.a);
      var b4=stops[n-1]&&stops[n-1].c,af=stops[n+1]&&stops[n+1].c;
      if(b4) mark(b4.c,0);
      if(af&&(!b4||af.c!==b4.c)) mark(af.c,0);
      if(!b4&&!af) mark('#000000',0);
      return undefined;
    });
    var id=vgId(X,'g');
    if(m[1]==='linear')
      X.defs.push('<linearGradient id="'+id+'" gradientUnits="userSpaceOnUse" x1="'
        +vgN(x1)+'" y1="'+vgN(y1)+'" x2="'+vgN(x2)+'" y2="'+vgN(y2)+'">'+marks
        +'</linearGradient>');
    else
      X.defs.push('<radialGradient id="'+id+'" gradientUnits="userSpaceOnUse" '
        +'cx="0" cy="0" r="1" gradientTransform="translate('+vgN(cx)+' '+vgN(cy)
        +') scale('+vgN(rx)+' '+vgN(ry)+')">'+marks+'</radialGradient>');
    return id;
  }
  /* ---- borders ------------------------------------------------------------ */
  function vgDash(style,w,len,words){
    if(style!=='dashed'&&style!=='dotted') return '';
    var dash=style==='dotted'?w:(w>=3?w*2:w*3),
      /* (under words the gaps are shorter than a border's) */
      gap=style==='dotted'?w:words?dash-w:dash;
    /* the gap that fits a whole number of dashes, as the browser picks it */
    var lo=Math.max(1,Math.floor((len+gap)/(dash+gap))),hi=lo+1;
    var gl=lo>1?(len-lo*dash)/(lo-1):gap,gh=(len-hi*dash)/(hi-1);
    gap=(gh<=0||Math.abs(gl-gap)<Math.abs(gh-gap))?gl:gh;
    if(style==='dotted'&&w>3)
      return ' stroke-linecap="round" stroke-dasharray="0 '+vgN(gap+w)
        +'" stroke-dashoffset="'+vgN(-w/2)+'"';
    return ' stroke-dasharray="'+vgN(dash)+' '+vgN(Math.max(0.01,gap))+'"';
  }
  function vgLine(x1,y1,x2,y2,w,c,style){
    var len=Math.abs(x2-x1)+Math.abs(y2-y1);
    if(style==='solid'||!/dash|dot/.test(style)){
      /* a filled bar, which no program puts half a pixel out */
      var h=y1===y2,bar=vgSnap({x:h?Math.min(x1,x2):x1-w/2,
        y:h?y1-w/2:Math.min(y1,y2),w:h?len:w,h:h?w:len});
      return vgShape(bar,null,vgFill('fill',c));
    }
    return '<line x1="'+vgN(x1)+'" y1="'+vgN(y1)+'" x2="'+vgN(x2)+'" y2="'+vgN(y2)
      +'" fill="none"'+vgFill('stroke',c)+' stroke-width="'+vgN(w)+'"'
      +vgDash(style,w,len)+'/>';
  }
  function vgBorder(X,el,cs,r,q,b){
    var S=['Top','Right','Bottom','Left'],k=['t','r','b','l'];
    var st=S.map(function(s){return cs['border'+s+'Style'];});
    var cl=S.map(function(s){return vgCol(cs['border'+s+'Color']);});
    var any=k.some(function(x,i){return b[x]>0&&cl[i];});
    if(!any) return '';
    var same=b.t>0&&b.r===b.t&&b.b===b.t&&b.l===b.t
      &&st.every(function(s){return s===st[0];})
      &&cl.every(function(c){return JSON.stringify(c)===JSON.stringify(cl[0]);});
    if(same&&(st[0]==='solid'||(q.any&&/dash|dot/.test(st[0])))){
      var h=b.t/2;
      return vgShape({x:r.x+h,y:r.y+h,w:Math.max(0,r.w-2*h),h:Math.max(0,r.h-2*h)},
        vgInner(q,{t:h,r:h,b:h,l:h}),' fill="none"'+vgFill('stroke',cl[0])
        +' stroke-width="'+vgN(b.t)+'"'
        +(st[0]==='solid'?'':vgDash(st[0],b.t,2*(r.w+r.h))));
    }
    if(same&&st[0]==='double'){
      var t3=b.t/3;
      return [t3/2,b.t-t3/2].map(function(i){
        return vgShape({x:r.x+i,y:r.y+i,w:r.w-2*i,h:r.h-2*i},
          vgInner(q,{t:i,r:i,b:i,l:i}),' fill="none"'+vgFill('stroke',cl[0])
          +' stroke-width="'+vgN(t3)+'"');}).join('');
    }
    var x=r.x,y=r.y,x2=r.x+r.w,y2=r.y+r.h,out='';
    var poly=[[[x,y],[x2,y],[x2-b.r,y+b.t],[x+b.l,y+b.t]],
      [[x2,y],[x2,y2],[x2-b.r,y2-b.b],[x2-b.r,y+b.t]],
      [[x2,y2],[x,y2],[x+b.l,y2-b.b],[x2-b.r,y2-b.b]],
      [[x,y2],[x,y],[x+b.l,y+b.t],[x+b.l,y2-b.b]]];
    var ring='<path fill-rule="evenodd" d="'+vgRoundD(r,q)+vgRoundD({x:x+b.l,
      y:y+b.t,w:Math.max(0,r.w-b.l-b.r),h:Math.max(0,r.h-b.t-b.b)},vgInner(q,b))+'"';
    k.forEach(function(s,i){
      var w=b[s],c=cl[i];
      if(!(w>0)||!c) return;
      if(/dash|dot/.test(st[i])){
        out+=i===0?vgLine(x,y+w/2,x2,y+w/2,w,c,st[i])
          :i===2?vgLine(x,y2-w/2,x2,y2-w/2,w,c,st[i])
          :i===1?vgLine(x2-w/2,y,x2-w/2,y2,w,c,st[i])
          :vgLine(x+w/2,y,x+w/2,y2,w,c,st[i]);
        return;
      }
      if(q.any){
        var id=vgId(X,'c');
        X.defs.push('<clipPath id="'+id+'"><polygon points="'+poly[i].map(function(p){
          return vgN(p[0])+','+vgN(p[1]);}).join(' ')+'"/></clipPath>');
        out+='<g clip-path="url(#'+id+')">'+ring+vgFill('fill',c)+'/></g>';
        return;
      }
      out+='<polygon points="'+poly[i].map(function(p){
        return vgN(p[0])+','+vgN(p[1]);}).join(' ')+'"'+vgFill('fill',c)+'/>';
    });
    return out;
  }
  /* a table whose borders are collapsed: each edge once, the widest of the
     two that meet on it */
  function vgCollapsed(X,tb){
    var edges={},z=vgZoom(X,tb);
    function put(x1,y1,x2,y2,w,style,c){
      if(!(w>0)||!c||style==='none'||style==='hidden') return;
      var k=[x1,y1,x2,y2].map(function(v){return Math.round(v);}).join(',');
      if(!edges[k]||edges[k].w<w-0.01) edges[k]={x1:x1,y1:y1,x2:x2,y2:y2,w:w,
        s:style,c:c};
    }
    function four(el){
      var cs=vgCS(el),r=vgRect(X,el),b=vgEdges(cs,z);
      put(r.x,r.y,r.x+r.w,r.y,b.t,cs.borderTopStyle,vgCol(cs.borderTopColor));
      put(r.x,r.y+r.h,r.x+r.w,r.y+r.h,b.b,cs.borderBottomStyle,vgCol(cs.borderBottomColor));
      put(r.x,r.y,r.x,r.y+r.h,b.l,cs.borderLeftStyle,vgCol(cs.borderLeftColor));
      put(r.x+r.w,r.y,r.x+r.w,r.y+r.h,b.r,cs.borderRightStyle,vgCol(cs.borderRightColor));
    }
    $$('td,th',tb).forEach(function(c){
      if(c.closest('table')===tb&&vgCS(c).display==='table-cell'
         &&vgCS(c).visibility!=='hidden') four(c);});
    $$('tr,thead,tbody,tfoot',tb).forEach(function(c){
      if(c.closest('table')===tb) four(c);});
    return Object.keys(edges).map(function(k){return edges[k];})
      .sort(function(a,b){return a.w-b.w;}).map(function(e){
        var h=e.w/2,flat=e.y1===e.y2;
        return vgLine(e.x1-(flat?h:0),e.y1-(flat?0:h),e.x2+(flat?h:0),
          e.y2+(flat?0:h),e.w,e.c,e.s);
      }).join('');
  }
  /* ---- what is in a box ---------------------------------------------------- */
  function vgLeaf(el){
    return /^(IMG|svg|INPUT|SELECT|TEXTAREA|PROGRESS|METER|CANVAS|VIDEO|AUDIO|IFRAME)$/
      .test(el.tagName);}
  function vgLeafDraw(X,el,cs){
    if(cs.visibility==='hidden'&&el.tagName!=='svg') return '';
    if(el.tagName==='IMG') return vgImg(X,el,cs);
    if(el.tagName==='svg') return vgInline(X,el,cs,null);
    return vgRaster(X,el,false);
  }
  function vgFlow(X,el,cs){
    var out='';
    [].slice.call(el.childNodes).forEach(function(n){
      if(n.nodeType===3){
        if(cs.visibility!=='hidden') out+=vgText(X,n,el,cs);
        return;
      }
      if(n.nodeType!==1||X.lay.has(n)) return;
      if(/^(STYLE|SCRIPT|TEMPLATE|LINK|NOSCRIPT)$/.test(n.tagName)) return;
      var c=vgCS(n);
      if(c.display==='none'||vgUnseen(n,c)) return;
      if(c.display==='contents'){out+=vgFlow(X,n,c);return;}
      out+=vgWhole(X,n,c,null);
    });
    if(cs.display==='table'&&cs.borderCollapse==='collapse')
      out+=vgCollapsed(X,el);
    return out;
  }
  /* a picture of one element: `whole` with its own effects in it, `self`
     without what is inside it. Filled in when the page has been read. */
  function vgRaster(X,el,whole,self){
    var r=vgRect(X,el);
    if(!(r.w>0&&r.h>0)) return '';
    /* (drawn by itself, all of it is shown: what is hidden on the slide, as
       the straight words of a bent box are, is told to stay so) */
    var all=[el].concat($$('*',el)),hid=all.filter(function(n){
      return vgCS(n).visibility==='hidden';});
    if(hid.length===all.length) return '';
    var x=Math.floor(r.x)-1,y=Math.floor(r.y)-1;
    var q={x:x,y:y,w:Math.ceil(r.x+r.w)+1-x,h:Math.ceil(r.y+r.h)+1-y};
    X.ras.push({el:el,r:q,whole:!!whole,self:!!self,hid:hid});
    return '\u0001'+(X.ras.length-1)+'\u0002';
  }
  function vgFillRasters(X,body){
    var i=0,made=[];
    function next(){
      if(i>=X.ras.length) return body.replace(/\u0001(\d+)\u0002/g,function(m,n){
        return made[+n]||'';});
      var q=X.ras[i],n=i;i++;
      var ups=[];
      for(var p=q.el.parentElement;p&&p!==X.page.parentNode;p=p.parentElement) ups.push(p);
      ups.forEach(function(u){u.setAttribute('data-jv-up','1');});
      if(!q.whole) q.el.setAttribute('data-jv-up','1');
      if(q.self) q.el.setAttribute('data-jv-self','1');
      q.hid.forEach(function(u){u.setAttribute('data-jv-hid','1');});
      /* what is turned inside it is turned again while it is drawn */
      var turned=[];
      X.tr.forEach(function(v,t){
        if(t===q.el||!q.el.contains(t)) return;
        turned.push(t);
        t.style.setProperty('transform','matrix('+v.m.join(',')+')','important');
      });
      return spDraw(X.page,X.css,{k:3,only:q.el,crop:q.r,clear:1}).then(function(d){
        made[n]='<image x="'+vgN(q.r.x)+'" y="'+vgN(q.r.y)+'" width="'+vgN(q.r.w)
          +'" height="'+vgN(q.r.h)+'" href="'+d.cv.toDataURL('image/png')+'"/>';
      }).then(function(){
        ups.concat([q.el]).forEach(function(u){
          u.removeAttribute('data-jv-up');u.removeAttribute('data-jv-self');});
        q.hid.forEach(function(u){u.removeAttribute('data-jv-hid');});
        turned.forEach(function(t){
          t.style.setProperty('transform','none','important');});
      }).then(next);
    }
    return Promise.resolve().then(next);
  }
  /* ---- pictures ------------------------------------------------------------ */
  /* where object-fit puts a picture `nw` by `nh` in its box */
  function vgFitRect(cs,r,nw,nh,z){
    var f=cs.objectFit,w=r.w,h=r.h,k;
    if(nw>0&&nh>0&&f!=='fill'){
      if(f==='contain') k=Math.min(r.w/nw,r.h/nh);
      else if(f==='cover') k=Math.max(r.w/nw,r.h/nh);
      else if(f==='scale-down') k=Math.min(z,r.w/nw,r.h/nh);
      else k=z;
      w=nw*k;h=nh*k;
    }
    var p=String(cs.objectPosition||'50% 50%').split(' ');
    return {x:r.x+vgPos(p[0],r.w-w,z),y:r.y+vgPos(p[1]||'50%',r.h-h,z),w:w,h:h};
  }
  function vgContentBox(X,el,cs){
    var r=vgRect(X,el),z=vgZoom(X,el),b=vgEdges(cs,z);
    var l=b.l+vgPx(cs.paddingLeft)*z,t=b.t+vgPx(cs.paddingTop)*z;
    return {x:r.x+l,y:r.y+t,
      w:Math.max(0,r.w-l-b.r-vgPx(cs.paddingRight)*z),
      h:Math.max(0,r.h-t-b.b-vgPx(cs.paddingBottom)*z)};
  }
  function vgImg(X,el,cs){
    var src=el.getAttribute('src')||'';
    if(!/^data:image\//i.test(src)) return '';
    var z=vgZoom(X,el),box=vgContentBox(X,el,cs);
    var f=vgFitRect(cs,box,el.naturalWidth,el.naturalHeight,z),out;
    if(!(f.w>0&&f.h>0)) return '';
    f=vgSnap(f);box=vgSnap(box);
    var own=X.svgs&&X.svgs.get(el);
    if(own) out=vgInline(X,own,vgCS(own),f);
    else out='<image x="'+vgN(f.x)+'" y="'+vgN(f.y)+'" width="'+vgN(f.w)+'" height="'
      +vgN(f.h)+'" preserveAspectRatio="none" href="'
      +vgEsc((X.baked&&X.baked.get(el))||src)+'"/>';
    var r=vgRect(X,el),q=vgRound(X,el,cs,r);
    var past=f.x<box.x-0.5||f.y<box.y-0.5||f.x+f.w>box.x+box.w+0.5
      ||f.y+f.h>box.y+box.h+0.5;
    if(past||q.any){
      var id=vgId(X,'c'),b=vgEdges(cs,z);
      X.defs.push('<clipPath id="'+id+'">'+vgShape(box,vgInner(q,b),'')+'</clipPath>');
      out='<g clip-path="url(#'+id+')">'+out+'</g>';
    }
    return out;
  }
  /* before the page is read: a picture's corrections drawn into it (a
     filter few programs have), a picture that is itself an SVG opened, and
     the size of a picture behind a box */
  function vgSvgPics(X){
    var jobs=[];
    X.baked=new Map();X.svgs=new Map();X.bgNat={};
    $$('img',X.page).forEach(function(im){
      var src=im.getAttribute('src')||'',f=vgFilterParts(vgCS(im).filter).rest;
      if(/^data:image\/svg/i.test(src)){
        if(!f){
          var sv=vgOpen(X,src);
          if(sv){X.svgs.set(im,sv);return;}
        }
        var r=im.getBoundingClientRect();
        jobs.push(vgBake(src,im.naturalWidth||r.width,im.naturalHeight||r.height,
          Math.max(2,r.width*3/(im.naturalWidth||r.width||1)),f).then(function(u){
          if(u) X.baked.set(im,u);}));
        return;
      }
      if(f) jobs.push(vgBake(src,im.naturalWidth,im.naturalHeight,1,f)
        .then(function(u){if(u) X.baked.set(im,u);}));
      else if(!/^data:image\/(png|jpe?g)/i.test(src))
        /* WebP and GIF are read by browsers alone */
        jobs.push(vgBake(src,im.naturalWidth,im.naturalHeight,1,'')
          .then(function(u){if(u) X.baked.set(im,u);}));
    });
    $$('*',X.page).forEach(function(el){
      if(el.ownerSVGElement) return;
      var b=vgCS(el).backgroundImage,re=/url\("?(data:[^")]+)"?\)/g,m;
      while((m=re.exec(b))) (function(u){
        jobs.push(spLoad(u).then(function(i){
          X.bgNat[u]=[i.naturalWidth||1,i.naturalHeight||1];},function(){}));
      })(m[1]);
    });
    return Promise.all(jobs);
  }
  function vgBake(src,w,h,k,f){
    return spLoad(src).then(function(im){
      w=Math.max(1,w);h=Math.max(1,h);
      k=Math.min(k,8192/Math.max(w,h));
      var cv=document.createElement('canvas');
      cv.width=Math.max(1,Math.round(w*k));cv.height=Math.max(1,Math.round(h*k));
      var c=cv.getContext('2d');
      if(f) c.filter=f;
      c.drawImage(im,0,0,cv.width,cv.height);
      return cv.toDataURL('image/png');
    }).catch(function(){return '';});
  }
  /* an SVG picture opened where its styles can be asked for: a shadow tree
     off the page, so nothing in it reaches the page, and nothing in it
     that could act is let in. Null when it is better as pixels. */
  function vgOpen(X,src){
    var t='';
    try{
      var m=/^data:image\/svg\+xml([^,]*),([\s\S]*)$/i.exec(src);
      t=/;base64/i.test(m[1])?new TextDecoder().decode(Uint8Array.from(atob(m[2]),
        function(c){return c.charCodeAt(0);})):decodeURIComponent(m[2]);
      var d=new DOMParser().parseFromString(t,'image/svg+xml');
      var sv=d.documentElement;
      if(sv.tagName!=='svg'||d.getElementsByTagName('parsererror').length) return null;
      if(sv.querySelector('script,foreignObject,iframe,animate,animateTransform,'
         +'animateMotion,set')) return null;
      var bad=false;
      [sv].concat([].slice.call(sv.querySelectorAll('*'))).forEach(function(n){
        if(n.localName==='style'&&/@import|url\(\s*["']?(?!#)/i.test(n.textContent)) bad=true;
        [].slice.call(n.attributes).forEach(function(a){
          if(/^on/i.test(a.name)) n.removeAttribute(a.name);
          else if(/^(xlink:)?href$/i.test(a.name)
             &&!/^(#|data:image\/(png|jpe?g|gif|webp);)/i.test(a.value)) bad=true;
          else if(/url\(\s*["']?(?!#|["']?#)/i.test(a.value)) bad=true;
        });
      });
      if(bad) return null;
      var host=document.createElement('div');
      /* a picture's SVG inherits nothing from the page */
      host.style.cssText='all:initial;display:block;position:fixed;'
        +'left:-99999px;top:0;width:1200px;height:900px;';
      document.body.appendChild(host);X.kept.push(host);
      var sh=host.attachShadow({mode:'open'});
      var live=document.importNode(sv,true);
      var pre='s'+(++X.n)+'-';
      [live].concat([].slice.call(live.querySelectorAll('*'))).forEach(function(n){
        if(n.id) n.id=pre+n.id;
        [].slice.call(n.attributes).forEach(function(a){
          if(/^(xlink:)?href$/i.test(a.name)&&a.value.charAt(0)==='#')
            n.setAttributeNS(a.namespaceURI,a.name,'#'+pre+a.value.slice(1));
          else if(/url\(/.test(a.value)&&a.name!=='id')
            n.setAttribute(a.name,a.value.replace(/url\(\s*["']?#([^"')]+)["']?\s*\)/g,
              'url(#'+pre+'$1)'));
        });
        if(n.localName==='style') n.textContent=n.textContent
          .replace(/url\(\s*["']?#([^"')]+)["']?\s*\)/g,'url(#'+pre+'$1)')
          .replace(/#(?=[A-Za-z_])(?![0-9a-f]{3,8}\b)/gi,'#'+pre);
      });
      sh.appendChild(live);
      return live;
    }catch(e){return null;}
  }
  /* ---- an SVG that is already on the page ------------------------------- */
  /* its styles written out on each element, since the page's style sheets
     do not go with the file */
  var VG_INH=['fill','fill-rule','fill-opacity','stroke','stroke-width',
    'stroke-opacity','stroke-dasharray','stroke-dashoffset','stroke-linecap',
    'stroke-linejoin','stroke-miterlimit','font-family','font-size',
    'font-weight','font-style','letter-spacing','word-spacing','text-anchor',
    'dominant-baseline','visibility','clip-rule','marker-start','marker-mid',
    'marker-end','paint-order','shape-rendering','text-rendering'];
  var VG_OWN={opacity:'1','stop-color':'rgb(0, 0, 0)','stop-opacity':'1',
    'clip-path':'none',mask:'none',filter:'none','mix-blend-mode':'normal',
    'flood-color':'rgb(0, 0, 0)','flood-opacity':'1','vector-effect':'none',
    'baseline-shift':'0px','text-decoration-line':'none'};
  var VG_SKIP=/^(class|style|xmlns(:.*)?|on.*|data-.*|aria-.*|role|tabindex|focusable|fill|fill-rule|fill-opacity|stroke|stroke-width|stroke-opacity|stroke-dasharray|stroke-dashoffset|stroke-linecap|stroke-linejoin|stroke-miterlimit|font-family|font-size|font-weight|font-style|font|letter-spacing|word-spacing|text-anchor|dominant-baseline|visibility|display|clip-rule|marker-start|marker-mid|marker-end|marker|paint-order|shape-rendering|text-rendering|opacity|stop-color|stop-opacity|clip-path|mask|filter|flood-color|flood-opacity|vector-effect|baseline-shift|text-decoration|color|unselectable|pointer-events|cursor|overflow|contentEditable|xml:space)$/i;
  function vgInline(X,el,cs,at){
    if(el.querySelector('foreignObject')) return vgRaster(X,el,false);
    var box=at||vgContentBox(X,el,cs),z=at?1:vgZoom(X,el);
    if(!(box.w>0||box.h>0)) return '';
    var vb=(el.getAttribute('viewBox')||'').trim().split(/[\s,]+/).map(Number);
    var sx=z,sy=z,tx=box.x,ty=box.y,has=vb.length===4&&vb[2]>0&&vb[3]>0;
    if(!has&&at){
      /* a picture with a size and no viewBox: its own size fills the box */
      var iw=vgPx(el.getAttribute('width'))||box.w,ih=vgPx(el.getAttribute('height'))||box.h;
      vb=[0,0,iw,ih];has=true;
    }
    if(has){
      var par=(el.getAttribute('preserveAspectRatio')||'xMidYMid meet').trim();
      sx=box.w/vb[2];sy=box.h/vb[3];
      if(!/^none/.test(par)&&!at){
        var k=/slice/.test(par)?Math.max(sx,sy):Math.min(sx,sy);
        var ax=/xMin/.test(par)?0:/xMax/.test(par)?1:.5;
        var ay=/YMin/.test(par)?0:/YMax/.test(par)?1:.5;
        tx+=(box.w-vb[2]*k)*ax;ty+=(box.h-vb[3]*k)*ay;sx=sy=k;
      }
      tx-=vb[0]*sx;ty-=vb[1]*sy;
    }
    /* its box on whole pixels, and what is in it with the box */
    var sn=vgSnap(box);
    if(box.w>0&&box.h>0){
      var kx=sn.w/box.w,ky=sn.h/box.h;
      tx=sn.x+(tx-box.x)*kx;ty=sn.y+(ty-box.y)*ky;sx*=kx;sy*=ky;
    }
    var root={};
    VG_INH.forEach(function(p){root[p]=VG_START[p];});
    var out='';
    var here=vgDiff(X,el,cs,root,true);
    var was=X.sc;
    X.sc={x:sx,y:sy};
    [].slice.call(el.childNodes).forEach(function(n){out+=vgNode(X,n,cs);});
    X.sc=was;
    if(!out.replace(/<defs\/>/g,'')) return '';
    out='<g transform="translate('+vgN(tx)+' '+vgN(ty)+')'
      +(Math.abs(sx-1)+Math.abs(sy-1)>1e-6?' scale('+(Math.round(sx*1e6)/1e6)
        +(Math.abs(sx-sy)>1e-6?' '+(Math.round(sy*1e6)/1e6):'')+')':'')+'"'
      +here+'>'+out+'</g>';
    /* cut at its edge only where something in it goes past */
    if(at||cs.overflowX!=='visible'){
      var far=at||$$('*',el).some(function(n){
        if(!n.getBBox||n.closest('defs,clipPath,mask,marker,symbol,pattern')) return false;
        var q=n.getBoundingClientRect();
        if(!q.width&&!q.height) return false;
        var b=vgR(X,q,el);
        return b.x<box.x-1||b.y<box.y-1||b.x+b.w>box.x+box.w+1||b.y+b.h>box.y+box.h+1;
      });
      if(far){
        var id=vgId(X,'c');
        X.defs.push('<clipPath id="'+id+'">'+vgShape(box,null,'')+'</clipPath>');
        out='<g clip-path="url(#'+id+')">'+out+'</g>';
      }
    }
    return out;
  }
  /* what an SVG with nothing said draws with */
  var VG_START={fill:'rgb(0, 0, 0)','fill-rule':'nonzero','fill-opacity':'1',
    stroke:'none','stroke-width':'1px','stroke-opacity':'1',
    'stroke-dasharray':'none','stroke-dashoffset':'0px',
    'stroke-linecap':'butt','stroke-linejoin':'miter','stroke-miterlimit':'4',
    'font-family':'','font-size':'','font-weight':'400','font-style':'normal',
    'letter-spacing':'normal','word-spacing':'0px','text-anchor':'start',
    'dominant-baseline':'auto',visibility:'visible','clip-rule':'nonzero',
    'marker-start':'none','marker-mid':'none','marker-end':'none',
    'paint-order':'normal','shape-rendering':'auto','text-rendering':'auto'};
  function vgDiff(X,el,cs,par,isRoot){
    var out='';
    function put(k,v){
      if(/^(fill|stroke|stop-color|flood-color)$/.test(k)){
        if(/^url\(/.test(v)){out+=' '+k+'="'+vgEsc(vgUrl(X,v))+'"';return;}
        var c=vgCol(v),ok=k==='stop-color'?'stop-opacity':k==='flood-color'
          ?'flood-opacity':k+'-opacity';
        out+=' '+k+'="'+(c?c.c:k==='stop-color'||k==='flood-color'?'#000000':'none')+'"';
        if(c&&c.a<0.999) out+=' '+ok+'="'+vgN(c.a*(+cs.getPropertyValue(ok)||1))+'"';
        else if(!c&&(k==='stop-color'||k==='flood-color')) out+=' '+ok+'="0"';
        return;
      }
      if(/-opacity$/.test(k)&&out.indexOf(' '+k+'=')>=0) return;
      if(k==='text-decoration-line'){out+=' text-decoration="'+v+'"';return;}
      if(k==='mix-blend-mode'){out+=' style="mix-blend-mode:'+v+'"';return;}
      if(k==='font-family'){out+=' font-family="'+vgEsc(vgFamily(cs))+'"';return;}
      if(/^url\(/.test(v)) v=vgUrl(X,v);
      out+=' '+k+'="'+vgEsc(String(v).replace(/(\d)px\b/g,'$1'))+'"';
    }
    VG_INH.forEach(function(p){
      var v=cs.getPropertyValue(p);
      if(v!==(par.getPropertyValue?par.getPropertyValue(p):par[p])) put(p,v);});
    if(!isRoot) Object.keys(VG_OWN).forEach(function(p){
      var v=cs.getPropertyValue(p);
      if(v&&v!==VG_OWN[p]) put(p,v);});
    return out;
  }
  /* a reference to a mark, a gradient, a clip: and what it names, when
     that stands in another SVG of the page */
  function vgUrl(X,v){
    var m=/url\(\s*["']?[^#"')]*#([^"')]+)["']?\s*\)/.exec(v);
    if(!m) return v;
    vgNeed(X,m[1]);
    return 'url(#'+m[1]+')';
  }
  function vgNeed(X,id){
    if(X.ids[id]) return;
    X.ids[id]=1;
    var t=null;
    try{t=X.page.querySelector('[id="'+id.replace(/"/g,'')+'"]');}catch(e){}
    /* one that is drawn where it stands (in an SVG on the page) is there */
    var own=t;
    while(own&&own.ownerSVGElement) own=own.ownerSVGElement;
    if(t&&own!==t){
      var q=own.getBoundingClientRect();
      if(q.width>0&&q.height>0) return;
    }
    if(!t) t=document.getElementById(id);
    if(t&&t.ownerSVGElement) X.defs.push(vgNode(X,t,vgCS(t.parentElement)));
  }
  function vgNode(X,n,par){
    if(n.nodeType===3) return n.parentNode&&/^(text|tspan|textPath|title|desc)$/
      .test(n.parentNode.localName)?vgEsc(n.nodeValue):'';
    if(n.nodeType!==1) return '';
    var tag=n.localName;
    if(/^(script|style|metadata|animate|animateTransform|animateMotion|set|foreignObject)$/
      .test(tag)) return '';
    var inDefs=!!n.closest('defs,symbol,clipPath,mask,marker,pattern,linearGradient,'
      +'radialGradient,filter');
    var cs=vgCS(n);
    if(!inDefs&&cs.display==='none') return '';
    var at='';
    [].slice.call(n.attributes).forEach(function(a){
      if(VG_SKIP.test(a.name)) return;
      var v=a.value,len=n[a.name]&&n[a.name].baseVal;
      /* a share of the SVG it is in, which is not one of its own there */
      if(!inDefs&&/%\s*$/.test(v)&&len&&len.value!=null) v=vgN(len.value);
      if(/^(xlink:)?href$/.test(a.name)){
        /* curved words say it both ways, and twice is no XML */
        if(/ (xlink:)?href="/.test(at)) return;
        if(v.charAt(0)==='#') vgNeed(X,v.slice(1));
        else if(!/^data:image\//i.test(v)) return;
        at+=(tag==='use'?' xlink:href':' href')+'="'+vgEsc(v)+'"';
        return;
      }
      if(/url\(/.test(v)) v=vgUrl(X,v);
      at+=' '+a.name+'="'+vgEsc(v)+'"';
    });
    if(!n.hasAttribute('transform')&&cs.transform&&cs.transform!=='none'
       &&/^matrix\(/.test(cs.transform)&&!inDefs){
      var og=cs.transformOrigin.split(' ').map(vgPx);
      at+=' transform="'+(og[0]||og[1]?'translate('+vgN(og[0])+' '+vgN(og[1])+') ':'')
        +cs.transform.replace(/,/g,'')
        +(og[0]||og[1]?' translate('+vgN(-og[0])+' '+vgN(-og[1])+')':'')+'"';
    }
    if(/^(text|tspan|textPath)$/.test(tag)&&/pre/.test(cs.whiteSpace))
      at+=' xml:space="preserve"';
    if(tag==='a') tag='g';
    var kids='',was=X.sc,own=null;
    /* a turned group, or an SVG in this SVG: its scale is not the page's */
    if(tag==='svg'||/ transform="/.test(at)) X.sc=null;
    [].slice.call(n.childNodes).forEach(function(c){kids+=vgNode(X,c,cs);});
    if(tag==='g'&&!kids){X.sc=was;return n.id?'<g'+at+'/>':'';}
    var df=vgDiff(X,n,cs,par,false);
    if(X.sc&&!inDefs&&cs.vectorEffect==='non-scaling-stroke')
      own=vgEvenStroke(X,n,tag,at,df,cs);
    X.sc=was;
    if(own) return own;
    return '<'+tag+at+df+(kids?'>'+kids+'</'+tag+'>':'/>');
  }
  /* A line that is not scaled with its shape (vector-effect) is a word many
     programs do not know: PowerPoint would draw a star's outline, and a
     pen stroke, as thick as its box was stretched. So the shape is written
     at the size it is drawn, with its line as it is. Returns null where
     that cannot be done, and the word stays. */
  function vgEvenStroke(X,n,tag,at,df,cs){
    var sx=X.sc.x,sy=X.sc.y;
    if(!(sx>0&&sy>0)) return null;
    function drop(t){return t.replace(/ vector-effect="[^"]*"/,'');}
    if(Math.abs(sx-sy)<1e-6*sx){
      if(Math.abs(sx-1)<1e-9) return '<'+tag+at+drop(df)+'/>';
      var w=' stroke-width="'+vgN(vgPx(cs.strokeWidth)/sx)+'"',ds=cs.strokeDasharray;
      df=drop(df).replace(/ stroke-width="[^"]*"/,'').replace(/ stroke-dasharray="[^"]*"/,'')
        .replace(/ stroke-dashoffset="[^"]*"/,'');
      if(ds&&ds!=='none') w+=' stroke-dasharray="'+ds.split(/[\s,]+/).map(function(v){
        return vgN(vgPx(v)/sx);}).join(' ')+'"'+(vgPx(cs.strokeDashoffset)
          ?' stroke-dashoffset="'+vgN(vgPx(cs.strokeDashoffset)/sx)+'"':'');
      return '<'+tag+at+df+w+'/>';
    }
    /* a gradient measured in the shape's own units would not follow */
    var g=/url\(#([^)]+)\)/.exec(df),gd=g&&(n.ownerSVGElement.querySelector('[id="'+g[1]+'"]')
      ||document.getElementById(g[1]));
    if(gd&&gd.getAttribute('gradientUnits')==='userSpaceOnUse') return null;
    /* a picture or a pattern is scaled with the shape that has it */
    if(gd&&gd.localName==='pattern'){
      var pid=vgId(X,'p');
      X.defs.push(vgNode(X,gd,vgCS(gd.parentElement)).replace(/ id="[^"]*"/,' id="'+pid
        +'" patternTransform="scale('+Math.round(sx*1e6)/1e6+' '+Math.round(sy*1e6)/1e6
        +')"'));
      df=df.replace('url(#'+g[1]+')','url(#'+pid+')');
    }
    var keep=at.replace(/ (d|points|x|y|width|height|rx|ry|r|cx|cy|x1|y1|x2|y2)="[^"]*"/g,'');
    function A(k){return vgPx(n.getAttribute(k));}
    function xy(k,j,v,u){return ' '+k+'="'+vgN(v*sx)+'" '+j+'="'+vgN(u*sy)+'"';}
    var geo='',t=tag;
    if(tag==='line') geo=xy('x1','y1',A('x1'),A('y1'))+xy('x2','y2',A('x2'),A('y2'));
    else if(tag==='rect') geo=xy('x','y',A('x'),A('y'))
      +xy('width','height',A('width'),A('height'))
      +((A('rx')||A('ry'))?xy('rx','ry',A('rx')||A('ry'),A('ry')||A('rx')):'');
    else if(tag==='circle'||tag==='ellipse'){
      t='ellipse';
      geo=xy('cx','cy',A('cx'),A('cy'))
        +xy('rx','ry',A('rx')||A('r'),A('ry')||A('r'));
    } else if(tag==='polygon'||tag==='polyline'){
      var v=(n.getAttribute('points')||'').match(/-?[\d.]+(?:e-?\d+)?/gi)||[];
      geo=' points="'+v.map(function(q,i){return vgN(q*(i%2?sy:sx));}).join(' ')+'"';
    } else if(tag==='path'){
      var d=vgPathScale(n.getAttribute('d')||'',sx,sy);
      if(!d) return null;
      geo=' d="'+d+'"';
    } else return null;
    return '<'+t+keep+geo+' transform="scale('+Math.round(1e8/sx)/1e8+' '
      +Math.round(1e8/sy)/1e8+')"'+drop(df)+'/>';
  }
  /* path data scaled, its arcs as curves (an arc turned and stretched is
     no arc); '' for data that cannot be read */
  function vgPathScale(d,sx,sy){
    var tk=String(d).match(/[a-zA-Z]|-?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?/gi)||[];
    var i=0,x=0,y=0,X0=0,Y0=0,px=0,py=0,last='',out='',c='',n;
    var NEED={M:2,L:2,H:1,V:1,C:6,S:4,Q:4,T:2,A:7,Z:0};
    function p(a,b){return vgN(a*sx)+' '+vgN(b*sy);}
    while(i<tk.length){
      if(/[a-zA-Z]/.test(tk[i])&&tk[i].toLowerCase()!=='e') c=tk[i++];
      var u=c.toUpperCase(),rel=c!==u,need=NEED[u];
      if(need===undefined) return '';
      var a=[];
      for(n=0;n<need;n++){
        if(i>=tk.length||isNaN(+tk[i])) return '';
        a.push(+tk[i++]);
      }
      if(u==='A'&&!(a[3]===0||a[3]===1)) return '';
      var bx=rel?x:0,by=rel?y:0;
      if(u==='M'){x=bx+a[0];y=by+a[1];X0=x;Y0=y;out+='M'+p(x,y);c=rel?'l':'L';}
      else if(u==='L'){x=bx+a[0];y=by+a[1];out+='L'+p(x,y);}
      else if(u==='H'){x=bx+a[0];out+='L'+p(x,y);}
      else if(u==='V'){y=by+a[0];out+='L'+p(x,y);}
      else if(u==='C'||u==='S'){
        var x1,y1,k=0;
        if(u==='C'){x1=bx+a[0];y1=by+a[1];k=2;}
        else{x1=/[CS]/.test(last)?2*x-px:x;y1=/[CS]/.test(last)?2*y-py:y;}
        px=bx+a[k];py=by+a[k+1];x=bx+a[k+2];y=by+a[k+3];
        out+='C'+p(x1,y1)+' '+p(px,py)+' '+p(x,y);
      } else if(u==='Q'||u==='T'){
        if(u==='Q'){px=bx+a[0];py=by+a[1];x=bx+a[2];y=by+a[3];}
        else{px=/[QT]/.test(last)?2*x-px:x;py=/[QT]/.test(last)?2*y-py:y;
          x=bx+a[0];y=by+a[1];}
        out+='Q'+p(px,py)+' '+p(x,y);
      } else if(u==='A'){
        var ex=bx+a[5],ey=by+a[6];
        vgArc(x,y,a[0],a[1],a[2],a[3],a[4],ex,ey).forEach(function(q){
          out+='C'+p(q[0],q[1])+' '+p(q[2],q[3])+' '+p(q[4],q[5]);});
        x=ex;y=ey;
      } else {out+='Z';x=X0;y=Y0;}
      last=u;
      if(u==='Z'&&i<tk.length&&!/[a-zA-Z]/.test(tk[i])) return '';
    }
    return out;
  }
  /* an elliptical arc as cubic curves (SVG 1.1, appendix F.6) */
  function vgArc(x1,y1,rx,ry,rot,big,sweep,x2,y2){
    rx=Math.abs(rx);ry=Math.abs(ry);
    if(!rx||!ry||(x1===x2&&y1===y2)) return [[x1,y1,x2,y2,x2,y2]];
    var ph=rot*Math.PI/180,cp=Math.cos(ph),sp=Math.sin(ph);
    var dx=(x1-x2)/2,dy=(y1-y2)/2,xp=cp*dx+sp*dy,yp=-sp*dx+cp*dy;
    var l=xp*xp/(rx*rx)+yp*yp/(ry*ry);
    if(l>1){rx*=Math.sqrt(l);ry*=Math.sqrt(l);}
    var q=Math.max(0,(rx*rx*ry*ry-rx*rx*yp*yp-ry*ry*xp*xp)/(rx*rx*yp*yp+ry*ry*xp*xp));
    q=Math.sqrt(q)*(big===sweep?-1:1);
    var cxp=q*rx*yp/ry,cyp=-q*ry*xp/rx;
    var cx=cp*cxp-sp*cyp+(x1+x2)/2,cy=sp*cxp+cp*cyp+(y1+y2)/2;
    var t1=Math.atan2((yp-cyp)/ry,(xp-cxp)/rx),t2=Math.atan2((-yp-cyp)/ry,(-xp-cxp)/rx);
    var dt=t2-t1;
    if(sweep&&dt<0) dt+=2*Math.PI;
    if(!sweep&&dt>0) dt-=2*Math.PI;
    var n=Math.max(1,Math.ceil(Math.abs(dt)/(Math.PI/2)-1e-9)),out=[],h=dt/n;
    var k=4/3*Math.tan(h/4);
    function at(a){return [Math.cos(a)*rx,Math.sin(a)*ry];}
    function pt(vx,vy){return [cx+cp*vx-sp*vy,cy+sp*vx+cp*vy];}
    for(var i=0;i<n;i++){
      var a=t1+i*h,b=a+h,A=at(a),B=at(b);
      var c1=pt(A[0]-k*Math.sin(a)*rx,A[1]+k*Math.cos(a)*ry);
      var c2=pt(B[0]+k*Math.sin(b)*rx,B[1]-k*Math.cos(b)*ry);
      var e=pt(B[0],B[1]);
      out.push([c1[0],c1[1],c2[0],c2[1],e[0],e[1]]);
    }
    return out;
  }
  /* ---- words ------------------------------------------------------------- */
  /* the families of a style, the one really drawn first: a program that
     reads only the first name then has the right one */
  var vgFams={};
  function vgFamily(cs){
    var list=cs.fontFamily,key=list+'|'+cs.fontWeight+'|'+cs.fontStyle;
    if(vgFams[key]) return vgFams[key];
    var fams=vgSplit(list),test='Hamburgefonstiv 0123 mil WQ@',first='';
    if(!vgCtx){
      var cv=document.createElement('canvas');cv.width=cv.height=1;
      vgCtx=cv.getContext('2d',{willReadFrequently:true});
    }
    function wide(f){
      vgCtx.font=cs.fontStyle+' '+cs.fontWeight+' 72px '+f;
      return vgCtx.measureText(test).width;
    }
    var drawn=wide(list);
    fams.some(function(f){
      if(/^(system-ui|ui-.*|serif|sans-serif|monospace|cursive|fantasy|math|-apple-system|BlinkMacSystemFont|emoji)$/i.test(f)) return false;
      if(Math.abs(wide(f+', monospace')-drawn)<0.01
         &&Math.abs(wide(f+', serif')-drawn)<0.01){first=f;return true;}
      return false;
    });
    /* what a system's own face is called where it can be named */
    if(!first) ['"Segoe UI"','"Helvetica Neue"','Cantarell','Ubuntu','Roboto',
      '"DejaVu Sans"','Consolas','Menlo','"DejaVu Sans Mono"'].some(function(f){
      if(Math.abs(wide(f+', monospace')-drawn)<0.01
         &&Math.abs(wide(f+', serif')-drawn)<0.01){first=f;return true;}
      return false;
    });
    var out=(first?[first].concat(fams.filter(function(f){return f!==first;})):fams)
      .join(', ').replace(/"/g,"'");
    vgFams[key]=out;
    return out;
  }
  var vgMetrics={};
  function vgAscent(cs,size){
    var key=[cs.fontStyle,cs.fontWeight,size,cs.fontFamily].join('|');
    if(vgMetrics[key]) return vgMetrics[key];
    if(!vgCtx){
      var cv=document.createElement('canvas');cv.width=cv.height=1;
      vgCtx=cv.getContext('2d',{willReadFrequently:true});
    }
    vgCtx.font=cs.fontStyle+' '+cs.fontWeight+' '+size+'px '+cs.fontFamily;
    var m=vgCtx.measureText('x');
    vgMetrics[key]={a:m.fontBoundingBoxAscent||size*.9,
      d:m.fontBoundingBoxDescent||size*.25};
    return vgMetrics[key];
  }
  /* a text node as pieces of a line: {t, x, r (right), y, h}. A word the
     browser has broken at a line's end has a hyphen there that is in no
     text: `hy` */
  var VG_WORD=/[\p{L}\p{M}]/u;
  function vgPieces(X,n,el,split,auto){
    var t=n.nodeValue,out=[],p=null,rg=document.createRange(),i=0,b4='',shy=false;
    while(i<t.length){
      var ch=String.fromCodePoint(t.codePointAt(i)),j=i+ch.length;
      rg.setStart(n,i);rg.setEnd(n,j);
      i=j;
      var rs=rg.getClientRects();
      if(ch==='\u00ad') shy=true;
      if(!rs.length) continue;
      var q=vgR(X,rs[rs.length-1],el);
      if(q.w<=0&&!/\S/.test(ch)) continue;
      if(q.h<=0) continue;
      if(ch==='\t'||ch==='\n'||ch==='\r'){p=null;continue;}
      if(ch==='\u00ad') continue;
      if(split&&/[ \u00a0]/.test(ch)){p=null;shy=false;b4='';continue;}
      if(p&&q.y>p.y+p.h*0.5&&(shy||(auto&&VG_WORD.test(b4)&&VG_WORD.test(ch)
         &&q.x<p.r))){p.t+='-';p.hy=true;}
      b4=ch;shy=false;
      if(p&&Math.abs(p.y-q.y)<0.6&&Math.abs(p.h-q.h)<0.6
         &&Math.abs(q.x-p.r)<Math.max(0.8,q.h*0.06)){
        p.t+=ch;p.r=q.x+q.w;
      } else {
        p={t:ch,x:q.x,r:q.x+q.w,y:q.y,h:q.h};
        out.push(p);
      }
    }
    return out;
  }
  var VG_RTL=/[\u0590-\u08ff\ufb1d-\ufdff\ufe70-\ufeff]/;
  function vgText(X,n,el,cs){
    if(!/\S/.test(n.nodeValue||'')) return '';
    var z=vgZoom(X,el),size=vgPx(cs.fontSize)*z;
    if(!(size>0)) return '';
    var col=vgCol(cs.webkitTextFillColor||cs.color);
    var sw=vgPx(cs.webkitTextStrokeWidth)*z;
    var stroke=sw>0?vgCol(cs.webkitTextStrokeColor):null;
    if(!col&&!stroke) return '';
    var math=/^["']?MJX/.test(cs.fontFamily);
    var rtl=VG_RTL.test(n.nodeValue);
    var split=cs.textAlign==='justify'||vgPx(cs.wordSpacing)!==0;
    var ps=vgPieces(X,n,el,split&&!rtl,cs.hyphens==='auto'),out='';
    var up=cs.textTransform,deco=vgDeco(el,z);
    var m=vgAscent(cs,size);
    var sh=cs.textShadow&&cs.textShadow!=='none'?cs.textShadow:'';
    /* right-to-left words come back a letter at a time: a line of them is
       one piece, drawn from the end its paragraph starts at (an Arabic
       word in an English line leaves the line running left to right) */
    if(rtl) ps=vgRtlLines(ps);
    if(!math&&!rtl&&ps.length>1) out+=vgInitial(X,n,el,cs,ps,size,m,col);
    /* a logbook's column goes on past its page, unseen (it is moved up by
       the pages before it, so its place is where it is moved to). Without
       this a second page would get the first one's words, clipped away,
       and none of its own. */
    ps=ps.filter(function(p){
      var py=p.y*(X.sk||1)+(X.sy||0);
      return X.rot||!(py>X.h+60||py+p.h<-60||p.x>X.w+60||p.r<-60);
    });
    var rules=deco&&deco.own.length?vgRules(X,deco.own,ps,cs,size,m,z):null;
    if(deco&&!deco.line) deco=null;
    if(rules) out+=rules.under;
    ps.forEach(function(p){
      var t=p.t;
      if(up==='uppercase') t=t.toUpperCase();
      else if(up==='lowercase') t=t.toLowerCase();
      else if(up==='capitalize') t=t.replace(/(^|[\s\u00a0-])(\S)/g,function(a,b,c){
        return b+c.toUpperCase();});
      var tail=/\s+$/.exec(t),w=p.r-p.x;
      if(!/\S/.test(t)&&!deco) return;
      /* the line's own box is as tall as the face: its words stand on the
         face's ascent, in whole pixels as the browser lays a line out */
      var a=Math.round(m.a),d=Math.round(m.d);
      var base=p.y+(Math.abs(a+d-p.h)<1.01?a+(p.h-a-d)/2:p.h*m.a/(m.a+m.d));
      /* ...and the words are painted on a whole one */
      if(!math&&!X.turn) base=Math.round(base);
      if(math){
        var gl=vgGlyphs(X,cs,t,p.x,base,size,col);
        if(gl){out+=gl;return;}
      }
      var at=' x="'+vgN(p.x)+'" y="'+vgN(base)+'" font-family="'
        +vgEsc(vgFamily(cs))+'" font-size="'+vgN(size)+'"'
        +(cs.fontWeight!=='400'?' font-weight="'+cs.fontWeight+'"':'')
        +(cs.fontStyle!=='normal'?' font-style="'+cs.fontStyle+'"':'')
        +(cs.fontVariantCaps&&cs.fontVariantCaps!=='normal'
          ?' font-variant="'+cs.fontVariantCaps+'"':'')
        +(cs.fontVariantNumeric&&cs.fontVariantNumeric!=='normal'
          ?' style="font-variant-numeric:'+cs.fontVariantNumeric+'"':'');
      var ls=vgPx(cs.letterSpacing)*z;
      if(ls) at+=' letter-spacing="'+vgN(ls)+'"';
      if(rtl&&cs.direction==='rtl') at=at.replace(' x="'+vgN(p.x)+'"',' x="'+vgN(p.r)+'" direction="rtl"');
      else if(!rtl&&!ls&&!math&&!tail&&!p.hy&&Array.from(t).length>1)
        at+=' textLength="'+vgN(w)+'"';
      if(deco) at+=' text-decoration="'+deco.line+'"';
      if(/^\s|\s$|\s\s/.test(t)) at+=' xml:space="preserve"';
      if(tail&&!rtl&&!deco) t=t.replace(/\s+$/,'');
      var ink=vgFill('fill',col)+(stroke?vgFill('stroke',stroke)+' stroke-width="'
        +vgN(sw)+'"'+(/stroke/.test((cs.paintOrder||'').split(' ')[0])
          ?' paint-order="stroke"':''):'');
      if(sh) out+=vgTextShadow(X,sh,at,t,p,z);
      out+='<text'+at+ink+'>'+vgEsc(t)+'</text>';
    });
    return out+(rules?rules.over:'');
  }
  /* A drop CAP (CSS initial-letter) is drawn by the browser as tall as so
     many lines, standing on the last of them; what can be measured of it
     is where it starts, in a box of the words' own size. Worked out the way
     the browser does, and taken off the line's pieces. */
  function vgInitial(X,n,el,cs,ps,size,m,col){
    var b=el;
    while(b&&vgCS(b).display==='inline') b=b.parentElement;
    if(!b) return '';
    var il=getComputedStyle(b,'::first-letter').initialLetter;
    if(!il||il==='normal') return '';
    var w=document.createTreeWalker(b,NodeFilter.SHOW_TEXT),f=w.nextNode();
    while(f&&!/\S/.test(f.nodeValue)) f=w.nextNode();
    if(f!==n) return '';
    var v=il.split(' ').map(Number),rows=v[0]||2,sink=v[1]||Math.floor(rows);
    var p=ps.shift(),one=ps[0],lh=0;
    for(var i=1;i<ps.length&&!lh;i++)
      if(ps[i].y>one.y+one.h*0.5) lh=ps[i].y-one.y;
    lh=lh||vgPx(cs.lineHeight)*vgZoom(X,el)||size*1.35;
    vgCtx.font=cs.fontStyle+' '+cs.fontWeight+' 100px '+cs.fontFamily;
    var cap=vgCtx.measureText('H').actualBoundingBoxAscent/100||0.7;
    var big=((rows-1)*lh+size*cap)/cap;
    var base=one.y+(one.h-m.a-m.d)/2+m.a+(sink-1)*lh;
    var by=base*(X.sk||1)+(X.sy||0);
    if(!X.rot&&(by-big>X.h+60||by<-60)) return '';
    return '<text x="'+vgN(p.x)+'" y="'+vgN(base)+'" font-family="'
      +vgEsc(vgFamily(cs))+'" font-size="'+vgN(big)+'"'
      +(cs.fontWeight!=='400'?' font-weight="'+cs.fontWeight+'"':'')
      +(cs.fontStyle!=='normal'?' font-style="'+cs.fontStyle+'"':'')
      +vgFill('fill',col)+'>'+vgEsc(p.t)+'</text>';
  }
  function vgRtlLines(ps){
    var out=[];
    ps.forEach(function(p){
      var l=out[out.length-1];
      if(l&&Math.abs(l.y-p.y)<0.6&&Math.abs(l.h-p.h)<0.6){
        l.t+=p.t;l.x=Math.min(l.x,p.x);l.r=Math.max(l.r,p.r);
      } else out.push({t:p.t,x:p.x,r:p.r,y:p.y,h:p.h});
    });
    return out;
  }
  function vgTextShadow(X,v,at,t,p,z){
    return v.split(/,(?![^(]*\))/).reverse().map(function(s){
      var cm=/(?:rgba?|color|oklch|oklab|hsl)\([^)]*\)|#[0-9a-f]+/i.exec(s);
      var c=vgCol(cm?cm[0]:'');
      if(!c) return '';
      var n=(s.replace(cm[0],'').match(/-?[\d.]+px/g)||[]).map(function(q){
        return vgPx(q)*z;});
      var bl=n[2]||0,r={x:p.x+n[0],y:p.y+n[1],w:p.r-p.x,h:p.h};
      return '<g transform="translate('+vgN(n[0])+' '+vgN(n[1])+')"'
        +(bl?' filter="url(#'+vgBlur(X,{x:r.x-n[0]-bl,y:r.y-n[1]-bl,w:r.w+2*bl,
          h:r.h+2*bl},bl/2)+')"':'')+'><text'+at+vgFill('fill',c)+'>'+vgEsc(t)
        +'</text></g>';
    }).join('');
  }
  /* underline and the rest: an ancestor's line runs under all its words.
     `line`: the plain ones, which an SVG's words have as well; `own`: one
     of another kind, colour or weight, which they have not (vgRules) */
  function vgDeco(el,z){
    var lines=[],own=[],ink=vgCol(vgCS(el).color);
    for(var e=el;e&&e.nodeType===1&&!e.classList.contains('print-page');e=e.parentElement){
      var cs=vgCS(e),l=cs.textDecorationLine;
      if(l&&l!=='none'){
        var c=vgCol(cs.textDecorationColor),st=cs.textDecorationStyle||'solid',
          w=/px$/.test(cs.textDecorationThickness||'')
            ?vgPx(cs.textDecorationThickness)*z:0,
          off=/px$/.test(cs.textUnderlineOffset||'')
            ?vgPx(cs.textUnderlineOffset)*z:null,
          plain=st==='solid'&&!w&&!(c&&ink&&c.c!==ink.c);
        l.split(' ').forEach(function(x){
          if(!plain){if(c) own.push({line:x,st:st,c:c,w:w,off:off});}
          else if(lines.indexOf(x)<0) lines.push(x);
        });
      }
      if(/inline-block|inline-flex|inline-table/.test(cs.display)
         ||/absolute|fixed/.test(cs.position)||cs.float!=='none') break;
    }
    return lines.length||own.length?{line:lines.join(' '),own:own}:null;
  }
  /* Those lines as the browser draws them: under the words by half a line's
     weight, one to each row of them, and clear of the letters that hang
     into it. {under, over}: what is drawn before the words, and after. */
  function vgRules(X,own,ps,cs,size,m,z){
    var out={under:'',over:''},rows=[],a=Math.round(m.a),d=Math.round(m.d);
    ps.forEach(function(p){
      var q=rows[rows.length-1];
      if(q&&Math.abs(q.y-p.y)<0.6&&Math.abs(q.h-p.h)<0.6){
        q.x=Math.min(q.x,p.x);q.r=Math.max(q.r,p.r);q.ps.push(p);
      } else rows.push({x:p.x,r:p.r,y:p.y,h:p.h,ps:[p]});
    });
    rows.forEach(function(q){
      var on=q.y+(Math.abs(a+d-q.h)<1.01?a+(q.h-a-d)/2:q.h*m.a/(m.a+m.d)),
        base=Math.round(on);
      own.forEach(function(l){
        var w=l.w?Math.max(1,Math.round(l.w)):Math.max(1,size/10),
          thru=l.line==='line-through',
          y=thru?-m.a/3-w/2:l.line==='overline'?-a
            :l.off!=null?Math.round(l.off):Math.max(1,Math.ceil(w/2)),
          k=vgRule(l.st,q.x,q.r,(/^d[ao]/.test(l.st)?on:base)+y,w,l.c),
          gaps=l.line==='underline'?vgHang(q,cs,size,z,base,k.y-base,k.h,w):[];
        if(gaps.length||l.st==='wavy'){
          var id=vgId(X,'c'),x=Math.floor(q.x),cut='';
          gaps.concat([[q.r,q.r]]).forEach(function(g){
            if(g[0]>x) cut+='<rect x="'+vgN(x)+'" y="'+vgN(k.y-w)+'" width="'
              +vgN(g[0]-x)+'" height="'+vgN(k.h+2*w)+'"/>';
            x=Math.max(x,g[1]);
          });
          X.defs.push('<clipPath id="'+id+'">'+cut+'</clipPath>');
          k.x='<g clip-path="url(#'+id+')">'+k.x+'</g>';
        }
        out[thru?'over':'under']+=k.x;
      });
    });
    return out;
  }
  /* one line from x to r with its top at y: {x: drawn, y, h: its room} */
  function vgRule(st,x,r,y,w,c){
    var h=Math.max(1,Math.floor(w)),t=Math.round(y);
    function bar(at){return '<rect x="'+vgN(x)+'" y="'+vgN(at)+'" width="'
      +vgN(r-x)+'" height="'+vgN(h)+'"'+vgFill('fill',c)+'/>';}
    if(st==='double')
      return {x:bar(t)+bar(Math.round(y+w+1)),y:t,h:Math.round(y+w+1)+h-t};
    /* (the wave goes on to a whole one, and is cut at the words' end) */
    if(st==='wavy'){
      var wide=1+2*Math.round(2*w+0.5),up=0.5+Math.round(3*w+0.5),
        my=Math.round(y+w+1)+0.5,px=x,p='M'+vgN(px)+' '+vgN(my);
      for(;px<r;px+=wide) p+='C'+vgN(px+wide/2)+' '+vgN(my+up)+' '
        +vgN(px+wide/2)+' '+vgN(my-up)+' '+vgN(px+wide)+' '+vgN(my);
      return {x:'<path d="'+p+'" fill="none"'+vgFill('stroke',c)
        +' stroke-width="'+vgN(w)+'"/>',y:my-up*0.29-w/2,h:up*0.58+w};
    }
    if(st==='dotted'||st==='dashed'){
      var W=Math.round(w),mid=Math.floor(y+Math.max(w/2,0.5))+(W%2)/2;
      x=Math.floor(x);r=Math.floor(r);
      return {x:'<line x1="'+x+'" y1="'+vgN(mid)+'" x2="'+r+'" y2="'+vgN(mid)
        +'" fill="none"'+vgFill('stroke',c)+' stroke-width="'+vgN(w)+'"'
        +vgDash(st,W,r-x,true)+'/>',y:mid-w/2,h:w};
    }
    return {x:bar(t),y:t,h:h};
  }
  /* where a row's letters hang into its line, and as far on either side as
     the line is thick: [[from, to]], left to right. Drawn and looked at. */
  function vgHang(q,cs,size,z,base,top,h,w){
    if(cs.textDecorationSkipInk==='none') return [];
    var S=2,x0=q.x-w,W=Math.ceil((q.r-q.x+2*w)*S),y0=Math.floor(top),
      H=Math.ceil((h+1)*S);
    if(!(W>0&&W<16000&&H>0)) return [];
    var cv=document.createElement('canvas'),g,px,out=[];
    cv.width=W;cv.height=H;
    g=cv.getContext('2d',{willReadFrequently:true});
    g.scale(S,S);
    g.font=cs.fontStyle+' '+cs.fontWeight+' '+size+'px '+cs.fontFamily;
    if('letterSpacing' in g) g.letterSpacing=vgPx(cs.letterSpacing)*z+'px';
    if('fontVariantCaps' in g) g.fontVariantCaps=cs.fontVariantCaps||'normal';
    q.ps.forEach(function(p){
      g.fillText(cs.textTransform==='uppercase'?p.t.toUpperCase():p.t,
        p.x-x0,-y0);});
    px=g.getImageData(0,0,W,H).data;
    for(var x=0;x<W;x++){
      var ink=false;
      for(var y=0;y<H&&!ink;y++) ink=px[(y*W+x)*4+3]>60;
      if(!ink) continue;
      var l=x0+x/S-Math.min(w,13),r=x0+(x+1)/S+Math.min(w,13),
        b=out[out.length-1];
      if(b&&l<=b[1]) b[1]=r;
      else out.push([l,r]);
    }
    return out;
  }
  /* a list item's marker, where the browser puts it */
  function vgMarker(X,el,cs){
    var type=cs.listStyleType;
    if(!type||type==='none'||cs.visibility==='hidden') return '';
    var ms=getComputedStyle(el,'::marker'),z=vgZoom(X,el);
    var size=vgPx(ms.fontSize)*z||vgPx(cs.fontSize)*z;
    var col=vgCol(ms.color)||vgCol(cs.color);
    if(!col||!size) return '';
    var m=vgAscent(ms.fontFamily?ms:cs,size),asc=Math.round(m.a);
    /* the first line's box: the first words in it, else the item's top */
    var w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT),n,first=null;
    while(!first&&(n=w.nextNode())) if(/\S/.test(n.nodeValue)){
      var rg=document.createRange();rg.selectNodeContents(n);
      var q=rg.getClientRects()[0];
      if(q) first={r:vgR(X,q,n.parentElement),el:n.parentElement};
    }
    var box=vgContentBox(X,el,cs),base,
      inside=cs.listStylePosition==='inside',
      /* inside, it is in the line, before the first of its words; outside,
         it ends at the item's own edge, and any room the item keeps before
         its words is between the two */
      end=inside?(first||{r:box}).r.x:vgRect(X,el).x;
    if(first){
      var fc=vgCS(first.el),fs=vgPx(fc.fontSize)*vgZoom(X,first.el);
      var fm=vgAscent(fc,fs);
      base=first.r.y+(first.r.h-fm.a-fm.d)/2+fm.a;
    } else base=box.y+asc;
    if(/^(disc|circle|square|disclosure.*)$/.test(type)){
      /* the browser's own sums for its three marks */
      var d=Math.floor((Math.floor(asc*2/3)+1)/2);
      var x=inside?end-size/2-d-1:end-Math.floor(asc*2/3)-8+1,
        y=base-asc+Math.floor(3*(asc-Math.floor(asc*2/3))/2);
      var c=vgFill(type==='circle'?'stroke':'fill',col);
      if(type==='square') return '<rect x="'+vgN(x)+'" y="'+vgN(y)+'" width="'+d
        +'" height="'+d+'"'+c+'/>';
      return type==='circle'?'<circle cx="'+vgN(x+d/2)+'" cy="'+vgN(y+d/2)+'" r="'
        +vgN((d-1)/2)+'" fill="none"'+c+' stroke-width="1"/>'
        :'<circle cx="'+vgN(x+d/2)+'" cy="'+vgN(y+d/2)+'" r="'+vgN(d/2)+'"'+c+'/>';
    }
    var t=vgMarkText(el,cs,type);
    if(!t) return '';
    var wide=vgMarkWide(X,t,ms.fontFamily?ms:cs,size),
      words=t.replace(/\s+$/,'');
    return '<text x="'+vgN(end-wide)+'" y="'+vgN(base)
      +'" font-family="'+vgEsc(vgFamily(ms.fontFamily?ms:cs))+'" font-size="'
      +vgN(size)+'"'+((ms.fontWeight||cs.fontWeight)!=='400'?' font-weight="'
        +(ms.fontWeight||cs.fontWeight)+'"':'')
      +(/\d/.test(words)&&words.length>1?' textLength="'
        +vgN(vgMarkWide(X,words,ms.fontFamily?ms:cs,size))
        +'" style="font-variant-numeric:tabular-nums"':'')
      +vgFill('fill',col)+'>'+vgEsc(words)+'</text>';
  }
  /* A marker's figures are all one width, whatever the face's own are, so
     its words are measured in the page with the style that says so */
  function vgMarkWide(X,t,cs,size){
    var s=document.createElement('span'),w;
    s.style.cssText='position:absolute;left:0;top:0;white-space:pre;'
      +'font-variant-numeric:tabular-nums;letter-spacing:normal;';
    s.style.font=cs.fontStyle+' '+cs.fontWeight+' '+size+'px '+cs.fontFamily;
    s.style.fontVariantNumeric='tabular-nums';
    s.textContent=t;
    X.page.parentNode.appendChild(s);
    w=s.getBoundingClientRect().width;
    s.remove();
    return w;
  }
  function vgRoman(n){
    var v=[1000,'m',900,'cm',500,'d',400,'cd',100,'c',90,'xc',50,'l',40,'xl',
      10,'x',9,'ix',5,'v',4,'iv',1,'i'],o='';
    for(var i=0;i<v.length;i+=2) while(n>=v[i]){o+=v[i+1];n-=v[i];}
    return o;
  }
  function vgAlpha(n){
    var o='';
    while(n>0){n--;o=String.fromCharCode(97+n%26)+o;n=Math.floor(n/26);}
    return o;
  }
  function vgMarkText(el,cs,type){
    var q=/^"([\s\S]*)"$/.exec(type);
    if(q) return q[1];
    var n=vgCount(el),t=String(n),end='. ';
    if(/^jv-paren/.test(type)) end=') ';
    else if(/alpha|latin/.test(type)) t=vgAlpha(n);
    else if(/roman/.test(type)) t=vgRoman(n);
    else if(type==='decimal-leading-zero'&&n<10) t='0'+n;
    else if(!/^decimal/.test(type)) return '';
    if(/^upper/.test(type)) t=t.toUpperCase();
    return t+end;
  }
  /* the number a list item stands at: its own, or one more than the item
     before it */
  function vgCount(el){
    var set=/list-item\s+(-?\d+)/.exec(vgCS(el).counterSet||'');
    if(set) return +set[1];
    if(el.hasAttribute('value')&&el.tagName==='LI') return +el.getAttribute('value')||0;
    for(var p=el.previousElementSibling;p;p=p.previousElementSibling)
      if(vgCS(p).display==='list-item') return vgCount(p)+1;
    var s=el.parentElement&&el.parentElement.getAttribute('start');
    return s?+s:1;
  }
  /* ---- an equation's glyphs, as outlines -------------------------------- */
  /* MathJax's faces are WOFF files holding CFF outlines. Each face the page
     uses is fetched once (from the service worker's cache offline), opened
     and read: what it draws for a character is then a path, and a path
     needs no font. A face that cannot be read leaves its characters as
     words in the file. */
  var vgMjx={};
  function vgMathFaces(X){
    var need={};
    $$('mjx-c,mjx-utext,mjx-mtext,[data-jv-ps]',X.page).forEach(function(el){
      vgSplit(vgCS(el).fontFamily).forEach(function(f){
        f=f.replace(/["']/g,'');
        if(/^MJX/.test(f)&&f!=='MJXZERO') need[f]=1;});
    });
    var names=Object.keys(need);
    if(!names.length||typeof DecompressionStream==='undefined') return Promise.resolve();
    var urls={};
    [].forEach.call(document.styleSheets,function(s){
      var rules=null;
      try{rules=s.cssRules;}catch(e){return;}
      if(!rules) return;
      [].forEach.call(rules,function(r){
        if(r.type!==5) return;
        var f=r.style.getPropertyValue('font-family').replace(/["']/g,'').trim();
        var u=/url\(["']?([^"')]+\.woff)["']?\)/.exec(r.style.getPropertyValue('src'));
        if(u&&need[f]) urls[f]=u[1];
      });
    });
    return Promise.all(names.map(function(f){
      if(vgMjx[f]!==undefined||!urls[f]) return null;
      return spWithin(fetch(urls[f]).then(function(r){
        if(!r.ok) throw new Error(String(r.status));
        return r.arrayBuffer();
      }).then(vgWoff),8000,null).then(function(v){if(v) vgMjx[f]=v;});
    }));
  }
  function vgInflate(u8){
    return new Response(new Blob([u8]).stream()
      .pipeThrough(new DecompressionStream('deflate'))).arrayBuffer()
      .then(function(b){return new Uint8Array(b);});
  }
  function vgWoff(ab){
    var dv=new DataView(ab),u=new Uint8Array(ab);
    if(dv.getUint32(0)!==0x774F4646) return null;          /* wOFF */
    var n=dv.getUint16(12),tabs={},jobs=[];
    for(var i=0;i<n;i++) (function(o){
      var tag=String.fromCharCode(u[o],u[o+1],u[o+2],u[o+3]);
      if(tag!=='CFF '&&tag!=='cmap'&&tag!=='head') return;
      var at=dv.getUint32(o+4),cl=dv.getUint32(o+8),ol=dv.getUint32(o+12);
      var part=u.subarray(at,at+cl);
      jobs.push((cl<ol?vgInflate(part):Promise.resolve(part)).then(function(b){
        tabs[tag]=b;}));
    })(44+20*i);
    return Promise.all(jobs).then(function(){
      if(!tabs['CFF ']||!tabs.cmap) return null;
      var cff=vgCff(tabs['CFF ']),h=tabs.head;
      return {em:h?(h[18]<<8|h[19]):1000,map:vgCmap(tabs.cmap),cff:cff,done:{}};
    });
  }
  function vgCmap(u){
    var dv=new DataView(u.buffer,u.byteOffset,u.byteLength),n=dv.getUint16(2),best=0,fm=0;
    for(var i=0;i<n;i++){
      var at=dv.getUint32(4+8*i+4),f=dv.getUint16(at);
      if((f===4||f===12)&&f>=fm){best=at;fm=f;}
    }
    return function(c){
      var i2;
      if(fm===12){
        var g=dv.getUint32(best+12);
        for(i2=0;i2<g;i2++){
          var p=best+16+12*i2,a=dv.getUint32(p);
          if(c>=a&&c<=dv.getUint32(p+4)) return dv.getUint32(p+8)+c-a;
        }
        return 0;
      }
      if(fm!==4||c>0xffff) return 0;
      var sc=dv.getUint16(best+6)/2;
      for(i2=0;i2<sc;i2++){
        var e=dv.getUint16(best+14+2*i2);
        if(c>e) continue;
        var s=dv.getUint16(best+16+2*sc+2*i2);
        if(c<s) return 0;
        var dl=dv.getUint16(best+16+4*sc+2*i2),ro=best+16+6*sc+2*i2,r=dv.getUint16(ro);
        if(!r) return (c+dl)&0xffff;
        var gid=dv.getUint16(ro+r+2*(c-s));
        return gid?(gid+dl)&0xffff:0;
      }
      return 0;
    };
  }
  function vgCff(u){
    var dv=new DataView(u.buffer,u.byteOffset,u.byteLength);
    function index(at){
      var n=dv.getUint16(at);
      if(!n) return {n:0,end:at+2,get:function(){return null;}};
      var os=u[at+2],base=at+3,data=base+(n+1)*os-1;
      function off(i){var v=0;for(var k=0;k<os;k++) v=v*256+u[base+i*os+k];return v;}
      return {n:n,end:data+off(n),
        get:function(i){return u.subarray(data+off(i),data+off(i+1));}};
    }
    function dict(b){
      var o={},st=[],i=0;
      while(b&&i<b.length){
        var v=b[i++];
        if(v===12){o['12.'+b[i++]]=st;st=[];}
        else if(v<=21){o[v]=st;st=[];}
        else if(v===28){st.push((b[i]<<8|b[i+1])<<16>>16);i+=2;}
        else if(v===29){st.push(b[i]<<24|b[i+1]<<16|b[i+2]<<8|b[i+3]);i+=4;}
        else if(v===30){
          var t='',go=true;
          while(go&&i<b.length){
            [b[i]>>4,b[i]&15].forEach(function(nb){
              if(!go) return;
              if(nb===15) go=false;
              else t+=nb<10?nb:nb===10?'.':nb===11?'E':nb===12?'E-':nb===14?'-':'';
            });
            i++;
          }
          st.push(parseFloat(t)||0);
        }
        else if(v>=32&&v<=246) st.push(v-139);
        else if(v>=247&&v<=250) st.push((v-247)*256+b[i++]+108);
        else if(v>=251&&v<=254) st.push(-(v-251)*256-b[i++]-108);
      }
      return o;
    }
    var name=index(u[2]),top=index(name.end),str=index(top.end),gs=index(str.end);
    var td=dict(top.get(0)),chars=index(td[17][0]),ls={n:0,get:function(){return null;}};
    if(td[18]){
      var pv=dict(u.subarray(td[18][1],td[18][1]+td[18][0]));
      if(pv[19]) ls=index(td[18][1]+pv[19][0]);
    }
    return {chars:chars,gs:gs,ls:ls};
  }
  /* a Type 2 charstring as [[op, ...]] in the font's units, y up */
  function vgOutline(cff,gid){
    var st=[],x=0,y=0,hints=0,out=[],open=false,width=false,done=false;
    function bias(n){return n<1240?107:n<33900?1131:32768;}
    function move(dx,dy){if(open) out.push(['Z']);open=true;x+=dx;y+=dy;out.push(['M',x,y]);}
    function line(dx,dy){x+=dx;y+=dy;out.push(['L',x,y]);}
    function curve(a,b,c,d,e,f){
      var x1=x+a,y1=y+b,x2=x1+c,y2=y1+d;x=x2+e;y=y2+f;
      out.push(['C',x1,y1,x2,y2,x,y]);}
    function wide(odd){if(!width){width=true;if(odd) st.shift();}}
    function run(b,depth){
      var i=0;
      while(b&&i<b.length&&!done&&depth<11){
        var v=b[i++],k,t;
        if(v===28){st.push((b[i]<<8|b[i+1])<<16>>16);i+=2;}
        else if(v>=32&&v<=246) st.push(v-139);
        else if(v>=247&&v<=250) st.push((v-247)*256+b[i++]+108);
        else if(v>=251&&v<=254) st.push(-(v-251)*256-b[i++]-108);
        else if(v===255){st.push((b[i]<<24|b[i+1]<<16|b[i+2]<<8|b[i+3])/65536);i+=4;}
        else if(v===1||v===3||v===18||v===23){wide(st.length%2===1);hints+=st.length>>1;st=[];}
        else if(v===19||v===20){
          wide(st.length%2===1);hints+=st.length>>1;st=[];i+=(hints+7)>>3;}
        else if(v===21){wide(st.length>2);move(st[0],st[1]);st=[];}
        else if(v===22){wide(st.length>1);move(st[0],0);st=[];}
        else if(v===4){wide(st.length>1);move(0,st[0]);st=[];}
        else if(v===5){for(k=0;k+1<st.length;k+=2) line(st[k],st[k+1]);st=[];}
        else if(v===6||v===7){
          t=v===6;st.forEach(function(q){if(t) line(q,0);else line(0,q);t=!t;});st=[];}
        else if(v===8){for(k=0;k+5<st.length;k+=6)
          curve(st[k],st[k+1],st[k+2],st[k+3],st[k+4],st[k+5]);st=[];}
        else if(v===24){for(k=0;k+7<st.length;k+=6)
          curve(st[k],st[k+1],st[k+2],st[k+3],st[k+4],st[k+5]);
          line(st[k],st[k+1]);st=[];}
        else if(v===25){for(k=0;k+7<st.length;k+=2) line(st[k],st[k+1]);
          curve(st[k],st[k+1],st[k+2],st[k+3],st[k+4],st[k+5]);st=[];}
        else if(v===26){k=0;t=0;if(st.length%4) t=st[k++];
          for(;k+3<st.length;k+=4){curve(t,st[k],st[k+1],st[k+2],0,st[k+3]);t=0;}st=[];}
        else if(v===27){k=0;t=0;if(st.length%4) t=st[k++];
          for(;k+3<st.length;k+=4){curve(st[k],t,st[k+1],st[k+2],st[k+3],0);t=0;}st=[];}
        else if(v===30||v===31){
          t=v===31;
          for(k=0;k+3<st.length;k+=4){
            var l5=(st.length-k===5)?st[k+4]:0;
            if(t) curve(st[k],0,st[k+1],st[k+2],l5,st[k+3]);
            else curve(0,st[k],st[k+1],st[k+2],st[k+3],l5);
            t=!t;
          }
          st=[];}
        else if(v===10||v===29){
          var ix=v===10?cff.ls:cff.gs,q=st.pop()+bias(ix.n);
          run(ix.get(q),depth+1);}
        else if(v===11) return;
        else if(v===14){wide(st.length===1||st.length===5);if(open) out.push(['Z']);
          open=false;done=true;}
        else if(v===12){
          var w=b[i++];
          if(w===35){curve(st[0],st[1],st[2],st[3],st[4],st[5]);
            curve(st[6],st[7],st[8],st[9],st[10],st[11]);}
          else if(w===34){curve(st[0],0,st[1],st[2],st[3],0);
            curve(st[4],0,st[5],-st[2],st[6],0);}
          else if(w===36){curve(st[0],st[1],st[2],st[3],st[4],0);
            curve(st[5],0,st[6],st[7],st[8],-(st[1]+st[3]+st[7]));}
          else if(w===37){
            var dx=st[0]+st[2]+st[4]+st[6]+st[8],dy=st[1]+st[3]+st[5]+st[7]+st[9];
            curve(st[0],st[1],st[2],st[3],st[4],st[5]);
            if(Math.abs(dx)>Math.abs(dy)) curve(st[6],st[7],st[8],st[9],st[10],-dy);
            else curve(st[6],st[7],st[8],st[9],-dx,st[10]);}
          st=[];
        } else st=[];
      }
    }
    run(cff.chars.get(gid),0);
    if(open) out.push(['Z']);
    return out;
  }
  function vgGlyphs(X,cs,t,x,base,size,col){
    var fams=vgSplit(cs.fontFamily).map(function(f){return f.replace(/["']/g,'');})
      .filter(function(f){return vgMjx[f];});
    var out='',at=x,ok=true;
    Array.from(t).forEach(function(ch){
      if(!ok) return;
      var cp=ch.codePointAt(0),face=null,gid=0;
      fams.some(function(f){
        gid=vgMjx[f].map(cp);
        if(gid) face=vgMjx[f];
        return !!gid;
      });
      if(!face||at!==x){ok=!!face&&at===x;if(!ok) return;}
      var ops=face.done[gid]||(face.done[gid]=vgOutline(face.cff,gid));
      var k=size/face.em;
      var d=ops.map(function(q){
        if(q[0]==='Z') return 'Z';
        var s=q[0];
        for(var i=1;i<q.length;i+=2)
          s+=(i>1?' ':'')+vgN(at+q[i]*k)+' '+vgN(base-q[i+1]*k);
        return s;
      }).join('');
      if(d) out+='<path d="'+d+'"'+vgFill('fill',col)+'/>';
      at=NaN;       /* one glyph an element is how MathJax writes; a run of
                       several is left as words */
    });
    return ok?out||' ':'';
  }
