/* 57q4-logbook-focus.js: Focus, for writing a logbook with nothing but the
   line being written in view. Part of the deck editor's single IIFE (see
   00-page.js); it does not parse on its own. */
  /* ---- Focus ----
     View › Focus dims every word of the section being typed in but the
     paragraph the caret is in, or only the sentence, so what is being
     written is the one thing lit. With "Keep the typing line in the
     middle" the page moves under the caret as a typewriter's paper does:
     the line being typed stays at one height and never sinks to the foot
     of the window. There is room under the last page for it
     (.lb-tw, deck.css), so the page's last lines come up as well.
     The dimming is the browser's highlight ranges (as Proofread's tints
     are): one range over everything before the lit words and one over
     everything after, drawn in a dimmer colour. Nothing is added to the
     words, so it is never saved, printed or exported, and the text's undo
     never sees it.
     Both are habits of the person, kept in this browser: `jv-lbfocus` is
     "para" or "sent", `jv-lbfocus-tw` is "1". */
  var LB_FOCUS_KEY='jv-lbfocus',LB_FOCUS_TW_KEY='jv-lbfocus-tw';
  /* where the typing line is kept, down the window */
  var LB_FOCUS_AT=0.42;
  var lbFocusRaf=0;
  function lbFocusMode(){
    var v=lsGet(LB_FOCUS_KEY);
    return v==='para'||v==='sent'?v:'';
  }
  function lbFocusTw(){return lsGet(LB_FOCUS_TW_KEY)==='1';}
  function lbFocusClear(){
    if(window.CSS&&CSS.highlights) CSS.highlights.delete('lb-focus');
  }
  /* the place of a point of the column in a paragraph's words, as
     lbProofWords read them */
  function lbFocusAt(W,node,off){
    var rs=W.runs,i,r;
    for(i=0;i<rs.length;i++){
      r=rs[i];
      if(r.n===node) return r.at+Math.max(0,Math.min(r.len,off-r.o));
    }
    /* between two runs: the first that begins after the point */
    var p=document.createRange();
    try{p.setStart(node,off);p.collapse(true);}catch(e){return 0;}
    for(i=0;i<rs.length;i++){
      r=rs[i];
      var q=document.createRange();
      try{
        if(r.o<0) q.setStartBefore(r.n); else q.setStart(r.n,r.o);
      }catch(e){continue;}
      if(q.compareBoundaryPoints(Range.START_TO_START,p)>=0) return r.at;
    }
    return W.t.length;
  }
  /* the words to leave lit: the paragraphs the selection is in, or the
     sentences of them it touches */
  function lbFocusLit(tx,mode){
    var s=window.getSelection();
    if(!s||!s.rangeCount||document.activeElement!==tx) return null;
    var r=s.getRangeAt(0);
    var pa=paraAt(tx,r.startContainer,r.startOffset),
        pb=paraAt(tx,r.endContainer,r.endOffset);
    if(!pa||!pb) return null;
    var lit=document.createRange();
    lit.setStart(pa,0);lit.setEnd(pb,pb.childNodes.length);
    if(mode!=='sent') return lit;
    var Wa=lbProofWords(pa),Wb=pb===pa?Wa:lbProofWords(pb);
    var a=lbFocusAt(Wa,r.startContainer,r.startOffset),
        b=lbFocusAt(Wb,r.endContainer,r.endOffset);
    /* the sentence a place is in; between two, the one just finished,
       which stays lit until the next has its first letter */
    function sent(W,at,end){
      var inside=null,before=null,next=null;
      lbProofSents(W.t).forEach(function(x){
        if(at>=x[0]&&at<=x[1]){if(!inside||end) inside=x;}
        else if(x[1]<at) before=x;
        else if(!next) next=x;
      });
      return inside||before||next;
    }
    var sa=sent(Wa,a,false),sb=sent(Wb,b,true);
    var ra=sa?lbProofRange(Wa,sa[0],sa[1]):null,
        rb=sb?lbProofRange(Wb,sb[0],sb[1]):null;
    if(ra) lit.setStart(ra.startContainer,ra.startOffset);
    if(rb) lit.setEnd(rb.endContainer,rb.endOffset);
    return lit;
  }
  function lbFocusPaint(){
    lbFocusRaf=0;
    var mode=lbFocusMode(),tx=lbTx();
    if(!mode||!tx||!isLogbook()||!window.CSS||!CSS.highlights
       ||typeof window.Highlight!=='function'){lbFocusClear();return;}
    var lit=lbFocusLit(tx,mode);
    if(!lit){lbFocusClear();return;}
    var before=document.createRange(),after=document.createRange();
    try{
      before.setStart(tx,0);before.setEnd(lit.startContainer,lit.startOffset);
      after.setStart(lit.endContainer,lit.endOffset);
      after.setEnd(tx,tx.childNodes.length);
    }catch(e){lbFocusClear();return;}
    CSS.highlights.set('lb-focus',new window.Highlight(before,after));
  }
  function lbFocusSoon(){
    if(lbFocusRaf||!lbFocusMode()) return;
    lbFocusRaf=requestAnimationFrame(lbFocusPaint);
  }
  /* the line being typed, kept where it is down the window */
  function lbFocusCentre(){
    if(!lbFocusTw()||!isLogbook()||mode!=='edit') return;
    var tx=lbTx(),s=window.getSelection();
    if(!tx||document.activeElement!==tx||!s||!s.rangeCount||!s.isCollapsed)
      return;
    var r=s.getRangeAt(0),rr=r.getClientRects()[0]||r.getBoundingClientRect();
    if(!rr||(!rr.height&&!rr.top)){
      var p=paraAt(tx,r.startContainer,r.startOffset);
      if(!p) return;
      rr=p.getBoundingClientRect();
    }
    var sr=stage.getBoundingClientRect();
    var dy=rr.top+rr.height/2-(sr.top+sr.height*LB_FOCUS_AT);
    if(Math.abs(dy)<2) return;
    /* the scroll is the caret's, not one to settle on another page */
    if(typeof svIgnoreUntil==='number') svIgnoreUntil=performance.now()+250;
    stage.scrollTop+=dy;
  }
  function lbFocusSync(){
    var b=$('#lb-focus'),on=!!lbFocusMode()||lbFocusTw();
    if(b) b.setAttribute('aria-pressed',String(on));
    deckEl.classList.toggle('lb-focus-on',!!lbFocusMode()&&isLogbook());
    deckEl.classList.toggle('lb-tw',lbFocusTw()&&isLogbook());
    if(lbFocusMode()) lbFocusSoon(); else lbFocusClear();
  }
  /* another kind of file is on screen, or a logbook is back */
  function lbFocusKind(){lbFocusSync();}
  function lbFocusBoot(){
    var b=$('#lb-focus'),m=$('#lb-focus-menu');
    if(!b||!m) return;
    function item(label,title,role,fn){
      var it=document.createElement('button');it.type='button';
      it.className='dc-mi lb-tickmi';it.setAttribute('role',role);
      it.textContent=label;it.title=title;
      it.addEventListener('mousedown',function(e){e.preventDefault();});
      it.addEventListener('click',function(){
        overlayHide(m);b.setAttribute('aria-expanded','false');
        fn();lbFocusSync();
      });
      m.appendChild(it);
      return it;
    }
    menuHead(m,'keep bright');
    var modes=[['','Everything','No dimming'],
      ['para','The paragraph being written','Every other paragraph is dimmed'],
      ['sent','The sentence being written','Every other sentence is dimmed']]
      .map(function(x){
        var it=item(x[1],x[2],'menuitemradio',function(){
          lsSet(LB_FOCUS_KEY,x[0],true);});
        it.dataset.focus=x[0];
        return it;
      });
    menuLine(m);
    var tw=item('Keep the typing line in the middle',
      '','menuitemcheckbox',function(){
        lsSet(LB_FOCUS_TW_KEY,lbFocusTw()?'':'1',true);
        lbFocusSync();lbFocusCentre();
      });
    tw.id='lb-focus-tw';
    b.addEventListener('mousedown',function(e){e.preventDefault();});
    b.addEventListener('click',function(e){
      e.stopPropagation();
      if(!m.hidden){overlayHide(m);b.setAttribute('aria-expanded','false');return;}
      var now=lbFocusMode();
      modes.forEach(function(it){
        it.setAttribute('aria-checked',String(it.dataset.focus===now));});
      tw.setAttribute('aria-checked',String(lbFocusTw()));
      overlayShow(b,m);floatMenu(b,m);
    });
    document.addEventListener('selectionchange',function(){
      if(lbFocusMode()&&isLogbook()&&mode==='edit') lbFocusSoon();
    });
    /* typing and the arrow keys move the page; a press of the mouse does
       not, or the line pressed would run away from the pointer */
    if(stage){
      stage.addEventListener('input',function(){
        if(lbFocusTw()) requestAnimationFrame(lbFocusCentre);});
      stage.addEventListener('keyup',function(e){
        if(lbFocusTw()&&/^(Arrow|Page|Home|End|Enter|Backspace|Delete)/
          .test(e.key||'')) requestAnimationFrame(lbFocusCentre);
      });
    }
    lbFocusSync();
  }
