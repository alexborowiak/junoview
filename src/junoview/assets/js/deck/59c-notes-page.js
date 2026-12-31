/* 59c-notes-page.js: the notes page in the editor, the reminders,
   and notes brought in and taken out as files.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- The notes page ----
     The board stands in the slide's place, between the ribbon and the tabs
     under it; the one slide a notes page holds is never drawn. Keys and
     pastes are the board's while it is up. */
  var jnPageB=null,jnPageFor=null;
  function jnHostEl(){return $('#deck-notes');}
  /* kindApply, as the kind on screen changes */
  function jnKindIn(on){
    var h=jnHostEl();
    if(!h) return;
    h.hidden=!on;
    jnSearchWords(on);
    if(!on){
      if(jnPageB&&jnPageB.take) jnPageB.take.close();
      jnPageB=null;jnPageFor=null;
    }
  }
  /* The title row's field is called Search in every kind of file. On a
     notes page it finds commands (there are no slides for it to read); the
     notes are searched by Search notes, on Home, and what is typed in the
     title row's can be handed to it (58 cmdFindWords). What the field says
     when pointed at is a kind's words like any other (KIND_SAYS). */
  function jnSearchWords(on){
    var i=document.getElementById('rbn-search-in');
    if(!i) return;
    if(!i.dataset.ph) i.dataset.ph=i.placeholder;
    i.placeholder=i.dataset.ph;
    i.setAttribute('aria-label','Search');
  }
  /* the title row's words, looked for in the notes */
  function jnPageFind(q){
    if(!jnPageB) return false;
    if(typeof jnPgNow!=='undefined'&&jnPgNow) jnPgNow.close();
    setTimeout(function(){if(jnPageB) jnPageB.find(q);},60);
    return true;
  }
  /* every render of a notes page (applyPage) */
  /* each notes page's board as it was left, by the page's name: its place,
     filters and table are there when its tab is come back to */
  var jnPageKept={};
  /* The page renamed (10 renameOpenPresentation): its board, a note being
     written on it, its notes' tabs and where a quick note goes follow the
     name. A note still kept under the old one would lose its next words. */
  function jnPageRenamed(old,nm){
    if(!old||!nm||old===nm) return;
    if(jnPageKept[old]){jnPageKept[nm]=jnPageKept[old];delete jnPageKept[old];}
    if(jnPageFor===old) jnPageFor=nm;
    jnMoves.forEach(function(m){
      if(m.from===old) m.from=nm;
      if(m.to===old) m.to=nm;});
    $$('.jn-ed').forEach(function(r){if(r.__jnPage) r.__jnPage(old,nm);});
    if(jnPgNow) jnPgNow.renamed(old,nm);
    var tabs=jnTabsAll();
    if(tabs[old]){tabs[nm]=tabs[old];delete tabs[old];
      lsSet(JN_TABS_KEY,JSON.stringify(tabs),true);}
    if(jnQuickLast()===old) jnQuickLastSet(nm);
    var q=null;
    try{q=JSON.parse(jnPref('quick-to','null'));}catch(e){}
    if(q&&q.page===old) jnQuickToSet(nm);
  }
  /* the note being written: over the page, or on it (as a page, or being
     taken); null with none */
  function jnEdNow(){
    return $('.jn-modal .jn-ed')
      ||(isNotesPage()?$('.jn-ed',jnHostEl()||document.body):null);
  }
  /* Undo and Redo, on the bar, while a note is being written: the note's own
     steps first (59b). False when it has none. */
  function jnUndoHere(back){
    var r=jnEdNow();
    return !!(r&&r.__jnUndo&&r.__jnUndo(back));
  }
  /* What an open note has kept since it was opened is a step of the file's
     undo before one is taken (10 undo), or its words would go with the step
     before them and Redo could not bring them back. */
  function jnSettle(){
    $$('.jn-ed').forEach(function(r){if(r.__jnSettle) r.__jnSettle();});
  }
  function jnPageSync(){
    if(!isNotesPage()) return;
    var h=jnHostEl();
    if(!h) return;
    if(!pres.cards) pres.cards=[];
    /* the note open as a page is no more (its making undone) */
    if(jnPgNow&&jnPgNow.page===pres.name&&!jnFind(jnPgNow.id,pres.name))
      jnPgNow.close();
    if(!jnPageB||jnPageFor!==pres.name||!h.firstChild){
      jnPurge();
      jnPageFor=pres.name;
      h.className='deck-notes';
      var kept=jnPageKept[pres.name];
      jnOver=(kept&&kept.over)||null;
      jnPageB=jnBoard(h,{kind:'page',ribbon:true,like:kept,pages:function(){
        return isNotesPage()?[pres.name]:[];},
        taken:jnPageFocus,drawn:function(){jnHomeSync();}});
      jnPageKept[pres.name]=jnPageB;
      jnPageFocus();
      jnHomeSync();
      return;
    }
    jnPageB.drawSoon();
  }
  /* deckFocusTake's: the page, when it is what the editor shows */
  function jnFocusTake(){
    var h=$('#deck-notes');
    if(!h||h.hidden) return false;
    try{h.focus({preventScroll:true});}catch(e){}
    return document.activeElement===h;
  }
  /* the keys to the page, unless something is being typed */
  function jnPageFocus(){
    setTimeout(function(){
      var h=$('#deck-notes'),ae=document.activeElement;
      if(!h||h.hidden||deckEl.hidden||!jnUp()) return;
      if(ae&&(h.contains(ae)||/^(INPUT|TEXTAREA|SELECT)$/.test(ae.tagName)
         ||ae.isContentEditable||(ae.closest&&ae.closest('.jn-modal,#ask-dlg')))) return;
      try{h.focus({preventScroll:true});}catch(e){}
    },0);
  }
  /* thirty days in the bin is the end of a note. Asked once a page, as it
     opens, before its first undo step. */
  function jnPurge(){
    var old=Date.now()-30*86400000;
    var keep=(pres.cards||[]).filter(function(n){return !n.bin||n.bin>old;});
    if(keep.length!==(pres.cards||[]).length) pres.cards=keep;
  }
  /* Search's Find & replace, with what was typed there: true on a notes page */
  function jnFindOpen(words){
    if(!jnUp()) return false;
    jnPageB.find(typeof words==='string'?words:'');
    return true;
  }
  function jnUp(){
    return !!(pres&&!deckEl.hidden&&isNotesPage()&&jnPageB
      &&!$('#deck-folder')&&!$('#deck-pfile'));
  }
  /* the note's keys, anywhere on the page but a field */
  function jnPageKey(e){
    if(!jnUp()) return;
    if(typeof overlayStack!=='undefined'&&overlayStack.length) return;
    var ask=$('#ask-dlg');
    if(ask&&!ask.hidden) return;
    var t=e.target,h=$('#deck-notes');
    if(!t||!t.closest) return;
    if($('.jn-modal')){
      /* a note is open: its own keys, and nothing under it */
      if(t.closest('.jn-modal')||t.id==='fmt-size') return;
      if(jnFrontKey(e)||t===document.body||t===deckEl||t===stage)
        e.stopPropagation();
      return;
    }
    /* a letter with the keys on the ribbon, or nowhere, while a note is being
       written is the note's (59b wordsBack) */
    if(t===document.body||t.closest('.edit-tools button,.rbn-tabs button')){
      var wr=$('.jn-ed',h);
      if(wr&&wr.__jnWords&&wr.__jnWords(e)){e.stopPropagation();return;}
    }
    if(sheetHolds(e)) return;
    /* a note as a page has the keys (59f2) */
    if(typeof jnPgOwns==='function'&&jnPgOwns(e)) return;
    /* the note being taken's own keys, and a field's; a list or a tick has
       no words of its own to undo */
    if(t.closest('.jn-ed')||(t.closest('input,textarea,select,'
       +'[contenteditable="true"],[contenteditable=""]')
       &&!(jnUndoKey(e)&&t.matches('select,[type=checkbox]')))) return;
    /* (a ribbon button just pressed leaves the keys to the notes, unless a
       note is being written) */
    var rbn=!!t.closest('#edit-tools,.edit-tabs')&&!jnOnCard();
    var mine=h.contains(t)||t===document.body||t===deckEl||t===stage||rbn
      ||(stage.contains&&stage.contains(t));
    if(!mine) return;
    var k=e.key,low=String(k).toLowerCase(),got=true;
    if(e.ctrlKey||e.metaKey){
      if(e.altKey) return;
      /* a toast's own Undo ("Note moved to the bin. Undo") goes once the
         step is undone by the keys: it would undo it again */
      if(low==='z'&&!e.shiftKey){
        var dt=$('#deck-toast');
        if(dt&&!dt.hidden&&dt.querySelector('.toast-act')) dt.hidden=true;
        undo();
      }
      else if(low==='y'||(low==='z'&&e.shiftKey)) redo();
      else if(low==='a') jnPageB.selAll();
      else if(low==='g') jnPageB.view();
      else if(low==='f') jnPageB.find();
      else if(low==='p') jnPrint();
      else if(low==='c'&&jnPageB.sel.length) jnCopyWords(jnPageB.sel);
      else if(low==='d'&&jnPageB.sel.length) jnCopyMany(jnPageB.sel.slice());
      else if(low==='v'||low==='s'||low==='k'||low==='o'
        ||low==='='||low==='-'||low==='0'||low==='c') return;
      else {e.stopPropagation();return;}
    } else if(e.altKey) return;
    else if(k==='Escape'){
      /* (a note being taken, with the keys gone off it: a pop-up of its own
         shut, say) */
      if(jnPageB.take) jnPageB.take.close();
      else if(jnPageB.sel.length) jnPageB.unsel();
      /* the filters first, then the place */
      else if(jnPageB.filtered()) jnPageB.filt('clear');
      else if(jnPageB.st.view!=='notes') jnPageB.go('notes');
      else got=false;
    }
    else if(low==='c') jnPageB.takeOpen('text');
    else if(low==='l') jnPageB.takeOpen('list');
    else if(low==='t') jnPageB.takeOpen('day');
    else if(k==='/') jnPageB.find();
    else if(low==='j'||low==='k'){
      var c=document.activeElement&&document.activeElement.closest
        &&document.activeElement.closest('.jn-card');
      if(!c){c=jnPageB.first();if(c) c.focus();}
      else jnPageB.step(c,low==='j'?'ArrowRight':'ArrowLeft');
    }
    else if((k==='Delete'||k==='#')&&jnPageB.sel.length){
      var l=jnPageB.sel.slice();jnPageB.unsel();jnBin(l);}
    else if(low==='e'&&jnPageB.sel.length){
      var l2=jnPageB.sel.slice();jnPageB.unsel();jnArch(l2,true);}
    else if(low==='f'&&jnPageB.sel.length){
      /* (design pass 7: as Home's Pin and a card's own F, pinned ones
         unpinned) */
      var sl=jnPageB.sel.slice(),pd=jnNotesAt(sl).every(function(n){return n.pin;});
      jnSet(sl,pd?{pin:null}:{pin:1,arch:null});}
    else got=false;
    if(got){e.preventDefault();e.stopPropagation();return;}
    /* Tab, Enter on a card or a button, Page Down: theirs; nothing of it
       reaches the slide that is not on screen */
    if(!h.contains(t)&&!rbn&&!/^(Tab|F\d+)$/.test(k)) e.stopPropagation();
  }
  function jnPagePaste(e){
    if(!jnUp()||$('.jn-modal')) return;
    var t=e.target;
    if((t&&t.closest&&t.closest('input,textarea,[contenteditable="true"]'))
       ||keySheet()) return;
    var cd=e.clipboardData;
    if(!cd) return;
    e.preventDefault();e.stopImmediatePropagation();
    if(jnPageB.addFiles(cd.files)) return;
    var s='';try{s=cd.getData('text/plain')||'';}catch(x){}
    jnPageB.addText(s);
  }
  /* The ribbon's Cut, Copy and Paste on a notes page act on the words being
     written, in the note, its title or an item of its list. Pasted with none
     being written, it is a new note, as Ctrl+V is. The slide a notes page
     keeps under it is never theirs. */
  function jnClip(which){
    var el=document.activeElement,
      on=!!(el&&(el.isContentEditable||/^(INPUT|TEXTAREA)$/.test(el.tagName)));
    if(which==='cut'||which==='copy'){
      var sl=on&&el.isContentEditable?String(getSelection())
        :on?el.value.slice(el.selectionStart,el.selectionEnd):'';
      if(!sl){toast('Highlight words to '+which,4000);return;}
      try{document.execCommand(which);}catch(e){}
      return;
    }
    function put(html,txt,file){
      if(!txt&&!html&&!file){toast('The clipboard is empty');return;}
      var at=on&&el.isConnected?el:document.body;
      if(on) el.focus({preventScroll:true});
      var d=new DataTransfer();
      if(html) d.setData('text/html',html);
      if(txt) d.setData('text/plain',txt);
      if(file) d.items.add(new File([file],'picture',{type:file.type}));
      /* handed on as Ctrl+V would hand it */
      var e=new ClipboardEvent('paste',
        {clipboardData:d,bubbles:true,cancelable:true});
      if(at.dispatchEvent(e)&&on&&txt)
        try{document.execCommand('insertText',false,txt);}catch(x){}
    }
    function none(){toast('Press Ctrl+V to paste from outside',7000);}
    var cb=navigator.clipboard;
    function plain(){
      if(!cb||!cb.readText){none();return;}
      cb.readText().then(function(t){put('',t);},none);
    }
    if(which!=='paste'||!cb||!cb.read){plain();return;}
    cb.read().then(function(items){
      function get(re){
        for(var i=0;i<items.length;i++){
          var t=(items[i].types||[]).filter(function(x){return re.test(x);})[0];
          if(t) return items[i].getType(t);
        }
        return null;
      }
      function words(b){return b?b.text():'';}
      return Promise.all([Promise.resolve(get(/^text\/html$/)).then(words),
        Promise.resolve(get(/^text\/plain$/)).then(words),get(/^image\//)])
        .then(function(r){put(r[0],r[1],r[0]||r[1]?null:r[2]);});
    }).catch(plain);
  }
  /* files dropped on the window while the page is up (app.js asks first) */
  function jnDropTake(e){
    if(!jnUp()) return false;
    var fs=[].slice.call((e.dataTransfer||{}).files||[]);
    var ours=fs.filter(function(f){
      return /^image\//.test(f.type||'')||/\.(txt|md|markdown|json|zip)$/i.test(f.name);});
    if(!ours.length||ours.length!==fs.length) return false;
    var pics=ours.filter(function(f){return /^image\//.test(f.type||'');});
    if(pics.length) jnPageB.addFiles(pics);
    var rest=ours.filter(function(f){return pics.indexOf(f)<0;});
    if(rest.length) jnImport(rest);
    return true;
  }
  /* ---- new ones ---- */
  function newNotes(){
    deckLeaving();
    pres={name:kindFreeName('notes'),kind:'notes',cards:[],slides:[emptySlide()]};
    source='auto';cur=0;activePane=-1;
    openDeck('edit');
    askNewFileName();
  }
  /* Home's Import from Google Keep: a notes page, and what to choose */
  function newNotesKeep(){
    jnAskKeep(function(fs){
      if(!fs||!fs.length) return;
      deckLeaving();
      var back=deckLeft,at=deckLeftAt,name=kindFreeName('Google Keep notes');
      pres={name:name,kind:'notes',cards:[],slides:[emptySlide()]};
      source='auto';cur=0;activePane=-1;
      openDeck('edit');
      Promise.resolve(jnImport(fs)).then(function(n){
        if(!n&&pres&&pres.name===name) newFileDrop(name,back,at);});
    });
  }
  /* ---- what a listing draws for one: its first notes as small cards ---- */
  function jnMini(d,max){
    var ns=jnPick((d&&d.cards)||[],{view:'notes'});
    ns=ns.filter(function(n){return n.pin;}).concat(ns.filter(function(n){return !n.pin;}));
    var w=jnEl('span','jn-mini');
    ns.slice(0,max||9).forEach(function(n){
      var c=jnEl('span','jn-mini-c');
      jnPaint(c,n.color);
      if((n.pics||[]).length){
        var im=jnEl('img');im.alt='';im.src=n.pics[0].src;c.appendChild(im);}
      var t=String(n.title||'').trim();
      if(t) c.appendChild(jnEl('b','',t.slice(0,60)));
      var x=jnWords(n).split('\n').filter(function(l){return l.trim();})
        .slice(0,4).join('\n').slice(0,140);
      if(x) c.appendChild(jnEl('span','',x));
      w.appendChild(c);
    });
    if(!ns.length) w.appendChild(jnEl('span','jn-mini-none','No notes yet'));
    return w;
  }

  /* ---- A project's own notes page ---- */
  /* a notes page made in project `nm`, without leaving what is on screen */
  function jnProjNewPage(nm){
    var name=binderFreeName(nm+' - Notes');
    var d={name:name,kind:'notes',cards:[],slides:[emptySlide()]};
    if(!draftSet(name,JSON.stringify(d),true)){
      toast('This browser had no room for the new notes page',8000);return '';}
    projectKeepNew(d);
    binderEdit(nm,function(b){b.members.push({deck:name,own:1});});
    if(typeof gdProjFile==='function') gdProjFile(nm,name);
    return name;
  }
  /* ---- The reminders ------------------------------------------------------
     Said while Junoview is open, once each: a toast with the note behind
     it. A note says when it was told (`told`), so a reminder is not said
     again by the next window. */
  var jnToldHere={};
  function jnDueTick(){
    if(typeof presFacts!=='function') return;
    var now=Date.now(),tell=[];
    jnPages().forEach(function(p){
      jnNotesOf(p).forEach(function(n){
        if(!n.due||n.bin||n.tpl) return;
        var at=jnDueAt(n.due);
        if(!at||at>now||(n.told&&n.told>=at)) return;
        /* one that came due while Junoview was shut is said too, within
           the day: after that it is in Reminders, under Past */
        /* (a page that is read only keeps no note of it: this visit does) */
        if(jnRo(p)){
          if(jnToldHere[n.id+n.due]) return;
          jnToldHere[n.id+n.due]=1;
        } else jnDo(p,[{k:'set',ids:[n.id],f:{told:now}}],true);
        if(now-at>86400000) return;
        tell.push([p,n]);
      });
    });
    /* reminders due together are said together: each toast would replace
       the one before, so of three set for 9:00 only one would be said */
    if(tell.length===1) jnTell(tell[0][0],tell[0][1]);
    else if(tell.length) jnTellMany(tell);
  }
  function jnTellMany(tell){
    var nm=tell.map(function(x){return '“'+jnName(x[1])+'”';}),
      more=nm.length>3?nm.length-3:0;
    nm=nm.slice(0,3);
    var say=tell.length+' reminders: '+(more?nm.join(', ')+' and '+more
      +' more':nm.slice(0,-1).join(', ')+' and '+nm[nm.length-1]);
    if(deckEl.hidden){
      if(window.SemApp&&SemApp.docToast) SemApp.docToast(say,'','',15000);
      return;
    }
    toastActs(say,[['Show reminders',function(){jnShowDue(tell[0][0]);}]],
      60000);
  }
  /* the notes page's Reminders, from wherever Junoview is */
  function jnShowDue(p){
    if(!(isNotesPage()&&pres&&pres.name===p)
       &&typeof choosePresentation==='function') choosePresentation(p);
    (function go(k){
      if(jnPageB&&jnPageFor===p){jnPageB.go('due');return;}
      if(k<30) setTimeout(function(){go(k+1);},100);
    })(0);
  }
  function jnTell(p,n){
    var say='Reminder: “'+jnName(n)+'”';
    if(deckEl.hidden){
      if(window.SemApp&&SemApp.docToast)
        SemApp.docToast(say,'','',12000);
      return;
    }
    /* up for a minute, not seconds: a reminder is easy to miss */
    toastActs(say,[['Open note',function(){jnOpen(p,n.id);}]],60000);
  }

  /* ---- Notes brought in ----
     Google Keep's own export (Google Takeout: a .json per note, or the
     .zip they come in), and text and Markdown files, one note each. */
  var JN_KEEP={RED:'red',ORANGE:'orange',YELLOW:'yellow',GREEN:'green',
    TEAL:'teal',BLUE:'blue',CERULEAN:'indigo',PURPLE:'purple',PINK:'pink',
    BROWN:'brown',GRAY:'grey'};
  function jnFromKeep(o,pics){
    if(!o||typeof o!=='object'||Array.isArray(o)) return null;
    if(o.textContent==null&&!Array.isArray(o.listContent)&&o.title==null
       &&!Array.isArray(o.attachments)) return null;
    function ms(v){v=Math.round(+v/1000);return v>0?v:0;}
    var n={id:jnId(),title:String(o.title||'')};
    if(Array.isArray(o.listContent)) n.items=o.listContent.map(function(i){
      var it={id:jnId(),t:String((i&&i.text)||'')};
      if(i&&i.isChecked) it.c=1;
      return it;
    });
    else n.text=String(o.textContent||'');
    /* (design pass 23: a web link Keep showed under the note, and not in its
       words, is a line of them) */
    if(n.text!=null) (Array.isArray(o.annotations)?o.annotations:[])
      .forEach(function(a){
        var u=a&&a.url?String(a.url):'';
        if(u&&n.text.indexOf(u)<0) n.text=(n.text.replace(/\s+$/,'')
          +(n.text.trim()?'\n':'')+u);
      });
    if(JN_KEEP[o.color]) n.color=JN_KEEP[o.color];
    if(o.isPinned) n.pin=1;
    if(o.isArchived) n.arch=1;
    if(o.isTrashed) n.bin=Date.now();
    var ls=(Array.isArray(o.labels)?o.labels:[]).map(function(l){
      return l&&l.name;}).filter(Boolean);
    if(ls.length) n.labels=ls;
    n.made=ms(o.createdTimestampUsec)||Date.now();
    n.at=ms(o.userEditedTimestampUsec)||n.made;
    n.pics=(Array.isArray(o.attachments)?o.attachments:[]).map(function(a){
      var nm=String((a&&a.filePath)||'').split('/').pop();
      /* Takeout says .jpeg where the file is .jpg */
      return (pics||{})[nm]||(pics||{})[nm.replace(/\.jpeg$/i,'.jpg')]||null;
    }).filter(Boolean);
    return n;
  }
  function jnFromText(name,txt){
    var t=String(txt||'').replace(/^﻿/,'').replace(/\r/g,''),n={id:jnId(),
      title:String(name||'').replace(/\.[a-z]+$/i,''),made:Date.now(),at:Date.now()};
    var lines=t.split('\n');
    var h=/^#{1,3}\s+(.*)$/.exec(lines[0]||'');
    if(h){n.title=h[1].trim();lines.shift();
      while(lines.length&&!lines[0].trim()) lines.shift();}
    var words=lines.filter(function(l){return l.trim();});
    /* a Markdown task list is a checklist */
    if(words.length&&words.every(function(l){return /^\s*[-*]\s+\[[ x]\]\s/i.test(l);}))
      n.items=words.map(function(l){
        var m=/^(\s*)[-*]\s+\[([ x])\]\s+(.*)$/i.exec(l)||['','',' ',l];
        var it={id:jnId(),t:m[3]};
        if(/x/i.test(m[2])) it.c=1;
        if(m[1].length>1) it.l=1;
        return it;
      });
    else n.text=lines.join('\n').replace(/\s+$/,'');
    return n;
  }
  /* A line of Markdown that begins a fenced piece of code, or ends the one
     whose marks are `open`: {mk, its marks, lang, the language it says};
     null for any other line. Pure. */
  function jnMdFence(l,open){
    var m=/^ {0,3}(`{3,}|~{3,})\s*([^\s`]*)[^`]*$/.exec(l);
    if(!m||(open&&(m[2]||m[1].charAt(0)!==open.charAt(0)
      ||m[1].length<open.length))) return null;
    return {mk:m[1],lang:m[2]};
  }
  /* A Markdown file without its pictures, and the pictures: {text, src:
     [{u: a picture's data, or nm: the file brought in with it, alt}]}.
     `file` says which file a path names, or ''. A picture on the web stays
     the link it is, and a fenced line stays code. Pure. */
  function jnMdPics(txt,file){
    var fence='',src=[];
    var ls=String(txt||'').replace(/\r/g,'').split('\n').map(function(l){
      var f=jnMdFence(l,fence),n=src.length;
      if(f){fence=fence?'':f.mk;return l;}
      if(fence||l.indexOf('![')<0) return l;
      l=l.replace(/!\[([^\]]*)\]\(\s*<?(data:image\/[^\s)>]+|[^()<>]+?)>?(?:\s+"[^"]*")?\s*\)|!\[\[([^\[\]|]+)(?:\|[^\[\]]*)?\]\]/g,
        function(x,alt,u,ob){
          var d=/^data:/i.test(u||''),
            nm=d||/^[a-z][a-z0-9+.-]+:/i.test(u||'')?'':file(u||ob);
          if(!d&&!nm) return x;
          src.push(d?{u:u,alt:alt}:{nm:nm,alt:alt||''});
          return '';
        });
      return src.length>n&&!l.trim()?null:l;
    }).filter(function(l){return l!==null;});
    return {text:ls.join('\n'),src:src};
  }
  /* A Markdown file's lines as a note's paragraphs: headings, quotes,
     lists, task boxes and fenced code, with bold, italic, strikethrough and
     web links in the words. ([[a note]] is linked on the page, jnMdLinks.) */
  function jnMdParas(lines){
    var fence='',cb='',out=[];
    function inl(w){
      /* a mark with a backslash before it (as lbMdEsc writes one) is only
         itself: held out of the way until the marks are read */
      return esc(w.replace(/\\([!-\/:-@[-`{-}~])/g,function(x,c){
        return String.fromCharCode(0xe000+c.charCodeAt(0));}))
        .replace(/\*\*([^*]+)\*\*|__([^_]+)__/g,function(x,a,b){
        return '<b>'+(a||b)+'</b>';})
        .replace(/(^|[^*\w])\*([^*\s][^*]*?)\*(?![*\w])/g,'$1<i>$2</i>')
        .replace(/(^|[^_\w])_([^_\s][^_]*?)_(?![_\w])/g,'$1<i>$2</i>')
        .replace(/~~([^~]+)~~/g,'<s>$1</s>')
        .replace(/!?\[([^\]]+)\]\((https?:\/\/[^\s)"]+)\)/g,'<a href="$2">$1</a>')
        .replace(/[\ue021-\ue07e]/g,function(c){
          return esc(String.fromCharCode(c.charCodeAt(0)-0xe000));});
    }
    function para(l){
      var m;
      if((m=/^(#{1,3})\s+(.*)$/.exec(l))) return paraNew({st:'h'+m[1].length},inl(m[2]));
      if((m=/^>\s?(.*)$/.exec(l))) return paraNew({st:'quote'},inl(m[1]));
      if((m=/^(\s*)[-*+]\s+\[([ xX])\]\s+(.*)$/.exec(l)))
        return paraNew({lvl:m[1].length>1?1:0},esc(m[2]===' '?'☐ ':'☑ ')+inl(m[3]));
      if((m=/^(\s*)[-*+]\s+(.*)$/.exec(l)))
        return paraNew({list:'bullet',lvl:Math.min(8,m[1].length>>1)},inl(m[2]));
      if((m=/^(\s*)\d+[.)]\s+(.*)$/.exec(l)))
        return paraNew({list:'number',lvl:Math.min(8,m[1].length>>1)},inl(m[2]));
      return paraNew({},inl(l));
    }
    lines.forEach(function(l){
      var f=jnMdFence(l,fence);
      if(f){
        cb=fence||typeof cbLangId!=='function'?'':cbLangId(f.lang);
        fence=fence?'':f.mk;
      } else out.push(fence?paraNew({st:'pre',cb:cb&&cb+',,'},esc(l)):para(l));
    });
    return out;
  }
  /* [[a name]] in Markdown brought in, outside its code: a link to the note
     of that name on the page (not in the bin, nor a template), or among the
     notes brought in with it; ![[a name]] alone on its line shows the note
     there. */
  function jnMdLinks(notes,page){
    var by={};
    jnNotesOf(page).concat(notes).forEach(function(n){
      var k=n.bin||n.tpl?'':jnName(n).trim().toLowerCase();
      if(k&&!by[k]) by[k]=n.id;
    });
    notes.forEach(function(n){
      if(!n.html||n.html.indexOf('[[')<0||typeof jnLinkHtml!=='function') return;
      var ps=parasFrom({k:'text'},n.text||'',n.html),any=false;
      ps.forEach(function(p){
        if(p.st==='pre') return;
        var em=/^\s*!\[\[[^\[\]]+\]\]\s*$/.test(p.h);
        p.h=p.h.replace(/(!?)\[\[([^\[\]]+)\]\]/g,function(x,b,nm){
          nm=nm.replace(/&amp;/g,'&').trim();
          var id=by[nm.toLowerCase()],a;
          if(!id||id===n.id) return x;
          any=true;
          a=jnLinkHtml(id,nm);
          return em?a.replace(/^<a /,'<a data-em="1" '):a;
        });
        if(em) p.h=p.h.trim();
      });
      /* (its plain words say what its links say) */
      if(any){n.html=parasHtml(ps);n.text=parasText(ps);}
    });
  }
  /* files picked or dropped: {name, text} for each note in them */
  function jnReadFiles(files){
    var parts=[],pics={},bad=[];
    function pic(name,blob){
      return readAsDataURL(blob).then(jnPicFromSrc).then(function(p){
        if(p) pics[name]=p;},function(){});
    }
    var MIME={png:'image/png',jpg:'image/jpeg',jpeg:'image/jpeg',gif:'image/gif',
      webp:'image/webp'};
    return Promise.all([].map.call(files,function(f){
      if(/\.zip$/i.test(f.name)) return f.arrayBuffer().then(dxiUnzip).then(function(z){
        var dec=new TextDecoder();
        return Promise.all(Object.keys(z).map(function(nm){
          var base=nm.split('/').pop(),x=(/\.([a-z]+)$/i.exec(base)||[])[1]||'';
          /* (what a Mac puts in a .zip beside each file is not a file) */
          if(/^\._/.test(base)||/(^|\/)__MACOSX\//.test(nm)) return null;
          if(MIME[x.toLowerCase()])
            return pic(base,new Blob([z[nm]],{type:MIME[x.toLowerCase()]}));
          if(/\.(json|txt|md|markdown)$/i.test(base)
             &&!/^(Labels)\.txt$/i.test(base))
            parts.push({name:base,text:dec.decode(z[nm])});
          return null;
        }));
      },function(){bad.push(f.name);});
      if(/^image\//.test(f.type||'')) return pic(f.name,f);
      return APP.fileText(f).then(function(t){parts.push({name:f.name,text:t});},
        function(){bad.push(f.name);});
    })).then(function(){
      /* a Markdown file's pictures are its note's pictures */
      return Promise.all(parts.map(function(p){
        if(!/\.(md|markdown)$/i.test(p.name)) return null;
        var m=jnMdPics(p.text,function(u){
          var nm=String(u||'').split(/[?#]/)[0].split(/[\/\\]/).pop();
          try{nm=decodeURIComponent(nm);}catch(e){}
          return pics[nm]?nm:'';
        });
        p.text=m.text;
        return Promise.all(m.src.map(function(s){
          return s.nm?pics[s.nm]:jnPicFromSrc(s.u).catch(function(){return null;});
        })).then(function(l){
          p.pics=l.map(function(q,i){
            var a=m.src[i].alt;
            q=q&&Object.assign({},q,{id:jnId()});
            if(q&&a&&a!=='picture') q.alt=a;
            return q;
          }).filter(Boolean);
        });
      }));
    }).then(function(){
      var notes=[];
      parts.forEach(function(p){
        var n=null;
        if(/\.json$/i.test(p.name)){
          try{n=jnFromKeep(JSON.parse(p.text),pics);}catch(e){n=null;}
        } else n=jnFromText(p.name,p.text);
        if(n&&p.pics&&p.pics.length) n.pics=p.pics;
        /* Markdown's marks read as what they mark, not kept as letters */
        if(n&&n.text&&!n.items&&/\.(md|markdown)$/i.test(p.name)){
          var mps=jnMdParas(n.text.split('\n'));
          n.text=parasText(mps);n.html=parasHtml(mps);
        }
        /* its #tags are labels from the start, as when a note is written */
        if(n&&typeof jnTagsSync==='function') jnTagsSync(n,[]);
        if(n&&!jnEmpty(n)) notes.push(n); else if(!n) bad.push(p.name);
      });
      notes.sort(function(a,b){return (b.at||0)-(a.at||0);});
      return {notes:notes,bad:bad};
    });
  }
  function jnImport(files,page){
    page=page||(isNotesPage()?pres.name:'');
    if(!page) return Promise.resolve(0);
    return jnReadFiles(files).then(function(r){
      if(!r.notes.length){
        toast(r.bad.length?'No notes found in '+r.bad.slice(0,3).join(', ')
          :'No notes found',7000);
        return 0;
      }
      jnMdLinks(r.notes,page);
      /* the newest at the top, in the order they were edited */
      jnDo(page,r.notes.slice().reverse().map(function(n){
        return {k:'put',note:n};}));
      /* in sight: neither a place nor a filter hides what came in */
      if(jnUp()&&pres.name===page&&(jnPageB.st.view!=='notes'||jnPageB.filtered()))
        jnPageB.go('notes');
      setTimeout(pjRender,450);       /* its count, once it is kept */
      /* (design pass 23: 12 imported and 10 on the page -- the toast says
         where the other notes are) */
      var ar=r.notes.filter(function(n){return n.arch&&!n.bin;}).length,
        bn=r.notes.filter(function(n){return n.bin;}).length,where=[];
      if(ar) where.push(ar+' in Archive');
      if(bn) where.push(bn+' in Bin');
      toast(r.notes.length+' note'+(r.notes.length===1?'':'s')+' imported'
        +(where.length?', '+where.join(' and '):'')
        +(r.bad.length?' ('+r.bad.length+' file'+(r.bad.length===1?'':'s')
          +' held no notes)':''),6000);
      return r.notes.length;
    },function(e){toast('Could not read that: '+((e&&e.message)||e),7000);return 0;});
  }
  function jnAskFiles(accept,fn){
    var i=document.createElement('input');
    i.type='file';i.accept=accept;i.multiple=true;i.style.display='none';
    document.body.appendChild(i);
    i.addEventListener('change',function(){fn(i.files);i.remove();});
    i.click();
  }
  function jnImportKeep(){jnAskKeep(jnImport);}
  function jnAskKeep(fn){
    askYes({title:'Import from Google Keep',
      what:'At takeout.google.com, choose Keep only and download the .zip. Choose '
        +'that .zip here, or the .json files inside it.',
      ok:'Choose the files',cancel:'Cancel'},function(y){
      if(y===true) jnAskFiles('.zip,.json,image/*',function(fs){fn(fs);});
    });
  }
  function jnImportText(){
    jnAskFiles('.txt,.md,.markdown,text/*',function(fs){jnImport(fs);});
  }
  /* ---- Notes taken out ---- */
  /* Saved as text, a note says what its card says: its type and key, a
     daily note's day, its fields that say something: [head line or '',
     [[name, value]]] */
  function jnFieldWords(n,page){
    var t=n.type&&page&&typeof jnTypeOf==='function'?jnTypeOf(page,n.type):null,
      key=page&&typeof jnKeyOf==='function'?jnKeyOf(n,page):'',head=[];
    if(t) head.push(t.name+(key?' '+key:''));
    if(n.day&&typeof jnDayTitle==='function'
       &&String(n.title||'').trim()!==jnDayTitle(n.day)) head.push(jnDayTitle(n.day));
    var rows=[];
    (t?t.props:[]).concat(typeof jnPropDefsNorm==='function'?jnPropDefsNorm(n.fields)
      :[]).forEach(function(p){
      var s=jnPropSay(p,(n.props||{})[p.id],page);
      if(s) rows.push([p.name,s]);
    });
    return [head.join(', '),rows];
  }
  function jnMd(n,page){
    var out=[],t=String(n.title||'').trim(),fw=jnFieldWords(n,page);
    if(t) out.push('## '+t);
    if(fw[0]) out.push('*'+fw[0]+'*');
    if(fw[1].length) out.push(fw[1].map(function(r){
      return '- **'+r[0]+':** '+r[1];}).join('\n'));
    if(n.items) out.push(n.items.map(function(i){
      return (i.l?'  ':'')+'- ['+(i.c?'x':' ')+'] '+i.t;}).join('\n'));
    else {
      var ps=jnBodyParas(n),lines=[];
      /* a notes list as the notes it lists now (59j) */
      if(typeof jnNqExpand==='function'&&String(n.html||'').indexOf('data-nq=')>=0)
        ps=jnNqExpand(ps,page,n.id);
      ps.forEach(function(p,i){
        if(p.st==='pre'){
          /* a run of code lines: one piece of code, in its language */
          if(i&&ps[i-1].st==='pre') return;
          for(var k=i,src=[];ps[k]&&ps[k].st==='pre';k++) src.push(paraPlain(ps[k].h));
          lines.push(mdFenced(typeof jnCbParse==='function'?jnCbParse(p.cb).lang:'',
            src.join('\n')));
          return;
        }
        var w=jnMdWords(p.h),hd=/^h([123])$/.exec(p.st||'');
        if(hd) w=new Array(+hd[1]+3).join('#')+' '+w;
        else if(p.st==='quote') w='> '+w;
        lines.push(p.list?new Array((p.lvl||0)+1).join('  ')
          +(listIsOrdered(p.list)?'1. ':'- ')+w:w);
      });
      if(lines.length) out.push(lines.join('\n'));
    }
    /* its pictures and drawings, in the file */
    (n.pics||[]).forEach(function(p){if(p.src) out.push('!['
      +(String(p.alt||'').replace(/[\[\]\n]+/g,' ').trim()||'picture')+']('+p.src+')');});
    if(n.labels) out.push(n.labels.map(function(l){
      return '#'+l.replace(/\s+/g,'-');}).join(' '));
    return out.join('\n\n');
  }
  /* A paragraph's words as Markdown: bold, italic, strikethrough and web
     links kept (the logbook's own reading, 57j5), a link to a note as
     [[its name]] and an embedded note as ![[its name]]. */
  function jnMdWords(h){
    h=String(h||'');
    if(h.indexOf('<')<0||typeof lbMdInline!=='function') return paraPlain(h);
    var t=document.createElement('template');
    t.innerHTML=h;
    $$('a[data-jn]',t.content).forEach(function(a){
      a.replaceWith((a.hasAttribute('data-em')?'![[':'[[')+a.textContent+']]');});
    return lbMdInline(t.content,{fn:[]});
  }
  function jnTxt(n,page){
    var t=String(n.title||'').trim(),w=jnWords(n),fw=jnFieldWords(n,page);
    var more=(fw[0]?fw[0]+'\n':'')+fw[1].map(function(r){
      return r[0]+': '+r[1]+'\n';}).join('');
    return (t?t+'\n':'')+more+w;
  }
  /* the notes a command is about: the selected ones, else every one shown */
  function jnTargets(){
    if(!jnPageB) return [];
    if(jnPageB.sel.length) return jnPageB.sel.slice();
    return jnPageB.shown();
  }
  function jnExport(md){
    var gs=jnTargets().map(function(x){return jnFind(x.id,x.page);})
      .filter(Boolean),l=gs.map(function(g){return g.note;});
    if(!l.length){toast('There are no notes to save');return;}
    var txt=gs.map(function(g){return (md?jnMd:jnTxt)(g.note,g.page);})
      .join(md?'\n\n---\n\n':'\n\n\n')+'\n';
    var a=document.createElement('a');
    a.href=URL.createObjectURL(new Blob([txt],{type:md?'text/markdown':'text/plain'}));
    a.download=spBase('notes')+(md?'.md':'.txt');
    a.click();
    setTimeout(function(){URL.revokeObjectURL(a.href);},2000);
    toast('Saved '+l.length+' note'+(l.length===1?'':'s')+' as '
      +(md?'Markdown':'text'));
  }
  /* on paper, or a PDF: the notes in columns, as they read, and nothing of
     the app round them -- a page of its own, printed and gone */
  /* a printed note says what its card says: its type and key, its fields
     with what they say, a daily note's day */
  function jnPrintMore(g){
    var n=g.note,h='',t=n.type&&typeof jnTypeOf==='function'?jnTypeOf(g.page,n.type)
      :null,key=typeof jnKeyOf==='function'?jnKeyOf(n,g.page):'';
    if(t) h+='<p class="t">'+esc(t.name)+(key?'&ensp;'+esc(key):'')+'</p>';
    if(n.day&&typeof jnDayTitle==='function'
       &&String(n.title||'').trim()!==jnDayTitle(n.day))
      h+='<p class="t">'+esc(jnDayTitle(n.day))+'</p>';
    var ps=(t?t.props:[]).concat(typeof jnPropDefsNorm==='function'
      ?jnPropDefsNorm(n.fields):[]),rows='';
    ps.forEach(function(p){
      var s=jnPropSay(p,(n.props||{})[p.id],g.page);
      if(s) rows+='<dt>'+esc(p.name)+'</dt><dd>'+esc(s)+'</dd>';
    });
    if(rows) h+='<dl class="f">'+rows+'</dl>';
    return h;
  }
  /* a note's words as they print: a notes list as the notes it lists now,
     an embedded note as its own title and words (one level deep) */
  function jnPrintParas(n,page){
    var ps=jnBodyParas(n),out=[];
    if(typeof jnNqExpand==='function'&&String(n.html||'').indexOf('data-nq=')>=0)
      ps=jnNqExpand(ps,page,n.id);
    ps.forEach(function(p){
      var m=/^\s*(<a\b[^>]*>)[\s\S]*?<\/a>\s*$/.exec(p.h||''),
        id=m&&/\bdata-em=/.test(m[1])?(/\bdata-jn="([^"]*)"/.exec(m[1])||[])[1]:'',
        g=id&&id!==n.id?jnFind(id,page):null;
      if(g) out=out.concat(jnParas(g.note)); else out.push(p);
    });
    return out;
  }
  function jnPrint(){
    jnPrintNotes(jnTargets().map(function(x){return jnFind(x.id,x.page);})
      .filter(Boolean),pres.name);
  }
  /* `gs`: [{note, page}]; `name`: the printed page's */
  function jnPrintNotes(gs,name){
    if(!gs.length){toast('There are no notes to print');return;}
    var h='';
    gs.forEach(function(g){
      var n=g.note,w=jnWash(n.color);
      h+='<div class="n"'+(w?' style="background:'+w+'"':'')+'>'
        +(n.pics||[]).map(function(q){
          return '<img src="'+esc(q.src).replace(/"/g,'&quot;')+'">';}).join('')
        +(String(n.title||'').trim()?'<h3>'+esc(n.title)+'</h3>':'')
        +jnPrintMore(g)
        +(n.items?'<ul class="c">'+n.items.map(function(i){
          return '<li'+(i.l?' class="s"':'')+'>'+(i.c?'☑ ':'☐ ')+esc(i.t)+'</li>';
        }).join('')+'</ul>':jnParasMarkup(jnPrintParas(n,g.page)))
        +((n.labels||[]).length||n.due?'<p class="l">'+esc([n.due
          ?jnDueSay(n.due):''].concat(n.labels||[]).filter(Boolean).join(', '))
          +'</p>':'')+'</div>';
    });
    pagePrint('jn-print',name||'notes','body{columns:2;column-gap:8mm}'
      +'.n{break-inside:avoid;border:1px solid #cfd5da;'
      +'border-radius:8px;padding:9px 12px;margin:0 0 6mm;overflow-wrap:anywhere}'
      +'h3{margin:0 0 4px;font-size:12.5pt}img{max-width:100%;border-radius:4px;'
      +'margin-bottom:6px}ul,ol{margin:2px 0;padding-left:1.4em}.c{list-style:none;'
      +'padding:0}.s{padding-left:1.4em}.l{margin:6px 0 0;font-size:9pt;color:#59636e}'
      +'.t{margin:0 0 3px;font-size:9pt;color:#59636e}.f{display:grid;'
      +'grid-template-columns:auto 1fr;gap:1px 10px;margin:2px 0 6px;font-size:10pt}'
      +'.f dt{color:#59636e}.f dd{margin:0}',h);
  }
  /* A page of its own to the print window, printed and gone: `html` on it,
     in `css`. `id`: the frame's. */
  function pagePrint(id,name,css,html){
    var f=document.createElement('iframe');
    f.style.cssText='position:fixed;right:0;bottom:0;width:1px;height:1px;border:0;';
    f.setAttribute('aria-hidden','true');
    f.id=id;
    document.body.appendChild(f);
    var d=f.contentDocument;
    d.open();
    /* (the title is what the browser calls a PDF of it) */
    d.write('<!doctype html><meta charset="utf-8"><title>'+esc(visitPlain(name))
      +'</title><style>@page{margin:14mm}body{margin:0;font:11pt/1.45 system-ui,'
      +'sans-serif;color:#1f2328;-webkit-print-color-adjust:'
      +'exact;print-color-adjust:exact}'+css+'</style>'+html);
    d.close();
    var im=[].slice.call(d.images);
    Promise.all(im.map(function(x){
      return x.decode?x.decode().catch(function(){}):null;})).then(function(){
      try{APP.framePrint(f);}catch(e){
        toast('The browser did not open its print window');}
      setTimeout(function(){f.remove();},60000);
    });
  }
  /* ---- doors ---- */
  /* Insert's entry points: into the note being written (open over the
     notes or as a page), or a new note made with the thing in it */
  function jnWriting(){
    if(typeof jnPgNow!=='undefined'&&jnPgNow&&jnPgNow.ed
       &&jnPgNow.el&&jnPgNow.el.isConnected) return jnPgNow.ed;
    if(jnOpenNow&&jnOpenNow.ed) return jnOpenNow.ed;
    return null;
  }
  function jnIntoNote(k){
    if(!jnUp()) return;
    /* (the note being taken is the note being written too) */
    var ed=jnWriting()||(jnPageB&&jnPageB.take);
    if(ed&&ed.act){ed.act(k);return;}
    if(!jnPageB) return;
    if(k==='field'){
      jnPageB.takeOpen('text');
      setTimeout(function(){
        if(jnPageB&&jnPageB.take) jnPageB.take.act('field');},60);
    }
    else if(k==='items') jnPageB.takeOpen('list');
    else jnPageB.takeOpen(k==='draw'?'draw':'pic');
  }
  /* ---- Home, with no note open ----
     With no note open, Home is New, Search, View, Select and Filter (which
     notes are shown, as the search's chips say). A note open (being
     taken, opened over the board, or as a page) puts those away for its
     text's Font, Styles, Paragraph and Clipboard; its own Pin, Colour,
     Labels, Date and Type are along its foot (59b drawActs). The deck's
     `jn-oncard` says which (deck.css). */
  function jnOnCard(){
    return !!(isNotesPage()&&jnOpenEd());
  }
  /* the note open: over the board, as a page, or being taken */
  function jnOpenEd(){
    return jnWriting()||(jnPageB&&jnPageB.take)||null;
  }
  function jnNotesAt(l){
    return l.map(function(x){return (jnFind(x.id,x.page)||{}).note;})
      .filter(Boolean);
  }
  /* what Collapse acts on: the selected notes, or every one shown when
     none is selected */
  function jnFoldTargets(){
    if(!jnPageB) return [];
    return jnPageB.sel.length?jnPageB.sel.slice():jnPageB.shown();
  }
  /* a notes page with nothing on it (what is in its bin aside) */
  function jnNoNotes(page){
    return !jnNotesOf(page).some(function(n){return !n.bin;});
  }
  function jnHomeSync(){
    if(!deckEl) return;
    var on=jnOnCard(),B=jnPageB;
    /* (design pass 58: notes selected, Filter makes way -- its Label, Type
       and Colour read as the bar's over the selected notes) */
    var picked=!on&&!!B&&isNotesPage()&&B.sel.length>0&&B.st.view!=='bin';
    /* (design pass 59: and Select makes way where there are no cards to
       select -- Dates, the graph, an empty page -- not two greyed buttons;
       a table's rows are selected as cards are) */
    var nocards=!on&&!!B&&isNotesPage()&&!B.shown().length;
    /* no layouts and no Search over a page with no notes */
    var nonotes=!!B&&isNotesPage()&&jnNoNotes(pres.name);
    /* and Filter and Arrange make way where there is nothing to filter or
       put in order: a page with no notes yet */
    var bare=nonotes&&nocards;
    /* the ribbon's Selected group: any notes selected, the bin's too */
    var selon=!on&&!!B&&isNotesPage()&&B.sel.length>0;
    if(deckEl.classList.contains('jn-oncard')!==on
       ||deckEl.classList.contains('jn-picked')!==picked
       ||deckEl.classList.contains('jn-selon')!==selon
       ||deckEl.classList.contains('jn-nocards')!==nocards
       ||deckEl.classList.contains('jn-nonotes')!==nonotes
       ||deckEl.classList.contains('jn-bare')!==bare){
      deckEl.classList.toggle('jn-oncard',on);
      deckEl.classList.toggle('jn-bare',bare);
      deckEl.classList.toggle('jn-nonotes',nonotes);
      deckEl.classList.toggle('jn-picked',picked);
      deckEl.classList.toggle('jn-selon',selon);
      /* in a narrow window Show folds before the selected notes' actions */
      var pl=$('#edit-tools .rbn-jnplace');
      if(pl) pl.classList.toggle('rbn-foldfirst',selon&&innerWidth<1170);
      deckEl.classList.toggle('jn-nocards',nocards);
      if(typeof syncRibbonGroups==='function') syncRibbonGroups();
    }
    if(!B||!isNotesPage()) return;
    /* (design pass 10: File's presentation and logbook of notes say which
       notes -- "these notes" said nothing of which) */
    var nsel=B.sel.length,which=nsel?'the '+(nsel===1?'selected note'
      :nsel+' selected notes'):'the notes shown';
    [['mi-jn-todeck','A presentation of '],['mi-jn-tolog','A logbook of ']]
      .forEach(function(x){
        var m=document.getElementById(x[0]);
        if(m&&m.textContent!==x[1]+which) m.textContent=x[1]+which;
      });
    function set(id,off,pressed,title){
      var b=document.getElementById(id);
      if(!b) return;
      if(b.disabled!==!!off) b.disabled=!!off;
      if(pressed!=null) b.setAttribute('aria-pressed',String(!!pressed));
      if(title&&b.title!==title) b.title=title;
    }
    /* (a note open: none of these groups shows) */
    if(on) return;
    jnPlacesSync(B);
    var sel=B.sel,bin=B.st.view==='bin';
    var shown=B.shown(),all=!!shown.length&&sel.length===shown.length;
    set('jn-c-all',!shown.length,all,all?'Unselect every note (Esc)'
      :'Select every note shown (Ctrl+A)');
    var picking=B.host.classList.contains('jn-ticks');
    set('jn-c-pick',!shown.length,picking,picking?'Hide the tick '
      +'boxes':'Show a tick on every note, to select notes with a click');
    var fl=jnNotesAt(jnFoldTargets()),folded=!!fl.length&&fl.every(function(n){
      return n.fold;});
    set('jn-c-fold',!fl.length||bin,folded,(folded?'Show the whole of ':
      'Show only the headings of ')+(sel.length?'the selected notes'
      :'every note shown (or select some first)'));
    var st=B.st;
    set('jn-f-lab',false,!!st.tag,st.tag?'Only the notes labelled \u201c'+st.tag
      +'\u201d: click to change':'Only the notes with a label');
    var ty=st.ntype?(st.ntype==='note'?{name:'Note'}
      :jnTypeOf(pres.name,st.ntype)):null;
    set('jn-f-type',false,!!ty,ty?'Only the notes of the type '+ty.name
      +': click to change':'Only the notes of a type');
    var has=jnHasKinds().filter(function(k){return k[0]===st.type;})[0];
    set('jn-f-has',false,!!has,has?'Only the '+has[2].toLowerCase()
      +': click to change':'Only notes with a checklist, pictures or links');
    var col=st.color?(st.color==='none'?'No colour':jnColor(st.color)[1]):'';
    set('jn-f-col',false,!!col,col?'Only the notes: '+col.toLowerCase()
      +': click to change':'Only the notes of a colour');
    /* a filter is there while some note has what it filters by, and Saved
       views while there is one */
    var live=jnNotesOf(pres.name).filter(function(n){
      return !n.tpl&&(bin||!n.bin);}),moved=false;
    function some(f){return live.some(f);}
    [['jn-f-lab',st.tag||some(function(n){return (n.labels||[]).length;})],
     ['jn-f-type',st.ntype||some(function(n){return n.type;})],
     ['jn-f-has',st.type||some(function(n){return n.items||(n.pics||[]).length
       ||jnHasLink(n);})],
     ['jn-f-col',st.color||some(function(n){return n.color;})],
     ['jn-f-views',jnViewsOf(pres.name).length]].forEach(function(x){
      var b=document.getElementById(x[0]);
      if(b&&b.hidden===!!x[1]){b.hidden=!x[1];moved=true;}
    });
    if(moved) rbnRegroupFor(document.getElementById('jn-f-lab'));
  }
  /* Show: the places with a note in them, how many, and the one on screen
     pressed. A page whose notes are all in Notes has nothing to choose, so
     the group makes way (deck.css jn-oneplace). */
  function jnPlacesSync(B){
    var all=jnNotesOf(pres.name),any=false,moved=false;
    $$('#jn-places [data-place]').forEach(function(b){
      var v=b.dataset.place,n=jnPick(all,{view:v}).length,
        on=(B.st.view===v),off=v!=='notes'&&!n&&!on;
      if(v!=='notes'&&!off) any=true;
      if(b.hidden!==off){b.hidden=off;moved=true;}
      b.setAttribute('aria-pressed',String(on));
      var c=b.querySelector('.jn-pn'),w=n?String(n):'';
      if(c&&c.textContent!==w){c.textContent=w;moved=true;}
    });
    if(deckEl.classList.contains('jn-oneplace')===any){
      deckEl.classList.toggle('jn-oneplace',!any);moved=true;}
    if(moved) rbnRegroupFor(document.getElementById('jn-p-notes'));
  }
  /* A filter's pop-up lists what the page's notes use, and the one on:
     a row for a type, colour or kind no note has finds nothing. A test
     for its rows ([value, ...]) by `what`: ntype, color or type (Has). */
  function jnFiltUsed(what,cur){
    var u={},bin=!!jnPageB&&jnPageB.st.view==='bin';
    jnNotesOf(pres.name).forEach(function(n){
      if(!!n.bin!==bin||n.tpl) return;
      if(what==='ntype') u[n.type||'note']=1;
      else if(what==='color') u[n.color||'none']=1;
      else {
        if(n.items) u.list=1;
        if((n.pics||[]).length) u.pic=1;
        if(jnHasLink(n)) u.link=1;
        if(n.due) u.due=1;
        if(n.day) u.day=1;
      }
    });
    return function(r){return !!u[r[0]]||r[0]===(cur||'');};
  }
  /* Has: what a note may have (the search's chips are the same) */
  function jnHasKinds(){
    return [['list','checklist','Checklists'],['pic','image','Pictures'],
      ['link','link','Web links'],['due','clock','Reminders'],
      ['day','calendar','Daily notes']];
  }
  /* the ones Home's Has offers: Reminders and Daily notes are places there
     (Show), and a saved view may still keep one */
  function jnHasOffered(cur){
    return jnHasKinds().filter(function(k){
      return k[0]===cur||!/^(due|day)$/.test(k[0]);});
  }
  /* a filter's pop-up: `rows` [[value, icon html, words, paint]], the one
     on now marked, and "Any" first */
  function jnFiltMenu(btn,head,any,rows,cur,fn){
    var m=jnMenu('jn-filtmenu');
    menuHead(m,head);
    /* (design pass 39: a long list of labels or types has a find field, as
       a note's Labels has -- twenty labels were a column to scroll down,
       and Enter takes the first found) */
    var say={Label:'Find a label',Type:'Find a type'}[head],q=null,bs=[];
    if(say&&rows.length>8){
      q=jnEl('input','jn-lab-q');
      q.type='text';q.placeholder=say;q.spellcheck=false;
      q.setAttribute('aria-label',say);
      m.appendChild(q);
    }
    if(!rows.length){
      m.appendChild(jnEl('p','jn-none-s',{Label:'No note has a label yet',
        Type:'No note has a type yet',Colour:'No note has a colour yet'}[head]
        ||'Nothing to filter by yet'));
      jnMenuAt(btn,m);
      return;
    }
    [['',bic('exit'),any,null]].concat(rows).forEach(function(r){
      var b=pjtMenuRow(m,r[1],r[2],function(){fn(r[0]);});
      if(r[3]) jnPaint(b,r[3]);
      /* a tag under another (#project/alpha) is under it here too */
      if(r[4]){b.classList.add('jn-nav-sub');b.style.setProperty('--jn-d',r[4]);}
      if(r[0]===(cur||'')){b.classList.add('on');b.setAttribute('aria-current','true');}
      bs.push([b,String(r[2]).toLowerCase()]);
    });
    if(q){
      q.addEventListener('input',function(){
        var v=q.value.trim().toLowerCase();
        bs.forEach(function(x,i){
          x[0].style.display=v&&i>0&&x[1].indexOf(v)<0?'none':'';});
      });
      q.addEventListener('keydown',function(e){
        keysHeld(e);
        if(e.key==='Escape'){e.preventDefault();overlayDrop(m);return;}
        if(e.key!=='Enter') return;
        e.preventDefault();
        var hit=bs.filter(function(x,i){return i>0&&x[0].style.display!=='none';})[0];
        if(hit) hit[0].click();
      });
    }
    jnMenuAt(btn,m);
    if(q) setTimeout(function(){try{q.focus();}catch(e){}},30);
  }
  /* Home's Search, View and Sort are the board's own controls, on the
     ribbon. A notes page's board is drawn again for each
     page opened, and the ribbon's controls are there for good, so they are
     bound once, here, and act on the board on screen (59b jnBoard: qInput,
     qKey, qFocus, qBlur, view). */
  function jnHomeSearchBoot(){
    var q=document.getElementById('jn-q');
    if(!q) return;
    q.addEventListener('input',function(){if(jnUp()) jnPageB.qInput();});
    q.addEventListener('keydown',function(e){
      if(jnUp()) jnPageB.qKey(e);});
    q.addEventListener('focus',function(){if(jnUp()) jnPageB.qFocus();});
    q.addEventListener('blur',function(){if(jnUp()) jnPageB.qBlur();});
  }
  /* a view pressed on Home: Graph is a switch of its own over the cards'
     view (59f), and a view of the cards pressed turns it off */
  function jnHomeView(v){
    var B=jnPageB;
    if(!B) return;
    if(v==='graph'){jnGraphSet(B,!jnGraphOnFor(B));return;}
    if(jnGraphOnFor(B)) jnGraphSet(B,false);
    B.view(v);
  }
  /* Home's Sort ▾: the orders (59b JN_SORTS), the one on now ticked */
  function jnSortMenu(b){
    var m=jnMenu('jn-sortmenu'),cur=jnPref('sort','mine');
    menuHead(m,'Sort by');
    JN_SORTS.forEach(function(s){
      var r=pjtMenuRow(m,'',s[1],function(){
        jnFoldShut(b);jnPrefSet('sort',s[0]);jnBoardsDraw();});
      if(s[0]===cur){r.classList.add('on');r.setAttribute('aria-current','true');}
    });
    jnMenuAt(b,m);
  }
  function jnHomeBoot(){
    var acts={
      'jn-c-all':function(){
        if(!jnPageB) return;
        var s=jnPageB.shown();
        if(s.length&&jnPageB.sel.length===s.length) jnPageB.unsel();
        else jnPageB.selAll();
      },
      'jn-c-pick':function(){
        if(!jnPageB) return;
        var on=!jnPageB.host.classList.contains('jn-ticks');
        jnPageB.host.classList.toggle('jn-ticks',on);
        if(!on) jnPageB.unsel();
        jnHomeSync();
      },
      'jn-c-fold':function(){
        var l=jnFoldTargets(),ns=jnNotesAt(l);
        if(!ns.length) return;
        var folded=ns.every(function(n){return n.fold;});
        jnSet(l,{fold:folded?null:1});
      },
      'jn-f-lab':function(b){
        if(!jnPageB) return;
        /* only the labels some note wears */
        var live=jnNotesOf(pres.name).filter(function(n){return !n.bin&&!n.tpl;});
        jnFiltMenu(b,'Label','Any label',jnLabelTree(jnPageB.labels())
          .filter(function(t){
            return t.l===jnPageB.st.tag||live.some(function(n){
              return jnWears(n,t.l);});}).map(function(t){
          return [t.l,bic('tag'),t.name,null,t.d];}),jnPageB.st.tag,function(v){
          jnPageB.filt('tag',v);});
      },
      'jn-f-type':function(b){
        if(!jnPageB) return;
        var u=jnFiltUsed('ntype',jnPageB.st.ntype);
        jnFiltMenu(b,'Type','Any type',[['note',bic('notes'),'Note, of no type',
          null]].concat(jnTypesOf(pres.name).map(function(t){
            return [t.id,bic(t.ic||'notes'),t.name,t.color];})).filter(u),
          jnPageB.st.ntype,function(v){jnPageB.filt('ntype',v);});
      },
      'jn-f-has':function(b){
        if(!jnPageB) return;
        jnFiltMenu(b,'Has','Any note',jnHasOffered(jnPageB.st.type).map(function(k){
          return [k[0],bic(k[1]),k[2],null];}).filter(jnFiltUsed('type',
            jnPageB.st.type)),jnPageB.st.type,function(v){
          jnPageB.filt('type',v);});
      },
      'jn-f-col':function(b){
        if(!jnPageB) return;
        jnFiltMenu(b,'Colour','Any colour',jnColors().map(function(c){
          return [c[0]||'none',bic('palette'),c[1],c[0]||null];}).filter(
            jnFiltUsed('color',jnPageB.st.color)),
          jnPageB.st.color,function(v){jnPageB.filt('color',v);});
      },
      /* saved views (59l) */
      'jn-f-views':function(b){if(jnPageB) jnViewsMenu(b,jnPageB,pres.name);},
      'jn-view-save':function(){if(jnPageB) jnViewSave(jnPageB,pres.name);},
      'jn-view-edit':function(){if(jnPageB) jnEditViews(jnPageB,pres.name);},
      /* Home's Calendar ▾, while the calendar steps aside (59g), and
         View's Order ▾ */
      'jn-calpop':function(b){if(jnPageB) jnCalPop(jnPageB,b);},
      'jn-sort':function(b){jnSortMenu(b);}
    };
    /* Show's places (jnPlacesSync) */
    $$('#jn-places [data-place]').forEach(function(b){
      acts[b.id]=function(){
        jnFoldShut(b);if(jnPageB) jnPageB.go(b.dataset.place);};
    });
    $$('#jn-views [data-view]').forEach(function(b){
      acts[b.id]=function(){jnFoldShut(b);jnHomeView(b.dataset.view);};
    });
    jnHomeSearchBoot();
    Object.keys(acts).forEach(function(id){
      var b=document.getElementById(id);
      if(b) b.addEventListener('click',function(e){
        e.stopPropagation();
        if(!jnUp()) return;
        setTimeout(function(){acts[id](b);},0);
      });
    });
  }
  /* a list item's words (plain text) or a note's title (one line) has the
     caret: the ribbon's controls that do not reach them stand greyed
     (deck.css) */
  function jnPlainFocus(){
    function sync(){
      var dk=document.getElementById('deck'),a=document.activeElement;
      if(!dk) return;
      var tt=!!(a&&a.classList&&a.classList.contains('jn-ed-title'));
      /* (and while a menu or a field of a checklist note has the keys) */
      var it=!tt&&!!(a&&a.classList&&a.classList.contains('jn-it-t')
        ||document.querySelector('.jn-ed .jn-ed-main.is-list'));
      if(dk.classList.contains('jn-it-caret')!==it)
        dk.classList.toggle('jn-it-caret',it);
      if(dk.classList.contains('jn-title-caret')!==tt)
        dk.classList.toggle('jn-title-caret',tt);
    }
    document.addEventListener('focusin',sync,true);
    document.addEventListener('focusout',function(){setTimeout(sync,0);},true);
  }
  function jnBoot(){
    var nh=jnHostEl();
    if(nh) nh.addEventListener('keydown',function(e){keysHeld(e,true);});
    jnPlainFocus();
    jnPressBoot();
    jnDaysBoot();                    /* Today and Calendar (59g) */
    jnTypesBoot();                   /* Table, Group by type, Edit types */
    jnTplBoot();                     /* From a template */
    jnQuickBoot();                   /* Quick note, Alt+Shift+N */
    jnGotoBoot();                    /* Go to note, Ctrl+O (59i) */
    jnHomeBoot();                    /* Home's Notes and Filter */
    window.addEventListener('blur',jnFlush);
    window.addEventListener('pagehide',jnFlush,true);
    window.addEventListener('beforeunload',jnFlush,true);
    document.addEventListener('keydown',jnPageKey,true);
    /* (Quick note and Go to note over Home, or a notebook) */
    document.addEventListener('keydown',function(e){
      if(deckEl.hidden) jnFrontKey(e);});
    document.addEventListener('paste',jnPagePaste,true);
    [['jn-new-note',function(){jnPageB&&jnPageB.takeOpen('text');}],
     ['jn-new-list',function(){jnPageB&&jnPageB.takeOpen('list');}],
     ['jn-new-pic',function(){jnPageB&&jnPageB.takeOpen('pic');}],
     ['jn-new-draw',function(){jnPageB&&jnPageB.takeOpen('draw');}],
     ['jn-imp-keep',function(){jnImportKeep();}],
     ['jn-imp-text',function(){jnImportText();}],
     /* Insert, into the note being written (or a new one) */
     ['jn-ins-pic',function(){jnIntoNote('pic');}],
     ['jn-ins-draw',function(){jnIntoNote('draw');}],
     ['jn-ins-items',function(){jnIntoNote('items');}],
     ['jn-ins-field',function(){jnIntoNote('field');}],
     ['jn-labels',function(){if(jnUp()) jnEditLabels(pres.name);}]
    ].forEach(function(x){
      var b=document.getElementById(x[0]);
      if(b) b.addEventListener('click',function(e){
        e.stopPropagation();setTimeout(x[1],0);});
    });
    /* Import and "Use notes in" are in the File menu */
    menuAction('#mi-jn-keep',jnImportKeep);
    menuAction('#mi-jn-text',jnImportText);
    menuAction('#mi-jn-todeck',function(){jnMakeFrom('deck',jnTargets());});
    menuAction('#mi-jn-tolog',function(){jnMakeFrom('logbook',jnTargets());});
    menuAction('#mi-jn-print',jnPrint);
    menuAction('#mi-jn-txt',function(){jnExport(false);});
    menuAction('#mi-jn-md',function(){jnExport(true);});
    WIN_OPS.notes=function(a,deck){
      if(!a||!Array.isArray(a.ops)||!pres||pres.name!==deck) return;
      var any=false;
      a.ops.forEach(function(op){if(jnOp(pres,op)) any=true;});
      if(!any) return;
      markDirty();jnBoardsDraw();
    };
    setInterval(function(){try{jnDueTick();}catch(e){}},30000);
    setTimeout(function(){try{jnDueTick();}catch(e){}},6000);
    /* a page in the background draws nothing: the cards are put in their
       columns as it is come back to */
    window.addEventListener('focus',function(){
      jnBoards.forEach(function(b){if(b.host.isConnected) b.laySoon();});});
    var A=window.SemApp;
    if(!A) return;
    window.SemApp.deckNewNotes=function(keep){
      if(keep===true) newNotesKeep();
      else if(keep&&keep.askFirst) newAskFirst('notes');
      else newNotes();};
    window.SemApp.notesDropTake=jnDropTake;
    /* for the tests */
    A.notesOf=function(p){return deep(jnNotesOf(p||(pres&&pres.name)));};
    A.notesDo=function(p,ops){return jnDo(p,ops);};
    A.notesImport=function(files,p){return jnImport(files,p);};
    A.notesTick=jnDueTick;
    jnInBoot();
  }
