/* 17-text-builds.js: text boxes that arrive a piece at a time.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Text builds: a box that arrives a piece at a time ----
     The model is never split. `a.anim.by` ('para' or 'sent') says how
     finely the box builds; a.text, a.html, a.list and a.md are unchanged.
     Pieces are cut at render time out of the node renderAnnots has built,
     by wrapping runs in <span class="an-part">, so the caret, sanitizeRich,
     the markdown source, the fit pass, search, the review outline and the
     .pptx writer keep seeing the same words.

     Only 'para' and 'sent' exist. A paragraph (a bullet, or a line ended
     with Enter) exists in the stored text, so it means the same at every
     zoom and page size and in every export. A sentence is cut by SENT_END
     below, which is deliberately shy. A wrapped line is not offered: it
     depends on box width, font and the browser, so its click count would
     change when the box was resized. A word is not offered either, because
     every piece costs a click.

     A piece is an index, not an element. data-part="4" may sit on several
     spans (a sentence with a <b> in the middle is three runs), because a
     wrapper may not cross an element boundary without rewriting markup.

     Hiding is opacity, never display, since a text box auto-heights from
     its words and display:none would make it grow, or walk up the slide
     with a bottom or centre anchor. .an-prebuild is opacity and
     pointer-events, so the full height is reserved from the first frame. */
  /* which granularities exist. 'rise' is shown as 'Float in' by the
     pane; these labels are the pane's too, kept here so the picker and
     the pane cannot drift. */
  var TEXT_BY=[['','All at once'],['para','Bullet by bullet'],
    ['sent','Sentence by sentence']];
  /* what this box is split into, or '' -- one reader, so a stray value
     from a hand-edited deck can never reach the splitter. Words that turn
     into others on their clicks (47f) arrive together. */
  function textBy(a){
    if(!a||a.k!=='text'||!a.anim||(a.states&&chsOf(a).length)) return '';
    var by=a.anim.by;
    return (by==='para'||by==='sent')?by:'';
  }
  /* The sentence cut, and what it gets wrong.

     A candidate is a run of . ! or ?, any closing quotes or brackets after
     it, then whitespace. It becomes a cut only when the next character
     starts something (a capital, a digit, an opening quote or bracket) and
     the word before the stop is not an abbreviation.

     * "Fig. 3 shows" stays whole: the next character is a digit and would
       otherwise pass, so ABBREV does the work.
     * "et al. found" stays whole twice over: `al.` is listed and `found`
       is lowercase.
     * "0.05" is never a candidate: no whitespace follows the dot.
     * "A. Borowiak" and "U.S. policy" stay whole: a lone letter is the
       first alternative in ABBREV.
     * "and so on... he said" stays whole because `he` fails SENT_NEXT.

     It deliberately under-cuts, so a piece is sometimes bigger than a
     sentence and never starts mid-clause:
     * A sentence that ends in an abbreviation ("...sold by Acme Ltd. The
       next year...") is not cut.
     * A sentence starting with a lowercase word ("...done. iPhone sales
       fell.") is not cut.
     * An abbreviation not in the list is cut: "Assoc. Prof. Smith" cuts
       after "Assoc.". This is the one over-cut, and is why the list is long
       rather than clever.
     * Terminators that are not English full stops (CJK 。, Devanagari ॥)
       are not recognised, so a CJK box builds one piece per paragraph.
     To fix a single wrong cut, press Enter there and use Bullet by
     bullet. */
  var ABBREV=new RegExp('(?:^|[\\s(\\[“‘"\'])(?:[A-Za-z]|'
    +'Fig|Figs|Eq|Eqs|Tab|Tabs|Ref|Refs|No|Nos|vs|cf|al|et|etc|approx|'
    +'ca|est|Dr|Prof|Mr|Mrs|Ms|St|Jr|Sr|Inc|Ltd|Co|Corp|Univ|Dept|Ch|'
    +'Sec|Vol|Ed|Eds|pp|p|min|max|std|avg|sd|Jan|Feb|Mar|Apr|Jun|Jul|'
    +'Aug|Sept|Sep|Oct|Nov|Dec|Mon|Tue|Tues|Wed|Thu|Thur|Thurs|Fri|'
    +'Sat|Sun|i\\.e|e\\.g|w\\.r\\.t)\\.$');
  var SENT_END=/([.!?]+)(["'”’)\]]*)(\s+)/g;
  var SENT_NEXT=/^[A-Z0-9À-Þ("'“‘\[]/;
  /* every offset in `t` at which a new sentence starts */
  function sentenceCuts(t){
    var out=[],m;
    SENT_END.lastIndex=0;
    while((m=SENT_END.exec(t))){
      var end=m.index+m[0].length;        /* first character after the gap */
      if(end>=t.length) continue;         /* trailing space: no piece there */
      if(!SENT_NEXT.test(t.slice(end))) continue;
      if(ABBREV.test(t.slice(0,m.index+1))) continue;
      out.push(end);
    }
    return out;
  }
  /* Which block a node sits in. Two text nodes belong to the same piece when
     this returns the same element for both, so an <li> (at any depth), a
     <p>, a heading, a blockquote and a <pre> each start one, and the inline
     markup inside them does not. It is the same unit as a paragraph of the
     box: a <p>, a line of a.text and an <a:p> in the .pptx. */
  var BLOCK_TAG={LI:1,P:1,H1:1,H2:1,H3:1,H4:1,H5:1,H6:1,BLOCKQUOTE:1,
    PRE:1,DIV:1,UL:1,OL:1,HR:1};
  function blockOf(n,root){
    for(var e=n.parentNode;e&&e!==root;e=e.parentNode)
      if(e.nodeType===1&&BLOCK_TAG[e.tagName]) return e;
    return root;
  }
  /* Puts the text back. Called before every split (so the pass is
     idempotent), before the caret enters the box, and by sanitizeRich, the
     choke point every commit goes through. */
  function unsplitParts(el){
    if(!el||!el.querySelectorAll) return;
    /* the editor's numbers on the pieces (clickBadge) are not words */
    [].slice.call(el.querySelectorAll('.an-partno')).forEach(function(b){
      b.parentNode.removeChild(b);});
    var ps=el.querySelectorAll('[data-part]'),i,p;
    for(i=0;i<ps.length;i++){
      p=ps[i];
      if(p.tagName==='SPAN'&&p.classList&&p.classList.contains('an-part')
         &&!p.classList.contains('an-blk')){
        while(p.firstChild) p.parentNode.insertBefore(p.firstChild,p);
        p.parentNode.removeChild(p);
        continue;
      }
      /* a promoted block: the piece is the <li> or <p> itself, so only
         the marks come off and the element stays exactly where it was */
      p.removeAttribute('data-part');
      if(p.classList){
        p.classList.remove('an-part','an-blk','an-prebuild');
        var ct=p.getAttribute('class');
        if(ct!=null&&!ct.trim()) p.removeAttribute('class');
      }
    }
    if(el.normalize) el.normalize();
  }
  /* one text node -> one or more wrapped runs. `part` is the index the
     first run takes; the return value is the index the last run took, so
     the caller carries straight on from there. */
  function cutTextNode(n,part,by,used){
    var t=n.nodeValue,cuts=[],i;
    /* A hard newline is a line. .an-tx is white-space:pre-wrap, so in a
       plain box the \n is the break on screen and there is no <br>. Cut on
       both sides of it, and the \n falls out as a whitespace-only segment
       that costs no click. */
    for(i=0;i<t.length;i++)
      if(t.charAt(i)==='\n'){cuts.push(i);cuts.push(i+1);}
    if(by==='sent') cuts=cuts.concat(sentenceCuts(t));
    cuts.sort(function(x,y){return x-y;});
    cuts.push(t.length);
    var doc=n.ownerDocument,frag=doc.createDocumentFragment(),at=0,k;
    for(k=0;k<cuts.length;k++){
      var end=cuts[k];
      if(end<=at) continue;
      var seg=t.slice(at,end);
      at=end;
      if(/^\s*$/.test(seg)){
        /* whitespace between pieces belongs to neither, so it goes back
           bare: it can never be the thing that costs a click, and
           leaving it unwrapped is what keeps the line breaks identical */
        frag.appendChild(doc.createTextNode(seg));
      } else {
        var sp=doc.createElement('span');
        sp.className='an-part';
        sp.setAttribute('data-part',part);
        sp.appendChild(doc.createTextNode(seg));
        frag.appendChild(sp);
        used[part]=1;
      }
      if(k<cuts.length-1) part++;
    }
    n.parentNode.replaceChild(frag,n);
    return part;
  }
  /* Promote a whole block. When a piece is everything in its own <li> or
     <p>, the piece is that block: the marks move up and the wrapper goes.
     The bullet marker then hides with its words, the piece is block-level
     so `transform` applies and Float in / Grow can play on a bullet (an
     inline run cannot, and display:inline-block to force it would break
     line wrapping), and there is one element per piece.
     A bullet with sub-bullets is deliberately not promoted: hiding it
     would take its children with it. Its marker is handled in CSS. */
  function promoteBlocks(el){
    var blocks=el.querySelectorAll(
      'li,p,h1,h2,h3,h4,h5,h6,blockquote'),i,j;
    for(i=0;i<blocks.length;i++){
      var b=blocks[i],kids=b.childNodes,only=null,ok=true;
      for(j=0;j<kids.length;j++){
        var c=kids[j];
        if(c.nodeType===3){
          if(!/^\s*$/.test(c.nodeValue)){ok=false;break;}
          continue;
        }
        if(c.nodeType!==1){ok=false;break;}
        if(c.classList&&c.classList.contains('an-part')&&!only){
          only=c;continue;
        }
        ok=false;break;
      }
      if(!ok||!only) continue;
      b.setAttribute('data-part',only.getAttribute('data-part'));
      b.classList.add('an-part','an-blk');
      while(only.firstChild) b.insertBefore(only.firstChild,only);
      b.removeChild(only);
    }
  }
  /* Cuts one rendered box into pieces, in place, and returns how many it
     made. Idempotent (it un-splits first) and layout-neutral: <br> and the
     whitespace between pieces stay where they were, so a split box and an
     unsplit one wrap identically. */
  function splitParts(el,by){
    unsplitParts(el);
    if(!el||(by!=='para'&&by!=='sent')) return 0;
    /* Collect first. A live walk would see the spans it is creating. */
    var w=document.createTreeWalker(el,
      NodeFilter.SHOW_TEXT|NodeFilter.SHOW_ELEMENT,null,false);
    var nodes=[],n,i;
    while((n=w.nextNode())){
      if(n.nodeType===3){if(n.nodeValue!=='') nodes.push(n);}
      else if(n.tagName==='BR') nodes.push(n);
    }
    var part=-1,blk=null,used={};
    for(i=0;i<nodes.length;i++){
      n=nodes[i];
      /* a <br> ends a piece and starts nothing on its own: clearing the
         block is enough, and it means <br><br> costs one break, not two */
      if(n.nodeType===1){blk=null;continue;}
      var b=blockOf(n,el);
      if(b!==blk){blk=b;part++;}
      part=cutTextNode(n,part,by,used);
    }
    promoteBlocks(el);
    /* Dense numbering, last. A blank line, a <br><br> or an empty heading
       is a piece with no ink and must not cost a click, so the indices
       written are renumbered 0..n-1 rather than left with holes. */
    var keys=Object.keys(used).map(Number).sort(function(x,y){
      return x-y;});
    var ren={};
    keys.forEach(function(k,j){ren[k]=j;});
    var ps=el.querySelectorAll('[data-part]');
    for(i=0;i<ps.length;i++)
      ps[i].setAttribute('data-part',
        ren[+ps[i].getAttribute('data-part')]);
    return keys.length;
  }
  /* What the pieces say, off the model: asked by the timeline, the
     filmstrip's build mark, the animation pane's sub-rows and the .pptx
     writer, none of which has a rendered layer in front of it.

     It runs the same code as the screen. The node renderAnnots would build
     is built again inside an inert <template> and cut by the same
     splitParts, because a count that disagreed with the screen by one is a
     slide that never finishes building.

     figSubst uses the default figure map, not renderAnnots' _figMap, which
     is local to the render. A {fig} resolving to a different number cannot
     change where a bullet or sentence begins, and if it did, the reveal
     pass fails open (see 20-notes-and-tables) rather than hiding anything. */
  var _pcCache={},_pcOrder=[];
  function textPieceSig(a){
    return textBy(a)+''+(a.md?'m':'')+(listOf(a)||'')+''
      +(a.html||'')+''+(a.text||'');
  }
  function textPieces(a){
    var by=textBy(a);
    if(!by) return [];
    var sig=textPieceSig(a);
    if(_pcCache[sig]) return _pcCache[sig];
    var host=document.createElement('template'),tx;
    var showTx=figSubst(a.text,a),showHtml=a.html?figSubst(a.html,a,null,true):null;
    /* the same paragraphs renderAnnots draws */
    if(a.md){
      tx=document.createElement('span');
      tx.innerHTML=notesHtml(showTx);
    } else {
      tx=document.createElement('div');
      parasDraw(tx,parasFrom(a,showTx,showHtml||''));
    }
    host.content.appendChild(tx);
    var n=splitParts(tx,by),texts=[],j;
    for(j=0;j<n;j++){
      var t='';
      $$('[data-part="'+j+'"]',tx).forEach(function(p){t+=p.textContent;});
      texts.push(t.replace(/\s+/g,' ').trim());
    }
    if(!texts.length) texts=[String(a.text||'')];
    _pcCache[sig]=texts;_pcOrder.push(sig);
    /* a small cap: this is asked once per animated annot per render, and
       a deck is not a cache */
    while(_pcOrder.length>64) delete _pcCache[_pcOrder.shift()];
    return texts;
  }
  function textPieceCount(a){
    var p=textPieces(a);
    return p.length?p.length:1;
  }
  /* ---- A figure that arrives panel by panel ----
     A grid of covers in the page's own colour over a figure or a picture,
     one lifted per click, left to right and then down. `a.anim.by='panels'`
     with `a.anim.grid='3x1'` (across x down, 1-6 each). The model is never
     cut: the covers are drawn at render time, as text pieces are wrapped.
     Every piece costs a click, read off the same plan. */
  function panelsOf(a){
    if(!a||!a.anim||a.anim.by!=='panels') return null;
    if(a.k!=='cell'&&a.k!=='image') return null;
    var m=/^([1-6])x([1-6])$/.exec(String(a.anim.grid||'2x1'));
    if(!m) return {c:2,r:1};
    return {c:+m[1],r:+m[2]};
  }
  /* how many clicks a thing arrives over: text pieces, panels, or one */
  function pieceCount(a){
    if(textBy(a)) return textPieceCount(a);
    var g=panelsOf(a);
    return g?Math.max(1,g.c*g.r):1;
  }
  /* the covers, built once per render onto the item; `bg` is what the
     figure sits on, so a lifted panel is the only thing that changes */
  function panelCovers(el,a,bg){
    var g=panelsOf(a); if(!g||!el) return [];
    var host=el.querySelector('.an-covers');
    if(host) return $$('.an-cover',host);
    host=document.createElement('span');host.className='an-covers';
    var out=[];
    for(var k=0;k<g.c*g.r;k++){
      var col=k%g.c,row=Math.floor(k/g.c);
      var c=document.createElement('span');
      c.className='an-cover';c.setAttribute('data-part',String(k));
      c.style.left=(col*100/g.c)+'%';c.style.top=(row*100/g.r)+'%';
      c.style.width=(100/g.c)+'%';c.style.height=(100/g.r)+'%';
      c.style.background=bg;
      var n=document.createElement('b');n.textContent=String(k+1);
      c.appendChild(n);
      host.appendChild(c);out.push(c);
    }
    el.appendChild(host);
    return out;
  }
  /* paint the covers for this render: in the show cover k is down until
     its click; in the editor every cover is a faint numbered outline
     (the story, storyAt, covers what has not arrived by stop k) */
  function panelPaint(el,a,s,st,plan,editing,storyK){
    if(!panelsOf(a)||!el) return;
    var bg=(function(){
      try{var cb=getComputedStyle(el).backgroundColor;
        if(!editing&&cb&&cb!=='rgba(0, 0, 0, 0)'&&cb!=='transparent')
          return cb;}catch(err){}
      return (typeof pageBgOf==='function')?pageBgOf(s):deckPageBg();
    })();
    var pst=pieceSteps(slideBuildSteps(s),a);   /* a panel's own step */
    panelCovers(el,a,bg).forEach(function(cv){
      var j=+cv.getAttribute('data-part');
      var jb=pst[j]; if(jb==null) jb=st+j;
      var jp=plan.stop[jb]; if(jp==null) jp=jb;
      var covered=(!editing&&mode==='view'&&jp>=revealCount)
        ||(storyK!=null&&jp>=storyK);
      cv.classList.toggle('on',covered);
      cv.classList.toggle('an-cover-edit',!!editing&&storyK==null);
      if(editing) cv.querySelector('b').textContent=String(jp+1);
    });
  }
  /* ---- Words and letters flow in ----
     `a.anim.casc`, 'word' or 'letter', says that whatever arrives on a
     click arrives a word (or a letter) at a time, `a.anim.gap` seconds
     apart, by itself. This is not a piece and costs no click: the box still
     arrives on its one click (or one per bullet, with `by`), so the click
     count, the story, the pane, the badges and the .pptx's groups are
     unchanged. PowerPoint has the same idea (Animate text: By word / By
     letter, a <p:iterate> on the effect). Cut at render time, as the pieces
     are: the model is never split.

     A word is a run without spaces, so its punctuation stays with it, and
     it is an inline-block so that any entrance of 48a can play on it; the
     spaces between stay bare text, which is where lines break, so a flowing
     box wraps as a still one does. A letter that only shows or fades stays
     inline, as it was set. One that moves has to be a box, so its word is
     another, as wide as the word was: no line breaks inside it, and none
     breaks elsewhere for the letters' lost kerning. What is drawn or typed
     letter by letter already, and Highlight only, which is all there from
     the start, do not flow. */
  var CASC_GAP={word:0.12,letter:0.04};
  function cascOf(a){
    if(!a||a.k!=='text'||!a.anim||twpOn(a)) return '';
    var c=a.anim.casc;
    if(c!=='word'&&c!=='letter') return '';
    var f=typeof fxDef==='function'?fxDef(a.anim.type):null;
    if(a.anim.type==='type'||(f&&f.js)) return '';
    if(a.anim.hl===1||a.anim.hl===true) return '';
    return c;
  }
  /* seconds between one word (or letter) and the next: 0.02 to 1 */
  function cascGap(a){
    var c=cascOf(a); if(!c) return 0;
    var g=+a.anim.gap;
    if(!isFinite(g)||g<=0) g=CASC_GAP[c];
    return Math.max(0.02,Math.min(1,Math.round(g*100)/100));
  }
  /* how many words (or letters) the box flows in, off the MODEL -- the
     ribbon's readout and the Story's caption, which have no layer */
  function cascCount(a){
    var c=cascOf(a); if(!c) return 0;
    var t=String(a.text||'');
    if(a.html){var d=document.createElement('template');d.innerHTML=a.html;
      t=d.content.textContent||t;}   /* (inert) */
    var words=t.match(/\S+/g)||[];
    if(c==='word') return words.length;
    var n=0;words.forEach(function(w){n+=Array.from(w).length;});
    return n;
  }
  /* wrap every word (or letter) under `roots` in a span; the spans, in
     reading order. Maths is drawn whole and never cut. `boxes`: letters that
     move, each word of them held together. */
  function cascWrap(roots,c,boxes){
    var out=[],held=[];
    function span(doc,cls,t){
      var e=doc.createElement('span');e.className=cls;
      if(t!=null) e.textContent=t;
      return e;
    }
    /* Array.from keeps a surrogate pair -- an emoji -- whole */
    function letters(to,w){
      Array.from(w).forEach(function(ch){
        var l=span(to.ownerDocument,'an-fl-l',ch);
        to.appendChild(l);out.push(l);});
    }
    roots.forEach(function(root){
      if(!root) return;
      var w=document.createTreeWalker(root,NodeFilter.SHOW_TEXT,null,false);
      var n,nodes=[];
      while((n=w.nextNode())){
        var p=n.parentNode;
        if(p&&p.closest&&p.closest('mjx-container,svg,.an-fl-w,.an-fl-l,'
          +'.an-fl-g,.an-buildno')) continue;
        if(/\S/.test(n.nodeValue)) nodes.push(n);
      }
      nodes.forEach(function(n){
        var t=n.nodeValue,doc=n.ownerDocument,frag=doc.createDocumentFragment();
        var re=/\S+/g,at=0,m;
        while((m=re.exec(t))){
          if(m.index>at) frag.appendChild(doc.createTextNode(t.slice(at,m.index)));
          if(c==='word'){
            var sp=span(doc,'an-fl-w',m[0]);
            frag.appendChild(sp);out.push(sp);
          } else if(boxes){
            var g=span(doc,'an-fl-g',m[0]);
            frag.appendChild(g);held.push(g);
          } else letters(frag,m[0]);
          at=m.index+m[0].length;
        }
        if(at<t.length) frag.appendChild(doc.createTextNode(t.slice(at)));
        n.parentNode.replaceChild(frag,n);
      });
    });
    /* measured while they are whole, all of them in one layout */
    var ems=held.map(function(g){
      var cs=getComputedStyle(g);
      return parseFloat(cs.width)/parseFloat(cs.fontSize);});
    held.forEach(function(g,i){
      var w=g.textContent;
      if(ems[i]>0) g.style.width=ems[i].toFixed(4)+'em';
      g.textContent='';letters(g,w);
    });
    return out;
  }
  /* the bullet of a list's entry comes with the first of its words */
  function cascDots(spans,gap){
    var seen=[];
    spans.forEach(function(sp,i){
      var li=sp.closest('li,[data-list]'),r;
      if(!li||seen.indexOf(li)>=0) return;
      seen.push(li);
      r=li.ownerDocument.createRange();
      r.setStart(li,0);r.setEndBefore(sp);
      if(/\S/.test(r.toString())) return;    /* its beginning is there */
      li.classList.add('an-mk-flow');
      li.style.animation='anMk .01s '+(i*gap).toFixed(3)+'s both';
    });
  }
  /* The last word's wait, on the stop just taken: the show's clock
     (autoArm) counts an After previous from the end of the flow, which is
     PowerPoint's own reading of "after the previous one". */
  var cascTail=0;
  /* the words of `roots` (a box's arriving pieces), or of the whole box,
     come in with the box's own entrance. `all`: at once, whether or not the
     box flows, for a sentence in the middle of a line, which cannot move as
     a box can. */
  function cascPaint(el,a,roots,all){
    var c=cascOf(a)||(all?'word':''); if(!c||!el) return 0;
    var host=el.querySelector('.an-tx')||el,x=fxNow(a);
    var spans=cascWrap((roots&&roots.length)?roots:[host],c,
      x.t!=='appear'&&x.t!=='fade');
    if(!spans.length) return 0;
    var gap=cascGap(a),css=x.s?fxCss(x):'anIn-appear .03s step-end';
    spans.forEach(function(sp,i){
      sp.classList.add('an-fl','an-fl-'+x.t);
      fxDressBit(sp,x);
      sp.style.animation=css+' '+(i*gap).toFixed(3)+'s both';
    });
    cascDots(spans,gap);
    el.classList.add('an-flowing');
    var tail=(spans.length-1)*gap+(x.s>0.6?x.s:0);
    if(tail>cascTail) cascTail=tail;
    return tail;
  }
