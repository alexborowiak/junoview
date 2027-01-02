/* 60b-slide-picture.js: a slide as a picture, copied or saved as PNG or
   SVG files.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- A slide as a picture ----
     The slide goes on the clipboard as a PNG. The slide, the slides picked
     in the sorter, all of them or a typed range can be saved as PNG or SVG
     files: one file, or a .zip of several, since every export here is one
     download. A logbook's pages work the same way, and a board whole or as
     its starting view.

     The pages are the PDF's. buildPrintRoot draws them, so a picture never
     shows a slide a PDF would not. afterTypeset waits for the maths, the
     HTML boxes and the full-size originals, and spSettle for the rest:
     Plotly's figures drawn, and everything a picture cannot hold (a frame,
     a clip, a canvas, a picture that is only an address) put in as a
     picture of itself.

     The PNG is drawn by the browser from the same HTML and styles: an SVG
     image holding the page in a foreignObject (as 53d's hbSvgOf pictures an
     HTML box), drawn on a canvas one, two or three times the slide's own
     size. That gives the same engine, line breaks and colours, sharp at
     each size.
     The SVG (60c-slide-svg.js) is shapes and words of its own, for
     Inkscape, Illustrator and PowerPoint as much as for a browser. */
  var SP_KEY='jv-slide-picture';
  /* a browser's canvas: 16384 a side, and no more than half a gigabyte */
  var SP_SIDE=16384,SP_AREA=134217728;
  function spCfg(){
    var c=null;
    try{c=JSON.parse(localStorage.getItem(SP_KEY)||'null');}catch(e){}
    if(!c||typeof c!=='object') c={};
    return {as:c.as==='svg'?'svg':'png',
      k:[1,2,3].indexOf(+c.k)>=0?+c.k:2,
      clear:!!c.clear,board:c.board==='start'?'start':'all'};
  }
  function spCfgSet(p){
    var c=spCfg();
    Object.keys(p).forEach(function(k){c[k]=p[k];});
    try{localStorage.setItem(SP_KEY,JSON.stringify(c));}catch(e){}
    return c;
  }
  function spWord(){return isLogbook()?'page':'slide';}
  /* an export of slides the show leaves out has nothing in it */
  function spNone(){
    var w=spWord();
    toast('Those '+w+'s are hidden, or versions of another '+w,6000);
  }
  /* the slide on screen, a flip book on the page it shows */
  function spHere(i){
    var s=(pres.slides||[])[i];
    if(!s) return [];
    var bk=slideBook(s);
    return [{s:s,i:i,f:bk?(bk.at||0):null}];
  }
  /* the slides of `rg` (indices, null for every one) as an export has
     them, a flip book a page a figure */
  function spEnts(rg){
    var was=exportOnly;
    exportOnly=rg;
    try{return outputSlides();}finally{exportOnly=was;}
  }
  /* a page's own size in pixels, as buildPrintRoot sizes the sheet */
  function spPagePx(s,board){
    var p=isStarboard()?(board==='start'?sbStartPage():sbExportPage())
      :pageOf(s);
    if(p.id==='16x9') return [1280,720];
    return [Math.max(1,Math.round(p.mm[0]/25.4*96)),
      Math.max(1,Math.round(p.mm[1]/25.4*96))];
  }
  function spScale(w,h,k){
    return Math.min(k,SP_SIDE/Math.max(w,h),Math.sqrt(SP_AREA/(w*h)));
  }
  /* ---- the pages, built and settled ----------------------------------- */
  function spWithin(p,ms,v){
    return new Promise(function(res){
      var t=setTimeout(function(){res(v);},ms);
      Promise.resolve(p).then(function(x){clearTimeout(t);res(x);},
        function(){clearTimeout(t);res(v);});
    });
  }
  function spBuild(ents,board,links){
    var note={web:0,frame:0,img:0,clip:0};
    var root=onPaper(function(){
      return buildPrintRoot({ents:ents,noCrop:1,board:board,links:links});});
    root.classList.add('jv-pics');
    root._jvOf=pres;
    return new Promise(function(res){afterTypeset(root,res);})
      .then(asNow(function(){return spSettle(root,note);}))
      .then(function(){return {root:root,note:note,
        pages:[].slice.call(root.querySelectorAll(':scope>.print-page'))};},
      function(e){spDrop(root);throw e;});
  }
  function spDrop(root){if(root&&root.parentNode) root.remove();}
  /* the object an element of a page is part of: {s, a} */
  function spAnnotOf(el){
    var it=el.closest('.an-item[data-idx]'),pg=el.closest('.print-page');
    /* (its page's own presentation, whichever is open by now) */
    var of=(pg&&pg.parentNode&&pg.parentNode._jvOf)||pres;
    var s=pg&&of.slides[+pg.getAttribute('data-jv-s')];
    var a=s&&it?(s.annots||[])[+it.getAttribute('data-idx')]:null;
    return a?{s:s,a:a}:null;
  }
  /* `el` gives its place on the page to a picture of it */
  var SP_BOX=['position','left','top','right','bottom','width','height',
    'margin','display','objectFit','objectPosition','borderRadius','border',
    'transform','transformOrigin','zIndex','opacity','flex','alignSelf',
    'filter'];
  function spSwap(el,src,alt){
    if(!el.parentNode) return null;
    var cs=getComputedStyle(el),im=document.createElement('img');
    SP_BOX.forEach(function(k){im.style[k]=cs[k];});
    im.alt=alt||'';
    im.src=src;
    el.parentNode.replaceChild(im,el);
    return im;
  }
  function spLoad(url){
    return new Promise(function(res,rej){
      var im=new Image();
      im.onload=function(){res(im);};
      im.onerror=function(){rej(new Error('the picture could not be read'));};
      im.src=url;
    });
  }
  /* any image address as a PNG's, `w` by `h` at `k` to one */
  function spRaster(url,w,h,k){
    return spLoad(url).then(function(im){
      k=Math.min(k,4096/Math.max(w,h));
      var cv=document.createElement('canvas');
      cv.width=Math.max(1,Math.round(w*k));
      cv.height=Math.max(1,Math.round(h*k));
      cv.getContext('2d').drawImage(im,0,0,cv.width,cv.height);
      return cv.toDataURL('image/png');
    });
  }
  /* an HTML box, as the .pptx pictures one: what its scripts drew where
     they run, else its source with its page's own background */
  function spHtmlBox(f,note){
    var o=spAnnotOf(f);
    if(!o||o.a.k!=='html'){note.frame++;spBlank(f,'');return null;}
    var R=hbRefSize(o.a);
    function svg(x){return 'data:image/svg+xml;charset=utf-8,'
      +encodeURIComponent(x);}
    return hbSnap(o.a,o.s).then(function(x){
      var t=x?hbSvgOf(x.html,R):'';
      if(t&&hbPicOk(t)) return svg(t);
      return hbPageOf(o.a,o.s).then(function(pg){
        return hbPicUrl(o.a,o.s,pg);});
    }).then(function(u){
      if(!u) throw new Error('no picture');
      return spRaster(u,R.w,R.h,3);
    }).then(function(png){spSwap(f,png,o.a.alt||'');},
      function(){note.frame++;spBlank(f,'');});
  }
  /* what cannot be pictured keeps its place, with words where it has any */
  function spBlank(el,words){
    var cs=getComputedStyle(el),d=document.createElement('div');
    d.className='an-webempty';
    ['position','left','top','width','height'].forEach(function(k){
      d.style[k]=cs[k];});
    d.textContent=words;
    if(el.parentNode) el.parentNode.replaceChild(d,el);
  }
  function spClip(v,note){
    var o=spAnnotOf(v),a=(o&&o.a.k==='video')?o.a:null;
    return new Promise(function(res){
      var over=false;
      function frame(){
        try{
          if(v.videoWidth&&v.readyState>=2){
            var cv=document.createElement('canvas');
            cv.width=v.videoWidth;cv.height=v.videoHeight;
            cv.getContext('2d').drawImage(v,0,0);
            return cv.toDataURL('image/png');
          }
        }catch(e){}
        return '';
      }
      function fin(){
        if(over) return;
        over=true;
        var at=a?mediaTrimOf(a).s:0;
        var src=(v.tagName==='VIDEO'&&v.poster&&!at)?v.poster:'';
        if(!src&&v.tagName==='VIDEO') src=frame()||v.poster||'';
        if(!src){
          src=mediaTile(a||{audio:v.tagName==='AUDIO'});
          if(v.tagName==='VIDEO') note.clip++;
        }
        try{v.pause();}catch(e){}
        if(src) spSwap(v,src,(a&&a.alt)||'');
        res();
      }
      if(v.tagName!=='VIDEO'||v.readyState>=2||(v.poster&&!(a&&mediaTrimOf(a).s))){
        fin();return;}
      ['loadeddata','seeked','error'].forEach(function(k){
        v.addEventListener(k,function(){setTimeout(fin,60);});});
      v.preload='auto';
      try{v.load();}catch(e){}
      setTimeout(fin,4000);
    });
  }
  /* an address as a data: one, or '' */
  function spData(url){
    if(!url||/^data:/i.test(url)) return Promise.resolve(url||'');
    return spWithin(fetch(url).then(function(r){
      if(!r.ok) throw new Error(String(r.status));
      return r.blob();
    }).then(readAsDataURL),10000,'');
  }
  /* ---- A Plotly figure as a picture ----
     Drawn by Plotly from the figure's own numbers, as large as the figure
     is. Used for a .pptx and a Word file, and on a slide for a figure the
     graphics card draws (3D, and plots with thousands of points), whose
     copy has an empty canvas where its points were. */
  var plotStillOf=new Map();     /* the last few, by their size and numbers */
  function plotStillKey(d){
    var sv=d.querySelector('.main-svg'),ly={},w,h;
    try{ly=(JSON.parse(d.getAttribute('data-plotly')||'{}')||{}).layout||{};}
    catch(e){}
    w=+d.getAttribute('data-pw')||(sv&&+sv.getAttribute('width'))||+ly.width
      ||d.clientWidth||700;
    h=+d.getAttribute('data-ph')||(sv&&+sv.getAttribute('height'))||+ly.height
      ||d.clientHeight||450;
    return {w:w,h:h,k:w+'x'+h+':'+(d.getAttribute('data-plotly')||'')};
  }
  function plotStill(d){
    var z=plotStillKey(d),had=plotStillOf.get(z.k),sp=null,
      need=(window.SemApp||{}).ensurePlotly;
    if(had) return Promise.resolve(had);
    try{sp=JSON.parse(d.getAttribute('data-plotly')||'null');}catch(e){}
    if(!sp||!need) return Promise.resolve('');
    return spWithin(new Promise(function(res,rej){
      need(function(){
        if(!window.Plotly||!window.Plotly.toImage){rej(new Error('no Plotly'));return;}
        window.Plotly.toImage({data:sp.data||[],layout:sp.layout||{}},
          {format:'png',width:z.w,height:z.h,scale:3}).then(res,rej);
      });
    }),15000,'').then(function(u){
      if(u){
        plotStillOf.set(z.k,u);
        if(plotStillOf.size>24)
          plotStillOf.delete(plotStillOf.keys().next().value);
      }
      return u;
    });
  }
  function plotStillPut(d,u){
    var im=document.createElement('img');
    im.alt='';im.src=u;
    im.style.cssText='display:block;width:100%;height:100%;object-fit:contain;';
    d.textContent='';d.appendChild(im);
    d.removeAttribute('data-plotly');   /* it is drawn */
  }
  /* every copy in `root` that the graphics card drew */
  function plotGl(root){
    return Promise.all($$('.plot-fit[data-plotly]',root).map(function(d){
      if(!d.querySelector('canvas')) return null;
      var had=plotStillOf.get(plotStillKey(d).k);
      if(had){plotStillPut(d,had);return null;}
      return plotStill(d).then(function(u){
        if(u&&d.isConnected&&d.querySelector('canvas')) plotStillPut(d,u);});
    }));
  }
  /* the Plotly figure a frame's content is, where it is no picture */
  function plotIn(node){
    if(!node||node.querySelector('img')) return null;
    return $$('.plotly-embed[data-plotly]',node).filter(function(d){
      var p=d.closest('.figpage');
      return !p||p.classList.contains('current');})[0]||null;
  }
  function plotCellIn(o){
    var it=o&&o.ref?resolveRef(o.ref):null;
    return it?plotIn(framePart(it.ns,o.part)):null;
  }
  /* for an export, with its other pictures (pptxOriginals) */
  function plotPictures(out,jobs){
    function want(o){
      var d=o&&o.ref?plotCellIn(o):null;
      if(!d) return;
      var k='jvplot:'+d.getAttribute('data-plotly');
      if(out[k]!==undefined) return;
      out[k]=null;
      jobs.push(plotStill(d).then(function(u){if(u) out[k]=u;}));
    }
    (pres.slides||[]).forEach(function(s){
      (s.annots||[]).forEach(function(a){
        if(!a) return;
        if(a.k==='cell') want(a);
        else if(a.k==='flip') flipFrames(a).forEach(want);
      });
    });
  }
  function plotPicture(node,orig){
    var d=plotIn(node);
    return d?((orig||{})['jvplot:'+d.getAttribute('data-plotly')]||''):'';
  }
  /* Plotly draws its figures after the page is built: waited for, and one
     that uses the graphics card is asked of Plotly as a picture */
  function spPlots(root){
    var ps=$$('.plotly-embed[data-plotly]',root).filter(function(d){
      var p=d.closest('.figpage');
      return !p||p.classList.contains('current');});
    if(!ps.length) return Promise.resolve();
    return plotsDrawn(root,12000).then(function(){
      return Promise.all(ps.map(function(d){
        if(!window.Plotly||!window.Plotly.toImage||!d.querySelector('canvas'))
          return null;
        /* a kept copy of the drawn figure is only its markup, and a canvas
           copied is empty: drawn from the figure's own numbers, the size
           the figure is there */
        var fig=d._fullLayout?d:null,sv=d.querySelector('.main-svg');
        if(!fig) try{
          var sp=JSON.parse(d.getAttribute('data-plotly')||'null');
          if(sp) fig={data:sp.data||[],layout:sp.layout||{}};
        }catch(e){}
        if(!fig) return null;
        var w=(sv&&+sv.getAttribute('width'))||d.clientWidth||640;
        var h=(sv&&+sv.getAttribute('height'))||d.clientHeight||400;
        return spWithin(window.Plotly.toImage(fig,{format:'png',width:w,
          height:h,scale:3}),8000,'').then(function(u){
          if(!u) return;
          d.textContent='';
          var im=document.createElement('img');
          im.style.cssText=d.classList.contains('plot-fit')
            ?'display:block;width:100%;height:100%;object-fit:contain;'
            :'display:block;max-width:none;width:'+w+'px;height:'+h+'px;';
          im.src=u;d.appendChild(im);
        });
      }));
    });
  }
  function spSettle(root,note){
    return spPlots(root).then(function(){
      var jobs=[];
      $$('iframe',root).forEach(function(f){
        if(f.classList.contains('an-htmlframe')){
          var p=spHtmlBox(f,note);
          if(p) jobs.push(p);
          return;
        }
        var o=spAnnotOf(f);
        if(o&&o.a.k==='web'){note.web++;spBlank(f,webHost(o.a.url));}
        else{note.frame++;spBlank(f,'');}
      });
      $$('video,audio',root).forEach(function(v){jobs.push(spClip(v,note));});
      $$('canvas',root).forEach(function(c){
        var u='';
        try{u=c.width&&c.height?c.toDataURL('image/png'):'';}catch(e){}
        if(u) spSwap(c,u,''); else c.remove();
      });
      $$('object,embed',root).forEach(function(o){
        note.frame++;spBlank(o,'');});
      return spWithin(Promise.all(jobs),20000);
    }).then(function(){
      var jobs=[];
      $$('img',root).forEach(function(im){
        var u=im.getAttribute('src')||'';
        im.removeAttribute('srcset');im.removeAttribute('loading');
        if(!u||/^data:/i.test(u)) return;
        jobs.push(spData(im.src).then(function(d){
          if(d) im.src=d; else{note.img++;im.style.visibility='hidden';}}));
      });
      $$('image',root).forEach(function(im){
        var u=im.getAttribute('href')||im.getAttribute('xlink:href')||'';
        if(!u||/^data:/i.test(u)) return;
        jobs.push(spData(u).then(function(d){
          im.removeAttribute('xlink:href');
          if(d) im.setAttribute('href',d); else note.img++;}));
      });
      $$('*',root).forEach(function(el){
        if(el.ownerSVGElement) return;
        var b=getComputedStyle(el).backgroundImage;
        if(b.indexOf('url(')<0) return;
        var m=/url\("?((?!data:)[^")]+)"?\)/i.exec(b);
        if(!m) return;
        jobs.push(spData(m[1]).then(function(d){
          if(d) el.style.setProperty('background-image',
            b.replace(m[0],'url("'+d+'")'),'important');
          else note.img++;
        }));
      });
      return Promise.all(jobs);
    }).then(function(){
      var ims=$$('img',root);
      return spWithin(Promise.all(ims.map(function(im){
        return im.decode?im.decode().catch(function(){}):null;})),8000);
    }).then(function(){
      return spWithin(document.fonts&&document.fonts.ready,4000);
    });
  }
  /* ---- the PNG ---------------------------------------------------------- */
  /* the page's styles as one text, the faces of its equations inside. A
     sheet written rule by rule (Plotly's) has no text: its rules are read */
  function spCssText(){
    var els=$$('style,link[rel="stylesheet"]',document.head);
    return Promise.all(els.map(function(el){
      if(el.tagName==='STYLE'){
        var t=styleText(el);
        return Promise.resolve(String(t||'').trim()?t
          :(el.sheet?sheetRulesText(el.sheet):''));
      }
      return fetch(el.href).then(function(r){
        if(!r.ok) throw new Error(String(r.status));
        return r.text();
      }).catch(function(){return sheetRulesText(el.sheet);});
    })).then(function(parts){return inlineFontUrls(parts.join('\n'));})
      .then(function(fo){return spCssSplit(fo.css);});
  }
  /* Only the rules the page uses go in its picture. The app's styles are a
     megabyte, so the text is cut into its rules once (a rule keeps its own
     text, because what the browser writes back for a shorthand with a
     variable in it is not always what was read), and each page takes the
     rules with a selector that finds something on it. A @media is asked of
     this window and written open, since an image's own window is the
     picture. [{s: selectors, t: the rule}], or {k: rules}, or {t}. */
  function spCssSplit(css){
    css=String(css||'').replace(/\/\*[\s\S]*?\*\//g,'');
    var n=css.length;
    /* past a string, or a bracketed part, from `i` */
    function skip(i){
      var q=css.charAt(i);
      if(q==='"'||q==="'"){
        for(i++;i<n&&css.charAt(i)!==q;i++) if(css.charAt(i)==='\\') i++;
        return i;
      }
      return i;
    }
    function read(i,end){
      var out=[],from=i,par=0;
      while(i<end){
        var c=css.charAt(i);
        if(c==='"'||c==="'"){i=skip(i)+1;continue;}
        if(c==='(') par++;
        else if(c===')') par--;
        else if(c===';'&&par<=0){
          var st=css.slice(from,i).trim();
          if(/^@(layer|namespace)\b/.test(st)) out.push({t:st+';'});
          i++;from=i;continue;
        } else if(c==='{'&&par<=0){
          var head=css.slice(from,i).trim(),d=1,j=i+1;
          while(j<end&&d){
            var e=css.charAt(j);
            if(e==='"'||e==="'") j=skip(j);
            else if(e==='{') d++;
            else if(e==='}') d--;
            j++;
          }
          rule(out,head,i+1,j-1);
          i=j;from=i;par=0;continue;
        }
        i++;
      }
      return out;
    }
    function rule(out,head,a,b){
      var at=/^@([\w-]+)\s*([\s\S]*)$/.exec(head);
      if(!at){
        if(head) out.push({s:vgSplit(head),t:head+'{'+css.slice(a,b)+'}'});
        return;
      }
      var k=at[1].toLowerCase(),cond=at[2].trim();
      if(k==='media'){
        var on=false;
        try{on=window.matchMedia(cond).matches;}catch(e){}
        if(on) read(a,b).forEach(function(r){out.push(r);});
      } else if(k==='supports'||k==='layer'||k==='container'||k==='scope'){
        out.push({h:head,k:read(a,b)});
      } else if(k==='font-face'){
        /* an image loads nothing: a face not inside the text is no use */
        if(/url\(["']?data:/.test(css.slice(a,b)))
          out.push({t:head+'{'+css.slice(a,b)+'}'});
      } else if(k==='counter-style'||k==='property')
        out.push({t:head+'{'+css.slice(a,b)+'}'});
    }
    return read(0,n);
  }
  function spCssFor(page,rules){
    var root=page.parentNode,html=document.documentElement,body=document.body;
    function hits(s){
      if(/:(hover|focus|focus-visible|focus-within|active|target|visited)\b/
        .test(s.replace(/:not\([^)]*\)/g,''))) return false;
      s=s.replace(/::?(before|after|marker|placeholder|selection|first-line|first-letter|backdrop|cue|file-selector-button|-webkit-[\w-]+|-moz-[\w-]+)(\([^)]*\))?/g,'')
        .trim();
      if(!s||/[>+~\s]$/.test(s)) s+='*';
      try{
        return page.matches(s)||!!page.querySelector(s)||root.matches(s)
          ||html.matches(s)||body.matches(s);
      }catch(e){return true;}
    }
    return rules.map(function(r){
      if(r.k){
        var t=spCssFor(page,r.k);
        return t?r.h+'{'+t+'}':'';
      }
      return !r.s||r.s.some(hits)?r.t:'';
    }).filter(Boolean).join('\n');
  }
  /* what XML will not hold: control characters and half an emoji */
  function spXmlClean(t){
    return String(t).replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\ufffe\uffff]/g,'')
      .replace(/[\ud800-\udbff](?![\udc00-\udfff])/g,'\ufffd')
      .replace(/(^|[^\ud800-\udbff])[\udc00-\udfff]/g,'$1\ufffd');
  }
  function spAttrs(el){
    var o='';
    [].slice.call(el.attributes).forEach(function(at){
      if(at.name==='class'||at.name.indexOf('data-')===0)
        o+=' '+at.name+'="'+esc(at.value)+'"';
    });
    return o;
  }
  /* one page as an SVG image: the HTML itself, in a foreignObject.
     `only`: just that element of the page, the rest of it there and not
     drawn (60c pictures what no shape can say). */
  function spMarkup(page,css,o){
    var w=page.offsetWidth,h=page.offsetHeight;
    if(o.only) o.only.setAttribute('data-jv-only','1');
    var c=page.cloneNode(true);
    if(o.only) o.only.removeAttribute('data-jv-only');
    c.style.margin='0';
    if(o.clear) [c].concat($$('.slide',c)).forEach(function(n){
      n.style.setProperty('background','transparent','important');});
    var html=document.createElement('html'),body=document.createElement('body');
    [].slice.call(document.documentElement.attributes).forEach(function(at){
      if(at.name!=='style') html.setAttribute(at.name,at.value);});
    body.className=document.body.className;
    html.setAttribute('style','display:block;margin:0;padding:0;width:'+w
      +'px;height:'+h+'px;overflow:hidden;background:none!important;');
    body.setAttribute('style','display:block;margin:0!important;'
      +'padding:0!important;width:'+w+'px;height:'+h+'px;min-height:0!important;'
      +'overflow:hidden;background:none!important;');
    var st=document.createElement('style');
    st.textContent=spCssFor(page,css)+'\n*,*::before,*::after{animation:none!important;'
      +'transition:none!important;}'
      +(o.only?'.print-page,.print-page *{visibility:hidden!important;}'
        +'[data-jv-only],[data-jv-only] *{visibility:visible!important;}'
        +'[data-jv-hid][data-jv-hid]{visibility:hidden!important;}'
        +'[data-jv-self] *{visibility:hidden!important;}'
        +'[data-jv-up]{opacity:1!important;filter:none!important;'
        +'clip-path:none!important;mask:none!important;'
        +'mix-blend-mode:normal!important;}':'');
    var pr=document.createElement('div');
    pr.id='print-root';
    pr.setAttribute('style','position:relative!important;'
      +'left:0!important;top:0!important;width:'+w+'px!important;height:'+h
      +'px;margin:0;z-index:auto;');
    $$('style',page.parentNode).forEach(function(x){
      if(x.parentNode===page.parentNode) pr.appendChild(x.cloneNode(true));});
    pr.appendChild(c);
    body.appendChild(st);body.appendChild(pr);html.appendChild(body);
    hbXmlSafe(html);
    return spXmlClean('<svg xmlns="http://www.w3.org/2000/svg" width="'+w
      +'" height="'+h+'" viewBox="0 0 '+w+' '+h+'"'
      +spAttrs(document.documentElement)+'><foreignObject x="0" y="0" width="'
      +w+'" height="'+h+'">'+new XMLSerializer().serializeToString(html)
      +'</foreignObject></svg>');
  }
  function spDraw(page,css,o){
    var w=page.offsetWidth,h=page.offsetHeight,k=spScale(w,h,o.k||1);
    var r=o.crop||{x:0,y:0,w:w,h:h};
    return spLoad('data:image/svg+xml;charset=utf-8,'
      +encodeURIComponent(spMarkup(page,css,o))).then(function(im){
      return (im.decode?im.decode():Promise.resolve()).catch(function(){})
        .then(function(){
          var cv=document.createElement('canvas');
          cv.width=Math.max(1,Math.round(r.w*k));
          cv.height=Math.max(1,Math.round(r.h*k));
          var g=cv.getContext('2d');
          /* `fill`: under the page, for a picture kept with no see-through */
          if(o.fill){g.fillStyle=o.fill;g.fillRect(0,0,cv.width,cv.height);}
          g.drawImage(im,-r.x*k,-r.y*k,w*k,h*k);
          return {cv:cv,k:k};
        });
    });
  }
  function spPng(page,css,o){
    return spDraw(page,css,o).then(function(d){
      return new Promise(function(res,rej){
        d.cv.toBlob(function(b){
          if(b) res(b); else rej(new Error('the picture is too large'));
        },'image/png');
      }).then(function(b){return spDpi(b,96*d.k);});
    });
  }
  /* A picture says how big it is (its pHYs): a 2560-pixel picture of a
     slide is put into a document at the slide's size, and stays sharp. */
  function spDpi(blob,dpi){
    if(!(window.JunoPptx&&JunoPptx._crc32)) return Promise.resolve(blob);
    return blob.arrayBuffer().then(function(ab){
      var u=new Uint8Array(ab);
      if(u.length<57||u[12]!==73||u[13]!==72) return blob;   /* IHDR first */
      var ppm=Math.round(dpi/0.0254),c=new Uint8Array(21);
      function n4(at,v){c[at]=v>>>24&255;c[at+1]=v>>>16&255;
        c[at+2]=v>>>8&255;c[at+3]=v&255;}
      n4(0,9);c[4]=112;c[5]=72;c[6]=89;c[7]=115;       /* pHYs */
      n4(8,ppm);n4(12,ppm);c[16]=1;
      n4(17,JunoPptx._crc32(c.subarray(4,17)));
      return new Blob([u.subarray(0,33),c,u.subarray(33)],{type:'image/png'});
    }).catch(function(){return blob;});
  }
  /* ---- out of the door -------------------------------------------------- */
  function spNote(n){
    var t=[];
    if(n.web) t.push(n.web+' live web page'+(n.web===1?'':'s')
      +' drawn as the address');
    if(n.frame) t.push(n.frame+' embedded page'+(n.frame===1?'':'s')
      +' left blank');
    if(n.img) t.push(n.img+' picture'+(n.img===1?'':'s')
      +' on another site could not be read');
    if(n.clip) t.push(n.clip+' clip'+(n.clip===1?'':'s')
      +' drawn as a tile');
    return t.length?'. '+t.join('. '):'';
  }
  /* what a downloaded file is called, before its ending: the name as a
     computer can have it, so what is said of the file is what it is
     called. A browser changes a name it cannot write without a word. */
  function spBase(dflt){return spSafe(pres.name||dflt);}
  function spSafe(nm){
    return deviceSafe(String(nm||'presentation')
      .replace(/[\\/:*?"<>|\u0000-\u001f]+/g,'-').replace(/\s+/g,' ')
      .trim().replace(/^\./,'_').slice(0,80)||'presentation');
  }
  /* what one page's file is called, inside a .zip and out */
  function spFileName(e,ents,ext,inZip){
    if(isStarboard()) return spBase()+'.'+ext;
    var many=ents.filter(function(x){return x.i===e.i;});
    var w=spWord(),n=String(slideNo(e.i)),of=String(slideCount());
    if(inZip) while(n.length<of.length) n='0'+n;
    /* a version has its slide's number, and which version it is */
    if(slideIsAlt(e.i)) n+=' version '+(e.i-altRunOf(pres,e.i).at+1);
    if(many.length>1) n+='-'+(many.indexOf(e)+1);
    return inZip?(w.charAt(0).toUpperCase()+w.slice(1)+' '+n+'.'+ext)
      :(spBase()+' '+w+' '+n+'.'+ext);
  }
  var spBusy=false;
  /* the pictures themselves: [{name, blob}], and what could not be drawn.
     `o`: as, k, clear, board */
  function spMake(ents,o,says){
    var css=null;
    return spBuild(ents,o.board).then(asNow(function(b){
      var out=[],i=0,next=asNow(function(){
        if(i>=b.pages.length) return out;
        var e=ents[i],pg=b.pages[i];i++;
        if(says&&b.pages.length>1) says(i,b.pages.length);
        return (o.as==='svg'?spSvg(pg,css,o,b.note):spPng(pg,css,o))
          .then(function(x){out.push({e:e,blob:x});})
          /* the page answers between one picture and the next. A message,
             not a timer: in a tab that is not on screen a timer is a second */
          .then(function(){return new Promise(function(r){
            var mc=new MessageChannel();
            mc.port1.onmessage=function(){r();};mc.port2.postMessage(0);
          });})
          .then(next);
      });
      return spCssText().then(function(t){css=t;return next();})
        .then(function(r){spDrop(b.root);return {list:r,note:b.note};},
          function(err){spDrop(b.root);throw err;});
    }));
  }
  function spFail(err){
    spBusy=false;
    if(window.console&&console.error)
      console.error('Junoview: a slide could not be drawn as a picture',err);
    toast('The picture could not be made: '+((err&&err.message)||err),8000);
  }
  function spStart(){
    if(!pres||!(pres.slides||[]).length){toast('No slides to export yet');return false;}
    if(typeof liveNoCopy==='function'&&liveNoCopy()) return false;
    if(spBusy){toast('A picture is being made');return false;}
    flushTextEdits();
    return true;
  }
  /* Copy as a picture. The clipboard is written in the click (a browser
     allows nothing else), with a picture still to come. */
  function spCopy(i,o){
    if(!spStart()) return null;
    var cb=navigator.clipboard;
    if(!cb||!cb.write||typeof ClipboardItem==='undefined'){
      toast('This browser cannot copy pictures. Save it as a file instead',7000);
      return null;
    }
    o=o||spCfg();
    spBusy=true;
    var said=null;
    toast('Copying the '+(isStarboard()?'board':spWord())+' as a picture',20000);
    var p=spMake(spHere(isStarboard()?0:i),{as:'png',k:o.k,clear:o.clear,
      board:o.board}).then(function(r){said=r.note;return r.list[0].blob;});
    /* the newest copy wins: Paste gives this picture, not an object
       copied before */
    clipBuf=[];clipGrpMeta={};cellClip=null;slideClip=null;clipMarked=false;
    return cb.write([new ClipboardItem({'image/png':p})]).then(function(){
      spBusy=false;
      toast((isStarboard()?'Board':spWord()==='page'?'Page':'Slide')
        +' copied as a picture'+spNote(said||{}),said&&spNote(said)?9000:3600);
      return p;
    },function(err){
      /* the drawing's own failure is the one to name */
      return p.then(function(){
        spBusy=false;
        toast('The clipboard would not take the picture ('
          +((err&&err.message)||err)+'). Save the picture as a file instead',
          8000);
      },spFail);
    });
  }
  /* Save: one file, or a .zip of several */
  function spSave(ents,o){
    if(!spStart()) return Promise.resolve(null);
    if(!ents.length){
      spNone();
      return Promise.resolve(null);
    }
    spBusy=true;
    toast('Drawing the picture',60000);
    return spMake(ents,o,function(i,n){
      toast('Drawing picture '+i+' of '+n,60000);
    }).then(asNow(function(r){
      spBusy=false;
      var ext=o.as==='svg'?'svg':'png',name,blob;
      if(r.list.length===1){
        name=spFileName(r.list[0].e,ents,ext);blob=r.list[0].blob;
      } else {
        name=spBase()+' '+spWord()+'s.zip';
      }
      return (blob?Promise.resolve(blob):spZip(r.list,ents,ext))
        .then(function(b){
          pptxDownload(b,name);
          toast('Saved '+name+spNote(r.note),spNote(r.note)?10000:5000);
          return {name:name,blob:b,list:r.list,note:r.note};
        });
    })).catch(function(e){spFail(e);return null;});
  }
  function spZip(list,ents,ext){
    var z=new JunoPptx._zip();
    var names=list.map(function(x){return spFileName(x.e,ents,ext,true);});
    return list.reduce(function(p,x,i){
      return p.then(function(){return x.blob.arrayBuffer();})
        .then(function(ab){z.add(names[i],new Uint8Array(ab));});
    },Promise.resolve()).then(function(){return z.blob('application/zip');});
  }
  /* ---- the dialog --------------------------------------------------------
     Which slides, what kind of file, how large, and whether the slide's
     background is in the picture. `at` is the slide the dialog is about,
     `picked` the slides picked in the sorter. */
  var spNow=null;
  function spEl(id){return document.getElementById(id);}
  function spOpen(at,picked){
    var d=spEl('pic-dlg');
    if(!d||!pres||!(pres.slides||[]).length){toast('No slides to export yet');return;}
    if(typeof liveNoCopy==='function'&&liveNoCopy()) return;
    flushTextEdits();
    var i=(at==null)?cur:at,c=spCfg();
    picked=(picked||[]).filter(function(x){return pres.slides[x];});
    if(picked.length<2) picked=[];
    spNow={i:i,picked:picked};
    var board=isStarboard(),w=spWord(),W=w.charAt(0).toUpperCase()+w.slice(1);
    spEl('pic-dlg-t').textContent=board?'The board as a picture'
      :W+'s as pictures';
    spEl('pic-which').hidden=board;
    spEl('pic-board').hidden=!board;
    spEl('pic-which-t').textContent=W+'s';
    spEl('pic-this-t').textContent='This '+w+' ('+slideNo(i)+')';
    spEl('pic-all-t').textContent='Every '+w;
    spEl('pic-sel-row').hidden=!picked.length;
    spEl('pic-sel-t').textContent='The '+picked.length+' selected '+w+'s';
    spEl('pic-range-t').textContent='These '+w+'s';
    spTick('pic-this',!picked.length);spTick('pic-sel',!!picked.length);
    spTick('pic-all',false);spTick('pic-range',false);
    spEl('pic-range-in').value=String(slideNo(i));
    spTick('pic-b-all',c.board!=='start');spTick('pic-b-start',c.board==='start');
    spTick('pic-png',c.as==='png');spTick('pic-svg',c.as==='svg');
    spEl('pic-clear').checked=c.clear;
    spSync();
    d.hidden=false;
  }
  function spTick(id,on){var e=spEl(id);if(e) e.checked=!!on;}
  function spClose(){var d=spEl('pic-dlg');if(d) d.hidden=true;spNow=null;}
  function spBoardOf(){return spEl('pic-b-start').checked?'start':'all';}
  /* the sizes in pixels, as the slide it is about comes out */
  function spSync(){
    if(!spNow) return;
    var svg=spEl('pic-svg').checked,c=spCfg();
    var px=spPagePx(pres.slides[spNow.i],spBoardOf());
    var sel=spEl('pic-size'),had=+sel.value||c.k;
    sel.textContent='';
    var seen={};
    [1,2,3].forEach(function(k){
      var kk=spScale(px[0],px[1],k),o=document.createElement('option');
      /* a size the browser's limit makes the same as a smaller one is not
         offered twice */
      var wh=Math.round(px[0]*kk)+'x'+Math.round(px[1]*kk);
      if(seen[wh]) return;
      seen[wh]=1;
      o.value=String(k);
      o.textContent=Math.round(px[0]*kk)+' \u00d7 '+Math.round(px[1]*kk)
        +' pixels'+(kk<k-0.001?' (the largest a browser can draw)'
          :k===1?' (the '+(isStarboard()?'board':spWord())+'\u2019s own size)'
          :k===2?' (twice)':' (three times)');
      sel.appendChild(o);
    });
    sel.value=String(had);
    if(sel.selectedIndex<0) sel.selectedIndex=sel.options.length-1;
    spEl('pic-size-row').hidden=svg;
    spEl('pic-svg-why').hidden=!svg;
    var one=isStarboard()||spEl('pic-this').checked;
    var cp=spEl('pic-copy');
    cp.hidden=svg||!one;
    spEl('pic-ok').innerHTML=bic('download')+' Save';
  }
  /* what the dialog asks for: {ents, o}, or null with the reason said */
  function spAsked(){
    var o=spCfgSet({as:spEl('pic-svg').checked?'svg':'png',
      k:+spEl('pic-size').value||2,clear:spEl('pic-clear').checked,
      board:isStarboard()?spBoardOf():spCfg().board});
    if(isStarboard()) return {ents:spHere(0),o:o};
    if(spEl('pic-this').checked){
      var s=pres.slides[spNow.i],all=spEnts([spNow.i]);
      /* a version or a hidden slide is in no export's list: it is here
         because it was asked for by name */
      return {ents:(all.length&&slideBook(s))?all:spHere(spNow.i),o:o};
    }
    /* the slides picked are the slides picked: a hidden one too */
    if(spEl('pic-sel').checked) return {ents:spNow.picked.reduce(function(l,x){
      var e=spEnts([x]);
      return l.concat(e.length?e:spHere(x));
    },[]),o:o};
    if(spEl('pic-all').checked) return {ents:spEnts(null),o:o};
    var rg=exportRangeParse(spEl('pic-range-in').value);
    if(rg===false){
      toast((spWord()==='page'?'Pages':'Slides')
        +' are numbers and ranges, like 2-6, 9',6000);
      try{spEl('pic-range-in').focus();}catch(e){}
      return null;
    }
    return {ents:spEnts(rg),o:o};
  }
  function spBoot(){
    var d=spEl('pic-dlg'); if(!d) return;
    d.addEventListener('click',function(e){
      e.stopPropagation();if(e.target===d) spClose();});
    d.addEventListener('mousedown',function(e){e.stopPropagation();});
    ['pic-close','pic-cancel'].forEach(function(id){
      var b=spEl(id);if(b) b.addEventListener('click',spClose);});
    $$('input[type=radio],select',d).forEach(function(n){
      n.addEventListener('change',spSync);});
    var ri=spEl('pic-range-in');
    /* a press in the box, or words typed in it, is choosing the range */
    ['focus','input'].forEach(function(k){
      ri.addEventListener(k,function(){spTick('pic-range',true);spSync();});});
    spEl('pic-range').addEventListener('change',function(){
      spSync();try{ri.focus();ri.select();}catch(e){}});
    spEl('pic-ok').addEventListener('click',function(){
      var a=spAsked(); if(!a) return;
      spClose();
      spSave(a.ents,a.o);
    });
    spEl('pic-copy').addEventListener('click',function(){
      var a=spAsked(); if(!a) return;
      var i=spNow.i;
      spClose();
      spCopy(i,a.o);
    });
    /* the doors: File, Home > As a picture, and the strip's own menu
       (55 openFilmMenu, 57k lbFilmMenu) */
    menuAction('#mi-pic',function(){spOpen();});
    menuAction('#mi-pic-copy',function(){spCopy(cur);});
    [['#hm-pic-copy',function(){spCopy(cur);}],
     ['#hm-pic-save',function(){spOpen();}],
     ['#sb-pic-copy',function(){spCopy(0);}],
     ['#sb-pic-save',function(){spOpen(0);}]].forEach(function(p){
      var b=$(p[0]);
      if(b) b.addEventListener('click',function(e){
        e.stopPropagation();
        var m=b.closest('.dc-menu');
        if(m) overlayHide(m);
        p[1]();
      });
    });
    wireMenuToggle('hm-picwrap','hm-pic','hm-pic-menu');
    wireMenuToggle('sb-picwrap','sb-pic','sb-pic-menu');
  }
  /* the strip's right-click rows, in either kind's menu */
  function spMenuRows(row,i){
    var w=spWord();
    row('Copy as a picture',function(){spCopy(i);},
      'Copy this '+w+' as a picture','image');
    row('Save as a picture',function(){
      /* over the sorter: the slides picked there */
      var p=(spEl('deck-overview')&&ovwPicks)?ovwPicks():[];
      if(typeof overviewClose==='function') overviewClose();
      spOpen(i,p.indexOf(i)>=0?p:[]);
    },'Save this '+w+', or several','download');
  }
  /* test hook: the blobs a save would write */
  window.SemDeckPicture=function(o){
    o=o||{};
    var c=spCfg(),ents=o.i!=null?spHere(o.i):spEnts(o.range||null);
    return spMake(ents,{as:o.as||'png',k:o.k||1,clear:!!o.clear,
      board:o.board||c.board}).then(function(r){
      return {blobs:r.list.map(function(x){return x.blob;}),note:r.note};});
  };
