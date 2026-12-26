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
  /* The running text open where the caret last was, in its section; with
     none known, at the end of its last paragraph. A press in the
     References pane, a pop-up or a dialog has taken the focus by now. */
  function lbCiteOpen(){
    if(lbEditor()||lbCaretLast(true)) return lbTx();
    var tx=lbTx(),lp=tx?paraEls(tx).length-1:-1;
    if(!tx) return null;
    if(lp>=0){
      var ll=(paraEls(tx)[lp].textContent||'').length;
      lbCaretPut({a:lp,ao:ll,b:lp,bo:ll});
    } else if(!tx.isContentEditable&&tx._beginEdit) tx._beginEdit();
    return tx;
  }
  /* CITE: the citation where the caret was; true when it went into the
     running text */
  function lbCiteInsert(key){
    if(!isLogbook()) return false;
    var tx=lbCiteOpen();
    if(!tx) return false;
    var s=window.getSelection();
    if(!s.rangeCount) return false;
    var atom=null,sp=null;
    edOp(tx,function(){
      var rr=s.getRangeAt(0);rr.collapse(false);
      atom=lbCiteAtom('[@'+key+']');
      /* a space before it, when it follows a word */
      var prev=rr.startContainer.nodeType===3?rr.startContainer.nodeValue
        .slice(0,rr.startOffset):'';
      if(prev&&!/\s$/.test(prev)) rr.insertNode(sp=document.createTextNode(' '));
      rr.collapse(false);
      rr.insertNode(atom);
      var r2=document.createRange();r2.setStartAfter(atom);r2.collapse(true);
      s.removeAllRanges();s.addRange(r2);
      lbTrackNew(tx,atom,sp);
    });
    if(tx.__jvFlush) tx.__jvFlush();
    markDirty();
    lbCiteDecorate(tx);
    lbCaretNote();
    lbSettleSoon(0);
    return true;
  }
  /* ---- The list follows the citations ----
     A citation added, moved or deleted changes the numbers in the text, and
     the list changes with it. It is drawing rather than typing, so it joins
     the step of the words' undo that moved the citation. An entry that has
     been edited by hand is not one the library gives, and a list holding
     one is left as it is; the Bibliography button still writes it afresh.
     With nothing cited the list keeps one empty line, which the next
     citation fills. (LB_BIB_NONE is that line as older files have it.) */
  var LB_BIB_NONE='Cite a source (References › Insert citation), then press Bibliography again';
  /* an entry less its number and the letter after its year */
  function lbBibKey(t){
    return String(t||'').replace(/^\s*(?:\[\d+\]|\d+\.)\s*/,'')
      .replace(/(\d{4})[a-z](?![a-z0-9])/g,'$1').replace(/\s+/g,' ').trim();
  }
  /* the entries lists have held that were the library's own: one whose
     source has since been edited or removed is not one edited by hand */
  var lbBibMine={};
  /* the entries a list should hold, given the ones it has (their words),
     or null to leave it; `st`: the style they were written in */
  function lbBibWant(have,st){
    var want=bibListParts(),lib=bibLib(),known={};
    function same(a,b){
      return String(a||'').replace(/\s+/g,' ').trim()
        ===String(b||'').replace(/\s+/g,' ').trim();}
    if(!want.length) want=[{text:'',html:''}];
    want.forEach(function(w){lbBibMine[lbBibKey(w.text)]=1;});
    if(want.length===have.length
       &&want.every(function(w,i){return same(w.text,have[i]);})) return null;
    known['']=known[lbBibKey(LB_BIB_NONE)]=1;
    [citeCfg().style,st].forEach(function(s){
      if(s) Object.keys(lib).forEach(function(k){
        known[lbBibKey(citeStyleHouse(s)?csText(citeStyleEntry(s,lib[k],''))
          :bibFormat(lib[k]))]=1;});
    });
    return have.every(function(h){
      var k=lbBibKey(h);return known[k]||lbBibMine[k];})?want:null;
  }
  /* the words over the list: the style's own, or References */
  function lbBibHead(st){
    return (typeof citeStyleOf==='function'&&citeStyleOf(st).head)
      ||'References';
  }
  /* what the heading `was` becomes now the style has changed from `st`:
     only a heading in that style's own words changes, never your own */
  function lbBibHeadNow(was,st){
    var now=lbBibHead(citeCfg().style);
    return st&&String(was||'').trim()===lbBibHead(st)&&lbBibHead(st)!==now
      ?now:'';
  }
  function lbBibFollow(tx,st){
    var ps=tx?$$('p[data-st="bib"]',tx):[],did=false;
    if(ps.length){
      /* (a list with the caret in it waits, unless its style changed) */
      var s=window.getSelection(),
        at=!st&&s&&s.rangeCount&&document.activeElement===tx?s.anchorNode:null,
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
            if(p.textContent!==w.text) p.innerHTML=w.html||'<br>';
            last=p;
          });
          ps.slice(want.length).forEach(function(p){p.remove();});
        });
        lbDrawJoin(tx,function(){
          $$('p[data-st="bibh"]',tx).forEach(function(p){
            var h=lbBibHeadNow(p.textContent,st);
            if(h) p.textContent=h;});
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
      ps.forEach(function(p){
        var h=p.st==='bibh'&&lbBibHeadNow(paraPlain(p.h),st);
        if(h) p.h=esc(h);});
      ps=ps.filter(function(p,k){return p.st!=='bib'||k===f;});
      ps.splice.apply(ps,[f,1].concat(want.map(function(w){
        return paraNew({st:'bib'},w.html);})));
      parasStore(fl,0,ps);
      markDirty(true);
    });
  }
  /* the style changed, from `st`, or the sources did: the marks and the
     list written anew */
  function lbBibStyled(st){
    var tx=lbTx();
    if(!tx){lbBibOthers(null,st);return;}
    var c=lbCaretGet();
    /* a text that is not being typed in has no commit of its own. Opened
       before the list is written, since opening draws the stored words */
    if(!tx.isContentEditable&&tx._beginEdit
       &&tx.querySelector('p[data-st="bib"]')) tx._beginEdit();
    lbCiteDecorate(tx);
    if(lbBibFollow(tx,st)&&tx.__jvFlush) tx.__jvFlush();
    if(c) lbCaretPut(c);
    lbSettleSoon(0);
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
    var html='<p data-st="bibh">'+esc(lbBibHead(citeCfg().style))+'</p>'+(lines.length?lines:['<br>'])
      .map(function(l){return '<p data-st="bib">'+l+'</p>';}).join('');
    var ps=paraEls(tx),old=lbListOld(ps,/^bibh?$/,/^bib$/),f=old.length?0:-1;
    if(f<0&&!lines.length){
      toast('There is nothing to list yet. Cite a source first '
        +'(References › Insert citation)',6000);
      return;
    }
    var spot=f<0?lbListSpot(tx,ps):null;
    var tpl=document.createElement('template');tpl.innerHTML=html;
    edOp(tx,function(){
      if(f>=0) lbListSwap(tx,tpl.content,old);
      else lbListPut(tx,tpl.content,ps[spot.at],spot.before);
    });
    paraDecorate(tx);
    if(f<0) lbListAfter(tx,/^bib/);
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
  }
