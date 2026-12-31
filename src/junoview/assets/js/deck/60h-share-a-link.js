/* 60h-share-a-link.js: a link that opens a file its owner has put online.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Share a link ----
     A person puts a copy of a file online wherever they keep such things
     (GitHub, their own website). The link is Junoview's address with the
     copy's address after it:

       https://junoview.com/#/open/https://example.org/talk.junoview.html

     Junoview stores nothing: the browser of whoever follows the link reads
     the copy from where it is, and what follows a # is not sent to a
     website. File > Share a link (wlShare) makes the link; applyHash in
     app.js hands a link that was followed to wlOpen. A project opens as a
     visit (57z3): to look at, with a button that copies it to the reader's
     own files. Any other file is copied to them as it opens, after a
     question.

     A web page may read a file of another site only where that site says
     so (the Access-Control-Allow-Origin header). GitHub does, many sites
     do not. So the address is read as soon as it is typed, and no link is
     copied for a file that cannot be read. A saved file on an ordinary
     website needs no link: its own page has Open in Junoview. */

  /* the file that stands for a project in its folder (57v) */
  var WL_GROUP='group.junoview.html';
  /* no sign-in and no page of anybody's goes with a request */
  var WL_HOW={cache:'no-store',credentials:'omit',
    referrerPolicy:'no-referrer'};
  /* the address in a link that was followed: what comes after #/open/, as
     it is or percent-encoded. '' when it is not one Junoview reads. */
  function wlAddr(rest){
    rest=String(rest||'');
    if(/^https?%3a/i.test(rest))
      try{rest=decodeURIComponent(rest);}catch(e){return '';}
    return /^https?:\/\//i.test(rest)?wlTyped(rest):'';
  }
  /* an address as somebody types or pastes one, made whole; '' for what is
     not one. https only, which is all a page on the web may read, or this
     computer. A link pasted back is the address in it. */
  function wlTyped(v){
    v=String(v||'').trim().replace(/^"(.*)"$/,'$1').trim();
    var inner=/#\/open\/(.+)$/.exec(v),u;
    if(inner) return wlAddr(inner[1]);
    if(!/^[a-z][a-z0-9+.-]*:\/\//i.test(v)) v='https://'+v;
    try{u=new URL(v);}catch(e){return '';}
    var here=/^(localhost|127\.0\.0\.1)$/.test(u.hostname);
    if(u.protocol!=='https:'&&!(here&&u.protocol==='http:')) return '';
    if(!here&&!/[^.]\.[^.]/.test(u.hostname)) return '';
    /* a name or a password in it: a sign-in, or an email address */
    if(u.username||u.password) return '';
    u.hash='';
    /* a repository on GitHub, or a folder in one: the project kept there */
    var gh=u.hostname==='github.com'
      &&/^\/([^\/]+\/[^\/]+)(?:\/tree\/(.+?))?\/?$/.exec(u.pathname);
    if(gh){u.search='';
      u.pathname='/'+gh[1].replace(/\.git$/,'')+'/blob/'+(gh[2]||'HEAD')
        +'/'+WL_GROUP;}
    return u.href;
  }
  function wlHost(addr){
    try{return new URL(addr).hostname.replace(/^www\./,'');}
    catch(e){return '';}
  }
  /* the name of the file at an address */
  function wlFile(addr){
    var s=new URL(addr).pathname.split('/').filter(Boolean).pop()||'';
    try{s=decodeURIComponent(s);}catch(e){}
    return s||wlHost(addr);
  }
  /* The link. The address stays readable in it, so whoever is sent the
     link sees where the file is; the brackets, quotes and stars that a
     message or a Markdown page ends an address at are encoded. */
  function wlLink(addr){
    var base=APP.mode==='web'&&location.protocol==='https:'
      ?location.origin+location.pathname:JV_WEB;
    return base+wlHash(addr);
  }
  function wlHash(addr){
    return '#/open/'+String(addr).replace(/[()'*!]/g,function(c){
      return '%'+c.charCodeAt(0).toString(16).toUpperCase();});
  }
  function wlCount(n,w){return n+' '+w+(n===1?'':'s');}
  /* What a file holds: its name, what it is and how long, and whether it
     can be presented. null when it holds nothing Junoview opens. A
     project's file is the project. */
  function wlFound(txt){
    var obj,list;
    try{obj=parseDeckText(txt);}catch(e){return null;}
    list=(obj&&Array.isArray(obj.presentations))?obj.presentations
      :Array.isArray(obj)?obj:(obj&&Array.isArray(obj.slides))?[obj]:[];
    list=list.filter(function(p){return p&&Array.isArray(p.slides);});
    if(!list.length) return null;
    var proj=list.filter(function(p){return p.kind==='binder';}).pop(),
      p=proj||list[0],k=presKind(p),n=p.slides.length,
      other=proj?'project':isColPres(p)?'collection'
        :isViewPres(p)?'custom view':'';
    return {txt:txt,deck:p,list:list,one:list.length===1,
      name:String(p.name||'presentation'),
      what:proj?'A project, '
          +wlCount(list.length-1+(proj.files||[]).length,'file')
        :other?'A '+other
        :k==='starboard'?'A starboard'
        :k==='notes'?'A notes page, '+wlCount((p.cards||[]).length,'note')
        :k?'A logbook, '+wlCount(n,'page')
        :wlCount(n,'slide'),
      show:!other&&(!k||k==='starboard')};
  }
  /* The file at an address, as wlFound has it; an Error says what is wrong
     in words a person can use. `shut` on one: the site is there and does
     not let other pages read the file; `none`: nothing is at the address. */
  function wlRead(addr){
    var host=wlHost(addr);
    return fetch(APP.rawUrl?APP.rawUrl(addr):addr,WL_HOW).then(function(r){
      if(r.ok) return r.text();
      var none=r.status===404||r.status===410,e=new Error(!none
        ?host+' answered with error '+r.status
        :wlFile(addr)===WL_GROUP
        ?'There is no public project folder at that address'
        :'There is no public file at that address');
      e.none=none;throw e;
    },function(){
      if(navigator.onLine===false)
        throw new Error('This computer is offline');
      /* Refused to this page, or no site there at all? The browser says
         the same for both. A request whose answer this page may not see
         tells them apart; what comes back is not waited for. */
      var stop=new AbortController();
      return fetch(addr,Object.assign({mode:'no-cors',signal:stop.signal},
        WL_HOW)).then(function(){
          stop.abort();
          var e=new Error(host+' does not let Junoview read the file');
          e.shut=true;throw e;
        },function(){throw new Error('No answer from '+host);});
    }).then(function(txt){
      var f=wlFound(txt);
      if(!f) throw new Error('There is no Junoview file at that address');
      return wlApart(f)?wlFolder(addr,f):f;
    });
  }
  /* is this a project's record alone, as its folder has it? What the
     project holds is then beside the file (57v folderGroupRec). */
  function wlApart(f){
    var b=f.deck;
    return f.one&&isBinderPres(b)&&((b.members||[]).some(function(m){
      return m&&(m.file||m.link||m.dir);})||(b.files||[]).some(function(x){
      return x&&!x.data&&x.text==null;}));
  }
  /* A project's folder put online as it is, in a public repository say:
     its record `f` is at `addr`, and each of its files is read from its
     path beside that. What comes back is as wlFound has it, of the one
     file that Download a copy would make. A file that is not there is left
     out, and `lost` counts them. */
  function wlFolder(addr,f){
    var rec=deep(f.deck),got={},decks=[],files=projFilesNorm(rec.files),
      owed=files.length;
    function beside(path,pic){
      if(!path||projPathNorm(path)!==path) return Promise.resolve(null);
      var u=new URL(path.split('/').map(encodeURIComponent).join('/'),
        addr).href;
      return fetch(APP.rawUrl?APP.rawUrl(u):u,WL_HOW).then(function(r){
        return !r.ok?null:pic?r.blob().then(function(b){
          return readAsDataURL(b.slice(0,b.size,pic));}):r.text();
      }).catch(function(){return null;});
    }
    return Promise.all(files.map(function(x,i){
      var pic=projKindOf(x)==='image'?x.type:'';
      if(x.data||x.text!=null){if(pic) got[x.id]=x.data;return;}
      return beside(x.path,pic).then(function(t){
        if(t==null) files[i]=null;
        else if(pic) x.data=got[x.id]=t;
        else{x.text=t;x.size=t.length;}});
    }).concat((rec.members||[]).map(function(m,i){
      if(!m||!m.own||!m.file) return;
      owed++;
      return beside(m.file,'').then(function(t){
        var d=null;
        try{d=t&&folderFirstDeck(t);}catch(e){}
        if(!d) return;
        d.name=m.deck;delete m.file;
        decks[i]=d;});
    }))).then(function(){
      decks=decks.filter(Boolean);
      rec.files=files.filter(Boolean);
      if(!decks.length&&!rec.files.length)
        throw new Error('None of that project\u2019s files could be read');
      /* a picture a slide has from the project is written there by name */
      decks.forEach(function(d){projRefsSwap(d,got);});
      rec.members=rec.members.filter(function(m){
        return m&&decks.some(function(d){return d.name===m.deck;});});
      return Object.assign(wlFound(JSON.stringify({junoview:1,
        presentations:decks.concat([rec])})),
        {lost:owed-decks.length-rec.files.length});
    });
  }
  /* what to do about an address somebody typed that cannot be read */
  function wlWhy(e,addr){
    /* (a page with a repository's files is read as a project's folder) */
    if(wlHost(addr)==='github.com'
       &&(e.shut||(e.none&&wlFile(addr)===WL_GROUP)))
      return 'That GitHub page is not a file. Open the file on GitHub, then '
        +'copy the address of that page';
    return e.message+(e.shut?'. If that address opens a page with an Open in '
      +'Junoview button, send people the address itself':'');
  }
  /* does a file online (`f`: wlFound) hold project `nm` as it is now? */
  function wlSameProject(nm,f){
    return binderFileList(nm).then(function(list){
      var rec=list.pop();
      return !!rec&&binderSig(rec)===binderSig(f.deck)
        &&list.length===f.list.length-1&&list.every(function(p){
          var q=f.list.filter(function(x){
            return x!==f.deck&&x.name===p.name;})[0];
          return !!q&&sameDeck(p,normPres(q));});
    });
  }
  /* ---- the link is made ----
     One question: where the copy is. The note under the field says what is
     there: this file as it is now, another state of it, another file, or
     why it cannot be read. The address is kept with the file, for the next
     time. With a project's own page up (File control) it is the project
     that is shared, as its one file; `proj` names it when the question is
     asked again. */
  function wlShare(typed,proj){
    var bn=proj||(projUp()?projOn():''),b=bn&&binderRec(bn);
    if(bn?!b||b.members.some(function(m){return liveNoCopy(m.deck);})
      :!pres||liveNoCopy()) return;
    var nm=bn||pres.name,
      w=bn?'project':kindWord(presKind(pres))||'presentation',
      inp=$('#ask-in'),note=$('#ask-note'),timer=0,turn=0,bad={};
    function say(t,err){
      note.textContent=t;note.classList.toggle('ask-row-bad',!!err);}
    function look(){
      var addr=wlTyped(inp.value),n=++turn;
      if(!addr){say('');return;}
      say('Reading the copy online');
      wlRead(addr).then(function(f){
        if(n!==turn) return;
        if(f.name!==nm||isBinderPres(f.deck)!==!!bn){
          say('That address has \u201c'+f.name+'\u201d, not this '+w);
          return;}
        return (bn?wlSameProject(bn,f)
          :Promise.resolve(sameDeck(pres,normPres(f.deck))))
          .then(function(same){
            if(n===turn) say(same?'The copy online is up to date'
              :f.lost?wlCount(f.lost,'file')+' of this project '
                +(f.lost===1?'is':'are')+' missing there'
              :'The copy online is not the same as this '+w);});
      }).catch(function(e){
        bad[addr]=wlWhy(e,addr);
        if(n===turn) say(bad[addr],true);
      });
    }
    function typing(){
      turn++;clearTimeout(timer);say('');
      timer=setTimeout(look,350);
    }
    askText({title:'Share a link',
      what:'First put a copy of this '+w+' online, on GitHub or your own '
        +'website. Then paste the address of the copy.'
        +(bn?' People see the project as you present it, and cannot change '
          +'it.':''),
      help:'On GitHub, open a public repository, choose Add file, then '
        +'Upload files, and drop the downloaded copy in. Open the file there '
        +'and copy the address from the browser\u2019s address bar.\n\n'
        +(bn?'If the project\u2019s folder is already in a public repository, '
          +'paste the address of that folder instead. The link then shows '
          +'what you push to it.\n\n'
          +'People who open the link can press Copy to my files to have '
          +'a project of their own to change. '
          :'Whoever opens the link gets a copy of their own, and the copy '
          +'online stays as it is. ')
        +'To change what the link opens, upload a new copy with the same '
        +'name.',
      label:'Address of the copy',ok:'Copy link',okIc:'link',
      alt:'Download a copy',altIc:'download',
      value:typeof typed==='string'?typed:deckMeta(nm).link||'',
      check:function(v){
        var addr=wlTyped(v);
        return !addr?'Paste an address that starts with https://'
          :bad[addr]||'';
      }},function(v,how){
      var was=inp.value;
      inp.removeEventListener('input',typing);
      clearTimeout(timer);turn++;
      if(how==='alt'){
        if(bn) binderDownload(bn); else $('#mi-dl').click();
        if(bn||(pres&&pres.name===nm)) wlShare(was,bn);   /* still asking */
        return;
      }
      if(v===null) return;
      var addr=wlTyped(v);
      deckMetaSet(nm,{link:addr});
      liveCopy(wlLink(addr));
    });
    inp.addEventListener('input',typing);
    if(inp.value) look();
  }
  /* ---- a link is followed ----
     The file is read first, so the question can say what it is; nothing is
     put among the reader's files without a yes, because any page can hold
     such a link. Then the file opens as every file does. The address was
     used up by applyHash: what is on screen goes back into the address bar.
     A project asks nothing, since none of it is kept: its address stays,
     and after a second # it says the file and the slide, as in
     #/open/https://example.org/climate.html#Methods/s3. */
  var wlTurn=0;
  function wlOpen(rest){
    var at=/^([^#]*)(?:#(.*?)(?:\/s(\d{1,4}))?)?$/.exec(String(rest||''))||[],
      addr=wlAddr(at[1]),part=at[2]||'',slide=at[3]?at[3]-1:null,n=++wlTurn;
    try{part=decodeURIComponent(part);}catch(e){}
    function done(){learnCover('');if(APP.updateHash) APP.updateHash();}
    function bad(e){
      if(n!==wlTurn) return;
      toastAway();done();
      var say={title:'That did not open',what:e.message};
      if(!e.shut){askTell(say);return;}
      /* its own page can still hand it over (saved-file.js) */
      askYes(Object.assign(say,{what:e.message+'. Its own page may have an '
        +'Open in Junoview button.',ok:'Open the page',cancel:'Close'}),
        function(y){if(y===true) window.open(addr,'_blank','noopener');});
    }
    if(!addr){
      bad(new Error('The link does not hold the address of a file'));return;}
    /* the project on screen already: only the place in it changes */
    if(visitAt({u:addr})){visitGo(part,slide);return;}
    toast('Reading a file from '+wlHost(addr),60000);
    wlRead(addr).then(function(f){
      if(n!==wlTurn) return;   /* another link was followed meanwhile */
      toastAway();
      if(isBinderPres(f.deck)){
        wlVisit(addr,f,part,slide).catch(function(e){
          bad(new Error(deckOpenFail('',e)));});
        return;
      }
      learnCover('');
      askYes({title:'Open \u201c'+f.name+'\u201d?',
        what:f.what+', from '+wlHost(addr),
        ok:f.show?'Present':'Open',okIc:f.show?'play':'',
        alt:f.show?'Open':'',cancel:'Cancel'},function(y){
        if(!y){done();return;}
        wlTake(addr,f).then(function(got){
          if(got&&y===true&&f.show) $('#dc-play').click();
          done();
        }).catch(function(e){bad(new Error(deckOpenFail('',e)));});
      });
    },bad);
  }
  /* a project at an address, looked at (57z3). `f`: as wlFound has it. */
  function wlVisit(addr,f,part,slide){
    var n=wlTurn;
    return filesReady().then(function(){
      if(n!==wlTurn) return;
      visitOpen({from:{u:addr},txt:f.txt},f.deck,f.list,part,slide);
      learnCover('');
      if(f.lost) toast(wlCount(f.lost,'file')
        +' of this project could not be read',8000);
    });
  }
  /* A project whose own page, on a website, has Open in Junoview: the page
     hands it over (60 handoffOpen), and it is looked at as by a link to
     that page. `from`: the origin the browser says the page has, so that
     nothing is shown as from a site it is not from. false: not one. */
  function wlHanded(path,from,f){
    var addr=wlTyped(path);
    if(!addr||new URL(addr).origin!==from||!isBinderPres(f.deck))
      return false;
    wlTurn++;
    return Promise.resolve(wlApart(f)?wlFolder(addr,f):f).then(function(x){
      return wlVisit(addr,x,'',null);});
  }
  /* The file of a link, opened. Somebody who follows a link again, and has
     not changed the copy it gave them, gets the file as it is now: there is
     nothing of theirs to ask about. A copy that has a file on the computer
     may have been changed there, so that one asks. */
  function wlTake(addr,f){
    return filesReady().then(function(){
      var m=deckMeta(f.name),c=m.came;
      if(f.one&&c&&c.u===addr&&!(m.edited>c.at)
         &&/^(browser|waiting)$/.test(deckWhere(f.name).kind))
        return importDeckText(f.txt,false,'replace');
      return importDeckTextAsk(f.txt,wlFile(addr));
    }).then(function(got){
      if(got&&f.one&&pres)
        deckMetaSet(pres.name,{came:{u:addr,at:Date.now()}});
      return got;
    });
  }
  function shareLinkBoot(){
    menuAction('#mi-weblink',function(){wlShare();});
    $('#pr-weblink').addEventListener('click',function(){wlShare();});
    APP.deckOpenLink=wlOpen;
  }
