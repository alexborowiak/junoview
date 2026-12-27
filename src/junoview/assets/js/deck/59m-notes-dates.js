/* 59m-notes-dates.js: the notes on their dates, as a month and as a
   timeline.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Dates ----
     Dates, beside Board over a notes page's notes (shown when a note has a
     date to show), is
       Month     the notes on their days by one date (a note's Reminder, a
                 type's date field such as a task's Start or Due, a daily
                 note's day or the day it was made), a note dragged to
                 another day taking it (one step of Ctrl+Z), a double-click
                 on a day beginning a note there, ‹ and › and Today; the
                 notes with no date under it, dragged onto a day to give
                 them one, and a note dragged there losing its date;
       Timeline  a bar per note from its From date to its To date (a task's
                 Start and Due), on days, weeks or months; a bar dragged
                 moves both, its ends stretch it; the notes with no date
                 under it, dragged onto the timeline to start there.
     A daily note's day and the day a note was made are shown, not moved.
       Prefs  jnPref('dates-mode') month | timeline, 'dates-by' the date
         (due, day, made or f:<type>:<field>), 'dates-to' a timeline's To
         field's id, 'dates-month' YYYY-MM, 'dates-zoom' day | week |
         month. */
  function jnDtSources(page,shownType){
    var out=[{key:'due',words:'Reminder',say:'the day of the note’s reminder'}];
    jnTypesOf(page).forEach(function(t){
      if(shownType&&t.id!==shownType) return;
      t.props.forEach(function(p){
        if(p.k==='date') out.push({key:'f:'+t.id+':'+p.id,words:t.name+': '+p.name,
          say:'the '+p.name.toLowerCase()+' of a '+t.name.toLowerCase(),type:t,prop:p});
      });
    });
    out.push({key:'day',words:'Daily notes’ day',say:'the day of a daily note',ro:1});
    out.push({key:'made',words:'Made on',say:'the day the note was made',ro:1});
    return out;
  }
  /* the source asked for, else the first a shown note has, else Reminder. Pure
     but for the page's types. */
  function jnDtSource(page,items,key,shownType){
    var l=jnDtSources(page,shownType);
    var hit=l.filter(function(s){return s.key===key;})[0];
    if(hit) return hit;
    return l.filter(function(s){
      return !s.ro&&items.some(function(x){return !!jnDtOf(x.note,s);});})[0]||l[0];
  }
  /* a note's date by a source: 'YYYY-MM-DD', or '' */
  function jnDtOf(n,src){
    if(!n||!src) return '';
    var v='';
    if(src.key==='due') v=String(n.due||'').slice(0,10);
    else if(src.key==='day') v=n.day||'';
    else if(src.key==='made') v=n.made?jnDueStr(n.made,false):'';
    else if(src.type){
      if(n.type!==src.type.id) return '';
      v=String((n.props||{})[src.prop.id]||'');
    }
    return jnDayMs(v)?v:'';
  }
  /* whether a note can be given a date by a source */
  function jnDtCan(n,src){
    if(!src||src.ro) return false;
    return !src.type||n.type===src.type.id;
  }
  /* the change that puts note n on day d by `src` (and, on a timeline, its
     To field `to` on day d2): d or d2 '' takes the date off, undefined
     leaves it */
  function jnDtSetOp(n,src,d,to,d2){
    if(src.key==='due'){
      var t=String(n.due||'').slice(10);
      return {k:'set',ids:[n.id],f:{due:d?d+t:null,told:null}};
    }
    var pr=Object.assign({},n.props||{});
    function put(id,x){if(x) pr[id]=x; else delete pr[id];}
    if(d!==undefined) put(src.prop.id,d);
    if(to&&d2!==undefined) put(to.id,d2);
    return {k:'set',ids:[n.id],f:{props:Object.keys(pr).length?pr:null}};
  }
  /* the day note n ends on, its `to` field's; '' with none */
  function jnDtEnd(n,to){
    return to?String((n.props||{})[to.id]||''):'';
  }
  /* what a new note on day d starts with */
  function jnDtSeed(src,d){
    if(src.key==='due') return {due:d};
    var s={type:src.type.id,props:{}};
    s.props[src.prop.id]=d;
    return s;
  }
  /* the To fields a timeline may end on: the From type's other date fields */
  function jnDtTos(src){
    if(!src||!src.type) return [];
    return src.type.props.filter(function(p){
      return p.k==='date'&&p.id!==src.prop.id;});
  }
  /* whether a shown note has a date to show (Dates' door shows) */
  function jnDtAny(page,items){
    return jnDtSources(page,'').some(function(s){
      return s.key!=='made'&&items.some(function(x){return !!jnDtOf(x.note,s);});});
  }
  /* days from a to b, by the calendar */
  function jnDtDays(a,b){
    return Math.round((jnDayMs(b)-jnDayMs(a))/86400000);
  }

  /* ---- The view (59b draw) ---- */
  function jnDates(list,B,items,page){
    var shownType=B.st.ntype&&B.st.ntype!=='note'?B.st.ntype:'';
    var src=jnDtSource(page,items,jnPref('dates-by',''),shownType);
    var mode=jnPref('dates-mode','month')==='timeline'?'timeline':'month';
    var ro=jnRo(page);
    var wrap=jnEl('div','jn-dt is-'+mode);
    var top=jnEl('div','jn-kb-top jn-dt-top');
    var seg=jnEl('div','fdp-viewseg jn-seg jn-dt-seg');
    seg.setAttribute('role','group');seg.setAttribute('aria-label','Dates as');
    [['month',bic('calendar'),'Month','The notes on their days, a month at a time'],
     ['timeline',bic('history'),'Timeline','Each note as a bar from start to '
       +'end']].forEach(function(x){
      var b=jnBtn(x[1],x[2],x[3],function(){
        jnPrefSet('dates-mode',x[0]);jnBoardsDraw();},'fdp-viewb jn-dt-mode');
      b.dataset.mode=x[0];
      b.setAttribute('aria-pressed',String(x[0]===mode));
      seg.appendChild(b);
    });
    top.appendChild(seg);
    /* (the dates the notes here have, the two any note has, and what is on) */
    var srcs=jnDtSources(page,shownType).filter(function(s){
      return s.key===src.key||/^(due|made)$/.test(s.key)
        ||items.some(function(x){return s.type?x.note.type===s.type.id
          :!!jnDtOf(x.note,s);});});
    top.appendChild(jnKbSelect('jn-dt-by',mode==='timeline'?'From':'By',
      'Which date the notes are put on',srcs.map(function(s){
        return [s.key,s.words];}),src.key,function(v){
        jnPrefSet('dates-by',v);jnBoardsDraw();}));
    var to=null;
    if(mode==='timeline'){
      var tos=jnDtTos(src),toId=jnPref('dates-to','');
      to=tos.filter(function(p){return p.id===toId;})[0]
        ||(toId==='-'?null:tos.filter(function(p){
          return /due|end|until|finish/i.test(p.id+' '+p.name);})[0]||tos[0]||null);
      if(tos.length) top.appendChild(jnKbSelect('jn-dt-to','To','The date each '
        +'bar ends on',[['-','The same day']].concat(tos.map(function(p){
          return [p.id,src.type.name+': '+p.name];})),to?to.id:'-',function(v){
          jnPrefSet('dates-to',v);jnBoardsDraw();}));
    }
    var shown=items.filter(function(x){return !src.type||x.note.type===src.type.id;});
    if(mode==='month') jnDtMonth(wrap,top,B,page,src,shown,ro);
    else jnDtLine(wrap,top,B,page,src,to,shown,ro);
    wrap.insertBefore(top,wrap.firstChild);
    list.appendChild(wrap);
  }
  /* a note as a chip, on a day or in the tray */
  function jnDtChip(B,x,can){
    var c=jnEl('div','jn-dt-chip'+(can?' can':''));
    c.dataset.id=x.note.id;c.dataset.page=x.page;
    c.tabIndex=0;
    c.setAttribute('role','button');
    jnPaint(c,x.note.color||(x.note.type&&(jnTypeOf(x.page,x.note.type)||{}).color)||'');
    c.appendChild(jnEl('span','jn-dt-chip-t',jnName(x.note)));
    c.title=jnName(x.note)+(can?': press to open the note, drag the note to '
      +'another day':': press to open the note');
    function open(){
      if(B.dragged) return;
      if(typeof jnOpenBest==='function') jnOpenBest(x.page,x.note.id);
      else jnOpen(x.page,x.note.id);
    }
    c.addEventListener('click',function(e){e.stopPropagation();open();});
    c.addEventListener('keydown',function(e){
      if(e.key==='Enter'||e.key===' '){e.preventDefault();e.stopPropagation();open();}});
    return c;
  }
  /* the notes with no date: under the month or the timeline */
  function jnDtTray(wrap,B,src,items,can){
    var none=items.filter(function(x){
      return jnDtCan(x.note,src)&&!jnDtOf(x.note,src);});
    var t=jnEl('div','jn-dt-tray');
    var h=jnEl('div','jn-kb-h');
    h.appendChild(jnEl('h2','jn-sec-t','Without a date'));
    h.appendChild(jnEl('span','jn-sec-n',String(none.length)));
    t.appendChild(h);
    var l=jnEl('div','jn-dt-tray-l');
    none.forEach(function(x){l.appendChild(jnDtChip(B,x,can));});
    if(!none.length) l.appendChild(jnEl('p','jn-none-s',src.ro?'':'Every note '
      +'shown has a date.'));
    t.appendChild(l);
    wrap.appendChild(t);
  }

  /* ---- Month ---- */
  function jnDtMonth(wrap,top,B,page,src,items,ro){
    var ym=jnPref('dates-month','');
    if(!/^\d{4}-\d\d$/.test(ym)) ym=jnDayToday().slice(0,7);
    var y=+ym.slice(0,4),m=+ym.slice(5,7)-1;
    function go(n){
      var d=new Date(y,m+n,1),to=d.getFullYear()+'-'+jnPad(d.getMonth()+1);
      /* (this month is kept as none chosen: next month it is that one) */
      jnPrefSet('dates-month',n===null||to===jnDayToday().slice(0,7)?'':to);
      jnBoardsDraw();
    }
    top.appendChild(jnEl('span','jn-spring'));
    /* (the months by name, as the calendar beside the notes says them) */
    top.appendChild(jnBtn(bic('prev'),jnMonthName((m+11)%12),'The month before',
      function(){go(-1);},'jn-dt-prev'));
    top.appendChild(jnEl('h2','jn-dt-month',jnMonthName(m)+' '+y));
    var nx=jnBtn(bic('next'),jnMonthName((m+1)%12),'The month after',
      function(){go(1);},'jn-dt-next');
    nx.appendChild(nx.firstChild);              /* the arrow after its word */
    top.appendChild(nx);
    top.appendChild(jnBtn(bic('today'),'Today','This month',function(){go(null);},
      'jn-dt-today'));
    var by={};
    items.forEach(function(x){
      var d=jnDtOf(x.note,src);
      if(d) (by[d]=by[d]||[]).push(x);
    });
    var first=new Date(y,m,1),off=(first.getDay()+6)%7,
      days=new Date(y,m+1,0).getDate(),weeks=Math.ceil((off+days)/7),
      today=jnDayToday();
    var g=jnEl('div','jn-dt-grid');
    g.setAttribute('role','grid');
    g.setAttribute('aria-label',jnMonthName(m)+' '+y);
    ['Mon','Tue','Wed','Thu','Fri','Sat','Sun'].forEach(function(w){
      g.appendChild(jnEl('div','jn-dt-wd',w));});
    for(var i=0;i<weeks*7;i++){
      var day=jnDueStr(new Date(y,m,1-off+i).getTime(),false);
      var c=jnEl('div','jn-dt-cell'+(day.slice(0,7)!==ym?' is-out':'')
        +(day===today?' is-today':''));
      c.dataset.date=day;
      c.setAttribute('role','gridcell');
      c.appendChild(jnEl('span','jn-dt-dn',String(+day.slice(8))));
      /* (design pass 19: three a day, and "6 more" opening the rest -- a
         day of nine made its week four times as tall) */
      var here=by[day]||[],open=B.dtOpenDay===day,few=here.length>4&&!open;
      (few?here.slice(0,3):here).forEach(function(x){
        c.appendChild(jnDtChip(B,x,jnDtCan(x.note,src)&&!ro));});
      if(here.length>4) c.appendChild(jnBtn('',open?'Fewer':(here.length-3)+' more',
        open?'Show three of the notes of '+jnDayTitle(day):'Show every note of '
          +jnDayTitle(day),(function(d){return function(){
            B.dtOpenDay=B.dtOpenDay===d?'':d;B.drawSoon();};})(day),'jn-dt-more'));
      if(!src.ro&&!ro){
        c.title=jnDayTitle(day)+': double-click to begin a note on this day';
        c.addEventListener('dblclick',(function(d){return function(e){
          if(e.target.closest('.jn-dt-chip')) return;
          B.takeOpen('text',jnDtSeed(src,d));};})(day));
      } else c.title=jnDayTitle(day);
      g.appendChild(c);
    }
    wrap.appendChild(g);
    if(!src.ro) jnDtTray(wrap,B,src,items,!ro);
    /* (design pass 7: by keys as by the pointer, as the Board's Alt+arrows
       move a note: Alt+Left and Alt+Right a day, Alt+Up and Alt+Down a
       week) */
    if(!src.ro&&!ro) wrap.addEventListener('keydown',function(e){
      var k=e.key,c=e.target&&e.target.closest&&e.target.closest('.jn-dt-chip.can');
      if(!c||!e.altKey||e.ctrlKey||e.metaKey||!/^Arrow/.test(k)) return;
      var g=jnFind(c.dataset.id,c.dataset.page),d=g?jnDtOf(g.note,src):'';
      if(!d) return;
      e.preventDefault();e.stopPropagation();
      var to=jnDayShift(d,k==='ArrowLeft'?-1:k==='ArrowRight'?1:k==='ArrowUp'?-7:7);
      if(to.slice(0,7)!==ym){
        jnPrefSet('dates-month',to.slice(0,7));}
      /* (every note of the day it goes to is shown, so that the keys stay on
         it: with nothing under them, Alt+Left is the browser's Back) */
      B.dtOpenDay=to;
      jnDo(g.page,[jnDtSetOp(g.note,src,to)]);
    });
    if(!src.ro&&!ro) jnDtDrag(B,wrap,src,function(at){
      var c=at.closest&&at.closest('.jn-dt-cell');
      if(c) return {el:c,d:c.dataset.date};
      var t=at.closest&&at.closest('.jn-dt-tray');
      return t?{el:t,d:''}:null;
    });
  }
  /* a chip dragged: `where(el)` the place under the pointer, {el, d} */
  function jnDtDrag(B,wrap,src,where){
    wrap.addEventListener('pointerdown',function(e){
      if(e.button!==0) return;
      var c=e.target.closest('.jn-dt-chip.can');
      if(!c||!wrap.contains(c)) return;
      var x0=e.clientX,y0=e.clientY,on=false,ghost=null,d=null,to=null;
      function start(){
        on=true;B.dragged=true;
        var r=c.getBoundingClientRect();
        ghost=c.cloneNode(true);ghost.classList.add('ghost');
        ghost.style.cssText+=';position:fixed;width:'+r.width+'px;left:'+r.left
          +'px;top:'+r.top+'px;margin:0;z-index:260;pointer-events:none;';
        B.host.appendChild(ghost);
        c.classList.add('drag');B.host.classList.add('jn-dragging');
        d={dx:x0-r.left,dy:y0-r.top};
      }
      function move(ev){
        if(!on){
          if(Math.abs(ev.clientX-x0)+Math.abs(ev.clientY-y0)<6) return;
          start();
        }
        ev.preventDefault();
        ghost.style.left=(ev.clientX-d.dx)+'px';ghost.style.top=(ev.clientY-d.dy)+'px';
        var at=document.elementFromPoint(ev.clientX,ev.clientY);
        var w=at&&wrap.contains(at)?where(at):null;
        $$('.over',wrap).forEach(function(k){if(!w||k!==w.el) k.classList.remove('over');});
        to=w;
        if(w) w.el.classList.add('over');
      }
      function up(ev){
        document.removeEventListener('pointermove',move,true);
        document.removeEventListener('pointerup',up,true);
        document.removeEventListener('pointercancel',up,true);
        if(!on) return;
        if(ghost&&ghost.parentNode) ghost.parentNode.removeChild(ghost);
        c.classList.remove('drag');B.host.classList.remove('jn-dragging');
        $$('.over',wrap).forEach(function(k){k.classList.remove('over');});
        setTimeout(function(){B.dragged=false;},0);
        if(!ev||ev.type!=='pointerup'||!to) return;
        var g=jnFind(c.dataset.id,c.dataset.page);
        if(!g||jnDtOf(g.note,src)===to.d) return;
        jnDo(g.page,[jnDtSetOp(g.note,src,to.d)]);
      }
      document.addEventListener('pointermove',move,true);
      document.addEventListener('pointerup',up,true);
      document.addEventListener('pointercancel',up,true);
    });
  }

  /* ---- Timeline ---- */
  function jnDtLine(wrap,top,B,page,src,to,items,ro){
    var zoom=jnPref('dates-zoom','week');
    if(['day','week','month'].indexOf(zoom)<0) zoom='week';
    var ppd={day:32,week:12,month:4}[zoom];
    top.appendChild(jnEl('span','jn-spring'));
    top.appendChild(jnKbSelect('jn-dt-zoom','Show','How much time the timeline '
      +'shows at once',[['day','Days'],['week','Weeks'],['month','Months']],zoom,
      function(v){jnPrefSet('dates-zoom',v);jnBoardsDraw();}));
    var rows=[];
    items.forEach(function(x){
      var a=jnDtOf(x.note,src);
      if(!a) return;
      var b=jnDtEnd(x.note,to);
      if(!jnDayMs(b)||jnDtDays(a,b)<0) b=a;
      rows.push({x:x,a:a,b:b});
    });
    rows.sort(function(p,q){return jnDayMs(p.a)-jnDayMs(q.a);});
    var today=jnDayToday();
    var lo=today,hi=today;
    rows.forEach(function(r){
      if(jnDtDays(r.a,lo)>0) lo=r.a;
      if(jnDtDays(hi,r.b)>0) hi=r.b;
    });
    /* from the Monday before, a fortnight of room each side */
    lo=jnDayShift(lo,-14);
    lo=jnDayShift(lo,-((new Date(jnDayMs(lo)).getDay()+6)%7));
    hi=jnDayShift(hi,zoom==='month'?60:21);
    var n=jnDtDays(lo,hi)+1;
    /* the days fill the width there is (190 px is the names down the
       side) */
    var avail=((B.main&&B.main.clientWidth)||0)-2*22-190-4;
    if(avail>n*ppd) ppd=avail/n;
    var W=n*ppd;
    var box=jnEl('div','jn-dt-line');
    var names=jnEl('div','jn-dt-names');
    names.appendChild(jnEl('div','jn-dt-nh',src.type?src.type.name:'Notes'));
    var sc=jnEl('div','jn-dt-scroll');
    var track=jnEl('div','jn-dt-track');track.style.width=W+'px';
    track.dataset.lo=lo;track.dataset.ppd=String(ppd);
    /* the scale: months over days or weeks */
    var head=jnEl('div','jn-dt-scale');
    for(var i=0;i<n;i++){
      var day=jnDayShift(lo,i),dm=new Date(jnDayMs(day));
      /* the first day's month is named only with room before the next
         month's name (72 px), or the two are printed over each other */
      if(dm.getDate()===1||(i===0&&(new Date(dm.getFullYear(),dm.getMonth()+1,0)
         .getDate()-dm.getDate()+1)*ppd>=72)){
        var mk=jnEl('span','jn-dt-mon',jnMonthName(dm.getMonth()).slice(0,3)+' '
          +dm.getFullYear());
        mk.style.left=(i*ppd)+'px';head.appendChild(mk);
      }
      var tick=zoom==='day'||(zoom==='week'&&dm.getDay()===1)
        ||(zoom==='month'&&dm.getDate()===1);
      if(tick){
        var t=jnEl('span','jn-dt-tick'+(dm.getDay()===0||dm.getDay()===6?' wkend':''),
          zoom==='month'?'':String(dm.getDate()));
        t.style.left=(i*ppd)+'px';head.appendChild(t);
      }
    }
    track.appendChild(head);
    var tline=jnEl('div','jn-dt-now');
    tline.style.left=(jnDtDays(lo,today)*ppd+ppd/2)+'px';
    tline.title='Today';
    track.appendChild(tline);
    rows.forEach(function(r){
      var nm=jnEl('button','jn-dt-name',jnName(r.x.note));nm.type='button';
      nm.title='Open “'+jnName(r.x.note)+'”';
      nm.addEventListener('click',function(){
        if(typeof jnOpenBest==='function') jnOpenBest(r.x.page,r.x.note.id);
        else jnOpen(r.x.page,r.x.note.id);});
      names.appendChild(nm);
      var lane=jnEl('div','jn-dt-lane');
      var can=!ro&&!src.ro,bar=jnEl('div','jn-dt-bar'+(can?' can':''));
      bar.dataset.id=r.x.note.id;bar.dataset.page=r.x.page;
      bar.dataset.a=r.a;bar.dataset.b=r.b;
      jnPaint(bar,r.x.note.color||(src.type&&src.type.color)||'');
      bar.style.left=(jnDtDays(lo,r.a)*ppd)+'px';
      bar.style.width=Math.max(ppd,(jnDtDays(r.a,r.b)+1)*ppd)+'px';
      bar.appendChild(jnEl('span','jn-dt-bar-t',jnName(r.x.note)));
      bar.tabIndex=0;bar.setAttribute('role','button');
      bar.title=jnName(r.x.note)+': '+jnDayTitle(r.a,true)
        +(r.b!==r.a?' to '+jnDayTitle(r.b,true):'')
        +(!can?': press to open the note'
          :'. Drag the bar to move the dates'+(to?', or an end of the bar '
          +'to change that date':'')+' (Alt+Left and Alt+Right'
          +(to?'; with Shift, the end':'')+')');
      if(can&&to){
        bar.appendChild(jnEl('span','jn-dt-end l'));
        bar.appendChild(jnEl('span','jn-dt-end r'));
      }
      lane.appendChild(bar);
      track.appendChild(lane);
    });
    if(!rows.length){
      var e=jnEl('p','jn-none-s jn-dt-empty','No note has '+src.say+' yet'
        +(src.ro?'':'. Drag a note from under the timeline onto the timeline'));
      track.appendChild(e);
    }
    sc.appendChild(track);
    box.appendChild(names);box.appendChild(sc);
    wrap.appendChild(box);
    if(!src.ro) jnDtTray(wrap,B,src,items,!ro);
    /* the day it was scrolled to (a drag redraws it: it stays where it
       was), else today a third of the way in */
    setTimeout(function(){
      /* (design pass 53: where a bar is too short for its note's name, the
         bars say no names -- "Rer..." and "Bo..." beside the names in full
         down the side, and one bar named among bare ones; a bar's name and
         dates are on it as it is pointed at. Once laid out) */
      var bts=$$('.jn-dt-bar-t',track);
      if(bts.some(function(t){return t.scrollWidth>t.clientWidth+1;}))
        bts.forEach(function(t){t.hidden=true;});
      var at=B.dtLeft&&jnDayMs(B.dtLeft)?jnDtDays(lo,B.dtLeft)*ppd
        :jnDtDays(lo,today)*ppd-sc.clientWidth/3;
      sc.scrollLeft=Math.max(0,at);
      sc.addEventListener('scroll',function(){
        B.dtLeft=jnDayShift(lo,Math.round(sc.scrollLeft/ppd));});
    },0);
    if(!ro&&!src.ro) jnDtLineDrag(B,wrap,track,src,to,ppd,lo);
    /* a press on a bar that is not moved opens its note (one that can be
       moved opens it as the press ends, below) */
    else track.addEventListener('click',function(e){
      var bar=jnDtUnder(e).closest('.jn-dt-bar');
      if(!bar) return;
      if(typeof jnOpenBest==='function') jnOpenBest(bar.dataset.page,bar.dataset.id);
      else jnOpen(bar.dataset.page,bar.dataset.id);
    });
    /* (design pass 7: a bar by keys -- Enter opens its note; Alt+Left and
       Alt+Right move both its dates a day, with Shift its end alone) */
    track.addEventListener('keydown',function(e){
      var bar=e.target&&e.target.closest&&e.target.closest('.jn-dt-bar');
      if(!bar) return;
      var g=jnFind(bar.dataset.id,bar.dataset.page);
      if(!g) return;
      if((e.key==='Enter'||e.key===' ')&&!e.altKey){
        e.preventDefault();e.stopPropagation();
        if(typeof jnOpenBest==='function') jnOpenBest(g.page,g.note.id);
        else jnOpen(g.page,g.note.id);
        return;
      }
      if(ro||src.ro||!e.altKey||(e.key!=='ArrowLeft'&&e.key!=='ArrowRight')) return;
      e.preventDefault();e.stopPropagation();
      var n=e.key==='ArrowLeft'?-1:1,a=bar.dataset.a,b=bar.dataset.b;
      if(e.shiftKey){
        if(!to) return;
        b=jnDayShift(b,n);
        if(jnDtDays(a,b)<0) return;
        jnDo(g.page,[jnDtSetOp(g.note,src,undefined,to,b)]);
      } else jnDo(g.page,[jnDtSetOp(g.note,src,jnDayShift(a,n),to,
        jnDtEnd(g.note,to)?jnDayShift(b,n):undefined)]);
    });
  }
  /* what a press on the timeline is on: the line of today is over the bars,
     and a press on it is on the bar under it */
  function jnDtUnder(e){
    return e.target.classList.contains('jn-dt-now')
      &&document.elementsFromPoint(e.clientX,e.clientY)[1]||e.target;
  }
  /* a bar moved or stretched, or a note from the tray put on the timeline.
     A note with no end is moved without getting one; one put there with an
     end already keeps it */
  function jnDtLineDrag(B,wrap,track,src,to,ppd,lo){
    wrap.addEventListener('pointerdown',function(e){
      if(e.button!==0) return;
      var t=jnDtUnder(e),bar=t.closest('.jn-dt-bar.can'),chip=t.closest('.jn-dt-chip.can');
      if(!bar&&!chip) return;
      var el=bar||chip,x0=e.clientX,y0=e.clientY,on=false,ghost=null,
        how=bar?(t.classList.contains('l')?'l':t.classList.contains('r')
          ?'r':'move'):'put';
      var left0=bar?parseFloat(bar.style.left):0,w0=bar?parseFloat(bar.style.width):0,
        da=0,db=0,at=null;
      function start(){
        on=true;B.dragged=true;
        if(chip){
          var r=chip.getBoundingClientRect();
          ghost=chip.cloneNode(true);ghost.classList.add('ghost');
          ghost.style.cssText+=';position:fixed;width:'+r.width+'px;left:'+r.left
            +'px;top:'+r.top+'px;margin:0;z-index:260;pointer-events:none;';
          B.host.appendChild(ghost);
        }
        el.classList.add('drag');B.host.classList.add('jn-dragging');
      }
      function move(ev){
        if(!on){
          if(Math.abs(ev.clientX-x0)+Math.abs(ev.clientY-y0)<5) return;
          start();
        }
        ev.preventDefault();
        var dd=Math.round((ev.clientX-x0)/ppd);
        if(how==='move'){da=db=dd;bar.style.left=(left0+dd*ppd)+'px';}
        else if(how==='l'){
          da=Math.min(dd,Math.round(w0/ppd)-1);db=0;
          bar.style.left=(left0+da*ppd)+'px';bar.style.width=(w0-da*ppd)+'px';
        } else if(how==='r'){
          da=0;db=Math.max(dd,1-Math.round(w0/ppd));
          bar.style.width=(w0+db*ppd)+'px';
        } else {
          ghost.style.left=(ev.clientX-10)+'px';ghost.style.top=(ev.clientY-10)+'px';
          var r=track.getBoundingClientRect();
          at=ev.clientX>=r.left&&ev.clientX<=r.right&&ev.clientY>=r.top
            &&ev.clientY<=r.bottom?jnDayShift(lo,Math.floor((ev.clientX-r.left)/ppd)):null;
          track.classList.toggle('over',!!at);
        }
      }
      function up(ev){
        document.removeEventListener('pointermove',move,true);
        document.removeEventListener('pointerup',up,true);
        document.removeEventListener('pointercancel',up,true);
        if(!on){
          if(bar&&ev&&ev.type==='pointerup'){
            if(typeof jnOpenBest==='function') jnOpenBest(bar.dataset.page,bar.dataset.id);
            else jnOpen(bar.dataset.page,bar.dataset.id);
          }
          return;
        }
        if(ghost&&ghost.parentNode) ghost.parentNode.removeChild(ghost);
        el.classList.remove('drag');B.host.classList.remove('jn-dragging');
        track.classList.remove('over');
        setTimeout(function(){B.dragged=false;},0);
        var g=jnFind(el.dataset.id,el.dataset.page);
        if(!g||!ev||ev.type!=='pointerup'){jnBoardsDraw();return;}
        if(how==='put'){
          if(at) jnDo(g.page,[jnDtSetOp(g.note,src,at,to,
            to&&!jnDtEnd(g.note,to)?at:undefined)]);
          return;
        }
        if(!da&&!db){jnBoardsDraw();return;}
        var a=jnDayShift(bar.dataset.a,da),
          b=how==='move'&&!jnDtEnd(g.note,to)?undefined:jnDayShift(bar.dataset.b,db);
        jnDo(g.page,[jnDtSetOp(g.note,src,a,to,to?b:undefined)]);
      }
      document.addEventListener('pointermove',move,true);
      document.addEventListener('pointerup',up,true);
      document.addEventListener('pointercancel',up,true);
    });
    /* a bar's own click is the pointer's up: not the card's click again */
    track.addEventListener('click',function(e){e.stopPropagation();});
  }
