/* 56-story.js: the animation story strip above the stage.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- The animation story ----
     A strip above the stage with one picture per stop of the current
     slide (the start, then every click), each painted by the playback
     renderer itself at that stop, so it shows exactly what the room will
     see. Click one and the stage shows the slide at that stop and stays
     editable: what has not arrived yet is not there, what has already
     left is not there, a flip book is on that page, and a text box shows
     the bullets that are out. Move things, resize them, and the model
     changes as it always does; "Whole slide" puts the ordinary editor
     back. This is much easier for layers of things that come and go.
     Nothing is stored. The cursor is `storyAt` (clicks taken, like
     revealCount in the show); the renderer and the flip cursor read it
     only while editing. */
  var storyAt=null,storySlide=-1,storyPaint=false,storyT=null,storyObs=null;
  /* small, because the strip, the ribbon and the panel would otherwise
     leave the slide a third of the screen */
  var STORY_THUMB_W=128;
  var storyRevision=0,storyPainted=-1,storySource=null,storyDeck=null;
  function storyInvalidate(){
    storyRevision++;
    storySoon();
  }
  function storySelection(strip){
    $$('.story-stop',strip).forEach(function(card){
      var on=storyAt===+card.getAttribute('data-stop');
      card.classList.toggle('on',on);
      card.setAttribute('aria-pressed',String(on));
    });
    var whole=strip.querySelector('.story-whole');
    if(whole){whole.classList.toggle('on',storyAt==null);
      whole.setAttribute('aria-pressed',String(storyAt==null));}
    /* the card that is lit also says how to get back */
    $$('.story-stop',strip).forEach(function(card){
      var k=+card.getAttribute('data-stop');
      card.setAttribute('data-tip',storyAt===k
        ?'Click again for the whole slide':'');
    });
    var on=strip.querySelector('.story-stop.on');
    if(on&&on.scrollIntoView) on.scrollIntoView({block:'nearest',inline:'nearest'});
  }
  function storyPlan(s){
    return {steps:slideBuildSteps(s),plan:flipPlan(s)};
  }
  function storyCount(s){return storyPlan(s).plan.count||0;}
  /* what happens on click k (1-based): who arrives, who leaves, which
     book turns -- the caption under a thumbnail */
  function storyWhat(s,k){
    var sp0=storyPlan(s),steps=sp0.steps,plan=sp0.plan;
    var arr=[],leave=[],move=[],turn=[],plays=[],named={};
    function stopOf(st){var sp=plan.stop[st];return sp==null?st:sp;}
    /* a move is said by its name, once for all that make it, and so is
       what only points something out */
    function name(n,who){(named[n]=named[n]||[]).push(who);}
    function goes(p,a){
      if(p.k!=='code') move.push(annotLabel(a));
      else name(mopName(p),annotLabel(a));
    }
    (s.annots||[]).forEach(function(a,i){
      if(!a||a.hide) return;
      if(a.anim){
        var pst=pieceSteps(steps,a);
        if(pst.length>1){
          /* a piece is named by its own words, since its click may be
             nowhere near the rest of its box's */
          var words=textBy(a)?textPieces(a):[];
          pst.forEach(function(b,j){
            if(b==null||stopOf(b)!==k-1) return;
            arr.push(words[j]?('\u2022 '+words[j])
              :('panel '+(j+1)+' of '+annotLabel(a)));
          });
        } else {
          var st=steps.map[a.anim.order||0],by=cdmIn(a);
          if(st!=null&&stopOf(st)===k-1){
            if(by) goes(by,a);
            else if(mkOf(a)&&!a.name)
              name(mkDef(a.mk.f)[2],mkWhat(s,mkHosts(s,a),a.mk));
            else arr.push(annotLabel(a));}
        }
      }
      var o=animOut(a);
      if(o!=null){
        var st2=steps.map[o];
        if(st2!=null&&stopOf(st2)===k-1) leave.push(annotLabel(a));
      }
      if(typeof animPaths==='function') animPaths(a).forEach(function(q){
        var st4=steps.map[q.p.at];
        /* one that brings it in is its arrival, said above */
        if(st4!=null&&!q.p.in&&stopOf(st4)===k-1) goes(q.p,a);});
      animFocuses(a).forEach(function(q){
        var st3=steps.map[q.f.at];
        if(st3!=null&&stopOf(st3)===k-1)
          name(focusName(q.f),mkWhat(s,[i],q.f));});
    });
    steppersOn(s).forEach(function(p){
      var base=plan.base[p.i]; if(base==null) return;
      if(k-1>=base&&k-1<base+stopsFor(s,p.a)){
        var wk=p.a.k==='code'?cwOf(p.a)[k-1-base+(p.a.walk.f?1:0)]:null;
        if(isFilm(p.a)) plays.push(annotLabel(p.a)+' '
          +(flmSay(p.a,k-base)==='starts'?'starts':'goes on'));
        else if(!p.a.states||k-1<base+chsLead(p.a))
          arr.push(wk?cwSay(wk).toLowerCase()+' of '+annotLabel(p.a)
            :'next of '+annotLabel(p.a));
      }
    });
    /* one that turns into another changes (47c), and a book's page may have
       a click of its own */
    (s.annots||[]).forEach(function(a,i){
      if((plan.turns[i]||[]).indexOf(k-1)>=0) turn.push(annotLabel(a));
      if(flipSplit(a)&&(plan.syncStops[i]||[]).indexOf(k-1)>0)
        arr.push('next of '+annotLabel(a));});
    function say(list,verb){
      if(!list.length) return '';
      var head=list.slice(0,2).join(', ');
      if(list.length>2) head+=' +'+(list.length-2);
      return head+verb;
    }
    function verb(w,l){return ' '+w+(l.length===1?'s':'');}
    var out=[say(arr,verb('arrive',arr)),say(turn,verb('change',turn))]
      .concat(Object.keys(named).map(function(n){
        return n+': '+say(named[n],'');}))
      .concat([say(move,verb('move',move)),say(leave,verb('leave',leave)),
        plays.slice(0,2).join(', ')])
      .filter(Boolean).join(', ');
    return out||'nothing changes';
  }
  /* one picture of the slide at stop k, painted by the SHOW's renderer
     (mode view, revealCount k) into an off-screen 1280-wide page and
     scaled down. The keyframes are stripped: a thumbnail is a still. */
  /* `whole`: everything on the slide, as the ordinary editor has it (every
     build arrived and nothing gone: printAll, which is what an export
     reads), for the Whole slide card */
  function storyThumb(s,k,whole){
    var off=$('#story-paint');
    if(!off){
      off=document.createElement('div');off.id='story-paint';
      off.className='story-paint';
      document.body.appendChild(off);
    }
    var pg=pageOf(s),W=1280,H=Math.round(1280*pg.mm[1]/pg.mm[0]);
    var slideEl=document.createElement('div');
    slideEl.className='slide slide-blank story-slide';
    slideEl.style.width=W+'px';slideEl.style.height=H+'px';
    /* the page it is printed on (the slide's, its master's or the deck's,
       via pageBgOf), as every other picture of a slide is */
    slideEl.style.setProperty('background',pageBgOf(s),'important');
    paperPaint(slideEl,s);
    off.appendChild(slideEl);
    var savedMode=mode,savedReveal=revealCount,savedSel=selAnnot,
      savedSet=selSet,savedSeen=flipSeen,savedTurn=flipTurn,
      savedAll=printAll;
    mode='view';revealCount=k;selAnnot=null;selSet=[];
    flipSeen={};flipTurn={};storyPaint=true;
    if(whole) printAll=1;
    try{attachAnnots(slideEl,s);}
    finally{
      mode=savedMode;revealCount=savedReveal;selAnnot=savedSel;
      selSet=savedSet;flipSeen=savedSeen;flipTurn=savedTurn;storyPaint=false;
      printAll=savedAll;
    }
    fxFinish(slideEl);
    $$('.an-item,.an-flipstage',slideEl).forEach(function(el){
      clsCut(el,/\b(an-move-[a-z]+|fturn(-[a-z]+)?)\b/g);
    });
    slideEl.style.zoom=(STORY_THUMB_W/W).toFixed(4);
    var box=document.createElement('div');box.className='story-pic';
    box.style.width=STORY_THUMB_W+'px';
    box.style.height=Math.round(STORY_THUMB_W*H/W)+'px';
    box.appendChild(slideEl);
    return box;
  }
  function storyOpen(){var st=$('#story-strip');return !!st&&!st.hidden;}
  function renderStory(){
    var strip=$('#story-strip'); if(!strip||strip.hidden) return;
    var s=pres.slides[cur]; if(!s) return;
    if(storySlide!==cur){storySlide=cur;storyAt=null;}
    if(storySource===s&&storyDeck===pres&&storyPainted===storyRevision
       &&strip.firstChild){storySelection(strip);return;}
    if(storyObs){storyObs.disconnect();storyObs=null;}
    storySource=s;storyDeck=pres;storyPainted=storyRevision;
    var n=storyCount(s);
    if(storyAt!=null&&storyAt>n){storyAt=n;}
    /* the same slide drawn again (an edit, an undo) stays where it was
       scrolled to, and each picture stays until the new one is painted */
    var whose=(pres.name||'')+'/'+(s.sid||cur),pics={},left=0,
      was=strip.querySelector('.story-row');
    if(was&&was._whose===whose){
      left=was.scrollLeft;
      $$('.story-stop',was).forEach(function(c){
        var p=c.querySelector('.story-pic');
        if(p&&!p.querySelector('iframe')) pics[c.getAttribute('data-stop')]=p;
      });
    }
    strip.innerHTML='';
    /* The head is a column at the left. A column costs no height, and
       nothing in it can be covered by a pane (the Animation panel covers
       the right of the stage, where a Close button would be hidden). */
    var head=document.createElement('div');head.className='story-head';
    var lab=document.createElement('span');lab.className='story-lab';
    lab.textContent='Animation story';
    head.appendChild(lab);
    var cnt=document.createElement('span');cnt.className='story-n';
    /* a stop that runs by itself is not a click, and says so */
    var autos=0;
    for(var ka=0;ka<n;ka++) if(autoAfter(s,ka)>0) autos++;
    cnt.textContent=!n?'no animations'
      :((n-autos)+' click'+(n-autos===1?'':'s')
        +(autos?' + '+autos+' by '+(autos===1?'itself':'themselves'):''));
    head.appendChild(cnt);
    var x=document.createElement('button');x.className='dbtn story-x';
    x.innerHTML=bic('exit')+' Close';
    x.title='Go back to the whole slide';
    x.addEventListener('click',function(e){e.stopPropagation();storyShow(false);});
    head.appendChild(x);
    strip.appendChild(head);
    /* The story builds: a column of verbs about the stop that is lit. Play
       the slide from it as the room will see it, and put the selected
       things on it, arriving or leaving. Anything new made while a click is
       lit arrives on that click (storyAdopt). */
    strip.appendChild(storyActs());
    var row=document.createElement('div');row.className='story-row';
    row._whose=whose;
    var revision=storyRevision;
    function paintCard(card){
      if(!card.isConnected||storySource!==s||storyRevision!==revision) return;
      var box=card.querySelector('.story-pic');
      if(!box||card._painted) return;
      card._painted=true;
      var st=card.getAttribute('data-stop');
      box.replaceWith(st==='whole'?storyThumb(s,n,true):storyThumb(s,+st));
    }
    /* Only nearby cards own rendered slides. The labels remain a complete,
       keyboard-accessible list, however many clicks the slide contains. */
    if(window.IntersectionObserver) storyObs=new IntersectionObserver(function(entries){
      entries.forEach(function(entry){if(entry.isIntersecting){
        paintCard(entry.target);if(storyObs) storyObs.unobserve(entry.target);
      }});
    },{root:row,rootMargin:'200px'});
    var pg=pageOf();
    function card(stop,title,words,tip){
      var c=document.createElement('button');
      c.type='button';
      c.setAttribute('data-stop',String(stop));
      var placeholder=pics[stop]||document.createElement('div');
      placeholder.className='story-pic';
      placeholder.style.width=STORY_THUMB_W+'px';
      placeholder.style.height=Math.round(STORY_THUMB_W*pg.mm[1]/pg.mm[0])+'px';
      c.appendChild(placeholder);
      var cap=document.createElement('span');cap.className='story-cap';
      var t=document.createElement('b');t.textContent=title;
      cap.appendChild(t);
      var w=document.createElement('span');w.textContent=words;
      cap.appendChild(w);
      c.appendChild(cap);
      c.title=tip;
      row.appendChild(c);
      if(storyObs) storyObs.observe(c);
      return c;
    }
    /* the whole slide is a card, the first one: the ordinary editor,
       everything on it */
    var wc=card('whole','Whole slide','edit every object',
      'Edit the slide with everything on it');
    wc.className='story-stop story-whole'+(storyAt==null?' on':'');
    wc.setAttribute('aria-pressed',(storyAt==null).toString());
    wc.addEventListener('click',function(e){e.stopPropagation();setStoryAt(null);});
    /* Drag a card to reorder the clicks. A card that is a click of the
       build sequence moves the whole click through the one list of clicks
       (timelineAll / tlMoveRun / timelineWrite): the left of another card
       puts it before, the right after, the middle onto it (the two happen
       together). Start and a flip book's page turns are not clicks of the
       sequence and do not drag. */
    var stopB={};
    timelineAll(s).stop.forEach(function(sp,b){stopB[sp==null?b:sp]=b;});
    var dragB=null;
    function dropHow(c,e){
      var bb=c.getBoundingClientRect();
      var f=(e.clientX-bb.left)/Math.max(1,bb.width);
      return f<.3?'before':(f>.7?'after':'with');
    }
    function clearDrop(){
      $$('.story-stop.drop-before,.story-stop.drop-after,.story-stop.drop-with',
        row).forEach(function(c){
        c.classList.remove('drop-before','drop-after','drop-with');});
    }
    for(var k=0;k<=n;k++){
      (function(k){
        var what=k===0
          ?((s.annots||[]).some(function(a){return a&&a.anim;})
            ?'before any click':'the whole slide')
          :storyWhat(s,k);
        /* a stop that runs by itself says so: its wait, where a click would
           be, and a flow says how long its words take */
        var wait=k>0?autoAfter(s,k-1):0;
        var title=k===0?'Start':(wait?(k+', '+animAfterSay(wait)
          +' later'):('Click '+k));
        var c=card(k,title,what,
          k===0?'Edit the slide before the first click'
        :wait?'Step '+k+' starts by itself: '+what
          :'Edit the slide after click '+k+': '+what);
        c.className='story-stop'+(storyAt===k?' on':'')
          +(wait?' story-auto':'');
        c.setAttribute('aria-pressed',(storyAt===k).toString());
        /* the lit card, pressed again, is the way back */
        c.addEventListener('click',function(e){
          e.stopPropagation();setStoryAt(storyAt===k?null:k);});
        var b=(k>0)?stopB[k-1]:null;
        if(b==null) return;
        c.draggable=true;
        c.title+='. Drag it to change when it happens';
        c.addEventListener('dragstart',function(e){
          dragB=b;c.classList.add('dragging');
          try{e.dataTransfer.effectAllowed='move';
            e.dataTransfer.setData('text/plain','story');}catch(err){}
        });
        c.addEventListener('dragend',function(){
          dragB=null;c.classList.remove('dragging');clearDrop();});
        c.addEventListener('dragover',function(e){
          if(dragB==null||dragB===b) return;
          e.preventDefault();e.dataTransfer.dropEffect='move';
          var how=dropHow(c,e);
          c.classList.toggle('drop-before',how==='before');
          c.classList.toggle('drop-after',how==='after');
          c.classList.toggle('drop-with',how==='with');
        });
        c.addEventListener('dragleave',function(){
          c.classList.remove('drop-before','drop-after','drop-with');});
        c.addEventListener('drop',function(e){
          if(dragB==null||dragB===b) return;
          e.preventDefault();e.stopPropagation();
          var from=dragB,how=dropHow(c,e);dragB=null;clearDrop();
          storyReorder(s,from,b,how);
        });
      })(k);
    }
    strip.appendChild(row);
    row.scrollLeft=left;
    if(!storyObs) $$('.story-stop',row).forEach(paintCard);
    storySelection(strip);
  }
  /* one click of the build sequence to another place, or onto another
     click; the story, the stage, the ribbon and the pane all follow */
  function storyReorder(s,from,to,how){
    timelineWrite(s,tlMoveRun(timelineAll(s).tl,from,null,to,how));
    markDirty();
    if(typeof repaintAnimation==='function') repaintAnimation();
    if(typeof animRibbonSync==='function') animRibbonSync();
    if(typeof animPaneSync==='function') animPaneSync();
    toast(how==='with'?'Those now happen on the same click'
      :'Moved');
  }
  function setStoryAt(k){
    storyPlayStop();
    storyAt=(k==null)?null:Math.max(0,k|0);
    storySlide=cur;
    storyKnow();
    deckEl.classList.toggle('storying',storyAt!=null);
    /* the stage shows the stop; the strip lights the one it is on */
    renderSlide();
    renderStory();
    var b=$('#anim-story');
    if(b) b.setAttribute('aria-pressed',storyOpen()?'true':'false');
    storyActsSync();
  }
  /* an undo has put another copy of the slide the strip is of in its place:
     the click that is lit stays lit */
  function storyFollow(was){
    var s=pres.slides[cur];
    if(!was||!s||storySource!==was||storySlide!==cur||s.sid!==was.sid) return;
    storySource=s;
    if(storyAt!=null) storyAt=Math.min(storyAt,storyCount(s));
    storyKnow();
    storyInvalidate();
  }
  function storyShow(on){
    var strip=$('#story-strip'); if(!strip) return;
    strip.hidden=!on;
    if(!on){
      storyPlayStop();
      storyAt=null;deckEl.classList.remove('storying');
      if(storyObs){storyObs.disconnect();storyObs=null;}
      strip.innerHTML='';storySource=null;storyDeck=null;
      clearTimeout(storyT);storyT=null;
      renderSlide();
    } else {
      storySlide=cur;
      renderStory();
      /* Content edits invalidate through markDirty. Selection, animation
         classes and stepping through the story do not change its pictures. */
    }
    var b=$('#anim-story');
    if(b) b.setAttribute('aria-pressed',on?'true':'false');
    if(typeof applyZoom==='function') applyZoom();   /* the stage changed height */
  }
  /* the strip as it is, for a show to put it away, and back as it was: on
     the click that was lit if the show ended on that slide */
  function storyKept(){
    return storyOpen()?{at:storyAt,s:pres.slides[cur]}:null;
  }
  function storyAgain(k){
    storyShow(true);
    if(k.at!=null&&pres.slides[cur]===k.s) setStoryAt(k.at);
  }
  function storySoon(){
    if(!storyOpen()) return;
    if(storyT) clearTimeout(storyT);
    storyT=setTimeout(function(){storyT=null;renderStory();},220);
  }
  function storyBoot(){
    var b=$('#anim-story');
    if(b) b.addEventListener('click',function(e){
      e.stopPropagation();storyShow(!storyOpen());});
    /* a played story stops where the window changes under it */
    window.addEventListener('resize',function(){storyPlayStop();});
  }
  /* ---- The story builds ----
     The click a card stands for: the index into timelineAll's list of
     clicks. A flip book's page turn is a stop that is not in it; a card on
     one lands on the last click before it. */
  function storyStepOf(s,k){
    if(k==null||k<1) return null;
    var best=null;
    timelineAll(s).stop.forEach(function(sp,b){
      if((sp==null?b:sp)<=k-1) best=b;});
    return best;
  }
  /* the card (1-based) a build ORDER lands on, for what a toast says */
  function storyCardOf(s,order){
    var steps=slideBuildSteps(s),plan=flipPlan(s),b=steps.map[order];
    if(b==null) return null;
    var sp=plan.stop[b];
    return (sp==null?b:sp)+1;
  }
  /* PURE. Every selected object's entrance -- or exit -- onto click b of
     `clicks`, which is timelineAll's list. A box in pieces brings its
     pieces with it, one click each straight after, as a fresh block, and
     what turns into something else straight after it arrives brings that
     (tlRun). */
  function storyPut(clicks,b,idxs,kind,pieceN){
    var out=clicks.map(function(c){return c.slice();});
    var target=out[b]; if(!target) return out;
    var moving={},runs={};
    idxs.forEach(function(i){moving[i]=1;});
    if(kind!=='out') clicks.forEach(function(c,k){c.forEach(function(cl,x){
      if(cl.k!=='in'||!moving[cl.i]||c===clicks[b]) return;
      runs[cl.i]=out.slice(k+1,k+1+tlRun(clicks,k,x)).filter(function(l){
        return l!==target;});});});
    Object.keys(runs).forEach(function(i){
      out=out.filter(function(l){return runs[i].indexOf(l)<0;});});
    out.forEach(function(c){
      for(var x=c.length-1;x>=0;x--){
        var cl=c[x];
        if(!moving[cl.i]) continue;
        if(kind==='out'?cl.k==='out':(cl.k==='in'||cl.k==='p')) c.splice(x,1);
      }
    });
    idxs.forEach(function(i){
      if(kind==='out'){target.push({i:i,k:'out'});return;}
      var n=(pieceN&&pieceN[i])|0;
      if(n>1){
        target.push({i:i,k:'p',j:0});
        var at=out.indexOf(target);
        for(var j=1;j<n;j++) out.splice(at+j,0,[{i:i,k:'p',j:j}]);
      } else target.push({i:i,k:'in'});
      if(runs[i]) out.splice.apply(out,
        [out.indexOf(target)+1,0].concat(runs[i]));
    });
    return out.filter(function(c){return c.length;});
  }
  /* put the selection on the lit click: 'in' arrives there, 'out' leaves
     there. Returns how many it moved. */
  function storyPlace(kind,idxs,quietly){
    var s=pres.slides[cur],k=storyAt;
    if(!s||k==null||k<1) return 0;
    idxs=(idxs||[]).filter(function(i){return !!(s.annots||[])[i];});
    if(!idxs.length) return 0;
    var b=storyStepOf(s,k);
    if(b==null) return 0;
    var pieceN={};
    idxs.forEach(function(i){
      var a=s.annots[i];
      if(kind==='out') return;
      if(!a.anim) a.anim={type:'fade',order:0};
      /* a box in pieces arrives as one block from here */
      delete a.anim.parts;
      pieceN[i]=pieceClaims(a).length;
    });
    var tl=storyPut(timelineAll(s).tl,b,idxs,kind,pieceN);
    timelineWrite(s,tl);
    if(!quietly){
      markDirty();
      if(typeof repaintAnimation==='function') repaintAnimation();
      if(typeof animRibbonSync==='function') animRibbonSync();
      if(typeof animPaneSync==='function') animPaneSync();
      /* where it really went -- an exit before its own arrival moves to
         straight after it (tlFix) */
      var a0=s.annots[idxs[0]],o0=animOut(a0);
      var at=kind==='out'?(o0!=null?storyCardOf(s,o0):null)
        :(a0.anim?storyCardOf(s,a0.anim.order||0):null);
      toast((idxs.length>1?idxs.length+' objects '
          +(kind==='out'?'leave':'arrive'):(kind==='out'?'Leaves':'Arrives'))
        +(at!=null?' on click '+at:''));
    }
    return idxs.length;
  }
  /* What is new: the objects on the slide when the stop was lit (or when
     the last of them was adopted). markDirty asks storyAdopt before its
     undo step, so a thing made while a click is lit arrives on that click
     in the same step that made it. */
  var storyKnown=null;
  function storyKnow(){
    var s=pres&&pres.slides[cur];
    storyKnown=s?{s:s,set:new Set((s.annots||[]).filter(Boolean))}:null;
  }
  function storyAdopt(){
    var s=pres&&pres.slides[cur];
    if(!s) return;
    if(!storyOpen()||storyAt==null||storyAt<1||!storyKnown
       ||storyKnown.s!==s){storyKnow();return;}
    var fresh=[];
    (s.annots||[]).forEach(function(a,i){
      if(a&&!a.hide&&!storyKnown.set.has(a)) fresh.push(i);});
    if(fresh.length){
      /* a copy carries its old clicks; here it arrives on this one */
      fresh.forEach(function(i){
        var a=s.annots[i];
        animStays(a);
        if(a.focus) delete a.focus;
        /* what brings it in comes with it */
        a.paths=(a.paths||[]).filter(function(p){return p&&p.in;});
        if(!a.anim||!a.paths.length) delete a.paths;
        if(a.anim){delete a.anim.parts;delete a.anim.after;}
        tlJoin(a);
      });
      /* the click is found on the slide as it was: the new things are
         out of the count while it is looked up */
      var hid=fresh.map(function(i){var a=s.annots[i];a.hide=1;return a;});
      var b=storyStepOf(s,storyAt),tl=timelineAll(s).tl;
      hid.forEach(function(a){delete a.hide;});
      if(b!=null){
        var pieceN={};
        fresh.forEach(function(i){
          var a=s.annots[i];
          if(!a.anim) a.anim={type:'fade',order:0};
          pieceN[i]=pieceClaims(a).length;
        });
        /* the new things' own claims are not in `tl` (they were hidden):
           storyPut adds them to click b */
        timelineWrite(s,storyPut(tl,b,fresh,'in',pieceN));
        toast((fresh.length>1?fresh.length+' new objects arrive':'Arrives')
          +' on click '+storyAt+', where the story is');
      }
    }
    storyKnow();
  }
  /* the second column of the strip */
  function storyActs(){
    var col=document.createElement('div');col.className='story-acts';
    function btn(id,ic,words,tip,fn){
      var b=document.createElement('button');
      b.type='button';b.className='dbtn story-act';b.id=id;
      b.innerHTML=bic(ic)+' <span>'+words+'</span>';b.title=tip;
      b.addEventListener('click',function(e){e.stopPropagation();fn();});
      col.appendChild(b);
      return b;
    }
    btn('story-play','play','Play from here','Play from the chosen step',storyPlay);
    btn('story-in','appear','Arrives here','Bring the selected objects in on this click',function(){
        storyPlace('in',selIdxs());});
    btn('story-out','exit','Leaves here','Take the selected objects off on this click',function(){
        storyPlace('out',selIdxs());});
    setTimeout(storyActsSync,0);
    return col;
  }
  function storyActsSync(){
    var pl=$('#story-play'),bi=$('#story-in'),bo=$('#story-out');
    galPreviewSync();
    if(!pl) return;
    var s=pres.slides[cur],n=s?storyCount(s):0;
    var playing=!!storyPlayRun;
    pl.innerHTML=bic(playing?'stop':'play')+' <span>'
      +(playing?'Stop':'Play from here')+'</span>';
    pl.classList.toggle('on',playing);
    pl.disabled=!playing&&!n;
    var k=storyAt,sel=(typeof selIdxs==='function')?selIdxs():[];
    var can=k!=null&&k>=1&&sel.length>0&&!playing;
    [bi,bo].forEach(function(b){
      if(!b) return;
      b.disabled=!can;
      var verb=b===bi?'arrive':'leave';
      b.title=(k==null||k<1)?('Select a click first, then the objects to '
        +verb+' on it')
        :(!sel.length?('Select what should '+verb+' on click '+k)
          :('The selected objects '+verb+' on click '+k));
    });
  }
  /* ---- Played in the editor ----
     The slide painted by the show's renderer (mode view, revealCount the
     stop), exactly as a Story picture is painted, but live: what arrives,
     moves, is pointed out and leaves does. It sits over the slide,
     inside the stage's own frame (#deck-stagewrap), so a pane docked
     beside it stays over it. Clicks play a moment apart, and a stop that
     runs by itself on its own time. Nothing is stored. The Story's Play
     from here plays it to the end, and Preview (48) the clicks of what is
     selected. */
  var storyPlayRun=null;
  function storyPlayStop(){
    var run=storyPlayRun;
    if(!run) return;
    storyPlayRun=null;
    clearTimeout(run.t);
    [run.ov,run.say].forEach(function(e){
      if(e&&e.parentNode) e.parentNode.removeChild(e);});
    document.removeEventListener('keydown',run.key,true);
    $$('#story-strip .story-stop.playing').forEach(function(c){
      c.classList.remove('playing');});
    storyActsSync();
    miniSoon();
  }
  /* The clicks, from 1, on which something happens to these objects or to
     the marks on them (48q), or is over */
  function storyClicksOf(s,idxs){
    var plan=storyPlan(s).plan,all=idxs.slice(),on=[];
    function put(sp){
      if(sp!=null&&sp>=0&&sp<plan.count&&on.indexOf(sp+1)<0) on.push(sp+1);}
    function stop(b){return plan.stop[b]==null?b:plan.stop[b];}
    idxs.forEach(function(i){
      all=all.concat(mkOn(s,s.annots[i]).filter(function(j){
        return all.indexOf(j)<0;}));});
    timelineOf(s).forEach(function(c,b){
      c.forEach(function(x){
        var f=x.k==='focus'&&[].concat(s.annots[x.i].focus)[x.j],n;
        if(all.indexOf(x.i)<0) return;
        put(stop(b));
        n=!f||f.fx==='run'?0:f.stay==null?1:+f.stay||0;
        if(n) put(stopClicks(s,stop(b),n));});});
    steppersOn(s).forEach(function(p){
      if(all.indexOf(p.i)>=0&&plan.base[p.i]!=null)
        for(var k=0;k<stopsFor(s,p.a);k++) put(plan.base[p.i]+k);});
    all.forEach(function(i){put(animOutStop(s,s.annots[i]));});
    return on.sort(function(x,y){return x-y;});
  }
  /* `rest`: as the slide stands after click k, with nothing playing */
  function storyPlayPaint(run,k,rest){
    /* at its own size, not scaled: the renderer sizes every word off the
       page's height as it is on the screen (layerH), so a zoomed page
       would have its words shrunk twice */
    var s=run.s,old=run.ov.firstChild,was=old&&!rest?focusWas(old):null;
    if(rest) run.mop=null;
    var el=document.createElement('div');
    el.className='slide slide-blank story-slide';
    el.style.width=run.ov.clientWidth+'px';
    el.style.height=run.ov.clientHeight+'px';
    el.style.setProperty('background',pageBgOf(s),'important');
    run.ov.innerHTML='';
    run.ov.appendChild(el);
    paperPaint(el,s);
    var savedMode=mode,savedReveal=revealCount,savedSel=selAnnot,
      savedSet=selSet,savedSeen=flipSeen,savedTurn=flipTurn,
      savedTail=cascTail,tail=0;
    mode='view';revealCount=k;selAnnot=null;selSet=[];
    flipSeen={};flipTurn={};cascTail=0;fxRest=!!rest;
    try{attachAnnots(el,s);}
    finally{
      tail=cascTail;cascTail=savedTail;fxRest=false;
      mode=savedMode;revealCount=savedReveal;selAnnot=savedSel;
      selSet=savedSet;flipSeen=savedSeen;flipTurn=savedTurn;
    }
    /* a zoom, a glow: from how the page before this one was */
    focusGo(el,was,!was);
    run.k=k;
    run.say.innerHTML=bic('play')+' '+(rest&&!k&&!run.only
      ?'As the slide begins':'Click '+(rest?k+1:k)+' of '+run.n)
      +'. Press the slide, or Esc, to stop.';
    $$('#story-strip .story-stop').forEach(function(c){
      c.classList.toggle('playing',+c.getAttribute('data-stop')===k);});
    return tail;
  }
  /* `only`: the clicks to play; without it, all from the lit one on */
  function storyPlay(only){
    if(storyPlayRun){storyPlayStop();return;}
    var s=pres.slides[cur]; if(!s) return;
    var n=storyCount(s); if(!n) return;
    var from=storyAt==null?0:storyAt,todo=only&&only.slice(),k;
    if(!todo) for(todo=[],k=Math.max(1,from);k<=n;k++) todo.push(k);
    var lay=stage.querySelector('.annot-layer'),sl=lay&&lay.parentNode;
    var wrap=$('#deck-stagewrap')||stage.parentNode;
    if(!sl||!wrap) return;
    var r=sl.getBoundingClientRect(),w=wrap.getBoundingClientRect();
    var ov=document.createElement('div');
    ov.className='story-play';ov.id='story-playing';
    ov.style.left=(r.left-w.left+wrap.scrollLeft)+'px';
    ov.style.top=(r.top-w.top+wrap.scrollTop)+'px';
    ov.style.width=r.width+'px';ov.style.height=r.height+'px';
    wrap.appendChild(ov);
    /* which click it is, under the slide */
    var say=document.createElement('div');
    say.className='story-saying';
    say.style.left=ov.style.left;
    say.style.top=Math.min(r.bottom-w.top+6,wrap.clientHeight-22)
      +wrap.scrollTop+'px';
    wrap.appendChild(say);
    var run={s:s,ov:ov,say:say,n:n,k:-1,t:0,key:null,only:!!only};
    run.key=function(e){
      if(e.key==='Escape'){e.preventDefault();e.stopPropagation();
        storyPlayStop();}
    };
    document.addEventListener('keydown',run.key,true);
    ov.addEventListener('pointerdown',function(e){
      e.preventDefault();e.stopPropagation();storyPlayStop();});
    storyPlayRun=run;
    motionAsk(function(){storyPlayPaint(run,todo[0]-1,true);});
    storyActsSync();
    miniSoon();
    /* how long to stay on stop k before the next: the wait, when the
       next comes by itself; a beat for the room, when it is a click */
    function hold(k,tail){
      var w=autoAfter(s,k);
      return Math.round((w>0?w:1.1)*1000+tail*1000);
    }
    function step(){
      if(storyPlayRun!==run) return;
      if(!ov.isConnected||pres.slides[cur]!==s){storyPlayStop();return;}
      if(!todo.length){storyPlayStop();return;}
      var k=todo[0],tail;
      /* the clicks between are not the ones asked for */
      if(run.k!==k-1){
        motionAsk(function(){storyPlayPaint(run,k-1,true);});
        run.t=setTimeout(step,350);
        return;
      }
      todo.shift();
      tail=motionAsk(function(){return storyPlayPaint(run,k);});
      run.t=setTimeout(step,todo[0]===k+1?hold(k,tail)
        :Math.round(1400+tail*1000));
    }
    /* from a click: its click plays straight away; from Start, the first
       build after a beat (or its own wait) */
    run.t=setTimeout(step,only?450:from>0?120:hold(0,0));
  }
