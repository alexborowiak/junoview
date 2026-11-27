/* 57q-logbook-review.js: comments on a logbook's words, and tracked
   changes. Part of the deck editor's single IIFE (see 00-page.js); it does
   not parse on its own. */
  /* ---- Review ----
     Comments on words. The deck's comments (63-comments.js: s.comments,
     the Comments pane, reply, resolve, never printed) can be on words of a
     logbook: the words are marked <span data-cm="id"> in the running text
     and lit while editing (dim once resolved), and the comment says `cm`
     (its mark) and `q` (the words it was on, for its card). New comment
     (Review, Ctrl+Alt+M, the right-click menu) with words selected, or the
     caret in a word, comments on them; the card's link goes back to them,
     a click on lit words opens their card, and deleting the comment takes
     the light off the words.
     Tracked changes. Review › Track changes (the logbook's `lbtrack`):
     what is typed or pasted then goes in as an insertion,
     <ins data-a data-t>, and what is deleted stays, struck through, as a
     deletion, <del>, each saying who (the name given for live share, when
     there is one) and when. Your own insertion deleted again simply goes.
     Accept and Reject act on the change at the caret (or every change in
     the selection), Previous and Next go from one to the next through
     every section, and Accept all / Reject all settle the document.
     Changes show in the print and the export as they do on screen, as
     Word prints its markup; the plain words (counted, searched) leave
     deletions out. */
  /* ---- comments on words -------------------------------------------------- */
  function lbCmtMap(){
    var m={};
    (pres.slides||[]).forEach(function(s){
      cmtList(s).forEach(function(c){if(c&&c.cm) m[c.cm]=c;});
    });
    return m;
  }
  /* lit words, dim once resolved */
  function lbCmtDecorate(tx){
    var spans=$$('span[data-cm]',tx);
    if(!spans.length) return;
    var m=lbCmtMap();
    spans.forEach(function(sp){
      var c=m[sp.getAttribute('data-cm')];
      sp.classList.toggle('cm-done',!!(c&&c.done));
      sp.classList.toggle('cm-gone',!c);
      if(c) sp.title='Comment: '+String(c.text||'').slice(0,120);
    });
  }
  /* where a new comment on words goes: the selection in the running text
     (or the word the caret is in), as {sel, q}, or null */
  function lbCmtTarget(){
    if(!isLogbook()) return null;
    var tx=lbEditor();
    if(!tx) return null;
    var s=window.getSelection();
    if(!s||!s.rangeCount||!tx.contains(s.getRangeAt(0).startContainer)) return null;
    if(s.isCollapsed){
      try{
        s.modify('move','backward','word');
        s.modify('extend','forward','word');
      }catch(e){}
    }
    var r=s.getRangeAt(0);
    /* within one paragraph: a comment's light does not cross paragraphs */
    var pa=paraAt(tx,r.startContainer,r.startOffset),
        pb=paraAt(tx,r.endContainer,r.endOffset);
    if(!pa) return null;
    if(pb!==pa){r=r.cloneRange();r.setEnd(pa,pa.childNodes.length);}
    var q=String(r.toString()).replace(/\s+/g,' ').trim();
    if(!q) return null;
    var ps=paraEls(tx);
    return {key:tx._lbKey,a:ps.indexOf(pa),ao:lbOffIn(pa,r.startContainer,r.startOffset),
      bo:lbOffIn(pa,r.endContainer,r.endOffset),q:q.slice(0,80)};
  }
  function lbCmtId(){
    return 'm'+Date.now().toString(36)+Math.floor(Math.random()*1296).toString(36);
  }
  /* the words lit, for a comment just made */
  function lbCmtMark(sel,id){
    if(sel.key!==lbLiveKey()) lbEnterSection(sel.key);
    var tx=lbTx();
    if(!tx) return false;
    lbCaretPut({a:sel.a,ao:sel.ao,b:sel.a,bo:sel.bo});
    var s=window.getSelection();
    if(!s.rangeCount||s.isCollapsed) return false;
    edOp(tx,function(){
      var r=s.getRangeAt(0),sp=document.createElement('span');
      sp.setAttribute('data-cm',id);
      sp.appendChild(r.extractContents());
      r.insertNode(sp);
      var r2=document.createRange();r2.setStartAfter(sp);r2.collapse(true);
      s.removeAllRanges();s.addRange(r2);
    });
    if(tx.__jvFlush) tx.__jvFlush();
    lbCmtDecorate(tx);
    return true;
  }
  /* the light taken off a comment's words, in the column or the model */
  function lbCmtUnmark(id){
    var tx=lbTx(),done=false;
    if(tx){
      var sp=tx.querySelector('span[data-cm="'+id+'"]');
      if(sp){
        if(!tx.isContentEditable&&tx._beginEdit) tx._beginEdit();
        edOp(tx,function(){
          while(sp.firstChild) sp.parentNode.insertBefore(sp.firstChild,sp);
          sp.parentNode.removeChild(sp);
        });
        if(tx.__jvFlush) tx.__jvFlush();
        done=true;
      }
    }
    if(done) return;
    lbSecList().forEach(function(r){
      var fl=lbFlowOf(r.id),h=String(fl.html||'');
      if(h.indexOf('data-cm="'+id+'"')<0) return;
      var t=document.createElement('template');t.innerHTML=h;
      $$('span[data-cm="'+id+'"]',t.content).forEach(function(sp){
        while(sp.firstChild) sp.parentNode.insertBefore(sp.firstChild,sp);
        sp.parentNode.removeChild(sp);
      });
      parasStore(fl,0,parasParse(t.innerHTML,null));
    });
  }
  /* to a comment's words: their section, them selected, in view */
  function lbCmtReveal(id){
    var key=null;
    lbSecList().some(function(r){
      var tx=lbTx();
      if(tx&&tx._lbKey===r.id&&tx.querySelector('span[data-cm="'+id+'"]')){key=r.id;return true;}
      if(String(lbFlowOf(r.id).html||'').indexOf('data-cm="'+id+'"')>=0){key=r.id;return true;}
      return false;
    });
    if(key==null||!lbEnterSection(key)) return false;
    var tx=lbTx(),sp=tx&&tx.querySelector('span[data-cm="'+id+'"]');
    if(!sp) return false;
    if(!tx.isContentEditable&&tx._beginEdit) tx._beginEdit();
    try{
      var r=document.createRange();r.selectNodeContents(sp);
      var s=window.getSelection();s.removeAllRanges();s.addRange(r);
    }catch(e){}
    var rr=sp.getBoundingClientRect(),sr=stage.getBoundingClientRect();
    if(rr.top<sr.top+30||rr.bottom>sr.bottom-30){
      if(typeof svIgnoreUntil==='number') svIgnoreUntil=performance.now()+250;
      stage.scrollTop+=rr.top-sr.top-sr.height/3;
    }
    lbFollowCaret();
    return true;
  }
  /* a click on lit words opens their card */
  function lbCmtClick(e){
    var sp=e.target.closest&&e.target.closest('.lb-live span[data-cm]');
    if(!sp) return;
    var c=lbCmtMap()[sp.getAttribute('data-cm')];
    if(!c) return;
    cmtFlash=c.id;cmtScope='all';
    cmtShow(true);
  }
  /* ---- tracked changes -------------------------------------------------- */
  function lbTrackOn(){return !!(pres&&pres.lbtrack&&isLogbook());}
  function lbTrackToggle(){
    lbSwitch('lbtrack',lbReviewSync);
    toast(pres.lbtrack?'Track changes is on: what you type and delete is marked, to accept or reject'
      :'Track changes is off: the changes already marked stay until accepted or rejected',6000);
  }
  function lbMe(){
    var n=(typeof cmtBy==='function')?cmtBy():'';
    return String(n||'').replace(/[^\w .'-]/g,'').slice(0,40);
  }
  function lbMark(tag){
    var e=document.createElement(tag);
    var me=lbMe();
    if(me) e.setAttribute('data-a',me);
    e.setAttribute('data-t',String(Date.now()));
    return e;
  }
  function lbMine(el){
    return !!el&&(el.getAttribute('data-a')||'')===lbMe();
  }
  /* the text of `r` marked deleted: words of your own insertion simply go,
     words already deleted stay as they are */
  function lbTrackDelRange(tx,r){
    var walk=document.createTreeWalker(tx,NodeFilter.SHOW_TEXT),nodes=[],n;
    while((n=walk.nextNode())) if(r.intersectsNode(n)) nodes.push(n);
    nodes.forEach(function(t){
      var s=(t===r.startContainer)?r.startOffset:0;
      var e=(t===r.endContainer)?r.endOffset:t.nodeValue.length;
      if(e<=s) return;
      /* an atom is not split */
      var par=t.parentNode;
      if(par.closest&&par.closest('[contenteditable="false"]')) return;
      if(par.closest&&par.closest('del')) return;
      var mid=t;
      if(s>0) mid=t.splitText(s);
      if(e-s<mid.nodeValue.length) mid.splitText(e-s);
      var ins=mid.parentNode.closest&&mid.parentNode.closest('ins');
      if(ins&&lbMine(ins)&&tx.contains(ins)){
        mid.parentNode.removeChild(mid);
        if(!ins.textContent) ins.parentNode.removeChild(ins);
        return;
      }
      var d=lbMark('del');
      mid.parentNode.insertBefore(d,mid);
      d.appendChild(mid);
    });
  }
  /* a typed or pasted run, as an insertion -- into your own insertion at
     the caret when there is one */
  function lbTrackInsert(tx,text){
    var s=window.getSelection();
    if(!s||!s.rangeCount) return;
    var did=edOp(tx,function(){
      var r=s.getRangeAt(0);
      if(!r.collapsed){
        var end=r.cloneRange();end.collapse(false);
        lbTrackDelRange(tx,r);
        s.removeAllRanges();s.addRange(end);
        r=s.getRangeAt(0);
      }
      var host=r.startContainer.nodeType===3?r.startContainer.parentNode:r.startContainer;
      /* not inside a deletion: just after it */
      var del=host.closest&&host.closest('del');
      if(del&&tx.contains(del)){r=document.createRange();r.setStartAfter(del);r.collapse(true);
        host=del.parentNode;}
      var ins=host.closest&&host.closest('ins');
      var tn;
      if(ins&&lbMine(ins)&&tx.contains(ins)){
        if(r.startContainer.nodeType===3&&ins.contains(r.startContainer)){
          tn=r.startContainer;tn.insertData(r.startOffset,text);
          var r2=document.createRange();r2.setStart(tn,r.startOffset+text.length);
          r2.collapse(true);s.removeAllRanges();s.addRange(r2);
          return;
        }
        tn=document.createTextNode(text);r.insertNode(tn);
      } else {
        var mk=lbMark('ins');tn=document.createTextNode(text);mk.appendChild(tn);
        r.insertNode(mk);
      }
      var r3=document.createRange();r3.setStart(tn,tn.nodeValue.length);r3.collapse(true);
      s.removeAllRanges();s.addRange(r3);
      lbTrackMerge(tx);
    });
    lbTracked(tx,did&&'ins');
  }
  /* what is typed with changes tracked is put in the file as plain typing
     is (no input event says so), and a run of it is one step */
  function lbTracked(tx,kind){
    if(kind) edRun(tx,kind);
    if(tx.__jvSoon) tx.__jvSoon();
    lbSettleSoon();
  }
  function lbTrackDelete(tx,type){
    var s=window.getSelection();
    if(!s||!s.rangeCount) return;
    var back=/Backward/.test(type);
    if(s.isCollapsed){
      var unit=/Word/.test(type)?'word':/Line|Soft|Hard/.test(type)?'lineboundary':'character';
      try{s.modify('extend',back?'backward':'forward',unit);}catch(e){}
      /* past a deletion already there */
      for(var guard=0;guard<200;guard++){
        var t=String(s.toString());
        var r0=s.getRangeAt(0),c0=back?r0.startContainer:r0.endContainer;
        var el=c0.nodeType===3?c0.parentNode:c0;
        if(!(t===''||(el.closest&&el.closest('del')&&tx.contains(el.closest('del'))))) break;
        var before=s.toString().length;
        try{s.modify('extend',back?'backward':'forward','character');}catch(e){break;}
        if(s.toString().length===before) break;
      }
    }
    var r=s.getRangeAt(0).cloneRange();
    if(r.collapsed) return;
    /* across a paragraph's end only the words are marked; the paragraphs
       stay two */
    edOp(tx,function(){lbTrackDelRange(tx,r);lbTrackMerge(tx);});
    var c=document.createRange();
    try{
      if(back) c.setStart(r.startContainer,r.startOffset);
      else c.setStart(r.endContainer,r.endOffset);
    }catch(e){c=r;}
    c.collapse(true);
    s.removeAllRanges();s.addRange(c);
    lbTracked(tx);
  }
  /* changes side by side by the same person are one change: a word
     deleted a letter at a time is one deletion */
  function lbTrackMerge(tx){
    $$('ins,del',tx).forEach(function(ch){
      if(!ch.parentNode) return;
      var nx=ch.nextSibling;
      while(nx&&nx.nodeType===1&&nx.tagName===ch.tagName
            &&(nx.getAttribute('data-a')||'')===(ch.getAttribute('data-a')||'')){
        while(nx.firstChild) ch.appendChild(nx.firstChild);
        var gone=nx;nx=nx.nextSibling;
        gone.parentNode.removeChild(gone);
      }
      ch.normalize();
    });
  }
  /* wired on the running text's element (lbWire) */
  function lbTrackWire(tx){
    if(tx._lbTrackWired) return;
    tx._lbTrackWired=true;
    tx.addEventListener('beforeinput',function(e){
      if(!lbTrackOn()) return;
      var t=e.inputType||'';
      if(t==='insertText'||t==='insertReplacementText'||t==='insertFromDrop'){
        var text=e.data!=null?e.data:(e.dataTransfer?e.dataTransfer.getData('text/plain'):'');
        if(!text) return;
        e.preventDefault();
        lbTrackInsert(tx,text);
      } else if(/^delete/.test(t)&&t!=='deleteByCut'){
        e.preventDefault();
        lbTrackDelete(tx,t);
      }
    });
    /* a paste goes in as an insertion, its words only */
    tx.addEventListener('paste',function(e){
      if(!lbTrackOn()) return;
      var text=(e.clipboardData&&e.clipboardData.getData('text/plain'))||'';
      e.preventDefault();e.stopImmediatePropagation();
      if(!text) return;
      lbTrackInsert(tx,text.replace(/\r?\n/g,' '));
    },true);
  }
  /* every change in the live section, in order */
  /* (a row or a column's cells put in or deleted are changes too) */
  var LB_CHANGES='ins,del,p[data-rc],span[data-cc]';
  function lbChanges(tx){return tx?$$(LB_CHANGES,tx):[];}
  function lbHasChanges(h){
    return /<ins|<del|data-rc=|data-cc=/.test(String(h||''));
  }
  /* the change at the caret, or those the selection touches */
  function lbChangesAt(tx){
    var s=window.getSelection();
    if(!tx||!s||!s.rangeCount) return [];
    var r=s.getRangeAt(0),out=[];
    lbChanges(tx).forEach(function(ch){
      if(r.collapsed){
        if(ch.contains(r.startContainer)||ch===r.startContainer) out.push(ch);
      } else if(r.intersectsNode(ch)) out.push(ch);
    });
    return out;
  }
  function lbSettleChange(ch,accept){
    /* (a cell settled with its column earlier in the list has no mark left,
       and stays) */
    if(ch.tagName!=='INS'&&ch.tagName!=='DEL'){lbTrkSettle(ch,accept);return;}
    if(!ch.parentNode) return;
    var keep=(ch.tagName==='INS')===!!accept;
    if(keep){while(ch.firstChild) ch.parentNode.insertBefore(ch.firstChild,ch);}
    ch.parentNode.removeChild(ch);
  }
  function lbChangeDone(tx){
    if(tx.querySelector('p[data-tbl]')){lbTblNorm(tx);lbTblDress(tx,true);}
    paraDecorate(tx);
    if(tx.__jvFlush) tx.__jvFlush();
    markDirty();
    lbSettleSoon(0);
    lbReviewSync();
  }
  function lbAccept(all,accept){
    var tx=lbEnsureEditor();
    if(!tx) return;
    var list=all?lbChanges(tx):lbChangesAt(tx);
    if(!list.length){
      if(all){
        /* the other sections' too, in their words */
        var n=lbSettleAllIn(accept);
        toast(n?(n+' change'+(n===1?'':'s')+(accept?' accepted':' rejected'))
          :'No tracked changes',4000);
        return;
      }
      lbChangeStep(true);
      return;
    }
    var next=list[list.length-1];
    edOp(tx,function(){list.forEach(function(ch){lbSettleChange(ch,accept);});});
    var n=list.length+(all?lbSettleAllIn(accept,tx._lbKey):0);
    lbChangeDone(tx);
    if(!all) lbChangeStep(true,true);
    toast(n+' change'+(n===1?'':'s')+(accept?' accepted':' rejected'),3000);
    return next;
  }
  /* settle every change in the sections not on screen; returns how many */
  function lbSettleAllIn(accept,skip){
    var n=0;
    lbSecList().forEach(function(r){
      if(r.id===skip) return;
      var tx=lbTx();
      if(tx&&tx._lbKey===r.id) return;
      var fl=lbFlowOf(r.id),h=String(fl.html||'');
      if(!lbHasChanges(h)) return;
      var t=document.createElement('template');t.innerHTML=h;
      $$(LB_CHANGES,t.content).forEach(function(ch){lbSettleChange(ch,accept);n++;});
      parasStore(fl,0,parasParse(t.innerHTML,null));
    });
    if(n) markDirty();
    return n;
  }
  /* Previous / Next: the change before or after the caret, through every
     section */
  function lbChangeStep(fwd,quiet){
    var tx=lbEnsureEditor();
    if(!tx) return;
    var s=window.getSelection(),r=s&&s.rangeCount?s.getRangeAt(0):null;
    var list=lbChanges(tx),pick=null;
    if(r&&tx.contains(r.startContainer)){
      for(var i=0;i<list.length;i++){
        var ch=list[i];
        /* strictly after the caret (or the change it has selected) */
        if(fwd&&r.comparePoint(ch,0)===1){pick=ch;break;}
        if(!fwd&&r.comparePoint(ch,ch.childNodes.length)===-1) pick=ch;
      }
    } else pick=fwd?list[0]:list[list.length-1];
    if(!pick){
      /* on into the next section with changes */
      var secs=lbSecList(),me=-1;
      secs.forEach(function(x,k){if(x.id===tx._lbKey) me=k;});
      for(var j=1;j<secs.length&&!pick;j++){
        var x=secs[(me+(fwd?j:-j)+secs.length*2)%secs.length];
        var h=String(lbFlowOf(x.id).html||'');
        if(lbHasChanges(h)){
          lbEnterSection(x.id);
          var t2=lbEnsureEditor(),l2=lbChanges(t2);
          pick=fwd?l2[0]:l2[l2.length-1];tx=t2;
        }
      }
    }
    if(!pick){if(!quiet) toast('No more tracked changes',3000);return;}
    try{
      var r2=document.createRange();r2.selectNodeContents(pick);
      s.removeAllRanges();s.addRange(r2);
    }catch(e){}
    var pr=pick.getBoundingClientRect(),sr=stage.getBoundingClientRect();
    if(pr.top<sr.top+30||pr.bottom>sr.bottom-30){
      if(typeof svIgnoreUntil==='number') svIgnoreUntil=performance.now()+250;
      stage.scrollTop+=pr.top-sr.top-sr.height/3;
    }
    lbFollowCaret();
  }
  function lbReviewSync(){
    var b=$('#lb-track');
    if(b) b.setAttribute('aria-pressed',String(lbTrackOn()));
  }
  function lbReviewBoot(){
    var map={'lb-track':lbTrackToggle,
      'lb-accept':function(){lbAccept(false,true);},
      'lb-reject':function(){lbAccept(false,false);},
      'lb-accall':function(){lbAccept(true,true);},
      'lb-rejall':function(){lbAccept(true,false);},
      'lb-chprev':function(){lbChangeStep(false);},
      'lb-chnext':function(){lbChangeStep(true);},
      'lb-cmnew':function(){cmtNew(null);},
      'lb-cmpane':function(){var p=$('#compane');cmtShow(!p||p.hidden);}};
    Object.keys(map).forEach(function(id){
      var b=$('#'+id);
      if(!b) return;
      b.addEventListener('mousedown',function(e){e.preventDefault();});
      b.addEventListener('click',map[id]);
    });
  }
