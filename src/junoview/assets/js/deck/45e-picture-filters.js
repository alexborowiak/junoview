/* 45e-picture-filters.js holds picture filters: a picture blurred,
   sharpened, recoloured, tinted, or with one of its colours see-through.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Picture filters ----
     Blur, sharpen, recolour and transparent colour are not things CSS
     says the same way everywhere a picture goes (HTML, PDF, SVG, .pptx),
     so the picture is drawn again with them and that drawing is shown.
     They are stored as settings, alongside the CSS-filter corrections,
     over a picture that is never changed (`a.pfx`: bl blur, in pixels of
     a page 720 tall; sh sharpen, 0 to 100; th two tones, black and white
     either side of this lightness, in percent; du [dark, light], the two
     colours a recoloured picture is drawn in; tc the colour that is
     see-through and tt how near a colour has to be to go with it, in
     percent; ti a colour laid over the picture and ts how strongly, in
     percent). The drawing is made when it is needed, kept in memory and
     never saved.
     A tint lies over everything else, the corrections the slide draws with
     CSS too, so with one those are drawn here as well (pfxAll).
     A .pptx says a recolour (a:duotone), two tones (a:biLevel) and an exact
     transparent colour (a:clrChange) in PowerPoint's own terms, so they
     stay editable there; the rest goes as the picture drawn. */
  var PFX_KEYS=['bl','sh','th','du','tc','ti'];
  /* how strong a tint is that does not say, in percent */
  var PFX_TS=50;
  function pfxHeavy(p){return !!(p&&PFX_KEYS.some(function(k){return p[k];}));}
  /* the colours as they are now: a deck colour follows the theme */
  function pfxDuo(p){
    var d=p&&p.du;
    if(!Array.isArray(d)||d.length!==2) return null;
    var o=d.map(function(c){return parseColor(tokVal(c));});
    return o[0]&&o[1]?o:null;
  }
  /* the colour laid over a picture as it is now, with its strength, or
     null */
  function pfxTint(p){
    var c=p&&typeof p.ti==='string'&&p.ti?parseColor(tokVal(p.ti)):null,
      k=p&&p.ts!=null?+p.ts:PFX_TS;
    return c&&k>0?{r:c.r,g:c.g,b:c.b,k:Math.min(100,k)/100}:null;
  }
  /* whether the corrections CSS draws (pfxCss) are drawn with the filters */
  function pfxAll(p){return !!pfxTint(p);}
  var pfxKept=new Map(),pfxJobs=new Map();
  function pfxKey(src,p,r){
    var d=pfxDuo(p),t=pfxTint(p);
    return [src.length,src.slice(0,64),src.slice(-96),r,p.sh||0,
      d?d.map(toStr).join('/'):'',p.tc||'',p.tc?p.tt||0:'',p.th||0,
      t?[t.r,t.g,t.b,t.k,p.b||0,p.c||0,p.s,p.hu||0,p.g||0].join('/'):'']
      .join('|');
  }
  /* how far the blur reaches in the picture's own pixels */
  function pfxReach(p,wide,shown){
    return p.bl?Math.round(p.bl*wide/Math.max(1,shown)*2)/2:0;}
  /* what a picture shows with its filters: the drawing of it, or '' while it
     is being made (and `then` is called once it is). `shown`: how wide it is,
     in pixels of a page 720 tall; `full`: for a file, every pixel it has. */
  function pfxShow(src,p,shown,then,full){
    if(!src||!pfxHeavy(p)) return src;
    var key=pfxKey(src,p,Math.round((p.bl||0)*100/Math.max(1,shown)*100)/100)
      +(full?'|full':'');
    var hit=pfxKept.get(key);
    if(hit){pfxKept.delete(key);pfxKept.set(key,hit);return hit;}
    var job=pfxJobs.get(key);
    if(!job){
      job=pfxDraw(src,deep(p),shown,full).then(function(out){
        pfxJobs.delete(key);
        pfxKept.set(key,out||src);
        /* the oldest go: a drawing is made again in a moment */
        while(pfxKept.size>60) pfxKept.delete(pfxKept.keys().next().value);
        return out||src;
      },function(){pfxJobs.delete(key);pfxKept.set(key,src);return src;});
      pfxJobs.set(key,job);
    }
    if(then) job.then(then);
    return '';
  }
  /* every drawing being made is made (an export waits for it) */
  function pfxSettled(){
    return Promise.all(Array.from(pfxJobs.values())).then(function(){
      return pfxJobs.size?pfxSettled():null;});
  }
  /* `all`: with the corrections CSS draws, for a file that cannot say them */
  function pfxDraw(src,p,shown,full,all){
    return spLoad(src).then(function(im){
      var w=im.naturalWidth||1200,h=im.naturalHeight||800;
      var most=full?4096:1800,k=Math.min(1,most/Math.max(w,h));
      if(/^data:image\/svg/.test(src)) k=Math.min(3,most/Math.max(w,h));
      w=Math.max(1,Math.round(w*k));h=Math.max(1,Math.round(h*k));
      var cv=document.createElement('canvas');cv.width=w;cv.height=h;
      var x=cv.getContext('2d',{willReadFrequently:true});
      x.drawImage(im,0,0,w,h);
      var clear=false;
      if(p.tc) clear=pfxClear(x,w,h,p.tc,p.tt||0);
      if(p.bl) pfxBlur(x,cv,w,h,pfxReach(p,w,shown));
      if(p.sh) pfxSharpen(x,cv,w,h,p.sh/100*2.2,Math.max(0.6,w/Math.max(1,shown)*0.9));
      if(p.th) pfxTwoTone(x,w,h,p.th);
      var d=pfxDuo(p),t=pfxTint(p);
      if(d) pfxDuotone(x,w,h,d);
      if(t||all) pfxTone(x,w,h,p,t);
      if(!clear) clear=pfxSeeThrough(x,w,h);
      return cv.toDataURL(clear||w*h<400000?'image/png':'image/jpeg',0.93);
    });
  }
  function pfxSeeThrough(x,w,h){
    var d=x.getImageData(0,0,w,h).data;
    for(var i=3;i<d.length;i+=4) if(d[i]<250) return true;
    return false;
  }
  /* a colour see-through, and what is near it by `tt` percent, with a soft
     edge past that where the two meet */
  function pfxClear(x,w,h,tc,tt){
    var c=parseColor(tc);
    if(!c) return false;
    var D=x.getImageData(0,0,w,h),d=D.data,t=tt/100*255,soft=tt?Math.max(6,t*0.35):0;
    for(var i=0;i<d.length;i+=4){
      if(!d[i+3]) continue;
      var m=Math.max(Math.abs(d[i]-c.r),Math.abs(d[i+1]-c.g),Math.abs(d[i+2]-c.b));
      if(m<=t) d[i+3]=0;
      else if(soft&&m<t+soft) d[i+3]=Math.round(d[i+3]*(m-t)/soft);
    }
    x.putImageData(D,0,0);
    return true;
  }
  /* the edges stay: a blur that takes in what is past the edge would fade
     them out, so the picture's own edge is drawn on outward first */
  function pfxBlur(x,cv,w,h,r){
    if(!(r>0)) return;
    var pad=Math.ceil(r*2.5),c2=document.createElement('canvas');
    c2.width=w+pad*2;c2.height=h+pad*2;
    var y=c2.getContext('2d');
    y.drawImage(cv,0,0,w,1,pad,0,w,pad);
    y.drawImage(cv,0,h-1,w,1,pad,h+pad,w,pad);
    y.drawImage(cv,0,0,1,h,0,pad,pad,h);
    y.drawImage(cv,w-1,0,1,h,w+pad,pad,pad,h);
    [[0,0],[w-1,0],[0,h-1],[w-1,h-1]].forEach(function(q){
      y.drawImage(cv,q[0],q[1],1,1,q[0]?w+pad:0,q[1]?h+pad:0,pad,pad);});
    y.drawImage(cv,pad,pad);
    var c3=document.createElement('canvas');c3.width=w;c3.height=h;
    var z=c3.getContext('2d');
    z.filter='blur('+r+'px)';
    z.drawImage(c2,-pad,-pad);
    x.clearRect(0,0,w,h);
    x.drawImage(c3,0,0);
  }
  /* an unsharp mask: what a little blur takes away, put back so many times */
  function pfxSharpen(x,cv,w,h,amt,r){
    var c2=document.createElement('canvas');c2.width=w;c2.height=h;
    var y=c2.getContext('2d',{willReadFrequently:true});
    y.drawImage(cv,0,0);
    pfxBlur(y,c2,w,h,r);
    var A=x.getImageData(0,0,w,h),a=A.data,b=y.getImageData(0,0,w,h).data;
    for(var i=0;i<a.length;i+=4) for(var k=0;k<3;k++){
      var v=a[i+k]+(a[i+k]-b[i+k])*amt;
      a[i+k]=v<0?0:v>255?255:v;
    }
    x.putImageData(A,0,0);
  }
  /* black or white, by how light a colour is */
  function pfxTwoTone(x,w,h,th){
    var D=x.getImageData(0,0,w,h),p=D.data,at=th/100*255;
    for(var i=0;i<p.length;i+=4)
      p[i]=p[i+1]=p[i+2]=
        p[i]*0.2126+p[i+1]*0.7152+p[i+2]*0.0722>=at?255:0;
    x.putImageData(D,0,0);
  }
  /* The corrections pfxCss says, worked out as CSS works them out
     (brightness, contrast, saturation, hue, greyscale, each kept in range
     before the next), and a tint `t` over them. */
  function pfxSteps(p){
    var out=[],C=Math.cos((p.hu||0)*Math.PI/180),S=Math.sin((p.hu||0)*Math.PI/180);
    function scale(f,o){out.push([f,0,0,o,0,f,0,o,0,0,f,o]);}
    function lum(s){
      return [0.213+0.787*s,0.715-0.715*s,0.072-0.072*s,0,
        0.213-0.213*s,0.715+0.285*s,0.072-0.072*s,0,
        0.213-0.213*s,0.715-0.715*s,0.072+0.928*s,0];}
    if(p.b) scale(1+p.b/100,0);
    if(p.c) scale(1+p.c/100,-127.5*p.c/100);
    if(p.s!=null&&p.s!==100) out.push(lum(p.s/100));
    if(p.hu) out.push([0.213+C*0.787-S*0.213,0.715-C*0.715-S*0.715,
      0.072-C*0.072+S*0.928,0,0.213-C*0.213+S*0.143,0.715+C*0.285+S*0.140,
      0.072-C*0.072-S*0.283,0,0.213-C*0.213-S*0.787,0.715-C*0.715+S*0.715,
      0.072+C*0.928+S*0.072,0]);
    if(p.g) out.push([0.2126,0.7152,0.0722,0,0.2126,0.7152,0.0722,0,
      0.2126,0.7152,0.0722,0]);
    return out;
  }
  function pfxTone(x,w,h,p,t){
    var D=x.getImageData(0,0,w,h),d=D.data,ms=pfxSteps(p),i,j,m,r,g,b,q;
    function cl(v){return v<0?0:v>255?255:v;}
    for(i=0;i<d.length;i+=4){
      r=d[i];g=d[i+1];b=d[i+2];
      for(j=0;j<ms.length;j++){
        m=ms[j];q=[r,g,b];
        r=cl(m[0]*q[0]+m[1]*q[1]+m[2]*q[2]+m[3]);
        g=cl(m[4]*q[0]+m[5]*q[1]+m[6]*q[2]+m[7]);
        b=cl(m[8]*q[0]+m[9]*q[1]+m[10]*q[2]+m[11]);
      }
      if(t){r+=(t.r-r)*t.k;g+=(t.g-g)*t.k;b+=(t.b-b)*t.k;}
      d[i]=r;d[i+1]=g;d[i+2]=b;
    }
    x.putImageData(D,0,0);
  }
  /* every colour a place between the two, by how light it is */
  function pfxDuotone(x,w,h,d){
    var D=x.getImageData(0,0,w,h),p=D.data,c=d[0],e=d[1],i;
    var R=[],G=[],B=[];
    for(i=0;i<256;i++){
      var t=i/255;
      R.push(c.r+(e.r-c.r)*t);G.push(c.g+(e.g-c.g)*t);B.push(c.b+(e.b-c.b)*t);}
    for(i=0;i<p.length;i+=4){
      var L=Math.round(p[i]*0.2126+p[i+1]*0.7152+p[i+2]*0.0722);
      p[i]=R[L];p[i+1]=G[L];p[i+2]=B[L];
    }
    x.putImageData(D,0,0);
  }
  /* ---- on the page ---------------------------------------------------------- */
  /* one <img> of an object, as its filters draw it. Its own picture is kept on
     it, and until the drawing is there it has what CSS can draw of it: a blur,
     and the corrections a tint takes with it. */
  function pfxImg(im,p,shown,after){
    var own=im.__pfx0||im.getAttribute('src')||'';
    if(!pfxHeavy(p)){
      if(im.__pfx0){im.src=own;im.__pfx0='';}
      return '';
    }
    if(!im.__pfx0) im.__pfx0=own;
    var v=pfxShow(own,p,shown,function(out){
      if(!im.isConnected||im.__pfx0!==own) return;
      if(after) after(); else im.src=out;
    });
    if(v){
      if(im.getAttribute('src')!==v) im.src=v;
      if(im.style.filter&&/blur/.test(im.style.filter))
        im.style.filter=im.style.filter.replace(/\s*blur\([^)]*\)/,'');
      return '';
    }
    return [pfxAll(p)?pfxCssOf(p):'',p.bl?'blur('+(p.bl*(im.clientWidth||shown)
      /Math.max(1,shown)).toFixed(1)+'px)':''].filter(Boolean).join(' ');
  }
  /* a thumbnail's: the same drawing, when it is there */
  function pfxMini(im,a,s){
    if(!pfxHeavy(a.pfx)) return;
    var bl=pfxImg(im,a.pfx,pfxWide(a,s));
    if(bl) im.style.filter=(im.style.filter?im.style.filter+' ':'')
      +'blur('+(a.pfx.bl*miniHNow/SW_REF_H).toFixed(1)+'px)';
  }
  /* how wide an object's picture is, in pixels of a page 720 tall */
  function pfxWide(a,s){
    var b=fpBox(a,s);
    return Math.max(1,(a.win&&a.win.w>0)?b.w*100/a.win.w:b.w);
  }
  /* ...and in a .pptx, all of them drawn whole, from what each item there
     would have been: the picture's own original, a figure's picture */
  function pfxSources(a,s,out){
    function o(src){return (src&&out[src])||src||'';}
    function fig(ref,part){
      var it=ref?resolveRef(ref):null,n=it?framePart(it.ns,part):null,
        im=n?n.querySelector('img'):null;
      return (im&&im.src&&im.src.indexOf('data:')===0)?im.src:plotPicture(n,out);
    }
    if(a.k==='image') return [o(picSrc(a,s))];
    if(a.k==='cell') return [fig(a.ref,a.part)];
    return flipFrames(a).map(function(f){
      return o(f&&f.src?f.src:f&&f.ref?fig(f.ref,f.part):'');});
  }
  function pfxOriginals(out){
    var jobs=[];
    (pres.slides||[]).forEach(function(s){
      ((s&&s.annots)||[]).forEach(function(a){
        if(!a||!/^(image|cell|flip)$/.test(a.k)||!pfxBaked(a.pfx)) return;
        pfxSources(a,s,out).forEach(function(src){
          if(!/^data:/.test(src)) return;
          var key='jvpfx:'+pfxId(a)+':'+src;
          if(out[key]!==undefined) return;
          out[key]=null;
          jobs.push(pfxDraw(src,deep(a.pfx),pfxWide(a,s),true,!!a.pfx.hu)
            .then(function(d){if(d) out[key]=d;}).catch(function(){}));
        });
      });
    });
    return spWithin(Promise.all(jobs),30000,null).then(function(){return out;},
      function(){return out;});
  }
  function pfxId(a){
    var p=a.pfx||{},d=pfxDuo(p),t=pfxTint(p);
    return [p.bl||0,p.sh||0,d?d.map(toStr).join('/'):'',p.tc||'',p.tt||0,
      p.bl?Math.round(a.w||0):0,p.th||0,p.hu||t
        ?[t&&[t.r,t.g,t.b,t.k].join(),p.b,p.c,p.s,p.hu,p.g].join('/'):'']
      .join('|');
  }
  /* what PowerPoint has no words for, so its picture goes drawn */
  function pfxBaked(p){
    return !!(p&&(p.bl||p.sh||(p.tc&&p.tt)||p.hu||pfxTint(p)));}
  /* an image item on its way into a .pptx: PowerPoint's own duotone and
     transparent colour, or the picture drawn (and then its filters are in it) */
  function pfxPptx(a,it,note){
    var p=it.pfx,src=it.src;
    if(!p||!pfxHeavy(p)) return;
    if(pfxBaked(p)){
      var d=note.orig&&note.orig['jvpfx:'+pfxId(a)+':'+src];
      if(d){
        it.src=d;it.svg='';
        PFX_KEYS.concat('tt','ts',p.hu||pfxTint(p)
          ?['b','c','s','hu','g']:[]).forEach(function(k){delete p[k];});
        return;
      }
      ['bl','sh','tt','hu','ti','ts'].forEach(function(k){delete p[k];});
    }
    var duo=pfxDuo(p);
    if(duo) p.duo=duo.map(function(c){return toHex(c);});
    delete p.du;
    if(p.tc) p.tc=toHex(parseColor(p.tc)||{r:255,g:255,b:255});
  }
  /* ---- The doors: in Corrections, under Colour -------------------------------- */
  /* a recolour by its two colours, as PowerPoint's gallery: none, the dark and
     the light of each deck colour, sepia, black and white */
  function pfxRecolours(){
    var out=[['Sepia',['#3b2a17','#f4e6cb']],['Black and white',['#000000','#ffffff']]];
    var t=tokens(),seen={};
    ['accent','warm','lift','calm'].concat(Object.keys(t.c)).forEach(function(k){
      var v=String(t.c[k]||'').toLowerCase();
      if(!v||seen[v]||/^(page|ink|text|surface|line)$/.test(k)||out.length>9) return;
      seen[v]=1;
      out.push([(TOKEN_LABELS[k]||k)+', dark',['#000000','@'+k]]);
      out.push([(TOKEN_LABELS[k]||k)+', light',['@'+k,'#ffffff']]);
    });
    return out;
  }
  function pfxSame(d,e){return !!d&&!!e&&d[0]===e[0]&&d[1]===e[1];}
  var pfxRows=null;
  function pfxPanel(a){
    var menu=$('#fmt-pic-menu');
    if(!menu) return;
    var p=a.pfx||{};
    function now(){
      var s=pres.slides[cur],x=s?annotByIdx(s,selAnnot):null;
      return (x&&x.pfx)||{};
    }
    function sec(id,words,before){
      var h=$('#'+id);
      if(h) return h;
      var l=document.createElement('div');l.className='hd-lab';l.textContent=words;
      h=document.createElement('div');h.className='opt-row';h.id=id;
      menu.insertBefore(l,before||null);menu.insertBefore(h,before||null);
      return h;
    }
    var colLab=$('#fmt-pic-g')?$('#fmt-pic-g').previousElementSibling:null;
    var hb=sec('fmt-pic-bl','blur',colLab),hs=sec('fmt-pic-sh','sharpen',colLab);
    var foot=$('#fmt-pic-reset');
    var hr=sec('fmt-pic-du','recolour',foot),
      ht=sec('fmt-pic-tc','transparent colour',foot);
    if(!hb.querySelector('.fx-row')){
      pfxRows=[
        fxRange(hb,{id:'fmt-pic-blur',label:'',aria:'Blur',min:0,max:60,step:1,
          unit:'px',words:'pixels',tip:'0 is as taken',
          get:function(){return now().bl||0;},
          put:function(v,commit){picApply(function(q){q.bl=v;},null,!commit);}}),
        fxRange(hs,{id:'fmt-pic-sharp',label:'',aria:'Sharpen',min:0,max:100,step:1,
          unit:'%',words:'percent',tip:'Make the edges in the picture stronger',
          get:function(){return now().sh||0;},
          put:function(v,commit){picApply(function(q){q.sh=v;},null,!commit);}})];
    }
    [hb,hs,hr,ht].forEach(function(h){optSection(h,true);});
    if(pfxRows) pfxRows.forEach(function(r){r.sync();});
    /* recolour: drawn chips, each the picture in those two colours. A
       hover's preview draws this panel again, so the chips are kept and
       only marked: built again, the one under the pointer would be gone
       before its click, and the preview would stay with no undo step */
    var rec=pfxRecolours();
    var rk=rec.map(function(r){return r[0]+tokVal(r[1][0])+tokVal(r[1][1]);}).join('|');
    if(hr.__jvKey===rk&&hr.querySelector('.pfx-duos')){
      $$('.pfx-duo',hr).forEach(function(b){
        var on=b.__jvDuo?pfxSame(p.du,b.__jvDuo):!p.du;
        b.classList.toggle('on',on);b.setAttribute('aria-pressed',String(on));});
      var dw=Array.isArray(p.du)?p.du:['#000000','#ffffff'];
      $$('.pfx-well input',hr).forEach(function(w,i){
        w.value=toHex(parseColor(tokVal(dw[i]))||{r:0,g:0,b:0});});
    } else {
      hr.innerHTML='';hr.__jvKey=rk;
      var g=document.createElement('div');g.className='pfx-duos';
      var duo=function(words,d){
        var b=document.createElement('button');
        b.type='button';b.className='pfx-duo'+((d?pfxSame(p.du,d):!p.du)?' on':'');
        b.title=words;b.setAttribute('aria-label',words);b.__jvDuo=d;
        b.setAttribute('aria-pressed',String(d?pfxSame(p.du,d):!p.du));
        if(d) b.style.background='linear-gradient(90deg,'+tokVal(d[0])+','+tokVal(d[1])+')';
        else b.classList.add('is-none');
        b.addEventListener('mouseenter',function(){
          pvShow(function(x){pfxSet(x,function(q){if(d) q.du=d; else delete q.du;});});});
        b.addEventListener('mouseleave',function(){pvEnd(false);});
        b.addEventListener('click',function(e){
          e.stopPropagation();pvEnd(true);
          picApply(function(q){if(d) q.du=d.slice(); else delete q.du;});});
        g.appendChild(b);
      };
      duo('No recolour',null);
      rec.forEach(function(r){duo(r[0],r[1]);});
      hr.appendChild(g);
      [['Dark',0],['Light',1]].forEach(function(q){
        var l=document.createElement('label');l.className='pfx-well';
        l.appendChild(document.createTextNode(q[0]+' '));
        var w=document.createElement('input');w.type='color';w.className='fp-well';
        var d=Array.isArray(p.du)?p.du:['#000000','#ffffff'];
        w.value=toHex(parseColor(tokVal(d[q[1]]))||{r:0,g:0,b:0});
        w.title=q[0]==='Dark'?'The colour the dark parts are drawn in'
          :'The colour the light parts are drawn in';
        w.setAttribute('aria-label',w.title);
        function put(quiet){
          picApply(function(x){
            var e=(Array.isArray(x.du)?x.du:['#000000','#ffffff']).slice();
            e[q[1]]=w.value;x.du=e;},null,quiet);}
        w.addEventListener('input',function(){put(true);});
        w.addEventListener('change',function(){put(false);});
        l.appendChild(w);hr.appendChild(l);
      });
    }
    /* the see-through colour: picked from the picture */
    ht.innerHTML='';
    var pk=document.createElement('button');
    pk.type='button';pk.className='dbtn etm';
    pk.innerHTML=bic('dropper')+' <span></span>';
    pk.querySelector('span').textContent=p.tc?'Pick another':'Pick from the picture';
    pk.title='Click a colour in the picture to make it see-through';
    pk.addEventListener('click',function(e){
      e.stopPropagation();overlayHide(menu);pfxPick();});
    ht.appendChild(pk);
    if(p.tc){
      var sw=document.createElement('span');sw.className='pfx-tc';
      sw.style.background=p.tc;sw.title='See-through: '+p.tc;
      ht.appendChild(sw);
      optChip(ht,'Keep all',false,'Make no colour see-through',function(){
        picApply(function(q){delete q.tc;delete q.tt;});});
      fxRange(ht,{id:'fmt-pic-tt',label:'Near',aria:'How near a colour has to be',
        min:0,max:100,step:1,unit:'%',words:'percent',
        tip:'How close a colour must be to the picked colour',
        get:function(){return now().tt||0;},
        put:function(v,commit){picApply(function(q){q.tt=v;},null,!commit);}});
    }
  }
  function pfxSet(x,fn){
    if(x.k!=='image'&&x.k!=='flip'&&x.k!=='cell') return;
    var p=x.pfx?deep(x.pfx):{};
    fn(p);pfxTidy(p);
    if(Object.keys(p).length) x.pfx=p; else delete x.pfx;
  }
  /* the next press on the picture picks the colour there, of the picture as
     it came (not of what its filters draw); Escape, or a press elsewhere,
     calls it off */
  var pfxPicking=null;
  function pfxPick(){
    pfxPickEnd();
    var s=pres.slides[cur],i=selAnnot,a=s&&annotByIdx(s,i);
    if(!a) return;
    stage.classList.add('pfx-picking');
    toast('Click a colour in the picture',6000);
    var off=false;
    pfxPicking=function(e){
      /* a press off the page is for what it lands on, and ends this */
      if(e.type==='pointerdown'&&!stage.contains(e.target)){
        off=true;pfxPickEnd();}
      if(off) return;
      if(e.type==='keydown'){
        if(e.key!=='Escape') return;
        e.preventDefault();e.stopPropagation();pfxPickEnd();return;
      }
      var el=stage.querySelector('.annot-layer .an-item[data-idx="'+i+'"]'),
        im=el&&el.querySelector('img');
      e.preventDefault();e.stopPropagation();
      if(e.type!=='pointerdown') return;
      pfxPickEnd();
      if(!im) return;
      pfxColourAt(im,e.clientX,e.clientY).then(function(c){
        if(!c){toast('Click on the picture itself',4000);return;}
        picApply(function(q){q.tc=c;if(q.tt==null) q.tt=10;},
          'Colour is see-through. Adjust Near in Corrections');
      });
    };
    ['pointerdown','mousedown','click'].forEach(function(t){
      window.addEventListener(t,pfxPicking,true);});
    window.addEventListener('keydown',pfxPicking,true);
  }
  function pfxPickEnd(){
    var f=pfxPicking;pfxPicking=null;
    stage.classList.remove('pfx-picking');
    if(!f) return;
    window.removeEventListener('pointerdown',f,true);
    window.removeEventListener('keydown',f,true);
    /* the press that picked is still two events from over */
    setTimeout(function(){
      ['mousedown','click'].forEach(function(t){
        window.removeEventListener(t,f,true);});},300);
  }
  /* the colour of a picture at a place on the screen, '#rrggbb' */
  function pfxColourAt(im,cx,cy){
    /* where that is in the picture's own box: a turned or flipped picture is
       turned about its middle, which stays where it is */
    var r=im.getBoundingClientRect(),own=im.__pfx0||im.currentSrc||im.src,
      bw=im.offsetWidth||1,bh=im.offsetHeight||1,m=new DOMMatrix();
    for(var n=im;n&&n.nodeType===1;n=n.parentElement){
      var tf=getComputedStyle(n).transform;
      if(tf&&tf!=='none') m=new DOMMatrix(tf).multiply(m);
    }
    m.e=m.f=0;
    /* ...and the zoom the page is drawn at, which is nobody's transform */
    var gw=Math.abs(m.a)*bw+Math.abs(m.c)*bh,z=gw?r.width/gw:1;
    var q=m.inverse().transformPoint(new DOMPoint((cx-(r.left+r.width/2))/z,
      (cy-(r.top+r.height/2))/z));
    var px=q.x+bw/2,py=q.y+bh/2;
    return spLoad(own).then(function(p){
      var w=p.naturalWidth||1,h=p.naturalHeight||1,fit=getComputedStyle(im).objectFit;
      var x=px/bw,y=py/bh;
      if(fit==='contain'||fit==='cover'){
        var k=fit==='contain'?Math.min(bw/w,bh/h):Math.max(bw/w,bh/h);
        x=(px-(bw-w*k)/2)/(w*k);
        y=(py-(bh-h*k)/2)/(h*k);
      }
      if(!(x>=0&&y>=0&&x<1&&y<1)) return '';
      var cv=document.createElement('canvas');cv.width=cv.height=1;
      var c=cv.getContext('2d',{willReadFrequently:true});
      c.drawImage(p,-Math.floor(x*w),-Math.floor(y*h),w,h);
      var d=c.getImageData(0,0,1,1).data;
      return d[3]?toHex({r:d[0],g:d[1],b:d[2]}):'';
    }).catch(function(){return '';});
  }
