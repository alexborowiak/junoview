/* 57u2-logbook-docx-looks.js: how the things Word draws look.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- The looks of a Word drawing ----
     A shape's fill (a colour, a gradient, a pattern or a picture), the
     outline of one drawn by hand, the way a connector goes, a shadow and
     the other effects, a border, how words are bent, and a picture's shape
     and corrections: what notebook/pptx_read.py reads from a .pptx, kept
     in the same fields. 57u asks for them. */
  function dxuNum(el,k,def){
    var v=el&&el.getAttribute(k);
    return v==null||v===''||!isFinite(+v)?def||0:+v;
  }
  function dxuR(v,by){return Math.round(v*by)/by;}
  /* {fill: a colour or '', grad, fp, op: how solid}; `def` is the colour of
     the shape's style, for one that says none */
  function dxuFill(sp,def,cx){
    var el=dxuKids(sp).filter(function(c){
        return /^(no|solid|grad|patt|blip)Fill$/.test(c.localName);})[0],
      out={fill:def,op:1};
    if(!el) return out;
    var n=el.localName;
    if(n==='noFill') out.fill='';
    else if(n==='solidFill'){
      out.fill=dxuColour(el,cx.theme)||def;
      if(out.fill) out.op=dxuSolid(el);
    } else if(n==='gradFill'){
      out.grad=dxuGrad(el,cx);
      out.fill=dxuColour(dxuNs(el,DXU_A,'gs')[0]||el,cx.theme)||def;
    } else if(n==='pattFill'){
      var f=dxuKid(el,DXU_A,'fgClr'),b=dxuKid(el,DXU_A,'bgClr');
      out.fp=fpNorm({k:'pat',p:el.getAttribute('prst')||'pct50',
        f:(f&&dxuColour(f,cx.theme))||'#000000',
        b:(b&&dxuColour(b,cx.theme))||'#ffffff'});
      out.fill=(f&&dxuColour(f,cx.theme))||def;
      if(f) out.op=dxuSolid(f);
    } else {
      out.fp=dxuPicFill(el,cx);
      out.fill=out.fp?'#888888':def;
      out.op=dxuNum(dxuNs(el,DXU_A,'alphaModFix')[0],'amt',100000)/100000;
    }
    return out;
  }
  function dxuGrad(gf,cx){
    var ss=dxuNs(gf,DXU_A,'gs').map(function(g){
      var c=dxuColour(g,cx.theme),o=dxuSolid(g);
      return c&&{o:dxuR(dxuNum(g,'pos')/1e5,1e3),c:o<0.999
        ?c+('0'+Math.round(o*255).toString(16)).slice(-2):c};
    }).filter(Boolean).sort(function(a,b){return a.o-b.o;});
    if(ss.length<2) return null;
    var g={type:'linear',stops:ss,a:ss[0].c,b:ss[ss.length-1].c},
      way=dxuKid(gf,DXU_A,'path'),r=way&&dxuKid(way,DXU_A,'fillToRect');
    if(!way){
      g.ang=dxuR(dxuNum(dxuKid(gf,DXU_A,'lin'),'ang')/60000,10)%360;
      return g;
    }
    g.type='radial';
    [['cx','l','r'],['cy','t','b']].forEach(function(q){
      var at=dxuR((dxuNum(r,q[1])+1e5-dxuNum(r,q[2]))/2000,10);
      if(r&&at!==50) g[q[0]]=Math.max(0,Math.min(100,at));
    });
    return g;
  }
  /* a picture that fills a shape: cut to cover it, or tiled at its size */
  function dxuPicFill(el,cx){
    var m=cx.media(el);
    if(!m) return null;
    var bytes=exifPlain(m.bytes),d=picSizeIn(bytes),
      fp={k:'pic',src:'data:'+m.mime+';base64,'+dxiB64(bytes),
        w:d[0]||100,h:d[1]||100},
      tile=dxuKid(el,DXU_A,'tile'),sr=dxuKid(el,DXU_A,'srcRect'),
      fr=dxuNs(el,DXU_A,'fillRect')[0];
    if(tile){
      /* (a page's own pixel is a slide's, at the size of the page) */
      var s=dxuNum(tile,'sx',1e5)/1e3;
      fp.t=1;fp.s=Math.round(s/(cx.ph/190.5));
      [['x','tx',fp.w],['y','ty',fp.h]].forEach(function(q){
        var step=q[2]*9525*s/100;
        fp[q[0]]=step?Math.round(dxuNum(tile,q[1])/step*100)%100:0;});
    } else [['x','l','r'],['y','t','b']].forEach(function(q){
      /* what is cut off, or hangs over the shape's edge */
      function cut(k){return Math.max(0,dxuNum(sr,k),-dxuNum(fr,k));}
      var a=cut(q[1]),b=cut(q[2]);
      if(a+b) fp[q[0]]=Math.round((a/(a+b)-0.5)*200);
    });
    return fpNorm(fp);
  }
  /* a photo's bytes the way up Office shows them, whatever their own note
     asks for */
  function exifPlain(bytes){
    var note=exifNote(bytes);
    if(!note||!(note.v>1)) return bytes;
    bytes=bytes.slice();
    bytes[note.at]=note.le?1:0;bytes[note.at+1]=note.le?0:1;
    return bytes;
  }
  /* An outline drawn by hand, in shares of its box: each stroke's points
     (`pts`, its curves cut into short straight pieces), where its pieces
     meet (`ends`), and whether it is `closed`, `filled`, and `smooth`: a
     line the editor draws through its ends by itself (drawSegC) */
  function dxuOutline(cust,W,H){
    var out=[];
    dxuNs(cust,DXU_A,'path').forEach(function(path){
      var w=dxuNum(path,'w')||W||1,h=dxuNum(path,'h')||H||1,cur=null,pos=[0,0];
      dxuKids(path).forEach(function(seg){
        var t=seg.localName,to=dxuNs(seg,DXU_A,'pt').map(function(q){
          return [dxuNum(q,'x')/w,dxuNum(q,'y')/h];}),more;
        if(t==='moveTo'){if(to.length){cur=null;pos=to[0];}return;}
        if(t==='close'){
          if(cur){cur.closed=true;pos=cur.pts[0];}
          cur=null;return;
        }
        if(!cur) out.push(cur={pts:[pos],ends:[pos],ctrl:[],closed:false,
          filled:path.getAttribute('fill')!=='none'});
        more=t==='arcTo'?dxuArc(pos,seg,w,h)
          :/^(cubic|quad)BezTo$/.test(t)&&to.length>1?dxuBezier([pos].concat(to))
          :to.slice(-1);
        if(!more.length) return;
        cur.ctrl.push(t==='cubicBezTo'?to:null);
        cur.pts=cur.pts.concat(more);
        pos=more[more.length-1];
        cur.ends.push(pos);
      });
    });
    out.forEach(function(s){
      s.smooth=s.ends.length>2&&s.ctrl.every(function(c,i){
        var p=s.ends,a=p[Math.max(0,i-1)],z=p[Math.min(p.length-1,i+2)];
        return !!c&&[0,1].every(function(k){
          return Math.abs(c[0][k]-p[i][k]-(p[i+1][k]-a[k])/6)<=0.002
            &&Math.abs(c[1][k]-p[i+1][k]+(z[k]-p[i][k])/6)<=0.002;});});
      ['pts','ends'].forEach(function(k){
        s[k]=s[k].map(function(q){return [dxuR(q[0],1e4),dxuR(q[1],1e4)];});});
    });
    return out.filter(function(s){return s.pts.length>1;});
  }
  /* a curve's points after its first, close enough to look like it */
  function dxuBezier(p){
    var far=0,out=[];
    for(var i=0;i<p.length-2;i++) [0,1].forEach(function(k){
      far=Math.max(far,Math.abs(p[i][k]-2*p[i+1][k]+p[i+2][k]));});
    var n=Math.max(1,Math.min(16,Math.ceil(Math.sqrt(far/0.003))));
    function on(q,t){
      return q.length<2?q[0]:on(q.slice(1).map(function(b,j){
        return [q[j][0]+(b[0]-q[j][0])*t,q[j][1]+(b[1]-q[j][1])*t];}),t);
    }
    for(var j=1;j<=n;j++) out.push(on(p,j/n));
    return out;
  }
  /* the same for an arc: its angles are seen from the middle, and the steps
     are even in the circle its ellipse is made from */
  function dxuArc(from,seg,w,h){
    var rx=dxuNum(seg,'wR'),ry=dxuNum(seg,'hR'),R=Math.PI/180,
      st=dxuNum(seg,'stAng')/60000*R,sw=dxuNum(seg,'swAng')/60000*R,out=[];
    function round(a){
      var k=Math.atan2(rx*Math.sin(a),ry*Math.cos(a));
      return k+2*Math.PI*Math.round((a-k)/(2*Math.PI));
    }
    function on(k){return [rx/w*Math.cos(k),ry/h*Math.sin(k)];}
    var a=round(st),b=round(st+sw),o=on(a),
      n=Math.max(2,Math.min(48,Math.ceil(Math.abs(b-a)/R/7.5)));
    for(var i=1;i<=n;i++){
      var q=on(a+(b-a)*i/n);
      out.push([from[0]-o[0]+q[0],from[1]-o[1]+q[1]]);
    }
    return out;
  }
  /* the points a connector passes on its way across its box: an elbow's
     corners, or a curved one's points */
  function dxuRoute(prst,adj){
    var v=['adj1','adj2','adj3'].map(function(k){
        return (adj[k]==null?50000:adj[k])/1e5;}),a=v[0],b=v[1],c=v[2],
      m=/^(bent|curved)Connector([2-5])$/.exec(prst);
    if(!m) return [];
    return (m[1]==='bent'?{2:[[1,0]],3:[[a,0],[a,1]],4:[[a,0],[a,b],[1,b]],
        5:[[a,0],[a,b],[c,b],[c,1]]}
      :{2:[[0.6875,0.3125]],3:[[0.437*a,0.061],[0.914*a,0.316],[a,0.5],
          [0.086+0.914*a,0.684],[0.563+0.437*a,0.939]],
        4:[[a,b/2],[(1+3*a)/4,b]],
        5:[[a,b/2],[(a+c)/2,b],[c,(1+b)/2]]})[m[2]];
  }
  /* its outer shadow, in the units of a page 720 tall. One that does not
     turn with the thing has the page's direction: its turn, then its
     mirroring, undone. (`a` has its turn, mirroring and shape by now.) */
  function dxuShadow(a,sp,cx){
    var fx=sp&&dxuKid(sp,DXU_A,'effectLst'),sh=fx&&dxuKid(fx,DXU_A,'outerShdw'),
      per=DX_EMU_MM*cx.ph/720;
    if(!sh||!SHADOWABLE[a.k]) return;
    var ang=dxuNum(sh,'dir')/60000;
    if(/^(0|false)$/.test(sh.getAttribute('rotWithShape')||'')){
      ang-=a.rot||0;
      if(shadowMirrors(a)){
        if(a.flipH) ang=180-ang;
        if(a.flipV) ang=-ang;
      }
    }
    var s=shadowNorm({ang:ang,d:dxuNum(sh,'dist')/per,
      b:dxuNum(sh,'blurRad')/per,a:dxuSolid(sh),c:dxuColour(sh,cx.theme)});
    if(s) a.shadow=s;
  }
  /* What else an object wears (45f): its glow, soft edges and reflection,
     in the same units, and of `more` {line: dxuEdge's, rad} what its kind
     can have */
  function dxuLooks(a,sp,cx,more){
    var fx=sp&&dxuKid(sp,DXU_A,'effectLst'),per=DX_EMU_MM*cx.ph/720,
      it=Object.assign({t:a.k},more);
    function kid(n){return fx&&dxuKid(fx,DXU_A,n);}
    var g=kid('glow'),r=kid('reflection'),s=kid('softEdge');
    if(g) it.glow={b:dxuNum(g,'rad')/per,a:dxuSolid(g),
      c:dxuColour(g,cx.theme)};
    if(r) it.refl={s:dxuNum(r,'endPos',1e5)/1e5,a:dxuNum(r,'stA',1e5)/1e5,
      d:dxuNum(r,'dist')/per,b:dxuNum(r,'blurRad')/per};
    if(s) it.soft=dxuR(dxuNum(s,'rad')/per,10);
    if(it.rad==null) delete it.rad;
    pptLooks(a,it);
  }
  /* a border, as a .pptx's is read; null where no colour is said for one */
  function dxuEdge(sp,cx){
    var ln=sp&&dxuKid(sp,DXU_A,'ln'),fill=ln&&dxuKid(ln,DXU_A,'solidFill'),
      dash=fill&&dxuKid(ln,DXU_A,'prstDash');
    return fill?{color:dxuColour(fill,cx.theme),alpha:dxuSolid(fill),
      swPct:dxuNum(ln,'w',9525)/DX_EMU_MM/cx.ph*100,
      dash:dash?dash.getAttribute('val'):''}:null;
  }
  /* how round a rounded rectangle's corners are, of one W by H mm: Word
     keeps a share of its shorter side */
  function dxuRad(geom,W,H,cx){
    var k=dxuAdj(geom).adj;
    k=Math.max(0,Math.min(50000,k==null?16667:k))/1e5;
    return dxuR(k*Math.min(W,H)/cx.ph*720,10);
  }
  /* ---- Words bent to a shape ----
     {prst, adj, ar}, and of one a logbook was saved with `look`, what its
     box had here (twpFromPptx), while the shape and its size are still as
     they were written. */
  var DXU_JV='https://junoview.com/ns/2026';
  function dxuWarp(wsp,cx){
    var bp=dxuKid(wsp,DXU_WPS,'bodyPr'),
      el=bp&&dxuKid(bp,DXU_A,'prstTxWarp'),ext=dxuNs(wsp,DXU_A,'ext')[0],
      prst=el&&el.getAttribute('prst')||'',W,top=wsp,as;
    if(!prst||prst==='textNoShape') return null;
    W={prst:prst,adj:dxuAdj(el),ar:dxuR(cx.pw/cx.ph,1e4)};
    while(top&&!/^(anchor|inline)$/.test(top.localName)) top=top.parentNode;
    as=[prst,Object.keys(W.adj).map(function(k){return W.adj[k];}).join()]
      .concat(ext?[ext.getAttribute('cx'),ext.getAttribute('cy')]:[])
      .join('|');
    (top?dxuNs(top,DXU_JV,'warp'):[]).forEach(function(n){
      var d=n.getAttribute('d')||'',q=null;
      if(n.getAttribute('as')!==as||d.length>4000) return;
      try{q=JSON.parse(d);}catch(e){}
      if(q&&typeof q==='object') W.look=q;
    });
    return W;
  }
  /* ---- What all of a box's words share ----
     Word says how words look run by run. What every word of a text box has
     is the box's own here: their size, colour, typeface and effects, bold,
     italic, underlined or struck through, the side they are on, how far
     apart their lines are and the room after each paragraph. `ps` are its
     paragraphs, which are left with what is theirs alone. */
  function dxuWhole(a,ps,cx){
    var words=[],roots=ps.map(function(p){
      var t=document.createElement('template'),w,q;
      t.innerHTML=p.h;
      w=document.createTreeWalker(t.content,4);
      while((q=w.nextNode())) if(q.data.trim()) words.push({q:q,p:p});
      return t;
    }),said=ps.filter(function(p){return paraPlain(p.h).trim();}),v;
    if(!words.length||ps.some(function(p){return p.st||p.tbl||p.obj;})) return;
    /* what `get` finds on the nearest element round each word that has it,
       where it is one thing for all of them */
    function all(get){
      var vs=words.map(function(w){
        for(var e=w.q.parentElement,x;e;e=e.parentElement)
          if((x=get(e,w.p))) return x;
        return get(null,w.p)||'';});
      return vs.every(function(x){return x===vs[0];})?vs[0]:'';
    }
    function each(sel,fn){
      roots.forEach(function(t){
        [].slice.call(t.content.querySelectorAll(sel)).forEach(fn);});}
    function off(attr){
      each('['+attr+']',function(x){x.removeAttribute(attr);dxiBare(x);});}
    if((v=all(function(e){return e&&e.getAttribute('data-font');}))){
      a.font=v;off('data-font');}
    if((v=all(function(e){return e&&e.getAttribute('data-tfx');}))){
      Object.assign(a,tfxParse(v));off('data-tfx');}
    [['b','b'],['i','i'],['u','u'],['s','strike']].forEach(function(k){
      if(!all(function(e){return e&&e.tagName.toLowerCase()===k[0];})) return;
      a[k[1]]=1;
      each(k[0],dxiOut);
    });
    v=all(function(e,p){
      return e?dxHex(e.style.color):dxHex(p.wc||'');});
    if(v){
      a.color='#'+v.toLowerCase();
      each('[style*="color"]',function(x){x.style.color='';dxiBare(x);});
      ps.forEach(function(p){delete p.wc;});
    }
    /* (a point's words say their size on their paragraph) */
    v=+all(function(e,p){
      var z=e?parseFloat(e.style.fontSize):1;
      return z>0?String(dxuR(z*(p.wz||1),100)):'';});
    if(v>0&&Math.abs(v-1)>0.02&&a.size){
      a.size=dxuR(a.size*v,1e3);
      each('[style*="font-size"]',function(x){
        x.style.fontSize='';dxiBare(x);});
      ps.forEach(function(p){
        delete p.wz;
        ['li','lg'].forEach(function(k){if(p[k]!=null) p[k]=dxuR(p[k]/v,100);});
      });
      ['paft','pspace','ind'].forEach(function(k){
        if(a[k]) a[k]=dxuR(a[k]/v,1e3);});
    }
    v=said[0].al;
    if(v&&said.every(function(p){return p.al===v;})){
      a.align={c:'center',r:'right',j:'justify'}[v];
      ps.forEach(function(p){delete p.al;});
    }
    /* (a paragraph's line spacing is in lines of 1.2, its room in points) */
    v=ps[0].lh;
    if(v&&ps.every(function(p){return p.lh===v;})){
      if(Math.abs(v*1.2-(a.lh||1.35))>0.01) a.lh=dxuR(v*1.2,1e3);
      ps.forEach(function(p){delete p.lh;});
    }
    v=ps[0].sa;
    if(v!=null&&a.size&&ps.every(function(p){return p.sa===v;})){
      a.paft=dxuR(v/(a.size/100*cx.ph/25.4*72),1e3);
      if(!a.paft) delete a.paft;
      ps.forEach(function(p){delete p.sa;});
    }
    ps.forEach(function(p,i){p.h=roots[i].innerHTML;});
  }
  /* a picture cut to a shape, how see-through it is, its corrections, its
     border, its corners (of one that says how round) and its effects */
  var DXU_CUT={ellipse:'ellipse',roundRect:'round',triangle:'triangle',
    diamond:'diamond',pentagon:'pentagon',hexagon:'hexagon',star5:'star',
    rightArrow:'arrow'};
  function dxuPicLook(a,sp,blip,cx){
    function kid(el,n){return el&&dxuKid(el,DXU_A,n);}
    var geom=kid(sp,'prstGeom'),ln=kid(sp,'ln'),
      round=!!geom&&geom.getAttribute('prst')==='roundRect'
        &&dxuAdj(geom).adj!=null,
      shape=geom&&!round&&DXU_CUT[geom.getAttribute('prst')],p={},
      thin=dxuNum(kid(blip,'alphaModFix'),'amt',1e5)/1e5,
      two=kid(blip,'duotone'),from=kid(blip,'clrChange'),lum=kid(blip,'lum');
    if(shape) a.crop={shape:shape};
    if(thin<1) a.op=dxuR(thin,1e3);
    if(two) p.du=dxuKids(two).map(function(c){
      var w=c.ownerDocument.createElementNS(DXU_A,'c');
      w.appendChild(c.cloneNode(true));
      return dxuColour(w,cx.theme);});
    if(from&&dxuSolid(kid(from,'clrTo')||from)===0)
      p.tc=dxuColour(kid(from,'clrFrom')||from,cx.theme);
    p.b=dxuNum(lum,'bright')/1e3;p.c=dxuNum(lum,'contrast')/1e3;
    p.g=kid(blip,'grayscl')?1:0;
    pfxTidy(p);
    if(Object.keys(p).length) a.pfx=p;
    if(kid(ln,'gradFill')||kid(ln,'pattFill')) cx.lose('border of a picture');
    dxuShadow(a,sp,cx);
    dxuLooks(a,sp,cx,{line:dxuEdge(sp,cx),
      rad:round?dxuRad(geom,a.w/100*cx.pw,a.h/100*cx.ph,cx):null});
  }
