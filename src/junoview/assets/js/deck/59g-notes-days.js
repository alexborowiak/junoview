/* 59g-notes-days.js: daily notes, and the calendar beside a notes page's
   board.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Daily notes ----
     A daily note is a note with `day` ('YYYY-MM-DD'): the note of that day.
     Its title starts as the date in words and may be changed; the day is
     what makes it that day's note. Today opens the note for today, or
     begins one, which is kept once something is written in it: a day only
     looked at is not a note. Previous day and Next day, over a daily
     note's title, go to the day before and the day after the same way.
     Beside a notes page's board stands the calendar: the days with their
     daily note and the days with notes due, a press on a day opening its
     note. */

  /* a day's midnight, as a time; 0 for a day there is not */
  function jnDayMs(day){
    var m=/^(\d{4})-(\d\d)-(\d\d)$/.exec(String(day||''));
    if(!m) return 0;
    var d=new Date(+m[1],+m[2]-1,+m[3]);
    return d.getMonth()===+m[2]-1&&d.getDate()===+m[3]?d.getTime():0;
  }
  /* the day `n` days after (before, below 0), by the calendar: a change
     of the clocks is not a day */
  function jnDayShift(day,n){
    var m=/^(\d{4})-(\d\d)-(\d\d)$/.exec(String(day||''));
    if(!m) return '';
    return jnDueStr(new Date(+m[1],+m[2]-1,+m[3]+n).getTime(),false);
  }
  function jnDayToday(){return jnDueStr(Date.now(),false);}
  function jnMonthName(i){
    return ['January','February','March','April','May','June','July',
      'August','September','October','November','December'][i]||'';
  }
  /* 'Thursday 26 November 2026', the title a daily note starts with: the
     same words in every browser, as a title is kept */
  function jnDayTitle(day,noYear){
    var ms=jnDayMs(day);
    if(!ms) return '';
    var d=new Date(ms);
    return ['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday',
      'Saturday'][d.getDay()]+' '+d.getDate()+' '+jnMonthName(d.getMonth())
      +(noYear?'':' '+d.getFullYear());
  }
  /* a day's daily note among some pages' notes: {page, note}, or null.
     The first made, should two windows each have begun one. */
  function jnDayFind(pages,day){
    var got=null;
    (pages||[]).forEach(function(p){
      jnNotesOf(p).forEach(function(n){
        if(n.day!==day||n.bin||n.tpl) return;
        if(!got||(n.made||0)<(got.note.made||0)) got={page:p,note:n};
      });
    });
    return got;
  }
  /* a new daily note, not kept yet: as the page's daily notes' template
     has it, when it has one */
  function jnDayFresh(day,page){
    return jnTplDaily({id:jnId(),title:jnDayTitle(day),text:'',day:day,
      made:Date.now(),at:Date.now()},page);
  }
  /* the day the calendar follows: the daily note last opened */
  var jnDaySel='';
  /* the note of a day: opened, or begun. `pages` are where it is looked
     for, `page` where a new one is kept (o.makePage makes it, in a
     project with no notes page yet) */
  function jnDayOpen(pages,page,day,o){
    o=o||{};
    if(!jnDayMs(day)) return null;
    jnDaySel=day;
    var g=jnDayFind(pages,day);
    if(g) return jnOpen(g.page,g.note.id,{onDone:o.onDone});
    if(!page&&!o.makePage) return null;
    var n=jnDayFresh(day,page);
    return jnOpen(page,n.id,{note:n,fresh:true,unsaid:true,
      makePage:o.makePage,onDone:o.onDone});
  }

  /* ---- in a note being written (59b jnEditor) ----------------------------
     `x` is the editor's: note() and page() as they are now, close, set(f,
     v) a field, soon() to keep what is being typed, makePage, ro. A typed
     note's properties and Type are 59h's. */
  function jnEdExtra(root,scroll,x){
    var day=jnEl('div','jn-ed-day');
    day.hidden=true;
    scroll.insertBefore(day,scroll.firstChild);
    /* a template's name, and For daily notes */
    var tpl=jnEl('div','jn-ed-tplrow');
    tpl.hidden=true;
    scroll.insertBefore(tpl,day);
    var more=jnEdTypes(root,scroll,x);
    return {draw:function(){jnTplRow(tpl,x);jnDayRow(day,x);more.draw();},
      acts:function(row){more.acts(row);},
      typeMenu:function(b){more.menu(b);},
      addField:function(b){more.addField(b);}};
  }
  function jnDayRow(row,x){
    var n=x.note();
    row.innerHTML='';
    row.hidden=!n.day||!jnDayMs(n.day)||!!n.tpl;
    if(row.hidden) return;
    function go(to){
      var pg=x.page();
      x.close();
      jnDayOpen(pg?[pg]:[],pg,to,{makePage:x.makePage});
    }
    var prev=jnDayShift(n.day,-1),next=jnDayShift(n.day,1),now=jnDayToday();
    row.appendChild(jnBtn(bic('prev'),'Previous day',jnDayTitle(prev),function(){go(prev);},'jn-day-prev'));
    if(n.day!==now) row.appendChild(jnBtn(bic('today'),'Today',
      jnDayTitle(now),function(){go(now);},'jn-day-now'));
    row.appendChild(jnEl('span','jn-spring'));
    var b=jnBtn(bic('next'),'Next day',jnDayTitle(next),
      function(){go(next);},'jn-day-next');
    /* the word before the arrow, as the day it goes to lies after */
    b.appendChild(b.firstChild);
    row.appendChild(b);
  }

  /* ---- The calendar -------------------------------------------------------
     Beside the board of a notes page, on its right: a month, Monday first,
     each day marked when it has its daily note and when notes are due on
     it. A press on a day with its note opens the note; on one without, the
     day is chosen and what it holds is listed under the month, with Write
     a note for this day (a double-click begins it at once). The Calendar
     button on the ribbon shows and hides it. */
  /* the 42 days a month's page shows, from the Monday on or before its
     first. Pure. */
  function jnCalDays(y,m){
    var back=(new Date(y,m,1).getDay()+6)%7,out=[];
    for(var i=0;i<42;i++)
      out.push(jnDueStr(new Date(y,m,1-back+i).getTime(),false));
    return out;
  }
  /* what each day holds, from [{page, note}]: {day: {note, due, made}} --
     its daily note (the first made), the notes due on it (soonest first),
     and the other notes made on it. `dueOf` says when a note is due by a
     field of its type (jnFieldDue). Pure. */
  function jnCalFacts(list,dueOf){
    var out={};
    function at(d){return out[d]||(out[d]={note:null,due:[],made:[]});}
    (list||[]).forEach(function(x){
      var n=x.note;
      if(!n||n.bin||n.tpl) return;
      if(n.day){
        var f=at(n.day);
        if(!f.note||(n.made||0)<(f.note.note.made||0)) f.note=x;
      } else if(n.made) at(jnDueStr(n.made,false)).made.push(x);
      if(jnDueOk(n.due)) at(n.due.slice(0,10)).due.push(x);
      var f2=dueOf?dueOf(x):'';
      if(f2&&f2!==String(n.due||'').slice(0,10)) at(f2).due.push(x);
    });
    Object.keys(out).forEach(function(d){
      out[d].due.sort(function(a,b){
        return String(a.note.due||'~').localeCompare(String(b.note.due||'~'));});
    });
    return out;
  }
  /* the day a note is due by its type's own field (a task's Due), or '' */
  function jnFieldDue(x){
    var t=x.note.type&&jnTypeOf(x.page,x.note.type),d='';
    if(t) t.props.forEach(function(p){
      var v=(x.note.props||{})[p.id];
      if(!d&&p.k==='date'&&/^(due|deadline)\b/i.test(p.name||'')&&jnDayMs(v||''))
        d=v;});
    return d;
  }
  /* The board keeps its room: beside a project's files (or in a narrow
     window) a page under 1150 px wide has no calendar unless Calendar is
     pressed for it ('force'); a wide one has it unless Calendar was
     pressed off. The button is pressed while the calendar shows. */
  var JN_CAL_ROOM=1150;
  function jnCalOn(room){
    /* off until Calendar is pressed, on View */
    var p=jnPref('cal','off');
    return p==='force'||(p!=='off'&&room);
  }
  /* the page's width; a page drawn before it is on screen reads its
     place's, so the calendar is right from the first drawing and does not
     come and go under what was drawn beside it (the graph's fit) */
  function jnCalRoom(B){
    var w=B.host.clientWidth||(B.host.parentNode&&B.host.parentNode.clientWidth)
      ||0;
    return w?w>=JN_CAL_ROOM:null;
  }
  /* The calendar steps aside where the notes beside it would be narrower
     than JN_CAL_BOARD (504 px: two columns of cards, 2 x 224 plus the gap
     and the page's 22 px either side), and where the window's own rules
     hide the column (under 900 px; under 1250 px while the graph shows).
     Asked for there, it is Calendar ▾ in Home's View, opening the same
     month under itself (jnCalPop), as the Notes pane has it on its
     bar. Measured as if the column were there, so it does not come and go
     as it steps aside (the notes then have its 268 px). */
  var JN_CAL_BOARD=2*224+12+2*22,JN_KB_COL=248;
  function jnCalFits(B,el){
    var m=B.main,w=m&&m.clientWidth;
    if(w) w-=el.offsetWidth?0:268;
    else {
      /* not laid out yet: the page's place */
      var h=B.host.clientWidth||(B.host.parentNode&&B.host.parentNode.clientWidth);
      if(!h) return true;
      w=h-268;
    }
    /* A board's columns, every one, are given room before the calendar,
       and Dates is a month of its own, so no second one is shown beside
       it. */
    var hc=B.host.classList,need=JN_CAL_BOARD;
    if(hc.contains('is-dates')) return false;
    if(hc.contains('is-board')){
      var kn=B.kbN||4;
      need=Math.max(need,kn*JN_KB_COL+(kn-1)*12+2*22);
    }
    /* (design pass 33: and a Table's columns, every field) */
    if(hc.contains('is-table')&&B.tblW) need=Math.max(need,B.tblW+2*22-1);
    if(w<need) return false;
    try{
      if(matchMedia('(max-width:900px)').matches) return false;
      if(typeof jnGraphOnFor==='function'&&jnGraphOnFor(B)
         &&B.st.view!=='bin'&&B.st.view!=='arch'
         &&matchMedia('(max-width:1250px)').matches) return false;
    }catch(e){}
    return true;
  }
  function jnCalMount(B){
    if(B.o.kind!=='page') return null;
    var el=jnEl('aside','jn-cal');
    el.setAttribute('aria-label','Calendar');
    B.host.appendChild(el);
    var C={el:el,mon:null,sel:'',seen:'',room:jnCalRoom(B)!==false,aside:false};
    C.draw=function(){jnCalDraw(B,C);};
    if(typeof ResizeObserver==='function'){
      var ro=new ResizeObserver(function(){
        if(!B.host.isConnected||B.gone){ro.disconnect();return;}
        var r=jnCalRoom(B),was=C.room;
        if(r!==null) C.room=r;
        var aside=jnCalOn(C.room)&&!jnCalFits(B,el);
        if(C.room!==was||aside!==C.aside){C.draw();B.laySoon();}
      });
      ro.observe(B.host);
    }
    return C;
  }
  /* The calendar as a pop-up, where the page has no room for its column
     and in the Notes pane beside a slide or a logbook. Calendar on
     the board's bar opens the same month, marks and day list under itself;
     a press that opens or begins a note shuts it. */
  function jnCalPop(B,btn){
    if(B.calPop&&B.calPop.el.isConnected){overlayHide(B.calPop.menu);return;}
    var m=jnMenu('jn-calmenu');
    var el=jnEl('div','jn-cal jn-cal-pop');
    el.setAttribute('aria-label','Calendar');
    m.appendChild(el);
    var C={el:el,menu:m,mon:null,sel:'',seen:'',room:true,pop:true};
    C.draw=function(){jnCalDraw(B,C);};
    C.done=function(){overlayHide(m);};
    B.calPop=C;
    btn.setAttribute('aria-expanded','true');
    /* (shut by a press off it or Escape, as every menu is: the menu is
       hidden, then taken away) */
    var gone=new MutationObserver(function(){
      if(!m.hidden) return;
      gone.disconnect();btn.setAttribute('aria-expanded','false');
      if(B.calPop===C) B.calPop=null;
    });
    C.draw();
    jnMenuAt(btn,m);
    setTimeout(function(){
      gone.observe(m,{attributes:true,attributeFilter:['hidden']});
      var d=el.querySelector('.jn-cal-d[tabindex="0"]');
      if(d) try{d.focus({preventScroll:true});}catch(e){}
    },20);
  }
  function jnCalPages(B){
    return (B.o.pages()||[]).filter(function(p){
      return (presFacts(p)||{}).kind==='notes';});
  }
  function jnCalDraw(B,C){
    var r0=jnCalRoom(B);
    if(r0!==null) C.room=r0;
    var el=C.el,want=C.pop||jnCalOn(C.room);
    /* asked for, with no room beside the notes: Calendar ▾ */
    var on=C.pop||want&&jnCalFits(B,el);
    if(!C.pop){
      C.aside=want&&!on;
      if(B.calAside) B.calAside(C.aside);
    }
    el.hidden=!on;
    var tb=!C.pop&&$('#jn-cal');
    if(tb) tb.setAttribute('aria-pressed',String(want));
    if(!on) return;
    /* (the pop-up shuts as a note is opened or begun from it) */
    function opened(){if(C.done) C.done();}
    var pages=jnCalPages(B),all=[];
    pages.forEach(function(p){jnNotesOf(p).forEach(function(n){
      all.push({page:p,note:n});});});
    var F=jnCalFacts(all,jnFieldDue),today=jnDayToday();
    var mine=pages.filter(function(p){return !jnRo(p);})[0]||'';
    /* a daily note opened elsewhere (Today, Previous day) is the day
       chosen here, and its month the one shown */
    if(jnDaySel&&jnDaySel!==C.seen){C.seen=jnDaySel;C.sel=jnDaySel;C.mon=null;}
    var sel=C.sel||today;
    if(!C.mon){
      var d0=new Date(jnDayMs(sel)||Date.now());
      C.mon=[d0.getFullYear(),d0.getMonth()];
    }
    var y=C.mon[0],m=C.mon[1];
    var ae=document.activeElement,fd=ae&&el.contains(ae)&&ae.dataset
      ?ae.dataset.day||'':'',kk=fd?null:jnKeysOn(el);
    el.innerHTML='';
    /* the month, and This month while another month or day is shown */
    var top=jnEl('div','jn-cal-top');
    top.appendChild(jnEl('h2','jn-cal-h',jnMonthName(m)+' '+y));
    var thisMon=new Date();
    if(!(y===thisMon.getFullYear()&&m===thisMon.getMonth()&&sel===today))
      top.appendChild(jnBtn(bic('today'),'This month',
        'Go back to today',
        function(){C.sel=today;C.mon=null;C.draw();},'jn-cal-now'));
    el.appendChild(top);
    var g=jnEl('div','jn-cal-grid');
    g.setAttribute('role','grid');
    g.setAttribute('aria-label',jnMonthName(m)+' '+y);
    ['Mo','Tu','We','Th','Fr','Sa','Su'].forEach(function(w,i){
      var h=jnEl('span','jn-cal-wd',w);
      h.title=['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday',
        'Sunday'][i];
      h.setAttribute('aria-hidden','true');
      g.appendChild(h);
    });
    function choose(d,open){
      C.sel=d;
      var dm=new Date(jnDayMs(d));
      C.mon=[dm.getFullYear(),dm.getMonth()];
      var f=F[d];
      if(open&&f&&f.note){
        jnDaySel=C.seen=d;jnOpen(f.note.page,f.note.note.id);opened();return;}
      else if(open==='begin'){jnDayOpen(pages,mine,d);opened();return;}
      C.draw();
    }
    /* (the day the keys go to: the one chosen, else the month's first) */
    var days=jnCalDays(y,m),kd=days.indexOf(sel)>=0?sel:days.filter(function(d){
      return /-01$/.test(d);})[0];
    days.forEach(function(d){
      var f=F[d]||{note:null,due:[],made:[]},dd=new Date(jnDayMs(d));
      var b=jnEl('button','jn-cal-d'+(dd.getMonth()!==m?' out':'')
        +(d===today?' is-today':'')+(f.note?' has-note':'')
        +(f.due.length?' has-due':'')+(d===sel?' on':''),String(dd.getDate()));
      b.type='button';b.dataset.day=d;
      b.tabIndex=d===kd?0:-1;
      var say=jnDayTitle(d)+(d===today?', today':'')
        +(f.note?', its daily note':'')
        +(f.due.length?', '+f.due.length+' note'+(f.due.length===1?'':'s')+' due':'');
      b.setAttribute('aria-label',say);b.title=say;
      b.setAttribute('aria-pressed',String(d===sel));
      /* a double-click is on the day its first press was on: that press may
         have drawn another month under the pointer */
      b.addEventListener('click',function(e){
        e.stopPropagation();
        if(e.detail>1&&C.first) return;
        C.first=d;choose(d,true);
      });
      b.addEventListener('dblclick',function(e){
        e.stopPropagation();
        var d1=C.first||d;
        if(!F[d1]||!F[d1].note) choose(d1,'begin');
      });
      g.appendChild(b);
    });
    /* the arrows walk the days, a week up and down; Enter opens */
    g.addEventListener('keydown',function(e){
      var t=e.target;
      if(!t||!t.dataset||!t.dataset.day) return;
      var k=e.key,step={ArrowLeft:-1,ArrowRight:1,ArrowUp:-7,ArrowDown:7}[k];
      if(step){
        e.preventDefault();e.stopPropagation();
        C.sel=jnDayShift(t.dataset.day,step);
        var dm=new Date(jnDayMs(C.sel));
        C.mon=[dm.getFullYear(),dm.getMonth()];
        C.draw();
        var nb=el.querySelector('.jn-cal-d[data-day="'+C.sel+'"]');
        if(nb) try{nb.focus();}catch(x){}
      } else if(k==='Enter'||k===' '){
        e.preventDefault();e.stopPropagation();
        choose(t.dataset.day,F[t.dataset.day]&&F[t.dataset.day].note?true:'begin');
      }
    });
    el.appendChild(g);
    /* the months either side */
    var nav=jnEl('div','jn-cal-nav');
    function month(dm){
      var t=new Date(y,m+dm,1);
      C.mon=[t.getFullYear(),t.getMonth()];C.draw();
    }
    var pm=new Date(y,m-1,1),nm=new Date(y,m+1,1);
    nav.appendChild(jnBtn(bic('prev'),jnMonthName(pm.getMonth()),
      'Show '+jnMonthName(pm.getMonth())+' '+pm.getFullYear(),
      function(){month(-1);},'jn-cal-prev'));
    nav.appendChild(jnEl('span','jn-spring'));
    var nx=jnBtn(bic('next'),jnMonthName(nm.getMonth()),
      'Show '+jnMonthName(nm.getMonth())+' '+nm.getFullYear(),
      function(){month(1);},'jn-cal-next');
    nx.appendChild(nx.firstChild);
    nav.appendChild(nx);
    el.appendChild(nav);
    var key=jnEl('div','jn-cal-key');
    /* the key also names today's ring, the filled-in days and the days
       with a line under them */
    var k0=jnEl('span','jn-cal-k');k0.appendChild(jnEl('i','jn-cal-kt'));
    k0.appendChild(document.createTextNode('Today'));
    key.appendChild(k0);
    var k1=jnEl('span','jn-cal-k');k1.appendChild(jnEl('i','jn-cal-kn'));
    k1.appendChild(document.createTextNode('Daily note'));
    var k2=jnEl('span','jn-cal-k');k2.appendChild(jnEl('i','jn-cal-kd'));
    k2.appendChild(document.createTextNode('Notes due'));
    key.appendChild(k1);key.appendChild(k2);
    el.appendChild(key);
    /* the day chosen, and what it holds */
    var f=F[sel]||{note:null,due:[],made:[]};
    var p=jnEl('div','jn-cal-day');
    p.appendChild(jnEl('h3','jn-cal-dh',jnDayTitle(sel,
      new Date(jnDayMs(sel)).getFullYear()===new Date().getFullYear())));
    function row(ic,words,sub,title,fn,cls){
      var r=jnEl('button','jn-cal-row'+(cls?' '+cls:''));r.type='button';
      r.innerHTML=ic;
      var t=jnEl('span','jn-cal-rt');t.appendChild(jnEl('span','jn-cal-rn',words));
      if(sub) t.appendChild(jnEl('span','jn-cal-rs',sub));
      r.appendChild(t);
      r.title=title;
      r.addEventListener('click',function(e){e.stopPropagation();fn();});
      p.appendChild(r);
    }
    if(f.note){
      var w=jnWords(f.note.note).split('\n').filter(function(l){
        return l.trim();})[0]||'';
      row(bic('notes'),jnName(f.note.note),w.slice(0,80),'Open this day’s note',
        function(){jnDaySel=C.seen=sel;jnOpen(f.note.page,f.note.note.id);
          opened();},'jn-cal-note');
    } else if(mine||pages.length){
      var wb=jnBtn(bic('plus'),'Write a note for this day','Start a note for '
        +jnDayTitle(sel),function(){
          jnDayOpen(pages,mine,sel);opened();},'jn-cal-write');
      wb.disabled=!mine;
      p.appendChild(wb);
    }
    function list(head,l,ic,sub){
      if(!l.length) return;
      p.appendChild(jnEl('h4','jn-cal-sh',head));
      l.slice(0,8).forEach(function(x){
        row(ic,jnName(x.note),sub(x.note),'Open “'+jnName(x.note)+'”',
          function(){jnOpen(x.page,x.note.id);opened();});
      });
      if(l.length>8) p.appendChild(jnEl('p','jn-none-s','and '+(l.length-8)
        +' more'));
    }
    list('Due',f.due,bic('clock'),function(n){
      return String(n.due||'').length>10?n.due.slice(11):'';});
    list('Made on this day',f.made,bic('notes'),function(){return '';});
    el.appendChild(p);
    if(fd){
      var back=el.querySelector('[data-day="'+fd+'"]')
        ||el.querySelector('.jn-cal-d[tabindex="0"]');
      if(back) try{back.focus({preventScroll:true});}catch(x){}
    }
    jnKeysBack(el,kk);
  }
  /* the ribbon's two (59c jnBoot) */
  function jnDaysBoot(){
    var t=document.getElementById('jn-today'),c=document.getElementById('jn-cal');
    if(t) t.addEventListener('click',function(e){
      e.stopPropagation();
      jnFoldShut(t);               /* a folded Days' pop-up */
      setTimeout(function(){if(jnPageB) jnPageB.takeOpen('day');},0);
    });
    if(c) c.addEventListener('click',function(e){
      e.stopPropagation();
      jnFoldShut(c);               /* the calendar shows the change */
      var h=jnHostEl(),room=!h||h.clientWidth>=JN_CAL_ROOM,was=jnCalOn(room);
      jnPrefSet('cal',was?'off':room?'on':'force');
      jnBoardsDraw();
      /* asked for where it steps aside: the month at once, under Home's
         Calendar ▾, or under this button where Home is not the tab on
         screen */
      if(!was) setTimeout(function(){
        var B=jnPageB;
        if(B&&B.cal&&B.cal.aside&&B.calB&&!B.calB.hidden
           &&!(B.calPop&&B.calPop.el.isConnected))
          jnCalPop(B,B.calB.getClientRects().length?B.calB:c);
      },120);
    });
  }

  /* ---- A quick note ----
     Alt+Shift+N, anywhere (a slide, a logbook, a notebook, Home), Quick
     note in the File menu, or its tab beside the slide: a note kept in the
     project's notes page (the one chosen, the notes page on screen, the
     last one used, or one made as the first word is kept, in the project
     when there is one) and nothing else changed. In the editor it is
     written in the side panel; where there is no panel, in a box over what
     is open. Esc, Close or a press outside keeps what was written. */
  var jnQuickNow=null;
  /* where a quick note goes: [the pages to choose from, the first of them
     the one it goes to] and, when there is none yet, how one is made */
  function jnQuickPages(){
    var bn=(typeof projOn==='function'&&projOn())||jnProjHere();
    var mine=(bn?jnProjPages(bn):[]).filter(function(p){return !jnRo(p);});
    var all=jnPages().filter(function(p){return !jnRo(p);});
    var to=jnQuickTo();
    var first=to?to.page
      :(pres&&isNotesPage()&&!jnRo(pres.name))?pres.name
      :(mine[0]
        ||(!bn&&jnQuickLast()&&all.indexOf(jnQuickLast())>=0?jnQuickLast():'')
        ||(!bn?all[0]:'')||'');
    var list=first?[first]:[];
    mine.concat(all).forEach(function(p){if(list.indexOf(p)<0) list.push(p);});
    return {pages:list,first:first};
  }
  function jnQuickPage(){return jnQuickPages().first;}
  function jnQuickLast(){return jnPref('quick','');}
  function jnQuickLastSet(p){jnPrefSet('quick',p);}
  /* a notes page made for a quick note: in the project, or in none */
  function jnQuickMake(){
    var bn=(typeof projOn==='function'&&projOn())||jnProjHere();
    var name=bn&&projRec(bn)?jnProjNewPage(bn):jnQuickNewPage();
    if(name) jnQuickLastSet(name);
    return name||'';
  }
  function jnQuickNewPage(){
    var name=kindFreeName('Notes');
    var d={name:name,kind:'notes',cards:[],slides:[emptySlide()]};
    if(!draftSet(name,JSON.stringify(d),true)){
      toast('This browser had no room for the new notes page',8000);return '';}
    if(typeof projectKeepNew==='function') projectKeepNew(d);
    return name;
  }
  /* ---- Where a quick note goes, chosen ----
     Over the note being written: the notes page it is kept in, then a new
     note or one already there, by its name, and for one already there how
     the words go in: on a new line, on a new dot point, or at the end of
     its last line (jnEditor's `add`). Kept in this browser. A note since
     gone, binned or made a checklist is a new note again, and a page gone
     or read only is no choice at all. */
  var JN_QUICK_HOW=[['line','A new line'],['dot','A dot point'],
    ['end','The end of the last line']];
  function jnQuickTo(){
    var o=null;
    try{o=JSON.parse(jnPref('quick-to','null'));}catch(e){o=null;}
    if(!o||typeof o!=='object'||!o.page||jnPages().indexOf(o.page)<0
       ||jnRo(o.page)) return null;
    var g=o.id?jnFind(o.id,o.page):null;
    var ok=!!(g&&g.page===o.page&&!g.note.bin&&!g.note.items&&!g.note.arch
      &&!g.note.tpl);
    var how=JN_QUICK_HOW.some(function(h){return h[0]===o.how;})?o.how:'line';
    return {page:o.page,id:ok?o.id:'',how:how};
  }
  function jnQuickToSet(o){jnPrefSet('quick-to',JSON.stringify(o));}
  /* the notes a quick note can go on to: written ones, newest first */
  function jnQuickNotes(page){
    return jnNotesOf(page).filter(function(n){
      return !n.bin&&!n.items&&!n.arch&&!n.tpl;})
      .slice().sort(function(a,b){return (b.at||0)-(a.at||0);});
  }
  /* The choices, drawn in `host`. `on.page` hears a page chosen; `on.note`
     a note, or how the words go in. */
  function jnQuickWhere(host,on){
    var was='';
    function row(lab){
      var r=jnEl('label','jn-where-row'),s=jnEl('select','rbn-sel');
      r.appendChild(jnEl('span','',lab));r.appendChild(s);
      s.addEventListener('keydown',function(e){
        if(e.key!=='Escape') e.stopPropagation();});
      host.appendChild(r);
      return s;
    }
    var pg=row('Keep in'),nt=row('Add to'),hw=row('As');
    function to(){
      return jnQuickTo()||{page:jnQuickPage(),id:'',how:'line'};}
    function fill(s,list,v){
      s.innerHTML='';
      list.forEach(function(x){
        var op=jnEl('option','',x[1]);op.value=x[0];s.appendChild(op);});
      s.value=v;
    }
    function draw(){
      var t=to(),ns=t.page?jnQuickNotes(t.page):[],
        ps=jnQuickPages().pages.map(function(p){return [p,jnPageName(p)];}),
        ls=ns.map(function(n){return [n.id,jnName(n)];}),
        sig=JSON.stringify([t,ps,ls]);
      if(sig===was) return;
      was=sig;
      fill(pg,ps.concat([['+','A new notes page']]),t.page||'+');
      fill(nt,[['','A new note']].concat(ls),t.id);
      fill(hw,JN_QUICK_HOW,t.how);
      nt.parentNode.hidden=!ls.length;
      hw.parentNode.hidden=!t.id;
    }
    function set(o){jnQuickToSet(o);draw();}
    pg.addEventListener('change',function(){
      var p=pg.value==='+'?jnQuickMake():pg.value;
      if(!p){was='';draw();return;}
      set({page:p,id:'',how:to().how});on.page(p);
    });
    nt.addEventListener('change',function(){
      set({page:to().page,id:nt.value,how:to().how});on.note();});
    hw.addEventListener('change',function(){
      set({page:to().page,id:to().id,how:hw.value});on.note();});
    draw();
    return {draw:draw};
  }
  /* the note to write, as jnEditor takes it: the one chosen, the caret
     where the words go, or a new one */
  function jnQuickNote(){
    var t=jnQuickTo(),g=t&&t.id?jnFind(t.id,t.page):null;
    return g?{page:t.page,note:g.note,add:t.how}
      :{page:jnQuickPage(),note:{id:jnId(),title:'',text:'',made:Date.now(),
        at:Date.now()},fresh:true,makePage:jnQuickMake};
  }
  function jnQuick(){
    if(jnQuickNow){jnQuickNow.focus();return;}
    if(!jnQuickPane()) jnQuickBox();
  }
  /* ---- In the editor: its side panel ----
     Asked for with the keys or from the File menu, the panel comes up for
     the note and what it covered comes back after it, unless something in
     the panel was pressed: then it is being used, and stays. */
  var jnQuickBack=null;
  function jnQuickPane(){
    if(!deckEl||deckEl.hidden||mode!=='edit'||innerWidth<700
       ||!dockHas('jnpane')||deckEl.classList.contains('proj-up')
       ||document.querySelector('.jn-modal,.aa-dlg:not([hidden])')) return false;
    var side=dockSide('jnpane'),up=dockUp('jnpane'),el=dockedPane(side);
    jnQuickBack=up?null:{side:side,open:dockS().open[side],auto:dockS().auto[side],
      was:el?el.id:dockSide('film')===side&&dockUp('film')?'film':''};
    paneShow('jnpane');
    jnPaneDraw();jnPaneWrite();
    return true;
  }
  /* a note written in the panel is closed: kept (`n`) or nothing written;
     `hit` is what was pressed to close it */
  function jnQuickTaken(n,hit){
    var b=jnQuickBack,page=jnQuickPage();
    jnQuickBack=null;
    if(n&&page) jnQuickLastSet(page);
    if(!b||(hit&&$('#jnpane').contains(hit))) return;
    /* after the press has done what it does: a tab may have changed it */
    setTimeout(function(){
      if(!dockUp('jnpane')||(jnPaneB&&jnPaneB.take)) return;
      if(b.auto) dockTuck(b.side);
      else if(b.was){paneShow(b.was);if(!DOCK_STAND[b.was]) dockDraw(b.was);}
      else paneHide('jnpane');
      dockS().open[b.side]=b.open;dockKeep();
      jnQuickSay(n,page);
    },0);
  }
  function jnQuickSay(n,page){
    if(n&&page) toastActs('Note kept in \u201c'+jnPageName(page)+'\u201d',
      [['Open notes page',function(){jnOpenPage(page);}]],6000);
  }
  /* ---- Elsewhere: a box over what is open ---- */
  function jnQuickBox(){
    var sh=jnEl('div','jn-modal jn-quick');
    sh.setAttribute('role','dialog');sh.setAttribute('aria-modal','true');
    sh.setAttribute('aria-label','Quick note');
    var box=jnEl('div','jn-quick-box');
    var hd=jnEl('div','jn-quick-hd');
    hd.appendChild(jnEl('h3','jn-quick-h','Quick note'));
    hd.appendChild(jnEl('span','jn-spring'));
    var wh=jnEl('div','jn-where');hd.appendChild(wh);
    box.appendChild(hd);
    var back=document.activeElement,ed=null,add='',again=false;
    function open(){
      var eo=jnQuickNote();
      add=eo.add||'';eo.onDone=shut;
      ed=jnEditor(eo);
      ed.el.classList.add('jn-ed-quick');
      box.appendChild(ed.el);
    }
    /* another note chosen: this one is kept, and that one opened */
    function turn(){
      again=true;ed.close();
      if(ed.el.parentNode) ed.el.remove();
      open();ed.focus();
    }
    jnQuickWhere(wh,{note:turn,page:function(p){
      if(add) turn(); else ed.setPage(p);}});
    function shut(n){
      if(again){again=false;return;}
      sh.remove();
      if(jnQuickNow===me) jnQuickNow=null;
      document.removeEventListener('mousedown',pressed,true);
      jnBoardsDraw();
      if(n&&jnQuickPage()) jnQuickLastSet(jnQuickPage());
      jnQuickSay(n,jnQuickPage());
      if(back&&back.isConnected) try{back.focus({preventScroll:true});}catch(e){}
    }
    sh.appendChild(box);
    /* a press outside the box keeps the note and closes it */
    function pressed(e){
      if(!box.contains(e.target)&&!(e.target.closest
         &&e.target.closest('.sh-menu,#ask-dlg,#deck-toast,.mini-tb,.mini-bubble,'
           +'.jn-modal:not(.jn-quick),#edit-tools')))
        ed.close();
    }
    /* Under the ribbon, whose text tools act on the note's words (as for a
       note opened, jnOpen): a press there is not a press outside. */
    var et=deckEl&&!deckEl.hidden?$('#edit-tools'):null;
    if(et&&et.offsetParent){
      var eb=et.getBoundingClientRect().bottom;
      if(eb>0) sh.style.top=Math.round(eb)+'px';
    }
    document.addEventListener('mousedown',pressed,true);
    sh.addEventListener('click',function(e){e.stopPropagation();});
    /* Esc in Keep in closes it too; no key reaches what is under it */
    sh.addEventListener('keydown',function(e){
      e.stopPropagation();
      if(e.key==='Escape'&&!e.defaultPrevented){e.preventDefault();ed.close();}
    });
    open();
    (deckEl&&!deckEl.hidden?deckEl:document.body).appendChild(sh);
    var me={close:function(){ed.close();},commit:function(q){ed.commit(q);},
      el:sh,focus:function(){ed.focus();}};
    jnQuickNow=me;
    ed.focus();
    return me;
  }
  /* Alt+Shift+N anywhere, and Quick note in the File menu (59c jnBoot) */
  function jnQuickBoot(){
    document.addEventListener('keydown',function(e){
      if(!e.altKey||!e.shiftKey||e.ctrlKey||e.metaKey) return;
      if(e.code!=='KeyN'&&String(e.key).toLowerCase()!=='n') return;
      e.preventDefault();e.stopPropagation();
      jnQuick();
    },true);
    if(window.SemApp) window.SemApp.notesQuick=jnQuick;
  }
