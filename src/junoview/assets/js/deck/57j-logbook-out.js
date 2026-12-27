/* 57j-logbook-out.js: a logbook's contents page and its Word file.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Contents ----
     Word's table of contents: one line per heading, set in by its level,
     the page it is on at the right after a row of dots. It is paragraphs
     of the running text (data-st toch / toc1-3), so it flows, prints and
     goes into the .docx like any other words. Each line is a link to its
     page (a slide link), so a click in the show or the PDF goes there.
     Pressed again, anywhere, it is brought up to date in place, as Word's
     Update table is. The title is not a line of it, and with no heading
     to list nothing goes in the text. */
  var LB_TOC_LV={h1:1,h2:2,h3:3};
  /* where a new list goes: {at, before}, among the paragraphs `ps`. On the
     caret's empty line, before its paragraph when it is at the start, and
     after it anywhere else (always after a title) */
  function lbListSpot(tx,ps){
    var s=window.getSelection(),r=s&&s.rangeCount?s.getRangeAt(0):null;
    var cp=r?paraAt(tx,r.startContainer,r.startOffset):null;
    return {at:cp?ps.indexOf(cp):0,
      before:!!(cp&&!paraEmpty(cp)&&cp.getAttribute('data-st')!=='title'
        &&paraAtStart(cp,r.startContainer,r.startOffset))};
  }
  /* ...and the paragraphs `frag` put there (an empty line at the end of
     the text stays, under the list, to go on from) */
  function lbListPut(tx,frag,q,before){
    if(q&&paraEmpty(q)){tx.insertBefore(frag,q);if(q.nextSibling) q.remove();}
    else tx.insertBefore(frag,q?(before?q:q.nextSibling):null);
  }
  /* the paragraphs of a list being brought up to date: its heading and
     lines (`is`), and any of its lines (`line`) words typed in the middle
     parted from them. The words stay, and so does another list. */
  function lbListOld(ps,is,line){
    var f=-1;
    ps.some(function(p,k){
      if(is.test(p.getAttribute('data-st')||'')) f=k;
      return f>=0;
    });
    if(f<0) return [];
    var out=[ps[f]],k=f+1,st;
    for(;k<ps.length;k++){
      st=ps[k].getAttribute('data-st')||'';
      if(line.test(st)) out.push(ps[k]);
      else if(is.test(st)) break;
    }
    return out;
  }
  /* ...with `frag` in its place */
  function lbListSwap(tx,frag,old){
    tx.insertBefore(frag,old[0]);
    old.forEach(function(p){p.remove();});
  }
  /* the caret after a list just put in (paragraphs whose data-st `re`
     matches), so what is typed next is under it */
  function lbListAfter(tx,re){
    var all=paraEls(tx),end=-1;
    all.forEach(function(p,k){if(re.test(p.getAttribute('data-st')||'')) end=k;});
    if(end>=0&&all[end+1]) lbCaretTo(end+1,0);
    else if(end>=0) lbCaretTo(end,(all[end].textContent||'').length);
  }
  function lbTocInsert(){
    var tx=lbEnsureEditor();
    if(!tx) return;
    flushTextEdits();
    var ps=paraEls(tx);
    /* where it goes: the contents already there, or where the caret is */
    var first=-1;
    ps.forEach(function(p,k){
      if(/^toc/.test(p.getAttribute('data-st')||'')&&first<0) first=k;});
    var spot=first<0?lbListSpot(tx,ps):null;
    var found=0;
    /* every section's headings, in order, each with the page it is on:
       the live section's from its column, the others' from their own
       layouts */
    function build(pages){
      var out=[],heads=[];
      lbSecList().forEach(function(r){
        if(r.id===tx._lbKey){
          paraEls(tx).forEach(function(p,k){
            var st=p.getAttribute('data-st')||'';
            if(LB_TOC_LV[st]&&!/^toc/.test(st))
              heads.push({pg:pages?pages[k]:0,lv:LB_TOC_LV[st],st:st,
                t:valSubst(p.textContent||'').replace(/\u200b/g,'').trim()});
          });
          return;
        }
        var fl=lbFlowOf(r.id),ps=parasFrom(fl,fl.text,fl.html||'');
        var pp=pages?(lbLayoutOf(r.id).pp||[]):[];
        ps.forEach(function(p,k){
          if(LB_TOC_LV[p.st])
            heads.push({pg:pages?r.at+Math.min(r.n-1,pp[k]||0):0,
              lv:LB_TOC_LV[p.st],st:p.st,
              t:valSubst(paraPlain(p.h)).replace(/\u200b/g,'').trim()});
        });
      });
      /* a logbook that numbers its headings lists them numbered */
      if(pres.lbhn&&typeof refHeadNo==='function'){
        var hc=[0,0,0];
        heads.forEach(function(h){
          if(!/^h[123]$/.test(h.st||'')) return;
          h.t=refHeadNo(hc,h.st)+'\u2002'+h.t;
        });
      }
      found=heads.length;
      out.push('<p data-st="toch">Contents</p>');
      heads.forEach(function(h){
        var pg=h.pg,s2=pres.slides[pg]||pres.slides[0];
        var sid=s2&&s2.sid?String(s2.sid):'';
        var label=esc(h.t||'(empty heading)');
        out.push('<p data-st="toc'+h.lv+'">'
          +(sid?'<a data-sid="'+esc(sid)+'">'+label+'</a>':label)
          +(pages?esc(lbPageNoOf(pg).text):'0')+'</p>');
      });
      return out.join('');
    }
    function put(html){
      var cur2=paraEls(tx),old=lbListOld(cur2,/^toc/,/^toc[123]$/);
      var tpl=document.createElement('template');tpl.innerHTML=html;
      edOp(tx,function(){
        if(old.length) lbListSwap(tx,tpl.content,old);
        else lbListPut(tx,tpl.content,cur2[spot.at],spot.before);
      });
      paraDecorate(tx);
    }
    if(typeof ensureSids==='function') ensureSids();
    var html0=build(null);
    if(!found&&first<0){
      toast('There are no headings to list. Give some lines a heading style '
        +'first (Home › Styles)',6000);
      return;
    }
    /* written twice, taken back in one (with whatever the settle between
       them changes: a picture's line, a list that follows) */
    histHeld++;
    try{
      edOneStep(tx,function(){
        put(html0);
        /* the pages, once the contents are in: they push the text on */
        var d2=lbLive();
        if(d2) lbSettle(d2,false);
        tx=lbTx()||tx;
        put(build(lbParaPages(tx)));
      });
    }finally{histHeld--;}
    if(first<0) lbListAfter(tx,/^toc/);
    if(tx.__jvFlush) tx.__jvFlush();
    markDirty();
    lbSettleSoon(0);
    toast(first<0?'Contents added — press Contents again to bring it up to date'
      :'Contents brought up to date',5000);
  }
  /* ---- Lists of figures and of tables ----
     As Contents is: paragraphs of the running text (lofh/lof for the
     figures, loth/lot for the tables), each line a numbered caption
     ("Figure 2  Sea ice in September ..... 4") linking to its page, put
     where the caret is and brought up to date in place when pressed
     again. What counts is what the captions count (capKind): pictures and
     charts are figures, a table is a table. */
  var LB_LIST={
    figure:{h:'lofh',l:'lof',head:'Figures',word:'Figure',door:'List of figures',
      what:'a picture or a chart'},
    table:{h:'loth',l:'lot',head:'Tables',word:'Table',door:'List of tables',
      what:'a table'}};
  function lbListInsert(kind){
    var K=LB_LIST[kind],tx=lbEnsureEditor();
    if(!K||!tx) return;
    flushTextEdits();
    var ps=paraEls(tx),first=-1;
    ps.forEach(function(p,k){
      var st=p.getAttribute('data-st')||'';
      if((st===K.h||st===K.l)&&first<0) first=k;
    });
    var spot=first<0?lbListSpot(tx,ps):null;
    function items(){
      if(typeof refIndex!=='function') return [];
      refOpenMemo=null;refIdxMemo=null;
      var w=refIndex().open,list=(w&&w.list)||[];
      return list.filter(function(t){return t.kind===kind&&t.n>0;})
        .sort(function(a,b){return a.n-b.n;});
    }
    function build(paged){
      var out=['<p data-st="'+K.h+'">'+esc(K.head)+'</p>'],its=items();
      its.forEach(function(t){
        var inTx=paged&&t.loc&&t.loc.pi!=null,
          s2=pres.slides[inTx?refPageOf(t)-1:t.si]||pres.slides[t.si],
          sid=s2&&s2.sid?String(s2.sid):'';
        /* the caption's own words: a picture's file name is not its
           caption, and a caption of only its number lists as "Figure 2" */
        var a=s2&&t.loc?(s2.annots||[])[t.loc.i]:null,ci=a?capOfFig(s2,a):-1;
        var words=ci>=0?refPlain(s2.annots[ci].html||s2.annots[ci].text)
          :t.loc&&t.loc.pi!=null?refWords(t):'';
        var label=esc(K.word+' '+t.n+(words?'\u2002'+words:''));
        var pg=paged?lbPageNoOf((refPageOf(t)||((t.si|0)+1))-1).text:0;
        out.push('<p data-st="'+K.l+'">'
          +(sid?'<a data-sid="'+esc(sid)+'">'+label+'</a>':label)+esc(String(pg))+'</p>');
      });
      return out.join('');
    }
    function put(html){
      var cur2=paraEls(tx),
        old=lbListOld(cur2,new RegExp('^'+K.l+'h?$'),new RegExp('^'+K.l+'$'));
      var tpl=document.createElement('template');tpl.innerHTML=html;
      edOp(tx,function(){
        if(old.length) lbListSwap(tx,tpl.content,old);
        else lbListPut(tx,tpl.content,cur2[spot.at],spot.before);
      });
      paraDecorate(tx);
    }
    if(first<0&&!items().length){
      toast('There is nothing to list yet. '+(kind==='table'?'Click in ':'Select ')
        +K.what+' and press Insert caption first',6000);
      return;
    }
    if(typeof ensureSids==='function') ensureSids();
    /* written twice, taken back in one, as Contents is */
    histHeld++;
    try{
      edOneStep(tx,function(){
        put(build(false));
        var d2=lbLive();
        if(d2) lbSettle(d2,false);
        tx=lbTx()||tx;
        put(build(true));
      });
    }finally{histHeld--;}
    /* the caret after the list, as after anything typed, so a second
       list goes in under the first */
    if(first<0) lbListAfter(tx,kind==='table'?/^lot/:/^lof/);
    if(tx.__jvFlush) tx.__jvFlush();
    markDirty();
    lbSettleSoon(0);
    toast(first<0?(K.door+' added — press it again to bring it up to date')
      :(K.door+' brought up to date'),5000);
  }
  /* the page each paragraph of the live column starts on */
  function lbParaPages(tx){
    var d2=lbLive();
    tx=tx||lbTx();
    if(!d2||!tx) return null;
    var c=d2._lb,top=tx.getBoundingClientRect().top,pitch=c.pitch,sc=c.k;
    /* the deck's page, in the section's own run */
    return paraEls(tx).map(function(p){
      var L=lbLines(p,top,sc);
      return c.at0+Math.max(0,Math.min(c.n-1,Math.floor(L.m/pitch)));
    });
  }
  /* ---- The Word file (.docx) ----
     A logbook goes to Word as a document Word itself paginates: the
     running text as real paragraphs (Title, Subtitle, Heading 1-3, Quote,
     with Word's own style names so its navigation pane and contents work
     on it), bullets and numbers as Word lists, bold, italic, underline,
     strikethrough, super- and subscript, colours, sizes and links on the
     words, page breaks, equations as Word's own maths with their numbers,
     each page's pictures and figures as pictures placed on their page and
     wrapped the way they wrap here (Square, Top and bottom, Behind, In
     front), the margins, the page size and orientation, and the header and
     footer with Word's own page-number field. What a Word file has no
     place for is counted and said, never dropped silently. The zip is
     pptx.js's (STORE, fixed dates), so the same logbook writes the same
     bytes. */
  var DX_W='http://schemas.openxmlformats.org/wordprocessingml/2006/main';
  var DX_R='http://schemas.openxmlformats.org/officeDocument/2006/relationships';
  var DX_REL='http://schemas.openxmlformats.org/package/2006/relationships';
  var DX_XML='<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n';
  var DX_EMU_MM=36000;
  function dxEsc(s){
    return String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;')
      .replace(/>/g,'&gt;').replace(/"/g,'&quot;')
      .replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g,'');
  }
  /* alt text: a line break in an attribute is read as a space unless it
     is written as an entity */
  function dxDescr(t){return dxEsc(t||'').replace(/\n/g,'&#10;');}
  function dxTw(mm){return Math.round(mm*56.6929);}
  /* a colour as Word's six hex digits, or '' */
  function dxHex(c){
    c=String(tokVal(c)||c||'').trim();
    var m=/^#([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(c);
    if(m){
      var h=m[1];
      if(h.length===3) h=h.replace(/(.)/g,'$1$1');
      return h.toUpperCase();
    }
    m=/^rgba?\((\d+),\s*(\d+),\s*(\d+)/i.exec(c);
    if(m) return [m[1],m[2],m[3]].map(function(v){
      return ('0'+(+v).toString(16)).slice(-2);}).join('').toUpperCase();
    return '';
  }
  /* the runs of one paragraph's markup. `cx` gathers what the runs point
     at: links, and the footnotes, comments and tracked changes a
     logbook's words carry; `f0` is the formatting the runs start with (a
     header row's bold) */
  function dxRuns(html,base,cx,f0){
    if(!cx.links&&cx.rels) cx=cx.rels;   /* an older caller's {links, imgs} */
    var t=document.createElement('template');t.innerHTML=String(html||'');
    var out='';
    function rpr(f){
      var x='';
      if(f.font) x+='<w:rFonts w:ascii="'+dxEsc(f.font)+'" w:hAnsi="'
        +dxEsc(f.font)+'"/>';
      if(f.b) x+='<w:b/><w:bCs/>';
      if(f.i) x+='<w:i/><w:iCs/>';
      if(f.s) x+='<w:strike/>';
      if(f.color) x+='<w:color w:val="'+f.color+'"/>';
      x+=dxFxSpacing(f.tfx,base*(cx.szk||1)*(f.em||1));
      if(f.em&&Math.abs(f.em-1)>0.01)
        x+='<w:sz w:val="'+Math.max(2,Math.round(base*(cx.szk||1)*f.em*2))+'"/>';
      if(f.hl) x+='<w:shd w:val="clear" w:color="auto" w:fill="'+f.hl+'"/>';
      if(f.u) x+='<w:u w:val="single"/>';
      if(f.va) x+='<w:vertAlign w:val="'+f.va+'"/>';
      x+=dxFxRun(f.tfx);
      if(f.link) x='<w:rStyle w:val="Hyperlink"/>'+x;
      /* a change of look, Word's own: what the run looked like, last */
      if(f.fc&&cx.rev) x+='<w:rPrChange w:id="'+(cx.rev.n++)+'" w:author="'
        +dxEsc(f.fc.who)+'"'+(f.fc.iso?' w:date="'+f.fc.iso+'"':'')+'>'
        +(rpr(f.fc.old)||'<w:rPr/>')+'</w:rPrChange>';
      return x?'<w:rPr>'+x+'</w:rPr>':'';
    }
    /* the look of a change's words before it (data-was): its first words'
       own tags, over what they are in */
    function fcOld(html,f){
      var o={},k;
      for(k in f) if(k!=='fc') o[k]=f[k];
      var t=document.createElement('template');t.innerHTML=String(html||'');
      var w=document.createTreeWalker(t.content,NodeFilter.SHOW_TEXT),n,up=[];
      while((n=w.nextNode())&&!n.nodeValue.trim()){}
      for(var e=n&&n.parentNode;e&&e.nodeType===1;e=e.parentNode) up.unshift(e);
      up.forEach(function(e){
        var tg=e.tagName.toLowerCase();
        if(tg==='b'||tg==='strong') o.b=1;
        if(tg==='i'||tg==='em') o.i=1;
        if(tg==='u') o.u=1;
        if(tg==='s') o.s=1;
        if(tg==='sup') o.va='superscript';
        if(tg==='sub') o.va='subscript';
        if(e.style&&e.style.color) o.color=dxHex(e.style.color)||o.color;
        if(e.style&&/em$/.test(e.style.fontSize||''))
          o.em=(o.em||1)*parseFloat(e.style.fontSize);
        if(e.getAttribute('data-hl')==='1'&&e.style)
          o.hl=dxHex(e.style.backgroundColor)||o.hl;
        if(e.getAttribute('data-font')) o.font=fontPpt(e.getAttribute('data-font'));
      });
      return o;
    }
    /* a field of ours: its code kept where Word does not show it, what it
       reads as its result (an empty result: a label). A deleted one has
       Word's names for deleted code and words. */
    function field(code,res,f){
      var rp=rpr(f),it=f.del?'w:delInstrText':'w:instrText',tt=f.del?'w:delText':'w:t';
      out+='<w:r>'+rp+'<w:fldChar w:fldCharType="begin"/></w:r><w:r>'+rp
        +'<'+it+' xml:space="preserve"> ADDIN JUNOVIEW.'+code
        +' </'+it+'></w:r>';
      if(res!=null) out+='<w:r>'+rp+'<w:fldChar w:fldCharType="separate"/></w:r>'
        +'<w:r>'+rp+'<'+tt+' xml:space="preserve">'+dxEsc(res)+'</'+tt+'></w:r>';
      out+='<w:r>'+rp+'<w:fldChar w:fldCharType="end"/></w:r>';
    }
    function txt(v,f){
      /* a named value as what it says */
      v=valSubst(v);
      /* a formula is Word's own maths; one it has no maths for stays the
         LaTeX it was written in, which typesets here again */
      if(!f.del&&!f.va&&cx.eq&&(v.indexOf('$')>=0||/\\[(\[]/.test(v))){
        var fs=omFind(v,false),atM=0,anyM=false;
        fs.forEach(function(q){
          var m0=omDocx(q.tex,q.d,f,base*(cx.szk||1),q.d?cx.eq.no:'',
            q.d?cx.eq.lbl:'');
          if(!m0) return;
          anyM=true;
          var pre=v.slice(atM,q.at),post=v.slice(q.end);
          if(q.d){cx.eq.no='';if(cx.eq.lbl){cx.lbl='';cx.eq.lbl='';}}
          if(pre){
            if(q.d) pre=pre.replace(/\s+$/,'');
            if(out.slice(-13)==='<w:br/></w:r>') pre=pre.replace(/^ +/,'');
            if(pre) txt(pre,f);
            /* a display formula among words is on a line of its own */
            if(q.d&&pre.trim()) out+='<w:r><w:br/></w:r>';
          }
          out+=m0;
          if(q.d&&post.trim()) out+='<w:r><w:br/></w:r>';
          atM=q.end;
        });
        if(anyM){
          var rest=v.slice(atM);
          if(out.slice(-13)==='<w:br/></w:r>') rest=rest.replace(/^ +/,'');
          if(rest.trim()||!/<\/m:oMathPara>/.test(out)) txt(rest,f);
          return;
        }
      }
      /* a reference reads in Word as it reads here, its token kept in a
         field (ADDIN JUNOVIEW.REF), so a .docx opened again here has the
         reference back, not its number; a \label never shows */
      if(v.indexOf('\\')>=0&&typeof refSubst==='function'){
        if(v.indexOf('\\label')>=0) v=v.replace(new RegExp(LABEL_RE.source,'g'),'');
        var rre=new RegExp(REF_RE.source,'g'),at0=0,mr,any=false;
        while((mr=rre.exec(v))){
          any=true;
          if(mr.index>at0) txt(v.slice(at0,mr.index),f);
          field('REF '+dxEsc(mr[0]),refSubst(mr[0],null),f);
          at0=mr.index+mr[0].length;
        }
        if(any){if(at0<v.length) txt(v.slice(at0),f);return;}
      }
      /* a citation reads in Word as it reads here, its key kept in a
         field Word does not show (ADDIN JUNOVIEW.CITE), so a .docx opened
         again here has the citation back, not its number */
      if(cx.cmap&&(v.indexOf('[@')>=0||v.indexOf('\\cite')>=0)){
        var re=new RegExp(CITE_RE.source,'g'),at=0,m;
        while((m=re.exec(v))){
          if(m.index>at) txt(v.slice(at,m.index),f);
          field('CITE '+dxEsc(m[0]),citeSubst(m[0],cx.cmap),f);
          at=m.index+m[0].length;
        }
        if(at<v.length) txt(v.slice(at),f);
        return;
      }
      v.split(/(\t|\n|\u00ad)/).forEach(function(seg){
        if(!seg) return;
        var r='<w:r>'+rpr(f);
        if(seg==='\t') r+='<w:tab/>';
        else if(seg==='\n') r+='<w:br/>';
        else if(seg==='\u00ad') r+='<w:softHyphen/>';
        else if(f.del) r+='<w:delText xml:space="preserve">'+dxEsc(seg)+'</w:delText>';
        else r+='<w:t xml:space="preserve">'+dxEsc(seg)+'</w:t>';
        r+='</w:r>';
        out+=r;
      });
    }
    function walk(n,f){
      for(var c=n.firstChild;c;c=c.nextSibling){
        if(c.nodeType===3){txt(String(c.nodeValue).replace(/​/g,''),f);continue;}
        if(c.nodeType!==1) continue;
        var tg=c.tagName.toLowerCase(),g={};
        for(var k in f) g[k]=f[k];
        if(tg==='br'){out+='<w:r>'+rpr(f)+'<w:br/></w:r>';continue;}
        /* a footnote's mark, its note in footnotes.xml */
        if(tg==='sup'&&c.getAttribute('data-fn')&&cx.fn){
          var fid=cx.fn.length+1;
          cx.fn.push({id:fid,t:(typeof lbFnText==='function')?lbFnText(c.getAttribute('data-fn')):''});
          out+='<w:r><w:rPr><w:rStyle w:val="FootnoteReference"/></w:rPr>'
            +'<w:footnoteReference w:id="'+fid+'"/></w:r>';
          continue;
        }
        /* an endnote's mark or a note's number, as Word shows it */
        if(tg==='sup'&&c.getAttribute('data-en')){
          if(!cx.en) cx.en=(typeof lbEnNumbers==='function')?lbEnNumbers():{};
          var en=cx.en[c.getAttribute('data-en')];
          if(en) field('EN '+dxEsc(c.getAttribute('data-en')),lbEnRoman(en),
            {va:'superscript',del:f.del});
          continue;
        }
        /* a comment's words, the comment in comments.xml */
        if(tg==='span'&&c.getAttribute('data-cm')&&cx.cm&&cx.cmts){
          var cm=cx.cmts[c.getAttribute('data-cm')];
          if(cm){
            var cid=cx.cm.length;
            cx.cm.push({id:cid,c:cm});
            out+='<w:commentRangeStart w:id="'+cid+'"/>';
            walk(c,g);
            out+='<w:commentRangeEnd w:id="'+cid+'"/><w:r><w:rPr><w:rStyle '
              +'w:val="CommentReference"/></w:rPr><w:commentReference w:id="'
              +cid+'"/></w:r>';
            continue;
          }
        }
        /* words given a new look with changes tracked (57q) */
        if(tg==='span'&&c.getAttribute('data-fc')&&cx.rev){
          var fv=String(c.getAttribute('data-fc')),ft=+(fv.slice(1).split(':')[0])||0;
          g.fc={who:fv.split(':')[1]||'Junoview',old:fcOld(c.getAttribute('data-was'),f),
            iso:ft?new Date(ft).toISOString().replace(/\.\d+Z$/,'Z'):''};
          walk(c,g);
          continue;
        }
        /* a tracked change, Word's own */
        if((tg==='ins'||tg==='del')&&cx.rev){
          var who=c.getAttribute('data-a')||'Junoview',when=+c.getAttribute('data-t')||0;
          var iso=when?new Date(when).toISOString().replace(/\.\d+Z$/,'Z'):'';
          var keep=out;out='';
          if(tg==='del') g.del=1;
          walk(c,g);
          out=keep+'<w:'+tg+' w:id="'+(cx.rev.n++)+'" w:author="'+dxEsc(who)+'"'
            +(iso?' w:date="'+iso+'"':'')+'>'+out+'</w:'+tg+'>';
          continue;
        }
        /* a bookmark's first words begin it, its last end it */
        var bmN=tg==='span'&&cx.bm?lbBmOk(c.getAttribute('data-bm')):'';
        if(bmN) out+=lbBmDxStart(cx,bmN);
        var toN=tg==='a'?lbToOk(c.getAttribute('data-to')):'';
        if(toN){
          g.link=1;g.color='';
          var keep3=out;out='';
          walk(c,g);
          out=keep3+'<w:hyperlink w:anchor="'+dxEsc(lbBmDxAnchor(toN))+'">'+out
            +'</w:hyperlink>';
          continue;
        }
        if(tg==='b'||tg==='strong') g.b=1;
        if(tg==='i'||tg==='em') g.i=1;
        if(tg==='u') g.u=1;
        if(tg==='s') g.s=1;
        if(tg==='sup') g.va='superscript';
        if(tg==='sub') g.va='subscript';
        if(c.style&&c.style.color) g.color=dxHex(c.style.color)||g.color;
        if(tg==='font'&&c.getAttribute('color'))
          g.color=dxHex(c.getAttribute('color'))||g.color;
        if(c.style&&/em$/.test(c.style.fontSize||''))
          g.em=(g.em||1)*parseFloat(c.style.fontSize);
        if(c.getAttribute&&c.getAttribute('data-hl')==='1'&&c.style)
          g.hl=dxHex(c.style.backgroundColor)||g.hl;
        /* a word style's look, written out on the run */
        var csD=(tg==='span'&&c.getAttribute&&c.getAttribute('data-cs'))
          ?tstyleDef(c.getAttribute('data-cs')):null;
        if(csD){
          ['b','i','u'].forEach(function(k){
            if(csD[k]!==undefined) g[k]=csD[k]?1:0;});
          if(csD.color) g.color=dxHex(tokVal(csD.color))||g.color;
          if(csD.bg) g.hl=dxHex(tokVal(csD.bg))||g.hl;
          if(csD.size>0) g.em=(g.em||1)*csD.size;
          if(csD.font) g.font=fontPpt(csD.font);
        }
        /* words with effects of their own, over what they are in */
        var tfW=tg==='span'?c.getAttribute('data-tfx'):'';
        if(tfW){
          g.tfx={};
          [f.tfx||{},tfxParse(tfW)].forEach(function(o){
            Object.keys(o).forEach(function(k){g.tfx[k]=o[k];});});
        }
        /* and a font of some words' own */
        var dfW=tg==='span'?String(c.getAttribute('data-font')||''):'';
        if(dfW) g.font=fontPpt(dfW);
        if(tg==='a'&&c.getAttribute('href')){
          var id='rIdL'+(cx.links.length+1);
          cx.links.push({id:id,url:c.getAttribute('href')});
          g.link=1;g.color='';
          var keep2=out;out='';
          walk(c,g);
          out=keep2+'<w:hyperlink r:id="'+id+'">'+out+'</w:hyperlink>';
          continue;
        }
        /* words a handout leaves blank, in a content control */
        var hhW=tg==='span'&&c.getAttribute('data-hh')==='1',keepH=out;
        if(hhW) out='';
        walk(c,g);
        if(hhW) out=keepH+hohDocx(out);
        if(bmN) out+=lbBmDxEnd(cx,bmN);
      }
    }
    /* a heading's or an equation's label, an empty field at the
       paragraph's start (cx.lbl, set by the paragraph's writer) */
    /* an equation's label is on the equation (omDocx) */
    if(cx.lbl&&cx.eq&&cx.eq.lbl&&omFind(plainOf(String(html||'')
        .replace(/<br\s*\/?>/gi,'\n')),false).some(function(q){
        return q.d&&omKnown(figSubst(q.tex,null),true);})) cx.lbl='';
    if(cx.lbl){field('LABEL '+dxEsc(cx.lbl),null,f0||{});cx.lbl='';}
    walk(t.content,f0||{});
    return out;
  }
  var DX_STYLE={title:'Title',subtitle:'Subtitle',h1:'Heading1',
    h2:'Heading2',h3:'Heading3',quote:'Quote',pre:'CodeBlock',toch:'TOCHeading',
    toc1:'TOC1',toc2:'TOC2',toc3:'TOC3',
    bibh:'BibliographyHeading',bib:'Bibliography'};
  /* endnotes, and the lists of figures and of tables */
  DX_STYLE.enh='TOCHeading';DX_STYLE.en='EndnoteText';
  DX_STYLE.lofh='TOCHeading';DX_STYLE.loth='TOCHeading';
  DX_STYLE.lof='TableofFigures';DX_STYLE.lot='TableofFigures';
  /* ...and the list of abbreviations' heading */
  DX_STYLE.abbh='TOCHeading';
  DX_STYLE.tcap='Caption';
  var DX_JC={c:'center',r:'right',j:'both'};
  /* the image bytes of an object on a page, as Word takes them (PNG,
     JPEG, GIF) -- a picture of another type drawn into a PNG first */
  /* An object as the PowerPoint file has it (pptxItems), or null for one
     that is several things there */
  function dxItem(o,s,orig){
    var its=[],was=paintSlide;
    paintSlide=s;flipForce=null;
    try{its=pptxItems(Object.assign({},s,{annots:[Object.assign({},o,
      {priv:0,fit:''})]}),{skipped:0,cropped:0,maths:0,exits:0,
      orig:orig||{}},slideLook(s),null);}catch(e){its=[];}
    paintSlide=was;
    return its.length===1?its[0]:null;
  }
  /* A picture or a figure: its box in its own shape, its crop, turn,
     mirroring, corrections and shadow. null for a figure that is more than
     one picture. */
  function dxPicItem(o,s,orig){
    var it=dxItem(o,s,orig);
    return it&&it.t==='image'&&it.src?it:null;
  }
  /* A shape, a line or a drawing: its box (EMU), turn and mirroring, and
     its outline, fill, line and shadow, as pptx.js writes them for both.
     rel(uri) takes in the picture one is filled with. */
  function dxShapeLook(o,s,orig,rel){
    var it=dxItem(o,s,orig),mm=pageOf(s).mm;
    if(!it) return null;
    if(it.fp&&it.fp.k==='pic') it.fp._rid=rel(it.fp.src);
    return JunoPptx._shape(it,{wEmu:mm[0]*DX_EMU_MM,hEmu:mm[1]*DX_EMU_MM,
      hPt:mm[1]/25.4*72});
  }
  function dxPicture(o,orig){
    var src='';
    if(o.k==='image'){
      src=picSrc(o,null);   /* in the paper's colours */
      src=(orig&&orig[src])||src;
    }
    else if(o.k==='cell'){
      var it=o.ref?resolveRef(o.ref):null;
      var node=it?framePart(it.ns,o.part):null;
      var img=node?node.querySelector('img'):null;
      if(img&&img.src) src=img.src;
      else src=plotPicture(node,orig);
    }
    return dxPng(src);
  }
  /* a data address in a kind Word opens, the way up it is shown */
  function dxPng(src){
    if(!/^data:image\//.test(src)) return Promise.resolve(null);
    var m=/^data:(image\/[a-z+.-]+)/i.exec(src),mime=(m?m[1]:'').toLowerCase();
    if(mime==='image/png'||mime==='image/jpeg'||mime==='image/jpg'
       ||mime==='image/gif') return picUpright(src);
    /* a drawing as sharp as a page shows it, not a pixel a unit */
    if(mime==='image/svg+xml') return mmdPng(src).then(function(u){return u||null;});
    return new Promise(function(res){
      var im=new Image();
      im.onload=function(){
        try{
          var cv=document.createElement('canvas');
          cv.width=im.naturalWidth||800;cv.height=im.naturalHeight||600;
          cv.getContext('2d').drawImage(im,0,0,cv.width,cv.height);
          res(cv.toDataURL('image/png'));
        }catch(e){res(null);}
      };
      im.onerror=function(){res(null);};
      im.src=src;
    });
  }
  function dxBytes(uri){
    var m=/^data:([^;,]+)(;base64)?,(.*)$/.exec(uri);
    if(!m) return null;
    var bin=m[2]?atob(m[3]):decodeURIComponent(m[3]);
    var b=new Uint8Array(bin.length);
    for(var i=0;i<bin.length;i++) b[i]=bin.charCodeAt(i);
    var ext={'image/png':'png','image/jpeg':'jpeg','image/jpg':'jpeg',
      'image/gif':'gif'}[m[1].toLowerCase()]||'png';
    return {bytes:b,ext:ext};
  }
  /* what its words keep clear of past its own box: the rest of its frame,
     its caption, the corners of a turned one. A picture on its side takes
     less across than its box, which is less than nothing here. */
  function dxRoomXml(emu){
    return '<wp:effectExtent l="'+(emu.l||0)+'" t="'+(emu.t||0)+'" r="'
      +(emu.r||0)+'" b="'+(emu.b||0)+'"/>';
  }
  /* how the words go round an object on its page, and what they keep clear
     of there (lbOutline's): a caption goes with the figure it is against */
  function dxRoom(s,o){
    var w=lbWrapOf(o),of=w==='inline'?-1:figOfCap(s,o),f=of>=0?s.annots[of]:null,
      fw=f&&!f.hide?lbWrapOf(f):'',q;
    if(fw==='square'||fw==='tb'){
      q=lbOutline(s,f);
      if(lbCapBox(s,f,q.t,q.b)) return {wrap:fw,side:f.wside,q:lbClear(s,f)};
    }
    return {wrap:w,side:o.wside,q:w==='inline'?lbOutline(s,o):lbClear(s,o)};
  }
  /* Where the words over an object end, in mm down its page. Word sets a
     line under an object when the line and the space after its paragraph do
     not both fit over it; the page here asks for the line alone. So Word is
     told the place between the line over it (`rows`, lbMeasure's) and the
     one that does not fit, with a little to spare, as Word's lines are not
     to a hair as tall. `after(i)` is the space after paragraph i. */
  function dxOver(top,pg,rows,after){
    var at=top-LB_GAP_MM,over=null,next=null,sp=1;
    rows.forEach(function(r){
      if(r.pg===pg&&r.b<=at+0.3){over=r;next=null;}
      else if(!next&&over) next=r;});
    if(!over) return {at:at};
    var end=over.b+(over.last?after(over.i):0),
      to=Math.max(end+sp,next?Math.min(at,end+next.b-next.t-sp):at);
    /* no room for that space at all: the paragraph is given less */
    return to>top?{at:top,i:over.i,sa:Math.max(0,top-sp-over.b)}:{at:to};
  }
  function dxAnchor(p,n,rid,emu,graphic){
    var behind=p.wrap==='behind'?1:0,wrap;
    if(p.wrap==='tb') wrap='<wp:wrapTopAndBottom/>';
    else if(p.wrap==='behind'||p.wrap==='front') wrap='<wp:wrapNone/>';
    else wrap='<wp:wrapSquare wrapText="'+(p.wside==='l'?'left'
      :p.wside==='r'?'right':p.wside==='big'?'largest':'bothSides')+'"/>';
    var gap=Math.round(LB_GAP_MM*DX_EMU_MM);
    return '<w:r><w:drawing><wp:anchor distT="'+(emu.top==null?gap:emu.top)
      +'" distB="'+gap+'" distL="'+gap+'" distR="'+gap
      +'" simplePos="0" relativeHeight="'
      +(251658240+n)+'" behindDoc="'+behind+'" locked="0" layoutInCell="1"'
      +' allowOverlap="1"><wp:simplePos x="0" y="0"/>'
      +'<wp:positionH relativeFrom="page"><wp:posOffset>'+emu.x
      +'</wp:posOffset></wp:positionH><wp:positionV relativeFrom="page">'
      +'<wp:posOffset>'+emu.y+'</wp:posOffset></wp:positionV>'
      +'<wp:extent cx="'+emu.w+'" cy="'+emu.h+'"/>'
      +dxRoomXml(p.wrap==='behind'||p.wrap==='front'?{}:emu)+wrap
      +(graphic||dxPicXml(n,rid,emu,p.alt))+'</wp:anchor></w:drawing></w:r>';
  }
  /* A shape, a line or a drawing is written as Word's own shape (wps): how
     it looks (`L`, dxShapeLook's), and its words if it has any. `cx` and
     `base` are dxRuns': what the words' links point into, and the size
     sizes are written against. */
  var DX_WPS='http://schemas.microsoft.com/office/word/2010/wordprocessingShape';
  var DX_FACE='IBM Plex Sans';   /* what a box with no typeface is drawn in */
  function dxShapeXml(o,s,n,L,cx,base){
    var col=strokeCol(o,s),pg=pageOf(s);
    var sg=o.k==='rect'||o.k==='text'
      ?shpPptx(o,{x:0,y:0,w:o.w||10,h:o.h||o.fh||10},s):null;
    var glyph=!!(sg&&sg.text);
    /* its words, at their size, in the shape's own colour of words: none
       is said for the ink of a light page, which is Word's own */
    var words=glyph?sg.text.text:(isShapeText(o)?String(o.text||''):'');
    var txbx='';
    if(words.trim()){
      var look=slideLook(s),ink=dxHex(glyph?col:(o.color||shpInk(o,s)
        ||(o.style&&isHeadingStyle(o.style)?look.heading
          :look.light?'':look.ink)));
      var hp=Math.max(2,Math.round((glyph?sg.text.sizePct:(o.size||2.6))
        /100*pg.mm[1]/25.4*72*2));
      var jc=glyph?'center':(o.align==='right'?'right':o.align==='center'
        ?'center':o.align==='justify'?'both':'left');
      /* each line with its own bold, colours, links and list marker; a
         picture's caption in Word's style for one */
      var ps=glyph?[paraNew({},esc(words))]:parasFrom(o,words,o.html||''),
        mk=parasMarks(ps),listed=false,lists={},cap=!glyph&&!!o.capOf,
        f0={em:hp/2/base/(cap?DX_ST_SZ.tcap:1),
          color:ink,b:glyph||o.b,i:o.i,u:o.u,s:o.strike,
          font:fontPpt((!glyph&&o.font)||look.font)
            ||(cx.font===DX_FACE?'':DX_FACE),
          tfx:!glyph&&tfxHas(o)?tfxOf(o):null};
      function tw(em){return Math.round(em*hp*10);}
      /* the Word list a paragraph is in: one for each kind of plain marker,
         and one from where each numbered run starts */
      function list(p,m){
        var L=p.lvl||0,k=listIsOrdered(p.list)?L:p.list;
        if(k===L?m.n===m.first||!lists[L]:!lists[k])
          lists[k]=k===L?cx.newNum(p.list,L,m.n)
            :k==='bullet'?1:cx.newNum(k);
        return '<w:numPr><w:ilvl w:val="'+L+'"/><w:numId w:val="'+lists[k]
          +'"/></w:numPr>';
      }
      var left=0;
      cx.szk=cap?DX_ST_SZ.tcap:1;
      txbx='<wps:txbx><w:txbxContent>'+ps.map(function(p,i){
        var at=tw(mk[i].pos+(+o.ind||0)),h=glyph?p.h:figSubst(p.h,o,null,true);
        /* the gaps the page leaves (pptxParas), which adds the room under a
           paragraph to the room over the next: Word has the larger */
        var gap=Math.max(i?+o.pspace||0:0,p.list||(i&&listed)?0.18:0),
          over=p.sb!=null?Math.round(p.sb*20):tw(gap),was=left;
        listed=!!p.list;
        left=p.sa!=null?Math.round(p.sa*20):tw(+o.paft||0);
        return '<w:p><w:pPr>'+(cap?'<w:pStyle w:val="Caption"/>':'')
          +(p.list?list(p,mk[i]):'')
          +'<w:spacing w:before="'+(over?over+was:0)+'" w:after="'+left+'"'
          +dxLine(p.lh?p.lh*1.2:+o.lh||1.35,f0.font||cx.font)+'/>'
          +(at?'<w:ind w:left="'+at+'"'+(p.list?' w:hanging="'
            +tw(paraHang(p.lvl||0,p.list))+'"':'')+'/>':'')
          +'<w:jc w:val="'+(DX_JC[p.al]||jc)+'"/>'
          /* its marker looks as the words do */
          +(p.list?'<w:rPr>'+(f0.b?'<w:b/>':'')+((p.lc&&dxHex(p.lc))||ink
            ?'<w:color w:val="'+((p.lc&&dxHex(p.lc))||ink)+'"/>':'')
            +'<w:sz w:val="'+hp+'"/></w:rPr>':'')
          +'</w:pPr>'+dxRuns(h,base,cx,f0)+'</w:p>';
      }).join('')+'</w:txbxContent></wps:txbx>';
      cx.szk=1;
    }
    var anchor=glyph||o.va==='m'?'ctr':o.va==='b'?'b':'t',ins='';
    /* the room round its words, in percent of the page's height */
    (Array.isArray(o.ins)&&o.ins.length===4?o.ins:SHP_INS).forEach(
      function(v,i){ins+=' '+['lIns','tIns','rIns','bIns'][i]+'="'
        +Math.round((+v||0)/100*pg.mm[1]*DX_EMU_MM)+'"';});
    return '<wp:docPr id="'+n+'" name="'+dxEsc(o.name||('Shape '+n))+'" descr="'
      +dxDescr(o.alt||'')+'"/><wp:cNvGraphicFramePr/><a:graphic>'
      +'<a:graphicData uri="'+DX_WPS+'"><wps:wsp><wps:cNvSpPr'
      +(o.box?' txBox="1"':'')+'/><wps:spPr>'+L.xfrm+L.look
      +'</wps:spPr>'+txbx+'<wps:bodyPr rot="0" vert="horz" wrap="'
      +(o.nowrap?'none':'square')+'"'+ins+' anchor="'+anchor+'" anchorCtr="0">'
      +(o.grows?'<a:spAutoFit/>':'<a:noAutofit/>')+'</wps:bodyPr></wps:wsp>'
      +'</a:graphicData></a:graphic>';
  }
  /* a header's or footer's size, in half points (2% of the page's height
     for one that says none, as the page draws it) */
  function dxFurnSz(f){
    /* (sizes are the logbook's paper's, whichever section is on screen) */
    var fpg=typeof lbSpOf==='function'&&lbSpOf(lbKey((pres.slides||[])[cur])).pg
      ?pageById(pres.page):pageOf();
    return Math.max(12,Math.round(((f&&f.size)||2)/100*fpg.mm[1]/25.4*72*2));
  }
  /* a header or footer: {n} and {N} become Word's own page fields */
  function dxFurn(tag,f){
    var txt=String((f&&f.text)||'');
    var jc=f&&f.align==='center'?'center':f&&f.align==='right'?'right':'left';
    var sz=dxFurnSz(f),ink=dxHex((f&&f.color)||'@quiet');
    var runs='',rp='<w:rPr>'+(ink?'<w:color w:val="'+ink+'"/>':'')
      +'<w:sz w:val="'+sz+'"/></w:rPr>';
    function fld(code){
      return '<w:r>'+rp+'<w:fldChar w:fldCharType="begin"/></w:r><w:r>'+rp
        +'<w:instrText xml:space="preserve"> '+code+' </w:instrText></w:r>'
        +'<w:r>'+rp+'<w:fldChar w:fldCharType="separate"/></w:r><w:r>'+rp
        +'<w:t>1</w:t></w:r><w:r>'+rp+'<w:fldChar w:fldCharType="end"/></w:r>';
    }
    txt.split(/(\{n\}|\{N\})/).forEach(function(seg){
      if(!seg) return;
      if(seg==='{n}') runs+=fld('PAGE');
      else if(seg==='{N}') runs+=fld('NUMPAGES');
      else runs+='<w:r>'+rp+'<w:t xml:space="preserve">'
        +dxEsc(furnText(seg,0))+'</w:t></w:r>';
    });
    return DX_XML+'<w:'+tag+' xmlns:w="'+DX_W+'" xmlns:r="'+DX_R+'"><w:p>'
      +'<w:pPr><w:spacing w:before="0" w:after="0"/><w:jc w:val="'+jc
      +'"/></w:pPr>'+runs+'</w:p></w:'+tag+'>';
  }
  /* how many times the running text's size a style's words are */
  var DX_ST_SZ={title:2.3,subtitle:1.35,h1:1.7,h2:1.35,h3:1.12,pre:0.88,
    toch:1.35,lofh:1.35,loth:1.35,abbh:1.35,bibh:1.35,enh:1.35,
    tcap:0.92,en:0.92};
  function dxStSize(st){
    var own=pres&&pres.tstyles&&pres.tstyles[st]?tstyleDef(st):null;
    return (own&&own.size>0?own.size:0)||DX_ST_SZ[st]||1;
  }
  /* The room over and under a paragraph of a style, in points, as its style
     in Word says it: what a page has over it after an ordinary paragraph,
     the space that leaves included, for Word does not add the two up
     (dxRooms). `st` may be 'list'. */
  function dxStRoom(st,base,paft){
    var n=paft*base,z=dxStSize(st)*base;
    if(st==='title'||st==='subtitle') return [0,paft*z];
    if(/^h[123]$/.test(st||'')) return [n+0.7*z,paft*z];
    if(st==='pre') return [n+1.1*z,1.1*z];
    if(st==='list') return [n+0.18*base,n+0.18*base];
    if(st==='bibh') return [n+0.81*base,(paft+0.3)*1.35*base];
    if(DX_STYLE[st]==='TOCHeading') return [0,(paft+0.3)*1.35*base];
    if(st==='tcap') return [3,Math.max(n,6)];
    return [0,n];
  }
  /* Between two paragraphs Word puts the larger of the room under the first
     and the room over the second; a page adds them up (`rooms`: how much is
     over each, lbRooms). So where the styles do not come to that, the second
     says the whole of it, and where the first alone is too much it says
     less. {b, a}: before and after in points, null for the style's own.
     `top(k)`: paragraph k is the first of a page whatever is before it. */
  function dxRooms(ps,rooms,says,top){
    var out=[],was=null;
    ps.forEach(function(p,k){
      var s=p.tbl?[0,0]:says(p),g=k&&p.pb?0:rooms[k],
        me={b:p.sb!=null?p.sb:null,a:p.sa!=null?p.sa:null,s:s,p:p},
        b=me.b!=null?me.b:s[0],a,first=top(k)||!was;
      out.push(me);
      if(g!=null&&!(was&&!first&&((p.tbl&&was.p.tbl)||(p.st==='pre'&&was.p.st==='pre')))){
        a=first?0:was.p.tbl?0:was.a!=null?was.a:was.s[1];
        if(p.tbl){if(!first&&Math.abs(a-g)>0.3) was.a=g;}
        else if(Math.abs(Math.max(a,b)-g)>0.3){
          if(a>g+0.3) was.a=g;
          if(a<g-0.3||b>g+0.3) me.b=g;
        }
      }
      was=me;
    });
    return out;
  }
  function dxStyles(base,font,a){
    /* what is never hyphenated here is excluded there too */
    var whole=pres.lbhy?'<w:suppressAutoHyphens/>':'',
      lang=lbLangOk(pres.lblang)?'<w:lang w:val="'+dxEsc(pres.lblang)+'"/>':'';
    var paft=a.paft||0,after=Math.round(paft*base*20);
    var lh0=a.lh||LB_LH;   /* lines as tall in Word as here */
    function room(st){
      var r=dxStRoom(st,base,paft);
      return ' w:before="'+Math.round(r[0]*20)+'" w:after="'+Math.round(r[1]*20)+'"';
    }
    function st(id,name,sz,more,ppr,post){
      return '<w:style w:type="paragraph" w:styleId="'+id+'"><w:name w:val="'
        +name+'"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/>'
        +'<w:qFormat/><w:pPr>'+(ppr||'')+'</w:pPr><w:rPr>'+(more||'')
        +'<w:sz w:val="'+Math.round(base*sz*2)+'"/><w:szCs w:val="'
        +Math.round(base*sz*2)+'"/>'+(post||'')+'</w:rPr></w:style>';
    }
    /* a paragraph style the deck changed is written as it is now */
    function ps(jv,id,name,sz,more,ppr){
      var own=pres&&pres.tstyles&&pres.tstyles[jv],f=dxStyleFont(jv,font);
      ppr=ppr(LB_ST_LH[jv]?dxLine(LB_ST_LH[jv],f)
        :f!==font?dxLine(lh0,f):'');
      if(!own) return st(id,name,sz,more,ppr);
      var d=tstyleDef(jv),pre='',post='',h;
      if(d.font) pre+='<w:rFonts w:ascii="'+dxEsc(fontPpt(d.font))
        +'" w:hAnsi="'+dxEsc(fontPpt(d.font))+'"/>';
      if(d.b) pre+='<w:b/>';
      if(d.i) pre+='<w:i/>';
      if(d.color&&(h=dxHex(d.color))) pre+='<w:color w:val="'+h+'"/>';
      if(d.u) post+='<w:u w:val="single"/>';
      if(d.bg&&(h=dxHex(d.bg)))
        post+='<w:shd w:val="clear" w:color="auto" w:fill="'+h+'"/>';
      return st(id,name,d.size>0?d.size:sz,pre,ppr,post);
    }
    /* (Word's own order in a paragraph's properties: the outline level
       last) */
    function keep(lvl){
      return function(ln){
        return '<w:keepNext/><w:keepLines/>'+whole+'<w:spacing'
          +room('h'+(lvl+1))+ln+'/><w:outlineLvl w:val="'+lvl+'"/>';
      };
    }
    return DX_XML+'<w:styles xmlns:w="'+DX_W+'"><w:docDefaults><w:rPrDefault>'
      +'<w:rPr>'+(font?'<w:rFonts w:ascii="'+dxEsc(font)+'" w:hAnsi="'
        +dxEsc(font)+'" w:cs="'+dxEsc(font)+'"/>':'')
      +'<w:sz w:val="'+Math.round(base*2)+'"/><w:szCs w:val="'
      +Math.round(base*2)+'"/>'+lang+'</w:rPr></w:rPrDefault><w:pPrDefault><w:pPr>'
      +'<w:spacing w:after="'+after+'"'+dxLine(lh0,font)+'/>'
      +'</w:pPr></w:pPrDefault></w:docDefaults>'
      +'<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name '
      +'w:val="Normal"/><w:qFormat/></w:style>'
      +ps('title','Title','Title',2.3,'<w:b/>',function(ln){
        return '<w:keepNext/><w:keepLines/>'+whole
          +'<w:spacing'+room('title')+ln+'/>';})
      +ps('subtitle','Subtitle','Subtitle',1.35,'<w:color w:val="595959"/>',
        function(ln){return '<w:keepNext/><w:keepLines/>'+whole
          +'<w:spacing'+room('subtitle')+ln+'/>';})
      +ps('h1','Heading1','heading 1',1.7,'<w:b/>',keep(0))
      +ps('h2','Heading2','heading 2',1.35,'<w:b/>',keep(1))
      +ps('h3','Heading3','heading 3',1.12,'<w:b/>',keep(2))
      +ps('quote','Quote','Quote',1,'<w:i/>',function(ln){
        return (ln?'<w:spacing'+ln+'/>':'')+'<w:ind w:left="'
          +Math.round(base*1.5*20)+'" w:right="'+Math.round(base*1.5*20)+'"/>';})
      /* a code block: no proofing, its lines one block (the space round it
         is not between two of its lines) */
      +ps('pre','CodeBlock','Code Block',0.88,'<w:rFonts w:ascii="Consolas" '
        +'w:hAnsi="Consolas" w:cs="Consolas"/><w:noProof/>',function(ln){
        return '<w:keepLines/><w:shd w:val="clear" w:color="auto" w:fill="F0F1F3"/>'
        +whole+'<w:spacing'+room('pre')+ln+'/>'
        +'<w:ind w:left="140" w:right="140"/><w:contextualSpacing/>';})
      /* a list's paragraphs, as Word's own menu names them */
      +st('ListParagraph','List Paragraph',1,'','<w:spacing'+room('list')+'/>')
      +st('TOCHeading','TOC Heading',1.35,'<w:b/>','<w:keepNext/>'+whole
        +'<w:spacing'+room('toch')+'/>')
      +st('TOC1','toc 1',1,'',whole)+st('TOC2','toc 2',1,'',whole+'<w:ind w:left="'
        +Math.round(base*1.4*20)+'"/>')
      +st('TOC3','toc 3',1,'',whole+'<w:ind w:left="'+Math.round(base*2.8*20)+'"/>')
      /* the reference list, footnotes and comments */
      +st('BibliographyHeading','Bibliography Heading',1.35,'<w:b/>',
        '<w:keepNext/><w:spacing'+room('bibh')+'/>')
      +st('Bibliography','Bibliography',1,'','<w:ind w:left="'+Math.round(base*2*20)
        +'" w:hanging="'+Math.round(base*2*20)+'"/>')
      +st('Caption','caption',DX_ST_SZ.tcap,'','<w:spacing w:before="60" w:after="'
        +Math.max(after,120)+'"/>')
      /* a list of figures' line, and an endnote */
      +st('TableofFigures','table of figures',1,'',whole)
      +st('EndnoteText','endnote text',DX_ST_SZ.en,'','<w:ind w:left="'+Math.round(base*1.6*20)
        +'" w:hanging="'+Math.round(base*1.6*20)+'"/>')
      +st('FootnoteText','footnote text',0.82,'','<w:spacing w:after="0"'
        +dxLine(1.3,font)+'/>')
      +st('CommentText','annotation text',0.9,'','')
      +'<w:style w:type="character" w:styleId="FootnoteReference"><w:name '
      +'w:val="footnote reference"/><w:rPr><w:vertAlign w:val="superscript"/>'
      +'</w:rPr></w:style>'
      +'<w:style w:type="character" w:styleId="CommentReference"><w:name '
      +'w:val="annotation reference"/><w:rPr><w:sz w:val="16"/></w:rPr></w:style>'
      +'<w:style w:type="character" w:styleId="Hyperlink"><w:name w:val='
      +'"Hyperlink"/><w:rPr><w:color w:val="0563C1"/><w:u w:val="single"/>'
      +'</w:rPr></w:style>'+lbTblDxStyles(base)+'</w:styles>';
  }
  /* Word lists: dots and numbers, and any other kind of marker used
     (`s.kind`), nine levels each; a numbered run that starts again gets
     its own number with a start */
  var DX_NF={number:'decimal',paren:'decimal',alpha:'lowerLetter',
    'alpha-upper':'upperLetter',roman:'lowerRoman','roman-upper':'upperRoman'};
  function dxNumbering(starts){
    var kinds=['bullet','number'];
    starts.forEach(function(s){
      if(kinds.indexOf(s.kind||'number')<0) kinds.push(s.kind);});
    function lv(k,kind){
      var out='';
      for(var l=0;l<9;l++){
        var d=paraDrawKind(kind,l),nf=DX_NF[d];
        out+='<w:lvl w:ilvl="'+l+'"><w:start w:val="1"/><w:numFmt w:val="'
          +(nf||'bullet')+'"/><w:lvlText w:val="'
          +(nf?'%'+(l+1)+(d==='paren'?')':'.'):PARA_CH[d]||PARA_CH.bullet)
          +'"/><w:lvlJc w:val="left"/><w:pPr>'
          +'<w:ind w:left="'+(360*(l+1)+360)+'" w:hanging="360"/></w:pPr></w:lvl>';
      }
      return '<w:abstractNum w:abstractNumId="'+k+'">'+out+'</w:abstractNum>';
    }
    var nums='<w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>'
      +'<w:num w:numId="2"><w:abstractNumId w:val="1"/></w:num>';
    starts.forEach(function(s){
      nums+='<w:num w:numId="'+s.id+'"><w:abstractNumId w:val="'
        +kinds.indexOf(s.kind||'number')+'"/>'
        +(s.n?'<w:lvlOverride w:ilvl="'+s.lvl+'"><w:startOverride w:val="'+s.n
        +'"/></w:lvlOverride>':'')+'</w:num>';
    });
    return DX_XML+'<w:numbering xmlns:w="'+DX_W+'">'+kinds.map(function(k,i){return lv(i,k);}).join('')
      +nums+'</w:numbering>';
  }
  /* A caption's words as one line of markup, its figure's number in them */
  function dxCapHtml(c){
    return figSubst(parasFrom(c,c.text,c.html||'').map(function(p){
      return p.h;}).filter(Boolean).join('<br>'),c,null,true);
  }
  /* The caption `c` under the picture `f` in its line, as Word's paragraph:
     in its own look, in the column its box has on the page, as far under the
     picture and from what follows. `foot` how far the line reaches down from
     the picture's top, `side` the text's own sides (mm), `next` the room
     over the paragraph after it (points). */
  function dxUnder(s,f,c,foot,side,next,base,cx,sect){
    var pg=pageOf(s),W=pg.mm[0]/100,H=pg.mm[1]/100,q=lbOutline(s,f),n=boxIns(c),
      d=lbDrawn(s,c),hp=Math.max(2,Math.round((c.size||1.8)*H/25.4*72*2)),
      jc={center:'center',right:'right',justify:'both'}[c.align],
      look={em:hp/2/base/DX_ST_SZ.tcap,b:c.b,i:c.i,u:c.u,s:c.strike,
        color:c.color?dxHex(c.color):'',font:c.font?fontPpt(c.font):''};
    function tw(mm){return Math.max(0,Math.round(mm/25.4*1440));}
    return '<w:p><w:pPr><w:pStyle w:val="Caption"/><w:spacing w:before="'
      +tw((c.y+n[1]-q.b)*H)+'" w:after="'
      +tw(foot-(c.y+d[1]-n[3]-q.t)*H+next/72*25.4)+'"'
      +dxLine(+c.lh||1.35,look.font||cx.font)+'/><w:ind w:left="'
      +tw(c.x*W+n[0]*H-side[0])+'" w:right="'+tw(side[1]-(c.x+d[0])*W+n[2]*H)+'"/>'
      +(jc?'<w:jc w:val="'+jc+'"/>':'')+sect+'</w:pPr>'
      +dxRuns(dxCapHtml(c),base,cx,look)+'</w:p>';
  }
  /* A text box as a shape with words in it, which Word has too: its own
     ground and edge, or the soft ones the page gives it, and the room
     round its words (.an-text). Its height is what its words take, when it
     has none of its own. */
  function dxTextBox(o,s){
    if(o.md){   /* Markdown goes out as it is drawn */
      var mh=parasHtml(paraTrim(parasParse(pasteClean(notesHtml(o.text)),null)));
      o=Object.assign({},o,{md:0,html:mh,text:paraPlain(mh)});
    }
    var words=paraPlain(dxCapHtml(o)).trim();
    if(!words) return null;
    var w=o.w||lbDrawn(s,o)[0],look=slideLook(s),
      soft=o.bg!==0&&!o.bgc&&!fpOf(o),own=Array.isArray(o.ins);
    return Object.assign({},o,{shape:'rect',box:1,wrap:lbWrapOf(o),
      bdc:o.bdc||(soft&&!own?look.edge:'none'),bw:o.bw>0?o.bw:0.65,grad:null,
      fill:o.bg!==0?1:0,fillc:soft?look.box:o.bgc||'',
      bgop:o.bgop!=null?o.bgop:soft?0.85:1,
      ins:boxIns(o),
      w:w,h:lbDrawn(s,o)[1],grows:!(o.fh>0)});
  }
  function lbDocxExport(){
    if(!isLogbook()){toast('Word files are for logbooks');return;}
    if(!(window.JunoPptx&&JunoPptx._zip)){toast('.docx export unavailable here');return;}
    flushTextEdits();
    var pr=(typeof pptxOriginals==='function')?pptxOriginals():Promise.resolve({});
    /* another file may be on screen by then: what is read from the page is
       read now */
    var seen=onPaper(lbDocxSeen);
    return pr.then(asNow(function(o){      /* on paper */
      return onPaper(function(){
        return lbDocxBuild(o||{},presAway?seen:lbDocxSeen());});}))
      .catch(function(e){
        toast('The Word file could not be made: '+((e&&e.message)||e),9000);});
  }
  /* the whole document's paragraphs, section after section, with the
     deck's page each starts on and where each section ends */
  function lbDocParas(){
    var ps=[],pages=[],secEnd={},secOf={},at=[],inSec=[],tx=lbTx();
    var live=tx?lbParaPages(tx):null;
    var secs=lbSecList();
    secs.forEach(function(r,si){
      var fl=lbFlowOf(r.id),mine=parasFrom(fl,fl.text,fl.html||'');
      if(!mine.length) mine=[paraNew({},'')];
      var pp=(tx&&tx._lbKey===r.id&&live&&live.length===mine.length)?live
        :(lbLayoutOf(r.id).pp||[]).map(function(v){
          return r.at+Math.min(r.n-1,v||0);});
      mine.forEach(function(p,k){
        at.push(r.id+'|'+k);inSec.push(r.id);
        ps.push(p);pages.push(pp[k]==null?r.at:pp[k]);});
      if(si<secs.length-1){secEnd[ps.length-1]=1;secOf[ps.length-1]=r.id;}
    });
    return {ps:ps,pages:pages,secEnd:secEnd,secOf:secOf,at:at,inSec:inSec,
      first:secs.length?secs[0].id:'',last:secs.length?secs[secs.length-1].id:''};
  }
  /* a picture as Word's drawing: floating on its page (anchor) or held in
     its line of text (inline) */
  function dxPicXml(n,rid,emu,alt){
    return '<wp:docPr id="'+n+'" name="Picture '+n+'" descr="'+dxDescr(alt)
      +'"/><wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/>'
      +'</wp:cNvGraphicFramePr><a:graphic><a:graphicData uri="http://schemas.'
      +'openxmlformats.org/drawingml/2006/picture"><pic:pic><pic:nvPicPr>'
      +'<pic:cNvPr id="'+n+'" name="Picture '+n+'"/><pic:cNvPicPr/>'
      +'</pic:nvPicPr><pic:blipFill>'+(emu.pic?emu.pic.fill
        :'<a:blip r:embed="'+rid+'"/><a:stretch><a:fillRect/></a:stretch>')
      +'</pic:blipFill><pic:spPr>'+(emu.pic?emu.pic.sp:'<a:xfrm>'
      +'<a:off x="0" y="0"/><a:ext cx="'+emu.w+'" cy="'+emu.h+'"/></a:xfrm>'
      +'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>')+'</pic:spPr></pic:pic>'
      +'</a:graphicData></a:graphic>';
  }
  function dxInline(n,rid,emu,alt,graphic){
    return '<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0">'
      +'<wp:extent cx="'+emu.w+'" cy="'+emu.h+'"/>'+dxRoomXml(emu)
      +(graphic||dxPicXml(n,rid,emu,alt))
      +'</wp:inline></w:drawing></w:r>';
  }
  /* the comments no words in the text hold (on a page, on a picture, on
     words since deleted), at the end of the document with where they are */
  function dxCommentsLeft(cx,body){
    var out='',had=cx.cm.map(function(e){return e.c;});
    (pres.slides||[]).forEach(function(s,i){
      cmtList(s).forEach(function(c){
        if(!c||had.indexOf(c)>=0) return;
        var id=cx.cm.length,w=cmtWhere(s,c);
        cx.cm.push({id:id,c:Object.assign({},c,{text:(c.cm?'':'Page '
          +lbPageNoOf(i).text+', ')+w+': '+String(c.text||'')})});
        out+='<w:commentRangeStart w:id="'+id+'"/><w:commentRangeEnd w:id="'+id
          +'"/><w:r><w:rPr><w:rStyle w:val="CommentReference"/></w:rPr>'
          +'<w:commentReference w:id="'+id+'"/></w:r>';
      });
    });
    var at=body.lastIndexOf('</w:p>');
    return out&&at>=0?body.slice(0,at)+out+body.slice(at):body;
  }
  /* the logbook's word for a page's comments, by mark (57q) */
  function dxComments(){
    return (typeof lbCmtMap==='function')?lbCmtMap():{};
  }
  /* the references to a header's or footer's parts: the odd pages' (every
     page's, with no odd and even) and the even pages' */
  function dxHfRef(tag,v,rid,first,fid){
    var out='',even=pres.lbeo&&v&&v.even&&String(v.even.text||'').trim();
    /* (`fid`: a later section's first page's part, header4 or footer4) */
    if(first) out+='<w:'+tag+'Reference w:type="first" r:id="'+(fid||rid+'F')+'"/>';
    if(even) out+='<w:'+tag+'Reference w:type="even" r:id="'+rid+'E"/>';
    if(v&&String(v.text||'').trim())
      out+='<w:'+tag+'Reference w:type="default" r:id="'+rid+'"/>';
    return out;
  }
  /* whether the first page differs: Word's Different First Page covers
     header and footer both, so a footer with none of its own there gets
     its ordinary one */
  function dxTitlePg(){
    return !!((pres.head&&pres.head.skipFirst)||(pres.foot&&pres.foot.skipFirst));
  }
  function dxFirst(k){
    var v=pres[k],w=v&&(v.skipFirst?v.first:lbHfOn(k,0));
    return (dxTitlePg()&&w&&String(w.text||'').trim())
      ?{text:w.text,align:w.align,size:v.size}:null;
  }
  function dxEven(v){
    var e=v&&v.even;
    return e?{text:e.text,align:e.align,size:v.size}:null;
  }
  /* does a section after the first have a first page of its own (57h7)?
     Its first page then wears header4 and footer4: the first page's
     header and footer, or none */
  function dxLaterFirst(){
    var m=pres.lbsp||{},runs=lbSecList();
    return runs.slice(1).some(function(r){return !!(m[r.id]&&m[r.id].fp);});
  }
  function dxFirstLater(k){
    var v=pres[k],w=v&&v.first;
    return {text:(w&&w.text)||'',align:w&&w.align,size:v&&v.size};
  }
  /* a section's paper, which way up, and its margins. A header and a footer
     stand half-way down theirs, `hf` their lines' heights in mm: Word
     measures to a header's top and to a footer's foot. */
  function dxPageXml(mm,m,hf){
    function at(v,h){return dxTw(Math.max(0,v-(h||0))/2);}
    hf=hf||[];
    return '<w:pgSz w:w="'+dxTw(mm[0])+'" w:h="'+dxTw(mm[1])+'"'
      +(mm[0]>mm[1]?' w:orient="landscape"':'')+'/><w:pgMar w:top="'+dxTw(m.t)
      +'" w:right="'+dxTw(m.r)+'" w:bottom="'+dxTw(m.b)+'" w:left="'
      +dxTw(m.l)+'" w:header="'+at(m.t,hf[0])+'" w:footer="'
      +at(m.b,hf[1])+'" w:gutter="0"/>';
  }
  /* its columns, with Word's 1.27 cm between them (none for one) */
  function dxColsXml(n){
    return n>1?'<w:cols w:num="'+n+'" w:space="'+dxTw(LB_SP_GAP)+'"/>':'';
  }
  /* a page number's format, Word's name for it */
  var DX_PNF={i:'lowerRoman',I:'upperRoman',a:'lowerLetter',A:'upperLetter'};
  function dxIso(t){
    t=+t||0;
    return t?new Date(t).toISOString().replace(/\.\d+Z$/,'Z'):'';
  }
  /* what the page on screen tells the Word file: its paragraphs with the
     page each is on, and the font the words are drawn in */
  function lbDocxSeen(){
    var tx=lbTx(),font='';
    if(tx){
      font=String(getComputedStyle(tx).fontFamily||'').split(',')[0]
        .replace(/["']/g,'').trim();
      if(/^(system-ui|sans-serif|serif|-apple-system|inherit)$/i.test(font)) font='';
    }
    return {dp:lbDocParas(),font:font};
  }
  function lbDocxBuild(orig,seen){
    var dp=seen.dp,ps=dp.ps;
    var body0=lbBodyOf(pres.slides[0])||{};
    var pg=pageOf(pres.slides[0]);
    /* (a first section on paper of its own: sizes are the logbook's
       paper's, and so is the paper of the sections with none, 57h7) */
    if(typeof lbSpOf==='function'&&lbSpOf(dp.first).pg) pg=pageById(pres.page);
    var base=Math.round(((body0.size||LB_SIZE)/100*pg.mm[1]/25.4*72)*2)/2;
    var font=seen.font,pages=dp.pages;
    var cx={links:[],imgs:[],fn:[],cm:[],rev:{n:1000},cmts:dxComments(),font:font,
      cmap:(typeof citeOrder==='function')?citeOrder():null};
    /* its bookmarks, and the headings its links go to */
    cx.bm=lbBmDxCount(ps);
    var dxTo=lbBmDxHeads(ps);
    var rels=cx,skipped={},nPic=0;
    /* every picture of every page: those in line by their id, the rest by
       the paragraph each hangs from (the first that starts on its page;
       Word puts an anchored picture on its paragraph's page) */
    var jobs=[],capUnder={},capLbl={};
    pres.slides.forEach(function(s,j){
      s=stpArrives(s);                   /* it has no clicks: 47f */
      (s.annots||[]).forEach(function(o){
        if(!o||o.flow||o.hide||(o.priv&&!privShown())) return;
        var tb=o.k==='text'&&!isShapeText(o)&&!o.maths?dxTextBox(o,s):null;
        if(tb){
          /* the caption of a picture in line is a line under it */
          var of=figOfCap(s,o),fig=of>=0?s.annots[of]:null;
          if(fig&&fig.wrap==='inline'&&fig.oid){
            capUnder[fig.oid]={s:s,f:fig,c:o};capLbl[fig.oid]=fig.lbl||'';}
          else jobs.push(Promise.resolve({j:j,o:tb,shape:1,src:o}));
        } else if(o.k==='image'||o.k==='cell'){
          var it=dxPicItem(o,s,orig);
          jobs.push((it?dxPng(it.src):dxPicture(o,orig)).then(function(uri){
            if(!uri){skipped[o.k==='cell'?'figure':'picture']
              =(skipped[o.k==='cell'?'figure':'picture']||0)+1;return null;}
            var g={j:j,o:o,uri:uri,it:it};
            return it?g:spLoad(uri).then(function(im){
              g.dims=[im.naturalWidth,im.naturalHeight];return g;},
              function(){return g;});
          }));
        } else if(o.k==='chart'&&dxChartItem(o,s)){
          jobs.push(Promise.resolve({j:j,o:o,chart:dxChartItem(o,s)}));
        } else if(/^(rect|arrow|draw)$/.test(o.k)||isShapeText(o)){
          /* a shape, words or none, a line, a drawing */
          jobs.push(Promise.resolve({j:j,o:o,shape:1}));
        } else {
          var kw={chart:'chart',table:'table',code:'code box',
            text:'text box',video:'clip',html:'web box',web:'web page',
            flip:'flip book'}[o.k]||o.k;
          skipped[kw]=(skipped[kw]||0)+1;
        }
      });
    });
    return Promise.all(jobs).then(asNow(function(got){
      var anchors={},inl={};   /* paragraph index -> drawing runs; oid -> inline run */
      /* its lists beyond the plain dots (1) and numbers (2): dxNumbering */
      var starts=[],nextNum=3;
      cx.newNum=function(kind,lvl,n){
        starts.push({id:nextNum,kind:kind,lvl:lvl,n:n});return nextNum++;};
      var book={c:[],x:[],keep:{}};   /* its charts */
      function picRel(g){
        var b=dxBytes(g.uri);
        if(!b) return null;
        nPic++;
        var rid='rIdI'+nPic;
        rels.imgs.push({id:rid,name:'image'+nPic+'.'+b.ext,bytes:b.bytes,ext:b.ext});
        return rid;
      }
      /* each section's lines and the room round its paragraphs, as laid out */
      var laid={},rooms=[];
      function sect0(key){
        if(!laid[key]) laid[key]=lbMeasure(key,true);
        return laid[key];
      }
      dp.inSec.forEach(function(key,k){
        var from=dp.inSec.indexOf(key),r=sect0(key).rooms||[];
        rooms.push(r.length===dp.inSec.lastIndexOf(key)-from+1?r[k-from]:null);});
      var paft0=body0.paft||0,
        gaps=dxRooms(ps,rooms,function(p){
          return dxStRoom(DX_STYLE[p.st]?p.st:p.list?'list':'',base,paft0);},
        function(k){return !k||ps[k].pb||dp.inSec[k]!==dp.inSec[k-1];});
      /* the height a picture's line has, in mm (paragraph k), and the sides
         of the text it stands in */
      function lineOf(k){
        var from=dp.inSec.indexOf(dp.inSec[k]),h=0;
        (sect0(dp.inSec[k]).rows||[]).forEach(function(r){
          if(r.i===k-from) h=r.b-r.t;});
        return h;
      }
      function colOf(s,o){
        var key=lbKey(s),m=lbMarg(key),w=secW(key)/1440*25.4,W=pageOf(s).mm[0],
          i=Math.max(0,Math.floor((lbOutline(s,o).l/100*W-m.l+1)/(w+LB_SP_GAP)));
        return [m.l+i*(w+LB_SP_GAP),m.l+i*(w+LB_SP_GAP)+w];
      }
      /* where the words over something `top` mm down page j end (dxOver);
         `i` counts the whole file's paragraphs */
      function over(j,top){
        var key=lbKey(pres.slides[j]),from=Math.max(0,dp.inSec.indexOf(key)),
          rows=(typeof lbSpCols==='function'&&lbSpCols(key)>1)?[]
            :sect0(key).rows||[];
        var r=dxOver(top,j-lbRunOf(key).at,rows,function(i){
          var g=gaps[from+i];
          return g&&!g.p.tbl?(g.a!=null?g.a:g.s[1])/72*25.4:0;});
        if(r.i!=null) r.i+=from;
        return r;
      }
      /* (a caption under a picture in line says the room round it) */
      ps.forEach(function(p,k){if(p.obj&&capUnder[p.obj]) gaps[k].a=0;});
      got.forEach(function(g){
        if(!g) return;
        var o=g.o;
        /* a figure in its own shape, where its frame is another */
        var fr={x:0,y:0,w:o.w||10,h:o.h||(g.shape&&o.fh)||o.w||10},bx=fr;
        if(g.dims&&!o.crop)
          bx=figBox(pres.slides[g.j],fr,g.dims[0],g.dims[1]);
        /* (sized on its own page's paper: a section may have its own) */
        var gpg=pageOf(pres.slides[g.j]);
        function emuOf(v,i){return Math.round(v/100*gpg.mm[i]*DX_EMU_MM);}
        var pic=null,at=o.k==='arrow'?fr
          :pptxBox(g.shape&&!o.h?Object.assign({},o,{h:o.fh||o.w}):o,false);
        if(g.it){
          /* what its crop leaves, from the corner of its frame */
          fr={x:0,y:0,w:at.w,h:at.h};
          pic=JunoPptx._pic(g.it,'rIdI'+(nPic+1),{wEmu:emuOf(100,0),
            hEmu:emuOf(100,1),hPt:gpg.mm[1]/25.4*72});
          pic.sp=pic.sp.replace(/<a:off [^>]*>/,'<a:off x="0" y="0"/>');
          bx={x:pic.geo.x-at.x,y:pic.geo.y-at.y,w:pic.geo.w,h:pic.geo.h};
        }
        var emu={x:emuOf(at.x+bx.x,0),y:emuOf(at.y+bx.y,1),
          w:emuOf(bx.w,0),h:emuOf(bx.h,1),pic:pic};
        if(g.shape){
          var L=dxShapeLook(o,pres.slides[g.j],orig,function(uri){
            return picRel({uri:uri});});
          if(!L){skipped.shape=(skipped.shape||0)+1;return;}
          var sn=++nPic,sxml=dxShapeXml(o,pres.slides[g.j],sn,L,cx,base);
          emu={x:L.x,y:L.y,w:L.w,h:L.h};
        }
        /* the words keep as clear of it as on its page */
        var room=dxRoom(pres.slides[g.j],g.src||o),q=room.q;
        [['l',emu.x-emuOf(q.l,0)],['t',emu.y-emuOf(q.t,1)],
          ['r',emuOf(q.r,0)-emu.x-emu.w],['b',emuOf(q.b,1)-emu.y-emu.h]]
          .forEach(function(e){emu[e[0]]=Math.abs(e[1])<3600?0:e[1];});
        if(room.wrap==='square'||room.wrap==='tb'){
          var up=over(g.j,q.t/100*gpg.mm[1]);
          emu.top=Math.max(0,Math.round((q.t/100*gpg.mm[1]-up.at)*DX_EMU_MM));
          if(up.i!=null&&gaps[up.i]) gaps[up.i].a=up.sa/25.4*72;
        }
        if(g.shape){
          if(o.wrap==='inline'&&o.oid){
            inl[o.oid]=hohDocxObj(o,dxInline(sn,'',emu,'',sxml));
            return;
          }
          g.sxml=sxml;g.sn=sn;
        }
        if(o.wrap==='inline'&&o.oid){
          if(g.chart){
            inl[o.oid]=hohDocxObj(o,dxChartRun(book,g.chart,o,++nPic,emu,
              function(x){return dxInline(nPic,'',emu,'',x);}));
            return;
          }
          var r0=picRel(g);
          if(r0) inl[o.oid]=hohDocxObj(o,
            dxInline(nPic,r0,emu,mmdAlt(o)||o.name||''));
          return;
        }
        var rid=g.shape?'shape':g.chart?'chart':picRel(g);
        if(!rid) return;
        if(g.chart) nPic++;
        var host=-1;
        for(var k=0;k<pages.length;k++)
          if(pages[k]===g.j&&!ps[k].tbl&&!ps[k].obj){host=k;break;}
        if(host<0){for(var k2=0;k2<pages.length;k2++)
          if(pages[k2]>g.j&&!ps[k2].tbl&&!ps[k2].obj){host=k2;break;}}
        if(host<0) host=Math.max(0,ps.length-1);
        var put={wrap:room.wrap,wside:room.side,alt:mmdAlt(o)||o.name||''};
        anchors[host]=(anchors[host]||'')+hohDocxObj(o,g.shape
          ?dxAnchor(put,g.sn,'',emu,g.sxml)
          :g.chart
          ?dxChartRun(book,g.chart,o,nPic,emu,function(x){
            return dxAnchor(put,nPic,rid,emu,x);})
          :dxAnchor(put,nPic,rid,emu));
      });
      var marks=parasMarks(ps),runNum={},lnNum={};
      /* the number of a list of plain markers: one for each kind */
      var markNum={bullet:1};
      function markId(kind){
        if(!markNum[kind]) markNum[kind]=cx.newNum(kind);
        return markNum[kind];
      }
      var bodyXml='';
      /* the width a line of section `sec` has: its paper's less its
         margins, or a column's (57h7) */
      function secW(sec){
        var sp=typeof lbSpOf==='function'?lbSpOf(sec):{};
        var spg=sp.pg?pageById(sp.pg):pg,sm=lbMarg(sec),nc=sp.cols||1;
        return dxTw((spg.mm[0]-sm.l-sm.r-(nc-1)*LB_SP_GAP)/nc);
      }
      var textW=secW(dp.first);
      if(!ps.length) ps=[paraNew({},'')];
      /* the page set-up, at the end of the body, and at the end of every
         section but the last, as a break to a new page: each section's
         own paper, margins and columns (57h7) */
      function sectPr(brk,sec){
        var sp=typeof lbSpOf==='function'?lbSpOf(sec):{};
        /* this section's page numbers, Word's own */
        var pn=(pres.lbpn||{})[sec]||{},num='';
        if(pn.f||pn.s!=null) num='<w:pgNumType'
          +(pn.f?' w:fmt="'+DX_PNF[pn.f]+'"':'')
          +(pn.s!=null?' w:start="'+pn.s+'"':'')+'/>';
        /* Different first page: the first section's is the header's and
           footer's own switch; a later section's is its own, and its
           first page then has the first page's header and footer (or
           none) of its own, not the first section's, which Word would
           carry on into it */
        var one=sec===dp.first,tp=one?dxTitlePg():!!sp.fp;
        return '<w:sectPr>'
        +dxHfRef('header',pres.head,'rIdH',one?dxFirst('head'):tp,one?'':'rIdHF2')
        +dxHfRef('footer',pres.foot,'rIdF',one?dxFirst('foot'):tp,one?'':'rIdFF2')
        +(brk?'<w:type w:val="nextPage"/>':'')
        +dxPageXml((sp.pg?pageById(sp.pg):pg).mm,lbMarg(sec),
          [pres.head,pres.foot].map(function(v){
            return dxFurnSz(v)/2*(body0.lh||LB_LH)/72*25.4;}))+lbLnDx()+num
        +dxColsXml(sp.cols||1)
        +(tp?'<w:titlePg/>':'')
        +'</w:sectPr>';
      }
      /* a paragraph's own spacing (`g`: dxRooms') */
      function spacing(p,g){
        var a='',b=g?g.b:p.sb,u=g?g.a:p.sa;
        if(b!=null) a+=' w:before="'+Math.round(b*20)+'"';
        if(u!=null) a+=' w:after="'+Math.round(u*20)+'"';
        if(paraLh(p.lh)) a+='\u0001';   /* its line: when its runs are known */
        return a?'<w:spacing'+a+'/>':'';
      }
      /* a run of table rows, as Word's table (57n4) */
      function table(rows){return lbTblDxOut(rows,{w:textW,base:base,cx:cx,
        /* a list in a cell counts from 1 */
        num:function(L,kind){
          return listIsOrdered(kind)?cx.newNum(kind,L,1):markId(kind);}});}
      var dxHn=[0,0,0];   /* the headings' numbers, in order */
      for(var k=0;k<ps.length;k++){
        var p=ps[k];
        /* a line as wide as its own section's (57h7) */
        if(dp.inSec&&dp.inSec[k]!=null) textW=secW(dp.inSec[k]);
        if(p.tbl){
          var rows=[p];
          while(k+1<ps.length&&ps[k+1].tbl===p.tbl&&!dp.secEnd[k]){k++;rows.push(ps[k]);}
          bodyXml+=table(rows);
          /* Word wants a paragraph after a table that ends a section */
          if(dp.secEnd[k]||k===ps.length-1)
            bodyXml+='<w:p>'+(dp.secEnd[k]
              ?'<w:pPr>'+sectPr(true,dp.secOf[k])+'</w:pPr>':'')+'</w:p>';
          continue;
        }
        var ppr='',sty=DX_STYLE[p.st]||(p.list?'ListParagraph':'');
        if(sty) ppr+='<w:pStyle w:val="'+sty+'"/>';
        /* where a page may end in it (in Word's order) */
        if(p.kn) ppr+='<w:keepNext/>';
        if(p.kl) ppr+='<w:keepLines/>';
        /* (in a section in columns a break goes on to the next column, as
           it does on the page: lbCtx, 57h7) */
        var colIn=typeof lbSpOf==='function'&&dp.inSec
          &&(lbSpOf(dp.inSec[k]).cols||1)>1;
        var colBrk=p.pb&&k>0&&colIn&&dp.inSec[k-1]===dp.inSec[k];
        if(p.pb&&k>0&&!colIn) ppr+='<w:pageBreakBefore/>';
        if(p.nw) ppr+='<w:widowControl w:val="0"/>';
        if(p.list){
          var mk=marks[k]||{},ord=listIsOrdered(p.list),id=ord?2:markId(p.list);
          if(ord){
            var L=p.lvl||0,lk=p.ln?L+'|'+p.ln:'';
            /* a list taken up again is the list it goes on from */
            if(lk&&lnNum[lk]&&mk.n>1) id=runNum[L]=lnNum[lk];
            else if(mk.n===mk.first&&mk.first!==1){
              id=runNum[L]=cx.newNum(p.list,L,mk.n);
            } else if(mk.n===mk.first){
              id=runNum[L]=cx.newNum(p.list,L,1);
            } else id=runNum[L]||2;
            if(lk) lnNum[lk]=id;
          }
          ppr+='<w:numPr><w:ilvl w:val="'+(p.lvl||0)+'"/><w:numId w:val="'+id
            +'"/></w:numPr>';
        }
        if(p.nl) ppr+='<w:suppressLineNumbers/>';
        if(/^(toc[123]|lof|lot)$/.test(p.st))
          ppr+='<w:tabs><w:tab w:val="right" w:leader="dot" w:pos="'+textW+'"/></w:tabs>';
        ppr+=spacing(p,gaps[k]);
        if(!p.list&&p.lvl)
          ppr+='<w:ind w:left="'+Math.round(base*20*1.5*p.lvl)+'"/>';
        if(DX_JC[p.al]) ppr+='<w:jc w:val="'+DX_JC[p.al]+'"/>';
        /* a section ends in its last paragraph, which is the caption when
           a picture in line ends it */
        var sect=dp.secEnd[k]?sectPr(true,dp.secOf[k]):'',
          capEnds=!!(sect&&p.obj&&capUnder[p.obj]);
        /* the paragraph after it put in, or joined to it, with changes
           tracked: Word keeps that on the mark that ends this one */
        var nx=dp.secEnd[k]||p.obj?null:ps[k+1];
        if(nx&&nx.rc&&!nx.tbl&&cx.rev) ppr+='<w:rPr>'+lbTblDxTc(nx.rc,
          paraTc(nx.rc).charAt(0)==='d'?'del':'ins',cx)+'</w:rPr>';
        if(sect&&!capEnds) ppr+=sect;
        /* a change of the paragraph's look, Word's own (57q): its style,
           spacing, indent and alignment before, written last in its pPr */
        var pChg='';
        if(p.pf){
          var po={};
          try{po=JSON.parse(p.pfw||'{}')||{};}catch(e){po={};}
          var pv=String(p.pf),pt=+(pv.slice(1).split(':')[0])||0,
            ps2=DX_STYLE[po.st]||(po.list?'ListParagraph':''),old=(ps2?'<w:pStyle w:val="'+ps2+'"/>':'')
              +spacing(po)+(!po.list&&po.lvl?'<w:ind w:left="'
                +Math.round(base*20*1.5*po.lvl)+'"/>':'')
              +(DX_JC[po.al]?'<w:jc w:val="'+DX_JC[po.al]+'"/>':'');
          pChg='<w:pPrChange w:id="'+(cx.rev.n++)+'" w:author="'
            +dxEsc(pv.split(':')[1]||'Junoview')+'"'
            +(pt?' w:date="'+new Date(pt).toISOString().replace(/\.\d+Z$/,'Z')+'"':'')
            +'><w:pPr>'+old.replace(/\u0001/g,'')+'</w:pPr></w:pPrChange>';
        }
        var h=p.h;
        /* a contents line: its words, a tab and its page */
        if(/^(toc[123]|lof|lot)$/.test(p.st)){
          var tt=document.createElement('template');tt.innerHTML=h;
          var aEl=tt.content.querySelector('a'),num='';
          if(aEl){
            var after=aEl.nextSibling;
            num=after?String(after.textContent||''):'';
            h=esc(aEl.textContent||'')+'\t'+esc(num);
          }
        }
        /* a line of the list of abbreviations: a tab after the
           abbreviation, its words hung under each other */
        if(p.st==='abb'){
          var ab=lbAbbrDx(h,textW);
          ppr+=ab.ppr;h=ab.h;
        }
        /* a line a picture holds is that picture, in line */
        /* its label goes with it */
        if(p.lbl&&!p.obj) cx.lbl=p.lbl;
        /* an equation's number, and its label with the equation */
        var eqT=dp.at[k]&&refIndex().open.paras[dp.at[k]];
        cx.eq={no:(eqT&&eqT.kind==='equation'&&eqT.n&&!eqT.lines)?refEqDrawn(eqT):'',
          lbl:p.eqn||p.lbl?p.lbl||'':''};
        /* a numbered heading's number, as words before it */
        if(pres.lbhn&&!p.obj&&/^h[123]$/.test(p.st||'')&&typeof refHeadNo==='function')
          h=esc(refHeadNo(dxHn,p.st))+'\u2002'+h;
        /* and the number a table's caption begins with; its table stays
           under it */
        if(p.st==='tcap'){
          if(eqT&&eqT.kind==='table'&&eqT.n) h=esc(refOne('autoref',eqT))+'. '+h;
          if(ppr.indexOf('<w:keepNext/>')<0)
            ppr=ppr.replace(/(<w:pStyle [^>]*>)/,'$1<w:keepNext/>');
        }
        /* its drop cap, in a frame before it */
        if(p.dc&&!p.obj&&!p.list&&p.st!=='pre'){
          var cap=lbDcXml(p,h,base,paraLh(p.lh)?paraLh(p.lh)*1.2
            :body0.lh||LB_LH);
          if(cap){bodyXml+=cap.xml;h=cap.h;}
        }
        cx.szk=dxStSize(p.st);   /* a heading's words' size */
        var runs=p.obj?(inl[p.obj]||''):dxRuns(h,base,cx);
        cx.szk=1;
        refNames(p.lbl).forEach(function(n){
          if(!dxTo[n]) return;
          var bid=cx.bm.next++;
          runs='<w:bookmarkStart w:id="'+bid+'" w:name="'+lbBmDxHead(n)+'"/>'+runs
            +'<w:bookmarkEnd w:id="'+bid+'"/>';
        });
        if(paraLh(p.lh)) ppr=ppr.replace('\u0001',
          dxParaLine(p.lh,dxMainFont(runs,dxStyleFont(p.st,font))));
        var under='';
        if(p.obj&&capUnder[p.obj]){
          var cu=capUnder[p.obj];
          cx.szk=DX_ST_SZ.tcap;
          cx.lbl=capLbl[p.obj];
          under=dxUnder(cu.s,cu.f,cu.c,lineOf(k),colOf(cu.s,cu.f),
            gaps[k+1]&&rooms[k+1]||0,base,cx,capEnds?sect:'');
          cx.szk=1;
          if(ppr.indexOf('<w:keepNext/>')<0) ppr=sty
            ?ppr.replace(/(<w:pStyle [^>]*>)/,'$1<w:keepNext/>'):'<w:keepNext/>'+ppr;
        }
        bodyXml+='<w:p>'+(ppr||pChg?'<w:pPr>'+ppr+pChg+'</w:pPr>':'')+(anchors[k]||'')
          +(colBrk?'<w:r><w:br w:type="column"/></w:r>':'')
          +runs+'</w:p>'+under;
      }
      bodyXml+=lbBmDxRest(cx);
      bodyXml=dxCommentsLeft(cx,bodyXml);
      var sect=sectPr(false,dp.last);
      var NS=' xmlns:w="'+DX_W+'" xmlns:r="'+DX_R+'"'
        +' xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"'
        +' xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'
        +' xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"'
        +' xmlns:wps="'+DX_WPS+'"'
        /* text effects, which a program may not know */
        +' xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/'
        +'2006" xmlns:w14="'+DX_W14+'" mc:Ignorable="w14"';
      var doc=DX_XML+'<w:document'+NS+'><w:body>'+bodyXml+sect+'</w:body></w:document>';
      /* the notes and the comments the runs pointed at */
      var sepP='<w:p><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr>';
      var foot=DX_XML+'<w:footnotes'+NS+'><w:footnote w:type="separator" w:id="-1">'
        +sepP+'<w:r><w:separator/></w:r></w:p></w:footnote>'
        +'<w:footnote w:type="continuationSeparator" w:id="0">'+sepP
        +'<w:r><w:continuationSeparator/></w:r></w:p></w:footnote>';
      cx.fn.forEach(function(f){
        foot+='<w:footnote w:id="'+f.id+'"><w:p><w:pPr><w:pStyle w:val="FootnoteText"/>'
          +'</w:pPr><w:r><w:rPr><w:rStyle w:val="FootnoteReference"/></w:rPr>'
          +'<w:footnoteRef/></w:r><w:r><w:t xml:space="preserve"> '+dxEsc(f.t)
          +'</w:t></w:r></w:p></w:footnote>';
      });
      foot+='</w:footnotes>';
      var cmx=DX_XML+'<w:comments'+NS+'>';
      cx.cm.forEach(function(e){
        var c=e.c,who=c.by||'Junoview';
        var paras=[(c.done?'[Resolved] ':'')+String(c.text||'')];
        (Array.isArray(c.re)?c.re:[]).forEach(function(r){
          paras.push((r.by?r.by+': ':'Reply: ')+String(r.text||''));});
        cmx+='<w:comment w:id="'+e.id+'" w:author="'+dxEsc(who)+'"'
          +(c.t?' w:date="'+dxIso(c.t)+'"':'')+' w:initials="'
          +dxEsc(who.split(/\s+/).map(function(w){return w.charAt(0);}).join('').slice(0,4))+'">';
        paras.forEach(function(t,i){
          cmx+='<w:p><w:pPr><w:pStyle w:val="CommentText"/></w:pPr>'
            +(i?'':'<w:r><w:rPr><w:rStyle w:val="CommentReference"/></w:rPr><w:annotationRef/></w:r>')
            +'<w:r><w:t xml:space="preserve">'+dxEsc(t)+'</w:t></w:r></w:p>';
        });
        cmx+='</w:comment>';
      });
      cmx+='</w:comments>';
      var settings=DX_XML+'<w:settings xmlns:w="'+DX_W+'">'
        +(pres.lbtrack?'<w:trackRevisions/>':'')
        +(pres.lbhy?'<w:autoHyphenation/>':'')
        +(pres.lbeo?'<w:evenAndOddHeaders/>':'')
        +'<w:footnotePr><w:footnote w:id="-1"/><w:footnote w:id="0"/></w:footnotePr>'
        /* Word has its Text Effects for a file of its 2010 kind */
        +(bodyXml.indexOf('<w14:')>=0?'<w:compat><w:compatSetting w:name='
          +'"compatibilityMode" w:uri="http://schemas.microsoft.com/office/'
          +'word" w:val="14"/></w:compat>':'')
        +'</w:settings>';
      var Z=JunoPptx._zip,zip=new Z();
      var OX='application/vnd.openxmlformats-officedocument.wordprocessingml.';
      var types='<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        +'<Default Extension="xml" ContentType="application/xml"/>'
        +'<Default Extension="png" ContentType="image/png"/>'
        +'<Default Extension="jpeg" ContentType="image/jpeg"/>'
        +'<Default Extension="gif" ContentType="image/gif"/>'
        +'<Override PartName="/word/document.xml" ContentType="'+OX+'document.main+xml"/>'
        +'<Override PartName="/word/styles.xml" ContentType="'+OX+'styles+xml"/>'
        +'<Override PartName="/word/numbering.xml" ContentType="'+OX+'numbering+xml"/>'
        +'<Override PartName="/word/settings.xml" ContentType="'+OX+'settings+xml"/>'
        +'<Override PartName="/word/footnotes.xml" ContentType="'+OX+'footnotes+xml"/>'
        +'<Override PartName="/word/comments.xml" ContentType="'+OX+'comments+xml"/>'
        +'<Override PartName="/word/header1.xml" ContentType="'+OX+'header+xml"/>'
        +'<Override PartName="/word/footer1.xml" ContentType="'+OX+'footer+xml"/>'
        +'<Override PartName="/word/header2.xml" ContentType="'+OX+'header+xml"/>'
        +'<Override PartName="/word/footer2.xml" ContentType="'+OX+'footer+xml"/>'
        +'<Override PartName="/word/header3.xml" ContentType="'+OX+'header+xml"/>'
        +'<Override PartName="/word/footer3.xml" ContentType="'+OX+'footer+xml"/>'
        +(dxLaterFirst()
          ?'<Override PartName="/word/header4.xml" ContentType="'+OX+'header+xml"/>'
          +'<Override PartName="/word/footer4.xml" ContentType="'+OX+'footer+xml"/>':'')
        +'<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
        +'<Default Extension="json" ContentType="application/json"/>';
      var cp=dxChartParts(zip,book);
      types+=cp.types;
      zip.addText('[Content_Types].xml',DX_XML+'<Types xmlns="http://schemas.'
        +'openxmlformats.org/package/2006/content-types">'+types+'</Types>');
      zip.addText('_rels/.rels',DX_XML+'<Relationships xmlns="'+DX_REL+'">'
        +'<Relationship Id="rId1" Type="'+DX_R+'/officeDocument" Target="word/document.xml"/>'
        +'<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
        +'</Relationships>');
      zip.addText('docProps/core.xml',DX_XML+'<cp:coreProperties xmlns:cp='
        +'"http://schemas.openxmlformats.org/package/2006/metadata/core-properties"'
        +' xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>'
        +dxEsc(pres.name||'logbook')+'</dc:title></cp:coreProperties>');
      zip.addText('word/document.xml',doc);
      zip.addText('word/styles.xml',dxStyles(base,font,body0));
      zip.addText('word/numbering.xml',dxNumbering(starts));
      zip.addText('word/settings.xml',settings);
      zip.addText('word/footnotes.xml',foot);
      zip.addText('word/comments.xml',cmx);
      /* the sources the citations name, for this editor opening the file
         again (Word keeps its own list; this part it does not read) */
      if(pres.bib&&Object.keys(pres.bib).length)
        zip.addText('junoview/bib.json',JSON.stringify(pres.bib));
      zip.addText('word/header1.xml',dxFurn('hdr',pres.head));
      zip.addText('word/footer1.xml',dxFurn('ftr',pres.foot));
      zip.addText('word/header2.xml',dxFurn('hdr',dxEven(pres.head)));
      zip.addText('word/footer2.xml',dxFurn('ftr',dxEven(pres.foot)));
      zip.addText('word/header3.xml',dxFurn('hdr',dxFirst('head')));
      zip.addText('word/footer3.xml',dxFurn('ftr',dxFirst('foot')));
      /* a later section's first page's, when one has its own (57h7) */
      if(dxLaterFirst()){
        zip.addText('word/header4.xml',dxFurn('hdr',dxFirstLater('head')));
        zip.addText('word/footer4.xml',dxFurn('ftr',dxFirstLater('foot')));
      }
      var rx='<Relationship Id="rId1" Type="'+DX_R+'/styles" Target="styles.xml"/>'
        +'<Relationship Id="rId2" Type="'+DX_R+'/numbering" Target="numbering.xml"/>'
        +'<Relationship Id="rId3" Type="'+DX_R+'/settings" Target="settings.xml"/>'
        +'<Relationship Id="rId4" Type="'+DX_R+'/footnotes" Target="footnotes.xml"/>'
        +'<Relationship Id="rId5" Type="'+DX_R+'/comments" Target="comments.xml"/>'
        +'<Relationship Id="rIdH" Type="'+DX_R+'/header" Target="header1.xml"/>'
        +'<Relationship Id="rIdF" Type="'+DX_R+'/footer" Target="footer1.xml"/>'
        +'<Relationship Id="rIdHE" Type="'+DX_R+'/header" Target="header2.xml"/>'
        +'<Relationship Id="rIdFE" Type="'+DX_R+'/footer" Target="footer2.xml"/>'
        +'<Relationship Id="rIdHF" Type="'+DX_R+'/header" Target="header3.xml"/>'
        +'<Relationship Id="rIdFF" Type="'+DX_R+'/footer" Target="footer3.xml"/>'
        +(dxLaterFirst()
          ?'<Relationship Id="rIdHF2" Type="'+DX_R+'/header" Target="header4.xml"/>'
          +'<Relationship Id="rIdFF2" Type="'+DX_R+'/footer" Target="footer4.xml"/>':'')
        +cp.rels;
      rels.imgs.forEach(function(im){
        rx+='<Relationship Id="'+im.id+'" Type="'+DX_R+'/image" Target="media/'
          +im.name+'"/>';
        zip.add('word/media/'+im.name,im.bytes);
      });
      rels.links.forEach(function(l){
        rx+='<Relationship Id="'+l.id+'" Type="'+DX_R+'/hyperlink" Target="'
          +dxEsc(l.url)+'" TargetMode="External"/>';
      });
      zip.addText('word/_rels/document.xml.rels',DX_XML+'<Relationships xmlns="'
        +DX_REL+'">'+rx+'</Relationships>');
      var blob=zip.blob(OX+'document');
      var left=Object.keys(skipped).map(function(k){
        var n=skipped[k];return n+' '+k+(n===1?'':'s');});
      var msg='.docx saved'+(left.length?' — not in it: '+left.join(', ')
        +' (the PDF has everything)':'');
      pptxDeliver(blob,spBase('logbook')+'.docx',msg);
      return {blob:blob,doc:doc,pictures:nPic,skipped:skipped};
    }));
  }
