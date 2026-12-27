/* 47n-steps-box.js: the steps of the selected object, in its pane: a small
   picture of each, how each comes, their sliders and their code.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- The steps, in a pane ----
     The same box for every kind of object: in the Steps tab of the Chart
     pane for a chart, and otherwise in the Steps pane (47h). It is made
     once for an object and then filled in, so that nothing goes from under
     the pointer or the caret. */
  var chsCodeOpen=false,         /* the code is open */
    chsDrag=false;               /* a slider is on its way */
  /* what a kind is told: what this is and what it does, with no steps yet,
     and what to do at a step that is no different from the one before it */
  var CHS_TELL={
    chart:['Turn into another chart','On a click: other numbers, another '
      +'type, other colours. Bars grow, change places and turn into lines '
      +'and slices.','Change its look: its type, its numbers or its '
      +'colours.'],
    equation:['Turn into the next line','On a click: what both lines have '
      +'goes from its old place to its new one. Press Enter in a line to '
      +'write the next.','Change its line above.'],
    shape:['Turn into another shape','On a click: another outline, another '
      +'place, size or colour.','Change it on the slide: its shape, its '
      +'place, its size or its colour.'],
    'text box':['Turn into other words','On a click. Words that are in both '
      +'go from their old place to their new one. It can go somewhere else '
      +'too.','Change it on the slide: its words, its place, its size or '
      +'its colour.']};
  function chsBox(host,a){
    var u=host._u,key=a.oid+'|'+chsNoun(a);
    if(!u||u.key!==key){
      if(u) chsBoxFlush(host);
      host.textContent='';
      u=host._u=chsBoxMake(host,a,key);
    }
    u.a=a;
    chsBoxFill(u,a);
  }
  /* what has been typed in it and not yet kept */
  function chsBoxFlush(host){
    var ta=host.querySelector('.scr-ta');
    if(ta&&ta.__jvFlush) ta.__jvFlush();
    $$('.stp-tex',host).forEach(function(t){t._put(true);});
  }
  function chsBoxMake(host,a,key){
    var u={key:key,host:host,cards:[],eq:isMaths(a),
      slide:pres.slides[cur]};
    function put(tag,cls,text){
      return host.appendChild(mmdEl(tag,cls,text));}
    /* what it is called, and another in its place */
    var top=put('div','fpn-top');
    u.name=top.appendChild(mmdEl('span','fpn-name'));
    u.change=top.appendChild(chsKey(scrBtn('swap','Change\u2026','Pick '
      +'another way for it to change',function(){chsPick(u);}),'chs-pick2'));
    u.what=put('p','scr-note');
    /* nothing yet: two ways to begin */
    u.begin=put('div','scr-acts');
    u.begin.appendChild(chsKey(scrBtn('play','Pick a way\u2026','See what '
      +'it could turn into, each playing on this '+chsNoun(a),
      function(){chsPick(u);}),'chs-pick'));
    if(!u.eq) u.begin.appendChild(chsKey(scrBtn('plus','Add a step','What '
      +'it turns into on the next click, made by hand',function(){
        chsAdd(u.a,chsOf(u.a).length);}),'chs-add1'));
    var pl=u.playRow=put('div','fpn-play');
    u.play=pl.appendChild(chsKey(scrBtn('play','Play','',function(){
      if(chsPlayT){chsHalt();chsRedraw();} else chsPlayAll(u.a);}),
      'chs-play'));
    u.play.classList.add('fpn-go');
    u.long=pl.appendChild(mmdEl('span','chs-long'));
    u.stale=put('div','chs-stale');
    u.staleSays=u.stale.appendChild(mmdEl('p','scr-note'));
    u.stale.appendChild(chsKey(scrBtn('redo','Make them anew','Run the '
      +'code again on what is there now',function(){chsRunNow(u);}),
      'chs-anew'));
    u.bad=put('p','fpn-bad');
    u.bad.setAttribute('role','status');
    u.knobsH=put('div','cdm-h','Change it');
    u.knobs=put('div','kn-rows');
    u.knobSet=function(name,v,done){chsKnob(u,name,v,done);};
    u.byHand=put('p','scr-note','They have been changed by hand since the '
      +'code made them. A slider, or Run, makes them all anew.');
    u.listH=put('div','cdm-h','Steps');
    u.list=put('div',u.eq?'stp-lines':'chs-cards');
    u.list.setAttribute('role','group');
    u.list.setAttribute('aria-label','Steps');
    chsOneMake(put('div','chs-one'),u,a);
    u.acts=put('div','scr-acts');
    u.toCode=u.acts.appendChild(chsKey(scrBtn('code','Write them as code',
      'These steps as JavaScript or Python, to change and to add to',
      function(){chcSpellOut(u);}),'chs-code'));
    u.off=u.acts.appendChild(chsKey(scrBtn('trash','Take the steps off',
      'The '+chsNoun(a)+' stays, as it is by itself',function(){
        chsAllOff(u.a);}),'chs-off'));
    u.fold=chsKey(put('button','fpn-fold'),'chs-fold');
    u.fold.innerHTML='<span class="fpn-chev" aria-hidden="true"></span>'
      +'<span>Its code</span>';
    u.fold.addEventListener('click',function(){
      if(chsCodeOpen) chsBoxFlush(host);
      chsCodeOpen=!chsCodeOpen;
      chsRedraw();
      if(chsCodeOpen) u.fold.scrollIntoView();});
    u.codeBox=put('div','fpn-code');
    return u;
  }
  function chsKey(b,key){b.dataset.ck=key;return b;}
  function chsPick(u){
    chsBoxFlush(u.host);chsHalt();
    wpkOpen(pres.slides[cur],u.a);
  }
  function chsRunNow(u){
    chsBoxFlush(u.host);histSettle();
    chcRun(chcFor(pres.slides[cur],u.a));
  }

  /* ---- Filled in ---- */
  function chsBoxFill(u,a){
    var n=chsOf(a).length,gen=a.gen,g=gen&&wayOf(a),K=chcKind(a),
      clicks=chsClicks(a),s=pres.slides[cur];
    u.slide=s;
    u.name.textContent=!n&&!gen?CHS_TELL[chsNoun(a)][0]:chsCalled(a);
    var had=u.eq&&gen&&(chsOf(a)[0]||{}).first&&chsOf(a)[0].size;
    u.what.textContent=!n&&!gen?CHS_TELL[chsNoun(a)][1]
      :(g&&g[2]?g[4]+'.':'')+(had&&had<(stpBare(a).size||2.6)
        ?' It is smaller, for its longest line to fit the box. A wider box '
          +'has it larger.':'');
    u.what.hidden=!u.what.textContent;
    u.begin.hidden=n>0||!!gen;
    u.change.hidden=!n&&!gen;
    u.change.innerHTML=bic('swap')+' '+(g&&g[2]?'Change\u2026':'Pick a way\u2026');
    u.playRow.hidden=!clicks;
    var on=!!chsPlayT;
    if(u.playing!==on){
      u.playing=on;
      u.play.innerHTML=bic(on?'stop':'play')+' '+(on?'Stop':'Play');
      u.play.title=on?'Stop here':'Play the steps one after another, here on '
        +'the slide';
    }
    var secs=chsGroups(a).reduce(function(t,q){return t+chsLong(a,q);},0);
    u.long.textContent=clicks?chsCount(a)+', '+(+secs.toFixed(1))+' second'
      +(+secs.toFixed(1)===1?'':'s'):'';
    var old=chcStale(a);
    u.stale.hidden=!old;
    u.staleSays.textContent=old?chcStaleSays(a):'';
    /* the sliders of its code */
    var ks=gen?knobRows(u.knobs,gen.src,gen.lang==='python'?'python'
      :'javascript',u.knobSet):[];
    if(!gen){u.knobs.textContent='';u.knobs._knobs=null;}
    u.knobsH.hidden=u.knobs.hidden=!ks.length;
    u.listH.hidden=!n;
    u.list.hidden=!n&&!u.eq;
    if(u.eq) stpLines(u,a); else chsCards(u,a);
    if(!gen) u.byHand.hidden=true;
    chsPics(u,a);
    chsOneFill(u,a);
    u.acts.hidden=!n&&!gen;
    u.toCode.hidden=!!gen;
    chsCodeFill(u,a,g);
    chcPaintOut();
  }
  /* what its steps are called */
  function chsCalled(a){
    var g=a.gen&&wayOf(a);
    return g&&g[2]?g[1]:a.gen?'Your own code':'Steps made by hand';
  }
  /* what makes its clicks, in words */
  function chsCount(a){
    var gs=chsGroups(a),by=gs.filter(function(q){
      return animAfterSec((chsOf(a)[q[0]]||{}).after);}).length,
      n=gs.length-by;
    return !n?'By itself':n+' click'+(n>1?'s':'');
  }

  /* ---- A picture of each step ----
     What the pane shows of them, in order: {i} for one step, or {i, from,
     to} for a long run in one click, which is one picture and has a slider
     (chsOneFill). */
  function chsShown(a){
    var f=chsFirst(a),k=chsCur(a),out=f?[{i:0},{i:f}]:[{i:0}];
    chsGroups(a).forEach(function(g){
      if(g.length<7){g.forEach(function(j){out.push({i:j+1});});return;}
      var from=g[0]+1,to=g[g.length-1]+1;
      out.push({i:k>=from&&k<=to?k:to,from:from,to:to});});
    return out;
  }
  /* how step i comes, in a word or two */
  function chsComes(a,i){
    var st=chsOf(a)[i-1]||{},w=animAfterSec(st.after);
    return i<chsFirst(a)?'not shown':i===chsFirst(a)?'arrives'
      :st.on?'goes on':w?'after '+w+' s':'click';
  }
  function chsCardGo(u,e){
    var a=u.a,k=chsCur(a),i=e.to||e.i;
    chsBoxFlush(u.host);chsHalt();
    if((e.from||i)===k+1&&k>=chsFirst(a)&&motionOK())
      chsShow(a,chsOf(a).map(function(_,j){return j;}).slice(k,i));
    else chsGoTo(a,i);
    chsRedraw();
  }
  function chsCards(u,a){
    var list=chsShown(a),k=chsCur(a),n=chsOf(a).length;
    if(!n){u.list.textContent='';u.cards=[];u.picsOf='';return;}
    while(u.cards.length>list.length) u.cards.pop().el.remove();
    if(!u.addCard){
      u.addCard=chsKey(mmdEl('button','chs-card chs-more'),'chs-add');
      u.addCard.innerHTML='<span class="pic">'+bic('plus')+'</span>'
        +'<span class="chs-cap">Add a step</span>';
      u.addCard.title='Another step, after the last one';
      u.addCard.addEventListener('click',function(){
        chsAdd(u.a,chsOf(u.a).length);});
    }
    list.forEach(function(e,at){
      var c=u.cards[at];
      if(!c){
        c=u.cards[at]={el:mmdEl('button','chs-card')};
        c.pic=c.el.appendChild(mmdEl('span','pic'));
        c.cap=c.el.appendChild(mmdEl('span','chs-cap'));
        c.no=c.cap.appendChild(mmdEl('b'));
        c.how=c.cap.appendChild(mmdEl('span'));
        c.el.addEventListener('click',function(){chsCardGo(u,c.e);});
      }
      c.e=e;
      var lit=e.i===k||e.from<=k&&k<=e.to,first=e.from||e.i;
      chsKey(c.el,'chs-'+(e.to||e.i));
      c.el.classList.toggle('on',lit);
      c.el.classList.toggle('off',e.i<chsFirst(a));
      c.el.setAttribute('aria-pressed',String(lit));
      c.no.textContent=chsNo(a,first)+(e.to?'\u2013'+chsNo(a,e.to):'');
      c.how.textContent=first<chsFirst(a)?'':chsComes(a,first);
      c.el.title=(first<chsFirst(a)?'':'Step '+c.no.textContent+': ')
        +chsSay(a,e.to||e.i);
      c.el.setAttribute('aria-label',c.el.title);
      if(c.el.parentNode!==u.list) u.list.appendChild(c.el);
    });
    if(u.list.lastChild!==u.addCard) u.list.appendChild(u.addCard);
  }
  /* The pictures, a moment after the last change, and what is said of steps
     that are not what the code made. The pictures are cut alike, so that
     one that goes somewhere is seen to. */
  function chsPics(u,a){
    clearTimeout(u.picT);
    u.picT=setTimeout(function(){
      if(!u.list.isConnected||!u.list.clientWidth) return;
      u.byHand.hidden=!chcByHand(a);
      if(u.eq) return;
      var s=pres.slides[cur],look=[pageBgOf(s),chartPalette(),
          JSON.stringify((pres&&pres.tokens)||{}),u.list.clientWidth],
        of=stpBare(a),is=u.cards.map(function(c){
          var v=Object.assign({},chsAt(of,c.e.i));
          delete v.states;delete v.gen;
          return JSON.stringify([v,look]);}),all=is.join();
      if(u.picsOf===all) return;
      u.list.style.setProperty('--fpk-page',pageBgOf(s)||'');
      var P=picMake(u.cards[0].pic,s,of);
      u.cards[0].is='';
      var reach=picReach(P,u.cards.map(function(c){return c.e.i;})),
        far=JSON.stringify(reach);
      u.cards.forEach(function(c,i){
        if(c.is===is[i]&&c.far===far) return;
        var p=i?picMake(c.pic,s,of):P;
        picFit(p,reach);picDraw(p,c.e.i);
        c.is=is[i];c.far=far;
      });
      u.picsOf=all;
    },60);
  }

  /* ---- The step that is lit ----
     What it is, what can be done with it, and how it comes */
  function chsOneMake(box,u,a){
    u.one=box;
    var h=box.appendChild(mmdEl('div','chs-now'));
    u.oneNo=h.appendChild(mmdEl('b'));
    u.oneIs=h.appendChild(mmdEl('span'));
    u.run=box.appendChild(mmdEl('div','kn-rows'));
    var acts=u.oneActs=box.appendChild(mmdEl('div','scr-acts chs-acts'));
    function act(b,key){return acts.appendChild(chsKey(b,key));}
    u.up=act(scrBtn('prev','Earlier','Change places with the step before',
      function(){chsSwap(u.a,chsCur(u.a),chsCur(u.a)-1);}),'chs-up');
    u.dn=act(scrBtn('next','Later','Change places with the step after',
      function(){chsSwap(u.a,chsCur(u.a),chsCur(u.a)+1);}),'chs-dn');
    act(scrBtn('copy','Duplicate','Another like it, after it',
      function(){chsAgain(u.a);}),'chs-dup');
    u.del=act(scrBtn('trash','Delete','Take this step out',
      function(){chsTakeOut(u.a,chsCur(u.a));}),'chs-del');
    var how=u.how=box.appendChild(mmdEl('div','kn-rows'));
    u.start=fpnPick(how,'Starts',[['click','On click'],
      ['after','After previous']],function(v){
        chsCome(u.a,v==='after'?chsCur(u.a)>chsFirst(u.a)+1?0:1:null);});
    chsKey(how.lastElementChild.querySelector('select'),'chs-start');
    u.wait=knobRow(how,{name:'wait',kind:'number',label:'Seconds after it',
      lo:0,hi:10,step:0.1,value:0},function(v,done){
        if(done!==false) chsCome(u.a,v);});
    u.waitRow=how.lastElementChild;
    u.dur=knobRow(how,{name:'dur',kind:'number',label:'Seconds',lo:0.1,
      hi:10,step:0.1,value:1},function(v,done){
        if(done!==false) chsTakes(u.a,v);});
    u.like=chsKey(scrBtn('copy','All steps like this','Every step starts '
      +'this way and takes this many seconds',function(){chsAlike(u.a);}),
      'chs-all');
    var more=u.more=box.appendChild(mmdEl('div','scr-acts'));
    more.appendChild(u.like);
    if(a.k==='chart') more.appendChild(chsKey(scrBtn('style','Change its '
      +'look','The type, numbers, title, axes and colours it has in this '
      +'step',function(){showChartPane(true,'look');}),'chs-look'));
    if(isMaths(a)) more.appendChild(chsKey(scrBtn('maths','Equation editor',
      'Its symbols, fractions and brackets, for this step',function(){
        chsBoxFlush(u.host);
        window.SemDeckEquation(chsIdx(u.a));}),'stp-eq'));
    if(isShp(a)){
      var b=more.appendChild(chsKey(scrBtn('shapes','Another shape\u2026',
        'Every shape there is, for this step',function(){
          var m=mmdEl('div','sh-menu shape-menu');m.id='stp-shapes';
          shpGalleryFill(m,b);
          overlayMount(b,m);}),'stp-shape'));
      b.setAttribute('aria-haspopup','menu');
    }
    u.here=more.appendChild(chsKey(scrBtn('locate','Same place in every step',
      'Give every step the place and size of the one on the slide',
      function(){stpGather(u.a);}),'stp-here'));
    u.hint=box.appendChild(mmdEl('p','scr-note'));
  }
  function chsOneFill(u,a){
    var n=chsOf(a).length,k=chsCur(a),f=chsFirst(a),st=chsOf(a)[k-1]||{};
    u.one.hidden=!n;
    if(!n) return;
    u.oneNo.textContent=k<f?chsNo(a,k):'Step '+chsNo(a,k)+' of '+chsNo(a,n);
    u.oneIs.textContent=chsSay(a,k);
    /* where in a long run it is */
    var e=chsShown(a).filter(function(q){return q.from<=k&&k<=q.to;})[0],
      len=e?e.to-e.from+1:0;
    u.run.hidden=!e;
    if(e&&u.runLen!==len){
      u.run.textContent='';u.runLen=len;
      u.runAt=knobRow(u.run,{name:'at',kind:'number',label:'Picture, of '+len,
        lo:1,hi:len,step:1,value:1},function(v){
          chsHalt();chsGoTo(u.a,u.runFrom+Math.round(v)-1);chsRedraw();});
      $$('input',u.run).forEach(function(i){chsKey(i,'chs-at');});
    }
    if(e){u.runFrom=e.from;u.runAt(k-e.from+1);}
    u.oneActs.hidden=k<f;
    u.up.hidden=k<=f;u.dn.hidden=k<f||k>=n;
    u.del.hidden=k<f;
    /* how it comes */
    u.how.hidden=k<=f;
    var by=st.on||animAfterSec(st.after)>0;
    u.start(by?'after':'click');
    u.waitRow.hidden=!by;
    u.wait(st.on?0:animAfterSec(st.after)||0);
    u.dur(chsSecs(st));
    u.like.hidden=k<=f||n-f<2;
    var eq=u.more.querySelector('[data-ck="stp-eq"]'),
      sh=u.more.querySelector('[data-ck="stp-shape"]'),
      look=u.more.querySelector('[data-ck="chs-look"]');
    if(look) look.innerHTML=bic('style')+(k<f?' Change them'
      :' Change its look');
    if(eq) eq.hidden=k<f;
    if(sh) sh.hidden=k<f;
    u.here.hidden=a.k==='chart'||!stpPlaces(a);
    u.more.hidden=![].some.call(u.more.children,function(b){return !b.hidden;});
    var same=k>f&&!Object.keys(chsDiff(chsAt(a,k-1),chsAt(a,k))).length,
      by2='step '+chsNo(a,k)+(k<n?' and those after it':'');
    u.hint.textContent=k<f?chsBaseSays(a)
      :same?'It still looks like step '+chsNo(a,k-1)+'. '
        +CHS_TELL[chsNoun(a)][2]
      :a.k==='chart'?'':'What you change on the slide is '+by2+'.';
    u.hint.hidden=!u.hint.textContent;
  }
  /* of the object by itself, where it arrives as something else */
  function chsBaseSays(a){
    return a.k==='chart'?'What its code starts from, and the show does not '
        +'have. Change them, and make the steps anew.'
      :'What its code starts from. The show begins at step 1.';}
  /* In the Look tab of a chart with steps: which of them it is that is
     changed there, and a way to the others */
  function chsBar(host,a){
    var n=chsOf(a).length,k=chsCur(a),f=chsFirst(a),row; if(!n) return;
    function go(to,key,icon,words,tip){
      var b=row.appendChild(chsKey(scrBtn(icon,words,tip,function(){
        chsHalt();chsGoTo(a,to);chsRedraw();}),key));
      b.disabled=to<0||to>n;
    }
    row=host.appendChild(mmdEl('div','chs-bar'));
    go(k-1,'chb-up','prev','Back','The step before');
    row.appendChild(mmdEl('b','',k<f?chsNo(a,k)
      :'Step '+chsNo(a,k)+' of '+chsNo(a,n)));
    go(k+1,'chb-dn','next','Next','The step after');
    host.appendChild(mmdEl('p','np-lab cp-hint',k<f?chsBaseSays(a)
      :'What you change here is step '+chsNo(a,k)
        +(k<n?', and those after it.':'.')));
  }
  /* how the lit one comes: on a click (null), or so many seconds after the
     step before it; with none of them it goes straight on, in one click */
  function chsCome(a,w){
    var k=chsCur(a),st=chsOf(a)[k-1];
    if(!st) return;
    chsEdit(a,k,function(){chsComeIn(a,k,w);});
  }
  function chsComeIn(a,k,w){
    var st=chsOf(a)[k-1];
    delete st.on;delete st.after;
    if(w==null) return;
    if(!(w>0)&&k>chsFirst(a)+1) st.on=1;
    else st.after=Math.max(0.1,Math.min(60,+w||0));
  }
  function chsTakes(a,v){
    var k=chsCur(a),st=chsOf(a)[k-1];
    if(!st) return;
    chsEdit(a,k,function(){
      if(v===1) delete st.dur; else st.dur=Math.max(0.1,Math.min(30,v));});
    if(motionOK()) chsShow(a,[k-1]);
  }
  /* every step as the lit one: its start and its seconds */
  function chsAlike(a){
    var k=chsCur(a),f=chsFirst(a),of=Object.assign({},chsOf(a)[k-1]);
    chsEdit(a,k,function(){
      chsOf(a).forEach(function(st,i){
        if(i<f) return;
        chsComeIn(a,i+1,of.on?0:animAfterSec(of.after)||null);
        if(of.dur==null) delete st.dur; else st.dur=of.dur;});});
    toast('Every step starts and goes like step '+chsNo(a,k));
  }
  /* ---- In the Animation panel ----
     Whether it turns into something, and the way to its own pane */
  function cfgSteps(host,a){
    var n=chsOf(a).length,row; if(!chsSel({idxs:selIdxs(),a:a})) return;
    cfgHead(host,'turns into something else');
    if(n) cfgNote(host,chsCalled(a)+'. '+chsCount(a)+'.');
    row=cfgRow(host,'cfg-acts');
    function act(say,tip,fn){
      var b=row.appendChild(mmdEl('button','anim-mini',say));
      b.type='button';b.title=tip;
      b.addEventListener('click',function(e){e.stopPropagation();fn();});
    }
    if(n){
      act('Play it here','Plays its steps on the slide',function(){
        chsPlayAll(a);});
      act('Change them','A picture of each step, their sliders and their '
        +'code',function(){chsPane(a,true);});
      act('Take them off','The '+chsNoun(a)+' stays, as it is by itself',
        function(){chsAllOff(a);animCfgSync();});
    } else act('Pick a way\u2026',CHS_TELL[chsNoun(a)][1],function(){
      chsPane(a,true);wpkOpen(pres.slides[cur],a);});
  }

  /* the object by itself again */
  function chsAllOff(a){
    chcStop();
    chsEdit(a,0,function(){delete a.states;delete a.gen;});
    toast('Its steps are off. Undo brings them back.');
  }

  /* ---- A slider of its code ----
     JavaScript follows it while it moves, at the step that is lit or one
     that shows it (chcMade); let go, it is one step of undo and plays.
     Python is run when it is let go. */
  function chsKnob(u,name,v,done){
    var a=u.a,gen=a.gen; if(!gen) return;
    if(!chsDrag){chsHalt();histSettle();chsDrag=true;}
    gen.src=knobSet(gen.src,gen.lang==='python'?'python':'javascript',name,v);
    if(done) chsDrag=false;
    if(done||gen.lang!=='python') chcRun(chcFor(pres.slides[cur],a),!done);
  }

  /* ---- Its code ---- */
  function chsCodeFill(u,a,g){
    var open=chsCodeOpen&&!!a.gen,pane=u.host.closest('.selpane');
    u.fold.hidden=!a.gen;
    u.fold.setAttribute('aria-expanded',String(open));
    u.codeBox.hidden=!open;
    if(pane&&pane.classList.contains('code')!==open){
      pane.classList.toggle('code',open);
      syncPaneDock();
    }
    if(!open){u.codeBox.textContent='';u.ta=null;return;}
    var lang=a.gen.lang==='python'?'python':'javascript';
    cdmLang=lang;
    if(!u.ta||u.taLang!==lang||u.ta.value!==a.gen.src
       &&u.ta!==document.activeElement) chsCodeMake(u,a,lang);
    u.reset.hidden=!g||knobsLike(a.gen.src,waySrc(g,lang),lang);
  }
  function chsCodeMake(u,a,lang){
    var w=chcFor(pres.slides[cur],a),K=chcKind(a),py=lang==='python';
    function flush(){chsBoxFlush(u.host);}
    u.codeBox.textContent='';u.taLang=lang;
    var bar=mmdEl('div','scr-acts');
    cdmLangs(bar,function(l){flush();chcLang(u.a,l);});
    bar.appendChild(mmdEl('span','deck-spring'));
    u.reset=scrBtn('reset','Put its code back','The code it came with, in '
      +'place of what is here',function(){
        flush();
        var now=chcFind(w),g=wayOf(now);
        chcTake(w,wayCode(g,lang,K.give(deep(stpBare(now)))),lang,g[0]);});
    bar.appendChild(u.reset);
    var run=scrBtn('play','Run','Run the code and play what the '+K.one
      +' turns into (Shift+Enter while typing in it)',function(){
      if(chcBusy(w)) chcStop(); else chsRunNow(u);});
    run.classList.add('scr-run');
    bar.appendChild(run);
    u.codeBox.appendChild(bar);
    var ed=scrTextarea({value:a.gen.src,lang:lang,
      label:'What it turns into, '+(py?'Python':'JavaScript')+' code',
      hint:K.hint[py?1:0],
      keep:function(v){
        var now=chcFind(w);
        if(now&&now.gen) now.gen.src=v;
        return !!(now&&now.gen);
      },
      key:function(e,box){
        cdmKey(e,box,function(){chsRunNow(u);},flush);}});
    u.ta=ed.querySelector('.scr-ta');
    /* Left, it may not be what the steps are of any more. It is told so
       too as the pane it is in is emptied, which is no time to draw one. */
    u.ta.addEventListener('change',function(){setTimeout(chsRedraw,0);});
    u.codeBox.appendChild(ed);
    var out=mmdEl('div','scr-out');
    out.setAttribute('role','status');
    u.codeBox.appendChild(out);
    var ref=mmdEl('p','cdm-ref');
    ref.innerHTML='<code>'+/steps\(\w+\)/.exec(K.hint[0])[0]+'</code> '
      +'returns the '+K.all+' it goes through: how it arrives, then one for '
      +'each click. A list inside the list plays through on one click. '+K.ref
      +' <code>seconds</code> is how long the change takes, and <code>after'
      +'</code> starts it by itself, so many seconds after the one before. A '
      +'value at the top with a comment such as <code>'+(py?'#':'//')
      +' 5 to 80, how high</code> is a slider above. What the code boxes '
      +'have made is there by name, and Python can read the data folder.';
    u.codeBox.appendChild(ref);
  }
  /* the other language: a way of the gallery is written in both, its sliders
     where they are, and so are steps that were written out and left as they
     are. Anything else stays as it was typed. */
  function chcLang(a,lang){
    var gen=a.gen; if(!gen||gen.lang===lang) return;
    var K=chcKind(a),g=wayIs(gen.src,gen.lang,K);
    histSettle();
    if(g) gen.src=knobsCarry(gen.src,gen.lang,waySrc(g,lang),lang);
    else if(gen.src===chcSpell(a,gen.lang)) gen.src=chcSpell(a,lang);
    gen.lang=cdmLang=lang;
    markDirty();chsRedraw();
  }
  /* what the last run said, when it was this object's: under its code, or
     under its name while the code is folded away and it went wrong */
  function chcPaintOut(){
    $$('.chs-box',deckEl).forEach(function(host){
      var u=host._u,J=chcJob;
      if(!u||!u.a||host.closest('.selpane').hidden) return;
      if(J&&J.w.oid!==u.a.oid) J=null;
      var folded=u.codeBox.hidden;
      u.bad.hidden=!J||!folded||(J.busy?J.lang!=='python':J.ok);
      u.bad.textContent=J&&J.t||'';
      u.bad.classList.toggle('busy',!!J&&J.busy);
      cdmShow(J&&(J.look&&(J.busy||J.ok))?null:J,u.codeBox);
    });
  }
