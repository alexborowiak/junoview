  /* ================================================================
     23-citations.js: citations and a bibliography

     Part of the deck editor's single IIFE (see 00-page.js); it does not
     parse on its own.

     \cite has nowhere to resolve to in the LaTeX reader (notebook/sources.py),
     because a .bib is a second input file and load_doc has no slot for one,
     so a citation stays a key in brackets. The deck is the slot: `pres.bib`
     is a library of entries keyed by cite key, and it rides the deck the way
     `styles` and `tokens` do.

     A citation is resolved at paint time, never stamped, by the same rule
     as `{fig:id}` (figSubst) and '@section': numbers come from order, and
     order changes every time a slide moves. So `[@key]` in any text box,
     note or caption becomes [1] as it is drawn, the numbering is first
     appearance walking the deck, and reordering the deck renumbers
     everything with no edit and no stale marker anywhere.

     Nothing here runs at load time: citeBoot() is called from the boot
     sequence. */

  /* ---- The library ---------------------------------------------------- */
  function bibOf(){
    if(!pres.bib||typeof pres.bib!=='object') pres.bib={};
    return pres.bib;
  }
  function citeCfg(){
    var c=(pres&&pres.cite)||{};
    /* the house styles too (23c-cite-styles.js) */
    var st=(typeof citeStyleOf==='function'&&c.style&&citeStyleOf(c.style).id===c.style)
      ?c.style:(c.style==='ay'?'ay':'num');
    return {style:st,foot:!!c.foot};
  }
  /* ---- BIBTEX ---------------------------------------------------------
     A small, forgiving reader: entries, a key, and field = {braced} or
     "quoted" or a bare word. It does not try to be a TeX engine -- the
     brace counter is the whole parser -- because what a slide needs out
     of a .bib is an author, a year and a title, and pretending to more
     would be a second product. Anything it cannot read is skipped and
     counted, never guessed at. */
  /* The two brace characters, as constants, because a lone '{' inside a
     string literal is invisible to JavaScript and fatal to the test
     harness: tests/helpers_js.lift_fn cuts a function out of the
     assembled deck by counting raw braces, so one unpaired brace in a
     string swallows everything after it. Naming them keeps every
     literal in this file balanced. */
  var BIB_OPEN='{',BIB_CLOSE='}';
  /* the TeX that turns up in names and titles, as the letters it stands
     for: accents, the letters with a command of their own, and the
     commands that only style their words */
  function bibTex(s){
    var mark={'"':'\u0308',"'":'\u0301','`':'\u0300','^':'\u0302',
      '~':'\u0303','=':'\u0304','.':'\u0307',c:'\u0327',v:'\u030c',
      u:'\u0306',H:'\u030b',k:'\u0328',r:'\u030a',d:'\u0323',b:'\u0331'};
    var sign={ss:'ß',ae:'æ',AE:'Æ',oe:'œ',OE:'Œ',o:'ø',O:'Ø',aa:'å',AA:'Å',
      l:'ł',L:'Ł',i:'i',j:'j',dh:'ð',DH:'Ð',th:'þ',TH:'Þ'};
    function acc(all,m,a,b){
      var ch=String(a||b||'').replace(/^\\/,'');
      return (ch+mark[m]).normalize('NFC');
    }
    return String(s||'')
      .replace(/\\(["'`^~=.])\s*(?:\{\s*(\\?[A-Za-z])\s*\}|(\\?[A-Za-z]))/g,acc)
      .replace(/\\([cvuHkrdb])(?:\s*\{\s*(\\?[A-Za-z])\s*\}|\s+([A-Za-z]))/g,acc)
      .replace(/\\(ss|ae|AE|oe|OE|aa|AA|dh|DH|th|TH|o|O|l|L|i|j)(?![A-Za-z])(?:\{\}|\s+)?/g,
        function(all,w){return sign[w];})
      .replace(/\\(?:emph|text[a-z]*|math[a-z]+|uppercase|lowercase|url|bibinfo)(?![A-Za-z])\s*/g,'')
      .replace(/\\(?:em|it|bf|sc|rm|tt|sl|itshape|bfseries|scshape)(?![A-Za-z])\s*/g,'')
      .replace(/\\([&%$#_])/g,'$1');
  }
  /* A value without its braces. `names` (an author or editor field): a name
     of several words in braces of its own is one name (an organisation),
     and keeps them, which is how the styles know. `addr` (an address): a ~
     is part of it, and is TeX's space anywhere else. */
  function bibUnbrace(s,names,addr){
    var t=String(s||'').trim();
    if(addr) t=t.replace(/\\(?:textasciitilde(?![A-Za-z])|~)(?:\s*\{\s*\})?/g,'~');
    function bare(x){
      return x.replace(/[{}]/g,'').replace(/~/g,addr?'~':' ').replace(/\s+/g,' ').trim();}
    if(names){
      if(/^\{[\s\S]*\}$/.test(t)||/^"[\s\S]*"$/.test(t)) t=t.slice(1,-1);
      return bibNamesCut(bibTex(t)).map(function(one){
        one=one.trim();
        return /^\{[^{}]*\s[^{}]*\}$/.test(one)&&one.indexOf(',')<0
          ?'{'+bare(one)+'}':bare(one);
      }).filter(Boolean).join(' and ');
    }
    while(/^\{[\s\S]*\}$/.test(t)||/^"[\s\S]*"$/.test(t))
      t=t.slice(1,-1).trim();
    return bare(bibTex(t));
  }
  /* the names of an author field: cut at each "and" outside braces */
  function bibNamesCut(s){
    var out=[],d=0,at=0,i,m;
    s=String(s||'');
    for(i=0;i<s.length;i++){
      if(s[i]===BIB_OPEN) d++;
      else if(s[i]===BIB_CLOSE) d--;
      else if(d<=0&&(m=/^\s+and\s+/i.exec(s.slice(i,i+12)))){
        out.push(s.slice(at,i));i+=m[0].length-1;at=i+1;}
    }
    out.push(s.slice(at));
    return out;
  }
  function bibParse(text){
    var src=String(text||''),out={},bad=0,i=0,macro={};
    /* a field's value: pieces joined by #, a bare word being a @string */
    function value(v,names,addr){
      v=String(v||'').trim();
      if(/^[A-Za-z][\w:.-]*$/.test(v)) return macro[v.toLowerCase()]||v;
      /* quoted or braced, and not joined by # (the braces spelled as
         escapes: see BIB_OPEN) */
      if(/^["\u007b]/.test(v)&&!/["\u007d]\s*#|#\s*["\u007b]/.test(v))
        return bibUnbrace(v,names,addr);
      if(v.indexOf('#')<0) return bibUnbrace(v,names,addr);
      return v.split(/\s*#\s*/).map(function(x){
        if(/^[A-Za-z][\w:.-]*$/.test(x)) return macro[x.toLowerCase()]||x;
        /* the space a piece ends or begins with joins it to the next */
        var t=x.slice(1,-1);
        return (/^\s/.test(t)?' ':'')+bibUnbrace(x,names,addr)+(/\s$/.test(t)?' ':'');
      }).join('').trim();
    }
    while(i<src.length){
      var at=src.indexOf('@',i);
      if(at<0) break;
      var open=src.indexOf(BIB_OPEN,at);
      if(open<0) break;
      var type=src.slice(at+1,open).trim().toLowerCase();
      if(!/^[a-z]+$/.test(type)){i=at+1;continue;}
      /* the entry is everything to its matching brace */
      var depth=0,end=-1,j;
      for(j=open;j<src.length;j++){
        if(src[j]===BIB_OPEN) depth++;
        else if(src[j]===BIB_CLOSE){depth--;if(!depth){end=j;break;}}
      }
      if(end<0){
        /* never closed: that entry is lost, and reading goes on from the
           next line that starts one */
        bad++;
        var nx=new RegExp('\\n[ \\t]*@[A-Za-z]+[ \\t]*\\'+BIB_OPEN,'g');
        nx.lastIndex=open;
        var hit=nx.exec(src);
        if(!hit) break;
        i=hit.index+1;
        continue;
      }
      var body=src.slice(open+1,end);
      i=end+1;
      if(type==='string'){
        var eqs=body.indexOf('=');
        if(eqs>0) macro[body.slice(0,eqs).trim().toLowerCase()]=value(body.slice(eqs+1));
      }
      if(type==='comment'||type==='preamble'||type==='string') continue;
      var comma=body.indexOf(',');
      var key=(comma<0?body:body.slice(0,comma)).trim();
      if(!key){bad++;continue;}
      var ent={type:type};
      var rest=comma<0?'':body.slice(comma+1);
      /* one field at a time, splitting on the commas that are at depth
         zero -- a comma inside {Smith, J.} is part of the value */
      var d=0,q=false,start=0,parts=[],k;
      for(k=0;k<rest.length;k++){
        var ch=rest[k];
        if(ch===BIB_OPEN) d++;
        else if(ch===BIB_CLOSE) d--;
        else if(ch==='"'&&!d) q=!q;
        else if(ch===','&&!d&&!q){parts.push(rest.slice(start,k));start=k+1;}
      }
      parts.push(rest.slice(start));
      parts.forEach(function(p){
        var eq=p.indexOf('=');
        if(eq<0) return;
        var name=p.slice(0,eq).trim().toLowerCase();
        if(!/^[a-z]+$/.test(name)) return;
        ent[name]=value(p.slice(eq+1),name==='author'||name==='editor',
          name==='url'||name==='doi'||name==='howpublished');
      });
      out[key]=ent;
    }
    return {entries:out,bad:bad};
  }
  /* ---- What a reference reads as ----
     Two styles: a number in the text with a numbered list at the back, or
     the author and the year in the text with an alphabetical list. The list
     format is the same either way (authors, year, title, where it
     appeared), because a slide's bibliography is read at arm's length and a
     full house style would be unreadable at that distance. */
  function bibAuthors(ent){
    var raw=String((ent&&ent.author)||(ent&&ent.editor)||'').trim();
    if(!raw) return [];
    return bibNamesCut(raw).map(function(one){
      var s=one.trim();
      if(/^\{.*\}$/.test(s)) return s.slice(1,-1).trim();
      if(s.indexOf(',')>=0) return s.split(',')[0].trim();
      var bits=s.split(/\s+/);
      if(bits.length>1&&typeof CS_CORP!=='undefined'&&CS_CORP.test(s)) return s;
      return bits[bits.length-1];
    }).filter(Boolean);
  }
  function bibYear(ent){
    var m=/\d{4}/.exec(String((ent&&ent.year)||(ent&&ent.date)||''));
    return m?m[0]:'';
  }
  /* the in-text mark for the author-year style: one name, two names, or
     the first "et al." -- the convention every style agrees on */
  function bibShort(ent){
    var a=bibAuthors(ent),y=bibYear(ent);
    var who=!a.length?'Anon'
      :a.length===1?a[0]
      :a.length===2?(a[0]+' & '+a[1])
      :(a[0]+' et al.');
    return who+(y?(' '+y):'');
  }
  function bibFormat(ent){
    if(!ent) return '';
    var a=bibAuthors(ent),y=bibYear(ent);
    var who=a.length?(a.length>3?(a[0]+' et al.'):a.join(', ')):'Anon';
    var bits=[who+(y?(' ('+y+')'):'')];
    if(ent.title) bits.push(ent.title);
    var where=ent.journal||ent.booktitle||ent.publisher||ent.school
      ||ent.institution||'';
    if(where){
      var w=where;
      if(ent.volume) w+=' '+ent.volume;
      if(ent.pages) w+=', '+String(ent.pages).replace(/--/g,'–');
      bits.push(w);
    }
    if(ent.doi) bits.push('doi:'+ent.doi);
    else if(ent.url) bits.push(ent.url);
    return bits.map(function(b){return String(b).replace(/\.\s*$/,'');})
      .join('. ')+'.';
  }
  /* ---- Where the citations are ----
     `[@key]`, `[@a;@b]` and `\cite{a,b}`: Pandoc's spelling and LaTeX's.
     The scan and the substitution read the same regex, so a marker that
     renders can always be found and a marker that is found always
     renders. */
  /* the command is kept (group 2): a house style reads \citet as "Smith et
     al. (2020)", and \citeauthor and \citeyear as their halves */
  var CITE_RE=/\[@([^\]\s][^\]]*)\]|\\(cite[a-z]*\*?)\{([^}]*)\}/g;
  function citeKeysIn(txt){
    var out=[],m;
    CITE_RE.lastIndex=0;
    while((m=CITE_RE.exec(String(txt||'')))){
      String(m[1]||m[3]||'').split(/[;,]/).forEach(function(k){
        var key=k.replace(/^\s*@?\s*/,'').trim();
        if(key) out.push(key);
      });
    }
    return out;
  }
  /* every piece of text on a slide that a citation can hide in */
  function citeTextsOf(sl){
    var out=[];
    if(!sl) return out;
    if(sl.layout==='title'){out.push(sl.title);out.push(sl.sub);}
    (sl.annots||[]).forEach(function(a){
      if(!a) return;
      if(a.k==='text'&&!a.bib){out.push(a.text);out.push(a.html);}
      if(a.cap) out.push(a.cap);
      if(a.caption) out.push(a.caption);
    });
    if(sl.notes) out.push(sl.notes);
    return out;
  }
  /* key to number, by first appearance walking the deck in order. The
     numbering is a fact about the deck, not about any one box, which is why
     it is computed here and never written down: move a slide and every
     marker on every slide renumbers itself. Alternative versions of a slide
     are skipped, so a version nobody shows cannot claim reference [1]. */
  function citeOrder(){
    var map={},n=0,lost=[],lib=bibLib();
    /* A source that is not in the library reads "?key" and is not in the
       list, so it takes no number from those that are: the missing ones
       are numbered after all the rest. */
    function take(k){
      if(k in map) return;
      if(lib[k]) map[k]=++n; else {map[k]=0;lost.push(k);}
    }
    /* a logbook's running text first, section by section */
    if(typeof lbCiteTexts==='function') lbCiteTexts().forEach(function(t){
      citeKeysIn(t).forEach(take);
    });
    (pres.slides||[]).forEach(function(sl,i){
      if(typeof slideIsAlt==='function'&&slideIsAlt(i)) return;
      citeTextsOf(sl).forEach(function(t){
        citeKeysIn(t).forEach(take);
      });
    });
    lost.forEach(function(k){map[k]=++n;});
    return map;
  }
  /* the cited keys in order, for the bibliography and the checks */
  function citeUsed(){
    var map=citeOrder(),out=[];
    Object.keys(map).forEach(function(k){out[map[k]-1]=k;});
    return out.filter(Boolean);
  }
  /* the marker, as it is READ. An unknown key is shown as such rather
     than dropped: a citation that silently vanished would be the worst
     of the three outcomes, and the review pane can list them. */
  /* what a citation is looked up in: the deck's own library and, in a
     project, every .bib file of the project (bibAll, 57w-projects.js) */
  function bibLib(){
    return (typeof bibAll==='function')?bibAll():bibOf();
  }
  /* a reference kept: into the project's .bib file when the project has
     one (projBibPut), else into the deck's own library */
  function citeKeep(k,ent){
    if(typeof projBibPut==='function'&&projBibPut(k,ent)) return 'bib';
    bibOf()[k]=ent;
    return 'deck';
  }
  function citeSubst(txt,map){
    var t=String(txt||'');
    if(t.indexOf('[@')<0&&t.indexOf('\\cite')<0) return t;
    map=map||citeOrder();
    var cfg=citeCfg(),lib=bibLib();
    /* a house style says it its own way */
    var house=typeof citeStyleHouse==='function'&&citeStyleHouse(cfg.style);
    var letters=house?csLetters(cfg.style,Object.keys(map),lib):null;
    /* two citations side by side read as one: [2, 3], not [2][3] */
    var two=/\[@([^\]\s][^\]]*)\]\s*\[@([^\]\s][^\]]*)\]/;
    while(two.test(t)) t=t.replace(two,'[@$1; @$2]');
    CITE_RE.lastIndex=0;
    var out=t.replace(CITE_RE,function(all,a,cmd,b){
      var keys=String(a||b||'').split(/[;,]/).map(function(k){
        return k.replace(/^\s*@?\s*/,'').trim();}).filter(Boolean);
      if(!keys.length) return all;
      if(house) return citeStyleMark(cfg.style,keys,map,lib,letters,cmd);
      var parts=keys.map(function(k){
        var ent=lib[k];
        if(!ent) return '?'+k;
        return (cfg.style==='ay')?bibShort(ent):String(map[k]||'?');
      });
      return (cfg.style==='ay')?('('+parts.join('; ')+')')
        :('['+parts.join(', ')+']');
    });
    /* a superscript number sits on the word before it (Nature) */
    /* ...and two in a row are one run: ¹,² */
    return house?out.replace(/(\S?)\s*⁣/g,function(m,pre){
      return (pre&&/[⁰¹²³⁴-⁹]/.test(pre))?pre+',':pre;}):out;
  }
  /* the keys a deck cites and does not hold -- for the review pane and
     the pre-print check, which is where a missing source has to surface
     rather than on the screen behind you */
  function citeMissing(){
    var lib=bibLib(),out=[];
    citeUsed().forEach(function(k){if(!lib[k]) out.push(k);});
    return out;
  }
  /* ---- The bibliography box ----
     A text box with `bib:1` draws the references rather than storing them,
     so it is right the moment a citation is added, removed or moved, and
     there is nothing to regenerate. Author-year sorts by name, numeric
     keeps the order the numbers are in. */
  /* `from` and `n`: the part of the list one box of a chain draws
     (bibBoxText); its numbers stay the whole list's */
  function bibListText(from,n){
    var cfg=citeCfg(),lib=bibLib();
    if(typeof citeStyleHouse==='function'&&citeStyleHouse(cfg.style))
      return bibListParts(from,n).map(function(x){return x.text;}).join('\n');
    var keys=citeUsed().filter(function(k){return lib[k];});
    if(cfg.style==='ay') keys.sort(function(x,y){
      return bibShort(lib[x]).localeCompare(bibShort(lib[y]));});
    from=Math.max(0,+from||0);
    var to=(n>0)?Math.min(keys.length,from+n):keys.length;
    if(from>=to) return '';
    return keys.slice(from,to).map(function(k,i){
      return (cfg.style==='ay')?bibFormat(lib[k])
        :((from+i+1)+'. '+bibFormat(lib[k]));
    }).join('\n');
  }
  /* the list as entries {key, html, text}, in the style, the part
     from..from+n of it: markup for what draws it (a references box, a
     logbook's list), words for the rest */
  function bibListParts(from,n){
    var cfg=citeCfg(),lib=bibLib(),all;
    if(typeof citeStyleHouse==='function'&&citeStyleHouse(cfg.style))
      all=citeStyleList(cfg.style,citeUsed(),lib);
    else {
      var lines=String(bibListText()||'').split('\n').filter(function(l){return l;});
      all=lines.map(function(l){return {key:'',text:l,html:esc(l)};});
    }
    from=Math.max(0,+from||0);
    var to=(n>0)?Math.min(all.length,from+n):all.length;
    return all.slice(from,to);
  }
  /* ---- A references box runs on onto the next slide ----
     As with Beamer's allowframebreaks, a new slide follows straight after,
     with the first one's title and "(cont.)". The references boxes of a
     deck, in reading order, form a chain: a box marked `bibCont` starts
     where the box before it stopped, and one without it starts the list
     again. A box followed by a continuation draws `bibN` entries: how many
     fit, measured where it is edited (bibFit) and kept on the box, so the
     show, the thumbnails and every export break the list where the editor
     did. A box that runs past the slide's foot with no continuation after
     it gets one on a new slide; an emptied continuation on a slide made for
     it is removed again. */
  function bibBoxes(){
    var out=[];
    (pres.slides||[]).forEach(function(sl,si){
      if(!sl||(typeof slideIsAlt==='function'&&slideIsAlt(si))) return;
      (sl.annots||[]).forEach(function(a){
        if(a&&a.k==='text'&&a.bib&&!a.hide) out.push({si:si,sl:sl,a:a});
      });
    });
    return out;
  }
  /* where box `a` starts in the list, how many it draws (null: the rest),
     and the box after it */
  function bibRange(a){
    var bs=bibBoxes(),at=0;
    for(var i=0;i<bs.length;i++){
      var b=bs[i];
      if(!b.a.bibCont) at=0;
      var next=bs[i+1]||null,cont=!!(next&&next.a.bibCont);
      if(b.a===a)
        return {start:at,n:(cont&&b.a.bibN>0)?b.a.bibN:null,next:cont?next:null,
          i:i,si:b.si};
      at+=(cont&&b.a.bibN>0)?b.a.bibN:1e9;
    }
    return {start:0,n:null,next:null,i:-1,si:-1};
  }
  /* what one box of the chain draws; `all`: everything from its start (the
     editor draws it all and measures where it stops) */
  function bibBoxText(a,all){
    if(!a||!a.bib) return '';
    var r=bibRange(a);
    return bibListText(r.start,all?null:r.n);
  }
  /* ...and as markup, a paragraph per entry (the journal in italics) */
  function bibBoxHtml(a,all){
    if(!a||!a.bib) return '';
    var r=bibRange(a);
    return bibListParts(r.start,all?null:r.n).map(function(x){
      return '<p>'+x.html+'</p>';}).join('');
  }
  /* measured once the box is on the page: how many entries reach no lower
     than the slide's foot (or the box's own height, when it keeps one) */
  var bibFitT=null;
  function bibFitSoon(d2,tx2,a){
    clearTimeout(bibFitT);
    bibFitT=setTimeout(function(){bibFit(d2,tx2,a);},30);
  }
  function bibFit(d2,tx2,a){
    if(!pres||!d2.isConnected||mode!=='edit'||deckEl.hidden) return;
    if((typeof isLogbook==='function'&&isLogbook())
       ||(typeof isStarboard==='function'&&isStarboard())) return;
    var layer=d2.closest('.annot-layer');
    if(!layer) return;
    var lr=layer.getBoundingClientRect(),dr=d2.getBoundingClientRect();
    if(!lr.height) return;
    var limit=lr.bottom-lr.height*0.04;
    if(a.fh>0) limit=Math.min(limit,dr.top+lr.height*a.fh/100);
    var ps=[].slice.call(tx2.children),n=0;
    for(var i=0;i<ps.length;i++){
      if(ps[i].getBoundingClientRect().bottom<=limit+1) n++; else break;
    }
    var r=bibRange(a),changed=false;
    if(n<ps.length){
      n=Math.max(1,n);   /* one at least, or the chain never ends */
      ps.slice(n).forEach(function(p){p.style.display='none';});
      if(a.bibN!==n){a.bibN=n;changed=true;}
      if(!r.next){
        if(changed) markDirty(true);
        bibContinue(r.si,a);
        return;
      }
    } else if(a.bibN!=null){
      delete a.bibN;changed=true;
      /* everything fits again: the slide made for the rest goes, when
         that is all there is on it */
      if(r.next&&r.next.sl.bibAuto&&bibOnlyCont(r.next.sl)){
        bibUncontinue(r.next);
        return;
      }
    }
    if(changed){
      markDirty(true);
      if(typeof refreshThumb==='function') try{refreshThumb(r.next?r.next.si:cur);}catch(e){}
    }
  }
  /* a slide holding nothing but a continuation and its title */
  function bibOnlyCont(sl){
    return (sl.annots||[]).every(function(x){
      return !x||(x.k==='text'&&(x.bib||x.bibTitle));});
  }
  /* the slide after the box's own: its title (with " (cont.)") and a box
     that continues the list where this one stops, where this one is */
  function bibContinue(si,a){
    var sl=pres.slides[si];
    if(!sl) return;
    var ns=emptySlide();
    if(sl.page) ns.page=sl.page;
    if(sl.sec) ns.sec=sl.sec;
    if(sl.bg) ns.bg=deep(sl.bg);
    ns.layout='blank';ns.bibAuto=1;ns.annots=[];
    var head=null;
    (sl.annots||[]).forEach(function(x){
      if(head||!x||x.k!=='text'||x.bib||x.hide||x.ph) return;
      if(x.style&&typeof isHeadingStyle==='function'&&isHeadingStyle(x.style)) head=x;
    });
    if(!head) (sl.annots||[]).forEach(function(x){
      if(!x||x.k!=='text'||x.bib||x.hide||x.ph||!String(x.text||'').trim()) return;
      if((x.y||0)<(a.y||0)&&(!head||(x.y||0)<(head.y||0))) head=x;
    });
    if(head){
      var h=deep(head);
      delete h.oid;delete h.lbl;delete h.html;delete h.lnk;
      cmpUnmark(h);cpsUnlinkBox(h);
      h.text=String(head.text||'').split('\n')[0].replace(/\s*\(cont\.\)\s*$/,'')
        +' (cont.)';
      h.bibTitle=1;
      ns.annots.push(h);
    }
    var b=deep(a);
    delete b.oid;delete b.lbl;delete b.bibN;delete b.lnk;
    cmpUnmark(b);cpsUnlinkBox(b);
    b.bibCont=1;
    ns.annots.push(b);
    pres.slides.splice(si+1,0,ns);
    if(typeof ensureSids==='function') ensureSids();
    if(typeof normSections==='function') normSections();
    markDirty();
    if(typeof renderFilm==='function') renderFilm();
    toast('The references run on onto slide '+(si+2)+', made for them',6000);
  }
  function bibUncontinue(b){
    var at=pres.slides.indexOf(b.sl);
    if(at<0) return;
    pres.slides.splice(at,1);
    if(cur>at) cur--;
    if(typeof normSections==='function') normSections();
    markDirty();
    if(typeof renderFilm==='function') renderFilm();
    toast('The references fit on one slide again',6000);
  }
  /* the footnote strip under a slide (the "footnotes" half): the
     references this slide cites, in the deck's own numbering */
  function citeFootFor(sl){
    if(!citeCfg().foot) return '';
    var map=citeOrder(),lib=bibLib(),seen={},out=[];
    /* a house style's entries, with its numbers or none */
    var st=citeCfg().style;
    if(typeof citeStyleHouse==='function'&&citeStyleHouse(st)){
      var lt=csLetters(st,Object.keys(map),lib),numd=citeStyleOf(st).kind==='num';
      citeTextsOf(sl).forEach(function(t){
        citeKeysIn(t).forEach(function(k){
          if(seen[k]||!lib[k]) return;
          seen[k]=1;
          out.push((numd?(map[k]||'?')+'. ':'')+csText(citeStyleEntry(st,lib[k],lt[k])));
        });
      });
      return out.join('   ');
    }
    citeTextsOf(sl).forEach(function(t){
      citeKeysIn(t).forEach(function(k){
        if(seen[k]) return;
        seen[k]=1;
        var ent=lib[k];
        if(!ent) return;
        out.push((citeCfg().style==='ay')?bibFormat(ent)
          :('['+(map[k]||'?')+'] '+bibFormat(ent)));
      });
    });
    return out.join('   ');
  }
  /* Where that strip stands on slide idx: its size, and its distance from
     the bottom edge, in percent of the page's height as the footer's are.
     Over the footer, or the name along the bottom, on a slide with one. */
  function citeFootAt(idx){
    var v=pres.foot,under=0;
    if(v&&String(v.text||'').trim()&&!(v.skipFirst&&idx===0))
      under=v.size==null?2:+v.size||2;
    if(/^b/.test(pzMark().at)) under=Math.max(under,2);
    return {size:1.8,bottom:under?2.4+under*1.2+0.6:1.2};
  }

  /* ---- The pane -------------------------------------------------------- */
  function showCitePane(on){
    var p=$('#citepane'); if(!p) return;
    if(on){paneShow('citepane');citePaneSync();}
    else paneHide('citepane');
  }
  /* the pane is the References pane: found, filtered to the sources used
     here or not, each read as its citation, its title or its key
     (23e-ref-pane.js) */
  function citePaneSync(){rpDraw();}
  /* the deck's style set: everything that cites is read again (the slide,
     the pane, and a logbook's citations and list of references) */
  function citeStyleSet(id){
    if(!pres) return;
    var lb=isLogbook(),of=pres,was=citeCfg().style,now=citeStyleOf(id).id,el;
    function put(st){
      pres.cite=pres.cite||{};
      if(st==='num') delete pres.cite.style; else pres.cite.style=st;
      if(lb) lbBibStyled(st===now?was:now);
      citePaneSync();
      /* the Style box follows an undo and a redo too */
      if(typeof lbCiteStyleShow==='function') lbCiteStyleShow();
    }
    /* In a logbook the marks and the list are the text's, and Ctrl+Z there
       is the text's own: the style is one step of it, list and all. */
    if(lb) lbFileBefore();
    put(now);
    markDirty();
    el=lb&&lbEditor();
    if(el&&was!==now) edSwitch(el,function(back){
      if(pres!==of) return;
      put(back?was:now);
      markDirty(true);histTyped();
    });
    if(lb) lbRerender(); else renderSlide();
    toast('References in '+citeStyleOf(citeCfg().style).name);
  }
  /* how a style reads, on a made-up article */
  var CITE_SAMPLE={type:'article',author:'Smith, Jane A. and Doe, John and Lee, Kim',
    title:'Sea ice in a warming world',journal:'Journal of Climate',volume:'33',
    number:'4',pages:'101--120',year:'2020',doi:'10.1000/xyz123'};
  function citeStylePreview(st){
    if(typeof citeStyleHouse!=='function'||!citeStyleHouse(st)) return null;
    var lib={smith2020:CITE_SAMPLE};
    return {mark:citeStyleMark(st,['smith2020'],{smith2020:1},lib,{},'').replace('⁣',''),
      html:citeStyleList(st,['smith2020'],lib)[0].html};
  }
  /* put a marker into the selected text box, which is the only place a
     citation can go */
  function citeInsert(key){
    /* in a logbook, where the caret was in the running text */
    if(typeof lbCiteInsert==='function'&&lbCiteInsert(key)){
      citePaneSync();toast('Cited');return;
    }
    var s=pres.slides[cur];
    var a=(s&&typeof selAnnot==='number')?(s.annots||[])[selAnnot]:null;
    if(!a||a.k!=='text'){
      toast('Select the text box to cite in first');
      return;
    }
    a.text=String(a.text||'')+(a.text?' ':'')+'[@'+key+']';
    if(a.html) a.html=String(a.html)+' [@'+key+']';
    markDirty();renderSlide();
    citePaneSync();   /* the pane's own column follows the Cite */
    toast('Cited');
  }
  function citeInsertBibBox(){
    var s=pres.slides[cur]; if(!s) return;
    s.annots=s.annots||[];
    s.annots.push({k:'text',x:8,y:20,w:84,h:70,size:1.9,bib:1,text:''});
    markDirty();
    setTool('select');
    var l=stage.querySelector('.annot-layer');
    if(l){renderAnnots(l,s);selectAnnot(l,s.annots.length-1);}
    toast('References box added');
  }
  /* A reference by hand. The fields a slide's list reads (bibFormat): who,
     the year, the title, where it appeared, and a DOI or a link. A new one
     names its key, which is what [@key] cites; an edited one keeps its key,
     so every citation of it still finds it. */
  function citeEditEntry(key){
    var lib=bibLib(),old=key?lib[key]:null;
    citeEntryForm(key,old,{taken:function(k){return !!lib[k];}},function(k,ent){
      /* an edited reference is written back where it is kept: the file's
         own, the project's .bib or the global references */
      var into=citeLibStep(function(){
        return key?citePutBack(key,ent):citeKeep(k,ent);});
      toast(key?'Reference saved':'Added [@'+k+']'
        +(into==='bib'||into==='project'?' to the project’s references'
          :into==='global'?' to the global references':''));
    });
  }
  /* The sources changed by `fn`: the citations and a logbook's list of
     references are read again. With the caret in a logbook's words Ctrl+Z
     is the words' own, so there the change is a step of theirs, list and
     all, as a change of style is (citeStyleSet). */
  function citeLibStep(fn){
    var lb=isLogbook(),of=pres,out,el,was,now;
    function kept(){return JSON.stringify([pres.bib||{},pres.bibg||null]);}
    if(lb){lbFileBefore();was=kept();}
    out=fn();
    if(lb) lbBibStyled(citeCfg().style);
    markDirty();
    el=lb&&lbEditor();
    now=el&&kept();
    if(el&&was!==now) edSwitch(el,function(back){
      if(pres!==of) return;
      var o=JSON.parse(back?was:now);
      pres.bib=o[0];
      if(o[1]) pres.bibg=o[1]; else delete pres.bibg;
      lbBibStyled(citeCfg().style);
      citePaneSync();
      markDirty(true);histTyped();
    });
    /* (a logbook's caret, and its words' own undo, stay where they are) */
    if(lb) lbRerender(); else renderSlide();
    citePaneSync();
    return out;
  }
  /* Writes a reference to where the file keeps it. A carried copy (a global
     reference this computer does not have) becomes the file's own. */
  function citePutBack(key,ent){
    var kind=(typeof bibSrcKind==='function')?bibSrcKind(key):'own';
    if(kind==='project'&&typeof projBibPut==='function'&&projBibPut(key,ent))
      return 'project';
    if(kind==='global'&&typeof rlPut==='function'){rlPut(key,ent);return 'global';}
    bibOf()[key]=ent;
    if(pres.bibg&&pres.bibg[key]) delete pres.bibg[key];
    return 'deck';
  }
  /* The form alone, for whatever the reference is kept in: the Citations
     pane keeps it in the file or its project, the References tab in Global,
     a project or a file. o.taken(k): whether a new key is already used where
     it would go; o.say: how a problem is reported. cb(key, entry). */
  function citeEntryForm(key,old,o,cb){
    /* the Add reference form (23d-cite-ui.js), with the fields the kind of
       source has, filled in from a DOI; used by everything that adds or
       edits a source */
    o=o||{};
    srcFormOpen({key:key||'',old:old||null,taken:o.taken},function(k,ent){cb(k,ent);});
  }
  /* the library as BibTeX, back out (what bibParse reads in) */
  function bibValue(v,f){
    var names=f==='author'||f==='editor',s=String(v);
    if(names) s=bibNamesCut(s).map(function(one){
      one=one.trim();
      return /^\{[^{}]*\}$/.test(one)?one:one.replace(/[{}]/g,'');}).join(' and ');
    else s=s.replace(/[{}]/g,'');
    /* what LaTeX would stop at; an address is read as it is */
    if(!/^(url|doi|eprint|file)$/.test(f||''))
      s=s.replace(/(^|[^\\])([&%#])/g,'$1\\$2');
    return BIB_OPEN+s+BIB_CLOSE;
  }
  /* Two entries for one work: the same DOI or, where either has none, the
     same title and year. */
  function bibDoiOf(e){
    return String((e&&e.doi)||'').trim().toLowerCase()
      .replace(/^https?:\/\/(dx\.)?doi\.org\//,'');}
  function bibSameWork(a,b){
    var x=bibDoiOf(a),y=bibDoiOf(b);
    if(x&&y) return x===y;
    function n(e,f){return String((e&&e[f])||'').toLowerCase().replace(/[^a-z0-9]+/g,'');}
    return n(a,'title')===n(b,'title')&&bibYear(a)===bibYear(b)
      &&(!!n(a,'title')||n(a,'author')===n(b,'author'));
  }
  /* Entries read from a file, against the library they are for. A key the
     library has for another work is never written over: the new one takes
     the key with a letter after it. A work already there under another key
     is left out. {put: [[key, entry]], said: what to tell} */
  function bibTake(lib,ents,name,bad){
    var put=[],moved=[],same=[],byDoi={},keys=Object.keys(ents),fresh=0;
    Object.keys(lib).forEach(function(k){
      var d=bibDoiOf(lib[k]);if(d) byDoi[d]=k;});
    keys.forEach(function(k){
      var e=ents[k],d=bibDoiOf(e),to=k,i;
      if(lib[k]&&!bibSameWork(lib[k],e)){
        for(i=0;i<26&&(lib[to]||ents[to]);i++) to=k+String.fromCharCode(97+i);
        moved.push([k,to]);
      } else if(!lib[k]&&d&&byDoi[d]){same.push([k,byDoi[d]]);return;}
      if(!lib[to]) fresh++;
      put.push([to,e]);
    });
    var n=keys.length,say='Read '+n+' source'+(n===1?'':'s')+(name?' from '+name:'');
    if(fresh!==n) say+=', '+fresh+' new';
    if(moved.length) say+='. '+moved.map(function(m){
      return m[0]+' was another source here, so the new one is '+m[1];}).join('; ');
    if(same.length) say+='. Already here: '+same.map(function(m){
      return m[0]+' (as '+m[1]+')';}).join(', ');
    if(bad) say+='. '+bad+' could not be read';
    return {put:put,said:say,ms:moved.length||same.length||bad?12000:6000};
  }
  /* any keys of any library: the pane exports what it lists */
  function citeBibText(keys,lib){
    lib=lib||bibOf();
    return (keys||Object.keys(lib)).slice().sort().filter(function(k){
      return !!lib[k];}).map(function(k){
      var e=lib[k]||{},fs=Object.keys(e).filter(function(f){
        return f!=='type'&&e[f]!=null&&String(e[f]).trim();});
      return '@'+(e.type||'misc')+BIB_OPEN+k+',\n'
        +fs.map(function(f){return '  '+f+' = '+bibValue(e[f],f);}).join(',\n')
        +'\n'+BIB_CLOSE;
    }).join('\n\n')+'\n';
  }
  function citeExportBib(keys,lib,name){
    lib=lib||bibOf();
    keys=(keys||Object.keys(lib)).filter(function(k){return !!lib[k];});
    var n=keys.length;
    if(!n){toast('No references to export yet');return;}
    var blob=new Blob([citeBibText(keys,lib)],{type:'application/x-bibtex'});
    var a=document.createElement('a');
    a.href=URL.createObjectURL(blob);
    a.download=spSafe(name||pres.name||'deck')+'.bib';
    a.click();
    setTimeout(function(){URL.revokeObjectURL(a.href);},2000);
    toast('Saved '+n+' source'+(n===1?'':'s')+' as '+a.download);
  }
  window.SemDeckBibText=function(){return citeBibText();};   /* test hook */
  function citeAddByDoi(){
    citeDoiAsk(function(ents){
      var lib=bibLib(),added=[],t=bibTake(lib,ents,'',0);
      t.put.forEach(function(p){
        if(!lib[p[0]]) added.push(p[0]);
        citeKeep(p[0],p[1]);
      });
      if(t.put.length) markDirty();
      renderSlide();citePaneSync();
      toast(added.length
        ?'Added '+added.map(function(k){return '[@'+k+']';}).join(', ')
        :t.put.length?'Already in your references. Its details were updated'
        :t.said.replace(/^Read [^.]*\. /,''),6000);
    });
  }
  /* the DOI asked for and looked up; cb(entries) with what came back,
     wherever it is to be kept */
  function citeDoiAsk(cb,say){
    say=say||toast;
    askText({title:'Add a reference by DOI',label:'The DOI, or a doi.org link',
      value:'',placeholder:'10.1038/s41586-020-2649-2',ok:'Look up'},
    function(raw){
    if(raw==null) return;
    var doi=String(raw).trim().replace(/^https?:\/\/(dx\.)?doi\.org\//i,'')
      .replace(/^doi:\s*/i,'');
    if(!/^10\.\d{4,9}\/\S+$/.test(doi)){
      say('Not a DOI: it should start "10." and have a slash',5000);
      return;
    }
    say('Asking doi.org');
    /* from the site too: doi.org answers any page */
    citeDoiBib(doi).then(function(text){
      var got=bibParse(text);
      if(!Object.keys(got.entries).length){
        say('No details found for that DOI. Check it, or type them in');return;}
      cb(got.entries);
    }).catch(function(e){
      say(citeNetSay(e),6000);
    });
    });
  }
  /* A .bib from this computer, read for whoever asked: `to` gets (text,
     name); with none, it goes to the Citations pane's import
     (citeImportText). Every caller sets it, so a picker closed unanswered
     leaves nothing set for the next one. */
  /* a lookup that failed, in words: with no network the browser says only
     "Failed to fetch" */
  function citeNetSay(e){
    var m=String((e&&e.message)||e||'');
    /* the local app's own lookup says "could not reach doi.org" and the
       system's reason after it */
    return /fetch|network|load failed|could not reach|timed out/i.test(m)
      ||navigator.onLine===false
      ?'Could not reach doi.org. Check your connection, or type the details in'
      :'The DOI could not be looked up: '+m;
  }
  var citeFileTo=null;
  function citeFilePick(to){
    citeFileTo=to||null;
    var fi=$('#bibfile');
    if(fi){fi.value='';fi.click();}
  }
  function citeImportText(text,name){
    var got=bibParse(text);
    var keys=Object.keys(got.entries);
    if(!keys.length){
      toast('No BibTeX entries in '+(name||'that file'));
      return 0;
    }
    var t=bibTake(bibLib(),got.entries,name||'the file',got.bad);
    t.put.forEach(function(p){citeKeep(p[0],p[1]);});
    markDirty();renderSlide();citePaneSync();
    toast(t.said,t.ms);
    return keys.length;
  }
  function citeBoot(){
    var fi=$('#bibfile');
    if(fi) fi.addEventListener('change',function(){
      var f=this.files&&this.files[0];
      this.value='';
      var to=citeFileTo;citeFileTo=null;
      if(!f) return;
      APP.fileText(f).then(function(t){
        if(to) to(t,f.name); else citeImportText(t,f.name);})
        .catch(function(e){
          (to&&typeof rlSay==='function'?rlSay:toast)('Could not read '+f.name
            +': '+((e&&e.message)||e));});
    });
    window.SemDeckCite={parse:bibParse,format:bibFormat,short:bibShort,
      order:citeOrder,subst:citeSubst,keys:citeKeysIn,list:bibListText,
      missing:citeMissing,pane:showCitePane,importText:citeImportText};
  }
