/* 48p-film-gif.js: an animated drawing as a moving picture anywhere.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- A GIF, written ----
     A GIF is the one moving picture that a PowerPoint file, a message and a
     web page all play by themselves. It has at most 256 colours, so they
     are chosen from the drawing's own; and a frame has only what changed
     since the one before, unless what is behind shows through (`clear`),
     where each frame is whole. */

  /* PURE. The colours of some pictures (RGBA bytes), `most` at most, the
     first of them `first` [r, g, b] as it is: [[r, g, b], ...] */
  function gifColours(shots,most,first){
    var n=new Float64Array(32768),R=new Float64Array(32768),
      G=new Float64Array(32768),B=new Float64Array(32768),bins=[],i;
    shots.forEach(function(px){
      for(var j=0;j<px.length;j+=4){
        var r=px[j],g=px[j+1],b=px[j+2];
        if(!px[j+3]||r===first[0]&&g===first[1]&&b===first[2]) continue;
        var k=(r>>3)<<10|(g>>3)<<5|b>>3;
        n[k]++;R[k]+=r;G[k]+=g;B[k]+=b;
      }
    });
    for(i=0;i<32768;i++) if(n[i]) bins.push([n[i],R[i]/n[i],G[i]/n[i],B[i]/n[i]]);
    /* the box of colours with the most in it and the widest is cut in two,
       until there are enough */
    function box(list){
      var lo=[1e9,1e9,1e9],hi=[-1,-1,-1],all=0;
      list.forEach(function(c){
        all+=c[0];
        for(var a=0;a<3;a++){
          lo[a]=Math.min(lo[a],c[a+1]);hi[a]=Math.max(hi[a],c[a+1]);}
      });
      var w=[hi[0]-lo[0],(hi[1]-lo[1])*1.2,hi[2]-lo[2]],
        ax=w[0]>w[1]&&w[0]>w[2]?0:w[1]>=w[2]?1:2;
      return {list:list,all:all,ax:ax,
        /* a colour few dots have is still seen: a root, not the count */
        cost:list.length>1?w[ax]*Math.pow(all,0.35):-1};
    }
    var boxes=bins.length?[box(bins)]:[];
    while(boxes.length&&boxes.length<most-1){
      var at=0;
      boxes.forEach(function(b,j){if(b.cost>boxes[at].cost) at=j;});
      var b=boxes[at],ax=b.ax+1,half=b.all/2,sum=0,c=0;
      if(b.cost<=0) break;
      b.list.sort(function(x,y){return x[ax]-y[ax];});
      while(c<b.list.length-1&&sum+b.list[c][0]<=half){sum+=b.list[c][0];c++;}
      c=Math.max(1,c);
      boxes.splice(at,1,box(b.list.slice(0,c)),box(b.list.slice(c)));
    }
    return [first.slice(0,3)].concat(boxes.map(function(b){
      var r=0,g=0,l=0;
      b.list.forEach(function(c){r+=c[0]*c[1];g+=c[0]*c[2];l+=c[0]*c[3];});
      return [Math.round(r/b.all),Math.round(g/b.all),Math.round(l/b.all)];
    }));
  }
  /* PURE. A GIF w by h in `pal` (255 colours at most), shown `rep` times (0
     for ever). frame(px, cs) adds a picture, RGBA, shown for so many
     hundredths of a second; end() is the bytes. */
  function gifWriter(w,h,pal,rep,clear){
    var NONE=255,out=new Uint8Array(1<<16),len=0;
    function byte(v){
      if(len===out.length){var o=new Uint8Array(len*2);o.set(out);out=o;}
      out[len++]=v;
    }
    function two(v){byte(v&255);byte(v>>8&255);}
    function str(t){for(var i=0;i<t.length;i++) byte(t.charCodeAt(i));}
    str('GIF89a');two(w);two(h);byte(0xf7);byte(0);byte(0);
    for(var i=0;i<256;i++){
      var c=pal[i]||[0,0,0];byte(c[0]);byte(c[1]);byte(c[2]);}
    if(rep!==1){
      byte(0x21);byte(0xff);byte(11);str('NETSCAPE2.0');byte(3);byte(1);
      two(rep?rep-1:0);byte(0);}
    /* the nearest colour there is, found once for each that is asked for */
    var near=new Int16Array(262144).fill(-1);
    function find(r,g,b){
      var best=1e9,at=0;
      for(var j=0;j<pal.length;j++){
        var p=pal[j],x=p[0]-r,y=p[1]-g,z=p[2]-b,d=2*x*x+4*y*y+3*z*z;
        if(d<best){best=d;at=j;}
      }
      return at;
    }
    var was=null,now=new Uint8Array(w*h),
      seen=new Uint32Array(4096*256),turn=0;
    function frame(px,cs){
      var x0=w,y0=h,x1=-1,y1=-1,x,y,k=0,j=0,v;
      for(y=0;y<h;y++) for(x=0;x<w;x++,k++,j+=4){
        if(!px[j+3]) v=NONE;
        else {
          var q=(px[j]>>2)<<12|(px[j+1]>>2)<<6|px[j+2]>>2;
          v=near[q];
          if(v<0) v=near[q]=find(px[j],px[j+1],px[j+2]);
        }
        now[k]=v;
        if(was&&!clear?v!==was[k]:!clear||v!==NONE){
          if(x<x0) x0=x;
          if(x>x1) x1=x;
          if(y<y0) y0=y;
          y1=y;
        }
      }
      if(x1<0){x0=y0=x1=y1=0;}              /* nothing new: one dot */
      byte(0x21);byte(0xf9);byte(4);byte(clear?9:5);two(cs);byte(NONE);byte(0);
      byte(0x2c);two(x0);two(y0);two(x1-x0+1);two(y1-y0+1);byte(0);
      code(x0,y0,x1,y1);
      if(!was) was=new Uint8Array(w*h);
      was.set(now);
    }
    /* what a dot of this frame is: none where it is as it was */
    function dot(k){
      return was&&!clear&&was[k]===now[k]?NONE:now[k];}
    function code(x0,y0,x1,y1){
      var bits=0,held=0,at,size=9,next=258,pre=-1;
      byte(8);
      at=len;byte(0);
      function put(c){
        held|=c<<bits;bits+=size;
        while(bits>=8){
          byte(held&255);held>>=8;bits-=8;
          if(len-at===256){out[at]=255;at=len;byte(0);}
        }
      }
      turn++;
      put(256);
      for(var y=y0;y<=y1;y++) for(var x=x0;x<=x1;x++){
        var c=dot(y*w+x);
        if(pre<0){pre=c;continue;}
        /* seen: which clearing it is from, and the code */
        var e=pre<<8|c,s=seen[e];
        if(s>>>12===turn){pre=s&4095;continue;}
        put(pre);
        if(next<4096){
          if(next===1<<size&&size<12) size++;
          seen[e]=turn<<12|next++;
        } else {put(256);size=9;next=258;turn++;}
        pre=c;
      }
      put(pre);
      if(next===1<<size&&size<12) size++;
      put(257);
      if(bits>0) byte(held&255);
      out[at]=len-at-1;
      if(out[at]) byte(0);
      if(turn>1e6){seen.fill(0);turn=0;}
    }
    return {frame:frame,end:function(){byte(0x3b);return out.slice(0,len);},
      size:function(){return len;}};
  }

  /* ---- A drawing as one ---- */
  /* PURE. The moments of a GIF of film m {dur, rep, back}: {cs, ks}, cs
     hundredths of a second each, `most` of them at most */
  function gifMoments(m,most){
    var one=m.dur*(m.back?2:1),cs=Math.max(5,Math.ceil(one*100/most)),
      n=Math.max(2,Math.round(one*100/cs)),ks=[],i,k;
    /* round and round, the last is not the first again */
    for(i=0;i<n;i++){
      k=m.rep===1?i/(n-1):i/n;
      ks.push(m.back?1-Math.abs(2*k-1):k);
    }
    return {cs:cs,ks:ks};
  }
  /* picture `a` of slide s as the bytes of a GIF: `o` {wide, most moments,
     clear}; `say(done, of)`. Null when it cannot be read. */
  function flmGif(a,s,o,say){
    var m=flmPlays(a.film,s),K=flmKit();
    if(!m) return Promise.resolve(null);
    var w=Math.max(16,Math.round(o.wide/2)*2),
      h=Math.max(16,Math.round(w*m.h/K.W/2)*2),T=gifMoments(m,o.most),
      cv=document.createElement('canvas'),pad=document.createElement('canvas'),
      bg=K.rgb(pageBgOf(s)||'#ffffff',flmPal(s));
    cv.width=w;cv.height=h;
    var g=cv.getContext('2d',{willReadFrequently:true});
    function shot(k){
      g.globalCompositeOperation='source-over';
      g.clearRect(0,0,w,h);
      K.paint(g,K.at(m.F,k,m.dur),w/K.W,m.s,m.pal,function(x,y){
        if(x>pad.width) pad.width=x;
        if(y>pad.height) pad.height=y;
        return pad;
      });
      var px;
      if(o.clear){
        /* dots there is something in, on the page's colour; the rest none */
        px=g.getImageData(0,0,w,h);
        var d=px.data;
        for(var j=0;j<d.length;j+=4){
          var q=d[j+3]/255;
          if(q>=0.12){
            for(var c=0;c<3;c++) d[j+c]=Math.round(d[j+c]*q+bg[c]*(1-q));
            d[j+3]=255;
          } else d[j+3]=0;
        }
        return d;
      }
      g.globalCompositeOperation='destination-over';
      g.fillStyle=K.hex(bg);g.fillRect(0,0,w,h);
      return g.getImageData(0,0,w,h).data;
    }
    var some=[],n=Math.min(9,T.ks.length),i;
    for(i=0;i<n;i++) some.push(shot(T.ks[Math.round(i*(T.ks.length-1)
      /Math.max(1,n-1))]));
    var W=gifWriter(w,h,gifColours(some,255,bg.map(Math.round)),m.rep,o.clear);
    some=null;i=0;
    function next(){
      var t=performance.now();
      while(i<T.ks.length&&performance.now()-t<40) W.frame(shot(T.ks[i++]),T.cs);
      if(say) say(i,T.ks.length);
      return i<T.ks.length?xpBreath().then(next):W.end();
    }
    return next();
  }
  /* saved from its pane or its menu */
  var gifGoing=false;
  function flmGifSave(a,s){
    if(gifGoing||!isFilm(a)) return;
    gifGoing=true;
    toast('Making the GIF\u2026',60000);
    flmGif(a,s,{wide:Math.min(960,Math.round(960*Math.sqrt(1.5
      *Math.min(1.5,flmOpt(a.film).h/10000)))),most:260},function(i,n){
      toast('Making the GIF: '+Math.round(100*i/n)+'%',60000);
    }).then(function(bytes){
      gifGoing=false;
      if(!bytes){toast('This drawing could not be read');return;}
      var name=spSafe(a.name||'drawing')+'.gif',el=document.createElement('a');
      el.href=URL.createObjectURL(new Blob([bytes],{type:'image/gif'}));
      el.download=name;
      document.body.appendChild(el);el.click();el.remove();
      setTimeout(function(){URL.revokeObjectURL(el.href);},4000);
      toast('Saved as '+name+' ('+(bytes.length/1048576).toFixed(1)+' MB)',6000);
    },function(e){
      gifGoing=false;
      toast('The GIF could not be made: '+String(e&&e.message||e),7000);
    });
  }
  /* ...and in a .pptx, where it moves as the slide is shown. What lies
     behind it shows through unless that is the page's one colour. */
  function flmPptx(out,jobs){
    var line=Promise.resolve();
    (pres.slides||[]).forEach(function(s){
      (s.annots||[]).forEach(function(a,i){
        if(!isFilm(a)||a.hide) return;
        var src=picSrc(a,s);
        if(!src||out[src]) return;
        out[src]=null;
        /* one after another: each fills the memory it needs. In the colours
           of the file it is in, whatever is open by then (asNow). */
        line=line.then(asNow(function(){
          return flmGif(a,s,{wide:Math.max(240,Math.min(860,
            Math.round(1280*(a.w||30)/100))),most:110,
            clear:flmBehind(a,s,i)});
        })).then(function(b){
          if(!b) return;
          var t='';
          for(var j=0;j<b.length;j+=8192)
            t+=String.fromCharCode.apply(null,b.subarray(j,j+8192));
          out[src]='data:image/gif;base64,'+btoa(t);
        },function(){});
        jobs.push(line);
      });
    });
  }
  /* is there anything behind it but the page's own colour? */
  function flmBehind(a,s,i){
    var mm=mastOf(s);
    if(s.bgp||mm&&(mm.bgp||(mm.annots||[]).length)) return true;
    var b=anchorPos(a,a.w,a.h);
    return (s.annots||[]).slice(0,i).some(function(x){
      if(!x||x.hide) return false;
      if(x.k==='arrow') return true;
      var c=anchorPos(x,x.w,x.h),h=x.h||20;
      return c.x<b.x+(a.w||30)&&b.x<c.x+(x.w||30)
        &&c.y<b.y+(a.h||24)&&b.y<c.y+h;
    });
  }
