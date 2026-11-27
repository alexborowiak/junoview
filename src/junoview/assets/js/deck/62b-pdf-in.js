/* 62b-pdf-in.js: the pages of a PDF, as slides or as pictures.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- PDF pages ----
     A PDF is read by pdf.js (Mozilla's), loaded the first time a PDF is
     opened from the pinned address below (sw.js keeps what is used, so
     PDFs read offline after that), its worker from the same place. Each
     page chosen becomes a picture: a slide of its own, or an object on a
     slide, in a logbook's text or on a board.

     The picture is kept sharp. pdf.js draws a page on a canvas, and as it
     draws, pdfRecord writes down what it draws (each shape, each letter's
     outline, each picture) as an SVG. Where that is complete and light it
     is the picture: sharp at any size and smaller than pixels. Where the
     page needs what an SVG here cannot say (a pattern, a blend), or is
     heavy (a scan, a dense map), the picture is the canvas itself, 2560
     pixels on its longer side. The two are compared before the SVG is
     believed.

     The page's words are the picture's alt text: a screen reader reads
     them, a .pptx and a Word file carry them, and the searches (slideWords,
     pvSlideWords) find them. */
  var PDF_BASE='https://cdn.jsdelivr.net/npm/pdfjs-dist@5.4.296/';
  var PDF_EDGE=2560,PDF_SVG_MAX=600000,PDF_WORDS=8000;
  var pdfLib=null;
  function pdfLoad(){
    if(pdfLib) return pdfLib;
    pdfLib=Promise.all([import(PDF_BASE+'build/pdf.min.mjs'),
      fetch(PDF_BASE+'build/pdf.worker.min.mjs',{credentials:'omit'})
        .then(function(r){
          if(!r.ok) throw new Error('HTTP '+r.status);
          return r.text();
        })]).then(function(got){
      var L=got[0];
      /* from this page's own origin: a worker may not be another's */
      L.GlobalWorkerOptions.workerPort=new Worker(URL.createObjectURL(
        new Blob([got[1]],{type:'text/javascript'})),{type:'module'});
      return L;
    });
    pdfLib.catch(function(){pdfLib=null;});
    return pdfLib;
  }
  /* a document of some bytes: {doc, close}. `ask` is asked for a password,
     with whether the last one was wrong, and answers '' to give up. The
     worker is opened for one at a time, so the next waits for the last to
     be closed. */
  var pdfShut=Promise.resolve();
  function pdfOpen(L,bytes,ask){
    return pdfShut.then(function(){return pdfOpenNow(L,bytes,ask);});
  }
  function pdfOpenNow(L,bytes,ask){
    var task=L.getDocument({data:bytes,disableFontFace:true,
      cMapUrl:PDF_BASE+'cmaps/',cMapPacked:true,
      standardFontDataUrl:PDF_BASE+'standard_fonts/',
      wasmUrl:PDF_BASE+'wasm/',iccUrl:PDF_BASE+'iccs/',
      isOffscreenCanvasSupported:true,verbosity:0});
    var gave=false;
    function shut(){
      var p;
      try{p=task.destroy();}catch(e){}
      pdfShut=Promise.all([pdfShut,p]).catch(function(){});
    }
    task.onPassword=function(give,why){
      ask(why===2).then(function(p){
        if(p) give(p);
        else {gave=true;shut();}
      });
    };
    return task.promise.then(function(doc){
      return {doc:doc,close:shut};
    },function(e){
      shut();
      throw gave?{say:'This PDF has a password, and its pages cannot be read '
        +'without the password.'}:e;
    });
  }
  /* ---- what is drawn, written down ---- */
  /* a path that remembers itself: pdf.js makes every shape and every
     letter's outline as a Path2D, which cannot be read back. Each is kept
     as parts, a string and the matrix it was added with. */
  function pdfPathClass(Real){
    function num(v){return Math.round(v*10000)/10000;}
    return class JvPath extends Real{
      constructor(d){
        if(d instanceof JvPath){super(d);this.jv=d.jv.map(function(p){
          return {d:p.d,m:p.m};});}
        else if(d===undefined){super();this.jv=[];}
        else {super(d);this.jv=typeof d==='string'?[{d:d,m:null}]:[];}
      }
      jvAdd(s){
        var p=this.jv[this.jv.length-1];
        if(!p||p.m){p={d:'',m:null};this.jv.push(p);}
        p.d+=s;
      }
      moveTo(x,y){super.moveTo(x,y);this.jvAdd('M'+num(x)+' '+num(y));}
      lineTo(x,y){super.lineTo(x,y);this.jvAdd('L'+num(x)+' '+num(y));}
      bezierCurveTo(a,b,c,d,x,y){
        super.bezierCurveTo(a,b,c,d,x,y);
        this.jvAdd('C'+[a,b,c,d,x,y].map(num).join(' '));
      }
      quadraticCurveTo(a,b,x,y){
        super.quadraticCurveTo(a,b,x,y);
        this.jvAdd('Q'+[a,b,x,y].map(num).join(' '));
      }
      rect(x,y,w,h){
        super.rect(x,y,w,h);
        this.jvAdd('M'+num(x)+' '+num(y)+'H'+num(x+w)+'V'+num(y+h)+'H'+num(x)+'Z');
      }
      closePath(){super.closePath();this.jvAdd('Z');}
      addPath(p,m){
        super.addPath(p,m);
        var list=this.jv;
        (p.jv||[]).forEach(function(q){
          var t=m?(q.m?m.multiply?m.multiply(q.m):m:m):q.m;
          list.push({d:q.d,m:t?{a:t.a,b:t.b,c:t.c,d:t.d,e:t.e,f:t.f}:null});
        });
        if(!p.jv) this.jvBad=1;
      }
      arc(){super.arc.apply(this,arguments);this.jvBad=1;}
      arcTo(){super.arcTo.apply(this,arguments);this.jvBad=1;}
      ellipse(){super.ellipse.apply(this,arguments);this.jvBad=1;}
      roundRect(){super.roundRect.apply(this,arguments);this.jvBad=1;}
    };
  }
  /* the 2D context of one page's canvas, its drawing methods wrapped: what
     they draw is drawn, and written down in out[]. {svg()} at the end: the
     text, or '' with why. */
  function pdfRecord(ctx,W,H){
    var ops=[],uses=new Map(),clips=[],clipAt={},clip='',stack=[],bad='',weight=0;
    function no(why){if(!bad) bad=why;}
    function n3(v){
      var s=String(Math.round(v*1000)/1000);
      return s.replace(/^(-?)0\./,'$1.');
    }
    function n5(v){
      var s=String(Math.abs(v)>=100?Math.round(v*1000)/1000:+(+v).toPrecision(5));
      return /e/.test(s)?'0':s.replace(/^(-?)0\./,'$1.');
    }
    function mat(m){
      if(!m||(m.a===1&&!m.b&&!m.c&&m.d===1&&!m.e&&!m.f)) return '';
      return ' transform="matrix('+[m.a,m.b,m.c,m.d].map(n5).concat(
        [m.e,m.f].map(n3)).join(' ')+')"';
    }
    function times(m,q){
      if(!q) return m;
      return {a:m.a*q.a+m.c*q.b,b:m.b*q.a+m.d*q.b,c:m.a*q.c+m.c*q.d,
        d:m.b*q.c+m.d*q.d,e:m.a*q.e+m.c*q.f+m.e,f:m.b*q.e+m.d*q.f+m.f};
    }
    function esc(s){return String(s).replace(/&/g,'&amp;').replace(/"/g,'&quot;');}
    /* '#1a2b3c' and an opacity, from what a style reads back as */
    function paint(v,attr){
      if(typeof v!=='string'){no('a pattern');return '';}
      var a=ctx.globalAlpha,m=/^rgba\((\d+), (\d+), (\d+), ([\d.]+)\)$/.exec(v),c=v;
      if(m){
        c='#'+[1,2,3].map(function(i){return ('0'+(+m[i]).toString(16)).slice(-2);})
          .join('');
        a*=+m[4];
      }
      return ' '+attr+'="'+c+'"'+(a<1?' '+attr+'-opacity="'+n3(a)+'"':'');
    }
    function fine(){
      if(ctx.globalCompositeOperation!=='source-over') no('a blend');
      if(ctx.filter&&ctx.filter!=='none') no('a filter');
      return !bad;
    }
    /* a path's parts, each with the matrix it is drawn in */
    function parts(path){
      if(path.jvBad||!path.jv){no('a path');return [];}
      var m=ctx.getTransform();
      return path.jv.filter(function(p){return p.d;}).map(function(p){
        return {d:p.d,m:times(m,p.m),own:path.jv.length===1&&!p.m?path:null};});
    }
    function cur(){
      var p={jv:[{d:ctx.__jvD||'',m:null}]};
      return p;
    }
    function draw(path,look){
      if(!fine()) return;
      parts(path).forEach(function(p){
        /* a letter drawn again is the same outline, named */
        if(p.own&&p.d.length>40){
          uses.set(p.d,(uses.get(p.d)||0)+1);
          ops.push({u:p.d,t:mat(p.m),l:look,c:clip});
        } else ops.push({x:'<path d="'+p.d+'"'+mat(p.m)+look+'/>',c:clip});
        weight+=90;
      });
      if(ops.length>60000) no('too much');
    }
    function strokeLook(){
      var d=ctx.getLineDash(),s=paint(ctx.strokeStyle,'stroke')
        +' stroke-width="'+n3(ctx.lineWidth)+'"';
      if(ctx.lineCap!=='butt') s+=' stroke-linecap="'+ctx.lineCap+'"';
      if(ctx.lineJoin!=='miter') s+=' stroke-linejoin="'+ctx.lineJoin+'"';
      else if(ctx.miterLimit!==4) s+=' stroke-miterlimit="'+n3(ctx.miterLimit)+'"';
      if(d.length) s+=' stroke-dasharray="'+d.map(n3).join(' ')+'"'
        +(ctx.lineDashOffset?' stroke-dashoffset="'+n3(ctx.lineDashOffset)+'"':'');
      return ' fill="none"'+s;
    }
    function wrap(name,fn){
      var real=ctx[name];
      ctx[name]=function(){
        if(!bad){
          try{fn.apply(null,arguments);}catch(e){no(String((e&&e.message)||e));}
        }
        return real.apply(ctx,arguments);
      };
    }
    wrap('save',function(){stack.push(clip);});
    wrap('restore',function(){if(stack.length) clip=stack.pop();});
    /* the context's own path, kept beside it */
    var D=function(s){ctx.__jvD=(ctx.__jvD||'')+s;};
    wrap('beginPath',function(){ctx.__jvD='';});
    wrap('moveTo',function(x,y){D('M'+n3(x)+' '+n3(y));});
    wrap('lineTo',function(x,y){D('L'+n3(x)+' '+n3(y));});
    wrap('bezierCurveTo',function(){
      D('C'+[].map.call(arguments,n3).join(' '));});
    wrap('rect',function(x,y,w,h){
      D('M'+n3(x)+' '+n3(y)+'H'+n3(x+w)+'V'+n3(y+h)+'H'+n3(x)+'Z');});
    wrap('closePath',function(){D('Z');});
    wrap('fill',function(p,rule){
      if(typeof p==='string'){rule=p;p=null;}
      draw(p||cur(),paint(ctx.fillStyle,'fill')
        +(rule==='evenodd'?' fill-rule="evenodd"':''));
    });
    wrap('stroke',function(p){draw(p||cur(),strokeLook());});
    wrap('clip',function(p,rule){
      if(typeof p==='string'){rule=p;p=null;}
      var list=parts(p||cur()),body=list.map(function(q){
        return '<path d="'+q.d+'"'+mat(q.m)
          +(rule==='evenodd'?' clip-rule="evenodd"':'')+'/>';}).join('');
      /* the whole page is no clip */
      if(list.length===1&&whole(list[0])) return;
      var key=clip+'|'+body;
      if(!clipAt[key]){
        clips.push('<clipPath id="c'+clips.length+'"'
          +(clip?' clip-path="url(#'+clip+')"':'')+'>'+body+'</clipPath>');
        clipAt[key]='c'+(clips.length-1);
      }
      clip=clipAt[key];
    });
    function whole(q){
      var m=/^M([-\d.]+) ([-\d.]+)[HL]([-\d.]+)(?: [-\d.]+)?(?:V|L[-\d.]+ )([-\d.]+)[HL][-\d.]+(?: [-\d.]+)?Z$/
        .exec(q.d);
      if(!m||q.m.b||q.m.c) return false;
      var x0=+m[1]*q.m.a+q.m.e,x1=+m[3]*q.m.a+q.m.e,
        y0=+m[2]*q.m.d+q.m.f,y1=+m[4]*q.m.d+q.m.f;
      return Math.min(x0,x1)<=1&&Math.max(x0,x1)>=W-1
        &&Math.min(y0,y1)<=1&&Math.max(y0,y1)>=H-1;
    }
    wrap('fillRect',function(x,y,w,h){
      if(!fine()) return;
      ops.push({x:'<rect x="'+n3(x)+'" y="'+n3(y)+'" width="'+n3(w)+'" height="'
        +n3(h)+'"'+mat(ctx.getTransform())+paint(ctx.fillStyle,'fill')+'/>',c:clip});
    });
    wrap('strokeRect',function(x,y,w,h){
      if(!fine()) return;
      ops.push({x:'<rect x="'+n3(x)+'" y="'+n3(y)+'" width="'+n3(w)+'" height="'
        +n3(h)+'"'+mat(ctx.getTransform())+strokeLook()+'/>',c:clip});
    });
    wrap('clearRect',function(){no('a page rubbed out');});
    wrap('fillText',function(){no('words of a font that is not in it');});
    wrap('strokeText',function(){no('words of a font that is not in it');});
    wrap('putImageData',function(){no('pixels');});
    wrap('drawImage',function(src){
      if(!fine()) return;
      var a=[].slice.call(arguments,1),sx=0,sy=0,sw=src.width,sh=src.height,
        dx=a[0],dy=a[1],dw=sw,dh=sh;
      if(a.length===4){dw=a[2];dh=a[3];}
      else if(a.length===8){
        sx=a[0];sy=a[1];sw=a[2];sh=a[3];dx=a[4];dy=a[5];dw=a[6];dh=a[7];}
      if(!(sw>0&&sh>0)) return;
      /* as many pixels as it is drawn at, and no more than it has */
      var m=ctx.getTransform(),
        on=Math.sqrt((m.a*m.a+m.b*m.b))*Math.abs(dw)||1,
        k=Math.min(1,on*1.2/sw);
      var cv=document.createElement('canvas');
      cv.width=Math.max(1,Math.round(sw*k));cv.height=Math.max(1,Math.round(sh*k));
      var c2=cv.getContext('2d');
      c2.imageSmoothingQuality='high';
      c2.drawImage(src,sx,sy,sw,sh,0,0,cv.width,cv.height);
      var clear=false,px=c2.getImageData(0,0,cv.width,cv.height).data;
      for(var i=3;i<px.length;i+=4) if(px[i]<255){clear=true;break;}
      var u=cv.toDataURL(clear?'image/png':'image/jpeg',0.9);
      if(!clear&&cv.width*cv.height<90000){
        var p=cv.toDataURL('image/png');
        if(p.length<u.length) u=p;
      }
      weight+=u.length;
      if(weight>PDF_SVG_MAX*2) no('too much');
      ops.push({x:'<image x="'+n3(dx)+'" y="'+n3(dy)+'" width="'+n3(dw)
        +'" height="'+n3(dh)+'" preserveAspectRatio="none"'+mat(m)
        +(ctx.globalAlpha<1?' opacity="'+n3(ctx.globalAlpha)+'"':'')
        +' href="'+esc(u)+'"/>',c:clip});
    });
    return {svg:function(wPt,hPt){
      if(bad||!ops.length) return {svg:'',why:bad||'nothing'};
      var ids=new Map(),defs=[],body=[],open='';
      ops.forEach(function(o){
        var x=o.x;
        if(o.u){
          if(uses.get(o.u)>1){
            if(!ids.has(o.u)){
              ids.set(o.u,'g'+ids.size);
              defs.push('<path id="'+ids.get(o.u)+'" d="'+o.u+'"/>');
            }
            x='<use href="#'+ids.get(o.u)+'"'+o.t+o.l+'/>';
          } else x='<path d="'+o.u+'"'+o.t+o.l+'/>';
        }
        /* what is clipped alike stands in one group */
        if(o.c!==open){
          if(open) body.push('</g>');
          if(o.c) body.push('<g clip-path="url(#'+o.c+')">');
          open=o.c;
        }
        body.push(x);
      });
      if(open) body.push('</g>');
      var svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 '+W+' '+H
        +'" width="'+n3(wPt)+'" height="'+n3(hPt)+'"><defs>'+clips.join('')
        +defs.join('')+'</defs>'+body.join('')+'</svg>';
      return svg.length>PDF_SVG_MAX?{svg:'',why:'too much'}:{svg:svg,why:''};
    }};
  }
  /* ---- one page ----
     {src, pt: [w, h], words, name, svg}: drawn once, on a canvas and in
     words, and the better of the two kept */
  function pdfCanvas(w,h){
    var cv=document.createElement('canvas');
    cv.width=Math.max(1,Math.round(w));cv.height=Math.max(1,Math.round(h));
    return cv;
  }
  function pdfPage(doc,n,live){
    return doc.getPage(n).then(function(page){
      var v1=page.getViewport({scale:1}),
        v=page.getViewport({scale:PDF_EDGE/Math.max(v1.width,v1.height)});
      var cv=pdfCanvas(v.width,v.height),
        ctx=cv.getContext('2d',{alpha:false}),
        rec=pdfRecord(ctx,cv.width,cv.height);
      var task=page.render({canvas:cv,viewport:v});
      if(live) live.task=task;
      return task.promise.then(function(){
        if(live) live.task=null;
        return page.getTextContent();
      }).then(function(tc){
        var words=pdfWords(tc),got=rec.svg(v1.width,v1.height);
        return pdfTrue(got.svg,cv).then(function(uri){
          return uri||pdfPixels(cv);
        }).then(function(src){
          cv.width=cv.height=1;
          try{page.cleanup();}catch(e){}
          return {src:src,pt:[v1.width,v1.height],words:words,n:n,
            svg:/^data:image\/svg/.test(src),why:got.why};
        });
      });
    });
  }
  function pdfWords(tc){
    var t='';
    ((tc&&tc.items)||[]).forEach(function(it){
      if(it&&typeof it.str==='string') t+=it.str+(it.hasEOL?'\n':'');
    });
    return t.replace(/[ \t\u00a0]+/g,' ').replace(/ ?\n ?/g,'\n')
      .replace(/\n{3,}/g,'\n\n').trim().slice(0,PDF_WORDS);
  }
  function pdfName(p,file){
    var l=p.words.split('\n').filter(function(x){
      return x.trim().length>1;})[0]||'';
    return l.length>1?l.slice(0,60):'Page '+p.n+(file?' of '+file:'');
  }
  function pdfImg(uri){
    return new Promise(function(res,rej){
      var im=new Image();
      im.onload=function(){res(im);};
      im.onerror=function(){rej(new Error('not drawn'));};
      im.src=uri;
    });
  }
  /* the SVG, when it draws what the canvas drew: both made small and
     compared, so a page this does not know how to say is pixels rather
     than wrong. Its bytes, or ''. */
  function pdfTrue(svg,cv){
    if(!svg) return Promise.resolve('');
    var uri=mmdUriOf(svg);
    return pdfImg(uri).then(function(im){
      var w=160,h=Math.max(1,Math.round(w*cv.height/cv.width)),px=[cv,im].map(function(x){
        var c=pdfCanvas(w,h),k=c.getContext('2d',{willReadFrequently:true});
        k.fillStyle='#fff';k.fillRect(0,0,w,h);
        k.imageSmoothingQuality='high';
        k.drawImage(x,0,0,w,h);
        return k.getImageData(0,0,w,h).data;
      });
      /* in squares of 16: a thing missing is a square that is wrong, a
         softer edge is a little everywhere */
      var worst=0,sum=0;
      for(var by=0;by<h;by+=16) for(var bx=0;bx<w;bx+=16){
        var d=0,n=0;
        for(var y=by;y<Math.min(h,by+16);y++)
          for(var x=bx;x<Math.min(w,bx+16);x++){
            var i=(y*w+x)*4;
            d+=Math.abs(px[0][i]-px[1][i])+Math.abs(px[0][i+1]-px[1][i+1])
              +Math.abs(px[0][i+2]-px[1][i+2]);
            n+=3;
          }
        worst=Math.max(worst,d/n);sum+=d;
      }
      return (worst<18&&sum/(w*h*3)<5)?uri:'';
    }).catch(function(){return '';});
  }
  function pdfBlob(cv,type,q){
    return new Promise(function(res){cv.toBlob(res,type,q);}).then(function(b){
      return b?readAsDataURL(b):'';
    });
  }
  /* pixels: a PNG, or a JPEG where that is a good deal smaller (a scan, a
     photograph) */
  function pdfPixels(cv){
    return pdfBlob(cv,'image/png').then(function(png){
      if(png&&png.length<500000) return png;
      return pdfBlob(cv,'image/jpeg',0.92).then(function(jpg){
        return (jpg&&(!png||jpg.length<png.length*0.6))?jpg:png;
      });
    });
  }
  /* a page's size as one of ours: a preset when it is one, its own when it
     is not, and scaled as a whole into the sizes a page may be */
  function pdfMm(pt){
    var w=pt[0]*25.4/72,h=pt[1]*25.4/72,k=1;
    if(Math.min(w,h)<PAGE_OWN_MIN) k=PAGE_OWN_MIN/Math.min(w,h);
    if(Math.max(w,h)*k>PAGE_OWN_MAX) k=PAGE_OWN_MAX/Math.max(w,h);
    return [w*k,h*k];
  }
  function pdfPageId(pt){
    var mm=pdfMm(pt),near=PAGE_PRESETS.filter(function(p){
      return Math.abs(p.mm[0]-mm[0])<1&&Math.abs(p.mm[1]-mm[1])<1;})[0];
    return near?near.id:pageOwnId(mm[0],mm[1]);
  }
  function pdfSizeSay(pt){
    var mm=pdfMm(pt),near=pageById(pdfPageId(pt));
    return Math.round(mm[0])+' \u00d7 '+Math.round(mm[1])+' mm'
      +(near.own?'':', '+near.label);
  }
  /* a page's picture inside a box of a page (percent of it), kept in shape,
     in the middle */
  function pdfIn(p,pgMm,box){
    var bw=box.w/100*pgMm[0],bh=box.h/100*pgMm[1],
      k=Math.min(bw/p.pt[0],bh/p.pt[1]),
      w=p.pt[0]*k/pgMm[0]*100,h=p.pt[1]*k/pgMm[1]*100;
    /* a hair of a page's own size is the whole page */
    if(Math.abs(w-100)<0.25&&Math.abs(h-100)<0.25){w=100;h=100;}
    function r(v){return Math.round(v*1000)/1000;}
    return {k:'image',x:r(box.x+(box.w-w)/2),y:r(box.y+(box.h-h)/2),w:r(w),h:r(h),
      src:p.src,lockar:1};
  }
  function pdfDress(a,p,file){
    a.name=pdfName(p,file);
    a.alt=p.words||a.name;
    a.fname=file+(p.many?', page '+p.n:'');
    return a;
  }
  function pdfSlide(p,file,pageId,own){
    var s={layout:'blank',panes:[],bg:'#ffffff',annots:[]};
    if(own) s.page=own;
    s.annots.push(pdfDress(pdfIn(p,pageById(own||pageId).mm,
      {x:0,y:0,w:100,h:100}),p,file));
    return s;
  }
  /* ---- where they go ---- */
  function pdfStem(name){
    return String(name||'').replace(/\.pdf$/i,'').trim()||'PDF';}
  function pdfPut(pages,o){
    var n=pages.length;
    if(!n) return;
    var word=n+' page'+(n===1?'':'s')+' of \u201c'+o.file+'\u201d';
    pages.forEach(function(p){p.many=o.total>1;});
    if(o.to==='new'){
      var id=o.size?pdfPageId(pages[0].pt):'16x9';
      var pr={name:pdfStem(o.file),page:id,slides:pages.map(function(p){
        var own=o.size?pdfPageId(p.pt):'';
        return pdfSlide(p,o.file,id,own&&own!==id?own:'');
      })};
      if(id==='16x9') delete pr.page;
      return Promise.resolve(importDeckTextAsk(JSON.stringify(
        {presentations:[pr]}))).then(function(got){
        if(!got) return;
        bindFile(pres.name,null);
        fileName=pr.name+'.junoview.html';
        if(canPickFile) setTarget('file');
        toast(word+(n===1?' is':' are')+' a new presentation',6000);
      });
    }
    if(o.to==='slides'){
      histSettle();
      var at=Math.min(cur,pres.slides.length-1),first=-1;
      pages.forEach(function(p){
        var base=(pres.page||'16x9'),own=o.size?pdfPageId(p.pt):'';
        var put=slideCopyAt(pdfSlide(p,o.file,base,own&&own!==base?own:''),at);
        if(put<0) return;
        if(first<0) first=put;
        at=put;
      });
      if(first<0) return;
      cur=first;activePane=-1;selAnnot=null;selSet=[];
      normSections();markDirty();refresh();
      toast(word+(n===1?' is a slide':' are slides')+' after the slide you '
        +'were on. Ctrl+Z takes the slide'+(n===1?'':'s')+' out again',7000);
      return;
    }
    if(o.to==='text'){pdfToText(pages,o.file);toast(word+' put in the text',5000);return;}
    pdfHere(pages,o.file);
    toast(word+(n===1?' is a picture':' are pictures')+' here',5000);
  }
  /* pictures on this slide, or this board: one in the middle, several in
     rows; a board's are as large as a page of it, beside what is in view */
  function pdfHere(pages,file){
    var s=pres.slides[cur];
    if(!s) return;
    histSettle();
    var n=pages.length,board=isStarboard(),pg=pageOf(s),idx=[];
    var cols=board?Math.min(4,n):n<2?1:n<5?2:n<10?3:4,
      rows=Math.ceil(n/cols),gap=board?6:2;
    var area=board?{x:8,y:8,w:cols*46,h:0}:n<2?{x:12,y:12,w:76,h:76}
      :{x:5,y:5,w:90,h:90};
    var cw=board?40:(area.w-(cols-1)*gap)/cols,
      ch=board?40:(area.h-(rows-1)*gap)/rows;
    if(board&&typeof sbViewRect==='function'){
      var v=sbViewRect();
      if(v&&isFinite(v.x)&&isFinite(v.w)){area.x=v.x+v.w/2-cols*23;area.y=v.y+v.h*0.12;}
    }
    s.annots=s.annots||[];
    pages.forEach(function(p,i){
      var c=i%cols,r=Math.floor(i/cols);
      var a=pdfDress(pdfIn(p,pg.mm,{x:area.x+c*(cw+gap),y:area.y+r*(ch+gap),
        w:cw,h:ch}),p,file);
      s.annots.push(a);idx.push(s.annots.length-1);
    });
    markDirty();setTool('select');
    var l=stage.querySelector('.annot-layer');
    if(l){renderAnnots(l,s);selectMany(l,idx);}
    if(typeof renderFilm==='function') renderFilm();
  }
  /* a logbook: each in line with the words, as wide as the column (or as
     tall as a page), after the line the caret is on */
  function pdfToText(pages,file){
    var s=pres.slides[cur],key=lbLiveKey(),pg=pageOf(s),m=lbMarg();
    var colW=pg.mm[0]-m.l-m.r,colH=(pg.mm[1]-m.t-m.b)*0.97;
    histSettle();
    var list=pages.map(function(p){
      var k=Math.min(colW/p.pt[0],colH/p.pt[1]);
      var a=pdfDress({k:'image',x:m.l/pg.mm[0]*100,y:m.t/pg.mm[1]*100,
        w:p.pt[0]*k/pg.mm[0]*100,h:p.pt[1]*k/pg.mm[1]*100,src:p.src,lockar:1,
        wrap:'inline'},p,file);
      s.annots.push(a);
      return a;
    });
    ensureOids(s);
    var at=(lbLastCaret&&lbLastCaret.pres===pres&&lbLastCaret.key===key)
      ?lbLastCaret.i+1:1e6;
    var ps=lbObjWords(key);
    at=Math.min(at,ps.length);
    /* not inside a table: after it */
    while(at<ps.length&&ps[at]&&ps[at].tbl&&ps[at-1]&&ps[at-1].tbl===ps[at].tbl) at++;
    ps.splice.apply(ps,[at,0].concat(list.map(function(a){
      return paraNew({obj:a.oid,al:'c',sa:8},'\u200b');})));
    if(at+list.length>=ps.length) ps.push(paraNew({},''));
    lbSecStore(key,ps);
    markDirty();lbRerender();lbSettleSoon(0);
    /* the pages they flow on to have their thumbnails once they are there */
    setTimeout(function(){
      if(typeof renderFilm==='function') renderFilm();},600);
  }
  /* ---- the window ----
     Its pages as pictures, each drawn as it is scrolled to; a click takes a
     page in or out, Shift and a click every page between, and the pages can
     be typed ("1-5, 8"). Under them, where they go and what size the slides
     are. Drawing them says how far it is, and stops when told. */
  var pdfUI=null,pdfNow=null,pdfReal=null;
  var PDF_TO={slides:'New slides after this one',here:'Pictures on this slide',
    text:'Pictures in the text',board:'Pictures on this board',
    'new':'A new presentation'};
  function pdfTargets(){
    var o=[];
    var on=!deckEl.hidden&&mode==='edit'&&!!(pres&&pres.slides&&pres.slides[cur])
      &&!$('#deck-folder')&&!(typeof projPageKey!=='undefined'&&projPageKey);
    if(on&&isLogbook()) o.push('text');
    else if(on&&isStarboard()) o.push('here');
    else if(on&&!isNotesPage()&&!presKind(pres)){o.push('slides');o.push('here');}
    o.push('new');
    return o;
  }
  function pdfEl(tag,cls,txt){
    var e=document.createElement(tag);
    if(cls) e.className=cls;
    if(txt!=null) e.textContent=txt;
    if(tag==='button') e.type='button';
    return e;
  }
  function pdfBuild(){
    if(pdfUI) return pdfUI;
    var u={},d=pdfEl('div','aa-dlg');
    d.id='pdfin-dlg';d.hidden=true;
    d.setAttribute('role','dialog');d.setAttribute('aria-label','Pages of a PDF');
    u.d=d;
    var box=pdfEl('div','aa-box pdf-box'),head=pdfEl('div','aa-head');
    u.title=pdfEl('span','eq-t','Pages of a PDF');
    var x=pdfEl('button','dbtn dc-icon');
    x.innerHTML=bic('exit');x.title='Cancel (Esc)';x.setAttribute('aria-label','Cancel');
    x.addEventListener('click',pdfLeave);
    head.appendChild(u.title);head.appendChild(pdfEl('span','deck-spring'));
    head.appendChild(x);
    u.bar=pdfEl('div','pdf-bar');
    var rl=pdfEl('label','pdf-range');
    rl.appendChild(pdfEl('span','','Pages'));
    u.range=pdfEl('input','ask-in');
    u.range.type='text';u.range.spellcheck=false;
    u.range.title='The pages to bring in, such as 1-5, 8';
    /* chosen as they are typed (Enter is the window's: it inserts them), and
       said back plainly when the field is left */
    u.range.addEventListener('input',function(){
      pdfPick(pdfRange(u.range.value));});
    u.range.addEventListener('blur',function(){if(pdfNow) pdfMark();});
    rl.appendChild(u.range);u.bar.appendChild(rl);
    [['All','Every page',function(){pdfPick(pdfAll());}],
     ['None','No page',function(){pdfPick([]);}]].forEach(function(b){
      var e=pdfEl('button','dbtn rbn-sm',b[0]);
      e.title=b[1];e.addEventListener('click',b[2]);
      u.bar.appendChild(e);
    });
    u.count=pdfEl('span','pdf-count');u.bar.appendChild(u.count);
    u.grid=pdfEl('div','pdf-grid');
    u.grid.setAttribute('role','group');u.grid.setAttribute('aria-label','Pages');
    u.say=pdfEl('div','pdf-say');u.say.setAttribute('aria-live','polite');
    u.prog=pdfEl('progress','pdf-prog');u.prog.hidden=true;
    u.opts=pdfEl('div','pdf-opts');
    u.to=pdfEl('select','rbn-sel');u.to.setAttribute('aria-label','Put the pages');
    u.to.addEventListener('change',pdfOpts);
    var tl=pdfEl('label','pdf-opt');
    tl.appendChild(pdfEl('span','','Put the pages in'));tl.appendChild(u.to);
    u.szl=pdfEl('label','pdf-opt pdf-check');
    u.sz=pdfEl('input');u.sz.type='checkbox';
    u.szw=pdfEl('span');
    u.szl.appendChild(u.sz);u.szl.appendChild(u.szw);
    u.opts.appendChild(tl);u.opts.appendChild(u.szl);
    var foot=pdfEl('div','aa-foot');
    foot.appendChild(pdfEl('span','deck-spring'));
    u.no=pdfEl('button','dbtn','Cancel');
    u.no.setAttribute('data-dlg-cancel','1');
    u.no.addEventListener('click',function(){
      if(pdfNow&&pdfNow.run) pdfStop(); else pdfLeave();});
    u.go=pdfEl('button','dbtn primary','Insert');
    u.go.addEventListener('click',pdfGo);
    foot.appendChild(u.no);foot.appendChild(u.go);
    [head,u.bar,u.grid,u.say,u.prog,u.opts,foot].forEach(function(e){
      box.appendChild(e);});
    d.appendChild(box);
    ($('#dgm-dlg')||deckEl).parentNode.appendChild(d);
    d.addEventListener('mousedown',function(e){
      if(e.target===d&&!(pdfNow&&pdfNow.run)) pdfLeave();});
    pdfUI=u;
    return u;
  }
  function pdfAll(){
    var o=[];
    for(var i=1;pdfNow&&i<=pdfNow.total;i++) o.push(i);
    return o;
  }
  /* "1-5, 8" as page numbers of this file, each once, in order; nothing is
     no page, and "all" is every one */
  function pdfRange(t){
    if(/^\s*all\s*$/i.test(String(t||''))) return pdfAll();
    var on={},top=pdfNow?pdfNow.total:0;
    cwSpans(t).forEach(function(p){
      for(var i=p[0];i<=Math.min(p[1],top);i++) on[i]=1;});
    return Object.keys(on).map(Number).sort(function(a,b){return a-b;});
  }
  function pdfRangeSay(list){
    if(!pdfNow||list.length===pdfNow.total) return 'all';
    return cwText(cwSpans(list.join(',')));
  }
  function pdfPick(list){
    var s=pdfNow; if(!s) return;
    s.pick={};
    list.forEach(function(n){s.pick[n]=1;});
    pdfMark();
  }
  function pdfPicked(){
    return Object.keys((pdfNow||{}).pick||{}).map(Number).sort(function(a,b){
      return a-b;});
  }
  function pdfMark(){
    var u=pdfUI,s=pdfNow,list=pdfPicked();
    $$('.pdf-page',u.grid).forEach(function(b){
      var on=!!s.pick[+b.getAttribute('data-n')];
      b.classList.toggle('on',on);b.setAttribute('aria-pressed',String(on));});
    if(document.activeElement!==u.range) u.range.value=pdfRangeSay(list);
    u.count.textContent=list.length+' of '+s.total+' page'
      +(s.total===1?'':'s')+' chosen';
    u.go.disabled=!list.length;
    u.go.textContent='Insert'+(list.length?' '+list.length+' page'
      +(list.length===1?'':'s'):'');
    pdfOpts();
  }
  function pdfOpts(){
    var u=pdfUI,s=pdfNow,to=u.to.value;
    if(!s||!s.pt) return;
    u.szl.hidden=!(to==='new'||to==='slides');
    u.szw.textContent=(to==='new'?'Make the slides the size of the pages ('
      :'Make these slides the size of the pages (')+pdfSizeSay(s.pt)+')';
    if(s.szFor!==to){
      s.szFor=to;
      /* a presentation made of the pages is their size; slides among others
         are theirs' */
      u.sz.checked=to==='new';
    }
  }
  function pdfSay(t,bad){
    var u=pdfUI;
    u.say.textContent=t||'';u.say.hidden=!t;
    u.say.classList.toggle('bad',!!bad);
  }
  function pdfShow(ready){
    var u=pdfUI;
    u.bar.hidden=u.grid.hidden=u.opts.hidden=!ready;
    u.go.hidden=!ready;
  }
  /* a .pdf the browser holds: picked, dropped or fetched. `to` is where its
     door puts pages, when it says. */
  function pdfImport(file,to){
    if(!file) return Promise.resolve(false);
    var u=pdfBuild();
    if(pdfNow) pdfEnd();
    askHost(u.d);   /* Home and a notebook hide the editor, which holds it */
    var s=pdfNow={file:String(file.name||'PDF').replace(/^.*[\\\/]/,''),pick:{},
      total:0,to:to||''};
    u.title.textContent='Pages of \u201c'+s.file+'\u201d';
    u.grid.innerHTML='';
    pdfShow(false);
    pdfNoSay();
    u.prog.hidden=true;
    pdfSay('Reading \u201c'+s.file+'\u201d');
    u.d.hidden=false;
    /* shapes and letters drawn from now on remember themselves */
    if(!pdfReal){
      pdfReal=window.Path2D;
      window.Path2D=pdfPathClass(pdfReal);
    }
    return file.arrayBuffer().then(function(buf){
      return pdfLoad().then(function(L){
        if(pdfNow!==s) return null;
        return pdfOpen(L,new Uint8Array(buf),pdfAsk);
      },function(){
        throw {say:'pdf.js, which reads PDFs, could not be loaded. The library '
          +'comes from the internet the first time a PDF is opened. Try again '
          +'with a connection.'};
      });
    }).then(function(got){
      if(!got) return false;
      if(pdfNow!==s){got.close();return false;}
      s.doc=got.doc;s.close=got.close;s.total=got.doc.numPages;
      return got.doc.getPage(1).then(function(p){
        var v=p.getViewport({scale:1});
        s.pt=[v.width,v.height];
        pdfReady(s);
        return true;
      });
    }).catch(function(e){
      if(pdfNow!==s) return false;
      var t=(e&&e.say)||(e&&e.name==='InvalidPDFException'
        ?'\u201c'+s.file+'\u201d could not be read as a PDF.'
        :'\u201c'+s.file+'\u201d could not be read: '+((e&&e.message)||e));
      pdfSay(t,true);
      return false;
    });
  }
  function pdfAsk(wrong){
    return new Promise(function(res){
      askText({title:'This PDF has a password',
        rows:[{k:'p',label:wrong?'That was not the password. Password':'Password',
          type:'password',value:''}],ok:'Open'},function(v){
        res(v&&v.p?String(v.p):'');});
    });
  }
  function pdfReady(s){
    var u=pdfUI,have=pdfTargets();
    u.to.innerHTML='';
    have.forEach(function(k){
      var o=document.createElement('option');
      o.value=k;
      o.textContent=k==='here'&&isStarboard()?PDF_TO.board:PDF_TO[k];
      u.to.appendChild(o);
    });
    u.to.value=have.indexOf(s.to)>=0?s.to:have[0];
    pdfSay('');
    pdfShow(true);
    /* a button a page, the size of the first; drawn when it is in view */
    var ar=s.pt[1]/s.pt[0],f=document.createDocumentFragment();
    for(var i=1;i<=s.total;i++){
      var b=pdfEl('button','pdf-page');
      b.setAttribute('data-n',i);
      b.title='Page '+i+'. Shift and a click takes every page between';
      var im=pdfEl('span','pdf-th');
      im.style.paddingTop=(ar*100).toFixed(2)+'%';
      b.appendChild(im);b.appendChild(pdfEl('span','pdf-n',String(i)));
      f.appendChild(b);
    }
    u.grid.appendChild(f);
    u.grid.scrollTop=0;
    u.grid.onclick=function(e){
      var b=e.target.closest&&e.target.closest('.pdf-page');
      if(!b||s.run) return;
      var n=+b.getAttribute('data-n'),on=!s.pick[n];
      var from=e.shiftKey&&s.last?s.last:n;
      for(var k=Math.min(from,n);k<=Math.max(from,n);k++){
        if(on) s.pick[k]=1; else delete s.pick[k];}
      s.last=n;
      pdfMark();
    };
    s.want=[];
    if('IntersectionObserver' in window){
      s.io=new IntersectionObserver(function(es){
        es.forEach(function(e){
          var n=+e.target.getAttribute('data-n'),i=s.want.indexOf(n);
          if(e.isIntersecting&&i<0) s.want.push(n);
          if(!e.isIntersecting&&i>=0) s.want.splice(i,1);
        });
        pdfThumbs(s);
      },{root:u.grid,rootMargin:'120px 0px'});
      $$('.pdf-page',u.grid).forEach(function(b){s.io.observe(b);});
    } else {s.want=pdfAll();pdfThumbs(s);}
    pdfPick(pdfAll());
    setTimeout(function(){try{u.go.focus();}catch(e){}},0);
  }
  /* the pictures in view, one at a time */
  function pdfThumbs(s){
    if(s.busy||s.run||pdfNow!==s||!s.want.length) return;
    var n=s.want.shift();
    var b=pdfUI.grid.querySelector('.pdf-page[data-n="'+n+'"] .pdf-th');
    if(!b||b.firstChild){pdfThumbs(s);return;}
    s.busy=s.doc.getPage(n).then(function(page){
      var v1=page.getViewport({scale:1}),v=page.getViewport({scale:320/v1.width});
      var cv=pdfCanvas(v.width,v.height);
      return page.render({canvas:cv,viewport:v}).promise.then(function(){
        if(pdfNow!==s) return;
        b.style.paddingTop=(v1.height/v1.width*100).toFixed(2)+'%';
        b.appendChild(cv);
      });
    }).catch(function(){}).then(function(){
      s.busy=null;
      /* let a press in between two */
      setTimeout(function(){pdfThumbs(s);},0);
    });
  }
  /* ---- drawing them ---- */
  function pdfGo(){
    var s=pdfNow,u=pdfUI,list=pdfPicked();
    if(!s||s.run||!list.length) return;
    var o={file:s.file,to:u.to.value,size:u.sz.checked,total:s.total};
    var run=s.run={stop:false},out=[],drawn=false;
    u.go.hidden=true;u.no.textContent='Stop';
    u.grid.inert=true;u.bar.inert=true;u.opts.inert=true;
    u.prog.hidden=false;u.prog.max=list.length;u.prog.value=0;
    function back(){
      s.run=null;
      u.go.hidden=false;pdfNoSay();
      u.grid.inert=false;u.bar.inert=false;u.opts.inert=false;
      u.prog.hidden=true;
    }
    function next(i){
      if(run.stop||pdfNow!==s) return Promise.reject({stop:1});
      if(i>=list.length) return Promise.resolve();
      pdfSay('Drawing page '+list[i]+(list.length>1?' ('+(i+1)+' of '
        +list.length+')':''));
      u.prog.value=i;
      return pdfPage(s.doc,list[i],run).then(function(p){
        out.push(p);
        return new Promise(function(r){setTimeout(r,0);});
      }).then(function(){return next(i+1);});
    }
    Promise.resolve(s.busy).then(function(){return next(0);}).then(function(){
      back();
      drawn=true;
      pdfClose();
      return pdfPut(out,o);
    }).catch(function(e){
      if(drawn) toast('The pages of \u201c'+o.file+'\u201d could not be put '
        +'in: '+((e&&e.message)||e),8000);
      if(pdfNow!==s) return;
      back();
      if(run.stop||(e&&(e.stop||e.name==='RenderingCancelledException')))
        pdfSay('Stopped: no page was put in.');
      else pdfSay('Page '+list[out.length]+' could not be drawn: '
        +((e&&e.message)||e),true);
      pdfThumbs(s);
    }).then(function(){if(drawn) pdfAfter();});
  }
  function pdfStop(){
    var s=pdfNow;
    if(!s||!s.run) return;
    s.run.stop=true;
    if(s.run.task) try{s.run.task.cancel();}catch(e){}
  }
  /* the other PDFs of one drop, each after the one before */
  var pdfNext=[];
  function pdfNoSay(){
    pdfUI.no.textContent=pdfNext.length?'Skip':'Cancel';
  }
  function pdfAfter(){
    var f=pdfNext.shift();
    if(f) setTimeout(function(){pdfImport(f);},0);
  }
  function pdfLeave(){pdfClose();pdfAfter();}
  function pdfEnd(){
    var s=pdfNow;
    if(!s) return;
    if(s.run) pdfStop();
    pdfNow=null;
    if(s.io) s.io.disconnect();
    if(s.close) s.close();
    if(pdfReal){window.Path2D=pdfReal;pdfReal=null;}
  }
  function pdfClose(){
    if(!pdfUI) return;
    pdfUI.d.hidden=true;
    pdfEnd();
    pdfUI.grid.innerHTML='';
  }
  /* ---- the doors: File, the Image pop-up, the lists of presentations,
     a drop, and a path or an address typed ---- */
  function openPdfFile(to){
    var go=function(f){if(f) pdfImport(f,typeof to==='string'?to:'');};
    if(window.showOpenFilePicker){
      window.showOpenFilePicker({types:[{description:'PDF',
        accept:{'application/pdf':['.pdf']}}],multiple:false}).then(function(hs){
        if(hs&&hs[0]) return hs[0].getFile().then(go);
      }).catch(function(){});
      return;
    }
    var fi=document.getElementById('pdffile');
    if(fi){fi._to=typeof to==='string'?to:'';fi.click();}
  }
  function pdfInBoot(){
    var fi=document.getElementById('pdffile');
    if(fi) fi.addEventListener('change',function(){
      var f=this.files&&this.files[0],to=this._to||'';
      this.value='';
      if(f) pdfImport(f,to);
    });
    var mi=$('#mi-pdfin');
    if(mi) mi.addEventListener('click',function(){
      var m=mi.closest('.dc-menu');if(m&&typeof overlayHide==='function') overlayHide(m);
      openPdfFile();
    });
    window.SemApp.deckImportPdf=function(f){   /* one, or several */
      pdfNext=[].concat(f||[]);
      return pdfImport(pdfNext.shift());
    };
    window.SemApp.deckOpenPdf=openPdfFile;
    window.SemDeckPdf={page:pdfPage,now:function(){return pdfNow;}};
  }
