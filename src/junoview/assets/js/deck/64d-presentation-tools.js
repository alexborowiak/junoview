/* 64d-presentation-tools.js: a collection's presentation tools: text
   boxes in colours, the editor's shapes, the deck's animations on a box,
   and the notebook's sections for the Filters. Part of the deck editor's
   single IIFE (see 00-page.js); it does not parse on its own. */
  /* ---- Presentation tools in a collection ----
     A text box or a shape is a box like any other: an item in the reading
     order, kept clear of the other boxes, playing in with the rest, and a
     coloured card in the feed. All the editor's shapes are available
     (SHAPE_LIST, with its gallery's names and drawing). Make as
     presentation puts a text box or shape onto the slide of what it lies
     on, and one on its own becomes a slide of its own. The Filters'
     sections are the cells' own notebook sections.

     What they are (the model: colNormItem, presentations.py). A text box
     {k:'text', md, bgc, color} is Markdown words on a fill; a shape
     {k:'shape', shape, color, fillc} is drawn by the editor's own
     drawShapeSvg. Neither is a `.card`, so the notebook's Filters never
     hide one (the section that holds them says so with data-keep, which
     app.js uses to keep it on show when every card in it is hidden).
     Colours are the editor's Standard colours (deck.html's swatches) or
     any the user picks.

     One put on a box rides it. When dropped, nudged or added onto a box
     (a ring round a feature of a figure, a callout on it), a text box or
     shape names that box and where on it it sits (`on` {id, x, y}, px
     from its top-left), and its own `box` follows wherever that box
     goes: dragged, nudged, pushed by the pass, placed, Arranged
     (colBoxStyle moves it with its host). It draws over its host and
     goes when the Filters hide its host. The pass treats a box and what
     rides it as one (colKeepApart), so what a rider sticks out over is
     moved like anything else. Moved off on its own, it rides what it
     then lies on most, or nothing. There is one level only: a box that
     rides does not carry riders of its own.

     Its own animations are the deck's. On the canvas every box's bar has
     Animate: how it comes in (the canvas's own, or Appear, Fade, Float
     up, Grow, Fly in, Page turn, and Typewriter for words), a movement
     while it is on (the thirteen of MOTIONS, kept going while the canvas
     plays) and whether it leaves when the next box comes (the deck's
     Disappear). Play reads them (64c colPlayFxOf); Make slides carries
     them onto the slides (64b).

     The sections. A collected cell keeps the notebook section it came
     from (meta.sec, meta.secT, taken when it is collected; for an older
     one, the open notebook's card says). The collection's shell lists
     those sections (sh.secList), and the Filters' Apply to picks among
     them as it does for a notebook: one chapter's code shown, another's
     folded. The user's notes are a section of their own.

     colRideMap says what rides what, and colAnimOf says how a box comes
     in. */
  /* the editor's Standard colours (deck.html's swatches), by what they
     colour: a text box's fill and words, a shape's line and fill */
  function colPaints(k){
    var ink=[['#e5484d','Red'],['#ff6b57','Coral'],['#f0a848','Amber'],
      ['#39a9c0','Cyan'],['#46a892','Green'],['#ffffff','White'],
      ['#16202b','Ink']];
    if(k==='fill') return [['','None'],['#0e1926','Dark'],['#ffffff','White'],
      ['#e5484d','Red'],['#ff6b57','Coral'],['#f0a848','Amber'],
      ['#39a9c0','Cyan'],['#46a892','Green']];
    if(k==='words') return [['','Auto']].concat(ink);
    return ink;
  }
  var COL_TX_FILL='#f0a848',COL_SH_LINE='#ff6b57';
  /* words that read on a fill: ink on a light one, white on a dark one,
     the page's own on none */
  function colInkOn(bg){
    if(!bg) return '';
    var n=parseInt(bg.slice(1),16),r=n>>16&255,g=n>>8&255,b=n&255;
    function l(c){c/=255;return c<=0.03928?c/12.92:Math.pow((c+0.055)/1.055,2.4);}
    return (0.2126*l(r)+0.7152*l(g)+0.0722*l(b))>0.36?'#16202b':'#ffffff';
  }
  function colShapeName(shp){
    var n=shp;
    SHAPE_LIST.forEach(function(p){if(p[0]===shp) n=p[1];});
    return n;
  }
  /* a text box's outline row: its first line, as a note's is read */
  function colFurnTitle(it){
    if(it.k==='shape') return colShapeName(it.shape||'rect');
    if(it.k==='pic') return String(it.title||'').trim()||'Picture';
    var first=String(it.md||'').split('\n').filter(function(l){
      return l.trim();})[0]||'';
    first=first.replace(/^\s*#+\s*/,'').replace(/[*_`]/g,'').trim();
    return first.length>70?first.slice(0,68)+'…':(first||'Text box');
  }
  /* how big a new one is: a text box's width (its height is its words),
     a shape's box -- the brackets tall and thin, as the editor draws them */
  function colFurnSize(it){
    if(it.k==='text') return {w:240};
    /* a picture is a card's width, as tall as it is drawn */
    if(it.k==='pic') return {w:COL_W};
    var s=it.shape;
    if(/^(langle|rangle|lbrace|rbrace|lbracket|rbracket)$/.test(s))
      return {w:48,h:160};
    if(s==='lightning') return {w:88,h:140};
    if(s==='arrow') return {w:160,h:80};
    if(/^(rect|ellipse|bubble|cloud)$/.test(s)) return {w:180,h:110};
    return {w:120,h:120};
  }
  /* ---- the cards: a face (what moves it, as a card's head does) ---- */
  function colShapeSvg(shp,line,fill){
    var a=fill?{fill:1,fillc:fill}:{};
    var svg=drawShapeSvg(shp,line||COL_SH_LINE,3,a,null,null);
    svg.setAttribute('class','col-sh-svg');
    svg.setAttribute('aria-hidden','true');
    return svg;
  }
  function colFurnPaint(face,it){
    if(it.k==='text'){
      face.style.background=it.bgc||'';
      face.style.color=it.color||colInkOn(it.bgc);
      face.classList.toggle('col-tx-bare',!it.bgc);
      var md=String(it.md||'');
      /* an empty one shows nothing: no words stand in for yours */
      face.innerHTML=md.trim()?notesHtml(md):'';
    } else if(it.k==='pic'){
      /* the picture, and its title under it when it has one; the face
         moves the box, so the picture itself is not dragged out */
      face.innerHTML='';
      var im=document.createElement('img');
      im.src=it.src||'';im.alt='';im.draggable=false;
      face.appendChild(im);
      var t=String(it.title||'').trim();
      if(t){
        var cap=document.createElement('div');cap.className='col-pic-t';
        cap.textContent=t;face.appendChild(cap);
      }
    } else {
      face.innerHTML='';
      face.appendChild(colShapeSvg(it.shape||'rect',it.color,it.fillc));
    }
  }
  function colFurnCard(it,model){
    var c=document.createElement('article');
    c.className='col-card col-fx '+(it.k==='text'?'col-tx'
      :it.k==='pic'?'col-pic':'col-sh');
    c.id='card-col-'+it.id;c.dataset.col=it.id;
    var face=document.createElement('div');
    face.className='col-face';
    face.setAttribute('role','img');
    face.setAttribute('aria-label',(it.k==='text'?'Text box: '
      :it.k==='pic'?'Picture: ':'Shape: ')+colFurnTitle(it));
    colFurnPaint(face,it);
    /* in the feed a shape keeps its shape: as wide as its box, the column
       at most, and as tall for that width as its box is (on the canvas it
       is its box) */
    if(it.k==='shape'&&!colIsCanvas(model)){
      var sz=it.box||colFurnSize(it);
      face.style.width=sz.w+'px';
      face.style.aspectRatio=sz.w+' / '+(sz.h||sz.w);
    }
    c.appendChild(face);
    /* a double-click is the quick way to its words, as on a note */
    if(it.k==='text') face.addEventListener('dblclick',function(){
      colTextEdit(c,it,model);});
    return c;
  }
  /* on the canvas a text box or shape is its face: its bar comes up under
     it while it is pointed at or has the keyboard, over what is below,
     rather than taking room in the box (a callout on a figure would cover
     more of it) */
  function colFurnBarOut(g,card){
    var bar=card.querySelector(':scope>.col-bar'); if(!bar) return;
    bar.classList.add('col-fbar');
    g.appendChild(bar);
    /* a box near the right edge: its bar moves left until it ends inside
       the canvas, every door in reach (the plane may be zoomed, so the
       shift is in its own pixels) */
    function inView(){
      bar.style.left='';
      var r=bar.getBoundingClientRect(),w=bar.offsetWidth;
      var vw=g.closest('.col-view'),vr=vw?vw.getBoundingClientRect():null;
      var edge=Math.min(vr?vr.right:window.innerWidth,window.innerWidth)-8;
      var over=r.right-edge,room=r.left-(vr?vr.left:0)-8;
      if(over>0&&w&&r.width) bar.style.left=-Math.round(
        Math.min(over,Math.max(0,room))*w/r.width)+'px';
    }
    g.addEventListener('mouseenter',inView);
    g.addEventListener('focusin',inView);
  }
  /* ---- one change to an item, kept quietly where it can be: drawn in
     place, one undo step, nothing drawn again (colSaveQuiet) ---- */
  function colItemSet(model,id,fn,redraw){
    var it=null;
    model.items.forEach(function(x){if(x.id===id) it=x;});
    if(!it) return;
    var was=JSON.stringify(it);
    fn(it);
    if(JSON.stringify(it)===was) return;
    var A=window.SemApp||{},sh=A.shells&&A.shells[colKey(model.name)];
    var card=sh&&sh.el.querySelector('#card-col-'+id);
    if(redraw&&card){
      var face=card.querySelector(':scope>.col-face');
      if(face){colFurnPaint(face,it);if(it.k==='text') typeset(face);}
      var g=card.closest('.col-box');
      if(g&&sh._cv){
        g.setAttribute('aria-label',colTitleOf(it,true)+' — arrow keys '
          +'move this box, Ctrl+arrow keys resize it');
        g.classList.toggle('col-own-anim',!!(it.anim||it.motion||it.out));
      }
    } else if(card){
      var g2=card.closest('.col-box');
      if(g2) g2.classList.toggle('col-own-anim',!!(it.anim||it.motion||it.out));
    }
    if(!card&&redraw){colCommit(model);return;}
    colSaveQuiet(model,true);
  }
  /* ---- writing in a text box (as a note is written) ---- */
  function colTextEdit(card,it,model){
    if(card.querySelector('.col-edit')) return;
    var face=card.querySelector(':scope>.col-face');
    var box=document.createElement('div');box.className='col-edit';
    var ta=document.createElement('textarea');
    ta.value=it.md||'';ta.rows=Math.max(3,Math.min(14,
      String(it.md||'').split('\n').length+1));
    ta.setAttribute('aria-label','The text box’s words, in Markdown');
    ta.placeholder='Words, in Markdown: # a heading, **bold**, - a list';
    var row=document.createElement('div');row.className='col-edit-row';
    var cancel=document.createElement('button');cancel.type='button';
    cancel.className='col-btn';cancel.textContent='Cancel';
    cancel.title='Leave the words as they were';
    var save=document.createElement('button');save.type='button';
    save.className='col-btn primary';save.textContent='Save';
    save.title='Keep these words (Ctrl+Enter)';
    row.appendChild(cancel);row.appendChild(save);
    box.appendChild(ta);box.appendChild(row);
    if(face) face.hidden=true;
    card.insertBefore(box,face?face.nextSibling:null);
    var was=it.md||'',back=colWordsLive(ta,it,model);
    function done(keep){
      var stored=back();
      box.remove();if(face) face.hidden=false;
      if(bx) bx.classList.remove('col-editing');
      if(keep){
        var m2=colModel(model.name)||model;
        colItemSet(m2,it.id,function(x){x.md=ta.value;},true);
      }
      if(stored&&(!keep||ta.value===was)) colSaveQuiet(model,true);
    }
    save.addEventListener('click',function(e){e.stopPropagation();done(true);});
    cancel.addEventListener('click',function(e){e.stopPropagation();done(false);});
    ta.addEventListener('keydown',function(e){
      if(e.key==='Enter'&&(e.ctrlKey||e.metaKey)){e.preventDefault();done(true);}
      else if(e.key==='Escape'){e.preventDefault();e.stopPropagation();
        done(ta.value!==was);}   /* kept, as a note's is */
    });
    var A=window.SemApp||{},sh=A.shells&&A.shells[colKey(model.name)];
    var bx=sh&&sh._cv&&card.closest('.col-box');
    /* in front, and pushing nothing while it is written in (64 col-editing) */
    if(bx){colFront(sh._cv,bx);bx.classList.add('col-editing');}
    if(bx) colEditSee(sh._cv,model,it.id);
    ta.focus();
  }
  /* ---- the bar's doors: Edit, Colour, Shape (and Animate, on the canvas,
     for every box: colAnimDoor) ---- */
  function colFurnDoorsOn(bar,model,it){
    if(it.k==='text') bar.appendChild(colBtn(bic('pen'),'Edit','Write its '
      +'words (or double-click it)',function(){
        var A=window.SemApp||{},sh=A.shells[colKey(model.name)];
        var card=sh&&sh.el.querySelector('#card-col-'+it.id);
        if(card) colTextEdit(card,it,model);}));
    /* a picture has no colours: its title is what can change */
    if(it.k==='pic'){
      bar.appendChild(colBtn(bic('pen'),'Title','The words under the '
        +'picture',function(){colPicTitle(model.name,it.id);},'col-pictitle'));
      return;
    }
    bar.appendChild(colBtn(bic('palette'),'Colour',it.k==='text'
      ?'Its fill and its words':'Its line and its fill',
      function(b){colPaintMenu(b,model.name,it.id);},'col-paint'));
    if(it.k==='shape') bar.appendChild(colBtn(bic('shapes'),'Shape',
      'Make it another of the editor’s shapes',function(b){
        colShapeMenu(b,'Make it',it.shape,function(shp){
          var m2=colModel(model.name)||model;
          colItemSet(m2,it.id,function(x){x.shape=shp;},true);
        });},'col-shape'));
  }
  function colAnimDoor(bar,model,it){
    var b=colBtn(bic('appear'),'Animate','How it comes in, moves and leaves '
      +'when the canvas plays',function(x){
        colAnimMenu(x,model.name,it.id);},'col-anim');
    b.setAttribute('aria-haspopup','menu');
    bar.appendChild(b);
  }
  /* ---- a menu of its own (as Play options is: each choice kept as it is
     made, the menu up for the next) ---- */
  function colToolMenu(anchor,label,cls){
    var again=colMenuEl&&colMenuEl._for===anchor;
    colMenuClose();
    if(again) return null;
    var m=document.createElement('div');
    m.className='col-menu col-tmenu '+(cls||'');m.setAttribute('role','menu');
    m.setAttribute('aria-label',label);m._for=anchor;
    m._rows=[];
    return m;
  }
  function colToolHead(m,t){
    var h=document.createElement('div');h.className='col-menu-h';
    h.textContent=t;m.appendChild(h);
  }
  function colToolRow(m,into,icon,word,on,pick,cls){
    var b=document.createElement('button');
    b.type='button';b.className='col-menu-row'+(cls?' '+cls:'');
    b.setAttribute('role','menuitemradio');
    b.innerHTML=icon+'<span></span><i class="col-pm-ck">'+bic('tick')+'</i>';
    b.querySelector('span').textContent=word;
    b.addEventListener('click',function(e){e.stopPropagation();pick();
      if(m._sync) m._sync();});
    m._rows.push([b,on]);(into||m).appendChild(b);
    return b;
  }
  function colToolShow(m,anchor){
    /* (a door folded into More opens under More: ctAnchor, 64b) */
    var at=typeof ctAnchor==='function'?ctAnchor(anchor):anchor;
    var r=at.getBoundingClientRect();
    document.body.appendChild(m);
    colMenuEl=m;
    if(m._sync) m._sync();
    /* measured whole, not at the menus' 60vh: the room it gets is set
       below */
    m.style.maxHeight='none';
    var mh=m.offsetHeight,mw=m.offsetWidth;
    var top=r.bottom+4,room=window.innerHeight-8-top;
    if(mh>room&&r.top-12>room){top=Math.max(8,r.top-4-mh);room=r.top-12;}
    /* taller than the room on either side of its door: over the door,
       whole, rather than cut off with room to spare */
    if(mh>room){top=Math.max(8,window.innerHeight-8-mh);
      room=window.innerHeight-16;}
    m.style.maxHeight=Math.max(160,Math.round(room))+'px';
    m.style.top=Math.round(top)+'px';
    m.style.left=Math.round(Math.max(6,Math.min(r.left,
      window.innerWidth-mw-6)))+'px';
    var first=m.querySelector('[aria-checked="true"]')
      ||m.querySelector('.col-menu-row,.col-sw');
    if(first) try{first.focus({preventScroll:true});}catch(e){first.focus();}
  }
  function colToolSync(m){
    m._sync=function(){
      m._rows.forEach(function(x){
        var v=x[1]()?'true':'false';
        if(x[0].getAttribute('aria-checked')!==v)
          x[0].setAttribute('aria-checked',v);
      });
    };
  }
  /* the item as the model has it now (an undo may have changed it) */
  function colItemNow(name,id){
    var m=colModel(name);
    var it=m?colItemById(m,id):null;
    return it?{m:m,it:it}:null;
  }
  /* ---- Colour: the Standard colours as chips (a chip a colour, its name
     on it for a screen reader and the pointer), and any other ---- */
  function colPaintMenu(anchor,name,id){
    var now=colItemNow(name,id); if(!now) return;
    var m=colToolMenu(anchor,'Colour','col-paintmenu'); if(!m) return;
    var text=now.it.k==='text';
    function rowOf(title,kind,key,def){
      colToolHead(m,title);
      var w=document.createElement('div');w.className='col-sws';
      m.appendChild(w);
      colPaints(kind).forEach(function(p){
        var b=document.createElement('button');
        b.type='button';b.className='col-sw'+(p[0]?'':' col-sw-none');
        b.setAttribute('role','menuitemradio');
        if(p[0]) b.style.background=p[0];
        b.title=p[1];b.setAttribute('aria-label',title+': '+p[1]);
        if(!p[0]) b.innerHTML='<span>'+esc(p[1])+'</span>';
        b.addEventListener('click',function(e){
          e.stopPropagation();set(key,p[0]);});
        m._rows.push([b,function(){
          var x=colItemNow(name,id); if(!x) return false;
          var v=x.it[key]||'';return v===p[0]||(!v&&p[0]===def);}]);
        w.appendChild(b);
      });
      /* any colour at all: the picker (cpWellBoot) */
      var lab=document.createElement('label');lab.className='col-sw-any';
      var inp=document.createElement('input');inp.type='color';
      inp.value=now.it[key]||def||'#888888';
      inp.setAttribute('aria-label',title+': any colour');
      inp.addEventListener('change',function(){set(key,inp.value);});
      lab.appendChild(inp);
      lab.appendChild(document.createTextNode(' Other'));
      w.appendChild(lab);
    }
    function set(key,v){
      var x=colItemNow(name,id); if(!x) return;
      colItemSet(x.m,id,function(it){
        if(v) it[key]=v; else delete it[key];},true);
      m._sync();
    }
    if(text){rowOf('Fill','fill','bgc','');rowOf('Words','words','color','');}
    else {rowOf('Line','line','color',COL_SH_LINE);rowOf('Fill','fill','fillc','');}
    colToolSync(m);
    colToolShow(m,anchor);
  }
  /* ---- SHAPE: the editor's whole gallery, drawn as it draws them ---- */
  function colShapeMenu(anchor,head,cur,pick){
    var m=colToolMenu(anchor,head+' a shape','col-shapemenu'); if(!m) return;
    colToolHead(m,head==='Make it'?'Make it a':'A shape');
    var g=document.createElement('div');g.className='col-shgrid';
    m.appendChild(g);
    SHAPE_LIST.forEach(function(p){
      var b=colToolRow(m,g,'',p[1],function(){return p[0]===cur;},
        function(){colMenuClose();pick(p[0]);},'col-shtile');
      b.insertBefore(colShapeSvg(p[0],'currentColor',''),b.firstChild);
    });
    colToolSync(m);
    colToolShow(m,anchor);
  }
  /* ---- Animate: the deck's entrances, its movements, and leaving ---- */
  function colAnimMenu(anchor,name,id){
    var now=colItemNow(name,id); if(!now) return;
    var m=colToolMenu(anchor,'Animate','col-pmenu col-animmenu'); if(!m) return;
    var words=now.it.k==='text'||now.it.k==='note';
    function cur(){var x=colItemNow(name,id);return x?x.it:{};}
    function set(k,v){
      var x=colItemNow(name,id); if(!x) return;
      colItemSet(x.m,id,function(it){if(v) it[k]=v; else delete it[k];});
    }
    colToolHead(m,'It comes in');
    var fx=document.createElement('div');fx.className='col-pm-fx';
    m.appendChild(fx);
    var own=colPlayFxs().concat(words?['type']:[]);
    var canvasFx=colPlayOpt(now.m).fx,cw=canvasFx;
    SEQ_FX.forEach(function(f){if(f[0]===canvasFx) cw=f[1];});
    colToolRow(m,fx,fxIcon(canvasFx),'As the canvas ('+cw+')',
      function(){return !cur().anim;},function(){set('anim','');});
    own.forEach(function(f){
      var w=f;SEQ_FX.forEach(function(s){if(s[0]===f) w=s[1];});
      colToolRow(m,fx,fxIcon(f),w,function(){return cur().anim===f;},
        function(){set('anim',f);colAnimPreview(name,id,'in');});
    });
    colToolHead(m,'While it is on');
    var mv=document.createElement('div');mv.className='col-pm-fx';
    m.appendChild(mv);
    colToolRow(m,mv,bic('none'),'Still',function(){return !cur().motion;},
      function(){set('motion','');});
    MOTIONS.forEach(function(mo){
      colToolRow(m,mv,moIcon(mo[0]),mo[1],function(){
        return cur().motion===mo[0];},function(){
        set('motion',mo[0]);colAnimPreview(name,id,'move');});
    });
    colToolHead(m,'Then');
    colToolRow(m,null,bic('pin'),'It stays',function(){return !cur().out;},
      function(){set('out',0);});
    colToolRow(m,null,bic('exit'),'Disappears when the next box appears',
      function(){return !!cur().out;},function(){set('out',1);});
    if(!motionOK()){
      var q=document.createElement('div');q.className='col-pm-calm';
      q.textContent='Animations are off because this computer is set to '
        +'reduce motion.';
      m.appendChild(q);
    }
    colToolSync(m);
    colToolShow(m,anchor);
  }
  /* what was just chosen, shown on the box once (as the effect gallery
     previews on the slide) */
  function colAnimPreview(name,id,what){
    if(!motionOK()) return;
    var A=window.SemApp||{},sh=A.shells&&A.shells[colKey(name)],cv=sh&&sh._cv;
    var g=cv&&cv.boxes[id],it=cv&&colItemById(cv.model,id);
    if(!g||!it||colPlaying(sh)) return;
    if(what==='in'){colPlayFx(g,colAnimOf(cv,it),it);return;}
    colMoveOff(g);
    g.classList.add('an-move-'+it.motion);g.__jvMove='an-move-'+it.motion;
    clearTimeout(g.__jvMoveT);
    g.__jvMoveT=setTimeout(function(){colMoveOff(g);},2400);
  }
  function colMoveOff(g){
    clearTimeout(g.__jvMoveT);
    if(g.__jvMove){g.classList.remove(g.__jvMove);g.__jvMove=null;}
  }
  /* how box `it` comes in: its own, else the canvas's */
  function colAnimOf(cv,it){
    return (it&&it.anim)||colPlayOpt(cv.model).fx;}
  /* ---- Adding one ----------------------------------------------------
     On the canvas, onto the box you last picked when it is in view --
     inside its top right, next after it (and what rides it already) in
     the reading order -- else where you are looking, at the end. In the
     feed, at the end. A text box opens to be written in. A picture (`pic`:
     {src, ar, title}) is a figure of its own: it goes where there is room,
     never onto the picked box. */
  function colFurnAdd(model,k,shape,pid,pic){
    var it={id:colId(),k:k,at:Date.now()};
    if(k==='text'){it.md='';it.bgc=COL_TX_FILL;}
    else if(k==='pic'){
      it.src=pic.src;if(pic.ar) it.ar=pic.ar;
      if(pic.title) it.title=pic.title;
    }
    else {it.shape=shape||'rect';it.color=COL_SH_LINE;}
    var sz=colFurnSize(it);
    var A=window.SemApp||{};
    var sh=A.shells&&A.shells[colKey(model.name)];
    var cv=colIsCanvas(model)&&sh&&sh._cv;
    var at=model.items.length,host=null;
    if(cv){
      if(pid===undefined) pid=colPicked(cv);
      var p=pid&&colItemById(model,pid);
      var pg=p&&cv.boxes[p.id];
      /* it rides a picked cell (a label on a figure); beside a picked
         note or text box it would hide the words, so it goes where there
         is room */
      if(k!=='pic'&&p&&p.k==='cell'&&p.box&&pg
         &&!pg.classList.contains('col-gone')&&!p.on&&colOnScreen(cv,p))
        host=p;
      if(host){
        /* on what the box shows -- its picture, a note's words -- inside
           its top right (cpsRideGeom: read off the canvas) */
        var G=cpsRideGeom(model,host);
        it.box={x:0,y:0,w:Math.min(sz.w,Math.max(colBoxMin(k)[0],
          G.w-24))};
        if(sz.h) it.box.h=sz.h;
        it.on={id:host.id,x:Math.round(Math.max(G.x+12,G.x+G.w-it.box.w-12)),
          y:Math.round(G.y+12)};
        at=model.items.indexOf(host)+1;
        while(at<model.items.length&&model.items[at].on
              &&model.items[at].on.id===host.id) at++;
      } else {
        colMeasure(cv,colOwed(cv,{only:cv.model.items.filter(function(x){
          return colOnScreen(cv,x);})}));
        /* (a picture's room is as tall as it will be drawn) */
        it.box=colFreeSpot(cv,sz.w,sz.h||(it.ar?Math.round(sz.w*it.ar)+28:96));
        if(sz.h) it.box.h=sz.h;
      }
    }
    model.items.splice(at,0,it);
    colCommit(model);
    var card=sh&&sh.el.querySelector('#card-col-'+it.id);
    if(!card) return it;
    var cv2=sh._cv&&colIsCanvas(model)?sh._cv:null;
    if(!cv2) card.scrollIntoView({block:'center'});
    else {
      var nw=colItemById(cv2.model,it.id);
      if(nw&&nw.box&&!colOnScreen(cv2,nw))
        colBringIntoView(model.name,it.id,{instant:true,quiet:true});
      var g=cv2.boxes[it.id];
      if(g&&k!=='text') try{g.focus({preventScroll:true});}catch(e){}
    }
    if(k==='text'){
      var m2=colModel(model.name)||model,w2=colWhere(m2,it.id);
      colTextEdit(card,w2?w2.item:it,m2);
    }
    return it;
  }
  /* the box picked as a door is pressed -- before a menu takes the
     keyboard from it (the shapes' gallery) */
  function colPickedOf(name){
    var A=window.SemApp||{},sh=A.shells&&A.shells[colKey(name)];
    return sh&&sh._cv?colPicked(sh._cv):null;
  }
  /* the head's three doors, beside Add a note */
  function colFurnDoors(tools,model){
    var t=colBtn(bic('text'),'Add text',colIsCanvas(model)
      ?'A coloured text box, on the picked box or where you look'
      :'A coloured text box, at the end',function(){
        colFurnAdd(colModel(model.name)||model,'text');},'col-addtext');
    t.setAttribute('data-short','Text');
    tools.appendChild(t);
    var s=colBtn(bic('shapes'),'Add a shape',colIsCanvas(model)
      ?'An editor’s shape, on the picked box or where you look'
      :'One of the editor’s shapes, at the end',
      function(b){
        var pid=colPickedOf(model.name);
        colShapeMenu(b,'Add','',function(shp){
          colFurnAdd(colModel(model.name)||model,'shape',shp,pid);});
      },'col-addshape');
    s.setAttribute('aria-haspopup','menu');
    s.setAttribute('data-short','Shape');
    tools.appendChild(s);
    var p=colBtn(bic('image'),'Add a picture',colIsCanvas(model)
      ?'A picture from this computer, where you look'
      :'A picture from this computer, at the end',
      function(b){colPicAsk(b,model.name);},'col-addpic');
    p.setAttribute('data-short','Picture');
    tools.appendChild(p);
  }
  /* a picture from this computer: read, made no bigger than a slide's
     picture is (IMG_VIEW_EDGE), and added */
  function colPicAsk(btn,name){
    var pid=colPickedOf(name);
    var inp=document.createElement('input');
    inp.type='file';inp.accept='image/*';inp.style.display='none';
    inp.addEventListener('change',function(){
      var f=inp.files&&inp.files[0];
      inp.remove();
      if(!f) return;
      readAsDataURL(f).then(function(src){
        var im=new Image();
        im.onload=function(){
          var w=im.naturalWidth||0,h=im.naturalHeight||0;
          var small=/^data:image\/svg/.test(src)?src
            :shrinkImage(im,src,IMG_VIEW_EDGE);
          var m=colModel(name); if(!m) return;
          colFurnAdd(m,'pic',null,pid,{src:small,ar:w&&h?h/w:0,
            title:String(f.name||'').replace(/\.[^.]+$/,'')});
        };
        im.onerror=function(){colToast('That picture could not be read');};
        im.src=src;
      },function(){colToast('That picture could not be read');});
    });
    document.body.appendChild(inp);
    inp.click();
  }
  /* a picture's title, the words under it */
  function colPicTitle(name,id){
    var now=colItemNow(name,id); if(!now) return;
    askText({title:'Picture title',label:'The words under the picture',
      value:now.it.title||'',ok:'Save'},function(v){
      if(v==null) return;
      var x=colItemNow(name,id); if(!x) return;
      v=String(v).trim();
      if(v===(x.it.title||'')) return;
      if(v) x.it.title=v; else delete x.it.title;
      colCommit(x.m);
    });
  }
  /* ---- What rides what ----
     {host: {riderId: the item it rides}, riders: {hostId: [items]}}, from
     the model as it stands. Built with each drawing and whenever a box
     starts or stops riding (colRideOn). */
  function colRideMap(model){
    var by={},out={host:{},riders:{}};
    (model.items||[]).forEach(function(it){by[it.id]=it;});
    (model.items||[]).forEach(function(it){
      var h=it.on&&by[it.on.id];
      if(!h||h===it||h.on) return;
      out.host[it.id]=h;
      (out.riders[h.id]||(out.riders[h.id]=[])).push(it);
    });
    return out;
  }
  /* a text box or shape you have just put down: it rides the box it lies
     on most -- one on show, that rides nothing -- or none. One that
     carries riders of its own does not ride (one level). True when what
     it rides changed */
  function colRideOn(cv,it){
    if(!colIsFurn(it)||!it.box) return false;
    var R=cv.ride||colRideMap(cv.model),gn=cv.gone,b=it.box,best=null,ba=0;
    var was=it.on?it.on.id:'';
    if(!(R.riders[it.id]&&R.riders[it.id].length)){
      var h=colHt(cv,it);
      cv.model.items.forEach(function(o){
        var ob=o.box;
        if(o===it||!ob||(gn&&gn[o.id])||R.host[o.id]) return;
        var ix=Math.min(b.x+b.w,ob.x+ob.w)-Math.max(b.x,ob.x);
        var iy=Math.min(b.y+h,ob.y+colHt(cv,o))-Math.max(b.y,ob.y);
        if(ix>0&&iy>0&&ix*iy>ba){ba=ix*iy;best=o;}
      });
    }
    if(best){
      it.on={id:best.id,x:b.x-best.box.x,y:b.y-best.box.y};
      delete b.over;
    } else delete it.on;
    cv.ride=colRideMap(cv.model);
    return (best?best.id:'')!==was;
  }
  /* box `it` put at x, y by hand (a drop, a run of keys): one that rides
     keeps where on its host it now is, or colBoxStyle would put it back.
     What it then rides is colRideOn's to say, as it lands */
  function colPutAt(cv,it,x,y){
    var b=it.box; if(!b) return;
    var h=cv.ride&&cv.ride.host[it.id];
    if(h&&h.box&&it.on){it.on.x+=x-b.x;it.on.y+=y-b.y;}
    b.x=x;b.y=y;
  }
  /* the box you picked last, which Add text and Add a shape put theirs
     on (colFurnAdd): the canvas notes it as you press it or the keyboard
     reaches it; a press on the canvas where no box is picks none */
  function colPickWire(cv){
    function pick(e){
      var t=e.target,b=t&&t.closest?t.closest('.col-box'):null;
      if(b&&cv.view.contains(b)) cv.pick=b.dataset.col;
      else if(t===cv.view||t===cv.space) cv.pick=null;
    }
    cv.view.addEventListener('focusin',pick);
    cv.view.addEventListener('pointerdown',pick,true);
  }
  /* the box picked now: the one with the keyboard, else the last one */
  function colPicked(cv){
    var ae=document.activeElement;
    var b=ae&&ae.closest?ae.closest('.col-box'):null;
    return (b&&cv.view.contains(b))?b.dataset.col:cv.pick;
  }
  /* the boxes riding box `id`, drawn: [[element, item], ...] */
  function colRideBoxes(cv,id){
    var rs=cv.ride&&cv.ride.riders[id];
    return (rs||[]).map(function(r){return [cv.boxes[r.id],r];})
      .filter(function(x){return !!x[0];});
  }
  /* a box that rides: its place from its host's, and drawn only while its
     host is placed. Its size is its own, or a new one's when it has none
     (made by Make as collection). True when it has a place */
  function colRideSync(cv,it){
    var h=cv.ride&&cv.ride.host[it.id];
    if(!h) return !!it.box;
    if(!h.box) return false;
    var b=it.box;
    if(!b){var sz=colFurnSize(it);b=it.box={x:0,y:0,w:sz.w};if(sz.h) b.h=sz.h;}
    b.x=h.box.x+it.on.x;b.y=h.box.y+it.on.y;
    return true;
  }
  /* ---- The cells' own sections, for the Filters' Apply to ----
     A collected cell's section id: its notebook and its section there,
     from what it kept (meta.sec) or, for an older cell, from the open
     notebook's card. One whose section cannot be told belongs to its
     notebook. The user's notes, and what is linked as one, are a section
     of their own. */
  function colSecOf(it){
    if(it.k!=='cell') return 'col';
    var m=it.meta||{},sec=m.sec,t=m.secT;
    if(!sec&&it.ref){
      var c=cardEl(it.ref);
      if(c){
        sec=c.dataset.secid||'';
        var s=c.closest('.section'),h=s&&s.querySelector('.sectionhead h2');
        t=h?h.textContent.trim():'';
      }
    }
    return {sid:(it.src||'?')+'§'+(sec||''),
      title:(t||(sec?sec:'All of it'))+', '+(it.src||'a notebook')};
  }
  /* the sections a collection shows, in its reading order (the shell's
     secList: app.js's allSids and the Apply to menu ask it) */
  function colSecList(model){
    var out=[],seen={},notes=false;
    function add(it){
      if(colIsFurn(it)) return;
      var s=colSecOf(it);
      if(s==='col'){notes=true;return;}
      if(seen[s.sid]) return;
      seen[s.sid]=1;out.push(s);
    }
    (model.items||[]).forEach(function(it){
      add(it);(it.under||[]).forEach(add);});
    if(notes) out.push({sid:'col',title:'Your notes'});
    return out;
  }
  /* a collected card's section, for the Filters (secIdOf reads it) */
  function colSecId(it){
    var s=colSecOf(it);
    return s==='col'?'col':s.sid;
  }
