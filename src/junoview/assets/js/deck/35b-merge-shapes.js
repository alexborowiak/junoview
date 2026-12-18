/* 35b-merge-shapes.js: joining and cutting shapes, as PowerPoint's Merge
   Shapes does: Union, Subtract, Intersect and Exclude.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Outlines as polygons ----
     A shape is first a list of regions in page millimetres, each region a
     list of closed rings whose inside is where they wind round a point
     (nonzero, as SVG fills a path). A curve is cut into straight pieces a
     fraction of a millimetre long, so the polygon follows the drawing.
     Everything down to the next banner is pure, and
     tests/test_merge_shapes.py runs it. */
  /* SVG path data as rings of points. Absolute M L H V C Q Z only: that is
     what the shape table (shpGeo) and the older shapes (SHAPE_PATHS)
     write. `seg` is the longest straight piece a curve is cut into. */
  function shbFlatD(d,seg){
    var tk=String(d||'').match(/[MLHVCQZ]|-?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?/g)||[];
    var rings=[],ring=null,i=0,cmd='',x=0,y=0,sx=0,sy=0;
    seg=seg>0?seg:1;
    function num(){var v=+tk[i++];return isFinite(v)?v:0;}
    function end(){
      if(ring){
        var f=ring[0],l=ring[ring.length-1];
        if(ring.length>1&&f[0]===l[0]&&f[1]===l[1]) ring.pop();
        if(ring.length>2) rings.push(ring);
      }
      ring=null;
    }
    function to(px,py){
      if(!ring) ring=[[x,y]];
      ring.push([px,py]);x=px;y=py;
    }
    function bez(P){
      var len=0,k;
      for(k=1;k<P.length;k++)
        len+=Math.sqrt(Math.pow(P[k][0]-P[k-1][0],2)
          +Math.pow(P[k][1]-P[k-1][1],2));
      var n=Math.max(2,Math.min(256,Math.ceil(len/seg)));
      for(k=1;k<=n;k++){
        var t=k/n,u=1-t;
        if(P.length===4)
          to(u*u*u*P[0][0]+3*u*u*t*P[1][0]+3*u*t*t*P[2][0]+t*t*t*P[3][0],
            u*u*u*P[0][1]+3*u*u*t*P[1][1]+3*u*t*t*P[2][1]+t*t*t*P[3][1]);
        else
          to(u*u*P[0][0]+2*u*t*P[1][0]+t*t*P[2][0],
            u*u*P[0][1]+2*u*t*P[1][1]+t*t*P[2][1]);
      }
    }
    while(i<tk.length){
      var t=tk[i];
      if(/[A-Z]/.test(t)){
        cmd=t;i++;
        if(cmd==='Z'){end();x=sx;y=sy;continue;}
      } else if(!cmd){i++;continue;}
      if(i>=tk.length) break;
      if(cmd==='M'){end();x=num();y=num();sx=x;sy=y;ring=[[x,y]];cmd='L';}
      else if(cmd==='L') to(num(),num());
      else if(cmd==='H') to(num(),y);
      else if(cmd==='V') to(x,num());
      else if(cmd==='C') bez([[x,y],[num(),num()],[num(),num()],[num(),num()]]);
      else if(cmd==='Q') bez([[x,y],[num(),num()],[num(),num()]]);
      else i++;
    }
    end();
    return rings;
  }
  /* an ellipse as a ring, no point of its edge further than `sag` from
     the curve */
  function shbEllipse(cx,cy,rx,ry,sag){
    var r=Math.max(rx,ry,1e-9),c=1-Math.min(1,(sag>0?sag:0.01)/r);
    var n=Math.max(32,Math.min(512,Math.ceil(Math.PI/Math.acos(c))));
    var out=[];
    for(var k=0;k<n;k++){
      var t=2*Math.PI*k/n;
      out.push([cx+rx*Math.cos(t),cy+ry*Math.sin(t)]);
    }
    return out;
  }
  /* Points closer than a ten-thousandth of a millimetre are one point, so
     where two edges cross is the same point on both. */
  var SHB_GRID=1e4;
  function shbSnap(v){return Math.round(v*SHB_GRID)/SHB_GRID;}
  /* every edge of some polygons, snapped; `g` says whose (polygon:region) */
  function shbEdges(polys){
    var out=[];
    polys.forEach(function(poly,pi){
      (poly||[]).forEach(function(reg,ri){
        (reg||[]).forEach(function(ring){
          var n=ring.length;
          for(var k=0;k<n;k++){
            var p=ring[k],q=ring[(k+1)%n];
            var a=[shbSnap(p[0]),shbSnap(p[1])],b=[shbSnap(q[0]),shbSnap(q[1])];
            if(a[0]===b[0]&&a[1]===b[1]) continue;
            out.push({a:a,b:b,sp:[],g:pi+':'+ri,
              x0:Math.min(a[0],b[0]),x1:Math.max(a[0],b[0]),
              y0:Math.min(a[1],b[1]),y1:Math.max(a[1],b[1])});
          }
        });
      });
    });
    return out;
  }
  /* where two edges meet, written on both as a point to cut them at. An
     end that lies on the other edge cuts it there; two edges along one
     line cut each other at each other's ends. */
  function shbHit(E,F,eps){
    var rx=E.b[0]-E.a[0],ry=E.b[1]-E.a[1],sx=F.b[0]-F.a[0],sy=F.b[1]-F.a[1];
    var qx=F.a[0]-E.a[0],qy=F.a[1]-E.a[1];
    var lr=Math.sqrt(rx*rx+ry*ry),ls=Math.sqrt(sx*sx+sy*sy);
    var den=rx*sy-ry*sx,et=eps/lr,eu=eps/ls,p,t,u,k,v;
    if(Math.abs(den)>1e-9*lr*ls){
      t=(qx*sy-qy*sx)/den;u=(qx*ry-qy*rx)/den;
      if(t<-et||t>1+et||u<-eu||u>1+eu) return;
      p=t<=et?E.a:t>=1-et?E.b:u<=eu?F.a:u>=1-eu?F.b
        :[shbSnap(E.a[0]+t*rx),shbSnap(E.a[1]+t*ry)];
      if(t>et&&t<1-et) E.sp.push(p);
      if(u>eu&&u<1-eu) F.sp.push(p);
      return;
    }
    if(Math.abs(qx*ry-qy*rx)>eps*lr) return;   /* side by side, apart */
    var fe=[F.a,F.b],ee=[E.a,E.b];
    for(k=0;k<2;k++){
      v=((fe[k][0]-E.a[0])*rx+(fe[k][1]-E.a[1])*ry)/(lr*lr);
      if(v>et&&v<1-et) E.sp.push(fe[k]);
      v=((ee[k][0]-F.a[0])*sx+(ee[k][1]-F.a[1])*sy)/(ls*ls);
      if(v>eu&&v<1-eu) F.sp.push(ee[k]);
    }
  }
  /* the edges cut wherever they meet, so no two cross: each piece once,
     whichever polygon it came from */
  function shbSplit(edges,eps){
    var ord=edges.slice().sort(function(m,n){return m.x0-n.x0;});
    for(var i=0;i<ord.length;i++){
      var E=ord[i];
      for(var j=i+1;j<ord.length;j++){
        var F=ord[j];
        if(F.x0>E.x1+eps) break;
        if(F.y0>E.y1+eps||F.y1<E.y0-eps) continue;
        shbHit(E,F,eps);
      }
    }
    var seen={},out=[];
    edges.forEach(function(E){
      var rx=E.b[0]-E.a[0],ry=E.b[1]-E.a[1];
      function along(p){return (p[0]-E.a[0])*rx+(p[1]-E.a[1])*ry;}
      var pts=[E.a].concat(E.sp.sort(function(p,q){return along(p)-along(q);}),
        [E.b]);
      for(var k=0;k+1<pts.length;k++){
        var a=pts[k],b=pts[k+1];
        if(a[0]===b[0]&&a[1]===b[1]) continue;
        var ka=a[0]+','+a[1],kb=b[0]+','+b[1];
        var key=ka<kb?ka+'|'+kb:kb+'|'+ka;
        if(seen[key]) continue;
        seen[key]=1;out.push([a,b]);
      }
    });
    return out;
  }
  /* is p inside each of the two polygons: [first, second]. Each region
     counts the edges that wind round p; any region that winds is inside. */
  function shbWind(edges,p){
    var w={},px=p[0],py=p[1],out=[false,false];
    for(var k=0;k<edges.length;k++){
      var e=edges[k],a=e.a,b=e.b,c=0;
      if(e.y1<py||e.y0>py) continue;
      var side=(b[0]-a[0])*(py-a[1])-(px-a[0])*(b[1]-a[1]);
      if(a[1]<=py){if(b[1]>py&&side>0) c=1;}
      else if(b[1]<=py&&side<0) c=-1;
      if(c) w[e.g]=(w[e.g]||0)+c;
    }
    Object.keys(w).forEach(function(g){if(w[g]) out[+g.charAt(0)]=true;});
    return out;
  }
  /* what each operation keeps, from inside the first and the second */
  function shbKeep(op,a,b){
    return op==='union'?(a||b):op==='intersect'?(a&&b)
      :op==='subtract'?(a&&!b):(a!==b);
  }
  /* A and B, each a list of regions, by one operation: the rings of the
     result, each turning so the inside is on its left (an outline's area
     is positive, a hole's negative). Every piece of edge is kept where
     the result is inside on one side of it and outside on the other,
     found by looking just to each side of its middle. */
  function shbBool(A,B,op){
    var all=shbEdges([A,B]);
    if(!all.length) return [];
    var x0=Infinity,x1=-Infinity,y0=Infinity,y1=-Infinity;
    all.forEach(function(e){
      x0=Math.min(x0,e.x0);x1=Math.max(x1,e.x1);
      y0=Math.min(y0,e.y0);y1=Math.max(y1,e.y1);});
    var size=Math.max(x1-x0,y1-y0,1e-6);
    var eps=Math.max(2/SHB_GRID,size*1e-9);
    var kept=[];
    shbSplit(all,eps).forEach(function(sg){
      var a=sg[0],b=sg[1],dx=b[0]-a[0],dy=b[1]-a[1];
      var L=Math.sqrt(dx*dx+dy*dy),off=Math.min(L/3,size*1e-4);
      var nx=-dy/L*off,ny=dx/L*off,mx=(a[0]+b[0])/2,my=(a[1]+b[1])/2;
      var w1=shbWind(all,[mx+nx,my+ny]),w2=shbWind(all,[mx-nx,my-ny]);
      var k1=shbKeep(op,w1[0],w1[1]),k2=shbKeep(op,w2[0],w2[1]);
      if(k1===k2) return;
      kept.push(k1?[a,b]:[b,a]);
    });
    return shbChain(kept);
  }
  /* pieces of edge, end to end, as closed rings. Where two outlines touch
     at a point the sharpest turn to the left is taken, so each stays a
     ring of its own. */
  function shbChain(segs){
    var from={},used=[],rings=[];
    function key(p){return p[0]+','+p[1];}
    segs.forEach(function(sg,i){
      var k=key(sg[0]);(from[k]=from[k]||[]).push(i);});
    for(var i=0;i<segs.length;i++){
      if(used[i]) continue;
      var ring=[],k=i,start=key(segs[i][0]);
      while(k!=null&&!used[k]){
        used[k]=1;ring.push(segs[k][0]);
        var a=segs[k][0],b=segs[k][1],bk=key(b);
        if(bk===start) break;
        var dx=b[0]-a[0],dy=b[1]-a[1],best=null,bt=-Infinity;
        (from[bk]||[]).forEach(function(j){
          if(used[j]) return;
          var s2=segs[j],ex=s2[1][0]-s2[0][0],ey=s2[1][1]-s2[0][1];
          var t=Math.atan2(dx*ey-dy*ex,dx*ex+dy*ey);
          if(t>bt){bt=t;best=j;}
        });
        k=best;
      }
      ring=shbTidy(ring);
      if(ring.length>2) rings.push(ring);
    }
    return rings;
  }
  /* a ring without its repeated points or the points in the middle of a
     straight run */
  function shbTidy(r){
    var out=r.slice(),again=true;
    while(again&&out.length>2){
      again=false;
      var keep=[];
      for(var k=0;k<out.length;k++){
        var p=keep.length?keep[keep.length-1]:out[out.length-1],q=out[k],
          n=out[(k+1)%out.length];
        var ax=q[0]-p[0],ay=q[1]-p[1],bx=n[0]-q[0],by=n[1]-q[1];
        var la=Math.sqrt(ax*ax+ay*ay),lb=Math.sqrt(bx*bx+by*by);
        if(!la||!lb||Math.abs(ax*by-ay*bx)<=1e-9*la*lb){again=true;continue;}
        keep.push(q);
      }
      out=keep;
    }
    return out.length>2?out:[];
  }
  /* the area inside some rings, holes taken away */
  function shbArea(rings){
    var s=0;
    (rings||[]).forEach(function(r){
      for(var k=0;k<r.length;k++){
        var a=r[k],b=r[(k+1)%r.length];
        s+=a[0]*b[1]-b[0]*a[1];
      }
    });
    return s/2;
  }
  /* every polygon by one operation, the first against each of the rest in
     turn: Subtract takes all the others away from the first */
  function shbMany(polys,op){
    if(polys.length<2) return shbBool(polys[0]||[],[],'union');
    var acc=polys[0];
    for(var k=1;k<polys.length;k++){
      var r=shbBool(acc,polys[k],op);
      acc=[r];
      if(!r.length&&(op==='intersect'||op==='subtract')) break;
    }
    return acc[0];
  }
  /* rings in a box of their own: the box, and the points as shares of it
     (0..1), as a merged shape keeps them */
  function shbBox(rings){
    var x0=Infinity,y0=Infinity,x1=-Infinity,y1=-Infinity;
    rings.forEach(function(r){r.forEach(function(p){
      x0=Math.min(x0,p[0]);x1=Math.max(x1,p[0]);
      y0=Math.min(y0,p[1]);y1=Math.max(y1,p[1]);});});
    var w=Math.max(x1-x0,1e-6),h=Math.max(y1-y0,1e-6);
    return {x:x0,y:y0,w:w,h:h,rings:rings.map(function(r){
      return shbTidy(r.map(function(p){
        return [Math.round((p[0]-x0)/w*1e4)/1e4,
          Math.round((p[1]-y0)/h*1e4)/1e4];}));
    }).filter(function(r){return r.length>2;})};
  }
  /* a merged shape's rings as SVG path data in a 100 by 100 box */
  function shbRingsD(rings){
    var d='';
    (Array.isArray(rings)?rings:[]).forEach(function(r){
      if(!Array.isArray(r)||r.length<3) return;
      r.forEach(function(p,k){
        d+=(k?'L':'M')+Math.round(p[0]*1e4)/100+' '+Math.round(p[1]*1e4)/100;});
      d+='Z';
    });
    return d;
  }
  /* what a file may hold as rings: lists of three or more points, each two
     numbers from 0 to 1; anything else is dropped (null when none is left) */
  function shbRingsNorm(v){
    if(!Array.isArray(v)) return null;
    var out=[];
    v.forEach(function(r){
      if(!Array.isArray(r)) return;
      var q=[];
      r.forEach(function(p){
        if(!Array.isArray(p)||typeof p[0]!=='number'||typeof p[1]!=='number'
           ||!isFinite(p[0])||!isFinite(p[1])) return;
        q.push([Math.max(0,Math.min(1,p[0])),Math.max(0,Math.min(1,p[1]))]);
      });
      if(q.length>2) out.push(q);
    });
    return out.length?out:null;
  }
  /* ---- Which shapes, and their outlines on the page ----
     A shape that has an inside: a rectangle, an ellipse, a shape of the
     table or an older one, a merged one, a shape with words in it, and a
     freehand drawing (its strokes closed up). Not a bracket, an open arc,
     a line icon or a letter, and nothing locked. */
  function shbCan(a){
    if(!a||a.hide||a.flow||pinned(a)) return false;
    if(a.k==='draw') return Array.isArray(a.pts)&&a.pts.length>2;
    if(a.k!=='rect'&&!isShapeText(a)) return false;
    var shp=a.shape||'rect';
    if(SHAPE_OPEN[shp]||SHAPE_GLYPH[shp]||SHP_LINES[shp]) return false;
    if(typeof lineIcon==='function'&&lineIcon(shp)) return false;
    if(shp==='free') return !!shbRingsNorm(a.rings);
    return shp==='rect'||shp==='ellipse'||shpHas(shp)||!!SHAPE_PATHS[shp];
  }
  /* the picked shapes that can be merged, first picked first */
  function shbPicked(){
    var s=pres.slides[cur];
    if(!s||!s.annots) return [];
    return selIdxs().filter(function(i){return shbCan(s.annots[i]);});
  }
  /* one shape's regions in page millimetres: drawn in its box, mirrored
     and turned about the box's middle as the slide draws it */
  function shbRegions(a,s){
    var pg=pageOf(s),PW=pg.mm[0],PH=pg.mm[1];
    var w=+a.w,h=isShapeText(a)?+a.fh:+a.h;
    if(!(w>0&&h>0)) return [];
    var ap=anchorPos(a,w,h);
    var W=w/100*PW,H=h/100*PH,ox=ap.x/100*PW,oy=ap.y/100*PH;
    var loc=[],shp=a.shape||'rect';
    function scaled(rings,kx,ky){
      return rings.map(function(r){return r.map(function(q){
        return [q[0]*kx,q[1]*ky];});});
    }
    if(a.k==='draw'){
      drawStrokes(a).forEach(function(st){
        if(st.pts.length>2) loc.push(scaled([st.pts],W,H));});
    } else if(shp==='rect') loc.push([[[0,0],[W,0],[W,H],[0,H]]]);
    else if(shp==='ellipse') loc.push([shbEllipse(W/2,H/2,W/2,H/2,0.01)]);
    else if(shp==='free') loc.push(scaled(shbRingsNorm(a.rings)||[],W,H));
    else if(shpHas(shp)){
      /* the table's shapes are worked out for the box itself, in mm */
      var g=shpGeo(shp,a.adj,W,H);
      (g?g.paths:[]).forEach(function(p){
        if(/N/.test(p.f)) return;
        var rs=shbFlatD(p.d,0.5);
        if(rs.length) loc.push(rs);
      });
    } else if(SHAPE_PATHS[shp]){
      loc.push(scaled(shbFlatD(SHAPE_PATHS[shp],50/Math.max(W,H)),W/100,H/100));
    }
    var t=(+a.rot||0)*Math.PI/180,c=Math.cos(t),sn=Math.sin(t);
    return loc.map(function(reg){return reg.map(function(r){
      return r.map(function(q){
        var u=(a.flipH?W-q[0]:q[0])-W/2,v=(a.flipV?H-q[1]:q[1])-H/2;
        return [ox+W/2+u*c-v*sn,oy+H/2+u*sn+v*c];
      });});});
  }
  /* ---- The action ----
     The first shape picked becomes the result, so it keeps its place in
     the stacking order, its fill, line, shadow, animation and name (and
     its words, if it has any); the others go. One undo step. */
  var SHB_WORDS={union:'Union',subtract:'Subtract',intersect:'Intersect',
    exclude:'Exclude'};
  function mergeShapes(op){
    var s=pres.slides[cur];
    if(!s||!s.annots||!SHB_WORDS[op]) return;
    var idx=shbPicked();
    var left=selIdxs().length-idx.length;
    if(idx.length<2){
      toast('Pick two or more shapes to merge them');
      return;
    }
    var polys=idx.map(function(i){return shbRegions(s.annots[i],s);});
    var rings=shbMany(polys,op);
    if(!rings.length){
      toast(op==='intersect'?'Those shapes do not all overlap, so nothing '
        +'would be left. Nothing was changed'
        :'Nothing would be left of the shapes. Nothing was changed',5000);
      return;
    }
    histSettle();
    var pg=pageOf(s),PW=pg.mm[0],PH=pg.mm[1],bx=shbBox(rings);
    var first=s.annots[idx[0]],r2=function(v){return Math.round(v*100)/100;};
    /* what belonged to its old outline, or to a drawing */
    ['x','y','w','h','fh','shape','adj','rot','flipH','flipV','anch','rings',
     'pts','pw','more','brush','sharp','lockar'].forEach(function(k){
      if(k in first) delete first[k];});
    if(first.k==='draw') first.k='rect';
    first.shape='free';
    first.rings=bx.rings;
    first.x=r2(bx.x/PW*100);first.y=r2(bx.y/PH*100);first.w=r2(bx.w/PW*100);
    if(first.k==='text') first.fh=r2(bx.h/PH*100);
    else first.h=r2(bx.h/PH*100);
    var before=s.annots.slice(),ends=tiedEnds(s);
    idx.slice(1).sort(function(m,n){return n-m;}).forEach(function(i){
      s.annots.splice(i,1);});
    retieAfter(s,before,ends);
    markDirty();
    var l=stage.querySelector('.annot-layer'),ni=s.annots.indexOf(first);
    if(l){renderAnnots(l,s);selectAnnot(l,ni);}
    toast(SHB_WORDS[op]+': '+idx.length+' shapes made one'
      +(left>0?'. '+left+' other '+(left===1?'object was':'objects were')
        +' left as '+(left===1?'it was':'they were'):''),4000);
  }
  /* ---- The door ----
     Merge shapes, on the Object tab's Arrange group beside Same size,
     shown with two or more shapes picked. Each row wears a picture of what
     it keeps of two overlapping squares. */
  var SHB_TIPS={union:'Join the shapes into one outline',
    subtract:'Cut the other shapes out of the one picked first',
    intersect:'Keep only where every shape overlaps',
    exclude:'Keep where the shapes do not overlap'};
  function shbIcon(op){
    var A='M1.5 1.5H9.5V9.5H1.5Z',B='M6.5 6.5H14.5V14.5H6.5Z';
    var fill=op==='union'?'M1.5 1.5H9.5V6.5H14.5V14.5H6.5V9.5H1.5Z'
      :op==='intersect'?'M6.5 6.5H9.5V9.5H6.5Z'
      :op==='subtract'?'M1.5 1.5H9.5V6.5H6.5V9.5H1.5Z':A+B;
    var sp=document.createElement('span');
    sp.className='shb-ic';
    sp.innerHTML='<svg viewBox="0 0 16 16" width="16" height="16" '
      +'aria-hidden="true"><path d="'+fill+'" fill="currentColor" '
      +'fill-opacity=".45" fill-rule="evenodd" stroke="none"/>'
      +'<path d="'+A+B+'" fill="none" stroke="currentColor" '
      +'stroke-width="1.1"/></svg>';
    return sp;
  }
  function shbBoot(){
    var menu=$('#fmt-merge-menu');
    if(!menu||menu.childNodes.length) return;
    wireFloatDropdown('fmt-mergewrap','fmt-merge','fmt-merge-menu',
      [['union','Union'],['subtract','Subtract'],['intersect','Intersect'],
       ['exclude','Exclude']],'merge',
      function(op){mergeShapes(op);},shbIcon);
    $$('[data-merge]',menu).forEach(function(o){
      o.title=SHB_TIPS[o.getAttribute('data-merge')]||o.title;});
  }
