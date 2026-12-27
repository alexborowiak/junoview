  /* ---- Choosing an effect ----
     Part of the deck editor's single IIFE (see 00-page.js); it does not
     parse on its own.

     The ribbon has the effects as tiles, with the chosen one's direction and
     duration beside them; the Animation panel has the common ones as chips.
     Both open the pop-up here, which has all of them, for coming in and for
     leaving. Whatever is picked plays on the slide at once. */
  /* the selected objects, as [{i, a}] */
  function fxpSel(){
    var s=pres.slides[cur],out=[];
    selIdxs().forEach(function(i){
      var a=(s&&s.annots||[])[i]; if(a) out.push({i:i,a:a});});
    return out;
  }
  /* an object's effect: 'none' for one that is there from the start, or that
     stays */
  function fxpHas(a,out){
    if(out) return animOut(a)==null?'none':fxNow(a,true).t;
    return a.anim?a.anim.type||'fade':'none';
  }
  /* the one they all have, '' when they differ or there are none */
  function fxpNow(out){
    var t=null;
    fxpSel().forEach(function(q){
      var v=fxpHas(q.a,out);t=t===null||t===v?v:'';});
    return t||'';
  }
  function fxpCan(sel,t){
    return t==='none'||sel.some(function(q){return fxCan(q.a,t);});}
  /* the first of them that has an effect, as it plays, and whether they all
     have the same */
  function fxpLead(out){
    var had=fxpSel().filter(function(q){return fxpHas(q.a,out)!=='none';});
    if(!had.length) return null;
    var x=fxNow(had[0].a,out);
    return {a:had[0].a,x:x,f:fxDef(x.t),same:had.every(function(q){
      return fxNow(q.a,out).t===x.t;})};
  }
  function fxpDone(){
    markDirty();repaintAnimation();animRibbonSync();
    if(typeof animPaneSync==='function') animPaneSync();
  }
  /* ---- Leaving ---- */
  /* it stays after all */
  function animStays(a){
    if(typeof a.out==='number') delete a.out;    /* (a code box's output) */
    delete a.outfx;
  }
  /* a way out that says no more than the plain fade is not stored */
  function fxTidy(a){
    var o=a.outfx;
    if(o&&(o.type||'fade')==='fade'&&!(+o.dur>0)&&!o.after&&o.at==null)
      delete a.outfx;
  }
  /* `n`, which takes the place of `a`, leaves when and as it did */
  function animOutTake(n,a){
    var o=animOut(a);
    if(o==null) return;
    if(a.outfx){n.outfx=deep(a.outfx);delete n.outfx.at;}
    animOutPut(n,o);fxTidy(n);
  }
  /* how the selected objects leave. The ones that stayed take a click at the
     end, one for all of them. */
  function animOutSet(t){
    var s=pres.slides[cur],sel=fxpSel(),no=s?nextAnimOrder(s):0;
    if(!sel.length) return;
    sel.forEach(function(q){
      if(t==='none'){animStays(q.a);return;}
      if(animOut(q.a)==null) animOutPut(q.a,no);
      q.a.outfx=fxChange(q.a.outfx||{},t);
      fxTidy(q.a);
    });
    fxpDone();
    if(t!=='none') fxpPlay(true);
  }
  /* ...and when, as choices: {say, on, set} for the panel's chips and the
     pop-up's list alike. The clicks something arrives on, bullets included,
     are how one thing replaces another. */
  function fxpWhen(){
    var s=pres.slides[cur],sel=fxpSel().filter(function(q){
      return animOut(q.a)!=null;});
    if(!sel.length) return [];
    var ac=arrivalClicks(s,sel[0].i,'out'),a=sel[0].a;
    var joined=ac.list.some(function(x){return x.c===ac.now;});
    var after=animAfterSec((a.outfx||{}).after);
    /* onto click c of the list, or one more at the end, all together */
    function to(c){
      var mine=sel.filter(function(q){
        return c==null||arrivalClicks(s,q.i,'out').list.some(function(x){
          return x.c===c;});});
      var next=ac.tl.map(function(cl){return cl.filter(function(x){
        return x.k!=='out'||!mine.some(function(q){return q.i===x.i;});});});
      var add=mine.map(function(q){return {i:q.i,k:'out'};});
      if(c==null) next.push(add); else next[c]=next[c].concat(add);
      timelineWrite(s,next.filter(function(cl){return cl.length;}));
      mine.forEach(function(q){
        if(q.a.outfx) delete q.a.outfx.after;
        fxTidy(q.a);});
    }
    return [{say:'On a click of its own',ic:'locate',on:!joined&&!after,
        set:function(){
          if(joined) to(null);else stopAfterSet(s,animOut(a),0);}},
      {say:'After previous',ic:'reload',on:!joined&&!!after,after:after,
        set:function(sec){
          if(joined) to(null);
          stopAfterSet(s,animOut(a),animAfterSec(sec)||1);}}]
      .concat(ac.list.map(function(x){
        var who=x.who.length>26?x.who.slice(0,25)+'\u2026':x.who;
        return {say:'When '+who+' arrives',ic:'together',on:ac.now===x.c,
          set:function(){to(x.c);}};}));
  }
  /* ---- Direction and duration ---- */
  /* given to all the selected that have an effect; `v` '' is the effect's
     own */
  function fxpKey(out,key,v){
    fxpSel().forEach(function(q){
      if(fxpHas(q.a,out)==='none') return;
      var o=out?(q.a.outfx||(q.a.outfx={type:'fade'})):q.a.anim;
      if(key==='dur'){
        delete o.dur;
        if(+v===fxNow(q.a,out).s) v='';
      }
      fxStore(o,key,v);
      if(out) fxTidy(q.a);
    });
    fxpDone();
    fxpPlay(out);
  }
  /* an arrow the way it goes. What turns, or opens both ways, has its own */
  function fxDirIcon(t,d,out){
    if(d==='x') return bic('splitout');
    if(d==='y') return '<span class="tdir" style="transform:rotate(90deg)">'
      +bic('splitout')+'</span>';
    if(d==='c') return bic('rotr');
    if(d==='a') return bic('rotl');
    /* down is the picture; it comes from a side, or goes to it */
    var turn={t:0,tr:45,r:90,br:135,b:180,bl:225,l:270,tl:315}[d]||0;
    return '<span class="tdir" style="transform:rotate('
      +(turn+(out?180:0))%360+'deg)">'+bic('down')+'</span>';
  }
  /* what stands under "words flow in" when they cannot */
  function fxCascSay(t){
    return t==='type'?'The typewriter types letter by letter already'
      :fxName(t)+' brings the words in its own way';
  }
  /* the directions an effect has, for a list: [[id, words]] */
  function fxpDirs(x,out){
    var f=fxDef(x.t);
    return (f&&f.d||[]).map(function(d){return [d,fxWay(x.t,d,out)];});
  }
  function fxpDirMenu(btn){
    var old=$('#fx-dir-menu'); if(old){overlayDrop(old);return;}
    var l=fxpLead(false); if(!l||!l.f.d) return;
    var m=document.createElement('div');
    m.className='sh-menu film-menu';m.id='fx-dir-menu';
    menuHead(m,'direction');
    fxpDirs(l.x,false).forEach(function(d){
      var b=document.createElement('button');
      b.type='button';b.className='dbtn vw-opt'+(d[0]===l.x.d?' on':'');
      b.dataset.dir=d[0];
      b.innerHTML=fxDirIcon(l.x.t,d[0],false)+' '+esc(d[1]);
      b.addEventListener('click',function(e){
        e.stopPropagation();overlayDrop(m);fxpKey(false,'dir',d[0]);});
      m.appendChild(b);
    });
    overlayMount(btn,m);
  }
  /* ---- Playing it ---- */
  /* what the selected objects have, on the objects. How long it takes, or 0
     when there is nothing to see */
  function fxpPlay(out,then){
    var list=fxpSel().filter(function(q){return fxpHas(q.a,out)!=='none';})
      .map(function(q){return {i:q.i,x:fxNow(q.a,out)};});
    return list.length?fxTry(list,then):0;
  }
  var fxpWaitT=null;
  function fxpThen(fn,ms){
    clearTimeout(fxpWaitT);fxpWaitT=setTimeout(fn,ms);}
  /* ---- The pop-up ----
     `quick`: Quick animate's own choice, {now, pick}, which is about the
     next click and not about what is selected. */
  var fxp=null;
  function fxpClose(){if(fxp) overlayDrop(fxp.el);}
  function fxpOpen(btn,out,quick){
    if(fxp){
      var same=fxp.btn===btn;
      fxpClose();
      if(same) return;
    }
    function el(tag,cls,host,txt){
      var e=document.createElement(tag);e.className=cls;
      if(txt!=null) e.textContent=txt;
      if(host) host.appendChild(e);
      return e;
    }
    var m=el('div','sh-menu fxp'),u={el:m,btn:btn,out:!!out,quick:quick,
      tiles:[],t:null};
    m.id='fx-pop';m.setAttribute('role','dialog');
    m.setAttribute('aria-label',out?'How it leaves':'How it arrives');
    var h=el('div','fxp-h',m);
    el('b','',h,out?'How it leaves':quick?'What the next click gives'
      :'How it arrives');
    u.who=el('span','fxp-who',h);
    var x=el('button','dbtn fxp-close',h);
    x.type='button';x.id='fxp-close';x.innerHTML=bic('exit')+' Close';
    x.addEventListener('click',function(e){e.stopPropagation();fxpClose();});
    /* when it goes, over how */
    if(out){
      u.when=el('div','fxp-when',m);
      el('span','fxp-num',u.when,'When');
      u.whenSel=el('select','fp-tiesel',u.when);
      u.whenSel.id='fxp-when';
      u.whenSel.setAttribute('aria-label','When it leaves');
      u.whenSel.addEventListener('change',function(){
        var w=fxpWhen()[+u.whenSel.value];
        if(!w){                              /* it stayed until now */
          animOutSet('fade');return;}
        w.set();fxpDone();});
      u.wait=el('label','fxp-num',u.when,'Wait');
      u.waitIn=el('input','fmt-num',u.wait);
      u.waitIn.id='fxp-wait';
      fxpNum(u.waitIn,0.1,60,'Seconds after what comes before it',function(v){
        fxpWhen()[1].set(v);fxpDone();});
      u.wait.appendChild(document.createTextNode('s'));
    }
    /* the tiles, by group; the last two share a line */
    var list=el('div','fxp-list',m),groups={},none=['none',
      out?'Stays':'From start','N',
      out?'On the slide to the end':'On the slide from the start'];
    function group(g){
      if(!groups[g]){
        var box=el('div','fxp-g',list);
        el('div','fxp-gh',box,g);
        groups[g]={box:box,row:el('div','fxp-row',box)};
        if(g===FX[0].g) tile(groups[g].row,none);
      }
      return groups[g].row;
    }
    function tile(row,f){
      var b=el('button','fx-tile',row);
      b.type='button';b.dataset.effect=f[0];
      b.innerHTML=fxIcon(f[0])+'<span>'+esc(f[1])+'</span>'
        +(quick&&f[2]?'<i class="fxp-k">'+f[2]+'</i>':'');
      b.addEventListener('click',function(e){
        e.stopPropagation();fxpPick(f[0]);});
      b.addEventListener('pointerenter',function(e){
        u.say.textContent=f[3];
        if(e.pointerType==='mouse') fxpHover(f[0]);});
      b.addEventListener('focus',function(){u.say.textContent=f[3];});
      u.tiles.push({b:b,t:f[0]});
    }
    FX.forEach(function(f){
      tile(group(f.g),[f.id,out?f.z:f.a,f.k||'',out?f.bye:f.say]);});
    list.addEventListener('pointerleave',function(){
      fxpHover(null);fxpSay();});
    m.addEventListener('keydown',function(e){
      fxpKeys(e,u.tiles,function(q){fxpHover(q.t);});});
    /* under them: what the one pointed at does, then which way and how long
       the chosen one takes */
    u.say=el('div','fxp-say',m);
    if(!quick){
      var ft=el('div','fxp-foot',m);
      u.hint=el('span','fxp-hint',ft,fxpHint());
      u.dir=el('label','fxp-dir',ft,'Direction');
      u.dirSel=el('select','fp-tiesel',u.dir);
      u.dirSel.id='fxp-dir';
      u.dirSel.addEventListener('change',function(){
        fxpKey(u.out,'dir',u.dirSel.value);});
      u.dur=el('label','fxp-num',ft,'Duration');
      u.durIn=el('input','fmt-num',u.dur);
      u.durIn.id='fxp-dur';
      fxpNum(u.durIn,0.1,10,'How long it takes, in seconds',function(v){
        fxpKey(u.out,'dur',v);});
      u.dur.appendChild(document.createTextNode('s'));
      u.play=el('button','dbtn',ft);
      u.play.type='button';u.play.id='fxp-play';
      u.play.innerHTML=bic('play')+' Play it';
      u.play.title='See it on the slide again';
      u.play.addEventListener('click',function(e){
        e.stopPropagation();fxpPlay(u.out);});
    }
    fxp=u;
    overlayMount(btn,m);
    new MutationObserver(function(){
      if(!m.hidden) return;
      fxpHover(null);
      if(fxp===u) fxp=null;
    }).observe(m,{attributes:true,attributeFilter:['hidden']});
    fxpSync();
    fxpPlace(btn,m);
    var at=u.tiles.filter(function(q){return q.b.classList.contains('on');})[0]
      ||u.tiles[0];
    try{at.b.focus({preventScroll:true});}catch(e){}
    fxpSay();
  }
  /* the panel draws itself again under an open pop-up `u` ({el, btn}), so
     its button is another one */
  function fxpHang(btn,u){
    if(!u||!u.btn||u.btn.id!==btn.id) return;
    u.btn=btn;btn.setAttribute('aria-expanded','true');
    overlayStack.forEach(function(o){if(o.menu===u.el) o.btn=btn;});
  }
  function fxpNum(i,lo,hi,say,fn){
    i.type='number';i.min=lo;i.max=hi;i.step=0.1;i.title=say;
    i.setAttribute('aria-label',say);
    i.addEventListener('change',function(){
      var v=parseFloat(i.value);
      fn(isFinite(v)&&v>0?Math.max(lo,Math.min(hi,v)):'');});
    i.addEventListener('keydown',function(e){
      if(e.key!=='Escape') e.stopPropagation();
      if(e.key==='Enter'){e.preventDefault();i.blur();}});
  }
  /* beside what is selected and not over it where there is room for that,
     under the ribbon, as near to the button as that leaves. Opened from low
     down it stands higher, so that what is under its tiles is in view.
     `more`: how much taller it may get, `idxs`: what it keeps off, when that
     is not the selection. */
  function fxpPlace(btn,m,more,idxs){
    floatMenu(btn,m);
    m.style.maxHeight='';m.style.overflowY='';
    m.style.top=Math.max(8,Math.min(m.getBoundingClientRect().top,
      innerHeight-m.offsetHeight-(more||0)-8))+'px';
    floatBelowRibbon(m);
    var w=m.offsetWidth,h=m.offsetHeight+(more||0),
      top=m.getBoundingClientRect().top;
    var vw=Math.min(document.documentElement.clientWidth||innerWidth,
      innerWidth),pane=btn.closest&&btn.closest('#animpane,#selpane'),keep=[];
    (idxs||fxpSel().map(function(q){return q.i;})).forEach(function(i){
      var e=stage&&stage.querySelector('.annot-layer .an-item[data-idx="'
        +i+'"]');
      if(e) keep.push(e.getBoundingClientRect());});
    if(pane) keep.push(pane.getBoundingClientRect());
    function over(x){
      return keep.reduce(function(n,r){
        return n+Math.max(0,Math.min(x+w,r.right)-Math.max(x,r.left))
          *Math.max(0,Math.min(top+h,r.bottom)-Math.max(top,r.top));},0);}
    var at=m.getBoundingClientRect().left,best=at,try_=[at,8,vw-w-8];
    keep.forEach(function(r){try_.push(r.left-w-12,r.right+12);});
    try_.forEach(function(x){
      if(x<8||x>vw-w-8) return;
      var d=over(x)-over(best);
      if(d<-1||(Math.abs(d)<=1&&Math.abs(x-at)<Math.abs(best-at))) best=x;});
    m.style.left=Math.round(best)+'px';
  }
  /* the effect under the pointer plays on the object, if the pointer stays
     on it a moment */
  function fxpHover(t){
    if(!fxp) return;
    clearTimeout(fxp.t);
    fxTryStop();
    if(!t||t==='none'||fxp.quick) return;
    var u=fxp;
    u.t=setTimeout(function(){
      if(fxp!==u) return;
      fxTry(fxpSel().map(function(q){
        /* as it would be if it were picked */
        var o=fxChange(Object.assign({},(u.out?q.a.outfx:q.a.anim)||{}),t);
        return {i:q.i,x:fxNow(Object.assign({},q.a,
          u.out?{outfx:o}:{anim:o}),u.out)};}));
    },90);
  }
  function fxpPick(t){
    if(!fxp) return;
    clearTimeout(fxp.t);
    fxTryStop();
    if(fxp.quick){var q=fxp.quick;fxpClose();q.pick(t);return;}
    if(!fxpSel().length) return;
    if(fxp.out) animOutSet(t); else animSetType(t);
    fxpSync();fxpSay();
  }
  /* what the chosen one does */
  function fxpSay(){
    if(!fxp) return;
    var t=fxp.quick?fxp.quick.now():fxpNow(fxp.out),f=fxDef(t);
    fxp.say.textContent=!fxp.quick&&!fxpSel().length
      ?'Select something on the slide first'
      :f?(fxp.out?f.bye:f.say)
      :t==='none'?(fxp.out?'On the slide to the end'
        :'On the slide from the start')
      :'They have different effects. Pick one for all of them.';
  }
  /* what to do with the tiles; a finger has nothing to point at one with */
  function fxpHint(){
    return matchMedia('(hover:none)').matches?'Press one to use it.'
      :'Point at one to see it on the slide. Press it to use it.';
  }
  /* Tab comes to one of the tiles, the one that is on or was come to last,
     and goes on to what is under them */
  function fxpTab(tiles,b){
    var l=tiles.map(function(q){return q.b;}).filter(function(x){
        return !x.hidden&&!x.disabled;}),
      to=b||l.filter(function(x){return x===document.activeElement;})[0]
        ||l.filter(function(x){return x.classList.contains('on');})[0]||l[0];
    tiles.forEach(function(q){q.b.tabIndex=q.b===to?0:-1;});
  }
  /* The arrow keys go from tile to tile, and each one plays. `tiles`: [{b:
     its button}], `hover` is given the one it comes to. */
  function fxpKeys(e,tiles,hover){
    var d={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],
      ArrowDown:[0,1]}[e.key],on=document.activeElement,best=null,far=1e9;
    if(!d||!on||!on.classList.contains('fx-tile')) return;
    e.preventDefault();e.stopPropagation();
    var r=on.getBoundingClientRect();
    tiles.forEach(function(q){
      var b=q.b,p=b.getBoundingClientRect(),dx=p.left+p.width/2-r.left
        -r.width/2,dy=p.top+p.height/2-r.top-r.height/2;
      var along=dx*d[0]+dy*d[1],off=Math.abs(dx*d[1])+Math.abs(dy*d[0]);
      if(b===on||!p.width||along<6||d[0]&&off>8) return;
      if(along+off*2<far){far=along+off*2;best=q;}
    });
    if(best){fxpTab(tiles,best.b);
      best.b.focus({preventScroll:true});hover(best);
      if(best.b.scrollIntoView) best.b.scrollIntoView({block:'nearest'});}
  }
  function fxpBoot(){
    var d=$('#fx-dir'),n=$('#fx-dur');
    if(d) d.addEventListener('click',function(e){
      e.stopPropagation();fxpDirMenu(d);});
    if(n) fxpNum(n,0.1,10,'How long it takes, in seconds',function(v){
      fxpKey(false,'dur',v);});
  }
  /* the ribbon's two and the pop-up, brought up to what is selected */
  function fxpSync(){
    var l=fxpLead(false),box=$('#fx-opts'),dw=$('#fx-dirwrap');
    var has=!!l&&!seqOn()&&l.x.s>0;
    function put(e,v){if(e&&document.activeElement!==e) e.value=v;}
    if(box){
      box.hidden=!has;
      dw.hidden=!(has&&l.same&&l.f.d);
      if(!dw.hidden){
        var b=$('#fx-dir'),say='Direction: '
          +fxWay(l.x.t,l.x.d,false).toLowerCase();
        if(b.title!==say){
          b.title=say;
          b.querySelector('.fx-dirico').innerHTML=fxDirIcon(l.x.t,l.x.d,false);
        }
      }
      if(has) put($('#fx-dur'),l.x.s);
    }
    var u=fxp;
    if(!u) return;
    var sel=fxpSel(),now=u.quick?u.quick.now():fxpNow(u.out);
    l=fxpLead(u.out);
    u.who.textContent=u.quick||!sel.length?''
      :itemLabel(pres.slides[cur],sel[0].i)
        +(sel.length>1?' and '+(sel.length-1)+' more':'');
    u.tiles.forEach(function(q){
      var on=q.t===now;
      q.b.classList.toggle('on',on);
      q.b.setAttribute('aria-pressed',on.toString());
      q.b.disabled=!u.quick&&!sel.length;
      q.b.hidden=!u.quick&&!!sel.length&&!fxpCan(sel,q.t);
    });
    fxpTab(u.tiles);
    /* a heading stands over something */
    $$('.fxp-g',u.el).forEach(function(g){
      g.hidden=!g.querySelector('.fx-tile:not([hidden])');});
    if(u.when){
      var w=fxpWhen(),at=0;
      u.when.hidden=!sel.length;
      u.whenSel.innerHTML=w.length?'':'<option>Never: it stays</option>'
        +'<option>On a click of its own</option>';
      w.forEach(function(q,i){
        var o=document.createElement('option');
        o.value=i;o.textContent=q.say;u.whenSel.appendChild(o);
        if(q.on) at=i;});
      u.whenSel.selectedIndex=at;
      u.wait.hidden=!(w[1]&&w[1].on);
      if(w[1]&&w[1].on) put(u.waitIn,w[1].after);
    }
    if(u.dir){
      u.dir.hidden=!(l&&l.same&&l.f.d);
      if(!u.dir.hidden) arOpt(u.dirSel,fxpDirs(l.x,u.out),l.x.d);
      u.dur.hidden=!(l&&l.x.s>0);
      if(!u.dur.hidden) put(u.durIn,l.x.s);
      u.play.hidden=!l||l.x.t==='appear';
      u.hint.hidden=!u.dir.hidden||!u.dur.hidden||!u.play.hidden;
    }
  }
