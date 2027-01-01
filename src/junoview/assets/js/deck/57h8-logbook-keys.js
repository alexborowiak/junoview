/* 57h8-logbook-keys.js: moving through a logbook's words by key.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Moving by key ----
     The keys a browser moves by something other than what is on screen:
     Page Down and Page Up go by the height of the window, which the ribbon
     and the panels take a part of, so lines went past unread; Up and Down
     jump a line at a picture, which has no line to stand on, and take the
     last cell of a table whatever column they come from; Ctrl+Up and
     Ctrl+Down keep the column where Word goes to a paragraph's start. */
  /* The line a place in the words is on, as a box on the screen, or null.
     A range at an element's edge has no box: the letter beside it is asked.
     Where a line wraps, the place's own box is the end of the line before
     while the caret is drawn at the start of the next: the letter after it
     says which. */
  function lbLineBox(n,o){
    var r=document.createRange(),q=null;
    if(n.nodeType===1){
      var before=n.childNodes[o-1],after=n.childNodes[o];
      if(before&&before.nodeType===3&&before.length){n=before;o=n.length;}
      else if(after&&after.nodeType===3){n=after;o=0;}
    }
    if(n.nodeType===3&&o<n.length){
      r.setStart(n,o);r.setEnd(n,o+1);
      q=r.getClientRects()[0];
      if(q&&q.height) return q;
    }
    r.setStart(n,o);r.collapse(true);
    q=r.getClientRects()[0]||r.getBoundingClientRect();
    return q&&q.height?q:null;
  }
  /* the first (or last) line of `el`, where its first (or last) letter is */
  function lbEdgeLine(el,first){
    var w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT),t,pick=null;
    while((t=w.nextNode())){
      if(t.nodeValue.replace(/\u200b/g,'').length){pick=t;if(first) break;}
    }
    return pick?lbLineBox(pick,first?0:pick.length):null;
  }
  /* The caret (or, `ext`, the moving end of what is highlighted) at x on
     the line at y of `el`: a paragraph or a table's cell. At its start or
     end when nothing of it is under that point. */
  function lbPutNear(el,x,y,ext){
    var s=window.getSelection(),b=el.getBoundingClientRect(),
      put=rangeAtPoint(Math.min(Math.max(x,b.left+1),b.right-1),y);
    if(!(put&&el.contains(put.startContainer))){
      put=document.createRange();put.selectNodeContents(el);
      /* (before the placeholder <br> of an empty line) */
      if(el.lastChild&&el.lastChild.nodeName==='BR')
        put.setEndBefore(el.lastChild);
      put.collapse(y<b.top+b.height/2);
    }
    if(ext&&s.rangeCount) s.extend(put.startContainer,put.startOffset);
    else {s.removeAllRanges();s.addRange(put);}
  }
  /* a line of words: not a picture's own line, nor one that is not drawn */
  function lbHasWords(p){
    return !!p&&p.tagName==='P'&&!p.hasAttribute('data-obj')
      &&p.getClientRects().length>0;
  }
  function lbWordsBeside(p,up){
    do p=up?p.previousElementSibling:p.nextElementSibling;
    while(p&&!lbHasWords(p));
    return p;
  }
  /* the drawn cell of row `p` of a table at x, or null (a cell merged over
     several rows is not in each) */
  function lbCellAtX(p,x,not){
    return lbTblCells(p).filter(function(c){
      if(c.hasAttribute('data-cv')||c===not) return false;
      var b=c.getBoundingClientRect();
      return b.width&&x>=b.left-1&&x<=b.right+1;
    })[0]||null;
  }
  /* Up or Down off the edge line of a paragraph beside a picture or a
     table: to the line of words past the picture, or the cell the caret is
     above or below. True when it took the key. */
  function lbUpDown(e,tx,up){
    if(e.shiftKey||e.ctrlKey||e.metaKey||e.altKey) return false;
    var s=window.getSelection();
    if(!s||!s.rangeCount||!s.isCollapsed) return false;
    var p=paraAt(tx,s.focusNode,s.focusOffset),
      nb=p&&(up?p.previousElementSibling:p.nextElementSibling);
    if(!nb||p.hasAttribute('data-tbl')
       ||!(nb.hasAttribute('data-obj')||nb.hasAttribute('data-tbl')))
      return false;
    var at=lbLineBox(s.focusNode,s.focusOffset),edge=lbEdgeLine(p,up);
    if(at&&edge&&Math.abs(edge.top-at.top)>at.height/2) return false;
    if(!lbHasWords(nb)) nb=lbWordsBeside(nb,up);
    if(!nb) return false;
    var x=at?at.left:p.getBoundingClientRect().left+4,row=nb,cell=null;
    if(nb.hasAttribute('data-tbl')){
      var rows=lbTblRows(nb),j=rows.indexOf(nb);
      while(rows[j]&&!(cell=lbCellAtX(rows[j],x))) j+=up?-1:1;
      row=cell||lbTblCells(nb)[0]||nb;
    }
    e.preventDefault();e.stopPropagation();
    lbPutOnEdge(row,x,up);
    return true;
  }
  /* the caret at x on the last line of `el` going up, its first going
     down */
  function lbPutOnEdge(el,x,up){
    var b=el.getBoundingClientRect(),q=lbEdgeLine(el,!up);
    lbPutNear(el,x,q?q.top+q.height/2:(up?b.bottom-6:b.top+6));
    lbCaretReveal();
  }
  /* Ctrl+Up: this paragraph's start, then the one before; Ctrl+Down: the
     next one's. With Shift what is passed is highlighted. (A table's rows
     keep the browser's.) */
  function lbParaKey(e,tx,up){
    var s=window.getSelection(),
      p=s&&s.rangeCount?paraAt(tx,s.focusNode,s.focusOffset):null;
    if(!p||p.hasAttribute('data-tbl')) return false;
    var to=up&&!paraAtStart(p,s.focusNode,s.focusOffset)?p
      :lbWordsBeside(p,up),end=!to&&!up;
    to=to||p;
    if(to.hasAttribute('data-tbl')) to=lbTblCells(to)[0]||to;
    e.preventDefault();e.stopPropagation();
    var r=document.createRange();r.selectNodeContents(to);r.collapse(!end);
    if(e.shiftKey) s.extend(r.startContainer,r.startOffset);
    else {s.removeAllRanges();s.addRange(r);}
    lbSeeFocus();
    return true;
  }
  /* the moving end of what is highlighted in view (lbCaretReveal is for a
     bare caret) */
  function lbSeeFocus(){
    var s=window.getSelection(),v=stage.getBoundingClientRect(),
      q=s&&s.focusNode&&lbLineBox(s.focusNode,s.focusOffset);
    if(!q) return;
    var dy=q.bottom>v.bottom-28?q.bottom-v.bottom+28
      :q.top<v.top+28?q.top-v.top-28:0;
    if(!dy) return;
    svIgnoreUntil=performance.now()+250;
    stage.scrollTop+=dy;
  }
  /* Page Down and Page Up: a view of the text less two lines, the caret at
     the same place on the screen, highlighting with Shift. Where there is
     no more to scroll the caret goes the rest of the way, so it ends on the
     last line (or the first). The place the caret set out from is kept
     through several, as the line nearest it is a little off each time. */
  var lbPageAt=null;
  function lbPageKey(e,tx,up){
    var s=window.getSelection();
    if(!s||!s.rangeCount||!tx.contains(s.focusNode)) return false;
    var v=stage.getBoundingClientRect(),
      q=lbLineBox(s.focusNode,s.focusOffset),
      seen=q&&q.bottom>v.top&&q.top<v.bottom,h=q?Math.min(q.height,40):20,
      on=lbPageAt&&seen&&lbPageAt.n===s.focusNode
        &&lbPageAt.o===s.focusOffset?lbPageAt:null,
      y=on?on.y:seen?q.top+q.height/2:v.top+v.height/2,y0=y,
      x=on?on.x:q?q.left:tx.getBoundingClientRect().left,
      go=(up?-1:1)*Math.max(h,v.height-3*h),was=stage.scrollTop;
    e.preventDefault();e.stopPropagation();
    svIgnoreUntil=performance.now()+250;
    stage.scrollTop=was+go;
    y+=go-(stage.scrollTop-was);
    var p=lbWordsNear(tx,x,y);
    if(!p) return true;
    lbPutNear(p.el,x,p.y,e.shiftKey);
    lbPageAt={n:s.focusNode,o:s.focusOffset,x:x,y:y0};
    lbSeeFocus();
    return true;
  }
  /* The paragraph (or the table's cell) nearest a point, and the middle of
     its line nearest that: {el, y}. A point between two pages, over a
     picture or past the end of the text has words near it. */
  function lbWordsNear(tx,x,y){
    function off(b){
      return (y<b.top?b.top-y:y>b.bottom?y-b.bottom:0)
        +4*(x<b.left?b.left-x:x>b.right?x-b.right:0);
    }
    function nearest(list,boxes){
      var best=null,d=Infinity;
      list.forEach(function(el){
        [].forEach.call(boxes(el),function(b){
          var k=b.height?off(b):Infinity;
          if(k<d){d=k;best={el:el,b:b};}
        });
      });
      return best;
    }
    function own(el){return el.getClientRects();}
    var got=nearest(paraEls(tx).filter(lbHasWords),own);
    if(!got) return null;
    if(got.el.hasAttribute('data-tbl'))
      got=nearest(lbTblCells(got.el).filter(function(c){
        return !c.hasAttribute('data-cv');}),own)||got;
    var r=document.createRange();r.selectNodeContents(got.el);
    var ln=nearest([got.el],function(){return r.getClientRects();}),
      b=(ln||got).b;
    return {el:got.el,y:b.top+b.height/2};
  }
  /* Backspace after a picture in line, or Delete before one, picks the
     picture up: the next of either deletes it, and its line with it. */
  function lbPickInLine(oid){
    var got=lbObjFind(oid,lbLiveKey()),tx=lbTx();
    if(!got) return false;
    flushTextEdits();
    if(tx&&document.activeElement===tx) tx.blur();
    if(got.k!==cur) svGoTo(got.k);
    var layer=stage.querySelector('.annot-layer'),
      i=(pres.slides[cur].annots||[]).indexOf(got.a);
    if(!layer||i<0) return false;
    selectAnnot(layer,i,false);
    return true;
  }
  /* the keys above, for the running text's own handler (lbWire): true when
     one was taken */
  function lbMoveKey(e,tx){
    var k=e.key,up=k==='ArrowUp'||k==='PageUp';
    if(e.altKey||e.metaKey||e.isComposing) return false;
    if(k==='PageUp'||k==='PageDown') return !e.ctrlKey&&lbPageKey(e,tx,up);
    if(k!=='ArrowUp'&&k!=='ArrowDown') return false;
    return e.ctrlKey?lbParaKey(e,tx,up):lbUpDown(e,tx,up);
  }
