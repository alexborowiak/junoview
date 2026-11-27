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
  function bibUnbrace(s){
    var t=String(s||'').trim();
    while(/^\{[\s\S]*\}$/.test(t)||/^"[\s\S]*"$/.test(t))
      t=t.slice(1,-1).trim();
    /* the TeX that actually turns up in a title */
    t=t.replace(/\\&/g,'&').replace(/\\%/g,'%').replace(/\\\$/g,'$')
      .replace(/\\_/g,'_').replace(/\{\\"([aouAOU])\}/g,'$1')
      .replace(/\\['`^"~=.]\{?([A-Za-z])\}?/g,'$1')
      .replace(/[{}]/g,'').replace(/~/g,' ')
      .replace(/\s+/g,' ').trim();
    return t;
  }
  function bibParse(text){
    var src=String(text||''),out={},bad=0,i=0;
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
      if(end<0){bad++;break;}
      var body=src.slice(open+1,end);
      i=end+1;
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
        ent[name]=bibUnbrace(p.slice(eq+1));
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
    return raw.split(/\s+and\s+/i).map(function(one){
      var s=one.trim();
      if(s.indexOf(',')>=0) return s.split(',')[0].trim();
      var bits=s.split(/\s+/);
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
    return bits.join('. ')+'.';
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
    var map={},n=0;
    /* a logbook's running text first, section by section */
    if(typeof lbCiteTexts==='function') lbCiteTexts().forEach(function(t){
      citeKeysIn(t).forEach(function(k){if(!(k in map)) map[k]=++n;});
    });
    (pres.slides||[]).forEach(function(sl,i){
      if(typeof slideIsAlt==='function'&&slideIsAlt(i)) return;
      citeTextsOf(sl).forEach(function(t){
        citeKeysIn(t).forEach(function(k){
          if(!(k in map)) map[k]=++n;
        });
      });
    });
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
      delete h.oid;delete h.lbl;delete h.html;delete h.lnk;delete h.cmp;
      h.text=String(head.text||'').split('\n')[0].replace(/\s*\(cont\.\)\s*$/,'')
        +' (cont.)';
      h.bibTitle=1;
      ns.annots.push(h);
    }
    var b=deep(a);
    delete b.oid;delete b.lbl;delete b.bibN;delete b.lnk;delete b.cmp;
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
    toast('The references fit on one slide again: the slide made for the '
      +'rest is gone',6000);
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
    pres.cite=pres.cite||{};
    if(id==='num') delete pres.cite.style; else pres.cite.style=citeStyleOf(id).id;
    markDirty();
    if(typeof isLogbook==='function'&&isLogbook()){
      var tx=(typeof lbTx==='function')?lbTx():null;
      if(tx&&typeof lbCiteDecorate==='function') lbCiteDecorate(tx);
      if(typeof lbBibRefresh==='function') lbBibRefresh();
    }
    renderSlide();
    citePaneSync();
    var ls=$('#lb-cite-style');
    if(ls&&ls.value!==citeCfg().style) ls.value=citeCfg().style;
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
      var into=key?citePutBack(key,ent):citeKeep(k,ent);
      markDirty();renderSlide();citePaneSync();
      toast((key?'Reference saved':('Added — cite it as [@'+k+']'))
        +(into==='bib'||into==='project'?' (in the project’s references file)'
          :into==='global'?' (in the global references)':''));
    });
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
    /* the Add source form (23d-cite-ui.js), with the fields the kind of
       source has, filled in from a DOI; used by everything that adds or
       edits a source */
    o=o||{};
    srcFormOpen({key:key||'',old:old||null,taken:o.taken},function(k,ent){cb(k,ent);});
  }
  /* the library as BibTeX, back out (what bibParse reads in) */
  function bibValue(v){
    return BIB_OPEN+String(v).replace(/[{}]/g,'')+BIB_CLOSE;
  }
  /* any keys of any library: the pane exports what it lists */
  function citeBibText(keys,lib){
    lib=lib||bibOf();
    return (keys||Object.keys(lib)).slice().sort().filter(function(k){
      return !!lib[k];}).map(function(k){
      var e=lib[k]||{},fs=Object.keys(e).filter(function(f){
        return f!=='type'&&e[f]!=null&&String(e[f]).trim();});
      return '@'+(e.type||'misc')+BIB_OPEN+k+',\n'
        +fs.map(function(f){return '  '+f+' = '+bibValue(e[f]);}).join(',\n')
        +'\n'+BIB_CLOSE;
    }).join('\n\n')+'\n';
  }
  function citeExportBib(keys,lib,name){
    lib=lib||bibOf();
    keys=(keys||Object.keys(lib)).filter(function(k){return !!lib[k];});
    var n=keys.length;
    if(!n){toast('No sources to export yet');return;}
    var blob=new Blob([citeBibText(keys,lib)],{type:'application/x-bibtex'});
    var a=document.createElement('a');
    a.href=URL.createObjectURL(blob);
    a.download=(name||pres.name||'deck')+'.bib';
    a.click();
    setTimeout(function(){URL.revokeObjectURL(a.href);},2000);
    toast('Saved '+n+' source'+(n===1?'':'s')+' as '+a.download);
  }
  window.SemDeckBibText=function(){return citeBibText();};   /* test hook */
  function citeAddByDoi(){
    citeDoiAsk(function(ents){
      var keys=Object.keys(ents);
      var lib=bibLib(),added=[];
      keys.forEach(function(k){
        if(!lib[k]) added.push(k);
        citeKeep(k,ents[k]);
      });
      markDirty();renderSlide();citePaneSync();
      toast(added.length
        ?('Added '+added.join(', ')+' — cite it as [@'+added[0]+']')
        :'Already in the library; the entry was refreshed',6000);
    });
  }
  /* the DOI asked for and looked up; cb(entries) with what came back,
     wherever it is to be kept */
  function citeDoiAsk(cb,say){
    say=say||toast;
    askText({title:'Add a reference by DOI',label:'The DOI, or a doi.org link',
      value:'',placeholder:'10.1038/s41586-020-2649-2',ok:'Look it up'},
    function(raw){
    if(raw==null) return;
    var doi=String(raw).trim().replace(/^https?:\/\/(dx\.)?doi\.org\//i,'')
      .replace(/^doi:\s*/i,'');
    if(!/^10\.\d{4,9}\/\S+$/.test(doi)){
      say('That does not look like a DOI — they start "10." and '
        +'then a slash',5000);
      return;
    }
    say('Asking doi.org');
    /* from the site too: doi.org answers any page */
    citeDoiBib(doi).then(function(text){
      var got=bibParse(text);
      if(!Object.keys(got.entries).length){
        say('doi.org sent nothing this could read');return;}
      cb(got.entries);
    }).catch(function(e){
      say('DOI lookup failed: '+((e&&e.message)||e),6000);
    });
    });
  }
  /* A .bib from this computer, read for whoever asked: `to` gets (text,
     name); with none, it goes to the Citations pane's import
     (citeImportText). Every caller sets it, so a picker closed unanswered
     leaves nothing set for the next one. */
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
    var lib=bibLib(),fresh=0;
    keys.forEach(function(k){
      if(!lib[k]) fresh++;
      citeKeep(k,got.entries[k]);
    });
    markDirty();renderSlide();citePaneSync();
    toast('Read '+keys.length+' entr'+(keys.length===1?'y':'ies')
      +' from '+(name||'the file')+(fresh!==keys.length
        ?(' ('+fresh+' new)'):'')
      +(got.bad?(' — '+got.bad+' could not be read'):''),6000);
    return keys.length;
  }
  function citeBoot(){
    var b=$('#dsg-cites');
    if(b) b.addEventListener('click',function(){
      var p=$('#citepane');showCitePane(!p||p.hidden);});
    var cl=$('#citepane-close');
    if(cl) cl.addEventListener('click',function(){showCitePane(false);});
    var fi=$('#bibfile');
    if(fi) fi.addEventListener('change',function(){
      var f=this.files&&this.files[0];
      this.value='';
      var to=citeFileTo;citeFileTo=null;
      if(!f) return;
      f.text().then(function(t){
        if(to) to(t,f.name); else citeImportText(t,f.name);})
        .catch(function(e){
          (to&&typeof rlSay==='function'?rlSay:toast)('Could not read '+f.name
            +': '+((e&&e.message)||e));});
    });
    window.SemDeckCite={parse:bibParse,format:bibFormat,short:bibShort,
      order:citeOrder,subst:citeSubst,keys:citeKeysIn,list:bibListText,
      missing:citeMissing,pane:showCitePane,importText:citeImportText};
  }
