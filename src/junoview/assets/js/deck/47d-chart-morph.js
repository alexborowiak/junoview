/* 47d-chart-morph.js: one drawing of a chart turning into another.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- One chart into another ----
     Two drawings go in, as chartSvg made them, and what comes out plays the
     way from the first to the second. Each mark of the second is paired
     with the mark of the first that stands for the same thing: the same
     category of the same series, the same value on an axis, the title. So
     a bar becomes the point, the slice or the bar on its side that has its
     number. What only one of them has comes or goes.

     The marks say what they are in the markup (chartSvg's `tag`: data-m,
     data-c, data-v...), so nothing here knows how a chart is drawn, and two
     drawings are all an exported page has to carry.

     Both functions are carried into that page as text (htmlPlayer), so each
     uses nothing from this closure, and has no "<" followed by "/".

     chartTween is the arithmetic, on plain lists: a test calls it
     (tests/test_chart_steps.py). chartMorph reads the lists out of the
     drawings and draws them again a frame at a time.

     A drawing is {cats, log, clip, marks}, a mark {t: its tag, m, s, c, v,
     z, side, arc, on, cl, a: its attributes, x: its words}. What comes back
     is a list of {t, cl, a, at}: `a` never changes, `at(p)` is what does, p
     going evenly from 0 to 1; its key '#' is the words.

     `flow`: this is one of several in a row. 1, it goes on from one before;
     2, one goes on from it; 3, both. It is then already moving where it
     begins, or still moving where it ends. */
  function chartTween(A,B,flow){
    function mix(a,b,k){return a+(b-a)*k;}
    function r2(v){return Math.round(v*100)/100;}
    function ramp(p,a,b){return Math.max(0,Math.min(1,(p-a)/(b-a)));}
    function ease(p){
      if(!flow) return p<0.5?4*p*p*p:1-Math.pow(2-2*p,3)/2;
      var q=p*p,c=q*p;
      return 3*q-2*c+(flow&1?c-2*q+p:0)+(flow&2?c-q:0);
    }
    function n0(v){v=parseFloat(v);return isFinite(v)?v:0;}
    var NUM=/-?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?/gi;

    /* ---- what stands for what ----
       By name. Two lists with no name in common are two names for one
       thing ("2010" and "2020"), and pair in order. */
    function once(list){          /* the second "Q1" is not the first */
      var had={};
      return (list||[]).map(function(n){
        n=String(n);
        had['$'+n]=(had['$'+n]||0)+1;
        return had['$'+n]>1?n+'\u0001'+had['$'+n]:n;});
    }
    function pair(a,b){
      var at={},any=false,out={};
      a.forEach(function(n){at['$'+n]=1;});
      b.forEach(function(n){if(at['$'+n]){out['$'+n]=n;any=true;}});
      if(!any) b.forEach(function(n,i){if(i<a.length) out['$'+n]=a[i];});
      return out;
    }
    function seriesOf(X){
      var out=[];
      X.marks.forEach(function(m){
        if(m.s&&out.indexOf(m.s)<0) out.push(m.s);});
      return out;
    }
    var ca=once(A.cats),cb=once(B.cats);
    var S=pair(seriesOf(A),seriesOf(B)),C=pair(ca,cb);
    /* a mark's name, in the first drawing's words */
    function key(m,s,c){
      return [m.m,s==null?'':s,c==null?'':c,m.v==null?'':m.v].join('\u0002');
    }
    function keyA(m){return key(m,m.s,m.c==null?null:ca[m.c]);}
    function keyB(m){
      var s=m.s?S['$'+m.s]:'',c=m.c==null?null:C['$'+cb[m.c]];
      if(s==null||(m.c!=null&&c==null)) return null;
      return key(m,s,c);
    }
    /* A category's place along the axis (0, 1, 2) on the other drawing. One
       that is not there has the place it would have, between those that
       are or past the last of them. */
    function placesOn(from,to,name){
      var at={},had=[],out;
      to.forEach(function(n,i){at['$'+n]=i;});
      out=from.map(function(n,i){
        var j=at['$'+name(n)];
        if(j==null) return null;
        had.push([i,j]);
        return j;});
      if(!had.length) return out;
      var e=had[0],f=had[had.length-1];
      var step=f===e?1:(f[1]-e[1])/(f[0]-e[0]),h=0;
      return out.map(function(j,i){
        if(j!=null) return j;
        while(h<had.length&&had[h][0]<i) h++;
        var p=had[h-1],q=had[h];
        return p&&q?mix(p[1],q[1],(i-p[0])/(q[0]-p[0]))
          :(p||q)[1]+(i-(p||q)[0])*step;});
    }
    var back={};
    Object.keys(C).forEach(function(n){back['$'+C[n]]=n.slice(1);});
    var onA=placesOn(cb,ca,function(n){return C['$'+n];}),
      onB=placesOn(ca,cb,function(n){return back['$'+n];});
    /* `list`: [place, position] of some things evenly spaced; the position
       at another place */
    function spaced(list,at){
      if(list.length<2||at==null) return null;
      list.sort(function(p,q){return p[0]-q[0];});
      var e=list[0],f=list[list.length-1];
      return f[0]===e[0]?null
        :e[1]+(at-e[0])*(f[1]-e[1])/(f[0]-e[0]);
    }
    /* A blank breaks a line, and each part is a mark of its own. A break
       that only one of the drawings has is made in the other's line too, so
       that the parts on both sides of it keep their partners; the piece
       across it goes, or comes. */
    function ofA(c){return ca[c];}
    function ofB(c){return C['$'+cb[c]];}      /* in A's words, as ever */
    function parts(X,s){
      return X.marks.filter(function(m){
        return m.m==='l'&&m.on&&m.s===s;});}
    function cut(X,mine,theirs,name,other){
      var at={},put=new Map();
      theirs.forEach(function(m,i){
        m.on.forEach(function(c){at['$'+other(c)]=i;});});
      mine.forEach(function(m){
        var p=m.a.points.split(' '),out=[],from=0,last=-1,was;
        function piece(i,j,kind){
          out.push(Object.assign({},m,{m:kind,on:m.on.slice(i,j+1),
            a:Object.assign({},m.a,{points:p.slice(i,j+1).join(' ')})}));}
        m.on.forEach(function(c,i){
          var now=name(c)==null?null:at['$'+name(c)];
          if(now==null) return;
          if(last>=0&&now!==was){
            piece(from,last,'l');piece(last,i,'');from=i;}
          last=i;was=now;});
        piece(from,m.on.length-1,'l');
        if(out.length>1) put.set(m,out);});
      if(!put.size) return X;
      var all=[];
      X.marks.forEach(function(m){all.push.apply(all,put.get(m)||[m]);});
      return Object.assign({},X,{marks:all});
    }
    seriesOf(B).forEach(function(n){
      var a=parts(A,S['$'+n]),b=parts(B,n);
      if(!a.length||!b.length||a.length+b.length<3) return;
      A=cut(A,a,b,ofA,ofB);B=cut(B,b,a,ofB,ofA);});
    var byKey={},mate=new Map();
    A.marks.forEach(function(m){
      if(!m.m) return;
      var k=keyA(m);
      (byKey[k]||(byKey[k]=[])).push(m);});
    function shares(a,b){             /* have they a point in common? */
      return (b.on||[]).some(function(c){
        return (a.on||[]).indexOf(ca.indexOf(ofB(c)))>=0;});}
    /* the parts of a line by the points they have, and what is left over in
       order, as everything else is */
    [1,0].forEach(function(first){
      B.marks.forEach(function(m){
        var list=m.m&&!mate.get(m)&&byKey[keyB(m)]||[],a=list[0];
        if(first&&m.m==='l'&&list.length) a=list.filter(function(q){
          return shares(q,m);})[0];
        if(!a) return;
        list.splice(list.indexOf(a),1);
        mate.set(m,a);mate.set(a,m);});});

    /* ---- values in between ---- */
    function rgb(c){
      var m=/^#([0-9a-f]{3,8})$/i.exec(c||'');
      if(m){
        var h=m[1];
        if(h.length<5) h=h.replace(/./g,'$&$&');
        return [0,2,4].map(function(i){return parseInt(h.substr(i,2),16);})
          .concat(h.length>7?parseInt(h.substr(6,2),16)/255:1);
      }
      m=/^rgba?\(([^)]+)\)$/i.exec(c||'');
      if(!m) return null;
      var p=m[1].split(/[\s,\/]+/).filter(Boolean).map(parseFloat);
      return p.length<3?null:[p[0],p[1],p[2],p[3]==null?1:p[3]];
    }
    function colour(a,b){
      var p=rgb(a),q=rgb(b);
      if(a===b||!p||!q) return function(k){return k<0.5?a:b;};
      return function(k){
        var v=[0,1,2].map(function(i){return Math.round(mix(p[i],q[i],k));});
        var o=mix(p[3],q[3],k);
        return o<1?'rgba('+v.join(',')+','+r2(o)+')':'rgb('+v.join(',')+')';
      };
    }
    /* two strings that differ only in their numbers; null when they do not
       match */
    function inWords(a,b){
      var x=a.match(NUM)||[],y=b.match(NUM)||[];
      if(x.length!==y.length||a.replace(NUM,'#')!==b.replace(NUM,'#'))
        return null;
      var bits=b.split(NUM);
      return function(k){
        return bits.map(function(w,i){
          return w+(i<y.length?r2(mix(+x[i],+y[i],k)):'');}).join('');};
    }
    var SIZE={x:1,y:1,width:1,height:1,cx:1,cy:1,r:1,rx:1,x1:1,x2:1,y1:1,
      y2:1,'font-size':1,'stroke-width':1};
    var FULL={opacity:1,'fill-opacity':1};
    /* every attribute of one mark on its way to another of the same tag */
    function between(a,b){
      var out=[],still={};
      Object.keys(Object.assign({},a,b)).forEach(function(n){
        var x=a[n],y=b[n];
        if(x===y){still[n]=y;return;}
        if(FULL[n]||(SIZE[n]&&x!=null&&y!=null)){
          x=x==null?1:n0(x);y=y==null?1:n0(y);
          out.push([n,function(k){return r2(mix(x,y,k));}]);
          return;
        }
        if((n==='fill'||n==='stroke')&&x!=null&&y!=null){
          out.push([n,colour(x,y)]);return;}
        var w=x!=null&&y!=null?inWords(x,y):null;
        if(w) out.push([n,w]);
        else out.push([n,function(k){return k<0.5?x:y;}]);
      });
      return {still:still,at:function(k){
        var o={};
        out.forEach(function(f){o[f[0]]=f[1](k);});
        return o;}};
    }
    var items=[];
    function put(m,cl,still,at){
      var a={};
      Object.keys(still).forEach(function(n){
        if(still[n]!=null) a[n]=still[n];});
      items.push({t:m,cl:cl,a:a,at:at});
    }
    /* as it is, coming or going: `when` is [from, to] */
    function appear(m,when,more){
      var full=m.a.opacity==null?1:n0(m.a.opacity);
      put(m.t,m.cl,m.a,function(p){
        var o=more?more(ease(p)):{};
        o.opacity=r2(full*ramp(p,when[0],when[1]));
        if(m.x!=null) o['#']=m.x;
        return o;});
    }
    function fresh(m,more){appear(m,[0.5,1],more);}
    function gone(m,more){appear(m,[0.45,0],more);}

    /* ---- words ----
       Two that differ only in their numbers count from one to the other
       ("12" to "30", "Sales in 2010" to "Sales in 2020"). */
    var WHOLE=/^-?\d+(?:\.\d+)?%?$/,TENS=/^-?\d(?:\.\d+)?e-?\d+$/,
      FIG=/\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?/g;
    function figure(a,b){
      var x=parseFloat(a.replace(/,/g,'')),y=parseFloat(b.replace(/,/g,''));
      function dp(s){return (/\.(\d+)/.exec(s)||['',''])[1].length;}
      var d=Math.max(dp(a),dp(b)),most=/,/.test(a+b);
      return function(k){
        if(k>=1||k<=0) return k<=0?a:b;
        var s=mix(x,y,k).toFixed(d);
        if(most) s=s.replace(/^(\d+)/,function(w){
          return w.replace(/\B(?=(\d{3})+$)/g,',');});
        while(b.charAt(0)==='0'&&s.length<b.length) s='0'+s;
        return s;};
    }
    function count(a,b){
      var pc=/%$/,ten=TENS.test(a)+TENS.test(b);
      /* "4e9" counts as the number it is, not a figure at a time */
      if(ten&&isFinite(a)&&isFinite(b)) return function(k){
        if(k<=0||k>=1) return k<=0?a:b;
        var v=Number(mix(+a,+b,k).toPrecision(3)),n=Math.abs(v);
        return n&&(ten>1||n>=1e8||n<1e-5)
          ?v.toExponential().replace('e+','e'):String(v);};
      if(WHOLE.test(a)&&WHOLE.test(b)&&pc.test(a)===pc.test(b)){
        var f=figure(a.replace(pc,''),b.replace(pc,''));
        return function(k){return f(k)+(pc.test(b)?'%':'');};
      }
      var x=a.match(FIG)||[],y=b.match(FIG)||[],bits=b.split(FIG);
      if(!y.length||a.split(FIG).join('\u0001')!==bits.join('\u0001'))
        return null;
      var fs=y.map(function(w,i){return figure(x[i],w);});
      return function(k){
        return bits.map(function(w,i){return w+(fs[i]?fs[i](k):'');})
          .join('');};
    }
    function words(a,b){
      var said=a.x===b.x?function(){return b.x;}:count(a.x,b.x);
      var held=(a.a['text-anchor']||'')===(b.a['text-anchor']||'')
        &&!!a.a.transform===!!b.a.transform;
      /* in a run there is no time to fade */
      if(flow&&held&&!said) said=function(k){return k<0.5?a.x:b.x;};
      if(!said||!held){
        /* the first is gone before the second is there: two words in one
           place cannot be read */
        gone(a);fresh(b);return;
      }
      var w=between(a.a,b.a);
      put('text',b.cl,w.still,function(p){
        var k=ease(p),o=w.at(k);
        o['#']=said(k);
        return o;});
    }

    /* ---- the axes ----
       A value of an axis has a place on both drawings, whether or not it is
       written there: the others say where. So a new tick slides in from
       where it would have been, and an old one out to where it would be. */
    function axis(X,kind){
      var on=X.marks.filter(function(m){
        return m.m===kind&&m.v!=null&&isFinite(+m.v);});
      if(on.length<2) return null;
      var g=kind==='g',p=on[0].a,q=on[on.length-1].a;
      var side=g?p.x1===p.x2:Math.abs(n0(p.x)-n0(q.x))
        >Math.abs(n0(p.y)-n0(q.y));
      var n=g?(side?'x1':'y1'):(side?'x':'y');
      var log=(X.log||'').indexOf(kind==='x'?'x':'y')>=0;
      function V(v){return log?Math.log(v>0?v:1e-12):+v;}
      var v0=V(on[0].v),v1=V(on[on.length-1].v),a0=n0(p[n]),a1=n0(q[n]);
      var lo=Math.min(a0,a1)-14,hi=Math.max(a0,a1)+14;
      function on2(v){
        return v1===v0?a0:Math.max(lo,Math.min(hi,
          a0+(v-v0)/(v1-v0)*(a1-a0)));}
      return {side:side,log:log,on:on2,at:function(v){return on2(V(v));},
        of:function(p){return a1===a0?v0:v0+(p-a0)/(a1-a0)*(v1-v0);}};
    }
    var ax={};
    ['g','y','y2','x'].forEach(function(k){
      ax[k]=[axis(A,k),axis(B,k)];});
    function tick(m,X){               /* X: the other drawing's axis */
      var g=m.m==='g',f=ax[m.m],own=f[X?0:1],to=f[X];
      if(!to||(own&&own.side!==to.side)) return null;
      var ns=g?(to.side?['x1','x2']:['y1','y2']):[to.side?'x':'y'];
      var there=to.at(m.v);
      return function(k){
        var o={};
        ns.forEach(function(n){
          o[n]=r2(X?mix(n0(m.a[n]),there,k):mix(there,n0(m.a[n]),k));});
        return o;};
    }
    function turned(kind){
      var f=ax[kind];
      return !!(f&&f[0]&&f[1]&&f[0].side!==f[1].side);
    }

    /* ---- the mark of a value ----
       A bar, a point or a slice, and any of them into any other. */
    function arcD(q){
      var cx=q[0],cy=q[1],r0=q[2],r=q[3],a0=q[4],a1=q[5];
      a1=Math.min(a1,a0+0.99999*2*Math.PI);
      function on(rr,t){
        return r2(cx+rr*Math.cos(t))+' '+r2(cy+rr*Math.sin(t));}
      var big=(a1-a0)>Math.PI?1:0;
      return r0<0.05?'M'+r2(cx)+' '+r2(cy)+' L'+on(r,a0)+' A'+r2(r)+' '
          +r2(r)+' 0 '+big+' 1 '+on(r,a1)+' Z'
        :'M'+on(r,a0)+' A'+r2(r)+' '+r2(r)+' 0 '+big+' 1 '+on(r,a1)+' L'
          +on(r0,a1)+' A'+r2(r0)+' '+r2(r0)+' 0 '+big+' 0 '+on(r0,a0)+' Z';
    }
    /* its outline, clockwise, its corners among the points */
    function ring(m){
      var a=m.a,out=[],i,n;
      if(m.arc){
        var q=m.arc;
        n=Math.max(2,Math.ceil((q[5]-q[4])/0.16));
        for(i=0;i<=n;i++){
          var t=mix(q[4],q[5],i/n);
          out.push([q[0]+q[3]*Math.cos(t),q[1]+q[3]*Math.sin(t)]);
        }
        if(q[2]<0.05) out.push([q[0],q[1]]);
        else for(i=n;i>=0;i--){
          t=mix(q[4],q[5],i/n);
          out.push([q[0]+q[2]*Math.cos(t),q[1]+q[2]*Math.sin(t)]);
        }
        return out;
      }
      if(m.t==='circle'){
        for(i=0;i<20;i++){
          t=i/20*2*Math.PI;
          out.push([n0(a.cx)+n0(a.r)*Math.cos(t),
            n0(a.cy)+n0(a.r)*Math.sin(t)]);
        }
        return out;
      }
      var x=n0(a.x),y=n0(a.y),w=n0(a.width),h=n0(a.height);
      return [[x,y],[x+w,y],[x+w,y+h],[x,y+h]];
    }
    /* the shorter outline is given points along its longest sides until it
       has as many, and is turned to where the two lie closest */
    function even(a,n){
      a=a.slice();
      while(a.length<n){
        var big=-1,at=0;
        for(var i=0;i<a.length;i++){
          var q=a[(i+1)%a.length],d=Math.hypot(q[0]-a[i][0],q[1]-a[i][1]);
          if(d>big){big=d;at=i;}
        }
        var e=a[(at+1)%a.length];
        a.splice(at+1,0,[(a[at][0]+e[0])/2,(a[at][1]+e[1])/2]);
      }
      return a;
    }
    function outline(a,b){
      var n=Math.max(a.length,b.length),best=Infinity,by=0;
      a=even(a,n);b=even(b,n);
      for(var o=0;o<n;o++){
        var sum=0;
        for(var i=0;i<n;i++){
          var q=a[(i+o)%n];
          sum-=q[0]*b[i][0]+q[1]*b[i][1];
        }
        if(sum<best){best=sum;by=o;}
      }
      return function(k){
        return b.map(function(q,i){
          var p=a[(i+by)%n];
          return r2(mix(p[0],q[0],k))+','+r2(mix(p[1],q[1],k));}).join(' ');};
    }
    /* A bar the other drawing, X, does not have, as it would be there with
       no length. It stands at the value it stands on; beside the bars of its
       category where there are any (on them, in a pile), and else where the
       category would come, so new ones arrive in step with the old. */
    function flat(m,X){
      var o=Object.assign({},m.a),D=X===A?B:A,j=X===A?1:0,side=!!m.side;
      var pos=side?'y':'x',wide=side?'height':'width';
      function there(f,p){          /* a value's position, on X's axis */
        var own=f&&f[j],to=f&&f[1-j];
        return own&&to&&own.side===to.side&&own.log===to.log
          ?to.on(own.of(p)):p;}
      if(m.z!=null){
        o[side?'x':'y']=there(ax.g,m.z);o[side?'width':'height']=0;}
      if(m.m==='h'){                /* a histogram's bin has values */
        var x0=there(ax.x,n0(m.a.x)),x1=there(ax.x,n0(m.a.x)+n0(m.a.width));
        o.x=x0;o.width=Math.max(0,x1-x0);
        return o;
      }
      function bar(q){return q&&q.m==='v'&&q.t==='rect'&&!q.side===!side;}
      var near=null,past=false,row=[],alone=null,w;
      D.marks.forEach(function(q){
        if(q===m){past=true;return;}
        w=mate.get(q);
        if(!bar(q)||!bar(w)) return;
        if(q.c===m.c&&(!near||!past)) near=[q.a,w.a];
        if(q.s!==m.s) return;
        row.push([w.c,n0(w.a[pos])]);
        o[wide]=w.a[wide];
        alone=n0(w.a[pos])+(n0(m.a[pos])-n0(q.a[pos]))
          *n0(w.a[wide])/(n0(q.a[wide])||1);
      });
      var at=spaced(row,(X===A?onA:onB)[m.c]);
      if(at==null) at=alone;
      if(at!=null) o[pos]=at;
      else if(near){
        var here=n0(m.a[pos]),by=n0(near[0][pos]);
        w=near[1];
        o[pos]=n0(w[pos])+(here>by+0.6?n0(w[wide]):0);
        o[wide]=Math.abs(here-by)>0.6?0:w[wide];
      } else o[wide]=m.a[wide];
      return o;
    }
    /* the name of a category that only one of them writes, moving with it */
    function named(m,X){
      if(!/^c\d/.test(m.m)||turned('g')) return null;
      var on=X.marks.filter(function(q){return q.m===m.m;});
      if(on.length<2) return null;
      var n=Math.abs(n0(on[0].a.x)-n0(on[1].a.x))<0.01?'y':'x';
      var there=spaced(on.map(function(q){return [q.c,n0(q.a[n])];}),
        (X===A?onA:onB)[m.c]),here=n0(m.a[n]);
      if(there==null) return null;
      return function(k){
        var o={};
        o[n]=r2(X===A?mix(there,here,k):mix(here,there,k));
        return o;};
    }
    /* A bar onto its side. What is long draws in before what will be long
       draws out: half way over they are blocks, none in another's way. */
    function turn(a,b,cl){
      var w=between(a.a,b.a),out=a.side?['x','width']:['y','height'];
      put('rect',cl,w.still,function(p){
        var o=w.at(ease(ramp(p,0.35,1))),first=w.at(ease(ramp(p,0,0.65)));
        out.forEach(function(n){if(n in first) o[n]=first[n];});
        return o;});
    }
    /* A bar into a slice: it swings to where the slice points while it
       opens out. Both as what lies along the way they point and across it,
       from where they stand. */
    function limb(m){
      var a=m.a,q=m.arc,n=16,far=[],low=[],x,y,w,h,dir,i;
      if(q){
        var half=(q[5]-q[4])/2;
        for(i=0;i<=n;i++){
          var d=half*(2*i/n-1);
          far.push([q[3]*Math.cos(d),q[3]*Math.sin(d)]);
          low.unshift([q[2]*Math.cos(d),q[2]*Math.sin(d)]);
        }
        return {x:q[0],y:q[1],dir:(q[4]+q[5])/2,p:far.concat(low)};
      }
      x=n0(a.x);y=n0(a.y);w=n0(a.width);h=n0(a.height);
      var back=m.side?Math.abs(x+w-m.z)<Math.abs(x-m.z)
        :Math.abs(y-m.z)<Math.abs(y+h-m.z);
      dir=m.side?(back?Math.PI:0):(back?0.5:-0.5)*Math.PI;
      var long=m.side?w:h,wide=m.side?h:w;
      for(i=0;i<=n;i++){
        far.push([long,wide*(i/n-0.5)]);low.unshift([0,wide*(i/n-0.5)]);}
      return {x:m.side?(back?x+w:x):x+w/2,y:m.side?y+h/2:(back?y:y+h),
        dir:dir,p:far.concat(low)};
    }
    function swing(a,b,cl){
      var f=limb(a),t=limb(b),w=between({fill:a.a.fill},{fill:b.a.fill});
      var by=(t.dir-f.dir)%(2*Math.PI);
      if(by>Math.PI) by-=2*Math.PI;
      if(by<-Math.PI) by+=2*Math.PI;
      put('polygon',cl,w.still,function(p){
        var k=ease(p),o=w.at(k),d=f.dir+by*k,c=Math.cos(d),s=Math.sin(d);
        /* smaller half way, out of one another's way */
        var x=mix(f.x,t.x,k),y=mix(f.y,t.y,k),z=1-2.2*k*(1-k);
        o.points=f.p.map(function(q,i){
          var l=z*mix(q[0],t.p[i][0],k),e=z*mix(q[1],t.p[i][1],k);
          return r2(x+l*c-e*s)+','+r2(y+l*s+e*c);}).join(' ');
        return o;});
    }
    function move(t,a,b,cl){
      var w=between(a,b);
      put(t,cl,w.still,function(p){return w.at(ease(p));});
    }
    /* where a slice is on a pie that does not have it: nothing wide, at the
       end of the last slice before it that the pie does have */
    function slit(m,X){
      var at=-Math.PI/2,past=false,pie=null;
      X.marks.forEach(function(q){
        if(!q.arc||q.m!=='v'||q.s!==m.s) return;
        if(q===m) past=true;
        var w=mate.get(q);
        if(!w||!w.arc) return;
        pie=pie||w.arc;
        if(!past) at=w.arc[5];
      });
      return pie?[pie[0],pie[1],pie[2],pie[3],at,at]:null;
    }
    function wedge(a,b,m,cl){
      var w=between({fill:a.fill},{fill:b.fill});
      put('path',cl,w.still,function(p){
        var k=ease(p),o=w.at(k);
        o.d=arcD(a.arc.map(function(v,i){return mix(v,b.arc[i],k);}));
        return o;});
    }

    /* ---- lines, areas and bands ----
       A point of one is the point of the other at its category. One that
       only the second has starts on the line the first drew, between its
       neighbours (or at its end, so a line with more to say grows out of
       where it stopped), and one that only the first has ends on the
       second's. */
    function run(X,m,names){
      var p=(m.a.points.match(NUM)||[]).map(Number),q=[],i;
      for(i=0;i+1<p.length;i+=2) q.push([p[i],p[i+1]]);
      var half=m.t==='polygon',n=half?q.length>>1:q.length;
      return {top:q.slice(0,n),low:half?q.slice(n).reverse():null,
        c:(m.on||[]).map(function(j){return names[j];})};
    }
    function follow(a,b){
      var at={},all=[],used=0,last=-1,ok=true,hit=0,n,i,j;
      a.c.forEach(function(c,q){at['$'+c]=q;});
      var to=b.c.map(function(c){
        var w=C['$'+c],q=w==null?null:at['$'+w];
        if(q==null) return -1;
        hit++;
        if(q<=last) ok=false;
        last=q;
        return q;});
      if(!hit||!ok){
        /* nothing in common, or in another order: along the way */
        n=Math.max(a.top.length,b.top.length);
        for(i=0;i<n;i++) all.push([i/Math.max(1,n-1)*(a.top.length-1),
          i/Math.max(1,n-1)*(b.top.length-1)]);
      } else {
        to.forEach(function(q,m2){
          if(q>=0) while(used<q) all.push([used++,null]);
          all.push([q<0?null:q,m2]);
          if(q>=0) used=q+1;
        });
        while(used<a.top.length) all.push([used++,null]);
        [0,1].forEach(function(e){
          for(i=0;i<all.length;i++){
            if(all[i][e]!=null) continue;
            var p=i-1;
            j=i;
            while(j<all.length&&all[j][e]==null) j++;
            for(var h=i;h<j;h++) all[h][e]=p<0?all[j][e]
              :j>=all.length?all[p][e]
              :mix(all[p][e],all[j][e],(h-p)/(j-p));
            i=j;
          }
        });
      }
      function spot(l,f){
        var lo=Math.max(0,Math.min(l.length-1,Math.floor(f))),
          hi=Math.min(l.length-1,lo+1);
        return [mix(l[lo][0],l[hi][0],f-lo),mix(l[lo][1],l[hi][1],f-lo)];
      }
      return all.map(function(q){
        return {a:spot(a.top,q[0]),b:spot(b.top,q[1]),
          la:spot(a.low||a.top,q[0]),lb:spot(b.low||b.top,q[1]),
          ia:q[0],ib:q[1]};});
    }
    function pointsAt(list,half){
      function s(p,q,k){return r2(mix(p[0],q[0],k))+','+r2(mix(p[1],q[1],k));}
      return function(k){
        var o=list.map(function(q){return s(q.a,q.b,k);});
        if(half) o=o.concat(list.map(function(q){
          return s(q.la,q.lb,k);}).reverse());
        return o.join(' ');
      };
    }
    /* a line where the other drawing has only the marks of its values: along
       their tops, and an area down to where they stand. A line in parts has
       each along those of its own points (`mine`: their names on X). */
    function tops(X,s,names,mine){
      var on=X.marks.filter(function(m){
        return m.m==='v'&&m.s===s&&m.c!=null
          &&(!mine||mine.indexOf(names[m.c])>=0);})
        .sort(function(p,q){return p.c-q.c;});
      if(on.length<2) return null;
      var top=[],low=[];
      on.forEach(function(m){
        var a=m.a;
        if(m.arc){
          var t=(m.arc[4]+m.arc[5])/2,r=(m.arc[2]+m.arc[3])/2;
          top.push([m.arc[0]+r*Math.cos(t),m.arc[1]+r*Math.sin(t)]);
          low.push(top[top.length-1]);
        } else if(m.t==='circle'){
          top.push([n0(a.cx),n0(a.cy)]);low.push(top[top.length-1]);
        } else {
          var x=n0(a.x),y=n0(a.y),w=n0(a.width),h=n0(a.height),z=n0(m.z);
          if(m.side){
            top.push([Math.abs(x-z)<0.6?x+w:x,y+h/2]);low.push([z,y+h/2]);
          } else {
            top.push([x+w/2,Math.abs(y-z)<0.6?y+h:y]);low.push([x+w/2,z]);
          }
        }
      });
      return {top:top,low:low,c:on.map(function(m){return names[m.c];})};
    }
    function lineLen(q){
      var n=0;
      for(var i=1;i<q.length;i++) n+=Math.hypot(q[i][0]-q[i-1][0],
        q[i][1]-q[i-1][1]);
      return n;
    }
    /* where a point that only one drawing has is on the other one's line,
       by kind of mark, series and category */
    var starts={},ends={},drawn={};
    function line(a,b){
      var ra=run(A,a,ca),rb=run(B,b,cb),l=follow(ra,rb);
      var half=b.t==='polygon',w=between(a.a,b.a),pts=pointsAt(l,half);
      delete w.still.points;
      if(a.m==='l') l.forEach(function(q){
        var i=Math.round(q.ia),j=Math.round(q.ib);
        if(Math.abs(q.ib-j)<1e-6) starts[b.s+'\u0002'+rb.c[j]]=q.a;
        if(Math.abs(q.ia-i)<1e-6) ends[a.s+'\u0002'+ra.c[i]]=q.b;});
      put(b.t,a.cl||b.cl,w.still,function(p){
        var k=ease(p),o=w.at(k);
        o.points=pts(k);
        return o;});
    }
    function lineIn(m){
      var s=S['$'+m.s],mine=run(B,m,cb),from=s==null?null:tops(A,s,ca,
        m.m==='l'&&parts(B,m.s).length>1&&mine.c.map(function(n){
          return C['$'+n];}));
      var half=m.t==='polygon';
      if(from){
        var pts=pointsAt(follow(from,mine),half);
        appear(m,[0.15,0.8],function(k){return {points:pts(k)};});
      } else if(half){
        var up=pointsAt(mine.top.map(function(q,i){
          return {a:mine.low[i],b:q,la:mine.low[i],lb:mine.low[i]};}),true);
        appear(m,[0,0.6],function(k){return {points:up(k)};});
      } else {
        /* a line of its own draws itself, and its points as it passes */
        var len=Math.ceil(lineLen(mine.top))+1,sofar=0;
        mine.top.forEach(function(q,i){
          if(i) sofar+=lineLen([mine.top[i-1],q]);
          drawn[m.s+'\u0002'+mine.c[i]]=sofar/len;});
        put(m.t,m.cl,m.a,function(p){
          return p>=1?{'stroke-dasharray':null,'stroke-dashoffset':null}
            :{'stroke-dasharray':len+' '+len,
              'stroke-dashoffset':r2(len*(1-ease(p)))};});
      }
    }
    function lineOut(m){
      var s=null;
      Object.keys(S).forEach(function(n){if(S[n]===m.s) s=n.slice(1);});
      var mine=run(A,m,ca),to=s==null?null:tops(B,s,cb,
        m.m==='l'&&parts(A,m.s).length>1&&mine.c.map(function(n){
          return back['$'+n];}));
      if(!to){gone(m);return;}
      /* read backwards, so its names are matched as a new line's are */
      var keep=C;C=back;
      var l=follow(to,mine).map(function(q){
        return {a:q.b,b:q.a,la:q.lb,lb:q.la};});
      C=keep;
      var pts=pointsAt(l,m.t==='polygon');
      appear(m,[0.7,0.1],function(k){return {points:pts(k)};});
    }

    /* ---- everything, in the second drawing's order ----
       What is going stays on what it lay on, and is under what comes there.
       Lines first: they say where a point with no partner starts and
       ends. */
    var L={l:1,a:1,b:1};
    function pointIn(m){
      var id=m.s+'\u0002'+cb[m.c],from=starts[id],late=drawn[id];
      var r=n0(m.a.r),x=n0(m.a.cx),y=n0(m.a.cy);
      put('circle',m.cl,m.a,function(p){
        var k=ease(p);
        if(late!=null) return {r:r2(r*ramp(k,late*0.94,late*0.94+0.06))};
        return {r:r2(r*ramp(p,0.1,0.8)),
          cx:from?r2(mix(from[0],x,k)):x,cy:from?r2(mix(from[1],y,k)):y};});
    }
    function pointOut(m){
      var to=ends[m.s+'\u0002'+ca[m.c]],r=n0(m.a.r);
      var x=n0(m.a.cx),y=n0(m.a.cy);
      put('circle',m.cl,m.a,function(p){
        var k=ease(p);
        return {r:r2(r*ramp(p,0.9,0.2)),
          cx:to?r2(mix(x,to[0],k)):x,cy:to?r2(mix(y,to[1],k)):y};});
    }
    function value(a,b){
      var cl=(a||b).cl||(b||a).cl;
      if(a&&b){
        if(a.arc&&b.arc)
          wedge({fill:a.a.fill,arc:a.arc},{fill:b.a.fill,arc:b.arc},b,cl);
        else if(a.t==='rect'&&b.t==='rect'&&!a.side!==!b.side) turn(a,b,cl);
        else if(a.t===b.t&&!a.arc) move(b.t,a.a,b.a,cl);
        else if((a.arc||b.arc)&&a.t!=='circle'&&b.t!=='circle')
          swing(a,b,cl);
        else {
          var w=between({fill:a.a.fill},{fill:b.a.fill}),
            o=outline(ring(a),ring(b));
          put('polygon',cl,w.still,function(p){
            var k=ease(p),v=w.at(k);
            v.points=o(k);
            return v;});
        }
        return;
      }
      var m=a||b,q=null;
      if(m.arc){
        q=slit(m,a?A:B);
        if(!q){if(a) gone(m); else fresh(m);return;}
        var me={fill:m.a.fill,arc:m.arc},no={fill:m.a.fill,arc:q};
        if(a) wedge(me,no,m,cl); else wedge(no,me,m,cl);
      } else if(m.t==='circle'){
        if(a) pointOut(m); else pointIn(m);
      } else if(a) move(m.t,m.a,flat(m,B),cl);
      else move(m.t,flat(m,A),m.a,cl);
    }
    function lines(fn){
      var was=items;items=[];
      B.marks.forEach(function(m){if(L[m.m]) fn(m,mate.get(m));});
      var out=items;items=was;
      return out;
    }
    var joined=lines(function(m,a){if(a) line(a,m);}),
      came=lines(function(m,a){if(!a) lineIn(m);});
    /* what goes, by the last mark of the plot before it that stays (an
       axis's words and the key are not in the plot) */
    var on=new Map(),low=null;
    A.marks.forEach(function(m){
      var b=mate.get(m);
      if(b){
        if(m.m==='n'||m.t!=='text'&&m.m!=='k'&&m.m!=='kp') low=b;
        return;
      }
      if(!on.get(low)) on.set(low,[]);
      items=on.get(low);
      if(L[m.m]) lineOut(m);
      else if(m.m==='v'||m.m==='h') value(m,null);
      else gone(m,m.c==null?m.m&&ax[m.m]?tick(m,1):null:named(m,B));
    });
    items=on.get(null)||[];
    B.marks.forEach(function(m){
      var a=mate.get(m);
      if(L[m.m]) items.push((a?joined:came).shift());
      else if(m.m==='v'||m.m==='h') value(a,m);
      else if(!a) fresh(m,m.c==null?m.m&&ax[m.m]?tick(m,0):null
        :named(m,A));
      else if(m.t==='text'&&!turned(m.m)) words(a,m);
      else if(a.t===m.t&&!turned(m.m)) move(m.t,a.a,m.a,a.cl||m.cl);
      else{gone(a);fresh(m);}
      (on.get(m)||[]).forEach(function(q){items.push(q);});
    });
    return items;
  }
  /* ---- ...and drawn ----
     `svgs` are the drawings it goes through (each may be a function that
     makes it), the last of them in `el` and hidden while this plays over
     it; `ms` how long each way takes, and `at` how far in it already is, so
     that a slide drawn again half way goes on from there. At the end the
     last drawing is shown as it was made, so a chart at rest is exactly
     what chartSvg drew. */
  function chartMorph(el,svgs,ms,at,TWEEN){
    var doc=el.ownerDocument,W=doc.defaultView||window;
    var NS='http://www.w3.org/2000/svg',last=svgs[svgs.length-1];
    var pen=doc.createElement('canvas').getContext('2d');
    function hue(c){                /* a colour by name, as its numbers */
      if(!pen||!c||c==='none'||/^(#|rgb)/.test(c)) return c;
      pen.fillStyle='#000';pen.fillStyle=c;
      return pen.fillStyle;
    }
    function box(e){
      return ['x','y','width','height'].map(function(k){
        return +e.getAttribute(k)||0;});
    }
    function read(svg){
      var X={cats:[],log:svg.getAttribute('data-log')||'',marks:[],clip:null};
      try{X.cats=JSON.parse(svg.getAttribute('data-cats'))||[];}catch(e){}
      function nums(v){return v?v.split(' ').map(Number):[];}
      (function walk(host,s,cl){
        [].forEach.call(host.childNodes,function(n){
          var t=n.nodeName.toLowerCase(),m={t:t,cl:cl,s:s,a:{}};
          if(!n.getAttribute) return;
          if(t==='g'){walk(n,n.getAttribute('data-series')||s,cl);return;}
          if(t==='svg'){X.clip=box(n);walk(n,s,1);return;}
          [].forEach.call(n.attributes,function(q){
            var k=q.name,v=q.value;
            if(k.indexOf('data-')){
              m.a[k]=(k==='fill'||k==='stroke')?hue(v):v;return;}
            k=k.slice(5);
            m[k]=(k==='arc'||k==='on')?nums(v)
              :(k==='c'||k==='z'||k==='side')?+v:v;
          });
          if(t==='text') m.x=n.textContent;
          X.marks.push(m);
        });
      })(svg,'',0);
      return X;
    }
    var view=(last.getAttribute('viewBox')||'0 0 300 160').split(' ')
      .map(Number);
    var T=doc.createElementNS(NS,'svg'),live=null,seg=-1,over=false;
    ['viewBox','class','preserveAspectRatio'].forEach(function(k){
      T.setAttribute(k,last.getAttribute(k)||'');});
    T.setAttribute('data-morph','1');
    function drawing(i){
      return typeof svgs[i]==='function'?svgs[i]():svgs[i];}
    /* too many marks to move one by one: the first fades into the second */
    function fade(a,b){
      T.textContent='';
      live={on:[a,b].map(function(svg,j){
        var g=doc.createElementNS(NS,'g');
        [].forEach.call(svg.childNodes,function(n){
          g.appendChild(doc.importNode(n,true));});
        T.appendChild(g);
        return {n:g,was:{},at:function(p){return {opacity:j?p:1-p};}};
      }),cuts:[],from:view,to:view};
    }
    function ready(i){
      var a=drawing(i),b=drawing(i+1),A=read(a),B=read(b),cut=null;
      if(A.marks.length+B.marks.length>5000){fade(a,b);return;}
      T.textContent='';
      live={on:[],cuts:[],from:A.clip||view,to:B.clip||view};
      TWEEN(A,B,(i?1:0)+(i+2<svgs.length?2:0)).forEach(function(it){
        var n=doc.createElementNS(NS,it.t);
        Object.keys(it.a).forEach(function(k){n.setAttribute(k,it.a[k]);});
        /* what was cut at the plot's edges is cut on the way too */
        if(it.cl){
          if(!cut){
            cut=doc.createElementNS(NS,'svg');
            cut.setAttribute('overflow','hidden');
            T.appendChild(cut);live.cuts.push(cut);
          }
          cut.appendChild(n);
        } else{cut=null;T.appendChild(n);}
        live.on.push({n:n,at:it.at,was:{}});
      });
    }
    function paint(p){
      live.on.forEach(function(it){
        var o=it.at(p);
        Object.keys(o).forEach(function(k){
          if(it.was[k]===o[k]) return;
          it.was[k]=o[k];
          if(k==='#') it.n.textContent=o[k];
          else if(o[k]==null) it.n.removeAttribute(k);
          else it.n.setAttribute(k,o[k]);
        });
      });
      var c=live.from.map(function(v,i){return v+(live.to[i]-v)*p;});
      live.cuts.forEach(function(e){
        ['x','y','width','height'].forEach(function(k,i){
          e.setAttribute(k,c[i]);});
        e.setAttribute('viewBox',c.join(' '));
      });
    }
    function end(){
      if(over) return;
      over=true;
      last.style.display='';
      if(T.parentNode) T.parentNode.removeChild(T);
    }
    var t0=W.performance.now()-(at||0);
    function frame(){
      if(over) return false;
      var t=W.performance.now()-t0,i=0;
      while(i<ms.length&&t>=ms[i]){t-=ms[i];i++;}
      if(i>=ms.length){end();return false;}
      if(i!==seg){seg=i;ready(i);}
      paint(Math.max(0,t)/ms[i]);
      return true;
    }
    function go(){
      /* taken off the slide with what it was drawn on */
      if(!T.isConnected){end();return;}
      if(frame()) W.requestAnimationFrame(go);
    }
    try{
      if(!frame()) return {end:end};
    }catch(e){end();throw e;}
    last.style.display='none';
    el.insertBefore(T,last);
    W.requestAnimationFrame(go);
    /* a window nobody is looking at draws no frames, and has to come to the
       end all the same */
    W.setTimeout(end,ms.reduce(function(a,b){return a+b;},0)-(at||0)+200);
    return {end:end};
  }
