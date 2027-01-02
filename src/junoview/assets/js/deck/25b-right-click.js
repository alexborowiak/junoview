/* 25b-right-click.js: the right-click menus of a slide, what is in them and
   how a menu that is a list looks and works. Part of the deck editor's
   single IIFE (see 00-page.js); it does not parse on its own. */
  /* ---- A menu that is a list ----
     One row a line: an icon, the name, its keys at the right, a tick on
     what is on. A thin line parts one group from the next. Rows that
     belong together and are wanted less often stand behind one row, which
     opens them beside it (a flyout). A row says what it does by itself, so
     a heading is kept for rows that need one. The menu is as wide as its
     longest row, and nothing in it is stretched. */
  function cmMenu(id,cls){
    var m=document.createElement('div');
    m.className='sh-menu cm-list'+(cls?' '+cls:'');m.id=id;
    m.setAttribute('role','menu');
    m.addEventListener('pointerover',cmOver);
    /* a flyout is placed on the window, so it goes when the menu scrolls
       under it */
    m.addEventListener('scroll',function(){
      if(!$('.cm-fly.cm-under',m)) cmFlyShut(m);});
    return m;
  }
  /* A row of the menu `m`, not in it yet. The icon is trusted markup (a
     bic() name, or an svg of its own); the name stays text, since it can
     be a section's or an object's. */
  function cmRow(m,label,keys,fn,title,icon){
    var b=document.createElement('button'),w=document.createElement('span');
    b.type='button';b.className='dbtn vw-opt';
    b.setAttribute('role','menuitem');
    b.innerHTML=(icon&&(icon.charAt(0)==='<'?icon:bic(icon)))
      ||'<span class="cm-noic"></span>';
    w.className='cm-w';w.textContent=label;b.appendChild(w);
    if(keys){
      var k=document.createElement('kbd');
      k.textContent=keys;b.appendChild(k);
    }
    if(title) b.title=title;
    if(fn) b.addEventListener('click',function(e){
      e.stopPropagation();if(!b._stay) overlayDrop(m);fn();});
    return b;
  }
  /* a row that is on or off: a tick at its end */
  function cmOn(b,on){
    if(!b) return b;
    b.classList.toggle('on',!!on);
    b.setAttribute('role','menuitemcheckbox');
    b.setAttribute('aria-checked',String(!!on));
    return b;
  }
  /* rows into a menu or a flyout, a line between them and what is above */
  function cmGroup(host,rows,head){
    if(!rows.length) return;
    var last=host.lastElementChild;
    if(last&&!last.classList.contains('hd-lab')){
      var ln=document.createElement('div');
      ln.className='cm-line';ln.setAttribute('role','separator');
      host.appendChild(ln);
    }
    if(head) menuHead(host,head);
    rows.forEach(function(r){host.appendChild(r);});
  }
  /* A row that opens more beside it, and the list it opens: both go into
     the menu, one after the other. `fill` makes the list the first time it
     is opened, for rows that are costly or seldom looked at; `say` is what
     is chosen in it now. */
  function cmFly(m,label,icon,fill,say){
    var b=cmRow(m,label,say,null,null,icon),f=document.createElement('div');
    b.classList.add('cm-flyt');
    if(say) b.classList.add('cm-said');
    b.setAttribute('aria-haspopup','menu');
    b.setAttribute('aria-expanded','false');
    f.className='cm-list cm-fly';f.hidden=true;
    f.setAttribute('role','menu');f.setAttribute('aria-label',label);
    b._fill=fill||null;
    /* Enter on the row, a click with no pointer in it, goes into the list */
    b.addEventListener('click',function(e){
      e.stopPropagation();cmFlyOpen(b,!e.detail);});
    return [b,f];
  }
  /* Where the sections of a menu go. `secs` holds the rows by section;
     `plan` is a list of groups, parted by lines, and a group a list of
     what stands in it: a section by its name, its rows in sight, or
     {fly,ic,of}, a flyout of the sections named. A flyout with one row in
     it is that row (not with `keep`: the row's words need the flyout's
     name), and one with none is not there. The sections in `run` stand
     together, with no line between them; `say` is what is chosen now. A
     section with no place in the plan comes last, so no row is lost. */
  function cmLay(m,secs,plan){
    var left=Object.keys(secs);
    function placed(k){left=left.filter(function(x){return x!==k;});}
    plan.forEach(function(group){
      var out=[];
      group.forEach(function(e){
        if(typeof e==='string'){
          placed(e);out=out.concat(secs[e]||[]);return;}
        e.of.forEach(placed);
        var of=e.of.filter(function(k){return secs[k]&&secs[k].length;});
        if(e.run){
          var all=of.filter(function(k){return e.run.indexOf(k)>=0;}).reduce(
            function(l,k){return l.concat(secs[k]);},[]);
          of=of.filter(function(k){return e.run.indexOf(k)<0;});
          if(all.length){secs[e.fly]=all;of.unshift(e.fly);}
        }
        if(!of.length) return;
        if(!e.keep&&of.length===1&&secs[of[0]].length===1){
          out.push(secs[of[0]][0]);return;}
        var fl=cmFly(m,e.fly,e.ic,null,e.say);
        of.forEach(function(k){
          cmGroup(fl[1],secs[k],secs[k].length>1?CM_HEADS[k]:'');});
        out=out.concat(fl);
      });
      cmGroup(m,out);
    });
    left.forEach(function(k){cmGroup(m,secs[k]);});
  }
  /* the sections whose rows do not say by themselves what they are about */
  var CM_HEADS={autofit:'AutoFit',pins:'Pinned to',moveto:'Move to'};
  /* the maker of a menu's rows by section */
  function cmSecs(m){
    var secs={},now=[];
    return {all:secs,
      sec:function(name){now=secs[name]=secs[name]||[];},
      row:function(label,keys,fn,title,icon){
        var b=cmRow(m,label,keys,fn,title,icon);
        now.push(b);
        return b;}};
  }
  /* A small menu of one list, opened at a press or under a button. */
  function cmList(id,cls,head){
    var old=document.getElementById(id); if(old) old.remove();
    var m=cmMenu(id,cls);
    if(head) menuHead(m,head);
    return {m:m,
      row:function(label,fn,title,icon,keys){
        var b=cmRow(m,label,keys,fn,title,icon);
        m.appendChild(b);
        return b;},
      fly:function(label,icon,fill,say){
        cmFly(m,label,icon,fill,say).forEach(function(n){m.appendChild(n);});},
      group:function(rows,head){cmGroup(m,rows,head);},
      open:function(ev){floatAt(m,ev);}};
  }
  /* ---- Flyouts ----
     Open under the mouse after a moment, on a press, and with Right from
     the keyboard; only one is open at a time. The moment is longer while
     one is open, so a mouse on its way into it may cross another row. */
  var cmFlyT=null;
  function cmOver(e){
    if(e.pointerType==='touch') return;
    var m=e.currentTarget,t=e.target;
    clearTimeout(cmFlyT);
    if(!t||!t.closest||t.closest('.cm-fly')) return;
    var b=t.closest('.cm-flyt'),open=m.querySelector('.cm-fly:not([hidden])');
    if(b?b.getAttribute('aria-expanded')==='true':!open) return;
    cmFlyT=setTimeout(function(){
      if(!m.isConnected) return;
      if(b) cmFlyOpen(b); else cmFlyShut(m);
    },open?230:70);
  }
  function cmFlyOpen(b,focus){
    clearTimeout(cmFlyT);
    var m=b.closest('.sh-menu'),f=b.nextElementSibling;
    if(!m||!f) return;
    if(f.hidden){
      cmFlyShut(m);
      if(b._fill){var fill=b._fill;b._fill=null;fill(f);}
      f.hidden=false;b.setAttribute('aria-expanded','true');
      cmFlyPlace(b,f,m);
    }
    if(focus){
      var r=f.querySelector('button:not([disabled])');
      if(r) r.focus();
    }
  }
  function cmFlyShut(m){
    clearTimeout(cmFlyT);
    $$('.cm-fly',m).forEach(function(f){
      if(f.hidden) return;
      f.hidden=true;f.classList.remove('cm-under');
      f.previousElementSibling.setAttribute('aria-expanded','false');
    });
  }
  /* beside the menu, level with its row: at the right, else at the left,
     and under the row in a window too narrow for either */
  function cmFlyPlace(b,f,m){
    var r=b.getBoundingClientRect(),mr=m.getBoundingClientRect(),
      vw=Math.min(document.documentElement.clientWidth||window.innerWidth,
        document.body.clientWidth||Infinity),
      vh=window.innerHeight,w=f.offsetWidth,h=f.offsetHeight,x=mr.right-3;
    if(x+w>vw-6) x=mr.left+3-w;
    if(x<6){f.classList.add('cm-under');menuFitUp(m);return;}
    f.style.left=x+'px';
    f.style.top=Math.max(6,Math.min(r.top-6,vh-6-h))+'px';
  }
  /* Right goes into a flyout, Left and Escape come out of it. True when the
     key was theirs. */
  function cmFlyKey(e,m){
    var a=document.activeElement,k=e.key;
    if(!m||!a||!m.contains(a)||!m.classList.contains('cm-list')) return false;
    var f=a.closest('.cm-fly');
    if(k==='ArrowRight'&&a.classList.contains('cm-flyt')) cmFlyOpen(a,true);
    else if(f&&(k==='ArrowLeft'||k==='Escape')){
      cmFlyShut(m);f.previousElementSibling.focus();
    } else return false;
    e.preventDefault();e.stopPropagation();
    return true;
  }
  /* Is the key the open menu's own: one that moves in it or presses a row,
     one typed in a field of it, the first letter of the box that the page's
     menu can begin (55, data-types), or Shift or Ctrl by itself? Any other
     acts on the page, and the menu, which is about the page as it was, goes
     (55 floatAt): Delete would leave it up for an object that is gone. */
  function cmOwnKey(e,m){
    var a=document.activeElement,k=e.key,inn=!!a&&m.contains(a);
    if(/^(Shift|Control|Alt|AltGraph|Meta|OS|CapsLock|Dead|Unidentified)$/
      .test(k)) return true;
    if(inn&&(a.isContentEditable
       ||/^(input|select|textarea)$/i.test(a.tagName))) return true;
    if(e.ctrlKey||e.metaKey||e.altKey) return false;
    if(k==='ArrowUp'||k==='ArrowDown') return true;
    if(inn&&/^(Enter| |Tab|Home|End|Arrow.*)$/.test(k)) return true;
    return k.length===1&&k!==' '&&!!$('[data-types]',m)
      &&!$('.cm-fly:not([hidden])',m);
  }

  /* ---- An object's menu ----
     The catalogue first: every row that applies to what is selected, in
     named sections. Then a plan puts the sections in their places. What is
     done most is in sight; the rest is one flyout away, and no row is
     lost. */
  var CM_ONE=[
    ['edit'],
    ['note','table','chart','diagram','equation','code','drawing','source',
     'picture','caption','alt','filesize','keep','reference','weblink',
     'comment'],
    [{fly:'Text box',ic:'text',of:['autofit','pages','style']},
     {fly:'Animate',ic:'appear',of:['moves','ties','swap']},
     {fly:'Arrange',ic:'front',of:['group','order','lock']},
     {fly:'Copy to other slides',ic:'copy',of:['repeat']},
     {fly:'Clones and links',ic:'link',of:['clones','links']},
     {fly:'More',ic:'menu',
      of:['match','who','paste','select','history','pins']}]];
  var CM_SEVERAL=[
    ['group',{fly:'Line up',ic:'align',of:['lineup','gaps','tidy']},
     {fly:'Line up with the page',ic:'pagep',of:['place']},
     {fly:'Same size',ic:'expand',of:['same']},
     {fly:'Merge shapes',ic:'unite',of:['merge']},
     {fly:'Order',ic:'front',of:['order','lock']}],
    ['edit'],
    ['caption'],
    [{fly:'Animate',ic:'appear',of:['moves','ties','swap']},
     {fly:'Copy to other slides',ic:'copy',of:['repeat']},
     {fly:'Clones and links',ic:'link',of:['clones','links']},
     {fly:'More',ic:'menu',run:['comment','alt','filesize','keep','drawing'],
      of:['comment','alt','filesize','keep','drawing','match','who','paste',
        'select']}]];
  /* some cells picked in a table: what they take, then the table's */
  var CM_CELLS=[
    ['cells'],['table'],
    [{fly:'The whole table',ic:'table',
      of:['edit','caption','alt','weblink','comment']}]
      .concat(CM_ONE[2].slice(1))];
  /* dry builds the same menu and returns it unshown, so the command
     search can list its rows (58-command-search.js) */
  function openCanvasMenu(layer,s,ev,dry){
    if(!selIdxs().length) return openPageMenu(layer,s,ev,dry);
    var old=$('#canvas-menu'); if(old&&!dry) old.remove();
    var m=cmMenu('canvas-menu'),b=cmSecs(m),sel=selIdxs(),
      an=(pres.slides[cur]||{}).annots||[];
    var c={m:m,sec:b.sec,row:b.row,ev:ev,dry:!!dry,at:cmAt(layer,ev),
      sel:sel,an:an,n:sel.length,one:sel.length===1?an[sel[0]]||null:null,
      cells:sel.length===1&&!dry?tblBlock():null};
    if(c.cells) sevCells(c); else if(c.n>1) sevTop(c);
    cmEditRows(c);
    /* a linked note's own rows (59d) */
    if(typeof jnObjRows==='function') jnObjRows(c.sec,c.row);
    cmTableRows(c);cmChartRows(c);cmEquationRows(c);cmDrawnRows(c);
    cmPictureRows(c);cmCaptionRows(c);cmTextRows(c);
    if(c.one){
      c.sec('weblink');
      c.row(c.one.link?'Change the web link':'Add a web link','',
        function(){setObjLink(sel[0]);},
        'Clicking the object while presenting opens a page or slide','link');
      if(c.one.link) c.row('Remove the web link','',function(){
        delete c.one.link;markDirty();renderSlide();
        toast('Link removed');},null,'unlink');
    }
    /* a comment on what was clicked (63) */
    if(typeof cmtMenuRows==='function') cmtMenuRows(c.sec,c.row,c.at);
    cmMoveRows(c);cmTieRows(c);cmSwapRows(c);
    cmArrangeRows(c);cmRepeatRows(c);cmCloneRows(c);cmMoreRows(c);
    var plan=c.cells?CM_CELLS:c.n>1?CM_SEVERAL:CM_ONE;
    if(isLogbook()) cmDocument(b.all,c);
    cmLay(m,b.all,plan);
    if(dry){m.removeAttribute('id');return m;}
    floatAt(m,ev);
    if(m._sync) sevSync();
  }
  /* the press, in page percentages; the middle of the page for a menu
     opened from the Layers panel */
  function cmAt(layer,ev){
    return ev.target&&ev.target.closest&&ev.target.closest('.sp-row')
      ?{x:50,y:50}:pctPoint(layer,ev);
  }
  /* A logbook is a document: no clicks, no other slides, no pages of a
     box, and nobody it is hidden from (but for an object already marked).
     A picture in line with the words is placed by them. */
  function cmDocument(secs,c){
    var out=['repeat','pages','moves','swap'],
      its=c.sel.map(function(i){return c.an[i]||{};});
    if(!its.some(function(a){return a.priv||hohOf(a);})) out.push('who');
    if(its.some(function(a){return a.wrap==='inline';}))
      out.push('group','order','lock','pins');
    out.forEach(function(k){delete secs[k];});
  }
  function cmEditRows(c){
    c.sec('edit');
    if(!c.cells){
      c.row('Cut','Ctrl+X',function(){cutSel();},null,'cut');
      c.row('Copy','Ctrl+C',function(){
        var n=copySel();
        if(n) toast(n+' object'+(n===1?'':'s')+' copied');},null,'copy');
      cmPasteRows(c.sec,c.row,c.at,'edit','paste');
      c.sec('edit');
    }
    c.row('Duplicate','Ctrl+D',function(){duplicateSel();},
      'A copy beside the original','pages');
    /* offered when something selected has a source to leave behind */
    if(c.sel.some(function(i){return hasContext(c.an[i]);}))
      c.row('Duplicate without the notebook link','Ctrl+Shift+D',function(){
        duplicateSel(1);},'A copy that stays as it is when the notebook '
        +'changes','unlink');
    /* the look on its own, as PowerPoint's Ctrl+Shift+C and V */
    c.row('Copy look','Ctrl+Shift+C',function(){
      if(copyLook())
        toast('Look copied. Ctrl+Shift+V pastes it');},
      'Copy the font, colours and lines','palette');
    /* Ctrl+Shift+V pastes whichever was copied last, a look or an object,
       so only that row shows the keys */
    if(lookBuf)
      c.row('Paste look',lookStamp>objStamp?'Ctrl+Shift+V':'',function(){
        var nl=pasteLook();
        if(nl) toast('Look pasted onto '+nl+' object'+(nl===1?'':'s'));},null,'brush');
    c.row('Delete','Del',function(){deleteSel();},null,'trash');
  }
  /* Paste, into the section `first`, and the other ways to paste, into
     `rest`: there when something of Junoview's was copied. With nothing of
     its own, Paste goes through Home's, which asks the clipboard: what
     another program copied is not known until then, so it is never
     greyed. */
  function cmPasteRows(sec,row,at,first,rest){
    sec(first);
    if(cellClip){
      /* the notebook figure copied last, in this page (and when it cannot
         be placed, it says why, as Ctrl+V does) */
      var w=cellClip.kind==='figure'||!cellClip.kind?'figure':'cell';
      row('Paste '+w,'Ctrl+V',function(){
        if(!pasteCellClip(cellClip)) cellNotHere(cellClip,false);},
        cellClip.title||cellClip.ref,'paste');
      sec(rest);
      row('Paste '+w+' here','Ctrl+Alt+V',function(){
        if(!pasteCellClip(cellClip,'here',at)) cellNotHere(cellClip,false);},
        null,'locate');
      return;
    }
    if(!clipBuf.length){
      row('Paste','Ctrl+V',function(){clipBtn('paste');},null,'paste');
      return;
    }
    row('Paste','Ctrl+V',function(){pasteBuf('auto');},null,'paste');
    sec(rest);
    row('Paste here','Ctrl+Alt+V',function(){pasteBuf('here',at);},
      'Paste where you right-clicked','locate');
    row('Paste in place',lookBuf&&lookStamp>objStamp?'':'Ctrl+Shift+V',
      function(){pasteBuf('place');},'Paste in the same place as the original',
      'paste');
    if(clipLinked())
      row('Paste with links','',function(){pasteBuf('auto',null,true);},
        'Keep the links the original has','link');
  }
  /* a table's rows and columns press the ribbon's own buttons, so the
     picked cell says where */
  function cmTableRows(c){
    var a=c.one; if(!a) return;
    if(a.k==='table'){
      var p=tblPick(a);
      c.sec('table');
      /* (Remove takes every row or column the picked cells are in) */
      var many=function(k,lo,hi){
        var n=p?p[hi]-p[lo]+1:1;
        return 'Remove '+(n>1?n+' '+k+'s':k);};
      /* (named as a logbook's table menu names them, 57n2) */
      (p?[['row','Add row above','up'],
        ['#fmt-tbl-rowplus','Add row below','down'],
        ['col','Add column left','prev'],
        ['#fmt-tbl-colplus','Add column right','next']]
       :[['#fmt-tbl-rowplus','Add row','plus'],
        ['#fmt-tbl-colplus','Add column','plus']]).concat([
       ['#fmt-tbl-rowminus',many('row','r0','r1'),'minus'],
       ['#fmt-tbl-colminus',many('column','c0','c1'),'minus']])
        .forEach(function(t){
          if(t[0]==='row'||t[0]==='col'){
            c.row(t[1],'',function(){tblAddBefore(t[0]);},null,t[2]);return;}
          var tb=$(t[0]);
          if(tb&&!tb.disabled) c.row(t[1],'',function(){tb.click();},
            null,t[2]);
        });
      if(p&&p.one){
        if(!c.cells) c.row('Fill this cell','',function(){
          tblFillMenu(menuSpot(c.ev.clientX,c.ev.clientY));},
          'A colour, picture or pattern behind the words','fill');
        if(tableMergeAt(a,p.r0,p.c0)) c.row('Unmerge the cell','',function(){
          tblApply(function(t){tableUnmerge(t,p.r0,p.c0);});},
          null,'cellsplit');
      }
      c.row('Column types','',function(){window.SemDeckTable.pane(true);},
        'What each column holds: numbers, units, totals','table');
    }
    /* a table, or a frame showing a table card, can become a chart */
    if(a.k!=='chart'&&window.SemDeckChart.dataOf(a)){
      c.sec('table');
      c.row('Turn into a chart','',function(){
        var data=window.SemDeckChart.dataOf(a);
        if(!data){toast('Could not read numbers out of this table');return;}
        var na=window.SemDeckChart.place(data,{
          x:Math.min(64,(a.x||10)+6),y:Math.min(60,(a.y||10)+6),
          ref:a.k==='cell'?a.ref:null});
        if(!na) return;
        var lc=stage.querySelector('.annot-layer');
        if(lc) selectAnnot(lc,pres.slides[cur].annots.indexOf(na));
        toast('Chart added');},
        'A bar chart that follows the table','plots');
    }
  }
  function cmChartRows(c){
    var a=c.one; if(!a||a.k!=='chart') return;
    /* the step of it that is on the slide (47c) */
    var v=chsView(a);
    function drawn(){
      chsWrite(v);markDirty();renderSlide();chartPaneSync(true);}
    c.sec('chart');
    /* sixteen types are a gallery, not a list of rows */
    c.row('Chart type','',function(){
      chartGalleryPop(c.ev,chartKindKey(v),function(k){
        chartSetKind(v,k);drawn();});},null,'plots');
    /* the one bar that was clicked, picked out of the rest */
    var mk=chartMarkAt(v,pres.slides[cur],c.ev);
    if(mk){
      var cols=(v.series[mk.si]||{}).cols;
      c.row('Colour this '+chartMarkWord(chartKind(v)),'',function(){
        chartMarkPick(v,mk.si,mk.c,c.ev);},
        '\u201c'+mk.c+'\u201d in a colour of its own','palette');
      if(cols&&cols[mk.c]) c.row('Same colour as the rest','',function(){
        chartMarkSet(v,mk.si,mk.c,'');drawn();},null,'undo');
    }
    c.row('Edit numbers','',function(){
      window.SemDeckChart.dataDlg(c.sel[0]);},
      a.ref?'This unlinks the chart from its table':null,'pen');
    c.row('Chart options','',function(){window.SemDeckChart.pane(true);},
      'Axes, labels, trend lines and colours','settings');
    /* asked of what is drawn, so the row says what it does for a chart
       that has no legend by itself */
    var ns=chartShownSeries(v).length,leg=chartLegendOn(v,ns);
    c.row(leg?'Hide the legend':'Show the legend','',function(){
      chartLegendSet(v,ns,leg?'':'bottom');drawn();},null,'eye');
    /* re-reads the numbers, as the chart panel's button does */
    if(a.ref) c.row('Refresh from the table','',function(){
      window.SemDeckChart.refreshNow(a);},null,'reload');
  }
  function cmEquationRows(c){
    var a=c.one; if(!a) return;
    c.sec('equation');
    if(typeof isMaths==='function'&&isMaths(a))
      c.row('Edit the equation','',function(){
        if(window.SemDeckEquation) window.SemDeckEquation(c.sel[0]);},
        null,'maths');
    if(refIsEq(a)){
      var on=eqNumbered({s:pres.slides[cur],idx:[c.sel[0]]});
      c.row(on?'Take the number off':'Number the equation','',eqNumberDo,
        on?null:'So that other text can refer to the equation','numbers');
    }
  }
  /* what is drawn from text: a Mermaid diagram, a code box that holds one,
     an animated drawing; and freehand strokes joined or taken apart */
  function cmDrawnRows(c){
    var a=c.one,i=c.sel[0];
    if(a&&isMmd(a)){
      c.sec('diagram');
      c.row('Edit the diagram','',function(){mmdEdit(i);},null,'diagram');
      c.row('Text as a code box','',function(){mmdToCode(i);},
        'Put the diagram’s Mermaid text in a code box below','code');
    } else if(a&&isFilm(a)){
      c.sec('drawing');
      c.row('Play and change','',function(){flmEdit(i);},
        'Open the drawing’s sliders and code','drawing');
      c.row('Another drawing','',function(){fpkOpen({over:a});},
        'Pick a different drawing','swap');
      c.row('Save as GIF','',function(){flmGifSave(a,pres.slides[cur]);},
        'A moving picture you can use anywhere','download');
    } else if(a&&a.k==='code'&&mmdLooks(a.text)){
      c.sec('diagram');
      c.row('Draw as a diagram','',function(){mmdFromCode(i);},
        'Put the diagram in place of the code','diagram');
    }
    if(a&&a.k==='code'&&!isLogbook()&&!isStarboard()){
      c.sec('code');
      c.row('Walkthrough','',function(){cwPane(true);},
        'Light up a few lines on each click','stagger');
    }
    var drw=c.sel.filter(function(k){return c.an[k]&&c.an[k].k==='draw';});
    c.sec('drawing');
    if(drw.length>1)
      c.row('Join into one drawing','',function(){
        var at=penJoin(pres.slides[cur],drw);
        if(at<0) return;
        renderSlide();
        var l=stage.querySelector('.annot-layer');
        if(l) selectAnnot(l,at);
        toast('Joined '+drw.length+' drawings into one');},null,'group');
    else if(drw.length===1&&Array.isArray(c.an[drw[0]].more)
        &&c.an[drw[0]].more.length)
      c.row('Split into strokes','',function(){
        var n=penSplit(pres.slides[cur],drw[0]);
        if(n){renderSlide();toast('Split into '+n+' drawings');}},
        'Each stroke becomes a drawing of its own','ungroup');
  }
  function cmPictureRows(c){
    /* where a notebook's figure is from */
    if(c.one&&c.one.k==='cell'&&c.one.ref){
      c.sec('source');
      c.row('Where the figure came from','',function(){showProvPane();},
        'The notebook and cell the figure was made in','tree');
    }
    /* Alt text is on this menu and nowhere on the ribbon: it is for one
       kind of object, and this menu knows what was clicked */
    var alt=altSelIdxs();
    if(alt.length){
      var a0=c.an[alt[0]]||{};
      c.sec('alt');
      var b=c.row('Alt text','',function(){setAltText(alt);},
        'Say what the picture shows, for people who cannot see it',
        'alttext');
      if(alt.length===1&&(a0.alt||a0.dec)) cmOn(b,true);
    }
    var pics=c.sel.filter(function(i){
      return c.an[i]&&c.an[i].k==='image';});
    if(c.one&&picCanChange(c.one)){
      c.sec('picture');
      c.row('Change the picture','',function(){picChange(c.sel[0]);},
        'Put another picture in its place','swap');
    }
    if(pics.length){
      c.sec('filesize');
      c.row(pics.length>1?'Make the files smaller':'Make the file smaller','',
        function(){picSmallAsk('sel');},
        'Fewer pixels, so the presentation saves and sends faster','image');
    }
    /* a project's picture: into a folder or an album, and its notes as its
       caption (57y2) */
    if(typeof picKeepRows==='function') picKeepRows(c.sec,c.row);
  }
  /* A figure and its caption. Two selected, one a figure and one a text
     box, can only mean "tie these", so that row is there exactly then. */
  function cmCaptionRows(c){
    c.sec('caption');
    if(c.n===2){
      var i=c.sel[0],j=c.sel[1],f0=c.an[i],f1=c.an[j];
      var fig=capTarget(f0)?i:capTarget(f1)?j:-1;
      var tx=f0&&f0.k==='text'?i:f1&&f1.k==='text'?j:-1;
      if(fig>=0&&tx>=0&&fig!==tx)
        c.row('Attach as caption','',function(){
          if(tieCaption(fig,tx))
            toast('Caption attached');},
          'The words then move with the figure','link');
      return;
    }
    var a=c.one,k=c.sel[0]; if(!a) return;
    var capped=capHasOne(a)||!!a.capOf;
    if(capTarget(a)&&!capped)
      c.row('Add a caption','',function(){addCaption(k);},
        'A numbered line of words underneath','caption');
    if(capped){
      if(a.capOf&&String(a.text||'').indexOf('{fig}')<0)
        c.row('Add the figure number','',function(){numberCaption(k);},
          '\u201cFigure 1\u201d in front of the words, kept right as slides '
          +'move','numbers');
      c.row(a.capOf?'Detach this caption':'Detach this figure\u2019s caption',
        '',function(){if(untieCaption(k)) toast('Caption detached');},
        null,'unlink');
    }
    /* one row opens Insert reference, which lists the figures and tables of
       every file in the project */
    if(a.k==='text'&&!a.capOf&&refIndex().list.some(function(t){
      return (t.kind==='figure'||t.kind==='table'||t.kind==='listing')&&t.n;})){
      c.sec('reference');
      c.row('Insert a reference to a figure\u2026','',function(){
        refDlgOpen(null,{only:'figtab',idx:k});},
        '“Figure 2” in the words, kept up to date',
        'locate');
    }
  }
  /* a text box's own: how it fits its words, its pages, its text style */
  function cmTextRows(c){
    var a=c.one,i=c.sel[0]; if(!a||a.k!=='text') return;
    c.sec('autofit');
    var fit=!a.fh||a.fit==='grow'?'g':a.fit==='shrink'?'s':'x';
    [['g','Grow the box',null],
     ['s','Shrink the words',null],
     ['x','Fixed box','Let long words run over the edge']]
      .forEach(function(p){
        cmOn(c.row(p[1],'',function(){paraApply('f:'+p[0]);},p[2]),
          fit===p[0]);
      });
    if(typeof textAddPage==='function') cmPagesOf(c,a,i);
    if(a.style&&styleDef(a.style)){
      var name=styleDef(a.style).label;
      c.sec('style');
      c.row('Use this look for new boxes','',function(){
        if(promoteStyleFromBox(a,false))
          toast('New '+name+' boxes will use this look');},
        'The next '+name+' box starts like this box','styles');
      c.row('Make every '+typeLabel(typeKeyOf(a),false,a)+' match this','',
        function(){
          if(typeof window.SemDeckApplyDlg==='function')
            window.SemDeckApplyDlg();},
        'You choose which slides','inherit');
      /* (its variations are in the same places) */
      var top=parentOf(a.style)||a.style;
      if(!a.flow&&dgFamilyWearers(top).some(function(r){return r.s!==cur;}))
        c.row('Compare places on other slides','',function(){
          openDesignAt(top,'place',{si:cur,ai:i});},
          'Every '+styleDef(top).label+' box on one page, and a way to line '
          +'them up with this one','layouts');
      c.row('New style based on '+name,'',function(){cmStyleFrom(a);},
        null,'plus');
    }
  }
  function cmStyleFrom(a){
    var base=a.style,p=styleDef(base);
    askText({title:'New style based on '+p.label,
      label:'Name',value:'',ok:'Save',
      note:'Changes to '+p.label+' still reach this style'},function(nm){
      if(nm===null) return;
      nm=String(nm).trim();
      if(!nm){toast('The style needs a name');return;}
      var v=addVariant(nm,base);
      if(!v){toast('Could not make that style');return;}
      var delta=variantDeltaFrom(a,base,null);
      if(Object.keys(delta).length) deckStyles()[v.id]=delta;
      applyStyleTo(a,v.id);
      markDirty();refresh();
      toast('Saved \u201c'+nm+'\u201d as a variation of '+p.label);
    });
  }
  /* The pages of a text box, a click each. Once it walks with a flip book,
     which figure this page goes with: the box stores where each figure
     starts, so a page needs only "it starts here" and "it does not". */
  function cmPagesOf(c,a,i){
    var np=textPages(a).length;
    function drawn(say){renderSlide();renderFilm();if(say) toast(say);}
    c.sec('pages');
    c.row('Add a page','',function(){
      var at=textAddPage(i);
      drawn(at!=null?'Page '+(at+1)+' added':'');},
      'More words in the same box, a click later','flipbook');
    if(np<2) return;
    if(a.fb){
      var bk=flipById(pres.slides[cur],a.fb),n=bk?flipFrames(bk).length:0;
      if(n>1){
        var at=Math.max(0,Math.min(np-1,a.at||0)),
          here=pageFigs(pres.slides[cur],bk,a)[at]||0,own=textPageFig(a,at);
        if(here<n-1) c.row('Figure '+(here+2)+' starts on this page','',
          function(){
            textPageFigSet(a,at,here+1);
            drawn('Page '+(at+1)+' onwards goes with figure '+(here+2));},
          null,'flipbook');
        if(own!=null&&at>0) c.row('Keep this page with the page before','',
          function(){
            textPageFigSet(a,at,null);
            drawn('Page '+(at+1)+' follows the page before it');},
          null,'undo');
      }
    }
    c.row('Remove this page','',function(){
      textDropPage(i,a.at||0);drawn('Page removed');},null,'trash');
  }
  /* Appear and Disappear on the object itself: a click of its own at the
     end, or back to being there throughout. The Animation tab has the
     rest. A board and a logbook have no clicks. */
  function cmMoveRows(c){
    var a=c.one;
    if(!a||a.hide||presKind(pres)) return;
    var gone=animOut(a)!=null,
      name='\u201c'+String(annotLabel(a)).slice(0,18)+'\u201d ';
    c.sec('moves');
    c.row(a.anim?'There from the start':'Appear on a click','',function(){
      var on=!a.anim;
      animSetType(on?'appear':'none');
      if(typeof animPaneSync==='function') animPaneSync();
      toast(name+(on?'appears on a separate click'
        :'is on the slide from the start'));
    },null,'appear');
    c.row(gone?'Stay on the slide':'Disappear on a click','',function(){
      if(animOut(a)!=null) animStays(a);
      else animOutPut(a,nextAnimOrder(pres.slides[cur]));
      markDirty();repaintAnimation();
      if(typeof animRibbonSync==='function') animRibbonSync();
      if(typeof animPaneSync==='function') animPaneSync();
      toast(name+(animOut(a)!=null?'disappears on a separate click'
        :'stays on the slide'));
    },null,'exit');
    c.row('Point it out\u2026','',function(){ptoOpen(null);},
      'Circle, underline or light up the object on a click','pointout');
    /* what it turns into, a click at a time (47c) */
    if(a.k==='chart'||isMaths(a)||stpHas(a)) chsRow(a,c.row);
    /* a chart's series one by one, in the order its data is in */
    var ns=a.k==='chart'?window.SemDeckChart.seriesCount(a):0;
    if(ns){
      var by=!!(a.anim&&a.anim.by==='series');
      cmOn(c.row('Reveal series one at a time','',function(){
        if(by){if(a.anim) delete a.anim.by;}
        else {
          if(!a.anim) a.anim={type:'fade',order:arriveOrder(pres.slides[cur],[a])};
          a.anim.by='series';
        }
        markDirty();renderSlide();renderFilm();
        if(typeof animRibbonSync==='function') animRibbonSync();
        toast(by?'The whole chart arrives on one click'
          :'The chart arrives in '+(ns+1)+' clicks, axes first');
      },'The axes, then a series on each click','stagger'),by);
    }
  }
  /* Shows with which figure: the tie, from the thing being tied. A flip
     book's pages and a chart's series step alike, so both are offered.
     Only a chart that does step: on one that arrives whole there is no
     moment to tie to. With several selected, pairing them all up at once
     comes first, both ways of doing it, since which applies depends on the
     talk. */
  function cmTieRows(c){
    var s=pres.slides[cur],books=[],charts=[];
    c.an.forEach(function(x,i){
      if(!x) return;
      if(x.k==='flip'&&flipFrames(x).length) books.push(i);
      else if(x.k==='chart'&&x.anim&&x.anim.by==='series'
        &&window.SemDeckChart.seriesCount(x)) charts.push(i);
    });
    var mine=c.sel.filter(function(i){return c.an[i]&&c.an[i].k!=='flip';});
    if(!mine.length||!(books.length||charts.length)) return;
    var one=mine.length===1?c.an[mine[0]]:null;
    c.sec('ties');
    if(mine.length>1) books.concat(charts).forEach(function(bi){
      var w=walkPairs(s,bi,mine); if(!w||!w.n) return;
      var flip=w.kind==='flip',k=w.slots.length,
        what=flip?'figure'+(k===1?'':'s'):'series';
      [['only','one at a time','Each shows only beside its own '
          +(flip?'figure':'series')],
       ['from','building up','Each arrives with its '
          +(flip?'figure':'series')+' and stays']].forEach(function(md){
        c.row('Pair '+w.n+' up with the '+k+' '+what+' of '
          +(annotLabel(c.an[bi])||'it')+', '+md[1],'',
          function(){walkApply(bi,mine,md[0]);},md[2],
          flip?'flipbook':'plots');
      });
    });
    if(typeof showFlipPane==='function') books.forEach(function(bi){
      var bk=c.an[bi],nm=annotLabel(bk)||'the flip book',
        tied=one&&one.fb===bk.fid&&one.fbf!=null;
      cmOn(c.row(tied?'Shows with figure '+((one.fbf|0)+1)+' of '+nm
        :'Show with a figure of '+nm,'',function(){showFlipPane(true,bi);},
        null,'flipbook'),tied);
    });
    charts.forEach(function(ci){
      /* a chart cannot be tied to its own series */
      var them=mine.filter(function(i){return i!==ci;}); if(!them.length) return;
      var ch=c.an[ci],nm=annotLabel(ch)||'the chart',
        o=them.length===1?c.an[them[0]]:null,
        t=o&&o.tie&&o.tie.to==='series'&&o.tie.id===ch.oid?o.tie:null;
      cmOn(c.row(t?'Shows with \u201c'+t.at+'\u201d in '+nm
        :'Show with a series of '+nm,'',function(){
        window.SemDeckChart.tieDlg(ci,them,c.ev);},null,'plots'),!!t);
    });
  }
  /* Two selected, one in the other's place: the first goes on the click
     the second arrives on. The one that arrives needs a click of its own;
     if it has one, that is the click. The one that goes is otherwise left
     as it was. */
  function cmSwapRows(c){
    if(c.n!==2||presKind(pres)) return;
    c.sec('swap');
    [[0,1],[1,0]].forEach(function(p){
      var gone=c.an[c.sel[p[0]]],comes=c.an[c.sel[p[1]]];
      if(!gone||!comes) return;
      /* (by its words, without the "Text:" before them) */
      function nm(a){
        return '\u201c'+labelCut(String(annotLabel(a))
          .replace(/^(Text|Shape|Equation|Image|Video): /,''),18)+'\u201d';}
      c.row('Replace '+nm(gone)+' with '+nm(comes),'',function(){
        var s=pres.slides[cur],was=timelineOf(s);
        if(!comes.anim) comes.anim={type:'fade',order:arriveOrder(s,[comes])};
        if(gone.anim&&(gone.anim.order||0)>=(comes.anim.order||0)){
          comes.anim.order=nextAnimOrder(s);
          delete comes.anim.parts;
          leaveAfter(s,was);
        }
        animOutPut(gone,comes.anim.order||0);
        markDirty();renderSlide();renderFilm();
        if(typeof animPaneSync==='function') animPaneSync();
        if(typeof renderSelPane==='function') renderSelPane();
        toast(nm(gone)+' goes and '+nm(comes)+' arrives on one click');
      },'On one click','swap');
    });
  }
  function cmArrangeRows(c){
    var grps=c.sel.map(function(i){return (c.an[i]||{}).grp;});
    c.sec('group');
    if(c.n>1&&(grps[0]==null||grps.some(function(g){return g!==grps[0];})))
      c.row('Group','Ctrl+G',function(){groupSel();},null,'group');
    if(grps.some(function(g){return g!=null;}))
      c.row('Ungroup','Ctrl+Shift+G',function(){ungroupSel();},null,'ungroup');
    c.sec('order');
    c.row('Bring to front','Ctrl+Shift+]',function(){zReorder(true,false);},
      null,'front');
    c.row('Bring forward','Ctrl+]',function(){zReorder(true,true);},null,
      'forward');
    c.row('Send backward','Ctrl+[',function(){zReorder(false,true);},null,
      'backward');
    c.row('Send to back','Ctrl+Shift+[',function(){zReorder(false,false);},
      null,'back');
    var ms=c.sel.map(function(i){return lockMode(c.an[i]);}),
      now=ms.every(function(x){return x===ms[0];})?ms[0]:null;
    c.sec('lock');
    [['pos','Lock position','The object can still be selected and changed','pin'],
     ['all','Lock fully','Clicks go through the object. Unlock it in Layers','lock']]
      .forEach(function(o){
        cmOn(c.row(o[1],'',function(){setLockSel(now===o[0]?'':o[0]);},
          o[2],o[3]),now===o[0]);
      });
    /* The corner it keeps its distance from. One object at a time: nine
       set at once could not be undone in your head. A line has ends, not a
       place, and a board's page never changes shape. */
    if(c.one&&c.one.k!=='arrow'&&!isStarboard()){
      var an=ANCHORS[c.one.anch];
      if(c.dry){c.sec('pins');cmPinRows(c.row,c.sel[0]);}
      else c.row('Pin to a corner',an?an[0]:'',function(){
        cmPinMenu(c.sel[0],c.ev);},
        'Keep the distance from that corner if the page changes size',
        'locate');
    }
  }
  function cmPinRows(row,i){
    var now=((pres.slides[cur].annots||[])[i]||{}).anch||'';
    ['','tc','tr','cl','c','cr','bl','bc','br'].forEach(function(k){
      cmOn(row(k?ANCHORS[k][0]:'Not pinned','',function(){
        setAnchor(i,k);}),now===k);});
  }
  function cmPinMenu(i,ev){
    var m=cmMenu('pin-menu'),out=[];
    menuHead(m,'Pin to');
    cmPinRows(function(label,keys,fn){
      var b=cmRow(m,label,keys,fn);out.push(b);return b;},i);
    cmGroup(m,out);floatAt(m,ev);
  }
  /* (a board and a logbook have no other slides) */
  function cmRepeatRows(c){
    if(presKind(pres)||!(c.dry||pres.slides.length>1)) return;
    c.sec('repeat');
    c.row('All other slides','',function(){repeatSelection('all');},null,
      'copy');
    if(c.dry||pres.slides[cur].sec)
      c.row('Every slide in this section','',function(){
        repeatSelection('section');},null,'folder');
    c.row('Some slides\u2026','',function(){repeatSelection('range');},null,
      'numbers');
  }
  /* A clone changes when any of the others does. The object selected last
     says whether these are clones already. */
  function cmCloneRows(c){
    var a=c.an[c.sel[c.n-1]],inst=a&&a.cmp&&a.cinst?a:null,
      linked=!!c.one&&lnkIsLinked(c.one);
    c.sec('clones');
    if(inst){
      var def=cmpStore()[inst.cmp],n=cmpInstances(inst.cmp).length;
      c.row('Add a clone','',function(){cmpCloneNow();},null,'plus');
      c.row('Clone options\u2026','',function(){cmpAddMenu(null);},
        'What clones share and where they go','settings');
      if(n>1) c.row(def&&def.name?'Push this look to \u201c'+def.name+'\u201d'
        :'Push this look to the clones','',function(){
        var k=stpBareFor(function(){
          return cmpPush(inst.cmp,cur,inst.cinst);});
        toast(k?k+' other clone'+(k===1?'':'s')+' updated'
          :'Saved. There are no other clones yet');},
        'The words and figures of the other clones stay','brush');
      /* where else it is, and how many */
      if(n>1) c.row('Clones',String(n),function(){
        cmpInstMenu(inst.cmp);},'See every clone, and go to one',
        'locate');
      c.row('Unlink','',function(){cmpUnlinkSel();},
        'Make this an ordinary object again','unlink');
    } else
      c.row(c.n===1?'Add a clone':'Add a clone of these '+c.n+' objects','',
        function(){cmpCloneNow();},'A copy that changes whenever this object does','plus');
    c.sec('links');
    if(c.n>1) c.row('Link these '+c.n+' objects\u2026','',function(){
      cmpLinkPop(null);},'A change to one object shows in the others','link');
    if(linked||inst){
      c.row('Link graph','',function(){lnkGraphOpen(null);},
        'Everything this object is linked to','tree');
      cmOn(c.row('Link lines','',function(){lnkLinesSet(!lnkLinesOn);},
        'An arrow for each link of what is selected','route'),lnkLinesOn);
      cmOn(c.row('Every link on the '+pageWord(),'',function(){
        lnkAllSet(!lnkAllOn);},null,'route'),lnkAllOn);
    }
    if(linked&&!inst) c.row('Unlink','',function(){cmpUnlinkSel();},
      'Remove every link this object has','unlink');
  }
  /* what is wanted now and then */
  function cmMoreRows(c){
    /* the two ways a look goes, in the Match menu's words, and the Apply
       window for what is not text (a text box has it with its style) */
    c.sec('match');
    c.row('Copy this look to the next object','',function(){armMatch('to');},
      'Then click the object that should look like this','swap');
    c.row('Copy the next object\u2019s look to this','',function(){
      armMatch('from');},'Then click the object to copy from','swap');
    if(c.n>1) c.row('Arrange these like a group you click','',function(){
      armMatch('layout');},null,'group');
    if(c.one&&c.one.k!=='text')
      c.row('Make every '+typeLabel(typeKeyOf(c.one),false,c.one)
        +' match this','',function(){
        if(typeof window.SemDeckApplyDlg==='function')
          window.SemDeckApplyDlg();},'You choose which slides','inherit');
    /* by what things are; each row says how many it takes */
    c.sec('select');
    selectByRows().forEach(function(r){
      c.row('Select '+r.label.charAt(0).toLowerCase()+r.label.slice(1),
        String(r.n),function(){selectBy(r.key,r.val);},null,'scope');});
    var priv=c.sel.every(function(i){return !!(c.an[i]||{}).priv;});
    c.sec('who');
    cmOn(c.row('Show only to me','',function(){setPrivSel(!priv);},
      'You see the object while presenting and the audience does not','eye'),priv);
    /* and what a handout shows of it */
    var hs=hohSel().map(hohOf),h1=hs.length&&hs.every(function(k){
      return k&&k===hs[0];})?hs[0]:'';
    cmOn(c.row(h1?'In handouts: '+hohSay(h1):'Hide in handouts\u2026','',
      function(){hohOpen($('#pr-hoh'),c.ev);},null,'blanks'),!!h1);
    if(c.n===1){
      c.sec('history');
      c.row('History of this object','',function(){showObjHist();},
        'Earlier states of this object, to go back to','history');
    }
  }

  /* ---- The page's menu ----
     A right-click and a double-click on the bare page open the same menu:
     what was copied, then the things to add, and the page's own rows
     behind three names. A row that has a button on the ribbon presses it,
     so each does exactly what that button does, and a button this kind of
     file has put away has no row (kindDoor). A letter typed over the menu
     begins a text box where the press was (55). */
  function openPageMenu(layer,s,ev,dry){
    var old=$('#canvas-menu'); if(old&&!dry) old.remove();
    var m=cmMenu('canvas-menu'),b=cmSecs(m),at=cmAt(layer,ev),
      board=isStarboard(),kind=presKind(pres);
    function row(label,keys,fn,title,icon){
      return fn?b.row(label,keys,fn,title,icon):null;}
    function door(id){
      var d=kindDoor(id);
      return d?function(){d.click();}:null;
    }
    function lit(label,keys,id,title,icon){
      var d=kindDoor(id);
      cmOn(row(label,keys,door(id),title,icon),
        d&&d.getAttribute('aria-pressed')==='true');
    }
    cmPasteRows(b.sec,b.row,at,'paste','paste');
    b.sec('box');
    row('Text box','',function(){cmAddText('body',at);},null,'text')
      .setAttribute('data-types','');
    b.sec('heads');
    [['h1','Heading 1'],['h2','Heading 2'],['h3','Heading 3']]
      .forEach(function(p){
        row(p[1],'',function(){cmAddText(p[0],at);},null,'text');});
    b.sec('add');
    row('Image','',door('#et-image'),null,'image');
    row('Shape','',function(){cmGallery('shape',ev);},null,'shapes');
    row('Icon','',function(){cmGallery('icon',ev);},null,'smile');
    row('Line','',function(){setTool('line');},null,'hline');
    row('Arrow','',function(){setTool('arrow');},null,'arrow');
    row('Draw','',function(){setTool('draw');},null,'pen');
    row('Table','',door('#et-table'),null,'table');
    /* the type picked is placed where the press was, with sample numbers
       to type over */
    row('Chart','',function(){
      if(window.SemDeckChart) window.SemDeckChart.insert(ev,
        {x:Math.max(2,Math.min(64,(at.x||40)-16)),
         y:Math.max(2,Math.min(58,(at.y||35)-17))});},null,'plots');
    b.sec('addmore');
    row('Equation','',door('#dc-maths'),null,'maths');
    row('Runnable code','',door('#et-runcode'),
      'Add Python, R or JavaScript that runs on the slide','play');
    row('Animated drawing','',door('#et-film'),null,'drawing');
    row('Flip book','',kindDoor('#et-flip')?function(){setTool('flip');}:null,
      'Show several figures in one box, one at a time','flipbook');
    row('Web page','',door('#et-web'),null,'link');
    row('Video / audio','',door('#et-media'),null,'film');
    row('Camera','',door('#et-camera'),null,'camera');
    /* the deck's clones, which need no selection: one more where the press
       was */
    b.sec('addclone');
    cmpList().forEach(function(c){
      row('A clone of \u201c'+c.name+'\u201d',String(c.n),function(){
        var k=cmpPlace(c.id,at);
        if(k) toast('A clone of \u201c'+c.name+'\u201d is on this slide');},
        null,'plus');
    });
    cmPageOwn(b.sec,row,door,board,kind);
    /* pressed on a guide, its own rows are in sight (picking the box
       pressed on drew the guides again, so the press is no longer in
       them) */
    var line=ev.target&&ev.target.closest&&ev.target.closest('.cguide'),
      guide=!!line||gbPickedHere()>=0;
    cmGuideRows(b.sec,row,at,kind,line);
    b.sec('panels');
    lit('Layers','','#hm-layers','Everything on this '+pageWord(),'objects');
    lit('Speaker notes','','#hm-notes',null,'doc');
    lit('Comments','','#comments-btn',null,'comment');
    row('History','',door('#hm-history'),'Go back to an earlier version',
      'history');
    row('Slide sorter','',door('#vw-sorter'),'See every slide at once','sorter');
    b.sec('marks');
    lit('Grid','G','#vw-grid',null,'grid');
    lit('Rulers','R','#vw-rulers',null,'rulers');
    if(lnkAnyInDeck()) cmOn(row('Every link on the '+pageWord(),'',function(){
      lnkAllSet(!lnkAllOn);},null,'route'),lnkAllOn);
    b.sec('find');
    row('Find and replace','Ctrl+F',function(){
      if(window.SemDeckFind) window.SemDeckFind();},null,'find');
    row('Search commands','Alt+Q',function(){
      var q=$('#rbn-search-in'); if(q){q.focus();q.select();}},
      null,'find');
    b.sec('comment');
    if(typeof cmtMenuRows==='function') cmtMenuRows(b.sec,b.row,at);
    cmLay(m,b.all,(guide?[['guides']]:[]).concat([
      ['paste'],
      ['box',{fly:'Heading',ic:'text',of:['heads']},'add',
       {fly:'More to add',ic:'plus',of:['addmore','addclone']}],
      [board?{fly:'This board',ic:'starboard',of:['slide','play']}
        :{fly:'This slide',ic:'thumbrail',of:['slide','play']}]
        .concat(guide?[]:[{fly:'Guides',ic:'guides',of:['guides']}])
        .concat([{fly:'Show',ic:'eye',of:['panels','marks','find']}])
        .concat(['comment'])]));
    if(dry){m.removeAttribute('id');return m;}
    floatAt(m,ev);
  }
  function cmPageOwn(sec,row,door,board,kind){
    sec('slide');
    row('New slide','',door('#hm-newslide'),null,'plus');
    row('Duplicate slide','',door('#hm-dupslide-copy'),null,'pages');
    row('Change layout','',door('#lay-btn'),null,'layouts');
    row('Layout ideas','',door('#hm-lay-ideas'),
      'Suggest ways to lay out this slide','grid');
    row('Slide master','',door('#dsg-masters'),
      'Give many slides the same background and footer','inherit');
    /* (a board has an order too, for reading aloud; a logbook has not) */
    row(board?'Order on the board':'Order on this slide','',
      kind==='logbook'?null:function(){
        if(window.SemDeckReadingOrder) window.SemDeckReadingOrder();},
      'Set the order things are read out in','stagger');
    if(mgCan()) mgMenuRow(function(label,fn,title,icon){
      row(label,'',fn,title,icon);},cur);
    sec('play');
    row('Set starting point','',board?door('#sb-start-set'):null,
      'Open the board at this view from now on','pin');
    row(board?'Present':'Present from here','',door('#dc-play'),null,
      'present');
  }
  function cmGuideRows(sec,row,at,kind,line){
    if(kind==='logbook') return;
    var g=customGuides(),lines=g.x.length||g.y.length,nb=g.b.length,
      box=gbPickedHere()>=0;
    sec('guides');
    if(box) row('Delete this guide box','Del',function(){gbDeletePicked();},
      null,'trash');
    else if(line) row('Delete this guide','',function(){
      g[line.dataset.ax].splice(+line.dataset.i,1);
      setCustomGuides(g);drawCustomGuides(stage.querySelector('.slide'));
      toast('Guide deleted');},null,'trash');
    row('Vertical guide here','',function(){addGuideLine('x',at.x);},
      null,'vline');
    row('Horizontal guide here','',function(){addGuideLine('y',at.y);},
      null,'hline');
    row('Draw a guide box','B',function(){armGuideBox();},
      'Draw an area to line things up in','frame');
    /* shown or hidden, and locked or not: only once there is one */
    if(nb||lines){
      cmOn(row('Show your guides','H',function(){
        showCustomGuides(!guidesShown());},null,'guides'),guidesShown());
      cmOn(row('Lock your guides','L',function(){toggleGuideLock();},
        'Stop the guides being moved',guidesLocked()?'lock':'unlock'),
        guidesLocked());
    }
    if(nb>(box?1:0)) row(nb===1?'Clear the guide box'
      :'Clear the '+nb+' guide boxes','',
      function(){clearGuides(true);},null,'eraser');
    if(lines) row('Clear every guide','',function(){clearGuides(false);},
      null,'eraser');
  }
  /* a text box of one type, placed at the press, auto-sized and with the
     caret in it: the same box a click with the Text tile armed makes
     there */
  function cmAddText(id,at){
    var s=pres.slides[cur],layer=stage.querySelector('.annot-layer');
    if(!s||!layer) return;
    var keep=pendingStyle;
    pendingStyle=id;
    var a=textBorn({x:pageKeep(at.x||10,1,80),y:pageKeep(at.y||10,1,90)});
    pendingStyle=keep;
    delete a.w;delete a.h;            /* auto-size to its own words */
    s.annots=s.annots||[];
    s.annots.push(a);
    var idx=s.annots.length-1;
    justDrew=true;
    markDirty();
    layer=stage.querySelector('.annot-layer')||layer;
    renderAnnots(layer,s);
    selectAnnot(layer,idx);
    focusText(layer,idx);
  }
  /* the ribbon's Shapes or Icons gallery, opened as its Show all window
     and moved to where the press was */
  function cmGallery(kind,ev){
    var b=$('#'+kind+'-strip-more'); if(!b) return;
    b.click();
    var p=$('#'+kind+'-strip-all');
    if(!p||p.hidden) return;
    var pw=p.offsetWidth,ph=p.offsetHeight;
    p.style.left=Math.max(8,Math.min(ev.clientX,
      window.innerWidth-pw-8))+'px';
    p.style.top=Math.max(8,Math.min(ev.clientY,
      window.innerHeight-ph-8))+'px';
  }
