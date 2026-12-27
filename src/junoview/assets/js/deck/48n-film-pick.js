/* 48n-film-pick.js: the animated drawings to pick from, moving.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Pick a drawing ----
     Every drawing of the gallery (FLM_EG) as a tile that moves, in the
     colours of the slide it would go on. Each is run in the sandbox when it
     is first scrolled to, one at a time, at twelve moments a second, and
     kept until the page is closed. */
  var flmPv={},fpkUI=null,fpkDo=null,
    fpkSays='Each comes with sliders to change it, and its code.';
  /* a drawing's moments for a small moving picture: {F, s, h}, or null
     when it could not be run. Asked for twice, it runs once. */
  function flmPreview(e){
    var p=flmPv[e[0]];
    if(!p) p=flmPv[e[0]]=flmRun({lang:'javascript',src:flmEgSrc(e),
      dur:e[3],aspect:e[5][0]*16/(e[5][1]*9),
      count:Math.max(2,Math.min(200,Math.round(e[3]*12)+1))})
      .done.then(function(r){
        if(!r.raw) delete flmPv[e[0]];      /* another time, perhaps */
        return r.raw&&{F:r.raw.f,s:r.raw.s,h:r.raw.h};
      });
    return p;
  }
  /* what a search reads of one */
  function fpkFits(e,kind,q){
    if(kind&&e[2]!==kind) return false;
    var hay=(e[0]+' '+e[1]+' '+e[2]+' '+e[7]).toLowerCase();
    return String(q||'').toLowerCase().split(/\s+/).every(function(w){
      return hay.indexOf(w)>=0;});
  }
  function fpkKinds(){
    var out=[];
    FLM_EG.forEach(function(e){if(out.indexOf(e[2])<0) out.push(e[2]);});
    return out;
  }

  /* ---- The pop-up ---- */
  function fpkBuild(){
    if(fpkUI) return fpkUI;
    var d=mmdEl('div','aa-dlg'),u={d:d,tiles:[],kind:''};
    d.id='fpk-dlg';d.hidden=true;
    d.setAttribute('role','dialog');
    d.setAttribute('aria-label','Animated drawing');
    var box=mmdEl('div','aa-box fpk-box'),head=mmdEl('div','aa-head');
    u.title=mmdEl('span','eq-t','Animated drawing');
    u.find=mmdEl('input','fpk-find');
    u.find.type='search';u.find.placeholder='Search';
    u.find.setAttribute('aria-label','Search the drawings');
    u.find.addEventListener('input',function(){fpkShow();});
    var x=mmdEl('button','dbtn dc-icon');
    x.innerHTML=bic('exit');x.title='Close (Esc)';
    x.setAttribute('aria-label','Close');
    x.addEventListener('click',fpkClose);
    head.appendChild(u.title);head.appendChild(mmdEl('span','deck-spring'));
    head.appendChild(u.find);head.appendChild(x);
    u.kinds=mmdEl('div','fpk-kinds');
    u.kinds.setAttribute('role','group');
    u.kinds.setAttribute('aria-label','Which drawings');
    [''].concat(fpkKinds()).forEach(function(k){
      cfgChip(u.kinds,'',k||'All',!k,'',function(){u.kind=k;fpkShow();})
        .dataset.kind=k;});
    u.list=mmdEl('div','fpk-list');
    u.none=mmdEl('p','scr-note','No drawing is called that.');
    u.list.appendChild(u.none);
    fpkKinds().forEach(function(k){
      fpkSort(u,k,FLM_EG.filter(function(e){return e[2]===k;}));});
    var foot=mmdEl('div','aa-foot');
    u.own=scrBtn('code','Write your own','Start from a ball, a word and a '
      +'few lines of code',function(){fpkTake({e:FLM_OWN,el:u.own});});
    u.say=mmdEl('span','fpk-foot');
    u.say.setAttribute('aria-live','polite');
    var no=mmdEl('button','dbtn','Cancel');
    no.setAttribute('data-dlg-cancel','1');
    no.addEventListener('click',fpkClose);
    foot.appendChild(u.own);foot.appendChild(u.say);
    foot.appendChild(mmdEl('span','deck-spring'));
    foot.appendChild(no);
    [head,u.kinds,u.list,foot].forEach(function(n){box.appendChild(n);});
    d.appendChild(box);
    ($('#dgm-dlg')||deckEl).parentNode.appendChild(d);
    d.addEventListener('mousedown',function(e){if(e.target===d) fpkClose();});
    d.addEventListener('keydown',function(e){fpkArrows(e,u);});
    u.io=new IntersectionObserver(function(es){
      es.forEach(function(e){e.target._t.seen=e.isIntersecting;});
      fpkMore();fpkGo();
    },{root:u.list,rootMargin:'60px'});
    u.tiles.forEach(function(t){u.io.observe(t.el);});
    fpkUI=u;
    return u;
  }
  /* one sort of drawing: its name, and a tile for each */
  function fpkSort(u,kind,list){
    var g=mmdEl('div','fpk-grid');
    g._h=mmdEl('div','fpk-h',kind);
    u.list.appendChild(g._h);
    list.forEach(function(e){
      var b=mmdEl('button','fpk-tile'),pv=mmdEl('span','fpk-pv'),
        cv=mmdEl('canvas'),t={e:e,el:b,cv:cv,k:-1,seen:false};
      b._t=t;b.dataset.eg=e[0];
      cv.setAttribute('aria-hidden','true');
      pv.appendChild(cv);b.appendChild(pv);
      b.appendChild(mmdEl('span','fpk-name',e[1]));
      b.appendChild(mmdEl('span','fpk-say',e[7]));
      b.addEventListener('click',function(){fpkTake(t);});
      ['pointerenter','focus'].forEach(function(n){
        b.addEventListener(n,function(){u.over=t;fpkGo();});});
      ['pointerleave','blur'].forEach(function(n){
        b.addEventListener(n,function(){if(u.over===t) u.over=null;});});
      g.appendChild(b);
      u.tiles.push(t);
    });
    u.list.appendChild(g);
  }
  /* those that are looked for */
  function fpkShow(){
    var u=fpkUI,n=0,q=u.find.value;
    $$('button',u.kinds).forEach(function(b){
      var on=b.dataset.kind===u.kind;
      b.classList.toggle('on',on);b.setAttribute('aria-pressed',String(on));});
    u.tiles.forEach(function(t){
      t.el.hidden=!fpkFits(t.e,u.kind,q);
      if(!t.el.hidden) n++;
    });
    $$('.fpk-grid',u.list).forEach(function(g){
      var any=$$('.fpk-tile',g).some(function(b){return !b.hidden;});
      g.hidden=!any;
      g._h.hidden=!any||!!u.kind;
    });
    u.none.hidden=n>0;
    u.list.scrollTop=0;
  }
  /* the arrow keys go from tile to tile, here and in the ways to change
     (47m) */
  function fpkArrows(e,u){
    var step={ArrowRight:1,ArrowLeft:-1,ArrowDown:2,ArrowUp:-2}[e.key],
      on=e.target;
    if(!step||e.ctrlKey||e.metaKey||e.altKey) return;
    if(on===u.find&&e.key!=='ArrowDown') return;
    var bs=u.tiles.map(function(t){return t.el;}).filter(function(b){
      return !b.hidden;}),i=bs.indexOf(on),to=null;
    if(on===u.find) to=bs[0];
    else if(i<0) return;
    else if(Math.abs(step)===1) to=bs[i+step];
    else {
      /* the nearest in the row below, or above */
      var r=on.getBoundingClientRect(),best=1e9,row=null;
      bs.forEach(function(b){
        var q=b.getBoundingClientRect(),
          dy=(q.top-r.top)*(step>0?1:-1),dx=Math.abs(q.left-r.left);
        if(dy<8) return;
        if(row==null||dy<row-8){row=dy;best=1e9;}
        if(dy<row+8&&dx<best){best=dx;to=b;}
      });
    }
    if(!to) return;
    e.preventDefault();
    to.focus();
    to.scrollIntoView({block:'nearest'});
  }
  /* `o`: {over} a drawing on the slide to put another in place of */
  function fpkOpen(o){
    var s=pres&&pres.slides[cur];
    if(mode!=='edit'||!s) return;
    var u=fpkBuild();
    fpkDo=o||{};
    u.title.textContent=fpkDo.over?'Change the drawing':'Animated drawing';
    u.say.textContent=fpkSays;
    u.find.value='';u.kind='';
    /* the colours of the slide it goes on */
    u.pal=flmPal(s);
    u.list.style.setProperty('--fpk-page',pageBgOf(s)||'');
    u.tiles.forEach(function(t){t.k=-1;t.inks=null;t.t0=0;
      t.el.classList.remove('busy');});
    u.d.hidden=false;
    fpkShow();
    var at=fpkDo.over&&fpkDo.over.film.eg,on=at&&u.tiles.filter(function(t){
      return t.e[0]===at;})[0];
    setTimeout(function(){
      if(on){on.el.focus();on.el.scrollIntoView({block:'center'});}
      else u.find.focus({preventScroll:true});
      fpkMore();fpkGo();
    },0);
  }
  function fpkClose(){
    if(!fpkUI) return;
    fpkUI.d.hidden=true;fpkUI.taking=null;fpkDo=null;
  }
  /* picked: run in full, then on the slide, with its pane beside it */
  function fpkTake(t){
    var u=fpkUI,o=fpkDo||{};
    if(u.taking) return;
    u.taking=t;
    t.el.classList.add('busy');
    u.say.textContent='Drawing “'+t.e[1]+'”…';
    flmPlace(t.e,cdmLang,o.over).then(function(a){
      if(u.taking!==t) return;
      t.el.classList.remove('busy');
      u.taking=null;
      if(!a){u.say.textContent=fpkSays;return;}
      fpkClose();
      fpnOpen(true,t.e===FLM_OWN);
    });
  }

  /* ---- Moving ---- */
  /* run the next one in view that has not been, unless one is running */
  function fpkMore(){
    var u=fpkUI;
    if(!u||u.d.hidden||u.taking||u.asking) return;
    var t=u.tiles.filter(function(x){
      return x.seen&&!x.el.hidden&&!x.pv&&!x.bad;})[0];
    if(!t) return;
    u.asking=t;
    flmPreview(t.e).then(function(p){
      u.asking=null;
      t.pv=p;t.bad=!p;t.t0=0;
      fpkGo();fpkMore();
    });
  }
  /* The tiles in view, fifteen times a second and the one pointed at as
     often as the screen; less often on a computer that finds it hard work.
     With less motion asked for, only the one pointed at moves. */
  function fpkGo(){
    var u=fpkUI;
    if(!u||u.going||u.d.hidden) return;
    u.going=true;u.next=0;
    requestAnimationFrame(function turn(){
      if(u.d.hidden||!u.d.isConnected){u.going=false;return;}
      var now=performance.now(),all=now>=u.next,calm=!motionOK();
      if(all||u.over) u.tiles.forEach(function(t){
        if(t.pv&&t.seen&&!t.el.hidden&&(all||t===u.over))
          fpkPaint(u,t,now,calm&&t!==u.over);});
      if(all) u.next=now+Math.max(66,3*(performance.now()-now));
      requestAnimationFrame(turn);
    });
  }
  function fpkPaint(u,t,now,still){
    var e=t.e,pv=t.pv,K=flmKit(),k;
    if(still) k=e[6];
    else {
      /* one that ends stands there a moment, and starts again */
      if(!t.t0) t.t0=now;
      k=((now-t.t0)/1000)%(e[3]+(e[4]?1.4:0))/e[3];
      k=Math.min(1,k);
    }
    if(k===t.k) return;
    t.k=k;
    if(!t.inks) t.inks=K.inks(pv.s,u.pal);
    var box=t.cv.parentNode,w=box.clientWidth,h=box.clientHeight,
      dpr=Math.min(2,window.devicePixelRatio||1),
      s=Math.min(w/K.W,h/pv.h)*dpr,cw=Math.max(2,Math.round(K.W*s)),
      ch=Math.max(2,Math.round(pv.h*s));
    if(t.cv.width!==cw||t.cv.height!==ch){
      t.cv.width=cw;t.cv.height=ch;
      t.cv.style.width=cw/dpr+'px';t.cv.style.height=ch/dpr+'px';
    }
    var g=t.cv.getContext('2d');
    g.clearRect(0,0,cw,ch);
    K.paint(g,K.at(pv.F,k,e[3]),cw/K.W,pv.s,t.inks,function(a,b){
      var p=u.pad||(u.pad=document.createElement('canvas'));
      if(a>p.width) p.width=a;
      if(b>p.height) p.height=b;
      return p;
    });
  }
