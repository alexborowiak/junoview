/* 59l-notes-views.js: saved views of a notes page.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Saved views ----
     A board, table, list or grid as it is set (its type, columns, rows,
     filters and order), kept by a name, listed by Home's Views ▾, opened
     with one press, renamed and deleted. Kept on the page.
       On the page: `nviews` [{id, name, view, sort, group, board, rows, dt,
         f, tbl}]: `view` grid, list, board, dates, table or graph; Dates'
         `dt` {mode, by, to, zoom}; `sort` the order (My order left out);
         `group` 'type'; a board's `board` (its columns, as
         jnPref('board')) and `rows`; `f` what is shown (`view`, the place:
         arch, label, type, due, days, tpl; `label`, `ntype`, and the
         filters `tag`, `type`, `color`, `q`); a table's `tbl` {by, dir, by2,
         dir2, f} and its layout {show, w, grp} (59h jnTblLayNorm).
         jnViewsNorm; notes_page.py note_views is the same. Changed by the
         `views` op (59 jnOp), one step of Ctrl+Z.
       Entry points: Home > Filter > Views ▾, a press opening one, a
         right-click offering Open, Rename, Update to what is shown and
         Delete; View > Saved views (Save view, Edit views). */
  function jnViewKinds(){
    return [['grid','grid','Grid'],['list','menu','List'],['gallery','image','Gallery'],
      ['board','kanban','Board'],
      ['dates','calendar','Dates'],['table','table','Table'],['graph','graph','Graph']];
  }
  /* the icon of Home's View group, and of the button it folds into: the
     view on now */
  function jnViewIcon(){
    var on=$('#jn-views [data-view][aria-pressed="true"]'),
      g=on&&on.closest('.rbn-jnview');
    if(!g) return;
    var k=(jnViewKinds().filter(function(x){
      return x[0]===on.dataset.view;})[0]||[])[1];
    if(!k||g.getAttribute('data-fold-ic')===k) return;
    g.setAttribute('data-fold-ic',k);
    var ic=$('.rbn-foldbtn>.bic',g);
    if(ic) ic.outerHTML=bic(k);
  }
  /* Saved views, checked: forty, each only what a view may keep. Pure. */
  function jnViewsNorm(list){
    var seen={},kinds=jnViewKinds().map(function(k){return k[0];});
    return (Array.isArray(list)?list:[]).filter(function(v){
      return v&&typeof v==='object'&&!Array.isArray(v)&&jnIdOk(v.id)
        &&!seen[v.id]&&(seen[v.id]=1);
    }).slice(0,40).map(function(v){
      var o={id:v.id,name:jnLabelOf(v.name)||'View',
        view:kinds.indexOf(v.view)>=0?v.view:'grid'};
      if(['edited','made','title','due'].indexOf(v.sort)>=0) o.sort=v.sort;
      if(v.group==='type') o.group='type';
      if(typeof v.board==='string'
         &&/^(color|type|f:[A-Za-z0-9_-]{1,40}:[A-Za-z0-9_-]{1,40})$/.test(v.board))
        o.board=v.board;
      if(jnIdOk(v.rows)) o.rows=v.rows;
      /* Dates' month or timeline, its date, its To and its zoom */
      var dt=v.dt&&typeof v.dt==='object'&&!Array.isArray(v.dt)?v.dt:null;
      if(dt){
        var od={};
        if(dt.mode==='timeline') od.mode='timeline';
        if(typeof dt.by==='string'
           &&/^(due|day|made|f:[A-Za-z0-9_-]{1,40}:[A-Za-z0-9_-]{1,40})$/.test(dt.by))
          od.by=dt.by;
        if(jnIdOk(dt.to)||dt.to==='-') od.to=dt.to;
        if(dt.zoom==='day'||dt.zoom==='month') od.zoom=dt.zoom;
        if(Object.keys(od).length) o.dt=od;
      }
      var f=v.f&&typeof v.f==='object'&&!Array.isArray(v.f)?v.f:{},of={};
      if(['arch','label','type','due','days','tpl'].indexOf(f.view)>=0) of.view=f.view;
      ['label','tag'].forEach(function(k){
        var x=typeof f[k]==='string'?jnLabelOf(f[k]):'';
        if(x) of[k]=x;
      });
      if(jnIdOk(f.ntype)) of.ntype=f.ntype;
      if(['list','pic','link','due','day'].indexOf(f.type)>=0) of.type=f.type;
      if(f.color==='none'||(typeof f.color==='string'&&f.color
         &&jnColor(f.color)[0]===f.color)) of.color=f.color;
      if(typeof f.q==='string'&&f.q.trim()) of.q=f.q.slice(0,200);
      if(Object.keys(of).length) o.f=of;
      var t=v.tbl;
      if(t&&typeof t==='object'&&!Array.isArray(t)){
        var ot={};
        if(jnIdOk(t.by)) ot.by=t.by;
        if(t.dir===-1) ot.dir=-1;
        if(ot.by&&jnIdOk(t.by2)&&t.by2!==t.by){
          ot.by2=t.by2;if(t.dir2===-1) ot.dir2=-1;}
        if(t.f&&typeof t.f==='object'&&!Array.isArray(t.f)){
          var tf={},n=0;
          Object.keys(t.f).forEach(function(k){
            var x=t.f[k];
            if(n<30&&jnIdOk(k)&&typeof x==='string'&&x.trim()){
              tf[k]=x.slice(0,100);n++;}
          });
          if(n) ot.f=tf;
        }
        /* and how it is laid out: its columns, their widths, its groups */
        var lay=jnTblLayNorm(t);
        if(lay) Object.assign(ot,lay);
        if(Object.keys(ot).length) o.tbl=ot;
      }
      return o;
    });
  }
  function jnViewsOf(page){
    var d=page?jnDeckOf(page):null;
    return jnViewsNorm(d&&d.nviews);
  }
  /* what board B shows now, as a view keeps it (no id or name) */
  function jnViewNow(B){
    var graph=typeof jnGraphOnFor==='function'&&jnGraphOnFor(B);
    var v={id:'now',name:'now',view:graph?'graph':(B.vShown||jnPref('view','grid')),
      sort:jnPref('sort','mine'),group:jnPref('group','')},st=B.st,f={};
    if(v.view==='board'){v.board=jnPref('board','');v.rows=jnPref('board-rows','');}
    if(v.view==='dates') v.dt={mode:jnPref('dates-mode','month'),
      by:jnPref('dates-by',''),to:jnPref('dates-to',''),zoom:jnPref('dates-zoom','week')};
    if(st.view&&st.view!=='notes') f.view=st.view;
    var tt=v.view==='table'?jnBoardType(B,(B.o.pages()||[])[0]||''):null;
    ['label','ntype','tag','type','color','q'].forEach(function(k){
      if(st[k]) f[k]=st[k];});
    if(tt) f.ntype=tt.id;            /* (a table's type, filter or none) */
    v.f=f;
    var t=tt&&B.tbl?B.tbl[tt.id]:null;
    if(t) v.tbl={by:t.by,dir:t.dir,by2:t.by2,dir2:t.dir2,f:t.f,show:t.show,w:t.w,
      grp:t.grp};
    var o=jnViewsNorm([v])[0];
    delete o.id;delete o.name;
    return o;
  }
  /* A saved view of one type or label may be kept as a place (`view`
     'type' or 'label'); on the page both are filters over Notes. */
  function jnViewFlat(f){
    var o={};
    Object.keys(f||{}).forEach(function(k){o[k]=f[k];});
    if(o.view==='type') delete o.view;
    if(o.view==='label'&&!o.tag){o.tag=o.label;delete o.label;delete o.view;}
    return o;
  }
  /* whether view v is what is shown: the same but for its id and name */
  function jnViewSame(v,now){
    var a=jnViewsNorm([v])[0];
    if(!a||!now) return false;
    delete a.id;delete a.name;
    function flat(x){
      return JSON.stringify(jnViewsNorm([Object.assign({id:'x',name:'x'},x,
        {f:jnViewFlat(x.f)})])[0]);
    }
    return flat(a)===flat(now);
  }
  /* a name for what is shown: "Task board", "Book table", "Notes, Work" */
  function jnViewName(v,page){
    var f=v.f||{},t=f.ntype&&f.ntype!=='note'?jnTypeOf(page,f.ntype):null;
    var word={grid:'notes',list:'list',gallery:'gallery',board:'board',table:'table',
      graph:'graph',dates:(v.dt||{}).mode==='timeline'?'timeline':'dates'}[v.view]
      ||'notes';
    var w=t?t.name+' '+word:word.charAt(0).toUpperCase()+word.slice(1);
    if(f.view==='arch') w+=', archived';
    else if(f.view==='due') w+=', reminders';
    else if(f.view==='days') w+=', daily notes';
    var l=f.label||f.tag;
    if(l) w+=', '+l;
    if(f.color) w+=', '+(f.color==='none'?'no colour':jnColor(f.color)[1].toLowerCase());
    if(f.q) w+=', “'+f.q+'”';
    return jnLabelOf(w);
  }
  /* a view opened on board B: its view, order, grouping, columns and rows
     (the board's own), held over the person's own until it is left (59b
     jnOver), what is shown and a table's order and filters, and its layout,
     which the page then keeps as the table's (quietly: opening a view is
     not an edit) */
  function jnViewOpen(B,v,page){
    if(!B||!v) return;
    B.overDrop();
    var ov={sort:v.sort||'mine',group:v.group||''},dt=v.dt||{};
    ov['graph-'+B.o.kind]=v.view==='graph'?'on':'';
    ov.view=v.view==='graph'?jnPref('view','grid'):v.view;
    if(v.view==='board'){ov.board=v.board||'';ov['board-rows']=v.rows||'';}
    if(v.view==='dates'){
      ov['dates-mode']=dt.mode||'month';ov['dates-by']=dt.by||'';
      ov['dates-to']=dt.to||'';ov['dates-zoom']=dt.zoom||'week';
    }
    var f=v.f||{};
    if(v.tbl&&f.ntype){
      B.tbl=B.tbl||{};
      var ts=B.tbl[f.ntype]={by:v.tbl.by||'',dir:v.tbl.dir===-1?-1:1,
        by2:v.tbl.by2||'',dir2:v.tbl.dir2===-1?-1:1,
        f:Object.assign({},v.tbl.f||{})};
      var lay={show:v.tbl.show||{},w:v.tbl.w||{},grp:v.tbl.grp||''};
      if(page&&!jnRo(page)) jnDo(page,[{k:'tbl',type:f.ntype,lay:lay}],true);
      else{ts.show=deep(lay.show);ts.w=deep(lay.w);ts.grp=lay.grp;ts.own=1;}
    }
    if(v.view==='table'&&f.ntype){     /* (the table's type, not a filter) */
      B.ttype=f.ntype;f=Object.assign({},f);delete f.ntype;}
    B.over=jnOver=ov;
    if(v.view==='graph') B.graphFit=true;
    B.apply(f);
    jnBoardsDraw();
  }
  function jnViewsPut(page,list){
    return jnDo(page,[{k:'views',list:list}]);
  }
  /* Save view: what is shown, by a name */
  function jnViewSave(B,page){
    if(!B||!page||jnRo(page)) return;
    var v=jnViewNow(B),l=jnViewsOf(page);
    var same=l.filter(function(x){return jnViewSame(x,v);})[0];
    askText({title:'Save view',label:'Name',
      what:same?'The view “'+same.name+'” is the same as this.'
        :'Saves the layout, filters and order shown now ('+jnViewSay(v)
        +') under Saved views.',
      value:jnViewName(v,page),ok:'Save view',okIc:'bookmark'},function(t){
      var name=jnLabelOf(t||'');
      if(!name) return;
      v.id=jnPropId();v.name=name;
      jnViewsPut(page,jnViewsOf(page).concat([v]));
      toast('Saved the view “'+name+'”, on Home under Saved views');
    });
  }
  /* what a view shows, in words, for the question that keeps it */
  function jnViewSay(v){
    var k=jnViewKinds().filter(function(x){return x[0]===v.view;})[0];
    var f=v.f||{},bits=[(k?k[2]:'Grid')];
    bits[0]=bits[0].toLowerCase();
    if(f.ntype) bits.push('one type');
    if(f.label||f.tag) bits.push('labelled '+(f.label||f.tag));
    if(f.type||f.color||f.q) bits.push('filtered');
    if(v.sort&&v.sort!=='mine') bits.push('sorted by '+jnSortWords(v.sort)
      .toLowerCase());
    return bits.join(', ');
  }
  function jnViewRename(page,id,cb){
    var v=jnViewsOf(page).filter(function(x){return x.id===id;})[0];
    if(!v) return;
    askText({title:'Rename the view',label:'Name',value:v.name,
      ok:'Rename'},function(t){
      var name=jnLabelOf(t||'');
      if(!name||name===v.name) return;
      jnViewsPut(page,jnViewsOf(page).map(function(x){
        if(x.id===id) x.name=name;
        return x;}));
      if(cb) cb();
    });
  }
  function jnViewUpdate(B,page,id){
    var now=jnViewNow(B);
    jnViewsPut(page,jnViewsOf(page).map(function(x){
      return x.id===id?Object.assign({id:x.id,name:x.name},now):x;}));
  }
  function jnViewDel(page,id){
    jnViewsPut(page,jnViewsOf(page).filter(function(x){return x.id!==id;}));
  }
  /* a view's own menu (a right-click on its row in Saved views) */
  function jnViewMenu(btn,B,page,v,ev){
    var m=jnMenu('jn-viewmenu2');
    menuHead(m,v.name);
    pjtMenuRow(m,bic('open'),'Open',function(){jnViewOpen(B,v,page);});
    if(!jnRo(page)){
      pjtMenuRow(m,bic('text'),'Rename',function(){jnViewRename(page,v.id);});
      pjtMenuRow(m,bic('reload'),'Update to what is shown',function(){
        jnViewUpdate(B,page,v.id);},'Save the current layout, order and filters to '
          +'this view');
      pjtMenuRow(m,bic('trash'),'Delete',function(){jnViewDel(page,v.id);},
        'Delete the view; the notes stay','warn');
    }
    jnMenuAt(btn,m,ev);
  }
  /* Home's Saved views ▾: the page's saved views, the one shown ticked, then
     Save view and Edit views */
  function jnViewsMenu(btn,B,page){
    if(!B||!page) return;
    var m=jnMenu('jn-viewsmenu'),l=jnViewsOf(page),now=jnViewNow(B);
    if(l.length) menuHead(m,'Saved views');
    l.forEach(function(v){
      var k=jnViewKinds().filter(function(x){return x[0]===v.view;})[0];
      var r=pjtMenuRow(m,bic(k?k[1]:'grid'),v.name,function(){
        jnFoldShut(btn);jnViewOpen(B,v,page);},'Open this view: '+jnViewSay(v));
      r.dataset.view=v.id;
      if(jnViewSame(v,now)){
        r.classList.add('on');r.setAttribute('aria-current','true');}
      r.addEventListener('contextmenu',function(e){
        e.preventDefault();e.stopPropagation();
        jnViewMenu(btn,B,page,v,e);});
    });
    if(l.length) menuHead(m,'');
    if(!jnRo(page)) pjtMenuRow(m,bic('bookmark'),'Save view',function(){
      jnFoldShut(btn);jnViewSave(B,page);},'Keep this layout, filters and '
        +'order by a name');
    if(l.length) pjtMenuRow(m,bic('settings'),'Edit views',function(){
      jnFoldShut(btn);jnEditViews(B,page);},'Rename, update and delete the '
        +'saved views');
    jnMenuAt(btn,m);
  }
  /* Edit views: each by its name (renamed where it stands), Open, Update to
     what is shown, Delete; and Save view */
  function jnEditViews(B,page){
    if(!page||!B) return;
    var ro=jnRo(page);
    var sh=jnEl('div','jn-modal');
    sh.setAttribute('role','dialog');sh.setAttribute('aria-modal','true');
    sh.setAttribute('aria-label','Edit views');
    var box=jnEl('div','jn-labs jn-views');
    box.appendChild(jnEl('h3','jn-labs-h','Edit views'));
    var add=jnEl('div','jn-labs-row jn-labs-add');
    var ai=jnEl('input');ai.type='text';
    /* the name it would get, written in the box as words that can be
       typed over, not grey words that read as typed */
    ai.value=jnViewName(jnViewNow(B),page);
    ai.addEventListener('focus',function(){try{ai.select();}catch(e){}});
    ai.setAttribute('aria-label','Name of the new view');
    function create(){
      var name=jnLabelOf(ai.value);
      if(!name) return;
      var v=jnViewNow(B);v.id=jnPropId();v.name=name;
      jnViewsPut(page,jnViewsOf(page).concat([v]));
      ai.value='';draw();
    }
    ai.addEventListener('keydown',function(e){
      if(e.key==='Enter'){e.preventDefault();create();}});
    if(!ro){
      add.appendChild(ai);
      add.appendChild(jnBtn(bic('bookmark'),'Save view',
        'Save the current layout, filters and order as a '
          +'view',create,'jn-views-save'));
      box.appendChild(add);
    }
    var list=jnEl('div','jn-labs-list');box.appendChild(list);
    function draw(){
      list.innerHTML='';
      var now=jnViewNow(B);
      jnViewsOf(page).forEach(function(v){
        var r=jnEl('div','jn-labs-row jn-views-row');
        r.dataset.view=v.id;
        var k=jnViewKinds().filter(function(x){return x[0]===v.view;})[0];
        var ic=jnEl('span','jn-views-ic');ic.innerHTML=bic(k?k[1]:'grid');
        r.appendChild(ic);
        var i=jnEl('input');i.type='text';i.value=i.dataset.was=v.name;
        i.disabled=ro;
        i.setAttribute('aria-label','Rename the view “'+v.name+'”');
        i.title='Type a new name for this view';
        i.addEventListener('change',function(){
          var name=jnLabelOf(i.value);
          if(!name||name===v.name){i.value=v.name;return;}
          jnViewsPut(page,jnViewsOf(page).map(function(x){
            if(x.id===v.id) x.name=name;
            return x;}));
          draw();
        });
        i.addEventListener('keydown',function(e){
          if(e.key!=='Enter') return;
          e.preventDefault();
          var name=jnLabelOf(i.value)||v.name;
          i.blur();jnKeysIn(sh,name);
        });
        r.appendChild(i);
        r.appendChild(jnBtn(bic('open'),'Open','Show the notes as “'+v.name+'” shows '
          +'them',function(){jnViewOpen(B,v,page);shut();},'jn-views-open'));
        if(!ro){
          var up=jnBtn(bic('reload'),'Update','“'+v.name+'” keeps what is shown now',
            function(){jnViewUpdate(B,page,v.id);draw();jnKeysIn(sh);},
            'jn-views-up');
          up.disabled=jnViewSame(v,now);
          if(up.disabled) up.title='“'+v.name+'” is up to date';
          r.appendChild(up);
          r.appendChild(jnBtn(bic('trash'),'Delete','Delete the view “'+v.name
            +'”. The notes stay as they are',function(){
              jnViewDel(page,v.id);draw();jnKeysIn(sh);},'jn-views-del'));
        }
        list.appendChild(r);
      });
      if(!list.firstChild) list.appendChild(jnEl('p','jn-none-s','No views yet.'));
    }
    var foot=jnEl('div','jn-dr-foot');
    foot.appendChild(jnEl('span','jn-spring'));
    foot.appendChild(jnBtn(bic('tick'),'Done','Close (Esc)',shut));
    box.appendChild(foot);
    function shut(){if(sh.parentNode) sh.parentNode.removeChild(sh);jnBoardsDraw();}
    sh.addEventListener('keydown',function(e){
      e.stopPropagation();
      if(jnNameBack(e)) return;
      if(e.key==='Escape'){e.preventDefault();shut();}});
    sh.addEventListener('mousedown',function(e){if(e.target===sh) shut();});
    sh.addEventListener('click',function(e){e.stopPropagation();});
    sh.appendChild(box);deckEl.appendChild(sh);
    draw();
    if(ro) jnKeysIn(sh); else try{ai.focus();}catch(e){}
  }
