/* 57-parts.js: one talk made of parts, where a section shows another
   presentation. Part of the deck editor's single IIFE (see 00-page.js);
   it does not parse on its own. */
  /* ---- Parts: one talk made of other presentations ----
     This works like Overleaf's \input{methods}: methods.tex is written on
     its own, and the main document shows it where that line is. Here a
     section is the line. It names another presentation (a part) and its
     slides are that presentation's slides. The Parts view (the strip's
     view menu, File, or search "parts") shows the talk as its parts in
     order, and adds, makes, updates, unlinks and reorders them.

     1. The slides are copies kept up to date, not references resolved
        while drawing. Everything that reads a deck (the strip, the talk,
        PDF, .pptx, the standalone page, the saved file, the Python API)
        reads pres.slides and nothing else, so all of it works on a talk
        made of parts unchanged. A talk whose part cannot be found
        (another computer, a deleted deck) still has every slide, as last
        copied.
     2. The link is on the section: sections[id].link = {deck, sig, at}. A
        copied slide carries `lk` (the section it came with), which tells
        the part's slides from any of the talk's own that were put in its
        section. Every copied object is locked, and `lkLock` records that
        the link locked it and what lock it had before, so Unlink gives
        back exactly the locks the part had.
     3. Brought up to date when the talk opens, or its window is come back
        to after the part changed in another one (partsBack), slide by
        slide, if the part changed since it was copied: `sig` keeps a mark
        of each slide as it was copied (57a-part-changes.js). What was
        changed here (a slide hidden for this talk, its notes) is never
        overwritten, and what is on the slide still comes from the part.
        Where both changed the same thing the Parts view says so, and Update
        takes the part's.
     4. A part is edited in its own presentation. Edit opens it; while it
        is open the corner says which talk it is part of, one click back,
        and going back brings the talk up to date.
     5. It is called a live copy, and its unlink is "Embed". A part is a
        copy here kept up to date from its own file, so it wears the update
        arrows and the words "live copy". Embed makes its slides the talk's
        own from then on. Making one live or embedding it asks first, in
        the editor's own dialog, saying what changes and that Ctrl+Z undoes
        it (partAddAsk, partEmbedAsk).
     6. A part is called linked, and is read only until you say otherwise.
        Its slide wears a tab on its top edge naming where it is from
        (partShield), and a cover over it that answers a click with two
        choices. Enable edits here sets link.edit: the slides are unlocked,
        and every write of this deck's draft writes them back into the
        linked presentation too (partsWriteBack), which is then owed to its
        own home as any closed deck is. Make a copy here is Embed. New
        presentation on Add is a new section of this one, not a
        presentation of its own linked in (partNewHere). */
  /* session only: what the last look at each part found, by section
     (partFollow) */
  var partState={},partsDoneFor=null;
  /* Session only too, for a part edited here: the marks of its slides when
     they were last written back ({of, sig, text}: the file they are in, as
     it is open, the marks and the text the part's file was given), which
     Undo does not put back as it does the link's own `sig`; and how each of
     them stood in the part, for one deleted here that Undo brings back. */
  var partWrote={},partStood={};
  function partLink(id){
    var d=id&&pres&&pres.sections&&pres.sections[id];
    return (d&&d.link&&typeof d.link.deck==='string'&&d.link.deck)
      ?d.link:null;
  }
  /* the section a slide came in with, while it is still one of the part's */
  function partOfSlide(s){
    return (s&&s.lk&&s.sec===s.lk&&partLink(s.lk))?s.lk:'';
  }
  function partIds(){
    return sectionRuns().filter(function(r){return r.id&&partLink(r.id);})
      .map(function(r){return r.id;});
  }
  /* A part's clone sets are its own. Clone-set ids are 'c1', 'c2' in every
     deck (nextCmpId), so without separation a linked presentation's c1
     would join the talk's c1: an edit to the talk's logo would be pushed
     into the part's locked slides, and the part's master would draw the
     talk's logo. A part's sets come in under the part's own ids
     ("<section>~c1") with their definitions (partCmps), and go back bare
     (partWriteBack). Comparisons read the bare id. */
  function partCmpId(id,c){return id+'~'+c;}
  function partCmpOwn(id,c){
    var p=id+'~';
    return (typeof c==='string'&&c.indexOf(p)===0)?c.slice(p.length):'';
  }
  function partMastBody(m){
    var o={};
    Object.keys(m||{}).forEach(function(k){
      if(k!=='name'&&k!=='lk') o[k]=m[k];});
    return o;
  }
  /* the presentation a part names -- never the talk itself, and never a
     custom view, which has no slides to show */
  function partSource(name){
    if(!name||(pres&&pres.name===name)) return null;
    var p=presentationByName(name);
    return (p&&!isViewPres(p)&&p.kind!=='notes'&&Array.isArray(p.slides))?p:null;
  }
  function partLinksOf(p){
    var out=[],m=(p&&p.sections)||{};
    Object.keys(m).forEach(function(k){
      var l=m[k]&&m[k].link;
      if(l&&l.deck&&out.indexOf(l.deck)<0) out.push(l.deck);
    });
    return out;
  }
  /* does deck `from` show `target`, through any chain of parts? A talk
     that showed itself would copy itself into itself on every open. */
  function partReaches(from,target,seen){
    seen=seen||{};
    if(from===target) return true;
    if(seen[from]) return false;
    seen[from]=1;
    var p=(pres&&pres.name===from)?pres:presentationByName(from);
    return partLinksOf(p).some(function(n){
      return partReaches(n,target,seen);});
  }
  function partLockAnnot(a){
    if(!a||a.lkLock||lockMode(a)==='all') return;
    a.lkLock=lockMode(a)==='pos'?'pos':1;
    a.lock=1;
  }
  function partUnlockAnnot(a){
    if(!a||!a.lkLock) return;
    if(a.lkLock===1||a.lkLock==='1') delete a.lock; else a.lock=a.lkLock;
    delete a.lkLock;
  }
  /* a part's slide is the file's own from now on (`d`, the file it is in:
     this one) */
  function partFree(s,d){
    if(!s) return;
    if(s.lk) cpsCome(s,cpsColOf(d||pres,s),d||pres);
    delete s.lk;
    (s.annots||[]).forEach(partUnlockAnnot);
  }
  /* the part's slides as this talk shows them: in section `id`, marked
     as the part's, every object locked. The part's own sections do not
     come across -- the part is one section here -- so an arrival a slide
     took from its section there is written onto the slide. Its named
     versions (cuts) are the part's and mean nothing here. A live link is a
     copy of what it shows, and a named value is what it says there, so the
     part follows it; where the slides are edited here the names stay, for
     they go back with them (partWriteBack). */
  function partCopies(src,id){
    var secs=src.sections||{},figs=liveNames(src,src.slides||[]);
    var out=(src.slides||[]).map(function(s0){
      var s=deep(s0),d=s.sec&&secs[s.sec];
      if(typeof s.trans!=='string'&&d&&typeof d.trans==='string')
        s.trans=d.trans;
      s.sec=id;s.lk=id;
      delete s.cuts;
      (s.annots||[]).forEach(function(a){
        partLockAnnot(a);
        if(a&&typeof a.cmp==='string') a.cmp=partCmpId(id,a.cmp);
      });
      liveLeft([s],figs);
      return s;
    });
    if(src.vals&&!partEditable(id)) valFlat(out,src.vals);
    return out;
  }
  /* a master a part's slide wears comes with it -- master ids are 'm1',
     'm2' in every deck, so it is matched by what it looks like, to those
     brought in before it and not to the talk's own (changing that one would
     change the part's slides). One brought in is marked, and goes when
     nothing wears it any more */
  function partMasters(copies,srcMasters,pid){
    var sm=srcMasters||{},made={};
    copies.forEach(function(s){
      if(!s.mast) return;
      var pm=sm[s.mast];
      if(!pm){delete s.mast;return;}
      if(made[s.mast]){s.mast=made[s.mast];return;}
      /* under the part's own set id, so it is matched (and drawn) as the
         part's, never as the talk's set of the same number */
      var pr=deep(pm);
      if(pid) mastSets(pr,function(c){return partCmpId(pid,c);});
      var mm=mastStore(),body=JSON.stringify(partMastBody(pr)),id=null;
      Object.keys(mm).forEach(function(k){
        if(!id&&mm[k].lk&&JSON.stringify(partMastBody(mm[k]))===body) id=k;});
      if(!id){
        id=nextMastId();
        mm[id]=pr;
        mm[id].lk=1;
      }
      made[s.mast]=id;s.mast=id;
    });
  }
  /* the definitions of the sets a part's slides and masters wear, copied
     in under the part's ids and marked to go when nothing wears them
     (partMastersPrune) */
  function partCmps(pid,copies,src){
    var st=cmpStore(),from=(src&&src.components)||{},mm=mastStore();
    function take(c){
      var bare=partCmpOwn(pid,c);
      if(!bare||!from[bare]) return;
      st[c]=deep(from[bare]);st[c].lk=1;
    }
    copies.forEach(function(s){
      (s.annots||[]).forEach(function(a){if(a&&a.cmp) take(a.cmp);});
      var m=s.mast&&mm[s.mast];
      if(m&&m.cmp) take(m.cmp);
      if(m&&m.cmp2) take(m.cmp2);
    });
  }
  function partMastersPrune(){
    var cs=pres&&pres.components;
    if(cs){
      var used={};
      (pres.slides||[]).forEach(function(s){
        (s&&s.annots||[]).forEach(function(a){if(a&&a.cmp) used[a.cmp]=1;});});
      Object.keys(pres.masters||{}).forEach(function(k){
        var m=pres.masters[k];if(m&&m.cmp) used[m.cmp]=1;
        if(m&&m.cmp2) used[m.cmp2]=1;});
      Object.keys(cs).forEach(function(k){
        if(cs[k]&&cs[k].lk&&!used[k]) delete cs[k];});
    }
    var mm=pres&&pres.masters; if(!mm) return;
    var worn={};
    (pres.slides||[]).forEach(function(s){if(s&&s.mast) worn[s.mast]=1;});
    Object.keys(mm).forEach(function(k){
      if(mm[k]&&mm[k].lk&&!worn[k]) delete mm[k];});
  }
  /* The one rule normSections keeps for parts: a slide of the part's that
     has left its section (dragged out, merged up by a removed divider, or
     copied into another section) is the talk's own from then on */
  function partNorm(){
    (pres.slides||[]).forEach(function(s){
      if(!s) return;
      if(s.lk&&(s.sec!==s.lk||!partLink(s.lk))) partFree(s);
      /* a slide put into a part you edit here is the part's */
      else if(!s.lk&&s.sec&&partEditable(s.sec)) s.lk=s.sec;
    });
  }
  function partEditable(id){var l=partLink(id);return !!(l&&l.edit);}
  /* what a part holds now, against what was copied, changing nothing: the
     marks (partSigs) of its slides here (`me`: given, where they are known),
     in its file (`now`) and as the two last agreed (`was`). Two that are the
     same are no question, whatever the link says. */
  function partLook(id,me){
    var l=partLink(id); if(!l) return null;
    var out={deck:l.deck,why:''};
    if(pres.name===l.deck){out.why='self';return out;}
    var src=partSource(l.deck);
    if(!src){out.why=draftsLoaded?'missing':'waiting';return out;}
    if(partReaches(l.deck,pres.name)){out.why='cycle';return out;}
    out.src=src;
    out.fresh=partCopies(src,id);
    if(!out.fresh.length){out.why='empty';return out;}
    var mine=partSlides(id),same;
    out.now=partSigs(out.fresh,src.masters);
    out.me=me||partSigs(mine,pres.masters,true);
    out.was=partAgreed(id,out,mine);
    same=partSame(out.me,out.now);
    /* a talk made before a part's sets had the part's own ids takes them
       on, as an update, the next time it looks */
    var bare=mine.some(function(s){return (s.annots||[]).some(function(a){
      return a&&typeof a.cmp==='string'&&!partCmpOwn(id,a.cmp);});});
    out.srcChanged=bare||(!same&&!partSame(out.now,out.was));
    out.hereChanged=!same&&!!l.sig&&!partSame(out.me,out.was);
    return out;
  }
  function partSlides(id){
    return (pres.slides||[]).filter(function(s){return s&&s.lk===id;});}
  /* the part's slides out, its fresh ones in -- where its first one was,
     so slides of the talk's own put in its section stay where they are.
     `mix` (partMix): only what changed in its file comes in, and the rest is
     as it is here */
  function partApply(id,look,mix){
    var sl=pres.slides,at=-1,i,on=sl[cur],mine=partSlides(id),
      put=mix?partPut(mix,mine,look.fresh):look.fresh,come,
      /* where each of the slides here goes */
      to=mix?mine.map(function(s,j){
        return mix.put.findIndex(function(r){return r.a===j;});})
        :partTwins(look.now,look.me);
    for(i=sl.length-1;i>=0;i--)
      if(sl[i]&&sl[i].lk===id){sl.splice(i,1);at=i;}
    /* the talk's links to the part's objects come across to their fresh
       copies, or Update would drop every one */
    if(!mix) to.forEach(function(t,j){if(t>=0) partCarry(mine[j],put[t]);});
    come=put.filter(function(s){return look.fresh.indexOf(s)>=0;});
    if(at<0){
      for(i=0;i<sl.length;i++) if(sl[i]&&sl[i].sec===id){at=i;break;}
      if(at<0) at=sl.length;
    }
    partMasters(come,look.src.masters,id);
    partCmps(id,come,look.src);
    if(typeof kitCarryColours==='function')
      kitCarryColours((look.src.tokens&&look.src.tokens.c)||{},pres,put);
    partAlong(look.src,pres,put);
    var l=partLink(id);
    /* edited here, they come unlocked */
    if(l.edit) come.forEach(function(s){
      (s.annots||[]).forEach(partUnlockAnnot);});
    Array.prototype.splice.apply(sl,[at,0].concat(put));
    l.sig=partSigOf(mix?mix.was:look.now);l.at=Date.now();
    put.forEach(partAllow);
    delete partWrote[id];
    /* the slide on screen: one of the part's is its fresh copy, or what is
       in its place where the part has it no more */
    i=mine.indexOf(on);
    if(i>=0) on=put[to[i]];
    i=on?sl.indexOf(on):-1;
    cur=i>=0?i:Math.max(at,Math.min(cur,at+put.length-1));
  }
  /* The sources a part's slides cite, the values they name, the scripts
     their buttons run and the styles they wear, from the file `src` into
     `d`, either way. What is there under the same name or id stays: a part's
     objects are compared with what was copied (partSigs), so nothing about
     them changes for it. */
  function partAlong(src,d,slides){
    var objs=alongObjs(slides);
    alongMarks(src,d,JSON.stringify(slides,function(k,v){
      return k==='src'?undefined:v;}));
    alongPut(alongOf(src,objs),d,objs,true);
  }
  /* One part brought up to date with its file as `look` found it, and what
     Contents then says of it (partState). What was changed here stays, slide
     by slide, and `force` (Discard edits made here) takes all of its file.
     Where the two changed the same thing, the slides here are `held`: none
     is written to that file until something more is changed here
     (partWriteBack). True when something came in. */
  function partFollow(id,look,force){
    var st=partState[id]={deck:look.deck,why:look.why},mix=null,came;
    if(look.why) return false;
    if(!look.srcChanged&&!look.hereChanged){
      st.why='current';
      partAgree(id,partBoth(look.me,look.now));
      return false;
    }
    if(look.hereChanged&&look.srcChanged&&look.was&&!force)
      mix=partMix(look.was,look.me,look.now);
    st.why=force||!look.hereChanged?'updated'
      :look.srcChanged&&(!mix||mix.clash)?'both':'here';
    came=st.why==='updated'||!!(mix&&mix.came);
    if(came) partApply(id,look,mix);
    else if(look.was) partAgree(id,(mix||look).was);
    if(st.why==='both') st.held=partSig(partSlides(id),pres.masters,true);
    return came;
  }
  /* every part, looked at and brought up to date (`force`: for every one,
     or a function of its id). The names of those that something came in
     from. */
  function partsRefresh(force){
    var up=[];
    partIds().forEach(function(id){
      var look=partLook(id);
      if(partFollow(id,look,typeof force==='function'?force(id):force))
        up.push(look.deck);
    });
    if(up.length){normSections();partMastersPrune();}
    return up;
  }
  function partNames(list){
    return list.map(function(n){return '“'+n+'”';}).join(', ');
  }
  function partsTellUpdated(up){
    toast('Updated from '+partNames(up),6000);
  }
  /* loadPresentation's last step: a talk opens showing its parts as they
     are now. Not before the draft store has answered: a part kept only
     there would look missing, and a draft written for the talk now would
     be taken for the newest one and hide the real one. */
  function partsOnLoad(){
    partState={};partWrote={};partStood={};partMarks={};partsOwed=false;
    partLong.clear();
    if(!pres||!draftsLoaded) return false;
    partsDoneFor=pres;
    if(!pres.sections||!partLinksOf(pres).length) return false;
    var up=partsRefresh(false);
    /* (how each link stands is where undo starts from) */
    if(!up.length){histAdoptIds();return false;}
    markDirty(true);
    partsTellUpdated(up);
    return true;
  }
  /* ...and once it has, for the talk the page opened on */
  function partsAfterDrafts(){
    if(!pres||partsDoneFor===pres) return;
    partsDoneFor=pres;
    if(!pres.sections||!partLinksOf(pres).length) return;
    var up=partsRefresh(false);
    if(!up.length){histAdoptIds();return;}
    histReset();markDirty(true);
    if(typeof refresh==='function'&&!deckEl.hidden) refresh();
    partsTellUpdated(up);
  }
  /* What came in is a step Undo takes back. Where the slides are edited here
     undo starts again instead: a step back would put the older ones into
     their file. */
  function partsCame(up){
    if(!up.length) return;
    var mine=partIds().some(function(id){
      return partEditable(id)&&up.indexOf(partLink(id).deck)>=0;});
    markDirty(mine);
    if(mine) histReset();
    refresh();
  }
  /* ---- A linked file changed in another window ----
     It comes in when this window is come back to, all of it at once: taken
     as it is typed there, every pause would be a step here. Not in a show,
     where the talk is read only here, or under words being typed: the next
     time, then. */
  var partsOwed=false;
  function partsHeard(name){
    if(pres&&pres.name!==name&&partLinksOf(pres).indexOf(name)>=0)
      partsOwed=true;
  }
  function partsBack(){
    if(!partsOwed||!pres||deckEl.hidden||mode!=='edit'||roHere()
       ||liveEditors().length||$('#deck-parts')) return;
    partsOwed=false;
    flushDraftWrite();
    var up=partsRefresh(false);
    partsCame(up);
    if(up.length) partsTellUpdated(up);
  }
  /* ---- the verbs --------------------------------------------------------- */
  /* whether `name` can be a part of this talk, and if not, why not */
  function partRefusal(name){
    if(!name) return 'Choose a presentation';
    if(pres.name===name) return 'This is the presentation you are in';
    var p=presentationByName(name);
    if(!p) return '“'+name+'” cannot be found';
    if(isViewPres(p)) return 'A custom view has no slides';
    if(p.kind==='notes') return 'A notes page has no slides';
    if(/^a\d/.test(String(p.page||''))&&!pageOf().poster)
      return '“'+name+'” is a poster';
    if(partReaches(name,pres.name))
      return '“'+name+'” already links to this presentation';
    if(partLinksOf(pres).indexOf(name)>=0)
      return '“'+name+'” is already linked in';
    return '';
  }
  /* `name` becomes a part at the end of the talk, as its own section */
  function partAdd(name){
    var why=partRefusal(name); if(why) return why;
    var id=secId();
    secMap()[id]={name:name,link:{deck:name,sig:'',at:0}};
    var look=partLook(id);
    if(!look||look.why){
      delete pres.sections[id];
      return look&&look.why==='empty'
        ?'“'+name+'” has no slides yet'
        :'“'+name+'” cannot be linked in';
    }
    partApply(id,look);
    cur=pres.slides.length-look.fresh.length;
    partState[id]={deck:name,why:'current'};
    normSections();partMastersPrune();markDirty();refresh();
    return '';
  }
  function partUpdate(id){
    var look=partLook(id);
    if(!look||look.why) return false;
    partApply(id,look);
    partState[id]={deck:look.deck,why:'current'};
    normSections();partMastersPrune();markDirty();refresh();
    return true;
  }
  function partUnlink(id){
    var d=pres.sections&&pres.sections[id]; if(!d||!d.link) return;
    (pres.slides||[]).forEach(function(s){if(s&&s.lk===id) partFree(s);});
    delete d.link;
    delete partState[id];
    normSections();partMastersPrune();markDirty();refresh();
  }
  /* ---- Both ways ask first ---- */
  function partCount(n){return n+' slide'+(n===1?'':'s');}
  /* Embed: the part's slides the talk's own. `o` changes the words and
     the verb for the other doors that embed (the divider removed);
     then() after it is done */
  function partEmbedAsk(id,then,o){
    var l=partLink(id); if(!l) return;
    o=o||{};
    var n=(pres.slides||[]).filter(function(s){return s&&s.lk===id;}).length;
    askYes({title:o.title||'Make a copy here?',
      what:(o.what||'')+(n===1?'The slide becomes':'The '+partCount(n)
        +' become')+' this presentation’s own. “'+l.deck+'” stays as it '
        +'is.',
      ok:o.ok||'Make a copy',cancel:'Keep linked'},function(y){
      if(y!==true) return;
      (o.run||partUnlink)(id);
      if(then) then();
    });
  }
  /* a live copy of `name` at the end of the talk (or, `relink`, in place
     of the part that cannot be found); then(why) -- '' when it is done,
     null when the question was declined */
  function partAddAsk(name,then,relink){
    var why=relink?'':partRefusal(name);
    if(why){then(why);return;}
    var src=partSource(name),n=src?(src.slides||[]).length:0;
    var was=relink?partLink(relink):null;
    askYes({title:was?('Link “'+name+'” in place of “'+was.deck+'”?')
        :('Link “'+name+'” to this presentation?'),
      what:(n===1?'The slide':'The '+partCount(n))+' of “'+name+'” '+(was
        ?(n===1?'takes':'take')+' the place of “'+was.deck+'”'
        :(n===1?'goes':'go')+' at the end')
        +', read only here, and '+(n===1?'updates':'update')+' when “'+name
        +'” changes.',
      ok:'Link'},function(y){
      if(y!==true){then(null);return;}
      then(relink?partRelink(relink,name):partAdd(name));
    });
  }
  /* a part's presentation opened to be edited */
  function partEdit(id){
    var l=partLink(id); if(!l) return;
    if(!partSource(l.deck)){
      toast('“'+l.deck+'” cannot be found');return;}
    partsClose();
    choosePresentation(l.deck);
  }
  /* everything a new presentation takes from the talk, so a part looks
     like the rest of it: the page, the colours, the types, the masters,
     the furniture. Not the slides, the sections, the named versions, the
     notes, the ink of its lectures or the rehearsal time -- those are the
     talk's. Its live links go with the slides they are on. */
  var PART_NOT_TAKEN={slides:1,sections:1,cuts:1,notes:1,pad:1,talkMins:1,
    guides:1,origin:1,live:1,name:1,ownName:1,lecs:1};
  function partNewDeck(name,slides){
    var p={name:name,slides:slides};
    Object.keys(pres).forEach(function(k){
      if(!PART_NOT_TAKEN[k]&&pres[k]!=null) p[k]=deep(pres[k]);});
    embRefsOf(p).forEach(function(r){
      if(pres.live&&pres.live[r]) (p.live=p.live||{})[r]=1;});
    return p;
  }
  function partNameFree(name){
    return !!name&&!presentationByName(name)&&name!==pres.name;
  }
  function partKeep(p){
    if(!draftSet(p.name,JSON.stringify(p),true)) return false;
    deckMetaSet(p.name,{edited:Date.now(),slides:p.slides.length});
    if(typeof pvForget==='function') pvForget();
    return true;
  }
  /* New presentation: a part of this one, a section of its own with one
     empty slide, at the end. It is not a presentation of its own linked
     in, since a new one is part of this. */
  function partNewHere(then){
    var n=1,taken={};
    Object.keys(pres.sections||{}).forEach(function(k){
      var d=pres.sections[k];if(d&&d.name) taken[d.name]=1;});
    while(taken['Part '+n]) n++;
    askText({title:'New section',value:'Section '+n,ok:'Add'},
    function(v){
      v=(v==null)?'':String(v).trim();
      if(!v){if(then) then('');return;}
      var id=secId(),s=emptySlide();
      secMap()[id]={name:v};
      s.sec=id;
      pres.slides.push(s);
      cur=pres.slides.length-1;activePane=-1;selAnnot=null;selSet=[];
      normSections();markDirty();refresh();
      if(then) then('',v);
    });
  }
  /* Make it a part: a section of this talk moves into a presentation of
     its own, and the section shows it from then on. Nothing on screen
     changes except that the slides are locked here. */
  function partMake(id,then){
    var run=null;
    sectionRuns().forEach(function(r){if(r.id===id) run=r;});
    if(!run||partLink(id)) return;
    var name=secName(id),v0=name,n=2;
    while(!partNameFree(v0)) v0=name+' ('+(n++)+')';
    askText({title:'Move to its own presentation',value:v0,ok:'Move',
      what:(run.n===1?'The slide becomes':'The '+partCount(run.n)+' become')
        +' a new presentation, linked to this one.'},
    function(v){
      v=(v==null)?'':String(v).trim();
      if(!v){if(then) then('');return;}
      if(!partNameFree(v)){
        if(then) then('“'+v+'” is taken. Pick another name');
        return;
      }
      var slides=pres.slides.slice(run.at,run.at+run.n).map(function(s){
        var c=deep(s);delete c.sec;delete c.cuts;partFree(c);return c;});
      if(!partKeep(partNewDeck(v,slides))){
        if(then) then('This browser could not keep “'+v+'”');
        return;
      }
      secMap()[id].link={deck:v,sig:'',at:0};
      /* the section's slides are the part's now: marked so, so the copy
         below takes their place rather than landing beside them */
      pres.slides.forEach(function(s){if(s&&s.sec===id) s.lk=id;});
      var look=partLook(id);
      if(look&&!look.why) partApply(id,look);
      partState[id]={deck:v,why:'current'};
      normSections();partMastersPrune();markDirty();refresh();
      if(then) then('',v);
    });
  }
  /* Choose another: a part that cannot be found, pointed somewhere else */
  function partRelink(id,name){
    var l=partLink(id); if(!l) return 'That linked presentation is gone';
    var was=l.deck;
    delete pres.sections[id].link;
    var why=partRefusal(name);
    pres.sections[id].link=l;
    if(why) return why;
    l.deck=name;l.sig='';
    var look=partLook(id);
    if(!look||look.why){l.deck=was;return '“'+name
      +'” cannot be linked in';}
    partApply(id,look);
    partState[id]={deck:name,why:'current'};
    normSections();partMastersPrune();markDirty();refresh();
    return '';
  }
  /* the rule for files, applied to parts: the link follows a renamed deck,
     in this talk and in every kept talk that shows it */
  function partRenamed(old,nm){
    if(!old||!nm) return;
    function fix(p){
      var hit=false,m=(p&&p.sections)||{};
      Object.keys(m).forEach(function(k){
        if(m[k]&&m[k].link&&m[k].link.deck===old){m[k].link.deck=nm;hit=true;}
      });
      return hit;
    }
    if(pres&&fix(pres)) markDirty(true);
    /* a closed talk takes it in the copy that is its home: otherwise a
       browser draft of a talk the project holds would read "unsaved" for
       good (closedDeckEdit, 10-decks.js) */
    var needle='"deck":'+JSON.stringify(old);
    draftNames().forEach(function(dn){
      if(pres&&dn===pres.name) return;
      var raw=draftGet(dn); if(!raw||raw.indexOf(needle)<0) return;
      closedDeckEdit(dn,fix);
    });
    savedNameList().forEach(function(n){
      if((pres&&n===pres.name)||draftGet(n)) return;
      var p=savedRawByName(n);
      if(p&&partLinksOf(p).length) closedDeckEdit(n,fix);
    });
  }
  /* the talks this deck is a part of, by name. Read off the drafts'
     text first -- a talk showing it names it verbatim -- so opening a
     deck does not parse every other deck to find out. */
  var partParentsFor=null,partParentsList=[];
  /* ...and each stored text is searched for a name once, not at every
     file opened: together the texts are every stored file's megabytes */
  var partNamedMemo={};
  function partNamed(nm,raw,needle){
    var m=partNamedMemo[nm];
    if(!m||m.raw!==raw) m=partNamedMemo[nm]={raw:raw,has:{}};
    if(!(needle in m.has)) m.has[needle]=raw.indexOf(needle)>=0;
    return m.has[needle];
  }
  function partParents(){
    if(!pres) return [];
    if(partParentsFor===pres) return partParentsList;
    var me=pres.name,needle='"deck":'+JSON.stringify(me),out=[];
    draftNames().forEach(function(nm){
      if(nm===me){delete partNamedMemo[nm];return;}
      var raw=draftGet(nm);
      if(!raw||!partNamed(nm,raw,needle)) return;
      var d=loadDraft(nm);
      if(d&&partLinksOf(d).indexOf(me)>=0) out.push(nm);
    });
    savedNameList().forEach(function(nm){
      if(nm===me||out.indexOf(nm)>=0||draftGet(nm)) return;
      if(partLinksOf(savedRawByName(nm)).indexOf(me)>=0) out.push(nm);
    });
    partParentsFor=pres;partParentsList=out;
    return out;
  }
  /* ---- The corner: where this slide comes from, or what this is part of */
  function partChipSync(){
    var b=$('#where-part'),t=$('#where-part-t'); if(!b||!t||!pres) return;
    var s=(pres.slides||[])[cur],id=partOfSlide(s),txt='',tip='';
    b.dataset.sec=id||'';b.dataset.deck='';
    var ic='newdeck';
    if(id){
      var l=partLink(id);
      /* what the click does: the slide is changed there. In two words,
         which fit the column ("Edit in “work-and-f" was cut off); the
         count beside it already names the live copy */
      txt=l.edit?'Editing here':'Read only';ic='newdeck';
      tip='From “'+l.deck+'”';
    } else {
      var ps=partParents();
      if(ps.length){
        txt='Linked in “'+ps[0]+'”'
          +(ps.length>1?' +'+(ps.length-1):'');
        tip='Open “'+ps[0]+'”';
        b.dataset.deck=ps[0];
      }
    }
    b.hidden=!txt;
    t.textContent=txt;b.title=tip;
    /* with it showing, the count drops its word (deck.css) */
    var row=b.parentNode;
    if(row&&row.classList.contains('part-on')!==!!txt)
      row.classList.toggle('part-on',!!txt);
    var bi=b.querySelector('.wp-ic');
    if(bi&&bi.dataset.ic!==ic){bi.dataset.ic=ic;bi.innerHTML=bic(ic);}
    b.classList.toggle('from',!!id);
  }
  function partChipClick(){
    var b=$('#where-part'); if(!b) return;
    /* its menu, not the presentation at once: clicking the name should not
       open that presentation, which is too easy to do */
    if(b.dataset.sec){partRoMenu(b.dataset.sec,b,null);return;}
    var d=b.dataset.deck;
    if(d&&presentationByName(d)) choosePresentation(d);
  }
  /* ---- The strip, the arrows and the menus: a part keeps its order ---- */
  function partSays(id){
    var l=partLink(id);
    return 'That slide is linked from “'+(l?l.deck:'another presentation')
      +'” and is read only';
  }
  /* a slide being moved, or being moved into a part: refused and said, and
     true when the caller should stop. Not in a part edited here, whose
     order is written back with it. */
  function partGuardMove(i,toSec){
    /* a copy kept read only in a folder */
    if(typeof folderRoOf==='function'&&pres&&folderRoOf(pres.name)){
      toast('“'+((typeof binderShort==='function'&&binderOn()
        &&binderShort(binderOn(),{deck:pres.name}))||pres.name)
        +'” is read only in this project',6000);
      return true;
    }
    var s=(pres.slides||[])[i],id=partOfSlide(s);
    if(id&&!partEditable(id)){toast(partSays(id),6000);return true;}
    if(toSec&&partLink(toSec)&&!partEditable(toSec)){
      toast('Those slides are linked from “'+partLink(toSec).deck
        +'” and are read only',6000);
      return true;
    }
    return false;
  }
  /* where a new slide goes when it was asked for inside a part: after it */
  function partSafeAt(at){
    var sl=pres.slides||[],p=sl[at-1],id=partOfSlide(p);
    if(!id||partEditable(id)) return at;
    while(at<sl.length&&sl[at]&&sl[at].sec===id) at++;
    return at;
  }
  /* ---- The Parts view ---- */
  var partsPicking=null;   /* {relink:id} while choosing a presentation */
  function partsClose(){
    var ov=$('#deck-parts');
    /* the settings it showed go back to their dialog */
    var pb=$('#pz-body'),box=$('#pz-dlg .pz-box');
    if(pb&&ov&&ov.contains(pb)&&box) box.insertBefore(pb,$('.aa-foot',box));
    if(ov) ov.remove();
    partsPicking=null;ctDrag=null;
    document.removeEventListener('keydown',partsKey,true);
    document.removeEventListener('pointerdown',partsOutside,true);
    window.removeEventListener('resize',partsFit);
    if(deckEl.classList.contains('ct-open')){
      deckEl.classList.remove('ct-open');
      var ft=$('#film-contents'); if(ft) ft.setAttribute('aria-pressed','false');
      /* the slide under it may have been changed from it */
      if(typeof refresh==='function') refresh();
    }
  }
  /* it is in the slide's place, so a press anywhere else (a thumbnail, a
     bottom tab, a presentation's tab) puts the slide back and does what it
     was for. Not its own menus and questions, the greyed ribbon, or the
     buttons that open it (they shut it themselves). */
  function partsOutside(e){
    var ov=$('#deck-parts'),t=e.target;
    if(!ov||!t||!t.closest||ov.contains(t)) return;
    if(t.closest('.sh-menu,.aa-dlg,#edit-tools,#film-contents,#sht-contents,'
      +'.pz-rtab,.tg-head,.dc-menu,#mi-parts')) return;
    partsClose();
  }
  /* over the slide and nothing else: the stage's box, in its column */
  function partsFit(){
    var ov=$('#deck-parts'),st=$('#deck-stage'); if(!ov||!st) return;
    ov.style.top=st.offsetTop+'px';ov.style.height=st.offsetHeight+'px';
  }
  function partsKey(e){
    var ov=$('#deck-parts');
    if(!ov) return;
    var ask=$('#ask-dlg');
    if(ask&&!ask.hidden) return;   /* the question's own Escape */
    if(e.key==='Escape'){
      e.preventDefault();e.stopPropagation();
      if(partsPicking){partsPicking=null;renderParts();return;}
      partsClose();
    }
    /* a key from the page under the view (the focus a click on its margin
       leaves there) is the view's, never the editor's: the editor's Delete
       would take the slide on screen. The file's own keys go on */
    else if(!ov.contains(e.target)&&!fileKey(e)){
      e.stopPropagation();
      if(e.key!=='Tab') e.preventDefault();
    }
  }
  function partsSay(msg,warn){
    var el=$('#prt-say'); if(!el) return;
    el.textContent=msg||'';el.hidden=!msg;
    el.classList.toggle('warn',!!warn);
  }
  function partBtn(icon,label,title,fn,cls){
    var b=document.createElement('button');
    /* prt-b, not the ribbon's rbn-sm: its padding and gap are the ribbon's
       tokens, set on .deck, and this view is on the page, so they would
       not apply and the words would sit against the edge */
    b.type='button';b.className='dbtn prt-b'+(cls?' '+cls:'');
    b.innerHTML=bic(icon)+' ';
    b.appendChild(document.createTextNode(label));
    b.title=title;
    b.addEventListener('click',function(e){e.stopPropagation();fn();});
    return b;
  }
  function partWords(id,r){
    var st=partState[id]||{},l=partLink(id),n=r.n+' slide'+(r.n===1?'':'s');
    var ro=l&&l.edit?', edits here change it too':', read only';
    switch(st.why){
      case 'missing':return {t:'“'+l.deck+'” cannot be found, so these '
        +'are its slides as they were',warn:1};
      case 'waiting':return {t:'Looking for “'+l.deck+'”'};
      case 'cycle':return {t:'“'+l.deck+'” links to this presentation',warn:1};
      case 'self':return {t:'A presentation cannot be linked into itself',warn:1};
      case 'empty':return {t:'“'+l.deck+'” has no slides, so these '
        +'are as they were',warn:1};
      case 'both':return {t:n+', changed here and in “'+l.deck
        +'”',warn:1};
      case 'here':return {t:n+', changed here',warn:1};
      default:return {t:n+ro};
    }
  }
  /* ---- Contents ----
     A row for each tab the bottom bar has (shtList: this one's own slides,
     each section, each linked presentation; in a group, its
     presentations). Each row has a handle to drag it up or down, its name
     (which goes to it), how many slides and how big, and one chip saying
     where its slides live: Saved here, or Linked and read only or edited
     here. Clicking the chip opens that tab's menu, where each of those is
     changed. A row opens to show its slides, which drag into another row.
     It is drawn over the slide, in the slide's place (openParts), and the
     ribbon is greyed while it is there. Its entry points: a tab before the
     talk's in the top tabs, the top of the thumbnails, the first of the
     bottom tabs, File (pzDoors, 57e). */
  function partFmtBytes(n){
    return n<1024?n+' B':n<1048576?Math.round(n/1024)+' KB'
      :(n/1048576).toFixed(n<10485760?1:0)+' MB';
  }
  /* what a row weighs: a run's slides and what they carry, or a group's
     presentation as stored */
  function partRowBytes(t){
    if(t.member) return (draftGet(t.deck)||'').length
      ||JSON.stringify(savedRawByName(t.deck)||'').length;
    return partBytes({at:t.at,n:t.n});
  }
  function partRowSlides(t){
    if(!t.member) return t.n;
    var f=presFacts(t.deck);
    return f?f.slides:0;
  }
  /* where a row's slides live, in the words its chip says */
  /* where the slides are stored, named */
  function partWhere(t){
    if(t.member) return t.own?'In this project':'Outside this project';
    if(t.part) return partEditable(t.id)?'Linked file, editable'
      :'Linked file, read only';
    return 'In this file';
  }
  var ctShow={},ctDrag=null;   /* rows showing their slides; what is dragged */
  /* slide i into the row t, before slide `before` (its end when none) --
     never out of, or into, slides that are read only here */
  function ctMoveSlide(i,t,before){
    var s=(pres.slides||[])[i]; if(!s||t.member) return false;
    var src=partOfSlide(s);
    if(src&&!partEditable(src)){toast(partSays(src),6000);return false;}
    if(t.part&&!partEditable(t.id)){
      toast('“'+t.deck+'” is read only here',6000);return false;}
    var to=before==null?t.at+t.n:before;
    if((to===i||to===i+1)&&(s.sec||'')===(t.id||'')) return false;
    pres.slides.splice(i,1);
    if(to>i) to--;
    if(t.id) s.sec=t.id; else delete s.sec;
    pres.slides.splice(to,0,s);
    cur=to;activePane=-1;selAnnot=null;selSet=[];
    normSections();markDirty();refresh();
    return true;
  }
  function ctClear(list){
    $$('.ct-row,.ct-tile',list).forEach(function(x){
      x.classList.remove('drop-before','drop-after','drop-in','drop-at');});
  }
  function ctTiles(t,row){
    var strip=document.createElement('div');strip.className='ct-tiles';
    var ro=t.part&&!partEditable(t.id);
    for(var k=0;k<t.n;k++) (function(i){
      var s=pres.slides[i];
      var tile=document.createElement('button');
      tile.type='button';tile.className='ct-tile'+(i===cur?' cur':'');
      tile.dataset.i=i;
      var num=document.createElement('span');num.className='ct-n';
      num.textContent=String(slideNo(i));tile.appendChild(num);
      try{tile.appendChild(miniOf(s,63));}catch(err){}
      tile.title=ro?LK_RO:'Click to see this slide. Drag it to move it';
      tile.draggable=!ro;
      tile.addEventListener('click',function(){
        partsClose();cur=i;activePane=-1;selAnnot=null;selSet=[];refresh();});
      tile.addEventListener('dragstart',function(e){
        ctDrag={slide:i};
        try{e.dataTransfer.setData('text/plain','slide');
          e.dataTransfer.effectAllowed='move';}catch(err){}
        row.classList.add('dragging');
      });
      tile.addEventListener('dragend',function(){
        ctDrag=null;row.classList.remove('dragging');
        ctClear(row.parentNode);});
      strip.appendChild(tile);
    })(t.at+k);
    return strip;
  }
  /* One grid for the header, the total and every row, so slide counts
     and sizes line up in columns. */
  function ctCell(cls,words){
    var c=document.createElement('span');c.className=cls;
    c.textContent=words;return c;
  }
  function partContents(body){
    /* (a note opened as a page is a tab, not a presentation) */
    var list=shtList().filter(function(t){return !t.note;}),
      bn=(typeof binderOn==='function')?binderOn():'';
    var cols=document.createElement('div');cols.className='ct-cols';
    cols.setAttribute('aria-hidden','true');
    var row1=bn?'Presentation':'Section';
    cols.appendChild(ctCell('ct-c-name',row1));
    cols.appendChild(ctCell('ct-c-n','Slides'));
    cols.appendChild(ctCell('ct-c-sz','Size'));
    cols.appendChild(ctCell('ct-c-where','Stored'));
    body.appendChild(cols);
    var tn=0,tb=0;
    list.forEach(function(t){tn+=partRowSlides(t);tb+=partRowBytes(t);});
    var tot=document.createElement('div');tot.className='ct-total';
    var tnm=ctCell('ct-c-name',bn||pres.name);
    tnm.title='Total';tot.appendChild(tnm);
    tot.appendChild(ctCell('ct-c-n',String(tn)));
    tot.appendChild(ctCell('ct-c-sz',partFmtBytes(tb)));
    tot.appendChild(ctCell('ct-c-where',list.length+' '+row1.toLowerCase()
      +(list.length===1?'':'s')));
    body.appendChild(tot);
    var ul=document.createElement('div');ul.className='ct-list';
    ul.setAttribute('role','list');
    list.forEach(function(t,i){
      var row=document.createElement('div');
      row.className='ct-row'+(t.on?' on':'')+(t.part?' linked':'');
      row.dataset.key=t.key;row.setAttribute('role','listitem');
      if(t.color) row.style.setProperty('--ct-c',t.color);
      var hd=document.createElement('div');hd.className='ct-hd';
      /* the handle: the row drags only from it */
      var grip=document.createElement('span');grip.className='ct-grip';
      grip.textContent='⠿';grip.title='Drag to reorder';
      grip.setAttribute('aria-hidden','true');
      grip.addEventListener('pointerdown',function(){row.draggable=true;});
      hd.appendChild(grip);
      var canShow=!t.member&&t.n>0;
      var ex=document.createElement('button');
      ex.type='button';ex.className='ct-ex';
      ex.disabled=!canShow;
      ex.innerHTML=ctShow[t.key]?'&#9662;':'&#9656;';
      ex.title=ctShow[t.key]?'Hide the thumbnails':'Show the thumbnails';
      ex.setAttribute('aria-expanded',String(!!ctShow[t.key]));
      ex.addEventListener('click',function(){
        ctShow[t.key]=!ctShow[t.key];renderParts();});
      hd.appendChild(ex);
      /* the name goes to the part and never opens it */
      var go=document.createElement('button');
      go.type='button';go.className='ct-go';
      go.innerHTML=bic(t.member?'folder':t.part?'newdeck':t.id?'layouts':'film')+' ';
      var nm=document.createElement('span');nm.className='ct-nm';
      nm.textContent=t.name;go.appendChild(nm);
      go.title=t.missing?'“'+t.deck+'” cannot be found'
        :'Show the slides of “'+t.name+'”';
      go.disabled=!!t.missing;
      go.addEventListener('click',function(){partsClose();shtGo(t.key);});
      var nc=document.createElement('span');nc.className='ct-c-name';
      nc.appendChild(go);
      if(t.part&&t.deck!==t.name){
        var fr=document.createElement('span');fr.className='ct-from';
        fr.textContent='from “'+t.deck+'”';nc.appendChild(fr);
      }
      if(t.part){
        var w=partWords(t.id,{n:t.n});
        if(w.warn){
          var wn=document.createElement('span');wn.className='ct-warn';
          wn.textContent=w.t.replace(/^\d+ slides?, /,'');nc.appendChild(wn);
        }
      }
      hd.appendChild(nc);
      hd.appendChild(ctCell('ct-c-n',String(partRowSlides(t))));
      hd.appendChild(ctCell('ct-c-sz',partFmtBytes(partRowBytes(t))));
      /* says where its slides live, plus a button for what can be done */
      var whereW=document.createElement('span');
      whereW.className='ct-where-w'+(t.part?(partEditable(t.id)?' ed':' ro'):'');
      whereW.textContent=partWhere(t);
      var chip=document.createElement('button');
      chip.type='button';chip.className='ct-chip';
      chip.setAttribute('aria-haspopup','true');
      chip.textContent='More ';
      var cv=document.createElement('span');cv.className='ct-cv';
      cv.innerHTML='&#9662;';chip.appendChild(cv);
      chip.title='Rename, move or collapse “'+t.name+'”';
      chip.addEventListener('click',function(e){
        e.stopPropagation();
        setTimeout(function(){shtMenu(t,null,chip);},0);
      });
      var wc=document.createElement('span');wc.className='ct-c-where';
      wc.appendChild(whereW);wc.appendChild(chip);
      hd.appendChild(wc);
      row.appendChild(hd);
      if(canShow&&ctShow[t.key]) row.appendChild(ctTiles(t,row));
      /* dragged: the row by its handle, or a slide out of a row */
      row.addEventListener('dragstart',function(e){
        if(ctDrag) return;
        ctDrag={run:t.key,i:i};
        try{e.dataTransfer.setData('text/plain','row');
          e.dataTransfer.effectAllowed='move';}catch(err){}
        row.classList.add('dragging');
      });
      row.addEventListener('dragend',function(){
        row.draggable=false;row.classList.remove('dragging');
        if(ctDrag&&ctDrag.run) ctDrag=null;
        ctClear(ul);
      });
      row.addEventListener('dragover',function(e){
        if(!ctDrag) return;
        ctClear(ul);
        if(ctDrag.run){
          if(ctDrag.run===t.key) return;
          e.preventDefault();
          var r=row.getBoundingClientRect();
          row.classList.add(e.clientY<r.top+r.height/2?'drop-before':'drop-after');
          return;
        }
        if(t.member||(t.part&&!partEditable(t.id))) return;
        e.preventDefault();
        row.classList.add('drop-in');
        var tl=e.target.closest&&e.target.closest('.ct-tile');
        if(tl&&row.contains(tl)) tl.classList.add('drop-at');
      });
      row.addEventListener('dragleave',function(e){
        if(!row.contains(e.relatedTarget)) ctClear(ul);});
      row.addEventListener('drop',function(e){
        if(!ctDrag) return;
        e.preventDefault();
        var d=ctDrag;ctDrag=null;
        if(d.run){
          var r=row.getBoundingClientRect();
          shtMoveTab(d.run,e.clientY<r.top+r.height/2?i:i+1);
        } else {
          var tl=e.target.closest&&e.target.closest('.ct-tile');
          ctMoveSlide(d.slide,t,(tl&&row.contains(tl))?+tl.dataset.i:null);
        }
        ctClear(ul);
        renderParts();
      });
      ul.appendChild(row);
    });
    body.appendChild(ul);
    /* the add buttons sit under the list they add to */
    var adds=document.createElement('div');adds.className='ct-add';
    var nw=partBtn('plus',bn?'New presentation':'New section',bn?'':'Add a section at the end',function(){
        if(bn){partsClose();projNewIn(bn,'','presentation');return;}
        partNewHere(function(why){
          renderParts();
          if(why) partsSay(why,true);
        });
      });
    nw.id='prt-new';adds.appendChild(nw);
    var add=partBtn('newdeck','Link a presentation in','Add another presentation at the end, linked',function(){
        if(bn){binderAddDialog(bn,'link');return;}
        partsPicking={};renderParts();partsSay('');});
    add.id='prt-add';adds.appendChild(add);
    body.appendChild(adds);
  }
  /* the presentations that could be a part, for the picker */
  function partCandidates(relink){
    var seen={},out=[];
    savedNameList().concat(draftNames())
      .forEach(function(nm){
        if(!nm||seen[nm]||nm===pres.name) return;
        seen[nm]=1;
        var why=partRefusal(nm);
        if(relink&&why&&/already a part/.test(why)) why='';
        var s=presentationSummary(nm);
        if(!s||s.view) return;
        out.push({name:nm,why:why,s:s});
      });
    return out.sort(function(a,b){
      return (!!a.why-!!b.why)||((b.s.at||0)-(a.s.at||0))
        ||nameCmp(a.name,b.name);});
  }
  function renderPartsPicker(body){
    var relink=partsPicking&&partsPicking.relink;
    var wrap=document.createElement('div');wrap.className='prt-pick';
    var col=document.createElement('div');col.className='prt-pick-list';
    var pv=document.createElement('div');pv.className='prt-pick-pv';
    var hint=document.createElement('div');hint.className='pv-note';
    hint.textContent='Point at a presentation to see its slides.';
    pv.appendChild(hint);
    var list=partCandidates(relink);
    if(!list.length){
      var none=document.createElement('p');none.className='prt-none';
      none.textContent='No other presentations yet';
      col.appendChild(none);
    }
    list.forEach(function(c){
      var b=document.createElement('button');
      b.type='button';b.className='prt-row'+(c.why?' off':'');
      var nm=document.createElement('span');nm.className='prt-row-name';
      nm.textContent=c.name;
      var sub=document.createElement('span');sub.className='prt-row-sub';
      sub.textContent=c.why||deckRowWords(c.s);
      b.appendChild(nm);b.appendChild(sub);
      b.title=c.why||('Link “'+c.name+'” in');
      function show(){
        try{renderDeckPreview(pv,c.name,{w:176});}catch(err){}
      }
      b.addEventListener('mouseenter',show);
      b.addEventListener('focus',show);
      b.addEventListener('click',function(){
        if(c.why){partsSay(c.why,true);return;}
        /* asks first what adding does, and that the copy stays live */
        partAddAsk(c.name,function(why){
          if(why===null) return;
          partsPicking=null;renderParts();
          partsSay(why||('“'+c.name+'” is linked in'),!!why);
        },relink);
      });
      col.appendChild(b);
    });
    wrap.appendChild(col);wrap.appendChild(pv);
    body.appendChild(wrap);
  }
  function renderParts(){
    var ov=$('#deck-parts'); if(!ov) return;
    var t=$('#prt-title',ov),body=$('#prt-body',ov);
    var ids=partIds(),n=(pres.slides||[]).length;
    /* the picker and the list are two pages: a long picker scrolled down
       left the list above the top of the page it was linked from */
    var page=partsPicking?'pick':'list';
    if(ov.dataset.page!==page){ov.dataset.page=page;ov.scrollTop=0;}
    $$('.prt-headbtn',ov).forEach(function(b){b.hidden=!!partsPicking;});
    var back=$('#prt-back',ov); if(back) back.hidden=!partsPicking;
    var set=$('.ct-set',ov); if(set) set.hidden=!!partsPicking;
    var upAll=$('#prt-upall',ov);
    if(upAll) upAll.hidden=!!partsPicking||!ids.some(function(id){
      var w=(partState[id]||{}).why;return w==='both'||w==='here';});
    body.innerHTML='';
    if(partsPicking){
      var l=partsPicking.relink&&partLink(partsPicking.relink);
      t.textContent=l?('Link another in place of “'+l.deck+'”')
        :'Link a presentation in';
      renderPartsPicker(body);
      return;
    }
    t.textContent='Contents';
    partsLiveWas=partsLiveKey();
    partContents(body);
  }
  /* an open Contents page follows the deck: a menu's verb, a key, an
     undo -- drawn again when what it lists has changed (pzSync calls) */
  var partsLiveWas='';
  function partsLiveKey(){
    return JSON.stringify([pres.name,shtList(),(pres.slides||[]).length,
      partIds().map(function(id){return [id,partEditable(id)];})]);
  }
  function partsLive(){
    if(!$('#deck-parts')||partsPicking||!pres||ctDrag) return;
    if(partsLiveKey()===partsLiveWas) return;
    renderParts();
  }
  function openParts(own){
    if(!pres||isViewPres(pres)) return;
    /* In a folder, Contents is the folder's front page, and every route
       to Contents reaches it. `own` forces this file's own sections
       (Combine's Link a section picks one from here). */
    if(own!==true&&typeof folderPage==='function'&&binderOn()){
      folderPage();return;}
    /* a door pressed again shuts it */
    if($('#deck-parts')){partsClose();return;}
    overviewClose();
    /* what each part holds now, before it is drawn; what was just changed
       on the slides of one edited here is in its file first */
    flushDraftWrite();
    if(!roHere()) partsCame(partsRefresh(false));
    /* inside the slide area, not over the whole window */
    var ov=document.createElement('div');
    ov.className='deck-parts';ov.id='deck-parts';
    ov.setAttribute('role','region');ov.setAttribute('aria-label','Contents');
    var head=document.createElement('div');head.className='prt-head';
    var t=document.createElement('span');t.className='ovw-t';t.id='prt-title';
    head.appendChild(t);
    /* explains the chips, behind the title's "?" button; a sibling of the
       title because the title's text is rewritten on every draw */
    head.appendChild(qBtn('In this file: the slides are stored in this '
      +'presentation. Linked file: they are stored in another presentation '
      +'and change when it does.\n\n'
      +'Drag ⠿ to reorder the sections. Open a row to drag its slides '
      +'into another.','Contents'));
    var sp=document.createElement('span');sp.className='deck-spring';
    head.appendChild(sp);
    var back=partBtn('return','Back','Back',
      function(){partsPicking=null;renderParts();});
    back.id='prt-back';head.appendChild(back);
    /* same name as Combine's Settings: "Discard edits made here" */
    var upAll=partBtn('reload','Discard edits made here','Go back to the linked presentations as they are',function(){
        var up=partsRefresh(true);
        if(up.length){markDirty();refresh();}
        renderParts();
        partsSay(up.length?(partNames(up)+' now matches the original')
          :'Nothing to discard');
      },'prt-headbtn');
    upAll.id='prt-upall';head.appendChild(upAll);
    var cl=partBtn('exit','Back to the slide','Esc',partsClose);
    head.appendChild(cl);
    var say=document.createElement('div');say.className='prt-say';
    say.id='prt-say';say.hidden=true;say.setAttribute('role','status');
    var body=document.createElement('div');body.className='prt-body';
    body.id='prt-body';
    /* The Combine dialog's settings are moved in here while this view is
       open (partsClose puts them back), so each is wired once. */
    var set=document.createElement('section');set.className='ct-set';
    var sh=document.createElement('h3');sh.className='ct-set-t';
    sh.textContent='Settings';set.appendChild(sh);
    var pb=$('#pz-body'); if(pb) set.appendChild(pb);
    /* one column: the head, the list and the settings in line */
    var col=document.createElement('div');col.className='ct-col';
    col.appendChild(head);col.appendChild(say);col.appendChild(body);
    col.appendChild(set);
    ov.appendChild(col);
    /* over the slide, in its column; the ribbon greyed while it is */
    var wrap=$('#deck-stagewrap');
    (wrap||deckEl).appendChild(ov);
    partsFit();
    deckEl.classList.add('ct-open');
    var ft=$('#film-contents'); if(ft) ft.setAttribute('aria-pressed','true');
    /* a key from inside the view stops at its edge, except undo and
       redo, which undo a drag here */
    ov.addEventListener('keydown',function(e){
      keysHeld(e,true);
      var k=(e.key||'').toLowerCase();
      if((e.ctrlKey||e.metaKey)&&!e.altKey&&(k==='z'||k==='y')
         &&!(e.target.closest&&e.target.closest('input,select,textarea'))){
        e.preventDefault();
        if(k==='y'||e.shiftKey) redo(); else undo();
      }
    });
    renderParts();
    document.addEventListener('keydown',partsKey,true);
    document.addEventListener('pointerdown',partsOutside,true);
    window.addEventListener('resize',partsFit);
    var first=$('#prt-add');
    if(first) try{first.focus();}catch(err){}
  }
  /* ---- A linked slide is read only ----
     renderSlide's editor hook: while a part is read only, a cover over
     the slide takes every press and answers a click with what you can do
     instead. */
  var LK_RO='These slides are from another presentation and are read only';
  function partShield(slideEl){
    if(!slideEl||mode!=='edit'||!pres) return;
    /* a file another window is editing is covered too */
    if(typeof winShield==='function'&&winShield(slideEl)) return;
    /* a copy kept read only in a folder is covered the same way */
    if(typeof folderRoShield==='function'&&folderRoShield(slideEl)) return;
    var s=(pres.slides||[])[cur],id=partOfSlide(s); if(!id) return;
    if(partLink(id).edit) return;
    if(!partHeldAs.has(s)) partHold(s);
    var sh=document.createElement('div');
    sh.className='lk-shield';sh.title=LK_RO;
    ['pointerdown','mousedown','dblclick','contextmenu'].forEach(function(t){
      sh.addEventListener(t,function(e){
        e.stopPropagation();
        if(t==='dblclick'||t==='contextmenu') e.preventDefault();
      });
    });
    sh.addEventListener('click',function(e){partRoMenu(id,null,e);});
    slideEl.appendChild(sh);
  }
  /* ---- What is on a read-only slide stays ----
     The cover keeps the pointer off it, but a paste, a key or a button of
     the ribbon reaches the slide without it. So the slide is held as it was
     when it came on screen, and a change to what is on it is taken back
     before it is saved or a step of Undo (markDirty), with the choices a
     click on the slide gives. What the talk says for itself (PART_OWN: its
     notes, how it arrives) and the links drawn to its objects are its own
     to change. A slide is held by itself, so one brought up to date, or
     come back by Undo, is held anew. */
  var partHeldAs=new WeakMap();
  function partOnMark(s){return (s.mast||'')+':'+partMark(s).split('~')[0];}
  function partHold(s){partHeldAs.set(s,{mark:partOnMark(s),was:deep(s)});}
  /* a change that is meant to be there (ink kept after a show) */
  function partAllow(s){if(s) partHeldAs['delete'](s);}
  function partRefuse(){
    var s=pres&&mode==='edit'&&(pres.slides||[])[cur],
      held=s&&partHeldAs.get(s),was;
    if(!held||!slideReadOnly(s)) return;
    if(partOnMark(s)===held.mark){partHold(s);return;}
    function own(k){
      return k!=='mast'&&(PART_SLIDE_OFF[k]===1||PART_OWN.indexOf(k)>=0);}
    was=deep(held.was);
    Object.keys(s).forEach(function(k){if(!own(k)) delete s[k];});
    Object.keys(was).forEach(function(k){if(!own(k)) s[k]=was[k];});
    setTimeout(function(){
      if(pres.slides[cur]!==s) return;
      /* what the command said it did */
      var say=$('#deck-toast'); if(say) say.hidden=true;
      selAnnot=null;selSet=[];refresh();
      partRoMenu(s.lk,null,partRoAt());
    },0);
  }
  /* ...in the middle of the slide, near its top */
  function partRoAt(){
    var el=stage.querySelector('.slide')||stage,r=el.getBoundingClientRect();
    return {clientX:r.left+r.width/2-130,clientY:Math.max(r.top,0)+40};
  }
  /* Insert puts something on the slide, often after a question or a file
     picker: on a read-only one its buttons answer as the slide does */
  function partInsert(e){
    var b=e.target.closest&&e.target.closest('[data-tab="images"] button'),
      s=b&&pres&&mode==='edit'&&(pres.slides||[])[cur];
    if(!s||!slideReadOnly(s)) return;
    e.preventDefault();e.stopPropagation();
    partRoMenu(s.lk,b);
  }
  /* what a click on a read-only slide offers. Opened a tick later: the
     outside-click that shuts menus is on the document, behind this click */
  function partRoMenu(id,btn,ev){
    var l=partLink(id); if(!l) return;
    var x=ev?ev.clientX:0,y=ev?ev.clientY:0;
    setTimeout(function(){
      var m=document.createElement('div');
      m.className='sh-menu sht-menu lk-menu';
      var p=document.createElement('div');p.className='lk-say';
      p.textContent=l.edit?('Edits here change “'+l.deck+'” too.')
        :LK_RO+'.';
      m.appendChild(p);
      if(l.edit) shtMenuRow(m,'Stop editing here',function(){
        partEditSet(id,false);},'','lock');
      else shtMenuRow(m,'Enable edits here',function(){partEditAsk(id);},
        'Your changes will also change “'+l.deck+'”','pen');
      shtMenuRow(m,'Make a copy here',function(){partEmbedAsk(id);},
        'Stop following “'+l.deck+'”','copy');
      shtMenuRow(m,'Open “'+l.deck+'”',function(){partEdit(id);},'','open');
      overlayMount(btn,m);
      if(btn) return;
      m.style.position='fixed';m.style.zIndex='240';
      var mw=m.offsetWidth||220,mh=m.offsetHeight||0;
      m.style.left=Math.max(8,Math.min(x,innerWidth-mw-8))+'px';
      m.style.top=Math.max(8,Math.min(y+4,innerHeight-mh-8))+'px';
    },0);
  }
  /* then(), yes or no: the Contents page draws its choice again */
  function partEditAsk(id,then){
    var l=partLink(id),look; if(!l) return;
    look=partLook(id);
    askYes({title:'Edit “'+l.deck+'” from here?',
      what:'Changes you make to these slides here change “'+l.deck
        +'” too.'+(look&&look.hereChanged?' So does what you have changed '
          +'on them already, such as a hidden slide.':''),
      ok:'Enable edits'},function(y){
      if(y===true) partEditSet(id,true);
      if(then) then();
    });
  }
  function partEditSet(id,on){
    var l=partLink(id); if(!l) return;
    /* what was just changed here goes back, as a save would send it */
    if(!on) partWriteBack(id);
    if(on) l.edit=1; else delete l.edit;
    (pres.slides||[]).forEach(function(s){
      if(!s||s.lk!==id) return;
      partAllow(s);
      (s.annots||[]).forEach(on?partUnlockAnnot:partLockAnnot);
    });
    /* a value reads as its name where the slides are edited (partCopies) */
    var look=partLook(id);
    if(look) partFollow(id,look);
    partNorm();markDirty();refresh();
    toast(on?('Edits here now change “'+l.deck+'” too')
      :'Read only again',5000);
  }
  /* ---- Writing edits back to linked presentations ----
     Called from writeDraftNow before this deck's draft is written. Each
     part edited here whose slides differ from the last copy is written
     into its own presentation: its slides replace the old ones, keeping
     the section, named versions and arrival they had there (matched by
     id), and the masters they use are matched by appearance. That
     presentation is then saved like any other closed deck. `sig` is
     updated so the next open finds nothing changed. What Undo or Redo puts
     back is written there too (histRestore). What was changed in that file
     meanwhile (it is open in another window) comes in here first, so that
     writing it takes nothing back (partTakeIn). */
  function partsWriteBack(){
    if(!pres||!pres.sections) return [];
    var done=[];
    partIds().forEach(function(id){
      if(partEditable(id)&&partWriteBack(id)) done.push(partLink(id).deck);
    });
    return done;
  }
  function partWriteBack(id){
    var l=partLink(id),w=partSent(id),mine,me,look,home;
    if(!l||!l.edit) return false;
    mine=partSlides(id); if(!mine.length) return false;
    me=partSigs(mine,pres.masters,true);
    if(partSame(me,partSigRead((w||l).sig))){if(w) l.sig=w.sig;return false;}
    if((partState[id]||{}).held===partSigOf(me)) return false;
    look=partLook(id,me);
    if(!look||(look.why&&look.why!=='empty')) return false;
    if(!look.why){
      if(!look.hereChanged){
        partAgree(id,partSame(me,look.now)?partBoth(me,look.now):me);
        return false;
      }
      /* (nobody else has written it: the text is what was sent) */
      if(look.srcChanged&&!(w&&draftGet(l.deck)===w.text)){
        if(!partTakeIn(id,look)) return false;
        mine=partSlides(id);me=partSigs(mine,pres.masters,true);
        if(partSame(me,look.now)){
          partAgree(id,partBoth(me,look.now));return false;}
      }
    }
    /* where each slide is in that file */
    home=look.now?partTwins(look.now,me):[];
    var src=look.src,out=deep(src),secs=out.sections||{},prev='',
      bySid=partStood[id]||(partStood[id]={});
    (src.slides||[]).forEach(function(s){
      if(s&&s.sid)
        bySid[s.sid]={sec:s.sec,cuts:s.cuts,trans:s.trans,lk:s.lk};});
    var mm=out.masters||{},pm=pres.masters||{},made={};
    var cs=pres.components||{},oc=out.components||{},ocAny=false;
    /* a set used here under the part's id is written back without the
       prefix, with its definition as it is here */
    function homeCmp(c){
      var bare=partCmpOwn(id,c);
      if(!bare) return c;
      if(cs[c]){oc[bare]=deep(cs[c]);delete oc[bare].lk;ocAny=true;}
      return bare;
    }
    function bareMast(m){return mastSets(deep(m),homeCmp);}
    /* ...and a copy of what a live link of the part's shows (partCopies)
       is that link again */
    var links={},kept={};
    embRefsOf(out).forEach(function(r){
      if(out.live&&out.live[r]) links[refCell(r)]=r; else kept[r]=1;});
    function homeRef(r){return kept[r]?null:links[refCell(r)];}
    out.slides=mine.map(function(s0,i){
      var own=(src.slides||[])[home[i]],s,o;
      /* one that is here as its file has it stays as it is there */
      if(own&&partBare(me[i])===partBare(look.now[home[i]])){
        s=deep(own);partPairs(s0,s,partLinked);prev=s.sec||'';return s;}
      s=deep(s0);o=own||(s.sid&&bySid[s.sid]);
      if(own&&own.sid) s.sid=own.sid;
      delete s.lk;delete s.sec;
      (s.annots||[]).forEach(partUnlockAnnot);
      (s.annots||[]).forEach(function(a){
        if(a&&typeof a.cmp==='string') a.cmp=homeCmp(a.cmp);});
      refsAs({slides:[s]},homeRef);
      var sec=o?(o.sec||''):prev;
      if(sec&&secs[sec]) s.sec=sec;
      prev=s.sec||'';
      if(o&&o.cuts) s.cuts=deep(o.cuts); else delete s.cuts;
      /* one that file shows from a third is still that one's */
      if(o&&o.lk&&s.sec===o.lk){
        s.lk=o.lk;
        if(!((secs[o.lk]||{}).link||{}).edit)
          (s.annots||[]).forEach(partLockAnnot);
      }
      var d=s.sec&&secs[s.sec];
      if((!o||typeof o.trans!=='string')&&d&&s.trans===d.trans) delete s.trans;
      if(s.mast){
        var k=s.mast;
        if(!made[k]){
          var bm=pm[k]?bareMast(pm[k]):null;
          var body=bm?JSON.stringify(partMastBody(bm)):'',hit='';
          Object.keys(mm).forEach(function(j){
            if(!hit&&body&&JSON.stringify(partMastBody(mm[j]))===body) hit=j;});
          if(!hit&&bm){
            var n=1;while(mm['m'+n]) n++;
            hit='m'+n;mm[hit]=bm;delete mm[hit].lk;
          }
          made[k]=hit;
        }
        if(made[k]) s.mast=made[k]; else delete s.mast;
      }
      return s;
    });
    if(Object.keys(mm).length) out.masters=mm;
    if(ocAny) out.components=oc;
    partAlong(pres,out,out.slides);
    out.name=l.deck;
    var text=JSON.stringify(out);
    if(!draftSet(l.deck,text,true)) return false;
    deckMetaSet(l.deck,{edited:Date.now(),slides:out.slides.length});
    var saved=typeof deckHomeOf==='function'?deckHomeOf(l.deck):'';
    if(saved==='project'&&typeof cpsColKept==='function') cpsColKept(l.deck);
    else if(saved==='file'&&typeof fileOwe==='function') fileOwe(l.deck);
    if(typeof pvForget==='function') pvForget();
    partWrote[id]={of:pres,sig:'',text:text};
    partAgree(id,me.map(function(m,i){
      return home[i]>=0?partIdsBoth(m,look.now[home[i]])+partBare(m):m;}));
    l.at=Date.now();
    partState[id]={deck:l.deck,why:'current'};
    return true;
  }
  /* what a part's slides were when this file, as it is open now, last wrote
     them back */
  function partSent(id){
    var w=partWrote[id];return w&&w.of===pres?w:null;}
  /* What was changed in a part's own file since the two were last the same
     comes in here before that file is written. Where both changed a slide
     the one here is kept, and the file as it was goes to its History. False
     for not now: in a show, or where the slide whose words are being typed
     would be another under them (it is done when they are left). The talk's
     undo starts again, for a step back would put the older slides into that
     file. */
  function partTakeIn(id,look){
    var l=partLink(id),of=pres,at=pres.slides[cur],i=partSlides(id).indexOf(at),
      mix=look.was&&partMix(look.was,look.me,look.now),ae;
    if(mix&&mix.came){
      if(mode==='view') return false;
      ae=document.activeElement;
      if(i>=0&&ae&&ae.isContentEditable&&deckEl.contains(ae)
         &&!mix.put.some(function(r){return r.a===i&&r.from==='a';})){
        ae.addEventListener('blur',function(){
          setTimeout(scheduleDraftWrite,0);},{once:true});
        return false;
      }
      partApply(id,look,mix);
      normSections();partMastersPrune();
      if(pres.slides[cur]!==at){selAnnot=null;selSet=[];}
      setTimeout(function(){
        if(pres===of){histReset();embRedraw();}},0);
    }
    if(mix&&!mix.clash){
      if(mix.came) partsTellUpdated([l.deck]);
      return true;
    }
    histKeepCopy(l.deck,look.src,'',false,
      'before the changes made in “'+pres.name+'”').catch(function(){});
    toast('“'+l.deck+'” was changed in its own file too. A slide changed in '
      +'both is as it is here, and as it was there in the History of “'
      +l.deck+'”',9000);
    return true;
  }
  function partsBoot(){
    var b=$('#where-part');
    if(b) b.addEventListener('click',partChipClick);
    menuAction('#mi-parts',openParts);
    var et=$('#edit-tools');
    if(et) et.addEventListener('click',partInsert,true);
    window.addEventListener('focus',partsBack);
  }
  /* ---- A part opens as you reach it ----
     A part's divider is a heading of its own (secRow). As the slide on
     screen moves into a part, that part opens and the others close,
     according to a rule: always (the default), only big parts (over so
     many slides or megabytes), or never. The folding is session state,
     per deck, laid over the folds the file keeps (secFolded). It is never
     an edit: no markDirty, nothing on the undo stack, nothing saved. A
     fold made by click (foldSection) holds until the next part is
     reached. The rule is one setting per browser, not per deck. */
  /* ---- Per-heading fold choice ----
     Beside the rule, a presentation (a file of a folder, or a heading of
     a presentation) can set its own: 'always' collapses its slides
     whenever it is not on screen, 'never' keeps them expanded, and none
     follows the rule. Stored per browser, keyed 'f:<file>' for a file of
     a folder and 's:<file>' plus U+0001 plus the heading id for a
     heading. */
  var FOLD_EACH_KEY='junoview:fold-each';
  function foldEachAll(){
    var o=null;
    try{o=JSON.parse(lsGet(FOLD_EACH_KEY)||'null');}catch(e){o=null;}
    return (o&&typeof o==='object'&&!Array.isArray(o))?o:{};
  }
  function foldEachOf(key){
    var v=foldEachAll()[key];
    return (v==='always'||v==='never')?v:'';
  }
  function foldEachAny(){return Object.keys(foldEachAll()).length>0;}
  function foldEachSet(key,v){
    var o=foldEachAll();
    if(v==='always'||v==='never') o[key]=v; else delete o[key];
    lsSet(FOLD_EACH_KEY,JSON.stringify(o),true);
    partFoldSess={};partFoldAt={};
    if(typeof binderOn==='function'&&binderOn())
      binderFoldRule(binderOn(),pres.name);
    if(!deckEl.hidden) renderFilm();
    if(typeof pzEachBuild==='function') pzEachBuild();
  }
  /* the key of a bar tab's choice */
  function foldKeyOf(t){
    if(t.member&&!t.run) return 'f:'+t.deck;
    if(t.run) return 's:'+t.deck+'\u0001'+String(t.key).split('\u0001')[1];
    return 's:'+((pres&&pres.name)||'')+'\u0001'+t.key;
  }
  var PART_FOLD_KEY='junoview:parts-fold';
  var partFoldSess={},partFoldAt={};
  function partFoldCfg(){
    var o=null;
    try{o=JSON.parse(lsGet(PART_FOLD_KEY)||'null');}catch(e){o=null;}
    o=(o&&typeof o==='object')?o:{};
    var sl=parseInt(o.slides,10),mb=parseFloat(o.mb);
    return {rule:(o.rule==='never'||o.rule==='big')?o.rule:'always',
      slides:(sl>=1&&sl<=9999)?sl:20,mb:(mb>0&&mb<=10000)?mb:5};
  }
  function partFoldCfgSet(patch){
    var c=partFoldCfg();
    Object.keys(patch||{}).forEach(function(k){c[k]=patch[k];});
    lsSet(PART_FOLD_KEY,JSON.stringify(c),true);
    /* a new rule is applied from where you stand, at once */
    partFoldSess={};partFoldAt={};
    /* a binder's presentations fold by the same rule, from where you are */
    if(typeof binderOn==='function'&&binderOn())
      binderFoldRule(binderOn(),pres.name);
    if(!deckEl.hidden) renderFilm();
    partFoldControlsSync();
  }
  /* the session's folds for the deck on screen (section ids are the
     deck's own: two decks can both have an s2) */
  function partFoldNow(){
    var nm=(pres&&pres.name)||'';
    return partFoldSess[nm]||(partFoldSess[nm]={});
  }
  function partFoldSet(id,on){partFoldNow()[id]=!!on;}
  /* The fold rule as a pure function, so tests can run it. `here` is the
     part holding the slide on screen ('' for the talk's own slides) and
     `runs` are the parts [{id, n, bytes}]. The result holds every part
     the rule decides, true for folded; parts it leaves alone are absent.
     The part you reach always opens, however big. */
  function partFoldPlan(runs,here,cfg){
    var out={};
    if(!cfg) return out;
    /* the rule off and nobody's own choice: every collapse is yours */
    if(cfg.rule==='never'&&!runs.some(function(r){return !!r.each;}))
      return out;
    runs.forEach(function(r){
      if(r.id===here){out[r.id]=false;return;}
      /* its own choice comes first, then the rule */
      if(r.each==='always'){out[r.id]=true;return;}
      if(r.each==='never') return;
      if(cfg.rule==='never') return;
      if(cfg.rule==='always'||r.n>cfg.slides||r.bytes>cfg.mb*1048576)
        out[r.id]=true;
    });
    return out;
  }
  /* a part's weight: its slides as stored, and the clips and figure
     copies they carry (a picture's bytes are in the slide already) --
     the megabytes the rule's "big" means */
  function partBytes(r){
    var n=0,seen={},i,w;
    for(i=r.at;i<r.at+r.n;i++){
      w=slideWeight(pres.slides[i]);
      n+=w.b;
      Object.keys(w.m).forEach(function(k){
        if(!seen[k]){seen[k]=1;n+=w.m[k];}});
    }
    return n;
  }
  /* one slide's weight: {b} its JSON size, {m} what it carries by key, so
     a clip or figure copy shared by two slides is counted once */
  function slideWeight(s){
    var w={b:0,m:{}};
    if(!s) return w;
    try{w.b=JSON.stringify(s).length;}catch(e){}
    (s.annots||[]).forEach(function(a){
      if(!a) return;
      if(a.vkey&&!(a.vkey in w.m)){
        var m=mediaStore()[a.vkey];
        w.m[a.vkey]=(m&&typeof m.src==='string')?m.src.length:0;
      }
      var k=a.ref?embKeyRaw(a.ref):null;
      if(k&&!(k in w.m))
        w.m[k]=(EMBED[k]&&typeof EMBED[k].html==='string')
          ?EMBED[k].html.length:0;
    });
    return w;
  }
  /* at the top of every strip build (renderFilm): when the slide on
     screen has moved into another part -- or out of every part -- since
     the last build, the rule is applied, once. Otherwise one slide's
     section is looked up and nothing more. A changed fold changes the
     strip's stamp (filmStampKey), so that slide change rebuilds the
     strip rather than moving its mark. True when a fold changed: the
     strip then keeps the part you reach where it was (renderFilm). */
  function partAutoFold(){
    if(!pres||!pres.slides) return false;
    /* the rule folds headings, and with In thumbnails off the strip draws
       none */
    if(typeof pzThumbsOn==='function'&&!pzThumbsOn()) return false;
    var cfg=partFoldCfg();
    if(cfg.rule==='never'&&!(typeof foldEachAny==='function'&&foldEachAny()))
      return false;
    var s=pres.slides[cur],sid=(s&&s.sec)||'';
    /* the talk's own slides are a heading too, folded and opened with the
       parts, under their sheet key */
    var heads=partTalkHeads()&&partTalkHasParts();
    /* with heads, a section counts as a presentation of the talk too */
    var here=(sid&&(partLink(sid)||heads))?sid:(!sid&&heads)?partOwnKeyAt(cur):'';
    var nm=pres.name||'';
    if(Object.prototype.hasOwnProperty.call(partFoldAt,nm)
       &&partFoldAt[nm]===here) return false;
    partFoldAt[nm]=here;
    var k=0;
    var runs=sectionRuns().map(function(r){
        /* the talk's own runs only while you stand in a part or one of
           them: in a section of the talk's, they are left as they are */
        var key=r.id?((partLink(r.id)||heads)?r.id:''):':'+(k++);
        if(!r.id&&!(heads&&here)) key='';
        return key?{id:key,n:r.n,
          bytes:cfg.rule==='big'?partBytes(r):0,
          each:(typeof foldEachOf==='function')
            ?foldEachOf('s:'+nm+'\u0001'+key):''}:null;
      }).filter(Boolean);
    var plan=partFoldPlan(runs,here,cfg),now=partFoldNow(),moved=false;
    Object.keys(plan).forEach(function(id){
      if(!!now[id]!==!!plan[id]) moved=true;
      now[id]=plan[id];
    });
    return moved;
  }
  /* ---- The talk's own slides get a heading ----
     In a talk with parts, each run of the talk's own slides (the sheet
     bar's "talk" tab, and "talk (2)" after a section) is headed in the
     thumbnail strip the same way a part is, and marked as the talk's own.
     It folds by hand and by the rule, with its fold held for the session
     under its sheet tab's key (':0', ':1'...). Only in a talk that has
     parts, and only while In thumbnails is on. */
  /* This also applies in a talk whose other presentations are saved in
     it (New presentation makes a section). */
  /* (a part is a section too, so: any slide in one. Read off the slides,
     never sectionRuns -- secFolded asks this, and sectionRuns asks it) */
  /* Plain sections are sections. The talk's own slides head themselves,
     and headings fold by the rule as you move, only in a talk with parts:
     a section started half way down leaves the slides above it as they
     were, and going to another section closes none. (Read off the
     sections map, never sectionRuns, for the reason above.) */
  function partTalkHasParts(){
    var m=(pres&&pres.sections)||{};
    return Object.keys(m).some(function(k){return !!partLink(k);});
  }
  function partTalkHeads(){
    return !!pres
      &&(pres.slides||[]).some(function(s){return !!(s&&s.sec);})
      &&(typeof pzThumbsOn!=='function'||pzThumbsOn());
  }
  /* ---- The talk's own slides have their own name ----
     pres.ownName names them (normPres keeps it; a new part does not take
     it). Without it they take the talk's name. It is renamed from the
     heading's pen and the sheet tab's menu, as a section is. */
  function partOwnBase(){
    if(pres&&pres.ownName) return pres.ownName;
    return deckShownName(pres&&pres.name);
  }
  /* a file kept in a binder is shown by the name it has in the binder,
     never the store's "<folder> - <name>" */
  function deckShownName(nm){
    nm=nm||'';
    var bn=(typeof binderOn==='function')?binderOn():'';
    if(!(bn&&binderHas(bn,nm))) bn='';
    /* ...a binder's file named by itself too, its binder not open (the
       toast at a reload: "post-doc folder - sea-ice" is in its file) */
    if(!bn&&nm&&typeof binderOwnOf==='function') bn=binderOwnOf(nm);
    if(bn&&nm&&typeof binderShort==='function')
      return binderShort(bn,{deck:nm,own:1});
    return nm;
  }
  /* When a talk of live copies is renamed, its own slides keep the name
     they had. p is any presentation record, on screen or not. */
  function partOwnKeep(p){
    if(!p||p.ownName||!p.name) return false;
    var m=p.sections||{},lk=false,own=false;
    (p.slides||[]).forEach(function(s){
      var d=s&&s.lk&&s.sec===s.lk&&m[s.lk];
      if(d&&d.link&&d.link.deck) lk=true; else if(s) own=true;
    });
    if(lk&&own) p.ownName=p.name;
    return lk&&own;
  }
  function partOwnRename(){
    if(!pres) return;
    askText({title:'Rename these slides',value:partOwnBase(),ok:'Rename',
      what:'“'+pres.name+'” keeps its name.'},function(v){
      if(v==null) return;
      v=String(v).trim();
      if(v===partOwnBase()) return;
      if(!v||v===pres.name) delete pres.ownName; else pres.ownName=v;
      shtWas='';markDirty();renderFilm();
    });
  }
  /* the key of the talk's own run slide i is in (shtTabs counts the same) */
  function partOwnKeyAt(i){
    var sl=pres.slides||[],k=-1,prev=null,j,id;
    for(j=0;j<=i&&j<sl.length;j++){
      id=(sl[j]&&sl[j].sec)||'';
      if((j===0||id!==prev)&&!id) k++;
      prev=id;
    }
    return ':'+Math.max(0,k);
  }
  /* the strip's runs (renderFilm), the talk's own given a key, a name and
     their fold where they have headings */
  function partStripRuns(runs){
    if(!partTalkHeads()||!partTalkHasParts()) return runs;
    var k=0,f=partFoldNow();
    runs.forEach(function(r){
      if(r.id) return;
      r.own=':'+(k++);
      r.name=k===1?partOwnBase():partOwnBase()+' ('+k+')';
      r.fold=!!f[r.own];
    });
    return runs;
  }
  function partTalkFold(key,on){
    partFoldSet(key,on);
    renderFilm();
  }
  /* the heading: a part's block (deck.css .film-sec.linked), in the
     chrome's own colour, with no colour dot and no live-copy door */
  function partTalkRow(r){
    var el=document.createElement('div');
    el.className='film-sec linked film-talk'+(r.fold?' folded':'');
    el.dataset.sec='';el.dataset.own=r.own;el.dataset.at=r.at;
    var f=document.createElement('button');
    f.type='button';f.className='film-sec-fold';
    f.innerHTML=r.fold?'&#9656;':'&#9662;';
    f.title=r.fold?'Show these slides':'Hide these slides in the list';
    f.addEventListener('click',function(e){
      e.stopPropagation();partTalkFold(r.own,!r.fold);});
    el.appendChild(f);
    var t=document.createElement('span');t.className='film-sec-t';
    t.textContent=r.name;el.appendChild(t);
    /* a two-word kind label under the name, with no mark and no second
       name: the strip is 170px wide and the name needs it */
    var kd=document.createElement('span');kd.className='film-part-kind';
    kd.textContent='in this file';el.appendChild(kd);
    var n=document.createElement('span');n.className='film-sec-n';
    n.textContent=r.fold?(r.n+' collapsed'):String(r.n);
    el.appendChild(n);
    /* ...and its pen, as a section has: the name belongs to these slides */
    var ctr=document.createElement('span');ctr.className='film-ctr';
    var pen=document.createElement('button');pen.className='film-mini';
    pen.type='button';pen.innerHTML=bic('pen');
    pen.title='Rename';
    pen.setAttribute('aria-label',pen.title);
    pen.addEventListener('click',function(ev){
      ev.stopPropagation();partOwnRename();});
    ctr.appendChild(pen);el.appendChild(ctr);
    el.title='Show the slides of “'+r.name+'”';
    el.addEventListener('click',function(ev){
      if(ev.target.closest&&ev.target.closest('button,input')) return;
      filmSecGo(r);
    });
    return el;
  }
  /* the Settings dialog's radios are synced by pzSync, not by a control
     in the Parts view */
  function partFoldControlsSync(){
    if(typeof pzSync==='function') pzSync();
  }
