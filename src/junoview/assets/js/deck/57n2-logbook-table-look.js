/* 57n2-logbook-table-look.js: a logbook's tables, merged, dressed and
   sorted. Part of the deck editor's single IIFE (see 00-page.js); it does
   not parse on its own. */
  /* ---- Merged cells, borders and shading, sorting ----
     A row stays a paragraph and every row keeps a cell for every column
     (57n). The additions are attributes the sanitizer checks (paraTs,
     paraBd, tdLook, 20), so they are undone, copied, split into sections
     and kept in versions with the words:
       a cell merged over others says how many columns (data-gc) and rows
         (data-gr); the cells under it stay, empty, marked data-cv (1 not
         drawn at all; 2, below it, holding the place in its own row);
       a cell's own alignment, shading and borders (data-ca, data-va,
         data-sh, data-bd), and the table's look and switches and its own
         borders (data-ts, data-tb) on every row.
     The drawing is worked out from those (lbTblDress) and written on the
     cells as custom properties, never stored and never a step of Ctrl+Z.
     Every edge of the grid is worked out once, from the two cells that
     meet on it, the table and its look, and drawn by both of them in the
     same place (the cell's ::after, half a line outside it), so a row that
     starts a page is closed above. A cell merged down is as tall as its
     rows, laid over them; its words are no row's, so when they need more
     room the last of its rows is taller (lbTblTall). Its rows are kept on
     one page (lbBrkRules), and where a page cannot hold them all, each
     page draws its own part (lbTblSeg).
     A header row is drawn again on every page the table runs on to
     (lbThWant, in 57h2's page after page): a band is kept clear at the
     page's top and the header's copy painted there (lbThPaint), in the
     editor, the show, the print and the exports alike.
     Highlighting from one cell to another picks the rectangle of cells
     between them (lbTblPick), shown as whole cells, and the Table tab and
     the right-click menu act on those, or on the caret's cell. */
  var LB_TBL_EM=-1;              /* a weight that is the type's (.06em) */
  var LB_TBL_LOOKS={
    '':{t:[-1],r:[-1],b:[-1],l:[-1],h:[-1],v:[-1],u:[-1],hd:{k:'ink',n:7},bd:{k:'ink',n:6}},
    plain:{bd:{k:'ink',n:6}},
    rows:{t:[0.5],b:[0.5],h:[0.5],u:[1],bd:{k:'ink',n:6}},
    lines:{t:[1.5],b:[1.5],u:[0.75],bd:{k:'ink',n:6}},
    head:{t:[0.5,'@accent'],b:[0.5,'@accent'],h:[0.5,'@accent'],u:[0.5,'@accent'],
      hd:{k:'acc',n:100},bd:{k:'acc',n:13}},
    soft:{t:[0.75,'@accent'],b:[0.75,'@accent'],h:[0.5,'@accent'],u:[0.75,'@accent'],
      hd:{k:'acc',n:24},bd:{k:'acc',n:9}}};
  /* the gallery: a look, and whether its rows are banded */
  var LB_TBL_CARDS=[['',0,'Grid','A line round every cell'],
    ['plain',0,'Plain','No lines: the words alone'],
    ['rows',0,'Ruled rows','A line between rows, none between columns'],
    ['lines',0,'Three lines','A line above, below and under the header, as a '
      +'journal’s tables have'],
    ['head',0,'Header band','The header filled with the accent colour'],
    ['rows',1,'Banded rows','Every other row shaded'],
    ['head',1,'Band and rows','A filled header and shaded rows'],
    ['soft',0,'Soft header','A pale header, a line between rows']];
  var LB_TBL_SH=['#f2f2f2','#d9d9d9','#fff2cc','#e2efda','#deebf7','#fbe5d6',
    '#e4dfec'];
  var LB_TBL_WTS=[0.5,0.75,1,1.5,2.25,3];
  /* ---- the table as a grid ---------------------------------------------- */
  /* the tables of a column: each a run of rows */
  function lbTblRuns(tx){
    var out=[],cur=null,prev=null;
    $$('p[data-tbl]',tx).forEach(function(p){
      if(!prev||prev.nextElementSibling!==p
         ||prev.getAttribute('data-tbl')!==p.getAttribute('data-tbl'))
        out.push(cur=[]);
      cur.push(p);prev=p;
    });
    return out;
  }
  function lbTblSpanOf(el,a){
    var v=el?el.getAttribute(a):'';
    return /^\d{1,3}$/.test(v||'')?Math.max(1,+v):1;
  }
  function lbTblSpan(el,a,n){
    if(n>1) el.setAttribute(a,String(n)); else el.removeAttribute(a);
  }
  /* at[r][c]: what is drawn there, {r, c, rs, cs, el}, merged cells over
     the ones they cover, never over each other or past the table */
  function lbTblGrid(rows){
    var G={rows:rows,nr:rows.length,n:0,cells:[],at:[]};
    rows.forEach(function(p){
      var cs=lbTblCells(p);
      G.n=Math.max(G.n,cs.length);G.cells.push(cs);G.at.push([]);});
    for(var r=0;r<G.nr;r++) for(var c=0;c<G.n;c++){
      if(G.at[r][c]) continue;
      var el=G.cells[r][c]||null,cs=1,rs=1,w,k,i,ok;
      if(el&&!el.hasAttribute('data-cv')){
        w=Math.min(lbTblSpanOf(el,'data-gc'),G.n-c);
        while(cs<w&&!G.at[r][c+cs]) cs++;
        w=Math.min(lbTblSpanOf(el,'data-gr'),G.nr-r);
        for(ok=true;rs<w&&ok;rs+=ok?1:0)
          for(k=0;k<cs;k++) if(G.at[r+rs][c+k]) ok=false;
      }
      var q={r:r,c:c,rs:rs,cs:cs,el:el};
      for(i=0;i<rs;i++) for(k=0;k<cs;k++) G.at[r+i][c+k]=q;
    }
    return G;
  }
  function lbTblHeads(rows){
    var n=0;
    while(n<rows.length&&rows[n].getAttribute('data-th')==='1') n++;
    return n;
  }
  /* what a merge covers, marked and emptied; what it says, true. Returns
     whether anything changed. */
  function lbTblFix(rows){
    var G=lbTblGrid(rows),ch=false;
    function put(el,a,v){
      if(v==null||v===''){if(el.hasAttribute(a)){el.removeAttribute(a);ch=true;}}
      else if(el.getAttribute(a)!==String(v)){el.setAttribute(a,String(v));ch=true;}
    }
    for(var r=0;r<G.nr;r++) for(var c=0;c<G.n;c++){
      var el=G.cells[r][c],q=G.at[r][c];
      if(!el||!q) continue;
      if(q.r===r&&q.c===c){
        put(el,'data-cv','');
        put(el,'data-gc',q.cs>1?q.cs:'');put(el,'data-gr',q.rs>1?q.rs:'');
        continue;
      }
      put(el,'data-cv',q.c===c&&q.r<r?2:1);
      ['data-gc','data-gr','data-ca','data-va','data-sh','data-bd']
        .forEach(function(a){put(el,a,'');});
      /* words that landed under a merged cell are its words */
      if(q.el&&el.textContent.replace(/​/g,'').trim()){
        lbTblJoin(q.el,el);ch=true;
      }
    }
    return ch;
  }
  function lbTblFixed(rows){lbTblFix(rows);return rows;}
  function lbTblEmpty(el){return !String(el.textContent||'').replace(/​/g,'').trim();}
  /* the words of `from` after `to`'s, on a line of their own; `from` is
     left an empty cell */
  function lbTblJoin(to,from){
    if(!lbTblEmpty(from)){
      if(lbTblEmpty(to)) while(to.firstChild) to.removeChild(to.firstChild);
      else {
        if(to.lastChild&&to.lastChild.nodeName==='BR') to.removeChild(to.lastChild);
        to.appendChild(document.createElement('br'));
      }
      while(from.firstChild) to.appendChild(from.firstChild);
      if(to.lastChild&&to.lastChild.nodeName==='BR'&&to.childNodes.length>1
         &&to.lastChild.previousSibling.nodeName!=='BR') to.removeChild(to.lastChild);
    }
    while(from.firstChild) from.removeChild(from.firstChild);
    from.appendChild(document.createElement('br'));
  }
  var LB_TD_LOOK=['data-ca','data-va','data-sh','data-bd'];
  /* a new cell looks as `from` does */
  function lbTblLookTo(from,to){
    if(!from) return;
    LB_TD_LOOK.forEach(function(a){
      var v=from.getAttribute(a);
      if(v) to.setAttribute(a,v);});
  }
  /* a merged cell's first row or column goes: it begins in `to` */
  function lbTblMoveTo(q,to,rs,cs){
    if(!to||!q.el) return;
    while(to.firstChild) to.removeChild(to.firstChild);
    while(q.el.firstChild) to.appendChild(q.el.firstChild);
    if(!to.firstChild) to.appendChild(document.createElement('br'));
    to.removeAttribute('data-cv');
    LB_TD_LOOK.forEach(function(a){
      var v=q.el.getAttribute(a);
      if(v) to.setAttribute(a,v); else to.removeAttribute(a);});
    lbTblSpan(to,'data-gr',rs);lbTblSpan(to,'data-gc',cs);
  }
  /* ---- the look ------------------------------------------------------------ */
  function lbTblTs(p){
    var w=paraTs(p.getAttribute?p.getAttribute('data-ts'):p).split(' '),o={id:''};
    w.forEach(function(x){
      if(/^(band|first|once|tight)$/.test(x)) o[x]=1; else o.id=x;});
    return o;
  }
  function lbTblTsStr(o){
    return paraTs([o.id||''].concat(['band','first','once','tight'].filter(
      function(k){return o[k];})).join(' '));
  }
  /* borders said: {edge: [weight, colour]} */
  function lbTblBd(v){
    var o={};
    paraBd(v).split(' ').forEach(function(x){
      if(x) o[x.charAt(0)]=[parseFloat(x.slice(1))||0,(/[#@].*$/.exec(x)||[''])[0]];});
    return o;
  }
  function lbTblBdStr(o){
    return paraBd(['t','r','b','l','h','v','u'].map(function(k){
      return o[k]?k+o[k][0]+(o[k][0]?(o[k][1]||''):''):'';}).filter(Boolean).join(' '));
  }
  function lbTblLookOf(p){
    var ts=lbTblTs(p),K=LB_TBL_LOOKS[ts.id]||LB_TBL_LOOKS[''],
      own=lbTblBd(p.getAttribute('data-tb')),L={ts:ts,hd:K.hd||null,bd:K.bd};
    ['t','r','b','l','h','v','u'].forEach(function(k){
      L[k]=own[k]||K[k]||(k==='u'?null:[0]);});
    /* (a line under the header: its own, or the one between any two rows) */
    if(!own.u) L.u=own.h||K.u||L.h;
    return L;
  }
  function lbTblAcc(){return tblHex(tokVal('@accent'))||'#39a9c0';}
  /* a fill, as the page draws it and as a colour on white paper */
  function lbTblFillCss(f){
    if(!f) return '';
    if(f.k==='ink') return 'color-mix(in srgb,currentColor '+f.n+'%,transparent)';
    return f.n>=100?lbTblAcc()
      :'color-mix(in srgb,'+lbTblAcc()+' '+f.n+'%,transparent)';
  }
  function lbTblFillHex(f){
    if(!f) return '';
    return tblMix(f.k==='ink'?'#000000':lbTblAcc(),'#ffffff',f.n/100);
  }
  /* the words over a solid fill: dark or white, the one that reads */
  function lbTblInk(hex){
    return tblContrast(hex,'#ffffff')>tblContrast(hex,'#1b2733')?'#ffffff':'#1b2733';
  }
  /* one cell's fill: its own, the header's, its band's */
  function lbTblCellFill(G,L,heads,q){
    var sh=q.el?paraSh(q.el.getAttribute('data-sh')):'';
    if(sh){
      var hex=tblHex(tokVal(sh))||'#ffffff';
      return {css:hex,hex:hex,ink:lbTblInk(hex),own:1};
    }
    if(q.r<heads){
      if(!L.hd) return null;
      var solid=L.hd.n>=100;
      return {css:lbTblFillCss(L.hd),hex:lbTblFillHex(L.hd),
        ink:solid?lbTblInk(lbTblFillHex(L.hd)):''};
    }
    if(L.ts.band&&(q.r-heads)%2===0)
      return {css:lbTblFillCss(L.bd),hex:lbTblFillHex(L.bd),ink:''};
    return null;
  }
  /* the four edges of a drawn cell, each from the cells either side of it,
     the table's own borders and its look */
  function lbTblEdges(G,L,heads,q,bd){
    function side(nb,mine,theirs,outer,inner,under){
      var a=bd(q)[mine],b=nb?bd(nb)[theirs]:null;
      if(a&&b) return b[0]>a[0]?b:a;
      if(a||b) return a||b;
      return nb?(under?L.u:inner):outer;
    }
    var up=q.r>0?G.at[q.r-1][q.c]:null,dn=G.at[q.r+q.rs]?G.at[q.r+q.rs][q.c]:null,
      lf=q.c>0?G.at[q.r][q.c-1]:null,rt=G.at[q.r][q.c+q.cs]||null;
    return {t:side(up,'t','b',L.t,L.h,q.r===heads),
      b:side(dn,'b','t',L.b,L.h,q.r+q.rs===heads),
      l:side(lf,'l','r',L.l,L.v),r:side(rt,'r','l',L.r,L.v)};
  }
  function lbTblBdOf(q){
    return q._bd||(q._bd=q.el?lbTblBd(q.el.getAttribute('data-bd')):{});
  }
  /* what a table says, in a word: the same, and it is dressed already */
  function lbTblSig(rows){
    var s=lbTblAcc();
    rows.forEach(function(p){
      s+='|'+(p.getAttribute('data-ts')||'')+','+(p.getAttribute('data-tb')||'')
        +','+(p.getAttribute('data-th')||'');
      lbTblCells(p).forEach(function(c){
        s+=';';
        ['data-gc','data-gr','data-cv','data-sh','data-bd'].forEach(function(a){
          var v=c.getAttribute(a);if(v) s+=a+v;});
      });
    });
    return s;
  }
  var LB_TD_CSS=['--tdw','--tdi','--tdc','--tdbg','--tdfx','--tdink','--tdfw',
    'grid-column'];
  function lbTblDressOne(rows,ink){
    var G=lbTblGrid(rows),heads=lbTblHeads(rows),L=lbTblLookOf(rows[0]),
      merged=rows.some(function(p){
        return !!p.querySelector('span[data-gc],span[data-gr]');}),
      dflt=!rows[0].hasAttribute('data-ts')&&!rows[0].hasAttribute('data-tb');
    function px(e){return e[0]<0?'.06em':e[0]+'pt';}
    function half(e){return e[0]<0?'-.03em':(-e[0]/2)+'pt';}
    rows.forEach(function(p,r){
      /* its rows stay together (57h2): a header with the row under it, the
         rows of a cell merged down */
      p.__tj=r<heads&&heads<G.nr&&r<G.nr-1;
      for(var c=0;c<G.n;c++){
        var el=G.cells[r][c],q=G.at[r][c],st={};
        if(!el||!q) continue;
        if(r<G.nr-1&&G.at[r+1][c]===q) p.__tj=true;
        el.__jvd=1;
        if(q.c===c){
          var F=lbTblCellFill(G,L,heads,q),own=!!(q.el&&q.el.hasAttribute('data-bd')),
            E=lbTblEdges(G,L,heads,q,lbTblBdOf),four=[E.t,E.r,E.b,E.l];
          if(!dflt||own||four.some(function(e){return e[0]>=0;})){
            st['--tdw']=four.map(px).join(' ');
            st['--tdi']=four.map(half).join(' ');
          }
          if(four.some(function(e){return !!e[1];})||(F&&F.ink))
            st['--tdc']=four.map(function(e){
              return e[1]?(tblHex(tokVal(e[1]))||'currentColor')
                :(F&&F.ink?ink():'currentColor');}).join(' ');
          if(F){st['--tdbg']=F.css;if(F.css===F.hex) st['--tdfx']=F.css;}
          else if(q.r<heads) st['--tdbg']='none';
          if(dflt&&F&&!F.own&&q.r<heads) delete st['--tdbg'];
          if(F&&F.ink) st['--tdink']=F.ink;
          if(L.ts.first&&q.c===0) st['--tdfw']='700';
          if(merged) st['grid-column']=(c+1)+' / span '+q.cs;
        }
        LB_TD_CSS.forEach(function(k){
          var v=st[k]||'';
          if(el.style.getPropertyValue(k)!==v){
            if(v) el.style.setProperty(k,v); else el.style.removeProperty(k);}
        });
        if(!el.getAttribute('style')&&el.hasAttribute('style'))
          el.removeAttribute('style');
      }
    });
  }
  /* Drawn, for a column (`again`: whatever it was dressed as before) */
  function lbTblDress(tx,again){
    if(!tx||!tx.querySelector('p[data-tbl]')) return;
    var jobs=lbTblRuns(tx).filter(function(rows){
      var sig=lbTblSig(rows),was=rows[0].__tsig;
      rows[0].__tsig=sig;
      return again||was!==sig||!rows.every(function(p){
        return p.__tj!=null&&lbTblCells(p).every(function(c){return c.__jvd;});});
    });
    if(!jobs.length) return;
    var col='';
    function ink(){
      if(!col) col=getComputedStyle(tx).color||'#1b2733';
      return col;
    }
    refQuiet(tx,function(){jobs.forEach(function(rows){lbTblDressOne(rows,ink);});});
  }
  /* ---- A cell merged down: as tall as its rows (a column laid out, so it
     can be measured; nothing is done when nothing in the table changed) */
  function lbTblTall(tx,c){
    if(!tx.querySelector('span[data-gr]')) return false;
    var did=false,k=(c&&c.k)||1;
    if(!tx.getBoundingClientRect().width) return false;
    lbTblRuns(tx).forEach(function(rows){
      if(!rows.some(function(p){return !!p.querySelector('span[data-gr]');})) return;
      function sig(){return (c?c.bw+'|'+c.font:'')+rows.map(function(p){
        return p.innerHTML;}).join('|');}
      if(rows[0].__tall===sig()) return;
      did=true;
      refQuiet(tx,function(){
        var G=lbTblGrid(rows),anch=[],H,i;
        G.cells.forEach(function(cs){cs.forEach(function(el){
          ['--tdh','--tdmh','--tdvis','--tdpos'].forEach(function(p){
            el.style.removeProperty(p);});});});
        G.at.forEach(function(row,r){row.forEach(function(q,c2){
          if(q.r===r&&q.c===c2&&q.rs>1&&q.el) anch.push(q);});});
        H=rows.map(function(p){return p.getBoundingClientRect().height/k;});
        anch.forEach(function(q){q.need=q.el.getBoundingClientRect().height/k;});
        anch.sort(function(a,b){return a.rs-b.rs;}).forEach(function(q){
          var sum=0;
          for(i=q.r;i<q.r+q.rs;i++) sum+=H[i];
          if(q.need<=sum+0.2) return;
          /* its last row takes what is wanting */
          var lr=q.r+q.rs-1;
          H[lr]+=q.need-sum;
          (G.cells[lr].filter(function(el){
            return el.getAttribute('data-cv')!=='1'&&!el.hasAttribute('data-gr');})[0]
            ||q.el).style.setProperty('--tdmh',H[lr].toFixed(2)+'px');
        });
        anch.forEach(function(q){
          q.h=0;
          for(i=q.r;i<q.r+q.rs;i++) q.h+=H[i];
          q.el.style.setProperty('--tdh',q.h.toFixed(2)+'px');
        });
      });
      rows[0].__tall=sig();
    });
    return did;
  }
  /* ...and where its rows are on more than one page (a page cannot hold
     them all), as tall as its rows on the first, and an empty cell over the
     ones on each page after it */
  function lbTblSeg(tx,c){
    if(!c||!tx.querySelector('span[data-gr]')) return;
    var T=tx.getBoundingClientRect(),k=c.k||1;
    if(!T.width) return;
    lbTblRuns(tx).forEach(function(rows){
      var G=null,H=[],pg=rows.map(function(p){
        var r=p.getBoundingClientRect();
        H.push(r.height/k);
        return Math.floor(((r.top+r.bottom)/2-T.top)/k/c.pitch);});
      if(pg[0]===pg[pg.length-1]&&!rows[0].__tseg) return;
      refQuiet(tx,function(){
        G=lbTblGrid(rows);rows[0].__tseg=0;
        G.at.forEach(function(row,r){row.forEach(function(q,c2){
          if(q.r!==r||q.c!==c2||q.rs<2||!q.el) return;
          var i=q.r,seg=[];
          for(;i<q.r+q.rs;i++){
            var h=H[i],s=seg[seg.length-1];
            if(s&&s.pg===pg[i]) s.h+=h;
            else seg.push({pg:pg[i],h:h,i:i});
          }
          if(seg.length>1) rows[0].__tseg=1;
          q.el.style.setProperty('--tdh',seg[0].h.toFixed(2)+'px');
          for(i=q.r+1;i<q.r+q.rs;i++){
            var el=G.cells[i][q.c],s2=seg.filter(function(x){return x.i===i;})[0];
            if(!el) continue;
            if(s2){
              el.style.setProperty('--tdvis','visible');
              el.style.setProperty('--tdpos','absolute');
              el.style.setProperty('--tdh',s2.h.toFixed(2)+'px');
            } else ['--tdvis','--tdpos','--tdh'].forEach(function(p){
              el.style.removeProperty(p);});
          }
        });});
      });
      /* (what is drawn is no change of its own) */
      if(rows[0].__tall!=null) rows[0].__tall=(c?c.bw+'|'+c.font:'')
        +rows.map(function(p){return p.innerHTML;}).join('|');
    });
  }
  /* ---- The header row, again on every page ---------------------------- */
  /* of a column as it is laid out (lbBrkRead): each paragraph's table, the
     rows its header has and how tall they are */
  function lbThMap(M,bh){
    var P=M.P,out=null,i=0,j,k;
    while(i<P.length){
      if(!P[i].tb){i++;continue;}
      for(j=i;j+1<P.length&&P[j+1].tb===P[i].tb;) j++;
      var hn=0,h=0;
      /* rows joined by a merged cell that no page could hold are not kept
         together: they begin where they are */
      for(var a=i;a<=j;a=b+1){
        var b=a,sum=M.U[P[a].u].b-M.U[P[a].u].t;
        while(b<j&&P[b].el.__tj===true){
          b++;sum+=M.U[P[b].u].b-M.U[P[b].u].t;}
        if(sum>bh) for(k=a;k<b;k++)
          if(P[k].el.getAttribute('data-kn')!=='1') P[k].kn=false;
      }
      while(i+hn<=j&&P[i+hn].el.getAttribute('data-th')==='1') hn++;
      if(hn&&hn<=j-i&&!lbTblTs(P[i].el).once){
        for(k=i;k<i+hn;k++) h+=M.U[P[k].u].b-M.U[P[k].u].t;
        out=out||{};
        for(k=i+hn;k<=j;k++) out[k]={id:P[i].tb,h:Math.round(h*100)/100,first:i,hn:hn};
      }
      i=j+1;
    }
    return out;
  }
  /* the header a page wants that starts with line `s`, or null: not one
     that would leave no room for the row under it */
  function lbThWant(M,T,s,bh){
    var x=T&&M.U[s],t=x&&T[x.i];
    if(!t||t.h>bh*0.45||t.h+(x.b-x.t)>bh) return null;
    /* (the row under the header, with the header on the page before it,
       is a header kept with its row that could not be) */
    return {h:t.h,id:t.id};
  }
  function lbThPaint(d2){
    var c=d2&&d2._lb,wrap=d2&&d2.firstElementChild,
      tx=wrap&&wrap.querySelector('.lb-tx');
    if(!c||!tx) return;
    var on=(c.forced||[]).filter(function(f){
      return f.th!=null&&f.p<c.n+LB_EXTRA&&(c.live||f.p===c.at);});
    var by={},sig=String(c.pitch);
    on.forEach(function(f){
      if(!by[f.id]){
        by[f.id]=$$('p[data-tbl="'+f.id+'"][data-th="1"]',tx);
        sig+='|'+f.id+by[f.id].map(function(p){return p.outerHTML;}).join('');
      }
      sig+='|'+f.p+':'+f.id;
    });
    if(wrap._ths===sig) return;
    wrap._ths=sig;
    $$('.lb-ths',wrap).forEach(function(n){n.remove();});
    var sups=on.length?$$('sup[data-fn]',tx):[];
    on.forEach(function(f){
      if(!by[f.id].length) return;
      var host=document.createElement('div');
      host.className='lb-ths';host.setAttribute('aria-hidden','true');
      host.style.top=(f.p*c.pitch).toFixed(2)+'px';
      by[f.id].forEach(function(p){
        var q=p.cloneNode(true),from=$$('sup[data-fn]',p);
        q.classList.remove('tbl-first');
        /* a note's number is counted by its mark, and this is its copy */
        $$('sup[data-fn]',q).forEach(function(s,i){
          s.textContent=String((c.fn0||0)+sups.indexOf(from[i])+1);
          s.removeAttribute('data-fn');s.className='lb-thfn';});
        $$('[id]',q).forEach(function(n){n.removeAttribute('id');});
        host.appendChild(q);
      });
      wrap.appendChild(host);
    });
  }
  /* ---- Which cells ----------------------------------------------------------- */
  function lbTblCellAt(tx,n,off){
    if(n&&n.nodeType===1&&n.hasAttribute&&n.hasAttribute('data-tbl')){
      var kid=n.childNodes[Math.min(off,n.childNodes.length-1)];
      if(kid&&kid.nodeType===1&&kid.getAttribute('data-td')==='1') return kid;
    }
    var el=n&&(n.nodeType===1?n:n.parentNode),
      cell=el&&el.closest?el.closest('span[data-td]'):null;
    return cell&&tx.contains(cell)?cell:null;
  }
  /* the rectangle of cells the selection is in: {tx, rows, G, r0, c0, r1,
     c1, one}, whole merged cells, or null outside a table */
  function lbTblPick(){
    var tx=lbEditor(),s=window.getSelection();
    if(!tx||!s||!s.rangeCount) return null;
    var r=s.getRangeAt(0),a=lbTblCellAt(tx,r.startContainer,r.startOffset),
      b=r.collapsed?a:lbTblCellAt(tx,r.endContainer,r.endOffset);
    if(!a||!b) return null;
    var pa=a.parentNode,pb=b.parentNode;
    if(pa.getAttribute('data-tbl')!==pb.getAttribute('data-tbl')) return null;
    var rows=lbTblRows(pa),ra=rows.indexOf(pa),rb=rows.indexOf(pb);
    if(ra<0||rb<0) return null;
    var G=lbTblGrid(rows),ca=G.cells[ra].indexOf(a),cb=G.cells[rb].indexOf(b);
    /* a drag (or three clicks) that ends at the very start of a cell does
       not take it */
    if(a!==b&&!r.collapsed){
      var pre=document.createRange();pre.selectNodeContents(b);
      pre.setEnd(r.endContainer,r.endOffset);
      if(!pre.toString().replace(/​/g,'')&&!lbTblEmpty(b)){
        if(cb>0) cb--; else if(rb>ra){rb--;cb=G.n-1;}
        if(rb===ra&&cb<ca) cb=ca;
      }
    }
    return lbTblRect(tx,G,ra,ca,rb,cb);
  }
  function lbTblRect(tx,G,ra,ca,rb,cb){
    var r0=Math.min(ra,rb),r1=Math.max(ra,rb),c0=Math.min(ca,cb),c1=Math.max(ca,cb);
    for(var go=true;go;){
      go=false;
      for(var r=r0;r<=r1;r++) for(var c=c0;c<=c1;c++){
        var q=G.at[r]&&G.at[r][c];
        if(!q) continue;
        if(q.r<r0){r0=q.r;go=true;}
        if(q.c<c0){c0=q.c;go=true;}
        if(q.r+q.rs-1>r1){r1=q.r+q.rs-1;go=true;}
        if(q.c+q.cs-1>c1){c1=q.c+q.cs-1;go=true;}
      }
    }
    var q0=G.at[r0][c0];
    return {tx:tx,rows:G.rows,G:G,r0:r0,c0:c0,r1:r1,c1:c1,
      one:!!q0&&q0.r===r0&&q0.c===c0&&q0.r+q0.rs-1===r1&&q0.c+q0.cs-1===c1};
  }
  /* the drawn cells of a rectangle, in reading order */
  function lbTblIn(K){
    var out=[];
    for(var r=K.r0;r<=K.r1;r++) for(var c=K.c0;c<=K.c1;c++){
      var q=K.G.at[r][c];
      if(q&&q.el&&q.r===r&&q.c===c) out.push(q);
    }
    return out;
  }
  /* a menu that takes the caret (a colour typed) is about the cells that
     were highlighted as it opened */
  function lbTblKeep(K){
    if(!K) return null;
    var ps=paraEls(K.tx);
    return {at:ps.indexOf(K.rows[0]),r0:K.r0,c0:K.c0,r1:K.r1,c1:K.c1};
  }
  function lbTblBack(m){
    var K=lbTblPick();
    if(K||!m||m.at<0) return K;
    var tx=lbEnsureEditor(),p=tx&&paraEls(tx)[m.at];
    if(!p||!p.hasAttribute('data-tbl')) return null;
    var G=lbTblGrid(lbTblRows(p));
    if(m.r1>=G.nr||m.c1>=G.n) return null;
    K=lbTblRect(tx,G,m.r0,m.c0,m.r1,m.c1);
    var q=G.at[K.r0][K.c0];
    if(q&&q.el) lbTblCaretIn(q.el);
    return K;
  }
  /* the cells noted by lbTblKeep highlighted again, or the caret in the one
     cell. A place kept as so many letters into the row does not tell its
     empty cells apart (32 fontRunKeep). */
  function lbTblPickBack(m){
    var tx=lbEditor(),p=tx&&m&&m.at>=0?paraEls(tx)[m.at]:null;
    if(!p||!p.hasAttribute('data-tbl')) return;
    if(JSON.stringify(lbTblKeep(lbTblPick()))===JSON.stringify(m)) return;
    var G=lbTblGrid(lbTblRows(p));
    if(m.r1>=G.nr||m.c1>=G.n) return;
    var a=G.at[m.r0][m.c0],b=G.at[m.r1][m.c1];
    if(!a||!b) return;
    if(a.el===b.el){lbTblCaretIn(a.el);return;}
    var r=document.createRange(),s=window.getSelection();
    r.setStart(a.el,0);r.setEnd(b.el,b.el.childNodes.length);
    s.removeAllRanges();s.addRange(r);
  }
  /* ---- What is done to them ------------------------------------------- */
  /* one step of Ctrl+Z; the caret kept where it can be */
  function lbTblDo(K,fn,land){
    var tx=K.tx,sv=edSel(tx);
    edOp(tx,function(){fn();lbTblNorm(tx);});
    if(land&&land.isConnected) lbTblCaretIn(land);
    /* (put back, it would take the focus from a slider being dragged) */
    else if(!lbHeld(tx)&&sv&&sv.sc.isConnected&&sv.ec.isConnected)
      edSelPut(sv);
    lbTblDone(tx);
  }
  function lbTblClear(K){
    var cells=lbTblIn(K);
    lbTblDo(K,function(){
      cells.forEach(function(q){
        if(lbTblEmpty(q.el)&&q.el.childNodes.length===1
           &&q.el.firstChild.nodeName==='BR') return;
        while(q.el.firstChild) q.el.removeChild(q.el.firstChild);
        q.el.appendChild(document.createElement('br'));
      });
    },cells.length?cells[0].el:null);
  }
  function lbTblMerge(){
    var K=lbTblPick();
    if(!K) return;
    if(K.one){
      toast('Highlight the cells to merge first: drag from one cell to another',5000);
      return;
    }
    var cells=lbTblIn(K),a=cells[0].el;
    lbTblDo(K,function(){
      cells.slice(1).forEach(function(q){
        lbTblJoin(a,q.el);
        q.el.removeAttribute('data-gc');q.el.removeAttribute('data-gr');
      });
      lbTblSpan(a,'data-gc',K.c1-K.c0+1);
      lbTblSpan(a,'data-gr',K.r1-K.r0+1);
    },a);
  }
  /* SPLIT: 'un' a merged cell into the cells it was made of, 'cols' or
     'rows' a cell into two beside or over each other */
  function lbTblSplit(how){
    var K=lbTblPick();
    if(!K) return;
    var cells=lbTblIn(K);
    if(how==='un'){
      var m=cells.filter(function(q){return q.rs>1||q.cs>1;});
      if(!m.length){toast('That cell is not merged',4000);return;}
      lbTblDo(K,function(){
        m.forEach(function(q){
          q.el.removeAttribute('data-gc');q.el.removeAttribute('data-gr');
          /* the cells it lay over look as it does */
          for(var r=q.r;r<q.r+q.rs;r++) for(var c=q.c;c<q.c+q.cs;c++){
            var el=K.G.cells[r][c];
            if(el===q.el||!el) continue;
            el.removeAttribute('data-cv');lbTblLookTo(q.el,el);
          }
        });
      },m[0].el);
      return;
    }
    if(!K.one){toast('Put the caret in the one cell to split',4000);return;}
    var q=cells[0],G=K.G,cols=how==='cols';
    if(cols&&q.cs===1&&G.n>=16){toast('A table has 16 columns at most',4000);return;}
    lbTblDo(K,function(){
      var half,to,r,c,seen=[q];
      if(cols&&q.cs>1){
        half=Math.ceil(q.cs/2);to=G.cells[q.r][q.c+half];
        lbTblSpan(q.el,'data-gc',half);lbTblSpan(to,'data-gc',q.cs-half);
        lbTblSpan(to,'data-gr',q.rs);to.removeAttribute('data-cv');
        lbTblLookTo(q.el,to);return;
      }
      if(!cols&&q.rs>1){
        half=Math.ceil(q.rs/2);to=G.cells[q.r+half][q.c];
        lbTblSpan(q.el,'data-gr',half);lbTblSpan(to,'data-gr',q.rs-half);
        lbTblSpan(to,'data-gc',q.cs);to.removeAttribute('data-cv');
        lbTblLookTo(q.el,to);return;
      }
      if(cols){
        /* a column more, and every other row's cell goes on over it */
        G.rows.forEach(function(p,r2){
          var mine=G.at[r2][q.c],nc=lbTblCellNew();
          if(mine===q){
            if(r2===q.r){lbTblLookTo(q.el,nc);lbTblSpan(nc,'data-gr',q.rs);}
          } else if(seen.indexOf(mine)<0){
            seen.push(mine);lbTblSpan(mine.el,'data-gc',mine.cs+1);
          }
          p.insertBefore(nc,G.cells[r2][q.c+1]||null);
          var cw=lbTblCw(p)||G.cells[r2].map(function(){return 1;}),
            w=Math.max(0.05,Math.round(cw[q.c]/2*100)/100);
          cw.splice(q.c,1,w,w);
          p.setAttribute('data-cw',cw.join(','));
        });
        return;
      }
      var src=G.rows[q.r],np=src.cloneNode(false);
      for(c=0;c<G.n;c++){
        var cell=lbTblCellNew(),o=G.at[q.r][c];
        if(o===q){
          if(c===q.c){lbTblLookTo(q.el,cell);lbTblSpan(cell,'data-gc',q.cs);}
        } else if(seen.indexOf(o)<0){
          seen.push(o);lbTblSpan(o.el,'data-gr',o.rs+1);
        }
        np.appendChild(cell);
      }
      np.removeAttribute('data-pb');
      src.parentNode.insertBefore(np,src.nextSibling);
    },q.el);
  }
  function lbTblAlign(v,K){
    K=K||lbTblPick();
    if(!K) return false;
    lbTblDo(K,function(){
      lbTblIn(K).forEach(function(q){
        var row=q.el.parentNode.getAttribute('data-al')||'l';
        if(v===row) q.el.removeAttribute('data-ca');
        else q.el.setAttribute('data-ca',v);
        /* the cell's paragraphs with it */
        lbTpOf(q.el).forEach(function(tp){tp.removeAttribute('data-al');});
      });
    });
    return true;
  }
  function lbTblVAlign(v,K){
    K=K||lbTblPick();
    if(!K) return;
    lbTblDo(K,function(){
      lbTblIn(K).forEach(function(q){
        if(v==='t') q.el.removeAttribute('data-va');
        else q.el.setAttribute('data-va',v);});
    });
  }
  /* Header row, Repeat header, Banded rows, First column, Tight rows */
  function lbTblSwitch(op,K){
    K=K||lbTblPick();
    if(!K) return;
    var ts=lbTblTs(K.rows[0]),heads=lbTblHeads(K.rows);
    lbTblDo(K,function(){
      if(op==='head'){
        /* every row highlighted from the first is the header */
        var n=heads?0:(K.r0===0&&!K.one&&K.r1<K.rows.length-1?K.r1+1:1);
        K.rows.forEach(function(p,r){
          if(r<n) p.setAttribute('data-th','1'); else p.removeAttribute('data-th');});
        return;
      }
      var key=op==='repeat'?'once':op;
      if(ts[key]) delete ts[key]; else ts[key]=1;
      lbTblTsPut(K.rows,ts);
    });
  }
  function lbTblTsPut(rows,ts){
    var v=lbTblTsStr(ts);
    rows.forEach(function(p){
      if(v) p.setAttribute('data-ts',v); else p.removeAttribute('data-ts');});
  }
  /* A LOOK off the gallery: the table's, its own borders with it; a cell's
     shading and borders stay its own */
  function lbTblLookSet(K,id,band){
    var ts=lbTblTs(K.rows[0]);
    ts.id=id;
    if(band) ts.band=1; else delete ts.band;
    lbTblDo(K,function(){
      lbTblTsPut(K.rows,ts);
      K.rows.forEach(function(p){p.removeAttribute('data-tb');});
    });
  }
  function lbTblShade(K,v,whole){
    v=paraSh(v);
    var cells=lbTblIn(whole?lbTblRect(K.tx,K.G,0,0,K.G.nr-1,K.G.n-1):K);
    lbTblDo(K,function(){
      cells.forEach(function(q){
        if(v) q.el.setAttribute('data-sh',v); else q.el.removeAttribute('data-sh');});
    });
  }
  /* Borders. On the whole table they are the table's (a row or column put
     in later has them); on some cells, those cells' -- both cells either
     side of an edge say the same of it. */
  var LB_TBL_EDGES={none:'trblhvu',all:'trblhvu',out:'trbl',ins:'hvu',under:'u',
    top:'t',bot:'b',left:'l',right:'r',across:'hu',down:'v'};
  function lbTblBorders(K,op,wt,col,whole){
    var e=[op==='none'?0:wt,op==='none'?'':(col||'')],ks=LB_TBL_EDGES[op]||'';
    var G=K.G,set=lbTblBdPut;
    lbTblDo(K,function(){
      var R=whole?lbTblRect(K.tx,G,0,0,G.nr-1,G.n-1):K,heads=lbTblHeads(K.rows);
      if(whole){
        /* what cells said of these edges gives way to the table */
        lbTblIn(R).forEach(function(q){
          var up=q.r===0,dn=q.r+q.rs===G.nr,lf=q.c===0,rt=q.c+q.cs===G.n;
          function off(k,edge){if(ks.indexOf(edge)>=0) set(q,k,null);}
          off('t',up?'t':q.r===heads?'u':'h');off('b',dn?'b':q.r+q.rs===heads?'u':'h');
          off('l',lf?'l':'v');off('r',rt?'r':'v');
        });
        var t=lbTblBd(K.rows[0].getAttribute('data-tb'));
        ks.split('').forEach(function(k){t[k]=e;});
        var s=lbTblBdStr(t);
        K.rows.forEach(function(p){
          if(s) p.setAttribute('data-tb',s); else p.removeAttribute('data-tb');});
        return;
      }
      lbTblIn(R).forEach(function(q){
        [['t',q.r===R.r0,'t','h',-1,0,'b'],['b',q.r+q.rs-1===R.r1,'b','h',1,0,'t'],
         ['l',q.c===R.c0,'l','v',0,-1,'r'],['r',q.c+q.cs-1===R.c1,'r','v',0,1,'l']]
          .forEach(function(d){
            var want=d[1]?d[2]:d[3];
            /* the line under the header, when the header is all there is */
            if(d[0]==='b'&&q.r+q.rs===heads&&ks==='u') want='u';
            if(ks.indexOf(want)<0) return;
            set(q,d[0],e);
            var r2=d[4]<0?q.r-1:d[4]>0?q.r+q.rs:q.r,
              c2=d[5]<0?q.c-1:d[5]>0?q.c+q.cs:q.c,nb=G.at[r2]&&G.at[r2][c2];
            if(nb&&nb.el) set(nb,d[6],e);
          });
      });
    });
  }
  /* an edge of a cell's own, or none said (null) */
  function lbTblBdPut(q,k,v){
    var o=lbTblBd(q.el.getAttribute('data-bd'));
    if(v) o[k]=v; else delete o[k];
    var s=lbTblBdStr(o);
    if(s) q.el.setAttribute('data-bd',s); else q.el.removeAttribute('data-bd');
  }
  /* the lines drawn round and between some cells, each made what to([its
     weight, its colour]) says; those not drawn stay so */
  function lbTblBordersAs(K,to){
    var G=K.G,L=lbTblLookOf(K.rows[0]),heads=lbTblHeads(K.rows),
      cells=lbTblIn(K).map(function(q){
        return {q:q,E:lbTblEdges(G,L,heads,q,lbTblBdOf)};});
    lbTblDo(K,function(){
      cells.forEach(function(x){
        var q=x.q;
        [['t',q.r-1,q.c,'b'],['b',q.r+q.rs,q.c,'t'],['l',q.r,q.c-1,'r'],
          ['r',q.r,q.c+q.cs,'l']].forEach(function(d){
          var e=x.E[d[0]],nb=G.at[d[1]]&&G.at[d[1]][d[2]];
          if(!e[0]) return;
          lbTblBdPut(q,d[0],to(e));
          if(nb&&nb.el) lbTblBdPut(nb,d[3],to(e));
        });
      });
    });
  }
  /* ---- Sorting: every row under the header, by a column, numbers as
     numbers, empty cells last; the header left where it is */
  function lbTblNum(t){
    t=String(t||'').replace(/[−–]/g,'-').replace(/[\s  ​]/g,'');
    var m=/^[^\w.+\-]{0,2}([+\-]?(?:\d{1,3}(?:,\d{3})+|\d+)?(?:\.\d+)?)(?:[eE]([+\-]?\d+))?(.*)$/.exec(t);
    if(!m||!/\d/.test(m[1])||/\d/.test(m[3])) return null;
    return parseFloat(m[1].replace(/,/g,'')+(m[2]?'e'+m[2]:''));
  }
  function lbTblSort(down){
    var K=lbTblPick();
    if(!K) return;
    var G=K.G,heads=lbTblHeads(K.rows),foot=0,c=K.c0,held=false,r;
    /* rows of totals at the foot stay there, as the header stays at the
       top (57n7) */
    while(K.rows.length-foot>heads
      &&K.rows[K.rows.length-1-foot].querySelector('span[data-sum]')) foot++;
    var body=K.rows.slice(heads,K.rows.length-foot);
    for(r=heads;r<G.nr-foot;r++) G.at[r].forEach(function(q){if(q.rs>1) held=true;});
    if(held){
      toast('Split the cells merged down first: rows are sorted whole',5000);return;}
    if(body.length<2){toast('There is only one row to sort',4000);return;}
    var keys=body.map(function(p,i){
      var q=G.at[heads+i][c],t=q&&q.el?paraPlain(q.el.innerHTML):'';
      t=t.replace(/​/g,'').replace(/\s+/g,' ').trim();
      return {p:p,i:i,t:t,n:lbTblNum(t)};
    });
    var nums=keys.every(function(k){return !k.t||k.n!=null;});
    var co=(window.Intl&&Intl.Collator)?new Intl.Collator(undefined,{numeric:true,
      sensitivity:'base'}):null;
    keys.sort(function(a,b){
      if(!a.t||!b.t) return (a.t?0:1)-(b.t?0:1)||a.i-b.i;
      var v=nums?a.n-b.n:(co?co.compare(a.t,b.t):(a.t<b.t?-1:a.t>b.t?1:0));
      return (down?-v:v)||a.i-b.i;
    });
    if(keys.every(function(k,i){return k.i===i;})){
      toast('The rows are in that order already',4000);return;}
    /* the caret stays where it was in its cell; several cells
       highlighted leave it in the first */
    var land=K.one?null:G.at[K.r0][K.c0].el;
    lbTblDo(K,function(){
      var end=body[body.length-1].nextSibling,host=body[0].parentNode;
      /* a page break before a row is the place's, not the row's */
      var pb=body.map(function(p){return p.getAttribute('data-pb')==='1';});
      keys.forEach(function(k,i){
        host.insertBefore(k.p,end);
        if(pb[i]) k.p.setAttribute('data-pb','1'); else k.p.removeAttribute('data-pb');
      });
    },land);
    toast('Sorted by this column, '+(nums
      ?(down?'largest to smallest':'smallest to largest')
      :(down?'Z to A':'A to Z')),4000);
  }
  /* ---- The doors -------------------------------------------------------------- */
  /* what a menu is about, in words */
  function lbTblSay(K,whole){
    if(whole) return 'the whole table';
    var n=lbTblIn(K).length;
    return n===1?'this cell':'the '+n+' highlighted cells';
  }
  function lbTblMenuNew(cls,title){
    var m=document.createElement('div');
    m.className='sh-menu tbl-menu '+cls;
    /* the caret and the highlighted cells stay as they are */
    m.addEventListener('mousedown',function(e){
      if(!(e.target.closest&&e.target.closest('input,select'))) e.preventDefault();});
    m.addEventListener('keydown',function(e){
      if(e.key!=='Escape') keysHeld(e);});
    if(title) menuHead(m,title);
    return m;
  }
  /* two choices: these cells, or the whole table */
  function lbTblScope(m,K,st,fn){
    var r=document.createElement('div');r.className='lb-tblscope';
    [[0,lbTblSay(K,false)],[1,'the whole table']].forEach(function(o){
      var b=document.createElement('button');b.type='button';b.className='dbtn';
      b.textContent=o[1].charAt(0).toUpperCase()+o[1].slice(1);
      b.setAttribute('aria-pressed',String(st.whole===!!o[0]));
      b.addEventListener('click',function(e){
        e.stopPropagation();st.whole=!!o[0];
        $$('button',r).forEach(function(x,i){
          x.setAttribute('aria-pressed',String(st.whole===!!i));});
        if(fn) fn();
      });
      r.appendChild(b);
    });
    m.appendChild(r);
  }
  function lbTblSwatches(m,list,fn){
    var sw=document.createElement('div');sw.className='tbl-swatches';
    list.forEach(function(c){
      var b=document.createElement('button');b.type='button';b.className='tbl-sw';
      b.style.background=tokVal(c);b.title=colorLabel(c);b.dataset.c=c;
      b.setAttribute('aria-label',colorLabel(c));
      b.addEventListener('click',function(e){e.stopPropagation();fn(c);});
      sw.appendChild(b);
    });
    m.appendChild(sw);
    return sw;
  }
  /* any other colour, with what the menu is about kept */
  function lbTblAnyColour(foot,fn){
    var any=document.createElement('input'),al=document.createElement('label');
    any.type='color';any.className='tbl-any';any.value='#39a9c0';
    any.title='Any other colour';
    any.addEventListener('change',function(){fn(any.value);});
    al.className='tbl-anylab';al.appendChild(any);
    al.appendChild(document.createTextNode(' Other colour'));
    foot.appendChild(al);
  }
  /* a menu under its button, or where the pointer is (the right-click's) */
  function lbTblOpenMenu(at,m){
    if(at&&at.getBoundingClientRect) overlayMount(at,m);
    else floatAt(m,at);
  }
  function lbTblShut(m){
    if(overlayStack.some(function(o){return o.menu===m;})) overlayDrop(m);
    else if(m.parentNode){
      m.remove();
    }
  }
  function lbTblShadeMenu(at){
    var K=lbTblPick();
    if(!K) return;
    var keep=lbTblKeep(K),st={whole:false};
    var m=lbTblMenuNew('tbl-fill-menu','shading');
    lbTblScope(m,K,st);
    function put(v){
      lbTblShut(m);
      var k=lbTblBack(keep);
      if(!k) return;
      lbTblShade(k,v,st.whole);
      if(v&&v.charAt(0)!=='@') pushRecentColor(v);
    }
    lbTblSwatches(m,LB_TBL_SH.concat(TBL_FILLS).concat(recentColors().filter(function(c){
      return paraSh(c)&&LB_TBL_SH.indexOf(c)<0&&TBL_FILLS.indexOf(c)<0;}).slice(0,7)),put);
    var foot=document.createElement('div');foot.className='tbl-fill-foot';
    var none=document.createElement('button');
    none.type='button';none.className='dbtn';none.textContent='No shading';
    none.addEventListener('click',function(e){e.stopPropagation();put('');});
    foot.appendChild(none);lbTblAnyColour(foot,put);
    m.appendChild(foot);
    lbTblOpenMenu(at,m);
  }
  /* two rows and two columns, the edges a choice draws in full */
  function lbTblBdPic(op){
    var on=op==='none'?'':LB_TBL_EDGES[op];
    function ln(x1,y1,x2,y2,k){
      var t=on.indexOf(k)>=0;
      return '<path d="M'+x1+' '+y1+'L'+x2+' '+y2+'" stroke-width="'+(t?1.7:1)+'"'
        +(t?'':' stroke-dasharray="1 1.6" opacity=".55"')+'/>';
    }
    return '<svg class="bic" viewBox="0 0 16 16" aria-hidden="true" fill="none" '
      +'stroke="currentColor">'+ln(2,2,14,2,'t')+ln(2,14,14,14,'b')+ln(2,2,2,14,'l')
      +ln(14,2,14,14,'r')+ln(8,2,8,14,'v')
      +(op==='under'?ln(2,8,14,8,'u'):ln(2,8,14,8,'h'))+'</svg>';
  }
  var lbTblBdWt=0.5,lbTblBdCol='';
  function lbTblBordersMenu(at){
    var K=lbTblPick();
    if(!K) return;
    var keep=lbTblKeep(K),st={whole:K.one};
    var m=lbTblMenuNew('lb-tblbd','borders');
    lbTblScope(m,K,st);
    var g=document.createElement('div');g.className='lb-tblbd-g';
    [['none','None'],['all','All'],['out','Outside'],['ins','Inside'],
     ['under','Under the header'],['top','Top'],['bot','Bottom'],['left','Left'],
     ['right','Right'],['across','Between rows'],['down','Between columns']]
      .forEach(function(o){
        var b=document.createElement('button');b.type='button';
        b.className='dbtn lb-tblbd-b';b.dataset.bd=o[0];
        b.innerHTML=lbTblBdPic(o[0]);
        b.appendChild(document.createTextNode(' '+o[1]));
        b.addEventListener('click',function(e){
          e.stopPropagation();
          var k=lbTblBack(keep);
          if(k) lbTblBorders(k,o[0],lbTblBdWt,lbTblBdCol,st.whole);
        });
        g.appendChild(b);
      });
    m.appendChild(g);
    menuHead(m,'line thickness');
    var w=document.createElement('div');w.className='lb-tblwt';
    LB_TBL_WTS.forEach(function(v){
      var b=document.createElement('button');b.type='button';b.className='dbtn lb-tblwt-b';
      b.setAttribute('aria-pressed',String(v===lbTblBdWt));
      b.innerHTML='<span style="border-top:'+v+'pt solid currentColor"></span>'
        +String(v)+' pt';
      b.addEventListener('click',function(e){
        e.stopPropagation();lbTblBdWt=v;
        $$('button',w).forEach(function(x,i){
          x.setAttribute('aria-pressed',String(LB_TBL_WTS[i]===v));});
      });
      w.appendChild(b);
    });
    m.appendChild(w);
    menuHead(m,'what colour');
    var foot=document.createElement('div');foot.className='tbl-fill-foot';
    var auto=document.createElement('button');
    auto.type='button';auto.className='dbtn';auto.textContent='The words’ colour';
    function colour(v){
      lbTblBdCol=paraSh(v);
      auto.setAttribute('aria-pressed',String(!lbTblBdCol));
      $$('.tbl-sw',m).forEach(function(x){
        x.classList.toggle('on',x.dataset.c===lbTblBdCol);});
    }
    lbTblSwatches(m,['#000000','#7f7f7f','#bfbfbf'].concat(TBL_FILLS.slice(0,4)),colour);
    auto.addEventListener('click',function(e){e.stopPropagation();colour('');});
    foot.appendChild(auto);lbTblAnyColour(foot,colour);
    m.appendChild(foot);
    colour(lbTblBdCol);
    lbTblOpenMenu(at,m);
  }
  /* the gallery: every look drawn as it is, then where it shows */
  function lbTblCard(id,band,th){
    var h=document.createElement('span');h.className='lb-tblcard-p';
    h.setAttribute('aria-hidden','true');
    for(var r=0;r<4;r++){
      var p=document.createElement('p');p.className='an-p';
      p.setAttribute('data-tbl','card');p.setAttribute('data-cw','1,1,1');
      p.style.gridTemplateColumns='1fr 1fr 1fr';
      if(!r&&th) p.setAttribute('data-th','1');
      var ts=lbTblTsStr({id:id,band:band});
      if(ts) p.setAttribute('data-ts',ts);
      for(var c=0;c<3;c++){
        var s=lbTblCellNew();
        s.innerHTML='<i></i>';
        p.appendChild(s);
      }
      h.appendChild(p);
    }
    lbTblDressOne([].slice.call(h.children),function(){return '#1f2328';});
    return h;
  }
  function lbTblLookMenu(at){
    var K=lbTblPick();
    if(!K) return;
    var keep=lbTblKeep(K),ts=lbTblTs(K.rows[0]),heads=lbTblHeads(K.rows);
    var m=lbTblMenuNew('lb-tbllooks','table style');
    var g=document.createElement('div');g.className='tbl-gal';
    LB_TBL_CARDS.forEach(function(c){
      var b=document.createElement('button');b.type='button';b.className='tbl-card';
      b.title=c[3];b.dataset.look=c[0]+(c[1]?'+':'');
      b.setAttribute('aria-pressed',String(ts.id===c[0]&&!!ts.band===!!c[1]));
      b.appendChild(lbTblCard(c[0],c[1],1));
      var l=document.createElement('span');l.className='tbl-card-l';
      l.textContent=c[2];b.appendChild(l);
      b.addEventListener('click',function(e){
        e.stopPropagation();lbTblShut(m);
        var k=lbTblBack(keep);
        if(k) lbTblLookSet(k,c[0],c[1]);
      });
      g.appendChild(b);
    });
    m.appendChild(g);
    menuHead(m,'where it shows');
    [['head','Header row',heads>0,'The first row is the headings'],
     ['repeat','Repeat the header row on every page',heads>0&&!ts.once,
       ''],
     ['band','Banded rows',!!ts.band,'Shade every other row'],
     ['first','First column',!!ts.first,'The first column bold'],
     ['tight','Tight rows',!!ts.tight,'Take out the room above and below the words']].forEach(function(o){
      var lab=document.createElement('label');lab.className='tbl-opt';
      lab.title=o[3];
      var ck=document.createElement('input');ck.type='checkbox';ck.checked=o[2];
      if(o[0]==='repeat') ck.disabled=!heads;
      ck.addEventListener('change',function(){
        lbTblShut(m);
        if(lbTblBack(keep)) lbTblSwitch(o[0]);
      });
      lab.appendChild(ck);
      var tx=document.createElement('span');tx.innerHTML='<b>'+esc(o[1])+'</b>';
      lab.appendChild(tx);m.appendChild(lab);
    });
    lbTblOpenMenu(at,m);
  }
  function lbTblSplitMenu(at){
    var K=lbTblPick();
    if(!K) return;
    var merged=lbTblIn(K).some(function(q){return q.rs>1||q.cs>1;});
    var m=lbTblMenuNew('lb-tblsplit','split');
    [['un','Into the cells it was merged from',merged],
     ['cols','Into two columns',K.one],['rows','Into two rows',K.one]].forEach(function(o){
      var b=document.createElement('button');b.type='button';
      b.className='dbtn vw-opt';b.textContent=o[1];b.disabled=!o[2];b.dataset.split=o[0];
      b.addEventListener('click',function(e){
        e.stopPropagation();lbTblShut(m);lbTblSplit(o[0]);});
      m.appendChild(b);
    });
    lbTblOpenMenu(at,m);
  }
  /* the right-click menu's rows for a table (57h lbMenu: `sec` and `row`
     are its own) */
  function lbTblCtx(sec,row,ev){
    var K=lbTblPick();
    if(!K) return;
    var nR=K.r1-K.r0+1,nC=K.c1-K.c0+1;
    function op(o){return function(){lbTblOp(o);};}
    function pop(fn){return function(){setTimeout(function(){fn(ev);},0);};}
    sec('rowcol');
    row('Add row above','',op('row-above'),null,'up');
    row('Add row below','',op('row-below'),null,'down');
    row('Add column left','',op('col-left'),null,'prev');
    row('Add column right','',op('col-right'),null,'next');
    row(nR>1?'Delete '+nR+' rows':'Delete row','',op('row-del'),null,'minus');
    row(nC>1?'Delete '+nC+' columns':'Delete column','',op('col-del'),null,
      'minus');
    sec('cells');
    if(!K.one) row('Merge cells','',op('merge'),null,'cellmerge');
    row('Split cells','',pop(lbTblSplitMenu),null,'cellsplit');
    row('Shading','',pop(lbTblShadeMenu),null,'fill');
    row('Borders','',pop(lbTblBordersMenu),null,'borders');
    sec('cellsize');
    row('Column width','',pop(lbColWidthMenu),null,'width');
    row('Row height','',pop(lbRowHeightMenu),null,'rowheight');
    sec('table');
    row('Table style','',pop(lbTblLookMenu),null,'styles');
    row('Sort A to Z','',op('sort-az'),'Sort the rows by this column','sortaz');
    row('Sort Z to A','',op('sort-za'),'Sort the rows by this column','sortza');
    row('Delete table','',op('del'),null,'trash');
  }
  /* ---- the Table tab, there while the caret is in a table ----------------- */
  var lbTblIn1=false,lbTblTabWas='';
  function lbTblTabOpen(){
    if(!lbTblIn1) lbTblSync();
    if(typeof setTab==='function'&&TABS.indexOf('lbtable')>=0){
      if(activeTab()!=='lbtable') lbTblTabWas=activeTab();
      setTab('lbtable',true);
    }
  }
  function lbTblSync(){
    var K=isLogbook()&&!deckEl.hidden?lbTblPick():null,at=K?null:lbTblAt(),
      on=!!(K||(isLogbook()&&at));
    /* (a ribbon menu that has the focus -- a colour typed -- is still the
       table's, and so is the search box, which runs the tab's commands, and
       the Format panel, with the cells kept for it) */
    if(!on&&lbTblIn1&&(document.activeElement===$('#rbn-search-in')
       ||(fmpHeld&&fmpHeld.tbl&&fmpHeld.el.__tfxHold)
       ||overlayStack.some(function(o){
         return o.menu.classList.contains('tbl-menu');}))) return;
    if(on!==lbTblIn1){
      lbTblIn1=on;
      $$('.lb-tbl-tool',deckEl).forEach(function(b){
        if(b.hidden===on) b.hidden=!on;});
      if(on){if(activeTab()!=='lbtable') lbTblTabWas=activeTab();}
      else if(activeTab()==='lbtable'&&lbTblTabWas) tabBeforeSel=lbTblTabWas;
      syncRibbonGroups();
    }
    lbTblPickShow(K);
    if(!K) return;
    var ts=lbTblTs(K.rows[0]),heads=lbTblHeads(K.rows),
      q=K.G.at[K.r0][K.c0],el=q&&q.el;
    function pr(op,v){
      $$('.lb-tbl-tool[data-op="'+op+'"]',deckEl).forEach(function(b){
        b.setAttribute('aria-pressed',String(!!v));});
    }
    pr('head',heads>0);pr('repeat',heads>0&&!ts.once);
    var rb=$('.lb-tbl-tool[data-op="repeat"]',deckEl);
    if(rb) rb.disabled=!heads;
    var mb=$('.lb-tbl-tool[data-op="merge"]',deckEl);
    if(mb) mb.disabled=K.one;
    var va=(el&&el.getAttribute('data-va'))||'t',
      ca=(el&&(el.getAttribute('data-ca')||el.parentNode.getAttribute('data-al')))||'l';
    ['t','m','b'].forEach(function(v){pr('va-'+v,va===v);});
    ['l','c','r'].forEach(function(v){pr('al-'+v,ca===v);});
  }
  /* the cells picked, shown as whole cells: the words' own highlight runs
     from line to line across the whole table */
  function lbTblPickShow(K){
    var d2=lbLive(),wrap=d2&&d2.firstElementChild;
    if(!wrap) return;
    var many=!!K&&!K.one,tx=wrap.querySelector('.lb-tx');
    if(tx&&tx.classList.contains('lb-pick')!==many) tx.classList.toggle('lb-pick',many);
    var old=$$('.lb-cellpick',wrap);
    if(!many){old.forEach(function(n){n.remove();});return;}
    var w=wrap.getBoundingClientRect(),k=d2._lb.k||1,i=0;
    for(var r=K.r0;r<=K.r1;r++){
      var a=K.rows[r].getBoundingClientRect(),
        l=K.G.cells[r][K.c0],x0=null,x1=null,c;
      /* across: from the first picked column to the last, by the row's own
         columns (a cell under a merged one has no box) */
      for(c=0;c<K.G.n;c++){
        var q=K.G.at[r][c],e=q&&q.el,b=e&&e.getBoundingClientRect();
        if(!b||!b.width) continue;
        if(q.c>=K.c0&&q.c+q.cs-1<=K.c1){
          x0=x0==null?b.left:Math.min(x0,b.left);
          x1=x1==null?b.right:Math.max(x1,b.right);
        }
      }
      if(x0==null||!l) continue;
      var n=old[i++]||wrap.appendChild(Object.assign(document.createElement('div'),
        {className:'lb-cellpick'}));
      n.style.left=((x0-w.left)/k).toFixed(2)+'px';
      n.style.top=((a.top-w.top)/k).toFixed(2)+'px';
      n.style.width=((x1-x0)/k).toFixed(2)+'px';
      n.style.height=(a.height/k).toFixed(2)+'px';
    }
    old.slice(i).forEach(function(n){n.remove();});
  }
  /* A selection from the words into a table, or out of one: the browser
     would run the rows and the words together. The words it covers go, and
     a table wholly in it; the rows it only reaches into stay, their
     covered cells empty. The caret stays where it starts. Returns whether
     it was such a selection. */
  function lbTblMixDel(tx){
    var s=window.getSelection();
    if(!tx||!s||!s.rangeCount||s.isCollapsed) return false;
    var r=s.getRangeAt(0).cloneRange(),
      pa=paraAt(tx,r.startContainer,r.startOffset),
      pb=paraAt(tx,r.endContainer,r.endOffset);
    if(!pa||!pb) return false;
    var ta=pa.getAttribute('data-tbl'),tb=pb.getAttribute('data-tbl');
    if((!ta&&!tb)||ta===tb) return false;
    var ca=ta&&lbTblCellAt(tx,r.startContainer,r.startOffset);
    if(ta&&!ca) return false;
    var sv=[r.startContainer,r.startOffset],ps=paraEls(tx),
      i=ps.indexOf(pa),j=ps.indexOf(pb);
    function part(el){
      var q=document.createRange();q.selectNodeContents(el);
      if(r.compareBoundaryPoints(Range.START_TO_START,q)>0)
        q.setStart(r.startContainer,r.startOffset);
      if(r.compareBoundaryPoints(Range.END_TO_END,q)<0)
        q.setEnd(r.endContainer,r.endOffset);
      return q;
    }
    edOp(tx,function(){
      /* measured first: a deletion moves the range's ends */
      var cut=[],gone=[];
      ps.slice(i,j+1).forEach(function(p){
        var t=p.getAttribute('data-tbl');
        if(t&&(t===ta||t===tb)) lbTblCells(p).forEach(function(c){
          if(r.intersectsNode(c)) cut.push([c,part(c)]);});
        else if(p===pa||p===pb) cut.push([p,part(p)]);
        else gone.push(p);
      });
      cut.forEach(function(x){
        if(x[1].collapsed) return;
        x[1].deleteContents();
        if(!x[0].textContent&&!x[0].querySelector('br,[contenteditable="false"]')){
          x[0].textContent='';x[0].appendChild(document.createElement('br'));}
      });
      gone.forEach(function(p){p.remove();});
      var c=document.createRange();
      if(tx.contains(sv[0])) c.setStart(sv[0],
        Math.min(sv[1],sv[0].nodeType===3?sv[0].nodeValue.length:sv[0].childNodes.length));
      else c.setStart(ca||pa,0);
      c.collapse(true);s.removeAllRanges();s.addRange(c);
    });
    lbTblDone(tx);
    return true;
  }
  /* typed, cut or pasted over with several cells highlighted: their words
     go first and the cells stay (the browser would run the rows together) */
  function lbTblBefore(e){
    if(!isLogbook()) return;
    var tx=lbEditor();
    if(!tx||!tx.contains(e.target)) return;
    var t=e.inputType||'';
    if(!/^(insert|delete|format)/.test(t)||/^insertCompositionText$/.test(t)) return;
    var K=lbTblPick();
    if(!K){
      /* (only for highlighted words: a step begun here would end the run of
         typing, and each letter would be an undo of its own) */
      if(/^format/.test(t)||lbTrackOn()||window.getSelection().isCollapsed) return;
      if(edOneStep(tx,function(){
        if(!lbTblMixDel(tx)) return false;
        if(t==='insertText'&&e.data)
          document.execCommand('insertText',false,e.data);
        return true;
      })){e.preventDefault();e.stopImmediatePropagation();}
      return;
    }
    if(K.one) return;
    /* Ctrl+B and its like, on the cells and no others */
    var fm={formatBold:'bold',formatItalic:'italic',formatUnderline:'underline'}[t];
    if(/^format/.test(t)){
      if(fm&&lbTblEach(function(){runStyleSelection(fm);},fm)){
        e.preventDefault();e.stopImmediatePropagation();}
      return;
    }
    e.preventDefault();e.stopImmediatePropagation();
    if(t==='insertText'&&e.data){
      lbTblClear(K);
      document.execCommand('insertText',false,e.data);
    } else if(/^delete/.test(t)) lbTblClear(K);
  }
  function lbTblPasteOver(e){
    if(!isLogbook()) return;
    var tx=lbEditor(),K=tx&&tx.contains(e.target)?lbTblPick():null;
    if(K&&!K.one) lbTblClear(K);
    else if(!K&&tx&&tx.contains(e.target)&&!lbTrackOn()) lbTblMixDel(tx);
  }
  function lbTblLookBoot(){
    [['#lb-tbl-style',lbTblLookMenu],['#lb-tbl-shade',lbTblShadeMenu],
     ['#lb-tbl-borders',lbTblBordersMenu],['#lb-tbl-split',lbTblSplitMenu]]
      .forEach(function(d){
        var b=$(d[0]);
        if(!b) return;
        b.addEventListener('mousedown',function(e){e.preventDefault();});
        b.addEventListener('click',function(e){
          e.stopPropagation();
          if(b.getAttribute('aria-expanded')==='true') overlayClose();
          else d[1](b);
        });
      });
    document.addEventListener('beforeinput',lbTblBefore,true);
    /* a press on highlighted cells begins a new highlight. Left to the
       browser it drags them, and the words are torn out of their cells. */
    document.addEventListener('mousedown',function(e){
      if(e.button||e.shiftKey||!isLogbook()) return;
      var K=lbTblPick();
      if(K&&!K.one&&K.tx.contains(e.target))
        window.getSelection().removeAllRanges();
    },true);
    document.addEventListener('paste',lbTblPasteOver,true);
    lbTblClipBoot();
  }
