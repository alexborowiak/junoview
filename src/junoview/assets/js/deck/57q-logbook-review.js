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
    lbFcDecorate(tx);
    var spans=$$('span[data-cm]',tx);
    if(!spans.length) return;
    var m=lbCmtMap();
    /* (drawing: no step of the column's undo) */
    refQuiet(tx,function(){
      spans.forEach(function(sp){
        var c=m[sp.getAttribute('data-cm')];
        sp.classList.toggle('cm-done',!!(c&&c.done));
        sp.classList.toggle('cm-gone',!c);
        if(c) sp.title='Comment: '+String(c.text||'').slice(0,120);
      });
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
      /* the word the caret is in or just after; at a word's first letter,
         that word */
      var r0=s.getRangeAt(0),p0=paraAt(tx,r0.startContainer,r0.startOffset),
        wd=/[\p{L}\p{N}\p{M}_\u2019'-]/u,by=['',''];
      if(p0) [0,1].forEach(function(k){
        var q0=document.createRange();q0.selectNodeContents(p0);
        q0[k?'setStart':'setEnd'](r0.startContainer,r0.startOffset);
        var t0=q0.toString().replace(/\u200b/g,'');
        by[k]=k?t0.charAt(0):t0.charAt(t0.length-1);
      });
      try{
        if(wd.test(by[0])||!wd.test(by[1])) s.modify('move','backward','word');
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
  /* the light taken off a comment's words, in the column or the model;
     where they were (lbCmtMark), when it was in the column */
  function lbCmtUnmark(id){
    var tx=lbTx(),done=null;
    if(tx){
      var sp=tx.querySelector('span[data-cm="'+id+'"]');
      if(sp){
        if(!tx.isContentEditable&&tx._beginEdit) tx._beginEdit();
        var pa=sp.closest('p'),k=paraEls(tx).indexOf(pa);
        eqOpenAll(tx);eqSoon();
        done={key:tx._lbKey,a:k,ao:pa?lbOffIn(pa,sp,0):0,
          bo:pa?lbOffIn(pa,sp,sp.childNodes.length):0};
        edOp(tx,function(){
          while(sp.firstChild) sp.parentNode.insertBefore(sp.firstChild,sp);
          sp.parentNode.removeChild(sp);
        });
        if(tx.__jvFlush) tx.__jvFlush();
      }
    }
    if(done) return done.a>=0?done:null;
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
  /* the section a comment's words are in, null once they are deleted */
  function lbCmtSec(id){
    var key=null,tx=lbTx();
    lbSecList().some(function(r){
      var h=tx&&tx._lbKey===r.id?tx.innerHTML:String(lbFlowOf(r.id).html||'');
      if(h.indexOf('data-cm="'+id+'"')>=0){key=r.id;return true;}
      return false;
    });
    return key;
  }
  /* to a comment's words: their section, them selected, in view */
  function lbCmtReveal(id){
    var key=lbCmtSec(id);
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
    toast(pres.lbtrack?'Track changes is on':'Track changes is off'
      +(lbAnyChange()?'. Marked changes stay until accepted or rejected':''),6000);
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
  /* what is in `r` marked deleted: words of your own insertion simply go,
     words already deleted stay as they are. What the caret steps over (a
     note's mark, a citation) is marked whole. Over several paragraphs each
     one after the first is joined to the one before it, and a table wholly
     inside loses its rows. */
  function lbTrackDelRange(tx,r){
    var a=paraAt(tx,r.startContainer,r.startOffset),
      b=paraAt(tx,r.endContainer,r.endOffset),over=[],rows=[],join=[];
    if(a&&b&&a!==b) for(var p=a;p;p=p===b?null:p.nextElementSibling) over.push(p);
    over.forEach(function(p){
      if(!p.hasAttribute('data-tbl')||rows.indexOf(p)>=0) return;
      var all=lbTblRows(p);
      if(all.indexOf(a)<0&&all.indexOf(b)<0) rows=rows.concat(all);
    });
    over.slice(1).forEach(function(p){
      var pv=p.previousElementSibling;
      while(pv&&rows.indexOf(pv)>=0) pv=pv.previousElementSibling;
      if(![p,pv].some(function(q){
        return !q||q.hasAttribute('data-tbl')||q.hasAttribute('data-obj')
          ||q.hasAttribute('data-nt');})) join.push(p);
    });
    var walk=document.createTreeWalker(tx,NodeFilter.SHOW_TEXT),nodes=[],n;
    while((n=walk.nextNode())) if(r.intersectsNode(n)
      &&!rows.some(function(q){return q.contains(n);})) nodes.push(n);
    nodes.forEach(function(t){
      var s=(t===r.startContainer)?r.startOffset:0;
      var e=(t===r.endContainer)?r.endOffset:t.nodeValue.length;
      var par=t.parentNode,mid=t;
      if(e<=s||!par||!par.closest||par.closest('del')) return;
      for(var up=par.closest('[contenteditable="false"]');up&&tx.contains(up);
          up=up.parentNode.closest('[contenteditable="false"]')) mid=up;
      if(mid!==t){
        /* (a note's own number is not its words) */
        if(mid.parentNode.closest('p[data-st="en"]')&&mid.hasAttribute('data-en'))
          return;
      } else {
        if(s>0) mid=t.splitText(s);
        if(e-s<mid.nodeValue.length) mid.splitText(e-s);
      }
      var ins=mid.parentNode.closest('ins');
      if(ins&&lbMine(ins)&&tx.contains(ins)){
        mid.parentNode.removeChild(mid);
        if(!ins.textContent) ins.parentNode.removeChild(ins);
        return;
      }
      var d=lbMark('del');
      mid.parentNode.insertBefore(d,mid);
      d.appendChild(mid);
    });
    lbTblGroups(rows).forEach(function(g){lbTrkDelRows(g,0,g.length-1);});
    /* a paragraph you put in yourself is joined at once: the end of the
       range is kept by a node of its own while its words move */
    var own=join.filter(function(p){
      if(lbTrkMine(p.getAttribute('data-rc'),'i')) return true;
      p.setAttribute('data-rc',lbTrkStamp('d'));
      return false;
    });
    if(!own.length) return;
    var stop=document.createTextNode(''),z=r.cloneRange();
    z.collapse(false);z.insertNode(stop);
    own.forEach(lbJoinPara);
    r.setEndBefore(stop);
    stop.parentNode.removeChild(stop);
  }
  /* rows, table by table */
  function lbTblGroups(rows){
    var out=[],at='';
    rows.forEach(function(p){
      var id=p.getAttribute('data-tbl');
      if(id!==at||!out.length) out.push([]);
      at=id;out[out.length-1].push(p);
    });
    return out;
  }
  /* what a command has just put in (a note's mark, a citation, a reference,
     and the space before it) is an insertion too with changes tracked */
  function lbTrackNew(tx,n,sp){
    if(!lbTrackOn()||!n||!n.parentNode||!tx.contains(n)) return;
    var up=n.parentNode.closest('ins,del');
    if(up&&tx.contains(up)){
      if(up.tagName==='INS'&&lbMine(up)) return;
      up.parentNode.insertBefore(n,up.nextSibling);sp=null;
    }
    var w=lbMark('ins');
    n.parentNode.insertBefore(w,n);
    if(sp&&sp.parentNode===w.parentNode) w.appendChild(sp);
    w.appendChild(n);
    var s=window.getSelection(),r=document.createRange();
    r.setStartAfter(w);r.collapse(true);
    s.removeAllRanges();s.addRange(r);
    lbTrackMerge(tx);
  }
  /* a typed or pasted run, as an insertion -- into your own insertion at
     the caret when there is one */
  function lbTrackInsert(tx,text){
    var s=window.getSelection();
    if(!s||!s.rangeCount) return;
    var did=edOp(tx,function(){
      var r=s.getRangeAt(0);
      if(!r.collapsed){
        r=r.cloneRange();
        lbTrackDelRange(tx,r);
        var end=r.cloneRange();end.collapse(false);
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
    /* across a paragraph's end with no words between: the join is marked
       on the second paragraph (accepted, the two become one), or made at
       once when that paragraph is one you put in yourself */
    var pa=paraAt(tx,r.startContainer,r.startOffset),
      pb=paraAt(tx,r.endContainer,r.endOffset);
    if(pa&&pb&&pa!==pb&&!String(r.toString()).replace(/[\s\u200b]/g,'')
       &&!r.cloneContents().querySelector('img,[contenteditable="false"]')){
      var c0=document.createRange();
      try{
        if(back) c0.setStart(r.endContainer,r.endOffset);
        else c0.setStart(r.startContainer,r.startOffset);
      }catch(e){c0=r;}
      c0.collapse(true);
      if(pa.hasAttribute('data-tbl')||pb.hasAttribute('data-tbl')){
        s.removeAllRanges();s.addRange(c0);
        toast('Track changes does not join a table to its words. Turn it '
          +'off to join them',5000);
        return;
      }
      /* (a paragraph joined at once leaves the page, and a caret in it goes
         where its words went) */
      var cn=c0.startContainer,co=c0.startOffset,pv=pb.previousElementSibling,
        k0=pv?pv.childNodes.length:0;
      if(pv&&pv.lastChild&&pv.lastChild.nodeName==='BR') k0--;
      edOp(tx,function(){
        if(lbTrkMine(pb.getAttribute('data-rc'),'i')) lbJoinPara(pb);
        else pb.setAttribute('data-rc',lbTrkStamp('d'));
      });
      try{
        if(!tx.contains(pb)){
          if(cn===pb||!tx.contains(cn)){cn=pv;co=Math.min(k0,pv.childNodes.length);}
          c0.setStart(cn,co);c0.collapse(true);
        }
      }catch(e){}
      try{s.removeAllRanges();s.addRange(c0);}catch(e){}
      lbTracked(tx,'del');
      return;
    }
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
  /* a paragraph joined to the one before it: its words go on the end of
     that one, which keeps its own style unless it has no words of its own */
  function lbJoinPara(p){
    var prev=p&&p.previousElementSibling;
    if(!prev||prev.tagName!=='P'||prev.hasAttribute('data-tbl')){
      if(p) p.removeAttribute('data-rc');
      return;
    }
    var last=prev.lastChild,at=paraEmpty(prev)&&!prev.hasAttribute('data-obj')
      &&!prev.querySelector('img,[contenteditable="false"]')?paraAttrs(p):null;
    if(at){
      at.rc=prev.getAttribute('data-rc')||'';
      if(prev.getAttribute('data-pb')==='1') at.pb=1;
    }
    /* an empty paragraph's <br> is not words */
    if(last&&last.nodeType===1&&last.tagName==='BR') prev.removeChild(last);
    while(p.firstChild){
      var c=p.firstChild;
      if(c.nodeType===1&&c.tagName==='BR'&&!c.nextSibling){p.removeChild(c);break;}
      prev.appendChild(c);
    }
    if(!prev.firstChild) prev.appendChild(document.createElement('br'));
    if(at) paraAttrsSet(prev,at);
    p.parentNode.removeChild(p);
  }
  /* changes side by side by the same person are one change: a word
     deleted a letter at a time is one deletion */
  function lbTrackMerge(tx){
    $$('ins,del',tx).forEach(function(ch){
      if(!ch.parentNode) return;
      /* one cut in two by a comment's light can be left with nothing in it */
      if(!ch.firstChild){ch.parentNode.removeChild(ch);return;}
      var nx=ch.nextSibling;
      for(;;){
        var gone=nx;
        /* (a piece of text left with no letters is nothing between them) */
        if(nx&&nx.nodeType===3&&!nx.nodeValue){
          nx=nx.nextSibling;gone.parentNode.removeChild(gone);continue;}
        if(!nx||nx.nodeType!==1||nx.tagName!==ch.tagName
           ||(nx.getAttribute('data-a')||'')!==(ch.getAttribute('data-a')||''))
          break;
        while(nx.firstChild) ch.appendChild(nx.firstChild);
        nx=nx.nextSibling;
        gone.parentNode.removeChild(gone);
      }
      ch.normalize();
    });
  }
  /* wired on the running text's element (lbWire) */
  var lbTrackSaid=false;
  /* a run command marking its own change of look (richSelectionEdit) */
  var lbFcBusy=false;
  /* a line break put in at the caret, an insertion like any words */
  function lbTrackBreak(tx){
    edOp(tx,function(){
      var s=window.getSelection();
      if(!s||!s.rangeCount) return;
      var r=s.getRangeAt(0),b=document.createElement('br'),
        z=document.createRange();
      r.insertNode(b);
      lbTrackNew(tx,b);
      /* a break at the end of its block shows only with another after it */
      var blk=b.closest('span[data-tp],span[data-td],p');
      z.setStartAfter(b);z.setEnd(blk,blk.childNodes.length);
      if(!z.toString()&&!z.cloneContents().querySelector('br,img'))
        blk.appendChild(document.createElement('br'));
      z.setStartAfter(b);z.collapse(true);
      s.removeAllRanges();s.addRange(z);
    });
    lbTracked(tx,'ins');
  }
  /* pasted lines in one cell: a row cannot hold a new paragraph */
  function lbTrackLines(tx,ls){
    ls.forEach(function(l,i){
      if(i) lbTrackBreak(tx);
      if(l) lbTrackInsert(tx,l);
    });
  }
  /* Words dragged to another place are two changes, out here and in there,
     and one step to undo. Whole words take one space with them and have one
     on each side where they land, as with changes not tracked (20
     wordsMoveWire). `text` is what is dropped, or nothing as the words are
     taken out. */
  var lbMove=null,lbMoveN=0;
  function lbTrackMove(tx,text){
    var s=window.getSelection(),j=edFlush(tx),m=lbMove;
    function top(){return j&&j.st[j.st.length-1];}
    if(text==null){
      var r=s.getRangeAt(0),had=top(),
        d=(lbMove=m={run:'move'+(++lbMoveN),whole:wdWhole(tx,true)}).whole
          ?wdSpare([wdBeside(tx,r.startContainer,r.startOffset)[0],
            wdBeside(tx,r.endContainer,r.endOffset)[1]]):'';
      if(d){
        var n=d==='forward',q=r.cloneRange();
        s.collapse(n?r.endContainer:r.startContainer,n?r.endOffset:r.startOffset);
        s.modify('extend',d,'character');
        if(/^\s$/.test(s.toString())){
          var g=s.getRangeAt(0);
          if(n) q.setEnd(g.endContainer,g.endOffset);
          else q.setStart(g.startContainer,g.startOffset);
        }
        s.removeAllRanges();s.addRange(q);
      }
      lbTrackDelete(tx,'deleteByDrag');
      if(top()===had) lbMove=null;
      else edRun(tx,m.run,true);
      return;
    }
    lbMove=null;
    if(m&&m.whole&&s.rangeCount){
      var at=s.getRangeAt(0);
      if(WD_OUT.test(wdBeside(tx,at.endContainer,at.endOffset)[1])) text+=' ';
      if(WD_IN.test(wdBeside(tx,at.startContainer,at.startOffset)[0]))
        text=' '+text;
    }
    lbTrackInsert(tx,text);
    if(m) edRun(tx,m.run,true);
  }
  function lbTrackWire(tx){
    if(tx._lbTrackWired) return;
    tx._lbTrackWired=true;
    tx.addEventListener('beforeinput',function(e){
      if(!lbTrackOn()) return;
      var t=e.inputType||'';
      if(t!=='insertFromDrop') lbMove=null;
      if(t==='insertText'||t==='insertReplacementText'||t==='insertFromDrop'){
        var text=e.data!=null?e.data:(e.dataTransfer?e.dataTransfer.getData('text/plain'):'');
        if(!text) return;
        e.preventDefault();
        if(t==='insertFromDrop') lbTrackMove(tx,text);
        else lbTrackInsert(tx,text);
      } else if(t==='deleteByDrag'){
        e.preventDefault();
        lbTrackMove(tx);
      } else if(/^delete/.test(t)&&t!=='deleteByCut'){
        e.preventDefault();
        lbTrackDelete(tx,t);
      } else if(t==='insertLineBreak'){
        e.preventDefault();
        edOneStep(tx,function(){
          if(!window.getSelection().isCollapsed)
            lbTrackDelete(tx,'deleteContentForward');
          lbTrackBreak(tx);
        });
      } else if(t==='insertParagraph'&&!window.getSelection().isCollapsed){
        /* Enter over words highlighted: they stay, struck through, after
           the new line, which is then a line of the first one's kind */
        e.preventDefault();
        edOneStep(tx,function(){
          lbTrackDelete(tx,'deleteContentBackward');
          document.execCommand(t,false,null);
        });
      }
    });
    /* a new paragraph is marked as put in (rejected, it joins the one
       before again); a change of format goes in unmarked, which is said
       once a visit */
    tx.addEventListener('input',function(e){
      if(!lbTrackOn()) return;
      var t=e.inputType||'';
      if(t==='insertParagraph'){
        var s=window.getSelection();
        var p=s&&s.rangeCount?paraAt(tx,s.anchorNode,s.anchorOffset):null;
        /* (a split copies the old paragraph's mark: the new half is new) */
        var was=p&&paraTc(p.getAttribute('data-rc')),pv=p&&p.previousElementSibling;
        if(p&&pv&&!p.hasAttribute('data-tbl')
           &&(!was||was===paraTc(pv.getAttribute('data-rc')))){
          p.setAttribute('data-rc',lbTrkStamp('i'));
          if(tx.__jvSoon) tx.__jvSoon();
        }
        return;
      }
      /* a look the browser gave by itself, not through the ribbon or
         the keys (richSelectionEdit marks those) */
      if(lbTrackSaid||!/^format/.test(t)||lbFcBusy) return;
      lbTrackSaid=true;
      toast('Track changes did not mark this change of format',6000);
    });
    /* A paste goes in as an insertion, its words only, a paragraph a line; in
       a table's cell its lines stay in the cell, and copied cells fill the
       cells from there. A picture or a notebook's figure goes on the page
       (30), as it does with changes not tracked. */
    tx.addEventListener('paste',function(e){
      if(!lbTrackOn()) return;
      var cd=e.clipboardData,text='',html='';
      try{text=(cd&&cd.getData('text/plain'))||'';
        html=(cd&&cd.getData('text/html'))||'';}catch(x){}
      var fig=cellClipOf(cd);
      if((fig&&cellRefHere(fig))||(!text.trim()&&clipboardImage(e))) return;
      e.preventDefault();e.stopImmediatePropagation();
      if(!text) return;
      var K=lbTblPick();
      if(K){
        if(!lbTblPasteTrk(K,html,text)) edOneStep(tx,function(){
          lbTrackLines(tx,text.replace(/\r/g,'').replace(/\n+$/,'').split('\n'));
        });
        return;
      }
      var ls=text.split(/\r?\n/).filter(function(l){return l.trim();});
      edOneStep(tx,function(){
        ls.forEach(function(l,i){
          if(i) document.execCommand('insertParagraph');
          lbTrackInsert(tx,l);
        });
      });
    },true);
  }
  /* ---- Tracked changes of format ----
     With changes tracked, a change of look is a change too, as in Word.
     Words given a new look (B, I, U, S, a colour, a highlight, a font, a
     size, Clear: every run command goes through richSelectionEdit) are
     wrapped in <span data-fc data-was>, `fc` saying who and when and `was`
     the words as they looked before, so Reject puts that back and Accept
     keeps the new look. A paragraph given a new style, alignment, level,
     marker or spacing (paraEdit) says so with `pf`, and `pfw` keeps its
     settings before. A run or a paragraph changed again keeps the first
     look it had; one changed back to that look is no change. Your own
     insertion takes a new look without a mark. */
  var LB_FC=/^f\d{1,15}(?::[\w .\x27-]{1,40})?$/;
  function lbFcOk(v){return LB_FC.test(String(v||''))?String(v):'';}
  function lbFcHtml(r){
    var d=document.createElement('div');d.appendChild(r.cloneContents());
    return d.innerHTML;
  }
  /* what a run looked like first: a part already marked is what its own
     mark says it was */
  function lbFcFirst(html){
    var t=document.createElement('template');t.innerHTML=html;
    $$('span[data-fc]',t.content).forEach(function(sp){
      var o=document.createElement('template');
      o.innerHTML=sanitizeRich(sp.getAttribute('data-was')||'').html;
      sp.parentNode.replaceChild(o.content,sp);
    });
    return sanitizeRich(t.innerHTML).html;
  }
  function lbFcCut(r,p){
    var q=document.createRange();q.selectNodeContents(p);
    if(r.compareBoundaryPoints(Range.START_TO_START,q)>0)
      q.setStart(r.startContainer,r.startOffset);
    if(r.compareBoundaryPoints(Range.END_TO_END,q)<0)
      q.setEnd(r.endContainer,r.endOffset);
    return q;
  }
  /* ...widened to the whole of each element whose words it covers, up to
     the paragraph or a mark: a command leaves the selection inside the
     <b> it made, and the mark goes round the <b> */
  function lbFcLift(q,p){
    for(;;){
      var a=q.commonAncestorContainer;
      if(a===p||!p.contains(a)) return q;
      if(a.nodeType===1&&a.matches('span[data-fc],ins,del')) return q;
      if(q.toString()!==a.textContent) return q;
      q.selectNode(a);
    }
  }
  /* before a run command: each paragraph's part of the selection */
  function lbFcBefore(el){
    if(!el||!el.classList.contains('lb-tx')||!lbTrackOn()) return null;
    var s=window.getSelection();
    if(!s||!s.rangeCount||s.isCollapsed) return null;
    var r=s.getRangeAt(0),ps=[];
    paraEls(el).forEach(function(p){
      if(!r.intersectsNode(p)) return;
      var q=lbFcCut(r,p);
      if(!q.collapsed) ps.push({p:p,h:lbFcHtml(q)});
    });
    return ps.length?{ps:ps}:null;
  }
  /* ...and after it: the parts marked, the selection kept */
  function lbFcAfter(el,fc){
    var s=window.getSelection();
    if(!s||!s.rangeCount) return;
    var r=s.getRangeAt(0),made=[];
    fc.ps.forEach(function(x){
      var p=x.p;
      if(!p.isConnected||!r.intersectsNode(p)) return;
      var q=lbFcCut(r,p);
      if(q.collapsed) return;
      lbFcLift(q,p);
      var top=q.commonAncestorContainer;
      top=top.nodeType===1?top:top.parentNode;
      var sp=top.closest&&top.closest('span[data-fc],ins,del');
      if(sp&&p.contains(sp)){
        if(sp.tagName==='SPAN') made.push(sp);
        return;
      }
      var was=lbFcFirst(x.h);
      var f=q.extractContents();
      $$('span[data-fc]',f).forEach(function(o){
        while(o.firstChild) o.parentNode.insertBefore(o.firstChild,o);
        o.parentNode.removeChild(o);
      });
      var w=document.createElement('span');
      w.setAttribute('data-fc',lbTrkStamp('f'));
      w.setAttribute('data-was',was);
      /* on the page before the words go in, so the words' undo records
         them going into it and a redo brings them back inside */
      q.insertNode(w);
      w.appendChild(f);
      made.push(w);
    });
    /* a look put back as it was is no change */
    var keep=made.filter(function(w){
      if(sanitizeRich(w.innerHTML).html!==w.getAttribute('data-was')) return true;
      while(w.firstChild) w.parentNode.insertBefore(w.firstChild,w);
      w.parentNode.removeChild(w);
      return false;
    });
    if(!keep.length) return;
    try{
      var r2=document.createRange();
      r2.setStart(keep[0],0);
      var z=keep[keep.length-1];r2.setEnd(z,z.childNodes.length);
      s.removeAllRanges();s.addRange(r2);
    }catch(e){}
    lbFcDecorate(el);
  }
  /* a paragraph's settings changed (paraEdit): `old` is what they were */
  function lbPfMark(e,old){
    var o={};
    try{o=JSON.parse(old)||{};}catch(x){o={};}
    var now=paraAttrs(e);
    ['rc','pf','pfw'].forEach(function(k){delete o[k];delete now[k];});
    /* (a mark of its own that changed is no change of look, and your own
       paragraph put in takes a look without one) */
    if(paraKey(paraNew(o,''))===paraKey(paraNew(now,''))) return;
    if(lbTrkMine(e.getAttribute('data-rc'),'i')) return;
    if(!e.hasAttribute('data-pf')){
      e.setAttribute('data-pf',lbTrkStamp('f'));
      e.setAttribute('data-pfw',JSON.stringify(o));
      return;
    }
    var first={};
    try{first=JSON.parse(e.getAttribute('data-pfw')||'{}')||{};}catch(x){}
    if(paraKey(paraNew(first,''))===paraKey(paraNew(now,''))){
      e.removeAttribute('data-pf');e.removeAttribute('data-pfw');
    }
  }
  function lbPfOn(el){
    return !!el&&el.classList.contains('lb-tx')&&lbTrackOn();
  }
  /* The words of a change of format as they are now, in the look they had:
     the letters they still share with what they were (`was`) at either end
     come from there, and what has been typed or struck out since stays, less
     the new look. */
  function lbFcBack(ch,was){
    var w=document.createTreeWalker(ch,NodeFilter.SHOW_TEXT),n,now=[],
      old=was.textContent,L=old.length,a=0,b=0;
    function mark(x){
      var m=x.parentNode.closest('ins,del');
      return m&&ch.contains(m)?m:null;
    }
    while((n=w.nextNode())){
      if(n.parentNode.closest('.an-eqat-v')) continue;
      for(var i=0;i<n.data.length;i++)
        now.push({n:n,i:i,c:n.data.charAt(i),m:mark(n)});
    }
    var N=now.length;
    while(a<N&&a<L&&!now[a].m&&now[a].c===old.charAt(a)) a++;
    while(b<N-a&&b<L-a&&!now[N-1-b].m&&now[N-1-b].c===old.charAt(L-1-b)) b++;
    function part(from,to){
      var r=document.createRange(),at=0,t,go=document.createTreeWalker(was,
        NodeFilter.SHOW_TEXT),set=false;
      r.setStart(was,0);r.setEnd(was,was.childNodes.length);
      while((t=go.nextNode())){
        var e=at+t.data.length;
        if(from&&!set&&from<e){r.setStart(t,from-at);set=true;}
        if(to<L&&to<=e){r.setEnd(t,to-at);break;}
        at=e;
      }
      return r.cloneContents();
    }
    if(a===L&&a===N) return was;
    var out=document.createDocumentFragment();
    if(a) out.appendChild(part(0,a));
    if(N-b>a){
      var x=now[a],y=now[N-1-b],r=document.createRange();
      if(x.m) r.setStartBefore(x.m); else r.setStart(x.n,x.i);
      if(y.m) r.setEndAfter(y.m); else r.setEnd(y.n,y.i+1);
      var f=r.cloneContents();
      $$('b,strong,i,em,u,s,strike,font,sub,sup,span',f).forEach(function(e){
        e.removeAttribute('style');e.removeAttribute('class');
        if(e.attributes.length) return;
        while(e.firstChild) e.parentNode.insertBefore(e.firstChild,e);
        e.parentNode.removeChild(e);
      });
      out.appendChild(f);
    }
    if(b) out.appendChild(part(L-b,L));
    return out;
  }
  /* A change over words of several looks is stored a piece to each look,
     every piece with the whole of the old words. Its pieces as one again. */
  function lbFcWhole(ch){
    function piece(n){
      return !!n&&n.nodeType===1&&n.tagName==='SPAN'
        &&n.getAttribute('data-fc')===ch.getAttribute('data-fc')
        &&n.getAttribute('data-was')===ch.getAttribute('data-was');}
    while(piece(ch.previousSibling)) ch=ch.previousSibling;
    while(piece(ch.nextSibling)){
      var x=ch.nextSibling;
      while(x.firstChild) ch.appendChild(x.firstChild);
      x.parentNode.removeChild(x);
    }
    return ch;
  }
  /* settled: Accept keeps the new look, Reject puts the first one back */
  function lbFcSettle(ch,accept){
    if(ch.tagName==='SPAN'){
      if(!ch.parentNode) return;
      ch=lbFcWhole(ch);
      if(accept){
        while(ch.firstChild) ch.parentNode.insertBefore(ch.firstChild,ch);
      } else {
        var t=document.createElement('template');
        t.innerHTML=sanitizeRich(ch.getAttribute('data-was')||'').html;
        ch.parentNode.insertBefore(lbFcBack(ch,t.content),ch);
      }
      ch.parentNode.removeChild(ch);
      return;
    }
    if(!accept){
      var o={};
      try{o=JSON.parse(ch.getAttribute('data-pfw')||'{}')||{};}catch(x){}
      var p=paraNew(o,'');p.rc=paraAttrs(ch).rc;
      paraAttrsSet(ch,p);
    }
    ch.removeAttribute('data-pf');ch.removeAttribute('data-pfw');
  }
  /* who changed the look, and when, on the words */
  function lbFcDecorate(tx){
    $$('span[data-fc],p[data-pf]',tx).forEach(function(e){
      var v=lbFcOk(e.getAttribute(e.tagName==='P'?'data-pf':'data-fc'));
      var who=v.split(':')[1]||'',when=+(v.slice(1).split(':')[0])||0;
      var t='Format changed'+(who?' by '+who:'')
        +(when?', '+new Date(when).toLocaleString():'')
        +'. Reject puts back the look it had';
      if(e.title!==t) e.title=t;
    });
  }
  /* every change in the live section, in order */
  /* (a row or a column's cells put in or deleted are changes too, and a
     change of look) */
  var LB_CHANGES='ins,del,p[data-rc],span[data-cc],span[data-fc],p[data-pf]';
  function lbChanges(tx){return tx?$$(LB_CHANGES,tx):[];}
  function lbHasChanges(h){
    return /<ins|<del|data-rc=|data-cc=|data-fc=|data-pf=/.test(String(h||''));
  }
  /* is anything marked, in any section */
  function lbAnyChange(){
    var tx=lbTx(),live=tx&&!tx.__lbDead?tx._lbKey:null;
    return lbSecList().some(function(r){
      return r.id===live?!!tx.querySelector(LB_CHANGES)
        :lbHasChanges(lbFlowOf(r.id).html);});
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
    /* a change of look (with a paragraph's own mark, if it has one) */
    if(ch.hasAttribute('data-fc')){lbFcSettle(ch,accept);return;}
    if(ch.hasAttribute('data-pf')){
      lbFcSettle(ch,accept);
      if(!ch.hasAttribute('data-rc')) return;
    }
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
    /* (no equation is an atom while its line's words are moved) */
    if(all){eqOpenAll(tx);eqSoon();}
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
    /* the caret's paragraph went with its change: on at the end of the one
       before it */
    var sl=window.getSelection();
    if(sl&&sl.rangeCount&&sl.anchorNode===tx)
      lbCaretTo(Math.max(0,sl.anchorOffset-1),sl.anchorOffset?1e6:0);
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
    if(!isLogbook()) return;
    cmtWhereSync();
    /* nothing marked: nothing to accept, reject or go to */
    var none=!lbAnyChange();
    ['lb-accept','lb-reject','lb-accall','lb-rejall','lb-chprev','lb-chnext']
      .forEach(function(id){
        var c=$('#'+id);
        if(c&&c.disabled!==none) c.disabled=none;});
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
