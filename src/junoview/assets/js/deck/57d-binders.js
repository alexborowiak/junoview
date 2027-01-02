/* 57d-binders.js: binders: separate presentations side by side.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Binders: separate presentations side by side ----
     A binder is a record of its own, listed and kept like any
     presentation: {name, kind:'binder', slides:[], members:[{deck, own}],
     at, play}. Each member is a presentation with its own look,
     sections, parts and numbering. A linked member is an existing
     presentation, edited where it lives, and its tab shows its path on
     hover. An own member is a copy kept in the binder, named
     "<binder> - <deck>". The editor holds one deck at a time, so a binder
     opens one member: the binder's tab is lit, the sheet tabs are its
     members, and the strip heads the member on screen and lists the
     others as headings that the fold rule opens and closes (an open one
     shows its slides as pictures; a click on one shows that slide).
     Presenting shows one member, and the arrow keys stop at its ends:
     only a show of the project itself (folderPlay in 57v-folders.js) goes
     on into another. Download binder writes one .junoview.html holding the
     binder and a copy of every member, which opens as a binder again. */
  var binderCtx=null;        /* {name} while one of its members is shown */
  var binderOpenMem={};      /* binder -> {deck: open in the strip} */
  function isBinderPres(p){return !!(p&&p.kind==='binder');}
  function binderNorm(p){
    var b={name:String((p&&p.name)||'binder'),kind:'binder',slides:[],
      members:[],at:(p&&typeof p.at==='string')?p.at:''};
    var seen={};
    ((p&&Array.isArray(p.members))?p.members:[]).forEach(function(m){
      var d=(m&&typeof m.deck==='string')?m.deck:'';
      if(!d||seen[d]) return;
      seen[d]=1;
      /* ro: a copy kept read only in the folder */
      var mo=m.own?{deck:d,own:1}:{deck:d};
      if(m.own&&m.ro) mo.ro=1;
      /* kept out of the tabs, listed last in File control */
      if(m.hide) mo.hide=1;
      if(m.own&&typeof m.src==='string'&&m.src&&m.src!==d) mo.src=m.src;
      /* the folder of the project it sits in ('' at the top) */
      var md=(typeof projPathNorm==='function')?projPathNorm(m.loc):'';
      if(md) mo.loc=md;
      b.members.push(mo);
    });
    if(p&&typeof p.folder==='string'&&p.folder) b.folder=p.folder;
    /* its files made one presentation each, once (folderOneEach) */
    if(p&&p.one) b.one=1;
    /* the brand kit its new presentations start with, by id */
    if(p&&/^[A-Za-z0-9_-]{1,40}$/.test(String(p.kit||''))) b.kit=String(p.kit);
    /* ...and the files it took the place of (binderTwins, folderOneEach) */
    if(p&&Array.isArray(p.gone)){
      var gs=p.gone.filter(function(x,i,a){
        return typeof x==='string'&&x&&a.indexOf(x)===i&&!seen[x];});
      if(gs.length) b.gone=gs;
    }
    /* a project's own folders and the files that are not presentations
       (pictures, references); see 57w-projects.js */
    if(typeof projDirsNorm==='function'){
      var ds=projDirsNorm(p&&p.dirs);
      if(ds.length) b.dirs=ds;
      var fs=projFilesNorm(p&&p.files);
      if(fs.length) b.files=fs;
    }
    /* each picture's notes and the photo albums (57y2) */
    if(typeof pnNorm==='function'){
      var pn=pnNorm(p&&p.pnotes,b.files||[]);
      if(Object.keys(pn).length) b.pnotes=pn;
      var al=albNorm(p&&p.albums,b.files||[]);
      if(al.length) b.albums=al;
    }
    /* how File control is shown to people, and the line under the
       project's name there (57z2) */
    if(p&&(p.look==='list'||p.look==='spot')) b.look=p.look;
    if(p&&typeof p.about==='string'&&p.about) b.about=p.about;
    /* a folder's custom shows */
    if(p&&Array.isArray(p.shows)&&typeof folderShowsNorm==='function'){
      var sh=folderShowsNorm(p.shows);
      if(sh.length) b.shows=sh;
    }
    return b;
  }
  function binderRec(name){
    if(!name) return null;
    var d=loadDraft(name)||savedByName(name);
    if(isBinderPres(d)) return binderNorm(d);
    /* a document with a group is read as a binder whose first member is
       itself (57g-kinds.js) */
    return (typeof groupRec==='function')?groupRec(name):null;
  }
  function binderMemberHere(deck){return !!(draftGet(deck)||savedByName(deck));}
  function binderHas(name,deck){
    var b=binderRec(name);
    return !!(b&&b.members.some(function(m){return m.deck===deck;}));
  }
  /* the binder whose member is on screen, or '' */
  function binderOn(){
    if(!(binderCtx&&!deckEl.hidden&&pres&&pres.name)) return '';
    if(binderHas(binderCtx.name,pres.name)) return binderCtx.name;
    /* An empty project taken up is the one in hand over the file that
       was loaded under its page (it has none of its own to load), until
       another file is opened (projEmptyHand) or its first file is loaded
       in its place (binderOwnOn) */
    return (binderCtx.under===pres.name&&!!binderRec(binderCtx.name))
      ?binderCtx.name:'';
  }
  /* project `bn` in hand with a file of its own under its page */
  function binderOwnOn(bn){
    return binderOn()===bn&&binderHas(bn,pres.name);
  }
  /* every copy kept in a binder, and whose it is: listed under its binder
     (the Files pane) and found by search, not loose among the
     presentations */
  function binderOwnNames(){
    var out={};
    savedNameList().concat(draftNames()).forEach(function(n){
      var f=presFacts(n);
      if(f&&f.kind==='binder')
        (f.own||[]).concat(f.gone||[]).forEach(function(d){out[d]=n;});
    });
    return out;
  }
  /* a member's name without the binder's: an own copy is "<binder> - x" */
  /* A binder's file name never includes its kind. The folder's name is
     stripped from a linked file's name too, and a trailing " - logbook"
     or " - starboard" (the icon says that); a name that would be left
     empty is kept whole. */
  /* the name on disk stays what it was (folderFileNames): an own copy
     without the folder's name, nothing else changed */
  function binderShortDisk(bn,m){
    var p=bn+' - ';
    return (m.own&&m.deck.indexOf(p)===0)?m.deck.slice(p.length):m.deck;
  }
  function binderShort(bn,m){
    var p=bn+' - ',n=m.deck;
    while(n.indexOf(p)===0&&n.length>p.length) n=n.slice(p.length);
    /* (a visited file's name goes on with its mark: 57z3 visitMark) */
    var k=n.replace(/\s+-\s+(?:logbook|starboard)(\u2060*)$/i,'$1');
    return k.trim()?k:n;
  }
  /* a change to the binder's record -- never the deck on screen, so it
     goes where a closed deck's change goes (closedDeckEdit) */
  function binderEdit(name,fn){
    /* a group is kept on its document */
    if(typeof groupEditAsBinder==='function'
       &&!isBinderPres(loadDraft(name)||savedByName(name))&&groupRec(name))
      return groupEditAsBinder(name,fn);
    var hit=closedDeckEdit(name,function(d){
      if(!isBinderPres(d)) return false;
      var b=binderNorm(d);
      if(fn(b)===false) return false;
      d.members=b.members;d.at=b.at;
      if(b.one) d.one=1;
      if(b.gone&&b.gone.length) d.gone=b.gone; else delete d.gone;
      if(b.shows&&b.shows.length) d.shows=b.shows; else delete d.shows;
      /* a project's folders and files */
      if(b.dirs&&b.dirs.length) d.dirs=b.dirs; else delete d.dirs;
      if(b.files&&b.files.length) d.files=b.files; else delete d.files;
      if(b.kit) d.kit=b.kit; else delete d.kit;
      if(b.look) d.look=b.look; else delete d.look;
      if(b.about) d.about=b.about; else delete d.about;
      /* a file deleted in the same change takes its notes and its place in
         the albums with it */
      var pn=typeof pnNorm==='function'?pnNorm(b.pnotes,b.files||[]):{};
      if(Object.keys(pn).length) d.pnotes=pn; else delete d.pnotes;
      var al=typeof albNorm==='function'?albNorm(b.albums,b.files||[]):[];
      if(al.length) d.albums=al; else delete d.albums;
      return true;
    });
    if(hit&&APP.mode==='app'&&typeof scheduleAutosave==='function'){
      scheduleAutosave();
      /* that saves the file on screen, which may be kept as a file of its
         own; the project's record is owed to junoview_project.json, and
         kept here until that has it */
      var rec=savedDeck(projectPres,name);
      if(rec){
        if(!draftGet(name)) draftSet(name,JSON.stringify(rec),true);
        cpsColKept(name);
      }
    }
    if(hit){
      renderPresentationHub();shtWas='';
      /* The strip shows the binder too. Without this, a change to the
         binder on screen (presentations copied in, renamed) left the other
         headings stale. */
      if(!deckEl.hidden&&binderOn()===name) renderFilm();
      /* on disk, its group file; on screen, its page */
      if(typeof folderOwe==='function') folderOwe(name);
      if(typeof folderPageLive==='function') folderPageLive();
      /* and its list of files, whichever route the change came by */
      if(typeof pjtRender==='function') pjtRender();
    }
    return hit;
  }
  /* a free name for something new: base, "base 2", ... */
  function binderFreeName(base){
    var nm=base,k=1;
    while(savedByName(nm)||draftGet(nm)||draftUnread(nm)){k++;nm=base+' '+k;}
    return nm;
  }
  /* The order of a binder's tabs as data, pure: one per member, with the
     one on screen marked and any member that is gone marked missing */
  function binderTabs(b,onScreen,here){
    return b.members.map(function(m,i){
      return {key:'m:'+m.deck,id:'',at:i,n:0,deck:m.deck,member:true,
        own:!!m.own,name:binderShort(b.name,m),part:false,color:'',
        on:m.deck===onScreen,missing:!here(m.deck),hide:!!m.hide};
    /* a file hidden from the tabs has none -- but while it is the one on
       screen, so you can see where you are */
    }).filter(function(t){return !t.hide||t.on;});
  }
  /* ---- No new binders ----
     A talk you add presentations to is the group, so Add a presentation
     is the one way to make one. Existing binders still open and work, and
     can be deleted. */
  /* ---- opening one, and moving between its members ------------------ */
  /* every door that opens a presentation by name asks this first
     (choosePresentation, the router's deckOpen): a binder opens its
     member; any other deck, opened on its own, leaves the binder */
  /* ---- A project's file, opened by itself ----
     A file opened by name (Home, Open, Search, a link) opens alone, with
     none of its project's tabs or panes, and the button beside Save names
     the project and opens it (projNameSync). It opens in the project when
     the project is the one on screen, and when an address or a reload
     comes back to it there: a file shown in its project has no tab of its
     own (binderShow), one open by itself has. */
  var binderAlone='';
  /* the binder whose own file `nm` is, or '' (not a twin, not one gone) */
  function binderOwnOf(nm){
    var out='';
    if(!nm) return out;
    savedNameList().concat(draftNames()).forEach(function(bn){
      if(out||bn===nm) return;
      var f=presFacts(bn);
      if(f&&f.kind==='binder'&&(f.own||[]).indexOf(nm)>=0) out=bn;
    });
    return out;
  }
  function binderHomeOf(nm){
    var out='',twin='';
    if(!nm) return out;
    var bins=[];
    savedNameList().concat(draftNames()).forEach(function(bn){
      if(bn===nm||bins.indexOf(bn)>=0) return;
      var f=presFacts(bn);
      if(f&&f.kind==='binder') bins.push(bn);
    });
    bins.forEach(function(bn){
      if(out) return;
      var f=presFacts(bn);
      if((f.own||[]).indexOf(nm)>=0||(f.gone||[]).indexOf(nm)>=0) out=bn;
    });
    if(out) return out;
    /* ...or a binder that keeps a copy of it, older or newer: the two are
       made one as the binder opens (binderTwins) */
    bins.forEach(function(bn){
      if(twin) return;
      var b=binderRec(bn);
      ((b&&!b.group&&b.members)||[]).forEach(function(m){
        if(!twin&&m.own&&!m.src&&binderTwinOf(bn,m.deck)===nm) twin=bn;});
    });
    return twin;
  }
  /* ---- A file and its copy in a binder, made one ----
     A binder's file named for a file outside every binder, holding most
     of that file's slides (the same slide ids), is a copy of it. The
     binder keeps the one edited last and sets the other aside: kept,
     never listed, opened as the binder. Nothing is deleted. A file
     brought in by Bring it in (its `src`) is a deliberate copy and is
     left alone. */
  function binderSidSet(nm){
    var d=loadDraft(nm)||savedByName(nm),ids={},n=0;
    ((d&&d.slides)||[]).forEach(function(s){
      if(s&&s.sid&&!ids[s.sid]){ids[s.sid]=1;n++;}});
    return {ids:ids,n:n};
  }
  function binderTwinOf(bn,deck){
    var p=bn+' - ';
    if(deck.indexOf(p)!==0) return '';
    var nm=deck.slice(p.length);
    if(!nm||!(loadDraft(nm)||savedByName(nm))) return '';
    var f=presFacts(nm);
    if(!f||f.kind==='binder'||f.kind==='view') return '';
    var a=binderSidSet(nm),b=binderSidSet(deck),k=0;
    if(!a.n||!b.n) return '';
    Object.keys(a.ids).forEach(function(x){if(b.ids[x]) k++;});
    return (k*2>=Math.min(a.n,b.n))?nm:'';
  }
  function binderTwins(nm){
    var b=binderRec(nm);
    if(!b||b.group) return '';
    var kept=binderOwnNames(),said='';
    /* a file named as this binder names its kept files ("<binder> - x")
       and in no other binder, but shown as kept outside it, belongs to
       this binder */
    var pfx=nm+' - ',back=b.members.filter(function(m){
      return !m.own&&m.deck.indexOf(pfx)===0&&binderMemberHere(m.deck)
        &&folderOf(m.deck).length===1;});
    if(back.length) binderEdit(nm,function(x){
      x.members.forEach(function(y){
        if(back.some(function(z){return z.deck===y.deck;})) y.own=1;});
    });
    b.members.forEach(function(m){
      /* a file brought in on purpose (src) stays apart from where it
         came from, as Bring it in says */
      if(!m.own||m.src) return;
      var tw=binderTwinOf(nm,m.deck);
      if(!tw||kept[tw]) return;
      /* the one open is the one being typed in, whatever the dates say:
         the other going would take the next words with it */
      var onIn=!!(pres&&pres.name===m.deck),onOut=!!(pres&&pres.name===tw);
      var newer=onOut||(!onIn
        &&(+deckMeta(tw).edited||0)>=(+deckMeta(m.deck).edited||0));
      binderEdit(nm,function(x){
        var at=-1;
        x.members.forEach(function(y,i){if(y.deck===m.deck) at=i;});
        if(at<0) return false;
        x.gone=(x.gone||[]).filter(function(g){return g!==tw&&g!==m.deck;});
        if(newer){
          x.members[at]=Object.assign({},x.members[at],{deck:tw,own:1});
          x.gone.push(m.deck);
          if(x.at===m.deck) x.at=tw;
          binderRunsTo(x,m.deck,tw);
        } else x.gone.push(tw);
      });
      kept[tw]=1;
      /* (the copy open stays as it is, and so does the file outside) */
      if(onIn) return;
      said='“'+tw+'” and the copy of it kept in the project “'+nm+'” are one '
        +'file now: the project keeps the '+(onOut?'one that is open'
        :newer?'one outside it, which was changed last'
        :'copy, which was changed last')+'.';
    });
    if(said) toast(said,9000);
    return said;
  }
  /* does `nm`, a file of project `home`, open in the project? `back`: an
     address or a reload names it, not a press */
  function binderTakes(home,nm,back){
    if(binderOn()===home&&!document.body.classList.contains('welcoming'))
      return true;
    /* one the project keeps under another name now opens as the project */
    if(((presFacts(home)||{}).own||[]).indexOf(nm)<0) return true;
    var open=back?rawOpenNames():[];
    return open.indexOf(home)>=0&&open.indexOf(nm)<0;
  }
  function binderAdopt(){
    if(binderCtx||!pres||!pres.name||pres.name===binderAlone) return;
    var home=binderHomeOf(pres.name);
    if(home&&binderTakes(home,pres.name,true)) binderOpenFor(home,pres.name);
  }
  /* a file's own tab, left from when it was open by itself, goes: the
     project shows it now */
  function binderTabDrop(nm){
    if(rawOpenNames().indexOf(nm)<0) return;
    if(typeof APP!=='undefined'&&APP.tabsForget) APP.tabsForget('pres:'+nm);
    ssSet(OPEN_PRES_KEY,JSON.stringify(rawOpenNames().filter(
      function(n){return n!==nm;})));
  }
  /* the binder opened on a file of it */
  function binderOpenFor(home,nm){
    /* a file of the project opened from outside (Home, Open, a link) is a
       file open, so File control standing for "nothing open" gives way */
    if(typeof projPageKey!=='undefined'&&projPageKey==='empty'){
      projPageClose(true);
      if($('#deck-folder')&&typeof folderPageClose==='function')
        folderPageClose();
    }
    binderTabDrop(nm);
    binderOpen(home,nm);
  }
  function binderOpenIf(nm,back){
    var f=presFacts(nm);
    if(!f||f.kind!=='binder'){
      var home=binderHomeOf(nm);
      if(home&&binderTakes(home,nm,back)){binderOpenFor(home,nm);return true;}
      binderAlone=nm;
    }
    if(!f||f.kind!=='binder'){
      /* a document with a group opens as its group */
      if(typeof groupOf==='function'&&(groupOf(nm)||[]).length){
        /* a group opened becomes a folder, and opens as one */
        var fn=(typeof folderFromGroup==='function')?folderFromGroup(nm):'';
        if(fn){binderOpen(fn,nm);return true;}
        groupCtxFor(nm);return false;}
      /* a page of the project's own (File control, a picture) goes with
         the project */
      var under=projUp()||projPageKey==='empty'
        ||!!binderCtx&&binderCtx.under===nm;
      binderCtx=null;
      if(under){
        if(typeof projPageClose==='function') projPageClose(true);
        if(typeof folderPageClose==='function'&&$('#deck-folder'))
          folderPageClose();
      }
      /* the file on screen in a binder, opened by itself: the binder's
         page goes too, so File control does not stay up over a file that
         is no longer in a binder */
      if(typeof folderPageFollow==='function') folderPageFollow();
      return false;
    }
    projOpenOn(nm);
    return true;
  }
  function binderOpen(nm,member,slide){
    var b=binderRec(nm);
    if(!b) return;
    binderAlone='';
    projGoing=nm;
    setTimeout(function(){projGoing='';},0);
    /* another project's page (its File control, a picture) does not stay
       up over this one */
    if(typeof projPageBn!=='undefined'&&projPageBn&&projPageBn!==nm)
      projPageClose(true);
    if(typeof fdpFor!=='undefined'&&fdpFor&&fdpFor!==nm&&$('#deck-folder'))
      folderPageClose();
    /* a file and its copy in the binder are made one, before the files
       are made one presentation each */
    if(typeof binderTwins==='function'&&binderTwins(nm)){
      b=binderRec(nm);
      if(member&&!b.members.some(function(m){return m.deck===member;})){
        var tw=binderTwinOf(nm,member);
        member=(tw&&b.members.some(function(m){return m.deck===tw;}))
          ?tw:undefined;
      }
    }
    if(member&&!b.members.some(function(m){return m.deck===member;})){
      var mg=(b.gone||[]).indexOf(member)>=0;
      if(mg) member=undefined;
    }
    /* a file of several presentations becomes a file for each */
    if(typeof folderOneEach==='function'&&folderOneEach(nm)){
      b=binderRec(nm);
      if(member&&!b.members.some(function(m){return m.deck===member;}))
        member=undefined;
    }
    /* a folder in the folder is opened by its own tab, never shown as a
       file */
    var here=b.members.filter(function(m){return binderMemberHere(m.deck)
      &&!(typeof folderIsOne==='function'&&folderIsOne(m.deck));});
    function inIt(d){return !!d&&here.some(function(m){return m.deck===d;});}
    /* the member this browser showed last is kept here, not written into
       the binder on every switch; else the binder's own */
    var last=binderAt(nm);
    var to=member||(inIt(last)?last:inIt(b.at)?b.at:(here[0]&&here[0].deck));
    /* a folder whose files are all elsewhere (its group file opened by
       itself) opens on its page, which brings them in */
    if(!to&&b.members.length&&typeof folderPageAlone==='function'){
      folderPageAlone(nm);
      return;
    }
    if(!to){
      /* an empty project opens as itself, on File control, ready for its
         first file */
      projEmptyHand(nm);
      return;
    }
    if(typeof projTabsTake==='function') projTabsTake(nm);
    noteSessionOpen(nm);   /* the binder's tab: its members have none */
    binderCtx={name:nm};
    binderShow(to,slide);
    /* files that went into the default folder one by one move into the
       binder's folder, after the open so it is not held up */
    if(typeof folderHomeMove==='function')
      setTimeout(function(){folderHomeMove(nm);},2500);
  }
  /* the member this browser showed last in each binder */
  var BINDER_AT_KEY=PFX+'binder-at';
  function binderAtAll(){
    var o=null;
    try{o=JSON.parse(lsGet(BINDER_AT_KEY)||'null');}catch(e){o=null;}
    return (o&&typeof o==='object'&&!Array.isArray(o))?o:{};
  }
  function binderAt(nm){var v=binderAtAll()[nm];return typeof v==='string'?v:'';}
  function binderAtSet(nm,deck){
    var o=binderAtAll();
    if(deck) o[nm]=deck; else delete o[nm];
    lsSet(BINDER_AT_KEY,JSON.stringify(o),true);
  }
  /* member `deck` on screen, in the mode you are in: the editor, or the
     show, which goes on with it (`back`: it goes back to it, goFile) */
  function binderShow(deck,slide,back){
    var nm=binderCtx&&binderCtx.name;
    if(!nm) return;
    /* a folder in the folder opens as itself */
    if(typeof folderIsOne==='function'&&folderIsOne(deck)){
      binderOpen(deck);folderPageSoon(deck);return;}
    var A=window.SemApp||{};
    var viewing=(mode==='view'&&!deckEl.hidden);
    if(((presFacts(nm)||{}).own||[]).indexOf(deck)>=0) binderTabDrop(deck);
    var same=(deck===pres.name);
    function put(){
      if(!same){
        if(A.exitStyling) A.exitStyling();
        if(pres&&pres.name){
          noteOpenSlide(pres.name,cur);
          if(!viewing&&typeof deckViewNote==='function')
            deckViewNote(pres.name);
        }
        lsSet(PFX+'last',deck);
        loadPresentation(deck);
        activePane=-1;
      }
      var n=(pres.slides||[]).length;
      /* the slide asked for; else where it was left -- and the member on
         screen already stays on the slide it is on */
      cur=(typeof slide==='number')?Math.max(0,Math.min(n-1,slide))
        :same?Math.max(0,Math.min(n-1,cur)):openSlideOf(deck,n);
      binderFoldRule(nm,deck);
      /* remembered here, not written into the binder, which would make
         every switch a change to save */
      if(binderAt(nm)!==deck) binderAtSet(nm,deck);
    }
    if(viewing){goFile(put,back);return;}
    put();
    openDeck('edit');
    /* its zoom and place as they were left this visit */
    if(!same&&typeof deckViewPut==='function') deckViewPut(deck);
  }
  /* ---- adding, copying, moving, removing ----------------------------- */
  /* the presentations a binder can take: decks, not views, collections or
     binders, and not one it holds already */
  function binderCandidates(nm){
    var b=binderRec(nm),have={},kept=binderOwnNames();
    (b?b.members:[]).forEach(function(m){have[m.deck]=1;});
    /* and not a copy another binder keeps, which belongs to that binder */
    return libraryRows().filter(function(r){
      var f=presFacts(r.name)||{};
      /* a folder may hold folders, but never itself or one that holds
         it */
      if(f.kind==='binder') return !have[r.name]&&r.name!==nm
        &&!(typeof folderContains==='function'&&folderContains(r.name,nm));
      return !have[r.name]&&!kept[r.name]&&r.name!==nm&&!r.view&&!r.col;
    });
  }
  function binderCopyOf(nm,src){
    var d=(pres&&pres.name===src)?pres:(loadDraft(src)||savedByName(src));
    if(!d) return '';
    var name=binderFreeName(nm+' - '+src);
    var cp=deep(d);cp.name=name;delete cp.origin;
    if(!draftSet(name,JSON.stringify(cp),true)) return '';
    projectKeepNew(cp);
    return name;
  }
  /* In the desktop app, a deck that is never on screen goes into the
     project as it is made. A save writes only the decks the project
     holds and the one on screen, so a binder, a copy kept in one, or an
     unlinked talk copy would otherwise live only in this browser's store
     and be missing on another computer. */
  function projectKeepNew(d){
    if(typeof APP==='undefined'||APP.mode!=='app'||!d||!d.name) return;
    var c=normPres(deep(d)),i=-1;
    delete c.origin;
    projectPres.forEach(function(p,k){if(p&&p.name===d.name) i=k;});
    if(i>=0) projectPres[i]=c; else projectPres.push(c);
    if(typeof scheduleAutosave==='function') scheduleAutosave();
  }
  /* ---- The picker ----
     Your presentations by folder, to tick, with Find. Each one's slides
     show beside the list as you point at it or reach it with the keys.
     The foot copies or moves the ticked ones into the project. The list
     is one Tab stop: Up and Down, Space to tick, Enter to copy the ticked
     ones in, Escape to close. */
  var bpState=null;   /* {nm, picked:{name:1}, how} while it is open */
  /* `how` 'open' is the bar's Open, which also takes a file from this
     computer; 'link' (the Parts panel's Link a presentation in) keeps
     each where it is, linked; 'relink:<name>' finds a linked file that
     went missing. */
  function binderAddDialog(nm,how){
    var rows=binderCandidates(nm);
    if(!rows.length&&how!=='open'){
      toast('Every file you have is in the project “'+nm
        +'” already',6000);
      return;
    }
    binderPickClose();
    bpState={nm:nm,picked:{},how:how||''};
    /* a dialog in the middle of the window, the page dimmed round it */
    var ov=document.createElement('div');
    ov.className='deck-overview bnd-pick';ov.id='bnd-pick';
    ov.addEventListener('mousedown',function(e){
      if(e.target===ov) binderPickClose();});
    var dlg=document.createElement('div');
    dlg.className='bp-dlg'+(rows.length?'':' bp-bare');
    dlg.setAttribute('role','dialog');dlg.setAttribute('aria-modal','true');
    dlg.setAttribute('aria-label','Add to “'+nm+'”');
    ov.appendChild(dlg);
    var head=document.createElement('div');head.className='ovw-head';
    var t=document.createElement('span');t.className='ovw-t';
    var relink=(typeof how==='string'&&how.indexOf('relink:')===0)
      ?how.slice(7):'';
    var linking=how==='link'||!!relink;
    t.textContent=relink?'Find “'+relink+'” among your files'
      :(how==='open'?'Open in “':'Add to “')+nm+'”';
    head.appendChild(t);
    dlg.appendChild(head);
    var body=document.createElement('div');body.className='bp-body';
    var col=document.createElement('div');col.className='bp-col';
    var find=document.createElement('input');
    find.type='search';find.className='bp-find';find.id='bp-find';
    find.placeholder='Find a file';
    find.setAttribute('aria-label','Find a file');
    col.appendChild(find);
    var list=document.createElement('div');list.className='bp-list';
    list.id='bp-list';list.setAttribute('role','listbox');
    list.setAttribute('aria-multiselectable','true');
    list.setAttribute('aria-label','Your presentations');
    col.appendChild(list);
    var none=document.createElement('p');none.className='bp-none';
    none.textContent=rows.length?'No file matches'
      :'There are no other files in this browser';
    none.hidden=!!rows.length;find.hidden=!rows.length;
    col.insertBefore(none,list);
    body.appendChild(col);
    var pv=document.createElement('div');pv.className='bp-pv';pv.id='bp-pv';
    var hint=document.createElement('div');hint.className='pv-note';
    hint.textContent=rows.length?'Point at a file to see what is in it.':'';
    pv.appendChild(hint);
    body.appendChild(pv);
    dlg.appendChild(body);
    var foot=document.createElement('div');foot.className='bp-foot';
    /* Open: a file from this computer too, at the foot's start */
    if(how==='open'&&typeof folderOpenFromComputer==='function'){
      var pc=partBtn('upload','From this computer','Copy a file from this computer into “'+nm+'”',
        function(){binderPickClose();folderOpenFromComputer(nm,false);});
      pc.id='bp-computer';foot.appendChild(pc);
    }
    var cnt=document.createElement('span');cnt.className='bp-count';
    cnt.id='bp-count';foot.appendChild(cnt);
    var sp2=document.createElement('span');sp2.className='deck-spring';
    foot.appendChild(sp2);
    foot.appendChild(partBtn('exit','Cancel','Cancel (Esc)',
      binderPickClose));
    /* Two ways in, said plainly: a copy (the original is left as it is)
       or the file itself, moved */
    var mv=partBtn('folder','Move into project','Keep the files only in “'+nm+'”',
      function(){binderPickAdd('move');});
    mv.id='bp-move';mv.hidden=linking||!rows.length;foot.appendChild(mv);
    var cp=partBtn('copy','Copy into project','Leave the originals as they are (Enter)',
      function(){binderPickAdd(true);},'primary');
    cp.id='bp-copy';cp.hidden=linking||!rows.length;foot.appendChild(cp);
    /* Link: each stays where it is and the project shows it; finding a
       missing linked file puts the ticked one in its place */
    var ln=partBtn('link',relink?'Use in place of “'+relink+'”':'Link',
      relink?'Use the ticked file instead (Enter)'
        :'Leave the files where they are and show them here (Enter)',
      function(){binderPickAdd(false);},'primary');
    ln.id='bp-link';ln.hidden=!linking;foot.appendChild(ln);
    dlg.appendChild(foot);
    binderPickRows(list,rows);
    /* the keys stop here: the editor's own (Delete took the slide on
       screen) never hear a key meant for this */
    ov.addEventListener('keydown',function(e){
      binderPickKey(e);e.stopPropagation();});
    find.addEventListener('input',binderPickFilter);
    list.addEventListener('click',function(e){
      var r=e.target.closest&&e.target.closest('.bp-row');
      if(!r) return;
      binderPickFocus(r);binderPickToggle(r);
    });
    list.addEventListener('mouseover',function(e){
      var r=e.target.closest&&e.target.closest('.bp-row');
      if(r) binderPickShow(r.dataset.name);
    });
    document.body.appendChild(ov);
    document.addEventListener('keydown',binderPickDocKey,true);
    binderPickSync();
    if(!rows.length) cnt.textContent='';
    try{(rows.length?find:dlg.querySelector('button')).focus();}catch(err){}
  }
  /* while it is open it is the page's: a key from outside it (the focus
     left on the page by a click on its margin) closes it on Escape and
     otherwise goes back into it, never to the editor underneath */
  function binderPickDocKey(e){
    var ov=$('#bnd-pick');
    if(!ov){document.removeEventListener('keydown',binderPickDocKey,true);return;}
    if(ov.contains(e.target)) return;
    var ask=$('#ask-dlg');
    if(ask&&!ask.hidden) return;
    e.stopPropagation();
    if(e.key==='Escape'){e.preventDefault();binderPickClose();return;}
    if(e.key!=='Tab') e.preventDefault();
    var f=$('#bp-find');
    if(f) try{f.focus();}catch(err){}
  }
  /* by folder, as the library has them: the loose ones, then each folder */
  function binderPickRows(list,rows){
    var groups={},order=[''];
    rows.forEach(function(r){
      var f=r.folder||'';
      if(!groups[f]){groups[f]=[];if(f) order.push(f);}
      groups[f].push(r);
    });
    order=[''].concat(order.slice(1).sort(nameCmp));
    order.forEach(function(f){
      if(!groups[f]) return;
      if(f){
        var h=document.createElement('div');h.className='bp-dir';
        h.setAttribute('role','presentation');h.dataset.folder=f;
        h.innerHTML=bic('open');
        h.appendChild(document.createTextNode(' '+f));
        list.appendChild(h);
      }
      groups[f].sort(function(a,b){return nameCmp(a.name,b.name);})
        .forEach(function(r){
          var b=document.createElement('div');
          b.className='bp-row';b.dataset.name=r.name;b.dataset.folder=f;
          b.setAttribute('role','option');b.setAttribute('aria-selected','false');
          b.tabIndex=-1;
          var box=document.createElement('span');box.className='bp-box';
          box.setAttribute('aria-hidden','true');b.appendChild(box);
          var ic=document.createElement('span');ic.className='bp-ic';
          ic.innerHTML=presentationIcon(r);b.appendChild(ic);
          var tx=document.createElement('span');tx.className='bp-tx';
          var nm2=document.createElement('span');nm2.className='bp-nm';
          nm2.textContent=nm2.title=r.name;tx.appendChild(nm2);
          var sub=document.createElement('span');sub.className='bp-sub';
          sub.textContent=deckRowWords(r);tx.appendChild(sub);
          b.appendChild(tx);
          list.appendChild(b);
        });
    });
    var first=list.querySelector('.bp-row');
    if(first) first.tabIndex=0;
  }
  function binderPickVisible(){
    return $$('#bp-list .bp-row').filter(function(r){return !r.hidden;});
  }
  function binderPickFocus(r){
    $$('#bp-list .bp-row').forEach(function(x){x.tabIndex=(x===r)?0:-1;});
    try{r.focus({preventScroll:true});}catch(err){r.focus();}
    try{r.scrollIntoView({block:'nearest'});}catch(err){}
    binderPickShow(r.dataset.name);
  }
  function binderPickToggle(r){
    if(!bpState) return;
    var nm=r.dataset.name,on=!bpState.picked[nm];
    if(on) bpState.picked[nm]=1; else delete bpState.picked[nm];
    r.setAttribute('aria-selected',String(on));
    binderPickSync();
  }
  function binderPickSync(){
    if(!bpState) return;
    var n=Object.keys(bpState.picked).length;
    var c=$('#bp-count');
    if(c) c.textContent=n?n+' ticked':'Tick the files to add';
    var ln=$('#bp-link'),cp=$('#bp-copy'),mv=$('#bp-move');
    /* Each button says what it will do and to how many; Find a linked
       file's "Use in place of" keeps its words. */
    var how=bpState.how||'',num=n>1?' '+n:'';
    if(ln){
      ln.disabled=!n;
      if(how.indexOf('relink:')!==0) ln.lastChild.textContent='Link'+num;
    }
    if(cp){cp.disabled=!n;cp.lastChild.textContent='Copy'+num+' into project';}
    if(mv){mv.disabled=!n;mv.lastChild.textContent='Move'+num+' into project';}
  }
  var bpPvT=null,bpPvFor='';
  function binderPickShow(name){
    if(!name||name===bpPvFor) return;
    clearTimeout(bpPvT);
    bpPvT=setTimeout(function(){
      var pv=$('#bp-pv');
      if(!pv||!bpState) return;
      bpPvFor=name;
      try{renderDeckPreview(pv,name,{w:210});}catch(err){}
    },90);
  }
  function binderPickFilter(){
    var q=(($('#bp-find')||{}).value||'').trim().toLowerCase();
    var seen={};
    $$('#bp-list .bp-row').forEach(function(r){
      var hit=!q||r.dataset.name.toLowerCase().indexOf(q)>=0;
      r.hidden=!hit;
      if(hit) seen[r.dataset.folder]=1;
    });
    $$('#bp-list .bp-dir').forEach(function(h){h.hidden=!seen[h.dataset.folder];});
    var none=$('#bnd-pick .bp-none');
    if(none) none.hidden=!!binderPickVisible().length;
    var vis=binderPickVisible();
    $$('#bp-list .bp-row').forEach(function(x){x.tabIndex=-1;});
    if(vis.length) vis[0].tabIndex=0;
  }
  function binderPickKey(e){
    var k=e.key,inFind=e.target&&e.target.id==='bp-find';
    if(k==='Escape'){e.preventDefault();binderPickClose();return;}
    var vis=binderPickVisible();
    var r=e.target.closest&&e.target.closest('.bp-row');
    if(k==='Enter'&&(r||inFind)){
      e.preventDefault();
      /* nothing ticked: the one you are on */
      if(!Object.keys(bpState.picked).length&&(r||vis.length===1))
        binderPickToggle(r||vis[0]);
      /* Enter is the foot's main button: Copy into project, or Link
         where the picker links */
      var how=bpState.how||'';
      if(Object.keys(bpState.picked).length)
        binderPickAdd(!(how==='link'||how.indexOf('relink:')===0));
      return;
    }
    if(inFind){
      if(k==='ArrowDown'&&vis.length){e.preventDefault();binderPickFocus(vis[0]);}
      return;
    }
    if(!r) return;
    var i=vis.indexOf(r),to=null;
    if(k==='ArrowDown') to=vis[Math.min(vis.length-1,i+1)];
    else if(k==='ArrowUp'){
      if(i<=0){e.preventDefault();var f=$('#bp-find');if(f) f.focus();return;}
      to=vis[i-1];
    }
    else if(k==='Home') to=vis[0];
    else if(k==='End') to=vis[vis.length-1];
    else if(k===' '){e.preventDefault();binderPickToggle(r);return;}
    if(to){e.preventDefault();binderPickFocus(to);}
  }
  function binderPickClose(){
    var ov=$('#bnd-pick');
    if(ov) ov.remove();
    document.removeEventListener('keydown',binderPickDocKey,true);
    clearTimeout(bpPvT);bpPvFor='';
    bpState=null;
  }
  /* copy: as copies kept in the binder; 'move': moved in; else linked,
     as they are */
  function binderPickAdd(copy){
    if(!bpState) return;
    var ro=false,move=false;
    if(copy===null) copy=true;
    if(copy==='move'){copy=true;move=true;}
    /* into the project's folder the list had selected */
    var loc=(typeof projAddDir==='string')?projAddDir:'';
    if(typeof projAddDir==='string') projAddDir='';
    /* the folder they go into is opened, so they are seen arriving */
    if(loc&&typeof pjtShutSet==='function') pjtShutSet(bpState.nm,loc,false);
    var nm=bpState.nm,picked=Object.keys(bpState.picked),added=[];
    var opening=bpState.how==='open';
    if(!picked.length) return;
    /* Find a linked file: the first ticked takes its place */
    var rl=(bpState.how||'').indexOf('relink:')===0?bpState.how.slice(7):'';
    if(rl&&typeof folderRelink==='function'){
      binderPickClose();folderRelink(nm,rl,picked[0]);return;}
    /* in the list's order, as they were shown */
    var order=$$('#bp-list .bp-row').map(function(r){return r.dataset.name;});
    picked.sort(function(a,b){return order.indexOf(a)-order.indexOf(b);});
    var step=move?projMoveAll(nm,picked,loc):null;
    if(!move) picked.forEach(function(src){
      if(!copy){added.push(loc?{deck:src,loc:loc}:{deck:src});return;}
      var c=binderCopyOf(nm,src);
      if(!c) return;
      /* src is what the copy was copied from, used by Linked */
      var mo={deck:c,own:1,src:src};
      if(ro) mo.ro=1;
      if(loc) mo.loc=loc;
      added.push(mo);
    });
    else if(step) added=step.names.slice(1).map(function(n){
      return {deck:n};});
    binderPickClose();
    if(!added.length){
      toast('Not '+(move?'moved':'copied')+': this browser is full',8000);
      return;
    }
    if(step) folderUndoKeep(step);
    else {
      binderEdit(nm,function(b){b.members=b.members.concat(added);});
      projMadeDecks(nm,added);
    }
    toast(added.length+' file'+(added.length===1?'':'s')
      +(move?' moved into “':copy?' copied into “':' linked into “')+nm+'”'
      +(ro?', read only':''),5000);
    if(!binderOn()) binderOpen(nm,added[0].deck);
    /* Open shows what it opened, as a tab of the project */
    else if(opening&&typeof projTabShow==='function')
      projTabShow(nm,'d:'+added[0].deck);
    else if(opening) binderShow(added[0].deck,0);
    /* an empty project's first files: the first is loaded under File
       control, as when it is made there (projNewMake) */
    else if(!binderOwnOn(nm)){
      binderOpen(nm,added[0].deck);
      if(typeof projEmptyOpen==='function') projEmptyOpen(nm);
    }
    else {renderPresTabs();if(!deckEl.hidden) renderFilm();}
  }
  /* A new, blank presentation for project `nm`: in the project's brand
     kit where it has one, else in the look of the file on screen. Never
     in a poster's page: a presentation made beside a poster is a
     presentation. */
  function binderNewDeck(nm,name){
    var d={name:name,slides:[emptySlide()]};
    /* (with File control up and no file open, nothing is on screen) */
    var on=!!pres&&!isBinderPres(pres)&&!(typeof projPageKey!=='undefined'
      &&projPageKey==='empty');
    var pg=on&&pres.page&&!pageById(pres.page).poster?pres.page:'';
    if(pg&&kitOfProject(nm)) d.page=pg;
    if(!kitStart(d,nm)&&on){
      ['tokens','styles','types','masters','pageBg']
        .forEach(function(k){if(pres[k]!=null) d[k]=deep(pres[k]);});
      if(pg) d.page=pg;
    }
    return d;
  }
  /* a linked member becomes a copy kept in the binder */
  /* the custom shows of `b` play `neu` where they played `old` */
  function binderRunsTo(b,old,neu){
    (b.shows||[]).forEach(function(s){s.runs.forEach(function(r){
      if(r.deck===old) r.deck=neu;});});
  }
  function binderOwnIt(nm,deck){
    var c=binderCopyOf(nm,deck);
    if(!c) return;
    binderEdit(nm,function(b){
      /* src records what the copy was copied from, so Linked takes the
         folder back to the original */
      b.members=b.members.map(function(m){
        return m.deck===deck?Object.assign({},m,{deck:c,own:1,src:deck}):m;});
      if(b.at===deck) b.at=c;
      binderRunsTo(b,deck,c);
    });
    if(binderAt(nm)===deck) binderAtSet(nm,c);
    if(pres&&pres.name===deck) binderShow(c,cur);
    toast('“'+deck+'” is in the project now. The original is unchanged',6000);
  }
  /* "deep copies and save them all together" */
  function binderOwnAll(nm){
    var b=binderRec(nm);
    if(!b) return;
    var linked=b.members.filter(function(m){return !m.own;});
    if(!linked.length){toast('Every presentation in it is its own copy '
      +'already',5000);return;}
    linked.forEach(function(m){binderOwnIt(nm,m.deck);});
  }
  /* a binder's tab moved to before member `to` (the number of members
     means the end), dragged along the bar or a step left or right */
  function binderMoveTo(nm,deck,to){
    var hit=binderEdit(nm,function(b){
      var i=-1;
      b.members.forEach(function(m,k){if(m.deck===deck) i=k;});
      if(i<0||to===i||to===i+1) return false;
      var t=b.members.splice(i,1)[0];
      b.members.splice(to>i?to-1:to,0,t);
    });
    if(!hit) return false;
    renderPresTabs();
    if(!deckEl.hidden) renderFilm();
    return true;
  }
  function binderRemove(nm,deck,quiet){
    var b=binderRec(nm);
    /* a group's own document is the group; it does not leave it */
    if(b&&b.group&&deck===nm) return;
    var m=b&&b.members.filter(function(x){return x.deck===deck;})[0];
    if(!m) return;
    function out(){
      /* the ones that can be shown: a linked file may be gone */
      var next=b.members.filter(function(x){
        return x.deck!==deck&&binderMemberHere(x.deck);});
      binderEdit(nm,function(r){
        r.members=r.members.filter(function(x){return x.deck!==deck;});
        if(r.at===deck) r.at=(next[0]&&next[0].deck)||'';
      });
      if(pres&&pres.name===deck){
        /* (from Home the editor stays away) */
        if(next.length&&!deckEl.hidden) binderShow(next[0].deck);
        else binderCtx=null;
      }
      renderPresTabs();
      if(!deckEl.hidden) renderFilm();
    }
    if(!m.own||quiet){out();return;}
    /* a copy kept in the binder is nowhere else: asked */
    askYes({title:'Take “'+binderShort(nm,m)+'” out of the project?',
      what:'The file stays in your presentations as “'+deck+'”.',
      ok:'Take out of project',cancel:'Keep in project'},function(y){if(y===true) out();});
  }
  /* A project's preview, for Home's card, the library's and the look over
     its tab: its files as File control lists them, in their folders, each
     with its kind's icon, its name and what it holds. */
  var BINDER_PV_MAX=150;
  function binderPreviewInto(host,rec){
    var b=binderNorm(rec),rows=projTreeModel(b,{here:binderMemberHere,
      kindOf:function(d){var f=presFacts(d);return f?presKind(f):'';}});
    if(!rows.length){
      host.appendChild(fdpEl('div','pv-note','No files in this project yet'));
      return 0;
    }
    var list=fdpEl('div','pv-files');
    list.setAttribute('role','list');
    rows.slice(0,BINDER_PV_MAX).forEach(function(it){
      var r=fdpEl('div','pv-file'+(it.missing?' missing':''));
      r.setAttribute('role','listitem');
      r.dataset.kind=pjtKind(it);
      r.style.paddingLeft=(6+it.depth*18)+'px';
      var ic=fdpEl('span','rp-ic');ic.innerHTML=pjtIcon(it);
      r.appendChild(ic);
      r.appendChild(fdpEl('span','pv-file-n',it.name));
      r.appendChild(fdpEl('span','pv-file-c',binderPvSays(it)));
      list.appendChild(r);
    });
    host.appendChild(list);
    if(rows.length>BINDER_PV_MAX) host.appendChild(fdpEl('div','pv-note',
      '…and '+(rows.length-BINDER_PV_MAX)+' more'));
    return rows.length;
  }
  /* what a row of it holds: a folder's files, a presentation's slides, a
     notes page's notes, an album's pictures, or the kind of file it is */
  function binderPvSays(it){
    if(it.k==='dir') return it.n?it.n+' file'+(it.n===1?'':'s'):'';
    if(it.k==='album') return it.n+' picture'+(it.n===1?'':'s');
    if(it.k==='file') return it.kind==='image'?'Image'
      :it.kind==='bib'?'References':kitIsFile(it)?'Brand kit'
      :tplIsFile(it)?'Template':fdpFileKind(it.name);
    if(it.missing) return 'not in this browser';
    if(folderIsOne(it.deck)) return 'Project';
    if(it.kind==='starboard') return 'Starboard';
    var f=presFacts(it.deck)||{},n=it.kind==='notes'?f.notes:f.slides;
    return (n||0)+' '+fdpUnit(it.kind,n||0);
  }
  /* what tells one project from another of the same name: the files it
     holds and where they are, its folders, its pictures and references,
     what is written about a picture, its photo albums, its custom shows,
     and how it is shown to people.
     Not what a copy of it changes (which file was open last, whether a file
     is its own, the ids of its pictures). */
  function binderSig(p){
    var b=binderNorm(p),path={},notes=b.pnotes||{};
    (b.files||[]).forEach(function(f){path[f.id]=f.path;});
    return JSON.stringify([b.members.map(function(m){
      return m.deck+'\n'+(m.loc||'');}).sort(),(b.dirs||[]).slice().sort(),
      (b.files||[]).map(function(f){
        return [f.path,f.size||0,f.text||''].join('\n');}).sort(),
      b.shows||[],
      Object.keys(notes).map(function(k){
        /* (a note opened and left empty is no note) */
        var said=notes[k].filter(function(t){return t.text;}).map(
          function(t){return [t.name,t.text];});
        return said.length?JSON.stringify([
          k.indexOf('f:')===0&&path[k.slice(2)]||k,said]):'';
      }).filter(Boolean).sort(),
      (b.albums||[]).map(function(a){
        return [a.name,a.loc||'',a.pics.map(function(id){return path[id];})];
      }),b.look||'',b.about||'']);
  }
  /* ---- one file with all of it --------------------------------------- */
  function binderDownload(nm){
    var b=binderRec(nm);
    if(!b) return;
    /* a group's file holds every member: none may be a live presentation
       with copies off (66-live.js liveNoCopy) */
    if(typeof liveNoCopy==='function'&&b.members.some(function(m){
      return liveNoCopy(m.deck);})) return;
    var fname=spSafe(b.name)+'.junoview.html';
    binderFileText(nm).then(function(txt){
      var a=document.createElement('a');
      a.href=URL.createObjectURL(new Blob([txt],{type:'text/html'}));
      a.download=fname;
      a.click();
      setTimeout(function(){URL.revokeObjectURL(a.href);},2000);
    });
    toast('Downloaded '+fname,5000);
  }
  /* What the one file of project `nm` holds, as a list: its presentations,
     and the project's own record last ([], there is no such project) */
  function binderFileList(nm){
    var b=binderRec(nm);
    if(!b) return Promise.resolve([]);
    var decks=[];
    b.members.forEach(function(m){
      var d=(pres&&pres.name===m.deck)?pres
        :(loadDraft(m.deck)||savedByName(m.deck));
      if(d) decks.push(d);
    });
    /* in the file every member is the file's own: it opens as a binder
       of the copies the file carries */
    var locOf={},roOf={},hideOf={};
    b.members.forEach(function(m){
      if(m.loc) locOf[m.deck]=m.loc;
      if(m.own&&m.ro) roOf[m.deck]=1;
      if(m.hide) hideOf[m.deck]=1;
    });
    var rec={name:b.name,kind:'binder',slides:[],at:b.at,
      one:b.one?1:undefined,
      members:decks.map(function(d){
        var o={deck:d.name,own:1};
        if(locOf[d.name]) o.loc=locOf[d.name];
        if(roOf[d.name]) o.ro=1;   /* Read only comes back ticked */
        if(hideOf[d.name]) o.hide=1;
        return o;})};
    if(b.shows&&b.shows.length) rec.shows=deep(b.shows);
    if(b.kit) rec.kit=b.kit;   /* what its new files start with */
    if(b.look) rec.look=b.look;   /* how it is shown to people */
    if(b.about) rec.about=b.about;
    /* the project's folders, and its files with their bytes, so the one
       file opens as the whole project */
    if(b.dirs&&b.dirs.length) rec.dirs=b.dirs.slice();
    if(b.pnotes) rec.pnotes=deep(b.pnotes);
    if(b.albums&&b.albums.length) rec.albums=deep(b.albums);
    var carry=(typeof projFilesCarry==='function')
      ?projFilesCarry(b):Promise.resolve(null);
    return carry.then(function(fs){
      if(fs&&fs.length) rec.files=fs;
      return decks.concat([rec]);
    });
  }
  /* resolves to that file's text; '' when there is no such project */
  function binderFileText(nm){
    return binderFileList(nm).then(function(list){
      if(!list.length) return '';
      /* each member's versions ride along, loaded first with the
         presentation the versions' pictures are judged against */
      return Promise.all(list.slice(0,-1).map(function(d){
        return hfLoad(d.name,d);})).catch(function(){})
        .then(function(){return junoviewFileHtml(list);});
    });
  }
  /* ---- A project's file, opened ----
     The file holds the project's presentations and, last, its record. When
     the project here is no different, the file is that project. When they
     differ the person says which (60 importDeckTextAsk, 60f evrOpen): the
     file's takes the place of the one here, or opens beside it. */
  /* The project in what a file holds, `list`, or null: {rec, nm: its name,
     here: the project here so called, or null, differ: what of that one
     the file has otherwise (its presentations, and itself), fresh:
     something in the file is not here at all} */
  function binderInFile(list){
    var bs=list.filter(function(p){
      return isBinderPres(p)&&Array.isArray(p.slides);}),rec=bs.pop();
    if(!rec) return null;
    var r=binderNorm(rec),nm=r.name,here=folderIsOne(nm)?binderRec(nm):null;
    function has(b,n){return b.members.some(function(m){return m.deck===n;});}
    /* (several projects in one file: it is not one of them) */
    if(bs.some(function(b){return !has(r,binderNorm(b).name);})) return null;
    var pj={rec:rec,nm:nm,here:here,differ:[],fresh:!here};
    if(here) list.forEach(function(p){
      if(!p||!Array.isArray(p.slides)) return;
      var np=normPres(p),h=evrHere(np.name);
      if(!h) pj.fresh=true;
      else if((p===rec||has(here,np.name))&&!sameDeck(h,np))
        pj.differ.push(np.name);
    });
    if(pj.differ.length&&pj.differ.indexOf(nm)<0) pj.differ.push(nm);
    return pj;
  }
  /* What the file holds made ready to come in, `swap`: in the place of the
     project here. Returns {name in the file: name here}.
     In its place, what only the record here says stays: which files are
     linked, what each copy was made from, where the project is on Home. A
     picture that is not the one here gets a new id, so the old one is still
     there for Undo. Beside it, every file gets a free name and every
     picture a new id: a file or a picture two projects had for their own
     would go from both when one was deleted.
     A file here that is not the project's is never replaced. When it is the
     same and no project has it for its own, it is that file; else the one
     in the file gets a free name. */
  function binderFileAs(pj,list,swap){
    var was=pj.here,rec=pj.rec,same=!!was&&!pj.differ.length,
      beside=!!was&&!same&&!swap,to=pj.nm,ids={},by={},moved=false,
      listed={};   /* the files of the project here, unless it stays too */
    if(was&&!beside) was.members.forEach(function(m){listed[m.deck]=m;});
    if(!same){
      var more={};
      if(was&&swap){
        (rec.members||[]).forEach(function(m){
          var w=m&&listed[m.deck];
          if(w&&!w.own) delete m.own;
          if(w&&w.src) m.src=w.src;});
        if(was.folder) rec.folder=was.folder;
        if(was.gone) rec.gone=was.gone;
        (rec.files||[]).forEach(function(f){
          if(f&&f.data&&(was.files||[]).some(function(w){
            return w.id===f.id&&!(f.size&&['size','w','h'].every(
              function(k){return f[k]===w[k];}));})) more[f.id]=1;});
      } else to=binderFreeName(to);
      ids=folderIdClash(to,rec.files,more);
      moved=Object.keys(ids).length>0;
      folderRecIds(rec,ids);
      if(was&&swap) projDirtyBy(to,was,rec);
    }
    list.forEach(function(p){
      if(!p||p===rec||!Array.isArray(p.slides)) return;
      if(moved) projEachImage(p,function(a){
        if(ids[a.pf]) a.pf=ids[a.pf];});
      var np=normPres(p);
      by[np.name]=np;
    });
    var names=folderNamesAs(pj.nm,to,Object.keys(by),function(n){
      var h=beside?null:evrHere(n);
      return !!h&&(!!listed[n]||(!binderOwnOf(n)&&sameDeck(h,by[n])));});
    names[pj.nm]=to;
    return names;
  }
  /* an imported file's binder names its decks as the file did; the ones
     the import had to rename are followed (importDeckText) */
  function binderImported(name,renamed){
    binderEdit(name,function(b){
      var hit=false;
      b.members=b.members.map(function(m){
        var to=renamed[m.deck];
        if(to&&to!==m.deck){hit=true;var o=Object.assign({},m);o.deck=to;return o;}
        return m;
      });
      if(renamed[b.at]){b.at=renamed[b.at];hit=true;}
      (b.shows||[]).forEach(function(s){s.runs.forEach(function(r){
        if(renamed[r.deck]&&renamed[r.deck]!==r.deck){
          r.deck=renamed[r.deck];hit=true;}});});
      return hit;
    });
  }
  /* a presentation renamed: every binder holding it follows */
  function binderRenamed(old,nm){
    /* the other windows' tabs and file on screen follow the name */
    if(typeof winPost==='function') winPost({t:'renamed',old:old,nm:nm});
    allSaved().map(function(p){return p.name;}).concat(draftNames())
      .forEach(function(bn){
        var f=presFacts(bn);
        if(!f||f.kind!=='binder') return;
        binderEdit(bn,function(b){
          var hit=false;
          b.members=b.members.map(function(m){
            if(m.deck!==old) return m;
            hit=true;var o=Object.assign({},m);o.deck=nm;return o;   /* ro is kept */
          });
          if(b.at===old){b.at=nm;hit=true;}
          /* a custom show's runs name the file too */
          (b.shows||[]).forEach(function(s){s.runs.forEach(function(r){
            if(r.deck===old){r.deck=nm;hit=true;}});});
          return hit;
        });
      });
    if(binderCtx&&binderCtx.name===old)
      binderCtx={name:nm,under:binderCtx.under};
    if(typeof folderRenamed==='function') folderRenamed(old,nm);
    /* what this browser showed last, by binder and by member */
    var at=binderAtAll(),moved=false;
    if(at[old]!=null){at[nm]=at[old];delete at[old];moved=true;}
    Object.keys(at).forEach(function(k){if(at[k]===old){at[k]=nm;moved=true;}});
    if(moved) lsSet(BINDER_AT_KEY,JSON.stringify(at),true);
    /* a project's open tabs and folded folders follow the name */
    if(typeof projRenamed==='function') projRenamed(old,nm);
    if(typeof cbRenamed==='function') cbRenamed(old,nm);
    /* a binder renamed renames the copies kept in it, which are named for
       it ("Term 1 - Week 3") */
    var b=binderRec(nm),pre=old+' - ';
    if(!b) return;
    b.members.forEach(function(m){
      if(!m.own||m.deck.indexOf(pre)!==0) return;
      var to=nm+' - '+m.deck.slice(pre.length);
      if(!savedByName(to)&&!draftGet(to)) renamePresByName(m.deck,to);
    });
  }
  /* ---- Renaming names the tab ----
     The controls that rename the file on screen (double-click on the tab,
     the title bar, File > Rename) rename what the tab names: in a binder,
     the binder, not its member. A talk showing live copies is the group
     and is renamed itself; its own slides keep the name they had
     (partOwnKeep, in renamePresentation). */
  /* a project's file open by itself is named, and renamed, as the project
     names it */
  function nameOnScreen(){
    var nm=(pres&&pres.name)||'',
      al=(typeof projAlone==='function')?projAlone():'';
    return binderOn()||(al?binderShort(al,{deck:nm}):nm);
  }
  function renameOnScreen(v){
    v=String(v||'').trim();
    var bn=binderOn();
    if(bn) return renamePresByName(bn,v);
    var al=(typeof projAlone==='function')?projAlone():'';
    if(al&&v) v=binderFreeName(al+' - '+v);
    return renamePresentation(v);
  }
  /* deleting a binder takes the copies kept in it, or leaves them as
     presentations of their own, as the user chooses; presentations it
     only links to are never touched */
  function binderAskDelete(nm,own,go){
    var n=own.length,pre=nm+' - ',files=n===1?'file':n+' files';
    /* its files by the names the project shows them by */
    var shown=own.map(function(d){
      return d.indexOf(pre)===0&&d.length>pre.length?d.slice(pre.length):d;});
    var disk=typeof folderDiskName==='function'?folderDiskName(nm):'';
    /* its pictures, references and other added files are in no other
       place */
    var add=((binderRec(nm)||{}).files||[]).map(function(f){
      return '“'+f.path.split('/').pop()+'”';}),na=add.length;
    askYes({title:'Delete the project “'+nm+'”?',
      what:(n?'Its '+files+': '
        +shown.slice(0,4).map(function(d){return '“'+d+'”';}).join(', ')
        +(n>4?' and '+(n-4)+' more':'')+'. ':'')
        +(na?add.slice(0,3).join(', ')+(na>3?' and '+(na-3)+' more':'')
          +(na===1?' is':' are')+' deleted '+(n?'either way':'too')+'. ':'')
        +(((binderRec(nm)||{}).members||[]).length>n
          ?'Files it only links to are not touched. ':'')
        +(disk?'Its folder '+disk+' on your computer is not touched. ':'')
        +DEL_UNDO_SAY,
      ok:n?'Delete with its '+files:'Delete project',
      alt:n?'Delete only the project':null,cancel:'Keep project',danger:true},
      function(y){
        if(y!==true&&y!=='alt') return;
        var back=deckHold(y===true?[nm].concat(own):[nm],
          ((binderRec(nm)||{}).files||[]).map(function(f){return f.id;}),
          y==='alt');
        go();
        if(binderCtx&&binderCtx.name===nm) binderCtx=null;
        if(y===true) own.forEach(function(d){
          if(presFacts(d)) deletePresByName(d);});
        /* kept: yours now, by the names they had in it, and on Home */
        else own.slice().reverse().forEach(function(d){
          if(presFacts(d)) fdpFreed(nm,d);});
        binderAtSet(nm,'');
        renderPresTabs();
        if(!deckEl.hidden) renderFilm();
        toast(!n?'Deleted the project “'+nm+'”'
          :y===true?('Deleted “'+nm+'” and its '+files)
          :('Deleted the project “'+nm+'”. Its '+files
            +(n===1?' is':' are')+' on Home'),7000);
        toastAdd('Undo',back,15000);
        if(APP.homeLists) APP.homeLists();
      });
  }
  /* ---- The strip in a binder ----
     The member on screen under its own heading, the others as headings
     above and below it. The fold rule opens and closes them as you move
     between members; an open one shows its slides as the library's
     pictures (renderDeckPreview), and a click on one shows that slide. */
  function binderFoldRule(nm,deck){
    var cfg=partFoldCfg(),b=binderRec(nm);
    if(!b) return;
    var o=binderOpenMem[nm]||(binderOpenMem[nm]={});
    b.members.forEach(function(m){
      if(m.deck===deck){o[m.deck]=true;return;}
      /* a file's own choice first, then the rule */
      var each=(typeof foldEachOf==='function')?foldEachOf('f:'+m.deck):'';
      if(each==='always'){o[m.deck]=false;return;}
      if(each==='never'){o[m.deck]=true;return;}
      if(cfg.rule==='never') return;
      if(cfg.rule==='always'){o[m.deck]=false;return;}
      var raw=draftGet(m.deck)||'',d=null;
      if(!raw){var s=savedByName(m.deck);if(s) raw=JSON.stringify(s);}
      try{d=JSON.parse(raw||'null');}catch(e){d=null;}
      var n=(d&&d.slides||[]).length;
      if(n>cfg.slides||raw.length>cfg.mb*1048576) o[m.deck]=false;
    });
  }
  function binderFilmKey(){
    var nm=binderOn();
    return nm?nm+'|'+JSON.stringify(binderOpenMem[nm]||{})+'|'
      +JSON.stringify(binderRec(nm)):'';
  }
  /* The strip shows only the file on screen and its own headings; the
     other files are tabs and File control. */
  function binderBoot(){}

