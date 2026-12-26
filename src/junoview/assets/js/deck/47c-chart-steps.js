/* 47c-chart-steps.js: a chart that turns into other charts, a click at a
   time, and what an equation's and a shape's steps have in common with a
   chart's.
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

     Four keys more say how a step comes: `dur`, the seconds the change
     takes (1); `after`, that it comes by itself, that many seconds after
     the one before (animAfterSec); `on`, that it runs straight on from the
     one before, in the same click; and `first`, on the first of them, that
     the chart arrives as it. A run of `on` is an animation: a curve that
     builds up, a year that counts. With `first` the chart itself is never
     shown: it is the numbers the steps were made from (47e-chart-code.js),
     for its table to refresh and its code to run on again.

     Whatever draws a chart is given an ordinary one (chsAt). How one turns
     into the next is 47d-chart-morph.js; steps written as code,
     47e-chart-code.js.

     An equation and a shape have steps in the same words, of other keys
     (47f-item-steps.js). What asks how many there are, which is on the
     screen or what one says asks it here, for all of them. */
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
  /* PURE. A step made to say `v`, coming as it did. The entry stays the
     same object: the pane's boxes for how it comes hold on to it. */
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
  /* how many of its clicks have been, after `rc` of the slide's */
  function chsTaken(s,a,rc){
    var base=stepBase(s,a);
    return base==null?0:Math.max(0,Math.min(chsClicks(a),
      rc-base-chsLead(a)));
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
    (s.annots||[]).forEach(function(a,i){
      if(!a||a.hide||plan.base[i]==null||!chsClicks(a)) return;
      var g=chsGroups(a)[stop-plan.base[i]-chsLead(a)];
      if(g) out=Math.max(out,animAfterSec((chsOf(a)[g[0]]||{}).after));
    });
    return out;
  }
  /* what a step does, in a few words: for its number, and for the lists of
     what happens on a click */
  function chsSay(a,k){
    if(k===chsFirst(a)) return 'As it arrives';
    if(a.k!=='chart') return k?stpSay(a,k)
      :'What its steps are made from. The show does not have it';
    if(!k) return 'The numbers its steps are made from. The show does not '
      +'have it';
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
    var ms=g.map(function(i){return chsSecs(chsOf(a)[i])*1000;}),
      ks=chsFroms(g);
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
      if(!a||a.hide||plan.base[i]==null||!chsClicks(a)) return;
      chsGroups(a).forEach(function(g,n){
        var sp=plan.base[i]+chsLead(a)+n,id=chsId(a,i,n);
        if(sp>=rc){delete ctx.on[id];return;}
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
  /* the presenter's picture of the slide (mopCopy) */
  function chsCopy(root,s){
    (s.annots||[]).forEach(function(a,i){
      if(chsClicks(a)) chsPlay(mopLive,s,a,i,root.querySelector(
        '.an-item[data-idx="'+i+'"]'),chsNow(s,a));});
  }
  /* A frame of an exported page (mopMark): the drawings a chart goes
     through on the click the frame is for, kept with it, and how long each
     change takes */
  function chsMark(page,s,k,plan){
    (s.annots||[]).forEach(function(a,i){
      if(!a||a.hide||plan.base[i]==null||!chsClicks(a)) return;
      var g=chsGroups(a)[k-1-plan.base[i]-chsLead(a)];
      var el=g&&page.querySelector('.an-item[data-idx="'+i+'"]');
      if(!el) return;
      var ms=g.map(function(j){
        return Math.round(chsSecs(chsOf(a)[j])*1000);});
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
    return most;
  }
  /* PowerPoint has nothing that turns one chart into another. It gets each
     as a chart of its own, the one before leaving on the click that brings
     the next; a run's last is the one it gets. */
  function chsPptx(a,s,look,note){
    var plan=flipPlan(s),i=(s.annots||[]).indexOf(a),n=chsClicks(a);
    var base=plan.base[i];
    /* a page of a flip book has no clicks */
    if(!n||note.frame!=null||base==null)
      return [chartSpecItem(chsAt(a,chsAfterClick(a,n)),look,note)];
    note.steps=(note.steps|0)+n;
    base+=chsLead(a);
    var out=[];
    for(var k=0;k<=n;k++){
      var it=chartSpecItem(chsAt(a,chsAfterClick(a,k)),look,note);
      if(k){
        it.cwIn=base+k-1;
        it.cwAfter=animAfterSec((chsOf(a)[chsGroups(a)[k-1][0]]||{}).after);
      }
      if(k<n) it.cwOut=base+k;
      out.push(it);
    }
    return out;
  }

  /* ---- The tile on the Animation tab ----
     There while something that can have steps is selected; pressed again,
     the pane goes. A chart's steps are in the Chart pane, an equation's
     and a shape's in the Steps pane (47h). */
  function chsNoun(a){           /* what it is called in the panes */
    return a.k==='chart'?'chart':isMaths(a)?'equation':isShp(a)?'shape'
      :'text';}
  var CHS_TILE={
    chart:['Chart steps','plots','another: another type, other numbers or '
      +'colours'],
    equation:['Equation steps','maths','its next line, the symbols both '
      +'have going from their old place to their new one'],
    shape:['Shape steps','shapes','another shape, or goes somewhere else, '
      +'or takes another size or colour'],
    text:['Text steps','text','other words, or goes somewhere else']};
  /* the one object they would be of */
  function chsSel(t){
    return t&&t.idxs.length===1&&chsOk()&&(t.a.k==='chart'||stpCan(t.a))
      ?t.a:null;}
  function chsPane(a,on){
    if(a&&a.k!=='chart') stpPaneShow(on); else showChartPane(on);}
  function chsSync(t){
    var b=$('#anim-steps'),a=chsSel(t); if(!b) return;
    b.hidden=!a;
    if(!a||b.dataset.of===chsNoun(a)) return;
    b.dataset.of=chsNoun(a);
    var w=CHS_TILE[chsNoun(a)];
    b.innerHTML=bic(w[1])+'<span>'+w[0]+'</span>';
    b.title='On a click, this '+chsNoun(a)+' turns into '+w[2];
  }
  function chsBoot(){
    var b=$('#anim-steps'),c=$('#stppane-close');
    if(b) b.addEventListener('click',function(e){
      e.stopPropagation();
      var a=chsSel(mopSel()),
        p=$(a&&a.k!=='chart'?'#stppane':'#chartpane');
      chsPane(a,!!(p&&p.hidden));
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
     waits too (chsThen). */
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
  function chsThen(fn){          /* fn(v), once nothing is held */
    return function(v){
      (function go(){if(!chsWaits(go)) fn(v);})();};
  }

  /* ---- The strip in the pane ----
     The steps as numbers, over everything else: what is under them is the
     step that is lit. Going on to the next one plays the change. */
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
      var s=pres.slides[cur],at=null,b=stepBase(s,a);
      for(var n=0;n<=chsClicks(a)&&b!=null;n++)
        if(chsAfterClick(a,n)===k) at=b+chsLead(a)+n;
      setStoryAt(at);
    } else renderSlide();
  }
  /* steps g[0] to its last, played on the slide; how long, in seconds */
  function chsShow(a,g){
    chsGoTo(a,g[g.length-1]+1);
    var el=chsEl(a),s=pres.slides[cur];
    chsRun(el,s,a,g,0);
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
  /* the pane again, and the keyboard where it was; and the numbers in the
     code pane */
  function chsRedraw(){
    if(chsWaits(chsRedraw)) return;
    ['chartpane','cdmpane','stppane'].forEach(function(id){
      var p=$('#'+id),at=p&&p.contains(document.activeElement)
        ?document.activeElement.getAttribute('data-ck'):null;
      if(id==='cdmpane') chcChips();
      else if(id==='stppane') stpPaneSync(true);
      else chartPaneSync(true);
      var el=at&&p.querySelector('[data-ck="'+at+'"]');
      if(el) el.focus();
    });
  }
  /* a change to the steps themselves, and to where the slide stands */
  function chsEdit(a,k,fn){
    chsHalt();if(chsTyped(a)>=0) chartDlgClose();
    stpOff(a);
    fn();
    chsOn[a.oid]=k;
    markDirty();renderSlide();renderFilm();
    if(typeof animRibbonSync==='function') animRibbonSync();
    if(typeof animPaneSync==='function') animPaneSync();
    chsRedraw();
  }
  function chsAdd(a){
    var k=chsCur(a);
    chsEdit(a,k+1,function(){
      if(!Array.isArray(a.states)) a.states=[];
      a.states.splice(k,0,{});});
    if(isMaths(a)) stpCaret(k+1,true);   /* its line, to be written */
  }
  /* its row in the right-click menu, made by row(words, key, press, tip,
     icon) */
  function chsRow(a,row){
    if(!chsOk()) return;
    var n=chsOf(a).length;
    row(n?'Its steps ('+chsNo(a,n)+')'
      :'Turn into another '+chsNoun(a)+' on a click','',function(){
        chsPane(a,true);
        if(!n) chsAdd(a);},
      'On a click, this '+chsNoun(a)+' turns into '+CHS_TILE[chsNoun(a)][2],
      'redo');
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
    return i<chsFirst(a)?a.k==='chart'?'Numbers':'Start'
      :String(i+1-chsFirst(a));}
  /* The steps as buttons in `r`, made by btn(row, words, on, press, tip,
     key), and Play. A long run in one click shows its two ends and what is
     beside the step on the slide. `all`: the only one there is too. */
  function chsChips(a,r,btn,from,all){
    var n=chsOf(a).length,k=chsCur(a),f=chsFirst(a),has={},gap=false;
    if(!n&&!all) return;
    has[0]=has[f]=1;
    chsGroups(a).forEach(function(g){
      g.forEach(function(j,at){
        if(g.length<7||!at||at===g.length-1||Math.abs(j+1-k)<2)
          has[j+1]=1;});});
    for(var i=from|0;i<=n;i++) (function(i){
      if(!has[i]){
        if(!gap) r.appendChild(document.createTextNode('\u2026'));
        gap=true;
        return;
      }
      gap=false;
      var tip=(i<f?'':'Step '+chsNo(a,i)+': ')+chsSay(a,i);
      var b=btn(r,chsNo(a,i),i===k,function(){
        chsHalt();
        if(i===k+1&&k>=f&&motionOK()) chsShow(a,[i-1]); else chsGoTo(a,i);
        chsRedraw();
      },tip,'chs-'+i);
      if(i>=f) b.setAttribute('aria-label',tip);
    })(i);
    var on=!!chsPlayT;
    if(chsClicks(a)) btn(r,on?'Stop':'Play',on,function(){
      if(on){chsHalt();chsRedraw();} else chsPlayAll(a);},
      on?'Stop here':'Play the steps one after another','chs-play');
  }
  function chsStrip(a,ui){
    if(!chsOk()) return;
    ui.lab('Steps');
    var r=ui.row();
    r.className+=' chs-row';
    chsChips(a,r,ui.btn);
    chsActs(a,ui,r);
    chsHow(a,cpKit(chsHowBox(r.parentNode),chartPaneWrite));
  }
  /* where the lit one is asked about, in either pane */
  function chsHowBox(host){
    var box=document.createElement('div');
    box.className='chs-how';
    host.appendChild(box);
    return box;
  }
  /* ...what can be done with all of them */
  function chsActs(a,ui,r){
    if(chsCur(a)>=chsFirst(a)) ui.btn(r,'Add a step',false,
      function(){chsAdd(a);},chsOf(a).length?'Another step, after this one'
        :'What this '+chsNoun(a)+' turns into on the next click','chs-add');
    if(a.gen||chsNoun(a)!=='text') ui.btn(r,a.gen?'Its code'
      :'Write them as code',false,chcOpen,
      a.gen?'The code these steps were made by'
        :'Say what it turns into in JavaScript or Python','chs-code');
  }
  /* what a kind is told: with no steps yet; at one that is no different
     from the one before it; and at any other */
  var CHS_TELL={
    chart:['Another chart type, other numbers or colours: on a click, this '
      +'chart turns into it.',
      'Give it another type, other numbers or colours below.'],
    equation:['Press Enter in its line to write the next one: on a click, '
      +'this equation turns into it.','Change its line above.'],
    shape:['Another shape, place, size or colour: on a click, this shape '
      +'turns into it.','Change it on the slide: its shape, its place, its '
      +'size or its colours.'],
    text:['Other words, or another place: on a click, this text turns into '
      +'it.','Change it on the slide.']};
  /* ...and what is asked of the one that is lit */
  function chsHow(a,ui){
    var n=chsOf(a).length,k=chsCur(a),f=chsFirst(a),tell=CHS_TELL[chsNoun(a)];
    if(a.gen&&n) ui.lab(chcStale(a)?chcStaleSays(a)
      :'Made by its code. What is changed here by hand lasts until the code '
      +'is run again.').className='np-lab cp-hint';
    if(!n){
      ui.lab(tell[0]).className='np-lab cp-hint';
      return;
    }
    if(k>f){
      var st=chsOf(a)[k-1]||{},w=st.on?'on':animAfterSec(st.after)?'by':'';
      ui.lab('Step '+chsNo(a,k)+' comes');
      var how=ui.row();
      function come(v){
        chsEdit(a,k,function(){
          delete st.on;delete st.after;
          if(v==='on') st.on=1;
          if(v==='by') st.after=1;
        });
      }
      ui.btn(how,'On a click',!w,function(){come('');},'','chs-c');
      ui.btn(how,'By itself',w==='by',function(){come('by');},
        'With no click, some seconds after the step before','chs-b');
      if(k>f+1) ui.btn(how,'Straight on',w==='on',function(){come('on');},
        'In the same click as the step before, without stopping','chs-o');
      var tm=ui.row();
      function secs(words,key,val,def,least){
        var l=document.createElement('label');l.className='cp-lim';
        l.appendChild(document.createTextNode(words));
        ui.num(l,val,String(def),words+', in seconds',function(_,v){
          if(v==null||v===def&&key==='dur') delete st[key];
          else st[key]=Math.max(least,Math.min(60,v));
          if(key==='after'&&!(st.after>0)) st.after=def;
        });
        l.appendChild(document.createTextNode('s'));
        tm.appendChild(l);
      }
      if(w==='by') secs('Waits','after',animAfterSec(st.after),1,0.1);
      secs('Takes','dur',st.dur,1,0.1);
    }
    if(k<f){
      ui.lab((a.k==='chart'?'The numbers its steps are made from.'
        :'What its code starts from.')+' The show starts at step 1.')
        .className='np-lab cp-hint';
      return;
    }
    var mv=ui.row();
    if(k>f) ui.btn(mv,'Earlier',false,function(){chsSwap(a,k,k-1);},
      'Change places with the step before','chs-up');
    if(k<n) ui.btn(mv,'Later',false,function(){chsSwap(a,k,k+1);},
      'Change places with the step after','chs-dn');
    ui.btn(mv,'Delete step '+chsNo(a,k),false,function(){chsTakeOut(a,k);},
      '','chs-del');
    ui.lab(k>f&&!Object.keys(chsDiff(chsAt(a,k-1),chsAt(a,k))).length
      ?'Step '+chsNo(a,k)+' is still the same as step '+chsNo(a,k-1)
        +'. '+tell[1]
      :a.k==='chart'?'Everything below is step '+chsNo(a,k)+' of '
        +chsNo(a,n)+'.'
      :'Step '+chsNo(a,k)+' of '+chsNo(a,n)+' is on the slide. What you '
        +'change there is this step'+(k<n?' and those after it.':'.'))
      .className='np-lab cp-hint';
  }
