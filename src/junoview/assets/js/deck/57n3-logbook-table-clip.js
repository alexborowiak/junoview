/* 57n3-logbook-table-clip.js: a logbook's cells copied, cut, pasted and
   formatted. Part of the deck editor's single IIFE (see 00-page.js); it
   does not parse on its own. */
  /* ---- Cells on the clipboard ----
     Several cells highlighted are a rectangle (57n2 lbTblPick), and the
     clipboard has that rectangle: a table for Word and Excel, tabs and
     lines for anything else. Pasted into a cell, a block of cells fills the
     cells from there, with rows added as they are needed; words of several
     paragraphs are lines of the one cell. (Left to the paragraphs' own
     paste, a word pasted in a cell would go into the row's last, and two
     lines would cut the row in two.) Pasted into the running text, a table
     (ours, Word's, a web page's) is a table. */
  function lbTblCopyHtml(K){
    var cells=[],txt=[],h='',heads=lbTblHeads(K.rows),r,c,
      ts=K.rows[0].getAttribute('data-ts')||'',tb=K.rows[0].getAttribute('data-tb')||'';
    for(r=K.r0;r<=K.r1;r++){
      var line=[],rh=paraRh(K.rows[r].getAttribute('data-rh'));
      /* its height, ours and as a height any table understands */
      h+=rh?'<tr data-rh="'+rh+'" style="height:'+rh.slice(1)+'pt">':'<tr>';
      for(c=K.c0;c<=K.c1;c++){
        var q=K.G.at[r][c];
        if(!q||!q.el||q.r!==r||q.c!==c){line.push('');continue;}
        cells.push(q);
        var one=sanitizeRich(q.el.innerHTML).html.replace(/<br>$/i,''),tag=r<heads?'th':'td';
        line.push(paraPlain(one).replace(/​/g,'').replace(/\s*\n\s*/g,' '));
        var a='',sh=paraSh(q.el.getAttribute('data-sh'));
        LB_TD_LOOK.forEach(function(n){
          var v=q.el.getAttribute(n);
          if(v) a+=' '+n+'="'+esc(v)+'"';});
        h+='<'+tag+(q.cs>1?' colspan="'+q.cs+'"':'')+(q.rs>1?' rowspan="'+q.rs+'"':'')+a
          +' style="border:1px solid #999;padding:2px 5px;'
          +(sh?'background:'+(tblHex(tokVal(sh))||'')+';':'')+'">'+one+'</'+tag+'>';
      }
      h+='</tr>';txt.push(line.join('\t'));
    }
    var cw=(lbTblCw(K.rows[0])||[]).slice(K.c0,K.c1+1).join(',');
    return {txt:txt.join('\n'),cells:cells,html:'<div data-jv-copy="1"><table'
      +(cw?' data-cw="'+cw+'"':'')+(ts?' data-ts="'+esc(ts)+'"':'')
      +(tb?' data-tb="'+esc(tb)+'"':'')
      +' style="border-collapse:collapse">'+h+'</table></div>'};
  }
  function lbTblCopy(e){
    if(!isLogbook()||!e.clipboardData) return;
    var tx=lbEditor(),K=tx&&tx.contains(e.target)?lbTblPick():null;
    if(!K||K.one) return;
    var o=lbTblCopyHtml(K);
    try{
      e.clipboardData.setData('text/plain',o.txt);
      e.clipboardData.setData('text/html',o.html);
    }catch(err){return;}
    e.preventDefault();e.stopImmediatePropagation();
    if(e.type==='cut') lbTblClear(K);
  }
  /* a <table> as rows of cells [{h, cs, rs, th, at}], every one of its grid
     there (a covered one null) */
  function lbTblFromTable(tb){
    var out=[],at={},hs={};
    $$('tr',tb).filter(function(tr){return tr.closest('table')===tb;}).forEach(function(tr,r){
      var row=out[r]=out[r]||[],c=0,ths=0,n=0;
      [].slice.call(tr.children).forEach(function(td){
        if(!/^T[DH]$/.test(td.tagName)) return;
        while(row[c]!==undefined) c++;
        n++;if(td.tagName==='TH') ths++;
        var cs=Math.max(1,Math.min(16,+td.getAttribute('colspan')||1)),
          rs=Math.max(1,Math.min(200,+td.getAttribute('rowspan')||1)),look={};
        LB_TD_LOOK.forEach(function(a){
          if(td.hasAttribute(a)) look[a]=td.getAttribute(a);});
        var al=/(center|right|justify)/.exec((td.style&&td.style.textAlign)
          ||td.getAttribute('align')||'');
        if(al&&!look['data-ca']) look['data-ca']={center:'c',right:'r',justify:'j'}[al[1]];
        /* a table in a cell is its words */
        var ps=parasParse(td.innerHTML,null);
        var cell={h:ps.map(function(p){return p.h;}).filter(Boolean).join('<br>'),
          cs:cs,rs:rs,look:look};
        for(var i=0;i<rs;i++){
          out[r+i]=out[r+i]||[];
          for(var k=0;k<cs;k++) out[r+i][c+k]=(i||k)?null:cell;
        }
        c+=cs;
      });
      at[r]=n&&ths===n;
      /* its height */
      var rh=paraRh(tr.getAttribute('data-rh'));
      if(!rh&&tr.style&&/^\d+(\.\d+)?(pt|px)$/.test(tr.style.height||'')){
        var hv=parseFloat(tr.style.height);
        rh=paraRh('a'+Math.round((/px$/.test(tr.style.height)?hv*0.75:hv)*10)/10);
      }
      if(rh) hs[r]=rh;
    });
    var nc=0;
    out.forEach(function(row){nc=Math.max(nc,row.length);});
    nc=Math.min(16,nc);
    out=out.filter(function(row){return row.length;});
    out.forEach(function(row){
      for(var c=0;c<nc;c++) if(row[c]===undefined) row[c]={h:'',cs:1,rs:1,look:{}};
      row.length=nc;});
    var heads=0;
    if(tb.querySelector('thead')) heads=$$('thead tr',tb).length;
    else while(at[heads]) heads++;
    return {rows:out,n:nc,heads:heads<out.length?heads:0,hs:hs,
      cw:paraCw(tb.getAttribute('data-cw')),ts:paraTs(tb.getAttribute('data-ts')),
      tb:paraBd(tb.getAttribute('data-tb'))};
  }
  function lbTblCellTag(x,under){
    if(!x) return '<span data-td="1" data-cv="'+(under?2:1)+'"></span>';
    var a='';
    LB_TD_LOOK.forEach(function(n){if(x.look[n]) a+=' '+n+'="'+esc(x.look[n])+'"';});
    if(paraTc(x.cc)) a+=' data-cc="'+paraTc(x.cc)+'"';
    return '<span data-td="1"'+(x.cs>1?' data-gc="'+x.cs+'"':'')
      +(x.rs>1?' data-gr="'+x.rs+'"':'')+a+'>'+x.h+'</span>';
  }
  /* the tables of some markup as rows of ours, in place */
  function lbTblHtmlIn(html){
    var t=document.createElement('template');t.innerHTML=String(html||'');
    $$('table',t.content).forEach(function(tb){
      if(!tb.parentNode||(tb.parentNode.closest&&tb.parentNode.closest('table'))) return;
      var T=lbTblFromTable(tb);
      /* a table of one cell is only a box round some words */
      if(!T.rows.length||(T.rows.length===1&&T.n===1)) return;
      var f=document.createElement('template'),id=lbTblId()+(lbTblPasteN++),s='';
      T.rows.forEach(function(row,r){
        s+='<p data-tbl="'+id+'" data-cw="'+((T.cw&&T.cw.split(',').length===T.n)?T.cw
          :new Array(T.n+1).join('1,').slice(0,-1))+'"'+(r<T.heads?' data-th="1"':'')
          +(T.ts?' data-ts="'+T.ts+'"':'')+(T.tb?' data-tb="'+T.tb+'"':'')
          +(T.hs&&T.hs[r]?' data-rh="'+T.hs[r]+'"':'')+'>'
          +row.map(function(x){return lbTblCellTag(x,false);}).join('')+'</p>';
      });
      f.innerHTML=s;
      tb.parentNode.replaceChild(f.content,tb);
    });
    return t.innerHTML;
  }
  var lbTblPasteN=0;
  /* the block of cells a paste is, or null: a table (or rows of ours) and
     nothing else, or lines with tabs in them */
  function lbTblMatrix(html,txt){
    if(html&&/<table|data-tbl/i.test(html)){
      var t=document.createElement('template');t.innerHTML=lbTblHtmlIn(html);
      $$('style,script,meta,title,head,link,xml',t.content).forEach(function(n){n.remove();});
      var rows=$$('p[data-tbl]',t.content);
      if(rows.length){
        var rest=t.content.cloneNode(true);
        $$('p[data-tbl]',rest).forEach(function(n){n.remove();});
        if(!String(rest.textContent||'').trim())
          return rows.map(function(p){
            return lbTblCells(p).map(function(c){
              return sanitizeRich(c.innerHTML).html;});});
      }
    }
    txt=String(txt||'');
    if(txt.indexOf('\t')<0) return null;
    return txt.replace(/\n+$/,'').split('\n').map(function(l){
      return l.split('\t').map(function(x){return esc(x.replace(/^"([^]*)"$/,'$1'));});});
  }
  /* ...with changes tracked: each cell's words struck through and the new
     ones put in beside them, the rows it needs marked as put in. False when
     what is pasted is no block of cells. */
  function lbTblPasteTrk(K,html,txt){
    var M=lbTblMatrix(html,txt),tx=K.tx,s=window.getSelection(),land=null;
    if(!M||(M.length<2&&M[0].length<2)) return false;
    edOneStep(tx,function(){
      var G=K.G,rows=K.rows;
      if(G.nr<K.r0+M.length) edOp(tx,function(){
        while(G.nr<K.r0+M.length){
          lbTblInsRow(G,G.nr,G.nr-1).setAttribute('data-rc',lbTrkStamp('i'));
          rows=lbTblRows(rows[0]);G=lbTblGrid(lbTblFixed(rows));
        }
        lbTblNorm(tx);
      });
      M.forEach(function(line,i){
        line.forEach(function(h,j){
          var q=G.at[K.r0+i]&&G.at[K.r0+i][K.c0+j];
          if(!q||!q.el||q.r!==K.r0+i||q.c!==K.c0+j) return;
          var r=document.createRange(),t=paraPlain(h).split('\n');
          r.selectNodeContents(q.el);
          if(lbTblEmpty(q.el)) r.collapse(true);
          s.removeAllRanges();s.addRange(r);
          if(!paraPlain(h).trim()){
            if(!r.collapsed) lbTrackDelete(tx,'deleteContentBackward');
          } else lbTrackLines(tx,t);
          land=q.el;
        });
      });
    });
    if(land) lbTblCaretIn(land);
    lbTblDone(tx);
    if(M.some(function(l){return K.c0+l.length>K.G.n;}))
      toast('The table has no room for every column: add columns and paste again',5000);
    return true;
  }
  /* A paste into a logbook's text. True when it was taken here; markup with
     its tables as rows of ours, to be pasted as paragraphs; or null */
  function lbTblPaste(tx,html,txt,plainOnly,e){
    var K=lbTblPick();
    if(plainOnly) html='';
    if(!K) return (html&&/<table/i.test(html))?lbTblHtmlIn(html):null;
    var M=lbTblMatrix(html,txt),s=window.getSelection();
    function took(){e.preventDefault();e.stopPropagation();return true;}
    if(M&&(M.length>1||M[0].length>1)){
      var rows=K.rows,land=null;
      edOp(tx,function(){
        var G=K.G;
        while(G.nr<K.r0+M.length){
          lbTblInsRow(G,G.nr,G.nr-1);
          rows=lbTblRows(rows[0]);G=lbTblGrid(lbTblFixed(rows));
        }
        M.forEach(function(line,i){
          line.forEach(function(h,j){
            var q=G.at[K.r0+i]&&G.at[K.r0+i][K.c0+j];
            /* (past the last column there is nowhere to put it) */
            if(!q||!q.el||q.r!==K.r0+i||q.c!==K.c0+j) return;
            q.el.innerHTML=h||'<br>';
            land=q.el;
          });
        });
        lbTblNorm(tx);
      });
      if(land) lbTblCaretIn(land);
      lbTblDone(tx);
      if(M.some(function(l){return K.c0+l.length>K.G.n;}))
        toast('The table has no room for every column: add columns and paste again',5000);
      return took();
    }
    var ps=html&&/<[a-z]/i.test(html)?paraTrim(parasParse(pasteClean(html),null)):null;
    if(!ps||!ps.length) ps=String(txt||'').replace(/\n+$/,'').split('\n')
      .map(function(l){return paraNew({},esc(l));});
    var h=lbBmStrip(ps.map(function(p){return p.h;}).join('<br>'),true);
    if(!h||!s.rangeCount) return null;
    edOp(tx,function(){
      var r=s.getRangeAt(0),t=document.createElement('template');
      r.deleteContents();
      t.innerHTML=h;
      var last=t.content.lastChild;
      r.insertNode(t.content);
      if(last){
        var r2=document.createRange();r2.setStartAfter(last);r2.collapse(true);
        s.removeAllRanges();s.addRange(r2);
      }
      lbTblNorm(tx);
    });
    lbTblDone(tx);
    return took();
  }
  /* ---- A format on a rectangle of cells: a row's run of them at a time
     (the browser's own highlight is every cell from the first to the last,
     line by line), and one step of Ctrl+Z. True when it was done here. */
  var lbTblEaching=false;
  /* ...its runs, [[the first cell, the last]], or null where the highlight
     is no such rectangle */
  function lbTblPicked(K){
    if(!K||K.one||K.r0===K.r1||(K.c0===0&&K.c1===K.G.n-1)) return null;
    var runs=[];
    for(var r=K.r0;r<=K.r1;r++){
      var row=K.G.cells[r].filter(function(el,c){
        return c>=K.c0&&c<=K.c1&&!el.hasAttribute('data-cv');});
      if(row.length) runs.push([row[0],row[row.length-1]]);
    }
    return runs;
  }
  function lbTblEach(fn,cmd){
    if(lbTblEaching||!isLogbook()) return false;
    var K=lbTblPick(),runs=lbTblPicked(K);
    if(!runs) return false;
    var tx=K.tx,j=edSeal(tx),from=j?j.st.length:0,s=window.getSelection();
    function pick(a,b){
      var rg=document.createRange();
      rg.setStart(a,0);rg.setEnd(b,b.childNodes.length);
      s.removeAllRanges();s.addRange(rg);
    }
    var on=cmd?runs.map(function(p){
      pick(p[0],p[1]);
      try{return document.queryCommandState(cmd);}catch(e){return false;}}):null;
    var all=on&&on.every(Boolean);
    lbTblEaching=true;
    try{
      histOne(function(){
        runs.forEach(function(p,i){
          /* (some on, some off: on, as a word processor's B is) */
          if(on&&on[i]&&!all) return;
          pick(p[0],p[1]);fn();
        });
        if(tx.__jvFlush) tx.__jvFlush();
      });
    }finally{lbTblEaching=false;}
    if(j){
      edSeal(tx);
      var mine=j.st.splice(from).filter(function(st){return st.recs.length;});
      if(mine.length){
        var one={kind:'op',recs:[],before:mine[0].before,after:mine[mine.length-1].after};
        mine.forEach(function(st){one.recs.push.apply(one.recs,st.recs);});
        j.st.push(one);
      }
    }
    if(runs.length) pick(runs[0][0],runs[runs.length-1][1]);
    if(j) j.sel=edSel(tx);
    return true;
  }
  function lbTblClipBoot(){
    document.addEventListener('copy',lbTblCopy,true);
    document.addEventListener('cut',lbTblCopy,true);
  }
