/* 51-talk-tools.js: the laser, magnifier and other tools used while presenting.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- The talk's own tools ----
     Three tools a presenter uses in front of a room, none of which touch
     the deck: a laser dot that follows the pointer, a magnifier that shows
     the slide under the pointer at twice the size, and a black screen. Each
     is one key in the show (P, M, B) and one button on the Talk panel, and
     Escape puts everything down. They exist in view mode only, like the
     panel, and are facts about the room, not the deck, so nothing here is
     stored.

     The magnifier is a clone of the slide, scaled, inside a round window
     that rides with the pointer. It is a picture, so nothing in it can take
     a click (pointer-events:none on the whole lens) and a click still
     advances. The clone is refreshed when the slide's DOM changes (a build,
     a page turn, a new slide) through a MutationObserver that is connected
     only while the lens is up. */
  var talkTool='',talkBlackEl=null,laserEl=null,lensEl=null,lensIn=null;
  var lensObs=null,lensSyncT=null,lensPt=null;
  var LENS_D=300,LENS_Z=2;
  function talkToolsSync(){
    [['talk-laser','laser'],['talk-lens','lens']].forEach(function(p){
      var b=$('#'+p[0]); if(!b) return;
      b.setAttribute('aria-pressed',(talkTool===p[1]).toString());
    });
    var bb=$('#talk-black');
    if(bb) bb.setAttribute('aria-pressed',(!!talkBlackEl).toString());
    document.body.classList.toggle('jv-laser',talkTool==='laser');
    document.body.classList.toggle('jv-lens',talkTool==='lens');
    ptrSay();
    /* the pointer the people following along see is this one */
    if(typeof liveLeadSoon==='function') liveLeadSoon();
  }
  /* ---- The pointer in the show ----
     It goes once it has rested on the slide a moment, and comes back as it
     moves; under the laser the dot is all there is. Over the show's own
     buttons it stays. */
  var PTR_REST=2500,ptrT=0,ptrRest=false;
  function ptrSay(){
    if(stage) stage.classList.toggle('ptr-off',
      mode==='view'&&(ptrRest||talkTool==='laser'));
  }
  function ptrMoved(e){
    if(mode!=='view') return;
    clearTimeout(ptrT);
    /* (a new slide under a still pointer is a move of none) */
    if(ptrRest&&!e.movementX&&!e.movementY) return;
    if(ptrRest){ptrRest=false;ptrSay();}
    if(e.type==='mouseleave') return;
    ptrT=setTimeout(function(){ptrRest=true;ptrSay();},PTR_REST);
  }
  function laserMove(e){
    if(!laserEl) return;
    laserEl.style.left=e.clientX+'px';
    laserEl.style.top=e.clientY+'px';
  }
  function slideEl(){
    return (stage&&(stage.querySelector('.slide')||stage.firstElementChild))
      ||null;
  }
  function lensRebuild(){
    if(!lensEl) return;
    /* renderSlide empties the stage, lens and all: a new slide puts the
       lens back before it fills it */
    if(!lensEl.isConnected) (stage||document.body).appendChild(lensEl);
    var src=slideEl(); if(!src) return;
    var clone=src.cloneNode(true);
    /* a picture of the slide: no ids twice in one document, no chrome */
    clone.removeAttribute('id');
    $$('[id]',clone).forEach(function(n){n.removeAttribute('id');});
    $$('.an-resize,.an-rotate,.an-rotz,.an-adj,.an-buildno,.an-endpt,.an-cellbtn,.cellparts',
      clone).forEach(function(n){n.remove();});
    var r=src.getBoundingClientRect();
    clone.style.position='absolute';
    clone.style.left='0';clone.style.top='0';
    clone.style.margin='0';
    clone.style.width=r.width+'px';clone.style.height=r.height+'px';
    clone.style.transformOrigin='0 0';
    lensIn.innerHTML='';
    lensIn.appendChild(clone);
    /* a canvas is copied empty: the drawings play in the copy too */
    if(typeof flmTwin==='function') flmTwin(src,clone);
    lensIn._w=r.width;lensIn._h=r.height;
    lensPlace();
  }
  function lensPlace(){
    if(!lensEl||!lensPt) return;
    var src=slideEl(); if(!src) return;
    var r=src.getBoundingClientRect(),R=LENS_D/2;
    lensEl.style.left=(lensPt.x-R)+'px';
    lensEl.style.top=(lensPt.y-R)+'px';
    var px=lensPt.x-r.left,py=lensPt.y-r.top;
    var clone=lensIn.firstElementChild; if(!clone) return;
    clone.style.transform='translate('+(R-px*LENS_Z)+'px,'+(R-py*LENS_Z)
      +'px) scale('+LENS_Z+')';
  }
  function lensMove(e){
    lensPt={x:e.clientX,y:e.clientY};
    lensPlace();
  }
  function lensSyncSoon(recs){
    /* the lens lives inside the stage (see setTalkTool), so its own
       redraws reach this observer too; only the slide's count */
    if(lensEl&&recs&&recs.length&&!recs.some(function(r){
      return !lensEl.contains(r.target);})) return;
    if(lensSyncT) clearTimeout(lensSyncT);
    lensSyncT=setTimeout(function(){lensSyncT=null;lensRebuild();},120);
  }
  function setTalkTool(t){
    if(mode!=='view'||deckEl.hidden) t='';
    if(t===talkTool) t='';
    /* one pointer at a time: the laser or the lens puts the ink down (what
       was drawn stays) */
    if(t&&typeof inkTool!=='undefined'&&inkTool) setInkTool('');
    /* put the old one down */
    if(laserEl){laserEl.remove();laserEl=null;
      document.removeEventListener('mousemove',laserMove);}
    if(lensEl){
      lensEl.remove();lensEl=null;lensIn=null;lensPt=null;
      document.removeEventListener('mousemove',lensMove);
      if(lensObs){lensObs.disconnect();lensObs=null;}
    }
    talkTool=t;
    if(t==='laser'){
      laserEl=document.createElement('div');
      laserEl.className='jv-laserdot';
      document.body.appendChild(laserEl);
      document.addEventListener('mousemove',laserMove);
    } else if(t==='lens'){
      lensEl=document.createElement('div');
      lensEl.className='jv-lensbox';   /* not the body flag's name */
      lensEl.style.width=LENS_D+'px';lensEl.style.height=LENS_D+'px';
      lensIn=document.createElement('div');
      lensIn.className='jv-lens-in';
      lensEl.appendChild(lensIn);
      /* Inside the stage, not on the body: the slide's type is sized by
         custom properties the stage carries (--talk-text and the rest), and
         a clone on the body would inherit none of them. Fixed positioning
         still measures from the viewport, so it rides with the pointer
         all the same. */
      (stage||document.body).appendChild(lensEl);
      document.addEventListener('mousemove',lensMove);
      lensRebuild();
      if(window.MutationObserver&&stage){
        lensObs=new MutationObserver(lensSyncSoon);
        lensObs.observe(stage,{childList:true,subtree:true,attributes:true});
      }
    }
    talkToolsSync();
  }
  /* the laser or the magnifier, aimed from the presenter window: x and y
     are a share of the slide (0-100), null puts it down */
  function talkPointAt(tool,x,y){
    if(mode!=='view'||deckEl.hidden) return;
    if(tool!=='laser'&&tool!=='lens') return;
    if(x==null||y==null){if(talkTool===tool) setTalkTool('');return;}
    if(talkTool!==tool) setTalkTool(tool);
    /* aimed from the presenter window, it reaches the people following
       along as a pointer moved here would */
    if(typeof liveAim==='function') liveAim([x/100,y/100]);
    var src=slideEl(); if(!src) return;
    var r=src.getBoundingClientRect();
    var px=r.left+x/100*r.width,py=r.top+y/100*r.height;
    if(tool==='laser'&&laserEl){
      laserEl.style.left=px+'px';laserEl.style.top=py+'px';}
    if(tool==='lens'&&lensEl){lensPt={x:px,y:py};lensPlace();}
  }
  /* The show's keys, listed. ? or the Talk panel's Keys shows them over the
     slide, and ?, Escape or a click puts the list away. The one list is
     here, beside the keys it describes. */
  var TALK_KEYS=[
    ['\u2192  Space  Enter  Page Down','Next click, or the next slide'],
    ['\u2190  Backspace  Page Up','Back a click, or the slide before'],
    ['Home  End','The first slide, the last slide'],
    ['a number, then Enter','Go to that slide'],
    ['/  Ctrl+F','Find a slide'],
    ['L','Running late: skip the optional slides from here'],
    ['A','Animations on or off'],
    ['S','Pause or resume the slide times'],
    ['P','Laser pointer'],
    ['M','Magnifier'],
    ['Z','Spotlight what the pointer is over'],
    ['I  H  X','Pen, highlighter, eraser'],
    ['E','Erase all ink on this slide'],
    ['Ctrl+Z  Ctrl+Y','Undo, redo the ink'],
    ['B  .','Black screen'],
    ['W  ,','White screen'],
    ['N','Presenter window'],
    ['F','Full screen, or in a window'],
    ['T','Talk settings'],
    ['+  \u2212  0','Text bigger, smaller, as it was'],
    ['\u2193  \u2191','On and back. Where code is under the slide, the code'],
    ['Esc','Stop using the tool. Press again to end the show'],
    ['?  F1','This list']];
  /* a board's: it has no slides, and the arrows move it (57i sbKey) */
  var SB_TALK_KEYS=[
    ['\u2190  \u2192  \u2191  \u2193','Move about the board'],
    ['+  \u2212','Zoom in, zoom out'],
    ['Home','Back to where the board starts'],
    ['End  0','See everything on the board'],
    ['P','Laser pointer'],
    ['M','Magnifier'],
    ['I  H  X','Pen, highlighter, eraser'],
    ['Ctrl+Z  Ctrl+Y','Undo, redo the ink'],
    ['B  .','Black screen'],
    ['W  ,','White screen'],
    ['N','Presenter window'],
    ['F','Full screen, or in a window'],
    ['T','Talk settings'],
    ['Esc','Stop using the tool. Press again to end the show'],
    ['?  F1','This list']];
  var talkKeysEl=null;
  function talkKeys(on){
    if(on===undefined) on=!talkKeysEl;
    if(talkKeysEl){talkKeysEl.remove();talkKeysEl=null;}
    if(!on||mode!=='view'||deckEl.hidden) return;
    var box=document.createElement('div');
    box.className='jv-keysbox';box.setAttribute('role','dialog');
    box.setAttribute('aria-label','The show\u2019s keys');
    var h=document.createElement('div');h.className='jv-keys-h';
    h.textContent='Keys in the show';box.appendChild(h);
    var list=document.createElement('div');list.className='jv-keys-list';
    (typeof isStarboard==='function'&&isStarboard()?SB_TALK_KEYS:TALK_KEYS)
      .forEach(function(r){
      var k=document.createElement('span');k.className='jv-keys-k';
      r[0].split('  ').forEach(function(w){
        var kb=document.createElement('kbd');kb.textContent=w;k.appendChild(kb);});
      var t=document.createElement('span');t.textContent=r[1];
      list.appendChild(k);list.appendChild(t);
    });
    box.appendChild(list);
    var f=document.createElement('div');f.className='jv-keys-f';
    f.textContent='? or Esc puts this away';box.appendChild(f);
    box.addEventListener('click',function(e){
      e.stopPropagation();talkKeys(false);});
    deckEl.appendChild(box);
    talkKeysEl=box;
  }
  /* `white`: a white one, for a dark room or a whiteboard. B over a white
     screen makes it black and W over a black one white; the same key again
     brings the slide back. */
  function talkBlack(on,white){
    var was=talkBlackEl&&talkBlackEl.classList.contains('white');
    if(on==null) on=!talkBlackEl||was!==!!white;
    if(on&&(mode!=='view'||deckEl.hidden)) on=false;
    if(!on){
      if(talkBlackEl){talkBlackEl.remove();talkBlackEl=null;}
    } else{
      if(!talkBlackEl){
        talkBlackEl=document.createElement('div');
        talkBlackEl.className='jv-black';
        talkBlackEl.addEventListener('click',function(e){
          e.stopPropagation();talkBlack(false);});
        document.body.appendChild(talkBlackEl);
      }
      talkBlackEl.classList.toggle('white',!!white);
      talkBlackEl.title=(white?'White screen. Press W':'Black screen. Press B')
        +', Esc or click to bring the slide back';
    }
    talkToolsSync();
    talkBlackSync();
    advHold();          /* no time runs while the screen is black */
  }
  /* A step asked for with the screen black or white brings the slide back
     and goes no further, as in an exported page: nobody sees where a show
     under it has got to. A step the show takes by itself (a recording's)
     leaves the screen as it is. */
  function talkUncover(){
    if(!talkBlackEl||mode!=='view') return false;
    if(typeof narrSelf!=='undefined'&&narrSelf) return false;
    talkBlack(false);
    return true;
  }
  /* ---- The show in a window, or over the whole screen ----
     A show fills the screen unless it was started In a window: then it has
     this window and nothing more, so a call, a chat or notes stay in view
     beside it, and this window is what is shared in a call. F, or Full
     screen on the Talk panel, goes from one to the other without ending
     the show. `showWin`: this show is in the window because it was asked
     to be, so leaving full screen is not its end (the fullscreenchange
     handler in 55). It is for one show: the next fills the screen. */
  var showWin=false;
  /* this show began while the editor was full screen: the show has the
     screen as it is, and the editor has it again afterwards */
  var showHadFull=false;
  function showInWindow(){
    showWin=true;
    $('#dc-play').click();
    /* (nothing began: a page with no slides, say; on File control it is
       the project's show that began, 57v) */
    if(!presenting()&&!(typeof pjShowOn==='function'&&pjShowOn()))
      showWin=false;
  }
  /* Escape is the show's, not the browser's. In full screen the browser
     takes Escape to leave full screen and the show ends with it, so Escape
     could never put the pen, the laser or the magnifier down. Keyboard
     Lock (Chromium) hands Escape to the page: the tool goes down first,
     the next Escape ends the show as before (the ladder), and holding
     Escape still leaves full screen. Elsewhere the lock is refused and
     nothing changes. */
  function showHoldEsc(){
    if(navigator.keyboard&&navigator.keyboard.lock)
      navigator.keyboard.lock(['Escape']).catch(function(){});
  }
  /* Escape given back to the browser, as a show ends. Not while the
     Escape that ended it is still down: the browser takes the rest of that
     press as its own, and leaves the full screen an editor is to have
     again (showHadFull). It goes back when the key comes up, unless a show
     has begun by then. */
  var showEscDown=false;
  function showFreeEsc(){
    var kb=navigator.keyboard;
    if(!kb||!kb.unlock) return;
    if(!showEscDown){kb.unlock();return;}
    var t=null;
    function free(){
      window.removeEventListener('keyup',free,true);
      clearTimeout(t);
      if(!presenting()&&!(typeof pjShowOn==='function'&&pjShowOn()))
        kb.unlock();
    }
    window.addEventListener('keyup',free,true);
    t=setTimeout(free,2000);
  }
  /* Resolves to whether the browser gave the screen */
  function showFillScreen(){
    return fullTarget().requestFullscreen().then(function(){
      showHoldEsc();return true;},function(){return false;});
  }
  function showFull(){
    if(!presenting()) return;
    if(document.fullscreenElement){
      showWin=true;
      document.exitFullscreen().catch(function(){});
      return;
    }
    if(!fullTarget().requestFullscreen) return;
    showFillScreen().then(function(ok){
      if(ok) showWin=false;
      else toast('The browser did not allow full screen');
    });
  }
  function showFullSync(){
    var b=$('#talk-full'); if(!b) return;
    var on=!!document.fullscreenElement;
    b.hidden=!fullTarget().requestFullscreen;
    b.setAttribute('aria-pressed',String(on));
    b.title=on?'Go on with the show in a window (F)'
      :'Fill the screen with the slide (F)';
  }
  /* whichever window blacked it, the presenter view's button follows */
  function talkBlackSync(){
    if(typeof presenterPush==='function') presenterPush();
  }
  /* leaving the show puts every tool down: setUIMode calls this */
  function talkToolsReset(){
    clearTimeout(ptrT);ptrRest=false;ptrSay();
    if(talkTool) setTalkTool('');
    if(talkBlackEl) talkBlack(false);
    if(inkTool) setInkTool('');
    if(talkKeysEl) talkKeys(false);
  }
  /* the show's keys for these (55-sections-and-strip's key map calls
     this first in view mode); true when the key was taken */
  /* A slide by its number, as in PowerPoint: type the number the strip
     gives it, then Enter. The digits wait a moment for the next one, and
     anything else lets them go. A hidden slide can be reached this way, as
     in PowerPoint, and it is the only way into one during a show. */
  var talkNum='',talkNumT=0;
  function slideAtNumber(n){
    for(var i=0;i<(pres.slides||[]).length;i++)
      if(!slideIsAlt(i)&&slideNo(i)===n) return i;
    return -1;
  }
  function talkNumKey(k){
    /* (no slide's number begins with 0, which is the text's own size) */
    if(/^[0-9]$/.test(k)&&(talkNum||k!=='0')){
      talkNum=(talkNum+k).slice(-4);
      clearTimeout(talkNumT);
      talkNumT=setTimeout(function(){talkNum='';},2500);
      return true;
    }
    if(k==='Enter'&&talkNum){
      var want=+talkNum,at=slideAtNumber(want);
      talkNum='';clearTimeout(talkNumT);
      if(at>=0) goFresh(at); else toast('There is no slide '+want);
      return true;
    }
    talkNum='';
    return false;
  }
  function talkToolKey(e){
    if(mode!=='view'||deckEl.hidden) return false;
    /* the ink's own undo and redo: in the show Ctrl+Z means the stroke you
       just drew, never the deck */
    if((e.ctrlKey||e.metaKey)&&!e.altKey){
      var kz=String(e.key||'').toLowerCase();
      if(kz==='z'&&!e.shiftKey){inkUndo();return true;}
      if(kz==='y'||(kz==='z'&&e.shiftKey)){inkRedo();return true;}
    }
    if(e.ctrlKey||e.metaKey||e.altKey) return false;
    var k=String(e.key||'');
    if(talkNumKey(k)) return true;
    if(k==='Escape'&&(talkTool||talkBlackEl||inkTool)){
      talkToolsReset();return true;}
    /* every key the show answers */
    if(k==='?'){talkKeys();return true;}
    if(k==='p'||k==='P'){setTalkTool('laser');return true;}
    /* the ink: I the pen, H the highlighter, X the eraser, E wipes this
       slide (PowerPoint's E) */
    if(k==='i'||k==='I'){setInkTool('pen');return true;}
    if(k==='h'||k==='H'){setInkTool('hl');return true;}
    if(k==='x'||k==='X'){setInkTool('erase');return true;}
    if(k==='e'||k==='E'){inkClearHere();return true;}
    if(k==='m'||k==='M'){setTalkTool('lens');return true;}
    if(k==='b'||k==='B'||k==='.'){talkBlack();return true;}
    if(k==='w'||k==='W'||k===','){talkBlack(null,true);return true;}
    /* PowerPoint's S, for a show with times */
    if((k==='s'||k==='S')&&advStopToggle()) return true;
    if(k==='f'||k==='F'){showFull();return true;}
    /* the presenter window, from the lectern */
    if(k==='n'||k==='N'){
      if(typeof openPresenter==='function') openPresenter();
      return true;
    }
    return false;
  }
  function talkToolsBoot(){
    ['mousemove','mouseleave'].forEach(function(t){
      if(stage) stage.addEventListener(t,ptrMoved,{passive:true});});
    var la=$('#talk-laser'),le=$('#talk-lens'),bl=$('#talk-black');
    if(la) la.addEventListener('click',function(e){
      e.stopPropagation();setTalkTool('laser');});
    if(le) le.addEventListener('click',function(e){
      e.stopPropagation();setTalkTool('lens');});
    if(bl) bl.addEventListener('click',function(e){
      e.stopPropagation();talkBlack();});
    /* the Ink row */
    [['#talk-pen','pen'],['#talk-hl','hl'],['#talk-erase','erase']]
      .forEach(function(p){
        var x=$(p[0]);
        if(x) x.addEventListener('click',function(e){
          e.stopPropagation();setInkTool(p[1]);});
      });
    /* the strokes are drawn at the slide's height: a new window size is a
       new stroke weight */
    window.addEventListener('resize',function(){if(inkSvg) inkDraw();});
    var kb=$('#talk-keys');
    if(kb) kb.addEventListener('click',function(e){
      e.stopPropagation();talkKeys(true);});
    var fl=$('#talk-full');
    if(fl) fl.addEventListener('click',function(e){
      e.stopPropagation();showFull();});
    showFullSync();
    /* whether Escape is down (showFreeEsc) */
    window.addEventListener('keydown',function(e){
      if(e.key==='Escape') showEscDown=true;},true);
    window.addEventListener('keyup',function(e){
      if(e.key==='Escape') showEscDown=false;},true);
    var pv=$('#talk-presenter');
    if(pv) pv.addEventListener('click',function(e){
      e.stopPropagation();
      if(typeof openPresenter==='function') openPresenter();
    });
    if(window.SemDeckTalk){
      window.SemDeckTalk.tool=setTalkTool;
      window.SemDeckTalk.black=talkBlack;
    }
    /* Escape closes the Talk panel or puts a tool down before the editor's
       own Escape ladder can read it as "stop presenting". The ladder runs at
       capture, so this has to as well, and it only acts when one is up. It is
       registered on the window, not the document: on the document the first
       registered listener runs first, which is the ladder, and Escape with
       the pen, laser or magnifier up would end the whole show. The window's
       capture phase runs before any of the document's. */
    window.addEventListener('keydown',function(e){
      var pane=$('#talkpane'),paneOn=!!(pane&&!pane.hidden);
      if(e.key!=='Escape'
         ||!(talkTool||talkBlackEl||inkTool||talkKeysEl||paneOn))
        return;
      if(mode!=='view'||deckEl.hidden) return;
      e.preventDefault();e.stopPropagation();
      if(talkKeysEl){talkKeys(false);return;}
      /* the Talk panel lies over the slide, so it is what closes first */
      if(paneOn){$('#talkpane-close').click();return;}
      talkToolsReset();
    },true);
  }
  /* ---- Ink while presenting ----
     PowerPoint's pen, highlighter and eraser in the show: I for the pen, H
     for the highlighter, X for the eraser (a stroke you touch goes), E to
     wipe this slide's ink, and the Talk panel's Ink row for the same.
     While one is up a small bar sits in the bottom-left corner (the three
     tools, six colours, Erase all and Done) and goes again with the tool,
     so the room sees the slide and not the editor's chrome.
     Ink is not the deck. It is kept per slide for this run of the show only
     (a Map keyed by the slide object, so it is still there when you come
     back to the slide) and drawn in an overlay laid over the slide in the
     slide's own percentages, so it scales with the window. When the show
     ends with ink on any slide you are asked whether to keep it. Kept, each
     stroke becomes an ordinary freehand drawing on its slide, all in one
     undo step. Discarded, it is gone. Nothing else writes it into the
     slides. It uses pointer events, so a pen or a finger draws as well as a
     mouse, and a press on the ink layer never advances the slide. */
  var inkTool='',inkStore=new Map(),inkSvg=null,inkBar=null,inkCur=null,
    inkDeck=null;   /* the deck the ink was drawn on */
  var INK_COLS=['#ff3b30','#ffd60a','#34c759','#0a84ff','#ffffff',
    '#111111'];
  var inkCol={pen:'#ff3b30',hl:'#ffd60a'};
  var INK_SW={pen:4,hl:22};                 /* px at SW_REF_H, as `sw` is */
  var INK_HL_OP=0.4;
  /* The ink has an undo. Each stroke, each pass of the eraser that took
     something and each wipe notes the slide's strokes as they were. Ctrl+Z
     puts them back (Ctrl+Y or Ctrl+Shift+Z goes forward), from the keys,
     the ink bar's Undo, or the wipe's own toast. It lasts the show:
     inkLeave empties it with the ink. */
  var inkPast=[],inkFuture=[];
  function inkRecord(s,list){
    if(!s) return;
    inkPast.push({s:s,list:list.slice(),b:lecBoards(s)});
    if(inkPast.length>200) inkPast.shift();
    inkFuture=[];
  }
  function inkStep(from,to,none){
    var e=from.pop();
    if(!e){toast(none);return false;}
    to.push({s:e.s,list:(inkStore.get(e.s)||[]).slice(),b:lecBoards(e.s)});
    inkStore.set(e.s,e.list);lecBoardsPut(e.s,e.b);
    inkCur=null;
    inkMount();inkSync();
    var at=(pres.slides||[]).indexOf(e.s);
    if(at>=0&&at!==cur) toast('Ink changed back on slide '+slideNo(at));
    return true;
  }
  function inkUndo(){return inkStep(inkPast,inkFuture,'No ink to undo');}
  function inkRedo(){return inkStep(inkFuture,inkPast,'No ink to redo');}
  function inkHere(){
    var s=pres.slides[cur]; if(!s) return [];
    if(!inkStore.has(s)) inkStore.set(s,[]);
    return inkStore.get(s);
  }
  function inkCount(){
    var n=0;inkStore.forEach(function(v){if(v.length) n++;});
    return n;
  }
  function inkSlideEl(){
    return (stage&&stage.querySelector('.slide'))||null;
  }
  function inkPathD(pts){
    if(!pts.length) return '';
    if(pts.length===1)    /* a dot: a hair of a line, so the cap draws it */
      return 'M'+pts[0][0]+' '+pts[0][1]+'L'+(pts[0][0]+0.01)+' '+pts[0][1];
    /* the Draw tool's smoothing, which reads points 0..1 of a box; the
       ink's box is the whole slide, so its percentages come down to that */
    return drawPathD(pts.map(function(q){return [q[0]/100,q[1]/100];}));
  }
  function inkStrokeEl(st,h){
    var p=document.createElementNS(SVGNS,'path');
    p.setAttribute('d',inkPathD(st.pts));
    p.setAttribute('fill','none');
    p.setAttribute('stroke',st.c);
    p.setAttribute('stroke-width',(st.sw*h/SW_REF_H).toFixed(2));
    p.setAttribute('vector-effect','non-scaling-stroke');
    p.setAttribute('stroke-linecap',st.t==='hl'?'butt':'round');
    p.setAttribute('stroke-linejoin','round');
    if(st.t==='hl'){
      p.setAttribute('stroke-opacity',String(INK_HL_OP));
      p.setAttribute('class','jv-hl');
    }
    return p;
  }
  /* put the layer on the slide on screen (renderSlide empties the stage,
     so this runs after every render) and draw this slide's strokes */
  function inkMount(){
    lecTrack();
    var on=mode==='view'&&!deckEl.hidden;
    var list=on?inkHere():[];
    var sl=on?inkSlideEl():null;
    if(!sl||(!inkTool&&!list.length)){
      /* a stroke still being drawn goes with the layer: its listeners were
         the layer's, so nothing would ever finish it, and kept in inkCur it
         would be redrawn on every slide after */
      if(inkSvg){inkSvg.remove();inkSvg=null;}
      inkCur=null;
      return;
    }
    if(!inkSvg){
      inkSvg=document.createElementNS(SVGNS,'svg');
      inkSvg.setAttribute('class','jv-ink');
      inkSvg.setAttribute('viewBox','0 0 100 100');
      inkSvg.setAttribute('preserveAspectRatio','none');
      inkSvg.setAttribute('aria-hidden','true');
      inkSvg.addEventListener('pointerdown',inkDown);
      inkSvg.addEventListener('click',function(e){
        if(inkTool){e.preventDefault();e.stopPropagation();}});
    }
    if(inkSvg.parentNode!==sl) sl.appendChild(inkSvg);
    inkSvg.classList.toggle('jv-ink-live',!!inkTool);
    inkSvg.classList.toggle('jv-ink-erase',inkTool==='erase');
    inkDraw();
  }
  function inkDraw(){
    if(!inkSvg) return;
    var h=inkSvg.getBoundingClientRect().height||SW_REF_H;
    while(inkSvg.firstChild) inkSvg.removeChild(inkSvg.firstChild);
    inkHere().forEach(function(st){inkSvg.appendChild(inkStrokeEl(st,h));});
    if(inkCur) inkSvg.appendChild(inkCur.el);
  }
  function inkPt(e){
    var r=inkSvg.getBoundingClientRect();
    return [Math.round((e.clientX-r.left)/(r.width||1)*10000)/100,
            Math.round((e.clientY-r.top)/(r.height||1)*10000)/100];
  }
  /* the strokes within reach of a point, for the eraser: any point of a
     stroke within its own half-width plus a little, in screen pixels */
  function inkErase(p){
    var r=inkSvg.getBoundingClientRect(),list=inkHere(),gone=false;
    for(var i=list.length-1;i>=0;i--){
      var st=list[i],reach=st.sw*(r.height/SW_REF_H)/2+8;
      var hit=st.pts.some(function(q){
        var dx=(q[0]-p[0])/100*r.width,dy=(q[1]-p[1])/100*r.height;
        return dx*dx+dy*dy<=reach*reach;});
      if(hit){list.splice(i,1);gone=true;}
    }
    if(gone){inkDraw();inkSync();}
  }
  function inkDown(e){
    if(!inkTool||e.button>0) return;
    e.preventDefault();e.stopPropagation();
    try{inkSvg.setPointerCapture(e.pointerId);}catch(err){}
    var p=inkPt(e);
    if(inkTool==='erase'){
      var before=inkHere().slice(),noted=false,onSlide=pres.slides[cur];
      var er=function(q){
        var n0=inkHere().length;
        inkErase(q);
        if(!noted&&inkHere().length!==n0){
          noted=true;inkRecord(onSlide,before);inkSync();}
      };
      er(p);
      var em=function(ev){er(inkPt(ev));};
      var eu=function(){
        inkSvg.removeEventListener('pointermove',em);
        inkSvg.removeEventListener('pointerup',eu);
        inkSvg.removeEventListener('pointercancel',eu);
      };
      inkSvg.addEventListener('pointermove',em);
      inkSvg.addEventListener('pointerup',eu);
      inkSvg.addEventListener('pointercancel',eu);
      return;
    }
    var h=inkSvg.getBoundingClientRect().height||SW_REF_H;
    /* the slide the stroke began on is the one it belongs to, whatever
       the clicker did before the pen came up */
    var at=pres.slides[cur];inkDeck=pres;
    var st={t:inkTool,c:inkCol[inkTool],sw:INK_SW[inkTool],pts:[p]};
    inkCur={st:st,el:inkStrokeEl(st,h)};
    inkSvg.appendChild(inkCur.el);
    var mm=function(ev){
      var q=inkPt(ev),last=st.pts[st.pts.length-1];
      /* thinned, as a drawn stroke's trail is: a point a pixel would
         be thousands of points a slide */
      if(Math.abs(q[0]-last[0])+Math.abs(q[1]-last[1])<0.25) return;
      st.pts.push(q);
      inkCur.el.setAttribute('d',inkPathD(st.pts));
    };
    var mu=function(){
      inkSvg.removeEventListener('pointermove',mm);
      inkSvg.removeEventListener('pointerup',mu);
      inkSvg.removeEventListener('pointercancel',mu);
      if(at){if(!inkStore.has(at)) inkStore.set(at,[]);
        inkRecord(at,inkStore.get(at));inkStore.get(at).push(st);}
      inkCur=null;
      inkDraw();inkSync();
    };
    inkSvg.addEventListener('pointermove',mm);
    inkSvg.addEventListener('pointerup',mu);
    inkSvg.addEventListener('pointercancel',mu);
  }
  function inkClearHere(){
    var s=pres.slides[cur];
    var had=s?(inkStore.get(s)||[]):[];
    if(!had.length){toast('No ink on this slide');return;}
    inkRecord(s,had);
    lecWipe(s,had);   /* a board of its own in the lecture's PDF */
    inkStore.set(s,[]);
    inkDraw();inkSync();
    /* a wipe is one key from the lectern, so the way back is on the toast */
    if(typeof toastUndo==='function')
      toastUndo('This slide\u2019s ink is wiped','Undo',function(){inkUndo();});
  }
  /* the bar: built once, shown only while a tool is up */
  function inkBarBuild(){
    if(inkBar) return inkBar;
    inkBar=document.createElement('div');
    inkBar.className='jv-inkbar';inkBar.setAttribute('role','toolbar');
    inkBar.setAttribute('aria-label','Ink');
    function b(id,ic,label,title,fn){
      var x=document.createElement('button');
      x.type='button';x.className='dbtn jv-ink-b';x.dataset.ink=id;
      x.innerHTML=ic+' '+label;x.title=title;
      x.addEventListener('click',function(e){e.stopPropagation();fn();});
      inkBar.appendChild(x);return x;
    }
    b('pen',bic('pen'),'Pen','Draw on the slide (I)',function(){setInkTool('pen');});
    b('hl',bic('highlighter'),'Highlighter','Highlight on the slide (H)',
      function(){setInkTool('hl');});
    b('erase',bic('eraser'),'Eraser','Rub ink out (X)',
      function(){setInkTool('erase');});
    var sw=document.createElement('span');sw.className='jv-ink-cols';
    INK_COLS.forEach(function(c){
      var x=document.createElement('button');
      x.type='button';x.className='jv-ink-col';x.style.background=c;
      x.dataset.c=c;x.title='Ink colour';x.setAttribute('aria-label',
        'Ink colour '+c);
      x.addEventListener('click',function(e){
        e.stopPropagation();
        var t=(inkTool==='hl')?'hl':'pen';
        inkCol[t]=c;if(inkTool==='erase') setInkTool('pen');
        inkSync();
      });
      sw.appendChild(x);
    });
    inkBar.appendChild(sw);
    b('undo',bic('undo'),'Undo','Undo the last stroke (Ctrl+Z)',function(){inkUndo();});
    b('clear',bic('exit'),'Erase all','Rub out all ink on this slide (E)',inkClearHere);
    b('done',bic('tick'),'Done','Stop drawing (Esc)',function(){setInkTool('');});
    return inkBar;
  }
  function inkSync(){
    if(inkBar){
      $$('.jv-ink-b',inkBar).forEach(function(x){
        var on=x.dataset.ink===inkTool;
        x.setAttribute('aria-pressed',on.toString());});
      var t=(inkTool==='hl')?'hl':'pen';
      $$('.jv-ink-col',inkBar).forEach(function(x){
        x.setAttribute('aria-pressed',(x.dataset.c===inkCol[t]).toString());});
      var cl=inkBar.querySelector('[data-ink="clear"]');
      if(cl) cl.disabled=!inkHere().length;
      var ub=inkBar.querySelector('[data-ink="undo"]');
      if(ub) ub.disabled=!inkPast.length;
    }
    [['talk-pen','pen'],['talk-hl','hl'],['talk-erase','erase']]
      .forEach(function(p){
        var x=$('#'+p[0]);
        if(x) x.setAttribute('aria-pressed',(inkTool===p[1]).toString());});
    document.body.classList.toggle('jv-inking',!!inkTool);
    /* the presenter window draws the ink on its current slide */
    if(typeof presenterPush==='function') presenterPush();
  }
  function setInkTool(t){
    if(mode!=='view'||deckEl.hidden) t='';
    if(t&&t===inkTool&&t!=='erase') t='';
    if(t&&talkTool) setTalkTool('');   /* one pointer at a time */
    inkTool=t||'';
    if(inkTool){
      var bar=inkBarBuild();
      if(!bar.isConnected) document.body.appendChild(bar);
      bar.hidden=false;
    } else if(inkBar) inkBar.hidden=true;
    inkMount();inkSync();
  }
  /* the show ended: keep the ink as drawings, or let it go */
  /* What a show leaves behind (ink, narration) belongs to the deck it was
     made on. A show left by switching decks has replaced `pres` before the
     question is answered, and Keep would find none of its slides and keep
     nothing. So it goes into that deck's own draft instead, which is what
     opening it reads. */
  function talkKeepInto(deck){
    var spare=(typeof saveTarget!=='undefined'&&saveTarget!=='browser');
    draftSet(deck.name||'untitled',JSON.stringify(deck),spare);
    if(typeof deckMetaSet==='function')
      deckMetaSet(deck.name||'untitled',{edited:Date.now(),
        slides:(deck.slides||[]).length});
  }
  function inkLeave(){
    var deck=inkDeck||pres;
    inkDeck=null;
    /* the lecture: what the ink was drawn over, and what was wiped */
    var show=lecShow,store=inkStore;
    lecShow=null;
    /* Every file the show was on. Present all and a custom show go from
       file to file, so each file's ink is kept in that file, not only the
       file on screen at the end. */
    var per=lecDecks(show,store,deck);
    inkStore=new Map();inkCur=null;
    inkPast=[];inkFuture=[];   /* the history goes with the ink */
    if(inkTool) setInkTool('');
    if(inkSvg){inkSvg.remove();inkSvg=null;}
    /* a file somebody shared keeps nothing (57z3) */
    if(typeof visitOn==='function'&&visitOn()) return;
    var n=0,sl=0,wiped=0,files=0;
    per.forEach(function(x){
      sl+=x.keep.length;wiped+=x.wiped;if(x.keep.length) files++;
      x.keep.forEach(function(k){n+=k[1].length;});
    });
    /* the lectures, the file on screen last: its toast, with PDF or
       handouts on it, is the one left showing */
    function lectures(){
      per.slice().sort(function(a,b){return (a.deck===pres)-(b.deck===pres);})
        .forEach(function(x){lecKeep(x.deck,lecOf(x.deck,show,store));});
    }
    if(!sl){if(wiped) inkLeaveWiped(wiped,lectures);return;}
    askYes({title:'Keep your ink?',
      /* (a board has no slides to count) */
      what:n+' stroke'+(n===1?'':'s')
        +(isStarboard(deck)&&files<2?'':' on '+sl+' slide'+(sl===1?'':'s'))
        +(files>1?' of '+files+' presentations':'')
        +(wiped?', and '+wiped+' page'+(wiped===1?'':'s')+' of ink you cleared'
          :''),
      help:'Keep ink adds your drawing to '+(isStarboard(deck)&&files<2
        ?'the board (Ctrl+Z undoes). Keep for a PDF leaves the board'
        :'the slides (Ctrl+Z undoes). Keep for a PDF leaves the slides')
        +' alone, and you can print it from Present › Lecture ink.',
      alt:'Keep for a PDF',
      ok:'Keep ink',cancel:'Discard'},function(yes){
      if(!yes) return;
      if(yes==='alt'){lectures();return;}
      var onto=[];
      per.forEach(function(x){
        var d=x.deck,made=0;
        x.keep.forEach(function(k){
          partAllow(k[0]);
          k[1].forEach(function(st){
            var a=inkToDraw(st); if(!a) return;
            k[0].annots=k[0].annots||[];k[0].annots.push(a);made++;
          });
        });
        if(!made) return;
        if(d===pres){
          markDirty();renderSlide();
          if(typeof renderFilm==='function') renderFilm();
        } else talkKeepInto(d);
        onto.push(d);
      });
      if(!onto.length) return;
      var names=onto.map(function(d){
        return '“'+(d.name||'untitled')+'”';});
      toast('Ink kept'+((onto.length===1&&onto[0]===pres)?''
        :' on '+(names.length>1?names.slice(0,-1).join(', ')+' and '
          +names[names.length-1]:names[0])));
    });
  }
  /* a show that ended with no ink on any slide, and some cleared */
  function inkLeaveWiped(n,lectures){
    askYes({title:'Keep the ink you cleared?',
      what:n+' page'+(n===1?'':'s')+' of ink, cleared during the show',
      help:'Print them from Present, Lecture ink. The slides stay as they are.',
      ok:'Keep for a PDF',cancel:'Discard'},function(yes){
      if(yes) lectures();
    });
  }
  /* a stroke as the freehand drawing the Draw tool would have made: a
     box, and its points 0..1 inside it */
  function inkToDraw(st){
    if(!st||!st.pts||!st.pts.length) return null;
    var xs=st.pts.map(function(q){return q[0];});
    var ys=st.pts.map(function(q){return q[1];});
    var x0=Math.min.apply(null,xs),x1=Math.max.apply(null,xs);
    var y0=Math.min.apply(null,ys),y1=Math.max.apply(null,ys);
    var w=x1-x0,h=y1-y0,MIN=1.5;
    if(w<MIN){x0-=(MIN-w)/2;w=MIN;}
    if(h<MIN){y0-=(MIN-h)/2;h=MIN;}
    var a={k:'draw',x:x0,y:y0,w:w,h:h,color:st.c,sw:st.sw,
      pts:st.pts.map(function(q){
        return [Math.round((q[0]-x0)/w*1000)/1000,
          Math.round((q[1]-y0)/h*1000)/1000];}),
      name:st.t==='hl'?'Highlighter ink':'Ink'};
    if(st.t==='hl') a.op=INK_HL_OP;
    return a;
  }
  /* ---- The keys stay the talk's ----
     While presenting, a control worked with the mouse gives the keys back,
     as a slider on a slide does (48t): with the focus left on it, Space and
     Enter would press it again, a list would take the arrows and a
     clicker's Page Down, and the bar it is in would not fold. One reached
     with Tab keeps them. `root` is the editor, or the presenter window's
     page; `live` says whether the show is on. */
  var showHand=false;       /* the last press was the pointer's, not a key's */
  function showKeysKeep(root,live){
    root.addEventListener('pointerdown',function(){showHand=true;},true);
    root.addEventListener('keydown',function(){showHand=false;},true);
    function back(e){
      var t=showHand&&live()&&e.target.closest
        &&e.target.closest('button,a,summary,select,[type=checkbox]');
      /* (a list is open from its click until something in it is chosen) */
      if(t&&(t.tagName!=='SELECT'||e.type==='change')) t.blur();
    }
    root.addEventListener('click',back,true);
    root.addEventListener('change',back,true);
  }
  /* ---- The presenting bar folds away ----
     Stop presenting, Open now and Running late are folded away rather than
     sitting in a bar across the top of the audience's screen. A faint
     Controls tab stays at the top edge. There are three ways back, none
     needing the bar first: the pointer at the top edge (it folds again once
     the pointer leaves), the tab (it stays until Hide), and the keyboard (a
     focused control keeps it open). Esc still stops presenting and L is
     still Running late. Whether it is kept open is remembered, as with the
     other auto-hides. */
  var PRESBAR_KEY='jv-deck-presbar:';
  var presBarPinned=false,presBarT=null;
  function presBarApply(){
    if(!deckEl) return;
    var peek=deckEl.classList.contains('top-peek');
    var was=deckEl.classList.contains('top-pinned');
    deckEl.classList.toggle('top-pinned',presBarPinned);
    /* kept over a docked Open now bar, it has a row of the page (deck.css) */
    if(was!==presBarPinned&&mode==='view'&&barDocked()) applyZoom();
    var h=$('#deck-top-handle');
    if(h) h.setAttribute('aria-expanded',String(presBarPinned||peek));
  }
  function presBarPeek(on){
    clearTimeout(presBarT);presBarT=null;
    if(deckEl) deckEl.classList.toggle('top-peek',!!on);
    /* as far down as an Open now strip goes while it is out */
    var b=on&&$('#deck-top-bar');
    if(b) deckEl.style.setProperty('--presbar-h',b.offsetHeight+'px');
    presBarApply();
  }
  function presBarPin(on){
    presBarPinned=!!on;
    lsSet(PRESBAR_KEY+SCOPE,presBarPinned?'1':'0',true);
    presBarPeek(false);
  }
  function presBarBoot(){
    presBarPinned=lsGet(PRESBAR_KEY+SCOPE)==='1';
    if(deckEl) showKeysKeep(deckEl,function(){return mode==='view';});
    var h=$('#deck-top-handle'),fold=$('#deck-top-fold');
    var bar=$('#deck-top-bar');
    if(h) h.addEventListener('click',function(e){
      e.stopPropagation();presBarPin(true);});
    if(fold) fold.addEventListener('click',function(e){
      e.stopPropagation();presBarPin(false);
      if(document.activeElement&&document.activeElement.blur)
        document.activeElement.blur();
    });
    /* the top edge brings it; leaving lets it go a beat later, so a
       pointer on its way to a button does not lose the bar under it --
       and never while the Open now drawer it anchors is out. Docked, that
       is part of the page: the bar lies over the head of a rail, and stays
       for a strip, which is under it, as long as the pointer is there. */
    if(deckEl) deckEl.addEventListener('mousemove',function(e){
      if(mode!=='view'||presBarPinned) return;
      var peek=deckEl.classList.contains('top-peek');
      if(!peek){if(e.clientY<=6) presBarPeek(true);return;}
      var r=bar?bar.getBoundingClientRect():null;
      var dr=$('#deck-pres-drawer'),dc=dr&&!dr.hidden&&dr.classList;
      if((r&&e.clientY<=r.bottom+14)||(dc&&!dc.contains('dock-left')
          &&(!dc.contains('dock-top')||dr.contains(e.target)))){
        clearTimeout(presBarT);presBarT=null;return;}
      if(!presBarT) presBarT=setTimeout(function(){
        presBarT=null;
        if(bar&&bar.contains(document.activeElement)) return;
        presBarPeek(false);
      },450);
    });
    presBarApply();
  }
