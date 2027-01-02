/* 55-sections-and-strip.js: sections as units, the film strip and its menus, and mode switching.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- A section as a unit ----
     A section is a `sec` tag on each slide, a names map, and a
     contiguous-run invariant that normSections restores after every
     mutation. These operations make the section behave as one thing.

     Move as a unit. `moveSection` lifts the whole run out and puts it back
     somewhere else. Membership is the tag on each slide, so the tags
     travel with the slides and normSections has nothing to repair.

     Duplicate as a unit. dupSlide clones one slide. A section's copy needs
     a new id (two runs sharing one id breaks the contiguity invariant) and
     its own name.

     Section-scoped numbering. Slide numbers are global (renderFilm says
     so, and the furniture resolves {n} to the deck index), which suits the
     strip but not a talk in parts. So {sn} and {sN} give the number within
     the section and the size of the section, alongside the {n} and {N}
     that mean the whole deck. */
  function moveSection(id,dir){
    var runs=sectionRuns(),at=-1,i;
    for(i=0;i<runs.length;i++) if(runs[i].id===id) at=i;
    if(at<0) return 0;
    var to=at+dir;
    if(to<0||to>=runs.length) return 0;
    var me=runs[at],other=runs[to];
    var block=pres.slides.splice(me.at,me.n);
    /* removing the block shifts anything after it, so the destination is
       computed from where the other run sits once the hole is closed */
    var dest=(dir<0)?other.at:(other.at+other.n-me.n);
    for(i=0;i<block.length;i++) pres.slides.splice(dest+i,0,block[i]);
    normSections();
    cur=dest;activePane=-1;selAnnot=null;selSet=[];
    markDirty();refresh();
    return block.length;
  }
  function dupSection(id){
    var runs=sectionRuns(),run=null;
    runs.forEach(function(r){if(r.id===id) run=r;});
    if(!run) return 0;
    var nid=secId();
    var name=(secName(id)||'Section')+' copy';
    secMap()[nid]={name:name};
    var copies=[];
    for(var i=0;i<run.n;i++){
      var cp=deep(pres.slides[run.at+i]);
      cp.sec=nid;          /* a NEW id: two runs cannot share one */
      delete cp.label;
      /* a copy is not what the references point at. The run copied stays
         where it is, so every label stays with it. Otherwise the copy,
         moved above the original, would take every \ref to its slides,
         figures and equations, and its equations would be numbered too. */
      refStripLabels(cp);
      capsOfCopy(cp,pres.slides);
      copies.push(cp);
    }
    for(var j=0;j<copies.length;j++)
      pres.slides.splice(run.at+run.n+j,0,copies[j]);
    normSections();
    cur=run.at+run.n;activePane=-1;selAnnot=null;selSet=[];
    markDirty();refresh();
    return copies.length;
  }
  /* which section a slide is in, and where in it — the numbers {sn}/{sN}
     resolve to. Derived from the slide list like everything else about
     sections; nothing is stored. */
  /* ---- Alternative versions of one slide ----
     The model is one tag. A group is a contiguous run of slides sharing
     `alt` (a group id minted like a section's). The first of the run is
     the main, and nothing stores that: starring an alternative moves it to
     the head, which the ordinary slides snapshot already undoes. The
     alternatives stay real entries in pres.slides, never nested, so every
     read of that list treats one as a full slide (edit, thumbnails, undo,
     sids, links). Four places must skip it: what plays (slideSkipped),
     what exports (outputSlides), what the strip shows (renderFilm) and
     what the numbers count (slideNo).

     It is not `opt` or a cut: those skip only after Running late or under
     a session-scoped cut, and every surface would say "optional". It is
     not `label`, which is a version's name that dupSlide deletes. It is
     not the history store, which holds whole-deck snapshots. The UI says
     "alternative", not "version", because "version" already means a cut
     and a history snapshot.

     Expand/collapse is session state, collapsed by default and never a
     file key: it is a way of looking at the strip, and Ctrl+Z must never
     open or close a group. The slide you are on always shows, because
     refreshThumb looks its row up by data-idx. */
  var altSeq=0,altOpen={};
  function altId(){
    altSeq++;
    return 'v'+Date.now().toString(36)+altSeq.toString(36);
  }
  /* the run this slide belongs to, or null when it is on its own */
  function altRun(i){return altRunOf(pres,i);}
  /* ...of any deck, for a reference to a slide of another file */
  function altRunOf(d,i){
    var sl=(d&&d.slides)||[],s=sl[i];
    if(!s||!s.alt) return null;
    var a=i,b=i;
    while(a>0&&sl[a-1]&&sl[a-1].alt===s.alt) a--;
    while(b<sl.length-1&&sl[b+1]&&sl[b+1].alt===s.alt) b++;
    if(b===a) return null;
    return {at:a,n:b-a+1,gid:s.alt};
  }
  /* an alternative is any member of a run that is not its head */
  function slideIsAlt(i){return slideIsAltOf(pres,i);}
  function slideIsAltOf(d,i){
    var r=altRunOf(d,i);
    return !!(r&&i>r.at);
  }
  /* the numbers a person sees count mains only, so the strip, the
     furniture and the counter agree with the talk and with the paper */
  function slideNo(i){return slideNoOf(pres,i);}
  function slideNoOf(d,i){
    var n=0,sl=(d&&d.slides)||[];
    for(var k=0;k<=i&&k<sl.length;k++)
      if(!slideIsAltOf(d,k)) n++;
    return n;
  }
  /* the number as a list of things on slides says it: "3", and "3, Version
     2" for another version of slide 3, which has the same number */
  function slideNoSay(i){
    var r=altRunOf(pres,i);
    return slideNo(i)+(r&&i>r.at
      ?', '+(pres.slides[i].label||('Version '+(i-r.at+1))):'');
  }
  /* The slides a person means by these numbers, each with its versions,
     and the numbers of some slides, each once. */
  function slidesNumbered(nos){
    var n=0,out=[];
    (pres.slides||[]).forEach(function(s,i){
      if(!slideIsAlt(i)) n++;
      if(nos.indexOf(n)>=0) out.push(i);});
    return out;
  }
  function slideNosOf(idxs){
    var out=[];
    (idxs||[]).forEach(function(i){
      var no=slideNo(i);if(out.indexOf(no)<0) out.push(no);});
    return out;
  }
  function slideCount(){
    var n=0;
    (pres.slides||[]).forEach(function(s,k){if(!slideIsAlt(k)) n++;});
    return n;
  }
  /* The invariant, paid the way normSections pays for sections: a run
     is contiguous and has at least two members. A tag that reappears
     after its run has closed is dropped (a stray alternative becomes a
     slide of its own rather than being teleported); a run of one
     dissolves; every member takes the head's section so a divider can
     never split a group. Called from normSections, which every
     membership verb already ends by calling. */
  function normAlts(){
    var sl=pres.slides||[],seen={},closed={},prev='',i,g;
    for(i=0;i<sl.length;i++){
      if(!sl[i]) continue;
      g=sl[i].alt||'';
      if(g&&g!==prev&&(closed[g]||seen[g])) g='';
      if(g) seen[g]=(seen[g]||0)+1;
      if(prev&&prev!==g) closed[prev]=1;
      if(g) sl[i].alt=g; else delete sl[i].alt;
      prev=g;
    }
    for(i=0;i<sl.length;i++){
      if(!sl[i]||!sl[i].alt) continue;
      if(seen[sl[i].alt]<2){delete sl[i].alt;continue;}
      var r=altRun(i);
      if(r&&i>r.at){
        var head=sl[r.at];
        if(head&&head.sec) sl[i].sec=head.sec; else delete sl[i].sec;
      }
    }
  }
  /* the verbs */
  function addVersion(i){
    var s=pres.slides[i]; if(!s) return;
    /* the part's own versions are made in the part */
    if(typeof partGuardMove==='function'&&partGuardMove(i)) return;
    var r=altRun(i);
    var gid=(r&&r.gid)||s.alt||altId();
    if(!s.alt) s.alt=gid;
    var cp=deep(s);
    cp.alt=gid;delete cp.sid;
    var n=(r?r.n:1)+1;
    cp.label='Version '+n;
    var at=r?(r.at+r.n):(i+1);
    pres.slides.splice(at,0,cp);
    altOpen[gid]=1;
    cur=at;activePane=-1;selAnnot=null;selSet=[];
    normSections();markDirty();refresh();
    toast('\u201c'+cp.label+'\u201d added',6000);
  }
  function starVersion(i){
    var r=altRun(i); if(!r||i===r.at) return;
    var keep=pres.slides[i];
    var s=pres.slides.splice(i,1)[0];
    pres.slides.splice(r.at,0,s);
    altRelabel(r.at);
    cur=pres.slides.indexOf(keep);
    normSections();markDirty();refresh();
    toast('This is the main version now. Presenting shows it');
  }
  /* The names a group was given (Version 2, 3 ...) follow the places: the
     master is Version 1 and wears no name. A name typed by hand stays. */
  function altRelabel(at){
    var r=altRun(at); if(!r) return;
    for(var k=0;k<r.n;k++){
      var m=pres.slides[r.at+k];
      if(m.label&&!/^Version \d+$/.test(m.label)) continue;
      if(k) m.label='Version '+(k+1); else delete m.label;
    }
  }
  /* A slide made a version of the slide above it: it joins that slide's
     group, or starts one with it. A slide with versions of its own brings
     them along. */
  function joinVersionAbove(i){
    var s=pres.slides[i],p=pres.slides[i-1];
    if(!s||!p||(s.alt&&s.alt===p.alt)) return;
    if(typeof partGuardMove==='function'&&partGuardMove(i)) return;
    var own=altRun(i),n=(own&&own.at===i)?own.n:1;
    var gid=p.alt||altId();
    p.alt=gid;
    for(var k=0;k<n;k++) pres.slides[i+k].alt=gid;
    altRelabel(i-1);
    altOpen[gid]=1;
    normSections();markDirty();refresh();
    var r=altRun(i);
    toast('Now a version of slide '+slideNo(r?r.at:i-1)
      +'. Presenting shows the main version, Version 1');
  }
  /* One version out of its group, as one undo step. The slide you were on
     stays where it was; deleting the version you are on shows the one that
     took its place in the group (the next, or the one before at the end).
     A master deleted hands the show to the next version, and a group left
     with one slide is a plain slide again (normAlts), without the
     "Version n" name it was given. Returns false for a slide on its own. */
  function delVersion(i){
    var r=altRun(i); if(!r) return false;
    histSettle();
    var s=pres.slides[i],keep=pres.slides[cur];
    var nm=s.label||('Version '+(i-r.at+1));
    var said=(i===r.at)?'“'+(pres.slides[i+1].label||'Version 2')
      +'” is the main version now':'';
    pres.slides.splice(i,1);
    if(r.n===2){
      var lone=pres.slides[r.at];
      if(lone&&lone.label&&/^Version \d+$/.test(lone.label)) delete lone.label;
    } else altRelabel(r.at);
    cur=(keep===s)?Math.min(i,r.at+r.n-2):pres.slides.indexOf(keep);
    if(cur<0) cur=Math.max(0,Math.min(i,pres.slides.length-1));
    activePane=-1;selAnnot=null;selSet=[];
    normSections();markDirty();refresh();
    toast('“'+nm+'” deleted'+(said?'. '+said:'')
      +'. Ctrl+Z brings it back',5000);
    return true;
  }
  /* every group open, or every group shut (the strip's Versions button) */
  function altAllSet(open){
    altOpen={};
    if(open) (pres.slides||[]).forEach(function(s,k){
      var r=altRun(k);
      if(r&&r.at===k) altOpen[r.gid]=1;});
    renderFilm();
  }
  function altAny(){
    return (pres.slides||[]).some(function(s,k){return slideIsAlt(k);});
  }
  /* ---- Several slides at once ----
     Ctrl+click adds a thumbnail to the slide you are on, and Shift+click
     takes the run between them, as Shift+Down and Shift+Up do a slide at a
     time. The pick is held by the slides themselves, so a reorder or an
     undo can never point it at others. It is a way of looking, not a file
     key: a plain click or another file clears it, and so does going to
     another slide than the one it was made from (filmPickOn), or Delete
     would take slides you had gone on from. Delete, a drag and the
     right-click menu act on all of it, and the bar under the strip says how
     many. */
  var filmPick=[],filmPickPres=null,filmPickOn=null;
  function filmPickIdx(){
    var sl=pres.slides||[],out=[];
    if(filmPickPres!==pres||filmPickOn!==sl[cur]) filmPick=[];
    sl.forEach(function(s,k){
      if(k===cur||filmPick.indexOf(s)>=0) out.push(k);});
    return out.length>1?out:[];
  }
  /* copies just put in are picked, and you are on the first of them */
  function filmPickNew(copies){
    filmPick=copies.slice(1);filmPickPres=pres;filmPickOn=copies[0];
    cur=pres.slides.indexOf(copies[0]);
    activePane=-1;selAnnot=null;selSet=[];
  }
  /* What a menu or a ribbon button is about: the slide sorter's picks while
     it is open, which are its own, else the strip's. */
  function filmMeant(i){
    var p=($('#deck-overview')&&ovwPicks)?ovwPicks():filmPickIdx();
    return p.length>1&&p.indexOf(i)>=0?p:[i];
  }
  function filmPickClear(){
    if(!filmPick.length) return;
    filmPick=[];filmPickPaint();
  }
  function filmPickClick(at,range){
    var sl=pres.slides||[];
    if(!sl[at]) return false;
    filmPickIdx();                       /* (an old one goes) */
    filmPickPres=pres;filmPickOn=sl[cur];
    slidePicked=true;
    if(range){
      var a=Math.min(cur,at),b=Math.max(cur,at);
      filmPick=[];
      for(var k=a;k<=b;k++) if(k!==cur) filmPick.push(sl[k]);
    } else if(at===cur){
      /* the slide you are on leaves the pick: you stand on the next */
      if(!filmPick.length) return false;
      var nx=sl.indexOf(filmPick.shift());
      if(nx>=0){cur=nx;filmPickOn=sl[nx];
        activePane=-1;selAnnot=null;selSet=[];
        refreshNav();}
    } else {
      var p=filmPick.indexOf(sl[at]);
      if(p>=0) filmPick.splice(p,1); else filmPick.push(sl[at]);
    }
    var layer=stage.querySelector('.annot-layer');
    if(layer) selectAnnot(layer,null);
    filmPickPaint();
    return true;
  }
  /* the run from the slide you are on, one slide longer or shorter */
  function filmPickStep(d){
    var p=filmPickIdx(),to=(!p.length?cur:p[0]<cur?p[0]:p[p.length-1])+d;
    if(!pres.slides[to]||(typeof pzStepOK==='function'&&!pzStepOK(to)))
      return;
    filmPickClick(to,true);
    var r=$('#film-list .film-row[data-idx="'+to+'"]');
    if(r) r.scrollIntoView({block:'nearest'});
  }
  /* the picked rows wear it, and the bar says what can be done */
  function filmPickPaint(){
    var on=filmPickIdx(),set={};
    on.forEach(function(k){set[k]=1;});
    $$('#film-list .film-row').forEach(function(r){
      r.classList.toggle('picked',!!set[r.dataset.idx]);});
    var bar=$('#film-pickbar'); if(!bar) return;
    bar.hidden=!on.length;
    var t=$('#film-pick-n');
    if(t) t.textContent=on.length+' slides';
  }
  /* a picked master brings its versions, so a group is never split */
  function filmWithAlts(ix){
    var out=[];
    ix.forEach(function(k){
      var r=altRun(k);
      if(r&&r.at===k){for(var j=0;j<r.n;j++) out.push(k+j);}
      else out.push(k);
    });
    return out.filter(function(k,n){return out.indexOf(k)===n;})
      .sort(function(a,b){return a-b;});
  }
  /* Slides taken out: the slide that was open (`keep`) stays open, with
     what is selected on it. Gone itself, the slide now in its place opens
     with nothing selected: a selection is numbers on one slide, and on
     another it would be an object nobody chose. */
  function slideStays(keep){
    var at=pres.slides.indexOf(keep);
    if(at>=0){cur=at;return;}
    cur=Math.max(0,Math.min(cur,pres.slides.length-1));
    activePane=-1;selAnnot=null;selSet=[];
  }
  /* ...and one moved, then opened: what was selected on another is not */
  function slideOpened(to,keep){
    cur=to;
    if(pres.slides[to]!==keep){activePane=-1;selAnnot=null;selSet=[];}
  }
  function delSlides(ix){
    var sl=pres.slides||[];
    ix=filmWithAlts(ix);
    if(ix.length<2) return delSlide(ix[0]);
    if(typeof isLogbook==='function'&&isLogbook()) return delSlide(ix[0]);
    if(ix.length>=sl.length){
      toast('A presentation keeps at least one slide',5000);return false;}
    if(ix.some(function(j){return partGuardMove(j);})) return false;
    histSettle();
    for(var k=ix.length-1;k>=0;k--) sl.splice(ix[k],1);
    cur=Math.max(0,Math.min(ix[0],sl.length-1));
    filmPick=[];activePane=-1;selAnnot=null;selSet=[];
    normSections();markDirty();refresh();
    toast(ix.length+' slides deleted. Ctrl+Z brings them back',5000);
    return true;
  }
  function dupSlides(ix){
    var sl=pres.slides||[];
    ix=filmWithAlts(ix);
    if(!ix.length||slideNone('duplicate')) return;
    var last=ix[ix.length-1],from=ix.map(function(k){return sl[k];});
    var copies=slideCopiesAt(from.map(function(c){return {s:c,was:c};}),last);
    if(!copies.length) return;
    filmPickNew(copies);
    normSections();markDirty();refresh();
    toast(copies.length+' slides copied, after slide '+slideNo(last),5000);
  }
  /* a switch of a slide, for several: on for all of them, or off when every
     one has it already */
  function markSlides(ix,key){
    var ss=ix.map(function(k){return pres.slides[k];}).filter(Boolean);
    var on=!ss.every(function(s){return s[key];});
    ss.forEach(function(s){if(on) s[key]=1; else delete s[key];});
    markDirty();refresh();
    return on;
  }
  function hideSlides(ix){
    toast(ix.length+' slides '+(markSlides(ix,'hide')
      ?'hidden when presenting':'shown again'),5000);
  }
  function optSlides(ix){
    toast(ix.length+' slides are '+(markSlides(ix,'opt')
      ?'optional. Running late skips them':'no longer optional'),5000);
  }
  /* the pick moved as one block, in its order, to before `to` (an index
     of the list as it stands), into section `sec` */
  function moveSlidesTo(ix,to,sec){
    var sl=pres.slides;
    ix=filmWithAlts(ix);
    if(typeof partGuardMove==='function'
       &&ix.some(function(k){return partGuardMove(k,sec);})) return;
    var keep=sl[cur],block=ix.map(function(k){return sl[k];});
    var before=sl[to];
    while(before&&block.indexOf(before)>=0){to++;before=sl[to];}
    for(var k=ix.length-1;k>=0;k--) sl.splice(ix[k],1);
    var at=before?sl.indexOf(before):sl.length;
    block.forEach(function(s,n){
      if(sec) s.sec=sec; else delete s.sec;
      sl.splice(at+n,0,s);
    });
    cur=Math.max(0,sl.indexOf(keep));
    normSections();markDirty();refresh();
  }
  /* an untitled slide's thumbnail says nothing under it, since the picture
     shows it is empty. Headings mode and the lists with no picture (links,
     find, history) keep "empty slide". */
  function filmStripText(s){
    var t=filmText(s);
    return (t==='empty slide'&&filmMode()!=='head')?'':t;
  }
  function sectionPos(i){
    var runs=sectionRuns();
    for(var k=0;k<runs.length;k++){
      var r=runs[k];
      if(i>=r.at&&i<r.at+r.n)
        return {n:i-r.at+1,of:r.n,id:r.id,name:r.name};
    }
    return {n:i+1,of:(pres.slides||[]).length,id:'',name:''};
  }
  function moveSlideToSection(i,id){
    if(typeof partGuardMove==='function'&&partGuardMove(i,id)) return;
    var runs=sectionRuns(),r=null,j,to;
    for(j=0;j<runs.length;j++) if(runs[j].id===id) r=runs[j];
    /* a tag on its own would break contiguity, so the slide moves to the
       end of that section's run — re-tagging without moving is the bug
       normSections would then immediately have to undo */
    to=r?(r.at+r.n):pres.slides.length;
    var many=filmMeant(i);
    if(many.length>1){moveSlidesTo(many,to,id);return;}
    var keep=pres.slides[cur];
    var moved=pres.slides.splice(i,1)[0]; if(!moved) return;
    if(to>i) to--;
    if(id) moved.sec=id; else delete moved.sec;
    pres.slides.splice(to,0,moved);
    slideOpened(to,keep);normSections();markDirty();refresh();
  }
  /* several slides made a section of their own, in their order, after the
     one the first of them is in */
  function sectionFromSlides(ix){
    var sl=pres.slides,at=ix[0],pid='';
    ix.forEach(function(k){pid=pid||partOfSlide(sl[k]);});
    if(pid){toast(partSays(pid),7000);return;}
    if(ix.some(function(k){return partGuardMove(k,'');})) return;
    var r=sectionRuns().filter(function(q){
      return at>=q.at&&at<q.at+q.n;})[0];
    if(r.id&&filmWithAlts(ix).length===r.n&&ix.every(function(k){
        return k>=r.at&&k<r.at+r.n;})){
      toast('Those slides are the section \u201c'+r.name+'\u201d already',5000);
      return;
    }
    askText({title:'New section from the selected slides',
      value:'New section',ok:'Create',
      what:ix.length+' slides become a section of their own'
        +(r.id?', after \u201c'+r.name+'\u201d':'')+'. Ctrl+Z puts them back.'},
    function(v){
      v=(v==null)?'':String(v).trim();
      if(!v) return;
      var id=secId();
      secMap()[id]={name:v};
      moveSlidesTo(ix,r.at+r.n,id);
      toast('\u201c'+v+'\u201d is a section of '+ix.length+' slides. Ctrl+Z puts '
        +'them back',5000);
    });
  }
  /* A whole-section drop is a different move: lift the run out and put it
     back at a divider boundary. `cur` is found again by identity
     afterwards, since the single-slide path's four-branch arithmetic does
     not generalise to moving n slides at once.

     Named moveSectionTo, not moveSection: deck/ is one scope across many
     files, so two declarations of a name are not two functions, the later
     one wins. */
  function moveSectionTo(id,beforeAt){
    var runs=sectionRuns(),r=null,i;
    for(i=0;i<runs.length;i++) if(runs[i].id===id) r=runs[i];
    if(!r||(beforeAt>=r.at&&beforeAt<=r.at+r.n)) return;
    var keep=pres.slides[cur];
    var block=pres.slides.splice(r.at,r.n);
    var to=beforeAt>r.at?beforeAt-r.n:beforeAt;
    for(i=0;i<block.length;i++) pres.slides.splice(to+i,0,block[i]);
    var k=pres.slides.indexOf(keep);
    cur=k<0?0:k;
    normSections();markDirty();refresh();
  }
  var draggingSlide=-1,draggingSec=null,draggingPick=null;
  /* One divider row. Deliberately not class `film-row` and deliberately
     without a data-idx: refreshThumb looks up
     '.film-row[data-idx="N"]' and takes the first match, so a divider
     wearing either would quietly collect a slide's thumbnail. */
  function secRow(r){
    /* the talk's own slides, in a talk of parts, head themselves */
    if(!r.id&&r.own&&typeof partTalkRow==='function') return partTalkRow(r);
    var el=document.createElement('div');
    el.className='film-sec'+(r.fold?' folded':'');
    el.dataset.sec=r.id;el.dataset.at=r.at;
    el.draggable=true;
    el.title='Click to go to these slides, drag to move all of them';
    var f=document.createElement('button');
    f.className='film-sec-fold';
    f.innerHTML=r.fold?'&#9656;':'&#9662;';
    f.title=r.fold?'Show these slides':'Hide these slides in the list';
    f.addEventListener('click',function(e){
      e.stopPropagation();foldSection(r.id,!r.fold);});
    el.appendChild(f);
    /* the section's colour, as a dot before its name. Visible on every
       divider, so the cycle is discoverable without a menu; click to
       choose one, and the divider's menu puts it back. */
    var dot=document.createElement('button');
    dot.className='film-sec-dot';dot.type='button';
    var sc=sectionColorFor(pres.slides[r.at]||{sec:r.id});
    dot.style.background=sc||'transparent';
    dot.title='Change the section’s colour';
    dot.setAttribute('aria-label','Section colour');
    dot.addEventListener('click',function(e){
      e.stopPropagation();
      var inp=document.createElement('input');
      inp.type='color';inp.value=/^#[0-9a-f]{6}$/i.test(sc)?sc:'#4fb3d9';
      inp.addEventListener('change',function(){
        setSectionColor(r.id,inp.value);});
      cpWellOpen(inp,dot);
    });
    el.appendChild(dot);
    var t=document.createElement('span');
    t.className='film-sec-t';t.textContent=r.name;
    /* a part says so on its divider, in words, and the words open the
       Parts view */
    var lk0=(typeof partLink==='function')?partLink(r.id):null;
    /* with In thumbnails off (the Presentations tab) a part's divider is a
       section's; hover still says what it is */
    var lkd=(lk0&&(typeof pzThumbsOn!=='function'||pzThumbsOn()))?lk0:null;
    if(lk0&&!lkd) el.title='Linked from “'+lk0.deck+'”';
    /* in a talk of presentations a section is one, headed as the others
       are (the talk's own slides' block, partTalkRow), with its colour on
       it */
    if(!lkd&&typeof partTalkHeads==='function'&&partTalkHeads()){
      el.classList.add('linked','film-own-sec');
      el.style.setProperty('--part-c',sc||'var(--accent)');
    }
    if(!lkd) el.appendChild(t);
    if(lkd){
      /* ...and it is a heading of its own, not a section's label: a band
         of its colour, the presentation's mark, and its name in sentence
         case over where it lives */
      el.classList.add('linked');
      el.style.setProperty('--part-c',sc||'var(--accent)');
      /* two lines (deck.css lays them out): the colour, the name and the
         count; then what it is, in two quiet words. No mark, no file name
         and no update arrows; where it lives is shown on hover. */
      el.appendChild(t);
      var pb=document.createElement('span');
      pb.className='film-sec-part film-part-kind';
      /* "linked", the same word as on its tab */
      pb.textContent='linked';
      el.appendChild(pb);
      el.title='Linked from “'+lkd.deck+'”';
    }
    var n=document.createElement('span');
    n.className='film-sec-n';
    /* the count is the whole point of a collapsed section — a divider
       that hides four slides and does not say four is just a deck with
       slides missing */
    n.textContent=r.fold?(r.n+' collapsed'):String(r.n);
    el.appendChild(n);
    var ctr=document.createElement('span');ctr.className='film-ctr';
    /* rename only: removing the divider would merge two presentations in
       one click. A linked heading is a presentation; any other is the
       section that Add section made. */
    [[bic('pen'),function(){renameSection(r.id);},
      lk0?'Rename this presentation':'Rename this section']]
      .forEach(function(p){
        var b=document.createElement('button');b.className='film-mini';
        b.innerHTML=p[0];b.title=p[2];
        b.setAttribute('aria-label',p[2]);
        b.addEventListener('click',function(ev){
          ev.stopPropagation();p[1]();});
        ctr.appendChild(b);
      });
    el.appendChild(ctr);
    el.addEventListener('dragstart',function(e){
      draggingSec=r.id;el.classList.add('dragging');
      try{e.dataTransfer.setData('text/plain','sec-'+r.id);}catch(err){}
      try{e.dataTransfer.setDragImage(el,12,12);}catch(err){}
      e.dataTransfer.effectAllowed='move';
    });
    el.addEventListener('dragend',function(){
      draggingSec=null;el.classList.remove('dragging');clearFilmMarks();});
    el.addEventListener('contextmenu',function(ev){
      ev.preventDefault();openFilmMenu(r.at,ev,r);});
    /* a heading opens its run, as its sheet tab does: the slide you left
       it on this session, else its first. (The fold, the colour, the
       part's link and the buttons keep their own clicks.) */
    el.addEventListener('click',function(ev){
      if(ev.target.closest&&ev.target.closest('button,input')) return;
      filmSecGo(r);
    });
    return el;
  }
  function filmSecGo(r){
    var mem=(typeof shtAt!=='undefined'&&pres&&shtAt[pres.name])||{};
    /* a run of the talk's own is kept under its sheet key */
    var to=r.at+Math.max(0,Math.min(r.n-1,mem[r.own||r.id]||0));
    if(to!==cur) go(to);
  }
  function syncFilmBuild(i){
    var row=$('#film-list .film-row[data-idx="'+i+'"]');
    var s=pres.slides[i];if(!row||!s) return;
    /* redrawn here: never kept as it was filed. Its picture is still what
       it was filed with (_fk), so the next build can keep the row and count
       its clicks again (filmSameBut) */
    row._key=null;
    filmMarks(row,s);
  }
  /* the row's count of clicks, from the slide as it is now */
  function filmMarks(row,s){
    var marks=row.querySelector('.film-marks'),tag=row.querySelector('.film-mark.anim');
    var n=slideStops(s);
    if(!n){
      if(tag) tag.remove();
      if(marks&&!marks.childNodes.length) marks.remove();
      return;
    }
    if(!marks){
      marks=document.createElement('span');marks.className='film-marks';
      row.querySelector('.film-label').appendChild(marks);
    }
    if(!tag){
      tag=document.createElement('span');tag.className='film-mark anim';
      marks.appendChild(tag);
    }
    tag.textContent='▸'+n;
    tag.title=n+(n===1?' click':' clicks')+' on this slide';
  }
  function renderFilm(){
    var list=$('#film-list');
    if(slideArm) syncMatchBar();   /* it names a slide by its number */
    /* the part the slide on screen is in opens and the others close, by
       the rule. Decided before the move-the-mark shortcut, whose stamp
       then sees the folds that changed. */
    var refold=(typeof partAutoFold==='function')&&partAutoFold();
    /* ...and the part you reach stays where it was on screen. A part above
       it closing takes its rows away, and the heading you just clicked
       would slide up from under the pointer. Read now, put back after the
       build, where the scroll is restored. */
    var anchor=refold&&list?filmAnchorRead(list):null;
    /* the sheet tab on screen follows the slide, on the rebuild and on a
       slide change that only moves the mark */
    if(typeof shtRender==='function') shtRender();
    filmSecSync();
    if(filmNav&&filmMoveMark(list)){filmPickPaint();return;}
    if(ovwDrawSoon) ovwDrawSoon();
    filmStamp=null;   /* a build that throws part-way is no base to move on */
    /* The strip stays where it was scrolled. Emptying the list zeroes its
       scrollTop, and every repaint empties it (a thumbnail click, a new
       slide, an edit). So the position is read first and put back after,
       and the current slide is then brought on screen only when it is off
       it, by the least that does (filmKeepCurrent). */
    var keepTop=list.scrollTop,keepLeft=list.scrollLeft;
    /* ---- The strip keeps its rows ----
       A row is kept under a key made of everything it is drawn from
       (filmRowKey: the slide as JSON, the deck's look, the view, what its
       figures are drawn from (filmRefGens), its place in a group or a
       fold). A row whose key comes round again is moved into the new list
       as it is, and only its number, its index and the current mark are
       brought up to date. Then the list is changed by the least that gets
       it there (filmReconcile), so the rows that stayed are never taken
       out and put back. Rebuilding every row after each edit is slow on
       long decks. A row's handlers read its index off the row, never out
       of the loop, because a kept row can be standing somewhere else
       now. */
    var old=filmRows,next=new Map(),nodes=[],taken=new Set(),byIdx=null;
    /* the strip changes its rows, so a context menu left open is
       holding an index into rows that may mean another slide now */
    var om=$('#film-menu'); if(om) om.remove();
    /* Headers are inserted into the flat loop rather than the loop being
       rewritten sections-outer / slides-inner. `i` stays the array index,
       which is what keeps the numbers global (1..n straight through every
       section) and keeps row.dataset.idx equal to the array index —
       refreshThumb and the drop maths both read it back. */
    var runs=sectionRuns(),head={},fold={},secOrd=filmSecOrds(runs);
    /* in a talk of parts, its own slides head themselves too */
    if(typeof partStripRuns==='function') partStripRuns(runs);
    /* Headings in the thumbnails off means no headings: a section's divider
       is a presentation's heading, and with no heading to open it nothing
       stays folded */
    var heads=typeof pzThumbsOn!=='function'||pzThumbsOn();
    if(heads) runs.forEach(function(r){
      if(r.id||r.own) head[r.at]=r;
      if(r.fold) for(var k=r.at;k<r.at+r.n;k++) fold[k]=1;
    });
    /* one presentation at a time: the others are not drawn, and neither
       are their headings. A line marks where the next one begins, where no
       heading says so already. Numbers start from 1 in each, as the pages
       have them (pzMark().renum). */
    var apart=(typeof pzApartRun==='function')?pzApartRun():null;
    var lines=!apart&&typeof pzLinesOn==='function'&&pzLinesOn();
    var renum=typeof pzMark==='function'&&pzMark().renum;
    var lineAt={},numBase={},base0=0;
    if(lines||renum){
      var rn=lines?pzRunNames():{};
      runs.forEach(function(r){
        if(renum) numBase[r.at]=1;
        if(lines&&r.at>0&&!head[r.at]) lineAt[r.at]=rn[r.at]||{name:r.name};
      });
    }
    /* the mode is stamped once on the list and the CSS branches off it,
       the way applyTab() stamps data-off — not a style per row, and not
       on the body or the deck */
    var fv=filmMode();
    if(list.getAttribute('data-fv')!==fv) list.setAttribute('data-fv',fv);
    miniHNow=miniH();
    var base=filmKeyBase(fv),lazy=filmLazyOK(list),no=0;
    /* a logbook's pages by the numbers on them */
    var pgNos=(typeof lbPageTexts==='function')?lbPageTexts():null;
    /* the strip draws after the stage in some orders and before it in
       others, so the slide '@section' colours resolve against is left as
       it was found (the render funnels set it, and a strip that keeps most
       of its rows would otherwise leave an unpredictable last one) */
    var paintWas=paintSlide;
    pres.slides.forEach(function(s,i){
      var ar=altRun(i),isAlt=!!(ar&&i>ar.at);
      /* slideNo(i), counted as the loop goes rather than from the top
         for every row */
      if(numBase[i]) base0=no;
      if(!isAlt) no++;
      if(apart&&(i<apart.at||i>=apart.at+apart.n)) return;
      if(head[i]) nodes.push(filmSecRowKept(head[i],old,next,base));
      if(lineAt[i]) nodes.push(filmPzLine(lineAt[i]));
      /* the current slide is drawn even inside a folded section: it is
         where you are standing, and it is also the row refreshThumb goes
         looking for on every edit — hide it and the live thumbnail dies */
      if(fold[i]&&i!==cur) return;
      /* an alternative hides under its main unless the group is open, or
         it is the slide you are on */
      if(isAlt&&!altOpen[ar.gid]&&i!==cur) return;
      var filmCut=activeCut(),skipped=slideSkipped(i);
      /* the current slide's inline pane editor (notebook view) is live,
         and is built fresh every time, as it always was */
      var editor=(i===cur&&mode==='create'&&s.layout!=='title');
      var key=editor?null:filmRowKey(base,s,s.sec?secOrd[s.sec]:'',
        [fold[i]?1:0,skipped?1:0,isAlt?(i-ar.at)+'/'+no:'',
         ar?ar.n+(altOpen[ar.gid]?'+':'-'):''].join(','));
      var kept=key?filmTake(old,key):null;
      /* A slide whose clicks alone changed keeps its row. The key is the
         slide as JSON, so applying an animation to many slides (or undoing
         it) would miss every row and redraw every thumbnail. The picture
         draws nothing of an animation (miniDiagram), so the row that stood
         at this index, filed from a slide that differs from this one only
         in its entrances, exits and focuses, is kept and its count of
         clicks redone. */
      if(!kept&&key&&s.layout!=='title'){
        if(!byIdx){
          byIdx={};
          old.forEach(function(rows){rows.forEach(function(r){
            if(r._fk&&!taken.has(r)) byIdx[r.dataset.idx]=r;});});
        }
        var cand=byIdx[i];
        if(cand&&!taken.has(cand)&&filmSameBut(cand,key,s)){
          kept=cand;kept._key=key;kept._fk=key;
          if(kept._ph) kept._js=key.split('\u0001')[FILM_AT];
          filmMarks(kept,s);
        }
      }
      if(kept){
        taken.add(kept);
        filmRowMoved(kept,i,isAlt?null:pgNos?pgNos[i]:no-base0);
        filmPut(next,key,kept);nodes.push(kept);
        return;
      }
      var row=document.createElement('div');
      row.className='film-row'+(i===cur?' current':'')
        +(fold[i]?' peek':'')+(s.sec?' in-sec':'')
        +(s.opt?' opt':'')+(s.hide?' hid':'')+(skipped&&!isAlt?' cut':'')
        +(isAlt?' alt':'')+(ar&&!isAlt?' has-alt':'');
      row.dataset.idx=i;
      /* a logbook's page holds its share of flowing words, so it is not
         moved on its own (its section is, by its heading) */
      row.draggable=!(typeof isLogbook==='function'&&isLogbook());
      /* a row says only what sets its slide apart */
      var rowTips=[];
      if(s.opt) rowTips.push('Optional: Running late can skip this slide');
      if(s.hide) rowTips.push('Hidden: the show skips this slide');
      else if(skipped) rowTips.push(filmCut&&!inCut(s,filmCut)
        ?'Not shown in the “'+((cutMap()[filmCut]||{}).name||filmCut)
          +'” custom show'
        :'Skipped by Running late');
      if(rowTips.length) row.title=rowTips.join('\n');
      row.addEventListener('contextmenu',function(ev){
        ev.preventDefault();openFilmMenu(+row.dataset.idx,ev,null);});
      row.addEventListener('dragstart',function(e){
        var at=+row.dataset.idx;   /* a kept row can stand anywhere now */
        draggingSlide=at;
        var pk=filmPickIdx();
        draggingPick=pk.indexOf(at)>=0?pk:null;
        row.classList.add('dragging');
        try{e.dataTransfer.setData('text/plain','slide-'+at);}
        catch(err){}
        /* drag the ROW as the ghost — the browser otherwise picks up the
           figure <img> inside the thumbnail as the drag image/payload */
        try{e.dataTransfer.setDragImage(row,12,12);}catch(err){}
        e.dataTransfer.effectAllowed='move';
      });
      row.addEventListener('dragend',function(){
        draggingSlide=-1;draggingPick=null;
        row.classList.remove('dragging');
        clearFilmMarks();
      });
      row.dataset.lvl=headLevel(s);
      var lbl=document.createElement('div');lbl.className='film-label';
      var num=document.createElement('span');num.className='film-n';
      /* mains are numbered as the talk counts them; an alternative shows a
         bullet where a number would be */
      num.textContent=isAlt?'\u2022':pgNos?pgNos[i]:(no-base0);
      lbl.appendChild(num);
      if(editor){
        /* notebook view: the current slide is the big inline pane editor
           (paired with your visible notebook cells to fill it). In slide
           view the CANVAS is the single editor, so the strip stays thumbnails */
        var view=document.createElement('div');view.className='film-view';
        view.appendChild(buildSlideEditor(s));
        lbl.appendChild(view);
      } else if(fv!=='head'){
        /* in headings mode no thumbnail is BUILT, rather than one being
           built and hidden: miniDiagram emits an <img> per figure, a real
           <table> per table and an <svg> per slide, and a sixty-slide
           deck should not pay for all of that to draw a list of names */
        /* ...and away from the current slide it is built as it comes
           into view (filmLazyIO), in a box of the same size and colour */
        lbl.appendChild((!lazy||Math.abs(i-cur)<=FILM_NEAR)?miniOf(s)
          :filmLazyBox(s,row,list));
      }
      var tt=document.createElement('span');tt.className='film-t';
      tt.textContent=filmStripText(s);lbl.appendChild(tt);
      var marks=document.createElement('span');marks.className='film-marks';
      function mark(cls,text,title){
        var tag=document.createElement('span');
        tag.className='film-mark '+cls;tag.textContent=text;tag.title=title;
        marks.appendChild(tag);
      }
      if(s.opt) mark('opt','optional','Running late can skip this slide');
      if(s.hide) mark('hid','hidden','The show skips this slide (Present › Hide slide)');
      /* the main wears the group's pill, and the pill is the fold toggle
         (secRow's chevron in the marks row's clothes), not a control over
         the thumbnail. An alternative says what it is instead of "not
         shown". */
      if(ar&&!isAlt){
        var open=!!altOpen[ar.gid];
        var pill=document.createElement('button');
        pill.type='button';
        pill.className='film-mark alt-pill';
        pill.textContent=(open?'\u25be ':'\u25b8 ')+ar.n+' versions';
        pill.title=(open?'Hide':'Show')+' the other versions of this slide';
        pill.addEventListener('click',function(e){
          e.stopPropagation();
          if(open) delete altOpen[ar.gid]; else altOpen[ar.gid]=1;
          renderFilm();
        });
        marks.appendChild(pill);
        if(open) mark('alt',(s.label||'Version 1')+' (main)',
          'The main version: presenting and every export show it');
      }
      if(isAlt){
        mark('alt',s.label||('Version '+(i-ar.at+1)),
          'A version of slide '+slideNo(ar.at)+'. The show skips it and '
          +'shows the main version.');
        var prm=document.createElement('button');
        prm.type='button';prm.className='film-mark alt-pill alt-promote';
        prm.textContent='\u2191 Promote';
        prm.title='Show this version when presenting';
        prm.addEventListener('click',function(e){
          e.stopPropagation();starVersion(+row.dataset.idx);});
        marks.appendChild(prm);
      }
      /* each version shown in the group can be deleted where it is
         listed, the master too (the next version takes its place) */
      if(isAlt||(ar&&altOpen[ar.gid])){
        var vdl=document.createElement('button');
        vdl.type='button';vdl.className='film-mark alt-pill alt-del';
        vdl.textContent='✕ Delete';
        vdl.title='Delete this version';
        vdl.addEventListener('click',function(e){
          e.stopPropagation();delSlide(+row.dataset.idx);});
        marks.appendChild(vdl);
      }
      /* how many builds the slide has, as a count rather than a dot: it is
         what you want to know before clicking into the slide. */
      /* The number the space bar will use. It is slideStops, the length of
         flipPlan, the sequence playback actually walks. Counting only
         anim-order builds (slideBuildSteps) would report nothing on a
         slide whose whole reveal is a flip book or a chart built by
         series. */
      var nbuild=slideStops(s);
      if(nbuild) mark('anim','▸'+nbuild,
        nbuild+(nbuild===1?' click':' clicks')+' on this slide'
        +'\nOpen Animation to see the order');   /* as syncFilmBuild says */
      /* (a hidden slide says "hidden" above; "not shown" would be the
         same fact twice) */
      if(skipped&&!isAlt&&!s.hide) mark('cut','not shown',filmCut&&!inCut(s,filmCut)
        ?'Not shown in the “'+((cutMap()[filmCut]||{}).name||filmCut)
          +'” custom show'
        :'Skipped by Running late');
      /* how many open comments the slide has, with the speech bubble the
         pane and the markers wear */
      var ncm=(typeof cmtOpen==='function')?cmtOpen(s):0;
      if(ncm){
        var cmk=document.createElement('span');
        cmk.className='film-mark cmt';
        cmk.innerHTML=bic('comment')+' '+ncm;
        cmk.title=ncm+' comment'+(ncm===1?'':'s');
        marks.appendChild(cmk);
      }
      /* a slide that speaks, and for how long */
      if(typeof narrOf==='function'&&narrOf(s)){
        var nmk=document.createElement('span');
        nmk.className='film-mark narr';
        nmk.innerHTML=bic('mic')+' '+mediaClock(narrOf(s).dur);
        nmk.title='This slide has recorded narration';
        marks.appendChild(nmk);
      }
      if(marks.childNodes.length) lbl.appendChild(marks);
      /* While armed the thumbnail is a target, not a destination, and
         every row is one, including the current slide, so this listener is
         not conditional on i!==cur */
      lbl.addEventListener('click',function(ev){
        var at=+row.dataset.idx;   /* a kept row can stand anywhere now */
        if(slideMatchHit(at)) return;
        if((ev.ctrlKey||ev.metaKey||ev.shiftKey)
           &&filmPickClick(at,ev.shiftKey)) return;
        filmPickClear();
        /* A thumbnail click selects the slide, even when it is already
           current. Otherwise an object selection survives the click and
           Ctrl+C / Delete still act on that object instead of the
           thumbnail just chosen. */
        slidePicked=true;
        if(at===cur){
          var layer=stage.querySelector('.annot-layer');
          if(layer) selectAnnot(layer,null);
          else {selAnnot=null;selSet=[];showFmt();}
          return;
        }
        cur=at;activePane=-1;selAnnot=null;selSet=[];refreshNav();});
      /* No controls on the row. Buttons over the thumbnail on hover would
         make it hard to click. Reordering is the drag the row already is;
         Duplicate and Delete are on Home; and the right-click menu keeps
         every one of them, move included. */
      row.appendChild(lbl);
      if(key){
        /* drawing a title slide fills in its title's defaults
           (titleProps, and filmLazyBox asks for them as the drawing
           would), so it is filed under what it is now */
        if(s.layout==='title')
          key=filmRowKey(base,s,s.sec?secOrd[s.sec]:'',
            key.slice(key.lastIndexOf('\u0002')+1));
        row._key=key;row._fk=key;row._pj=null;filmPut(next,key,row);
      }
      nodes.push(row);
    });
    paintSlide=paintWas;
    filmReconcile(list,nodes);
    /* the rows that did not come round again are gone from the list, so
       their boxes no longer wait to be drawn */
    old.forEach(function(rows){rows.forEach(function(r){
      if(!taken.has(r)) filmUnlazy(r);});});
    filmRows=next;
    list.scrollTop=keepTop;list.scrollLeft=keepLeft;
    if(anchor) filmAnchorPut(list,anchor);
    filmKeepCurrent(list);
    filmNums=numsNow('by');
    var car=altRun(cur);
    filmStamp={list:list,pres:pres,slides:pres.slides,
      ids:pres.slides.slice(),key:filmStampKey(),cur:cur,
      w:filmRoom(list),     /* after filmKeepCurrent's layout: free */
      only:!!(fold[cur]||(car&&cur>car.at&&!altOpen[car.gid])||apart)};
    /* the Home buttons follow the slide you are on. Synced here, at the
       end of the one repaint every change of `cur` goes through (the strip
       click, the arrows, go(), undo), rather than in renderCreate, which
       the strip's own click does not reach. */
    if(typeof syncHomeDoors==='function') syncHomeDoors();
    /* a logbook page's versions, on its thumbnail */
    if(typeof lbFilmBadges==='function') lbFilmBadges();
    /* the Present tab's version strip follows the deck (a new deck, or a
       cut chosen, renamed or deleted, all come through here) */
    if(typeof cutsSync==='function') cutsSync();
    filmPickPaint();
    filmAltsSync();
  }
  /* The strip's Versions button: there only when a slide has versions,
     and it opens or shuts every group at once */
  function filmAltsSync(){
    var b=$('#film-alts'); if(!b) return;
    var has=altAny();
    if(b.hidden===has) b.hidden=!has;
    if(!has) return;
    var open=Object.keys(altOpen).length>0;
    var t=open?'Hide versions':'Show versions';
    if(b.dataset.say!==t){
      b.dataset.say=t;b.innerHTML=bic('versions')+' '+t;
      b.title=open?'Hide the other versions of each slide'
        :'Show every version of each slide';
    }
  }
  /* the current row, on screen, and only when it is not. A row you can
     already see is left where it is; one that is off the edge (a new slide
     at the end, the arrow keys, undo) comes in by the least that shows it,
     never to the top. */
  /* ...in the frame's own layout, for a slide change (filmMoveMark). A
     measure made right after the mark moved would lay the page out once
     more before renderSlide lays it out again. An animation-frame callback
     runs before that frame is drawn, so the strip is already scrolled to
     the row in the first frame that shows it, and the measure reuses the
     layout that frame needs. */
  var filmKeepFrame=null,filmKeepList=null;
  function filmKeepCurrentSoon(list){
    filmKeepList=list;
    if(filmKeepFrame!=null) return;
    filmKeepFrame=requestAnimationFrame(function(){
      filmKeepFrame=null;
      var l=filmKeepList;filmKeepList=null;
      if(l&&l.isConnected) filmKeepCurrent(l);
    });
  }
  /* what the strip keeps still when the fold rule moves the parts: the
     heading of the run the slide on screen is in (in the talk's own
     slides, its row), if it is on screen at all. One off screen is brought
     in by filmKeepCurrent, as any row is. */
  function filmAnchorSel(){
    var s=pres.slides[cur],sid=(s&&s.sec)||'';
    if(sid) return '.film-sec[data-sec="'+String(sid).replace(/["\\]/g,'\\$&')+'"]';
    /* the talk's own run, where it heads itself: the heading you clicked
       stays put, as a part's does */
    if(typeof partTalkHeads==='function'&&partTalkHeads()
       &&partTalkHasParts())
      return '.film-talk[data-own="'+partOwnKeyAt(cur)+'"]';
    return '.film-row[data-idx="'+cur+'"]';
  }
  /* The strip lies along the bottom (05b-docks.js): the same rows, in a
     row. What reads or moves it down the column does so along it: the
     names of a rect's near and far sides, and of the scroll. */
  function filmFlat(){
    return mode==='edit'&&deckEl.classList.contains('film-bottom');}
  /* what the thumbnails' size is worked out from: the column's width, or
     the row's height */
  function filmRoom(list){
    return filmFlat()?-list.offsetHeight:list.offsetWidth;}
  function filmAxis(){
    return filmFlat()?['left','right','scrollLeft']
      :['top','bottom','scrollTop'];}
  function filmAnchorRead(list){
    var sel=filmAnchorSel(),el=list.querySelector(sel),x=filmAxis();
    if(!el) return null;
    var lr=list.getBoundingClientRect(),er=el.getBoundingClientRect();
    if(!lr.height||er[x[1]]<=lr[x[0]]||er[x[0]]>=lr[x[1]]) return null;
    return {sel:sel,y:er[x[0]]-lr[x[0]]};
  }
  function filmAnchorPut(list,a){
    var el=list.querySelector(a.sel),x=filmAxis();
    if(!el) return;
    list[x[2]]+=el.getBoundingClientRect()[x[0]]
      -list.getBoundingClientRect()[x[0]]-a.y;
  }
  function filmKeepCurrent(list){
    var cr=list.querySelector('.film-row.current'),x=filmAxis();
    if(!cr) return;
    var lr=list.getBoundingClientRect(),rr=cr.getBoundingClientRect();
    if(!lr.height) return;                  /* the strip is not showing */
    if(rr[x[0]]>=lr[x[0]]&&rr[x[1]]<=lr[x[1]]) return;
    if(rr[x[0]]<lr[x[0]]) list[x[2]]-=(lr[x[0]]-rr[x[0]]);
    else list[x[2]]+=(rr[x[1]]-lr[x[1]]);
  }
  /* ---- A slide change moves the mark, not the strip ----
     A slide change (refreshNav) would otherwise come through refresh() ->
     renderCreate() -> renderFilm(), which empties the list and rebuilds
     every row just to move one class from one row to the next. So it moves
     the mark, closes the row menu, scrolls the row into view and syncs the
     Home buttons, and only when nothing the strip draws has changed since
     it was built: the same deck and the same slide objects in the same
     order, no markDirty since (filmGen), the same view (editing mode,
     headings or thumbnails, the cut, Running late, open version groups,
     sections and their folds), the same strip width, and no row on either
     side of the move that is drawn only because it is current (a folded
     section's peek, a closed group's alternative). Anything else is the
     full rebuild, as is every other caller of renderFilm (an edit, a
     fold, a reorder). */
  var filmNav=false,filmStamp=null;
  function filmStampKey(){
    /* deckViewGen: a figure that changed under the strip (a notebook
       reloaded, the kept copies arriving, a version's card) is drawn
       again on the next slide change, rather than at the next edit */
    return [mode,filmMode(),activeCut(),lateFrom,filmGen,deckViewGen,
      JSON.stringify(altOpen),JSON.stringify(pres.sections||null),
      /* the parts the rule folded, which the file does not keep */
      (typeof partFoldNow==='function')?JSON.stringify(partFoldNow()):'',
      /* the binder the deck is shown in, and its open members */
      (typeof binderFilmKey==='function')?binderFilmKey():'',
      /* where the presentations are shown (the Presentations tab) */
      (typeof pzCfg==='function')?JSON.stringify(pzCfg()):'',
      /* the talk's own slides are headed by its name, or by their own */
      pres.name,pres.ownName||''
      ].join('|');
  }
  /* ---- The kept rows (see renderFilm) ----
     filmRows: key -> the rows the last build drew under it (a list,
     because two slides can be alike in every respect). A key is everything
     a row is drawn from, and nothing it is not:
       filmKeyBase  -- what every row shares: the thumbnail size
                       (miniHNow), the view (headings or pictures, the
                       mode, the cut being shown) and the deck's own
                       look (styles, colours, masters, page, types, cuts
                       and links) as JSON, empty and absent counted the
                       same (histState's rule: a `{}` a read made, or a
                       key an undo deleted, is not a change);
       filmThumbKey -- with the base, all a thumbnail is drawn from: the
                       slide as JSON, its section's turn in the colour
                       cycle, what it counts from the other slides
                       (slideNums, 41: a citation's number, a figure's),
                       and what each of its figures is drawn from
                       (filmRefGens: a notebook opened, reloaded or
                       closed, a kept copy stored, a link made or cut, a
                       version's card come, counted where it happened so a
                       change to one notebook's figures redraws only the
                       rows that show them);
       filmRowKey   -- then its place: folded or peeking, skipped, and
                       where it stands in a version group.
     Its index, its number and whether it is current are not in it: those
     are written onto a kept row as it is moved (filmRowMoved). The
     thumbnail reads nothing else (miniDiagram: the slide, the deck, the
     figures, the size), so a new input there must join a key here, or a
     kept row will show the old one. */
  var filmRows=new Map(),FILM_NEAR=6,filmIO=null,filmIOList=null;
  /* Everything beside its own slide that a page may be drawn from, as
     text: the whole file but its slides and what draws nothing (LOOK_NOT,
     and `not`, the caller's own). A key added to the file is in it from
     the start, so nothing kept of a page shows the old one. */
  var LOOK_NOT={slides:1,notes:1,pad:1,emb:1,media:1,
    animRule:1};   /* what new slides get */
  function presLook(not){
    var o={};
    Object.keys(pres).sort().forEach(function(k){
      if(LOOK_NOT[k]||(not&&not[k])) return;
      var v=pres[k];
      if(v==null||(typeof v==='object'&&!Object.keys(v).length)) return;
      /* whether a section is folded is the strip's place, not what any
         row draws (a peeking row says so in its own key): folding one
         keeps every row it does not hide. Nor does how a linked
         presentation stood when it was last read. */
      if(k==='sections'){
        var u={};
        Object.keys(v).forEach(function(id){
          var e=v[id],c={};
          if(e&&typeof e==='object') Object.keys(e).forEach(function(f){
            if(f==='link'&&e.link&&typeof e.link==='object')
              c.link=[e.link.deck,e.link.edit?1:0];
            else if(f!=='fold') c[f]=e[f];});
          else c=e;
          u[id]=c;
        });
        v=u;
      }
      o[k]=v;
    });
    /* a logbook on Auto is drawn in the app's theme */
    return JSON.stringify(o)
      +((typeof lbPageFollowsApp==='function'&&lbPageFollowsApp())
        ?JSON.stringify(appPaper()):'');
  }
  /* (five parts: the slide is the sixth, FILM_AT) */
  function filmKeyBase(fv){
    if(typeof numsFresh==='function') numsFresh();
    /* the deck's page is the shape of every thumbnail with none of its
       own */
    return [miniHNow+'/'+(pres.page||''),fv,mode,activeCut()||'',
      presLook()].join('\u0001');
  }
  /* (the slide as slideText writes it, a picture by a short name;
     typeof: tests lift the key alone) */
  var FILM_AT=5;
  /* An edit draws the thumbnail of the slide it is on again and no other
     (refreshThumb, 10). A slide that counts something from that one -- a
     citation's number, a figure's -- follows in a moment: in the strip,
     whose build keeps every row that reads as it did, in the scrolling
     column and in the row of thumbnails under it. */
  var filmNums=null,numsFollowT=null;   /* what the rows were drawn from */
  function numsFollowSoon(){
    clearTimeout(numsFollowT);
    numsFollowT=setTimeout(function(){
      if(!pres||deckEl.hidden||mode==='view') return;
      if(filmNumsOff()) renderFilm();
      if(svActive()) svNearSoon();
      if(svRailOn()) railPaintSoon(svRail);
    },160);
  }
  function filmNumsOff(){
    var off=false,on=pres.slides[cur];
    if(!filmNums||!filmNums.size) return off;
    numsFresh();
    filmNums.forEach(function(was,s){
      if(!off&&s!==on&&pres.slides.indexOf(s)>=0
         &&slideNums(s,slideText(s))!==was) off=true;});
    return off;
  }
  function filmThumbKey(base,s,sord){
    var t=typeof slideText==='function'?slideText(s):JSON.stringify(s);
    return base+'\u0001'+t+'\u0001'+sord
      +'\u0001'+(typeof slideNums==='function'?slideNums(s,t):'')
      +'\u0001'+filmRefGens(s);
  }
  /* every figure a thumbnail draws -- miniDiagram's cell and flip
     branches, and the name slideTitle reads off a cell: the refs the
     save path embeds -- each with the count of the latest change to
     what it is drawn from (refViewGen) */
  function filmRefGens(s){
    var out='';
    ((s&&s.annots)||[]).forEach(function(a){
      if(!a) return;
      if(a.k==='cell'&&a.ref) out+=refViewGen(a.ref)+',';
      else if(a.k==='flip') flipFrames(a).forEach(function(f){
        if(f&&f.ref) out+=refViewGen(f.ref)+',';});
    });
    return out;
  }
  /* the latest change (viewGens, 10-decks.js) to everything, to the
     figure's notebook, or to its card -- as the ref is written and as
     its notebook files it (an alias by the card's slug). A bare anchor
     is looked for in every notebook and every copy, so for it every
     change counts. ITEMS is read directly: normRef can go and fetch
     the kept copies (embKey), and a key is no place for that. */
  function refViewGen(ref){
    var g=viewGens,r=String(ref),at=r.indexOf('::');
    if(at<0) return g.n;
    var c=refCell(r),it=ITEMS[c],nr=(it&&it.ns)?String(it.ns):c;
    return Math.max(g.all,g.of[r]||0,g.of[r.slice(0,at)]||0,g.of[nr]||0);
  }
  /* each section's turn in the colour cycle ('@section') for every id at
     once, counted as sectionOrdinal counts it: every run with an id takes
     a turn, not every id. A section split in two (a deck that arrived that
     way, until the next normSections joins it) moves the sections after
     it along a colour, and joining it moves them back, so the key must
     move with it or their rows keep the colour they were drawn in. */
  function filmSecOrds(runs){
    var ord={},n=0;
    runs.forEach(function(r){
      if(r.id){if(!(r.id in ord)) ord[r.id]=n;n++;}});
    return ord;
  }
  function filmRowKey(base,s,sord,place){
    return filmThumbKey(base,s,sord)+'\u0002'+place;
  }
  /* whether this row, filed under `fk`, draws what `key` (the slide `s` as
     it is now) would, but for the slide's animations: every part of the
     keys is the same, and the slides are the same once their objects'
     entrances, exits and focuses are set aside (the slide is part
     FILM_AT). The row's own slide, so set aside, is worked
     out once and kept on it (_pj) for next time, so an undo straight after
     an apply reads strings it already has rather than parsing every slide
     again. */
  var FILM_ANIM_KEYS={anim:1,out:1,focus:1};
  function filmSameBut(row,key,s){
    var fk=row._fk;
    if(!fk||!key) return false;
    var a=fk.split('\u0001'),b=key.split('\u0001');
    if(a.length!==b.length||a.length<=FILM_AT) return false;
    for(var k=0;k<a.length;k++) if(k!==FILM_AT&&a[k]!==b[k]) return false;
    var was=row._pj;
    if(was==null){
      try{was=filmPicJson(JSON.parse(a[FILM_AT]));}catch(e){return false;}
      row._pj=was;
    }
    var now=filmPicJson(s);
    if(was!==now) return false;
    row._pj=now;
    return true;
  }
  /* ...and worked out ahead, in idle moments a few rows at a time, for
     the rows whose slides an apply has just changed. The first slide
     change after it then compares strings it already has, rather than
     parsing many slides while you wait. */
  function filmPrimePics(idxs){
    var left=(idxs||[]).slice();
    var ric=window.requestIdleCallback||function(f){
      return setTimeout(function(){f({timeRemaining:function(){return 8;}});},50);};
    function step(dl){
      while(left.length&&dl.timeRemaining()>3){
        var row=$('#film-list .film-row[data-idx="'+left.shift()+'"]');
        if(!row||!row._fk||row._pj!=null) continue;
        var a=row._fk.split('\u0001');
        if(a.length<=FILM_AT) continue;
        try{row._pj=filmPicJson(JSON.parse(a[FILM_AT]));}catch(e){}
      }
      if(left.length) ric(step,{timeout:2000});
    }
    if(left.length) ric(step,{timeout:2000});
  }
  /* the slide as JSON with its objects' animations set aside; the slide
     itself is not touched */
  function filmPicJson(s){
    /* as the key writes a slide (filmThumbKey): a picture is a name in
       the slide read back from a key, and is given the same name here */
    var text=(typeof slideText==='function')?slideText:JSON.stringify;
    if(!s||!Array.isArray(s.annots)) return text(s);
    var c={};
    for(var k in s) if(Object.prototype.hasOwnProperty.call(s,k)) c[k]=s[k];
    c.annots=s.annots.map(function(a){
      if(!a||typeof a!=='object') return a;
      var o={};
      for(var q in a) if(!FILM_ANIM_KEYS[q]) o[q]=a[q];
      return o;
    });
    return text(c);
  }
  /* The sorter draws with the strip's pictures. Returns a function that
     hands back a copy of the strip's thumbnail of a slide, when the strip
     holds one drawn from exactly what the slide is now (the same
     thumbnail key), or null. Asked once per sorter build. A thumbnail with
     ids in it (a gradient's) is never copied, because two copies of an id
     would paint each other's. */
  function filmThumbSource(){
    var by=new Map();
    filmRows.forEach(function(rows,key){
      var at=key.lastIndexOf('\u0002');
      if(at<0||key.charAt(0)==='S') return;
      var tk=key.slice(0,at);
      if(by.has(tk)) return;
      for(var k=0;k<rows.length;k++){
        var d=rows[k]._key===key
          &&rows[k].querySelector('.film-label > .mini-diagram');
        if(d&&!d.classList.contains('mini-lazy')&&!d.querySelector('[id]')){
          by.set(tk,d);return;}
      }
    });
    if(!by.size) return function(){return null;};
    var base=filmKeyBase(filmMode()),ord=filmSecOrds(sectionRuns());
    return function(s){
      var d=s?by.get(filmThumbKey(base,s,s.sec?ord[s.sec]:'')):null;
      return d?d.cloneNode(true):null;
    };
  }
  /* a row whose picture was redrawn since it was filed (refreshThumb,
     syncFilmBuild, a box drawn after its slide changed) no longer says
     what its key says: its _key is cleared and it is never taken */
  function filmTake(map,key){
    var a=map.get(key),r=null;
    while(a&&a.length&&!r){
      r=a.shift();
      if(r._key!==key) r=null;
    }
    if(a&&!a.length) map['delete'](key);
    return r;
  }
  function filmPut(map,key,row){
    var a=map.get(key); if(a) a.push(row); else map.set(key,[row]);
  }
  /* a kept row, standing at `i`: the three things the key leaves out */
  /* the line where the next presentation begins: no row, no data-idx (see
     secRow), made fresh since it is one element */
  function filmPzLine(r){
    var el=document.createElement('div');
    el.className='film-pzline';
    el.setAttribute('role','separator');
    el.setAttribute('aria-label','Start of the presentation \u201c'+r.name
      +'\u201d');
    el.title='Start of '+r.name;
    if(r.color) el.style.setProperty('--pzl',r.color);
    var t=document.createElement('span');t.className='film-pzline-t';
    t.textContent=r.name;el.appendChild(t);
    return el;
  }
  function filmRowMoved(row,i,no){
    var on=(i===cur);
    if(row.classList.contains('current')!==on) row.classList.toggle('current',on);
    if(row.dataset.idx!==String(i)) row.dataset.idx=i;
    if(no!=null){
      var n=row.querySelector('.film-n');
      if(n&&n.textContent!==String(no)) n.textContent=no;
    }
    /* where you are standing is always drawn */
    if(on&&row._ph) filmFill(row._ph);
  }
  /* a section's divider, kept the same way: everything it draws is the
     run (name, place, size, fold, colour), its colour as the cycle
     gives it, and the part it may be */
  function filmSecRowKept(r,old,next,base){
    var lk=(typeof partLink==='function')?partLink(r.id):null;
    var key='S'+base+'\u0001'+JSON.stringify(r)+'\u0001'
      +sectionColorFor(pres.slides[r.at]||{sec:r.id})+'\u0001'
      +JSON.stringify(lk||null)
      /* a part's heading says where it lives */
      +(lk&&typeof deckWhere==='function'?'\u0001'+deckWhere(lk.deck).text:'')
      /* a part's heading is a section's with In thumbnails off */
      +(lk&&typeof pzThumbsOn==='function'&&!pzThumbsOn()?'\u0001plain':'')
      /* ...and a section's is a presentation's in a talk of them */
      +(typeof partTalkHeads==='function'&&partTalkHeads()?'\u0001talk':'');
    var el=filmTake(old,key)||secRow(r);
    el._key=key;filmPut(next,key,el);
    return el;
  }
  /* Change the list by the least that gets it there. A row that is not
     wanted any more goes; a wanted row already in its place is passed over
     untouched; anything else is put in front of whatever stands where it
     belongs. An edit leaves every other row where it was, so the browser
     restyles and lays out one row, not all of them. */
  function filmReconcile(list,nodes){
    var want=new Set(nodes),ch=list.firstChild,nx;
    for(var k=0;k<nodes.length;k++){
      var n=nodes[k];
      while(ch&&ch!==n&&!want.has(ch)){
        nx=ch.nextSibling;list.removeChild(ch);ch=nx;}
      if(ch===n) ch=ch.nextSibling;
      else list.insertBefore(n,ch);
    }
    while(ch){nx=ch.nextSibling;list.removeChild(ch);ch=nx;}
  }
  /* ---- Thumbnails as they come into view ----
     Drawing every thumbnail (miniDiagram) when a deck opens is slow, and
     only a few show. Rows within FILM_NEAR of the current slide are drawn
     at once; the rest get an empty box of the same size and the slide's
     own colour, drawn when it comes within 300 px of the strip's edge.
     Where the browser cannot watch (no IntersectionObserver), all are
     drawn. */
  function filmLazyOK(list){
    return !!(window.IntersectionObserver&&list);
  }
  function filmLazyIO(list){
    if(filmIO&&filmIOList===list) return filmIO;
    if(filmIO) filmIO.disconnect();
    filmIOList=list;
    filmIO=new IntersectionObserver(function(es){
      var due=[];
      es.forEach(function(e){if(e.isIntersecting) due.push(e.target);});
      if(!due.length) return;
      miniHNow=miniH();
      due.forEach(filmFill);
    },{root:list,rootMargin:'300px'});
    return filmIO;
  }
  function filmLazyBox(s,row,list){
    var ph=document.createElement('span');
    ph.className='mini-diagram free mini-lazy';
    if(typeof pageBgOf==='function') ph.style.background=pageBgOf(s);
    var pgB=pageOf(s);
    if(pgB.id!=='16x9') ph.style.aspectRatio=pgB.aw+' / '+pgB.ah;
    /* drawing a title slide fills in its title's defaults (titleProps);
       the box does the same now, so the deck is the same deck whether
       or not its thumbnail has been drawn yet */
    if(s.layout==='title'){titleProps(s,'t');titleProps(s,'s');}
    filmPrime(s);   /* ...and leaves the trail a drawing leaves */
    row._ph=ph;row._js=slideText(s);
    filmLazyIO(list).observe(ph);
    return ph;
  }
  /* Drawing a thumbnail leaves the same trail the box does. It clones a
     placed note or output (miniCell) and a flip book's resting frame
     (framePart) from the open notebook, and that clone is what a reload of
     the notebook files as the frame's "Previous figure" (cloneBody ->
     frameSnaps, moved to frameSnapsPrev by the sem:shell handler). A box
     draws nothing, so a frame on a slide nobody had scrolled to would have
     nothing to go back to after a reload. Only a clone of the live card
     leaves that trail, once per card version (frameSnaps is emptied for a
     notebook when it reloads), so only those are taken here: not a picture
     (drawn from its <img>), not a copy the deck keeps, and nothing that
     would make embKey fetch. */
  function filmPrime(s){
    ((s&&s.annots)||[]).forEach(function(a){
      if(!a||a.hide) return;
      var ref=null,part,ff;
      if(a.k==='cell'){
        if(a.ref&&!(a.lockver&&a.lockver.commit)){ref=a.ref;part=a.part;}
      } else if(a.k==='flip'){
        ff=flipFrames(a)[a.at||0];
        if(ff&&!ff.src&&ff.ref){ref=ff.ref;part=ff.part;}
      }
      if(!ref) return;
      var it=nbItem(ref);
      if(!it||frameSnaps[it.ns]) return;
      if(!refIsLive(ref)&&(!embLoaded||EMBED[embKeyRaw(ref)])) return;
      var c=cardEl(ref); if(!c) return;
      if(a.k==='cell'&&$('.figframe img',c)) return;
      framePart(a.k==='cell'?it.ns:ref,part);
    });
  }
  /* the box drawn: the slide the row stands for now, at the size the
     strip is now -- what a build at this moment would draw */
  function filmFill(ph){
    var row=ph&&ph.parentNode&&ph.closest('.film-row');
    if(!row||row._ph!==ph){if(filmIO&&ph) filmIO.unobserve(ph);return;}
    var s=pres&&(pres.slides||[])[+row.dataset.idx];
    if(!s) return;
    if(filmIO) filmIO.unobserve(ph);
    row._ph=null;
    var paintWas=paintSlide;
    try{ph.parentNode.replaceChild(miniOf(s),ph);}
    finally{paintSlide=paintWas;}
    /* drawn from the slide as it is now: if that is not what the row
       was filed under (an edit that redrew no strip, a title's
       defaults filled in by the drawing), the row is redrawn whole at
       the next build rather than kept */
    if(slideText(s)!==row._js){row._key=null;row._fk=null;row._pj=null;}
    row._js=null;
  }
  function filmUnlazy(row){
    if(row&&row._ph){if(filmIO) filmIO.unobserve(row._ph);row._ph=null;}
  }
  function filmMoveMark(list){
    var st=filmStamp,sl=pres&&pres.slides;
    if(!st||!list||st.list!==list||mode!=='edit'||st.pres!==pres
       ||st.slides!==sl||!sl||st.ids.length!==sl.length) return false;
    for(var k=0;k<sl.length;k++) if(st.ids[k]!==sl[k]) return false;
    if(st.only&&cur!==st.cur) return false;
    if(st.key!==filmStampKey()) return false;
    /* a reader went without the project's figure copies (a failed
       /api/emb) and they have not come since: the rows drew empty
       frames, and a rebuild is what asks for the copies again */
    if(embMissed&&!embLoaded) return false;
    /* a text box still open commits during this change (renderAnnots
       flushes it), and a title's setter redraws the strip before its
       markDirty is counted -- so while one is open, rebuild as before */
    if(liveEditors().length) return false;   /* the open editors, kept */
    var was=list.querySelector('.film-row.current');
    if(!was||+was.dataset.idx!==st.cur) return false;
    var row=list.querySelector('.film-row[data-idx="'+cur+'"]');
    /* no row: this slide is drawn only while current -- rebuild */
    if(!row) return false;
    /* read before anything is written, as the rebuild reads keepTop */
    var keepTop=list.scrollTop,keepLeft=list.scrollLeft;
    /* a strip resized since (the window, the panel) needs thumbnails
       drawn at the new size */
    if(filmRoom(list)!==st.w) return false;
    if(row!==was){
      was.classList.remove('current');row.classList.add('current');
      /* where you are standing is always drawn (see filmLazyBox) */
      if(row._ph) filmFill(row._ph);
      /* the two rows change height, and the browser's scroll anchoring
         would otherwise nudge the strip by the difference */
      list.scrollTop=keepTop;list.scrollLeft=keepLeft;
    }
    st.cur=cur;
    var om=$('#film-menu'); if(om) om.remove();
    filmKeepCurrentSoon(list);
    if(typeof syncHomeDoors==='function') syncHomeDoors();
    if(typeof cutsSync==='function') cutsSync();
    return true;
  }
  function clearFilmMarks(){
    $$('#film-list .film-row.drop-above,#film-list .film-row.drop-below,'
      +'#film-list .film-sec.drop-above,#film-list .film-sec.drop-below')
      .forEach(function(r){
        r.classList.remove('drop-above');
        r.classList.remove('drop-below');
      });
  }
  /* ---- Where a drop lands ----
     With section dividers interleaved, a drop has two answers: where in
     the array, and which section the slide now belongs to. On a divider
     both are decided by the same midpoint from opposite sides: above the
     divider is the last slide of the run before it, below it is the first
     slide of the run after. Same index, different owner. */
  /* past the row's middle, down the column or along the row */
  function filmPast(row,e){
    var r=row.getBoundingClientRect();
    return filmFlat()?e.clientX>r.left+r.width/2:e.clientY>r.top+r.height/2;
  }
  function filmDropTarget(row,e){
    var below=filmPast(row,e);
    if(row.classList.contains('film-sec')){
      var at=+row.dataset.at,id=row.dataset.sec;
      if(!below){
        var prev=pres.slides[at-1];
        return {to:at,sec:(prev&&prev.sec)||''};
      }
      if(row.classList.contains('folded')){
        /* a folded section shows no rows to aim between, so a drop onto
           it can only mean "put this one in there", at the end */
        var runs=sectionRuns(),k,n=0;
        /* by its place too: the heading of the talk's own slides has id
           '' */
        for(k=0;k<runs.length;k++)
          if(runs[k].id===id&&runs[k].at===at) n=runs[k].n;
        return {to:at+n,sec:id};
      }
      return {to:at,sec:id};
    }
    var idx=+row.dataset.idx,s=pres.slides[idx];
    return {to:below?idx+1:idx,sec:(s&&s.sec)||''};
  }
  (function(){
    var list=$('#film-list'); if(!list) return;
    list.addEventListener('dragover',function(e){
      if(draggingSlide<0&&!draggingSec) return;
      e.preventDefault();
      e.dataTransfer.dropEffect='move';
      clearFilmMarks();
      var row=e.target.closest&&e.target.closest('.film-row,.film-sec');
      if(!row) return;
      row.classList.add(filmPast(row,e)?'drop-below':'drop-above');
    });
    /* along the bottom a wheel goes along the slides */
    list.addEventListener('wheel',function(e){
      if(!filmFlat()||e.ctrlKey||Math.abs(e.deltaX)>=Math.abs(e.deltaY)) return;
      e.preventDefault();
      list.scrollLeft+=e.deltaMode===1?e.deltaY*40:e.deltaY;
    },{passive:false});
    list.addEventListener('dragleave',function(e){
      if(e.target===list) clearFilmMarks();
    });
    list.addEventListener('drop',function(e){
      if(draggingSlide<0&&!draggingSec) return;
      e.preventDefault();
      var from=draggingSlide,sec=draggingSec,pick=draggingPick;
      draggingSlide=-1;draggingSec=null;draggingPick=null;
      clearFilmMarks();
      var row=e.target.closest&&e.target.closest('.film-row,.film-sec');
      if(!row) return;
      var tgt=filmDropTarget(row,e);
      /* a whole section moves as a block and refinds `cur` by identity */
      if(sec){moveSectionTo(sec,tgt.to);return;}
      /* ...and so do picked slides */
      if(pick){moveSlidesTo(pick,tgt.to,tgt.sec);return;}
      /* a part's slides keep its order, and a part takes in no slide
         dropped into it */
      if(typeof partGuardMove==='function'&&partGuardMove(from,tgt.sec))
        return;
      var to=tgt.to;
      if(to>from) to--;
      var moved=pres.slides.splice(from,1)[0];
      /* the slide joins whatever section it landed in — a slide dragged
         under a divider that kept its old tag would make the section
         discontiguous, and normSections would drag it straight back */
      if(tgt.sec) moved.sec=tgt.sec; else delete moved.sec;
      pres.slides.splice(to,0,moved);
      if(cur===from) cur=to;
      else if(from<cur&&to>=cur) cur--;
      else if(from>cur&&to<=cur) cur++;
      normSections();markDirty();refresh();
    });
  })();
  /* ---- The strip's right-click menu ----
     The section verbs live here rather than on a ribbon button because
     this is where the thing being sectioned is visible, and Home has no
     room. Mounted on the body like openMatchMenu, and closed at the top of
     renderFilm: the strip rebuilds every row, so a menu left open would
     hold a dead index. */
  function openFilmMenu(i,ev,run){
    /* a logbook's pages and sections have their own words */
    if(typeof isLogbook==='function'&&isLogbook()) return lbFilmMenu(i,ev,run);
    if(run) return filmRunMenu(run,ev);
    /* several slides picked, this one among them: the menu is theirs */
    var pk=filmMeant(i);
    if(pk.length>1) return filmManyMenu(pk,i,ev);
    var b=filmMenuNew(),sec=b.sec,row=b.row,s=pres.slides[i]||{},
      ar=altRun(i),isAlt=!!(ar&&i>ar.at);
    /* the verbs people reach for first, in a slide sorter's order, then
       the two switches a slide has and how it arrives */
    sec('edit');
    row('Cut',function(){slideCut(i);},null,'cut','Ctrl+X');
    row('Copy',function(){if(slideCopy(i)) slideClipSaid('copied');},
      null,'copy','Ctrl+C');
    if(slideClip) row('Paste after',function(){
      if(slidePaste(i)) slideClipSaid('pasted');},null,'paste','Ctrl+V');
    row('Duplicate',function(){dupSlide(i);},null,'pages','Ctrl+D');
    row('Delete',function(){delSlide(i);},isAlt?'The other versions stay'
      :ar?'The next version replaces this slide':null,'trash','Del');
    sec('show');
    cmOn(row('Hide slide',function(){toggleSlideHidden(i);},
      'Skip this slide when presenting','hideslide'),s.hide);
    cmOn(row('Optional',function(){toggleOptional(i);},
      'Let Running late skip this slide','flag'),s.opt);
    b.all.trans=filmTransFly(b.m,i);
    /* a cut here: this slide and the ones after it, as a section or a file
       of their own. Not at a section's first slide (nothing is before it),
       in a version, or in a linked presentation. */
    var run0=!isAlt?splitRunAt(i):null,own=run0&&!run0.part;
    sec('section');
    if(own&&i>run0.at)
      row('New section from here',function(){splitHere(i);},
        'Start a section at this slide','cut');
    if(own&&typeof folderMakeFrom==='function'
       &&!(run0.at===0&&i===0&&run0.n>=pres.slides.length))
      row('Make a new presentation from here',function(){
        var ix=[];
        for(var j=i;j<run0.at+run0.n;j++) ix.push(j);
        folderMakeFrom(ix,'',(i===run0.at&&run0.id)?run0.id:'');},
        'Move this slide and the ones after it','export');
    filmMoveRows(b,i,[i]);
    filmVersionRows(b,i,ar,isAlt);
    /* The Design tab's Match slide arms a click on a thumbnail, and so do
       these: the slide right-clicked takes the layout, or gives it. */
    if(pres.slides.length>1){
      var goTo=function(){
        overviewClose();
        if(cur!==i){cur=i;activePane=-1;selAnnot=null;selSet=[];refresh();}
      };
      sec('layout');
      row('Take the layout of another slide',function(){
        goTo();armSlideMatch('from');},'Then click that slide','swap');
      row('Copy this layout to other slides',function(){
        goTo();armSlideMatch('to');},
        'Then click each slide, and Esc when done','swap');
    }
    sec('copies');
    row('Clone slide',function(){cloneSlide(i);},
      'Add a copy that changes when this does','link');
    row('Duplicate, empty',function(){dupSlideEmpty(i);},
      'Copy the boxes without their contents','pages');
    row('Clone, empty',function(){cloneSlideEmpty(i);},
      'Copy the boxes empty, and keep them linked','link');
    /* (what needs the editor, or the strip, closes the sorter over them) */
    row('Reuse slides from your presentations',function(){
      overviewClose();cur=i;rsOpen();},null,'folder');
    sec('picture');spMenuRows(row,i);
    filmShowRows(b,[i],i);
    sec('merge');mgMenuRow(row,i);
    cmLay(b.m,b.all,[['edit'],['show','trans'],
      [{fly:'Section',ic:'folder',of:['section','moveto']},
       {fly:'Versions',ic:'versions',of:['versions']},
       {fly:'Layout',ic:'layouts',of:['layout']},
       {fly:'More copies',ic:'copy',of:['copies']},
       {fly:'Picture',ic:'image',of:['picture']},
       {fly:'Custom shows',ic:'present',of:['shows'],keep:1},'merge']]);
    floatAt(b.m,ev);
  }
  /* the strip's menu, empty, and the makers of its rows */
  function filmMenuNew(){
    var old=$('#film-menu'); if(old) old.remove();
    var m=cmMenu('film-menu','film-menu'),b=cmSecs(m);
    return {m:m,all:b.all,sec:b.sec,row:function(label,fn,title,icon,keys){
      return b.row(label,keys,fn,title,icon);}};
  }
  /* how a slide arrives: the kinds, and what it is now (nothing said for
     none) */
  function filmTransFly(m,i,many){
    var k=transFor(i);
    return cmFly(m,'Slide transition','fade',function(f){
      transSlideRows(m,f,i);},!many&&transBase(k)?transLabel(k):'');
  }
  /* the sections these slides can go to, each at its end */
  function filmMoveRows(b,i,ix){
    var ss=ix.map(function(k){return pres.slides[k]||{};}),to=[];
    sectionRuns().forEach(function(r){
      if(r.id&&!ss.every(function(s){return s.sec===r.id;})) to.push(r);});
    b.sec('moveto');
    to.forEach(function(r){
      b.row(to.length>1||ss.some(function(s){return s.sec;})?r.name
        :'Move to \u201c'+r.name+'\u201d',
        function(){moveSlideToSection(i,r.id);},null,'folder');});
    if(ss.some(function(s){return s.sec;}))
      b.row(to.length?'No section':'Out of the section',function(){
        moveSlideToSection(i,'');},'After every section','minus');
  }
  /* Version 1 is the one the show plays; the others are kept under it. */
  function filmVersionRows(b,i,ar,isAlt){
    var row=b.row,s=pres.slides[i]||{},pv=pres.slides[i-1];
    b.sec('versions');
    row('New version of this slide',function(){addVersion(i);},
      'Keep another version under this slide','plus');
    if(pv&&!isAlt&&!(s.alt&&s.alt===pv.alt)){
      var pr=altRun(i-1);
      row('Make this a version of slide '+slideNo(pr?pr.at:i-1),
        function(){joinVersionAbove(i);},null,'versions');
    }
    if(isAlt){
      row('Make this the main version',function(){starVersion(i);},
        'Show this version when presenting','star');
      row('Name this version',function(){
        var s2=pres.slides[i]; if(!s2) return;
        askText({title:'Name this version',value:s2.label||'',ok:'Save name'},
        function(v){
          if(v==null) return;
          v=v.trim();
          if(v) s2.label=v; else delete s2.label;
          markDirty();renderFilm();
        });
      },null,'pen');
      row('Make this a separate slide',function(){
        var s3=pres.slides[i],keep=pres.slides[cur]; if(!s3) return;
        var moved=pres.slides.splice(i,1)[0];
        var to=ar.at+ar.n-1;
        delete moved.alt;
        pres.slides.splice(to,0,moved);
        altRelabel(ar.at);
        slideOpened(to,keep);normSections();markDirty();refresh();
      },null,'export');
    } else if(ar){
      cmOn(row('Show versions',function(){
        if(altOpen[ar.gid]) delete altOpen[ar.gid]; else altOpen[ar.gid]=1;
        renderFilm();
      },null,'versions'),!!altOpen[ar.gid]);
      row('Delete this slide and its versions',function(){
        askYes({title:'Delete this slide and its '+(ar.n-1)+' version'
            +(ar.n===2?'':'s')+'?',
          what:'Ctrl+Z brings them back.',
          ok:'Delete them',cancel:'Keep them',danger:true},function(y){
          if(y!==true) return;
          var keep=pres.slides[cur];
          pres.slides.splice(ar.at,ar.n);
          slideStays(keep);normSections();markDirty();refresh();
        });
      },null,'trash');
    }
  }
  /* the custom shows, ticked where all of these slides are in one. A slide
     that names no show is in every one. */
  function filmShowRows(b,ix,i){
    b.sec('shows');
    cutList().forEach(function(c){
      cmOn(b.row(c.name,function(){toggleSlideCut(i,c.id);}),
        ix.every(function(k){return inCut(pres.slides[k],c.id);}));});
  }
  /* A section's menu, from its heading. A linked heading is a presentation,
     any other a section that Add section made: its words say which. */
  function filmRunMenu(run,ev){
    var b=filmMenuNew(),sec=b.sec,row=b.row,id=run.id,
      part=typeof partLink==='function'&&!!partLink(id),
      rw=part?'presentation':'section';
    function moved(n){
      if(n) toast(n+' slide'+(n===1?'':'s')+' moved as one');}
    sec('name');
    row('Rename',function(){renameSection(id);},null,'pen');
    row(run.fold?'Expand':'Collapse',function(){foldSection(id,!run.fold);},
      null,run.fold?'expand':'collapse');
    /* the whole run moves and copies as one thing */
    row('Move up',function(){moved(moveSection(id,-1));},null,'up');
    row('Move down',function(){moved(moveSection(id,1));},null,'down');
    sec('make');
    row('Duplicate',function(){
      var n=dupSection(id);
      if(n) toast(n+' slide'+(n===1?'':'s')+' copied into a new '+rw);},
      null,'pages');
    if(!part) row('Split this section',function(){splitOpen(run.at);},
      'Split by number of slides or by size','cut');
    if(typeof folderMakeSection==='function')
      row('Move to a new presentation',function(){folderMakeSection(id);},
        null,'export');
    var tr=((pres.sections||{})[id]||{}).trans;
    b.all.trans=cmFly(b.m,'Slide transition','fade',function(f){
      transSecRows(b.m,f,run);},transBase(tr)?transLabel(tr):'');
    sec('colour');
    if(run.color) row('Back to the automatic colour',function(){
      setSectionColor(id,'');},null,'palette');
    /* how presentations fold as you move between them */
    if(part){
      var c=partFoldCfg();
      sec('folding');
      [['always','All but the section you are in'],
       ['big','Those over '+c.slides+' slides or '+c.mb+' MB',
        'Change the limits in View \u203a Sections \u203a Settings'],
       ['never','None']].forEach(function(o){
        cmOn(row(o[1],function(){partFoldCfgSet({rule:o[0]});},o[2]),
          c.rule===o[0]);});
    }
    sec('gone');
    if(!part) row('Remove the section, keep the slides',function(){
      removeSection(id);},'Join the slides to the section before','minus');
    row('Delete this '+rw+' and its '+run.n+' slide'+(run.n===1?'':'s'),
      function(){
        askYes({title:'Delete '+run.n+' slide'+(run.n===1?'':'s')+'?',
          what:'\u201c'+run.name+'\u201d goes, and every '
            +'slide in it. Ctrl+Z brings them back.',
          ok:'Delete slides',cancel:'Keep them',danger:true},function(y){
          if(y===true) removeSection(id,true);});
      },null,'trash');
    cmLay(b.m,b.all,[['name'],['make'],['trans','colour',
      {fly:'Collapse by themselves',ic:'collapse',of:['folding']}],['gone']]);
    floatAt(b.m,ev);
  }
  /* The slide menu when several are picked: what one slide's does that
     several can do together, said of all of them. `pk` is their places, in
     order; `i` the one pressed. A switch is on when every one has it. */
  function filmManyMenu(pk,i,ev){
    var b=filmMenuNew(),sec=b.sec,row=b.row,over=$('#deck-overview'),
      ss=pk.map(function(k){return pres.slides[k];});
    menuHead(b.m,pk.length+' slides');
    sec('edit');
    row('Cut',function(){slideCut(i);},null,'cut','Ctrl+X');
    row('Copy',function(){if(slideCopy(i)) slideClipSaid('copied');},
      null,'copy','Ctrl+C');
    if(slideClip) row('Paste after',function(){
      if(slidePaste(pk[pk.length-1])) slideClipSaid('pasted');},
      null,'paste','Ctrl+V');
    row('Duplicate',function(){dupSlides(pk);},null,'pages','Ctrl+D');
    row('Delete',function(){delSlides(pk);},null,'trash','Del');
    sec('show');
    cmOn(row('Hide slides',function(){hideSlides(pk);},
      'Skip these slides when presenting','hideslide'),
      ss.every(function(s){return s.hide;}));
    cmOn(row('Optional',function(){optSlides(pk);},
      'Let Running late skip these slides','flag'),
      ss.every(function(s){return s.opt;}));
    b.all.trans=filmTransFly(b.m,i,true);
    sec('section');
    row('New section from these slides',function(){sectionFromSlides(pk);},null,
      'cut');
    if(typeof folderMakeFrom==='function')
      row('Make a new presentation from these',function(){
        if(over) overviewClose();
        folderMakeFrom(pk,'','');},'Move these slides there','export');
    filmMoveRows(b,i,pk);
    filmShowRows(b,pk,i);
    sec('picture');
    row('Save as pictures',function(){
      if(over) overviewClose();
      spOpen(i,pk);},'Save each slide as a PNG or SVG file','image');
    sec('clear');
    if(!over) row('Clear selection',filmPickClear,null,'exit','Esc');
    cmLay(b.m,b.all,[['edit'],['show','trans'],
      [{fly:'Section',ic:'folder',of:['section','moveto']},
       {fly:'Custom shows',ic:'present',of:['shows'],keep:1},'picture'],['clear']]);
    floatAt(b.m,ev);
  }
  /* The menu of a button at the strip's head: #film-menu too, so the
     strip's rebuild closes it as it closes the slides' own. */
  function filmSubMenu(head){return cmList('film-menu','film-menu',head);}
  /* Add slide's ▾: the layouts, as Home's New slide gallery has them */
  function filmAddMenu(ev){
    var sm=filmSubMenu();
    sm.m.classList.add('film-lays');
    var pg=pageOf(),isPoster=!!pg.poster,blank=null;
    var list=allLayouts().filter(function(l){
      return !!l.poster===isPoster&&l.id!=='blank';});
    LAYOUTS.forEach(function(l){if(l.id==='blank') blank=l;});
    if(blank) list=[blank].concat(list);
    list.forEach(function(l){
      var b=sm.row(l.short||l.label,function(){newVersion(l);},l.label);
      b.replaceChild(layIcon(l),b.firstChild);
    });
    sm.open(ev);
  }
  /* Add section's ▾: the settings of the section the slide you are on is
     in. In none it is not there. */
  function filmSecSync(){
    var b=$('#film-sec-caret'),none=!((pres.slides||[])[cur]||{}).sec;
    if(b&&b.hidden!==none) b.hidden=none;
  }
  function filmSecRunHere(){
    var r=null;
    sectionRuns().forEach(function(x){
      if(x.id&&cur>=x.at&&cur<x.at+x.n) r=x;});
    return r;
  }
  function filmSecOptsMenu(ev){
    var r=filmSecRunHere(); if(!r) return;
    var sm=filmSubMenu(r.name),a=secAdvNow(r),
      t=((pres.sections||{})[r.id]||{}).trans;
    sm.row('Rename',function(){renameSection(r.id);},null,'pen');
    sm.row(r.fold?'Expand':'Collapse',function(){
      foldSection(r.id,!r.fold);},null,r.fold?'expand':'collapse');
    sm.fly('Slide transition','fade',function(f){transSecRows(sm.m,f,r);},
      transBase(t)?transLabel(t):'');
    sm.fly('Slides move on','clock',function(f){secAdvRows(sm.m,f,r);},
      a>0?'After '+a+' s':a<0?'':'When you click');
    sm.open(ev);
  }
  /* the time a section's slides move on after, if they agree: 0 for a
     click of yours, -1 where they differ */
  function secAdvNow(r){
    var v=null;
    for(var k=r.at;k<r.at+r.n;k++){
      var a=advSec((pres.slides[k]||{}).adv);
      if(v===null) v=a; else if(v!==a) return -1;
    }
    return v||0;
  }
  function secAdvSet(r,n){
    for(var k=r.at;k<r.at+r.n;k++){
      var s=pres.slides[k]; if(!s) continue;
      if(n) s.adv=n; else delete s.adv;
    }
    markDirty();
    if(typeof advRibbonSync==='function') advRibbonSync();
    var one=r.n===1;
    toast((one?'The slide':n?'The '+r.n+' slides':'The slides')
      +' of “'+r.name+'” '+(n
        ?(one?'moves on by itself':'move on by themselves')+' after '+n+' s'
        :(one?'waits':'wait')+' for your click'),5000);
  }
  function secAdvRows(m,f,r){
    var now=secAdvNow(r);
    cmGroup(f,[[0,'When you click'],[5,'After 5 seconds'],
      [10,'After 10 seconds'],[20,'After 20 seconds'],[30,'After 30 seconds'],
      [60,'After a minute']].map(function(o){
        return cmOn(cmRow(m,o[1],'',function(){secAdvSet(r,o[0]);}),
          now===o[0]);}));
    cmGroup(f,[cmRow(m,'Another time\u2026','',function(){
      askText({title:'Seconds after the last click',
        value:now>0?String(now):'',ok:'Set'},function(v){
        if(v==null) return;
        secAdvSet(r,advSec(parseFloat(v)));});
    })]);
  }
  /* The kinds of transition, as rows of the list `f` in the menu `m`: the
     one that is on (`now`) ticked, and under them the directions it has. */
  function transRows(m,f,now,set){
    var base=transBase(now);
    cmGroup(f,TRANS.map(function(t){
      return cmOn(cmRow(m,t[1],'',function(){set(transPick(now,t[0]));},t[2]),
        now!=null&&base===t[0]);}));
    cmGroup(f,(now==null?[]:transDirs(base)).map(function(d){
      var b=cmOn(cmRow(m,d[1],'',function(){set(transWith(base,d[0]));},d[2],
        transDirIcon(d[0])),transDirOf(now)===d[0]);
      b.dataset.dir=d[0];
      return b;}));
  }
  /* a slide's transition, or several's: its own, else its section's */
  function transSlideRows(m,f,i){
    var ix=filmMeant(i),s=pres.slides[i]||{},
      own=typeof s.trans==='string'?s.trans:null,
      sm=s.sec?((pres.sections||{})[s.sec]||null):null,
      /* ticked, of several, when they all have the same */
      same=ix.every(function(k){return pres.slides[k]
        &&pres.slides[k].trans===s.trans&&transFor(k)===transFor(i);});
    if(ix.some(function(k){return pres.slides[k].sec!==s.sec;})) sm=null;
    transRows(m,f,!same?null:own===null&&sm?null:transFor(i),
      function(k){setTrans(i,k);});
    /* The way back, in a section: a slide with none of its own takes the
       section's, which is not the same as a slide with a plain cut. */
    if(sm) cmGroup(f,[cmOn(cmRow(m,'Use the section\u2019s','',function(){
      setTrans(i,null);},transLabel(sm.trans||'')||null,'inherit'),
      same&&own===null)]);
  }
  /* ...and a section's, which its slides take unless they say otherwise */
  function transSecRows(m,f,run){
    transRows(m,f,((pres.sections||{})[run.id]||{}).trans||'',
      function(k){setSectionTrans(run.id,k);});
  }
  /* floatMenu positions against an element's rect; a context menu has
     only a point, so it is handed a zero-size one at the cursor */
  /* A menu is read whole wherever the window has the room. floatMenu
     clamps a menu opened low to the room below the click, so its bottom
     sits exactly on the edge and "is the bottom past the edge?" fails
     for a tall menu. The question is "is it cut short?": if so the clamp
     goes, the menu keeps only its stylesheet's own cap, and moves up
     until its bottom is on screen. Taller than the window, it takes the
     whole height and scrolls. */
  function menuFitUp(m){
    var vh=window.innerHeight,fitH=vh-16;
    var cut=m.scrollHeight>m.clientHeight+1;
    if(!cut&&m.getBoundingClientRect().bottom<=vh-8) return;
    m.style.maxHeight='';m.style.overflowY='';
    if(m.offsetHeight>fitH){
      m.style.maxHeight=fitH+'px';m.style.overflowY='auto';}
    var top=parseFloat(m.style.top);
    if(!isFinite(top)) top=m.getBoundingClientRect().top;
    m.style.top=Math.max(8,Math.min(top,vh-8-m.offsetHeight))+'px';
  }
  /* the menu open at the pointer, if one is */
  var floatNow=null;
  function floatUp(){return !!floatNow&&floatNow.isConnected;}
  function floatAt(m,ev){
    var from=document.activeElement;
    floatNow=m;
    document.body.appendChild(m);
    floatMenu({getBoundingClientRect:function(){
      return {left:ev.clientX,right:ev.clientX,
        top:ev.clientY,bottom:ev.clientY,width:0,height:0};
    }},m);
    /* a menu opened low down that would fit on screen is moved up until
       it does, rather than cut to a scrolling strip below the pointer */
    menuFitUp(m);
    /* outside click, Escape, or a key that acts on the page (cmOwnKey);
       each tears down both listeners */
    function off(e){
      if(m.contains(e.target)) return;
      shut();
    }
    function esc(e){
      /* a row's press has closed it: the key is the page's */
      if(!m.isConnected){shut();return;}
      if(e.key!=='Escape'){
        menuArrowKey(e,m,null);
        if(!cmOwnKey(e,m)) back();
        return;
      }
      if(cmFlyKey(e,m)) return;   /* out of a flyout, into its menu */
      e.preventDefault();e.stopPropagation();
      back();
    }
    /* shut, and the keyboard goes back to what opened it (a logbook's words
       take it by themselves, 57o) */
    function back(){
      var had=m.contains(document.activeElement);
      shut();
      if(had&&!lbCaretBack()&&from&&from.isConnected&&!from.isContentEditable
         &&from.getClientRects().length) from.focus();
    }
    function shut(){
      m.remove();
      pvEnd(false);   /* a colour under the pointer as it closed */
      document.removeEventListener('click',off);
      document.removeEventListener('keydown',esc,true);
      pressOffDel(shut);
    }
    /* In capture, like the overlay owner's. In the bubble phase the
       editor's own ladder would run first on the same key: Escape on a
       right-click menu would drop the selection, or leave the editor, and
       only then close the menu. */
    setTimeout(function(){
      document.addEventListener('click',off);
      document.addEventListener('keydown',esc,true);
      /* and a press that stops its click is still a press off it */
      pressOffAdd(function(){return m.isConnected?m:null;},
        function(t){return m.contains(t);},shut);
    },0);
    return shut;
  }
  function presNbs(p){
    var set={},order=[];
    (p&&p.slides||[]).forEach(function(s){
      (s.annots||[]).forEach(function(a){
        if(a.k==='cell'&&a.ref){
          var stem=splitRef(a.ref)[0];
          if(stem&&!set[stem]){set[stem]=1;order.push(stem);}
        }
      });
    });
    return order;
  }
  /* The strip holds the thumbnails and nothing else: no notebook block,
     no Refresh all and no More menu above them. Refreshing is Home >
     Update, the lock verbs live in that same menu, and the notebooks rail
     is the way to a notebook. */
  /* stem -> path resolves from an open shell, else a recent path with the
     same filename (paths only exist in the app + web builds); lockAllFrames
     needs it to ask git about a notebook */
  function pathStem(p){
    var s=String(p||''),parts=s.split(/[\/\\]/),nm=parts[parts.length-1]||s;
    nm=nm.split('?')[0].split('#')[0];
    try{nm=decodeURIComponent(nm);}catch(e){}
    return nm.replace(/\.ipynb$/i,'');
  }
  function nbPathFor(stem){
    var sh=APP.shells&&APP.shells[stem];
    if(sh&&sh.path) return sh.path;
    var rec=(APP.project&&APP.project.recent)||[];
    for(var i=0;i<rec.length;i++)
      if(pathStem(rec[i])===stem) return rec[i];
    return null;
  }
  /* ---- Lock all / Unlock all / prefetch locked versions ---- */
  /* (`list`: the slides to look on, every one where it is not given) */
  function allCellAnnots(list){
    var out=[];
    (list||pres.slides||[]).forEach(function(s){
      (s.annots||[]).forEach(function(a){
        if(a.k==='cell'&&a.ref) out.push(a);});});
    return out;
  }
  function lockAllFrames(){
    /* the web build locks figures from GitHub notebooks */
    if(APP.mode!=='app'&&APP.mode!=='web'){
      toast('Locking needs the Junoview app');return;}
    var ann=allCellAnnots(slidesOwn()).filter(function(a){
      return !a.lockver;});
    if(!ann.length){toast('Every figure is already locked');return;}
    var byStem={};
    ann.forEach(function(a){
      var pr=splitRef(normRef(a.ref)||String(a.ref||''));
      if(pr[0]) (byStem[pr[0]]=byStem[pr[0]]||[]).push(a);
    });
    var stems=Object.keys(byStem),done=0,locked=0,norepo=0;
    if(!stems.length){toast('Nothing to lock');return;}
    stems.forEach(function(st){
      var path=nbPathFor(st);
      function fin(){
        if(++done!==stems.length) return;
        markDirty();refresh();
        toast(locked
          ?('Locked '+locked+' figure'+(locked===1?'':'s')
            +(norepo?'. '+norepo+' could not be: their notebooks are not saved in git':''))
          :(APP.mode==='web'
            ?'These figures cannot be locked: only notebooks opened from '
              +'GitHub can be locked here'
            :'These figures cannot be locked: their notebooks are not saved '
              +'in git'));
      }
      if(!path||(/^https?:/i.test(path)&&!verGh(path))
         ||(APP.mode!=='app'&&!verGh(path))){
        norepo+=byStem[st].length;fin();return;}
      (verGh(path)?APP.ghLatest(path).then(function(c){
        return c?{repo:1,commit:c}:null;})
        :APP.api('/api/gitstate',{path:path})).then(function(g){
        if(g&&g.repo&&g.commit){
          byStem[st].forEach(function(a){
            a.lockver={commit:g.commit.id,msg:g.commit.msg||'',
              date:g.commit.date||''};
            locked++;
          });
        } else norepo+=byStem[st].length;
        fin();
      }).catch(fin);
    });
  }
  function unlockAllFrames(){
    var ann=allCellAnnots(slidesOwn()).filter(function(a){return a.lockver;});
    if(!ann.length){toast('No locked figures');return;}
    askYes({title:'Unlock '+ann.length+' figure'+(ann.length===1?'':'s')+'?',
      what:'The figures will update from their notebooks again. The locked '
        +'versions stop showing.',
      ok:'Unlock',cancel:'Keep locked'},function(y){
      if(y!==true) return;
      ann.forEach(function(a){delete a.lockver;});
      markDirty();refresh();
      toast('Unlocked '+ann.length+' figure'+(ann.length===1?'':'s'));
    });
  }
  function loadLockedVersions(){
    var groups={};
    allCellAnnots().forEach(function(a){
      if(!(a.lockver&&a.lockver.commit)) return;
      var lp=lockParts(a); if(!lp) return;
      (groups[lp.pkey]=groups[lp.pkey]||{path:lp.path,
        commit:a.lockver.commit,anchors:[]});
      if(groups[lp.pkey].anchors.indexOf(lp.anchor)<0)
        groups[lp.pkey].anchors.push(lp.anchor);
    });
    var keys=Object.keys(groups);
    if(!keys.length){toast('No locked figures to load');return;}
    var total=0;
    keys.forEach(function(k){total+=groups[k].anchors.length;});
    toast('Loading '+total+' locked figure'+(total===1?'':'s')
      +' from '+keys.length+' version'+(keys.length===1?'':'s')+'…');
    keys.forEach(function(k){
      fetchVerCards(groups[k].path,groups[k].commit,
        groups[k].anchors);});
  }
  /* ---- the Home tab's Slides group -----------------------------------
     The same four actions the thumbnail strip offers on hover, in the
     place you look for them when the strip is scrolled away from the
     current slide. They call the strip's own implementations, so there is
     one of each. */
  (function(){
    var b;
    b=$('#hm-newslide');
    if(b) b.addEventListener('click',function(){
      var add=$('#film-add'); if(add) add.click();});
    b=$('#hm-dupslide');
    /* every thumbnail picked, as the keys and the bar under them do */
    if(b) b.addEventListener('click',function(){
      var pk=filmPickIdx(); if(pk.length) dupSlides(pk); else dupSlide(cur);});
    wireMenuToggle('hm-dupslidewrap','hm-dupslide-caret',
      'hm-dupslide-menu');
    b=$('#hm-dupslide-copy');
    if(b) b.addEventListener('click',function(e){
      e.stopPropagation();overlayHide($('#hm-dupslide-menu'));dupSlide(cur);});
    b=$('#hm-cloneslide');
    if(b) b.addEventListener('click',function(e){
      e.stopPropagation();overlayHide($('#hm-dupslide-menu'));cloneSlide(cur);});
    b=$('#hm-dupslide-empty');
    if(b) b.addEventListener('click',function(e){
      e.stopPropagation();overlayHide($('#hm-dupslide-menu'));dupSlideEmpty(cur);});
    b=$('#hm-cloneslide-empty');
    if(b) b.addEventListener('click',function(e){
      e.stopPropagation();overlayHide($('#hm-dupslide-menu'));cloneSlideEmpty(cur);});
    /* new version of the current slide */
    b=$('#hm-version');
    if(b) b.addEventListener('click',function(){addVersion(cur);});
    b=$('#hm-main');
    if(b) b.addEventListener('click',function(){starVersion(cur);});
    b=$('#hm-delslide');
    if(b) b.addEventListener('click',function(){
      var pk=filmPickIdx(); if(pk.length) delSlides(pk); else delSlide(cur);});
    b=$('#hm-match');
    if(b) b.addEventListener('click',function(e){
      e.stopPropagation();openMatchMenu(this);});
  })();
  function renderCreate(){
    renderPresRow(true);renderControls();renderFilm();
    syncFurnBtns();   /* the furniture toggles show their own state */
  }
  function moveSlide(i,d){
    var j=i+d; if(j<0||j>=pres.slides.length) return;
    /* stepping past a part's slide would reorder the part */
    if(typeof partGuardMove==='function'
       &&(partGuardMove(i)||partGuardMove(j))) return;
    var t=pres.slides[i];pres.slides[i]=pres.slides[j];pres.slides[j]=t;
    if(cur===i)cur=j; else if(cur===j)cur=i;
    /* Both swapped slides take their section from the neighbour on their
       far side, the one outside the pair. Otherwise stepping a slide
       across a divider would leave its old tag behind, normSections would
       drag it back on the next pass, and the button would appear to do
       nothing. */
    var far=function(at,dir){
      var nb=pres.slides[at+dir];
      return nb?((nb.sec)||''):null;
    };
    var sj=far(j,d),si=far(i,-d);
    if(sj!==null){if(sj) pres.slides[j].sec=sj; else delete pres.slides[j].sec;}
    if(si!==null){if(si) pres.slides[i].sec=si; else delete pres.slides[i].sec;}
    normSections();markDirty();refresh();
  }
  function delSlide(i){
    var confirmed=!!arguments[1];
    if(!pres.slides[i]) return false;
    /* a slide linked from another presentation, read only, stays */
    if(!confirmed&&partGuardMove(i)) return false;
    /* A logbook's page is made by its words. Deleting one from its
       thumbnail would take only the pictures on it, since the words belong
       to the running text and the page would be made again at once, bare.
       A page goes when what is on it goes, as in Word, so say so instead
       of half doing it. */
    if(!confirmed&&typeof isLogbook==='function'&&isLogbook()){
      toast('To delete page '+slideNo(i)+', delete the words and pictures on '
        +'it',6000);
      return false;
    }
    if(!confirmed&&pageOf().poster){
      posterWipeGuard('Delete','this poster page',true,
        function(){delSlide(i,true);});
      return true;
    }
    /* a version goes from its group: deleting a master promotes the
       next version, and the toast names the version */
    if(delVersion(i)) return true;
    histSettle();
    var n=slideNo(i);
    var keep=pres.slides[cur];
    pres.slides.splice(i,1);
    slideStays(keep);
    normSections();markDirty();refresh();
    /* a slide gone says so, and how to get it back */
    toast('Slide '+n+' deleted. Ctrl+Z brings it back',5000);
    return true;
  }
  /* Whether the last thing chosen was a slide. Delete with no object
     selected deletes the slide, meaning the thumbnail just chosen. But
     "no object selected" is also true after a click on the bare page, or
     with a title slide's title selected (its 't'/'s' are not in
     selIdxs), where a Delete must not take the whole slide. Set by a
     thumbnail's click; cleared by any press on the slide itself. */
  var slidePicked=false;
  /* The strip has its own clipboard. Object copy remains the more specific
     action while objects are selected; choosing a thumbnail clears that
     selection, so the same keys then address the slide. */
  var slideClip=null;
  /* which presentation the copied slide came from, with the master it
     wears and the clone sets that master draws. Master and set ids are
     m1/c1 in every deck, so a slide pasted into another deck would
     otherwise wear that deck's m1 and its clones join that deck's c1 */
  var slideClipFrom=null;
  /* A starboard is one page and a logbook's pages follow its words, so
     there is no slide there to cut, copy or put another after. Said, and
     true, when that is what was asked for. */
  function slideNone(verb){
    /* nor is the slide a notes page keeps under it anyone's to touch */
    if(typeof isNotesPage==='function'&&isNotesPage()) return true;
    var board=isStarboard();
    if(!board&&!isLogbook()) return false;
    toast(verb==='paste'
      ?(board?'A starboard has no slides':'A logbook has no slides')
        +'. Copy the objects on those slides and paste the objects'
      :board?'Select something on the starboard to '+verb
      :'Highlight words or select a picture to '+verb,5000);
    return true;
  }
  function putSlideCopy(source,i){
    if(slideNone('paste')) return false;
    var at=slideCopyAt(source,i);
    if(at<0) return false;
    cur=at;activePane=-1;selAnnot=null;selSet=[];
    normSections();markDirty();refresh();
    return true;
  }
  /* the copy itself, placed, with nothing redrawn or recorded, so the
     slide sorter can copy several and make them one undo step */
  function slideCopyAt(source,i){
    if(!source) return -1;
    var cp=deep(source);
    lnkRemapSlideCopy(cp);
    delete cp.label;
    /* a copy is not what the references point at: the slide's label and
       every object's stay with the original. The rule independentCopies
       keeps: a label goes only while something in the project still holds
       it. A slide moved by Cut and Paste keeps its labels (nothing holds
       them once it is cut), so every reference into it still reads;
       Duplicate, Clone and Reuse copy a slide that is still there, and the
       copy has no labels. (The one strip every copy of a slide goes
       through, 41-refs.js.) */
    refStripLabels(cp,true);
    capsOfCopy(cp,pres.slides);
    /* Duplicate never grows a group; New version is the verb that does.
       The copy is an ordinary slide placed after the whole group, or it
       would land inside the run and become a version. */
    delete cp.alt;
    /* one cut and put back is the slide it was, to the links that go to it */
    if(cp.lk||linkSlideIdx(cp.sid)>=0) delete cp.sid;
    var ar=altRun(i);
    var at=ar?(ar.at+ar.n):(i+1);
    /* a copy of a part's slide is the talk's own, and a copy is never put
       inside a part: it goes after it */
    if(typeof partFree==='function'){
      if(cp.lk) partFree(cp);
      at=partSafeAt(at);
    }
    slideUnder(cp,at);
    pres.slides.splice(at,0,cp);
    return at;
  }
  /* The slide `s`, put at `at`, goes under the heading of the slide it
     follows, not under the one it had: normSections files the slides after
     it with it. A part takes in a slide only while its slides are edited
     here. */
  function slideUnder(s,at){
    var by=pres.slides[at-1]||pres.slides[at],sec=by&&by.sec;
    if(sec&&typeof partLink==='function'&&partLink(sec)&&!partEditable(sec))
      sec='';
    if(sec) s.sec=sec; else delete s.sec;
  }
  /* several slides ({s: the slide, was: what it is a copy of}) copied in
     after slide i, in their order; the versions of one stay its versions,
     in a group of their own. Returns the copies. */
  function slideCopiesAt(list,i){
    var gids={},puts=[];
    list.forEach(function(c){
      var at=slideCopyAt(c.s,i); if(at<0) return;
      i=at;puts.push({s:pres.slides[at],was:c.was});
    });
    return puts.map(function(p){
      if(p.was.alt){
        if(!gids[p.was.alt]) gids[p.was.alt]=altId();
        p.s.alt=gids[p.was.alt];
        if(p.was.label) p.s.label=p.was.label;
      }
      return p.s;
    });
  }
  /* the slides a clipboard key or button is for: every thumbnail picked
     when slide `i` is one of them (a master with its versions), else `i` */
  function slidesMeant(i){
    var p=filmMeant(i);
    return p.length>1?filmWithAlts(p):p;
  }
  /* what the slide `s` of the file on screen needs of it: `sets` are the
     clone sets its master draws, by their ids here */
  function slideCameFrom(s){
    var sm=s.mast&&pres.masters&&pres.masters[s.mast],sets={};
    if(sm) mastSets(Object.assign({},sm),function(id){
      if(pres.components&&pres.components[id])
        sets[id]=deep(pres.components[id]);
      return id;});
    return {deck:pres.name,col:cpsColOf(pres,s),master:sm?deep(sm):null,sets:sets,
      need:marksNeed(s),along:alongOf(pres,s.annots),lay:alongLayOf(pres,s),
      figs:liveNames(pres,[s]),tok:deep((pres.tokens&&pres.tokens.c)||{})};
  }
  /* what was done to the slides on the clipboard, in words */
  function slideClipSaid(verb){
    var n=(slideClipFrom&&slideClipFrom.all||[]).length;
    toast(n>1?n+' slides '+verb:'Slide '+verb);
  }
  function slideCopy(i){
    var s=pres.slides[i]; if(!s||slideNone('copy')) return false;
    var many=slidesMeant(i).map(function(k){return pres.slides[k];});
    if(many.length<2) many=[s];
    s=many[0];
    slideClip=deep(s);
    slideClipFrom=slideCameFrom(s);
    if(many.length>1) slideClipFrom.all=many.map(function(q){
      return {s:deep(q),from:slideCameFrom(q)};});
    cellClip=null;
    /* The last internal copy wins. The marker lets the real paste event
       distinguish this from unrelated text or pictures on the system
       clipboard; the keydown timer remains the permission-free fallback. */
    clipBuf=[];clipGrpMeta={};
    /* the slide's own words go on the system clipboard (see sysClipWrite),
       not a marker */
    var words=many.map(function(q){return (q.annots||[]).filter(function(a){
      return a&&!a.hide&&a.k!=='image'&&a.k!=='cell';}).map(annotWords)
      .filter(Boolean).join('\n\n');}).filter(Boolean).join('\n\n');
    clipMarked=false;
    sysClipWrite([],words||('Junoview slide '+slideNo(i)));
    clipBare=!words;
    return true;
  }
  function slideCut(i){
    if(!pres.slides[i]||slideNone('cut')) return false;
    var many=slidesMeant(i);
    if(many.length>1&&many.length>=pres.slides.length){
      toast('A presentation keeps at least one slide',5000);return true;}
    if(many.some(function(k){return partGuardMove(k);})) return true;
    posterWipeGuard('Cut','this poster page',pageOf().poster,function(){
      histSettle();
      if(!slideCopy(i)) return;
      if(many.length>1) delSlides(many); else delSlide(i,true);
      slideClipSaid('cut');
    });
    return true;
  }
  function slidePaste(i){
    if(!slideClip) return false;
    if(slideClipFrom&&slideClipFrom.all) return slidesPaste(i);
    var src=slideClip;
    if(slideClipFrom&&slideClipFrom.deck!==pres.name){
      src=slideForThisDeck(slideClip,slideClipFrom);
      linksOfSlides([src]);
    }
    return putSlideCopy(src,i);
  }
  /* Several copied together go in together, in their order, as one undo
     step, and are left picked. A slide's versions are its versions here
     too, in a group of their own. */
  function slidesPaste(i){
    if(slideNone('paste')) return false;
    var far=slideClipFrom.deck!==pres.name,
      list=slideClipFrom.all.map(function(c){
        return {s:far?slideForThisDeck(c.s,c.from):c.s,was:c.s};});
    if(far) linksOfSlides(list.map(function(c){return c.s;}));
    var puts=slideCopiesAt(list,i);
    if(!puts.length) return false;
    filmPickNew(puts);
    normSections();markDirty();refresh();
    return true;
  }
  /* A slide moving between decks. Its clone ties and its custom shows
     belong to its old deck and are left behind (an object pasted across
     decks is the same), and so is the collection it shows, unless this one
     is made from it too. `from` is slideCameFrom's. */
  function slideForThisDeck(s,from){
    var cp=deep(s);
    delete cp.cuts;
    needsPut(from.need);
    alongPut(from.along,pres,cp.annots);
    liveLeft([cp],from.figs);
    if(from.tok&&typeof kitCarryColours==='function')
      kitCarryColours(from.tok,pres,[cp]);
    (cp.annots||[]).forEach(function(a){if(a) cmpUnmark(a);});
    cpsCome(cp,from.col,pres);
    if(typeof projPicUntie==='function') projPicUntie([cp]);
    if(cp.mast&&from.master) cp.mast=slideMastHere(from);
    else delete cp.mast;
    alongLay(from.lay,pres,cp,function(id){
      return id===s.mast?cp.mast:'';});
    return cp;
  }
  /* A slide's master comes along by what it looks like: the same master
     here is worn, else it is copied in, with the clone sets it draws under
     set ids of this deck's own. */
  function slideMastHere(from){
    var m=deep(from.master),st=cmpStore(),mm=mastStore(),hit='',
      sets=from.sets||{};
    delete m.lk;
    /* a master with what its sets draw in place of their ids */
    function drawn(x,of){
      var o=partMastBody(x);
      ['cmp','cmp2'].forEach(function(k){o[k]=(x[k]&&of[x[k]])||'';});
      return JSON.stringify(o);
    }
    var want=drawn(m,sets);
    Object.keys(mm).forEach(function(k){
      if(!hit&&drawn(mm[k],st)===want) hit=k;});
    if(!hit){
      mastSets(m,function(id){
        if(!sets[id]) return '';
        var nid=nextCmpId();
        st[nid]=deep(sets[id]);return nid;});
      hit=nextMastId();mm[hit]=m;
    }
    return hit;
  }
  /* ---- Reuse slides ----
     Your presentations are listed down the side (a file kept in a binder
     by its own name, the binder beside it; a presentation set aside in a
     binder's `gone` never appears), narrowed by the words on their slides
     (the library's Find: pvWords, cached). A presentation's slides show as
     thumbnails, picked with a click (Shift: a run; Pick all). Insert puts
     them after the slide on screen, in order, as one Ctrl+Z. Keep source
     formatting brings each slide's look with it: its master
     (slideForThisDeck), the source's colours written in where the slide
     named a deck colour, its page as the slide's own background, and the
     source's faces on words that had none of their own. Unticked, the
     slide takes this presentation's look: no master or background of its
     own, and its words' colours and faces re-stamped from this deck's
     styles. */
  var rsNow={deck:'',pick:[],anchor:-1,q:'',hits:{},token:0};
  var RS_KEEP_KEY='semopts:'+SCOPE+':reuse-keep';
  function rsKeepOn(){return lsGet(RS_KEEP_KEY)==='1';}
  /* the presentations you could take slides from, with how each reads */
  function rsDecks(){
    var gone={},bins=[],out=[],seen={};
    var names=savedNameList().concat(draftNames());
    names.forEach(function(n){
      var f=presFacts(n);
      if(f&&f.kind==='binder'){
        bins.push(n);(f.gone||[]).forEach(function(g){gone[g]=1;});}
    });
    names.forEach(function(n){
      if(!n||seen[n]||gone[n]||(pres&&n===pres.name)) return;
      seen[n]=1;
      var f=presFacts(n);
      if(!f||f.kind||!f.slides||f.items) return;
      var home=(typeof binderHomeOf==='function')?binderHomeOf(n):'';
      out.push({name:n,label:home?binderShort(home,{deck:n,own:1}):n,
        home:home,slides:f.slides});
    });
    return out.sort(function(a,b){
      return nameCmp(a.label,b.label)||nameCmp(a.home,b.home);});
  }
  function rsOpen(){
    var d=$('#rs-dlg');
    if(!d||!pres||isViewPres(pres)) return;
    if(typeof isColPres==='function'&&isColPres(pres)) return;
    flushTextEdits();
    rsNow={deck:'',pick:[],anchor:-1,q:'',hits:{},token:rsNow.token+1};
    var f=$('#rs-find'); if(f) f.value='';
    var k=$('#rs-keep'); if(k) k.checked=rsKeepOn();
    d.hidden=false;
    rsList();
    rsDraw();
    setTimeout(function(){if(f) f.focus();},0);
  }
  function rsClose(){var d=$('#rs-dlg'); if(d) d.hidden=true;}
  function rsList(){
    var host=$('#rs-list'); if(!host) return;
    host.innerHTML='';
    var list=rsDecks(),q=rsNow.q;
    /* with no other presentation there is nothing to search or insert */
    host.closest('.rs-box').classList.toggle('is-none',!list.length);
    if(q) list=list.filter(function(x){
      return (rsNow.hits[x.name]||[]).length
        ||x.label.toLowerCase().indexOf(q.toLowerCase())>=0;});
    if(!list.length){
      var no=document.createElement('div');no.className='rs-none';
      no.textContent=q?(rsNow.busy?'Searching\u2026':'No slide says \u201c'+q
        +'\u201d'):'No other presentations yet';
      host.appendChild(no);
      return;
    }
    if(!rsNow.deck||!list.some(function(x){return x.name===rsNow.deck;})){
      rsNow.deck=list[0].name;rsNow.pick=[];rsNow.anchor=-1;}
    list.forEach(function(x){
      var b=document.createElement('button');b.type='button';
      b.className='rs-row'+(x.name===rsNow.deck?' on':'');
      b.setAttribute('role','option');
      b.setAttribute('aria-selected',String(x.name===rsNow.deck));
      b.dataset.deck=x.name;
      var nm=document.createElement('span');nm.className='rs-nm';
      nm.textContent=x.label;b.appendChild(nm);
      var sub=document.createElement('span');sub.className='rs-sub';
      var hits=(rsNow.hits[x.name]||[]).length;
      sub.textContent=(q&&hits?hits+' of '+x.slides+' slide'
        +(x.slides===1?'':'s')+' match':x.slides+' slide'
        +(x.slides===1?'':'s'))+(x.home?', in '+x.home:'');
      b.appendChild(sub);
      b.addEventListener('click',function(){
        if(rsNow.deck===x.name) return;
        rsNow.deck=x.name;rsNow.pick=[];rsNow.anchor=-1;
        rsList();rsDraw();
      });
      host.appendChild(b);
    });
  }
  /* the words, every presentation in turn, a few at a time so the dialog
     answers while the big ones are read */
  function rsSearch(q){
    rsNow.q=q;rsNow.hits={};
    var tok=++rsNow.token,list=rsDecks(),i=0;
    if(!q){rsNow.busy=false;rsList();rsDraw();return;}
    rsNow.busy=true;rsList();
    (function step(){
      if(tok!==rsNow.token) return;
      var t0=Date.now();
      while(i<list.length&&Date.now()-t0<40){
        var n=list[i++].name,h=[];
        try{h=pvMatches(n,q);}catch(e){h=[];}
        if(h.length) rsNow.hits[n]=h;
      }
      if(i<list.length){setTimeout(step,0);return;}
      rsNow.busy=false;rsList();rsDraw();
    })();
  }
  function rsDraw(){
    var head=$('#rs-head'),host=$('#rs-tiles'),ins=$('#rs-insert');
    if(!head||!host) return;
    head.innerHTML='';host.innerHTML='';
    var d=rsNow.deck?pvDeck(rsNow.deck):null;
    if(ins){
      var n=rsNow.pick.length;
      ins.disabled=!n||!d;
      ins.innerHTML=bic('plus')+' ';
      ins.appendChild(document.createTextNode(n?'Insert '+n+' slide'
        +(n===1?'':'s'):'Insert'));
    }
    if(!d) return;
    var row=rsDecks().filter(function(x){return x.name===rsNow.deck;})[0];
    var t=document.createElement('span');t.className='rs-title';
    t.textContent=row?row.label:rsNow.deck;head.appendChild(t);
    var sp=document.createElement('span');sp.className='deck-spring';
    head.appendChild(sp);
    function hb(words,fn,title){
      var b=document.createElement('button');b.type='button';
      b.className='dbtn rbn-sm';b.textContent=words;b.title=title;
      b.addEventListener('click',fn);head.appendChild(b);return b;
    }
    var hits=rsNow.hits[rsNow.deck]||[];
    if(rsNow.q&&hits.length) hb('Pick the '+hits.length+' that match',
      function(){rsNow.pick=hits.slice();rsDraw();},
      'Pick every slide that says \u201c'+rsNow.q+'\u201d');
    hb('Pick all',function(){
      rsNow.pick=(d.slides||[]).map(function(s,i){return i;});rsDraw();},
      'Pick every slide of this presentation');
    hb('Clear',function(){rsNow.pick=[];rsDraw();},'Pick none').disabled=
      !rsNow.pick.length;
    var keep={p:pres,paint:paintSlide,h:miniHNow},W=150,first=null;
    try{
      pres=d;
      var pg=pageOf((d.slides||[])[0]);
      miniHNow=Math.max(24,Math.round(W*pg.mm[1]/pg.mm[0]));
      (d.slides||[]).forEach(function(s,i){
        var b=document.createElement('button');b.type='button';
        var on=rsNow.pick.indexOf(i)>=0,hit=hits.indexOf(i)>=0;
        b.className='rs-tile'+(on?' picked':'')+(hit?' hit':'');
        b.setAttribute('aria-pressed',String(on));
        var m;
        try{m=miniDiagram(s);}
        catch(err){m=document.createElement('span');m.className='mini-diagram free';}
        m.style.width=W+'px';m.style.height=miniHNow+'px';
        b.appendChild(m);
        var cap=document.createElement('span');cap.className='rs-cap';
        var tt='';
        try{tt=slideHeading(s)||slideTitle(s)||'';}catch(err){tt='';}
        cap.textContent=slideNoOf(d,i)+'  '+tt;b.appendChild(cap);
        b.title=on?'Leave this slide out'
          :'Pick this slide (Shift+click for several)';
        b.addEventListener('click',function(e){rsTile(i,e);});
        host.appendChild(b);
        if(hit&&!first) first=b;
      });
    } finally {pres=keep.p;paintSlide=keep.paint;miniHNow=keep.h;}
    if(first) try{first.scrollIntoView({block:'nearest'});}catch(err){}
  }
  function rsTile(i,e){
    var p=rsNow.pick.slice(),at=p.indexOf(i);
    if(e&&e.shiftKey&&rsNow.anchor>=0){
      var lo=Math.min(rsNow.anchor,i),hi=Math.max(rsNow.anchor,i);
      for(var k=lo;k<=hi;k++) if(p.indexOf(k)<0) p.push(k);
    } else if(at>=0) p.splice(at,1);
    else p.push(i);
    rsNow.anchor=i;
    rsNow.pick=p.sort(function(a,b){return a-b;});
    rsDraw();
  }
  /* the source deck's colours and faces, as that deck has them */
  function rsLookOf(src){
    var keep=pres,out={c:{},face:{}};
    try{
      pres=src;
      out.c=tokens().c;
      ['body','title','subtitle'].forEach(function(r){
        out.face[r]=deckFace(r);});
    } finally {pres=keep;}
    return out;
  }
  var RS_WORDS={text:1,html:1,code:1,src:1,alt:1,title:1,sub:1,notes:1,
    label:1,name:1,say:1,cap:1,url:1,out:1};
  /* every deck colour a slide names, written in as the source has it */
  function rsBake(o,c){
    if(Array.isArray(o)) return o.map(function(x){return rsBake(x,c);});
    if(o&&typeof o==='object'){
      Object.keys(o).forEach(function(k){
        if(RS_WORDS[k]) return;
        o[k]=rsBake(o[k],c);});
      return o;
    }
    if(typeof o==='string'&&/^@[a-z][a-z0-9-]*$/i.test(o)){
      var key=o.slice(1);
      if(key!=='section'&&c[key]) return c[key];
    }
    return o;
  }
  function rsSlideFor(s,src,keepLook){
    /* what it needs, as its own file has it */
    var cp,from=withDeck(src,function(){return slideCameFrom(s);});
    if(keepLook){
      /* (its colours are written out below) */
      delete from.tok;
      cp=slideForThisDeck(s,from);
      var look=rsLookOf(src);
      rsBake(cp,look.c);
      var mb=cp.mast&&mastStore()[cp.mast]&&mastStore()[cp.mast].bg;
      if(!cp.bg&&!mb) cp.bg=look.c.page;
      var here={body:deckFace('body'),title:deckFace('title'),
        subtitle:deckFace('subtitle')};
      (cp.annots||[]).forEach(function(a){
        if(!a||(a.k!=='text'&&a.k!=='table')||a.font) return;
        var r=(a.style==='title'||a.style==='subtitle')?a.style:'body';
        if(look.face[r]&&look.face[r]!==here[r]) a.font=look.face[r];
      });
    } else {
      cp=deep(s);
      needsPut(from.need);
      alongPut(from.along,pres,cp.annots);
      alongLay(from.lay,pres,cp,function(){return '';});
      if(typeof projPicUntie==='function') projPicUntie([cp]);
      kitCarryColours(from.tok,pres,[cp]);
      delete cp.mast;delete cp.bg;delete cp.cuts;
      (cp.annots||[]).forEach(function(a){
        if(!a) return;
        cmpUnmark(a);
        var d=a.style&&styleDef(a.style);
        if(!d) return;
        if(d.font) a.font=d.font; else delete a.font;
        if(d.color) a.color=d.color; else delete a.color;
      });
      cpsCome(cp,from.col,pres);
    }
    liveLeft([cp],from.figs);
    return cp;
  }
  function rsInsert(){
    var d=rsNow.deck?pvDeck(rsNow.deck):null;
    if(!d||!rsNow.pick.length||!pres) return;
    var keepLook=!!($('#rs-keep')||{}).checked;
    lsSet(RS_KEEP_KEY,keepLook?'1':'0',true);
    var row=rsDecks().filter(function(x){return x.name===rsNow.deck;})[0];
    var from=row?row.label:d.name;
    histSettle();
    var at=Math.min(cur,pres.slides.length-1),first=-1,n=0;
    var list=rsNow.pick.map(function(i){return (d.slides||[])[i];})
      .filter(Boolean).map(function(s){return rsSlideFor(s,d,keepLook);});
    linksOfSlides(list);
    list.forEach(function(cp){
      var put=slideCopyAt(cp,at);
      if(put<0) return;
      if(first<0) first=put;
      at=put;n++;
    });
    rsClose();
    if(!n) return;
    cur=first;activePane=-1;selAnnot=null;selSet=[];
    normSections();markDirty();refresh();
    toast(n+' slide'+(n===1?'':'s')+' added from “'+from
      +'”',5000);
  }
  function rsBoot(){
    var hr=$('#hm-reuse');
    if(hr) hr.addEventListener('click',rsOpen);
    ['rs-close','rs-cancel'].forEach(function(id){
      var b=$('#'+id); if(b) b.addEventListener('click',rsClose);});
    var ins=$('#rs-insert');
    if(ins) ins.addEventListener('click',rsInsert);
    var d=$('#rs-dlg');
    if(d) d.addEventListener('click',function(e){if(e.target===d) rsClose();});
    var f=$('#rs-find'),t=null;
    if(f) f.addEventListener('input',function(){
      clearTimeout(t);
      t=setTimeout(function(){rsSearch(f.value.trim());},250);
    });
  }
  /* duplicate in place */
  function dupSlide(i){
    var s=pres.slides[i]; if(!s||slideNone('duplicate')) return false;
    return putSlideCopy(s,i);
  }
  /* ---- An empty copy of a slide ----
     The same boxes in the same places and looks, with nothing in them: a
     text box and a shape wait for their words (a prompt, never shown or
     exported, as a layout's are), a table keeps its rows and columns with
     no words in them, a code box no code, an HTML box no HTML. What shows
     something made or kept elsewhere (a notebook's figure, a picture, a
     clip, a chart, a web page) is an empty frame where it was. Shapes,
     lines, arrows and drawings are the slide's design and stay, as its
     number does. What was said about it goes: its notes, its comments, its
     narration, and the collection it was made from. Every box stays where
     it was in the list, so an empty clone can link each to its original. */
  /* what each kind has from what was in it; `all`, what ties any object to
     another one's contents, to its set of clones or to a collection */
  var EMPTY_GONE={all:'tie fb fbf fbm cmp ci cinst cit cr cs ct cg',
    text:'html paras runs pg at note bib bibCont bibN bibTitle link',
    cell:'ref part lockver emb crop win pfx flipH flipV alt dec autoNote '
      +'nbpath nbfile nbtitle link',
    table:'fills inks bolds fps link',
    code:'out walk sliders folds foldOut link',
    html:'js net link'};
  /* what an empty frame has from the object it stands in for */
  var EMPTY_FRAME='x y w h anch rot grp fold slot cap zk hide priv hoh anim '
    +'out outfx focus motion mo paths oid lid lnk';
  function slideEmptied(s){
    function drop(o,keys){
      keys.split(' ').forEach(function(p){delete o[p];});}
    (s.annots||[]).forEach(function(a,n){
      if(!a||a.role==='num') return;
      drop(a,EMPTY_GONE.all+' '+(EMPTY_GONE[a.k]||''));
      /* its steps, when there are words in them */
      if((a.states||[]).some(function(st){
        return st&&(st.text!=null||st.html!=null||st.pg!=null);}))
        drop(a,'states gen');
      if(a.k==='text'){
        var sd=a.style?styleDef(a.style):null;
        a.text=(a.maths||a.md)?'':(sd&&sd.label)||'Text';a.ph=1;
      } else if(a.k==='table'&&Array.isArray(a.rows)){
        a.rows=a.rows.map(function(r){
          return Array.isArray(r)?r.map(function(){return '';}):r;});
        (a.groups||[]).forEach(function(g){if(g) g.text='';});
      } else if(a.k==='code'){a.text='';cbShutPut(a,false);}
      else if(a.k==='html') a.html='';
      else if(/^(image|flip|video|web|chart)$/.test(a.k)){
        var f={k:'cell'},want=a.k==='chart'?'chart':slotWantAt(s,a);
        EMPTY_FRAME.split(' ').forEach(function(p){
          if(a[p]!=null) f[p]=a[p];});
        if(want) f.want=want;
        s.annots[n]=f;
      }
    });
    drop(s,'notes comments narr hidden ci cs cp bibAuto');
    if(s.layout==='title') s.title=s.sub='';
    return s;
  }
  /* Duplicate, empty: this slide's layout as a new slide after it */
  function dupSlideEmpty(i){
    var s=pres.slides[i]; if(!s||slideNone('duplicate')) return;
    var at=slideCopyAt(s,i);if(at<0) return;
    slideEmptied(pres.slides[at]);
    cur=at;activePane=-1;selAnnot=null;selSet=[];
    normSections();markDirty();refresh();
  }
  /* Clone, empty: the same, each box kept in step with its original in
     place, size and look; its words and pictures are its own */
  var LNK_EMPTY_KEYS=['font','textSize','textColor','textOpacity','textFx',
    'textAlign','textSpace','boxFill','bgOpacity','border','opacity',
    'shadow','turn','w','h','x','y'];
  function cloneSlideEmpty(i){
    var s=pres.slides[i]; if(!s||slideNone('duplicate')) return;
    var at=slideCopyAt(s,i);if(at<0) return;
    slideEmptied(pres.slides[at]);
    var n=lnkLinkSlideCopies(i,at,LNK_EMPTY_KEYS);
    cur=at;activePane=-1;selAnnot=null;selSet=[];
    normSections();markDirty();refresh();
    if(n) toast('Empty clone added. It follows this slide’s layout');
  }
  /* duplicate first so the copy owns a remapped internal link graph, then
     join only the object pairs that exist now. New objects on either slide
     are deliberately outside this relationship. */
  function cloneSlide(i){
    var s=pres.slides[i]; if(!s||slideNone('duplicate')) return;
    var at=slideCopyAt(s,i);if(at<0) return;
    var n=lnkLinkSlideCopies(i,at);
    cur=at;activePane=-1;selAnnot=null;selSet=[];
    normSections();markDirty();refresh();
    var made=(s.annots||[]).length;
    toast('Clone made'
      +(made?'. A change on one slide shows on both':''));
  }

  /* ---------- mode switching ---------- */
  /* ---- Edit mode and the file controls ----
     The document actions live permanently in the left column, so there is
     nothing to borrow into the ribbon. With its head gone the panel is
     just the slide strip. ---- */
  /* The document actions live permanently in the left column (Notebooks,
     then File/Save/undo/redo and the save readout, then the thumbnails),
     so nothing is borrowed into the ribbon and nothing is restored on
     leaving. */
  function syncTopBar(){
    var dt=$('.deck-top',deckEl);
    /* Row 1 of the deck holds exactly one bar, never both. Presenting gets
       .deck-top, which is only a way out. Editing and building get
       .deck-qat, the document's own controls: File, Save, undo/redo, the
       name, Find, zoom, Present. */
    var qat=$('#deck-qat',deckEl);
    var editing=(mode==='edit'||mode==='create');
    if(dt) dt.hidden=editing;
    if(qat) qat.hidden=!editing;
    /* the first moment the bar has a real width to be judged against */
    if(editing) requestAnimationFrame(fitQat);
    /* the strip carries File, Find, Full screen and Present, so it shows
       while building too, without its ribbon tabs and settings there
       (deck.css) */
    var tabs=$('#rbn-tabs',deckEl);
    if(tabs) tabs.hidden=!editing;
    var xb=$('#deck-exit');
    if(xb){
      /* This bar is shown only while presenting. Keeping its wording fixed
         means it cannot briefly describe a different, destructive-sounding
         action while the editor changes mode. */
      xb.innerHTML=bic('return')+' End show';
      xb.title='End the show (Esc)';
    }
    syncLateButton();
    /* Phone remote shows while presenting (66b) */
    if(typeof prmSync==='function') prmSync();
    /* every talk starts with the bar folded (unless it was kept) */
    if(typeof presBarPeek==='function') presBarPeek(false);
    if(mode==='view'&&typeof renderDeckPresentationDrawer==='function')
      renderDeckPresentationDrawer();
  }
  /* ---- A mode switch lays the editor out once ----
     Going to a deck, starting a talk and ending one would otherwise repeat
     the same work: the page fitted and its items rendered by every step
     that changes the stage's size (applyZoom, see zoomHold), the ribbon
     fitted by every step that shows or hides a control (fitEditRibbon, see
     ribbonFitHold), and the whole editor styled and laid out halfway
     through by the focus hand-over's first offsetParent, only for the
     strip, the stage and the ribbon to dirty it all again. The outermost
     setUIMode holds the first two and lets go where their answers are
     needed: the ribbon before the strip and the slide are drawn, the page
     by the slide's own render. The keyboard is handed to the editor at the
     end, when everything it chooses between is in place. A switch nested
     inside another runs under the outer one's hold. */
  var modeSwitching=false;
  /* A light open: the first frame is the whole switch. The deck a
     collection has just been made into, and the one Open slides opens,
     are a click away from the page they were made from. What does not
     change that first frame (the page behind made inert, which restyles
     all of it under an editor that covers it; the keyboard's hand-over,
     which lays the editor out to find a visible control; and the address)
     comes a frame later, at idle, as when a parked editor is shown again
     (cpsResume). Set around such an open only, by the one opening it. */
  var deckOpenLight=false,qatFitOnce=false;
  function deckAfterFrame(fn){
    var back=pres,m=mode;
    var idle=(typeof requestIdleCallback==='function')
      ?function(f){requestIdleCallback(f,{timeout:250});}
      :function(f){setTimeout(f,0);};
    requestAnimationFrame(function(){idle(function(){
      /* the deck shut, another opened or the mode changed since: whatever
         did that set the page and the keyboard as it wanted them */
      if(deckEl.hidden||pres!==back||mode!==m) return;
      fn();
    });});
  }
  var talkPanesKept=[],talkStoryKept=null;
  function setUIMode(m){
    /* a page of the project's own is up: the file under it is out of
       sight, so the show is the project's */
    if(m==='view'&&mode!=='view'&&typeof projUp==='function'&&projUp()){
      folderPresentHere();return;}
    /* the Talk pane opened early (Talk settings) is the show's pane again */
    var tpE=$('#talkpane');
    if(tpE&&tpE.classList.contains('tk-early')){
      tpE.classList.remove('tk-early');tpE.hidden=true;
      tpE.style.top='';tpE.style.maxHeight='';}
    if(m!=='view'&&typeof showEndSet==='function') showEndSet(false);
    /* a file's show in the project's show (57v) ends on File control */
    var back=typeof pjShowOn==='function'&&pjShowOn()&&!pjShowBusy
      &&m!=='view'&&mode==='view';
    var outer=!modeSwitching;
    if(outer){modeSwitching=true;zoomHold++;ribbonFitHold=true;}
    try{setUIModeRun(m,outer);}
    finally{
      if(outer){
        modeSwitching=false;
        try{
          /* a first fit put after the frame keeps its hold */
          if(ribbonFitHold&&!ribbonFitLater) ribbonFitRelease();
        } finally {
          zoomHold--;
          if(!zoomHold&&zoomOwed){zoomOwed=false;applyZoom();}
        }
      }
    }
    if(back) pjShowBack();
    /* the show of a presentation of the site's has an address of its own
       (deckState) */
    if(outer&&!deckEl.hidden&&pres&&learnIdOf(pres.name)) routeSync();
  }
  function setUIModeRun(m,outer){
    /* a notes page is written on; there is nothing to show */
    if(m!=='edit'&&pres&&typeof presKind==='function'
       &&presKind(pres)==='notes') m='edit';
    /* the stage holds the keyboard (deckFocusTake), and the side panel
       hides it: read before anything here changes the view */
    var stageHad=document.activeElement===stage;
    /* a word still being typed is the deck's before the mode changes. The
       renders that used to commit it on the way (applyZoom's) are held now,
       and the slide's own render empties the stage first. */
    flushTextEdits();
    if(m!=='edit'&&typeof chartDlgLeave==='function') chartDlgLeave();
    if(m!=='edit'&&typeof jnShut==='function') jnShut();
    /* F5 starts the show with a menu or a sheet open over the slide */
    if(m==='view'&&mode!=='view'&&typeof overShutAll==='function')
      overShutAll(true);
    routeFlush();   /* a talk's address, if its last click is still due */
    if(m==='edit'||m==='create') initEditorTools();
    var startingTalk=(m==='view'&&mode!=='view');
    var endingTalk=(m!=='view'&&mode==='view');
    var pjShow=typeof pjShowOn==='function'&&pjShowOn();
    /* a folder's Present all or custom show ends with the show */
    if(endingTalk&&typeof folderPlayEnd==='function') folderPlayEnd();
    /* Running late belongs to one run. A named version survives the run,
       but its first audience slide must actually belong to it. */
    if(startingTalk){
      /* so does where the show has been in each part (a new show starts
         every part at its start) and the keys the slide's buttons name */
      if(typeof partShowReset==='function'){partShowReset();partKeysTitles();}
      /* and how far each clip had got, in this file or another one */
      if(typeof mediaForget==='function') mediaForget();
      lateFrom=-1;
      if(slideSkipped(cur)){
        var to=nextShown(cur,1);
        if(to<0) to=nextShown(cur,-1);
        if(to>=0) cur=to;
        /* nothing left to play because every slide is hidden */
        else if(!activeCut())
          toast('Every slide is hidden, so this slide is shown');
        else {
          var emptyName=(cutMap()[activeCut()]||{}).name||'version';
          showCut='';
          toast('“'+emptyName+'” has no slides, so every slide is shown');
        }
      }
    }
    /* entering Present must not leave a fresher deck in memory than in
       the draft — the debounced write lands before the talk starts */
    if(m==='view') flushDraftWrite();
    /* ...and the pending autosave reaches its home now, before mode turns
       'view' and holds it for the end of the talk (60-saving) */
    if(startingTalk) saveBeforeShow();
    /* a rehearsal is exactly "present mode, from when it starts to when it
       ends", so it begins and ends where the mode does */
    if(startingTalk){
      /* the room is not shown a message of the editor's */
      toastAway();docToastAway();
      rehStart();
      /* and the presenter's own clock, which is a different number from
         the rehearsal's */
      if(typeof presTimerStart==='function') presTimerStart();
    }
    else if(endingTalk){
      rehStop();presTimerStop();lateFrom=-1;
      /* the saves the talk held back (60-saving autoSaveNow), at idle */
      releaseSaves();
      /* the panel belongs to the run; the settings survive it, because a
         projector does not change between runs */
      var tp=$('#talkpane');
      if(tp) tp.hidden=true;
      /* ...and its "?" goes with it. Hiding the pane only hides the
         popover: a full-screen show left by the browser's Escape (a key
         the page never sees) would keep it open, unseen, with the "?" still
         aria-expanded and its listeners on, until the next click or Escape
         anywhere. */
      qShut();
      var tbn=$('#talkbtn');
      if(tbn) tbn.setAttribute('aria-expanded','false');
    }
    mode=m;
    /* a board's show starts on its starting point */
    if(typeof sbModeChanged==='function') sbModeChanged();
    /* Quick animate is an editor mode; leaving the editor ends it */
    if(m!=='edit'&&typeof seqOn==='function'&&seqOn()) seqEnd(true);
    /* the Story strip is the editor's; the show's stage is not its to
       watch (it would re-render the strip on every click of the show, and
       its zoom would leak into the show). It is back when the show ends,
       as the panes are. */
    if(startingTalk) talkStoryKept=
      typeof storyKept==='function'?storyKept():null;
    if(m!=='edit'&&typeof storyOpen==='function'&&storyOpen()
       &&typeof storyShow==='function') storyShow(false);
    if(m!=='view'&&typeof closeDeckPresentationDrawer==='function')
      closeDeckPresentationDrawer();
    if(m!=='view'&&typeof talkToolsReset==='function') talkToolsReset();
    /* what the sliders on the slides made of things was the talk's */
    if(endingTalk&&typeof sldOver==='function') sldOver();

    var creating=(m==='create'), editing=(m==='edit');
    deckEl.classList.toggle('creating',creating);
    deckEl.classList.toggle('editing',editing);
    if(typeof barApply==='function') barApply();
    /* nothing moves: the document actions live in the left column in
       every mode */
    /* the builder panel stays visible while editing a slide */
    $('#deck-create').hidden=!(creating||editing);
    var et=$('#edit-tools'); if(et) et.hidden=!editing;
    if(editing){
      applyTab();
      /* the folded state is remembered per project, like the tab */
      if(!deckEl._foldInit){
        deckEl._foldInit=1;
        setRibbonFold(lsGet(FOLDKEY2+SCOPE)==='1');
        /* the auto-hides are remembered the same way and come back in the
           same place: the first moment the ribbon and the panels have real
           geometry to be measured against */
        setRibbonAuto(lsGet(RBNAUTOKEY+SCOPE)==='1');
      }
      syncPaneDock();
    }
    /* The top bar earns its row or does not appear. While editing it has
       nothing to show: a presentation keeps File and Save in the panel
       head, so the bar would be a redundant button and a row of wasted
       height. */
    syncTopBar();
    document.body.classList.toggle('creating-docs',
      (creating||editing)&&!deckEl.hidden);
    document.body.classList.toggle('slide-editing',
      editing&&!deckEl.hidden);
    var full=!creating&&!deckEl.hidden;
    document.body.classList.toggle('deck-open',full);
    /* the window's scrollbar gutter goes in the same frame as the class:
       a frame late, the editor is first drawn a scrollbar narrower and
       then widens, and the page moves sideways under the pointer */
    colGutter();
    /* ...and the open files' tabs are drawn and in the title row before
       the ribbon and the page are fitted under it. The strip's build draws
       them too, but a frame after the page on a light open, and app.js
       moves the row on the body's class from an observer that runs only
       after this returns: fitted first, the row would be measured with
       the deck's name in it, and everything under it would move once the
       tabs come */
    if(editing&&!deckEl.hidden) renderPresRow(true);
    if(!deckEl.hidden&&typeof APP.homeTabsRow==='function')
      APP.homeTabsRow();
    /* the same condition as the class, so the two can never disagree about
       whether this is a full-screen surface; a frame later for a light
       open (deckOpenLight), under the editor's cover */
    var light=deckOpenLight&&full&&editing;
    if(light) deckAfterFrame(function(){deckIsolate(true,true);});
    else deckIsolate(full,editing);
    /* where the keyboard was is read now; it is handed over at the end */
    var takeFocus=full&&deckFocusNote();
    /* ...and when it was on the stage, which the side panel hides, it is
       handed to the panel. Otherwise Escape back to it would drop the
       keyboard on the page. */
    if(stageHad&&creating&&!deckEl.hidden) takeFocus=true;
    selAnnot=null;selSet=[];
    if(m==='view') revealCount=0;   /* start the build sequence fresh */
    /* the panes the show closes, opened again when it ends */
    if(startingTalk) talkPanesKept=panesOpen();
    if(!editing){                   /* Objects pane is an editing tool */
      var sp=$('#selpane'); if(sp) sp.hidden=true;
      var ob=$('#objects-btn');
      if(ob) ob.setAttribute('aria-pressed','false');
      /* Notes are an editing pane too. Leaving it open would put the pane
         over the audience's slide after the ribbon disappeared. */
      var np=$('#notespane'); if(np) np.hidden=true;
      var nb=$('#notes-btn');
      if(nb) nb.setAttribute('aria-pressed','false');
      /* ...and Comments, which are the working deck's and never the
         talk's */
      var cpn=$('#compane'); if(cpn) cpn.hidden=true;
      var cbn=$('#comments-btn');
      if(cbn) cbn.setAttribute('aria-pressed','false');
      /* ...and Scripts, the editor's own */
      var spn=$('#scrpane');
      if(spn){spn.hidden=true;spn.classList.remove('scr-full');}
      var scb=$('#cb-scripts');
      if(scb) scb.setAttribute('aria-pressed','false');
      if(typeof cdmClose==='function') cdmClose();
      animPaneClose();
      rbnGalleryClose();
      /* MutationObserver catches every ordinary pane toggle, but it is
         asynchronous; presenting must fit the page before this turn's
         render/fullscreen work starts. */
      syncPaneDock();
    }
    /* A custom layout may have moved contextual controls out of #et-fmt,
       so hiding that one holder cannot reset the ribbon. showFmt owns the
       complete list and now sees the cleared selection above. */
    showFmt();
    if(editing) setTool('select');
    /* real full screen while presenting (browser chrome gone), unless the
       show was asked for in a window (showInWindow) */
    if(m!=='view'&&!pjShow) showWin=false;
    if(startingTalk){
      showHadFull=editFull&&!showWin&&!!document.fullscreenElement;
      if(showHadFull){
        editFull=false;deckEl.classList.remove('editfull');showHoldEsc();}
    } else if(showHadFull&&m!=='view'){
      showHadFull=false;
      if(editing&&document.fullscreenElement){
        editFull=true;deckEl.classList.add('editfull');}
    }
    try{
      if(m==='view'&&!deckEl.hidden&&!showWin&&fullTarget().requestFullscreen
         &&!document.fullscreenElement) showFillScreen();
      /* ...but full-screen EDITING is deliberate, not a leftover from
         presenting: leaving it alone here is what lets a deck be edited
         full screen at all (every mode re-apply would otherwise drop it) */
      /* ...and so is the project's show, which goes on between its files
         (57v) */
      else if(m!=='view'&&document.fullscreenElement&&!editFull&&!pjShow)
        document.exitFullscreen().catch(function(){});
      if(m!=='view'&&!pjShow) showFreeEsc();
    }catch(err){}
    if(m!=='edit'&&editFull){
      editFull=false;deckEl.classList.remove('editfull');
      try{if(document.fullscreenElement)
        document.exitFullscreen().catch(function(){});}catch(err2){}
    }
    applySideRibbon();
    syncViewBtns();
    /* entering edit mode is the first moment the deck has a real width,
       and so the first moment the strip's ceiling can be worked out. A
       width restored from localStorage is clamped by --film-max here
       rather than squeezing the stage on open */
    if(m==='edit') requestAnimationFrame(function(){
      fitFilmMax();fitEditRibbon();});
    /* every control this switch shows or hides is in place: the ribbon is
       fitted now, once, before the slide is fitted under it. The first
       time a light open fits it, that happens after the slide's first
       frame (ribbonFitAfterFrame: its height is fixed, so the stage is the
       same either way). */
    if(outer&&light&&!ribbonFitStats.fits) ribbonFitAfterFrame();
    else if(outer) ribbonFitRelease();
    if(creating||editing){
      activePane=-1;
      /* Back to a strip that is still right. Coming back to the editor
         (from a notebook tab, Home, a pick or the end of a talk) would
         otherwise rebuild every row of the strip to show what it already
         showed. Entering the editor is a slide change as far as the strip
         is concerned: filmMoveMark keeps the rows when nothing they draw
         has changed since they were built (the deck, its slides, every
         edit, the view, the width, and deckViewGen, which counts whatever
         reached the deck while it was hidden) and rebuilds them
         otherwise. */
      /* The slide first. A strip with no rows yet (the editor's first open
         in a session, or the first after its rows were let go) has nothing
         to keep, and building it is a large part of that open's one long
         task. On a light open it is built a frame after the slide, in a
         task of its own. Its column's width is its own and does not move
         the stage. */
      /* ...but the sheet bar the strip's build puts up is the stage's: it
         takes 30px off its height, so a page fitted and drawn without it
         would be fitted again a beat later, 6% smaller, under a pointer
         already aimed at it, and a press would land on the empty page beside
         the text box it was meant for. Whether the bar is up is settled
         here, before the slide's fit, and its tabs are drawn with it,
         with what the ribbon shows for this deck's folder and parts
         (shtRender's pzSync): a frame late, the bar's Add would move along
         as its tabs come, and the File control tab would be drawn and
         then taken out of the strip, moving the tabs after it. */
      if(editing&&light&&!filmRows.size){
        if(typeof shtRender==='function') shtRender();
        deckAfterFrame(function(){
          filmNav=true;
          try{renderCreate();}finally{filmNav=false;}
        });
      } else if(editing){
        filmNav=true;
        try{renderCreate();}finally{filmNav=false;}
      } else renderCreate();
    }
    if(!creating) renderSlide();
    /* the bar's title depends on the mode, and openDeck calls status()
       before the mode is set — so it is refreshed once more here */
    status();
    /* one more group pass, now that renderSlide has drawn the bar for this
       slide, after showFmt's pass above */
    if(editing&&typeof syncRibbonGroups==='function') syncRibbonGroups();
    /* the editor is laid out once, here, instead of twice: the first
       visible control is asked for now that the strip, the slide and the
       ribbon are what they will be (the focus hand-over) */
    /* ...once the open files' tabs are in this title row. They come on the
       body's class (app.js homeTabsRow, an observer that runs after this
       returns), and their arrival hides the deck's name. The control
       chosen before they came was #qat-name, so the keyboard would end on
       the page. Placed first, what is chosen stays. */
    if(takeFocus&&!deckEl.hidden&&typeof APP.homeTabsRow==='function')
      APP.homeTabsRow();
    if(takeFocus&&!deckEl.hidden){
      if(light) deckAfterFrame(deckFocusTake);
      else deckFocusTake();
    }
    /* The title row lines its right end up with the row under it
       (qatAlign), and what asks for that is an observer, a frame after the
       editor shows. Every later open finds the row as the last fit left
       it; the first of a session has nothing lined up yet, so Search and
       Save were drawn and then moved. That first fit is made here. */
    if(editing&&!deckEl.hidden&&!qatFitOnce){qatFitOnce=true;fitQat();}
    if(startingTalk||endingTalk) presenterSync();
    /* the presenter window ends with the show, as PowerPoint's does, its
       clock included */
    if(endingTalk) presenterClose();
    /* the show's first slide records (a recording run) or speaks; the end
       of the show puts the microphone and the voice down */
    if(startingTalk&&typeof narrShowStart==='function') narrShowStart();
    if(endingTalk&&typeof narrShowStop==='function') narrShowStop();
    /* the first slide's time starts with the show and ends with it */
    if(startingTalk) advShowStart();
    if(endingTalk) advShowStop();
    /* the talk's ink is offered to the slides once the show has ended
       (asked over whatever the show went back to), or let go */
    if(endingTalk&&typeof inkLeave==='function') inkLeave();
    if(endingTalk&&editing){
      talkPanesKept.forEach(function(p){paneShow(p);});
      if(talkPanesKept.indexOf('notespane')>=0) renderNotesPane();
      talkPanesKept=[];
      if(talkStoryKept) storyAgain(talkStoryKept);
      talkStoryKept=null;
    }
  }
  function refresh(){
    if(mode==='create'){renderCreate();}
    else if(mode==='edit'){renderCreate();renderSlide();}
    else renderSlide();
    /* the URL names the slide on screen. go() stamps it, but New slide,
       Duplicate, Delete and a drag set `cur` and come here instead, so
       without this the hash would be stale and a reload would restore the
       wrong slide. setHash is a no-op when nothing changed, and a slide
       move inside one deck never pushes. */
    if(!deckEl.hidden) routeSync();
    /* the project's show: the tab lit is the file on screen (57v) */
    if(typeof pjShowDraw==='function') pjShowDraw();
    /* a live presentation's followers see the slide on screen */
    if(typeof liveLeadSoon==='function') liveLeadSoon();
  }
  /* refresh() for a change of `cur` and nothing else: the strip may then
     move its mark instead of rebuilding (filmMoveMark) */
  function refreshNav(){
    filmNav=true;
    try{refresh();}finally{filmNav=false;}
    /* the Animation tab says this slide's transition and times, with
       nothing selected before or after to bring it up to date */
    if(mode==='edit'&&typeof animRibbonSync==='function') animRibbonSync();
  }
  /* A talk's address follows it a beat later. Writing the URL
     (history.replaceState) inside each click of a show delays the next
     slide's paint. While presenting, the write waits until the clicks
     pause (ROUTE_TALK_MS) and writes where the talk is then. Leaving the
     talk or the deck, and the page being hidden or closed, write it at
     once. Moves inside one deck never push a history entry, so nothing
     about Back changes. */
  var routeT=null,ROUTE_TALK_MS=250;
  function routeSync(){
    if(mode==='view'&&!deckEl.hidden){
      clearTimeout(routeT);
      routeT=setTimeout(routeSyncNow,ROUTE_TALK_MS);
      return;
    }
    routeSyncNow();
  }
  function routeSyncNow(){
    clearTimeout(routeT);routeT=null;
    if(window.SemApp&&window.SemApp.updateHash) window.SemApp.updateHash();
    learnReady();
  }
  function routeFlush(){if(routeT) routeSyncNow();}
  /* ---- Background isolation ----
     The deck is `position:fixed` over the whole window. CSS already
     isolates three channels: the background does not scroll
     (`body.deck-open{overflow:hidden}`), it cannot be clicked through (an
     opaque z-index:100 surface) and the app's top bar leaves the tab order
     while editing. The fourth channel, `inert`, is not a CSS property:
     without it the notebook underneath stays in the accessibility tree and
     the tab order, so Tab would walk off the editor into a document nobody
     can see, and a screen reader would meet two applications at once.

     The surfaces are named rather than "every child of body except the
     deck". The deck reaches out to page-level overlays (Help, the open
     dialog, the figure lightbox, its own floating menus), and a sweep would
     take those with it and break them. These eight are the document
     application behind the deck and nothing else.

     Mode-aware. `creating` is a side panel, not a full-screen surface: the
     notebook beside it is a live drag source by design, and isolating it
     would break that gesture. So this follows `deck-open`, which is
     exactly "not creating". */
  var DECK_BEHIND = ['#apptop', '#presrail', '#presrail-show', '#docs',
    '#welcome', '#present-bar', '#present-bar-show', '#stylepanel'];
  var deckInerted = [];
  var deckFocusReturn = null;

  function deckIsolate(on,appNavLive){
    var wanted=[];
    if(on) DECK_BEHIND.forEach(function(sel){
      /* Editor navigation is deliberately shared: the logo rail and its
         horizontal tabs remain live, while every reader-only control in
         #apptop is display:none. The audience surface isolates all three. */
      if(appNavLive&&(sel==='#apptop'||sel==='#presrail'
          ||sel==='#presrail-show')) return;
      var el=$(sel); if(el) wanted.push(el);
    });
    /* Moving from the audience view to the editor revives only shared
       navigation. Every other background surface stays inert, and a
       surface that was inert before the deck remains untouched. */
    deckInerted.slice().forEach(function(el){
      if(wanted.indexOf(el)>=0) return;
      el.removeAttribute('inert');el.removeAttribute('aria-hidden');
      deckInerted.splice(deckInerted.indexOf(el),1);
    });
    wanted.forEach(function(el){
      /* something already inert is inert for its own reason, and
         un-inerting it on close would be this feature breaking another */
      if(el.hasAttribute('inert')||deckInerted.indexOf(el)>=0) return;
      el.setAttribute('inert','');el.setAttribute('aria-hidden','true');
      deckInerted.push(el);
    });
    /* the window's scrollbar gutter, which a collection's canvas gives up
       while it is on screen, is the deck's again (colGutter) */
    colGutter();
  }

  /* Focus has to GO somewhere when the background stops accepting it,
     or it stays on a control that is now inert and the next Tab starts
     from the top of the document. And it has to come back, or closing
     the editor leaves the page focused on nothing. */
  function deckTakeFocus(){
    if(deckFocusNote()) deckFocusTake();
  }
  /* the two halves, which setUIMode runs apart: where the keyboard was
     (true when it is not already inside the editor and has to be
     brought), read before the switch changes anything; and the
     hand-over, which has to measure, made once the switch is done */
  function deckFocusNote(){
    var live=document.activeElement;
    if(live&&live!==document.body&&!deckEl.contains(live))
      deckFocusReturn=live;
    return !deckEl.contains(document.activeElement);
  }
  /* ---- F6: the ribbon, the slides, the slide ----
     As in PowerPoint, F6 moves the keyboard between three areas, Shift+F6
     back: the ribbon's tab on screen, the current slide in the
     thumbnails, the slide itself or the page over it (deckOver). In the
     thumbnails the arrows walk the slides (the deck's own keys, which bring
     the focus along) and Enter picks one, as a click does. */
  function filmFocusCur(){
    var lb=deckEl.querySelector('.film-list .film-row.current .film-label');
    if(!lb||!lb.getClientRects().length) return false;
    if(!lb.hasAttribute('tabindex')) lb.setAttribute('tabindex','-1');
    try{lb.focus();}catch(e){}
    return document.activeElement===lb;
  }
  function deckF6(back){
    var a=document.activeElement,page=deckOver()||stage;
    var areas=[function(){
      var t=deckEl.querySelector('.rbn-tabs .rbn-tab[aria-selected="true"]');
      if(!t||!t.getClientRects().length) return false;
      t.focus();return document.activeElement===t;
    },filmFocusCur,function(){
      try{page.focus({preventScroll:true});}catch(e){}
      return document.activeElement===page;
    }];
    var at=-1;
    if(a&&a.closest){
      if(a.closest('.rbn-tabs,#edit-tools')) at=0;
      else if(a.closest('.deck-create')) at=1;
      else if(page.contains(a)) at=2;
    }
    var base=at<0?(back?3:-1):at;
    for(var k=1;k<=3;k++){
      var j=(((base+(back?-k:k))%3)+3)%3;
      if(areas[j]()) return true;
    }
    return false;
  }
  /* what covers the slide and has its keys: File control, or a page of the
     project's own (the box in it that scrolls, when it is read) */
  function deckOver(){
    var o=$('#fdp-col')||$('#deck-pfile>.pjr-box')||$('#deck-pfile');
    return o&&o.getClientRects().length?o:null;
  }
  function deckFocusTake(){
    var held=document.activeElement;
    /* in the editor already -- unless it is on something no longer drawn: a
       stage the view has hidden, or the row of a menu that has just shut */
    if(deckEl.contains(held)&&held.getClientRects().length) return;
    /* The editor itself: the slide stage. Every one of the deck's keys is
       the document's (PageDown, Ctrl+Z, F5, the show's Space and arrows)
       and the stage is no field they skip, so they all work from it. A
       stage answers Enter and Space with nothing of its own. The first
       visible control would be Save on opening a deck, so Enter or Space
       right after opening one would press Save, and in a show it would be
       #deck-exit, so Space after F5 from the canvas would end the talk
       instead of advancing it. tabindex -1 in deck.html makes the stage
       focusable but outside the Tab order. */
    var over=deckOver();
    if(over){
      try{over.focus({preventScroll:true});}catch(err){}
      if(document.activeElement===over) return;
    }
    /* a notes page has no slide on screen: its notes have the keys */
    if(typeof jnFocusTake==='function'&&jnFocusTake()) return;
    if(stage&&stage.getClientRects().length){
      try{stage.focus({preventScroll:true});}catch(err){}
      if(document.activeElement===stage) return;
    }
    /* the first visible control, not the first in the markup. The deck
       carries a dozen panels that are hidden most of the time, and
       focusing something inside a display:none subtree silently does
       nothing -- which looks exactly like this function not running. */
    var cand=deckEl.querySelectorAll(
      'button:not([disabled]),[href],input:not([disabled]),'
      +'select:not([disabled]),textarea:not([disabled]),[tabindex]');
    for(var i=0;i<cand.length;i++){
      var el=cand[i];
      if(el.hidden||el.offsetParent===null) continue;
      /* ...and the editor's: not the open files' tabs (the app's own row,
         lent to this title row while the editor is up), and not a field.
         The editor's keys skip whatever is typed into (the command search
         is the first visible one), so PageDown and Ctrl+Z would not work
         from where the keyboard was put. */
      if(el.closest('#open-tabs-row,#ot-files-side')) continue;
      if(/^(INPUT|SELECT|TEXTAREA)$/.test(el.tagName)) continue;
      try{el.focus();}catch(err){continue;}
      if(document.activeElement===el) return;
    }
    /* nothing focusable yet (the ribbon builds on first render), so the
       surface itself takes it -- which is what keeps Tab inside */
    if(!deckEl.hasAttribute('tabindex')) deckEl.setAttribute('tabindex','-1');
    try{deckEl.focus();}catch(err){}
  }
  /* Given back with the frame. focus() has to know the page's layout, and
     closing the editor has just changed all of it, so returning the
     keyboard at once forces a whole layout of the notebook that the tabs
     and the frame then do again. It is handed back at the next frame, when
     the layout is made anyway, unless by then the editor is open again or
     something else has taken the keyboard, which keeps it. */
  function deckReturnFocus(){
    var back=deckFocusReturn;
    deckFocusReturn=null;
    var raf=window.requestAnimationFrame||function(f){return setTimeout(f,16);};
    raf(function(){
      if(!deckEl.hidden) return;
      var ae=document.activeElement;
      if(ae&&ae!==document.body&&!deckEl.contains(ae)) return;
      if(!back||!back.isConnected||back.hasAttribute('inert')) return;
      try{back.focus();}catch(err){}
    });
  }
  /* openDeck(m, resume): `resume` is the notebook picker's way back. The
     deck was hidden for a trip to the notebook, not closed, so it is the
     same editing session and the undo stack survives. */
  function openDeck(m,resume){
    if(!resume) dropPick();
    /* back to an editor parked by Back to the collection, unchanged */
    if(typeof cpsResume==='function'&&cpsResume(m,resume)) return;
    deckEl.hidden=false;
    /* an arrival: a logbook puts its caret back (57h lbCaretArrive) */
    if(typeof lbCaretFor!=='undefined') lbCaretFor=null;
    /* a file kept in a binder opens in it (57d-binders.js) */
    if(typeof binderAdopt==='function') binderAdopt();
    /* a binder's presentation is the binder's: the binder goes on the open
       list and in Recent. Without noting the binder itself, every
       presentation a binder showed would become a tab of its own beside
       the binder's. */
    if(pres&&typeof notePresentationOpen==='function')
      notePresentationOpen((typeof binderOn==='function'&&binderOn())
        ||pres.name);
    if(!resume){
      autoArriving();
      histArrive();
      /* one snapshot on arrival, so "how it was when I sat down" is always
         reachable (the same rule the notebook's own snapshots follow), and
         deduped, so opening and closing without touching anything costs
         nothing */
      /* the opening snapshot waits for the stored head pointer, so a
         reload's first entry descends from where you actually were rather
         than founding a new root. A deck unchanged since its last kept
         snapshot has nothing to add (histUnchanged), and reads the head back
         all the same. Neither does a new deck nobody has edited: the
         snapshot mints its slides' ids, which is an edit (ensureSids), so
         without this every new deck would count as edited the moment it
         opened and the autosave would write it, empty, into the project
         file. */
      if(histUnchanged()||deckFresh()) histSeed();
      else snapTake('opened',undefined,histSeed());
      /* a brand kit changed since it was given */
      if(typeof kitOpened==='function') kitOpened();
    }
    /* the side panes this file had open, not the last file's (05) */
    if(pres&&typeof panesArriving==='function') panesArriving(pres.name);
    status();
    /* Every open into the editor is a light one. Making the page behind
       inert restyles every element of the open notebooks (over a thousand
       elements, where the editor itself shows a few hundred) under an
       editor that covers them all, and is the largest single cost of
       opening the first deck. So it is put a frame later, with the
       keyboard's hand-over and the address, for every way in. A mode
       change inside an open deck (a talk ending, Create to Edit) is not an
       open and is unchanged. */
    var light0=deckOpenLight,toEdit=(m||'view')==='edit';
    if(toEdit) deckOpenLight=true;
    /* a show opened here is the start of one, though the mode is 'view'
       already: it is what the editor has before its first open, and what
       another file's show leaves. Its clocks and the steps that come by
       themselves begin with the start. */
    else if((m||'view')==='view'&&mode==='view') mode='edit';
    try{
      setUIMode(m||'view');
      if(deckOpenLight&&toEdit) deckAfterFrame(routeSync);
      else routeSync();
    } finally {deckOpenLight=light0;}
    /* the welcome screen can now be showing with the deck opening over it
       (its presentations column, or Home with nothing else open), so the
       chrome has to be told a deck exists */
    if(APP.refreshChrome) APP.refreshChrome();
    /* the first file of a kind plays its basics (67) */
    if(typeof gdFirstUse==='function') gdFirstUse(m||'view');
  }
  /* What goes out. */
  /* A range of slides, for the one export that asked. Set for the length
     of that export, by slide number as the strip shows it; null is the
     whole deck. */
  var exportOnly=null;
  function exportRangeParse(raw){
    var t=String(raw||'').trim().toLowerCase();
    if(!t||t==='all') return null;
    var n=slideCount(),set=[],bad=false;
    t.split(/\s*,\s*/).forEach(function(part){
      var m=/^(\d+)\s*(?:-|\u2013|\.\.)\s*(\d+)$/.exec(part),one=/^(\d+)$/.exec(part);
      if(m){
        var lo=Math.max(1,Math.min(+m[1],+m[2])),hi=Math.min(n,Math.max(+m[1],+m[2]));
        for(var k=lo;k<=hi;k++) if(set.indexOf(k)<0) set.push(k);
      } else if(one&&+one[1]>=1&&+one[1]<=n){
        if(set.indexOf(+one[1])<0) set.push(+one[1]);
      } else bad=true;
    });
    return (bad||!set.length)?false:slidesNumbered(set);
  }
  function outputSlides(withHidden){
    var all=[];
    (pres.slides||[]).forEach(function(s,i){
      if(exportOnly&&exportOnly.indexOf(i)<0) return;
      /* exports show the main version only. This list never consults
         slideSkipped, so a rehearsal cut does not silently trim a PDF; the
         deck-state half of the test is asked here directly. */
      if(slideIsAlt(i)) return;
      /* nor a hidden slide, except where the format can keep it hidden (a
         .pptx asks for it, and writes show="0") */
      if(s.hide&&!withHidden) return;
      /* A flip book explodes on the way out. The editor keeps one slide
         with the figures stacked inside it and the exporter builds the
         pile: six frames become six real PowerPoint slides, each with the
         items tied to that frame and nothing else. The first flip book on
         the slide is the one that explodes it. Two of them multiplying
         into a grid of pages is never wanted, so the second rests on its
         own frame. */
      /* The slide's book, not merely its first flip book: a slide whose
         only book is made of words explodes too, or most of its text would
         silently be left out. And a flip book with words walking beside it
         explodes over its walk, so figure 2's three paragraphs are three
         output pages rather than one page showing the last of them. */
      var walk=bookWalk(s);
      if(walk.length>1){
        for(var f=0;f<walk.length;f++) all.push({s:s,i:i,f:f});
        return;
      }
      all.push({s:s,i:i,f:null});
    });
    return all;
  }
  function closeDeck(){
    viewKeep();
    /* the project's show goes with the editor (57v) */
    if(typeof pjShowDrop==='function') pjShowDrop();
    /* a folder's page goes with the editor (its keys with it) */
    if(typeof folderPageClose==='function') folderPageClose();
    if(typeof chartDlgLeave==='function') chartDlgLeave();
    if(typeof overShut==='function') overShut(true);
    /* A tab button lets go first. The deck's tab or its X still holds the
       keyboard after the click that closes it, and the rebuild below takes
       it off the page. A focused node removed after the deck has gone makes
       Chrome lay the whole notebook out inside remove(). Letting go now,
       while nothing has changed yet, costs nothing; the keyboard ends on
       the page and is handed back where it was (deckReturnFocus). */
    var tf=document.activeElement;
    if(tf&&tf.tagName==='BUTTON'&&tf.closest&&tf.closest('.top-pres-tab'))
      try{tf.blur();}catch(e){}
    /* a talk's address still waiting on its last click is written while
       the talk is the view, or the history entry keeps an older slide */
    routeFlush();
    /* SPA navigation does not fire pagehide. Home/hash routing can close
       this surface directly, so it is as real an end to a rehearsal as the
       visible Stop presenting button. */
    /* a show ended this way puts its tools down too, and asks about its
       ink once the deck is hidden, so the question sits on the page and
       not in the hidden deck (otherwise the ink bar would stay over the
       notebook and the question wait for the next deck) */
    var wasTalk=(mode==='view');
    if(wasTalk){
      rehStop();presTimerStop();talkToolsReset();sldOver();presenterClose();}
    /* the saves the talk held back (60-saving autoSaveNow), at idle */
    if(wasTalk) releaseSaves();
    try{
      if(document.fullscreenElement)
        document.exitFullscreen().catch(function(){});
    }catch(err){}
    closeVFull();
    if(typeof closeDeckPresentationDrawer==='function')
      closeDeckPresentationDrawer();
    rbnGalleryClose();
    deckEl.hidden=true;
    if(wasTalk) inkLeave();
    if(wasTalk&&typeof narrShowStop==='function') narrShowStop();
    if(wasTalk) advShowStop();
    document.body.classList.remove('deck-open');
    /* Back to the collection whose tab is the active one already
       (closeDeckQuiet) makes the page live again, and un-inerting it
       restyles all of it, so the keyboard is handed to it after the
       switch's first frame, at idle, as a light open makes it inert. Shown
       again meanwhile, the editor keeps the page as it is. */
    if(closeDeckQuiet&&typeof cpsAfterFrame==='function')
      cpsAfterFrame(function(){
        if(!deckEl.hidden) return;
        deckIsolate(false);deckReturnFocus();
      });
    else {deckIsolate(false);deckReturnFocus();}
    document.body.classList.remove('creating-docs');
    document.body.classList.remove('slide-editing');
    /* a parked editor keeps its mode's class: taking it off and putting it
       back would restyle most of the editor on the way back */
    if(!deckEl.classList.contains('parked')){
      deckEl.classList.remove('creating');
      deckEl.classList.remove('editing');
    }
    /* a visited project goes with the editor (57z3) */
    if(typeof visitSweep==='function') visitSweep();
    renderPresTabs();
    /* Back to the collection whose tab is the active one already has the
       tab's own activate, which includes the address and the chrome,
       follow the first frame (cpsShowCol) */
    if(closeDeckQuiet) return;
    routeSync();
    /* ...and told when it stops existing: closing the last deck with no
       notebook open has to land back on the welcome, not a blank page */
    if(APP.refreshChrome) APP.refreshChrome();
  }
  var closeDeckQuiet=false;
  /* ---- URL routing hooks used by the SemApp router (docs side) ---- */
  /* the app bar's Theme menu opens over the deck's own menus and must
     close them first (app.js) */
  window.SemApp.deckOverlayCloseAll=function(){
    if(typeof overlayCloseAll==='function') overlayCloseAll();};
  /* `learn`: in the show, the address of a presentation of the site's */
  window.SemApp.deckState=function(){
    if(deckEl.hidden) return null;
    var st={name:pres.name,slide:cur};
    if(mode==='view'&&learnIdOf(pres.name)) st.learn=learnIdOf(pres.name);
    return st;
  };
  /* Where the address points (app.js updateHash). A project with File
     control up and no file open is the project's own place, from the moment
     it is opened (folderPageSoon has the page a task later): the file the
     editor loaded under the page is no place to go Back to. `page`: the
     key of the page of the project's own on screen (a picture, a
     references or text file, a photo album), File control up over it or
     not, or of the one it is opening on (projPageNext). A visited project
     has an address of its own, `hash` (57z3). */
  window.SemApp.deckWhere=function(){
    if(deckEl.hidden) return null;
    if(visitOn()&&visitWhere()) return visitWhere();
    if(projPageKey&&projPageKey!=='empty'&&projRec(projPageBn))
      return {name:projPageBn,files:true,page:projPageKey};
    if(deckEl.classList.contains('pj-veil')&&projRec(binderOn()))
      return {name:binderOn(),files:true,page:projPageNext};
    if(typeof projPageKey!=='undefined'&&projPageKey==='empty'&&projPageBn)
      return {name:projPageBn,files:true,page:projPageNext};
    return {name:pres.name,slide:cur};
  };
  /* ...and that place reached again, by Back or Forward or the address:
     the project's File control with no file open, or its `page`, its tabs
     as they are */
  window.SemApp.deckFilesOpen=function(nm,page){
    var b=nm&&typeof projRec==='function'&&projRec(nm);
    if(!b) return false;
    if(!page||!projTabKeyOk(b,page)) page='';
    if(binderOn()===nm&&!deckEl.hidden){
      if(page) projTabShow(nm,page); else projEmptyOpen(nm);
      return true;
    }
    projPageNext=page;
    if(window.SemApp.deckOpen(nm,0)) return true;
    projPageNext='';
    return false;
  };
  /* each slide's page, for the browser suites */
  window.SemApp.deckPages=function(){
    return (pres.slides||[]).map(function(s){return pageOf(s).id;});};
  /* the slide's objects, the deck and two doors, for the browser suites */
  window.SemApp.deckAnnots=function(){
    return JSON.parse(JSON.stringify((pres.slides[cur]||{}).annots||[]));};
  window.SemApp.deckPres=function(){return pres;};
  window.SemApp.deckShowLinks=function(on){lnkAllSet(!!on);};
  window.SemApp.deckCloneMenu=function(){
    var a=cmpSelInst();
    if(a) lnkCloneMenu({id:a.cmp,si:cur,a:{inst:a.cinst}},300,200);};
  window.SemApp.deckClose=function(){closeDeck();};
  /* ---- What the welcome screen lists ----
     The presentations rail is not the only way in: it collapses, and once
     it is away the front page would have no route to a deck at all. Same
     source of truth as the rail's own rows. */
  window.SemApp.deckNames=function(){
    var out=[],seen={},saved=allSaved(),savedNames={};
    saved.forEach(function(p){savedNames[p.name]=1;});
    function push(nm,p,draft){
      if(!nm||seen[nm]) return;
      seen[nm]=1;
      out.push({name:nm,
        slides:(((p||{}).slides)||[]).length,
        poster:/^a\d/.test(String((p||{}).page||'')),
        view:isViewPres(p||{}),col:isColPres(p||{}),
        folder:(p||{}).folder||'',
        draft:!!draft});
    }
    saved.forEach(function(p){push(p.name,p,false);});
    draftNames().forEach(function(nm){
      push(nm,loadDraft(nm)||{},!savedNames[nm]);});
    return out;
  };
  /* opening one is the rail's own action, so a deck, a poster and a
     custom view each land where they belong */
  window.SemApp.deckChoose=function(nm){choosePresentation(nm);};
  /* Back brings another page: what is open over this one is shut */
  window.SemApp.deckOverShut=overShutAll;
  window.SemApp.deckSheetsShut=function(){overShut();};
  /* what is stored under a name, as this browser keeps it (the tests
     read a binder's record back) */
  window.SemApp.deckRecord=function(nm){
    var d=loadDraft(nm)||savedByName(nm);return d?JSON.stringify(d):null;};
  /* the last of the open tabs that shows without a notebook (a custom view
     is a notebook's own): where closing the last notebook goes, as pressing
     that tab would (app.js closeNotebook) */
  function deckLastTab(){
    var ns=openPresentationNames().filter(function(nm){
      return !isViewPres(presFacts(nm));});
    return ns.length?ns[ns.length-1]:'';
  }
  window.SemApp.deckLastTab=deckLastTab;
  /* a presentation needs no notebook: every tool except the cell frame
     works on an empty deck, so the front page can offer this as a way in
     rather than something you reach after opening a notebook. */
  window.SemApp.deckNew=function(o){
    if(o&&o.askFirst) newAskFirst('deck'); else newPresentation();};
  /* the front page's Posters section needs the same entry the rail has,
     and the rail collapses. Same shape as deckNew. */
  window.SemApp.deckNewPoster=function(o){
    if(o&&o.askFirst) newAskFirst('poster'); else newPoster();};
  /* the reader's Home makes the other two kinds the same way */
  window.SemApp.deckNewLogbook=function(o){
    if(o&&o.askFirst) newAskFirst('logbook'); else newLogbook();};
  window.SemApp.deckNewStarboard=function(o){
    if(o&&o.askFirst) newAskFirst('starboard'); else newStarboard();};
  /* (the chrome redraw for these hooks runs from the boot sequence) */
  window.SemApp.deckGo=function(slide){   /* move slide, keep the current mode */
    if(deckEl.hidden) return;
    go(Math.max(0,Math.min(((pres.slides||[]).length||1)-1,slide||0)));
  };
  /* `m`: 'view' for the show, else the editor */
  window.SemApp.deckOpen=function(name,slide,m){
    if(!name) return false;
    if(typeof fdpBackSoon==='function') fdpBackSoon(name);
    /* a file of the project whose File control, or another page of its own,
       is up (Back, Forward, or its address): it opens as its tab, over the
       page */
    var pn=typeof projPageKey==='undefined'?''
        :projPageKey==='empty'?projPageBn:projUp()?binderOn():'',
      pb=pn&&typeof projRec==='function'?projRec(pn):null;
    if(pb&&pb.members.some(function(m){return m.deck===name;})){
      projTabShow(pn,'d:'+name);
      if(typeof slide==='number'&&slide>0&&pres.name===name) go(slide);
      return true;
    }
    /* The automatic deck is not the one the URL names until the draft store
       has said so. Both are called "presentation" (the default name, and
       the name of the first deck anyone keeps), so the name test alone
       would open the notebook's automatic deck on #/pres/presentation/s1.
       Its opening snapshot mints slide ids (ensureSids -> markDirty) and
       would write that deck into the store under the saved one's key,
       before the store has answered, losing the saved deck. While the store
       is pending an automatic deck answers "not yet", so the route waits
       for it; once it has answered, a never-kept automatic deck still opens
       by name. */
    if(pres.name!==name||(source==='auto'&&!draftsLoaded)){
      if(!(savedByName(name)||loadDraft(name))) return false;
      /* a binder's address opens its member, on the address's slide */
      if(typeof binderOpenIf==='function'&&binderOpenIf(name,true)){
        if(typeof slide==='number'&&slide>0&&pres.name===name) go(slide);
        if(m==='view'&&pres.name===name) setUIMode('view');
        return true;
      }
      /* Back and Forward leave a deck too; its tab comes back to where it
         was, as a tab's own switch does (choosePresentation) */
      if(pres.name&&pres.name!==name) noteOpenSlide(pres.name,cur);
      lsSet(PFX+'last',name);
      loadPresentation(name);
      activePane=-1;
    }
    /* a collection's address opens its feed, not the slide stage */
    if(isColPres(pres)){openCollection(name);return true;}
    cur=0;
    if(typeof slide==='number'&&slide>0)
      cur=Math.max(0,Math.min(((pres.slides||[]).length||1)-1,slide));
    openDeck(m||'edit');
    return true;
  };
  var prNew=document.getElementById('pr-new');
  if(prNew) prNew.addEventListener('click',newPresentation);
  var prNewPost=document.getElementById('pr-newpost');
  if(prNewPost) prNewPost.addEventListener('click',newPoster);
  /* the hidden real buttons every New menu presses */
  var prNewLog=document.getElementById('pr-newlog');
  if(prNewLog) prNewLog.addEventListener('click',newLogbook);
  var prNewStar=document.getElementById('pr-newstar');
  if(prNewStar) prNewStar.addEventListener('click',newStarboard);
  var prNewNotes=document.getElementById('pr-newnotes');
  if(prNewNotes) prNewNotes.addEventListener('click',newNotes);
  var prNewView=document.getElementById('pr-newview');
  if(prNewView) prNewView.addEventListener('click',newCustomView);
  var sbDone=document.getElementById('sb-done');
  if(sbDone) sbDone.addEventListener('click',function(){
    window.SemApp.viewAside();});
  /* guarded like its neighbours: a lookup that throws at script evaluation
     takes the rest of the IIFE with it, and tests/test_js_contract.py
     refuses an unguarded one */
  var presCur=$('#pres-current');
  if(presCur) presCur.addEventListener('click',function(){
    var inp=$('#pres-name');
    this.hidden=true;
    inp.hidden=false;inp.value=pres.name;
    inp.focus();inp.select();
  });
  /* A show ends in the editor. Every exit returns to the editor, whichever
     way the show began (following a live presenter, 66-live.js, included);
     none goes back to the builder. */
  /* one sync for the Play menu's version rows and the Present tab's strip;
     published because renameCut in another part and renderFilm need it.
     Declared before the menu's sub-IIFE below, which assigns it at script
     evaluation: a `var` stub after it would overwrite the assignment. */
  var cutsSync=function(){};
  /* the menu's Enlarge on click and Code trail rows, which the Present
     tab's buttons mirror, read again from the deck: an undo or another
     presentation changes them. Assigned by the menu's sub-IIFE, as above */
  var presentRowsSync=function(){};
  /* ---- The Present menu ----
     Play from here, play from the start, or open the presenter view first
     and then play. Presenter view deliberately does not start playback:
     you want to drag the window to the other screen before anything goes
     full screen. */
  (function(){
    var wrap=$('#dc-playmore'),menu=$('#play-menu');
    if(!wrap||!menu) return;
    wrap.addEventListener('click',function(e){
      e.stopPropagation();
      /* the one owner: an outside click handled here would forget
         aria-expanded and leave stale state */
      if(menu.hidden){overlayShow(wrap,menu);floatMenu(wrap,menu);}
      else overlayHide(menu);
    });
    function mi(id,fn){
      var b=$(id);
      if(b) b.addEventListener('click',function(e){
        e.stopPropagation();overlayHide(menu);fn();});
    }
    /* Which version. Built rather than written into the markup because the
       list is the deck's, and a deck with no cuts must show nothing here.
       Running late is in the presenter bar, since an edit-only menu could
       not work mid-talk. */
    function syncCuts(){
      $$('.pl-cut',menu).forEach(function(n){n.remove();});
      if(isStarboard()) return;      /* one page: no slides to choose from */
      var list=cutList();
      var selected=activeCut();
      /* under the ways to play, not over them */
      var anchor=$('#pl-opts');
      if(!anchor||!anchor.parentNode) return;
      function add(el){
        el.classList.add('pl-cut');
        menu.insertBefore(el,anchor);
      }
      var hd=document.createElement('div');
      hd.className='dc-mhead';hd.textContent='Custom shows';
      add(hd);
      function opt(id,label,why){
        var b=document.createElement('button');
        b.className='dc-mi';
        b.innerHTML=bic(id?'versions':'present')+' <span>'+esc(label)
          +'</span>';
        if(why) b.title=why;
        b.setAttribute('aria-pressed',(selected===id).toString());
        b.addEventListener('click',function(e){
          e.stopPropagation();overlayHide(menu);setCut(id);syncCuts();});
        add(b);
      }
      opt('','Every slide','Show the whole presentation');
      list.forEach(function(c){
        var box=document.createElement('div');
        box.className='pl-cutrow';box.dataset.cut=c.id;
        var choose=document.createElement('button');
        choose.className='dc-mi pl-cutpick';
        /* its length beside its name */
        choose.innerHTML=bic('versions')+' <span>'+esc(c.name)
          +'</span> <span class="pl-cutlen">'+esc(cutLength(c.id))+'</span>';
        choose.title='Present only these slides';
        choose.setAttribute('aria-pressed',(selected===c.id).toString());
        choose.addEventListener('click',function(e){
          e.stopPropagation();overlayHide(menu);setCut(c.id);syncCuts();});
        box.appendChild(choose);
        [[bic('pen'),'Rename',function(){return renameCut(c.id);}],
         [bic('exit'),'Delete',function(){return delCut(c.id);}]]
          .forEach(function(p){
            var b=document.createElement('button');
            b.className='dbtn pl-cutact';
            b.innerHTML=p[0]+' ';
            b.appendChild(document.createTextNode(p[1]));
            b.title=p[1]+' the custom show “'+c.name+'”';
            b.addEventListener('click',function(e){
              e.stopPropagation();if(p[2]()) syncCuts();});
            box.appendChild(b);
          });
        add(box);
      });
      var nb=document.createElement('button');
      nb.className='dc-mi';
      nb.innerHTML=bic('plus')+' <span>New custom show</span>';
      nb.title='Make a shorter talk from this presentation';
      nb.addEventListener('click',function(e){
        e.stopPropagation();overlayHide(menu);
        askText({title:'New custom show',label:'Name',
          value:cutFreeName(),ok:'Create',note:'The show starts with every '
            +'slide. Right-click a slide to leave it out'},function(nm){
        if(nm==null) return;
        nm=nm.trim();if(!nm) return;
        var id=newCut(nm);if(!id) return;
        setCut(id);syncCuts();
        });
      });
      add(nb);
    }
    wrap.addEventListener('click',syncCuts);
    /* a custom show's own verbs, at the pointer, on its tile */
    function cutMenu(c,ev){
      var m=document.createElement('div');m.className='sh-menu sht-menu';
      menuHead(m,'\u201c'+c.name+'\u201d');
      shtMenuRow(m,'Rename',function(){renameCut(c.id);},'','pen');
      shtMenuRow(m,'Delete',function(){delCut(c.id);},'','trash');
      overlayMount(null,m);
      m.style.position='fixed';m.style.zIndex='240';
      m.style.left=Math.max(8,Math.min(ev.clientX,
        innerWidth-m.offsetWidth-8))+'px';
      m.style.top=Math.max(8,Math.min(ev.clientY+4,
        innerHeight-m.offsetHeight-8))+'px';
    }
    /* The strip on the Present tab, from the same list. One published sync
       redraws both, so a rename from the menu, a New version... from the
       tab, or a cut chosen anywhere lands on both. */
    function versionStripSync(){
      var strip=$('#pr-version-strip'); if(!strip) return;
      var list=cutList(),selected=activeCut();
      /* rebuilt only when the answer changed: renderFilm calls this on
         every slide change and the tiles are a chooser's, not a film's */
      var sig=JSON.stringify(list)+'|'+selected
        +'|'+list.map(function(c){return cutLength(c.id);}).join(',');
      if(strip.getAttribute('data-sig')===sig) return;
      strip.setAttribute('data-sig',sig);
      strip.innerHTML='';
      function tile(id,label,tip){
        var b=document.createElement('button');
        b.type='button';b.className='fx-tile';
        b.innerHTML=bic(id?'versions':'present')+'<span>'+esc(label)+'</span>';
        b.title=tip;
        b.setAttribute('aria-pressed',(selected===id).toString());
        b.addEventListener('click',function(e){
          e.stopPropagation();setCut(id);cutsSync();});
        strip.appendChild(b);
        return b;
      }
      tile('','Every slide','The whole presentation');
      list.forEach(function(c){
        /* and how long it is */
        tile(c.id,c.name,c.name+': '+cutLength(c.id))
          .addEventListener('contextmenu',function(e){
            e.preventDefault();e.stopPropagation();cutMenu(c,e);});
      });
      /* the folded group's button says the show now chosen */
      var vg=$('#edit-tools .rbn-grp.rbn-version');
      if(vg) rbnFoldReadouts([vg]);
    }
    cutsSync=function(){syncCuts();versionStripSync();};
    var nvb=$('#pr-newversion');
    if(nvb) nvb.addEventListener('click',function(e){
      e.stopPropagation();
      askText({title:'New custom show',label:'Name',
        value:cutFreeName(),ok:'Create',note:'The show starts with every '
          +'slide. Right-click a slide to leave it out'},function(nm){
        if(nm==null) return;
        nm=nm.trim();if(!nm) return;
        var id=newCut(nm);if(!id) return;
        setCut(id);cutsSync();
      });
    });
    versionStripSync();
    mi('#pl-here',function(){$('#dc-play').click();});
    /* the show draws the slide it starts on: the editor, on its way out,
       is not drawn again for it unless the show does not start */
    mi('#pl-start',function(){cur=0;$('#dc-play').click();
      if(mode!=='view') refresh();});
    mi('#pl-presenter',openPresenter);
    mi('#pl-window',showInWindow);
    mi('#pl-notes',function(){
      if(window.SemDeckNotes) window.SemDeckNotes();});
    /* the talk's settings, set before it starts: the show's own Talk pane
       opened over the editor with its settings only (deck.css .tk-early;
       its in-talk tools, .tk-live, wait for the show) */
    mi('#pl-talk',function(){
      var tp=$('#talkpane');
      if(!tp||!window.SemDeckTalk) return;
      tp.classList.add('tk-early');
      /* just inside the stage's corner, below the ribbon however tall */
      var sr=stage.getBoundingClientRect();
      tp.style.top=Math.round(sr.top+10)+'px';
      tp.style.maxHeight=Math.round(window.innerHeight-sr.top-24)+'px';
      window.SemDeckTalk.open(true);
      function shut(){
        document.removeEventListener('mousedown',away,true);
        document.removeEventListener('keydown',esc,true);
        if(!tp.classList.contains('tk-early')) return;
        window.SemDeckTalk.open(false);
        tp.classList.remove('tk-early');tp.style.top='';tp.style.maxHeight='';
      }
      function away(e){
        if(tp.hidden){shut();return;}
        if(!tp.contains(e.target)&&!(e.target.closest
           &&e.target.closest('#pr-talk,#pl-talk'))) shut();
      }
      function esc(e){
        if(tp.hidden){shut();return;}
        if(e.key==='Escape'){e.preventDefault();e.stopPropagation();shut();}
      }
      setTimeout(function(){
        document.addEventListener('mousedown',away,true);
        document.addEventListener('keydown',esc,true);
      },0);
    });
    function syncTap(){
      var b=$('#pl-tap'); if(!b) return;
      b.setAttribute('aria-pressed',String(!!(pres&&pres.tapzoom)));
      b.title=pres&&pres.tapzoom?'A click makes a figure bigger'
        :'A click goes to the next slide';
    }
    mi('#pl-tap',function(){
      if(pres.tapzoom) delete pres.tapzoom; else pres.tapzoom=1;
      markDirty();syncTap();
      toast(pres.tapzoom?'Enlarge on click: on':'Enlarge on click: off');
    });
    /* The code trail button. One flag suppresses the trail, the "Show
       code" pill, the up/down arrows and the scroll region together,
       because updateVNav shows the pill purely from whether a .vtrace node
       exists and renderSlide is the only thing that builds one, so the gate
       goes there and nothing else has to know. Stored as hideTrace (a
       suppression) rather than showTrace, so every saved deck keeps the
       trail it has with no migration. */
    function syncTrace(){
      var b=$('#pl-trace'); if(!b) return;
      b.setAttribute('aria-pressed',String(!(pres&&pres.hideTrace)));
      b.title=pres&&pres.hideTrace?'Show the code under each slide'
        :'Hide the code under each slide';
    }
    mi('#pl-trace',function(){
      if(pres.hideTrace) delete pres.hideTrace; else pres.hideTrace=1;
      markDirty();syncTrace();
      /* the menu lives in the builder chrome, so this is normally set
         between talks -- but re-render if it somehow fires mid-talk */
      if(mode==='view') renderSlide();
      toast(pres.hideTrace?'Code trail: off':'Code trail: on');
    });
    var plBtn=$('#dc-playmore');
    if(plBtn) plBtn.addEventListener('click',function(){
      syncTap();syncTrace();});
    syncTap();syncTrace();
    presentRowsSync=function(){syncTap();syncTrace();};
  })();
  /* the four guarded like undo and redo beside them */
  var playBtn=$('#dc-play');
  if(playBtn) playBtn.addEventListener('click',function(){
    setUIMode('view');});
  /* A press leaves the keyboard where it was. In a box being typed in, a
     logbook and a note being written, the caret stays in the words, whose
     own undo answers as it does the keys; anywhere else the button lets go
     of the focus, or the next space typed would press it again. */
  function histBtnWire(b,back){
    if(!b) return;
    b.addEventListener('mousedown',function(e){
      var r=typeof jnEdNow==='function'&&jnEdNow();
      if(edTyped()||(r&&r.contains(document.activeElement))) e.preventDefault();});
    b.addEventListener('click',function(e){
      var ed=histOnFiles()?null:edTyped();
      if(ed) edHistory(ed,back);
      else if(!histOnFiles()&&typeof jnUndoHere==='function'&&jnUndoHere(back)){}
      else if(back) undo(); else redo();
      if(e.detail) b.blur();
    });
  }
  histBtnWire($('#dc-undo'),true);
  histBtnWire($('#dc-redo'),false);
  var exitBtn=$('#deck-exit');
  if(exitBtn) exitBtn.addEventListener('click',function(){
    setUIMode('edit');});
  var prevBtn=$('#deck-prev'),nextBtn=$('#deck-next');
  if(prevBtn) prevBtn.addEventListener('click',function(){backStep();});
  if(nextBtn) nextBtn.addEventListener('click',function(){advance();});
  /* click the letterbox around the slide to clear the selection (clicks on
     the canvas itself are already handled by the annot-layer). Scoped to the
     stage element only, so it never fights a fresh text/arrow placement. */
  if(stage) stage.addEventListener('mousedown',function(ev){
    if(mode!=='edit'||tool!=='select'||ev.target!==stage) return;
    /* what is being typed in a pane is set first: the pane goes when
       nothing is selected */
    var fa=document.activeElement;
    if(fa&&fa!==document.body&&fa.blur) fa.blur();
    var l=stage.querySelector('.annot-layer');
    if(l) selectAnnot(l,null);
  });
  /* While presenting the room beside the slide is the show's too, and a
     click there goes on as one on the slide does (15). Under a slide with
     its code the stage is a page to scroll, and a board has no beside. */
  if(stage) stage.addEventListener('click',function(ev){
    if(mode==='view'&&ev.target===stage&&!overlayNow&&!inkTool
       &&!isStarboard()&&!stage.querySelector('.vtrace')
       &&!advNoClick()) advance();
  });
  /* a press anywhere on the slide is not a slide chosen */
  if(stage) stage.addEventListener('mousedown',function(){
    slidePicked=false;},true);
  /* One mode toggle: swaps between the slide editor and the notebook view */
  var editBtn=$('#dc-edit');
  if(editBtn) editBtn.addEventListener('click',function(){
    /* "Swap to notebooks" goes to the notebooks, not to the presentation
       builder (slide layouts, slide strip and the rest), which is not where
       the label says */
    if(mode==='edit') closeDeck();
    else if(pres.slides[cur]) setUIMode('edit');
  });
  var cxBtn=$('#et-cancel');
  if(cxBtn) cxBtn.addEventListener('click',function(){setTool('select');});
  $$('#edit-tools .et').forEach(function(b){
    /* pressing an armed tool again is the second way out, and the one
       people try first */
    b.addEventListener('click',function(){
      setTool(tool===b.dataset.tool?'select':b.dataset.tool);});
  });
  /* ---- "+ Shapes" dropdown: choose a shape, then draw it ---- */
  function shapeIcon(shp,rings){         /* `rings`: a freeform's own */
    var svg=document.createElementNS(SVGNS,'svg');
    svg.setAttribute('class','sh-ico');svg.setAttribute('viewBox','0 0 100 100');
    var li=(typeof lineIcon==='function')?lineIcon(shp):null;
    if(li){
      /* an icon is drawn as the lines it is */
      svg.setAttribute('viewBox','0 0 24 24');
      var ip=document.createElementNS(SVGNS,'path');
      ip.setAttribute('d',lineIconD(li[3]));
      ip.setAttribute('fill','none');ip.setAttribute('stroke','#c9d6e2');
      ip.setAttribute('stroke-width','1.8');
      ip.setAttribute('stroke-linecap','round');
      ip.setAttribute('stroke-linejoin','round');
      svg.appendChild(ip);
      return svg;
    }
    if(SHAPE_GLYPH[shp]){
      var tx=document.createElementNS(SVGNS,'text');
      tx.setAttribute('x','50');tx.setAttribute('y','56');
      tx.setAttribute('text-anchor','middle');
      tx.setAttribute('dominant-baseline','central');
      tx.setAttribute('font-size','98');tx.setAttribute('font-weight','800');
      tx.setAttribute('fill','#c9d6e2');tx.textContent=SHAPE_GLYPH[shp];
      svg.appendChild(tx);
    } else if(shpHas(shp)){
      /* drawn as itself, in a box the shape of the tile's */
      var gg=shpGeo(shp,null,96,72);
      svg.setAttribute('viewBox','-8 -16 112 104');
      gg.paths.forEach(function(q){
        var pp=document.createElementNS(SVGNS,'path');
        var solid=!/N/.test(q.f)&&!SHP_LINES[shp];
        pp.setAttribute('d',q.d);
        pp.setAttribute('fill',solid?'#c9d6e2':'none');
        if(solid&&/[dD]/.test(q.f)) pp.setAttribute('fill-opacity','.62');
        if(solid&&/[lL]/.test(q.f)) pp.setAttribute('fill-opacity','.8');
        /* the lines that are not its edge read as lines on the tile */
        if(!solid&&!/S/.test(q.f)){
          var ln=SHP_LINES[shp]||/[cC]allout[123]$/.test(shp);
          pp.setAttribute('stroke',ln?'#c9d6e2':'#5f7387');
          pp.setAttribute('stroke-width',SHP_LINES[shp]?'7':ln?'5':'3.5');
          pp.setAttribute('stroke-linecap','round');
          pp.setAttribute('stroke-linejoin','round');
        }
        svg.appendChild(pp);
      });
      /* a callout's line and a thin pointer run outside the box */
      if(/[cC]allout[123]$/.test(shp)) svg.setAttribute('viewBox','-46 -8 150 104');
      else if(/^(wedge|cloudCallout)/.test(shp))
        svg.setAttribute('viewBox','-8 -8 112 104');
    } else {
      var p=document.createElementNS(SVGNS,'path');
      p.setAttribute('d',SHAPE_PATHS[shp]||shbRingsD(rings));
      p.setAttribute('fill-rule','evenodd');
      if(SHAPE_OPEN[shp]){
        /* drawn as the stroke it is */
        p.setAttribute('fill','none');p.setAttribute('stroke','#c9d6e2');
        p.setAttribute('stroke-width','9');
        p.setAttribute('stroke-linecap','round');
        p.setAttribute('stroke-linejoin','round');
      } else p.setAttribute('fill','#c9d6e2');
      svg.appendChild(p);
    }
    return svg;
  }
  /* ---- The shape strip ----
     Fifteen shapes as tiles in the row, each drawn by the same shapeIcon
     the Object tab's Shape menu uses, so the two cannot look like
     different features. Click one and the shape tool arms for it; the tile
     stays lit while it is armed; click it again to put the tool down. It
     replaces the Shape button. */
  var shapeStripSync=function(){};
  /* ---- The strip frame's expander ----
     Every tile strip sits in a frame with a chevron at its end. The
     chevron opens a window under the strip holding every tile at once,
     wrapped. The strip element itself is moved into the window, so each
     tile keeps the wiring its builder gave it, and it is moved back into
     the frame when the window closes (the overlay owner hides it; an
     attribute observer sees that and puts the strip home). Picking a tile
     closes the window, as a gallery does. */
  /* The Present tab: every button presses the Present menu's row of the
     same name, and the two toggles read their state off the row's words,
     so nothing is decided twice. Layers on Home: a tile that presses View's
     Layers button and mirrors its pressed state. */
  /* Two Home buttons the ribbon was missing. Notes was reachable only from
     the Present tab, which is the wrong tab for something you write while
     building; and a slide could only be made optional from a right-click
     menu on the strip. */
  function homeDoorsBoot(){
    /* the same shape as Layers beside it: press View's own Notes toggle and
       mirror its state, so the tile lights while the pane is open and a
       second press closes it */
    var n=$('#hm-notes'),nb=$('#notes-btn');
    if(n&&nb){
      n.addEventListener('click',function(e){
        e.stopPropagation();nb.click();});
      var mirrorN=function(){
        n.setAttribute('aria-pressed',nb.getAttribute('aria-pressed')||'false');};
      new MutationObserver(mirrorN)
        .observe(nb,{attributes:true,attributeFilter:['aria-pressed']});
      mirrorN();
    } else if(n) n.addEventListener('click',function(e){
      e.stopPropagation();
      var row=$('#pl-notes'); if(row) row.click();
    });
    var o=$('#hm-optional');
    if(o) o.addEventListener('click',function(e){
      e.stopPropagation();toggleOptional(cur);syncHomeDoors();
    });
    var hd=$('#pr-hide');
    if(hd) hd.addEventListener('click',function(e){
      e.stopPropagation();toggleSlideHidden(cur);syncHomeDoors();
    });
    syncHomeDoors();
  }
  function syncHomeDoors(){
    /* the star shows only when the current slide is grouped, so a
       versionless deck's ribbon is unchanged; pressed and inert on the
       master, live on another version */
    var st=$('#hm-main');
    if(st){
      var r=altRun(cur),isA=!!(r&&cur>r.at);
      st.hidden=!r;
      st.disabled=!!(r&&!isA);
      st.setAttribute('aria-pressed',(r&&!isA)?'true':'false');
      /* the button makes a version the master, and on the master it
         says what it is */
      var stLab=bic('star')+' '+(isA?'Promote':'Main version');
      /* written only when it changes: rewritten on every slide change,
         it dirtied the ribbon just before the fit check below measures
         it, forcing a re-layout on every PageDown */
      if(st._lab!==stLab){st.innerHTML=stLab;st._lab=stLab;}
      st.title=!r?'':isA?'Show this version when presenting'
        :'Presenting shows this version';
      /* Showing Main takes "This slide" from four cells to five, an odd
         count that leaves a hole and a whole extra column the width ladder
         has not judged. Re-fit rather than let either go stale (the same
         self-healing rule the comment above sizeRibbonGroups states). */
      if(typeof fitEditRibbon==='function') fitEditRibbon();
    }
    /* Present's Hide slide wears this slide's state */
    var hb=$('#pr-hide'),hs=(pres&&pres.slides)?pres.slides[cur]:null;
    if(hb){
      var hOn=!!(hs&&hs.hide);
      hb.setAttribute('aria-pressed',hOn?'true':'false');
      hb.title=hOn?'Show this slide when presenting'
        :'Leave this slide out when presenting';
    }
    var o=$('#hm-optional'); if(!o) return;
    var s=(pres&&pres.slides)?pres.slides[cur]:null;
    var on=!!(s&&s.opt);
    o.setAttribute('aria-pressed',on?'true':'false');
    o.title='Let Running late skip this slide';
  }
  function presentTabBoot(){
    [['pr-here','pl-here'],['pr-start','pl-start'],
     ['pr-presenter','pl-presenter'],['pr-scroll','pl-scroll'],
     ['pr-window','pl-window'],
     ['pr-talk','pl-talk'],
     ['pr-notes','pl-notes'],['pr-timing','pl-notes'],
     ['pr-tap','pl-tap'],['pr-trace','pl-trace']]
      .forEach(function(p){
        var b=$('#'+p[0]),row=$('#'+p[1]);
        if(!b||!row) return;
        b.addEventListener('click',function(e){
          e.stopPropagation();
          var pm=$('#play-menu'); if(pm&&!pm.hidden) overlayHide(pm);
          /* lit with this slide's notes up: pressed again, it shuts them */
          var np=$('#notespane'),
            on=$('#np-tabs .np-tab[aria-selected="true"]');
          if(p[0]==='pr-notes'&&np&&!np.hidden&&on&&on.dataset.np==='slide'){
            paneHide('notespane');return;}
          row.click();
          /* Notes and Timing share the pane and differ by the tab they
             land on */
          if(p[0]==='pr-notes'||p[0]==='pr-timing'){
            var want=(p[0]==='pr-timing')?'time':'slide';
            setTimeout(function(){
              var t=$('.np-tab[data-np="'+want+'"]');
              if(t) t.click();
            },0);
          }
          setTimeout(presentTabSync,0);
        });
      });
    var tap=$('#pl-tap'),tr=$('#pl-trace');
    [tap,tr].forEach(function(row){
      if(row) new MutationObserver(presentTabSync)
        .observe(row,{attributes:true,attributeFilter:['aria-pressed']});
    });
    presentTabSync();
    var hl=$('#hm-layers'),ob=$('#objects-btn');
    if(hl&&ob){
      hl.addEventListener('click',function(e){
        e.stopPropagation();ob.click();});
      var mirror=function(){
        hl.setAttribute('aria-pressed',ob.getAttribute('aria-pressed')||'false');};
      new MutationObserver(mirror)
        .observe(ob,{attributes:true,attributeFilter:['aria-pressed']});
      mirror();
    }
    /* Build order's Layers button is the same button and mirrors the same
       state */
    var al=$('#anim-layers');
    if(al&&ob){
      var mirrorA=function(){
        al.setAttribute('aria-pressed',ob.getAttribute('aria-pressed')||'false');};
      new MutationObserver(mirrorA)
        .observe(ob,{attributes:true,attributeFilter:['aria-pressed']});
      mirrorA();
    }
  }
  function presentTabSync(){
    [['pr-tap','pl-tap'],['pr-trace','pl-trace']].forEach(function(p){
      var b=$('#'+p[0]),row=$('#'+p[1]);
      if(b&&row) b.setAttribute('aria-pressed',
        row.getAttribute('aria-pressed')||'false');
    });
  }
  function stripMoreBoot(){
    $$('.strip-frame').forEach(function(frame){
      var strip=frame.querySelector('.fx-strip'),
          more=frame.querySelector('.strip-more'),
          nav=frame.querySelector('.strip-nav'),
          prev=frame.querySelector('.strip-prev'),
          next=frame.querySelector('.strip-next');
      if(!strip||!more) return;
      /* The gallery works as PowerPoint's does: no scrollbar, only a
         compact back/next/more column. Most galleries wrap below the first
         row; text types use the same horizontal full-height tiles as
         Animation, so their arrows step a tile sideways instead. */
      var ROW=60;
      /* Compact's tiles are 50px, so its rows are 54 apart */
      var ROW_DENSE=54;
      function rowStep(){
        return deckEl.classList.contains('rbn-dense')?ROW_DENSE:ROW;}
      var horizontal=strip.classList.contains('tx-strip');
      function tiles(){return $$('.fx-tile,.dbtn.lay',strip);}
      /* the text tiles are each as wide as their name, so a sideways step
         is "to the next tile that is cut", not one fixed width. Next
         scrolls the first tile past the right edge to the left edge; back
         scrolls the last tile past the left edge to the right edge. Nothing
         lands half-shown by the arrows' own doing. */
      function stepNext(){
        var sr=strip.getBoundingClientRect(),right=sr.right-4;
        var ts=tiles();
        for(var i=0;i<ts.length;i++){
          var r=ts[i].getBoundingClientRect();
          if(r.right>right+1){
            strip.scrollLeft+=Math.round(r.left-sr.left-4);return;}
        }
      }
      function stepPrev(){
        var sr=strip.getBoundingClientRect(),left=sr.left+4;
        var ts=tiles();
        for(var i=ts.length-1;i>=0;i--){
          var r=ts[i].getBoundingClientRect();
          if(r.left<left-1){
            strip.scrollLeft-=Math.round(sr.right-4-r.right);return;}
        }
      }
      /* The lit tile is in view. Whenever a tile becomes pressed, and
         whenever the strip is first shown, its row is scrolled to it, the
         way PowerPoint's galleries open on the selected item. Otherwise a
         gallery that scrolls (the layouts, four rows deep; the effects)
         would light a tile nobody could see. */
      function reveal(){
        if(!strip.clientHeight) return;
        var on=strip.querySelector('[aria-pressed="true"]');
        if(!on||strip.parentNode!==frame) return;
        var sr=strip.getBoundingClientRect(),r=on.getBoundingClientRect();
        if(horizontal){
          if(r.left<sr.left+4) strip.scrollLeft-=Math.round(sr.left+4-r.left);
          else if(r.right>sr.right-4)
            strip.scrollLeft+=Math.round(r.right-(sr.right-4));
        } else {
          var top=r.top-sr.top+strip.scrollTop-2;
          var st=rowStep();
          strip.scrollTop=Math.round(top/st)*st;
        }
        setTimeout(ends,0);
      }
      function ends(){
        if(!prev||!next) return;
        var top=horizontal?strip.scrollLeft:strip.scrollTop;
        var max=horizontal
          ?strip.scrollWidth-strip.clientWidth
          :strip.scrollHeight-strip.clientHeight;
        /* dimmed, never disabled: a strip measured while its tab was
           hidden reads zero, and a disabled arrow would swallow the very
           click that would have measured it again */
        prev.setAttribute('aria-disabled',top<=1?'true':'false');
        next.setAttribute('aria-disabled',top>=max-1?'true':'false');
      }
      if(prev) prev.addEventListener('click',function(e){
        e.stopPropagation();
        if(horizontal) stepPrev();
        else{var st=rowStep();
          strip.scrollTop=Math.max(0,Math.round(strip.scrollTop/st)*st-st);}
        setTimeout(ends,0);});
      if(next) next.addEventListener('click',function(e){
        e.stopPropagation();
        if(horizontal) stepNext();
        else{var st=rowStep();
          strip.scrollTop=Math.round(strip.scrollTop/st)*st+st;}
        setTimeout(ends,0);});
      strip.addEventListener('scroll',ends);
      new MutationObserver(function(){setTimeout(ends,0);})
        .observe(strip,{childList:true});
      /* a tile newly lit from anywhere -- a pick, a selection change,
         a reload -- brings its row into view. Newly: the marks are
         re-set on every refresh, and re-setting the same tile must not
         drag a strip you have scrolled elsewhere back to it. */
      var lastOn=null;
      new MutationObserver(function(ms){
        for(var i=0;i<ms.length;i++){
          var t=ms[i].target;
          if(t.getAttribute&&t.getAttribute('aria-pressed')==='true'){
            if(t!==lastOn){lastOn=t;setTimeout(reveal,0);}
            return;}
        }
      }).observe(strip,{subtree:true,attributes:true,
        attributeFilter:['aria-pressed']});
      /* the strip is measured when its tab shows, not at boot when the
         ribbon is hidden and every height reads zero -- and the first
         time it has a height is when the lit tile can be revealed */
      var shownH=0;
      if(typeof ResizeObserver==='function')
        new ResizeObserver(function(){
          if(!shownH&&strip.clientHeight) reveal();
          shownH=strip.clientHeight;
          ends();
        }).observe(strip);
      setTimeout(ends,0);
      var panel=null;
      function home(){
        if(strip.parentNode===frame) return;
        /* back on the ribbon, every tile shows again */
        if(findIn){findIn.value='';findApply();}
        frame.insertBefore(strip,nav||more);
        frame.style.width='';
        more.setAttribute('aria-expanded','false');
        /* the ladder was re-judged while the strip was away and every rung
           came off; with the strip back the row would overflow the window
           until something resized it. Fit again, now. */
        if(typeof fitEditRibbon==='function') fitEditRibbon();
        setTimeout(ends,0);
      }
      /* a gallery that says it can be searched gets a field at the head of
         its Show all window; a tile is found by its words (data-find) or
         its name */
      var findIn=null,findNone=null;
      function findApply(){
        var q=String(findIn?findIn.value:'').trim().toLowerCase();
        var n=0;
        tiles().forEach(function(t){
          var hay=((t.dataset.find||'')+' '+t.textContent).toLowerCase();
          var hit=!q||q.split(/\s+/).every(function(w){
            return hay.indexOf(w)>=0;});
          t.hidden=!hit;if(hit) n++;
        });
        /* a group's heading stands while one of its own does */
        $$('.shp-head',strip).forEach(function(h){
          var any=false,k=h.nextElementSibling;
          while(k&&!k.classList.contains('shp-head')){
            if(!k.hidden) any=true;
            k=k.nextElementSibling;
          }
          h.hidden=!any;
        });
        if(findNone){
          findNone.hidden=n>0;
          findNone.textContent='No shape called \u201c'+q+'\u201d';
        }
      }
      function build(){
        panel=document.createElement('div');
        panel.className='sh-menu strip-all';
        panel.id=strip.id+'-all';
        panel.hidden=true;
        var h=document.createElement('div');
        h.className='strip-all-h';
        h.textContent=strip.getAttribute('aria-label')||'All';
        panel.appendChild(h);
        if(strip.hasAttribute('data-find')){
          findIn=document.createElement('input');
          findIn.type='search';findIn.className='strip-find';
          findIn.placeholder='Find a shape';
          findIn.setAttribute('aria-label','Find a shape by name');
          findIn.addEventListener('input',findApply);
          /* Enter arms the first shape found; the window's owner keeps its
             keys, so this listens on the field itself */
          findIn.addEventListener('keydown',function(e){
            if(e.key!=='Enter') return;
            var first=tiles().filter(function(t){return !t.hidden;})[0];
            if(first){e.preventDefault();first.click();}
          });
          h.appendChild(findIn);
          findNone=document.createElement('div');
          findNone.className='strip-find-none';findNone.hidden=true;
          panel.appendChild(findNone);
        }
        /* inside the editor's own layer: the editor sits above the
           page, so a window appended to body opens underneath it */
        ((typeof deckEl!=='undefined'&&deckEl)||document.body)
          .appendChild(panel);
        /* a tile picked in the window closes it, after its own
           handler has run */
        /* capture: a text tile's own handler stops propagation, so a
           bubbling listener would never hear the pick and the window would
           stay open over the armed tool */
        panel.addEventListener('click',function(e){
          var t=e.target&&e.target.closest?
            e.target.closest('.fx-tile,.dbtn.lay'):null;
          if(t&&panel.contains(t))
            setTimeout(function(){overlayHide(panel);},0);
        },true);
        new MutationObserver(function(){
          if(panel.hidden) home();
        }).observe(panel,{attributes:true,attributeFilter:['hidden']});
      }
      more.addEventListener('click',function(e){
        e.stopPropagation();
        /* the effects have a window of their own, that plays them */
        if(strip.id==='anim-strip'){fxpOpen(more,false,seqOn());return;}
        if(!panel) build();
        if(!panel.hidden){overlayHide(panel);return;}
        /* the frame keeps the strip's width while the strip is in the
           window, so the bar does not reflow under the pop-up */
        var fw=frame.getBoundingClientRect().width;
        if(fw) frame.style.width=Math.round(fw)+'px';
        panel.appendChild(strip);
        overlayShow(more,panel);
        var fr=frame.getBoundingClientRect(),
            pw=panel.offsetWidth,vw=window.innerWidth;
        panel.style.left=Math.max(8,Math.min(fr.left,vw-pw-8))+'px';
        panel.style.top=(fr.bottom+4)+'px';
        if(findIn) setTimeout(function(){findIn.focus();},0);
      });
    });
  }
  /* Find a shape, and yours first. The words a shape is found by (its own
     name and the ones people reach for: "circle" is the ellipse, "callout"
     the speech bubble) and the shapes you drew last, which lead the gallery
     as PowerPoint's Recently Used Shapes row does. Kept in this browser;
     four of them. */
  /* the words are the shape's own (13-shapes.js), and an older shape is
     the one it is now */
  function recentShapes(){
    try{
      var a=JSON.parse(localStorage.getItem('jv-recent-shapes')||'[]');
      return Array.isArray(a)?a.map(shpNow).filter(function(s,i,all){
        return (shpHas(s)||SHAPE_PATHS[s]||SHAPE_GLYPH[s])
          &&all.indexOf(s)===i;}).slice(0,4)
        :[];
    }catch(e){return [];}
  }
  /* called as a shape is drawn (startDraw), not as its tile is picked:
     a tile that jumped to the front under the pointer the moment you
     chose it would be a gallery rearranging itself mid-gesture */
  var shapeOrderSync=function(){};
  function shapeUsed(id){
    if(!id) return;
    var arr=recentShapes().filter(function(x){return x!==id;});
    arr.unshift(id);
    try{localStorage.setItem('jv-recent-shapes',
      JSON.stringify(arr.slice(0,4)));}catch(e){}
    shapeOrderSync();
  }
  /* The icons gallery. One tile per icon, drawn as itself; a click arms
     the shape tool for it, as a shape tile does, and Show all searches
     them by name and by the words they are known by. */
  var iconStripSync=function(){};
  function iconStripBoot(){
    var strip=$('#icon-strip'); if(!strip) return;
    strip.setAttribute('data-find','icons');
    LINE_ICONS.forEach(function(ic){
      var b=document.createElement('button');
      b.type='button';b.className='fx-tile shape-tile icon-tile';
      b.dataset.shape='ic-'+ic[0];
      b.dataset.find=ic[1]+' '+ic[2];
      b.appendChild(shapeIcon('ic-'+ic[0]));
      var t=document.createElement('span');t.textContent=ic[1];
      b.appendChild(t);
      b.title='Add a '+ic[1].toLowerCase()+' icon';
      b.addEventListener('click',function(e){
        e.stopPropagation();
        if(tool==='rect'&&pendingShape===b.dataset.shape){
          setTool('select');return;}
        pendingShape=b.dataset.shape;
        setTool('rect');
      });
      strip.appendChild(b);
    });
    iconStripSync=function(){
      $$('.icon-tile',strip).forEach(function(b){
        var on=(tool==='rect'&&pendingShape===b.dataset.shape);
        b.classList.toggle('on',on);
        b.setAttribute('aria-pressed',on.toString());
      });
    };
  }
  /* A hundred and fifty shapes, in named groups. The row in the ribbon
     starts with the ones drawn last and the ones people reach for. The
     rest, with a heading per group, are made the first time Show every
     shape (or the row's arrow) asks for them, because a picture each is
     work a page that never draws a shape should not do as it opens. */
  var SHP_FRONT=['rect','roundRect','ellipse','rightArrow','isoTriangle',
    'rhombus','wedgeRoundRectCallout','star5','chevron','hexagonReg','plus',
    'flowChartDecision','leftBrace','rightBrace','cloudShape','heartShape'];
  function shapeStripBoot(){
    var strip=$('#shape-strip'); if(!strip) return;
    strip.setAttribute('data-find','shapes');
    var tiles={},full=false;
    function tile(id){
      if(tiles[id]) return tiles[id];
      var name=shpNameOf(id),b=document.createElement('button');
      b.type='button';b.className='fx-tile shape-tile';
      b.dataset.shape=id;
      b.dataset.find=shpFindWords(id);
      b.appendChild(shapeIcon(id));
      var t=document.createElement('span');t.textContent=name;
      b.appendChild(t);
      b.title=name;
      b.addEventListener('click',function(e){
        e.stopPropagation();
        if(tool==='rect'&&pendingShape===id){setTool('select');return;}
        pendingShape=id;
        setTool('rect');
      });
      return (tiles[id]=b);
    }
    /* the recent ones first, then the front of the row; every other one
       under its group's heading */
    shapeOrderSync=function(){
      var rec=recentShapes(),seen={};
      function put(id){
        if(seen[id]) return;
        seen[id]=1;
        var b=tile(id);
        b.classList.toggle('recent',rec.indexOf(id)>=0);
        strip.appendChild(b);
      }
      $$('.shp-head',strip).forEach(function(h){h.remove();});
      rec.forEach(put);
      if(!full){SHP_FRONT.forEach(put);return;}
      SHP_GROUPS.forEach(function(g){
        var h=document.createElement('div');
        h.className='hd-lab shp-head';h.textContent=g[1];
        strip.appendChild(h);
        shpIds().forEach(function(id){if(shpGroupOf(id)===g[0]) put(id);});
      });
    };
    function fill(){
      if(full) return;
      full=true;shapeOrderSync();shapeStripSync();
    }
    var more=$('#shape-strip-more');
    if(more) more.addEventListener('click',fill,true);
    /* All shapes: the same window, under the button that was pressed */
    var all=$('#shape-all');
    if(all&&more) all.addEventListener('click',function(e){
      e.stopPropagation();
      more.click();
      var p=strip.closest('.strip-all'),r=all.getBoundingClientRect();
      if(!p||p.hidden) return;
      p.style.left=Math.max(8,Math.min(r.left,
        window.innerWidth-p.offsetWidth-8))+'px';
      p.style.top=(r.bottom+6)+'px';
      p.style.maxHeight=Math.max(160,window.innerHeight-r.bottom-14)+'px';
    });
    shapeOrderSync();
    shapeStripSync=function(){
      $$('.shape-tile',strip).forEach(function(b){
        var on=(tool==='rect'&&pendingShape===b.dataset.shape);
        b.classList.toggle('on',on);
        b.setAttribute('aria-pressed',on.toString());
      });
    };
  }
  /* ---- The text strip: what kind of text box ----
     One tile per kind of box (plain, then every named type in the deck,
     each drawn as a specimen of itself) in the row of the Insert tab, as
     the effects are. Click one and the text tool arms for that kind; the
     tile stays lit while it is armed; click it again to put the tool
     down. The armed kind is not written into any button's label (the fit
     ladder has no rung for a label that follows the selection); it is the
     lit tile, and the Drawing group's status line. Rebuilt whenever the
     type registry changes, so a type of your own gets a tile. */
  var txStripSync=function(){};
  function txStripBoot(){
    var strip=$('#tx-strip'); if(!strip) return;
    function build(){
      strip.innerHTML='';
      /* one tile per kind: plain, then every named type in the deck, each
         drawn as a specimen of itself */
      var rows=[['','Text box',null]];
      styleOrder().forEach(function(id){
        rows.push([id,styleDef(id).label,styleDef(id)]);});
      rows.forEach(function(r){
        var b=document.createElement('button');
        b.type='button';b.className='fx-tile tx-tile';
        b.dataset.style=r[0];
        /* the plain tile keeps the door older code and tests know */
        if(!r[0]) b.setAttribute('data-tool','text');
        if(!r[0]) b.dataset.find='textbox insert text add text type words';
        /* The name is the specimen: the word wears the type, so the tile
           is one line and the strip wraps into two short rows instead of
           one tall one. An "Aa" beside the word would say the same thing
           twice and cost the height. */
        var t=document.createElement('span');
        t.className='tx-tile-n';t.textContent=r[1];
        if(r[2]){
          t.style.fontWeight=r[2].b?'700':'400';
          if(r[2].i) t.style.fontStyle='italic';
          /* the type's colour is for the page, which may be white while the
             ribbon is dark: half the ribbon's own ink keeps it readable */
          if(r[2].color) t.style.color='color-mix(in srgb,'
            +tokVal(r[2].color)+' 50%,var(--chrome-ink))';
          if(r[2].font) t.style.fontFamily=fontCss(r[2].font);
          /* the ladder, compressed: a title still reads bigger than a
             heading, without a 40px tile */
          t.style.fontSize=Math.max(11,Math.min(17,
            10.5+(r[2].size||2.6)*0.85))+'px';
        }
        b.appendChild(t);
        b.title=r[0]?'Add a '+r[1]+' box'
            +(r[2]?' ('+Math.round(sizePt(r[2].size))+' pt)':'')
          :'Add a plain text box';
        b.addEventListener('click',function(e){
          e.stopPropagation();
          if(tool==='text'&&pendingStyle===r[0]){setTool('select');return;}
          pendingStyle=r[0];
          setTool('text');
        });
        strip.appendChild(b);
      });
      mark();
    }
    function mark(){
      $$('.tx-tile',strip).forEach(function(b){
        var on=(tool==='text'&&pendingStyle===(b.dataset.style||''));
        b.classList.toggle('on',on);
        b.setAttribute('aria-pressed',on.toString());
      });
    }
    /* setTool calls this on every arm and disarm; the registry calls it
       when a type is added or removed, and then the strip is rebuilt */
    txStripSync=function(rebuild){
      if(rebuild) build(); else mark();
    };
    build();
  }
  var downBtn=$('#deck-down');
  if(downBtn) downBtn.addEventListener('click',scrollToTrace);
  var upBtn=$('#deck-up');
  if(upBtn) upBtn.addEventListener('click',scrollToSlide);
  var vfClose=$('#vfull-close');
  if(vfClose) vfClose.addEventListener('click',closeVFull);
  /* ---- "Plot trace" opens a new docs tab, subset to the cells that build
     this plot. The deck (which owns the lineage) hands the cell ids + a
     dependency graph to the docs side, which clones those cards into a tab —
     every document filter and button keeps working because the tab is made
     of real document cards. ---- */
  window.SemTrace={
    /* o, from View > Variables' Trace this variable: {title, what:
       'variable', key, names}. The same tab, rooted at the card of the
       variable's last definition, under a name of its own; `names` is the
       variable, which its own cell binds and the trace follows. Returns
       the trace tab's key. */
    open:function(stem,anchor,o){
      o=o||{};
      var it=traceItemFor(stem,anchor); if(!it) return '';
      if(!(window.SemApp&&window.SemApp.openTraceTab)) return '';
      var group=lineageForItem(it.ns);
      var ids={},list=[];
      if(group) group.steps.forEach(function(s){
        if(s.card&&!ids[s.card]){ids[s.card]=1;list.push(s.card);}});
      if(it.card&&!ids[it.card]) list.push(it.card);   /* the plot itself */
      var onNode=function(step){
        if(window.SemApp.traceGoto) window.SemApp.traceGoto(step.card);
      };
      var graph=group?plotGraph(group,onNode):null;
      var key=window.SemApp.openTraceTab(it.nb,list,
        o.title||it.title||'Plot trace',graph,o.key||anchor,o.what,
        o.names);
      /* and the code the cells bring in from the repository, when it has
         been read: the graph is drawn again with its files. Asked afresh
         each time Trace is pressed, so a file edited since is shown as it
         is now, in a trace tab that is already open as well */
      if(key&&window.SemApp.traceRepoFill)
        window.SemApp.traceRepoFill(key,group?group.steps:[],
          function(steps){
            steps.forEach(function(s){if(!s.ns) s.ns=nsKey(s.nb,s.anchor);});
            return plotGraph({it:it,steps:steps,color:TRACE_COLORS[0]},
              onNode);
          },true);
      return key||'';
    }
  };
  /* close any open code-trail filter menu on an outside click */
  /* from the menus made (voMenusLive, 15-annotations.js), not a query over
     the whole page on every click anywhere */
  function voMenusOff(t){
    if(!voMenus.length) return;
    voMenusLive().forEach(function(m){
      if(!m.hidden&&m.parentNode&&!m.parentNode.contains(t))
        m.hidden=true;});
  }
  document.addEventListener('click',function(e){voMenusOff(e.target);});
  /* (and a press that stops its click, 45-images pressLate: the one open
     menu, unless the press was in it or on its button) */
  function voMenuOpen(){
    if(!voMenus.length) return null;
    return voMenusLive().filter(function(m){
      return !m.hidden&&m.parentNode;})[0]||null;
  }
  pressOffAdd(voMenuOpen,function(t){
    var m=voMenuOpen();return !!m&&m.parentNode.contains(t);},
    function(){var m=voMenuOpen();if(m) m.hidden=true;});
  /* ---- "Notebooks" popover in the deck header ---- */
  document.addEventListener('fullscreenchange',function(){
    showFullSync();
    /* Esc always exits browser fullscreen (the page cannot prevent
       it), so Esc while presenting leaves the presentation entirely —
       never a windowed half-presentation state. Inner layers (the code
       overlay, the trace) close via their own ✕ / scroll instead. A show
       that is in a window because it was asked to be goes on. */
    if(document.fullscreenElement) return;
    if(presenterTookFull()
       &&(presenting()||(typeof pjShowOn==='function'&&pjShowOn()))){
      if(!showWin) toast('The show goes on in this window. Press F here to '
        +'fill the screen',7000);
      showWin=true;
      return;
    }
    /* the project's show (57v) ends with its full screen, and whatever
       file it was showing with it, unless it was asked into a window */
    if(typeof pjShowOn==='function'&&pjShowOn()&&!showWin){
      closeVFull();pjShowEnd();return;}
    if(mode!=='view'||deckEl.hidden||showWin) return;
    closeVFull();
    /* back where you were: presenting from the editor returns to the
       editor, not the builder */
    setUIMode('edit');
  });
  /* ---- The shortcuts PowerPoint users type ----
     F2 / Enter start typing in the selected box; Tab and Shift+Tab walk
     the objects on the slide; Ctrl+B / I / U format a selected box, not
     only selected words; Ctrl+L / E / R align; Ctrl+Shift+> / < size the
     text; Ctrl+M adds a slide; Ctrl+] / [ bring forward and send back,
     with Shift to the front and the back. Ctrl+K stays the rail's Find
     from anywhere. */
  function pptClick(sel){
    var b=$(sel); if(!b||b.disabled) return false;
    b.click();return true;
  }
  function pptTextish(){
    if(selAnnot==='t'||selAnnot==='s') return true;
    var s=pres.slides[cur],a=(s&&typeof selAnnot==='number')
      ?(s.annots||[])[selAnnot]:null;
    return !!(a&&(a.k==='text'||a.k==='table'||a.k==='cell'));
  }
  /* the keys that also work with a caret in a box */
  function pptTextKey(e){
    /* Shift+F3 steps the case of the words round, as PowerPoint does */
    if(e.key==='F3'&&e.shiftKey&&!e.ctrlKey&&!e.metaKey&&!e.altKey)
      return applyCase('next');
    if(!(e.ctrlKey||e.metaKey)||e.altKey) return false;
    var k=e.key;
    /* with a logbook's changes tracked, Ctrl+B, I and U on highlighted
       words go the ribbon's way, which marks the change of look (57q);
       the browser's own would not */
    var ru=!e.shiftKey&&{b:'bold',i:'italic',u:'underline'}[String(k).toLowerCase()];
    if(ru&&typeof lbTrackOn==='function'&&lbTrackOn()){
      var sl=window.getSelection();
      if(sl&&sl.rangeCount&&!sl.isCollapsed&&runStyleSelection(ru)) return true;
    }
    /* Ctrl+K links the highlighted words, or the box */
    if(!e.shiftKey&&(k==='k'||k==='K')) return linkNow();
    /* Ctrl+Space clears the formatting of words: the eraser is shown for
       text alone, and a table's key must not press it unseen */
    if(!e.shiftKey&&(k===' '||e.code==='Space')){
      var cb=$('#fmt-clear');
      return !!(cb&&!cb.hidden)&&pptClick('#fmt-clear');
    }
    /* Ctrl+M from the words is a new slide as well; the next words typed
       are its title (freshSlot) */
    if(!e.shiftKey&&(k==='m'||k==='M')){
      var wd=document.activeElement;
      if(!wd||!wd.closest('#deck-stage')||!kindDoor('#hm-newslide'))
        return false;
      wd.blur();
      return pptClick('#hm-newslide');
    }
    if(!e.shiftKey&&k==='Enter'&&!pres.kind&&activeTextEditable())
      return nextWords();
    if(!e.shiftKey&&(k==='l'||k==='L')) return pptClick('#fmt-al-left');
    if(!e.shiftKey&&(k==='e'||k==='E')) return pptClick('#fmt-al-center');
    if(!e.shiftKey&&(k==='r'||k==='R')) return pptClick('#fmt-al-right');
    if(!e.shiftKey&&(k==='j'||k==='J')) return pptClick('#fmt-al-justify');
    if(e.shiftKey&&(k==='>'||e.code==='Period')) return pptClick('#fmt-bigger');
    /* Ctrl+Shift+= superscript, Ctrl+= subscript, as PowerPoint */
    if(e.code==='Equal'||k==='='||k==='+')
      return pptClick(e.shiftKey?'#fmt-sup':'#fmt-sub');
    if(e.shiftKey&&(k==='<'||e.code==='Comma')) return pptClick('#fmt-smaller');
    return false;
  }
  /* ---- The keys after a press ----
     A browser leaves the keyboard on a button pressed with the mouse: the
     next Space or Enter presses it again, and a letter typed for the slide
     goes to the button. So once a press in the ribbon, under the thumbnails
     or by the zoom has done its work, the keys go back to the page. They
     stay where they are when the press opened a menu (the arrows walk it
     from its button) or put them somewhere itself, and when the button was
     pressed from the keyboard. A list picked from by mouse and a number
     entered hand them back too. */
  var KEYS_BARS='.edit-tools,.rbn-tabs,.film-adds,.film-pickbar,.deck-zoombar';
  function keysToPage(){
    var ae=document.activeElement;
    if(ae&&ae!==document.body&&ae.blur) ae.blur();
    deckFocusTake();
  }
  function keysBackSoon(){
    setTimeout(function(){
      var ae=document.activeElement;
      if(mode==='edit'&&!deckEl.hidden&&!overlayNow&&ae&&ae.closest
         &&ae.closest(KEYS_BARS)) keysToPage();
    },0);
  }
  function keysBackBoot(){
    var list=null;
    deckEl.addEventListener('mousedown',function(e){
      list=e.target.closest?e.target.closest('select'):null;
    },true);
    deckEl.addEventListener('click',function(e){
      var b=e.detail&&e.target.closest?e.target.closest('button'):null;
      if(b&&b.closest(KEYS_BARS)) keysBackSoon();
    },true);
    deckEl.addEventListener('change',function(e){
      if(e.target===list&&list.closest(KEYS_BARS)) keysBackSoon();
    },true);
    deckEl.addEventListener('keydown',function(e){
      var t=e.target;
      if(e.key==='Enter'&&t.tagName==='INPUT'&&/^(number|text)$/.test(t.type)
         &&t.closest(KEYS_BARS)) keysBackSoon();
    },true);
  }
  /* The slide New slide has just made. A character typed with nothing
     selected there is the first letter of its title, as in PowerPoint, and
     not one of the plain keys that switch the grid and the rulers. Once:
     after that the keys are what they are on any slide. */
  var slideFresh=null;
  /* its first empty text slot */
  function freshSlot(){
    var s=pres.slides[cur],at=s&&s===slideFresh?wordsInOrder(s)
      .filter(function(i){return s.annots[i].ph;})[0]:null;
    return at==null?-1:at;
  }
  /* The text boxes of a slide that can be typed in, as they are read: a
     heading before the rest, then down the slide (a few percent apart is the
     same line), left before right. Their places in s.annots. */
  function wordsInOrder(s){
    function rank(a){
      return [a.style&&isHeadingStyle(a.style)?0:1,Math.round((a.y||0)/3),
        a.x||0];}
    return (s.annots||[]).map(function(a,i){return {a:a,i:i};})
      .filter(function(o){
        return o.a&&o.a.k==='text'&&!o.a.hide&&!lockedAll(o.a);})
      .sort(function(p,q){
        var b=rank(p.a),c=rank(q.a);
        return b[0]-c[0]||b[1]-c[1]||b[2]-c[2];})
      .map(function(o){return o.i;});
  }
  /* Ctrl+Enter goes into the slide's next box of words, which are selected,
     as in PowerPoint: from the box typed in or selected, and into the first
     with no box. After the last it makes a new slide, whose title takes the
     next words typed; a poster is the one page. */
  function nextWords(){
    var s=pres.slides[cur],ae=document.activeElement; if(!s) return false;
    var ring=wordsInOrder(s),to=ring[ring.indexOf(selAnnot)+1];
    if(to==null&&(pageOf(s).poster||!kindDoor('#hm-newslide'))) return false;
    if(ae&&ae.closest&&ae.closest('#deck-stage')) ae.blur();
    if(to==null) return pptClick('#hm-newslide');
    var layer=stage.querySelector('.annot-layer');
    selectAnnot(layer,to);focusText(layer,to);
    return true;
  }
  /* Typing with a text box or a table selected types in it. One click on a text
     box selects it and a second opens it. In between, a letter typed would
     go to the editor's plain keys instead (switching the guides and rulers
     on and off, and locking the guides). As in PowerPoint, the box you have
     selected is the box you are typing in: a character typed with one text
     box selected opens the box with the caret after its last word, and the
     key goes on to the box as its first letter. This does not apply to a
     logbook's running text (its caret is wherever you put it), a
     references box or an equation (they have their own editors), or a
     fully locked box. Returns whether the box took the keys; the caller
     must not preventDefault. */
  function typeIntoSelected(e){
    if(e.ctrlKey||e.metaKey||e.altKey||e.isComposing) return false;
    if(!e.key||e.key.length!==1) return false;
    if(tool!=='select'||selIdxs().length>1) return false;
    var t=e.target,onCanvas=(t===document.body)
      ||!!(t.closest&&t.closest('#deck-stage'));
    var layer=stage.querySelector('.annot-layer');
    if(!onCanvas||!layer) return false;
    if(selAnnot===null){
      var f=e.key===' '?-1:freshSlot();
      if(f<0) return false;
      slideFresh=null;
      selectAnnot(layer,f);
    }
    var s=pres.slides[cur],a=typeof selAnnot==='number'
      ?((s&&s.annots)||[])[selAnnot]:null;
    if(selAnnot!=='t'&&selAnnot!=='s'){
      /* a letter typed with a shape selected is typed in it */
      if(shpTakesWords(a)) return shpOpen(layer,selAnnot)
        &&!!document.activeElement&&document.activeElement.isContentEditable;
      if(a&&a.k==='table') return tableTypeIn(layer,selAnnot);
      if(!a||a.k!=='text'||a.flow||a.bib||lockedAll(a)) return false;
      if(a.note) return false;
      if(typeof isMaths==='function'&&isMaths(a)) return false;
    }
    var tx=layer.querySelector('.an-item[data-idx="'+selAnnot+'"] .an-tx');
    if(!tx||!tx._beginEdit) return false;
    tx._beginEdit();
    try{tx.focus({preventScroll:true});}catch(e2){}
    if(document.activeElement!==tx||!tx.isContentEditable) return false;
    try{
      var last=tx.lastElementChild||tx,rng=document.createRange();
      rng.selectNodeContents(last);
      /* an empty line is its <br>: the caret goes before it */
      if(last.lastChild&&last.lastChild.nodeName==='BR')
        rng.setEnd(last,last.childNodes.length-1);
      rng.collapse(false);
      var sl=window.getSelection();
      sl.removeAllRanges();sl.addRange(rng);
    }catch(e3){}
    return true;
  }
  function pptEditKey(e){
    var layer=stage.querySelector('.annot-layer');
    var ctrl=e.ctrlKey||e.metaKey,any=selAnnot!==null||selIdxs().length;
    /* only from the canvas: Enter on a focused ribbon button presses it,
       and Tab there walks the ribbon, as they must for the keyboard */
    var t=e.target,onCanvas=(t===document.body)
      ||!!(t.closest&&t.closest('#deck-stage'));
    /* start typing: the double-click, from the keyboard */
    if(!ctrl&&!e.altKey&&(e.key==='F2'||e.key==='Enter')&&onCanvas&&layer
       &&selIdxs().length<=1&&selAnnot!==null){
      var s=pres.slides[cur],a=typeof selAnnot==='number'
        ?(s.annots||[])[selAnnot]:null;
      if(a&&typeof isMaths==='function'&&isMaths(a)&&window.SemDeckEquation){
        window.SemDeckEquation(selAnnot);return true;}
      if(selAnnot==='t'||selAnnot==='s'||(a&&a.k==='text')){
        focusText(layer,selAnnot);return true;}
      if(a&&a.k==='table') return tableTypeIn(layer,selAnnot);
      if(shpTakesWords(a)) return shpOpen(layer,selAnnot);
      /* a code box opens its editor, the caret at the end */
      if(a&&a.k==='code') return codeEditOpen(layer,selAnnot);
      /* an HTML box opens its source */
      if(a&&a.k==='html') return hbEditOpen(layer,selAnnot);
      if(isMmd(a)) return mmdEdit(selAnnot);
      if(isFilm(a)) return flmEdit(selAnnot);
      return false;
    }
    /* walk the objects, in the order the Layers pane lists them */
    if(!ctrl&&!e.altKey&&e.key==='Tab'&&onCanvas&&layer){
      var s2=pres.slides[cur]; if(!s2) return false;
      var ring=[];
      if(s2.layout==='title'){ring.push('t');ring.push('s');}
      (s2.annots||[]).forEach(function(x,i){
        if(x&&!x.hide&&!lockedAll(x)) ring.push(i);});
      if(!ring.length) return false;
      var at=ring.indexOf(selAnnot);
      /* ...and past the last one (or before the first) the keyboard goes
         on through the editor's Tab order. The stage holds the keyboard
         once a deck opens (deckFocusTake), and a walk that cycled for ever
         would leave no way from it to the ribbon by keyboard. The
         selection stays, for the ribbon. */
      if(at>=0&&at===(e.shiftKey?0:ring.length-1)) return false;
      var nx=at<0?(e.shiftKey?ring.length-1:0)
        :(at+(e.shiftKey?-1:1)+ring.length)%ring.length;
      leaveGroup(layer);
      selectAnnot(layer,ring[nx]);
      return true;
    }
    /* Shift+F3 with a text box selected changes its case */
    if(e.key==='F3'&&e.shiftKey&&!ctrl&&!e.altKey&&pptTextish())
      return pptTextKey(e);
    /* Alt+Shift lines up what is selected: L, C, R, T, M, B for the edges
       and centres, H and V for equal gaps. By e.code, so Alt's other
       letters on a Mac keyboard still name the key pressed. */
    if(e.altKey&&e.shiftKey&&!ctrl&&any&&ALIGN_KEYS[e.code]){
      alignDo(ALIGN_KEYS[e.code]);return true;}
    if(!ctrl||e.altKey) return false;
    /* (a starboard and a logbook have no slides to add) */
    if(!e.shiftKey&&(e.key==='m'||e.key==='M')&&!kindDoor('#hm-newslide'))
      return true;
    if(!e.shiftKey&&(e.key==='m'||e.key==='M')) return pptClick('#hm-newslide');
    /* Ctrl+0 fits the page; the browser's own reset would zoom the whole
       app instead (Ctrl+scroll already zooms at the pointer) */
    if(!e.shiftKey&&(e.key==='0'||e.code==='Digit0')) return pptClick('#zoom-val');
    if(e.code==='BracketRight'&&any)
      return pptClick(e.shiftKey?'#fmt-front':'#fmt-forward');
    if(e.code==='BracketLeft'&&any)
      return pptClick(e.shiftKey?'#fmt-back':'#fmt-backward');
    /* Ctrl+K links what is selected, as PowerPoint's does; with nothing
       selected the key stays the rail's Find (app.js asks SemDeckLinkable
       before it takes it) */
    if(!e.shiftKey&&(e.key==='k'||e.key==='K')&&any) return linkNow();
    if(!e.shiftKey&&(e.key==='b'||e.key==='B')&&tblBlockBold()) return true;
    if(!e.shiftKey&&e.key==='Enter'&&onCanvas&&!pres.kind) return nextWords();
    if(!pptTextish()) return false;
    if(!e.shiftKey&&(e.key==='b'||e.key==='B')) return pptClick('#fmt-bold');
    if(!e.shiftKey&&(e.key==='i'||e.key==='I')) return pptClick('#fmt-ital');
    if(!e.shiftKey&&(e.key==='u'||e.key==='U')) return pptClick('#fmt-under');
    return pptTextKey(e);
  }
  /* The first open box of the three modal kinds, in page order: what
     `$('.aa-dlg:not([hidden]),.eq-dlg:not([hidden]),.ts-dlg:not([hidden])')`
     would answer, without walking every element of every open notebook on
     each Escape. The list is taken once, and again only if one of them has
     left the page or another was made (dlgStill), and the open ones are put
     in page order as they are now (the question box moves between the
     editor and the body). */
  var escDlgs=null;
  function escDlgUp(){
    if(!escDlgs||escDlgs.some(function(d){return !d.isConnected;}))
      escDlgs=$$('.aa-dlg,.eq-dlg,.ts-dlg');
    var up=escDlgs.filter(function(d){return !d.hasAttribute('hidden');});
    up.sort(function(a,b){
      return (a.compareDocumentPosition(b)
        &Node.DOCUMENT_POSITION_FOLLOWING)?-1:1;});
    return up[0]||null;
  }
  document.addEventListener('keydown',function(e){
    if(picking>=0){
      if(e.key==='Escape'){e.preventDefault();endPick();}
      return;
    }
    if(deckEl.hidden) return;
    /* while the document is being presented full screen over an open
       builder, its own Esc / Ctrl+Z own the keyboard — don't let the deck
       also close or undo underneath it */
    if(document.body.classList.contains('doc-presenting')) return;
    var tag=(e.target.tagName||'').toLowerCase();
    /* a slider, a gradient stop, a tick, a colour well or a list holds no
       words of its own to undo, so Ctrl+Z, Ctrl+Y and Ctrl+Shift+Z there
       are the deck's -- once the slider's own preview is a step (fxSettle).
       Every other field, and every other key, is the field's own, as
       below. */
    if((tag==='input'||tag==='select')&&e.target.matches
       &&e.target.matches('.fx-range,.fmt-range,.grad-stop,select,'
         +'[type=checkbox],[type=radio],[type=color],[type=range]')
       &&(e.ctrlKey||e.metaKey)&&!e.altKey&&mode!=='view'&&/^[zy]$/i.test(e.key)
       &&!sheetHolds(e)){
      e.preventDefault();fxSettle();
      if(e.key==='y'||e.key==='Y'||e.shiftKey) redo(); else undo();
      return;
    }
    /* The style system is over the slide. With the focus on one of its
       buttons, Delete would remove the object left selected underneath and
       the arrows would move it. Only undo, redo and the file's own keys
       reach past it; a tick or a colour well there holds no words to undo,
       either. */
    var dgUp=!!document.getElementById('deck-design');
    if(dgUp&&!((e.ctrlKey||e.metaKey)&&/^[zy]$/i.test(e.key))
       &&!fileKey(e)&&e.key!=='Escape') return;
    if(dgUp&&/^(checkbox|color)$/.test(e.target.type||'')) tag='';
    /* F6 and Shift+F6: the ribbon, the thumbnails, the slide (deckF6) */
    if(e.key==='F6'&&!e.ctrlKey&&!e.metaKey&&!e.altKey&&mode==='edit'
       &&!sheetHolds(e)&&deckF6(e.shiftKey)){e.preventDefault();return;}
    /* The file's own keys in a box of the ribbon, a pane, a sheet or the
       notes: what is typed is taken (leaving a box commits it; a tick or a
       list was taken as it was changed), and the show starts, or the file
       is saved or printed. Over a dialog they do nothing. */
    var box=(tag==='input'||tag==='select'||tag==='textarea');
    if(box&&fileKey(e)&&mode!=='view'&&!escDlgUp()){
      if(e.key==='F5') e.target.blur();
      else if(tag!=='select'&&dlgField(e.target))
        e.target.dispatchEvent(new Event('change',{bubbles:true}));
      tag='';
    }
    /* Find and Replace likewise, from a box (one in a sheet over the page
       is left the browser's find, which sees the sheet's words) */
    if(box&&findKey(e)&&mode==='edit'&&!escDlgUp()&&window.SemDeckFind
       &&!sheetHolds(e)){
      e.preventDefault();window.SemDeckFind();return;
    }
    if(tag==='input'||tag==='select'||tag==='textarea') return;
    /* a thumbnail reached from the keyboard: Enter or Space picks it */
    if((e.key==='Enter'||e.key===' ')&&!e.ctrlKey&&!e.metaKey&&!e.altKey
       &&e.target.classList&&e.target.classList.contains('film-label')){
      e.preventDefault();e.target.click();return;
    }
    /* Enter on an armed tool's own button puts one on the slide
       (toolPlaceMiddle) */
    if(e.key==='Enter'&&!e.ctrlKey&&!e.metaKey&&!e.altKey&&!e.shiftKey
       &&mode==='edit'&&typeof toolPlaceMiddle==='function'
       &&toolPlaceMiddle(document.activeElement)){
      e.preventDefault();return;
    }
    /* The file's own keys with the caret in some words (their box lets them
       through, 20): the words are kept, and the save, the print or the
       show below goes on. Every other key is the words'. */
    if(e.target.isContentEditable){
      if(fileKey(e)) flushTextEdits();
      /* Ctrl+F with the caret in some words. The early return below would
         leave it to the browser, whose own find sees one slide; in a
         logbook, where the caret is in the words nearly all the time,
         Ctrl+F would never open Find and Replace. Ctrl+H is Word's key
         for Replace: left to the browser it opens its history. */
      else if(findKey(e)&&mode!=='view'&&!sheetHolds(e)){
        e.preventDefault();
        if(window.SemDeckFind) window.SemDeckFind();
        return;
      }
      else {if(pptTextKey(e)) e.preventDefault();return;}
    }
    /* a note open over the file has its keys (59b) */
    if(jnFrontKey(e)) return;
    /* "?" with no words being typed is Help, as it is in the reader */
    if(e.key==='?'&&!e.ctrlKey&&!e.metaKey&&!e.altKey&&mode==='edit'
       &&window.SemApp&&window.SemApp.showHelp){
      e.preventDefault();window.SemApp.showHelp();return;
    }
    /* from here on a key acts on the page */
    if(sheetHolds(e)) return;
    /* Enter keeps the crop, as Escape does (on a button it is the
       button's own) */
    if(e.key==='Enter'&&mode==='edit'&&cropMode
       &&!/^(button|input|select|textarea|a)$/.test(tag)){
      e.preventDefault();setCropMode(false);return;
    }
    if(e.key==='Escape'){
      var vf=$('#vfull');
      /* an armed match is the outermost mode you can be standing in — you
         cannot be trimming or inside a group while the canvas is a
         picker — so it goes first and swallows the key */
      if(slideArm){e.preventDefault();cancelSlideMatch();return;}
      if(matchArm){e.preventDefault();cancelMatch();return;}
      /* slides picked in the strip are let go first */
      if(filmPickIdx().length){e.preventDefault();filmPickClear();return;}
      if(typeof lnkPickOn==='function'&&lnkPickOn()){
        e.preventDefault();lnkPickCancel(false);return;
      }
      /* A dialog is the innermost thing of all. Style sets, Apply look,
         Arrange, Copy this layout to and the transition's give-to are
         modal boxes whose own Escape listeners sit on the box. Focus is
         still on the button that opened them, so the key would come here
         and step the ladder: the first Escape would drop the selection, the
         second would leave the editor with the dialog still up over the
         notebook. */
      var dlgUp=escDlgUp();
      if(dlgUp){
        e.preventDefault();
        var x=dlgUp.querySelector('.aa-head .dc-icon,.eq-head .dc-icon,'
          +'[id$="-close"],[id$="-cancel"]');
        if(x) x.click(); else dlgUp.hidden=true;
        return;
      }
      /* a transient menu or window is inner to everything below: its own
         owner closes it (overlayBoot, in capture) and this ladder must not
         also step. Belt and braces, in case the two listeners ever run the
         other way round. */
      if(typeof overlayNow!=='undefined'&&overlayNow) return;
      /* a lasso owns the pointer while it is being drawn, so nothing else
         can be happening underneath it */
      if(freeArm&&freeArm.ov.isConnected){
        e.preventDefault();endFreeCrop(false);return;}
      if(vf&&!vf.hidden) closeVFull();
      /* trim mode is the innermost state: the first Esc leaves it,
         keeping the selection, before any tool/selection drops */
      else if(mode==='edit'&&cropMode){setCropMode(false);}
      /* then the group you have stepped into, also inner, and also worth
         keeping the selection through */
      else if(mode==='edit'&&inGroup!=null){
        leaveGroup(stage.querySelector('.annot-layer'));
        var lg=stage.querySelector('.annot-layer');
        if(lg&&typeof selAnnot==='number') selectAnnot(lg,selAnnot);
      }
      else if(spotEl){closeSpot();}
      else if(mode==='view'&&(stage.scrollTop||0)>50) scrollToSlide();
      else if(mode==='edit'
              &&(tool!=='select'||selAnnot!==null||selSet.length)){
        /* first Esc drops the tool / selection; the next one leaves the
           editor (there are no Select/Delete buttons — Esc and Del do it) */
        setTool('select');
        var l=stage.querySelector('.annot-layer');
        if(l) selectAnnot(l,null);
        else {selAnnot=null;selSet=[];showFmt();}
      }
      /* leaving a presentation goes back to where it started: Esc is the
         third exit route, alongside the exit button and fullscreen-change */
      /* the Story at a stop is inner to the editor: one Esc goes back to
         the whole slide, before the next leaves */
      else if(mode==='edit'&&typeof storyAt==='number'
              &&typeof storyOpen==='function'&&storyOpen())
        setStoryAt(null);
      else if(mode==='view')
        setUIMode('edit');
      /* in the project's show (57v) a file that is read goes back to File
         control, as a file that is played does */
      else if(mode==='edit'&&typeof pjShowOn==='function'&&pjShowOn()){
        e.preventDefault();pjShowBack();}
      /* A bare Esc in the editor does nothing. Stepping out to the builder
         ('create': slide layouts beside a notebook) is no longer possible
         from here, and on a presentation's own tab, with no notebook to
         build from, that view is a ribbon of empty notebook filters with
         the slides squeezed into a column. Pressing Esc once to shut a
         dialog and once more by habit must not lose the editor. With
         nothing left to let go of, Esc leaves the editor as it is, as
         PowerPoint does. */
      else if(mode==='edit'){}
      else closeDeck();
    }
    else if((e.ctrlKey||e.metaKey)&&(e.key==='z'||e.key==='Z')
            &&mode!=='view'){
      e.preventDefault();
      if(e.shiftKey) redo(); else undo();
    }
    else if((e.ctrlKey||e.metaKey)&&(e.key==='y'||e.key==='Y')
            &&mode!=='view'){
      e.preventDefault();redo();
    }
    else if((e.ctrlKey||e.metaKey)&&(e.key==='s'||e.key==='S')){
      /* saves to wherever "Saved to" points, exactly like the Save button.
         A show, a file's or a project's, still swallows it so the browser's
         save dialog never covers a talk. */
      e.preventDefault();
      if(mode!=='view'&&!(typeof pjShowOn==='function'&&pjShowOn())){
        var sb2=$('#dc-save');if(sb2) sb2.click();}
    }
    else if((e.ctrlKey||e.metaKey)&&(e.key==='p'||e.key==='P')
            &&!deckEl.hidden){
      /* PDF is the most-used way out, and Ctrl+P would otherwise go to the
         browser, which prints the editor (the ribbon, the strip, the panes,
         and the one slide on the stage). printDeck builds the real print
         root (every slide at the page's true size, crop marks, the
         background forced through print-color-adjust) and File > Print
         already calls it. Guarded on the deck being open, so Ctrl+P over
         the notebook still prints the notebook. A notes page prints its
         notes, as its own File > Print does. A page of a project's own
         prints what is on it, and not the file under it. */
      e.preventDefault();
      if(projUp()==='page'&&projPageKey!=='empty')
        projPagePrint(projPageBn,projPageKey);
      else if(projUp()) toast('Open a file to print it');
      else if(jnUp()) jnPrint();
      else printDeck();
    }
    else if((e.ctrlKey||e.metaKey)&&e.key==='F1'&&mode==='edit'){
      /* PowerPoint's own shortcut for the same thing */
      e.preventDefault();setRibbonFold(!ribbonFolded());
    }
    else if((e.ctrlKey||e.metaKey)&&/^[fh]$/i.test(e.key)
            &&mode!=='view'){
      /* the browser's own find can only see the one slide that is rendered,
         which for a deck is almost always the wrong answer, so Ctrl+F opens
         the deck's find instead */
      e.preventDefault();
      if(window.SemDeckFind) window.SemDeckFind();
    }
    else if(mode==='edit'){
      /* In a logbook a key of the words pressed with the keys nowhere (a
         letter, Backspace, Enter, an arrow) is the words': nothing is
         prevented, the key goes on to them, and the keys below never see
         it (57o lbTypeBack). */
      if(typeof lbTypeBack==='function'&&lbTypeBack(e)) return;
      if(e.key==='Delete'||e.key==='Backspace'){
        e.preventDefault();
        /* the slide only when a thumbnail was the last thing chosen; a
           title slide's selected title or subtitle has its words cleared,
           as PowerPoint clears a selected placeholder */
        var dS=pres.slides[cur];
        if(typeof gbDeletePicked==='function'&&gbDeletePicked()){}
        else if(tblBlockClear()){}
        else if(selIdxs().length) deleteSel();
        else if((selAnnot==='t'||selAnnot==='s')&&dS){
          if(selAnnot==='t') dS.title=''; else dS.sub='';
          markDirty();refresh();
        }
        else if(slidePicked){
          var dPk=filmPickIdx();
          if(dPk.length) delSlides(dPk); else delSlide(cur);
        }
        /* a logbook has no slide to delete; what Backspace was meant for is
           the words */
        else if(isLogbook()||isStarboard()||isNotesPage())
          toast('Nothing is selected');
        else toast('Nothing is selected. To delete a slide, click its thumbnail '
          +'first',5000);
      }
      /* Select everything on this slide. Without this, Ctrl+A would fall
         through to the browser's Select All and highlight the entire
         document without selecting any object. Hidden and fully locked
         items stay out, the same rule the marquee follows; hold Alt as well
         to sweep the locked ones in, as an Alt-marquee does. A caret in a
         text box never reaches here (the isContentEditable early return
         above), so Ctrl+A still means "select these words" while typing. */
      else if((e.ctrlKey||e.metaKey)&&(e.key==='a'||e.key==='A')){
        e.preventDefault();
        /* in a logbook with no object picked it is the words that are
           meant: the caret goes back to them, and they are all selected */
        if(typeof lbCaretBack==='function'&&lbCaretBack()){
          document.execCommand('selectAll');return;}
        var sA=pres.slides[cur],lA=stage.querySelector('.annot-layer');
        var allA=[];
        ((sA&&sA.annots)||[]).forEach(function(a,i){
          if(!a||a.hide) return;
          if(lockedAll(a)&&!e.altKey) return;
          allA.push(i);
        });
        leaveGroup(lA);
        selectMany(lA,allA);
        toast(allA.length
          ?(allA.length+' object'+(allA.length===1?'':'s')+' selected')
          :'Nothing on this slide to select');
      }
      /* the keys PowerPoint users have in their hands. Each drives the real
         ribbon button, as R/G/H/B do below, so a key can never disagree
         with the control it stands for. */
      else if(pptEditKey(e)){e.preventDefault();}
      /* a character typed with a text box selected is that box's first
         letter (typeIntoSelected): nothing is prevented, the key goes on
         to the box, and the plain keys below never see it */
      else if(typeIntoSelected(e)){}
      /* This must come first. The plain branch below matches 'D' as well as
         'd', and e.key is 'D' whenever Shift is down, so Ctrl+Shift+D would
         otherwise fire as a silent alias for plain Duplicate. Putting the
         variant above it spends no new key and removes the alias. The two
         placed pastes further down depend on the same ordering. */
      else if((e.ctrlKey||e.metaKey)&&e.shiftKey
              &&(e.key==='d'||e.key==='D')){
        e.preventDefault();duplicateSel(1);
      }
      else if((e.ctrlKey||e.metaKey)&&(e.key==='d'||e.key==='D')){
        e.preventDefault();
        if(selIdxs().length) duplicateSel();
        /* several thumbnails picked: all of them, as the bar's Duplicate
           and PowerPoint do */
        else if(filmPickIdx().length) dupSlides(filmPickIdx());
        else if(dupSlide(cur)) toast('Slide duplicated');
      }
      /* copy and cut; paste rides the real paste event instead, so a
         system-clipboard image can come in too */
      /* copy the look: before the plain branch, which matches 'C' with
         Shift down as well */
      else if((e.ctrlKey||e.metaKey)&&e.shiftKey&&!e.altKey
              &&(e.key==='c'||e.key==='C')){
        e.preventDefault();
        if(copyLook()) toast('Look copied. Ctrl+Shift+V pastes it');
        else toast('Select the object whose look you want first');
      }
      else if((e.ctrlKey||e.metaKey)&&(e.key==='c'||e.key==='C')){
        var nt=tblBlockCopy(),nc=nt?0:copySel();
        if(nt){e.preventDefault();toast(cellsSay(nt,'copied'));}
        else if(nc){e.preventDefault();
          toast(nc+' object'+(nc===1?'':'s')+' copied');}
        else if(slideCopy(cur)){
          e.preventDefault();slideClipSaid('copied');}
      }
      else if((e.ctrlKey||e.metaKey)&&(e.key==='x'||e.key==='X')){
        var nb=tblBlockCut(),nx=nb||cutSel();
        if(nb) toast(cellsSay(nb,'cut'));
        if(nx){e.preventDefault();}
        else if(slideCut(cur)){
          e.preventDefault();}
      }
      /* the two placed pastes. They come first because the plain-paste
         branch below matches 'v' and 'V' alike and would swallow them,
         and they preventDefault because there is nothing the native
         paste event could add: the buffer is ours. */
      else if((e.ctrlKey||e.metaKey)&&e.shiftKey
              &&(e.key==='v'||e.key==='V')){
        /* a look copied more recently than any object */
        if(pasteLookWanted()){
          e.preventDefault();
          var nl=pasteLook();
          toast(nl?('Look pasted onto '+nl+' object'+(nl===1?'':'s'))
            :'Nothing selected takes that look');
          return;
        }
        /* a notebook figure copied since: Ctrl+Shift+V pastes its words as
           plain text, as it does for anything from outside */
        if(cellClip){armPlainPaste();return;}
        if(!clipBuf.length){
          /* nothing of ours to place: the same keys become "paste the
             clipboard as plain text", the canvas's escape from a wrong code
             detection. No preventDefault: the native paste event is exactly
             what has to fire. */
          armPlainPaste();
          return;
        }
        e.preventDefault();tookPaste();
        pasteBuf('place');
        toast('Pasted in the same place');
      }
      else if((e.ctrlKey||e.metaKey)&&e.altKey
              &&(e.key==='v'||e.key==='V')){
        e.preventDefault();tookPaste();
        if(cellClip){
          if(!pasteCellClip(cellClip,'here')) cellNotHere(cellClip,false);
          return;
        }
        if(!clipBuf.length) toast('Nothing copied yet');
        else {pasteBuf('here');
          toast(pointerPct()?'Pasted at the pointer':'Pasted in the middle');}
      }
      /* Not preventDefaulted: the native paste event stays the primary path
         (it can carry a system-clipboard image). This one-shot timer only
         fires where that event never arrives, so an internal copy still
         pastes there. */
      else if((e.ctrlKey||e.metaKey)&&(e.key==='v'||e.key==='V')){
        if(pendingPaste) clearTimeout(pendingPaste);
        pendingPaste=setTimeout(function(){
          pendingPaste=null;
          if(cellClip&&pasteCellClip(cellClip)) return;
          if(clipBuf.length) pasteBuf();
          else if(slidePaste(cur)) slideClipSaid('pasted');
        },150);
      }
      else if((e.ctrlKey||e.metaKey)&&(e.key==='g'||e.key==='G')){
        e.preventDefault();
        if(e.shiftKey) ungroupSel(); else groupSel();
      }
      else if(e.key.indexOf('Arrow')===0
              &&(selSet.length||selAnnot!==null)){
        e.preventDefault();
        /* Alt+Left and Alt+Right turn it 15 degrees, as in PowerPoint */
        if(e.altKey&&!e.ctrlKey&&!e.metaKey&&!e.shiftKey
           &&(e.key==='ArrowLeft'||e.key==='ArrowRight'))
          turnSel(e.key==='ArrowRight'?15:-15);
        else {
          /* Ctrl nudges by about a screen pixel, Shift by a stride. The
             steps are hundredths of the page, which is wider than it is
             tall, or not: up and down is as far as across. */
          var st=e.shiftKey?2:(e.ctrlKey||e.metaKey)?0.1:0.4,
            nl=stage.querySelector('.annot-layer'),
            sv=nl&&nl.clientHeight?st*nl.clientWidth/nl.clientHeight:st;
          /* quiet, and settled on keyup (below) or 300 ms after the last
             press: a held key is one gesture, one entry */
          nudgeSel(e.key==='ArrowLeft'?-st:e.key==='ArrowRight'?st:0,
                   e.key==='ArrowUp'?-sv:e.key==='ArrowDown'?sv:0,true);
          nudgeArm();
        }
      }
      /* with nothing selected, up/down walk the deck like the thumbnail
         strip */
      else if(!e.ctrlKey&&!e.metaKey
              &&(e.key==='ArrowDown'||e.key==='ArrowUp'
                 ||e.key==='PageDown'||e.key==='PageUp')){
        var dd=(e.key==='ArrowDown'||e.key==='PageDown')?1:-1;
        var nn=cur+dd;
        if(e.shiftKey&&/^Arrow/.test(e.key)&&!pres.kind&&dockUp('film')){
          e.preventDefault();filmPickStep(dd);
        }
        /* one presentation at a time stops at its edges */
        else if(nn>=0&&nn<pres.slides.length
           &&(typeof pzStepOK!=='function'||pzStepOK(nn))){
          e.preventDefault();
          /* walked from a thumbnail, the focus goes with the slide */
          var fromFilm=!!(e.target.closest&&e.target.closest('.film-list'));
          cur=nn;activePane=-1;selAnnot=null;selSet=[];refreshNav();
          if(fromFilm) filmFocusCur();
        }
      }
      /* in a logbook Ctrl+Home and Ctrl+End are the start and end of its
         words */
      else if((e.ctrlKey||e.metaKey)&&!e.altKey&&!e.shiftKey&&isLogbook()
              &&(e.key==='Home'||e.key==='End')){
        e.preventDefault();lbGoEnd(e.key==='End');
      }
      /* ...and Home and End go to the first slide and the last, as in
         PowerPoint */
      else if(!e.ctrlKey&&!e.metaKey&&!e.altKey&&!e.shiftKey
              &&(e.key==='Home'||e.key==='End')
              &&!selSet.length&&selAnnot===null){
        var hn=pres.slides.length,hs=e.key==='Home'?1:-1;
        var he=e.key==='Home'?0:hn-1;
        while(he>=0&&he<hn&&typeof pzStepOK==='function'&&!pzStepOK(he))
          he+=hs;
        if(he>=0&&he<hn&&he!==cur){
          e.preventDefault();
          cur=he;activePane=-1;selAnnot=null;selSet=[];refreshNav();
        }
      }
      /* ...and the keys you chose walk the parts, where the talk has them
         (57c-sheets.js): Left and Right, or Shift with them, and Shift with
         them wherever the slides run across */
      else if(typeof partKeyJump==='function'
              &&partKeyJump(e,typeof svAcross==='function'&&svAcross())){}
      /* across, Left and Right walk the slides as Up and Down do */
      else if(typeof svArrowStep==='function'&&svArrowStep(e)){
        var na=cur+svArrowStep(e);
        if(na>=0&&na<pres.slides.length
           &&(typeof pzStepOK!=='function'||pzStepOK(na))){
          e.preventDefault();
          cur=na;activePane=-1;selAnnot=null;selSet=[];refreshNav();
        }
      }
      /* Z spotlights whatever the pointer is over. Alt+click does the same
         with the mouse alone; this is the version you can use from a
         lectern with a clicker in one hand. */
      /* With a text tool in hand a typed character begins the box: it is
         put down in the middle of the slide and the key is its first
         letter. Space is left alone, being the press of a focused button. */
      else if(tool==='text'&&!e.ctrlKey&&!e.metaKey&&!e.altKey
              &&e.key.length===1&&e.key!==' '){
        toolPutDown();
      }
      /* ...and so does one typed over the page's menu, none of its flyouts
         open: the box goes where the press was */
      else if($('#canvas-menu [data-types]')
              &&!$('#canvas-menu .cm-fly:not([hidden])')
              &&!e.ctrlKey&&!e.metaKey&&!e.altKey
              &&e.key.length===1&&e.key!==' '){
        var tb=$('#canvas-menu [data-types]'); if(tb) tb.click();
      }
      /* With any other tool in hand a letter switches none of the view's
         marks. B still puts the guide box down. */
      else if(tool!=='select'&&tool!=='guide'&&!e.ctrlKey&&!e.metaKey
              &&/^[a-z]$/i.test(e.key)){}
      /* R rulers, G grid: plain keys, so Ctrl+G still groups. H and B join
         them for the guides you drew yourself: H shows or hides them
         (Photoshop's Ctrl+H, without the Ctrl this row does not use), B
         arms the Box. Each drives the real button rather than calling the
         handler, so the key and the ribbon can never disagree about what
         the toggle now says. A button this kind of file has put away
         takes its key with it (kindDoor): a board has no page to rule,
         and its rulers would be drawn on a page that is not there. */
      else if(!e.ctrlKey&&!e.metaKey&&(e.key==='r'||e.key==='R')){
        e.preventDefault();
        var rb=kindDoor('#vw-rulers'); if(rb) rb.click();
      }
      else if(!e.ctrlKey&&!e.metaKey&&(e.key==='g'||e.key==='G')){
        e.preventDefault();
        var gb=kindDoor('#vw-grid'); if(gb) gb.click();
      }
      else if(!e.ctrlKey&&!e.metaKey&&(e.key==='h'||e.key==='H')){
        e.preventDefault();
        var hb=kindDoor('#vw-guides'); if(hb) hb.click();
      }
      else if(!e.ctrlKey&&!e.metaKey&&(e.key==='b'||e.key==='B')){
        e.preventDefault();
        var bb=kindDoor('#vw-guidebox');
        /* the button can be hidden by the fit ladder or by the customiser,
           and a shortcut must not go with it */
        if(!bb){}
        else if(!bb.hidden) bb.click();
        else setTool(tool==='guide'?'select':'guide');
      }
      /* L locks them: shown, still snapping, out of reach of a stray drag.
         No ribbon tile of its own (the canvas menu has the row), so this
         calls the handler */
      else if(!e.ctrlKey&&!e.metaKey&&(e.key==='l'||e.key==='L')){
        e.preventDefault();
        if(kindDoor('#vw-guides')) toggleGuideLock();
      }
      /* page zoom from the keyboard, mirroring the -/Fit/+ buttons */
      else if(!e.ctrlKey&&!e.metaKey
              &&(e.key==='+'||e.key==='='||e.key==='-'||e.key==='0')){
        var zb=$(e.key==='-'?'#zoom-out'
          :e.key==='0'?'#zoom-val':'#zoom-in');
        if(zb){e.preventDefault();zb.click();}
      }
    }
    else if(mode==='view'){
      /* the laser, the magnifier and the black screen (P, M, B), and Escape
         puts them down before it does anything else */
      if(typeof talkToolKey==='function'&&talkToolKey(e)){
        e.preventDefault();return;}
      /* Z spotlights whatever the pointer is over. Alt+click does the same
         with the mouse alone; this is the version you can use from a
         lectern with a clicker in one hand. It must not sit inside the
         edit-mode block guarded by mode==='view', where it could never
         fire. */
      if(!e.ctrlKey&&!e.metaKey&&!e.altKey&&(e.key==='z'||e.key==='Z')){
        e.preventDefault();
        if(spotEl) closeSpot(); else spotlight(spotUnder());
        return;
      }
      /* Find a slide, mid-talk. "/" is the type-to-search key everywhere
         else on a keyboard, and the map it opens already exists, so this is
         a shortcut, not a second piece of navigation. */
      if(!e.ctrlKey&&!e.metaKey&&!e.altKey
         &&(e.key==='l'||e.key==='L')){
        var late=$('#deck-late');
        if(late){e.preventDefault();late.click();}
        return;
      }
      if(e.key==='/'||((e.ctrlKey||e.metaKey)&&(e.key==='f'||e.key==='F'))){
        e.preventDefault();
        openOverview();
        var fi=$('#ovw-find'); if(fi) fi.focus();
        return;
      }
      /* The talk's own keys. In front of a room the panel is the slow way
         to reach either of these, so both are one key, and they are only
         bound in view mode, where nothing else claims them. */
      if(!e.ctrlKey&&!e.metaKey&&!e.altKey
         &&(e.key==='a'||e.key==='A')){
        e.preventDefault();
        if(window.SemDeckTalk) window.SemDeckTalk.builds(!talkNoBuilds);
        return;
      }
      if(!e.ctrlKey&&!e.metaKey&&!e.altKey
         &&(e.key==='t'||e.key==='T')){
        var tb=$('#talkbtn');
        if(tb){e.preventDefault();tb.click();}
        return;
      }
      if(!e.ctrlKey&&!e.metaKey&&!e.altKey
         &&(e.key==='+'||e.key==='='||e.key==='-'||e.key==='0')){
        e.preventDefault();
        if(window.SemDeckTalk)
          window.SemDeckTalk.zoom(e.key==='-'?1/1.12:e.key==='0'?0:1.12);
        return;
      }
      /* the space bar on a focused clip is play/pause, not next */
      if(tag==='video'||tag==='audio') return;
      /* in a talk with parts, where you asked for it, Left and Right go to
         the part before or after and Up and Down step the slides;
         Shift+Up and Shift+Down fall through to the code trail below, and
         PageUp, PageDown and Space are untouched. Or Shift with Left and
         Right, and every bare arrow is as it was. */
      var pj=(typeof partKeyDir==='function')?partKeyDir(e,false):0;
      var pk=!e.ctrlKey&&!e.metaKey&&!e.altKey&&!e.shiftKey
        &&typeof partKeysArrows==='function'&&partKeysArrows();
      /* Home and End, the first and last slide shown, as in PowerPoint's
         show */
      var shownHE=(e.key==='Home'||e.key==='End')?shownSlides():null;
      if(pj){e.preventDefault();partJump(pj);}
      else if(shownHE&&shownHE.length){
        e.preventDefault();
        goFresh(e.key==='Home'?shownHE[0]:shownHE[shownHE.length-1]);
      }
      else if(pk&&e.key==='ArrowDown'){e.preventDefault();advance();}
      else if(pk&&e.key==='ArrowUp'){e.preventDefault();backStep();}
      else if(e.key==='ArrowRight'||e.key==='PageDown'
         ||(e.key===' '&&tag!=='button')){e.preventDefault();advance();}
      else if(e.key==='ArrowLeft'||e.key==='PageUp'
         ||e.key==='Backspace'){
        e.preventDefault();backStep();}
      else if(e.key==='Enter'&&!/^(button|a|summary)$/.test(tag)){
        e.preventDefault();advance();}
      /* Down and Up read the code under the slide. With none there they
         step, as in PowerPoint's show. (A slide zoomed to one thing is
         bigger than the screen too, and is not scrolled.) */
      else if((e.key==='ArrowDown'||e.key==='ArrowUp')
         &&!stage.querySelector('.vtrace')){
        e.preventDefault();
        if(e.key==='ArrowDown') advance(); else backStep();
      }
      else if(e.key==='ArrowDown'){
        e.preventDefault();
        if((stage.scrollTop||0)<60&&stage.querySelector('.vtrace'))
          scrollToTrace();
        else stage.scrollBy({top:stage.clientHeight*0.7,
          behavior:'smooth'});
      }
      else if(e.key==='ArrowUp'){
        e.preventDefault();
        if((stage.scrollTop||0)<=stage.clientHeight*0.8) scrollToSlide();
        else stage.scrollBy({top:-stage.clientHeight*0.7,
          behavior:'smooth'});
      }
    }
    /* F5 — the PowerPoint convention — presents from the current slide
       in either editing view (it shadows the browser's refresh only
       while the editor is open, a deliberate trade) */
    /* F5 plays from the first slide and Shift+F5 from this one, as in
       PowerPoint and in a saved web page */
    if(e.key==='F5'&&(mode==='edit'||mode==='create')){
      var pl=$(e.shiftKey?'#dc-play':'#pl-start');
      if(pl){e.preventDefault();pl.click();}
    }
    /* ...and in the show it must not reload the page the room is looking
       at */
    else if(e.key==='F5'&&!e.ctrlKey&&!e.metaKey) e.preventDefault();
  });
  /* the arrow comes up: the nudge's one undo entry lands now rather than
     300 ms later (a no-op when no nudge is pending) */
  document.addEventListener('keyup',function(e){
    if(e.key&&e.key.indexOf('Arrow')===0) nudgeSettle();
  });
  /* every deck shortcut is advertised in its button's tooltip, exactly
     like the document ribbon's (the data-kbd chip in app.js) */
  [['#dc-play','Shift+F5'],['#dc-undo','Ctrl+Z'],['#dc-redo','Ctrl+Y'],
   ['#dc-save','Ctrl+S'],['#fmt-dup','Ctrl+D'],
   ['#zoom-in','+'],['#zoom-out','-'],['#zoom-val','0'],
   ['#deck-late','L']]
    .forEach(function(p){
      var el=$(p[0]); if(el) el.dataset.kbd=p[1];});

  /* ---------- create mode: click a card in any open tab to place it */
  document.addEventListener('click',function(e){
    if(deckEl.hidden||mode!=='create') return;
    var t=e.target;
    if(!t||!t.closest) return;
    if(deckEl.contains(t)) return;
    if(t.closest('.apptop,.opendlg,.welcome')) return;
    var shellEl=t.closest('.nbshell');
    if(!shellEl) return;
    var card=t.closest('.card');
    if(!card) return;
    if(t.closest('.codetoggle,.depchip,a,.figzoom')) return;
    var s=pres.slides[cur];
    if(!s){pres.slides.push(emptySlide());cur=pres.slides.length-1;
      s=pres.slides[cur];}
    if(s.layout==='title'){
      e.preventDefault();e.stopPropagation();
      toast('This is a title slide. Pick another layout to add notebook '
        +'outputs');
      return;
    }
    /* a Plot-trace tab's cards are clones — resolve to the real notebook */
    var ref=nsKey(shellEl.dataset.src||shellEl.dataset.nb,
      card.dataset.anchor);
    if(slideCells(s).some(function(c){
      return c.a.ref&&refCell(c.a.ref)===ref;})){
      e.preventDefault();e.stopPropagation();
      toast('That output is already on this slide');
      card.classList.add('target-flash');
      setTimeout(function(){card.classList.remove('target-flash');},700);
      return;
    }
    /* placement: an armed frame wins; with none armed the card takes the
       first empty frame in reading order. Poster templates ship full of
       placeholder frames, and demanding a selection before every click
       would make "Swap to notebooks" feel broken. In create mode clicking
       a card is the intent to place it, so successive clicks fill
       successive slots. A slide with no frames at all still creates
       one. */
    var target=annotByIdx(s,activePane);
    if(!target||target.k!=='cell'||target.ref){
      if(slideCells(s).length===0){
        s.annots=s.annots||[];
        /* the same rect a blank slide used to be born with, so clicking a
           card onto an empty slide lands where it always did now that
           emptySlide leaves the page bare */
        s.annots.push(fullFrame(null));
        target=annotByIdx(s,s.annots.length-1);
      } else {
        var best=null;
        (s.annots||[]).forEach(function(a){
          if(a.k!=='cell'||a.ref) return;
          if(!best||a.y<best.y-0.5
             ||(Math.abs(a.y-best.y)<=0.5&&a.x<best.x)) best=a;
        });
        if(best) target=best;
        else {
          toast('Every frame is full. Select a frame to replace');
          return;
        }
      }
    }
    e.preventDefault();e.stopPropagation();
    target.ref=refHere(ref);
    /* keep the pixels now, while the notebook is definitely open: this
       click is the only moment we can be sure of that */
    if(typeof embedIfAbsent==='function') embedIfAbsent(target);
    activePane=-1;   /* disarm: adding again needs a fresh frame selection */
    markDirty();refresh();
    if(typeof figPlacedOld==='function') figPlacedOld(target);
    card.classList.add('target-flash');
    setTimeout(function(){card.classList.remove('target-flash');},700);
  },true);

  /* ---------- create mode: slide + presentation operations ---------- */
  var filmAdd=$('#film-add');
  if(filmAdd) filmAdd.addEventListener('click',newVersion);
  /* each add has a ▾ beside it: the layouts, and the section's settings */
  var filmAddCaret=$('#film-add-caret'),filmSecCaret=$('#film-sec-caret');
  if(filmAddCaret) filmAddCaret.addEventListener('click',function(e){
    e.stopPropagation();var r=filmAddCaret.getBoundingClientRect();
    filmAddMenu({clientX:r.left,clientY:r.top});});
  if(filmSecCaret) filmSecCaret.addEventListener('click',function(e){
    e.stopPropagation();var r=filmSecCaret.getBoundingClientRect();
    filmSecOptsMenu({clientX:r.left,clientY:r.top});});
  /* the bar of picked slides, and the Versions button over the strip */
  var filmPickDup=$('#film-pick-dup'),filmPickDel=$('#film-pick-del'),
    filmPickClr=$('#film-pick-clear'),filmAltsBtn=$('#film-alts');
  if(filmPickDup) filmPickDup.addEventListener('click',function(){
    var pk=filmPickIdx(); if(pk.length) dupSlides(pk);});
  if(filmPickDel) filmPickDel.addEventListener('click',function(){
    var pk=filmPickIdx(); if(pk.length) delSlides(pk);});
  if(filmPickClr) filmPickClr.addEventListener('click',filmPickClear);
  if(filmAltsBtn) filmAltsBtn.addEventListener('click',function(){
    altAllSet(!Object.keys(altOpen).length);});
  /* ---- The slide column's own three controls ----
     Section, the display-mode chooser and the drag handle. All three are
     about the strip, so all three live on it rather than in a ribbon that
     has no room and cannot see what it is acting on. */
  (function(){
    var sec=$('#film-sec');
    if(sec) sec.addEventListener('click',function(){
      /* a part's sections are made in the part */
      var pid=(typeof partOfSlide==='function')?partOfSlide(pres.slides[cur]):'';
      if(pid){toast(partSays(pid),7000);return;}
      /* One gesture, one entry. If creating pushed an entry and the rename
         pushed another, the first Ctrl+Z would only rename it back to "New
         section", a name you never chose. The creation is quiet; the name
         you give it is the entry, an empty name commits the creation as its
         own, and Cancel puts back the last step, from before it. */
      newSection(cur,'New section',true);
      /* the name is the point of a section, so ask for it straight away
         rather than leaving "New section" sitting there */
      var runs=sectionRuns(),i;
      for(i=0;i<runs.length;i++)
        if(runs[i].at<=cur&&cur<runs[i].at+runs[i].n&&runs[i].id)
          {renameSection(runs[i].id,function(named,cancelled){
            if(cancelled) histRestore(histSnap);
            else if(!named) markDirty();},'Add');break;}
    });
    var btn=$('#film-view-btn'),menu=$('#film-view-menu');
    function label(){
      var m=filmMode(),i;
      for(i=0;i<FILM_VIEWS.length;i++)
        if(FILM_VIEWS[i][0]===m) return FILM_VIEWS[i][1];
      return FILM_VIEWS[0][1];
    }
    /* (one word for both, beside the row's other buttons) */
    function syncFilmBtn(){
      if(btn) btn.innerHTML=(filmMode()==='both'?'Both':label())+' &#9662;';
    }
    function setFilmMode(m){
      /* the overview is a VIEW of the deck, not a mode of the strip: it
         opens and the strip keeps whatever it was showing */
      if(m==='overview'){openOverview();return;}
      if(m==='parts'){openParts();return;}
      filmView=m;
      lsSet(FILMKEY+SCOPE,m);
      syncFilmBtn();renderFilm();
    }
    if(btn&&menu){
      btn.addEventListener('click',function(e){
        e.stopPropagation();
        var open=menu.hidden;
        if(open){
          menu.innerHTML='';
          FILM_VIEWS.forEach(function(v){
            /* (in a project, what goes with this file is File control's) */
            if(v[0]==='parts'&&binderOn()) return;
            var b=document.createElement('button');
            b.className='dc-mi';
            b.textContent=v[1];
            b.setAttribute('aria-pressed',(filmMode()===v[0]).toString());
            b.addEventListener('click',function(ev){
              ev.stopPropagation();overlayHide(menu);setFilmMode(v[0]);});
            menu.appendChild(b);
          });
        }
        if(open){
          overlayShow(btn,menu);
          /* The column scrolls, so it would cut off a menu wider than
             itself: the menu stands over the page, under its button,
             inside the window and over the column's resize grip (z 130) */
          var br=btn.getBoundingClientRect();
          menu.style.position='fixed';menu.style.zIndex='140';
          menu.style.top=Math.round(br.bottom+6)+'px';
          menu.style.left=Math.round(Math.max(8,Math.min(br.left,
            window.innerWidth-menu.offsetWidth-8)))+'px';
        }
        else overlayHide(menu);
      });
      syncFilmBtn();
      window.SemDeckFilmBtn=syncFilmBtn;
    }
    /* the drag. --film-w (dockWSet) is the column's own and never --dc-w, which
       the document view's own margin also reads — overloading that one
       makes dragging the slide column shove the notebook sideways. */
    var h=$('#film-resize');
    var hPref=parseInt(lsGet(FILMHKEY),10);
    if(hPref>=FILM_H_MIN) deckEl.style.setProperty('--film-h',hPref+'px');
    /* along the bottom its top edge is dragged, and the row gets taller */
    function tall(px,done){
      var v=Math.max(FILM_H_MIN,Math.min(Math.round(innerHeight*.45),px));
      deckEl.style.setProperty('--film-h',v+'px');
      applyZoom();
      if(done){lsSet(FILMHKEY,String(v),true);renderFilm();}
    }
    function dragTall(e){
      var foot=$('#deck-create').getBoundingClientRect().bottom,px=0;
      h.classList.add('on');
      function mv(ev){px=foot-ev.clientY;tall(px);}
      function up(){
        h.classList.remove('on');
        document.removeEventListener('pointermove',mv);
        document.removeEventListener('pointerup',up);
        document.removeEventListener('pointercancel',up);
        if(px) tall(px,true);
      }
      document.addEventListener('pointermove',mv);
      document.addEventListener('pointerup',up);
      document.addEventListener('pointercancel',up);
    }
    if(h) h.addEventListener('pointerdown',function(e){
      e.preventDefault();
      if(filmFlat()){dragTall(e);return;}
      h.classList.add('on');
      try{h.setPointerCapture(e.pointerId);}catch(err){}
      /* the ceiling is read once, here: it is a share of the editor's
         width, and the window does not change size under a held handle */
      var hi=fitFilmMax();
      var w=0;
      /* While the handle is held the width goes straight onto the two
         things that show it, the column and the handle, and --film-w is
         written once, on the way out. A custom property on the deck is
         inherited by every element in the editor, so writing it on each
         pointermove would restyle all of them. `hi` is the --film-max the
         CSS clamps to, published by fitFilmMax just above, so the clamp here
         gives the width the rule would. */
      var col=$('#deck-create');
      function mv(ev){
        /* The live app rail shifts the editor right of x=0. */
        var rect=deckEl.getBoundingClientRect();
        var x=deckEl.classList.contains('film-right')
          ?rect.right-ev.clientX:ev.clientX-rect.left;
        w=Math.max(150,Math.min(hi,x));
        if(col) col.style.width=w+'px';
        if(deckEl.classList.contains('film-right')) h.style.right=w+'px';
        else h.style.left='calc(var(--deck-left) + '+w+'px - 3px)';
        /* the stage just lost or gained that width, so the page has to
           re-fit as you drag or the slide sits wrong until you let go */
        applyZoom();
      }
      function up(){
        h.classList.remove('on');
        document.removeEventListener('pointermove',mv);
        document.removeEventListener('pointerup',up);
        document.removeEventListener('pointercancel',up);
        window.removeEventListener('keydown',key,true);
        /* hand the width back to the stylesheet, in one write */
        if(col) col.style.width='';
        h.style.left='';h.style.right='';
        if(w) dockWSet(dockSide('film'),w);
        /* One re-render at the end: the thumbnails re-measure their type
           off the new width, and doing that on every pointermove would
           rebuild sixty <svg>s a second */
        if(w) renderFilm();
        /* ...and one run of the fit ladder, so the row settles on the rung
           its new width earns. #edit-tools' ResizeObserver re-fits it live
           as the column moves; this guarantees the final state, and
           re-publishes --film-max for the next drag */
        fitFilmMax();fitEditRibbon();
      }
      document.addEventListener('pointermove',mv);
      document.addEventListener('pointerup',up);
      /* a drag the browser takes away still ends: the inline width
         must not outlive it */
      document.addEventListener('pointercancel',up);
      /* ...and so does one a key interrupts. The inline width is the
         EDITOR's column: Esc with the handle still held put the builder
         up around it, and the builder's column stayed the strip's width
         until the button came up. Capture on window, so the drag is
         over before the deck's own key handlers change the mode. */
      function key(ev){
        if(!/^(Shift|Control|Alt|Meta)$/.test(ev.key)) up();
      }
      window.addEventListener('keydown',key,true);
    });
    /* The same drag, from the keyboard. A splitter with no role, no tab
       stop and no keys is a pointer-only control, and this one owns a width
       the whole editor is laid out around. The arrows are also the deck's
       own slide navigation, so the event stops here rather than walking up
       to the document listener, which would change slide. */
    if(h) h.addEventListener('keydown',function(e){
      var step=0;
      if(filmFlat()){
        if(e.key!=='ArrowUp'&&e.key!=='ArrowDown') return;
        e.preventDefault();e.stopPropagation();
        tall($('#deck-create').offsetHeight+(e.key==='ArrowUp'?16:-16),true);
        return;
      }
      if(e.key==='ArrowLeft') step=-24;
      else if(e.key==='ArrowRight') step=24;
      else return;
      e.preventDefault();e.stopPropagation();
      var hi=fitFilmMax();
      var el=$('#deck-create'); if(!el) return;
      var now=Math.round(el.getBoundingClientRect().width);
      var w=Math.max(150,Math.min(hi,now+step));
      dockWSet(dockSide('film'),w);
      applyZoom();renderFilm();fitFilmMax();fitEditRibbon();
    });
  })();
  /* (the picker's first render runs from the boot sequence) */
  /* title-slide text fields (panel); the slide canvas mirrors them */
  [['#ts-title','title'],['#ts-sub','sub']].forEach(function(p){
    var inp=$(p[0]); if(!inp) return;
    inp.addEventListener('input',function(){
      var s=pres.slides[cur];
      if(!s||s.layout!=='title') return;
      s[p[1]]=this.value;
      markDirty();renderFilm();
      if(mode==='edit') renderSlide();
    });
  });
  /* ---- File menu ---- */
  var fileBtn=$('#dc-file'), fileMenu=$('#dc-menu');
  function closeMenu(){overlayHide(fileMenu);}
  if(fileBtn){
    fileBtn.addEventListener('click',function(e){
      e.stopPropagation();
      if(fileMenu.hidden){
        if(typeof kindMenuWords==='function') kindMenuWords();
        /* floated (position:fixed) so fitQat's scroll floor can never
           cut the menu off at the bar's edge */
        overlayShow(fileBtn,fileMenu);floatMenu(fileBtn,fileMenu);
      } else overlayHide(fileMenu);
    });
  }
  function menuAction(id,fn){
    var b=$(id);
    if(b) b.addEventListener('click',function(){closeMenu();fn();});
  }
  /* ---- The App menu's rows live in File, in both views ----
     Theme, How to use, Support and where the open files are listed. app.js
     owns what each row does; a pick closes the menu it was in. The
     reader's File is app.js's, toggle and all (fileMenuBoot): it opens
     before this editor has loaded, and only its New rows and Open a
     presentation are this editor's (tabRowBoot, entry points of
     jvDeck). */
  if(fileMenu) $$('.dc-mi',fileMenu).forEach(function(b){
    b.addEventListener('click',function(){overlayHide(fileMenu);});
  });
  menuAction('#mi-new',newPresentation);
  menuAction('#mi-newlog',newLogbook);
  menuAction('#mi-newstar',newStarboard);
  menuAction('#mi-newnotes',newNotes);
  menuAction('#mi-docx',function(){lbDocxExport();});
  menuAction('#mi-tex',function(){lbTexExport();});
  /* One rename, reached from the File menu and from the name in the top
     bar. #pres-name lives in .dc-controls, a block that is display:none
     the whole time you are editing, so it cannot be focused; renaming
     must not rely on un-hiding it. */
  /* a project's file is renamed as File control renames it; the project
     has a row of its own */
  menuAction('#mi-rename',function(){
    var bn=typeof projOn==='function'?projOn():'';
    if(bn&&binderHas(bn,pres.name)) projRename(bn,'d:'+pres.name);
    else startQatRename();
  });
  /* the copy is what comes next, so it is the one on screen */
  menuAction('#mi-dup',function(){
    flushTextEdits();
    var bn=fileOwnProject(pres.name),made=fileDuplicate(pres.name);
    if(!made) return;
    if(bn) projGoTo(bn,made); else choosePresentation(made);
  });
  menuAction('#mi-projname',function(){
    var bn=binderOn();
    if(bn&&window.SemApp.deckFolderRename)
      window.SemApp.deckFolderRename(bn,function(){
        if($('#deck-folder')) folderPageDraw();});
  });
  var qatName=$('#qat-name');
  if(qatName) qatName.addEventListener('click',startQatRename);
  /* no Auto-build rows: they would replace pres.slides wholesale, losing
     the deck you had made, which is what File > New presentation already
     does from a clean start (autoSlides is still what defaultPres is built
     from). */
  /* the numbers toggle is a function, called by the one button that
     remains: Design > Page furniture > Numbers */
  function toggleSlideNums(){
    if(pres.showNums){delete pres.showNums;} else {pres.showNums=1;}
    markDirty();refresh();
    toast('Page numbers '+(pres.showNums?'on':'off'));
  }
  /* trim marks are for printing a poster, so the row is for a deck with a
     poster page in it */
  function updateCropLabel(){
    var b=$('#mi-crop');
    if(!b) return;
    b.textContent='Crop marks: '+(pres.cropMarks?'on':'off');
    b.hidden=!pres.cropMarks&&!(pres.slides||[]).some(function(s){
      return pageOf(s).poster;});
  }
  menuAction('#mi-crop',function(){
    if(pres.cropMarks){delete pres.cropMarks;} else {pres.cropMarks=1;}
    updateCropLabel();markDirty();
    toast(pres.cropMarks
      ?'Crop marks added, '+BLEED_MM+' mm outside the page'
      :'Crop marks off');
  });
  /* one guarded lookup for the three listeners */
  var presName=$('#pres-name');
  if(presName) presName.addEventListener('input',function(){
    /* Nothing happens per keystroke. Setting pres.name and lsDel of the old
       draft on every letter would walk through each prefix when renaming
       "talk" to "talk2", deleting the draft under each one and leaving
       half-named ghosts in the rail. Renaming is a single committed
       action; see renamePresentation. */
  });
  if(presName) presName.addEventListener('keydown',function(e){
    if(e.key==='Enter'||e.key==='Escape'||fileKey(e)) this.blur();
    keysHeld(e);
  });
  if(presName) presName.addEventListener('blur',function(){
    this.hidden=true;
    var lbl=$('#pres-current');
    if(lbl) lbl.hidden=false;
    if(this.value.trim()) renamePresentation(this.value.trim());
    renderPresRow();
  });

  /* ---- Watermark, header and footer, edited in one small form each ----
     The model carries size, colour, alignment, "not on the first slide",
     and the watermark's opacity and angle, all read by paintFurniture. The
     form is askText's `rows`; the ribbon button stays the on/off readout,
     and "Turn it off" is the form's third button (an empty text turns it
     off too). Sizes are asked in points, the editor's unit everywhere
     else, and stored as the percent of page height the painter reads. */
  /* pt per percent of the page's height, as the tooltips read it (sizePt:
     the page's own) */
  function FURN_PT(){return sizePt(1);}
  function furnEdit(key,label,hint,dflt,help){
    var cur_=pres[key]||{};
    var lines=String(hint).split('\n');
    var isW=(key==='wmark');
    var on=!!String(cur_.text||'').trim();
    var curCol=cur_.color?tokVal(cur_.color):'';
    var rows=[
      {k:'text',label:'Words',value:cur_.text||dflt||'',placeholder:dflt||'',
       note:lines.slice(1).join(' ')},
      {k:'pt',label:'Size',type:'number',
       value:Math.round((cur_.size==null?(isW?12:2):cur_.size)*FURN_PT()),
       min:4,max:isW?400:60,step:1,unit:'pt'}];
    if(isW){
      rows.push({k:'op',label:'Opacity',type:'range',
        value:cur_.op==null?0.12:cur_.op,min:0.03,max:0.6,step:0.01,pct:true});
      rows.push({k:'rot',label:'Angle',type:'number',
        value:cur_.rot==null?-28:cur_.rot,min:-90,max:90,step:1,
        unit:'\u00b0'});
    } else {
      rows.push({k:'align',label:'Aligned',type:'select',
        value:cur_.align||'left',
        options:[['left','Left'],['center','Centre'],['right','Right']]});
    }
    rows.push({k:'color',label:'Colour',type:'color',value:curCol,clear:true});
    if(!isW) rows.push({k:'skipFirst',label:'Not on the first slide',
      type:'check',value:!!cur_.skipFirst});
    askText({title:label,what:lines[0],rows:rows,help:help,
      ok:on?'Change':'Add',alt:on?'Turn off':''},
    function(v,why){
      if(why==='alt'||(v&&!String(v.text||'').trim())){
        if(!on) return;   /* nothing was there to remove */
        delete pres[key];
        markDirty();refresh();syncFurnBtns();
        toast(label+' removed');
        return;
      }
      if(v===null) return;
      var o2=pres[key]=pres[key]||{};
      o2.text=String(v.text).trim();
      if(v.pt!=null&&v.pt>0) o2.size=Math.round(v.pt/FURN_PT()*100)/100;
      else if(o2.size==null) o2.size=isW?12:2;
      if(isW){
        if(v.op!=null) o2.op=v.op; else if(o2.op==null) o2.op=0.12;
        if(v.rot!=null) o2.rot=v.rot;
      } else {
        if(v.align&&v.align!=='left') o2.align=v.align; else delete o2.align;
        if(v.skipFirst) o2.skipFirst=1; else delete o2.skipFirst;
      }
      /* a token colour (@ink) is kept when the swatch was left alone */
      if(!v.color) delete o2.color;
      else if(v.color.toLowerCase()!==String(curCol).toLowerCase())
        o2.color=v.color;
      markDirty();refresh();syncFurnBtns();
      toast(label+' set');
    });
  }
  function syncFurnBtns(){
    [['#dc-wmark','wmark'],['#dc-head','head'],['#dc-foot','foot']]
      .forEach(function(p2){
        var b=$(p2[0]); if(!b) return;
        var fv=pres[p2[1]],on=!!(fv&&(String(fv.text||'').trim()
          ||(fv.even&&String(fv.even.text||'').trim())
          ||(fv.skipFirst&&fv.first&&String(fv.first.text||'').trim())));
        b.setAttribute('aria-pressed',on?'true':'false');
      });
    var nb=$('#dc-nums');
    if(nb) nb.setAttribute('aria-pressed',pres.showNums?'true':'false');
    var lb=$('#dc-pzlabel');
    if(lb) lb.setAttribute('aria-pressed',
      (typeof pzMark==='function'&&pzMark().at)?'true':'false');
  }
  var wmB=$('#dc-wmark');
  if(wmB) wmB.addEventListener('click',function(){
    furnEdit('wmark','Watermark','Leave empty for no watermark.','');
  });
  /* the codes stay in sight under the field, each with what it writes; the
     rest ({sn}, {date:long}) are in the dialog's "?" */
  var FURN_NOTE='\n{name} is the name, {date} the date, {n} the slide '
    +'number, {N} the number of slides, {sec} the section. Leave it empty '
    +'to remove it.';
  var FURN_HELP='{name} the presentation\u2019s name\n{date} today\u2019s '
    +'date ({date:long} writes it out; type a date to keep it fixed)\n'
    +'{n} this page, {N} the number of pages\n{sn} / {sN} the page and '
    +'page count within the section\n{sec} the section\u2019s name\n\n'
    +'Leave the words empty to remove the line.';
  var hdB=$('#dc-head');
  if(hdB) hdB.addEventListener('click',function(){
    furnEdit('head','Header',FURN_NOTE,'{name}',FURN_HELP);
  });
  var ftB=$('#dc-foot');
  if(ftB) ftB.addEventListener('click',function(){
    furnEdit('foot','Footer',FURN_NOTE,'{n} / {N}',FURN_HELP);
  });
  var numB=$('#dc-nums');
  if(numB) numB.addEventListener('click',function(){
    toggleSlideNums();
    syncFurnBtns();
  });
  /* the presentation's name in a corner, the corner the dialog last had
     (bottom left first) */
  var pzlB=$('#dc-pzlabel');
  if(pzlB) pzlB.addEventListener('click',function(){
    if(!pres) return;
    var la=$('#pz-label-at'),on=!pzMark().at;
    pzMarkSet({at:on?((la&&la.value)||'bl'):''});
    syncFurnBtns();
    toast(on?'Each slide shows the name of its presentation'
      :'Presentation names removed from the slides',4000);
  });
