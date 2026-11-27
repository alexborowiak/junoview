/* 45c-transitions.js: a transition's direction, and how each is drawn.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- A transition's direction, and how each is drawn ----
     A transition is still one string: 'push' is a push, and 'push:t' is a
     push whose new slide comes from the top. Every place that keeps,
     copies, gives or compares a transition (a slide's, a section's, an
     animation rule's, a part's, the way into the next presentation)
     carries its direction with no key of its own. The bare word means the
     kind's own default direction. */
  function transBase(k){return String(k==null?'':k).split(':')[0];}
  /* the directions a kind has, its own first: [id, words, what happens].
     The tables are inside the functions: normPres, which runs as the
     file is read, asks transCross. */
  function transDirs(base){
    var side={l:'From the left',r:'From the right',t:'From the top',
      b:'From the bottom',lt:'From the top left',rt:'From the top right',
      lb:'From the bottom left',rb:'From the bottom right'};
    var split={vo:['Opening to the sides','The new slide opens from the '
        +'middle, to the left and the right'],
      vi:['Closing from the sides','The new slide closes over the old slide '
        +'from the left and the right'],
      ho:['Opening up and down','The new slide opens from the middle, up '
        +'and down'],
      hi:['Closing from top and bottom','The new slide closes over the old '
        +'slide from the top and the bottom']};
    var has={push:'r l t b',wipe:'l r t b lt rt lb rb',
      cover:'r l t b lt rt lb rb',uncover:'r l t b lt rt lb rb',
      split:'vo vi ho hi'}[base];
    return has?has.split(' ').map(function(d){
      return split[d]?[d,split[d][0],split[d][1]]:[d,side[d],''];}):[];
  }
  /* the direction a transition has: its own, or the kind's */
  function transDirOf(k){
    var ds=transDirs(transBase(k)),want=String(k||'').split(':')[1]||'';
    if(!ds.length) return '';
    return ds.some(function(d){return d[0]===want;})?want:ds[0][0];
  }
  /* a kind and a direction, as they are kept: the kind's own direction
     is the bare word */
  function transWith(base,dir){
    var ds=transDirs(base);
    return ds.slice(1).some(function(d){return d[0]===dir;})
      ?base+':'+dir:base;
  }
  /* the same kind pressed again keeps the direction it has */
  function transPick(now,base){
    return transBase(now)===base?String(now||''):base;
  }
  function transDirWords(k){
    var at=transDirOf(k),w='';
    transDirs(transBase(k)).forEach(function(d){if(d[0]===at) w=d[1];});
    return w;
  }
  /* what moving from one presentation to the next may be: every kind but
     a cut and Move (two presentations have no objects in common) */
  function transCross(k){
    var b=transBase(typeof k==='string'?k:'');
    return ['fade','black','push','wipe','cover','uncover','split',
      'zoom'].indexOf(b)>=0?transWith(b,transDirOf(k)):'';
  }
  /* an arrow the way the new slide goes; a split's two halves apart or
     together. One drawing of each, turned. */
  function transDirIcon(d){
    var turn={t:0,rt:45,r:90,rb:135,b:180,lb:225,l:270,lt:315,
      ho:90,hi:90}[d]||0;
    return '<span class="tdir" style="transform:rotate('+turn+'deg)">'
      +(/o$/.test(d)?bic('splitout'):/i$/.test(d)?bic('splitin'):bic('down'))
      +'</span>';
  }
  /* ---- the drawing ------------------------------------------------------
     For the show, and as text (String) for the player of an exported
     page, so it uses nothing from this closure -- and no "<" followed by
     "/". `was` is the picture of the old slide, filling a box of its own
     that stands over `now`, the new slide, already in its place; both
     are moved, clipped or faded for `ms` and then let go of, so the page
     is what it would have been. What the old slide's clip takes away is
     exactly what the new slide has come to fill, so nothing shows
     through either. Returns what ends it now. */
  function transDraw(was,now,kind,ms,done){
    var p=String(kind||'').split(':'),k=p[0],over=false,on=[],t=0;
    var d=p[1]||{push:'r',wipe:'l',cover:'r',uncover:'r',split:'vo'}[k]||'';
    var box=was.parentNode,W=box.offsetWidth,H=box.offsetHeight;
    /* a slide that fills the box is seen only inside it: one coming in
       does not cross the bars beside it on its way */
    var fit=2>Math.abs(now.offsetWidth-W)&&2>Math.abs(now.offsetHeight-H);
    var dx=/l/.test(d)?-1:/r/.test(d)?1:0,dy=/t/.test(d)?-1:/b/.test(d)?1:0;
    var E='cubic-bezier(.4,0,.2,1)';
    function run(el,frames,ease){
      on.push(el.animate(frames,{duration:ms,easing:ease||E,fill:'both'}));
    }
    function pc(v){return (v*100)+'%';}
    /* points given for a corner at the top left, turned to its own */
    function poly(pts,rule){
      return 'polygon('+(rule||'')+pts.map(function(q){
        return pc(1>dx?q[0]:1-q[0])+' '+pc(1>dy?q[1]:1-q[1]);}).join(',')+')';
    }
    function at(x,y){return 'translate('+x*W+'px,'+y*H+'px)';}
    function clip(a,b){run(was,[{clipPath:a},{clipPath:b}]);}
    function side(x,y){
      return 'inset('+(y===-1?'100%':'0')+' '+(x===1?'100%':'0')+' '
        +(y===1?'100%':'0')+' '+(x===-1?'100%':'0')+')';
    }
    function gone(){clip('inset(0 0 0 0)',side(dx,dy));}
    function come(){
      var a={transform:at(dx,dy)},b={transform:'none'};
      if(fit){a.clipPath=side(dx,dy);b.clipPath='inset(0 0 0 0)';}
      run(now,[a,b]);
    }
    if(k==='fade') run(was,[{opacity:1},{opacity:0}],'ease');
    else if(k==='black'){
      box.style.background='#000';
      run(was,[{opacity:1},{opacity:0,offset:0.5},{opacity:0}],'linear');
      run(box,[{opacity:1},{opacity:1,offset:0.5},{opacity:0}],'linear');
    } else if(k==='zoom'){
      run(was,[{opacity:1},{opacity:0}],'ease');
      run(was,[{transform:'none'},{transform:'scale(1.25)'}]);
    } else if(k==='push'){
      run(was,[{transform:'none'},{transform:at(-dx,-dy)}]);
      come();
    } else if(k==='uncover'){
      run(was,[{transform:'none'},{transform:at(-dx,-dy)}]);
    } else if(k==='wipe'){
      /* a corner's: what is left is below a line that crosses the slide */
      if(dx&&dy) clip(poly([[1,-1],[3,3],[-1,1]]),poly([[3,-1],[3,3],[-1,3]]));
      else gone();
    } else if(k==='cover'){
      come();
      if(dx&&dy) clip(poly([[0,0],[1,0],[1,1],[0,1],[0,0],[0,0]]),
        poly([[1,0],[1,0],[1,1],[0,1],[0,1],[1,1]]));
      else gone();
    } else if(k==='split'){
      var v=/v/.test(d);
      dx=dy=0;
      if(/i/.test(d)) clip('inset(0 0 0 0)',v?'inset(0 50%)':'inset(50% 0)');
      else{
        var hole=function(a,b){
          var o=[[0,0],[1,0],[1,1],[0,1],[0,0]],i=[[a,0],[a,1],[b,1],[b,0],
            [a,0]];
          if(!v) i=i.map(function(q){return [q[1],q[0]];});
          return poly(o.concat(i),'evenodd,');
        };
        clip(hole(0.5,0.5),hole(0,1));
      }
    }
    function end(){
      if(over) return;
      over=true;clearTimeout(t);
      on.forEach(function(a){try{a.cancel();}catch(e){}});
      if(done) done();
    }
    t=setTimeout(end,ms+60);
    return end;
  }
  /* ---- In the show ----
     A slide transition with both slides in it. The outgoing slide goes
     into a ghost over the stage, clipped to it, at exactly the place it
     was drawn; the new slide is underneath, already right. Media and live
     pages in the ghost are taken out first, so a clip cannot start again.
     The ghost's sheet wears the stage's class, so the slide's own rules
     still reach it, and it carries the room's text sizes and the
     background and light the old slide had. It is the slide's own box; a
     slide of another shape is covered whole, so then it is the whole
     screen, with the colour round the slide. */
  var transEnd=null;
  function transStop(){
    var f=transEnd;transEnd=null;
    if(f) f();
  }
  function transBackdrop(el){
    for(;el&&el.nodeType===1;el=el.parentNode){
      var c=getComputedStyle(el).backgroundColor;
      if(c&&c!=='transparent'&&!/,\s*0\)$/.test(c)) return c;
    }
    return '#000';
  }
  function playSlideTrans(kind,old,dur){
    var nEl=stage?stage.querySelector('.slide'):null;
    var wrap=stage?stage.parentNode:null;
    if(!old||!old.el||!nEl||!wrap) return false;
    var sr=stage.getBoundingClientRect(),wr=wrap.getBoundingClientRect();
    if(!sr.width||!sr.height) return false;
    nEl.style.animation='none';   /* the render's own little slide-in */
    var nr=nEl.getBoundingClientRect();
    if(['left','top','width','height'].every(function(k){
      return Math.abs(nr[k]-old.r[k])<1;})) sr=old.r;
    transStop();
    $$('video,audio,iframe',old.el).forEach(function(m){m.remove();});
    var ghost=document.createElement('div');
    ghost.className='trans-ghost';
    ghost.style.cssText='position:absolute;overflow:hidden;'
      +'pointer-events:none;z-index:6;left:'+(sr.left-wr.left)+'px;top:'
      +(sr.top-wr.top)+'px;width:'+sr.width+'px;height:'+sr.height+'px;';
    var sheet=document.createElement('div');
    sheet.className='deck-stage';
    for(var v=0;v<stage.style.length;v++)
      if(stage.style[v].indexOf('--')===0)
        sheet.style.setProperty(stage.style[v],
          stage.style.getPropertyValue(stage.style[v]));
    if(old.bg) sheet.style.setProperty('--page-bg',old.bg);
    sheet.style.cssText+='position:absolute;inset:0;display:block;'
      +'padding:0;overflow:hidden;background:'+transBackdrop(wrap)+';';
    var o=old.el;
    o.className=old.cls;
    o.style.position='absolute';o.style.margin='0';o.style.animation='none';
    o.style.left=(old.r.left-sr.left)+'px';o.style.top=(old.r.top-sr.top)+'px';
    o.style.width=old.r.width+'px';o.style.height=old.r.height+'px';
    o.style.flex='none';
    sheet.appendChild(o);
    ghost.appendChild(sheet);
    wrap.appendChild(ghost);
    transEnd=transDraw(sheet,nEl,kind,dur,function(){ghost.remove();});
    return true;
  }
  /* ---- Seen in the editor ----
     Picking a kind, direction or length plays the transition once over
     the slide, and Preview plays it again: the slide before this one as
     its last click leaves it, into this one as it arrives, each drawn by
     the show's own renderer at its on-screen size and moved by the show's
     own transDraw (Move: what is on both slides, from where it was). A
     press that plays motion plays it, whatever the machine asks of a
     show. A press on it, Escape or another slide ends it. The first slide
     has nothing before it, and comes out of black. */
  var transPv=null;
  function transPreviewStop(){
    var p=transPv; if(!p) return;
    transPv=null;
    clearTimeout(p.t);
    document.removeEventListener('keydown',p.key,true);
    if(p.end) p.end();
    p.ov.remove();
  }
  /* what a slide is drawn on, filling the box over the stage: the stage's
     class, so the slide's own rules reach it, and the room's text sizes */
  function transSheet(host,bg){
    var sh=document.createElement('div');
    sh.className='deck-stage';
    for(var v=0;v<stage.style.length;v++)
      if(stage.style[v].indexOf('--')===0)
        sh.style.setProperty(stage.style[v],
          stage.style.getPropertyValue(stage.style[v]));
    sh.style.cssText+='position:absolute;inset:0;display:block;padding:0;'
      +'overflow:hidden;transform:none;isolation:isolate;background:'+bg+';';
    host.appendChild(sh);
    return sh;
  }
  /* slide i as a show has it after rv clicks, in a sheet, at its own size */
  function transPic(sheet,i,rv){
    var s=pres.slides[i],m=pageOf(s).mm,W=sheet.clientWidth,
      H=sheet.clientHeight,k=Math.min(W/m[0],H/m[1]);
    var el=document.createElement('div');
    el.className='slide story-slide '
      +(s.layout==='title'?'slide-titlefree':'slide-blank');
    if(s.layout==='title')
      el.innerHTML='<p class="ttl-eyebrow">'+esc(pres.name||'')+'</p>';
    el.style.cssText='position:absolute;margin:0;animation:none;width:'
      +m[0]*k+'px;height:'+m[1]*k+'px;left:'+(W-m[0]*k)/2+'px;top:'
      +(H-m[1]*k)/2+'px;';
    el.style.setProperty('background',pageBgOf(s),'important');
    sheet.appendChild(el);
    var was={mode:mode,rv:revealCount,cur:cur,sel:selAnnot,set:selSet,
      seen:flipSeen,turn:flipTurn,story:storyPaint};
    mode='view';revealCount=rv;cur=i;selAnnot=null;selSet=[];
    flipSeen={};flipTurn={};storyPaint=true;
    try{attachAnnots(el,s);paintFurniture(el,i);}
    finally{
      mode=was.mode;revealCount=was.rv;cur=was.cur;selAnnot=was.sel;
      selSet=was.set;flipSeen=was.seen;flipTurn=was.turn;
      storyPaint=was.story;
    }
    /* a picture: nothing on it arrives, plays or is loaded again */
    $$('.an-item,.an-arrow-line,.an-flipstage,.an-part',el).forEach(function(e){
      e.setAttribute('class',(e.getAttribute('class')||'')
        .replace(/\ban-anim-[a-z]+\b/g,'').replace(/\bfturn(-[a-z]+)?\b/g,'')
        .replace(/\ban-typing\b/g,''));
    });
    $$('video,audio,iframe',el).forEach(function(e){e.remove();});
    return el;
  }
  function transMoves(a,b,sa,sb,ms){
    var at={},ka=flipKeys(sa),kb=flipKeys(sb),on=[];
    function item(el,i){
      return el.querySelector('.an-item[data-idx="'+i+'"]');}
    Object.keys(ka).forEach(function(i){
      var e=item(a,i);if(e) at[ka[i]]=e.getBoundingClientRect();});
    var inner={};
    Object.keys(ka).forEach(function(i){
      var e=item(a,i);if(e) inner[ka[i]]=flipInnerState(e);});
    Object.keys(kb).forEach(function(i){
      var e=item(b,i),w=at[kb[i]];
      if(!e||!w||!w.width||!w.height) return;
      var n=e.getBoundingClientRect();
      if(!n.width||!n.height) return;
      /* and what changes inside the box, as the show's Move has it
         (45-images.js playFlip): a text size grows where it stands, a
         crop goes from the one to the other */
      var ie=flipInnerEl(e),wi=inner[kb[i]],ni=ie?flipInnerState(e):null;
      if(ie&&wi&&ni){
        var k0={},k1={};
        if(wi.zoom>0&&ni.zoom>0&&Math.abs(wi.zoom/ni.zoom-1)>=0.01){
          k0.zoom=wi.zoom;k1.zoom=ni.zoom;}
        var wc=flipClip(wi.clip,ni.clip),nc=flipClip(ni.clip,wi.clip);
        if(wc&&nc&&wc!==nc&&/^inset\(/.test(wc)&&/^inset\(/.test(nc)){
          k0.clipPath=wc;k1.clipPath=nc;}
        if(Object.keys(k0).length)
          on.push(ie.animate([k0,k1],
            {duration:ms,easing:'cubic-bezier(.4,0,.2,1)'}));
      }
      var base=e.style.transform||'';
      on.push(e.animate([{transformOrigin:'0 0',transform:'translate('
          +(w.left-n.left)+'px,'+(w.top-n.top)+'px) scale('
          +w.width/n.width+','+w.height/n.height+') '+base},
        {transformOrigin:'0 0',transform:base||'none'}],
        {duration:ms,easing:'cubic-bezier(.4,0,.2,1)'}));
    });
    return on;
  }
  function transPreview(){
    transPreviewStop();
    if(mode!=='edit'||!pres||!pres.slides[cur]) return;
    var kind=transFor(cur),two=transCross(kind),ms=transDurMs(cur);
    var sl=stage.querySelector(':scope>.slide');
    var wrap=$('#deck-stagewrap')||stage.parentNode;
    if(!sl||!wrap||(!two&&transBase(kind)!=='move')) return;
    var r=sl.getBoundingClientRect(),w=wrap.getBoundingClientRect();
    if(!r.width||!r.height) return;
    var ov=document.createElement('div');
    ov.className='story-play trans-pv';ov.id='trans-pv';
    ov.style.left=(r.left-w.left+wrap.scrollLeft)+'px';
    ov.style.top=(r.top-w.top+wrap.scrollTop)+'px';
    ov.style.width=r.width+'px';ov.style.height=r.height+'px';
    ov.title='Playing this slide\u2019s transition. A press or Esc stops it';
    wrap.appendChild(ov);
    var run={ov:ov,t:0,end:null,key:function(e){
      if(e.key!=='Escape') return;
      e.preventDefault();e.stopPropagation();transPreviewStop();
    }};
    transPv=run;
    document.addEventListener('keydown',run.key,true);
    ov.addEventListener('pointerdown',function(e){
      e.preventDefault();e.stopPropagation();transPreviewStop();});
    var from=nextShown(cur,-1),bg=transBackdrop(wrap);
    var now=transSheet(ov,bg),b=transPic(now,cur,0);
    var box=document.createElement('div');
    box.style.cssText='position:absolute;inset:0;overflow:hidden;';
    ov.appendChild(box);
    var was=transSheet(box,from>=0?bg:'#000');
    var a=from>=0?transPic(was,from,buildsForSlide(from)):null;
    if(two) run.end=transDraw(was,now,two,ms,function(){box.remove();});
    else {
      var on=a?transMoves(a,b,pres.slides[from],pres.slides[cur],ms):[];
      box.remove();
      run.end=function(){on.forEach(function(x){
        try{x.cancel();}catch(e){}});};
    }
    run.t=setTimeout(transPreviewStop,ms+350);
  }
  function transPreviewBoot(){
    var b=$('#trans-preview');
    if(b) b.addEventListener('click',function(e){
      e.stopPropagation();transPreview();});
  }
  /* ---- the doors -------------------------------------------------------- */
  /* the menu of a kind's directions, under a button (the ribbon's) or at
     the pointer (a thumbnail's right-click menu, where the row pressed
     has just gone) */
  function transDirMenu(btn,ev,kind,pick){
    var old=$('#trans-dir-menu'); if(old) old.remove();
    var m=document.createElement('div');
    m.className='sh-menu film-menu';m.id='trans-dir-menu';
    var base=transBase(kind),now=transDirOf(kind);
    menuHead(m,'direction');
    transDirs(base).forEach(function(d){
      var b=document.createElement('button');
      b.type='button';b.className='dbtn vw-opt'+(d[0]===now?' on':'');
      b.dataset.dir=d[0];
      b.innerHTML=transDirIcon(d[0])+' '+esc(d[1]);
      if(d[2]) b.title=d[2];
      b.addEventListener('click',function(e){
        e.stopPropagation();
        if(btn) overlayDrop(m); else m.remove();
        pick(transWith(base,d[0]));
      });
      m.appendChild(b);
    });
    if(btn) overlayMount(btn,m); else floatAt(m,ev);
  }
  /* a right-click menu's row for it: `row` is the menu's own */
  function transDirRow(row,ev,kind,pick){
    if(!transDirs(transBase(kind)).length) return;
    row('Direction: '+transDirWords(kind).toLowerCase(),function(){
      transDirMenu(null,ev,kind,pick);},
      'Where the new slide comes from',null).classList.add('trans-dirrow');
  }
  /* a dialog's second list, beside its list of kinds: filled and shown
     for the kind chosen there, and what the two say together */
  function transDirFill(sel,kind){
    if(!sel) return;
    var ds=transDirs(transBase(kind));
    sel.innerHTML='';
    ds.forEach(function(d){
      var o=document.createElement('option');
      o.value=d[0];o.textContent=d[1];
      sel.appendChild(o);
    });
    sel.hidden=!ds.length;
    if(ds.length) sel.value=transDirOf(kind);
  }
  function transDirBoot(){
    var b=$('#trans-dir'); if(!b) return;
    b.addEventListener('click',function(e){
      e.stopPropagation();
      if($('#trans-dir-menu')){overlayDrop($('#trans-dir-menu'));return;}
      transDirMenu(b,null,transFor(cur),function(k){
        setTrans(cur,k);});
    });
  }
  /* the Direction control: the slide's, for the kinds that have one */
  function transDirSync(now){
    var w=$('#trans-dirwrap'),b=$('#trans-dir'); if(!w||!b) return;
    var has=transDirs(transBase(now)).length>0;
    if(w.hidden===has) w.hidden=!has;
    if(!has) return;
    /* always the one width: the words are the title's, and the icon */
    var say='Direction: '+transDirWords(now).toLowerCase();
    if(b.title===say) return;
    b.title=say;
    b.querySelector('.tdir').outerHTML=transDirIcon(transDirOf(now));
  }
