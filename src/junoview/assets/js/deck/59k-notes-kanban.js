/* 59k-notes-kanban.js: the notes as a board of columns.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- The notes in columns ----
     Board, beside Grid, List and Table on a notes page: the notes in
     columns, one for each choice of a field (a task's Status, a project's,
     an idea's Stage), for each colour, or for each type. A note dragged to
     another column takes that column's value, and, in My order, the place
     it was dropped at: one undo step. Alt+Left and Alt+Right move the note
     the keys are on a column along, Alt+Up and Alt+Down a row. New on a
     column's head begins a note with that column's value.
       Rows, as a Jira board's swimlanes: with a field's columns, another
         of the type's choice fields or its link to a note (a task's
         Assignee) down the side, jnPref('board-rows'), a field's id; a
         note dropped in a row takes its value too.
       A column's own settings, from its head's menu, kept on the page
         (`nboard` {columns' key: {a column's value: {max, fold, by, old}}},
         jnBoardNorm; notes_page.py note_board is the same): `max` how many
         notes it should hold, its head saying "3 of 4" and marked when it
         holds more, as a Jira column's limit; `fold` the column folded to
         its name; `by` its own order (edited, made, title, or p:<field>: a
         date soonest first, a number largest first, a choice its last
         choice first), in which a note dropped keeps no place of its own;
         `old` the notes not changed for two weeks put away under a line
         that shows them (a Done column's).
       Which columns: jnPref('board'): 'color', 'type' or
         'f:<type>:<field>'. With none chosen, or one that is gone: the
         first choice field of the type the board shows, else of the first
         type a shown note is of, else the colours. A field's columns hold
         that type's notes only. */
  /* A page's columns, checked: forty boards, sixty columns each, and of a
     column only what it may keep. Pure; null when nothing is. */
  function jnBoardNorm(b){
    if(!b||typeof b!=='object'||Array.isArray(b)) return null;
    var out={},nb=0;
    Object.keys(b).forEach(function(k){
      var cols=b[k];
      if(nb>=40||!k||k.length>120||!cols||typeof cols!=='object'
         ||Array.isArray(cols)) return;
      var oc={},nc=0;
      Object.keys(cols).forEach(function(v){
        var c=cols[v],o={};
        if(nc>=60||v.length>60||!c||typeof c!=='object'||Array.isArray(c)) return;
        if(typeof c.max==='number'&&isFinite(c.max)&&c.max>=1)
          o.max=Math.min(999,Math.floor(c.max));
        if(c.fold) o.fold=1;
        if(c.old) o.old=1;
        if(typeof c.by==='string'
           &&/^(edited|made|title|p:[A-Za-z0-9_-]{1,40})$/.test(c.by)) o.by=c.by;
        if(Object.keys(o).length){oc[v]=o;nc++;}
      });
      if(nc){out[k]=oc;nb++;}
    });
    return nb?out:null;
  }
  /* what the page keeps of the columns of `key` */
  function jnKbCfg(page,key){
    var d=page?jnDeckOf(page):null,nb=d&&d.nboard;
    return (nb&&nb[key])||{};
  }
  /* the orders a column may have: [value, words] */
  function jnKbOrders(by){
    var out=[['','Custom order'],['edited','Last edited'],['made','Newest first'],
      ['title','Title, A to Z']];
    (by.type?by.type.props:[]).forEach(function(p){
      if(by.prop&&p.id===by.prop.id) return;
      if(p.k==='date') out.push(['p:'+p.id,p.name+', soonest first']);
      else if(p.k==='num') out.push(['p:'+p.id,p.name+', largest first']);
      else if(p.k==='choice'&&(p.opts||[]).length)
        out.push(['p:'+p.id,p.name+', '+p.opts[p.opts.length-1]+' first']);
    });
    return out;
  }
  /* a column's notes in its own order, the ones with nothing to go by
     last, the pinned first. Pure. */
  function jnKbSort(items,ord,type){
    var l=items,key=null;
    if(ord==='edited') key=function(n){return -(n.at||0);};
    else if(ord==='made') key=function(n){return -(n.made||0);};
    else if(ord==='title') key=function(n){return jnName(n).toLowerCase();};
    else if(ord&&ord.indexOf('p:')===0){
      var p=(type?type.props:[]).filter(function(q){return 'p:'+q.id===ord;})[0];
      if(p) key=function(n){
        var v=(n.props||{})[p.id];
        if(v==null||v==='') return null;
        if(p.k==='choice'){var i=(p.opts||[]).indexOf(v);return i<0?null:-i;}
        if(p.k==='num') return typeof v==='number'?-v:null;
        return String(v).toLowerCase();
      };
    }
    if(key){
      l=l.map(function(x,i){return {x:x,i:i,k:key(x.note)};});
      l.sort(function(a,b){
        var ae=a.k==null,be=b.k==null;
        if(ae!==be) return ae?1:-1;
        if(a.k<b.k) return -1;
        if(a.k>b.k) return 1;
        return a.i-b.i;
      });
      l=l.map(function(r){return r.x;});
    }
    return l.filter(function(x){return x.note.pin;})
      .concat(l.filter(function(x){return !x.note.pin;}));
  }
  /* a note a column with `old` puts away: not changed for two weeks */
  function jnKbOld(n,now){
    return !n.pin&&(now||Date.now())-(n.at||n.made||0)>14*86400000;
  }
  function jnKbChoices(page){
    var out=[];
    jnTypesOf(page).forEach(function(t){
      t.props.forEach(function(p){
        if(p.k==='choice') out.push({key:'f:'+t.id+':'+p.id,type:t,prop:p,
          words:t.name+': '+p.name});
      });
    });
    return out;
  }
  /* what the columns are, from what is asked and what is there. Pure but
     for the page's types. */
  function jnKbBy(key,page,items,shownType){
    if(key==='color'||key==='type') return {key:key};
    var ch=jnKbChoices(page);
    if(shownType) ch=ch.filter(function(c){return c.type.id===shownType;});
    var hit=ch.filter(function(c){return c.key===key;})[0]
      ||ch.filter(function(c){return shownType||items.some(function(x){
        return x.note.type===c.type.id;});})[0]
      /* (design pass 5: a page with no notes yet starts as a task board) */
      ||(!items.length?ch.filter(function(c){return c.key==='f:task:status';})[0]:null);
    return hit?{key:hit.key,type:hit.type,prop:hit.prop}:{key:'color'};
  }
  /* the columns, each {v, words, color, items}, the items in the order
     given with the pinned first. Pure but for the page's types. */
  function jnKbCols(by,page,items){
    var cols=[],at={};
    function col(v,words,color){
      if(at[v]) return at[v];
      var c={v:v,words:words,color:color||'',items:[]};
      at[v]=c;cols.push(c);return c;
    }
    var mine=items;
    if(by.key==='color'){
      col('','No colour');
      jnColors().forEach(function(c){
        if(c[0]&&items.some(function(x){return x.note.color===c[0];}))
          col(c[0],c[1],c[0]);
      });
      items.forEach(function(x){
        (at[x.note.color||'']||col(x.note.color,jnColor(x.note.color)[1],
          x.note.color)).items.push(x);});
    } else if(by.key==='type'){
      col('','Note');
      jnTypesOf(page).forEach(function(t){col(t.id,t.name,t.color);});
      items.forEach(function(x){
        var v=x.note.type&&at[x.note.type]?x.note.type:'';
        at[v].items.push(x);});
    } else {
      mine=items.filter(function(x){return x.note.type===by.type.id;});
      var none=mine.filter(function(x){
        return !(x.note.props||{})[by.prop.id];});
      if(none.length) col('','No '+by.prop.name.toLowerCase());
      (by.prop.opts||[]).forEach(function(o){col(o,o);});
      mine.forEach(function(x){
        var v=String((x.note.props||{})[by.prop.id]||'');
        (at[v]||col(v,v)).items.push(x);});
      if(!cols.length) col('','No '+by.prop.name.toLowerCase());
    }
    cols.forEach(function(c){
      c.items=c.items.filter(function(x){return x.note.pin;})
        .concat(c.items.filter(function(x){return !x.note.pin;}));
    });
    return cols;
  }
  /* the fields that may be the rows, with a field's columns: the type's
     other choice fields and its links to one note */
  function jnKbRowFields(by){
    if(!by.type) return [];
    return by.type.props.filter(function(p){
      return p.id!==by.prop.id&&(p.k==='choice'||(p.k==='link'&&!p.many));});
  }
  function jnKbRowBy(key,by){
    return key?jnKbRowFields(by).filter(function(p){return p.id===key;})[0]||null
      :null;
  }
  /* the rows, each {v, words, items}: a choice field's choices in order,
     a link's notes as they come; the notes with none last. Pure but for
     what a link names. */
  function jnKbRows(rp,items,page){
    var rows=[],at={};
    function row(v,w){
      if(at[v]) return at[v];
      var r={v:v,words:w,items:[]};at[v]=r;rows.push(r);return r;
    }
    if(rp.k==='choice') (rp.opts||[]).forEach(function(o){row(o,o);});
    items.forEach(function(x){
      var v=(x.note.props||{})[rp.id];
      v=Array.isArray(v)?String(v[0]||''):String(v==null?'':v);
      if(v&&!at[v]){
        var g=rp.k==='link'?jnFind(v,page):null;
        row(v,rp.k==='link'?(g?jnName(g.note):'A note not here'):v);
      }
      (at[v]||row('',rp.k==='link'?'No '+rp.name.toLowerCase()
        :'No '+rp.name.toLowerCase())).items.push(x);
    });
    var none=at[''];
    if(none){rows.splice(rows.indexOf(none),1);rows.push(none);}
    return rows;
  }
  /* the change that puts note n in the column of value v and, with rows
     of the field rp, the row of value rv (either left as it is when
     undefined) */
  function jnKbSetOp(by,n,v,rp,rv){
    if(by.key==='color') return {k:'set',ids:[n.id],f:{color:v||null}};
    if(by.key==='type') return {k:'set',ids:[n.id],f:{type:v||null}};
    var pr=Object.assign({},n.props||{});
    function put(id,x){if(x) pr[id]=x; else delete pr[id];}
    if(v!==undefined) put(by.prop.id,v);
    if(rp&&rv!==undefined) put(rp.id,rv);
    return {k:'set',ids:[n.id],f:{props:Object.keys(pr).length?pr:null}};
  }
  /* what a new note in the column of value v (and the row rv) starts with */
  function jnKbSeed(by,v,rp,rv){
    if(by.key==='color') return v?{color:v}:{};
    if(by.key==='type') return v?{type:v}:{};
    var s={type:by.type.id},pr={};
    if(v) pr[by.prop.id]=v;
    if(rp&&rv) pr[rp.id]=rv;
    if(Object.keys(pr).length) s.props=pr;
    return s;
  }
  function jnKbSelect(cls,words,title,opts,val,fn){
    var lab=jnEl('label','jn-sort');
    lab.appendChild(jnEl('span','jn-sort-t',words));
    var sel=jnEl('select','rbn-sel '+cls);
    sel.setAttribute('aria-label',words);sel.title=title;
    opts.forEach(function(o){
      var op=jnEl('option','',o[1]);op.value=o[0];sel.appendChild(op);});
    sel.value=val;
    sel.addEventListener('change',function(){fn(sel.value);});
    sel.addEventListener('keydown',function(e){
      if(e.key!=='Tab'&&e.key!=='Escape') e.stopPropagation();});
    lab.appendChild(sel);
    return lab;
  }
  /* the board, drawn into the board's list (59b draw): `mine`, whether a
     note dropped keeps the place it is dropped at (My order) */
  function jnKanban(list,B,items,page,mine){
    var st=B.st,shownType=st.ntype&&st.ntype!=='note'?st.ntype:'';
    var by=jnKbBy(jnPref('board',''),page,items,shownType);
    var cols=jnKbCols(by,page,items),ro=jnRo(page);
    /* (design pass 27: how many columns, for the calendar beside them, 59g
       jnCalFits -- a collapsed one is narrow) */
    var kbWas=B.kbN,kbCfg=jnKbCfg(page,by.key);
    B.kbN=cols.filter(function(c){return !(kbCfg[c.v]||{}).fold;}).length||1;
    if(kbWas!==B.kbN&&B.cal) B.cal.draw();
    /* (design pass 60: over a board of a type's field, Take a note is a
       note of the type in the first column, and says so -- a plain note,
       which such a board does not show, went from sight as it was kept) */
    var c0=by.type?cols.filter(function(c){
      return !(kbCfg[c.v]||{}).fold;})[0]||cols[0]:null;
    B.kbTake=c0&&!ro?{seed:jnKbSeed(by,c0.v),words:c0.words}:null;
    var tin=B.host?B.host.querySelector('.jn-take-in'):null;
    if(tin) tin.textContent=jnTakeWords(B);
    var rp=jnKbRowBy(jnPref('board-rows',''),by);
    var wrap=jnEl('div','jn-kb');
    var top=jnEl('div','jn-kb-top');
    top.appendChild(jnKbSelect('jn-kb-by','Columns','What the columns are: a '
      +'field with choices, the colours, or the types',
      jnKbChoices(page).filter(function(c){
        return !shownType||c.type.id===shownType;}).map(function(c){
        return [c.key,c.words];}).concat([['color','Colour'],['type','Type']]),
      by.key,function(v){jnPrefSet('board',v);jnBoardsDraw();}));
    var rf=jnKbRowFields(by);
    if(rf.length) top.appendChild(jnKbSelect('jn-kb-rows','Rows','A row for '
      +'each choice of another field, or each note a link names (a task’s '
      +'Assignee), as swimlanes',[['','None']].concat(rf.map(function(p){
        return [p.id,p.name];})),rp?rp.id:'',function(v){
        jnPrefSet('board-rows',v);jnBoardsDraw();}));
    if(by.type){
      top.appendChild(jnEl('span','jn-kb-say','The notes of the type '
        +by.type.name));
      top.appendChild(jnEl('span','jn-spring'));
      if(!ro) top.appendChild(jnBtn(bic('settings'),'Edit '+by.type.name.toLowerCase(),
        'The fields of '+by.type.name+', and the choices of '+by.prop.name
          +' (its columns)',function(){jnTypesEdit(page,by.type.id);}));
    }
    wrap.appendChild(top);
    /* what a board is, while it holds no notes */
    if(!items.length) wrap.appendChild(jnEl('p','jn-kb-how','A board groups '
      +'notes into columns. Drag a note from one column to another to change '
      +'the note.'));
    var scroll=jnEl('div','jn-kb-scroll'),inn=jnEl('div','jn-kb-in');
    scroll.appendChild(inn);wrap.appendChild(scroll);
    /* the columns' heads, once over every row; a column's own settings */
    var cfg=jnKbCfg(page,by.key),now=Date.now();
    B.kbShow=B.kbShow||{};
    function own(c){return cfg[c.v]||{};}
    function set(c,f){
      if(ro) return;
      jnDo(page,[{k:'board',by:by.key,col:c.v,set:f}]);
    }
    var heads=jnEl('div','jn-kb-heads');
    cols.forEach(function(c){
      var o=own(c),n=c.items.length,over=!!o.max&&n>o.max;
      c.items=jnKbSort(c.items,o.by,by.type);
      var h=jnEl('div','jn-kb-head'+(o.fold?' is-fold':'')+(over?' is-over':''));
      h.dataset.v=c.v;
      var hb=jnEl('button','jn-kb-hb');hb.type='button';
      if(c.color){
        var sw=jnEl('span','jn-kb-sw');sw.style.setProperty('--jn',jnColor(c.color)[2]);
        hb.appendChild(sw);
      }
      hb.appendChild(jnEl('h2','jn-sec-t',c.words));
      hb.appendChild(jnEl('span','jn-sec-n',o.max?n+' of '+o.max:String(n)));
      if(!o.fold&&!ro) hb.appendChild(jnEl('span','jn-kb-car','▾'));
      var say=c.words+': '+n+(n===1?' note':' notes')
        +(o.max?(over?', over its limit of ':', its limit ')+o.max:'');
      hb.title=o.fold?say+'. Press to expand the column'
        :ro?say:say+'. The column\u2019s limit, order, and Collapse the column';
      hb.setAttribute('aria-label',hb.title);
      if(!ro) hb.setAttribute('aria-haspopup',o.fold?'false':'true');
      hb.addEventListener('click',function(e){
        e.stopPropagation();
        if(o.fold){set(c,{fold:null});return;}
        if(!ro) jnKbHeadMenu(hb,B,by,c,o,set);
      });
      hb.addEventListener('contextmenu',function(e){
        e.preventDefault();e.stopPropagation();
        if(!ro) jnKbHeadMenu(hb,B,by,c,o,set,e);
      });
      h.appendChild(hb);
      h.appendChild(jnEl('span','jn-spring'));
      if(!ro&&!o.fold) h.appendChild(jnBtn(bic('plus'),'New','A new note in “'
        +c.words+'”',function(){B.takeOpen('text',jnKbSeed(by,c.v));},'jn-kb-new'));
      heads.appendChild(h);
    });
    inn.appendChild(heads);
    var lanes=rp?jnKbRows(rp,[].concat.apply([],cols.map(function(c){
      return c.items;})),page):[{v:null,words:'',items:null}];
    lanes.forEach(function(r){
      var lane=jnEl('section','jn-kb-lane');
      if(r.v!==null){
        lane.dataset.r=r.v;
        var lh=jnEl('div','jn-kb-lane-h');
        lh.appendChild(jnEl('h3','jn-kb-lane-t',r.words));
        lh.appendChild(jnEl('span','jn-sec-n',String(r.items.length)));
        lane.appendChild(lh);
        lane.setAttribute('aria-label',rp.name+': '+r.words);
      }
      var row=jnEl('div','jn-kb-cols');
      cols.forEach(function(c){
        var o=own(c);
        var k=jnEl('div','jn-kb-col'+(o.fold?' is-fold':''));
        k.dataset.v=c.v;
        if(r.v!==null) k.dataset.r=r.v;
        /* (a column of its own order: a note dropped there keeps none) */
        if(o.by) k.dataset.own='1';
        var here=r.items?c.items.filter(function(x){
          return r.items.indexOf(x)>=0;}):c.items;
        k.setAttribute('role','group');
        k.setAttribute('aria-label',c.words+(r.v!==null?', '+r.words:'')+', '
          +here.length+(here.length===1?' note':' notes'));
        var l=jnEl('div','jn-kb-list');l.setAttribute('role','list');
        var sk=by.key+'\n'+c.v,away=[];
        if(o.old&&!B.kbShow[sk]){
          away=here.filter(function(x){return jnKbOld(x.note,now);});
          here=here.filter(function(x){return away.indexOf(x)<0;});
        }
        if(!o.fold) here.forEach(function(x){l.appendChild(jnKbCard(B,x,by,rp));});
        k.appendChild(l);
        if(!o.fold&&(away.length||(o.old&&B.kbShow[sk]))){
          var a=away.length;
          k.appendChild(jnBtn(bic(a?'eye':'collapse'),a?a+' not changed for two '
            +'weeks':'Put away the notes not changed for two weeks',
            a?'Show the notes of “'+c.words
            +'” not changed for two weeks':'Put away again the notes not '
            +'changed for two weeks',function(){
              B.kbShow[sk]=!B.kbShow[sk];B.drawSoon();},'jn-kb-old'));
        }
        row.appendChild(k);
      });
      lane.appendChild(row);
      inn.appendChild(lane);
    });
    list.appendChild(wrap);
    if(!ro) jnKbDrag(B,wrap,by,rp,mine);
  }
  /* A column's head menu: New, its limit, fold it, its order, and the
     notes not changed for two weeks */
  function jnKbHeadMenu(btn,B,by,c,o,set,ev){
    var m=jnMenu('jn-kbmenu');
    menuHead(m,c.words);
    pjtMenuRow(m,bic('plus'),'New note here',function(){
      B.takeOpen('text',jnKbSeed(by,c.v));},'A new note in “'+c.words+'”');
    pjtMenuRow(m,bic('hash'),o.max?'Limit: '+o.max:'Set a limit',function(){
      askText({title:'The limit of “'+c.words+'”',label:'How many notes the '
        +'column should hold, as a Jira column’s limit (empty for none)',
        value:o.max?String(o.max):'',ok:'Set the limit'},function(t){
        if(t==null) return;
        var x=parseInt(String(t).trim(),10);
        set(c,{max:x>=1?Math.min(999,x):null});
      });
    },'The column\u2019s head says how many notes the column holds of the limit, '
      +'and is marked when the column holds more');
    if(o.max) pjtMenuRow(m,bic('exit'),'No limit',function(){set(c,{max:null});});
    pjtMenuRow(m,bic('collapse'),'Collapse the column',function(){set(c,{fold:1});},
      'The column narrowed to its name; a press on the name expands the column');
    menuHead(m,'Order');
    jnKbOrders(by).forEach(function(r){
      var b=pjtMenuRow(m,'',r[1],function(){set(c,{by:r[0]||null});},
        r[0]?'The notes of “'+c.words+'” in this order; a note dropped in the '
          +'column goes to its place in this order':'The notes in the order you '
          +'drag the notes to');
      if((o.by||'')===r[0]){b.classList.add('on');b.setAttribute('aria-current','true');}
    });
    menuHead(m,'');
    var old=pjtMenuRow(m,bic('clock'),'Put away notes not changed for two weeks',
      function(){set(c,{old:o.old?null:1});},o.old?'Show every note of the column '
        +'again':'The notes not changed for two weeks behind a line at the foot '
        +'of the column, as a Done column keeps them');
    if(o.old){old.classList.add('on');old.setAttribute('aria-checked','true');}
    old.setAttribute('role','menuitemcheckbox');
    if(!o.old) old.setAttribute('aria-checked','false');
    jnMenuAt(btn,m,ev);
  }
  /* a card on the board: not its type, nor the fields its column and row
     say already, when the board is of a type's field */
  function jnKbCard(B,x,by,rp){
    var c=jnCard(B,x.page,x.note);
    if(!by.type) return c;
    $$('.jn-ctype,.jn-title-ic',c).forEach(function(e){e.parentNode.removeChild(e);});
    $$('.jn-cprop',c).forEach(function(e){
      if(e.dataset.p===by.prop.id||(rp&&e.dataset.p===rp.id))
        e.parentNode.removeChild(e);});
    $$('.jn-cprops',c).forEach(function(e){
      if(!e.firstChild) e.parentNode.removeChild(e);});
    return c;
  }
  /* a note's column (and row) changed, and its place, in My order: `ref`,
     the card it goes before in the cell it goes to, or null for the end */
  function jnKbMove(by,rp,c,to,ref,mine){
    var g=jnFind(c.dataset.id,c.dataset.page);
    if(!g) return;
    var ops=[],from=c.closest('.jn-kb-col');
    var cv=!from||to.dataset.v!==from.dataset.v?to.dataset.v:undefined,
      rv=rp&&from&&to.dataset.r!==from.dataset.r?to.dataset.r:undefined;
    if(cv!==undefined||rv!==undefined) ops.push(jnKbSetOp(by,g.note,cv,rp,rv));
    if(mine&&!to.dataset.own){
      var ids=$$('.jn-kb-list>.jn-card',to).filter(function(q){
        return q!==c;}).map(function(q){return q.dataset.id;});
      var at=ref?ids.indexOf(ref.dataset.id):-1;
      ids.splice(at<0?ids.length:at,0,c.dataset.id);
      ops.push({k:'order',ids:ids});
    }
    if(ops.length) jnDo(g.page,ops);
  }
  function jnKbDrag(B,wrap,by,rp,mine){
    wrap.addEventListener('pointerdown',function(e){
      if(e.button!==0) return;
      var c=e.target.closest('.jn-card');
      if(!c||!wrap.contains(c)||e.target.closest('a,button,textarea,input,select'))
        return;
      var x0=e.clientX,y0=e.clientY,on=false,ghost=null,d=null,to=null,ref=null;
      var mark=jnEl('div','jn-kb-mark');
      function start(){
        on=true;B.dragged=true;
        var r=c.getBoundingClientRect();
        ghost=c.cloneNode(true);
        ghost.classList.add('ghost');
        ghost.style.cssText+=';position:fixed;width:'+r.width+'px;left:'+r.left
          +'px;top:'+r.top+'px;margin:0;';
        B.host.appendChild(ghost);
        c.classList.add('drag');
        B.host.classList.add('jn-dragging');
        d={dx:x0-r.left,dy:y0-r.top};
      }
      function move(ev){
        if(!on){
          if(Math.abs(ev.clientX-x0)+Math.abs(ev.clientY-y0)<6) return;
          start();
        }
        ev.preventDefault();
        ghost.style.left=(ev.clientX-d.dx)+'px';
        ghost.style.top=(ev.clientY-d.dy)+'px';
        /* the row under the pointer (the nearest, between them), then the
           column in it */
        var lanes=$$('.jn-kb-lane',wrap),lane=null,best=1e9;
        lanes.forEach(function(l){
          var r=l.getBoundingClientRect(),
            dy=ev.clientY<r.top?r.top-ev.clientY:ev.clientY>r.bottom?ev.clientY-r.bottom:0;
          if(dy<best){best=dy;lane=l;}
        });
        var hit=null;
        if(lane) $$('.jn-kb-col',lane).forEach(function(k){
          var r=k.getBoundingClientRect();
          if(ev.clientX>=r.left&&ev.clientX<=r.right) hit=k;});
        $$('.jn-kb-col.over',wrap).forEach(function(k){
          if(k!==hit) k.classList.remove('over');});
        to=hit;
        if(!hit){mark.remove();return;}
        hit.classList.add('over');
        var l=hit.querySelector('.jn-kb-list');
        ref=null;
        $$('.jn-kb-list>.jn-card',hit).some(function(q){
          if(q===c) return false;
          var r=q.getBoundingClientRect();
          if(ev.clientY<r.top+r.height/2){ref=q;return true;}
          return false;
        });
        if(mark.parentNode!==l||mark.nextSibling!==ref) l.insertBefore(mark,ref);
        /* the board scrolls sideways under a note held at its edge */
        var sc=wrap.querySelector('.jn-kb-scroll'),rr=sc.getBoundingClientRect();
        if(ev.clientX>rr.right-40) sc.scrollLeft+=14;
        else if(ev.clientX<rr.left+40) sc.scrollLeft-=14;
      }
      function up(ev){
        document.removeEventListener('pointermove',move,true);
        document.removeEventListener('pointerup',up,true);
        document.removeEventListener('pointercancel',up,true);
        document.removeEventListener('keydown',esc,true);
        if(!on) return;
        if(ghost) ghost.remove();
        mark.remove();
        c.classList.remove('drag');
        B.host.classList.remove('jn-dragging');
        $$('.jn-kb-col.over',wrap).forEach(function(k){k.classList.remove('over');});
        setTimeout(function(){B.dragged=false;},0);
        if(ev&&ev.type==='pointerup'&&to) jnKbMove(by,rp,c,to,ref,mine);
      }
      function esc(ev){
        if(ev.key!=='Escape'||!on) return;
        ev.preventDefault();ev.stopPropagation();up(null);
      }
      document.addEventListener('pointermove',move,true);
      document.addEventListener('pointerup',up,true);
      document.addEventListener('pointercancel',up,true);
      document.addEventListener('keydown',esc,true);
    });
    /* Alt+arrows: the note the keys are on, a column along or a row */
    wrap.addEventListener('keydown',function(e){
      var k=e.key,side=k==='ArrowLeft'||k==='ArrowRight',
        down=k==='ArrowUp'||k==='ArrowDown';
      if(!e.altKey||e.ctrlKey||e.metaKey||!(side||(down&&rp))) return;
      var c=e.target.closest&&e.target.closest('.jn-card');
      if(!c||e.target!==c) return;
      e.preventDefault();e.stopPropagation();
      var cell=c.closest('.jn-kb-col'),lane=c.closest('.jn-kb-lane'),to=null;
      if(side){
        var ks=$$('.jn-kb-col',lane),i=ks.indexOf(cell);
        to=ks[i+(k==='ArrowRight'?1:-1)]||null;
      } else {
        var ls=$$('.jn-kb-lane',wrap),j=ls.indexOf(lane),
          nl=ls[j+(k==='ArrowDown'?1:-1)];
        if(nl) to=$$('.jn-kb-col',nl)[$$('.jn-kb-col',lane).indexOf(cell)]||null;
      }
      if(!to) return;
      var id=c.dataset.id;
      jnKbMove(by,rp,c,to,null,mine);
      setTimeout(function(){
        var n=B.host.querySelector('.jn-kb .jn-card[data-id="'+id+'"]');
        if(n) try{n.focus();}catch(x){}
      },60);
    });
  }
