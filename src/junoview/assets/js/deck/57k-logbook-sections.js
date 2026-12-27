/* 57k-logbook-sections.js: a logbook in sections, each loaded on its own.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Making, joining and splitting sections ----
     The model is in 57h (Sections): a section is a run of pages under a
     heading in the thumbnails, with its own running text. Here are the
     controls: a section break where the caret is (Layout › Section break,
     or the thumbnails' own button), a section per Heading 1 for a long
     document in one piece, joining a section to the one before it,
     deleting one, and "one section at a time", where the column shows
     only the section you are in, the way a presentation in parts can, so
     a long document is only as heavy as the chapter on screen. Every one
     is one change: one Ctrl+Z puts it back. */
  function lbSecFreeName(base){
    var used={};
    Object.keys(pres.sections||{}).forEach(function(k){
      used[secName(k).toLowerCase()]=1;});
    base=String(base||'').replace(/\s+/g,' ').trim().slice(0,80);
    if(base&&!used[base.toLowerCase()]) return base;
    var stem=base||'Section',n=lbSecList().length+1;
    while(used[(stem+' '+n).toLowerCase()]) n++;
    return stem+' '+n;
  }
  /* the paragraphs of a section, from its column if it is the live one
     (flushed first), else from the model */
  function lbSecParas(key){
    var tx=lbTx();
    if(tx&&tx._lbKey===key){
      if(tx.__jvFlush) tx.__jvFlush();
      flushTextEdits();
      /* what was typed is a step of its own, so Ctrl+Z takes back this
         change and not the typing before it */
      markDirty();
      /* its words are read from the model from here on: the column is
         drawn again from what this change leaves, and the old one, as it
         leaves the page, writes nothing back over it */
      tx.__lbDead=1;
    }
    var fl=lbFlowOf(key);
    return parasFrom(fl,fl.text,fl.html||'');
  }
  function lbSecStore(key,ps){
    parasStore(lbFlowOf(key),0,ps.length?ps:[paraNew({},'')]);
  }
  /* SPLIT section `key` before its paragraph `k`, the new section
     starting on page `pg` of the deck (a page of that section). Pages
     after it go to the new section with whatever is on them; when it is
     the section's last page, a page of its own is made. Returns the new
     section's id. */
  function lbSecSplit(key,k,pg,name){
    var ps=lbSecParas(key);
    if(k<=0||k>=ps.length+1) return '';
    var before=ps.slice(0,k),after=ps.slice(k);
    if(after[0]){delete after[0].pb;delete after[0].cont;}
    /* a version of the page (57r) is one run of words, which stays with
       those before the break */
    after.forEach(function(p){
      if(p.ver&&before.some(function(q){return q.ver===p.ver;})) delete p.ver;});
    var nid=secId();
    secMap()[nid]={name:lbSecFreeName(name)};
    /* numbered on in the format of the section it was part of */
    var pn=(pres.lbpn||{})[key];
    if(pn&&pn.f) lbPnPut(pres,nid,pn.f,null);
    /* ...on the paper, in the margins and columns it had (57h7) */
    if(typeof lbSpCopy==='function') lbSpCopy(key,nid);
    var run=lbRunOf(key);
    pg=Math.max(run.at,Math.min(run.at+run.n-1,pg));
    /* the page the break is on stays the old section's last; the new one
       starts on the next */
    for(var j=pg+1;j<run.at+run.n;j++) pres.slides[j].sec=nid;
    if(pg===run.at+run.n-1){
      var keep=cur;cur=pg;
      var np;
      try{np=lbPageNew(nid);}finally{cur=keep;}
      pres.slides.splice(pg+1,0,np);
      if(cur>pg) cur++;
    }
    lbSecStore(key,before);
    lbSecStore(nid,after);
    lbObjGather(key,before);
    lbObjGather(nid,after);
    if(!key&&pres.sections&&!Object.keys(pres.sections).length)
      delete pres.sections;
    return nid;
  }
  /* Section break where the caret is: what follows it starts a new
     section, on a new page */
  function lbSectionBreak(){
    var tx=lbEnsureEditor();
    if(!tx) return;
    var s=window.getSelection();
    if(!s||!s.rangeCount) return;
    var r0=s.getRangeAt(0),p0=paraAt(tx,r0.startContainer,r0.startOffset);
    /* at the very start of a paragraph, or on an empty one, the break
       goes before it; elsewhere the paragraph is split, as Enter splits */
    if(p0&&!paraEmpty(p0)&&!paraAtStart(p0,r0.startContainer,r0.startOffset)){
      edOp(tx,function(){
        lbSelOut(tx);
        document.execCommand('insertParagraph');
      });
    }
    var r=s.getRangeAt(0),p=paraAt(tx,r.startContainer,r.startOffset);
    var k=p?paraEls(tx).indexOf(p):-1;
    if(k<=0){
      toast('Put the caret where the new section should start',6000);
      return;
    }
    var pg=lbCaretPage();
    if(pg<0) pg=cur;
    var key=tx._lbKey||'';
    var nid=lbSecSplit(key,k,pg,'');
    if(!nid) return;
    lbAfterSecChange(nid,0);
    toast('Section break: “'+secName(nid)+'” starts on a new page. Rename it in the thumbnails',6000);
  }
  /* after any change of sections: one undo step, every section's pages
     fitted to its words, and the caret in `goKey` at paragraph `goPara`
     (its start, or the place {a, ao, b, bo} it was at, lbCaretGet) */
  function lbAfterSecChange(goKey,goPara){
    normSections();
    lbEnsure();
    lbCache={};
    /* (before the step, so the pages that come and go are part of it) */
    lbRelayoutAll();
    markDirty();
    if(goKey!=null){
      var run=lbRunOf(goKey);
      if(run.n){
        var keep=svFromScroll;svFromScroll=false;
        try{go(run.at);}finally{svFromScroll=keep;}
        if(goPara!=null) setTimeout(function(){
          if(lbLiveKey()!==goKey) return;
          if(typeof goPara==='object'){lbCaretPut(goPara);lbCaretReveal(true);}
          else lbCaretTo(goPara,0);
        },30);
      }
    }
    refresh();
    lbNavSig='';lbNavSync();
  }
  /* JOIN section `id` onto the one before it: its words follow that
     section's, its pages are that section's */
  function lbSectionJoin(id){
    var runs=lbSecList(),at=-1;
    runs.forEach(function(r,i){if(r.id===id) at=i;});
    if(at<=0){toast('The first section has nothing before it to join',5000);return;}
    var prev=runs[at-1],me=runs[at];
    var a=lbSecParas(prev.id),b=lbSecParas(me.id);
    var k=a.length;
    /* the joined section's first paragraph starts a page, as it did */
    if(b[0]) b[0].pb=1;
    /* (its pages on the paper of the section they join, lbEnsure) */
    var ownPg=typeof lbSpOf==='function'&&lbSpOf(me.id).pg;
    for(var j=me.at;j<me.at+me.n;j++){
      if(prev.id) pres.slides[j].sec=prev.id; else delete pres.slides[j].sec;
      if(ownPg) delete pres.slides[j].page;
    }
    lbSecStore(prev.id,a.concat(b));
    if(pres.flows) delete pres.flows[id];
    if(pres.sections) delete pres.sections[id];
    lbAfterSecChange(prev.id,k);
    toast('Joined to “'+(prev.id?secName(prev.id):(pres.name||'the section before'))+'”',5000);
  }
  /* DELETE section `id`: its words and its pages */
  function lbSectionDelete(id){
    var runs=lbSecList();
    if(runs.length<2){toast('A logbook keeps at least one section',5000);return;}
    var me=null;
    runs.forEach(function(r){if(r.id===id) me=r;});
    if(!me) return;
    var words=lbWordsIn(textPage(lbFlowOf(id),0).t||'');
    askYes({title:'Delete this section?',
      what:'“'+(id?secName(id):(pres.name||'The first section'))+'” goes: '
        +words.toLocaleString()+' word'+(words===1?'':'s')+' on '
        +me.n+' page'+(me.n===1?'':'s')+'. Ctrl+Z brings it back.',
      ok:'Delete section',cancel:'Keep section'},function(yes){
      if(yes) lbSectionDrop(id);
    });
  }
  /* the section and its pages gone, unasked (Delete, and a section made
     a logbook of its own in the binder: folderMakeFrom) */
  function lbSectionDrop(id){
    var me=null;
    lbSecList().forEach(function(r){if(r.id===id) me=r;});
    if(!me) return;
    flushTextEdits();
    pres.slides.splice(me.at,me.n);
    if(id){
      if(pres.flows) delete pres.flows[id];
      if(pres.sections) delete pres.sections[id];
    } else {
      /* the first run had no id: the next section becomes it */
      var nx=lbSecList()[0];
      if(nx&&nx.id){
        var fl=lbFlowOf(nx.id);
        pres.flow={k:'text',text:fl.text||'',html:fl.html||''};
        if(!pres.flow.html) delete pres.flow.html;
        for(var j=nx.at;j<nx.at+nx.n;j++) delete pres.slides[j].sec;
        delete pres.flows[nx.id];delete pres.sections[nx.id];
        if(pres.lbpn) delete pres.lbpn[''];
        lbPnMove(nx.id,'');
        if(pres.lbsp) delete pres.lbsp[''];
        if(typeof lbSpMove==='function') lbSpMove(nx.id,'');
      }
    }
    if(cur>=pres.slides.length) cur=pres.slides.length-1;
    if(cur>=me.at&&cur<me.at+me.n) cur=Math.max(0,me.at-1);
    lbAfterSecChange(lbLiveKey(),null);
  }
  /* A section per Heading 1: a long document in one piece is cut where
     each chapter starts, each section named after its heading. Pages go
     with the words they hold (its own layout says which page each
     paragraph is on), so a picture stays beside its text, and the caret
     with the words it was in. */
  function lbSplitAtHeadings(){
    flushTextEdits();
    var made=0,lc=lbCaretKept(),
      at=lc?Object.assign({key:lc.key},lc.c||{a:lc.i,ao:0,b:lc.i,bo:0}):null;
    lbSecList().forEach(function(r0){
      var key=r0.id;
      for(var guard=0;guard<500;guard++){
        var ps=lbSecParas(key),k=-1;
        for(var i=1;i<ps.length;i++) if(ps[i].st==='h1'){k=i;break;}
        if(k<0) break;
        var L=lbLayoutOf(key),pp=L.pp||[],run=lbRunOf(key);
        var pIn=pp[k]==null?run.n-1:pp[k];
        /* the heading's own page goes to the new section when nothing of
           the old one is left on it */
        var prevPg=pp[k-1]==null?0:pp[k-1];
        var pg=run.at+(prevPg<pIn?pIn-1:pIn);
        var nm=paraPlain(ps[k].h).replace(/​/g,'').trim();
        var nid=lbSecSplit(key,k,pg,nm);
        if(!nid) break;
        made++;
        if(at&&at.key===key&&at.a>=k){at.key=nid;at.a-=k;at.b-=k;}
        lbCache={};
        key=nid;
      }
    });
    if(!made){
      /* each Heading 1 already starting its own section is not "none" */
      var heads=0;
      lbSecList().forEach(function(r1){
        var p0=lbSecParas(r1.id)[0];
        if(p0&&p0.st==='h1') heads++;
      });
      if(heads){
        toast('Each Heading 1 already starts its own section',5000);
        return;
      }
      toast('No Heading 1 found. Give chapter titles the Heading 1 style first',7000);
      return;
    }
    lbAfterSecChange(at?at.key:lbLiveKey(),at);
    toast(made+' new section'+(made===1?'':'s')+', one at each Heading 1',6000);
  }
  /* one section at a time: the presentations' setting (57e), said in a
     logbook's words */
  function lbApartOn(){return !!pzCfg().apart;}
  function lbApartToggle(){
    pzCfgSet({apart:!lbApartOn()});
    lbSecDoorsSync();
    refresh();
    /* the other sections' pages came or went round the one you are on: it
       is brought back into view */
    var live=stage.querySelector('.slide.sv-live');
    if(live) svReveal(live);
    toast(lbApartOn()
      ?'One section at a time. Click another in the thumbnails to go to it'
      :'Every section’s pages, one after another',6000);
  }
  /* (one section has no others to put away) */
  function lbSecDoorsSync(){
    var b=$('#lb-apart');
    if(!b) return;
    b.setAttribute('aria-pressed',String(lbApartOn()));
    b.disabled=!lbApartOn()&&lbSecList().length<2;
  }
  /* ---- The thumbnails' right-click menu, in a logbook's words --------- */
  function lbFilmMenu(i,ev,run){
    var old=$('#film-menu'); if(old) old.remove();
    var m=document.createElement('div');
    m.className='sh-menu film-menu';m.id='film-menu';
    function row(label,fn,title,icon){
      var b=document.createElement('button');
      b.className='dbtn vw-opt';
      if(icon) b.innerHTML=bic(icon)+' ';
      b.appendChild(document.createTextNode(label));
      if(title) b.title=title;
      b.addEventListener('click',function(e){
        e.stopPropagation();m.remove();fn();});
      m.appendChild(b);
      return b;
    }
    var key=run?run.id:lbKey(pres.slides[i]);
    var r=null;
    lbSecList().forEach(function(x){if(x.id===key) r=x;});
    var nm=key?secName(key):(pres.name||'The first section');
    if(!run){
      menuHead(m,'page '+(i+1));
      row('Go to this page',function(){go(i);},null,'film');
      spMenuRows(row,i);
      if(typeof lbVerMenuRows==='function') lbVerMenuRows(m,row,i);
    }
    menuHead(m,'this section — “'+nm+'”');
    if(key) row('Rename this section',function(){renameSection(key);},null,'pen');
    if(r&&key) row(r&&secFolded(key)?'▾ Expand':'▸ Collapse',
      function(){foldSection(key,!secFolded(key));});
    if(key){
      row('↑ Move this section up',function(){
        moveSection(key,-1);},
        'Its pages and its words, before the section above it');
      row('↓ Move this section down',function(){
        moveSection(key,1);},
        'Its pages and its words, after the section below it');
      row('Join to the section before',function(){lbSectionJoin(key);},
        'Take the section break away: its words follow the section above',
        'together');
    }
    row('A section per Heading 1',lbSplitAtHeadings,
      'Cut the logbook where each chapter starts','cut');
    if(lbApartOn()||lbSecList().length>1)
      row(lbApartOn()?'Show every section':'One section at a time',
      lbApartToggle,'Only the section you are in shows in the pages','film');
    /* a logbook of its own in the project */
    if(key&&lbSecList().length>1&&typeof folderMakeFrom==='function')
      row('Move to a new logbook'+(binderOn()?' in the project':''),function(){
        folderMakeSection(key);},
        'Move its pages to a new logbook','export');
    if(lbSecList().length>1)
      row('Delete this section and its '+(r?r.n:1)+' page'
        +((r?r.n:1)===1?'':'s'),function(){lbSectionDelete(key);},null,'minus');
    floatAt(m,ev);
  }
  function lbSecBoot(){
    var b=$('#lb-secbreak');
    if(b){
      b.addEventListener('mousedown',function(e){e.preventDefault();});
      b.addEventListener('click',lbSectionBreak);
    }
    var f=$('#film-lbsec');
    if(f){
      f.addEventListener('mousedown',function(e){e.preventDefault();});
      f.addEventListener('click',lbSectionBreak);
    }
    var h=$('#lb-sech1');
    if(h) h.addEventListener('click',lbSplitAtHeadings);
    var a=$('#lb-apart');
    if(a) a.addEventListener('click',lbApartToggle);
  }
