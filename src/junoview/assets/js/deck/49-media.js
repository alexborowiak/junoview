  /* ================================================================
     49-media.js: native video and audio

     Part of the deck editor's single IIFE (see 00-page.js); it does not
     parse on its own.

     A clip is an item like a picture, `{k:'video', x,y,w,h, vkey, poster,
     dur, trim, audio, ctrl, auto, loop, mute}`, but its bytes never sit
     in `pres`, because a deck lives in localStorage between saves and one
     video would use the whole budget. They live under `vkey` in the same
     IndexedDB store as the picture originals (MEDIA is the session cache
     in front of it) and go into every self-contained save as `p.media`
     (embedAssets), as placed figures go in `p.emb`. A deck opened
     elsewhere absorbs them into its own store (normPres -> mediaAbsorb).
     The poster is a small JPEG on the item itself, so the strip, the
     overview and a PDF show the frame without touching the bytes.

     Playback uses <video>/<audio> from the deck's own element, with a
     blob: URL minted once per clip. Trim is enforced by the element's own
     clock. A re-render mid-slide (every build step rebuilds the layer)
     resumes from where the clip was. Nothing here runs at load time:
     mediaBoot() is called from the boot sequence. */

  /* ---- The media store ---- */
  /* vkey -> {src, mime, name}: this session's copy. Deliberately no
     initialiser: normPres absorbs a saved deck's `media` while the IIFE is
     still being evaluated (10-decks normalises the page's presentations at
     eval time), and a hoisted `var` is undefined until its own line runs.
     The store is made on first touch by mediaStore(), whichever part
     touches it first. */
  var MEDIA;
  function mediaStore(){return MEDIA||(MEDIA={});}
  var MEDIA_URL={};        /* vkey -> blob: URL, minted once */
  var MEDIA_CAP=200*1024*1024;      /* refused above this */
  var MEDIA_WARN=25*1024*1024;      /* placed, but you are told */
  var MEDIA_POSTER_EDGE=480;
  function mediaKeyNew(){
    return 'med:'+Date.now().toString(36)+Math.random().toString(36).slice(2,8);
  }
  function mediaPut(key,rec){
    mediaStore()[key]=rec;
    /* (a visited file's clips and code pictures stay in this page) */
    if(typeof visitMedia==='function'&&visitMedia(key,rec))
      return Promise.resolve();
    return idbPut(key,rec).catch(function(){});
  }
  function mediaGet(key){
    if(!key) return Promise.resolve(null);
    if(mediaStore()[key]) return Promise.resolve(mediaStore()[key]);
    /* the lean boot (10-decks.js): the project's clips arrive with its
       figure copies, after the page -- a player or an export asking in
       those first seconds waits for them rather than finding nothing */
    var wait=embLoaded?Promise.resolve():embFetch().catch(function(){});
    return wait.then(function(){
      if(mediaStore()[key]) return mediaStore()[key];
      return idbGet(key).then(function(v){
        if(v&&typeof v.src==='string'&&v.src) mediaStore()[key]=v;
        return mediaStore()[key]||null;
      });
    }).catch(function(){return null;});
  }
  function dataUriBytes(src){
    var m=String(src||'').match(/^data:([^;,]+);base64,(.*)$/);
    if(!m) return null;
    var bin=atob(m[2]),u8=new Uint8Array(bin.length);
    for(var i=0;i<bin.length;i++) u8[i]=bin.charCodeAt(i);
    return {mime:m[1],bytes:u8};
  }
  /* a blob: URL is what the element plays from: a 40 MB data URI on a
     src attribute is a 40 MB string the DOM holds for the page's life */
  function mediaBlobUrl(key){
    var rec=mediaStore()[key];
    if(!rec) return '';
    if(MEDIA_URL[key]) return MEDIA_URL[key];
    var d=dataUriBytes(rec.src);
    if(!d) return rec.src;
    var u=URL.createObjectURL(new Blob([d.bytes],{type:d.mime}));
    MEDIA_URL[key]=u;
    return u;
  }
  /* a moment of a clip to the tenth, such as "1:04.3" */
  function mediaClock10(sec){
    sec=Math.max(0,Math.round((+sec||0)*10)/10);
    var m=Math.floor(sec/60),s=sec-m*60;
    var ss=s.toFixed(1);
    return m+':'+(s<10?'0':'')+ss;
  }
  function mediaClock(sec){
    sec=Math.max(0,Math.round(+sec||0));
    var m=Math.floor(sec/60),s=sec%60;
    return m+':'+(s<10?'0':'')+s;
  }
  /* the seconds a clip plays between, resolved against its length: a
     start past the end, or an end before the start, falls back to the
     whole clip rather than to silence */
  function mediaTrimOf(a){
    var d=+(a&&a.dur)||0;
    var t=(a&&a.trim)||{};
    var s=isFinite(+t.s)?Math.max(0,+t.s):0;
    var e=(isFinite(+t.e)&&+t.e>0)?+t.e:(d||Infinity);
    if(d){s=Math.min(s,d);e=Math.min(e,d);}
    if(e<=s){s=0;e=d||Infinity;}
    return {s:s,e:e};
  }
  function mediaTrimTidy(a){
    if(!a||!a.trim) return;
    var s=+a.trim.s||0,e=+a.trim.e||0;
    if(a.dur){s=Math.min(s,a.dur);e=Math.min(e,a.dur);}
    if(e&&e<=s) e=0;
    a.trim={s:Math.round(s*10)/10,e:Math.round(e*10)/10};
    if(!a.trim.s&&!a.trim.e) delete a.trim;
  }
  /* what a clip is called in the strip's tooltips, the Objects pane and
     the export report */
  function mediaLabel(a){
    var tr=mediaTrimOf(a);
    var len=(tr.e<Infinity)?(tr.e-tr.s):(+a.dur||0);
    return (a.audio?'Audio':'Video')+(a.name?': '+a.name:'')
      +(len?', '+mediaClock(len):'');
  }
  /* every store key an item names: a clip's bytes, and the plots a code
     box's last run drew */
  function mediaKeysOf(a){
    if(!a) return [];
    if(a.k==='video') return a.vkey?[a.vkey]:[];
    if(a.k==='code'&&a.out&&Array.isArray(a.out.img))
      return a.out.img.map(function(f){return f&&f.k;}).filter(Boolean);
    return [];
  }
  /* every clip a presentation places, into `p.media` for a
     self-contained save. Returns how many rode along. */
  function mediaEmbed(p){
    var out={},n=0;
    (p.slides||[]).forEach(function(sl){
      (sl.annots||[]).forEach(function(a){
        mediaKeysOf(a).forEach(function(k){
          if(out[k]) return;
          var rec=mediaStore()[k];
          if(!rec||!rec.src) return;
          out[k]={src:rec.src,mime:rec.mime||'',name:rec.name||''};
          n++;
        });
      });
      /* a slide's narration is stored with the clips */
      var nk=sl.narr&&sl.narr.vkey;
      if(nk&&!out[nk]){
        var nr=mediaStore()[nk];
        if(nr&&nr.src){
          out[nk]={src:nr.src,mime:nr.mime||'',name:nr.name||''};n++;}
      }
    });
    if(n) p.media=out;
    return n;
  }
  /* the other direction: a loaded deck's `p.media` into the store. A copy
     this session already holds is the fresher one. */
  function mediaAbsorb(p){
    if(!p||!p.media||typeof p.media!=='object') return;
    Object.keys(p.media).forEach(function(k){
      var r=p.media[k];
      if(!r||typeof r.src!=='string'||!r.src) return;
      if(mediaStore()[k]&&mediaStore()[k].src) return;
      mediaPut(k,{src:r.src,mime:String(r.mime||''),name:String(r.name||'')});
    });
  }
  /* pull every clip the open deck names out of IndexedDB into the
     session cache, so a save made before any of its slides was looked
     at still carries them */
  function mediaWarm(p){
    var seen={};
    ((p&&p.slides)||[]).forEach(function(sl){
      (sl.annots||[]).forEach(function(a){
        mediaKeysOf(a).forEach(function(k){
          if(mediaStore()[k]||seen[k]) return;
          seen[k]=1;
          mediaGet(k).then(function(r){
            if(!r) return;
            /* the slide on screen may be showing a clip (or a plot) with
               no source */
            var l=stage.querySelector('.annot-layer'),s=pres.slides[cur];
            if(l&&s&&(s.annots||[]).some(function(b){
              return mediaKeysOf(b).indexOf(k)>=0;})) renderAnnots(l,s);
          });
        });
      });
      /* and its narration, which nothing on the slide shows */
      var nk=sl.narr&&sl.narr.vkey;
      if(nk&&!mediaStore()[nk]&&!seen[nk]){seen[nk]=1;mediaGet(nk);}
    });
  }
  /* the same, for a page that is about to be written and has them in it:
     done once each has come, or is known to be missing */
  function mediaAll(p){
    var jobs=[];
    ((p&&p.slides)||[]).forEach(function(sl){
      (sl.annots||[]).forEach(function(a){
        mediaKeysOf(a).forEach(function(k){
          if(!mediaStore()[k]) jobs.push(mediaGet(k));});});
    });
    return Promise.all(jobs);
  }
  /* the clips this deck names but this browser does not hold: the one
     case a self-contained save cannot be, said rather than silent */
  function mediaMissing(p){
    var n=0,seen={};
    ((p&&p.slides)||[]).forEach(function(sl){
      (sl.annots||[]).forEach(function(a){
        mediaKeysOf(a).forEach(function(k){
          if(!mediaStore()[k]&&!seen[k]){seen[k]=1;n++;}
        });
      });
      var nk=sl.narr&&sl.narr.vkey;
      if(nk&&!mediaStore()[nk]&&!seen[nk]){seen[nk]=1;n++;}
    });
    return n;
  }
  /* the end of a saved file's message, when something is not in it */
  function mediaLostSay(p){
    var n=mediaMissing(p);
    if(!n) return '';
    return '. '+n+(n===1?' clip or plot is':' clips or plots are')
      +' not in it: this browser does not have '+(n===1?'it':'them');
  }

  /* ---- Placing one --------------------------------------------------- */
  function mediaKind(file){
    var t=String((file&&file.type)||'');
    if(/^audio\//.test(t)) return 'audio';
    if(/^video\//.test(t)) return 'video';
    var n=String((file&&file.name)||'').toLowerCase();
    if(/\.(mp3|m4a|wav|ogg|oga|aac|flac|weba)$/.test(n)) return 'audio';
    if(/\.(mp4|m4v|webm|mov|ogv)$/.test(n)) return 'video';
    return '';
  }
  /* a frame of a <video>, small, as a JPEG data URI -- the poster */
  function mediaFrame(v){
    try{
      var w=v.videoWidth||0,h=v.videoHeight||0;
      if(!w||!h) return '';
      var k=Math.min(1,MEDIA_POSTER_EDGE/Math.max(w,h));
      var cv=document.createElement('canvas');
      cv.width=Math.max(1,Math.round(w*k));
      cv.height=Math.max(1,Math.round(h*k));
      cv.getContext('2d').drawImage(v,0,0,cv.width,cv.height);
      return cv.toDataURL('image/jpeg',0.82);
    }catch(e){return '';}
  }
  /* duration, frame size and a first poster, from an off-screen element.
     Best effort with a deadline: a clip the browser cannot decode still
     places, it just has no poster and no length until it plays. */
  function mediaProbe(src,kind){
    return new Promise(function(res){
      var el=document.createElement(kind==='audio'?'audio':'video');
      var done=false;
      function fin(o){if(done) return;done=true;res(o);}
      var t=setTimeout(function(){fin({dur:0,w:0,h:0,poster:''});},8000);
      el.preload='metadata';el.muted=true;
      if(kind!=='audio') el.playsInline=true;
      el.onerror=function(){clearTimeout(t);fin({dur:0,w:0,h:0,poster:''});};
      el.onloadedmetadata=function(){
        var dur=isFinite(el.duration)?el.duration:0;
        if(kind==='audio'){clearTimeout(t);fin({dur:dur,w:0,h:0,poster:''});
          return;}
        el.onseeked=function(){
          clearTimeout(t);
          fin({dur:dur,w:el.videoWidth,h:el.videoHeight,poster:mediaFrame(el)});
        };
        /* a frame a little way in: the first is often black */
        try{el.currentTime=Math.min(1,dur*0.1)||0;}
        catch(e){clearTimeout(t);
          fin({dur:dur,w:el.videoWidth,h:el.videoHeight,poster:''});}
      };
      el.src=src;
    });
  }
  /* `ask`: the slide it was asked for (45 placeAsk), else the one on
     screen. Returns the clip placed, null with nowhere to put it. */
  function placeMedia(key,info,kind,name,ask){
    var s=placeSlide(ask); if(!s) return null;
    var here=s===pres.slides[cur],pg=pageOf(s).mm;
    var w=40,h=(kind==='audio')?10:22.5;
    if(kind!=='audio'&&info.w&&info.h) h=w*(pg[0]/pg[1])*(info.h/info.w);
    h=Math.max(6,Math.min(86,h));
    var spot=here?dropTake(w,h):null;    /* where it was dropped (30) */
    var a={k:'video',x:Math.max(2,50-w/2),y:Math.max(2,50-h/2),w:w,h:h,
      vkey:key};
    if(kind==='audio') a.audio=1;
    if(info.dur) a.dur=Math.round(info.dur*100)/100;
    if(info.poster) a.poster=info.poster;
    if(name) a.name=String(name).replace(/\.[A-Za-z0-9]+$/,'');
    s.annots=s.annots||[];
    /* in an empty panel, as a picture is; else clear of what is there */
    var p=isLogbook()?null:panelWaiting('picture',s),
      i=p?s.annots.indexOf(p):-1;
    if(i>=0&&(kind==='audio'||!info.w)) i=-1;
    if(i>=0){
      var k=Math.min(p.w/w,p.h/h),pp=anchorPos(p,p.w,p.h);
      a.w=w*k;a.h=h*k;
      a.x=pp.x+(p.w-a.w)/2;a.y=pp.y+(p.h-a.h)/2;
      panelInto(a,p);
      s.annots[i]=a;
    } else {
      var at=spot||(here?freeSpot(a.x,a.y,w,h):a);a.x=at.x;a.y=at.y;
      s.annots.push(a);
    }
    if(!here){markDirty();renderFilm();return a;}
    setTool('select');
    dropIn(spot,s,a);
    return a;
  }
  /* a file from the Insert button, a drop (`e`), or the pptx importer */
  function placeMediaFile(file,e){
    var kind=mediaKind(file);
    if(!kind) return false;
    if(file.size>MEDIA_CAP){
      toast('That clip is '+Math.round(file.size/1048576)+' MB. A clip can be '
        +'up to '+(MEDIA_CAP/1048576)+' MB',6000);
      return true;
    }
    if(e){
      e=dropOnPage(e);
      if(typeof lbObjDropNote==='function') lbObjDropNote(e);
      dropNote(e);
    }
    var ask=placeAsk();
    toast('Reading '+(file.name||'the clip')+'…');
    readAsDataURL(file).then(function(src){
      return mediaProbe(src,kind).then(function(info){
        var key=mediaKeyNew();
        mediaPut(key,{src:src,mime:String(file.type||''),
          name:String(file.name||'')});
        placeSaid(ask,placeMedia(key,info,kind,file.name,ask),'The clip',
          'Placed'+(info.dur?', '+mediaClock(info.dur):'')
          +(file.size>MEDIA_WARN
            ?'. At '+Math.round(file.size/1048576)+' MB this clip will '
              +'make the saved file large':''),
          file.size>MEDIA_WARN?6000:2500);
      });
    }).catch(function(err){
      /* the others of its drop are still one step */
      if(e&&dropSpot&&!dropLess()) markDirty();
      toast('Could not read '+(file.name||'that file')+': '
        +((err&&err.message)||err),6000);
    });
    return true;
  }

  /* ---- The element on the slide ---- */
  /* where each clip on the current slide had got to, so a layer rebuild
     mid-slide (every build step) resumes rather than restarts. Cleared
     by go(): the next slide starts its clips from their trim start. */
  var mediaState={};
  /* Does the clip start by itself when it arrives? A sound with its
     controls hidden draws nothing clickable, so it plays on arrival. A
     video can be clicked to play. The Clip options say so. */
  function mediaAutoOf(a){return !!a.auto||(!!a.audio&&a.ctrl===0);}
  function mediaForget(){mediaState={};}
  function mediaElement(a,i,editing,inline){
    var kind=a.audio?'audio':'video';
    var v=document.createElement(kind);
    v.className='an-mediael';
    v.preload='metadata';
    if(kind==='video'){v.playsInline=true;if(a.poster) v.poster=a.poster;}
    /* (defaultMuted is the attribute, which a saved page keeps) */
    if(a.mute) v.muted=v.defaultMuted=true;
    /* On a picture of a page (printAll: the scroll view's, another file's)
       it is a still: it starts nothing, and its place is not the one of
       the clip on the slide on screen. */
    var still=!!printAll&&!inline;
    v.controls=!editing&&!still&&a.ctrl!==0;
    v.setAttribute('aria-label',a.alt||a.name||(a.audio?'Audio clip':'Video'));
    var rec=mediaStore()[a.vkey];
    if(inline){if(rec) v.src=rec.src;}      /* a standalone export */
    else if(rec) v.src=mediaBlobUrl(a.vkey);
    else if(a.vkey) mediaGet(a.vkey).then(function(r){
      if(r&&v.isConnected) v.src=mediaBlobUrl(a.vkey);});
    var tr=mediaTrimOf(a);
    /* the click it leaves on stops it */
    var leaves=!editing&&animGoing(pres.slides[cur],a);
    /* what a saved page has to know of it: the page keeps no listeners */
    if(inline) v.setAttribute('data-jv-v',JSON.stringify([tr.s,
      tr.e<Infinity?tr.e:0,a.loop?1:0,mediaAutoOf(a)?1:0,leaves?1:0]));
    var key=cur+':'+i,st=still?null:mediaState[key];
    /* a clip that has not arrived yet (a build) must not start behind its
       own invisibility */
    function early(){return !!(v.closest&&v.closest('.an-prebuild'));}
    /* Where it is, for the next drawing of the slide. One that has not
       arrived has no place yet, and one the slide has let go of has handed
       its own on already. */
    function keep(on){
      if(!editing&&!still&&v.isConnected&&!early())
        mediaState[key]={t:v.currentTime,playing:on};
    }
    v.addEventListener('loadedmetadata',function(){
      var at=(st&&st.t!=null)?st.t:tr.s;
      if(at>0){try{v.currentTime=at;}catch(e){}}
      if(editing||inline||still) return;
      var hidden=early();
      if(hidden) mediaState[key]=null;      /* it arrives afresh */
      if(leaves) return;
      if(st&&st.playing&&!hidden) v.play().catch(function(){});
      else if(mediaAutoOf(a)&&!st&&!hidden) v.play().catch(function(){});
    });
    v.addEventListener('timeupdate',function(){
      if(tr.e<Infinity&&v.currentTime>=tr.e){
        if(a.loop){v.currentTime=tr.s;}
        /* (the move back to its end is a timeupdate too) */
        else if(!v.paused||v.currentTime>tr.e+0.05){
          v.pause();try{v.currentTime=tr.e;}catch(e){}}
      }
      keep(!v.paused);
    });
    v.addEventListener('ended',function(){
      if(a.loop){v.currentTime=tr.s;v.play().catch(function(){});}
    });
    v.addEventListener('play',function(){
      if(v.currentTime<tr.s||(tr.e<Infinity&&v.currentTime>=tr.e-0.05)){
        try{v.currentTime=tr.s;}catch(e){}}
      keep(true);
    });
    v.addEventListener('pause',function(){keep(false);});
    return v;
  }
  /* Is this press along a clip's own controls? A finger drawn along them
     winds the clip and is no swipe. (An exported page has this too, as
     text, where a slide is scaled to the screen, controls and all.) */
  function clipWinds(e){
    var v=e.target.closest&&e.target.closest('video[controls],audio[controls]');
    if(!v) return false;
    var r=v.getBoundingClientRect(),k=r.height/(v.offsetHeight||1);
    return v.tagName==='AUDIO'||e.clientY>r.bottom-64*k;
  }
  /* Once one of a clip's own controls is pressed, Chrome keeps every key to
     it, and the talk no longer goes on. So a clip that a press gave the
     focus lets go of it when the press is over. One reached with Tab keeps
     it: the keys are for its controls then. (An exported page has this as
     text too.) */
  function clipKeys(W,on){
    W.document.addEventListener('focusin',function(e){
      var v=e.target;
      if(!/^(VIDEO|AUDIO)$/.test(v.tagName)||(on&&!on())) return;
      W.setTimeout(function back(){
        if(v.matches(':active')) W.setTimeout(back,50);
        else if(!v.matches(':focus-visible')) v.blur();
      },0);
    });
  }
  /* ---- Clips in an exported page ---- */
  /* Runs in the exported file, as text, like htmlPlayer (60), so it uses
     nothing from this closure and has no "<" followed by "/". A clip starts
     and stops where it was trimmed, goes round if it loops, and a press
     plays or stops one with no controls. Media events do not bubble, so
     they are heard on their way down: the show's copies of a slide come
     and go. */
  function htmlClips(W){
    var d=W.document;
    function go(v){var p=v.play();if(p&&p.catch) p.catch(function(){});}
    function hear(kind,f){
      d.addEventListener(kind,function(e){
        var v=e.target,t=v&&v.getAttribute&&v.getAttribute('data-jv-v');
        if(t) f(v,JSON.parse(t));
      },true);
    }
    hear('loadedmetadata',function(v,t){
      if(t[0]>v.currentTime) v.currentTime=t[0];});
    hear('play',function(v,t){
      if(t[0]>v.currentTime||(t[1]&&v.currentTime>=t[1]-0.05))
        v.currentTime=t[0];
    });
    hear('timeupdate',function(v,t){
      if(!t[1]||t[1]>v.currentTime) return;
      if(t[2]) v.currentTime=t[0];
      else if(!v.paused||v.currentTime>t[1]+0.05){
        v.pause();v.currentTime=t[1];}
    });
    hear('ended',function(v,t){if(t[2]){v.currentTime=t[0];go(v);}});
    d.addEventListener('click',function(e){
      var b=e.target.closest&&e.target.closest('.an-video'),
        v=b&&b.querySelector('[data-jv-v]');
      if(!v||v.controls) return;
      if(v.paused) go(v); else v.pause();
    });
  }
  /* a clip that never had a picture -- an audio file -- still needs one
     to export as: a dark tile with a note mark and its name */
  function mediaTile(a){
    try{
      var cv=document.createElement('canvas');cv.width=480;cv.height=270;
      var c=cv.getContext('2d');
      c.fillStyle='#16273a';c.fillRect(0,0,480,270);
      c.fillStyle='#dce6ee';c.font='96px system-ui,sans-serif';
      c.textAlign='center';c.fillText('♪',240,150);
      c.font='22px system-ui,sans-serif';
      c.fillText(String(a.name||'Audio').slice(0,40),240,230);
      return cv.toDataURL('image/png');
    }catch(e){return '';}
  }

  /* ---- The clip pane: trim, poster, switches ---- */
  function mediaPaneItem(){
    var s=pres.slides[cur];
    var a=(s&&typeof selAnnot==='number')?(s.annots||[])[selAnnot]:null;
    return (a&&a.k==='video')?a:null;
  }
  function showMediaPane(on){
    var p=$('#mediapane'); if(!p) return;
    if(on){mediaHome();paneShow('mediapane');mediaPaneSync();}
    else paneHide('mediapane');
    fmtPaneSync();
  }
  /* The controls stand in this pane, or in the Format panel (30q) while the
     pane is shut. There is one set of them: home is here. */
  function mediaHome(){
    var p=$('#mediapane'),b=$('#mediapane-body');
    if(b&&b.parentNode!==p) p.appendChild(b);
  }
  function mediaPaneSync(){
    var b=$('#mediapane-body'),p=b&&b.closest('.selpane');
    if(!p||p.hidden) return;
    var a=mediaPaneItem(),body=$('#mediapane-body'),nm=$('#md-name');
    if(!a){
      if(body) body.classList.add('empty');
      if(nm) nm.textContent='Select a video or audio clip on the slide';
      return;
    }
    if(body) body.classList.remove('empty');
    if(nm) nm.textContent=mediaLabel(a);
    /* no poster frame for a sound */
    var pl=$('#md-poster-lab'),prw=$('#md-poster-row');
    if(pl) pl.hidden=!!a.audio;
    if(prw) prw.hidden=!!a.audio;
    var tr=mediaTrimOf(a);
    var st=$('#md-start'),en=$('#md-end');
    if(st) st.value=tr.s?tr.s.toFixed(1):'0';
    if(en) en.value=(tr.e<Infinity)?tr.e.toFixed(1):'';
    if(en) en.placeholder=a.dur?a.dur.toFixed(1):'end';
    [['#md-ctrl',a.ctrl!==0],['#md-auto',!!a.auto],['#md-loop',!!a.loop],
     ['#md-mute',!!a.mute]].forEach(function(t){
      var cb=$(t[0]); if(cb) cb.checked=t[1];});
    var au=$('#md-auto'),forced=!!a.audio&&a.ctrl===0;
    if(au){
      au.checked=mediaAutoOf(a);au.disabled=forced;
      au.title=forced?'With its controls hidden, a sound starts by itself':'';
    }
    mediaTrimSync(a);
    var pv=$('#md-preview');
    if(pv){
      if(pv.dataset.vkey!==a.vkey){
        pv.dataset.vkey=a.vkey;
        pv.src=mediaStore()[a.vkey]?mediaBlobUrl(a.vkey):'';
        if(a.poster) pv.poster=a.poster; else pv.removeAttribute('poster');
      }
      pv.classList.toggle('md-audio',!!a.audio);
    }
    var info=$('#md-info'),rec=mediaStore()[a.vkey];
    if(info) info.textContent=rec
      ?('Stored in this file, '
        +Math.round(rec.src.length*0.75/1024)+' KB'
        +(rec.mime?', '+rec.mime:''))
      :(a.vkey?'Loading the clip from this browser’s store'
        :'The clip’s file is missing. Insert it again');
  }
  function mediaPaneWrite(fn){
    var a=mediaPaneItem(); if(!a) return;
    fn(a);
    markDirty();
    var l=stage.querySelector('.annot-layer'),s=pres.slides[cur];
    if(l&&s) renderAnnots(l,s);
    mediaPaneSync();
  }
  /* ---- The trim bar ---- */
  /* how long the clip is: what it said when it was placed, else what the
     preview has found out */
  function mediaTrimDur(a){
    var d=+(a&&a.dur)||0;
    var pv=$('#md-preview');
    if(!d&&pv&&isFinite(pv.duration)&&pv.duration>0) d=pv.duration;
    return d;
  }
  /* the grips while one is held: {s, e}, ahead of the model */
  var mediaTrimDrag=null;
  function mediaTrimSync(a){
    var bar=$('#md-trim'); if(!bar) return;
    a=a||mediaPaneItem();
    var d=a?mediaTrimDur(a):0;
    bar.hidden=!a||!d;
    if(!a||!d) return;
    var tr=mediaTrimOf(a);
    var s=mediaTrimDrag?mediaTrimDrag.s:tr.s;
    var e=mediaTrimDrag?mediaTrimDrag.e:Math.min(tr.e,d);
    function pc(t){return (Math.max(0,Math.min(d,t))/d*100).toFixed(3)+'%';}
    var kept=$('#md-trim-kept'),gs=$('#md-trim-s'),ge=$('#md-trim-e');
    if(kept){kept.style.left=pc(s);kept.style.width=
      ((Math.max(0,e-s)/d)*100).toFixed(3)+'%';}
    if(gs){gs.style.left=pc(s);gs.setAttribute('aria-valuemin','0');
      gs.setAttribute('aria-valuemax',String(Math.round(d*10)/10));
      gs.setAttribute('aria-valuenow',String(s));
      gs.setAttribute('aria-valuetext',mediaClock10(s));}
    if(ge){ge.style.left=pc(e);ge.setAttribute('aria-valuemin','0');
      ge.setAttribute('aria-valuemax',String(Math.round(d*10)/10));
      ge.setAttribute('aria-valuenow',String(Math.round(e*10)/10));
      ge.setAttribute('aria-valuetext',mediaClock10(e));}
    var po=$('#md-trim-poster');
    if(po){
      var has=!a.audio&&!!a.poster&&a.posterT!=null&&isFinite(+a.posterT);
      po.hidden=!has;
      if(has) po.style.left=pc(+a.posterT);
    }
    mediaTrimHead();
    var say=$('#md-trim-say');
    if(say) say.textContent=mediaClock10(s)+' to '+mediaClock10(e)
      +', '+(Math.round((e-s)*10)/10)+' s of '
      +(Math.round(d*10)/10)+' s plays';
  }
  /* where the preview is, on the bar */
  function mediaTrimHead(){
    var hd=$('#md-trim-head'),pv=$('#md-preview'),a=mediaPaneItem();
    if(!hd||!pv||!a) return;
    var d=mediaTrimDur(a);
    hd.hidden=!d;
    if(d) hd.style.left=(Math.max(0,Math.min(d,pv.currentTime||0))/d*100)
      .toFixed(3)+'%';
  }
  /* the moment under clientX, to the tenth */
  function mediaTrimAt(clientX,d){
    var tk=$('#md-trim-track'); if(!tk) return 0;
    var r=tk.getBoundingClientRect();
    var f=(clientX-r.left)/Math.max(1,r.width);
    return Math.round(Math.max(0,Math.min(1,f))*d*10)/10;
  }
  /* a grip to `t`: the start never past the end, a tenth apart; the
     preview shows that frame; `keep` writes it (one undo step) */
  function mediaTrimSet(which,t,keep){
    var a=mediaPaneItem(); if(!a) return;
    var d=mediaTrimDur(a); if(!d) return;
    var tr=mediaTrimOf(a);
    var cur0=mediaTrimDrag||{s:tr.s,e:Math.min(tr.e,d)};
    var s=cur0.s,e=cur0.e;
    t=Math.round(Math.max(0,Math.min(d,t))*10)/10;
    if(which==='s') s=Math.min(t,Math.round((e-0.1)*10)/10);
    else e=Math.max(t,Math.round((s+0.1)*10)/10);
    s=Math.max(0,s);e=Math.min(d,e);
    var pv=$('#md-preview');
    if(pv){try{pv.pause();pv.currentTime=which==='s'?s:e;}catch(err){}}
    var st=$('#md-start'),en=$('#md-end');
    if(st) st.value=s?s.toFixed(1):'0';
    if(en) en.value=(e<d-0.05)?e.toFixed(1):'';
    if(!keep){mediaTrimDrag={s:s,e:e};mediaTrimSync(a);return;}
    mediaTrimDrag=null;
    mediaPaneWrite(function(x){
      /* the end of the clip is "to the end", which keeps the clip whole
         if its length is ever read differently */
      x.trim={s:s,e:(e>=d-0.05)?0:e};
      mediaTrimTidy(x);
    });
  }
  function mediaTrimBoot(){
    var tk=$('#md-trim-track'); if(!tk) return;
    ['s','e'].forEach(function(which){
      var g=$('#md-trim-'+which); if(!g) return;
      g.addEventListener('pointerdown',function(e){
        var a=mediaPaneItem(); if(!a||!mediaTrimDur(a)) return;
        e.preventDefault();e.stopPropagation();
        try{g.setPointerCapture(e.pointerId);}catch(err){}
        g.classList.add('held');
        var d=mediaTrimDur(a),moved=false,held=which,x0=e.clientX;
        /* If a clip is trimmed to almost nothing, both grips sit on one
           spot and only the top one could be held. The first move decides
           which: left is the start, right is the end. */
        var og=$('#md-trim-'+(which==='s'?'e':'s'));
        var gr=g.getBoundingClientRect(),orr=og?og.getBoundingClientRect():null;
        var both=!!orr&&Math.abs((gr.left+gr.right)/2-(orr.left+orr.right)/2)<10;
        function mv(ev){
          if(both&&!moved){
            if(Math.abs(ev.clientX-x0)<2) return;
            held=ev.clientX<x0?'s':'e';
          }
          moved=true;mediaTrimSet(held,mediaTrimAt(ev.clientX,d),false);}
        function up(ev){
          g.removeEventListener('pointermove',mv);
          g.removeEventListener('pointerup',up);
          g.removeEventListener('pointercancel',up);
          g.classList.remove('held');
          if(moved) mediaTrimSet(held,mediaTrimAt(ev.clientX,d),true);
          else mediaTrimDrag=null;
        }
        g.addEventListener('pointermove',mv);
        g.addEventListener('pointerup',up);
        g.addEventListener('pointercancel',up);
      });
      /* the canvas owns arrows and Delete; a grip keeps its own */
      g.addEventListener('keydown',function(e){
        var a=mediaPaneItem(); if(!a) return;
        var d=mediaTrimDur(a); if(!d) return;
        var tr=mediaTrimOf(a),now=which==='s'?tr.s:Math.min(tr.e,d);
        var step=e.shiftKey?1:0.1,t=null;
        if(e.key==='ArrowLeft'||e.key==='ArrowDown') t=now-step;
        else if(e.key==='ArrowRight'||e.key==='ArrowUp') t=now+step;
        else if(e.key==='Home') t=0;
        else if(e.key==='End') t=d;
        if(t==null) return;
        e.preventDefault();e.stopPropagation();
        mediaTrimSet(which,t,true);
        var g2=$('#md-trim-'+which); if(g2) g2.focus();
      });
    });
    /* a click on the bar looks at that moment */
    tk.addEventListener('pointerdown',function(e){
      if(e.target&&e.target.classList&&e.target.classList.contains('md-trim-grip'))
        return;
      var a=mediaPaneItem(),pv=$('#md-preview'); if(!a||!pv) return;
      var d=mediaTrimDur(a); if(!d) return;
      try{pv.currentTime=mediaTrimAt(e.clientX,d);}catch(err){}
      mediaTrimHead();
    });
    var pv=$('#md-preview');
    if(pv){
      pv.addEventListener('timeupdate',mediaTrimHead);
      pv.addEventListener('seeked',mediaTrimHead);
      /* a clip placed before its length was known learns it here */
      pv.addEventListener('loadedmetadata',function(){mediaTrimSync();});
    }
  }
  /* ---- Event wiring, from the boot sequence ---- */
  function mediaBoot(){
    mediaTrimBoot();
    clipKeys(window,function(){return mode==='view';});
    var et=$('#et-media'),fi=$('#media-file');
    if(et&&fi) et.addEventListener('click',function(){fi.value='';fi.click();});
    if(fi) fi.addEventListener('change',function(){
      var f=this.files&&this.files[0];
      if(f) placeMediaFile(f);
    });
    var fb=$('#fmt-media'),p=$('#mediapane');
    if(fb&&p) fb.addEventListener('click',function(){showMediaPane(p.hidden);});
    var cl=$('#mediapane-close');
    if(cl) cl.addEventListener('click',function(){showMediaPane(false);});
    function num(id,fn){
      var el=$(id); if(!el) return;
      /* the canvas owns arrows, Delete and every single-letter tool
         key; a number field has to keep its own keystrokes */
      el.addEventListener('keydown',function(e){
        keysHeld(e);
        if(e.key==='Enter') el.blur();
      });
      el.addEventListener('change',function(){
        var n=parseFloat(el.value);
        mediaPaneWrite(function(a){fn(a,isFinite(n)?n:null);});
      });
    }
    num('#md-start',function(a,n){
      a.trim=a.trim||{};a.trim.s=(n==null)?0:Math.max(0,n);mediaTrimTidy(a);});
    num('#md-end',function(a,n){
      a.trim=a.trim||{};a.trim.e=(n==null)?0:Math.max(0,n);mediaTrimTidy(a);});
    function now(id,which){
      var b=$(id); if(!b) return;
      b.addEventListener('click',function(){
        var pv=$('#md-preview'),t=pv?(pv.currentTime||0):0;
        mediaPaneWrite(function(a){
          a.trim=a.trim||{};a.trim[which]=Math.round(t*10)/10;
          mediaTrimTidy(a);});
      });
    }
    now('#md-start-now','s');
    now('#md-end-now','e');
    var pn=$('#md-poster-now');
    if(pn) pn.addEventListener('click',function(){
      var pv=$('#md-preview'),f=pv?mediaFrame(pv):'';
      if(!f){toast('Move the preview to the frame you want first');return;}
      /* and where it is, for the trim bar's mark */
      var at=Math.round((pv.currentTime||0)*10)/10;
      mediaPaneWrite(function(a){a.poster=f;a.posterT=at;});
      toast('This frame is now the cover picture');
    });
    var pf=$('#md-poster-file'),pi=$('#md-poster-input');
    if(pf&&pi) pf.addEventListener('click',function(){pi.value='';pi.click();});
    if(pi) pi.addEventListener('change',function(){
      var f=this.files&&this.files[0]; if(!f) return;
      readAsDataURL(f).then(function(src){
        var im=new Image();
        im.onload=function(){
          var small=shrinkImage(im,src,MEDIA_POSTER_EDGE);
          mediaPaneWrite(function(a){a.poster=small;delete a.posterT;});
        };
        im.src=src;
      }).catch(function(){});
    });
    [['#md-ctrl','ctrl'],['#md-auto','auto'],['#md-loop','loop'],
     ['#md-mute','mute']].forEach(function(t){
      var cb=$(t[0]); if(!cb) return;
      cb.addEventListener('change',function(){
        mediaPaneWrite(function(a){
          /* controls default on, so their switch stores the off */
          if(t[1]==='ctrl'){if(cb.checked) delete a.ctrl; else a.ctrl=0;}
          else if(cb.checked) a[t[1]]=1; else delete a[t[1]];
        });
      });
    });
    /* app.js's window drop reaches this; the tests and a browser
       check reach the same seam */
    window.SemApp.deckDropMedia=function(file,e){
      if(deckEl.hidden||mode!=='edit') return false;
      /* nor a clip, under File control or a project's page */
      if($('#deck-folder')||(typeof projPageKey!=='undefined'&&projPageKey))
        return false;
      return placeMediaFile(file,e);
    };
    window.SemDeckMedia={place:placeMediaFile,store:mediaStore(),
      trimOf:mediaTrimOf,warm:function(){mediaWarm(pres);}};
    mediaWarm(pres);
  }
