/* 57n4-logbook-table-docx.js: a logbook's tables in a Word file, out and
   in. Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Tables and Word ----
     Each look is a table style of the file's own (lbTblDxStyles), so
     Word's Table Design has them and goes on banding a row put in there;
     the switches are tblLook. Merged cells are gridSpan and vMerge, a
     cell's own look its tcPr, and where any border is the table's or a
     cell's own every edge is written on its cells, as Word writes them,
     since a style's first row would win over a table's borders. Read
     back, our styles are our looks; any other table is Plain with its
     borders, its style's first row, bands and first column worked out and
     put on its cells; borders that are alike all the way are the table's
     again (lbTblDxLift). */
  var LB_TBL_DX=[['','JvTableGrid','Junoview Grid'],
    ['plain','JvTablePlain','Junoview Plain'],['rows','JvTableRows','Junoview Ruled rows'],
    ['lines','JvTableLines','Junoview Three lines'],
    ['head','JvTableHead','Junoview Header band'],
    ['soft','JvTableSoft','Junoview Soft header']];
  function lbTblDxEdge(tag,e){
    if(!e) return '';
    var w=e[0]<0?0.5:e[0];
    if(!w) return '<w:'+tag+' w:val="nil"/>';
    return '<w:'+tag+' w:val="single" w:sz="'+Math.max(2,Math.round(w*8))
      +'" w:space="0" w:color="'+((e[1]&&dxHex(e[1]))||'auto')+'"/>';
  }
  function lbTblDxShd(hex){
    return hex?'<w:shd w:val="clear" w:color="auto" w:fill="'
      +hex.replace('#','').toUpperCase()+'"/>':'';
  }
  /* the six edges of a table, in Word's order */
  function lbTblDxBorders(L){
    return '<w:tblBorders>'+lbTblDxEdge('top',L.t)+lbTblDxEdge('left',L.l)
      +lbTblDxEdge('bottom',L.b)+lbTblDxEdge('right',L.r)
      +lbTblDxEdge('insideH',L.h)+lbTblDxEdge('insideV',L.v)+'</w:tblBorders>';
  }
  /* the room round a cell's words at the text's size (deck.css), in twips:
     over them, at the sides, and under them less the line `h` between two
     rows, which Word counts in a row's height */
  function lbTblDxPad(base,h){
    var t=Math.round(base*0.21*20),ln=h?(h[0]<0?0.5:h[0]||0):0;
    return [t,Math.round(base*0.43*20),Math.max(0,t-Math.round(ln*20))];
  }
  /* What Word adds to the height a row says, in twips: the room over and
     under its words, or under them alone where the height is exact. Here a
     row is as tall as it says. [at least, exact] for a table of ours in the
     look `id`. */
  function lbTblDxMore(id,base,tight){
    var p=lbTblDxPad(base,(LB_TBL_LOOKS[id]||{}).h);
    return tight?[p[0]-p[2],0]:[2*p[0],p[2]];
  }
  function lbTblDxStyles(base){
    var out='<w:style w:type="table" w:default="1" w:styleId="TableNormal"><w:name '
      +'w:val="Normal Table"/><w:uiPriority w:val="99"/><w:semiHidden/><w:tblPr>'
      +'<w:tblInd w:w="0" w:type="dxa"/><w:tblCellMar><w:top w:w="0" w:type="dxa"/>'
      +'<w:left w:w="108" w:type="dxa"/><w:bottom w:w="0" w:type="dxa"/>'
      +'<w:right w:w="108" w:type="dxa"/></w:tblCellMar></w:tblPr></w:style>';
    LB_TBL_DX.forEach(function(d){
      var K=LB_TBL_LOOKS[d[0]],L={};
      ['t','r','b','l','h','v'].forEach(function(k){L[k]=K[k]||[0];});
      var hd=lbTblFillHex(K.hd),ink=K.hd&&K.hd.n>=100&&lbTblInk(hd)==='#ffffff';
      var pad=lbTblDxPad(base||11,L.h);
      out+='<w:style w:type="table" w:customStyle="1" w:styleId="'+d[1]+'"><w:name '
        +'w:val="'+d[2]+'"/><w:basedOn w:val="TableNormal"/><w:uiPriority w:val="40"/>'
        +'<w:qFormat/><w:tblPr><w:tblStyleRowBandSize w:val="1"/>'+lbTblDxBorders(L)
        +'<w:tblCellMar>'+[['top',0],['left',1],['bottom',2],['right',1]].map(
          function(e){return '<w:'+e[0]+' w:w="'+pad[e[1]]+'" w:type="dxa"/>';}).join('')
        +'</w:tblCellMar></w:tblPr><w:tblStylePr w:type="firstRow"><w:rPr><w:b/>'
        +(ink?'<w:color w:val="FFFFFF"/>':'')+'</w:rPr><w:tcPr>'
        +(K.u?'<w:tcBorders>'+lbTblDxEdge('bottom',K.u)+'</w:tcBorders>':'')
        +lbTblDxShd(hd)+'</w:tcPr></w:tblStylePr><w:tblStylePr w:type="firstCol">'
        +'<w:rPr><w:b/></w:rPr></w:tblStylePr><w:tblStylePr w:type="band1Horz"><w:tcPr>'
        +lbTblDxShd(lbTblFillHex(K.bd))+'</w:tcPr></w:tblStylePr></w:style>';
    });
    return out;
  }
  /* a change tracked on a row or a cell, as Word's mark of it */
  function lbTblDxTc(v,tag,cx){
    v=paraTc(v);
    if(!v) return '';
    var who=v.split(':')[1]||'Junoview',t=+v.slice(1).split(':')[0]||0;
    return '<w:'+tag+' w:id="'+(cx.rev.n++)+'" w:author="'+dxEsc(who)+'"'
      +(t?' w:date="'+dxIso(t)+'"':'')+'/>';
  }
  /* ...and its words, inserted or deleted with it */
  function lbTblDxTcWords(v,h){
    v=paraTc(v);
    if(!v||!h) return h;
    var who=v.split(':')[1]||'',t=v.slice(1).split(':')[0],tag=v.charAt(0)==='i'?'ins':'del';
    return '<'+tag+(who?' data-a="'+esc(who)+'"':'')+' data-t="'+t+'">'
      +String(h).replace(/<\/?(ins|del)\b[^>]*>/gi,'')+'</'+tag+'>';
  }
  /* A run of rows as Word's table: `ps` the paragraphs, o = {w: the text's
     width in twips, base, cx, num: a numbered list's own number, from 1}
     (57j) */
  function lbTblDxOut(ps,o){
    var host=document.createElement('div');
    parasDraw(host,ps);
    lbTblNorm(host);
    var rows=paraEls(host),G=lbTblGrid(rows),heads=lbTblHeads(rows),
      L=lbTblLookOf(rows[0]),ts=L.ts,cw=(lbTblCw(rows[0])||[]).slice(0,G.n);
    while(cw.length<G.n) cw.push(1);
    var sum=cw.reduce(function(a,b){return a+b;},0)||1,
      ws=cw.map(function(x){return Math.round(o.w*x/sum);}),
      tb=rows[0].hasAttribute('data-tb'),
      each=tb||!!host.querySelector('span[data-bd]'),sty='JvTableGrid';
    LB_TBL_DX.forEach(function(d){if(d[0]===ts.id) sty=d[1];});
    var more=lbTblDxMore(ts.id,o.base||11,ts.tight);
    var look=(heads?0x20:0)|(ts.first?0x80:0)|(ts.band?0:0x200)|0x400;
    /* (Word lines up the words of the first cells with the text; here it is
       the table's edge) */
    var x='<w:tbl><w:tblPr><w:tblStyle w:val="'+sty+'"/><w:tblW w:w="'
      +ws.reduce(function(a,b){return a+b;},0)+'" w:type="dxa"/><w:tblInd w:w="'
      +lbTblDxPad(o.base||11)[1]+'" w:type="dxa"/>'
      +(tb?lbTblDxBorders(L):'')+'<w:tblLayout w:type="fixed"/>'
      +(ts.tight?'<w:tblCellMar><w:top w:w="0" w:type="dxa"/><w:bottom w:w="0" '
        +'w:type="dxa"/></w:tblCellMar>':'')+'<w:tblLook w:val="'
      +('000'+look.toString(16).toUpperCase()).slice(-4)+'" w:firstRow="'+(heads?1:0)
      +'" w:lastRow="0" w:firstColumn="'+(ts.first?1:0)+'" w:lastColumn="0" w:noHBand="'
      +(ts.band?0:1)+'" w:noVBand="1"/></w:tblPr><w:tblGrid>';
    ws.forEach(function(w){x+='<w:gridCol w:w="'+w+'"/>';});
    x+='</w:tblGrid>';
    rows.forEach(function(p,r){
      var join=r<G.nr-1&&((r<heads&&heads<G.nr)||G.at[r].some(function(q,c){
        return G.at[r+1][c]===q;}));
      /* (a row here is never cut by the end of a page) */
      /* its height, and a change tracked on it */
      var rh=paraRh(p.getAttribute('data-rh')),rc=p.getAttribute('data-rc'),
        exact=rh.charAt(0)==='x';
      x+='<w:tr><w:trPr><w:cantSplit/>'+(rh?'<w:trHeight w:val="'
        +Math.max(20,Math.round(+rh.slice(1)*20)-more[exact?1:0])
        +'" w:hRule="'+(exact?'exact':'atLeast')
        +'"/>':'')+(r<heads&&!ts.once?'<w:tblHeader/>':'')
        +(paraTc(rc)?lbTblDxTc(rc,paraTc(rc).charAt(0)==='i'?'ins':'del',o.cx):'')
        +'</w:trPr>';
      for(var c=0;c<G.n;c++){
        var q=G.at[r][c];
        if(!q||q.c!==c) continue;
        var w=0,k,top=q.r===r,F=lbTblCellFill(G,L,heads,q),
          own=!!(q.el&&q.el.getAttribute('data-sh')),
          E=each?lbTblEdges(G,L,heads,q,lbTblBdOf):null;
        for(k=c;k<c+q.cs;k++) w+=ws[k];
        x+='<w:tc><w:tcPr><w:tcW w:w="'+w+'" w:type="dxa"/>'
          +(q.cs>1?'<w:gridSpan w:val="'+q.cs+'"/>':'')
          +(q.rs>1?(top?'<w:vMerge w:val="restart"/>':'<w:vMerge/>'):'')
          +(E?'<w:tcBorders>'+lbTblDxEdge('top',E.t)+lbTblDxEdge('left',E.l)
            +lbTblDxEdge('bottom',E.b)+lbTblDxEdge('right',E.r)+'</w:tcBorders>':'')
          /* (Word's style has one header row, and bands from under it) */
          +(F&&(own||heads>1)?lbTblDxShd(F.hex):'');
        var va=q.el&&q.el.getAttribute('data-va'),
          al=(q.el&&q.el.getAttribute('data-ca'))||p.getAttribute('data-al')||'';
        if(va) x+='<w:vAlign w:val="'+(va==='m'?'center':'bottom')+'"/>';
        var cc=q.el&&q.el.getAttribute('data-cc');
        if(paraTc(cc)) x+=lbTblDxTc(cc,paraTc(cc).charAt(0)==='i'?'cellIns':'cellDel',o.cx);
        var f0={},tc=paraTc(rc)?rc:cc;
        if(q.r<heads&&q.r>0) f0.b=1;
        if(F&&F.ink==='#ffffff'&&(own||q.r>0)) f0.color='FFFFFF';
        /* (a paragraph's properties in the order Word reads them: kept
           with the next, the list, hyphens, spacing, indent, alignment) */
        var kn0=p.getAttribute('data-kn')==='1'||join?'<w:keepNext/>':'',
          pp0=(pres.lbhy?'<w:suppressAutoHyphens/>':'')+'<w:spacing w:after="0"/>';
        x+='</w:tcPr>';
        /* a cell's paragraphs and lists, a paragraph each */
        var tps=top&&q.el?lbTpOf(q.el):[];
        if(tps.length){
          var nums={};
          tps.forEach(function(tp){
            var k=tp.getAttribute('data-list')||'',L=Math.min(8,+tp.getAttribute('data-lvl')||0),
              a2=tp.getAttribute('data-al')||al,np='',ind='';
            if(k){
              var ord=listIsOrdered(k),id=1;
              if(ord){
                for(var d=L+1;d<9;d++) delete nums[d];
                if(!nums[L]||nums[L].k!==k) nums[L]={k:k,id:o.num?o.num(L,k):2};
                id=nums[L].id;
              } else if(o.num) id=o.num(L,k);
              np='<w:numPr><w:ilvl w:val="'+L+'"/><w:numId w:val="'+id+'"/></w:numPr>';
            } else if(L) ind='<w:ind w:left="'+Math.round(o.base*20*1.5*L)+'"/>';
            x+='<w:p><w:pPr>'+kn0+np+pp0+ind+(DX_JC[a2]?'<w:jc w:val="'+DX_JC[a2]+'"/>':'')
              +'</w:pPr>'+dxRuns(lbTblDxTcWords(tc,tp.innerHTML.replace(/<br>$/i,'')),
                o.base,o.cx,f0.b||f0.color?f0:null)+'</w:p>';
          });
          x+='</w:tc>';
          continue;
        }
        x+='<w:p><w:pPr>'+kn0+pp0
          +(DX_JC[al]?'<w:jc w:val="'+DX_JC[al]+'"/>':'')+'</w:pPr>'
          +(top&&q.el?dxRuns(lbTblDxTcWords(tc,q.el.innerHTML.replace(/<br>$/i,'')),
            o.base,o.cx,f0.b||f0.color?f0:null):'')+'</w:p></w:tc>';
      }
      x+='</w:tr>';
    });
    return x+'</w:tbl>';
  }
  /* ---- in -------------------------------------------------------------------- */
  function lbTblDxReadEdges(el){
    var o={};
    [['top','t'],['left','l'],['start','l'],['bottom','b'],['right','r'],['end','r'],
     ['insideH','h'],['insideV','v']].forEach(function(d){
      var e=dxiKid(el,d[0]);
      if(!e) return;
      var v=dxiA(e,'val')||'single';
      if(v==='nil'||v==='none'){o[d[1]]=[0,''];return;}
      var w=Math.round((+dxiA(e,'sz')||4)/8*100)/100,col=dxiA(e,'color')||'';
      o[d[1]]=[Math.max(0.25,Math.min(6,w)),
        /^[0-9a-f]{6}$/i.test(col)&&!/^000000$/.test(col)?'#'+col.toLowerCase():''];
    });
    return o;
  }
  function lbTblDxReadShd(tcPr){
    var s=dxiKid(tcPr,'shd'),f=s&&dxiA(s,'fill');
    return f&&/^[0-9a-f]{6}$/i.test(f)&&!/^ffffff$/i.test(f)?'#'+f.toLowerCase():'';
  }
  /* the room over and under a cell's words, as a table says: {t, b} in
     points */
  function lbTblDxMar(tblPr){
    var m=dxiKid(tblPr,'tblCellMar'),o={};
    [['top','t'],['bottom','b']].forEach(function(e){
      var v=dxiA(dxiKid(m,e[0]),'w');
      if(v!=null) o[e[1]]=(+v||0)/20;});
    return o;
  }
  /* a table style of the file, with the ones it is based on: its borders,
     the room in its cells and what it says of the first row, the first
     column and the bands */
  function lbTblDxStyle(doc,id){
    var out={bd:{},cond:{},mar:{},sp:{}},byId={},g=0;
    if(!doc||!id) return out;
    Array.prototype.forEach.call(doc.getElementsByTagNameNS(DXI_W,'style'),function(s){
      if(dxiA(s,'type')==='table') byId[dxiA(s,'styleId')]=s;});
    for(;id&&byId[id]&&g<8;g++){
      var s=byId[id],e=lbTblDxReadEdges(dxiKid(dxiKid(s,'tblPr'),'tblBorders')),k;
      for(k in e) if(!out.bd[k]) out.bd[k]=e[k];
      out.mar=Object.assign(lbTblDxMar(dxiKid(s,'tblPr')),out.mar);
      var sp=dxiKid(dxiKid(s,'pPr'),'spacing');
      ['before','after'].forEach(function(n){
        var v=dxiA(sp,n);
        if(v!=null&&out.sp[n]==null) out.sp[n]=(+v||0)/20;});
      dxiKids(s,'tblStylePr').forEach(function(c){
        var t=dxiA(c,'type'),tc=dxiKid(c,'tcPr'),rp=dxiKid(c,'rPr'),
          o=out.cond[t]=out.cond[t]||{bd:{}},be=lbTblDxReadEdges(dxiKid(tc,'tcBorders'));
        if(!o.sh) o.sh=lbTblDxReadShd(tc);
        if(rp&&dxiOn(rp,'b')) o.b=1;
        for(var n in be) if(!o.bd[n]) o.bd[n]=be[n];
      });
      id=dxiA(dxiKid(s,'basedOn'),'val');
    }
    return out;
  }
  function lbTblDxLook(tblPr){
    var l=dxiKid(tblPr,'tblLook'),v=l?parseInt(dxiA(l,'val')||'0',16):0;
    function on(name,bit){
      var a=l&&dxiA(l,name);
      return a!=null&&a!==''?(a==='1'||a==='true'):!!(v&bit);
    }
    return {firstRow:on('firstRow',0x20),firstCol:on('firstColumn',0x80),
      noBand:on('noHBand',0x200)};
  }
  /* borders that are alike all the way are the table's */
  function lbTblDxLift(rows,heads,tb){
    var G=lbTblGrid(rows),seen={};
    function cls(q,e){
      if(e==='t') return q.r===0?'t':q.r===heads?'u':'h';
      if(e==='b') return q.r+q.rs===G.nr?'b':q.r+q.rs===heads?'u':'h';
      if(e==='l') return q.c===0?'l':'v';
      return q.c+q.cs===G.n?'r':'v';
    }
    function every(fn){
      G.at.forEach(function(row,r){row.forEach(function(q,c){
        if(q.r===r&&q.c===c&&q.el) fn(q,lbTblBd(q.el.getAttribute('data-bd')));});});
    }
    every(function(q,o){
      ['t','r','b','l'].forEach(function(e){
        var k=cls(q,e),v=o[e]?o[e].join('|'):'';
        if(seen[k]===undefined) seen[k]=v;
        else if(seen[k]!==v) seen[k]=null;
      });
    });
    every(function(q,o){
      ['t','r','b','l'].forEach(function(e){
        var k=cls(q,e);
        if(seen[k]&&o[e]){tb[k]=o[e];delete o[e];}
      });
      var s=lbTblBdStr(o);
      if(s) q.el.setAttribute('data-bd',s); else q.el.removeAttribute('data-bd');
    });
    return tb;
  }
  /* Pictures in a table's cells. A cell here holds words, so each picture
     lies over its cell, in a row tall enough for it, and the cell's words
     are under it or over it as they were. `rows` the table's, `cw` its
     columns' shares; env.cell(picture, its place) is told where each goes
     (lbDxPlace, 57u). */
  function lbTblDxPics(rows,cw,env){
    var sum=cw.reduce(function(a,b){return a+b;},0)||1;
    rows.forEach(function(r,ri){r.c.forEach(function(x,ci){
      if(!x||!x.pics) return;
      var w=cw.slice(ci,ci+x.cs).reduce(function(a,b){return a+b;},0)
          /sum*env.w-2*LB_TD_PAD,
        up=x.pics.filter(function(q){return !q.after;}),
        lines=[],h=0,pt=env.pt*0.3528;
      /* side by side while they fit */
      x.pics.forEach(function(q){
        var a=q.a,m=[a.w*env.pw/100,a.h*env.ph/100],f=Math.min(1,w/m[0]),
          l=lines[lines.length-1];
        a.w*=f;a.h*=f;m[0]*=f;m[1]*=f;
        if(!l||l.w+m[0]>w+0.1||l.al!==q.al||l.after!==q.after)
          lines.push(l={w:0,h:0,al:q.al,after:q.after,it:[]});
        l.it.push({a:a,x:l.w,h:m[1]});
        l.w+=m[0]+1;l.h=Math.max(l.h,m[1]);
      });
      lines.forEach(function(l){l.y=h;h+=l.h+1;});
      /* the cell's words, at about half their size a letter */
      var words=x.h?x.h.split(/<br>|<\/span>/).reduce(function(n,t){
        return n+Math.ceil(paraPlain(t).length*pt*0.5/w);},0)*pt*1.4+1:0;
      if(words&&up.length) x.look['data-va']='b';
      lines.forEach(function(l){l.it.forEach(function(e){
        e.a.wrap='front';
        env.cell(e.a,{row:ri,cell:ci,h:e.h,
          x:e.x+(l.al==='c'?(w-l.w+1)/2:l.al==='r'?w-l.w+1:0),
          y:words&&!up.length?l.y-h:l.y});});});
      /* its row's height. Of the rows a cell is joined down, the last one
         has what the others leave, as in Word. */
      var need=(h+words+2*LB_TD_PAD)/0.3528,k=ri,z=Math.min(rows.length,ri+x.rs)-1;
      for(;k<z;k++) need-=lbTblDxLow(rows[k],cw,sum,env);
      if(rows[z].rh.charAt(0)!=='x'&&need>0&&!(+rows[z].rh.slice(1)>=need))
        rows[z].rh=paraRh('a'+Math.round(need*10)/10);
    });});
  }
  /* the least a row's own words make it, in points */
  function lbTblDxLow(r,cw,sum,env){
    var rh=+r.rh.slice(1)||0;
    if(r.rh.charAt(0)==='x') return rh;
    return r.c.reduce(function(most,x,ci){
      if(!x||x.rs>1) return most;
      var w=(cw.slice(ci,ci+x.cs).reduce(function(a,b){return a+b;},0)/sum*env.w
          -2*LB_TD_PAD)/0.3528;
      return Math.max(most,String(x.h||'').split(/<br>|<\/span>/).reduce(function(n,t){
        return n+Math.ceil(paraPlain(t).length*env.pt*0.4/w);},0)*env.pt*1.2);
    },Math.max(rh,env.pt*1.2));
  }
  /* the room round a cell's words, in mm */
  var LB_TD_PAD=1;
  /* a Word table as rows: env = {z, id, paragraph, lose, memo} (57s), and
     for its pictures {obj, cell, w, pw, ph, pt} (lbTblDxPics) */
  function lbTblDxIn(tb,env){
    var pr=dxiKid(tb,'tblPr'),sid=dxiA(dxiKid(pr,'tblStyle'),'val')||'',
      look=lbTblDxLook(pr),mine=null,direct=lbTblDxReadEdges(dxiKid(pr,'tblBorders'));
    LB_TBL_DX.forEach(function(d){if(d[1]===sid) mine=d[0];});
    if(env.memo.tsd===undefined) env.memo.tsd=dxiXml(env.z,'word/styles.xml');
    var sty=mine==null?lbTblDxStyle(env.memo.tsd,sid):{bd:{},cond:{}},airs=[];
    var grid=dxiKids(dxiKid(tb,'tblGrid'),'gridCol').map(function(g){return +dxiA(g,'w')||1;});
    var rows=[],down=[],n=0;
    function blank(){return {h:'',cs:1,rs:1,look:{}};}
    /* a change tracked on a row or a cell */
    function stamp(el,ins){
      if(!el) return '';
      var who=String(dxiA(el,'author')||'').replace(/[^\w .'-]/g,'').slice(0,40);
      if(who==='Junoview') who='';
      return (ins?'i':'d')+(Date.parse(dxiA(el,'date')||'')||Date.now())+(who?':'+who:'');
    }
    function bare(h){return String(h||'').replace(/<\/?(ins|del)\b[^>]*>/gi,'');}
    /* a cell's paragraphs: a paragraph each when there are several or a
       list, its words loose when there is one */
    function cellHtml(qs,cell){
      var ws=qs.filter(function(q){return q.h;});
      if(ws.length<2&&!ws.some(function(q){return q.list;}))
        return ws.map(function(q){return q.h;}).join('<br>');
      var al0=ws[0].al||'',same=ws.every(function(q){return (q.al||'')===al0;});
      if(!same) delete cell.look['data-ca'];
      return ws.map(function(q){
        return '<span data-tp="1"'+(q.list?' data-list="'+q.list+'"':'')
          +(q.lvl?' data-lvl="'+Math.min(8,q.lvl)+'"':'')
          +(!same&&/^[crj]$/.test(q.al||'')?' data-al="'+q.al+'"':'')+'>'+q.h+'</span>';
      }).join('');
    }
    function asTp(h){
      return !h||/data-tp=/.test(h)?h:'<span data-tp="1">'+h+'</span>';
    }
    dxiKids(tb,'tr').forEach(function(tr,ri){
      var trPr=dxiKid(tr,'trPr'),c=0,kn=0,row=[];
      var rIns=dxiKid(trPr,'ins'),rDel=dxiKid(trPr,'del'),
        rc=rIns?stamp(rIns,true):rDel?stamp(rDel,false):'',
        trh=dxiKid(trPr,'trHeight'),rh='';
      if(trh&&+dxiA(trh,'val')>0&&dxiA(trh,'hRule')!=='auto')
        rh=paraRh((dxiA(trh,'hRule')==='exact'?'x':'a')
          +Math.round(+dxiA(trh,'val')/2)/10);
      function gap(name){
        for(var k=+dxiA(dxiKid(trPr,name),'val')||0;k>0;k--){row[c]=blank();down[c]=null;c++;}
      }
      gap('gridBefore');
      dxiKids(tr,'tc').forEach(function(tc){
        var tp=dxiKid(tc,'tcPr'),span=Math.max(1,+dxiA(dxiKid(tp,'gridSpan'),'val')||1),
          vm=dxiKid(tp,'vMerge'),parts=[],al='',qs=[],pics=[];
        var cIns=dxiKid(tp,'cellIns'),cDel=dxiKid(tp,'cellDel'),
          cc=cIns?stamp(cIns,true):cDel?stamp(cDel,false):'';
        dxiKids(tc).forEach(function(x){
          if(x.localName==='p'){
            env.paragraph(x).forEach(function(q,i){
              if(!i&&!parts.length) al=q.al||'';
              /* (the words of a row or a cell put in or deleted are the
                 row's change, not their own) */
              if(rc||cc) q.h=bare(q.h);
              var pic=q.obj&&env.obj(q.obj);
              if(pic) pics.push({a:pic,al:q.al||'',after:parts.some(Boolean)});
              if(!q.obj){
                parts.push(q.h);qs.push(q);
                /* (the document's room for a paragraph gives way to the
                   table style's) */
                var rm=env.room(q),s2=sty.sp||{};
                if(rm) airs.push((rm.db&&s2.before!=null?s2.before:rm.b||0)
                  +(rm.da&&s2.after!=null?s2.after:rm.a||0));
              }
              if(q.kn) kn=1;});
          } else if(x.localName==='tbl'){
            env.lose('table inside a table (its words come in)');
            Array.prototype.forEach.call(x.getElementsByTagNameNS(DXI_W,'t'),
              function(t){parts.push(esc(t.textContent));});
          }
        });
        var up=down[c];
        if(vm&&(dxiA(vm,'val')||'continue')==='continue'&&up&&up.row!==ri){
          up.cell.rs++;
          if(pics.length) up.cell.pics=(up.cell.pics||[]).concat(pics);
          var more=cellHtml(qs,{look:{}});
          if(more&&(/data-tp=/.test(more)||/data-tp=/.test(up.cell.h)))
            up.cell.h=asTp(up.cell.h)+asTp(more);
          else if(more) up.cell.h+=(up.cell.h?'<br>':'')+more;
          for(var k=0;k<up.cell.cs;k++) row[c+k]=null;
          c+=up.cell.cs;
          return;
        }
        var cell={h:'',cs:span,rs:1,look:{},own:1};
        var sh=lbTblDxReadShd(tp),bd=lbTblDxReadEdges(dxiKid(tp,'tcBorders')),
          va=dxiA(dxiKid(tp,'vAlign'),'val');
        if(sh) cell.look['data-sh']=sh;
        delete bd.h;delete bd.v;
        var bs=lbTblBdStr(bd);
        if(bs) cell.look['data-bd']=bs;
        if(va==='center') cell.look['data-va']='m';
        else if(va==='bottom') cell.look['data-va']='b';
        if(al) cell.look['data-ca']=al;
        cell.h=cellHtml(qs,cell);
        if(pics.length) cell.pics=pics;
        if(cc) cell.cc=cc;
        for(k=0;k<span;k++){
          row[c+k]=k?null:cell;
          down[c+k]=k?null:(vm?{cell:cell,row:ri}:null);
        }
        c+=span;
      });
      gap('gridAfter');
      rows.push({c:row,th:!!(trPr&&dxiOn(trPr,'tblHeader')),kn:kn,rh:rh,rc:rc});
      n=Math.max(n,c);
    });
    if(!rows.length) return [];
    /* no more than sixteen columns here: the rest of a row's words are in
       its last */
    if(n>16){
      env.lose('table of '+n+' columns (its last ones come in as one)');
      rows.forEach(function(r){
        var rest=r.c.slice(15).filter(Boolean).map(function(x){return x.h;}).filter(Boolean);
        r.c=r.c.slice(0,15);
        r.c.forEach(function(x,i){if(x&&i+x.cs>16) x.cs=16-i;});
        var b=blank();b.h=rest.join(' ');r.c[15]=b;
      });
      n=16;
    }
    rows.forEach(function(r){
      for(var c=0;c<n;c++) if(r.c[c]===undefined) r.c[c]=blank();});
    var heads=0;
    while(heads<rows.length&&rows[heads].th) heads++;
    var ts={id:'plain'},t={},first=sty.cond.firstRow||{};
    if(mine!=null){
      ts.id=mine;
      if(!look.noBand) ts.band=1;
      if(look.firstCol) ts.first=1;
      if(!heads&&look.firstRow){heads=1;ts.once=1;}
      for(var k in direct) t[k]=direct[k];
    } else {
      for(var e in sty.bd) t[e]=sty.bd[e];
      for(e in direct) t[e]=direct[e];
      /* (a table of ours from before the styles: every edge a half-point) */
      if(!sid&&heads&&['t','r','b','l','h','v'].every(function(x){
          return t[x]&&t[x][0]===0.5&&!t[x][1];})){ts.id='';t={};}
      else {
        if(!heads&&look.firstRow&&(first.sh||first.b)){heads=1;ts.once=1;}
        if(look.firstRow&&first.bd&&first.bd.b) t.u=first.bd.b;
        if(look.firstCol&&(sty.cond.firstCol||{}).b) ts.first=1;
        /* what its style shades, on its cells */
        rows.forEach(function(r,ri){
          var head=look.firstRow&&ri===0,sh=head?first.sh:'';
          if(!head&&!look.noBand){
            var b=(ri-(look.firstRow?1:0))%2===0?sty.cond.band1Horz:sty.cond.band2Horz;
            sh=(b&&b.sh)||'';
          }
          r.c.forEach(function(x,ci){
            if(!x||x.look['data-sh']) return;
            var s=sh||(look.firstCol&&ci===0&&!head&&(sty.cond.firstCol||{}).sh)||'';
            if(s) x.look['data-sh']=s;
          });
        });
      }
    }
    /* rows as tight as Word's: its cells have no room over and under their
       words but what is said */
    var air=Object.assign({},sty.mar,lbTblDxMar(pr));
    airs.sort(function(a,b){return a-b;});
    if((mine==null&&ts.id)||air.t!=null)
      if((air.t||0)+(air.b||0)+(airs[airs.length>>1]||0)<env.pt*0.21) ts.tight=1;
    /* a row's height, all of it */
    var more=mine!=null&&(air.t==null||ts.tight)
      ?lbTblDxMore(mine,env.pt,ts.tight).map(function(v){return v/20;})
      :[(air.t||0)+(air.b||0)+Math.max(0,(t.h&&t.h[0])||0),air.b||0];
    rows.forEach(function(r){
      if(r.rh) r.rh=paraRh(r.rh.charAt(0)+Math.round((+r.rh.slice(1)
        +more[r.rh.charAt(0)==='x'?1:0])*10)/10);});
    var tot=grid.reduce(function(a,b){return a+b;},0)||1;
    var cw=(grid.length===n?grid.map(function(w){
      return Math.max(0.1,Math.round(w/tot*1000)/10);}):new Array(n).join('1,').concat('1')
      .split(',')).join(',');
    lbTblDxPics(rows,cw.split(',').map(Number),env);
    var host=document.createElement('div');
    rows.forEach(function(r,ri){
      var p=document.createElement('p');
      p.innerHTML=r.c.map(function(x){return lbTblCellTag(x,false);}).join('');
      paraAttrsSet(p,paraNew({tbl:env.id,cw:cw,th:ri<heads?1:0,kn:r.kn,ts:lbTblTsStr(ts),
        rh:r.rh,rc:r.rc},''));
      host.appendChild(p);
    });
    var els=[].slice.call(host.children);
    lbTblFix(els);
    var s=lbTblBdStr(lbTblDxLift(els,heads,t));
    return els.map(function(p){
      if(s) p.setAttribute('data-tb',s);
      return paraNew(paraAttrs(p),p.innerHTML.replace(/<br>(<\/span>)/gi,'$1'));
    });
  }
