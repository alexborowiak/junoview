/* 51b-handout-blanks.js: what a handout leaves blank to fill in.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Handouts to fill in ----
     Words are marked on a span, data-hh="1", as a highlight or a text
     effect is; in the handout each is a line of the same width to write
     on. An object says it as `hoh`: 'box' is an empty box of its size,
     'out' is left out, and 'words' (a text box, a shape with words, a
     title) makes every word a line and keeps the box. Nothing is drawn for
     either on the slide: the slide, the show, an ordinary PDF and every
     picture of the slide are unchanged. The marks are read where a sheet is
     printed, over the page the PDF draws (hohPaint), so a blank is exactly
     where its words were and as wide. The words themselves are taken out of
     the sheet, never painted in no colour, or a PDF would still hold the
     answers.

     What is marked is shown by the menu's ticks, by Object info and by the
     list at the foot of the same menu, where a click on a row goes to it. */
  var HOH_KINDS=[['box','An empty box','frame','An empty box of the same size, '
      +'to draw or write in'],
    ['out','Left out','exit','Nothing, and the place left empty'],
    ['words','Words as blanks','blanks','A line to write on for every word; '
      +'the box stays as it is']];
  function hohWordy(a){
    return !!a&&(a.k==='text'||!a.k)&&!a.bib;}
  function hohOf(a){
    var k=a&&a.hoh;
    if(k==='box'&&a.k==='arrow') return 'out';   /* a line has no box */
    return (k==='box'||k==='out'||(k==='words'&&hohWordy(a)))?k:'';
  }
  /* where the blanks show: handouts of a talk, or a logbook printed for
     someone to fill in (its PDF / print asks) */
  function hohWhere(){return isLogbook()?'a copy to fill in':'handouts';}
  function hohSay(k){
    var r=HOH_KINDS.filter(function(x){return x[0]===k;})[0];
    return r?r[1].toLowerCase():'';
  }
  /* ---- the words: marked and unmarked ----------------------------------- */
  /* what the caret's box holds, as pieces of text and the things in it
     that are one piece (a citation drawn as what it reads, an equation) */
  function hohUnits(root){
    var out=[],pos=0;
    (function walk(n){
      for(var c=n.firstChild;c;c=c.nextSibling){
        var l=(c.textContent||'').length;
        if(c.nodeType===3){
          if(l) out.push({n:c,s:pos,e:pos+l,t:1});
          pos+=l;
        } else if(c.nodeType===1){
          if(c.getAttribute('contenteditable')==='false'||c.tagName==='LB-GAP'){
            if(l&&c.tagName!=='P') out.push({n:c,s:pos,e:pos+l});
            pos+=l;
          } else walk(c);
        }
      }
    })(root);
    return out;
  }
  function hohSpanOf(n,root){
    for(n=n.parentNode;n&&n!==root;n=n.parentNode)
      if(n.nodeType===1&&n.hasAttribute('data-hh')) return n;
    return null;
  }
  function hohUnwrap(sp){
    sp.removeAttribute('data-hh');
    if(sp.attributes.length||!sp.parentNode) return;
    while(sp.firstChild) sp.parentNode.insertBefore(sp.firstChild,sp);
    sp.parentNode.removeChild(sp);
  }
  function hohJoin(list){
    list.forEach(function(sp){
      if(!sp.parentNode) return;
      function only(x){
        return x&&x.nodeType===1&&x.tagName==='SPAN'&&x.attributes.length===1
          &&x.hasAttribute('data-hh');}
      while(only(sp)&&only(sp.nextSibling)){
        var nx=sp.nextSibling;
        while(nx.firstChild) sp.appendChild(nx.firstChild);
        nx.remove();
      }
    });
  }
  /* the characters s to e of `root` marked or not. Each marked piece is in
     one span of its own, and a span partly in the stretch is cut there. */
  function hohWrap(root,s,e,on){
    var spans=[],units=hohUnits(root);
    units.forEach(function(u){
      u.sp=hohSpanOf(u.n,root);
      u.hit=u.e>s&&u.s<e;
      if(u.hit&&u.sp&&spans.indexOf(u.sp)<0) spans.push(u.sp);
    });
    var todo=[];
    units.forEach(function(u){
      if(!u.hit&&!(u.sp&&spans.indexOf(u.sp)>=0)) return;
      var was=!!u.sp;
      if(!u.hit){todo.push([u.n,was]);return;}
      if(!u.t){todo.push([u.n,on]);return;}
      var a=Math.max(0,s-u.s),b=Math.min(u.e,e)-u.s,t=u.n;
      var tail=b<t.nodeValue.length?t.splitText(b):null;
      var mid=a>0?t.splitText(a):t;
      if(mid!==t) todo.push([t,was]);
      todo.push([mid,on]);
      if(tail) todo.push([tail,was]);
    });
    spans.forEach(hohUnwrap);
    var made=[];
    todo.forEach(function(q){
      if(!q[1]||!q[0].parentNode) return;
      var sp=document.createElement('span');
      sp.setAttribute('data-hh','1');
      q[0].parentNode.insertBefore(sp,q[0]);
      sp.appendChild(q[0]);
      made.push(sp);
    });
    hohJoin(made);
  }
  /* are the characters s to e all marked? (the spaces between do not say) */
  function hohMarked(root,s,e){
    var any=false,all=true;
    hohUnits(root).forEach(function(u){
      if(!(u.e>s&&u.s<e)) return;
      var w=u.t?u.n.nodeValue.slice(Math.max(0,s-u.s),Math.min(u.e,e)-u.s)
        :(u.n.textContent||'');
      if(!/\S/.test(w)) return;
      any=true;
      if(!hohSpanOf(u.n,root)) all=false;
    });
    return any&&all;
  }
  /* A formula or a code the words are read from is marked whole: "$x^2$", a
     citation and "{fig}" are found in the text as typed, and a span through
     the middle of one would leave the slide showing the code in place of
     what the code draws. */
  var HOH_ATOM=/\$\$[\s\S]+?\$\$|\$[^$\n]+\$|\[-?@[^\]\n]*\]|\{[a-z]+(?::[^}\n]*)?\}|\\[A-Za-z]+\{[^}\n]*\}/g;
  function hohGrow(root,o){
    var out={s:o.s,e:o.e},pos=0;
    var ps=paraEls(root);
    if(!ps.length) ps=[root];
    ps.forEach(function(p){
      var t=p.textContent||'',m,re=new RegExp(HOH_ATOM.source,'g');
      while((m=re.exec(t))){
        var a=pos+m.index,b=a+m[0].length;
        if(b>out.s&&a<out.e){out.s=Math.min(out.s,a);out.e=Math.max(out.e,b);}
      }
      pos+=t.length;
    });
    /* not the spaces at either end: a blank is the words' width */
    var all=(root.textContent||'');
    while(out.s<out.e&&/\s/.test(all.charAt(out.s))) out.s++;
    while(out.e>out.s&&/\s/.test(all.charAt(out.e-1))) out.e--;
    return out;
  }
  /* the box being typed in with words highlighted: {el, o} */
  function hohRun(){
    var el=activeTextEditable(),sel=window.getSelection();
    if(!el||!selectionInside(el)||!sel.rangeCount||sel.isCollapsed) return null;
    var o=hohGrow(el,runOffsets(el,sel.getRangeAt(0)));
    return o.e>o.s?{el:el,o:o}:null;
  }
  function hohWordsSet(on){
    if(lbTblEach(function(){hohWordsSet(on);})) return true;
    var r=hohRun(); if(!r) return false;
    histSettle();
    edOp(r.el,function(){hohWrap(r.el,r.o.s,r.o.e,on);});
    runRestore(r.el,r.o);
    if(r.el.__jvFlush) r.el.__jvFlush();
    markDirty();
    return true;
  }
  /* ---- the objects ------------------------------------------------------ */
  function hohSel(){
    var s=pres.slides[cur]; if(!s) return [];
    if(selAnnot==='t'||selAnnot==='s') return [titleProps(s,selAnnot)];
    return selIdxs().map(function(i){return annotByIdx(s,i);})
      .filter(function(a){return a&&!a.flow;});
  }
  function hohObjSet(k){
    var list=hohSel(); if(!list.length) return 0;
    histSettle();
    list.forEach(function(a){
      var q=(k==='words'&&!hohWordy(a))?'box':(k==='box'&&a.k==='arrow')?'out':k;
      if(q) a.hoh=q; else delete a.hoh;
    });
    markDirty();
    if(typeof renderSelPane==='function') renderSelPane();
    return list.length;
  }
  /* ---- everything marked, in the file's order --------------------------- */
  /* the marked stretches of a piece of stored rich words, as characters:
     a stretch cut by bold or a colour is one */
  function hohStretches(h){
    if(!h||h.indexOf('data-hh')<0) return [];
    var t=document.createElement('template');t.innerHTML=h;
    var out=[],pos=0,last=null;
    (function walk(n,on,p){
      [].forEach.call(n.childNodes,function(c){
        if(c.nodeType===3){
          var l=c.nodeValue.length;
          if(on&&l){
            if(last&&last.e===pos&&last.p===p){last.e+=l;last.t+=c.nodeValue;}
            else out.push(last={s:pos,e:pos+l,t:c.nodeValue,p:p});
          }
          pos+=l;
        } else if(c.nodeType===1)
          walk(c,on||c.hasAttribute('data-hh'),c.tagName==='P'?c:p);
      });
    })(t.content,false,null);
    return out.filter(function(x){return /\S/.test(x.t);});
  }
  function hohList(){
    var out=[];
    function words(a,si,idx,key){
      textPages(a).forEach(function(pg,n){
        hohStretches(pg.h).forEach(function(x){
          out.push({si:si,idx:idx,key:key,n:n,s:x.s,e:x.e,how:'words',run:1,
            t:x.t.replace(/\s+/g,' ').trim()});});
      });
    }
    if(isLogbook()) lbSecList().forEach(function(r){
      words(lbFlowOf(r.id),r.at,null,r.id);});
    (pres.slides||[]).forEach(function(s,si){
      if(!s) return;
      if(s.layout==='title') ['t','s'].forEach(function(w){
        var p=s[w==='t'?'tprops':'sprops'],k=hohOf(p);
        if(k) out.push({si:si,idx:w,how:k,
          t:String((w==='t'?s.title:s.sub)||'').replace(/\s+/g,' ').trim()});
      });
      (s.annots||[]).forEach(function(a,i){
        if(!a||a.flow) return;
        var k=hohOf(a);
        if(k){
          out.push({si:si,idx:i,how:k,
            t:(a.k==='text'?String(a.text||''):annotLabel(a))
              .replace(/\s+/g,' ').trim()||objKindName(a)});
          return;      /* the whole of it: its own words say nothing more */
        }
        if(a.k==='text') words(a,si,i,null);
      });
    });
    return out;
  }
  /* a row of the list pressed: there, with the object selected or the
     words highlighted */
  function hohGo(x){
    flushTextEdits();
    if(x.key!=null&&isLogbook()){
      /* lbRevealText counts in the plain text: a paragraph's end and a line
         break are a character there, and none here */
      var fl=lbFlowOf(x.key),pos=0,plain=0,at=-1;
      parasFrom(fl,fl.text,fl.html||'').some(function(p){
        var t=document.createElement('template');t.innerHTML=p.h||'';
        var l=t.content.textContent.length;
        if(x.s<pos+l){
          var seen=0,br=0,rel=x.s-pos,w=document.createTreeWalker(t.content,5),c;
          while((c=w.nextNode())&&seen<=rel){
            if(c.nodeType===3) seen+=c.nodeValue.length;
            else if(c.tagName==='BR') br++;
          }
          at=plain+rel+br;
          return true;
        }
        pos+=l;plain+=paraPlain(p.h).length+1;
        return false;
      });
      if(at>=0) lbRevealText(at,x.e-x.s,x.key);
      return;
    }
    if(!pres.slides[x.si]) return;
    cur=x.si;
    var a=annotByIdx(pres.slides[cur],x.idx);
    if(a&&x.run&&x.n) a.at=x.n;
    selAnnot=x.idx;selSet=[x.idx];
    refresh();
    if(x.run) setTimeout(function(){
      fontRunPut({idx:String(x.idx),o:{s:x.s,e:x.e}});},0);
  }
  /* ---- the menu ---------------------------------------------------------- */
  function hohMenuFill(m){
    m.textContent='';
    function head(t){
      var h=document.createElement('div');
      h.className='hd-lab hoh-head';h.textContent=t;
      m.appendChild(h);
    }
    function row(icon,label,title,fn,on){
      var b=document.createElement('button');
      b.type='button';b.className='dbtn vw-opt hoh-row';
      b.innerHTML=(on==null?'':'<span class="hoh-tick" aria-hidden="true">'
        +(on?'✓':'')+'</span>')+bic(icon)+' ';
      b.appendChild(document.createTextNode(label));
      if(title) b.title=title;
      if(on!=null){
        b.setAttribute('role','menuitemcheckbox');
        b.setAttribute('aria-checked',String(!!on));
      }
      b.addEventListener('mousedown',function(e){e.preventDefault();});
      b.addEventListener('click',function(e){
        e.stopPropagation();fn();});
      m.appendChild(b);
      return b;
    }
    function again(){hohMenuFill(m);}
    var run=hohRun(),objs=run?[]:hohSel();
    if(run){
      var w=(run.el.textContent||'').slice(run.o.s,run.o.e)
        .replace(/\s+/g,' ').trim();
      head('The highlighted words: “'+(w.length>30?w.slice(0,29)+'…':w)+'”');
      var is=hohMarked(run.el,run.o.s,run.o.e);
      row('blanks','Left blank in '+hohWhere(),'A line to write on in '
        +hohWhere()+'; the '+(isLogbook()?'page':'slide')+' keeps the words',
        function(){hohWordsSet(!is);again();},is);
    } else if(objs.length){
      var same=objs.map(hohOf),one=same.every(function(k){return k===same[0];})
        ?same[0]:null;
      head((objs.length===1?'This object':'These '+objs.length+' objects')
        +' in '+hohWhere());
      row('eye','Shown','As on the '+(isLogbook()?'page':'slide'),function(){
        hohObjSet('');again();},one==='');
      var wordy=objs.some(hohWordy);
      var lines=objs.every(function(a){return a.k==='arrow';});
      HOH_KINDS.forEach(function(k){
        if(k[0]==='words'&&!wordy) return;
        if(k[0]==='box'&&lines) return;
        row(k[2],k[1],k[3],function(){hohObjSet(k[0]);again();},one===k[0]);
      });
    } else {
      var p=document.createElement('div');
      p.className='hoh-none';
      p.textContent=isLogbook()
        ?'Highlight words in the text, or select an object, to leave them '
          +'blank in '+hohWhere()+'.'
        :'Highlight words in a text box, or select an object, to leave them '
          +'blank in handouts.';
      m.appendChild(p);
    }
    var all=hohList();
    if(!all.length) return;
    head('Hidden in '+hohWhere()+': '+all.length);
    var box=document.createElement('div');box.className='hoh-list';
    m.appendChild(box);
    all.forEach(function(x){
      var b=document.createElement('button');
      b.type='button';b.className='dbtn vw-opt hoh-go';
      b.innerHTML=bic('locate')+' <span class="hoh-at"></span>'
        +'<span class="hoh-t"></span>';
      b.children[1].textContent=isLogbook()&&x.key!=null?''
        :(isLogbook()?'Page ':isStarboard()?'':'Slide ')
          +(isStarboard()?'':slideNo(x.si));
      var most=x.run?44:22;
      b.lastChild.textContent=(x.t.length>most?x.t.slice(0,most-1)+'…':x.t)
        +(x.run?'':', '+hohSay(x.how));
      b.title='Go to '+(x.run?'these words':'this object')
        +': '+(x.run?'a blank':hohSay(x.how))+' in '+hohWhere();
      b.addEventListener('mousedown',function(e){e.preventDefault();});
      b.addEventListener('click',function(e){
        e.stopPropagation();overlayHide(m);hohGo(x);});
      box.appendChild(b);
    });
    row('eye','Show everything in '+hohWhere(),'Nothing is blank, boxed or '
      +'left out of '+(isLogbook()?'a copy to fill in':'the handouts'),
      function(){
        overlayHide(m);hohClearAll();});
  }
  function hohClearAll(){
    flushTextEdits();
    histSettle();
    var n=hohList().length;
    function words(a){
      textPages(a).forEach(function(pg,k){
        if(!pg.h||pg.h.indexOf('data-hh')<0) return;
        var t=document.createElement('template');t.innerHTML=pg.h;
        [].slice.call(t.content.querySelectorAll('[data-hh]'))
          .forEach(hohUnwrap);
        parasStore(a,k,parasParse(sanitizeRich(t.innerHTML).html,null));
      });
    }
    if(isLogbook()){
      if(typeof lbHistIn==='function') lbHistIn();
      lbSecList().forEach(function(r){words(lbFlowOf(r.id));});
    }
    (pres.slides||[]).forEach(function(s){
      if(!s) return;
      ['tprops','sprops'].forEach(function(k){if(s[k]) delete s[k].hoh;});
      (s.annots||[]).forEach(function(a){
        if(!a) return;
        delete a.hoh;
        if(a.k==='text'&&!a.flow) words(a);
      });
    });
    markDirty();
    if(isLogbook()&&typeof lbRerender==='function') lbRerender();
    else renderSlide();
    toast(n===1?'One mark taken off':n+' marks taken off');
  }
  function hohOpen(btn,ev){
    var old=$('#hoh-menu');
    if(old){overlayDrop(old);if(!ev) return;}
    var m=document.createElement('div');
    m.className='sh-menu hoh-menu';m.id='hoh-menu';
    m.setAttribute('role','menu');
    /* a press in it keeps the caret and the highlighted words */
    m.addEventListener('mousedown',function(e){e.preventDefault();});
    hohMenuFill(m);
    if(!ev){overlayMount(btn,m);return;}
    /* from the right-click menu: where that was pressed, once its own click
       is over (which would close it) */
    setTimeout(function(){
      overlayMount(null,m);
      floatMenu({getBoundingClientRect:function(){
        return {left:ev.clientX,right:ev.clientX,top:ev.clientY,
          bottom:ev.clientY,width:0,height:0};}},m);
    },0);
  }
  function hohBoot(){
    var b=$('#pr-hoh');
    if(b){
      b.addEventListener('mousedown',function(e){e.preventDefault();});
      b.addEventListener('click',function(e){
        e.stopPropagation();hohOpen(b);});
    }
    onBtn('#pr-handouts',function(){printAsk({handout:1});});
    /* a logbook has no handouts: what it leaves blank is in the copy its
       PDF / print makes with Blanks to fill in */
    KIND_SAYS.logbook.push(['#pr-hoh',{w:'Blanks to fill in',
      tip:'Leave words, a picture or an equation blank in a copy to fill in '
        +'(File \u203a PDF / print)'}],
      ['.rbn-handouts>.rbn-lab',{w:'Worksheet'}]);
  }
  /* ---- a logbook's Word file ----------------------------------------------
     The words in a content control by this name (a Word document opened and
     saved keeps its controls); an object by the .pptx's own extension
     (pptx.js handoutExt), on what Word calls the drawing's properties. */
  function hohDocx(runs){
    return runs?'<w:sdt><w:sdtPr><w:alias w:val="Hidden in handouts"/>'
      +'<w:tag w:val="junoview.handout"/></w:sdtPr><w:sdtContent>'+runs
      +'</w:sdtContent></w:sdt>':'';
  }
  function hohDocxIs(sdt){
    var tg=dxiKid(dxiKid(sdt,'sdtPr')||sdt,'tag');
    return !!tg&&dxiA(tg,'val')==='junoview.handout';
  }
  function hohDocxObj(o,xml){
    var k=hohOf(o);
    if(!k) return xml;
    var ext='<a:extLst xmlns:a="'+DXU_A+'"><a:ext uri="'+HOH_URI
      +'"><jv:handout xmlns:jv="https://junoview.com/ns/2026" hide="'+k
      +'"/></a:ext></a:extLst>';
    return String(xml).replace(/<wp:docPr ([^>]*?)\/>/,function(all,at){
      return '<wp:docPr '+at+'>'+ext+'</wp:docPr>';});
  }
  var HOH_URI='{7B1C2E54-9D2A-4E0B-8C57-4A6F0C1142A1}';
  function hohDocxGet(el,o){
    var dp=el.getElementsByTagNameNS(DXU_WP,'docPr')[0];
    var ex=dp?dp.getElementsByTagNameNS(DXU_A,'ext'):[];
    for(var i=0;i<ex.length;i++){
      var kid=ex[i].getAttribute('uri')===HOH_URI?ex[i].firstElementChild:null;
      var k=kid?kid.getAttribute('hide'):'';
      if(k&&hohOf({k:o.k,hoh:k})) o.hoh=k;
    }
  }
  /* ---- the sheet ---------------------------------------------------------
     `how`: 'blank', or 'answers' -- the words as they are, over the same
     line. The page is the one the PDF draws, laid out; the words are
     measured, taken out and left as wide, word by word, so a line still
     ends where it ended. */
  function hohCut(host){
    /* each word a box of its own, and every other thing that stands in the
       line (an equation, a picture) one */
    var out=[];
    (function walk(n){
      [].slice.call(n.childNodes).forEach(function(c){
        if(c.nodeType===3){
          var bits=c.nodeValue.match(/\s+|[\u2e80-\u9fff\uac00-\ud7af\uff00-\uffef]|[^\s\u2e80-\u9fff\uac00-\ud7af\uff00-\uffef]+/g);
          if(!bits) return;
          var f=document.createDocumentFragment();
          bits.forEach(function(w){
            if(/^\s/.test(w)){f.appendChild(document.createTextNode(w));return;}
            var sp=document.createElement('span');
            sp.className='hoh-w';sp.textContent=w;
            f.appendChild(sp);out.push(sp);
          });
          n.replaceChild(f,c);
          return;
        }
        if(c.nodeType!==1) return;
        var tag=c.tagName.toLowerCase();
        if(tag==='br') return;
        if(/^(mjx-container|img|svg|math)$/.test(tag)){
          var w=document.createElement('span');
          w.className='hoh-w'+(c.getAttribute('display')==='true'?' hoh-wd':'');
          n.replaceChild(w,c);w.appendChild(c);out.push(w);
          return;
        }
        /* a link would say where its words went */
        if(tag==='a') ['href','data-sid','data-to','title'].forEach(function(k){
          c.removeAttribute(k);});
        walk(c);
      });
    })(host);
    return out;
  }
  /* the character beside a word in its line ('' at an end of the line): a
     word's box is a place a line may end, and the word beside a bracket or
     a comma was not one, so those two are joined (a word joiner) */
  var HOH_BLK=/^(P|DIV|LI|TD|TH|H[1-6]|BLOCKQUOTE|PRE)$/;
  function hohBeside(sp,back){
    for(var n=sp;n;){
      var q=back?n.previousSibling:n.nextSibling;
      while(!q){
        n=n.parentNode;
        if(!n||HOH_BLK.test(n.tagName||'')
           ||(n.hasAttribute&&n.hasAttribute('data-td'))) return '';
        q=back?n.previousSibling:n.nextSibling;
      }
      while(q.nodeType===1&&q.firstChild&&!q.classList.contains('hoh-w'))
        q=back?q.lastChild:q.firstChild;
      if(q.nodeType===1&&(q.tagName==='BR'||HOH_BLK.test(q.tagName))) return '';
      var t=q.textContent||'';
      if(t) return back?t.charAt(t.length-1):t.charAt(0);
      n=q;
    }
    return '';
  }
  function hohBlankWords(hosts,how){
    var cut=[];
    hosts.forEach(function(h){
      h.classList.add('hoh-line');
      if(how==='answers'){h.classList.add('hoh-ans');return;}
      cut.push.apply(cut,hohCut(h));
    });
    /* measured together, then written together */
    var w=cut.map(function(sp){
      return parseFloat(getComputedStyle(sp).width)||0;});
    var tie=cut.map(function(sp){
      var l=hohBeside(sp,true),r=hohBeside(sp,false);
      return [!!l&&/\S/.test(l),!!r&&/\S/.test(r)];});
    cut.forEach(function(sp,i){
      sp.textContent='';
      sp.style.width=w[i].toFixed(2)+'px';
      sp.classList.add('hoh-gone');
      function wj(){return document.createTextNode('\u2060');}
      if(tie[i][0]) sp.parentNode.insertBefore(wj(),sp);
      if(tie[i][1]) sp.parentNode.insertBefore(wj(),sp.nextSibling);
    });
  }
  /* an object's place, empty */
  function hohBoxOf(el){
    var h=el.offsetHeight,w=el.offsetWidth;
    el.textContent='';
    if(h&&w){el.style.width=w+'px';el.style.height=h+'px';el.style.minHeight='0';}
    ['title','aria-label','aria-describedby','role'].forEach(function(k){
      el.removeAttribute(k);});
    el.classList.add('hoh-bx');
  }
  function hohPage(page,how){
    var s=page._jvS; if(!s) return;
    var layer=page.querySelector('.annot-layer');
    var hosts=[];
    function obj(a,idx){
      var k=hohOf(a); if(!k||!layer) return;
      var els=$$('[data-idx="'+idx+'"]',layer).filter(function(e){
        return !e.parentElement.closest('[data-idx="'+idx+'"]');});
      if(k==='words'){
        els.forEach(function(e){
          var tx=e.querySelector('.an-tx')||e;
          $$('[data-hh]',tx).forEach(function(q){q.removeAttribute('data-hh');});
          /* the line is under the words: each paragraph's own */
          var ps=paraEls(tx);
          ps.forEach(function(p){
            var sp=document.createElement('span');
            while(p.firstChild) sp.appendChild(p.firstChild);
            p.appendChild(sp);
            hosts.push(sp);
          });
          if(ps.length) return;
          /* Markdown's blocks, or a formula: each piece of text its own */
          var w=document.createTreeWalker(tx,NodeFilter.SHOW_TEXT,null),n,ts=[];
          while((n=w.nextNode()))
            if(/\S/.test(n.nodeValue)&&!n.parentElement.closest(
                'mjx-container,svg')) ts.push(n);
          ts=ts.concat($$('mjx-container',tx));
          ts.forEach(function(t){
            var sp=document.createElement('span');
            t.parentNode.insertBefore(sp,t);sp.appendChild(t);
            hosts.push(sp);
          });
        });
        return;
      }
      if(how==='answers') return;
      els.forEach(function(e){
        if(k==='box'&&e.classList.contains('an-item')) hohBoxOf(e);
        else e.remove();
      });
    }
    (s.annots||[]).forEach(function(a,i){if(a) obj(a,i);});
    if(s.layout==='title'){obj(s.tprops,'t');obj(s.sprops,'s');}
    /* a contents line reads a heading's words: blank there too */
    hohToc(page);
    $$('[data-hh]',page).forEach(function(q){
      if(!q.closest('.hoh-line')&&!(q.parentElement
         &&q.parentElement.closest('[data-hh]'))) hosts.push(q);});
    hohBlankWords(hosts,how);
  }
  var hohHeads=null;   /* a logbook's headings with words marked in them */
  function hohToc(page){
    if(!hohHeads||!hohHeads.length) return;
    $$('p[data-st^="toc"]',page).forEach(function(p){
      var a=p.querySelector('a')||p,t=a.textContent||'';
      hohHeads.forEach(function(h){
        var at=t.lastIndexOf(h.t);
        if(at<0||at+h.t.length!==t.length) return;
        h.m.forEach(function(x){hohWrap(a,at+x.s,at+x.e,true);});
      });
    });
  }
  function hohHeadsOf(){
    if(!isLogbook()) return null;
    var out=[];
    lbSecList().forEach(function(r){
      var fl=lbFlowOf(r.id);
      parasFrom(fl,fl.text,fl.html||'').forEach(function(p){
        if(!LB_TOC_LV[p.st]||String(p.h).indexOf('data-hh')<0) return;
        out.push({t:paraPlain(p.h).replace(/\u200b/g,'').trim(),
          m:hohStretches(p.h)});
      });
    });
    return out;
  }
  /* every page of a print root, as each is asked for (page._jvHoh) */
  function hohPaint(root){
    hohHeads=hohHeadsOf();
    try{
      $$('.print-page',root).forEach(function(pg){
        if(pg._jvHoh==='blank'||pg._jvHoh==='answers') hohPage(pg,pg._jvHoh);});
    }finally{hohHeads=null;}
  }
