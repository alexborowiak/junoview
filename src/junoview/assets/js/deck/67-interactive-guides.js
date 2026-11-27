/* 67-interactive-guides.js: a sign and an arrow at the next thing to
   click. Part of the deck editor's single IIFE (see 00-page.js); it does
   not parse on its own. */
  /* ---- Interactive guides ----
     The lines objects snap to are the other guides (00-page.js).
     A guide opens its own example presentation (tools/showcase_deck.py
     GUIDES) and goes through one feature on it. A step is a sign, drawn
     as Home's introduction draws its signs, and an arrow to the control.
     The guide presses nothing. A step is over when what it asks for has
     happened (`done`), and a step whose `needs` have gone (a pop-up shut,
     the selection lost) hands back to the step before it. A step already
     done when its turn comes is passed over.

     A step: say, sub (a second line), at (a selector, or a function giving
     an element or a rect), side (where the sign goes: below, above, left,
     right), enter(m), needs(m), done(m). m is the step's own memory.
     opt marks a step that is usually done already (the tab is showing, the
     row is ticked): it is not counted in "2 of 5". */
  var GD_NS='http://www.w3.org/2000/svg',GD_GAP=54;
  var gdRun=null,gdWait=0,gdLayerEl=null;

  /* ---- what the steps read ---- */
  function gdObj(name){
    var s=pres&&pres.slides[cur],as=(s&&s.annots)||[];
    for(var i=0;i<as.length;i++)
      if(as[i]&&as[i].name===name) return {a:as[i],i:i};
    return null;
  }
  function gdObjEl(name){
    var o=gdObj(name);
    return o?$('#deck-stage .annot-layer .an-item[data-idx="'+o.i+'"]'):null;
  }
  function gdPicked(names){
    var sel=cmpSelIdxs();
    return names.every(function(n){
      var o=gdObj(n);return !!o&&sel.indexOf(o.i)>=0;});
  }
  function gdLinked(n1,n2){
    var a=gdObj(n1),b=gdObj(n2);
    function to(x,y){
      return !!y.lid&&(x.lnk||[]).some(function(l){return l.of===y.lid;});}
    return !!(a&&b&&(to(a.a,b.a)||to(b.a,a.a)));
  }
  function gdOnTab(t){return activeTab()===t;}
  /* a row of the Style system's side list, and the Reset under it */
  function gdStyleRow(label){
    return $$('#dg-list .dg-row').filter(function(r){
      var n=$('.dg-name',r);return n&&n.textContent===label;})[0]||null;
  }
  function gdStyleOn(label){
    var r=gdStyleRow(label);
    return !!(r&&r.classList.contains('on'));
  }
  function gdStyleFix(label){
    var r=gdStyleRow(label),n=r&&r.nextElementSibling;
    return (n&&n.classList.contains('dg-rownote'))?$('.dg-cnt-fix',n):null;
  }
  /* a row of the Link pop-up, by what it says */
  function gdLinkRow(label){
    return $$('#cmp-link-menu .cmp-chk').filter(function(b){
      var s=$('span:not(.lnk-ic)',b);
      return s&&s.textContent===label;})[0]||null;
  }
  function gdLinkRowOn(label){
    var r=gdLinkRow(label);
    return !!(r&&r.classList.contains('on'));
  }
  function gdCodeBox(){
    var s=pres&&pres.slides[cur],as=(s&&s.annots)||[];
    for(var i=0;i<as.length;i++)
      if(as[i]&&as[i].k==='code') return {a:as[i],i:i};
    return null;
  }
  function gdCodeEl(q){
    var c=gdCodeBox();
    var el=c?$('#deck-stage .annot-layer .an-item[data-idx="'+c.i+'"]'):null;
    return (el&&q)?$(q,el):el;
  }
  /* where on the empty slide to click: its middle, as a rect */
  function gdSlideSpot(){
    var sl=$('#deck-stage .slide'),r=sl&&sl.getBoundingClientRect();
    if(!r||r.width<40) return null;
    return {left:r.left+r.width*0.3,top:r.top+r.height*0.42,
      width:r.width*0.4,height:r.height*0.2};
  }
  /* the steps both Link guides share: pick two, Link, tick what to match.
     ticked says the rows are ticked as the pop-up first opens */
  function gdLinkSteps(a,b,noun,rows,ticked){
    var both=function(){return gdPicked([a,b]);};
    var pop=function(){return !!$('#cmp-link-menu');};
    var steps=[
      {say:'Click this '+noun,
       at:function(){return gdObjEl(a);},
       done:function(){return gdPicked([a])||gdLinked(a,b);}},
      {say:'Hold Shift and click this '+noun,
       at:function(){return gdObjEl(b);},
       needs:function(){return gdPicked([a])||gdLinked(a,b);},
       done:function(){return both()||gdLinked(a,b);}},
      {say:'Click Object',opt:1,at:'#rbn-tab-object',
       needs:function(){return both()||gdLinked(a,b);},
       done:function(){return gdOnTab('object')||gdLinked(a,b);}},
      {say:'Click Link',at:'#fmt-cmp-link',
       needs:function(){return (both()&&gdOnTab('object'))||gdLinked(a,b);},
       done:function(){return pop()||gdLinked(a,b);}}];
    rows.forEach(function(label){
      steps.push({say:'Tick '+label,opt:ticked,side:'left',
        at:function(){return gdLinkRow(label);},
        needs:function(){return pop()||gdLinked(a,b);},
        done:function(){return gdLinkRowOn(label)||gdLinked(a,b);}});
    });
    steps.push({say:'Click Link',side:'left',at:'#cmp-link-menu .cmp-go',
      needs:function(){return pop()||gdLinked(a,b);},
      done:function(){return gdLinked(a,b);}});
    return steps;
  }

  var GUIDES=[
    {id:'styles',name:'Style system',deck:'Style system guide',
     end:'Every heading matches now',
     steps:[
      {say:'Click Home',opt:1,at:'#rbn-tab-home',
       done:function(){return gdOnTab('home')||!!$('#deck-design');}},
      {say:'Click Style system',at:'#dsg-design-btn',
       needs:function(){return gdOnTab('home');},
       done:function(){return !!$('#deck-design');}},
      {say:'Click Heading 1',opt:1,side:'right',
       at:function(){return gdStyleRow('Heading 1');},
       needs:function(){return !!$('#deck-design');},
       done:function(){return gdStyleOn('Heading 1');}},
      {say:'One heading does not match',sub:'Click Reset',side:'right',
       at:function(){return gdStyleFix('Heading 1');},
       needs:function(){return gdStyleOn('Heading 1');},
       done:function(){return gdStyleOn('Heading 1')
         &&!gdStyleFix('Heading 1');}},
      {say:'Click + to make every heading bigger',
       at:'#dg-body .dg-grp[data-group="size"] .dg-b[title="Bigger"]',
       needs:function(){return gdStyleOn('Heading 1');},
       enter:function(m){m.size=styleDef('h1').size;},
       done:function(m){return styleDef('h1').size>m.size+0.01;}},
      {say:'Click Close',at:'#dg-close',side:'left',
       done:function(){return !$('#deck-design');}}]},
    {id:'code',name:'Runnable code',deck:'Runnable code guide',
     end:'The answer shows under the code',
     steps:[
      {say:'Click Objects',at:'#rbn-tab-images',
       done:function(){return gdOnTab('images')||!!gdCodeBox();}},
      {say:'Click Runnable code',at:'#et-runcode',
       needs:function(){return gdOnTab('images')||!!gdCodeBox();},
       done:function(){
         var b=$('#et-runcode');
         return !!gdCodeBox()
           ||!!(b&&b.getAttribute('aria-pressed')==='true');}},
      {say:'Click on the slide',side:'above',at:gdSlideSpot,
       needs:function(){
         var b=$('#et-runcode');
         return !!gdCodeBox()
           ||!!(b&&b.getAttribute('aria-pressed')==='true');},
       done:function(){return !!gdCodeBox();}},
      {say:'Type print(2 + 2)',side:'above',
       at:function(){return gdCodeEl();},
       needs:function(){return !!gdCodeBox();},
       done:function(m){
         var c=gdCodeBox(),t=c?String(c.a.text||''):'';
         var ta=gdCodeEl('textarea');
         if(ta) t=ta.value;
         if(t!==m.t){m.t=t;m.at=Date.now();return false;}
         return t.trim().length>2&&Date.now()-m.at>900;}},
      {say:'Click Run',side:'left',
       at:function(){return gdCodeEl('.an-code-run');},
       needs:function(){return !!gdCodeBox();},
       done:function(){
         var c=gdCodeBox();
         return (gdHit('.an-code-run')&&!gdRun.down)
           ||!!(c&&c.a.out&&typeof c.a.out==='object');}}]},
    {id:'link',name:'Link two pictures',deck:'Linked pictures guide',
     end:'These two pictures stay the same size',
     steps:gdLinkSteps('Big picture','Small picture','picture',
       ['Width','Height'],1).concat([
      {say:'Drag a corner of this picture',sub:'The other one follows',
       at:function(){return gdObjEl('Big picture');},
       needs:function(){return gdLinked('Big picture','Small picture');},
       enter:function(m){
         var o=gdObj('Big picture');m.w=o?o.a.w:0;},
       done:function(m){
         var o=gdObj('Big picture');
         return !!o&&Math.abs(o.a.w-m.w)>0.5&&!gdRun.down;}}])},
    {id:'linktext',name:'Link text styles',deck:'Linked text guide',
     end:'These two labels keep the same look',
     steps:gdLinkSteps('First label','Second label','label',
       ['Text style'],0).concat([
      {say:'Click this label and press Ctrl+B',sub:'Both go bold',
       at:function(){return gdObjEl('First label');},
       needs:function(){return gdLinked('First label','Second label');},
       enter:function(m){
         var o=gdObj('First label');m.b=o?!!o.a.b:false;},
       done:function(m){
         var o=gdObj('First label'),p=gdObj('Second label');
         return !!(o&&p&&!!o.a.b!==m.b&&!!p.a.b===!!o.a.b);}}])}];

  function gdFind(id){
    return GUIDES.filter(function(g){return g.id===id;})[0]||null;
  }

  /* ---- drawing ---- */
  function gdSvg(tag,attrs){
    var e=document.createElementNS(GD_NS,tag);
    Object.keys(attrs).forEach(function(k){e.setAttribute(k,attrs[k]);});
    return e;
  }
  function gdF(v){return Math.round(v*10)/10;}
  function gdSeeded(n){
    return function(){
      n=(n+0x6D2B79F5)|0;
      var t=Math.imul(n^(n>>>15),1|n);
      t=(t+Math.imul(t^(t>>>7),61|t))^t;
      return ((t^(t>>>14))>>>0)/4294967296;
    };
  }
  /* a box as chalk draws one: round twice, the sides a little bowed */
  function gdRoughBox(x,y,w,h,rnd){
    var d='',j=function(a){return (rnd()-0.5)*a;};
    for(var pass=0;pass<2;pass++){
      var o=pass?2.5:1,
        p=[[x+j(4),y+j(3)],[x+w+j(4),y+j(3)],[x+w+j(3),y+h+j(4)],
          [x+j(3),y+h+j(4)]];
      d+=(d?' ':'')+'M'+gdF(p[0][0]-o)+' '+gdF(p[0][1]+j(1.5));
      for(var i=1;i<=4;i++){
        var a=p[i-1],b=p[i%4];
        d+=' Q'+gdF((a[0]+b[0])/2+j(3))+' '+gdF((a[1]+b[1])/2+j(3))
          +' '+gdF(b[0]+(i===4?o*2:0))+' '+gdF(b[1]+(i===4?j(2):0));
      }
    }
    return d;
  }
  /* a curved arrow and its head */
  function gdArrow(sx,sy,ex,ey,bend){
    var dx=ex-sx,dy=ey-sy,n=Math.sqrt(dx*dx+dy*dy)||1,
      nx=-dy/n,ny=dx/n,
      c1x=sx+dx*0.4+nx*bend,c1y=sy+dy*0.4+ny*bend,
      c2x=ex-dx*0.3+nx*bend*0.6,c2y=ey-dy*0.3+ny*bend*0.6,
      a=Math.atan2(ey-c2y,ex-c2x),L=12,sp=0.5;
    return {body:'M'+gdF(sx)+' '+gdF(sy)+' C'+gdF(c1x)+' '+gdF(c1y)+' '
        +gdF(c2x)+' '+gdF(c2y)+' '+gdF(ex)+' '+gdF(ey),
      head:'M'+gdF(ex-L*Math.cos(a-sp))+' '+gdF(ey-L*Math.sin(a-sp))
        +' L'+gdF(ex)+' '+gdF(ey)+' L'+gdF(ex-L*Math.cos(a+sp))+' '
        +gdF(ey-L*Math.sin(a+sp))};
  }
  function gdLayer(){
    var l=gdLayerEl;
    if(l&&l.isConnected) return l;
    l=gdLayerEl=document.createElement('div');
    l.id='gd-layer';l.className='gd-layer';
    var defs=gdSvg('svg',{class:'gd-defs',width:'0',height:'0'});
    var fl=gdSvg('filter',{id:'gd-pencil',filterUnits:'userSpaceOnUse',
      x:'-200',y:'-200',width:'6000',height:'6000'});
    fl.appendChild(gdSvg('feTurbulence',{type:'fractalNoise',
      baseFrequency:'0.9',numOctaves:'2',seed:'7',result:'n'}));
    fl.appendChild(gdSvg('feDisplacementMap',{in:'SourceGraphic',in2:'n',
      scale:'1.8',xChannelSelector:'R',yChannelSelector:'G'}));
    defs.appendChild(fl);l.appendChild(defs);
    document.body.appendChild(l);
    return l;
  }
  function gdRectOf(step){
    var t=step.at,el=typeof t==='function'?t():(t?$(t):null);
    if(!el) return null;
    var r=el.getBoundingClientRect?el.getBoundingClientRect():el;
    if(!r||r.width<2||r.height<2) return null;
    if(r.right<0||r.bottom<0||r.left>window.innerWidth
       ||r.top>window.innerHeight) return null;
    return {left:r.left,top:r.top,width:r.width,height:r.height,
      right:r.left+r.width,bottom:r.top+r.height};
  }
  /* where the sign goes: the side asked for, else the first with room */
  function gdPlace(r,w,h,side){
    var W=window.innerWidth,H=window.innerHeight,M=10,
      cx=r.left+r.width/2,cy=r.top+r.height/2;
    function cl(v,lo,hi){return Math.max(lo,Math.min(hi,v));}
    var at={
      below:{x:cl(cx-w/2,M,W-w-M),y:r.bottom+GD_GAP},
      above:{x:cl(cx-w/2,M,W-w-M),y:r.top-GD_GAP-h},
      right:{x:r.right+GD_GAP,y:cl(cy-h/2,M,H-h-M)},
      left:{x:r.left-GD_GAP-w,y:cl(cy-h/2,M,H-h-M)}};
    var order=[side||'below','below','above','right','left'];
    for(var i=0;i<order.length;i++){
      var p=at[order[i]];
      if(p.x>=M&&p.y>=M&&p.x+w<=W-M&&p.y+h<=H-M)
        return {x:p.x,y:p.y,side:order[i]};
    }
    /* no side has room (the target fills the window): inside its top */
    return {x:cl(cx-w/2,M,W-w-M),y:cl(r.top+16,M,H-h-M),side:''};
  }
  function gdInk(p,dur,delay){
    var L=Math.ceil(p.getTotalLength())+2;
    p.style.strokeDasharray=L+' '+(L+8);
    if(!p.animate){p.style.strokeDashoffset='0px';return;}
    p.animate([{strokeDashoffset:(L+4)+'px'},{strokeDashoffset:'0px'}],
      {duration:dur,delay:delay,easing:'cubic-bezier(.65,0,.35,1)',
       fill:'both'});
  }
  /* the sign for this step, where the target is now. fresh draws it in;
     otherwise it is only moved */
  function gdDraw(fresh){
    var run=gdRun,step=run.guide.steps[run.i],layer=gdLayer();
    var r=gdRectOf(step);
    var key=r?[gdF(r.left),gdF(r.top),gdF(r.width),gdF(r.height),
      window.innerWidth,window.innerHeight].join():'none';
    if(!fresh&&key===run.key) return;
    /* a target not on screen yet: nothing is drawn until it is */
    if(!r&&fresh){run.key='';gdClear();return;}
    if(!r) return;
    var first=fresh||!run.sign;
    run.key=key;
    gdClear();
    var sign=document.createElement('div');sign.className='gd-sign';
    var note=document.createElement('div');note.className='gd-note';
    note.setAttribute('role','status');   /* read out as it comes */
    var t=document.createElement('span');t.className='gd-t';
    t.textContent=step.say;note.appendChild(t);
    if(step.sub){
      var s=document.createElement('span');s.className='gd-s';
      s.textContent=step.sub;note.appendChild(s);
    }
    var foot=document.createElement('span');foot.className='gd-foot';
    var n=document.createElement('span');n.className='gd-n';
    n.textContent=run.guide.name+', '+gdCount(run.guide,run.i);
    var stop=document.createElement('button');
    stop.type='button';stop.className='gd-stop';stop.id='gd-stop';
    stop.textContent='Stop guide';
    stop.addEventListener('click',function(e){e.stopPropagation();gdStop();});
    foot.appendChild(n);foot.appendChild(stop);note.appendChild(foot);
    sign.appendChild(note);layer.appendChild(sign);
    var w=note.offsetWidth,h=note.offsetHeight;
    var p=gdPlace(r,w,h,step.side);
    note.style.left=gdF(p.x)+'px';note.style.top=gdF(p.y)+'px';
    var svg=gdSvg('svg',{class:'gd-ink'});
    var rnd=gdSeeded(1325+run.i);
    var box=gdSvg('path',{class:'gd-box',d:gdRoughBox(p.x,p.y,w,h,rnd)});
    svg.appendChild(box);
    var paths=[];
    if(p.side){
      var sx,sy,ex,ey,cx=r.left+r.width/2,cy=r.top+r.height/2;
      if(p.side==='below'||p.side==='above'){
        sx=Math.max(p.x+18,Math.min(p.x+w-18,cx));
        ex=Math.max(r.left+6,Math.min(r.right-6,sx));
        sy=p.side==='below'?p.y-7:p.y+h+7;
        ey=p.side==='below'?r.bottom+7:r.top-7;
      } else {
        sy=Math.max(p.y+14,Math.min(p.y+h-14,cy));
        ey=Math.max(r.top+6,Math.min(r.bottom-6,sy));
        sx=p.side==='right'?p.x-7:p.x+w+7;
        ex=p.side==='right'?r.right+7:r.left-7;
      }
      var bend=(run.i%2?-1:1)*9;
      var a=gdArrow(sx,sy,ex,ey,bend),g=gdArrow(sx+1.5,sy+1,ex+0.5,ey,bend+4);
      var ghost=gdSvg('path',{class:'gd-arrow gd-ghost',d:g.body}),
        body=gdSvg('path',{class:'gd-arrow',d:a.body}),
        head=gdSvg('path',{class:'gd-arrow',d:a.head});
      svg.appendChild(ghost);svg.appendChild(body);svg.appendChild(head);
      paths=[ghost,body,head];
    }
    sign.insertBefore(svg,note);
    /* a ring round the thing to click */
    var ring=document.createElement('div');ring.className='gd-ring';
    ring.style.left=gdF(r.left-4)+'px';ring.style.top=gdF(r.top-4)+'px';
    ring.style.width=gdF(r.width+8)+'px';
    ring.style.height=gdF(r.height+8)+'px';
    layer.appendChild(ring);
    run.sign=sign;run.ring=ring;
    if(!first) return;
    /* drawn in: the box, the words written from the left, then the arrow */
    gdInk(box,360,0);
    if(note.animate) note.animate(
      [{clipPath:'inset(-14px 100% -14px -14px)'},
       {clipPath:'inset(-14px -14px -14px -14px)'}],
      {duration:Math.max(300,Math.min(560,w*1.6)),delay:120,
       easing:'cubic-bezier(.4,0,.6,1)',fill:'both'});
    if(paths.length){
      gdInk(paths[0],380,380);gdInk(paths[1],380,380);
      gdInk(paths[2],160,720);
    }
    if(ring.animate) ring.animate([{opacity:0},{opacity:1}],
      {duration:240,delay:760,fill:'both'});
  }
  /* "2 of 5": the steps that are always shown, this one or the next */
  function gdCount(g,i){
    var all=0,at=0;
    g.steps.forEach(function(st,j){
      if(st.opt) return;
      all++;
      if(j<=i) at++;
    });
    if(g.steps[i].opt) at++;
    return Math.min(at,all)+' of '+all;
  }
  function gdClear(){
    if(!gdRun) return;
    if(gdRun.sign) gdRun.sign.remove();
    if(gdRun.ring) gdRun.ring.remove();
    gdRun.sign=gdRun.ring=null;
  }

  /* ---- running ---- */
  function gdHere(g){
    return !deckEl.hidden&&mode==='edit'&&!!pres&&pres.name===g.deck;
  }
  /* the pointer, while a guide runs: a step about a drag waits for the
     button to come up, and one about a control that is redrawn as it is
     pressed reads the press here. What was pressed is kept with what it
     was in at that moment: Run's icon has no parent a tick later. */
  function gdPress(e){
    if(!gdRun) return;
    gdRun.down=e.type==='pointerdown';
    if(!gdRun.down) return;
    gdRun.hit=[];
    for(var n=e.target;n&&n.nodeType===1;n=n.parentNode) gdRun.hit.push(n);
  }
  function gdHit(sel){
    return !!gdRun&&(gdRun.hit||[]).some(function(n){
      return n.matches(sel);});
  }
  function gdEnter(i){
    var run=gdRun,step=run.guide.steps[i];
    run.i=i;run.m={};run.key='';run.hit=null;
    if(step.enter) step.enter(run.m);
    gdDraw(true);
  }
  function gdTick(){
    var run=gdRun;
    if(!run) return;
    if(run.ended) return;
    /* left the example, or the editor: the guide is over */
    if(!gdHere(run.guide)){gdStop();return;}
    /* Help or a tour is over the editor: the sign waits under it */
    var hd=$('#helpdlg'),tr=$('#tour');
    if((hd&&!hd.hidden)||(tr&&!tr.hidden)){gdClear();run.key='';return;}
    var steps=run.guide.steps,step=steps[run.i];
    if(step.done(run.m)){
      if(run.i+1>=steps.length){gdEnd();return;}
      gdEnter(run.i+1);
      return;
    }
    if(step.needs&&!step.needs(run.m)&&run.i>0){gdEnter(run.i-1);return;}
    gdDraw(!run.sign);
  }
  /* the last sign: what was done, the next guide, Done */
  function gdEnd(){
    var run=gdRun;
    gdClear();
    run.ended=true;
    var at=GUIDES.indexOf(run.guide),next=GUIDES[at+1]||null;
    var layer=gdLayer();
    var sign=document.createElement('div');sign.className='gd-sign gd-end';
    var note=document.createElement('div');note.className='gd-note';
    var t=document.createElement('span');t.className='gd-t';
    t.textContent=run.guide.end;note.appendChild(t);
    var foot=document.createElement('span');foot.className='gd-foot';
    if(next){
      var nb=document.createElement('button');
      nb.type='button';nb.className='gd-next';nb.id='gd-next';
      nb.textContent='Next guide: '+next.name;
      nb.addEventListener('click',function(e){
        e.stopPropagation();gdStart(next.id);});
      foot.appendChild(nb);
    }
    var done=document.createElement('button');
    done.type='button';done.className='gd-stop';done.id='gd-done';
    done.textContent='Done';
    done.addEventListener('click',function(e){e.stopPropagation();gdStop();});
    foot.appendChild(done);note.appendChild(foot);
    sign.appendChild(note);layer.appendChild(sign);
    var sl=$('#deck-stage .slide')||$('#deck-stage'),
      st=sl.getBoundingClientRect(),
      w=note.offsetWidth,h=note.offsetHeight,
      x=Math.max(10,st.left+st.width/2-w/2),
      y=Math.max(10,Math.min(window.innerHeight-h-10,st.bottom-h-28));
    note.style.left=gdF(x)+'px';note.style.top=gdF(y)+'px';
    var svg=gdSvg('svg',{class:'gd-ink'});
    var box=gdSvg('path',{class:'gd-box',
      d:gdRoughBox(x,y,w,h,gdSeeded(1325))});
    svg.appendChild(box);sign.insertBefore(svg,note);
    gdInk(box,360,0);
    run.sign=sign;
  }
  function gdStop(){
    clearTimeout(gdWait);gdWait=0;
    if(!gdRun) return;
    clearInterval(gdRun.timer);
    window.removeEventListener('resize',gdResize);
    window.removeEventListener('pointerdown',gdPress,true);
    window.removeEventListener('pointerup',gdPress,true);
    gdClear();
    gdRun=null;
    if(gdLayerEl) gdLayerEl.remove();
    gdLayerEl=null;
  }
  function gdResize(){if(gdRun&&!gdRun.ended) gdDraw(false);}
  function gdBegin(g){
    gdStop();
    gdRun={guide:g,i:0,m:{},key:'',sign:null,ring:null,ended:false,timer:0,
      down:false,hit:null};
    gdRun.timer=setInterval(gdTick,140);
    window.addEventListener('resize',gdResize);
    window.addEventListener('pointerdown',gdPress,true);
    window.addEventListener('pointerup',gdPress,true);
    gdEnter(0);
  }
  /* Start a guide: its example as it ships, whatever an earlier go at the
     guide changed, then the first sign once the example is on screen. On
     junoview.com the example rides in the example notebook, which the
     address opens first (app.js exampleCarries). */
  function gdStart(id){
    var g=gdFind(id);
    if(!g) return false;
    gdStop();
    /* nothing left open from the last go */
    dgClose();overlayCloseAll();
    cancelDraftWrite();
    draftDel(g.deck);delete editedDecks[g.deck];
    if(pres&&pres.name===g.deck&&savedByName(g.deck)){
      loadPresentation(g.deck);
      cur=0;openDeck('edit');
    } else {
      location.hash='#/pres/'+encodeURIComponent(g.deck);
    }
    var tries=0;
    (function wait(){
      if(gdHere(g)){gdWait=0;gdBegin(g);return;}
      if(++tries>200){gdWait=0;return;}   /* 40 s: it never came */
      gdWait=setTimeout(wait,200);
    })();
    return true;
  }
  function gdBoot(){
    window.SemApp.guideStart=gdStart;
    window.SemApp.guideStop=gdStop;
    window.SemApp.guides=function(){
      return GUIDES.map(function(g){
        return {id:g.id,name:g.name,deck:g.deck,steps:g.steps.length};});
    };
    /* where a guide is, for the browser suite */
    window.SemApp.guideState=function(){
      if(!gdRun) return null;
      var s=gdRun.guide.steps[gdRun.i];
      return {id:gdRun.guide.id,step:gdRun.i,say:gdRun.ended?gdRun.guide.end
        :s.say,ended:gdRun.ended,drawn:!!gdRun.sign};
    };
  }
