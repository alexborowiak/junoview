/* 48h-film-kit.js: a drawing that moves, as it is kept and as it is drawn.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- A film ----
     An animated drawing is a picture (`image`) with a `film`: every moment
     of it, as the shapes that were drawn. Code drew them, once, when Run
     was pressed (48i). What is kept is the drawing and no code is needed to
     play it, so a film plays in the show, in the presenter's window and in
     an exported page, and one written in Python plays with no Python.

     filmKit() is everything that reads one. It is carried into the exported
     page as text, so it uses nothing from this closure and has no "<"
     followed by "/". tests/test_animated_drawings.py calls it.

     A drawing is a list of calls, each a list of whole numbers:

       [kind, fill, line, width, opacity, look, ...where]

     Lengths are in tenths of a thousandth of the drawing's width, from its
     top left corner; angles in thousandths of a radian, clockwise; opacity
     in hundredths. `fill` and `line` are places in the film's list of words,
     from 1 (0 is none). The kinds, and what `where` is:

       1 path    x, y, x, y, ...
       2 circle  x, y, radius
       3 box     its middle x, y, width, height, corner, turn
       4 words   place in the list, x, y, size, turn
       5 arc     x, y, two radii, from, to, turn
       6 dots    radius, then x, y, x, y, ...
       7 cells   left, top, width, height, columns, colours' place, then a
                 number (0 to 255) a cell, a row at a time from the top

     `look` is bits: of a path 1 closed, 2 curved through its points, 4 a
     head at its end, 8 one at its start; of words 1 from the left, 2 from
     the right, 4 bold, 8 italic; of an arc 1 closed at its middle; of cells
     1 smooth; 16 dashed and 32 dotted of any line. */
  function filmKit(){
    var FIX=[0,0,3,6,5,7,1,6],EACH=[0,2,0,0,0,0,2,1],W=10000;

    /* ---- Packed ----
       What is kept of a number is how far it is from where it was going: as
       it was a moment before, or as far on again as it had just gone
       (whichever makes the smaller film). That is mostly nothing. So a film
       is, again and again, how many nothings there are and then a number,
       in as few bits as numbers of its sort have been taking.

       A path is written from the one a moment before (0), from its own
       point before (1), from both (3), or, when it is a trail that grows or
       slides, as how many of its points have gone, how many are still there
       (which may have moved) and what is new (2). */
    function pack(raw){
      var a=press(raw,0),b=press(raw,1);
      return a.length>b.length?b:a;
    }
    /* how far each number of a call has gone since a moment before: of a
       trail (`cut`), each point since that same point */
    function way(c,p,cut,to,e){
      if(!p||!cut&&p.length!==c.length) return null;
      var end=cut?to+cut[1]*e:c.length,on=cut?cut[0]*e:0;
      return c.map(function(v,i){
        if(i>=end) i=end-e+(i-end)%e;
        return c[i]-p[i<to?i:i+on];});
    }
    /* how many bits a number of this sort takes, from those before it */
    function sort(){
      var a=8,n=1;
      return {bits:function(){
          var k=0;
          while(k<20&&n<<k<a) k++;
          return k;},
        had:function(u){
          a+=u;
          if(++n>24){a=Math.ceil(a/2);n=12;}}};
    }
    function press(raw,on){
      var out=[],hold=0,held=0,zero=0,sorts=[],was=[],went=[];
      function push(v,n){
        hold=hold<<n|v;held+=n;
        while(held>7){held-=8;out.push(hold>>>held&255);}
        hold&=(1<<held)-1;
      }
      function count(v){              /* 0 is one bit, 1 and 2 three, ... */
        var n=31-Math.clz32(++v);
        push(0,n);
        if(n>12){push(v>>>12,n-11);push(v&4095,12);} else push(v,n+1);
      }
      function put(v,s){
        if(!v){zero++;return;}
        count(zero);zero=0;
        var q=sorts[s]||(sorts[s]=sort()),k=q.bits(),
          u=(v>0?v*2-1:-v*2)-1,many=u>>>k;
        if(many<20){push(1,many+1);push(u&(1<<k)-1,k);}
        else{push(0,20);push(u>>>16,16);push(u&65535,16);}
        q.had(u);
      }
      function cost(list){
        var n=0,run=1;
        for(var i=0;i<list.length;i++){
          if(!list[i]){run++;continue;}
          n+=97-2*Math.clz32(run)-Math.clz32(Math.abs(list[i]));run=1;}
        return n;
      }
      /* the part of `p` that `c` begins with, both from `at` on, in points:
         [how many of p go, how many are still there] */
      function shared(p,c,at,e){
        var n=(c.length-at)/e,m=(p.length-at)/e,best=[0,0];
        for(var d=0;d<m&&d<400;d++){
          if(p[at+d*e]!==c[at]||(e>1&&p[at+d*e+1]!==c[at+1])) continue;
          var k=0,same=true;
          while(same&&k<n&&d+k<m){
            for(var q=0;q<e;q++)
              if(p[at+(d+k)*e+q]!==c[at+k*e+q]) same=false;
            if(same) k++;
          }
          if(k>best[1]) best=[d,k];
          if(k>m/2) break;
        }
        return best;
      }
      /* the same of a trail that also moves, as one on something that
         turns: the points that have gone are as many as leave the rest
         nearest to where it was going */
      function slid(p,c,w,at,e){
        var n=(c.length-at)/e,m=(p.length-at)/e,best=[0,0],least=Infinity;
        for(var d=0;d<m&&d<60;d++){
          var k=Math.min(n,m-d),jump=Math.max(1,k>>5),far=0,seen=0;
          for(var i=0;i<k;i+=jump) for(var q=0;q<e;q++){
            var j=at+(i+d)*e+q;
            far+=Math.abs(c[at+i*e+q]-p[j]-(w?w[j]:0));seen++;}
          far=far/seen+(n-k)*0.5;
          if(far<least){least=far;best=[d,k];}
        }
        return best;
      }
      /* the way each number has gone since: from its point before, too */
      function rest(c,p,at,e,from,both){
        var o=[];
        for(var i=from;i<c.length;i++){
          var b=i-e<at?-1:i-e;
          o.push(c[i]-(p?p[i]:0)-(both&&b>=0?c[b]-(p?p[b]:0):0));}
        return o;
      }
      function list(c,p,w,at,e){
        var n=(c.length-at)/e,same=p&&p.length===c.length,ways=[],cut,k;
        ways[1]=rest(c,null,at,e,at,true);
        if(same){
          ways[0]=rest(c,p,at,e,at,false);
          if(w) ways[0]=ways[0].map(function(v,i){return v-w[at+i];});
          ways[3]=rest(c,p,at,e,at,true);
        }
        if(p&&e>1&&n>3){
          cut=shared(p,c,at,e);
          var still=cut[1]>n/2||cut[1]===(p.length-at)/e-cut[0];
          if(!still) cut=slid(p,c,w,at,e);
          if(cut[1]>2){
            ways[2]=[];
            for(k=0;k<cut[1]*e;k++){
              var j=at+cut[0]*e+k;
              ways[2].push(c[at+k]-p[j]-(w&&!still?w[j]:0));}
            ways[2]=ways[2].concat(rest(c,null,at,e,at+cut[1]*e,true));
          }
        }
        var how=1,least=Infinity;
        ways.forEach(function(v,i){
          k=cost(v)+(i===2?24:0);
          if(k<least){least=k;how=i;}});
        put(n-(p?(p.length-at)/e:0),20);put(how,21);
        if(how===2){put(cut[0],22);put(cut[1],23);put(still?0:1,18);}
        /* all that is across, then all that is down */
        for(var q=0;q<e;q++) for(k=q;k<ways[how].length;k+=e)
          put(ways[how][k],24+how*2+q);
        return how===2?cut:null;
      }
      push(on,1);
      raw.f.forEach(function(fr){
        put(fr.length-was.length,19);
        var goes=[];
        fr.forEach(function(c,i){
          var p=was[i],to=6+FIX[c[0]],w=on&&went[i],k;
          put(c[0]-(p?p[0]:0),0);
          if(p&&p[0]!==c[0]) p=w=null;
          for(k=1;k<to;k++) put(c[k]-(p?p[k]:0)-(w?w[k]:0),k);
          k=EACH[c[0]]?list(c,p,w,to,EACH[c[0]]):null;
          goes.push(on?way(c,p,k,to,EACH[c[0]]):null);
        });
        was=fr;went=goes;
      });
      if(zero) count(zero);
      push(0,7);
      var bin='';
      for(var i=0;i<out.length;i+=8192)
        bin+=String.fromCharCode.apply(null,out.slice(i,i+8192));
      return btoa(bin);
    }
    /* ...and read: a list of moments, each a list of calls. A path that is a
       trail has how much of the last one it is: `cut` [gone, still there]. */
    function read(text,n){
      var bin=atob(text),end=bin.length*8,at=0,zero=-1,sorts=[],frames=[],
        was=[],went=[],all=0;
      function bit(){
        if(at>=end) throw new Error('cut short');
        var b=bin.charCodeAt(at>>3)>>7-(at&7)&1;
        at++;
        return b;
      }
      function take(k){var v=0;while(k-->0) v=v*2+bit();return v;}
      function get(s){
        if(zero<0){
          var k=0;
          while(!bit()) if(++k>30) throw new Error('not a film');
          zero=(1<<k)+take(k)-1;
        }
        if(zero--) return 0;
        var q=sorts[s]||(sorts[s]=sort()),b=q.bits(),many=0,u;
        while(many<20&&!bit()) many++;
        u=many<20?many*(1<<b)+take(b):take(32);
        q.had(u);u++;
        return u%2?(u+1)/2:-u/2;
      }
      var on=bit();
      for(var f=0;f<n;f++){
        var len=was.length+get(19),fr=[],goes=[];
        if(!(len>=0&&len<1e5)) throw new Error('not a film');
        for(var i=0;i<len;i++){
          var p=was[i],w=on&&went[i],kind=get(0)+(p?p[0]:0),c=[kind];
          if(!(kind>0&&kind<8)) throw new Error('not a film');
          if(p&&p[0]!==kind) p=w=null;
          var to=6+FIX[kind],e=EACH[kind],k,q;
          for(k=1;k<to;k++) c.push(get(k)+(p?p[k]:0)+(w?w[k]:0));
          if(e){
            var m=get(20)+(p?(p.length-to)/e:0),how=get(21),d=0,s=0;
            all+=m*e;
            if(!(m>=0&&all<2e7)) throw new Error('not a film');
            if(how===2){
              d=get(22);s=get(23);var goesOn=get(18);
              if(!p||!(d>=0&&s>0&&s<=m&&(d+s)*e<=p.length-to))
                throw new Error('not a film');
              c.cut=[d,s];
            }
            if(how!==1&&how!==2&&(!p||p.length!==to+m*e))
              throw new Error('not a film');
            if(w&&w.length!==p.length) w=null;
            c.length=to+m*e;
            for(q=0;q<e;q++) for(k=to+q;k<c.length;k+=e){
              var v=get(24+how*2+q),b=k-e<to?-1:k-e;
              if(how===2&&k<to+s*e)
                v+=p[k+d*e]+(goesOn&&w?w[k+d*e]:0);
              else{
                if(how===0||how===3) v+=p[k];
                if(how===0&&w) v+=w[k]||0;
                if(how&&b>=0) v+=c[b]-(how===3?p[b]:0);
              }
              c[k]=v;
            }
          }
          fr.push(c);
          goes.push(on?way(c,p,c.cut,to,e):null);
        }
        frames.push(fr);was=fr;went=goes;
      }
      return frames;
    }

    /* ---- Between two moments ----
       Things go on evenly from one to the next. What is suddenly a long way
       off has not travelled there: it is where it was, then where it is. */
    function between(A,B,u,far){
      if(!B||u<=0) return A;
      function near(p,q,from,to){
        for(var i=from;i<to;i++) if(Math.abs(p[i]-q[i])>far) return false;
        return true;
      }
      /* a path that grew: its first points going, those still there on
         their way, the new ones coming out of the last of them, and what
         came after them before (an area's far corner) after them still */
      function trail(p,q,at){
        var o=q.slice(0,at),d=q.cut[0]*u,s=Math.floor(d),m=q.cut[1],
          on=q.cut[0]*2,end=at+on+m*2,i=at+s*2,j;
        function v(j){
          return j<at+on||j>=end?p[j]:p[j]+(q[j-on]-p[j])*u;}
        for(j=i;j<i+2;j++)
          o.push(v(j)+(d-s)*((j+2<p.length?v(j+2):v(j))-v(j)));
        for(i+=2;i<end;i++) o.push(v(i));
        var last=Math.min(p.length-end,q.length-at-m*2),
          more=(q.length-at-last)/2-m,k=more*u,w=Math.floor(k);
        i=at+m*2;
        for(j=0;j<w*2;j++) o.push(q[i+j]);
        if(w<more){
          i+=w*2;
          o.push(q[i-2]+(k-w)*(q[i]-q[i-2]),q[i-1]+(k-w)*(q[i+1]-q[i-1]));
        }
        for(j=last;j>0;j--){
          var a=p[p.length-j],b=q[q.length-j];
          o.push(Math.abs(b-a)>far?(u<0.5?a:b):a+(b-a)*u);}
        return o;
      }
      /* some dots of which the first have gone and others have come */
      function slide(p,q,at){
        var o=u<0.5?p.slice():q.slice(),on=q.cut[0]*2;
        for(var i=at;i<at+q.cut[1]*2;i++){
          var v=p[i+on]+(q[i]-p[i+on])*u;
          if(Math.abs(q[i]-p[i+on])<=far) o[u<0.5?i+on:i]=v;}
        return o;
      }
      return B.map(function(q,i){
        var p=A[i],to=6+FIX[q[0]];
        if(!p||p[0]!==q[0]) return u<0.5&&p?p:q;
        if(q.cut) return (q[0]===1?trail:slide)(p,q,to);
        if(p.length!==q.length||!near(p,q,6,q[0]===6||q[0]===1?q.length:to))
          return u<0.5?p:q;
        var o=u<0.5?p.slice():q.slice(),k;
        o[3]=p[3]+(q[3]-p[3])*u;
        o[4]=p[4]+(q[4]-p[4])*u;
        /* not the words themselves, nor how many columns */
        for(k=q[0]===4?7:6;k<(q[0]===7?10:q.length);k++)
          o[k]=p[k]+(q[k]-p[k])*u;
        return o;
      }).concat(u<0.5?A.slice(B.length):[]);
    }
    /* the calls at `k` of the way through (0 to 1) */
    function at(frames,k,dur){
      var n=frames.length-1,x=Math.max(0,Math.min(1,k||0))*n,i=Math.floor(x);
      return i>=n?frames[Math.max(0,n)]:between(frames[i],frames[i+1],x-i,
        800*Math.max(1,30*(dur||1)/Math.max(1,n)));
    }

    /* ---- Colours ----
       A name of the presentation's (`pal`, from the slide it is on), a name
       of a colour, #hex, hue(k), or mix(one, other, k) of any of them */
    var NAMED={blue:'#4a90d9',red:'#e5534b',green:'#3da56a',orange:'#ea8a3a',
      yellow:'#e8bb3a',purple:'#9268d6',pink:'#db659c',teal:'#2ea79f',
      grey:'#8b95a1',gray:'#8b95a1',white:'#ffffff',black:'#000000'};
    var RAMPS={heat:['#1b1033','#7a1f6b','#d6453f','#f59a3a','#fdf2a8'],
      viridis:['#440154','#3b528b','#21918c','#5ec962','#fde725'],
      ice:['#0b1c3a','#1f5fa8','#4fb3d9','#c9ecf7','#ffffff'],
      grey:['#000000','#ffffff']};
    function rgb(c,pal,deep){
      c=String(c||'').trim();
      var m=/^#([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(c);
      if(m){
        var h=m[1].length===3?m[1].replace(/./g,'$&$&'):m[1];
        return [0,2,4].map(function(i){return parseInt(h.substr(i,2),16);});
      }
      m=/^c([1-9]\d?)$/.exec(c);
      if(m&&pal.series&&pal.series.length)
        return rgb(pal.series[(m[1]-1)%pal.series.length],{},1);
      if(!deep&&Object.prototype.hasOwnProperty.call(pal,c)
         &&/^#/.test(pal[c])) return rgb(pal[c],pal,1);
      if(Object.prototype.hasOwnProperty.call(NAMED,c)) return rgb(NAMED[c],pal,1);
      m=/^hue\(([-\d.e]+)\)$/.exec(c);
      if(m) return [0,8,4].map(function(n){
        var k=(n+((+m[1]%1+1)%1)*12)%12;
        return Math.round(255*(0.6-0.28*Math.max(-1,
          Math.min(k-3,9-k,1))));});
      if(/^mix\(/.test(c)&&c.slice(-1)===')'){
        /* its three parts: a part may have commas of its own */
        var parts=[''],open=0;
        c.slice(4,-1).split('').forEach(function(x){
          if(x==='(') open++;
          if(x===')') open--;
          if(x===','&&!open) parts.push(''); else parts[parts.length-1]+=x;});
        if(parts.length===3){
          var a=rgb(parts[0],pal),b=rgb(parts[1],pal),
            u=Math.max(0,Math.min(1,+parts[2]||0));
          return a.map(function(v,i){return Math.round(v+(b[i]-v)*u);});
        }
      }
      return deep?[136,136,136]:rgb(pal.ink||'#888888',pal,1);
    }
    function hex(v){
      return '#'+v.map(function(x){
        return ('0'+Math.max(0,Math.min(255,x)).toString(16)).slice(-2);
      }).join('');
    }
    /* the 256 colours of some cells: a name, or two or more colours */
    function ramp(name,pal){
      name=String(name||'');
      var own=Object.prototype.hasOwnProperty.call(RAMPS,name),list=own
        ?RAMPS[name]:name==='accent'?['page','accent']
        :name==='ink'?['page','ink']:[],o=[],part='',open=0;
      if(!list.length) (name+' ').split('').forEach(function(x){
        if(x==='(') open++;
        if(x===')') open--;
        if(x===' '&&!open){if(part) list.push(part);part='';} else part+=x;});
      if(list.length===1) list=['page',list[0]];
      if(!list.length) list=RAMPS.viridis;
      list=list.map(function(c){return rgb(c,pal);});
      for(var i=0;i<256;i++){
        var x=i/255*(list.length-1),k=Math.min(list.length-2,Math.floor(x));
        o.push(list[k].map(function(v,j){
          return Math.round(v+(list[k+1][j]-v)*(x-k));}));
      }
      return o;
    }
    var FONT='system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",'
      +'sans-serif';
    /* a film's words as colours on one slide, each looked up once, and the
       slide's typeface */
    function inks(words,pal){
      var have={},ramps={};
      return {
        font:pal.font||FONT,
        css:function(i){
          return i?have[i]||(have[i]=hex(rgb(words[i-1],pal))):'';},
        ramp:function(i){
          return ramps[i]||(ramps[i]=ramp(words[i-1],pal));}};
    }

    /* ---- Its lines ---- */
    function dash(look,w){
      return look&16?[w*3.2,w*2.2]:look&32?[0.01,w*2.4]:null;}
    /* a path, said to `pen` {M, L, C, Z}, and where its heads are */
    function trace(c,pen){
      var n=(c.length-6)/2,shut=c[5]&1,i;
      function x(k){return c[6+2*(shut?(k+n)%n:Math.max(0,Math.min(n-1,k)))];}
      function y(k){return c[7+2*(shut?(k+n)%n:Math.max(0,Math.min(n-1,k)))];}
      if(n<1) return;
      pen.M(x(0),y(0));
      if(c[5]&2&&n>2) for(i=0;i<n-(shut?0:1);i++)
        pen.C(x(i)+(x(i+1)-x(i-1))/6,y(i)+(y(i+1)-y(i-1))/6,
          x(i+1)-(x(i+2)-x(i))/6,y(i+1)-(y(i+2)-y(i))/6,x(i+1),y(i+1));
      else for(i=1;i<n;i++) pen.L(x(i),y(i));
      if(shut) pen.Z();
    }
    /* the head at the end of a path, or its start: three points */
    function head(c,start){
      var n=(c.length-6)/2,i=start?0:n-1,x=c[6+2*i],y=c[7+2*i],k=i,s=0;
      /* its direction is that of the line a little way back */
      var len=Math.max(120,c[3]*4.2);
      while(start?k<n-1:k>0){
        k+=start?1:-1;
        s=Math.hypot(x-c[6+2*k],y-c[7+2*k]);
        if(s>len*0.6) break;
      }
      if(!s) return null;
      len=Math.min(len,s*1.4);
      var ux=(x-c[6+2*k])/s,uy=(y-c[7+2*k])/s,w=len*0.42;
      return [[x,y],[x-ux*len-uy*w,y-uy*len+ux*w],
        [x-ux*len+uy*w,y-uy*len-ux*w],[ux*len*0.8,uy*len*0.8]];
    }
    /* a line stops inside its head, not past its point */
    function shorten(c){
      if(!(c[5]&12)||c.length<10) return c;
      var o=c.slice(),h;
      if(c[5]&4&&(h=head(c,false))){
        o[o.length-2]-=h[3][0];o[o.length-1]-=h[3][1];}
      if(c[5]&8&&(h=head(c,true))){o[6]-=h[3][0];o[7]-=h[3][1];}
      return o;
    }

    /* ---- On a canvas ----
       `calls` on a drawing context, `k` pixels to a length of one; `pal`
       is inks(). `scrap()` gives a canvas to colour cells on. */
    function paint(g,calls,k,words,pal,scrap){
      g.save();
      g.scale(k,k);
      g.lineJoin='round';
      calls.forEach(function(c){
        var fill=pal.css(c[1]),line=pal.css(c[2]),w=c[3],look=c[5],d;
        if(c[4]<=0) return;
        g.globalAlpha=Math.min(1,c[4]/100);
        g.lineWidth=w;g.lineCap=c[0]===3?'butt':'round';
        d=dash(look,w);g.setLineDash(d||[]);
        if(fill) g.fillStyle=fill;
        if(line) g.strokeStyle=line;
        g.beginPath();
        if(c[0]===1){
          trace(shorten(c),{M:function(x,y){g.moveTo(x,y);},
            L:function(x,y){g.lineTo(x,y);},
            C:function(a,b,e,f,x,y){g.bezierCurveTo(a,b,e,f,x,y);},
            Z:function(){g.closePath();}});
          if(fill) g.fill();
          if(line&&w) g.stroke();
          if(line) [4,8].forEach(function(b){
            var h=look&b?head(c,b===8):null;
            if(!h) return;
            g.beginPath();g.fillStyle=line;
            g.moveTo(h[0][0],h[0][1]);g.lineTo(h[1][0],h[1][1]);
            g.lineTo(h[2][0],h[2][1]);g.fill();
          });
          return;
        }
        if(c[0]===2){
          if(c[8]<=0) return;
          g.arc(c[6],c[7],c[8],0,7);
        } else if(c[0]===3){
          g.save();g.translate(c[6],c[7]);
          if(c[11]) g.rotate(c[11]/1000);
          var bw=Math.abs(c[8]),bh=Math.abs(c[9]),
            r=Math.min(c[10],bw/2,bh/2);
          if(r>0&&g.roundRect) g.roundRect(-bw/2,-bh/2,bw,bh,r);
          else g.rect(-bw/2,-bh/2,bw,bh);
          if(fill) g.fill();
          if(line&&w) g.stroke();
          g.restore();
          return;
        } else if(c[0]===4){
          g.save();g.translate(c[7],c[8]);
          if(c[10]) g.rotate(c[10]/1000);
          g.font=(look&8?'italic ':'')+(look&4?'700 ':'400 ')+c[9]+'px '
            +pal.font;
          g.textAlign=look&1?'left':look&2?'right':'center';
          g.textBaseline='alphabetic';
          String(words[c[6]-1]||'').split('\n').forEach(function(t,i,all){
            var y=c[9]*(0.35+1.25*(i-(all.length-1)/2));
            if(line&&w) g.strokeText(t,0,y);
            if(fill) g.fillText(t,0,y);});
          g.restore();
          return;
        } else if(c[0]===5){
          if(c[8]<=0||c[9]<=0) return;
          var full=Math.abs(c[11]-c[10])>=6283;
          if(look&1&&!full) g.moveTo(c[6],c[7]);
          g.ellipse(c[6],c[7],c[8],c[9],c[12]/1000,c[10]/1000,
            full?c[10]/1000+7:c[11]/1000,c[10]>c[11]);
          if(look&1) g.closePath();
        } else if(c[0]===6){
          for(var i=7;i<c.length;i+=2){
            g.moveTo(c[i]+c[6],c[i+1]);g.arc(c[i],c[i+1],c[6],0,7);}
        } else if(c[0]===7){
          var cols=c[10],rows=Math.floor((c.length-12)/cols)||0;
          if(!rows) return;
          var s=scrap(cols,rows),q=s.getContext('2d'),
            px=q.createImageData(cols,rows),map=pal.ramp(c[11]);
          for(var j=0;j<cols*rows;j++){
            var v=map[Math.max(0,Math.min(255,c[12+j]))];
            px.data[4*j]=v[0];px.data[4*j+1]=v[1];px.data[4*j+2]=v[2];
            px.data[4*j+3]=255;
          }
          q.putImageData(px,0,0);
          g.imageSmoothingEnabled=!!(look&1);
          if(g.imageSmoothingEnabled) g.imageSmoothingQuality='high';
          g.drawImage(s,0,0,cols,rows,c[6],c[7],c[8],c[9]);
          return;
        }
        if(fill) g.fill();
        if(line&&w) g.stroke();
      });
      g.restore();
    }

    /* ---- As an SVG ----
       The same moment as a file of its own: the picture that stands for the
       film wherever nothing moves */
    function svg(calls,h,words,pal,title){
      function r(v){return Math.round(v)/10;}
      function esc(t){
        return String(t).replace(/[\u0000-\u0008\u000b-\u001f]/g,'')
          .replace(/&/g,'&amp;').replace(/[<]/g,'&lt;')
          .replace(/>/g,'&gt;').replace(/"/g,'&quot;');}
      function end(t){return '<'+'/'+t+'>';}
      function look(c){
        var d=dash(c[5],c[3]);
        return ' fill="'+(c[1]?pal.css(c[1]):'none')+'"'+(c[2]&&c[3]
          ?' stroke="'+pal.css(c[2])+'" stroke-width="'+r(c[3])
            +'" stroke-linejoin="round"'+(c[0]===3?'':' stroke-linecap="round"')
            +(d?' stroke-dasharray="'+d.map(r).join(' ')+'"':''):'')
          +(c[4]<100?' opacity="'+Math.round(c[4])/100+'"':'');
      }
      function turn(v,x,y){
        return v?' transform="rotate('+(v/1000*180/Math.PI).toFixed(2)+' '
          +r(x)+' '+r(y)+')"':'';}
      var out='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 '+r(W)+' '
        +r(h)+'" width="'+r(W)+'" height="'+r(h)+'">'
        +(title?'<title>'+esc(title)+end('title'):'');
      calls.forEach(function(c){
        if(c[4]<=0) return;
        if(c[0]===1){
          var d='';
          function P(){return [].slice.call(arguments).map(r).join(' ');}
          trace(shorten(c),{M:function(x,y){d+='M'+P(x,y);},
            L:function(x,y){d+='L'+P(x,y);},
            C:function(a,b,e,f,x,y){d+='C'+P(a,b,e,f,x,y);},
            Z:function(){d+='Z';}});
          out+='<path d="'+d+'"'+look(c)+'/>';
          if(c[2]) [4,8].forEach(function(b){
            var q=c[5]&b?head(c,b===8):null;
            if(q) out+='<path d="M'+P(q[0][0],q[0][1])+'L'+P(q[1][0],q[1][1])
              +'L'+P(q[2][0],q[2][1])+'Z" fill="'+pal.css(c[2])+'"'
              +(c[4]<100?' opacity="'+Math.round(c[4])/100+'"':'')+'/>';});
        } else if(c[0]===2){
          if(c[8]>0) out+='<circle cx="'+r(c[6])+'" cy="'+r(c[7])+'" r="'
            +r(c[8])+'"'+look(c)+'/>';
        } else if(c[0]===3){
          var bw=Math.abs(c[8]),bh=Math.abs(c[9]),
            round=Math.min(c[10],bw/2,bh/2);
          out+='<rect x="'+r(c[6]-bw/2)+'" y="'+r(c[7]-bh/2)+'" width="'+r(bw)
            +'" height="'+r(bh)+'"'+(round>0?' rx="'+r(round)+'"':'')+look(c)
            +turn(c[11],c[6],c[7])+'/>';
        } else if(c[0]===4){
          var ws=String(words[c[6]-1]||'').split('\n');
          ws.forEach(function(t,i){
            out+='<text x="'+r(c[7])+'" y="'+r(c[8]+c[9]*(0.35+1.25
              *(i-(ws.length-1)/2)))+'" font-size="'+r(c[9])
              +'" font-family="'+esc(pal.font)+'" text-anchor="'
              +(c[5]&1?'start':c[5]&2?'end':'middle')+'"'
              +(c[5]&4?' font-weight="700"':'')
              +(c[5]&8?' font-style="italic"':'')
              +(c[2]?' paint-order="stroke"':'')+look(c)
              +turn(c[10],c[7],c[8])+'>'+esc(t)+end('text');});
        } else if(c[0]===5){
          if(c[8]<=0||c[9]<=0) return;
          var a=c[10]/1000,b=c[11]/1000,x=c[6],y=c[7];
          if(Math.abs(b-a)>=6.283) out+='<ellipse cx="'+r(x)+'" cy="'+r(y)
            +'" rx="'+r(c[8])+'" ry="'+r(c[9])+'"'+look(c)+turn(c[12],x,y)
            +'/>';
          else out+='<path d="'+(c[5]&1?'M'+r(x)+' '+r(y)+'L':'M')
            +r(x+c[8]*Math.cos(a))+' '+r(y+c[9]*Math.sin(a))+'A'+r(c[8])+' '
            +r(c[9])+' 0 '+(Math.abs(b-a)>Math.PI?1:0)+' '+(b>a?1:0)+' '
            +r(x+c[8]*Math.cos(b))+' '+r(y+c[9]*Math.sin(b))
            +(c[5]&1?'Z':'')+'"'+look(c)+turn(c[12],x,y)+'/>';
        } else if(c[0]===6){
          /* a line of no length with round ends is a dot, and short to say */
          var p='',i;
          if(!c[2]&&c[1]){
            for(i=7;i<c.length;i+=2) p+='M'+r(c[i])+' '+r(c[i+1])+'h0';
            if(p&&c[6]>0) out+='<path d="'+p+'"'+look([6,0,c[1],2*c[6],c[4],0])
              +'/>';
            return;
          }
          for(i=7;i<c.length;i+=2)
            p+='M'+r(c[i]-c[6])+' '+r(c[i+1])+'a'+r(c[6])+' '+r(c[6])
              +' 0 1 0 '+r(2*c[6])+' 0a'+r(c[6])+' '+r(c[6])+' 0 1 0 '
              +r(-2*c[6])+' 0';
          if(p) out+='<path d="'+p+'"'+look(c)+'/>';
        } else if(c[0]===7) out+=cells(c);
      });
      /* cells, as a small picture of their own: a .bmp, which is its
         numbers and little else, a row at a time from the bottom */
      function cells(c){
        var cols=c[10],rows=Math.floor((c.length-12)/cols)||0,
          wide=Math.ceil(cols*3/4)*4,b=[66,77],map=pal.ramp(c[11]),i,j;
        if(!rows) return '';
        function n4(v){b.push(v&255,v>>8&255,v>>16&255,v>>>24);}
        n4(54+wide*rows);n4(0);n4(54);n4(40);n4(cols);n4(rows);
        b.push(1,0,24,0);n4(0);n4(wide*rows);n4(2835);n4(2835);n4(0);n4(0);
        for(j=rows-1;j>=0;j--){
          for(i=0;i<cols;i++){
            var v=map[Math.max(0,Math.min(255,c[12+j*cols+i]))];
            b.push(v[2],v[1],v[0]);}
          for(i=cols*3;i<wide;i++) b.push(0);
        }
        var bin='';
        for(i=0;i<b.length;i+=8192)
          bin+=String.fromCharCode.apply(null,b.slice(i,i+8192));
        return '<image x="'+r(c[6])+'" y="'+r(c[7])+'" width="'+r(c[8])
          +'" height="'+r(c[9])+'" preserveAspectRatio="none"'
          +(c[5]&1?'':' style="image-rendering:pixelated"')
          +(c[4]<100?' opacity="'+Math.round(c[4])/100+'"':'')
          +' href="data:image/bmp;base64,'+btoa(bin)+'"/>';
      }
      return out+end('svg');
    }

    /* ---- When ----
       How far through a film is `sec` seconds after it began. `m` is
       {dur, rep (times; 0 until its slide is left), back 1 to come back
       again, from and to (the part being played, 0 to 1)}: {k, over}. */
    function when(m,sec){
      var a=m.from||0,b=m.to==null?1:m.to,len=Math.max(0.01,(b-a)*m.dur),
        turn=len*(m.back?2:1),n=m.rep==null?1:m.rep,k;
      if(n&&sec>=turn*n) return {k:m.back?a:b,over:true};
      k=(Math.max(0,sec)%turn)/len;
      return {k:a+(b-a)*(k>1?2-k:k),over:false};
    }
    return {pack:pack,read:read,at:at,between:between,rgb:rgb,hex:hex,
      ramp:ramp,inks:inks,paint:paint,svg:svg,when:when,W:W};
  }
