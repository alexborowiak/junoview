/* 65b-talk-video.js: the talk saved as a video, with its narration.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- A talk as a video ----
     Save as video draws every slide as the PDF file does (60b's pictures,
     every build shown) and holds each for its narration's length, else its
     own timing, else the seconds asked. The pictures go onto a canvas and
     the narrations into a sound stream of their own, both timed off one
     audio clock, and MediaRecorder records the two together. That is real
     time: the video takes as long to make as it lasts. MP4 where the
     browser writes it, else WebM. A WebM straight from the recorder does
     not say how long it is, so its length is written in afterwards
     (tvWebmLength); without it a player shows no length and cannot seek. */
  var TV_KEY='jv-talk-video';
  var TV_FPS=30;
  var tvRun=null;            /* the video being made: {stop} */
  function tvCan(){
    return !!(window.MediaRecorder&&window.HTMLCanvasElement
      &&HTMLCanvasElement.prototype.captureStream
      &&(window.AudioContext||window.webkitAudioContext)&&tvMime());
  }
  /* MP4 first, as more players open it; else WebM */
  function tvMime(){
    if(!window.MediaRecorder) return '';
    var c=['video/mp4;codecs=avc1,mp4a.40.2','video/mp4',
      'video/webm;codecs=vp9,opus','video/webm;codecs=vp8,opus','video/webm'];
    for(var i=0;i<c.length;i++){
      try{if(MediaRecorder.isTypeSupported(c[i])) return c[i];}catch(e){}
    }
    return '';
  }
  function tvCfg(){
    var c=null;
    try{c=JSON.parse(localStorage.getItem(TV_KEY)||'null');}catch(e){}
    c=c&&typeof c==='object'?c:{};
    var s=+c.secs;
    return {secs:(s>=1&&s<=600)?s:5,size:c.size==='720'?'720':'1080'};
  }
  /* ---- how long each slide is held ------------------------------------- */
  /* a slide's own time with no narration: the waits of its clicks and its
     move on, as the show takes them by itself; 0 for none */
  function tvOwnSecs(s){
    if(!s||typeof advWaits!=='function') return 0;
    var t=0;
    advWaits(s,!!(pres.auto&&pres.auto.on)).forEach(function(x){t+=+x||0;});
    return t;
  }
  /* the slides of `ents` that have neither narration nor a time of their
     own, which the seconds asked are for */
  function tvBare(ents){
    var seen={},n=0;
    ents.forEach(function(e){
      if(seen[e.i]) return;
      seen[e.i]=1;
      if(!narrOf(e.s)&&!tvOwnSecs(e.s)) n++;
    });
    return n;
  }
  /* When each picture comes and for how long, in seconds from the start:
     [{at, dur, voice}]. `secs(e)` is a slide's length; a slide that is
     several pages (a flip book) shares it among them, and its voice starts
     with the first. `voices` holds each slide's decoded narration by its
     place in the deck. */
  function tvTimes(ents,voices,dflt){
    var by={},plan=[],at=0;
    ents.forEach(function(e){by[e.i]=(by[e.i]||0)+1;});
    var seen={};
    ents.forEach(function(e){
      var v=voices[e.i]||null;
      var whole=v?v.duration:(tvOwnSecs(e.s)||dflt);
      var dur=whole/by[e.i];
      plan.push({at:at,dur:dur,voice:seen[e.i]?null:v});
      seen[e.i]=1;
      at+=dur;
    });
    return plan;
  }
  /* the video's size: the first page's shape, `long` pixels on its long
     side, both sides even (as encoders want) */
  function tvDims(e,long){
    var px=spPagePx(e.s,'all'),k=long/Math.max(px[0],px[1]);
    function even(v){return Math.max(2,Math.round(v/2)*2);}
    return [even(px[0]*k),even(px[1]*k)];
  }
  /* ---- the narrations, decoded ---------------------------------------- */
  function tvVoices(ents,ac){
    var map={},lost=0,seen={};
    var jobs=ents.map(function(e){
      var n=narrOf(e.s);
      if(!n||seen[e.i]) return null;
      seen[e.i]=1;
      return mediaGet(n.vkey).then(function(rec){
        if(!rec||!rec.src) throw new Error('not here');
        var d=dataUriBytes(rec.src);
        return d?d.bytes.buffer.slice(0)
          :fetch(rec.src).then(function(r){return r.arrayBuffer();});
      }).then(function(ab){
        return new Promise(function(res,rej){
          var p=ac.decodeAudioData(ab,res,rej);
          if(p&&p.then) p.then(res,rej);
        });
      }).then(function(buf){map[e.i]=buf;},function(){lost++;});
    });
    return Promise.all(jobs).then(function(){return {map:map,lost:lost};});
  }
  /* ---- the pictures, drawn -------------------------------------------- */
  /* every page as a JPEG the video's size: [{blob}], and what 60b could
     not draw; null when cancelled */
  function tvPictures(ents,dims,run,say){
    return spBuild(ents,'all').then(function(b){
      var list=[],i=0,css=null;
      function next(){
        if(run.stop) return null;
        if(i>=b.pages.length) return list;
        var el=b.pages[i];i++;
        say(i);
        var k=Math.min(dims[0]/el.offsetWidth,dims[1]/el.offsetHeight);
        return spDraw(el,css,{k:k,fill:'#000000'}).then(function(d){
          return new Promise(function(res,rej){
            d.cv.toBlob(function(x){
              d.cv.width=d.cv.height=0;
              if(x) res(x); else rej(new Error('the slide is too large to draw'));
            },'image/jpeg',0.92);
          });
        }).then(function(x){list.push({blob:x});}).then(xpBreath).then(next);
      }
      return spCssText().then(function(t){css=t;return next();})
        .then(function(r){spDrop(b.root);return r?{list:r,note:b.note}:null;},
          function(err){spDrop(b.root);throw err;});
    });
  }
  /* ---- the recording -------------------------------------------------- */
  /* A sound that says it is running may not have begun: its clock can stand
     still for seconds after. The recorder counts the pictures from the first
     picture and the sound from the first sound, so one started in that wait
     has every slide late by it. Resolves true once the clock has moved a
     fifth of a second, false if it has not in ten seconds or on Cancel. */
  function tvSounding(ac,run){
    var from=ac.currentTime,asked=performance.now();
    return new Promise(function(res){
      var t=setInterval(function(){
        var on=ac.currentTime-from>=0.2;
        if(!on&&!run.stop&&performance.now()-asked<10000) return;
        clearInterval(t);res(on&&!run.stop);
      },20);
    });
  }
  /* The canvas is painted on every tick, not only when the picture
     changes: a canvas's stream sends a frame when it is drawn, and a
     slide held for a minute must still be a minute of frames. The voices
     are started ahead on the audio clock, which also says which picture
     is due, so sound and picture keep together however the timer runs.
     Resolves {blob, secs}, or null when cancelled. */
  function tvRecord(list,plan,dims,mime,ac,run,say){
    return new Promise(function(res,rej){
      var W=dims[0],H=dims[1],cv=document.createElement('canvas');
      cv.width=W;cv.height=H;
      var g=cv.getContext('2d'),vs=cv.captureStream(TV_FPS);
      var dest=ac.createMediaStreamDestination();
      /* silence that is sound: a sound stream with nothing playing into it
         sends nothing, and the recorder does not begin until it does */
      var hush=ac.createConstantSource?ac.createConstantSource()
        :ac.createOscillator(),quiet=ac.createGain();
      quiet.gain.value=0;
      hush.connect(quiet);quiet.connect(dest);hush.start();
      var last=plan[plan.length-1],total=last.at+last.dur;
      var stream=new MediaStream(vs.getVideoTracks()
        .concat(dest.stream.getAudioTracks()));
      var mr,chunks=[],srcs=[],bp={},bb={},at=-1,tick=0,t0=0,began=0,
        over=false,len=0;
      try{
        mr=new MediaRecorder(stream,{mimeType:mime,audioBitsPerSecond:128000,
          videoBitsPerSecond:W*H>=1500000?6000000:3000000});
      }catch(e){rej(e);return;}
      function want(i){
        if(i<0||i>=list.length||bp[i]) return;
        bp[i]=createImageBitmap(list[i].blob).then(function(b){bb[i]=b;},
          function(){bb[i]=null;});
      }
      function paint(b){
        g.fillStyle='#000';g.fillRect(0,0,W,H);
        if(!b) return;
        var k=Math.min(W/b.width,H/b.height),w=b.width*k,h=b.height*k;
        g.drawImage(b,(W-w)/2,(H-h)/2,w,h);
      }
      function shut(){
        clearInterval(tick);clearInterval(wait);
        srcs.concat([hush]).forEach(function(s){try{s.stop();}catch(e){}});
        stream.getTracks().forEach(function(t){try{t.stop();}catch(e){}});
        Object.keys(bb).forEach(function(k){
          if(bb[k]&&bb[k].close) bb[k].close();});
        tvShut(ac);
      }
      function step(){
        if(over) return;
        var t=ac.currentTime-t0;
        /* a quarter of a second after the last voice, for its last word */
        if(run.stop||t>=total+0.25){
          over=true;len=ac.currentTime-began;
          try{mr.stop();}catch(e){shut();res(null);}
          return;
        }
        var i=0;
        while(i+1<plan.length&&plan[i+1].at<=t) i++;
        if(i!==at&&bb.hasOwnProperty(i)){
          at=i;want(i+1);want(i+2);
          /* a picture that has been shown is let go */
          Object.keys(bb).forEach(function(k){
            if(+k<i&&bb[k]){if(bb[k].close) bb[k].close();bb[k]=null;}});
        }
        paint(bb[at]);
        say(Math.max(0,t),total,at);
      }
      mr.ondataavailable=function(e){if(e.data&&e.data.size) chunks.push(e.data);};
      mr.onerror=function(e){shut();rej((e&&e.error)||new Error('the recording stopped'));};
      mr.onstop=function(){
        shut();
        if(failed){rej(failed);return;}
        if(run.stop){res(null);return;}
        res({blob:new Blob(chunks,{type:mime.split(';')[0]}),secs:len});
      };
      /* Until it begins, the first picture is painted on (a WebM recorder
         waits for a frame, and a canvas sends one only when drawn), Cancel
         is looked for, and a recorder that has not begun in fifteen
         seconds is given up. */
      var failed=null,asked=0,on=false,wait=0;
      function waiting(){
        if(on){clearInterval(wait);return;}
        paint(bb[0]);
        if(!run.stop&&performance.now()-asked<15000) return;
        clearInterval(wait);over=true;
        if(!run.stop) failed=new Error('the recording did not begin');
        try{mr.stop();}catch(e){shut();if(failed) rej(failed); else res(null);}
      }
      /* the clock starts when the recorder does: the first a page makes can
         take a second to begin */
      mr.onstart=function(){
        on=true;t0=ac.currentTime+0.05;
        plan.forEach(function(p){
          if(!p.voice) return;
          var s=ac.createBufferSource();
          s.buffer=p.voice;s.connect(dest);s.start(t0+p.at);srcs.push(s);
        });
        tick=setInterval(step,1000/TV_FPS);
      };
      want(0);want(1);
      bp[0].then(function(){
        at=0;paint(bb[0]);
        return spWithin(ac.resume?ac.resume():null,3000);
      }).then(function(){
        return ac.state==='running'&&tvSounding(ac,run);
      }).then(function(on){
        if(run.stop){shut();res(null);return;}
        /* a clock that does not run would record for ever */
        if(!on) throw new Error('the browser held the sound '
          +'back. Press Save video again');
        /* the file's length is counted from here: what the recorder takes
           before it says it has begun is in the file too */
        began=ac.currentTime;
        mr.start(1000);
        asked=performance.now();
        wait=setInterval(waiting,1000/TV_FPS);
      }).catch(function(e){shut();rej(e);});
    });
  }
  /* ---- the WebM's length --------------------------------------------
     The Duration goes at the end of the Segment's Info, in Info's own unit
     (TimecodeScale nanoseconds, a millisecond unless it says), and Info's
     size is rewritten in eight bytes. A Duration already there is set in
     place. `u8` is the file; the file with its length in, or `u8` as it was
     where it is not a WebM this can read. */
  function tvWebmLength(u8,ms){
    function vint(p,id){
      if(p>=u8.length) return null;
      var b=u8[p],len=1,m=128;
      while(len<=8&&!(b&m)){m>>=1;len++;}
      if(len>8||p+len>u8.length) return null;
      var v=id?b:(b&(m-1)),all=(b&(m-1))===m-1;
      for(var i=1;i<len;i++){v=v*256+u8[p+i];if(u8[p+i]!==255) all=false;}
      return {v:v,len:len,unknown:!id&&all};
    }
    function putSize(a,p,len,v){
      for(var i=len-1;i>=0;i--){a[p+i]=v%256;v=Math.floor(v/256);}
      a[p]|=128>>(len-1);
    }
    var e=vint(0,true);
    if(!e||e.v!==0x1A45DFA3) return u8;
    var hs=vint(e.len,false); if(!hs) return u8;
    var p=e.len+hs.len+hs.v,sid=vint(p,true);
    if(!sid||sid.v!==0x18538067) return u8;
    var segAt=p+sid.len,ss=vint(segAt,false); if(!ss) return u8;
    var q=segAt+ss.len,end=ss.unknown?u8.length:Math.min(u8.length,q+ss.v);
    while(q<end){
      var id=vint(q,true),sz=id&&vint(q+id.len,false);
      if(!sz) return u8;
      var body=q+id.len+sz.len;
      if(id.v!==0x1549A966){
        if(sz.unknown) return u8;    /* a Cluster before any Info */
        q=body+sz.v;continue;
      }
      if(sz.unknown) return u8;
      var bEnd=body+sz.v,r=body,scale=1000000,had=-1,hadLen=0;
      while(r<bEnd){
        var cid=vint(r,true),csz=cid&&vint(r+cid.len,false);
        if(!csz) return u8;
        var cb=r+cid.len+csz.len;
        if(cid.v===0x2AD7B1){
          var sc=0;
          for(var i=0;i<csz.v;i++) sc=sc*256+u8[cb+i];
          if(sc>0) scale=sc;
        }
        if(cid.v===0x4489){had=cb;hadLen=csz.v;}
        r=cb+csz.v;
      }
      var dur=ms*1e6/scale;
      if(had>=0){
        var cp=u8.slice(0),dv=new DataView(cp.buffer);
        if(hadLen===8) dv.setFloat64(had,dur);
        else if(hadLen===4) dv.setFloat32(had,dur);
        else return u8;
        return cp;
      }
      var el=new Uint8Array(11);
      el[0]=0x44;el[1]=0x89;el[2]=0x88;
      new DataView(el.buffer).setFloat64(3,dur);
      var head=new Uint8Array(id.len+8);
      head.set(u8.subarray(q,q+id.len),0);
      putSize(head,id.len,8,sz.v+11);
      var grow=head.length+sz.v+11-(bEnd-q);
      var out=new Uint8Array(u8.length+grow),o=0;
      out.set(u8.subarray(0,q),o);o+=q;
      out.set(head,o);o+=head.length;
      out.set(u8.subarray(body,bEnd),o);o+=sz.v;
      out.set(el,o);o+=11;
      out.set(u8.subarray(bEnd),o);
      /* a Segment of known size grows by as much */
      if(!ss.unknown){
        if(ss.v+grow>=Math.pow(2,7*ss.len)-1) return u8;
        putSize(out,segAt,ss.len,ss.v+grow);
      }
      return out;
    }
    return u8;
  }
  /* ---- the export ----------------------------------------------------- */
  /* an audio clock put down once; closing one twice is a rejected promise */
  function tvShut(ac){
    if(!ac||ac.state==='closed') return;
    try{var p=ac.close();if(p&&p.catch) p.catch(function(){});}catch(e){}
  }
  function tvMake(ents,o){
    if(tvRun){toast('A video is being made');return Promise.resolve(null);}
    if(spBusy){toast('A picture is being made');return Promise.resolve(null);}
    var mime=o.mime||tvMime(),AC=window.AudioContext||window.webkitAudioContext;
    var run=tvRun={stop:false},n=ents.length,unit=isStarboard()?'board':'slide';
    var ac=null,note=null,lost=0,shown=-1;
    try{ac=new AC();}catch(e){}
    if(!ac){
      tvRun=null;
      toast('This browser cannot record sound, so no video was made',7000);
      return Promise.resolve(null);
    }
    function cancel(){run.stop=true;}
    var dims=tvDims(ents[0],o.long||1920),held=true;
    spBusy=true;    /* the pages are drawn in the one print root */
    xpSay('Making the video',cancel);
    return tvVoices(ents,ac).then(asNow(function(v){
      lost=v.lost;run.voices=v.map;
      return tvPictures(ents,dims,run,function(i){
        if(!run.stop) xpSay(n>1?'Drawing '+unit+' '+i+' of '+n
          :'Drawing the '+unit,cancel);
      });
    })).then(asNow(function(r){
      if(held){spBusy=false;held=false;}
      if(!r) return null;
      note=r.note;
      var plan=tvTimes(ents,run.voices,o.secs||5);
      run.plan=plan;
      return tvRecord(r.list,plan,dims,mime,ac,run,function(t,total,i){
        var sec=Math.floor(t);
        if(sec===shown||run.stop) return;
        shown=sec;
        xpSay('Recording the video: '+mediaClock(t)+' of '+mediaClock(total)
          +(n>1?', '+unit+' '+(i+1)+' of '+n:''),cancel);
      });
    })).then(asNow(function(rec){
      if(tvRun===run) tvRun=null;
      if(!rec){
        tvShut(ac);
        toast('Video cancelled');return null;
      }
      var webm=/webm/.test(mime),name=spBase()+(webm?'.webm':'.mp4');
      return (webm?rec.blob.arrayBuffer().then(function(ab){
        return new Blob([tvWebmLength(new Uint8Array(ab),
          Math.round(rec.secs*1000))],{type:'video/webm'});
      }):Promise.resolve(rec.blob)).then(function(b){
        if(!o.keep) pptxDownload(b,name);
        var said=spNote(note||{})+(lost?'. '+lost+' narration'
          +(lost===1?'':'s')+' could not be read in this browser, so '
          +(lost===1?'its slide was':'those slides were')+' timed instead':'');
        toast('Saved '+name+', '+mediaClock(rec.secs)+said,said?10000:5000);
        return {name:name,blob:b,secs:rec.secs,plan:run.plan.map(function(p){
          return [p.at,p.dur,!!p.voice];}),dims:dims,mime:mime};
      });
    })).catch(function(err){
      if(held){spBusy=false;held=false;}
      if(tvRun===run) tvRun=null;
      tvShut(ac);
      if(window.console&&console.error)
        console.error('Junoview: the video could not be made',err);
      toast('The video could not be made: '+((err&&err.message)||err),8000);
      return null;
    });
  }
  function tvEnts(){return isStarboard()?spHere(0):spEnts(null);}
  /* how long a slide with nothing to time it is held, and how large */
  function tvAsk(){
    if(!pres||!(pres.slides||[]).length){toast('No slides to export yet');return;}
    if(!tvCan()){
      askTell({title:'Videos cannot be made here',
        what:'This browser cannot record a video.',
        note:'Try a current Chrome, Edge or Firefox.'});
      return;
    }
    if(tvRun){toast('A video is being made');return;}
    if(!spStart()) return;
    var ents=tvEnts(),c=tvCfg(),unit=isStarboard()?'board':'slide';
    if(!ents.length){toast('Every slide is hidden',6000);return;}
    var bare=tvBare(ents),big=tvDims(ents[0],1920),small=tvDims(ents[0],1280);
    askText({title:'Save as video',
      what:'Each '+unit+' is shown for its narration, else its own timing'
        +(bare?', else the seconds below':'')+', with every animation '
        +'finished. It records in real time, so it takes as long as the '
        +'video lasts: keep this tab in front.',
      rows:(bare?[{k:'secs',label:'Seconds for a '+unit+' with no narration '
        +'or timing',type:'number',value:c.secs,min:1,max:600,step:1}]:[])
        .concat([{k:'size',label:'Size',type:'select',value:c.size,
          options:[['1080',big[0]+' \u00d7 '+big[1]+' pixels'],
            ['720',small[0]+' \u00d7 '+small[1]+' pixels, a smaller file']]}]),
      ok:'Save video',okIc:'film'},function(v){
      if(!v) return;
      var secs=bare?Math.max(1,Math.min(600,+v.secs||5)):c.secs;
      var size=v.size==='720'?'720':'1080';
      try{localStorage.setItem(TV_KEY,JSON.stringify({secs:secs,size:size}));}
      catch(e){}
      tvMake(ents,{secs:secs,long:size==='720'?1280:1920});
    });
  }
  function tvBoot(){
    menuAction('#mi-video',function(){tvAsk();});
    var b=$('#pr-video');
    if(b) b.addEventListener('click',function(e){e.stopPropagation();tvAsk();});
  }
  /* test hook: the video a save would write, not downloaded. `o`: secs,
     long, mime */
  window.SemDeckVideo=function(o){
    o=o||{};
    return tvMake(tvEnts(),{secs:o.secs||5,long:o.long||1280,mime:o.mime,
      keep:true});
  };
