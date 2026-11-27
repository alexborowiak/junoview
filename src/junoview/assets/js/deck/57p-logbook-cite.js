/* 57p-logbook-cite.js: citations and a reference list in a logbook's
   text. Part of the deck editor's single IIFE (see 00-page.js); it does
   not parse on its own. */
  /* ---- Citations in the running text ----
     The deck's citations (23-citations.js) are `[@key]` in the words,
     numbered by first appearance and drawn as [1] or (Smith, 2020). A
     logbook's words take part: the numbering walks its sections' text
     first, and in its column each `[@key]` is drawn as what it reads (an
     atom the caret steps over, its key kept underneath, so the words that
     are saved, searched and counted are still `[@key]`). References ›
     Insert citation opens the Citations pane, and its Cite puts the
     citation where the caret was in the text, not at the end of a box.
     References › Bibliography puts the reference list (a "References"
     heading and an entry a paragraph, hanging) where the caret is, and
     pressing it again brings the list up to date in place, as Contents is
     brought up to date. */
  /* every section's words, for the numbering */
  function lbCiteTexts(){
    if(!isLogbook()) return [];
    return lbSecList().map(function(r){
      var tx=lbTx();
      if(tx&&tx._lbKey===r.id) return tx.textContent||'';
      return textPage(lbFlowOf(r.id),0).t||'';
    });
  }
  /* each [@key] in a column drawn as what it reads */
  function lbCiteDecorate(tx){
    if(!tx||String(tx.textContent).indexOf('[@')<0&&String(tx.textContent).indexOf('\\cite')<0){
      $$('.lb-cite',tx).forEach(lbCiteLabel);
      return;
    }
    /* a regex of its own: citeSubst's replace resets the shared one's
       lastIndex, and an exec loop on it would never end */
    var re=new RegExp(CITE_RE.source,'g');
    var map=citeOrder(),walk=document.createTreeWalker(tx,NodeFilter.SHOW_TEXT),
      hits=[],n;
    while((n=walk.nextNode())){
      if(n.parentNode&&n.parentNode.closest&&n.parentNode.closest('.lb-cite')) continue;
      re.lastIndex=0;
      if(re.test(n.nodeValue)) hits.push(n);
    }
    hits.forEach(function(t){
      var v=t.nodeValue,frag=document.createDocumentFragment(),at=0,m;
      re.lastIndex=0;
      while((m=re.exec(v))){
        if(m.index>at) frag.appendChild(document.createTextNode(v.slice(at,m.index)));
        frag.appendChild(lbCiteAtom(m[0],map));
        at=m.index+m[0].length;
      }
      if(at<v.length) frag.appendChild(document.createTextNode(v.slice(at)));
      t.parentNode.replaceChild(frag,t);
    });
    $$('.lb-cite',tx).forEach(function(s){lbCiteLabel(s,map);});
  }
  function lbCiteAtom(raw,map){
    var s=document.createElement('span');
    s.className='lb-cite';
    s.setAttribute('contenteditable','false');
    var r=document.createElement('span');r.className='lb-cite-raw';
    r.textContent=raw;
    s.appendChild(r);
    lbCiteLabel(s,map);
    return s;
  }
  function lbCiteLabel(s,map){
    var raw=s.textContent||'';
    var shown=citeSubst(raw,map||citeOrder());
    if(s.getAttribute('data-show')!==shown) s.setAttribute('data-show',shown);
    s.title=raw;
  }
  /* the caret's last place in the running text, kept as a range, for a
     Cite pressed in the pane (which takes the focus) */
  /* ...as its paragraph and the place in its words, which survive the
     column being drawn again (a pane opening refits the page) */
  var lbCiteRange=null;
  function lbCiteNote(){
    var tx=lbEditor();
    if(!tx) return;
    var s=window.getSelection();
    if(!s||!s.rangeCount) return;
    var r=s.getRangeAt(0);
    if(!tx.contains(r.startContainer)) return;
    var p=paraAt(tx,r.startContainer,r.startOffset);
    if(!p) return;
    lbCiteRange={key:tx._lbKey,pres:pres,a:paraEls(tx).indexOf(p),
      ao:lbOffIn(p,r.startContainer,r.startOffset)};
  }
  /* CITE: the citation where the caret was; true when it went into the
     running text */
  function lbCiteInsert(key){
    if(!isLogbook()) return false;
    var k=lbCiteRange;
    if(k&&k.pres===pres&&k.key!==lbLiveKey()) lbEnterSection(k.key);
    var tx=lbTx();
    if(!tx) return false;
    var ps=paraEls(tx);
    if(k&&k.pres===pres&&k.key===tx._lbKey&&ps[k.a])
      lbCaretPut({a:k.a,ao:k.ao,b:k.a,bo:k.ao});
    else if(ps.length){
      /* nowhere known: at the end of the last paragraph */
      var lp=ps.length-1;
      lbCaretPut({a:lp,ao:(ps[lp].textContent||'').length,b:lp,
        bo:(ps[lp].textContent||'').length});
    } else if(!tx.isContentEditable&&tx._beginEdit) tx._beginEdit();
    var s=window.getSelection();
    if(!s.rangeCount) return false;
    var atom=null;
    edOp(tx,function(){
      var rr=s.getRangeAt(0);rr.collapse(false);
      atom=lbCiteAtom('[@'+key+']');
      /* a space before it, when it follows a word */
      var prev=rr.startContainer.nodeType===3?rr.startContainer.nodeValue
        .slice(0,rr.startOffset):'';
      if(prev&&!/\s$/.test(prev)) rr.insertNode(document.createTextNode(' '));
      rr.collapse(false);
      rr.insertNode(atom);
      var r2=document.createRange();r2.setStartAfter(atom);r2.collapse(true);
      s.removeAllRanges();s.addRange(r2);
    });
    if(tx.__jvFlush) tx.__jvFlush();
    markDirty();
    lbCiteDecorate(tx);
    lbCiteNote();
    lbSettleSoon(0);
    return true;
  }
  /* Bibliography: the reference list at the caret, or brought up to date
     where it is */
  function lbBibInsert(){
    var tx=lbEnsureEditor();
    if(!tx) return;
    flushTextEdits();
    /* in the deck's style, its titles in italics, under the style's own
       heading ("Works Cited" in MLA) */
    var lines=bibListParts().map(function(x){return x.html;});
    var head=(typeof citeStyleOf==='function'&&citeStyleOf(citeCfg().style).head)||'References';
    var html='<p data-st="bibh">'+esc(head)+'</p>'+(lines.length
      ?lines.map(function(l){return '<p data-st="bib">'+l+'</p>';}).join('')
      :'<p data-st="bib">Cite a source (References › Insert citation), then press Bibliography again</p>');
    var ps=paraEls(tx),f=-1,l=-1;
    ps.forEach(function(p,k){
      var st=p.getAttribute('data-st')||'';
      if(st==='bibh'||st==='bib'){if(f<0) f=k;l=k;}
    });
    var s=window.getSelection(),r=s&&s.rangeCount?s.getRangeAt(0):null;
    var cp=r?paraAt(tx,r.startContainer,r.startOffset):null;
    var tpl=document.createElement('template');tpl.innerHTML=html;
    edOp(tx,function(){
      if(f>=0){
        var anchor=ps[l].nextSibling;
        for(var k=f;k<=l;k++) ps[k].remove();
        tx.insertBefore(tpl.content,anchor);
      } else if(cp&&paraEmpty(cp)){
        tx.insertBefore(tpl.content,cp);cp.remove();
      } else {
        tx.insertBefore(tpl.content,cp?cp.nextSibling:null);
      }
    });
    paraDecorate(tx);
    if(tx.__jvFlush) tx.__jvFlush();
    markDirty();
    lbSettleSoon(0);
    toast(f<0?'References added — press Bibliography again to bring them up to date'
      :'References brought up to date',5000);
  }
  /* a list already in the words is brought up to date (the style
     changed), never one put in where there was none */
  function lbBibRefresh(){
    var tx=lbTx();
    if(!tx||!tx.querySelector('p[data-st="bibh"],p[data-st="bib"]')) return;
    var s=window.getSelection(),keep=null;
    try{keep=(typeof lbCaretGet==='function')?lbCaretGet():null;}catch(e){keep=null;}
    lbBibInsert();
    if(keep&&typeof lbCaretPut==='function') try{lbCaretPut(keep);}catch(e){}
    void s;
  }
  function lbCiteBoot(){
    /* References › Citations › Style */
    var ls=$('#lb-cite-style');
    if(ls){
      if(!ls.options.length&&typeof CITE_STYLES!=='undefined')
        CITE_STYLES.forEach(function(st){
          var o=document.createElement('option');o.value=st.id;o.textContent=st.name;
          ls.appendChild(o);});
      ls.addEventListener('mousedown',function(e){e.stopPropagation();});
      ls.addEventListener('change',function(){citeStyleSet(ls.value);});
      ls.addEventListener('focus',function(){ls.value=citeCfg().style;});
    }
    /* Insert citation is citeUiBoot's (23d-cite-ui.js): a list to pick
       from, on every file */
    var b=$('#lb-bib');
    if(b){
      b.addEventListener('mousedown',function(e){e.preventDefault();});
      b.addEventListener('click',function(){
        if(isLogbook()) lbBibInsert(); else citeBibDoor();});
    }
    document.addEventListener('selectionchange',function(){
      if(isLogbook()) lbCiteNote();
    });
    /* ...and at the press in the pane, before the focus leaves the text */
    document.addEventListener('mousedown',function(e){
      if(isLogbook()&&e.target.closest&&e.target.closest('#citepane')) lbCiteNote();
    },true);
  }
