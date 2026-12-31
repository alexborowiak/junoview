/* 59e-notes-links.js: notes linked to notes, what links to a note, and
   tags in a note's text.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Links between notes ----
     A link is text in a note that opens another note: <a data-jn="ID">,
     the note's id and nothing more (sanitizeRich keeps it, as it keeps a
     slide's sid), so a note renamed, or moved to another notes page, is
     still the one linked. A link shows its note's name as it is now,
     written in as the text is drawn (jnLinkNames), never the name the note
     had when the link was made.
       [[ in a note's text opens the list of notes to link: this notes
         page's, then the other notes pages of its project. It narrows as
         you type; Enter, Tab or a press links the one picked, and a name
         no note has is offered as a new note. [[Name]] typed whole links
         the note of that name, or makes it. Ctrl+K, the note's own Link
         button and Link to note on the ribbon start one; highlighted text
         is what the list looks for.
       A press on a link opens its note, over the one it was in, with a
         way back to that one. Paste in and Link in carry the links into a
         slide or a logbook, where Ctrl and a press (or a press while
         presenting) opens the note too; Copy link puts one on the
         clipboard, to paste into a note, a slide or a logbook. */
  function jnLinkRe(){
    return /<a\b[^>]*?\bdata-jn="([A-Za-z0-9_-]{1,40})"[^>]*>([\s\S]*?)<\/a>/g;
  }
  /* every note there is, by its id: read once in a turn of the page (what
     links say is drawn many times over) */
  var jnIdxMemo=null;
  function jnById(id){
    if(!jnIdxMemo){
      var m={};
      jnPages().forEach(function(p){
        jnNotesOf(p).forEach(function(n){if(!m[n.id]) m[n.id]={page:p,note:n};});
      });
      jnIdxMemo=m;
      setTimeout(function(){jnIdxMemo=null;},0);
    }
    return jnIdxMemo[id]||null;
  }
  /* the notes pages a link may go to from `page`: itself, then the other
     notes pages of its project -- or, for a page in no project, every
     notes page in this browser */
  function jnLinkPages(page){
    var all=jnPages(),out=[];
    function add(p){if(p&&all.indexOf(p)>=0&&out.indexOf(p)<0) out.push(p);}
    add(page);
    var bn=(page&&typeof binderHomeOf==='function'&&binderHomeOf(page))
      ||jnProjHere();
    var mine=bn?jnProjPages(bn):[];
    if(mine.length&&(!page||mine.indexOf(page)>=0)) mine.forEach(add);
    else all.forEach(add);
    return out;
  }
  /* the notes there are to link to, {page, note}: none in the bin */
  function jnLinkable(page){
    var out=[];
    jnLinkPages(page).forEach(function(p){
      jnNotesOf(p).forEach(function(n){if(!n.bin) out.push({page:p,note:n});});
    });
    return out;
  }
  /* what the list shows for what is typed: the note of that very name,
     then names that start with it, then names with every word in them,
     then notes whose words have them. With nothing typed, this page's
     notes, last edited first. `self`: the note being written. Pure but
     for the notes it reads. */
  function jnLinkFind(q,page,self){
    q=String(q||'').trim().toLowerCase();
    var ws=q.split(/\s+/).filter(Boolean),hits=[];
    jnLinkable(page).forEach(function(g,i){
      /* (a template is a starting note, not one to link to) */
      if(g.note.id===self||g.note.tpl) return;
      /* by its name or another name of it; g.as, the other name */
      var s=null;g.as='';
      [jnName(g.note)].concat(g.note.aliases||[]).forEach(function(n0,k){
        var nm=String(n0).toLowerCase(),t;
        if(!q) t=k?null:(g.page===page?1:2);
        else if(nm===q) t=0;
        else if(nm.indexOf(q)===0) t=1;
        else if(ws.every(function(w){return nm.indexOf(w)>=0;})) t=2;
        else t=null;
        if(t!==null&&(s===null||t<s)){s=t;g.as=k?String(n0):'';}
      });
      if(s===null&&q&&jnMatch(g.note,q)) s=3;
      if(s===null) return;
      hits.push({g:g,s:s,i:i});
    });
    hits.sort(function(a,b){
      return a.s-b.s||(q?0:(b.g.note.at||0)-(a.g.note.at||0))||a.i-b.i;});
    return hits.map(function(h){return h.g;});
  }
  /* the note of this name (any case) other than the note being written, or
     of this other name, g.as; never a template, as in the list above */
  function jnLinkByName(name,page,self){
    var v=String(name||'').replace(/\s+/g,' ').trim().toLowerCase(),got=null;
    if(!v) return null;
    jnLinkable(page).forEach(function(g){
      if(!got&&g.note.id!==self&&!g.note.tpl&&jnName(g.note).toLowerCase()===v){
        got=g;g.as='';}});
    if(!got) jnLinkable(page).forEach(function(g){
      if(got||g.note.id===self||g.note.tpl) return;
      (g.note.aliases||[]).forEach(function(a){
        if(!got&&a.toLowerCase()===v){got=g;g.as=a;}});
    });
    return got;
  }
  /* a note of that title, made on `page` to be linked to: its id */
  function jnLinkNew(page,title){
    title=String(title||'').replace(/\s+/g,' ').trim().slice(0,2000);
    if(!page||!title) return '';
    var n={id:jnId(),title:title,text:'',made:Date.now(),at:Date.now()};
    if(!jnPut(page,n,false,0)) return '';
    jnIdxMemo=null;
    toast('Made the note “'+title+'”',3500);
    return n.id;
  }
  /* a link to a note: o.hd, the heading it goes to (its label), o.as, the
     other name it was made with */
  function jnLinkHtml(id,name,o){
    return '<a data-jn="'+id+'"'+(o&&o.hd?' data-hd="'+o.hd+'"':'')
      +(o&&o.as?' data-as="'+jnAttrEsc(o.as)+'"':'')+'>'+esc(name)+'</a>';
  }
  function jnAttrEsc(v){
    return String(v).replace(/&/g,'&amp;').replace(/"/g,'&quot;')
      .replace(/</g,'&lt;').replace(/>/g,'&gt;');
  }
  /* ---- Links to a heading, and other names for a note ----
     [[Note#Heading]] links to a heading inside a note: after the # the [[
     list offers that note's headings, and the link opens the note as a
     page at that heading. It goes by a label on the heading (data-lbl, the
     label a logbook's heading keeps for a reference to it, made as the
     heading is first linked to), so it keeps working when the heading is
     renamed; it says "Note › Heading" as they are now.
     A note's other names (`aliases`, the line under its title): [[ and Go
     to note find it by any of them, Mentioned in looks for them too, and
     a link made with one says that name while the note has it
     (data-as). */
  /* a note's headings: [{lbl, t, st}] in order */
  function jnHeads(n){
    if(!n||n.items) return [];
    return parasFrom({k:'text'},n.text||'',n.html||'').filter(function(p){
      return /^h[123]$/.test(p.st||'');}).map(function(p){
      return {lbl:p.lbl||'',t:paraPlain(p.h).replace(/\s+/g,' ').trim(),st:p.st};});
  }
  /* what a link says now: its note's name (or the other name it was made
     with, while the note has it), and the heading it goes to; null for a
     note not found. `tag`: the link's opening tag, or its element */
  function jnLinkWords(id,tag){
    var g=jnById(id);
    if(!g) return null;
    var hd='',as='';
    if(tag&&tag.getAttribute){hd=tag.getAttribute('data-hd')||'';
      as=tag.getAttribute('data-as')||'';}
    else if(tag){
      var a=/\bdata-hd="([^"]*)"/.exec(tag),b=/\bdata-as="([^"]*)"/.exec(tag);
      hd=a?a[1]:'';as=b?jnUnesc(b[1]):'';
    }
    var nm=jnName(g.note);
    if(as&&(g.note.aliases||[]).some(function(x){
      return x.toLowerCase()===as.toLowerCase();})) nm=as;
    if(hd){
      var h=jnHeads(g.note).filter(function(x){return x.lbl===hd;})[0];
      if(h&&h.t) nm+=' \u203a '+h.t;
    }
    return nm;
  }
  /* a heading of note `id` given a label, if it has none, so a link can go
     to it (the kth of its headings); the label. In a note being written
     the label goes on its line there too, which keeps it. */
  function jnHeadLabel(page,id,k){
    var g=jnFind(id,page);
    if(!g||g.note.items) return '';
    var ps=parasFrom({k:'text'},g.note.text||'',g.note.html||''),i=-1,n=-1;
    ps.forEach(function(p,x){if(/^h[123]$/.test(p.st||'')&&++n===k) i=x;});
    if(i<0) return '';
    if(ps[i].lbl) return ps[i].lbl;
    var have={},lbl;
    ps.forEach(function(p){if(p.lbl) have[p.lbl]=1;});
    do{lbl='jn-'+Math.random().toString(36).slice(2,8);}while(have[lbl]);
    ps[i].lbl=lbl;
    $$('.jn-ed[data-note="'+id+'"] .jn-ed-body').forEach(function(b){
      var hs=$$('[data-st="h1"],[data-st="h2"],[data-st="h3"]',b);
      if(hs[k]&&!hs[k].getAttribute('data-lbl')) hs[k].setAttribute('data-lbl',lbl);
    });
    jnDo(g.page,[{k:'set',ids:[id],f:{html:parasHtml(ps)}}],true);
    return lbl;
  }
  /* the words of each link: the name its note has now (jnBodyParas) */
  function jnLinkNames(ps){
    (ps||[]).forEach(function(p){
      if(!p.h||p.h.indexOf('data-jn=')<0) return;
      p.h=p.h.replace(jnLinkRe(),function(m,id){
        var tag=m.slice(0,m.indexOf('>')+1),w=jnLinkWords(id,tag);
        if(w==null) return m;
        return tag+esc(w)+'</a>';
      });
    });
    return ps;
  }
  /* ---- A rename reaches the text as kept ----
     A link is drawn saying its note's name now (above), but the text a
     note keeps (`text`, what search reads, a link's own text in `html`,
     and a checklist item's `t` and `h`) would say the name the note had
     when the link was made, until the note was written in again. After any
     change to the notes (jnChanged), a note whose links say an old name has
     them say the new one, and its text with them: by an op, so a closed
     page and another window's are changed too, with no undo step of its
     own and no new Edited time. Notes being written have their links' text
     changed where they are. */
  /* the words of a link as they read: its markup's, as words. Pure. */
  function jnUnesc(h){
    return String(h||'').replace(/<[^>]*>/g,'').replace(/&nbsp;|\u00a0/g,' ')
      .replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/&quot;/g,'"')
      .replace(/&#39;/g,"'").replace(/&amp;/g,'&');
  }
  /* markup whose links say the names nameOf(id) gives (null: a note not
     found, its link left as it is). The same markup when every link
     already does -- in any case: a naming made a link (Mentioned in's
     Link) keeps the words as they were written, "argo floats", which
     search reads as it reads "Argo floats". Pure. */
  function jnNamesIn(h,nameOf,escf){
    return String(h||'').replace(jnLinkRe(),function(m,id,inner){
      var tag=m.slice(0,m.indexOf('>')+1),nm=nameOf(id,tag);
      if(nm==null||jnUnesc(inner).toLowerCase()===nm.toLowerCase()) return m;
      return tag+escf(nm)+'</a>';
    });
  }
  /* also the heading it goes to and the other name it was made with */
  function jnNameNow(id,tag){
    return jnLinkWords(id,tag);
  }
  /* the fields of a note whose links say an old name, with the new
     names; null when none does */
  function jnNamesFixed(n){
    if(!n) return null;
    if(n.items){
      var any=false,items=n.items.map(function(i){
        if(!i.h) return i;
        var h=jnNamesIn(i.h,jnNameNow,esc);
        if(h===i.h) return i;
        any=true;
        var c=deep(i);c.h=h;c.t=jnUnesc(h).replace(/[\r\n]/g,' ');
        return c;
      });
      return any?{items:items}:null;
    }
    var h0=String(n.html||'');
    if(h0.indexOf('data-jn=')<0) return null;
    var h2=jnNamesIn(h0,jnNameNow,esc);
    if(h2===h0) return null;
    return {html:h2,text:parasText(parasFrom({k:'text'},n.text||'',h2))};
  }
  /* the links of words being written, saying their notes' names now:
     true when one did not */
  function jnLinkTextsNow(el){
    var any=false;
    $$('a[data-jn]',el).forEach(function(a){
      if(a.closest('.jn-emb')) return;   /* (an embed is drawn again whole) */
      /* a heading of a note being written, its label not kept yet */
      var hd=a.getAttribute('data-hd'),g=hd?jnById(a.getAttribute('data-jn')):null;
      if(g&&!jnHeads(g.note).some(function(x){return x.lbl===hd;})) return;
      var nm=jnNameNow(a.getAttribute('data-jn'),a);
      if(nm==null||a.textContent===nm) return;
      a.textContent=nm;any=true;
    });
    return any;
  }
  var jnNamesT=0;
  function jnNamesSoon(){
    clearTimeout(jnNamesT);
    jnNamesT=setTimeout(jnNamesFollow,120);
  }
  function jnNamesFollow(){
    $$('.jn-ed').forEach(function(r){if(r.__jnRelink) r.__jnRelink();});
    jnPages().forEach(function(p){
      if(jnRo(p)) return;            /* (read only in its project: left) */
      var ops=[];
      jnNotesOf(p).forEach(function(n){
        var f=jnNamesFixed(n);
        if(f) ops.push({k:'set',ids:[n.id],f:f});
      });
      if(ops.length) jnDo(p,ops,true);
    });
  }
  /* An item's text has no formatting of its own: what a drop, or anything
     but typing, put in with formatting is made plain text where it stands,
     its links kept. True when something was. */
  function jnItemPlain(el){
    var any=false;
    (function walk(n){
      for(var c=n.firstChild,nx;c;c=nx){
        nx=c.nextSibling;
        if(c.nodeType===3) continue;
        if(c.nodeType===1&&((c.tagName==='A'&&jnIdOk(c.getAttribute('data-jn')))
          ||c.tagName==='BR')) continue;
        any=true;
        if(c.nodeType===1){
          walk(c);
          if(/^(DIV|P|LI|H[1-6]|BLOCKQUOTE|PRE|TR|TD|TH)$/.test(c.tagName)
             &&c.previousSibling&&c.firstChild)
            n.insertBefore(document.createTextNode(' '),c);
          while(c.firstChild) n.insertBefore(c.firstChild,c);
        }
        n.removeChild(c);
      }
    })(el);
    return any;
  }
  /* Text dropped on text being written (a note's, or an item's) goes in
     where it falls, as a paste does: `put(t, h)` with the caret there, the
     drop's text and markup. The page's own drop, which takes dropped
     files, would otherwise stop every drop. Text dragged within the same
     text is the browser's to move. The wiring is every box's (20
     wordsDropWire). */
  function jnDropWords(el,put){
    wordsDropWire(el,put,{at:function(r){
      /* (never inside a link or an embed: after it) */
      var n=r.startContainer,in1=n.nodeType===1?n:n.parentNode,
        one=in1&&in1.closest&&in1.closest('a[data-jn],.jn-emb,.jn-math');
      if(one&&el.contains(one)){r.setStartAfter(one);r.collapse(true);}
      return r;
    }});
  }
  /* what is dropped on an item: its words, and its links to notes */
  function jnItemDrop(t,h){
    var w=null;
    if(h&&h.indexOf('data-jn')>=0){
      var tp=document.createElement('template');
      tp.innerHTML=sanitizeRich(h).html;
      w=jnItemFrom(tp.content);
    }
    if(w&&w.h) document.execCommand('insertHTML',false,w.h);
    else document.execCommand('insertText',false,
      String(w?w.t:t).replace(/\s*[\r\n]+\s*/g,' '));
  }
  /* the markup a note's links to notes are in: its text's, or its
     checklist items', a line each */
  function jnLinkHtmlOf(n){
    if(!n) return '';
    if(n.items) return n.items.map(function(i){return i.h||'';}).join('\n');
    return String(n.html||'');
  }
  /* the names of the notes a note links to, as they are now: a linked
     box follows a renamed note its note links to (jnSig) */
  function jnLinkSay(n){
    var h=jnLinkHtmlOf(n),out=[],m,re=jnLinkRe();
    if(h.indexOf('data-jn=')<0) return '';
    while((m=re.exec(h))){
      /* the heading it goes to and the name it says, as now */
      var w=jnLinkWords(m[1],m[0].slice(0,m[0].indexOf('>')+1));
      out.push(w==null?'':w);
    }
    return out.join('|');
  }
  /* the ids a note links to, each once, in the order they come */
  function jnLinksOf(n){
    var h=jnLinkHtmlOf(n),out=[],m,re=jnLinkRe();
    if(h.indexOf('data-jn=')<0) return out;
    while((m=re.exec(h))) if(out.indexOf(m[1])<0) out.push(m[1]);
    return out;
  }
  /* ---- A checklist item's text, with its links ----
     An item is written in place, its links one unit in it as in a note's
     text. These read and write it: {t, h}, its text and (when it holds a
     link) its text with the links (59 jnItemH). */
  /* an item's words as they are drawn: each link saying its note's name now */
  function jnItemMarkup(it){
    if(!it||!it.h) return esc((it&&it.t)||'');
    return jnLinkNames([{h:it.h}])[0].h;
  }
  /* the words of an element where an item is written, or of a piece of
     one: {t, h} */
  function jnItemFrom(el){
    var t='',h='',any=false;
    function flat(v){return String(v||'').replace(/[\r\n\u00a0]/g,' ');}
    (function walk(n){
      for(var c=n.firstChild;c;c=c.nextSibling){
        if(c.nodeType===3){var v=flat(c.nodeValue);t+=v;h+=esc(v);}
        else if(c.nodeType===1){
          var id=c.getAttribute('data-jn');
          if(c.tagName==='A'&&jnIdOk(id)){
            var w=flat(c.textContent);t+=w;
            /* the heading it goes to, the other name it says */
            h+=jnLinkHtml(id,w,{hd:c.getAttribute('data-hd')||'',
              as:c.getAttribute('data-as')||''});any=true;
          } else if(c.tagName==='BR'){t+=' ';h+=' ';}
          else walk(c);
        }
      }
    })(el);
    return {t:t,h:any?h:''};
  }
  /* an item's words either side of the caret (or what is highlighted):
     {a, z}, each {t, h} */
  function jnItemSplit(el){
    var s=getSelection(),r=s&&s.rangeCount?s.getRangeAt(0):null;
    if(!r||!el.contains(r.startContainer)||!el.contains(r.endContainer))
      return {a:jnItemFrom(el),z:{t:'',h:''}};
    var a=document.createRange(),z=document.createRange();
    a.selectNodeContents(el);a.setEnd(r.startContainer,r.startOffset);
    z.selectNodeContents(el);z.setStart(r.endContainer,r.endOffset);
    var da=document.createElement('div'),dz=document.createElement('div');
    da.appendChild(a.cloneContents());dz.appendChild(z.cloneContents());
    return {a:jnItemFrom(da),z:jnItemFrom(dz)};
  }
  function jnItemJoin(x,y){
    var h=(x.h||esc(x.t))+(y.h||esc(y.t));
    return {t:x.t+y.t,h:x.h||y.h?h:''};
  }
  /* where the caret is in an element's words (a link counts its name) */
  function jnCaretAt(el){
    var s=getSelection();
    if(!s||!s.rangeCount||!el.contains(s.getRangeAt(0).startContainer)) return -1;
    var r=s.getRangeAt(0),pre=document.createRange();
    pre.selectNodeContents(el);pre.setEnd(r.startContainer,r.startOffset);
    return pre.toString().length;
  }
  /* the caret put at such a place: before a link, or after it, never in */
  function jnCaretSet(el,n){
    var w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT),x,left=Math.max(0,n),
      r=document.createRange(),done=false;
    while(!done&&(x=w.nextNode())){
      var len=x.nodeValue.length,
        a=x.parentNode.closest&&x.parentNode.closest('a[data-jn]');
      if(a&&el.contains(a)){
        if(!left){r.setStartBefore(a);done=true;}
        else if(left<len){r.setStartAfter(a);done=true;}
        else left-=len;
      } else if(left<=len){r.setStart(x,left);done=true;}
      else left-=len;
    }
    if(!done){r.selectNodeContents(el);r.collapse(false);} else r.collapse(true);
    var s=getSelection();s.removeAllRanges();s.addRange(r);
  }
  /* the caret on the first line of an element (up) or its last */
  function jnCaretEdge(el,up){
    var s=getSelection();
    if(!s||!s.rangeCount) return true;
    var c=s.getRangeAt(0).getClientRects()[0],b=el.getBoundingClientRect();
    if(!c) return true;
    var lh=parseFloat(getComputedStyle(el).lineHeight)||20;
    return up?c.top-b.top<lh*.8:b.bottom-c.bottom<lh*.8;
  }
  /* ---- a link, drawn ---- */
  /* links in a note as it is drawn: each says what it opens, and one
     whose note is gone says so. `edit`: the words being written, where a
     link is one thing, deleted whole. `from`: the note they are in. */
  function jnNlDress(el,edit,from){
    $$('a[data-jn]',el).forEach(function(a){
      var id=a.getAttribute('data-jn'),g=jnById(id),gone=!g||!!g.note.bin;
      a.classList.add('jn-nl');
      a.classList.toggle('jn-nl-gone',gone);
      if(edit) a.setAttribute('contenteditable','false');
      else {a.tabIndex=0;a.setAttribute('role','link');}
      var hd=a.getAttribute('data-hd')||'',
        ht=hd&&g?jnHeads(g.note).filter(function(x){return x.lbl===hd;})[0]:null;
      a.title=!g?'The note this linked to has been deleted'
        :g.note.bin?'“'+jnName(g.note)+'” is in the bin'
        :ht?'Open the note “'+jnName(g.note)+'” at its heading “'+ht.t+'”'
        :'Open the note “'+jnName(g.note)+'”';
      if(a.__jnOn) return;
      a.__jnOn=1;
      function go(e){
        e.preventDefault();e.stopPropagation();
        jnFollowNote(id,typeof from==='function'?from():from,
          a.getAttribute('data-hd')||'');
      }
      a.addEventListener('click',go);
      a.addEventListener('keydown',function(e){if(e.key==='Enter') go(e);});
    });
  }
  /* A link followed: its note opened. `from`: {page, id}, the note the link
     was in, which Back goes to. `hd`: the label of the heading it goes to,
     opening the note as a page at that heading (a heading no longer there:
     the note). */
  function jnFollowNote(id,from,hd){
    /* in a project's show it is read, and not opened to write in (57z2) */
    if(typeof pjShowNote==='function'&&pjShowNote(id)) return true;
    var g=jnFind(id,from&&from.page);
    /* The way back: the note the link was in, and the way back to it before
       that. A step says whether the note was open as a page (`pg`), so Back
       opens it as it was. Without it a heading link from an open note would
       shut the note and open the page view with no way back. */
    var trail=[],was=jnOpenNow&&jnOpenNow.el&&jnOpenNow.el.__jnAt,
      inOpen=!!(from&&was&&was.id===from.id),
      pv=!inOpen&&from&&jnPgNow&&jnPgNow.id===from.id?jnPgNow:null;
    if(from&&from.id&&from.id!==id)
      trail=(inOpen?(jnOpenNow.el.__jnTrail||[]):pv?(pv.trail||[]):[])
        .concat([{page:from.page,id:from.id,pg:pv?1:0}]);
    if(g&&!g.note.bin&&hd&&jnHeads(g.note).some(function(x){return x.lbl===hd;})){
      /* (a heading of the note it is in: gone to where the note is) */
      if(from&&from.id===id&&(inOpen?jnHeadIn(jnOpenNow.el,hd)
         :pv&&pv.goHead(hd))) return true;
      if(jnOpenNow) jnOpenNow.close();
      jnPageOpen(g.page,id,hd,trail);
      return true;
    }
    if(!g){toast('The note this linked to has been deleted',5000);return true;}
    if(g.note.bin){
      toastActs('“'+jnName(g.note)+'” is in the bin of “'+jnPageName(g.page)+'”',
        [['Restore the note',function(){
          jnSet([{page:g.page,id:id}],{bin:null});}]],8000);
      return true;
    }
    jnOpenFrom(g.page,id,trail);
    return true;
  }
  /* A heading of the note open over the board, gone to there (as the page
     view's goHead does): true when it was. */
  function jnHeadIn(root,lbl){
    var body=root&&root.querySelector('.jn-ed-body'),
      h=body?$$('[data-lbl]',body).filter(function(x){
        return x.getAttribute('data-lbl')===lbl
          &&/^h[1-3]$/.test(x.getAttribute('data-st')||'');})[0]:null;
    if(!h) return false;
    try{h.scrollIntoView({block:'nearest'});}catch(e){}
    var r=document.createRange();r.selectNodeContents(h);r.collapse(true);
    var s=getSelection();s.removeAllRanges();s.addRange(r);
    try{body.focus({preventScroll:true});}catch(e){}
    h.classList.add('jn-hd-lit');
    setTimeout(function(){h.classList.remove('jn-hd-lit');},1600);
    return true;
  }
  /* Back, to the last step of `trail`: the note as it was open, over the
     board or as a page */
  function jnBackTo(trail){
    var prev=trail[trail.length-1];
    if(!prev) return;
    if(prev.pg) jnPageOpen(prev.page,prev.id,'',trail.slice(0,-1));
    else jnOpenFrom(prev.page,prev.id,trail.slice(0,-1));
  }
  /* a note opened from a link in another: Back opens that one again */
  function jnOpenFrom(page,id,trail){
    var me=jnOpen(page,id);
    if(!me||!me.el) return me;
    me.el.__jnAt={page:page,id:id};
    me.el.__jnTrail=trail||[];
    var prev=(trail||[]).length?trail[trail.length-1]:null,
      f=prev?jnFind(prev.id,prev.page):null;
    var ed=me.el.querySelector('.jn-ed'),g=jnFind(id,page);
    if(!ed) return me;
    /* over the note: Back; under it, in the row of what is done with the
       whole note, Open as page */
    var top=jnEl('div','jn-ed-top');
    if(f){
      var bar=jnEl('span','jn-ed-back');
      bar.appendChild(jnBtn(bic('return'),'Back to “'+jnName(f.note)+'”',
        '',function(){
          jnBackTo(trail);}));
      top.appendChild(bar);
    }
    if(g&&!g.note.items&&me.ed&&me.ed.addAct)
      me.ed.addAct(jnBtn(bic('expand'),'Open as page','Open this note on its own page',function(){
          jnPageOpen(page,id);},'jn-ed-pgbtn'));
    if(top.firstChild) ed.insertBefore(top,ed.firstChild);
    return me;
  }
  /* ---- the [[ list, in the text of a note being written ----------------
     o: root (the editor), page(), self() (the note's id), ro(), from()
     (the note, once it is kept: what Back goes to), item (the text of a
     checklist item, which holds links but no embeds: ![[ there is a
     link) */
  function jnEdLinks(body,o){
    var box=null,rows=[],on=0,at=null,fresh=null;
    function from(){return o.from();}
    /* embeds as boxes; a page's blocks and maths (59f2) */
    if(!o.item) jnEmbDress(body,from,true);
    /* notes lists as boxes (59j) */
    if(!o.item) jnNqDress(body,{page:o.page(),self:o.self()},true);
    if(o.layout==='page') jnEdPage(body,o);
    jnNlDress(body,true,from);
    setTimeout(jnTagPaint,0);
    /* the [[ before the caret, and what is typed after it (in code, only
       a link that was asked for) */
    function typed(){
      var s=getSelection();
      if(!s||!s.rangeCount||!s.isCollapsed) return null;
      var r=s.getRangeAt(0),n=r.startContainer;
      if(n.nodeType!==3||!body.contains(n)) return null;
      if(jnInCode(n)&&jnLinkAsked!==body) return null;
      var t=n.nodeValue.slice(0,r.startOffset);
      var m=/\[\[([^\[\]\n]{0,120})$/.exec(t);
      /* ![[ is an embed (59f2); in an item, a link, the ! with it */
      var bang=m&&m.index&&t.charAt(m.index-1)==='!';
      if(m) return {kind:bang&&!o.item?'embed':'link',node:n,
        from:bang&&o.item?m.index-1:m.index,to:r.startOffset,q:m[1]};
      /* # and the first letters of a tag */
      var k=/(^|[^\p{L}\p{N}_&#/\\])#([\p{L}_][\p{L}\p{N}_/-]{0,60})?$/u.exec(t);
      if(k) return {kind:'tag',node:n,from:k.index+k[1].length,
        to:r.startOffset,q:k[2]||''};
      return null;
    }
    function shut(){
      if(box){box.remove();box=null;}
      at=null;rows=[];
      if(jnLinkAsked===body) jnLinkAsked=null;
    }
    function mark(){
      if(!box) return;
      $$('.jn-ac-row',box).forEach(function(b,i){
        b.classList.toggle('on',i===on);
        b.setAttribute('aria-selected',String(i===on));
        if(i===on) try{b.scrollIntoView({block:'nearest'});}catch(e){}
      });
    }
    function draw(){
      at=typed();
      if(!at||o.ro()){shut();return;}
      var page=o.page(),q=at.q.replace(/\s+/g,' ').trim();
      if(at.kind==='tag'){tagRows(page,at.q);return;}
      /* Note#Heading, a heading of the note (#Heading: this one's) */
      if(at.kind==='link'&&q.indexOf('#')>=0){
        headRows(page,q.slice(0,q.indexOf('#')).trim(),
          q.slice(q.indexOf('#')+1).trim());
        return;
      }
      var hits=jnLinkFind(q,page,o.self());
      var exact=!!q&&hits.some(function(g){
        return [jnName(g.note)].concat(g.note.aliases||[]).some(function(x){
          return x.toLowerCase()===q.toLowerCase();});});
      rows=hits.slice(0,40).map(function(g){return {g:g};});
      if(q&&!exact&&page&&!jnRo(page)) rows.push({make:q});
      if(!box){
        box=jnEl('div','jn-ac');
        box.setAttribute('role','listbox');
        box.setAttribute('aria-label','Notes to link to');
        box.addEventListener('mousedown',function(e){e.preventDefault();});
        box.addEventListener('click',function(e){e.stopPropagation();});
        o.root.appendChild(box);
      }
      on=Math.max(0,Math.min(on,rows.length-1));
      box.innerHTML='';
      box.appendChild(jnEl('div','jn-ac-h',(at.kind==='embed'?
        'Show a note in this note':'Link to a note')+(q?'':': type its name')));
      if(!rows.length) box.appendChild(jnEl('div','jn-ac-none',
        q?'No note has that name':'No other notes yet'));
      rows.forEach(function(r,i){
        var b=jnEl('button','jn-ac-row'+(r.make?' jn-ac-make':''));
        b.type='button';b.setAttribute('role','option');
        if(r.make){
          b.innerHTML=bic('plus');
          b.appendChild(jnEl('span','jn-ac-t','Make the note “'+r.make+'”'));
        } else {
          var n=r.g.note;
          b.innerHTML=bic(n.items?'checklist':'notes');
          b.dataset.id=n.id;
          var w=jnEl('span','jn-ac-w');
          /* found by another name: that name, and the note's */
          w.appendChild(jnEl('span','jn-ac-t',r.g.as||jnName(n)));
          var lines=jnWords(n).split('\n').filter(function(l){return l.trim();});
          var sub=r.g.as?'Another name for “'+jnName(n)+'”'
            :(String(n.title||'').trim()?lines[0]:lines[1])||'';
          if(sub) w.appendChild(jnEl('span','jn-ac-s',sub.trim().slice(0,100)));
          b.appendChild(w);
          if(r.g.page!==page) b.appendChild(jnEl('span','jn-ac-p',
            jnPageName(r.g.page)));
        }
        b.addEventListener('click',function(e){e.stopPropagation();pick(i);});
        b.addEventListener('mousemove',function(){if(on!==i){on=i;mark();}});
        box.appendChild(b);
      });
      mark();
      place();
    }
    /* the labels a tag can be, narrowed as it is typed */
    function tagRows(page,q){
      rows=jnTagChoices(page,q).map(function(l){return {tag:l};});
      if(!rows.length){shut();return;}
      if(!box){
        box=jnEl('div','jn-ac');
        box.setAttribute('role','listbox');
        box.addEventListener('mousedown',function(e){e.preventDefault();});
        box.addEventListener('click',function(e){e.stopPropagation();});
        o.root.appendChild(box);
      }
      box.setAttribute('aria-label','Tags');
      on=Math.max(0,Math.min(on,rows.length-1));
      box.innerHTML='';
      box.appendChild(jnEl('div','jn-ac-h','Tags'));
      rows.forEach(function(r,i){
        var b=jnEl('button','jn-ac-row');
        b.type='button';b.setAttribute('role','option');
        b.innerHTML=bic('tag');
        b.appendChild(jnEl('span','jn-ac-t','#'+r.tag.l));
        b.appendChild(jnEl('span','jn-ac-p',r.tag.n+' note'+(r.tag.n===1?'':'s')));
        b.addEventListener('click',function(e){e.stopPropagation();pick(i);});
        b.addEventListener('mousemove',function(){if(on!==i){on=i;mark();}});
        box.appendChild(b);
      });
      mark();
      place();
    }
    function place(){
      if(!box||!at) return;
      var r=document.createRange();
      r.setStart(at.node,at.from);r.collapse(true);
      var rc=r.getClientRects()[0]||r.getBoundingClientRect();
      if(!rc||(!rc.top&&!rc.left)) rc=body.getBoundingClientRect();
      var w=Math.min(360,innerWidth-16);
      box.style.width=w+'px';
      var x=Math.max(8,Math.min(rc.left,innerWidth-w-8));
      var h=box.offsetHeight,below=innerHeight-rc.bottom-8;
      var y=(h>below&&rc.top-8>below)?Math.max(8,rc.top-h-4):rc.bottom+4;
      box.style.left=Math.round(x)+'px';box.style.top=Math.round(y)+'px';
    }
    function pick(i){
      var r=rows[i],c=typed();
      if(!r||!c){shut();return;}
      if(r.tag){
        /* the tag typed so far, whole, and a space after it */
        shut();
        var rg=document.createRange();
        rg.setStart(c.node,c.from);rg.setEnd(c.node,c.to);
        var sl=getSelection();sl.removeAllRanges();sl.addRange(rg);
        document.execCommand('insertText',false,'#'+r.tag.l+' ');
        return;
      }
      var id,name,lo=null;
      if(r.make){
        id=jnLinkNew(o.page(),r.make);name=r.make;
        if(!id){shut();return;}
      } else if(r.hd){
        /* a heading, given its label as it is linked to */
        id=r.id;
        var lbl=headLabel(r.id,r.hd.k);
        name=lbl?(r.name?r.name+' \u203a ':'')+r.hd.t:(r.name||r.hd.t);
        lo={hd:lbl,as:r.as};
      } else {
        id=r.g.note.id;name=r.g.as||jnName(r.g.note);
        if(r.g.as) lo={as:r.g.as};
      }
      shut();
      if(c.kind==='embed'){
        jnEdStep(body,function(){jnEmbPut(body,c,id,from);});return;}
      fresh=jnEdStep(body,function(){return jnLinkPut(body,c,id,name,from,lo);});
    }
    /* the note a Note# is of (none typed: the note being written): {id,
       name, as, heads} */
    function headNote(nm,page){
      if(!nm){
        if(o.item) return null;
        var hs=$$('[data-st="h1"],[data-st="h2"],[data-st="h3"]',body),
          me=jnById(o.self());
        return {id:o.self(),name:me?jnName(me.note):'',as:'',self:1,
          heads:hs.map(function(h){
          return {lbl:h.getAttribute('data-lbl')||'',
            t:h.textContent.replace(/\s+/g,' ').trim(),
            st:h.getAttribute('data-st')};})};
      }
      var g=jnLinkByName(nm,page,o.self())||jnLinkFind(nm,page,o.self())[0];
      if(!g) return null;
      return {id:g.note.id,name:g.as||jnName(g.note),as:g.as||'',
        heads:jnHeads(g.note),page:g.page};
    }
    /* the label of heading k of note `id`: this note's on its line here */
    function headLabel(id,k){
      if(id!==o.self()) return jnHeadLabel(jnFind(id,o.page())?
        jnFind(id,o.page()).page:o.page(),id,k);
      var hs=$$('[data-st="h1"],[data-st="h2"],[data-st="h3"]',body),h=hs[k];
      if(!h) return '';
      var lbl=h.getAttribute('data-lbl')||'';
      if(!/^[A-Za-z0-9:._\/+-]{1,64}$/.test(lbl)){
        lbl='jn-'+Math.random().toString(36).slice(2,8);
        h.setAttribute('data-lbl',lbl);
      }
      return lbl;
    }
    function headRows(page,nm,hq){
      var t=headNote(nm,page),ws=hq.toLowerCase().split(/\s+/).filter(Boolean);
      rows=[];
      if(t) t.heads.forEach(function(h,k){
        var v=h.t.toLowerCase();
        if(ws.every(function(w){return v.indexOf(w)>=0;}))
          rows.push({hd:{k:k,t:h.t,st:h.st},id:t.id,name:t.name,as:t.as,
            self:t.self});
      });
      if(!box){
        box=jnEl('div','jn-ac');
        box.setAttribute('role','listbox');
        box.addEventListener('mousedown',function(e){e.preventDefault();});
        box.addEventListener('click',function(e){e.stopPropagation();});
        o.root.appendChild(box);
      }
      box.setAttribute('aria-label','Headings to link to');
      on=Math.max(0,Math.min(on,rows.length-1));
      box.innerHTML='';
      var who=!t?'':t.self?'this note':'“'+t.name+'”';
      box.appendChild(jnEl('div','jn-ac-h',t?'Link to a heading in '+who
        :'Link to a heading: no note has that name'));
      if(t&&!rows.length) box.appendChild(jnEl('div','jn-ac-none',
        t.heads.length?'No heading in '+who+' has those words'
          :who.charAt(0).toUpperCase()+who.slice(1)+' has no headings: H1, H2 '
          +'and H3 make headings'));
      rows.forEach(function(r,i){
        var b=jnEl('button','jn-ac-row jn-ac-hd');
        b.type='button';b.setAttribute('role','option');
        b.innerHTML=bic('outline');
        var w=jnEl('span','jn-ac-w');
        w.appendChild(jnEl('span','jn-ac-t',r.hd.t||'Heading'));
        w.appendChild(jnEl('span','jn-ac-s','Heading '+r.hd.st.slice(1)));
        b.appendChild(w);
        b.addEventListener('click',function(e){e.stopPropagation();pick(i);});
        b.addEventListener('mousemove',function(){if(on!==i){on=i;mark();}});
        box.appendChild(b);
      });
      mark();
      place();
    }
    /* [[Name]] typed whole: the note of that name linked, or made */
    function closed(){
      var s=getSelection();
      if(!s||!s.rangeCount||!s.isCollapsed) return false;
      var r=s.getRangeAt(0),n=r.startContainer;
      if(n.nodeType!==3||!body.contains(n)) return false;
      if(jnInCode(n)&&jnLinkAsked!==body) return false;
      var m=/\[\[([^\[\]\n]{1,200})\]\]$/.exec(n.nodeValue.slice(0,r.startOffset));
      if(!m) return false;
      var page=o.page(),q=m[1],hq='',lo=null,hx=q.indexOf('#');
      var bang=m.index&&n.nodeValue.charAt(m.index-1)==='!';
      /* [[Note#Heading]] (an embed is of the whole note) */
      if(hx>=0&&!(bang&&!o.item)){hq=q.slice(hx+1).replace(/\s+/g,' ').trim();
        q=q.slice(0,hx);}
      q=q.replace(/\s+/g,' ').trim();
      var t=hx>=0?headNote(q,page):null,g=null,id='',name='';
      if(t){
        id=t.id;name=t.name;
        var hl=hq.toLowerCase(),k=-1;
        t.heads.forEach(function(h,x){if(k<0&&h.t.toLowerCase()===hl) k=x;});
        if(k<0) t.heads.forEach(function(h,x){
          if(k<0&&hl&&h.t.toLowerCase().indexOf(hl)===0) k=x;});
        var lbl=k>=0?headLabel(id,k):'';
        if(lbl){lo={hd:lbl,as:t.as};name=(name?name+' \u203a ':'')+t.heads[k].t;}
        else if(t.as) lo={as:t.as};
        if(t.self&&!lbl) return false;
      } else if(!(hx>=0&&!q)){
        g=jnLinkByName(q,page,o.self());
        id=g?g.note.id:'';name=g?(g.as||jnName(g.note)):q;
        if(g&&g.as) lo={as:g.as};
      }
      if(!id){
        if(!page||jnRo(page)||!name) return false;
        id=jnLinkNew(page,name);
        if(!id) return false;
      }
      if(bang&&!o.item){
        jnEdStep(body,function(){
          jnEmbPut(body,{node:n,from:m.index,to:r.startOffset},id,from);});
        return true;
      }
      fresh=jnEdStep(body,function(){
        return jnLinkPut(body,{node:n,from:bang?m.index-1:m.index,
          to:r.startOffset},id,name,from,lo);});
      return true;
    }
    body.addEventListener('keydown',function(e){
      if((e.ctrlKey||e.metaKey)&&!e.altKey&&!e.shiftKey
         &&(e.key==='k'||e.key==='K')){
        e.preventDefault();e.stopPropagation();
        if(!o.ro()) jnLinkStart(body);
        return;
      }
      /* the space a link is put in with is the space typed after it */
      if(e.key===' '&&!box&&jnAfterLink()){e.preventDefault();return;}
      if(!box) return;
      var k=e.key;
      if(k==='ArrowDown'||k==='ArrowUp'){
        e.preventDefault();
        if(rows.length) on=(on+(k==='ArrowDown'?1:-1)+rows.length)%rows.length;
        mark();
      } else if((k==='Enter'||k==='Tab')&&rows.length&&!e.shiftKey){
        e.preventDefault();e.stopPropagation();pick(on);
      } else if(k==='Escape'){
        /* the list's, not the note's: the note stays open */
        e.preventDefault();
        var asked=jnLinkAsked===body;
        shut();
        if(asked) jnLinkUnstart(body);
      }
    });
    /* a link copied (Copy link) pasted into the words: the link, at the
       caret, before the note's own paste makes it a line of its own */
    body.addEventListener('paste',function(e){
      var cd=e.clipboardData,h='';
      if(!cd||o.ro()) return;
      try{h=cd.getData('text/html')||'';}catch(x){}
      if(h.indexOf('data-jn')<0) return;
      var t=document.createElement('template');
      t.innerHTML=sanitizeRich(h).html;
      var as=$$('a[data-jn]',t.content);
      if(as.length!==1||t.content.textContent.trim()!==as[0].textContent.trim())
        return;
      e.preventDefault();e.stopImmediatePropagation();
      var id=as[0].getAttribute('data-jn'),g=jnById(id);
      document.execCommand('insertHTML',false,jnLinkHtml(id,
        g?jnName(g.note):as[0].textContent.trim())+'\u00a0');
    },true);
    body.addEventListener('input',function(e){
      fresh=null;
      if(!o.item) jnEmbDress(body,from,true);
      if(!o.item) jnNqDress(body,{page:o.page(),self:o.self()},true);
      jnNlDress(body,true,from);
      jnTagPaint();
      /* Ctrl+Z that brings back the [[Name]] a link or an embed was made
         from leaves it as text; making it again would leave nothing to
         undo */
      var hist=/^history/.test((e&&e.inputType)||'');
      /* An embed that Ctrl+Y (or Ctrl+Z) brings back is the box it was; its
         note may have changed while it was out of the text. */
      if(hist&&!o.item&&typeof jnEmbRefresh==='function') jnEmbRefresh();
      if(!hist&&closed()){shut();return;}
      draw();
    });
    /* the caret just after the space a link was put in with, nothing
       typed since */
    function jnAfterLink(){
      var s=getSelection();
      if(!s||!s.rangeCount||!s.isCollapsed) return false;
      var r=s.getRangeAt(0),n=r.startContainer;
      return n.nodeType===3&&body.contains(n)&&r.startOffset===1
        &&n.nodeValue.charAt(0)==='\u00a0'&&!!n.previousSibling
        &&n.previousSibling.nodeType===1
        &&n.previousSibling===fresh;
    }
    function again(){if(box||typed()) draw();}
    body.addEventListener('keyup',function(e){
      if(/^(Arrow\w+|Home|End|PageUp|PageDown)$/.test(e.key)){
        fresh=null;again();}});
    body.addEventListener('mouseup',function(){
      fresh=null;setTimeout(again,0);});
    body.addEventListener('blur',function(){setTimeout(function(){
      if(document.activeElement!==body) shut();},150);});
  }
  /* the [[ typed (and the words after it) swapped for a link to the note:
     the link */
  /* What is put in for what was typed is one step of the text's undo. In a
     note's text, the deck's editor (20 editableText) has its own Ctrl+Z; a
     link, an embed or a notes list made of what was typed is a step of it,
     as AutoCorrect is, so the first Ctrl+Z gives back the [[ and the name
     as typed. Elsewhere (a checklist item) the browser's own undo has
     it. */
  function jnEdStep(body,fn){
    if(!body||!body.__jvJ||typeof edOp!=='function') return fn();
    var out;
    edOp(body,function(){out=fn();});
    return out;
  }
  function jnLinkPut(body,c,id,name,from,lo){
    var r=document.createRange();
    r.setStart(c.node,c.from);r.setEnd(c.node,c.to);
    var s=getSelection();
    s.removeAllRanges();s.addRange(r);
    var ok=false;
    /* the browser's own insert: Ctrl+Z in the words takes it back. (Not
       made one thing here: with contenteditable="false" in what it is
       given, Chrome puts a link that ends a line after the line.) */
    try{
      ok=document.execCommand('insertHTML',false,jnLinkHtml(id,name,lo)
        +'\u00a0');
    }catch(e){ok=false;}
    if(!ok||!body.querySelector('a[data-jn="'+id+'"]')){
      r=s.rangeCount?s.getRangeAt(0):r;
      r.deleteContents();
      var a=jnEl('a','',name);a.setAttribute('data-jn',id);
      if(lo&&lo.hd) a.setAttribute('data-hd',lo.hd);
      if(lo&&lo.as) a.setAttribute('data-as',lo.as);
      var sp=document.createTextNode('\u00a0');
      r.insertNode(sp);r.insertNode(a);
      var r2=document.createRange();r2.setStart(sp,1);r2.collapse(true);
      s.removeAllRanges();s.addRange(r2);
      body.dispatchEvent(new Event('input',{bubbles:true}));
    }
    /* (the insert's own colour on the link: none, as one typed has) */
    $$('a[data-jn][style]',body).forEach(function(a){a.removeAttribute('style');});
    jnNlDress(body,true,from);
    var c2=s.rangeCount?s.getRangeAt(0).startContainer:null;
    return c2&&c2.nodeType===3?c2.previousSibling:null;
  }
  /* the words a button or Ctrl+K began a link in: Esc takes its [[ out
     again (one typed by hand is the writer's own) */
  var jnLinkAsked=null;
  var jnAskedMark='[[';            /* what the button typed: ![[ for Embed */
  function jnLinkUnstart(body){
    var len=jnAskedMark.length,s=getSelection(),r=s.rangeCount?s.getRangeAt(0):null,
      n=r&&r.startContainer;
    jnLinkAsked=null;
    if(!n||n.nodeType!==3||!body.contains(n)) return;
    var at=r.startOffset,i=n.nodeValue.lastIndexOf(jnAskedMark,at);
    if(i<0) return;
    s.setBaseAndExtent(n,i,n,i+len);
    document.execCommand('delete');
    if(n.isConnected&&at-len<=n.nodeValue.length&&at>=len)
      s.collapse(n,at-len);
  }
  /* a link begun at the caret: [[ and, if words were highlighted, them */
  function jnLinkStart(body){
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
    /* (asked for before the [[ is there: in code too, its list opens) */
    jnLinkAsked=body;jnAskedMark='[[';
    document.execCommand('insertText',false,'[['+words);
  }
  /* the words of the note being written on the page: an open note's, or
     the one being taken on the board */
  function jnWritingBody(){
    var els=[jnOpenNow&&jnOpenNow.el,jnPageB&&jnPageB.take&&jnPageB.take.el];
    for(var i=0;i<els.length;i++){
      var b=els[i]&&els[i].querySelector('.jn-ed-body');
      if(b&&b.isContentEditable) return b;
    }
    return null;
  }
  /* the ribbon's Link to note: in the note being written, or a new one */
  function jnRibbonLink(){
    if(!jnUp()) return;
    var b=jnWritingBody();
    if(b){jnLinkStart(b);return;}
    jnPageB.takeOpen('text');
    setTimeout(function(){
      var b2=jnWritingBody();
      if(b2) jnLinkStart(b2);
    },40);
  }
  /* More's Copy link: a link to this note, to paste where it is wanted;
     and Open as page, unless the open note has it along its foot
     (`noPage`) */
  function jnLinkRows(m,g,noPage){
    pjtMenuRow(m,bic('link'),'Copy link',function(){jnCopyLink(g);});
    if(!noPage) jnPageRow(m,g);
  }
  /* a checklist has no page of its own */
  function jnPageRow(m,g){
    if(!g.note.items) pjtMenuRow(m,bic('expand'),'Open as page',function(){
      jnPageOpen(g.page,g.note.id);});
  }
  /* what Copy link puts on the clipboard: the link as a paragraph, which
     a slide's and a logbook's paste read as words (an anchor alone is left
     to the browser), and its name as plain words */
  function jnLinkClip(g){
    var name=jnName(g.note);
    return {html:'<p>'+jnLinkHtml(g.note.id,name)+'</p>',text:name};
  }
  function jnCopyLink(g){
    var c=jnLinkClip(g);
    function said(){toast('Copied a link to “'+c.text+'”');}
    function no(){toast('The browser did not allow the copy');}
    try{
      navigator.clipboard.write([new ClipboardItem({
        'text/html':new Blob([c.html],{type:'text/html'}),
        'text/plain':new Blob([c.text],{type:'text/plain'})})]).then(said,no);
    }catch(e){no();}
  }
  /* ---- What links to a note ----
     An open note shows, under its text (jnRefsMount):
       Linked from    the notes that link to it, each with the line its link
                      is in, the link in bold; a press opens that note, with
                      Back to this one
       Mentioned in   the notes whose text names it (its title, as text)
                      with no link to it, each with the line and Link, which
                      makes the first naming of it a link
       Linked in to   the presentations, logbooks and starboards it is
                      linked in to, or linked to from their text, each
                      opening at the place: the slide and the object, the
                      logbook's paragraph, the board's object
     Backlinks on the ribbon shows or hides it, a choice this browser
     keeps. The pages searched are the ones a link may come from
     (jnLinkPages). */
  function jnRefsOn(){return jnPref('backlinks','on')!=='off';}
  /* a line of a note, as markup: its words, the links to `id` in bold, cut
     to about 160 characters round the first of them */
  function jnRefLine(h,id,re){
    var t=document.createElement('template');t.innerHTML=h;
    var parts=[];
    (function walk(n){
      for(var c=n.firstChild;c;c=c.nextSibling){
        if(c.nodeType===3) parts.push([c.nodeValue,0]);
        else if(c.nodeType===1){
          if(id&&c.getAttribute('data-jn')===id) parts.push([c.textContent,1]);
          else if(c.tagName==='BR') parts.push([' ',0]);
          else walk(c);
        }
      }
    })(t.content);
    /* a naming of the note (a mention): `re` finds it in the words */
    if(re){
      var flat=parts.map(function(p){return p[0];}).join(''),m=re.exec(flat);
      if(m){
        var at=m.index+m[1].length,len=m[0].length-m[1].length;
        parts=[[flat.slice(0,at),0],[flat.slice(at,at+len),1],
          [flat.slice(at+len),0]];
      }
    }
    var all=parts.map(function(p){return p[0];}).join(''),first=-1,pos=0;
    parts.forEach(function(p){if(p[1]&&first<0) first=pos;pos+=p[0].length;});
    var from=0,to=all.length;
    if(all.length>160){
      from=Math.max(0,(first<0?0:first)-60);
      to=Math.min(all.length,from+160);
    }
    var out='',k=0;
    parts.forEach(function(p){
      var a=Math.max(from,k),b=Math.min(to,k+p[0].length);
      if(b>a){
        var w=esc(p[0].slice(a-k,b-k));
        out+=p[1]?'<b>'+w+'</b>':w;
      }
      k+=p[0].length;
    });
    out=out.replace(/\s+/g,' ').trim();
    return (from>0?'… ':'')+out+(to<all.length?' …':'');
  }
  /* the fields of note `n` that hold note `id`: [field ids]. Pure. */
  function jnFieldsTo(n,id){
    var pr=(n&&n.props)||{};
    return Object.keys(pr).filter(function(k){
      return Array.isArray(pr[k])?pr[k].indexOf(id)>=0:pr[k]===id;});
  }
  /* the notes that link to note `id`, in their words or in a field of
     theirs: [{page, note, lines}], a field's line its name. A sub-task's
     Parent is left out: the note lists its sub-tasks itself. */
  function jnBacklinks(id,page){
    var key='data-jn="'+id+'"',out=[];
    jnLinkable(page).forEach(function(g){
      var n=g.note;
      if(n.id===id) return;
      var t=n.type?jnTypeOf(g.page,n.type):null,up=jnParentField(t);
      var lines=jnFieldsTo(n,id).filter(function(k){
        return !up||k!==up.id;}).map(function(k){
        return (t?t.props:[]).concat(n.fields||[]).filter(function(p){
          return p.id===k&&p.k==='link';})[0];}).filter(Boolean)
        .map(function(p){return esc(p.name);});
      if(jnLinkHtmlOf(n).indexOf(key)>=0)
        lines=lines.concat(jnRefLines(n).filter(function(h){
          return h.indexOf(key)>=0;}).map(function(h){
          return jnRefLine(h,id);}));
      if(!lines.length) return;
      out.push({page:g.page,note:n,lines:lines.slice(0,3)});
    });
    return out;
  }
  /* a note's lines as markup: its text's paragraphs, or its checklist
     items, their links in them */
  function jnRefLines(n){
    if(n.items) return n.items.map(function(i){return i.h||esc(i.t||'');});
    return jnBodyParas(n).map(function(p){return p.h;});
  }
  /* what finds a note's name in text: as words, any case, or any of
     several names (a note's title and its other names), the longest
     first */
  function jnNameRe(name){
    var qs=(Array.isArray(name)?name:[name]).map(function(x){
      return String(x||'').replace(/\s+/g,' ').trim();}).filter(function(x){
      return x.length>=2;}).sort(function(a,b){return b.length-a.length;});
    if(!qs.length) return null;
    var e=qs.map(function(q){
      return q.replace(/[.*+?^${}()|[\]\\]/g,'\\$&').replace(/ /g,'\\s+');})
      .join('|');
    e='(?:'+e+')';
    try{return new RegExp('(^|[^\\p{L}\\p{N}_])'+e+'(?![\\p{L}\\p{N}_])','iu');}
    catch(x){return new RegExp('(^|\\W)'+e+'(?!\\w)','i');}
  }
  /* the notes whose text names note `id` without a link to it (a written
     note's text, or a checklist's items) */
  function jnMentions(id,page){
    var g0=jnFind(id,page);
    if(!g0) return [];
    var re=jnNameRe([String(g0.note.title||'').trim()]
      .concat(g0.note.aliases||[])),key='data-jn="'+id+'"',out=[];
    if(!re) return out;
    jnLinkable(page).forEach(function(g){
      var n=g.note;
      if(n.id===id||jnLinkHtmlOf(n).indexOf(key)>=0) return;
      var hit=null;
      jnRefLines(n).some(function(h){
        if(!re.test(jnRefPlain(h))) return false;
        hit=jnRefLine(h,'',re);return true;
      });
      if(hit) out.push({page:g.page,note:n,lines:[hit]});
    });
    return out;
  }
  /* the words of a line outside its links (a link's words are its note's
     name, not a naming of another) */
  function jnRefPlain(h){
    return paraPlain(String(h||'').replace(
      /<a\b[^>]*\bdata-jn="[^"]*"[^>]*>[\s\S]*?<\/a>/g,' '));
  }
  /* Link, on a mention: the first naming of note `id` in note `nid` made a
     link to it. True when it was. */
  function jnMentionLink(page,nid,id){
    var g=jnFind(nid,page),t=jnFind(id,page);
    if(!g||!t) return false;
    var re=jnNameRe([String(t.note.title||'').trim()]
      .concat(t.note.aliases||[]));
    if(!re) return false;
    var c=deep(g.note),done=false;
    /* a naming by another name is a link that says that name */
    function asOf(w){
      w=String(w).replace(/\s+/g,' ').trim().toLowerCase();
      return (t.note.aliases||[]).filter(function(a){
        return a.toLowerCase()===w;})[0]||'';
    }
    /* the first naming in some markup made a link: the markup, or null */
    function wrap(h){
      if(!re.test(jnRefPlain(h))) return null;
      var tp=document.createElement('template');tp.innerHTML=h;
      var w=document.createTreeWalker(tp.content,NodeFilter.SHOW_TEXT),x;
      while((x=w.nextNode())){
        if(x.parentNode.closest&&x.parentNode.closest('a')) continue;
        var m=re.exec(x.nodeValue);
        if(!m) continue;
        var at=m.index+m[1].length,len=m[0].length-m[1].length;
        var mid=x.splitText(at);mid.splitText(len);
        var a=document.createElement('a');a.setAttribute('data-jn',id);
        var as=asOf(mid.nodeValue);
        if(as) a.setAttribute('data-as',as);
        mid.parentNode.replaceChild(a,mid);a.appendChild(mid);
        return tp.innerHTML;
      }
      return null;
    }
    if(c.items){                     /* in a checklist's item */
      c.items.forEach(function(it){
        if(done) return;
        var h=wrap(it.h||esc(it.t||''));
        if(h===null) return;
        h=jnItemH(h);
        if(h){it.h=h;done=true;}
      });
    } else {
      var ps=jnBodyParas(g.note);
      ps.forEach(function(p){
        if(done) return;
        var h=wrap(p.h);
        if(h!==null){p.h=h;done=true;}
      });
      if(done){c.text=parasText(ps);c.html=parasHtml(ps);}
    }
    if(!done) return false;
    c.at=Date.now();
    if(!jnPut(g.page,c)) return false;
    toast('Linked “'+jnName(t.note)+'” in “'+jnName(g.note)+'”',3500);
    return true;
  }
  /* the presentations, logbooks and starboards note `id` is in: Linked in
     ('in'), or linked to from their words ('link'). [{name, kind, si, no,
     ai, key, how, words}], `no` the slide's number as its file shows it */
  function jnUsesOf(id){
    var out=[],seen={},nt='data-nt="'+id+'"',jn='data-jn="'+id+'"';
    savedNameList().concat(draftNames()).forEach(function(nm){
      if(seen[nm]) return;
      seen[nm]=1;
      var f=presFacts(nm);
      if(!f||f.kind==='notes'||f.kind==='binder'||f.col) return;
      var raw=pres&&pres.name===nm?'':draftGet(nm);
      if(raw&&raw.indexOf(id)<0) return;
      var d=jnDeckOf(nm);
      if(!d||!Array.isArray(d.slides)) return;
      var kind=f.kind||'';
      d.slides.forEach(function(s,si){
        (s.annots||[]).forEach(function(a,ai){
          /* (a logbook's pictures of the note: its paragraphs say it) */
          if(!a||(kind==='logbook'&&a.note&&a.note.pic)) return;
          var how=a.note&&a.note.id===id?'in'
            :typeof a.html==='string'&&a.html.indexOf(jn)>=0?'link':'';
          if(!how||(how==='in'&&a.note.pic&&out.some(function(u){
            return u.name===nm&&u.si===si&&u.how==='in';}))) return;
          out.push({name:nm,kind:kind,si:si,no:slideNoOf(d,si),ai:ai,how:how,
            words:String(a.text||'').split('\n')[0].slice(0,120)});
        });
      });
      if(kind!=='logbook') return;
      var keys=[''].concat(Object.keys(d.flows||{}));
      keys.forEach(function(key){
        var fl=key?d.flows[key]:d.flow;
        var h=String((fl&&fl.html)||'');
        if(h.indexOf(nt)<0&&h.indexOf(jn)<0) return;
        var ps=parasFrom(fl,fl.text||'',h),hit={};
        ps.forEach(function(p,pi){
          var how=p.nt===id?'in':p.h.indexOf(jn)>=0?'link':'';
          if(!how||(how==='in'&&hit[key])) return;
          if(how==='in') hit[key]=1;
          out.push({name:nm,kind:kind,key:key,pi:pi,how:how,
            words:paraPlain(p.h).slice(0,120)});
        });
      });
    });
    /* by the file's name, then the place in it */
    return out.sort(function(a,b){
      return a.name.toLowerCase().localeCompare(b.name.toLowerCase())
        ||(a.si||0)-(b.si||0)||(a.pi||0)-(b.pi||0);});
  }
  /* one of them opened at its place */
  function jnUseGo(u,id){
    if(jnOpenNow) jnOpenNow.close();
    var bn=typeof binderHomeOf==='function'?binderHomeOf(u.name):'';
    if(u.si!=null&&typeof noteOpenSlide==='function') noteOpenSlide(u.name,u.si);
    if(bn&&binderOn()===bn) binderOpen(bn,u.name,u.si);
    else choosePresentation(u.name);
    setTimeout(function(){
      if(!pres||pres.name!==u.name||deckEl.hidden) return;
      if(isLogbook()){
        var el=$$('.lb-tx p[data-nt="'+id+'"],.lb-tx a[data-jn="'+id+'"]',stage)[0];
        if(el){
          try{el.scrollIntoView({block:'center'});}catch(e){}
          var p=el.closest('p')||el;
          p.classList.add('jn-here');
          setTimeout(function(){p.classList.remove('jn-here');},2400);
        }
        return;
      }
      /* (a presentation already on screen stays on its slide as it opens) */
      if(u.si!==cur&&u.si<(pres.slides||[]).length){
        cur=u.si;activePane=-1;selAnnot=null;selSet=[];refresh();}
      var l=stage.querySelector('.annot-layer'),s=pres.slides[cur],
        a=s&&(s.annots||[])[u.ai];
      if(l&&a) selectAnnot(l,u.ai);
      if(a&&isStarboard()){
        var r=jnRectOf(a);
        sbGlideTo(sbViewFor({x:r.x-r.w*.4,y:r.y-r.h*.4,w:r.w*1.8,h:r.h*1.8}));
      }
    },450);
  }
  /* ---- under an open note ---- */
  var jnRefsLive=[],jnRefsT=0;
  /* drawn again soon after any note changes (jnChanged) */
  function jnRefsSoon(){
    clearTimeout(jnRefsT);
    jnRefsT=setTimeout(function(){
      jnRefsLive=jnRefsLive.filter(function(R){return R.el.isConnected;});
      jnRefsLive.forEach(function(R){R.draw();});
    },250);
  }
  /* o: page(), note() */
  function jnRefsMount(parent,o){
    var el=jnEl('section','jn-refs');
    el.setAttribute('aria-label','Links to this note');
    parent.appendChild(el);
    var R={el:el,o:o,sig:''};
    R.draw=function(){
      var on=jnRefsOn(),n=o.note(),page=o.page();
      el.hidden=!on||!n||!page;
      if(el.hidden) return;
      var back=jnBacklinks(n.id,page),ment=jnMentions(n.id,page),
        uses=jnUsesOf(n.id);
      /* nothing to say, nothing shown: no "No notes link to this note yet"
         line under every note */
      if(!back.length&&!ment.length&&!uses.length){
        el.hidden=true;R.sig='';el.innerHTML='';return;}
      var sig=JSON.stringify([back.map(function(b){return [b.note.id,b.lines];}),
        ment.map(function(b){return [b.note.id,b.lines];}),
        uses.map(function(u){return [u.name,u.si,u.ai,u.key,u.pi,u.how];}),
        jnName(n)]);
      if(sig===R.sig&&el.firstChild) return;
      R.sig=sig;
      el.innerHTML='';
      var cols=jnEl('div','jn-refs-cols');el.appendChild(cols);
      var lists=jnEl('div','jn-refs-lists');cols.appendChild(lists);
      /* the note's own graph, beside (59f) */
      R.side=jnEl('div','jn-refs-side');cols.appendChild(R.side);
      R.side.hidden=true;
      function group(k,title,count,fill){
        var d=jnEl('details','jn-refs-g');
        d.open=jnPref('refs-'+k,'open')!=='shut';
        d.addEventListener('toggle',function(){
          jnPrefSet('refs-'+k,d.open?'open':'shut');});
        var s=jnEl('summary','jn-refs-h');
        s.appendChild(jnEl('span','',title));
        s.appendChild(jnEl('span','jn-refs-n',String(count)));
        d.appendChild(s);
        var ul=jnEl('ul','jn-refs-list');
        fill(ul);
        d.appendChild(ul);
        lists.appendChild(d);
      }
      function row(ul,icon,name,where,lines,title,go,act){
        var li=jnEl('li','jn-ref');
        var b=jnEl('button','jn-ref-go');b.type='button';b.title=title;
        var head=jnEl('span','jn-ref-top');
        head.innerHTML=icon;
        head.appendChild(jnEl('span','jn-ref-t',name));
        if(where) head.appendChild(jnEl('span','jn-ref-p',where));
        b.appendChild(head);
        lines.forEach(function(l){
          var q=jnEl('span','jn-ref-l');q.innerHTML=l;b.appendChild(q);});
        b.addEventListener('click',function(e){e.stopPropagation();go();});
        li.appendChild(b);
        if(act) li.appendChild(act);
        ul.appendChild(li);
      }
      function noteRow(ul,b,act){
        var t=b.note.type?jnTypeOf(b.page,b.note.type):null;
        row(ul,bic(t&&t.ic||(b.note.items?'checklist':'notes')),jnName(b.note),
          b.page!==page?jnPageName(b.page):'',b.lines,
          'Open “'+jnName(b.note)+'”',function(){
            jnFollowNote(b.note.id,{page:page,id:n.id});},act);
      }
      group('in','Linked from',back.length,function(ul){
        if(!back.length) ul.appendChild(jnEl('li','jn-ref-none',
          'No notes link here yet.'));
        back.forEach(function(b){noteRow(ul,b);});
      });
      if(ment.length) group('named','Mentioned in',ment.length,function(ul){
        ment.forEach(function(b){
          var ln=jnBtn(bic('link'),'Link','Make the name a link',function(){
              if(jnMentionLink(b.page,b.note.id,n.id)){R.sig='';R.draw();}
            },'jn-ref-link');
          ln.disabled=jnRo(b.page);
          noteRow(ul,b,ln);
        });
      });
      if(uses.length) group('used','Used in',uses.length,function(ul){
        uses.forEach(function(u){
          row(ul,bic(u.kind==='logbook'?'logbook':u.kind==='starboard'
            ?'starboard':'present'),u.name,u.kind==='logbook'?'In the text'
            :u.kind==='starboard'?'On the board':'Slide '+u.no,
            u.words?[esc((u.how==='link'?'A link in: ':'')+u.words)]:[],
            'Go to the note in “'+u.name+'”',function(){jnUseGo(u,n.id);});
        });
      });
      jnRefsSide(R,n,page);
    };
    jnRefsLive.push(R);
    return R;
  }
  /* ---- Tags in the text ----
     #word in a note's text is a label of that note, made a label of the
     page if it is new (jnOp's addLabels), and drawn as a tag: a press on
     one shows the notes with it. A tag starts with a letter (#2026 is a
     number, not a tag), and #project/alpha is a tag under #project, listed
     under it in Home's Label ▾ and with it when #project is pressed.
       The labels a note's text gives it are its labels like any other, and
       go when the text does: what the text said as it was opened, or last
       kept, and no longer says, comes off (jnTagsSync); a label given with
       Labels stays until it is taken off there, and one taken off there
       stays off though the text still says it.
       In the text being written a tag is coloured as it is typed (the
       page's own highlight: no markup goes into the text), and # opens a
       list of the labels there are, narrowing as you type. Tag on the
       ribbon and the note's Tag button start one. */
  /* whether a place in a note's words is in code (a code line, or code inside
     a line), where [[ and # are only what they are */
  function jnInCode(n){
    var e=n&&(n.nodeType===1?n:n.parentNode);
    return !!(e&&e.closest&&e.closest('[data-st="pre"],code,[data-cs="code"]'));
  }
  function jnTagRe(){
    return /(^|[^\p{L}\p{N}_&#/\\])#([\p{L}_][\p{L}\p{N}_-]*(?:\/[\p{L}\p{N}_-]+)*)/gu;
  }
  /* the tags in some words: each once (any case), the first spelling */
  function jnTagsOfText(t){
    var out=[],low=[],m,re=jnTagRe();
    t=String(t||'');
    while((m=re.exec(t))){
      var tag=m[2].replace(/[-/]+$/,'');
      if(tag&&low.indexOf(tag.toLowerCase())<0){
        low.push(tag.toLowerCase());out.push(tag);}
      re.lastIndex=m.index+m[0].length;
    }
    return out;
  }
  /* a note's tags: in its words, outside its links and its code, or its
     items' */
  function jnTagsIn(n){
    if(!n) return [];
    if(n.items) return jnTagsOfText(n.items.map(function(i){return i.t;}).join('\n'));
    var t=n.html?jnBodyParas(n).filter(function(p){return p.st!=='pre';})
      .map(function(p){return jnRefPlain(p.h);}).join('\n'):String(n.text||'');
    return jnTagsOfText(t);
  }
  /* the labels a note wears as its text changes: what the text said and no
     longer says comes off, what it says that it did not say goes on. The
     tags now. */
  function jnTagsSync(note,was){
    /* (the tag the caret is typing is not one yet: "#pro" on the way to
       "#project" made a label "pro" as the words were kept in a pause) */
    var low=function(l){return l.toLowerCase();},typing=jnTagTyping();
    var now=jnTagsIn(note).filter(function(t){return low(t)!==typing;});
    var nowL=now.map(low),wasL=(was||[]).map(low),gone=wasL.filter(function(t){
      return nowL.indexOf(t)<0;});
    var ls=(note.labels||[]).filter(function(l){return gone.indexOf(low(l))<0;});
    var lsL=ls.map(low);
    now.forEach(function(t){
      if(lsL.indexOf(low(t))<0&&wasL.indexOf(low(t))<0){
        ls.push(t);lsL.push(low(t));}});
    if(ls.length) note.labels=ls; else delete note.labels;
    return now;
  }
  /* A label renamed: the tags that say it say its new name, in a note's
     words as kept (its text, its rich words outside their links and its
     code, its items), when the new name can be a tag. True when one did. */
  function jnTagsRename(n,from,to){
    var low=String(from||'').toLowerCase(),any=false;
    if(!n||!low||jnTagsOfText('#'+to)[0]!==to) return false;
    function plain(s){
      return String(s||'').replace(jnTagRe(),function(m,b,t){
        var tag=t.replace(/[-/]+$/,'');
        if(tag.toLowerCase()!==low) return m;
        any=true;
        return b+'#'+to+t.slice(tag.length);
      });
    }
    function rich(h){
      var a=0,pre=false;
      return String(h||'').split(/(<[^>]*>)/).map(function(p){
        if(p.charAt(0)!=='<') return a||pre?p:plain(p);
        if(/^<a[\s>]/i.test(p)) a++; else if(/^<\/a/i.test(p)) a=Math.max(0,a-1);
        else if(/^<p[\s>]/i.test(p)) pre=/\bdata-st="pre"/.test(p);
        return p;
      }).join('');
    }
    if(n.items) n.items.forEach(function(i){
      i.t=plain(i.t);if(i.h) i.h=rich(i.h);});
    else {
      if(n.html) n.html=rich(n.html);
      /* (its code lines are in its plain words too) */
      n.text=/\bdata-st="pre"/.test(n.html||'')
        ?parasText(parasFrom({k:'text'},n.text||'',n.html)):plain(n.text);
    }
    return any;
  }
  /* the tag the caret is at the end of in words being written, in lower
     case, or ''. As a note is closed, or the page goes, its last tag is whole
     (jnLeaving). Not at the words' blur: the label drawn then would move
     the button being pressed from under the pointer. */
  var jnLeaving=false;
  function jnTagTyping(){
    if(jnLeaving||typeof getSelection!=='function') return '';
    var s=getSelection();
    if(!s||!s.rangeCount||!s.isCollapsed) return '';
    var r=s.getRangeAt(0),n=r.startContainer;
    if(n.nodeType!==3||!n.parentNode||!n.parentNode.closest
       ||!n.parentNode.closest('.jn-ed-body')) return '';
    var m=/(^|[^\p{L}\p{N}_&#/\\])#([\p{L}_][\p{L}\p{N}_/-]*)$/u.exec(
      n.nodeValue.slice(0,r.startOffset));
    return m?m[2].replace(/[-/]+$/,'').toLowerCase():'';
  }
  /* is note n wearing label l, or a tag under it (#project/alpha under
     #project)? */
  function jnWears(n,l){
    return (n.labels||[]).some(function(x){return x===l||x.indexOf(l+'/')===0;});
  }
  /* labels as a tree: [{l (the whole label), name (its last part), d (its
     depth), real (a label of its own, not only a parent)}], each parent
     before its children, in the order they come */
  function jnLabelTree(labs){
    var out=[],seen={};
    labs.forEach(function(l){
      var parts=l.split('/');
      for(var i=1;i<=parts.length;i++){
        var p=parts.slice(0,i).join('/');
        if(seen[p]){if(i===parts.length) seen[p].real=true;continue;}
        var row={l:p,name:parts[i-1],d:i-1,real:i===parts.length};
        seen[p]=row;
        /* a child after its parent's last child */
        var at=out.length;
        if(i>1){
          var par=parts.slice(0,i-1).join('/');
          for(var k=out.indexOf(seen[par])+1;k<out.length;k++){
            if(out[k].l.indexOf(par+'/')!==0){at=k;break;}
          }
        }
        out.splice(at,0,row);
      }
    });
    return out;
  }
  /* ---- a tag, drawn ---- */
  /* tags in a note as it is drawn on a card: each a button that shows the
     notes with it on the board the card is on */
  function jnTagDress(el){
    var w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT),x,todo=[];
    while((x=w.nextNode())){
      if(x.parentNode.closest&&x.parentNode.closest('a,.jn-tag')) continue;
      if(x.nodeValue.indexOf('#')>=0&&!jnInCode(x)) todo.push(x);
    }
    todo.forEach(function(t){
      var s=t.nodeValue,re=jnTagRe(),m,at=0,f=document.createDocumentFragment(),any=false;
      while((m=re.exec(s))){
        var tag=m[2].replace(/[-/]+$/,''),st=m.index+m[1].length;
        if(!tag) continue;
        if(st>at) f.appendChild(document.createTextNode(s.slice(at,st)));
        var b=jnEl('span','jn-tag','#'+tag);
        b.setAttribute('role','link');b.tabIndex=0;
        b.title='Show the notes tagged #'+tag;
        b.dataset.tag=tag;
        f.appendChild(b);
        at=st+1+tag.length;any=true;
        re.lastIndex=at;
      }
      if(!any) return;
      if(at<s.length) f.appendChild(document.createTextNode(s.slice(at)));
      t.parentNode.replaceChild(f,t);
    });
    $$('.jn-tag',el).forEach(function(b){
      if(b.__jnOn) return;
      b.__jnOn=1;
      function go(e){
        e.preventDefault();e.stopPropagation();
        jnTagShow(b.dataset.tag,b);
      }
      b.addEventListener('click',go);
      b.addEventListener('keydown',function(e){if(e.key==='Enter') go(e);});
    });
  }
  /* the notes with a tag: on the board it was pressed on, or the notes
     page's (a tag pressed in an open note closes it first) */
  function jnTagShow(tag,from){
    var lab=jnTagLabel(tag),B=null;
    jnBoards.forEach(function(b){if(!B&&from&&b.host.contains(from)) B=b;});
    if(!B&&jnPageB&&jnPageB.host.isConnected) B=jnPageB;
    if(!B) return;
    if(jnOpenNow&&from&&jnOpenNow.el.contains(from)) jnOpenNow.close();
    B.showLabel(lab);
  }
  /* the label a tag is: the one of that name in any case, else itself */
  function jnTagLabel(tag){
    var low=String(tag).toLowerCase(),hit=tag;
    jnPages().forEach(function(p){jnLabelsOf(p).forEach(function(l){
      if(l.toLowerCase()===low) hit=l;});});
    return hit;
  }
  /* ---- tags coloured as they are typed, and the # list ----------------- */
  var jnTagHl=null;
  function jnTagPaint(){
    if(typeof CSS==='undefined'||!CSS.highlights||typeof Highlight!=='function')
      return;
    var rs=[];
    $$('.jn-ed-body,.jn-ed .jn-it-t').forEach(function(body){
      var w=document.createTreeWalker(body,NodeFilter.SHOW_TEXT),x;
      while((x=w.nextNode())){
        if(x.parentNode.closest&&x.parentNode.closest('a,.jn-emb,.jn-math')) continue;
        var s=x.nodeValue,re=jnTagRe(),m;
        if(s.indexOf('#')<0||jnInCode(x)) continue;
        while((m=re.exec(s))){
          var tag=m[2].replace(/[-/]+$/,''),st=m.index+m[1].length;
          if(!tag) continue;
          var r=new Range();r.setStart(x,st);r.setEnd(x,st+1+tag.length);
          rs.push(r);
          re.lastIndex=st+1+tag.length;
        }
      }
    });
    if(!jnTagHl){jnTagHl=new Highlight();CSS.highlights.set('jn-tag',jnTagHl);}
    jnTagHl.clear();
    rs.forEach(function(r){jnTagHl.add(r);});
  }
  /* the labels a tag can be ({l, n: how many notes wear it}), those that
     start with what is typed first, then those with a part that does */
  function jnTagChoices(page,q){
    var low=String(q||'').toLowerCase(),seen={},out=[];
    var ok=/^[\p{L}_][\p{L}\p{N}_-]*(?:\/[\p{L}\p{N}_-]+)*$/u;
    jnLinkPages(page).forEach(function(p){
      jnLabelsOf(p).concat([]).forEach(function(l){
        if(!ok.test(l)||seen[l.toLowerCase()]) return;
        seen[l.toLowerCase()]={l:l,n:0};
        out.push(seen[l.toLowerCase()]);
      });
      jnNotesOf(p).forEach(function(n){
        if(n.bin) return;
        (n.labels||[]).forEach(function(l){
          var x=seen[l.toLowerCase()];
          if(x) x.n++;
        });
      });
    });
    var a=[],b=[];
    out.forEach(function(x){
      var v=x.l.toLowerCase();
      if(!low||v.indexOf(low)===0) a.push(x);
      else if(v.split(/[/_-]/).some(function(w){return w.indexOf(low)===0;})) b.push(x);
    });
    function by(x,y){return x.l.toLowerCase().localeCompare(y.l.toLowerCase());}
    return a.sort(by).concat(b.sort(by)).slice(0,30);
  }
  /* a tag begun at the caret: # (the list of tags opens) */
  function jnTagStart(body){
    if(!body||!body.isContentEditable) return;
    var s=getSelection();
    if(document.activeElement!==body||!s.rangeCount
       ||!body.contains(s.getRangeAt(0).startContainer)){
      try{
        body.focus();
        s=getSelection();s.selectAllChildren(body);s.collapseToEnd();
      }catch(e){}
    }
    /* after words, a space first: a tag starts a word */
    var r=s.rangeCount?s.getRangeAt(0):null,n=r&&r.startContainer,
      before=n&&n.nodeType===3?n.nodeValue.charAt(r.startOffset-1):'';
    document.execCommand('insertText',false,(before&&!/\s/.test(before)?' ':'')+'#');
  }
  /* the ribbon's Tag: in the note being written, or a new one */
  function jnRibbonTag(){
    if(!jnUp()) return;
    var b=jnWritingBody();
    if(b){jnTagStart(b);return;}
    jnPageB.takeOpen('text');
    setTimeout(function(){
      var b2=jnWritingBody();
      if(b2) jnTagStart(b2);
    },40);
  }
  /* the ribbon's Backlinks: shown under an open note, or not */
  function jnRefsSync(){
    var b=$('#jn-backlinks');
    if(b) b.setAttribute('aria-pressed',String(jnRefsOn()));
  }
  function jnRefsToggle(){
    jnPrefSet('backlinks',jnRefsOn()?'off':'on');
    jnRefsSync();
    jnRefsLive=jnRefsLive.filter(function(R){return R.el.isConnected;});
    jnRefsLive.forEach(function(R){R.sig='';R.draw();});
    toast(jnRefsOn()?'Backlinks shown under an open note'
      :'Backlinks hidden',2500);
  }
  function jnLinksBoot(){
    /* a note being written as a page is kept as the window is left */
    window.addEventListener('blur',jnPgFlush);
    window.addEventListener('pagehide',jnPgFlush,true);
    window.addEventListener('beforeunload',jnPgFlush,true);
    jnRefsSync();
    /* (Graph is beside Grid and List in Home's View, 59c jnHomeView) */
    [['#jn-link',jnRibbonLink],
     ['#jn-backlinks',jnRefsToggle],
     ['#jn-tag',jnRibbonTag],['#jn-embed',jnRibbonEmbed],
     ['#jn-nq',jnRibbonNq]
    ].forEach(function(d){
      var b=$(d[0]);
      if(!b) return;
      /* the caret stays in the note being written, the keys on the card */
      b.addEventListener('mousedown',function(e){e.preventDefault();});
      b.addEventListener('click',function(e){
        e.stopPropagation();setTimeout(d[1],0);});
    });
    /* a link to a note in a slide's words: Ctrl and a press opens the note
       while editing (presenting, a press does: followLink) */
    document.addEventListener('click',function(e){
      if(!(e.ctrlKey||e.metaKey)||!e.target||!e.target.closest) return;
      var a=e.target.closest('.an-tx a[data-jn]');
      if(!a||!stage.contains(a)) return;
      e.preventDefault();e.stopPropagation();
      jnFollowNote(a.getAttribute('data-jn'),null,a.getAttribute('data-hd')||'');
    },true);
    /* ...and says so as it is pointed at */
    document.addEventListener('mouseover',function(e){
      var a=e.target&&e.target.closest&&e.target.closest('a[data-jn]');
      /* (the page's tooltips keep a title as data-tip) */
      if(!a||a.title||a.getAttribute('data-tip')||!stage.contains(a)) return;
      var g=jnById(a.getAttribute('data-jn'));
      a.title=g?(mode==='edit'?'Ctrl+click to open':'Open')+' the note “'
        +jnName(g.note)+'”':'The note this linked to has been deleted';
    },true);
    var A=window.SemApp;
    if(!A) return;
    /* for the tests */
    A.notesLinksOf=function(id){var g=jnFind(id);return g?jnLinksOf(g.note):[];};
    A.notesLinkClip=function(id){var g=jnFind(id);return g?jnLinkClip(g):null;};
    A.notesLabels=function(p){return jnLabelsOf(p);};
    A.notesGraph=function(){
      var V=jnPageB&&jnPageB.graphV;
      if(!V||!V.G) return null;
      var r={};
      V.G.nodes.forEach(function(nd){r[nd.id]=jnGraphR(nd);});
      return {nodes:V.G.nodes.length,edges:V.G.edges.length,z:V.z,key:V.key,r:r};
    };
    A.notesGraphAt=function(id){
      var V=jnPageB&&jnPageB.graphV;return V?V.at(id):null;};
  }
