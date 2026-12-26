/* 57c-sheets.js: sheet tabs along the bottom of the editor.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Sheet tabs along the bottom of the editor ----
     One tab per run the thumbnail strip draws: the talk's own slides,
     each section, each part, so the tabs, the strip and the keys always
     agree on what comes next. A part's tab has its colour and the link
     mark, and says where it lives on hover. A click goes to the run, at
     the slide last viewed in it this session. A right-click opens its
     verbs (a part's Edit, Update and Embed; a section's Rename, Move
     left and right). A drag moves the tab and its slides. Add makes the
     talk a talk of parts, from an existing or a new presentation. Zoom
     sits at the right. The Combine tab's Settings dialog holds how parts
     fold and the bar's Auto-hide. Every slide deck has the bar, and it
     stays when the ribbon is hidden (Ctrl+F1). The choices are per
     browser, like the ribbon's. A deck of one run shows Add alone: its
     one tab would name the file its tab along the top names already. */
  var SHT_KEY='junoview:sheets';
  var shtAt={},shtWas='',shtPeekT=null,shtDrag=null,shtMarkEl=null;
  /* File colours are a browser preference, independent of project content. */
  var SHT_COLORS=['#b54a39','#a56709','#598133','#17847c',
    '#3d74b5','#7958a7','#b14e83','#9a6250'];
  /* A tab keeps its colour. It is the first colour no other open tab of
     the project wears, chosen when the tab is first drawn, so adding or
     moving a file does not recolour the tabs below it. */
  function shtProjectColor(project,key,index){
    var colors={};
    try{colors=JSON.parse(lsGet('junoview:tab-colors')||'{}');}catch(e){}
    if(!colors||typeof colors!=='object') colors={};
    var id=project+'\u0001'+key;
    if(colors[id]) return colors[id];
    var used={};
    projTabs(project).forEach(function(k){
      var c=colors[project+'\u0001'+k]; if(c) used[c]=1;});
    var pick=SHT_COLORS.filter(function(c){return !used[c];})[0]
      ||SHT_COLORS[Math.max(0,index)%SHT_COLORS.length];
    colors[id]=pick;
    lsSet('junoview:tab-colors',JSON.stringify(colors),true);
    return pick;
  }
  function shtColorMenu(project,t,anchor){
    var m=document.createElement('div');m.className='sh-menu sht-menu';
    menuHead(m,'Tab colour');
    ['Red','Amber','Green','Teal','Blue','Purple','Pink','Brown']
      .forEach(function(name,i){
        var row=shtMenuRow(m,name,function(){
          var colors={};
          try{colors=JSON.parse(lsGet('junoview:tab-colors')||'{}');}catch(e){}
          if(!colors||typeof colors!=='object') colors={};
          colors[project+'\u0001'+t.key]=SHT_COLORS[i];
          lsSet('junoview:tab-colors',JSON.stringify(colors),true);
          shtWas='';shtRender();
        });
        row.style.borderLeft='4px solid '+SHT_COLORS[i];
      });
    overlayMount(anchor||shtTabEl(t.key),m);
  }
  function shtCfg(){
    var o=null;
    try{o=JSON.parse(lsGet(SHT_KEY)||'null');}catch(e){o=null;}
    o=(o&&typeof o==='object')?o:{};
    return {auto:o.auto===true};
  }
  function shtCfgSet(patch){
    var c=shtCfg();
    Object.keys(patch||{}).forEach(function(k){c[k]=patch[k];});
    lsSet(SHT_KEY,JSON.stringify(c),true);
    shtApply();
  }
  /* The tabs as data, pure so a test can run it. `runs` are the strip's
     (sectionRuns), with each part's {part, deck} and every section's
     colour added. The talk's own slides are named after the talk (a
     second run after a section is "talk (2)"). `key` is what the
     session's memory of a run is filed under. */
  function shtTabs(runs,cur,talk){
    var k=0;
    return runs.map(function(r){
      var own=!r.id,key=own?(':'+(k++)):r.id;
      return {key:key,id:r.id||'',at:r.at,n:r.n,
        name:own?(k===1?talk:talk+' ('+k+')'):r.name,
        part:!!r.part,deck:r.deck||'',color:r.color||'',
        on:cur>=r.at&&cur<r.at+r.n};
    });
  }
  function shtRuns(){
    return sectionRuns().map(function(r){
      var l=r.id?partLink(r.id):null;
      return {id:r.id,name:r.name,at:r.at,n:r.n,part:!!l,deck:l?l.deck:'',
        color:r.id?(sectionColorFor(pres.slides[r.at]||{sec:r.id})||''):''};
    });
  }
  /* every tab, in order: the runs of the file on screen. In a project the
     files are the tabs along the top, opened from its list
     (57w-projects.js), and this bar shows the file's own parts. */
  function shtProjFiles(){
    return (typeof projOn==='function')?'':
      ((typeof binderOn==='function')?binderOn():'');
  }
  function shtList(){
    var project=projOn();
    /* a note up as a page is the tab lit (59f2 jnTabCur) */
    var now=jnTabCur();
    if(project){
      var record=projRec(project);
      var colors=record?projTreeModel(record,{}).filter(function(r){
        return r.k!=='dir';}).map(function(r){return r.key;}):[];
      return projTabs(project).map(function(key,i){
      var deck=key.indexOf('d:')===0?key.slice(2):'';
      var words=deck?{name:binderShort(project,{deck:deck})}
        :projTabWords(project,key);
      return {key:key,id:'',at:i,n:0,deck:deck,project:true,
        name:words.name,on:(now||projCurKey())===key,
        color:shtProjectColor(project,key,colors.indexOf(key))};
      });
    }
    var bn=shtProjFiles();
    if(bn) return folderTabs(binderRec(bn),pres.name,binderMemberHere);
    var own=shtTabs(shtRuns(),cur,partOwnBase());
    /* a notes page's notes opened as pages, after its own tab */
    if(now) own.forEach(function(t){t.on=false;});
    return own.concat(jnPageTabs());
  }
  function shtTabFor(key){
    var t=null;
    shtList().forEach(function(x){if(x.key===key) t=x;});
    return t;
  }
  /* a custom view and a collection are no deck */
  function shtOff(){
    return !pres||deckEl.hidden||mode!=='edit'||isViewPres(pres)
      ||isColPres(pres)
      /* Bottom tabs are off on the Combine tab */
      ||(typeof pzBottomOn==='function'&&!pzBottomOn());
  }
  /* Whether the bar is up, on its own. The stage's height depends on it
     and the tabs do not change that (the bar is --sht-h tall, full or
     empty), so a light first open settles it before the slide's fit
     (setUIModeRun) and leaves the tabs to the strip. True when it is
     down. */
  function shtShow(){
    var bar=$('#deck-sheets');
    if(!bar) return true;
    var off=shtOff();
    /* One set of controls, never a proxy that can drift. When this view
       has no sheet bar, put them back in their markup home immediately
       before Auto-hide. */
    var zoom=$('#deck-zoombar'),dock=$('#sht-zoom'),top=$('#rbn-auto-top');
    var home=top&&top.parentNode,want=off?home:dock,moved=false;
    if(zoom&&want&&zoom.parentNode!==want){
      if(off&&home) home.insertBefore(zoom,top); else want.appendChild(zoom);
      moved=true;
    }
    if(moved&&typeof fitTabStrip==='function') fitTabStrip();
    if(bar.hidden!==off){
      bar.hidden=off;
      /* The stage has just changed height. A deck's first open fits its
         page before the strip draws this bar, which then takes 30px off
         the stage, so the page must be fitted again. */
      applyZoom();
    }
    var had=deckEl.classList.contains('sheets-on');
    deckEl.classList.toggle('sheets-on',!off);
    /* (the slides' own Contents door stands in for the bar's: 57e) */
    if(had===off&&typeof pzDoorsSync==='function') pzDoorsSync();
    return off;
  }
  /* from the top of every strip build (renderFilm), both the rebuild and
     the slide change that only moves the mark: the tab on screen follows
     the slide, and the bar is drawn again only when what it shows has
     changed */
  function shtRender(){
    /* the Combine tab follows the slide, deck and settings from here too;
       every strip build passes through */
    if(typeof pzSync==='function') pzSync();
    var bar=$('#deck-sheets'),host=$('#sht-tabs');
    if(!bar||!host) return;
    if(shtShow()) return;
    /* Add puts another file in the project; a file of no project is by
       itself and has none (File's Move to project makes it one of a
       project's) */
    var add=$('#sht-add'),alone=!binderOn();
    if(add&&add.hidden!==alone) add.hidden=alone;
    /* a project's tabs are along the top (shtProjFiles), not here */
    var bn=shtProjFiles();
    /* ...each with its headings as tabs of their own (folderTabs) */
    host.classList.toggle('sht-project-tabs',!!projOn());
    var tabs=shtList();
    var mem=shtAt[pres.name]||(shtAt[pres.name]={});
    if(!bn&&!projOn()) tabs.forEach(function(t){if(t.on) mem[t.key]=cur-t.at;});
    /* a file of one run is its own tab along the top already, so it has
       none here (Rename and Split are on File and the strip's menu) */
    if(!bn&&!projOn()&&tabs.length===1&&!tabs[0].id&&!tabs[0].note) tabs=[];
    var where=tabs.map(function(t){
      if(t.member) return t.own?'a file in this project'
        :(typeof deckWhere==='function'?deckWhere(t.deck).text:'');
      return (t.part&&typeof deckWhere==='function')?deckWhere(t.deck).text:'';});
    var key=JSON.stringify([bn,pres.name,tabs,where]);
    host.setAttribute('aria-label',projOn()?'Open project files':'Sections '
      +'and linked presentations');
    if(key===shtWas&&host.firstChild) return;
    shtWas=key;
    /* Tabs are kept by what they show and remade only when that changes.
       Emptying and rebuilding the bar on every slide change or edit lost
       the keyboard's tab, so the focused tab is put back. */
    var ae=document.activeElement;
    var had=(ae&&host.contains(ae)&&ae.dataset)?ae.dataset.key:'';
    var old={};
    $$('.sht-tab',host).forEach(function(b){old[b.dataset.key]=b;});
    var nodes=tabs.map(function(t,i){
      /* which tab is lit is a class, not a reason to make one again */
      var o={};
      Object.keys(t).forEach(function(k){if(k!=='on') o[k]=t[k];});
      var sig=JSON.stringify([o,where[i]]),b=old[t.key];
      if(!b||b._sig!==sig){b=shtTab(t,where[i]);b._sig=sig;}
      b.classList.toggle('on',!!t.on);
      b.setAttribute('aria-selected',String(!!t.on));
      return b._wrap;
    });
    var want=new Set(nodes),ch=host.firstChild,nx;
    nodes.forEach(function(n){
      while(ch&&ch!==n&&!want.has(ch)){nx=ch.nextSibling;host.removeChild(ch);ch=nx;}
      if(ch===n) ch=ch.nextSibling; else host.insertBefore(n,ch);
    });
    while(ch){nx=ch.nextSibling;host.removeChild(ch);ch=nx;}
    var on=host.querySelector('.sht-tab.on');
    /* the keyboard's tab back -- or, gone, the lit one: it stays in the bar */
    var back=had?(shtTabEl(had)||on):null;
    shtTabStop(host,back||on||host.querySelector('.sht-tab'));
    if(back&&document.activeElement!==back)
      try{back.focus({preventScroll:true});}catch(e){back.focus();}
    shtFit();
  }
  /* Whole tabs only. The bar does not scroll: the tabs that fit show in
     order, always including the one on screen, and the rest are listed
     under "N more". */
  /* A project's open files follow the same rule. A scrolling bar left the
     file on screen out of view with no count saying so. A wheel over the
     tabs still goes along them a whole tab at a time (`shtFrom`: the
     first tab shown). */
  var shtFitting=false,shtFrom=0,shtFromOf='',shtTurn=0;
  /* `want`: a tab the keyboard is going to, shown with the lit one */
  function shtFit(want){
    var host=$('#sht-tabs');
    if(!host||shtFitting) return;
    /* a bar that is not laid out (the editor is behind Home or a notebook)
       has no room to fit to. It keeps the fit it had, so it is as it was
       when the editor comes back, and not tightened for one frame first */
    if(!host.getClientRects().length) return;
    shtFitting=true;
    try{
      var tabs=$$('.sht-tab',host);
      tabs.forEach(function(b){
        if(b.hidden) b.hidden=false;
        b._wrap.hidden=false;
        if(b.style.maxWidth) b.style.maxWidth='';
      });
      var whose=projOn()||(pres&&pres.name)||'';
      if(whose!==shtFromOf){shtFromOf=whose;shtFrom=0;}
      host.scrollLeft=0;
      /* a bar with little room (a pane each side of it) gives up its
         spacing, so the tab on screen keeps its place */
      var bar=$('#deck-sheets');
      if(bar){
        bar.classList.toggle('sht-tight',bar.clientWidth<620);
        bar.classList.remove('sht-lean');
      }
      /* the room is measured without "N more", which takes its own share
         only when some tab does not fit */
      var more=$('#sht-more');
      if(more) more.hidden=true;
      var room=host.clientWidth;
      if(host.getClientRects().length&&host.scrollWidth>room+1){
        if(more){more.hidden=false;room=host.clientWidth;}
        var gap=2,w=tabs.map(function(b){
          return b._wrap.getBoundingClientRect().width+gap;});
        var on=-1,fk=-1,ae=(want&&want.nodeType)?want:document.activeElement;
        tabs.forEach(function(b,i){
          if(b.classList.contains('on')) on=i;
          if(b===ae) fk=i;
        });
        /* a logbook's word count gives its place to the tab on screen
           before that tab is cut: the count is on the ribbon as well */
        if(bar&&on>=0&&w[on]>room){
          bar.classList.add('sht-lean');
          room=host.clientWidth;
        }
        var keep={},used=0;
        if(on>=0){keep[on]=1;used+=w[on];}
        if(fk>=0&&!keep[fk]&&used+w[fk]<=room){keep[fk]=1;used+=w[fk];}
        var fits=function(i){
          if(keep[i]) return true;
          if(used+w[i]>room) return false;
          keep[i]=1;used+=w[i];
          return true;
        };
        var i=shtFrom=Math.max(0,Math.min(shtFrom,tabs.length-1));
        while(i<tabs.length&&fits(i)) i++;
        /* at the end with room left: the ones before it */
        if(i===tabs.length) while(shtFrom>0&&fits(shtFrom-1)) shtFrom--;
        /* and any other there is still room for */
        tabs.forEach(function(b,k){fits(k);});
        tabs.forEach(function(b,i){if(!keep[i]){b.hidden=true;b._wrap.hidden=true;}});
        /* measured again as laid out: a tab still past the edge goes too,
           the last first -- and the one on screen, alone and still too
           wide, is narrowed to the bar, its name cut with an ellipsis */
        var hr=host.getBoundingClientRect();
        for(var k=tabs.length-1;k>=0;k--){
          var b=tabs[k];
          if(b.hidden) continue;
          if(b._wrap.getBoundingClientRect().right<=hr.right+1) break;
          if(k===on||k===fk) continue;
          b.hidden=true;b._wrap.hidden=true;
        }
        if(on>=0){
          var ob=tabs[on],r=ob.getBoundingClientRect();
          if(r.right>hr.right+1||r.left<hr.left-1)
            ob.style.maxWidth=Math.max(60,Math.floor(hr.width-4))+'px';
        }
      }
    } finally {shtFitting=false;}
    shtMoreSync();
  }
  /* a key as a CSS attribute value (names can hold quotes) */
  function shtCssKey(k){return String(k).replace(/["\\]/g,'\\$&');}
  function shtTabEl(key){
    var host=$('#sht-tabs');
    return host?host.querySelector('.sht-tab[data-key="'+shtCssKey(key)+'"]'):null;
  }
  function shtTabStop(host,b){
    $$('.sht-tab',host).forEach(function(x){x.tabIndex=(x===b)?0:-1;});
  }
  /* into view along the bar only: the bar is always in the window */
  function shtIntoView(host,b){
    var hr=host.getBoundingClientRect(),br=b.getBoundingClientRect();
    if(br.left<hr.left) host.scrollLeft-=hr.left-br.left+8;
    else if(br.right>hr.right) host.scrollLeft+=br.right-hr.right+8;
  }
  /* Tabs that do not fit are never out of reach. The tabs take width
     first, as a browser's do. Past that, "N more" lists the ones out of
     sight, and a wheel or drag along the bar scrolls them. */
  function shtMoreSync(){
    var host=$('#sht-tabs'),more=$('#sht-more');
    if(!host||!more) return;
    var n=0;
    $$('.sht-tab',host).forEach(function(b){if(b.hidden) n++;});
    more.hidden=!n;
    var t=more.querySelector('.sht-more-t');
    if(t) t.textContent=n+' more';
    more.title='Show '+n+' more tab'+(n===1?'':'s')+' \u2014 a list of '
      +(n===1?'it':'them')+', to go to one';
  }
  function shtMoreMenu(btn){
    if(shtShut('sht-more-menu')) return;
    /* only the tabs out of sight: the rest are on the bar */
    var bs=$$('#sht-tabs .sht-tab').filter(function(b){return b.hidden;});
    var m=document.createElement('div');
    m.className='sh-menu sht-menu sht-more-menu';
    menuHead(m,bs.length+' more tab'+(bs.length===1?'':'s'));
    bs.forEach(function(b){
      var r=shtMenuRow(m,'',function(){shtGo(b.dataset.key);},b.title);
      var c=b.style.getPropertyValue('--sht-c');
      if(c) r.style.setProperty('--sht-c',c);
      var ic=b.querySelector('.sht-ic,.sht-dot');
      if(ic) r.appendChild(ic.cloneNode(true));
      var nm=document.createElement('span');nm.className='sht-more-nm';
      nm.textContent=b.textContent.trim();r.appendChild(nm);
      if(+b.dataset.n){
        var n=document.createElement('span');n.className='sht-more-n';
        n.textContent=b.dataset.n;r.appendChild(n);
      }
    });
    overlayMount(btn,m);
  }
  function shtTab(t,where){
    var wrap=document.createElement('span');wrap.className='sht-tab-wrap';
    var b=document.createElement('button');
    b._wrap=wrap;wrap.appendChild(b);
    if(t.project||t.note){
      var close=document.createElement('button');
      close.type='button';close.className='sht-close';
      close.setAttribute('aria-label','Close '+t.name);close.title='Close '+t.name;
      close.textContent='×';
      close.addEventListener('click',function(e){
        e.stopPropagation();
        if(t.note) jnTabClose(t.key); else projTabClose(projOn(),t.key);
        shtWas='';shtRender();});
      close.addEventListener('pointerdown',function(e){e.stopPropagation();});
      wrap.appendChild(close);
    }
    b.type='button';
    b.className='sht-tab'+(t.part?' part':'')+(t.member?' member':'')
      +(t.run?' run':'')
      +(t.missing?' missing':'')+(t.on?' on':'');
    b.setAttribute('role','tab');
    b.setAttribute('aria-selected',String(t.on));
    b.dataset.key=t.key;b.dataset.at=String(t.at);b.dataset.n=String(t.n);
    b.dataset.id=t.id;
    if(t.member) b.dataset.deck=t.deck;
    b.tabIndex=-1;
    if(t.color) b.style.setProperty('--sht-c',t.color);
    /* Every tab shows its file's icon (a presentation's, for its headings
       and parts alike, a logbook's, a starboard's, a folder's), tinted
       with the heading's colour where it has one. */
    var ic=document.createElement('span');ic.className='sht-ic';
    ic.innerHTML=shtIconOf(t);b.appendChild(ic);
    if(t.run){
      var rn=document.createElement('span');rn.className='sht-nm';
      rn.textContent=t.name;b.appendChild(rn);
      b.title='“'+t.name+'”, '+t.n+' '+shtUnit(t)+(t.n===1?'':'s')
        +', in the file “'+t.deck+'”';
      return b;
    }
    var nm=document.createElement('span');nm.className='sht-nm';
    nm.textContent=t.name;b.appendChild(nm);
    /* a binder's presentation says where it is from, on hover */
    /* one line: what it is; how to use the bar is in Settings' "?" */
    /* says what it is and how many, never where it is kept */
    if(t.member){
      b.title=t.missing?'“'+t.deck+'” cannot be found':'“'+t.deck+'”';
      return b;
    }
    if(t.project||t.note){b.title='“'+t.name+'”';return b;}
    b.title=(t.part?'Linked from “'+t.deck+'”':'“'+t.name+'”')
      +', '+t.n+' '+shtUnit(t)+(t.n===1?'':'s');
    return b;
  }
  /* what a tab's file calls one of its pages */
  function shtUnit(t){
    var f=((t.member||t.run)&&t.deck)?presFacts(t.deck):null;
    return presKind(f||pres)==='logbook'?'page':'slide';
  }
  /* a tab's mark: what kind of file its slides are in */
  function shtIconOf(t){
    if(t.project&&!t.deck) return projTabWords(projOn(),t.key).icon;
    if(t.project&&t.deck){
      var facts=presFacts(t.deck),kind=presKind(facts);
      return kind?kindIconOf(kind):bic('present');
    }
    if(t.member&&!t.run){
      var mf=presFacts(t.deck),mk=mf&&presKind(mf);
      if(mf&&mf.kind==='binder') return bic('folder');
      if(mk) return kindIconOf(mk);
      return bic('present');
    }
    var k=(pres&&!t.member)?presKind(pres):'';
    return k?kindIconOf(k):bic('present');
  }
  /* to a run: the slide you left it on this session, else its first */
  function shtGo(key){
    var t=shtTabFor(key);
    /* the file under File control is lit, and is gone back to by its tab */
    var fc=!!$('#deck-folder');
    if(!t||(t.on&&!fc)) return;
    if(t.on&&!t.project){folderPageClose();return;}
    if(t.project){projTabShow(projOn(),key);shtWas='';shtRender();return;}
    if(t.note){jnTabShow(key);return;}
    /* the page's own tab, with a note up as a page: back to the board */
    if(jnPgNow) jnPgNow.close();
    /* a binder's tab shows that presentation, where it was left */
    /* a heading of a file in the folder: in the file on screen, its
       slides; in another file, that file at the heading's first slide */
    if(t.run){
      if(t.deck!==pres.name){binderShow(t.deck,t.at);return;}
      go(t.at);
      return;
    }
    if(t.member){
      if(t.missing) toast('“'+t.deck+'” is not in this browser',5000);
      else binderShow(t.deck);
      return;
    }
    var off=(shtAt[pres.name]||{})[t.key]||0;
    go(t.at+Math.max(0,Math.min(t.n-1,off)));
  }
  /* a menu of rows: the strip's own row shape */
  function shtMenuRow(m,label,fn,title){
    var b=document.createElement('button');
    b.type='button';b.className='dbtn vw-opt';
    b.textContent=label;
    if(title) b.title=title;
    b.addEventListener('click',function(e){
      e.stopPropagation();overlayDrop(m);fn();});
    m.appendChild(b);
    return b;
  }
  /* a tab's verbs. `anchor` is a button the menu opens under (the Combine
     tab's list, the Contents page); otherwise it opens at the pointer */
  function shtMenu(t,ev,anchor){
    var m=document.createElement('div');m.className='sh-menu sht-menu';
    var bn=t.member?binderOn():'';
    /* Every tab moves, including the talk's own slides, and the ends say
       so rather than doing nothing. Moves go by the list, not the bar,
       which may not be showing (the Combine tab, the Contents page). */
    var all=shtList(),at=-1;
    all.forEach(function(x,i){if(x.key===t.key) at=i;});
    /* every row names what it acts on */
    function moves(){
      shtMenuRow(m,anchor?'↑ Move up the list':'← Move left',function(){
        shtMoveTab(t.key,at-1);}).disabled=at<=0;
      shtMenuRow(m,anchor?'↓ Move down the list':'Move right →',function(){
        shtMoveTab(t.key,at+2);}).disabled=at<0||at>=all.length-1;
    }
    if(t.note){
      /* a note opened as a page: its tab closes, and nothing more */
      menuHead(m,'“'+t.name+'”');
      shtMenuRow(m,'Close tab',function(){jnTabClose(t.key);});
    } else if(t.project){
      var project=projOn();
      menuHead(m,'“'+t.name+'”');
      if(t.key!=='g:images'&&t.key.indexOf('n:')!==0)
        shtMenuRow(m,'Rename',function(){projRename(project,t.key);});
      shtMenuRow(m,'Close tab',function(){
        projTabClose(project,t.key);shtWas='';shtRender();});
      var rest=projTabs(project).filter(function(k){return k!==t.key;});
      if(rest.length) shtMenuRow(m,'Close other tabs',function(){
        /* the one kept comes forward first, so none of the rest does */
        projTabShow(project,t.key);
        rest.forEach(function(k){projTabClose(project,k);});
        shtWas='';shtRender();});
      shtMenuRow(m,'Tab colour',function(){shtColorMenu(project,t,anchor);});
    } else if(bn){
      /* A file's tab offers moves and nothing else. Whether a file is
         linked or a copy, and taking it out, are controlled from the
         folder's own page (All files). */
      menuHead(m,'“'+t.name+'”');
      moves();
      shtFoldRows(m,t);
      shtMenuRow(m,'File control',function(){folderPage();},
        'Every file in the project “'+bn+'”: linked or copied, the order, '
        +'Present all and the custom shows');
    } else {
    menuHead(m,'“'+t.name+'”');
    if(t.part){
      /* the words the slide's own cover says (partRoMenu) */
      var say=document.createElement('div');say.className='lk-say';
      say.textContent=partEditable(t.id)
        ?('Edits here change “'+t.deck+'” too.'):LK_RO+'.';
      m.appendChild(say);
    }
    shtMenuRow(m,isLogbook()?'Show pages':'Show its slides',
      function(){shtGo(t.key);},
      isLogbook()?'Go to these pages':'Go to these slides, in this presentation');
    if(t.part){
      shtMenuRow(m,'Open “'+t.deck+'” by itself',function(){partEdit(t.id);});
      /* read only until enabled */
      if(partEditable(t.id))
        shtMenuRow(m,'Stop editing here',function(){partEditSet(t.id,false);});
      else shtMenuRow(m,'Enable edits here',function(){partEditAsk(t.id);},
        'Your edits here change “'+t.deck+'” too');
      shtMenuRow(m,'Make a copy here',function(){partEmbedAsk(t.id);},
        'Its slides are copied into this file and stop updating from “'
          +t.deck+'”');
    } else if(t.id){
      shtMenuRow(m,'Rename',function(){renameSection(t.id);});
      /* changes Saved here to Linked, the other direction of the Contents
         chip */
      /* a new presentation in the binder, a file of its own after this
         one, never a file linked back in here as a part */
      if(!isLogbook()&&!isStarboard())
        shtMenuRow(m,binderOn()?'Move to a new presentation in the project'
          :'Move to a new presentation',
          function(){folderMakeSection(t.id);},
          'Move its slides to a new presentation');
      if(!isLogbook()&&!isStarboard())
        shtMenuRow(m,'Remove the section, keep the slides',
          function(){removeSection(t.id);},'Its slides join the section above');
    }
    /* the talk's own slides have their own name */
    else shtMenuRow(m,'Rename',partOwnRename);
    /* split into several presentations (a linked one is split in its own
       file) */
    if(!t.part&&!isLogbook()&&!isStarboard())
      shtMenuRow(m,t.id||all.length>1?'Split this section'
        :'Split this presentation',function(){splitOpen(t.at);},
        'Into several: every so many slides, or every so many MB');
    if(all.length>1) moves();
    if(all.length>1&&!isLogbook()&&!isStarboard()) shtFoldRows(m,t);
    }
    if(!anchor&&APP.tabLookOn){
      var lo=APP.tabLookOn();
      shtMenuRow(m,(lo?'\u2713 ':'')+'Show a tab\u2019s page on hover',
        function(){APP.tabLookSet(!lo);});
    }
    if(anchor){overlayMount(anchor,m);return;}
    overlayMount(null,m);
    m.style.position='fixed';m.style.zIndex='240';
    var mw=m.offsetWidth||180,mh=m.offsetHeight||0;
    m.style.left=Math.max(8,Math.min(ev.clientX,innerWidth-mw-8))+'px';
    /* the bar is at the foot of the window: the menu opens upward (and
       down from the tabs along the top) */
    m.style.top=(ev.down?Math.min(ev.clientY+4,innerHeight-mh-8)
      :Math.max(8,Math.min(ev.clientY-mh-4,innerHeight-mh-8)))+'px';
  }
  /* the same menu on a project's tab along the top (app.js tmOpen) */
  APP.projTabMenu=function(key,x,y){
    var t=shtTabFor(key);
    if(!t||!t.project) return false;
    shtMenu(t,{clientX:x,clientY:y,down:1});
    return true;
  };
  /* Whether the slides of the presentation a tab stands for collapse in
     the thumbnails when it is not on screen: always, by the rule
     (Settings), or never. The one in force is ticked. */
  /* the name is the menu's head, said once; the rows are short and in
     the menu's own type */
  function foldRuleWords(){
    var c=partFoldCfg();
    return c.rule==='never'?'the setting (never collapse)'
      :c.rule==='big'?'the setting (collapse over '
        +c.slides+' slides or '+c.mb+' MB)'
      :'the setting (collapse)';
  }
  function shtFoldRows(m,t){
    var key=foldKeyOf(t),now=foldEachOf(key);
    var h=document.createElement('div');h.className='hd-lab sht-fold-h';
    h.textContent='When not on screen';
    m.appendChild(h);
    [['always','Collapse the slides'],
     ['','Use '+foldRuleWords()],
     ['never','Keep the slides expanded']]
      .forEach(function(x){
        var r=shtMenuRow(m,(now===x[0]?'✓ ':'')+x[1],function(){
          foldEachSet(key,x[0]);});
        r.setAttribute('aria-checked',String(now===x[0]));
        r.setAttribute('role','menuitemradio');
      });
    shtMenuRow(m,'Collapse settings',function(){pzSettings();},
      'Change when slides collapse');
  }
  /* a menu from the bar is shut by its own button's second press */
  function shtShut(cls){
    var m=deckEl.querySelector('.'+cls);
    if(m&&!m.hidden){overlayDrop(m);return true;}
    return false;
  }
  /* ---- Add, as tiles ----
     Every file added here is a file of its own in a folder with the file
     on screen: the folder it is in or, if none, a new folder holding it
     (folderEnsure). New makes an empty presentation, logbook, starboard
     or notes page there. Open picks one of your files or a file from this
     computer and asks whether to open as a link or copy into the folder
     (binderAddDialog). A new heading in this presentation is the strip's
     own Section button. */
  function shtAddMenu(btn){
    if(shtShut('sht-add-menu')) return;
    var m=document.createElement('div');
    m.className='sh-menu sht-menu sht-add-menu sht-add-tiles';
    var bn=(typeof binderOn==='function')?binderOn():'';
    var fname=(bn&&!(binderRec(bn)||{}).group)?bn:'';
    var into=fname?'in the project “'+fname+'”'
      :'in a new project with “'+(pres&&pres.name||'')+'”';
    function group(head,tiles){
      var h=document.createElement('div');h.className='sht-add-h';
      h.textContent=head;m.appendChild(h);
      var row=document.createElement('div');row.className='sht-add-row';
      tiles.forEach(function(x){
        var b=document.createElement('button');
        b.type='button';b.className='sht-add-tile';b.id=x[0];
        var ic=document.createElement('span');ic.className='sht-add-ic';
        ic.innerHTML=x[1];b.appendChild(ic);
        var w=document.createElement('span');w.className='sht-add-w';
        w.textContent=x[2];b.appendChild(w);
        b.title=x[3];
        b.addEventListener('click',function(e){
          e.stopPropagation();overlayDrop(m);x[4]();});
        row.appendChild(b);
      });
      m.appendChild(row);
    }
    group('New',[
      ['sht-new-pres',bic('present'),'Presentation',
        'A new, empty presentation '+into,function(){
          folderEnsure(function(f){projNewIn(f,'','presentation');});}],
      ['sht-new-log',bic('logbook'),'Logbook',
        'A new, empty logbook '+into,function(){
          folderEnsure(function(f){projNewIn(f,'','logbook');});}],
      ['sht-new-star',bic('starboard'),'Starboard',
        'A new, empty starboard '+into,function(){
          folderEnsure(function(f){projNewIn(f,'','starboard');});}],
      ['sht-new-notes',bic('notes'),'Notes',
        'A new, empty notes page '+into,function(){
          folderEnsure(function(f){projNewIn(f,'','notes');});}]]);
    group('Open',[
      ['sht-open',bic('open'),'Open',
        'Open one of your files, or one from this computer, '+into,
        function(){folderEnsure(function(f){binderAddDialog(f,'open');});}]]);
    var project=projOn(),record=project&&projRec(project);
    if(record){
      var items=projTreeModel(record,{here:binderMemberHere,
        kindOf:function(d){var f=presFacts(d);return f?presKind(f):'';}});
      var files=items.filter(function(x){
        return x.key&&x.k!=='dir'&&!x.missing
          &&projTabs(project).indexOf(x.key)<0;
      });
      if(files.length){
        var h=document.createElement('div');h.className='sht-add-h';
        h.textContent='In this project';m.appendChild(h);
        files.forEach(function(x){
          var r=shtMenuRow(m,x.name,function(){
            projTabShow(project,x.key);shtWas='';shtRender();});
          /* each wears its kind's icon, as its row in File control does */
          r.innerHTML=pjtIcon(x)+' ';r.appendChild(document.createTextNode(x.name));
          r.dataset.kind=pjtKind(x);
        });
      }
    }
    overlayMount(btn,m);
  }
  /* The bar's settings live in the Combine tab's Settings dialog
     (pzSettings), where each has a sentence. */
  function shtApply(){
    var c=shtCfg();
    deckEl.classList.toggle('sheets-auto',c.auto);
    if(!c.auto) deckEl.classList.remove('sheets-peek');
  }
  /* auto-hide: up while pointed at, while the keyboard is in it, and
     while a menu opened from it is open; down a moment after. Focus a
     mouse click leaves on a tab does not hold it up -- the bar would
     never go again until something else took the focus. */
  function shtPeek(on,fromRail){
    clearTimeout(shtPeekT);
    /* the thumbnails along the bottom, when hidden as well, come and go
       with the bar (54c-thumb-rail.js) */
    if(!fromRail&&typeof svRail!=='undefined'&&svRail
       &&svRail.el.classList.contains('auto')
       &&deckEl.classList.contains('sheets-auto')) railPeekSet(svRail,on);
    if(on){deckEl.classList.add('sheets-peek');return;}
    shtPeekT=setTimeout(function(){
      var bar=$('#deck-sheets');
      var held=bar&&(bar.matches(':hover')||!!shtDrag
        ||!!bar.querySelector(':focus-visible')
        ||overlayStack.some(function(o){return o.btn&&bar.contains(o.btn);})
        ||(typeof svRail!=='undefined'&&railHeld(svRail)));
      if(held){shtPeek(false,true);return;}
      deckEl.classList.remove('sheets-peek');
    },700);
  }
  /* ---- Moving a tab ----
     Every tab moves, including the talk's own slides, and its slides go
     with it. In a binder its presentation moves along the binder. The
     pointer drives the drag, as for document tabs. Past 6px it is a
     drag: the tab dims, a line shows where it will land, the bar scrolls
     at its ends, Escape cancels, and the click its release makes is not
     a click on a tab. From the keyboard, Ctrl+Shift and an arrow. Ctrl+Z
     undoes one step. */
  function shtMoveRun(at,n,before){
    if(before>=at&&before<=at+n) return false;
    var keep=pres.slides[cur],i;
    var block=pres.slides.splice(at,n);
    var to=before>at?before-n:before;
    for(i=0;i<block.length;i++) pres.slides.splice(to+i,0,block[i]);
    var k=pres.slides.indexOf(keep);
    cur=k<0?0:k;
    normSections();markDirty();refresh();
    return true;
  }
  /* the tab `key` to before the tab at `to` along the bar (the number of
     tabs: the end); what it moved, to find its tab again after */
  function shtMoveTab(key,to){
    var bn=shtProjFiles();
    var t=shtTabFor(key);
    if(!t) return null;
    if(t.project){
      var project=projOn(),visible=projTabs(project),at=visible.indexOf(key);
      if(at<0||to===at||to===at+1) return null;
      var raw=projTabsRaw(project,projRec(project)),from=raw.indexOf(key);
      if(from<0) return null;
      var target=visible[to],before=target?raw.indexOf(target):raw.length;
      raw.splice(from,1);raw.splice(before>from?before-1:before,0,key);
      projTabsSet(project,raw);shtWas='';shtRender();renderPresTabs();
      return {key:key};
    }
    if(bn){
      /* The bar lists every heading of every file. A heading moved within
         the file on screen moves its slides. Anything else moves its whole
         file along the folder, to before the file of the tab it is
         dropped before. */
      var all=shtList(),tgt=all[to]||null;
      if(t.run&&t.deck===pres.name&&tgt&&tgt.run&&tgt.deck===t.deck){
        var first=pres.slides[t.at];
        if(!shtMoveRun(t.at,t.n,tgt.at)) return null;
        return {slide:first};
      }
      if(t.run&&t.deck===pres.name&&to>=all.length
         &&all[all.length-1].deck===t.deck&&all[all.length-1].run){
        var f2=pres.slides[t.at];
        if(!shtMoveRun(t.at,t.n,pres.slides.length)) return null;
        return {slide:f2};
      }
      var b=binderRec(bn),mi=b.members.length;
      if(tgt) b.members.forEach(function(m,k){if(m.deck===tgt.deck&&mi===b.members.length) mi=k;});
      if(!binderMoveTo(bn,t.deck,mi)) return null;
      return {key:key};
    }
    var tabs=shtTabs(shtRuns(),cur,partOwnBase()),from=-1;
    tabs.forEach(function(x,i){if(x.key===key) from=i;});
    if(from<0||to===from||to===from+1) return null;
    var first=pres.slides[t.at];
    if(!shtMoveRun(t.at,t.n,to>=tabs.length?pres.slides.length:tabs[to].at))
      return null;
    return {slide:first};
  }
  /* the tab now holding what shtMoveTab moved */
  function shtMovedTab(m){
    if(!m) return null;
    if(m.key) return shtTabEl(m.key);
    var at=pres.slides.indexOf(m.slide),hit=null;
    $$('#sht-tabs .sht-tab').forEach(function(b){
      if(at>=+b.dataset.at&&at<+b.dataset.at+(+b.dataset.n)) hit=b;});
    return hit;
  }
  /* a tab one place left or right: the keys and the tab's menu. Its tab
     after, or null where there is nowhere to go */
  function shtStep(key,dir){
    var bs=$$('#sht-tabs .sht-tab'),i=bs.indexOf(shtTabEl(key));
    if(i<0||(dir<0?i===0:i===bs.length-1)) return null;
    var nb=shtMovedTab(shtMoveTab(key,dir<0?i-1:i+2));
    if(nb) shtIntoView($('#sht-tabs'),nb);
    return nb;
  }
  function shtKeyMove(b,dir){
    var nb=shtStep(b.dataset.key,dir);
    if(!nb) return;
    if(nb.hidden) shtFit(nb);
    shtTabStop($('#sht-tabs'),nb);
    try{nb.focus({preventScroll:true});}catch(e){nb.focus();}
  }
  /* where a drag at x lands: before the first tab whose middle is past x */
  function shtDropWhere(x){
    var bs=$$('#sht-tabs .sht-tab'),i,r;
    for(i=0;i<bs.length;i++){
      r=bs[i].getBoundingClientRect();
      if(x<r.left+r.width/2) return {i:i,pos:r.left-1};
    }
    r=bs.length?bs[bs.length-1].getBoundingClientRect():null;
    return {i:bs.length,pos:r?r.right+1:null};
  }
  function shtShowMark(w){
    var bar=$('#deck-sheets'),host=$('#sht-tabs');
    if(!bar||!host) return;
    if(!shtMarkEl||!bar.contains(shtMarkEl)){
      shtMarkEl=document.createElement('div');
      shtMarkEl.className='sht-mark';shtMarkEl.setAttribute('aria-hidden','true');
      bar.appendChild(shtMarkEl);
    }
    var r=host.getBoundingClientRect(),br=bar.getBoundingClientRect();
    var show=!!w&&w.pos!=null&&w.pos>=r.left-3&&w.pos<=r.right+3;
    shtMarkEl.hidden=!show;
    if(show) shtMarkEl.style.left=(w.pos-1-br.left)+'px';
  }
  function shtSwallowClick(){
    function eat(ev){ev.preventDefault();ev.stopImmediatePropagation();}
    document.addEventListener('click',eat,true);
    setTimeout(function(){document.removeEventListener('click',eat,true);},0);
  }
  function shtDown(e){
    if(e.button!==0||e.pointerType==='touch'||shtDrag) return;
    var b=e.target.closest&&e.target.closest('.sht-tab');
    if(!b||$$('#sht-tabs .sht-tab').length<2) return;
    shtDrag={el:b,key:b.dataset.key,x:e.clientX,y:e.clientY,on:false,w:null};
    document.addEventListener('pointermove',shtMove,true);
    document.addEventListener('pointerup',shtUp,true);
    document.addEventListener('pointercancel',shtEnd,true);
    window.addEventListener('keydown',shtDragKey,true);
  }
  function shtMove(e){
    var d=shtDrag;
    if(!d) return;
    if(!d.on){
      if(Math.abs(e.clientX-d.x)+Math.abs(e.clientY-d.y)<6) return;
      d.on=true;
      d.el.classList.add('sht-dragging');
      document.body.classList.add('sht-drag-on');
      shtPeek(true);
    }
    e.preventDefault();
    var host=$('#sht-tabs'),r=host.getBoundingClientRect();
    var step=e.clientX<r.left+24?-10:e.clientX>r.right-24?10:0;
    if(step) host.scrollLeft+=step;
    var w=shtDropWhere(e.clientX),from=$$('#sht-tabs .sht-tab').indexOf(d.el);
    /* where it is already: no line, and nothing moves */
    d.w=(w.i===from||w.i===from+1)?null:w;
    shtShowMark(d.w);
  }
  function shtUp(e){
    var d=shtDrag;
    if(!d) return;
    var on=d.on,w=d.w;
    shtEnd();
    if(!on) return;   /* a click: the tab's own */
    e.preventDefault();
    shtSwallowClick();
    if(w) shtMoveTab(d.key,w.i);
  }
  function shtEnd(){
    document.removeEventListener('pointermove',shtMove,true);
    document.removeEventListener('pointerup',shtUp,true);
    document.removeEventListener('pointercancel',shtEnd,true);
    window.removeEventListener('keydown',shtDragKey,true);
    if(shtMarkEl) shtMarkEl.hidden=true;
    if(shtDrag&&shtDrag.el) shtDrag.el.classList.remove('sht-dragging');
    document.body.classList.remove('sht-drag-on');
    shtDrag=null;
  }
  function shtDragKey(e){
    if(e.key!=='Escape'||!shtDrag) return;
    e.preventDefault();e.stopImmediatePropagation();
    var on=shtDrag.on;
    shtEnd();
    if(!on) return;
    /* the button is still down: the click its release makes is the
       called-off drag's too, wherever it is let go */
    document.addEventListener('pointerup',function up(){
      document.removeEventListener('pointerup',up,true);
      shtSwallowClick();
    },true);
  }
  /* ---- Keyboard use of the bar ----
     One Tab stop. Left and Right (wrapping), Home and End go along it,
     Enter or Space goes to the run, Ctrl+Shift and an arrow moves the
     tab, F2 renames a section, the menu key or Shift+F10 opens the tab's
     menu, Escape returns to the slide. Up, Down and the page keys still
     step the slides, and the lit tab follows. Delete and Backspace do
     nothing here, so the editor's Delete cannot remove the slide on
     screen while a tab has focus. */
  function shtKey(e){
    var b=e.target.closest&&e.target.closest('.sht-tab');
    if(!b) return;
    var host=$('#sht-tabs'),bs=$$('.sht-tab',host),i=bs.indexOf(b);
    var k=e.key,to=null,done=true;
    if(e.shiftKey&&(e.ctrlKey||e.altKey)&&!e.metaKey
       &&(k==='ArrowLeft'||k==='ArrowRight'))
      shtKeyMove(b,k==='ArrowLeft'?-1:1);
    else if(e.ctrlKey||e.altKey||e.metaKey) done=false;
    else if(k==='ArrowLeft') to=bs[(i-1+bs.length)%bs.length];
    else if(k==='ArrowRight') to=bs[(i+1)%bs.length];
    else if(k==='Home') to=bs[0];
    else if(k==='End') to=bs[bs.length-1];
    else if(k==='ContextMenu'||(k==='F10'&&e.shiftKey)){
      var t=shtTabFor(b.dataset.key),r=b.getBoundingClientRect();
      if(t) shtMenu(t,{clientX:r.left+8,clientY:r.top});
    }
    else if(k==='F2'){
      var item=shtTabFor(b.dataset.key);
      if(item&&item.project&&item.key!=='g:images')
        projRename(projOn(),item.key);
      else if(b.dataset.id&&!partLink(b.dataset.id)) renameSection(b.dataset.id);
    }
    else if(k==='Escape'){
      try{stage.focus({preventScroll:true});}catch(err){stage.focus();}
    }
    else if(k==='Delete'||k==='Backspace'){}
    /* the button's own: a click, so it is the tab's -- and only the tab's */
    else if(k==='Enter'||k===' '){e.stopPropagation();done=false;}
    else done=false;
    if(to){
      /* a tab in N more comes onto the bar for the keyboard */
      if(to.hidden) shtFit(to);
      shtTabStop(host,to);
      try{to.focus({preventScroll:true});}catch(err){to.focus();}
    }
    if(done){e.preventDefault();e.stopPropagation();}
  }
  /* An unlinked copy of the talk: a presentation of its own whose parts
     are its own slides. Every link is dropped, every lock a link made is
     released (partFree), and the masters a part brought are kept as the
     copy's own. The talk itself stays linked. Saved where a new deck
     goes. */
  function partsUnlinkedCopy(){
    /* copies off for a live presentation (66-live.js) */
    if(typeof liveNoCopy==='function'&&liveNoCopy()) return '';
    if(!pres||!partIds().length){
      toast('This presentation has no linked slides. Use Duplicate '
        +'instead',6000);
      return '';
    }
    var base=pres.name+' (embedded)',name=base,n2=1;
    while(savedByName(name)||loadDraft(name)){n2++;name=base+' '+n2;}
    var cp=deep(pres),secs=cp.sections||{},mm=cp.masters||{};
    cp.name=name;
    Object.keys(secs).forEach(function(id){if(secs[id]) delete secs[id].link;});
    (cp.slides||[]).forEach(partFree);
    Object.keys(mm).forEach(function(k){if(mm[k]) delete mm[k].lk;});
    if(!draftSet(name,JSON.stringify(cp),true)){
      toast('Could not copy — this browser had no room for it',8000);
      return '';
    }
    /* in the desktop app, saved into the project as it is made */
    if(typeof projectKeepNew==='function') projectKeepNew(cp);
    noteSessionOpen(name);
    renderPresTabs();
    renderPresentationHub();
    toast('“'+name+'” is open beside this one, with every linked slide '
      +'copied in',7000);
    return name;
  }
  function shtBoot(){
    var host=$('#sht-tabs');
    if(!host) return;
    function tabOf(e){return e.target.closest&&e.target.closest('.sht-tab');}
    host.addEventListener('click',function(e){
      var b=tabOf(e);
      if(b) shtGo(b.dataset.key);
    });
    host.addEventListener('contextmenu',function(e){
      var b=tabOf(e);
      if(!b) return;
      e.preventDefault();
      var t=shtTabFor(b.dataset.key);
      if(t) shtMenu(t,e);
    });
    host.addEventListener('dblclick',function(e){
      var b=tabOf(e);
      if(b&&b.dataset.id&&!partLink(b.dataset.id)) renameSection(b.dataset.id);
    });
    host.addEventListener('pointerdown',shtDown);
    host.addEventListener('keydown',shtKey);
    /* back into the row, the keyboard lands on the lit tab */
    host.addEventListener('focusout',function(e){
      if(e.relatedTarget&&host.contains(e.relatedTarget)) return;
      var on=host.querySelector('.sht-tab.on');
      if(on) shtTabStop(host,on);
    });
    /* a wheel turned over the bar goes along the tabs, a notch a tab; a
       trackpad's many small turns add up to one. The bar, not the tabs:
       the next few may be narrower, and leave the pointer beside them */
    var bar=$('#deck-sheets'),more=$('#sht-more');
    if(bar) bar.addEventListener('wheel',function(e){
      if(!more||more.hidden||e.ctrlKey) return;
      var d=(Math.abs(e.deltaX)>Math.abs(e.deltaY)?e.deltaX:e.deltaY)
        *(e.deltaMode?33:1);
      e.preventDefault();
      shtTurn=(shtTurn*d<0?0:shtTurn)+d;
      if(Math.abs(shtTurn)<50) return;
      shtFrom=Math.max(0,shtFrom+(shtTurn>0?1:-1));shtTurn=0;
      shtFit();
    },{passive:false});
    host.addEventListener('scroll',shtMoreSync,{passive:true});
    /* the bar as well as the tabs: a project's tabs are only as wide as
       the ones that show, so more room changes the bar and not them */
    if(window.ResizeObserver){
      var ro=new ResizeObserver(function(){requestAnimationFrame(shtFit);});
      ro.observe(host);
      if(bar) ro.observe(bar);
    }
    if(more) more.addEventListener('click',function(){shtMoreMenu(more);});
    var add=$('#sht-add');
    if(add) add.addEventListener('click',function(){shtAddMenu(add);});
    var hot=$('#sht-hot');
    if(hot){
      hot.addEventListener('mouseenter',function(){shtPeek(true);});
      /* the bar slides up under a pointer that has not moved, so it may
         never hear the pointer arrive -- or leave: leaving the hot strip
         arms the hide too (the bar's own :hover keeps it up) */
      hot.addEventListener('mouseleave',function(){shtPeek(false);});
    }
    if(bar){
      bar.addEventListener('mouseenter',function(){shtPeek(true);});
      bar.addEventListener('mouseleave',function(){shtPeek(false);});
      bar.addEventListener('focusin',function(e){
        if(e.target&&e.target.matches&&e.target.matches(':focus-visible'))
          shtPeek(true);
      });
      bar.addEventListener('focusout',function(){shtPeek(false);});
    }
    menuAction('#mi-unlinked',partsUnlinkedCopy);
    /* the Talk panel's parts */
    var tsel=$('#talk-part');
    if(tsel) tsel.addEventListener('change',function(){partTalkGo(tsel.value);});
    var tk=$('#talk-pkeys');
    if(tk) tk.addEventListener('click',function(e){
      e.stopPropagation();partKeysNext();});
    shtApply();
  }
  /* ---- Left and right between parts ----
     An optional setting, off by default and stored per browser, that
     applies only in a talk with parts. Up and Down step the slides, and
     Left and Right go to the previous or next run (the sheet tabs' runs)
     in the editor (with nothing selected; with a selection the arrows
     still nudge) and while presenting, including the presenter window.
     PageUp, PageDown and Space always step a slide, so a clicker never
     jumps a part. Shift+Down and Shift+Up belong to the code trail. In a
     plain deck nothing changes.
     Presenting, a run jumped to opens at its first slide, unless this
     show has already been in it, in which case it opens at the slide
     last viewed, so a wrong key and the key back lose nothing. A new
     show starts every run at its start. In the editor a jump is a tab
     click, using the session's memory of each tab.
     The setting has three values: no keys, Left and Right (Up and Down
     step slides), or Shift with Left or Right (bare arrows stay a
     slide's). Where the slides run across (Scroll view, Across) bare
     Left and Right belong to the slides, and a talk set to Left and
     Right jumps on Shift there, so no key ever means two things
     (partKeyStep). The stored value '1' is read as Left and Right. */
  var PART_KEYS_KEY='junoview:parts-keys';
  var partShowAt={};
  function partKeysMode(){
    var v=lsGet(PART_KEYS_KEY);
    return (v==='1'||v==='arrows')?'arrows':v==='shift'?'shift':'off';
  }
  function partKeysOn(){return partKeysMode()!=='off';}
  function partKeysLive(){
    return partKeysOn()&&!!pres&&(partIds().length>0
      /* and in a binder, between its presentations */
      ||(typeof binderOn==='function'&&!!binderOn()));
  }
  /* Left and Right are the parts': Up and Down take the slides over */
  function partKeysArrows(){return partKeysLive()&&partKeysMode()==='arrows';}
  /* The one reading of a key, pure: 1 or -1 for the part after or before,
     0 for a key that is not a jump. `other` is Ctrl, Alt or Meta. `across`
     means a row of slides is on screen, whose bare Left and Right step
     its slides. */
  function partKeyStep(how,key,shift,other,across){
    if(other||(key!=='ArrowLeft'&&key!=='ArrowRight')) return 0;
    if(how!=='arrows'&&how!=='shift') return 0;
    if(shift!==(how==='shift'||!!across)) return 0;
    return key==='ArrowRight'?1:-1;
  }
  function partKeyDir(e,across){
    if(!partKeysLive()) return 0;
    return partKeyStep(partKeysMode(),e.key,!!e.shiftKey,
      !!(e.ctrlKey||e.metaKey||e.altKey),across);
  }
  /* the editor's: true when the key was a jump, whether or not there was
     a part that way to go to */
  function partKeyJump(e,across){
    var d=partKeyDir(e,across);
    if(d&&partJump(d)) e.preventDefault();
    return !!d;
  }
  function partKeysSet(how){
    /* the older setting stored true or false */
    if(how===true) how='arrows';
    if(how!=='arrows'&&how!=='shift') how='off';
    lsSet(PART_KEYS_KEY,how==='arrows'?'1':how==='shift'?'shift':'0',true);
    partKeysControlsSync();
    partKeysTitles();
  }
  /* the run before or after the one on screen -- pure */
  function partRunStep(tabs,dir){
    var at=-1;
    tabs.forEach(function(t,i){if(t.on) at=i;});
    var to=at+dir;
    return (at<0||to<0||to>=tabs.length)?null:tabs[to];
  }
  /* presenting: where the show stands in each run, as it moves */
  function partShowNote(){
    if(mode!=='view'||!pres) return;
    shtTabs(shtRuns(),cur,partOwnBase()).forEach(function(t){
      if(t.on) partShowAt[t.key]=cur;});
    /* and where the show stands in this presentation of a binder */
    if(typeof binderOn==='function'&&binderOn())
      partShowAt['m:'+pres.name]=cur;
    /* the Talk panel's list follows the show */
    var tp=$('#talkpane');
    if(tp&&!tp.hidden) partTalkSync();
  }
  function partShowReset(){partShowAt={};}
  function partJump(dir){
    if(!pres) return false;
    /* in a binder, Left and Right go between its presentations */
    if(typeof binderOn==='function'&&binderOn()) return binderStep(dir);
    var t=partRunStep(shtTabs(shtRuns(),cur,partOwnBase()),dir);
    if(!t) return false;
    partGoTab(t);
    return true;
  }
  /* to a run: in the editor as its tab goes; presenting, at its first
     slide unless this show has been in it (the keys and the Talk panel) */
  function partGoTab(t){
    if(mode!=='view'){shtGo(t.key);return;}
    /* where you are now is where this run is left (a show that began
       here has not moved yet, so nothing has noted it) */
    partShowNote();
    var to=Object.prototype.hasOwnProperty.call(partShowAt,t.key)
      ?partShowAt[t.key]:t.at;
    /* a slide hidden from this run is passed over, inside the run */
    if(slideSkipped(to)){
      var nx=nextShown(to,1);
      if(nx>=0&&nx<t.at+t.n) to=nx;
    }
    go(to);
  }
  /* ---- The parts in the Talk panel ----
     In front of a room there is no sheet bar, so the Talk panel lists
     the parts (a binder's presentations) to go to, with the show's
     memory of where each was left, and the switch for the keys. Both
     appear only in a talk that has parts. */
  function partTalkTabs(){
    if(!pres) return [];
    var bn=(typeof binderOn==='function')?binderOn():'';
    if(bn) return binderTabs(binderRec(bn),pres.name,binderMemberHere)
      .filter(function(t){return !t.missing;});
    return partIds().length?shtTabs(shtRuns(),cur,partOwnBase()):[];
  }
  function partTalkSync(){
    var row=$('#tk-parts'),kr=$('#tk-pkeys'),sel=$('#talk-part');
    if(!row||!sel) return;
    var tabs=partTalkTabs(),bn=(typeof binderOn==='function')&&binderOn();
    row.hidden=!tabs.length;
    if(kr) kr.hidden=!tabs.length;
    if(!tabs.length) return;
    var lab=$('#tk-lab-parts');
    if(lab) lab.textContent=bn?'Presentation':'Part';
    var sig=JSON.stringify(tabs.map(function(t){return [t.key,t.name];}));
    if(sel._sig!==sig){
      sel.innerHTML='';
      tabs.forEach(function(t){
        var o=document.createElement('option');
        o.value=t.key;o.textContent=t.name;sel.appendChild(o);
      });
      sel._sig=sig;
    }
    tabs.forEach(function(t){if(t.on) sel.value=t.key;});
    partTalkKeysSync();
  }
  function partTalkKeysSync(){
    var b=$('#talk-pkeys');
    if(!b) return;
    var how=partKeysMode(),bn=(typeof binderOn==='function')&&binderOn();
    var what=bn?'presentation':'part';
    b.setAttribute('aria-pressed',String(how!=='off'));
    var st=b.querySelector('.tk-state');
    /* three modes; each click cycles to the next */
    if(st) st.textContent=how==='arrows'?'← → '+what+'s'
      :how==='shift'?'Shift+← → '+what+'s':'Slide by slide';
    b.title=(how==='arrows'?'Left and Right go to the '+what
      +' before or after; Up and Down step the slides'
      :how==='shift'?'Shift+Left and Shift+Right go to the '+what
        +' before or after; the arrows on their own step the slides'
      :'The arrows step the slides')+'. Press for the next way';
  }
  /* the Talk panel's press: no keys, Left and Right, Shift with them */
  function partKeysNext(){
    var order=['off','arrows','shift'];
    partKeysSet(order[(order.indexOf(partKeysMode())+1)%order.length]);
  }
  function partTalkGo(key){
    var t=null;
    partTalkTabs().forEach(function(x){if(x.key===key) t=x;});
    if(!t||t.on) return;
    if(!t.member){partGoTab(t);return;}
    /* a binder's: where this show left it, else its start */
    partShowAt['m:'+pres.name]=cur;
    var mem=partShowAt[t.key];
    if(mode==='view') binderShow(t.deck,typeof mem==='number'?mem:0);
    else binderShow(t.deck);
  }
  /* the keys the slide's own buttons name follow the setting */
  function partKeysTitles(){
    /* Up and Down are rebound only when plain Left and Right jump parts;
       the Shift mode leaves them alone */
    var live=partKeysArrows();
    var nx=$('#deck-next'),dn=$('#deck-down'),up=$('#deck-up');
    if(nx) nx.title='Next slide ('+(live?'↓ or Page Down':'→')+')';
    if(dn) dn.title='Scroll down to the code trail ('
      +(live?'Shift+↓':'↓')+')';
    if(up) up.title='Back to the slide ('+(live?'Shift+↑':'↑')+')';
  }
  function partKeysControlsSync(){
    partTalkKeysSync();
    if(typeof pzSync==='function') pzSync();
  }
