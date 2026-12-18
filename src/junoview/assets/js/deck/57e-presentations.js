/* 57e-presentations.js: the ribbon's Combine tab and its Settings dialog.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- The Combine tab ----
     Everything about a talk made of several presentations. The tab's row
     holds Add a presentation... (a live copy; in a binder, more of its
     presentations), the three places they show, and Settings...
     Show the presentations, in three places, each a per-browser switch:
       As tabs: each part (a binder's presentations) is a tab of its own
         along the top, in one group named after the talk, as a
         repository's notebooks are. Its tab is that presentation on its
         own, to edit. Off, the tabs it opened close.
       In thumbnails: a heading per presentation in the strip, the talk's
         own slides under one of theirs. Off, a part's divider is a
         section's and the rule folds nothing.
       Along the bottom: the sheet tabs and their auto-hide.
     Settings (#pz-dlg) holds the rest, each choice with a sentence: the
     fold rule as you move and its limits, the arrow keys, the bottom
     tabs' auto-hide, live copies (all of them, bring them up to date,
     embed the one you are in), and a binder's own. Copy with parts
     embedded and the binder's one file are ways to save a copy, and are
     in File. pzSync draws the tab from the settings, at the top of every
     strip build (shtRender), the one place every change of slide, deck
     and setting already passes. */
  var PZ_KEY='junoview:presentations',pzNow=null,pzWas='',pzTabsWas='';
  /* The settings, read once and kept: the strip asks on every build */
  function pzCfg(){
    if(pzNow) return pzNow;
    var o=null;
    try{o=JSON.parse(lsGet(PZ_KEY)||'null');}catch(e){o=null;}
    o=(o&&typeof o==='object')?o:{};
    pzNow={tabs:o.tabs===true,thumbs:o.thumbs!==false,
      bottom:o.bottom!==false,
      /* a line where the next presentation begins, and one presentation
         at a time */
      lines:o.lines===true,apart:o.apart===true};
    return pzNow;
  }
  function pzThumbsOn(){return pzCfg().thumbs;}
  function pzBottomOn(){return pzCfg().bottom;}
  function pzCfgSet(patch){
    var was=pzCfg(),c={};
    Object.keys(was).forEach(function(k){
      c[k]=Object.prototype.hasOwnProperty.call(patch,k)?!!patch[k]:was[k];});
    lsSet(PZ_KEY,JSON.stringify(c),true);
    pzNow=null;
    /* the rule's folds were folds of headings: from where you stand again */
    if(c.thumbs!==was.thumbs){partFoldSess={};partFoldAt={};}
    if(c.tabs!==was.tabs){
      pzTabsWas='';
      if(!c.tabs) pzTabsClose();
    }
    if(!deckEl.hidden){
      renderFilm();                       /* the strip, the bar, this tab */
      if(c.bottom!==was.bottom) applyZoom();   /* the slide has the room */
      /* Scroll view's pages and its lines between them */
      if((c.lines!==was.lines||c.apart!==was.apart)&&mode==='edit')
        renderSlide();
    }
    pzSync();
  }
  /* ---- Where one presentation ends and the next begins ----
     Two per-browser settings:
       Divider lines: in the thumbnails, where no heading already stands,
         and in Scroll view, a line in the presentation's colour with its
         name where the next presentation begins.
       One presentation at a time: the thumbnails and Scroll view show
         only the presentation the slide on screen is in, and the
         editor's step keys stop at its first and last slide. The bottom
         tabs (or the chosen keys) go to another. Presenting still runs
         through, as the transition setting expects.
     And two stored in the file, because they print (pres.pzMark): the
     presentation's name in a corner of every slide, and page numbers
     that restart at 1 in each presentation. A presentation is a run of
     the strip (sectionRuns), the same runs as the bottom tabs. A binder
     already shows one presentation at a time. */
  function pzRunAt(i){
    var runs=sectionRuns();
    for(var k=0;k<runs.length;k++)
      if(i>=runs[k].at&&i<runs[k].at+runs[k].n) return runs[k];
    return null;
  }
  function pzRunsMany(){
    return !!pres&&!binderOn()&&!!pzMany();
  }
  function pzLinesOn(){return pzCfg().lines&&pzRunsMany();}
  /* the run the editor is showing alone, or null */
  function pzApartRun(){
    if(mode!=='edit'||!pzCfg().apart||!pzRunsMany()) return null;
    return pzRunAt(cur);
  }
  /* the step keys: a step out of the presentation on screen goes nowhere */
  function pzStepOK(n){
    var r=pzApartRun();
    return !r||(n>=r.at&&n<r.at+r.n);
  }
  /* each run's name, as its bottom tab says it, by where it starts */
  function pzRunNames(){
    var out={};
    shtTabs(shtRuns(),cur,partOwnBase()).forEach(function(t){
      out[t.at]={name:t.name,color:t.color};});
    return out;
  }
  /* the file's: {at: corner of the name, renum: 1} */
  var PZ_AT=['bl','br','tl','tr'];
  function pzMark(){
    var m=(pres&&pres.pzMark)||{};
    return {at:PZ_AT.indexOf(m.at)>=0?m.at:'',renum:!!m.renum};
  }
  function pzMarkSet(patch){
    if(!pres) return;
    var m=pzMark(),o={};
    if('at' in patch) m.at=PZ_AT.indexOf(patch.at)>=0?patch.at:'';
    if('renum' in patch) m.renum=!!patch.renum;
    if(m.at) o.at=m.at;
    if(m.renum) o.renum=1;
    if(o.at||o.renum) pres.pzMark=o; else delete pres.pzMark;
    /* numbers that start again are numbers: turned on with them */
    if(patch.renum&&!pres.showNums){
      pres.showNums=1;
      toast('Page numbers on, from 1 in each presentation',5000);
    }
    markDirty();refresh();pzSync();
    if(typeof syncFurnBtns==='function') syncFurnBtns();
  }
  /* the number on slide i's page: the deck's, or its presentation's;
     versions of a slide are not counted, as on the strip */
  function pzPageNo(i){
    var n=slideNo(i),r=pzMark().renum?pzRunAt(i):null;
    return r?n-slideNo(r.at)+1:n;
  }
  /* the strip's number: mains counted (slideNo) from the run's start */
  function pzFilmBase(i){
    if(!pzMark().renum) return 0;
    var r=pzRunAt(i);
    return r&&r.at?slideNo(r.at-1):0;
  }
  /* the name in the corner (paintFurniture: screen, print and export) */
  function pzLabelPaint(slideEl,idx,px){
    var at=pzMark().at;
    if(!at) return;
    var r=pzRunAt(idx);
    var nm=r?((pzRunNames()[r.at]||{}).name||''):deckShownName(pres.name);
    if(!nm) return;
    var el=document.createElement('div');
    el.className='slide-pzlabel at-'+at;
    el.textContent=nm;
    el.style.fontSize=px(null,2);
    slideEl.appendChild(el);
  }
  /* ---- As tabs -------------------------------------------------------- */
  /* the tabs the switch opened and the groups it made, this browser
     tab's: off closes those tabs and takes those groups away, and no
     other -- a tab you opened, a group you made, stays */
  function pzTabbed(){
    var o=null;
    try{o=JSON.parse(ssGet('jv-pz-tabbed:'+SCOPE)||'null');}catch(e){o=null;}
    o=(o&&typeof o==='object')?o:{};
    return {tabs:Array.isArray(o.tabs)?o.tabs:[],
      groups:Array.isArray(o.groups)?o.groups:[],
      /* maps a tab to the group it was gathered from */
      moved:(o.moved&&typeof o.moved==='object')?o.moved:{}};
  }
  function pzTabbedSet(o){ssSet('jv-pz-tabbed:'+SCOPE,JSON.stringify(o));}
  /* The talk as a tab group, like a repository's. The talk's tab joins a
     group of its name (the coloured chip), and in it stand Contents (as
     Repository does) and a tab for each presentation in it, the same ones
     as the bottom tabs (shtList). Clicking one goes to its slides here;
     right-click is its menu. The talk's own tab is hidden behind them (its
     name is the chip's; Contents carries its x). A binder is the same: its
     presentations are its tabs. */
  function pzTabsSync(){
    if(!pzCfg().tabs||!pres||deckEl.hidden) return;
    var lead=binderOn()||pres.name;
    var runs=shtList().map(function(t){return [t.key,t.name,t.color||''];});
    var sig=JSON.stringify([lead,runs]);
    if(sig===pzTabsWas){pzRunTabsLit();return;}
    pzTabsWas=sig;
    if(pzMany()&&typeof APP!=='undefined'&&APP.tabsGather){
      var mine=pzTabbed();
      var got=APP.tabsGather(['pres:'+lead],lead);
      if(got.made){mine.groups.push(got.made);pzTabbedSet(mine);}
    }
    /* after the strip build this runs from: the tabs are not the strip's */
    setTimeout(function(){renderPresTabs();},0);
  }
  /* the tab of the presentation the slide is in, lit as it moves */
  function pzRunTabsLit(){
    var tabs=document.querySelectorAll('#top-tabstrip .pz-rtab');
    if(!tabs.length) return;
    var on='';
    shtList().forEach(function(t){if(t.on) on=t.key;});
    [].forEach.call(tabs,function(d){
      var lit=d.dataset.run===on;
      if(d.classList.contains('current')!==lit){
        d.classList.toggle('current',lit);
        var b=d.querySelector('button');
        if(b) b.setAttribute('aria-selected',String(lit));
      }
    });
  }
  function pzTabsClose(){
    var mine=pzTabbed();
    if(!mine.tabs.length&&!mine.groups.length
       &&!Object.keys(mine.moved).length) return;
    mine.tabs.forEach(function(n){
      if(!pres||n!==pres.name) closeOpenPresentation(n);});
    /* the ones gathered from a group of yours go back to it first */
    if(typeof APP!=='undefined'&&APP.tabsPutBack) APP.tabsPutBack(mine.moved);
    if(typeof APP!=='undefined'&&APP.tabsUngroup)
      mine.groups.forEach(function(g){APP.tabsUngroup(g);});
    pzTabbedSet({tabs:[],groups:[],moved:{}});
    renderPresTabs();
  }
  /* ---- Contents and its entry points ----
     The Contents page (openParts, 57-parts) is reachable wherever the
     presentations are shown: before the talk's tab in the top tabs, at
     the top of the thumbnails, and first along the bottom tabs (and File),
     whichever view is on. Shown where this talk has others in it. */
  function pzContents(){
    if(!pres) return;
    /* a folder's page is its own (57v-folders.js) */
    if(binderOn()){folderPage();return;}
    openParts();
  }
  function pzMany(){
    if(!pres||isViewPres(pres)||isColPres(pres)) return 0;
    return binderOn()?shtList().length:(shtList().length>1?shtList().length:0);
  }
  /* The page that lists presentations is a binder's (File control). A
     presentation on its own has sections, which are parts of it, not
     presentations, so its Contents entry appears only while it holds
     presentations linked in (an older file's live copies). */
  function pzDoorsMany(){
    if(binderOn()) return pzMany();
    return (typeof partIds==='function'&&partIds().length)?pzMany():0;
  }
  function pzDoorsSync(){
    var n=pzDoorsMany();
    var fc=pzEl('film-contents');
    if(fc){
      /* at the top of the slides while the bar under the slide, whose
         first door is Contents too, is put away: never both on screen */
      var on=!!n&&pzCfg().thumbs&&!binderOn()
        &&!deckEl.classList.contains('sheets-on');
      if(fc.hidden!==!on) fc.hidden=!on;
      var fn=pzEl('film-contents-n'),w=n?String(n):'';
      if(fn&&fn.textContent!==w) fn.textContent=w;
    }
    var sc=pzEl('sht-contents');
    if(sc&&sc.hidden!==(!n&&!projOn())) sc.hidden=!n&&!projOn();
    /* in a folder the entry is the folder's, labelled All files so the
       folder's name does not read as one more file */
    var bn=binderOn(),lab=bn?'f:'+bn:'c';
    if(sc&&sc.dataset.lab!==lab){
      sc.dataset.lab=lab;
      sc.innerHTML=bic(bn?'folder':'outline')+' ';
      sc.appendChild(document.createTextNode(bn?'File control':'Contents'));
      sc.title=bn?'Open project “'+bn+'”':'The contents of this presentation: '
        +'every heading and every linked presentation';
    }
    var ft=fc&&fc.querySelector('.fc-t');
    if(ft&&fc.dataset.lab!==lab){
      fc.dataset.lab=lab;
      ft.textContent=bn?'File control':'Contents';
      var fi=fc.querySelector('.bic');
      if(fi) fi.outerHTML=bic(bn?'folder':'outline');
      fc.title=sc?sc.title:'';
    }
  }
  /* the top tabs' group: a tab for each presentation in it after the
     talk's own (app.js tabsUnits files them by the tab they name), which
     is hidden. The group's label is Contents (APP.tgLabelHook below), so
     there is no Contents tab; the talk's x is on the lit tab. */
  function pzTopDoor(top){
    if(!top||!pzCfg().tabs||!pres||deckEl.hidden||!pzMany()) return;
    /* in a project the top tabs are the project's open files */
    if(projOn()) return;
    var lead=binderOn()||pres.name;
    var own=null;
    [].forEach.call(top.querySelectorAll('.top-pres-tab'),function(x){
      if(x.dataset.pres===lead) own=x;});
    if(own) own.classList.add('pz-lead');
    function tab(cls,icon,words,tip){
      var d=document.createElement('div');
      d.className='tab top-pres-tab '+cls;
      var b=document.createElement('button');
      b.type='button';b.className='top-pres-main';b.title=tip;
      b.setAttribute('role','tab');
      var ic=document.createElement('span');ic.className='tab-ico';
      ic.innerHTML=bic(icon);b.appendChild(ic);
      var t=document.createElement('span');t.className='tab-t';
      t.textContent=words;b.appendChild(t);
      d.appendChild(b);
      return d;
    }
    var x=own&&own.querySelector('.tab-b');
    shtList().forEach(function(t){
      var r=tab('pz-rtab'+(t.on?' current':''),
        t.member?'folder':t.part?'newdeck':t.id?'layouts':'film',t.name,
        (t.part?'Linked from “'+t.deck+'”':'“'+t.name+'”')+', '
          +(t.member?'a file in this project'
            :t.n+' slide'+(t.n===1?'':'s'))+' — right-click for more');
      r.dataset.presAfter=lead;r.dataset.run=t.key;
      if(t.color) r.style.setProperty('--rt-c',t.color);
      r.firstChild.setAttribute('aria-selected',String(!!t.on));
      r.firstChild.addEventListener('click',function(e){
        e.stopPropagation();
        if(typeof partsClose==='function') partsClose();
        shtGo(t.key);
      });
      r.addEventListener('contextmenu',function(e){
        e.preventDefault();e.stopPropagation();
        var now=shtTabFor(t.key); if(now) shtMenu(now,e);
      });
      /* the talk's x (its own tab is hidden behind the group), shown on
         the lit one only (deck.css) */
      if(x){
        var cx=x.cloneNode(true);
        cx.title='Close “'+lead+'” (it stays saved)';
        cx.addEventListener('click',function(e){
          e.stopPropagation();e.preventDefault();x.click();});
        r.appendChild(cx);
      }
      top.appendChild(r);
    });
  }
  /* the group's label, pressed: Contents, for the group the talk's
     presentation tabs are in */
  function pzLabelHook(id){
    if(!pres||deckEl.hidden||!id) return false;
    var mine=document.querySelector('#top-tabstrip .pz-rtab[data-tg="'
      +String(id).replace(/["\\]/g,'')+'"]');
    if(!mine) return false;
    pzContents();
    return true;
  }
  /* ---- Presenting into the next presentation ----
     The talk's own settings (pres.xfer, saved with it so it plays
     wherever it is shown): a transition for the first slide into another
     presentation, when that slide has none of its own (playFlip asks
     pzCrossTake), and the new presentation's name in the corner for a few
     seconds. go() calls pzCross on every move; only a move from one
     presentation's slides into another's counts. */
  function pzXfer(){
    var x=(pres&&pres.xfer)||{};
    return {tr:transCross(x.tr),card:!!x.card};
  }
  function pzXferSet(patch){
    if(!pres) return;
    var x=pzXfer(),o={};
    if('tr' in patch) x.tr=transCross(patch.tr);
    if('card' in patch) x.card=!!patch.card;
    if(x.tr) o.tr=x.tr;
    if(x.card) o.card=1;
    if(o.tr||o.card) pres.xfer=o; else delete pres.xfer;
    markDirty();pzSync();
  }
  var pzXferAt=-1,pzXferKind='';
  function pzRunOf(i){
    var s=(pres.slides||[])[i];
    return s?(s.sec||''):null;
  }
  function pzCross(prev){
    pzXferAt=-1;pzXferKind='';
    if(mode!=='view'||!pres||binderOn()) return;
    var a=pzRunOf(prev),b=pzRunOf(cur);
    if(a===null||b===null||a===b) return;
    var x=pzXfer();
    if(x.tr){pzXferAt=cur;pzXferKind=x.tr;}
    if(x.card) pzCrossCard();
  }
  /* playFlip's: the way into this slide, once */
  function pzCrossTake(){
    var k=pzXferAt===cur?pzXferKind:'';
    pzXferAt=-1;pzXferKind='';
    return k;
  }
  function pzCrossCard(){
    var list=shtList(),at=-1;
    list.forEach(function(t,i){if(t.on) at=i;});
    if(at<0) return;
    var t=list[at],host=$('#deck-stagewrap')||deckEl;
    var old=$('#pz-xcard'); if(old) old.remove();
    var c=document.createElement('div');
    c.id='pz-xcard';c.className='pz-xcard';c.setAttribute('role','status');
    if(t.color) c.style.setProperty('--xc',t.color);
    var k=document.createElement('span');k.className='pz-xk';
    k.textContent=(at+1)+' of '+list.length;
    var nm=document.createElement('span');nm.className='pz-xn';
    nm.textContent=t.name;
    c.appendChild(k);c.appendChild(nm);
    host.appendChild(c);
    void c.offsetWidth;
    c.classList.add('in');
    setTimeout(function(){
      c.classList.remove('in');
      setTimeout(function(){c.remove();},450);
    },2800);
  }
  /* ---- The tab and its dialog, drawn from the settings ---------------- */
  /* the row's: off where the deck is no deck */
  /* (Top tabs and Bottom tabs are File control's, there in a folder
     only: folderDoorsSync) */
  var PZ_ROW=['pz-new','hm-tofile','pz-split','pz-settings'];
  function pzEl(id){return document.getElementById(id);}
  function pzPress(id,on){
    var b=pzEl(id),v=String(!!on);
    if(b&&b.getAttribute('aria-pressed')!==v) b.setAttribute('aria-pressed',v);
  }
  function pzTick(id,on){
    var i=pzEl(id); if(i&&i.checked!==!!on) i.checked=!!on;
  }
  function pzSync(){
    if(!pres) return;
    /* File's rows about the presentations in it, only with some */
    var mp=pzEl('mi-parts'),mu=pzEl('mi-unlinked'),many=!!pzMany();
    if(mp&&mp.hidden===many) mp.hidden=!many;
    var lk=partIds().length>0;
    if(mu&&mu.hidden===lk) mu.hidden=!lk;
    pzTabsSync();
    pzRunTabsLit();
    /* the entry points and an open Contents page, each by its own key:
       they follow the slide and the runs, not the settings */
    pzDoorsSync();
    if(typeof partsLive==='function') partsLive();
    var c=pzCfg(),fc=partFoldCfg(),bn=binderOn(),br=bn?binderRec(bn):null;
    /* a custom view and a collection are no deck */
    var off=isViewPres(pres)||isColPres(pres);
    var pid=off?'':partOfSlide((pres.slides||[])[cur]);
    var n=off?0:partIds().length;
    var sig=JSON.stringify([c,fc,partKeysMode(),shtCfg().auto,off,bn,
      br&&br.play,pid,pid?partLink(pid).deck:'',n,pzXfer(),
      !!$('#deck-parts'),pzMark(),!!pres.showNums]);
    if(sig===pzWas) return;
    pzWas=sig;
    /* the dialog */
    ['always','big','never'].forEach(function(r){
      pzTick('pz-fold-'+r,fc.rule===r);});
    [['pz-slides','slides'],['pz-mb','mb']].forEach(function(p){
      var i=pzEl(p[0]); if(!i) return;
      if(document.activeElement!==i) i.value=String(fc[p[1]]);
      i.disabled=fc.rule!=='big';
    });
    /* the keys between presentations, one of three */
    ['off','shift','arrows'].forEach(function(m){
      pzTick('pz-keys-'+m,partKeysMode()===m);});
    pzTick('pz-autohide',shtCfg().auto);
    /* where they show, here too (the ribbon is greyed under Contents,
       where these are), and the way into the next one */
    pzTick('pz-show-tabs',c.tabs);pzTick('pz-show-thumbs',c.thumbs);
    pzTick('pz-show-bottom',c.bottom);
    var xf=pzXfer(),xs=pzEl('pz-xtr'),xb=transBase(xf.tr);
    if(xs&&xs.value!==xb) xs.value=xb;
    transDirFill(pzEl('pz-xdir'),xf.tr);
    pzTick('pz-xcard',xf.card);
    /* between presentations, and on every slide */
    pzTick('pz-lines',c.lines);pzTick('pz-apart',c.apart);
    var mk=pzMark(),ls=pzEl('pz-label-at');
    pzTick('pz-label',!!mk.at);
    if(ls){
      if(mk.at&&ls.value!==mk.at) ls.value=mk.at;
      ls.disabled=!mk.at;
    }
    pzTick('pz-renum',mk.renum);
    var pp=pzEl('pz-parts'); if(pp) pp.hidden=!!$('#deck-parts');
    var ah=pzEl('pz-autohide'); if(ah) ah.disabled=!c.bottom;
    var none=pzEl('pz-none'),acts=pzEl('pz-live-acts'),lv=pzEl('pz-set-live');
    if(none) none.hidden=n>0;
    if(acts) acts.hidden=!n;
    /* in a binder Add a presentation... adds to the binder: live copies
       are only for the one on screen that has some */
    if(lv) lv.hidden=!!bn&&!n;
    var em=pzEl('pz-embed');
    if(em){
      em.disabled=!pid;
      em.title=pid?'The slides from “'+partLink(pid).deck+'” become this '
        +'one’s own':'Go to a linked slide first';
    }
    var bs=pzEl('pz-set-binder'); if(bs) bs.hidden=!bn;
    pzTick('pz-bplay',!!(br&&br.play==='through'));
    var dl=pzEl('mi-bdl'); if(dl) dl.hidden=!bn;
    /* the folder's own controls (Present > Folder, Combine > Join,
       File > Save the folder) */
    if(typeof folderDoorsSync==='function') folderDoorsSync();
    /* the row drops out where it means nothing (syncRibbonGroups hides an
       empty group, and the strip a tab with nothing on it) */
    var moved=false;
    PZ_ROW.forEach(function(id){
      var el=pzEl(id);
      if(el&&el.hidden!==off){el.hidden=off;moved=true;}
    });
    if(moved) syncRibbonGroups();
  }
  /* ---- Settings dialog ----
     Opened by the tab's Settings... and the sheet bar's. Built hidden in
     deck.html, keyed by DLG_KEYED (Escape closes it, Enter is Done). */
  /* each presentation's own choice, a line each, in Settings */
  function pzEachBuild(){
    var host=pzEl('pz-each');
    if(!host) return;
    var tabs=(pres&&!deckEl.hidden)?shtList():[];
    host.hidden=tabs.length<2;
    host.innerHTML='';
    if(tabs.length<2) return;
    var h=document.createElement('div');h.className='pz-each-h';
    h.textContent='Each presentation, when it is not on screen';
    host.appendChild(h);
    tabs.forEach(function(t){
      var key=foldKeyOf(t),row=document.createElement('label');
      row.className='pz-opt pz-row pz-each-r';
      var nm=document.createElement('span');nm.className='pz-each-nm';
      nm.textContent=t.name;row.appendChild(nm);
      var sel=document.createElement('select');sel.className='pz-sel';
      sel.setAttribute('aria-label','When “'+t.name+'” is not on screen');
      [['','Use the setting'],['always','Always collapse'],
       ['never','Keep expanded']].forEach(function(x){
        var o=document.createElement('option');o.value=x[0];
        o.textContent=x[1];o.selected=foldEachOf(key)===x[0];
        sel.appendChild(o);
      });
      sel.addEventListener('change',function(){foldEachSet(key,sel.value);});
      row.appendChild(sel);
      host.appendChild(row);
    });
  }
  function pzSettings(){
    var d=pzEl('pz-dlg'); if(!d||!pres) return;
    pzWas='';pzSync();
    pzEachBuild();
    /* under an open Contents, the settings are on it */
    var set=$('#deck-parts .ct-set');
    if(set){set.scrollIntoView({block:'start'});return;}
    d.hidden=false;
  }
  function pzSettingsClose(){var d=pzEl('pz-dlg'); if(d) d.hidden=true;}
  /* nothing changes on screen with one presentation: say what it will do */
  function pzTabsOn(to){
    pzCfgSet({tabs:!!to});
    if(to&&!pzMany())
      toast('Add a presentation and each gets a tab along the top',5000);
  }
  function pzBoot(){
    function on(id,fn){
      var b=pzEl(id);
      if(b) b.addEventListener('click',function(){if(pres) fn();});
    }
    /* a box in the dialog: what it says now, never a flip of what it was */
    function tick(id,fn){
      var i=pzEl(id);
      if(i) i.addEventListener('change',function(){if(pres) fn(i.checked);});
    }
    /* A new section is part of this presentation, in a folder too. A file
       of the folder is made with + Add under the slide, or in File
       control. */
    on('pz-new',function(){
      partNewHere(function(why){if(why) toast(why,6000);});
    });
    /* no Link a section, Add to a folder, Sections to files or In
       thumbnails on Parts; Top tabs and Bottom tabs belong to File
       control */
    on('pz-settings',pzSettings);
    /* the Contents page, from its four entry points */
    on('sht-contents',pzContents);
    /* and the label of the talk's group of top tabs */
    if(typeof APP!=='undefined') APP.tgLabelHook=pzLabelHook;
    on('film-contents',pzContents);
    /* the dialog */
    var d=pzEl('pz-dlg');
    ['pz-close','pz-done'].forEach(function(id){
      var b=pzEl(id); if(b) b.addEventListener('click',pzSettingsClose);});
    if(d) d.addEventListener('click',function(e){
      if(e.target===d) pzSettingsClose();});
    ['always','big','never'].forEach(function(r){
      tick('pz-fold-'+r,function(v){if(v) partFoldCfgSet({rule:r});});});
    [['pz-slides','slides'],['pz-mb','mb']].forEach(function(p){
      var i=pzEl(p[0]); if(!i) return;
      i.addEventListener('change',function(){
        var v=p[1]==='slides'?parseInt(i.value,10):parseFloat(i.value);
        if(!(v>0)){i.value=String(partFoldCfg()[p[1]]);return;}
        var o={};o[p[1]]=v;partFoldCfgSet(o);
      });
    });
    ['off','shift','arrows'].forEach(function(m){
      tick('pz-keys-'+m,function(v){if(v) partKeysSet(m);});});
    tick('pz-autohide',function(v){shtCfgSet({auto:v});pzSync();});
    tick('pz-show-tabs',pzTabsOn);
    tick('pz-show-thumbs',function(v){pzCfgSet({thumbs:v});});
    tick('pz-show-bottom',function(v){pzCfgSet({bottom:v});});
    var xs=pzEl('pz-xtr');
    if(xs) xs.addEventListener('change',function(){
      if(pres) pzXferSet({tr:xs.value});});
    var xd=pzEl('pz-xdir');
    if(xd) xd.addEventListener('change',function(){
      if(pres&&xs) pzXferSet({tr:transWith(xs.value,xd.value)});});
    tick('pz-xcard',function(v){pzXferSet({card:v});});
    tick('pz-lines',function(v){pzCfgSet({lines:v});});
    tick('pz-apart',function(v){pzCfgSet({apart:v});});
    var la=pzEl('pz-label-at');
    tick('pz-label',function(v){
      pzMarkSet({at:v?((la&&la.value)||'bl'):''});});
    if(la) la.addEventListener('change',function(){
      if(pres&&pzMark().at) pzMarkSet({at:la.value});});
    tick('pz-renum',function(v){pzMarkSet({renum:v});});
    /* the Parts view is a panel of its own: the dialog makes way */
    on('pz-parts',function(){pzSettingsClose();openParts();});
    on('pz-update',function(){
      var up=partsRefresh(true);
      if(up.length){markDirty();refresh();}
      toast(up.length?(partNames(up)+' now matches the original')
        :'Nothing to discard',5000);
    });
    on('pz-embed',function(){
      var pid=partOfSlide((pres.slides||[])[cur]);
      if(pid) partEmbedAsk(pid,function(){
        toast('Copied in',4000);});
    });
    tick('pz-bplay',function(v){
      var bn=binderOn(); if(!bn) return;
      binderEdit(bn,function(b){b.play=v?'through':'one';});
      pzSync();
    });
    on('pz-bown',function(){var bn=binderOn(),b=bn&&binderRec(bn);
      if(b) folderCopyIn(bn,b.members.map(function(m){return m.deck;}));});
    menuAction('#mi-bdl',function(){
      var bn=binderOn(); if(bn) binderDownload(bn);});
  }
