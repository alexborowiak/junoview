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
     app.js hands a link that was followed to wlOpen.

     A web page may read a file of another site only where that site says
     so (the Access-Control-Allow-Origin header). GitHub does, many sites
     do not. So the address is read as soon as it is typed, and no link is
     copied for a file that cannot be read. A saved file on an ordinary
     website needs no link: its own page has Open in Junoview. */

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
    return base+'#/open/'+String(addr).replace(/[()'*!]/g,function(c){
      return '%'+c.charCodeAt(0).toString(16).toUpperCase();});
  }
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
    function count(n,w){return n+' '+w+(n===1?'':'s');}
    return {txt:txt,deck:p,one:list.length===1,
      name:String(p.name||'presentation'),
      what:proj?'A project, '+count(list.length-1,'file')
        :other?'A '+other
        :k==='starboard'?'A starboard'
        :k==='notes'?'A notes page, '+count((p.cards||[]).length,'note')
        :k?'A logbook, '+count(n,'page')
        :count(n,'slide'),
      show:!other&&(!k||k==='starboard')};
  }
  /* The file at an address, as wlFound has it; an Error says what is wrong
     in words a person can use. `shut` on one: the site is there and does
     not let other pages read the file. */
  function wlRead(addr){
    var how={cache:'no-store',credentials:'omit',
      referrerPolicy:'no-referrer'},host=wlHost(addr);
    return fetch(APP.rawUrl?APP.rawUrl(addr):addr,how).then(function(r){
      if(r.ok) return r.text();
      throw new Error(r.status===404||r.status===410
        ?'There is no public file at that address'
        :host+' answered with error '+r.status);
    },function(){
      if(navigator.onLine===false)
        throw new Error('This computer is offline');
      /* Refused to this page, or no site there at all? The browser says
         the same for both. A request whose answer this page may not see
         tells them apart; what comes back is not waited for. */
      var stop=new AbortController();
      return fetch(addr,Object.assign({mode:'no-cors',signal:stop.signal},
        how)).then(function(){
          stop.abort();
          var e=new Error(host+' does not let Junoview read the file');
          e.shut=true;throw e;
        },function(){throw new Error('No answer from '+host);});
    }).then(function(txt){
      var f=wlFound(txt);
      if(!f) throw new Error('There is no Junoview file at that address');
      return f;
    });
  }
  /* ---- the link is made ----
     One question: where the copy is. The note under the field says what is
     there: this file as it is now, another state of it, another file, or
     why it cannot be read. The address is kept with the file, for the next
     time. */
  function wlShare(typed){
    if(!pres||liveNoCopy()) return;
    var nm=pres.name,w=kindWord(presKind(pres))||'presentation',
      inp=$('#ask-in'),note=$('#ask-note'),timer=0,turn=0,bad={};
    function say(t,err){
      note.textContent=t;note.classList.toggle('ask-row-bad',!!err);}
    function why(e,addr){
      return !e.shut?e.message
        :wlHost(addr)==='github.com'
        ?'That GitHub page is not a file. Open the file on GitHub, then copy '
          +'the address of that page'
        :e.message+'. If that address opens a page with an Open in Junoview '
          +'button, send people the address itself';
    }
    function look(){
      var addr=wlTyped(inp.value),n=++turn;
      if(!addr){say('');return;}
      say('Reading the copy online');
      wlRead(addr).then(function(f){
        if(n!==turn) return;
        say(f.name!==nm?'That address has \u201c'+f.name+'\u201d, not this '+w
          :sameDeck(pres,normPres(f.deck))?'The copy online is up to date'
          :'The copy online is not the same as this '+w);
      },function(e){
        bad[addr]=why(e,addr);
        if(n===turn) say(bad[addr],true);
      });
    }
    function typing(){
      turn++;clearTimeout(timer);say('');
      timer=setTimeout(look,350);
    }
    askText({title:'Share a link',
      what:'First put a copy of this '+w+' online, on GitHub or your own '
        +'website. Then paste the address of the copy.',
      help:'On GitHub, open a public repository, choose Add file, then '
        +'Upload files, and drop the downloaded copy in. Open the file there '
        +'and copy the address from the browser\u2019s address bar.\n\n'
        +'Whoever opens the link gets a copy of their own, and the copy '
        +'online stays as it is. To change what the link opens, upload a new '
        +'copy with the same name.',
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
        $('#mi-dl').click();
        if(pres&&pres.name===nm) wlShare(was);   /* still asking */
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
     The file is read first, so the question can say what it is; nothing
     opens without a yes, because any page can hold such a link. Then the
     file opens as every file does. The address was used up by applyHash:
     what is on screen goes back into the address bar. */
  var wlTurn=0;
  function wlOpen(rest){
    var addr=wlAddr(rest),n=++wlTurn;
    function done(){if(APP.updateHash) APP.updateHash();}
    function bad(e){
      if(n!==wlTurn) return;
      toastAway();done();
      askTell({title:'That did not open',what:e.message});
    }
    if(!addr){
      bad(new Error('The link does not hold the address of a file'));return;}
    toast('Reading a file from '+wlHost(addr),60000);
    wlRead(addr).then(function(f){
      if(n!==wlTurn) return;   /* another link was followed meanwhile */
      toastAway();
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
  /* The file of a link, opened. Somebody who follows a link again, and has
     not changed the copy it gave them, gets the file as it is now: there is
     nothing of theirs to ask about. A copy that has a file on the computer
     may have been changed there, so that one asks. */
  function wlTake(addr,f){
    return draftsReady().then(function(){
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
    APP.deckOpenLink=wlOpen;
  }
