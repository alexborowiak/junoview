/* 59i-notes-goto.js: go to a note by its name.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Go to a note ----
     One box: every note of the project (all its notes pages; a page in no
     project, every notes page), each by its name with its type's icon, its
     labels and its notes page. Typing narrows it: every word somewhere in
     the name (or another name of the note), in any order; the name itself
     first, then names that start so. With nothing typed, the notes opened
     last come first. Enter opens the note (over what is open, as a linked
     note does), Ctrl+Enter opens it as a page on its notes page; a name no
     note has is offered as a new note.
       Keys: Ctrl+O where the notes have the keys (a notes page: its board,
       a note being written, a note as a page; File control's Notes and the
       Notes pane; a note open over anything), which the browser's own
       Ctrl+O (open a file) never sees there. Elsewhere Ctrl+O opens a
       notebook (app.js). Alt+Shift+O, anywhere, as Alt+Shift+N is a quick
       note. Go to note is on the notes ribbon, in the Links group. */
  /* the notes to go to, in order, for what is typed: [{page, note, s,
     as}] -- `as` the other name it was found by. `recent`: ids of the
     notes opened last, the last first; `here`: the notes page on screen,
     whose notes come before the other pages' that are as good; then, for
     what is typed, the shorter name (the closer); then the last edited.
     Pure but for jnName. */
  function jnGotoRank(list,q,recent,here){
    q=String(q||'').replace(/\s+/g,' ').trim().toLowerCase();
    var ws=q?q.split(' '):[],rec={};
    (recent||[]).forEach(function(id,i){if(!(id in rec)) rec[id]=i;});
    var out=[];
    (list||[]).forEach(function(g,i){
      var n=g.note,names=[jnName(n)].concat(Array.isArray(n.aliases)?n.aliases:[]);
      var best=null;
      names.forEach(function(nm,k){
        var v=String(nm||'').toLowerCase(),s;
        if(!q) s=k?null:3;
        else if(v===q) s=0;
        else if(v.indexOf(q)===0) s=1;
        else if(ws.every(function(w){return v.indexOf(w)>=0;})) s=2;
        else s=null;
        if(s===null) return;
        if(!best||s<best.s) best={s:s,as:k?String(nm):'',len:v.length};
      });
      if(!best) return;
      out.push({page:g.page,note:n,s:best.s,as:best.as,i:i,
        r:n.id in rec?rec[n.id]:1e9,h:here&&g.page===here?0:1,
        len:q?best.len:0});
    });
    out.sort(function(a,b){
      return a.s-b.s||a.r-b.r||a.h-b.h||a.len-b.len
        ||(b.note.at||0)-(a.note.at||0)||a.i-b.i;});
    return out;
  }
  /* the notes opened last (this browser's), the last first */
  function jnRecent(){
    try{
      var l=JSON.parse(jnPref('recent','[]'));
      return Array.isArray(l)?l.filter(jnIdOk).slice(0,40):[];
    }catch(e){return [];}
  }
  function jnRecentAdd(id){
    if(!jnIdOk(id)) return;
    var l=jnRecent().filter(function(x){return x!==id;});
    l.unshift(id);
    jnPrefSet('recent',JSON.stringify(l.slice(0,40)));
  }
  /* every note there is to go to: the project's notes pages' (a page in
     no project: every notes page), none in the bin, no template */
  function jnGotoList(){
    var here=(pres&&!deckEl.hidden&&isNotesPage())?pres.name:'';
    return jnLinkable(here).filter(function(g){return !g.note.tpl;});
  }
  /* where the notes have the keys: Ctrl+O is Go to note there */
  function jnGotoHere(e){
    var t=e.target;
    if(t&&t.closest&&t.closest('.jn-modal,.jn')) return true;
    return !!(pres&&!deckEl.hidden&&isNotesPage()&&jnPageB);
  }
  var jnGotoNow=null;
  function jnGoto(q0){
    if(jnGotoNow){jnGotoNow.focus();return jnGotoNow;}
    /* (a folded ribbon group's pop-up shuts as the box opens) */
    var gb=document.getElementById('jn-goto');
    if(gb&&typeof jnFoldShut==='function') jnFoldShut(gb);
    var back=document.activeElement,from=jnOpenNow&&jnOpenNow.el
      &&jnOpenNow.el.__jnAt?jnOpenNow.el.__jnAt:null;
    var sh=jnEl('div','jn-modal jn-goto');
    sh.setAttribute('role','dialog');sh.setAttribute('aria-modal','true');
    sh.setAttribute('aria-label','Go to a note');
    var box=jnEl('div','jn-goto-box');
    var qw=jnEl('label','jn-goto-q');qw.innerHTML=bic('find');
    var q=jnEl('input');q.type='text';q.spellcheck=false;q.autocomplete='off';
    q.placeholder='Go to a note: type its name';
    q.setAttribute('aria-label','The note to go to');
    q.setAttribute('role','combobox');q.setAttribute('aria-expanded','true');
    q.setAttribute('aria-controls','jn-goto-list');
    qw.appendChild(q);box.appendChild(qw);
    var list=jnEl('div','jn-goto-list');list.id='jn-goto-list';
    list.setAttribute('role','listbox');list.setAttribute('aria-label','Notes');
    box.appendChild(list);
    var foot=jnEl('div','jn-goto-foot',
      'Enter opens the note, Ctrl+Enter opens it as a page, Esc closes');
    box.appendChild(foot);
    sh.appendChild(box);
    var all=jnGotoList(),rows=[],at=0,
      here=(pres&&!deckEl.hidden&&isNotesPage())?pres.name:'';
    if(q0) q.value=q0;
    function draw(){
      var v=q.value.replace(/\s+/g,' ').trim(),hits=jnGotoRank(all,v,jnRecent(),
        here);
      list.innerHTML='';rows=[];
      var exact=hits.some(function(h){return h.s===0;});
      if(!v&&hits.length){
        var rh=jnRecent().length?'Opened last, then the rest':'Every note';
        list.appendChild(jnEl('div','jn-goto-h',rh));
      }
      hits.slice(0,60).forEach(function(h){
        var r=jnEl('button','jn-goto-row');r.type='button';
        r.setAttribute('role','option');
        var t=typeof jnTypeOf==='function'?jnTypeOf(h.page,h.note.type):null;
        var ic=t?(t.ic||'notes'):h.note.day?'today':h.note.items?'checklist'
          :'notes';
        r.innerHTML=bic(ic);r.dataset.ic=ic;
        var w=jnEl('span','jn-goto-w');
        w.appendChild(jnEl('span','jn-goto-n',jnName(h.note)));
        if(h.as) w.appendChild(jnEl('span','jn-goto-as','also “'+h.as+'”'));
        if((h.note.labels||[]).length)
          w.appendChild(jnEl('span','jn-goto-l',h.note.labels.join(', ')));
        r.appendChild(w);
        r.appendChild(jnEl('span','jn-goto-p',jnPageName(h.page)));
        r.title='Open “'+jnName(h.note)+'” (Ctrl+click opens it as a page)';
        r.addEventListener('mousedown',function(e){e.preventDefault();});
        r.addEventListener('click',function(e){
          e.stopPropagation();go(h,e.ctrlKey||e.metaKey);});
        list.appendChild(r);rows.push({el:r,h:h});
      });
      /* a name no note has: a new note of it */
      if(v&&!exact){
        var mk=jnEl('button','jn-goto-row jn-goto-make');mk.type='button';
        mk.setAttribute('role','option');
        mk.innerHTML=bic('plus');
        mk.appendChild(jnEl('span','jn-goto-w',
          'Make the note “'+v.slice(0,120)+'”'));
        mk.addEventListener('mousedown',function(e){e.preventDefault();});
        mk.addEventListener('click',function(e){
          e.stopPropagation();make(v,e.ctrlKey||e.metaKey);});
        list.appendChild(mk);rows.push({el:mk,make:v});
      }
      if(!rows.length) list.appendChild(jnEl('p','jn-none-s',
        'No notes in this project yet'));
      at=0;pick(0);
    }
    function pick(i){
      if(!rows.length) return;
      at=(i+rows.length)%rows.length;
      rows.forEach(function(x,k){
        x.el.classList.toggle('on',k===at);
        x.el.setAttribute('aria-selected',String(k===at));
      });
      q.setAttribute('aria-activedescendant','');
      try{rows[at].el.scrollIntoView({block:'nearest'});}catch(e){}
    }
    function close(){
      if(jnGotoNow!==me) return;
      jnGotoNow=null;
      document.removeEventListener('mousedown',pressed,true);
      sh.remove();
    }
    function shut(){
      close();
      if(back&&back.isConnected) try{back.focus({preventScroll:true});}catch(e){}
    }
    function go(h,asPage){
      close();
      jnRecentAdd(h.note.id);
      if(asPage&&!h.note.items){jnPageOpen(h.page,h.note.id);return;}
      /* over what is open; from the reader, on its notes page */
      if(deckEl.hidden){
        jnOpenPage(h.page);
        setTimeout(function(){jnOpenFrom(h.page,h.note.id,[]);},500);
        return;
      }
      jnOpenFrom(h.page,h.note.id,from&&from.id!==h.note.id?[from]:[]);
    }
    function make(v,asPage){
      var Q=typeof jnQuickPages==='function'?jnQuickPages():{first:''};
      var page=Q.first||(Q.make&&Q.make())||'';
      if(!page){toast('There is no notes page to keep the note in');return;}
      var id=jnLinkNew(page,v);
      if(!id) return;
      var g=jnFind(id,page);
      if(g) go({page:g.page,note:g.note},asPage);
    }
    q.addEventListener('input',draw);
    sh.addEventListener('keydown',function(e){
      e.stopPropagation();
      var k=e.key;
      if(k==='Escape'){e.preventDefault();shut();}
      else if(k==='ArrowDown'||k==='ArrowUp'){
        e.preventDefault();pick(at+(k==='ArrowDown'?1:-1));}
      else if(k==='PageDown'||k==='PageUp'){
        e.preventDefault();pick(Math.max(0,Math.min(rows.length-1,
          at+(k==='PageDown'?8:-8))));}
      else if(k==='Enter'){
        e.preventDefault();
        var x=rows[at];if(!x) return;
        if(x.make) make(x.make,e.ctrlKey||e.metaKey);
        else go(x.h,e.ctrlKey||e.metaKey);
      }
      else if(k==='Tab'){e.preventDefault();q.focus();}
    });
    sh.addEventListener('click',function(e){e.stopPropagation();});
    function pressed(e){
      if(!box.contains(e.target)) shut();
    }
    var me={el:sh,close:shut,focus:function(){try{q.focus();q.select();}catch(e){}}};
    jnGotoNow=me;
    (deckEl&&!deckEl.hidden?deckEl:document.body).appendChild(sh);
    draw();
    setTimeout(function(){
      document.addEventListener('mousedown',pressed,true);},0);
    me.focus();
    return me;
  }
  /* Ctrl+O where the notes have the keys, Alt+Shift+O anywhere, and Go
     to note on the ribbon (59c jnBoot) */
  function jnGotoBoot(){
    document.addEventListener('keydown',function(e){
      var ctrl=e.ctrlKey||e.metaKey,o=e.code==='KeyO'
        ||String(e.key).toLowerCase()==='o';
      if(!o) return;
      var alt=e.altKey&&e.shiftKey&&!ctrl;
      if(!alt&&!(ctrl&&!e.altKey&&!e.shiftKey&&jnGotoHere(e))) return;
      var b=document.body.classList;
      if(b.contains('doc-presenting')||b.contains('picking')) return;
      var ask=$('#ask-dlg');
      if(ask&&!ask.hidden) return;
      e.preventDefault();e.stopPropagation();
      if(jnOpenNow&&!jnOpenNow.el.isConnected) jnOpenNow=null;
      jnGoto();
    },true);
    var b=document.getElementById('jn-goto');
    if(b) b.addEventListener('click',function(e){
      e.stopPropagation();setTimeout(function(){jnGoto();},0);});
    if(window.SemApp) window.SemApp.notesGoto=function(q){return !!jnGoto(q);};
  }
