/* 57n7-logbook-table-totals.js: a cell that is the total of the numbers
   above it. Part of the deck editor's single IIFE (see 00-page.js); it does
   not parse on its own. */
  /* ---- A table's totals ----
     A cell of a table in a logbook's text can be the total of its column:
     the sum, the average, the count, the smallest or the largest of the
     numbers above it, under the header rows. The cell says which on its
     span (`data-sum`) and its words are the result, written the way the
     numbers above are written (their decimal places, their thousands
     commas, the sign or unit they share). The words are written again
     whenever those numbers change, so the Word file, the PDF and every
     other reader of the table have the right number with nothing more to
     do. A total is never counted in another total, so a column may have
     subtotals and a total under them. Typing over a total makes it an
     ordinary cell again. Table > Total is the door. */
  var LB_SUM_KINDS=[
    ['sum','Sum','The numbers above this cell, added up'],
    ['mean','Average','The mean of the numbers above this cell'],
    ['count','Count','How many numbers there are above this cell'],
    ['min','Smallest','The smallest of the numbers above this cell'],
    ['max','Largest','The largest of the numbers above this cell']];
  var LB_SUM_ZW=new RegExp(String.fromCharCode(8203),'g');
  /* a minus sign or a dash written before a number is its sign */
  var LB_SUM_DASH=new RegExp('['+String.fromCharCode(8722,8211)+']');
  var LB_SUM_NEG=new RegExp('^[-'+String.fromCharCode(8722,8211)+']\\s*'
    +'([^\\w\\s.+\\-'+String.fromCharCode(8722,8211)+']{1,2})\\s*(\\d.*)$');
  function lbSumKind(v){
    v=String(v||'');
    return LB_SUM_KINDS.some(function(k){return k[0]===v;})?v:'';
  }
  /* a cell's words as a number and how it is written: {n, dec (decimal
     places), sep (thousands commas), pre (a sign before it), suf (a unit
     after it)}; null when they are not a number */
  function lbSumRead(t){
    t=String(t==null?'':t).replace(LB_SUM_ZW,'').replace(/\s+/g,' ').trim();
    /* a minus written before the money's sign is the number's: -$8 */
    var neg=LB_SUM_NEG.exec(t);
    if(neg) t=neg[1]+'-'+neg[2];
    var n=lbTblNum(t);
    if(n==null||!isFinite(n)) return null;
    var d=/\.(\d+)/.exec(t),pre=/^([^\w\s.+\-]{1,2})\s*[\d.+\-]/.exec(t),
      suf=/\d(\s?[^\d\s.,][^\d]*)$/.exec(t);
    return {n:n,dec:d?d[1].length:0,sep:/\d,\d{3}/.test(t),
      pre:pre&&!LB_SUM_DASH.test(pre[1])?pre[1]:'',suf:suf?suf[1]:''};
  }
  /* a result written as the numbers it is of are written */
  function lbSumSay(x,dec,sep,pre,suf){
    var p=Math.abs(x).toFixed(dec).split('.');
    if(sep) p[0]=p[0].replace(/\B(?=(\d{3})+(?!\d))/g,',');
    return (x<0&&+Math.abs(x).toFixed(dec)?'-':'')+pre+p.join('.')+suf;
  }
  /* what a total of `kind` says, given the words of the cells above it:
     '' when none of them is a number (a count says 0) */
  function lbSumCalc(kind,texts){
    var vs=[],dec=0,sep=false,pre=null,suf=null;
    (texts||[]).forEach(function(t){
      var r=lbSumRead(t);
      if(!r) return;
      vs.push(r.n);
      dec=Math.max(dec,r.dec);sep=sep||r.sep;
      pre=pre==null?r.pre:(pre===r.pre?pre:'');
      suf=suf==null?r.suf:(suf===r.suf?suf:'');
    });
    if(kind==='count') return String(vs.length);
    if(!vs.length) return '';
    dec=Math.min(dec,8);
    var k=Math.pow(10,dec),x;
    if(kind==='min') x=Math.min.apply(null,vs);
    else if(kind==='max') x=Math.max.apply(null,vs);
    else{
      /* added in whole units of the last decimal place, so 0.1 and 0.2
         are 0.3 */
      var tot=0;
      vs.forEach(function(v){tot+=Math.round(v*k);});
      x=tot/k;
      if(kind==='mean'){
        x=tot/k/vs.length;
        /* one more place than the numbers have, unless it comes out even */
        if(dec<8&&!/0$/.test(x.toFixed(dec+1))) dec++;
      }
    }
    return lbSumSay(x,dec,sep,pre||'',suf||'');
  }
  function lbSumText(el){
    return paraPlain(el.innerHTML).replace(LB_SUM_ZW,'').replace(/\s+/g,' ')
      .trim();
  }
  /* the words of the cells a total at row r, column c is of: under the
     header rows and above it, in its own column, no other total */
  function lbSumAbove(G,heads,r,c){
    var out=[];
    for(var i=heads;i<r;i++){
      var q=G.at[i]&&G.at[i][c];
      if(!q||!q.el||q.r!==i||q.c!==c||q.el.hasAttribute('data-sum')) continue;
      /* a cell of several paragraphs is not one number */
      out.push(q.el.querySelectorAll('span[data-tp]').length>1?''
        :lbSumText(q.el));
    }
    return out;
  }
  /* a total's words into its cell: the look of its first words is kept,
     and so is the break a cell ends with */
  function lbSumPut(el,words){
    var w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT),n,first=null;
    while((n=w.nextNode()))
      if(!first&&n.nodeValue.replace(LB_SUM_ZW,'').trim()) first=n;
    if(!first){
      el.textContent=words;
      el.appendChild(document.createElement('br'));
      return;
    }
    first.nodeValue=words;
    (function prune(node){
      [].slice.call(node.childNodes).forEach(function(c){
        if(c===first) return;
        if(c.nodeType===1&&c.contains(first)){prune(c);return;}
        if(node===el&&c===el.lastChild&&c.nodeName==='BR') return;
        node.removeChild(c);
      });
    })(el);
  }
  /* Every total of a column brought up to date (lbSettle): drawing, not
     typing, so it is no step of the column's undo. A total the caret is in
     whose words are not the result has been typed over: an ordinary cell
     again. Returns whether a cell changed. */
  function lbSumSync(tx){
    if(!tx||!tx.querySelector('span[data-td][data-sum]')) return false;
    var seen={},todo=[],sel=window.getSelection(),
      at=(sel&&sel.rangeCount&&document.activeElement===tx)
        ?sel.getRangeAt(0).startContainer:null;
    [].forEach.call(tx.querySelectorAll('p[data-tbl]'),function(p){
      var id=p.getAttribute('data-tbl');
      if(seen[id]||!p.querySelector('span[data-sum]')
         &&!lbTblRows(p).some(function(x){return !!x.querySelector('span[data-sum]');}))
        {seen[id]=1;return;}
      seen[id]=1;
      var rows=lbTblRows(p),G=lbTblGrid(rows),heads=lbTblHeads(rows),r,c,q;
      for(r=0;r<G.nr;r++) for(c=0;c<G.n;c++){
        q=G.at[r][c];
        if(!q||!q.el||q.r!==r||q.c!==c||!q.el.hasAttribute('data-sum')) continue;
        var kind=lbSumKind(q.el.getAttribute('data-sum')),
          want=kind?lbSumCalc(kind,lbSumAbove(G,heads,r,c)):'';
        if(!kind||lbSumText(q.el)!==want)
          todo.push({el:q.el,kind:kind,want:want});
      }
    });
    if(!todo.length) return false;
    refQuiet(tx,function(){
      todo.forEach(function(x){
        if(!x.kind||(at&&x.el.contains(at))) x.el.removeAttribute('data-sum');
        else lbSumPut(x.el,x.want);
      });
    });
    /* the words the file keeps are the words on the page (a total is no
       step, so nothing else says they changed) */
    if(tx.__jvJ) tx.__jvJ.dirty=true;
    if(tx.__jvFlush) tx.__jvFlush();
    return true;
  }
  /* TOTAL: the cell the caret is in becomes a total of `kind`, or with ''
     an ordinary cell again. One step of Ctrl+Z. */
  function lbSumSet(kind){
    var K=lbTblPick();
    if(!K){toast('Click in the cell that is to hold the total first',4000);
      return;}
    var q=K.G.at[K.r0][K.c0],el=q&&q.el;
    if(!el) return;
    if(!kind){
      if(!el.hasAttribute('data-sum')) return;
      lbTblDo(K,function(){el.removeAttribute('data-sum');},el);
      toast('An ordinary cell again. Its number stays as it is',4000);
      return;
    }
    var above=lbSumAbove(K.G,lbTblHeads(K.rows),K.r0,K.c0),
      n=above.filter(function(t){return !!lbSumRead(t);}).length,
      want=lbSumCalc(kind,above),name='';
    LB_SUM_KINDS.forEach(function(k){if(k[0]===kind) name=k[1];});
    if(!n){toast('There is no number above this cell in its column',5000);
      return;}
    lbTblDo(K,function(){
      el.setAttribute('data-sum',kind);
      lbSumPut(el,want);
    },el);
    toast(name+' of the '+n+(n===1?' number':' numbers')+' above: '+want
      +'. It follows them as they change',5000);
  }
  /* Table > Total: the kinds, the one the cell is lit, and for a total the
     way back to an ordinary cell. Built as it opens, like the tab's other
     menus (lbTblMenuNew). */
  function lbSumMenu(at){
    var K=lbTblPick();
    if(!K) return;
    var q=K.G.at[K.r0][K.c0],
      now=q&&q.el?lbSumKind(q.el.getAttribute('data-sum')):'';
    var m=lbTblMenuNew('lb-tblsum','of the numbers above');
    function row(label,title,kind){
      var b=document.createElement('button');b.type='button';
      b.className='dbtn vw-opt';b.textContent=label;b.title=title;
      b.dataset.sum=kind;
      if(kind) b.setAttribute('aria-pressed',String(now===kind));
      b.addEventListener('click',function(e){
        e.stopPropagation();lbTblShut(m);lbSumSet(kind);});
      m.appendChild(b);
    }
    LB_SUM_KINDS.forEach(function(k){row(k[1],k[2],k[0]);});
    /* only a total can be made an ordinary cell */
    if(now) row('An ordinary cell','No longer a total: the number in the '
      +'cell stays as it is','');
    lbTblOpenMenu(at,m);
  }
  function lbSumBoot(){
    var b=$('#lb-tb-total');
    if(!b) return;
    b.addEventListener('mousedown',function(e){e.preventDefault();});
    b.addEventListener('click',function(e){
      e.stopPropagation();
      if(b.getAttribute('aria-expanded')==='true') overlayClose();
      else lbSumMenu(b);
    });
  }
