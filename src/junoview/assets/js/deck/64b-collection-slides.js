/* 64b-collection-slides.js: turns a collection into a presentation and
   back. Part of the deck editor's single IIFE (see 00-page.js); it does
   not parse on its own. */
  /* ---- A collection as a presentation, and back ----
     Make slides lets the user pick and order a collection's
     boxes, each of which becomes a slide. The deck can be viewed and
     edited, and the user can go back and forth between the two modes
     with the same boxes underneath.

     1. Made by Create slides' own path. The dialog picks and orders the
        boxes; each becomes one section of the plan the notebook's Create
        slides hands to autoDeckBuild (11-autodeck.js). A collected cell
        is a frame of its kept copy under its title; a note is its
        Markdown in a text box under its leading heading. The kept copies
        belong to the deck (EMBED is one store per ref), so the deck opens
        without the notebook and is kept, listed and opened by
        importDeckText like any other deck.
     2. The link is stored on the slides and their boxes. The deck records
        which collection it came from (col: {name, under, sig}). Each
        slide names the box it shows (s.ci, the item's id). Every object
        made from a box names it too (a.ci), records what of it the
        object shows (a.cr: 'title', 'text', 'note', 'cell', or 'name'
        for the title slide's heading) and keeps a hash of the words it
        last took (a.cs). Nothing is stored on the collection: the decks
        made from it are found by name (presFacts).
     3. Back and forth without a rebuild. "Back to the collection" shows
        the collection's tab with the deck still in hand (hidden, not
        closed), so "Open slides" is the editor's own resume: same
        strip, slide and undo history. The collection's feed is redrawn
        only when what it shows changed (colDrawSig).
     4. Update keeps the user's edits. "Update from the collection" offers
        the new boxes (at their place in the order) and the slides whose
        boxes were removed (to mark or remove). It writes the collection's
        words into linked boxes only where the collection changed them
        since they were taken (a.cs), so a retyped title stays until the
        collection's own title changes. Positions, sizes, added text and
        animations are never touched, and the order follows the collection
        only on request. One update is one Ctrl+Z.
     5. "Make as collection" (File) files every slide's figures as
        collected cells and its words as notes, in slide order, into a new
        collection, and links the deck to it the same way, so Update works
        from either start. */
  var CPS_UNDER={slides:'Slides after the cell',
    notes:'Speaker notes of the cell’s slide',none:'Leave the words out'};
  function cpsHash(str){return partHash(String(str==null?'':str));}
  /* a heading's words as plain text: emphasis and code marks off, but
     the underscore inside a name (z500_anom) is a letter, not a mark */
  function cpsPlain(t){
    return String(t||'').replace(/(\*\*|__)(\S(?:.*?\S)?)\1/g,'$2')
      .replace(/(^|[^\w*])\*(\S(?:[^*]*?\S)?)\*(?![\w*])/g,'$1$2')
      .replace(/(^|[^\w])_(\S(?:[^_]*?\S)?)_(?!\w)/g,'$1$2')
      .replace(/`([^`]+)`/g,'$1').replace(/\s+/g,' ').trim();
  }
  /* a note's leading heading (its slide's title) and the rest (its words) */
  function cpsNoteParts(md){
    md=String(md||'');
    var m=/^\s*#{1,4}\s+([^\n]*)\n?/.exec(md);
    if(!m) return {title:'',body:md.replace(/^\s+|\s+$/g,'')};
    return {title:cpsPlain(m[1].replace(/\s+#+\s*$/,'')),
      body:md.slice(m[0].length).replace(/^\s+|\s+$/g,'')};
  }
  function cpsTitle(it){
    /* a text box's heading, as a note's; a shape has none */
    if(it.k==='shape') return '';
    return (it.k==='note'||it.k==='text')?cpsNoteParts(it.md).title
      :colCellTitle(it);
  }
  /* a note or text box with no words and nothing linked under it makes
     no slide, so it is not counted as one either */
  function cpsEmpty(it){
    return !!it&&(it.k==='note'||it.k==='text')&&!String(it.md||'').trim()
      &&!(it.under&&it.under.length);
  }
  /* What a box takes from its item, by what it shows (a.cr). Both the
     making and Update read this one answer, so a box is never rewritten
     right after it was made. null means nothing in words (a cell's
     frame, whose kept copy is the item's by its ref). */
  function cpsWant(it,cr){
    if(!it) return null;
    if(cr==='title') return cpsTitle(it);
    if(cr==='text') return it.k==='note'?cpsNoteParts(it.md).body
      :String(it.title||'');
    /* a note's whole Markdown, heading and all: a box of a slide's words
       that became a note with no title of its own (Make as collection).
       A text box's whole words are taken the same way. */
    if(cr==='note'||cr==='tbox') return String(it.md||'').replace(/^\s+|\s+$/g,'');
    return null;
  }
  /* every item, top or linked under one, by id */
  function cpsById(model){
    var m={};
    ((model&&model.items)||[]).forEach(function(it){
      m[it.id]=it;
      (it.under||[]).forEach(function(u){m[u.id]=u;});
    });
    return m;
  }
  /* the items a deck shows, in the collection's order: the top ones, and
     with under:'slides' what is linked under each, straight after it */
  function cpsWanted(model,under){
    var out=[];
    ((model&&model.items)||[]).forEach(function(it){
      out.push(it);
      if(under==='slides') (it.under||[]).forEach(function(u){out.push(u);});
    });
    return out;
  }
  /* what is linked under an item, as the speaker notes of its slide */
  /* a box's speaker notes (it.say, written on the canvas) and then its
     linked items, as its slide's speaker notes */
  function cpsUnderNotes(it){
    var under=((it&&it.under)||[]).map(function(u){
      if(u.k==='note') return String(u.md||'').trim();
      return '• '+(u.title||'a cell')+(u.src?(' ('+u.src+')'):'');
    }).filter(Boolean).join('\n\n');
    return [cpsSayOf(it),under].filter(Boolean).join('\n\n');
  }
  function cpsSayOf(it){return String((it&&it.say)||'').trim();}
  /* ...and the notes its slide gets, by where the linked items go: its own
     and theirs, or its own alone */
  function cpsNotesOf(it,under){
    return under==='notes'?cpsUnderNotes(it):cpsSayOf(it);
  }
  /* the boxes a deck has taken from its collection, made into slides or
     left out on purpose: what Update calls new is what is not among them */
  function cpsKnownIds(model,under){
    /* not an empty note or text box: it made no slide and was not left
       out, so once it has words Update calls it new */
    return cpsWanted(model,under).filter(function(it){
      return !cpsEmpty(it);}).map(function(it){return it.id;});
  }
  /* what the deck took from the collection, as one hash: Open slides
     says so when the collection has changed since */
  function cpsColSig(model){
    return cpsHash(JSON.stringify(cpsWanted(model,'slides').map(function(it){
      return [it.id,it.k,it.ref||'',it.title||'',it.md||''];})));
  }
  /* The item an object shows: `ci`. On a clone `ci` is its number in its
     set (40 cmpMark), and the item is `cit`. */
  function cpsItemOf(a){
    return !a?'':a.cit||(typeof a.ci==='string'?a.ci:'');}
  function cpsTie(a,id){if(a.cmp) a.cit=id; else a.ci=id;}
  /* ---- Slides that are another file's, or were ----
     What a slide shows of a collection is named by the item's id, and a
     title slide's heading is the collection's name. Both mean something
     only in a file made from that collection: a slide that comes into any
     other is tied to none. A linked presentation's slides are tied by
     their own file, which keeps them up; nothing here writes to them. */
  function cpsColOf(d,s){
    var l=s&&s.lk&&((d.sections||{})[s.lk]||{}).link,f=l?partSource(l.deck):d;
    return (f&&f.col&&f.col.name)||'';
  }
  function cpsCome(s,col,d){
    if(!(col&&d.col&&d.col.name===col)) cpsUnlinkSlide(s);
  }
  /* the item a slide shows: the one it names (s.ci), else the first its
     boxes name -- a slide whose boxes you deleted is still that item's
     slide, so Update does not make it a second one */
  function cpsSlideItem(s){
    if(!s||s.lk) return '';
    if(typeof s.ci==='string'&&s.ci) return s.ci;
    var an=s.annots||[];
    for(var i=0;i<an.length;i++) if(cpsItemOf(an[i])) return cpsItemOf(an[i]);
    return '';
  }
  /* does this slide show the item -- by its own link or by a box's */
  function cpsShows(s,id){
    if(!s) return false;
    if(s.ci===id) return true;
    return (s.annots||[]).some(function(a){return cpsItemOf(a)===id;});
  }
  /* ---- What a box was given, so Update can tell edits from its own ----
     Three facts are stored on the slides:
       a.ct  a hash of the words the box was given (a.cs hashes where they
             came from). Words that no longer hash to it were typed by the
             user, and Update asks before replacing them.
       a.cg  where the box was put, for a box Make or Update laid out. A
             box still there is laid out again when its slide changes
             shape; one that was moved or sized stays where it is.
       s.cp  the parts of its box the slide was given: t its title, b a
             note's words, n a note's whole Markdown in one box. A part
             the box gains gets a box of its own, and a deleted box is not
             put back. */
  function cpsTextHash(a){return cpsHash(a&&a.text);}
  /* (a chart's ct is its type, and a chart has no words to hash) */
  function cpsCtSet(a){if(a&&a.k!=='chart') a.ct=cpsTextHash(a);}
  function cpsEdited(a){
    return !!a&&a.k!=='chart'&&typeof a.ct==='string'&&!!a.ct
      &&a.ct!==cpsTextHash(a);}
  function cpsGeom(a){
    return ['x','y','w','h','fh'].map(function(k){
      return a[k]==null?'':(+a[k]||0).toFixed(2);}).join(',');
  }
  var CPS_PART={title:'t',text:'b',note:'n'};
  function cpsPartsOf(s,id){
    var has={};
    ((s&&s.annots)||[]).forEach(function(a){
      if(cpsItemOf(a)===id&&CPS_PART[a.cr]) has[CPS_PART[a.cr]]=1;});
    return (has.t?'t':'')+(has.b?'b':'')+(has.n?'n':'');
  }
  /* the parts an item has now: a title (a note's heading), a note's words */
  function cpsPartsWant(it){
    if(!it) return '';
    if(it.k==='note'){
      var np=cpsNoteParts(it.md);
      return (np.title?'t':'')+(np.body?'b':'');
    }
    return cpsTitle(it)?'t':'';
  }
  /* ---- the slides, by Create slides' own path ------------------------ */
  function cpsMetrics(it,kind){
    var A=window.SemApp||{};
    if(typeof A.autoItemMetrics!=='function'||!it.ref) return null;
    var b=cloneBody(it.ref); if(!b) return null;
    /* its kept copy, unattached: a figure's size is read off the picture
       itself (autoFigureSize), and a note is measured by the builder */
    var c=document.createElement('div');c.appendChild(b);
    try{return A.autoItemMetrics(c,kind);}catch(e){return null;}
  }
  /* one section of the plan per item: its title over it, and the item.
     `warm` (cpsWarm): what the dialog's idle time has measured already */
  function cpsSection(it,warm){
    if(it.k==='note'){
      var np=cpsNoteParts(it.md);
      var w=np.body?np.body.split(/\s+/).length:0;
      return {title:np.title,ci:it.id,items:np.body?[{kind:'md',md:np.body,
        ci:it.id,words:w,lines:np.body.split('\n').filter(function(l){
          return l.trim();}).length}]:[]};
    }
    var kind=cpsCellKind(it);
    var note=(kind==='note');
    /* Only a picture is a figure. Every other cell (printed words, a
       dataset's table, an array's repr, code) would be a figure frame at
       its notebook size, and a long one fades out at the frame's foot
       with part unseen. As prose it is measured at the slide's width and
       shrunk until it fits, the way Create slides places a markdown cell
       (autoNoteMeasurer). */
    var fig=/^(figure|diagnostic)$/.test(kind);
    var o={ref:it.ref,kind:fig?'figure':'note',title:colCellTitle(it),ci:it.id};
    var mk=fig?'figure':(note?'note':''),mm=null;
    if(mk){
      var wk=it.id+'|'+it.ref+'|'+mk;
      if(warm&&warm.metrics.hasOwnProperty(wk)) mm=warm.metrics[wk];
      else {mm=cpsMetrics(it,mk);if(warm) warm.metrics[wk]=mm;}
    }
    if(mm) Object.keys(mm).forEach(function(k){o[k]=mm[k];});
    /* what it has: framePart picks figure, output or code from the kept
       copy; a markdown cell is its rendered words */
    o.part=note?'output':'auto';
    return {title:colCellTitle(it),ci:it.id,items:[o]};
  }
  /* what a collected cell is: what its card said, else its kept copy's
     kind, else a picture in that copy */
  function cpsCellKind(it){
    var k=(it.meta||{}).kind;
    if(k) return String(k);
    var e=(typeof embFor==='function'&&embFor(it.ref))||{};
    if(e.kind) return String(e.kind);
    var h=String(e.html||'');
    return /<(img|svg|canvas|video)\b|plotly-embed/i.test(h)?'figure':'';
  }
  /* the slides for these items, in their order -- one each */
  /* A box longer than its slide is flagged. A long output (a dataset's
     table, an array's repr, pages of print) is shrunk to fit as a note
     is, never below 60%, and what is still too long is cut at the
     frame's foot. Its slide carries a comment saying so, and Make's toast
     counts them. */
  var CPS_OVER='Too long for the slide: shrunk to 60% and cut at the foot.';
  function cpsSlidesFor(list,anim,warm,model){
    /* a text box or a shape on its own is a slide of its own, made here
       (cpsFurnSlide); the builder makes the rest */
    var plan={name:'',sections:list.filter(function(it){
      return !colIsFurn(it);}).map(function(it){
      return cpsSection(it,warm);}),animations:!!anim,overflow:[]};
    /* measured as Create slides measures (autoDeckMake), by the measurer
       the dialog's idle time already asked for when there is one. Its
       answers are kept and its host is taken down by its owner. */
    var pr,by={},out=[],byId={};
    if(warm&&warm.measure){
      plan.measure=warm.measure;plan.measureWide=warm.measure.wide;
      try{pr=autoDeckBuild(plan);}
      finally{delete plan.measure;delete plan.measureWide;}
    } else pr=autoDeckMake(plan);
    var over={};
    plan.overflow.forEach(function(id){if(id) over[id]=1;});
    list.forEach(function(it){byId[it.id]=it;});
    (pr.slides||[]).forEach(function(s){
      var id=cpsSlideItem(s); if(!id) return;
      (by[id]=by[id]||[]).push(s);
    });
    list.forEach(function(it){
      var got=by[it.id];
      if(colIsFurn(it)) got=cpsEmpty(it)?null:[cpsFurnSlide(it)];
      if(!(got&&got.length)){
        /* a note that is only a heading is a section's opening slide; the
           builder skips a section with nothing under its title */
        var t=cpsTitle(it); if(!t) return;
        got=[{layout:'blank',panes:[],annots:[{k:'text',x:5,y:40,w:90,
          h:14,text:t,size:7.2,b:1,style:'title',ci:it.id,cr:'title'}]}];
      }
      /* a note of one short line and no heading is said big in the
         middle of its slide, not as a small line at the top left */
      var np=it.k==='note'?cpsNoteParts(it.md):null;
      if(np&&!np.title&&np.body&&np.body.indexOf('\n')<0
         &&np.body.split(/\s+/).length<=20&&got.length===1)
        (got[0].annots||[]).forEach(function(a){
          if(!a||a.ci!==it.id||a.cr!=='text') return;
          a.x=8;a.y=42;a.w=84;a.h=16;a.size=6;a.align='center';a.va='m';
        });
      got.forEach(function(s){s.ci=it.id;out.push(s);});
    });
    /* what rides a box goes onto that box's first slide, where it lies on
       it. A box's own animations come along (cpsAnimSlides). */
    if(model) cpsRidersOnto(out,model,list,byId);
    cpsAnimSlides(out,byId);
    /* born with their ids: the editor mints any a slide lacks as an edit
       of its own (ensureSids), which put an invisible first step on a
       new deck's undo -- the Ctrl+Z that should take the making back */
    out.forEach(function(s){
      if(!s.sid) s.sid='s'+Math.random().toString(36).slice(2,8);});
    out.forEach(function(s){
      if(!over[s.ci]) return;
      s.comments=(Array.isArray(s.comments)?s.comments:[]).concat([{
        id:typeof cmtId==='function'?cmtId()
          :('c'+Date.now().toString(36)+Math.random().toString(36).slice(2,5)),
        t:Date.now(),text:CPS_OVER}]);
      delete over[s.ci];   /* one comment a box, on its first slide */
    });
    cpsStamp(out,byId);
    out.forEach(function(s){
      (s.annots||[]).forEach(function(a){
        if(a&&a.k==='cell') embedIfAbsent(a);});
    });
    return out;
  }
  /* each linked box keeps a hash of where its words came from (cs), of
     the words it was given (ct) and where it was put (cg); each slide
     the parts of its box it was given (cp). Pure. */
  function cpsStamp(slides,byId){
    slides.forEach(function(s){
      (s.annots||[]).forEach(function(a){
        if(!a||!a.ci) return;
        var w=cpsWant(byId[a.ci],a.cr);
        if(w!=null){a.cs=cpsHash(w);cpsCtSet(a);}
        a.cg=cpsGeom(a);
      });
      if(s.ci) s.cp=cpsPartsOf(s,s.ci);
    });
    return slides;
  }
  function cpsTitleSlide(model){
    var srcs={},n=(model.items||[]).filter(function(it){
      return !cpsEmpty(it);}).length;
    colRefsOf(model).forEach(function(r){
      var st=splitRef(r)[0]; if(st) srcs[st]=1;});
    var from=Object.keys(srcs);
    var sub=n+' item'+(n===1?'':'s')+(from.length?(' from '+from.join(', ')):'');
    var h={k:'text',x:8,y:30,w:84,h:16,text:model.name,size:7.2,b:1,
      style:'title',cr:'name',cs:cpsHash(model.name)};
    h.ct=cpsTextHash(h);h.cg=cpsGeom(h);
    return {layout:'blank',panes:[],annots:[h,
      {k:'text',x:8,y:52,w:84,h:8,text:sub,size:3.4,style:'subtitle'}]};
  }
  /* the whole deck for the chosen items (opts: under, title, anim) */
  function cpsBuildDeck(model,chosen,opts,warm){
    var under=CPS_UNDER[opts.under]?opts.under:'notes';
    var list=[];
    chosen.forEach(function(it){
      list.push(it);
      if(under==='slides') (it.under||[]).forEach(function(u){list.push(u);});
    });
    var slides=cpsSlidesFor(list,opts.anim,warm,model);
    /* the speaker notes: the box's own, and its linked items' when they
       go there (then kept up by Update, which knows them by cs) */
    chosen.forEach(function(it){
      var t=cpsNotesOf(it,under); if(!t) return;
      var s=slides.filter(function(x){return cpsSlideItem(x)===it.id;})[0];
      if(!s) return;
      s.notes=t;
      s.cs=cpsHash(t);
    });
    if(opts.title){
      var ts=cpsTitleSlide(model);
      ts.sid='s'+Math.random().toString(36).slice(2,8);
      slides.unshift(ts);
    }
    return {name:model.name+' — slides',slides:slides,
      col:{name:model.name,under:under,sig:cpsColSig(model),
        known:cpsKnownIds(model,under)}};
  }
  /* ---- Text boxes, shapes and animations onto the slides ----
     A text box on a collection is the editor's Markdown text box with its
     fill (bgc) and text colour; a shape is the editor's shape (k:'rect',
     `shape`). One that rides a box is placed on that box's first slide
     where it lies on the box: its place on what the box shows (its
     picture, a note's words) is read off the canvas when drawn, else
     taken as the box less its head (COL_BODY_TOP), and mapped onto the
     object the slide shows it with. One standing alone becomes a slide
     of its own, as a note does. Colours and animations come along.
     A picture is the editor's picture, under its title when on its own.
     Each is linked like any made object (a.ci, a.cr 'tbox', 'shape' or
     'pic'),
     so Update takes a text box's later words and adds a new rider. A
     box's own entrance is its slide's arrival (cpsTransOf). A rider
     comes in on a click of its own, in reading order, as Play brings it
     in. A movement is the object's. "It leaves when the next box comes"
     is the deck's exit on the next click. */
  var COL_BODY_TOP=64;
  /* how a box arrives, as a slide arrives (DECK-FORMAT `trans`) */
  function cpsTransOf(fx){
    return {fade:'fade',rise:'fade',zoom:'zoom',slide:'push',turn:'wipe'}[fx]
      ||'';}
  /* a picture as big as the room under its title, in its own proportions,
     on a 16:9 page: [x, y, w, h] in percent */
  function cpsPicRect(ar,top){
    var mh=94-top,w=88,h=w*(ar||0.75)*16/9;
    if(h>mh){h=mh;w=h/((ar||0.75)*16/9);}
    function r(v){return +v.toFixed(2);}
    return [r(50-w/2),r(top+(mh-h)/2),r(w),r(h)];
  }
  /* a text box's or a shape's own slide: it, in the middle; a picture's:
     its title over it */
  function cpsFurnSlide(it){
    var a,b=it.box||colFurnSize(it);
    if(it.k==='pic'){
      var t=String(it.title||'').trim(),an=[];
      if(t) an.push({k:'text',x:5,y:4,w:90,h:12,text:t,size:5.4,b:1,
        style:'title',ci:it.id,cr:'title'});
      var pr=cpsPicRect(it.ar,t?18:6);
      an.push({k:'image',x:pr[0],y:pr[1],w:pr[2],h:pr[3],src:it.src,
        ci:it.id,cr:'pic'});
      return {layout:'blank',panes:[],annots:an};
    }
    if(it.k==='text'){
      a={k:'text',x:12,y:34,w:76,text:String(it.md||'').trim(),md:1,
        size:4.6,ci:it.id,cr:'tbox'};
      if(it.bgc) a.bgc=it.bgc;
      a.color=it.color||colInkOn(it.bgc)||undefined;
      if(!a.color) delete a.color;
    } else {
      /* its own proportions, on a 16:9 page */
      var r=(b.h||b.w)/b.w,h=36,w=Math.min(80,h*r?h/r*9/16:h);
      a={k:'rect',x:+(50-w/2).toFixed(2),y:+(50-h/2).toFixed(2),
        w:+w.toFixed(2),h:h,sw:SW_DEFAULT,color:it.color||COL_SH_LINE,
        ci:it.id,cr:'shape'};
      if(it.shape&&it.shape!=='rect') a.shape=it.shape;
      if(it.fillc){a.fill=1;a.fillc=it.fillc;}
    }
    return {layout:'blank',panes:[],annots:[a]};
  }
  /* where on box `h` its picture or words are, in px from its top-left at
     100%: off the canvas when it is drawn, else the box less its head */
  function cpsRideGeom(model,h){
    var A=window.SemApp||{},sh=A.shells&&A.shells[colKey(model.name)];
    var cv=sh&&sh._cv,g=cv&&cv.boxes[h.id],b=h.box||{w:COL_W};
    if(g&&!g.classList.contains('col-unplaced')&&!sh.el.hidden){
      var body=g.querySelector('.col-box-in>.col-card>.cardbody')
        ||g.querySelector('.col-box-in>.col-pic>.col-face>img')
        ||g.querySelector('.col-box-in>.col-card>.col-face');
      var gr=g.getBoundingClientRect(),br=body&&body.getBoundingClientRect();
      if(br&&br.width&&gr.width){
        var z=cv.z||1;
        return {x:(br.left-gr.left)/z,y:(br.top-gr.top)/z,w:br.width/z,
          h:br.height/z};
      }
    }
    /* a picture not drawn yet: as tall as its proportions say */
    if(h.k==='pic'&&h.ar&&!b.h) return {x:0,y:0,w:b.w,h:Math.round(b.w*h.ar)};
    var hh=(cv&&colHt(cv,h))||b.h||Math.round(b.w*0.75)+COL_BODY_TOP;
    var top=colIsFurn(h)?0:COL_BODY_TOP;
    return {x:0,y:top,w:b.w,h:Math.max(40,hh-top-(colIsFurn(h)?0:72))};
  }
  /* the object a slide shows box `id` with (its frame, its words) */
  function cpsHostObj(s,id){
    var an=(s&&s.annots)||[],hit=null;
    an.forEach(function(a){
      if(!hit&&cpsItemOf(a)===id
        &&/^(cell|text|note|tbox|shape|pic)$/.test(a.cr||'')) hit=a;});
    return hit;
  }
  /* rider `r` of box `h` as an object of slide `s`, where it lies on it:
     onto the picture its box shows (a frame), or -- a box whose slide
     shows words, which have no height of their own -- the box itself onto
     the page's content area. One scale, by the width, so a ring stays a
     ring and words keep their size against what they lie on (15px on the
     canvas); the page is 16:9 (cpsPageAr) */
  function cpsRiderAnnot(r,h,s,model,deck){
    var f=cpsHostObj(s,h.id),G,F,AR=cpsPageAr(deck||{});
    if(f&&f.w&&f.h){
      G=cpsRideGeom(model,h);F={x:+f.x||0,y:+f.y||0,w:+f.w,h:+f.h};
      /* the picture is drawn whole and centred in its frame, which may be
         wider or taller than it: the rider goes onto the picture */
      var fr=(F.w/F.h)/AR,pr=G.w/(G.h||1);
      if(fr>pr){var pw=F.h*pr*AR;F={x:F.x+(F.w-pw)/2,y:F.y,w:pw,h:F.h};}
      else {var ph=F.w/pr/AR;F={x:F.x,y:F.y+(F.h-ph)/2,w:F.w,h:ph};}
    } else {
      var A0=window.SemApp||{},sh0=A0.shells&&A0.shells[colKey(model.name)];
      var cv0=sh0&&sh0._cv,hb=h.box||{w:COL_W};
      G={x:0,y:0,w:hb.w,h:hb.h||(cv0&&colHt(cv0,h))||hb.w};
      F={x:5,y:4,w:90,h:92};
    }
    var rb=r.box||colFurnSize(r);
    var A=window.SemApp||{},sh=A.shells&&A.shells[colKey(model.name)];
    var cv=sh&&sh._cv;
    var rh=rb.h||(cv&&cv.hts[r.id])||(r.ar?rb.w*r.ar:48);
    var on=r.on||{x:0,y:0};
    var k=F.w/(G.w||1),kv=k/AR;
    function cl(v){return Math.max(0,Math.min(100,v));}
    var x=F.x+(on.x-G.x)*k,y=F.y+(on.y-G.y)*kv;
    var w=rb.w*k,hh=rh*kv;
    var a;
    if(r.k==='text'){
      a={k:'text',x:+cl(x).toFixed(2),y:+cl(y).toFixed(2),
        w:+Math.max(4,Math.min(100-cl(x),w)).toFixed(2),
        text:String(r.md||'').trim(),md:1,
        size:+Math.max(1.4,Math.min(8,15*kv)).toFixed(2),
        ci:r.id,cr:'tbox'};
      if(r.bgc) a.bgc=r.bgc;
      var ink=r.color||colInkOn(r.bgc);
      if(ink) a.color=ink;
    } else if(r.k==='pic'){
      a={k:'image',x:+cl(x).toFixed(2),y:+cl(y).toFixed(2),
        w:+Math.max(1,w).toFixed(2),h:+Math.max(1,hh).toFixed(2),src:r.src,
        ci:r.id,cr:'pic'};
    } else {
      a={k:'rect',x:+cl(x).toFixed(2),y:+cl(y).toFixed(2),
        w:+Math.max(1,w).toFixed(2),h:+Math.max(1,hh).toFixed(2),sw:SW_DEFAULT,
        color:r.color||COL_SH_LINE,ci:r.id,cr:'shape'};
      if(r.shape&&r.shape!=='rect') a.shape=r.shape;
      if(r.fillc){a.fill=1;a.fillc=r.fillc;}
    }
    if(r.motion) a.motion=r.motion;
    return a;
  }
  /* every rider of a box in `list` onto that box's first slide, in the
     reading order -- one that is in the list itself is a slide of its own
     already. `byId` learns them, for the links (cpsStamp) */
  function cpsRidersOnto(slides,model,list,byId){
    var R=colRideMap(model),inList={};
    list.forEach(function(it){inList[it.id]=1;});
    (model.items||[]).forEach(function(r){
      var h=R.host[r.id];
      if(!h||!inList[h.id]||inList[r.id]) return;
      var s=null;
      slides.forEach(function(x){if(!s&&cpsSlideItem(x)===h.id) s=x;});
      if(!s) return;
      (s.annots=s.annots||[]).push(cpsRiderAnnot(r,h,s,model));
      byId[r.id]=r;
    });
  }
  /* the boxes' own animations, onto what was made of them: a box's
     entrance its slide's arrival, its movement its objects'; a rider on a
     click of its own, and gone on the next if it leaves */
  function cpsAnimSlides(slides,byId){
    slides.forEach(function(s){
      var own=byId[cpsSlideItem(s)];
      if(own&&own.anim&&!s.trans){
        var tr=cpsTransOf(own.anim); if(tr) s.trans=tr;}
      (s.annots||[]).forEach(function(a){
        var it=a&&a.ci&&byId[a.ci]; if(!it) return;
        if(it.motion&&!a.motion&&/^(cell|tbox|shape|text|note|pic)$/.test(a.cr||''))
          a.motion=it.motion;
        if(!(own&&it===own)&&(a.cr==='tbox'||a.cr==='shape'||a.cr==='pic'))
          cpsRiderAnim(s,a,it);
      });
    });
  }
  /* a rider's entrance on the slide: the next click there, and its exit
     on the one after when it leaves as the next box comes */
  function cpsRiderAnim(s,a,it){
    if(a.anim||!(it.anim||it.out)) return;
    var ord=0;
    (s.annots||[]).forEach(function(x){
      if(x&&x.anim) ord=Math.max(ord,+x.anim.order||0);});
    ord++;
    a.anim={type:it.anim||'appear',order:ord};
    if(it.out) animOutPut(a,ord+1);
  }
  /* ---- which decks were made from a collection ----------------------
     Read off each deck's facts (presFacts, memoised on the stored draft),
     the one you used last first -- no deck is opened to find out, and a
     stored draft whose words do not name the collection is not even
     parsed: the collection's head asks this every time it is drawn. */
  function cpsDecksOf(name){
    var seen={},out=[],needle='"col":{"name":'+JSON.stringify(name);
    draftNames().concat(savedNameList()).forEach(function(n){
      if(seen[n]) return;seen[n]=1;
      if(!(pres&&pres.name===n)){
        var raw=draftGet(n);
        if(raw&&raw.indexOf(needle)<0) return;
      }
      var f=presFacts(n);
      if(f&&f.kind!=='collection'&&f.kind!=='view'&&f.col===name) out.push(n);
    });
    /* the decks made from it (named after it) before the one it was made
       from, which is linked to it the same way; the latest first */
    var meta=deckMetaAll(),mk=cpsMadeName(name);
    out.sort(function(a,b){
      return ((b.indexOf(mk)===0?1:0)-(a.indexOf(mk)===0?1:0))
        ||(((meta[b]||{}).edited||0)-((meta[a]||{}).edited||0));});
    return out;
  }
  /* the name Make slides gives a deck made from collection `name`
     (cpsBuildDeck), before any -2 that keeps it free */
  function cpsMadeName(name){return name+' — slides';}
  /* ---- the collection's head: Make slides, Open slides ---- */
  function cpsTools(tools,model){
    var name=model.name;
    tools.appendChild(colBtn(bic('newdeck'),'Make slides','Make a presentation, one slide for each box',
      function(){cpsMakeDialog(name);},'cps-make'));
    tools.appendChild(colBtn(bic('present'),'Open slides','Open the presentation made from this',
      function(b){cpsOpenSlides(name,b);},'cps-open'));
    cpsToolsSync(tools,name);
    ctWatch(tools);   /* one row at any width (below) */
  }
  /* the door shows only while a deck made from it exists -- asked again
     whenever the feed is shown, which a new deck does not redraw */
  function cpsToolsSync(tools,name){
    var b=tools&&tools.querySelector('.cps-open'); if(!b) return;
    var ds=cpsDecksOf(name);
    b.hidden=!ds.length;
    if(ds.length) b.title='Open “'+ds[0]+'”, made from this collection'
      +(ds.length>1?(' (and '+(ds.length-1)+' more)'):'');
  }
  function cpsToolsSyncFor(name){
    var A=window.SemApp||{},sh=A.shells&&A.shells[colKey(name)];
    if(sh&&sh.el) cpsToolsSync(sh.el.querySelector('.col-tools'),name);
  }
  /* Asks every open collection to refresh its Open slides button when
     a link comes or goes. The button was only updated when a feed was
     drawn or shown by Back to the collection, but making, linking or
     unlinking a deck changes nothing a feed draws, and Escape from a deck
     just made shows the collection without drawing it again, leaving
     Open slides hidden beside the deck it opens. Whatever makes,
     links, unlinks or takes back a deck calls this at once. It costs a
     few shells and a lookup of names each. */
  function cpsToolsSyncOpen(){
    var A=window.SemApp||{};
    (A.cols||[]).forEach(function(key){
      var sh=A.shells&&A.shells[key];
      if(sh&&sh.el&&sh.el.dataset.col)
        cpsToolsSync(sh.el.querySelector('.col-tools'),sh.el.dataset.col);
    });
  }
  /* ---- The head's tool row is one row ----
     A toolbar row never wraps. The head's six buttons (the four the
     collection draws, Make slides and Open slides) need
     794px, and in narrow windows or with the editor docked beside the
     collection the row has less. So the row fits as the ribbons do
     (fitRibbon in app.js, fitEditRibbon): first the least used buttons
     switch to a short word (still beside the icon, never an icon alone),
     then buttons fold, least used first, into a More button (icon and
     word) whose menu lists them by their whole names. Every button in
     the row takes part, so one added later fits too: it may name its
     short word (data-short) and how soon it folds (data-fold, lower
     first; 3 when unset).
     Measure once per change, never per frame. A ResizeObserver reports
     when the row's width changes (a window drag, the tabs moved, the
     editor docked or gone, the tab shown again), and a MutationObserver
     when its buttons do (shown, hidden, added, renamed). The buttons'
     widths, long and short, are measured once for each set of buttons and
     kept: any new width is a sum over them, and the row is written only
     when the answer differs. The row is one line by CSS (flex-wrap:
     nowrap). In the feed it is its head's width, so fitting never
     changes its own size; on the canvas it is as wide as its buttons,
     and the room it may take is its head's (ctRoom). */
  var CT_WORDS={'Add a note':['Note',3],'Add a cell':['Cell',3],
    'Update from notebooks':['Update',2],'Rename':['',1],
    'Make slides':['',4],'Open slides':['',6]};
  var ctRO=null,ctMO=null,ctRows=[],ctOwed=null;
  /* how often it ran, measured and wrote (the browser test's count) */
  var ctStats={fits:0,measured:0,written:0};
  function ctDoors(row){
    return [].filter.call(row.children,function(c){
      return !c.classList.contains('ct-more');});
  }
  /* a door's words, short word and rank, read again when its words change */
  function ctPrep(b){
    var sp=b.querySelector(':scope>span:not(.ct-short)');
    var word=sp?sp.textContent.trim():'';
    var ds=b.getAttribute('data-short'),df=b.getAttribute('data-fold');
    var c=b._ct;
    if(c&&c.word===word&&c.ds===ds&&c.df===df) return c;
    var w=CT_WORDS[word]||[];
    var short=(ds!=null?ds:(w[0]||'')).trim();
    if(short===word||!sp||b.tagName!=='BUTTON') short='';
    var ss=b.querySelector(':scope>.ct-short');
    if(short){
      sp.classList.add('ct-long');
      if(!ss){ss=document.createElement('span');ss.className='ct-short';
        b.appendChild(ss);}
      if(ss.textContent!==short) ss.textContent=short;
    } else {
      if(ss) ss.remove();
      if(sp) sp.classList.remove('ct-long');
      b.classList.remove('ct-sh');
    }
    var rank=df!=null&&df!==''&&isFinite(+df)?+df:(w[1]!=null?w[1]:3);
    b._ct={word:word,ds:ds,df:df,short:short,rank:rank};
    return b._ct;
  }
  function ctMore(row){
    var m=row.querySelector(':scope>.ct-more');
    if(!m){
      m=colBtn(bic('menu'),'More','',
        function(b){ctMenu(row,b);},'ct-more');
      m.setAttribute('aria-haspopup','menu');
      m.hidden=true;
    }
    if(m!==row.lastElementChild) row.appendChild(m);
    return m;
  }
  /* what the widths depend on, read without laying anything out */
  function ctSig(doors){
    return doors.map(function(b){
      return b._ct.word+'\u0001'+b._ct.short+'\u0001'+(b.hidden?1:0)+'\u0001'
        +String(b.className).replace(/\bct-\w+/g,'').trim();
    }).join('\u0002')+'\u0002'+(window.devicePixelRatio||1);
  }
  /* every door long, then every door short with More shown: two reads */
  function ctMeasure(row,doors,more){
    doors.forEach(function(b){b.classList.remove('ct-sh','ct-fold');});
    more.hidden=true;
    var L=doors.map(function(b){
      return b.getClientRects().length?b.getBoundingClientRect().width:0;});
    doors.forEach(function(b,i){if(L[i]&&b._ct.short) b.classList.add('ct-sh');});
    more.hidden=false;
    var S=doors.map(function(b,i){
      return (L[i]&&b._ct.short)?b.getBoundingClientRect().width:L[i];});
    var M=more.getBoundingClientRect().width;
    var gap=parseFloat(getComputedStyle(row).columnGap)||0;
    return {L:L,S:S,M:M,gap:gap};
  }
  /* the answer for a width, by sums. Short words first, a rank at a time
     (the least used first, and doors of one rank together, so Add a note
     and Add a cell never say it two ways); then doors fold, the least
     used first; and a rank whose long words fit again where the folds
     made room takes them back, the most used first. */
  function ctDecide(m,doors,W){
    var n=doors.length,sh=[],fold=[],live=[],i,tot=0,cnt=0;
    for(i=0;i<n;i++){sh.push(false);fold.push(false);
      if(m.L[i]>0){live.push(i);tot+=m.L[i];cnt++;}}
    tot+=m.gap*Math.max(0,cnt-1);
    var st={sh:sh,fold:fold};
    if(tot<=W+0.5) return st;
    function rk(j){return doors[j]._ct.rank;}
    var groups=[];
    live.filter(function(j){return m.S[j]<m.L[j]-0.5;})
      .sort(function(a,b){return rk(a)-rk(b)||a-b;})
      .forEach(function(j){
        var g=groups[groups.length-1];
        if(g&&rk(g[0])===rk(j)) g.push(j); else groups.push([j]);
      });
    for(i=0;i<groups.length;i++){
      groups[i].forEach(function(j){sh[j]=true;tot-=m.L[j]-m.S[j];});
      if(tot<=W+0.5) return st;
    }
    tot+=(cnt?m.gap:0)+m.M;
    var byRank=live.filter(function(j){return doors[j].tagName==='BUTTON';})
      .sort(function(a,b){return rk(a)-rk(b)||b-a;});
    for(i=0;i<byRank.length&&tot>W+0.5;i++){
      var j=byRank[i];
      fold[j]=true;tot-=(sh[j]?m.S[j]:m.L[j])+m.gap;
    }
    for(i=groups.length-1;i>=0;i--){
      var d=0;
      groups[i].forEach(function(k){if(!fold[k]) d+=m.L[k]-m.S[k];});
      if(d>0&&tot+d<=W+0.5){
        groups[i].forEach(function(k){if(!fold[k]) sh[k]=false;});
        tot+=d;
      }
    }
    return st;
  }
  function ctApply(doors,more,st){
    var changed=false;
    doors.forEach(function(b,i){
      if(b.classList.contains('ct-sh')!==st.sh[i]){
        b.classList.toggle('ct-sh',st.sh[i]);changed=true;}
      if(b.classList.contains('ct-fold')!==st.fold[i]){
        b.classList.toggle('ct-fold',st.fold[i]);changed=true;}
    });
    var any=st.fold.indexOf(true)>=0;
    if(more.hidden===any){more.hidden=!any;changed=true;}
    return changed;
  }
  /* The room the row may take. On the canvas the row is a flex item of
     its head, as wide as its buttons. It goes under the name rather than
     fold when the line is short, up to the head's whole width
     (max-width:100%). A fit therefore changes its size, and a row that
     had folded would never have room to unfold from its own width. So the
     room is the head's content box (in the feed, the row's own width),
     and the head is watched too (ctWatch). */
  function ctRoom(row){
    var W=row.clientWidth,p=row.parentElement;
    if(!p) return W;
    var cs=getComputedStyle(p);
    return Math.max(W,p.clientWidth-(parseFloat(cs.paddingLeft)||0)
      -(parseFloat(cs.paddingRight)||0));
  }
  function ctFit(row){
    if(!row||!row.isConnected) return;
    /* its head watched too, once the row is in it (it is built first) */
    var p=row.parentElement;
    if(ctRO&&p&&row._ctP!==p){row._ctP=p;p._ctRow=row;ctRO.observe(p);}
    var W=ctRoom(row);
    if(!W) return;   /* a hidden tab: fitted when it is shown (the observer) */
    var doors=ctDoors(row);
    doors.forEach(ctPrep);
    var more=ctMore(row),sig=ctSig(doors),m=row._ctM,fresh=false;
    ctStats.fits++;
    if(!m||m.sig!==sig){
      m=ctMeasure(row,doors,more);m.sig=sig;row._ctM=m;fresh=true;
      ctStats.measured++;}
    /* On the canvas, short words are tried before a second line. The row
       goes under the name when it cannot sit beside it, which takes a
       line from the canvas. Where short words would keep it beside the
       name, it uses them instead. */
    if(p&&p.classList.contains('col-head-c')){
      var nm=p.querySelector(':scope>.tracetab-t');
      var hg=parseFloat(getComputedStyle(p).columnGap)||0;
      var Wb=W-(nm?nm.scrollWidth:0)-2*hg-1,tot=0,cnt=0;
      m.L.forEach(function(l,i){if(l>0){tot+=m.S[i];cnt++;}});
      tot+=m.gap*Math.max(0,cnt-1);
      if(tot<=Wb) W=Wb;
    }
    var wrote=ctApply(doors,more,ctDecide(m,doors,W));
    if(wrote) ctStats.written++;
    if(wrote||fresh){
      /* the sums checked once against the row as laid out: a width they
         did not see (a class the signature does not read) folds the next
         door, and the widths are measured again next time */
      var order=doors.filter(function(b){
        return b.tagName==='BUTTON'&&!b.hidden&&!b.classList.contains('ct-fold');})
        .sort(function(a,b){return a._ct.rank-b._ct.rank
          ||doors.indexOf(b)-doors.indexOf(a);});
      while(row.scrollWidth>row.clientWidth+1&&order.length){
        order.shift().classList.add('ct-fold');
        more.hidden=false;row._ctM=null;
      }
      if(colMenuEl&&colMenuEl._for===more) colMenuClose();
    }
    /* the fit's own writes are no change to the doors */
    if(ctMO) ctMO.takeRecords();
  }
  function ctLater(row){
    if(!ctOwed){
      ctOwed=[];
      requestAnimationFrame(function(){
        var rs=ctOwed;ctOwed=null;rs.forEach(ctFit);});
    }
    if(ctOwed.indexOf(row)<0) ctOwed.push(row);
  }
  function ctWatch(row){
    if(!row||row._ctW) return;
    row._ctW=1;
    /* the row, and its head (ctRoom): each row fitted once a batch */
    if(!ctRO&&window.ResizeObserver) ctRO=new ResizeObserver(function(es){
      var rs=[];
      es.forEach(function(e){var r=e.target._ctRow||e.target;
        if(rs.indexOf(r)<0) rs.push(r);});
      rs.forEach(ctFit);});
    if(!ctMO&&window.MutationObserver) ctMO=new MutationObserver(function(rs){
      rs.forEach(function(r){
        var t=r.target.nodeType===1?r.target:r.target.parentNode;
        if(!t||(t.closest&&t.closest('.ct-more'))) return;
        if(r.type==='attributes'&&r.oldValue===r.target.getAttribute(r.attributeName))
          return;
        var row=t.closest&&t.closest('.col-tools');
        if(row&&row._ctW) ctLater(row);
      });
    });
    /* rows of feeds drawn again since are let go */
    ctRows=ctRows.filter(function(r){
      if(r.isConnected) return true;
      if(ctRO){ctRO.unobserve(r);if(r._ctP) ctRO.unobserve(r._ctP);}
      return false;
    });
    ctRows.push(row);
    if(ctRO) ctRO.observe(row); else ctLater(row);
    if(ctMO) ctMO.observe(row,{subtree:true,childList:true,
      characterData:true,attributes:true,attributeOldValue:true,
      attributeFilter:['hidden','class','data-short','data-fold']});
  }
  /* the More door's menu: the folded doors by their whole names, each
     pressing the door itself */
  function ctMenu(row,more){
    var again=colMenuEl&&colMenuEl._for===more;
    colMenuClose();
    if(again) return;
    var r=more.getBoundingClientRect();
    var m=document.createElement('div');
    m.className='col-menu ct-menu';m.setAttribute('role','menu');m._for=more;
    ctDoors(row).forEach(function(b){
      if(b.tagName!=='BUTTON'||b.hidden||!b.classList.contains('ct-fold'))
        return;
      var x=document.createElement('button');
      x.type='button';x.className='col-menu-row';
      x.setAttribute('role','menuitem');
      var ic=b.querySelector('svg');
      x.innerHTML=(ic?ic.outerHTML:'')+'<span></span>';
      x.querySelector('span').textContent=(b._ct&&b._ct.word)
        ||b.textContent.trim();
      x.title=b.title||'';x.disabled=!!b.disabled;
      x.addEventListener('click',function(e){
        e.stopPropagation();colMenuClose();b.click();});
      m.appendChild(x);
    });
    document.body.appendChild(m);colMenuEl=m;
    m.style.top=Math.round(r.bottom+4)+'px';
    m.style.left=Math.round(Math.max(6,Math.min(r.right-m.offsetWidth,
      window.innerWidth-m.offsetWidth-6)))+'px';
    var f=m.querySelector('.col-menu-row:not(:disabled)');
    if(f) try{f.focus({preventScroll:true});}catch(e){f.focus();}
  }
  /* where a door's own menu hangs: the door, or More when it is folded */
  function ctAnchor(b){
    if(!b||b.getClientRects().length) return b;
    var row=b.closest&&b.closest('.col-tools');
    var m=row&&row.querySelector(':scope>.ct-more');
    return (m&&!m.hidden)?m:b;
  }
  function cpsOpenSlides(name,btn){
    var ds=cpsDecksOf(name);
    if(!ds.length){colToast('No presentation made from “'+name+'” yet');
      return;}
    if(ds.length===1||!btn){cpsOpenDeck(ds[0]);return;}
    /* more than one: which, in the collection menus' own look -- under
       the door, or under More when the door is folded into it */
    colMenuClose();
    var at=ctAnchor(btn),r=at.getBoundingClientRect();
    var m=document.createElement('div');
    m.className='col-menu';m.setAttribute('role','menu');m._for=btn;
    m._back=at;   /* Escape gives the keyboard back to More, if folded */
    var h=document.createElement('div');h.className='col-menu-h';
    h.textContent='Made from “'+name+'”';m.appendChild(h);
    ds.forEach(function(nm){
      var row=document.createElement('button');
      row.type='button';row.className='col-menu-row';
      row.setAttribute('role','menuitem');
      row.innerHTML=bic('newdeck')+'<span></span>';
      row.querySelector('span').textContent=nm;
      row.addEventListener('click',function(e){
        e.stopPropagation();colMenuClose();cpsOpenDeck(nm);});
      m.appendChild(row);
    });
    document.body.appendChild(m);colMenuEl=m;
    m.style.top=Math.round(r.bottom+4)+'px';
    m.style.left=Math.round(Math.max(6,Math.min(r.left,
      window.innerWidth-m.offsetWidth-6)))+'px';
    var f=m.querySelector('.col-menu-row');
    if(f) try{f.focus({preventScroll:true});}catch(e){f.focus();}
  }
  /* the document side's last word does not follow you into the editor,
     where it would sit over the slide beside the editor's own */
  function cpsDocToastOff(){
    var t=$('#doc-toast'); if(t&&!t.hidden){clearTimeout(t._tm);t.hidden=true;}
  }
  /* to the deck: the editor's own resume when it is the deck still in
     hand (choosePresentation's way back), else it opens as any deck does */
  function cpsOpenDeck(nm){
    cpsDocToastOff();
    /* a light open (55-sections-and-strip.js deckOpenLight): the page
       behind, the keyboard and the address follow the first frame */
    deckOpenLight=true;
    try{choosePresentation(nm);}finally{deckOpenLight=false;}
    /* whether the collection changed is asked after the switch has been
       drawn: it reads the collection's stored copy, which the switch
       itself has no need of (a frame, then a task: a timer alone could
       land before a late frame) */
    requestAnimationFrame(function(){setTimeout(function(){
      if(!(pres&&pres.name===nm&&pres.col)||deckEl.hidden) return;
      var model=colModel(pres.col.name);
      if(model&&pres.col.sig&&pres.col.sig!==cpsColSig(model))
        toastActs('“'+pres.col.name+'” has changed since the last update',
          [['Update',
          function(){
            /* for this deck: one opened meanwhile is not asked */
            if(pres&&pres.name===nm&&!deckEl.hidden) cpsUpdateAsk();}]],
          9000);
    },0);});
  }
  /* ---- Back to the collection -----------------------------------------
     The collection's tab, with the deck kept in hand: shown from its
     stored copy (colModel) and drawn only when it differs from what the
     tab shows already. */
  function cpsShowCol(name){
    var A=window.SemApp||{};
    var model=colModel(name);
    if(!model) return false;
    if(isColPres(pres)&&pres.name===name){openCollection(name);return true;}
    flushDraftWrite();
    /* on the open list first: closing the editor brings the collection
       tabs into line with that list (colSync), and a collection not yet on
       it -- one just made from these slides -- lost its shell there */
    notePresentationOpen(name);
    /* the collection's tab the active one already -- where Make and Open
       as slides are clicked, the usual case -- its activate (the tabs'
       marks, the reader's bars, the rail's title, the address, the
       chrome) changes nothing the first frame shows: it follows it */
    var key=colKey(name),closed=false;
    var quiet=!deckEl.hidden&&A.active===key&&!!(A.shells&&A.shells[key]);
    if(!deckEl.hidden){
      cpsPark();
      closeDeckQuiet=quiet;
      try{closeDeck();}finally{closeDeckQuiet=false;}
      closed=true;
    }
    var sh=colShell(name),d=sh._colDrawn,drawn=false;
    if(!(d&&d.view===deckViewGen&&d.sig===colDrawSig(model))){
      colRender(sh,model);drawn=true;
    } else cpsToolsSync(sh.el.querySelector('.col-tools'),name);
    if(quiet) cpsAfterFrame(function(){
      /* still here: anything that moved on meanwhile did its own */
      if(deckEl.hidden&&A.active===key&&A.activate) A.activate(key);
    });
    else if(A.activate) A.activate(key);
    /* The way back does only what it must. A feed drawn now is filtered;
       one drawn earlier still wears its filters, and filtering it again
       would drop and rebuild its index and restyle its cards for
       nothing. closeDeck drew the decks' tabs and activate drew the top
       strip, so drawing them again here would rebuild the side list for
       nothing. */
    if(drawn&&A.refilter) A.refilter(sh.el);
    if(!closed) renderPresTabs();
    return true;
  }
  /* a frame, then idle (at most 250 ms on): what a switch's first frame
     does not show */
  function cpsAfterFrame(fn){
    requestAnimationFrame(function(){
      if(typeof requestIdleCallback==='function')
        requestIdleCallback(fn,{timeout:250});
      else setTimeout(fn,0);
    });
  }
  /* ---- Open slides shows what is already there ----
     Going back to the collection hid the editor with display:none, which
     throws away the style and layout of the whole editor, so Open as
     slides had to build them again and redraw the slide, the strip and
     the ribbon's state. Now the trip to the collection parks the editor:
     hidden as before (deckEl.hidden, so nothing that asks thinks it is
     up), but drawn by nobody, hit by nothing, out of the keyboard's and
     a reader's way, with its layout kept (deck.css .deck.parked[hidden]).
     The way back, while nothing it shows has changed (the deck, every
     edit, what the figures are drawn from, the slide, the zoom, the
     window, the theme), only puts back what closing took away: the
     editing state's classes, the page behind made inert again, the
     keyboard. If anything changed it is the editor's ordinary resume. */
  var cpsParked=null;
  function cpsParkSig(){
    var th=document.body.className.split(/\s+/).filter(function(c){
      return c==='light'||/^th-/.test(c);}).join(' ');
    /* <html>'s classes, but for the two that only say what is in front,
       the deck or a canvas (64 colGutter): those are the trip itself, and
       counted, they made every way back a redraw */
    var hc=document.documentElement.className.split(/\s+/)
      .filter(function(c){return c&&c!=='deck-on'&&c!=='col-canvas-on';})
      .join(' ');
    return [deckGen,deckViewGen,filmGen,cur,deckZoom,window.innerWidth,
      window.innerHeight,window.devicePixelRatio||1,hc,th].join('|');
  }
  function cpsPark(){
    cpsParked=null;
    if(mode!=='edit'||!pres||isColPres(pres)||isViewPres(pres)) return;
    /* ...and where the keyboard was in it (the Collection chip, as a
       rule), for the way back */
    var ae=document.activeElement;
    cpsParked={pres:pres,sig:cpsParkSig(),
      focus:(ae&&ae!==deckEl&&deckEl.contains(ae))?ae:null};
    deckEl.classList.add('parked');
  }
  /* what openDeck asks before anything else it does (55-sections-and-
     strip.js): true when the editor was shown again here and nothing else
     is to be done */
  function cpsResume(m,resume){
    var p=cpsParked;cpsParked=null;
    if(!deckEl.classList.contains('parked')) return false;
    /* shown from here on, either way: the class means nothing on a deck
       that is up, and the next trip away is an ordinary one */
    deckEl.classList.remove('parked');
    if(!resume||m!=='edit'||mode!=='edit'||!p||p.pres!==pres
       ||p.sig!==cpsParkSig()) return false;
    flushTextEdits();
    deckEl.hidden=false;
    notePresentationOpen(pres.name);
    deckEl.classList.add('editing');
    var bc=document.body.classList;
    bc.add('creating-docs');bc.add('slide-editing');bc.add('deck-open');
    /* the window's gutter goes with the class, not a frame after it */
    colGutter();
    var take=deckFocusNote(),back=pres;
    status();
    if(APP.refreshChrome) APP.refreshChrome();
    if(take&&typeof APP.homeTabsRow==='function') APP.homeTabsRow();
    /* No fit: the window, the type and the deck are as they were when
       the ribbon was last fitted (the stamp). What the frame does not
       draw follows it -- the frame is the switch, and these were half of
       it: the page behind made inert (which restyles all of it, under an
       editor that covers it), the address, and the keyboard, where it
       was in the editor when it was parked or where the editor's own
       hand-over puts it. */
    var idle=(typeof requestIdleCallback==='function')
      ?function(f){requestIdleCallback(f,{timeout:250});}
      :function(f){setTimeout(f,0);};
    requestAnimationFrame(function(){idle(function(){
      if(deckEl.hidden||pres!==back) return;
      /* the decks' tabs, as an open marks them. Back's closeDeck drew
         them with the editor down and nothing drew them again, so the
         deck on screen read as not current until its first slide move.
         This is the slide-change gate: rebuilt only because the editor's
         state differs from that build. */
      renderPresRow(true);
      deckIsolate(true,true);
      routeSync();
      if(!take||deckEl.contains(document.activeElement)) return;
      var f=p.focus;
      if(f&&f.isConnected&&!f.disabled&&!f.hidden&&f.offsetParent!==null)
        try{f.focus({preventScroll:true});}catch(e){}
      if(!deckEl.contains(document.activeElement)) deckFocusTake();
    });});
    return true;
  }
  function cpsBack(){
    var c=pres&&pres.col; if(!c||!c.name) return;
    flushTextEdits();
    if(cpsShowCol(c.name)) return;
    cpsGoneAsk(c.name);
  }
  function cpsGoneAsk(name){
    askYes({title:'“'+name+'” is gone',
      what:'Unlink these slides? They stay, but no longer update.',
      ok:'Unlink',cancel:'Keep the link'},function(y){
      if(y!==true) return;
      cpsUnlink(pres);markDirty();refresh();cpsChipSync();cpsToolsSyncOpen();
      toast('Unlinked. The slides stay, but no longer update');
    });
  }
  /* the deck's corner and its File row */
  function cpsChipSync(){
    var b=$('#where-col'),t=$('#where-col-t'),fu=$('#mi-colupd');
    if(!b||!t||!pres) return;
    var c=pres.col,on=!!(c&&c.name)&&!isColPres(pres)&&!isViewPres(pres);
    if(b.hidden!==!on){
      b.hidden=!on;
      if(b.parentNode) b.parentNode.classList.toggle('has-col',on);
    }
    if(fu&&fu.hidden!==!on) fu.hidden=!on;
    /* ...and a part's chip beside it ("From ...", "Part of ..."). With
       three chips in a narrow line (about 171px on a laptop) the part's
       words overdrew this chip and cut the count. With both shown, the
       part's chip takes the line under the other two (deck.css). Set
       here, after partChipSync, which syncWhere runs just before this. */
    var pt=$('#where-part'),both=on&&!!pt&&!pt.hidden,row=b.parentNode;
    if(row&&row.classList.contains('has-part')!==both)
      row.classList.toggle('has-part',both);
    if(!on) return;
    var f=presFacts(c.name),ok=!!(f&&f.kind==='collection');
    /* one word on the corner's line; the sentence is its name */
    var txt=ok?'Collection':'Collection gone';
    if(t.textContent!==txt) t.textContent=txt;
    var said=ok?('Back to the collection “'+c.name+'”')
      :('Its collection “'+c.name+'” is gone');
    if(b.getAttribute('aria-label')!==said) b.setAttribute('aria-label',said);
    var tip=ok?('Back to the collection “'+c.name+'”')
      :('“'+c.name+'” is gone. Click to unlink these slides');
    if(b.title!==tip) b.title=tip;
    b.classList.toggle('gone',!ok);
  }
  /* ---- Make slides: the dialog ----
     Every box is ticked, in the collection's order; untick to leave one
     out, and use Up and Down (or drag) to reorder. What is linked under a
     box goes to its own slides, to its slide's speaker notes, or
     nowhere. A title slide comes first, or not. Create makes the deck and
     opens it. */
  var cpsDlg=null;
  /* `keepWarm`: Create closes it, and hands what its idle time measured on
     to the build */
  function cpsDlgClose(keepWarm){
    if(!keepWarm) cpsWarmStop();
    if(!cpsDlg) return;
    var d=cpsDlg;cpsDlg=null;
    window.removeEventListener('keydown',d._key,true);
    if(d.parentNode) d.parentNode.removeChild(d);
    if(d._back&&d._back.isConnected) try{d._back.focus();}catch(e){}
  }
  function cpsBadge(it){
    if(it.k==='note') return 'your note';
    if(it.k==='text') return 'text box';
    if(it.k==='shape') return 'shape';
    if(it.k==='pic') return 'picture';
    var m=it.meta||{};
    return m.badge||m.kind||'cell';
  }
  function cpsMakeDialog(name){
    var model=colModel(name); if(!model) return;
    var items=model.items||[];
    if(!items.length){colToast('“'+name+'” is empty. Collect a cell '
      +'or add a note first');return;}
    cpsDlgClose();
    var ov=document.createElement('div');ov.className='col-pick cps-dlg';
    ov._back=document.activeElement;
    var box=document.createElement('div');box.className='col-pick-box cps-box';
    box.setAttribute('role','dialog');box.setAttribute('aria-modal','true');
    box.setAttribute('aria-labelledby','cps-dlg-t');
    var hd=document.createElement('div');hd.className='cps-head';
    var t=document.createElement('h2');t.className='cps-t';t.id='cps-dlg-t';
    t.textContent='Make “'+name+'” as a presentation';
    hd.appendChild(t);
    /* the how behind the title's "?", not a paragraph over the list */
    hd.appendChild(qBtn('Each ticked box becomes a slide, in this order: '
      +'a cell as its figure or output under its title, a note as its '
      +'words under its heading. Untick to leave one out; Up and Down, or '
      +'drag, to reorder.\n\nThe presentation stays linked to this '
      +'collection: Update from the collection brings its later changes '
      +'over, and keeps what you did to the slides.','Make slides'));
    box.appendChild(hd);
    var made=cpsDecksOf(name);
    if(made.length){
      var mn=document.createElement('div');mn.className='cps-made';
      /* a deck made from it, or only the one it was made from */
      mn.appendChild(document.createTextNode((made[0].indexOf(
        cpsMadeName(name))===0?'Made already':'Linked already')+': “'
        +made[0]+'” '));
      var ob=document.createElement('button');ob.type='button';
      ob.className='col-btn';ob.innerHTML=bic('present')+'<span>Open it</span>';
      ob.addEventListener('click',function(){cpsDlgClose();cpsOpenDeck(made[0]);});
      mn.appendChild(ob);box.appendChild(mn);
    }
    var list=document.createElement('div');list.className='cps-list';
    list.setAttribute('role','list');
    box.appendChild(list);
    function rowFor(it){
      var r=document.createElement('div');r.className='cps-row';
      r.setAttribute('role','listitem');
      r.dataset.id=it.id;r.draggable=true;
      var grip=document.createElement('span');grip.className='cps-grip';
      grip.setAttribute('aria-hidden','true');grip.textContent='⠇';
      var lab=document.createElement('label');lab.className='cps-lab';
      var ck=document.createElement('input');ck.type='checkbox';ck.checked=true;
      ck.className='cps-ck';
      var num=document.createElement('span');num.className='cps-num';
      var bd=document.createElement('span');bd.className='badge';
      bd.textContent=cpsBadge(it);
      var tt=document.createElement('span');tt.className='cps-it';
      tt.textContent=colTitleOf(it,true);
      lab.appendChild(ck);lab.appendChild(num);lab.appendChild(bd);
      lab.appendChild(tt);
      if(it.under&&it.under.length){
        var u=document.createElement('span');u.className='cps-under';
        u.textContent='+ '+colUnderWords(it.under)+' linked';
        lab.appendChild(u);
      }
      /* what rides it goes onto its slide with it */
      var rd=ride.riders[it.id];
      if(rd&&rd.length){
        var o=document.createElement('span');o.className='cps-under';
        o.textContent='+ '+rd.length+' on it';
        o.title=rd.map(function(x){return colTitleOf(x,true);}).join(', ');
        lab.appendChild(o);
      }
      ck.setAttribute('aria-label','Make a slide of “'
        +colTitleOf(it,true)+'”');
      ck.addEventListener('change',function(){
        r.classList.toggle('off',!ck.checked);sum();});
      var up=document.createElement('button');up.type='button';
      up.className='col-btn cps-up';up.innerHTML=bic('up')+'<span>Up</span>';
      up.title='Earlier in the presentation';
      var dn=document.createElement('button');dn.type='button';
      dn.className='col-btn cps-down';dn.innerHTML=bic('down')+'<span>Down</span>';
      dn.title='Later in the presentation';
      /* the moved row keeps the focus: on the arrow pressed, or -- at the
         top or the bottom, where that arrow is now off -- on its other
         one (a disabled button takes no focus, and it fell to the page) */
      function keep(b,o){
        try{(b.disabled?o:b).focus({preventScroll:false});}
        catch(e){(b.disabled?o:b).focus();}
      }
      up.addEventListener('click',function(){
        var p=r.previousElementSibling;
        if(p){list.insertBefore(r,p);renum();keep(up,dn);}});
      dn.addEventListener('click',function(){
        var n=r.nextElementSibling;
        if(n){list.insertBefore(n,r);renum();keep(dn,up);}});
      r.appendChild(grip);r.appendChild(lab);r.appendChild(up);r.appendChild(dn);
      return r;
    }
    /* a text box or shape riding a box is not a row: it goes where its
       box goes (the box's row says so) */
    var ride=colRideMap(model);
    items.forEach(function(it){
      if(!ride.host[it.id]) list.appendChild(rowFor(it));});
    /* drag a row to its place: it moves under the pointer as it goes */
    var dragging=null;
    list.addEventListener('dragstart',function(e){
      var r=e.target.closest&&e.target.closest('.cps-row');
      if(!r) return;
      dragging=r;r.classList.add('drag');
      try{e.dataTransfer.effectAllowed='move';
        e.dataTransfer.setData('text/plain',r.dataset.id);}catch(err){}
    });
    list.addEventListener('dragover',function(e){
      if(!dragging) return;
      e.preventDefault();
      var r=e.target.closest&&e.target.closest('.cps-row');
      if(!r||r===dragging) return;
      var b=r.getBoundingClientRect();
      if(e.clientY<b.top+b.height/2) list.insertBefore(dragging,r);
      else list.insertBefore(dragging,r.nextSibling);
    });
    list.addEventListener('drop',function(e){if(dragging) e.preventDefault();});
    list.addEventListener('dragend',function(){
      if(dragging) dragging.classList.remove('drag');
      dragging=null;renum();
    });
    var opts=document.createElement('div');opts.className='cps-opts';
    var anyUnder=items.some(function(it){return it.under&&it.under.length;});
    var fs=document.createElement('fieldset');fs.className='cps-under-set';
    var lg=document.createElement('legend');
    lg.textContent='Linked under a box';fs.appendChild(lg);
    ['notes','slides','none'].forEach(function(k){
      var l=document.createElement('label');l.className='cps-radio';
      var rd=document.createElement('input');rd.type='radio';
      rd.name='cps-under';rd.value=k;rd.checked=(k==='notes');
      l.appendChild(rd);l.appendChild(document.createTextNode(' '+CPS_UNDER[k]));
      rd.addEventListener('change',sum);
      fs.appendChild(l);
    });
    if(!anyUnder){fs.disabled=true;fs.title='Nothing is linked under a box '
      +'here';}
    opts.appendChild(fs);
    var tl=document.createElement('label');tl.className='cps-check';
    var tck=document.createElement('input');tck.type='checkbox';tck.checked=true;
    tck.className='cps-titleck';
    tl.appendChild(tck);
    tl.appendChild(document.createTextNode(' Title slide first'));
    tck.addEventListener('change',sum);
    opts.appendChild(tl);
    box.appendChild(opts);
    var foot=document.createElement('div');foot.className='cps-foot';
    var say=document.createElement('span');say.className='cps-sum';
    say.setAttribute('role','status');
    var sp=document.createElement('span');sp.className='cps-spring';
    var cancel=document.createElement('button');cancel.type='button';
    cancel.className='col-btn';cancel.innerHTML=bic('exit')+'<span>Cancel</span>';
    var go=document.createElement('button');go.type='button';
    go.className='col-btn primary cps-go';
    go.innerHTML=bic('newdeck')+'<span>Create presentation</span>';
    foot.appendChild(say);foot.appendChild(sp);foot.appendChild(cancel);
    foot.appendChild(go);box.appendChild(foot);
    ov.appendChild(box);
    function chosen(){
      return [].filter.call(list.children,function(r){
        return r.querySelector('.cps-ck').checked;}).map(function(r){
        return r.dataset.id;});
    }
    function under(){
      var r=box.querySelector('input[name="cps-under"]:checked');
      return (r&&!fs.disabled)?r.value:'notes';
    }
    function renum(){
      [].forEach.call(list.children,function(r,i){
        r.querySelector('.cps-num').textContent=String(i+1);
        var u=r.querySelector('.cps-up'),d=r.querySelector('.cps-down');
        u.disabled=(i===0);d.disabled=(i===list.children.length-1);
      });
      sum();
    }
    function sum(){
      var ids=chosen(),byId=cpsById(model);
      /* an empty note or text box makes no slide */
      var n=ids.filter(function(id){return !cpsEmpty(byId[id]);}).length;
      if(under()==='slides') ids.forEach(function(id){
        n+=((byId[id]||{}).under||[]).length;});
      if(ids.length&&tck.checked) n++;
      var rows=list.children.length;
      say.textContent=ids.length
        ?(ids.length+' of '+rows+' box'+(rows===1?'':'es')
          +' → '+n+' slide'+(n===1?'':'s'))
        :'Tick a box to make a slide of it';
      go.disabled=!ids.length;
    }
    renum();
    cancel.addEventListener('click',cpsDlgClose);
    ov.addEventListener('click',function(e){if(e.target===ov) cpsDlgClose();});
    go.addEventListener('click',function(){
      var ids=chosen(); if(!ids.length) return;
      var o={under:under(),title:tck.checked};
      cpsDlgClose(true);
      cpsMakeSoon(name,ids,o);
    });
    /* The keys stay in the box. Focus begins on the first box's tick,
       Tab and Shift+Tab go round inside the dialog, and Enter anywhere
       but on a button (which answers Enter itself) is Create. */
    function stops(){
      return [].filter.call(box.querySelectorAll('input,button,select'),
        function(el){return !el.disabled&&el.offsetParent!==null
          &&!(el.closest('fieldset')||{}).disabled;});
    }
    ov._key=function(e){
      if(!cpsDlg) return;
      if(e.key==='Escape'){e.preventDefault();e.stopPropagation();cpsDlgClose();}
      else if(e.key==='Tab'){
        var f=stops(); if(!f.length) return;
        var i=f.indexOf(document.activeElement);
        var to=i<0?f[0]:e.shiftKey?(i===0?f[f.length-1]:null)
          :(i===f.length-1?f[0]:null);
        if(to){e.preventDefault();e.stopPropagation();to.focus();}
      }
      else if(e.key==='Enter'&&e.target&&box.contains(e.target)
              &&e.target.tagName!=='BUTTON'){
        e.preventDefault();e.stopPropagation();
        if(!go.disabled) go.click();
      }
    };
    window.addEventListener('keydown',ov._key,true);
    document.body.appendChild(ov);
    cpsDlg=ov;
    var first=list.querySelector('.cps-ck')||go;
    try{first.focus({preventScroll:true});}catch(e){first.focus();}
    cpsWarmStart(model);
  }
  /* ---- While the dialog is open, Create is got ready ----
     Create would otherwise pay in one go for measuring every note and
     output at the slide's width (the builder's measurer), for wiring the
     editor's tools the first time in a session, and for styling and
     laying out an editor that had been taken down (display:none). The
     dialog is up for seconds while boxes are ticked, so that work is done
     a piece per idle moment: every box measured as the builder will ask
     (the answers kept for Create), the editor's tools wired, and the
     hidden editor parked and laid out (cpsPark's state, with no deck to
     come back to). Create then builds from answers already in hand and
     opens an editor that is already styled. Cancel takes it all down. */
  var cpsWarmS=null;
  function cpsIdle(fn){
    if(typeof requestIdleCallback==='function')
      requestIdleCallback(fn,{timeout:1200});
    else setTimeout(function(){fn(null);},40);
  }
  function cpsWarmStart(model){
    cpsWarmStop();
    var w=cpsWarmS={measure:autoNoteMeasurer(),metrics:{},
      left:cpsWanted(model,'slides').filter(function(it){
        return !colIsFurn(it);}),live:true};
    function alive(){return w.live&&cpsWarmS===w;}
    function measureSome(dl){
      if(!alive()) return;
      /* one box at least, then as many as the idle moment has room for */
      do{
        var it=w.left.shift(); if(!it) break;
        try{autoDeckBuild({name:'',sections:[cpsSection(it,w)],
          measure:w.measure,measureWide:w.measure.wide});}catch(e){}
      } while(w.left.length&&dl&&dl.timeRemaining()>8);
      cpsIdle(w.left.length?measureSome:tools);
    }
    function tools(){
      if(!alive()) return;
      if(!editorToolsReady&&deckEl.hidden) initEditorTools();
      cpsIdle(layout);
    }
    function layout(){
      if(!alive()||!deckEl.hidden||deckEl.classList.contains('parked'))
        return;
      /* parked as the editor will be shown -- in edit mode, its strip's
         column and its ribbon up (setUIModeRun shows them again) -- and
         laid out once, now: a read inside a skipped subtree lays it out,
         and the layout is kept */
      deckEl.classList.add('parked');deckEl.classList.add('editing');
      if(editorToolsReady){
        var dc=$('#deck-create'),et=$('#edit-tools');
        if(dc) dc.hidden=false;
        if(et) et.hidden=false;
      }
      var main=deckEl.querySelector('.deck-main');
      if(main) void main.offsetWidth;
      if(editorToolsReady) cpsIdle(bar);
    }
    /* The ribbon as the open will have it, fitted ahead of time. The
       first deck of a session would otherwise pay the ribbon's first fit
       (every group measured at every rung) inside the open. Its groups
       are set as the open sets them (the tab, nothing selected) and it is
       fitted here while parked. The fit's key leaves out what the parked
       page and the open one differ in (.parked and the editor's classes
       on the page: 05-figures-and-ribbon.js), so the open finds the fit
       already made. Done in two idle moments: the groups, then the fit. */
    function bar(){
      if(!alive()||!cpsWarmParked()) return;
      cpsWarmEdit(function(){
        applyTab();showFmt();
        if(typeof syncRibbonGroups==='function') syncRibbonGroups();
      });
      cpsIdle(fit);
    }
    function fit(){
      if(!alive()||!cpsWarmParked()) return;
      cpsWarmEdit(fitEditRibbon);
    }
    cpsIdle(measureSome);
  }
  /* parked by the warm-up itself, not by Back to the collection (a deck
     in hand keeps its ribbon as it was) */
  function cpsWarmParked(){
    return deckEl.hidden&&deckEl.classList.contains('parked')&&!cpsParked
      &&editorToolsReady;
  }
  /* fn as the editor in edit mode would run it, the mode put back */
  function cpsWarmEdit(fn){
    var was=mode;mode='edit';
    try{fn();}catch(e){}
    finally{mode=was;}
  }
  function cpsWarmStop(){
    var w=cpsWarmS; if(!w) return;
    cpsWarmS=null;w.live=false;
    try{w.measure.done();}catch(e){}
    /* the editor parked for a Create that did not come: hidden as before.
       A deck parked by Back to the collection (cpsParked) stays parked */
    if(deckEl.hidden&&!cpsParked&&deckEl.classList.contains('parked')){
      deckEl.classList.remove('parked');
      if(mode!=='edit') deckEl.classList.remove('editing');
    }
  }
  /* ---- Create: the deck, kept and opened ----
     Three steps, not one: the dialog goes and "Making..." is shown at
     once; the slides are built in a task of their own; the new deck is
     kept and opened in the next. Opening is the editor's own open
     (importDeckText), which every new deck pays and which costs far more
     than the build, and a dialog left frozen on screen through both reads
     as a hang. */
  function cpsMakeDeck(name,ids,opts){
    var model=colModel(name); if(!model) return null;
    var byId=cpsById(model);
    var chosen=ids.map(function(id){return byId[id];}).filter(Boolean);
    if(!chosen.length) return null;
    /* what the dialog's idle time measured, used up here and let go */
    var warm=cpsWarmS,deck;
    cpsWarmS=null;
    try{deck=cpsBuildDeck(model,chosen,opts||{},warm||null);}
    finally{if(warm){warm.live=false;try{warm.measure.done();}catch(e){}}}
    if(!deck.slides.length){
      colToast('Nothing to make slides from');return null;}
    return deck;
  }
  function cpsMakeSoon(name,ids,opts){
    colToast('Making slides from “'+name+'”');
    function next(fn){setTimeout(fn,0);}
    requestAnimationFrame(function(){next(function(){
      var deck=cpsMakeDeck(name,ids,opts); if(!deck) return;
      next(function(){cpsOpenMade(name,deck,next);});
    });});
  }
  /* the same, at once: the browser drives call this */
  function cpsMake(name,ids,opts){
    var deck=cpsMakeDeck(name,ids,opts);
    return deck?cpsOpenMade(name,deck):0;
  }
  /* Keeps, then opens. The deck is kept as every new deck is (by the
     importer, under a free name) and opened as any deck is (openDeck).
     With `step` (Create's own way) the two are tasks of their own. An
     editor already parked and in edit mode gets the new deck's strip
     built in between, so the open keeps those rows (filmMoveMark) and no
     single task holds both the strip and the rest of the editor. */
  function cpsOpenMade(name,deck,step){
    cpsDocToastOff();
    var json=JSON.stringify(deck);
    var nm=cpsKeepMade(deck);
    if(!nm){
      /* this browser had no room for it: use the importer's own way,
         which opens it from the object in hand */
      if(!importDeckText(JSON.stringify({presentations:[deck]}),false,
        'keep')) return 0;
      return cpsMadeOpened(name,json);
    }
    if(step){
      cpsPrepMade(nm);
      step(function(){cpsShowMade(name,nm,json);});
      return 0;
    }
    return cpsShowMade(name,nm,json);
  }
  function cpsKeepMade(deck){
    var base=String(deck.name||'slides'),nm=base,k=1;
    while(savedByName(nm)||draftGet(nm)){k++;nm=base+'-'+k;}
    var d=deep(deck);d.name=nm;
    return importDeckText(JSON.stringify({presentations:[d]}),true)?nm:'';
  }
  function cpsPrepMade(nm){
    if(!deckEl.hidden||!deckEl.classList.contains('parked')
       ||!editorToolsReady) return;
    loadPresentation(nm);cur=0;activePane=-1;
    /* drawn as the editor will draw it: in edit mode (the first deck of a
       session finds the editor in no mode yet -- the mode is the open's
       to set, so it is put back), and with the ribbon's fit held: it is
       fitted when it is shown, with the page's own classes on */
    var was=mode,held=ribbonFitHold,owed=ribbonFitOwed;
    mode='edit';ribbonFitHold=true;
    /* ...in its column, which edit mode shows (setUIModeRun): a strip
       drawn with no width is drawn again */
    var dc=$('#deck-create'); if(dc) dc.hidden=false;
    try{renderCreate();}catch(e){}
    finally{mode=was;ribbonFitHold=held;ribbonFitOwed=owed;}
  }
  function cpsShowMade(name,nm,json){
    if(!(pres&&pres.name===nm)){
      if(!draftGet(nm)) return 0;   /* gone in the meantime */
      loadPresentation(nm);cur=0;activePane=-1;
    }
    lsSet(PFX+'last',nm,true);
    if(deckEl.hidden){
      deckOpenLight=true;
      try{openDeck('edit');}finally{deckOpenLight=false;}
    }
    else {
      notePresentationOpen(nm);status();refresh();
      if(mode==='edit') deckFocusTake();
    }
    return cpsMadeOpened(name,json);
  }
  function cpsMadeOpened(name,json){
    if(!pres||!pres.col) return 0;
    var made=pres.name,k=(pres.slides||[]).length;
    /* a new deck is written to the project file soon, as any edit is.
       Otherwise it stays in this browser's drafts, "unsaved", until some
       other save carries it. */
    deckMadeNew();
    /* what Ctrl+Z takes back while the deck is as it was made */
    cpsMadeDecks[made]={col:name,json:json,sig:cpsMadeSig()};
    updateUndoBtns();
    cpsToolsSyncOpen();
    var nov=(pres.slides||[]).filter(function(s){
      return (s.comments||[]).some(function(c){return c&&c.text===CPS_OVER;});
    }).length;
    /* short, and true wherever the deck can be from here: Escape docks
       the editor beside the collection, where no Collection chip is
       drawn, so the buttons are named in Help */
    toastActs('“'+made+'”: '+k+' slide'+(k===1?'':'s')+', linked to “'
      +name+'”'+(nov?(', '+nov+' too long (see '+(nov===1?'its comment'
        :'their comments')+')'):''),[['Undo',function(){
        if(pres&&pres.name===made&&cpsMadeDecks[made]) cpsUndoMake(made);}]],
      9000);
    return k;
  }
  /* ---- Update from the collection ----
     Works out first what would change, and asks about it: the linked
     boxes whose item the collection changed, the items with no slide yet,
     the slides whose items have gone, and whether the order differs. Pure
     over the deck and the collection (a test runs it). */
  function cpsDiff(deck,model){
    var col=deck.col||{},under=CPS_UNDER[col.under]?col.under:'notes';
    var byId=cpsById(model),wanted=cpsWanted(model,under);
    var rank={};
    wanted.forEach(function(it,i){rank[it.id]=i;});
    var shown={},gone=[],deadBoxes=[],writes=[],clash=[],notes=[],
      shapes=[],ownOf={},known=null;
    if(Array.isArray(col.known)){
      known={};col.known.forEach(function(id){known[id]=1;});}
    function live(id){return !!(id&&byId[id]&&rank[id]!=null);}
    /* one this file never had from its collection came with a slide of
       another file's: it is yours, not one that has gone */
    function ours(id){return live(id)||!known||known[id]===1;}
    /* the collection's words for a box: written where the box still holds
       what it was given; where you changed them as well, asked (a clash) */
    function offer(si,ai,a,w,md){
      var h=cpsHash(w);
      if(h===a.cs) return;
      var x={si:si,ai:ai,text:w,cs:h,md:md};
      (cpsEdited(a)?clash:writes).push(x);
    }
    (deck.slides||[]).forEach(function(s,si){
      if(s.lk){
        wanted.forEach(function(it){if(cpsShows(s,it.id)) shown[it.id]=1;});
        return;
      }
      var any=false,alive=false;
      if(typeof s.ci==='string'&&s.ci&&ours(s.ci)){
        any=true;
        if(live(s.ci)){alive=true;shown[s.ci]=1;}
      }
      /* the slide that is an item's own: the one it names, the first */
      var own=cpsSlideItem(s);
      if(live(own)&&ownOf[own]==null) ownOf[own]=si;
      (s.annots||[]).forEach(function(a,ai){
        var id=cpsItemOf(a);
        if(a&&a.cr==='name'&&!id){
          /* the title slide's heading is the collection's name */
          offer(si,ai,a,model.name,false);
          return;
        }
        if(!id||!ours(id)) return;
        any=true;
        var it=byId[id];
        if(!live(id)){deadBoxes.push({si:si,ai:ai});return;}
        alive=true;shown[it.id]=1;
        if(a.cr==='cell'){
          /* (a live link of the collection's cell stays one) */
          if(it.ref&&a.ref!==it.ref&&!(deck.live&&deck.live[a.ref]
             &&refCell(a.ref)===refCell(it.ref)))
            writes.push({si:si,ai:ai,ref:it.ref});
          return;
        }
        if(a.cr==='shape'||a.cr==='pic') return;
        /* the collection's words are written only where the collection
           changed them since this box took them, so words retyped on the
           slide stay until then. A part the item no longer has (a heading
           taken off, a note emptied) is never written as nothing over
           what the box shows: its slide changes shape instead (below). */
        var w=cpsWant(it,a.cr); if(w==null||w==='') return;
        offer(si,ai,a,w,((a.cr==='text'||a.cr==='note')&&it.k==='note')
          ||a.cr==='tbox');
      });
      if(any&&!alive) gone.push(si);
    });
    /* A box that gained or lost a part: words under a heading-only note,
       a heading over a note of words, a heading taken away. Rewriting
       only the existing boxes would send the new words nowhere and write
       an empty title over the existing one. So the part that arrived gets
       a box (laid out as Make lays it out), the box of a part that went
       is taken off (or kept, if its words were changed), and the item's
       boxes still where they were made are laid out again around them. */
    Object.keys(ownOf).forEach(function(id){
      var si=ownOf[id],s=deck.slides[si],it=byId[id];
      var had=typeof s.cp==='string'?s.cp:cpsPartsOf(s,id);
      var want=cpsPartsWant(it),add=[],drop=[];
      function dropBoxes(cr){
        (s.annots||[]).forEach(function(a,ai){
          if(cpsItemOf(a)===id&&a.cr===cr)
            drop.push({ai:ai,mine:cpsEdited(a)});});
      }
      if(had.indexOf('n')>=0){
        /* the whole note in one box takes its heading and words as they
           come; only a note emptied leaves it with nothing to show */
        if(it.k!=='note'||String(it.md||'').trim()) return;
        dropBoxes('note');
        if(drop.length) shapes.push({si:si,id:id,add:[],drop:drop,cp:''});
        return;
      }
      [['t','title'],['b','text']].forEach(function(p){
        var now=want.indexOf(p[0])>=0,was=had.indexOf(p[0])>=0;
        if(now&&!was) add.push(p[1]);
        if(was&&!now) dropBoxes(p[1]);
      });
      if(want!==had) shapes.push({si:si,id:id,add:add,drop:drop,cp:want});
    });
    /* the speaker notes a box's linked items make, on its own slide. A
       second box sharing that slide (Make as collection files a slide's
       figure and its words as two) has notes of none, and must not read
       as the collection having taken them away. */
    wanted.forEach(function(it){
      var si=ownOf[it.id]; if(si==null) return;
      var s=deck.slides[si];
      if(cpsSlideItem(s)!==it.id) return;
      var tx=cpsNotesOf(it,under),h=cpsHash(tx);
      if(s.cs===h||(!s.cs&&!tx)) return;
      var have=String(s.notes||'').replace(/^\s+|\s+$/g,'');
      /* The user's notes are not taken away. Notes that are still exactly
         what the collection gave last time (or none) are replaced; notes
         that were written or changed keep their words, and the
         collection's new ones are added under them. */
      var mine=!!have&&cpsHash(have)!==s.cs;
      var text=tx;
      if(mine) text=(!tx||have.indexOf(tx)>=0)?have:(have+'\n\n'+tx);
      if(text===have&&mine){
        notes.push({si:si,text:have,cs:h,kept:true});return;}
      notes.push({si:si,text:text,cs:h,added:mine});
    });
    /* the boxes with no slide: NEW ones the deck has never seen, and
       ones it knows -- left out when it was made, declined at an update,
       or whose slide you deleted -- which are offered, never assumed */
    var fresh=[],unshown=[],ridden=[],R=colRideMap(model);
    wanted.forEach(function(it){
      if(shown[it.id]) return;
      if((it.k==='note'||it.k==='text')&&!cpsTitle(it)
         &&!cpsNoteParts(it.md).body) return;
      /* a new text box or shape on a box that has its slide goes onto
         that slide. On a box with none, it comes with that box's slide
         when the box does, and never gets a slide of its own. */
      var h=R.host[it.id];
      if(h){
        if(!(known&&known[it.id])&&ownOf[h.id]!=null)
          ridden.push({si:ownOf[h.id],id:it.id});
        return;
      }
      if(known&&known[it.id]) unshown.push(it); else fresh.push(it);
    });
    /* in the collection's order already? the linked slides, read down */
    var seq=[];
    (deck.slides||[]).forEach(function(s){
      var r=cpsRankOf(s,rank); if(r>=0) seq.push(r);});
    var ordered=seq.every(function(r,i){return !i||seq[i-1]<=r;});
    /* a box whose item has gone, on a slide that still shows one: it is
       the slide's own box from now on (the slide stays) */
    deadBoxes=deadBoxes.filter(function(x){return gone.indexOf(x.si)<0;});
    var changed={};
    writes.forEach(function(w){changed[w.si]=1;});
    shapes.forEach(function(x){changed[x.si]=1;});
    notes.forEach(function(n){if(!n.kept) changed[n.si]=1;});
    ridden.forEach(function(x){changed[x.si]=1;});
    return {under:under,rank:rank,wanted:wanted,fresh:fresh,unshown:unshown,
      gone:gone,byId:byId,
      deadBoxes:deadBoxes,writes:writes,clash:clash,shapes:shapes,
      notes:notes,ordered:ordered,ridden:ridden,
      changed:Object.keys(changed).length};
  }
  /* where a slide sits in the collection's order: its own item's place,
     else its earliest live box's */
  function cpsRankOf(s,rank){
    if(!s||s.lk) return -1;
    if(typeof s.ci==='string'&&rank[s.ci]!=null) return rank[s.ci];
    var best=-1;
    (s.annots||[]).forEach(function(a){
      var r=rank[cpsItemOf(a)];
      if(r!=null&&(best<0||r<best)) best=r;
    });
    return best;
  }
  /* the slides in the collection's order: each linked slide carries the
     slides of your own that follow it; those before the first linked one
     (a title slide) stay first */
  function cpsOrdered(slides,rank){
    var head=[],groups=[],g=null;
    slides.forEach(function(s,i){
      var r=cpsRankOf(s,rank);
      if(r<0){(g?g.list:head).push(s);return;}
      g={r:r,i:i,list:[s]};groups.push(g);
    });
    groups.sort(function(a,b){return (a.r-b.r)||(a.i-b.i);});
    var out=head.slice();
    groups.forEach(function(x){out.push.apply(out,x.list);});
    return out;
  }
  /* where a slide for wanted[k] goes: after the slides of the nearest
     item before it that has one, and the slides of your own after those */
  function cpsInsertAt(slides,wanted,k,rank){
    var at=-1,j;
    for(j=k-1;j>=0&&at<0;j--){
      var id=wanted[j].id;
      slides.forEach(function(s,i){if(cpsShows(s,id)) at=i;});
    }
    if(at<0){
      /* nothing before it: ahead of the first linked slide, after any
         slides of your own that lead the deck (a title slide) */
      for(j=0;j<slides.length;j++) if(cpsRankOf(slides[j],rank)>=0) return j;
      return slides.length;
    }
    at++;
    while(at<slides.length&&cpsRankOf(slides[at],rank)<0
          &&!cpsSlideItem(slides[at])) at++;
    return at;
  }
  function cpsUnlinkBox(a){
    if(!a) return;
    if(typeof a.ci==='string') delete a.ci;   /* not a clone's number */
    delete a.cit;delete a.cr;delete a.cs;delete a.cg;
    if(a.k!=='chart') delete a.ct;
  }
  function cpsUnlinkSlide(s){
    if(!s) return;
    delete s.ci;delete s.cs;delete s.cp;
    (s.annots||[]).forEach(cpsUnlinkBox);
  }
  function cpsUnlink(d){
    if(!d) return;
    delete d.col;
    (d.slides||[]).forEach(function(s){if(s&&!s.lk) cpsUnlinkSlide(s);});
  }
  /* apply what was chosen: v.add (bool), v.gone ('mark'|'remove'|'keep'),
     v.order (bool), v.mine ('keep'|'take': words changed on both sides).
     Pure over the deck and the collection, bar the slides built for new
     items and for a box's new shape (`build`). Returns what it did. */
  var CPS_LAY=['x','y','w','h','fh','size','style','b'];
  function cpsApply(deck,model,d,v,build){
    var did={text:0,notes:0,added:0,removed:0,marked:0,ordered:false,
      kept:0,mine:0,shaped:0};
    function put(w){
      var a=deck.slides[w.si].annots[w.ai];
      if(w.ref){a.ref=w.ref;did.text++;return;}
      if(a.text!==w.text){
        a.text=w.text;delete a.html;
        /* a note's words are Markdown: a plain or list box that takes
           them becomes a Markdown box, or its marks would print */
        if(w.md&&!a.md){a.md=1;delete a.list;}
        did.text++;
      }
      a.cs=w.cs;cpsCtSet(a);
    }
    d.writes.forEach(put);
    /* words changed on the slide and in the collection: yours stay unless
       you chose the collection's; either way this change has been seen */
    (d.clash||[]).forEach(function(w){
      if(v.mine==='take'){put(w);return;}
      deck.slides[w.si].annots[w.ai].cs=w.cs;did.mine++;
    });
    d.notes.forEach(function(n){
      var s=deck.slides[n.si];
      s.cs=n.cs;
      if(n.kept){did.kept++;return;}
      if(n.text) s.notes=n.text; else delete s.notes;
      did.notes++;
    });
    d.deadBoxes.forEach(function(x){
      cpsUnlinkBox(deck.slides[x.si].annots[x.ai]);});
    /* a box's new shape: after the writes, which name boxes by place */
    (d.shapes||[]).forEach(function(x){
      cpsReshape(deck.slides[x.si],x,(d.byId||cpsById(model))[x.id],build);
      did.shaped++;
    });
    /* a new text box or shape goes onto the slide of the box it rides,
       linked as Make links one, and nothing else on that slide is
       touched */
    var R=colRideMap(model),by=d.byId||cpsById(model);
    (d.ridden||[]).forEach(function(x){
      var s=deck.slides[x.si],r=by[x.id],h=R.host[x.id];
      if(!s||!r||!h) return;
      var a=cpsRiderAnnot(r,h,s,model,deck);
      var one={};one[r.id]=r;
      cpsStamp([{annots:[a]}],one);
      (s.annots=s.annots||[]).push(a);
      cpsRiderAnim(s,a,r);
      did.ridden=(did.ridden||0)+1;
    });
    var goneSet={};d.gone.forEach(function(si){goneSet[si]=1;});
    var how=v.gone||'mark',slides=[];
    deck.slides.forEach(function(s,si){
      if(!goneSet[si]){
        /* a slide whose own item went but whose boxes still show one */
        if(s.ci&&!s.lk&&d.rank[s.ci]==null){
          var keep=cpsSlideItemOfBoxes(s,d.rank);
          if(keep){s.ci=keep;s.cp=cpsPartsOf(s,keep);}
          else {delete s.ci;delete s.cp;}
        }
        slides.push(s);return;
      }
      if(how==='remove'){did.removed++;return;}
      cpsUnlinkSlide(s);
      if(how==='mark'){
        s.comments=(Array.isArray(s.comments)?s.comments:[]).concat([{
          id:typeof cmtId==='function'?cmtId():('c'+Date.now().toString(36)),
          t:Date.now(),
          text:'Its box is no longer in the collection “'+model.name
            +'”. The slide is yours now.'}]);
        did.marked++;
      }
      slides.push(s);
    });
    if(!slides.length&&deck.slides.length)
      slides.push(typeof emptySlide==='function'?emptySlide()
        :{layout:'blank',panes:[],annots:[]});
    deck.slides=slides;
    var adding=(v.add?d.fresh:[]).concat(v.old?(d.unshown||[]):[]);
    if(adding.length){
      var made=build(adding),by={};
      made.forEach(function(s){
        var id=cpsSlideItem(s); if(id) (by[id]=by[id]||[]).push(s);});
      d.wanted.forEach(function(it,k){
        var got=by[it.id]; if(!got) return;
        var at=cpsInsertAt(deck.slides,d.wanted,k,d.rank);
        /* under the heading of the slide they follow: with none, they would
           take the slides after them out of it (normSections) */
        var to=deck.slides[at-1]||deck.slides[at];
        if(to&&to.sec&&!to.lk) got.forEach(function(s){s.sec=to.sec;});
        Array.prototype.splice.apply(deck.slides,[at,0].concat(got));
        did.added+=got.length;
      });
      /* a new box's speaker notes, as Make gives them */
      adding.forEach(function(it){
        var tx=cpsNotesOf(it,d.under),got=by[it.id];
        if(tx&&got&&got[0]){got[0].notes=tx;got[0].cs=cpsHash(tx);}
      });
    }
    if(v.order&&!d.ordered){
      deck.slides=cpsOrdered(deck.slides,d.rank);did.ordered=true;}
    /* (a deck no longer linked, because the collection was deleted, has
       nothing to remember about it) */
    if(deck.col){
      deck.col.sig=cpsColSig(model);
      /* everything there now has been seen: what you did not add is a box
         left out, offered again only as one */
      deck.col.known=cpsKnownIds(model,d.under);
    }
    return did;
  }
  /* one slide, its box's new shape (x: from cpsDiff's shapes): the boxes
     of parts it lost go (or, holding words you typed, stay as yours); a
     part it gained gets the box Make would give it; and the box's other
     boxes still where they were made take Make's place for the new
     shape -- the ones you moved or sized stay put. */
  function cpsReshape(s,x,it,build){
    var an=s.annots=s.annots||[];
    /* an arrow names its box by place: it keeps the box, or stays where it
       was drawn when the box goes */
    var was=an.slice(),ends=tiedEnds(s);
    x.drop.slice().sort(function(p,q){return q.ai-p.ai;}).forEach(function(dd){
      if(dd.mine) cpsUnlinkBox(an[dd.ai]); else an.splice(dd.ai,1);});
    retieAfter(s,was,ends);
    var fresh=(it&&(x.add.length||an.some(function(a){
      return cpsItemOf(a)===x.id&&typeof a.cg==='string';})))
      ?((build([it])||[])[0]||null):null;
    if(fresh){
      var have={};
      an.forEach(function(a){
        if(cpsItemOf(a)===x.id&&a.cr&&!have[a.cr]) have[a.cr]=a;});
      (fresh.annots||[]).forEach(function(f){
        if(!f||f.ci!==x.id||!f.cr) return;
        var e=have[f.cr];
        if(e){
          if(typeof e.cg==='string'&&e.cg===cpsGeom(e)){
            CPS_LAY.forEach(function(k){
              if(f[k]!=null) e[k]=f[k]; else delete e[k];});
            e.cg=cpsGeom(e);
          }
          return;
        }
        if(x.add.indexOf(f.cr)>=0) an.push(f);
      });
    }
    s.cp=x.cp;
  }
  /* the first live item a slide's boxes name, when its own has gone */
  function cpsSlideItemOfBoxes(s,rank){
    var an=(s&&s.annots)||[];
    for(var i=0;i<an.length;i++)
      if(rank[cpsItemOf(an[i])]!=null) return cpsItemOf(an[i]);
    return '';
  }
  function cpsUpdateAsk(){
    if(!pres||!pres.col||!pres.col.name) return;
    flushTextEdits();
    var name=pres.col.name,model=colModel(name);
    if(!model){cpsGoneAsk(name);return;}
    var d=stpBareFor(function(){return cpsDiff(pres,model);});
    function names(list){
      var t=list.slice(0,3).map(function(x){return '“'+x+'”';})
        .join(', ');
      return t+(list.length>3?(' and '+(list.length-3)+' more'):'');
    }
    function slideNames(sis){
      return names(sis.map(function(si){
        return slideTitle(pres.slides[si])||('slide '+slideNo(si));}));
    }
    var nun=d.unshown.length,ncl=d.clash.length;
    /* A new order alone is a change to offer, while the collection has
       changed since these slides last took it: slides in an order of your
       own are not asked about every time */
    var sig=cpsColSig(model),moved=!d.ordered&&pres.col.sig!==sig;
    var same=!d.fresh.length&&!d.gone.length&&!d.changed
      &&!d.deadBoxes.length&&!ncl;
    if(same&&!moved){
      var kn=cpsKnownIds(model,d.under);
      if(pres.col.sig!==sig||JSON.stringify(pres.col.known||null)
         !==JSON.stringify(kn)){
        pres.col.sig=sig;pres.col.known=kn;markDirty(true);}
      var up='Up to date with “'+name+'”';
      if(!nun){toast(up,4000);return;}
      /* what was left out stays out, unless the user says otherwise. The
         reply is for this deck and this collection: it is worked out again
         when pressed, and only while they are still the ones on screen,
         since a diff kept from before could be applied to a different
         deck opened meanwhile. */
      var deckName=pres.name;
      toastActs(up+', '+nun+' left out: '+names(d.unshown.map(
          function(it){return colTitleOf(it,true);})),
        [['Add '+(nun===1?'it':'them'),
        function(){
          if(!pres||pres.name!==deckName||!pres.col||pres.col.name!==name
             ||deckEl.hidden) return;
          var m2=colModel(name); if(!m2) return;
          var d2=stpBareFor(function(){return cpsDiff(pres,m2);});
          if(d2.unshown.length) cpsUpdate(m2,d2,{old:true});
        }]],9000);
      return;
    }
    /* short labels, the detail in the note under each: the form is two
       columns, and a long label pushed its control out of the box */
    var rows=[];
    if(d.fresh.length) rows.push({k:'add',type:'check',value:true,
      label:'Add '+d.fresh.length+' new slide'+(d.fresh.length===1?'':'s'),
      note:names(d.fresh.map(function(it){return colTitleOf(it,true);}))});
    if(d.gone.length) rows.push({k:'gone',type:'select',value:'mark',
      label:d.gone.length+' slide'+(d.gone.length===1?'':'s')
        +' removed from the collection',
      options:[['mark','Keep, marked'],['remove','Remove '
        +(d.gone.length===1?'it':'them')],['keep','Keep as is']],
      note:slideNames(d.gone)});
    if(ncl) rows.push({k:'mine',type:'select',value:'keep',
      label:ncl+' box'+(ncl===1?'':'es')+' changed on both sides',
      options:[['keep','Keep your words'],['take','Take the collection’s']],
      note:slideNames(d.clash.map(function(w){return w.si;})
        .filter(function(si,i,a){return a.indexOf(si)===i;}))});
    if(nun) rows.push({k:'old',type:'check',value:false,
      label:'Add '+nun+' not added last time',
      note:names(d.unshown.map(function(it){return colTitleOf(it,true);}))});
    if(!d.ordered) rows.push({k:'order',type:'check',value:same,
      label:'Use the collection’s order'});
    var mine=d.notes.filter(function(n){return n.kept||n.added;}).length;
    var nsh=d.shapes.length;
    /* one line; what is kept, and why a row is there, goes behind the
       title's "?" */
    var what=(d.changed?(d.changed+' slide'+(d.changed===1?' takes':'s take')
      +' the collection’s words. '):'')+'Your edits stay.';
    var help='Your positions, sizes, added text and animations stay'
      +(mine?', and your speaker notes':'')+'.'
      +(nsh?(' '+nsh+' slide'+(nsh===1?' gains or loses':'s gain or lose')
        +' a heading or words and is laid out again.'):'')
      +'\n\nChanged on both sides: edited on the slide and in the '
      +'collection. Left out before: left out or deleted earlier.';
    function go(v){cpsUpdate(model,d,v||{});}
    if(!rows.length){
      askYes({title:'Update from “'+name+'”',what:what,help:help,
        ok:'Update'},function(y){if(y===true) go({});});
      return;
    }
    askText({title:'Update from “'+name+'”',what:what,rows:rows,help:help,
      ok:'Update'},function(v){if(v&&typeof v==='object') go(v);});
  }
  function cpsUpdate(model,d,v){
    /* the slide on screen stays on screen when slides come in before it */
    var onSid=(pres.slides[cur]||{}).sid;
    var did=stpBareFor(function(){
      return cpsApply(pres,model,d,v,function(list){
        return cpsSlidesFor(list,false,null,model);});});
    var onAt=onSid?pres.slides.findIndex(function(s){
      return s&&s.sid===onSid;}):-1;
    if(onAt>=0) cur=onAt;
    if(cur>=pres.slides.length) cur=Math.max(0,pres.slides.length-1);
    normSections();
    markDirty();refresh();cpsChipSync();
    if(typeof cmtRefresh==='function') cmtRefresh();
    var bits=[];
    /* about eight words: counts, not sentences */
    if(did.text) bits.push(did.text+' box'+(did.text===1?'':'es'));
    if(did.shaped) bits.push(did.shaped+' laid out');
    if(did.notes) bits.push(did.notes+' notes');
    if(did.added) bits.push(did.added+' added');
    if(did.ridden) bits.push(did.ridden+' on their slides');
    if(did.removed) bits.push(did.removed+' removed');
    if(did.marked) bits.push(did.marked+' marked');
    if(did.ordered) bits.push('reordered');
    if(did.mine) bits.push(did.mine+' kept as yours');
    if(did.kept) bits.push(did.kept+' notes kept');
    toast('Updated from “'+model.name+'”'+(bits.length?(': '
      +bits.join(', ')):''),6000);
    return did;
  }
  /* the Home tab's Update menu: from the collection too */
  function cpsUpdMenu(menu){
    if(!pres||!pres.col||!pres.col.name||!menu) return;
    menuLine(menu);
    var b=document.createElement('button');
    b.className='dbtn vw-opt';
    b.innerHTML=bic('newcol')+' '+esc('Update from the collection “'
      +pres.col.name+'”');
    b.title='Get the collection’s latest figures and notes';
    b.addEventListener('click',function(){overlayHide(menu);cpsUpdateAsk();});
    menu.appendChild(b);
  }
  /* ---- Make as collection: a deck into a new, linked collection ---- */
  var CPS_KCLS={figure:'k-figure',diagnostic:'k-figure',dataset:'k-dataset',
    transform:'k-transform',metric:'k-metric',text:'k-print',note:'k-note',
    code:'k-code'};
  var CPS_BADGES={figure:'figure',dataset:'dataset',transform:'transform',
    diagnostic:'diagnostic',metric:'print',text:'print',note:'markdown',
    code:'code'};
  /* what a collected card says about itself, read without capturing it:
     the deck's kept copy is what the collection keeps (colItemFromCard
     takes the notebook's fresh copy, which is not what these slides show) */
  function cpsMetaOf(ref){
    var card=cardEl(ref),m={};
    if(card){
      var d=card.dataset;
      m.cls=[].filter.call(card.classList,function(c){
        return /^(k-|has-|ckmain-)/.test(c);}).join(' ');
      ['kind','role','note','noout','labelled','ck'].forEach(function(k){
        if(d[k]!=null&&d[k]!=='') m[k]=d[k];});
      var bd=card.querySelector('.cardhead .badge');
      if(bd) m.badge=bd.textContent.trim();
      return m;
    }
    var e=embFor(ref)||{},it=resolveRef(ref)||{};
    var kind=e.kind||it.kind||'figure';
    m.cls=CPS_KCLS[kind]||'k-code';m.kind=kind;
    m.role=kind==='note'?'markdown':(kind==='figure'||kind==='diagnostic')
      ?'plot':kind==='code'?'code':'output';
    m.note=kind==='note'?'1':'0';
    m.badge=CPS_BADGES[kind]||kind;
    return m;
  }
  /* a text box's words as Markdown: a Markdown box as it is, a list's
     lines as a list */
  function cpsBoxMd(a){
    var t=String(a.text||'').replace(/^\s+|\s+$/g,'');
    if(a.md) return t;
    if(a.list==='bullet'||a.list==='number'||a.list==='num')
      return t.split('\n').filter(function(l){return l.trim();})
        .map(function(l,i){
          return (a.list==='bullet'?'- ':((i+1)+'. '))+l.trim();}).join('\n');
    return t;
  }
  /* A slide's shape, or a text box with a fill, as the collection's text
     box or shape: colours as drawn, animations by the deck's own names.
     Returns null for anything else (a box of words with no fill is a
     note). */
  function cpsFurnFrom(a){
    if(!a||a.hide) return null;
    var it;
    if(a.k==='rect'&&!/^ic-/.test(a.shape||'')){
      /* a collection has the older shapes; a newer one becomes the older
         one it is like, where there is one */
      it={k:'shape',shape:colShapeIds().indexOf(a.shape)>=0?a.shape
        :(Object.keys(SHP_OLD).filter(function(o){
          return SHP_OLD[o]===a.shape;})[0]||'rect')};
      var lc=colHex(tokVal(a.color||''))||colHex(defaultLine(a));
      if(lc) it.color=lc;
      if(a.fill){var fc=colHex(tokVal(a.fillc||'')); if(fc) it.fillc=fc;}
    } else if(a.k==='text'){
      var bg=colHex(tokVal(a.bgc||''));
      if(!bg) return null;
      it={k:'text',md:cpsBoxMd(a),bgc:bg};
      var tc=colHex(tokVal(a.color||'')); if(tc) it.color=tc;
    } else return null;
    var t=a.anim&&a.anim.type;
    if(colAnimFxs().indexOf(t)>=0) it.anim=t;
    if(colMotionIds().indexOf(a.motion)>=0) it.motion=a.motion;
    if(animOut(a)!=null) it.out=1;
    return it;
  }
  /* the page's height over its width (its preset's), 9/16 by default */
  function cpsPageAr(deck){
    var ps=typeof PAGE_PRESETS!=='undefined'?PAGE_PRESETS:[],pg=null;
    ps.forEach(function(p){if(p.id===deck.page) pg=p;});
    pg=pg||ps[0];
    return pg&&pg.mm&&pg.mm[0]?pg.mm[1]/pg.mm[0]:9/16;
  }
  function cpsPlainTitle(a){
    var t=String(a.text||'');
    if(a.md) t=t.split('\n').map(function(l){
      return l.replace(/^\s*(?:#{1,6}|[-*>]|\d+[.)])\s*/,'').trim();})
      .filter(Boolean)[0]||'';
    return t.replace(/\s+/g,' ').trim();
  }
  /* A slide's picture or chart as a collection's picture: {src, ar}, its
     bytes and its height over its width, or null. A chart is drawn as the
     slide draws it, on the slide's own page colour, so its words read
     wherever it is shown. */
  function cpsPicFrom(a,s,deck,seen){
    var src='',ar=0;
    try{
      if(a.k==='image'){
        src=(seen&&seen.get(a))||String(picSrc(a,s)||'');
        ar=(+a.h||0)/(+a.w||1)*cpsPageAr(deck);
      } else if(a.k==='chart'){
        var svg=chartSvg(chsStart(a),s);
        var vb=String(svg.getAttribute('viewBox')||'').split(/\s+/),
          W=+vb[2]||400,H=+vb[3]||300,NS=svg.namespaceURI;
        svg.setAttribute('xmlns',NS);
        /* drawn 960 wide where nothing else sizes it, as a slide would be */
        svg.setAttribute('width',960);
        svg.setAttribute('height',Math.round(960*H/W));
        svg.setAttribute('font-family','system-ui,"Segoe UI",Arial,sans-serif');
        var bg=document.createElementNS(NS,'rect');
        bg.setAttribute('x',+vb[0]||0);bg.setAttribute('y',+vb[1]||0);
        bg.setAttribute('width',W);bg.setAttribute('height',H);
        bg.setAttribute('fill',pageBgOf(s)||'#ffffff');
        svg.insertBefore(bg,svg.firstChild);
        src=mmdUriOf(new XMLSerializer().serializeToString(svg));
        ar=H/W;
      }
    }catch(e){return null;}
    if(src.lastIndexOf('data:image/',0)!==0) return null;
    return {src:src,ar:ar>0&&isFinite(ar)?ar:0};
  }
  /* A collection's picture has no crop, flips or corrections of its own, so
     a picture with any is drawn as its slide shows it first. A promise of a
     Map from the picture to that drawing. */
  function cpsPicsShown(deck){
    var got=new Map(),jobs=[];
    (deck.slides||[]).forEach(function(s){
      (s.annots||[]).forEach(function(a){
        if(!a||a.k!=='image'||a.hide||a.dec) return;
        jobs.push(picAsShown(a,s).then(function(u){if(u) got.set(a,u);},
          function(){}));
      });});
    return Promise.all(jobs).then(function(){return got;});
  }
  /* the slide's boxes in reading order: its authored order, else top to
     bottom and left to right */
  function cpsReading(s){
    var rord=Array.isArray(s.rord)?s.rord:[];
    return (s.annots||[]).map(function(a,ai){return {a:a,ai:ai};})
      .filter(function(x){
        var a=x.a;
        if(!a||a.hide) return false;
        if(a.k==='cell') return !!a.ref;
        /* a picture (not one marked as decoration) and a chart */
        if(a.k==='image') return !a.dec&&!!a.src;
        if(a.k==='chart') return true;
        if(a.k==='text') return !a.ph&&!a.bib&&!!String(a.text||'').trim();
        /* a shape (an icon is not one of the editor's shapes) */
        if(a.k==='rect') return !/^ic-/.test(a.shape||'');
        return false;
      }).sort(function(p,q){
        var ip=p.a.oid?rord.indexOf(p.a.oid):-1,
          iq=q.a.oid?rord.indexOf(q.a.oid):-1;
        if(ip>=0&&iq>=0) return ip-iq;
        if(ip>=0) return -1;
        if(iq>=0) return 1;
        return ((+p.a.y||0)-(+q.a.y||0))||((+p.a.x||0)-(+q.a.x||0));
      });
  }
  /* the items a deck becomes, and the links back: pure over the deck,
     bar what a card or its kept copy says about itself (meta). A link is
     {si, ai, id, cr} for a box, {si, id, slide:1} for the slide itself
     (its first box) and {si, id, notes:1} for its speaker notes. `seen`:
     the pictures drawn as they are shown (cpsPicsShown). */
  function cpsFromDeck(deck,meta,seen){
    var items=[],links=[],now=Date.now(),
      kept=liveNames(deck,deck.slides)||{};
    (deck.slides||[]).forEach(function(s,si){
      var boxes=cpsReading(s),first=null;
      if(!boxes.length) return;
      var tbox=null;
      boxes.forEach(function(x){
        if(tbox||x.a.k!=='text') return;
        if(/^(title|h1|h2)$/.test(x.a.style||'')) tbox=x;
      });
      if(!tbox&&boxes[0].a.k==='text'&&(+boxes[0].a.y||0)<16
         &&boxes.length>1) tbox=boxes[0];
      var title=tbox?cpsPlainTitle(tbox.a):'';
      /* a figure takes the slide's title: a notebook's, a picture, a chart */
      var hasCell=boxes.some(function(x){
        return /^(cell|image|chart)$/.test(x.a.k);});
      var titleTaken=false;
      /* a slide's shapes and filled text boxes come back as text boxes and
         shapes, after the rest of the slide (cpsFurnFrom) */
      var furn=[],made={};
      boxes.forEach(function(x){
        if(x===tbox) return;
        var a=x.a,it;
        var fu=cpsFurnFrom(a);
        if(fu){furn.push({x:x,it:fu});return;}
        if(a.k==='image'||a.k==='chart'){
          /* a picture or a chart is a picture of the collection's own */
          var pc=cpsPicFrom(a,s,deck,seen); if(!pc) return;
          it={id:colId(),k:'pic',src:pc.src,at:now};
          if(pc.ar) it.ar=Math.round(Math.max(0.05,Math.min(20,pc.ar))*1e4)/1e4;
          if(!titleTaken&&title){
            it.title=title;titleTaken=true;
            links.push({si:si,ai:tbox.ai,id:it.id,cr:'title'});
          } else if(a.alt) it.title=String(a.alt).slice(0,200);
          links.push({si:si,ai:x.ai,id:it.id,cr:'pic'});
        } else if(a.k==='cell'){
          var ref=kept[a.ref]||normRef(a.ref)||a.ref;
          var e=embFor(ref)||{},ri=resolveRef(ref)||{};
          it={id:colId(),k:'cell',ref:ref,src:splitRef(ref)[0]||'',
            title:String(e.title||ri.title||''),meta:meta(ref),at:now};
          if(!titleTaken&&title){
            it.title=title;titleTaken=true;
            links.push({si:si,ai:tbox.ai,id:it.id,cr:'title'});
          }
          links.push({si:si,ai:x.ai,id:it.id,cr:'cell'});
        } else {
          var body=cpsBoxMd(a);
          it={id:colId(),k:'note',md:body,at:now};
          if(!titleTaken&&title&&!hasCell){
            /* the slide's title is the note's heading, its words the rest */
            it.md='# '+title+'\n\n'+body;titleTaken=true;
            links.push({si:si,ai:tbox.ai,id:it.id,cr:'title'});
            links.push({si:si,ai:x.ai,id:it.id,cr:'text'});
          } else
            /* a box of words is the whole note, a heading of its own and
               all: Update gives it the note as it stands */
            links.push({si:si,ai:x.ai,id:it.id,cr:'note'});
        }
        if(!first) first=it;
        items.push(it);
        made[x.ai]=it;
      });
      /* each rides the figure it lies on most, where it lies on it -- or
         stands on its own after the slide's other boxes */
      furn.forEach(function(f){
        var a=f.x.a,it=f.it,best=null,ba=0;
        it.id=colId();it.at=now;
        boxes.forEach(function(y){
          var c=y.a;
          if(!/^(cell|image|chart)$/.test(c.k)||!made[y.ai]) return;
          var ix=Math.min(+a.x+(+a.w||0),+c.x+(+c.w||0))-Math.max(+a.x,+c.x);
          var iy=Math.min(+a.y+(+a.h||4),+c.y+(+c.h||0))-Math.max(+a.y,+c.y);
          if(ix>0&&iy>0&&ix*iy>ba){ba=ix*iy;best=y;}
        });
        if(best){
          var c=best.a,host=made[best.ai];
          var bh=COL_W*(+c.h/(+c.w||1))*cpsPageAr(deck);
          var fw=+c.w||1,fh=+c.h||1;
          it.box={x:0,y:0,w:Math.max(colBoxMin(it.k)[0],
            Math.round((+a.w||20)/fw*COL_W))};
          if(it.k==='shape') it.box.h=Math.max(colBoxMin('shape')[1],
            Math.round((+a.h||10)/fh*bh));
          /* (a picture has no head: what it shows starts at its top) */
          it.on={id:host.id,x:Math.round((+a.x-+c.x)/fw*COL_W),
            y:(host.k==='pic'?0:COL_BODY_TOP)+Math.round((+a.y-+c.y)/fh*bh)};
          var at=items.indexOf(host)+1;
          while(at<items.length&&items[at].on&&items[at].on.id===host.id) at++;
          items.splice(at,0,it);
        } else items.push(it);
        links.push({si:si,ai:f.x.ai,id:it.id,cr:it.k==='text'?'tbox':'shape'});
        if(!first) first=it;
      });
      if(title&&!titleTaken){
        /* a slide that is only its title is a heading of its own */
        var h={id:colId(),k:'note',md:'# '+title,at:now};
        links.push({si:si,ai:tbox.ai,id:h.id,cr:'title'});
        items.push(h);first=first||h;
      }
      if(!first) return;
      links.push({si:si,id:first.id,slide:1});
      /* its speaker notes, linked under the slide's first box */
      var sn=String(s.notes||'').trim();
      /* (a text box or shape has nothing linked under it) */
      if(sn&&!colIsFurn(first)){
        first.under=[{id:colId(),k:'note',md:sn,at:now}];
        links.push({si:si,id:first.id,notes:1});
      } else if(sn&&first.k==='pic'){
        /* a picture's are its own speaker notes, as the canvas plays */
        first.say=sn.slice(0,4000);
        links.push({si:si,id:first.id,notes:1});
      }
    });
    return {items:items,links:links};
  }
  function cpsToCollection(){
    if(!pres||isColPres(pres)||isViewPres(pres)) return;
    /* copies off for a live presentation (66-live.js) */
    if(typeof liveNoCopy==='function'&&liveNoCopy()) return;
    flushTextEdits();
    var deck=pres;
    cpsPicsShown(deck).then(function(seen){
      if(pres===deck) cpsCollectionAsk(cpsFromDeck(deck,cpsMetaOf,seen));
    });
  }
  function cpsCollectionAsk(built){
    if(!built.items.length){
      toast('Nothing on these slides to collect',5000);
      return;
    }
    var was=pres.col&&pres.col.name;
    var base=pres.name+' — collection',nm=base,k=1;
    while(presFacts(nm)){k++;nm=base+' '+k;}
    function ask(){
      askText({title:'Make a collection of the figures',
        what:built.items.length+' box'+(built.items.length===1?'':'es')
          +(typeof isStarboard==='function'&&isStarboard(pres)
            ?', linked to this board.'
            :', in slide order, linked to these slides.'),
        help:'Figures become collected cells, pictures and charts become '
          +'pictures, and words become notes.',
        value:nm,ok:'Make collection'},function(v){
        v=String(v==null?'':v).trim();
        if(!v) return;
        if(presFacts(v)){
          toast('“'+v+'” is taken. Pick another name',5000);
          return;
        }
        cpsToCollectionAs(v,built);
      });
    }
    if(was&&isColPres(presentationByName(was)))
      askYes({title:'Linked to “'+was+'”',
        what:'Link these slides to a new collection instead? “'+was
          +'” stays as it is.',
        ok:'Make a new collection',cancel:'Keep the link'},function(y){
        if(y===true) ask();});
    else ask();
  }
  /* a deck linked to the collection made from it (pure): what each box
     last took is what Update would give it now, so nothing is written
     until the collection changes */
  function cpsLinkDeck(deck,model,links){
    cpsUnlink(deck);
    var byId=cpsById(model);
    links.forEach(function(l){
      var s=deck.slides[l.si],it=byId[l.id]; if(!s||!it||s.lk) return;
      if(l.slide){s.ci=l.id;return;}
      if(l.notes){s.cs=cpsHash(cpsUnderNotes(it));return;}
      var a=s.annots[l.ai]; if(!a) return;
      cpsTie(a,l.id);a.cr=l.cr;
      var w=cpsWant(it,l.cr);
      /* what it shows now is what it was given (ct); where it sits is
         yours, laid out by you, so it has no made place (cg) to go back
         to when its box changes shape */
      if(w!=null){a.cs=cpsHash(w);cpsCtSet(a);}
    });
    (deck.slides||[]).forEach(function(s){
      if(s.ci&&!s.lk) s.cp=cpsPartsOf(s,s.ci);});
    deck.col={name:model.name,under:'notes',sig:cpsColSig(model),
      known:cpsKnownIds(model,'notes')};
    return deck;
  }
  function cpsToCollectionAs(v,built){
    var model={name:v,kind:'collection',slides:[],items:built.items};
    /* a frame with no kept copy yet gets one now, from its notebook, so
       the collection opens without it -- as the deck's own frames do */
    (pres.slides||[]).forEach(function(s){
      (s.annots||[]).forEach(function(a){
        if(a&&a.k==='cell'&&a.ref) embedIfAbsent(a);});
    });
    draftSet(v,JSON.stringify(model));
    deckMetaSet(v,{edited:Date.now(),slides:0});
    /* ...into the project file too, not only this browser. Otherwise the
       deck's link is saved and the collection is not, and another browser
       reports that its collection is gone. */
    cpsColKept(v);
    /* ...and these slides link to it: one step, which Ctrl+Z takes back
       -- and with it the collection, while nothing has been put in it
       (cpsHistAfter); Ctrl+Y makes it again */
    cpsMadeCols[v]={deck:pres.name,json:JSON.stringify(model),
      items:JSON.stringify(model.items)};
    cpsLinkDeck(pres,model,built.links);
    markDirty();refresh();cpsChipSync();cpsToolsSyncOpen();
    var depth=undoStack.length,deckName=pres.name;
    toastActs('“'+v+'”: '+built.items.length+' box'
      +(built.items.length===1?'':'es')+', linked to these slides',
      [['Open it',function(){cpsShowCol(v);}],['Undo',function(){
        if(pres&&pres.name===deckName&&pres.col&&pres.col.name===v
           &&undoStack.length===depth&&!deckEl.hidden){undo();return;}
        deletePresByName(v);
      }]],9000);
    return model;
  }
  /* ---- A collection edited outside its own tab reaches the project file
     ----
     A collection is saved like any deck while it is the one open (pres).
     When it is shown with a deck in hand (Back to the collection),
     collected into from a notebook while a deck is open, or made by Make
     as collection, it would be written to this browser's drafts only,
     and the project file (the save of record in the app) would never
     hear of it while the readout said "saved to project". Such a
     collection is therefore owed to the file: written on its own a moment
     after the edit, carried by every save of the deck on screen
     meanwhile (mergedPresentations), and counted by the readout, the
     close guard and leaving the page until it lands.
     The write is lean and the copies follow at idle. A write carrying the
     collection's kept copies (every box cloned and serialised) is a
     request megabytes long and a long task. So the write is the file's
     list as this window has it, with the collection as it is now and no
     copies (the server keeps the ones it holds), and only at idle. The
     copies the file may lack go twenty seconds after the last such
     write, at idle, as a deck's own do (60-saving scheduleAutosave),
     and not at all when a save of the deck on screen has sent them
     meanwhile (embNeedsSend).
     A deck is owed the same way. A deck whose home is the project file
     is owed here too when it is left (cpsLeaving, from 60-saving
     deckLeaving), since its autosave countdown may still be running when
     the next deck opens and would then fire for the wrong deck. Everything
     below applies to it as well: written lean at idle from its draft,
     carried by every save meanwhile, counted by the readout and the
     guards. */
  var cpsColOwed={},cpsColTouched={},cpsColT=null,cpsColBusy=null;
  /* written lean, its copies still to go: name -> 1 */
  var cpsColCopies={},cpsColCopiesT=null;
  function cpsColStored(name){
    var raw=draftGet(name),m=null; if(raw==null) return null;
    try{m=JSON.parse(raw);}catch(e){return null;}
    /* a collection, or a deck */
    return (isColPres(m)||(!!m&&Array.isArray(m.slides)))?m:null;
  }
  function cpsColItemsSig(m){
    try{return JSON.stringify(normPres(deep(m)).items||[]);}
    catch(e){return '';}
  }
  /* the file holds this collection as its browser copy holds it: owed no
     more, and the copy goes, as a saved deck's does (projectSaved) -- a
     copy left behind read "unsaved" every time the collection opened */
  function cpsColPaid(n){
    delete cpsColOwed[n];
    /* a row that said "not yet in the project" */
    if(typeof homesRedraw==='function') homesRedraw();
    if(!(pres&&pres.name===n)) draftDel(n);
    /* the one open, unedited: the file holds it as it is, so it is saved
       -- a copy left behind read "unsaved" the next time it opened */
    else if(!deckEdited()){
      cancelDraftWrite();draftDel(n);source='saved';status();}
  }
  function cpsColKept(name){
    if(!name||APP.mode!=='app') return;
    cpsColOwed[name]=1;cpsColTouched[name]=1;
    cpsColSoon(1500);
    if(typeof status==='function') status();
  }
  function cpsColSoon(ms){
    clearTimeout(cpsColT);cpsColT=null;
    /* autosave off: the next Save carries it, as it would the deck */
    if(typeof autosaveOn!=='undefined'&&!autosaveOn) return;
    cpsColT=setTimeout(function(){cpsColIdle(function(){cpsColWrite();});},
      ms||1500);
  }
  /* when the page has a moment (two seconds on at most): never inside a
     switch's own frames */
  function cpsColIdle(fn){
    if(typeof requestIdleCallback==='function')
      requestIdleCallback(fn,{timeout:2000});
    else setTimeout(fn,0);
  }
  function cpsColCopiesSoon(){
    clearTimeout(cpsColCopiesT);
    cpsColCopiesT=setTimeout(function(){
      cpsColCopiesT=null;cpsColIdle(function(){cpsColWrite(true);});
    },20000);
  }
  /* A collection or deck left with edits not yet in the file. The switch
     away from it (loadPresentation) must not strand them in the drafts,
     whether it was edited while open or owed when it was opened (made a
     moment before, its own write not yet out: that write skipped it
     while it was open, and nothing wrote it after). A deck counts when
     the project file is where it saves; one kept in a file is 60-saving's
     fileOwed, one kept here is its draft. */
  function cpsLeaving(){
    if(APP.mode!=='app'||!pres||!pres.name) return;
    if(!isColPres(pres)&&saveTarget!=='project') return;
    if(!cpsColOwed[pres.name]
       &&(source!=='draft'||!editedDecks[pres.name])) return;
    cpsColOwed[pres.name]=1;cpsColTouched[pres.name]=1;
    cpsColSoon(1500);
  }
  function cpsColOwedName(){
    if(APP.mode!=='app') return '';
    var n=Object.keys(cpsColOwed).filter(function(x){
      return !(pres&&pres.name===x);});
    return n[0]||'';
  }
  /* `copies`: the write that carries the kept copies the lean one left
     out, for the collections written lean since (cpsColCopies) */
  function cpsColWrite(copies){
    if(!copies) cpsColT=null;
    var names=Object.keys(copies?cpsColCopies:cpsColOwed);
    if(!names.length||APP.mode!=='app') return Promise.resolve(true);
    /* one write at a time: after any save already out */
    var out=cpsColBusy||projSaving;
    if(out) return out.then(function(){},function(){})
      .then(function(){return cpsColWrite(copies);});
    var sent={},owe={},list=projectPres.slice();
    names.forEach(function(n){
      /* the open one is written by its own autosave once an edit has
         armed it. If it was opened before its own write went out and not
         edited, nothing else would write it, so it is written from its
         browser copy, which is what is open. A deck gone back to while
         owed has its autosave armed again (deckArriving), so the same
         rule holds for it. */
      if(pres&&pres.name===n&&deckEdited()){
        if(copies) delete cpsColCopies[n];
        return;
      }
      var m=cpsColStored(n),i=-1;
      list.forEach(function(p,k){if(p&&p.name===n) i=k;});
      /* the copies of one the file already holds as it is: from the
         file's own (lean) copy, which the lean write left in the list */
      if(!m&&copies&&i>=0) m=list[i];
      if(!m){   /* deleted, or saved as itself */
        delete cpsColOwed[n];delete cpsColCopies[n];return;}
      var lean=normPres(m);
      /* copies a save of the deck on screen has sent meanwhile are not
         sent again */
      var need=embNeedsSend(lean);
      if(copies&&!need){delete cpsColCopies[n];return;}
      if(need) owe[n]=1;
      sent[n]=JSON.stringify(lean);
      if(i>=0) list[i]=lean; else list.push(lean);
    });
    if(!Object.keys(sent).length){
      if(typeof status==='function') status();
      return Promise.resolve(true);
    }
    /* what the file holds as this window knows it, with these as they are
       now: a later rename or delete (saveProject) writes from this */
    projectPres=list;
    var whole=[],body=list;
    if(copies){
      body=list.map(function(p){
        if(sent[p.name]==null) return p;
        var c=shallowDeck(p);whole.push(c);return c;});
      embedAssets(whole,{project:1});
      if(!embLoaded) whole=[];
    }
    var gen=deckGen;
    function landed(){
      whole.forEach(function(p){embNoteHeld(p,gen);});
      Object.keys(sent).forEach(function(n){
        var m=cpsColStored(n);
        /* the copies are the file's now (when they could be had) */
        if(copies){if(whole.length) delete cpsColCopies[n];}
        else if(owe[n]) cpsColCopies[n]=1;
        /* edited again while the write was out: still owed */
        if(m&&JSON.stringify(normPres(m))!==sent[n]) return;
        cpsColPaid(n);
      });
      if(!copies&&Object.keys(cpsColCopies).length) cpsColCopiesSoon();
      return true;
    }
    cpsColBusy=APP.api('/api/save',{presentations:body,rev:projectRev})
      .then(function(j){
        if(j&&typeof j.rev==='number') projectRev=j.rev;
        return landed();
      }).catch(function(e){
        /* another window wrote first: their list, with these in it */
        if(!(e&&e.status===409&&e.data
             &&Array.isArray(e.data.presentations))) throw e;
        var own=body.filter(function(p){return sent[p.name]!=null;});
        var also=own.map(function(p){
          return projClash(e.data,p.name,projectRev,p);}).filter(Boolean);
        var merged=e.data.presentations.filter(function(p){
          return !p||sent[p.name]==null;});
        also.forEach(function(p){projKeep(merged,p);});
        merged=merged.concat(own);
        /* what this window writes from now on (saveProject says why) */
        projMeet(e.data,merged,projectRev,sent);
        projectRev=e.data.rev;
        return APP.api('/api/save',{presentations:merged,rev:projectRev})
          .then(function(j2){
            if(j2&&typeof j2.rev==='number') projectRev=j2.rev;
            return landed();
          });
      }).catch(function(){return false;})
      .then(function(ok){
        cpsColBusy=null;
        /* still owed (a failed write, or an edit meanwhile): again */
        if(Object.keys(cpsColOwed).length) cpsColSoon(ok?1500:15000);
        /* copies not sent (a failed write, or the project's own not yet
           come for embedAssets to send them from): again */
        if(copies&&Object.keys(cpsColCopies).length) cpsColCopiesSoon();
        if(typeof status==='function') status();
        return ok;
      });
    /* One write at a time, both ways: the deck's autosave, asked while
       this write is out, waits for it as it waits for its own
       (saveToProject's projSaving). Two writes carrying the same
       revision would be this window colliding with itself, giving a 409
       and a merge each time. */
    var mine=cpsColBusy;
    if(!projSaving){
      projSaving=mine;
      mine.then(function(){if(projSaving===mine) projSaving=null;});
    }
    return cpsColBusy;
  }
  /* every save of the deck on screen carries them too: the drafts are
     where the latest of each is (60-saving mergedPresentations) */
  function cpsColsInto(list){
    Object.keys(cpsColTouched).forEach(function(n){
      if(pres&&pres.name===n) return;
      var m=cpsColStored(n); if(!m) return;
      var lean=normPres(m),i=-1;
      list.forEach(function(p,k){if(p&&p.name===n) i=k;});
      if(i>=0) list[i]=lean; else list.push(lean);
    });
    return list;
  }
  /* ...and a save that landed with one as it is now has paid it */
  function cpsColsSaved(list){
    Object.keys(cpsColOwed).forEach(function(n){
      var m=cpsColStored(n),p=null;
      /* no browser copy: deleted, or -- the one open -- saved exactly as
         it is by this very save (projectSaved dropped its copy) */
      if(!m){delete cpsColOwed[n];return;}
      (list||[]).forEach(function(x){if(x&&x.name===n) p=x;});
      if(!p) return;
      /* a collection by its items; a deck whole, as cpsColsInto sent it */
      if(isColPres(m)?JSON.stringify(p.items||[])!==cpsColItemsSig(m)
         :JSON.stringify(p)!==cpsDeckSig(m)) return;
      /* The list gets it before the draft goes. A save that came back
         after the deck on screen changed keeps the old list
         (projectSaved), and paying from it would drop the browser copy of
         a change the list did not hold, so the screen and the next write
         would go back to the old state. */
      var i=-1;
      projectPres.forEach(function(x,k){if(x&&x.name===n) i=k;});
      if(i>=0) projectPres[i]=p; else projectPres.push(p);
      cpsColPaid(n);
    });
  }
  /* a deck's draft as cpsColsInto puts it in a save */
  function cpsDeckSig(m){
    try{return JSON.stringify(normPres(deep(m)));}catch(e){return '';}
  }
  /* ---- The link through rename, delete and undo ----
     A rename carries every linked deck's link to the new name, and a
     delete unlinks them, but the decks' earlier undo steps still hold the
     old link, so Ctrl+Z would write it back (a renamed collection would
     read "its collection is gone", a deleted one would be linked again).
     So the renames and deletes of this session are recorded, and every
     undo or redo passes the link it restores through them (cpsHistFix,
     from histRestore). */
  var cpsRenames={},cpsGoneCols={},cpsMadeCols={},cpsMadeDecks={};
  function cpsColNow(n){
    for(var k=0;k<32&&cpsRenames[n]!=null;k++) n=cpsRenames[n];
    return n;
  }
  function cpsHistFix(){
    var c=pres&&pres.col; if(!c||!c.name) return;
    c.name=cpsColNow(c.name);
    /* undone back to before a Make as collection whose collection the
       redo is about to need: cpsHistAfter makes it again, so it is not
       "gone" here */
    var made=cpsMadeCols[c.name];
    if(made&&made.deck===pres.name) return;
    if(cpsGoneCols[c.name]&&!isColPres(presentationByName(c.name)))
      cpsUnlink(pres);
  }
  /* after an undo or redo: a collection Make as collection made from this
     deck follows the link -- taken back with it while still as it was
     made, made again when a redo links it once more */
  function cpsHistAfter(){
    if(!pres) return;
    /* the link the step put back may be another collection's, or none */
    cpsToolsSyncOpen();
    Object.keys(cpsMadeCols).forEach(function(n){
      var e=cpsMadeCols[n]; if(e.deck!==pres.name) return;
      var linked=!!(pres.col&&pres.col.name===n);
      var here=presentationByName(n),has=isColPres(here);
      if(linked&&!has){
        draftSet(n,e.json);
        deckMetaSet(n,{edited:Date.now(),slides:0});
        delete cpsGoneCols[n];
        cpsColKept(n);
        cpsChipSync();
        toast('“'+n+'” is back, linked to these slides',4000);
      } else if(!linked&&has&&cpsColItemsSig(here)===cpsColItemsSig(
                 JSON.parse(e.json))
                &&!cpsDecksOf(n).filter(function(x){
                  return x!==pres.name;}).length){
        cpsDeleteSay(n,'Undone. “'+n+'” is deleted too');
        deletePresByName(n);
      }
    });
  }
  /* Make slides is a step Ctrl+Z takes back. The new deck starts
     with no history of its own, so without this its first Ctrl+Z would
     have nothing to undo. Ctrl+Z on a deck made from a collection this
     session, while it is still as it was made, goes back to the
     collection and deletes the deck. "Make it again" brings it back. */
  /* the deck as it is, less the names a render or a save mints (oid,
     sid), which are not edits */
  function cpsMadeSig(){
    try{return JSON.stringify(JSON.parse(histState()),function(k,v){
      return (k==='oid'||k==='sid')?undefined:v;});}
    catch(e){return '';}
  }
  function cpsCanUnmake(){
    return !!(pres&&cpsMadeDecks[pres.name]&&!undoStack.length);
  }
  function cpsUnmake(){
    if(!pres||deckEl.hidden) return false;
    var e=cpsMadeDecks[pres.name];
    if(!e||undoStack.length) return false;
    /* only the deck as it was made: one edited and then reopened (its
       history gone) is yours, and a Ctrl+Z does not delete it */
    if(cpsMadeSig()!==e.sig){
      delete cpsMadeDecks[pres.name];updateUndoBtns();return false;}
    cpsUndoMake(pres.name);
    return true;
  }
  function cpsUndoMake(made){
    var e=cpsMadeDecks[made]; if(!e) return;
    delete cpsMadeDecks[made];
    var name=e.col;
    /* the collection first, made the current one, so the delete has no
       reason to open some other deck in this one's place */
    if(isColPres(presentationByName(name))) openCollection(name);
    if(pres&&pres.name===made){updateUndoBtns();return;}
    cpsDeleteSay(made,'');
    deletePresByName(made);
    cpsToolsSyncFor(name);
    colToast('Undone. “'+made+'” is deleted',[['Make again',
      function(){cpsOpenMade(name,JSON.parse(e.json));}]]);
  }
  /* what the delete's own toast says instead, for an undo that takes a
     deck or a collection back ('' for nothing): asked once, by name
     (deletePresByName, 60-saving-and-export.js) */
  var cpsDelSay={};
  function cpsDeleteSay(nm,said){cpsDelSay[nm]=String(said||'');}
  function cpsDeleteSaid(nm){
    if(!Object.prototype.hasOwnProperty.call(cpsDelSay,nm)) return null;
    var s=cpsDelSay[nm];delete cpsDelSay[nm];return s;
  }
  /* ---- the link follows a rename, and outlives a delete -------------- */
  /* a closed deck takes the change in the copy that is its home
     (closedDeckEdit, 10-decks.js). A draft written here for a deck the
     project holds would read "unsaved, saving..." for good. The rename's
     and the delete's own project write carries the change. */
  function cpsEachLinked(name,fn){
    cpsDecksOf(name).forEach(function(n){
      if(pres&&pres.name===n){fn(pres,true);return;}
      closedDeckEdit(n,function(d){
        var was=JSON.stringify(d.col||null);
        fn(d,false);
        return JSON.stringify(d.col||null)!==was;
      });
    });
  }
  function cpsRenamed(old,nm){
    if(!old||!nm) return;
    /* what this session knows by the old name, by the new one now */
    Object.keys(cpsRenames).forEach(function(k){
      if(cpsRenames[k]===old) cpsRenames[k]=nm;});
    cpsRenames[old]=nm;delete cpsRenames[nm];delete cpsGoneCols[nm];
    [cpsColOwed,cpsColTouched,cpsMadeCols,cpsColCopies].forEach(function(m){
      if(m[old]!=null){m[nm]=m[old];delete m[old];}});
    if(cpsColOwed[nm]) cpsColSoon(1500);
    Object.keys(cpsMadeDecks).forEach(function(k){
      if(cpsMadeDecks[k].col===old) cpsMadeDecks[k].col=nm;});
    Object.keys(cpsMadeCols).forEach(function(k){
      if(cpsMadeCols[k].deck===old) cpsMadeCols[k].deck=nm;});
    if(cpsMadeDecks[old]){cpsMadeDecks[nm]=cpsMadeDecks[old];
      delete cpsMadeDecks[old];}
    var hit=false;
    cpsEachLinked(old,function(d,isPres){
      if(d.col&&d.col.name===old){d.col.name=nm;hit=true;}
      if(isPres) markDirty(true);
    });
    if(hit) cpsChipSync();
  }
  /* a collection going: every deck made from it keeps its slides,
     unlinked. Returns what the delete's toast adds, or '' */
  function cpsDeleted(nm){
    var f=presFacts(nm);
    delete cpsMadeDecks[nm];
    /* nothing is owed to the file for one that is going, whether a
       collection or a deck */
    delete cpsColOwed[nm];delete cpsColTouched[nm];delete cpsColCopies[nm];
    /* a deck made from a collection going: that collection's Open as
       slides is asked again once it has gone */
    if(f&&f.kind!=='collection'&&f.col)
      setTimeout(function(){cpsToolsSyncFor(f.col);},0);
    if(!f||f.kind!=='collection') return '';
    cpsGoneCols[nm]=1;
    var n=[];
    cpsEachLinked(nm,function(d,isPres){
      cpsUnlink(d);
      if(n.indexOf(d.name)<0) n.push(d.name);
      if(isPres) markDirty(true);
    });
    if(!n.length) return '';
    cpsChipSync();
    return n.length===1
      ?('. “'+n[0]+'” keeps its slides and is no longer linked to a '
        +'collection')
      :('. '+n.length+' presentations keep their slides and are no longer '
        +'linked to a collection');
  }
  /* ---- the doors ------------------------------------------------------ */
  function cpsBoot(){
    var b=$('#where-col');
    if(b) b.addEventListener('click',function(){
      if(b.classList.contains('gone')) cpsGoneAsk(pres.col&&pres.col.name);
      else cpsBack();
    });
    menuAction('#mi-tocol',cpsToCollection);
    menuAction('#mi-colupd',cpsUpdateAsk);
    /* the browser drives (tests) */
    window.SemColSlides={make:cpsMake,update:cpsUpdateAsk,back:cpsBack,
      open:cpsOpenSlides,toCollection:cpsToCollection,decksOf:cpsDecksOf,
      /* what the deck in hand and a collection hold, copied */
      deck:function(){return pres?deep(pres):null;},
      model:function(nm){var m=colModel(nm);return m?deep(m):null;},
      /* the head's tool row: its fits so far, and the widths it keeps */
      rowFit:function(){
        var A=window.SemApp||{},sh=A.shells&&A.shells[A.active];
        var row=sh&&sh.el&&sh.el.querySelector('.col-tools');
        return {stats:deep(ctStats),m:row&&row._ctM?deep(row._ctM):null};}};
  }
