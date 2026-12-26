/* 59j-notes-lists.js: a list of notes that keeps itself up to date.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- A notes list ----
     A block in a note's text that lists the notes matching what it is set
     to (a type, a label or tag, a property's value, a range of days, text)
     in an order (the title, when edited or made, a daily note's day, a
     property), as a list, as cards, or as a table of the type's chosen
     properties. It is drawn again as notes change, a press on a note opens
     it, and Paste in and Link in carry it as its list at that moment.
       Kept as a line of the note's text, <a data-nq="QUERY">Notes
       list</a> (sanitizeRich keeps data-nq on a link, as data-jn), its
       query the fields of a web address (t, l, p, v, d1, d2, q, s, r, w,
       c, pg), so nothing new is kept beside the text. Drawn as a box
       (jnNqBox) on the card, in the note being written and on the page;
       written back to its line by jnBodyOut.
       Entry points: Notes list on a note's page row (beside H1 to Maths,
       where blocks are made), /list and Enter at the start of a line, and
       Change on the box.
       More fields: `x` 1 every note whose field is not the value ("Status
       is not Done"); a link's value "this note", the notes that link to
       the note the list is in ("Assignee is this note"); `w` board, the
       notes in columns by a choice field (`b`, else the type's Status,
       else its first choice). */
  var JN_NQ_KEYS=['t','l','p','v','x','d1','d2','q','s','r','w','b','c','pg'];
  /* a query read from its kept words, every field checked. Pure. */
  function jnNqParse(str){
    var q={},m,re=/(?:^|&)([a-z0-9]{1,3})=([^&]*)/g,s=String(str||'').slice(0,2000);
    while((m=re.exec(s))){
      if(JN_NQ_KEYS.indexOf(m[1])<0||m[1] in q) continue;
      var v='';
      try{v=decodeURIComponent(m[2].replace(/\+/g,' '));}catch(e){continue;}
      q[m[1]]=v.slice(0,200);
    }
    var o={};
    if(jnIdOk(q.t)) o.t=q.t;
    if(q.l&&jnLabelOf(q.l)) o.l=jnLabelOf(q.l);
    if(jnIdOk(q.p)){o.p=q.p;if(q.v) o.v=q.v.trim().slice(0,120);
      if(q.x==='1') o.x=1;}
    if(/^\d{4}-\d\d-\d\d$/.test(q.d1||'')) o.d1=q.d1;
    if(/^\d{4}-\d\d-\d\d$/.test(q.d2||'')) o.d2=q.d2;
    if(q.q&&q.q.trim()) o.q=q.q.replace(/\s+/g,' ').trim();
    if(q.s&&(/^(title|edited|made|day)$/.test(q.s)||jnIdOk(q.s))) o.s=q.s;
    if(q.r==='1') o.r=1;
    if(/^(list|cards|table|board)$/.test(q.w||'')) o.w=q.w;
    if(o.w==='board'&&jnIdOk(q.b)) o.b=q.b;
    var cs=String(q.c||'').split('.').filter(jnIdOk).slice(0,12);
    if(cs.length) o.c=cs;
    if(q.pg==='all') o.pg='all';
    return o;
  }
  /* ...and written: the same fields, in the same order. Pure. */
  function jnNqStr(o){
    o=jnNqParse(jnNqStrRaw(o||{}));
    return jnNqStrRaw(o);
  }
  function jnNqStrRaw(o){
    return JN_NQ_KEYS.filter(function(k){
      var v=o[k];return v!=null&&v!==''&&!(Array.isArray(v)&&!v.length);})
      .map(function(k){
        var v=Array.isArray(o[k])?o[k].join('.'):String(o[k]);
        return k+'='+encodeURIComponent(v);}).join('&');
  }
  /* The lists in a note's words as kept, each query given to fn, which changes
     it and returns true: the label or the choice it names is renamed. True
     when one was. */
  function jnNqRewrite(n,fn){
    var any=false;
    if(!n||!n.html||n.html.indexOf('data-nq=')<0) return false;
    n.html=n.html.replace(/(\bdata-nq=")([^"]*)(")/g,function(m,a,q,z){
      var o=jnNqParse(q.replace(/&amp;/g,'&'));
      if(!fn(o)) return m;
      any=true;
      return a+jnNqStr(o).replace(/&/g,'&amp;')+z;
    });
    return any;
  }
  /* the day a note counts as of: a daily note's day, else the day made */
  function jnNqDay(n){
    return n.day||(n.made?jnDueStr(n.made,false):'');
  }
  /* a property's value, matched as a type's table filters it: Yes or No
     for a tick, a choice by its name, >3, <=1815 or 1987 for a number,
     else the words in it. Pure but for what a link names. */
  function jnNqProp(p,v,w,page,self){
    w=String(w||'').trim().toLowerCase();
    if(!w) return v!=null&&v!==''&&!(Array.isArray(v)&&!v.length);
    /* a link to the note the list is in */
    if(p.k==='link'&&/^this( note)?$/.test(w))
      return !!self&&(Array.isArray(v)?v:[v]).indexOf(self)>=0;
    if(p.k==='tick') return w==='yes'?!!v:w==='no'?!v:true;
    if(p.k==='num'){
      var m=/^([<>]=?|=)?\s*(-?[\d.]+)$/.exec(w);
      if(m&&typeof v==='number'){
        var x=+m[2];
        return m[1]==='<'?v<x:m[1]==='<='?v<=x:m[1]==='>'?v>x
          :m[1]==='>='?v>=x:v===x;
      }
      return false;
    }
    if(p.k==='choice') return String(v==null?'':v).toLowerCase()===w;
    return jnPropSay(p,v,page).toLowerCase().indexOf(w)>=0;
  }
  /* the notes a list shows: [{page, note}] of `list` (every note it may
     show), filtered and sorted as `q` says; `self` the note it is in, not
     shown; `types` the page's types. Pure but for jnPropSay. */
  function jnNqPick(list,q,self,types){
    types=types||[];
    var t=q.t?types.filter(function(x){return x.id===q.t;})[0]:null;
    var prop=t&&q.p?t.props.filter(function(x){return x.id===q.p;})[0]:null;
    var out=(list||[]).filter(function(g){
      var n=g.note;
      if(!jnLive(n)||n.tpl||n.id===self) return false;
      if(q.t&&(n.type||'note')!==q.t) return false;
      if(q.l&&!(n.labels||[]).some(function(l){
        return l===q.l||l.indexOf(q.l+'/')===0;})) return false;
      if(prop){
        var hit=jnNqProp(prop,(n.props||{})[prop.id],q.v,g.page,self);
        if(q.x?hit:!hit) return false;               /* is not */
      }
      var d=jnNqDay(n);
      if(q.d1&&!(d&&d>=q.d1)) return false;
      if(q.d2&&!(d&&d<=q.d2)) return false;
      return jnMatch(n,q.q);
    });
    var s=q.s||'edited',sp=null;
    if(!/^(title|edited|made|day)$/.test(s))
      types.forEach(function(x){x.props.forEach(function(p){
        if(p.id===s&&!sp) sp=p;});});
    function key(g){
      var n=g.note;
      if(s==='title') return jnName(n).toLowerCase();
      if(s==='edited') return -(n.at||0);
      if(s==='made') return -(n.made||0);
      if(s==='day') return n.day?'~'+String(99999999-(+n.day.replace(/-/g,''))):'';
      if(!sp) return '';
      var v=(n.props||{})[sp.id];
      if(sp.k==='num') return typeof v==='number'?v:null;
      if(sp.k==='tick') return v?0:1;
      if(sp.k==='date') return typeof v==='string'?v:'';
      return jnPropSay(sp,v,g.page).toLowerCase();
    }
    var keyed=out.map(function(g,i){return {g:g,i:i,k:key(g)};});
    keyed.sort(function(a,b){
      var ae=a.k==null||a.k==='',be=b.k==null||b.k==='';
      if(ae!==be) return ae?1:-1;           /* the empty ones last */
      var c=typeof a.k==='number'&&typeof b.k==='number'?a.k-b.k
        :String(a.k).localeCompare(String(b.k));
      return (c&&q.r?-c:c)||a.i-b.i;
    });
    return keyed.map(function(x){return x.g;});
  }
  /* the notes a list on `page` may show: that page's, or (pg all) the
     project's notes pages' */
  function jnNqList(q,page){
    var pages=q.pg==='all'?jnLinkPages(page):[page];
    var out=[];
    pages.forEach(function(p){
      if(!p) return;
      jnNotesOf(p).forEach(function(n){out.push({page:p,note:n});});
    });
    return out;
  }
  function jnNqRun(q,page,self){
    return jnNqPick(jnNqList(q,page),q,self,page?jnTypesOf(page):[]);
  }
  /* what a list is set to, in words */
  function jnNqSay(q,page){
    var types=page?jnTypesOf(page):[],
      t=q.t?types.filter(function(x){return x.id===q.t;})[0]:null,
      parts=[t?(t.name+(t.name.slice(-1)==='s'?'':'s')):'Notes'];
    if(q.pg==='all') parts[0]+=' of every notes page';
    if(q.l) parts.push('labelled '+q.l);
    var prop=t&&q.p?t.props.filter(function(x){return x.id===q.p;})[0]:null;
    if(prop) parts.push(q.v?'whose '+prop.name+(q.x?' is not ':' is ')+q.v
      :(q.x?'with no ':'with a ')+prop.name);
    if(q.d1&&q.d2) parts.push('from '+jnDayTitle(q.d1,true)+' to '+jnDayTitle(q.d2,true));
    else if(q.d1) parts.push('from '+jnDayTitle(q.d1,true));
    else if(q.d2) parts.push('up to '+jnDayTitle(q.d2,true));
    if(q.q) parts.push('with the words “'+q.q+'”');
    var s=q.s||'edited',sn={title:'title',edited:'when edited',made:'when made',
      day:'day'}[s];
    if(!sn) types.forEach(function(x){x.props.forEach(function(p){
      if(p.id===s&&!sn) sn=p.name;});});
    parts.push('by '+(sn||'when edited')+(q.r?', reversed':''));
    return parts.join(', ');
  }
  /* ---- drawn ---------------------------------------------------------------- */
  /* the box a list is drawn as. `page` the notes page it is on, `self` the
     note it is in, `edit` in words being written (Change, one thing in
     them) */
  function jnNqBox(str,page,self,edit){
    var box=jnEl('div','jn-nq');
    box.setAttribute('data-nq',jnNqStr(jnNqParse(str)));
    if(edit) box.setAttribute('contenteditable','false');
    box.__jnNq={page:page,self:self,edit:!!edit};
    jnNqFill(box);
    return box;
  }
  /* what is inside a box, drawn again in place (the box stays the node the
     browser's undo knows, as an embed's) */
  function jnNqFill(box){
    var o=box.__jnNq||(box.__jnNq={}),q=jnNqParse(box.getAttribute('data-nq'));
    if(!o.page){
      var c=box.closest&&box.closest('.jn-card');
      if(c){o.page=c.dataset.page;o.self=c.dataset.id;}
      /* (a card's words are dressed before the card is put together: the
         list is drawn again once it is in its card) */
      else if(!box.isConnected&&!o.later){
        o.later=1;
        requestAnimationFrame(function(){o.later=0;if(box.isConnected) jnNqFill(box);});
      }
    }
    var hits=o.page?jnNqRun(q,o.page,o.self):[];
    box.__jnSig=JSON.stringify([box.getAttribute('data-nq'),hits.map(function(g){
      return [g.note.id,jnName(g.note),g.note.at||0,g.note.props||0];})]);
    var w=q.w||'list',kids=[];
    var head=jnEl('div','jn-nq-h');
    head.innerHTML=bic(w==='table'?'table':w==='cards'?'grid':w==='board'?'kanban'
      :'menu');
    var say=jnEl('span','jn-nq-say',jnNqSay(q,o.page));
    head.appendChild(say);
    head.appendChild(jnEl('span','jn-nq-n',hits.length+' note'+(hits.length===1?'':'s')));
    if(o.edit){
      var ch=jnBtn(bic('settings'),'Change','What this list shows, and how',
        function(){jnNqAsk(box);},'jn-nq-ch');
      ch.addEventListener('mousedown',function(e){e.preventDefault();});
      head.appendChild(ch);
    }
    kids.push(head);
    var from=o.self?{page:o.page,id:o.self}:null;
    function opener(g,el){
      el.addEventListener('mousedown',function(e){e.preventDefault();});
      el.addEventListener('click',function(e){
        e.preventDefault();e.stopPropagation();jnFollowNote(g.note.id,from);});
    }
    var shown=hits.slice(0,50),body;
    if(!hits.length) body=jnEl('p','jn-none-s','No notes match this list yet');
    else if(w==='table') body=jnNqTable(shown,q,o.page,opener);
    else if(w==='board'&&(body=jnNqBoard(shown,q,o.page,opener))){}
    else if(w==='cards'){
      body=jnEl('div','jn-nq-cards');
      shown.forEach(function(g){
        var b=jnEl('button','jn-nq-card');b.type='button';
        b.appendChild(jnEl('span','jn-nq-ct',jnName(g.note)));
        var l=jnWords(g.note).split('\n').filter(function(x){return x.trim();})
          [String(g.note.title||'').trim()?0:1]||'';
        if(l) b.appendChild(jnEl('span','jn-nq-cw',l.slice(0,140)));
        jnPaint(b,g.note.color);
        opener(g,b);body.appendChild(b);
      });
    } else {
      /* (a list, and a board with no choice to make columns of) */
      body=jnEl('ul','jn-nq-list');
      shown.forEach(function(g){
        var li=jnEl('li'),b=jnEl('button','jn-nq-a');b.type='button';
        var t=jnTypeOf(g.page,g.note.type);
        b.innerHTML=bic(t?(t.ic||'notes'):g.note.items?'checklist':'notes');
        b.appendChild(jnEl('span','',jnName(g.note)));
        opener(g,b);li.appendChild(b);
        var sub=jnNqSub(g,q);
        if(sub) li.appendChild(jnEl('span','jn-nq-s',sub));
        body.appendChild(li);
      });
    }
    kids.push(body);
    if(hits.length>shown.length) kids.push(jnEl('p','jn-none-s','and '
      +(hits.length-shown.length)+' more'));
    jnQuiet(box,function(){box.replaceChildren.apply(box,kids);});
  }
  /* A list as a board: columns by a choice field of its type (the one
     asked for, else Status, else the first), each note a card opening it;
     null when the list has no type or the type no choice. */
  function jnNqBoard(hits,q,page,opener){
    var t=q.t?jnTypeOf(page,q.t):null;
    var ch=t?t.props.filter(function(x){return x.k==='choice';}):[];
    var p=ch.filter(function(x){return x.id===q.b;})[0]||jnStatusField(t)||ch[0];
    if(!p) return null;
    var cols=jnKbCols({key:'f:'+t.id+':'+p.id,type:t,prop:p},page,hits);
    var wrap=jnEl('div','jn-nq-board');
    cols.forEach(function(c){
      var k=jnEl('div','jn-nq-col');
      var h=jnEl('div','jn-nq-colh');
      h.appendChild(jnEl('span','jn-nq-colt',c.words));
      h.appendChild(jnEl('span','jn-sec-n',String(c.items.length)));
      k.appendChild(h);
      c.items.forEach(function(g){
        var b=jnEl('button','jn-nq-card');b.type='button';
        b.appendChild(jnEl('span','jn-nq-ct',jnName(g.note)));
        var key=jnKeyOf(g.note,g.page);
        if(key) b.appendChild(jnEl('span','jn-ckey',key));
        jnPaint(b,g.note.color);
        opener(g,b);k.appendChild(b);
      });
      wrap.appendChild(k);
    });
    return wrap;
  }
  /* what a list's row says beside a note's name: what it is sorted by */
  function jnNqSub(g,q){
    var n=g.note,s=q.s||'edited';
    if(s==='edited') return 'Edited '+jnWhen(n.at);
    if(s==='made') return 'Made '+jnWhen(n.made);
    if(s==='day') return n.day?jnDayTitle(n.day,true):'';
    if(s==='title') return (n.labels||[]).join(', ');
    var t=jnTypeOf(g.page,n.type),p=t?t.props.filter(function(x){
      return x.id===s;})[0]:null;
    return p?jnPropSay(p,(n.props||{})[p.id],g.page):'';
  }
  /* a list as a table: the title, the type's properties chosen, Edited */
  function jnNqTable(hits,q,page,opener){
    var t=q.t?jnTypeOf(page,q.t):null,
      cols=t?t.props.filter(function(p){
        return !q.c||q.c.indexOf(p.id)>=0;}):[];
    var tb=jnEl('table','jn-nq-tbl'),hr=jnEl('tr');
    ['Title'].concat(cols.map(function(p){return p.name;})).concat(['Edited'])
      .forEach(function(h){hr.appendChild(jnEl('th','',h));});
    var th=jnEl('thead');th.appendChild(hr);tb.appendChild(th);
    var bd=jnEl('tbody');
    hits.forEach(function(g){
      var tr=jnEl('tr'),td=jnEl('td'),b=jnEl('button','jn-nq-a');b.type='button';
      b.textContent=jnName(g.note);opener(g,b);td.appendChild(b);tr.appendChild(td);
      cols.forEach(function(p){
        tr.appendChild(jnEl('td','',jnPropSay(p,(g.note.props||{})[p.id],g.page)));});
      tr.appendChild(jnEl('td','jn-nq-at',jnWhen(g.note.at)));
      bd.appendChild(tr);
    });
    tb.appendChild(bd);
    var wrap=jnEl('div','jn-nq-tw');wrap.appendChild(tb);
    return wrap;
  }
  /* the lists in some drawn words, as boxes (as embeds are: jnEmbDress) */
  function jnNqDress(el,o,edit){
    $$('a[data-nq]',el).forEach(function(a){
      if(a.closest('.jn-nq')) return;
      var line=a.parentNode;
      while(line&&line!==el&&line.parentNode!==el&&!/^(LI|P|DIV)$/.test(line.tagName))
        line=line.parentNode;
      var box=jnNqBox(a.getAttribute('data-nq'),o&&o.page,o&&o.self,edit);
      if(line&&line!==el&&line.textContent.trim()===a.textContent.trim())
        jnBoxLine(el,line,box);
      else a.parentNode.replaceChild(box,a);
    });
  }
  /* every list on screen, drawn again where what it shows has changed
     (jnChanged) */
  function jnNqRefresh(){
    $$('.jn-nq').forEach(function(box){
      if(!box.isConnected) return;
      var was=box.__jnSig;
      var o=box.__jnNq||{},q=jnNqParse(box.getAttribute('data-nq'));
      if(!o.page){var c=box.closest('.jn-card');if(c) o.page=c.dataset.page;
        if(c) o.self=c.dataset.id;}
      var hits=o.page?jnNqRun(q,o.page,o.self):[];
      var sig=JSON.stringify([box.getAttribute('data-nq'),hits.map(function(g){
        return [g.note.id,jnName(g.note),g.note.at||0,g.note.props||0];})]);
      if(sig!==was) jnNqFill(box);
    });
  }
  /* ---- set ---------------------------------------------------------------- */
  /* what a list shows, asked: the box's query changed where it stands */
  function jnNqAsk(box,done){
    var o=box.__jnNq||{},page=o.page||(pres&&isNotesPage()?pres.name:'');
    var q=jnNqParse(box.getAttribute('data-nq'));
    var types=page?jnTypesOf(page):[];
    var labs=[];
    jnLinkPages(page).forEach(function(p){
      jnLabelsOf(p).forEach(function(l){if(labs.indexOf(l)<0) labs.push(l);});});
    var rows=[
      {k:'pg',label:'Notes of',type:'select',value:q.pg||'',
        options:[['','This notes page'],['all','Every notes page in the project']]},
      {k:'t',label:'Type',type:'select',value:q.t||'',
        options:[['','Any type']].concat(types.map(function(t){
          return [t.id,t.name];}))},
      {k:'l',label:'Label or tag',type:'select',value:q.l||'',
        options:[['','Any label']].concat(labs.map(function(l){return [l,l];}))}];
    /* (one notes page is no choice of pages) */
    if(q.pg!=='all'&&jnLinkPages(page).length<2) rows.shift();
    types.forEach(function(t){
      if(!t.props.length) return;
      rows.push({k:'p_'+t.id,label:'Field',type:'select',
        value:q.t===t.id?q.p||'':'',
        options:[['','Any']].concat(t.props.map(function(p){return [p.id,p.name];})),
        when:function(v){return v.t===t.id;}});
    });
    rows.push({k:'v',label:'Is',value:q.v||'',
      placeholder:'Yes, No, >3, a choice, words, or this note',
      note:'For a link field, “this note” means notes linking here',
      when:function(v){return !!(v.t&&v['p_'+v.t]);}});
    rows.push({k:'x',label:'Is not (every note but these)',type:'check',
      value:!!q.x,when:function(v){return !!(v.t&&v['p_'+v.t]);}});
    /* picked from the browser's calendar, as a reminder's day is; one half
       typed, or the days the wrong way round, is reported and the question
       stays (askText's check) */
    rows.push({k:'d1',label:'From the day',type:'date',value:q.d1||'',
      note:'A daily note’s day, or the day a note was made'});
    rows.push({k:'d2',label:'To the day',type:'date',value:q.d2||''});
    rows.push({k:'q',label:'With the words',value:q.q||''});
    var sorts=[['edited','Last edited, newest first'],
      ['made','Date made, newest first'],['title','Title, A to Z'],
      ['day','Day, newest first']];
    types.forEach(function(t){t.props.forEach(function(p){
      sorts.push([p.id,p.name+' ('+t.name+')']);});});
    rows.push({k:'s',label:'Sort by',type:'select',value:q.s||'edited',
      options:sorts});
    rows.push({k:'r',label:'Reverse order',type:'check',value:!!q.r});
    rows.push({k:'w',label:'Show as',type:'select',value:q.w||'list',
      options:[['list','A list'],['cards','Cards'],['table','A table'],
        ['board','A board, in columns']]});
    types.forEach(function(t){
      var ch=t.props.filter(function(p){return p.k==='choice';});
      if(!ch.length) return;
      rows.push({k:'b_'+t.id,label:'Columns by',type:'select',
        value:q.t===t.id&&q.b?q.b:(jnStatusField(t)||ch[0]).id,
        options:ch.map(function(p){return [p.id,p.name];}),
        when:function(v){return v.w==='board'&&v.t===t.id;}});
    });
    types.forEach(function(t){t.props.forEach(function(p){
      rows.push({k:'c_'+t.id+'_'+p.id,label:'Column: '+p.name,type:'check',
        value:!q.c||q.t!==t.id||q.c.indexOf(p.id)>=0,
        when:function(v){return v.w==='table'&&v.t===t.id;}});});});
    askText({title:'Live list of notes',ok:'Show',okIc:'menu',rows:rows,
      what:'The notes this list shows, kept up to date as they change',
      check:function(v){
        return v.d1&&v.d2&&v.d1>v.d2
          ?{k:'d2',say:'To the day is before From the day'}:null;}},
      function(v){
        if(!v){if(done) done(false);return;}
        var n={pg:v.pg,t:v.t,l:v.l,p:v.t?v['p_'+v.t]||'':'',v:v.v,
          x:v.t&&v['p_'+v.t]&&v.x?'1':'',d1:v.d1,
          d2:v.d2,q:v.q,s:v.s,r:v.r?'1':'',w:v.w,
          b:v.w==='board'&&v.t?v['b_'+v.t]||'':''};
        var t=types.filter(function(x){return x.id===v.t;})[0];
        if(t&&v.w==='table'){
          var cs=t.props.filter(function(p){return v['c_'+t.id+'_'+p.id];})
            .map(function(p){return p.id;});
          if(cs.length<t.props.length) n.c=cs.length?cs:['-'];
        }

        /* (what it shows is the box's, not a step of the words' undo: the
           list put in is that step, and Ctrl+Z takes the list out) */
        jnQuiet(box,function(){box.setAttribute('data-nq',jnNqStr(n));});
        jnNqFill(box);
        /* (kept: the words it is in hear of the change) */
        var ed=box.closest('.jn-ed-body');
        if(ed) ed.dispatchEvent(new Event('input',{bubbles:true}));
        if(done) done(true);
      });
  }
  /* a list put in at the caret of words being written, on a line of its
     own, and asked what it shows; taken out again if that is not answered.
     By the browser's own insert, so Ctrl+Z takes it back. */
  function jnNqPut(body,o){
    if(!body||!body.isContentEditable) return;
    var s=getSelection();
    if(document.activeElement!==body||!s.rangeCount
       ||!body.contains(s.getRangeAt(0).startContainer)){
      try{body.focus();s=getSelection();s.selectAllChildren(body);
        s.collapseToEnd();}catch(e){}
    }
    var had=$$('.jn-nq',body),made=jnNqBox('s=edited',o.page,o.self,true);
    jnEdStep(body,function(){
      try{document.execCommand('insertHTML',false,jnBoxHtml(body,made.outerHTML));}
      catch(e){}
    });
    var box=$$('.jn-nq',body).filter(function(b){return had.indexOf(b)<0;})[0];
    if(!box) return;
    box.__jnNq={page:o.page,self:o.self,edit:true};
    jnNqFill(box);
    jnNqAsk(box,function(ok){
      if(ok||!box.isConnected) return;
      box.remove();
      body.dispatchEvent(new Event('input',{bubbles:true}));
    });
  }
  /* /list and Enter at the start of a line of a note's page */
  function jnNqSlash(body,o,e){
    var line=jnLineAt(body);
    if(!line||line.tagName==='LI'||!/^\/list\s*$/.test(line.textContent)) return false;
    e.preventDefault();e.stopPropagation();
    var r=document.createRange();r.selectNodeContents(line);
    var s=getSelection();s.removeAllRanges();s.addRange(r);
    document.execCommand('delete');
    jnNqPut(body,o);
    return true;
  }
  /* ---- carried: as its list at this moment (Paste in, Link in) ----------- */
  /* The notes a note's lists pick now, and their names, as text: a box
     linked to the note (Link in) is drawn again when a list picks other
     notes or one it picks is renamed. 59d jnSig follows only the note's
     own text, so a list linked into a slide would go stale. A logbook's
     linked paragraphs are compared as they are drawn (jnLbFollow). */
  function jnNqSig(n){
    var h=String(n&&n.html||'');
    if(h.indexOf('data-nq=')<0) return '';
    var gq=jnFind(n.id),out=[];
    jnNqExpand(parasFrom({k:'text'},n.text||'',h),gq&&gq.page,n.id)
      .forEach(function(p){if(p.list) out.push(p.h);});
    return '\u0001'+out.join('\u0002');
  }
  /* paragraphs of a note, as they go into a document: a list's line is a
     bulleted line for each note it shows now, its name a link to it */
  function jnNqExpand(ps,page,self){
    var out=[];
    (ps||[]).forEach(function(p){
      var m=/^\s*<a\b[^>]*\bdata-nq="([^"]*)"[^>]*>[\s\S]*?<\/a>\s*$/.exec(p.h||'');
      if(!m){out.push(p);return;}
      var q=jnNqParse(m[1].replace(/&amp;/g,'&'));
      var hits=page?jnNqRun(q,page,self):[];
      if(!hits.length){out.push(paraNew({},esc('No notes match this list yet')));return;}
      hits.slice(0,200).forEach(function(g){
        out.push(paraNew({list:'bullet'},jnLinkHtml(g.note.id,jnName(g.note))));});
    });
    return out;
  }
