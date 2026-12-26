/* 57b-project-list.js: every presentation, listed beside the editor.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Every presentation, listed ----
     A side pane lists every presentation the library holds, open or not,
     in its folders, with a talk's parts and a binder's presentations
     under it. Open ones are bold and the one on screen is highlighted. A
     click opens one in its tab; Ctrl+click adds it to the tabs and stays
     where you are. The pane sits beside the slide editor (--deck-left).
     Drags are driven by the pointer, not the browser's drag and drop,
     with the target folder highlighted and Escape to cancel. The list is
     a tree for the keyboard (arrows, Home, End, F2, Delete, the menu
     key), keeps the focused row across redraws, and has a context menu
     with every verb. A row pointed at shows its slides beside the pane.
     The list is redrawn only when what it shows has changed, so an
     autosave does not move the row under the pointer or scroll the
     list. */
  var PJ_SHUT_KEY='sempj-shut:'+SCOPE;
  var pjQ='',pjDrag=null,pjWas='',pjCurWas=null,pjPvT=null,pjPvFor='';
  /* what is folded: 'f:'+folder, 'p:'+a talk whose parts are hidden */
  function pjShut(){
    var m=null;
    try{m=JSON.parse(lsGet(PJ_SHUT_KEY)||'{}');}catch(e){m=null;}
    return (m&&typeof m==='object'&&!Array.isArray(m))?m:{};
  }
  function pjShutSet(key,on){
    var m=pjShut();
    if(on) m[key]=1; else delete m[key];
    lsSet(PJ_SHUT_KEY,JSON.stringify(m),true);
  }
  /* The list as data, pure so a test can run it. `rows` are the
     library's ({name, folder, parts}), `folders` the empty ones, `open`
     the open names, `cur` the deck on screen ('' behind a notebook), `q`
     the lower-cased filter, `shut` the folded ones. Folders come first,
     by name, then the rest, with a talk's parts under it. A folded folder
     still shows the deck on screen, as a folded tab group does. */
  function pjModel(rows,folders,open,cur,q,shut){
    var out=[],byName={},fs=[],seen={},ownSet={};
    shut=shut||{};
    function cmp(a,b){
      a=String(a).toLowerCase();b=String(b).toLowerCase();
      return a<b?-1:a>b?1:0;
    }
    function byNm(a,b){return cmp(a.name,b.name);}
    rows.forEach(function(r){
      byName[r.name]=r;
      /* a binder's own copies are listed under it, not loose */
      (r.own||[]).forEach(function(n){ownSet[n]=1;});
    });
    function item(r,depth){
      return {k:'pres',name:r.name,depth:depth,
        open:open.indexOf(r.name)>=0,cur:r.name===cur,binder:!!r.binder,
        parts:(r.binder?(r.members||[]):(r.parts||[])).length,
        shut:!!shut['p:'+r.name]};
    }
    function withParts(r,depth){
      var it=item(r,depth);
      out.push(it);
      if(!it.parts||it.shut) return;
      /* a binder's presentations, in its order, under it */
      if(r.binder){
        r.members.forEach(function(nm){
          out.push({k:'member',name:nm,of:r.name,depth:depth+1,
            own:(r.own||[]).indexOf(nm)>=0,missing:!byName[nm],
            open:open.indexOf(nm)>=0,cur:nm===cur});
        });
        return;
      }
      r.parts.forEach(function(nm){
        out.push({k:'part',name:nm,of:r.name,depth:depth+1,
          missing:!byName[nm],open:open.indexOf(nm)>=0,cur:nm===cur});
      });
    }
    if(q){
      rows.filter(function(r){
        return String(r.name).toLowerCase().indexOf(q)>=0;
      }).sort(byNm).forEach(function(r){
        var it=item(r,0);
        it.parts=0;it.inFolder=r.folder||'';
        out.push(it);
      });
      return out;
    }
    rows=rows.filter(function(r){return !ownSet[r.name];});
    (folders||[]).concat(rows.map(function(r){return r.folder||'';}))
      .forEach(function(f){if(f&&!seen[f]){seen[f]=1;fs.push(f);}});
    fs.sort(cmp).forEach(function(f){
      var mine=rows.filter(function(r){return (r.folder||'')===f;})
        .sort(byNm);
      var sh=!!shut['f:'+f];
      out.push({k:'dir',name:f,depth:0,n:mine.length,shut:sh});
      mine.forEach(function(r){
        if(!sh||r.name===cur) withParts(r,1);});
    });
    rows.filter(function(r){return !r.folder;}).sort(byNm)
      .forEach(function(r){withParts(r,0);});
    return out;
  }
  /* a row's key: what it is, whatever list it is drawn in -- the focus
     and the keyboard's place are put back on it after a redraw */
  function pjKeyOf(it){
    return it.k==='dir'?'f:'+it.name:it.k==='pres'?'p:'+it.name
      :(it.k==='part'?'r:':'m:')+it.of+'\u0001'+it.name;
  }
  function pjEl(tag,cls,text){
    var e=document.createElement(tag);
    if(cls) e.className=cls;
    if(text!=null) e.textContent=text;
    return e;
  }
  /* a verb on a row: a span, not a button, because the row is a button.
     Shown on hover or focus by opacity, never display, so the row does
     not re-wrap under the pointer. Each is also in the row's context
     menu. */
  function pjAct(acts,icon,label,run,on){
    var s=pjEl('span','pj-act'+(on?' on':''));
    s.setAttribute('role','button');s.tabIndex=-1;
    s.innerHTML=icon;s.title=label;s.setAttribute('aria-label',label);
    function go(e){e.stopPropagation();e.preventDefault();run();}
    s.addEventListener('click',go);
    acts.appendChild(s);
  }
  function pjRowBase(it,cls){
    var b=pjEl('button','rp-row '+cls);
    b.type='button';b.dataset.key=pjKeyOf(it);
    b.setAttribute('role','treeitem');
    b.setAttribute('aria-level',String(it.depth+1));
    b.style.paddingLeft=(8+it.depth*14)+'px';
    return b;
  }
  function pjRenameDeck(nm,then){
    askText({title:'Rename “'+nm+'”',value:nm,ok:'Rename'},
      function(v){
        if(!v||!v.trim()||v.trim()===nm) return;
        var why=renamePresByName(nm,v.trim());
        if(typeof why==='string') toast(why,6000);
        renderPresentationHub();
        if(then) then();
      });
  }
  function pjRenameFolder(f){
    askText({title:'Rename this folder',value:f,ok:'Rename'},
      function(v){if(v!=null) renameFolder(f,v);});
  }
  function pjDeleteDeck(nm){
    if(fdpDeleteOwned(nm,renderPresentationHub)) return;
    askDeleteDeck(nm,function(){
      deletePresByName(nm);renderPresentationHub();});
  }
  function pjDirRow(it){
    var b=pjRowBase(it,'pj-dir');
    b.dataset.folder=it.name;
    b.setAttribute('aria-expanded',String(!it.shut));
    b.appendChild(pjEl('span','rp-chev',it.shut?'▸':'▾'));
    var ic=pjEl('span','rp-ic');ic.innerHTML=bic('open');b.appendChild(ic);
    b.appendChild(pjEl('span','nm',it.name));
    b.appendChild(pjEl('span','rp-n',String(it.n)));
    /* one line: what it is. How to use the list is behind its "?" -- a
       hint on every row covered the rows under the pointer */
    b.title='Folder “'+it.name+'” — '+it.n+' presentation'
      +(it.n===1?'':'s');
    var acts=pjEl('span','pj-acts');
    pjAct(acts,bic('pen'),'Rename the folder “'+it.name+'”',
      function(){pjRenameFolder(it.name);});
    pjAct(acts,bic('exit'),'Delete the folder “'+it.name
      +'” (its presentations move out of it)',function(){
        deleteFolder(it.name);});
    b.appendChild(acts);
    return b;
  }
  function pjPartRow(it){
    var b=pjRowBase(it,'pj-row pj-part'+(it.missing?' rp-dim':'')
      +(it.open?' is-open':'')+(it.cur?' is-cur':''));
    b.dataset.name=it.name;b.dataset.of=it.of;
    b.appendChild(pjEl('span','rp-chev',''));
    var ic=pjEl('span','rp-ic');ic.innerHTML=bic('link');b.appendChild(ic);
    b.appendChild(pjEl('span','nm',it.name));
    b.appendChild(pjEl('span','pj-tag','part'));
    b.title=it.missing
      ?'“'+it.name+'” is linked into “'+it.of+'”, and is missing. The talk keeps its '
        +'last copy'
      :'Linked into “'+it.of+'”: its slides are “'+it.name
        +'”';
    /* lit as its own row is, but aria-current stays that row's: one
       presentation on screen, said once */
    return b;
  }
  /* a binder's presentation, under the binder: a click shows it in the
     binder; an own copy is labelled as one */
  function pjMemberRow(it){
    var b=pjRowBase(it,'pj-row pj-member'+(it.missing?' rp-dim':'')
      +(it.open?' is-open':'')+(it.cur?' is-cur':''));
    b.dataset.name=it.name;b.dataset.of=it.of;
    b.appendChild(pjEl('span','rp-chev',''));
    var ic=pjEl('span','rp-ic'),mf=presFacts(it.name);
    ic.innerHTML=kindIconOf((mf&&presKind(mf))||'pres')||bic('present');
    b.appendChild(ic);
    b.appendChild(pjEl('span','nm',binderShort(it.of,{deck:it.name,own:it.own})));
    if(!it.own) b.appendChild(pjEl('span','pj-tag','linked'));
    b.title=it.missing
      ?'“'+it.name+'” is in the project “'+it.of+'”, but '
        +'is not here any more'
      :'“'+it.name+'” in the project “'+it.of+'”'
        +(it.own?'':' — linked: '+deckWhere(it.name).text);
    return b;
  }
  function pjPresRow(it,r){
    r=r||{name:it.name};
    var b=pjRowBase(it,'pj-row'+(it.open?' is-open':'')
      +(it.cur?' is-cur':''));
    b.dataset.name=it.name;
    var chev=pjEl('span','rp-chev'+(it.parts?' pj-chev':''),
      it.parts?(it.shut?'▸':'▾'):'');
    if(it.parts){
      b.setAttribute('aria-expanded',String(!it.shut));
      chev.title=(it.shut?'Show':'Hide')+' its '+it.parts
        +(it.binder?' file':' part')+(it.parts===1?'':'s');
    }
    b.appendChild(chev);
    var ic=pjEl('span','rp-ic');ic.innerHTML=presentationIcon(r);
    b.appendChild(ic);
    b.appendChild(pjEl('span','nm',it.name));
    if(it.inFolder) b.appendChild(pjEl('span','rp-in',it.inFolder));
    var n=r.binder?(r.members||[]).length:r.col?r.items:r.slides;
    if(n!=null) b.appendChild(pjEl('span','rp-n',String(n)));
    var words=deckRowWords(r);
    b.title='“'+it.name+'”'+(words?' — '+words:'')
      +(it.parts?(it.binder?', a project of '+it.parts+' file'
        :', with '+it.parts+' linked presentation')+(it.parts===1?'':'s'):'')
      +(it.cur?', on screen':it.open?', open in a tab':'');
    if(it.cur) b.setAttribute('aria-current','true');
    var acts=pjEl('span','pj-acts'),pinned=isPinnedPresentation(it.name);
    pjAct(acts,bic('pin'),pinned?'Pinned — click to unpin'
      :'Pin it, so it heads Recent and never drops off',function(){
        togglePinPresentation(it.name);pjRender();},pinned);
    pjAct(acts,bic('copy'),'Duplicate “'+it.name+'”',function(){
      duplicatePresentation(it.name);pjRender();});
    pjAct(acts,bic('text'),'Rename “'+it.name+'”',function(){
      pjRenameDeck(it.name);});
    pjAct(acts,bic('minus'),'Delete “'+it.name+'” for good',
      function(){pjDeleteDeck(it.name);});
    b.appendChild(acts);
    return b;
  }
  /* the row with this key in the list, or null */
  function pjRowFor(host,key){
    var rows=host.querySelectorAll('.rp-row');
    for(var i=0;i<rows.length;i++) if(rows[i].dataset.key===key) return rows[i];
    return null;
  }
  /* the one row Tab stops at (a tree is one stop; the arrows move in it) */
  function pjTabStop(host,row){
    $$('.rp-row',host).forEach(function(r){r.tabIndex=(r===row)?0:-1;});
  }
  /* inside the list only: never the pane or the page behind it */
  function pjIntoView(host,row){
    var hr=host.getBoundingClientRect(),rr=row.getBoundingClientRect();
    if(rr.top<hr.top) host.scrollTop-=hr.top-rr.top+4;
    else if(rr.bottom>hr.bottom) host.scrollTop+=rr.bottom-hr.bottom+4;
  }
  function pjRender(){
    var host=$('#pj-pres-list'),pane=$('#filespane');
    if(!host||!pane||pane.hidden) return;
    var rows=libraryRows(),by={},own={};
    rows.forEach(function(r){
      by[r.name]=r;(r.own||[]).forEach(function(x){own[x]=1;});});
    var cur=(!deckEl.hidden&&pres)?pres.name:'';
    var items=pjModel(rows,explicitFolders(),rawOpenNames(),cur,pjQ,
      pjShut());
    var n=$('#pj-pres-n');
    var many=rows.filter(function(r){return !own[r.name];}).length;
    if(n) n.textContent=String(many);
    /* Find, once the list is long enough to look through */
    var tl=$('#pj-tools');
    if(tl) tl.hidden=many<9&&!pjQ;
    /* Rows are redrawn individually. Rebuilding the list under the
       pointer lost the row's hover, its verbs and the keyboard focus.
       Each row is keyed by what it shows (its item, and for a deck its
       name, count and pin); only a row whose key changed is remade, and
       rows are reordered with the fewest moves (filmReconcile's rule). */
    var sigs=items.map(function(it){
      var r=it.k==='pres'?by[it.name]:null;
      return JSON.stringify([it,r?[deckRowWords(r),r.slides,r.items,
        (r.members||[]).length,isPinnedPresentation(it.name)]:0]);
    });
    var key=sigs.join('\u0002');
    if(key!==pjWas||!host.firstChild){
      pjWas=key;
      var ae=document.activeElement;
      var had=(ae&&host.contains(ae)&&ae.closest)
        ?(ae.closest('.rp-row')||{dataset:{}}).dataset.key:null;
      var top=host.scrollTop,old={};
      $$('.rp-row',host).forEach(function(r){old[r.dataset.key]=r;});
      var nodes=items.map(function(it,i){
        var el=old[pjKeyOf(it)];
        if(!el||el._sig!==sigs[i]){
          el=it.k==='dir'?pjDirRow(it):it.k==='part'?pjPartRow(it)
            :it.k==='member'?pjMemberRow(it):pjPresRow(it,by[it.name]);
          el._sig=sigs[i];
        }
        return el;
      });
      if(!nodes.length) nodes=[pjEl('div','selpane-empty',pjQ
        ?'No file matches “'+pjQ+'”.':'No files yet.')];
      var want=new Set(nodes),ch=host.firstChild,nx;
      nodes.forEach(function(n){
        while(ch&&ch!==n&&!want.has(ch)){
          nx=ch.nextSibling;host.removeChild(ch);ch=nx;}
        if(ch===n) ch=ch.nextSibling;
        else host.insertBefore(n,ch);
      });
      while(ch){nx=ch.nextSibling;host.removeChild(ch);ch=nx;}
      host.scrollTop=top;
      var back=had?pjRowFor(host,had):null;
      pjTabStop(host,back||host.querySelector('.rp-row.is-cur')
        ||host.querySelector('.rp-row'));
      if(back&&document.activeElement!==back)
        try{back.focus({preventScroll:true});}catch(e){back.focus();}
    }
    /* the deck on screen is brought into the list's view when it
       CHANGES -- not at every redraw, which pulled you back to it from
       wherever you had scrolled */
    if(cur!==pjCurWas){
      pjCurWas=cur;
      var on=host.querySelector('.pj-row.is-cur:not(.pj-part):not(.pj-member)')
        ||host.querySelector('.is-cur');
      if(on) pjIntoView(host,on);
    }
  }
  function pjToggleRow(b){
    if(b.classList.contains('pj-dir'))
      pjShutSet('f:'+b.dataset.folder,b.getAttribute('aria-expanded')==='true');
    else if(b.getAttribute('aria-expanded')!=null)
      pjShutSet('p:'+b.dataset.name,b.getAttribute('aria-expanded')==='true');
    else return;
    pjRender();
  }
  function pjOpen(b,e){
    var nm=b.dataset.name;
    if(!nm) return;
    if(b.classList.contains('rp-dim')){
      toast(b.classList.contains('pj-member')
        ?'“'+nm+'” is not here any more'
        :'“'+nm+'” is not in this browser or this project. '
          +'“'+b.dataset.of+'” still has its slides as last copied',
        6000);
      return;
    }
    /* a binder's presentation is shown in its binder */
    if(b.classList.contains('pj-member')){binderOpen(b.dataset.of,nm);return;}
    if(e&&(e.ctrlKey||e.metaKey||e.shiftKey)){
      noteSessionOpen(nm);
      renderPresTabs();
      toast('“'+nm+'” added to the open tabs',4000);
      return;
    }
    choosePresentation(nm);
  }
  function pjClick(e){
    var host=$('#pj-pres-list');
    var b=e.target.closest&&e.target.closest('.rp-row');
    if(!b||!host||!host.contains(b)) return;
    pjPvHide();
    pjTabStop(host,b);
    if(b.classList.contains('pj-dir')){pjToggleRow(b);return;}
    if(e.target.closest('.pj-chev')){pjToggleRow(b);return;}
    pjOpen(b,e);
  }
  /* ---- The keyboard: a tree, as a file tree is to every screen reader
     and every keyboard -- one Tab stop, the arrows inside it ---------- */
  function pjKey(e){
    var host=$('#pj-pres-list');
    var b=e.target.closest&&e.target.closest('.rp-row');
    if(!b||!host||!host.contains(b)||e.altKey) return;
    var rows=$$('.rp-row',host),i=rows.indexOf(b),k=e.key,done=true;
    function to(j){
      var r=rows[Math.max(0,Math.min(rows.length-1,j))];
      if(!r) return;
      pjTabStop(host,r);
      try{r.focus({preventScroll:true});}catch(err){r.focus();}
      pjIntoView(host,r);
    }
    var exp=b.getAttribute('aria-expanded');
    if(k==='ArrowDown') to(i+1);
    else if(k==='ArrowUp') to(i-1);
    else if(k==='Home') to(0);
    else if(k==='End') to(rows.length-1);
    else if(k==='ArrowRight'){
      if(exp==='false') pjToggleRow(b);
      else if(exp==='true') to(i+1);
    }
    else if(k==='ArrowLeft'){
      if(exp==='true') pjToggleRow(b);
      else {
        var d=parseInt(b.style.paddingLeft,10);
        for(var j=i-1;j>=0;j--)
          if(parseInt(rows[j].style.paddingLeft,10)<d){to(j);break;}
      }
    }
    else if(k==='ContextMenu'||(k==='F10'&&e.shiftKey)){
      var r=b.getBoundingClientRect();
      pjMenu(b,{clientX:r.left+28,clientY:r.bottom-2});
    }
    else if(k==='F2'&&!b.classList.contains('pj-part')
      &&!b.classList.contains('pj-member')){
      if(b.classList.contains('pj-dir')) pjRenameFolder(b.dataset.folder);
      else pjRenameDeck(b.dataset.name);
    }
    else if(k==='Delete'&&b.dataset.name&&!b.classList.contains('pj-part')
      &&!b.classList.contains('pj-member')) pjDeleteDeck(b.dataset.name);
    /* Escape goes back to the slide -- never down the editor's own
       ladder, which would leave the editor from a list beside it */
    else if(k==='Escape'){
      if(typeof deckFocusTake==='function'&&!deckEl.hidden) deckFocusTake();
      else b.blur();
    }
    else done=false;
    if(done){e.preventDefault();e.stopPropagation();}
  }
  /* ---- The row's menu: every verb, by right-click or the menu key ---- */
  function pjMenu(b,ev){
    var m=document.createElement('div');m.className='sh-menu sht-menu pj-menu';
    function row(label,fn,title,cls){
      var x=document.createElement('button');
      x.type='button';x.className='dbtn vw-opt'+(cls?' '+cls:'');
      x.textContent=label;
      if(title) x.title=title;
      x.addEventListener('click',function(e){
        e.stopPropagation();overlayDrop(m);fn();});
      m.appendChild(x);
      return x;
    }
    var nm=b.dataset.name;
    if(b.classList.contains('pj-dir')){
      var f=b.dataset.folder;
      menuHead(m,'folder “'+f+'”');
      row(b.getAttribute('aria-expanded')==='true'?'Collapse folder':'Expand folder',
        function(){pjToggleRow(b);});
      row('Rename',function(){pjRenameFolder(f);});
      row('Delete the folder',function(){deleteFolder(f);},
        'Its presentations move out of it; none is deleted','warn');
    } else if(b.classList.contains('pj-part')){
      menuHead(m,'a part of “'+b.dataset.of+'”');
      row('Open “'+nm+'”',function(){pjOpen(b,null);});
      row('Open the presentation “'+b.dataset.of+'”',function(){
        choosePresentation(b.dataset.of);});
    } else if(b.classList.contains('pj-member')){
      menuHead(m,'in the project “'+b.dataset.of+'”');
      row('Show in the project',function(){pjOpen(b,null);});
      row('Open in a tab of its own',function(){choosePresentation(nm);},
        'Out of the project');
    } else {
      var r=null;
      libraryRows().forEach(function(x){if(x.name===nm) r=x;});
      menuHead(m,'“'+nm+'”');
      row('Open',function(){choosePresentation(nm);});
      row('Open in a tab, and stay here',function(){
        noteSessionOpen(nm);renderPresTabs();});
      row('Rename  (F2)',function(){pjRenameDeck(nm);});
      row('Duplicate',function(){duplicatePresentation(nm);pjRender();});
      row(isPinnedPresentation(nm)?'Unpin':'Pin to Recent',function(){
        togglePinPresentation(nm);pjRender();});
      menuHead(m,'move to');
      var fs=[],seen={};
      explicitFolders().concat(libraryRows().map(function(x){
        return x.folder||'';})).forEach(function(x){
        if(x&&!seen[x]){seen[x]=1;fs.push(x);}});
      fs.sort(function(a,c){a=a.toLowerCase();c=c.toLowerCase();
        return a<c?-1:a>c?1:0;}).forEach(function(x){
        var o=row(x,function(){setPresFolder(nm,x);});
        if(r&&(r.folder||'')===x) o.classList.add('on');
      });
      var none=row('No folder',function(){setPresFolder(nm,'');});
      if(r&&!r.folder) none.classList.add('on');
      row('A new folder',function(){
        askText({title:'New folder',value:'',ok:'Make the folder'},
          function(v){
            if(!v||!v.trim()) return;
            var made=newFolder(v.trim());
            if(made) setPresFolder(nm,made);
          });
      });
      menuHead(m,'');
      row('Delete  (Del)',function(){pjDeleteDeck(nm);},
        'You will be asked to confirm','warn');
    }
    overlayMount(null,m);
    /* opened from the Files pane, which floats over the editor: on the
       page itself, as the editor's own stacking would put it under */
    if(b.closest&&b.closest('#filespane')) document.body.appendChild(m);
    m.style.position='fixed';m.style.zIndex='240';
    var mw=m.offsetWidth||220,mh=m.offsetHeight||0;
    m.style.left=Math.max(8,Math.min(ev.clientX,innerWidth-mw-8))+'px';
    m.style.top=Math.max(8,(ev.clientY+mh+8>innerHeight)
      ?innerHeight-mh-8:ev.clientY)+'px';
    var first=m.querySelector('.vw-opt');
    if(first) try{first.focus();}catch(e){}
  }
  /* ---- A row pointed at shows its slides ----
     Thumbnails appear beside the pane, so two presentations with similar
     names can be told apart without opening them. */
  function pjPvShow(b){
    clearTimeout(pjPvT);
    var nm=b&&b.dataset&&b.dataset.name;
    if(!nm||pjDrag||b.classList.contains('rp-dim')){pjPvHide();return;}
    pjPvT=setTimeout(function(){
      if(pjDrag||!document.contains(b)) return;
      var pane=$('#filespane'),pv=$('#pj-pv');
      if(!pane||pane.hidden) return;
      if(!pv){
        pv=document.createElement('div');pv.id='pj-pv';pv.className='pj-pv';
        pv.setAttribute('aria-hidden','true');pv.hidden=true;
        document.body.appendChild(pv);
      }
      if(pjPvFor!==nm){pjPvFor=nm;renderDeckPreview(pv,nm,{w:188});}
      pv.hidden=false;
      var pr=pane.getBoundingClientRect(),rr=b.getBoundingClientRect();
      var h=pv.offsetHeight;
      pv.style.left=Math.round(pr.right+8)+'px';
      pv.style.top=Math.round(Math.max(8,Math.min(rr.top-10,
        innerHeight-h-8)))+'px';
    },450);
  }
  function pjPvHide(){
    clearTimeout(pjPvT);
    var pv=$('#pj-pv');
    if(pv) pv.hidden=true;
  }
  /* ---- Dragging ----
     The pointer drives the drag (the browser's drag and drop does not
     start with a real mouse here). Past 6px it is a drag: the target
     folder is highlighted, the list scrolls at its ends, Escape cancels,
     and the click that ends the drag is swallowed. */
  /* the folder a drop lands in: a folder's row, a row in a folder, or
     (no folder) a loose row or the list's own heading; null: nowhere */
  function pjDropFolder(t){
    if(!t||!t.closest) return null;
    var d=t.closest('.pj-dir');
    if(d) return d.dataset.folder;
    if(t.closest('#pj-pres-h')) return '';
    var r=t.closest('.pj-row:not(.pj-part):not(.pj-member)');
    if(!r) return null;
    var f=null;
    libraryRows().forEach(function(x){
      if(x.name===r.dataset.name) f=x.folder||'';});
    return f;
  }
  function pjDropMark(el){
    $$('#filespane .dropping').forEach(function(x){
      if(x!==el) x.classList.remove('dropping');});
    if(el) el.classList.add('dropping');
  }
  function pjDown(e){
    if(e.button!==0||e.pointerType==='touch'||pjDrag) return;
    var b=e.target.closest&&e.target.closest('.pj-row');
    if(!b||b.classList.contains('pj-part')||b.classList.contains('pj-member')
       ||e.target.closest('.pj-act,.pj-chev')) return;
    pjDrag={name:b.dataset.name,el:b,x:e.clientX,y:e.clientY,on:false,
      at:null};
    document.addEventListener('pointermove',pjMove,true);
    document.addEventListener('pointerup',pjUp,true);
    document.addEventListener('pointercancel',pjEnd,true);
    window.addEventListener('keydown',pjDragKey,true);
  }
  function pjMove(e){
    var d=pjDrag;
    if(!d) return;
    if(!d.on){
      if(Math.abs(e.clientX-d.x)+Math.abs(e.clientY-d.y)<6) return;
      d.on=true;pjPvHide();
      d.el.classList.add('pj-dragging');
      document.body.classList.add('pj-drag-on');
    }
    e.preventDefault();
    var list=$('#pj-pres-list'),r=list.getBoundingClientRect();
    if(e.clientY<r.top+20) list.scrollTop-=10;
    else if(e.clientY>r.bottom-20) list.scrollTop+=10;
    var t=document.elementFromPoint(e.clientX,e.clientY);
    d.at=pjDropFolder(t);
    pjDropMark(d.at===null?null
      :t.closest('.pj-dir')||t.closest('#pj-pres-h')
        ||t.closest('.pj-row'));
  }
  function pjUp(e){
    var d=pjDrag;
    if(!d) return;
    var on=d.on,f=d.at;
    pjEnd();
    if(!on) return;   /* a click: the row's own */
    e.preventDefault();
    /* the click this release makes is the drag's, not the row's -- and
       only that one: a release that makes no click must not leave a
       listener behind to eat the next real one */
    function swallow(ev){ev.stopPropagation();ev.preventDefault();}
    document.addEventListener('click',swallow,true);
    setTimeout(function(){
      document.removeEventListener('click',swallow,true);},0);
    if(f===null||f===undefined) return;
    var r=null,nm=d.name;
    libraryRows().forEach(function(x){if(x.name===nm) r=x;});
    if(r&&(r.folder||'')===f) return;
    setPresFolder(nm,f);
    toast('“'+nm+'” '+(f?'filed in “'+f+'”'
      :'taken out of its folder'),3500);
  }
  function pjEnd(){
    document.removeEventListener('pointermove',pjMove,true);
    document.removeEventListener('pointerup',pjUp,true);
    document.removeEventListener('pointercancel',pjEnd,true);
    window.removeEventListener('keydown',pjDragKey,true);
    if(pjDrag&&pjDrag.el) pjDrag.el.classList.remove('pj-dragging');
    document.body.classList.remove('pj-drag-on');
    pjDropMark(null);
    pjDrag=null;
  }
  function pjDragKey(e){
    if(e.key!=='Escape'||!pjDrag) return;
    e.preventDefault();e.stopPropagation();
    pjEnd();
  }
  function projectListBoot(){
    var host=$('#pj-pres-list');
    if(!host) return;
    host.addEventListener('click',pjClick);
    host.addEventListener('keydown',pjKey);
    host.addEventListener('pointerdown',pjDown);
    host.addEventListener('contextmenu',function(e){
      var b=e.target.closest&&e.target.closest('.rp-row');
      if(!b) return;
      e.preventDefault();pjPvHide();
      pjTabStop(host,b);
      pjMenu(b,e);
    });
    host.addEventListener('mouseover',function(e){
      var b=e.target.closest&&e.target.closest('.rp-row');
      if(b&&!b.contains(e.relatedTarget)) pjPvShow(b);
    });
    host.addEventListener('mouseleave',pjPvHide);
    host.addEventListener('focusin',function(e){
      var b=e.target.closest&&e.target.closest('.rp-row');
      if(b&&b.matches(':focus-visible')) pjPvShow(b);
    });
    host.addEventListener('focusout',pjPvHide);
    host.addEventListener('scroll',pjPvHide,{passive:true});
    var nb=$('#pj-new');
    if(nb) nb.addEventListener('click',function(){newPresentation();});
    var nlg=$('#pj-newlog');
    if(nlg) nlg.addEventListener('click',function(){newLogbook();});
    var nst=$('#pj-newstar');
    if(nst) nst.addEventListener('click',function(){newStarboard();});
    var nnt=$('#pj-newnotes');
    if(nnt) nnt.addEventListener('click',function(){newNotes();});
    var fb=$('#pj-folder');
    if(fb) fb.addEventListener('click',function(){
      folderNew(null,function(v){projEmptyHand(v);});});
    var lib=$('#pj-library');
    if(lib) lib.addEventListener('click',function(){openPresentationHub();});
    var fi=$('#pj-find');
    if(fi){
      fi.addEventListener('input',function(){
        pjQ=fi.value.trim().toLowerCase();pjRender();});
      fi.addEventListener('keydown',function(e){
        if(e.key==='Escape'&&fi.value){
          e.stopPropagation();fi.value='';pjQ='';pjRender();}
        else if(e.key==='Enter'){
          var first=host.querySelector('.pj-row');
          if(first){e.preventDefault();first.click();}
        }
        /* down from the field into the list, as from a search box */
        else if(e.key==='ArrowDown'){
          var row=host.querySelector('.rp-row');
          if(row){
            e.preventDefault();pjTabStop(host,row);row.focus();}
        }
      });
    }
    /* the editor's own door, View > Files: the pane, toggled */
    var vw=$('#vw-files');
    if(vw) vw.addEventListener('click',function(){
      if(APP.filesPaneToggle) APP.filesPaneToggle();});
    /* the editor's bars, measured: narrower than 900px the pane floats
       over the editor and starts under them (app.css), where it had
       covered File and the tabs (found at 900 x 700) */
    if(window.ResizeObserver){
      var ro=new ResizeObserver(pjChromeH);
      ['#deck-top-bar','#rbn-tabs','#edit-tools'].forEach(function(s){
        var el=$(s); if(el) ro.observe(el);});
    }
    window.addEventListener('resize',pjChromeH);
    APP.pjRender=pjRender;
    APP.pjPvHide=pjPvHide;
  }
  function pjChromeH(){
    var h=0;
    ['#deck-top-bar','#rbn-tabs','#edit-tools'].forEach(function(s){
      var el=$(s);
      if(!el||!el.offsetHeight) return;
      var r=el.getBoundingClientRect();
      if(r.top<240&&r.width>innerWidth/3) h=Math.max(h,r.bottom);
    });
    document.body.style.setProperty('--deck-chrome-h',Math.round(h)+'px');
  }
