/* 47m-ways-pick.js: small pictures of an object at its steps, and the ways it
   may change to pick from, each playing on it.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- An object at one of its steps, small ----
     It is drawn alone on a slide of its own by what draws every slide, so it
     has its colours, its fonts and its shadow. The slide is as large as
     makes the object fill the box it is in, wherever its steps take it. */
  function picMake(box,s,a){
    var P={box:box,s:s,a:a,k:-1,page:mmdEl('div','slide slide-blank pic-page'),
      layer:mmdEl('div','annot-layer')};
    P.page.setAttribute('aria-hidden','true');
    P.page.appendChild(P.layer);
    box.textContent='';
    box.appendChild(P.page);
    slideContext(P.page,s);
    return P;
  }
  /* It as its k-th step has it: the element it is. An equation that is not
     typeset, while MathJax is fetching a part of itself, is not shown. */
  function picDraw(P,k){
    var v=chsAt(P.a,k),el;
    /* (its marks have their names, for the change to be read off them) */
    if(P.a.k==='chart') v=Object.assign({},v,{states:[{}],gen:null});
    P.k=k;
    el=P.el=stpAlone(P.layer,stpSheet(P.s,[v]));
    P.set=!el||v.k==='chart'||!hasMaths(v)
      ||!!el.querySelector('mjx-container');
    P.layer.style.visibility=P.set?'':'hidden';
    return el;
  }
  /* the steps that tell where it goes: the ends of each click, and one on
     the way of a long one */
  function picEnds(a){
    var out=[chsFirst(a)];
    chsGroups(a).slice(0,9).forEach(function(g){
      if(g.length>3) out.push(g[0]+1,g[g.length>>1]+1);
      out.push(g[g.length-1]+1);});
    return out;
  }
  function picAspect(){var m=pageOf().mm;return m[0]/m[1];}
  /* the slide's size and place in the box, for `u` of it (fractions: left,
     top, right, bottom) to be seen */
  function picFit(P,u){
    var w=P.box.clientWidth||200,h=P.box.clientHeight||120,A=picAspect(),
      W=Math.min(w*0.9/Math.max(0.03,u[2]-u[0]),
        h*0.86*A/Math.max(0.03,u[3]-u[1]),3000);
    P.reach=u;
    P.page.style.width=W.toFixed(1)+'px';
    P.page.style.height=(W/A).toFixed(1)+'px';
    P.page.style.left=(w/2-(u[0]+u[2])/2*W).toFixed(1)+'px';
    P.page.style.top=(h/2-(u[1]+u[3])/2*W/A).toFixed(1)+'px';
  }
  /* What of the slide the object covers at these steps. Of words with no box
     round them, that is the words. It is measured on a slide of a good size:
     letters as small as the picture's are not in proportion. */
  function picReach(P,ks){
    var u=null,pg;
    function take(r){
      if(!r.width&&!r.height) return;
      var q=[(r.left-pg.left)/pg.width,(r.top-pg.top)/pg.height,
        (r.right-pg.left)/pg.width,(r.bottom-pg.top)/pg.height];
      u=u?[Math.min(u[0],q[0]),Math.min(u[1],q[1]),Math.max(u[2],q[2]),
        Math.max(u[3],q[3])]:q;
    }
    P.page.style.width='1200px';
    P.page.style.height=(1200/picAspect())+'px';
    ks.forEach(function(k){
      var v=chsAt(P.a,k),el=picDraw(P,k); if(!el||!P.set) return;
      pg=P.page.getBoundingClientRect();
      if(el.classList.contains('nobg')&&!isShp(v)){
        var sums=$$('mjx-math',el);
        sums.forEach(function(n){take(n.getBoundingClientRect());});
        if(!sums.length){
          var w=document.createTreeWalker(el,4),r=document.createRange();
          while(w.nextNode()){
            r.selectNodeContents(w.currentNode);
            [].forEach.call(r.getClientRects(),take);
          }
        }
      } else take(el.getBoundingClientRect());
    });
    return u||[0,0,1,1];
  }
  /* An equation is seen once it is typeset, and the first of a kind may need
     a part of MathJax that is not here yet: each step is asked for once.
     After that they are there as they are drawn. Its fonts are fetched once
     something is set in them, and nothing can be measured before they come:
     a brace may be the first of its kind. */
  function picReady(P,ks){
    if(P.a.k==='chart'||!ks.some(function(k){return isMaths(chsAt(P.a,k));}))
      return Promise.resolve();
    return ks.reduce(function(p,k){
      return p.then(function(){picDraw(P,k);return typeset(P.layer);})
        .then(function(){return picFonts(P);});},Promise.resolve());
  }
  function picFonts(P){
    var F=document.fonts;
    if(!F||!F.ready||!P.page.offsetWidth) return Promise.resolve();
    return Promise.race([F.ready,
      new Promise(function(done){setTimeout(done,3000);})]);
  }

  /* ---- Room for its longest line ----
     An equation does not wrap: a line wider than its box runs out of it, and
     may run off the slide. So steps made by code have one size, the largest
     that every line fits at, unless the code says what size they are. */
  function picRoom(s,a){
    var n=chsOf(a).length,f=chsFirst(a),ks=[];
    if(!isMaths(a)||isShp(a)||!n
       ||chsOf(a).some(function(st){return st&&st.size!=null;}))
      return Promise.resolve();
    for(var k=f;k<=n;k++) ks.push(k);
    /* of a long run, the longest as they read */
    if(ks.length>10) ks=ks.map(function(k){
      return [k,texPlain(eqUnwrap(chsAt(a,k).text).tex).length];})
      .sort(function(x,y){return y[1]-x[1];}).slice(0,10)
      .map(function(q){return q[0];});
    var box=document.body.appendChild(mmdEl('div','pic pic-off')),
      P=picMake(box,s,a),r=1;
    picFit(P,[0,0,1,1]);
    return picReady(P,ks).then(function(){
      ks.forEach(function(k){
        var el=picDraw(P,k),m=el&&el.querySelector('mjx-math'),
          t=el&&el.querySelector('.an-tx'); if(!m||!t) return;
        var c=getComputedStyle(t),w=m.getBoundingClientRect().width,
          has=t.clientWidth-parseFloat(c.paddingLeft)
            -parseFloat(c.paddingRight);
        if(w>0&&has>0) r=Math.min(r,has/w);
      });
      if(r>0.995) return;
      var size=+((chsAt(a,f).size||2.6)*Math.max(0.3,r)*0.99).toFixed(2);
      if(f) chsOf(a)[0].size=size;
      else a.states.unshift({first:1,size:size});
    }).then(function(){box.remove();},function(){box.remove();});
  }

  /* ---- Playing by itself ----
     It arrives, goes through its clicks one after another, stands a moment
     and starts again. picTurn is asked at every frame. */
  function picTurn(P,now){
    if(now<(P.next||0)) return false;
    var gs=chsGroups(P.a),n=P.at==null?-1:P.at,g=gs[n];
    if(P.run) P.run.end();
    P.run=null;
    if(!g){
      picDraw(P,chsFirst(P.a));
      P.at=0;P.next=now+800;
      return true;
    }
    picDraw(P,g[g.length-1]+1);
    if(!P.set){P.next=now+200;return true;}
    if(P.el) P.run=chsRun(P.el,P.s,P.a,g,0);
    P.at=n+1;
    P.next=now+chsLong(P.a,g)*1000+(P.at<gs.length?700:1700);
    return true;
  }
  /* as it is once the first click has been, for when nothing is to move */
  function picStill(P){
    if(P.run) P.run.end();
    P.run=null;P.at=null;P.next=0;
    var g=chsGroups(P.a)[0],k=g?g[g.length-1]+1:chsFirst(P.a);
    if(P.k!==k) picDraw(P,k);
  }

  /* ---- The ways to pick from ----
     A tile for each of the ways this object may change (47j), playing on it.
     The box is the one the animated drawings are picked in (48n). */
  var wpkUI=null;
  function wpkBuild(){
    if(wpkUI) return wpkUI;
    var d=mmdEl('div','aa-dlg'),u={d:d,tiles:[],kind:''};
    d.id='wpk-dlg';d.hidden=true;
    d.setAttribute('role','dialog');
    var box=u.box=mmdEl('div','aa-box fpk-box'),
      head=mmdEl('div','aa-head');
    u.title=mmdEl('span','eq-t');
    u.find=mmdEl('input','fpk-find');
    u.find.type='search';u.find.placeholder='Search';
    u.find.setAttribute('aria-label','Search the ways');
    u.find.addEventListener('input',function(){wpkShow();});
    var x=mmdEl('button','dbtn dc-icon');
    x.innerHTML=bic('exit');x.title='Close (Esc)';
    x.setAttribute('aria-label','Close');
    x.addEventListener('click',wpkClose);
    head.appendChild(u.title);head.appendChild(mmdEl('span','deck-spring'));
    head.appendChild(u.find);head.appendChild(x);
    u.kinds=mmdEl('div','fpk-kinds');
    u.kinds.setAttribute('role','group');
    u.kinds.setAttribute('aria-label','Which ways');
    u.list=mmdEl('div','fpk-list');
    var foot=mmdEl('div','aa-foot');
    u.hand=scrBtn('plus','','Make what it turns into yourself',function(){
      var a=chcFind(u.w);
      wpkClose();
      if(a) chsAdd(a,chsOf(a).length);});
    u.own=scrBtn('code','Write your own','A few lines of JavaScript or '
      +'Python that say what it turns into',function(){wpkTake('own');});
    u.say=mmdEl('span','fpk-foot');
    u.say.setAttribute('role','status');
    var no=mmdEl('button','dbtn','Cancel');
    no.setAttribute('data-dlg-cancel','1');
    no.addEventListener('click',wpkClose);
    foot.appendChild(u.hand);foot.appendChild(u.own);
    foot.appendChild(u.say);
    foot.appendChild(mmdEl('span','deck-spring'));
    foot.appendChild(no);
    [head,u.kinds,u.list,foot].forEach(function(n){box.appendChild(n);});
    d.appendChild(box);
    ($('#dgm-dlg')||deckEl).parentNode.appendChild(d);
    d.addEventListener('mousedown',function(e){if(e.target===d) wpkClose();});
    d.addEventListener('keydown',function(e){fpkArrows(e,u);});
    u.io=new IntersectionObserver(function(es){
      es.forEach(function(e){e.target._t.seen=e.isIntersecting;});
      wpkGo();
    },{root:u.list,rootMargin:'40px'});
    wpkUI=u;
    return u;
  }
  /* for this object, on this slide */
  function wpkOpen(s,a){
    if(mode!=='edit'||!s||!a) return;
    var u=wpkBuild(),K=chcKind(a),ask=u.ask={};
    ensureOids(s);
    u.w=chcFor(s,a);u.K=K;u.s=s;u.kind='';u.find.value='';
    var has=chsClicks(a),g=wayOf(a);
    u.title.textContent=(has?'Another way to change this ':'Ways to change '
      +'this ')+K.one;
    u.d.setAttribute('aria-label',u.title.textContent);
    u.hand.hidden=chsOf(a).length>0;
    u.hand.innerHTML=bic('plus')+(K===ICD_EQ?' Write the next line'
      :' Make a step by hand');
    u.say.textContent=has&&!(g&&g[2])?'The one you pick takes the place of '
      +'the step'+(has>1?'s':'')+' it has now.'
      :'Each comes with sliders to change it, and its code.';
    u.box.classList.remove('few');
    u.list.textContent='';u.kinds.textContent='';u.tiles=[];
    u.kinds.hidden=u.find.hidden=true;
    u.list.style.setProperty('--fpk-page',pageBgOf(s)||'');
    var wait=mmdEl('p','scr-note','Trying them on this '+K.one+'\u2026');
    u.list.appendChild(wait);
    u.d.hidden=false;
    u.own.focus({preventScroll:true});
    wayTry(a).then(function(got){
      if(u.ask!==ask||u.d.hidden) return;
      wait.remove();
      wpkFill(u,got,g);
    });
  }
  function wpkFill(u,got,had){
    var K=u.K,q=K.give(wayBare(chcFind(u.w))),
      list=wayFor(K,q).filter(function(g){return got[g[0]];}),
      sorts=K.sorts.filter(function(k){
        return list.some(function(g){return g[2]===k[0];});});
    /* (nothing came: they are there to pick all the same) */
    if(!list.length){list=wayFor(K,q);sorts=K.sorts;}
    if(sorts.length>1) [['','All']].concat(sorts).forEach(function(k){
      cfgChip(u.kinds,'',k[1],!k[0],'',function(){u.kind=k[0];wpkShow();})
        .dataset.kind=k[0];});
    u.box.classList.toggle('few',list.length<11);
    u.kinds.hidden=sorts.length<2;
    u.find.hidden=list.length<12;
    sorts.forEach(function(k){
      var h=mmdEl('div','fpk-h',k[1]),g=mmdEl('div','fpk-grid');
      g._h=[h];
      u.list.appendChild(h);
      if(k[2]){
        g._h.push(mmdEl('p','scr-note wpk-note',k[2]));
        u.list.appendChild(g._h[1]);
      }
      list.forEach(function(e){
        if(e[2]===k[0]) wpkTile(u,g,e,got[e[0]],had===e);});
      u.list.appendChild(g);
    });
    u.none=mmdEl('p','scr-note','No way is called that.');
    u.list.appendChild(u.none);
    u.more=mmdEl('p','scr-note wpk-more',wayMore(K,q));
    u.list.appendChild(u.more);
    wpkShow();
    var on=u.list.querySelector('.fpk-tile.on')||u.list.querySelector(
      '.fpk-tile');
    if(on&&!u.d.contains(document.activeElement)
       ||document.activeElement===u.own) on.focus({preventScroll:true});
    if(on&&had) on.scrollIntoView({block:'center'});
  }
  function wpkTile(u,grid,e,made,on){
    var b=mmdEl('button','fpk-tile'),box=mmdEl('span','fpk-pv pic'),
      t={e:e,el:b,box:box,a:made,seen:false};
    b._t=t;b.dataset.way=e[0];
    b.appendChild(box);
    b.appendChild(mmdEl('span','fpk-name',e[1]));
    b.appendChild(mmdEl('span','fpk-say',e[4]));
    b.classList.toggle('on',on);
    if(on) b.setAttribute('aria-current','true');
    b.addEventListener('click',function(){wpkTake(e[0]);});
    ['pointerenter','focus'].forEach(function(n){
      b.addEventListener(n,function(){
        if(u.over!==t&&t.P&&!motionOK()) t.P.next=0;
        u.over=t;wpkGo();});});
    ['pointerleave','blur'].forEach(function(n){
      b.addEventListener(n,function(){if(u.over===t) u.over=null;});});
    grid.appendChild(b);
    u.tiles.push(t);
    u.io.observe(b);
  }
  function wpkShow(){
    var u=wpkUI,n=0,words=u.find.value.toLowerCase().split(/\s+/);
    $$('button',u.kinds).forEach(function(b){
      var on=b.dataset.kind===u.kind;
      b.classList.toggle('on',on);b.setAttribute('aria-pressed',String(on));});
    u.tiles.forEach(function(t){
      var hay=t.e.slice(0,5).join(' ').toLowerCase();
      t.el.hidden=!!u.kind&&t.e[2]!==u.kind||!words.every(function(w){
        return hay.indexOf(w)>=0;});
      if(!t.el.hidden) n++;});
    $$('.fpk-grid',u.list).forEach(function(g){
      var any=$$('.fpk-tile',g).some(function(b){return !b.hidden;});
      g.hidden=!any;
      g._h.forEach(function(h,i){h.hidden=!any||!i&&!!u.kind;});});
    u.none.hidden=n>0;
    u.more.hidden=!u.more.textContent||!!u.find.value||u.kind==='formula';
    u.list.scrollTop=0;
  }
  function wpkClose(){
    var u=wpkUI; if(!u||u.d.hidden) return;
    u.d.hidden=true;u.ask=u.over=u.making=null;
    u.tiles.forEach(function(t){
      if(t.P&&t.P.run) t.P.run.end();
      u.io.unobserve(t.el);});
    u.tiles=[];u.list.textContent='';
  }
  /* picked: its steps are made on the object and play there, with its
     sliders beside it */
  function wpkTake(id){
    var u=wpkUI,w=u.w,a=chcFind(w),g=wayEg(u.K,id);
    wpkClose();
    if(!a) return;
    chsCodeOpen=id==='own';
    chcTake(w,wayCode(g,cdmLang,u.K.give(deep(stpBare(a)))),cdmLang,id);
    chsPane(a,true);
  }
  /* The tiles in view, each made when it is first seen, one at a time. One
     that starts is all that is drawn in a frame, so that many do not make
     the page wait; with less motion asked for only the one pointed at
     moves. */
  function wpkGo(){
    var u=wpkUI;
    if(!u||u.going||u.d.hidden) return;
    u.going=true;
    requestAnimationFrame(function turn(now){
      if(u.d.hidden||!u.d.isConnected||!u.tiles.length){
        u.going=false;return;}
      var t0=performance.now(),calm=!motionOK();
      u.tiles.slice().sort(function(x,y){
        return ((x.P||{}).next||0)-((y.P||{}).next||0);}).some(function(t){
        if(!t.a||!t.seen||t.el.hidden) return false;
        if(!t.P){if(!u.making) wpkMake(u,t);}
        else if(t.ready){
          if(calm&&u.over!==t){if(t.P.next!==-1){picStill(t.P);t.P.next=-1;}}
          else picTurn(t.P,now);
        }
        return performance.now()-t0>7;
      });
      requestAnimationFrame(turn);
    });
  }
  function wpkMake(u,t){
    var P=t.P=picMake(t.box,u.s,t.a),ks;
    u.making=t;
    P.page.style.visibility='hidden';
    picRoom(u.s,t.a).then(function(){
      ks=picEnds(t.a);
      return picReady(P,ks);
    }).then(function(){
      if(u.tiles.indexOf(t)<0) return;
      picFit(P,picReach(P,ks));
      picStill(P);P.next=0;
      P.page.style.visibility='';
      t.ready=true;
    }).then(function(){if(u.making===t) u.making=null;},
      function(){if(u.making===t) u.making=null;});
  }
