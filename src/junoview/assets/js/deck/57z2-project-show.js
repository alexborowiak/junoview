/* 57z2-project-show.js: a project shown to people.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- The project, presented ----
     Present on File control shows the project: a page made for people to
     look at (The page it opens on, below) fills the screen with nothing of
     the editor over it, and a file opened from it is shown the same way,
     as a tab in the row under the page (#proj-showbar). A presentation or
     a board is played. A logbook, a notes page, a note and the project's
     own pages are read (What is read, below): they are drawn, never opened
     in the editor, so nothing can be changed in the show. Escape, or the
     end of a file's show, goes back to File control. Escape there, End
     show or leaving full screen ends the project's show, on File control.
     It is one show: started In a window, or put in the window with F while
     a file is played (showWin, 51), it stays in the window from file to
     file. */
  /* {nm: the project, had: it began while the editor filled the screen,
     seen: the files played in it so far, at: {key, slide} where the next
     one is played from} */
  var pjShowSt=null;
  /* while the project's show itself changes mode, which is not the end
     of a file's show */
  var pjShowBusy=false;
  function pjShowOn(){return !!pjShowSt;}
  /* what the stylesheets ask: on the editor, and on the page around it */
  function pjShowMark(on){
    deckEl.classList.toggle('proj-show',on);
    document.body.classList.toggle('pj-shown',on);
  }
  /* what is played: a presentation or a board with a slide. `f`: a
     file's facts (presFacts). */
  function pjShowPlays(f){
    return !!f&&f.kind!=='notes'&&f.kind!=='logbook'&&f.kind!=='binder'
      &&f.slides>0;
  }
  function pjShowMode(m){
    pjShowBusy=true;
    try{setUIMode(m);}finally{pjShowBusy=false;}
  }
  /* is tab `key` read in the show, and not played? */
  function pjShowReads(key){
    return pjShowOn()&&(key.indexOf('d:')!==0
      ||!pjShowPlays(presFacts(key.slice(2))));
  }
  /* where file `deck` is played from: the slide an address names (`at`:
     visitGo, 57z3), else its first slide when it is first opened in the
     show, then where it was left (undefined) */
  function pjShowFrom(deck){
    var st=pjShowSt,d=folderDeck(deck),at=st&&st.at,seen;
    if(!st||!d) return undefined;
    st.at=null;
    seen=(st.seen||{})[deck];
    (st.seen||(st.seen={}))[deck]=1;
    if(at&&at.key==='d:'+deck)
      return Math.max(0,Math.min(d.slides.length-1,at.slide));
    return seen?undefined:pjfPlayed(d)[0]||0;
  }
  function pjShowStart(nm){
    if(pjShowSt||!nm||deckEl.hidden) return;
    flushTextEdits();
    /* a message of the editor's does not stay up over the show (typeof:
       a test lifts this alone) */
    if(typeof toastAway==='function'){toastAway();docToastAway();}
    var full=!!document.fullscreenElement;
    /* an editor that filled the screen gives the show its screen, and has
       it again afterwards, as with a file's show (showHadFull) */
    pjShowSt={nm:nm,had:editFull&&full&&!showWin};
    pjShowMark(true);
    if(editFull){
      editFull=false;deckEl.classList.remove('editfull');syncViewBtns();}
    try{
      if(showWin){if(full) document.exitFullscreen().catch(function(){});}
      /* Escape is the show's, as in a file's show */
      else if(full) showHoldEsc();
      else if(fullTarget().requestFullscreen) showFillScreen();
    }catch(err){}
    pjShowLaid();
  }
  /* The show's state let go, with what is on screen left as it is: the
     editor closing, or a file's show that went on into a file outside
     the project, which is that file's show from there. */
  function pjShowDrop(){
    var st=pjShowSt;
    if(!st) return;
    pjShowSt=null;
    pjShowMark(false);
    if(mode!=='view'||deckEl.hidden){
      showWin=false;
      try{
        if(st.had&&mode==='edit'&&!deckEl.hidden
           &&document.fullscreenElement){
          editFull=true;deckEl.classList.add('editfull');syncViewBtns();}
        if(document.fullscreenElement&&!editFull)
          document.exitFullscreen().catch(function(){});
        showFreeEsc();
      }catch(err){}
    }
    pjShowLaid();
    if(typeof visitSoon==='function') visitSoon();
  }
  function pjShowEnd(){
    var st=pjShowSt;
    if(!st) return;
    if(visitOn()){visitStay();return;}
    /* a file's show ends with the project's */
    if(mode==='view'&&!deckEl.hidden) pjShowMode('edit');
    pjShowDrop();
    /* it ends where it began */
    if(deckEl.hidden||binderOn()!==st.nm) return;
    if(!$('#deck-folder')) folderPage(st.nm);
    pjShowLaid();
  }
  /* back to File control, the show going on */
  function pjShowBack(){
    var st=pjShowSt;
    if(!st||deckEl.hidden||binderOn()!==st.nm) return;
    if(mode==='view') pjShowMode('edit');
    /* (what is read stays drawn under it, and is silent) */
    $$('.pjr-box .an-mediael').forEach(function(md){md.pause();});
    if(!$('#deck-folder')) folderPage(st.nm);
    pjShowLaid();
    pjfFocus();
  }
  /* A tab coming forward in the show (`key`; '' for none): a logbook, a
     notes page, a note or a page of the project's own is not opened
     inside another file's show. */
  function pjShowRest(key){
    if(!pjShowSt||mode!=='view') return;
    if(key.indexOf('d:')===0&&pjShowPlays(presFacts(key.slice(2)))) return;
    pjShowMode('edit');
  }
  /* a link to a note, followed in the show: the note is read, on a page of
     its own. True: taken. */
  function pjShowNote(id){
    var st=pjShowSt,b=st&&binderRec(st.nm),g=b&&jnById(id);
    if(!b) return false;
    if(g&&!g.note.bin&&b.members.some(function(m){return m.deck===g.page;}))
      projTabShow(st.nm,jnTabKey(g.page,id));
    else toast('That note is not in this project',5000);
    return true;
  }
  /* the file brought forward is played, where it is one that is */
  function pjShowPlay(){
    if(!pjShowSt||deckEl.hidden||!pres) return;
    if(mode!=='view'&&!projUp()&&pjShowPlays(presFactsOf(pres)))
      pjShowMode('view');
    pjShowLaid();
  }
  /* the rows the show takes away, and gives back, move everything fitted
     under them */
  function pjShowLaid(){
    pjShowDraw();
    if(deckEl.hidden) return;
    if(!pjShowSt&&mode==='edit'){
      fitQat();fitEditRibbon();
    }
    var ov=$('#deck-folder');
    if(ov){
      /* the page for people comes and goes with the show */
      if(ov.classList.contains('pjf')!==!!pjShowSt) folderPageDraw();
      folderPageFit();
    }
    var pg=$('#deck-pfile');
    if(pg){
      /* ...and so does what is read. (A file read in the show was never
         opened in the editor: with the show over, that is File control) */
      if(pg.classList.contains('pjr')!==!!pjShowSt) projPageDraw();
      projPageFit();
    }
    applyZoom();
  }
  /* The row under the page: File control, the project's open files, End
     show. Drawn again only when what it shows has changed. */
  var pjShowWas='',pjShowLook=0;
  function pjShowDraw(){
    var bar=$('#proj-showbar');
    if(!bar) return;
    var st=pjShowSt,on=!!st&&!deckEl.hidden&&binderOn()===st.nm;
    if(bar.hidden===on) bar.hidden=!on;
    if(!on){
      pjShowWas='';
      /* the project gone from the screen: looked at once the task is
         over, since no project is on screen midway through a change of
         file */
      if(st&&!pjShowLook) pjShowLook=setTimeout(function(){
        pjShowLook=0;
        var s=pjShowSt;
        if(s&&(deckEl.hidden||binderOn()!==s.nm)) pjShowDrop();
      },0);
      return;
    }
    var up=!!$('#deck-folder'),
      sig=[st.nm,up,pres&&pres.name,projTabsSig(),jnTabCur(),visitMine(),
        lsGet('junoview:tab-colors')||''].join('\u0001');
    if(sig===pjShowWas) return;
    pjShowWas=sig;
    var fc=$('#psb-files'),host=$('#psb-tabs'),tabs=shtList();
    fc.setAttribute('aria-pressed',String(up));
    visitRow(up?'':(tabs.filter(function(t){return t.on;})[0]||{}).key||'');
    host.innerHTML='';
    tabs.forEach(function(t){
      /* with File control up, File control is the tab on screen */
      var lit=!!t.on&&!up,b=shtTab(t,'');
      b.classList.toggle('on',lit);
      b.setAttribute('aria-selected',String(lit));
      b.tabIndex=0;
      b.addEventListener('click',function(){
        if(lit) return;
        projTabShow(st.nm,t.key);
      });
      host.appendChild(b._wrap);
    });
    var now=host.querySelector('.sht-tab.on');
    if(now) now.scrollIntoView({block:'nearest',inline:'nearest'});
  }

  /* ---- The page it opens on ----
     File control as people see it: the project's name, a line about it and
     its files, each opened by a press. It is drawn on File control's own
     page (folderPageDraw), in the look chosen on the Present tab, which
     the project's record keeps (`look`, and `about` for the line):
       ''      cards: each file's first slide, with its name under it
       'list'  a contents page: the names, large, and what each one is
       'spot'  the names down the side, and the one pointed at shown large
     Nothing on it changes the project: it has no menu, no ticks and no
     drags, and File control's own keys, paste and drops rest (pjfKey). */
  var PJF_LOOKS=[['','Cards'],['list','Contents'],['spot','Spotlight']];
  /* What the page lists, as data and pure: [{dir, items}], the files at
     the top of the project first, then each folder's. Files are in the
     order they are presented in, then albums, pictures and the rest;
     folders in the order of the first file found in them. Left out: a file
     hidden from the tabs, one that is not here (o.kindOf gives null) or is
     a project itself, and what the project makes files with (its brand
     kits and templates). */
  function pjfModel(b,o){
    var at={},out=[];
    function put(dir,it){
      if(!at[dir]){at[dir]={dir:dir,items:[]};out.push(at[dir]);}
      at[dir].items.push(it);
    }
    (b.members||[]).forEach(function(m){
      var kind=o.kindOf(m.deck);
      if(m.hide||kind==null||kind==='binder') return;
      put(m.loc||'',{key:'d:'+m.deck,deck:m.deck,kind:kind||'deck',
        name:binderShort(b.name,m)});
    });
    (b.albums||[]).forEach(function(a){
      if(a.pics.length) put(a.loc||'',{key:'a:'+a.id,id:a.id,kind:'album',
        name:a.name,n:a.pics.length});
    });
    (b.files||[]).forEach(function(f){
      if(kitIsFile(f)||tplIsFile(f)) return;
      put(projParent(f.path),{key:'f:'+f.id,id:f.id,kind:projKindOf(f),
        name:projBase(f.path),path:f.path});
    });
    return out.filter(function(g){return !g.dir;})
      .concat(out.filter(function(g){return g.dir;}));
  }
  /* the kind of file `dk`, '' a presentation; null, it is not here */
  function pjfKindOf(dk){
    var f=binderMemberHere(dk)?presFacts(dk):null;
    return f?presKind(f)||'':null;
  }
  /* is there anything for the page to show? */
  function pjfAny(nm){
    var b=binderRec(nm);
    return !!b&&pjfModel(b,{kindOf:pjfKindOf}).length>0;
  }
  /* the slides of `d` a show of it plays, by index */
  function pjfPlayed(d){
    var out=[];
    ((d&&d.slides)||[]).forEach(function(s,i){
      if(s&&!s.hide&&!slideIsAltOf(d,i)) out.push(i);});
    return out;
  }
  /* what an item is, in words */
  function pjfSay(it){
    if(it.kind==='album') return it.n+' picture'+(it.n===1?'':'s');
    if(!it.deck) return it.kind==='image'?'Picture'
      :it.kind==='bib'?'References':fdpFileKind(it.path);
    var d=folderDeck(it.deck),k=it.kind==='deck'?'':it.kind,
      n=k?fdpCountOf(d,k):pjfPlayed(d).length;
    return k==='starboard'?'Starboard'
      :(k?fdpKindName(k):'Presentation')+', '+n+' '+fdpUnit(k,n);
  }
  function pjfIcon(it){
    var ic=fdpEl('span','pjf-ic');
    ic.dataset.kind=it.kind;
    ic.innerHTML=it.deck?(it.kind!=='deck'&&kindIconOf(it.kind))||bic('present')
      :bic(it.kind==='album'?'album':it.kind==='image'?'image'
        :it.kind==='bib'?'quote':'text');
    return ic;
  }
  /* ---- A file's picture ----
     Drawn as the file is shown: a presentation's first slide, a board at
     its starting point, the top of a logbook's first page, a notes page's
     first notes, a picture, an album's first pictures, the first lines of
     anything else. Each is drawn once it comes near the window (pjfSoon),
     and fitted to its box again whenever the page changes size (pjfFit). */
  function pjfSlide(host,d,k,paper){
    var s=d.slides[k];
    if(!s) return;
    var g=lkWith(d,function(){
      var bg=pageBgOf(s);
      return {nat:svPageSize(s),bg:bg,light:pageIsLight(bg)};});
    var ar=g.nat[0]/g.nat[1],
      slot=lkEl('sv-pic lk-pic pjf-slide'+(paper?' is-paper':'')
        +(ar<16/9-.01?' is-tall':'')+(g.light?' page-light':''),host);
    slot.style.setProperty('--page-bg',g.bg);
    slot.style.background=g.bg;
    slot.style.aspectRatio=g.nat[0]+' / '+g.nat[1];
    var pg=lkEl('print-page',slot);
    pg.style.width=g.nat[0]+'px';pg.style.height=g.nat[1]+'px';
    slot._pw=g.nat[0];
    pjfFitOne(slot);
    lkPaint(d,s,k,pg,g.nat);
  }
  function pjfFitOne(slot){
    var w=slot.clientWidth;
    if(w) slot.firstElementChild.style.zoom=(w/slot._pw).toFixed(4);
  }
  function pjfFace(host,nm,it){
    host.innerHTML='';host._it=it;host._w=host.clientWidth;
    host.dataset.kind=it.kind;
    var d=it.deck&&folderDeck(it.deck);
    if(it.deck&&!d) return;
    if(it.kind==='starboard'){if(d.slides[0]) lkBoard(host,d);}
    else if(it.kind==='notes') host.appendChild(jnMini(d,9));
    else if(d) pjfSlide(host,d,it.kind==='logbook'?0:pjfPlayed(d)[0]||0,
      it.kind==='logbook');
    else if(it.kind==='image') pjfPics(host,[it.id]);
    else if(it.kind==='album') pjfPics(host,albGet(nm,it.id).pics.slice(0,4));
    else {
      var f=projFile(nm,it.id),x;
      if(!f) return;
      if(it.kind==='bib'){
        x=lkEl('pjf-lines',host);
        var got=bibParse(f.text||'').entries;
        Object.keys(got).sort().slice(0,5).forEach(function(k){
          x.appendChild(fdpEl('p','',bibFormat(got[k])));});
      } else pjfWords(lkEl('pjf-lines',host),f,1200);
    }
  }
  /* a text file's words: a Markdown file's as they are meant to look
     (notesHtml, which escapes what it is given), any other's as they are */
  function pjfWords(host,f,max){
    var t=fdpPvWords(f,max);
    if(/\.(md|markdown)$/i.test(f.path||'')){
      host.classList.add('pjf-md');host.innerHTML=notesHtml(t);
      if(typeof typeset==='function') typeset(host);
    } else host.appendChild(fdpEl('pre','',t));
  }
  function pjfPics(host,ids){
    host.classList.toggle('is-many',ids.length>1);
    ids.forEach(function(id){
      var im=document.createElement('img');im.alt='';im.draggable=false;
      host.appendChild(im);
      projBlobGet(id).then(function(s){if(s) im.src=s;});
    });
  }
  /* What is drawn as it comes near the window of `root`, one a frame:
     {add(box, draw), end()} */
  function pjNear(root){
    var due=[],busy=0;
    function next(){
      var h=due.shift();
      busy=0;
      if(h&&h.isConnected&&h._todo){
        var go=h._todo;h._todo=null;
        try{go();}catch(err){
          if(window.console) console.error('Junoview: a picture of a file '
            +'could not be drawn',err);}
      }
      if(due.length) busy=requestAnimationFrame(next);
    }
    var io=new IntersectionObserver(function(es){
      es.forEach(function(e){
        if(!e.isIntersecting) return;
        io.unobserve(e.target);due.push(e.target);});
      if(due.length&&!busy) busy=requestAnimationFrame(next);
    },{root:root,rootMargin:'300px 0px'});
    return {add:function(box,draw){box._todo=draw;io.observe(box);},
      end:function(){io.disconnect();due=[];}};
  }
  var pjfNear=null;
  function pjfSoon(host,nm,it){
    if(pjfNear) pjfNear.add(host,function(){pjfFace(host,nm,it);});
  }
  function pjfWatch(on){
    var ov=$('#deck-folder');
    if(pjfNear) pjfNear.end();
    pjfNear=on&&ov?pjNear(ov):null;
  }
  /* the page has changed size (folderPageFit) */
  function pjfFit(){
    $$('#deck-folder.pjf .pjf-pic').forEach(function(h){
      if(!h._it||Math.abs(h.clientWidth-h._w)<1) return;
      /* a board is placed by the size of its box */
      if(h._it.kind==='starboard'){pjfFace(h,fdpName(),h._it);return;}
      h._w=h.clientWidth;
      $$(':scope>.pjf-slide',h).forEach(pjfFitOne);
    });
  }
  /* ---- The three looks ---- */
  /* the file last opened from the page, and how far down it was: come back
     to, the page is as it was left */
  var pjfAt={nm:'',key:'',top:0};
  function pjfOpen(nm,key){
    pjfAt={nm:nm,key:key,top:($('#deck-folder')||{}).scrollTop||0};
    projTabShow(nm,key);
  }
  function pjfItem(cls,nm,it){
    var b=document.createElement('button');
    b.type='button';b.className='pjf-item '+cls;
    b.dataset.key=it.key;b.dataset.kind=it.kind;
    b.addEventListener('click',function(){pjfOpen(nm,it.key);});
    return b;
  }
  function pjfText(b,it){
    var t=fdpEl('span','pjf-t');
    t.appendChild(fdpEl('span','pjf-nm',it.name));
    var s=fdpEl('span','pjf-n');
    s.appendChild(pjfIcon(it));
    s.appendChild(document.createTextNode(pjfSay(it)));
    t.appendChild(s);
    b.appendChild(t);
  }
  function pjfPic(it){
    var p=fdpEl('span','pjf-pic');p.dataset.kind=it.kind;
    return p;
  }
  function pjfHead(dir){
    return fdpEl('h2','pjf-h',dir.split('/').join(' / '));
  }
  /* how many pictures of one folder the cards show before the rest are one
     press away, on the page of every picture */
  var PJF_PICS=12;
  function pjfCards(host,nm,groups){
    /* as many cards side by side as fill the row, up to four: the most any
       folder has, or half of them */
    var most=Math.max.apply(null,[1].concat(groups.map(function(g){
      return g.items.filter(function(x){return x.kind!=='image';}).length;})));
    host.style.setProperty('--pjf-cols',most<3?2:most===5||most===6?3
      :Math.min(4,most));
    groups.forEach(function(g){
      var sec=fdpEl('section','pjf-sec'),
        pics=g.items.filter(function(x){return x.kind==='image';}),
        rest=g.items.filter(function(x){return x.kind!=='image';});
      if(g.dir) sec.appendChild(pjfHead(g.dir));
      if(rest.length){
        var grid=fdpEl('div','pjf-grid');
        rest.forEach(function(it){
          var c=pjfItem('pjf-card',nm,it),p=pjfPic(it);
          c.appendChild(p);pjfText(c,it);
          grid.appendChild(c);pjfSoon(p,nm,it);
        });
        sec.appendChild(grid);
      }
      if(pics.length){
        var wall=fdpEl('div','pjf-wall'),
          some=pics.length>PJF_PICS?pics.slice(0,PJF_PICS-1):pics;
        some.forEach(function(it){
          var c=pjfItem('pjf-shot',nm,it),p=pjfPic(it);
          c.title=it.name;c.setAttribute('aria-label',it.name);
          c.appendChild(p);wall.appendChild(c);pjfSoon(p,nm,it);
        });
        if(some.length<pics.length){
          var more=pjfItem('pjf-shot pjf-more',nm,{key:'g:images',
            kind:'image'});
          more.appendChild(fdpEl('span','',(pics.length-some.length)
            +' more pictures'));
          wall.appendChild(more);
        }
        sec.appendChild(wall);
      }
      host.appendChild(sec);
    });
  }
  function pjfList(host,nm,groups){
    var n=0;
    groups.forEach(function(g){
      if(g.dir) host.appendChild(pjfHead(g.dir));
      var ol=fdpEl('div','pjf-rows');
      g.items.forEach(function(it){
        var r=pjfItem('pjf-row',nm,it);
        n++;
        r.appendChild(fdpEl('span','pjf-no',String(n)));
        r.appendChild(fdpEl('span','pjf-nm',it.name));
        var s=fdpEl('span','pjf-n',pjfSay(it));
        s.insertBefore(pjfIcon(it),s.firstChild);
        r.appendChild(s);
        ol.appendChild(r);
      });
      host.appendChild(ol);
    });
  }
  /* the picture of each file is drawn the first time it is pointed at,
     and kept while the page is up */
  function pjfSpot(host,nm,groups){
    var side=fdpEl('div','pjf-names'),big=fdpEl('div','pjf-big'),kept={},
      first=null;
    function show(it,row){
      if(big.dataset.key===it.key) return;
      big.dataset.key=it.key;
      $$('.pjf-row',side).forEach(function(r){
        r.classList.toggle('is-now',r===row);});
      var p=kept[it.key];
      if(!p){
        p=kept[it.key]=pjfItem('pjf-shown',nm,it);
        p.tabIndex=-1;p.setAttribute('aria-hidden','true');
        p.appendChild(pjfPic(it));
      }
      big.replaceChildren(p);
      var pic=p.firstElementChild;
      if(!pic._it) pjfFace(pic,nm,it); else pjfFit();
    }
    groups.forEach(function(g){
      if(g.dir) side.appendChild(pjfHead(g.dir));
      g.items.forEach(function(it){
        var r=pjfItem('pjf-row',nm,it);
        pjfText(r,it);
        r.addEventListener('pointerenter',function(){show(it,r);});
        r.addEventListener('focus',function(){show(it,r);});
        side.appendChild(r);
        if(!first||(pjfAt.nm===nm&&pjfAt.key===it.key))
          first=function(){show(it,r);};
      });
    });
    host.appendChild(side);host.appendChild(big);
    if(first) first();
  }
  /* File control's page, drawn for people (folderPageDraw, in the show) */
  function pjfDraw(col,nm,b){
    var ov=$('#deck-folder'),
      had=ov.classList.contains('pjf')?ov.scrollTop
        :pjfAt.nm===nm?pjfAt.top:0;
    var look=PJF_LOOKS.some(function(l){return l[0]===b.look;})?b.look:'',
      groups=pjfModel(b,{kindOf:pjfKindOf});
    ov.classList.add('pjf');ov.dataset.look=look||'cards';
    ov.setAttribute('aria-label',b.name);
    pjfWatch(true);
    col.innerHTML='';
    var hd=fdpEl('header','pjf-hd');
    hd.appendChild(fdpEl('h1','pjf-name',b.name));
    if(b.about) hd.appendChild(fdpEl('p','pjf-about',b.about));
    if(visitSay()) hd.appendChild(fdpEl('p','pjf-from',visitSay()));
    col.appendChild(hd);
    var body=fdpEl('div','pjf-body');
    col.appendChild(body);
    (look==='list'?pjfList:look==='spot'?pjfSpot:pjfCards)(body,nm,groups);
    ov.scrollTop=had;
  }
  /* ...and File control's own again */
  function pjfOff(ov){
    if(!ov||!ov.classList.contains('pjf')) return;
    ov.classList.remove('pjf');delete ov.dataset.look;
    ov.setAttribute('aria-label','File control');
    pjfWatch(false);
  }
  /* the keys start on the file that was opened last */
  function pjfFocus(){
    if(!pjfAt.key||pjfAt.nm!==fdpName()) return;
    $$('#deck-folder.pjf .pjf-item').some(function(x){
      if(x.dataset.key!==pjfAt.key||x.tabIndex<0) return false;
      x.focus({preventScroll:true});return true;});
  }
  /* The page's keys: the arrows, Home and End go from file to file, Enter
     opens one, Escape ends the show. No other key is File control's. */
  function pjfKey(e){
    var k=e.key,ctrl=e.ctrlKey||e.metaKey||e.altKey;
    if(k==='Escape'){
      e.preventDefault();e.stopPropagation();pjShowEnd();return;}
    if(!ctrl&&k==='F5'){e.preventDefault();e.stopPropagation();return;}
    if(fileKey(e)) return;
    e.stopPropagation();
    if(ctrl||e.shiftKey||!/^(Arrow(Up|Down|Left|Right)|Home|End)$/.test(k))
      return;
    var its=$$('#deck-folder.pjf .pjf-item').filter(function(x){
        return x.tabIndex>=0;}),
      at=its.indexOf(document.activeElement),
      to=its[fdpGridNext(its.map(function(x){
        var r=x.getBoundingClientRect();return {l:r.left,t:r.top};}),at,k)];
    e.preventDefault();
    if(!to) return;
    to.focus({preventScroll:true});
    to.scrollIntoView({block:'nearest'});
  }

  /* ---- What is read ----
     A file of the show that is not played: a logbook's pages one under
     the next, a notes page's notes, one note, a picture, an album, the
     sources of a references file, a text file. Each is drawn from the file
     on the project's own page (projPageDraw), so there is nothing on it to
     type in or drag, and nothing to press but its links and pictures. */
  var pjRead=null;    /* {key, w, end}: what the page on screen lets go of */
  /* is the show on, and the file, note or picture behind `key` here? */
  function pjReadGot(bn,key){
    if(!pjShowOn()) return false;
    var k=key.slice(0,2),id=key.slice(2);
    return key==='g:images'||!!(k==='a:'?albGet(bn,id):k==='d:'?folderDeck(id)
      :k==='n:'?jnTabNote(key):projFile(bn,id));
  }
  function pjReadOff(ov){
    if(pjRead&&pjRead.end) pjRead.end();
    pjRead=null;
    ov.classList.remove('pjr');
  }
  function pjReadDraw(ov,bn,key){
    var was=pjRead,box=ov.firstElementChild,
      part=was&&was.key===key&&box&&box.scrollHeight?box.scrollTop
        /box.scrollHeight:0;
    if(was&&was.end) was.end();
    ov.classList.add('pjr');
    ov.innerHTML='';ov.__jvKey=key;
    box=fdpEl('div','pjr-box');box.tabIndex=-1;
    ov.appendChild(box);
    pjRead={key:key,w:box.clientWidth,end:null};
    /* (its links and pictures alone are pressed: pjReadPress) */
    ['click','pointerdown','mousedown','dblclick'].forEach(function(t){
      box.addEventListener(t,function(e){pjReadPress(e,bn);},true);});
    var d=key.indexOf('d:')===0?folderDeck(key.slice(2)):null,p;
    if(d&&presKind(d)==='logbook'&&(d.slides||[]).length){
      p={name:binderShort(bn,{deck:d.name})};
      pjRead.end=(lkSlides(box,d,0,0,null,pjReadClips)||{}).end;
    } else {
      p=pjReadPart(bn,key,d,box);
      var col=lkEl('pjr-col',box),h=fdpEl('header','pjr-h');
      h.appendChild(fdpEl('h1','',p.name));
      if(p.say) h.appendChild(fdpEl('p','',p.say));
      col.appendChild(h);
      col.appendChild(p.el);
    }
    ov.setAttribute('aria-label',p.name);
    if(part) box.scrollTop=part*box.scrollHeight;
    try{box.focus({preventScroll:true});}catch(err){}
  }
  /* a logbook's film or sound is played from its page, by its own
     controls */
  function pjReadClips(page){
    $$('.an-mediael',page).forEach(function(md){
      md.muted=md.defaultMuted;md.controls=true;});
  }
  /* Where in logbook `d` the heading or the bookmark a link names is
     (`to`: the link's data-to, 57o2): the index of its page; -1, it is not
     there */
  function pjReadPlace(d,to){
    var nm=to.slice(2),bm=to.charAt(0)==='b',at=-1;
    lkWith(d,function(){
      lbSecList().some(function(r){
        var f=lbFlowOf(r.id),pi=-1;
        parasFrom(f,f.text,f.html||'').some(function(p,i){
          if(bm?String(p.h||'').indexOf('data-bm="'+nm+'"')>=0
             :refNames(p.lbl).indexOf(nm)>=0) pi=i;
          return pi>=0;});
        if(pi>=0) at=r.at+Math.min(Math.max(0,r.n-1),
          (lbLayoutOf(r.id).pp||[])[pi]||0);
        return at>=0;});
    });
    return at;
  }
  /* ...and gone to: its page, and then the place on it, once the page is
     drawn */
  function pjReadGo(box,d,to){
    var pg=box.children[to?pjReadPlace(d,to):-1],left=60;
    if(!pg){
      toast('The place this link went to is no longer here',4000);return;}
    pg.scrollIntoView({block:'start'});
    (function look(){
      var nm=to.slice(2),el=$$(to.charAt(0)==='b'?'[data-bm]':'[data-lbl]',pg)
        .filter(function(x){return x.dataset.bm===nm
          ||refNames(x.dataset.lbl).indexOf(nm)>=0;})[0];
      if(el) pjReadShow(box,el.closest('p')||el);
      else if(left--&&pg.isConnected) requestAnimationFrame(look);
    })();
  }
  /* what a link went to: in the window, and marked for a moment */
  function pjReadShow(box,el){
    var R=box.getBoundingClientRect(),r=el.getBoundingClientRect(),room=28;
    if(r.top<R.top+room||r.bottom>R.bottom-room
       ||r.top>R.top+R.height*.6) box.scrollTop+=r.top-R.top-room;
    el.classList.add('jn-here');
    setTimeout(function(){el.classList.remove('jn-here');},2400);
  }
  /* the page has changed size: a logbook's pages are drawn at its width */
  var pjReadT=0;
  function pjReadFit(){
    var box=$('#deck-pfile.pjr>.pjr-box');
    if(!box||!pjRead||!box.classList.contains('tab-look-slides')
       ||Math.abs(box.clientWidth-pjRead.w)<2) return;
    clearTimeout(pjReadT);
    pjReadT=setTimeout(function(){
      if(pjShowOn()&&projPageKey) projPageDraw();},120);
  }
  /* what is read for `key`: {name, say, el}. `d`: its deck, if it is one;
     `box`: the page, for what is drawn as it comes near. */
  function pjReadPart(bn,key,d,box){
    var k=key.slice(0,2),id=key.slice(2),el,ids;
    if(k==='n:'||(d&&presKind(d)==='notes')){
      var one=k==='n:'?jnTabNote(key):null,
        page=one?jnTabParse(key).page:d.name,ns=one?[one]:pjReadNotes(d);
      el=fdpEl('div','pjr-notes jn'+(one?' is-one':''));
      ns.forEach(function(n){el.appendChild(pjReadNote(page,n,!!one));});
      return {name:one?jnName(one):binderShort(bn,{deck:page}),el:el,
        say:one?'':ns.length+' note'+(ns.length===1?'':'s')};
    }
    if(key==='g:images'||k==='a:'){
      ids=k==='a:'?albGet(bn,id).pics.map(function(p){return {id:p};})
        :projImageRows(bn).map(function(r){
          return r.k==='file'?{id:r.f.id}:{src:r.src,name:r.fname};});
      return {name:k==='a:'?albGet(bn,id).name:'All images',
        say:ids.length+' picture'+(ids.length===1?'':'s'),
        el:pjReadPics(bn,ids,box)};
    }
    var f=k==='f:'?projFile(bn,id):null,kind=f?projKindOf(f):'';
    if(kind==='image'){
      box.classList.add('is-pic');
      return {name:projBase(f.path),el:pjReadPic(f)};
    }
    if(kind==='bib'){
      var got=bibParse(f.text||'').entries,ls=Object.keys(got).map(
        function(x){return bibFormat(got[x]);}).sort(function(a,b){
        return a.localeCompare(b);});
      el=fdpEl('div','pjr-refs');
      ls.forEach(function(x){el.appendChild(fdpEl('p','',x));});
      jnLinkify(el);
      return {name:projBase(f.path),el:el,
        say:ls.length+' source'+(ls.length===1?'':'s')};
    }
    if(f&&!kitIsFile(f)&&!tplIsFile(f)&&fdpPvWords(f)){
      el=fdpEl('div','pjr-words');pjfWords(el,f,0);
      return {name:projBase(f.path),el:el,say:fdpFileKind(f.path)};
    }
    var p=null;
    try{p=fdpPvPart(bn,key);}catch(err){}
    return p||fdpPvNone(bn,key)||{name:'File',el:fdpEl('div')};
  }
  /* a notes page's notes in the order they are read: the pinned first */
  function pjReadNotes(d){
    var ns=jnPick(d.cards,{view:'notes'});
    return ns.filter(function(n){return n.pin;})
      .concat(ns.filter(function(n){return !n.pin;}));
  }
  /* pictures side by side, all of them, each opened by a press */
  function pjReadPics(bn,list,box){
    var w=fdpEl('div','pjr-pics'),near=pjNear(box);
    pjRead.end=near.end;
    list.forEach(function(p){
      var f=p.id&&projFile(bn,p.id),b=fdpEl(f?'button':'span','pjr-shot'),
        im=document.createElement('img'),name=f?projBase(f.path):p.name||'';
      im.alt=name;im.draggable=false;
      if(name) b.title=name;
      if(f){b.type='button';b.dataset.pf=p.id;
        if(f.w&&f.h) b.style.aspectRatio=f.w+' / '+f.h;}
      b.appendChild(im);w.appendChild(b);
      im.addEventListener('load',function(){b.style.aspectRatio='';});
      near.add(b,function(){
        if(p.src) im.src=p.src;
        else projBlobGet(p.id).then(function(s){if(s) im.src=s;});
      });
    });
    return w;
  }
  /* one picture, as large as the window has room for, and no more than
     three times its own size */
  function pjReadPic(f){
    var w=fdpEl('div','pjr-pic'),im=document.createElement('img');
    im.alt=projBase(f.path);im.draggable=false;
    im.addEventListener('load',function(){
      if(!im.naturalWidth||/svg/i.test(f.type||'')) return;
      im.style.maxWidth=im.naturalWidth*3+'px';
      im.style.maxHeight=im.naturalHeight*3+'px';});
    w.appendChild(im);
    projBlobGet(f.id).then(function(s){if(s) im.src=s;});
    return w;
  }
  /* one note, whole, with nothing on it to tick or write in */
  function pjReadNote(page,n,bare){
    var c=jnEl('article','jn-card pjr-note'+(n.pin?' is-pin':''));
    c.dataset.id=n.id;
    jnPaint(c,n.color);
    var w=jnEl('div','jn-words'),t=String(n.title||'').trim();
    (n.pics||[]).forEach(function(p){
      var im=jnEl('img','pjr-npic');im.alt=p.alt||'';im.src=p.src;
      c.appendChild(im);});
    if(!bare&&(t||n.day)){
      var h=jnEl('h2','jn-title');
      if(t&&n.th) h.innerHTML=jnTitleHtml(n);
      else h.textContent=t||jnDayTitle(n.day);
      w.appendChild(h);
    }
    if(n.items){
      var ul=jnEl('ul','jn-cl');
      n.items.forEach(function(i){
        var li=jnEl('li','jn-ci'+(i.l?' sub':'')+(i.c?' on':'')),
          ck=jnEl('span','jn-ck'+(i.c?' on':''));
        ck.innerHTML=bic('tick');li.appendChild(ck);
        var s=jnEl('span','jn-ci-t');
        if(i.h) s.innerHTML=jnItemMarkup(i); else s.textContent=i.t;
        li.appendChild(s);ul.appendChild(li);
      });
      jnLinkify(ul);w.appendChild(ul);
    } else if(String(n.text||'').trim()){
      var b=jnEl('div','jn-body');
      b.innerHTML=jnParasMarkup(jnBodyParas(n));
      if(typeof jnCodeFace==='function') jnCodeFace(b);
      jnLinkify(b);
      w.appendChild(b);
      if(typeof typeset==='function') typeset(b);
    }
    jnCardProps(w,page,n);
    c.appendChild(w);
    return c;
  }
  /* A press on a page that is read. What is drawn on it are pictures of
     controls, so none of them hears the press but a code box's Copy; words
     can be selected. A link goes where a show's does (followLink): to a
     page or a place of the same logbook or a note of the same notes page,
     by going to it, and else to its address. A picture of an album or of
     All images opens. */
  function pjReadPress(e,bn){
    if(e.target.closest&&e.target.closest('.jn-cbb,.an-mediael')) return;
    e.stopPropagation();
    if(e.type!=='click') return;
    e.preventDefault();
    var t=e.target,box=e.currentTarget,
      a=t.closest&&t.closest('a,.an-linked');
    if(a){
      var sid=a.getAttribute('data-sid'),jn=a.getAttribute('data-jn'),
        d=pjRead.key.indexOf('d:')===0?folderDeck(pjRead.key.slice(2)):null,
        h=mdHref(a.getAttribute('href')||a.getAttribute('data-href')||''),to=null;
      if(jn){
        to=$$('.pjr-note',box).filter(function(x){
          return x.dataset.id===jn;})[0];
        if(to) pjReadShow(box,to); else pjShowNote(jn);
        return;
      }
      if(d&&a.hasAttribute('data-to')){
        pjReadGo(box,d,lbToOk(a.getAttribute('data-to')));return;}
      if(sid&&d){
        folderSidsOf(d).some(function(s,i){
          if(s!==sid) return false;
          to=box.children[i];return true;});
      }
      if(to) to.scrollIntoView({behavior:'smooth',block:'start'});
      else if(h&&h.charAt(0)!=='#'&&!learnFollow(h))
        window.open(h,'_blank','noopener,noreferrer');
      return;
    }
    var pic=t.closest&&t.closest('[data-pf]');
    if(pic) projTabShow(bn,'f:'+pic.dataset.pf);
  }
  /* its keys: Escape goes back to File control, and the keys that scroll a
     page scroll it wherever the focus is */
  function pjReadKey(e){
    var k=e.key,box=$('#deck-pfile.pjr>.pjr-box'),t=e.target;
    /* a menu, a question or a field over the page has keys of its own, and
       Enter and Space press the button or link that has the keyboard */
    if((typeof overlayStack!=='undefined'&&overlayStack.length)
       ||sheetHolds(e)||(t&&t.closest&&(t.closest('input,textarea,select,'
         +'[contenteditable="true"],[role="dialog"],#ask-dlg,.sh-menu')
         ||(/^(Enter| )$/.test(k)
           &&t.closest('button,a[href],[role="link"],summary'))))) return;
    if(k==='Escape'){
      if(e.defaultPrevented) return;
      e.preventDefault();e.stopPropagation();pjShowBack();return;}
    if(k==='F5'&&!e.ctrlKey&&!e.metaKey){
      e.preventDefault();e.stopPropagation();return;}
    if(fileKey(e)) return;
    e.stopPropagation();
    if(!box||e.ctrlKey||e.metaKey||e.altKey) return;
    var h=box.clientHeight,by={ArrowDown:60,ArrowUp:-60,PageDown:h*.9,
      PageUp:-h*.9,' ':e.shiftKey?-h*.9:h*.9}[k];
    if(k==='Home') box.scrollTop=0;
    else if(k==='End') box.scrollTop=box.scrollHeight;
    else if(by) box.scrollTop+=by;
    else return;
    e.preventDefault();
  }

  /* ---- The look, chosen ----
     On File control's Present tab (deck.html #pr-look), each a step of its
     Undo. */
  function pjLookSet(nm,look){
    var b=binderRec(nm);
    if(!b||(b.look||'')===look) return;
    projStep(nm,'The look when presenting',function(){
      return projEdit(nm,function(r){r.look=look;return true;});});
    pjLookSync();
  }
  function pjLookSync(){
    var g=$('#pr-look'),b=g&&!g.hidden&&binderRec(fdpName());
    if(!b) return;
    $$('[data-look]',g).forEach(function(x){
      x.setAttribute('aria-pressed',String(x.dataset.look===(b.look||'')));});
    $('#pr-about').title=b.about?'Under the name: '+b.about
      :'Write a line to show under the project\u2019s name';
  }
  function pjAboutAsk(nm){
    var b=binderRec(nm);
    if(!b) return;
    askText({title:'About the project',value:b.about||'',ok:'Save',
      note:'Shown under its name when you present it'},function(v){
      if(v==null) return;
      v=String(v).trim();
      if(v===(b.about||'')) return;
      projStep(nm,'The line about the project',function(){
        return projEdit(nm,function(r){r.about=v;return true;});});
      pjLookSync();
    });
  }
  function pjLookBoot(){
    var g=$('#pr-look');
    if(!g) return;
    $$('[data-look]',g).forEach(function(x){
      x.addEventListener('click',function(){
        pjLookSet(fdpName(),x.dataset.look);});});
    $('#pr-about').addEventListener('click',function(){
      pjAboutAsk(fdpName());});
  }
