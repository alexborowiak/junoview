/* 57n5-logbook-table-widths.js: a column's width in a logbook's table.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- A column's width ----
     The line between two columns is dragged, as Word's is: the pointer
     over it is the two-way arrow, the column on its left grows by what the
     one on its right gives, and the words are laid out as the line moves.
     Escape puts the line back; a double-click makes the column on its left
     as wide as its longest line. The widths on show while the line moves
     are a rule beside the text, so the text changes once, when the line is
     let go, and is one step of Ctrl+Z.
     In numbers and for the keyboard: Table > Column width (millimetres, as
     wide as the words, every column as wide as the words, all the same)
     and Fit to words, and the right-click menu's Column width.
     A table is as wide as its text, and a column's width is its share of
     that (data-cw, the PARAGRAPH): what one column gains the others
     give. */
  var LB_COL_MIN=14,lbColDrag=null,lbColAt=0;
  /* a row's shares, in hundredths of its width */
  function lbColShares(p,n){
    var cw=(lbTblCw(p)||[]).slice(0,n);
    while(cw.length<n) cw.push(1);
    var sum=cw.reduce(function(a,b){return a+b;},0)||1;
    return cw.map(function(x){return x/sum*100;});
  }
  /* the line between two columns under the pointer, or null. A merged cell
     has none inside it. */
  function lbColEdge(d2,tg,x,y){
    var tx=d2.querySelector('.lb-tx'),
      p=tg&&tg.closest&&tg.closest('p[data-tbl]');
    if(!tx||!p||!tx.contains(p)) return null;
    var b=p.getBoundingClientRect(),n=lbTblCells(p).length;
    if(!b.width||n<2) return null;
    var pc=lbColShares(p,n),at=b.left,c=0,hit=-1;
    for(;c<n-1;c++){
      at+=b.width*pc[c]/100;
      if(Math.abs(x-at)<=4){hit=c;break;}
    }
    if(hit<0) return null;
    var rows=lbTblRows(p),ri=rows.indexOf(p);
    /* (a cell merged down is drawn over the rows under its own) */
    if(y<b.top-1||y>b.bottom+1) rows.some(function(q,i){
      var r=q.getBoundingClientRect();
      if(y>=r.top-1&&y<=r.bottom+1){ri=i;return true;}
      return false;});
    var G=lbTblGrid(rows);
    if(!G.at[ri]||G.at[ri][hit]===G.at[ri][hit+1]) return null;
    return {tx:tx,rows:rows,G:G,c:hit,ri:ri,x:at,w:b.width,
      pc:lbColShares(rows[0],G.n)};
  }
  /* one change for the whole table */
  function lbColSet(tx,rows,pc){
    var v=pc.map(function(x){
      return Math.max(0.01,Math.min(100,Math.round(x*100)/100));}).join(',');
    if(rows.every(function(p){return p.getAttribute('data-cw')===v;})) return false;
    edOp(tx,function(){
      rows.forEach(function(p){p.setAttribute('data-cw',v);});});
    lbTblDone(tx);
    return true;
  }
  /* columns `cs` take `want` hundredths each; the others share what is left
     as they did, the ones on the right first when one column is dragged out
     to its words */
  function lbColGive(pc,cs,want,min,right){
    var n=pc.length,last=cs[cs.length-1],rest=[],out=pc.slice(),i;
    for(i=0;i<n;i++) if(cs.indexOf(i)<0&&(!right||i>last)) rest.push(i);
    if(!rest.length) for(i=0;i<n;i++) if(cs.indexOf(i)<0) rest.push(i);
    if(!rest.length) return out;
    var pool=0;
    cs.concat(rest).forEach(function(j){pool+=pc[j];});
    want=Math.max(min,Math.min(want,(pool-min*rest.length)/cs.length));
    if(!(want>0)) return out;
    var left=pool-want*cs.length,was=0;
    rest.forEach(function(j){was+=pc[j];});
    cs.forEach(function(j){out[j]=want;});
    rest.forEach(function(j){out[j]=Math.max(min,left*pc[j]/(was||1));});
    return out;
  }
  /* how wide each column's words are with no line turned over, in the row's
     own pixels on screen: the cells of one column only */
  function lbColNeeds(tx,G){
    var box=tx.cloneNode(false),need=[],put=[],r,c;
    ['contenteditable','id','role','tabindex'].forEach(function(a){
      box.removeAttribute(a);});
    box.style.position='absolute';box.style.left='0';box.style.top='0';
    box.style.width='max-content';box.style.height='0';
    box.style.overflow='hidden';box.style.visibility='hidden';
    for(c=0;c<G.n;c++) need.push(0);
    for(r=0;r<G.nr;r++) for(c=0;c<G.n;c++){
      var q=G.at[r][c];
      if(!q||!q.el||q.r!==r||q.c!==c||q.cs>1) continue;
      var rp=G.rows[r].cloneNode(false),cl=q.el.cloneNode(true);
      rp.style.display='inline-grid';rp.style.gridTemplateColumns='max-content';
      rp.style.whiteSpace='nowrap';
      cl.style.position='relative';cl.style.gridColumn='auto';
      rp.appendChild(cl);box.appendChild(rp);put.push([c,cl]);
    }
    tx.parentNode.appendChild(box);
    put.forEach(function(o){
      need[o[0]]=Math.max(need[o[0]],o[1].getBoundingClientRect().width);});
    box.remove();
    return need;
  }
  /* every column as wide as its words: what is over is shared out as the
     words are; when there is not room, the narrow ones keep their words on a
     line and the others share the rest */
  function lbColFitAll(need,w,min){
    var out=[],left=[],rem=w,i;
    need.forEach(function(x,j){out.push(0);left.push(j);});
    for(;;){
      var fair=rem/left.length,small=left.filter(function(j){
        return need[j]<=fair;});
      if(!left.length||!small.length) break;
      if(small.length===left.length){
        var sum=0;
        left.forEach(function(j){sum+=need[j];});
        left.forEach(function(j){out[j]=need[j]+(rem-sum)*(need[j]/(sum||1));});
        left=[];break;
      }
      small.forEach(function(j){out[j]=need[j];rem-=need[j];});
      left=left.filter(function(j){return small.indexOf(j)<0;});
    }
    var t=0;
    left.forEach(function(j){t+=Math.sqrt(need[j]);});
    left.forEach(function(j){out[j]=rem*Math.sqrt(need[j])/(t||1);});
    for(i=0;i<out.length;i++) out[i]=Math.max(min,out[i]/w*100);
    return out;
  }
  function lbColK(tx){
    var d2=tx.closest('.lb-body');
    return (d2&&d2._lb&&d2._lb.k)||1;
  }
  function lbColMin(tx,w){return LB_COL_MIN*lbColK(tx)/w*100;}
  /* ---- the line, dragged -------------------------------------------------- */
  function lbColHover(e){
    if(lbColDrag||e.buttons) return;
    var on=tool==='select'&&!!lbColEdge(this,e.target,e.clientX,e.clientY);
    if(this.classList.contains('lb-colres')!==on)
      this.classList.toggle('lb-colres',on);
  }
  function lbColDown(e){
    if(e.button!==0||e.defaultPrevented||tool!=='select') return;
    var ed=lbColEdge(this,e.target,e.clientX,e.clientY);
    if(!ed) return;
    e.preventDefault();e.stopPropagation();
    lbColBegin(this,ed,e.clientX);
  }
  function lbColBegin(d2,ed,x0){
    if(lbColDrag) lbColDrag(false);
    var wrap=d2.firstElementChild,k=(d2._lb&&d2._lb.k)||1,
      st=document.createElement('style'),ln=document.createElement('div'),
      id=ed.rows[0].getAttribute('data-tbl')||'',min=lbColMin(ed.tx,ed.w),
      pc=ed.pc,c=ed.c,now=pc,raf=0,moved=false;
    ln.className='lb-colline';
    /* (its style is not in the page: a thumbnail copied from the page while
       the line is held would keep it) */
    document.head.appendChild(st);wrap.appendChild(ln);
    d2.classList.add('lb-colres');
    function lay(){
      raf=0;
      st.textContent='.lb-body.lb-live .lb-tx>p[data-tbl="'+id.replace(/["\\\]]/g,'')
        +'"]{grid-template-columns:'+now.map(function(x){
          return x.toFixed(3)+'fr';}).join(' ')+'!important;}';
      var w=wrap.getBoundingClientRect(),a=ed.rows[0].getBoundingClientRect(),
        z=ed.rows[ed.rows.length-1].getBoundingClientRect(),at=0,i;
      for(i=0;i<=c;i++) at+=now[i];
      var r=ed.rows[ed.ri].getBoundingClientRect();
      ln.style.left=((r.left+r.width*at/100-w.left)/k).toFixed(2)+'px';
      ln.style.top=((a.top-w.top)/k).toFixed(2)+'px';
      ln.style.height=((z.bottom-a.top)/k).toFixed(2)+'px';
    }
    function move(ev){
      ev.preventDefault();ev.stopPropagation();
      if(!moved&&Math.abs(ev.clientX-x0)<2) return;
      moved=true;
      var two=pc[c]+pc[c+1],
        l=Math.max(Math.min(min,two/2),Math.min(two-Math.min(min,two/2),
          pc[c]+(ev.clientX-x0)/ed.w*100));
      now=pc.slice();now[c]=l;now[c+1]=two-l;
      if(!raf) raf=requestAnimationFrame(lay);
    }
    function end(keep){
      cancelAnimationFrame(raf);
      document.removeEventListener('mousemove',move,true);
      document.removeEventListener('mouseup',up,true);
      document.removeEventListener('keydown',key,true);
      window.removeEventListener('blur',off);
      st.remove();ln.remove();d2.classList.remove('lb-colres');
      lbColDrag=null;lbColAt=performance.now();
      if(!keep||!moved||!ed.tx.isConnected) return;
      var tx=ed.tx,fresh=!tx.isContentEditable;
      if(fresh) tx._beginEdit();
      if(lbColSet(tx,ed.rows,now)&&fresh){
        var q=ed.G.at[ed.ri][c];
        if(q&&q.el&&q.el.isConnected) lbTblCaretIn(q.el);
      }
    }
    function up(ev){ev.preventDefault();ev.stopPropagation();end(true);}
    function off(){end(false);}
    function key(ev){
      if(ev.key!=='Escape') return;
      ev.preventDefault();ev.stopPropagation();end(false);
    }
    lbColDrag=end;
    document.addEventListener('mousemove',move,true);
    document.addEventListener('mouseup',up,true);
    document.addEventListener('keydown',key,true);
    window.addEventListener('blur',off);
    lay();
  }
  function lbColDbl(e){
    if(e.button!==0||tool!=='select') return;
    var ed=lbColEdge(this,e.target,e.clientX,e.clientY);
    if(!ed) return;
    e.preventDefault();e.stopPropagation();
    var need=lbColNeeds(ed.tx,ed.G),tx=ed.tx;
    if(!need[ed.c]) return;
    if(!tx.isContentEditable) tx._beginEdit();
    lbColSet(tx,ed.rows,lbColGive(ed.pc,[ed.c],(need[ed.c]+1)/ed.w*100,
      lbColMin(tx,ed.w),true));
  }
  /* the click a drag ends in is the drag's */
  function lbColClick(e){
    if(performance.now()-lbColAt>300) return;
    lbColAt=0;
    if(!lbColEdge(this,e.target,e.clientX,e.clientY)) return;
    e.preventDefault();e.stopPropagation();
  }
  function lbColWire(d2){
    d2.addEventListener('mousemove',lbColHover);
    d2.addEventListener('mouseleave',function(){
      if(!lbColDrag) d2.classList.remove('lb-colres');});
    d2.addEventListener('mousedown',lbColDown,true);
    d2.addEventListener('dblclick',lbColDbl,true);
    d2.addEventListener('click',lbColClick,true);
  }
  /* ---- in numbers --------------------------------------------------------- */
  /* the picked columns and what their width is measured in */
  function lbColPick(K){
    var tx=K.tx,w=K.rows[K.r0].getBoundingClientRect().width,cs=[],c,
      sl=tx.closest('.slide'),s=sl&&sl.getBoundingClientRect().width;
    for(c=K.c0;c<=K.c1;c++) cs.push(c);
    return {cs:cs,w:w,min:lbColMin(tx,w||1),pc:lbColShares(K.rows[0],K.G.n),
      mm:s?w*pageOf().mm[0]/s:0};
  }
  function lbColFit(K,all){
    var o=lbColPick(K),need=lbColNeeds(K.tx,K.G),pc=o.pc;
    if(!o.w) return;
    need=need.map(function(x){return x?x+1:o.min*o.w/100;});
    if(all||o.cs.length===K.G.n) pc=lbColFitAll(need,o.w,o.min);
    else o.cs.forEach(function(c){
      pc=lbColGive(pc,[c],need[c]/o.w*100,o.min,true);});
    lbColSet(K.tx,K.rows,pc);
  }
  function lbColWidthMenu(at){
    var K=lbTblPick();
    if(!K) return;
    var keep=lbTblKeep(K),o=lbColPick(K),m=lbTblMenuNew('lb-tblwidth','column width'),
      many=o.cs.length>1,row=document.createElement('label'),
      inp=document.createElement('input'),whole=o.cs.length===K.G.n;
    row.className='lb-tblw-row';
    var lab=document.createElement('span');
    lab.textContent=many?'Each of the '+o.cs.length+' columns':'This column';
    inp.type='number';inp.step='0.5';inp.min='1';inp.className='pz-num';
    inp.id='lb-tblw-mm';
    inp.setAttribute('aria-label','Width in millimetres');
    inp.value=String(Math.round(o.mm*o.pc[o.cs[0]]/100*10)/10);
    inp.disabled=whole;
    if(whole) row.title='All the columns together are as wide as the text';
    var mm=document.createElement('span');mm.textContent='mm';
    row.appendChild(lab);row.appendChild(inp);row.appendChild(mm);
    m.appendChild(row);
    /* (the field taken away while it has the focus says its number again) */
    var said=false;
    function put(){
      var v=parseFloat(inp.value);
      if(said||!isFinite(v)||v<=0||!o.mm) return;
      said=true;lbTblShut(m);
      var k=lbTblBack(keep);
      if(!k) return;
      var p=lbColPick(k);
      lbColSet(k.tx,k.rows,lbColGive(p.pc,p.cs,v/p.mm*100,p.min,false));
    }
    inp.addEventListener('keydown',function(e){
      if(e.key==='Enter'){e.preventDefault();put();}});
    inp.addEventListener('change',put);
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
    if(!whole) act('lb-tblw-fit','cellfit',many?'As wide as their words':'As wide as its words',
      'The longest line of the column on one line',function(k){lbColFit(k,false);});
    act('lb-tblw-all','cellfit','Every column as wide as its words',
      'The whole table, by what is in each column',function(k){lbColFit(k,true);});
    act('lb-tblw-even','width','Every column the same','',
      function(){lbTblOp('even');});
    lbTblOpenMenu(at,m);
    if(!inp.disabled&&at&&at.getBoundingClientRect) setTimeout(function(){
      if(m.isConnected){inp.focus();inp.select();}},0);
  }
  function lbColBoot(){
    var b=$('#lb-tbl-width');
    if(!b) return;
    b.addEventListener('mousedown',function(e){e.preventDefault();});
    b.addEventListener('click',function(e){
      e.stopPropagation();
      if(b.getAttribute('aria-expanded')==='true') overlayClose();
      else lbColWidthMenu(b);
    });
  }
