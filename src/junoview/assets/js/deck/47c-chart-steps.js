/* 47c-chart-steps.js: a chart that turns into other charts, a click at a
   time, and what the steps of an equation, a shape and a text box have in
   common with a chart's.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- A chart's steps ----
     `a.states` is what a chart turns into on its clicks, in order, once it
     has arrived (and once its series have, when they come one at a time).
     An entry holds only what is different from the chart before it:

       {ct:'line'}                   the same numbers as a line
       {title:'By region', cats:[...], series:[...]}
       {series:[{name:'2023'}, {name:'2024', color:'#e07a9a', own:1}]}

     so a number corrected in the first chart, or read again from its table,
     is right in all of them. A key that is null is one this step does
     without. A series with no `ys` has the numbers, error bars and band of
     the series of its name in the chart before.

     Five keys more say how a step comes: `dur`, the seconds the change
     takes (1); `after`, that it comes by itself, that many seconds after
     the one before (animAfterSec); `on`, that it runs straight on from the
     one before, in the same click; `at`, the build order it comes on, once
     something else comes between two of them (stepSplit, 15); and `first`,
     on the first of them, that the chart arrives as it. A run of `on` is
     an animation: a curve that builds up, a year that counts. With `first`
     the chart itself is never shown: it is the numbers the steps were made
     from (47e-chart-code.js), for its table to refresh and its code to run
     on again.

     Whatever draws a chart is given an ordinary one (chsAt). How one turns
     into the next is 47d-chart-morph.js; steps written as code,
     47e-chart-code.js; and what a pane shows of them, 47n-steps-box.js.

     An equation, a shape and a text box have steps in the same words, of
     other keys (47f-item-steps.js). What asks how many there are, which is
     on the screen or what one says asks it here, for all of them. */
  var CHS_KEYS=('ct cats series title xlab ylab y2lab ylog xlog ymin ymax '
    +'y2min y2max xmin xmax stack labels leg legpos bins binw hole rev mean '
    +'wfc').split(' ');
  var CHS_NUMS=['ys','err','band','tot'];
  function chsOf(a){
    return a&&Array.isArray(a.states)&&(a.k==='chart'||stpHas(a))
      ?a.states:[];}
  /* what a step of it may change */
  function chsKeys(a){return a.k==='chart'?CHS_KEYS:STP_KEYS;}
  /* PURE. Are two values the same, whatever order their keys are in */
  function chsSame(x,y){
    if(x==null||y==null) return x==null&&y==null;
    if(typeof x!=='object'||typeof y!=='object') return x===y;
    var a=Object.keys(x),b=Object.keys(y);
    return Array.isArray(x)===Array.isArray(y)
      &&(!Array.isArray(x)||x.length===y.length)
      &&a.concat(b).every(function(k){return chsSame(x[k],y[k]);});
  }
  /* PURE. A chart's series by name, but not a name two of them have */
  function chsByName(list){
    var out={},had={};
    (list||[]).forEach(function(se){
      var n=se&&se.name?'$'+se.name:'';
      if(!n) return;
      if(had[n]) delete out[n]; else{had[n]=1;out[n]=se;}
    });
    return out;
  }
  /* PURE. A step's series, those with no numbers given the ones they had.
     One whose series has gone goes with it. */
  function chsSeries(was,list){
    var by=chsByName(was);
    return list.map(function(se){
      if(!se||se.ys) return se;
      var w=by['$'+se.name];
      if(!w) return null;
      var o=Object.assign({},se);
      CHS_NUMS.forEach(function(k){if(w[k]!=null) o[k]=w[k];});
      return o;
    }).filter(Boolean);
  }
  /* PURE. The chart after `k` of its steps; 0 is the chart itself */
  function chsAt(a,k){
    if(a&&a.k!=='chart') return stpAt(a,k);
    var st=chsOf(a);
    k=Math.min(k|0,st.length);
    if(!(k>0)) return a;
    var v=Object.assign({},a);
    st.slice(0,k).forEach(function(d){
      if(d&&typeof d==='object') CHS_KEYS.forEach(function(q){
        if(!(q in d)) return;
        if(d[q]==null) delete v[q];
        else if(q!=='series') v[q]=d[q];
        else if(Array.isArray(d[q])) v[q]=chsSeries(v.series,d[q]);
      });
    });
    return v;
  }
  /* PURE. What a step has to say to turn one chart into another */
  function chsDiff(was,now){
    var out={},chart=was.k==='chart',by=chart&&chsByName(was.series),
      mine=chart&&chsByName(now.series);
    chsKeys(was).forEach(function(k){
      if(chsSame(was[k],now[k])) return;
      if(now[k]==null){out[k]=null;return;}
      out[k]=deep(now[k]);
      if(chart&&k==='series') out[k].forEach(function(se){
        var w=by['$'+se.name];
        if(w&&mine['$'+se.name]&&CHS_NUMS.every(function(q){
          return chsSame(w[q],se[q]);}))
          CHS_NUMS.forEach(function(q){delete se[q];});
      });
    });
    return out;
  }
  /* PURE. A step made to say `v`, coming as it did, in the same object */
  function chsStore(a,k,v){
    var st=a.states[k-1],d=chsDiff(chsAt(a,k-1),v);
    if(!st||typeof st!=='object') st=a.states[k-1]={};
    CHS_KEYS.forEach(function(q){delete st[q];});
    Object.assign(st,d);
  }
  function chsAll(a){
    var out=[chsAt(a,0)];
    chsOf(a).forEach(function(_,i){out.push(chsAt(a,i+1));});
    return out;
  }
  /* does the chart arrive as its first step? */
  function chsFirst(a){return chsOf(a).length&&(a.states[0]||{}).first?1:0;}
  /* the chart it arrives as, which is what a small picture of its slide has,
     and all there is of it where there are no clicks */
  function chsStart(a){return chsAt(a,chsFirst(a));}
  /* PURE. A chart made of these charts, in order; `how` is what says how
     each comes (the first just arrives), and `first` that it arrives as the
     second. A chart that has other numbers now is not its table's any
     more. */
  function chsPut(a,views,how,first){
    var keys=chsKeys(stpOff(a)),chart=a.k==='chart';
    function nums(c){
      return [c.cats,(c.series||[]).map(function(se){
        return [se.name,CHS_NUMS.map(function(k){return se[k];})];})];}
    if(chart&&a.ref&&!chsSame(nums(a),nums(views[0]))) delete a.ref;
    var all=views.map(function(v){
      var o={k:a.k};
      keys.forEach(function(k){if(v[k]!=null) o[k]=deep(v[k]);});
      return o;});
    keys.forEach(function(k){
      if(all[0][k]==null) delete a[k]; else a[k]=all[0][k];});
    a.states=all.slice(1).map(function(v,i){
      var o={},h=(how||[])[i+1]||{};
      Object.keys(h).forEach(function(q){
        if(keys.indexOf(q)<0&&q!=='first') o[q]=h[q];});
      if(i<(first?2:1)) delete o.on;
      if(first&&!i) o.first=1;
      return Object.assign(o,chsDiff(all[i],v));});
    if(!a.states.length) delete a.states;
  }
  /* A series given another name in one chart has it in every chart after,
     or their steps would lose its numbers */
  function chsRename(a,k,was,now){
    chsOf(a).slice(k).forEach(function(st){
      if(st&&Array.isArray(st.series)) st.series.forEach(function(se){
        if(se&&se.name===was) se.name=now;});});
  }
  /* ...and one that is new in it is in the charts after it too, as far as
     they have its numbers and not their own. `had`: the names it had. */
  function chsGrow(a,k,had){
    var add=(chsAt(a,k).series||[]).filter(function(se){
      return se&&se.name&&had.indexOf(se.name)<0;});
    if(add.length) chsOf(a).slice(k).every(function(st){
      if(!st||!Array.isArray(st.series)) return true;
      if(st.series.every(function(se){return se&&se.ys;})) return false;
      add.forEach(function(se){
        if(!st.series.some(function(x){return x&&x.name===se.name;}))
          st.series.push({name:se.name});});
      return true;
    });
  }
  /* PURE. The steps each click plays, by their place in `states` */
  function chsGroups(a){
    var out=[],from=chsFirst(a);
    chsOf(a).forEach(function(st,i){
      if(i<from) return;
      if(out.length&&st&&st.on) out[out.length-1].push(i);
      else out.push([i]);});
    return out;
  }
  function chsSecs(st){return mopNum(st&&st.dur,1,0.03,30);}
  function chsLong(a,g){                /* a click's, in seconds */
    return g.reduce(function(n,i){return n+chsSecs(chsOf(a)[i]);},0);}
  function chsMs(a,g){                  /* each of its steps', in ms */
    return g.map(function(i){
      return Math.round(chsSecs(chsOf(a)[i])*1000);});}
  /* A board and a logbook have no clicks. A chart carried there from a
     slide is the chart it arrives as. */
  function chsOk(){
    return !(typeof presKind==='function'&&presKind(pres));}
  function chsClicks(a){
    return chsOf(a).length&&chsOk()?chsGroups(a).length:0;}
  /* the clicks its series take first, one each */
  function chsLead(a){
    return a.k==='chart'&&a.anim&&a.anim.by==='series'&&!chsFirst(a)
      ?chartSeriesCount(a):0;}
  /* the stop each of its clicks is on (flipPlan); none of what has none */
  function chsStops(s,a,plan){
    return (plan||flipPlan(s)).turns[(s.annots||[]).indexOf(a)]||[];}
  /* how many of its clicks have been, after `rc` of the slide's */
  function chsTaken(s,a,rc){
    return chsStops(s,a).filter(function(sp){
      return sp!=null&&sp<rc;}).length;
  }
  function chsAfterClick(a,n){          /* the chart n clicks leave it at */
    var g=chsGroups(a)[n-1];
    return g?g[g.length-1]+1:chsFirst(a);
  }
  /* Which chart is on the screen, for chsAt. A page that shows the slide
     whole has the last; a small picture of the slide in the editor, the one
     it arrives as. */
  function chsNow(s,a,layer){
    if(printAll) return chsAfterClick(a,chsClicks(a));
    if(mode==='view') return chsAfterClick(a,chsTaken(s,a,revealCount));
    return !layer||(stage&&stage.contains(layer))?chsCur(a):chsFirst(a);
  }
  /* the wait of a step that comes by itself, at `stop` (autoAfter) */
  function chsAfter(s,stop,plan){
    var out=0;
    (s.annots||[]).forEach(function(a){
      if(!a||a.hide||!a.states) return;
      var g=chsGroups(a)[chsStops(s,a,plan).indexOf(stop)];
      if(g) out=Math.max(out,animAfterSec((chsOf(a)[g[0]]||{}).after));
    });
    return out;
  }
  /* what a step does, in a few words: for its number, and for the lists of
     what happens on a click */
  function chsSay(a,k){
    if(k===chsFirst(a)) return 'At the start';
    if(a.k!=='chart') return k?stpSay(a,k)
      :'What the steps are made from. Not shown when presenting';
    if(!k) return 'The numbers the steps are made from. Not shown when presenting';
    var x=chsAt(a,k-1),y=chsAt(a,k),d=chsDiff(x,y);
    if(chartKindKey(x)!==chartKindKey(y))
      return 'Turns into: '+chartKindName(y).toLowerCase();
    if(d.title) return '\u201c'+String(d.title).replace(/\s+/g,' ')
      .slice(0,40)+'\u201d';
    if((d.series||[]).some(function(se){return se.ys;})||d.cats)
      return 'New numbers';
    return Object.keys(d).length?'A new look':'No change yet';
  }

  /* ---- The step on the slide ----
     The editor shows one of a chart's steps, and everything that changes a
     chart there changes that one: the Chart pane, its numbers, the
     right-click menu. Which one is kept by the chart's own name while the
     deck is open, and is never saved. With the story on a click, it is the
     chart that click shows. (An equation or a shape is that step while it
     is on the slide, and everything changes it itself: stpWear.) */
  var chsOn={},chsViews=new WeakMap(),chsFrom=new WeakMap();
  function chsCur(a){
    if(!chsOf(a).length||!chsOk()) return chsFirst(a);
    if(typeof storyAt==='number')
      return chsAfterClick(a,chsTaken(pres.slides[cur],a,storyAt));
    var k=chsOn[a.oid];
    return Math.min(k==null?chsFirst(a):k,chsOf(a).length);
  }
  /* the step a copy shows: what it was copied from was at step k */
  function chsLike(s,i,k){
    var a=s.annots[i];
    if(!k||!chsOf(a).length) return;
    ensureOids(s);
    chsOn[a.oid]=k;
  }
  /* The chart those change: itself, or at a later step (`k`; without it, the
     one on the slide) one that is what it has become, put back as that step
     by chsWrite. The same object each time it is asked for, so that a
     control that kept it is not writing over what another has changed
     since. */
  function chsView(a,k){
    if(k==null) k=chsCur(a);
    if(!k) return a;
    var mine=chsViews.get(a);
    if(!mine) chsViews.set(a,mine={});
    var now=chsAt(a,k),v=mine[k]||(mine[k]={});
    chsFrom.set(v,{a:a,k:k});
    var kept=CHS_KEYS.every(function(q){return chsSame(v[q],now[q]);});
    Object.keys(v).forEach(function(q){if(!(q in now)) delete v[q];});
    Object.keys(now).forEach(function(q){
      if(CHS_KEYS.indexOf(q)<0) v[q]=now[q];
      else if(!kept) v[q]=deep(now[q]);});
    return v;
  }
  function chsWrite(v){
    var f=chsFrom.get(v);
    if(f&&chsOf(f.a).length>=f.k) chsStore(f.a,f.k,v);
  }
  /* the chart a view is of, and which of its steps */
  function chsOwn(v){return (chsFrom.get(v)||{a:v}).a;}
  function chsStepOf(v){return (chsFrom.get(v)||{k:0}).k;}

  /* ---- Playing them ---- */
  /* The change that steps `g` make, played over the last of them, which
     `el` holds, or is, already. `at`: how far into it, milliseconds. */
  function chsRun(el,s,a,g,at){
    if(!el||at>=chsLong(a,g)*1000) return null;
    var ms=chsMs(a,g),ks=chsFroms(g);
    if(a.k!=='chart') return stpRun(el,s,a,ks,ms,at);
    var last=el.querySelector('.an-chartsvg:not([data-morph])');
    if(!last) return null;
    /* made when they are needed: a run can be a hundred of them */
    var svgs=ks.map(function(k){
      return function(){return chartSvg(chsAt(a,k),s);};});
    try{return chartMorph(el,svgs.concat(last),ms,at,chartTween);}
    catch(e){return null;}
  }
  /* what each of the steps `g` starts from, for chsAt */
  function chsFroms(g){
    return [g[0]].concat(g.slice(0,-1).map(function(i){return i+1;}));}
  function chsId(a,i,n){return 'cs:'+mopId(a,i,n);}
  /* Before a slide is drawn (mopBegin, which this is part of): the change
     this click starts, and those a step back has taken away. With the
     animations off a chart still changes, at once: its steps are what is
     being shown, as a flip book's pages are. */
  function chsBegin(s,ctx,rc,go,now,plan){
    (s.annots||[]).forEach(function(a,i){
      var ts=a&&a.states&&!a.hide?chsStops(s,a,plan):[];
      if(ts.length) chsGroups(a).forEach(function(g,n){
        var sp=ts[n],id=chsId(a,i,n);
        if(sp==null||sp>=rc){delete ctx.on[id];return;}
        if(!go||talkNoBuilds||sp!==rc-1||sp<ctx.rc) return;
        ctx.on[id]=now;
        cascTail=Math.max(cascTail,chsLong(a,g));
      });
    });
  }
  /* one just drawn at its k-th step: the change into it, if that is going
     on */
  function chsPlay(ctx,s,a,i,el,k){
    if(ctx) chsGroups(a).forEach(function(g,n){
      var t0=ctx.on[chsId(a,i,n)];
      if(t0!=null&&g[g.length-1]===k-1)
        chsRun(el,s,a,g,performance.now()-t0);});
  }
  /* the change object `i` is going through, {g: its steps, t0: when it
     began}, or null */
  function chsGoing(ctx,a,i){
    var on=null;
    if(chsClicks(a)) chsGroups(a).forEach(function(g,n){
      var t0=ctx.on[chsId(a,i,n)];
      if(t0!=null&&performance.now()-t0<chsLong(a,g)*1000) on={g:g,t0:t0};});
    return on;
  }
  /* the presenter's picture of the slide (mopCopy) */
  function chsCopy(root,s){
    (s.annots||[]).forEach(function(a,i){
      if(chsClicks(a)) chsPlay(mopLive,s,a,i,root.querySelector(
        '.an-item[data-idx="'+i+'"]'),chsNow(s,a));});
    mkGoOn(root,s,mopLive);
  }
  /* A frame of an exported page (mopMark): the drawings a chart goes
     through on the click the frame is for, kept with it, and how long each
     change takes */
  function chsMark(page,s,k,plan){
    (s.annots||[]).forEach(function(a,i){
      if(!a||a.hide||!a.states) return;
      var g=chsGroups(a)[chsStops(s,a,plan).indexOf(k-1)];
      var el=g&&page.querySelector('.an-item[data-idx="'+i+'"]');
      if(!el) return;
      var ms=chsMs(a,g);
      mkMark(page,s,i,g);
      if(a.k!=='chart'){stpMark(el,s,a,chsFroms(g),ms);return;}
      var t=document.createElement('template');
      chsFroms(g).forEach(function(j){
        t.content.appendChild(chartSvg(chsAt(a,j),s));});
      el.appendChild(t);
      el.setAttribute('data-jv-c',JSON.stringify(ms));
    });
  }
  /* ...and one shown on the scrolling page (mopFrame), in seconds */
  function chsFrame(root){
    var most=0;
    $$('[data-jv-c],[data-jv-m]',root).forEach(function(el){
      try{
        var c=el.getAttribute('data-jv-c'),
          ms=JSON.parse(c||el.getAttribute('data-jv-m')),
          was=[].slice.call(el.querySelector('template').content.children);
        if(c) chartMorph(el,was.concat(el.querySelector('.an-chartsvg')),ms,
          0,chartTween);
        else itemMorph(el,was,ms,0,itemTween);
        most=Math.max(most,ms.reduce(function(a,b){return a+b;},0)/1000);
      }catch(e){}
    });
    mkFrame(root);
    return most;
  }
  /* PowerPoint has nothing that turns one chart into another. It gets each
     as a chart of its own, the one before leaving on the click that brings
     the next; a run's last is the one it gets. `clk`: the slide has its
     clicks there. */
  function chsPptx(a,s,look,note,clk){
    var plan=flipPlan(s),n=chsClicks(a),ts=chsStops(s,a,plan);
    if(!n||!clk||!ts.length)
      return [chartSpecItem(chsAt(a,chsAfterClick(a,n)),look,note)];
    note.steps=(note.steps|0)+n;
    var out=[];
    for(var k=0;k<=n;k++){
      var it=chartSpecItem(chsAt(a,chsAfterClick(a,k)),look,note);
      if(k){
        it.cwIn=ts[k-1];
        it.cwAfter=autoAfter(s,ts[k-1]);
      }
      if(k<n) it.cwOut=ts[k];
      out.push(it);
    }
    return out;
  }

  /* ---- The tile on the Animation tab ----
     Always there; while nothing that can have steps is selected it says what
     to select. Pressed again, the pane goes. A chart's steps are at the top
     of the Chart pane, and any other object's in the Steps pane (47h). */
  function chsNoun(a){           /* what it is called in the panes */
    return a.k==='chart'?'chart':isMaths(a)?'equation':isShp(a)?'shape'
      :'text box';}
  /* the one object they would be of */
  function chsSel(t){
    return t&&t.idxs.length===1&&chsOk()&&(t.a.k==='chart'||stpHas(t.a))
      ?t.a:null;}
  function chsPane(a,on){
    if(a&&a.k!=='chart') stpPaneShow(on);
    else showChartPane(on,on?'steps':'');}
  function chsSync(t){
    var b=$('#anim-steps'),a=chsSel(t); if(!b) return;
    b.disabled=!a;
    b.title=a?'Make this '+chsNoun(a)+' turn into something else on a click'
      :!chsOk()?'There are no clicks here'
      :t&&t.idxs.length>1?'Select one object first'
      :'Select a chart, equation, shape or text box first';
  }
  function chsBoot(){
    var b=$('#anim-steps'),c=$('#stppane-close');
    if(b) b.addEventListener('click',function(e){
      e.stopPropagation();
      var a=chsSel(mopSel()),chart=!a||a.k==='chart',
        p=$(chart?'#chartpane':'#stppane');
      chsPane(a,!p||p.hidden||chart&&chartTab!=='steps');
    });
    if(c) c.addEventListener('click',function(){stpPaneShow(false);});
    ['chartpane','cdmpane','stppane'].forEach(function(id){
      var p=$('#'+id);
      p.addEventListener('mousedown',function(e){
        if(!e.button&&e.target.closest('button')) chsHeld=chsHeld||[];},true);
      /* what the button does may draw them */
      p.addEventListener('click',function(){chsHeld=null;},true);
    });
    /* taking hold of something on the slide ends the playing */
    stage.addEventListener('mousedown',function(e){
      if(!e.button) chsHeld=chsHeld||[];
      mopPreviewStop();chsEnd();
    },true);
    window.addEventListener('mouseup',chsLetGo,true);
    window.addEventListener('dragend',chsLetGo,true);
    window.addEventListener('blur',chsLetGo);
  }

  /* ---- While the button is held down ----
     The press may be what ends some typing, and that draws the slide and
     these panes again; so does each step while they play. A button has to be
     there still when it is let go, so what would draw a pane waits until the
     click is over. In the same way it waits while the keyboard goes from a
     line that was typed in to whatever it goes to (stpField). And what is
     being dragged on the slide has to stay there: what some code answers
     waits too (chsThen), but for a slider's, which is being dragged for the
     answer. */
  var chsHeld=null;              /* what waits, while something is held */
  function chsWaits(fn){
    if(chsHeld&&chsHeld.indexOf(fn)<0) chsHeld.push(fn);
    return !!chsHeld;
  }
  function chsLetGo(){
    var list=chsHeld;
    if(list) setTimeout(function(){
      if(chsHeld===list) chsHeld=null;
      list.forEach(function(fn){fn();});},0);
  }
  function chsThen(fn,now){      /* fn(v), once nothing is held */
    return function(v){
      (function go(){if(now||!chsWaits(go)) fn(v);})();};
  }

  /* ---- What is done to them in the pane ----
     (its box is 47n). What is changed there or on the slide is the step
     that is lit. */
  var chsPlayT=0;
  function chsIdx(a){
    return ((pres.slides[cur]||{}).annots||[]).indexOf(a);}
  /* is it the one that is selected? */
  function chsPicked(a){
    return typeof selAnnot==='number'&&chsIdx(a)===selAnnot;}
  function chsEl(a){
    return stage&&stage.querySelector('.annot-layer .an-item[data-idx="'
      +chsIdx(a)+'"]');
  }
  /* the step of this chart whose numbers are being typed, or -1: their
     pop-up goes when the chart moves on, and another chart's stays */
  function chsTyped(a){
    var p=$('#chart-data');return p?p._stepOf(a):-1;}
  /* put step k on the slide. Where the story is on a click, it moves to
     the click that shows it, or lets go of the slide if none does. */
  function chsGoTo(a,k){
    if(chsTyped(a)>=0) chartDlgClose();
    chsOn[a.oid]=k;
    if(typeof storyAt==='number'){
      var at=null,ts=chsStops(pres.slides[cur],a);
      for(var n=0;n<=ts.length&&ts.length;n++)
        if(chsAfterClick(a,n)===k) at=n?ts[n-1]+1:ts[0];
      setStoryAt(at);
    } else renderSlide();
  }
  /* steps g[0] to its last, played on the slide; how long, in seconds */
  function chsShow(a,g){
    var s=pres.slides[cur],el=chsEl(a),was=el&&mkSpots(el.parentNode,s);
    chsGoTo(a,g[g.length-1]+1);
    el=chsEl(a);
    if(chsRun(el,s,a,g,0)&&was)
      mkMoves(el.parentNode,s,chsIdx(a),was,g).forEach(function(q){
        mkGo(q[1],q[2],q[3],0,chsIdx(a));});
    if(el&&a.stp) mopFollow(el.parentNode,s);   /* what is tied to it */
    return chsLong(a,g);
  }
  function chsHalt(){
    if(!chsPlayT) return;
    clearTimeout(chsPlayT);chsPlayT=0;
  }
  /* the playing is over, and the button says so: at an edit (markDirty), or
     when something on the slide is taken hold of */
  function chsEnd(){
    if(chsPlayT){chsHalt();chsRedraw();}
  }
  /* every step in turn, as the show has them but with no click to wait
     for */
  function chsPlayAll(a){
    var s=pres.slides[cur],n=0;
    chsHalt();
    function mine(){
      return mode==='edit'&&pres.slides[cur]===s&&chsPicked(a)
        &&n<chsClicks(a);}
    function next(){
      chsPlayT=0;
      if(!mine()){chsRedraw();return;}
      var secs=chsShow(a,chsGroups(a)[n++]);
      chsPlayT=setTimeout(next,(secs+0.6)*1000);
      chsRedraw();
    }
    chsGoTo(a,chsFirst(a));
    chsPlayT=setTimeout(next,600);
    chsRedraw();
  }
  /* the panes again, whatever is being typed in the rest of them */
  function chsRedraw(){
    if(chsWaits(chsRedraw)) return;
    stpPaneSync();chartPaneSync(true);
  }
  /* ---- The click each comes on ----
     `fn` makes other steps of an object. Each then has a click: the one it
     had, and a new one a click of its own, after the step before it and the
     marks, focuses and moves that step has, which come before the object is
     something else again. While `fn` runs, a step's `at` is the click it
     was on. */
  function chsKeep(s,a,fn){
    var i=((s&&s.annots)||[]).indexOf(a),had=chsClicks(a),at=[],from=-1,
      put={},seen={},ks,was=i>=0&&chsOk()&&!a.hide&&(had||a.anim)
        ?timelineAll(s).tl:null;
    if(was) was=was.map(function(c,k){return c.filter(function(x){
      if(x.i===i&&x.k==='in') from=k;
      if(x.i===i&&x.k==='step') at[x.j]=k;
      return !(x.i===i&&x.k==='step');});});
    if(!was||at.length!==had){fn();return;}
    chsGroups(a).forEach(function(g,n){g.forEach(function(q){
      if(chsOf(a)[q]) chsOf(a)[q].at=at[n];});});
    fn();
    ks=chsGroups(a).map(function(g){return (chsOf(a)[g[0]]||{}).at;});
    at=ks.filter(function(k){return k!=null;})
      .sort(function(x,y){return x-y;});
    /* with nothing on it but what is about this object */
    function about(c){
      return !!c&&c.length>0&&c.every(function(x){
        var h=x.i===i?null:mkOf(s.annots[x.i])&&mkHosts(s,s.annots[x.i]);
        return h?h.length===1&&h[0]===i:x.i===i&&/^(focus|path)$/.test(x.k);
      });
    }
    ks.forEach(function(k,n){
      var me={i:i,k:'step',j:n},own;
      if(k!=null){k=at.shift();own=seen[k];}
      else{
        own=true;k=from;
        if(k<0&&!n) k=at.length?at[0]-1:was.length-1;
        else while(about(was[k+1])) k++;
      }
      if(own) (put[k]||(put[k]=[])).push([me]); else was[k].push(me);
      seen[k]=true;from=k;
    });
    timelineWrite(s,(put[-1]||[]).concat(was.reduce(function(l,c,k){
      return l.concat([c],put[k]||[]);},[])).filter(function(c){
        return c.length;}));
  }
  /* Something that was put on the objects at `list`, on the slide's last
     click (the claims that `mine` says), comes before they turn into the
     step after the one that is lit, and before the first of them leaves: it
     is about what they are now. */
  function chsBefore(s,list,mine){
    var tl=timelineAll(s).tl,to=-1,me=[],any=false;
    list.forEach(function(i){
      var a=s.annots[i],k,n=-1;
      if(a&&animOut(a)!=null) tl.forEach(function(c,q){c.forEach(function(x){
        if(x.i===i&&x.k==='out'&&(to<0||q<to)) {to=q;any=true;}});});
      if(!a||!a.states||!chsClicks(a)) return;
      any=true;k=chsCur(a);
      chsGroups(a).forEach(function(g,q){if(n<0&&g[0]>=k) n=q;});
      tl.forEach(function(c,q){c.forEach(function(x){
        if(n>=0&&x.i===i&&x.k==='step'&&x.j===n&&(to<0||q<to)) to=q;});});
    });
    if(!any) return;
    tl=tl.map(function(c){return c.filter(function(x){
      var is=mine(x);
      if(is) me.push(x);
      return !is;});});
    if(!me.length) return;
    if(to<0) tl.push(me); else tl.splice(to,0,me);
    timelineWrite(s,tl.filter(function(c){return c.length;}));
  }
  /* a change to the steps themselves, and to where the slide stands.
     `waits`: the steps that come another time after the click before them
     now, which all that is on their click does (stopAfterSet) */
  function chsEdit(a,k,fn,waits){
    var s=pres.slides[cur];
    chsHalt();if(chsTyped(a)>=0) chartDlgClose();
    stpOff(a);
    chsKeep(s,a,fn);
    (waits||[]).forEach(function(i){
      var st=chsOf(a)[i];
      if(st&&st.at!=null) stopAfterSet(s,st.at,animAfterSec(st.after));});
    chsOn[a.oid]=k;
    markDirty();renderSlide();renderFilm();
    if(typeof animRibbonSync==='function') animRibbonSync();
    if(typeof animPaneSync==='function') animPaneSync();
    chsRedraw();
  }
  /* Another step, after the k-th: the same as that one, until it is
     changed. `how` says how it comes. */
  function chsAdd(a,k,how){
    chsEdit(a,k+1,function(){
      if(!Array.isArray(a.states)) a.states=[];
      a.states.splice(k,0,how||{});});
    if(isMaths(a)) stpCaret(k+1,true);   /* its line, to be written */
  }
  /* ...one like the lit one, which comes as that does */
  function chsAgain(a){
    var k=chsCur(a),st=(k>chsFirst(a)&&chsOf(a)[k-1])||{},how={};
    ['dur','after','on'].forEach(function(q){
      if(st[q]!=null) how[q]=st[q];});
    chsAdd(a,k,how);
  }
  /* its row in the right-click menu, made by row(words, key, press, tip,
     icon) */
  function chsRow(a,row){
    if(!chsOk()) return;
    var n=chsOf(a).length,is=chsNoun(a);
    row(n?'Steps ('+chsNo(a,n)+')'
      :is==='text box'?'Turn into other words on a click\u2026'
        :'Turn into another '+is+' on a click\u2026','',function(){
        chsPane(a,true);
        if(!n) wpkOpen(pres.slides[cur],a);},
      'Change this '+is+' on a click','steps');
  }
  /* step k out, or in its neighbour's place */
  function chsTakeOut(a,k){
    var f=chsFirst(a);
    chsEdit(a,Math.max(f&&chsOf(a).length>1?1:0,k-1),function(){
      var v=chsAll(a),how=[null].concat(chsOf(a));
      v.splice(k,1);how.splice(k,1);
      chsPut(a,v,how,f);});
  }
  function chsSwap(a,k,to){
    var f=chsFirst(a);
    chsEdit(a,to,function(){
      var v=chsAll(a),how=[null].concat(chsOf(a));
      v.splice(to,0,v.splice(k,1)[0]);
      how.splice(to,0,how.splice(k,1)[0]);
      chsPut(a,v,how,f);});
  }
  /* what step i is called: counted from the one the chart arrives as */
  function chsNo(a,i){
    return i<chsFirst(a)?a.k==='chart'?'Numbers':'Original'
      :String(i+1-chsFirst(a));}
