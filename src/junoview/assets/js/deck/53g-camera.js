/* 53g-camera.js: the computer's camera, live in a box on a slide.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Camera on a slide ----
     An object of kind `camera` stores only its box (and `flipH`, which
     mirrors it, as Object > Flip mirrors a picture). Its picture is the
     computer's camera, asked for the first time a box is drawn on the
     slide on screen, in the editor or the show. The browser asks the
     person once; every camera box shares that one stream, and it is
     stopped a few seconds after the last box leaves the screen.

     Anywhere else (a thumbnail, the presenter's previews, a print, a PDF,
     a picture of the slide, a .pptx) the box is drawn as its face: the
     camera's sign and the word Camera. Where the camera cannot be had,
     the face says why instead. */
  var CAM={stream:null,ask:null,err:'',errAt:'',stopT:0};
  /* what the face says when there is no picture, by the browser's reason */
  function camSays(err){
    if(err==='NotAllowedError'||err==='SecurityError')
      return 'The camera was not allowed. Allow it for this page in the '
        +'browser\u2019s site settings, then show this slide again.';
    if(err==='NotFoundError'||err==='OverconstrainedError')
      return 'No camera was found on this computer.';
    if(err==='NotReadableError'||err==='AbortError')
      return 'The camera is in use by another program, or could not start.';
    if(err==='none')
      return 'This browser cannot use a camera here.';
    return 'The camera could not start.';
  }
  /* a refusal holds for the slide and mode it came on: another slide, or
     the show starting, asks again */
  function camHere(){return cur+':'+mode;}
  function camGet(){
    if(CAM.stream&&CAM.stream.active) return Promise.resolve(CAM.stream);
    if(CAM.ask) return CAM.ask;
    var md=navigator.mediaDevices;
    if(!md||typeof md.getUserMedia!=='function'){
      CAM.err='none';CAM.errAt=camHere();
      return Promise.reject(new Error('none'));
    }
    CAM.ask=md.getUserMedia({video:true,audio:false}).then(function(st){
      CAM.ask=null;CAM.stream=st;CAM.err='';
      camStopSoon();
      return st;
    },function(e){
      CAM.ask=null;CAM.err=(e&&e.name)||'Error';CAM.errAt=camHere();
      throw e;
    });
    return CAM.ask;
  }
  /* the stream stops once no camera box is on screen (the light on the
     computer goes out with it) */
  function camStopSoon(){
    clearTimeout(CAM.stopT);
    CAM.stopT=setTimeout(function(){
      if(!CAM.stream) return;
      if(document.querySelector('.an-camera video')){camStopSoon();return;}
      CAM.stream.getTracks().forEach(function(t){t.stop();});
      CAM.stream=null;
    },3000);
  }
  function camVideo(box,face,st){
    var v=document.createElement('video');
    v.className='an-camvid';
    v.muted=true;v.autoplay=true;
    v.setAttribute('playsinline','');
    v.setAttribute('aria-hidden','true');
    v.srcObject=st;
    box.insertBefore(v,face.nextSibling);
    var p=v.play();
    if(p&&p.catch) p.catch(function(){});
    camStopSoon();
  }
  /* the picture, on the slide on screen only */
  function camLive(box,face,said){
    if(CAM.stream&&CAM.stream.active){camVideo(box,face,CAM.stream);return;}
    if(CAM.err&&CAM.errAt===camHere()){said.textContent=camSays(CAM.err);return;}
    camGet().then(function(st){
      if(box.isConnected) camVideo(box,face,st);
    },function(){
      if(box.isConnected) said.textContent=camSays(CAM.err);
    });
  }
  function camBoxEl(layer,s,a,i,editing){
    var d=document.createElement('div');
    d.className='an-item an-camera'+(selAnnot===i?' sel':'');
    var w=a.w||32,h=a.h||40,ap=anchorPos(a,w,h);
    d.style.left=ap.x+'%';d.style.top=ap.y+'%';
    d.style.width=w+'%';d.style.height=h+'%';
    applyCommon(d,a);
    d.setAttribute('data-idx',i);
    d.setAttribute('role','img');
    d.setAttribute('aria-label',a.alt||'Camera');
    var face=document.createElement('div');
    face.className='an-cam-face';
    face.innerHTML=bic('camera');
    var said=document.createElement('span');
    said.textContent='Camera';
    face.appendChild(said);
    d.appendChild(face);
    if(stage&&stage.contains(layer)) camLive(d,face,said);
    if(editing){
      d.appendChild(mkResize('Drag to resize the camera'));
      d.appendChild(mkRotate());
    }
    return d;
  }
  /* Insert > Camera: a box in the corner, as wide as a third of the page
     and 4:3 on the page, mirrored as people expect to see themselves */
  /* the first corner no other camera is in, from the bottom right */
  function camCorner(annots,w,h){
    var L=4,T=4,R=96-w,B=96-h;
    var free=[[R,B],[L,B],[R,T],[L,T]].filter(function(c){
      return !(annots||[]).some(function(a){
        return a.k==='camera'&&a.x<c[0]+w&&a.x+(a.w||32)>c[0]
          &&a.y<c[1]+h&&a.y+(a.h||40)>c[1];});});
    var at=free[0]||[(100-w)/2,(100-h)/2];
    return {x:Math.round(at[0]*100)/100,y:Math.round(at[1]*100)/100};
  }
  function camPlace(){
    var s=pres.slides[cur]; if(!s) return;
    s.annots=s.annots||[];
    var pg=pageOf(s),w=32;
    var h=Math.round(w*0.75*pg.mm[0]/(pg.mm[1]||1)*100)/100;
    if(h>60){h=60;w=Math.round(h/0.75*pg.mm[1]/(pg.mm[0]||1)*100)/100;}
    var at=camCorner(s.annots,w,h);
    s.annots.push({k:'camera',x:at.x,y:at.y,w:w,h:h,flipH:1});
    markDirty();
    var l=stage.querySelector('.annot-layer');
    if(l){renderAnnots(l,s);selectAnnot(l,s.annots.length-1);}
    if(typeof renderFilm==='function') renderFilm();
    toast('Camera placed');
  }
  function camBoot(){
    var et=$('#et-camera');
    if(et) et.addEventListener('click',function(e){
      e.stopPropagation();camPlace();});
  }
