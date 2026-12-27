  /* ---- The effects a stylesheet cannot draw ----
     Part of the deck editor's single IIFE (see 00-page.js); it does not
     parse on its own.

     Draw, dust, pieces, and the three of letters and numbers (48a). Each is
     a function of how much of the object is there, 0 to 1, so going out is
     coming in run backwards and any moment of one can be drawn by itself.
     `end` puts the object back exactly as it was.

     The whole function goes into an exported page as text (60), so it uses
     nothing of the editor's, and has no "<" followed by "/". */
  function fxKit(){
    var NS='http://www.w3.org/2000/svg',live=[];
    function clamp(v){return v<0?0:v>1?1:v;}
    function ramp(v,a,b){return clamp((v-a)/(b-a));}
    function soft(t){return t*t*(3-2*t);}
    function late(t){t=1-t;return 1-t*t*t;}
    /* the same numbers every time, so a moment looks the same twice */
    function dice(n){
      return function(){
        n=(n+0x6D2B79F5)|0;
        var t=Math.imul(n^(n>>>15),1|n);
        t=(t+Math.imul(t^(t>>>7),61|t))^t;
        return ((t^(t>>>14))>>>0)/4294967296;
      };
    }
    /* an element's style, changed for the run and put back after it */
    function keeper(){
      var was=[];
      return {
        set:function(el,o){
          if(!was.some(function(w){return w[0]===el;}))
            was.push([el,el.getAttribute('style')]);
          Object.keys(o).forEach(function(k){el.style[k]=o[k];});
        },
        back:function(){
          was.forEach(function(w){
            if(w[1]==null) w[0].removeAttribute('style');
            else w[0].setAttribute('style',w[1]);});
          was=[];
        }
      };
    }
    function size(el){
      return {w:el.offsetWidth||el.clientWidth,
        h:el.offsetHeight||el.clientHeight};
    }
    /* fn() with the object standing upright: the box of a turned line is
       not the line's */
    function upright(el,fn){
      var tf=el.style.transform,ro=el.style.rotate;
      el.style.transform='none';el.style.rotate='none';
      try{return fn();}
      finally{el.style.transform=tf;el.style.rotate=ro;}
    }
    /* a text box that comes in pieces: the elements of piece `j` */
    function piece(el,j){
      return [].slice.call(el.querySelectorAll('[data-part="'+j+'"]'));}
    /* the entry of a list that an element is in: its bullet stands outside
       it, to the left */
    function entry(n){
      return n&&n.closest?n.closest('li,[data-list]'):null;}
    function coming(n){
      var p=n.closest&&n.closest('[data-part]');
      return !!p&&p.style.visibility==='hidden';
    }
    /* parts that come one after another, each for its share of the time.
       `lap`: how much of itself the next one overlaps. */
    function inTurn(list,lap){
      var sum=0,at=0;
      list.forEach(function(p){p.n=Math.max(p.n,1e-6);sum+=p.n*(1-lap);});
      if(list.length) sum+=list[list.length-1].n*lap;
      list.forEach(function(p){
        p.a=at/sum;p.b=(at+p.n)/sum;at+=p.n*(1-lap);});
      return function(q){
        list.forEach(function(p){p.at(ramp(q,p.a,p.b));});};
    }

    /* ---- drawing a line ---------------------------------------------- */
    /* A line with a head on it is cut short, so that the head leads it. */
    function lead(path){
      var d=path.getAttribute('d')||'',src=path.cloneNode(false);
      var len=0,vis=path.style.visibility;
      try{len=src.getTotalLength();}catch(e){}
      if(!len) return null;
      return {n:len,end:function(){
        path.setAttribute('d',d);path.style.visibility=vis;},
        at:function(q){
        path.style.visibility=q>0?vis:'hidden';
        if(q>=1||q<=0){path.setAttribute('d',d);return;}
        var t=len*q,n=Math.max(1,Math.min(200,Math.ceil(t/4))),s='',i,p;
        for(i=0;i<=n;i++){
          p=src.getPointAtLength(t*i/n);
          s+=(i?'L':'M')+p.x.toFixed(2)+' '+p.y.toFixed(2);
        }
        path.setAttribute('d',s);
      }};
    }
    /* how long a line is in the units its dashes are counted in: the page's
       for one whose width does not scale with the drawing */
    function lineLen(n,cs){
      var len=0,k,p,m,x,y,ox,oy,out=0;
      try{len=n.getTotalLength();}catch(e){return 0;}
      if(!len||cs.vectorEffect!=='non-scaling-stroke') return len;
      try{m=n.getCTM();}catch(e){}
      if(!m) return len;
      for(k=0;k<=24;k++){
        p=n.getPointAtLength(len*k/24);
        x=p.x*m.a+p.y*m.c;y=p.x*m.b+p.y*m.d;
        if(k) out+=Math.sqrt((x-ox)*(x-ox)+(y-oy)*(y-oy));
        ox=x;oy=y;
      }
      return out*1.03;
    }
    /* the dashes that show the first `t` of a line, its own dashes kept */
    function dashes(own,t,len){
      if(!own.length) return t.toFixed(2)+' '+(len+9).toFixed(2);
      var out=[],i=0,left=t,on=true,v;
      while(left>0&&out.length<900){
        v=Math.max(own[i%own.length],0.01);
        out.push(Math.min(v,left).toFixed(2));
        left-=v;i++;on=!on;
      }
      /* the list ends on a gap: past it there is nothing */
      if(on) out.push('0');
      out.push((len+9).toFixed(2));
      if(out.length%2) out.push('0');
      return out.join(' ');
    }
    /* one shape of a drawing: its line is drawn, then it is filled */
    function mark(n,K){
      var cs=getComputedStyle(n),len=lineLen(n,cs);
      var line=cs.stroke&&cs.stroke!=='none'&&parseFloat(cs.strokeWidth)>0;
      var fill=cs.fill&&cs.fill!=='none',fo=parseFloat(cs.fillOpacity);
      var own=(cs.strokeDasharray&&cs.strokeDasharray!=='none')
        ?cs.strokeDasharray.split(/[ ,]+/).map(parseFloat)
          .filter(function(v){return isFinite(v)&&v>=0;}):[];
      if(own.length%2) own=own.concat(own);
      if(!own.some(function(v){return v>0;})) own=[];
      if(!isFinite(fo)) fo=1;
      if(!len) return {n:20,at:function(q){
        K.set(n,{opacity:q>=1?'':String(q)});}};
      /* one with no line of its own is drawn in its own colour first */
      if(!line) K.set(n,{stroke:cs.fill,vectorEffect:'non-scaling-stroke'});
      return {n:len,at:function(q){
        var t=len*(fill?ramp(q,0,0.72):q);
        var o={strokeDasharray:dashes(own,t,len),strokeDashoffset:'0',
          visibility:q>0?'':'hidden'};
        if(fill) o.fillOpacity=String(fo*soft(ramp(q,0.5,1)));
        if(!line) o.strokeWidth=(1.5*(1-ramp(q,0.8,1))).toFixed(2)+'px';
        K.set(n,o);
      }};
    }
    /* every line, shape and word of a picture made of them */
    function picture(svg,K){
      var out=[],n,w=document.createTreeWalker(svg,NodeFilter.SHOW_ELEMENT,
        {acceptNode:function(x){
          var t=x.nodeName.toLowerCase();
          if(/^(defs|marker|mask|pattern|symbol|style|title|desc|filter)$/
            .test(t)||/^clippath$|gradient$/.test(t))
            return NodeFilter.FILTER_REJECT;
          if(t==='text'||t==='image'||t==='foreignobject'||t==='use')
            return NodeFilter.FILTER_ACCEPT;
          return x.getTotalLength?NodeFilter.FILTER_ACCEPT
            :NodeFilter.FILTER_SKIP;
        }},false);
      while((n=w.nextNode())) out.push(n);
      return out.map(function(x){
        if(x.getTotalLength) return mark(x,K);
        var o=getComputedStyle(x).opacity;
        return {n:20,at:function(q){
          K.set(x,{opacity:q>=1?'':String(+o*q)});}};
      });
    }
    /* the edge of a box, drawn round it by a line beside it */
    function edge(el){
      var cs=getComputedStyle(el),w=el.offsetWidth,h=el.offsetHeight;
      var bw=cs.borderTopStyle!=='none'?parseFloat(cs.borderTopWidth)||0:0;
      var none=/^rgba\(0, 0, 0, 0\)$|^transparent$/;
      var col=bw&&!none.test(cs.borderTopColor)?cs.borderTopColor
        :!none.test(cs.backgroundColor)?cs.backgroundColor:'';
      if(!col&&cs.backgroundImage==='none') return null;
      if(!col) col=cs.color;
      if(!w||!h) return null;
      function r(v,i){
        var p=String(v).split(' '),x=p[i]||p[0];
        return /%$/.test(x)?parseFloat(x)/100*(i?h:w):parseFloat(x)||0;}
      var t=bw||2,k=t/2,x1=w-k,y1=h-k;
      var c=['TopLeft','TopRight','BottomRight','BottomLeft'].map(function(q){
        var v=cs['border'+q+'Radius'];
        return [Math.max(0,Math.min(w/2,r(v,0))-k),
          Math.max(0,Math.min(h/2,r(v,1))-k)];});
      function arc(p,x,y){
        return p[0]&&p[1]?'A'+p[0]+' '+p[1]+' 0 0 1 '+x+' '+y
          :'L'+x+' '+y;}
      var svg=document.createElementNS(NS,'svg'),
        path=document.createElementNS(NS,'path');
      path.setAttribute('d','M'+(k+c[0][0])+' '+k+'L'+(x1-c[1][0])+' '+k
        +arc(c[1],x1,k+c[1][1])+'L'+x1+' '+(y1-c[2][1])
        +arc(c[2],x1-c[2][0],y1)+'L'+(k+c[3][0])+' '+y1
        +arc(c[3],k,y1-c[3][1])+'L'+k+' '+(k+c[0][1])
        +arc(c[0],k+c[0][0],k)+'Z');
      path.setAttribute('fill','none');path.setAttribute('stroke',col);
      path.setAttribute('stroke-width',t);
      path.setAttribute('stroke-linejoin','round');
      if(/dashed|dotted/.test(cs.borderTopStyle)&&bw)
        path.setAttribute('stroke-dasharray',cs.borderTopStyle==='dotted'
          ?t+' '+t:2*t+' '+2*t);
      svg.appendChild(path);
      svg.setAttribute('class','fx-ink');
      svg.setAttribute('aria-hidden','true');
      svg.setAttribute('width',w);svg.setAttribute('height',h);
      svg.style.cssText='position:absolute;overflow:visible;'
        +'pointer-events:none;left:'+el.offsetLeft+'px;top:'+el.offsetTop
        +'px;width:'+w+'px;height:'+h+'px;transform:'+cs.transform
        +';transform-origin:'+cs.transformOrigin+';rotate:'+cs.rotate
        +';scale:'+cs.scale+';translate:'+cs.translate
        +';margin:'+cs.marginTop+' 0 0 '+cs.marginLeft
        +';z-index:'+cs.zIndex;
      return {svg:svg,path:path};
    }

    /* ---- words -------------------------------------------------------- */
    /* the runs of text of a box, or of the piece of it that comes now */
    function texts(el,j){
      var host=el.querySelector('.an-tx')||el,out=[];
      (j==null?[host]:piece(host,j)).forEach(function(root){
        var w=document.createTreeWalker(root,NodeFilter.SHOW_TEXT,null,false);
        var n,p;
        while((n=w.nextNode())){
          p=n.parentNode;
          if(!n.nodeValue||!p.closest) continue;
          if(p.closest('mjx-container,math,script,style,.an-buildno,'
            +'.an-lineno,.an-readno')) continue;
          if(j==null&&coming(p)) continue;   /* a piece still to come */
          out.push(n);
        }
      });
      return out;
    }
    /* the lines the words under `roots` stand on, in the order they are
       read: each {x,y,w,h} in the pixels of `host` */
    function lines(host,roots){
      var base=host.getBoundingClientRect(),k=host.offsetWidth
        ?base.width/host.offsetWidth:1,out=[],cur=null;
      function add(r,li){
        if(r.width<=0||r.height<=0) return;
        var x=(r.left-base.left)/k,y=(r.top-base.top)/k,w=r.width/k,
          h=r.height/k;
        if(cur&&y<cur.y+cur.h*0.55&&y+h>cur.y+cur.h*0.45
          &&x>=cur.x+cur.w-h*2){
          var b=Math.max(cur.y+cur.h,y+h);
          cur.y=Math.min(cur.y,y);cur.h=b-cur.y;
          cur.w=Math.max(cur.w,x+w-cur.x);
        } else {
          /* a bullet stands outside its line */
          var pad=li?h*1.5:h*0.12;
          cur={x:x-pad,y:y,w:w+pad,h:h};out.push(cur);
        }
      }
      function walk(n){
        var t=n.nodeName.toLowerCase(),i,r,li;
        if(n.nodeType===3){
          if(!/\S/.test(n.nodeValue)) return;
          r=document.createRange();r.selectNodeContents(n);
          li=entry(n.parentNode);
          [].forEach.call(r.getClientRects(),function(q){add(q,li);});
          return;
        }
        if(n.nodeType!==1||n.style.visibility==='hidden') return;
        if(t==='mjx-container'||t==='math'){
          var rows=n.querySelectorAll('mjx-mtr,mtr');
          if(rows.length>1) [].forEach.call(rows,function(q){
            add(q.getBoundingClientRect());});
          else add((n.querySelector('mjx-math')||n).getBoundingClientRect());
          return;
        }
        if(t==='svg'||t==='img'||t==='canvas'){
          add(n.getBoundingClientRect());return;}
        for(i=n.firstChild;i;i=i.nextSibling) walk(i);
      }
      roots.forEach(walk);
      return out;
    }
    /* Uncovered as they are read. For one piece of a box, what is covered is
       cut out of the box instead, so that the rest of it stays. */
    function write(el,K,j){
      var host=el.querySelector('.an-tx,.sh-tx')||el;
      if(getComputedStyle(host).display==='inline')
        K.set(host,{display:'block'});
      var ln=upright(el,function(){
        return lines(host,j==null?[host]:piece(host,j));});
      if(!ln.length) return null;
      /* room above and below a line, and none of it in the next one */
      ln.forEach(function(l,i){
        var up=l.y-l.h*0.3,dn=l.y+l.h*1.3;
        ln.forEach(function(m,k){
          if(i===k||m.x>l.x+l.w||l.x>m.x+m.w) return;
          if(m.y+m.h/2<l.y+l.h/2) up=Math.max(up,Math.min(l.y,m.y+m.h));
          else dn=Math.min(dn,Math.max(m.y,l.y+l.h*0.8));
        });
        l.up=up;l.dn=dn;
      });
      var sum=0,W=host.offsetWidth,H=host.offsetHeight;
      ln.forEach(function(l){sum+=l.w;});
      return {n:sum,at:function(q){
        if(q>=1){K.set(host,{clipPath:''});return;}
        var left=sum*q,d='';
        ln.forEach(function(l){
          var w=Math.max(0,Math.min(l.w,left));left-=l.w;
          var lean=w&&w<l.w?l.h*0.22:0,a=l.x+w+lean,b=l.x+w-lean;
          if(j==null){
            if(w) d+='M'+l.x.toFixed(1)+' '+l.up.toFixed(1)+'H'+a.toFixed(1)
              +'L'+b.toFixed(1)+' '+l.dn.toFixed(1)+'H'+l.x.toFixed(1)+'Z';
          } else if(w<l.w) d+='M'+a.toFixed(1)+' '+l.y.toFixed(1)
            +'H'+(l.x+l.w+9).toFixed(1)+'V'+(l.y+l.h).toFixed(1)
            +'H'+b.toFixed(1)+'Z';
        });
        K.set(host,{clipPath:j==null?"path('"+(d||'M0 0h0v0z')+"')"
          :"path(evenodd,'M-999 -999H"+(W+999)+'V'+(H+999)+'H-999Z'+d+"')"});
      }};
    }
    /* a table, row by row: each begins before the one above it is done */
    function table(el,K){
      var t=el.querySelector('table'),rows=[],m=6;
      upright(el,function(){
        var base=t.getBoundingClientRect(),
          k=base.width/(t.offsetWidth||1)||1;
        [].forEach.call(t.rows,function(r){
          var b=r.getBoundingClientRect();
          if(b.height) rows.push([(b.top-base.top)/k,(b.bottom-base.top)/k]);});
      });
      var w=t.offsetWidth,n=rows.length; if(!n||!w) return null;
      var each=1/(1+(n-1)*0.45);
      return {n:n,at:function(q){
        if(q>=1){K.set(t,{clipPath:''});return;}
        var d='';
        rows.forEach(function(r,i){
          var p=soft(ramp(q,i*each*0.45,i*each*0.45+each)); if(!p) return;
          d+='M'+-m+' '+(i?r[0]:r[0]-m).toFixed(1)+'H'+((w+2*m)*p-m).toFixed(1)
            +'V'+(i<n-1?r[1]:r[1]+m).toFixed(1)+'H'+-m+'Z';});
        K.set(t,{clipPath:"path('"+(d||'M0 0h0v0z')+"')"});
      }};
    }
    /* anything else is filled in with a broad pen, from one corner to the
       other */
    function scribble(el,K){
      var z=size(el),w=z.w,h=z.h; if(!w||!h) return null;
      var k=0.45,m=Math.max(20,h*0.08),span=w+k*h+2*m;
      var n=Math.max(4,Math.min(9,Math.round(span/(h*0.42)))),s=span/n;
      return {n:n*h,at:function(q){
        if(q>=1){K.set(el,{clipPath:''});return;}
        var f=n*q,i=Math.min(n-1,Math.floor(f)),t=soft(f-i),
          c=i*s-m,down=i%2===0,cap=s*0.32,y0=-m,y1=h+m;
        var Y=down?y0+(y1-y0+cap)*t-cap:y1-(y1-y0+cap)*t+cap,p=[],j,cc,y;
        function pt(c,y){
          p.push((c-k*y).toFixed(1)+'px '+y.toFixed(1)+'px');}
        p.push((-2*m-k*h).toFixed(1)+'px '+y0+'px');
        if(!down) pt(c,y0);
        else pt(c+s,y0);
        for(j=0;j<=8;j++){
          cc=down?c+s*(1-j/8):c+s*j/8;
          y=Y+(down?1:-1)*cap*Math.sin(Math.PI*j/8);
          pt(cc,Math.max(y0,Math.min(y1,y)));
        }
        if(down) pt(c,y1);
        else pt(c+s,y1);
        p.push((-2*m-k*h).toFixed(1)+'px '+y1+'px');
        K.set(el,{clipPath:'polygon('+p.join(',')+')'});
      }};
    }
    function draw(el,o){
      if(el.namespaceURI===NS){
        var one=lead(el);
        return one&&{at:function(q){one.at(soft(q));},end:one.end};
      }
      var K=keeper(),svg=el.querySelector('svg'),list,ink=null,go=null;
      var words=el.querySelector('.an-tx,.sh-tx'),wr=null;
      var fade=parseFloat(getComputedStyle(el).opacity)||1;
      function end(){
        K.back();
        if(ink&&ink.svg.parentNode) ink.svg.parentNode.removeChild(ink.svg);
      }
      K.set(el,{transition:'none'});
      if(words&&/\S/.test(words.textContent)) wr=write(el,K,o.j);
      if(o.j!=null){
        if(!wr){end();return null;}
        go=wr.at;
      } else if(el.querySelector('table')){
        var tb=table(el,K);if(tb) go=tb.at;
      } else if(svg&&!svg.closest('mjx-container')){
        list=picture(svg,K);
        if(list.length&&list.length<=420){
          var all=0;list.forEach(function(p){all+=p.n;});
          /* a pen's strokes follow each other; a chart's marks overlap */
          var pen=/\ban-(draw|svgshape|shaped)\b/.test(el.className);
          if(!pen) list.forEach(function(p){
            p.n=Math.max(p.n,all/list.length*0.5);
            p.n=Math.min(p.n,all/list.length*2);});
          var body=inTurn(list,pen?0
            :Math.min(0.92,1-1/Math.sqrt(list.length+1)));
          go=wr?function(q){body(ramp(q,0,0.55));wr.at(ramp(q,0.45,1));}
            :body;
        }
      }
      if(!go&&/\ban-(text|rect)\b/.test(el.className)&&(wr||!words)){
        ink=edge(el);
        if(!ink&&wr) go=wr.at;
        if(ink){
          var rim=mark(ink.path,K);
          el.parentNode.insertBefore(ink.svg,el.nextSibling);
          go=function(q){
            rim.at(soft(ramp(q,0,wr?0.4:0.8)));
            K.set(el,{opacity:q>=1?'':String(fade
              *soft(wr?ramp(q,0.12,0.3):ramp(q,0.6,1)))});
            if(wr) wr.at(ramp(q,0.25,1));
            ink.svg.style.opacity=String(fade*(1-ramp(q,0.96,1)));
          };
        }
      }
      if(!go){
        /* one with an outline of its own has no room for the pen's */
        var broad=getComputedStyle(el).clipPath==='none'&&scribble(el,K);
        if(!broad){end();return null;}
        go=broad.at;
      }
      return {at:go,end:end};
    }

    /* ---- in many small copies ------------------------------------------ */
    /* the part of the object that comes, in its own pixels, and what holds
       it: all of it, or one piece of a text box */
    function region(el,j){
      if(j==null) return {x:0,y:0,w:el.offsetWidth,h:el.offsetHeight,
        of:[el]};
      return upright(el,function(){
        var b=el.getBoundingClientRect(),k=b.width/(el.offsetWidth||1)||1;
        var of=piece(el,j),l=1e9,t=1e9,r=-1e9,m=-1e9;
        of.forEach(function(p){
          [].forEach.call(p.getClientRects(),function(c){
            /* a bullet stands outside its line */
            var pad=entry(p)===p?1.5*parseFloat(
              getComputedStyle(p).fontSize):0;
            l=Math.min(l,c.left-pad*k);t=Math.min(t,c.top);
            r=Math.max(r,c.right);m=Math.max(m,c.bottom);});});
        return r>l&&m>t?{x:(l-b.left)/k,y:(t-b.top)/k,w:(r-l)/k,h:(m-t)/k,
          of:of}:null;
      });
    }
    /* `n` copies of the object where it stands, each to show its own part
       of it. None for what cannot be copied (a film, a page) or is too big
       to be copied that often. */
    function copies(el,o,most,least,budget){
      if(el.namespaceURI===NS||el.querySelector('video,iframe,audio'))
        return null;
      var nodes=el.getElementsByTagName('*').length+1;
      var n=Math.min(most,Math.floor(budget/nodes)),z=region(el,o.j);
      if(n<least||!z||!z.w||!z.h) return null;
      var was=el.querySelectorAll('canvas'),list=[],i,c;
      for(i=0;i<n;i++){
        c=el.cloneNode(true);
        c.removeAttribute('data-idx');c.removeAttribute('id');
        c.removeAttribute('data-fx');
        c.setAttribute('aria-hidden','true');
        c.setAttribute('class',(c.getAttribute('class')||'')
          .replace(/\b(an-(anim|move)-[a-z]+|an-pv|an-out-js|sel|grpsel|primary)\b/g,'')
          +' fx-bit');
        [].forEach.call(c.querySelectorAll('.an-resize,.an-handle,.an-rotate,'
          +'.an-rotz,.an-adj,.an-buildno,.an-readno,.an-cellbtn,.cellparts'),
          function(x){x.parentNode.removeChild(x);});
        c.style.transition=c.style.animation='none';
        c.style.pointerEvents='none';
        /* one piece of a box comes without the box */
        if(o.j!=null){
          c.style.background='none';c.style.borderColor='transparent';
          c.style.boxShadow='none';
          [].forEach.call(c.querySelectorAll('[data-part],.an-shape-svg'),
            function(p){if(p.getAttribute('data-part')!==String(o.j))
              p.style.visibility='hidden';});
        }
        [].forEach.call(c.querySelectorAll('canvas'),function(v,k){
          try{v.getContext('2d').drawImage(was[k],0,0);}catch(e){}});
        list.push(c);
      }
      list.z=z;
      return list;
    }
    /* The copies put in, what they are of hidden, and what undoes it. `cut`
       is the outline of each copy's part, as path data: with it the object
       itself is drawn where parts are in place, in one piece, so that no
       seam shows between them. */
    function scatter(el,list,K,move,cut){
      var f=document.createDocumentFragment(),tf=el.style.transform||'';
      var op=parseFloat(getComputedStyle(el).opacity);
      if(!isFinite(op)) op=1;
      list.forEach(function(c){f.appendChild(c);});
      el.parentNode.insertBefore(f,el.nextSibling);
      K.set(el,{transition:'none'});
      if(list.z.of[0]!==el||getComputedStyle(el).clipPath!=='none') cut=null;
      var home='';
      return {
        at:function(q){
          var whole=q>=1,mv=list.map(function(c,i){return move(i,q);});
          if(cut&&!whole){
            var there=mv.map(function(m){return m.still?1:0;}).join('');
            if(there!==home){
              home=there;
              K.set(el,{visibility:there.indexOf('1')<0?'hidden':'',
                clipPath:"path('"+mv.map(function(m,i){
                  return m.still?cut[i]:'';}).join('')+"')"});
            }
          } else {
            home='';
            if(cut) K.set(el,{clipPath:''});
            list.z.of.forEach(function(p){
              K.set(p,{visibility:whole?'':'hidden'});});
          }
          list.forEach(function(c,i){
            var m=mv[i],hid=whole||m.o<=0||!!cut&&!!m.still;
            if(c._hid!==hid){c._hid=hid;
              c.style.visibility=hid?'hidden':'visible';}
            if(hid) return;
            c.style.opacity=(op*Math.min(1,m.o)).toFixed(3);
            c.style.transform='translate('+m.x.toFixed(1)+'px,'
              +m.y.toFixed(1)+'px) '+tf+(m.t||'');
          });
        },
        end:function(){
          list.forEach(function(c){
            if(c.parentNode) c.parentNode.removeChild(c);});
          K.back();
        }
      };
    }
    function reach(el){
      var p=el.offsetParent||el.parentNode;
      return {w:p.clientWidth||900,h:p.clientHeight||506};
    }
    /* Dust: the object is cut into grains and the grains are dealt out to
       the copies, those on the side the wind blows to first. Each copy is
       blown its own way. */
    function dust(el,o){
      var list=copies(el,o,26,6,5200); if(!list) return null;
      var z=list.z,n=list.length,R=dice(7),P=reach(el);
      var m=o.j==null?Math.min(30,z.w*0.1):2,w=z.w+2*m,h=z.h+2*m;
      var g=Math.max(2.5,Math.sqrt(w*h/2600)),cols=Math.ceil(w/g),
        rows=Math.ceil(h/g),ds=[],r,c,t,j,side=o.d==='l'?-1:1;
      for(j=0;j<n;j++) ds.push('');
      for(r=0;r<rows;r++) for(c=0;c<cols;c++){
        t=(c+0.5)/cols;if(side>0) t=1-t;
        j=Math.floor(clamp(t*0.72+R()*0.28)*n*0.999);
        ds[j]+='M'+(z.x+c*g-m).toFixed(1)+' '+(z.y+r*g-m).toFixed(1)
          +'h'+(g+1).toFixed(1)+'v'+(g+1).toFixed(1)
          +'h-'+(g+1).toFixed(1)+'z';
      }
      var far=Math.max(90,Math.min(P.w*0.2,z.w*0.6));
      var go=list.map(function(e,i){
        e.style.clipPath="path('"+(ds[i]||'M0 0h0v0z')+"')";
        return {x:side*far*(0.5+R()*0.9),y:-far*(0.12+R()*0.75),
          r:(R()-0.5)*30,s:i/n*0.58,b:R()};});
      return scatter(el,list,keeper(),function(i,q){
        var p=go[i],t=ramp(1-q,p.s,p.s+0.42),e=t*t*(1.6-0.6*t);
        return {still:!t,x:p.x*e,y:p.y*e+Math.sin(t*5+p.b*6)*far*0.05*t,
          o:1-soft(ramp(t,0.25,1)),
          t:t?' rotate('+(p.r*e).toFixed(2)+'deg) scale('
            +(1-0.12*t).toFixed(3)+')':''};
      },ds);
    }
    /* Pieces: cut along cracks, four-sided and three-sided. Coming in they
       fly together; going out they are thrown and fall. */
    function bits(el,o){
      var list=copies(el,o,44,6,4200); if(!list) return null;
      var z=list.z,n=list.length,R=dice(23),P=reach(el);
      var m=o.j==null?Math.min(24,z.w*0.06):2,w=z.w+2*m,h=z.h+2*m;
      /* a third of the cells are cracked across, so 3/4 as many cells */
      var cells=Math.max(2,Math.floor(n*0.74)),
        cols=Math.max(1,Math.round(Math.sqrt(cells*w/h))),
        rows=Math.max(1,Math.floor(cells/cols)),pt=[],r,c,poly=[];
      while(cols*rows>n&&cols>1) cols--;
      for(r=0;r<=rows;r++){
        pt.push([]);
        for(c=0;c<=cols;c++) pt[r].push([
          z.x+w*(c+(c&&c<cols?(R()-0.5)*0.62:0))/cols-m,
          z.y+h*(r+(r&&r<rows?(R()-0.5)*0.62:0))/rows-m]);
      }
      var spare=n-cols*rows;
      for(r=0;r<rows;r++) for(c=0;c<cols;c++){
        var q=[pt[r][c],pt[r][c+1],pt[r+1][c+1],pt[r+1][c]];
        if(spare>0&&R()<0.45){
          spare--;
          if(R()<0.5) poly.push([q[0],q[1],q[2]],[q[0],q[2],q[3]]);
          else poly.push([q[0],q[1],q[3]],[q[1],q[2],q[3]]);
        } else poly.push(q);
      }
      list.length=Math.min(list.length,poly.length);
      var D=Math.sqrt(z.w*z.w+z.h*z.h)/2,fall=Math.max(P.h*0.9,z.h*1.6);
      var cut=[],go=list.map(function(e,i){
        var p=poly[i],x=0,y=0;
        p.forEach(function(v){x+=v[0]/p.length;y+=v[1]/p.length;});
        /* a pixel wider than it is, or the cracks would show once closed */
        cut.push('M'+p.map(function(v){
          var a=v[0]-x,b=v[1]-y,l=Math.sqrt(a*a+b*b)||1,k=1+1/l;
          return (x+a*k).toFixed(1)+' '+(y+b*k).toFixed(1);
        }).join('L')+'Z');
        e.style.clipPath="path('"+cut[i]+"')";
        /* from the middle of what comes, and from the middle of the copy,
           which is what a copy turns about */
        var ox=x-el.offsetWidth/2,oy=y-el.offsetHeight/2;
        x-=z.x+z.w/2;y-=z.y+z.h/2;
        var d=Math.sqrt(x*x+y*y)||1,v=0.5+R()*0.9;
        return {x:x,y:y,ox:ox,oy:oy,d:d/D,u:x/d,v:y/d,k:v,r:(R()-0.5)*2,
          a:R()*2-1,b:R()*2-1,s:R()};});
      function turn(p,deg){
        return ' translate('+p.ox.toFixed(1)+'px,'+p.oy.toFixed(1)+'px)'
          +' perspective(900px) rotate3d('+p.a.toFixed(2)+','+p.b.toFixed(2)
          +',1,'+deg.toFixed(1)+'deg) translate('+(-p.ox).toFixed(1)+'px,'
          +(-p.oy).toFixed(1)+'px)';}
      return scatter(el,list,keeper(),
        o.out?function(i,q){
          var p=go[i],t=1-q,f=ramp(t,0.1,1),crack=soft(ramp(t,0,0.08))*0.035,
            fly=late(f)*D*0.75*p.k;
          return {x:p.x*crack+p.u*fly+p.r*D*0.2*f,
            y:p.y*crack+p.v*fly*0.8-D*0.25*f+fall*f*f*(0.8+p.k*0.4),
            o:1-soft(ramp(f,0.72,1)),t:turn(p,p.r*(4*crack*28+240*f))};
        }:function(i,q){
          var p=go[i],t=ramp(q,p.s*0.22+p.d*0.16,0.7+p.s*0.12+p.d*0.18),
            e=1-late(t),far=D*(1.1+p.k*0.8)+60;
          return {still:t===1,x:p.u*far*e+p.r*70*e,y:p.v*far*e-40*e,
            o:t?Math.min(1,0.05+t*3.2):0,t:turn(p,p.r*200*e)};
        },cut);
    }

    /* ---- letters -------------------------------------------------------- */
    /* Typed a letter at a time. What is still to come keeps its place, so
       the lines do not move as they fill. */
    function type(el,o){
      var list=texts(el,o.j).map(function(n){
        return {n:n,t:n.nodeValue,p:n.parentNode};});
      var total=0,dot=dots(list);list.forEach(function(x){
        x.l=Array.from(x.t);total+=x.l.length;});
      if(!total){dot.end();return null;}
      var bar=document.createElement('span');
      bar.className='fx-caret';bar.setAttribute('aria-hidden','true');
      list.forEach(function(x){
        x.a=document.createTextNode('');x.b=document.createElement('span');
        x.b.className='fx-later';x.b.textContent=x.t;x.k=0;
        x.n.parentNode.insertBefore(x.a,x.n);
        x.n.parentNode.replaceChild(x.b,x.n);
      });
      el.classList.add('an-typing');
      return {at:function(q){
        var left=Math.round(total*q),put=false;
        list.forEach(function(x){
          var k=Math.max(0,Math.min(x.l.length,left));
          left-=x.l.length;
          if(k!==x.k){
            x.k=k;x.a.nodeValue=x.l.slice(0,k).join('');
            x.b.textContent=x.l.slice(k).join('');}
          if(!put&&(k<x.l.length||left===0)){
            put=true;if(x.b.parentNode) x.b.parentNode.insertBefore(bar,x.b);}
        });
        dot.at(function(x){return x.k>0;});
      },end:function(){
        if(bar.parentNode) bar.parentNode.removeChild(bar);
        list.forEach(function(x){
          if(x.a.parentNode) x.a.parentNode.removeChild(x.a);
          if(x.b.parentNode) x.b.parentNode.replaceChild(x.n,x.b);});
        dot.end();el.classList.remove('an-typing');
      }};
    }
    /* a bullet waits for the first of its words */
    function dots(list){
      var out=[];
      list.forEach(function(x){
        var li=entry(x.p);
        if(li&&!out.some(function(d){return d.li===li;}))
          out.push({li:li,x:x,on:li.classList.contains('an-mk-wait')});
      });
      return {at:function(here){out.forEach(function(d){
          d.li.classList.toggle('an-mk-wait',d.on||!here(d.x));});},
        end:function(){out.forEach(function(d){
          d.li.classList.toggle('an-mk-wait',d.on);});}};
    }
    /* runs of a box's text, each held in a box as wide as it is, so that
       what is written in it meanwhile moves nothing else */
    function hold(el,part,find){
      var got=[];
      texts(el,part).forEach(function(n){
        var t=n.nodeValue,re=new RegExp(find.source,'g'),m,at=0,
          f=document.createDocumentFragment(),put=[];
        while((m=re.exec(t))){
          if(m.index>at) f.appendChild(document.createTextNode(
            t.slice(at,m.index)));
          var s=document.createElement('span');
          s.className='fx-word';s.textContent=m[0];
          f.appendChild(s);got.push({s:s,t:m[0],p:n.parentNode});
          at=m.index+m[0].length;put.push(s);
        }
        if(!put.length) return;
        if(at<t.length) f.appendChild(document.createTextNode(t.slice(at)));
        /* the pieces, so that the run itself can go back in their place */
        var all=[].slice.call(f.childNodes);
        n.parentNode.replaceChild(f,n);
        got[got.length-1].back=function(){
          var p=all[0].parentNode; if(!p) return;
          p.insertBefore(n,all[0]);
          all.forEach(function(x){if(x.parentNode===p) p.removeChild(x);});
        };
      });
      got.forEach(function(g){
        var cs=getComputedStyle(g.s);
        g.w=parseFloat(cs.width)||g.s.offsetWidth;
        g.mid=getComputedStyle(g.s.parentNode).textAlign==='center';});
      got.forEach(function(g){g.s.style.width=g.w+'px';});
      return got;
    }
    function give(got){got.forEach(function(g){if(g.back) g.back();});}
    /* Decode: every letter is another one, about as wide, until it settles,
       the first ones first */
    function code(el,o){
      var got=hold(el,o.j,/\S+/),total=0;
      if(!got.length) return null;
      /* a figure, a capital, a small letter, a letter of a script without
         them, or a mark, which stays as it is */
      function kind(c){
        return /[0-9]/.test(c)?0:c!==c.toLowerCase()?1:
          c!==c.toUpperCase()?2:c.charCodeAt(0)>0x2fff?3:4;}
      var sets=[Array.from('0123456789'),Array.from('ABCDEFGHIJKLMNOPQRSTUVWXYZ'),
        Array.from('abcdefghijklmnopqrstuvwxyz'),[],[]],near={};
      got.forEach(function(g){
        g.l=Array.from(g.t);g.a=total;total+=g.l.length;
        g.l.forEach(function(c){
          var k=kind(c);if(k&&sets[k].indexOf(c)<0) sets[k].push(c);});});
      /* the eight of its kind nearest to it in width, in its own type */
      var pen=document.createElement('canvas').getContext('2d');
      function alike(c,font){
        var key=font+c;
        if(near[key]) return near[key];
        pen.font=font;
        var w=pen.measureText(c).width;
        return (near[key]=sets[kind(c)].map(function(o){
          return [o,Math.abs(pen.measureText(o).width-w)];})
          .sort(function(a,b){return a[1]-b[1];}).slice(0,8)
          .map(function(o){return o[0];}));
      }
      got.forEach(function(g){
        var cs=getComputedStyle(g.s),font=[cs.fontStyle,cs.fontWeight,
          cs.fontSize,cs.fontFamily].join(' ');
        g.o=g.l.map(function(c){return kind(c)===4?[c]:alike(c,font);});});
      var dot=dots(got);
      var R=dice(5),when=[],i;
      for(i=0;i<total;i++) when.push(0.2+0.62*i/total+R()*0.18);
      return {at:function(q){
        var S=dice(Math.floor(q*26)+11);
        got.forEach(function(g){
          g.s.textContent=g.l.map(function(c,j){
            var k=g.a+j;
            if(q>=when[k]) return c;
            if(q<0.3*k/total) return ' ';
            return g.o[j][Math.floor(S()*g.o[j].length)];
          }).join('');
          g.s.classList.toggle('fx-raw',q<when[g.a+g.l.length-1]);
        });
        dot.at(function(g){return q>=0.3*g.a/total;});
      },end:function(){dot.end();give(got);}};
    }
    /* Count up: every number runs to what it says, written as it is
       written */
    function count(el,o){
      var got=hold(el,o.j,
        /\d{1,3}(?:[.,\u00a0\u2009\u202f' ]\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)?/);
      if(!got.length) return null;
      got.forEach(function(g){
        var m=/^(\d{1,3}(?:([.,\u00a0\u2009\u202f' ])\d{3})+|\d+)(?:([.,])(\d+))?$/
          .exec(g.t);
        g.sep=m[2]||'';g.pt=m[3]||'';g.dp=m[4]?m[4].length:0;
        /* 1,250 is one thousand; 1.250 with nothing else is read so too */
        g.v=+(m[1].replace(/\D/g,'')+(g.dp?'.'+m[4]:''));
        /* a year starts a lifetime before it, not at nought */
        g.from=(!g.sep&&!g.dp&&/^(19|20)\d\d$/.test(g.t))?g.v-60:0;
        g.s.style.textAlign=g.mid?'center':'right';
        g.pad=/^0\d/.test(m[1])?m[1].length:0;
      });
      function say(g,v){
        var s=v.toFixed(g.dp).split('.'),w=s[0];
        while(w.length<g.pad) w='0'+w;
        if(g.sep) w=w.replace(/\B(?=(\d{3})+$)/g,g.sep);
        return w+(g.dp?g.pt+s[1]:'');}
      var K=keeper(),op=parseFloat(getComputedStyle(el).opacity)||1;
      if(o.j!=null) K.set=function(){};     /* the rest of the box stays */
      return {at:function(q){
        var e=1-Math.pow(1-ramp(q,0.04,1),3.2);
        K.set(el,{transition:'none',
          opacity:q>=0.16?'':String(op*soft(q/0.16))});
        got.forEach(function(g){
          g.s.textContent=q>=1?g.t:say(g,g.from+(g.v-g.from)*e);});
      },end:function(){give(got);K.back();}};
    }

    /* ---- one object, made ready and played ------------------------------- */
    /* `o`: t the effect, out 1 for an exit, d its direction, s its seconds,
       j the piece of a text box that comes. Null when this object cannot do
       it. */
    function make(el,o){
      var f={draw:draw,dust:dust,bits:bits,type:type,code:code,
        count:count}[o.t];
      try{return f&&f(el,o)||null;}catch(e){return null;}
    }
    /* `o.key` is what the run is known by (stop): a piece of the box that
       `el` is. `o.back`: the object is there again after an exit. */
    function play(el,o){
      var key=o.key||el,m,r;
      stop(key);
      m=make(el,o); if(!m) return null;
      r={key:key,raf:0,t0:0};
      function frame(now){
        if(!el.isConnected){r.end();return;}
        if(!r.t0) r.t0=now;
        var t=clamp((now-r.t0)/((+o.s||1)*1000));
        m.at(o.out?1-t:t);
        if(t<1) r.raf=requestAnimationFrame(frame); else r.end();
      }
      r.end=function(){
        if(r.raf) cancelAnimationFrame(r.raf);
        live=live.filter(function(x){return x!==r;});
        m.end();
        if(o.out&&!o.back) el.style.visibility='hidden';   /* it has gone */
      };
      live.push(r);
      m.at(o.out?1:0);
      r.raf=requestAnimationFrame(frame);
      return r;
    }
    function stop(key){
      live.slice().forEach(function(r){if(!key||r.key===key) r.end();});}
    /* one with its effect marked on it (data-fx: effect, direction, seconds,
       out, piece). What cannot be drawn fades. */
    function go(el){
      var m=(el.getAttribute('data-fx')||'').split('|'),j=m[4]?+m[4]:null;
      var box=j==null?el:el.closest('.an-item'),was=el.style.animation;
      if(!m[0]||!box) return;
      if(play(box,{t:m[0],d:m[1],s:+m[2],out:+m[3],j:j,key:el})) return;
      el.style.animation=+m[3]?'anIn-fade .3s ease reverse forwards'
        :'anIn-fade .45s ease'+(was&&was!=='none'?','+was:'');
    }
    return {make:make,play:play,stop:stop,go:go};
  }
