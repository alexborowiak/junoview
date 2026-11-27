/* 53-web-page.js: a live web page on a slide.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- A live web page on a slide ----
     An object of kind `web` carries a URL and is drawn as a sandboxed
     iframe: live in the show and in an exported page, and covered by a
     label while editing so the box can be picked up and moved (an iframe
     eats the pointer). Only http(s) addresses are accepted, since a deck is
     a document handed to people and the address is the only thing of the
     page that is stored. The sandbox lets the page run and talk to its own
     origin and nothing else: it cannot navigate this window or open one
     without asking.

     PowerPoint has no shape for a live page, so the export says so and
     counts it, as it counts placed cells it cannot draw. */
  var WEB_SANDBOX='allow-scripts allow-same-origin allow-forms allow-popups '
    +'allow-popups-to-escape-sandbox';
  function webUrlOk(u){
    return /^https?:\/\/[^\s]+$/i.test(String(u||'').trim());
  }
  function webHost(u){
    var m=String(u||'').match(/^https?:\/\/([^\/?#]+)/i);
    return m?m[1]:String(u||'');
  }
  /* the editor's own question: cb(url) once it is a good one */
  function askWebUrl(current,cb){
    askText({title:current?'The page\u2019s address':'A live web page',
      label:'Web address',value:current||'https://',
      ok:current?'Change it':'Place it',select:!current},function(u){
      if(u==null) return;
      u=String(u).trim();
      if(!webUrlOk(u)){toast('That is not an http or https address');return;}
      cb(u);
    });
  }
  /* ---- The page's zoom, a picture of it, and whether it will show ----
     `a.wz` is the page's own zoom, 25 to 300 (%): the frame is drawn that
     much smaller or larger and scaled back to the box, so a wide page fits
     a small box as it does with the browser's own zoom. `a.snap` is a
     picture of the page, kept in the deck, taken from the screen (the
     browser asks which tab may be shared) or from a picture file. It stands
     in for the live page where a live page cannot be: offline, in a printed
     page or PDF, in a Story picture, and in the .pptx, which has no shape
     for a live page. A warning is shown when a site refuses to be
     framed. */
  function webZoomOf(a){
    var z=+(a&&a.wz);
    return (isFinite(z)&&z>0)?Math.max(25,Math.min(300,Math.round(z))):100;
  }
  /* where the kept picture stands in for the page */
  function webUseSnap(a){
    if(!a||!a.snap) return false;
    if(typeof printAll!=='undefined'&&printAll) return true;
    if(typeof storyPaint!=='undefined'&&storyPaint) return true;
    return typeof navigator!=='undefined'&&navigator.onLine===false;
  }
  /* the live frame at its zoom */
  function webFrameZoom(ifr,a){
    var z=webZoomOf(a);
    if(z===100) return;
    ifr.style.width=(10000/z)+'%';ifr.style.height=(10000/z)+'%';
    ifr.style.transform='scale('+(z/100)+')';
    ifr.style.transformOrigin='0 0';
  }
  /* ---- does the site let itself be shown inside another page? Asked of
     the app's server (it reads the answer's headers, never the page);
     the web build has no server to ask, and says nothing. The answer is
     kept for the session, by address. */
  var webFrameSaid={};
  function webFrameCheck(url,cb){
    if(!webUrlOk(url)) return;
    if(webFrameSaid[url]){if(cb) cb(webFrameSaid[url]);return;}
    if(!window.APP||typeof APP.api!=='function'||APP.web) return;
    APP.api('/api/framecheck',{url:url}).then(function(j){
      if(!j||j.error) return;
      webFrameSaid[url]=j;
      if(cb) cb(j);
    }).catch(function(){});
  }
  function webFrameWarn(url){
    webFrameCheck(url,function(j){
      if(!j.refuses) return;
      toast(webHost(url)+' refuses to be shown inside another page ('
        +j.why+'), so the box will stay blank. Keep a picture of it '
        +'instead: Object \u203a Web page \u203a Take a picture',9000);
    });
  }
  /* the box as a picture: the page as it is on the screen, cut to the
     box. The browser asks which tab to share; this one is offered. */
  function webSnapTake(idx){
    var s=pres.slides[cur],a=s&&(s.annots||[])[idx];
    if(!a||a.k!=='web') return;
    var md=navigator.mediaDevices;
    if(!md||!md.getDisplayMedia){
      toast('This browser cannot take a picture of a page \u2014 use From '
        +'a picture file');return;
    }
    var stream=null;
    md.getDisplayMedia({video:{displaySurface:'browser'},audio:false,
      preferCurrentTab:true,selfBrowserSurface:'include'}).then(function(st){
      stream=st;
      var v=document.createElement('video');
      v.muted=true;v.playsInline=true;v.srcObject=st;
      deckEl.classList.add('web-snapping');
      return v.play().then(function(){
        return new Promise(function(ok){setTimeout(function(){ok(v);},450);});
      });
    }).then(function(v){
      var el=stage.querySelector('.an-item[data-idx="'+idx+'"]');
      if(!el) throw new Error('the box is not on the screen');
      var r=el.getBoundingClientRect();
      var sx=v.videoWidth/window.innerWidth,sy=v.videoHeight/window.innerHeight;
      var W=Math.max(1,Math.round(r.width*sx)),H=Math.max(1,Math.round(r.height*sy));
      var scale=Math.min(1,1600/Math.max(W,H));
      var cv=document.createElement('canvas');
      cv.width=Math.round(W*scale);cv.height=Math.round(H*scale);
      cv.getContext('2d').drawImage(v,r.left*sx,r.top*sy,W,H,0,0,cv.width,cv.height);
      var src=cv.toDataURL('image/jpeg',0.86);
      fmtApply(function(x){if(x.k==='web'){x.snap=src;
        x.snapAt=new Date().toISOString().slice(0,10);}});
      toast('A picture of the page is kept \u2014 it stands in for the page '
        +'offline, in a PDF and in a .pptx');
    }).catch(function(err){
      if(err&&err.name!=='NotAllowedError'&&err.name!=='AbortError')
        toast('Could not take a picture of the page: '
          +((err&&err.message)||err));
    }).then(function(){
      deckEl.classList.remove('web-snapping');
      if(stream) stream.getTracks().forEach(function(t){t.stop();});
    });
  }
  function webSnapFile(){
    var inp=document.createElement('input');
    inp.type='file';inp.accept='image/*';
    inp.addEventListener('change',function(){
      var f=inp.files&&inp.files[0]; if(!f) return;
      readAsDataURL(f).then(function(src){
        var im=new Image();
        im.onload=function(){
          var small=shrinkImage(im,src,1600);
          fmtApply(function(x){if(x.k==='web'){x.snap=small;
            x.snapAt=new Date().toISOString().slice(0,10);}});
        };
        im.src=src;
      }).catch(function(){});
    });
    inp.click();
  }
  /* the Web page menu: the zoom, the picture, and what the site says */
  function webMenu(btn){
    var s=pres.slides[cur],a=annotByIdx(s,selAnnot);
    if(!a||a.k!=='web') return;
    var m=$('#web-menu');
    if(!m){
      m=document.createElement('div');m.id='web-menu';
      m.className='sh-menu vw-menu web-menu';
      deckEl.appendChild(m);overlayHide(m);
    }
    m.innerHTML='';
    menuHead(m,'the page\u2019s zoom');
    var zr=document.createElement('div');zr.className='web-zoomrow';
    function zb(label,ic,d,tip){
      var b=document.createElement('button');
      b.type='button';b.className='dbtn';b.innerHTML=bic(ic)+' '+label;
      b.title=tip;
      b.addEventListener('click',function(e){
        e.stopPropagation();
        var z=webZoomOf(a);
        var nz=(d===0)?100:Math.max(25,Math.min(300,z+d));
        fmtApply(function(x){if(x.k==='web'){
          if(nz===100) delete x.wz; else x.wz=nz;}});
        webMenu(btn);
      });
      zr.appendChild(b);
    }
    zb('Smaller','minus',-10,'Show more of the page in the box');
    var zv=document.createElement('span');zv.className='web-zoomval';
    zv.textContent=webZoomOf(a)+'%';zr.appendChild(zv);
    zb('Larger','plus',10,'Show the page larger in the box');
    zb('100%','reset',0,'The page at its own size');
    m.appendChild(zr);
    menuHead(m,'a picture of the page');
    function row(ic,label,tip,fn,dis){
      var b=document.createElement('button');
      b.type='button';b.className='dbtn vw-opt';
      b.innerHTML=ic+' '+label;b.title=tip;b.disabled=!!dis;
      b.addEventListener('click',function(e){
        e.stopPropagation();overlayHide(m);fn();});
      m.appendChild(b);
    }
    var idx=selAnnot;
    row(bic('image'),a.snap?'Take a new picture of it':'Take a picture of it',
      'The page as it is on the screen now, kept in the deck: it stands in '
      +'for the page offline, in a PDF and in a .pptx. Your browser asks '
      +'which tab to share \u2014 choose this one',function(){webSnapTake(idx);});
    row(bic('open'),'From a picture file','A screenshot or any picture, '
      +'kept as the page\u2019s picture',webSnapFile);
    row(bic('trash'),'Remove the picture','Keep the live page only',
      function(){fmtApply(function(x){if(x.k==='web'){delete x.snap;
        delete x.snapAt;}});},!a.snap);
    var say=document.createElement('div');say.className='web-say';
    say.textContent=a.snap?('A picture is kept'+(a.snapAt?' (taken '
      +a.snapAt+')':'')+'.'):'No picture yet: a PDF and a .pptx leave '
      +'the box out.';
    m.appendChild(say);
    var j=webFrameSaid[a.url];
    if(j&&j.refuses){
      var w=document.createElement('div');w.className='web-say web-warn';
      w.textContent=webHost(a.url)+' refuses to be shown inside another '
        +'page ('+j.why+'): the box stays blank. Keep a picture of it.';
      m.appendChild(w);
    } else webFrameCheck(a.url,function(j2){
      if(j2.refuses&&!m.hidden) webMenu(btn);});
    overlayShow(btn,m);floatMenu(btn,m);
  }
  function placeWebPage(url){
    var s=pres.slides[cur]; if(!s) return;
    s.annots=s.annots||[];
    var a={k:'web',x:10,y:16,w:80,h:70,url:url};
    s.annots.push(a);
    markDirty();
    var l=stage.querySelector('.annot-layer');
    if(l){renderAnnots(l,s);selectAnnot(l,s.annots.length-1);}
    if(typeof renderFilm==='function') renderFilm();
    toast('Web page placed');
    webFrameWarn(url);
  }
  function webBoot(){
    var et=$('#et-web');
    if(et) et.addEventListener('click',function(e){
      e.stopPropagation();
      askWebUrl('',function(u){placeWebPage(u);});
    });
    var fb=$('#fmt-weburl');
    if(fb) fb.addEventListener('click',function(e){
      e.stopPropagation();
      var s=pres.slides[cur],a=annotByIdx(s,selAnnot);
      if(!a||a.k!=='web') return;
      askWebUrl(a.url||'',function(u){
        if(u===a.url) return;
        fmtApply(function(x){if(x.k==='web') x.url=u;});
        webFrameWarn(u);
      });
    });
    var wp=$('#fmt-webpage');
    if(wp) wp.addEventListener('click',function(e){
      e.stopPropagation();
      var m=$('#web-menu');
      if(m&&!m.hidden){overlayHide(m);return;}
      webMenu(wp);
    });
  }
