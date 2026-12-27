/* 57m-logbook-notes.js: a logbook's footnotes.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Footnotes ----
     A footnote is a mark in the running text (<sup data-fn="id"> holding a
     zero-width space, drawn as its number by a CSS counter) and its words
     in pres.lbfn[id].t. The marks number themselves through the whole
     logbook (a section's column starts its count where the sections before
     it ended), so nothing is renumbered by hand and nothing goes stale.
     The notes go at the foot of the page their mark is on, above the
     bottom margin, under a short rule, as Word sets them. The settle (57h)
     puts the notes of each page in a block, measures it, and keeps that
     much of the page's foot clear of the text (a band like a page break's).
     A mark pushed onto the next page by its own note takes the note with
     it, and the settle goes round again until nothing moves. The blocks
     ride in the column, so every page (the editor's, a picture of another
     section's, a print) draws its own notes, and what the layout found
     (`fnp`: each page's notes and their height) is kept with its bands.
     Insert footnote (References, Ctrl+Alt+F) puts a mark at the caret and
     opens its note to type in; a click on a note opens it again. A mark
     deleted takes its note out of the document (the words stay in the file
     until the next note is made, so Ctrl+Z brings both back). */
  var LB_FN_SEP_PX=10;            /* the rule above the notes, and its room */
  function lbFnStore(){
    if(!pres.lbfn||typeof pres.lbfn!=='object') pres.lbfn={};
    return pres.lbfn;
  }
  function lbFnText(id){
    var f=(pres.lbfn||{})[id];
    return f&&typeof f.t==='string'?f.t:'';
  }
  /* is this footnote's mark in the words, in any section? */
  function lbFnMarked(id){
    var tx=lbTx(),at='data-fn="'+id+'"';
    return lbSecList().some(function(r){
      return (tx&&tx._lbKey===r.id?tx.innerHTML
        :String(lbFlowOf(r.id).html||'')).indexOf(at)>=0;});
  }
  /* the footnotes of a section, in the order of their marks */
  function lbFnIdsOf(key){
    var tx=lbTx();
    return (((tx&&tx._lbKey===key&&!tx.__lbDead?tx.innerHTML
      :String(lbFlowOf(key).html||'')).match(/<sup[^>]*data-fn="[^"]+"/g))||[])
      .map(function(x){return x.replace(/^.*data-fn="|"$/g,'');});
  }
  /* the marks in the sections before `key`, so its count starts after them */
  function lbFnOffset(key){
    var n=0;
    lbSecList().some(function(r){
      if(r.id===key) return true;
      var f=lbFlowOf(r.id);
      n+=(String(f.html||'').match(/<sup[^>]*data-fn="/g)||[]).length;
      return false;
    });
    return n;
  }
  /* the marks of a column, made atoms the caret steps over */
  function lbFnDecorate(tx){
    $$('sup[data-fn]',tx).forEach(function(s){
      if(s.getAttribute('contenteditable')!=='false')
        s.setAttribute('contenteditable','false');
      if(!s.classList.contains('lb-fnref')) s.classList.add('lb-fnref');
      if(!s.firstChild) s.textContent='​';
    });
  }
  /* each page's notes in the column: [{p, ids, nums, h}] for marks laid out
     in `tx`, numbered from `c.fn0` */
  function lbFnPlace(d2,tx,c){
    var refs=$$('sup[data-fn]',tx);
    if(!refs.length) return {bands:[],fnp:[]};
    var top=tx.getBoundingClientRect().top,byPage={},order=[];
    refs.forEach(function(r,i){
      var rr=r.getBoundingClientRect();
      var mid=((rr.top+rr.bottom)/2-top)/c.k;
      var p=Math.max(0,Math.floor(mid/c.pitch));
      if(!byPage[p]){byPage[p]={p:p,ids:[],nums:[]};order.push(byPage[p]);}
      byPage[p].ids.push(r.getAttribute('data-fn'));
      byPage[p].nums.push((c.fn0||0)+i+1);
    });
    var bands=[];
    order.forEach(function(e){
      e.h=lbFnMeasure(d2,e);
      bands.push({p:e.p,f:Math.max(0.15,(c.bh-e.h)/c.bh),fn:1});
    });
    return {bands:bands,fnp:order};
  }
  function lbFnHtml(e){
    var h='<div class="lb-fnsep"></div>';
    e.ids.forEach(function(id,i){
      var t=lbFnText(id);
      h+='<p class="lb-fn" data-fn="'+esc(id)+'"><span class="lb-fnn">'
        +e.nums[i]+'</span> '+esc(t)
        +'</p>';
    });
    return h;
  }
  /* a page's block of notes, measured in the column (paper px) */
  function lbFnMeasure(d2,e){
    var wrap=d2.firstElementChild;
    var m=document.createElement('div');
    m.className='lb-fnarea lb-fnmeasure';
    m.innerHTML=lbFnHtml(e);
    wrap.appendChild(m);
    var h=m.offsetHeight+LB_FN_SEP_PX;
    m.remove();
    return h;
  }
  /* the blocks drawn where their pages' feet are */
  function lbFnPaint(d2,fnp){
    var wrap=d2&&d2.firstElementChild,c=d2&&d2._lb;
    if(!wrap||!c) return;
    /* the note being typed in stays where it is, its block only moved */
    var keep=(lbFnOpen&&lbFnOpen.ed.isConnected&&wrap.contains(lbFnOpen.ed))
      ?lbFnOpen.ed.closest('.lb-fnarea'):null;
    $$('.lb-fnarea',wrap).forEach(function(n){if(n!==keep) n.remove();});
    /* in columns (57h7), drawn in them: a column's notes at its own foot */
    var nc=(c.cols>1&&!c.flat)?c.cols:1;
    function at(el,e){
      el.style.top=(Math.floor(e.p/nc)*c.pitch+c.bh-e.h+LB_FN_SEP_PX/2)
        .toFixed(2)+'px';
      if(nc>1){
        el.style.left=((e.p%nc)*(c.bw+c.cg)).toFixed(2)+'px';
        el.style.right='auto';el.style.width=c.bw.toFixed(2)+'px';
      }
    }
    (fnp||[]).forEach(function(e){
      if(e.p>=c.n+LB_EXTRA) return;
      if(keep&&keep.dataset.p===String(e.p)){
        at(keep,e);
        return;
      }
      var a=document.createElement('div');
      a.className='lb-fnarea';
      a.dataset.p=String(e.p);
      at(a,e);
      a.innerHTML=lbFnHtml(e);
      wrap.appendChild(a);
    });
  }
  /* Insert footnote: a mark at the caret, its note open to type in */
  function lbFnInsert(){
    var tx=lbEnsureEditor();
    if(!tx) return;
    var s=window.getSelection();
    if(!s||!s.rangeCount||!tx.contains(s.getRangeAt(0).startContainer)) return;
    if(tx.__jvFlush) tx.__jvFlush();
    lbFnGc();
    var id='n'+Date.now().toString(36)+Math.floor(Math.random()*1296).toString(36);
    lbFnStore()[id]={t:''};
    edOp(tx,function(){
      var r=s.getRangeAt(0);
      r.collapse(false);
      var sup=document.createElement('sup');
      sup.setAttribute('data-fn',id);
      sup.setAttribute('contenteditable','false');
      sup.className='lb-fnref';
      sup.textContent='​';
      r.insertNode(sup);
      var r2=document.createRange();r2.setStartAfter(sup);r2.collapse(true);
      s.removeAllRanges();s.addRange(r2);
      lbTrackNew(tx,sup);
    });
    if(tx.__jvFlush) tx.__jvFlush();
    markDirty();
    var d2=lbLive();
    if(d2) lbSettle(d2,false);
    setTimeout(function(){lbFnEdit(id);},30);
  }
  /* notes whose mark is in no section any more, nor in a version of a page
     that is not on show */
  function lbFnGc(){
    var st=pres.lbfn;
    if(!st) return;
    var all=lbSecList().map(function(r){return String(lbFlowOf(r.id).html||'');})
      .join('');
    var tx=lbTx();
    if(tx) all+=tx.innerHTML;
    all+=lbVerHtml();
    Object.keys(st).forEach(function(id){
      if(all.indexOf('data-fn="'+id+'"')<0) delete st[id];});
    if(!Object.keys(st).length) delete pres.lbfn;
  }
  /* a press on the ribbon: its tabs, or what they show */
  function lbOnRibbon(e){
    var t=e.target;
    return !!(t&&t.closest&&t.closest('#rbn-tabs,.rbn-grp'));
  }
  /* The ribbon works on the text. A press on it closes the note first, with
     the caret by the note's mark; with no caret in the text the font and
     its size would be every page's. */
  function lbFnRibbon(e){
    if(lbFnOpen&&lbOnRibbon(e)){lbFnClose();lbRibbonHold(e);}
  }
  /* ...and the press leaves the caret there (a box to type in takes it, and
     gives it back) */
  function lbRibbonHold(e){
    if(!e.target.closest('input,select,textarea')) e.preventDefault();
  }
  /* Typing a note: where it is, at its page's foot */
  var lbFnOpen=null;
  function lbFnEdit(id){
    var d2=lbLive();
    if(!d2) return;
    var p=d2.querySelector('.lb-fnarea .lb-fn[data-fn="'+id+'"]');
    if(!p) return;
    lbFnClose();
    var ed=document.createElement('span');
    ed.className='lb-fned';
    ed.contentEditable='true';
    ed.spellcheck=true;
    ed.textContent=lbFnText(id);
    var was=ed.textContent;
    ed.setAttribute('role','textbox');
    ed.setAttribute('aria-label','Footnote');
    var num=p.querySelector('.lb-fnn');
    p.textContent='';
    if(num) p.appendChild(num);
    p.appendChild(document.createTextNode(' '));
    p.appendChild(ed);
    p.classList.add('editing');
    /* What is typed is stored as it goes, so a save, an autosave or a
       closed tab has it; closing the note makes it one undo step. */
    var of=pres,typeT=null;
    function keep(){
      clearTimeout(typeT);
      var t=lbFnWords(ed);
      if(pres!==of||t===lbFnText(id)) return;
      lbFnStore()[id]={t:t};
      markDirty(true);
    }
    ed.__jvFlush=keep;
    liveEdOn(ed);
    ed.addEventListener('input',function(){
      clearTimeout(typeT);typeT=setTimeout(keep,900);});
    lbFnOpen={id:id,ed:ed,was:was};
    document.addEventListener('mousedown',lbFnRibbon,true);
    ed.addEventListener('keydown',function(e){
      /* (Save is the file's, not the note's) */
      if((e.ctrlKey||e.metaKey)&&!e.altKey&&(e.key==='s'||e.key==='S')){
        keep();return;}
      e.stopPropagation();
      if(e.key==='Escape'||(e.key==='Enter'&&!e.shiftKey)){
        e.preventDefault();lbFnClose();}
      /* (a note is plain words) */
      else if((e.ctrlKey||e.metaKey)&&!e.altKey&&/^[biu]$/i.test(e.key))
        e.preventDefault();
      /* with no words of the note's own to undo, the step before them:
         the document's, which for a new note is its mark */
      else if((e.ctrlKey||e.metaKey)&&!e.altKey&&!e.shiftKey
          &&(e.key==='z'||e.key==='Z')&&ed.textContent===was){
        e.preventDefault();lbFnClose();
        var t3=lbTx();
        if(t3) edHistory(t3,true);
      }
    });
    ['mousedown','click','dblclick'].forEach(function(t){
      ed.addEventListener(t,function(e){e.stopPropagation();});});
    /* a click somewhere else closes it and leaves the caret there */
    ed.addEventListener('blur',function(){
      setTimeout(function(){
        if(lbFnOpen&&lbFnOpen.ed===ed){lbFnOpen.away=1;lbFnClose();}
      },0);
    });
    try{
      ed.focus({preventScroll:true});
      var r=document.createRange();r.selectNodeContents(ed);r.collapse(false);
      var s=window.getSelection();s.removeAllRanges();s.addRange(r);
    }catch(e){}
    lbFnShow(p);
  }
  /* the note being typed (or the caret back from it) in sight: the notes
     sit at the page's foot, often below the view */
  function lbFnShow(el){
    var er=el.getBoundingClientRect(),sr=stage.getBoundingClientRect(),dy=0;
    if(er.bottom>sr.bottom-28) dy=er.bottom-(sr.bottom-28);
    else if(er.top<sr.top+28) dy=er.top-(sr.top+28);
    if(Math.abs(dy)<1) return;
    if(typeof svIgnoreUntil==='number') svIgnoreUntil=performance.now()+250;
    stage.scrollTop+=dy;
  }
  /* Find lands on words of a note: the caret by its mark, and the words lit
     where they are, at the page's foot (once the page has drawn them) */
  function lbFnReveal(id,key,st,ln){
    if(!lbEnterSection(key)) return;
    var tx=lbEnsureEditor(),mk=tx&&tx.querySelector('sup[data-fn="'+id+'"]');
    if(!mk) return;
    lbGoPara(paraEls(tx).indexOf(paraAt(tx,mk,0)),key);
    mk=tx.querySelector('sup[data-fn="'+id+'"]');
    var r=document.createRange(),s=window.getSelection();
    r.setStartAfter(mk);r.collapse(true);
    s.removeAllRanges();s.addRange(r);
    (function lit(n){
      var d2=lbLive(),p=d2&&d2.querySelector('.lb-fnarea .lb-fn[data-fn="'
        +id+'"]'),t=p&&p.lastChild;
      if(!t||t.nodeType!==3){if(n) setTimeout(lit,80,n-1);return;}
      lbFnShow(p);
      if(!window.CSS||!CSS.highlights||typeof window.Highlight!=='function')
        return;
      var q=document.createRange(),L=t.nodeValue.length;
      q.setStart(t,Math.min(L,1+st));q.setEnd(t,Math.min(L,1+st+ln));
      CSS.highlights.set('jv-find',new window.Highlight(q));
    })(6);
  }
  function lbFnWords(ed){
    return String(ed.textContent||'').replace(/\s+/g,' ').trim();
  }
  function lbFnClose(){
    var o=lbFnOpen;
    if(!o) return;
    lbFnOpen=null;
    document.removeEventListener('mousedown',lbFnRibbon,true);
    liveEdOff(o.ed);
    var t=lbFnWords(o.ed);
    if(t!==lbFnText(o.id)||t!==o.was){
      lbFnStore()[o.id]={t:t};
      markDirty();
    }
    var d2=lbLive();
    if(d2) lbSettle(d2,false);
    else if(typeof renderSlide==='function') renderSlide();
    /* back to the running text, just after the note's mark, as Word goes
       back to the document */
    var tx=lbTx(),mk=tx&&tx.querySelector('sup[data-fn="'+o.id+'"]');
    if(mk&&!o.away){
      var t2=lbEnsureEditor();
      if(t2){
        lbFnDecorate(t2);
        mk=t2.querySelector('sup[data-fn="'+o.id+'"]');
        if(mk){
          try{
            var r=document.createRange();r.setStartAfter(mk);r.collapse(true);
            var s=window.getSelection();s.removeAllRanges();s.addRange(r);
          }catch(e){}
          lbFnShow(mk);
        }
      }
    }
  }
  /* a click on a note in the live column opens it */
  function lbFnClick(e){
    var p=e.target.closest&&e.target.closest('.lb-fnarea .lb-fn');
    if(!p||p.classList.contains('editing')) return false;
    if(!lbLive()||!lbLive().contains(p)) return false;
    e.preventDefault();e.stopPropagation();
    lbFnEdit(p.getAttribute('data-fn'));
    return true;
  }
  function lbFnBoot(){
    var b=$('#lb-fn');
    if(b){
      b.addEventListener('mousedown',function(e){e.preventDefault();});
      b.addEventListener('click',lbFnInsert);
    }
  }
