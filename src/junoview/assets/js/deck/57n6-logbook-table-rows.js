/* 57n6-logbook-table-rows.js: a logbook table's rows, the rest of Word's.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- A row's height ----
     A row says how tall it is (data-rh, the PARAGRAPH): at least so tall,
     growing for its words, or exactly so tall, its words cut off below, as
     Word's Row height has them. The line under a row is dragged, as
     Word's is: the pointer over it is the up-and-down arrow, and the row
     is as tall as the line is low when it is let go (at least, or exactly
     when it was exactly), one step of Ctrl+Z; Escape puts it back. In
     numbers: Table > Row height and the right-click menu's, in
     millimetres. */
  var LB_ROW_MIN=6,lbRowDrag=null,lbRowAt=0;
  function lbRowRh(p){
    var v=paraRh(p.getAttribute('data-rh'));
    return v?{x:v.charAt(0)==='x',pt:+v.slice(1)}:null;
  }
  /* the line under a row the pointer is on, or null: {tx, p} */
  function lbRowEdge(d2,tg,x,y){
    var tx=d2.querySelector('.lb-tx'),q=tg&&tg.closest&&tg.closest('p');
    if(!tx||!q||!tx.contains(q)) return null;
    var hit=null;
    [q,q.previousElementSibling].some(function(p){
      if(!p||!p.hasAttribute('data-tbl')) return false;
      var b=p.getBoundingClientRect();
      if(x<b.left-2||x>b.right+2||Math.abs(y-b.bottom)>3) return false;
      hit=p;return true;
    });
    return hit?{tx:tx,p:hit}:null;
  }
  function lbRowHover(e){
    if(lbRowDrag||lbColDrag||e.buttons) return;
    var on=tool==='select'&&!this.classList.contains('lb-colres')
      &&!!lbRowEdge(this,e.target,e.clientX,e.clientY);
    if(this.classList.contains('lb-rowres')!==on)
      this.classList.toggle('lb-rowres',on);
  }
  function lbRowDown(e){
    if(e.button!==0||e.defaultPrevented||tool!=='select') return;
    var ed=lbRowEdge(this,e.target,e.clientX,e.clientY);
    if(!ed) return;
    e.preventDefault();e.stopPropagation();
    lbRowBegin(this,ed,e.clientY);
  }
  function lbRowBegin(d2,ed,y0){
    if(lbRowDrag) lbRowDrag(false);
    var wrap=d2.firstElementChild,k=(d2._lb&&d2._lb.k)||1,row=ed.p,tx=ed.tx,
      st=document.createElement('style'),ln=document.createElement('div'),
      idx=Array.prototype.indexOf.call(tx.children,row)+1,
      was=lbRowRh(row),h0=row.getBoundingClientRect().height/k,now=h0,
      raf=0,moved=false;
    ln.className='lb-rowline';
    document.head.appendChild(st);wrap.appendChild(ln);   /* as 57n5's is */
    d2.classList.add('lb-rowres');
    function lay(){
      raf=0;
      var sel='.lb-body.lb-live .lb-tx>p:nth-child('+idx+')';
      st.textContent=sel+(was&&was.x
        ?'{height:'+now.toFixed(2)+'px!important;min-height:0!important;}'
        :'{min-height:'+now.toFixed(2)+'px!important;height:auto!important;'
          +'grid-template-rows:none!important;}');
      var w=wrap.getBoundingClientRect(),r=row.getBoundingClientRect();
      ln.style.top=((r.bottom-w.top)/k).toFixed(2)+'px';
      ln.style.left=((r.left-w.left)/k).toFixed(2)+'px';
      ln.style.width=(r.width/k).toFixed(2)+'px';
    }
    function move(ev){
      ev.preventDefault();ev.stopPropagation();
      if(!moved&&Math.abs(ev.clientY-y0)<2) return;
      moved=true;
      now=Math.max(LB_ROW_MIN,h0+(ev.clientY-y0)/k);
      if(!raf) raf=requestAnimationFrame(lay);
    }
    function end(keep){
      cancelAnimationFrame(raf);
      document.removeEventListener('mousemove',move,true);
      document.removeEventListener('mouseup',up,true);
      document.removeEventListener('keydown',key,true);
      window.removeEventListener('blur',off);
      st.remove();ln.remove();d2.classList.remove('lb-rowres');
      lbRowDrag=null;lbRowAt=performance.now();
      if(!keep||!moved||!tx.isConnected||!row.isConnected) return;
      var fresh=!tx.isContentEditable;
      if(fresh) tx._beginEdit();
      /* paper px to points: 96 to the inch, 72 points */
      var pt=Math.round(now*0.75*10)/10;
      if(lbRowSet(tx,[row],(was&&was.x?'x':'a')+pt)&&fresh){
        var c0=lbTblCells(row)[0];
        if(c0) lbTblCaretIn(c0);
      }
    }
    function up(ev){ev.preventDefault();ev.stopPropagation();end(true);}
    function off(){end(false);}
    function key(ev){
      if(ev.key!=='Escape') return;
      ev.preventDefault();ev.stopPropagation();end(false);
    }
    lbRowDrag=end;
    document.addEventListener('mousemove',move,true);
    document.addEventListener('mouseup',up,true);
    document.addEventListener('keydown',key,true);
    window.addEventListener('blur',off);
    lay();
  }
  /* the click a drag ends in is the drag's */
  function lbRowClick(e){
    if(performance.now()-lbRowAt>300) return;
    lbRowAt=0;
    e.preventDefault();e.stopPropagation();
  }
  function lbRowWire(d2){
    d2.addEventListener('mousemove',lbRowHover);
    d2.addEventListener('mouseleave',function(){
      if(!lbRowDrag) d2.classList.remove('lb-rowres');});
    d2.addEventListener('mousedown',lbRowDown,true);
    d2.addEventListener('click',lbRowClick,true);
  }
  /* one change for the rows: `v` a height (paraRh) or '' for as tall as
     the words */
  function lbRowSet(tx,rows,v){
    v=paraRh(v);
    if(rows.every(function(p){return (p.getAttribute('data-rh')||'')===v;})) return false;
    edOp(tx,function(){
      rows.forEach(function(p){
        if(v) p.setAttribute('data-rh',v); else p.removeAttribute('data-rh');});
    });
    lbTblDone(tx);
    return true;
  }
  /* how tall a row is on the paper, in millimetres */
  function lbRowMm(K,p){
    var rh=lbRowRh(p);
    if(rh) return rh.pt/72*25.4;
    var d2=K.tx.closest('.lb-body'),k=(d2&&d2._lb&&d2._lb.k)||1;
    return p.getBoundingClientRect().height/k/96*25.4;
  }
  function lbRowHeightMenu(at){
    var K=lbTblPick();
    if(!K) return;
    var keep=lbTblKeep(K),rows=K.rows.slice(K.r0,K.r1+1),many=rows.length>1,
      m=lbTblMenuNew('lb-tblheight','row height'),rh=lbRowRh(rows[0]),
      row=document.createElement('label'),inp=document.createElement('input'),
      rule=document.createElement('select');
    row.className='lb-tblw-row';
    var lab=document.createElement('span');
    lab.textContent=many?'Each of the '+rows.length+' rows':'This row';
    inp.type='number';inp.step='0.5';inp.min='1';inp.className='pz-num';
    inp.id='lb-tblh-mm';
    inp.setAttribute('aria-label','Height in millimetres');
    inp.value=String(Math.round(lbRowMm(K,rows[0])*10)/10);
    var mm=document.createElement('span');mm.textContent='mm';
    row.appendChild(lab);row.appendChild(inp);row.appendChild(mm);
    m.appendChild(row);
    rule.id='lb-tblh-rule';rule.className='lb-tblh-rule';
    rule.setAttribute('aria-label','At least or exactly');
    [['a','At least: taller for its words'],['x','Exactly: its words cut off below']]
      .forEach(function(o){
        var op=document.createElement('option');op.value=o[0];op.textContent=o[1];
        rule.appendChild(op);});
    rule.value=rh&&rh.x?'x':'a';
    var rr=document.createElement('div');rr.className='lb-tblw-row';
    rr.appendChild(rule);m.appendChild(rr);
    var said=false;
    function put(){
      var v=parseFloat(inp.value);
      if(said||!isFinite(v)||v<=0) return;
      said=true;lbTblShut(m);
      var k=lbTblBack(keep);
      if(!k) return;
      var pt=Math.round(Math.min(558.8,v)/25.4*72*10)/10;
      lbRowSet(k.tx,k.rows.slice(k.r0,k.r1+1),rule.value+Math.max(1,pt));
    }
    inp.addEventListener('keydown',function(e){
      if(e.key==='Enter'){e.preventDefault();put();}});
    inp.addEventListener('change',function(){
      if(document.activeElement!==rule) put();});
    rule.addEventListener('change',function(){said=false;put();});
    function act(id,ic,label,title,fn){
      var b=document.createElement('button');b.type='button';
      b.className='dbtn vw-opt';b.id=id;b.title=title;
      b.innerHTML=bic(ic)+' '+esc(label);
      b.addEventListener('click',function(e){
        e.stopPropagation();said=true;lbTblShut(m);
        var k=lbTblBack(keep);
        if(k) fn(k);
      });
      m.appendChild(b);
    }
    act('lb-tblh-auto','cellfit',many?'As tall as their words':'As tall as its words',
      'No height of its own: the row is as tall as its words',function(k){
        lbRowSet(k.tx,k.rows.slice(k.r0,k.r1+1),'');});
    act('lb-tblh-even','rowheight','Every row the same',
      many?'The highlighted rows as tall as the tallest highlighted row'
        :'Every row of the table as tall as the tallest row',function(k){
        var rs=k.r1>k.r0?k.rows.slice(k.r0,k.r1+1):k.rows,top=0;
        rs.forEach(function(p){top=Math.max(top,lbRowMm(k,p));});
        lbRowSet(k.tx,rs,'a'+Math.round(top/25.4*72*10)/10);
      });
    lbTblOpenMenu(at,m);
    if(at&&at.getBoundingClientRect) setTimeout(function(){
      if(m.isConnected){inp.focus();inp.select();}},0);
  }
  function lbRowBoot(){
    var b=$('#lb-tbl-height');
    if(!b) return;
    b.addEventListener('mousedown',function(e){e.preventDefault();});
    b.addEventListener('click',function(e){
      e.stopPropagation();
      if(b.getAttribute('aria-expanded')==='true') overlayClose();
      else lbRowHeightMenu(b);
    });
  }
  /* ---- A row taller than a page ----
     A row is a grid, and a grid is a block the page's foot cannot share a
     line with (57n): a row that would be cut goes to the next page whole.
     One taller than a page would fit on none and go past the last page,
     and every page added for it would be one more it went past, so the
     logbook would grow a page at a time until the tab stopped answering.
     Such a row (data-rsp, drawn only) is laid out as its cells, one under
     another in the column's flow, each pulled up beside the first: their
     lines are lines of the column, and the foot of a page sends them on to
     the next one, as Word's row breaks across pages. Its cells are clipped
     to the pages, so nothing is drawn between two pages or over a
     footnote. */
  function lbRspNat(tx,p,k){
    var box=tx.cloneNode(false),q=p.cloneNode(true);
    ['contenteditable','id','role','tabindex'].forEach(function(a){
      box.removeAttribute(a);});
    box.style.cssText='position:absolute;left:0;top:0;visibility:hidden;width:'
      +tx.offsetWidth+'px;';
    q.removeAttribute('data-rsp');
    $$('span[data-td]',q).forEach(function(c){
      ['--rspl','--rspw','--rspt','--rsph','--rspcut','clip-path'].forEach(function(n){
        c.style.removeProperty(n);});});
    box.appendChild(q);tx.parentNode.appendChild(box);
    var h=q.getBoundingClientRect().height/k;
    box.remove();
    return h;
  }
  /* which rows are too tall for a page, and they laid out as cells (for
     column context c, the column on the page) */
  function lbRsp(tx,c){
    if(!c||!tx.querySelector('p[data-tbl]')) return false;
    var k=c.k||1,did=false;
    if(!tx.getBoundingClientRect().width) return false;
    $$('p[data-tbl]',tx).forEach(function(p){
      var on=p.hasAttribute('data-rsp'),rh=lbRowRh(p),want=false;
      /* (a row exactly so tall keeps its words inside it, unless it is
         taller than a page: then it is shown whole, over pages) */
      if(!(rh&&rh.x&&rh.pt/0.75<=c.bh-0.5)){
        var h=on?lbRspNat(tx,p,k):p.getBoundingClientRect().height/k;
        want=h>c.bh-(on?2:0.5);
      }
      if(want===on) return;
      did=true;
      refQuiet(tx,function(){
        if(want) p.setAttribute('data-rsp','1');
        else {
          p.removeAttribute('data-rsp');
          lbTblCells(p).forEach(function(el){
            ['--rspl','--rspw','--rspt','--rsph','--rspcut','clip-path'].forEach(function(n){
              el.style.removeProperty(n);});
            if(!el.getAttribute('style')) el.removeAttribute('style');
          });
        }
      });
    });
    lbRspLay(tx,c);
    return did;
  }
  function lbRspLay(tx,c){
    var rows=tx.querySelectorAll('p[data-tbl][data-rsp]');
    if(!rows.length||!c) return;
    var k=c.k||1,W=tx.parentNode.getBoundingClientRect();
    if(!W.width) return;
    /* what the column keeps clear right across: the gaps between pages,
       page breaks, notes, a header again at a page's top */
    var F=lbExclusions(c).ex.filter(function(e){return e.s==='F';})
      .sort(function(a,b){return a.t-b.t;});
    refQuiet(tx,function(){
      Array.prototype.forEach.call(rows,function(p){
        var G=lbTblGrid(lbTblRows(p)),r=G.rows.indexOf(p),pc=lbColShares(p,G.n),
          cells=[],cum=0,mx=0,j;
        if(r<0) return;
        for(var cc=0;cc<G.n;cc++){
          var el=G.cells[r][cc],q=G.at[r][cc];
          if(!el||!q||q.c!==cc||el.getAttribute('data-cv')==='1') continue;
          var l=0,w=0;
          for(j=0;j<cc;j++) l+=pc[j];
          for(j=cc;j<cc+q.cs&&j<G.n;j++) w+=pc[j];
          cells.push({el:el,l:l,w:w});
        }
        cells.forEach(function(o){
          o.el.style.setProperty('--rspl',o.l.toFixed(3)+'%');
          o.el.style.setProperty('--rspw',o.w.toFixed(3)+'%');
          o.el.style.removeProperty('--rsph');
          o.el.style.removeProperty('clip-path');
        });
        /* each cell from the row's top: the one before it is drawn above,
           and it is pulled up past it (a margin is from the cell before) */
        cells.forEach(function(o){
          o.el.style.setProperty('--rspt',(-cum).toFixed(2)+'px');
          var h=o.el.getBoundingClientRect().height/k;
          cum=h;if(h>mx) mx=h;
        });
        cells.forEach(function(o,n){
          o.el.style.setProperty('--rsph',mx.toFixed(2)+'px');
          o.el.style.setProperty('--rspt',(n?-mx:0).toFixed(2)+'px');
        });
        /* the parts of the row on the pages, from its top (every cell's top
           is the row's) */
        var R=p.getBoundingClientRect(),t0=(R.top-W.top)/k,h2=R.height/k,
          segs=[],y=-4;
        F.forEach(function(e){
          var a=e.t-t0,b=e.b-t0;
          if(b<=y||a>=h2) return;
          if(a>y) segs.push([y,a]);
          y=Math.max(y,b);
        });
        if(y<h2+4) segs.push([y,h2+4]);
        cells.forEach(function(o){
          var w2=(o.el.getBoundingClientRect().width/k+4).toFixed(2);
          o.el.style.setProperty('clip-path','path("'+segs.map(function(s){
            return 'M-4 '+s[0].toFixed(2)+'H'+w2+'V'+s[1].toFixed(2)+'H-4Z';})
            .join('')+'")');
          /* where a page cuts the row, the cell is closed on both sides of
             the cut with the line under it, as Word draws it */
          var a2=getComputedStyle(o.el,'::after'),bw=parseFloat(a2.borderBottomWidth)||0,
            bc=a2.borderBottomColor,cut=[],i;
          function line(y){
            return 'linear-gradient('+bc+','+bc+') 0 '+y.toFixed(2)+'px/100% '
              +bw.toFixed(2)+'px no-repeat';
          }
          if(bw>0&&a2.borderBottomStyle!=='none')
            for(i=0;i+1<segs.length;i++) cut.push(line(segs[i][1]-bw),line(segs[i+1][0]));
          if(cut.length) o.el.style.setProperty('--rspcut',cut.join(','));
          else o.el.style.removeProperty('--rspcut');
        });
      });
    });
  }
  /* a row too tall for a page, as lines of the pages it is on (57h2) */
  function lbRspLines(bt,bb,c){
    var out=[],t=bt,g=0;
    while(t<bb-0.5&&g++<400){
      var pg=Math.floor((t+0.5)/c.pitch),foot=pg*c.pitch+c.bh;
      if(t>=foot-0.5){t=(pg+1)*c.pitch;continue;}
      out.push({t:t,b:Math.min(bb,foot)});
      t=(pg+1)*c.pitch;
    }
    return out.length?out:[{t:bt,b:bb}];
  }
  /* ---- Paragraphs and lists in a cell ----
     A cell may hold paragraphs (<span data-tp="1">, tpLook), each its own
     list item or not, at its level, aligned as it was, so a Word file's
     cell of several paragraphs or of a list round-trips. Enter in one
     makes the next, as Word's does; Enter on an empty item ends the list;
     Backspace at an item's start takes its marker away, then joins it to
     the one above; Bullets, Numbering and the indents work on them. A cell
     of lines stays lines until a list is asked for in it. */
  function lbTpOf(cell){
    var out=[];
    for(var c=cell.firstChild;c;c=c.nextSibling)
      if(c.nodeType===1&&c.getAttribute&&c.getAttribute('data-tp')==='1') out.push(c);
    return out;
  }
  function lbTpNew(like){
    var s=like?like.cloneNode(false):document.createElement('span');
    if(!like) s.setAttribute('data-tp','1');
    s.removeAttribute('style');
    return s;
  }
  /* an empty one holds the caret's <br> */
  function lbTpFill(tp){
    if(!lbTblEmpty(tp)) return;
    if(!tp.querySelector('br,img,[contenteditable="false"]'))
      tp.appendChild(document.createElement('br'));
  }
  /* a cell of paragraphs is paragraphs all through: words loose in it go
     into one of their own */
  function lbTpNorm(cell){
    var tps=lbTpOf(cell);
    if(!tps.length) return false;
    var changed=false,run=null;
    Array.prototype.slice.call(cell.childNodes).forEach(function(n){
      if(n.nodeType===1&&n.getAttribute&&n.getAttribute('data-tp')==='1'){
        run=null;
        /* (the browser's split of one leaves a paragraph inside another) */
        lbTpOf(n).forEach(function(inner){
          n.parentNode.insertBefore(inner,n.nextSibling);changed=true;});
        return;
      }
      /* a lone <br> between paragraphs is the browser's, and goes */
      if(n.nodeType===1&&n.tagName==='BR'&&!run){cell.removeChild(n);changed=true;return;}
      if(n.nodeType===3&&!n.nodeValue.replace(/[\s\u200b]/g,'')&&!run){
        cell.removeChild(n);changed=true;return;}
      if(!run){run=lbTpNew(null);cell.insertBefore(run,n);changed=true;}
      run.appendChild(n);
    });
    lbTpOf(cell).forEach(lbTpFill);
    return changed;
  }
  /* lines into paragraphs, a paragraph a line (a list asked for in a cell
     of lines) */
  function lbTpMake(cell){
    if(lbTpOf(cell).length){lbTpNorm(cell);return;}
    var cur=lbTpNew(null),all=[cur];
    Array.prototype.slice.call(cell.childNodes).forEach(function(n){
      if(n.nodeType===1&&n.tagName==='BR'){
        cell.removeChild(n);
        cur=lbTpNew(null);all.push(cur);
        return;
      }
      cur.appendChild(n);
    });
    /* (the last <br> was the placeholder, not a line) */
    if(all.length>1&&!all[all.length-1].firstChild) all.pop();
    all.forEach(function(tp){lbTpFill(tp);cell.appendChild(tp);});
  }
  /* numbered items counted as Word counts them: a level's numbers start
     again after an item above it, and in each cell; each level's marker
     the kind the running text's draws at it (drawn only) */
  function lbTpDress(tx){
    if(!tx||!tx.querySelector('span[data-tp]')) return;
    refQuiet(tx,function(){
      $$('span[data-td]',tx).forEach(function(cell){
        var tps=lbTpOf(cell);
        if(!tps.length) return;
        var n=[0,0,0,0,0,0,0,0,0];
        tps.forEach(function(tp){
          var k=tp.getAttribute('data-list')||'',L=Math.min(8,+tp.getAttribute('data-lvl')||0);
          var v='',lt='';
          if(k){
            for(var d=L+1;d<9;d++) n[d]=0;
            if(listIsOrdered(k)) v=String(++n[L]);
            lt=L?PARA_LST[paraDrawKind(k,L)]||'':'';
          }
          if(tp.style.getPropertyValue('--tpn')!==v)
            if(v) tp.style.setProperty('--tpn',v); else tp.style.removeProperty('--tpn');
          if(tp.style.listStyleType!==lt) tp.style.listStyleType=lt;
          if(!tp.getAttribute('style')) tp.removeAttribute('style');
        });
      });
    });
  }
  function lbTpCaret(n,off){
    try{
      var r=document.createRange();r.setStart(n,off);r.collapse(true);
      var s=window.getSelection();s.removeAllRanges();s.addRange(r);
    }catch(e){}
  }
  /* Enter, Backspace and Delete in a paragraph of a cell; true when done */
  function lbTpKey(e,tx,at){
    var k=e.key,s=window.getSelection(),r=s&&s.rangeCount?s.getRangeAt(0):null;
    if(!r||e.ctrlKey||e.metaKey||e.altKey) return false;
    var n=r.startContainer,el=n.nodeType===1?n:n.parentNode,
      tp=el&&el.closest&&el.closest('span[data-tp]');
    if(!tp||!at.cell.contains(tp)) return false;
    if(k==='Enter'){
      if(e.shiftKey) return false;
      e.preventDefault();e.stopPropagation();
      var nt=null;
      if(tp.hasAttribute('data-list')&&lbTblEmpty(tp)){
        /* an empty item: the list ends here */
        edOp(tx,function(){tp.removeAttribute('data-list');tp.removeAttribute('data-lvl');});
      } else {
        edOp(tx,function(){
          if(!r.collapsed) r.deleteContents();
          var tail=document.createRange();
          tail.setStart(r.startContainer,r.startOffset);
          tail.setEnd(tp,tp.childNodes.length);
          var frag=tail.extractContents();
          nt=lbTpNew(tp);nt.appendChild(frag);
          /* (what is left ends in no <br> of its own) */
          var lt=tp.lastChild;
          if(lt&&lt.nodeName==='BR'&&!lbTblEmpty(tp)) tp.removeChild(lt);
          lbTpFill(tp);lbTpFill(nt);
          tp.parentNode.insertBefore(nt,tp.nextSibling);
        });
        if(nt) lbTpCaret(nt,0);
      }
      lbTpDress(tx);lbSettleSoon();
      return true;
    }
    if(!r.collapsed||(k!=='Backspace'&&k!=='Delete')) return false;
    var pre=document.createRange();
    pre.selectNodeContents(tp);
    if(k==='Backspace') pre.setEnd(r.startContainer,r.startOffset);
    else pre.setStart(r.startContainer,r.startOffset);
    if(pre.toString().replace(/\u200b/g,'').length) return false;
    e.preventDefault();e.stopPropagation();
    var a=k==='Backspace'?tp.previousElementSibling:tp,
      b=k==='Backspace'?tp:tp.nextElementSibling;
    if(k==='Backspace'&&tp.hasAttribute('data-list')){
      edOp(tx,function(){tp.removeAttribute('data-list');tp.removeAttribute('data-lvl');});
      lbTpDress(tx);lbSettleSoon();
      return true;
    }
    /* the next paragraph of the cell joined on; at the cell's edge, nothing
       (two cells are never run into one) */
    if(!a||!b||a.getAttribute('data-tp')!=='1'||b.getAttribute('data-tp')!=='1')
      return true;
    var spot=null;
    edOp(tx,function(){
      var lt=a.lastChild;
      if(lt&&lt.nodeName==='BR') a.removeChild(lt);
      spot=a.childNodes.length;
      var fb=b.lastChild;
      if(fb&&fb.nodeName==='BR'&&lbTblEmpty(b)) b.removeChild(fb);
      while(b.firstChild) a.appendChild(b.firstChild);
      b.remove();
      lbTpFill(a);
    });
    lbTpCaret(a,Math.min(spot,a.childNodes.length));
    lbTpDress(tx);lbSettleSoon();
    return true;
  }
  /* the paragraphs of the cells a list command is about: the caret's (or
     those the highlight touches) in one cell, every one in several */
  function lbTpCmd(fn,pre){
    if(!isLogbook()) return false;
    var tx=lbEditor(),K=tx?lbTblPick():null;
    if(!K) return false;
    var sv=edSel(tx),cells=lbTblIn(K).map(function(q){return q.el;}),tps=[],f=null;
    edOp(tx,function(){
      cells.forEach(lbTpMake);
      cells.forEach(function(c){
        lbTpOf(c).forEach(function(tp){
          if(!K.one||!sv) {tps.push(tp);return;}
          var rg=document.createRange();
          try{rg.setStart(sv.sc,sv.so);rg.setEnd(sv.ec,sv.eo);}catch(e){rg=null;}
          if(!rg||tp.contains(sv.sc)||tp.contains(sv.ec)||rg.intersectsNode(tp)) tps.push(tp);
        });
        /* (the caret at the very start of the cell, before its words) */
        if(K.one&&!tps.length&&lbTpOf(c).length) tps.push(lbTpOf(c)[0]);
      });
      if(!tps.length) return;
      var ps=tps.map(function(tp){
        return paraNew({list:tp.getAttribute('data-list')||'',
          lvl:+tp.getAttribute('data-lvl')||0,al:tp.getAttribute('data-al')||''},'');});
      f=pre?(pre(ps)||fn):fn;
      if(!f) return;
      tps.forEach(function(tp,i){
        var p=ps[i];
        f(p,i,0);
        var kd=p.list&&listKind(p.list)?p.list:'';
        if(kd) tp.setAttribute('data-list',kd); else tp.removeAttribute('data-list');
        var L=Math.max(0,Math.min(8,p.lvl|0));
        if(L) tp.setAttribute('data-lvl',String(L)); else tp.removeAttribute('data-lvl');
        if(/^[crj]$/.test(p.al||'')) tp.setAttribute('data-al',p.al);
        else tp.removeAttribute('data-al');
      });
    });
    if(sv&&sv.sc.isConnected&&sv.ec.isConnected) edSelPut(sv);
    lbTpDress(tx);lbTblDone(tx);
    if(typeof listButtonsSync==='function') listButtonsSync(tx);
    return true;
  }
  /* the list kinds of the caret's paragraphs in a cell, for the buttons;
     null outside a cell of paragraphs */
  function lbTpKinds(el){
    if(!isLogbook()) return null;
    var s=window.getSelection();
    if(!s||!s.rangeCount||!el.contains(s.anchorNode)) return null;
    var n=s.anchorNode,e=n.nodeType===1?n:n.parentNode,
      cell=e&&e.closest&&e.closest('span[data-td]');
    if(!cell) return null;
    var tp=e.closest('span[data-tp]');
    return [tp?(tp.getAttribute('data-list')||''):''];
  }
  /* ---- Table steps with changes tracked ----
     With Review > Track changes on, rows and columns put in and deleted
     are changes as Word's are: a row put in says so (data-rc "i", who and
     when) and a row deleted stays, struck through (data-rc "d"), until the
     change is accepted or rejected; a column's cells say the same of
     themselves (data-cc). A row or column of your own still marked as put
     in simply goes. Accept and Reject, Previous and Next, and the Word file
     (a row's w:ins and w:del, a cell's w:cellIns and w:cellDel) have
     them. */
  function lbTrkStamp(kind){
    var me=lbMe();
    return kind+Date.now()+(me?':'+me:'');
  }
  function lbTrkMine(v,kind){
    v=paraTc(v);
    return !!v&&v.charAt(0)===kind&&(v.split(':')[1]||'')===lbMe();
  }
  /* what a table had before a step: its rows and its cells */
  function lbTrkSnap(rows){
    var cells=[];
    rows.forEach(function(p){cells.push.apply(cells,lbTblCells(p));});
    return {rows:rows.slice(),cells:cells};
  }
  /* after it: what is new says it was put in */
  function lbTrkNew(any,snap){
    if(!any||!any.parentNode) return;
    lbTblRows(any).forEach(function(p){
      if(snap.rows.indexOf(p)<0){p.setAttribute('data-rc',lbTrkStamp('i'));return;}
      lbTblCells(p).forEach(function(c){
        if(snap.cells.indexOf(c)<0) c.setAttribute('data-cc',lbTrkStamp('i'));});
    });
  }
  /* rows r0..r1 deleted: marked, or gone when they were put in by you */
  function lbTrkDelRows(rows,r0,r1){
    for(var r=r1;r>=r0;r--){
      var p=rows[r];
      if(!p||!p.parentNode) continue;
      if(lbTrkMine(p.getAttribute('data-rc'),'i')){
        var live=rows.filter(function(x){return x.parentNode;});
        if(live.length<2) p.remove();
        else lbTblDelRow(lbTblGrid(lbTblFixed(live)),live.indexOf(p));
      } else if((paraTc(p.getAttribute('data-rc'))||'').charAt(0)!=='d')
        p.setAttribute('data-rc',lbTrkStamp('d'));
    }
  }
  function lbTrkDelCols(rows,c0,c1){
    for(var c=c1;c>=c0;c--){
      var live=rows.filter(function(x){return x.parentNode;}),G=lbTblGrid(lbTblFixed(live)),
        col=live.map(function(p,r){return G.cells[r][c];}).filter(Boolean);
      if(!col.length) continue;
      if(col.every(function(x){return lbTrkMine(x.getAttribute('data-cc'),'i');})){
        if(G.n>1) lbTblDelCol(G,c);
        continue;
      }
      col.forEach(function(x){
        if((paraTc(x.getAttribute('data-cc'))||'').charAt(0)!=='d')
          x.setAttribute('data-cc',lbTrkStamp('d'));});
    }
  }
  /* a row's or a column's change accepted (`accept`) or rejected */
  function lbTrkSettle(el,accept){
    if(!el.parentNode) return;
    if(el.tagName==='P'){
      var v=paraTc(el.getAttribute('data-rc'));
      if(!v) return;
      if((v.charAt(0)==='i')===!!accept){el.removeAttribute('data-rc');return;}
      /* an endnote put in (its own number is in it), or the heading made
         for the first one, goes whole: it was never part of the line
         before */
      var st=el.getAttribute('data-st')||'';
      if(v.charAt(0)==='i'&&(st==='enh'
         ||(st==='en'&&el.querySelector('sup[data-en]')))){el.remove();return;}
      /* a paragraph put in and rejected, or a join accepted: it becomes
         part of the one before (57q) */
      if(!el.hasAttribute('data-tbl')){lbJoinPara(el);return;}
      var rows=lbTblRows(el);
      if(rows.length<2){el.remove();return;}
      lbTblDelRow(lbTblGrid(lbTblFixed(rows)),rows.indexOf(el));
      return;
    }
    var w=paraTc(el.getAttribute('data-cc')),p=el.parentNode;
    if(!w||!p.hasAttribute||!p.hasAttribute('data-tbl')) return;
    var kind=w.charAt(0),rows2=lbTblRows(p),G=lbTblGrid(lbTblFixed(rows2)),
      r=rows2.indexOf(p),c=G.cells[r]?G.cells[r].indexOf(el):-1;
    if(c<0) return;
    var col=rows2.map(function(x,i){return G.cells[i][c];}).filter(Boolean);
    if((kind==='i')===!!accept){
      col.forEach(function(x){
        var y=paraTc(x.getAttribute('data-cc'));
        if(y&&y.charAt(0)===kind) x.removeAttribute('data-cc');});
      return;
    }
    if(G.n<2){rows2.forEach(function(x){x.remove();});return;}
    lbTblDelCol(G,c);
  }
