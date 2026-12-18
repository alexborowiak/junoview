/* 59h-notes-types.js: a note's type and its properties, the board by type,
   and a type's notes as a table.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Types and properties ----
     A note may be of a type: Person, Meeting, Book, Idea, Project, or one
     made here. A plain note is a Note. A type has its icon, its colour and
     its own properties, each of a kind: text, a number, a date, a tick, a
     choice of some words, or a link to a note or to notes (by the notes'
     ids, as every link to a note is). A note of a type shows them at its
     top, in the card's text and in the note being written; the board shows
     a type's notes, groups the notes by type, and shows a type's notes as
     a table, its properties as columns, sorted and filtered there, and
     written in.
       On a note: `type` (the type's id) and `props` ({property id:
         value}). A property keeps its values when it is renamed, and a
         value is checked for its shape only (jnPropsNorm), since what a
         value means is the type's.
       On the page: `ntypes` ([{id, name, ic, color, props: [{id, name, k,
         opts, many}]}]): the types made here, and the starting ones as
         they were changed here. The starting types are this file's own
         (jnTypesStart), so a page that never changed one keeps none. */

  /* the icons a type may wear */
  function jnTypeIcons(){
    return ['notes','person','comment','book','bulb','folder','star','flag',
      'heart','bookmark','tag','link','image','clock','calendar','checklist',
      'pin','quote','code','present'];
  }
  /* what kinds a property may be, and what each is called */
  function jnPropKinds(){
    return [['text','Text'],['num','Number'],['date','Date'],['tick','Tick'],
      ['choice','Choice'],['link','Link to a note'],['links','Link to notes']];
  }
  /* the starting types: what a new notes page offers */
  function jnTypesStart(){
    return [
      {id:'person',name:'Person',ic:'person',color:'teal',props:[
        {id:'role',name:'Role',k:'text'},
        {id:'org',name:'Organisation',k:'text'},
        {id:'email',name:'Email',k:'text'}]},
      {id:'meeting',name:'Meeting',ic:'comment',color:'blue',props:[
        {id:'date',name:'Date',k:'date'},
        {id:'people',name:'People',k:'link',many:1},
        {id:'place',name:'Place',k:'text'}]},
      {id:'book',name:'Book',ic:'book',color:'brown',props:[
        {id:'author',name:'Author',k:'text'},
        {id:'year',name:'Year',k:'num'},
        {id:'read',name:'Read',k:'tick'}]},
      {id:'idea',name:'Idea',ic:'bulb',color:'yellow',props:[
        {id:'stage',name:'Stage',k:'choice',opts:['New','Growing','Used']}]},
      {id:'project',name:'Project',ic:'folder',color:'purple',props:[
        {id:'status',name:'Status',k:'choice',
          opts:['Planned','Under way','Paused','Done']},
        {id:'start',name:'Start',k:'date'},     /* a timeline's */
        {id:'due',name:'Due',k:'date'},
        {id:'people',name:'People',k:'link',many:1}]},
      /* a task, for a board of them (59k) */
      {id:'task',name:'Task',ic:'checklist',color:'green',props:[
        {id:'status',name:'Status',k:'choice',
          opts:['To do','In progress','In review','Done']},
        {id:'priority',name:'Priority',k:'choice',
          opts:['Low','Medium','High','Urgent']},
        {id:'who',name:'Assignee',k:'link'},
        {id:'start',name:'Start',k:'date'},     /* a timeline's */
        {id:'due',name:'Due',k:'date'},
        {id:'points',name:'Estimate',k:'num'},
        {id:'parent',name:'Parent',k:'link'}]}   /* its sub-tasks' */
    ];
  }
  /* A note's properties, checked (jnNorm): their shape, not what they
     mean. A word or some, a number, a tick (1), or the ids of notes.
     Pure; null when there are none. */
  function jnPropsNorm(p){
    if(!p||typeof p!=='object'||Array.isArray(p)) return null;
    var out={},n=0;
    Object.keys(p).forEach(function(k){
      if(n>=60||!jnIdOk(k)) return;
      var v=p[k];
      if(typeof v==='string'){v=v.slice(0,5000);if(!v) return;}
      else if(typeof v==='number'){if(!isFinite(v)) return;}
      else if(v===true) v=1;
      else if(Array.isArray(v)){
        v=v.filter(function(x,i,a){return jnIdOk(x)&&a.indexOf(x)===i;})
          .slice(0,200);
        if(!v.length) return;
      } else return;
      out[k]=v;n++;
    });
    return n?out:null;
  }
  /* One type, checked: the page's `ntypes` and what a window sends. */
  function jnTypeNorm(t){
    if(!t||typeof t!=='object'||!jnIdOk(t.id)) return null;
    var o={id:t.id,name:jnLabelOf(t.name)||'Type'};
    if(typeof t.ic==='string'&&jnTypeIcons().indexOf(t.ic)>=0) o.ic=t.ic;
    if(t.color&&jnColor(t.color)[0]===t.color) o.color=t.color;
    o.props=jnPropDefsNorm(t.props);
    return o;
  }
  /* Fields, checked: a type's (its `props`) and a note's own (its
     `fields`), each {id, name, k, opts, many}; thirty at the most. Pure;
     notes_page.py _prop_defs is the same. */
  function jnPropDefsNorm(list){
    var seen={};
    return (Array.isArray(list)?list:[]).filter(function(p){
      return p&&typeof p==='object'&&jnIdOk(p.id)&&!seen[p.id]&&(seen[p.id]=1);
    }).slice(0,30).map(function(p){
      var q={id:p.id,name:jnLabelOf(p.name)||'Property',k:'text'};
      jnPropKinds().forEach(function(k){if(k[0]===p.k) q.k=p.k;});
      if(q.k==='links'){q.k='link';q.many=1;}
      else if(q.k==='link'&&p.many) q.many=1;
      if(q.k==='choice'){
        q.opts=(Array.isArray(p.opts)?p.opts:[]).map(jnLabelOf)
          .filter(function(x,i,a){return x&&a.indexOf(x)===i;}).slice(0,40);
      }
      return q;
    });
  }
  function jnTypesNorm(list){
    var seen={};
    return (Array.isArray(list)?list:[]).map(jnTypeNorm).filter(function(t){
      if(!t||seen[t.id]) return false;
      seen[t.id]=1;return true;
    }).slice(0,60);
  }
  /* every type a page offers: the starting ones (as changed here), then
     the ones made here. Pure: `stored` is the page's `ntypes`. */
  function jnTypesFrom(stored){
    var mine=jnTypesNorm(stored),by={};
    mine.forEach(function(t){by[t.id]=t;});
    var out=jnTypesStart().map(function(t){
      var o=by[t.id]?by[t.id]:jnTypeNorm(t);
      o.start=1;
      return o;
    });
    mine.forEach(function(t){
      if(!jnTypesStart().some(function(s){return s.id===t.id;})) out.push(t);
    });
    return out;
  }
  function jnTypesOf(page){
    var d=page?jnDeckOf(page):null;
    return jnTypesFrom(d&&d.ntypes);
  }
  function jnTypeOf(page,id){
    if(!id) return null;
    return jnTypesOf(page).filter(function(t){return t.id===id;})[0]||null;
  }
  /* a property's value as words, as a card and a table cell say it */
  function jnPropSay(p,v,page){
    if(v==null||v==='') return '';
    if(p.k==='tick') return v?'Yes':'';
    /* a template's date */
    if(p.k==='date'&&/^\{\{\s*date\s*\}\}$/i.test(String(v)))
      return 'The day the note is made';
    if(p.k==='date') return jnDayMs(v)?jnDayTitle(v,
      new Date(jnDayMs(v)).getFullYear()===new Date().getFullYear()):String(v);
    if(p.k==='link'){
      return (Array.isArray(v)?v:[v]).map(function(id){
        var g=jnFind(id,page);
        return g?jnName(g.note):'';
      }).filter(Boolean).join(', ');
    }
    return String(v);
  }
  /* the changes that delete a type, or take properties off one, from the
     notes of a page: [{k:'set', ...}] */
  function jnTypeDropOps(notes,typeId,propIds){
    var ops=[];
    (notes||[]).forEach(function(n){
      if(n.type!==typeId) return;
      if(!propIds){ops.push({k:'set',ids:[n.id],f:{type:null,props:null}});return;}
      if(!n.props) return;
      var pr={},any=false;
      Object.keys(n.props).forEach(function(k){
        if(propIds.indexOf(k)>=0) any=true; else pr[k]=n.props[k];});
      if(any) ops.push({k:'set',ids:[n.id],
        f:{props:Object.keys(pr).length?pr:null}});
    });
    return ops;
  }
  /* the board's groups, by type: [{id, type, items}] in the page's order
     of types, plain notes ('note') last. Pure. */
  function jnTypeGroups(items,types){
    var by={},order=types.map(function(t){return t.id;});
    items.forEach(function(x){
      var id=x.note.type&&order.indexOf(x.note.type)>=0?x.note.type:'note';
      (by[id]=by[id]||[]).push(x);
    });
    return order.concat(['note']).filter(function(id){return by[id];})
      .map(function(id){
        return {id:id,type:types.filter(function(t){return t.id===id;})[0]||null,
          items:by[id]};
      });
  }
  /* the table's rows, filtered and sorted. `f` {col: words}, `by` a
     column ('title', 'at' or a property id), `dir` 1 or -1. Pure but for
     what a link names. */
  function jnTableRows(items,type,st,page){
    st=st||{};
    var f=st.f||{};
    function cell(x,col){
      var n=x.note;
      if(col==='title') return jnName(n);
      if(col==='at') return n.at||0;
      var p=type.props.filter(function(q){return q.id===col;})[0];
      var v=(n.props||{})[col];
      if(!p) return '';
      if(p.k==='num') return typeof v==='number'?v:null;
      if(p.k==='tick') return v?1:0;
      if(p.k==='date') return typeof v==='string'?v:'';
      return jnPropSay(p,v,page||x.page);
    }
    var rows=items.filter(function(x){
      return Object.keys(f).every(function(col){
        var w=String(f[col]==null?'':f[col]).trim().toLowerCase();
        if(!w) return true;
        var p=type.props.filter(function(q){return q.id===col;})[0];
        var v=cell(x,col);
        if(p&&p.k==='tick') return w==='yes'?!!v:w==='no'?!v:true;
        if(p&&p.k==='choice') return w==='-'?!v:String(v).toLowerCase()===w;
        if(p&&p.k==='num'){
          var m=/^([<>]=?|=)?\s*(-?[\d.]+)$/.exec(w);
          if(m&&v!=null){
            var x0=+m[2];
            return m[1]==='<'?v<x0:m[1]==='<='?v<=x0:m[1]==='>'?v>x0
              :m[1]==='>='?v>=x0:v===x0;
          }
        }
        return String(v==null?'':v).toLowerCase().indexOf(w)>=0;
      });
    });
    if(st.by){
      var dir=st.dir===-1?-1:1;
      rows=rows.map(function(x,i){return {x:x,i:i,v:cell(x,st.by)};});
      rows.sort(function(a,b){
        var av=a.v,bv=b.v,ae=av==null||av==='',be=bv==null||bv==='';
        /* the empty ones last, whichever way */
        if(ae!==be) return ae?1:-1;
        var c=typeof av==='number'&&typeof bv==='number'?av-bv
          :String(av).toLowerCase().localeCompare(String(bv).toLowerCase());
        return c?c*dir:a.i-b.i;
      });
      rows=rows.map(function(r){return r.x;});
    }
    return rows;
  }

  /* ---- the page's types, changed (jnDo, so two windows and undo have
     them) ---- */
  function jnTypesKeep(page,stored,more){
    return jnDo(page,[{k:'types',list:stored}].concat(more||[]));
  }
  /* what the page keeps of its types after `t` is changed: a starting
     type kept only as it differs from how it starts */
  function jnTypesWith(page,t){
    var d=jnDeckOf(page),mine=jnTypesNorm(d&&d.ntypes),at=-1;
    mine.forEach(function(x,i){if(x.id===t.id) at=i;});
    var c=jnTypeNorm(t),st=jnTypesStart().filter(function(s){
      return s.id===t.id;})[0];
    var same=st&&JSON.stringify(jnTypeNorm(st))===JSON.stringify(c);
    if(at>=0){if(same) mine.splice(at,1); else mine[at]=c;}
    else if(!same) mine.push(c);
    return mine;
  }
  function jnPropId(){return 'p'+Math.random().toString(36).slice(2,8);}

  /* ---- A note of a type, being written (59g jnEdExtra) --------------------
     Its type over its text, and its properties under that, each written in
     where it stands; Type on the note's row of buttons. */
  function jnEdTypes(root,scroll,x){
    var box=jnEl('div','jn-ed-props');
    box.hidden=true;
    var main=scroll.querySelector('.jn-ed-main');
    scroll.insertBefore(box,main||null);
    function draw(){
      var n=x.note(),page=x.page(),t=jnTypeOf(page,n.type),
        own=jnPropDefsNorm(n.fields);
      box.innerHTML='';
      box.hidden=!t&&!own.length;
      if(box.hidden) return;
      jnPaint(box,t?t.color:null);
      if(t){
        var hr=jnEl('div','jn-type-row');
        var h=jnEl('button','jn-type-h');h.type='button';
        h.innerHTML=bic(t.ic||'notes');
        h.appendChild(jnEl('span','',t.name));
        h.title='The type of this note: press to change the type';
        h.disabled=x.ro;
        h.addEventListener('click',function(e){e.stopPropagation();menu(h);});
        hr.appendChild(h);
        /* its key, from the kept note: a new note gets its number when it
           is kept */
        var kept=jnFind(n.id,page),key=jnKeyOf(kept?kept.note:n,page);
        if(key) hr.appendChild(jnEl('span','jn-ckey',key));
        box.appendChild(hr);
      }
      /* the type's fields, then the note's own */
      var all=(t?t.props:[]).map(function(p){return {p:p};})
        .concat(own.map(function(p){return {p:p,own:1};}));
      if(!all.length){
        box.appendChild(jnEl('p','jn-none-s','No fields yet'));
        foot();
        return;
      }
      var g=jnEl('div','jn-props');
      all.forEach(function(f){
        var p=f.p;
        var lab=jnEl('label','jn-prop-n',p.name);
        var id='jnp-'+p.id+'-'+n.id;
        lab.htmlFor=id;
        g.appendChild(lab);
        var cell=jnEl('div','jn-prop-v');
        cell.appendChild(jnPropInput(p,(n.props||{})[p.id],{id:id,ro:x.ro,
          page:page,self:n.id,tpl:!!n.tpl,
          set:function(v,typing){
            var pr=Object.assign({},x.note().props||{});
            if(v==null||v===''||(Array.isArray(v)&&!v.length)) delete pr[p.id];
            else pr[p.id]=v;
            var o=Object.keys(pr).length?pr:null;
            if(typing){
              if(o) x.note().props=o; else delete x.note().props;
              x.soon();
            } else {x.set('props',o);drawKeep();}
          }}));
        if(f.own&&!x.ro){
          var xb=jnEl('button','jn-chip-x jn-prop-del','×');xb.type='button';
          xb.title='Take the field “'+p.name+'” and its value off this note';
          xb.setAttribute('aria-label',xb.title);
          xb.addEventListener('click',function(e){
            e.stopPropagation();
            var nn=x.note();
            if(nn.props){
              delete nn.props[p.id];
              if(!Object.keys(nn.props).length) delete nn.props;
            }
            var l=jnPropDefsNorm(nn.fields).filter(function(q){return q.id!==p.id;});
            x.set('fields',l.length?l:null);
            draw();
          });
          cell.appendChild(xb);
        }
        g.appendChild(cell);
      });
      box.appendChild(g);
      foot();
      if(t) jnEdSubs(box,x,t,n,draw);
    }
    /* drawn again once a value is kept, after the key that kept it (Tab)
       has moved the focus, which is put back where it went: drawn at once,
       the field Tab went to would be gone and the next words typed lost */
    function drawKeep(){
      setTimeout(function(){
        var a=document.activeElement,id='',at=-1,sel=null;
        var sel0='input,select,button,textarea';
        if(a&&box.contains(a)){
          id=a.id;at=$$(sel0,box).indexOf(a);
          try{if(a.selectionStart!=null) sel=[a.selectionStart,a.selectionEnd];}
          catch(e){}
        }
        draw();
        var f=(id&&document.getElementById(id))||(at>=0?$$(sel0,box)[at]:null);
        if(!f) return;
        try{
          f.focus();
          if(sel&&f.setSelectionRange) f.setSelectionRange(sel[0],sel[1]);
        }catch(e){}
      },0);
    }
    /* Add field, under the fields */
    function foot(){
      if(x.ro) return;
      var r=jnEl('div','jn-prop-foot');
      r.appendChild(jnBtn(bic('plus'),'Add field','Add a field: words, number, '
        +'date, tick, choice or link',
        function(b){addField(b);},'jn-prop-new'));
      box.appendChild(r);
    }
    function addField(b){
      if(x.ro) return;
      var n=x.note(),page=x.page();
      jnFieldAsk(b||box,jnTypeOf(page,n.type),function(def,toType){
        var t=jnTypeOf(x.page(),x.note().type);
        if(toType&&t){
          var c=deep(t);c.props.push(def);
          jnTypesKeep(x.page(),jnTypesWith(x.page(),c));
        } else {
          x.set('fields',jnPropDefsNorm(x.note().fields).concat([def]));
        }
        draw();
        /* the new field takes the keys (after the pop-up has given them
           back to what opened it) */
        var fid='jnp-'+def.id+'-'+x.note().id;
        setTimeout(function(){
          var f=document.getElementById(fid);
          if(f&&f.focus) try{f.focus();}catch(e){}
        },80);
      });
    }
    function menu(btn){
      var n=x.note();
      jnTypeMenu(btn,x.page(),n.type||'',function(id){
        /* a note with nothing in it yet starts as the type's template has
           it */
        var cur=x.note(),t=id&&!cur.tpl?jnTplTypeOf(x.page(),id):null;
        if(t&&jnEmpty(Object.assign({},cur,{props:null}))){
          var c=deep(cur);c.type=id;
          x.load(jnTplApply(t,c));
          return;
        }
        x.set('type',id||null);
        draw();
      });
    }
    /* a note of no type has Type on its row; a typed one changes its type
       from the type over its properties (the row has no room for both) */
    return {draw:draw,menu:function(b){if(!x.ro) menu(b);},addField:addField,
      acts:function(row){
      var n=x.note();
      if(x.ro||jnTypeOf(x.page(),n.type)) return;
      row.appendChild(jnBtn(bic('types'),'Type ▾','Make this note a person, '
        +'meeting, book or other type',
        function(b){menu(b);},'jn-type-b'));
    }};
  }
  /* ---- A note's key, its sub-tasks and their progress ---------------------
     A note of a type is numbered (59 jnNumber) and called by its type and
     number, "TASK-12", on its card, in its own head and in a search. A type
     with a link to one note named Parent (the starting Task's) has
     sub-tasks: the notes of the type whose Parent is this note, listed in
     the note with their Status, added there by their title, and counted on
     its card ("Sub-tasks 1 of 3": done is the last of Status's choices). A
     checklist's card says how many of its items are ticked. */
  function jnKeyOf(n,page){
    if(!n||!n.type||!n.num) return '';
    var t=jnTypeOf(page,n.type);
    var w=String(t?t.name:n.type).toUpperCase().replace(/[^A-Z0-9]+/g,'').slice(0,10);
    return (w||'NOTE')+'-'+n.num;
  }
  /* a type's Parent field, and its Status (a choice) */
  function jnParentField(t){
    return t?t.props.filter(function(p){
      return p.k==='link'&&!p.many&&(p.id==='parent'||/^parent$/i.test(p.name));})[0]
      ||null:null;
  }
  function jnStatusField(t){
    return t?t.props.filter(function(p){
      return p.k==='choice'&&(p.opts||[]).length
        &&(p.id==='status'||/^status$/i.test(p.name));})[0]||null:null;
  }
  /* a note's sub-tasks on a page: [note] in the page's order */
  function jnSubsOf(n,page,notes){
    var t=n&&n.type?jnTypeOf(page,n.type):null,pf=jnParentField(t);
    if(!pf) return [];
    return (notes||jnNotesOf(page)).filter(function(c){
      return !c.bin&&c.type===t.id&&(c.props||{})[pf.id]===n.id;});
  }
  function jnSubDone(c,t){
    var sf=jnStatusField(t);
    return !!sf&&(c.props||{})[sf.id]===sf.opts[sf.opts.length-1];
  }
  /* on a card: the key, a checklist's ticks, the sub-tasks done */
  function jnCardKey(chips,page,n){
    var subs=jnSubsOf(n,page),t=n.type?jnTypeOf(page,n.type):null;
    if(n.items&&n.items.length){
      var dn=n.items.filter(function(i){return i.c;}).length;
      var c=jnEl('span','jn-chip jn-chip-prog');c.innerHTML=bic('checklist');
      c.appendChild(jnEl('span','',dn+' of '+n.items.length));
      c.title=dn+' of the '+n.items.length+' items ticked';
      chips.insertBefore(c,chips.firstChild);
    }
    if(subs.length){
      var sd=subs.filter(function(x){return jnSubDone(x,t);}).length;
      var s=jnEl('span','jn-chip jn-chip-prog');s.innerHTML=bic('checklist');
      s.appendChild(jnEl('span','','Sub-tasks '+sd+' of '+subs.length));
      s.title=sd+' of its '+subs.length+' sub-tasks done';
      chips.insertBefore(s,chips.firstChild);
    }
    var k=jnKeyOf(n,page);
    if(k){
      var e=jnEl('span','jn-ckey',k);
      e.title='The note’s key: a search for “'+k+'” finds the note';
      chips.appendChild(e);
    }
  }
  /* in the note being written: its sub-tasks, each with its Status, and
     Add a sub-task (59h jnEdTypes) */
  function jnEdSubs(box,x,t,n,redraw){
    var pf=jnParentField(t);
    if(!pf) return;
    var page=x.page(),sf=jnStatusField(t),subs=jnSubsOf(n,page);
    var w=jnEl('div','jn-subs');
    var h=jnEl('div','jn-subs-h');
    h.appendChild(jnEl('span','jn-subs-t','Sub-tasks'));
    if(subs.length) h.appendChild(jnEl('span','jn-sec-n',
      subs.filter(function(c){return jnSubDone(c,t);}).length+' of '+subs.length
      +' done'));
    w.appendChild(h);
    subs.forEach(function(c){
      var r=jnEl('div','jn-sub');
      if(sf){
        var sel=jnPropInput(sf,(c.props||{})[sf.id],{id:'',ro:x.ro,page:page,self:c.id,
          set:function(v){
            var pr=Object.assign({},c.props||{});
            if(v) pr[sf.id]=v; else delete pr[sf.id];
            jnSet([{page:page,id:c.id}],{props:pr});
            redraw();
          }});
        sel.setAttribute('aria-label','The status of “'+jnName(c)+'”');
        r.appendChild(sel);
      }
      var b=jnEl('button','jn-sub-n',jnName(c));b.type='button';
      if(jnSubDone(c,t)) b.classList.add('done');
      b.title='Open “'+jnName(c)+'”';
      b.addEventListener('click',function(e){e.stopPropagation();jnOpen(page,c.id);});
      r.appendChild(b);
      var k=jnKeyOf(c,page);
      if(k) r.appendChild(jnEl('span','jn-ckey',k));
      w.appendChild(r);
    });
    if(!x.ro){
      var add=jnEl('div','jn-sub-add');
      var i=jnEl('input','jn-prop-in');i.type='text';
      i.placeholder='Add a sub-task: its title, then Enter';
      i.setAttribute('aria-label','The title of a new sub-task');
      i.addEventListener('keydown',function(e){
        if(e.key!=='Enter'){if(e.key!=='Escape') e.stopPropagation();return;}
        e.preventDefault();e.stopPropagation();
        var title=String(i.value||'').trim();
        if(!title) return;
        /* (the note is kept first: a sub-task's Parent is a note there is) */
        if(!jnFind(n.id,page)) x.set('type',n.type);
        if(!jnFind(n.id,page)){toast('Give this '+t.name.toLowerCase()
          +' a title first: a sub-task needs its parent kept');return;}
        var pr={};pr[pf.id]=n.id;
        if(sf) pr[sf.id]=sf.opts[0];
        var now=Date.now();
        jnDo(page,[{k:'put',note:{id:jnId(),title:title,text:'',type:t.id,
          props:pr,made:now,at:now},at:1+jnNotesOf(page).map(function(q){
            return q.id;}).indexOf(n.id)}]);
        i.value='';
        redraw();
        setTimeout(function(){
          var f=box.querySelector('.jn-sub-add input');if(f) try{f.focus();}catch(x){}
        },0);
      });
      add.appendChild(i);
      w.appendChild(add);
    }
    box.appendChild(w);
  }
  /* Add field: its name, what it holds, a choice's choices, and, on a note
     of a type, whether every note of the type has it or this note alone.
     fn(field, toType) */
  function jnFieldAsk(btn,type,fn){
    var m=jnMenu('jn-fieldask');
    menuHead(m,'Add field');
    function row(words,el){
      var r=jnEl('label','jn-fa-row');
      r.appendChild(jnEl('span','jn-fa-n',words));r.appendChild(el);
      m.appendChild(r);return r;
    }
    var nm=jnEl('input','jn-lab-q jn-fa-name');nm.type='text';
    nm.placeholder='A name: Status, Due, Priority';nm.spellcheck=false;
    row('Name',nm);
    var ks=jnEl('select','rbn-sel jn-fa-kind');
    jnPropKinds().forEach(function(k){
      var op=jnEl('option','',k[1]);op.value=k[0];ks.appendChild(op);});
    row('Holds',ks);
    var ops=jnEl('input','jn-lab-q jn-fa-opts');ops.type='text';
    ops.value='To do, Doing, Done';
    ops.setAttribute('aria-label','The choices, with commas between');
    var orow=row('Choices',ops);orow.hidden=true;
    ks.addEventListener('change',function(){orow.hidden=ks.value!=='choice';});
    var who=null;
    if(type){
      who=jnEl('select','rbn-sel jn-fa-who');
      [['note','This note only'],['type','Every '+type.name.toLowerCase()]]
        .forEach(function(w){var op=jnEl('option','',w[1]);op.value=w[0];
          who.appendChild(op);});
      who.value='type';
      row('On',who);
    }
    function add(){
      var name=jnLabelOf(nm.value);
      if(!name){try{nm.focus();}catch(e){}return;}
      var def={id:jnPropId(),name:name,k:ks.value};
      if(def.k==='links'){def.k='link';def.many=1;}
      if(def.k==='choice')
        def.opts=ops.value.split(',').map(jnLabelOf).filter(function(w,i,a){
          return w&&a.indexOf(w)===i;}).slice(0,40);
      overlayDrop(m);
      fn(def,!!who&&who.value==='type');
    }
    var go=jnBtn(bic('plus'),'Add field','Add this field',add,'jn-fa-add');
    var fr=jnEl('div','jn-fa-foot');fr.appendChild(go);m.appendChild(fr);
    [nm,ks,ops].concat(who?[who]:[]).forEach(function(el){
      el.addEventListener('keydown',function(e){
        e.stopPropagation();
        if(e.key==='Escape'){e.preventDefault();overlayDrop(m);}
        else if(e.key==='Enter'&&el.tagName==='INPUT'){e.preventDefault();add();}
      });
    });
    jnMenuAt(btn,m);
    setTimeout(function(){try{nm.focus();}catch(e){}},30);
  }
  /* one property's value, written in: `o` {id, ro, page, self, set(v,
     typing)} */
  function jnPropInput(p,v,o){
    var el;
    if(o.tpl&&p.k==='date'){
      /* a template's date is the day a note is made from it */
      el=jnEl('select','rbn-sel jn-prop-sel');
      [['','Empty'],['{{date}}','The day the note is made']].concat(
        v&&v!=='{{date}}'?[[v,jnDayMs(v)?jnDayTitle(v):String(v)]]:[])
        .forEach(function(x){
          var op=jnEl('option','',x[1]);op.value=x[0];el.appendChild(op);});
      el.value=v||'';
      el.addEventListener('change',function(){o.set(el.value||null);});
    } else if(p.k==='tick'){
      el=jnEl('input','jn-prop-tick');el.type='checkbox';el.checked=!!v;
      el.addEventListener('change',function(){o.set(el.checked?1:null);});
    } else if(p.k==='choice'){
      el=jnEl('select','rbn-sel jn-prop-sel');
      var z=jnEl('option','','Not chosen');z.value='';el.appendChild(z);
      var opts=(p.opts||[]).slice();
      if(v&&opts.indexOf(v)<0) opts.push(v);
      opts.forEach(function(w){
        var op=jnEl('option','',w);op.value=w;el.appendChild(op);});
      el.value=v||'';
      el.addEventListener('change',function(){o.set(el.value||null);});
    } else if(p.k==='link'){
      el=jnEl('div','jn-prop-links');
      var ids=Array.isArray(v)?v:v?[v]:[];
      ids.forEach(function(id){
        var g=jnFind(id,o.page);
        var c=jnEl('span','jn-prop-link');
        var b=jnEl('button','jn-prop-lk',g?jnName(g.note):'A note not here');
        b.type='button';b.disabled=!g;
        b.title=g?'Open the note “'+jnName(g.note)+'”':'That note is not in this browser';
        b.addEventListener('click',function(e){
          e.stopPropagation();if(g) jnOpen(g.page,id);});
        c.appendChild(b);
        if(!o.ro){
          var xb=jnEl('button','jn-chip-x','×');xb.type='button';
          xb.title='Take the link to “'+(g?jnName(g.note):id)+'” off';
          xb.setAttribute('aria-label',xb.title);
          xb.addEventListener('click',function(e){
            e.stopPropagation();
            var l=ids.filter(function(q){return q!==id;});
            o.set(p.many?l:(l[0]||null));
          });
          c.appendChild(xb);
        }
        el.appendChild(c);
      });
      if(!o.ro&&(p.many||!ids.length)){
        var add=jnBtn(bic('plus'),ids.length?'Add':'Link a note',
          'Link '+(p.many?'notes':'a note')+' here: '+p.name,function(b){
            jnLinkPick(b,o.page,[o.self].concat(ids),function(id){
              o.set(p.many?ids.concat([id]):id);});
          },'jn-prop-add');
        el.appendChild(add);
      }
      if(!ids.length&&o.ro) el.appendChild(jnEl('span','jn-none-s','None'));
      return el;
    } else {
      el=jnEl('input','jn-prop-in');
      el.type=p.k==='num'?'number':p.k==='date'?'date':'text';
      if(p.k==='num') el.step='any';
      el.value=v==null?'':String(v);
      el.placeholder=p.k==='text'?'Empty':'';
      el.spellcheck=p.k==='text';
      if(p.k==='text') el.addEventListener('input',function(){o.set(el.value,true);});
      el.addEventListener('change',function(){
        if(p.k==='num'){
          var x=el.value===''?null:+el.value;
          o.set(x!=null&&isFinite(x)?x:null);
        } else if(p.k==='date') o.set(jnDayMs(el.value)?el.value:null);
        else o.set(el.value);
      });
    }
    el.id=o.id||'';
    el.disabled=!!o.ro;
    el.setAttribute('aria-label',p.name);
    /* (design pass 2: an empty one says so quietly) */
    function empty(){el.classList.toggle('is-empty',!el.value);}
    empty();
    el.addEventListener('input',empty);el.addEventListener('change',empty);
    el.addEventListener('keydown',function(e){
      if(e.key!=='Escape') e.stopPropagation();});
    return el;
  }
  /* a note to link: the notes of the page (and the project's), searched */
  function jnLinkPick(btn,page,not,fn){
    var m=jnMenu('jn-labels jn-linkpick');
    menuHead(m,'Link a note');
    var q=jnEl('input','jn-lab-q');
    q.type='text';q.placeholder='Find a note';
    q.setAttribute('aria-label','Find a note');q.spellcheck=false;
    m.appendChild(q);
    var list=jnEl('div','jn-lab-list');m.appendChild(list);
    var all=[];
    [page].concat(jnPages().filter(function(p){return p!==page;})).forEach(function(p){
      if(!p) return;
      jnNotesOf(p).forEach(function(n){
        if(jnLive(n)&&!n.tpl&&(not||[]).indexOf(n.id)<0) all.push({page:p,note:n});});
    });
    function draw(){
      list.innerHTML='';
      var w=q.value.trim().toLowerCase(),hits=all.filter(function(x){
        return !w||jnName(x.note).toLowerCase().indexOf(w)>=0;}).slice(0,40);
      hits.forEach(function(x){
        var t=jnTypeOf(x.page,x.note.type);
        var r=jnEl('button','dbtn vw-opt');r.type='button';
        r.innerHTML=bic(t?(t.ic||'notes'):'notes')+' ';
        r.appendChild(document.createTextNode(jnName(x.note)));
        r.addEventListener('click',function(e){
          e.stopPropagation();overlayDrop(m);fn(x.note.id);});
        list.appendChild(r);
        if(x.page!==page) r.appendChild(jnEl('span','jn-due-s',jnPageName(x.page)));
      });
      if(!hits.length) list.appendChild(jnEl('p','jn-none-s',all.length
        ?'No note is called that':'There are no other notes to link'));
    }
    q.addEventListener('input',draw);
    q.addEventListener('keydown',function(e){
      e.stopPropagation();
      if(e.key==='Escape'){e.preventDefault();overlayDrop(m);}
      else if(e.key==='Enter'){
        e.preventDefault();
        var f=list.querySelector('.vw-opt');
        if(f) f.click();
      }
    });
    draw();
    jnMenuAt(btn,m);
    setTimeout(function(){try{q.focus();}catch(e){}},30);
  }
  /* the types to choose from: fn(id), '' a plain note */
  function jnTypeMenu(btn,page,cur,fn){
    var m=jnMenu('jn-typemenu');
    menuHead(m,'Type');
    function row(ic,words,id,t){
      var r=pjtMenuRow(m,ic,words,function(){fn(id);});
      if(t) jnPaint(r,t.color);
      if(id===cur){r.classList.add('on');r.setAttribute('aria-current','true');}
    }
    row(bic('notes'),'Note, of no type','',null);
    jnTypesOf(page).forEach(function(t){row(bic(t.ic||'notes'),t.name,t.id,t);});
    menuHead(m,'');
    pjtMenuRow(m,bic('settings'),'Edit types',function(){
      jnTypesEdit(page,cur);});
    jnMenuAt(btn,m);
  }

  /* ---- On a card: its type and its first properties, under its title ---- */
  function jnCardProps(words,page,n){
    var t=n.type?jnTypeOf(page,n.type):null,own=jnPropDefsNorm(n.fields);
    if(!t&&!own.length) return;
    var b=jnEl('div','jn-cprops');
    /* a card's type is an icon before its title, not a line of its own over
       its fields (a task's card would be four lines of names before its
       text); a card with no title keeps the line */
    var tt0=words.querySelector('.jn-title');
    if(t&&tt0){
      var ic=jnEl('span','jn-title-ic');
      ic.innerHTML=bic(t.ic||'notes');jnPaint(ic,t.color);
      ic.title=t.name;ic.setAttribute('role','img');ic.setAttribute('aria-label',t.name);
      tt0.insertBefore(ic,tt0.firstChild);
    } else if(t){
      var h=jnEl('div','jn-ctype');
      jnPaint(h,t.color);
      h.innerHTML=bic(t.ic||'notes');h.appendChild(jnEl('span','',t.name));
      b.appendChild(h);
    }
    var shown=0;
    (t?t.props:[]).concat(own).forEach(function(p){
      if(shown>=3) return;
      var s=jnPropSay(p,(n.props||{})[p.id],page);
      if(!s) return;
      shown++;
      var r=jnEl('div','jn-cprop');
      r.dataset.p=p.id;
      r.appendChild(jnEl('span','jn-cprop-n',p.name));
      r.appendChild(jnEl('span','jn-cprop-v',s));
      b.appendChild(r);
    });
    if(!b.firstChild) return;
    var tt=words.querySelector('.jn-title');
    words.insertBefore(b,tt?tt.nextSibling:words.firstChild);
  }

  /* ---- The board by type (59b jnBoard) ------------------------------------ */
  /* down the side of a notes page: the types its notes are of */
  function jnTypeNav(side,nav,count,B,page){
    var ts=jnTypesOf(page).filter(function(t){
      return count({view:'type',ntype:t.id});});
    /* (on a notes page Edit types is on the ribbon, Organise: no heading
       over nothing) */
    var own=B.o.kind!=='page';
    if((ts.length||own)&&!jnSideHead(side,'types','Types',B)){ts=[];own=false;}
    ts.forEach(function(t){
      var b=nav(bic(t.ic||'notes'),t.name,count({view:'type',ntype:t.id}),
        B.st.view==='type'&&B.st.ntype===t.id,function(){B.showType(t.id);},
        'The notes that are of the type '+t.name);
      jnPaint(b,t.color);b.classList.add('jn-nav-type');
    });
    if(own) nav(bic('types'),'Edit types',0,false,function(){jnTypesEdit(page);},
      'Make types, and change their icons, colours and fields');
  }
  /* search's chips, beside the labels' */
  function jnTypeChips(chip,has,B,draw,page){
    jnTypesOf(page).forEach(function(t){
      if(!has(function(n){return n.type===t.id;})&&B.st.ntype!==t.id) return;
      chip(bic(t.ic||'notes'),t.name,B.st.ntype===t.id,function(){
        B.st.ntype=B.st.ntype===t.id?'':t.id;draw();},
        'Only the notes that are of the type '+t.name);
    });
  }
  /* the type a board shows, when it shows one (the side's, or a chip's) */
  function jnBoardType(B,page){
    var id=B.st.ntype||'';
    return id?jnTypeOf(page,id):null;
  }

  /* ---- A type's notes as a table -------------------------------------------
     Title, then the type's properties, then when each was last changed: a
     press on a column's head sorts by it (again, the other way), the row
     under the heads filters, and each cell is written in where it is (a
     link's notes open; Add links another). */
  /* the cell the keyboard is in, read before the board is drawn again */
  function jnTableFocus(list){
    var ae=document.activeElement;
    if(!ae||!list.contains(ae)||!ae.dataset||!ae.dataset.col) return null;
    var sel=null;
    try{sel=ae.selectionStart;}catch(e){sel=null;}
    return {row:ae.dataset.row||'',col:ae.dataset.col,sel:sel};
  }
  function jnTable(list,B,t,items,page,keep){
    B.tbl=B.tbl||{};
    var st=B.tbl[t.id]=B.tbl[t.id]||{by:'',dir:1,f:{}};
    var wrap=jnEl('div','jn-tbl-wrap');
    var top=jnEl('div','jn-tbl-top');
    var head=jnEl('h2','jn-tbl-h');
    jnPaint(head,t.color);
    head.innerHTML=bic(t.ic||'notes');
    head.appendChild(jnEl('span','',t.name));
    top.appendChild(head);
    var cnt=jnEl('span','jn-sec-n');top.appendChild(cnt);
    top.appendChild(jnEl('span','jn-spring'));
    if(!jnRo(page)) top.appendChild(jnBtn(bic('plus'),'New '+t.name.toLowerCase(),
      'A new note of the type '+t.name,function(){jnTypeNew(page,t.id);},
      'jn-tbl-new'));
    top.appendChild(jnBtn(bic('settings'),'Edit '+t.name.toLowerCase(),
      'Change the fields of '+t.name,function(){jnTypesEdit(page,t.id);}));
    wrap.appendChild(top);
    var scroll=jnEl('div','jn-tbl-scroll');
    var tb=jnEl('table','jn-tbl');
    var cols=[{id:'title',name:'Title',k:'title'}].concat(t.props)
      .concat([{id:'at',name:'Edited',k:'at'}]);
    var hr=jnEl('tr'),fr=jnEl('tr','jn-tbl-f');
    cols.forEach(function(c){
      var th=jnEl('th');th.scope='col';
      var b=jnEl('button','jn-tbl-sort');b.type='button';
      b.appendChild(jnEl('span','',c.name));
      if(st.by===c.id){
        b.insertAdjacentHTML('beforeend',bic(st.dir===-1?'down':'up'));
        th.setAttribute('aria-sort',st.dir===-1?'descending':'ascending');
      }
      b.title='Sort by '+c.name+(st.by===c.id?', the other way':'');
      b.addEventListener('click',function(e){
        e.stopPropagation();
        if(st.by===c.id) st.dir=-st.dir; else {st.by=c.id;st.dir=1;}
        B.draw();
      });
      th.appendChild(b);hr.appendChild(th);
      var fc=jnEl('td');
      var flt;
      if(c.k==='tick'||c.k==='choice'){
        flt=jnEl('select','rbn-sel jn-tbl-fi');
        (c.k==='tick'?[['','Any'],['yes','Ticked'],['no','Not ticked']]
          :[['','Any']].concat((c.opts||[]).map(function(w){
            return [w.toLowerCase(),w];})).concat([['-','Not chosen']]))
          .forEach(function(o){var op=jnEl('option','',o[1]);op.value=o[0];
            flt.appendChild(op);});
        flt.value=st.f[c.id]||'';
        flt.addEventListener('change',function(){st.f[c.id]=flt.value;rows();});
      } else if(c.k!=='at'){
        flt=jnEl('input','jn-tbl-fi');flt.type='search';
        flt.placeholder=c.k==='num'?'e.g. >3':'Filter';
        flt.value=st.f[c.id]||'';
        flt.addEventListener('input',function(){st.f[c.id]=flt.value;rows();});
      }
      if(flt){
        flt.setAttribute('aria-label','Filter by '+c.name);
        flt.dataset.col='f:'+c.id;
        flt.addEventListener('keydown',function(e){
          if(e.key==='Escape'&&flt.value){e.preventDefault();flt.value='';
            st.f[c.id]='';rows();}
          e.stopPropagation();
        });
        fc.appendChild(flt);
      }
      fr.appendChild(fc);
    });
    var thead=jnEl('thead');thead.appendChild(hr);thead.appendChild(fr);
    tb.appendChild(thead);
    var body=jnEl('tbody');tb.appendChild(body);
    scroll.appendChild(tb);wrap.appendChild(scroll);
    list.appendChild(wrap);
    function set(x,pid,v){
      var pr=Object.assign({},x.note.props||{});
      if(v==null||v===''||(Array.isArray(v)&&!v.length)) delete pr[pid];
      else pr[pid]=v;
      jnDo(x.page,[{k:'set',ids:[x.note.id],
        f:{props:Object.keys(pr).length?pr:null,at:Date.now()}}]);
    }
    function rows(){
      body.innerHTML='';
      var rs=jnTableRows(items,t,st,page);
      cnt.textContent=rs.length===items.length?items.length+' note'
        +(items.length===1?'':'s'):rs.length+' of '+items.length;
      rs.forEach(function(x){
        var tr=jnEl('tr');tr.dataset.id=x.note.id;
        var ro=jnRo(x.page);
        cols.forEach(function(c){
          var td=jnEl('td','jn-tbl-'+c.k);
          if(c.k==='title'){
            var b=jnEl('button','jn-tbl-open',jnName(x.note));b.type='button';
            b.title='Open “'+jnName(x.note)+'”';
            b.dataset.row=x.note.id;b.dataset.col='title';
            b.addEventListener('click',function(e){
              e.stopPropagation();jnOpen(x.page,x.note.id);});
            td.appendChild(b);
          } else if(c.k==='at'){
            td.textContent=jnWhen(x.note.at);
          } else {
            var el=jnPropInput(c,(x.note.props||{})[c.id],{ro:ro,page:x.page,
              self:x.note.id,set:function(v,typing){if(!typing) set(x,c.id,v);}});
            el.dataset.row=x.note.id;el.dataset.col=c.id;
            td.appendChild(el);
          }
          tr.appendChild(td);
        });
        body.appendChild(tr);
      });
      if(!rs.length){
        var tr=jnEl('tr'),td=jnEl('td','jn-tbl-none',items.length
          ?'No '+t.name.toLowerCase()+' matches':'No notes of the type '+t.name
            +' yet');
        td.colSpan=cols.length;tr.appendChild(td);body.appendChild(tr);
      }
    }
    rows();
    if(keep){
      var sel=keep.col.indexOf('f:')===0?'[data-col="'+keep.col+'"]'
        :'[data-row="'+keep.row+'"][data-col="'+keep.col+'"]';
      var el=wrap.querySelector(sel);
      if(el) try{el.focus({preventScroll:true});
        if(keep.sel!=null&&el.setSelectionRange) el.setSelectionRange(keep.sel,keep.sel);
      }catch(e){}
    }
    /* (design pass 33: how wide the table, rows and all, would be of
       itself, for the calendar beside it -- 59g jnCalFits steps it aside
       for a table that does not fit, as for a Board's columns) */
    if(B.o.kind==='page'){
      tb.style.width='auto';
      var tw=tb.offsetWidth;
      tb.style.width='';
      if(tw&&B.tblW!==tw){B.tblW=tw;if(B.cal) B.cal.draw();}
    }
  }
  /* a new note of a type, over the board: kept once written in */
  function jnTypeNew(page,id){
    if(!page) return;
    var n=jnTplForNew(page,{id:jnId(),title:'',text:'',type:id,
      made:Date.now(),at:Date.now()});
    jnOpen(page,n.id,{note:n,fresh:true,unsaid:true,focus:'title'});
  }

  /* ---- Edit types -----------------------------------------------------------
     The page's types down the left, New type under them; the one chosen on
     the right: its name, icon and colour, and its properties, each named,
     of a kind, its choices for a choice, Delete; Add a property. A starting
     type changed here can go back to how it started; a type made here can
     be deleted, its notes becoming plain notes. Every change is kept as it
     is made, one step of undo each. */
  var jnTypesDlg=null;
  function jnTypesEdit(page,selId){
    if(!page) return;
    if(jnTypesDlg) jnTypesDlg.remove();
    var ro=jnRo(page);
    var sh=jnEl('div','jn-modal jn-types-sh');jnTypesDlg=sh;
    sh.setAttribute('role','dialog');sh.setAttribute('aria-modal','true');
    sh.setAttribute('aria-label','Edit types');
    var box=jnEl('div','jn-types');
    var hd=jnEl('div','jn-types-hd');
    hd.appendChild(jnEl('h3','jn-labs-h','Edit types'));
    hd.appendChild(jnEl('span','jn-spring'));
    hd.appendChild(jnBtn(bic('tick'),'Done','Close (Esc)',shut,'jn-types-done'));
    box.appendChild(hd);
    box.appendChild(jnEl('p','jn-sh-what','A type gives notes shared fields: a '
      +'Task has a Status and a Due date.'));
    var cols=jnEl('div','jn-types-cols');
    var left=jnEl('div','jn-types-list');
    var right=jnEl('div','jn-types-one');
    cols.appendChild(left);cols.appendChild(right);
    box.appendChild(cols);
    var sel=selId||'';
    function types(){return jnTypesOf(page);}
    function cur(){
      var l=types();
      return l.filter(function(t){return t.id===sel;})[0]||l[0]||null;
    }
    function keep(t,more){
      jnTypesKeep(page,jnTypesWith(page,t),more);
      draw();
    }
    function draw(){
      var ae=document.activeElement,fk=ae&&box.contains(ae)&&ae.dataset
        ?ae.dataset.k||'':'';
      var l=types(),t=cur();
      if(t) sel=t.id;
      left.innerHTML='';
      l.forEach(function(x){
        var b=jnEl('button','jn-nav jn-nav-type'+(x.id===sel?' on':''));
        b.type='button';b.innerHTML=bic(x.ic||'notes');
        b.appendChild(jnEl('span','jn-nav-t',x.name));
        var n=jnNotesOf(page).filter(function(q){
          return q.type===x.id&&!q.bin&&!q.tpl;}).length;
        if(n) b.appendChild(jnEl('span','jn-nav-n',String(n)));
        jnPaint(b,x.color);
        b.setAttribute('aria-pressed',String(x.id===sel));
        b.addEventListener('click',function(e){
          e.stopPropagation();sel=x.id;draw();});
        left.appendChild(b);
      });
      if(!ro) left.appendChild(jnBtn(bic('plus'),'New type','Make a type of your own',
        function(){
          var id='t'+Math.random().toString(36).slice(2,8);
          var nt={id:id,name:'New type',ic:'star',color:'green',
            props:[{id:jnPropId(),name:'Notes',k:'text'}]};
          sel=id;keep(nt);
          var f=right.querySelector('.jn-type-name');
          if(f) try{f.focus();f.select();}catch(e){}
        },'jn-types-new'));
      right.innerHTML='';
      if(!t) return;
      var nm=jnEl('input','jn-type-name');nm.type='text';nm.value=t.name;
      nm.setAttribute('aria-label','The type’s name');nm.dataset.k='name';
      nm.disabled=ro;
      nm.addEventListener('change',function(){
        var v=jnLabelOf(nm.value);
        if(!v){nm.value=t.name;return;}
        var c=deep(t);c.name=v;keep(c);
      });
      var r1=jnEl('div','jn-type-row');
      r1.appendChild(jnEl('span','jn-type-lab','Name'));r1.appendChild(nm);
      right.appendChild(r1);
      var r2=jnEl('div','jn-type-row');
      r2.appendChild(jnEl('span','jn-type-lab','Icon'));
      var ics=jnEl('div','jn-type-ics');
      jnTypeIcons().forEach(function(ic){
        var b=jnEl('button','jn-type-ic'+(t.ic===ic?' on':''));b.type='button';
        b.innerHTML=bic(ic);b.title='This icon';
        b.setAttribute('aria-label','Icon '+ic);
        b.setAttribute('aria-pressed',String(t.ic===ic));
        b.disabled=ro;
        b.addEventListener('click',function(e){
          e.stopPropagation();var c=deep(t);c.ic=ic;keep(c);});
        ics.appendChild(b);
      });
      jnPaint(ics,t.color);
      r2.appendChild(ics);right.appendChild(r2);
      var r3=jnEl('div','jn-type-row');
      r3.appendChild(jnEl('span','jn-type-lab','Colour'));
      var sws=jnEl('div','jn-sws');
      jnColors().forEach(function(c){
        var b=jnEl('button','jn-sw'+(c[0]===(t.color||'')?' on':'')+(c[2]?'':' none'));
        b.type='button';b.title=c[1];b.setAttribute('aria-label',c[1]);
        b.setAttribute('aria-pressed',String(c[0]===(t.color||'')));
        if(c[2]) b.style.setProperty('--jn',c[2]);
        b.disabled=ro;
        b.addEventListener('click',function(e){
          e.stopPropagation();var x=deep(t);
          if(c[0]) x.color=c[0]; else delete x.color;keep(x);});
        sws.appendChild(b);
      });
      r3.appendChild(sws);right.appendChild(r3);
      right.appendChild(jnEl('h4','jn-type-sh','Fields'));
      var pl=jnEl('div','jn-type-props');
      t.props.forEach(function(p,i){
        var row=jnEl('div','jn-type-prop');
        /* a field's place among its type's fields (the first three are what
           a card shows) is changed by dragging its grip up or down, or
           Alt+Up and Alt+Down in its name */
        function move(j){
          if(j<0||j>=t.props.length||j===i) return;
          var c=deep(t),m=c.props.splice(i,1)[0];
          c.props.splice(j,0,m);keep(c);
        }
        var gr=jnEl('span','jn-type-grip','⠿');
        gr.title='Drag to move '+p.name+' up or down (or Alt+Up and Alt+Down '
          +'in its name)';
        gr.setAttribute('aria-hidden','true');
        if(!ro) gr.addEventListener('pointerdown',function(e){
          e.preventDefault();
          row.classList.add('is-moving');
          function up(ev){
            document.removeEventListener('pointerup',up,true);
            row.classList.remove('is-moving');
            var j=0;
            $$('.jn-type-prop',pl).forEach(function(r){
              if(r===row) return;
              var b=r.getBoundingClientRect();
              if(ev.clientY>b.top+b.height/2) j++;
            });
            move(j);
          }
          document.addEventListener('pointerup',up,true);
        });
        row.appendChild(gr);
        var pn=jnEl('input','jn-type-pn');pn.type='text';pn.value=p.name;
        pn.setAttribute('aria-label','The field’s name');
        pn.dataset.k='pn:'+p.id;pn.disabled=ro;
        pn.addEventListener('keydown',function(e){
          if(!e.altKey||(e.key!=='ArrowUp'&&e.key!=='ArrowDown')||ro) return;
          e.preventDefault();e.stopPropagation();
          move(i+(e.key==='ArrowUp'?-1:1));
        });
        pn.addEventListener('change',function(){
          var v=jnLabelOf(pn.value);
          if(!v){pn.value=p.name;return;}
          var c=deep(t);c.props[i].name=v;keep(c);
        });
        row.appendChild(pn);
        /* a change that takes the field's values off the notes asks first
           when a note says something for it */
        function lose(title,ok,fn,no){
          var n=jnTypeDropOps(jnNotesOf(page),t.id,[p.id]).length;
          if(!n){fn();return;}
          askYes({title:title,
            what:(n===1?'What one note says':'What '+n+' notes say')
              +' for \u201c'+p.name+'\u201d goes too.',
            ok:ok,cancel:'Cancel',danger:true},function(y){
            if(y===true) fn(); else if(no) no();});
        }
        var ks=jnEl('select','rbn-sel jn-type-pk');
        ks.setAttribute('aria-label','What '+p.name+' holds');
        ks.dataset.k='pk:'+p.id;ks.disabled=ro;
        jnPropKinds().forEach(function(k){
          var op=jnEl('option','',k[1]);op.value=k[0];ks.appendChild(op);});
        ks.value=p.k==='link'&&p.many?'links':p.k;
        ks.addEventListener('change',function(){
          var c=deep(t),q=c.props[i];
          q.k=ks.value==='links'?'link':ks.value;
          if(ks.value==='links') q.many=1; else delete q.many;
          if(q.k==='choice'&&!q.opts) q.opts=['One','Two'];
          if(q.k!=='choice') delete q.opts;
          /* the values a note had are another kind's: taken off */
          if(p.k===q.k){keep(c,[]);return;}
          lose('Change what \u201c'+p.name+'\u201d holds?','Change it',
            function(){keep(c,jnTypeDropOps(jnNotesOf(page),t.id,[p.id]));},
            function(){ks.value=p.k==='link'&&p.many?'links':p.k;});
        });
        row.appendChild(ks);
        row.appendChild(jnBtn(bic('trash'),'Delete','Delete the field “'+p.name
          +'” and what each note says for it',function(){
            lose('Delete the field \u201c'+p.name+'\u201d?','Delete field',
              function(){
                var c=deep(t);c.props.splice(i,1);
                keep(c,jnTypeDropOps(jnNotesOf(page),t.id,[p.id]));
              });
          },'jn-type-pdel'));
        pl.appendChild(row);
        if(p.k==='choice'){
          var oi=jnEl('input','jn-type-opts');oi.type='text';
          oi.value=(p.opts||[]).join(', ');
          oi.placeholder='The choices, with commas between';
          oi.setAttribute('aria-label','The choices for '+p.name
            +', with commas between');
          oi.dataset.k='po:'+p.id;oi.disabled=ro;
          oi.addEventListener('change',function(){
            var c=deep(t);
            c.props[i].opts=oi.value.split(',').map(jnLabelOf).filter(Boolean);
            keep(c);
          });
          var orow=jnEl('div','jn-type-optrow');
          orow.appendChild(jnEl('span','jn-type-lab','Choices'));
          orow.appendChild(oi);
          pl.appendChild(orow);
        }
      });
      if(!t.props.length) pl.appendChild(jnEl('p','jn-none-s','No fields yet'));
      right.appendChild(pl);
      var foot=jnEl('div','jn-type-foot');
      if(!ro) foot.appendChild(jnBtn(bic('plus'),'Add a field',
        'Another field for '+t.name,function(){
          var c=deep(t),id=jnPropId();
          c.props.push({id:id,name:'Field '+(c.props.length+1),k:'text'});
          keep(c);
          var f=right.querySelector('[data-k="pn:'+id+'"]');
          if(f) try{f.focus();f.select();}catch(e){}
        },'jn-type-padd'));
      foot.appendChild(jnEl('span','jn-spring'));
      var d=jnDeckOf(page),mine=jnTypesNorm(d&&d.ntypes);
      var changed=mine.some(function(x){return x.id===t.id;});
      if(t.start&&changed&&!ro) foot.appendChild(jnBtn(bic('undo'),'Reset type',
        'Give '+t.name+' back the name, icon, colour and fields the type '
        +'started with',
        function(){
          var st=jnTypesStart().filter(function(s){return s.id===t.id;})[0];
          var keepIds=st.props.map(function(q){return q.id;});
          var gone=t.props.map(function(q){return q.id;}).filter(function(id){
            return keepIds.indexOf(id)<0;});
          keep(st,gone.length?jnTypeDropOps(jnNotesOf(page),t.id,gone):[]);
        }));
      if(!t.start&&!ro) foot.appendChild(jnBtn(bic('trash'),'Delete type',
        'Delete the type '+t.name+'. Notes of the type stay, as plain notes',
        function(){
          var n=jnNotesOf(page).filter(function(q){return q.type===t.id;}).length;
          askYes({title:'Delete the type '+t.name+'?',
            what:n?(n===1?'The note':'The '+n+' notes')+' of the type '
              +(n===1?'stays':'stay')+', as plain '+(n===1?'note':'notes')
              +' without the type’s fields.'
              :'No note is of this type.',
            ok:'Delete type',cancel:'Keep the type',danger:true},function(y){
            if(y!==true) return;
            var l=jnTypesNorm((jnDeckOf(page)||{}).ntypes).filter(function(x){
              return x.id!==t.id;});
            jnTypesKeep(page,l,jnTypeDropOps(jnNotesOf(page),t.id,null));
            sel='';draw();
          });
        },'jn-type-del'));
      right.appendChild(foot);
      if(fk){
        var back=box.querySelector('[data-k="'+fk+'"]');
        if(back) try{back.focus();}catch(e){}
      }
    }
    function shut(){sh.remove();if(jnTypesDlg===sh) jnTypesDlg=null;jnBoardsDraw();}
    sh.addEventListener('keydown',function(e){
      e.stopPropagation();
      if(e.key==='Escape'&&!e.defaultPrevented){e.preventDefault();shut();}});
    sh.addEventListener('mousedown',function(e){if(e.target===sh) shut();});
    sh.addEventListener('click',function(e){e.stopPropagation();});
    sh.appendChild(box);
    (deckEl.hidden?document.body:deckEl).appendChild(sh);
    draw();
    var f=left.querySelector('.on');
    if(f) try{f.focus();}catch(e){}
  }

  /* ---- the ribbon's (59c jnBoot) ---- */
  function jnTypesBoot(){
    function on(id,fn){
      var b=document.getElementById(id);
      if(b) b.addEventListener('click',function(e){e.stopPropagation();fn(b);});
    }
    on('jn-types-table',function(b){
      if(!jnPageB||!pres) return;
      var m=jnMenu('jn-typemenu');
      menuHead(m,'A type as a table');
      var notes=jnNotesOf(pres.name);
      jnTypesOf(pres.name).forEach(function(t){
        var n=notes.filter(function(q){return q.type===t.id&&jnLive(q)&&!q.tpl;})
          .length;
        var r=pjtMenuRow(m,bic(t.ic||'notes'),t.name,function(){
          jnFoldShut(b);jnPrefSet('view','table');jnPageB.showType(t.id);});
        jnPaint(r,t.color);
        r.appendChild(jnEl('span','jn-due-s',n===1?'1 note':n+' notes'));
      });
      jnMenuAt(b,m);
    });
    on('jn-types-group',function(b){
      jnFoldShut(b);
      jnPrefSet('group',jnPref('group','')==='type'?'':'type');
      jnBoardsDraw();
    });
    on('jn-types-edit',function(b){
      jnFoldShut(b);if(pres) jnTypesEdit(pres.name);});
    /* for the tests: every type a page offers */
    if(window.SemApp) window.SemApp.notesTypes=function(p){
      return deep(jnTypesOf(p||(pres&&pres.name)));};
  }

  /* ---- Templates ----
     A template is a note with `tpl`, its name ('Meeting'): kept on its
     page with the notes, shown only under Templates down the side, written
     in as any note is. What it says becomes a new note's: its title, text
     or checklist, pictures, colour, labels, type and properties. {{date}}
     in any of them is the day in words (weekday, day, month, year), a date
     property's {{date}} is that day, and {{time}} is the time. A template
     with a type is the one a new note of that type starts from; the one
     with `tday` is the daily notes'. The starting templates are this
     file's own (jnTplStart): offered until the page has one of the same
     name, and Add to this page puts a copy there to be changed. */
  function jnTplStart(){
    return [
      {tpl:'Daily note',tday:1,title:'{{date}}',
        text:'Plan\n\nNotes\n\nDone today'},
      {tpl:'Meeting',type:'meeting',title:'Meeting {{date}}',
        props:{date:'{{date}}'},text:'Agenda\n\nNotes\n\nActions'},
      {tpl:'Person',type:'person',title:'',text:'How we met\n\nTo talk about'},
      {tpl:'Book',type:'book',title:'',
        text:'Why I am reading it\n\nWhat I took from it'},
      {tpl:'Idea',type:'idea',title:'',props:{stage:'New'},
        text:'The idea\n\nWhy it matters\n\nNext step'},
      {tpl:'Project',type:'project',title:'',props:{status:'Planned'},
        text:'Goal\n\nSteps\n\nWho is in it'},
      /* Task is a starting type, so it has a starting template */
      {tpl:'Task',type:'task',title:'',props:{status:'To do'},
        text:'What done looks like\n\nSteps'}
    ];
  }
  /* {{date}} and {{time}} filled in. `day` the day a note is of. Pure. */
  function jnTplWords(s,day,now){
    var d=new Date(now||Date.now()),t=jnPad(d.getHours())+':'+jnPad(d.getMinutes());
    return String(s==null?'':s).replace(/\{\{\s*date\s*\}\}/gi,jnDayTitle(day))
      .replace(/\{\{\s*time\s*\}\}/gi,t);
  }
  /* A new note from a template: `n` the note begun (its id, its day, its
     type), `day` the day it is of. Pure but for new ids. */
  function jnTplApply(tpl,n,day,now){
    var o=deep(n);
    day=day||n.day||jnDueStr(now||Date.now(),false);
    var t=jnTplWords(tpl.title||'',day,now).trim();
    if(t) o.title=t;
    if(Array.isArray(tpl.items)){
      o.items=tpl.items.map(function(i){
        var it={id:jnId(),t:jnTplWords(i.t,day,now)};
        if(i.c) it.c=1;
        if(i.l) it.l=1;
        return it;
      });
      delete o.text;delete o.html;
    } else {
      o.text=jnTplWords(tpl.text||'',day,now);
      if(tpl.html) o.html=jnTplWords(tpl.html,day,now); else delete o.html;
      delete o.items;
    }
    if((tpl.pics||[]).length) o.pics=tpl.pics.map(function(p){
      var q=deep(p);q.id=jnId();return q;});
    if(tpl.color) o.color=tpl.color;
    if((tpl.labels||[]).length) o.labels=tpl.labels.slice();
    if(tpl.type&&!o.type) o.type=tpl.type;
    if(tpl.props){
      var pr=Object.assign({},o.props||{});
      Object.keys(tpl.props).forEach(function(k){
        var v=tpl.props[k];
        if(typeof v==='string'){
          v=/^\{\{\s*date\s*\}\}$/i.test(v)?day:jnTplWords(v,day,now);
        }
        if(pr[k]==null) pr[k]=deep(v);
      });
      if(Object.keys(pr).length) o.props=pr;
    }
    delete o.tpl;delete o.tday;
    return o;
  }
  /* the templates a page holds, and the starting ones it has none of the
     name of: [{tpl, page, note}] -- `note` null for a starting one */
  function jnTplAll(page){
    var mine=page?jnNotesOf(page).filter(function(n){return n.tpl&&!n.bin;}):[];
    var names=mine.map(function(n){return n.tpl.toLowerCase();});
    var out=mine.map(function(n){return {tpl:n,page:page,note:n};});
    jnTplStart().forEach(function(t){
      if(names.indexOf(t.tpl.toLowerCase())<0) out.push({tpl:t,page:page,note:null});
    });
    return out;
  }
  /* the daily notes' template of a page, and a type's */
  /* the daily notes' template of a page, and a type's: the page's own
     only. A starting template is used when it is chosen, and is the
     daily notes' or a type's once it is on the page: words nobody asked
     for are not put in every new note. */
  function jnTplDayOf(page){
    var l=jnTplAll(page).filter(function(x){return x.note&&x.tpl.tday;});
    return l.length?l[0].tpl:null;
  }
  function jnTplTypeOf(page,type){
    if(!type) return null;
    var l=jnTplAll(page).filter(function(x){
      return x.note&&x.tpl.type===type&&!x.tpl.tday;});
    return l.length?l[0].tpl:null;
  }
  /* a new daily note, as the page's daily notes' template has it (59g) */
  function jnTplDaily(n,page){
    var t=page?jnTplDayOf(page):null;
    if(!t) return n;
    var o=jnTplApply(t,n,n.day);
    if(!String(o.title||'').trim()) o.title=n.title;
    o.day=n.day;
    return o;
  }
  /* a note of a type, begun as the type's template has it: a new one, or
     an empty one given the type (59h jnEdTypes) */
  function jnTplForNew(page,n){
    var t=jnTplTypeOf(page,n.type);
    return t?jnTplApply(t,n):n;
  }
  /* a new note from a template, over the board: kept when it is closed,
     since it was asked for and already holds the template's words */
  function jnTplNew(page,tpl){
    if(!page||!tpl) return null;
    if(tpl.tday) return jnDayOpen([page],page,jnDayToday());
    var n=jnTplApply(tpl,{id:jnId(),title:'',text:'',made:Date.now(),
      at:Date.now()});
    return jnOpen(page,n.id,{note:n,fresh:true});
  }
  /* a starting template put on the page, to be changed there */
  function jnTplAdd(page,t,open){
    var n=deep(t);
    n.id=jnId();n.made=n.at=Date.now();
    if(n.title==null) n.title='';
    if(!n.items&&n.text==null) n.text='';
    if(n.tday) jnNotesOf(page).forEach(function(q){
      if(q.tday) jnDo(page,[{k:'set',ids:[q.id],f:{tday:null}}],true);});
    jnPut(page,n);
    if(open) jnOpen(page,n.id);
    return n.id;
  }
  /* From a template: the page's, then the starting ones */
  function jnTplMenu(btn,page,ev){
    if(!page) return;
    var m=jnMenu('jn-typemenu jn-tplmenu');
    var all=jnTplAll(page),mine=all.filter(function(x){return x.note;}),
      start=all.filter(function(x){return !x.note;});
    function row(x){
      var t=x.tpl.type?jnTypeOf(page,x.tpl.type):null;
      var r=pjtMenuRow(m,bic(x.tpl.tday?'today':t?(t.ic||'notes'):'template'),
        x.tpl.tpl,function(){jnFoldShut(btn);jnTplNew(page,x.tpl);});
      if(t) jnPaint(r,t.color);
      var say=x.tpl.tday?'Daily notes':t?t.name:'';
      /* (a Person template of the type Person says Person once) */
      if(say&&say!==x.tpl.tpl) r.appendChild(jnEl('span','jn-due-s',say));
    }
    menuHead(m,'New from a template');
    mine.forEach(row);
    if(!mine.length) m.appendChild(jnEl('p','jn-none-s','None of your own yet'));
    if(start.length){menuHead(m,'Starting templates');start.forEach(row);}
    menuHead(m,'');
    pjtMenuRow(m,bic('template'),'Edit templates',function(){
      if(jnPageB&&pres&&pres.name===page) jnPageB.go('tpl');
      else jnOpenPage(page);
    });
    jnMenuAt(btn,m,ev);
  }
  /* over a template being written: its name, and For daily notes */
  function jnTplRow(row,x){
    var n=x.note();
    row.innerHTML='';
    row.hidden=!n.tpl;
    if(!n.tpl) return;
    row.appendChild(jnEl('span','jn-tplrow-l','Template'));
    var i=jnEl('input','jn-tplrow-name');i.type='text';i.value=n.tpl;
    i.setAttribute('aria-label','The template’s name');i.disabled=x.ro;
    i.addEventListener('change',function(){
      var v=jnLabelOf(i.value);
      if(!v){i.value=x.note().tpl;return;}
      x.set('tpl',v);
    });
    i.addEventListener('keydown',function(e){
      if(e.key==='Enter'){e.preventDefault();i.blur();}
      if(e.key!=='Escape') e.stopPropagation();
    });
    row.appendChild(i);
    var d=jnBtn(bic('today'),'For daily notes','Today and the calendar begin each '
      +'day\'s note from this template',function(){
        var on=!x.note().tday,pg=x.page();
        if(on&&pg) jnNotesOf(pg).forEach(function(q){
          if(q.tday&&q.id!==x.note().id)
            jnDo(pg,[{k:'set',ids:[q.id],f:{tday:null}}],true);});
        x.set('tday',on?1:null);
        jnTplRow(row,x);
      },'jn-tplrow-day');
    d.setAttribute('aria-pressed',String(!!n.tday));
    d.disabled=x.ro;
    row.appendChild(d);
    row.appendChild(jnEl('span','jn-tplrow-hint','{{date}} and {{time}} are '
      +'filled in'));
  }
  /* Templates down the side: the page's own as cards, the starting ones
     to add under them (59b draw) */
  function jnTplStrip(list,page){
    var start=jnTplAll(page).filter(function(x){return !x.note;});
    var s=jnEl('section','jn-sec jn-tplstart');
    var h=jnEl('div','jn-sec-h');
    h.appendChild(jnEl('h2','jn-sec-t','Starting templates'));
    s.appendChild(h);
    var row=jnEl('div','jn-tplstart-row');
    start.forEach(function(x){
      var t=x.tpl.type?jnTypeOf(page,x.tpl.type):null;
      var b=jnBtn(bic(x.tpl.tday?'today':t?(t.ic||'notes'):'template'),
        x.tpl.tpl,'Put the template “'+x.tpl.tpl+'” on this page, to change the '
        +'template',
        function(){jnTplAdd(page,x.tpl,true);},'jn-tplstart-b');
      if(t) jnPaint(b,t.color);
      row.appendChild(b);
    });
    if(!start.length) row.appendChild(jnEl('p','jn-none-s',
      'Every starting template is on this page'));
    s.appendChild(row);
    list.appendChild(s);
  }
  function jnTplBoot(){
    var b=document.getElementById('jn-tpl-new');
    if(b) b.addEventListener('click',function(e){
      e.stopPropagation();
      if(pres&&isNotesPage()) jnTplMenu(b,pres.name);
    });
  }
  /* on a template's card, over its words: what it is */
  function jnTplCardLine(words,n){
    if(!n.tpl) return;
    var l=jnEl('div','jn-ctpl');
    l.innerHTML=bic(n.tday?'today':'template');
    l.appendChild(jnEl('span','',n.tpl+(n.tday?', for daily notes':'')));
    words.insertBefore(l,words.firstChild);
  }
  /* A ribbon menu's pop-up is shut once what a press in it opened is open:
     a folded New, Days or Types (at 1100 px, or beside a project's files)
     would leave its pop-up over the note it had opened, and the first Esc
     would shut the pop-up rather than the note. */
  function jnFoldShut(b){
    var fm=b&&b.closest&&b.closest('.rbn-foldmenu');
    if(fm&&!fm.hidden) overlayHide(fm);
  }
