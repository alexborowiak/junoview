/* 57n-logbook-tables.js: tables in a logbook's text.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- A table in the text ----
     A table in the running text is a run of paragraphs, one a row (see the
     paragraph, 20-notes-and-tables.js: data-tbl, data-cw, data-th), each
     row's cells <span data-td>s laid out as a grid. Being paragraphs, rows
     flow with the words around them and print and export like them. Each
     being a grid, a block the page's foot band cannot share a line with, a
     row that would be cut goes to the next page whole, so a long table
     runs on over as many pages as it takes, row by row.
     Typing in a cell is typing; Tab and Shift+Tab go from cell to cell
     (Tab in the last cell adds a row), Enter is a new line inside the cell,
     and a Backspace or Delete at a cell's edge does not run two cells into
     one. Insert › Table makes one (Word's grid of rows by
     columns) where the caret is; with the caret in one, the Table tab
     (57n2) adds and deletes rows and columns, merges and splits cells,
     sorts, and says how the table looks. */
  function lbTblId(){
    return 't'+Date.now().toString(36)+Math.floor(Math.random()*1296).toString(36);
  }
  function lbTblCells(p){
    var out=[];
    for(var c=p.firstChild;c;c=c.nextSibling)
      if(c.nodeType===1&&c.tagName==='SPAN'&&c.getAttribute('data-td')==='1')
        out.push(c);
    return out;
  }
  function lbTblCw(p){
    var cw=paraCw(p.getAttribute('data-cw'));
    return cw?cw.split(',').map(Number):null;
  }
  function lbTblCellNew(){
    var s=document.createElement('span');
    s.setAttribute('data-td','1');
    s.appendChild(document.createElement('br'));
    return s;
  }
  /* Every row has its cells. The model keeps a row's words, and an empty
     cell has none to keep, so before a row is shown or typed in it has as
     many cells as its widths say (words that strayed out of a cell go into
     the last one), and the first row of each table knows it is (for its
     top rule). Returns whether anything changed. */
  function lbTblNorm(tx){
    var changed=false,prev=null;
    $$('p[data-tbl]',tx).forEach(function(p){
      var cw=lbTblCw(p),cells=lbTblCells(p);
      var n=cw?cw.length:Math.max(1,cells.length);
      if(!cw){
        p.setAttribute('data-cw',new Array(n+1).join('1,').slice(0,-1));
        changed=true;
      }
      /* words and runs loose in the row go into its last cell */
      var loose=[];
      for(var c=p.firstChild;c;c=c.nextSibling)
        if(!(c.nodeType===1&&c.tagName==='SPAN'&&c.getAttribute('data-td')==='1'))
          loose.push(c);
      if(loose.length){
        var into=cells[cells.length-1];
        if(!into){into=lbTblCellNew();into.textContent='';p.appendChild(into);cells.push(into);}
        loose.forEach(function(x){
          if(x.nodeType===1&&x.tagName==='BR'&&!x.nextSibling){p.removeChild(x);return;}
          into.appendChild(x);});
        changed=true;
      }
      while(cells.length<n){var nc=lbTblCellNew();p.appendChild(nc);cells.push(nc);changed=true;}
      while(cells.length>n){
        var last=cells.pop(),keep=cells[cells.length-1];
        if(last.textContent.replace(/​/g,'').trim()){
          keep.appendChild(document.createTextNode(' '));
          while(last.firstChild) keep.appendChild(last.firstChild);
        }
        p.removeChild(last);changed=true;
      }
      cells.forEach(function(c){
        if(!c.firstChild){c.appendChild(document.createElement('br'));changed=true;}
        /* a cell of paragraphs is paragraphs all through */
        if(c.querySelector('span[data-tp]')&&lbTpNorm(c)) changed=true;});
      var first=!prev||prev.getAttribute('data-tbl')!==p.getAttribute('data-tbl')
        ||prev.nextElementSibling!==p;
      if(p.classList.contains('tbl-first')!==first) p.classList.toggle('tbl-first',first);
      prev=p;
    });
    /* the cells merged cells lie over are kept empty */
    if(tx.querySelector('span[data-gc],span[data-gr],span[data-cv]'))
      lbTblRuns(tx).forEach(function(rows){if(lbTblFix(rows)) changed=true;});
    return changed;
  }
  /* where the caret is: {tx, p, cell, i (cell), cells} or null */
  function lbTblAt(){
    var tx=lbEditor();
    if(!tx) return null;
    var s=window.getSelection();
    if(!s||!s.rangeCount) return null;
    var n=s.getRangeAt(0).startContainer;
    var el=n.nodeType===1?n:n.parentNode;
    var cell=el&&el.closest&&el.closest('span[data-td]');
    var p=el&&el.closest&&el.closest('p[data-tbl]');
    if(!p||!tx.contains(p)) return null;
    var cells=lbTblCells(p);
    return {tx:tx,p:p,cell:cell,i:cell?cells.indexOf(cell):-1,cells:cells};
  }
  function lbTblRows(p){
    var id=p.getAttribute('data-tbl'),rows=[p],q;
    for(q=p.previousElementSibling;q&&q.getAttribute('data-tbl')===id;q=q.previousElementSibling)
      rows.unshift(q);
    for(q=p.nextElementSibling;q&&q.getAttribute('data-tbl')===id;q=q.nextElementSibling)
      rows.push(q);
    return rows;
  }
  function lbTblCaretIn(cell,atEnd){
    try{
      var r=document.createRange();
      r.selectNodeContents(cell);
      if(atEnd!==false){
        /* after its words, before the placeholder <br> */
        var last=cell.lastChild;
        if(last&&last.nodeName==='BR') r.setEndBefore(last);
        r.collapse(false);
      } else r.collapse(true);
      var s=window.getSelection();s.removeAllRanges();s.addRange(r);
    }catch(e){}
  }
  /* what the table's change leaves: one undo step, the text laid out again */
  function lbTblDone(tx){
    lbTblNorm(tx);
    paraDecorate(tx);
    lbTblDress(tx);
    lbTpDress(tx);
    if(tx.__jvFlush) tx.__jvFlush();
    markDirty();
    lbSettleSoon(0);
    lbTblSync();
  }
  /* the keys in a table row; true when one was handled */
  function lbTblKey(e,tx){
    var k=e.key;
    if((k==='ArrowUp'||k==='ArrowDown')&&lbTblUpDown(e,k==='ArrowUp')) return true;
    if(k!=='Tab'&&k!=='Enter'&&k!=='Backspace'&&k!=='Delete') return false;
    var at=lbTblAt();
    if(!at||!at.cell) return false;
    /* with several cells highlighted, their words go and the cells stay */
    if(k!=='Tab'){
      var many=lbTblPick();
      if(many&&!many.one){
        e.preventDefault();e.stopPropagation();
        if(k!=='Enter') lbTblClear(many);
        return true;
      }
    }
    /* in a paragraph of the cell */
    if(k!=='Tab'&&lbTpKey(e,tx,at)) return true;
    var s=window.getSelection(),r=s.getRangeAt(0);
    if(k==='Tab'){
      e.preventDefault();e.stopPropagation();
      /* the cells that are drawn: one under a merged cell is not somewhere
         to go */
      var rows=lbTblRows(at.p),all=[],i;
      rows.forEach(function(p){
        lbTblCells(p).forEach(function(c){
          if(!c.hasAttribute('data-cv')) all.push(c);});});
      i=all.indexOf(at.cell);
      if(e.shiftKey){
        if(i>0) lbTblCaretIn(all[i-1]);
        return true;
      }
      if(i<all.length-1) lbTblCaretIn(all[i+1]);
      else{
        /* Tab in the last cell: a row more, as Word's does */
        var nr;
        edOp(tx,function(){
          var G=lbTblGrid(rows);
          nr=lbTblInsRow(G,G.nr,G.nr-1);
          /* with changes tracked, a row put in is marked */
          if(typeof lbTrackOn==='function'&&lbTrackOn())
            nr.setAttribute('data-rc',lbTrkStamp('i'));
          lbTblNorm(tx);
        });
        lbTblCaretIn(lbTblCells(nr)[0]);
        lbTblDone(tx);
      }
      return true;
    }
    if(k==='Enter'){
      e.preventDefault();e.stopPropagation();
      if(e.ctrlKey||e.metaKey){
        toast('A page break cannot go in a table. Put the caret after it',5000);
        return true;
      }
      /* at the very start of a table with no line above it, a line above,
         as Word's Enter there gives: otherwise nothing can go before a
         table that starts the text */
      var rows0=lbTblRows(at.p),top=rows0[0],above=top.previousElementSibling;
      var pre0=document.createRange();
      pre0.selectNodeContents(at.cell);
      pre0.setEnd(r.startContainer,r.startOffset);
      if(s.isCollapsed&&at.p===top&&at.i===0
         &&!pre0.toString().replace(/\u200b/g,'').length
         &&(!above||above.hasAttribute('data-tbl'))){
        var lp=document.createElement('p');
        lp.appendChild(document.createElement('br'));
        edOp(tx,function(){tx.insertBefore(lp,top);});
        var r1=document.createRange();r1.setStart(lp,0);r1.collapse(true);
        s.removeAllRanges();s.addRange(r1);
        lbTblDone(tx);
        return true;
      }
      /* a new line inside the cell */
      edOp(tx,function(){document.execCommand('insertLineBreak');});
      lbSettleSoon();
      return true;
    }
    if(!s.isCollapsed) return false;
    var pre=document.createRange();
    pre.selectNodeContents(at.cell);
    if(k==='Backspace'){
      pre.setEnd(r.startContainer,r.startOffset);
      if(!pre.toString().replace(/​/g,'').length){
        e.preventDefault();e.stopPropagation();return true;}
    } else {
      pre.setStart(r.startContainer,r.startOffset);
      if(!pre.toString().replace(/​/g,'').length){
        e.preventDefault();e.stopPropagation();return true;}
    }
    return false;
  }
  /* Up and Down from a cell's first or last line go to the cell above or
     below, and out of the first or last row to the line above or below
     the table, as Word's do. The browser's own step inside a row (a grid)
     goes to the cell beside instead. Within a cell's lines it is left. */
  function lbTblUpDown(e,up){
    if(e.shiftKey||e.ctrlKey||e.metaKey||e.altKey) return false;
    var at=lbTblAt(),s=window.getSelection();
    if(!at||!at.cell||!s.isCollapsed) return false;
    var cb=at.cell.getBoundingClientRect();
    var r=s.getRangeAt(0),cr=r.getClientRects()[0]||r.getBoundingClientRect();
    /* a caret put beside a cell's words (Tab puts it there) has no box:
       the words' own end or start is asked instead */
    if(!(cr&&cr.height)&&r.startContainer.nodeType===1){
      var kids=r.startContainer.childNodes,ko=r.startOffset,tn=kids[ko-1];
      var g2=document.createRange();
      if(tn&&tn.nodeType===3&&tn.nodeValue.length) g2.setStart(tn,tn.nodeValue.length);
      else if((tn=kids[ko])&&tn.nodeType===3) g2.setStart(tn,0);
      else tn=null;
      if(tn){g2.collapse(true);cr=g2.getClientRects()[0]||cr;}
    }
    /* where a line wraps, the caret's own box is the end of the line
       before while it is drawn at the start of the next: the letter after
       it says which line it is on */
    var rc=r.startContainer;
    if(rc.nodeType===3&&r.startOffset<rc.nodeValue.length){
      var g4=document.createRange();
      g4.setStart(rc,r.startOffset);g4.setEnd(rc,r.startOffset+1);
      var lr=g4.getClientRects()[0];
      if(lr&&lr.height) cr=lr;
    }
    /* the first or last line's place: a range at an element's edge has no
       box, so it is put in the first or last of its words */
    function edgeOf(el,start){
      var w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT),t,pick=null;
      while((t=w.nextNode())){
        if(t.nodeValue.replace(/​/g,'').length){pick=t;if(start) break;}
      }
      if(!pick) return null;
      var g=document.createRange();
      g.setStart(pick,start?0:pick.nodeValue.length);g.collapse(true);
      return g.getClientRects()[0]||null;
    }
    var er=edgeOf(at.cell,up);
    if(cr&&cr.height&&er&&er.height&&Math.abs(er.top-cr.top)>cr.height/2) return false;
    var x=cr&&cr.height?cr.left:cb.left+4;
    /* the drawn cell across from the caret in the next row that has one
       (a cell merged over several rows is passed through) */
    var rows=lbTblRows(at.p),go=null;
    for(var j=rows.indexOf(at.p)+(up?-1:1);j>=0&&j<rows.length&&!go;j+=up?-1:1){
      lbTblCells(rows[j]).some(function(c){
        if(c.hasAttribute('data-cv')||c===at.cell) return false;
        var b=c.getBoundingClientRect();
        if(b.width&&x>=b.left-1&&x<=b.right+1){go=c;return true;}
        return false;
      });
    }
    if(!go){
      go=up?rows[0].previousElementSibling:rows[rows.length-1].nextElementSibling;
      if(!go||go.tagName!=='P') return false;
    }
    e.preventDefault();e.stopPropagation();
    var gb=go.getBoundingClientRect(),nr=edgeOf(go,!up),put=null;
    var y=nr&&nr.height?nr.top+nr.height/2:(up?gb.bottom-6:gb.top+6);
    try{
      if(document.caretRangeFromPoint)
        put=document.caretRangeFromPoint(Math.min(Math.max(x,gb.left+1),gb.right-1),y);
    }catch(err){}
    if(put&&go.contains(put.startContainer)){s.removeAllRanges();s.addRange(put);}
    else lbTblCaretIn(go,up);
    if(typeof lbCaretReveal==='function') lbCaretReveal();
    return true;
  }
  /* A row put in before row `at` of the grid (G.nr: after the last), its
     cells looking as row `like`'s do. A cell merged down past the place
     goes on over it. */
  function lbTblInsRow(G,at,like){
    var rows=G.rows,src=rows[like],heads=lbTblHeads(rows);
    var p=document.createElement('p');
    ['data-tbl','data-cw','data-ts','data-tb','data-rh'].forEach(function(n){
      if(src.hasAttribute(n)) p.setAttribute(n,src.getAttribute(n));});
    if(!p.hasAttribute('data-cw')) p.setAttribute('data-cw','1');
    /* a header row stays the first */
    var th=at<heads;
    if(at===0&&heads===1) rows[0].removeAttribute('data-th');
    if(th) p.setAttribute('data-th','1');
    /* (a row under the header is not dressed as the header) */
    if(!th&&like<heads) like=at<G.nr?at:-1;
    for(var c=0;c<G.n;c++){
      var up=at>0?G.at[at-1][c]:null,dn=at<G.nr?G.at[at][c]:null;
      var nc=lbTblCellNew(),q=like>=0?G.at[like][c]:null;
      if(up&&up===dn){
        if(!up.grown){up.grown=1;up.el.setAttribute('data-gr',String(up.rs+1));}
      } else if(q){
        if(q.c===c||!q.el) lbTblLookTo(q.el,nc);
        if(q.c===c&&q.cs>1) nc.setAttribute('data-gc',String(q.cs));
      }
      p.appendChild(nc);
    }
    if(!p.firstChild) p.appendChild(lbTblCellNew());
    var last=rows[G.nr-1];
    if(at<G.nr) last.parentNode.insertBefore(p,rows[at]);
    else last.parentNode.insertBefore(p,last.nextSibling);
    return p;
  }
  /* A column, put in before column `at` */
  function lbTblInsCol(G,at,like){
    G.rows.forEach(function(p,r){
      var lf=at>0?G.at[r][at-1]:null,rt=at<G.n?G.at[r][at]:null;
      var nc=lbTblCellNew(),q=G.at[r][like];
      if(lf&&lf===rt){
        if(!lf.grown){lf.grown=1;lf.el.setAttribute('data-gc',String(lf.cs+1));}
      } else if(q&&q.r===r){
        lbTblLookTo(q.el,nc);
        if(q.rs>1) nc.setAttribute('data-gr',String(q.rs));
      }
      p.insertBefore(nc,G.cells[r][at]||null);
      var cw=lbTblCw(p)||G.cells[r].map(function(){return 1;});
      cw.splice(at,0,cw[like]||1);
      p.setAttribute('data-cw',cw.join(','));
    });
  }
  /* a row gone: a cell merged down into it is a row less; one that starts
     in it starts in the next */
  function lbTblDelRow(G,r){
    var rows=G.rows,seen=[];
    for(var c=0;c<G.n;c++){
      var q=G.at[r][c];
      if(!q||seen.indexOf(q)>=0) continue;
      seen.push(q);
      if(q.r<r) lbTblSpan(q.el,'data-gr',q.rs-1);
      else if(q.rs>1) lbTblMoveTo(q,G.cells[r+1]&&G.cells[r+1][q.c],q.rs-1,q.cs);
    }
    if(rows[r].getAttribute('data-th')==='1'&&lbTblHeads(rows)===1&&rows[r+1])
      rows[r+1].setAttribute('data-th','1');
    rows[r].remove();
  }
  function lbTblDelCol(G,c){
    var seen=[];
    G.rows.forEach(function(p,r){
      var q=G.at[r][c];
      if(q&&seen.indexOf(q)<0){
        seen.push(q);
        if(q.c<c) lbTblSpan(q.el,'data-gc',q.cs-1);
        else if(q.cs>1) lbTblMoveTo(q,G.cells[q.r][c+1],q.rs,q.cs-1);
      }
    });
    G.rows.forEach(function(p,r){
      var cell=G.cells[r][c],cw=lbTblCw(p)||G.cells[r].map(function(){return 1;});
      if(cell) cell.remove();
      cw.splice(c,1);
      p.setAttribute('data-cw',cw.join(','));
    });
  }
  /* Insert table: rows by columns, where the caret is */
  function lbTblInsert(rows,cols){
    var tx=lbEnsureEditor();
    if(!tx) return;
    var s=window.getSelection();
    if(!s||!s.rangeCount) return;
    var r0=s.getRangeAt(0),p0=paraAt(tx,r0.startContainer,r0.startOffset);
    if(p0&&p0.getAttribute('data-tbl')){
      toast('The caret is in a table. Put it before or after the table',5000);
      return;
    }
    rows=Math.max(1,Math.min(60,rows|0));cols=Math.max(1,Math.min(16,cols|0));
    var id=lbTblId(),first=null;
    edOp(tx,function(){
      /* on an empty line the table takes its place; after words, it goes
         after the paragraph */
      var anchor=p0,replace=p0&&paraEmpty(p0)&&!p0.getAttribute('data-st');
      var frag=document.createDocumentFragment();
      for(var i=0;i<rows;i++){
        var p=document.createElement('p');
        p.setAttribute('data-tbl',id);
        p.setAttribute('data-cw',new Array(cols+1).join('1,').slice(0,-1));
        if(i===0&&rows>1) p.setAttribute('data-th','1');
        for(var j=0;j<cols;j++) p.appendChild(lbTblCellNew());
        frag.appendChild(p);
        if(!first) first=p;
      }
      /* a line of text after it, so there is somewhere to go on typing */
      var after=anchor?anchor.nextElementSibling:null;
      var needLine=!after||after.getAttribute('data-tbl');
      if(needLine){
        var lp=document.createElement('p');lp.appendChild(document.createElement('br'));
        frag.appendChild(lp);
      }
      if(!anchor) tx.appendChild(frag);
      else if(replace){tx.insertBefore(frag,anchor);anchor.remove();}
      else tx.insertBefore(frag,anchor.nextSibling);
    });
    lbTblCaretIn(lbTblCells(first)[0]);
    lbTblDone(tx);
    lbTblTabOpen();   /* the table's own tab, as Word opens its */
  }
  /* Insert caption, with the caret in the table `t` (lbTblAt): a line over
     the table that begins with its number, the caret in it */
  function lbTblCaption(t){
    var top=lbTblRows(t.p)[0],p=top.previousElementSibling,
      has=!!p&&p.getAttribute('data-st')==='tcap';
    if(!has) edOp(t.tx,function(){
      p=document.createElement('p');p.setAttribute('data-st','tcap');
      p.appendChild(document.createElement('br'));
      t.tx.insertBefore(p,top);
    });
    try{t.tx.focus({preventScroll:true});}catch(e){}
    lbTblCaretIn(p);
    if(has){toast('This table already has a caption; the caret is now in it',5000);return;}
    lbTblDone(t.tx);
    refRelabel(t.tx);
  }
  /* the tools, with the caret in a table: on the cells highlighted (as
     many rows or columns as they are), or the caret's one */
  function lbTblOp(op){
    if(op==='merge'){lbTblMerge();return;}
    if(op==='fit'){var kf=lbTblPick();if(kf) lbColFit(kf,false);return;}
    if(op==='sort-az'||op==='sort-za'){lbTblSort(op==='sort-za');return;}
    if(/^al-/.test(op)){lbTblAlign(op.slice(3));return;}
    if(/^va-/.test(op)){lbTblVAlign(op.slice(3));return;}
    if(op==='head'||op==='repeat'||op==='band'||op==='first'){lbTblSwitch(op);return;}
    var K=lbTblPick();
    if(!K) return;
    var tx=K.tx,rows=K.rows,nR=K.r1-K.r0+1,nC=K.c1-K.c0+1;
    /* (one in a merged cell is one row or column more, not as many as it
       is merged over) */
    if(K.one&&/^(row|col)-(above|below|left|right)$/.test(op)) nR=nC=1;
    if(/^col-(left|right)$/.test(op)&&K.G.n+nC>16){
      toast('A table has 16 columns at most',4000);return;}
    var land=null,lr=K.r0,lc=K.c0,i;
    /* with changes tracked, what is put in or deleted is marked */
    var trk=typeof lbTrackOn==='function'&&lbTrackOn(),
      snap=trk&&/^(row|col)-(above|below|left|right)$/.test(op)?lbTrkSnap(rows):null;
    edOp(tx,function(){
      var G=K.G;
      if(trk&&(op==='row-del'||op==='del')){
        lbTrkDelRows(rows,op==='del'?0:K.r0,op==='del'?rows.length-1:K.r1);
        rows=rows.filter(function(p){return p.parentNode;});
        lr=Math.max(0,Math.min(K.r0,rows.length-1));
        lbTblNorm(tx);
        return;
      }
      if(trk&&op==='col-del'){
        lbTrkDelCols(rows,K.c0,K.c1);
        lbTblNorm(tx);
        return;
      }
      if(op==='row-above'||op==='row-below'){
        var at=op==='row-above'?K.r0:K.r1+1,like=op==='row-above'?K.r0:K.r1;
        for(i=0;i<nR;i++){
          var np=lbTblInsRow(G,at,like);
          rows=lbTblRows(np);G=lbTblGrid(lbTblFixed(rows));
          if(op==='row-above') like++;
        }
        lr=at;
      }
      else if(op==='col-left'||op==='col-right'){
        var cAt=op==='col-left'?K.c0:K.c1+1,cLike=op==='col-left'?K.c0:K.c1;
        for(i=0;i<nC;i++){
          lbTblInsCol(G,cAt,cLike);
          G=lbTblGrid(lbTblFixed(rows));
          if(op==='col-left') cLike++;
        }
        lc=cAt;
      }
      else if(op==='row-del'){
        if(nR>=rows.length){lbTblRemove(rows);rows=[];return;}
        for(i=0;i<nR;i++){
          lbTblDelRow(G,K.r0);
          rows=rows.filter(function(p){return p.parentNode;});
          G=lbTblGrid(lbTblFixed(rows));
        }
        lr=Math.min(K.r0,rows.length-1);
      }
      else if(op==='col-del'){
        if(nC>=G.n){lbTblRemove(rows);rows=[];return;}
        for(i=0;i<nC;i++){
          lbTblDelCol(G,K.c0);
          G=lbTblGrid(lbTblFixed(rows));
        }
        lc=Math.max(0,Math.min(K.c0,G.n-1));
      }
      else if(op==='even') rows.forEach(function(p){
        p.setAttribute('data-cw',new Array(G.n+1).join('1,').slice(0,-1));});
      else if(op==='del'){lbTblRemove(rows);rows=[];return;}
      lbTblNorm(tx);
      if(snap) lbTrkNew(rows.filter(function(p){return p.parentNode;})[0],snap);
    });
    if(rows.length){
      var G2=lbTblGrid(rows),q=G2.at[lr]&&G2.at[lr][lc];
      land=q&&q.el;
      if(land) lbTblCaretIn(land);
    }
    lbTblDone(tx);
  }
  /* the table goes; the caret on the line after it */
  function lbTblRemove(rows){
    var after=rows[rows.length-1].nextElementSibling;
    rows.forEach(function(p){p.remove();});
    if(after){
      try{
        var r=document.createRange();r.setStart(after,0);r.collapse(true);
        var s=window.getSelection();s.removeAllRanges();s.addRange(r);
      }catch(e){}
    }
  }
  /* Word's grid: point to rows by columns, click */
  function lbTblPicker(menu,btn){
    menu.textContent='';
    var lab=document.createElement('div');lab.className='lb-tblg-lab';
    lab.textContent='Insert a table';
    var g=document.createElement('div');g.className='lb-tblg';
    for(var r=1;r<=8;r++) for(var c=1;c<=10;c++){
      var b=document.createElement('button');b.type='button';
      b.className='lb-tblg-c';b.dataset.r=r;b.dataset.c=c;
      b.setAttribute('aria-label',r+' by '+c);
      g.appendChild(b);
    }
    g.addEventListener('mouseover',function(e){
      var t=e.target.closest&&e.target.closest('.lb-tblg-c');
      if(!t) return;
      var R=+t.dataset.r,C=+t.dataset.c;
      $$('.lb-tblg-c',g).forEach(function(x){
        x.classList.toggle('on',+x.dataset.r<=R&&+x.dataset.c<=C);});
      lab.textContent=R+' row'+(R===1?'':'s')+' by '+C+' column'+(C===1?'':'s');
    });
    g.addEventListener('mousedown',function(e){e.preventDefault();});
    g.addEventListener('click',function(e){
      var t=e.target.closest&&e.target.closest('.lb-tblg-c');
      if(!t) return;
      overlayHide(menu);btn.setAttribute('aria-expanded','false');
      lbTblInsert(+t.dataset.r,+t.dataset.c);
    });
    menu.appendChild(lab);menu.appendChild(g);
  }
  function lbTblBoot(){
    var b=$('#lb-tbl'),m=$('#lb-tbl-menu');
    if(b&&m){
      b.addEventListener('mousedown',function(e){e.preventDefault();});
      b.addEventListener('click',function(e){
        e.stopPropagation();
        if(m.hidden){lbTblPicker(m,b);overlayShow(b,m);b.setAttribute('aria-expanded','true');}
        else{overlayHide(m);b.setAttribute('aria-expanded','false');}
      });
    }
    $$('.lb-tbl-tool[data-op]',deckEl).forEach(function(t){
      t.addEventListener('mousedown',function(e){e.preventDefault();});
      t.addEventListener('click',function(){lbTblOp(t.dataset.op);});
    });
    lbTblLookBoot();
    lbColBoot();
    lbRowBoot();
    document.addEventListener('selectionchange',function(){
      if(isLogbook()) lbTblSync();
    });
  }
