/* 59b-notes-board.js: the notes as cards, and a note being written.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Small pieces ---------------------------------------------------- */
  function jnEl(tag,cls,words){
    var e=document.createElement(tag);
    if(cls) e.className=cls;
    if(words!=null) e.textContent=words;
    return e;
  }
  /* What a card says to a screen reader: its title, and also what the eye
     sees: pinned, its type and key, a checklist's ticks, its labels and its
     reminder. */
  var jnSecN=0;
  function jnCardSay(page,n){
    var w=[jnName(n)];
    if(n.pin&&!n.bin) w.push('pinned');
    var t=n.type&&typeof jnTypeOf==='function'?jnTypeOf(page,n.type):null;
    if(t){
      var k=typeof jnKeyOf==='function'?jnKeyOf(n,page):'';
      w.push(t.name+(k?' '+k:''));
    }
    if(n.items&&n.items.length) w.push(n.items.filter(function(i){
      return i.c;}).length+' of '+n.items.length+' ticked');
    var ls=n.labels||[];
    if(ls.length) w.push('labelled '+(ls.length>1?ls.slice(0,-1).join(', ')
      +' and '+ls[ls.length-1]:ls[0]));
    if(n.due&&typeof jnDueSay==='function') w.push('reminder '+jnDueSay(n.due));
    if(n.arch&&!n.bin) w.push('archived');
    if(n.bin) w.push(jnBinWhen(n.bin).toLowerCase());
    if(n.fold) w.push('collapsed to its heading');
    return w.join(', ');
  }
  /* (design pass 42: the words searched for, marked in the notes found --
     each card had to be read for them) */
  function jnMarkHits(root,q){
    q=String(q||'').trim();
    if(!q) return;
    var lq=q.toLowerCase();
    $$('.jn-card .jn-words',root).forEach(function(w){
      var tw=document.createTreeWalker(w,NodeFilter.SHOW_TEXT,null),ts=[],t;
      while((t=tw.nextNode())){
        var pe=t.parentNode;
        if(t.nodeValue.toLowerCase().indexOf(lq)>=0
           &&!(pe&&pe.closest&&pe.closest('input,textarea,select,button,mark')))
          ts.push(t);
      }
      ts.forEach(function(t){
        var s=t.nodeValue,ls=s.toLowerCase(),i=0,j,
          f=document.createDocumentFragment();
        while((j=ls.indexOf(lq,i))>=0){
          if(j>i) f.appendChild(document.createTextNode(s.slice(i,j)));
          f.appendChild(jnEl('mark','jn-hit',s.slice(j,j+q.length)));
          i=j+q.length;
        }
        if(i<s.length) f.appendChild(document.createTextNode(s.slice(i)));
        t.parentNode.replaceChild(f,t);
      });
    });
  }
  /* when a note put in the bin at `at` is deleted (59c deletes a note 30
     days on) */
  function jnBinWhen(at){
    var d=Math.ceil((at+30*86400000-Date.now())/86400000);
    return d<=0?'Deleted today':d===1?'Deleted tomorrow':'Deleted in '+d+' days';
  }
  function jnBtn(icon,label,title,fn,cls){
    var b=jnEl('button','dbtn rbn-sm jn-btn'+(cls?' '+cls:''));
    b.type='button';
    b.innerHTML=icon;
    if(label) b.appendChild(jnEl('span','',label));
    if(title) b.title=title;
    if(!label) b.setAttribute('aria-label',title);
    /* a press here counts as a press off any menu open elsewhere, though it
       stops its click: the menus' owner hears every press that stops its
       click (45-images pressLate) */
    b.addEventListener('click',function(e){e.stopPropagation();fn(b,e);});
    return b;
  }
  /* What a saved view shows (its layout, order, groups) lies over this
     browser's own choices while the view is open (59l jnViewOpen), so
     leaving it brings them back. A choice made meanwhile is the person's. */
  var jnOver=null;
  function jnPref(k,d){
    if(jnOver&&jnOver.hasOwnProperty(k)) return jnOver[k]||d||'';
    try{return localStorage.getItem('junoview:notes-'+k)||d||'';}
    catch(e){return d||'';}
  }
  function jnPrefSet(k,v){
    if(jnOver) delete jnOver[k];
    try{localStorage.setItem('junoview:notes-'+k,v);}catch(e){}
  }
  function jnPaint(e,color){
    var c=jnColor(color);
    e.classList.toggle('jn-col',!!c[2]);
    if(c[2]) e.style.setProperty('--jn',c[2]);
    else e.style.removeProperty('--jn');
  }
  /* Does anything in a row (the board's bar, the take-a-note row, the
     selection's bar) reach past its end? Its end is inside its padding:
     the bar's padding is the board's margin, and what is drawn there is
     cut off by the board's edge, which scrollWidth does not see. */
  function jnRowOver(row){
    var r=row.getBoundingClientRect(),cs=getComputedStyle(row),
      end=r.right-(parseFloat(cs.paddingRight)||0)
        -(parseFloat(cs.borderRightWidth)||0)+1;
    return [].some.call(row.children,function(k){
      return k.offsetParent!==null&&k.getBoundingClientRect().right>end;});
  }
  function jnMenu(cls){
    var m=jnEl('div','sh-menu sht-menu jn-menu'+(cls?' '+cls:''));
    m.addEventListener('keydown',keysHeld);
    return m;
  }
  function jnMenuAt(btn,m,ev){
    /* a tick later: an overlay shown from a click is otherwise closed by
       that same click reaching the document */
    setTimeout(function(){
      if(btn&&!btn.isConnected&&!ev) return;
      pjtMenuAt(m,ev||null,ev?null:btn);
      /* A long menu is shown whole where the window has room: a note's
         right-click menu has nineteen rows, and holding it to 72% of the
         window height would scroll it with Delete under the fold. Measured
         once drawn. */
      /* (only a menu opened at the pointer: one hanging from its button
         moved up over the button, and a second press on the button -- the
         calendar's, to shut it -- landed on the menu) */
      if(ev) requestAnimationFrame(function(){
        if(!m.isConnected||m.hidden||m.style.position!=='fixed') return;
        if(m.scrollHeight>m.clientHeight+1) m.style.maxHeight=(innerHeight-16)+'px';
        var r=m.getBoundingClientRect();
        /* above the pointer where it does not fit below, as a system menu
           opens; moved up only as far as it must otherwise */
        if(ev.clientY+r.height+8>innerHeight){
          var up=ev.clientY-r.height-2;
          m.style.top=(up>=8?up:Math.max(8,innerHeight-8-r.height))+'px';
          r=m.getBoundingClientRect();
        }
        /* and never a row under the pointer: a second press would choose it */
        if(ev.clientY>=r.top&&ev.clientY<=r.bottom&&ev.clientX>=r.left
           &&ev.clientX<=r.right){
          var lx=ev.clientX+3;
          if(lx+r.width>innerWidth-8) lx=ev.clientX-r.width-3;
          m.style.left=Math.max(8,lx)+'px';
        }
      });
    },0);
  }
  /* words on a card with their web addresses made links */
  function jnLinkify(el){
    var w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT),n,todo=[];
    while((n=w.nextNode())){
      if(n.parentNode.closest&&n.parentNode.closest('a')) continue;
      if(/\b(https?:\/\/|www\.)/i.test(n.nodeValue)) todo.push(n);
    }
    todo.forEach(function(t){
      var re=/\b(?:https?:\/\/|www\.)[^\s<>"']+[^\s<>"'.,;:!?)\]]/gi;
      var s=t.nodeValue,at=0,m,f=document.createDocumentFragment();
      while((m=re.exec(s))){
        if(m.index>at) f.appendChild(document.createTextNode(s.slice(at,m.index)));
        var a=jnEl('a','',m[0]);
        a.href=/^www\./i.test(m[0])?'https://'+m[0]:m[0];
        f.appendChild(a);
        at=m.index+m[0].length;
      }
      if(at<s.length) f.appendChild(document.createTextNode(s.slice(at)));
      t.parentNode.replaceChild(f,t);
    });
    $$('a[href]',el).forEach(function(a){
      a.target='_blank';a.rel='noopener noreferrer';
      a.addEventListener('click',function(e){e.stopPropagation();});
    });
    if(typeof jnNlDress==='function') jnNlDress(el,false);
    if(typeof jnTagDress==='function') jnTagDress(el);
    if(typeof jnEmbDress==='function') jnEmbDress(el,null,false);
    if(typeof jnNqDress==='function') jnNqDress(el,null,false);
  }
  /* A press is let finish before anything is drawn again: a card taken
     away between a press and its release never hears the click. */
  var jnDown=false,jnAfter=[];
  function jnPressBoot(){
    document.addEventListener('pointerdown',function(){jnDown=true;},true);
    function up(){
      if(!jnDown) return;
      jnDown=false;
      setTimeout(function(){
        var l=jnAfter;jnAfter=[];
        l.forEach(function(fn){fn();});
      },0);
    }
    ['pointerup','pointercancel','dragend','drop'].forEach(function(k){
      document.addEventListener(k,up,true);});
    window.addEventListener('blur',up);
  }
  function jnAfterPress(fn){
    if(!jnDown) return false;
    if(jnAfter.indexOf(fn)<0) jnAfter.push(fn);
    return true;
  }
  function jnWhen(ms){
    if(!ms) return '';
    var d=new Date(ms),now=new Date();
    var o=jnDayOf(ms)===jnDayOf(+now)?{hour:'2-digit',minute:'2-digit'}
      :d.getFullYear()===now.getFullYear()
        ?{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'}
        :{day:'numeric',month:'short',year:'numeric'};
    return d.toLocaleString([],o);
  }

  /* ---- The pop-ups: colour, labels, reminder ----------------------------- */
  function jnColorMenu(btn,cur0,fn){
    var m=jnMenu('jn-colors');
    menuHead(m,'Colour');
    var g=jnEl('div','jn-sws');
    jnColors().forEach(function(c){
      var b=jnEl('button','jn-sw'+(c[0]===(cur0||'')?' on':'')+(c[2]?'':' none'));
      b.type='button';b.title=c[1];b.setAttribute('aria-label',c[1]);
      b.setAttribute('aria-pressed',String(c[0]===(cur0||'')));
      if(c[2]) b.style.setProperty('--jn',c[2]);
      b.addEventListener('click',function(e){
        e.stopPropagation();overlayDrop(m);fn(c[0]);});
      g.appendChild(b);
    });
    m.appendChild(g);
    jnMenuAt(btn,m);
  }
  /* `have`: the labels worn now (a label only some of a selection wear is
     not ticked); fn(label, on) */
  function jnLabelMenu(btn,pages,have,fn){
    var m=jnMenu('jn-labels');
    menuHead(m,'Labels');
    var q=jnEl('input','jn-lab-q');
    q.type='text';q.placeholder='Find or create a label';
    q.setAttribute('aria-label','Find or create a label');
    q.spellcheck=false;
    m.appendChild(q);
    var list=jnEl('div','jn-lab-list');
    m.appendChild(list);
    function all(){
      var out=[];
      pages.forEach(function(p){jnLabelsOf(p).forEach(function(l){
        if(out.indexOf(l)<0) out.push(l);});});
      have.forEach(function(l){if(out.indexOf(l)<0) out.push(l);});
      return out;
    }
    function put(l,on){
      var i=have.indexOf(l);
      if(on&&i<0) have.push(l); else if(!on&&i>=0) have.splice(i,1);
      fn(l,on);
    }
    function draw(){
      var v=jnLabelOf(q.value),lv=v.toLowerCase(),exact=false;
      list.innerHTML='';
      all().forEach(function(l){
        if(lv&&l.toLowerCase().indexOf(lv)<0) return;
        if(l.toLowerCase()===lv) exact=true;
        var lab=jnEl('label','jn-lab-row');
        var cb=jnEl('input');cb.type='checkbox';cb.checked=have.indexOf(l)>=0;
        cb.addEventListener('change',function(){put(l,cb.checked);});
        lab.appendChild(cb);lab.appendChild(jnEl('span','',l));
        list.appendChild(lab);
      });
      if(v&&!exact){
        var b=jnEl('button','dbtn vw-opt jn-lab-new');
        b.type='button';b.innerHTML=bic('plus')+' ';
        b.appendChild(document.createTextNode('Create the label “'+v+'”'));
        b.addEventListener('click',function(e){
          e.stopPropagation();put(v,true);q.value='';draw();
          try{q.focus();}catch(x){}
        });
        list.appendChild(b);
      } else if(!list.firstChild)
        list.appendChild(jnEl('p','jn-none-s','No labels yet. Type a name to create a label.'));
    }
    q.addEventListener('input',draw);
    q.addEventListener('keydown',function(e){
      keysHeld(e);
      if(e.key==='Escape'){e.preventDefault();overlayDrop(m);return;}
      if(e.key!=='Enter') return;
      e.preventDefault();
      var v=jnLabelOf(q.value);
      if(!v) return;
      var hit=all().filter(function(l){return l.toLowerCase()===v.toLowerCase();})[0]||v;
      put(hit,have.indexOf(hit)<0);q.value='';draw();
    });
    draw();
    jnMenuAt(btn,m);
    setTimeout(function(){try{q.focus();}catch(e){}},30);
  }
  function jnDueMenu(btn,cur0,fn){
    var m=jnMenu('jn-due');
    menuHead(m,'Reminder');
    var now=Date.now(),d0=jnDayOf(now),day=86400000;
    /* by the clock: a day has 23 or 25 hours when the clocks change */
    function at(ms,h){
      var d=new Date(ms);
      return +new Date(d.getFullYear(),d.getMonth(),d.getDate(),h);
    }
    var mon=d0+((8-new Date(d0).getDay())%7||7)*day;
    var opts=[];
    if(at(now,18)>now+1800000) opts.push(['Later today',at(now,18)]);
    opts.push(['Tomorrow morning',at(d0+day+7200000,9)]);
    opts.push(['Next Monday',at(mon+7200000,9)]);
    opts.forEach(function(o){
      var s=jnDueStr(o[1],true);
      var b=pjtMenuRow(m,bic('clock'),o[0],function(){fn(s);});
      b.appendChild(jnEl('span','jn-due-s',jnDueSay(s)));
    });
    var row=jnEl('div','jn-due-pick');
    var di=jnEl('input');di.type='date';di.setAttribute('aria-label','Date');
    var ti=jnEl('input');ti.type='time';ti.setAttribute('aria-label','Time');
    di.value=cur0?cur0.slice(0,10):jnDueStr(d0+day+7200000,false);
    ti.value=cur0&&cur0.length>10?cur0.slice(11):cur0?'':'09:00';
    row.appendChild(di);row.appendChild(ti);
    row.appendChild(jnBtn(bic('tick'),'Set','',
      function(){
        if(!di.value) return;
        overlayDrop(m);fn(di.value+(ti.value?'T'+ti.value:''));
      }));
    m.appendChild(row);
    if(cur0) pjtMenuRow(m,bic('exit'),'Remove the reminder',function(){fn('');});
    m.appendChild(jnEl('p','jn-none-s','Junoview reminds you while it is open.'));
    [di,ti].forEach(function(i){
      i.addEventListener('keydown',function(e){
        keysHeld(e);
        if(e.key==='Escape'){e.preventDefault();overlayDrop(m);}
      });
    });
    jnMenuAt(btn,m);
  }

  /* ---- A note's own options, along its foot ----
     The buttons of This note in the order they stand, each [the act it
     asks of the note (jnEditor act), its icon, its words, pressed or not
     (null: not a switch), what it says when pointed at]. `typed`: the
     notes page has types to give. */
  function jnOptRows(note,typed){
    var col=note.color?jnColor(note.color):null;
    var rows=[
      ['pin','pin','Pin',!!note.pin,note.pin?'This note is pinned to the top. '
        +'Press to unpin the note':'Pin this note to the top'],
      ['color','palette','Colour ▾',null,col&&col[2]?'This note is '
        +col[1].toLowerCase()+'. Click to change the colour of the note'
        :'A colour for this note'],
      ['labels','tag','Labels ▾',null,'The labels of this note'],
      ['due','clock','Reminder ▾',!!note.due,note.due?'Reminder: '
        +jnDueSay(note.due)+'. Click to change it'
        :'A reminder of this note, on a day and at a time']];
    if(typed) rows.push(['type','types','Type ▾',null,'The type of this note, such '
      +'as a person or task']);
    rows.push(['fold','collapse','Collapse',!!note.fold,note.fold?'Show the whole '
      +'note on the board':'Show only the heading of this note on the board']);
    rows.push(['names','textcase','Other names',null,'Other names that find this '
      +'note']);
    return rows;
  }
  /* This note's options are along the foot of a note, or put away behind
     their own button: 'open' or 'shut' as last chosen in this browser, and
     until one is chosen, open where the note has the room for a row of
     them. `w`: the note's width (0: not yet on the page). */
  var JN_OPTS_ROOM=520;
  function jnOptsOpen(w){
    var p=jnPref('edopts','');
    if(p==='open') return true;
    if(p==='shut') return false;
    return !(w>0&&w<JN_OPTS_ROOM);
  }

  /* ---- A note's text, typed as a logbook's ----
     A note's text is the deck's own editor (20 editableText) with
     paragraphs drawn as a text box's. Enter, Tab and list levels, "- " and
     "1. ", the editor's own Ctrl+Z, AutoCorrect, a paste of several lines,
     and the ribbon's Clipboard, Font, Paragraph and Styles (on a notes
     page's Home, as on a logbook's) all behave as in a logbook. Its text
     is its own (20 txOwnA): JN_TX_A stands for the box that the size and
     face controls measure against (a note's text is drawn at 14.5 px,
     which the size box calls 11 pt), and what a control changes is kept by
     the note, never by a box on the slide. */
  /* (its size in the page's own measure: 11 pt on whatever file is open) */
  var JN_TX_A=Object.defineProperty({k:'text',font:'sans'},'size',{
    enumerable:true,get:function(){
      return typeof ptSize==='function'?ptSize(11):2.6;}});
  var jnTxNow=null;
  /* the note's title last typed in (its words are not the note's words:
     jnTxEl never names it, so no paragraph style reaches it) */
  var jnTitleNow=null;
  /* the note's words being typed in, or null */
  function jnTxEl(){
    var el=jnTxNow;
    return (el&&el.isConnected&&el.isContentEditable
      &&document.activeElement===el)?el:null;
  }
  /* o: {root, getVal, getHtml, getParas, setVal, dress} */
  function jnTxWire(el,o){
    el.__jvA=JN_TX_A;
    editableText(o.root,el,o.getVal,o.setVal,undefined,true,o.getHtml,
      o.getParas);
    el._redress=o.dress;
    /* open for typing at a press, the caret where it fell (a text box opens
       on a double-click; a note's words, as a logbook's, on one) */
    el.addEventListener('mousedown',function(e){
      if(e.button!==0||el.isContentEditable) return;
      el._beginEdit();
    },true);
    /* ...and to a focus from code: the ribbon's Insert, a dialog closing.
       The editor's blur ends the edit and shuts the words (a box on a
       slide is opened again by a double-click); a note's stay open, and the
       editor begins again as they are come back to */
    el.addEventListener('focus',function(){
      if(!el.__jvJ&&el._beginEdit) el._beginEdit();
      jnTxNow=el;jnTxSync();
    });
    el.addEventListener('blur',function(){
      if(el.isConnected&&!el.__jvGone) el.contentEditable='true';
      setTimeout(jnTxSync,0);
    });
    /* An embed or a list that Ctrl+Y (or Ctrl+Z) brings back is the box it
       was; its note may have changed while it was out of the text. */
    el.addEventListener('jvhistory',function(){
      if(typeof jnEmbRefresh==='function') jnEmbRefresh();
      if(typeof jnNqRefresh==='function') jnNqRefresh();
    });
  }
  /* The ribbon's controls for a note's words, while they are typed in
     (showFmt, with nothing selected on the slide, asks): the ones a text
     box's words have -- face, size, B I U S, raised and lowered, case,
     clear, colour, highlight, lists, levels, alignment -- and none of the
     box's own (its fill, line spacing, indent and style) */
  var JN_TX_CTL=['#fmt-font','#fmt-font-btn','#fmt-szwrap','#fmt-sizecell',
    '#fmt-smaller','#fmt-bigger','#fmt-bold','#fmt-ital','#fmt-under',
    '#fmt-strike','#fmt-sup','#fmt-sub','#fmt-casewrap','#fmt-case-btn',
    '#fmt-clear','#fmt-caseclear','#fmt-txlab','#fmt-txcolwrap',
    '#fmt-txcol-btn','#fmt-txquick','#fmt-highlightwrap','#fmt-hlquick',
    '#fmt-bulletswrap','#fmt-numberswrap',
    '#fmt-bullets','#fmt-numbers','#tx-list-levels','#fmt-indent',
    '#fmt-outdent','#tx-run-align','#fmt-al-left','#fmt-al-center',
    '#fmt-al-right','#fmt-al-justify'];
  function jnTxFmt(){
    /* (and while a press on the ribbon -- the face's list, the size -- has
       the focus for a moment: the words come back to the note) */
    var el=jnTxNow,ae=document.activeElement,et=$('#edit-tools');
    /* (a title being typed in is rich words of its own, a checklist's too) */
    if(ae&&ae.classList&&ae.classList.contains('jn-ed-title')
       &&ae.isContentEditable) el=ae;
    else if(!(el&&el.isConnected)&&jnTitleNow&&jnTitleNow.isConnected)
      el=jnTitleNow;
    /* (design pass 8: and while the keys are elsewhere in the open note --
       its title, a field, its own menus -- so the ribbon does not jump as
       the caret goes from the title to the words) */
    var root=el&&el.closest&&el.closest('.jn-ed');
    if(!el||!el.isConnected||!(ae===el||(et&&et.contains(ae)&&ae!==document.body)
       ||(root&&root.contains(ae))||(ae&&ae.closest
       &&ae.closest('.sh-menu,.dc-menu,#color-pop,.mini-tb'))))
      return false;
    JN_TX_CTL.forEach(function(id){var c=$(id);if(c) c.hidden=false;});
    /* (the recent colours beside Text style and Highlight) */
    if(typeof quickSwatchSync==='function') quickSwatchSync();
    function press(id,on){var c=$(id);if(c) c.setAttribute('aria-pressed',String(!!on));}
    var q=function(c){return jnTitleWeigh(ae,function(){
      try{return document.queryCommandState(c);}catch(e){return false;}});};
    press('#fmt-bold',q('bold'));press('#fmt-ital',q('italic'));
    press('#fmt-under',q('underline'));press('#fmt-strike',q('strikeThrough'));
    if(typeof listButtonsSync==='function') listButtonsSync(el);
    /* the face and the size where the caret is */
    var fs=$('#fmt-font');
    if(fs&&typeof selRunFont==='function'){
      var fv=selRunFont()||'sans';
      if([].some.call(fs.options,function(op){return op.value===fv;})) fs.value=fv;
      fs.style.fontFamily=(typeof fontCss==='function'&&fontCss(fv))||'';
    }
    var sz=$('#fmt-size');
    if(sz&&document.activeElement!==sz&&typeof ptShow==='function'){
      var rp=typeof selRunPt==='function'?selRunPt():0;
      sz.value=ptShow(rp||11);
    }
    /* alignment: the caret's paragraph's */
    var ps=typeof paraTouched==='function'?paraTouched(el,true):[];
    var al=ps.length?({c:'center',r:'right',j:'justify'}[ps[0].getAttribute('data-al')]
      ||'left'):'left';
    ['left','center','right','justify'].forEach(function(k){
      press('#fmt-al-'+k,al===k);});
    return true;
  }
  /* ---- A note's title, with a look of its own ----
     One line of words that bold, italic, a colour, a highlight, a face and
     a size can be given: rich words, as a text box's, kept as `th` beside
     the plain `title`, which stays the title wherever plain words are
     needed (search, lists, the table, a file's name). They come in and go
     out only through sanitizeRich, with what makes lines taken out. */
  function jnTitleInline(h){
    var tp=document.createElement('template');
    tp.innerHTML=sanitizeRich(String(h||'')).html;
    /* the browser's line at the end of an emptied box is not a space */
    var last=tp.content.lastChild;
    if(last&&last.nodeType===1&&last.tagName==='BR') tp.content.removeChild(last);
    $$('br',tp.content).forEach(function(b){
      b.parentNode.replaceChild(document.createTextNode(' '),b);});
    /* a paragraph, a list or a heading: its words, a space apart */
    $$('p,div,ul,ol,li,blockquote,pre,h1,h2,h3,h4,h5,h6,table,tr,td,th',
      tp.content).reverse().forEach(function(e){
      if(!e.parentNode) return;
      if(e.previousSibling) e.parentNode.insertBefore(document.createTextNode(' '),e);
      while(e.firstChild) e.parentNode.insertBefore(e.firstChild,e);
      e.parentNode.removeChild(e);
    });
    /* a run with nothing on it is only its words */
    $$('span',tp.content).reverse().forEach(function(s){
      if(s.attributes.length||!s.parentNode) return;
      while(s.firstChild) s.parentNode.insertBefore(s.firstChild,s);
      s.parentNode.removeChild(s);
    });
    return tp.innerHTML.replace(/&nbsp;|\u00a0/g,' ');
  }
  /* what a note's title is drawn as: its look, or its words */
  function jnTitleHtml(n){
    return n&&n.th?jnTitleInline(n.th):esc(String((n&&n.title)||''));
  }
  /* the title box's words as a note keeps them: {title, th} */
  function jnTitleRead(el){
    var h=jnTitleInline(el.innerHTML);
    var tp=document.createElement('template');tp.innerHTML=h;
    var words=String(tp.content.textContent||'').replace(/[\r\n\t\u00a0]/g,' ');
    return {title:words.slice(0,2000),
      th:tp.content.querySelector('*')&&words.trim()?h:''};
  }
  /* the stand-in the size and face controls measure the title against:
     its own size, in the measure in which a note's words (14.5 px) are
     11 pt (JN_TX_A) */
  function jnTitleA(el){
    return Object.defineProperty({k:'text',font:'sans'},'size',{
      enumerable:true,get:function(){
        var px=parseFloat(getComputedStyle(el).fontSize)||19;
        return typeof ptSize==='function'?ptSize(px/14.5*11):2.6*px/14.5;}});
  }
  /* A title is drawn semibold, and the browser takes words of 600 and over
     to be bold: its Bold took the bold off, as a run of normal weight that
     rich words drop. While a command runs on the title, or asks what is
     bold there, the title stands at normal weight; it is put back before
     anything is drawn. Bold words in a title are heavier (deck.css). */
  function jnTitleWeigh(el,fn){
    if(!(el&&el.classList&&el.classList.contains('jn-ed-title'))) return fn();
    var was=el.style.fontWeight;
    el.style.fontWeight='400';
    try{return fn();}finally{el.style.fontWeight=was;}
  }
  /* the ribbon says what the note's words are, or that none are typed in */
  var jnTxT=0;
  function jnTxSync(){
    clearTimeout(jnTxT);
    jnTxT=setTimeout(function(){ribbonFitOnce(function(){
      if(typeof jnHomeSync==='function') jnHomeSync();
      if(typeof showFmt==='function') showFmt();
      if(typeof lbStyleSync==='function') lbStyleSync();
      if(typeof syncRibbonGroups==='function') syncRibbonGroups();
    });},0);
  }
  /* what the Save button's readout says, for an open note: [words, a state
     for the look, the readout in full]. `pending`: words typed and not yet
     in the page */
  function jnSaveSay(pending){
    var el=document.getElementById('deck-status'),t=el?el.textContent||'':'';
    var full=t?t.charAt(0).toUpperCase()+t.slice(1):'';
    if(/^Not saved/.test(t)) return ['Not saved: the browser is full','bad',full];
    if(/^click to reopen/.test(t)) return ['','',''];
    if(pending||/^unsaved — saving/.test(t))
      return ['Saving…','busy',full||'Saving your changes'];
    if(/^unsaved/.test(t)) return ['Not saved yet','wait',full];
    if(/^(saved|autosaved)/.test(t)) return ['Saved','ok',full];
    return ['','',''];
  }
  /* the readout changed (10-decks saveMirror): every open note says so */
  function jnSaveSync(){
    $$('.jn-ed').forEach(function(e){if(e._jnSave) e._jnSave();});
  }
  /* ---- A note being written ----
     The same box on the page (Take a note) and over it (a note opened).
     What you type is kept as you pause, and is one undo step when the note
     is closed; a new note with nothing in it is never made, and a note
     emptied is taken away. With no `page` (a project with no notes page
     yet), `makePage` makes one as the first note is kept. */
  function jnEditor(o){
    var note=deep(o.note),page=o.page,wrote=!o.fresh,timer=null,done=false,
      changed=false,tickShut=false,ro=!!page&&jnRo(page);
    var root=jnEl('div','jn-ed'+(ro?' is-ro':'')
      +(o.layout==='page'?' jn-ed-pg':''));   /* a note as a page */
    jnPaint(root,note.color);
    var scroll=jnEl('div','jn-ed-in');root.appendChild(scroll);
    var pics=jnEl('div','jn-ed-pics');scroll.appendChild(pics);
    /* The title: one line of rich words (jnTitleRead). The ribbon's Font
       and Colour groups reach it as they reach the note's words: `__jvA` is
       its stand-in, `__jvFlush` keeps what they changed (20 txOwnA). Its
       `value` is its plain words, as the box it once was had. */
    var ti=jnEl('div','jn-ed-title an-tx');
    ti.setAttribute('role','textbox');
    ti.setAttribute('aria-label','Title');
    ti.spellcheck=true;
    ti.__jvA=jnTitleA(ti);
    ti.__jvFlush=function(){if(!done) commit(true);};
    Object.defineProperty(ti,'value',{configurable:true,
      get:function(){return jnTitleRead(ti).title;},
      set:function(v){ti.textContent=String(v==null?'':v);}});
    function tiDraw(){ti.innerHTML=jnTitleHtml(note);}  /* empty, it shows nothing */
    tiDraw();
    scroll.appendChild(ti);
    /* the note's other names, a line under its title, which [[, Go to note
       and Mentioned in find it by too */
    var alias=jnEl('input','jn-ed-alias');alias.type='text';
    alias.placeholder='Other names, with commas between them';
    alias.setAttribute('aria-label','Other names for this note');
    alias.spellcheck=false;alias.autocomplete='off';
    scroll.appendChild(alias);
    var aliasAsked=false;
    root.setAttribute('data-note',note.id);   /* (a heading linked to: 59e) */
    var main=jnEl('div','jn-ed-main');scroll.appendChild(main);
    var chips=jnEl('div','jn-chips');scroll.appendChild(chips);
    /* what links to this note, under it (59e) */
    var refs=!o.fresh&&typeof jnRefsMount==='function'?jnRefsMount(scroll,{
      page:function(){return page;},note:function(){return note;}}):null;
    /* Under the note: Add and This note's options, each a button (drawActs),
       then what is done with the whole note, when it was written, and
       Close. The text's look is the ribbon's, as a logbook's is. */
    var when=jnEl('span','jn-ed-when');
    var acts=jnEl('div','jn-ed-acts');root.appendChild(acts);
    var moreActs=[];
    var bodyEl=null;
    /* the tags its text had as it was opened (59e); a new note's are all
       new */
    var tagsWas=typeof jnTagsIn==='function'?jnTagsIn(note):[];
    if(!wrote) tagsWas=[];
    /* a daily note's Previous day and Next day (59g); a typed note's
       properties and Type (59h) */
    var ext=jnEdExtra(root,scroll,{note:function(){return note;},
      page:function(){return page;},close:close,set:field,soon:soon,
      sets:setFields,step:ownStep,
      makePage:o.makePage,ro:ro,
      /* the note as a template has it, written in from here on */
      load:function(n2){note=deep(n2);drawAll();commit(true);}});
    function sigOf(){
      var c=jnNorm(deep(note));delete c.at;delete c.made;delete c.told;
      return JSON.stringify(c);
    }
    var sig=sigOf();
    /* What changes this note from elsewhere while it is open (a label
       renamed in Edit labels, a reminder said, a quick note's words) is
       taken into the copy being written, or the next words kept would put
       the note back as it was. A part changed here as well stays as it is
       here. `seen` is the note as it was last kept or taken. */
    var PARTS=[['title','th'],['text','html','items'],['tpl','tday']].concat(
      ('aliases labels due told type props fields color pin arch bin fold span '
        +'ht num day pics').split(' ').map(function(f){return [f];}));
    var seen=wrote?jnNorm(deep(note)):null;
    function stored(){
      var g=wrote&&page?jnFind(note.id,page):null;
      return g&&g.page===page?jnNorm(deep(g.note)):null;
    }
    function follow(){
      var now=ro||done?null:stored();
      if(!now) return;
      var was=seen||now,mine=jnNorm(deep(note)),clean=!timer&&sigOf()===sig,
        got=[];
      PARTS.forEach(function(p){
        function said(n){return JSON.stringify(p.map(function(f){return n[f];}));}
        var w=said(was);
        if(said(now)===w||said(mine)!==w) return;
        p.forEach(function(f){
          if(now[f]===undefined) delete note[f]; else note[f]=now[f];});
        got.push(p[0]);
      });
      seen=now;
      if(!got.length) return;
      if(clean) sig=sigOf();
      if(got.indexOf('title')>=0) tiDraw();
      if(got.indexOf('aliases')>=0) alias.value=(note.aliases||[]).join(', ');
      if(got.indexOf('text')>=0){
        var at=main.contains(document.activeElement);
        if(typeof jnTagsIn==='function') tagsWas=jnTagsIn(note);
        drawBody();
        if(at) focusWords();
      }
      if(got.some(function(f){return !/^(title|text|aliases|told|num)$/.test(f);})){
        jnPaint(root,note.color);drawPics();drawChips();drawActs();ext.draw();}
    }
    function read(){
      var tr=jnTitleRead(ti);
      note.title=tr.title;
      if(tr.th) note.th=tr.th; else delete note.th;
      var al=jnAliasesOf(alias.value.split(','));
      if(al.length) note.aliases=al; else delete note.aliases;
      if(!note.items&&bodyEl){
        /* embeds and formulas as the note keeps them, 59f2 */
        var src=typeof jnBodyOut==='function'?jnBodyOut(bodyEl):bodyEl;
        var r=jnReadBody(src);
        note.text=r.text;
        if(r.html) note.html=r.html; else delete note.html;
      }
    }
    function commit(quiet){
      clearTimeout(timer);timer=null;
      if(ro) return;
      read();
      follow();
      if(note.items) itemsStep();
      /* #tags in the text are its labels (59e) */
      if(typeof jnTagsSync==='function'){
        var lw=JSON.stringify(note.labels||[]);
        tagsWas=jnTagsSync(note,tagsWas);
        if(JSON.stringify(note.labels||[])!==lw) drawChips();
      }
      if(!wrote){
        /* o.unsaid: a day's note only looked at is not kept */
        if(jnEmpty(note)||(o.unsaid&&sigOf()===sig)) return;
        if(!page) page=(o.makePage&&o.makePage())||'';
        if(!page) return;
        wrote=true;changed=true;
        note.made=note.at=Date.now();sig=sigOf();
        jnPut(page,note,quiet,0);
        seen=stored();
        return;
      }
      var s=sigOf();
      if(s===sig) return;
      sig=s;changed=true;
      note.at=Date.now();
      jnPut(page,note,quiet);
      seen=stored()||seen;
      /* what the words now are, for those beside them (a page's Outline):
         a ribbon command changes them without a key */
      root.dispatchEvent(new CustomEvent('jnwords'));
    }
    function soon(){
      clearTimeout(timer);
      timer=setTimeout(function(){commit(true);saveSay();updateUndoBtns();},500);
      saveSay();
    }
    function field(f,v){var m={};m[f]=v;setFields(m);}
    /* some of its fields at once: one step, when any of them changes */
    function setFields(m){
      function has(v){return v===''||v===0||v==null?null:v;}
      if(NOTE_OWN&&NOTE_OWN.some(function(f){return f in m
        &&JSON.stringify(has(note[f]))!==JSON.stringify(has(m[f]));})) ownStep();
      Object.keys(m).forEach(function(f){
        if(has(m[f])===null) delete note[f]; else note[f]=m[f];});
      commit(true);drawChips();drawActs();
    }
    /* ---- What is not words: steps of its own while it is open ----
       A picture added or taken away, a colour, a label, a pin, a reminder,
       its type and what its fields say: each is a step, which Ctrl+Z takes
       back and Ctrl+Y gives again. The words keep their own steps
       (itemsKey, the text's journal), which come first while the focus is
       in them. */
    var NOTE_OWN=['color','labels','pin','due','told','pics','fold','type',
      'props','fields'];
    var ownWas=[],ownNext=[];
    function ownState(){
      var s={};
      NOTE_OWN.forEach(function(f){if(note[f]!=null) s[f]=note[f];});
      return JSON.stringify(s);
    }
    function ownStep(){
      ownWas.push(ownState());
      if(ownWas.length>100) ownWas.shift();
      ownNext=[];
      updateUndoBtns();
      /* the button pressed may be drawn away: the note keeps the keys,
         unless a pop-up still has them (Labels, for the next label) */
      setTimeout(function(){
        var a=document.activeElement;
        if(done||root.contains(a)||(a&&a.closest&&a.closest('.jn-menu'))) return;
        if(!root.hasAttribute('tabindex')) root.tabIndex=-1;
        try{root.focus({preventScroll:true});}catch(e){}
      },0);
    }
    function ownHistory(back){
      var from=back?ownWas:ownNext,to=back?ownNext:ownWas;
      if(!from.length) return false;
      to.push(ownState());
      var s=JSON.parse(from.pop());
      NOTE_OWN.forEach(function(f){
        if(s[f]!=null) note[f]=s[f]; else delete note[f];});
      var a=document.activeElement,id=root.contains(a)?a.id:'';
      jnPaint(root,note.color);
      drawPics();drawChips();drawActs();ext.draw();commit(true);
      /* the keys stay in the note, on the field they were in */
      a=document.activeElement;
      if(!root.contains(a)){
        if(!root.hasAttribute('tabindex')) root.tabIndex=-1;
        try{((id&&document.getElementById(id))||root)
          .focus({preventScroll:true});}catch(e){}
      }
      return true;
    }
    /* pictures */
    function drawPics(){
      pics.innerHTML='';
      pics.hidden=!(note.pics||[]).length;
      /* (design pass 32: two pictures or more are tiles, three to a row, so
         the note's title and words are still in sight under them) */
      var pn=(note.pics||[]).length;
      pics.classList.toggle('is-tiles',pn>1);
      pics.classList.toggle('is-row3',pn>2);
      (note.pics||[]).forEach(function(p){
        var f=jnEl('div','jn-ed-pic');
        var im=jnEl('img');im.src=p.src;im.alt=p.alt||'';
        /* a press shows it whole: a tile cuts its top and bottom */
        im.title='Show the whole picture';
        im.addEventListener('click',function(e){
          e.stopPropagation();jnPicView(p.src,p.alt);});
        f.appendChild(im);
        var x=jnEl('button','jn-x','×');x.type='button';
        x.title='Remove this picture';x.setAttribute('aria-label',x.title);
        x.addEventListener('click',function(e){
          e.stopPropagation();
          ownStep();
          note.pics=note.pics.filter(function(q){return q!==p;});
          if(!note.pics.length) delete note.pics;
          drawPics();commit(true);
        });
        f.appendChild(x);
        pics.appendChild(f);
      });
    }
    function addPics(list){
      Promise.all(list).then(function(got){
        got=got.filter(Boolean);
        if(!got.length){toast('That picture could not be read');return;}
        ownStep();
        note.pics=(note.pics||[]).concat(got);
        drawPics();commit(true);
      },function(){toast('That picture could not be read');});
    }
    function addFiles(files){
      var l=[].filter.call(files||[],function(f){
        return /^image\//.test(f.type||'');});
      if(l.length) addPics(l.map(jnPicFromFile));
      return l.length;
    }
    /* words */
    function drawBody(){
      if(bodyEl&&bodyEl.isContentEditable) bodyEl.__jvGone=1;   /* (no blur commit) */
      main.innerHTML='';
      main.classList.toggle('is-list',!!note.items);
      if(note.items) drawItems(); else drawText();
    }
    function drawText(){
      /* The text is a logbook's: the deck's own editor (20 editableText),
         its paragraphs drawn as a text box's (parasDraw), with the
         ribbon's Font, Paragraph and Styles reaching them (jnTxWire). */
      bodyEl=jnEl('div','jn-ed-body an-tx');
      bodyEl.setAttribute('role','textbox');
      bodyEl.setAttribute('aria-multiline','true');
      bodyEl.setAttribute('aria-label','Note');
      /* an empty note shows nothing in it: no faint words under the caret */
      bodyEl.spellcheck=true;
      parasDraw(bodyEl,jnBodyParas(note));
      blank();
      /* pictures pasted are the note's pictures, before the words' paste */
      bodyEl.addEventListener('paste',function(e){
        var cd=e.clipboardData;
        if(cd&&addFiles(cd.files)){e.preventDefault();e.stopImmediatePropagation();}
        /* (copied off a slide with other things: the words go in as words) */
        else{
          var ours=typeof clipNote==='function'?clipNote(cd):null;
          if(ours&&ours.pics.length){
            addPics(ours.pics.map(jnPicFromSrc));
            if(!ours.words){e.preventDefault();e.stopImmediatePropagation();}
          }
        }
      });
      main.appendChild(bodyEl);
      /* its code coloured as it is written, with a language, colours,
         line numbers and Copy (59f2) */
      if(typeof jnCodeLayer==='function')
        jnCodeLayer(bodyEl,main,{ro:function(){return ro;}});
      /* [[ links another note (59e); first, so the list's Enter and arrows
         are its own */
      if(typeof jnEdLinks==='function') jnEdLinks(bodyEl,{root:root,
        page:function(){return page;},self:function(){return note.id;},
        ro:function(){return ro;},layout:o.layout,
        from:function(){return wrote?{page:page,id:note.id}:null;}});
      if(!ro) jnTxWire(bodyEl,{root:root,
        getVal:function(){return note.text||'';},
        getHtml:function(){return note.html||'';},
        getParas:function(){return jnBodyParas(note);},
        setVal:function(){if(!done) commit(true);},
        dress:function(){jnLinkify(bodyEl);}});
      bodyEl.addEventListener('input',function(){blank();soon();});
    }
    function blank(){
      if(!bodyEl) return;
      var empty=!bodyEl.textContent.trim()
        &&!bodyEl.querySelector('img,.jn-emb,.jn-nq,[data-list]');
      bodyEl.classList.toggle('is-blank',empty);
    }
    /* A checklist's own undo. Its items are drawn again at each change, so
       the text editor's journal cannot hold them: each state is kept whole,
       and the text it was before Checkboxes is one of them. */
    var itWas=[],itNext=[],itNow='',itFrom=null;
    function itemsState(){
      return JSON.stringify({items:note.items||null,text:note.text||'',
        html:note.html||''});
    }
    function itemsStep(){
      var s=itemsState(); if(s===itNow) return;
      if(itNow) itWas.push(itNow);
      if(itWas.length>200) itWas.shift();
      itNow=s;itNext=[];
    }
    /* true when there was a step to take */
    function itemsHistory(back){
      read();
      if(note.items) itemsStep();
      var from=back?itWas:itNext,to=back?itNext:itWas;
      if(!from.length) return false;
      var at=document.activeElement,r=at&&at.closest&&at.closest('.jn-it'),
        id=r&&main.contains(r)?r.dataset.id:'';
      to.push(note.items?itNow:itemsState());
      itNow=from.pop();
      var s=JSON.parse(itNow);
      ['items','text','html'].forEach(function(f){
        if(s[f]) note[f]=s[f]; else delete note[f];});
      drawBody();drawActs();commit(true);
      if(note.items&&id&&itemAt(id)>=0) focusItem(id); else focusWords();
      return true;
    }
    /* the text's own steps come first, then what it was as a checklist */
    function itemsKey(e){
      if(ro||!(e.ctrlKey||e.metaKey)||e.altKey||!main.contains(e.target)) return;
      var k=e.key.toLowerCase(),back=k==='z'&&!e.shiftKey;
      if(!back&&k!=='y'&&k!=='z') return;
      if(!note.items){
        var j=bodyEl&&edSeal(bodyEl);
        if(j&&(back?j.st:j.re).some(function(t){
          return t.put||t.recs.length;})) return;
        if(!itemsHistory(back)) return;
      } else itemsHistory(back);
      e.preventDefault();e.stopPropagation();
    }
    /* a checklist */
    function itemAt(id){
      return (note.items||[]).map(function(i){return i.id;}).indexOf(id);
    }
    function focusItem(id,end){
      var r=main.querySelector('.jn-it[data-id="'+id+'"] .jn-it-t');
      if(!r) return;
      try{r.focus({preventScroll:false});jnCaretSet(r,end==='start'?0:1e9);}
      catch(e){}
    }
    /* an item's text, {t, h} (59e), written onto the item */
    function itemSet(x,w){
      x.t=w.t;
      if(w.h) x.h=w.h; else delete x.h;
    }
    function itemW(x){return {t:x.t||'',h:x.h||''};}
    /* an item ticked or not */
    function tick(id,on){
      var i=itemAt(id);if(i<0) return;
      jnTickAt(note.items,i,on);
      drawBody();commit(true);itemHold(id,'.jn-ck');
    }
    /* the rows are drawn again, so the button pressed is gone: its place
       takes the focus, or the note's keys (Ctrl+Z) would reach nothing */
    function itemHold(id,what){
      var b=main.querySelector('.jn-it[data-id="'+id+'"] '+what)
        ||main.querySelector('.jn-done-h,.jn-it-add');
      if(b) try{b.focus({preventScroll:true});}catch(e){}
    }
    function drawItems(){
      bodyEl=null;
      if(!itNow) itNow=itemsState();
      var openN=jnEl('div','jn-its'),doneN=jnEl('div','jn-its jn-its-done');
      var nd=0;
      note.items.forEach(function(it){
        var r=row(it);
        if(it.c){nd++;doneN.appendChild(r);} else openN.appendChild(r);
      });
      main.appendChild(openN);
      var add=jnEl('button','jn-it-add');add.type='button';
      add.innerHTML=bic('plus');add.appendChild(jnEl('span','','List item'));
      add.addEventListener('click',function(e){
        e.stopPropagation();
        var n={id:jnId(),t:''};note.items.push(n);drawBody();focusItem(n.id);});
      main.appendChild(add);
      if(nd){
        var h=jnEl('button','jn-done-h',(tickShut?'▸ ':'▾ ')+nd+' ticked item'
          +(nd===1?'':'s'));
        h.type='button';h.setAttribute('aria-expanded',String(!tickShut));
        h.addEventListener('click',function(e){
          e.stopPropagation();tickShut=!tickShut;drawBody();});
        main.appendChild(h);
        if(!tickShut) main.appendChild(doneN);
      }
    }
    function row(it){
      var r=jnEl('div','jn-it'+(it.l?' sub':'')+(it.c?' on':''));
      r.dataset.id=it.id;
      var g=jnEl('span','jn-it-grip','⠿');
      g.title='Drag to move this item';g.setAttribute('aria-hidden','true');
      if(!it.c) r.appendChild(g);
      var ck=jnEl('button','jn-ck'+(it.c?' on':''));ck.type='button';
      ck.setAttribute('role','checkbox');
      ck.setAttribute('aria-checked',String(!!it.c));
      ck.setAttribute('aria-label',it.t||'List item');
      ck.innerHTML=bic('tick');
      ck.addEventListener('click',function(e){e.stopPropagation();tick(it.id,!it.c);});
      r.appendChild(ck);
      /* The item's text is written in place, not in a textarea, so a link
         to a note is one unit in it, drawn and followed as in a note's
         text, and [[ links one there too. */
      var t=jnEl('div','jn-it-t');
      t.contentEditable=ro?'false':'true';
      t.setAttribute('role','textbox');t.setAttribute('aria-label','List item');
      t.spellcheck=true;
      t.innerHTML=jnItemMarkup(it);
      /* (the [[ list first: its Enter, arrows and Escape are its own) */
      if(!ro) jnEdLinks(t,{root:root,item:true,
        page:function(){return page;},self:function(){return note.id;},
        ro:function(){return ro;},
        from:function(){return wrote?{page:page,id:note.id}:null;}});
      else jnNlDress(t,false,{page:page,id:note.id});
      /* Text dropped on an item goes in as text (and its links to notes)
         where it falls. What the browser moves within the item with its own
         formatting (or anything else that arrives formatted) is made plain
         text where it stands, as the item keeps it. */
      jnDropWords(t,jnItemDrop);
      t.addEventListener('input',function(){
        jnItemPlain(t);itemSet(it,jnItemFrom(t));soon();});
      t.addEventListener('paste',function(e){
        var cd=e.clipboardData,s='';
        if(cd&&addFiles(cd.files)){e.preventDefault();e.stopPropagation();return;}
        try{s=cd.getData('text/plain')||'';}catch(x){}
        var lines=s.replace(/\r/g,'').split('\n').filter(function(l){return l.trim();});
        e.preventDefault();e.stopPropagation();
        /* words only: what was copied with its look is not an item's */
        if(lines.length<2){
          document.execCommand('insertText',false,s.replace(/[\r\n]+/g,' '));return;}
        var sp=jnItemSplit(t),at=itemAt(it.id),last=it.id;
        lines=lines.map(function(l){return l.replace(/^\s*(?:[-*•☐☑]|\[[ x]\])\s*/i,'');});
        itemSet(it,jnItemJoin(sp.a,{t:lines.shift(),h:''}));
        lines.forEach(function(l,k){
          var n={id:jnId(),t:l};
          if(k===lines.length-1) itemSet(n,jnItemJoin({t:l,h:''},sp.z));
          if(it.l) n.l=1;
          note.items.splice(++at,0,n);last=n.id;
        });
        drawBody();focusItem(last);commit(true);
      });
      t.addEventListener('keydown',function(e){
        if(e.defaultPrevented) return;        /* the [[ list's */
        /* an item's words have no look of their own (as in a textarea) */
        if((e.ctrlKey||e.metaKey)&&!e.altKey&&/^[biu]$/i.test(e.key)){
          e.preventDefault();return;}
        var i=itemAt(it.id),sel=getSelection();
        if(e.key==='Enter'&&!e.ctrlKey&&!e.metaKey){
          e.preventDefault();e.stopPropagation();
          if(e.shiftKey) return;              /* an item is one line */
          /* an empty indented item comes out to the edge first */
          if(!it.t&&it.l){delete it.l;drawBody();focusItem(it.id);soon();return;}
          var sp=jnItemSplit(t);
          itemSet(it,sp.a);
          var n={id:jnId(),t:''},un=note.items[i+1];itemSet(n,sp.z);
          /* (after an item with others under it, the new one is the first of
             them: they stay under their item) */
          if(it.l||(!n.t&&un&&un.l)) n.l=1;
          note.items.splice(i+1,0,n);
          drawBody();focusItem(n.id,'start');soon();
        } else if(e.key==='Backspace'&&sel.isCollapsed&&jnCaretAt(t)===0){
          if(it.l){e.preventDefault();delete it.l;drawBody();
            focusItem(it.id,'start');soon();return;}
          var p=-1;
          for(var k=i-1;k>=0;k--) if(!!note.items[k].c===!!it.c){p=k;break;}
          if(p<0&&it.t) return;
          if(note.items.length<2) return;
          e.preventDefault();
          if(p>=0){
            var pr=note.items[p],len=pr.t.length;
            itemSet(pr,jnItemJoin(itemW(pr),itemW(it)));
            note.items.splice(i,1);drawBody();
            var pe=main.querySelector('.jn-it[data-id="'+pr.id+'"] .jn-it-t');
            if(pe) try{pe.focus();jnCaretSet(pe,len);}catch(x){}
          } else {
            note.items.splice(i,1);drawBody();
            var nx=note.items.filter(function(q){return !q.c;})[0];
            if(nx) focusItem(nx.id,'start');
          }
          soon();
        } else if(e.key==='Tab'){
          /* under the item above it, or out from under it */
          var firstOpen=note.items.filter(function(q){return !!q.c===!!it.c;})[0];
          if(e.shiftKey?!it.l:(it.l||firstOpen===it)) return;
          e.preventDefault();e.stopPropagation();
          if(e.shiftKey) delete it.l; else it.l=1;
          drawBody();focusItem(it.id);soon();
        } else if(e.key==='ArrowUp'||e.key==='ArrowDown'){
          var all=$$('.jn-it .jn-it-t',main),x=all.indexOf(t);
          var to=all[x+(e.key==='ArrowUp'?-1:1)];
          /* (a long item's other lines first) */
          if(!to||!jnCaretEdge(t,e.key==='ArrowUp')) return;
          e.preventDefault();
          var c=jnCaretAt(t);
          try{to.focus();jnCaretSet(to,Math.max(0,c));}catch(y){}
        }
      });
      r.appendChild(t);
      var x=jnEl('button','jn-x','×');x.type='button';
      x.title='Delete this item';x.setAttribute('aria-label',x.title);
      x.addEventListener('click',function(e){
        e.stopPropagation();
        var at=itemAt(it.id);
        note.items.splice(at,1);
        /* (the ones under it are under none now) */
        if(!it.l) for(var k=at;k<note.items.length&&note.items[k].l;k++)
          delete note.items[k].l;
        if(!note.items.length) note.items.push({id:jnId(),t:''});
        drawBody();commit(true);
        itemHold(note.items[Math.min(at,note.items.length-1)].id,'.jn-x');
      });
      r.appendChild(x);
      g.addEventListener('pointerdown',function(e){
        if(e.button!==0) return;
        e.preventDefault();e.stopPropagation();
        dragItem(it,r,e);
      });
      return r;
    }
    /* an item dragged among the unticked ones, the ones under it with it */
    /* Heard on the document: moving the row in the DOM ends a pointer
       capture on it, which would drop the rest of the drag. */
    function dragItem(it,r,e0){
      var moved=false,host=r.parentNode;
      r.classList.add('lift');
      function move(e){
        var rows=$$('.jn-it',host).filter(function(q){return q!==r;}),at=null;
        rows.forEach(function(q){
          var b=q.getBoundingClientRect();
          if(!at&&e.clientY<b.top+b.height/2) at=q;});
        if(at){if(r.nextElementSibling!==at){host.insertBefore(r,at);moved=true;}}
        else if(host.lastElementChild!==r){host.appendChild(r);moved=true;}
      }
      function up(){
        document.removeEventListener('pointermove',move,true);
        document.removeEventListener('pointerup',up,true);
        document.removeEventListener('pointercancel',up,true);
        r.classList.remove('lift');
        if(!moved) return;
        var ids=$$('.jn-it',host).map(function(q){return q.dataset.id;});
        var kids=[],was=note.items,at=itemAt(it.id);
        if(!it.l) for(var k=at+1;k<was.length&&was[k].l;k++) kids.push(was[k]);
        var by={};was.forEach(function(q){by[q.id]=q;});
        var order=[];
        ids.forEach(function(id){
          if(kids.some(function(q){return q.id===id;})) return;
          order.push(by[id]);
          if(id===it.id) order=order.concat(kids);
        });
        /* let go among the ones under another item, it is one of them; with
           some of its own it goes after them. The rest stay where they were */
        var end=order.indexOf(by[it.id])+kids.length+1,to=end;
        while(!it.l&&order[to]&&order[to].l) to++;
        if(to>end){
          if(!kids.length) by[it.id].l=1;
          else {
            var own=order.splice(end-kids.length-1,kids.length+1);
            order.splice.apply(order,[to-own.length,0].concat(own));
          }
        }
        /* the ticked ones keep their place after the item they followed */
        was.forEach(function(q,i){
          if(order.indexOf(q)>=0) return;
          var p=i>0?order.indexOf(was[i-1]):-1;
          order.splice(p+1,0,q);
        });
        if(order[0]) delete order[0].l;
        note.items=order;
        drawBody();commit(true);itemHold(it.id,'.jn-ck');
      }
      document.addEventListener('pointermove',move,true);
      document.addEventListener('pointerup',up,true);
      document.addEventListener('pointercancel',up,true);
    }
    /* chips: the reminder and the labels */
    function drawChips(){
      chips.innerHTML='';
      if(note.due){
        var c=jnEl('button','jn-chip jn-chip-due'+(jnDueGone(note.due)?' gone':''));
        c.type='button';c.innerHTML=bic('clock');
        c.appendChild(jnEl('span','',jnDueSay(note.due)));
        c.title='Change or remove the reminder';
        c.addEventListener('click',function(e){
          e.stopPropagation();jnDueMenu(c,note.due,dueSet);});
        chips.appendChild(c);
      }
      (note.labels||[]).forEach(function(l){
        var c=jnEl('span','jn-chip');
        c.innerHTML=bic('tag');
        c.appendChild(jnEl('span','',l));
        var x=jnEl('button','jn-chip-x','×');x.type='button';
        x.title='Take off the label “'+l+'”';
        x.setAttribute('aria-label',x.title);
        x.addEventListener('click',function(e){
          e.stopPropagation();labelSet(l,false);drawChips();});
        c.appendChild(x);
        chips.appendChild(c);
      });
      chips.hidden=!chips.firstChild;
    }
    function dueSet(v){
      delete note.told;
      field('due',v||null);
    }
    function labelSet(l,on){
      ownStep();
      var ls=(note.labels||[]).filter(function(x){return x!==l;});
      if(on) ls.push(l);
      if(ls.length) note.labels=ls; else delete note.labels;
      commit(true);drawChips();
    }
    function togglePin(){
      ownStep();
      if(note.pin) delete note.pin; else {note.pin=1;delete note.arch;}
      commit(true);drawActs();
    }
    function toggleItems(){
      read();
      itemsStep();
      function words(){return JSON.stringify((note.items||[]).map(function(i){
        return [i.t,i.l||0,i.h||''];}));}
      if(note.items){
        /* items nobody changed go back to the text as it was, headings and
           all */
        var same=itFrom&&itFrom.w===words();
        jnToText(note);
        if(same){
          note.text=itFrom.text;
          if(itFrom.html) note.html=itFrom.html; else delete note.html;
        }
      } else {
        var was={text:note.text||'',html:note.html||''};
        jnToItems(note);
        was.w=words();itFrom=was;
      }
      itemsStep();
      drawBody();drawActs();commit(true);
      focusWords();
    }
    function toggleArch(){
      if(note.arch) delete note.arch; else {note.arch=1;delete note.pin;}
      close();
    }
    /* What can be done with the note, by name: the buttons along its foot,
       Add's rows and, on a notes page, the ribbon's Insert (59c
       jnIntoNote) */
    function act(k,b){
      if(ro) return;
      /* what was just typed is read first: a type chosen just after typing
         found the note empty and put the type's template over the text */
      read();
      /* a pop-up asked for from elsewhere hangs from the note's own button
         for it, or from Add */
      b=b||acts.querySelector('.jn-o-'+k)||acts.querySelector('.jn-ed-add')
        ||root;
      if(k==='color') jnColorMenu(b,note.color,function(c){
        field('color',c||null);jnPaint(root,c);});
      else if(k==='labels') jnLabelMenu(b,page?[page]:[],
        (note.labels||[]).slice(),labelSet);
      else if(k==='due') jnDueMenu(b,note.due,dueSet);
      else if(k==='type'){if(ext.typeMenu) ext.typeMenu(b);}
      else if(k==='field'){if(ext.addField) ext.addField(b);}
      else if(k==='pic') jnAskPics(function(fs){addFiles(fs);});
      else if(k==='draw') jnDraw(function(u){addPics([jnPicFromSrc(u)]);});
      else if(k==='items') toggleItems();
      else if(k==='pin') togglePin();
      else if(k==='fold') field('fold',note.fold?null:1);
      else if(k==='arch') toggleArch();
      else if(k==='more') moreMenu(b);
      else if(k==='link'){
        if(bodyEl&&typeof jnLinkStart==='function'){
          if(!bodyEl.isContentEditable&&bodyEl._beginEdit) bodyEl._beginEdit();
          jnLinkStart(bodyEl);
        }
      }
      else if(k==='names'){
        aliasAsked=true;alias.hidden=false;
        setTimeout(function(){try{alias.focus();}catch(e){}},0);
      }
      else if(k==='opts'){
        /* This note's options along the foot, or put away */
        jnPrefSet('edopts',optsOn()?'shut':'open');
        drawActs();
        var tg=acts.querySelector('.jn-ed-opts');
        if(tg) try{tg.focus({preventScroll:true});}catch(e){}
      }
    }
    /* Until open or shut is chosen, This note's buttons are out only
       while they fit on one row: a note narrower than they need (the
       quick note's) begins with them put away (optsTight, drawActs) */
    var optsTight=false;
    function optsOn(){
      return jnOptsOpen(root.clientWidth)&&!(optsTight&&!jnPref('edopts',''));
    }
    /* the buttons out, nothing chosen, and the last of them on a row of
       its own: they are put away (true: drawn again) */
    function optsWrap(){
      if(!acts.classList.contains('is-open')||jnPref('edopts','')
         ||!acts.isConnected) return false;
      /* a column of them (a note open over the page) has room for each */
      if(getComputedStyle(acts).flexDirection==='column') return false;
      var os=acts.querySelectorAll('.jn-o'),lead=acts.firstElementChild;
      if(!(os.length&&lead&&os[os.length-1].offsetTop>lead.offsetTop+4))
        return false;
      optsTight=true;
      return true;
    }
    function moreMenu(b){
      commit(true);
      /* Open as page is along the foot (59e jnOpenFrom), so not in here
         as well; a note with no such button keeps the row */
      jnNoteMenu(b,page,note.id,{inEditor:true,close:close,
        pgDoor:!!acts.querySelector('.jn-ed-pgbtn'),
        redraw:function(){
          var g=jnFind(note.id,page);
          if(g){note=deep(g.note);seen=stored();sig=sigOf();drawAll();}
          else {done=true;
            if(o.onDone) o.onDone();}
        }});
    }
    /* Add: what can be put in the note */
    function addMenu(b){
      commit(true);
      var m=jnMenu('jn-addmenu');
      menuHead(m,'Add');
      /* a link to a note, by its name, from the note itself, as well as by
         [[, Ctrl+K and the button on Insert */
      if(!note.items) pjtMenuRow(m,bic('link'),'Link to note',function(){
        act('link');},'Link to another note (Ctrl+K)');
      pjtMenuRow(m,bic('plus'),'Field',function(){act('field',b);},
        'Add a date, a number, a tick or a choice');
      pjtMenuRow(m,bic('image'),'Picture',function(){act('pic');},
        'Add a picture from this computer');
      pjtMenuRow(m,bic('pen'),'Drawing',function(){act('draw');});
      pjtMenuRow(m,bic('checklist'),note.items?'Hide checkboxes':'Checkboxes',
        function(){act('items');},note.items?'Turn the checklist back into text'
        :'Turn each line into a tick box');
      jnMenuAt(b,m);
    }
    /* The foot. Add, then This note: the name of the buttons after it and
       the button that puts them away and brings them back (act 'opts').
       Each of them says what the note has: Pin and Date pressed, Colour
       wearing the note's colour. Under them, on a row of its own while
       they are out, what is done with the whole note -- Archive; Copy,
       move or delete; Open as page -- whether it is saved, and Close. */
    /* A press on one of these buttons ends the typing in a field, and what
       was typed draws the row again: not until the press is over, or the
       button goes from under it and its click is lost. Nor while a menu
       the button opened is up: it hangs from the button. */
    var pressing=false,late=false;
    function drawLate(){
      pressing=false;
      if(!late||done) return;
      if(overlayStack.length) setTimeout(drawLate,150);
      else drawActs();
    }
    acts.addEventListener('mousedown',function(){
      pressing=true;
      document.addEventListener('mouseup',function(){setTimeout(drawLate,30);},
        {capture:true,once:true});
    });
    function drawActs(){
      late=pressing;
      if(late) return;
      /* the button the keys were on is the same button afterwards */
      var ae=document.activeElement,open=false,
        had=ae&&acts.contains(ae)&&typeof ae.className==='string'
          ?(ae.className.match(/jn-(?:o|ed)-[a-z]+/g)||[]).pop():'';
      acts.innerHTML='';
      if(ro) acts.appendChild(jnEl('span','jn-ro','Read only in this project'));
      else if(note.bin){
        acts.appendChild(jnBtn(bic('undo'),'Restore','',function(){
          field('bin',null);close();}));
        acts.appendChild(jnBtn(bic('trash'),'Delete for good',
          'This cannot be undone',function(){
            changed=false;done=true;
            jnDo(page,[{k:'del',ids:[note.id]}]);
            if(o.onDone) o.onDone();
          }));
      } else {
        acts.appendChild(jnBtn(bic('plus'),'Add ▾','Add a link, field, picture, '
        +'drawing or checkboxes',
          function(b){addMenu(b);},'jn-ed-add'));
        open=optsOn();
        var tg=jnBtn(bic('notes'),'This note '+(open?'◂':'▸'),open?'Hide this note’s buttons'
        :'Pin, colour, labels, date and type',
          function(){act('opts');},'jn-ed-opts');
        tg.setAttribute('aria-expanded',String(open));
        acts.appendChild(tg);
        if(open){
          jnOptRows(note,!!ext.typeMenu).forEach(function(r){
            var b=jnBtn(r[0]==='color'?'<span class="jn-o-sw"></span>'
              :bic(r[1]),r[2],r[4],function(x){act(r[0],x);},'jn-o jn-o-'+r[0]);
            if(r[3]!=null) b.setAttribute('aria-pressed',String(r[3]));
            if(/▾$/.test(r[2])) b.setAttribute('aria-haspopup','true');
            if(r[0]==='color') jnPaint(b,note.color);
            acts.appendChild(b);
          });
          /* (what follows starts a row of its own) */
          acts.appendChild(jnEl('span','jn-ed-brk'));
        }
        if(wrote&&!o.brief) acts.appendChild(jnBtn(bic('archive'),
          note.arch?'Unarchive':'Archive',
          note.arch?'Put this note back among your notes'
        :'Put this note away without deleting it',
          function(){act('arch');},'jn-ed-arch'));
        if(!o.brief&&(wrote||(!jnEmpty(note)&&!o.unsaid)))
          /* labelled for what it holds, not "More..." */
          acts.appendChild(jnBtn(bic('menu'),jnPages().length>1
            ?'Copy, move or delete ▾':'Copy or delete ▾',
            '',
            function(b){moreMenu(b);},'jn-ed-more'));
      }
      /* (Open as page beside them, not in a row of its own over the note,
         the title pushed down) */
      if(!note.bin) moreActs.forEach(function(x){acts.appendChild(x);});
      acts.appendChild(jnEl('span','jn-spring'));
      /* (o.brief: a box in a side panel, whose card has the rest in its
         right-click menu) */
      if(!o.brief) acts.appendChild(when);
      /* a note open as a page has Back to notes instead of Close */
      if(o.layout!=='page') acts.appendChild(jnBtn(bic('tick'),'Close',
        'Close (Esc)',close,'jn-close'));
      acts.classList.toggle('is-open',open);
      if(optsWrap()){drawActs();return;}
      var same=had?acts.querySelector('.'+had):null;
      if(same) try{same.focus({preventScroll:true});}catch(e){}
      saveSay();
      footRow();
    }
    /* one row of buttons where the note is wide enough for all of them,
       with room kept for Saving… and Copy or delete, which come later */
    function footRow(){
      var brk=acts.querySelector('.jn-ed-brk');
      if(!brk||!acts.isConnected||getComputedStyle(acts).flexDirection==='column')
        return;
      var w=0;
      [].forEach.call(acts.children,function(b){
        if(b!==brk&&b!==when&&!b.classList.contains('jn-spring'))
          w+=b.offsetWidth+4;});
      brk.hidden=w+(acts.querySelector('.jn-ed-more')?110:240)<acts.clientWidth;
    }
    /* Whether the note's text is saved, where its last edit was: Saving…
       while it is on its way, Saved once the file or the browser has it,
       and the reason when it has not. It mirrors the Save button's own
       readout (10-decks statusSay), never ahead of it. When it was edited
       is the hover. A note of a page that is not on screen keeps its Edited
       time, because that page's save is its own. */
    function saveSay(){
      var ed=o.fresh&&!wrote?'':'Edited '+jnWhen(note.at);
      var s=!ro&&ed&&pres&&pres.name===page?jnSaveSay(!!timer):null;
      when.textContent=s&&s[0]?s[0]:ed;
      when.title=s&&s[0]?ed+'. '+s[2]:'';
      when.setAttribute('data-save',s&&s[0]?s[1]:'');
    }
    root._jnSave=saveSay;
    function drawAll(){
      tiDraw();ti.contentEditable=ro?'false':'true';
      alias.value=(note.aliases||[]).join(', ');alias.readOnly=ro;
      /* (a note being begun, and a read-only one, show it only when it
         has other names) */
      /* and every other note too: the line is hidden unless asked for
         through Other names at the note's foot, since it would stand under
         every title */
      alias.hidden=!aliasAsked&&!(note.aliases||[]).length;
      jnPaint(root,note.color);
      drawPics();drawBody();drawChips();drawActs();ext.draw();
      if(refs) refs.draw();
      saveSay();
    }
    function focusWords(){
      if(note.items){
        var f=note.items.filter(function(i){return !i.c;})[0];
        if(f) focusItem(f.id);
      } else if(bodyEl){
        try{
          if(!bodyEl.isContentEditable&&bodyEl._beginEdit) bodyEl._beginEdit();
          bodyEl.focus();
          var s=getSelection();s.selectAllChildren(bodyEl);s.collapseToEnd();
        }catch(e){}
      }
    }
    /* A letter, Backspace or Delete with the keys on one of the note's
       buttons, on the ribbon or nowhere (Pin just pressed) goes to the words
       being written, where the caret was: the title's, the item's or the
       text's. Nothing is prevented, so the key goes on to them. */
    function wordsBack(e){
      if(ro||done||note.bin||e.defaultPrevented||e.isComposing||e.ctrlKey
         ||e.metaKey||e.altKey||!e.key||e.key===' '
         ||(e.key.length!==1&&e.key!=='Backspace'&&e.key!=='Delete')) return false;
      var s=getSelection(),r=s.rangeCount?s.getRangeAt(0).cloneRange():null,
        n=r&&r.startContainer,el=n&&(n.nodeType===1?n:n.parentNode),
        h=el&&scroll.contains(el)&&el.closest?el.closest('.jn-ed-title,.jn-it-t'):null;
      if(h) try{h.focus({preventScroll:true});}catch(x){}
      else focusWords();
      if(n&&scroll.contains(n)&&(h||main.contains(n))){
        s.removeAllRanges();s.addRange(r);}
      var a=document.activeElement;
      return scroll.contains(a)&&a.isContentEditable;
    }
    root.__jnWords=wordsBack;
    /* Undo and Redo on the bar: this note's own steps, the words' first when
       the keys were last in them, its colour, labels and the like first
       when they were not. False when it has none left. */
    var inWords=true;
    root.addEventListener('focusin',function(e){
      inWords=main.contains(e.target)||ti.contains(e.target);});
    root.__jnUndo=function(back){
      if(ro||done) return false;
      function words(){
        if(document.activeElement===ti
           &&document.execCommand(back?'undo':'redo')) return true;
        var j=!note.items&&bodyEl&&edSeal(bodyEl);
        if(j&&(back?j.st:j.re).some(function(t){return t.put||t.recs.length;})){
          edHistory(bodyEl,back);soon();return true;}
        return itemsHistory(back);
      }
      var did=inWords?words()||ownHistory(back):ownHistory(back)||words();
      updateUndoBtns();
      return did;
    };
    root.__jnCan=function(back){
      var j=!note.items&&bodyEl&&bodyEl.__jvJ;
      return !ro&&!done&&((back?ownWas:ownNext).length>0
        ||(back?itWas:itNext).length>0
        ||!!j&&(back?j.st:j.re).some(function(t){return t.put||t.recs.length;}));
    };
    /* what was kept since the last step of the file's is one, unless it has
       all been taken back */
    var sig0=sig;
    function step(){
      if(!changed||!pres||pres.name!==page||sigOf()===sig0) return;
      changed=false;sig0=sigOf();
      markDirty();
    }
    root.__jnSettle=function(){if(!ro&&!done){commit(true);step();}};
    root.__jnPage=function(old,nm){if(page===old) page=nm;};
    function close(){
      if(done) return;
      if(ro){done=true;if(o.onDone) o.onDone();jnTxSync();return;}
      /* the words' editor lets go first (its blur keeps what it holds) */
      if(bodyEl&&bodyEl.isContentEditable) try{bodyEl.blur();}catch(e){}
      if(jnTxNow===bodyEl) jnTxNow=null;
      jnTxSync();                    /* (Home's notes again: 59c jnHomeSync) */
      read();
      /* the empty items of a checklist are not items */
      if(note.items&&note.items.some(function(i){return i.t.trim();}))
        note.items=note.items.filter(function(i){return i.t.trim();});
      jnLeaving=true;
      try{commit(true);}finally{jnLeaving=false;}
      done=true;
      if(wrote&&jnEmpty(note)) jnDo(page,[{k:'del',ids:[note.id]}]);
      else step();
      if(o.onDone) o.onDone(wrote&&!jnEmpty(note)?note:null);
      updateUndoBtns();
    }
    ti.addEventListener('input',soon);
    /* the ribbon's Font and Colour groups for the title's words, a
       checklist's title too */
    ti.addEventListener('focus',function(){jnTitleNow=ti;jnTxSync();});
    ti.addEventListener('blur',function(){setTimeout(jnTxSync,0);});
    ti.addEventListener('keydown',function(e){
      if(e.key==='Enter'){e.preventDefault();focusWords();return;}
      /* Ctrl+B, I and U as the ribbon's B, I and U: real <b>, <i> and <u>,
         which rich words keep (the browser's own may write a style that
         they drop) */
      if((e.ctrlKey||e.metaKey)&&!e.altKey&&!e.shiftKey){
        var cmd={b:'bold',i:'italic',u:'underline'}[String(e.key).toLowerCase()];
        if(!cmd) return;
        e.preventDefault();
        if(!ro&&(runStyleSelection(cmd)||runStyleCaret(cmd))
           &&typeof showFmt==='function') showFmt();
      }
    });
    /* words pasted into the title are its words on one line, with no look
       of their own; a picture pasted is the note's (below) */
    ti.addEventListener('paste',function(e){
      var cd=e.clipboardData;
      if(!cd||(cd.files&&cd.files.length)) return;
      e.preventDefault();
      var t=String(cd.getData('text/plain')||'').replace(/\s*[\r\n]+\s*/g,' ');
      if(t&&!ro) try{document.execCommand('insertText',false,t);}catch(err){}
    });
    alias.addEventListener('input',soon);
    alias.addEventListener('keydown',function(e){
      if(e.key==='Enter'){e.preventDefault();focusWords();}});
    root.addEventListener('keydown',itemsKey,true);
    root.addEventListener('keydown',function(e){
      /* the file's own keys, with the note as it is now. The Quick note
         over Home has no file on screen to save it with. */
      if(fileKey(e)){
        commit(true);
        if(deckEl.hidden&&/^s$/i.test(e.key)){
          e.preventDefault();
          if(pres&&saveTarget==='project'&&APP.mode==='app') saveNow();
        }
        return;
      }
      /* and Find, from the pane beside a page: the page's (keysHeld) */
      if(findKey(e)&&root.closest('#jnpane')) return;
      if((e.ctrlKey||e.metaKey)&&!e.altKey){
        var k=e.key.toLowerCase();
        /* off the words (a field undoes its own typing): the note's
           other steps (ownHistory) */
        var t=e.target,typing=!!t&&(t.isContentEditable||t.tagName==='TEXTAREA'
          ||(t.tagName==='INPUT'&&/^(text|search|number|date|url|email)$/
            .test(t.type)));
        if(!ro&&!typing&&!e.defaultPrevented&&(k==='z'||k==='y')
           &&ownHistory(k==='z'&&!e.shiftKey)){
          e.preventDefault();e.stopPropagation();return;}
        if(k==='enter'){e.preventDefault();e.stopPropagation();close();return;}
      }
      if(e.key==='Escape'&&!e.defaultPrevented){
        e.preventDefault();e.stopPropagation();close();return;}
      if(e.target===root||acts.contains(e.target)) wordsBack(e);
      e.stopPropagation();
    });
    root.addEventListener('paste',function(e){
      if(e.defaultPrevented) return;
      var cd=e.clipboardData;
      if(cd&&addFiles(cd.files)){e.preventDefault();}
      e.stopPropagation();
    });
    root.addEventListener('dragover',function(e){
      if([].indexOf.call((e.dataTransfer||{}).types||[],'Files')>=0){
        e.preventDefault();e.stopPropagation();}});
    root.addEventListener('drop',function(e){
      var fs=(e.dataTransfer||{}).files;
      if(addFiles(fs)){e.preventDefault();e.stopPropagation();}
    });
    /* A note linked to is renamed while this one is open: the links here
       say the new name (jnNamesFollow). With nothing of this note's waiting
       to be kept, that is not an edit of it: the note as kept says the new
       names too, written by the same follow. */
    root.__jnRelink=function(){
      if(ro||done) return;
      read();
      follow();
      var clean=!timer&&sigOf()===sig,any=false;
      (note.items?$$('.jn-it-t',main):bodyEl?[bodyEl]:[]).forEach(function(el){
        if(!jnLinkTextsNow(el)) return;
        any=true;
        var r=el.closest('.jn-it'),i=note.items&&r?itemAt(r.dataset.id):-1;
        if(i>=0) itemSet(note.items[i],jnItemFrom(el));
      });
      if(!any) return;
      read();
      if(clean) sig=sigOf();
    };
    drawAll();
    jnTxSync();                      /* (Home's words now: 59c jnHomeSync) */
    return {el:root,close:close,commit:commit,act:act,
      addAct:function(x){moreActs.push(x);drawActs();},
      note:function(){return note;},focus:function(where){
      function caret(){
        /* (the caret at the end of the title's words) */
        if(where==='title') try{ti.focus();var s=getSelection();
          s.selectAllChildren(ti);s.collapseToEnd();}catch(e){}
        else focusWords();
      }
      /* at once where it is on the page, for the words typed straight after
         the key that opened it; a note not on the page yet waits */
      var at=ti.isConnected;
      if(at) caret();
      setTimeout(function(){
        if(!at) caret();
        /* on the page now, so its width is known: a narrow note begins
           with This note's buttons put away (jnOptsOpen) */
        if(acts.querySelector('.jn-ed-opts')
           &&(optsOn()!==acts.classList.contains('is-open')||optsWrap()))
          drawActs();
        else footRow();
      },0);
    },id:note.id,
    /* kept on another page from here on (Keep in), still being written */
    setPage:function(to){
      if(!to||to===page) return;
      commit(true);
      if(wrote) jnMoveTo(page,[note.id],to,true);
      page=to;
    }};
  }
  /* what is being written is kept at once when the window is left or shut,
     or the last half second of typing is lost */
  function jnFlush(){
    jnLeaving=true;
    try{
      if(jnOpenNow) jnOpenNow.commit(true);
      if(jnQuickNow) jnQuickNow.commit(true);
      jnBoards.forEach(function(b){if(b.take) b.take.commit(true);});
    } finally {jnLeaving=false;}
  }
  function jnAskPics(fn){
    var i=jnEl('input');i.type='file';i.accept='image/*';i.multiple=true;
    i.style.display='none';
    document.body.appendChild(i);
    i.addEventListener('change',function(){fn(i.files);i.remove();});
    i.click();
  }

  /* ---- A note opened, over whatever is on screen ------------------------- */
  var jnOpenNow=null;
  function jnOpen(page,id,o){
    if(jnOpenNow) jnOpenNow.close();
    o=o||{};
    var got=o.note?{page:page,note:o.note}:jnFind(id,page);
    if(!got){toast('That note is not in this browser');return;}
    /* what Go to note offers first */
    if(!o.fresh&&typeof jnRecentAdd==='function') jnRecentAdd(got.note.id);
    var back=document.activeElement;
    var sh=jnEl('div','jn-modal');
    sh.id='jn-modal';
    sh.setAttribute('role','dialog');sh.setAttribute('aria-modal','true');
    sh.setAttribute('aria-label','Note');
    var ed=jnEditor({page:got.page,note:got.note,fresh:!!o.fresh,
      unsaid:!!o.unsaid,makePage:o.makePage,onDone:function(n){
      sh.remove();
      document.removeEventListener('pointerdown',offBars,true);
      if(jnOpenNow===me) jnOpenNow=null;
      if(o.onDone) o.onDone(n);
      jnBoardsDraw();
      if(back&&back.isConnected) try{back.focus({preventScroll:true});}catch(e){}
    }});
    var me={close:ed.close,commit:ed.commit,el:sh,ed:ed};
    jnOpenNow=me;
    sh.appendChild(ed.el);
    /* a press on the shade closes it, but not the second press of the
       double-click that opened it */
    sh.addEventListener('mousedown',function(e){
      if(e.target!==sh) return;
      e.preventDefault();
      if(e.detail<2) ed.close();
    });
    sh.addEventListener('click',function(e){e.stopPropagation();});
    /* A press on the bars above the note, where it is no control, closes
       it as a press on the shade does; the ribbon's controls are the
       note text's */
    function offBars(e){
      var t=e.target;
      if(e.button!==0||!t||!t.closest||sh.contains(t)) return;
      if(!t.closest('#edit-tools,.deck-qat,#apptop,.open-tabs-row,#rbn-tabs'))
        return;
      if(t.closest('button,input,select,textarea,a,label,[role],[tabindex],'
        +'[contenteditable]')) return;
      ed.close();
    }
    document.addEventListener('pointerdown',offBars,true);
    /* Under the ribbon, whose Font, Paragraph and Styles are the note text's
       (a logbook's are): otherwise the shade over the page would begin at
       the top of the window and a press on the ribbon would close the
       note. */
    var et=$('#edit-tools');
    if(et&&et.offsetParent){
      var eb=et.getBoundingClientRect().bottom;
      if(eb>0) sh.style.top=Math.round(eb)+'px';
    }
    /* (design pass 4: over the notes, not half over a project's files down
       the side -- the shade still covers them, so a press there is not a
       file opened under the note) */
    var dr=deckEl.getBoundingClientRect();
    if(dr.width>200){
      sh.style.paddingLeft=Math.round(Math.max(0,dr.left)+16)+'px';
      sh.style.paddingRight=Math.round(Math.max(0,innerWidth-dr.right)+16)+'px';
    }
    deckEl.appendChild(sh);
    ed.focus(o.focus);
    return me;
  }
  /* The note open and the windows over it, shut: the file under them goes
     (deckLeaving), a show starts, or a page of the project comes up. What
     was written, drawn or typed as a name is kept first, as a step of the
     file it is in. Each window says how it is shut (__jnShut); the last one
     opened goes first. The Quick note is about no file (jnQuickBox). */
  function jnShut(){
    $$('.jn-modal').reverse().forEach(function(sh){
      if(!sh.__jnShut) return;
      var f=document.activeElement;
      if(f&&sh.contains(f)) try{f.blur();}catch(e){}
      sh.__jnShut();
    });
    if(jnOpenNow) jnOpenNow.close();
  }
  /* A key pressed while a note, or another window of the notes, is in front
     and the keyboard is not in it: it is on the file's tab or a button of
     the ribbon, or nowhere, the button in hand having been drawn again or
     greyed out. Escape is that window's own (a drawing asks first), and a
     letter goes on to the note's words. Asked by whoever hears the keys of
     the page behind: 55, 59c jnPageKey, and jnBoot where no file is open.
     Returns whether the key was the window's. */
  function jnFrontKey(e){
    var w=e.defaultPrevented?null:keySheet(),t=e.target;
    if(!w||!w.matches('.jn-modal')||w.contains(t)) return false;
    var ed=w.querySelector('.jn-ed');
    if(e.key==='Escape'){
      e.preventDefault();
      (ed||w).dispatchEvent(new KeyboardEvent('keydown',
        {key:'Escape',cancelable:true}));
      return true;
    }
    return !!(ed&&ed.__jnWords&&t&&t.closest)&&(t===document.body
      ||!!t.closest('.edit-tools button,.rbn-tabs button'))&&ed.__jnWords(e);
  }

  /* a note's picture seen whole, over the note: a press or Esc closes it */
  function jnPicView(src,alt){
    var sh=jnEl('div','jn-modal jn-picview');
    sh.setAttribute('role','dialog');sh.setAttribute('aria-modal','true');
    sh.setAttribute('aria-label','Picture');
    sh.title='Close (Esc)';
    var im=jnEl('img');im.src=src;im.alt=alt||'';
    sh.appendChild(im);
    var back=document.activeElement;
    function shut(){
      sh.remove();
      if(back&&back.isConnected) try{back.focus({preventScroll:true});}catch(e){}
    }
    sh.__jnShut=shut;
    sh.addEventListener('mousedown',function(e){e.stopPropagation();});
    sh.addEventListener('click',function(e){
      e.stopPropagation();
      if(e.detail<2) shut();          /* not a double-click's second press */
    });
    sh.addEventListener('keydown',function(e){
      e.stopPropagation();
      if(e.key==='Escape'){e.preventDefault();shut();}});
    sh.tabIndex=-1;
    deckEl.appendChild(sh);
    try{sh.focus();}catch(e){}
  }

  /* ---- A drawing --------------------------------------------------------- */
  function jnDraw(fn){
    var sh=jnEl('div','jn-modal jn-drawing');
    sh.setAttribute('role','dialog');sh.setAttribute('aria-modal','true');
    sh.setAttribute('aria-label','Drawing');
    var box=jnEl('div','jn-dr');
    var bar=jnEl('div','jn-dr-bar');
    var cv=jnEl('canvas','jn-dr-cv');
    cv.width=1200;cv.height=800;
    var cx=cv.getContext('2d');
    var st={tool:'pen',color:'#1f2328',w:4},strokes=[],undone=[],now=null;
    function paint(){
      cx.globalAlpha=1;
      cx.fillStyle='#ffffff';cx.fillRect(0,0,cv.width,cv.height);
      strokes.concat(now?[now]:[]).forEach(function(s){
        cx.globalAlpha=s.tool==='mark'?.38:1;
        cx.strokeStyle=s.tool==='rub'?'#ffffff':s.color;
        cx.lineWidth=s.w;cx.lineCap='round';cx.lineJoin='round';
        cx.beginPath();
        s.p.forEach(function(q,i){
          if(!i) cx.moveTo(q[0],q[1]);
          else {
            var l=s.p[i-1];
            cx.quadraticCurveTo(l[0],l[1],(l[0]+q[0])/2,(l[1]+q[1])/2);
          }
        });
        var z=s.p[s.p.length-1];
        cx.lineTo(z[0]+(s.p.length<2?.1:0),z[1]);
        cx.stroke();
      });
      cx.globalAlpha=1;
      un.disabled=!strokes.length;re.disabled=!undone.length;
      add.disabled=!strokes.length;
    }
    function at(e){
      var r=cv.getBoundingClientRect();
      return [(e.clientX-r.left)/r.width*cv.width,(e.clientY-r.top)/r.height*cv.height];
    }
    cv.addEventListener('pointerdown',function(e){
      if(e.button!==0) return;
      e.preventDefault();
      try{cv.setPointerCapture(e.pointerId);}catch(x){}
      now={tool:st.tool,color:st.color,
        w:st.tool==='rub'?st.w*6:st.tool==='mark'?st.w*5:st.w,p:[at(e)]};
      paint();
    });
    cv.addEventListener('pointermove',function(e){
      if(!now) return;
      now.p.push(at(e));paint();
    });
    function lift(){
      if(!now) return;
      strokes.push(now);undone=[];now=null;paint();
    }
    cv.addEventListener('pointerup',lift);
    cv.addEventListener('pointercancel',lift);
    var tools={};
    function tool(k,ic,lab,tip){
      var b=jnBtn(ic,lab,tip,function(){st.tool=k;sync();});
      tools[k]=b;bar.appendChild(b);
    }
    tool('pen',bic('pen'),'Pen','Draw a line');
    tool('mark',bic('highlighter'),'Highlighter','Draw a see-through band');
    tool('rub',bic('eraser'),'Eraser','Rub lines out');
    var cs=jnEl('div','jn-sws jn-dr-cols');
    ['#1f2328','#e5534b','#e8833a','#dfb02e','#4fa85a','#4a90d9','#9a6dd7']
      .forEach(function(c){
        var b=jnEl('button','jn-sw jn-sw-solid');b.type='button';
        b.style.setProperty('--jn',c);
        b.title='Draw in this colour';b.setAttribute('aria-label','Colour '+c);
        b.addEventListener('click',function(e){
          e.stopPropagation();st.color=c;if(st.tool==='rub') st.tool='pen';sync();});
        b.dataset.c=c;cs.appendChild(b);
      });
    bar.appendChild(cs);
    var ws=jnEl('label','jn-dr-w','Thickness');
    var wi=jnEl('input');wi.type='range';wi.min='2';wi.max='20';wi.value='4';
    wi.addEventListener('input',function(){st.w=+wi.value;});
    ws.appendChild(wi);bar.appendChild(ws);
    var un=jnBtn(bic('undo'),'Undo','Ctrl+Z',function(){
      if(strokes.length) undone.push(strokes.pop());paint();});
    var re=jnBtn(bic('redo'),'Redo','Ctrl+Y',function(){
      if(undone.length) strokes.push(undone.pop());paint();});
    bar.appendChild(un);bar.appendChild(re);
    function sync(){
      Object.keys(tools).forEach(function(k){
        tools[k].setAttribute('aria-pressed',String(k===st.tool));});
      $$('.jn-sw',cs).forEach(function(b){
        b.classList.toggle('on',b.dataset.c===st.color&&st.tool!=='rub');});
    }
    var foot=jnEl('div','jn-dr-foot');
    foot.appendChild(jnEl('span','jn-spring'));
    foot.appendChild(jnBtn('','Cancel','Esc',
      leave));
    var add=jnBtn(bic('plus'),'Add drawing','Put the drawing in the note',function(){
      /* the part drawn on, with a margin, not the whole sheet */
      var x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;
      strokes.forEach(function(s){if(s.tool!=='rub') s.p.forEach(function(q){
        x0=Math.min(x0,q[0]-s.w);y0=Math.min(y0,q[1]-s.w);
        x1=Math.max(x1,q[0]+s.w);y1=Math.max(y1,q[1]+s.w);});});
      x0=Math.max(0,x0-24);y0=Math.max(0,y0-24);
      x1=Math.min(cv.width,x1+24);y1=Math.min(cv.height,y1+24);
      var out=cv;
      if(x1>x0&&y1>y0){
        out=document.createElement('canvas');
        out.width=Math.round(x1-x0);out.height=Math.round(y1-y0);
        out.getContext('2d').drawImage(cv,x0,y0,x1-x0,y1-y0,0,0,out.width,out.height);
      }
      var u=out.toDataURL('image/png');
      shut();fn(u);
    },'primary');
    foot.appendChild(add);
    function shut(){sh.remove();}
    /* the page under it goes: what is drawn is put in the note */
    sh.__jnShut=function(){if(strokes.length) add.click(); else shut();};
    /* lines drawn are asked about before they go: nothing brings them back */
    function leave(){
      if(!strokes.length){shut();return;}
      askYes({title:'Discard the drawing?',
        what:'The drawing is not in the note yet.',ok:'Discard',
        cancel:'Keep drawing',danger:true},function(y){
        if(y===true) shut(); else try{sh.focus();}catch(e){}});
    }
    sh.addEventListener('keydown',function(e){
      e.stopPropagation();
      if(e.key==='Escape'){e.preventDefault();leave();}
      var k=e.key.toLowerCase();
      if((e.ctrlKey||e.metaKey)&&k==='z'){e.preventDefault();un.click();}
      if((e.ctrlKey||e.metaKey)&&k==='y'){e.preventDefault();re.click();}
    });
    sh.addEventListener('click',function(e){e.stopPropagation();});
    box.appendChild(bar);box.appendChild(cv);box.appendChild(foot);
    sh.appendChild(box);deckEl.appendChild(sh);
    sync();paint();
    sh.tabIndex=-1;
    try{sh.focus();}catch(e){}
  }

  /* ---- What can be done with a note -------------------------------------- */
  /* some notes' fields set, with a way back in the toast when `say` */
  function jnSet(items,f,say){
    var by={},was=[];
    items.forEach(function(x){
      (by[x.page]=by[x.page]||[]).push(x.id);
      var g=jnFind(x.id,x.page);
      if(g) was.push({page:g.page,note:deep(g.note)});
    });
    var hit=false;
    Object.keys(by).forEach(function(p){
      if(jnDo(p,[{k:'set',ids:by[p],f:f}])) hit=true;});
    if(say&&hit) toastActs(say,[['Undo',function(){
      was.forEach(function(w){jnDo(w.page,[{k:'put',note:w.note}]);});
    }]],7000);
  }
  function jnBin(items){
    var n=items.length;
    jnSet(items,{bin:Date.now(),pin:null},n===1?'Note moved to the bin'
      :n+' notes moved to the bin');
  }
  function jnArch(items,on){
    var n=items.length;
    jnSet(items,on?{arch:1,pin:null}:{arch:null},
      (n===1?'Note ':n+' notes ')+(on?'archived':'back among your notes'));
  }
  function jnCopyOf(page,id,ops){
    var g=jnFind(id,page);
    if(!g) return '';
    var c=deep(g.note);
    c.id=jnId();c.made=c.at=Date.now();delete c.pin;delete c.told;
    delete c.day;                    /* (a day has one daily note) */
    delete c.tday;                   /* (and one template for them) */
    var l=jnNotesOf(g.page),at=0;
    l.forEach(function(n,i){if(n.id===id) at=i+1;});
    if(ops){ops.push({page:g.page,op:{k:'put',note:c,at:at}});return c.id;}
    jnPut(g.page,c,false,at);
    return c.id;
  }
  /* copies of several notes: one undo step for each page, each copy after
     its note (the last places first, so none moves another) */
  function jnCopyMany(items){
    var ops=[],by={};
    items.forEach(function(x){jnCopyOf(x.page,x.id,ops);});
    ops.forEach(function(o){(by[o.page]=by[o.page]||[]).push(o.op);});
    Object.keys(by).forEach(function(p){
      jnDo(p,by[p].sort(function(a,b){return b.at-a.at;}));});
  }
  /* Notes put on page `to` say there what they said on `page`: a type that
     page `to` does not have is made there, and a field its type lacks there
     is the note's own. `ops` are the puts; a types op goes before them. */
  function jnTypesTo(ops,page,to){
    var have=jnTypesOf(to),more=[];
    ops.forEach(function(o){
      var n=o.note,t=n.type?jnTypeOf(page,n.type):null,u;
      if(!t) return;
      u=have.concat(more).filter(function(x){return x.id===t.id;})[0];
      if(!u){more.push(deep(t));return;}
      var miss=t.props.filter(function(p){
        return (n.props||{})[p.id]!=null&&!u.props.concat(n.fields||[])
          .some(function(q){return q.id===p.id;});});
      if(miss.length) n.fields=(n.fields||[]).concat(deep(miss));
    });
    if(more.length) ops.unshift({k:'types',list:have.concat(more)});
    return ops;
  }
  /* the notes moved from one page to another, as they were put there */
  var jnMoves=[];
  function jnMoveTo(page,ids,to,quiet){
    var ns=ids.map(function(id){return jnFind(id,page);}).filter(Boolean);
    if(!ns.length||to===page) return;
    /* (a page that is read only keeps its notes, and says so) */
    if(typeof jnRo==='function'&&jnRo(page)){
      jnDo(page,[{k:'del',ids:ids}]);return;}
    var ops=ns.slice().reverse().map(function(g){
      return {k:'put',note:deep(g.note)};});
    /* put there first: a note is never in neither */
    if(!jnDo(to,typeof jnTypesTo==='function'?jnTypesTo(ops,page,to):ops)) return;
    jnNotesOf(to).forEach(function(n){
      if(ids.indexOf(n.id)>=0)
        jnMoves.push({id:n.id,from:page,to:to,said:JSON.stringify(n),back:null});});
    jnDo(page,[{k:'del',ids:ids}]);
    if(!quiet) toast((ids.length===1?'Note':ids.length+' notes')+' moved to “'
      +jnPageName(to)+'”',4000);
  }
  /* A move undone (10 histRestore): the note is back on the page it left, so
     it is taken off the one it went to, unless it was changed there; redone,
     it goes there again. */
  function jnMovesSync(){
    jnMoves.forEach(function(m){
      if(!pres||m.from!==pres.name) return;
      function on(p){return jnNotesOf(p).filter(function(n){
        return n.id===m.id;})[0]||null;}
      var here=on(m.from),there=on(m.to);
      if(here&&there&&JSON.stringify(there)===m.said){
        m.back=deep(there);jnDo(m.to,[{k:'del',ids:[m.id]}],true);
      } else if(!here&&!there&&m.back){
        jnDo(m.to,[{k:'put',note:m.back}],true);m.back=null;}
    });
  }
  function jnCopyWords(items){
    var t=items.map(function(x){
      var g=jnFind(x.id,x.page);if(!g) return '';
      var ti=String(g.note.title||'').trim();
      return (ti?ti+'\n':'')+jnWords(g.note);
    }).join('\n\n');
    try{
      navigator.clipboard.writeText(t).then(function(){
        toast('Copied the words of '+(items.length===1?'the note':items.length+' notes'));
      },function(){toast('The browser did not allow the copy');});
    }catch(e){toast('The browser did not allow the copy');}
  }
  /* a right-click on one of several selected notes: all of them */
  function jnManyMenu(btn,l,ev,unsel){
    var m=jnMenu(),ns=l.map(function(x){return (jnFind(x.id,x.page)||{}).note;})
      .filter(Boolean),ps=[],at=btn||document.body;
    l.forEach(function(x){if(ps.indexOf(x.page)<0) ps.push(x.page);});
    menuHead(m,l.length+' notes');
    if(ns.every(function(n){return n.bin;})){
      pjtMenuRow(m,bic('undo'),'Restore',function(){jnSet(l,{bin:null});unsel();});
      pjtMenuRow(m,bic('trash'),'Delete for good',function(){
        unsel();
        ps.forEach(function(p){jnDo(p,[{k:'del',ids:l.filter(function(x){
          return x.page===p;}).map(function(x){return x.id;})}]);});},'','warn');
      jnMenuAt(btn,m,ev);return;
    }
    function every(k){return ns.every(function(n){return n[k];});}
    var pin=every('pin'),fold=every('fold'),arch=every('arch');
    pjtMenuRow(m,bic('pin'),pin?'Unpin':'Pin to the top',function(){
      jnSet(l,pin?{pin:null}:{pin:1,arch:null});});
    pjtMenuRow(m,bic('palette'),'Colour',function(){
      jnColorMenu(at,null,function(c){jnSet(l,{color:c||null});});});
    pjtMenuRow(m,bic('tag'),'Labels',function(){
      var have=(ns[0].labels||[]).filter(function(x){return ns.every(function(n){
        return (n.labels||[]).indexOf(x)>=0;});});
      jnLabelMenu(at,ps,have,function(x,on){jnLabelOn(l,x,on);});});
    pjtMenuRow(m,bic('clock'),'Reminder',function(){
      jnDueMenu(at,null,function(v){jnSet(l,{due:v||null,told:null});});});
    pjtMenuRow(m,bic('types'),'Type',function(){
      jnTypeMenu(at,ps[0],'-',function(id){jnSet(l,{type:id||null});});});
    pjtMenuRow(m,bic('width'),'Size',function(){
      jnSizeMenu(at,function(f){jnSet(l,f);});});
    pjtMenuRow(m,bic(fold?'expand':'collapse'),fold?'Show the whole notes'
      :'Collapse to their headings',function(){jnSet(l,{fold:fold?null:1});});
    pjtMenuRow(m,bic('archive'),arch?'Unarchive':'Archive',function(){
      unsel();jnArch(l,!arch);});
    menuLine(m);
    pjtMenuRow(m,bic('copy'),'Make copies',function(){jnCopyMany(l);unsel();});
    pjtMenuRow(m,bic('paste'),'Copy the words',function(){jnCopyWords(l);});
    var others=jnPages().filter(function(p){return ps.indexOf(p)<0&&!jnRo(p);});
    if(others.length) pjtMenuRow(m,bic('export'),'Move to another notes page',
      function(){jnPageMenu(at,others,'Move to',function(to){
        unsel();
        ps.forEach(function(p){jnMoveTo(p,l.filter(function(x){
          return x.page===p;}).map(function(x){return x.id;}),to);});});});
    if(typeof jnUseRows==='function') jnUseRows(m,l,{});
    menuLine(m);
    pjtMenuRow(m,bic('trash'),'Delete',function(){unsel();jnBin(l);},
      'Move the notes to the bin','warn');
    jnMenuAt(btn,m,ev);
  }
  /* the More menu: on a card, in a note being written, at a right-click */
  function jnNoteMenu(btn,page,id,o,ev){
    var g=jnFind(id,page);if(!g) return;
    o=o||{};
    if(o.many&&o.many.length>1){jnManyMenu(btn,o.many,ev,o.unsel);return;}
    var n=g.note,m=jnMenu(),one=[{page:g.page,id:id}];
    function after(){if(o.redraw) o.redraw();}
    if(n.bin){
      pjtMenuRow(m,bic('undo'),'Restore',function(){
        jnSet(one,{bin:null});after();});
      pjtMenuRow(m,bic('trash'),'Delete for good',function(){
        jnDo(g.page,[{k:'del',ids:[id]}]);after();},'','warn');
      jnMenuAt(btn,m,ev);return;
    }
    if(!o.inEditor){
      pjtMenuRow(m,bic('notes'),'Open',function(){jnOpen(g.page,id);});
      if(typeof jnPageRow==='function') jnPageRow(m,g);
      menuLine(m);
      /* Pin, Colour, Labels, Reminder, Type: the order of the selection's
         bar and of an open note's foot */
      pjtMenuRow(m,bic('pin'),n.pin?'Unpin':'Pin to the top',function(){
        jnSet(one,n.pin?{pin:null}:{pin:1,arch:null});after();});
      pjtMenuRow(m,bic('palette'),'Colour',function(){
        jnColorMenu(btn||document.body,n.color,function(c){
          jnSet(one,{color:c||null});after();});});
      pjtMenuRow(m,bic('tag'),'Labels',function(){
        jnLabelMenu(btn||document.body,[g.page],(n.labels||[]).slice(),
          function(l,on){jnLabelOn(one,l,on);});});
      pjtMenuRow(m,bic('clock'),'Reminder',function(){
        jnDueMenu(btn||document.body,n.due,function(v){
          jnSet(one,{due:v||null,told:null});after();});});
      pjtMenuRow(m,bic('types'),'Type',function(){
        jnTypeMenu(btn||document.body,g.page,n.type||'',function(id){
          jnSet(one,{type:id||null});after();});});
      menuLine(m);
      pjtMenuRow(m,bic(n.fold?'expand':'collapse'),n.fold?'Show the whole note'
        :'Collapse the note to its heading',function(){
          jnSet(one,{fold:n.fold?null:1});after();});
      pjtMenuRow(m,bic('plus'),'Add field',function(){
        jnOpen(g.page,id);
        setTimeout(function(){
          if(jnOpenNow&&jnOpenNow.ed) jnOpenNow.ed.act('field');},60);
      },'Add a date, a number, a tick or a choice');
      pjtMenuRow(m,bic('checklist'),n.items?'Hide checkboxes':'Show checkboxes',
        function(){
          var c=deep(n);
          if(c.items) jnToText(c); else jnToItems(c);
          c.at=Date.now();jnPut(g.page,c);after();
        });
    }
    if(n.items&&n.items.some(function(i){return i.c;})){
      pjtMenuRow(m,bic('undo'),'Untick every item',function(){
        var c=deep(n);c.items.forEach(function(i){delete i.c;});
        c.at=Date.now();jnPut(g.page,c);after();});
      pjtMenuRow(m,bic('trash'),'Delete the ticked items',function(){
        var c=deep(n);c.items=c.items.filter(function(i){return !i.c;});
        if(!c.items.length) c.items=[{id:jnId(),t:''}];
        c.at=Date.now();jnPut(g.page,c);after();});
    }
    var others=jnPages().filter(function(p){return p!==g.page&&!jnRo(p);});
    if(m.lastElementChild) menuLine(m);
    pjtMenuRow(m,bic('copy'),'Make a copy',function(){
      jnCopyOf(g.page,id);if(o.close) o.close();else after();});
    pjtMenuRow(m,bic('paste'),'Copy the words',function(){jnCopyWords(one);});
    if(typeof jnLinkRows==='function')
      jnLinkRows(m,g,!!o.pgDoor||!o.inEditor);
    if(others.length) pjtMenuRow(m,bic('export'),'Move to another notes page',
      function(){jnPageMenu(btn,others,'Move to',function(p){
        if(o.close) o.close();
        jnMoveTo(g.page,[id],p);
      });});
    if(o.uses!==false&&typeof jnUseRows==='function') jnUseRows(m,one,o);
    menuLine(m);
    if(!o.inEditor)
      pjtMenuRow(m,bic('archive'),n.arch?'Unarchive':'Archive',function(){
        jnArch(one,!n.arch);after();});
    pjtMenuRow(m,bic('trash'),'Delete',function(){
      if(o.close) o.close();
      jnBin(one);
    },'Move the note to the bin','warn');
    jnMenuAt(btn,m,ev);
  }
  function jnPageMenu(btn,pages,head,fn){
    var m=jnMenu();
    menuHead(m,head);
    pages.forEach(function(p){
      pjtMenuRow(m,bic('notes'),jnPageName(p),function(){fn(p);});});
    jnMenuAt(btn,m);
  }
  function jnLabelOn(items,l,on){
    var by={};
    items.forEach(function(x){
      var g=jnFind(x.id,x.page);if(!g) return;
      var ls=(g.note.labels||[]).filter(function(y){return y!==l;});
      if(on) ls.push(l);
      (by[g.page]=by[g.page]||[]).push({k:'set',ids:[x.id],
        f:{labels:ls.length?ls:null}});
    });
    Object.keys(by).forEach(function(p){jnDo(p,by[p]);});
  }

  /* ---- A note's size: the choices ---- */
  function jnSizeMenu(b,fn){
    var m=jnMenu();
    [['Normal',{span:null,ht:null},'One column wide, as tall as its words'],
     ['Wide',{span:2},'Two columns wide'],
     ['Wider',{span:3},'Three columns wide'],
     ['Full width',{span:6},'As wide as the page']].forEach(function(x){
      pjtMenuRow(m,bic('width'),x[0],function(){fn(x[1]);},x[2]);});
    menuLine(m);
    [['Tall',{ht:480},'A height of its own, taller than most notes'],
     ['Fit the words',{ht:null},'As tall as its words']].forEach(function(x){
      pjtMenuRow(m,bic('rowheight'),x[0],function(){fn(x[1]);},x[2]);});
    jnMenuAt(b,m);
  }
  /* ---- A CARD ------------------------------------------------------------ */
  var JN_CARD_ITEMS=12;
  function jnCard(B,page,n){
    var c=jnEl('article','jn-card'+(n.pin?' is-pin':''));
    c.dataset.id=n.id;c.dataset.page=page;
    if(n.span) c.dataset.span=String(n.span);
    if(n.ht) c.dataset.ht=String(n.ht);
    c.tabIndex=0;
    c.setAttribute('role','listitem');
    c.setAttribute('aria-label',jnCardSay(page,n));
    jnPaint(c,n.color);
    var sel=B.isSel(n.id);
    if(sel) c.classList.add('is-sel');
    if(B.o.kind!=='pane'){
      var tk=jnEl('button','jn-tick');tk.type='button';
      tk.innerHTML=bic('tick');
      tk.title=sel?'Unselect this note':'Select this note';
      tk.setAttribute('aria-label',tk.title);
      tk.setAttribute('aria-pressed',String(sel));
      tk.addEventListener('click',function(e){
        e.stopPropagation();B.toggle(page,n.id,e.shiftKey);});
      c.appendChild(tk);
    }
    /* a pinned note says so with a mark; Pin is in its right-click menu,
       at the foot of the note open and in the bar over selected notes, so
       there is no button on every card */
    if(n.pin&&!n.bin){
      var pin=jnEl('span','jn-pinned');pin.innerHTML=bic('pin');
      pin.title='Pinned to the top';
      pin.setAttribute('aria-hidden','true');   /* (the card's name says so) */
      c.appendChild(pin);
    }
    var inn=jnEl('div','jn-card-in');
    c.appendChild(inn);
    /* its corner, dragged, makes it wider (by whole columns) or taller */
    if(B.o.kind==='page'&&!n.bin&&B.sizeArm){
      var gr=jnEl('span','jn-grip');
      gr.title='Drag to make this note bigger or smaller';
      gr.addEventListener('pointerdown',function(e){
        if(e.button!==0) return;
        e.preventDefault();e.stopPropagation();
        B.sizeArm(c,page,n,e);
      });
      gr.addEventListener('click',function(e){e.stopPropagation();});
      c.appendChild(gr);
    }
    /* a note collapsed to its heading: Collapse on Home, in its
       right-click menu or at the foot of the note open */
    var fold=!!n.fold;
    if(fold){
      c.classList.add('is-fold');
    }
    if(n.pics&&n.pics.length&&!fold){
      var ps=jnEl('div','jn-pics n'+Math.min(3,n.pics.length));
      n.pics.slice(0,6).forEach(function(p){
        var im=jnEl('img');im.alt=p.alt||'';im.loading='lazy';im.draggable=false;
        if(p.w&&p.h){
          im.style.aspectRatio=p.w+'/'+p.h;
          if(n.pics.length>1) im.style.flexGrow=String(Math.max(.4,p.w/p.h));
        }
        im.addEventListener('load',function(){B.laySoon();},{once:true});
        im.src=p.src;
        ps.appendChild(im);
      });
      inn.appendChild(ps);
    }
    var words=jnEl('div','jn-words');
    inn.appendChild(words);
    var t=String(n.title||'').trim();
    /* the title with its look, when it has one (through sanitizeRich) */
    function titleEl(){
      var h=jnEl('h3','jn-title');
      if(n.th) h.innerHTML=jnTitleHtml(n); else h.textContent=t;
      return h;
    }
    if(fold) words.appendChild(t&&n.th?titleEl():jnEl('h3','jn-title',jnName(n)));
    else if(t) words.appendChild(titleEl());
    /* (design pass 34: an untitled daily note is headed by its day, as a
       page of a journal is -- the day was a chip at the foot) */
    else if(n.day&&typeof jnDayTitle==='function')
      words.appendChild(jnEl('h3','jn-title jn-title-day',jnDayTitle(n.day)));
    if(fold){}
    else if(n.items){
      var open=n.items.filter(function(i){return !i.c;}),
        tick=n.items.filter(function(i){return i.c;});
      var ul=jnEl('ul','jn-cl');
      open.concat(tick).slice(0,JN_CARD_ITEMS).forEach(function(i){
        var li=jnEl('li','jn-ci'+(i.l?' sub':'')+(i.c?' on':''));
        var ck=jnEl('button','jn-ck'+(i.c?' on':''));ck.type='button';
        ck.setAttribute('role','checkbox');
        ck.setAttribute('aria-checked',String(!!i.c));
        ck.setAttribute('aria-label',i.t||'List item');
        ck.innerHTML=bic('tick');
        ck.disabled=!!n.bin;
        ck.addEventListener('click',function(e){
          e.stopPropagation();jnTickItem(page,n.id,i.id,!i.c);});
        li.appendChild(ck);
        var sp=jnEl('span','jn-ci-t');
        /* an item's links, said and followed as a note's text's */
        if(i.h){sp.innerHTML=jnItemMarkup(i);jnNlDress(sp,false,{page:page,id:n.id});}
        else sp.textContent=i.t;
        li.appendChild(sp);ul.appendChild(li);
      });
      words.appendChild(ul);
      if(n.items.length>JN_CARD_ITEMS)
        words.appendChild(jnEl('div','jn-more','+ '+(n.items.length-JN_CARD_ITEMS)
          +' more item'+(n.items.length-JN_CARD_ITEMS===1?'':'s')));
      jnLinkify(ul);
    } else if(String(n.text||'').trim()){
      var b=jnEl('div','jn-body');
      b.innerHTML=jnParasMarkup(jnBodyParas(n));
      if(typeof jnCodeFace==='function') jnCodeFace(b);
      jnLinkify(b);
      words.appendChild(b);
      if(/\$|\\\(|\\\[/.test(n.text)&&typeof typeset==='function'){
        try{typeset(b);}catch(e){}
        setTimeout(function(){B.laySoon();},400);
      }
    } else if(!t&&!(n.pics||[]).length&&!n.type&&!(n.fields||[]).length)
      words.appendChild(jnEl('div','jn-body jn-blank','Empty note'));
    if(!fold){
      jnCardProps(words,page,n);     /* its type and properties */
      jnTplCardLine(words,n);        /* a template says so */
    }
    if(!words.firstChild) words.hidden=true;
    var chips=jnEl('div','jn-chips');
    /* (design pass 17: a daily note's day, unless its title says it -- an
       untitled one in Daily notes said nothing of its day) */
    if(n.day&&typeof jnDayTitle==='function'&&t&&t!==jnDayTitle(n.day)){
      var dd=jnEl('span','jn-chip jn-chip-day');
      dd.innerHTML=bic('calendar');dd.appendChild(jnEl('span','',jnDayTitle(n.day)));
      dd.title='The daily note of '+jnDayTitle(n.day);
      chips.appendChild(dd);
    }
    if(n.due){
      var d=jnEl('span','jn-chip jn-chip-due'+(jnDueGone(n.due)?' gone':''));
      d.innerHTML=bic('clock');d.appendChild(jnEl('span','',jnDueSay(n.due)));
      chips.appendChild(d);
    }
    (n.labels||[]).forEach(function(l){
      var x=jnEl('button','jn-chip');x.type='button';x.innerHTML=bic('tag');
      x.appendChild(jnEl('span','',l));
      x.title='Show the notes labelled “'+l+'”';
      x.addEventListener('click',function(e){e.stopPropagation();B.showLabel(l);});
      chips.appendChild(x);
    });
    if(n.arch&&B.st.view!=='arch'){
      var ac=jnEl('span','jn-chip');ac.innerHTML=bic('archive');
      ac.appendChild(jnEl('span','','Archived'));chips.appendChild(ac);
    }
    jnCardKey(chips,page,n);         /* its key and progress */
    if(chips.firstChild&&!fold) inn.appendChild(chips);
    /* (design pass 38: a note in the bin says when it goes -- the bin said
       30 days, of a note with three of them left) */
    if(n.bin&&!fold) inn.appendChild(jnEl('div','jn-binwhen',jnBinWhen(n.bin)));
    if(B.o.foot) B.o.foot(c,page,n);
    else {
      var acts=jnEl('div','jn-acts');
      if(n.bin){
        acts.appendChild(jnBtn(bic('undo'),'Restore','',
          function(){jnSet([{page:page,id:n.id}],{bin:null});}));
        acts.appendChild(jnBtn(bic('trash'),'Delete for good',
          'This cannot be undone',function(){
            jnDo(page,[{k:'del',ids:[n.id]}]);}));
      }
      /* a note's Colour, Archive and More come up on a right-click, as a
         file's do in File control, so there is no row of buttons under
         every card */
      if(acts.firstChild) c.appendChild(acts);
    }
    c.addEventListener('click',function(e){
      if(e.target.closest('a,button')) return;
      if(B.dragged){B.dragged=false;return;}
      if(getSelection&&String(getSelection())&&c.contains(getSelection().anchorNode)
         &&B.o.kind==='pane') return;
      /* (Select notes on: a press selects, as the ticks say) */
      if(B.sel.length||e.ctrlKey||e.metaKey||B.host.classList.contains('jn-ticks')){
        B.toggle(page,n.id,e.shiftKey);return;}
      /* a long note opens as a page (59f2) */
      if(typeof jnOpenBest==='function') jnOpenBest(page,n.id); else jnOpen(page,n.id);
    });
    c.addEventListener('contextmenu',function(e){
      e.preventDefault();e.stopPropagation();
      jnNoteMenu(c,page,n.id,{many:B.isSel(n.id)?B.sel.slice():null,
        unsel:B.unsel},e);});
    c.addEventListener('keydown',function(e){
      if(e.target!==c||e.ctrlKey||e.metaKey||e.altKey) return;
      var one=[{page:page,id:n.id}],k=e.key,got=true;
      if(k==='Enter'){
        if(typeof jnOpenBest==='function') jnOpenBest(page,n.id); else jnOpen(page,n.id);}
      else if(k===' '||k==='x') B.toggle(page,n.id,e.shiftKey);
      else if(k==='f'&&!n.bin) jnSet(one,n.pin?{pin:null}:{pin:1,arch:null});
      else if(k==='e'&&!n.bin) jnArch(one,!n.arch);
      else if(k==='Delete'||k==='#'){
        if(n.bin) jnDo(page,[{k:'del',ids:[n.id]}]); else jnBin(one);}
      else if(k==='ArrowRight'||k==='ArrowLeft'||k==='ArrowUp'||k==='ArrowDown')
        B.step(c,k);
      else got=false;
      if(got){e.preventDefault();e.stopPropagation();}
    });
    B.dragArm(c,page,n);
    return c;
  }
  /* item i of a checklist's items ticked or not: the ones under it with it,
     and one not ticked is not under a ticked one. Pure but for `l`. */
  function jnTickAt(l,i,on){
    function set(x){if(on) x.c=1; else delete x.c;}
    var k=i;
    set(l[i]);
    if(!l[i].l) while(++k<l.length&&l[k].l) set(l[k]);
    else if(!on){
      while(k>0&&l[k].l) k--;
      if(!l[k].l) set(l[k]);
    }
  }
  function jnTickItem(page,id,item,on){
    var g=jnFind(id,page);if(!g) return;
    var c=deep(g.note),i=(c.items||[]).map(function(x){return x.id;}).indexOf(item);
    if(i<0) return;
    jnTickAt(c.items,i,on);
    c.at=Date.now();
    jnPut(g.page,c);
  }

  /* ---- The board ----------------------------------------------------------
     o.kind   'page' (the notes page) or 'pane' (beside a slide or a
              logbook)
     o.pages  fn: the notes pages shown
     o.drawn  fn: called as the cards have been drawn
     o.foot   fn(card, page, note): the pane's Paste in and Link in */
  var jnBoards=[];
  /* the orders of the notes, jnPref('sort'): Sort ▾ on the ribbon's Home
     (59c jnSortMenu) */
  var JN_SORTS=[['mine','Custom order'],['edited','Last edited'],
    ['made','Newest first'],['title','Title, A to Z'],
    ['due','Reminder, soonest first']];
  function jnSortWords(v){
    return (JN_SORTS.filter(function(s){return s[0]===v;})[0]||JN_SORTS[0])[1];
  }
  function jnBoardsDraw(){
    jnBoards=jnBoards.filter(function(b){return b.host.isConnected;});
    jnBoards.forEach(function(b){b.drawSoon();});
    if($('#deck-folder')) fdpNotesSoon();
  }
  /* A note longer than its card shows says so under its text, so the faded
     foot does not hide that there is more or that a press opens the note.
     All the cards at once, in three steps (what was said last time comes
     off, every card is measured, each says what it found), so the browser
     lays the board out once and not once for every card. */
  function jnCutSay(cards){
    var all=cards.map(function(c){
      return {c:c,b:c.querySelector('.jn-body'),w:c.querySelector('.jn-words'),
        s:c.querySelector('.jn-cut'),ht:c.classList.contains('has-ht')};
    }).filter(function(x){return x.b&&!x.b.classList.contains('jn-blank');});
    function mark(el,on){
      if(el&&el.classList.contains('is-cut')!==on)
        el.classList.toggle('is-cut',on);
    }
    all.forEach(function(x){
      if(!x.ht){mark(x.w,false);return;}
      mark(x.b,false);
      if(x.s) x.s.remove();
    });
    all.forEach(function(x){
      /* of a height set, the fade at its foot only when it hides words */
      var el=x.ht?x.w:x.b;
      x.cut=!!el&&el.scrollHeight>el.clientHeight+2;});
    all.forEach(function(x){
      if(x.ht){mark(x.w,x.cut);return;}
      mark(x.b,x.cut);
      if(x.cut&&!x.s) x.b.parentNode.insertBefore(
        jnEl('span','jn-cut','Open the note to read the rest'),x.b.nextSibling);
      else if(!x.cut&&x.s) x.s.remove();
    });
  }
  /* Take a note's words: on a board of a type's field, the column a note
     taken goes into (59k jnKanban) */
  function jnTakeWords(B){
    if(B&&B.st.view==='tpl') return 'New template';
    return B&&B.kbTake&&B.host&&B.host.classList.contains('is-board')
      ?'Take a note in \u201c'+B.kbTake.words+'\u201d':'Take a note';
  }
  function jnBoard(host,o){
    /* `like`: the board this page had before, its place and filters kept */
    var was0=o.like||{};
    var B={host:host,o:o,sel:[],dragged:false,take:null,tbl:was0.tbl||{},
      ttype:was0.ttype||'',over:was0.over||null,
      st:was0.st||{view:'notes',label:'',q:'',type:'',color:'',tag:'',page:'',
        ntype:''}};
    /* A board drawn in a host retires the one drawn there before (a notes
       page's, as another page opens): that one draws nothing more, and
       never into the ribbon's controls the two share. */
    jnBoards.forEach(function(b){if(b.host===host) b.gone=true;});
    jnBoards=jnBoards.filter(function(b){return !b.gone;});
    host.innerHTML='';
    host.classList.add('jn','jn-k-'+o.kind);
    var onPage=o.kind==='page';
    var main=jnEl('div','jn-main');
    host.appendChild(main);
    B.main=main;
    B.cal=jnCalMount(B);             /* the calendar, on a page's right */
    /* The bar over the notes in the pane. A notes
       page has none, and nothing down its side: its places, filters,
       order, views and search are its ribbon's Home (deck.html
       .rbn-jnplace, .rbn-jnfilt, .rbn-jnorder, .rbn-jnview,
       .rbn-jnsearch), bound once and handed to the board on screen (59c
       jnHomeBoot), and Take a note is at the top of the page. */
    var bar=jnEl('div','jn-bar');
    if(!onPage) main.appendChild(bar);
    var qw=null,q=onPage?document.getElementById('jn-q'):null;
    if(q) q.value=B.st.q;
    else {
      qw=jnEl('label','jn-q');
      qw.innerHTML=bic('find');
      q=jnEl('input');q.type='search';q.placeholder='Search notes';
      q.spellcheck=false;q.autocomplete='off';
      q.setAttribute('aria-label','Search notes');
      qw.appendChild(q);bar.appendChild(qw);
    }
    B.qInput=function(){B.st.q=q.value;draw();};
    B.qKey=function(e){
      if(e.key==='Escape'){
        e.preventDefault();e.stopPropagation();
        if(q.value||B.st.type||B.st.color||B.st.tag||B.st.ntype){
          q.value='';B.st.q='';B.st.type='';B.st.color='';B.st.tag='';
          B.st.ntype='';
          draw();}
        else {
          q.blur();
          /* (design pass 7: the board keeps the keys -- C, J, / -- not the
             page under it) */
          try{host.focus({preventScroll:true});}catch(x){}
        }
      } else if(e.key!=='Tab') keysHeld(e);
    };
    if(qw){
      q.addEventListener('input',B.qInput);
      q.addEventListener('keydown',B.qKey);
    }
    /* a panel's doors stand along its foot */
    var doors=o.doors||bar;
    if(o.doors) o.doors.innerHTML='';
    /* a notes page's views are Home's View (their clicks 59c's) */
    var seg=onPage?document.getElementById('jn-views'):null;
    /* Graph beside Grid and List (59f) */
    if(typeof jnGraphSeg==='function') jnGraphSeg(B,seg,doors);
    /* In the Notes pane the calendar comes from a button (59g jnCalPop; a
       page has it as a column, and the button is Calendar ▾ in Home's
       View), and a type's notes can be a table, which scrolls sideways in
       its own box. */
    var calB=onPage?document.getElementById('jn-calpop'):null,tblB=null;
    if(!calB){
      calB=jnBtn(bic('calendar'),'Calendar ▾','See this month and what is due',function(b){jnCalPop(B,b);},'jn-calb');
      calB.setAttribute('aria-haspopup','true');
      calB.setAttribute('aria-expanded','false');
      doors.appendChild(calB);
    }
    B.calB=calB;
    /* On a notes page, shown only while the calendar steps aside (59g
       jnCalFits): asked for, with no room for its column beside the
       notes. */
    calB.hidden=o.kind==='page';
    B.calAside=function(on){
      if(B.gone||calB.hidden===!on) return;
      calB.hidden=!on;
      if(!on&&B.calPop&&B.calPop.el.isConnected) overlayHide(B.calPop.menu);
      if(onPage) scheduleRibbonFit();
    };
    if(o.kind==='pane'){
      tblB=jnBtn(bic('table'),'Table','Show these notes as a table',function(){
          jnPrefSet('pane-view',jnPref('pane-view','')==='table'?'':'table');
          jnBoardsDraw();},'jn-tblb');
      tblB.hidden=true;doors.appendChild(tblB);
    }
    var selbar=jnEl('div','jn-selbar');selbar.hidden=true;main.appendChild(selbar);
    var filt=jnEl('div','jn-filt');main.appendChild(filt);
    var takeH=jnEl('div','jn-take');
    /* the Quick note panel: the notes of a notes page, and under them
       (o.add, the panel's foot) Add note beside the list that chooses the
       notes page. The note is written where Add note is. */
    var addH=o.kind==='pane'?o.add:null;
    if(addH){
      addH.innerHTML='';addH.classList.add('jn','jn-k-pane');
      var whereH=jnEl('div','jn-where');
      addH.appendChild(takeH);addH.appendChild(whereH);
      B.where=jnQuickWhere(whereH,{page:function(p){
        if(B.take) B.take.setPage(p);
        draw();
      }});
    } else main.appendChild(takeH);
    function takeOn(){
      takeH.classList.toggle('is-on',!!B.take);
      if(addH) addH.classList.toggle('is-on',!!B.take);
    }
    var list=jnEl('div','jn-list');main.appendChild(list);
    /* ---- what is on it ---- */
    function pages(){return (o.pages()||[]).filter(function(p){
      return (presFacts(p)||{}).kind==='notes';});}
    function shownPages(){
      var p=pages();
      if(o.kind!=='pane') return p;
      /* a panel shows the page its note goes to, or every page while that
         one is yet to be made, and finds in them all */
      B.st.page=jnQuickPage();
      if(!B.st.q&&p.indexOf(B.st.page)>=0) return [B.st.page];
      return p.sort(function(a,b){return (b===B.st.page)-(a===B.st.page);});
    }
    function notesIn(p){
      var by=o.kind==='pane'?'mine':jnPref('sort','mine');
      if(B.st.view==='due') by='due';
      if(B.st.view==='days') by='day';
      /* (the note being written above is not a card as well: it is kept
         as you pause) */
      var l=jnPick(jnNotesOf(p),B.st).filter(function(n){
        return !B.take||n.id!==B.take.id;});
      /* the bin with no order chosen: the last thrown away first */
      if(B.st.view==='bin'&&by==='mine')
        return l.sort(function(a,b){return b.bin-a.bin;});
      return jnSorted(l,by);
    }
    function labelsAll(){
      var out=[];
      pages().forEach(function(p){jnLabelsOf(p).forEach(function(l){
        if(out.indexOf(l)<0) out.push(l);});});
      return out;
    }
    /* ---- the pieces, drawn ---- */
    function drawFilt(){
      filt.innerHTML='';
      if(onPage){drawFilters();return;}
      var any=B.st.q||B.st.type||B.st.color||B.st.tag||B.st.ntype;
      /* what there is to filter by, and only that */
      var all=[];
      shownPages().forEach(function(p){all=all.concat(jnNotesOf(p).filter(function(n){
        return !n.bin;}));});
      var want=document.activeElement===q||any;
      if(!want||B.st.view==='bin'||!all.length){filt.hidden=true;return;}
      function chip(ic,lab,on,fn,title){
        var b=jnEl('button','jn-fchip'+(on?' on':''));b.type='button';
        b.innerHTML=ic;b.appendChild(jnEl('span','',lab));
        b.setAttribute('aria-pressed',String(!!on));
        if(title) b.title=title;
        /* the field keeps the caret: the chips go when it is left */
        b.addEventListener('mousedown',function(e){e.preventDefault();});
        b.addEventListener('click',fn);
        filt.appendChild(b);
      }
      function has(f){return all.some(f);}
      /* With a search typed, the notes found come first: chips would take
         two and a half rows above them. The chips are for a search not yet
         typed, or a chip chosen; with a search typed, the row says how many
         notes were found, and the field's x clears it. */
      if(B.st.q&&!B.st.type&&!B.st.color&&!B.st.tag&&!B.st.ntype){
        var hits=0;
        shownPages().forEach(function(p){hits+=jnPick(jnNotesOf(p),B.st).length;});
        filt.appendChild(jnEl('span','jn-fsay',(hits===1?'1 note':hits+' notes')
          +' with “'+String(B.st.q).trim()+'”'));
        filt.hidden=false;
        return;
      }
      [['list',bic('checklist'),'Checklists',function(n){return n.items;}],
       ['pic',bic('image'),'Pictures',function(n){return (n.pics||[]).length;}],
       ['link',bic('link'),'Web links',jnHasLink],
       ['due',bic('clock'),'Reminders',function(n){return n.due;}],
       ['day',bic('calendar'),'Daily notes',function(n){return n.day;}]].forEach(function(t){
        if(!has(t[3])&&B.st.type!==t[0]) return;
        chip(t[1],t[2],B.st.type===t[0],function(){
          B.st.type=B.st.type===t[0]?'':t[0];draw();});
      });
      labelsAll().forEach(function(l){
        if(!has(function(n){return (n.labels||[]).indexOf(l)>=0;})) return;
        chip(bic('tag'),l,B.st.tag===l,function(){
          B.st.tag=B.st.tag===l?'':l;draw();},'Show only notes labelled “'+l+'”');
      });
      jnTypeChips(chip,has,B,draw,shownPages()[0]);
      var cols=jnColors().filter(function(c){
        return c[0]&&has(function(n){return n.color===c[0];});});
      if(cols.length){
        var g=jnEl('span','jn-sws jn-fcols');
        cols.forEach(function(c){
          var b=jnEl('button','jn-sw'+(B.st.color===c[0]?' on':''));b.type='button';
          b.style.setProperty('--jn',c[2]);
          b.title='Only the '+c[1].toLowerCase()+' notes';
          b.setAttribute('aria-label',b.title);
          b.setAttribute('aria-pressed',String(B.st.color===c[0]));
          b.addEventListener('mousedown',function(e){e.preventDefault();});
          b.addEventListener('click',function(){
            B.st.color=B.st.color===c[0]?'':c[0];draw();});
          g.appendChild(b);
        });
        filt.appendChild(g);
      }
      if(any) chip(bic('exit'),'Clear',false,function(){
        q.value='';B.st.q='';B.st.type='';B.st.color='';B.st.tag='';
        B.st.ntype='';
        draw();});
      filt.hidden=!filt.firstChild;
    }
    /* A notes page chooses its filters on the ribbon. While one is on, this
       row over the notes says which, in every layout: each comes off with a
       press, then how many notes are left, and Clear for them all. */
    function drawFilters(){
      var st=B.st,p=shownPages()[0],n=0;
      filt.hidden=true;
      if(!p||!(st.q||st.type||st.color||st.tag||st.ntype)) return;
      function on(k,ic,words,color){
        var b=jnEl('button','jn-fchip on');b.type='button';
        b.innerHTML=ic;
        b.appendChild(jnEl('span','',words+' \u00d7'));
        b.title='Take this filter off';
        if(color) jnPaint(b.firstChild,color);
        b.addEventListener('click',function(){B.filt(k,'');});
        filt.appendChild(b);
      }
      var t=st.ntype&&st.ntype!=='note'?jnTypeOf(p,st.ntype):null;
      if(st.ntype) on('ntype',bic(t?t.ic||'notes':'notes'),t?t.name:'No type',
        t&&t.color);
      if(st.tag) on('tag',bic('tag'),st.tag);
      if(st.type){
        var h=jnHasKinds().filter(function(k){return k[0]===st.type;})[0];
        on('type',bic(h?h[1]:'notes'),h?h[2]:st.type);
      }
      if(st.color) on('color',bic('palette'),st.color==='none'?'No colour'
        :jnColor(st.color)[1],st.color==='none'?'':st.color);
      if(st.q) on('q',bic('find'),'\u201c'+String(st.q).trim()+'\u201d');
      /* (a table, a board and Dates say themselves how many they show) */
      n=/is-(table|board|dates)|jn-graphing/.test(host.className)?0
        :jnPick(jnNotesOf(p),st).length;
      if(n) filt.appendChild(jnEl('span','jn-fsay',n===1?'1 note':n+' notes'));
      filt.appendChild(jnEl('span','jn-spring'));
      /* one type's notes: its New is here, as over its table */
      if(t&&!host.classList.contains('is-table')&&!jnRo(p))
        filt.appendChild(jnBtn(bic('plus'),'New '+t.name.toLowerCase(),
          '',function(){jnTypeNew(p,t.id);},
          'jn-tbl-new'));
      var clr=jnBtn(bic('exit'),'Clear','Show every note again',
        function(){B.filt('clear');});
      clr.id='jn-f-clear';
      filt.appendChild(clr);
      filt.hidden=false;
    }
    B.qFocus=function(){drawFilt();};
    B.qBlur=function(){setTimeout(drawFilt,0);};
    if(qw){
      q.addEventListener('focus',B.qFocus);
      q.addEventListener('blur',B.qBlur);
    }
    /* The selected notes' actions: on the notes page on screen, the
       ribbon's Selected group (Home); in the pane, which has no notes
       ribbon, the bar over the notes (and a tab's look, a picture of a
       page, draws into no ribbon). */
    function selHost(){
      var r=o.ribbon?document.getElementById('jn-sel-row'):null;
      return r||selbar;
    }
    function drawSel(){
      /* only notes still here are selected */
      B.sel=B.sel.filter(function(x){return jnNotesOf(x.page).some(function(n){
        return n.id===x.id;});});
      var host=selHost(),onRbn=host!==selbar;
      selbar.hidden=onRbn||!B.sel.length;
      /* the pane's search gives way to the selection's bar; search and
         Graph are there while there are notes to find or draw */
      var bare=!onPage&&!B.st.q&&shownPages().every(jnNoNotes);
      bar.hidden=!onRbn&&(!!B.sel.length||bare);
      if(!onPage&&B.graphB) B.graphB.hidden=bare&&!jnGraphOnFor(B);
      host.innerHTML='';selFolds=[];
      if(onRbn){
        var lab=document.getElementById('jn-sel-lab');
        if(lab) lab.textContent=B.sel.length?B.sel.length+' selected':'Selected';
        /* the buttons are new ones, of the same names: the fit sizes them
           again rather than finding nothing changed */
        var sg=host.closest('.rbn-grp'),eb=$('#edit-tools');
        if(B.sel.length&&sg){sg._rbnSized=null;if(eb) eb._fitKey=null;}
        if(typeof scheduleRibbonFit==='function') scheduleRibbonFit();
      }
      if(!B.sel.length) return;
      var n=B.sel.length,ns=B.sel.map(function(x){
        return (jnFind(x.id,x.page)||{}).note;}).filter(Boolean);
      var seln=jnBtn(bic('exit'),onRbn?'Unselect '+n:n+' selected',
        'Pick none (Esc)',function(){B.unsel();},'jn-seln');
      /* on the ribbon it closes the group, after Delete */
      if(!onRbn) host.appendChild(seln);
      var ps=[];
      B.sel.forEach(function(x){if(ps.indexOf(x.page)<0) ps.push(x.page);});
      function keep(){return B.sel.slice();}
      if(B.st.view==='bin'){
        host.appendChild(jnBtn(bic('undo'),'Restore','',function(){
          jnSet(keep(),{bin:null});B.unsel();}));
        host.appendChild(jnBtn(bic('trash'),'Delete for good',
          'This cannot be undone',function(){
            var l=keep();B.unsel();
            ps.forEach(function(p){jnDo(p,[{k:'del',ids:l.filter(function(x){
              return x.page===p;}).map(function(x){return x.id;})}]);});
          }));
        if(onRbn) host.appendChild(seln);
        return;
      }
      /* the selection's bar is on one row too: what does not fit (Copy
         first, then Archive, Type, Labels, Colour and Pin) moves to the top
         of More */
      function act(ic,lab,title,fn){
        var b=jnBtn(ic,lab,title,fn);host.appendChild(b);
        if(!onRbn) selFolds.unshift({b:b,ic:ic,lab:lab.replace(' ▾',''),
          title:title,fn:fn});
      }
      var pinned=ns.every(function(x){return x.pin;});
      act(bic('pin'),pinned?'Unpin':'Pin',
        pinned?'':'Keep the notes at the top',function(){
          jnSet(keep(),pinned?{pin:null}:{pin:1,arch:null});});
      /* (design pass 58: a ▾ on Colour and Labels, which open lists, as
         Date's and Type's have) */
      act(bic('palette'),'Colour ▾','Colour the selected notes',
        function(b){jnColorMenu(b,ns.length===1?ns[0].color:null,function(c){
          jnSet(keep(),{color:c||null});});});
      act(bic('tag'),'Labels ▾','Label the selected notes',function(b){
        var l=keep(),have=labelsAll().filter(function(x){
          return ns.every(function(y){return (y.labels||[]).indexOf(x)>=0;});});
        jnLabelMenu(b,ps,have,function(x,on){jnLabelOn(l,x,on);});});
      act(bic('clock'),'Reminder ▾','Set a date for the selected notes',function(b){
          var l=keep();
          jnDueMenu(b,ns.length===1?ns[0].due:null,function(v){
            jnSet(l,{due:v||null,told:null});});});
      act(bic('types'),'Type ▾','Make the notes a person, meeting, book or other type',
        function(b){
          var l=keep(),one=ns.length===1?ns[0].type||'':'-';
          jnTypeMenu(b,ps[0],one,function(id){jnSet(l,{type:id||null});});});
      act(bic('width'),'Size ▾','Set how wide and tall the notes are',
        function(b){var l=keep();jnSizeMenu(b,function(f){jnSet(l,f);});});
      var arch=ns.every(function(x){return x.arch;});
      act(bic('archive'),arch?'Unarchive':'Archive',
        arch?'Put the notes back among your other notes'
        :'Put the notes away without deleting them',
        function(){var l=keep();B.unsel();jnArch(l,!arch);});
      act(bic('copy'),'Copy','',function(){
        jnCopyMany(keep());B.unsel();});
      host.appendChild(jnBtn(bic('menu'),'More ▾','Move the notes, copy the '
        +'words or use them in a file',
        function(b){
          var l=keep(),m=jnMenu(),fold=selFolds.filter(function(f){
            return f.b.hidden;}).reverse();
          fold.forEach(function(f){
            pjtMenuRow(m,f.ic,f.lab,function(){f.fn(b);},f.title);});
          if(fold.length) menuLine(m);
          pjtMenuRow(m,bic('paste'),'Copy the words',function(){jnCopyWords(l);});
          var others=jnPages().filter(function(p){
            return (ps.indexOf(p)<0||ps.length>1)&&!jnRo(p);});
          if(others.length) pjtMenuRow(m,bic('export'),'Move to another notes page',
            function(){jnPageMenu(b,others,'Move to',function(to){
              B.unsel();
              ps.forEach(function(p){if(p!==to) jnMoveTo(p,l.filter(function(x){
                return x.page===p;}).map(function(x){return x.id;}),to);});
            });});
          if(typeof jnUseRows==='function') jnUseRows(m,l,{});
          jnMenuAt(b,m);
        }));
      host.appendChild(jnBtn(bic('trash'),'Delete','Move the notes to the bin',
        function(){var l=keep();B.unsel();jnBin(l);}));
      if(onRbn){host.appendChild(seln);return;}
      selFit(true);
    }
    var selFolds=[],selW=0;
    function selFit(force){
      var W=selbar.clientWidth;
      if(selbar.hidden||!selbar.isConnected||W<60||(!force&&Math.abs(W-selW)<1)) return;
      selW=W;
      selFolds.forEach(function(f){f.b.hidden=false;});
      for(var i=0;i<selFolds.length&&jnRowOver(selbar);i++)
        selFolds[i].b.hidden=true;
    }
    /* ---- take a note ---- */
    function drawTake(){
      if(B.take) return;             /* being written in: left as it is */
      takeH.innerHTML='';takeFolds=[];takeMore=null;
      var ps=shownPages();
      takeH.hidden=o.kind!=='pane'&&(B.st.view==='bin'||B.st.view==='arch'
        ||ps.every(jnRo));
      if(takeH.hidden) return;
      if(o.kind==='pane'){
        takeH.appendChild(jnBtn(bic('plus'),'Add note',
          'A new note (Alt+Shift+N)',function(){B.takeOpen('text');},
          'jn-add-note'));
        return;
      }
      var b=jnEl('button','jn-take-in',jnTakeWords(B));b.type='button';
      if(o.kind==='page') b.title='A new note (C)';
      b.addEventListener('click',function(){B.takeOpen('text');});
      takeH.appendChild(b);
      [['list',bic('checklist'),'Checklist','A new checklist'+(o.kind==='page'?' (L)':'')],
       ['pic',bic('image'),'Picture','A new note with a picture'],
       ['draw',bic('pen'),'Drawing','A new note with a drawing'],
       ['day',bic('today'),'Today','The note for today'+(o.kind==='page'?' (T)':'')]
      ].forEach(function(k){
        /* on a notes page these are the ribbon's (New, and Organise's
           Today) and the row is its text */
        if(o.kind==='page') return;
        var x=jnBtn(k[1],k[2],k[3],function(){B.takeOpen(k[0]);});
        takeH.appendChild(x);takeFolds.push({b:x,ic:k[1],lab:k[2],title:k[3]});
      });
      takeMore=jnBtn(bic('menu'),'More ▾','',function(m0){
        var m=jnMenu();
        takeFolds.forEach(function(f){
          if(f.b.hidden) pjtMenuRow(m,f.ic,f.lab,function(){f.b.click();},f.title);});
        jnMenuAt(m0,m);
      },'jn-take-more');
      takeMore.hidden=true;takeH.appendChild(takeMore);
      takeFit(true);
    }
    /* the row stays on one line too, its text at least 110 px wide: from
       Today back to Checklist, what does not fit goes under More at its
       end */
    var takeFolds=[],takeMore=null,takeW=0;
    function takeFit(force){
      var W=takeH.clientWidth;
      if(B.take||takeH.hidden||!takeMore||!takeMore.isConnected||W<60
         ||(!force&&Math.abs(W-takeW)<1)) return;
      takeW=W;
      var tin=takeH.querySelector('.jn-take-in');
      function fits(){
        return !jnRowOver(takeH)&&(!tin||tin.getBoundingClientRect().width>=110);
      }
      takeFolds.forEach(function(f){f.b.hidden=false;});
      takeMore.hidden=true;
      for(var i=takeFolds.length-1;i>=0&&!fits();i--){
        takeFolds[i].b.hidden=true;takeMore.hidden=false;}
      takeMore.title='More kinds of note';
    }
    /* before a new note: a place or a filter it would not be in gives way
       (a new note has no reminder, no link and none of the words searched
       for), so that it stays in sight once it is written */
    B.showNew=function(kind){
      if(/^(bin|arch|due|days)$/.test(B.st.view)) B.go('notes');
      var has={list:'list',pic:'pic',draw:'pic'}[kind];
      if(B.st.q||(B.st.type&&B.st.type!==has)){
        q.value=B.st.q='';B.st.type='';draw();}
    };
    /* a note, opened in the box: jnEditor's own options */
    function takeIn(eo){
      takeH.innerHTML='';takeH.hidden=false;
      var hit=null;
      eo.onDone=function(kept){
        B.take=null;
        document.removeEventListener('mousedown',pressed,true);
        document.removeEventListener('click',outside,true);
        /* after what was pressed has heard of it; a panel's list then
           shows the note just written */
        setTimeout(function(){
          draw();
          var c=kept&&addH&&jnIdOk(kept.id)
            ?list.querySelector('.jn-card[data-id="'+kept.id+'"]'):null;
          if(c) c.scrollIntoView({block:'nearest'});
        },0);
        if(o.taken) o.taken(kept,hit);
      };
      B.take=jnEditor(eo);
      B.take.el.classList.add('jn-ed-take');
      takeH.appendChild(B.take.el);
      takeOn();
      B.take.focus();
      document.addEventListener('mousedown',pressed,true);
      document.addEventListener('click',outside,true);
      host.classList.add('jn-taking');
      /* A press that starts and ends off the note closes it, and also counts
         as a press on whatever it was on; one that only closed the note
         would have to be made twice. A drag across text that ends off the
         note is not one, nor is a press on an interactive guide's sign. */
      var out=false;
      function off(t){
        return !!t&&!!t.closest&&!takeH.contains(t)
          &&!t.closest('.sh-menu,.jn-modal,#ask-dlg,#deck-toast,.jn-keep,'
            +'.jn-where,#edit-tools,#rbn-tabs,.dc-menu,#color-pop,.mini-tb,'
            +'.mini-bubble,#dc-undo,#dc-redo,'
            +'#gd-layer');
      }
      function pressed(e){out=off(e.target);}
      function outside(e){
        if(B.take&&out&&off(e.target)){hit=e.target;B.take.close();}
      }
    }
    B.takeOpen=function(kind,seed){
      /* a panel's note: a new one, in the notes page chosen */
      if(o.kind==='pane'&&kind==='text'){
        if(B.take) B.take.close();
        var q=jnQuickNote();q.brief=true;
        takeIn(q);
        return;
      }
      var ps=shownPages().filter(function(x){return !jnRo(x);});
      if(!ps.length) return;
      if(kind==='day'){              /* today's note, over the board */
        jnDayOpen(shownPages(),(B.st.page&&ps.indexOf(B.st.page)>=0?B.st.page
          :ps[0])||'',jnDayToday(),{});
        return;
      }
      if(B.take) B.take.close();
      B.showNew(kind);
      var n={id:jnId(),title:'',text:'',made:Date.now(),at:Date.now()};
      if(kind==='list'){n.items=[{id:jnId(),t:''}];delete n.text;}
      if(B.st.tag||B.st.view==='label') n.labels=[B.st.tag||B.st.label];
      if(B.st.ntype&&B.st.ntype!=='note') n.type=B.st.ntype;
      if(B.st.color&&B.st.color!=='none') n.color=B.st.color;
      if(B.st.view==='tpl') n.tpl='New template';
      /* (design pass 60: on a board of a type's field, its first column's) */
      if(!seed&&B.kbTake&&host.classList.contains('is-board')) seed=B.kbTake.seed;
      Object.keys(seed||{}).forEach(function(k){n[k]=seed[k];});
      var page=(B.st.page&&ps.indexOf(B.st.page)>=0?B.st.page:ps[0])||'';
      /* New in a board's column: the note opens over the board, where the
         column is, not in the box at the top of the page. What the column
         or day gave it is no note while nothing is written (unsaid). */
      if(kind==='text'&&seed&&host.classList.contains('is-board')){
        jnOpen(page,n.id,{note:n,fresh:true,unsaid:true});
        return;
      }
      function start(){
        takeIn({page:page,note:n,fresh:true,unsaid:!!seed});}
      if(kind==='pic') jnAskPics(function(fs){
        Promise.all([].slice.call(fs||[]).filter(function(f){
          return /^image\//.test(f.type||'');}).map(jnPicFromFile))
          .then(function(l){
            l=l.filter(Boolean);
            if(!l.length) return;
            n.pics=l;start();B.take.commit(true);
          });
      });
      else if(kind==='draw') jnDraw(function(u){
        jnPicFromSrc(u).then(function(p){
          if(!p) return;
          n.pics=[p];start();B.take.commit(true);
        });
      });
      else start();
    };
    /* pictures or words dropped or pasted on the board: a note each */
    B.addFiles=function(files){
      var ps=shownPages();
      var l=[].filter.call(files||[],function(f){return /^image\//.test(f.type||'');});
      if(!l.length||(!ps.length&&o.kind!=='pane')) return 0;
      Promise.all(l.map(jnPicFromFile)).then(function(got){
        got=got.filter(Boolean);
        if(!got.length){toast('That picture could not be read');return;}
        var to=o.kind==='pane'?jnQuickPage()||jnQuickMake():ps[0];
        if(!to) return;
        jnDo(to,got.map(function(p){
          return {k:'put',note:{id:jnId(),title:'',text:'',pics:[p],
            made:Date.now(),at:Date.now()}};}));
        toast(got.length===1?'Added a note with the picture'
          :'Added '+got.length+' notes, a picture each');
      });
      return l.length;
    };
    B.addText=function(t){
      var ps=shownPages();
      if(!ps.length||!String(t||'').trim()) return;
      if(typeof clipNoWords==='function'&&clipNoWords(t)) return;
      /* pictures copied off a slide, with the words copied with them */
      var ours=typeof clipNote==='function'?clipNote(t):null;
      if(ours&&ours.pics.length){
        Promise.all(ours.pics.map(jnPicFromSrc)).then(function(got){
          B.showNew(ours.words?'text':'pic');
          jnPut(ps[0],{id:jnId(),title:'',text:ours.words,
            pics:got.filter(Boolean),made:Date.now(),at:Date.now()},false,0);
          toast('Pasted as a new note');
        });
        return;
      }
      B.showNew('text');
      jnPut(ps[0],{id:jnId(),title:'',text:String(t).replace(/\r/g,'').trim(),
        made:Date.now(),at:Date.now()},false,0);
      toast('Pasted as a new note');
    };
    /* ---- the cards ---- */
    function sect(head,page,notes,drag,extra){
      var s=jnEl('section','jn-sec');
      if(head||extra){
        var h=jnEl('div','jn-sec-h');
        if(head) h.appendChild(jnEl('h2','jn-sec-t',head));
        if(extra) extra(h);
        s.appendChild(h);
      }
      var g=jnEl('div','jn-grid');g.setAttribute('role','list');
      /* (design pass 46: the list named by its heading -- Pinned, Others) */
      var hh=s.querySelector('.jn-sec-t');
      if(hh){hh.id='jn-sec-'+(++jnSecN);g.setAttribute('aria-labelledby',hh.id);}
      g.dataset.page=page||'';
      if(drag) g.dataset.drag='1';
      g._in=document.createDocumentFragment();      /* gridsFill */
      notes.forEach(function(x){g._in.appendChild(jnCard(B,x.page,x.note));});
      s.appendChild(g);
      list.appendChild(s);
    }
    /* The grids are measured empty and then given their cards: a card's
       width is worked out from its grid's, so the browser is not asked to
       lay every card out at a width it will not have. */
    function gridsFill(){
      var gs=$$('.jn-grid',list).filter(function(g){return g._in;});
      gs.forEach(function(g){g._W=g.clientWidth;});
      gs.forEach(function(g){g.appendChild(g._in);g._in=null;});
    }
    function pair(p){return function(n){return {page:p,note:n};};}
    var drawnOnce=false,drawT=0;
    function draw(){
      if(!host.isConnected||B.gone) return;
      cancelAnimationFrame(drawT);drawT=0;
      /* the notes are taken out and put in again, and keep their height
         meanwhile: with none, the page would be back at its top */
      if(drawnOnce) list.style.minHeight=list.offsetHeight+'px';
      var was=drawnOnce?places():null,ae=document.activeElement,
        fid=ae&&ae.classList&&ae.classList.contains('jn-card')&&list.contains(ae)
          ?ae.dataset.id:'';
      var ps=shownPages(),tf=jnTableFocus(list),kk=fid||tf?null:jnKeysOn(list);
      host.classList.toggle('jn-taking',!!B.take);
      takeOn();
      /* the pane keeps its own: its cards, or a type's table */
      var v=o.kind==='pane'?(jnPref('pane-view','')==='table'?'table':'grid')
        :jnPref('view','grid');
      /* (design pass 34: Daily notes is a journal -- one day under another,
         newest first, unless Grid is chosen there; in Grid the days were out
         of their order across the columns) */
      if(o.kind==='page'&&B.st.view==='days'&&(v==='grid'||v==='list'))
        v=jnPref('days-view','list');
      /* a table while the board shows one type, cards otherwise */
      var tt=jnBoardType(B,ps[0]);
      if(v==='table'&&(!tt||/^(bin|tpl)$/.test(B.st.view))) v='grid';
      /* (a board is a notes page's, of the notes, not the bin's or the
         reminders') */
      if(v==='board'&&(o.kind!=='page'||/^(bin|due|tpl)$/.test(B.st.view))) v='grid';
      if(v==='dates'&&(o.kind!=='page'||/^(bin|tpl)$/.test(B.st.view))) v='grid';
      if(v==='gallery'&&o.kind!=='page') v='grid';
      /* a page with no notes is the plain page, whatever layout was used
         last: the ribbon has no layouts to leave it by (jn-nonotes) */
      if(o.kind==='page'&&jnNoNotes(ps[0])) v='grid';
      /* the layout drawn where the one chosen cannot be: Save view keeps it */
      B.vShown=(o.kind!=='page'||B.st.view==='days'||v===jnPref('view','grid'))?'':v;
      host.classList.toggle('is-gallery',v==='gallery');
      /* Gallery while a note shown has a picture */
      var galAny=o.kind==='page'&&(v==='gallery'||ps.some(function(p){
        return jnPick(jnNotesOf(p),B.st).some(function(n){
          return (n.pics||[]).length;});}));
      host.classList.toggle('is-board',v==='board');
      if(v!=='board'&&B.kbTake){
        B.kbTake=null;
        var tk=takeH.querySelector('.jn-take-in');
        if(tk) tk.textContent=jnTakeWords(B);
      }
      host.classList.toggle('is-dates',v==='dates');
      /* Dates while a note shown has a date to show */
      var dtAny=o.kind==='page'&&typeof jnDtAny==='function'&&(v==='dates'
        ||jnDtAny(ps[0],[].concat.apply([],ps.map(function(p){
          return jnPick(jnNotesOf(p),B.st).map(function(n){
            return {page:p,note:n};});}))));
      if(tblB){tblB.hidden=!tt;tblB.setAttribute('aria-pressed',String(v==='table'));}
      host.classList.toggle('is-list',v==='list'&&o.kind!=='pane');
      /* Daily notes, a journal of days, is as wide as the other views */
      host.classList.toggle('is-days',o.kind==='page'&&B.st.view==='days');
      host.classList.toggle('is-table',v==='table');
      /* a view shown or hidden, or another order, on a notes page's Home:
         the ribbon is fitted again */
      var moved=false;
      if(seg) $$('[data-view]',seg).forEach(function(b){
        var w=b.dataset.view,off={table:o.kind==='page'
            ?/^(bin|tpl)$/.test(B.st.view):!tt,
          /* (design pass 37: not where a Board cannot be -- the bin,
             Reminders, Templates -- where Board pressed did nothing) */
          board:o.kind!=='page'||/^(bin|due|tpl)$/.test(B.st.view),
          dates:!dtAny,gallery:!galAny,
          graph:o.kind==='page'?/^(bin|tpl|arch)$/.test(B.st.view):undefined}[w];
        b.setAttribute('aria-pressed',String(w===v));
        if(off!==undefined&&b.hidden!==off){b.hidden=off;moved=true;}
      });
      if(seg){
        /* how many there are, for the tightest ribbon's two rows; and the
           folded View button wears the icon of the view on now */
        var nv=[].filter.call(seg.children,function(x){return !x.hidden;}).length;
        seg.classList.toggle('jn-n5',nv>=5);
        seg.classList.toggle('jn-n7',nv>=7);
        jnViewIcon();
      }
      var say=onPage&&document.getElementById('jn-sort-say');
      if(say&&say.textContent!==jnSortWords(jnPref('sort','mine'))){
        say.textContent=jnSortWords(jnPref('sort','mine'));moved=true;}
      if(moved&&onPage) scheduleRibbonFit();
      var gb=o.kind==='page'&&$('#jn-types-group');
      if(gb){
        gb.setAttribute('aria-pressed',String(jnPref('group','')==='type'));
        /* Where the order and the groups are the layout's own, Sort and
           Group by type stand greyed and say so (greyed, not gone: the
           layouts beside them would move under the pointer) */
        var graph=typeof jnGraphOnFor==='function'&&jnGraphOnFor(B)
            &&!/^(bin|tpl|arch)$/.test(B.st.view),
          own=graph?'The graph has no order'
            :v==='dates'?'Dates puts the notes on their days'
            :B.st.view==='due'?'Reminders are in the order they are due'
            :B.st.view==='days'?'Daily notes are in the order of their days':'',
          ownG=own||(v==='table'?'A table shows one type. Group, over the table, '
            +'puts its rows in groups':v==='board'?'A board has columns: Columns, '
            +'over the board, can be the types':B.st.ntype
            ?'Only one type is shown':'');
        gb.disabled=!!ownG;
        gb.title=ownG||'Put notes of the same type together';
        var sb=$('#jn-sort');
        if(sb){sb.disabled=!!own;sb.title=own||'Choose the order of the notes';}
      }
      if(B.where) B.where.draw();
      drawSel();drawFilt();drawTake();
      if(B.cal) B.cal.draw();
      if(B.calPop&&B.calPop.el.isConnected) B.calPop.draw();
      list.innerHTML='';
      /* the notes as a graph, in the cards' place (59f) */
      if(typeof jnGraphBoard==='function'&&jnGraphBoard(B,list)){
        list.style.minHeight='';
        drawnOnce=true;if(o.drawn) o.drawn();jnKeysBack(list,kk);return;}
      /* Reminders, Daily notes, Templates, Archive and the Bin say where
         this is over their notes, with the way back to them all. Notes
         itself has no heading, one row fewer. */
      if(o.kind==='page'&&ps[0]&&v!=='table'&&v!=='board'&&v!=='dates'){
        var pl={due:['clock','Reminders'],days:['calendar','Daily notes'],
          tpl:['template','Templates'],arch:['archive','Archive'],
          bin:['trash','Bin']}[B.st.view];
        if(pl){
          var pt=jnEl('div','jn-tbl-top jn-view-top jn-place-top'),
            ph=jnEl('h2','jn-tbl-h');
          ph.innerHTML=bic(pl[0]);ph.appendChild(jnEl('span','',pl[1]));
          pt.appendChild(ph);
          var pn=jnPick(jnNotesOf(ps[0]),B.st).length;
          if(pn) pt.appendChild(jnEl('span','jn-sec-n',pn+' note'+(pn===1?'':'s')));
          pt.appendChild(jnEl('span','jn-spring'));
          pt.appendChild(jnBtn(bic('return'),'Back to notes','',
            function(){B.go('notes');},'jn-allnotes'));
          list.appendChild(pt);
        }
      }
      var searching=B.st.q||B.st.type||B.st.color||B.st.tag;
      /* a table shows its type's notes, filter or none */
      function ofTable(x){return v!=='table'||(x.type||'note')===tt.id;}
      var mine=jnPref('sort','mine')==='mine'&&!searching&&B.st.view==='notes';
      var n=0;
      if(B.st.view==='bin'&&ps[0]){
        var note=jnEl('div','jn-binbar');
        note.appendChild(jnEl('span','','Notes in the bin are deleted after 30 days.'));
        var binned=jnNotesOf(ps[0]).filter(function(x){return x.bin;});
        if(binned.length) note.appendChild(jnBtn(bic('trash'),'Empty the bin',
          'Delete every note in the bin for good',function(){
            askYes({title:'Empty the bin?',what:'The '+(binned.length===1?'note'
              :binned.length+' notes')+' in the bin will be deleted.',
              ok:'Empty the bin',cancel:'Keep the notes',danger:true},function(y){
              if(y===true) jnDo(ps[0],[{k:'del',ids:binned.map(function(x){return x.id;})}]);
            });
          }));
        list.appendChild(note);
      }
      /* (design pass 38: Archive says what it is, as the bin does) */
      if(B.st.view==='arch'&&ps[0]&&o.kind==='page'
         &&jnNotesOf(ps[0]).some(function(x){return x.arch&&!x.bin;})){
        var an=jnEl('div','jn-binbar');
        an.appendChild(jnEl('span','','Archived notes are kept out of Notes. '
          +'Unarchive puts one back.'));
        list.appendChild(an);
      }
      if(v==='board'){
        var kb=[];
        ps.forEach(function(p){notesIn(p).forEach(function(x){
          kb.push({page:p,note:x});});});
        jnKanban(list,B,kb,ps[0],mine);
        n=-1;                        /* (its columns say what is in them) */
      } else if(v==='dates'){
        var dt=[];
        ps.forEach(function(p){notesIn(p).forEach(function(x){
          dt.push({page:p,note:x});});});
        jnDates(list,B,dt,ps[0]);
        n=-1;
      } else if(v==='table'){
        var rows=[];
        ps.forEach(function(p){notesIn(p).filter(ofTable).forEach(function(x){
          rows.push({page:p,note:x});});});
        jnTable(list,B,tt,rows,ps[0],tf);
        n=-1;                        /* (the table says when it is empty) */
      } else {
        var pins=[],others=[],arch=[];
        ps.forEach(function(p){
          notesIn(p).forEach(function(x){
            n++;
            if(B.st.view==='bin'||B.st.view==='due'){others.push({page:p,note:x});return;}
            if(x.arch&&B.st.view!=='arch') arch.push({page:p,note:x});
            else if(x.pin&&B.st.view!=='arch') pins.push({page:p,note:x});
            else others.push({page:p,note:x});
          });
        });
        if(B.st.view==='due'){
          var now=Date.now(),d0=jnDayOf(now);
          var gone=[],today=[],next=[];
          others.forEach(function(x){
            var at=jnDueAt(x.note.due);
            if(jnDueGone(x.note.due,now)) gone.push(x);
            else if(jnDayOf(at)===d0) today.push(x);
            else next.push(x);
          });
          if(gone.length) sect('Past',ps[0],gone);
          if(today.length) sect('Today',ps[0],today);
          if(next.length) sect('Coming up',ps[0],next);
        } else if(jnPref('group','')==='type'&&!B.st.ntype
            &&B.st.view!=='bin'&&B.st.view!=='days'){
          /* a section per type, plain notes last; pinned first in each */
          jnTypeGroups(pins.concat(others),jnTypesOf(ps[0])).forEach(function(g){
            sect(g.type?g.type.name:'Note',ps[0],g.items,mine,function(h){
              var ic=jnEl('span','jn-sec-ic');
              ic.innerHTML=bic(g.type?(g.type.ic||'notes'):'notes');
              if(g.type) jnPaint(ic,g.type.color);
              h.insertBefore(ic,h.firstChild);
              h.appendChild(jnEl('span','jn-sec-n',String(g.items.length)));
            });
          });
          if(arch.length) sect('Archive',ps[0],arch);
        } else if(ps.length>1||(o.kind==='pane'&&ps[0]!==B.st.page)){
          /* of several notes pages, or not the one a panel's note goes to:
             under the name of each */
          ps.forEach(function(p){
            var l=pins.concat(others,arch).filter(function(x){return x.page===p;});
            if(l.length) sect(jnPageName(p),p,l);
          });
        } else {
          if(pins.length) sect('Pinned',ps[0],pins,mine);
          if(others.length) sect(pins.length?(B.st.view==='bin'?'':'Others'):'',
            ps[0],others,mine);
          if(arch.length) sect('Archive',ps[0],arch);
        }
      }
      if(!n) list.appendChild(empty(searching,ps));
      gridsFill();
      if(B.st.q) jnMarkHits(list,B.st.q);   /* (design pass 42) */
      if(B.st.view==='tpl'&&ps[0]&&!searching) jnTplStrip(list,ps[0]);
      lay(was,true);
      list.style.minHeight='';
      drawnOnce=true;
      if(o.drawn) o.drawn();
      if(fid){
        var fc=list.querySelector('.jn-card[data-id="'+fid+'"]');
        if(fc) try{fc.focus({preventScroll:true});}catch(e){}
      }
      jnKeysBack(list,kk);
    }
    function empty(searching,ps){
      var e=jnEl('div','jn-empty');
      var ic=jnEl('span','jn-empty-ic');
      var v=B.st.view;
      /* an empty notes page shows nothing but its imports: the Take a
         note box above it is the way in. The pane's Add note is at its
         foot, so the pane says what it is for. */
      var none=!searching&&!B.st.ntype&&v==='notes',
        bare=none&&o.kind!=='pane';
      ic.innerHTML=v==='bin'?bic('trash'):v==='arch'?bic('archive')
        :v==='due'?bic('clock'):v==='days'?bic('calendar')
        :v==='tpl'?bic('template'):bic('notes');
      if(!bare) e.appendChild(ic);
      if(!bare) e.appendChild(jnEl('p','',
        searching||B.st.ntype?'No notes match':v==='bin'?'The bin is empty'
        :v==='arch'?'No archived notes':v==='due'?'No reminders'
        :v==='days'?'No daily notes yet'
        :v==='tpl'?'No templates yet'
        :'No notes yet'));
      /* (design pass 5: how to begin, where the page is empty) */
      var how=none&&!bare?'Add note writes one here, to paste or link into '
          +'this '+(kindWord(presKind(pres))||'presentation')
        :!ps.length||searching?'':v==='bin'?''
        :v==='arch'?'Archive puts a note away without deleting it'
        :v==='due'?'Reminder, on a note, adds one'
        /* what a template is, where there is none */
        :v==='tpl'?'A template is a reusable starting note'
        :'';
      if(how) e.appendChild(jnEl('p','jn-empty-how',how));
      /* the day's note begun here, not only from Organise's Today */
      if(v==='days'&&ps.length&&!searching&&!ps.every(jnRo))
        e.appendChild(jnBtn(bic('today'),'Today','Open today’s note',
          function(){B.takeOpen('day');}));
      /* the imports are on the ribbon (Home > Import) and in File, not on
         the empty page under the note being written */
      return e;
    }
    /* ---- the cards in columns, each under the shortest ---- */
    function places(){
      var out={};
      $$('.jn-card',list).forEach(function(c){
        var r=c.getBoundingClientRect();
        out[c.dataset.id]={x:r.left,y:r.top};});
      return out;
    }
    function lay(was,fresh){
      var gap=o.kind==='pane'?8:12,
        min=o.kind==='pane'?180:host.classList.contains('is-gallery')?250:224,
        one=host.classList.contains('is-list');
      $$('.jn-grid',list).forEach(function(g){
        var W=fresh?g._W:g.clientWidth;
        if(!(W>=10)) return;
        var cols=one?1:Math.max(1,Math.floor((W+gap)/(min+gap)));
        /* (Daily notes' days are rows as wide as the page) */
        var w=one?(host.classList.contains('is-days')?W:Math.min(W,680))
          :(W-gap*(cols-1))/cols;
        var cards=[].filter.call(g.children,function(c){
          return c.classList.contains('jn-card');});
        /* The notes are placed on half columns: an ordinary note is two of
           them, exactly a column wide, and a note may be a half column
           wider than whole columns. Notes all of whole columns stay on the
           whole columns, since two halves of a column always end level. */
        var hc=one?1:cols*2,hw=one?w:(W-gap*(hc-1))/hc;
        /* a note's own size: in half columns (never more than the row
           has), and its own height */
        var sps=cards.map(function(c){
          return one?1:Math.max(2,Math.min(hc,Math.round((+c.dataset.span||1)*2)));});
        cards.forEach(function(c,k){
          c.style.width=(hw*sps[k]+gap*(sps[k]-1))+'px';
          /* a collapsed note is its one line, whatever height it was
             dragged to: the height comes back as it opens */
          var ht=c.classList.contains('is-fold')?0:(+c.dataset.ht||0);
          c.style.height=ht?ht+'px':'';
          c.classList.toggle('has-ht',!!ht);});
        jnCutSay(cards);
        var hs=cards.map(function(c){return c.offsetHeight;});
        var tops=[];
        for(var i=0;i<hc;i++) tops.push(0);
        /* each under the shortest run of columns it fits, leftmost first */
        cards.forEach(function(c,k){
          var sp=sps[k],at=0,top=Infinity;
          for(var j=0;j+sp<=hc;j++){
            var t=Math.max.apply(null,tops.slice(j,j+sp));
            if(t<top-1){top=t;at=j;}
          }
          c.style.left=Math.round(at*(hw+gap))+'px';
          c.style.top=Math.round(top)+'px';
          for(var q=at;q<at+sp;q++) tops[q]=top+hs[k]+gap;
        });
        g.style.height=Math.max(0,Math.max.apply(null,tops)-gap)+'px';
        g._cols=cols;g._w=w;g._hw=hw;g._n=cards.length;g._W=W;
      });
      /* The columns start at the left edge, under the left edge of Take a
         note, which is as wide as the columns (deck.css .jn-k-page
         .jn-take): a few notes line up with it rather than float in the
         middle. */
      if(!was) return;
      /* Where less motion is asked for, a note that moved fades in where it
         is now rather than jumping there; a note or two new to the board
         fade in either way. */
      var still=jnStill(),cs=$$('.jn-card',list),added=cs.filter(function(c){
        return !was[c.dataset.id];});
      if(added.length>3) added=[];
      /* (every place is read before the first note is moved, and a note off
         the screen before and after is not moved at all) */
      var at=cs.map(function(c){return c.getBoundingClientRect();});
      cs.forEach(function(c,k){
        var a=was[c.dataset.id],r=at[k];
        if(!c.animate||c.classList.contains('drag')) return;
        if(!a){
          if(added.indexOf(c)>=0) c.animate([{opacity:0},{opacity:1}],
            {duration:180,easing:'ease-out'});
          return;
        }
        var dx=a.x-r.left,dy=a.y-r.top;
        if(Math.abs(dx)<1&&Math.abs(dy)<1) return;
        if(Math.max(a.y,r.top)+r.height<0||Math.min(a.y,r.top)>innerHeight)
          return;
        if(still) c.animate([{opacity:.3},{opacity:1}],
          {duration:200,easing:'ease-out'});
        else c.animate([{transform:'translate('+dx+'px,'+dy+'px)'},
          {transform:'none'}],{duration:190,easing:'cubic-bezier(.2,.7,.3,1)'});
      });
    }
    function jnStill(){
      try{return matchMedia('(prefers-reduced-motion: reduce)').matches;}
      catch(e){return false;}
    }
    var layT=0;
    B.laySoon=function(){
      if(layT) return;
      layT=requestAnimationFrame(function(){
        layT=0;if(host.isConnected&&!B.gone) lay();});
    };
    var ro=null,roW=0;
    if(typeof ResizeObserver==='function'){
      ro=new ResizeObserver(function(){
        if(!host.isConnected||B.gone){ro.disconnect();return;}
        selFit();takeFit();  /* each on one row */
        var w=list.clientWidth;
        if(Math.abs(w-roW)<1) return;
        roW=w;B.laySoon();
      });
      ro.observe(list);ro.observe(selbar);ro.observe(takeH);
      if(!onPage) ro.observe(bar);
    }
    /* ---- dragged into another place (My order, the notes view) ---- */
    B.dragArm=function(c,page,n){
      c.addEventListener('pointerdown',function(e){
        if(e.button!==0||e.target.closest('a,button,textarea,input')) return;
        var g=c.parentNode,can=g&&g.dataset.drag==='1',
          out=typeof o.dropOut==='function';
        if(!can&&!out) return;
        var x0=e.clientX,y0=e.clientY,on=false,ghost=null,before=null,moved=false,
          edge=onPage?edgeHold(main,move):null;
        function start(){
          on=true;B.dragged=true;
          var r=c.getBoundingClientRect();
          ghost=c.cloneNode(true);
          ghost.className+=' ghost';
          ghost.style.cssText+=';position:fixed;width:'+r.width+'px;left:'+r.left
            +'px;top:'+r.top+'px;margin:0;';
          host.appendChild(ghost);
          c.classList.add('drag');
          host.classList.add('jn-dragging');
          before={dx:x0-r.left,dy:y0-r.top};
        }
        function move(ev){
          if(!on){
            if(Math.abs(ev.clientX-x0)+Math.abs(ev.clientY-y0)<6) return;
            start();
          }
          ev.preventDefault();
          ghost.style.left=(ev.clientX-before.dx)+'px';
          ghost.style.top=(ev.clientY-before.dy)+'px';
          if(edge) edge(ev);
          if(out&&o.dropOut('over',ev)){host.classList.add('jn-out');return;}
          host.classList.remove('jn-out');
          if(!can) return;
          var cards=[].filter.call(g.children,function(q){
            return q!==c&&q.classList.contains('jn-card');});
          var hit=null;
          cards.forEach(function(q){
            var r=q.getBoundingClientRect();
            if(ev.clientX>=r.left&&ev.clientX<=r.right
               &&ev.clientY>=r.top&&ev.clientY<=r.bottom) hit=q;});
          if(!hit) return;
          var kids=[].slice.call(g.children),i=kids.indexOf(c),j=kids.indexOf(hit);
          var r2=hit.getBoundingClientRect(),
            late=ev.clientY>r2.top+r2.height/2;
          var ref=j>i?(late?hit.nextSibling:hit):(late?hit.nextSibling:hit);
          if(ref===c||ref===c.nextSibling) return;
          var was=places();
          g.insertBefore(c,ref);moved=true;
          lay(was);
        }
        function up(ev){
          if(edge) edge();
          document.removeEventListener('pointermove',move,true);
          document.removeEventListener('pointerup',up,true);
          document.removeEventListener('pointercancel',up,true);
          document.removeEventListener('keydown',esc,true);
          if(!on) return;
          if(ghost) ghost.remove();
          c.classList.remove('drag');
          host.classList.remove('jn-dragging','jn-out');
          setTimeout(function(){B.dragged=false;},0);
          if(ev&&ev.type==='pointerup'&&out&&o.dropOut('drop',ev,page,n)) return;
          if(ev&&ev.type==='pointerup'&&moved){
            jnDo(page,[{k:'order',ids:[].filter.call(g.children,function(q){
              return q.classList.contains('jn-card');}).map(function(q){
              return q.dataset.id;})}]);
          } else if(moved) draw();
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
      c.addEventListener('dragstart',function(e){e.preventDefault();});
    };
    /* ---- a note's size, by its corner ----
       Across, it settles on half columns (a list has one column); down, it
       is a height of its own. One change, made as the corner is let go. */
    B.sizeArm=function(c,page,n,e){
      var g=c.parentNode;
      if(!g||!g._w) return;
      var w=g._w,cols=g._cols,gap=12,one=host.classList.contains('is-list');
      /* `sp` counts half columns, as the layout does (lay) */
      var hc=cols*2,hw=g._hw||w;
      var r=c.getBoundingClientRect(),x0=e.clientX,y0=e.clientY,
        sp0=one?1:Math.max(2,Math.min(hc,Math.round((n.span||1)*2))),sp=sp0,
        h=null,moved=false;
      c.classList.add('is-sizing');host.classList.add('jn-sizing');
      function move(ev){
        ev.preventDefault();
        var dx=ev.clientX-x0,dy=ev.clientY-y0;
        if(!moved&&Math.abs(dx)+Math.abs(dy)<4) return;
        moved=true;
        /* the width follows the pointer as it moves, and settles on the
           nearest half column as the corner is let go */
        var fw=one?w:Math.max(w,Math.min(w*cols+gap*(cols-1),r.width+dx));
        if(!one) sp=Math.max(2,Math.min(hc,Math.round((fw+gap)/(hw+gap))));
        if(h!=null||Math.abs(dy)>=4)
          h=Math.max(60,Math.min(1600,Math.round(r.height+dy)));
        c.style.width=(one?(w*sp+gap*(sp-1)):Math.round(fw))+'px';
        if(h!=null){c.style.height=h+'px';c.classList.add('has-ht');}
      }
      function up(){
        document.removeEventListener('pointermove',move,true);
        document.removeEventListener('pointerup',up,true);
        document.removeEventListener('pointercancel',up,true);
        c.classList.remove('is-sizing');host.classList.remove('jn-sizing');
        if(!moved) return;
        /* (the click that ends the drag opens nothing) */
        B.dragged=true;setTimeout(function(){B.dragged=false;},0);
        var f={};
        if(sp!==sp0) f.span=sp>2?(sp>=hc&&cols>1?6:sp/2):null;
        if(h!=null) f.ht=h;
        if(Object.keys(f).length) jnSet([{id:n.id,page:page}],f);
        else draw();
      }
      document.addEventListener('pointermove',move,true);
      document.addEventListener('pointerup',up,true);
      document.addEventListener('pointercancel',up,true);
    };
    /* ---- the doors others use ---- */
    B.draw=draw;
    B.drawSoon=function(){
      if(drawT||jnAfterPress(B.drawSoon)) return;
      drawT=requestAnimationFrame(function(){
        drawT=0;
        if(!jnAfterPress(B.drawSoon)) draw();
      });
    };
    B.isSel=function(id){return B.sel.some(function(x){return x.id===id;});};
    /* what can be selected: the cards, or a table's rows (59h jnTable) */
    var PICKS='.jn-card,.jn-tbl tbody tr[data-id]';
    B.toggle=function(page,id,range){
      var cards=$$(PICKS,list);
      if(range&&B.sel.length){
        var ids=cards.map(function(c){return c.dataset.id;});
        var a=ids.indexOf(B.sel[B.sel.length-1].id),z=ids.indexOf(id);
        if(a>=0&&z>=0){
          cards.slice(Math.min(a,z),Math.max(a,z)+1).forEach(function(c){
            if(!B.isSel(c.dataset.id)) B.sel.push({page:c.dataset.page,id:c.dataset.id});});
          draw();return;
        }
      }
      if(B.isSel(id)) B.sel=B.sel.filter(function(x){return x.id!==id;});
      else B.sel.push({page:page,id:id});
      draw();
    };
    B.unsel=function(){if(B.sel.length){B.sel=[];draw();}};
    /* Home's Filter (59c): one of the search's filters, set or cleared */
    B.filt=function(k,v){
      if(k==='q') q.value='';
      if(k==='clear'){
        B.overDrop();
        q.value='';B.st.q='';B.st.type='';B.st.color='';B.st.tag='';
        B.st.ntype='';
      } else B.st[k]=v||'';
      B.sel=[];draw();main.scrollTop=0;
    };
    B.filtered=function(){var s=B.st;
      return !!(s.q||s.type||s.color||s.tag||s.ntype);};
    B.labels=function(){return labelsAll();};
    /* what a saved view shows (59l jnViewOpen) */
    B.apply=function(f){
      f=f||{};
      f=jnViewFlat(f);
      B.st.view=f.view||'notes';B.st.label=f.label||'';B.st.ntype=f.ntype||'';
      B.st.tag=f.tag||'';B.st.type=f.type||'';B.st.color=f.color||'';
      q.value=B.st.q=f.q||'';
      B.sel=[];draw();main.scrollTop=0;
    };
    B.selAll=function(){
      B.sel=$$(PICKS,list).map(function(c){
        return {page:c.dataset.page,id:c.dataset.id};});
      draw();
    };
    /* a saved view left: the person's own layout and order again */
    B.overDrop=function(){
      if(B.over&&jnOver===B.over) jnOver=null;
      B.over=null;
    };
    B.go=function(v){
      B.overDrop();
      B.st.view=v;B.st.label='';B.sel=[];B.st.ntype='';
      B.st.q='';B.st.type='';B.st.color='';B.st.tag='';q.value='';
      draw();main.scrollTop=0;
    };
    B.showType=function(id){         /* a type's notes */
      if(o.kind!=='page'){B.st.ntype=B.st.ntype===id?'':id;draw();return;}
      B.go('notes');B.st.ntype=id;draw();
    };
    /* the type a page's table shows (the table's own menu, 59h) */
    B.tableOf=function(id){
      B.ttype=id;
      if(B.st.ntype) B.st.ntype=id;
      B.sel=[];draw();main.scrollTop=0;
    };
    B.showLabel=function(l){
      if(o.kind!=='page'){B.st.tag=B.st.tag===l?'':l;draw();return;}
      B.go('notes');B.st.tag=l;draw();
    };
    B.view=function(v){
      /* (design pass 34: Daily notes keeps a Grid or List of its own) */
      var g=jnPref('view','grid'),gl=g==='grid'||g==='list',
        days=o.kind==='page'&&B.st.view==='days',
        now=days&&gl?jnPref('days-view','list'):g;
      v=v||(now==='grid'?'list':'grid');
      if(days&&(v==='grid'||v==='list')){
        if(!gl) jnPrefSet('view',v);
        jnPrefSet('days-view',v);jnBoardsDraw();return;
      }
      jnPrefSet('view',v);jnBoardsDraw();
    };
    B.find=function(words){
      if(B.sel.length) B.unsel();
      if(words){q.value=words;B.st.q=words;draw();}
      /* A notes page's field is on Home: Home is brought up for it (and
         the tools, where they were folded away, as a press on a tab
         brings them back). The note being taken puts Home's groups away
         for its words' Font and Paragraph (59c jnHomeSync), so it is kept
         and closed first. */
      function go(){
        if(onPage&&!q.getClientRects().length){
          if(ribbonFolded()) setRibbonFold(false);
          setTab('home');
        }
        try{q.focus();q.select();}catch(e){}
      }
      if(onPage&&B.take){B.take.close();setTimeout(go,30);}
      else go();
    };
    B.step=function(c,k){
      var cards=$$('.jn-card',list),i=cards.indexOf(c),to=null;
      if(k==='ArrowRight') to=cards[i+1];
      else if(k==='ArrowLeft') to=cards[i-1];
      else {
        var r=c.getBoundingClientRect(),best=1e9;
        cards.forEach(function(x){
          if(x===c) return;
          var b=x.getBoundingClientRect(),
            d=k==='ArrowDown'?b.top-r.bottom:r.top-b.bottom;
          if(d<-4) return;
          var s=d+Math.abs(b.left-r.left)*2;
          if(s<best){best=s;to=x;}
        });
      }
      if(to) try{to.focus();to.scrollIntoView({block:'nearest'});}catch(e){}
    };
    B.first=function(){return list.querySelector('.jn-card');};
    B.shown=function(){return $$(PICKS,list).map(function(c){
      return {page:c.dataset.page,id:c.dataset.id};});};
    /* a right-click between the notes: a new one of each kind, and Paste */
    if(onPage) main.addEventListener('contextmenu',function(e){
      if(e.target.closest('.jn-card,.jn-ed,.jn-tbl,.jn-graph-hold,button,input,'
        +'textarea,select,a')) return;
      var ps=shownPages();
      if(!ps.length||ps.every(jnRo)||B.st.view==='bin') return;
      e.preventDefault();e.stopPropagation();
      var m=jnMenu();
      menuHead(m,'New');
      [['text','notes','Note'],['list','checklist','Checklist'],
       ['pic','image','Picture'],['draw','pen','Drawing']].forEach(function(k){
        pjtMenuRow(m,bic(k[1]),k[2],function(){B.takeOpen(k[0]);});});
      if(navigator.clipboard&&navigator.clipboard.readText){
        menuLine(m);
        pjtMenuRow(m,bic('paste'),'Paste as a note',function(){
          navigator.clipboard.readText().then(function(t){
            if(String(t||'').trim()) B.addText(t);
            else toast('There are no words on the clipboard');
          },function(){toast('The browser did not allow the paste. Ctrl+V '
            +'pastes too');});});
      }
      jnMenuAt(null,m,e);
    });
    main.addEventListener('dragover',function(e){
      if([].indexOf.call((e.dataTransfer||{}).types||[],'Files')>=0){
        e.preventDefault();e.stopPropagation();host.classList.add('jn-drop');}});
    main.addEventListener('dragleave',function(e){
      if(!main.contains(e.relatedTarget)) host.classList.remove('jn-drop');});
    main.addEventListener('drop',function(e){
      host.classList.remove('jn-drop');
      if(B.addFiles((e.dataTransfer||{}).files)){
        e.preventDefault();e.stopPropagation();}
    });
    jnBoards.push(B);
    draw();
    /* ...at the place it was left at */
    if(onPage){
      if(was0.top) main.scrollTop=was0.top;
      B.top=main.scrollTop;
      main.addEventListener('scroll',function(){
        if(!B.gone) B.top=main.scrollTop;},{passive:true});
    }
    return B;
  }
  /* Escape in a name being changed puts the name back (`was`), its box
     staying open; true when it did */
  function jnNameBack(e){
    var i=e.target,w=i&&i.dataset?i.dataset.was:null;
    if(e.key!=='Escape'||w==null||i.value===w) return false;
    e.preventDefault();i.value=w;i.select();
    return true;
  }
  /* The control of `list` the keys are on, to find again once the list is
     drawn anew: a note's chip or bar by its note, any other by its classes
     and its place among its like; null for none. */
  function jnKeysOn(list){
    var e=document.activeElement;
    if(!e||e===list||!list.contains(e)||e.isContentEditable) return null;
    var id=e.dataset&&e.dataset.id,
      s=e.tagName.toLowerCase()+[].filter.call(e.classList,function(c){
        return /^jn-/.test(c);}).map(function(c){return '.'+c;}).join('')
        +(jnIdOk(id)?'[data-id="'+id+'"]':'');
    return {s:s,i:$$(s,list).indexOf(e)};
  }
  function jnKeysBack(list,k){
    var e=k&&$$(k.s,list)[k.i];
    if(e&&e!==document.activeElement) try{e.focus({preventScroll:true});}catch(x){}
  }
  /* The keys stay in a box whose list was drawn again, so that Esc still
     shuts it: on the row of the name `v`, else on the box */
  function jnKeysIn(sh,v){
    var f=v&&$$('input',sh).filter(function(i){return i.dataset.was===v;})[0];
    sh.tabIndex=-1;
    try{(f||sh).focus({preventScroll:true});}catch(e){}
  }
  /* ---- the page's labels: added, renamed, deleted ---- */
  function jnEditLabels(page){
    if(!page) return;
    var sh=jnEl('div','jn-modal');
    sh.setAttribute('role','dialog');sh.setAttribute('aria-modal','true');
    sh.setAttribute('aria-label','Edit labels');
    var box=jnEl('div','jn-labs');
    box.appendChild(jnEl('h3','jn-labs-h','Edit labels'));
    box.appendChild(jnEl('p','jn-sh-what','Labels group notes: a note can '
      +'have several.'));
    var add=jnEl('div','jn-labs-row jn-labs-add');
    var ai=jnEl('input');ai.type='text';ai.placeholder='New label';
    ai.setAttribute('aria-label','New label');
    function create(){
      var v=jnLabelOf(ai.value);
      if(!v) return;
      var l=jnLabelsOf(page);
      if(l.indexOf(v)>=0){toast('There is already a label “'+v+'”');return;}
      jnDo(page,[{k:'labels',list:l.concat([v])}]);
      ai.value='';draw();
    }
    ai.addEventListener('keydown',function(e){
      if(e.key==='Enter'){e.preventDefault();create();}});
    add.appendChild(ai);
    add.appendChild(jnBtn(bic('plus'),'Add','',create));
    box.appendChild(add);
    var list=jnEl('div','jn-labs-list');box.appendChild(list);
    /* a board showing a label follows it: to its new name, or back to
       Notes when it is deleted */
    function follow(from,to){
      jnBoards.forEach(function(b){
        if(b.st.view==='label'&&b.st.label===from){
          if(to) b.st.label=to; else b.go('notes');}
        if(b.st.tag===from) b.st.tag=to||'';
      });
    }
    function draw(){
      list.innerHTML='';
      jnLabelsOf(page).forEach(function(l){
        var r=jnEl('div','jn-labs-row');
        var i=jnEl('input');i.type='text';i.value=i.dataset.was=l;
        i.setAttribute('aria-label','Rename the label “'+l+'”');
        i.title='Type a new name for this label';
        function ren(){
          var v=jnLabelOf(i.value);
          if(!v||v===l){i.value=l;return;}
          jnDo(page,[{k:'relabel',from:l,to:v}]);follow(l,v);draw();
        }
        i.addEventListener('change',ren);
        i.addEventListener('keydown',function(e){
          if(e.key!=='Enter') return;
          e.preventDefault();
          var v=jnLabelOf(i.value)||l;
          i.blur();jnKeysIn(sh,v);
        });
        r.appendChild(i);
        var n=jnNotesOf(page).filter(function(x){
          return !x.bin&&(x.labels||[]).indexOf(l)>=0;}).length;
        r.appendChild(jnEl('span','jn-labs-n',n+' note'+(n===1?'':'s')));
        r.appendChild(jnBtn(bic('trash'),'Delete','Take this label off every note',function(){
            jnDo(page,[{k:'relabel',from:l,to:''}]);follow(l,'');draw();
            jnKeysIn(sh);}));
        list.appendChild(r);
      });
      if(!list.firstChild) list.appendChild(jnEl('p','jn-none-s','No labels yet'));
    }
    var foot=jnEl('div','jn-dr-foot');
    foot.appendChild(jnEl('span','jn-spring'));
    foot.appendChild(jnBtn(bic('tick'),'Done','Close (Esc)',shut));
    box.appendChild(foot);
    function shut(){sh.remove();jnBoardsDraw();}
    sh.__jnShut=shut;
    sh.addEventListener('keydown',function(e){
      e.stopPropagation();
      if(jnNameBack(e)) return;
      if(e.key==='Escape'){e.preventDefault();shut();}});
    sh.addEventListener('mousedown',function(e){if(e.target===sh) shut();});
    sh.addEventListener('click',function(e){e.stopPropagation();});
    sh.appendChild(box);deckEl.appendChild(sh);
    draw();
    try{ai.focus();}catch(e){}
  }
