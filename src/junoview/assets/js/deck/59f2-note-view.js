/* 59f2-note-view.js: a note as a page of its own, embeds and blocks.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- A note as a page ----
     A long note opens as a page of its own, in the board's place on its
     notes page: the note's text wide, with headings, quotes, code and
     maths beside lists, an Outline of its headings beside it, and under it
     what links to it and its own graph. "Long" is more than a card shows
     well (jnLong). Open as page (a note's More, the top of an open note)
     opens any note so; All notes, Escape or a press down the side goes
     back to the board.
       Blocks are the paragraph styles the text already knows (h1, h2, h3,
       quote, pre: PARA_ST), written <p data-st> in the text being written
       (jnParasMarkup) and kept as they are. Heading 1, Heading 2, Heading
       3, Quote and Code on the page's own row set the line the caret is
       in, or set it back; "# ", "## ", "### ", "> " and "```" at the start
       of a line do too, as "- " and "1. " begin a list. Enter after a
       heading goes on in plain text; Enter on an empty quote or code line
       leaves it.
       Maths is $..$ or $$..$$ in the text, set as it reads wherever the
       caret is not: the caret goes into a formula pressed, and it is set
       again as the caret leaves (the text keeps the dollars, and so do the
       note's file and every export).
       An embed, ![[note]], is another note shown inside this one: a line
       holding <a data-jn="ID" data-em="1">, drawn as that note's text in a
       box, as it is now (on the card, in the note being written and on the
       page) and written into a slide or a logbook as a link. An embed
       inside an embed is a link, so two notes that embed each other
       end. */
  /* a note that reads better as a page than in a card */
  function jnLong(n){
    if(!n||n.items) return false;
    var h=String(n.html||'');
    return String(n.text||'').length>1200
      ||String(n.text||'').split('\n').length>16
      ||/data-st="(h1|h2|h3|pre|quote)"/.test(h)||h.indexOf('data-em="1"')>=0;
  }
  /* ---- an embed, drawn ---------------------------------------------------- */
  /* the box an embed is drawn as: its note's name (a press opens it) and
     its words as they are now. `deep`: inside another embed, where an
     embed is only a link. */
  function jnEmbBox(id,from,deep){
    var g=jnById(id),box=jnEl('div','jn-emb');
    box.setAttribute('data-jn',id);box.setAttribute('data-em','1');
    box.setAttribute('contenteditable','false');
    var head=jnEl('div','jn-emb-h');
    var open=jnEl('button','jn-emb-t');open.type='button';
    open.innerHTML=bic('embed');
    open.appendChild(jnEl('span','',g?jnName(g.note):'A note that has been deleted'));
    open.title=g?'Open the note “'+jnName(g.note)+'”':'';
    open.disabled=!g;
    jnEmbWire(open,id,from);
    head.appendChild(open);
    box.appendChild(head);
    var body=jnEl('div','jn-emb-b');
    if(g&&!g.note.bin){
      if(g.note.items){
        var ul=jnEl('ul','jn-cl');
        g.note.items.slice(0,30).forEach(function(i){
          ul.appendChild(jnEl('li','jn-ci'+(i.l?' sub':'')+(i.c?' on':''),
            (i.c?'☑ ':'☐ ')+i.t));});
        body.appendChild(ul);
      } else {
        var ps=jnBodyParas(g.note);
        /* an embed in an embed: its link, no deeper */
        ps.forEach(function(p){
          if(p.h.indexOf('data-em="1"')>=0)
            p.h=p.h.replace(/ data-em="1"/g,'');});
        body.innerHTML=jnParasMarkup(ps)||'';
        jnNlDress(body,false,from);
        if(typeof jnTagDress==='function') jnTagDress(body);
      }
      (g.note.pics||[]).slice(0,4).forEach(function(p){
        var im=jnEl('img');im.src=p.src;im.alt=p.alt||'';im.loading='lazy';
        body.appendChild(im);});
    } else body.appendChild(jnEl('p','jn-none-s',g?'This note is in the bin':
      'The note this showed has been deleted'));
    box.appendChild(body);
    box.__jnSig=g?jnSig(g.note)+(g.note.color||''):'gone';
    if(g) jnPaint(box,g.note.color);
    return box;
  }
  /* an embed's name, a press on it opening its note */
  function jnEmbWire(open,id,from){
    open.addEventListener('mousedown',function(e){e.preventDefault();});
    open.addEventListener('click',function(e){
      e.preventDefault();e.stopPropagation();
      jnFollowNote(id,typeof from==='function'?from():from);});
  }
  /* the lines of some drawn words that are embeds, as boxes */
  function jnEmbDress(el,from,edit){
    $$('a[data-jn][data-em]',el).forEach(function(a){
      if(a.closest('.jn-emb')) return;
      var line=a.parentNode;
      while(line&&line!==el&&line.parentNode!==el&&!/^(LI|P|DIV)$/.test(line.tagName))
        line=line.parentNode;
      var box=jnEmbBox(a.getAttribute('data-jn'),from);
      box.__jnFrom=from;
      if(!edit) box.removeAttribute('contenteditable');
      if(line&&line!==el&&line.textContent.trim()===a.textContent.trim())
        jnBoxLine(el,line,box);
      else a.parentNode.replaceChild(box,a);
    });
  }
  /* The embeds in text being written, drawn again where their note has
     changed (jnChanged). The update is in place: the box stays the node it
     is, and only what is inside it (contenteditable=false, so no step of
     the browser's undo is in there) is new. A box put in a new node's place
     would be a node the browser's undo does not know: Ctrl+Z of the embed
     would bring back the ![[Name]] it was typed as and leave the new box
     beside it. */
  function jnEmbRefresh(){
    $$('.jn-ed-body .jn-emb').forEach(function(b){
      var id=b.getAttribute('data-jn'),g=jnById(id);
      var sig=g?jnSig(g.note)+(g.note.color||''):'gone';
      if(sig===b.__jnSig) return;
      var fresh=jnEmbBox(id,b.__jnFrom);
      /* in the deck's editor drawing, not a step of its undo */
      jnQuiet(b,function(){
        b.replaceChildren.apply(b,[].slice.call(fresh.childNodes));
        jnPaint(b,g?g.note.color:'');
      });
      b.__jnSig=fresh.__jnSig;
    });
  }
  /* what is drawn inside a note's words -- an embed, a notes list, a
     formula set as it reads -- is no step of their undo when they are the
     deck's editor's (41 refQuiet): Ctrl+Z after an embedded note changed
     put its old words back */
  function jnQuiet(n,fn){
    var tx=n&&n.closest?n.closest('.an-tx'):null;
    if(tx&&tx.__jvJ&&typeof refQuiet==='function') refQuiet(tx,fn);
    else fn();
  }
  /* the words being written, as a note keeps them: an embed's box back to
     its line, a formula set back to its dollars (jnReadBody reads this) */
  function jnBodyOut(el){
    if(!el.querySelector('.jn-emb,.jn-math,.jn-nq')) return el;
    var c=el.cloneNode(true);
    $$('.jn-emb',c).forEach(function(b){
      var a=document.createElement('a');
      a.setAttribute('data-jn',b.getAttribute('data-jn'));
      a.setAttribute('data-em','1');
      a.textContent=(b.querySelector('.jn-emb-t span')||{}).textContent||'note';
      jnBoxBack(b,a);
    });
    $$('.jn-math',c).forEach(function(m){
      m.parentNode.replaceChild(document.createTextNode(m.getAttribute('data-tex')||''),m);
    });
    /* a notes list back to its line (59j) */
    $$('.jn-nq',c).forEach(function(b){
      var a=document.createElement('a');
      a.setAttribute('data-nq',b.getAttribute('data-nq')||'');
      a.textContent='Notes list';
      jnBoxBack(b,a);
    });
    return c;
  }
  /* a box that stands for a line, the line itself (in a note's words the
     deck's editor leaves it be: 20 paraBoxLine) */
  function jnBoxLine(el,line,box){line.parentNode.replaceChild(box,line);}
  /* ...and back to its link, on a line of its own */
  function jnBoxBack(b,a){
    var host=b.parentNode;
    if(host&&host.tagName==='P'&&host.children.length===1
       &&!host.textContent.replace(b.textContent,'').trim()){
      host.replaceChild(a,b);return;}
    var p=document.createElement('p');p.appendChild(a);
    host.replaceChild(p,b);
  }
  /* the markup a box is put in with, and the empty line after it: a
     paragraph in a note's words, which are the deck's editor's */
  function jnBoxHtml(body,html){
    return html+(body.classList&&body.classList.contains('an-tx')
      ?'<p><br></p>':'<div><br></div>');
  }
  /* An embed put in at the caret, where ![[ and a name were typed: on a
     line of its own, the caret on the line after it. It is inserted by the
     browser's own insert, so Ctrl+Z in the text takes the embed back (and
     Ctrl+Y puts it in again) as it does typed text; by hand only where the
     browser will not. */
  function jnEmbPut(body,c,id,from){
    var r=document.createRange();
    r.setStart(c.node,c.from-1);r.setEnd(c.node,c.to);
    var s0=getSelection(),had=$$('.jn-emb',body),made=jnEmbBox(id,from),put=null;
    s0.removeAllRanges();s0.addRange(r);
    /* (its answer is not read: called while the browser is telling of the
       key that typed ]], it puts the embed in and answers false) */
    try{document.execCommand('insertHTML',false,jnBoxHtml(body,made.outerHTML));}
    catch(e){}
    put=$$('.jn-emb',body).filter(function(b){return had.indexOf(b)<0;})[0]||null;
    if(put){
      put.__jnFrom=from;put.__jnSig=made.__jnSig;
      var ob=put.querySelector('.jn-emb-t');
      if(ob) jnEmbWire(ob,id,from);
      var nx=put.nextSibling;
      if(nx&&nx.nodeType===1&&!nx.textContent){
        var rr=document.createRange();rr.setStart(nx,0);rr.collapse(true);
        s0.removeAllRanges();s0.addRange(rr);
      }
      return;
    }
    r=document.createRange();
    r.setStart(c.node,c.from-1);r.setEnd(c.node,c.to);
    r.deleteContents();
    var line=c.node;
    while(line&&line.parentNode!==body) line=line.parentNode;
    var box=jnEmbBox(id,from);
    box.__jnFrom=from;
    var after=document.createElement('div');after.appendChild(document.createElement('br'));
    if(!line){body.appendChild(box);body.appendChild(after);}
    else if(!line.textContent.trim()&&!(line.querySelector&&line.querySelector('a,img'))){
      body.replaceChild(box,line);box.after(after);}
    else {line.after(box);box.after(after);}
    var s=getSelection(),r2=document.createRange();
    r2.setStart(after,0);r2.collapse(true);
    s.removeAllRanges();s.addRange(r2);
    body.dispatchEvent(new Event('input',{bubbles:true}));
  }
  /* ---- blocks: the line the caret is in --------------------------------- */
  /* the line of the words being written that holds the caret: a direct
     child of the words (a <p>, a <div>), or a list's <li> */
  function jnLineAt(body){
    var s=getSelection();
    if(!s||!s.rangeCount) return null;
    var n=s.getRangeAt(0).startContainer;
    if(!body.contains(n)) return null;
    while(n&&n!==body){
      if(n.nodeType===1&&(n.parentNode===body||n.tagName==='LI')) return n;
      n=n.parentNode;
    }
    return null;
  }
  /* a line given a style ('' for plain words): a <p data-st>, which is how
     a paragraph's style is read back (paraAttrs) */
  function jnLineStyle(body,st){
    var line=jnLineAt(body);
    if(!line) return;
    if(line.tagName==='LI'){
      /* a list's line comes out of the list first */
      document.execCommand(line.parentNode.tagName==='OL'?'insertOrderedList'
        :'insertUnorderedList',false,null);
      line=jnLineAt(body);
      if(!line||line.tagName==='LI') return;
    }
    var cur=line.getAttribute('data-st')||'';
    if(cur===st) st='';
    var p=line;
    if(line.tagName!=='P'){
      /* the caret where it was in the line's words, the line a <p> now */
      var s0=getSelection(),r0=s0.rangeCount?s0.getRangeAt(0):null,
        an=r0&&r0.startContainer,ao=r0?r0.startOffset:0;
      p=document.createElement('p');
      while(line.firstChild) p.appendChild(line.firstChild);
      line.parentNode.replaceChild(p,line);
      if(!p.firstChild) p.appendChild(document.createElement('br'));
      var r=document.createRange();
      if(an&&an!==p&&p.contains(an)&&an.nodeType===3) r.setStart(an,ao);
      else if(p.childNodes.length===1&&p.firstChild.nodeName==='BR') r.setStart(p,0);
      else {r.selectNodeContents(p);r.collapse(false);}
      r.collapse(true);
      s0.removeAllRanges();s0.addRange(r);
    }
    if(st) p.setAttribute('data-st',st); else p.removeAttribute('data-st');
    if(!p.firstChild) p.appendChild(document.createElement('br'));
    body.dispatchEvent(new Event('input',{bubbles:true}));
  }
  /* "# ", "## ", "### ", "> " and "```" at the start of a line: its style;
     "- " and "1. ": a list. True when one was made. */
  function jnLineMark(body){
    var line=jnLineAt(body);
    if(!line||line.tagName==='LI') return false;
    var t=line.textContent.replace(/\u00a0/g,' ');
    var m=/^(#{1,3}|>|```|-|\*|1\.) $/.exec(t)||(/^```$/.test(t)?[t,'```']:null);
    if(!m) return false;
    var k=m[1];
    /* in the deck's editor "- " and "1. " are its own lists (autoList) */
    if((k==='-'||k==='*'||k==='1.')&&body.classList.contains('an-tx'))
      return false;
    line.textContent='';
    line.appendChild(document.createElement('br'));
    var r=document.createRange();r.setStart(line,0);r.collapse(true);
    var s=getSelection();s.removeAllRanges();s.addRange(r);
    if(k==='-'||k==='*') document.execCommand('insertUnorderedList',false,null);
    else if(k==='1.') document.execCommand('insertOrderedList',false,null);
    else jnLineStyle(body,{'#':'h1','##':'h2','###':'h3','>':'quote','```':'pre'}[k]);
    return true;
  }
  /* Enter: after a heading the next line is plain words; on an empty
     quote or code line it leaves the quote or the code */
  function jnLineEnter(body,e){
    var line=jnLineAt(body),st=line&&line.getAttribute('data-st');
    if(!st) return false;
    var empty=!line.textContent.replace(/[\u00a0\u200b\s]/g,'');
    if((st==='quote'||st==='pre')&&empty){
      e.preventDefault();
      line.removeAttribute('data-st');
      body.dispatchEvent(new Event('input',{bubbles:true}));
      return true;
    }
    return false;
  }
  /* the browser's Enter after a heading makes a new line carrying the
     heading's style: it comes off as the line is made (jnEdPage's input),
     before the next key -- a heading split in two stays two headings */
  function jnLineAfterHead(body){
    var n=jnLineAt(body),st=n&&n.getAttribute('data-st'),
      pv=n&&n.previousElementSibling;
    if(!st||!/^h[123]$/.test(st)||!pv||pv.getAttribute('data-st')!==st) return;
    if(n.textContent.replace(/[\u00a0\u200b\s]/g,'')) return;
    n.removeAttribute('data-st');
    n.removeAttribute('data-lbl');   /* the heading's own, not this line's */
  }
  /* ---- maths, set where the caret is not -------------------------------- */
  function jnMathRe(){return /\$\$([^$]+)\$\$|\$([^\s$](?:[^$]*[^\s$])?)\$/g;}
  function jnMathSet(body){
    var s=getSelection(),at=s&&s.rangeCount?s.getRangeAt(0).startContainer:null;
    var line=at?jnLineAt(body):null,todo=[];
    var w=document.createTreeWalker(body,NodeFilter.SHOW_TEXT),x;
    while((x=w.nextNode())){
      if(x.nodeValue.indexOf('$')<0) continue;
      if(x.parentNode.closest&&x.parentNode.closest('.jn-math,.jn-emb,a,[data-st="pre"]')) continue;
      if(line&&line.contains(x)) continue;
      todo.push(x);
    }
    var made=[];
    jnQuiet(body,function(){todo.forEach(function(t){
      var v=t.nodeValue,re=jnMathRe(),m,last=0,f=document.createDocumentFragment(),any=false;
      while((m=re.exec(v))){
        if(m.index>last) f.appendChild(document.createTextNode(v.slice(last,m.index)));
        var sp=jnEl('span','jn-math'+(m[1]!=null?' is-block':''));
        sp.setAttribute('contenteditable','false');
        sp.setAttribute('data-tex',m[0]);
        sp.textContent=m[1]!=null?'\\['+m[1]+'\\]':'\\('+m[2]+'\\)';
        sp.title='A formula. Click to change the formula';
        f.appendChild(sp);made.push(sp);
        last=m.index+m[0].length;any=true;
      }
      if(!any) return;
      if(last<v.length) f.appendChild(document.createTextNode(v.slice(last)));
      t.parentNode.replaceChild(f,t);
    });});
    made.forEach(function(sp){
      try{typeset(sp);}catch(e){}
    });
    return made.length;
  }
  /* a formula pressed: its dollars again, the caret in them */
  function jnMathOpen(body,sp){
    var t=document.createTextNode(sp.getAttribute('data-tex')||'');
    sp.parentNode.replaceChild(t,sp);
    var r=document.createRange();r.setStart(t,Math.max(1,t.nodeValue.length-1));
    r.collapse(true);
    var s=getSelection();s.removeAllRanges();s.addRange(r);
    try{body.focus({preventScroll:true});}catch(e){}
  }
  /* ---- code blocks: a language, a theme, line numbers ------------------
     A note's code is a run of code lines (<p data-st="pre">). The run says
     its language, its theme and line numbers on its lines (data-cb,
     "language,theme,1": 20 PARA_CB); unsaid, the language is guessed as a
     pasted code box's is and the theme is the one a new code box gets. It
     is coloured by the code boxes' highlighter (53b cbLines): on a card's
     face, which is drawn afresh and never read back, and, while it is
     written, in a copy laid over the words (jnCodeLayer), so the words
     written stay plain. A line holding a link, a picture or a formula
     keeps its own markup and is not coloured. */
  function jnCbCan(){
    return typeof cbLines==='function'&&typeof cbTheme==='function'
      &&typeof cbGuess==='function';
  }
  /* {lang, th, ln} from a line's data-cb; pure */
  function jnCbParse(v){
    var m=/^([a-z0-9_-]{0,20}),([a-z0-9_-]{0,20}),(1?)$/.exec(String(v||''));
    return m?{lang:m[1],th:m[2],ln:!!m[3]}:{lang:'',th:'',ln:false};
  }
  /* and back again: '' when nothing is said; pure */
  function jnCbStr(o){
    var s=String((o&&o.lang)||'')+','+String((o&&o.th)||'')+','+(o&&o.ln?'1':'');
    return s===',,'?'':s;
  }
  /* the runs of code lines in el, each a list of its <p>s */
  function jnCbRuns(el){
    var runs=[],run=null;
    $$('[data-st="pre"]',el).forEach(function(p){
      if(run&&run[run.length-1].nextElementSibling===p) run.push(p);
      else {run=[p];runs.push(run);}
    });
    return runs;
  }
  /* a code line's words, a break in it a "\n" (the break the browser
     keeps at the end of a line is none) */
  function jnCbText(p){
    var out='';
    function walk(n){
      for(var c=n.firstChild;c;c=c.nextSibling){
        if(c.nodeType===3) out+=c.nodeValue;
        else if(c.nodeName==='BR') out+='\n';
        else if(c.nodeType===1) walk(c);
      }
    }
    walk(p);
    out=out.replace(/\u200b/g,'');
    return /\n$/.test(out)?out.slice(0,-1):out;
  }
  /* what a run says, from the first of its lines that says it */
  function jnCbOf(run){
    for(var i=0;i<run.length;i++){
      var v=run[i].getAttribute('data-cb');
      if(v) return jnCbParse(v);
    }
    return jnCbParse('');
  }
  /* how a run is drawn: {o (what it says), lang, T (its theme), parts
     (each line's words), src} */
  function jnCbLook(run){
    var o=jnCbOf(run),parts=run.map(jnCbText),src=parts.join('\n');
    var lang=(o.lang&&typeof cbLangId==='function'&&cbLangId(o.lang))||cbGuess(src);
    var th=o.th&&cbTheme(o.th).id===o.th?o.th
      :(typeof cbThemeNew==='function'?cbThemeNew():'');
    return {o:o,lang:lang,T:cbTheme(th),parts:parts,src:src};
  }
  /* a line's coloured lines, numbered from `from` (0: not numbered) */
  function jnCbLinesHtml(lines,from){
    if(!from) return lines.join('\n');
    return lines.map(function(h,i){
      return '<span class="jn-cbln" data-n="'+(from+i)+'">'+h+'</span>';
    }).join('\n');
  }
  /* each line of a run, coloured: fn(p, html, numbered) */
  function jnCbEach(run,k,fn){
    var lines=cbLines(k.src,k.lang,k.T.id),at=0,num=1;
    run.forEach(function(p,i){
      var n=k.parts[i].split('\n').length;
      fn(p,jnCbLinesHtml(lines.slice(at,at+n),k.o.ln?num:0),
        !p.querySelector('a,img,.jn-math'));
      at+=n;num+=n;
    });
  }
  function jnCbCopy(src){
    try{
      navigator.clipboard.writeText(src).then(function(){toast('Code copied');},
        function(){toast('The browser did not allow the copy');});
    }catch(e){toast('The browser did not allow the copy');}
  }
  /* The row over a run's first line: its language and Copy, and, while
     it is written, its language, theme and line numbers to choose
     (o.set). */
  function jnCbHead(k,o){
    var h=jnEl('div','jn-cbh');
    h.setAttribute('contenteditable','false');
    h.style.color=k.T.fg;
    function sel(label,items,now,fn){
      var s=jnEl('select','jn-cbsel');
      s.setAttribute('aria-label',label);s.title=label;
      items.forEach(function(x){
        var op=jnEl('option','',x[1]);op.value=x[0];
        if(x[0]===now) op.selected=true;
        s.appendChild(op);
      });
      s.addEventListener('change',function(){fn(s.value);});
      h.appendChild(s);
    }
    function btn(ic,words,title,fn,cls){
      var b=jnEl('button','jn-cbb'+(cls?' '+cls:''));b.type='button';
      b.innerHTML=bic(ic);b.appendChild(jnEl('span','',words));b.title=title;
      b.addEventListener('mousedown',function(e){e.preventDefault();e.stopPropagation();});
      b.addEventListener('click',function(e){e.preventDefault();e.stopPropagation();fn(b);});
      h.appendChild(b);
      return b;
    }
    if(o&&o.set&&typeof CB_LANGS!=='undefined'&&typeof CB_THEMES!=='undefined'){
      sel('The code\u2019s language',CB_LANGS.map(function(L){return [L.id,L.name];}),
        k.lang,function(v){o.set({lang:v});});
      sel('The code\u2019s colours',CB_THEMES.map(function(T){return [T.id,T.name];}),
        k.T.id,function(v){o.set({th:v});});
      var nb=btn('numlist','Line numbers','Number the lines of this code',
        function(){o.set({ln:!k.o.ln});},'jn-cbb-ln');
      nb.setAttribute('aria-pressed',String(!!k.o.ln));
    } else {
      var L=typeof cbLangOr==='function'?cbLangOr(k.lang):null;
      h.appendChild(jnEl('span','jn-cbh-l',L?L.name:k.lang));
    }
    btn('copy','Copy','Copy this code',function(){jnCbCopy(k.src);});
    return h;
  }
  /* A card's code, coloured: its words drawn afresh in the run's colours,
     with its language and Copy over it */
  function jnCodeFace(el){
    if(!jnCbCan()) return;
    jnCbRuns(el).forEach(function(r){
      var k=jnCbLook(r);
      if(!k.src.trim()) return;
      jnCbEach(r,k,function(p,h,ok){
        if(ok) p.innerHTML=h||'<br>';
        p.classList.add('jn-cbf');
        if(k.o.ln) p.classList.add('jn-cbn');
        p.style.background=k.T.bg;p.style.color=k.T.fg;
      });
      r[r.length-1].classList.add('jn-cbl');
      var hd=jnCbHead(k,null);
      hd.style.background=k.T.bg;
      r[0].parentNode.insertBefore(hd,r[0]);
    });
  }
  /* The code being written, coloured. Under the words, each run's
     background; over them, each line's coloured copy, the words' own ink
     clear while it is there (deck.css .jn-cb-on), and the run's row of
     choices. The words themselves are never touched, so nothing coloured
     is written into the note; a choice is said on the run's lines, one
     step of the words' undo. o: {ro} */
  function jnCodeLayer(body,host,o){
    if(!jnCbCan()) return null;
    var under=jnEl('div','jn-cbly jn-cbly-u'),over=jnEl('div','jn-cbly jn-cbly-o');
    under.setAttribute('aria-hidden','true');
    host.appendChild(under);host.appendChild(over);
    var raf=0,ro=null,lastSig='';
    function soon(){
      if(!raf) raf=requestAnimationFrame(function(){raf=0;paint();});
    }
    function stop(){
      if(ro){ro.disconnect();ro=null;}
      if(!host.querySelector('.jn-cbly')) host.classList.remove('jn-cb-on');
      body.removeEventListener('input',soon);
      window.removeEventListener('resize',soon);
    }
    /* the run a choice was made on, as the words are now */
    function runOf(p0){
      return jnCbRuns(body).filter(function(r){return r.indexOf(p0)>=0;})[0]||null;
    }
    function set(p0,ch){
      var r=runOf(p0);if(!r) return;
      var was=jnCbOf(r),now={lang:was.lang,th:was.th,ln:was.ln},x;
      for(x in ch) now[x]=ch[x];
      var v=jnCbStr(now);
      function put(){r.forEach(function(p){
        if(v) p.setAttribute('data-cb',v); else p.removeAttribute('data-cb');});}
      if(body.__jvJ&&typeof edOp==='function') edOp(body,put); else put();
      body.dispatchEvent(new Event('input',{bubbles:true}));
      lastSig='';soon();
    }
    /* the caret's colour, the theme's ink of the run it is in */
    function caret(looks){
      var s=getSelection(),n=s&&s.rangeCount?s.getRangeAt(0).startContainer:null;
      var fg='';
      looks.forEach(function(x){
        if(n&&x.run.some(function(p){return p===n||p.contains(n);})) fg=x.k.T.fg;});
      if(!fg&&looks.length) fg=looks[0].k.T.fg;
      host.style.setProperty('--jn-cb-caret',fg||'currentColor');
    }
    function paint(){
      if(!body.isConnected){stop();return;}
      var runs=jnCbRuns(body);
      /* a line new to a block (typed, pasted, joined) says what the
         block says, so its gutter is the block's */
      if(!(o&&o.ro&&o.ro())) runs.forEach(function(r){
        var v=jnCbStr(jnCbOf(r));
        r.forEach(function(p){
          if((p.getAttribute('data-cb')||'')===v) return;
          if(v) p.setAttribute('data-cb',v); else p.removeAttribute('data-cb');
        });
      });
      host.classList.toggle('jn-cb-on',runs.length>0);
      var hr=host.getBoundingClientRect(),ox=hr.left+host.clientLeft,
        oy=hr.top+host.clientTop,looks=[],sig=[];
      runs.forEach(function(r){
        var k=jnCbLook(r),a=r[0].getBoundingClientRect(),
          z=r[r.length-1].getBoundingClientRect();
        looks.push({run:r,k:k});
        sig.push(jnCbStr(k.o),k.lang,k.T.id,k.src,
          Math.round(a.left-ox),Math.round(a.top-oy),Math.round(a.width),
          Math.round(z.bottom-a.top),r.map(function(p){
            return Math.round(p.getBoundingClientRect().height);}).join(','));
      });
      var s=sig.join('\u0001');
      if(s===lastSig){caret(looks);return;}
      lastSig=s;
      under.textContent='';over.textContent='';
      var inks=[];
      looks.forEach(function(x){
        var r=x.run,k=x.k,a=r[0].getBoundingClientRect(),
          z=r[r.length-1].getBoundingClientRect();
        var bg=jnEl('div','jn-cbbg');
        bg.style.cssText='left:'+(a.left-ox)+'px;top:'+(a.top-oy)+'px;width:'
          +a.width+'px;height:'+(z.bottom-a.top)+'px;background:'+k.T.bg;
        under.appendChild(bg);
        jnCbEach(r,k,function(p,h,ok){
          inks.push([p,ok]);
          if(!ok) return;
          var q=p.getBoundingClientRect(),cs=getComputedStyle(p),ln=jnEl('div','jn-cbline');
          ln.style.cssText='left:'+(q.left-ox)+'px;top:'+(q.top-oy)+'px;width:'
            +q.width+'px;height:'+q.height+'px;color:'+k.T.fg+';font:'+cs.font
            +';letter-spacing:'+cs.letterSpacing+';tab-size:'+cs.tabSize
            +';padding:'+cs.paddingTop+' '+cs.paddingRight+' '+cs.paddingBottom
            +' '+cs.paddingLeft+';text-indent:'+cs.textIndent+';white-space:'
            +cs.whiteSpace+';overflow-wrap:'+cs.overflowWrap+';word-break:'
            +cs.wordBreak+';text-align:'+cs.textAlign;
          if(k.o.ln) ln.classList.add('jn-cbn');
          ln.innerHTML=h||'\u200b';
          over.appendChild(ln);
        });
        var hd=jnCbHead(k,o&&o.ro&&o.ro()?null:{set:function(ch){set(r[0],ch);}});
        hd.style.left=(a.left-ox)+'px';hd.style.top=(a.top-oy)+'px';
        hd.style.width=a.width+'px';
        over.appendChild(hd);
      });
      /* a plain line's own ink goes clear under its copy; marked out of
         the words' undo, and never written (paraAttrs reads no class) */
      function ink(){inks.forEach(function(x){
        if(x[0].classList.contains('jn-cb-ink')!==x[1])
          x[0].classList.toggle('jn-cb-ink',x[1]);});}
      if(typeof eqQuiet==='function') eqQuiet(body,ink); else ink();
      caret(looks);
    }
    body.addEventListener('input',soon);
    ['keyup','mouseup','focus'].forEach(function(t){body.addEventListener(t,soon);});
    window.addEventListener('resize',soon);
    if(typeof ResizeObserver==='function'){ro=new ResizeObserver(soon);ro.observe(body);}
    if(document.fonts&&document.fonts.ready) document.fonts.ready.then(soon);
    soon();
    return {paint:soon};
  }
  /* ---- the page's words: blocks, maths and embeds as they are written ---- */
  /* jnEdLinks's, for a note being written as a page (o.layout 'page'):
     the shortcuts at the start of a line, Enter after a heading, formulas
     set where the caret is not */
  function jnEdPage(body,o){
    var mT=0;
    function soonMaths(){
      clearTimeout(mT);
      mT=setTimeout(function(){if(body.isConnected) jnMathSet(body);},350);
    }
    body.addEventListener('keydown',function(e){
      if(e.defaultPrevented||e.ctrlKey||e.metaKey||e.altKey) return;
      if(e.key==='Enter'&&!e.shiftKey) jnLineEnter(body,e);
    });
    body.addEventListener('input',function(e){
      if(e&&e.inputType==='insertText'&&e.data===' '&&jnLineMark(body)) return;
      if(e&&e.inputType==='insertParagraph') jnLineAfterHead(body);
      soonMaths();
    });
    /* "```" and Enter: a code block */
    body.addEventListener('keydown',function(e){
      if(e.key!=='Enter'||e.shiftKey||e.defaultPrevented) return;
      /* /list and Enter, a notes list (59j) */
      if(jnNqSlash(body,{page:o.page(),self:o.self()},e)) return;
      var line=jnLineAt(body);
      if(line&&line.tagName!=='LI'&&/^```\s*$/.test(line.textContent)){
        e.preventDefault();
        line.textContent='';line.appendChild(document.createElement('br'));
        var r=document.createRange();r.setStart(line,0);r.collapse(true);
        var s=getSelection();s.removeAllRanges();s.addRange(r);
        jnLineStyle(body,'pre');
      }
    },true);
    body.addEventListener('keyup',function(e){
      if(/^(Arrow\w+|Home|End|PageUp|PageDown|Enter)$/.test(e.key)) soonMaths();});
    body.addEventListener('mouseup',soonMaths);
    body.addEventListener('blur',function(){
      setTimeout(function(){if(document.activeElement!==body) jnMathSet(body);},0);});
    /* a formula pressed: its dollars, to change */
    body.addEventListener('mousedown',function(e){
      var sp=e.target.closest&&e.target.closest('.jn-math');
      if(!sp||!body.contains(sp)||o.ro()) return;
      e.preventDefault();
      jnMathOpen(body,sp);
    },true);
    setTimeout(function(){if(body.isConnected) jnMathSet(body);},0);
  }
  /* ---- the page: a note in the board's place ------------------------------ */
  var jnPgNow=null;
  /* a note opened as a page, on its notes page: the one on screen, or the
     notes page opened first. True when it was. */
  /* `hd`: the label of a heading of it to go to. `trail`: the notes it was
     opened from, which Back goes to (59e jnFollowNote) */
  function jnPageOpen(page,id,hd,trail){
    var g=jnFind(id,page);
    if(!g) return false;
    if(!jnUp()||pres.name!==g.page){
      /* its notes page first, then the note on it */
      if(jnOpenNow) jnOpenNow.close();
      jnOpenPage(g.page);
      setTimeout(function(){
        if(jnUp()&&pres.name===g.page) jnPageView(g.page,id,hd,trail);},500);
      return true;
    }
    if(jnOpenNow) jnOpenNow.close();
    jnPageView(g.page,id,hd,trail);
    return true;
  }
  /* a card pressed: a long note as a page on its notes page, any other
     over the board */
  function jnOpenBest(page,id){
    var g=jnFind(id,page);
    if(g&&jnLong(g.note)&&jnUp()&&pres.name===g.page) return jnPageView(g.page,id);
    return jnOpenFrom(page,id,[]);
  }
  function jnPageView(page,id,hd,trail){
    var B=jnPageB,g=jnFind(id,page);
    if(!B||!g) return null;
    if(jnPgNow) jnPgNow.close();
    if(typeof jnRecentAdd==='function') jnRecentAdd(id);
    var host=B.host,el=jnEl('section','jn-pgv');
    el.setAttribute('aria-label','Note');
    var top=jnEl('div','jn-pgv-top');
    /* Back to notes is the one way back; All notes and Close under the
       note would do the same thing under two names. What was written is
       kept either way. */
    var back=jnBtn(bic('return'),'Back to notes','Back to the notes (Esc). '
      +'What you wrote is kept',function(){V.close();},'jn-pgv-home');
    top.appendChild(back);
    /* opened from a link in another note: Back to that note, as it was
       open (over the board or as a page) */
    trail=trail||[];
    var prev=trail.length?trail[trail.length-1]:null,
      pf=prev?jnFind(prev.id,prev.page):null;
    if(pf&&!pf.note.bin)
      top.appendChild(jnBtn(bic('return'),'Back to “'+jnName(pf.note)+'”',
        'Open the note this one was opened from',function(){
          V.close();jnBackTo(trail);},'jn-pgv-back'));
    /* the notes page's name reads as where the note is ("In Notes"), and
       Back to notes as a boxed button: two grey words side by side would
       read as one */
    var where=jnEl('span','jn-pgv-where','In '+jnPageName(page));
    where.title='This note is on the notes page “'+jnPageName(page)+'”';
    top.appendChild(where);
    /* the Outline, folded into a menu button on a narrow page */
    var olDoor=jnBtn(bic('outline'),'Outline ▾','The note’s headings: click '
      +'one to go to it',function(b){olMenu(b);},'jn-pgv-oldoor');
    olDoor.hidden=true;
    top.appendChild(jnEl('span','jn-spring'));top.appendChild(olDoor);
    el.appendChild(top);
    var cols=jnEl('div','jn-pgv-cols');el.appendChild(cols);
    var mainCol=jnEl('div','jn-pgv-main');cols.appendChild(mainCol);
    var aside=jnEl('aside','jn-pgv-side');aside.setAttribute('aria-label','Outline');
    cols.appendChild(aside);
    var V={el:el,page:page,id:id,ed:null,trail:trail};
    var done=false;
    V.close=function(){
      if(done) return;
      done=true;
      if(V.ed) V.ed.close();
    };
    function gone(){
      done=true;
      el.remove();
      host.classList.remove('jn-paging','jn-pg-noside');
      if(roomRO) roomRO.disconnect();
      if(jnPgNow===V) jnPgNow=null;
      side.removeEventListener('click',sideClick,true);
      document.removeEventListener('pointerdown',offPage,true);
      B.drawSoon();
      jnPageFocus();
      jnTabsRedraw();   /* its tab stays, no longer lit */
    }
    V.ed=jnEditor({page:page,note:g.note,layout:'page',onDone:function(){gone();}});
    mainCol.appendChild(V.ed.el);
    /* the outline: the note's headings, a press going to one */
    var outT=0;
    function heads(){
      var body=V.ed.el.querySelector('.jn-ed-body');
      return body?$$('[data-st="h1"],[data-st="h2"],[data-st="h3"]',body):[];
    }
    function headGo(h){
      var body=V.ed.el.querySelector('.jn-ed-body');
      try{h.scrollIntoView({block:'start'});}catch(e){}
      var r=document.createRange();r.selectNodeContents(h);r.collapse(true);
      var s=getSelection();s.removeAllRanges();s.addRange(r);
      try{body.focus({preventScroll:true});}catch(e){}
    }
    /* one short line; how to make a heading is its tooltip */
    var OL_NONE='Headings in this note appear here.',
      OL_HOW='Use Heading 1, 2 or 3, or start a line with #, ## or ###';
    function outline(){
      clearTimeout(outT);
      outT=setTimeout(function(){
        aside.innerHTML='';
        var hs=heads();
        /* a note with no headings has no Outline: no heading over nothing
           (the column keeps its room, so the first heading moves nothing) */
        if(!hs.length) return;
        aside.appendChild(jnEl('h2','jn-pgv-oh','Outline'));
        var ol=jnEl('ol','jn-pgv-out');
        olPairs=[];
        hs.forEach(function(h){
          var li=jnEl('li','jn-pgv-o'+h.getAttribute('data-st').slice(1));
          var b=jnEl('button','',h.textContent.trim()||'Heading');b.type='button';
          b.addEventListener('click',function(){headGo(h);});
          li.appendChild(b);ol.appendChild(li);
          olPairs.push([h,b]);
        });
        aside.appendChild(ol);
        spy();
      },120);
    }
    /* the heading being read is marked in the Outline, as Word's
       navigation pane marks it, so scrolling down shows where the page
       is */
    var olPairs=[],spyT=0;
    function spy(){
      spyT=0;
      var sc=V.ed.el.querySelector('.jn-ed-in');
      if(!sc||!olPairs.length) return;
      var top=sc.getBoundingClientRect().top+48,at=olPairs[0];
      olPairs.forEach(function(x){
        if(x[0].isConnected&&x[0].getBoundingClientRect().top<=top) at=x;});
      /* (at the foot, the last heading, whose part is too short to reach
         the top) */
      if(sc.scrollTop>0&&sc.scrollTop+sc.clientHeight>=sc.scrollHeight-2)
        at=olPairs[olPairs.length-1];
      olPairs.forEach(function(x){
        x[1].classList.toggle('is-here',x===at);
        if(x===at) x[1].setAttribute('aria-current','location');
        else x[1].removeAttribute('aria-current');
      });
    }
    var spySc=V.ed.el.querySelector('.jn-ed-in');
    if(spySc) spySc.addEventListener('scroll',function(){
      if(!spyT) spyT=requestAnimationFrame(spy);},{passive:true});
    function olMenu(b){
      var m=jnMenu('jn-pgv-olmenu'),hs=heads();
      menuHead(m,'Outline');
      if(!hs.length){
        var none=jnEl('p','jn-none-s jn-pgv-olnone',OL_NONE);none.title=OL_HOW;
        m.appendChild(none);}
      hs.forEach(function(h){
        pjtMenuRow(m,'',h.textContent.trim()||'Heading',function(){headGo(h);})
          .classList.add('jn-pgv-o'+h.getAttribute('data-st').slice(1));
      });
      jnMenuAt(b,m);
    }
    /* The page has its room. Beside a project's files at 1100 px a note
       would be 365 px wide between the side list and the Outline, with its
       two rows of buttons (B to Maths over it, Colour to Close under it)
       each on two lines. As the board's place narrows the Outline narrows,
       then the side list folds (All notes goes back) and the Outline is
       wide again, then narrow, then a menu over the note: the first step
       where the note's row of buttons is one line and the note at least
       560 px wide. (The row under This note's buttons, which start a row
       of their own at jn-ed-brk: those are many, and go onto a second line
       before the side list gives way to them.) Each step is [side list
       folded, Outline narrow, Outline a menu button]. */
    var roomW=0,roomRO=null,
      STEPS=[[0,0,0],[0,1,0],[1,0,0],[1,1,0],[1,0,1]];
    function oneLine(row){
      var tops=[];
      if(row) [].forEach.call(row.children,function(k){
        if(k.classList.contains('jn-ed-brk')){tops=[];return;}
        var r=k.getBoundingClientRect();
        if(k.offsetParent) tops.push((r.top+r.bottom)/2);});   /* (middles) */
      return !tops.length||Math.max.apply(null,tops)-Math.min.apply(null,tops)<4;
    }
    function room(){
      if(done||!host.isConnected) return;
      var W=host.clientWidth;
      if(!W||Math.abs(W-roomW)<1) return;
      roomW=W;
      for(var i=0;i<STEPS.length;i++){
        var st=STEPS[i];
        host.classList.toggle('jn-pg-noside',!!st[0]);
        el.classList.toggle('jn-pgv-slim',!!st[1]);
        el.classList.toggle('jn-pgv-nool',!!st[2]);
        olDoor.hidden=!st[2];
        if(mainCol.clientWidth>=560
           &&oneLine(V.ed.el.querySelector('.jn-ed-acts'))) break;
      }
    }
    V.ed.el.addEventListener('input',outline);
    V.ed.el.addEventListener('jnwords',outline);
    /* a link to a heading opens the page at it, with the heading lit for a
       moment (the outline only where reduced motion is asked for) */
    V.goHead=function(lbl){
      var h=heads().filter(function(x){
        return x.getAttribute('data-lbl')===lbl;})[0];
      if(!h) return false;
      headGo(h);
      h.classList.add('jn-hd-lit');
      setTimeout(function(){h.classList.remove('jn-hd-lit');},1600);
      return true;
    };
    if(hd) setTimeout(function(){if(!done) V.goHead(hd);},60);
    /* a press down the side is a press on the board: the page goes */
    var side=host.querySelector('.jn-side')||host;
    function sideClick(e){
      if(side!==host&&side.contains(e.target)) V.close();
    }
    side.addEventListener('click',sideClick,true);
    /* and a press off the note -- on the page around it, or on the bars
       above where there is no control -- goes back to the notes, as it
       closes a note open over them; not while a menu or a note over the
       page takes that press */
    function offPage(e){
      var t=e.target;
      if(e.button!==0||done||!t||!t.closest||V.ed.el.contains(t)) return;
      /* (a menu or pop-up still showing takes the press itself) */
      if((jnOpenNow&&jnOpenNow.el.isConnected)||document.querySelector('.jn-modal')
         ||(typeof overlayStack!=='undefined'&&overlayStack.some(function(o){
           return !o.menu.hidden&&o.menu.isConnected;}))) return;
      var around=t===el||t===cols||t===mainCol||t===top||t===aside;
      if(!around&&!t.closest('#edit-tools,.deck-qat,#apptop,.open-tabs-row,'
        +'#rbn-tabs')) return;
      /* a control pressed is used, not a way out (the notes page holding
         the note is a region, and is no control) */
      var ctl=t.closest('button,input,select,textarea,a,label,[role],[tabindex],'
        +'[contenteditable]');
      if(ctl&&!ctl.contains(el)) return;
      V.close();
    }
    document.addEventListener('pointerdown',offPage,true);
    host.appendChild(el);
    host.classList.add('jn-paging');
    jnPgNow=V;
    room();
    if(typeof ResizeObserver==='function'){
      roomRO=new ResizeObserver(function(){room();});
      roomRO.observe(host);
    }
    outline();
    V.ed.focus();
    jnTabOpened(V);
    return V;
  }
  /* ---- A note as a page is a tab ----
     A note opened as a page gets a tab of its own in the bar under the
     page, lit while the page is up and kept after it is left, so it is a
     press away again; its × closes it. In a project it is one of the
     project's tabs ('n:'+id+':'+page, 57w projTabKeyOk), beside the files.
     On a notes page of its own the bar lists that page's notes opened so,
     after the page's own tab, kept per page in this browser. */
  var JN_TABS_KEY='junoview:note-tabs';
  function jnTabKey(page,id){return 'n:'+id+':'+page;}
  function jnTabParse(key){
    var m=/^n:([A-Za-z0-9_-]{1,40}):([\s\S]+)$/.exec(String(key||''));
    return m?{id:m[1],page:m[2]}:null;
  }
  /* the note a tab stands for, while it is on its page and not binned */
  function jnTabNote(key){
    var p=jnTabParse(key),g=p&&jnFind(p.id,p.page);
    return (g&&g.page===p.page&&!g.note.bin)?g.note:null;
  }
  /* the tab of the note up as a page, or '' */
  function jnTabCur(){
    return (jnPgNow&&pres&&pres.name===jnPgNow.page&&jnUp())
      ?jnTabKey(jnPgNow.page,jnPgNow.id):'';
  }
  function jnTabsAll(){
    var o=null;
    try{o=JSON.parse(lsGet(JN_TABS_KEY)||'null');}catch(e){o=null;}
    return (o&&typeof o==='object'&&!Array.isArray(o))?o:{};
  }
  function jnTabsOf(page){
    var ids=jnTabsAll()[page];
    return (Array.isArray(ids)?ids:[]).filter(function(id){
      return !!jnTabNote(jnTabKey(page,id));});
  }
  function jnTabsSet(page,ids){
    var o=jnTabsAll();
    if(ids.length) o[page]=ids; else delete o[page];
    lsSet(JN_TABS_KEY,JSON.stringify(o),true);
    jnTabsRedraw();
  }
  function jnTabsRedraw(){
    if(typeof shtRender==='function'){shtWas='';shtRender();}
    if(projOn()&&typeof renderPresTabs==='function') renderPresTabs();
  }
  function jnTabOpened(V){
    var bn=projOn(),key=jnTabKey(V.page,V.id),ids=jnTabsOf(V.page);
    if(bn&&jnProjPages(bn).indexOf(V.page)>=0) projTabAdd(bn,key);
    else if(ids.indexOf(V.id)<0){ids.push(V.id);jnTabsSet(V.page,ids);return;}
    /* (already a tab: lit now) */
    jnTabsRedraw();
  }
  /* a note's tab pressed: the note as a page */
  function jnTabShow(key){
    var p=jnTabParse(key);
    if(p&&jnTabCur()!==key) jnPageOpen(p.page,p.id);
  }
  /* its ×, outside a project: the tab goes, and the page with it */
  function jnTabClose(key){
    var p=jnTabParse(key); if(!p) return;
    if(jnTabCur()===key) jnPgNow.close();
    jnTabsSet(p.page,jnTabsOf(p.page).filter(function(x){return x!==p.id;}));
  }
  /* the bar's tabs for the notes page on screen, outside a project */
  function jnPageTabs(){
    if(!pres||!isNotesPage()) return [];
    var now=jnTabCur();
    return jnTabsOf(pres.name).map(function(id,i){
      var key=jnTabKey(pres.name,id);
      return {key:key,id:'',at:i,n:0,name:jnName(jnTabNote(key)),note:true,
        on:now===key};
    });
  }
  /* ---- the doors ---- */
  /* an embed begun at the caret: ![[ and, if words were highlighted, them */
  function jnEmbStart(body){
    if(!body||!body.isContentEditable) return;
    var s=getSelection();
    if(document.activeElement!==body||!s.rangeCount
       ||!body.contains(s.getRangeAt(0).startContainer)){
      try{
        body.focus();
        s=getSelection();s.selectAllChildren(body);s.collapseToEnd();
      }catch(e){}
    }
    var words=String(getSelection()||'').replace(/\s+/g,' ').trim().slice(0,120);
    document.execCommand('insertText',false,'![['+words);
  }
  /* the ribbon's Notes list (59j): in the note being written (as a page,
     or over the notes), or a new one, as Embed beside it does */
  function jnRibbonNq(){
    if(!jnUp()) return;
    function put(b){
      var ed=b.closest('.jn-ed');
      jnNqPut(b,{page:pres.name,self:ed?ed.getAttribute('data-note')||'':''});
    }
    var b=jnPgNow&&jnPgNow.ed?jnPgNow.ed.el.querySelector('.jn-ed-body'):null;
    if(!b||!b.isContentEditable) b=jnWritingBody();
    if(b){put(b);return;}
    jnPageB.takeOpen('text');
    setTimeout(function(){
      var b2=jnWritingBody();
      if(b2) put(b2);
    },40);
  }
  /* the ribbon's Embed: in the note being written, or a new one */
  function jnRibbonEmbed(){
    if(!jnUp()) return;
    var b=jnPgNow&&jnPgNow.ed?jnPgNow.ed.el.querySelector('.jn-ed-body'):null;
    if(!b||!b.isContentEditable) b=jnWritingBody();
    if(b){jnEmbStart(b);return;}
    jnPageB.takeOpen('text');
    setTimeout(function(){
      var b2=jnWritingBody();
      if(b2) jnEmbStart(b2);
    },40);
  }
  /* the notes page's keys (59c jnPageKey) while a note is a page: the
     board's single letters are not for a board that is not on screen;
     Escape, off the note's words, goes back to it */
  function jnPgOwns(e){
    if(!jnPgNow||!jnPgNow.el.isConnected) return false;
    if(e.key==='Escape'&&!e.defaultPrevented&&!jnPgNow.ed.el.contains(e.target)){
      e.preventDefault();e.stopPropagation();jnPgNow.close();}
    return true;
  }
  /* what is being written on the page, kept at once: the window is being
     left or shut (as jnFlush keeps an open note's) */
  function jnPgFlush(){
    if(jnPgNow&&jnPgNow.ed) jnPgNow.ed.commit(true);
  }
