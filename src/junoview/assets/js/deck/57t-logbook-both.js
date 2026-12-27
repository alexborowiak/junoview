/* 57t-logbook-both.js: text down both sides of a picture.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Wrap on both sides ----
     Word's Square wrap puts words on both sides of a picture in the
     middle of a column: each line reads across the left part, jumps the
     picture, and goes on in the right part. A browser cannot: a line box
     is one unbroken run between the floats either side of it, so a float
     can only keep text off one side (57h's floats).
     So the column makes the jump itself. After the browser has laid the
     lines out, every line that crosses the picture's band gets a gap (an
     empty inline box, <lb-gap>, exactly as wide as the distance from where
     the line's words reach the picture's left edge to its right edge) put
     in front of the first word that would run into the picture. That word
     and the rest of the line then start past the picture; whatever no
     longer fits wraps to the next line, which is looked at in its turn.
     There is one gap a line, from the top of the band down: each gap moves
     only what comes after it, so a line is measured once, after the lines
     above it are settled.
     A gap is drawing, not words. It has no text, it is not editable (the
     caret steps over it), and the sanitizer drops it (an unknown tag), so
     it is never stored, copied or exported as anything; Backspace and
     Delete beside one reach the letter past it. Typing re-measures the
     bands at once, before the page is painted, and a gap already right is
     left alone, so typing above a picture costs a measure, not a rebuild.
     The editor's own undo (THE editor's own undo, 20) records mutations; a
     gap's go into the step that is open or the last one, so undoing a step
     puts the gaps back as they were with the words they were for.
     A paragraph holding a gap is set ragged (left-aligned) while it does:
     a centred or justified line would move its gap away from the picture.
     A table row or a picture's own line is not split: it goes on below. */
  var LB_GAP_EPS=0.75;            /* px: a gap within this is already right */
  /* the gaps' own steps in the box's undo: into the open step, or the
     last one (see above); nothing to undo before them, nothing kept */
  function lbGapQuiet(tx,fn){
    var j=tx.__jvJ;
    if(!j){fn();return;}
    edFlush(tx);
    /* a gap that splits the words the caret is in moves the caret to
       another node, the same place: typing goes on as the same step */
    var o=j.open,sel0=edSel(tx);
    var atAfter=!!(o&&edSame(o.after,sel0)),atSel=edSame(j.sel,sel0);
    j.gap=(j.gap||0)+1;
    try{fn();}
    finally{
      edTake(tx,j.mo.takeRecords());
      j.gap--;
      var sel1=edSel(tx);
      if(atAfter&&j.open===o) o.after=sel1;
      if(atSel) j.sel=sel1;
    }
  }
  /* the column's origin and scale, for its own px */
  function lbGapFrame(tx,c){
    var r=tx.getBoundingClientRect();
    if(!r.width) return null;
    return {x:r.left,y:r.top,k:c.k||1};
  }
  function lbGapBox(rect,f){
    return {l:(rect.left-f.x)/f.k,r:(rect.right-f.x)/f.k,
      t:(rect.top-f.y)/f.k,b:(rect.bottom-f.y)/f.k};
  }
  /* a word's first box on screen (a word never breaks, but a range's
     rects can hold an empty one first) */
  function lbGapWordBox(node,a,b,rg,f){
    rg.setStart(node,a);rg.setEnd(node,b);
    var rs=rg.getClientRects();
    for(var i=0;i<rs.length;i++) if(rs[i].width||rs[i].height)
      return lbGapBox(rs[i],f);
    return null;
  }
  function lbGapMake(w){
    var g=document.createElement('lb-gap');
    g.setAttribute('contenteditable','false');
    g.setAttribute('aria-hidden','true');
    g.style.width=w.toFixed(2)+'px';
    return g;
  }
  function lbGapIsAtom(n){
    if(n.nodeType!==1||n.tagName==='LB-GAP'||n.tagName==='BR') return false;
    /* a typeset equation is one word, as an atom is */
    return n.tagName==='MJX-CONTAINER'
      ||n.getAttribute('contenteditable')==='false';
  }
  /* The PASS, for one column. both = the bands [{t,b,l,r}] in the
     column's px (lbExclusions); a band below `upTo` is not looked at (a
     printed page only needs the bands down to its own foot). A pass that
     changed anything is made again (at most three times): a paragraph
     that gains its first gap is set ragged (deck.css), which moves its
     words, and the next pass finds them where they now are. */
  function lbGapRun(tx,c,both,upTo){
    var bands=both.filter(function(B){return B.t<upTo;})
      .sort(function(a,b){return a.t-b.t;});
    for(var round=0;round<3;round++){
      var f=lbGapFrame(tx,c);
      if(!f) return;
      var st={kept:[],moved:0,guard:0,rg:document.createRange(),f:f};
      var ps=paraEls(tx);
      lbGapObjLines(tx,c,bands,f,st);
      bands.forEach(function(B){
        for(var pi=0;pi<ps.length;pi++){
          var p=ps[pi];
          if(p.hasAttribute('data-tbl')||p.hasAttribute('data-obj')) continue;
          var pr=lbGapBox(p.getBoundingClientRect(),f);
          if(pr.b<=B.t) continue;
          if(pr.t>=B.b) break;
          lbGapPara(p,B,st);
        }
      });
      /* a gap no band asked for this time goes */
      $$('lb-gap',tx).forEach(function(g){
        if(st.kept.indexOf(g)>=0||!g.parentNode) return;
        /* (one below the bands looked at is theirs, for later) */
        if(upTo<Infinity&&lbGapBox(g.getBoundingClientRect(),f).t>=upTo) return;
        g.parentNode.removeChild(g);st.moved++;
      });
      /* a paragraph holding a gap is set ragged (deck.css data-gapp) */
      ps.forEach(function(p){
        if(lbGapRagged(p)) st.moved++;
      });
      if(!st.moved) return;
    }
  }
  /* A picture's own line is not split, nor is a table's row: one that
     would sit across a band goes on below it, as it would below a Top and
     bottom picture, and the two are not drawn over each other. Rows that
     share a cell go together. The room is a margin on the line (drawing,
     like a gap: the model reads a paragraph's attributes by name, never
     its style). `bands` empty clears them. */
  function lbGapObjLines(tx,c,bands,f,st){
    var ps=$$('p[data-obj],p[data-tbl]',tx);
    function box(p){return lbGapBox(p.getBoundingClientRect(),f);}
    ps.forEach(function(p,i){
      var was=p.__lbBandM||0,row=p.hasAttribute('data-tbl'),last=i,l=0,w=0,
        held=row&&i>0&&ps[i-1].__tj===true&&ps[i-1].nextElementSibling===p;
      /* Measured without the room it was given: a line the page's foot
         sent on to the next page is not at its place plus the room. */
      if(was) p.style.setProperty('margin-top','');
      var pr=box(p),t0=pr.t,h=pr.b-pr.t,t=t0;
      if(bands.length&&row&&!held&&!p.hasAttribute('data-rsp')){
        while(ps[last].__tj===true&&ps[last+1]) last++;
        if(last>i) h=box(ps[last]).b-pr.t;
        l=pr.l;w=pr.r-pr.l;
      } else if(bands.length&&!row){
        var got=lbObjFind(p.getAttribute('data-obj'),c.key);
        if(got){
          w=Math.min(c.bw,(got.a.w||20)/100*c.W);
          var al=p.getAttribute('data-al')||'';
          l=pr.l+Math.max(0,al==='c'?(c.bw-w)/2:al==='r'?(c.bw-w):0);
        }
      }
      if(w) bands.forEach(function(B){
        if(l<B.r-0.5&&l+w>B.l+0.5&&t<B.b-0.5&&t+h>B.t+0.5) t=B.b;});
      var m=Math.round((t-t0)*100)/100;
      if(Math.abs(m-was)<0.5) m=was;
      /* (over the room a table's first row has anyway) */
      if(m>0) p.style.setProperty('margin-top',
        m+(parseFloat(getComputedStyle(p).marginTop)||0)+'px','important');
      if(m===was) return;
      p.__lbBandM=m>0?m:0;
      st.moved++;
    });
  }
  /* data-gapp on a paragraph while it holds a gap; true if it changed.
     (An attribute, not a class: paraDecorate redraws a paragraph's
     class. Never stored: the paragraph model reads its own attributes
     by name.) */
  function lbGapRagged(p){
    var on=!!p.querySelector('lb-gap');
    if(on===p.hasAttribute('data-gapp')) return false;
    if(on) p.setAttribute('data-gapp','1'); else p.removeAttribute('data-gapp');
    return true;
  }
  /* the width of what follows a gap: the word or atom it was put before
     (0: nothing follows, and the gap is for nothing) */
  function lbGapNextW(g,st){
    for(var n=g.nextSibling;n;n=n.nextSibling){
      if(n.nodeType===3){
        var m=/\S+/.exec(n.nodeValue);
        if(!m) continue;
        var b=lbGapWordBox(n,m.index,m.index+m[0].length,st.rg,st.f);
        return b?b.r-b.l:0;
      }
      if(n.nodeType===1){
        if(n.tagName==='BR'||n.tagName==='LB-GAP') return 0;
        var r=lbGapBox(n.getBoundingClientRect(),st.f);
        return r.r-r.l;
      }
    }
    return 0;
  }
  /* one paragraph across one band: its words in order, a line at a time.
     `line` is the line being looked at, {t, b, gap}: a word whose top is
     at or below its foot starts the next one. A gap put in moves only
     what comes after it, so the line stays the line. */
  function lbGapPara(p,B,st){
    var line=null,f=st.f;
    function lineOf(bx){
      if(!line||bx.t>=line.b-1) line={t:bx.t,b:Math.max(bx.b,bx.t+1),gap:false};
      else{line.t=Math.min(line.t,bx.t);line.b=Math.max(line.b,bx.b);}
      return line;
    }
    function inBand(L){return L.b>B.t+0.5&&L.t<B.b-0.5;}
    function crosses(bx){return bx.r>B.l+0.5&&bx.l<B.r-0.5;}
    function more(){return ++st.guard<4000;}
    /* a gap in front of `before`, at x (the column's px); kept only if
       it stayed on its line (a line with less room than the picture's
       far edge pushes it to the next, where it helps nobody) */
    function put(before,x,L){
      var g=lbGapMake(Math.max(1,B.r-x));
      before.parentNode.insertBefore(g,before);
      st.moved++;
      var gb=lbGapBox(g.getBoundingClientRect(),f);
      if(gb.t>=L.b-1) g.parentNode.removeChild(g);
      else st.kept.push(g);
      L.gap=true;
    }
    var walk=document.createTreeWalker(p,NodeFilter.SHOW_TEXT|NodeFilter.SHOW_ELEMENT,
      {acceptNode:function(n){
        if(n.nodeType===3) return NodeFilter.FILTER_ACCEPT;
        if(n.tagName==='LB-GAP'||lbGapIsAtom(n)) return NodeFilter.FILTER_ACCEPT;
        return NodeFilter.FILTER_SKIP;
      }});
    var n=walk.nextNode();
    while(n&&more()){
      /* the words inside an atom (a citation's own text) are the atom's */
      if(n.nodeType===3){
        var at=n.parentNode&&n.parentNode.closest
          ?n.parentNode.closest('[contenteditable="false"]'):null;
        if(at&&at!==p&&p.contains(at)){n=walk.nextNode();continue;}
      }
      if(n.nodeType===1&&n.tagName==='LB-GAP'){
        var gb=lbGapBox(n.getBoundingClientRect(),f),L0=lineOf(gb);
        /* one on a line outside this band is another band's (a paragraph
           down the side of two pictures): its own pass judges it, and
           the sweep after the passes takes it if no band kept it */
        if(!inBand(L0)){n=walk.nextNode();continue;}
        /* Right if it is on a line across the picture, the line's first,
           starts at or before the picture, and what follows it could not
           have fitted before the picture */
        var nw=lbGapNextW(n,st);
        var ok=inBand(L0)&&!L0.gap&&gb.l<=B.l+LB_GAP_EPS
          &&nw>0&&gb.l+nw>B.l-LB_GAP_EPS;
        if(ok){
          var w=B.r-gb.l;
          if(Math.abs(w-(gb.r-gb.l))>LB_GAP_EPS){
            n.style.width=w.toFixed(2)+'px';st.moved++;}
          L0.gap=true;st.kept.push(n);
          n=walk.nextNode();
        } else {
          var gone=n;n=walk.nextNode();
          gone.parentNode.removeChild(gone);st.moved++;
        }
        continue;
      }
      if(n.nodeType===1){        /* an atom: one word */
        var ab=lbGapBox(n.getBoundingClientRect(),f),La=lineOf(ab);
        if(La.t>=B.b) return;
        if(inBand(La)&&!La.gap&&crosses(ab)) put(n,ab.l,La);
        n=walk.nextNode();continue;
      }
      /* a text node: word by word */
      var v=n.nodeValue,re=/\S+/g,m,next=null;
      while((m=re.exec(v))&&more()){
        var wb=lbGapWordBox(n,m.index,m.index+m[0].length,st.rg,f);
        if(!wb) continue;
        var Lw=lineOf(wb);
        if(Lw.t>=B.b) return;
        if(inBand(Lw)&&!Lw.gap&&crosses(wb)){
          var rest=m.index>0?n.splitText(m.index):n;
          put(rest,wb.l,Lw);
          next=rest;
          break;
        }
      }
      /* after a gap, the same words again from where it went in: they
         have moved, and the line already has its gap */
      if(next){walk.currentNode=next;n=next;continue;}
      n=walk.nextNode();
    }
  }
  /* the pass for a column on screen: after its floats, and as you type.
     `near`: as you type, only the bands down to a page and a half below
     the caret, before the page is painted; the settle a moment later
     (lbSettle) looks at them all */
  function lbGaps(d2,near){
    var c=d2&&d2._lb,wrap=d2&&d2.firstElementChild;
    var tx=wrap&&wrap.querySelector('.lb-tx');
    if(!c||!tx||!d2.isConnected) return;
    var both=d2._lbBoth||[];
    if(!both.length){
      var bm=$$('p[data-obj],p[data-tbl]',tx).some(function(p){
        return p.__lbBandM;});
      if(bm||tx.querySelector('lb-gap,p[data-gapp]')) lbGapQuiet(tx,function(){
        var f=lbGapFrame(tx,c);
        if(f) lbGapObjLines(tx,c,[],f,{moved:0});
        $$('lb-gap',tx).forEach(function(g){g.parentNode.removeChild(g);});
        paraEls(tx).forEach(lbGapRagged);
      });
      return;
    }
    var upTo=c.live?Infinity:(c.at+1)*c.pitch;
    if(near&&c.live){
      var s=window.getSelection(),f=lbGapFrame(tx,c);
      if(f&&s&&s.rangeCount&&tx.contains(s.anchorNode)){
        var rr=s.getRangeAt(0).getClientRects()[0]
          ||(s.anchorNode.nodeType===1?s.anchorNode:s.anchorNode.parentNode)
            .getBoundingClientRect();
        upTo=(rr.top-f.y)/f.k+1.5*c.pitch;
      }
    }
    lbGapQuiet(tx,function(){lbGapRun(tx,c,both,upTo);});
  }
  /* Backspace and Delete beside a gap reach the letter past it: the caret
     is moved over the gap first, and the key does the rest */
  function lbGapKey(e,tx){
    if((e.key!=='Backspace'&&e.key!=='Delete')||e.ctrlKey||e.metaKey) return;
    var s=window.getSelection();
    if(!s||!s.rangeCount||!s.isCollapsed) return;
    var r=s.getRangeAt(0),back=e.key==='Backspace';
    var nb=lbGapBeside(r.startContainer,r.startOffset,back,tx);
    if(!nb) return;
    var rr=document.createRange();
    if(back) rr.setStartBefore(nb); else rr.setStartAfter(nb);
    rr.collapse(true);
    s.removeAllRanges();s.addRange(rr);
  }
  /* the gap right before (back) or after the caret, if one is */
  function lbGapBeside(node,off,back,tx){
    var n=null;
    if(node.nodeType===3){
      if(back?off>0:off<node.nodeValue.length) return null;
      n=node;
      while(n&&n!==tx&&!(back?n.previousSibling:n.nextSibling)) n=n.parentNode;
      n=n&&n!==tx?(back?n.previousSibling:n.nextSibling):null;
    } else {
      n=back?node.childNodes[off-1]:node.childNodes[off];
    }
    return (n&&n.nodeType===1&&n.tagName==='LB-GAP')?n:null;
  }
