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
     heading and an entry a paragraph, hanging) where the caret is. From
     then on the list follows the citations (lbBibFollow). */
  /* every section's words, for the numbering */
  function lbCiteTexts(){
    if(!isLogbook()) return [];
    return lbSecList().map(function(r){
      var tx=lbTx();
      if(tx&&tx._lbKey===r.id) return tx.textContent||'';
      return textPage(lbFlowOf(r.id),0).t||'';
    });
  }
  /* What the page writes into the words to draw them joins the step of
     their undo it was for (lbGapQuiet). The steps ahead stay: drawing is
     the same again when a redo comes to it. */
  function lbDrawJoin(tx,fn){
    var j=tx.__jvJ,re=j?j.re.slice():null;
    lbGapQuiet(tx,fn);
    if(j) j.re=re;
  }
  /* each [@key] in a column drawn as what it reads */
  function lbCiteDecorate(tx){
    lbCiteStyleShow();
    if(tx) lbDrawJoin(tx,function(){lbCiteDraw(tx);});
  }
  function lbCiteDraw(tx){
    if(String(tx.textContent).indexOf('[@')<0&&String(tx.textContent).indexOf('\\cite')<0){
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
  /* ---- The list follows the citations ----
     A citation added, moved or deleted changes the numbers in the text, and
     the list changes with it. It is drawing rather than typing, so it joins
     the step of the words' undo that moved the citation. An entry that has
     been edited by hand is not one the library gives, and a list holding
     one is left as it is; the Bibliography button still writes it afresh. */
  var LB_BIB_NONE='Cite a source (References › Insert citation), then press Bibliography again';
  /* an entry less its number and the letter after its year */
  function lbBibKey(t){
    return String(t||'').replace(/^\s*(?:\[\d+\]|\d+\.)\s*/,'')
      .replace(/(\d{4})[a-z](?![a-z0-9])/g,'$1').replace(/\s+/g,' ').trim();
  }
  /* the entries a list should hold, given the ones it has (their words),
     or null to leave it; `st`: the style they were written in */
  function lbBibWant(have,st){
    var want=bibListParts(),lib=bibLib(),known={};
    function same(a,b){
      return String(a||'').replace(/\s+/g,' ').trim()
        ===String(b||'').replace(/\s+/g,' ').trim();}
    if(!want.length) want=[{text:LB_BIB_NONE,html:esc(LB_BIB_NONE)}];
    if(want.length===have.length
       &&want.every(function(w,i){return same(w.text,have[i]);})) return null;
    known[lbBibKey(LB_BIB_NONE)]=1;
    [citeCfg().style,st].forEach(function(s){
      if(s) Object.keys(lib).forEach(function(k){
        known[lbBibKey(citeStyleHouse(s)?csText(citeStyleEntry(s,lib[k],''))
          :bibFormat(lib[k]))]=1;});
    });
    return have.every(function(h){return known[lbBibKey(h)];})?want:null;
  }
  function lbBibFollow(tx,st){
    var ps=tx?$$('p[data-st="bib"]',tx):[],did=false;
    if(ps.length){
      var s=window.getSelection(),
        at=s&&s.rangeCount&&document.activeElement===tx?s.anchorNode:null,
        want=at&&ps.some(function(p){return p.contains(at);})?null
          :lbBibWant(ps.map(function(p){return p.textContent;}),st);
      if(want){
        lbDrawJoin(tx,function(){
          var last=null;
          want.forEach(function(w,i){
            var p=ps[i];
            if(!p){
              p=document.createElement('p');p.className=ps[0].className;
              p.setAttribute('data-st','bib');
              last.parentNode.insertBefore(p,last.nextSibling);
            }
            if(p.textContent!==w.text) p.innerHTML=w.html;
            last=p;
          });
          ps.slice(want.length).forEach(function(p){p.remove();});
        });
        if(tx.__jvJ) tx.__jvJ.dirty=true;
        did=true;
      }
    }
    lbBibOthers(tx?tx._lbKey:null,st);
    return did;
  }
  /* ...and in the sections that are not on the page */
  function lbBibOthers(live,st){
    lbSecList().forEach(function(r){
      if(r.id===live) return;
      var fl=lbFlowOf(r.id);
      if(String(fl.html||'').indexOf('data-st="bib"')<0) return;
      var ps=parasFrom(fl,fl.text,fl.html),f=-1,n=0;
      ps.forEach(function(p,k){if(p.st==='bib'){if(f<0) f=k;n++;}});
      if(f<0) return;
      var want=lbBibWant(ps.filter(function(p){return p.st==='bib';})
        .map(function(p){return paraPlain(p.h);}),st);
      if(!want) return;
      ps=ps.filter(function(p,k){return p.st!=='bib'||k===f;});
      ps.splice.apply(ps,[f,1].concat(want.map(function(w){
        return paraNew({st:'bib'},w.html);})));
      parasStore(fl,0,ps);
      markDirty(true);
    });
  }
  /* the style changed, from `st`: the marks and the list in the new one */
  function lbBibStyled(st){
    var tx=lbTx();
    if(!tx){lbBibOthers(null,st);return;}
    lbCiteDecorate(tx);
    if(lbBibFollow(tx,st)&&tx.__jvFlush) tx.__jvFlush();
    else if(!tx.isContentEditable) lbBibStore(tx);
    lbSettleSoon(0);
  }
  /* (a text that is not being typed in has no commit of its own) */
  function lbBibStore(tx){
    if(!tx.querySelector('p[data-st="bib"]')) return;
    var c=lbCaretGet();
    if(tx._beginEdit) tx._beginEdit();
    if(tx.__jvJ) tx.__jvJ.dirty=true;
    if(tx.__jvFlush) tx.__jvFlush();
    if(c) lbCaretPut(c);
  }
  function lbCiteStyleShow(){
    var ls=$('#lb-cite-style'),st=citeCfg().style;
    if(ls&&ls.options.length&&ls.value!==st) ls.value=st;
  }
  /* Bibliography: the reference list at the caret, or written afresh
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
      :'<p data-st="bib">'+esc(LB_BIB_NONE)+'</p>');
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
    toast(f<0?'References added. The list changes as you cite'
      :'References written again',5000);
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
