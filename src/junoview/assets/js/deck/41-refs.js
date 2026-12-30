/* 41-refs.js: \label and \ref across a project. Part of the deck editor's
   single IIFE (see 00-page.js); it does not parse on its own. Its only
   load-time code is refBoot(), called from the boot sequence (99-boot.js). */
  /* ---- \ref and Insert reference across the project ----
     References like LaTeX's, to anything numbered in any file of the
     project.
     What is stored is the token, as with a citation: `\ref{fig:ice}`,
     `\eqref`, `\autoref`, `\cref`/`\Cref` and `\nameref` (starred forms and
     lists `\cref{a,b}` too, a `~` before one being a no-break space) stay
     in the words. What they read ("3", "(2)", "Figure 3 in Methods") is
     worked out where the words are drawn (figSubst, the one funnel) and
     never written back. A number in the stored words would go stale.
     A reference points at a label, kept on the thing itself:
       - a figure or a table with a numbered caption: `a.lbl`, and its
         `cap` id is a name too, so a read-only member's figure can be
         referred to by it;
       - an equation (a maths box, a paragraph of a text box or a logbook
         holding "$$...$$"): `a.lbl` or the paragraph's `lbl`. One with a
         label is numbered, and so is one that says so (`eqn`);
       - a logbook heading (h1-h3): the paragraph's `lbl`;
       - a slide of a presentation: `sl.lbl` (`sl.label` is the name of a
         version, and taken).
     A label is names separated by spaces, the one in use first: renaming
     adds a name in front and the old ones keep resolving. A `\label{x}`
     typed in the words is lifted onto what it names and never shown.
     The index (refIndex) walks every member of the project the file on
     screen belongs to (the open file from the live deck, the others from
     their saved words, each memoised on what it was read from) and
     answers a name with what it points at, this file first. */
  var REF_LBL='[A-Za-z0-9:._/+-]{1,64}';
  /* and the page a target is on: \pageref "4", cleveref's \cpageref "page
     4" and \Cpageref "Page 4" */
  var REF_CMDS='ref|eqref|autoref|cref|Cref|nameref|pageref|cpageref|Cpageref';
  var REF_RE=new RegExp('(~?)\\\\('+REF_CMDS+')\\*?\\x7b('+REF_LBL
    +'(?:\\s*,\\s*'+REF_LBL+')*)\\x7d','g');
  var LABEL_RE=new RegExp('\\\\label\\x7b('+REF_LBL+')\\x7d','g');
  /* the part typed so far: names and commas, a space after a comma
     allowed (`\cref{a, b}` is how LaTeX is usually written), none after
     a name -- a space there ends the token */
  var REF_TYPING=new RegExp('\\\\('+REF_CMDS+'|label|cite[a-z]*)\\*?\\x7b'
    +'((?:[^\\x7d\\s\\\\,]*\\s*,\\s*)*[^\\x7d\\s\\\\,]*)$');
  var REF_TYPING_AT=/\[@([^\]\s;]*)$/;
  var REF_NAME=new RegExp('^'+REF_LBL+'$');
  /* the words a kind is called in a reference: \cref's, then \Cref's
     and \autoref's, singular and plural */
  var REF_KW={figure:['fig.','figs.','Figure','Figures'],
    table:['table','tables','Table','Tables'],
    equation:['eq.','eqs.','Equation','Equations'],
    listing:['lst.','lsts.','Listing','Listings'],   /* listings */
    section:['section','sections','Section','Sections'],
    slide:['slide','slides','Slide','Slides']};
  var REF_PFX={figure:'fig:',table:'tab:',equation:'eq:',section:'sec:',
    slide:'slide:',listing:'lst:'};
  var REF_KIND_WORD={figure:'Figures',table:'Tables',equation:'Equations',
    section:'Sections',slide:'Slides',listing:'Listings'};
  /* a token of ours in these words: a figure number, a citation, a
     reference or a label (the editor opens such a box as its tokens and
     draws them again when it is left). Includes every \cite* command, as
     CITE_RE draws them (natbib's \citep, \citet, \citeauthor...), so a box
     opened with one as its number does not store "[1]" on its first
     edit. */
  function tokHas(s){
    s=String(s||'');
    return s.indexOf('\x7bfig')>=0||s.indexOf('[@')>=0
      ||(typeof valHas==='function'&&valHas(s))
      ||/\\(cite[a-z]*|ref|eqref|autoref|cref|Cref|nameref|pageref|cpageref|Cpageref|label)\b/.test(s);
  }

  /* Part of a token's own letters, at `st` for `ln`: a figure's name in
     \autoref{fig:a-round-thing} is not words on the slide, and changing
     it would break the reference. A match holding the whole token is what
     was asked for, and is not one of these. */
  function tokInside(t,st,ln){
    var re=/\\[a-zA-Z]+\*?\x7b[^\x7b\x7d]*\x7d|\[@[^\]\s][^\]]*\]|\x7b\x7b[^\x7b\x7d]*\x7d\x7d|\x7bfig[^\x7d]*\x7d/g;
    var m,e=st+ln;
    t=String(t||'');
    while((m=re.exec(t))&&m.index<e){
      var z=m.index+m[0].length;
      if(z<=st||(st<=m.index&&e>=z)) continue;
      if(m[0].charAt(0)!=='\\'||tokHas(m[0])) return true;
    }
    return false;
  }

  /* ---- NAMES ------------------------------------------------------------ */
  /* a label's names, the one in use first, at most eight */
  function refNames(v){
    var out=[];
    String(v||'').split(/\s+/).forEach(function(n){
      if(n&&REF_NAME.test(n)&&out.indexOf(n)<0&&out.length<8) out.push(n);});
    return out;
  }
  /* a label with `name` as its name in use; the others still answer */
  function refNamesPut(v,name){
    var ns=refNames(v).filter(function(n){return n!==name;});
    ns.unshift(name);
    return ns.slice(0,8).join(' ');
  }
  /* the words a new label is made of: the first four, ASCII and lower
     case, with no token, no maths markup and no "Figure {fig}." */
  function refSlugWords(t){
    t=String(t||'');
    if(t.indexOf('<')>=0) t=t.replace(/<[^>]*>/g,' ');
    t=t.replace(/^\s*(Figure|Table|Fig\.?)\s*\x7bfig\x7d[.:]?\s*/i,'')
      .replace(/\x7bfig(:[A-Za-z0-9_]+)?\x7d/g,' ')
      .replace(/\\[A-Za-z]+\*?(\x7b[^\x7d]*\x7d)?/g,' ')
      .replace(/\[@[^\]]*\]/g,' ');
    try{t=t.normalize('NFKD');}catch(e){}
    var w=t.toLowerCase().replace(/[^\x00-\x7f]/g,'').match(/[a-z0-9]+/g)||[];
    return w.slice(0,4).join('-');
  }
  /* prefix + slug, at most 32 characters; the first text with words in
     it wins, then "untitled" */
  function refSlug(prefix,texts){
    var w='';
    for(var i=0;i<(texts||[]).length&&!w;i++) w=refSlugWords(texts[i]);
    if(!w) w='untitled';
    w=w.slice(0,Math.max(4,32-prefix.length)).replace(/-+$/,'');
    return prefix+w;
  }
  /* `name`, or name-2, name-3... when the project already has it */
  function refUnique(name,taken){
    taken=taken||{};
    if(!taken[name]) return name;
    for(var k=2;k<1000;k++){
      var suf='-'+k,base=name.slice(0,32-suf.length).replace(/-+$/,'');
      if(!taken[base+suf]) return base+suf;
    }
    return name+'-'+Date.now().toString(36);
  }
  /* whether "Figure 3" needs its word: not after "Figure", "Fig.", "Table",
     "Slide", "Equation" or "Section" (or their plurals, a `~` between), nor
     after a reference and ", " or " and ". There the number alone reads
     right, so \ref goes in instead of \autoref. */
  function refWordNeeded(before){
    var t=String(before||'').replace(/[\s~\xa0]+$/,'');
    if(/\b(fig(ure)?s?|tables?|tabs?|slides?|equations?|eqs?|sections?|secs?)\.?$/i.test(t))
      return false;
    if(/\\(ref|autoref|cref|Cref|eqref|nameref)\*?\x7b[^\x7d]*\x7d\s*(,|and)$/.test(t))
      return false;
    return true;
  }

  /* ---- What a reference reads ------------------------------------------ */
  /* a target's words as they read: a title "About \autoref{fig:ice}" or a
     box citing \citep{smith2020} is "About Figure 1", "Words [1]", in a
     \nameref, the typing list and Insert reference. One level deep: a
     reference in the words of what those point at is taken out, so two
     titles naming each other end. (The words are kept with their tokens:
     the index is built inside refBusy, where nothing is looked up.) */
  var refWordsDeep=0;
  function refStripToks(w){
    return String(w||'').replace(new RegExp(REF_RE.source,'g'),' ')
      .replace(/\\cite[a-z]*\*?(\[[^\]]*\])*\x7b[^\x7d]*\x7d/g,' ')
      .replace(/\[@[^\]]*\]/g,' ').replace(/\s+/g,' ').trim();
  }
  function refWords(t){
    var w=String((t&&t.words)||'');
    if(w.indexOf('\\')<0&&w.indexOf('[@')<0) return w;
    if(refWordsDeep||refBusy) return refStripToks(w);
    refWordsDeep++;
    try{
      if(typeof citeSubst==='function') w=citeSubst(w);
      w=refSubst(w,null);
    }finally{refWordsDeep--;}
    return refStripToks(w);
  }
  /* an equation's number as it is drawn beside it, "(2)", "[2.1]" */
  function refEqDrawn(t){return t.say||('('+t.n+')');}
  /* one target, as `cmd` says it */
  function refOne(cmd,t){
    if(t&&t.unplaced) return t.words+' (not placed yet)';   /* unplaced */
    var k=t.kind,n=t.n,sec=(k==='section');
    var tw=(sec||cmd==='nameref')?refWords(t):'';
    /* a numbered heading is referred to by its number, as LaTeX's sections
       are; an unnumbered one by its words */
    var q=sec?(t.sn||('‘'+tw+'’')):'';
    if(cmd==='nameref'){
      if(k==='equation') return refEqDrawn(t);
      if(sec) return tw;
      return tw||((REF_KW[k]||REF_KW.figure)[2]+' '+n);
    }
    if(cmd==='ref') return sec?q:String((k==='equation'&&t.no)||n);
    /* in brackets, whatever is referred to (an equation's own say them),
       but a heading with no number, which is its words in quotes */
    if(cmd==='eqref'){
      if(sec&&!t.sn) return q;
      var qv=sec?q:(k==='equation'?refEqDrawn(t):String(n));
      return /^[(\[]/.test(qv)?qv:'('+qv+')';
    }
    var num=sec?q:(k==='equation'?refEqDrawn(t):String(n));
    return (REF_KW[k]||REF_KW.figure)[cmd==='cref'?0:2]+' '+num;
  }
  /* the next number of a heading of style `st` (h1, h2, h3) on the counters
     `c`: "2", "2.1", "2.1.3" */
  function refHeadNo(c,st){
    var lv=+String(st||'').charAt(1);
    if(!(lv>=1&&lv<=3)) return '';
    c[lv-1]++;
    for(var k=lv;k<3;k++) c[k]=0;
    return c.slice(0,lv).join('.');
  }
  /* "a and b", "a, b and c" */
  function refAnd(parts){
    if(parts.length<2) return parts.join('');
    return parts.slice(0,-1).join(', ')+' and '+parts[parts.length-1];
  }
  /* numbers of one kind: sorted, three or more in a row "1 to 3" */
  function refNumList(ns,wrap){
    var v=ns.slice().sort(function(a,b){return a-b;}).filter(function(x,i,a){
      return i===0||x!==a[i-1];});
    var out=[],i=0;
    while(i<v.length){
      var j=i;
      while(j+1<v.length&&v[j+1]===v[j]+1) j++;
      if(j-i>=2){out.push(wrap(v[i])+' to '+wrap(v[j]));i=j+1;continue;}
      out.push(wrap(v[i]));i++;
    }
    if(out.length===1) return out[0];
    return refAnd(out);
  }
  /* a run of targets of one kind in one file */
  function refGroup(cmd,ts,here,short){
    var t=ts[0],k=t.kind;
    var where=(here!=null&&t.file&&t.file!==here)
      ?' in '+((short&&short[t.file])||t.file):'';
    if(ts.length===1) return refOne(cmd,t)+where;
    var body;
    if(cmd==='nameref'||k==='section')
      body=refAnd(ts.map(function(x){
        return refOne(cmd==='nameref'?'nameref':'ref',x);}));
    else {
      var par=(cmd==='eqref')||(k==='equation'&&cmd!=='ref');
      /* n is the order; what is said is the equation's own number */
      var byN={};
      if(k==='equation') ts.forEach(function(x){byN[x.n]=x;});
      body=refNumList(ts.map(function(x){return x.n;}),
        function(n){
          var x=byN[n];
          return x?(par?refEqDrawn(x):String(x.no||n))
            :(par?('('+n+')'):String(n));});
    }
    var kw='';
    if(cmd==='cref'||cmd==='Cref'||cmd==='autoref')
      kw=(REF_KW[k]||REF_KW.figure)[cmd==='cref'?1:3]+' ';
    return kw+body+where;
  }
  /* ---- The page a target is on ----
     In a presentation a target's page is its slide's number. In a logbook
     an object's page is the page it is placed on, and a paragraph's (a
     heading, an equation) is where the layout puts it. The column being
     typed in is asked where each paragraph starts (lbParaPages), another
     section is asked for its own laid-out pages (lbLayoutOf), and a
     logbook that is not on screen is estimated from the words before it,
     as the contents page does for a page it has not laid out. */
  function refIsPage(cmd){
    return cmd==='pageref'||cmd==='cpageref'||cmd==='Cpageref';}
  var refPagesMemo=null;
  function refLivePages(tx){
    var len=String(tx.textContent||'').length,now=Date.now(),m=refPagesMemo;
    if(m&&m.tx===tx&&m.len===len&&now-m.at<400) return m.pp;
    var pp=null;
    try{pp=(typeof lbParaPages==='function')?lbParaPages(tx):null;}catch(e){pp=null;}
    refPagesMemo={tx:tx,len:len,at:now,pp:pp};
    return pp;
  }
  function refPageOf(t){
    if(!t) return 0;
    var L=t.loc||{};
    if(pres&&t.file===pres.name&&typeof isLogbook==='function'&&isLogbook()
       &&L.sec!=null&&L.pi!=null){
      try{
        /* the section's layout as the last settle found it -- the live
           column's included: the settle stores each paragraph's page
           before it relabels, and before the count of pages is put right,
           which lbParaPages would clamp a pushed paragraph to */
        var lc=(typeof lbCache!=='undefined'&&lbCache)?lbCache[L.sec]:null;
        if(lc&&lc.of===pres&&lc.pp&&lc.pp[L.pi]!=null&&typeof lbRunOf==='function')
          return lbRunOf(L.sec).at+lc.pp[L.pi]+1;
        var tx=(typeof lbTx==='function')?lbTx():null;
        if(tx&&tx._lbKey===L.sec){
          var pp=refLivePages(tx);
          if(pp&&pp[L.pi]!=null) return pp[L.pi]+1;
        } else if(!(typeof lbMeasuring!=='undefined'&&lbMeasuring)
                  &&typeof lbLayoutOf==='function'&&typeof lbRunOf==='function'){
          var run=lbRunOf(L.sec),lay=lbLayoutOf(L.sec),p2=(lay&&lay.pp)||[];
          if(p2[L.pi]!=null)
            return run.at+Math.min(Math.max(0,run.n-1),p2[L.pi])+1;
        }
      }catch(e){}
    }
    return t.pg||0;
  }
  /* and the number that page shows: a logbook's pages may be numbered i, ii
     or from a number of their own (lbPageNoIn) */
  function refPageNo(t,n){
    if(!t||!(n>0)) return {text:'',r:0};
    if(pres&&t.file===pres.name)
      return (typeof isLogbook==='function'&&isLogbook())
        ?lbPageNoOf(n-1):{text:String(n),r:0};
    return (t.pt&&t.pg===n)?t.pt:{text:String(n),r:0};
  }
  /* `\pageref{a,b}`: the pages, by file */
  function refPageFormat(cmd,hits,here,short){
    var out=[],i=0;
    while(i<hits.length){
      var h=hits[i];
      if(!h.t){out.push(refMissWords(h));i++;continue;}
      var j=i+1;
      while(j<hits.length&&hits[j].t&&hits[j].t.file===h.t.file) j++;
      /* pages in two numberings are two ranges: "iii, iv and 1" */
      var by={},ps=hits.slice(i,j).map(function(x){
        var n=refPageOf(x.t);
        if(!(n>0)) return 0;
        var no=refPageNo(x.t,n);
        n+=no.r*1e6;by[n]=no.text;
        return n;}).filter(function(n){return n>0;});
      var body=ps.length?refNumList(ps,function(n){return by[n];}):'?';
      var many=ps.length>1&&body.indexOf(' ')>=0;
      var kw=cmd==='cpageref'?(many?'pages ':'page ')
        :cmd==='Cpageref'?(many?'Pages ':'Page '):'';
      var where=(here!=null&&h.t.file&&h.t.file!==here)
        ?' in '+((short&&short[h.t.file])||h.t.file):'';
      out.push(kw+body+where);
      i=j;
    }
    return refAnd(out);
  }
  /* a name that leads nowhere says so, with no backslash in it */
  function refMissWords(h){
    if(h.miss==='unplaced') return '['+h.file+' is not placed yet]';   /* unplaced */
    if(h.miss==='nonum') return '['+h.name+' has no numbered caption]';
    if(h.miss==='unread') return '['+h.name+': '+(h.short||h.file||'a file')
      +' could not be read]';
    return '[missing '+h.name+']';
  }
  /* what `\cmd{a,b,...}` reads: hits are {name, t} or {name, miss} */
  function refFormat(cmd,hits,here,short){
    if(refIsPage(cmd)) return refPageFormat(cmd,hits,here,short);
    var out=[],i=0;
    while(i<hits.length){
      var h=hits[i];
      if(!h.t){out.push(refMissWords(h));i++;continue;}
      var j=i+1;
      while(j<hits.length&&hits[j].t&&hits[j].t.kind===h.t.kind
            &&hits[j].t.file===h.t.file) j++;
      out.push(refGroup(cmd,hits.slice(i,j).map(function(x){return x.t;}),
        here,short));
      i=j;
    }
    return refAnd(out);
  }
  /* where the maths is in a text: [start, end) of each $...$, $$...$$,
     \(...\) and \[...\] */
  function refMathsRanges(s){
    s=String(s||'');
    var out=[],i=0,open='',at=0;
    while(i<s.length){
      var c=s.charAt(i),nx=s.charAt(i+1);
      if(c==='\\'){
        if(!open&&(nx==='('||nx==='[')){open=(nx==='(')?')':']';at=i;i+=2;continue;}
        if((open===')'||open===']')&&nx===open){out.push([at,i+2]);open='';i+=2;continue;}
        i+=2;continue;
      }
      if(c==='$'){
        if(nx==='$'){
          if(!open){open='$$';at=i;i+=2;continue;}
          if(open==='$$'){out.push([at,i+2]);open='';i+=2;continue;}
        }
        if(!open){open='$';at=i;i++;continue;}
        if(open==='$'){out.push([at,i+1]);open='';i++;continue;}
      }
      i++;
    }
    return out;
  }
  /* a name looked up: what it points at, or why nothing */
  function refLook(I,name,cmd){
    var ts=I&&I.byName[name];
    if(ts&&ts.length){
      var t=ts[0];
      if(t.unplaced) return {name:name,t:null,miss:'unplaced',file:t.words};
      if(!t.n&&t.kind!=='section'&&!refIsPage(cmd))
        return {name:name,t:null,miss:'nonum'};
      return {name:name,t:t};
    }
    var un=(I&&I.unread)||[];
    return {name:name,t:null,miss:un.length?'unread':'missing',file:un[0]||'',
      short:un[0]&&I.short?I.short[un[0]]:''};
  }
  /* The substitution, on figSubst's funnel: every reference in `t` as
     what it reads (inside maths as \text{...}, which MathJax sets as
     words), and a \label left in the words taken out. `I` is the index,
     for a caller that has one. `html`: `t` is markup, so the words go in
     escaped -- they are plain words (a caption's "a &lt; b" is "a < b"
     by now), and put into markup as they are they were tags: a caption
     holding an escaped <img onerror> ran it in a box that referred to it
     by \nameref, once that box was edited. */
  var refBusy=false;
  function refSubst(t,a,I,html){
    t=String(t==null?'':t);
    if(t.indexOf('\\')<0||refBusy) return t;
    var re=new RegExp(REF_RE.source,'g');
    var esc1=function(w){
      return html?String(w).replace(/&/g,'&amp;').replace(/</g,'&lt;')
        .replace(/>/g,'&gt;').replace(/"/g,'&quot;'):w;};
    if(re.test(t)){
      re.lastIndex=0;
      var rs=refMathsRanges(t);
      t=t.replace(re,function(all,tl,cmd,lst,off){
        I=I||refIndex();
        var hits=lst.split(',').map(function(n){return refLook(I,n.trim(),cmd);});
        var w=refFormat(cmd,hits,I.here,I.short||{});
        var inM=rs.some(function(r){return off>=r[0]&&off<r[1];});
        if(inM) return (tl||'')+'\\text\x7b'
          +esc1(w.replace(/[\\\x7b\x7d$%#&_^~]/g,' '))+'\x7d';
        return (tl?'\xa0':'')+esc1(w);
      });
    }
    /* the labels on a multi-line equation's lines stay, for MathJax's
       pre-filter to number (refMjPre) */
    if(t.indexOf('\\label')>=0) t=refStripOutside(t);
    return t;
  }
  /* a reference token explained, for its atom: what it reads, its
     tooltip ("Figure 3 in Methods · fig:ice") and whether it misses */
  function refExplain(raw,I){
    var m=new RegExp(REF_RE.source).exec(String(raw||''));
    if(!m) return {show:String(raw||''),title:'',miss:true};
    I=I||refIndex();
    var hits=m[3].split(',').map(function(n){return refLook(I,n.trim(),m[2]);});
    var show=(m[1]?'\xa0':'')+refFormat(m[2],hits,I.here,I.short||{});
    var pg=refIsPage(m[2]);
    var title=hits.map(function(h){
      if(!h.t) return refMissWords(h);
      var w=(h.t.file&&h.t.file!==I.here)
        ?' in '+((I.short&&I.short[h.t.file])||h.t.file):'';
      return (pg?refThing(h.t)+', page '+(refPageNo(h.t,refPageOf(h.t)).text||'?')
        :refOne('autoref',h.t))+w+', '+h.name;
    }).join('; ');
    return {show:show,title:title,
      miss:hits.some(function(h){return !h.t;})};
  }

  /* ---- What a page counts from the rest of its file ----
     A citation's number, a figure's, an equation's, what a reference or a
     named value reads, a list of sources, a slide number box: they change
     with the other pages, while the page itself stays as it was. What
     they read now, as text, is part of the key of everything kept of a
     page: its thumbnail (filmThumbKey, 55), its picture in the scrolling
     column (svSig, 54b), a logbook section's layout (lbSigOf, 57h). So
     each is made again when one of them differs, and only then. */
  var NUM_TOK=new RegExp('\\[@[^\\]"]+\\]|\\\\[a-zA-Z]+\\*?\\x7b[^\\x7b\\x7d"]*\\x7d'
    +'|\\x7bfig(?::[A-Za-z0-9_]+)?\\x7d|\\x7b\\x7b[^\\x7b\\x7d"]*\\x7d\\x7d','g');
  /* whether a slide, as text, holds any of them */
  var NUM_ANY=new RegExp('\\[@|\\\\\\\\[a-zA-Z]|\\x7bfig|\\x7b\\x7b'
    +'|"(?:bib|eqn|lbl)":|"role":"num"|data-(?:eqn|lbl)=');
  /* the file's citations and figures in order, counted once for a pass
     over its pages */
  var numsMemo=null;
  function numsFresh(){numsMemo=null;}
  function numsNow(k){
    var m=numsMemo;
    if(!m||m.gen!==deckGen||m.of!==pres) m=numsMemo={gen:deckGen,of:pres};
    if(!m[k]) m[k]=k==='by'?new Map():k==='cite'?citeOrder()
      :figNumbersOf(pres,false,true);
    return m[k];
  }
  /* what the tokens in `t` (words, markup, or a slide as text) read.
     `flat`: but for page numbers, which wait for the layout */
  function numsIn(t,flat){
    var out=[],seen={};
    (String(t||'').match(new RegExp(NUM_TOK.source,'g'))||[]).forEach(function(w){
      if(seen['$'+w]) return;
      seen['$'+w]=1;
      var c=/^\\([a-zA-Z]+)/.exec(w);
      c=c&&c[1];
      if(c==='label') out.push(refSubst('\\ref'+w.slice(6),null));
      else if(c?/^cite/.test(c):w.charAt(0)==='[')
        out.push(citeSubst(w,numsNow('cite')));
      else if(c){
        if(!(flat&&refIsPage(c))&&new RegExp('^(?:'+REF_RE.source+')$').test(w))
          out.push(refSubst(w,null));
      }
      else out.push(figSubst(w,null,w.indexOf('\x7bfig')===0?numsNow('figs'):{}));
    });
    return out;
  }
  /* a slide's, given the slide as text (slideText); '' with none of them.
     Those of a pass are kept with its counts (numsMemo.by), so what was
     drawn from them can ask later whether they still hold */
  function slideNums(s,txt){
    if(!s||!NUM_ANY.test(txt)) return '';
    var by=numsNow('by'),was=by.get(s);
    if(was==null){was=slideNumsOf(s,txt);by.set(s,was);}
    return was;
  }
  function slideNumsOf(s,txt){
    var out=numsIn(txt),own=txt.indexOf('\x7bfig\x7d')>=0,at=pres.slides.indexOf(s);
    (s.annots||[]).forEach(function(a){
      if(!a) return;
      var id=own&&(a.capOf||a.cap),f=id&&numsNow('figs')[id];
      if(id) out.push(f?f.n:0);
      if(a.bib) out.push(bibBoxText(a));
      if(a.role==='num') out.push(slideNo(at)+'/'+slideCount());
      if(refIsEq(a)) out.push(refEqNo(a)||refEqNos(a,a.at||0)||0);
    });
    return JSON.stringify(out);
  }

  /* ---- One number a line, in a multi-line equation ----
     In an align, gather, multline, eqnarray, flalign or alignat (and aligned
     or gathered) each line may carry its own \label, as LaTeX writes it.
     The label stays on its line in the words (it is not lifted onto the box
     or the paragraph, which would leave one number for the lot), and every
     labelled line is a target with a number of its own. MathJax draws that
     number at the line's right: a pre-filter turns each line's \label into
     \tag{n} as it typesets (refMjPre), and an aligned or gathered that
     takes one becomes an align or a gather (MathJax refuses \tag inside
     aligned). */
  var REF_ENV_RE=new RegExp('\\\\begin\\x7b(align\\*?|aligned|gather\\*?|gathered|'
    +'eqnarray\\*?|multline\\*?|flalign\\*?|alignat\\*?)\\x7d([\\s\\S]*?)'
    +'\\\\end\\x7b\\1\\x7d','g');
  /* where the multi-line environments are in a text: [[start, end)] */
  function refEnvRanges(t){
    var re=new RegExp(REF_ENV_RE.source,'g'),m,out=[];
    t=String(t||'');
    while((m=re.exec(t))) out.push([m.index,m.index+m[0].length]);
    /* ...and one still being typed, its \end not there yet, to the end:
       a \label typed on its first line is lifted the moment its brace
       closes, long before the \end{align} */
    var ob=new RegExp(REF_ENV_RE.source.split('([')[0],'g'),b;
    while((b=ob.exec(t))) if(!refInEnv(out,b.index)) out.push([b.index,t.length]);
    return out;
  }
  function refInEnv(rs,i){
    return rs.some(function(r){return i>=r[0]&&i<r[1];});
  }
  /* the labels on the lines of a text's multi-line environments, in
     order: [{name, words}] -- `words` the line's own, without its label */
  function refEqLines(t){
    t=String(t||'');
    if(t.indexOf('\\label')<0||t.indexOf('\\begin')<0) return [];
    var out=[],re=new RegExp(REF_ENV_RE.source,'g'),m;
    while((m=re.exec(t))){
      m[2].split(/\\\\/).forEach(function(line){
        var lm=new RegExp(LABEL_RE.source,'g'),x;
        while((x=lm.exec(line)))
          out.push({name:x[1],words:line.replace(new RegExp(LABEL_RE.source,'g'),'')
            .replace(/\\(nonumber|notag)\b/g,'').replace(/\s+/g,' ').trim()});
      });
    }
    return out;
  }
  /* the labels outside a multi-line environment taken out of the words;
     those on its lines stay where LaTeX writes them */
  function refStripOutside(t){
    t=String(t||'');
    if(t.indexOf('\\label')<0) return t;
    var rs=refEnvRanges(t);
    return t.replace(new RegExp(LABEL_RE.source,'g'),function(all,nm,at){
      return refInEnv(rs,at)?all:'';});
  }
  /* MathJax's pre-filter (jvMath.pre, app.js): a line's label is drawn as
     its number */
  function refMjPre(args){
    var m=args&&args.math;
    if(!m||typeof m.math!=='string') return;
    var was=m.math;
    m.math=refEqTags(m.math);
    /* on the side this file's numbers are on */
    var po=args.data&&args.data.options;
    if(po) po.tagSide=(m.math!==was&&pres&&eqnoNorm(pres.eqno)
      &&pres.eqno.s==='l')?'left':'right';
  }
  function refEqTags(t,I){
    t=String(t||'');
    if(t.indexOf('\\label')<0||t.indexOf('\\begin')<0) return t;
    return t.replace(new RegExp(REF_ENV_RE.source,'g'),function(all,env,body){
      if(body.indexOf('\\label')<0) return all;
      I=I||refIndex();
      var nb=body.replace(new RegExp(LABEL_RE.source,'g'),function(l,name){
        var ts=I.byName[name],tt=ts&&ts[0];
        if(!(tt&&tt.kind==='equation'&&tt.n)) return '';
        var no=String(tt.no||tt.n),said=refEqDrawn(tt);
        /* \tag puts the round brackets on; \tag* what is said */
        return said==='('+no+')'?('\\tag\x7b'+no+'\x7d')
          :('\\tag*\x7b'+said+'\x7d');
      });
      var e2=env==='aligned'?'align':env==='gathered'?'gather':env;
      return '\\begin\x7b'+e2+'\x7d'+nb+'\\end\x7b'+e2+'\x7d';
    });
  }

  /* ---- The targets of one file ---- */
  function refIsEq(a){
    return !!(a&&a.k==='text'&&!a.flow&&!a.bib&&!a.hide
      &&(a.maths||String(a.text||'').indexOf('$$')>=0));
  }
  /* the box is one equation (the equation editor's, or nothing but a
     formula) and wears one number; a box of words has one for each
     paragraph with a display formula in it */
  function refEqWhole(a){
    if(!refIsEq(a)) return false;
    if(a.maths||a.md||a.arc) return true;
    var t=String(a.text||'').trim();
    return /^\$\$[\s\S]*\$\$$/.test(t)&&t.split('$$').length===3
      &&!(a.pg&&a.pg.length);
  }
  /* the paragraphs of a box of words that are equations: [{pg, pi, w, lbl,
     eqn}], the box's own label and number its first one's */
  function refEqParas(a){
    var out=[];
    textPages(a).forEach(function(pg,n){
      if((pg.t+pg.h).indexOf('$$')<0) return;
      parasFrom(a,pg.t,pg.h).forEach(function(p,pi){
        var w=paraPlain(p.h);
        if(w.indexOf('$$')<0) return;
        out.push({pg:n,pi:pi,w:w,lbl:p.lbl||'',eqn:p.eqn?1:0});
      });
    });
    if(out.length){
      if(a.lbl) out[0].lbl=(out[0].lbl?out[0].lbl+' ':'')+a.lbl;
      if(a.eqn) out[0].eqn=1;
    }
    return out;
  }
  /* The count of a file's equations, in reading order. It runs through the
     file, or starts from 1 again in each section with the section's number
     in front ("2.1"): a presentation's sections, a logbook's Heading 1s.
     `back` is for a slide's versions, which stand in for one another: each
     goes on from where the slide they are versions of began. */
  function refEqCounter(d){
    var c=eqnoNorm(d&&d.eqno)||{},run=0,plain=0,by={},o={sec:0};
    o.put=function(t){
      t.n=++run;
      if(c.by==='sec'&&o.sec){
        by[o.sec]=(by[o.sec]||0)+1;
        t.no=o.sec+'.'+by[o.sec];
      } else t.no=String(++plain);
      t.say=eqnoSay(t.no,c);
      return t;
    };
    o.at=function(){return [run,plain,JSON.stringify(by)];};
    o.back=function(m){run=m[0];plain=m[1];by=JSON.parse(m[2]);};
    return o;
  }
  /* words with no markup and no token in them */
  function refPlain(t){
    t=String(t||'');
    if(t.indexOf('<')>=0) t=t.replace(/<[^>]*>/g,' ');
    return t.replace(/&nbsp;/g,' ').replace(/&lt;/g,'<').replace(/&gt;/g,'>')
      .replace(/&quot;/g,'"').replace(/&amp;/g,'&')
      .replace(/^\s*(Figure|Table|Fig\.?)\s*\x7bfig\x7d[.:]?\s*/i,'')
      .replace(/\x7bfig(:[A-Za-z0-9_]+)?\x7d/g,'')
      .replace(new RegExp(LABEL_RE.source,'g'),'')
      .replace(/\s+/g,' ').trim();
  }
  /* a figure's words: its caption's, else what it is called */
  function refFigWords(sl,a){
    var ci=capOfFig(sl,a),c=ci>=0?sl.annots[ci]:null;
    var w=c?refPlain(c.html||c.text):'';
    if(w) return w.length>120?w.slice(0,117)+'…':w;
    var nm=a.alt||a.fname||a.nbtitle||'';
    if(!nm&&a.k==='cell'&&a.ref) nm=refCell(a.ref).split('::').pop();
    /* a listing with no caption words: its first line of code */
    if(!nm&&a.k==='code') nm=String(a.text||'').split('\n')[0].trim().slice(0,80);
    return String(nm||'');
  }
  function refEqWords(a){
    return String(a.text||'').replace(new RegExp(LABEL_RE.source,'g'),'')
      .replace(/^\s*\$\$?/,'').replace(/\$\$?\s*$/,'').replace(/\s+/g,' ').trim();
  }
  function refSlideWords(sl){
    if(!sl) return '';
    if(sl.layout==='title'&&sl.title) return refPlain(sl.title);
    var best='';
    (sl.annots||[]).some(function(a){
      if(!a||a.k!=='text'||a.ph||a.hide||a.capOf||a.bib) return false;
      var w=a.maths?'':refPlain(a.html||a.text).split('\n')[0];
      if(w){best=w;return true;}
      return false;
    });
    /* a version with no words is told from its main slide by its name */
    if(!best) best=String(sl.label||'');
    return best.length>80?best.slice(0,77)+'…':best;
  }
  /* a logbook's sections in order: {key, sis} (the pages each holds) */
  function refLbSections(d){
    var out=[],seen={};
    (d.slides||[]).forEach(function(s,si){
      var k=(s&&s.sec)||'';
      if(!Object.prototype.hasOwnProperty.call(seen,k)){
        seen[k]={key:k,sis:[]};out.push(seen[k]);}
      seen[k].sis.push(si);
    });
    return out;
  }
  /* a section's paragraphs as {head, eq, lbl, words}: the live column's
     from what is on screen (what is typed is not stored yet), the others
     from their words */
  function refSecParas(d,key,o){
    var tx=o&&o.tx;
    if(tx&&tx._lbKey===key){
      /* a paragraph MathJax has set shows no TeX, so its words are read
         from what is stored, where its lines' labels are (one drawn as you
         type keeps its TeX underneath: eqAtom) */
      var kept=null;
      return paraEls(tx).map(function(p,pi){
        var st=p.getAttribute('data-st')||'',tc=String(p.textContent||'');
        if(p.querySelector('mjx-container')&&!p.querySelector('.an-eqat')){
          if(kept===null){
            var f0=key?(d.flows&&d.flows[key]):d.flow;
            try{kept=f0?parasFrom(f0,f0.text||'',f0.html||''):[];}catch(e){kept=[];}
          }
          if(kept[pi]) tc=paraPlain(kept[pi].h);
        }
        var eq=tc.indexOf('$$')>=0||!!p.querySelector('mjx-container[display="true"]');
        return {head:/^h[123]$/.test(st),st:st,eq:eq,lbl:p.getAttribute('data-lbl')||'',
          eqn:p.getAttribute('data-eqn')==='1'?1:0,obj:p.getAttribute('data-obj')||'',
          words:tc.replace(/\s+/g,' ').trim(),dom:1};
      });
    }
    var f=key?(d.flows&&d.flows[key]):d.flow;
    if(!f||typeof f!=='object') return [];
    var ps;
    try{ps=parasFrom(f,f.text||'',f.html||'');}catch(e){return [];}
    return ps.map(function(p){
      var w=paraPlain(p.h);
      return {head:/^h[123]$/.test(p.st||''),st:p.st||'',eq:w.indexOf('$$')>=0,
        lbl:p.lbl||'',eqn:p.eqn?1:0,obj:p.obj||'',words:refPlain(w)};
    });
  }
  /* slide numbers as the strip counts them: a version is its main's */
  function refSlideNos(d){
    var out=[],n=0;
    (d.slides||[]).forEach(function(s,i){
      if(!slideIsAltOf(d,i)) n++;
      out.push(n);
    });
    return out;
  }
  /* Every target of one file, in reading order. o.live: the deck on screen
     (its pictures are asked what they show, as figNumbers asks). o.tx: the
     logbook column being typed in. o.ro: a member that is read only. o.file:
     the name the file is listed by. Reads, never writes. */
  function refWalk(d,o){
    o=o||{};
    var out={byName:{},list:[],objs:(typeof Map==='function')?new Map():null,
      paras:{},boxes:(typeof Map==='function')?new Map():null},
      file=o.file||(d&&d.name)||'';
    if(!d||!Array.isArray(d.slides)) return out;
    var lb=d.kind==='logbook',eqc=refEqCounter(d);
    function add(t,lbl,extra){
      t.lbls=refNames(lbl);
      t.names=t.lbls.slice();
      /* the number its page shows, for a file not on screen */
      if(lb&&d.lbpn&&t.pg>0) t.pt=lbPageNoIn(d,t.pg-1);
      if(extra&&REF_NAME.test(extra)&&t.names.indexOf(extra)<0) t.names.push(extra);
      t.file=file;t.ro=!!o.ro;
      out.list.push(t);
      t.names.forEach(function(n){(out.byName[n]=out.byName[n]||[]).push(t);});
      return t;
    }
    function obj(a,t){if(o.live&&out.objs) out.objs.set(a,t);}
    /* an equation box's labelled lines, each a target; the box stands for
       its first and wears no number of its own */
    function eqLines(a,si,i,pg){
      var ls=refEqLines(a.text);
      if(!ls.length) return false;
      var f1=null;
      ls.forEach(function(L,k){
        var tl=add(eqc.put({kind:'equation',words:L.words,si:si,pg:pg,lines:1,
          loc:{oid:a.oid||'',si:si,i:i,line:k}}),(k===0&&a.lbl)?(L.name+' '+a.lbl):L.name);
        if(!f1) f1=tl;
      });
      obj(a,f1);
      return true;
    }
    /* one box's equations: the whole box, or each paragraph of its words
       with a display formula in it */
    function eqBox(a,si,i,pg){
      if(refEqWhole(a)){
        if(eqLines(a,si,i,pg)) return;
        var t=add({kind:'equation',n:0,words:refEqWords(a),si:si,pg:pg,
          loc:{oid:a.oid||'',si:si,i:i}},a.lbl);
        if(t.lbls.length||a.eqn) eqc.put(t);
        obj(a,t);
        return;
      }
      var mine={},first=null;
      refEqParas(a).forEach(function(p){
        var ls=refEqLines(p.w),t2=null;
        ls.forEach(function(L,k){
          var tl=add(eqc.put({kind:'equation',words:L.words,si:si,pg:pg,lines:1,
            loc:{oid:a.oid||'',si:si,i:i,tpg:p.pg,para:p.pi,line:k}}),
            (k===0&&p.lbl)?(L.name+' '+p.lbl):L.name);
          if(!t2) t2=tl;
        });
        if(!t2){
          t2=add({kind:'equation',n:0,words:refPlain(p.w).replace(/\$\$/g,'').trim(),
            si:si,pg:pg,loc:{oid:a.oid||'',si:si,i:i,tpg:p.pg,para:p.pi}},p.lbl);
          if(t2.lbls.length||p.eqn) eqc.put(t2);
        }
        mine[p.pg+'|'+p.pi]=t2;
        if(!first) first=t2;
      });
      if(!first) return;
      obj(a,first);
      if(o.live&&out.boxes) out.boxes.set(a,mine);
    }
    var fmap=figNumbersOf(d,false,!!o.live);
    /* a logbook that numbers its headings counts them 1, 1.1, 1.1.1 through
       every section in order (refHeadNo) */
    var hnc=[0,0,0],h1n=0;
    if(lb){
      refLbSections(d).forEach(function(sec){
        /* an equation box in line with the words is where its paragraph is;
           one that floats comes after the section's words */
        var inl={};
        sec.sis.forEach(function(si){
          ((d.slides[si]&&d.slides[si].annots)||[]).forEach(function(a,i){
            if(a&&a.oid&&a.wrap==='inline'&&refIsEq(a)) inl[a.oid]=[a,si,i];});
        });
        /* a paragraph's page, estimated from the words before it (refPageOf
           asks the layout when it is on screen) */
        var sps=refSecParas(d,sec.key,o),tot=0,run=0,np=Math.max(1,sec.sis.length),
          tcs=0;
        sps.forEach(function(p){tot+=String(p.words||'').length+40;});
        sps.forEach(function(p,pi){
          var at=run;run+=String(p.words||'').length+40;
          if(p.obj&&inl[p.obj]){
            eqBox(inl[p.obj][0],inl[p.obj][1],inl[p.obj][2],inl[p.obj][1]+1);
            inl[p.obj][3]=1;
          }
          var tc=p.st==='tcap';
          if(!p.eq&&!p.head&&!tc) return;
          if(p.st==='h1') eqc.sec=++h1n;
          var pgi=sec.sis[Math.min(np-1,Math.floor(tot?at/tot*np:0))];
          /* a table's caption is what names and numbers it */
          if(tc){
            var tn=fmap['#'+sec.key+'|'+(tcs++)];
            out.paras[sec.key+'|'+pi]=add({kind:'table',n:tn?tn.n:0,words:p.words,
              si:sec.sis[0],pg:(pgi==null?sec.sis[0]:pgi)+1,
              loc:{sec:sec.key,pi:pi,words:p.words.slice(0,40),dom:p.dom?1:0}},p.lbl);
            return;
          }
          /* a multi-line equation's labelled lines, each its own */
          var pl=p.eq?refEqLines(p.words):[];
          if(pl.length){
            var f1=null;
            pl.forEach(function(L,k){
              var tl=add(eqc.put({kind:'equation',words:L.words,si:sec.sis[0],
                pg:(pgi==null?sec.sis[0]:pgi)+1,lines:1,
                loc:{sec:sec.key,pi:pi,words:p.words.slice(0,40),dom:p.dom?1:0,
                  line:k}}),(k===0&&p.lbl)?(L.name+' '+p.lbl):L.name);
              if(!f1) f1=tl;
            });
            out.paras[sec.key+'|'+pi]=f1;
            return;
          }
          var t=add({kind:p.eq?'equation':'section',n:0,
            words:p.eq?p.words.replace(/^\s*\$\$/,'').replace(/\$\$\s*$/,'').trim():p.words,
            si:sec.sis[0],pg:(pgi==null?sec.sis[0]:pgi)+1,
            loc:{sec:sec.key,pi:pi,words:p.words.slice(0,40),
              dom:p.dom?1:0}},p.lbl);
          if(p.eq&&(t.lbls.length||p.eqn)) eqc.put(t);
          if(p.head&&d.lbhn) t.sn=refHeadNo(hnc,p.st);
          out.paras[sec.key+'|'+pi]=t;
        });
        sec.sis.forEach(function(si){
          var sl=d.slides[si];
          if(!sl) return;
          orderedIdx(sl).forEach(function(i){
            var a=sl.annots[i];
            if(!refIsEq(a)||(a.oid&&inl[a.oid]&&inl[a.oid][3])) return;
            eqBox(a,si,i,si+1);
          });
        });
      });
    }
    var nos=lb?null:refSlideNos(d),secWas='',secN=0,altFrom=null,altTo=null;
    d.slides.forEach(function(sl,si){
      if(!sl) return;
      if(!lb){
        /* a presentation's sections, numbered as they come */
        if((sl.sec||'')!==secWas){
          secWas=sl.sec||'';
          eqc.sec=secWas?++secN:0;
        }
        /* a slide's versions are numbered from where the slide began, and
           the next slide from where the slide ended */
        var isAlt=slideIsAltOf(d,si);
        if(isAlt&&altFrom){
          if(!altTo) altTo=eqc.at();
          eqc.back(altFrom);
        } else {
          if(altTo) eqc.back(altTo);
          altTo=null;altFrom=eqc.at();
        }
      }
      orderedIdx(sl).forEach(function(i){
        var a=sl.annots[i];
        if(!a||a.flow) return;
        var fig=o.live?capTarget(a):(capTarget(a)||(a.k==='cell'&&!!a.cap));
        if(fig&&(a.cap||a.lbl)){
          var hit=a.cap?fmap[a.cap]:null;
          var t=add({kind:capKind(a),n:hit?hit.n:0,words:refFigWords(sl,a),
            si:si,pg:lb?si+1:nos[si],cap:a.cap||'',nbtitle:a.nbtitle||'',
            loc:{cap:a.cap||'',oid:a.oid||'',si:si,i:i},
            thumb:(a.k==='image'&&typeof a.src==='string')?a.src:''},a.lbl,a.cap);
          obj(a,t);
        } else if(!lb&&refIsEq(a)) eqBox(a,si,i,nos[si]);
      });
      if(!lb) add({kind:'slide',n:nos[si],words:refSlideWords(sl),si:si,pg:nos[si],
        loc:{sid:sl.sid||'',si:si}},sl.lbl);
    });
    return out;
  }

  /* ---- The project's index --------------------------------------------- */
  /* the files the references look in: the project's members when the file
     on screen is one of them, else that file alone. Memoised on what the
     project's record was read from. */
  var refMemCache=null;
  function refMembers(){
    var here=(pres&&pres.name)||'';
    var bn=(typeof binderCtx!=='undefined'&&binderCtx&&binderCtx.name)
      ||(typeof projMine==='function'&&projMine())||'';
    var src=bn?(draftGet(bn)||savedRawByName(bn)):null;
    var c=refMemCache;
    if(c&&c.key===bn&&c.src===src&&c.here===here) return c;
    var out={key:bn,src:src,here:here,bn:'',names:here?[here]:[],ro:{},
      short:{},roHere:false};
    var rec=null;
    try{rec=bn?projRec(bn):null;}catch(e){rec=null;}
    if(rec&&(rec.members||[]).some(function(m){return m&&m.deck===here;})){
      out.bn=bn;out.names=[];
      rec.members.forEach(function(m){
        if(!m||!m.deck||out.names.indexOf(m.deck)>=0) return;
        out.names.push(m.deck);
        if(m.ro) out.ro[m.deck]=1;
        try{out.short[m.deck]=binderShort(bn,m);}catch(e){out.short[m.deck]=m.deck;}
      });
      out.roHere=!!out.ro[here];
    }
    refMemCache=out;
    return out;
  }
  var refOpenMemo=null,refMemMemo={},refIdxMemo=null;
  function refMarks(tx){
    return [].map.call(tx.querySelectorAll(
      'p[data-eqn],p[data-lbl],p[data-st="h1"],p[data-st="tcap"]'),
      function(p){
        return (p.getAttribute('data-eqn')||'')+(p.getAttribute('data-lbl')||'')
          +(p.getAttribute('data-st')||'');}).join(',');
  }
  /* The index: {byName, list, unread, here, bn, short, open}. The open
     file is walked again when the deck changes (deckGen) or the column
     being typed in does (its length); another member when the words it
     was read from do -- a draft is a string, replaced on every write,
     and parsed here with JSON.parse alone. */
  function refIndex(){
    var mem=refMembers(),here=mem.here;
    var tx=(typeof isLogbook==='function'&&isLogbook()&&typeof lbTx==='function')
      ?lbTx():null;
    /* and how many paragraphs it has. An empty one (a page break, Enter)
       moves every paragraph after it without adding a letter, so a target's
       paragraph read from the old walk would be the wrong one, with the
       wrong page and number. */
    /* and which paragraphs are numbered, labelled, a Heading 1 or a caption, so an undo
       of one of those moves nothing else */
    var k=deckGen+'|'+here+'|'+(tx?(tx._lbKey+':'+String(tx.textContent||'').length
      +':'+tx.childElementCount+':'+refMarks(tx)):'');
    if(!refOpenMemo||refOpenMemo.k!==k||refOpenMemo.of!==pres){
      refBusy=true;
      /* (an equation's label and number are its own at every step, 47f) */
      try{refOpenMemo={k:k,of:pres,w:stpBareFor(function(){
        return refWalk(pres,{file:here,live:true,tx:tx,ro:mem.roHere});})};}
      finally{refBusy=false;}
    }
    var walks=[refOpenMemo.w],unread=[];
    mem.names.forEach(function(nm){
      if(nm===here) return;
      var raw=draftGet(nm),src=raw||savedRawByName(nm);
      var m=refMemMemo[nm];
      if(!m||m.src!==src){
        var d=null,bad=false;
        if(raw){try{d=JSON.parse(raw);}catch(e){bad=true;}}
        else d=src;
        if(!d||!Array.isArray(d.slides)) bad=true;
        refBusy=true;
        try{m=refMemMemo[nm]={src:src,bad:bad,
          w:bad?null:refWalk(d,{file:nm,ro:!!mem.ro[nm]})};}
        catch(e){m=refMemMemo[nm]={src:src,bad:true,w:null};}
        finally{refBusy=false;}
      }
      if(m.bad) unread.push(nm); else walks.push(m.w);
    });
    var I=refIdxMemo;
    if(I&&I.here===here&&I.mem===mem&&I.walks.length===walks.length
       &&I.walks.every(function(w,i){return w===walks[i];})
       &&I.unread.join('\n')===unread.join('\n')) return I;
    var byName={},list=[];
    walks.forEach(function(w){
      w.list.forEach(function(t){list.push(t);});
      Object.keys(w.byName).forEach(function(n){
        var a=byName[n]||(byName[n]=[]);
        a.push.apply(a,w.byName[n]);
      });
    });
    /* a picture of the project with a label that is not placed yet is a
       target too: one with no number, whose references say so (a name
       something placed holds is that thing's) */
    refUnplaced(mem).forEach(function(t){
      var free=t.names.filter(function(n){return !byName[n];});
      if(!free.length) return;
      t.names=free;t.lbls=free.slice();
      list.push(t);
      free.forEach(function(n){byName[n]=[t];});
    });
    refIdxMemo={walks:walks,unread:unread,byName:byName,list:list,here:here,
      bn:mem.bn,short:mem.short,ro:mem.ro,open:refOpenMemo.w,mem:mem};
    return refIdxMemo;
  }
  /* ---- Pictures not placed yet ----
     A picture of the project's files can be given a label before it is
     placed anywhere (its page's Label...). A reference to it can be written
     now and reads "[map.png is not placed yet]". The label moves onto the
     picture when it is placed (refPfLabelTake), so with a numbered caption
     the same reference reads "Figure 3". */
  function refUnplaced(mem){
    if(!mem||!mem.bn||typeof projRec!=='function') return [];
    var b=null;
    try{b=projRec(mem.bn);}catch(e){b=null;}
    var out=[];
    ((b&&b.files)||[]).forEach(function(f){
      if(!f||!f.lbl||typeof projKindOf!=='function'||projKindOf(f)!=='image') return;
      var ns=refNames(f.lbl);
      if(!ns.length) return;
      out.push({kind:'figure',n:0,unplaced:1,pf:f.id,words:projBase(f.path),
        file:'Not placed yet',names:ns,lbls:ns.slice(),loc:{pf:f.id}});
    });
    return out;
  }
  /* a label for a picture of the project, asked for */
  function refPfLabelAsk(bn,id){
    var f=projFile(bn,id);
    if(!f) return;
    var I=refIndex(),taken={};
    Object.keys(I.byName).forEach(function(n){taken[n]=1;});
    var cur=refNames(f.lbl)[0]||'';
    if(cur) delete taken[cur];
    askText({title:'Label for '+projBase(f.path),
      label:'Label, for references such as \\ref{fig:map}',
      value:cur||refUnique(refSlug('fig:',[projBase(f.path).replace(/\.[^.]+$/,'')]),taken),
      ok:'Add label'},function(v){
      if(v==null) return;
      var nm=String(v).trim();
      if(!nm){
        projEdit(bn,function(r){r.files.forEach(function(x){if(x.id===id) delete x.lbl;});});
        refIdxMemo=null;toast('The label is taken off '+projBase(f.path));
        if(typeof projPageDraw==='function') projPageDraw();
        return;
      }
      if(!REF_NAME.test(nm)){
        toast('A label is letters, numbers and : . _ / + - with no spaces, like fig:map',6000);
        return;
      }
      if(taken[nm]){toast('“'+nm+'” is already the label of something in this project',6000);
        return;}
      projEdit(bn,function(r){r.files.forEach(function(x){
        if(x.id===id) x.lbl=refNamesPut(x.lbl,nm);});});
      refIdxMemo=null;refMemCache=null;
      if(typeof projPageDraw==='function') projPageDraw();
      toast('Type \\autoref\x7b'+nm+'\x7d to refer to it. The '
        +'number appears once the picture is in the file',6000);
    });
  }
  /* placing a picture of the project: the label it was given comes off
     the file and onto what was placed, unless something placed already
     holds it */
  function refPfLabelTake(a){
    var bn=(typeof projMine==='function')?projMine():'';
    if(!bn||!a||!a.pf) return;
    var f=projFile(bn,a.pf);
    if(!f||!f.lbl) return;
    var I=refIndex(),ns=refNames(f.lbl).filter(function(n){
      var ts=I.byName[n];return !ts||!ts.length||ts[0].unplaced;});
    if(!ns.length) return;
    ns.slice().reverse().forEach(function(n){a.lbl=refNamesPut(a.lbl,n);});
    projEdit(bn,function(r){r.files.forEach(function(x){if(x.id===a.pf) delete x.lbl;});});
    refIdxMemo=null;refMemCache=null;
  }
  /* the number an equation box on the slide wears, "(2)", or '' */
  function refEqNo(a){
    if(!a||!(a.lbl||a.eqn)||refBusy||!pres||!refEqWhole(a)) return '';
    var I=refIndex(),t=I.open.objs?I.open.objs.get(stpOf(a)):null;
    return (t&&t.kind==='equation'&&!t.lines&&t.n)?refEqDrawn(t):'';
  }
  /* and the numbers of its paragraphs, by paragraph, for one page of a box
     of words: {paragraph: "(2)"}, or null */
  function refEqNos(a,page){
    if(!a||refBusy||!pres||!refIsEq(a)||refEqWhole(a)) return null;
    var I=refIndex(),m=I.open.boxes?I.open.boxes.get(a):null,o=null;
    if(m) Object.keys(m).forEach(function(k){
      var t=m[k],x=k.split('|');
      if(+x[0]!==(page||0)||!t.n||t.lines) return;
      o=o||{};o[x[1]]=refEqDrawn(t);
    });
    return o;
  }
  /* the paragraphs of a box as drawn wear their numbers (drawn, never
     stored), and lose one that is gone */
  function refEqDress(tx,nos){
    if(!tx) return;
    var l=(pres&&pres.eqno&&pres.eqno.s==='l')?'l':'';
    paraEls(tx).forEach(function(p,i){refEqPut(p,(nos&&nos[i])||'',l);});
  }
  function refEqPut(p,want,l){
    if((p.getAttribute('data-eqno')||'')!==want){
      if(want){
        p.setAttribute('data-eqno',want);
        p.style.setProperty('--eqno',JSON.stringify(want));
      } else {
        p.removeAttribute('data-eqno');p.style.removeProperty('--eqno');
        if(!p.getAttribute('style')) p.removeAttribute('style');
      }
    }
    var side=want?l:'';
    if((p.getAttribute('data-eqs')||'')!==side){
      if(side) p.setAttribute('data-eqs',side); else p.removeAttribute('data-eqs');
    }
  }
  /* whether any of these names is a target's in the project now */
  function refHeld(lbl){
    var ns=refNames(lbl);
    if(!ns.length||!pres) return false;
    var I=refIndex();
    return ns.some(function(n){return !!(I.byName[n]&&I.byName[n].length);});
  }
  /* A copy is not what the references point at. This takes the label of a
     copied slide, and of every object on it (one inside a group too), off
     the copy, so a reference to the original still finds the original.
     Every copy of a slide goes through this one strip: Duplicate, Clone and
     Reuse (slideCopyAt), Duplicate this presentation (dupSection) and Copy
     to... on the project page (folderMoveSlides).
     onlyHeld: only a name something in the project still holds. A slide cut
     and pasted keeps its labels (nothing holds them once it is cut), so
     every reference into it reads on. Without it every label goes, for a
     copy whose original is certainly still there: the file on screen may
     not even be one of the project's, and then the index would not see the
     original to say so. Changes `sl`, and returns it. */
  function refStripLabels(sl,onlyHeld){
    if(!sl||typeof sl!=='object') return sl;
    var held=function(l){return !onlyHeld||refHeld(l);};
    if(sl.lbl&&held(sl.lbl)) delete sl.lbl;
    (function strip(v){
      if(!v||typeof v!=='object') return;
      if(Array.isArray(v)){v.forEach(strip);return;}
      refStripEq(v,held);
      if(v.lbl&&held(v.lbl)) delete v.lbl;
      Object.keys(v).forEach(function(k){if(v[k]&&typeof v[k]==='object') strip(v[k]);});
    })(sl.annots);
    return sl;
  }
  /* A copied equation is numbered too, with a number of its own. A label is
     what references find it by and stays with the original, so the copy
     says it is numbered (`eqn`). Its paragraphs' labels, and the ones on the
     lines of a multi-line formula (one name twice would be one number drawn
     twice), are taken off or named again. */
  function refStripEq(a,held){
    if(!a||a.k!=='text'||typeof a.text!=='string'||!refIsEq(a)) return a;
    if(a.lbl&&held(a.lbl)) a.eqn=1;
    var pages=[[a,'text','html']].concat((Array.isArray(a.pg)?a.pg:[]).map(
      function(p){return [p,'t','h'];}));
    pages.forEach(function(q){
      var o=q[0];
      if(o&&typeof o[q[2]]==='string'&&o[q[2]].indexOf('data-lbl')>=0)
        o[q[2]]=o[q[2]].replace(/<p\b([^>]*?) data-lbl="([^"]*)"([^>]*)>/g,
          function(all,x,l,y){
            if(!held(l)) return all;
            return '<p'+x+(/data-eqn=/.test(x+y)?'':' data-eqn="1"')+y+'>';});
      [q[1],q[2]].forEach(function(k){
        if(o&&typeof o[k]==='string'&&o[k].indexOf('\\label')>=0) o[k]=refLinesNew(o[k],held);
      });
    });
    return a;
  }
  /* the labels on a multi-line formula's lines, named again where the name
     is taken: eq:one, then eq:one-2 */
  function refLinesNew(t,held){
    var rs=refEnvRanges(t),taken=null;
    if(!rs.length) return t;
    return t.replace(new RegExp(LABEL_RE.source,'g'),function(all,nm,at){
      if(!refInEnv(rs,at)||!held(nm)) return all;
      if(!taken){
        taken={};
        var I=refIndex();
        Object.keys(I.byName).forEach(function(n){taken[n]=1;});
      }
      taken[nm]=1;
      var v=refUnique(nm,taken);
      taken[v]=1;
      return '\\label\x7b'+v+'\x7d';
    });
  }
  /* what a target is called in a sentence: "Figure 3", "Section
     ‘Methods’", with " in Methods" for another file's when `I` (the
     index, or refMembers()) says which file is here; one with no number
     yet by its kind, "the equation" */
  function refThing(t,I){
    if(!t) return '';
    var w=(!t.n&&t.kind!=='section')?'the '+String(t.kind||'figure')
      :refOne('autoref',t);
    if(I&&I.here!=null&&t.file&&t.file!==I.here)
      w+=' in '+((I.short&&I.short[t.file])||t.file);
    return w;
  }

  /* ---- Giving a target a label ----------------------------------------- */
  /* set `name` as the name in use on the target `loc` points at, in the
     deck `d` (any deck: the one on screen, a draft being changed) */
  function refLabelSet(d,loc,kind,name){
    if(!d||!loc||!REF_NAME.test(name||'')) return false;
    var sl=d.slides||[];
    if(kind==='slide'){
      var s=null;
      if(loc.sid) s=sl.filter(function(x){return x&&x.sid===loc.sid;})[0]||null;
      if(!s) s=sl[loc.si]||null;
      if(!s) return false;
      s.lbl=refNamesPut(s.lbl,name);
      return true;
    }
    if(loc.sec!=null&&loc.pi!=null){
      var f=loc.sec?(d.flows&&d.flows[loc.sec]):d.flow;
      if(!f||typeof f!=='object') return false;
      var pg=textPage(f,0),ps=parasFrom(f,pg.t,pg.h);
      var want=String(loc.words||'');
      var words=function(p){return refPlain(paraPlain(p.h)).slice(0,40);};
      var p=ps[loc.pi];
      if(!p||(want&&words(p)!==want)){
        p=null;
        ps.some(function(q){
          if(words(q)===want&&(/^(h[123]|tcap)$/.test(q.st||'')
             ||paraPlain(q.h).indexOf('$$')>=0)){p=q;return true;}
          return false;
        });
      }
      if(!p) return false;
      p.lbl=refNamesPut(p.lbl,name);
      parasStore(f,0,ps);
      return true;
    }
    var a=null;
    if(loc.cap) sl.some(function(s2){
      return ((s2&&s2.annots)||[]).some(function(x){
        if(x&&x.cap===loc.cap){a=x;return true;}return false;});});
    var at=sl[loc.si];
    if(!a&&loc.oid&&at) a=(at.annots||[]).filter(function(x){
      return x&&x.oid===loc.oid;})[0]||null;
    if(!a&&at) a=(at.annots||[])[loc.i]||null;
    if(!a) return false;
    /* a paragraph of a box of words has a label of its own */
    if(loc.para!=null&&a.k==='text'){
      var ap=parasOf(a,loc.tpg||0),q=ap[loc.para];
      if(q&&paraPlain(q.h).indexOf('$$')>=0){
        q.lbl=refNamesPut(q.lbl,name);
        parasStore(a,loc.tpg||0,ap);
        return true;
      }
    }
    a.lbl=refNamesPut(a.lbl,name);
    return true;
  }
  /* ...on the deck on screen: a heading or an equation in the column
     being typed in gets its data-lbl there too, so the next commit (which
     reads the column) keeps it */
  function refLabelHere(t,name){
    var loc=t.loc||{};
    if(loc.sec!=null&&loc.pi!=null&&typeof isLogbook==='function'&&isLogbook()){
      var tx=lbTx();
      if(tx&&tx._lbKey===loc.sec){
        var ps=paraEls(tx),p=loc.dom?ps[loc.pi]:null;
        if(!p) ps.some(function(q){
          if(String(q.textContent||'').replace(/\s+/g,' ').trim().slice(0,40)
             ===String(loc.words||'')){p=q;return true;}
          return false;
        });
        if(p){
          var v=refNamesPut(p.getAttribute('data-lbl'),name);
          refQuiet(tx,function(){p.setAttribute('data-lbl',v);});
          if(tx.isContentEditable&&tx.__jvFlush){
            var j=tx.__jvJ;if(j) j.dirty=true;
            tx.__jvFlush();
            return true;
          }
        }
      }
    }
    return refLabelSet(pres,loc,t.kind,name);
  }
  /* A member read again on the next refIndex. Its walk is memoised on the
     object it was read from, and in the desktop app a closed member with no
     draft is changed in place (closedDeckEdit): the object stays the same,
     so the old walk would be kept and a label just minted there would read
     "[missing fig:...]" until the page was reloaded. */
  function refForget(deck){
    if(deck) delete refMemMemo[deck];
    refIdxMemo=null;
  }
  function refLabelClosed(deck,t,name){
    var hit=closedDeckEdit(deck,function(d){return refLabelSet(d,t.loc,t.kind,name);});
    if(hit) refForget(deck);
    if(hit&&typeof folderOweDeck==='function') folderOweDeck(deck);
    return hit;
  }
  /* The one writer of a label. The deck on screen is changed in place (no
     redraw). One another window is editing is changed by that window
     (WIN_OPS.lbl), or here if it does not answer. A closed one is changed
     through its saved copy. A read-only member is never changed. */
  function refLabelPut(t,name){
    var deck=t&&t.file;
    if(!deck||!REF_NAME.test(name||'')) return false;
    var mem=refMembers();
    if(mem.ro[deck]||t.ro) return false;
    var held=(typeof winHolderOf==='function')&&winHolderOf(deck);
    if(pres&&pres.name===deck&&!(typeof winReadOnly==='function'&&winReadOnly(deck))){
      refLabelHere(t,name);
      markDirty(true);
      return true;
    }
    if(held&&typeof winOpSend==='function'){
      winOpSend(deck,'lbl',{loc:t.loc,kind:t.kind,name:name},function(){
        refLabelClosed(deck,t,name);});
      return true;
    }
    return refLabelClosed(deck,t,name);
  }
  /* a label for something that has none: a prefix for its kind and the
     first words of its caption, heading or slide (else the file's name, the
     notebook's, "untitled"), unique in the project. The name in use when it
     has one. */
  function refMint(t,I){
    if(!t) return '';
    if(t.lbls&&t.lbls.length) return t.lbls[0];
    var mem0=refMembers();
    if(t.ro||(mem0.ro[t.file])){
      if(t.names&&t.names.length) return t.names[0];
      /* the file by the name the dialog lists it by */
      var fnm=(mem0.short&&mem0.short[t.file])||t.file;
      toast('“'+fnm+'” is read only in this project, so nothing in “'+fnm
        +'” can be given a label here',5000);
      return '';
    }
    I=I||refIndex();
    var taken={};
    Object.keys(I.byName).forEach(function(n){taken[n]=1;});
    var texts=[t.words,(I.short&&I.short[t.file])||t.file,t.nbtitle||''];
    var name=refUnique(refSlug(REF_PFX[t.kind]||'ref:',texts),taken);
    if(!refLabelPut(t,name)) return (t.names&&t.names[0])||'';
    t.lbls.unshift(name);t.names.unshift(name);
    (I.byName[name]=I.byName[name]||[]).unshift(t);
    if(t.kind==='equation'&&!t.n) refIdxMemo=null;
    return name;
  }

  /* ---- A typed \label is lifted ---------------------------------------- */
  /* `\label{x}` taken out of paragraphs (pure: {h, st, lbl}) onto what it
     names: a heading or a "$$" paragraph itself, else the heading above.
     Returns how many were lifted; one with nowhere to go stays. */
  function refLiftParas(ps){
    var n=0,head=null;
    (ps||[]).forEach(function(p){
      var h=String(p.h||''),own=/^h[123]$/.test(p.st||'')
        ||h.indexOf('$$')>=0;
      if(/^h[123]$/.test(p.st||'')) head=p;
      if(h.indexOf('\\label')<0) return;
      var to=own?p:head;
      if(!to) return;
      var re=new RegExp(LABEL_RE.source,'g'),m,got=[],rs=refEnvRanges(h);
      while((m=re.exec(h))) if(!refInEnv(rs,m.index)) got.push(m[1]);
      if(!got.length) return;
      got.reverse().forEach(function(nm){to.lbl=refNamesPut(to.lbl,nm);});
      p.h=refStripOutside(h);
      n+=got.length;
    });
    return n;
  }
  /* ...out of a slide's box or title, as the box is left: a caption
     names its figure, a maths box itself, any other box or a title (in a
     presentation) its slide. True when the words changed. */
  function refLiftBox(idx){
    var s=pres&&pres.slides&&pres.slides[cur];
    if(!s) return false;
    var isT=(idx==='t'||idx==='s');
    var a=isT?null:annotByIdx(s,idx);
    if(!isT&&(!a||a.k!=='text'||a.flow)) return false;
    var txt=isT?String((idx==='t'?s.title:s.sub)||''):String(a.text||'');
    var html=(!isT&&a.html)?String(a.html):'';
    if((txt+html).indexOf('\\label')<0) return false;
    /* but not one on a line of a multi-line equation */
    var re=new RegExp(LABEL_RE.source,'g'),m,got=[],src=txt||html,rs=refEnvRanges(src);
    while((m=re.exec(src))) if(!refInEnv(rs,m.index)) got.push(m[1]);
    if(!got.length&&html&&src!==html){
      re.lastIndex=0;rs=refEnvRanges(html);
      while((m=re.exec(html))) if(!refInEnv(rs,m.index)) got.push(m[1]);
    }
    if(!got.length) return false;
    var lb=typeof isLogbook==='function'&&isLogbook();
    var to=null,what='',kind='';
    if(a&&a.capOf){
      to=capTargetOf(s,a);
      if(to){
        kind=capKind(to);
        var fm=figNumbers(),n=to.cap&&fm[to.cap]?fm[to.cap].n:0;
        what=capWord(to)+(n?' '+n:'');
      }
    } else if(a&&refIsEq(a)){to=a;kind='equation';what='the equation';}
    else if(!lb){to=s;kind='slide';what='Slide '+slideNo(cur);}
    if(!to){
      toast('Click a caption, equation or heading first, then add '
        +'the label',5000);
      return false;
    }
    got.slice().reverse().forEach(function(nm){to.lbl=refNamesPut(to.lbl,nm);});
    var strip=function(v){return refStripOutside(v).replace(/[ \t]+$/gm,'');};
    if(isT){
      if(idx==='t') s.title=strip(s.title); else s.sub=strip(s.sub);
    } else {
      a.text=strip(a.text);
      if(a.html) a.html=strip(a.html);
    }
    markDirty();
    toast('Labelled '+what+' as '+got[0],4000);
    return true;
  }
  /* what a \label in the paragraph ps[i] names: the paragraph itself when
     it is a heading or an equation, else the heading above it, else
     nothing */
  function refLbTarget(ps,i){
    var p=ps[i];
    if(!p) return null;
    var st=p.getAttribute('data-st')||'';
    if(/^h[123]$/.test(st)||String(p.textContent||'').indexOf('$$')>=0
       ||!!p.querySelector('mjx-container[display="true"]')) return p;
    for(var k=i-1;k>=0;k--)
      if(/^h[123]$/.test(ps[k].getAttribute('data-st')||'')) return ps[k];
    return null;
  }
  /* "Labelled the heading “Methods” as sec:methods" */
  function refLbSaid(to,name){
    var st=to.getAttribute('data-st')||'';
    toast('Labelled '+(/^h[123]$/.test(st)?'the heading “'
      +String(to.textContent||'').trim().slice(0,40)+'”':'the equation')
      +' as '+name,4000);
  }
  /* ...in a logbook's text, as its closing brace is typed (or words with
     one are pasted): one step of the box's undo that takes the token out
     and puts the name on the heading or equation it names */
  function refLiftLb(el){
    if(!el||!el.__jvJ&&!el.isContentEditable) return false;
    var ps=paraEls(el),todo=[];
    ps.forEach(function(p,i){
      if(String(p.textContent||'').indexOf('\\label')>=0) todo.push(i);});
    if(!todo.length) return false;
    var done=[],bad=false;
    edOp(el,function(){
      todo.forEach(function(i){
        var p=ps[i],to=refLbTarget(ps,i);
        var w=document.createTreeWalker(p,NodeFilter.SHOW_TEXT),n,hits=[];
        while((n=w.nextNode())){
          if(n.parentNode&&n.parentNode.closest&&n.parentNode.closest('.lb-ref,.lb-cite,.an-eqat')) continue;
          if(n.nodeValue.indexOf('\\label')>=0) hits.push(n);
        }
        /* not one on a line of a multi-line equation */
        var prs=refEnvRanges(p.textContent);
        hits.forEach(function(tn){
          var re=new RegExp(LABEL_RE.source,'g'),m,names=[],at=[],
            off=prs.length?refBeforeIn(tn).length:0;
          while((m=re.exec(tn.nodeValue))){
            if(prs.length&&refInEnv(prs,off+m.index)) continue;
            names.push(m[1]);at.push([m.index,m[0].length]);}
          if(!names.length) return;
          if(!to){bad=true;return;}
          var v=to.getAttribute('data-lbl');
          names.slice().reverse().forEach(function(nm){v=refNamesPut(v,nm);});
          to.setAttribute('data-lbl',v);
          /* deleteData, not a new nodeValue: the caret after the token
             keeps its place (a new value puts it at the node's start) */
          at.reverse().forEach(function(x){tn.deleteData(x[0],x[1]);});
          done.push({name:names[0],to:to});
        });
      });
    });
    /* the caret put back where it is: the browser's own idea of it goes
       stale when its words change under it, and Enter next did nothing */
    var sR=window.getSelection();
    if(sR&&sR.rangeCount){var rR=sR.getRangeAt(0).cloneRange();
      sR.removeAllRanges();sR.addRange(rR);}
    if(done.length){
      refLbSaid(done[0].to,done[0].name);
      if(el.__jvSoon) el.__jvSoon();
      if(typeof lbSettleSoon==='function') lbSettleSoon(0);
    } else if(bad) toast('Click a caption, equation or heading first, then '
      +'add the label',5000);
    return done.length>0;
  }

  /* ---- A logbook's text: references as atoms, equation numbers ---- */
  /* a change to the column that is drawing, not typing: no step of its
     undo (the records are taken and dropped) */
  function refQuiet(el,fn){
    var j=el&&el.__jvJ;
    if(!j){fn();return;}
    edFlush(el);
    j.mute++;
    try{fn();}
    finally{try{j.mo.takeRecords();}catch(e){}j.mute--;}
  }
  function lbRefAtom(raw){
    var s=document.createElement('span');
    s.className='lb-ref mathjax_ignore';
    s.setAttribute('contenteditable','false');
    var r=document.createElement('span');r.className='lb-ref-raw';
    r.textContent=raw;
    s.appendChild(r);
    lbRefLabel(s);
    return s;
  }
  function lbRefLabel(s,I){
    var raw=(s.querySelector('.lb-ref-raw')||s).textContent||'';
    var x=refExplain(raw,I);
    if(s.getAttribute('data-show')!==x.show) s.setAttribute('data-show',x.show);
    if(s.title!==x.title) s.title=x.title;
    s.classList.toggle('is-miss',!!x.miss);
  }
  /* the text before a node in its paragraph, for counting dollars */
  function refBeforeIn(tn){
    var p=tn.parentNode&&tn.parentNode.closest?tn.parentNode.closest('p'):null;
    if(!p) return '';
    try{
      var r=document.createRange();r.setStart(p,0);r.setEnd(tn,0);
      return r.toString();
    }catch(e){return '';}
  }
  /* and its words after the text node (a formula closes there) */
  function refAfterIn(tn){
    var p=tn.parentNode&&tn.parentNode.closest?tn.parentNode.closest('p'):null;
    if(!p) return '';
    try{
      var r=document.createRange();r.setStartAfter(tn);r.setEnd(p,p.childNodes.length);
      return r.toString();
    }catch(e){return '';}
  }
  /* each reference in a column drawn as what it reads: an atom the caret
     steps over, its token kept underneath (so the words saved, searched
     and copied are the token); not inside maths, which MathJax sets */
  function lbRefDecorate(tx){
    if(!tx) return;
    if(String(tx.textContent||'').indexOf('\\')>=0){
      var re=new RegExp(REF_RE.source,'g'),
        walk=document.createTreeWalker(tx,NodeFilter.SHOW_TEXT),hits=[],n;
      while((n=walk.nextNode())){
        var pe=n.parentNode;
        if(pe&&pe.closest&&pe.closest('.lb-cite,.lb-ref,.an-eqat')) continue;
        re.lastIndex=0;
        if(re.test(n.nodeValue)) hits.push(n);
      }
      hits.forEach(function(tn){
        var v=tn.nodeValue,frag=document.createDocumentFragment(),at=0,m,
          before=refBeforeIn(tn),whole=before+v+refAfterIn(tn),any=false;
        re.lastIndex=0;
        while((m=re.exec(v))){
          /* a reference inside a formula is the formula's */
          if(texInside(whole,before.length+m.index)) continue;
          if(m.index>at) frag.appendChild(document.createTextNode(v.slice(at,m.index)));
          frag.appendChild(lbRefAtom(m[0]));
          at=m.index+m[0].length;any=true;
        }
        if(!any) return;
        if(at<v.length) frag.appendChild(document.createTextNode(v.slice(at)));
        tn.parentNode.replaceChild(frag,tn);
      });
    }
    refRelabel(tx);
  }
  /* what every atom reads and every equation's number, again (a target
     added, moved or renamed anywhere in the project) */
  function refRelabel(tx){
    if(!tx||!pres) return;
    refPagesMemo=null;   /* the pages as laid out now */
    refHnSync();
    var atoms=tx.querySelectorAll('.lb-ref'),
      lbl=tx.querySelector('p[data-lbl],p[data-eqn],p[data-eqno]');
    /* and each heading's number, while the logbook numbers them, and the
       "Table 2." a table's caption begins with */
    var hn=!!pres.lbhn||!!tx.querySelector('p[data-hno],p[data-st="tcap"]');
    if(!atoms.length&&!lbl&&!hn) return;
    var I=refIndex(),key=tx._lbKey||'';
    refQuiet(tx,function(){
      [].forEach.call(atoms,function(s){lbRefLabel(s,I);});
      if(!lbl&&!hn) return;
      paraEls(tx).forEach(function(p,pi){
        var t=I.open.paras[key+'|'+pi];
        var want=(t&&t.kind==='equation'&&t.n&&!t.lines)?refEqDrawn(t):'';
        refEqPut(p,want,(pres.eqno&&pres.eqno.s==='l')?'l':'');
        var hw=(pres.lbhn&&t&&t.kind==='section'&&t.sn)?t.sn
          :(t&&t.kind==='table'&&t.n)?refOne('autoref',t)+'.':'';
        if((p.getAttribute('data-hno')||'')!==hw){
          if(hw) p.setAttribute('data-hno',hw);
          else p.removeAttribute('data-hno');
        }
      });
    });
  }
  /* ---- Number headings (a logbook's References > Contents) ----
     A switch on the logbook (`lbhn`): its headings wear 1, 1.1, 1.1.1,
     counted through every section, beside their words (drawn, never
     stored). The contents page and the Word file carry them, and \ref to a
     heading reads its number. */
  function refHnSync(){
    var b=$('#lb-hnum');
    if(!b) return;
    var on=!!(pres&&pres.lbhn);
    if(b.getAttribute('aria-pressed')!==String(on)){
      b.setAttribute('aria-pressed',String(on));
      b.classList.toggle('on',on);
    }
  }
  function refHnToggle(){
    if(!pres||!(typeof isLogbook==='function'&&isLogbook())) return;
    lbSwitch('lbhn',function(){
      refIdxMemo=null;refOpenMemo=null;
      refHnSync();
      lbRerender();
    });
    toast(pres.lbhn?'Headings numbered 1, 1.1, 1.1.1':'Headings not numbered',6000);
  }
  /* A reference typed whole: its closing brace has just been typed in a
     logbook's text. It becomes an atom at once (one step of the box's undo)
     and a \label is lifted. */
  function refClosedLb(el,node,off){
    if(!el||!node||node.nodeType!==3) return false;
    if(String(node.nodeValue).indexOf('\\label')>=0) return refLiftLb(el);
    var v=node.nodeValue.slice(0,off);
    var m=new RegExp('(?:'+REF_RE.source+')$').exec(v);
    if(!m) return false;
    var pre=(refBeforeIn(node)+v.slice(0,m.index)).replace(/\\\$/g,'');
    if(((pre.match(/\$/g)||[]).length)%2===1) return false;
    var sel=window.getSelection(),len=m[0].length;
    edOp(el,function(){
      var s2=window.getSelection(),rr=s2.getRangeAt(0),atom=lbRefAtom(m[0]);
      rr.insertNode(atom);
      var r2=document.createRange();r2.setStartAfter(atom);r2.collapse(true);
      s2.removeAllRanges();s2.addRange(r2);
      lbTrackNew(el,atom);
    },function(){
      var r=document.createRange();r.setStart(node,off-len);r.setEnd(node,off);
      sel.removeAllRanges();sel.addRange(r);
      document.execCommand('delete',false,null);
    });
    if(el.__jvSoon) el.__jvSoon();
    return true;
  }
  /* another file of the project changed (here, or in another window): what
     refers to it reads it again */
  var refOtherT=null;
  function refOtherChanged(name){
    if(!pres||!name||name===pres.name||deckEl.hidden) return;
    var mem=refMembers();
    if(mem.names.indexOf(name)<0) return;
    clearTimeout(refOtherT);
    refOtherT=setTimeout(function(){
      if(!pres||deckEl.hidden) return;
      var lb=typeof isLogbook==='function'&&isLogbook();
      var tx=lb&&lbTx();
      if(tx) refRelabel(tx);
      /* the slide's boxes drawn again only when one holds a reference (a
         figure number or a citation reads nothing of another file), and
         never under an open editor: a title, a Markdown box and a table
         cell are typed in plaintext-only, which activeTextEditable does
         not count, so the redraw took away the words being typed and the
         next Backspace deleted the box still picked. liveEditors counts
         every open one. */
      if(lb||liveEditors().length) return;
      var l=stage.querySelector('.annot-layer'),s=pres.slides[cur];
      var re=new RegExp(REF_RE.source);
      if(l&&s&&(s.annots||[]).some(function(a){
        return a&&a.k==='text'&&re.test(String(a.text||a.html||''));})){
        renderAnnots(l,s);
        if(mode==='edit') paintSel(l);
      }
    },150);
  }

  /* ---- Going to what a reference points at ---- */
  function refGoHere(name){
    var I=refIndex(),ts=I.byName[name],t=ts&&ts[0];
    if(!t||t.file!==I.here) return;
    if(t.loc&&t.loc.sec!=null&&t.loc.pi!=null&&typeof lbGoPara==='function'){
      lbGoPara(t.loc.pi,t.loc.sec);return;}
    flushTextEdits();
    if(typeof go==='function'&&t.si!=null&&t.si!==cur) go(t.si);
  }
  function refGo(name){
    var I=refIndex(),ts=I.byName[name],t=ts&&ts[0];
    if(!t){toast('Nothing in this project is labelled '+name);return;}
    if(t.file!==I.here){
      if(I.bn&&typeof projTabShow==='function'){
        /* from a file open by itself, the other opens by itself too */
        if(projAlone()) choosePresentation(t.file);
        else projTabShow(I.bn,'d:'+t.file);
        setTimeout(function(){refGoHere(name);},450);
      }
      return;
    }
    refGoHere(name);
  }

  /* ---- The typing list (#ref-pop) ----
     Typing `\ref{` (any of the six, `\label{`, `\cite{`) or `[@` in a box, a
     title, a cell or a logbook's text opens a list under the caret of what
     can go there, narrowed as the user types. Arrow keys move, Enter or Tab
     puts the one picked in, and Escape closes it and keeps what was typed.
     A closing brace, leaving the box or the caret leaving the token also
     close it. It is not on the overlay stack: the caret stays in the words
     the whole time. */
  var refPopQ=null,refPopRows=[],refPopAt=0;
  function refPopEl(){
    var p=$('#ref-pop');
    if(p) return p;
    p=document.createElement('div');
    p.id='ref-pop';p.className='ref-pop';p.hidden=true;
    p.setAttribute('role','listbox');
    p.addEventListener('mousedown',function(e){e.preventDefault();});
    (deckEl||document.body).appendChild(p);
    return p;
  }
  function refPopClose(){
    refPopQ=null;refPopRows=[];
    var p=$('#ref-pop');
    if(p&&!p.hidden) p.hidden=true;
  }
  function refCaretRect(){
    var s=window.getSelection();
    if(!s||!s.rangeCount) return null;
    var r=s.getRangeAt(0).cloneRange();r.collapse(true);
    var rc=(r.getClientRects&&r.getClientRects()[0])||r.getBoundingClientRect();
    if((!rc||(!rc.width&&!rc.height&&!rc.left&&!rc.top))&&s.focusNode){
      var e=s.focusNode.nodeType===1?s.focusNode:s.focusNode.parentNode;
      if(e&&e.getBoundingClientRect) rc=e.getBoundingClientRect();
    }
    return rc;
  }
  /* the input of a box being typed in (editableText's last listener, a
     table cell's): `idx` is the box's, for the ones never listed in */
  function refTyped(el,e,idx){
    if(!el||el.__jvOp||!el.isContentEditable) return;
    var t=(e&&e.inputType)||'';
    if(e&&e.isComposing) return;
    var s=pres.slides[cur],a=(typeof idx==='number'&&s)?annotByIdx(s,idx):null;
    if(a&&(a.font==='mono'||a.k==='code')){refPopClose();return;}
    var lb=!!(el.classList&&el.classList.contains('lb-tx'));
    if(t==='insertFromPaste'||t==='insertFromDrop'){
      refPopClose();
      if(lb&&String(el.textContent||'').indexOf('\\label')>=0) refLiftLb(el);
      return;
    }
    if(t!=='insertText'&&t!=='insertCompositionText'&&t!=='deleteContentBackward'){
      refPopClose();return;}
    var sel=window.getSelection();
    if(!sel||!sel.rangeCount||!sel.isCollapsed){refPopClose();return;}
    var node=sel.focusNode,off=sel.focusOffset;
    if(!node||node.nodeType!==3||!el.contains(node)){refPopClose();return;}
    var dt=String((e&&e.data)||'');
    if(t==='insertText'&&dt&&dt.charCodeAt(dt.length-1)===125){
      refPopClose();
      /* a reference closed, or a named value's name */
      if(lb&&!refClosedLb(el,node,off)) valClosedLb(el,node,off);
      return;
    }
    var q=refTokenAt(el,node,off);
    if(!q){refPopClose();return;}
    q.el=el;q.node=node;q.off=off;q.idx=idx;q.lb=lb;
    refPopShow(q);
  }
  /* the token being typed at the caret: {cmd, head, part, len} */
  function refTokenAt(el,node,off){
    /* the whole token is in the words the caret is in (below), so those
       words say first whether there is one: the line (caseNodes, a walk
       of the whole box -- a logbook's whole text) only when there is */
    var pre=String(node.nodeValue||'').slice(Math.max(0,off-160),off);
    if(!REF_TYPING.test(pre)&&!REF_TYPING_AT.test(pre)) return null;
    var line=acLine(el,node,off);
    if(line==null) return null;
    var inM=acGuarded(line),q=null;
    var m=REF_TYPING.exec(line);
    if(m){
      if(inM&&m[1]!=='label') return null;
      var typed=m[0];
      q={cmd:m[1],head:typed.slice(0,typed.indexOf('\x7b')+1),part:m[2],len:typed.length};
    } else if(!inM){
      var m2=REF_TYPING_AT.exec(line);
      if(m2) q={cmd:'@',head:'[@',part:m2[1],len:m2[0].length};
    }
    if(!q) return null;
    /* the whole token in the words the caret is in */
    if(off<q.len||node.nodeValue.slice(off-q.len,off)!==line.slice(-q.len)) return null;
    /* the name being typed, after the last comma; what is before it is
       kept as it was typed, the space after a comma too */
    q.last=q.part.slice(q.part.lastIndexOf(',')+1).replace(/^\s+/,'');
    q.pre=q.part.slice(0,q.part.length-q.last.length);
    return q;
  }
  /* what the list offers for a query */
  function refCandidates(cmd,last,only){
    var lw=String(last||'').toLowerCase(),I=refIndex();
    var out=I.list.filter(function(t){
      if((t.kind==='figure'||t.kind==='table'||t.kind==='listing')&&!t.n&&!t.unplaced)
        return false;
      if(only==='figtab'&&t.kind!=='figure'&&t.kind!=='table'&&t.kind!=='listing')
        return false;
      if(only&&only!=='figtab'&&only!=='all'&&t.kind!==only) return false;
      if(!lw) return true;
      var hay=(t.names.join(' ')+' '+t.words+' '+refOne('autoref',t)+' '
        +((I.short&&I.short[t.file])||t.file)).toLowerCase();
      return hay.indexOf(lw)>=0;
    });
    var here=I.here;
    var rank=function(t){
      return (t.file===here?0:1)*10+((cmd==='eqref'&&t.kind!=='equation')?1:0);};
    out=out.map(function(t,i){return {t:t,i:i};}).sort(function(x,y){
      return (rank(x.t)-rank(y.t))||(x.i-y.i);}).map(function(x){return x.t;});
    return out;
  }
  /* what a `\label{` here would name, for the list's suggestion */
  function refLabelHereKind(q){
    if(q.lb){
      var s=window.getSelection(),p=s&&s.rangeCount?paraAt(q.el,s.focusNode,s.focusOffset):null;
      if(!p) return {kind:'section',words:''};
      var st=p.getAttribute('data-st')||'';
      if(String(p.textContent||'').indexOf('$$')>=0) return {kind:'equation',words:p.textContent};
      if(/^h[123]$/.test(st)) return {kind:'section',words:p.textContent};
      var ps=paraEls(q.el),i=ps.indexOf(p);
      for(var k=i-1;k>=0;k--) if(/^h[123]$/.test(ps[k].getAttribute('data-st')||''))
        return {kind:'section',words:ps[k].textContent};
      return {kind:'section',words:''};
    }
    var sl=pres.slides[cur],a=(typeof q.idx==='number')?annotByIdx(sl,q.idx):null;
    if(a&&a.capOf){
      var f=capTargetOf(sl,a);
      return {kind:f?capKind(f):'figure',words:a.text||''};
    }
    if(a&&refIsEq(a)) return {kind:'equation',words:a.text||''};
    return {kind:'slide',words:refSlideWords(sl)};
  }
  function refPopShow(q){
    var p=refPopEl(),rows=[],I=null;
    if(q.cmd==='@'||/^cite/.test(q.cmd)){
      var lib=(typeof bibLib==='function')?bibLib():{},lw=q.last.toLowerCase();
      Object.keys(lib||{}).sort().forEach(function(k){
        var e=lib[k]||{},hay=(k+' '+(e.author||'')+' '+(e.title||'')).toLowerCase();
        if(lw&&hay.indexOf(lw)<0) return;
        rows.push({cite:k,e:e});
      });
    } else if(q.cmd==='label'){
      I=refIndex();
      var hk=refLabelHereKind(q);
      var taken={};Object.keys(I.byName).forEach(function(n){taken[n]=1;});
      var sug=refUnique(refSlug(REF_PFX[hk.kind]||'ref:',[hk.words,
        (I.short&&I.short[I.here])||I.here]),taken);
      if(q.last&&q.last!==sug&&REF_NAME.test(q.last)){
        var used=I.byName[q.last];
        rows.push({label:q.last,warn:used&&used.length
          ?'already used'+(used[0].file!==I.here?' in '
            +((I.short&&I.short[used[0].file])||used[0].file):' in this file'):''});
      }
      if(!q.last||sug.indexOf(q.last)===0||(sug.toLowerCase().indexOf(q.last.toLowerCase())>=0))
        rows.push({label:sug,warn:''});
      if(!rows.length) rows.push({label:sug,warn:''});
    } else {
      I=refIndex();
      refCandidates(q.cmd,q.last).slice(0,60).forEach(function(t){rows.push({t:t});});
    }
    refPopQ=q;refPopRows=rows;refPopAt=0;
    refPopDraw(p,q,I);
    var rc=refCaretRect();
    if(!rc){refPopClose();return;}
    p.hidden=false;
    floatMenu({getBoundingClientRect:function(){return rc;}},p);
  }
  function refKindIcon(k){
    return bic({figure:'image',table:'table',equation:'maths',section:'outline',
      slide:'present',listing:'code'}[k]||'tag')||bic('tag');
  }
  function refPopDraw(p,q,I){
    p.innerHTML='';
    if(!refPopRows.length){
      var none=document.createElement('div');none.className='ref-pop-none';
      none.textContent=(q.cmd==='@'||/^cite/.test(q.cmd))
        ?'No reference matches “'+q.last+'”'
        :'Nothing numbered matches “'+q.last+'”';
      p.appendChild(none);
      return;
    }
    refPopRows.forEach(function(r,i){
      var b=document.createElement('div');
      b.className='ref-pop-row'+(i===refPopAt?' on':'');
      b.setAttribute('role','option');
      b.setAttribute('aria-selected',i===refPopAt?'true':'false');
      var ic=document.createElement('span');ic.className='ref-pop-ic';
      var w1=document.createElement('span');w1.className='ref-pop-n';
      var w2=document.createElement('span');w2.className='ref-pop-lbl';
      var w3=document.createElement('span');w3.className='ref-pop-w';
      if(r.t){
        ic.innerHTML=refKindIcon(r.t.kind);
        w1.textContent=r.t.kind==='equation'&&!r.t.n?'Equation':refOne('autoref',r.t);
        /* the label that goes in: its own, else one is made as it is
           picked -- a figure's caption id (names[]) is shown only for a
           read-only file's, where that id is what goes in */
        w2.textContent=r.t.lbls[0]||(r.t.ro&&r.t.names[0])||'(a new label)';
        w3.textContent=refWords(r.t);
        if(r.t.unplaced) w3.textContent='a picture of the project, not placed yet';
        else if(r.t.file!==I.here){
          var inn=document.createElement('span');inn.className='ref-pop-in';
          inn.textContent='in '+((I.short&&I.short[r.t.file])||r.t.file);
          w3.appendChild(document.createTextNode(' '));w3.appendChild(inn);
        }
      } else if(r.cite){
        ic.innerHTML=bic('link');
        w1.textContent=r.cite;
        w3.textContent=[r.e.author,r.e.year,r.e.title].filter(Boolean).join(', ');
      } else {
        ic.innerHTML=bic('tag');
        w1.textContent='Label';
        w2.textContent=r.label;
        w3.textContent=r.warn||'a name for what this \\label names';
        if(r.warn) w3.classList.add('ref-pop-warn');
      }
      b.appendChild(ic);b.appendChild(w1);b.appendChild(w2);b.appendChild(w3);
      if(r.t&&r.t.thumb){
        var im=document.createElement('img');im.className='ref-pop-th';im.alt='';
        im.src=r.t.thumb;b.appendChild(im);
      }
      b.addEventListener('mousedown',function(e){e.preventDefault();});
      b.addEventListener('click',function(e){
        e.preventDefault();e.stopPropagation();refPopAt=i;refPopAccept();});
      p.appendChild(b);
    });
  }
  function refPopMove(d){
    if(!refPopRows.length) return;
    refPopAt=(refPopAt+d+refPopRows.length)%refPopRows.length;
    var p=$('#ref-pop');
    if(!p) return;
    [].forEach.call(p.querySelectorAll('.ref-pop-row'),function(b,i){
      b.classList.toggle('on',i===refPopAt);
      b.setAttribute('aria-selected',i===refPopAt?'true':'false');
      if(i===refPopAt&&b.scrollIntoView) b.scrollIntoView({block:'nearest'});
    });
  }
  /* puts the one picked in: the typed token is replaced by the whole one,
     as one step of the box's undo (Ctrl+Z gives back what was typed) */
  function refPopAccept(){
    var q=refPopQ,r=refPopRows[refPopAt];
    refPopClose();
    if(!q||!r) return false;
    var el=q.el,name='',close='\x7d';
    if(r.t){name=refMint(r.t);if(!name) return false;}
    else if(r.cite){name=r.cite;if(q.cmd==='@') close=']';}
    else name=r.label;
    var tok=q.head+q.pre+name+close;
    var sel=window.getSelection();
    var node=q.node,off=q.off,len=q.len;
    if(!node||!node.isConnected||node.nodeValue.length<off){return false;}
    function cut(){
      var rg=document.createRange();rg.setStart(node,off-len);rg.setEnd(node,off);
      sel.removeAllRanges();sel.addRange(rg);
    }
    if(q.lb&&q.cmd==='label'){
      /* the label goes straight onto what it names, as one step of the
         box's undo: what was typed of `\label{` taken out and the name
         put on the heading or equation. (It was the whole token typed in
         and then lifted, two steps: one Ctrl+Z left `\label{name}` in
         the words and the heading with no label.) */
      var ps0=paraEls(el),to=refLbTarget(ps0,ps0.indexOf(paraAt(el,node,off)));
      if(!to){
        edOp(el,function(){
          try{document.execCommand('insertText',false,tok);}catch(e){}
        },function(){cut();document.execCommand('delete',false,null);});
        toast('Click a caption, equation or heading first, then add '
          +'the label',5000);
        return true;
      }
      edOp(el,function(){
        to.setAttribute('data-lbl',refNamesPut(to.getAttribute('data-lbl'),name));
      },function(){cut();document.execCommand('delete',false,null);});
      var sR=window.getSelection();
      if(sR&&sR.rangeCount){var rR=sR.getRangeAt(0).cloneRange();
        sR.removeAllRanges();sR.addRange(rR);}
      refLbSaid(to,name);
      if(el.__jvSoon) el.__jvSoon();
      if(typeof lbSettleSoon==='function') lbSettleSoon(0);
      return true;
    }
    if(el.__jvJ){
      edOp(el,function(){
        var s2=window.getSelection();
        if(q.lb&&(r.t||r.cite)){
          var rr=s2.getRangeAt(0),atom=r.t?lbRefAtom(tok):lbCiteAtom(tok);
          rr.insertNode(atom);
          var r2=document.createRange();r2.setStartAfter(atom);r2.collapse(true);
          s2.removeAllRanges();s2.addRange(r2);
          lbTrackNew(el,atom);
        } else {
          try{document.execCommand('insertText',false,tok);}catch(e){}
        }
      },function(){cut();document.execCommand('delete',false,null);});
      if(el.__jvSoon) el.__jvSoon();
      if(q.lb&&typeof lbSettleSoon==='function') lbSettleSoon(0);
    } else {
      cut();
      try{document.execCommand('insertText',false,tok);}catch(e){}
    }
    return true;
  }
  /* the caret left the token, or the box: the list goes */
  function refPopCheck(){
    var q=refPopQ;
    if(!q) return;
    var s=window.getSelection();
    if(!q.el.isConnected||document.activeElement!==q.el&&!q.el.contains(document.activeElement)
       ||!s||!s.rangeCount||!s.isCollapsed){refPopClose();return;}
    var node=s.focusNode,off=s.focusOffset;
    if(node!==q.node||off!==q.off){
      var q2=(node&&node.nodeType===3&&q.el.contains(node))?refTokenAt(q.el,node,off):null;
      if(!q2||q2.cmd!==q.cmd) refPopClose();
    }
  }

  /* ---- Insert reference (#ref-dlg) --------------------------------------
     Every numbered thing in the project, by file (this one first): a
     picture's thumbnail, its number, its words and its label, and
     Rename. Search, the kinds as chips, and "Insert as" 3 · Figure 3 ·
     (3) · words. A press puts the reference where the caret was when the
     door was pressed (noted on its mousedown): in a box's words, in a
     logbook's text, else the selected box, else a new small box. */
  var refCaret=null,refDlgO={};
  var REF_AS=[['num','3','The number alone (\\ref)'],
    ['word','Figure 3','The kind and number (\\autoref)'],
    ['paren','(3)','The number in brackets (\\eqref)'],
    ['name','words','The caption or heading (\\nameref)'],
    ['page','page 3','The page number (\\cpageref)']];
  var REF_AS_CMD={num:'ref',word:'autoref',paren:'eqref',name:'nameref',
    page:'cpageref'};
  /* the caret as the door is pressed, before the press takes the focus */
  function refDlgNote(){
    refCaret=null;
    var el=activeTextEditable(),sel=window.getSelection();
    if(!el||!sel||!sel.rangeCount) return;
    var r=sel.getRangeAt(0);
    if(!el.contains(r.startContainer)) return;
    if(el.classList.contains('lb-tx')){
      if(typeof lbCaretNote==='function') lbCaretNote();
      var p=paraAt(el,r.startContainer,r.startOffset),pre=document.createRange();
      var before='';
      if(p){try{pre.setStart(p,0);pre.setEnd(r.startContainer,r.startOffset);
        before=pre.toString();}catch(e){}}
      refCaret={lb:1,before:before};
      return;
    }
    var it=el.closest?el.closest('.an-item[data-idx]'):null;
    if(!it) return;
    var o=runOffsets(el,r);
    refCaret={idx:it.getAttribute('data-idx'),o:o,
      before:String(el.textContent||'').slice(0,o.s)};
  }
  function refAsGet(){
    var v=lsGet(PFX+'ref-as');
    return REF_AS_CMD[v]?v:'word';
  }
  function refDlgEl(){
    var d=$('#ref-dlg');
    if(d) return d;
    d=document.createElement('div');
    d.id='ref-dlg';d.className='sh-menu ref-dlg';d.hidden=true;
    d.setAttribute('role','dialog');
    d.setAttribute('aria-label','Cross-reference');
    d.addEventListener('mousedown',function(e){
      if(!(e.target.closest&&e.target.closest('input,textarea,select'))) e.preventDefault();});
    d.addEventListener('keydown',function(e){
      /* the deck's own keys stay out of the search */
      if(e.key!=='Escape') keysHeld(e);
    });
    (deckEl||document.body).appendChild(d);
    return d;
  }
  /* opts: {only: 'figtab' | a kind, idx: a box to put it in} */
  function refDlgOpen(btn,opts){
    opts=opts||{};
    refPopClose();
    var d=refDlgEl();
    refDlgO={only:opts.only||'all',q:'',idx:opts.idx,at:opts.at||refCaret,sel:0};
    refCaret=null;
    refDlgDraw();
    /* a tick later: an overlay shown from a click (a menu's row) is
       otherwise closed by that same click reaching the document */
    setTimeout(function(){
      overlayShow(btn||null,d);
      var et=$('#edit-tools'),rb=et?et.getBoundingClientRect():null;
      if(rb&&rb.bottom>0&&rb.width>rb.height){
        d.style.top=Math.round(rb.bottom+8)+'px';
        d.style.maxHeight='calc(100vh - '+Math.round(rb.bottom+24)+'px)';
      }
      var sr=d.querySelector('.ref-dlg-q');
      if(sr) try{sr.focus({preventScroll:true});}catch(e){}
    },0);
  }
  function refDlgClose(){
    var d=$('#ref-dlg');
    if(d&&!d.hidden) overlayHide(d);
  }
  /* references here that lead nowhere, and names that are two things */
  function refProblems(I){
    var out=[],seen={};
    (pres.slides||[]).forEach(function(sl,si){
      var texts=[sl.title,sl.sub,sl.notes];
      (sl.annots||[]).forEach(function(a){if(a&&a.k==='text') texts.push(a.text);});
      texts.forEach(function(v){
        v=String(v||'');
        if(v.indexOf('\\')<0) return;
        var re=new RegExp(REF_RE.source,'g'),m;
        while((m=re.exec(v))){
          m[3].split(',').forEach(function(n){
            n=n.trim();
            var h=refLook(I,n);
            if(h.t||seen['m'+n]) return;
            seen['m'+n]=1;
            out.push({say:refMissWords(h)+' on '+(isLogbook()?'page ':'slide ')+slideNo(si),
              si:si,name:''});
          });
        }
      });
    });
    if(isLogbook()){
      var fl=[pres.flow].concat(Object.keys(pres.flows||{}).map(function(k){
        return pres.flows[k];}));
      fl.forEach(function(f){
        var v=String((f&&f.text)||'');
        var re=new RegExp(REF_RE.source,'g'),m;
        while((m=re.exec(v))) m[3].split(',').forEach(function(n){
          n=n.trim();
          var h=refLook(I,n);
          if(h.t||seen['m'+n]) return;
          seen['m'+n]=1;
          out.push({say:refMissWords(h)+' in the text',si:-1,name:''});
        });
      });
    }
    Object.keys(I.byName).forEach(function(n){
      var ts=I.byName[n];
      if(ts.length<2||seen['d'+n]) return;
      if(ts.every(function(t){return t===ts[0];})) return;
      seen['d'+n]=1;
      out.push({say:n+' labels '+ts.length+' things; '+refThing(ts[0])+' in '
        +(ts[0].file===I.here?'this file':((I.short&&I.short[ts[0].file])||ts[0].file))
        +' is used',name:n,si:-1});
    });
    return out;
  }
  function refDlgDraw(){
    var d=refDlgEl(),o=refDlgO,I=refIndex();
    d.innerHTML='';
    function el(tag,cls,txt,host){
      var e=document.createElement(tag);if(cls) e.className=cls;
      if(txt!=null) e.textContent=txt;
      (host||d).appendChild(e);return e;
    }
    function btn(host,ic,lab,title,fn,cls){
      var b=el('button','dbtn'+(cls?' '+cls:''),null,host);b.type='button';
      b.innerHTML=(ic?bic(ic):'')+'<span>'+esc(lab)+'</span>';
      if(title) b.title=title;
      b.addEventListener('click',function(e){e.preventDefault();e.stopPropagation();fn(b);});
      return b;
    }
    var head=el('div','ref-dlg-head');
    el('span','ref-dlg-t','Cross-reference',head);
    var q=el('input','ref-dlg-q',null,head);
    q.type='search';q.placeholder='Find by number, words or label';
    q.value=o.q||'';
    q.setAttribute('aria-label','Find');
    q.addEventListener('input',function(){o.q=q.value;o.sel=0;refDlgRows();});
    btn(head,'exit','Close','Close (Esc)',refDlgClose,'ref-dlg-x');
    var chips=el('div','ref-dlg-chips'),any=false,kinds=0;
    /* the kinds there are, and no others (a logbook has no slides) */
    var have={};
    refCandidates('','','').forEach(function(t){
      any=true;if(!have[t.kind]) kinds++;have[t.kind]=1;});
    [['all','All'],['figure','Figures'],['table','Tables'],['equation','Equations'],
     ['listing','Listings'],['section','Sections'],['slide','Slides']].filter(function(c){
      return c[0]==='all'||have[c[0]]||o.only===c[0];
    }).forEach(function(c){
      var on=o.only===c[0]||(o.only==='figtab'
        &&(c[0]==='figure'||c[0]==='table'||c[0]==='listing'));
      var b=btn(chips,'',c[1],'',
        function(){o.only=c[0];o.sel=0;refDlgDraw();},'ref-chip');
      b.setAttribute('aria-pressed',on?'true':'false');
    });
    /* one kind needs no choosing, and nothing needs no way to put it in */
    chips.hidden=kinds<2&&o.only==='all';
    var as=el('div','ref-dlg-as');
    as.hidden=!any;
    el('span','ref-dlg-lab','Insert as',as);
    var cur0=refAsGet();
    REF_AS.forEach(function(x){
      var b=btn(as,'',x[1],x[2],function(){
        lsSet(PFX+'ref-as',x[0],true);refDlgDraw();},'ref-as');
      b.setAttribute('aria-pressed',x[0]===cur0?'true':'false');
      b.setAttribute('data-as',x[0]);
    });
    var probs=refProblems(I);
    if(probs.length){
      var st=el('div','ref-dlg-probs');
      probs.slice(0,6).forEach(function(p){
        var row=el('div','ref-dlg-prob',null,st);
        el('span','',p.say,row);
        btn(row,'locate','Go to','Go there',function(){
          refDlgClose();
          if(p.name) refGo(p.name);
          else if(p.si>=0&&typeof go==='function'){flushTextEdits();go(p.si);}
        });
      });
    }
    el('div','ref-dlg-body');
    el('div','ref-dlg-foot',any?'Not listed? Give the picture or table a '
      +'numbered caption (References › Insert caption).'
      :'Give a picture or table a numbered caption first (References › '
      +'Insert caption).');
    refDlgRows();
  }
  function refDlgRows(){
    var d=$('#ref-dlg');
    if(!d) return;
    var body=d.querySelector('.ref-dlg-body'),o=refDlgO,I=refIndex();
    if(!body) return;
    body.innerHTML='';
    var only=o.only==='all'?'':o.only;
    var ts=refCandidates('',o.q,only);
    if(!ts.length){
      var e=document.createElement('p');e.className='ref-dlg-none';
      e.textContent=o.q?'Nothing numbered matches “'+o.q+'”'
        :'Nothing '+(only?'of this kind ':'')+'is numbered in this '
          +(I.bn?'project':'file')+' yet.';
      body.appendChild(e);
      return;
    }
    var lastFile=null;
    ts.slice(0,300).forEach(function(t,i){
      if(t.file!==lastFile){
        lastFile=t.file;
        var h=document.createElement('div');h.className='ref-dlg-file';
        h.textContent=t.file===I.here?'This file'
          :((I.short&&I.short[t.file])||t.file);
        body.appendChild(h);
      }
      var r=document.createElement('div');
      r.className='ref-dlg-row'+(i===o.sel?' on':'');
      r.setAttribute('role','button');r.tabIndex=-1;
      var th=document.createElement('span');th.className='ref-dlg-th';
      if(t.thumb){var im=document.createElement('img');im.alt='';im.src=t.thumb;th.appendChild(im);}
      else th.innerHTML=refKindIcon(t.kind);
      r.appendChild(th);
      var n=document.createElement('span');n.className='ref-dlg-n';
      n.textContent=t.kind==='equation'&&!t.n?'Equation (numbered when put in)'
        :refOne('autoref',t);
      r.appendChild(n);
      var w=document.createElement('span');w.className='ref-dlg-w';
      /* an equation as it reads, not its TeX */
      var ww=refWords(t);
      if(t.kind==='equation'&&typeof texPlain==='function')
        ww=texPlain(String(ww||'').replace(/^\s*\$\$?/,'')
          .replace(/\$\$?\s*$/,''));
      w.textContent=ww;r.appendChild(w);
      var l=document.createElement('span');l.className='ref-dlg-lbl';
      l.textContent=t.lbls[0]||'';
      r.appendChild(l);
      if(!t.ro){
        var rn=document.createElement('button');rn.type='button';
        rn.className='dbtn ref-dlg-rn';
        rn.innerHTML=bic('pen')+'<span>Rename</span>';
        rn.title='Give '+refThing(t)+(t.lbls.length?' another label':' a label');
        rn.addEventListener('click',function(e){
          e.preventDefault();e.stopPropagation();refRename(t);});
        r.appendChild(rn);
      }
      r.title='Refer to '+refThing(t)+' where you were typing';
      r.addEventListener('click',function(e){
        e.preventDefault();e.stopPropagation();refDlgPick(t);});
      body.appendChild(r);
    });
  }
  function refDlgKey(e){
    var d=$('#ref-dlg'),o=refDlgO;
    if(!d||d.hidden) return false;
    var rows=d.querySelectorAll('.ref-dlg-row');
    if(e.key==='ArrowDown'||e.key==='ArrowUp'){
      if(!rows.length) return true;
      o.sel=(o.sel+(e.key==='ArrowDown'?1:-1)+rows.length)%rows.length;
      [].forEach.call(rows,function(r,i){r.classList.toggle('on',i===o.sel);
        if(i===o.sel&&r.scrollIntoView) r.scrollIntoView({block:'nearest'});});
      return true;
    }
    if(e.key==='Enter'){
      if(rows[o.sel]) rows[o.sel].click();
      return true;
    }
    return false;
  }
  /* Rename: another name, in front; the old ones still answer */
  function refRename(t){
    /* the question goes over Insert reference: both are in #deck, and the
       dialog's z-index (420) is above the question's (300), so the
       question opened underneath, unseen, its field holding the keys.
       The dialog is hidden while the question is up, and shown again on
       every answer (askText calls back on OK, Cancel, the shade, Escape
       and a question asked over this one) -- with the keys in its Find
       field: the question's field, hidden, let them fall to the page,
       where the arrows and Enter did nothing and Backspace deleted the
       box selected under the dialog */
    var dlg=$('#ref-dlg');
    if(dlg) dlg.style.visibility='hidden';
    function keys(){
      var d=$('#ref-dlg'),sq=d&&!d.hidden&&d.querySelector('.ref-dlg-q');
      if(sq) try{sq.focus({preventScroll:true});}catch(e){}
    }
    var what=refThing(t);
    askText({title:(t.lbls.length?'New label for ':'Label for ')+what,
      what:t.lbls.length?'References that use the old label still find '+what+'.':'',
      rows:[{k:'name',label:'Label',value:t.lbls[0]||refSlug(REF_PFX[t.kind]||'ref:',[t.words])}],
      ok:'Rename'},function(v){
      if(dlg) dlg.style.visibility='';
      keys();
      var nm=String((v&&v.name)||'').trim();
      if(!nm) return;
      if(!REF_NAME.test(nm)){toast('A label is letters, numbers and : . _ / + - with no spaces',5000);return;}
      var I=refIndex(),has=I.byName[nm];
      if(has&&has.length&&has[0]!==t){toast(nm+' is already the label of '
        +refThing(has[0],I),5000);return;}
      if(refLabelPut(t,nm)){
        refIdxMemo=null;refOpenMemo=null;refMemMemo={};
        toast('Labelled '+what+' as '+nm,4000);
        setTimeout(function(){
          if($('#ref-dlg')&&!$('#ref-dlg').hidden){refDlgDraw();keys();}},60);
      }
    });
  }
  /* a row pressed: the reference in, as Insert as says */
  function refDlgPick(t){
    var o=refDlgO,as=refAsGet();
    if(t.kind==='equation'&&as==='word'&&lsGet(PFX+'ref-as')==null) as='paren';
    var at=o.at;
    refDlgClose();
    var name=refMint(t);
    if(!name) return;
    var cmd=REF_AS_CMD[as]||'autoref';
    if(cmd==='autoref'&&at&&!refWordNeeded(at.before)) cmd='ref';
    var tok='\\'+cmd+'\x7b'+name+'\x7d';
    refInsertTok(tok,at,o.idx,t);
  }
  /* PUT a token where the caret was (`at`), else into the selected box
     (`idx`, or the selection), else a new small box; in a logbook at the
     caret, else the end of its text. `t`: what the token names, for the
     toast's words ("Reference to Figure 3 in Methods added...") */
  function refInsertTok(tok,at,idx,t){
    if(typeof isLogbook==='function'&&isLogbook()&&(!at||at.lb)){
      refLbInsert(tok);
      return;
    }
    var what=t?refThing(t,refMembers()):'';
    var said='Reference'+(what?' to '+what:'')+' added ';
    var keeps=t?'; the reference keeps up as the '+String(t.kind||'figure')+' moves':'';
    if(at&&at.idx!=null&&fontRunPut(at)){
      var ed=activeTextEditable();
      var r0=window.getSelection().getRangeAt(0);r0.collapse(false);
      var sc=r0.startContainer,prevCh=(sc.nodeType===3&&r0.startOffset>0)
        ?sc.nodeValue.charAt(r0.startOffset-1):'';
      var put=(prevCh&&!/[\s~\xa0(\[]/.test(prevCh)?' ':'')+tok;
      if(ed&&ed.__jvJ) edOp(ed,function(){
        try{document.execCommand('insertText',false,put);}catch(e){}});
      else try{document.execCommand('insertText',false,put);}catch(e){}
      if(ed) ed.blur();
      toast(said+'where you were typing'+keeps,4000);
      return;
    }
    var s=pres.slides[cur];
    if(!s) return;
    var i=(typeof idx==='number')?idx:(typeof selAnnot==='number'?selAnnot:null);
    var a=(i!=null)?(s.annots||[])[i]:null;
    if(a&&a.k==='text'&&!a.bib&&!a.maths){
      /* the word rule, against the words it goes after: "...and Figure"
         takes the number alone */
      var aw=new RegExp('^\\\\autoref(?=\\x7b)');
      if(aw.test(tok)&&!refWordNeeded(a.text)) tok=tok.replace(aw,'\\ref');
      var add=(a.text?' ':'')+tok;
      a.text=String(a.text||'')+add;
      if(a.html) a.html=richSuffix(a.html,add);
      markDirty();
      var l=stage.querySelector('.annot-layer');
      if(l){renderAnnots(l,s);paintSel(l);}
      toast(said+'at the end of the box'+keeps,4000);
      return;
    }
    s.annots=s.annots||[];
    var spot=freeSpot(8,82,50,8);
    s.annots.push({k:'text',x:spot.x,y:spot.y,w:50,h:8,size:2.6,text:tok});
    markDirty();
    setTool('select');
    var l2=stage.querySelector('.annot-layer');
    if(l2){renderAnnots(l2,s);selectAnnot(l2,s.annots.length-1);}
    toast(said+'in a new text box',5000);
  }
  /* ...in a logbook's text, where the caret was (57p lbCiteOpen), as an atom:
     one step of its undo */
  function refLbInsert(tok){
    var tx=lbCiteOpen();
    if(!tx) return false;
    var s=window.getSelection();
    if(!s.rangeCount) return false;
    edOp(tx,function(){
      var rr=s.getRangeAt(0),sp=null;rr.collapse(false);
      var atom=lbRefAtom(tok);
      var prev=rr.startContainer.nodeType===3?rr.startContainer.nodeValue
        .slice(0,rr.startOffset):'';
      if(prev&&!/[\s~\xa0(]$/.test(prev))
        rr.insertNode(sp=document.createTextNode(' '));
      rr.collapse(false);
      rr.insertNode(atom);
      var r2=document.createRange();r2.setStartAfter(atom);r2.collapse(true);
      s.removeAllRanges();s.addRange(r2);
      lbTrackNew(tx,atom,sp);
    });
    if(tx.__jvFlush) tx.__jvFlush();
    markDirty();
    if(typeof lbCaretNote==='function') lbCaretNote();
    if(typeof lbSettleSoon==='function') lbSettleSoon(0);
    return true;
  }

  /* ---- Boot (called from the boot sequence, 99-boot.js) ---- */
  function refBoot(){
    /* MathJax numbers each labelled line as it sets it */
    if(window.jvMath&&typeof window.jvMath.pre==='function') window.jvMath.pre(refMjPre);
    var hb=$('#lb-hnum');   /* heading numbers */
    if(hb){
      hb.addEventListener('mousedown',function(e){e.preventDefault();});
      hb.addEventListener('click',refHnToggle);
    }
    /* a label minted in a file another window is editing: that window
       puts it on its own copy (A0, 57x-windows.js) */
    if(typeof WIN_OPS==='object'&&WIN_OPS) WIN_OPS.lbl=function(args,deck){
      if(!pres||pres.name!==deck||!args||!args.loc||!REF_NAME.test(args.name||'')) return;
      refLabelHere({loc:args.loc,kind:args.kind},args.name);
      refIdxMemo=null;refOpenMemo=null;
      markDirty(true);
    };
    /* The list's keys run before the editor's, the overlay owner's and the
       logbook's own (all of them later on the way down), and are live only
       while the list, or the dialog's search, is open. */
    window.addEventListener('keydown',function(e){
      var p=$('#ref-pop');
      if(refPopQ&&p&&!p.hidden){
        var mod=e.ctrlKey||e.metaKey||e.altKey;
        if(e.key==='ArrowDown'||e.key==='ArrowUp'){
          e.preventDefault();e.stopPropagation();
          refPopMove(e.key==='ArrowDown'?1:-1);return;}
        if((e.key==='Enter'||e.key==='Tab')&&!mod&&!e.shiftKey){
          if(!refPopRows.length){refPopClose();return;}
          e.preventDefault();e.stopPropagation();
          refPopAccept();return;}
        if(e.key==='Escape'){
          e.preventDefault();e.stopPropagation();refPopClose();return;}
        return;
      }
      var dq=e.target&&e.target.closest&&e.target.closest('#ref-dlg');
      if(dq&&(e.key==='ArrowDown'||e.key==='ArrowUp'||e.key==='Enter')
         &&!(e.target.closest('button'))){
        if(refDlgKey(e)){e.preventDefault();e.stopPropagation();}
      }
    },true);
    document.addEventListener('selectionchange',function(){
      if(refPopQ) refPopCheck();});
    document.addEventListener('mousedown',function(e){
      var p=$('#ref-pop');
      if(refPopQ&&p&&!(e.target.closest&&e.target.closest('#ref-pop'))) refPopClose();
    },true);
    document.addEventListener('focusout',function(e){
      if(refPopQ&&e.target===refPopQ.el) refPopClose();});
    /* Ctrl+click on a reference in a logbook's text goes to it */
    document.addEventListener('click',function(e){
      if(!(e.ctrlKey||e.metaKey)) return;
      var s=e.target&&e.target.closest&&e.target.closest('.lb-ref');
      if(!s) return;
      var raw=(s.querySelector('.lb-ref-raw')||s).textContent||'';
      var m=new RegExp(REF_RE.source).exec(raw);
      if(!m) return;
      e.preventDefault();e.stopPropagation();
      refGo(m[3].split(',')[0].trim());
    },true);
    /* The doors: Text › Reference (Insert › Reference in a logbook) and
       References › Cross-reference; each notes the caret as it is
       pressed */
    ['#tx-ref','#lb-ref'].forEach(function(sel){
      var b=$(sel);
      if(!b) return;
      b.addEventListener('mousedown',function(e){e.preventDefault();refDlgNote();});
      b.addEventListener('click',function(){
        if(!refCaret) refDlgNote();
        refDlgOpen(b,{});
      });
    });
    /* for the tests and the shell */
    var A=window.SemApp;
    if(A){
      A.refTargets=function(){
        return refIndex().list.map(function(t){
          return {kind:t.kind,n:t.n,words:t.words,file:t.file,
            names:t.names.slice(),lbls:t.lbls.slice()};});
      };
      A.refSay=function(t){return refSubst(String(t||''),null);};
      A.refMintAt=function(file,kind,n){
        var I=refIndex(),t=I.list.filter(function(x){
          return x.file===file&&x.kind===kind&&x.n===n;})[0];
        return t?refMint(t,I):'';
      };
      A.refDeckEdit=function(name,fn){
        var hit=closedDeckEdit(name,fn);
        if(hit) refForget(name);
        if(hit&&typeof folderOweDeck==='function') folderOweDeck(name);
        return hit;
      };
      A.refRedraw=function(){markDirty();renderSlide();};
      A.refGo=refGo;
    }
    eqnoBoot();   /* equation numbers */
  }
