/* 57j7-word-lists.js: a logbook's points and Word's lists, both ways.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- A point's look as a level of Word's list ----
     A point's own look (PARA_LOOK, 20) is in its list's level in Word, as
     Define New Bullet and Define New Number Format there have it: the
     marker's words (w:lvlText), its colour and size (w:rPr), where it ends
     and where the words start (a marker set right, and w:ind). Its words'
     size and colour are on its runs, and on its paragraph's mark, which is
     where Word has them for the whole of a paragraph, its marker with it.
     Points of one look are one list; a look that changes half-way down a
     numbered run goes on in a list of its own, from the number it has come
     to. */
  var DX_NF={number:'decimal',paren:'decimal',alpha:'lowerLetter',
    'alpha-upper':'upperLetter',roman:'lowerRoman','roman-upper':'upperRoman'};
  /* What a point says of its marker: {t, at, gap, em, c, z}: its words (#
     the number), where it ends and how far past that the point's words
     start (twips), twips to an em of the text, its colour, and its size in
     half points. null for one that says nothing. `hp` is the size of the
     text, in half points. */
  function dxPoint(p,hp){
    if(!p.list||!paraLooks(p)) return null;
    var em=hp*10,o={},t=(listIsOrdered(p.list)?p.lf:p.lm)||'';
    if(t) o.t=t;
    /* (a long marker too is where the page has it: one that begins where
       Word's own do has no room there) */
    if(p.li!=null||p.lg!=null||Array.from(t).length>2){
      o.gap=Math.round((p.lg!=null?p.lg:PARA_GAP)*em);
      o.at=Math.round(paraMarkEnd(p)*em);
      o.em=em;
    }
    if(p.lc&&dxHex(p.lc)) o.c=dxHex(p.lc);
    if(p.ls) o.z=Math.max(2,Math.round(hp*p.ls*(p.wz||1)));
    return Object.keys(o).length?o:null;
  }
  /* A list of ours says so (and which, by what it is), so its distances are
     read back as the points' own */
  function dxNsid(x){
    for(var h=0,i=0;i<x.length;i++) h=(h*31+x.charCodeAt(i))%65536;
    return '4A56'+('000'+h.toString(16).toUpperCase()).slice(-4);
  }
  /* The lists in use: dots and numbers, and any other kind of marker
     (`s.kind`) or look (`s.look`, at level `s.lvl`), nine levels each. The
     levels round a point's are its look further in or out, as a point moved
     there has it here. A numbered run that starts again has a number of its
     own with a start (`s.n`). */
  function dxNumbering(starts){
    var defs=[{k:'bullet',q:''},{k:'number',q:''}];
    function at(s){
      var k=s.kind||'number',q=s.look?(s.lvl||0)+JSON.stringify(s.look):'';
      for(var i=0;i<defs.length;i++) if(defs[i].k===k&&defs[i].q===q) return i;
      return defs.push({k:k,q:q,look:s.look,lvl:s.lvl||0})-1;
    }
    function level(d,l){
      var k=paraDrawKind(d.k,l),nf=DX_NF[k],q=d.look||{},n='%'+(l+1),
        t=q.t?nf?q.t.replace('#',n):q.t
          :nf?n+(k==='paren'?')':'.'):PARA_CH[k]||PARA_CH.bullet,
        left=360*(l+2),hang=360,rp=(q.c?'<w:color w:val="'+q.c+'"/>':'')
          +(q.z?'<w:sz w:val="'+q.z+'"/>':''),set=q.at!=null;
      if(set){
        hang=q.gap;
        left=hang+Math.max(0,Math.round(q.at+(l-d.lvl)*(nf?1.25:1.5)*q.em));
      }
      return '<w:lvl w:ilvl="'+l+'"><w:start w:val="1"/><w:numFmt w:val="'
        +(nf||'bullet')+'"/>'
        /* (no room for a tab) */
        +(set&&hang<20?'<w:suff w:val="nothing"/>':'')
        +'<w:lvlText w:val="'+dxEsc(t)+'"/><w:lvlJc w:val="'
        +(set?'right':'left')+'"/><w:pPr><w:ind w:left="'+left
        +'" w:hanging="'+hang+'"/></w:pPr>'+(rp?'<w:rPr>'+rp+'</w:rPr>':'')
        +'</w:lvl>';
    }
    var nums='<w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>'
      +'<w:num w:numId="2"><w:abstractNumId w:val="1"/></w:num>';
    starts.forEach(function(s){
      nums+='<w:num w:numId="'+s.id+'"><w:abstractNumId w:val="'+at(s)+'"/>'
        +(s.n?'<w:lvlOverride w:ilvl="'+s.lvl+'"><w:startOverride w:val="'+s.n
        +'"/></w:lvlOverride>':'')+'</w:num>';
    });
    return DX_XML+'<w:numbering xmlns:w="'+DX_W+'">'+defs.map(function(d,i){
      var lv='';
      for(var l=0;l<9;l++) lv+=level(d,l);
      return '<w:abstractNum w:abstractNumId="'+i+'">'
        +(d.q?'<w:nsid w:val="'+dxNsid(lv)+'"/>':'')+lv+'</w:abstractNum>';
    }).join('')+nums+'</w:numbering>';
  }
  /* The lists some paragraphs are in, as they come: of(p, m) is the number
     of the one a point is in, `m` its place (parasMarks). Plain markers of
     one look are one list; a numbered run is one from where it starts, and
     a list taken up again (data-ln) is the list it goes on from. `add` makes
     a new one: add(kind, level, start, look). */
  function dxLists(add,hp){
    var plain={bullet:1},runs={},named={};
    return {of:function(p,m){
      var L=p.lvl||0,look=dxPoint(p,hp(p)),q=look?L+JSON.stringify(look):'',
        k=p.list,nm,r;
      if(!listIsOrdered(k)){
        if(!plain[k+q]) plain[k+q]=look?add(k,L,0,look):add(k);
        return plain[k+q];
      }
      nm=p.ln?L+'|'+p.ln:'';
      r=nm&&m.n>1&&named[nm]||(m.n===m.first?null:runs[L]||{id:2,q:''});
      if(!r||r.q!==q) r={id:add(k,L,m.n,look),q:q};
      runs[L]=r;
      if(nm) named[nm]=r;
      return r.id;
    }};
  }
  /* what its words wear, as dxRuns starts with it, and what its paragraph's
     mark does (`hp` half points) */
  function dxPointWords(p){
    return p.list&&(p.wz||p.wc)
      ?{em:p.wz||1,color:p.wc?dxHex(p.wc):''}:null;
  }
  function dxPointMark(f,hp){
    return !f?'':(f.color?'<w:color w:val="'+f.color+'"/>':'')
      +(f.em!==1?'<w:sz w:val="'+Math.max(2,Math.round(hp*f.em))+'"/>':'');
  }
  /* ---- in ------------------------------------------------------------------ */
  /* numbering: numId -> {abstract, starts} ; abstract -> [fmt by level] */
  function dxiNumbering(doc){
    var abs={},nums={};
    if(!doc) return {abs:abs,nums:nums};
    [].forEach.call(doc.getElementsByTagNameNS(DXI_W,'abstractNum'),
      function(a){
      var id=dxiA(a,'abstractNumId'),lv=[],
        ours=/^4a56/i.test(dxiA(dxiKid(a,'nsid'),'val')||'');
      dxiKids(a,'lvl').forEach(function(l){
        var from=dxiA(dxiKid(l,'start'),'val'),
          ind=dxiKid(dxiKid(l,'pPr'),'ind');
        lv[+dxiA(l,'ilvl')||0]={fmt:dxiA(dxiKid(l,'numFmt'),'val')||'bullet',
          txt:dxiA(dxiKid(l,'lvlText'),'val')||'',
          start:from==null?1:+from||0,
          /* the paragraph style it is for */
          ps:dxiA(dxiKid(l,'pStyle'),'val')||'',
          /* its marker's look, and where a list of ours has it */
          rpr:dxiKid(l,'rPr'),
          at:ours&&dxiA(dxiKid(l,'lvlJc'),'val')==='right'
            ?{left:+dxiA(ind,'left')||0,gap:+dxiA(ind,'hanging')||0}:null,
          legal:dxiYes(dxiKid(l,'isLgl'))};
      });
      abs[id]=lv;
    });
    Array.prototype.forEach.call(doc.getElementsByTagNameNS(DXI_W,'num'),function(n){
      var id=dxiA(n,'numId'),o={abs:dxiA(dxiKid(n,'abstractNumId'),'val'),over:{}};
      dxiKids(n,'lvlOverride').forEach(function(ov){
        var so=dxiKid(ov,'startOverride');
        if(so) o.over[+dxiA(ov,'ilvl')||0]=+dxiA(so,'val')||1;
      });
      nums[id]=o;
    });
    return {abs:abs,nums:nums};
  }
  /* a bullet as Word writes it: the character, or its place in Symbol or
     Wingdings */
  var DXI_MARK=[['circle',/^[o\u25e6\u25cb]$/],
    ['square',new RegExp('^[\u25aa\u25a0\u25a1\u25fb\u25fc\u2751\u2752'
      +'\uf06e\uf06f\uf071\uf072\uf0a7\uf0a8\u00a7]$')],
    ['dash',/^[-\u2010-\u2014\u2212]$/],
    ['arrow',new RegExp('^[\u25b8\u25b6\u25ba\u2192\u2794\u27a2'
      +'\uf0d8\uf0e0\uf0e8\u00d8]$')],
    ['check',/^[\u2713\u2714\u2611\uf0fc\uf0fe\u00fc]$/]];
  function dxiListKind(lv){
    var k=DXI_LIST[lv.fmt]||'bullet';
    /* (what else is round a number is the point's own: dxiMarkWords) */
    if(k==='number'&&/^%\d\)$|%\d.*%\d\)$/.test(lv.txt)) return 'paren';
    if(k==='bullet') DXI_MARK.forEach(function(m){if(m[1].test(lv.txt)) k=m[0];});
    return k;
  }
  var DXI_LIST={decimal:'number',lowerLetter:'alpha',upperLetter:'alpha-upper',
    lowerRoman:'roman',upperRoman:'roman-upper',bullet:'bullet'};
  /* the marker's own words: those round a number ("Step #:"), or a symbol
     that is none of the kinds; '' for what the kind draws */
  function dxiMarkWords(lv,l,kind,theme){
    var t=lv.txt.trim(),n='%'+(l+1),c;
    if(DXI_LIST[lv.fmt]&&lv.fmt!=='bullet'){
      c=t.replace(n,'#');
      return t.indexOf(n)<0||/%\d/.test(c)||c===(kind==='paren'?'#)':'#.')
        ?'':paraLf(c);
    }
    c=kind==='bullet'?dxiSymWords(dxiFontOf(lv.rpr,theme),t).trim():'';
    return /^[\u2022\u00b7\u25cf\u2981\u2219\u26ab]?$/.test(c)
      ||/[\ue000-\uf8ff]/.test(c)?'':paraLm(c);
  }
  /* what every word of some markup says of one thing (a property of its
     style), '' where they differ or none says it */
  function dxiEvery(root,prop){
    var w=document.createTreeWalker(root,NodeFilter.SHOW_TEXT),n,e,x,all=null;
    while((n=w.nextNode())){
      if(!/[^\s\u200b\u0001]/.test(n.nodeValue)) continue;
      for(e=n.parentNode,x='';e&&e!==root&&!x;e=e.parentNode)
        x=(e.style&&e.style[prop])||'';
      if(all===null) all=x; else if(all!==x) return '';
    }
    return all||'';
  }
  /* A point's look, read into its paragraph's `at`: the marker's words,
     colour, size and place, from its level (`la`, dxiListAt's) and its
     paragraph's mark, which Word draws it as; and the size and colour all
     its words have and that mark too, which are the point's here. Gives
     back its words' markup. `c`: {mk, pt, ink, em, theme}, the mark's look
     (dxiLook), the size a word with none of its own has, the colour a
     word with none has, the size of the running text (points both), and
     the fonts' theme. */
  function dxiPoint(at,la,html,c){
    var lv=la.lv,k=paraDrawKind(at.list,at.lvl||0),
      t=dxiMarkWords(lv,la.lvl,k,c.theme),pr=lv.rpr,
      lc=dxiA(dxiKid(pr,'color'),'val')||'',lz=+dxiA(dxiKid(pr,'sz'),'val')/2,
      tc=document.createElement('template'),z,col,mc=c.mk.color,
      mz=c.mk.size||c.pt,wz=1,v;
    /* (`def`: what one that says nothing has) */
    function put(k,x,def){
      x=paraEm(x,k==='ls'?0.5:0,k==='ls'?3:24);
      if(x!=null&&Math.abs(x-def)>0.02) at[k]=x;
    }
    if(t) at[listIsOrdered(at.list)?'lf':'lm']=t;
    if(lv.at){
      put('li',(lv.at.left-lv.at.gap)/20/c.em,
        paraPos(at.lvl||0,at.list)-PARA_GAP);
      put('lg',lv.at.gap/20/c.em,PARA_GAP);
    }
    if(mc===c.ink||mc==='000000') mc='';
    tc.innerHTML=html;
    z=parseFloat(dxiEvery(tc.content,'fontSize'))||1;
    col=(dxHex(dxiEvery(tc.content,'color'))||'').toLowerCase();
    if(Math.abs(z-1)>0.035&&Math.abs(z*c.pt-mz)<0.3&&(v=paraEm(z,0.3,3))){
      at.wz=v;wz=z;dxiEms(tc.content,1/z);}
    if(mc&&col===mc){
      at.wc='#'+mc;
      $$('[style*="color"]',tc.content).forEach(function(x){
        if(x.style.color){x.style.color='';dxiBare(x);}});
    }
    /* the marker's own, where it is not the words' */
    lc=/^[0-9a-f]{6}$/i.test(lc)?lc.toLowerCase():lc==='auto'?c.ink||'000000':'';
    if(lc?lc!==(at.wc?mc:c.ink||'000000'):mc&&!at.wc) at.lc='#'+(lc||mc);
    v=(lz||mz)/(c.pt*(at.wz?wz:z));
    if(Math.abs(v-1)>0.04) put('ls',v,1);
    return at.wz||at.wc?tc.innerHTML:html;
  }
