/* 48i-film-code.js: the code of an animated drawing, run and read.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Drawing in code ----
     The code of a film is one function,

       draw(t, o)

     asked to draw at moments from the start (t is 0) to the end (1), in
     order. It draws with circle, line, text and the rest (FLM_WORDS), which
     are there before its first line runs, in JavaScript and in Python, and
     which do the same in both.

     It runs once, on Run, where a code box's code does (53c), in two parts
     under one name: the functions it draws with, then the code itself, so a
     line number in an error is the code's own. What comes back is the calls
     it made, as numbers and words (48h). */
  var FLM_MARK='@@junoview-film:';
  /* what a film may be, in numbers drawn; and how many moments: thirty a
     second, fewer in a long one */
  var FLM_MOST=3000000;
  function flmCount(dur){
    return Math.max(2,Math.min(601,Math.round(mopNum(dur,6,0.1,120)*30)+1));}
  /* what it can draw with, for the pane: [how it is written in JavaScript,
     in Python, what it does] */
  var FLM_WORDS=[
    ['function draw(t, o) { }','def draw(t, o):',
      'Asked at each moment. t goes from 0 to 1; o.time is the seconds so far, '
      +'o.dt those since the moment before'],
    ['view(-5, 5, -3, 3)','view(-5, 5, -3, 3)',
      'What is in view: from x and to x, from y and to y. Up is more'],
    ['circle(x, y, r, { fill: \'blue\' })','circle(x, y, r, fill=\'blue\')',
      'Also ellipse(x, y, rx, ry)'],
    ['dot(x, y, { size: 12 })','dot(x, y, size=12)',
      'A dot of the same size in any view. dots(points) draws many'],
    ['line(x1, y1, x2, y2)','line(x1, y1, x2, y2)',
      'arrow(x1, y1, x2, y2) has a head'],
    ['path(points, { smooth: true })','path(points, smooth=True)',
      'A line through points, [[x, y], ...], or through path(xs, ys)'],
    ['area(xs, ys, 0)','area(xs, ys, 0)','What is between a line and a level'],
    ['rect(x, y, w, h, { round: 8 })','rect(x, y, w, h, round=8)',
      'From its lower left corner'],
    ['arc(x, y, r, from, to, { pie: true })',
      'arc(x, y, r, start, end, pie=True)',
      'Angles as sin and cos have them'],
    ['text(\'words\', x, y, { size: 40 })','text(\'words\', x, y, size=40)',
      'align left or right, bold, italic'],
    ['cells(rows, { map: \'heat\' })','cells(rows, map=\'heat\')',
      'A grid of numbers from 0 to 1, coloured'],
    ['plot(0, 10, -1, 1, { x: \'time\' })','plot(0, 10, -1, 1, x=\'time\')',
      'In place of view: the axes of a graph, drawn'],
    ['mix(\'blue\', \'red\', 0.3)','mix(\'blue\', \'red\', 0.3)',
      'A colour between two. hue(k) goes round the rainbow'],
    ['ease(between(t, 0.2, 0.6))','ease(between(t, 0.2, 0.6))',
      'From 0 to 1 while t goes from 0.2 to 0.6, gently'],
    ['project(x, y, z, turn, tilt)','project(x, y, z, turn, tilt)',
      'Where a point in space is seen: [x, y, depth]'],
    ['rnd(-1, 1)','rnd(-1, 1)',
      'A number at random, the same each run. seed(2) gives others'],
    ['wait(0.5)','wait(0.5)',
      'The show stops there and goes on at the next click']];

  /* ---- The functions, in JavaScript ----
     Text by the time it runs, in another realm: nothing from here. `J` is
     {aspect, count, dur, most, mark}. */
  function flmPen(J){
    var G=globalThis,W=10000,H=Math.round(W/J.aspect),M=Math;
    var words=[],place=new Map(),frames=[],F=null,now=null,room=J.most,
      stops=[],first=null,V=null,state=1;
    var NAMES=('ink page accent quiet surface line warm lift blue red green '
      +'orange yellow purple pink teal grey gray white black').split(' ');
    var KEYS=('fill line color colour width opacity dash round turn size align '
      +'bold italic close smooth head pie map lo hi x y w h').split(' ');
    function bad(t){
      throw new Error((now==null?'':'At t = '+Number(now.toFixed(3))+', ')+t);}
    function num(v,who,what){
      var n=v===null||v===''||typeof v==='boolean'?NaN:Number(v);
      if(!isFinite(n)) bad(who+': '+what+' is not a number: '+String(v));
      return n;
    }
    function word(t){
      t=String(t);
      if(!place.has(t)){words.push(t);place.set(t,words.length);}
      return place.get(t);
    }
    function whole(v){return M.round(M.max(-1e6,M.min(1e6,v)))+0;}
    function X(x){return V.x+x*V.kx;}
    function Y(y){return V.y-y*V.ky;}
    function hex(v){
      return '#'+v.map(function(x){
        return ('0'+M.max(0,M.min(255,M.floor(x+0.5))).toString(16)).slice(-2);
      }).join('');
    }
    /* a colour, as the place of its name */
    function ink(v,who){
      if(v===undefined||v===null||v===false||v===''||v==='none') return 0;
      if(v===true) return word('ink');
      if(Array.isArray(v)&&v.length>2)
        return word(hex(v.slice(0,3).map(function(x){
          return num(x,who,'a colour')*(M.max(v[0],v[1],v[2])>1?1:255);})));
      var c=String(v).trim().toLowerCase().replace(/\s+/g,' '),m;
      if(NAMES.indexOf(c)>=0||/^c[1-9][0-9]?$/.test(c)
        ||/^#([0-9a-f]{3}|[0-9a-f]{6})$/.test(c)) return word(c);
      if(/^(mix|hue)\(.*\)$/.test(c)) return word(c.replace(/ /g,''));
      m=/^rgba?\(\s*([\d.]+)[ ,]+([\d.]+)[ ,]+([\d.]+)/.exec(c);
      if(m) return word(hex([+m[1],+m[2],+m[3]]));
      m=/^hsla?\(\s*(-?[\d.]+)[ ,]+([\d.]+)%[ ,]+([\d.]+)%/.exec(c);
      if(m) return word(hex([0,8,4].map(function(n){
        var k=(n+((m[1]%360+360)%360)/30)%12,l=m[3]/100,
          a=m[2]/100*M.min(l,1-l);
        return 255*(l-a*M.max(-1,M.min(k-3,9-k,1)));})));
      bad(who+' does not know the colour '+JSON.stringify(v)
        +'. Use a name, such as ink, accent, blue or red, or a code, such as '
        +'#4a90d9');
    }
    /* how it looks: what is said, over what its kind is with nothing said */
    function look(o,who,main){
      o=o==null?{}:o;
      if(typeof o!=='object'||Array.isArray(o))
        bad(who+': how it looks goes in braces, such as { fill: \'blue\' }');
      Object.keys(o).forEach(function(k){
        if(KEYS.indexOf(k)<0) bad(who+' does not know "'+k+'". It can '
          +'have fill, line, width, opacity, dash, size, turn, round, '
          +'align, bold and head');
      });
      var c=o.color!==undefined?o.color:o.colour,s={o:o,bits:0};
      var fill=o.fill,line=o.line;
      if(c!==undefined){if(main==='fill') fill=c; else line=c;}
      if(fill===undefined&&line===undefined){
        if(main==='fill') fill='accent'; else line='ink';}
      s.fill=ink(fill,who);s.line=ink(line,who);
      s.width=o.width===undefined?3:M.max(0,num(o.width,who,'width'));
      s.op=o.opacity===undefined?1
        :M.max(0,M.min(1,num(o.opacity,who,'opacity')));
      if(o.dash) s.bits+=o.dash==='dots'?32:16;
      s.turn=o.turn===undefined?0:num(o.turn,who,'turn');
      return s;
    }
    function put(kind,s,where){
      if(!F) return;               /* outside draw: nothing to draw on */
      if(!V) G.view(-10,10,-10/J.aspect,10/J.aspect);
      var c=[kind,s.fill,s.line,whole(s.width*10),whole(s.op*100),s.bits]
        .concat(where());
      room-=c.length;
      if(room<0) bad('this draws more than a presentation can carry. Draw '
        +'fewer points, or make it shorter');
      F.push(c);
    }
    /* what is last in a call, when it says how it looks */
    function last(a,from){
      var v=a[a.length-1];
      return a.length>from&&v&&typeof v==='object'&&!Array.isArray(v)
        &&!ArrayBuffer.isView(v)?v:null;
    }
    /* points, from [[x, y], ...], [{x, y}, ...] or two lists; as the runs
       of them between any that are not numbers */
    function runs(a,who){
      var p=a[0],q=a[1],one=[],all=[one];
      if(!p||typeof p!=='object'||typeof p.length!=='number')
        bad(who+' needs points, such as [[0, 0], [1, 2]], or two lists');
      var two=q&&typeof q==='object'&&typeof q.length==='number';
      if(two&&q.length!==p.length) bad(who+': there are '+p.length+' x and '
        +q.length+' y');
      for(var i=0;i<p.length;i++){
        var v=p[i],x=two?v:v&&(v.length?v[0]:v.x),y=two?q[i]:v&&(v.length?v[1]:v.y);
        if(x==null||y==null||!isFinite(x)||!isFinite(y)){
          if(one.length) all.push(one=[]);
          continue;
        }
        one.push([+x,+y]);
      }
      return all.filter(function(r){return r.length;});
    }
    function flat(list){
      var out=[];
      list.forEach(function(p){out.push(whole(X(p[0])),whole(Y(p[1])));});
      return out;
    }
    function heads(s,h){
      if(h===true||h==='end') s.bits+=4;
      else if(h==='start') s.bits+=8;
      else if(h==='both') s.bits+=12;
    }
    var A={
      view:function(x0,x1,y0,y1,o){
        x0=num(x0,'view','from x');x1=num(x1,'view','to x');
        y0=num(y0,'view','from y');y1=num(y1,'view','to y');
        if(x1===x0||y1===y0) bad('view has no size');
        var kx=W/(x1-x0),ky=H/(y1-y0);
        if(!(o&&o.stretch)){
          var k=M.min(M.abs(kx),M.abs(ky));
          kx=kx<0?-k:k;ky=ky<0?-k:k;}
        V={kx:kx,ky:ky,x:W/2-(x0+x1)/2*kx,y:H/2+(y0+y1)/2*ky,
          at:[x0,x1,y0,y1]};
      },
      circle:function(x,y,r){
        var s=look(last(arguments,3),'circle','line');
        put(2,s,function(){return [whole(X(num(x,'circle','x'))),
          whole(Y(num(y,'circle','y'))),
          whole(M.max(0,num(r,'circle','the radius'))
            *M.min(M.abs(V.kx),M.abs(V.ky)))];});
      },
      ellipse:function(x,y,rx,ry){
        var s=look(last(arguments,4),'ellipse','line');
        put(5,s,function(){return [whole(X(num(x,'ellipse','x'))),
          whole(Y(num(y,'ellipse','y'))),
          whole(M.abs(num(rx,'ellipse','rx')*V.kx)),
          whole(M.abs(num(ry,'ellipse','ry')*V.ky)),0,6284,
          whole(-s.turn*1000)];});
      },
      dot:function(x,y){
        var s=look(last(arguments,2),'dot','fill'),z=s.o.size;
        put(2,s,function(){return [whole(X(num(x,'dot','x'))),
          whole(Y(num(y,'dot','y'))),
          whole(z===undefined?80:M.max(0,num(z,'dot','size'))*10)];});
      },
      dots:function(){
        var s=look(last(arguments,1),'dots','fill'),z=s.o.size;
        var r=runs(arguments,'dots');
        put(6,s,function(){
          return [whole(z===undefined?60:M.max(0,num(z,'dots','size'))*10)]
            .concat(flat([].concat.apply([],r)));});
      },
      line:function(x1,y1,x2,y2){
        var s=look(last(arguments,4),'line','line');
        heads(s,s.o.head);
        put(1,s,function(){return [whole(X(num(x1,'line','x1'))),
          whole(Y(num(y1,'line','y1'))),whole(X(num(x2,'line','x2'))),
          whole(Y(num(y2,'line','y2')))];});
      },
      arrow:function(x1,y1,x2,y2){
        var o=Object.assign({head:true},last(arguments,4));
        A.line(x1,y1,x2,y2,o);
      },
      path:function(){
        var o=last(arguments,1),s=look(o,'path',o&&o.fill!==undefined
          &&o.line===undefined?'fill':'line');
        if(s.o.close) s.bits+=1;
        if(s.o.smooth) s.bits+=2;
        heads(s,s.o.head);
        runs(arguments,'path').forEach(function(r){
          put(1,s,function(){return flat(r);});});
      },
      area:function(xs,ys,base){
        var s=look(last(arguments,2),'area','fill');
        if(s.o.opacity===undefined) s.op=0.25;
        s.bits+=1;
        var b=base===undefined||base&&typeof base==='object'
          &&typeof base.length!=='number'?0:base;
        var up=runs([xs,ys],'area')[0]||[],n=up.length;
        if(!n) return;
        /* a level is only its two ends */
        var all=typeof b==='number'
          ?[[up[0][0],b]].concat(up,[[up[n-1][0],b]])
          :up.concat((runs([xs,b],'area')[0]||[]).reverse());
        put(1,s,function(){return flat(all);});
      },
      rect:function(x,y,w,h){
        var s=look(last(arguments,4),'rect','fill');
        x=num(x,'rect','x');y=num(y,'rect','y');
        w=num(w,'rect','the width');h=num(h,'rect','the height');
        put(3,s,function(){return [whole(X(x+w/2)),whole(Y(y+h/2)),
          whole(M.abs(w*V.kx)),whole(M.abs(h*V.ky)),
          whole(s.o.round===undefined?0:num(s.o.round,'rect','round')*10),
          whole(-s.turn*1000)];});
      },
      arc:function(x,y,r,from,to){
        var o=last(arguments,5),s=look(o,'arc',o&&o.pie?'fill':'line');
        if(s.o.pie) s.bits+=1;
        put(5,s,function(){
          var z=num(r,'arc','the radius');
          return [whole(X(num(x,'arc','x'))),whole(Y(num(y,'arc','y'))),
            whole(M.abs(z*V.kx)),whole(M.abs(z*V.ky)),
            whole(-num(from,'arc','from')*1000),whole(-num(to,'arc','to')*1000),
            0];});
      },
      text:function(t,x,y){
        var s=look(last(arguments,3),'text','fill'),o=s.o;
        if(o.fill===undefined&&o.line===undefined&&o.color===undefined
          &&o.colour===undefined) s.fill=ink('ink','text');
        s.bits=(o.align==='left'?1:o.align==='right'?2:0)+(o.bold?4:0)
          +(o.italic?8:0);
        put(4,s,function(){return [word(t),whole(X(num(x,'text','x'))),
          whole(Y(num(y,'text','y'))),
          whole(o.size===undefined?360:M.max(1,num(o.size,'text','size'))*10),
          whole(-s.turn*1000)];});
      },
      cells:function(rows){
        var s=look(last(arguments,1),'cells','fill'),o=s.o;
        if(!rows||!rows.length||!rows[0]||!rows[0].length)
          bad('cells needs rows of numbers, such as [[0, 0.5], [1, 0]]');
        var cols=rows[0].length,lo=o.lo===undefined?0:num(o.lo,'cells','lo'),
          hi=o.hi===undefined?1:num(o.hi,'cells','hi');
        if(cols*rows.length>20000) bad('cells can have 20,000 at most, and '
          +'these are '+cols*rows.length);
        if(s.o.smooth) s.bits+=1;
        put(7,s,function(){
          var x=o.x===undefined?V.at[0]:num(o.x,'cells','x'),
            y=o.y===undefined?V.at[2]:num(o.y,'cells','y'),
            w=o.w===undefined?V.at[1]-V.at[0]:num(o.w,'cells','w'),
            h=o.h===undefined?V.at[3]-V.at[2]:num(o.h,'cells','h');
          var map=Array.isArray(o.map)?o.map.map(function(c){
            return words[ink(c,'cells')-1];}).join(' '):o.map||'viridis';
          var out=[whole(X(x)),whole(Y(y+h)),whole(M.abs(w*V.kx)),
            whole(M.abs(h*V.ky)),cols,word(map)];
          for(var j=0;j<rows.length;j++){
            if(rows[j].length!==cols) bad('cells: row '+(j+1)+' has '
              +rows[j].length+' numbers and the first has '+cols);
            for(var i=0;i<cols;i++){
              var v=(rows[j][i]-lo)/(hi-lo);
              out.push(v>0?v<1?M.floor(v*255+0.5):255:0);}
          }
          return out;});
      },
      /* a graph's axes round what is in view */
      plot:function(x0,x1,y0,y1,o){
        o=o||{};
        x0=num(x0,'plot','from x');x1=num(x1,'plot','to x');
        y0=num(y0,'plot','from y');y1=num(y1,'plot','to y');
        if(x1===x0||y1===y0) bad('plot has no size');
        var z=(o.size===undefined?26:num(o.size,'plot','size'))*10,
          l=z*(o.y?4.4:3),b=z*(o.x?3.4:1.9),r=z*0.9,u=z*(o.title?2.6:0.9);
        var kx=(W-l-r)/(x1-x0),ky=(H-u-b)/(y1-y0);
        V={kx:kx,ky:ky,x:l-x0*kx,y:H-b+y0*ky,at:[x0,x1,y0,y1]};
        function step(a,c,most){
          var w=M.abs(c-a)/most,p=M.pow(10,M.floor(M.log10(w)+1e-9)),f=w/p;
          return p*(f<1.001?1:f<2.001?2:f<5.001?5:10);}
        function marks(a,c,most,say){
          var s=step(a,c,most),d=M.max(0,-M.floor(M.log10(s)+1e-9)),
            i=M.ceil(M.min(a,c)/s-1e-6),n=M.floor(M.max(a,c)/s+1e-6);
          for(;i<=n;i++) say(i*s,(i*s).toFixed(d).replace(/^-(0\.?0*)$/,'$1')
            .replace('-','\u2212'));}
        var thin={color:'quiet',width:1.2,opacity:0.35},
          ax={color:'quiet',width:2},say={color:'quiet',size:z/10};
        marks(x0,x1,M.max(2,M.min(8,(W-l-r)/(z*4))),function(v,t){
          if(o.grid!==false) A.line(v,y0,v,y1,thin);
          raw(t,X(v),H-b+z*0.95,say,0);});
        marks(y0,y1,M.max(2,M.min(6,(H-u-b)/(z*2.4))),function(v,t){
          if(o.grid!==false) A.line(x0,v,x1,v,thin);
          raw(t,l-z*0.45,Y(v),say,2);});
        A.line(x0,y0,x1,y0,ax);A.line(x0,y0,x0,y1,ax);
        if(o.x) raw(o.x,l+(W-l-r)/2,H-z*0.85,say,0);
        if(o.y) raw(o.y,z*0.8,u+(H-u-b)/2,Object.assign({turn:M.PI/2},say),0);
        if(o.title) raw(o.title,l+(W-l-r)/2,z*1.25,
          {size:z/10*1.25,bold:true},0);
        function raw(t,x,y,how,align){
          var s=look(how,'plot','fill');
          if(how.color===undefined) s.fill=ink('ink','plot');
          s.bits=align+(how.bold?4:0);
          put(4,s,function(){return [word(t),whole(x),whole(y),
            whole(how.size*10),whole(-s.turn*1000)];});}
      },
      mix:function(a,b,k){
        return 'mix('+words[ink(a,'mix')-1]+','+words[ink(b,'mix')-1]+','
          +M.floor(M.max(0,M.min(1,num(k,'mix','the third')))*50+0.5)/50+')';},
      hue:function(k){
        k=num(k,'hue','it');
        return 'hue('+M.floor((k-M.floor(k))*90+0.5)/90+')';},
      clamp:function(v,lo,hi){
        return M.max(lo===undefined?0:lo,M.min(hi===undefined?1:hi,v));},
      lerp:function(a,b,k){return a+(b-a)*k;},
      between:function(t,a,b){
        return b===a?(t<a?0:1):M.max(0,M.min(1,(t-a)/(b-a)));},
      ease:function(k){k=M.max(0,M.min(1,k));return k*k*(3-2*k);},
      project:function(x,y,z,turn,tilt){
        turn=turn||0;tilt=tilt||0;
        var a=M.cos(turn),b=M.sin(turn),c=M.cos(tilt),d=M.sin(tilt),
          q=z*a-x*b;
        return [x*a+z*b,y*c-q*d,y*d+q*c];},
      seed:function(n){
        state=((M.floor(num(n,'seed','it'))*2654435761+1)%4294967296
          +4294967296)%4294967296;},
      rnd:function(a,b){
        state=(state+1831565813)%4294967296;
        var v=state;
        v=M.imul(v^v>>>15,v|1);
        v^=v+M.imul(v^v>>>7,v|61);
        v=((v^v>>>14)>>>0)/4294967296;
        return a===undefined?v:b===undefined?v*a:a+(b-a)*v;},
      wait:function(k){
        k=M.max(0,M.min(1,num(k,'wait','it')));
        if(stops.indexOf(k)<0) stops.push(k);}
    };
    Object.keys(A).forEach(function(k){G[k]=A[k];});
    A.seed(1);
    M.random=function(){return A.rnd();};
    G.jvFilm=function(draw){
      if(typeof draw!=='function') throw new Error('Write a function called '
        +'draw: function draw(t) { circle(0, 0, 4 * t); }');
      for(var i=0;i<J.count;i++){
        now=J.count>1?i/(J.count-1):0;
        F=[];frames.push(F);
        draw(now,{i:i,n:J.count,dur:J.dur,time:now*J.dur,
          dt:i?J.dur/(J.count-1):0,aspect:J.aspect});
      }
      now=null;
      console.log(J.mark+JSON.stringify({h:H,s:words,f:frames,
        c:stops.sort(function(a,b){return a-b;})}));
    };
  }

  /* ---- ...and in Python ----
     The same, word for word where the two languages let it be */
  var FLM_PY=[
    'def _jv_pen(J, G):',
    '    import json, math, sys, random as _random',
    '    W = 10000',
    '    H = math.floor(W / J["aspect"] + 0.5)',
    '    words, place, frames = [], {}, []',
    '    S = dict(F=None, now=None, room=J["most"], V=None, state=1)',
    '    stops = []',
    '    NAMES = ("ink page accent quiet surface line warm lift blue red green "',
    '             "orange yellow purple pink teal grey gray white black").split()',
    '    KEYS = ("fill line color colour width opacity dash round turn size align "',
    '            "bold italic close smooth head pie map lo hi x y w h").split()',
    '    import re',
    '    def bad(t):',
    '        raise ValueError(("" if S["now"] is None else "At t = %g, " % round(S["now"], 3)) + t)',
    '    def num(v, who, what):',
    '        try:',
    '            n = float("nan") if v is None or isinstance(v, (bool, str)) else float(v)',
    '        except (TypeError, ValueError):',
    '            n = float("nan")',
    '        if not math.isfinite(n):',
    '            bad("%s: %s is not a number: %r" % (who, what, v))',
    '        return n',
    '    def word(t):',
    '        t = str(t)',
    '        if t not in place:',
    '            words.append(t)',
    '            place[t] = len(words)',
    '        return place[t]',
    '    def whole(v):',
    '        return math.floor(max(-1e6, min(1e6, v)) + 0.5)',
    '    def X(x):',
    '        return S["V"]["x"] + x * S["V"]["kx"]',
    '    def Y(y):',
    '        return S["V"]["y"] - y * S["V"]["ky"]',
    '    def hexof(v):',
    '        return "#" + "".join("%02x" % max(0, min(255, math.floor(x + 0.5))) for x in v)',
    '    def ink(v, who):',
    '        if v is None or v is False or (isinstance(v, str) and v in ("", "none")):',
    '            return 0',
    '        if v is True:',
    '            return word("ink")',
    '        if hasattr(v, "tolist"):',
    '            v = v.tolist()',
    '        if isinstance(v, (tuple, list)) and len(v) > 2:',
    '            k = 1 if max(v[:3]) > 1 else 255',
    '            return word(hexof([num(x, who, "a colour") * k for x in v[:3]]))',
    '        c = " ".join(str(v).strip().lower().split())',
    '        if c in NAMES or re.match(r"^(c[1-9][0-9]?|#([0-9a-f]{3}|[0-9a-f]{6}))$", c):',
    '            return word(c)',
    '        if re.match(r"^(mix|hue)\\(.*\\)$", c):',
    '            return word(c.replace(" ", ""))',
    '        m = re.match(r"^rgba?\\(\\s*([\\d.]+)[ ,]+([\\d.]+)[ ,]+([\\d.]+)", c)',
    '        if m:',
    '            return word(hexof([float(x) for x in m.groups()]))',
    '        m = re.match(r"^hsla?\\(\\s*(-?[\\d.]+)[ ,]+([\\d.]+)%[ ,]+([\\d.]+)%", c)',
    '        if m:',
    '            hh, ss, ll = [float(x) for x in m.groups()]',
    '            ll /= 100',
    '            a = ss / 100 * min(ll, 1 - ll)',
    '            ks = [(n + (hh % 360) / 30) % 12 for n in (0, 8, 4)]',
    '            return word(hexof([255 * (ll - a * max(-1, min(k - 3, 9 - k, 1))) for k in ks]))',
    '        bad("%s does not know the colour %r. Use a name, such as ink, accent, blue or red, or a code, such as #4a90d9" % (who, v))',
    '    none = object()',
    '    def look(o, who, main):',
    '        for k in o:',
    '            if k not in KEYS:',
    '                bad("%s does not know \\"%s\\". It can have fill, line, width, opacity, dash, size, turn, round, align, bold and head" % (who, k))',
    '        c = o.get("color", o.get("colour", none))',
    '        fill, line = o.get("fill", none), o.get("line", none)',
    '        if c is not none:',
    '            if main == "fill":',
    '                fill = c',
    '            else:',
    '                line = c',
    '        if fill is none and line is none:',
    '            if main == "fill":',
    '                fill = "accent"',
    '            else:',
    '                line = "ink"',
    '        s = dict(o=o, bits=0)',
    '        s["fill"] = 0 if fill is none else ink(fill, who)',
    '        s["line"] = 0 if line is none else ink(line, who)',
    '        s["width"] = max(0, num(o.get("width", 3), who, "width"))',
    '        s["op"] = max(0, min(1, num(o.get("opacity", 1), who, "opacity")))',
    '        if o.get("dash"):',
    '            s["bits"] += 32 if o["dash"] == "dots" else 16',
    '        s["turn"] = num(o.get("turn", 0), who, "turn")',
    '        return s',
    '    def put(kind, s, where):',
    '        if S["F"] is None:',
    '            return',
    '        if S["V"] is None:',
    '            view(-10, 10, -10 / J["aspect"], 10 / J["aspect"])',
    '        c = [kind, s["fill"], s["line"], whole(s["width"] * 10), whole(s["op"] * 100), s["bits"]] + where()',
    '        S["room"] -= len(c)',
    '        if S["room"] < 0:',
    '            bad("this draws more than a presentation can carry. Draw fewer points, or make it shorter")',
    '        S["F"].append(c)',
    '    def plain(v):',
    '        return v.tolist() if hasattr(v, "tolist") else list(v)',
    '    def islist(v):',
    '        return v is not None and not isinstance(v, (str, dict)) and hasattr(v, "__len__")',
    '    def runs(a, who):',
    '        if not a or not (islist(a[0]) or hasattr(a[0], "__iter__")) or isinstance(a[0], str):',
    '            bad(who + " needs points, such as [(0, 0), (1, 2)], or two lists")',
    '        p = plain(a[0])',
    '        if len(a) > 1 and (islist(a[1]) or hasattr(a[1], "__iter__")):',
    '            q = plain(a[1])',
    '            if len(q) != len(p):',
    '                bad("%s: there are %d x and %d y" % (who, len(p), len(q)))',
    '            p = zip(p, q)',
    '        one = []',
    '        every = [one]',
    '        for v in p:',
    '            x, y = v[0], v[1]',
    '            if x is None or y is None or not math.isfinite(x) or not math.isfinite(y):',
    '                if one:',
    '                    one = []',
    '                    every.append(one)',
    '                continue',
    '            one.append((float(x), float(y)))',
    '        return [r for r in every if r]',
    '    def flat(points):',
    '        out = []',
    '        for x, y in points:',
    '            out.append(whole(X(x)))',
    '            out.append(whole(Y(y)))',
    '        return out',
    '    def heads(s, h):',
    '        if h is True or h == "end":',
    '            s["bits"] += 4',
    '        elif h == "start":',
    '            s["bits"] += 8',
    '        elif h == "both":',
    '            s["bits"] += 12',
    '    def view(x0, x1, y0, y1, stretch=False):',
    '        x0, x1 = num(x0, "view", "from x"), num(x1, "view", "to x")',
    '        y0, y1 = num(y0, "view", "from y"), num(y1, "view", "to y")',
    '        if x1 == x0 or y1 == y0:',
    '            bad("view has no size")',
    '        kx, ky = W / (x1 - x0), H / (y1 - y0)',
    '        if not stretch:',
    '            k = min(abs(kx), abs(ky))',
    '            kx, ky = math.copysign(k, kx), math.copysign(k, ky)',
    '        S["V"] = dict(kx=kx, ky=ky, x=W / 2 - (x0 + x1) / 2 * kx,',
    '                      y=H / 2 + (y0 + y1) / 2 * ky, at=(x0, x1, y0, y1))',
    '    def circle(x, y, r, **o):',
    '        s = look(o, "circle", "line")',
    '        put(2, s, lambda: [whole(X(num(x, "circle", "x"))), whole(Y(num(y, "circle", "y"))),',
    '            whole(max(0, num(r, "circle", "the radius")) * min(abs(S["V"]["kx"]), abs(S["V"]["ky"])))])',
    '    def ellipse(x, y, rx, ry, **o):',
    '        s = look(o, "ellipse", "line")',
    '        put(5, s, lambda: [whole(X(num(x, "ellipse", "x"))), whole(Y(num(y, "ellipse", "y"))),',
    '            whole(abs(num(rx, "ellipse", "rx") * S["V"]["kx"])), whole(abs(num(ry, "ellipse", "ry") * S["V"]["ky"])),',
    '            0, 6284, whole(-s["turn"] * 1000)])',
    '    def dot(x, y, **o):',
    '        s = look(o, "dot", "fill")',
    '        put(2, s, lambda: [whole(X(num(x, "dot", "x"))), whole(Y(num(y, "dot", "y"))),',
    '            whole(max(0, num(o.get("size", 8), "dot", "size")) * 10)])',
    '    def dots(*a, **o):',
    '        s = look(o, "dots", "fill")',
    '        r = runs(a, "dots")',
    '        put(6, s, lambda: [whole(max(0, num(o.get("size", 6), "dots", "size")) * 10)]',
    '            + flat([p for run in r for p in run]))',
    '    def line(x1, y1, x2, y2, **o):',
    '        s = look(o, "line", "line")',
    '        heads(s, o.get("head"))',
    '        put(1, s, lambda: [whole(X(num(x1, "line", "x1"))), whole(Y(num(y1, "line", "y1"))),',
    '            whole(X(num(x2, "line", "x2"))), whole(Y(num(y2, "line", "y2")))])',
    '    def arrow(x1, y1, x2, y2, **o):',
    '        o.setdefault("head", True)',
    '        line(x1, y1, x2, y2, **o)',
    '    def path(*a, **o):',
    '        s = look(o, "path", "fill" if "fill" in o and "line" not in o else "line")',
    '        if o.get("close"):',
    '            s["bits"] += 1',
    '        if o.get("smooth"):',
    '            s["bits"] += 2',
    '        heads(s, o.get("head"))',
    '        for r in runs(a, "path"):',
    '            put(1, s, lambda r=r: flat(r))',
    '    def area(xs, ys, base=0, **o):',
    '        s = look(o, "area", "fill")',
    '        if "opacity" not in o:',
    '            s["op"] = 0.25',
    '        s["bits"] += 1',
    '        up = (runs((xs, ys), "area") or [[]])[0]',
    '        if not up:',
    '            return',
    '        # a level is only its two ends',
    '        if islist(base):',
    '            all = up + (runs((xs, base), "area") or [[]])[0][::-1]',
    '        else:',
    '            all = [(up[0][0], base)] + up + [(up[-1][0], base)]',
    '        put(1, s, lambda: flat(all))',
    '    def rect(x, y, w, h, **o):',
    '        s = look(o, "rect", "fill")',
    '        x, y = num(x, "rect", "x"), num(y, "rect", "y")',
    '        w, h = num(w, "rect", "the width"), num(h, "rect", "the height")',
    '        put(3, s, lambda: [whole(X(x + w / 2)), whole(Y(y + h / 2)), whole(abs(w * S["V"]["kx"])),',
    '            whole(abs(h * S["V"]["ky"])), whole(num(o.get("round", 0), "rect", "round") * 10), whole(-s["turn"] * 1000)])',
    '    def arc(x, y, r, start, end, **o):',
    '        s = look(o, "arc", "fill" if o.get("pie") else "line")',
    '        if o.get("pie"):',
    '            s["bits"] += 1',
    '        z = num(r, "arc", "the radius")',
    '        put(5, s, lambda: [whole(X(num(x, "arc", "x"))), whole(Y(num(y, "arc", "y"))),',
    '            whole(abs(z * S["V"]["kx"])), whole(abs(z * S["V"]["ky"])),',
    '            whole(-num(start, "arc", "start") * 1000), whole(-num(end, "arc", "end") * 1000), 0])',
    '    def text(t, x, y, **o):',
    '        s = look(o, "text", "fill")',
    '        if not any(k in o for k in ("fill", "line", "color", "colour")):',
    '            s["fill"] = ink("ink", "text")',
    '        s["bits"] = dict(left=1, right=2).get(o.get("align"), 0) + (4 if o.get("bold") else 0) + (8 if o.get("italic") else 0)',
    '        put(4, s, lambda: [word(t), whole(X(num(x, "text", "x"))), whole(Y(num(y, "text", "y"))),',
    '            whole(max(1, num(o.get("size", 36), "text", "size")) * 10), whole(-s["turn"] * 1000)])',
    '    def cells(rows, **o):',
    '        s = look(o, "cells", "fill")',
    '        rows = plain(rows) if rows is not None else []',
    '        if not rows or not islist(rows[0]) or not len(rows[0]):',
    '            bad("cells needs rows of numbers, such as [[0, 0.5], [1, 0]]")',
    '        cols = len(rows[0])',
    '        lo, hi = num(o.get("lo", 0), "cells", "lo"), num(o.get("hi", 1), "cells", "hi")',
    '        if cols * len(rows) > 20000:',
    '            bad("cells can have 20,000 at most, and these are %d" % (cols * len(rows)))',
    '        if o.get("smooth"):',
    '            s["bits"] += 1',
    '        def where():',
    '            at = S["V"]["at"]',
    '            x, y = num(o.get("x", at[0]), "cells", "x"), num(o.get("y", at[2]), "cells", "y")',
    '            w, h = num(o.get("w", at[1] - at[0]), "cells", "w"), num(o.get("h", at[3] - at[2]), "cells", "h")',
    '            m = o.get("map") or "viridis"',
    '            if not isinstance(m, str):',
    '                m = " ".join(words[ink(c, "cells") - 1] for c in m)',
    '            out = [whole(X(x)), whole(Y(y + h)), whole(abs(w * S["V"]["kx"])), whole(abs(h * S["V"]["ky"])), cols, word(m)]',
    '            for j, row in enumerate(rows):',
    '                if len(row) != cols:',
    '                    bad("cells: row %d has %d numbers and the first has %d" % (j + 1, len(row), cols))',
    '                for v in row:',
    '                    v = (v - lo) / (hi - lo)',
    '                    out.append((math.floor(v * 255 + 0.5) if v < 1 else 255) if v > 0 else 0)',
    '            return out',
    '        put(7, s, where)',
    '    def plot(x0, x1, y0, y1, x="", y="", title="", grid=True, size=26):',
    '        x0, x1 = num(x0, "plot", "from x"), num(x1, "plot", "to x")',
    '        y0, y1 = num(y0, "plot", "from y"), num(y1, "plot", "to y")',
    '        if x1 == x0 or y1 == y0:',
    '            bad("plot has no size")',
    '        z = num(size, "plot", "size") * 10',
    '        l, b = z * (4.4 if y else 3), z * (3.4 if x else 1.9)',
    '        r, u = z * 0.9, z * (2.6 if title else 0.9)',
    '        kx, ky = (W - l - r) / (x1 - x0), (H - u - b) / (y1 - y0)',
    '        S["V"] = dict(kx=kx, ky=ky, x=l - x0 * kx, y=H - b + y0 * ky, at=(x0, x1, y0, y1))',
    '        def raw(t, px, py, how, align):',
    '            s = look(how, "plot", "fill")',
    '            if "color" not in how:',
    '                s["fill"] = ink("ink", "plot")',
    '            s["bits"] = align + (4 if how.get("bold") else 0)',
    '            put(4, s, lambda: [word(t), whole(px), whole(py), whole(how["size"] * 10), whole(-s["turn"] * 1000)])',
    '        def marks(a, c, most):',
    '            w = abs(c - a) / most',
    '            p = math.pow(10, math.floor(math.log10(w) + 1e-9))',
    '            f = w / p',
    '            st = p * (1 if f < 1.001 else 2 if f < 2.001 else 5 if f < 5.001 else 10)',
    '            d = max(0, -math.floor(math.log10(st) + 1e-9))',
    '            for i in range(math.ceil(min(a, c) / st - 1e-6), math.floor(max(a, c) / st + 1e-6) + 1):',
    '                yield i * st, re.sub(r"^-(0\\.?0*)$", r"\\1", "%.*f" % (d, i * st)).replace("-", chr(8722), 1)',
    '        thin = dict(color="quiet", width=1.2, opacity=0.35)',
    '        say = dict(color="quiet", size=z / 10)',
    '        for v, t in marks(x0, x1, max(2, min(8, (W - l - r) / (z * 4)))):',
    '            if grid:',
    '                line(v, y0, v, y1, **thin)',
    '            raw(t, X(v), H - b + z * 0.95, say, 0)',
    '        for v, t in marks(y0, y1, max(2, min(6, (H - u - b) / (z * 2.4)))):',
    '            if grid:',
    '                line(x0, v, x1, v, **thin)',
    '            raw(t, l - z * 0.45, Y(v), say, 2)',
    '        line(x0, y0, x1, y0, color="quiet", width=2)',
    '        line(x0, y0, x0, y1, color="quiet", width=2)',
    '        if x:',
    '            raw(x, l + (W - l - r) / 2, H - z * 0.85, say, 0)',
    '        if y:',
    '            raw(y, z * 0.8, u + (H - u - b) / 2, dict(turn=math.pi / 2, **say), 0)',
    '        if title:',
    '            raw(title, l + (W - l - r) / 2, z * 1.25, dict(size=z / 10 * 1.25, bold=True), 0)',
    '    def short(v):',
    '        return "%d" % v if v == math.floor(v) else repr(v)',
    '    def mix(a, b, k):',
    '        k = math.floor(max(0, min(1, num(k, "mix", "the third"))) * 50 + 0.5) / 50',
    '        return "mix(%s,%s,%s)" % (words[ink(a, "mix") - 1], words[ink(b, "mix") - 1], short(k))',
    '    def hue(k):',
    '        k = num(k, "hue", "it")',
    '        return "hue(%s)" % short(math.floor((k - math.floor(k)) * 90 + 0.5) / 90)',
    '    def clamp(v, lo=0, hi=1):',
    '        return max(lo, min(hi, v))',
    '    def lerp(a, b, k):',
    '        return a + (b - a) * k',
    '    def between(t, a, b):',
    '        return (0 if t < a else 1) if a == b else max(0, min(1, (t - a) / (b - a)))',
    '    def ease(k):',
    '        k = max(0, min(1, k))',
    '        return k * k * (3 - 2 * k)',
    '    def project(x, y, z, turn=0, tilt=0):',
    '        a, b, c, d = math.cos(turn), math.sin(turn), math.cos(tilt), math.sin(tilt)',
    '        q = z * a - x * b',
    '        return x * a + z * b, y * c - q * d, y * d + q * c',
    '    def seed(n):',
    '        n = math.floor(num(n, "seed", "it"))',
    '        S["state"] = (n * 2654435761 + 1) % 4294967296',
    '        _random.seed(n)',
    '        if "numpy" in sys.modules:',
    '            sys.modules["numpy"].random.seed(n)',
    '    def rnd(a=None, b=None):',
    '        M = 0xFFFFFFFF',
    '        v = S["state"] = (S["state"] + 1831565813) % 4294967296',
    '        v = ((v ^ v >> 15) * (v | 1)) & M',
    '        v ^= (v + (((v ^ v >> 7) * (v | 61)) & M)) & M',
    '        v = (v ^ v >> 14) / 4294967296',
    '        return v if a is None else v * a if b is None else a + (b - a) * v',
    '    def wait(k):',
    '        k = max(0, min(1, num(k, "wait", "it")))',
    '        if k not in stops:',
    '            stops.append(k)',
    '    class Moment:',
    '        pass',
    '    def film(draw):',
    '        if not callable(draw):',
    '            raise NameError("Write a function called draw: def draw(t): circle(0, 0, 4 * t)")',
    '        import inspect',
    '        try:                    # def draw(t) will do',
    '            two = bool(inspect.signature(draw).bind(0, None))',
    '        except Exception:',
    '            two = False',
    '        n = J["count"]',
    '        for i in range(n):',
    '            t = S["now"] = i / (n - 1) if n > 1 else 0',
    '            S["F"] = []',
    '            frames.append(S["F"])',
    '            o = Moment()',
    '            o.i, o.n, o.dur, o.time, o.aspect = i, n, J["dur"], t * J["dur"], J["aspect"]',
    '            o.dt = J["dur"] / (n - 1) if i else 0',
    '            draw(t, o) if two else draw(t)',
    '        S["now"] = None',
    '        getattr(sys.stdout, "whole", print)(chr(10) + J["mark"] + json.dumps(',
    '            dict(h=H, s=words, f=frames, c=sorted(stops)), separators=(",", ":")))',
    '    for f in (view, circle, ellipse, dot, dots, line, arrow, path, area, rect, arc, text, cells,',
    '              plot, mix, hue, clamp, lerp, between, ease, project, seed, rnd, wait):',
    '        G[f.__name__] = f',
    '    seed(1)',
    '    G["_jv_film"] = film',
    ''].join('\n');

  /* the two parts of a run: what it draws with, and the code with the asking
     after it. A line number of the first is nobody's to read: it is given a
     name of its own, which cdmSaid leaves out. */
  function flmProgram(lang,src,job){
    var j=JSON.stringify({aspect:job.aspect,count:job.count,dur:job.dur,
      most:FLM_MOST,mark:FLM_MARK});
    if(lang==='python') return [
      'exec(compile('+JSON.stringify(FLM_PY)+', "<drawing>", "exec"), '
        +'globals())\n_jv_pen(__import__("json").loads('+JSON.stringify(j)
        +'), globals())\nNone',
      String(src)+'\n\n_jv_film(globals().get("draw"))\n'];
    return ['('+String(flmPen)+')('+j+');\n//# sourceURL=drawing.js',
      String(src)+'\n\n;jvFilm(typeof draw==="undefined"?null:draw);'];
  }
