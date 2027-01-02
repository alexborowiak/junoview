/* 05b-docks.js: the panels round the slide and their side tabs. Part of
   the deck editor's single IIFE (see 00-page.js); it does not parse on its
   own. */
  /* ---- The docks ----
     Thumbnails, File control, Quick note, Layers and the rest stand on the
     left or the right of the slide. A side shows one of them at a time.
     Their tabs run down the side's inner edge, beside the panel that is
     open, so with a side collapsed its tabs are what is left of it.

     Thumbnails are a column of the editor's grid. Every other panel is a
     .selpane over the stage, which gives up the panel's width
     (syncPaneDock). Thumbnails and the open files can stand along the
     bottom as well, each in a row of its own.

     A standing panel (DOCK_STAND) stays through a change of file and a
     reload. The others are about what is on the slide: each file keeps its
     own for the session (panesArriving), and one that is open lies in the
     standing panel's place until it is closed.

     Where every panel is, what stands on each side and which sides hide by
     themselves is one record kept in this browser. */
  var DOCK_KEY='junoview:docks';
  /* `off`: no tab until the panel is first opened, so a file that cites
     nothing has no References tab */
  var DOCK_PANELS={
    film:{name:'Thumbnails',side:'left'},
    filespane:{name:'File control',side:'left'},
    jnpane:{name:'Quick note',side:'left'},
    fmtpane:{name:'Format',side:'right'},
    selpane:{name:'Layers',side:'right'},
    notespane:{name:'Speaker notes',side:'right'},
    animpane:{name:'Animation',side:'right'},
    linkpane:{name:'Links',side:'right'},
    citepane:{name:'References',side:'right',off:1},
    openpane:{name:'Open files',side:'bottom'}};
  var DOCK_IDS=Object.keys(DOCK_PANELS);
  var DOCK_STAND={film:1,filespane:1,jnpane:1,openpane:1};
  var DOCK_FOOT={film:1,openpane:1};      /* what the bottom can take */
  /* the record as the code reads it: every panel on a side it can be on,
     and what stands on a side really on that side */
  function dockNorm(o){
    function obj(x){return (x&&typeof x==='object')?x:{};}
    o=obj(o);
    var side=obj(o.side),off=obj(o.off),open=obj(o.open),shut=obj(o.shut),
      auto=obj(o.auto),w=obj(o.w),
      s={side:{},off:{},open:{},shut:{},auto:{},w:{},order:[]};
    DOCK_IDS.forEach(function(id){
      var at=side[id];
      s.side[id]=(at==='left'||at==='right'||(at==='bottom'&&DOCK_FOOT[id]))
        ?at:DOCK_PANELS[id].side;
      s.off[id]=off[id]==null?!!DOCK_PANELS[id].off:!!off[id];
    });
    ['left','right'].forEach(function(k){
      var id=open[k]==null?(k==='left'?'film':''):open[k];
      s.open[k]=(DOCK_STAND[id]&&s.side[id]===k)?id:'';
      s.w[k]=(w[k]>=150&&w[k]<=900)?Math.round(w[k]):0;   /* 0: as it comes */
    });
    ['left','right','bottom'].forEach(function(k){s.auto[k]=!!auto[k];});
    Object.keys(DOCK_FOOT).forEach(function(id){s.shut[id]=!!shut[id];});
    (Array.isArray(o.order)?o.order:[]).concat(DOCK_IDS).forEach(function(id){
      if(DOCK_PANELS[id]&&s.order.indexOf(id)<0) s.order.push(id);});
    return s;
  }
  /* a browser that kept each panel's place under a key of its own */
  function dockFromKeys(get,scope){
    function j(k){
      var v=null;
      try{v=JSON.parse(get(k)||'null');}catch(e){}
      return (v&&typeof v==='object')?v:{};
    }
    var sides=j('jv-pane-sides'),hid=j('jv-pane-hidden'),
      autos=j('jv-pane-auto'),o={side:{},off:{},open:{},auto:{},w:{}};
    ['selpane','notespane','animpane','linkpane','citepane'].forEach(
      function(id){
        if(sides[id]) o.side[id]=sides[id];
        if(hid[id]) o.off[id]=1;
        if(autos[id]) o.auto[sides[id]==='left'?'left':'right']=1;
      });
    if(get('jv-refs-pane-tab')==='1'&&!hid.citepane) o.off.citepane=0;
    if(get('junoview:files-side')==='right') o.side.filespane='right';
    if(get('jv-film-side')==='right'){
      o.side.film='right';o.open.left='';o.open.right='film';}
    if(get('jv-deck-filmauto:'+scope)==='1') o.auto[o.side.film||'left']=1;
    o.w[o.side.film||'left']=+get('jv-deck-filmw:'+scope);
    if(j('junoview:sheets').auto===true) o.auto.bottom=1;
    if(j('junoview:presentations').bottom===false) o.shut={openpane:1};
    return o;
  }
  var dockSt=null;
  function dockS(){
    if(dockSt) return dockSt;
    var o=null;
    try{o=JSON.parse(lsGet(DOCK_KEY)||'null');}catch(e){}
    if(!o){
      o=dockFromKeys(lsGet,SCOPE);
      /* at a phone's width the slide or the page has all of it, and the
         thumbnails come out over it when they are asked for */
      if(window.innerWidth<600) o.auto[o.side.film||'left']=1;
    }
    dockSt=dockNorm(o);
    return dockSt;
  }
  function dockKeep(){lsSet(DOCK_KEY,JSON.stringify(dockS()),true);}
  /* ---- A side's width ----
     One for each side, whatever it shows, so going from tab to tab moves
     neither the tabs nor the slide. */
  var DOCK_W={left:240,right:272};
  function dockWPut(side){
    var w=dockS().w[side]||DOCK_W[side];
    DOCK_IDS.forEach(function(id){
      if(dockSide(id)!==side) return;
      if(id==='film'){deckEl.style.setProperty('--film-w',w+'px');return;}
      var el=dockEl(id);
      if(dockLoose(el)) return;
      el.style.width=w+'px';
      el.classList.toggle('dock-slim',w<266);
      el.classList.toggle('dock-snug',w<330);
    });
  }
  function dockWSet(side,w){
    dockS().w[side]=Math.max(0,Math.min(900,Math.round(w)));dockKeep();
    dockWPut(side);
  }
  function dockDoc(){return typeof isLogbook==='function'&&isLogbook();}
  /* A document's pages have no row along the bottom (its headings need
     the height): they stand on the left while thumbnails are down there */
  function dockSide(id){
    var at=DOCK_PANELS[id]?dockS().side[id]:'right';
    return at==='bottom'&&id==='film'&&dockDoc()?'left':at;
  }
  /* the standing panel a side shows when nothing else is open there */
  function dockStanding(side){
    var s=dockS(),id=s.open[side];
    if(id&&dockHas(id)) return id;
    return side==='left'&&s.side.film==='bottom'&&dockSide('film')==='left'
      &&!s.shut.film&&dockHas('film')?'film':'';
  }
  /* whether this kind of file has the panel at all: a board and a notes
     page have no slides to list, and a document has no layers, speaker
     notes, clicks or linked copies */
  function dockCan(id){
    var k=typeof presKind==='function'?presKind(pres):'';
    if(id==='film') return k!=='starboard'&&k!=='notes';
    if(id==='jnpane') return k!=='notes';
    if(id==='filespane'||id==='openpane') return true;
    if(k==='notes') return false;
    if(k==='logbook') return id==='citepane'||id==='fmtpane';
    return !(k==='starboard'&&id==='animpane');
  }
  function dockHas(id){return dockCan(id)&&!dockS().off[id];}
  /* the word on a panel's tab: what the file calls it */
  function dockName(id){
    if(id==='film'&&dockDoc()) return 'Pages';
    if(id==='filespane'&&!(typeof projOn==='function'&&projOn())) return 'Files';
    return DOCK_PANELS[id].name;
  }
  function dockEl(id){return $(id==='film'?'#deck-create':'#'+id);}
  /* popped out over the page, or File control up above its button: in no
     dock */
  function dockLoose(p){
    return p.style.right==='auto'||p.classList.contains('fp-pop');
  }
  /* a panel lying in its dock, which the page makes room for */
  function dockLies(p,side){
    return !p.hidden&&!dockLoose(p)&&!p.classList.contains('dock-fly')
      &&!p.classList.contains('pane-max')
      &&(p.classList.contains('dock-left')?'left':'right')===side;
  }
  function dockedPane(side){
    var got=null;
    $$('.selpane',deckEl).forEach(function(p){
      if(dockLies(p,side||'right')) got=p;});
    return got;
  }
  /* on screen, in its dock or out over the page */
  function dockUp(id){
    var cl=deckEl.classList;
    if(id==='film') return !cl.contains('strip-off')
      &&(!cl.contains('film-auto')||cl.contains('film-peek'));
    if(id==='openpane'&&dockSide(id)==='bottom')
      return cl.contains('sheets-on')
        &&(!cl.contains('sheets-auto')||cl.contains('sheets-peek'));
    var el=dockEl(id);
    return !!el&&!el.hidden&&!el.classList.contains('fp-pop');
  }
  /* drawn as it comes into sight; the ones not here draw themselves */
  function dockDraw(id){
    if(id==='selpane') renderSelPane();
    else if(id==='fmtpane'){if(typeof fmpBuild==='function') fmpBuild();}
    else if(id==='notespane'){if(typeof renderNotesPane==='function') renderNotesPane();}
    else if(id==='linkpane'){if(typeof renderLinkPane==='function') renderLinkPane();}
    else if(id==='citepane'){if(typeof rpDraw==='function') rpDraw();}
    else if(id==='animpane'){if(typeof animPaneSync==='function') animPaneSync();}
    else if(id==='jnpane'){if(typeof jnPaneDraw==='function') jnPaneDraw();}
    else if(id==='openpane'){
      if(typeof shtRender==='function'){shtWas='';shtRender();}
    } else if(id==='filespane'){
      if(typeof pjRender==='function') pjRender();
      if(typeof pjtPaneSync==='function') pjtPaneSync();
    }
  }
  /* ---- What each side shows ----
     Worked out from the panels themselves, so nothing that opens or closes
     one has to say so: a side with nothing else in it shows its standing
     panel, unless it hides by itself. */
  function dockSettle(){
    /* the builder beside the notebook has the thumbnails' column whole */
    if(mode==='create') dockFilmPut(false);
    if(mode!=='edit') return;
    var s=dockS(),cl=deckEl.classList,film='';
    ['left','right'].forEach(function(side){
      var busy=$$('.selpane',deckEl).some(function(p){
        return !DOCK_STAND[p.id]&&dockLies(p,side);});
      if(!busy&&dockUnder&&dockSide('fmtpane')===side){
        dockUnder=false;
        if(!s.auto[side]&&dockCan('fmtpane')){
          busy=true;dockEl('fmtpane').hidden=false;dockDraw('fmtpane');}
      }
      var want=(busy||s.auto[side])?'':dockStanding(side);
      DOCK_IDS.forEach(function(id){
        if(!DOCK_STAND[id]||dockSide(id)!==side) return;
        if(id==='film'){film=want;return;}
        var el=dockEl(id);
        if(!el||dockLoose(el)||el.classList.contains('dock-fly')) return;
        if(el.hidden!==(want===id)) return;
        el.hidden=want!==id;
        if(want===id) dockDraw(id);
      });
    });
    var at=dockSide('film'),foot=at==='bottom',has=dockHas('film'),
      hides=has&&s.auto[at];
    cl.toggle('film-right',at==='right');
    cl.toggle('film-bottom',foot);
    /* the thumbnails' side has the whole height of the window, for them or
       for what stands there in their place */
    cl.toggle('tall-left',at==='left');cl.toggle('tall-right',at==='right');
    cl.toggle('film-auto',hides);
    if(!hides) cl.remove('film-peek');
    cl.toggle('strip-off',!has||!(hides||(foot?!s.shut.film:film==='film')));
    dockFootSettle();
    if(typeof lbNavSync==='function'&&dockDoc()) lbNavSync();
  }
  /* ---- Along the bottom ----
     The open files' bar under the slide, or a list in a panel of its own
     at a side: one element, moved. Thumbnails can lie in a row over the
     bar. A bottom that hides by itself hides, and brings up, whatever is
     along it as one. */
  var dockFilmNext=null,dockFilmTurned=false;
  function dockFootSettle(){
    var bar=$('#deck-sheets'),pane=$('#openpane');
    var foot=dockSide('openpane')==='bottom',home=foot?deckEl:pane;
    if(bar.parentNode!==home){
      if(foot) deckEl.insertBefore(bar,$('#match-dock'));
      else pane.appendChild(bar);
      bar.classList.toggle('sht-side',!foot);
      shtWas='';
    }
    dockFilmPut(dockSide('film')==='bottom');
    var hides=dockS().auto.bottom;
    deckEl.classList.toggle('sheets-auto',foot&&hides);
    if(!hides) deckEl.classList.remove('sheets-peek','foot-out');
    if(shtShow()===false&&!bar.querySelector('.sht-tab')) shtRender();
  }
  /* the thumbnails' column, in its own place or along the bottom */
  function dockFilmPut(foot){
    var film=$('#deck-create'),wrap=$('#deck-stagewrap');
    if((film.parentNode===wrap)===foot) return;
    if(foot) wrap.insertBefore(film,$('#deck-next'));
    else deckEl.insertBefore(film,dockFilmNext);
    dockFilmTurned=true;
    var grip=$('#film-resize'),far=foot?'height':'width';
    grip.setAttribute('aria-orientation',foot?'horizontal':'vertical');
    grip.setAttribute('aria-label','Thumbnails '+far);
  }
  /* the open files are under the slide, up or waiting to come up */
  function dockFootOn(){
    var s=dockS();
    return dockHas('openpane')&&dockSide('openpane')==='bottom'
      &&(s.auto.bottom||!s.shut.openpane);
  }
  /* out, or down again: everything along the bottom together */
  function dockFootFly(on){
    var cl=deckEl.classList;
    cl.toggle('sheets-peek',on);cl.toggle('foot-out',on);
    if(cl.contains('film-bottom')) cl.toggle('film-peek',on);
    /* Scroll view's row of slides hides and comes with them */
    if(typeof svRail!=='undefined'&&svRail
       &&svRail.el.classList.contains('auto')) railPeekSet(svRail,on);
    if(on){
      shtFit();
      if(cl.contains('film-bottom')) filmKeepCurrent($('#film-list'));
    }
  }
  function dockFootBoot(){
    dockFilmNext=$('#deck-create').nextElementSibling;
    fcPopBoot();
  }
  /* ---- The side tabs ---- */
  function dockTab(id){
    var t=deckEl.querySelector('.pane-tab[data-pane="'+id+'"]');
    return t&&t.parentElement;
  }
  function dockRailOf(side){
    return $(side==='left'?'#pane-tabs-left':side==='right'?'#pane-tabs'
      :'#pane-tabs-bottom');
  }
  function dockTabsPaint(){
    var s=dockS(),n={left:0,right:0,bottom:0},cl=deckEl.classList;
    ['left','right','bottom'].forEach(function(side){
      var rail=dockRailOf(side);
      if(!rail) return;
      s.order.filter(function(id){return dockSide(id)===side;})
        .forEach(function(id,i){
          var w=dockTab(id);
          if(!w) return;
          if(rail.children[i]!==w) rail.insertBefore(w,rail.children[i]||null);
          /* along the bottom a panel in sight needs no tab: its row has
             the button that puts it away */
          var on=dockHas(id)&&(side!=='bottom'||s.shut[id]||s.auto.bottom);
          if(w.hidden===on) w.hidden=!on;
          if(on) n[side]++;
          var b=w.firstElementChild,t=b.querySelector('.pane-tab-t'),
            nm=dockName(id);
          if(t&&t.textContent!==nm){
            t.textContent=nm;
            w.lastElementChild.setAttribute('aria-label','Hide the '+nm+' tab');
          }
        });
    });
    var put=cl.contains('no-pane-tabs');
    cl.toggle('rail-left',!put&&!!n.left);
    cl.toggle('rail-right',!put&&!!n.right);
    cl.toggle('rail-bottom',!put&&!!n.bottom);
    dockTitles();homeShowSync();
  }
  /* The tabs of a side always fit beside the stage: with too little height
     they lose their icons and some of their spacing (.rail-tight). Asked
     again only when the height or the words have changed. */
  var dockFitWas='';
  function dockTabsFit(){
    var rails=[$('#pane-tabs-left'),$('#pane-tabs')];
    var key=stage.clientHeight+'|'+rails.map(function(r){
      return $$('.pane-tab-wrap:not([hidden])',r).map(function(w){
        return w.textContent;}).join();}).join('|');
    if(key===dockFitWas||!stage.clientHeight) return;
    dockFitWas=key;
    rails.forEach(function(r){
      r.classList.remove('rail-tight');
      if(r.scrollHeight>r.clientHeight+1) r.classList.add('rail-tight');
    });
  }
  /* what a panel is called where its tab's word changes with the file:
     its View tile, and its button along the foot on a phone */
  function dockTitles(){
    [['#vw-files','filespane'],['#vw-versions','film'],
     ['#sht-film','film']].forEach(function(x){
      var b=$(x[0]),nm=dockName(x[1]);
      if(b&&b.lastChild&&b.lastChild.nodeType===3
         &&b.lastChild.nodeValue!==' '+nm) b.lastChild.nodeValue=' '+nm;
    });
  }
  /* a side's tabs stand beside a panel that is out over the page, as they
     do beside one in its dock */
  function dockRailAt(side){
    var rail=dockRailOf(side),id=dockOut[side];
    if(!rail||side==='bottom') return;
    var el=id&&dockEl(id);
    rail.classList.toggle('rail-out',!!el);
    rail.style.setProperty('--rail-x',el?Math.round(el.offsetWidth)+'px':'');
  }
  /* ---- Opening and closing ---- */
  /* the rest of a side's panels go when one opens: one at a time */
  function paneClear(side,but){
    PANE_IDS.concat(DOCK_IDS).forEach(function(p){
      var el=p===but||p==='film'?null:$('#'+p);
      if(!el||el.hidden||dockLoose(el)) return;
      if((el.classList.contains('dock-left')?'left':'right')===side){
        if(p==='fmtpane') dockUnder=!!but&&!DOCK_PANELS[but]
          &&!el.classList.contains('dock-fly');
        el.hidden=true;
      }
    });
  }
  /* The Format panel follows what is selected. A pane opened in its place (a
     chart's steps, a flip book's pages) is about one thing, so when that
     closes the side is the panel's again. Not after a press on another tab,
     or on the panel's own. */
  var dockUnder=false;
  function paneShow(id){
    if(DOCK_PANELS[id]&&dockSide(id)===dockSide('fmtpane')) dockUnder=false;
    /* a folded group's pop-up that opened the pane would lie over it */
    $$('.rbn-foldmenu',deckEl).forEach(function(m){
      if(!m.hidden) overlayHide(m);});
    var s=dockS(),side=dockSide(id),el=id==='film'?null:$('#'+id),
      was=!!el&&el.hidden;
    if(DOCK_PANELS[id]) s.off[id]=false;
    if(DOCK_STAND[id]){
      if(side==='bottom') s.shut[id]=false; else s.open[side]=id;}
    dockKeep();
    if(DOCK_PANELS[id]&&s.auto[side]&&!(el&&dockLoose(el)&&!el.hidden)){
      syncPaneDock();dockFly(side,id,true);return;}
    if(side!=='bottom'){
      if(!(el&&dockLoose(el))) paneClear(side,id);
      if(el) el.hidden=false;
      if(was&&DOCK_STAND[id]) dockDraw(id);
    }
    paneSyncBtns();
    syncPaneDock();
  }
  function paneHide(id){
    var el=id==='film'?null:$('#'+id),s=dockS(),side=dockSide(id);
    if(id==='fmtpane') dockUnder=false;
    if(dockIsOut(id)){dockTuck(side);return;}
    if(DOCK_STAND[id]){
      if(side==='bottom') s.shut[id]=true;
      else if(s.open[side]===id) s.open[side]='';
      dockKeep();
    }
    /* already closed is nothing to do. applyPage closes the Versions pane
       on every render of a deck slide, and writing `hidden` onto a hidden
       pane is still a mutation, which the observer would answer with a
       second syncPaneDock, re-fitting the page twice per slide change.
       Nothing docked or undocked, so the stage keeps its size, unless the
       classes already disagree with the panes: a pane left open through a
       talk still docks again on the way back to the editor. */
    else if(el&&el.hidden){
      paneSyncBtns();
      if((!!dockedPane()&&mode==='edit')!==deckEl.classList.contains('pane-open'))
        syncPaneDock();
      return;
    }
    if(el&&side!=='bottom') el.hidden=true;
    paneSyncBtns();
    syncPaneDock();
  }
  /* out over the page, from a side that hides by itself. The bottom
     comes and goes as one. */
  function dockIsOut(id){
    var side=dockSide(id);
    return !!dockOut[side]&&(side==='bottom'||dockOut[side]===id);
  }
  /* a panel's own switch (its View tile, a key): shown, or put away */
  function dockToggle(id,on){
    if(on==null) on=!dockUp(id);
    if(on===dockUp(id)) return;
    if(on){paneShow(id);if(!DOCK_STAND[id]) dockDraw(id);} else paneHide(id);
  }
  /* « : the side down to its tabs, whatever it was showing */
  function dockShut(id){
    var side=dockSide(id),el=id==='film'?null:$('#'+id);
    if(side==='bottom'||dockIsOut(id)||(el&&dockLoose(el))){
      paneHide(id);return;}
    /* (a document's pages, on the left for the row along the bottom) */
    if(id==='film'&&dockS().side.film==='bottom') dockS().shut.film=true;
    if(side===dockSide('fmtpane')) dockUnder=false;
    dockS().open[side]='';dockKeep();
    if(el) el.hidden=true;
    paneSyncBtns();syncPaneDock();
  }
  /* a tab pressed: its panel, or away again when that is what is showing.
     On a side that hides by itself the press keeps the panel out until the
     next one, a press elsewhere or Esc. */
  function dockPress(id){
    var side=dockSide(id),el=id==='film'?null:$('#'+id);
    if(dockS().auto[side]&&!(el&&dockLoose(el)&&!el.hidden)){
      if(dockIsOut(id)&&dockHold===side) dockTuck(side);
      else dockFly(side,id,true);
      return;
    }
    if(dockUp(id)){dockShut(id);return;}
    paneShow(id);
    if(!DOCK_STAND[id]) dockDraw(id);
    if(id==='notespane'&&typeof notesCaret==='function') notesCaret();
  }
  /* the tab itself put away; the panel opens from View all the same */
  function dockTabOff(id){
    var nm=dockName(id);
    if(dockUp(id)) dockShut(id);
    dockS().off[id]=true;dockKeep();
    syncPaneDock();
    toast(nm+' tab hidden. View › Arrange panels brings it back',6000);
  }
  /* ---- Auto-hide ----
     A side's switch: its tabs stay at the window's edge and a panel comes
     out over the page when its tab is pointed at or pressed, so the slide
     keeps its size. It goes a moment after the pointer leaves it, unless
     it was pressed for or is being typed in. */
  var dockOut={left:'',right:'',bottom:''},dockHold='',
    dockGoT={left:0,right:0,bottom:0},dockComeT=0;
  function dockFly(side,id,held){
    clearTimeout(dockComeT);
    id=side==='bottom'?'foot':id;
    clearTimeout(dockGoT[side]);dockGoT[side]=0;
    if(dockOut[side]!==id) dockTuck(side);
    if(held) dockHold=side;
    if(dockOut[side]===id) return;
    dockOut[side]=id;
    if(DOCK_STAND[id]&&side!=='bottom'&&dockS().open[side]!==id){
      dockS().open[side]=id;dockKeep();}
    if(side==='bottom') dockFootFly(true);
    else if(id==='film') deckEl.classList.add('film-peek');
    else {
      var el=dockEl(id);
      el.classList.add('dock-fly');el.hidden=false;dockDraw(id);
    }
    dockRailAt(side);paneSyncBtns();
  }
  function dockTuck(side){
    var id=dockOut[side];
    if(!id) return;
    dockOut[side]='';if(dockHold===side) dockHold='';
    clearTimeout(dockGoT[side]);dockGoT[side]=0;
    if(side==='bottom') dockFootFly(false);
    else if(id==='film') deckEl.classList.remove('film-peek');
    else {
      var el=dockEl(id);
      el.hidden=true;el.classList.remove('dock-fly');
      if(typeof pjPvHide==='function') pjPvHide();
    }
    dockRailAt(side);paneSyncBtns();
  }
  /* a question asked over the page: nothing that was out stays over it */
  function dockTuckAll(){
    ['left','right','bottom'].forEach(dockTuck);
    fcPopHide();
  }
  function dockAutoSet(side,on){
    var s=dockS(),was='',out=dockOut[side];
    DOCK_IDS.forEach(function(id){
      if(dockSide(id)===side&&dockUp(id)&&!was) was=id;});
    s.auto[side]=!!on;dockKeep();
    if(on){
      if(side!=='bottom') paneClear(side);
      syncPaneDock();
      if(was) dockFly(side,was,false);
    } else {
      dockTuck(side);
      if(out&&out!=='foot') paneShow(out); else syncPaneDock();
      if(out&&out!=='foot'&&!DOCK_STAND[out]) dockDraw(out);
    }
    dockAutoPaint();
  }
  function dockAutoPaint(){
    $$('[data-dock-auto]',deckEl).forEach(function(b){
      var on=String(!!dockS().auto[dockSide(b.dataset.dockAuto)]);
      if(b.getAttribute('aria-pressed')!==on) b.setAttribute('aria-pressed',on);
    });
  }
  /* what a side brings out when the pointer reaches the window's edge */
  function dockLast(side){
    var s=dockS();
    if(s.open[side]&&dockHas(s.open[side])) return s.open[side];
    return s.order.filter(function(id){
      return dockSide(id)===side&&dockHas(id);})[0]||'';
  }
  /* what is out on a side, as elements */
  function dockOutEls(side){
    var id=dockOut[side];
    if(!id) return [];
    return (side!=='bottom'?[dockEl(id)]:[$('#deck-sheets'),
      typeof svRail!=='undefined'&&svRail?svRail.el:null,
      dockSide('film')==='bottom'?$('#deck-create'):null])
      .concat(dockRailOf(side)).filter(Boolean);
  }
  function dockInside(side,t){
    return !!t&&(dockOutEls(side).some(function(el){return el.contains(t);})
      ||!!(t.closest&&t.closest('.pj-menu,.pj-pv')));
  }
  /* being typed in, or a menu or a drag of its own up */
  function dockBusy(side,e){
    var a=document.activeElement;
    return dockHold===side||!!e.buttons||overlayStack.length>0||floatUp()
      ||!!(a&&a.matches&&a.matches('input,textarea,'
        +'[contenteditable="true"],:focus-visible')
        &&dockOutEls(side).some(function(el){return el.contains(a);}));
  }
  function dockMouse(e){
    if(mode!=='edit'||deckEl.hidden) return;
    fcPopMouse(e);
    var s=dockS();
    ['left','right','bottom'].forEach(function(side){
      if(!dockOut[side]){
        if(!s.auto[side]||e.buttons) return;
        var r=deckEl.getBoundingClientRect(),rail=dockRailOf(side),
          at=side==='left'?e.clientX<=r.left+3
            :side==='right'?e.clientX>=r.right-3:e.clientY>=r.bottom-5;
        if(!at||(rail&&rail.contains(e.target))
           ||deckEl.classList.contains('proj-up')) return;
        var id=dockLast(side);
        if(id) dockFly(side,id,false);
        return;
      }
      if(dockInside(side,e.target)||dockBusy(side,e)){
        clearTimeout(dockGoT[side]);dockGoT[side]=0;return;}
      if(!dockGoT[side]) dockGoT[side]=setTimeout(function(){
        dockGoT[side]=0;dockTuck(side);},320);
    });
  }
  /* ---- One side tab each for Layers and Speaker notes ----
     Home's two tiles for them are there only where the file has no such
     tab in sight (the side tabs put away, the one tab hidden, a kind of
     file with no such tab, or a window too narrow for side tabs), so
     neither is there twice. View has both either way. */
  var dockPhone=window.matchMedia&&matchMedia('(max-width:699.98px)');
  function homeShowSync(){
    var none=deckEl.classList.contains('no-pane-tabs')
      ||!!dockPhone&&dockPhone.matches,moved=false;
    [['#hm-layers','selpane'],['#hm-notes','notespane']].forEach(function(p){
      var b=$(p[0]),w=dockTab(p[1]),edge=!!w&&!w.hidden&&!none;
      if(b&&b.hidden!==edge){b.hidden=edge;moved=true;}
    });
    /* (the thumbnails have a button along the foot there) */
    var f=$('#sht-film'),foot=!!dockPhone&&dockPhone.matches&&dockHas('film')
      &&dockSide('film')!=='bottom';
    if(f&&f.hidden===foot){
      f.hidden=!foot;if(typeof shtFit==='function') shtFit();}
    if(moved&&typeof syncRibbonGroups==='function') syncRibbonGroups();
  }
  /* ---- A file's own panels ----
     A pane opened in one file does not follow into the next file opened,
     where it would take room from a slide it was never opened for; going
     back puts the side tabs' panes back. Called on every arrival
     (openDeck). */
  var panesFile='',panesOfFile={};
  var PANES_BACK=['fmtpane','selpane','notespane','linkpane','citepane',
    'animpane'];
  function panesOpen(){
    return PANE_IDS.filter(function(p){
      var el=$('#'+p);
      return !!el&&(!el.hidden||(p==='fmtpane'&&dockUnder))&&!DOCK_STAND[p]
        &&!el.classList.contains('dock-fly');});
  }
  function panesArriving(nm){
    if(!nm||nm===panesFile) return;
    var open=panesOpen();
    if(panesFile) panesOfFile[panesFile]=open;
    panesFile=nm;
    var want=panesOfFile[nm]||[];
    open.forEach(function(p){if(want.indexOf(p)<0) paneHide(p);});
    want.forEach(function(p){
      var el=$('#'+p);
      if(!el||!el.hidden||PANES_BACK.indexOf(p)<0
         ||(dockS().auto[dockSide(p)]&&!dockLoose(el))) return;
      paneShow(p);dockDraw(p);
    });
  }
  /* ---- The stage makes room ----
     Every pane is an .selpane in the stage wrapper. Rather than have each
     one remember to tell the stage, ask the DOM: if any is open, dock.
     Called after anything that opens or closes one.

     Only a pane still in its default place is docked. wirePane sets
     right:auto the moment one is dragged, and a pane deliberately moved is
     floating, so reserving a strip for it would leave a gap beside
     nothing. A maximised pane is over the page, not beside it: the page
     keeps its size under it for when it is restored. */
  function syncPaneDock(){
    var was=paneDockState();
    dockSettle();
    var docked=dockedPane('right'),left=dockedPane('left'),
      edit=mode==='edit',cl=deckEl.classList;
    /* reserve the width the pane actually has: it is resizable, and a
       strip sized to the default would leave a widened pane over the
       page again */
    if(docked) paneWSet(Math.round(docked.offsetWidth||232)+'px',
      docked.classList.contains('own-w'));
    cl.toggle('pane-open',!!docked&&edit);
    cl.toggle('pane-left-open',!!left&&edit);
    var lw=left?Math.round(left.offsetWidth||232)+'px':'';
    if(stage.style.getPropertyValue('--pane-left-w')!==lw)
      [stage,$('#story-strip'),$('#deck-notes'),$('#pane-tabs-left'),
        $('#pane-tabs-bottom'),$('#rulers'),$('#deck-sheets'),$('.sv-rail')]
        .forEach(function(el){
          if(el) el.style.setProperty('--pane-left-w',lw);});
    $$('.selpane',deckEl).forEach(function(p){
      var lo=p.style.right==='auto';
      if(p.classList.contains('pane-loose')!==lo)
        p.classList.toggle('pane-loose',lo);});
    dockTabsPaint();paneSyncBtns();
    /* the page is fitted to the stage's width, so the stage changing size
       has to re-fit it, or the slide keeps the size it had before the
       pane opened and the pane lands on top of it. Only then: every slide
       change hides the already-hidden Versions pane, the observer hears
       the write, and each call would re-render every item twice for a
       stage that had not moved. What the docks do to the stage is the
       input: unchanged by this call and the same as the last one fitted
       is no change. (applyZoom does nothing while the deck is hidden or
       has no page, so neither counts as fitted.) */
    var dock=paneDockState();
    if(deckEl.hidden||!stage.querySelector('.slide')){paneDockWas=null;return;}
    if(dock===was&&dock===paneDockWas){dockTabsFit();return;}
    paneDockWas=dock;
    /* a logbook's page, at the zoom it opened with, fitted to the room left
       beside the pane (57h lbDockZoom) */
    if(typeof lbDockZoom==='function') lbDockZoom();
    applyZoom();
    /* the thumbnails stood on their side, or back up: drawn at that size */
    if(dockFilmTurned){dockFilmTurned=false;renderFilm();}
  }
  var paneDockWas=null;
  function paneDockState(){
    var cl=deckEl.classList;
    return ['pane-open','pane-left-open','strip-off','film-right','film-auto',
      'film-bottom','rail-left','rail-right','rail-bottom','lb-nav-on']
      .filter(function(c){return cl.contains(c);})
      .concat([stage.style.getPropertyValue('--pane-left-w'),paneWNow,mode])
      .join('|');
  }
  /* The pane's width, written on what reads it. deck.css sizes by --pane-w
     the stage's right padding, a pane's own default width, the side's tabs
     beside an open pane, the end of the story strip that the pane lies
     over, and the end of the rows along the bottom. A custom property on
     the deck is inherited by every element in the editor, so each step of
     dragging a pane's edge would restyle all of them. It is written on
     those elements instead. deck.css's .deck{--pane-w:272px}
     is the value before the first write. `own`: a pane with a width of its
     own (.own-w), wider while it has code in it. The rest of the page makes
     room for it, and no pane takes its width from it. */
  var paneWNow='';
  function paneWSet(v,own){
    if(v===paneWNow) return;
    paneWNow=v;
    $$('.deck-stage,'+(own?'':'.selpane,')+'.pane-tabs,.story-strip,'
      +'.deck-notes,.deck-sheets,.sv-rail',deckEl).forEach(function(el){
        el.style.setProperty('--pane-w',v);});
  }
  /* ---- panes can be dragged by the header and resized by their edge;
     both are remembered per pane across sessions. ---- */
  var PANE_KEY='jv-panes',PANE_MIN=190;
  function paneStore(){
    try{return JSON.parse(lsGet(PANE_KEY)||'{}');}catch(e){return {};}
  }
  function paneSave(id,box){
    var st=paneStore();st[id]=box;lsSet(PANE_KEY,JSON.stringify(st));
  }
  /* a floated pane back in its dock */
  function paneDockBack(pane){
    ['left','top','right','bottom','height'].forEach(function(k){
      pane.style[k]='';});
    paneSave(pane.id,{w:pane.offsetWidth});   /* the dock sizes its height */
    if(DOCK_PANELS[pane.id]) dockWPut(dockSide(pane.id));
  }
  function wirePane(pane){
    if(!pane||pane._wired) return;pane._wired=1;
    var id=pane.id,h=pane.querySelector('.selpane-h');
    /* The edge that is dragged is the one beside the slide: a full-height
       strip that sets the width, or moves the left edge of a floated
       pane. The arrow keys do the same with the strip focused, and a
       double-click gives the usual width back. The ResizeObserver below
       remembers the result. */
    if(!pane.querySelector('.selpane-grip')){
      var grip=document.createElement('div');
      grip.className='selpane-grip';
      grip.tabIndex=0;grip.setAttribute('role','separator');
      grip.setAttribute('aria-orientation','vertical');
      grip.setAttribute('aria-label','Panel width');
      var toLeft=function(){return pane.classList.contains('dock-left');};
      var widthSet=function(w){
        pane.style.width=Math.max(PANE_MIN,Math.min(window.innerWidth-40,w))+'px';
        if(dockOut.left===id||dockOut.right===id)
          dockRailAt(dockSide(id));
      };
      /* a side's panels share its width */
      var widthKeep=function(w){
        if(DOCK_PANELS[id]&&!dockLoose(pane)) dockWSet(dockSide(id),w);
        syncPaneDock();
      };
      grip.addEventListener('pointerdown',function(ev){
        if(ev.button) return;
        ev.preventDefault();ev.stopPropagation();
        var r0=pane.getBoundingClientRect(),right=r0.right;
        var hostR=pane.offsetParent
          ?pane.offsetParent.getBoundingClientRect():{left:0};
        var floating=(pane.style.right==='auto');
        function mv(e2){
          widthSet(toLeft()&&!floating?e2.clientX-r0.left:right-e2.clientX);
          if(floating) pane.style.left=(right-pane.offsetWidth-hostR.left)+'px';
        }
        function up(){
          document.removeEventListener('pointermove',mv);
          document.removeEventListener('pointerup',up);
          widthKeep(pane.offsetWidth);
        }
        document.addEventListener('pointermove',mv);
        document.addEventListener('pointerup',up);
      });
      grip.addEventListener('dblclick',function(){
        pane.style.width='';widthKeep(0);});
      grip.addEventListener('keydown',function(ev){
        var step=ev.key==='ArrowLeft'?-1:ev.key==='ArrowRight'?1:0;
        if(!step) return;
        ev.preventDefault();ev.stopPropagation();
        widthSet(pane.offsetWidth+step*(toLeft()?1:-1)*(ev.shiftKey?80:20));
        widthKeep(pane.offsetWidth);
      });
      pane.appendChild(grip);
    }
    /* moved and resized are different states. A pane keeps its docked
       anchors until it is dragged; resizing changes only its size. The
       ResizeObserver below fires when a pane is first shown, so treating
       the two alike would record an x/y for every pane, load it as
       "moved", and stop it ever docking again. */
    function place(box){
      var host=pane.offsetParent;
      var hw=host?host.clientWidth:innerWidth;
      var hh=host?host.clientHeight:innerHeight;
      if(box.moved){
        /* moving is what detaches it from the edge it was docked to */
        pane.style.right='auto';pane.style.bottom='auto';
        pane.style.left=Math.max(0,Math.min(hw-80,box.x))+'px';
        pane.style.top=Math.max(0,Math.min(hh-60,box.y))+'px';
      }
      if(box.w) pane.style.width=Math.min(hw,box.w)+'px';
      /* (one in its dock is as tall as the dock) */
      if(box.h&&box.moved) pane.style.height=Math.min(hh,box.h)+'px';
    }
    var saved=paneStore()[id];
    if(saved&&(saved.moved||!DOCK_PANELS[id])) place(saved);
    if(h){
      h.style.cursor='move';
      h.addEventListener('pointerdown',function(ev){
        if(ev.button||ev.target.closest('button,input,select')) return;
        ev.preventDefault();
        var hostR=pane.offsetParent
          ?pane.offsetParent.getBoundingClientRect()
          :{left:0,top:0};   /* a fixed pane drags in viewport space */
        var r=pane.getBoundingClientRect();
        var dx=ev.clientX-r.left,dy=ev.clientY-r.top,on=false;
        function mv(e2){
          /* a press that shook a little is a press */
          if(!on&&Math.abs(e2.clientX-ev.clientX)
            +Math.abs(e2.clientY-ev.clientY)<5) return;
          if(!on){
            on=true;
            /* the height survives the drag. A docked pane is sized by its
               top and bottom anchors, and the first move sets bottom:auto,
               which would collapse the pane to its content. Its measured
               height is written first. */
            if(!pane.style.height)
              pane.style.height=Math.round(r.height)+'px';
            if(dockOut[dockSide(id)]===id){
              dockTuck(dockSide(id));pane.hidden=false;}
          }
          place({moved:1,x:e2.clientX-hostR.left-dx,
            y:e2.clientY-hostR.top-dy});
        }
        function up(){
          document.removeEventListener('pointermove',mv);
          document.removeEventListener('pointerup',up);
          if(!on) return;
          /* letting go at a side docks the pane there: the anchors come
             back and `moved` is not written */
          var host=pane.offsetParent,hw=host?host.clientWidth:innerWidth;
          var pr=pane.getBoundingClientRect();
          var hr=host?host.getBoundingClientRect():{left:0,top:0};
          var top=(pr.top-hr.top)<=60;
          var to=top&&(hw-(pr.right-hr.left))<=40?'right'
            :top&&DOCK_PANELS[id]&&(pr.left-hr.left)<=40?'left':'';
          if(to){
            paneDockBack(pane);
            if(DOCK_PANELS[id]){
              if(dockSide(id)!==to) dockMove(id,to); else paneShow(id);}
            syncPaneDock();
            return;
          }
          /* `moved` is set here and only here: a drag is the one gesture
             that means "I want this somewhere else" */
          paneSave(id,{moved:1,x:pane.offsetLeft,y:pane.offsetTop,
            w:pane.offsetWidth,h:pane.offsetHeight});
          syncPaneDock();
        }
        document.addEventListener('pointermove',mv);
        document.addEventListener('pointerup',up);
      });
    }
    /* a resize is remembered too - and only the size, so a resize never
       counts as a move */
    if(window.ResizeObserver) new ResizeObserver(function(){
      if(pane.hidden||!pane.offsetParent) return;
      if(DOCK_PANELS[id]&&!dockLoose(pane)){
        requestAnimationFrame(syncPaneDock);return;}
      var st=paneStore()[id]||{};
      if(Math.abs((st.w||0)-pane.offsetWidth)<3
        &&Math.abs((st.h||0)-pane.offsetHeight)<3) return;
      st.w=pane.offsetWidth;st.h=pane.offsetHeight;
      paneSave(id,st);
      /* a widened pane needs a wider strip reserved for it, but not from
         inside the observer callback: syncPaneDock re-fits the page, the
         page reflows, and the browser reports "ResizeObserver loop
         completed with undelivered notifications". One frame later is
         outside the loop. */
      if(!st.moved) requestAnimationFrame(syncPaneDock);
    }).observe(pane);
  }
  /* Pop out: over the page, where it can be put anywhere, or back */
  function panePop(id){
    var p=$('#'+id);
    if(!p) return;
    if(p.style.right==='auto'){
      paneDockBack(p);
      paneShow(id);
    } else {
      var r=p.getBoundingClientRect(),h=p.offsetParent
        ?p.offsetParent.getBoundingClientRect():{left:0,top:0};
      if(dockOut[dockSide(id)]===id){dockTuck(dockSide(id));p.hidden=false;}
      p.style.width=Math.round(r.width)+'px';
      p.style.height=Math.round(r.height)+'px';
      p.style.left=Math.max(8,r.left-h.left-18)+'px';
      p.style.top=Math.max(8,r.top-h.top+18)+'px';
      p.style.right='auto';p.style.bottom='auto';
      paneSave(id,{moved:1,x:p.offsetLeft,y:p.offsetTop,
        w:p.offsetWidth,h:p.offsetHeight});
    }
    syncPaneDock();
    panePopWords();
  }
  function panePopWords(){
    $$('[data-pane-pop]',deckEl).forEach(function(b){
      var p=$('#'+b.dataset.panePop),out=!!p&&p.style.right==='auto';
      b.textContent=out?'Dock':'Pop out';
      b.title=out?'Put this panel back at the side'
        :'Take this panel out, to put it anywhere';
    });
  }
  /* View > Side tabs puts the tabs away; the panels still open from
     View > Panels */
  function dockTabsSet(on,save){
    var vt=$('#vw-panetabs');
    deckEl.classList.toggle('no-pane-tabs',!on);
    if(vt) vt.setAttribute('aria-pressed',String(on));
    if(save) lsSet('jv-pane-tabs',on?'':'0');
    dockTabsPaint();
  }
  function docksBoot(){
    dockWPut('left');dockWPut('right');
    /* every inspector pane can be dragged and resized */
    PANE_IDS.concat(['filespane','openpane']).forEach(function(id){
      wirePane(document.getElementById(id));});
    DOCK_IDS.forEach(function(id){
      var el=id==='film'?null:$('#'+id);
      if(el) el.classList.toggle('dock-left',dockSide(id)==='left');
    });
    /* Panes are opened from many places, and one of them forgetting to dock
       would leave a pane covering the page. So WATCH the attribute instead
       of trusting the call sites. */
    if(window.MutationObserver){
      var t=null,ob=new MutationObserver(function(){
        clearTimeout(t);t=setTimeout(syncPaneDock,0);
      });
      $$('.selpane',deckEl).forEach(function(p){
        ob.observe(p,{attributes:true,attributeFilter:['hidden']});});
    }
    dockTabsSet(lsGet('jv-pane-tabs')!=='0',false);
    deckEl.addEventListener('click',function(e){
      var b=e.target.closest&&e.target.closest('.pane-tab,[data-tab-off],'
        +'[data-dock-auto],[data-dock-shut],[data-pane-pop]');
      if(!b) return;
      var d=b.dataset;
      if(dockDragged){dockDragged=false;return;}
      if(d.pane) dockPress(d.pane);
      else if(d.tabOff) dockTabOff(d.tabOff);
      else if(d.dockAuto) dockAutoSet(dockSide(d.dockAuto),
        !dockS().auto[dockSide(d.dockAuto)]);
      else if(d.dockShut) dockShut(d.dockShut);
      else if(d.panePop) panePop(d.panePop);
    });
    /* pointed at, on a side that hides by itself */
    $$('.pane-tab',deckEl).forEach(function(b){
      b.addEventListener('mouseenter',function(e){
        var id=b.dataset.pane,side=dockSide(id);
        clearTimeout(dockComeT);
        if(!dockS().auto[side]||dockOut[side]===id||e.buttons) return;
        dockComeT=setTimeout(function(){
          if(b.matches(':hover')) dockFly(side,id,dockHold===side);
        },dockOut[side]?160:110);
      });
      b.addEventListener('mouseleave',function(){clearTimeout(dockComeT);});
      b.addEventListener('contextmenu',function(e){
        e.preventDefault();dockTabMenu(b.dataset.pane,e);});
      b.addEventListener('pointerdown',function(e){
        dockDragStart(b.dataset.pane,e);});
    });
    if(dockPhone&&dockPhone.addEventListener)
      dockPhone.addEventListener('change',homeShowSync);
    document.addEventListener('mousemove',dockMouse,{passive:true});
    /* the keyboard going into a bar that is waiting below the window */
    ['#deck-sheets','#deck-create'].forEach(function(sel){
      $(sel).addEventListener('focusin',function(e){
        var id=sel==='#deck-sheets'?'openpane':'film',side=dockSide(id);
        if(mode==='edit'&&dockS().auto[side]&&!dockIsOut(id)
           &&e.target.matches(':focus-visible')) dockFly(side,id,false);
      });
    });
    document.addEventListener('pointerdown',function(e){
      if(!dockHold||!e.target.closest) return;
      if(dockInside(dockHold,e.target)
         ||e.target.closest(
           '.sh-menu,.dc-menu,#vw-files,#vw-versions,#sht-film')) return;
      dockTuck(dockHold);
    },true);
    document.addEventListener('keydown',function(e){
      if(e.key==='Escape'&&dockHold) dockTuck(dockHold);});
    /* (a phone: the slide, page or heading chosen in it is what was wanted,
       and the pane goes from in front of it) */
    $('#deck-create').addEventListener('click',function(e){
      if(dockPhone&&dockPhone.matches&&dockIsOut('film')
         &&e.target.closest('.film-row,.lb-nav-i')
         &&!e.target.closest('button:not(.lb-nav-i),input'))
        dockTuck(dockSide('film'));
    });
    [['#vw-files','filespane'],['#vw-versions','film'],['#sht-film','film'],
     ['#vw-linked-pane','linkpane'],['#vw-format','fmtpane']]
      .forEach(function(x){
      var b=$(x[0]);
      if(b) b.addEventListener('click',function(){dockToggle(x[1]);});
    });
    var vt=$('#vw-panetabs');
    if(vt) vt.addEventListener('click',function(){
      var on=deckEl.classList.contains('no-pane-tabs');
      dockTabsSet(on,true);
      syncPaneDock();
      if(!on) toast('Side tabs hidden. View › Side tabs brings them back');
    });
    var va=$('#vw-arrange');
    if(va) va.addEventListener('click',function(){dockArrange(va);});
    panePopWords();dockAutoPaint();dockFootBoot();
    syncPaneDock();
  }
  /* ---- Moving a panel ----
     A tab is dragged to the other side, or up and down its own; Thumbnails
     and the open files go along the bottom as well. The same is in the
     tab's right-click menu and in View > Arrange panels. */
  function dockMove(id,to,before){
    var s=dockS(),from=s.side[id],up=dockUp(id),
      el=(id==='film'||id==='openpane')?null:dockEl(id);
    if(!DOCK_PANELS[id]||(to==='bottom'&&!DOCK_FOOT[id])) return;
    if(before!==undefined&&before!==id){
      s.order.splice(s.order.indexOf(id),1);
      var at=before?s.order.indexOf(before):-1;
      s.order.splice(at<0?s.order.length:at,0,id);
    }
    s.off[id]=false;
    if(from!==to){
      dockTuckAll();
      s.side[id]=to;
      if(id==='openpane'){
        $('#openpane').hidden=true;
        $('#openpane').classList.toggle('dock-left',to==='left');
      }
      if(s.open[from]===id) s.open[from]='';
      if(DOCK_FOOT[id]) s.shut[id]=false;
      if(to!=='bottom') dockWPut(to);
      if(el){
        el.hidden=true;
        el.classList.toggle('dock-left',to==='left');
        if(el.style.right==='auto') paneDockBack(el);
      }
      dockKeep();
      /* moved while it was showing, it shows where it went */
      if(to!=='bottom'&&(up||from==='bottom')){
        if(!s.auto[to]){paneShow(id);if(!DOCK_STAND[id]) dockDraw(id);}
        else if(DOCK_STAND[id]) s.open[to]=id;
      }
    }
    dockKeep();
    syncPaneDock();dockAutoPaint();
  }
  function dockOffSet(id,off){
    if(off){if(dockUp(id)) dockShut(id);}
    dockS().off[id]=!!off;dockKeep();
    syncPaneDock();
  }
  /* everything where it starts out */
  function dockReset(){
    dockTuckAll();
    DOCK_IDS.forEach(function(id){
      var el=id==='film'?null:dockEl(id);
      if(!el) return;
      if(el.style.right==='auto') paneDockBack(el);
      el.hidden=true;
    });
    dockSt=dockNorm({});dockKeep();
    dockWPut('left');dockWPut('right');
    DOCK_IDS.forEach(function(id){
      var el=id==='film'?null:dockEl(id);
      if(el) el.classList.toggle('dock-left',dockSide(id)==='left');});
    dockTabsSet(true,true);
    syncPaneDock();dockAutoPaint();panePopWords();
  }
  var DOCK_TO=[['left','Move to the left',{ic:'dockleft'}],
    ['right','Move to the right',{ic:'dockright'}],
    ['bottom','Move to the bottom',{ic:'dockfoot'}]];
  function dockTabMenu(id,ev){
    var l=cmList('dock-menu'),m=l.m,side=dockSide(id),to=[],here=[],
      auto=!!dockS().auto[side],el=id==='film'||side==='bottom'?null:dockEl(id);
    DOCK_TO.forEach(function(p){
      if(p[0]!==side&&(p[0]!=='bottom'||DOCK_FOOT[id]))
        to.push(cmRow(m,p[1],'',function(){dockMove(id,p[0]);},null,p[2].ic));
    });
    here.push(cmOn(cmRow(m,'Auto-hide this side','',function(){
      dockAutoSet(side,!auto);},null,'autohide'),auto));
    if(el&&el.querySelector('[data-pane-pop]'))
      here.push(cmRow(m,dockLoose(el)?'Put back at the side'
        :'Pop out over the page','',function(){
          if(!dockLoose(el)&&!dockUp(id)) dockPress(id);
          panePop(id);},null,'window'));
    l.group(to);l.group(here);
    l.group([cmRow(m,'Hide this tab','',function(){dockTabOff(id);},null,
      'exit'),
      cmRow(m,'Arrange panels','',function(){dockArrange(null);},null,
        'panels')]);
    l.open(ev);
    m.querySelector('button').focus();
  }
  /* The whole arrangement in one small table: a row for each panel this
     file has, a column for each place it can be */
  var DOCK_COLS=[['left','Left'],['right','Right'],['bottom','Bottom'],
    ['off','Off']];
  function dockArrange(btn){
    var m=document.createElement('div');
    m.className='sh-menu opt-panel dock-arr';
    m.setAttribute('role','dialog');m.setAttribute('aria-label','Arrange panels');
    function draw(){
      var s=dockS(),at=document.activeElement,
        key=m.contains(at)&&at.dataset?at.dataset.k:'';
      m.innerHTML='';
      var g=document.createElement('div');g.className='dock-grid';
      function cell(tag,cls,words){
        var c=document.createElement(tag);
        if(cls) c.className=cls;
        if(words) c.textContent=words;
        g.appendChild(c);return c;
      }
      function put(type,k,on,say,fn){
        var l=cell('label','dock-cell'),i=document.createElement('input');
        i.type=type;i.checked=on;i.dataset.k=k;
        if(type==='radio') i.name='dock-'+k.split(':')[0];
        i.setAttribute('aria-label',say);i.title=say;
        i.addEventListener('change',function(){fn(i.checked);draw();});
        l.appendChild(i);
      }
      cell('span');
      DOCK_COLS.forEach(function(c){cell('span','dock-col',c[1]);});
      s.order.filter(dockCan).forEach(function(id){
        var nm=dockName(id);
        cell('span','dock-row',nm);
        DOCK_COLS.forEach(function(c){
          if(c[0]==='bottom'&&!DOCK_FOOT[id]){cell('span');return;}
          var on=c[0]==='off'?s.off[id]:!s.off[id]&&s.side[id]===c[0];
          put('radio',id+':'+c[0],on,c[0]==='off'?'No '+nm+' tab'
            :nm+' on the '+c[0],function(){
              if(c[0]==='off') dockOffSet(id,true); else dockMove(id,c[0]);});
        });
      });
      cell('span','dock-row dock-last','Auto-hide');
      ['left','right','bottom'].forEach(function(side){
        put('checkbox','auto:'+side,s.auto[side],
          'Hide the '+side+' panels until you point at their tab',
          function(v){dockAutoSet(side,v);});
        g.lastElementChild.classList.add('dock-last');
      });
      cell('span','dock-last');
      m.appendChild(g);
      var b=document.createElement('button');
      b.type='button';b.className='dbtn rbn-sm dock-back';b.dataset.k='back';
      b.innerHTML=bic('undo')+' Put everything back';
      b.addEventListener('click',function(){dockReset();draw();});
      m.appendChild(b);
      if(key){
        var f=m.querySelector('[data-k="'+key+'"]');
        if(f) f.focus();}
    }
    draw();
    overlayMount(btn,m);
    if(!btn){
      m.style.position='fixed';m.style.zIndex='240';
      m.style.left=Math.round((innerWidth-m.offsetWidth)/2)+'px';
      m.style.top=Math.round((innerHeight-m.offsetHeight)/2)+'px';
    }
    var on=m.querySelector('input:checked');
    if(on) on.focus();
  }
  /* The drag. Past 6px the tab is picked up: the sides it can go to light
     up, a line shows where it lands among the tabs, Escape puts it back,
     and the click its release makes is not a press. */
  var dockDragged=false,dockDrag=null;
  function dockDragStart(id,e){
    if(e.button||e.pointerType==='touch'||dockDrag) return;
    dockDrag={id:id,x:e.clientX,y:e.clientY,on:false,to:'',before:''};
    document.addEventListener('pointermove',dockDragMove,true);
    document.addEventListener('pointerup',dockDragEnd,true);
    document.addEventListener('pointercancel',dockDragStop,true);
    document.addEventListener('keydown',dockDragKey,true);
  }
  function dockZones(){
    var r=$('#deck-stagewrap').getBoundingClientRect(),
      d=deckEl.getBoundingClientRect(),w=Math.min(220,(d.right-d.left)/4),
      a=$('#pane-tabs-left').getBoundingClientRect(),
      b=$('#pane-tabs').getBoundingClientRect();
    /* a side takes in its own tabs, which stand further in beside a panel
       that is open */
    var l=a.width?Math.max(w,a.right-d.left+10):w,
      e=b.width?Math.max(w,d.right-b.left+10):w;
    function tall(s){
      return (deckEl.classList.contains('tall-'+s)?d.bottom:r.bottom)-r.top;}
    var z=[['left',d.left,r.top,l,tall('left')],
      ['right',d.right-e,r.top,e,tall('right')]];
    if(DOCK_FOOT[dockDrag.id])
      z.unshift(['bottom',d.left+l,r.bottom-110,d.right-d.left-l-e,110]);
    return z;
  }
  function dockDragMove(e){
    var g=dockDrag;
    if(!g) return;
    if(!g.on){
      if(Math.abs(e.clientX-g.x)+Math.abs(e.clientY-g.y)<7) return;
      g.on=true;dockTuckAll();
      document.body.classList.add('dock-dragging');
      dockTab(g.id).classList.add('dock-lifted');
      g.ghost=document.createElement('div');g.ghost.className='dock-ghost';
      g.ghost.textContent=dockName(g.id);
      document.body.appendChild(g.ghost);
      g.marks=dockZones().map(function(z){
        var b=document.createElement('div');b.className='dock-zone';
        b.dataset.side=z[0];
        b.style.cssText='left:'+z[1]+'px;top:'+z[2]+'px;width:'+z[3]
          +'px;height:'+z[4]+'px';
        document.body.appendChild(b);return b;});
      g.line=document.createElement('div');g.line.className='dock-line';
      g.line.hidden=true;document.body.appendChild(g.line);
    }
    e.preventDefault();
    g.ghost.style.left=e.clientX+12+'px';g.ghost.style.top=e.clientY+10+'px';
    g.to='';
    g.marks.forEach(function(b){
      var r=b.getBoundingClientRect(),hit=!g.to&&e.clientX>=r.left
        &&e.clientX<=r.right&&e.clientY>=r.top&&e.clientY<=r.bottom;
      if(hit) g.to=b.dataset.side;
      b.classList.toggle('on',hit);
    });
    /* its place among that side's tabs, by the pointer's height */
    g.before='';g.line.hidden=true;
    if(g.to&&g.to!=='bottom'){
      var tabs=dockS().order.filter(function(id){
        var w=dockTab(id);
        return id!==g.id&&dockSide(id)===g.to&&w&&!w.hidden;}),last=null;
      tabs.forEach(function(id){
        var r=dockTab(id).getBoundingClientRect();
        if(!g.before&&e.clientY<r.top+r.height/2){g.before=id;last=[r,r.top];}
      });
      if(!last&&tabs.length){
        var z=dockTab(tabs[tabs.length-1]).getBoundingClientRect();
        last=[z,z.bottom];
      }
      if(last&&last[0].width){
        g.line.hidden=false;
        g.line.style.cssText='left:'+last[0].left+'px;top:'+(last[1]-2)
          +'px;width:'+last[0].width+'px';
      }
    }
  }
  function dockDragStop(){
    var g=dockDrag;
    dockDrag=null;
    document.removeEventListener('pointermove',dockDragMove,true);
    document.removeEventListener('pointerup',dockDragEnd,true);
    document.removeEventListener('pointercancel',dockDragStop,true);
    document.removeEventListener('keydown',dockDragKey,true);
    if(!g||!g.on) return;
    document.body.classList.remove('dock-dragging');
    dockTab(g.id).classList.remove('dock-lifted');
    [g.ghost,g.line].concat(g.marks).forEach(function(x){x.remove();});
    /* the click that follows the release is not a press on the tab */
    dockDragged=true;setTimeout(function(){dockDragged=false;},0);
  }
  function dockDragEnd(){
    var g=dockDrag;
    dockDragStop();
    if(g&&g.on&&g.to) dockMove(g.id,g.to,g.to==='bottom'?undefined:g.before);
  }
  function dockDragKey(e){
    if(e.key!=='Escape') return;
    e.preventDefault();e.stopPropagation();dockDragStop();
  }
  /* ---- File control, over its button ----
     Pointing at File control in the bar under the slide brings its list up
     right over the button, to look at or open a file from; a press opens
     its page. Not while the list is in sight already. */
  var fcPopT=0,fcGoT=0;
  function fcPopOn(){return $('#filespane').classList.contains('fp-pop');}
  function fcPopShow(){
    var b=$('#sht-contents'),p=$('#filespane');
    if(p.getClientRects().length||!projOn()||$('#deck-folder')||mode!=='edit'
       ||dockSide('openpane')!=='bottom'||b.hidden) return;
    p.classList.add('fp-pop');p.style.width='';p.hidden=false;
    dockDraw('filespane');
    var r=b.getBoundingClientRect();
    p.style.left=Math.round(Math.max(8,Math.min(r.left,
      innerWidth-p.offsetWidth-8)))+'px';
    p.style.bottom=Math.round(innerHeight-r.top)+'px';
  }
  function fcPopHide(){
    clearTimeout(fcPopT);clearTimeout(fcGoT);fcGoT=0;
    if(!fcPopOn()) return;
    var p=$('#filespane');
    p.hidden=true;p.classList.remove('fp-pop');
    p.style.left='';p.style.bottom='';
    dockWPut(dockSide('filespane'));
    /* back at its side, where it was open under a page of the project's */
    dockSettle();
    if(!p.hidden) syncPaneDock();
    if(typeof pjPvHide==='function') pjPvHide();
  }
  function fcPopMouse(e){
    if(!fcPopOn()) return;
    var p=$('#filespane'),t=e.target,a=document.activeElement;
    var stay=p.contains(t)||$('#sht-contents').contains(t)
      ||!!(t.closest&&t.closest('.pj-menu,.pj-pv'))
      ||!!e.buttons||overlayStack.length>0
      ||!!(a&&p.contains(a)&&a.matches('input'));
    if(stay){clearTimeout(fcGoT);fcGoT=0;return;}
    if(!fcGoT) fcGoT=setTimeout(fcPopHide,300);
  }
  function fcPopBoot(){
    var b=$('#sht-contents');
    b.addEventListener('mouseenter',function(e){
      clearTimeout(fcPopT);
      if(!e.buttons) fcPopT=setTimeout(fcPopShow,180);
    });
    b.addEventListener('mouseleave',function(){clearTimeout(fcPopT);});
    b.addEventListener('click',fcPopHide);
    document.addEventListener('pointerdown',function(e){
      if(fcPopOn()&&e.target.closest&&!e.target.closest('#filespane,'
        +'#sht-contents,.pj-menu,.pj-pv,.sh-menu')) fcPopHide();
    },true);
    document.addEventListener('keydown',function(e){
      if(e.key==='Escape'&&fcPopOn()) fcPopHide();});
  }
