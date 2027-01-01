/* 57o-logbook-inline.js: a picture in line with a logbook's text, moving
   with it. Part of the deck editor's single IIFE (see 00-page.js); it
   does not parse on its own. */
  /* ---- In line with text ----
     Word's default, "In line with text": the picture holds a line of the
     running text to itself (a paragraph marked data-obj with the picture's
     id, as tall as the picture) and is drawn where that line is. Words
     typed above it push the line down, and the picture goes with it: onto
     the next page when its line does (the line is a block the page's foot
     cannot share, so a picture is never cut by a page). The picture is
     still an object on a page (selected, sized, cropped, captioned as any
     other) and moves from page to page (slide to slide) as its line does;
     sized taller, its line grows; aligned left, centre or right with the
     paragraph's alignment.
     A picture, figure or chart put into a logbook while the caret is in
     the running text goes in line where the caret was; Object › Wrap text
     › In line with text puts any object in line at the paragraph nearest
     it, and any other wrap takes it out of line where it stands. Deleting
     the picture deletes its line; deleting its line leaves the picture
     where it was, wrapped Square. */
  var LB_INLINE_KINDS={image:1,cell:1,chart:1,table:1,flip:1,video:1,draw:1,
    rect:1,code:1,html:1,web:1};
  /* the object `oid` on the pages of section `key`: {s, i, a, k} */
  function lbObjFind(oid,key){
    var run=lbRunOf(key),hit=null;
    for(var j=0;j<run.n&&!hit;j++){
      var s=pres.slides[run.at+j];
      (s.annots||[]).some(function(a,i){
        if(a&&a.oid===oid){hit={s:s,i:i,a:a,k:run.at+j};return true;}
        return false;
      });
    }
    return hit;
  }
  /* The pictures in line with the words `ps` of section `key`, each on a
     page of that section with its caption; the settle then puts it on the
     page its line is on. For words that changed section (57k). */
  function lbObjGather(key,ps){
    var to=pres.slides[lbRunOf(key).at];
    ps.forEach(function(p){
      if(!p.obj||!to||lbObjFind(p.obj,key)) return;
      pres.slides.some(function(s){
        var a=(s.annots||[]).filter(function(x){return x&&x.oid===p.obj;})[0];
        if(!a) return false;
        var cap=(s.annots||[])[capOfFig(s,a)];
        s.annots=s.annots.filter(function(x){return x!==a&&x!==cap;});
        to.annots=(to.annots||[]).concat(cap?[a,cap]:[a]);
        return true;
      });
    });
  }
  /* the height a picture's line holds, in the column's paper px */
  function lbObjLineH(got,c){
    var q=lbOutline(got.s,got.a);
    return Math.max(8,Math.min(c.bh,(q.b-q.t)/100*c.H));
  }
  /* The room its caption takes under it, so the next line starts below
     the caption and not under it: its lines as they are drawn, and a
     little under the last. */
  function lbObjCapH(got,c){
    var ci=capOfFig(got.s,got.a);
    if(ci<0) return 0;
    var ca=got.s.annots[ci],f=c.H*(+ca.size||1.8)/100,q=boxIns(ca),
      h=lbDrawn(got.s,ca)[1]/100*c.H,
      n=Math.max(1,Math.round((h-(q[1]+q[3])/100*c.H)/f/(+ca.lh||1.35))),
      gap=Math.max(0,(+ca.y||0)-lbOutline(got.s,got.a).b)/100*c.H;
    return Math.min(c.bh/2,gap+Math.max(h,n*f*1.3+f*0.9));
  }
  /* each line held by a picture, as tall as its picture (render time:
     the stored paragraph is only its mark) */
  function lbObjDecorate(tx,c){
    /* (drawing, not a step: a picture's line that grew or shrank with the
       page would take a press of Ctrl+Z that undoes nothing) */
    refQuiet(tx,function(){lbObjDraw(tx,c);});
  }
  function lbObjDraw(tx,c){
    $$('p[data-obj]',tx).forEach(function(p){
      if(p.getAttribute('contenteditable')!=='false')
        p.setAttribute('contenteditable','false');
      var got=lbObjFind(p.getAttribute('data-obj'),c.key);
      var h=got?Math.min(c.bh,lbObjLineH(got,c)+lbObjCapH(got,c)):12;
      var box=p.querySelector('.lb-objbox');
      if(!box||p.childNodes.length!==1){
        p.textContent='';
        box=document.createElement('span');box.className='lb-objbox';
        p.appendChild(box);
      }
      var hs=h.toFixed(2)+'px';
      if(box.style.height!==hs) box.style.height=hs;
      /* At least as wide as its picture. A block that makes its own layout
         shrinks to whatever room the floats beside it leave. At a page's
         foot that is none, and a line no wider than nothing would sit
         across the break with its picture cut by it. A line that cannot be
         narrower than its picture goes on below them, to the next page. */
      var mq=got&&lbOutline(got.s,got.a),
        mw=mq?Math.min(c.bw,(mq.r-mq.l)/100*c.W).toFixed(2)+'px':'';
      if(p.style.minWidth!==mw) p.style.minWidth=mw;
      p.classList.toggle('lb-objmiss',!got);
    });
  }
  /* an object moved by so much of the page: a line by its points */
  function lbObjShift(a,dx,dy){
    function by(v,d){return Math.round(((+v||0)+d)*1000)/1000;}
    if(a.k!=='arrow'){a.x=by(a.x,dx);a.y=by(a.y,dy);return;}
    a.x1=by(a.x1,dx);a.x2=by(a.x2,dx);a.y1=by(a.y1,dy);a.y2=by(a.y2,dy);
    if(a.mid) a.mid=arrowMids(a).map(function(m){return [by(m[0],dx),by(m[1],dy)];});
  }
  /* The object you had selected is on another page now (lbObjPlace): dragged
     there, or grown until its own had no room for it. That page is the one
     edited, with the object selected and in view. */
  var lbObjOn='';
  function lbObjFollow(){
    var id=lbObjOn,k=-1,i=-1;
    lbObjOn='';
    if(!id||mode!=='edit') return;
    pres.slides.some(function(s,n){
      i=(s.annots||[]).findIndex(function(a){return !!a&&a.oid===id;});
      k=n;
      return i>=0;
    });
    if(i<0) return;
    if(k!==cur){
      svFromScroll=true;
      try{go(k);}finally{svFromScroll=false;}
    }
    var layer=stage.querySelector('.annot-layer');
    if(!layer) return;
    selectAnnot(layer,i);
    selSee();
  }
  /* After the settle: every picture is drawn where its line now is (the
     page its line is on, and the line's place on it). Returns whether any
     moved. */
  function lbObjPlace(d2){
    var c=d2&&d2._lb,tx=d2&&d2.querySelector('.lb-tx');
    if(!c||!tx||!c.live) return false;
    var lines=$$('p[data-obj]',tx);
    if(!lines.length) return false;
    var top=tx.getBoundingClientRect().top,moved=false,curS=pres.slides[cur];
    /* whether the deck was as its last undo step left it, asked before the
       first change (the move then goes into that step) */
    var clean=null;
    function before(){if(clean===null) clean=lbHistClean();}
    lines.forEach(function(p){
      var got=lbObjFind(p.getAttribute('data-obj'),c.key);
      if(!got) return;
      var r=p.getBoundingClientRect();
      var t=(r.top-top)/c.k,pg=Math.max(0,Math.floor((t+1)/c.pitch));
      /* in columns (57h7) a row of them is a page, and the line is in
         one of them, so far across */
      pg=Math.min(pg,(c.rows||c.n)-1);
      var y=t-pg*c.pitch;
      var a=got.a,q=lbOutline(got.s,a),wpx=(q.r-q.l)/100*c.W;
      var al=p.getAttribute('data-al')||'';
      var off=al==='c'?(c.bw-wpx)/2:al==='r'?(c.bw-wpx):0;
      off=Math.max(0,off);
      if(c.cols>1){
        var ci0=Math.floor((r.left-tx.getBoundingClientRect().left)/c.k/(c.bw+c.cg)+0.01);
        off+=Math.max(0,Math.min(c.cols-1,ci0))*(c.bw+c.cg);
      }
      var nx=Math.round((c.bx+off)/c.W*100*1000)/1000;
      var ny=Math.round((c.by+y)/c.H*100*1000)/1000;
      /* Its caption goes with it. A caption is tied to its figure on the
         figure's own page (capOfFig), so a picture that flowed to the next
         page would leave its caption behind, lose its number, and every
         reference to it would read "has no numbered caption". The caption
         moves by the same step, to the same page. */
      var ci=capOfFig(got.s,a),capA=ci>=0?got.s.annots[ci]:null;
      var dx=Math.abs(q.l-nx)>0.05?nx-q.l:0,dy=Math.abs(q.t-ny)>0.05?ny-q.t:0;
      if(a.anch){
        before();
        var d=lbDrawn(got.s,a),own=anchorPos(a,d[0],d[1]);
        a.x=own.x;a.y=own.y;delete a.anch;moved=true;
      }
      if(dx||dy){
        before();moved=true;
        lbObjShift(a,dx,dy);
        if(capA) lbObjShift(capA,dx,dy);
      }
      var want=c.at0+pg;
      if(want!==got.k&&pres.slides[want]){
        before();
        /* the higher index first, so the lower one is still where it was */
        var take=[got.i];
        if(capA) take.push(ci);
        take.sort(function(p1,p2){return p2-p1;});
        var out={};
        take.forEach(function(k){out[k]=got.s.annots.splice(k,1)[0];});
        take.slice().reverse().forEach(function(k){
          pres.slides[want].annots.push(out[k]);});
        /* the object you had selected goes with it (lbObjFollow) */
        if(got.s===curS&&(selAnnot===got.i||(capA&&selAnnot===ci))){
          lbObjOn=(selAnnot===ci?capA:a).oid||'';
          selAnnot=null;selSet=[];}
        /* ...and one selected after it on this page is one place up:
           left as it was, the selection named the next object, and Cut
           or Delete took that one too */
        else if(got.s===curS){
          var up=function(i){
            if(typeof i!=='number') return i;
            var n=i;
            take.forEach(function(k){if(k<i) n--;});
            return n;
          };
          selAnnot=up(selAnnot);
          selSet=(selSet||[]).map(up);
        }
        moved=true;
      }
    });
    if(moved){
      markDirty('laid');
      if(clean) histSnap=histState();
      svPaintSoonLb();
    }
    return moved;
  }
  /* the paragraph of `key`'s column nearest a point on page k (paper px
     from the column's top), as an index, for an object put in line */
  function lbObjParaAt(tx,c,k,yPx){
    var ps=paraEls(tx),top=tx.getBoundingClientRect().top,best=0,bd=1e9;
    var want=(k-c.at0)*c.pitch+yPx;
    ps.forEach(function(p,i){
      var r=p.getBoundingClientRect(),t=(r.top-top)/c.k;
      var d=Math.abs(t-want);
      if(d<bd){bd=d;best=i;}
    });
    return best;
  }
  /* PUT object `a` in line: its line before paragraph `at` of the live
     column (or after, `after`) */
  /* Both write the section's words in the model, not through the column,
     so the object stays the one selected (typing into the column would
     select the running text); the column is drawn again from them. */
  function lbObjWords(key){
    var tx=lbTx();
    if(tx&&tx._lbKey===key){
      if(tx.__jvFlush) tx.__jvFlush();
      flushTextEdits();
      tx.__lbDead=1;
    }
    var fl=lbFlowOf(key);
    return parasFrom(fl,fl.text,fl.html||'');
  }
  var lbInlineGen=0;
  function lbObjInline(a,at,after,caret,fold){
    if(!a) return false;
    ensureOids(pres.slides[cur]);
    if(!a.oid) return false;
    var key=lbLiveKey(),ps=lbObjWords(key);
    var i=Math.max(0,Math.min(at,ps.length));
    /* not inside a table: after it */
    if(ps[i]&&ps[i].tbl){
      var tb=ps[i].tbl;
      while(i<ps.length&&ps[i]&&ps[i].tbl===tb) i++;
      after=false;
    }
    if(after&&ps.length) i=Math.min(ps.length,i+1);
    ps.splice(i,0,paraNew({obj:a.oid,al:'c'},'​'));
    /* text to go on with after a picture at the very end */
    if(i===ps.length-1) ps.push(paraNew({},''));
    lbSecStore(key,ps);
    a.wrap='inline';
    delete a.wside;delete a.anch;
    /* (`fold`: part of the step just taken, the picture's coming) */
    if(fold){markDirty(true);histSnap=histState();}
    else markDirty();
    lbRerender();
    /* put in from the text: the caret goes on after the picture, as
       Word's does, on the line drawn after the picture's own. That line is
       found there, not counted: an empty line before it is dropped as the
       words are stored, so a count would name a line that is not there. */
    if(caret){
      var gen=++lbInlineGen;
      if(!lbFocusAway()) lbCaretAfterObj(a.oid,i+1);
      /* ...and again once the page has settled round the picture (the
         settle draws the words again and the line went with it), unless
         another picture has gone in since: the caret is after that one,
         and a line made here would come between the two */
      [0,80,240].forEach(function(ms){
        setTimeout(function(){
          if(gen===lbInlineGen&&!lbCaretIsAfter(a.oid)&&!lbFocusAway())
            lbCaretAfterObj(a.oid,i+1);},ms);
      });
    }
    lbSettleSoon(0);
    return true;
  }
  /* the keyboard is in a window opened over the page (a chart's numbers,
     say), which the caret must not take it from */
  function lbFocusAway(){
    var ae=document.activeElement,tx=lbTx();
    return !!(ae&&ae!==document.body&&!(tx&&tx.contains(ae))
      &&ae.closest&&ae.closest('.sh-menu,[role=dialog],.ask-dlg'));
  }
  /* the caret on the line after object `oid`'s, that line made when the
     text has none after it yet */
  function lbCaretIsAfter(oid){
    var tx=lbTx(),sel=window.getSelection();
    if(!tx||!sel||!sel.rangeCount) return false;
    var n=sel.getRangeAt(0).startContainer;
    var p=n&&(n.nodeType===1?n:n.parentNode);
    p=p&&p.closest?p.closest('p'):null;
    if(!p||!tx.contains(p)) return false;
    var pv=p.previousElementSibling;
    return !!(pv&&pv.getAttribute('data-obj')===oid);
  }
  function lbCaretAfterObj(oid,fallback){
    var tx=lbTx(),pl=tx&&tx.querySelector('p[data-obj="'+oid+'"]');
    if(!pl){lbCaretTo(fallback,0);return;}
    var nx=pl.nextElementSibling;
    if(!nx||nx.tagName!=='P'||nx.hasAttribute('data-obj')
       ||nx.hasAttribute('data-tbl')){
      nx=document.createElement('p');nx.className='an-p';
      nx.appendChild(document.createElement('br'));
      pl.parentNode.insertBefore(nx,pl.nextSibling);
    }
    var ix=paraEls(tx).indexOf(nx);
    lbCaretTo(ix>=0?ix:fallback,0);
  }
  /* whether object `oid` has a line in the running text */
  function lbObjHeld(oid){
    var tx=lbTx();
    if(tx&&!tx.__lbDead&&tx.querySelector('p[data-obj="'+oid+'"]')) return true;
    return lbSecList().some(function(r){
      return String(lbFlowOf(r.id).html||'').indexOf('data-obj="'+oid+'"')>=0;});
  }
  /* take it out of line: its line goes, the object stays where it is */
  function lbObjOutOfLine(a){
    if(!a||!a.oid) return;
    lbSecList().forEach(function(r){
      var fl=lbFlowOf(r.id);
      if(String(fl.html||'').indexOf('data-obj="'+a.oid+'"')<0
         &&!(lbTx()&&lbTx()._lbKey===r.id)) return;
      var ps=lbObjWords(r.id);
      var keep=ps.filter(function(q){return q.obj!==a.oid;});
      if(keep.length!==ps.length) lbSecStore(r.id,keep);
    });
  }
  /* lines whose picture is gone go; pictures whose line is gone are
     wrapped Square where they are (markDirty, from lbAfterEdit) */
  function lbObjGc(){
    var changed=false,tx=lbTx(),goneAt=-1;
    lbSecList().forEach(function(r){
      var fl=lbFlowOf(r.id),h=String(fl.html||'');
      var live=tx&&tx._lbKey===r.id&&!tx.__lbDead;
      var held={};
      (live?$$('p[data-obj]',tx).map(function(p){return p.getAttribute('data-obj');})
        :(h.match(/data-obj="([^"]+)"/g)||[]).map(function(m){return m.slice(10,-1);}))
        .forEach(function(oid){held[oid]=1;});
      /* a line whose picture is gone */
      Object.keys(held).forEach(function(oid){
        if(lbObjFind(oid,r.id)) return;
        /* typed in right now: the line goes as a step of the text's own
           undo, and the text writes itself back */
        if(live&&tx.isContentEditable&&tx.__jvFlush){
          var p=tx.querySelector('p[data-obj="'+oid+'"]');
          if(p) edOp(tx,function(){p.parentNode.removeChild(p);});
          if(tx.__jvFlush) tx.__jvFlush();
        } else {
          /* Not being typed in (the picture was the thing selected, and
             Delete took it): the line goes from the stored words. Taking
             it off the screen only would keep it in the text for good, as
             an empty line nothing could be typed on, drawn again at every
             redraw. */
          var ps=parasFrom(fl,fl.text,fl.html||'');
          lbSecStore(r.id,ps.filter(function(q){return q.obj!==oid;}));
          if(live){
            var p2=tx.querySelector('p[data-obj="'+oid+'"]');
            if(p2){
              goneAt=paraEls(tx).indexOf(p2);
              p2.parentNode.removeChild(p2);
            }
          }
        }
        changed=true;
      });
      /* a picture in line with no line (one just made, a copy of a
         picture in line, is given a line by lbObjAdopt) */
      var run=lbRunOf(r.id);
      for(var j=0;j<run.n;j++) (pres.slides[run.at+j].annots||[]).forEach(function(a){
        if(a&&a.wrap==='inline'&&!(a.oid&&held[a.oid])){
          if(!lbObjNew(a)){a.wrap='square';changed=true;}}
        /* ...and a line that is back (the text's own Ctrl+Z, after the
           words round the picture were deleted) has its picture in line
           again. Otherwise the picture would stay Square with a line of its
           own under it, and a drag would take it off a tall empty line that
           stayed behind. */
        else if(a&&a.oid&&held[a.oid]&&a.wrap!=='inline'&&!a.flow){
          a.wrap='inline';delete a.wside;delete a.anch;changed=true;}
      });
    });
    /* ...and the caret goes where the picture was, as Word's does: with
       the picture gone nothing was selected and nothing was typed in, so
       the next keys went nowhere */
    if(goneAt>=0) setTimeout(function(){
      if(!isLogbook()||selAnnot!==null||activeTextEditable()) return;
      var ae=document.activeElement;
      if(ae&&ae!==document.body&&!(stage&&stage.contains(ae))) return;
      var t=lbTx();
      if(!t||t.__lbDead) return;
      lbCaretTo(Math.min(goneAt,Math.max(0,paraEls(t).length-1)),0);
    },0);
    return changed;
  }
  /* The caret's last place in the running text, the one every door goes
     back to: its section, its paragraph (`i`, for a picture put in) and
     the place itself (`c`, lbCaretGet), a paragraph and a place in it, so
     an empty line is a place too. Each file's is kept by name for the
     visit, for coming back to it. */
  var lbLastCaret=null,lbCaretWas={};
  function lbCaretNote(){
    var tx=lbEditor();
    if(!tx) return;
    var s=window.getSelection();
    if(!s||!s.rangeCount) return;
    var p=paraAt(tx,s.getRangeAt(0).startContainer,s.getRangeAt(0).startOffset);
    if(!p) return;
    lbLastCaret={key:tx._lbKey,i:paraEls(tx).indexOf(p),pres:pres,t:Date.now(),
      c:lbCaretGet()};
    lbCaretWas[pres.name]=lbLastCaret;
  }
  function lbCaretKept(){
    var lc=lbLastCaret;
    if(!lc||lc.pres!==pres) lc=lbCaretWas[pres.name];
    return lc||null;
  }
  /* The running text open for typing with the caret where it last was;
     false when that is not known, or is in another section (`enter` goes
     there). */
  function lbCaretLast(enter){
    var lc=lbCaretKept();
    if(!lc) return false;
    if(lc.key!==lbLiveKey()&&!(enter&&lbEnterSection(lc.key))) return false;
    return lbCaretPut(lc.c||{a:lc.i,ao:0,b:lc.i,bo:0});
  }
  /* Would the keys be nowhere? Nothing but the running text selected,
     nothing else open, and the focus on nothing (or, for a key typed, on
     the page it was typed at). */
  function lbKeysNowhere(typed){
    if(!isLogbook()||mode!=='edit') return false;
    /* (the running text is itself the box selected while it is typed in:
       anything else selected is what the keys are for) */
    var sl=pres.slides[cur],
      on=typeof selAnnot==='number'?((sl&&sl.annots)||[])[selAnnot]:null;
    if(selIdxs().length>1||(selAnnot!==null&&!(on&&on.flow))) return false;
    /* (the field of a question or a pop-up still has the focus as it
       closes; a key typed on the page has the page's, and a letter typed
       at a button of the ribbon has that button's) */
    var ae=document.activeElement;
    if(ae&&ae!==document.body&&!(ae.closest&&ae.closest('#ask-dlg'))
       &&!(ae.getClientRects&&!ae.getClientRects().length)
       &&!(typed&&((stage&&stage.contains(ae))
         ||(ae.closest&&ae.closest(LB_BAR_BUTTONS))))) return false;
    if(overlayNow||(typeof askOver==='function'&&askOver())) return false;
    if(document.querySelector('.aa-dlg:not([hidden])')) return false;
    var tx=lbTx();
    return !!tx&&!tx.__lbDead;
  }
  /* A question takes the keys from the words being typed (60 askText), and
     so does a pop-up with a field (45 overlayBoot, a citation's list).
     Answered or left, it gives them back when they would be nowhere.
     The caret is put where it last was, so the next key is a letter and
     not one of the editor's own (R rulers, G grid, H guides). */
  function lbCaretBack(){
    return lbKeysNowhere()&&lbCaretLast();
  }
  /* A character typed with the keys nowhere (after Esc, a pane shut, a
     click on the bars) is typed in the words: where the caret last was,
     or on the first line of a logbook nothing has been typed in yet. In a
     logbook nobody means the letter as R for the rulers. So are the keys
     that edit and move in words (LB_WORD_KEYS): Backspace there deleted
     nothing and said to click in the text. Returns whether the words took
     the keys; the caller must not preventDefault, and the key goes on to
     them (as typeIntoSelected's does to a box, 55). */
  var LB_BAR_BUTTONS='.edit-tools button,.rbn-tabs button,.lb-nav-tab';
  var LB_KEY_HOLDERS='button,a[href],summary,[role="button"],[role="tab"],'
    +'[role="checkbox"],[role="menuitem"]';
  var LB_WORD_KEYS={Backspace:1,Delete:1,Enter:1,ArrowLeft:1,ArrowRight:1,
    ArrowUp:1,ArrowDown:1,Home:1,End:1};
  function lbTypeBack(e){
    if(e.ctrlKey||e.metaKey||e.altKey||e.isComposing) return false;
    var word=!!e.key&&LB_WORD_KEYS[e.key]===1;
    if(!e.key||(e.key.length!==1&&!word)||tool!=='select') return false;
    /* (a page chosen in the thumbnails is what Delete and the arrows are
       for) */
    if(word&&slidePicked) return false;
    var t=e.target;
    /* (a letter means nothing to a button of the ribbon; Space, Enter and
       the arrows are the button's) */
    var bar=!word&&e.key!==' '&&t.closest&&t.closest(LB_BAR_BUTTONS);
    if(t!==document.body&&!bar){
      if(!(t.closest&&t.closest('#deck-stage'))) return false;
      /* (a button on the page has the keys: Space presses it) */
      if(t.closest(LB_KEY_HOLDERS)) return false;
    }
    if(!lbKeysNowhere(true)) return false;
    if(!lbCaretLast()) lbCaretPut({a:0,ao:0,b:0,bo:0});
    var tx=lbTx(),ok=!!tx&&document.activeElement===tx&&tx.isContentEditable;
    /* The browser does not act on Enter or Backspace beside an equation
       still drawn as maths, which the paragraph is until the caret has
       settled in it: the key is given to the words after that. */
    if(ok&&!e.shiftKey&&(e.key==='Enter'||e.key==='Backspace')){
      var k=e.key;
      e.preventDefault();
      setTimeout(function(){
        if(document.activeElement!==tx) return;
        if(tx.dispatchEvent(new KeyboardEvent('keydown',
          {key:k,code:k,bubbles:true,cancelable:true})))
          edOneStep(tx,function(){
            document.execCommand(k==='Enter'?'insertParagraph':'delete');});
      },0);
    }
    return ok;
  }
  /* where the last picture file was dropped on a logbook's page, for
     lbObjAdopt (the picture itself comes a moment later, read) */
  var lbDropAt=null;
  /* the last picture put in line as it came, and when (lbObjAdopt) */
  var lbAdoptLast=null;
  function lbObjDropNote(e){
    lbDropAt=null;
    var tx=isLogbook()&&e&&typeof e.clientY==='number'?lbTx():null;
    if(!tx||tx.__lbDead) return;
    /* the line it goes before, found now: the picture comes in loose
       first, and the words move round it before it goes in line */
    var ps=paraEls(tx),at=ps.length-1,after=true;
    for(var k=0;k<ps.length;k++){
      var r=ps[k].getBoundingClientRect();
      if((r.top+r.bottom)/2>e.clientY){at=k;after=false;break;}
    }
    lbDropAt={i:Math.max(0,at),after:after,t:Date.now(),pres:pres};
  }
  /* New objects on a logbook's page (lbAfterEdit): a picture, figure or
     chart put in while the caret was in the running text goes in line at
     the caret; one dropped on the page, where it was dropped */
  var lbSeenOids=null;
  /* not on the page when lbObjAdopt last looked */
  function lbObjNew(a){
    return !a.oid||!!(lbSeenOids&&lbSeenOids.of===pres&&!lbSeenOids.ids[a.oid]);
  }
  function lbObjAdopt(){
    if(!isLogbook()) return false;
    var now={},fresh=[],loose=[];
    /* named first (idempotent, not an edit), so an object the deck had
       before is never taken for one just put in */
    pres.slides.forEach(function(s){ensureOids(s);});
    pres.slides.forEach(function(s,k){
      (s.annots||[]).forEach(function(a){
        if(!a||a.flow||!a.oid) return;
        now[a.oid]=1;
        if(lbSeenOids&&lbSeenOids.of===pres&&!lbSeenOids.ids[a.oid]&&!a.wrap
           &&(a.k==='image'||a.k==='cell'||a.k==='chart'))
          fresh.push({a:a,k:k});
        /* a copy of a picture in line (Duplicate) */
        else if(lbSeenOids&&lbSeenOids.of===pres&&!lbSeenOids.ids[a.oid]
           &&a.wrap==='inline'&&!lbObjHeld(a.oid))
          loose.push({a:a,k:k});
      });
    });
    var hadSeen=lbSeenOids&&lbSeenOids.of===pres;
    lbSeenOids={of:pres,ids:now};
    if(hadSeen&&loose.length){
      /* each in line after the line nearest where it was put: a copy
         stands a little below its picture, so after that picture */
      setTimeout(function(){
        var d2=lbLive(),t=lbTx();
        if(!d2||!t||t.__lbDead) return;
        var fold=lbHistClean();
        loose.forEach(function(l){
          if(lbObjHeld(l.a.oid)||l.a.wrap!=='inline') return;
          var c=d2._lb,ap=anchorPos(l.a,l.a.w,l.a.h||l.a.w);
          var k=pres.slides.indexOf(lbObjFind(l.a.oid,c.key)?
            lbObjFind(l.a.oid,c.key).s:null);
          if(k<0) return;
          lbObjInline(l.a,lbObjParaAt(lbTx(),c,k,ap.y/100*c.H-c.by),true,
            false,fold);
        });
      },0);
    }
    if(!hadSeen||!fresh.length) return !!(hadSeen&&loose.length);
    fresh=fresh.filter(function(f){
      return lbKey(pres.slides[f.k])===lbLiveKey();});
    var dp=lbDropAt,ch=lbAdoptLast,at=null;
    lbDropAt=null;
    if(!fresh.length) return false;
    /* Where the first goes. Several put in at once (files dropped or
       pasted together, which arrive one by one as they are read) stand
       one under the other, each after the one before: placed by the
       caret or the drop, the next came before the caret had moved on and
       went in among the words. */
    /* That holds while the caret is where the last one left it, or has
       not moved since (the one before may not be in line yet: each goes
       in line in the order they came, so by then it is), and nothing
       has been dropped since. */
    var lc0=lbLastCaret;
    if(ch&&ch.pres===pres&&Date.now()-ch.t<10000&&!(dp&&dp.t>ch.t)
       &&(lbCaretIsAfter(ch.oid)||!lc0||lc0.t<=ch.t))
      at={oid:ch.oid};
    /* a picture dropped on the page goes in where it was dropped, before
       the first line whose middle is below the drop (after the last when
       none is), and not where the caret last was */
    else if(dp&&dp.pres===pres&&Date.now()-dp.t<15000)
      at={i:dp.i,after:dp.after};
    else {
      var lc=lbLastCaret;
      if(!lc||lc.pres!==pres||Date.now()-lc.t>10*60*1000) return false;
      if(lbLiveKey()!==lc.key) return false;
      /* At the start of a line it goes before that line, as Word's goes
         in at the caret: the caret waits on the line after each picture,
         so pictures put in one after another stand one under the other,
         and one put on an empty line takes that line's place, not the
         line below it. */
      var c0=lc.c,atStart=!!c0&&c0.a===lc.i&&c0.b===c0.a&&!c0.ao&&!c0.bo;
      at={i:lc.i,after:!atStart};
    }
    lbAdoptLast={pres:pres,oid:fresh[fresh.length-1].a.oid,t:Date.now()};
    setTimeout(function(){
      var t=lbTx();
      if(!t||t.__lbDead) return;
      /* one step with the picture's coming: Ctrl+Z takes it away, not
         back to a picture standing loose on the page */
      var fold=lbHistClean();
      fresh.forEach(function(f,n){
        var prev=n?fresh[n-1].a.oid:at.oid;
        if(!prev){lbObjInline(f.a,at.i,at.after,true,fold);return;}
        var ix=paraEls(lbTx()).findIndex(function(p){
          return p.getAttribute('data-obj')===prev;});
        /* (gone meanwhile: where the caret is) */
        if(ix<0&&lbLastCaret&&lbLastCaret.pres===pres) ix=lbLastCaret.i;
        if(ix>=0) lbObjInline(f.a,ix,true,true,fold);
      });
    },0);
    return true;
  }
  /* Align, for a picture in line. Its place is its line's, so Left, Centre
     and Right set that line's alignment, as Word's do; Top, Middle and
     Bottom have nowhere to send it, and say so. True when the selection
     was all in line (nothing left for the page's align). */
  function lbObjAlignSel(edge){
    if(!isLogbook()) return false;
    var s=pres.slides[cur];
    var sel=(typeof selIdxs==='function'?selIdxs():[]).map(function(i){
      return (s.annots||[])[i];}).filter(Boolean);
    var inl=sel.filter(function(a){return a.wrap==='inline'&&a.oid;});
    if(!inl.length) return false;
    var al={left:'',hcenter:'c',right:'r'}[edge];
    if(al===undefined){
      toast('A picture in line with text moves with its words. Choose Square to '
        +'place it freely',7000);
      return inl.length===sel.length;
    }
    lbSecList().forEach(function(r){
      var fl=lbFlowOf(r.id),live=lbTx()&&lbTx()._lbKey===r.id;
      var hit=inl.filter(function(a){
        return live||String(fl.html||'').indexOf('data-obj="'+a.oid+'"')>=0;});
      if(!hit.length) return;
      var ps=lbObjWords(r.id),changed=false;
      ps.forEach(function(q){
        if(!q.obj||!hit.some(function(a){return a.oid===q.obj;})) return;
        if((q.al||'')!==al){q.al=al;changed=true;}
      });
      if(changed) lbSecStore(r.id,ps);
    });
    markDirty();
    lbRerender();
    lbSettleSoon(0);
    return inl.length===sel.length;
  }
  /* A picture in line, dragged and let go (startMove's mouseup): its line
     goes where it was let go, as Word's does; left alone, the settle
     would draw it back on its old line. `o` is the picture as it was
     before the drag, put back when it lands on its own place.
     True when this was such a drag and it is done with. */
  function lbObjDrop(layer,s,i,o){
    if(!isLogbook()) return false;
    var a=(s.annots||[])[i];
    if(!a||a.wrap!=='inline'||!a.oid) return false;
    var tx=lbTx(),el=layer.querySelector('div.an-item[data-idx="'+i+'"]');
    if(!tx||tx.__lbDead||!el) return false;
    var own=tx.querySelector('p[data-obj="'+a.oid+'"]');
    if(!own) return false;
    var key=tx._lbKey,ps0=paraEls(tx),from=ps0.indexOf(own);
    /* The place whose picture would stand nearest where it was let go:
       its line before paragraph k puts its top at k's top, or, below its
       own place, at k's top less its own line (which leaves from above).
       Nearest, not the first line below it: let go in the blank between
       two pages, it goes to one of them, not back. */
    var y=el.getBoundingClientRect().top,to=from,best=Infinity;
    var o0=own.getBoundingClientRect(),n=ps0.length;
    var ownH=(from+1<n?ps0[from+1].getBoundingClientRect().top:o0.bottom)-o0.top;
    for(var k=0;k<=n;k++){
      var tk=k<n?ps0[k].getBoundingClientRect().top
        :ps0[n-1].getBoundingClientRect().bottom;
      var d=Math.abs((k>from?tk-ownH:tk)-y);
      if(d<best-0.5){best=d;to=k;}
    }
    /* not between a table's rows: before the table */
    while(to>0&&to<ps0.length&&ps0[to].hasAttribute('data-tbl')
          &&ps0[to-1].hasAttribute('data-tbl')
          &&ps0[to-1].getAttribute('data-tbl')===ps0[to].getAttribute('data-tbl'))
      to--;
    if(to===from||to===from+1){
      /* its own place: back where it was, and nothing changed */
      if(o){a.x=o.x;a.y=o.y;if(o.anch) a.anch=o.anch;}
      renderAnnots(layer,s);paintSel(layer);
      return true;
    }
    var ps=lbObjWords(key),at=-1;
    ps.forEach(function(q,j){if(q.obj===a.oid&&at<0) at=j;});
    if(at<0) return false;
    var line=ps.splice(at,1)[0];
    if(to>at) to--;
    to=Math.max(0,Math.min(to,ps.length));
    ps.splice(to,0,line);
    /* text to go on with after a picture at the very end */
    if(to===ps.length-1) ps.push(paraNew({},''));
    lbSecStore(key,ps);
    markDirty();
    lbRerender();
    lbSettleSoon(0);
    return true;
  }
  /* the Object tab's In line with text */
  function lbObjWrapInline(){
    var s=pres.slides[cur],a=s&&typeof selAnnot==='number'?s.annots[selAnnot]:null;
    if(!a||a.flow) return;
    if(a.wrap==='inline') return;
    var d2=lbLive(),tx=lbTx();
    if(!d2||!tx){toast('Click in the text first',4000);return;}
    var c=d2._lb,yPx=lbOutline(s,a).t/100*c.H-c.by;
    ensureOids(s);
    lbObjInline(a,lbObjParaAt(tx,c,cur,yPx),false);
    lbWrapSync();
  }
  function lbInlineBoot(){
    document.addEventListener('selectionchange',function(){
      if(isLogbook()) lbCaretNote();
    });
  }
