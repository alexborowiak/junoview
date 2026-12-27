/* 40-captions-and-components.js: a figure and its caption, anchoring, components, and the dialogs.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- A figure and its caption are one thing ----
     A caption moves with its figure, scales with it, and survives every
     layout operation.

     It is not a group, for three reasons:
       - a group is symmetric and this relationship is not. The caption
         belongs to the figure: delete the figure and the caption is
         orphaned, delete the caption and the figure is fine.
       - `matchKey`/`typeKeyOf` bucket items by kind for Match slide and the
         Apply dialog. A caption must stay a caption there, and a group
         tells them nothing.
       - figures are numbered and renumbered when slides move, so "the
         caption of figure N" needs a definite answer.

     It is a tie instead: the caption carries `capOf`, the opaque id of its
     figure, and the figure carries `cap`, its own id. Two fields because
     both directions are asked ("what is this caption for", "does this
     figure have one") and neither should mean walking the slide.

     The caption follows the figure when it moves (any mover, since it goes
     through shiftAnnot), keeps its width when the figure is resized, and
     rides along in a component or a clone. It can still be selected,
     restyled and edited on its own. */
  function figId(){
    return 'f'+Math.random().toString(36).slice(2,8);
  }
  /* A slide copied: each figure one of `slides` still holds is named
     again, with its caption's tie, so the copy has a number of its own and
     what refers to the first one still finds it. (A slide cut and pasted
     keeps its names, which the references hold.) */
  function capsOfCopy(sl,slides){
    var has={},now={};
    (slides||[]).forEach(function(s){
      if(s&&s!==sl) (s.annots||[]).forEach(function(a){
        if(a&&a.cap) has[a.cap]=1;});});
    (sl.annots||[]).forEach(function(a){
      if(a&&a.cap&&has[a.cap]) a.cap=now[a.cap]=now[a.cap]||figId();});
    (sl.annots||[]).forEach(function(a){
      if(a&&a.capOf&&now[a.capOf]) a.capOf=now[a.capOf];});
  }
  function capOfFig(s,a){
    if(!a||!a.cap) return -1;
    var hit=-1;
    (s&&s.annots||[]).forEach(function(x,i){
      if(x&&x.capOf===a.cap) hit=i;});
    return hit;
  }
  function figOfCap(s,a){
    if(!a||!a.capOf) return -1;
    var hit=-1;
    (s&&s.annots||[]).forEach(function(x,i){
      if(x&&x.cap===a.capOf) hit=i;});
    return hit;
  }
  /* What counts as a figure for a caption to belong to. A placed frame
     showing a figure is the obvious one; a picture and a flip book are the
     same thing to a reader, and treating them alike keeps figure numbering
     consistent. */
  function isFigure(a){
    if(!a) return false;
    if(a.k==='image'||a.k==='flip'||a.k==='video') return true;
    return a.k==='cell'&&partOf(a)==='figure';
  }
  /* What can wear a numbered caption: a picture, a chart or a table. A
     table is counted on its own, as "Table 2", the rest as figures.
     isFigure stays the picture question it is elsewhere (alt text, flip
     books, figure fonts). */
  /* and a code box, which is a listing ("Listing 2", counted on its own,
     as LaTeX's listings package counts them) */
  function capTarget(a){
    return isFigure(a)||!!(a&&(a.k==='table'||a.k==='chart'||a.k==='code'));
  }
  function capKind(a){
    return (a&&a.k==='table')?'table':(a&&a.k==='code')?'listing':'figure';}
  function capWord(a){
    var k=capKind(a);
    return k==='table'?'Table':k==='listing'?'Listing':'Figure';}
  /* the thing a caption is tied to, on its slide */
  function capTargetOf(s2,c){
    if(!c||!c.capOf) return null;
    return (s2.annots||[]).filter(function(x){
      return x&&x.cap===c.capOf&&capTarget(x);})[0]||null;
  }
  function tieCaption(figIdx,capIdx){
    var s2=pres.slides[cur];
    var f=s2&&(s2.annots||[])[figIdx];
    var c=s2&&(s2.annots||[])[capIdx];
    if(!f||!c) return false;
    if(!f.cap) f.cap=figId();
    c.capOf=f.cap;
    markDirty();
    var l=stage.querySelector('.annot-layer');
    if(l){renderAnnots(l,s2);paintSel(l);}
    return true;
  }
  /* the tokens can be typed or inserted: inserted because nobody guesses a
     syntax, typed so that anyone who has learned it need not hunt for a
     menu */
  /* Put the token into the markup, not instead of it. Replacing a.html
     would throw away every bold word and colour in the box. a.html is
     rendered through figSubst exactly as a.text is, so the token can go
     in. It goes inside the first element rather than before it, so a box
     whose markup starts with a block does not gain a stray text node
     outside it. */
  function richPrefix(html,txt){
    var s=String(html||'');
    var m=/^\s*<([a-z][a-z0-9]*)\b[^>]*>/i.exec(s);
    return m?(s.slice(0,m[0].length)+txt+s.slice(m[0].length)):(txt+s);
  }
  function richSuffix(html,txt){
    var s=String(html||'');
    var m=/<\/([a-z][a-z0-9]*)>\s*$/i.exec(s);
    return m?(s.slice(0,m.index)+txt+s.slice(m.index)):(s+txt);
  }
  function numberCaption(i){
    var s2=pres.slides[cur];
    var a=s2&&(s2.annots||[])[i];
    if(!a||a.k!=='text') return;
    var t=String(a.text||'');
    if(t.indexOf('{fig}')>=0){toast('It already has its number');return;}
    /* a table's caption says Table */
    var word=capWord(capTargetOf(s2,a))+' {fig}. ';
    a.text=word+t;
    if(a.html) a.html=richPrefix(a.html,word);
    markDirty();
    var l=stage.querySelector('.annot-layer');
    if(l){renderAnnots(l,s2);paintSel(l);}
    toast('Numbered — it renumbers itself when slides move');
  }
  function untieCaption(i){
    var s2=pres.slides[cur];
    var a=s2&&(s2.annots||[])[i];
    if(!a) return false;
    if(a.capOf){delete a.capOf;}
    else if(a.cap){
      var ci=capOfFig(s2,a);
      if(ci>=0) delete s2.annots[ci].capOf;
      delete a.cap;
    } else return false;
    markDirty();
    var l=stage.querySelector('.annot-layer');
    if(l){renderAnnots(l,s2);paintSel(l);}
    return true;
  }
  /* ---- Anchoring: what happens when the page changes shape ----
     Relative sizing is already the whole coordinate system. Every item is
     stored in percent of the page (x and w of its width, y and h of its
     height, text size as a percent of height), so one deck renders at
     16:9, on A4 and on an A0 poster with no stored number changing.

     What is missing is that the two percentages are of different things.
     Going from 16:9 to a portrait poster makes a 30% by 30% box stop being
     square, a caption 2% below its figure 5% below it, and a footer 4%
     from the bottom drift. The items are relative, but the relationship
     between them is not.

     This is deliberately not a constraint solver. An item may name one
     anchor, the corner or edge of the page it is measured from. `a.anch`:

       (absent)  x/y are the top-left corner.
       'tr' 'bl' 'br'   measured from that corner instead, so a footer
                 pinned 'bl' stays 4% off the bottom whatever the page
                 does, and a page number 'br' stays in its corner.
       'tc' 'bc' 'cl' 'cr'   an edge midpoint: centred across, pinned to
                 that edge.
       'c'       the page's middle, both ways.

     One anchor, not one per axis: per-axis anchors are what a constraint
     solver grows out of. One anchor covers furniture in a corner, a title
     centred across the top and a logo bottom-right, and stays a single
     lookup with no solving, ordering or cycles.

     The anchor is applied at render time, not by rewriting x/y, which
     would bake the current page into the model. The stored numbers keep
     meaning "this far from my anchor", and anchorPos resolves them into
     the left/top the layer wants. It is an identity for an item with no
     anchor. */
  var ANCHORS={
    tl:['Top left',0,0],      tc:['Top, centred',50,0],
    tr:['Top right',100,0],
    cl:['Left, middle',0,50], c:['Centre of the page',50,50],
    cr:['Right, middle',100,50],
    bl:['Bottom left',0,100], bc:['Bottom, centred',50,100],
    br:['Bottom right',100,100]
  };
  /* the left/top an item should render at, given its anchor. `w`/`h` are
     the item's own size in page percent, needed because an item anchored
     to the right edge is measured from its right edge — otherwise
     "10% from the right" would put its left edge there and hang the item
     off the page. */
  function anchorPos(a,w,h){
    var an=a&&a.anch;
    if(!an||!ANCHORS[an]) return {x:a.x||0,y:a.y||0};
    var A=ANCHORS[an];
    var dx=a.x||0,dy=a.y||0;
    var x,y;
    if(A[1]===0) x=dx;
    else if(A[1]===100) x=100-dx-(w||0);
    else x=50-(w||0)/2+dx;
    if(A[2]===0) y=dy;
    else if(A[2]===100) y=100-dy-(h||0);
    else y=50-(h||0)/2+dy;
    return {x:x,y:y};
  }
  /* The inverse. Everything that positions an item thinks in PAGE
     coordinates — a drag, an arrange, a snap — and must not have to know
     about anchors. This is the one place that converts, and it is the
     identity for an unanchored item. */
  /* The measured pass. anchorPos needs the item's size to measure from a
     right or bottom edge, but the items that most want anchoring are the
     ones whose size is not stored: an auto-height text box, an
     aspect-fitted figure frame, a box shrink-to-fit has scaled. With a.h
     undefined the maths puts their top at the bottom edge and pushes them
     off the page.

     So anchored items are placed twice: once from the stored numbers, as
     everything else is, and again here from what they measured. Only the
     element is corrected; the model keeps saying "this far from my
     corner". */
  function anchorFix(layer,s){
    if(!layer||!s) return;
    (s.annots||[]).forEach(function(a,i){
      if(!a||!a.anch||a.k==='arrow') return;
      var A=ANCHORS[a.anch];
      if(!A||(A[1]===0&&A[2]===0)) return;   /* top-left: nothing to do */
      var el=layer.querySelector('div.an-item[data-idx="'+i+'"]');
      if(!el) return;
      var lr=layer.getBoundingClientRect();
      if(!lr.width||!lr.height) return;
      var er=el.getBoundingClientRect();
      var p=anchorPos(a,er.width/lr.width*100,er.height/lr.height*100);
      el.style.left=p.x+'%';el.style.top=p.y+'%';
    });
  }
  function anchorSet(a,x,y,w,h){
    var an=a&&a.anch;
    if(!an||!ANCHORS[an]){a.x=x;a.y=y;return;}
    var A=ANCHORS[an];
    a.x=(A[1]===0)?x:(A[1]===100)?(100-x-(w||0)):(x-(50-(w||0)/2));
    a.y=(A[2]===0)?y:(A[2]===100)?(100-y-(h||0)):(y-(50-(h||0)/2));
  }
  /* setting an anchor must not MOVE the item: the stored offset is
     re-expressed against the new corner so the thing stays exactly where
     it is and only its future behaviour changes. Anything else would
     make the control feel like it did something random. */
  function setAnchor(i,an){
    var s2=pres.slides[cur];
    var a=s2&&(s2.annots||[])[i];
    if(!a||a.k==='arrow') return;
    var layer=stage.querySelector('.annot-layer');
    /* the object's own box: a turned one's outline has another corner */
    var r=layer?annotBoxPct(layer,s2,i):null;
    var w=r?(r.r-r.l):(a.w||0),h=r?(r.b-r.t):(a.h||0);
    var absX=r?r.l:(a.x||0),absY=r?r.t:(a.y||0);
    function to(o){if(!an||!ANCHORS[an]) delete o.anch; else o.anch=an;}
    var goes=stpHas(a)&&chsOf(a).length;
    /* one that is elsewhere after a click (47f) stays there too */
    if(goes) stpEvery(a,function(v){
      var t=v.h||v.fh||h,p=anchorPos(v,v.w,t);
      to(v);anchorSet(v,p.x,p.y,v.w,t);});
    to(a);
    if(!goes) anchorSet(a,absX,absY,w,h);
    markDirty();
    if(layer){renderAnnots(layer,s2);paintSel(layer);}
    toast(an&&ANCHORS[an]?('Pinned to '+ANCHORS[an][0].toLowerCase())
      :'No longer pinned \u2014 measured from the top left again');
  }
  /* ---- Components: one definition, many linked instances ----
     A named group that can be placed again and again. Editing the
     definition updates every instance, and each instance keeps its own
     words and its own figure.

     1. Which properties are the component and which the instance.
        MATCH_PROPS is "the geometry and look that travel; content never
        does", which is a component's contract, so it is what a definition
        stores. The per-instance overrides (text, image, which card a
        frame shows) are the fields MATCH_PROPS refuses to copy.

     2. Geometry is relative, so an instance can live anywhere. Each member
        is stored as a fraction (0..1) of the component's own box, not a
        page position, and placing one multiplies back out at the drop
        origin. A component therefore has an intrinsic size, and an
        instance is not resized as a unit. Making instances scalable would
        mean deciding what happens to type size.

     3. An instance is identified by three fields on the item: `cmp` (which
        component), `ci` (which member of it) and `cinst` (which
        instance). All three questions get asked: "is this a component",
        "what should this member look like", "which copies move together".

     4. Updating is a re-stamp, and local edits to an instance are lost by
        it. That is what staying linked means. Detach, one menu row away,
        turns the instance into ordinary objects.

     5. Schema: `pres.components = {id:{name, w, h, items:[...]}}`. It is
        deck-level, so it rides in normPres, _as_presentations, the undo
        snapshot and DECK-FORMAT.md.

     6. What the clones share is `link` on the definition. Absent or 'look'
        is the contract above (the look and arrangement travel; each clone
        sits wherever it is put). 'place' is one spot on every slide (`x`,
        `y` on the definition), each clone with its own look. 'both' is
        everything. Following is live: every committed edit to a clone
        pushes from that clone (cmpFollowSel, called by markDirty). "Push"
        remains as the manual re-sync for older decks. A clone placed from
        another also gets that one's content (cmpSeed): the definition
        holds none, but one image across several slides needs the
        image. */
  function cmpStore(){
    if(!pres.components) pres.components={};
    return pres.components;
  }
  function cmpList(){
    var st=cmpStore();
    return Object.keys(st).map(function(id){
      return {id:id,name:(st[id]&&st[id].name)||'Component',
        n:((st[id]&&st[id].items)||[]).length};
    }).sort(function(a,b){
      return a.name.localeCompare(b.name);});
  }
  function nextCmpId(){
    var st=cmpStore(),n=1;
    while(st['c'+n]) n++;
    return 'c'+n;
  }
  /* the props a definition keeps: MATCH_PROPS minus the geometry, which
     is stored relatively instead. Content is not in MATCH_PROPS at all,
     which is the whole point (see the note above). */
  var CMP_SKIP={anch:1,x:1,y:1,w:1,h:1,x1:1,y1:1,x2:1,y2:1,mid:1};
  /* What the clones share, one switch at a time. The three kinds (look,
     place, both) are fixed bundles of these switches, so "the same colour,
     each its own words" or "the same rotation, each its own size" could
     not be expressed.

     `links` on the definition lists the switches that are on. A set with
     no `links` is an older deck, and its old `link` is read as the bundle
     it meant (cmpLinks). Each switch is a set of fields (CMP_FIELDS). The
     geometry is two of them, Size (width and height, and how the members
     of a set sit within it) and Position (one spot on every slide).
     Content is everything no switch and no tie names (CMP_OWN), so a new
     kind's words travel with no line of their own here. Crop, animation
     and content come from the clone that was changed rather than the
     definition, which holds no content. */
  var CMP_SWITCHES=[
    /* key       label              icon        what it carries */
    ['content', 'Content',          'doc',
     'The words, the picture or the figure itself'],
    ['text',    'Text style',       'textcase',
     'Font, size, colour, bold, italic, alignment and spacing'],
    ['fill',    'Fill and border',  'fill',
     'Fill, border, outline, shadow, opacity and picture corrections'],
    ['size',    'Size',             'width',
     'Width and height, and how a group sits together'],
    ['place',   'Position',         'locate',
     'One spot on every slide'],
    ['turn',    'Rotation',         'rotr',
     'How far each clone is turned, and whether it is flipped'],
    ['crop',    'Crop',             'crop',
     'How a picture or figure is cropped'],
    ['anim',    'Animation',        'appear',
     'How each clone arrives, leaves and moves']];
  var CMP_FIELDS={
    text:['size','font','b','i','u','strike','align','lh','pspace','paft',
      'ind','list','arc','color','txcol','txop','thead','grid','cols','ts',
      'chs','tol','tsh','tgl'],                            /* text effects */
    fill:['bg','bgc','bgcol','bgop','fill','fillc','grad','fp','op','blend','sw','dash','head',
      'tail','nohead','hsz','shadow','pfx','bdc','bw','bds'],   /* border */
    size:['curve','bend'],
    turn:['rot','flipH','flipV'],
    crop:['crop','win'],
    anim:['anim','out','outfx','after','motion','mo','focus',
      'paths']};                                                /* animation */
  /* the old Text style and Fill and border keys stay broad so an older
     deck keeps its meaning. New links can name the narrower idea. */
  var CMP_FINE_FIELDS={
    font:['font','b','i','u','strike'],
    textSize:['size'],textColor:['color','txcol'],textOpacity:['txop'],
    textFx:['chs','tol','tsh','tgl'],                      /* text effects */
    textAlign:['align'],
    textSpace:['lh','pspace','paft','ind','list','arc'],
    boxFill:['bg','bgc','bgcol','fill','fillc','grad','fp'],
    bgOpacity:['bgop'],border:['sw','dash','head','tail','nohead','hsz','bdc','bw',
      'bds'],
    opacity:['op','blend'],shadow:['shadow'],picture:['pfx']};
  /* never content: which set and member, ties and ids that name things on
     one slide, the per-object switches, and the geometry the Size and
     Position switches place. Nor a label: references point at one thing,
     and a clone kept in step is another. */
  var CMP_OWN=['k','cmp','ci','cinst','cap','capOf','grp','oid','fb','fbf',
    'fbm','tie','c1','c2','anch','hide','priv','hoh','name','fold','lock',
    'lkLock','sync','cr','cs','ct','cg','lockar','fh','fit','shape','adj',
    'x','y','w','h','x1','y1','x2','y2','mid','lid','lnk','lbl'];
  /* the look a definition keeps: MATCH_PROPS minus the geometry, plus the
     effects a look has gained since */
  var CMP_LOOK=MATCH_PROPS.filter(function(p){return !CMP_SKIP[p];})
    .concat(['shadow','pfx','flipH','flipV']);
  /* two fields mean a different thing on a line: its colour and its
     dash style are the line, not the words */
  function cmpGroupOf(p,k){
    if(p==='style') return k==='text'?'text':'fill';
    if(p==='color'&&(k==='arrow'||k==='draw')) return 'fill';
    for(var g in CMP_FIELDS)
      if(CMP_FIELDS[g].indexOf(p)>=0) return g;
    return '';
  }
  function cmpFineGroupOf(p,k){
    if(p==='style') return k==='text'?'font':'boxFill';
    if(p==='color'&&(k==='arrow'||k==='draw')) return 'border';
    for(var g in CMP_FINE_FIELDS)
      if(CMP_FINE_FIELDS[g].indexOf(p)>=0) return g;
    return '';
  }
  function cmpCarries(L,p,k){
    /* a shape's colour and dash belong to its outline, so a link of Fill
       and border, or of Border alone, carries them (as does Text style,
       which a shape's colour has always gone with) */
    if(k==='rect'&&(p==='color'||p==='style')&&(L.fill||L.border)) return true;
    var fine=cmpFineGroupOf(p,k),broad=cmpGroupOf(p,k);
    return !!((fine&&L[fine])||(broad&&L[broad]));
  }
  /* the old kinds, read as the switches they stand for */
  function cmpLinks(def){
    var on={};
    if(def&&Array.isArray(def.links)){
      def.links.forEach(function(k){on[k]=true;});
      return on;
    }
    var l=def&&def.link;
    if(l!=='place'){on.text=true;on.fill=true;on.turn=true;}
    if(l==='place'||l==='both') on.place=true;
    on.size=true;
    return on;
  }
  function cmpHasPlace(def){return !!cmpLinks(def).place;}
  /* Clones share what a link carries, with the same options as matching.
     The ten rows of the Link pop-up, with one set's stored keys under
     them: Size is Width and Height both, and Position is Left edges and
     Top edges both, the one spot. Any other edge or a single size is
     stored as itself, and every clone takes it from the clone that
     changed (cmpSyncAll, by lnkApply: the sum a link does). */
  var CMP_EDGES=['w','h','x','xc','xr','y','yc','yb'];
  function cmpTypesOf(def){
    var L=cmpLinks(def),out=[];
    Object.keys(L).forEach(function(k){
      if(!L[k]) return;
      if(k==='size') out.push('w','h');
      else if(k==='place') out.push('x','y');
      else out.push(k);
    });
    return out;
  }
  /* the grid's rows as a set stores them (a copy not made yet is
     remembered the same way) */
  function cmpTypesStore(keys){
    var has=function(k){return keys.indexOf(k)>=0;};
    var out=keys.filter(function(k){
      return !((k==='w'||k==='h')&&has('w')&&has('h'))
        &&!((k==='x'||k==='y')&&has('x')&&has('y'));});
    if(has('w')&&has('h')) out.push('size');
    if(has('x')&&has('y')) out.push('place');
    return out;
  }
  function cmpTypesSet(id,keys,si,inst){
    return cmpSetLinks(id,cmpTypesStore(keys),si,inst);
  }
  /* the pop-up, for the clone selected */
  function cmpShareOpen(btn){
    var a=cmpSelInst(); if(!a) return;
    var r=btn.getBoundingClientRect();
    lnkCloneMenu({id:a.cmp,si:cur,a:{inst:a.cinst}},r.left,r.bottom);
  }
  /* the bundles, one click each where a set is made: the original three,
     and the two the switches make possible */
  var CMP_PRESETS=[
    ['look','Same look',['text','fill','size','turn'],
     'Colour, size, type and arrangement follow; each clone keeps its '
     +'own words and sits wherever you put it'],
    ['style','Same style only',['text','fill'],
     'Text style, fill and border follow; each clone keeps its own '
     +'words, size and spot'],
    ['place','Same place',['size','place'],
     'One spot on every slide \u2014 move or resize one and they all '
     +'go; each keeps its own look'],
    ['both','Same look and place',['text','fill','size','place','turn'],
     'Look, size and spot follow; each clone keeps its own words'],
    ['all','Exactly the same',CMP_SWITCHES.map(function(s){return s[0];}),
     'Everything follows, words too']];
  function cmpPresetKeys(link){
    if(Array.isArray(link)) return link.slice();
    for(var i=0;i<CMP_PRESETS.length;i++)
      if(CMP_PRESETS[i][0]===link) return CMP_PRESETS[i][2].slice();
    return CMP_PRESETS[0][2].slice();
  }
  /* which bundle a set's switches are, if they are one */
  function cmpPresetOf(def){
    var L=cmpLinks(def);
    var on=CMP_SWITCHES.map(function(s){return s[0];})
      .filter(function(k){return L[k];}).join(',');
    for(var i=0;i<CMP_PRESETS.length;i++){
      var p=CMP_PRESETS[i][2];
      if(CMP_SWITCHES.map(function(s){return s[0];})
         .filter(function(k){return p.indexOf(k)>=0;}).join(',')===on)
        return CMP_PRESETS[i][0];
    }
    return '';
  }
  function cmpLookOf(a){
    var props={};
    CMP_LOOK.forEach(function(p){
      if(a[p]!==undefined)
        props[p]=(typeof a[p]==='object'&&a[p])?deep(a[p]):a[p];
    });
    return props;
  }
  function cmpCopyField(from,to,p){
    if(from[p]===undefined) delete to[p];
    else to[p]=(typeof from[p]==='object'&&from[p])?deep(from[p]):from[p];
  }
  /* One clone takes what is linked. `it` is the definition's member (the
     look), `src` the same member of the clone that changed (content, crop,
     animation), L the switches. Geometry is the caller's. A look field the
     model does not have is removed, so unbolding one clone unbolds them
     all. Two exceptions: a named style (no name on the model leaves the
     clone's own) and an old deck's box-wide list, which a box's paragraphs
     now carry. nextOrd gives this clone's slide a fresh build step: each
     clone keeps its own place in its own slide's order and takes only how
     it arrives. */
  function cmpCarry(a,it,src,L,nextOrd,loose){
    /* a shape typed in is a text box that wears it: a clone linked in its
       content becomes one too (or a shape again), and one that is not
       takes the look as it keeps it */
    if(src&&src!==a&&src.k!==a.k&&isShp(src)&&isShp(a)){
      if(L.content) shpKind(a,src);
      if(src.k!==a.k){
        var sx=shpAs(src,a);
        it={k:a.k,props:cmpLookOf(sx),shape:it&&it.shape,adj:it&&it.adj};
        src=sx;
      }
    }
    var props=(it&&it.props)||{};
    CMP_LOOK.forEach(function(p){
      if(!cmpCarries(L,p,a.k)) return;
      if(props[p]!==undefined)
        a[p]=(typeof props[p]==='object'&&props[p])?deep(props[p]):props[p];
      else if(!(p==='style'&&a.k==='text')&&p!=='list') delete a[p];
    });
    if((L.fill||L.boxFill)&&it&&!loose){
      if(it.shape) a.shape=it.shape;
      else if(a.k==='rect') delete a.shape;
      else if(isShapeText(a)) a.shape='rect';
      if(isShp(a)){if(it.adj) a.adj=deep(it.adj); else delete a.adj;}
    }
    if(!src||src===a) return;
    if(L.crop) CMP_FIELDS.crop.forEach(function(p){cmpCopyField(src,a,p);});
    if(L.anim){
      ['after','motion','mo','focus'].forEach(function(p){
        cmpCopyField(src,a,p);});
      if(src.anim){
        var ord=a.anim&&a.anim.order;
        a.anim=deep(src.anim);
        a.anim.order=(ord!=null)?ord:nextOrd();
      } else delete a.anim;
      /* the way it leaves is the source's, the click its own */
      var goes=animOut(a),aft=animOut(src)!=null;
      animStays(a);
      if(aft){
        if(src.outfx) a.outfx=deep(src.outfx);
        animOutPut(a,goes!=null?goes:nextOrd());
      }
      /* its paths, each on the click the clone's own was on; a move that
         brings it in is on its entrance's. Those moved together are, in
         each clone, a group of their own. */
      if(Array.isArray(src.paths)&&src.paths.length){
        var mine=Array.isArray(a.paths)?a.paths:[];
        a.paths=deep(src.paths);
        a.paths.forEach(function(p,j){
          p.at=(p.in&&a.anim)?a.anim.order
            :(mine[j]&&typeof mine[j].at==='number')?mine[j].at:nextOrd();
          if(p.g) p.g=String(p.g).split('~')[0]+'~'+(a.cinst||'');});
      } else delete a.paths;
    }
    if(L.content){
      var keys={};
      Object.keys(src).concat(Object.keys(a)).forEach(function(p){
        keys[p]=1;});
      Object.keys(keys).forEach(function(p){
        if(CMP_OWN.indexOf(p)>=0||cmpGroupOf(p,a.k)) return;
        cmpCopyField(src,a,p);
      });
    }
  }
  /* Position without Size: the clone keeps its own sizes and moves as
     one piece to the shared spot */
  function cmpShift(a,dx,dy){
    if(!dx&&!dy) return;
    if(a.k==='arrow'){
      a.x1+=dx;a.x2+=dx;a.y1+=dy;a.y2+=dy;
      if(Array.isArray(a.mid)) a.mid=a.mid.map(function(m){
        return [m[0]+dx,m[1]+dy];});
    } else {a.x=(a.x||0)+dx;a.y=(a.y||0)+dy;}
  }
  /* opts.quiet leaves the history entry and the render to the caller (Add
     a clone makes the set and its clone as one step). opts.loose marks
     linked objects, whose members began as different objects: the
     definition's shape is not theirs to take. */
  function cmpDefine(name,idxs,link,opts){
    opts=opts||{};
    var s2=pres.slides[cur];
    if(!s2||!idxs.length) return null;
    var layer=stage.querySelector('.annot-layer');
    var boxes=[];
    idxs.forEach(function(i){
      var r=annotRectPct(layer,s2,i);
      if(r) boxes.push({i:i,r:r});
    });
    if(!boxes.length) return null;
    var bb={l:1e9,t:1e9,r:-1e9,b:-1e9};
    boxes.forEach(function(x){
      bb.l=Math.min(bb.l,x.r.l);bb.t=Math.min(bb.t,x.r.t);
      bb.r=Math.max(bb.r,x.r.r);bb.b=Math.max(bb.b,x.r.b);});
    var W=Math.max(0.01,bb.r-bb.l),H=Math.max(0.01,bb.b-bb.t);
    var items=boxes.map(function(x){
      var a=lineDrawn(layer,s2,s2.annots[x.i],x.i);
      var it={k:a.k,props:cmpLookOf(a)};
      if(a.k==='arrow'){
        it.rel={x1:(a.x1-bb.l)/W,y1:(a.y1-bb.t)/H,
                x2:(a.x2-bb.l)/W,y2:(a.y2-bb.t)/H};
        if(Array.isArray(a.mid)) it.rel.mid=a.mid.map(function(m){
          return [(m[0]-bb.l)/W,(m[1]-bb.t)/H];});
      } else {
        it.rel={x:(x.r.l-bb.l)/W,y:(x.r.t-bb.t)/H,
                w:(x.r.r-x.r.l)/W,h:(x.r.b-x.r.t)/H};
      }
      /* the SHAPE of a shape is what it is, not how it is laid out, and
         MATCH_PROPS excludes it for that reason — but a component that
         forgot its members were stars would be useless */
      if(a.shape) it.shape=a.shape;
      if(a.adj) it.adj=deep(a.adj);   /* a shape with words in it */
      if(a.nohead) it.nohead=a.nohead;
      return it;
    });
    /* the tie, as a relation between members. `cap`/`capOf` are not in
       MATCH_PROPS and must not be: they are deck-wide ids, not a look.
       Without this a component made from a figure and its caption would
       lose the tie. */
    var capMember={};
    boxes.forEach(function(x,n){
      var a=s2.annots[x.i];
      if(a&&a.cap) capMember[a.cap]=n;
    });
    boxes.forEach(function(x,n){
      var a=s2.annots[x.i];
      if(!a||!a.capOf) return;
      var fn=capMember[a.capOf];
      if(fn!=null&&fn!==n) items[n].capOfIdx=fn;
    });
    var id=nextCmpId();
    /* a set made now stores its switches; `link` is an older deck's */
    var def={name:name||'Component',w:W,h:H,items:items,
      links:cmpPresetKeys(link)};
    if(opts.loose) def.loose=1;
    /* a place-linked set remembers the spot */
    if(cmpHasPlace(def)){def.x=bb.l;def.y=bb.t;}
    cmpStore()[id]=def;
    cmpDoorSync();   /* the Clone... entry wakes with the first set */
    /* the objects you defined it from become its first instance, so the
       thing you were looking at is a component now rather than a copy of
       one sitting beside it */
    var inst=nextCinst();
    boxes.forEach(function(x,n){
      var a=s2.annots[x.i];
      a.cmp=id;a.ci=n;a.cinst=inst;
    });
    if(opts.quiet) return id;
    markDirty();
    var l=stage.querySelector('.annot-layer');
    if(l){renderAnnots(l,s2);paintSel(l);}
    return id;
  }
  var cinstSeq=0;
  function nextCinst(){
    cinstSeq++;
    return 'i'+cinstSeq+Math.random().toString(36).slice(2,5);
  }
  /* ---- Masters ----
     A master is a named look that slides inherit live: a background and
     one furniture component, resolved at render time and never stamped, so
     changing the master updates every slide wearing it on its next paint.
     It is not a rebuilt component: a component is reusable content with
     instance identity (cmp/ci/cinst, push/detach), while a master is
     slide-level inheritance. Its furniture is a component, so editing it
     uses the existing component actions: edit a placed instance and push
     the look.
     pres.masters = {id: {name, bg, cmp, pos}}; sl.mast = id. */
  function mastStore(){
    if(!pres.masters) pres.masters={};
    return pres.masters;
  }
  function mastOf(s2){
    var id=s2&&s2.mast;
    return (id&&pres.masters&&pres.masters[id])||null;
  }
  function nextMastId(){
    var st=mastStore(),n=1;
    while(st['m'+n]) n++;
    return 'm'+n;
  }
  /* the furniture as a throwaway slide: the component's items
     materialised at the master's corner, with no instance identity --
     this is a rendering of the definition, not an instance of it */
  /* A master has seven spots (top and bottom, centred, join the corners and
     the middle) and a second piece: m.cmp2 at m.pos2 is drawn as well, so
     a logo in a corner and a footer band along the bottom are one
     master. */
  /* What a piece shows: a clone set's definition holds no words and no
     picture, so a master draws those of the set's first clone. Each item
     keeps a copy of them (`own`) for when the clones have been deleted
     from the slides: the usual end of a logo made for a master. */
  function mastContent(cid,def){
    var g=cmpInstances(cid)[0],by=[];
    if(g) g.idxs.forEach(function(i){
      var a=pres.slides[g.si].annots[i];by[a.ci]=a;});
    return (def.items||[]).map(function(it,n){
      var from=by[n]||it.own;
      if(!from) return {k:it.k};
      /* a picture's bytes are shared, not copied for every slide drawn */
      var a=cmpSeed(Object.assign({},from,{src:''}),it);
      if(from.src) a.src=from.src; else delete a.src;
      return a;});
  }
  /* kept with each step (histPush), and before a clone is unlinked */
  function mastKeep(){
    var ms=(pres&&pres.masters)||{};
    Object.keys(ms).forEach(function(k){
      [ms[k].cmp,ms[k].cmp2].forEach(function(cid){
        var def=cid&&cmpStore()[cid];
        if(!def||!cmpInstances(cid).length) return;
        var got=mastContent(cid,def);
        (def.items||[]).forEach(function(it,n){
          if(JSON.stringify(it.own)!==JSON.stringify(got[n])) it.own=got[n];
        });
      });
    });
  }
  function mastPlace(s2,cid,pos){
    var def=cid&&cmpStore()[cid]; if(!def) return;
    var own=mastContent(cid,def);
    var W=def.w||20,H=def.h||20;pos=pos||'c';
    var ox=(pos==='tl'||pos==='bl')?3
      :(pos==='tr'||pos==='br')?(97-W):(50-W/2);
    var oy=(pos==='tl'||pos==='tr'||pos==='tc')?3
      :(pos==='bl'||pos==='br'||pos==='bc')?(97-H):(50-H/2);
    (def.items||[]).forEach(function(it,n){
      var a=own[n];
      Object.keys(it.props||{}).forEach(function(p){
        a[p]=(typeof it.props[p]==='object'&&it.props[p])
          ?deep(it.props[p]):it.props[p];});
      if(it.shape) a.shape=it.shape;
      if(it.adj) a.adj=deep(it.adj);
      if(it.nohead) a.nohead=it.nohead;
      cmpPlaceOne(a,it,ox,oy,W,H);
      s2.annots.push(a);
    });
  }
  function mastSynth(m){
    if(!m) return null;
    var s2={annots:[]};
    mastPlace(s2,m.cmp,m.pos);
    mastPlace(s2,m.cmp2,m.pos2);
    return s2.annots.length?s2:null;
  }
  function mastClose(){
    var p=$('#mast-panel');
    if(p){if(!p.hidden) overlayHide(p); p.remove();}
    document.removeEventListener('keydown',mastKey,true);
  }
  function mastKey(e){
    if(e.key!=='Escape') return;
    if(!$('#mast-panel')) return;
    e.preventDefault();e.stopPropagation();mastClose();
  }
  function mastRepaint(){
    markDirty();renderSlide();renderFilm();
  }
  function openMasters(){
    mastClose();
    var p=document.createElement('div');
    p.className='sh-menu mast-panel';p.id='mast-panel';
    var head=menuHead(p,'slide master');
    /* what a master is, behind the heading's "?" */
    head.appendChild(qBtn('A background and objects (a logo, a footer) drawn behind every slide that uses it. Change the master and they all follow.',
      'Slide master'));
    var x=document.createElement('button');
    x.className='dbtn dc-icon rd-close';x.type='button';
    x.setAttribute('aria-label','Close');x.title='Close';
    x.innerHTML=bic('exit')||'\u2715';
    x.addEventListener('click',function(e){e.stopPropagation();
      mastClose();});
    head.appendChild(x);
    var body=document.createElement('div');
    p.appendChild(body);
    function act(label,title,fn){
      var b=document.createElement('button');
      b.className='dbtn mast-row';b.type='button';
      b.textContent=label;if(title) b.title=title;
      b.addEventListener('click',function(e){e.stopPropagation();fn();});
      return b;
    }
    function render(){
      body.innerHTML='';
      var st=mastStore();
      var s2=pres.slides[cur];
      var state=document.createElement('div');state.className='rd-state';
      var cm=mastOf(s2);
      /* with none made yet, the panel says what a master is */
      state.textContent=!Object.keys(st).length
        ?'A slide master is a background, logo or footer drawn behind '
          +'every slide that uses it.'
        :'This slide uses '+(cm?'\u201c'+(cm.name||'a master')+'\u201d'
          :'no slide master');
      body.appendChild(state);
      Object.keys(st).forEach(function(id){
        var m=st[id];
        var h=document.createElement('div');h.className='mast-name';
        h.textContent=m.name||'Master';
        body.appendChild(h);
        /* The choices are shown in full. The background is the Design
           tab's own swatch row (bgChips, Auto = the deck's page). The
           furniture is a run of the deck's clone sets as pressed options,
           or one line saying there are none and where to make one. The
           corner is five pressed options in one run. */
        var lab=document.createElement('div');lab.className='mast-lab';
        lab.textContent='background';
        body.appendChild(lab);
        var chips=document.createElement('div');chips.className='mast-chips';
        bgChips(chips,m.bg||'',function(v){
          if(v) m.bg=v; else delete m.bg;
          mastRepaint();render();
        },true);
        body.appendChild(chips);
        var cl=cmpList();
        var lab2=document.createElement('div');lab2.className='mast-lab';
        lab2.textContent='objects behind the slide';
        body.appendChild(lab2);
        var run=document.createElement('div');run.className='mast-run';
        function opt(host,label,on,tip,fn){
          var b=document.createElement('button');
          b.type='button';b.className='dbtn mast-opt';
          b.textContent=label;if(tip) b.title=tip;
          b.setAttribute('aria-pressed',on?'true':'false');
          b.addEventListener('click',function(e){e.stopPropagation();fn();});
          host.appendChild(b);
          return b;
        }
        opt(run,'None',!m.cmp,'Nothing behind the slides',
          function(){delete m.cmp;mastRepaint();render();});
        cl.forEach(function(c){
          opt(run,c.name,m.cmp===c.id,c.n+(c.n===1?' thing':' things'),
            function(){m.cmp=c.id;mastKeep();mastRepaint();render();});
        });
        body.appendChild(run);
        if(!cl.length){
          var none=document.createElement('div');none.className='rd-state';
          none.textContent='Clone an object to use it here';
          body.appendChild(none);
        }
        /* top and bottom, centred, too */
        var POS=[['c','centre'],['tl','top left'],['tc','top, centred'],
          ['tr','top right'],['bl','bottom left'],['bc','bottom, centred'],
          ['br','bottom right']];
        if(m.cmp){
          var lab3=document.createElement('div');lab3.className='mast-lab';
          lab3.textContent='where it sits';
          body.appendChild(lab3);
          var run2=document.createElement('div');run2.className='mast-run';
          POS.forEach(function(q){
            opt(run2,q[1],(m.pos||'c')===q[0],'',function(){
              m.pos=q[0];mastRepaint();render();});
          });
          body.appendChild(run2);
          /* and a second piece, in a spot of its own */
          if(cl.length){
            var lab4=document.createElement('div');lab4.className='mast-lab';
            lab4.textContent='and a second piece \u2014 a logo and a footer, '
              +'say';
            body.appendChild(lab4);
            var run3=document.createElement('div');run3.className='mast-run';
            opt(run3,'None',!m.cmp2,'Only the first piece',
              function(){delete m.cmp2;delete m.pos2;mastRepaint();render();});
            cl.forEach(function(c){
              opt(run3,c.name,m.cmp2===c.id,c.n+(c.n===1?' thing':' things'),
                function(){m.cmp2=c.id;if(!m.pos2) m.pos2='bc';mastKeep();
                  mastRepaint();render();});
            });
            body.appendChild(run3);
            if(m.cmp2){
              var run4=document.createElement('div');run4.className='mast-run';
              POS.forEach(function(q){
                opt(run4,q[1],(m.pos2||'bc')===q[0],'',function(){
                  m.pos2=q[0];mastRepaint();render();});
              });
              body.appendChild(run4);
            }
          }
        }
        body.appendChild(act('Use on this slide','',
          function(){
            var s3=pres.slides[cur]; if(!s3) return;
            s3.mast=id;mastRepaint();render();
            toast('\u201c'+(m.name||'Master')+'\u201d on this slide');
          }));
        if((pres.slides[cur]||{}).sec)
          body.appendChild(act('Use on this section',
          'Every slide in this slide\u2019s section',
          function(){
            var s3=pres.slides[cur]; if(!s3) return;
            var n=0;
            (pres.slides||[]).forEach(function(q){
              if((q.sec||'')===(s3.sec||'')){q.mast=id;n++;}});
            mastRepaint();render();
            toast((n===1?'1 slide now uses':n+' slides now use')+' \u201c'
              +(m.name||'Master')+'\u201d');
          }));
        body.appendChild(act('Use on every slide','',
          function(){
            (pres.slides||[]).forEach(function(q){q.mast=id;});
            mastRepaint();render();
            toast('Every slide now uses \u201c'
              +(m.name||'Master')+'\u201d');
          }));
        body.appendChild(act('Delete this master',
          'Slides that use it keep their own content; the master\u2019s '
            +'background and pieces go',
          function(){
            delete mastStore()[id];
            (pres.slides||[]).forEach(function(q){
              if(q.mast===id) delete q.mast;});
            mastRepaint();render();
          }));
      });
      if(cm){
        body.appendChild(act('Take the master off this slide','',
          function(){
            var s3=pres.slides[cur];
            if(s3) delete s3.mast;
            mastRepaint();render();
          }));
      }
      var nb=document.createElement('button');
      nb.className='dbtn mast-new';nb.type='button';
      nb.innerHTML=(bic('inherit')||'')+' New master';
      nb.addEventListener('click',function(e){
        e.stopPropagation();
        askText({title:'New slide master',label:'Call this master',
          placeholder:'like \u201cSection divider\u201d or \u201cBranded\u201d',
          value:'',ok:'Make it',blank:true},function(nm){
        if(nm===null) return;
        var id=nextMastId();
        mastStore()[id]={name:nm.trim()||('Master '+id.slice(1))};
        markDirty();render();
        });
      });
      body.appendChild(nb);
    }
    render();
    /* on the overlay stack, inside the editor's layer, so Escape and an
       outside click close it like every other menu */
    ((typeof deckEl!=='undefined'&&deckEl)||document.body).appendChild(p);
    p.hidden=true;
    overlayShow($('#dsg-masters'),p);
    if(typeof floatBelowRibbon==='function') floatBelowRibbon(p);
    new MutationObserver(function(){
      if(p.hidden&&p.parentNode) p.remove();
    }).observe(p,{attributes:true,attributeFilter:['hidden']});
  }
  window.SemDeckMasters=openMasters;
  /* A clone has content. The definition holds a look and an arrangement,
     never content, so a clone placed from the definition alone would be an
     empty picture or a box with no words. The content is copied from an
     instance (the one being added from, else the first). Ties and ids that
     name things on that instance's slide do not come along: the caption tie
     is re-minted below, and a build order, flip-book tie or an arrow's
     attached end would point at unrelated objects. The label is not copied
     either, or an equation and its clone would share one name. */
  var CMP_NOT_COPIED=['cmp','ci','cinst','cap','capOf','grp','oid','anim',
    'outfx','focus','paths',
    'fb','fbf','fbm','tie','c1','c2','anch','hide','lid','lnk','lbl'];
  function cmpSeed(src,it){
    var a=src?deep(src.stp?stpBare(src):src):{};
    refStripEq(a,function(){return true;});   /* numbered, unlabelled */
    CMP_NOT_COPIED.forEach(function(p){delete a[p];});
    if(typeof a.out==='number') delete a.out;
    /* a linked set's members may be different kinds; a clone is the kind
       of the one it was added from */
    a.k=(src&&src.k)||it.k;
    return a;
  }
  /* si: the slide to place on (default: this one). from: {si,inst},
     the clone whose content the new one starts with. quiet: no
     history entry and no render -- the caller placing on many slides
     does both once. */
  function cmpPlace(id,at,si,from,quiet){
    var def=cmpStore()[id]; if(!def) return 0;
    if(si==null) si=cur;
    var s2=pres.slides[si]; if(!s2) return 0;
    s2.annots=s2.annots||[];
    var W=def.w||20,H=def.h||20,ox,oy;
    if(cmpHasPlace(def)&&def.x!=null){ox=def.x;oy=def.y||0;}   /* a place-linked set uses its remembered spot */
    else {
      ox=(at?at.x:50)-W/2;oy=(at?at.y:50)-H/2;
      ox=pageKeep(ox,0,100-W);
      oy=pageKeep(oy,0,100-H);
    }
    var src=from||cmpInstances(id)[0]||null,srcBy={};
    if(src){
      var ss=(pres.slides||[])[src.si];
      ((ss&&ss.annots)||[]).forEach(function(x){
        if(x&&x.cmp===id&&x.cinst===src.inst) srcBy[x.ci]=x;});
    }
    var inst=nextCinst(),made=[];
    var animOn=!!cmpLinks(def).anim;   /* whether the animation switch is on */
    (def.items||[]).forEach(function(it,n){
      var a=cmpSeed(srcBy[n],it);
      a.cmp=id;a.ci=n;a.cinst=inst;
      Object.keys(it.props||{}).forEach(function(p){
        a[p]=(typeof it.props[p]==='object'&&it.props[p])
          ?deep(it.props[p]):it.props[p];});
      if(it.shape&&!def.loose) a.shape=it.shape;
      if(it.adj&&!def.loose) a.adj=deep(it.adj);
      if(it.nohead&&!def.loose) a.nohead=it.nohead;
      if(animOn&&srcBy[n]) cmpCarry(a,null,srcBy[n],{anim:true},
        function(){return nextAnimOrder(s2);});
      cmpPlaceOne(a,it,ox,oy,W,H);
      s2.annots.push(a);made.push(s2.annots.length-1);
    });
    if(!made.length) return 0;
    /* Re-tie with an id of this instance's own. The definition records
       "member 3 is the caption of member 1" rather than a `cap` id, because
       an id in a definition would give every instance the same one. The
       pair is minted fresh per placement. */
    var caps={};
    (def.items||[]).forEach(function(it,n){
      if(it.capOfIdx==null) return;
      var fa=s2.annots[made[it.capOfIdx]],ca=s2.annots[made[n]];
      if(!fa||!ca) return;
      if(!caps[it.capOfIdx]){
        if(!fa.cap) fa.cap=figId();
        caps[it.capOfIdx]=fa.cap;
      }
      ca.capOf=caps[it.capOfIdx];
    });
    if(quiet) return made.length;
    markDirty();
    if(si===cur){
      var l=stage.querySelector('.annot-layer');
      if(l){renderAnnots(l,s2);selectMany(l,made);}
    }
    return made.length;
  }
  /* the slides with no clone of this set yet */
  function cmpFreeSlides(id){
    var has={};
    cmpInstances(id).forEach(function(g){has[g.si]=1;});
    var out=[];
    (pres.slides||[]).forEach(function(_,si){if(!has[si]) out.push(si);});
    return out;
  }
  /* one clone's box, in page percent, from the model (no layer needed:
     the instance may be on another slide) */
  function cmpInstBox(si,id,inst){
    var sl=(pres.slides||[])[si]; if(!sl) return null;
    var bb={l:1e9,t:1e9,r:-1e9,b:-1e9},any=false;
    (sl.annots||[]).forEach(function(a){
      if(!a||a.cmp!==id||a.cinst!==inst) return;
      var r=(a.k==='arrow')
        ?{l:Math.min(a.x1,a.x2),r:Math.max(a.x1,a.x2),
          t:Math.min(a.y1,a.y2),b:Math.max(a.y1,a.y2)}
        :{l:a.x||0,t:a.y||0,r:(a.x||0)+(a.w||0),b:(a.y||0)+(a.h||0)};
      bb.l=Math.min(bb.l,r.l);bb.t=Math.min(bb.t,r.t);
      bb.r=Math.max(bb.r,r.r);bb.b=Math.max(bb.b,r.b);any=true;
    });
    return any?bb:null;
  }
  /* The middle a clone of the set is placed by, so that its top left
     corner is at (l, t). The set's own size counts, as a text box's height
     is measured and not stored. */
  function cmpMid(def,l,t){
    return {x:l+(def.w||20)/2,y:t+(def.h||20)/2};
  }
  /* Where a second clone goes on this slide: beside the first, on the
     right, else on the left, below or above, wherever it fits on the page
     and is clear of the set's other clones, and of everything else there if
     one of those is. With no such room it goes over the first, a little
     offset. */
  function cmpBeside(id,def,bb){
    var W=def.w||20,H=def.h||20,gap=2;
    var taken=cmpInstances(id).filter(function(g){return g.si===cur;})
      .map(function(g){return cmpInstBox(cur,id,g.inst);}).filter(Boolean);
    var spots=[[bb.l+W+gap,bb.t],[bb.l-W-gap,bb.t],
      [bb.l,bb.t+H+gap],[bb.l,bb.t-H-gap]].filter(function(p){
      return p[0]>=0&&p[1]>=0&&p[0]+W<=100&&p[1]+H<=100
        &&!taken.some(function(b){
          return p[0]<b.l+W&&p[0]+W>b.l&&p[1]<b.t+H&&p[1]+H>b.t;});});
    /* the slide's other objects, as drawn */
    var l=stage.querySelector('.annot-layer'),
      o=l&&l.getBoundingClientRect(),busy=[];
    if(o&&o.width) l.querySelectorAll('.an-item').forEach(function(el){
      var a=pres.slides[cur].annots[+el.dataset.idx];
      if(!a||a.cmp===id) return;
      var r=el.getBoundingClientRect();
      busy.push([(r.left-o.left)/o.width*100,(r.top-o.top)/o.height*100,
        (r.right-o.left)/o.width*100,(r.bottom-o.top)/o.height*100]);});
    var free=spots.filter(function(p){return !busy.some(function(b){
      return p[0]<b[2]&&p[0]+W>b[0]&&p[1]<b[3]&&p[1]+H>b[1];});});
    var at=free[0]||spots[0];
    if(at) return cmpMid(def,at[0],at[1]);
    var off=(typeof CLONE_OFF==='number')?CLONE_OFF:3;
    return cmpMid(def,bb.l+off,bb.t+off);
  }
  /* Places more clones in one go. 'here' is a second one on this slide,
     beside the first. 'every' and 'after' put one on each slide that has none
     yet, in the same spot as the one being added from. One history entry
     covers all of them. Every other `where` (CMP_WHERE) is the same loop
     over the slides cmpWhereSlides picks; `list` is the typed slide numbers
     for 'list'. */
  function cmpPlaceMany(id,where,from,list){
    var def=cmpStore()[id]; if(!def) return 0;
    var bb=cmpInstBox(from.si,id,from.inst);
    var at=bb?cmpMid(def,bb.l,bb.t):null;
    var n=0,made=[];
    if(where==='here'){
      var at2=bb?cmpBeside(id,def,bb):null;
      var k=cmpPlace(id,at2,cur,from,true);
      if(k){n=1;var s2=pres.slides[cur];
        for(var j=s2.annots.length-k;j<s2.annots.length;j++) made.push(j);}
    } else {
      cmpWhereSlides(cmpFreeSlides(id),where,list).forEach(function(si){
        if(cmpPlace(id,at,si,from,true)) n++;
      });
    }
    if(!n) return 0;
    markDirty();refresh();
    if(made.length){
      var l=stage.querySelector('.annot-layer');
      if(l) selectMany(l,made);
    }
    return n;
  }
  /* Changes what this set shares after the fact. `keys` is the switches to
     leave on, a preset's name or a list. A switch that comes on takes its
     value from the clone being edited, and every other clone matches it
     now. A switch that goes off changes nothing: each clone keeps what it
     has. */
  function cmpSetLinks(id,keys,si,inst){
    var def=cmpStore()[id]; if(!def) return 0;
    var was=cmpLinks(def);
    keys=cmpPresetKeys(keys);
    def.links=CMP_LINKABLE.filter(function(k){return keys.indexOf(k)>=0;});
    delete def.link;
    if(!cmpHasPlace(def)){delete def.x;delete def.y;}
    var gained=def.links.some(function(k){return !was[k];});
    var n=gained?stpBareFor(function(){
      return cmpPush(id,si,inst,true);}):0;
    markDirty();
    if(typeof showFmt==='function') showFmt();
    return n;
  }
  /* toggles one switch, from the ribbon, for the selected clone */
  function cmpToggleLink(key){
    var s=pres.slides[cur],a=annotByIdx(s,selAnnot);
    var def=a&&a.cmp&&a.cinst&&cmpStore()[a.cmp];
    if(!def) return;
    var sw=null;
    CMP_SWITCHES.forEach(function(r){if(r[0]===key) sw=r;});
    if(!sw) return;
    var L=cmpLinks(def),on=!L[key];
    L[key]=on;
    var others=cmpInstances(a.cmp).length-1;
    cmpSetLinks(a.cmp,Object.keys(L).filter(function(k){return L[k];}),
      cur,a.cinst);
    toast(on
      ?(sw[1]+' linked \u2014 '+(others>0?('the other '+(others===1
        ?'clone matches':(others+' clones match'))+' this one now')
        :'no other clones yet'))
      :(sw[1]+' unlinked \u2014 each clone keeps its own from now on'));
  }
  /* the Object tab's switches, pressed for what this set shares */
  function cmpLinkBarSync(a){
    var def=a&&a.cmp&&a.cinst&&cmpStore()[a.cmp];
    var L=def?cmpLinks(def):{};
    var pic=!!def&&(def.items||[]).some(function(it){
      return it.k==='image'||it.k==='cell';});
    CMP_SWITCHES.forEach(function(r){
      var b=$('#fmt-lk-'+r[0]); if(!b) return;
      if(b.hidden!==!def) b.hidden=!def;
      if(!def) return;
      var on=!!L[r[0]],off=(r[0]==='crop'&&!pic)
        ||(r[0]==='content'&&!!def.loose);
      /* either of these is any of its rows */
      if(r[0]==='size') on=on||!!L.w||!!L.h;
      if(r[0]==='place') on=on||['x','xc','xr','y','yc','yb'].some(
        function(k){return L[k];});
      b.setAttribute('aria-pressed',on?'true':'false');
      b.disabled=off;
      b.title=(off&&r[0]==='content')
        ?'Linked objects each keep their own content'
        :off?('Crop: this set has no picture or figure to crop')
        :(r[0]==='size')?'Width, height: which the clones share'
        :(r[0]==='place')?'Which edge or centre the clones line up on'
        :(r[1]+(on?' is linked: ':' is not linked: ')+r[3].charAt(0)
          .toLowerCase()+r[3].slice(1)+(on
          ?'. Click to let each clone keep its own.'
          :'. Click to share it with every clone.'));
    });
    /* folded, the button says what is linked (data-say): the ribbon's own
       readout takes one pressed button per control */
    var g=$('.rbn-clonelinks'); if(!g||!def) return;
    /* linked objects are a set too, and say so */
    var gl=g.querySelector('.rbn-lab'),gw=def.loose?'Linked objects share'
      :'Clones share';
    if(gl&&gl.textContent!==gw) gl.textContent=gw;
    var names=CMP_SWITCHES.filter(function(r){return L[r[0]];})
      .map(function(r){return r[1];});
    var say=!names.length?'Nothing linked'
      :names.length<=2?names.join(', ')
      :names.length===CMP_SWITCHES.length?'All linked'
      :(names.length+' linked');
    if(g.getAttribute('data-say')!==say) g.setAttribute('data-say',say);
  }
  /* Live following. markDirty calls this on every committed edit: a clone
     in the selection pushes to its clones before the history entry and the
     draft are written, so both hold the synced deck. Guarded, because the
     push repaints and a repaint may commit. */
  var cmpFollowing=false;
  function cmpFollowSel(){
    if(cmpFollowing||mode!=='edit') return;
    var s=pres.slides[cur]; if(!s) return;
    var seen={};
    selIdxs().forEach(function(i){
      var a=(s.annots||[])[i];
      if(!a||!a.cmp||!a.cinst) return;
      var key=a.cmp+'|'+a.cinst;
      if(seen[key]||!cmpStore()[a.cmp]) return;
      seen[key]=1;
      cmpFollowing=true;
      /* what the clones take is the object, not the step it is at */
      try{stpBareFor(function(){cmpPush(a.cmp,cur,a.cinst,true);});}
      finally{cmpFollowing=false;}
    });
  }
  /* the repaint a quiet sync does: the same layer refilled, never a new
     one -- callers of markDirty hold the layer they are about to paint
     the selection on -- and the film strip, which shows other slides */
  function cmpRepaint(onCur){
    if(onCur){
      var l=stage.querySelector('.annot-layer');
      if(l){renderAnnots(l,pres.slides[cur]);paintSel(l);}
    }
    if(typeof renderFilm==='function') renderFilm();
  }
  function cmpMenuAtStage(m){
    m.style.position='fixed';m.style.zIndex='240';
    m.style.right='auto';m.style.bottom='auto';
    var sr=stage.getBoundingClientRect();
    m.style.left=Math.round(Math.max(8,
      sr.left+sr.width/2-(m.offsetWidth||180)/2))+'px';
    m.style.top=Math.round(sr.top+40)+'px';
  }
  /* Making a set, with the choice shown. A small menu offers the name, then
     the three kinds as rows, so the user can say what the clones should
     share. btn is optional, as in cmpInstMenu. */
  function cmpPresetIcon(k){
    return k==='look'?'swap':k==='style'?'style':k==='place'?'locate'
      :k==='all'?'copy':'group';
  }
  /* a bundle's switches, named: "Linked: Text style, Size." */
  function cmpPresetSays(keys){
    return 'Linked: '+CMP_SWITCHES.filter(function(r){
      return keys.indexOf(r[0])>=0;}).map(function(r){return r[1];})
      .join(', ')+'.';
  }
  /* ---- One click clones it ----
     Add a clone is a split button. The button turns the selection into a
     set if it is not one yet, named for what it is, and puts a clone where
     the last choice put one. The caret holds what the clones share, then
     where the clone goes. Both choices are remembered in this browser for
     the next click, as the code box's language is. */
  var CMP_LAST_KEY='jv-clone-last';
  /* What a link can carry: everything a clone can share, including the
     words and the spot. Size is Width and Height, and Position is X
     position and Y position, each a link of its own. A clone keeps Size
     and Position: its Size is also how the members of a set sit together.
     Listed two to a row, as the pop-ups show them.
     X position and Y position are groups: which edge, or the centres. A
     row's fourth field names its group. A pair of objects is linked by at
     most one row of a group, and `x` and `y` keep meaning the left and top
     edges in a saved deck. */
  var LNK_AXES={x:'X position',y:'Y position'};
  var LNK_AXIS_IC={x:'left',xc:'hcenter',xr:'right',
    y:'top',yc:'vmiddle',yb:'bottom'};
  var LNK_TYPES=[
    /* key      label              what it carries */
    ['content','Content',
     'The words, the picture or the figure itself'],
    ['text',   'Text style',
     'Font, size, colour, bold, italic, alignment and spacing'],
    ['fill',   'Fill and border',
     'Fill, border, outline, shadow, opacity and picture corrections'],
    ['font',   'Font and emphasis',
     'Typeface, bold, italic, underline and strikethrough'],
    ['textSize','Text size',       'The size of the words'],
    ['textColor','Text colour',    'The colour of the words'],
    ['textOpacity','Text opacity', 'How see-through the words are'],
    ['textFx', 'Text effects',
     'Character spacing, and the words\u2019 outline, shadow and glow'],
    ['textAlign','Text alignment', 'Left, centre or right alignment'],
    ['textSpace','Text spacing',
     'Line spacing, paragraph spacing, indentation and lists'],
    ['boxFill','Background or fill',
     'The background of a text box or the fill of a shape'],
    ['bgOpacity','Background opacity',
     'How see-through the background is without fading the words'],
    ['border', 'Border or line',
     'The border colour and weight, or a line\u2019s style and ends'],
    ['opacity','Object opacity',   'How see-through the whole object is'],
    ['shadow', 'Shadow',           'The shadow under the object'],
    ['picture','Picture corrections',
     'Brightness, contrast, saturation and greyscale'],
    ['turn',   'Rotation',
     'How far the object is turned, and whether the object is flipped'],
    ['w',      'Width',      'How wide the object is'],
    ['h',      'Height',     'How tall the object is'],
    ['x',  'Left edges',  'The left edges line up','x'],
    ['xc', 'Centres',     'The centres line up in a column','x'],
    ['xr', 'Right edges', 'The right edges line up','x'],
    ['y',  'Top edges',   'The top edges line up','y'],
    ['yc', 'Centres',     'The centres line up in a row','y'],
    ['yb', 'Bottom edges','The bottom edges line up','y'],
    ['crop',   'Crop',       'How a picture or figure is cropped'],
    ['anim',   'Animation',
     'How the object arrives, leaves and moves while on the slide']];
  /* The catalogue is one vocabulary, but grouped. The first row in Text
     and Appearance is deliberately broad; its label says so instead of
     looking like a duplicate of the rows beneath it.
     There is one group per kind of thing. Position keeps its two columns of
     edges (lnkAxesLay), under a heading of its own. */
  var LNK_TYPE_GROUPS=[
    ['Content and animation',['content','anim']],
    ['Text',['text','font','textSize','textColor','textOpacity','textFx',
      'textAlign','textSpace']],
    ['Background and border',['fill','boxFill','bgOpacity','border',
      'shadow','opacity']],
    ['Picture',['picture','crop']],
    ['Size and rotation',['w','h','turn']],
    ['Position',['x','xc','xr','y','yc','yb']]];
  function lnkGroupName(g){
    return g[1].indexOf('anim')>=0&&(isLogbook()||isStarboard())
      ?'Content':g[0];
  }
  /* Each type wears an icon, drawn in the type's line colour (LNK_COL) so
     the colour the link lines use is still on the row. Height is Width
     turned. */
  var LNK_TYPE_IC={content:'doc',anim:'appear',text:'styles',
    font:'textcase',textSize:'text',textColor:'palette',textOpacity:'fade',
    textFx:'textfx',
    textAlign:'alignleft',textSpace:'spacing',fill:'style',boxFill:'fill',
    bgOpacity:'fade',border:'outline',shadow:'shadow',opacity:'eye',
    picture:'picfix',crop:'crop',w:'width',h:'width',turn:'rotr'};
  var CMP_LINKABLE=LNK_TYPES.map(function(r){return r[0];});
  function lnkTypeRelevant(k,objects,anyRelevant){
    /* nothing on a logbook's page is animated */
    if(k==='anim'&&typeof isLogbook==='function'
       &&(isLogbook()||isStarboard())) return false;
    objects=(objects||[]).filter(Boolean);
    if(!objects.length) return true;
    var text={text:1,cell:1,table:1,code:1};
    var fill={text:1,cell:1,table:1,code:1,rect:1};
    var background={text:1,cell:1,table:1,code:1};
    var edge={text:1,cell:1,table:1,code:1,rect:1,arrow:1,draw:1};
    var pic={image:1,cell:1};
    function supports(a){
      if(k==='text'||k==='font'||k==='textSize'||k==='textColor'
        ||k==='textOpacity'||k==='textAlign'||k==='textSpace') return !!text[a.k];
      if(k==='textFx') return a.k==='text';
      if(k==='boxFill') return !!fill[a.k];
      if(k==='bgOpacity') return !!background[a.k];
      if(k==='border') return !!edge[a.k];
      /* a flip book's pages take Picture corrections (and are
         offered the link); a shadow is offered only to what can cast one */
      if(k==='picture') return !!(pic[a.k]||a.k==='flip');
      if(k==='crop') return !!pic[a.k];
      if(k==='shadow') return !!(typeof SHADOWABLE==='object'&&SHADOWABLE[a.k]);
      return true;
    }
    return objects[anyRelevant?'some':'every'](supports);
  }
  function cmpLast(){
    var v={share:'look',where:'here',list:'',link:['w','h'],from:'last'};
    try{
      var j=JSON.parse(lsGet(CMP_LAST_KEY)||'{}')||{};
      if(CMP_PRESETS.some(function(p){return p[0]===j.share;}))
        v.share=j.share;
      else if(Array.isArray(j.share)){
        var sh=j.share.filter(function(k){return CMP_LINKABLE.indexOf(k)>=0;});
        if(sh.length) v.share=sh;
      }
      /* any place the caret offers (CMP_WHERE), and the slides last typed
         for "the slides you list" */
      if(Object.prototype.hasOwnProperty.call(CMP_WHERE,j.where))
        v.where=j.where;
      if(typeof j.list==='string') v.list=j.list.slice(0,200);
      if(j.from==='first'||j.from==='last') v.from=j.from;
      if(Array.isArray(j.link)){
        var lk=[];
        j.link.forEach(function(k){   /* remembered from an older save */
          (k==='size'?['w','h']:k==='place'?['x','y']:[k]).forEach(function(q){
            if(CMP_LINKABLE.indexOf(q)>=0) lk.push(q);});
        });
        if(lk.length) v.link=lk;
      }
    }catch(e){}
    return v;
  }
  function cmpLastSet(k,val){
    var v=cmpLast();v[k]=val;
    lsSet(CMP_LAST_KEY,JSON.stringify(v),true);
  }
  /* the primary selection, when it is a clone (or a linked object) */
  function cmpSelInst(){
    var s=pres.slides[cur],a=s&&annotByIdx(s,selAnnot);
    return (a&&a.cmp&&a.cinst&&cmpStore()[a.cmp])?a:null;
  }
  function cmpSelIdxs(){
    var s=pres.slides[cur];
    return selIdxs().filter(function(i){
      return typeof i==='number'&&s&&s.annots&&s.annots[i];});
  }
  /* a new set is named for what it is: "Python code -- import numpy" */
  function cmpAutoName(idxs){
    var s=pres.slides[cur],a=s&&s.annots[idxs[idxs.length-1]];
    var nm=String((a&&annotLabel(a))||'Clones').slice(0,40);
    if(idxs.length>1) nm+=' and '+(idxs.length-1)+' more';
    return nm;
  }
  /* Where a copy can go. Every row but `here` puts one on each chosen slide
     that has none yet, in the same spot as the copy being added from. */
  var CMP_WHERE={
    here:['On this slide, beside it','A second one here, in the room next to it'],
    next:['On the next slide','One on the next slide, in the same spot'],
    after:['On every slide after this one','One on each later slide that has none, same spot'],
    before:['On every slide before this one','One on each earlier slide that has none, same spot'],
    section:['On every slide in this section','One on each slide in this section that has none, same spot'],
    every:['On every slide','One on every slide that has none, same spot'],
    list:['On the slides you list\u2026','Slides such as 2-5, 8, 11 that have none, same spot']};
  /* the slides of this slide's section: the run of slides that share its
     section, as the strip shows them (sectionRuns) */
  function cmpSectionSlides(si){
    var sl=pres.slides||[],id=(sl[si]&&sl[si].sec)||'',lo=si,hi=si,out=[];
    while(lo>0&&((sl[lo-1]&&sl[lo-1].sec)||'')===id) lo--;
    while(hi<sl.length-1&&((sl[hi+1]&&sl[hi+1].sec)||'')===id) hi++;
    for(var i=lo;i<=hi;i++) out.push(i);
    return out;
  }
  /* "2-5, 8, 11" -> slide indexes 1,2,3,4,7,10 (numbers as the strip shows
     them); `bad` is every piece that is not a number or a range */
  function cmpParseSlides(txt,n){
    var idx=[],bad=[];
    String(txt||'').replace(/\s*[-\u2013\u2014]\s*/g,'-')
      .split(/[\s,;]+/).forEach(function(p){
        if(!p) return;
        var m=/^(\d+)(?:-(\d+))?$/.exec(p);
        if(!m){bad.push(p);return;}
        var lo=+m[1],hi=m[2]?+m[2]:lo;
        if(lo>hi){var t=lo;lo=hi;hi=t;}
        /* the numbers the strip shows, which skip versions (slideAtNumber,
           as the show's number keys read them) */
        for(var k=Math.max(1,lo);k<=Math.min(n,hi);k++){
          var at=(typeof slideAtNumber==='function')?slideAtNumber(k):k-1;
          if(at>=0&&idx.indexOf(at)<0) idx.push(at);
        }
      });
    return {idx:idx.sort(function(x,y){return x-y;}),bad:bad};
  }
  /* which of the `free` slides (those with no copy yet) a place means */
  function cmpWhereSlides(free,where,list){
    var sec=where==='section'?cmpSectionSlides(cur):null;
    var want=where==='list'?cmpParseSlides(list,
      (typeof slideCount==='function'?slideCount():(pres.slides||[]).length))
      .idx:null;
    return free.filter(function(si){
      if(si===cur) return false;
      /* never onto a linked presentation's read-only slide */
      if(typeof slideReadOnly==='function'&&slideReadOnly(pres.slides[si]))
        return false;
      if(where==='every') return true;
      if(where==='after') return si>cur;
      if(where==='before') return si<cur;
      if(where==='next') return si===cur+1;
      if(where==='section') return sec.indexOf(si)>=0;
      if(where==='list') return want.indexOf(si)>=0;
      return false;
    });
  }
  /* why nothing was added, for each place */
  function cmpWhereNone(where){
    if(where==='next') return cur+1>=(pres.slides||[]).length
      ?'This is the last slide':'The next slide has one already';
    return {every:'Every slide has one already',
      after:'Every slide after this one has one already',
      before:'Every slide before this one has one already',
      section:'Every slide in this section has one already',
      list:'Every slide you listed has one already'}[where]||'Nothing added';
  }
  /* the button, or a row of its caret's menu: where is a key of
     CMP_WHERE, and a row's choice is remembered for the button -- the
     typed slides too, for 'list' */
  function cmpCloneNow(where,list){
    var s=pres.slides[cur]; if(!s) return;
    var L=cmpLast(),a=cmpSelInst(),made=false,id,from;
    if(where){
      cmpLastSet('where',where);
      if(where==='list') cmpLastSet('list',list||'');
    } else {where=L.where;list=L.list;}
    /* the button, with the slides you listed last forgotten: ask again */
    if(where==='list'&&!cmpParseSlides(list,slideCount()).idx.length){
      cmpAskSlides();return;
    }
    if(a){id=a.cmp;from={si:cur,inst:a.cinst};}
    else {
      var idxs=cmpSelIdxs();
      if(!idxs.length){toast('Select something first');return;}
      if(idxs.some(function(i){return s.annots[i].cmp;})){
        toast('Part of the selection is already a clone or linked; select it alone or unlink it');
        return;
      }
      /* rows picked in the grid are stored as a set stores them: Width and
         Height are its Size, Left and Top edges its one spot */
      id=cmpDefine(cmpAutoName(idxs),idxs,Array.isArray(L.share)
        ?cmpTypesStore(L.share):L.share,{quiet:true});
      if(!id){toast('Nothing there that could be cloned');return;}
      made=true;
      from={si:cur,inst:s.annots[idxs[0]].cinst};
    }
    var def=cmpStore()[id];
    /* clones that share one spot would sit on top of each other here */
    if(where==='here'&&cmpHasPlace(def)) where='after';
    var n=cmpPlaceMany(id,where,from,list);
    if(!n&&made){markDirty();refresh();}   /* the set is the change */
    if(n&&where==='here')
      toast('Clone added. Change one and the other follows');
    else if(n)
      toast('Clone added to '+n+' slide'+(n===1?'':'s'));
    else toast(cmpWhereNone(where));
    if(typeof renderSelPane==='function') renderSelPane();
    if(typeof showFmt==='function') showFmt();
  }
  /* "the slides you list": typed numbers and ranges, then a copy on each.
     Asked here so the menu row and the remembered button share one
     question. */
  function cmpAskSlides(){
    var L=cmpLast(),n=slideCount();   /* as the strip numbers them */
    askText({title:'Add a clone to these slides',value:L.list||'',
      label:'Slide numbers',ok:'Add clones',
      note:'Such as 2-5, 8, 11. Slides with one already are skipped.'},function(txt){
      if(txt===null) return;
      var p=cmpParseSlides(txt,n);
      if(p.bad.length||!p.idx.length){
        toast(p.bad.length?('Not a slide number: \u201c'+p.bad[0]+'\u201d. '
          +'Type numbers like 2-5, 8')
          :'No slide between 1 and '+n+' in that');
        return;
      }
      cmpCloneNow('list',txt.trim());
    });
  }
  /* The caret menu. Two columns: what stays linked (the bundles as quick
     picks, then the same grid of every link type the Link pop-up has,
     lnkTypeGrid) and where the copy goes (CMP_WHERE), with the set's name.
     A pick on the left leaves the menu open so the places follow it; a
     place adds the copy. */
  function cmpAddMenu(btn){
    var old=$('#cmp-add-menu'); if(old){overlayDrop(old);return;}
    var s=pres.slides[cur]; if(!s) return;
    var a=cmpSelInst(),def=a&&cmpStore()[a.cmp],L=cmpLast();
    var objects=def?(def.items||[]):cmpSelIdxs().map(function(i){
      return s.annots[i];}).filter(Boolean);
    function relevant(keys){
      return keys.filter(function(k){
        return lnkTypeRelevant(k,objects,true);});
    }
    /* a copy not made yet: the rows the remembered choice turns on */
    var draft=def?null:relevant(cmpTypesOf({links:cmpPresetKeys(L.share)}));
    function now(){
      return def?cmpTypesOf(cmpStore()[a.cmp]||def):draft.slice();
    }
    function put(keys){
      if(def){cmpTypesSet(a.cmp,keys,cur,a.cinst);refresh();}
      else {draft=keys.slice();cmpLastSet('share',draft);}
      quickSync();placeSync();
    }
    var m=document.createElement('div');
    m.className='sh-menu match-menu cmp-menu cmp-pop cmp-add-pop';
    m.id='cmp-add-menu';
    var h=document.createElement('div');h.className='cmp-pop-h';
    h.textContent=def?('Clones of \u201c'+(def.name||'this')+'\u201d')
      :'New clone';
    m.appendChild(h);
    var cols=document.createElement('div');cols.className='cmp-add-cols';
    var what=document.createElement('div');what.className='cmp-add-what';
    var where=document.createElement('div');where.className='cmp-add-where';
    cols.appendChild(what);cols.appendChild(where);m.appendChild(cols);
    function row(host,txt,tip,fn,ic,cls){
      var b=document.createElement('button');
      b.className='dbtn vw-opt'+(cls?' '+cls:'');b.type='button';
      b.innerHTML=(ic?bic(ic)+' ':'')+'<span>'+esc(txt)+'</span>';
      b.title=tip;
      b.addEventListener('click',function(e){
        e.stopPropagation();overlayDrop(m);fn(b);});
      host.appendChild(b);
      return b;
    }
    /* ---- what stays linked ---- */
    menuHead(what,'what stays linked');
    var quick=document.createElement('div');quick.className='cmp-quick';
    what.appendChild(quick);
    var quickRows=[];
    CMP_PRESETS.forEach(function(p){
      var b=document.createElement('button');
      b.type='button';b.className='dbtn cmp-quick-b';
      b.innerHTML=bic(cmpPresetIcon(p[0]))+' <span>'+esc(p[1])+'</span>';
      b.title=p[3]+'. '+cmpPresetSays(p[2]);
      b.addEventListener('click',function(e){
        e.stopPropagation();
        if(def){
          var k=cmpSetLinks(a.cmp,p[0],cur,a.cinst);
          toast(p[1]+' \u2014 '+(k?(k+' other clone'+(k===1?'':'s')
            +' updated'):'no other clones changed'));
          refresh();
        } else {
          draft=relevant(cmpTypesOf({links:p[2]}));
          cmpLastSet('share',p[0]);
        }
        drawGrid();quickSync();placeSync();
      });
      quick.appendChild(b);
      quickRows.push([b,p]);
    });
    function quickSync(){
      var on=relevant(now()).sort().join();
      quickRows.forEach(function(q){
        var pk=relevant(cmpTypesOf({links:q[1][2]})).sort().join();
        q[0].classList.toggle('on',pk===on);
        q[0].setAttribute('aria-pressed',String(pk===on));
      });
    }
    var gridHost=document.createElement('div');gridHost.className='cmp-add-grid';
    what.appendChild(gridHost);
    function drawGrid(){
      gridHost.innerHTML='';
      lnkTypeGrid(gridHost,now,function(k,on){
        var keys=now().filter(function(q){return q!==k;}),t=lnkTypeOf(k);
        /* one row of a group: the group's others go off */
        if(on&&t&&t[3]) LNK_TYPES.forEach(function(r){
          if(r[3]===t[3]) keys=keys.filter(function(q){return q!==r[0];});});
        if(on) keys.push(k);
        put(keys);
      },objects,true);
    }
    drawGrid();
    /* ---- where the copy goes ---- */
    menuHead(where,'add a clone');
    var free=def?cmpFreeSlides(a.cmp)
      :(pres.slides||[]).map(function(_,si){return si;}).filter(
        function(si){return si!==cur;});
    var secId=(s.sec)||'';
    var whereRows={};
    Object.keys(CMP_WHERE).forEach(function(w){
      /* a slide in no section has no section to fill */
      if(w==='section'&&!secId) return;
      var go=w==='here'||w==='list'?-1:cmpWhereSlides(free,w,'').length;
      var txt=w==='section'
        ?('On every slide in \u201c'+secName(secId)+'\u201d')
        :CMP_WHERE[w][0];
      if(go>=0) txt+=' \u2014 '+go+' to go';
      var b=row(where,txt,CMP_WHERE[w][1]+'. Clone will then do this',function(){
          if(w==='list') cmpAskSlides(); else cmpCloneNow(w);
        },'plus',L.where===w?'last':'');
      b.disabled=go===0;
      whereRows[w]=b;
    });
    /* clones that share one spot cannot have a second on this slide */
    function placeSync(){
      var keys=now();
      var on=def?cmpHasPlace(cmpStore()[a.cmp]||def)
        :(keys.indexOf('x')>=0&&keys.indexOf('y')>=0);
      whereRows.here.disabled=on;
      whereRows.here.title=on
        ?'These clones share one spot, so a second would sit on top'
        :CMP_WHERE.here[1]+'. Clone will then do this';
    }
    if(def){
      menuHead(where,'this set');
      row(where,'Rename \u201c'+(def.name||'Clones')+'\u201d\u2026',
        'The name shown in the Clone list',
        function(){
          askText({title:'Rename this set of clones',value:def.name||'',
            ok:'Rename'},function(nm){
            if(nm===null) return;
            nm=nm.trim(); if(!nm) return;
            def.name=nm;markDirty();
            toast('Renamed \u201c'+nm+'\u201d');
          });
        },'pen');
    }
    quickSync();placeSync();
    overlayMount(btn,m);
    if(!btn) cmpMenuAtStage(m);
  }
  /* ---- Linked objects ----
     The selection becomes a set of clones marked `loose`. Each link is an
     arrow with a type (42-links.js), so an object already linked can be
     linked again, to any number of objects.
     `from` says which object the others match: 'last' (the object
     selected last, which the ribbon is showing) or 'first'. A shift-click
     adds to the end of the selection, so the order is the order clicked. */
  function cmpLinkOrder(idxs){
    var last=(idxs.indexOf(selAnnot)>=0)?selAnnot:idxs[idxs.length-1];
    return {first:idxs[0],last:last};
  }
  function cmpLinkNow(keys,from,keep,rematch){
    var L=cmpLast();
    lnkLinkSel((keys||L.link).slice(),from||L.from,keep,rematch);
  }
  /* The Link pop-up: what to match, which object to match to, then Link.
     Both choices are remembered for the next link. Each type wears the
     colour its link lines are drawn in. Objects linked already open it on
     what they are linked in, and its button changes that (lnkLinkSel). */
  function cmpLinkPop(btn){
    var old=$('#cmp-link-menu'); if(old){overlayDrop(old);return;}
    var s=pres.slides[cur]; if(!s) return;
    var idxs=cmpSelIdxs();
    if(idxs.length<2){toast('Select two or more objects to link (Shift+click)');return;}
    var L=cmpLast(),keys=L.link.slice(),from=L.from;
    var ord=cmpLinkOrder(idxs);
    var sel=idxs.map(function(i){return s.annots[i];});
    var among=lnkAmong(lnkScan(),sel),st=lnkStateOf(among,sel);
    var was=among.length>0,some=[];
    if(was){
      keys=Object.keys(st).filter(function(k){return st[k]==='on';});
      some=Object.keys(st).filter(function(k){return st[k]==='some';});
      from=lnkCentre(among,s.annots[ord.first],s.annots[ord.last])||from;
    }
    var keys0=keys.slice().sort().join(),some0=some.length,from0=from;
    var m=document.createElement('div');
    m.className='sh-menu match-menu cmp-menu cmp-pop';m.id='cmp-link-menu';
    var h=document.createElement('div');h.className='cmp-pop-h';
    h.textContent=was?lnkCountSay(lnkObjCount(among))
      :('Link '+idxs.length+' objects');
    m.appendChild(h);
    var go=document.createElement('button');
    /* the button says what it will do, and is live when it will do it */
    function goSync(){
      var same=keys.slice().sort().join()===keys0&&some.length===some0;
      go.disabled=was?(same&&(from===from0||!keys.length)):!keys.length;
      if(!was) return;
      var off=!keys.length&&!some.length;
      go.innerHTML=bic(off?'unlink':'link')+' '
        +(off?'Remove links':'Update links');
      go.title=off?'Unlink the selected objects; their looks stay'
        :'Link what is ticked; unlink what is not';
    }
    function opt(cls,on,lead,txt,sub,tip,fn){
      var b=document.createElement('button');
      b.className='dbtn vw-opt '+cls+(on?' on':'');b.type='button';
      b.setAttribute('aria-checked',String(!!on));
      b.innerHTML=lead+' <span>'+esc(txt)+'</span>'
        +(sub?' <span class="fh-n">'+esc(sub)+'</span>':'');
      b.title=tip;
      b.addEventListener('click',function(e){e.stopPropagation();fn(b);});
      (cls==='cmp-chk'?grid:m).appendChild(b);
      return b;
    }
    menuHead(m,'Match the objects');
    /* two columns, with Link always in view: with more than eight rows the
       button would run past the window's foot and need a scroll */
    var grid=document.createElement('div');grid.className='cmp-grid';
    m.appendChild(grid);
    var axisRows={};
    /* the rows under their groups' headings, each with its icon, the same
       groups and icons as every other link grid (lnkTypeGrid) */
    LNK_TYPE_GROUPS.forEach(function(group){
     var rs=group[1].map(lnkTypeRow).filter(function(r){
      /* An old broad link can span unlike objects. Keep it available to
         turn off even when that mix would not be offered as a new link. */
      return r&&(lnkTypeRelevant(r[0],sel)||keys.indexOf(r[0])>=0
        ||some.indexOf(r[0])>=0);
     });
     if(!rs.length) return;
     var gh=document.createElement('div');gh.className='hd-lab cmp-group-h';
     gh.textContent=lnkGroupName(group);grid.appendChild(gh);
     rs.forEach(function(r){
      var b=opt('cmp-chk',keys.indexOf(r[0])>=0,
        r[3]?arIc(LNK_AXIS_IC[r[0]]):lnkSwatch(LNK_COL[r[0]]),
        r[1],'',r[2],
        function(){
          var at=keys.indexOf(r[0]),part=some.indexOf(r[0]);
          if(part>=0) some.splice(part,1);
          if(at>=0) keys.splice(at,1); else keys.push(r[0]);
          b.classList.remove('part');
          b.classList.toggle('on',at<0);
          b.setAttribute('aria-checked',String(at<0));
          /* one row of a group: the others in it go off */
          if(r[3]&&at<0) LNK_TYPES.forEach(function(q){
            if(q[3]!==r[3]||q[0]===r[0]) return;
            var i=keys.indexOf(q[0]),j=some.indexOf(q[0]),o=axisRows[q[0]];
            if(i>=0) keys.splice(i,1);
            if(j>=0) some.splice(j,1);
            o.classList.remove('on','part');
            o.setAttribute('aria-checked','false');
          });
          goSync();
        });
      b.setAttribute('role','checkbox');
      if(r[3]) axisRows[r[0]]=b; else lnkTypeMark(b,r[0]);
      if(some.indexOf(r[0])>=0){
        b.classList.add('part');
        b.setAttribute('aria-checked','mixed');
        b.title=r[2]+'. Only some of the selected objects are linked in '
          +lnkTypeName(r[0])+': click to link all of the selected objects';
      }
     });
    });
    lnkAxesLay(grid,axisRows);
    menuHead(m,'Match to');
    var rows=[];
    [['last','Last selected','forward',ord.last],
     ['first','First selected','backward',ord.first]]
    .forEach(function(o){
      var a=s.annots[o[3]];
      var b=opt('cmp-radio',from===o[0],bic(o[2]),o[1],
        a?String(annotLabel(a)).slice(0,30):'',
        'The other selected objects match the object you selected '
          +(o[0]==='last'?'last':'first')+(a?(': \u201c'+annotLabel(a)+'\u201d')
          :''),
        function(){
          from=o[0];
          rows.forEach(function(x){
            x.classList.toggle('on',x===b);
            x.setAttribute('aria-checked',String(x===b));});
          goSync();
        });
      b.setAttribute('role','radio');
      rows.push(b);
    });
    go.className='dbtn vw-opt cmp-go';go.type='button';
    go.innerHTML=bic('link')+' Link';
    go.title='Link the selected objects';
    goSync();
    go.addEventListener('click',function(e){
      e.stopPropagation();overlayDrop(m);
      /* the links objects have are not a choice for the next link */
      if(!was){cmpLastSet('link',keys);cmpLastSet('from',from);}
      cmpLinkNow(keys,from,some,was&&from!==from0);
    });
    var foot=document.createElement('div');foot.className='cmp-foot';
    foot.appendChild(go);m.appendChild(foot);
    overlayMount(btn,m);
    if(!btn) cmpMenuAtStage(m);
  }
  /* ---- Clones pane ----
     The source is durable state, not the live selection: choose something,
     go to another slide, and keep pressing Clone without
     rebuilding the relationship. */
  var cmpPaneSource=null,cmpPaneTab='create',cmpPaneDraft=null;
  var CMP_COPY_DEFAULT=['content','font','textSize','textColor','textOpacity',
    'textFx','textAlign','textSpace','boxFill','bgOpacity','border','opacity','shadow',
    'picture','turn','w','h','crop','anim'];
  function cmpPaneActive(){
    if(!cmpPaneSource) return null;
    var def=cmpStore()[cmpPaneSource.id];
    if(!def){cmpPaneSource=null;return null;}
    var gs=cmpInstances(cmpPaneSource.id),hit=gs.filter(function(g){
      return g.si===cmpPaneSource.si&&g.inst===cmpPaneSource.inst;})[0];
    if(!hit&&gs.length){hit=gs[0];cmpPaneSource.si=hit.si;
      cmpPaneSource.inst=hit.inst;}
    if(!hit){cmpPaneSource=null;return null;}
    return {def:def,g:hit};
  }
  function cmpPaneObjects(){
    var s=pres.slides[cur];
    return cmpSelIdxs().map(function(i){return s&&s.annots[i];})
      .filter(Boolean);
  }
  function cmpPaneDraftKeys(objects){
    if(!cmpPaneDraft) cmpPaneDraft=CMP_COPY_DEFAULT.filter(function(k){
      return lnkTypeRelevant(k,objects,true);});
    else cmpPaneDraft=cmpPaneDraft.filter(function(k){
      return lnkTypeRelevant(k,objects,true);});
    return cmpPaneDraft;
  }
  function cmpPaneUseSelection(){
    var s=pres.slides[cur],a=cmpSelInst();
    if(a){cmpPaneSource={id:a.cmp,si:cur,inst:a.cinst};
      cmpPaneTab='create';renderLinkPane();return;}
    var idxs=cmpSelIdxs();
    if(!s||!idxs.length){toast('Select the object or objects to link first');return;}
    if(idxs.some(function(i){return s.annots[i].cmp;})){
      toast('Select one existing clone, or ordinary objects');return;
    }
    var objects=idxs.map(function(i){return s.annots[i];});
    var id=cmpDefine(cmpAutoName(idxs),idxs,
      cmpPaneDraftKeys(objects),{quiet:true});
    if(!id){toast('Nothing selected can be copied');return;}
    cmpPaneSource={id:id,si:cur,inst:s.annots[idxs[0]].cinst};
    markDirty();refresh();renderLinkPane();
    toast('Source kept. Go to any slide and press Clone');
  }
  function cmpPaneAdd(){
    var active=cmpPaneActive();
    if(!active){toast('Choose a source first');renderLinkPane();return;}
    var gs=cmpInstances(cmpPaneSource.id);
    if(cmpHasPlace(active.def)&&gs.some(function(g){return g.si===cur;})){
      toast('These copies share one position; untick Left and Top to add another here');return;
    }
    var bb=cmpInstBox(cmpPaneSource.si,cmpPaneSource.id,cmpPaneSource.inst);
    var at=!bb?{x:50,y:50}
      :gs.some(function(g){return g.si===cur;})
        ?cmpBeside(cmpPaneSource.id,active.def,bb)
        :cmpMid(active.def,bb.l,bb.t);
    var made=cmpPlace(cmpPaneSource.id,at,cur,cmpPaneSource,false);
    if(!made){toast('Nothing was added');return;}
    renderLinkPane();
    toast('Clone added');
  }
  function cmpPaneSetType(id,k,on){
    var def=cmpStore()[id];if(!def) return;
    var keys=cmpTypesOf(def).filter(function(q){return q!==k;}),t=lnkTypeOf(k);
    if(on&&t&&t[3]) LNK_TYPES.forEach(function(r){
      if(r[3]===t[3]) keys=keys.filter(function(q){return q!==r[0];});});
    if(on) keys.push(k);
    cmpTypesSet(id,keys,cmpPaneSource.si,cmpPaneSource.inst);
    refresh();
  }
  function cmpPaneGo(id,g){
    cmpPaneSource={id:id,si:g.si,inst:g.inst};cmpGoTo(g);renderLinkPane();
  }
  function cmpPaneButton(host,label,ic,fn,cls){
    var b=document.createElement('button');b.type='button';
    b.className='dbtn '+(cls||'lp-action');
    b.innerHTML=bic(ic)+' <span>'+esc(label)+'</span>';
    b.addEventListener('click',fn);host.appendChild(b);return b;
  }
  function cmpPaneCopies(body){
    var ids=Object.keys(cmpStore()).filter(function(id){
      return cmpInstances(id).length;});
    if(!ids.length){
      var e=document.createElement('div');e.className='lp-empty';
      e.textContent='No clones yet.';body.appendChild(e);return;
    }
    ids.forEach(function(id){
      var def=cmpStore()[id],gs=cmpInstances(id);
      var set=document.createElement('section');set.className='lp-set';
      var h=document.createElement('div');h.className='lp-set-h';
      h.innerHTML='<strong>'+esc(def.name||'Clones')+'</strong><span>'
        +gs.length+' clone'+(gs.length===1?'':'s')+'</span>';set.appendChild(h);
      gs.forEach(function(g,n){
        var b=cmpPaneButton(set,'Slide '+slideNo(g.si)+(n===0?', source':''),
          'locate',function(){cmpPaneGo(id,g);},'lp-copy');
        if(cmpPaneSource&&cmpPaneSource.id===id
           &&cmpPaneSource.si===g.si&&cmpPaneSource.inst===g.inst)
          b.classList.add('on');
      });
      body.appendChild(set);
    });
  }
  function renderLinkPane(){
    var body=$('#linkpane-body');if(!body) return;
    $$('.linkpane-tab',deckEl).forEach(function(b){
      var on=b.dataset.linktab===cmpPaneTab;
      b.setAttribute('aria-selected',String(on));});
    body.innerHTML='';
    if(cmpPaneTab==='copies'){cmpPaneCopies(body);return;}
    var active=cmpPaneActive(),objects=active?(active.def.items||[]):cmpPaneObjects();
    var intro=document.createElement('div');intro.className='lp-intro';
    intro.textContent=active
      ?'The source stays while you change slides. Add copies anywhere.'
      :'Select objects, choose what stays linked, then keep them as the source.';
    body.appendChild(intro);
    if(active){
      var source=document.createElement('div');source.className='lp-source';
      source.innerHTML='<strong>'+esc(active.def.name||'Clones')
        +'</strong><span>Source: slide '+slideNo(cmpPaneSource.si)+'</span>';
      body.appendChild(source);
      cmpPaneButton(body,'Add a clone to slide '+slideNo(cur),'plus',cmpPaneAdd);
      cmpPaneButton(body,'Use current selection instead','target',
        cmpPaneUseSelection,'lp-secondary');
    } else cmpPaneButton(body,'Use selection as source','target',cmpPaneUseSelection);
    if(objects.length){
      var h=document.createElement('div');h.className='lp-head';
      h.textContent='Properties that stay linked';body.appendChild(h);
      if(active){
        function now(){return cmpTypesOf(cmpStore()[cmpPaneSource.id]||active.def);}
        lnkTypeGrid(body,now,function(k,on){
          cmpPaneSetType(cmpPaneSource.id,k,on);},objects,true);
      } else {
        function draft(){return cmpPaneDraftKeys(objects);}
        lnkTypeGrid(body,draft,function(k,on){
          var keys=draft().filter(function(q){return q!==k;}),t=lnkTypeOf(k);
          if(on&&t&&t[3]) LNK_TYPES.forEach(function(r){
            if(r[3]===t[3]) keys=keys.filter(function(q){return q!==r[0];});});
          if(on) keys.push(k);cmpPaneDraft=keys;
        },objects,true);
      }
    }
  }
  function cmpPaneOpen(id,si,inst){
    if(id) cmpPaneSource={id:id,si:si,inst:inst};
    cmpPaneTab='create';paneShow('linkpane');renderLinkPane();
  }
  /* ---- What it is linked to, on the slide ----
     A label under the selected object when it is a clone or linked, such
     as "Clone · 2 others · Same look", then the direction of
     its links and how many objects it is linked to ("Linked to one
     object", "3 objects linked"). A click opens the link graph, or for a
     clone with no links the list of its clones. paintSel draws it, so it
     follows every selection. It appears in the editor only, never in a
     thumbnail or the show. */
  function cmpChipSays(sc,a){
    var n=lnkOthers(sc,a).length;
    return n?lnkCountSay(n):'';
  }
  function cmpPillRows(a,def,sc){
    var ks=def?cmpTypesOf(def):[];
    lnkOthers(sc,a).forEach(function(o){ks=ks.concat(o.ks);});
    var seen={};ks=ks.filter(function(k){
      if(seen[k]) return false;seen[k]=1;return true;});
    var out=[];
    function take(label,broad,keys,col){
      var relevant=keys.filter(function(k){return lnkTypeRelevant(k,[a]);});
      var on=ks.indexOf(broad)>=0||(relevant.length&&relevant.every(function(k){
        return ks.indexOf(k)>=0;}));
      if(!on) return;
      out.push({text:label,col:col});
      [broad].concat(keys).forEach(function(k){
        ks=ks.filter(function(q){return q!==k;});});
    }
    function takeAxis(label,keys,col){
      var hits=keys.filter(function(k){return ks.indexOf(k)>=0;});
      if(!hits.length) return;
      out.push({text:hits.length===1?lnkTypeName(hits[0]):label,col:col});
      keys.forEach(function(k){ks=ks.filter(function(q){return q!==k;});});
    }
    take('Text','text',['font','textSize','textColor','textOpacity',
      'textFx','textAlign','textSpace'],LNK_COL.text);
    take('Appearance','fill',['boxFill','bgOpacity','border','opacity',
      'shadow','picture'],LNK_COL.fill);
    take('Size','size',['w','h'],LNK_COL.w);
    takeAxis('X position',['x','xc','xr'],LNK_COL.x);
    takeAxis('Y position',['y','yc','yb'],LNK_COL.y);
    LNK_TYPES.forEach(function(r){
      if(ks.indexOf(r[0])>=0) out.push({text:lnkTypeName(r[0]),
        col:LNK_COL[r[0]]});});
    return out;
  }
  function cmpPillsDraw(layer,a,def,sc,r){
    var rows=cmpPillRows(a,def,sc);if(!rows.length) return;
    var box=document.createElement('div');box.className='an-linkpills';
    box.style.left=r.l+'%';box.style.top=r.t+'%';
    box.style.maxWidth=Math.max(12,r.r-r.l)+'%';
    rows.forEach(function(row){
      var p=document.createElement('span');p.className='an-linkpill';
      p.textContent=row.text;p.style.setProperty('--pill-col',row.col);
      box.appendChild(p);});
    layer.appendChild(box);
  }
  function cmpChipPaint(layer){
    if(!layer||layer!==stage.querySelector('.annot-layer')) return;
    $$('.an-cmpchip,.an-linkpills',layer).forEach(function(c){c.remove();});
    cmpChipDraw(layer);
    /* after the label, because a link line stops short of it */
    if(typeof lnkPaint==='function') lnkPaint(layer);
    if(typeof lnkWatch==='function') lnkWatch(layer);
  }
  function cmpChipDraw(layer){
    if(mode!=='edit'||selSet.length>1||typeof selAnnot!=='number') return;
    var s=pres.slides[cur],a=s&&(s.annots||[])[selAnnot];
    if(!a) return;
    var def=a.cmp&&a.cinst&&cmpStore()[a.cmp],sc=lnkScan();
    var says=cmpChipSays(sc,a);
    /* Say what is there, never what is not. Linked copies with no other
       copy say nothing; with some, how many: "One clone", "3 clones". A
       box that is neither copied nor linked has no label. */
    var others=def?cmpInstances(a.cmp).length-1:0;
    if(!others&&!says) return;
    var r=annotRectPct(layer,s,selAnnot); if(!r) return;
    cmpPillsDraw(layer,a,def,sc,r);
    var txt=!others?'':others===1?'One clone':(others+' clones');
    if(says) txt=txt?(txt+', '+says):says;
    /* View > Links > Show only can hide every line this object has. The
       label says so, and a click shows every type again. */
    var hid=!!says&&!!lnkOnly&&(lnkLinesOn||lnkAllOn||lnkGroupOn)
      &&!lnkOthers(sc,a).some(function(o){return o.ks.some(lnkShown);});
    if(hid) txt+=', lines hidden by Show only';
    var c=document.createElement('button');
    c.type='button';c.className='an-cmpchip';
    c.innerHTML=bic('link')+'<span></span>';
    c.lastChild.textContent=txt;
    c.title=others?'Open Clones':hid?'Show link lines of every type'
      :(lnkLinesOn?'Hide link lines':'Show link lines');
    c.style.left=r.l+'%';c.style.top=r.b+'%';
    ['mousedown','pointerdown','dblclick'].forEach(function(t){
      c.addEventListener(t,function(e){e.stopPropagation();});});
    c.addEventListener('click',function(e){
      e.stopPropagation();
      if(others) cmpPaneOpen(a.cmp,cur,a.cinst);
      else if(hid){lnkOnlySet(null);cmpChipPaint(layer);
        toast('Link lines of every type are shown');}
      else lnkLinesToggle();
    });
    layer.appendChild(c);
    /* Never over code. Add a clone puts the clone a step up and across from
       the box it copies, so a new clone of runnable code would sit inside
       the first one's output row and the label would hide what the code
       printed. It steps down past any other code box it would cover. */
    var lr=layer.getBoundingClientRect(),boxes=$$('.an-item.an-code',layer)
      .filter(function(e){return +e.getAttribute('data-idx')!==selAnnot;});
    for(var k=0;k<boxes.length&&lr.height;k++){
      var cr=c.getBoundingClientRect(),low=null;
      boxes.forEach(function(e){
        var er=e.getBoundingClientRect();
        if(er.left<cr.right&&er.right>cr.left&&er.top<cr.bottom
           &&er.bottom>cr.top&&(!low||er.bottom>low)) low=er.bottom;});
      if(low==null) break;
      c.style.top=(low-lr.top)/lr.height*100+'%';
    }
  }
  /* go to one clone or linked object, selected (Its clones, Object info) */
  function cmpGoTo(g){
    cur=g.si;
    selSet=g.idxs.slice();
    selAnnot=g.idxs[g.idxs.length-1];
    refresh();
  }
  /* ---- Unlink ----
     Every selected clone becomes an ordinary object again, keeping how it
     looks now. The other clones stay a set. Every link the selected
     objects are at either end of goes too. One undo step. */
  function cmpUnlinkSel(){
    var s=pres.slides[cur]; if(!s) return;
    mastKeep();
    var n=lnkUnlinkSel(),objs=0;
    cmpSelIdxs().forEach(function(i){
      var a=s.annots[i];
      if(!a.cmp) return;
      (s.annots||[]).forEach(function(b){
        if(b&&b.cmp===a.cmp&&b.cinst===a.cinst&&b!==a){
          delete b.cmp;delete b.ci;delete b.cinst;objs++;}
      });
      delete a.cmp;delete a.ci;delete a.cinst;objs++;
    });
    if(!n&&!objs){toast('Nothing selected is a clone or linked');return;}
    cmpDoorSync();
    markDirty();refresh();
    var said=[];
    if(objs) said.push(objs+' clone'+(objs===1?'':'s')+' made an ordinary '
      +'object'+(objs===1?'':'s'));
    if(n) said.push(n+' link'+(n===1?'':'s')+' removed');
    toast('Unlinked: '+said.join(', ')+'. Each object keeps its current '
      +'look');
    if(typeof showFmt==='function') showFmt();
  }
  function cmpPlaceOne(a,it,ox,oy,W,H){
    var r=it.rel||{};
    /* linked objects of different kinds: a line's ends and a box's corners
       are not the same geometry, so neither takes the other's (a line
       linked to a box keeps its own) */
    if((a.k==='arrow')!==(r.x1!=null)) return;
    if(a.k==='arrow'){
      a.x1=ox+(r.x1||0)*W;a.y1=oy+(r.y1||0)*H;
      a.x2=ox+(r.x2||0)*W;a.y2=oy+(r.y2||0)*H;
      if(Array.isArray(r.mid)) a.mid=r.mid.map(function(m){
        return [ox+m[0]*W,oy+m[1]*H];});
    } else {
      a.x=ox+(r.x||0)*W;a.y=oy+(r.y||0)*H;
      if(r.w) a.w=r.w*W;
      if(r.h&&isShapeText(a)) a.fh=Math.round(r.h*H*100)/100;   /* a shape with words in it */
      else if(r.h) a.h=r.h*H;
    }
  }
  /* every instance of a component, across the whole deck, as
     {si, idxs:[…]} — the unit an update walks */
  /* Every instance, as a list that can be walked. cmpInstances computes it
     for cmpSyncAll and cmpPush; this draws it, so "where else did I put
     this?" has an answer.

     btn is optional. From the Objects pane it is the tool that opened the
     list, and floatMenu hangs the list under it. From the canvas menu no
     button is left to hang from (row() removes the menu before it calls
     this), so the list is placed near the top of the stage. */
  /* the two ribbon buttons. They call what the Layers pane's rows call;
     the pane keeps its rows. */
  function cloneDoorsBoot(){
    /* the Reuse group's first button is Match. It arms the direction
       chosen last (or, pressed again, stops); the caret holds the
       choices. */
    var mt=$('#fmt-match'),mc=$('#fmt-match-caret');
    if(mt) mt.addEventListener('click',function(e){
      e.stopPropagation();matchToggle();});
    if(mc) mc.addEventListener('click',function(e){
      e.stopPropagation();matchMenuAt(mc);});
    /* the button clones, the caret chooses */
    var ad=$('#fmt-cmp-add'),ac=$('#fmt-cmp-add-caret');
    if(ad) ad.addEventListener('click',function(e){
      e.stopPropagation();cmpCloneNow();});
    if(ac) ac.addEventListener('click',function(e){
      e.stopPropagation();cmpAddMenu(ac);});
    /* a multi-selection opens every option; zero or one selected arms the
       same button so the missing objects can be clicked */
    var lk=$('#fmt-cmp-link');
    if(lk) lk.addEventListener('click',function(e){
      e.stopPropagation();lnkPickStart(lk);});
    /* the caret, and its rows close it as they act */
    var lw=wireMenuToggle('fmt-cmp-linkwrap','fmt-cmp-link-caret',
      'fmt-cmp-link-menu');
    if(lw) lw.menu.addEventListener('click',function(e){
      var b=e.target.closest&&e.target.closest('button');
      if(b&&!b.disabled) overlayHide(lw.menu);
    },true);
    /* everything about the selected object, in one pop-up */
    var oi=$('#fmt-info');
    if(oi) oi.addEventListener('click',function(e){
      e.stopPropagation();objInfoOpen(oi);});
    var ul=$('#fmt-cmp-unlink');
    if(ul) ul.addEventListener('click',function(e){
      e.stopPropagation();cmpUnlinkSel();});
    var fd=$('#fmt-cmp-find');
    if(fd) fd.addEventListener('click',function(e){
      e.stopPropagation();
      var s2=pres.slides[cur],a2=annotByIdx(s2,selAnnot);
      if(a2&&a2.cmp) cmpInstMenu(a2.cmp,fd);
    });
    /* one switch per link, pressed when it is on */
    CMP_SWITCHES.forEach(function(r){
      var lb=$('#fmt-lk-'+r[0]);
      if(lb) lb.addEventListener('click',function(e){
        e.stopPropagation();
        /* Size is Width and Height, Position six edges: the rows */
        if(r[0]==='size'||r[0]==='place') cmpShareOpen(lb);
        else cmpToggleLink(r[0]);});
    });
    /* the button that needs nothing selected */
    var pk=$('#et-clone');
    if(pk) pk.addEventListener('click',function(e){
      e.stopPropagation();cmpPickMenu(pk);});
    var lpClose=$('#linkpane-close');
    if(lpClose) lpClose.addEventListener('click',function(){
      paneHide('linkpane');});
    $$('.linkpane-tab',deckEl).forEach(function(b){
      b.addEventListener('click',function(){
        cmpPaneTab=b.dataset.linktab||'create';renderLinkPane();});});
    cmpDoorSync();
  }
  /* A clone from nothing selected. The menu lists the deck's sets; a row
     puts a clone of that set on this slide (in its remembered spot if the
     set is place-linked, else the middle) with the content of its first
     instance (cmpSeed), selected and ready to drag. The button greys when
     there is no set to place. */
  function cmpDoorSync(){
    var b=$('#et-clone'); if(!b) return;
    var n=cmpList().length;
    b.disabled=!n;
    b.title=n
      ?('Put a clone of one of this '+(kindWord(presKind(pres))||'presentation')
        +'\u2019s '+n+' clone set'
        +(n===1?'':'s')+' on this slide')
      :('Make a clone first: select an object, then press Object › '
        +'Clone');
  }
  function cmpPickMenu(btn){
    var old=$('#cmp-pick-menu'); if(old){overlayDrop(old);return;}
    var list=cmpList();
    var m=document.createElement('div');
    m.className='sh-menu match-menu cmp-menu';m.id='cmp-pick-menu';
    menuHead(m,'a clone of');
    if(!list.length){
      menuHead(m,'no clone sets yet');
    }
    list.forEach(function(c){
      var def=cmpStore()[c.id]||{};
      var here=cmpInstances(c.id).some(function(g){return g.si===cur;});
      var b=document.createElement('button');
      b.className='dbtn vw-opt';b.type='button';
      b.innerHTML=bic('group')+' '+esc(c.name)
        +' <span class="fh-n">'+c.n+(c.n===1?' thing':' things')
        +(here?', one here already':'')+'</span>';
      b.title=cmpHasPlace(def)
        ?'In the spot every clone of this set shares'
        :'In the middle of the slide';
      /* a place-linked set shares one spot, so a second on this slide would
         sit exactly on top of the first (the Object tab's Add a clone
         refuses it for the same reason) */
      if(here&&cmpHasPlace(def)){
        b.disabled=true;
        b.title='This slide has one; clones of this set share one spot';
      }
      b.addEventListener('click',function(e){
        e.stopPropagation();overlayDrop(m);
        var k=cmpPlace(c.id,null,cur,null,false);
        toast(k?('Clone of \u201c'+c.name+'\u201d added')
          :'Nothing was added');
      });
      m.appendChild(b);
    });
    overlayMount(btn,m);
  }
  function cmpInstMenu(id,btn){
    var old=$('#cmp-inst-menu'); if(old) old.remove();
    var def=cmpStore()[id]||{};
    var list=cmpInstances(id);
    var m=document.createElement('div');
    m.className='sh-menu match-menu';m.id='cmp-inst-menu';
    /* each row says "Slide N" and what the clone there is, and marks the
       one currently shown */
    menuHead(m,(def.loose?'Linked objects':('\u201c'+(def.name
      ||'this component')+'\u201d'))+' \u2014 '+list.length
      +(def.loose?' objects':(' clone'+(list.length===1?'':'s'))));
    if(!list.length) menuHead(m,'nothing is using it yet');
    list.forEach(function(g){
      var sl=(pres.slides||[])[g.si];
      var b=document.createElement('button');
      b.className='dbtn vw-opt';
      var first=(sl.annots||[])[g.idxs[0]];
      var t=document.createElement('span');
      t.textContent='Slide '+slideNo(g.si)+', '
        +(first?annotLabel(first):slideTitle(sl))
        +(g.idxs.length>1?(' and '+(g.idxs.length-1)+' more'):'');
      b.appendChild(t);
      if(g.si===cur&&(selSet.indexOf(g.idxs[0])>=0
         ||selAnnot===g.idxs[0])) b.classList.add('here');
      b.title='Go to slide '+slideNo(g.si)+' with this instance selected';
      b.addEventListener('click',function(e){
        e.stopPropagation();m.remove();
        cmpGoTo(g);
        toast('Slide '+slideNo(g.si)+' — this instance is selected');
      });
      m.appendChild(b);
    });
    overlayMount(btn,m);               /* on the overlay stack */
    if(!btn){
      m.style.position='fixed';m.style.zIndex='240';
      m.style.right='auto';m.style.bottom='auto';
      var sr=stage.getBoundingClientRect();
      m.style.left=Math.round(Math.max(8,
        sr.left+sr.width/2-(m.offsetWidth||180)/2))+'px';
      m.style.top=Math.round(sr.top+40)+'px';
    }
  }
  function cmpInstances(id){
    var seen={},out=[];
    (pres.slides||[]).forEach(function(sl,si){
      (sl.annots||[]).forEach(function(a,i){
        if(!a||a.cmp!==id||!a.cinst) return;
        var key=si+'|'+a.cinst;
        if(!seen[key]){seen[key]={si:si,inst:a.cinst,idxs:[]};
          out.push(seen[key]);}
        seen[key].idxs.push(i);
      });
    });
    return out;
  }
  /* Push: this instance becomes the definition, and every other instance
     follows. Content never travels — each instance keeps its own words
     and its own figure, which is the per-instance override the task
     asked for and which MATCH_PROPS gives for free. */
  function cmpPush(id,si,inst,quiet){
    var def=cmpStore()[id]; if(!def) return 0;
    var sl=(pres.slides||[])[si]; if(!sl) return 0;
    var layer=(si===cur)?stage.querySelector('.annot-layer'):null;
    var mine=[];
    (sl.annots||[]).forEach(function(a,i){
      if(a&&a.cmp===id&&a.cinst===inst) mine.push({i:i,a:a});});
    if(!mine.length) return 0;
    mine.sort(function(p,q){return (p.a.ci||0)-(q.a.ci||0);});
    var bb={l:1e9,t:1e9,r:-1e9,b:-1e9};
    mine.forEach(function(x){
      var r=layer?annotRectPct(layer,sl,x.i):null;
      if(!r&&x.a.w!=null) r={l:x.a.x,t:x.a.y,
        r:x.a.x+x.a.w,b:x.a.y+x.a.h};
      if(!r&&x.a.k==='arrow') r={l:Math.min(x.a.x1,x.a.x2),
        r:Math.max(x.a.x1,x.a.x2),t:Math.min(x.a.y1,x.a.y2),
        b:Math.max(x.a.y1,x.a.y2)};
      if(!r) return;
      x.r=r;
      bb.l=Math.min(bb.l,r.l);bb.t=Math.min(bb.t,r.t);
      bb.r=Math.max(bb.r,r.r);bb.b=Math.max(bb.b,r.b);});
    var W=Math.max(0.01,bb.r-bb.l),H=Math.max(0.01,bb.b-bb.t);
    def.w=W;def.h=H;
    if(cmpHasPlace(def)){def.x=bb.l;def.y=bb.t;}   /* the spot */
    def.items=mine.map(function(x){
      var a=lineDrawn(layer,sl,x.a,x.i),it={k:a.k,props:cmpLookOf(a)};
      if(a.k==='arrow'){
        it.rel={x1:(a.x1-bb.l)/W,y1:(a.y1-bb.t)/H,
                x2:(a.x2-bb.l)/W,y2:(a.y2-bb.t)/H};
        if(Array.isArray(a.mid)) it.rel.mid=a.mid.map(function(m){
          return [(m[0]-bb.l)/W,(m[1]-bb.t)/H];});
      } else if(x.r){
        it.rel={x:(x.r.l-bb.l)/W,y:(x.r.t-bb.t)/H,
                w:(x.r.r-x.r.l)/W,h:(x.r.b-x.r.t)/H};
      } else it.rel={x:0,y:0,w:1,h:1};
      if(a.shape) it.shape=a.shape;
      if(a.adj) it.adj=deep(a.adj);   /* a shape with words in it */
      if(a.nohead) it.nohead=a.nohead;
      return it;
    });
    /* and the figure-caption tie. cmpMake derives `capOfIdx` (which item
       in the definition each caption belongs to) and cmpPlace reads it to
       mint a fresh cap/capOf pair per placement. This function rebuilds
       `def.items` from scratch, so it must derive it again or the first
       "Push this look" would delete the tie, and instances placed
       afterwards would get an untied caption, which renders '[not a
       caption]' (35-arranging.js). Same derivation as cmpMake's, over this
       function's own list. */
    var capMember={};
    mine.forEach(function(x,n){
      if(x.a&&x.a.cap) capMember[x.a.cap]=n;});
    mine.forEach(function(x,n){
      if(!x.a||!x.a.capOf) return;
      var fn=capMember[x.a.capOf];
      if(fn!=null&&fn!==n&&def.items[n]) def.items[n].capOfIdx=fn;
    });
    return cmpSyncAll(id,si,inst,quiet);
  }
  /* re-stamps every other instance from the definition. The origin is the
     instance's own top-left corner, so a dragged instance stays where it
     was put, unless the set is place-linked: then the origin is the
     definition's spot and every clone goes there. `quiet` is for a call
     from a follow inside markDirty: no history entry of its own, and the
     repaint keeps the layer that exists. */
  function cmpSyncAll(id,skipSi,skipInst,quiet){
    var def=cmpStore()[id]; if(!def) return 0;
    var n=0,onCur=false,L=cmpLinks(def);
    /* the clone that changed, member by member: where content, crop and
       animation come from */
    var srcBy={},srcSl=(pres.slides||[])[skipSi];
    ((srcSl&&srcSl.annots)||[]).forEach(function(a){
      if(a&&a.cmp===id&&a.cinst===skipInst) srcBy[a.ci]=a;});
    cmpInstances(id).forEach(function(g){
      if(g.si===skipSi&&g.inst===skipInst) return;
      var sl=pres.slides[g.si];
      /* An earlier instance on this slide may have spliced obsolete
         members, so the indexes cmpInstances captured before the loop
         are already stale. Resolve this instance from the live array. */
      var mine=[];
      (sl.annots||[]).forEach(function(a,i){
        if(a&&a.cmp===id&&a.cinst===g.inst) mine.push({i:i,a:a});
      });
      if(!mine.length) return;
      var ox=1e9,oy=1e9;
      mine.forEach(function(x){
        var a=x.a;
        ox=Math.min(ox,a.k==='arrow'?Math.min(a.x1,a.x2):(a.x||0));
        oy=Math.min(oy,a.k==='arrow'?Math.min(a.y1,a.y2):(a.y||0));
      });
      var ownX=ox,ownY=oy;
      if(cmpHasPlace(def)&&def.x!=null){ox=def.x;oy=def.y||0;}
      var nextOrd=function(){return nextAnimOrder(sl);};
      var W=def.w||20,H=def.h||20;
      /* the definition may have gained or lost members. Extra instance
         items are removed, missing ones are added — an instance that
         silently kept an old member would not be an instance. */
      var byCi={};
      mine.forEach(function(x){byCi[x.a.ci]=x;});
      (def.items||[]).forEach(function(it,k){
        var hit=byCi[k];
        if(hit){
          var a=hit.a;
          /* what is linked, and nothing else: content only when its switch
             is on (it is off in every older kind), and a place-linked
             clone keeps its own look as well */
          cmpCarry(a,it,srcBy[k],L,nextOrd,def.loose);
          if(L.size) cmpPlaceOne(a,it,ox,oy,W,H);
          else if(L.place) cmpShift(a,ox-ownX,oy-ownY);
          /* an edge or one size, from the clone that changed */
          var edges=CMP_EDGES.filter(function(q){return L[q];});
          if(edges.length&&srcBy[k])
            lnkApply({si:skipSi,a:srcBy[k],
              i:(srcSl.annots||[]).indexOf(srcBy[k])},
              {si:g.si,a:a,i:(sl.annots||[]).indexOf(a)},edges);
          delete byCi[k];
        } else {
          /* a member the set gained starts as that member of the clone
             that changed, as a placed clone does (cmpSeed) */
          var na=cmpSeed(srcBy[k],it);
          na.cmp=id;na.ci=k;na.cinst=g.inst;
          Object.keys(it.props||{}).forEach(function(p){
            na[p]=(typeof it.props[p]==='object'&&it.props[p])
              ?deep(it.props[p]):it.props[p];});
          if(it.shape) na.shape=it.shape;
          if(it.adj) na.adj=deep(it.adj);
          if(it.nohead) na.nohead=it.nohead;
          cmpPlaceOne(na,it,ox,oy,W,H);
          sl.annots.push(na);
        }
      });
      var was=sl.annots.slice();
      Object.keys(byCi).forEach(function(k){
        var at=sl.annots.indexOf(byCi[k].a);
        if(at>=0) sl.annots.splice(at,1);
      });
      retieAfter(sl,was);   /* arrows tied past a removed member */
      if(g.si===cur) onCur=true;
      n++;
    });
    if(quiet){if(n) cmpRepaint(onCur);}
    else {markDirty();refresh();}
    return n;
  }
  function cmpDetach(si,inst){
    var sl=(pres.slides||[])[si]; if(!sl) return 0;
    var n=0;
    mastKeep();
    (sl.annots||[]).forEach(function(a){
      if(!a||a.cinst!==inst) return;
      delete a.cmp;delete a.ci;delete a.cinst;n++;});
    if(!n) return 0;
    markDirty();
    var l=stage.querySelector('.annot-layer');
    if(l){renderAnnots(l,sl);paintSel(l);}
    return n;
  }
  /* ---- The arrangements dialog ----
     The library on the left, drawn; the per-slide suggestions on the right,
     ticked but overridable. Nothing is applied until the user confirms. */
  (function(){
    var dlg=$('#ar-dlg'); if(!dlg) return;
    var pickFor={};      /* slide index -> arrangement id, '' = leave it */
    function chosen(){
      var out=[];
      (pres.slides||[]).forEach(function(sl,i){
        var id=pickFor[i];
        if(id) out.push({i:i,arr:arrById(id)});
      });
      return out.filter(function(e){return e.arr;});
    }
    function sync(){
      var n=chosen().length,c=$('#ar-count');
      if(c) c.textContent=n?(n+' slide'+(n===1?'':'s')+' will be re-laid '
        +'out'):'No slides ticked';
      var ok=$('#ar-ok');
      if(ok){ok.disabled=!n;
        /* the ribbon's verb: a layout is applied to slides */
        ok.textContent=n?('Apply to '+n+' slide'+(n===1?'':'s')):'Apply';}
    }
    /* the thumbnail of what it would arrange to. miniDiagram draws any
       slide-shaped thing, and an arrangement is a slide, so this is free
       and cannot drift from what the canvas would render. */
    function arrThumb(arr){
      return miniDiagram({layout:'blank',panes:[],annots:arr.annots||[]});
    }
    function buildLib(){
      var host=$('#ar-lib'); if(!host) return;
      host.innerHTML='';
      var list=arrList();
      if(!list.length){
        host.innerHTML='<div class="selpane-empty">None saved yet.</div>';
        return;
      }
      list.forEach(function(a){
        var row=document.createElement('div');row.className='ar-row';
        var th=document.createElement('div');th.className='ar-th';
        th.appendChild(arrThumb(a));
        row.appendChild(th);
        var mid=document.createElement('div');mid.className='ar-mid';
        var nm=document.createElement('input');
        nm.className='ar-name';nm.type='text';nm.value=a.label||'';
        nm.title='What to call this arrangement';
        nm.addEventListener('keydown',keysHeld);
        nm.addEventListener('blur',function(){
          var v=nm.value.trim(); if(!v||v===a.label) return;
          var l=arrList();
          l.forEach(function(x){if(x.id===a.id) x.label=v;});
          arrSave(l);buildLib();buildSug();
        });
        mid.appendChild(nm);
        var sub=document.createElement('div');
        sub.className='ar-sub';
        sub.textContent=(a.annots||[]).length+' item'
          +((a.annots||[]).length===1?'':'s')
          +(a.page==='poster'?', poster':'');
        mid.appendChild(sub);
        row.appendChild(mid);
        var ctr=document.createElement('span');ctr.className='fp-ctr';
        [['⤓',function(){
            /* apply it to the slide you are on, right now — the shortest
               path from "that one" to "do it" */
            var n=arrApply(a,cur);
            if(!n){toast('Nothing on this slide matches that '
              +'arrangement');return;}
            markDirty();refresh();buildSug();
            toast(n+' item'+(n===1?'':'s')+' re-laid out on this slide');
          },'Use it on this slide now'],
         [bic('exit'),function(){
            arrSave(arrList().filter(function(x){return x.id!==a.id;}));
            Object.keys(pickFor).forEach(function(k){
              if(pickFor[k]===a.id) delete pickFor[k];});
            buildLib();buildSug();sync();
          },'Forget this arrangement']]
          .forEach(function(pr){
            var b=document.createElement('button');
            b.className='film-mini';b.innerHTML=pr[0];b.title=pr[2];
            b.setAttribute('aria-label',pr[2]);
            b.addEventListener('click',function(ev){
              ev.stopPropagation();pr[1]();});
            ctr.appendChild(b);
          });
        row.appendChild(ctr);
        host.appendChild(row);
      });
    }
    function buildSug(){
      var host=$('#ar-sug'); if(!host) return;
      host.innerHTML='';
      var list=arrList();
      if(!list.length){
        host.innerHTML='<div class="selpane-empty">Save a layout first.'
          +'</div>';
        return;
      }
      (pres.slides||[]).forEach(function(sl,i){
        var row=document.createElement('label');
        row.className='find-ck ar-srow';
        var ck=document.createElement('input');ck.type='checkbox';
        ck.checked=!!pickFor[i];
        /* Not disabled when empty: clearing a suggestion and taking one
           up are the same control, and a checkbox you cannot tick is a
           checkbox that looks broken */
        ck.addEventListener('change',function(){
          if(!ck.checked) pickFor[i]=''; else {
            var b=arrBest(sl); pickFor[i]=b?b.arr.id:'';
          }
          buildSug();sync();});
        row.appendChild(ck);
        var n=document.createElement('span');
        n.className='aa-slide-n';n.textContent=slideNo(i);
        row.appendChild(n);
        var t=document.createElement('span');
        t.className='ar-st';t.textContent=slideTitle(sl);
        row.appendChild(t);
        /* Which arrangement, changeable per slide: the suggestion is a
           starting point, not a verdict */
        var sel=document.createElement('select');
        sel.className='ar-ssel';
        var o0=document.createElement('option');
        o0.value='';o0.textContent='leave it';
        sel.appendChild(o0);
        list.forEach(function(a){
          var o=document.createElement('option');
          o.value=a.id;
          o.textContent=a.label+', '
            +Math.round(arrScore(a,sl)*100)+'%';
          sel.appendChild(o);
        });
        sel.value=pickFor[i]||'';
        sel.addEventListener('click',function(e){e.stopPropagation();});
        sel.addEventListener('change',function(){
          pickFor[i]=sel.value;buildSug();sync();});
        row.appendChild(sel);
        host.appendChild(row);
      });
    }
    function seed(){
      pickFor={};
      (pres.slides||[]).forEach(function(sl,i){
        var b=arrBest(sl);
        /* only a confident match is ticked for you. A half-fitting
           arrangement offered as a default is how an automatic tool
           earns its reputation for wrecking things. */
        pickFor[i]=(b&&b.score>=0.75)?b.arr.id:'';
      });
    }
    function open(){seed();buildLib();buildSug();sync();dlg.hidden=false;}
    function close(){dlg.hidden=true;}
    $('#ar-close').addEventListener('click',close);
    $('#ar-cancel').addEventListener('click',close);
    dlg.addEventListener('click',function(e){if(e.target===dlg) close();});
    dlg.addEventListener('keydown',function(e){
      e.stopPropagation();
      if(e.key==='Escape'){e.preventDefault();close();}
    });
    /* saved looks, out and in */
    var arx=$('#ar-export');
    if(arx) arx.addEventListener('click',function(e){
      e.stopPropagation();libExport();});
    var ari=$('#ar-import');
    if(ari) ari.addEventListener('click',function(e){
      e.stopPropagation();
      libImport(function(){seed();buildLib();buildSug();sync();});
    });
    $('#ar-save').addEventListener('click',function(e){
      e.stopPropagation();
      var sl=pres.slides[cur];
      if(!sl||!(sl.annots||[]).length){
        toast('Lay something out on this slide first');return;}
      askText({title:'Save this slide\u2019s layout',label:'Call this layout',
        value:slideTitle(sl).slice(0,30)||'Layout',ok:'Save',
        note:'Kept in this browser, for every presentation you open here'},
      function(nm){
      if(nm==null) return;
      nm=nm.trim(); if(!nm) return;
      var l=arrList();
      l.push(arrFromSlide(sl,nm));
      arrSave(l);
      /* re-seed: the suggestions were computed against a library that did
         not contain this yet — and on the first save that library was
         empty, so nothing was suggested at all */
      seed();buildLib();buildSug();sync();
      toast('“'+nm+'” saved — offered on every presentation you open here');
      });
    });
    $('#ar-all').addEventListener('click',function(){
      (pres.slides||[]).forEach(function(sl,i){
        var b=arrBest(sl);
        if(b&&b.score>0) pickFor[i]=b.arr.id;});
      buildSug();sync();});
    $('#ar-none').addEventListener('click',function(){
      pickFor={};buildSug();sync();});
    $('#ar-ok').addEventListener('click',function(){
      var list=chosen(),moved=0;
      list.forEach(function(e){moved+=arrApply(e.arr,e.i);});
      close();
      if(!moved){toast('Nothing on those slides matched');return;}
      markDirty();refresh();
      toast(moved+' item'+(moved===1?'':'s')+' re-laid out across '
        +list.length+' slide'+(list.length===1?'':'s')
        +'. Ctrl+Z undoes the lot.');
    });
    window.SemDeckArrange=open;
  })();
  /* ---- The style-set gallery ----
     Every card is set in the type it offers, because a look is chosen by
     looking, as the Styles menu's rows are specimens rather than a list of
     point sizes. */
  (function(){
    var dlg=$('#ss-dlg'); if(!dlg) return;
    function unstyledCount(){
      return stdBoxes().filter(function(p){
        return !(p.a.style&&STYLE_DEFAULTS[p.a.style]);}).length;
    }
    function card(t){
      var c=document.createElement('button');
      c.className='ss-card';c.type='button';
      var h=document.createElement('div');h.className='ss-name';
      h.textContent=t.label;
      if(t.mine){
        var chip=document.createElement('span');
        chip.className='ss-mine';chip.textContent='yours';
        h.appendChild(chip);
      }
      c.appendChild(h);
      /* the specimen: three real lines at the set's own relative sizes,
         scaled to fit the card rather than to the page */
      var spec=document.createElement('div');spec.className='ss-spec';
      [['title','Title'],['h2','A heading'],
       ['body','Body text that runs on a little.'],
       ['caption','A caption']].forEach(function(pr){
        var d=(t.styles||{})[pr[0]]; if(!d) return;
        var ln=document.createElement('div');
        ln.className='ss-line';ln.textContent=pr[1];
        ln.style.fontSize=Math.max(8,Math.min(23,d.size*2.5))+'px';
        ln.style.fontWeight=d.b?'700':'400';
        if(d.i) ln.style.fontStyle='italic';
        if(d.font) ln.style.fontFamily=fontCss(d.font);
        /* a slide's colour, readable on the card where the style has no
           ground of its own */
        if(d.color) ln.style.color=d.bg&&d.bg!=='none'?tokVal(d.color)
          :'color-mix(in srgb,'+tokVal(d.color)+' 50%,var(--chrome-ink))';
        if(d.lh) ln.style.lineHeight=d.lh;
        specimenGround(ln,d);       /* a colour set is chosen by looking */
        spec.appendChild(ln);
      });
      c.appendChild(spec);
      var note=document.createElement('div');
      note.className='ss-note';note.textContent=t.note||'';
      c.appendChild(note);
      if(t.mine){
        var x=document.createElement('span');
        x.className='ss-del';x.innerHTML=bic('exit');
        x.title='Forget this set';
        x.addEventListener('click',function(e){
          e.stopPropagation();
          saveMyStyleSets(myStyleSets().filter(function(m){
            return m.id!==t.id;}));
          build();
        });
        c.appendChild(x);
      }
      c.addEventListener('click',function(){
        var auto=$('#ss-auto');
        var r=(auto&&auto.checked)?autoStyleDeck(t.id)
          :{named:0,styled:applyStyleSet(t.id),set:t};
        markDirty();refresh();build();
        if(onClose) onClose();   /* the screen underneath follows */
        var msg='“'+t.label+'” applied';
        if(r&&r.named) msg+=' — '+r.named+' box'+(r.named===1?'':'es')
          +' were named from their size first';
        else if(r&&!r.styled) msg+=' — but no box here has a named style, so nothing moved. Tick the box below to name them.';
        toast(msg+(r&&r.styled?'. Ctrl+Z undoes it.':''));
      });
      return c;
    }
    /* A theme card: five chips from the theme's own palette (page, box,
       heading, ink, accent), so a colour is chosen by looking. They are
       painted with tokValIn rather than tokVal, because the deck's current
       palette is exactly what the card is not. */
    /* the page a theme card is painted on is the page the deck will have:
       the deck's own while the tick box is off, so a heading that will not
       read on it is seen not reading here */
    var keptPage='';
    function themeCard(t){
      var c=document.createElement('button');
      c.className='ss-card ss-theme';c.type='button';
      var pal=themePalette(t);
      if(keptPage) pal.page=keptPage;
      var h=document.createElement('div');h.className='ss-name';
      h.textContent=t.label;
      if(t.mine){
        var chip=document.createElement('span');
        chip.className='ss-mine';chip.textContent='yours';
        h.appendChild(chip);
      }
      c.appendChild(h);
      var sw=document.createElement('div');sw.className='ss-chips';
      sw.style.background=pal.page;
      ['surface','heading','ink','accent','quiet'].forEach(function(k){
        var s=document.createElement('span');
        s.className='ss-chip';s.style.background=pal[k];
        s.title=(TOKEN_LABELS[k]||k)+' '+pal[k];
        sw.appendChild(s);
      });
      /* one specimen line in the theme's heading and body colours,
         on the theme's page, over the theme's box */
      var spec=document.createElement('div');spec.className='ss-tspec';
      spec.style.background=pal.page;
      var hd=(t.styles||{}).h1||{},bd=(t.styles||{}).body||{};
      var l1=document.createElement('div');l1.textContent='A heading';
      l1.style.color=tokValIn(hd.color||'@heading',pal);
      l1.style.fontWeight='700';
      if(hd.bg&&hd.bg!=='none'){l1.style.background=tokValIn(hd.bg,pal);
        l1.style.padding='1px 6px';l1.style.borderRadius='4px';}
      var l2=document.createElement('div');l2.textContent='Body text';
      l2.style.color=tokValIn(bd.color||'@ink',pal);
      if(bd.bg&&bd.bg!=='none'){l2.style.background=tokValIn(bd.bg,pal);
        l2.style.padding='1px 6px';l2.style.borderRadius='4px';}
      spec.appendChild(l1);spec.appendChild(l2);
      c.appendChild(sw);c.appendChild(spec);
      var note=document.createElement('div');
      note.className='ss-note';note.textContent=t.note||'';
      c.appendChild(note);
      if(t.mine){
        var x=document.createElement('span');
        x.className='ss-del';x.innerHTML=bic('exit');
        x.title='Forget this theme';
        x.addEventListener('click',function(e){
          e.stopPropagation();
          saveMyColourThemes(myColourThemes().filter(function(m){
            return m.id!==t.id;}));
          build();
        });
        c.appendChild(x);
      }
      c.addEventListener('click',function(){
        var n=applyColourTheme(t.id);
        var kept=!themeTakesPage();   /* whether the deck's own page colour is kept */
        markDirty();refresh();build();
        if(onClose) onClose();   /* the screen underneath follows */
        toast('\u201c'+t.label+'\u201d colours applied'
          +(n?' \u2014 '+n+' box'+(n===1?'':'es')+' recoloured':'')
          /* a sentence of its own when the page kept its colour */
          +(kept?'.':'')
          +(kept?(' The slide background stayed as it was'
            +(themeReadsOnPage()?'.':' — these colours suit another background, so some text is hard to read. Tick “Change the background too” and pick the theme again.')):''),
          kept?9000:6000);
      });
      return c;
    }
    function build(){
      var g=$('#ss-grid'); if(!g) return;
      g.innerHTML='';
      STYLE_SETS.forEach(function(t){g.appendChild(card(t));});
      myStyleSets().forEach(function(t){
        var m=deep(t);m.mine=1;
        g.appendChild(card(m));});
      var cg=$('#ss-cgrid');
      if(cg){
        keptPage=themeTakesPage()?'':tokens().c.page;   /* the page colour that was kept, if any */
        var bgck=$('#ss-bg');
        if(bgck) bgck.checked=!keptPage;
        cg.innerHTML='';
        COLOUR_THEMES.forEach(function(t){cg.appendChild(themeCard(t));});
        myColourThemes().forEach(function(t){
          var m=deep(t);m.mine=1;cg.appendChild(themeCard(m));});
      }
      var w=$('#ss-what'),n=unstyledCount();
      /* the count, or nothing; the tick box under it says what happens to
         them */
      if(w){
        w.textContent=n?(n+' text box'+(n===1?' has':'es have')
          +' no style yet.'):'';
        w.hidden=!n;
      }
      var aw=$('#ss-autowrap'); if(aw) aw.hidden=!n;
    }
    /* Bring the card just saved into view and light it briefly. The user's
       own sets go last in a band that scrolls, so a new one would land
       under the fold. */
    function showSaved(g){
      var c=g&&g.lastElementChild; if(!c) return;
      try{c.scrollIntoView({block:'nearest'});}catch(err){}
      c.classList.add('ss-new');
      setTimeout(function(){c.classList.remove('ss-new');},1600);
    }
    /* when opened from the Style system it sits over that screen
       (.over-design) and tells it when it closes, so the screen can redraw
       wearing the set that was picked */
    var onClose=null;
    function open(cb){
      onClose=(typeof cb==='function')?cb:null;
      dlg.classList.toggle('over-design',!!onClose);
      build();dlg.hidden=false;
    }
    function close(){
      dlg.hidden=true;dlg.classList.remove('over-design');
      var cb=onClose;onClose=null;
      if(cb) cb();
    }
    $('#ss-close').addEventListener('click',close);
    $('#ss-cancel').addEventListener('click',close);
    /* the tick box repaints the cards on the page they would get */
    var bgck=$('#ss-bg');
    if(bgck) bgck.addEventListener('change',function(){
      setThemeTakesPage(bgck.checked);build();});
    dlg.addEventListener('click',function(e){if(e.target===dlg) close();});
    dlg.addEventListener('keydown',function(e){
      e.stopPropagation();
      if(e.key==='Escape'){e.preventDefault();close();}
    });
    $('#ss-save').addEventListener('click',function(e){
      e.stopPropagation();
      askText({title:'Save this '+(kindWord(presKind(pres))||'presentation')
        +'\u2019s type as a style set',
        label:'Call this style set',value:'My set',ok:'Save',
        note:'Kept in this browser, for every presentation you open here'},
      function(nm){
      if(nm==null) return;
      nm=nm.trim(); if(!nm) return;
      var st={};
      styleOrder().forEach(function(id){
        var d=styleDef(id); if(!d) return;
        var o={size:d.size};
        /* the one vocabulary, so a saved set keeps the colours and the edge
           as well as the size and weight */
        STYLE_FIELDS.forEach(function(k){
          if(d[k]!==undefined) o[k]=d[k];});
        st[id]=o;
      });
      var list=myStyleSets();
      /* and the palette. A style's colour may be '@accent', and a saved set
         that carried the name without what it meant would resolve to the
         next deck's accent, or the default teal. tokens() is the resolved
         palette, so every name is present even on a deck that changed only
         one. applyStyleSet honours a set's tokens. */
      list.push({id:'ss'+Date.now().toString(36),label:nm,
        note:'Saved from “'+(pres.name||'a presentation')+'”.',styles:st,
        tokens:deep(tokens())});
      saveMyStyleSets(list);
      build();
      showSaved($('#ss-grid'));
      toast('“'+nm+'” saved for every presentation');
      });
    });
    /* saved looks, out and in */
    var ssx=$('#ss-export');
    if(ssx) ssx.addEventListener('click',function(e){
      e.stopPropagation();libExport();});
    var ssi=$('#ss-import');
    if(ssi) ssi.addEventListener('click',function(e){
      e.stopPropagation();libImport(build);});
    var cs=$('#ss-csave');
    if(cs) cs.addEventListener('click',function(e){
      e.stopPropagation();
      askText({title:'Save this '+(kindWord(presKind(pres))||'presentation')
        +'\u2019s colours as a theme',
        label:'Call this colour theme',value:'My colours',ok:'Save',
        note:'Kept in this browser, for every presentation you open here'},
      function(nm){
      if(nm==null) return;
      nm=nm.trim(); if(!nm) return;
      saveColourTheme(nm);
      build();
      showSaved($('#ss-cgrid'));
      toast('\u201c'+nm+'” saved for every presentation');
      });
    });
    /* the button on the row. The gallery would otherwise be reachable only
       as the first row of the Text styles menu, hidden behind a menu opened
       to tune one style. One button, with words and an icon, in the group
       that owns the deck's type. */
    var rb=$('#dsg-sets');
    if(rb) rb.addEventListener('click',function(e){
      e.stopPropagation();open();});
    window.SemDeckStyleSets=open;
  })();
  /* ---- One slide's layout, given to several ----
     The Match slide menu pulls: pick another slide and this one takes its
     arrangement. Making several slides agree would mean doing that once per
     slide, so this also pushes. The model is the slide currently shown,
     which is the one just got looking right. */
  (function(){
    var dlg=$('#ms-dlg'); if(!dlg) return;
    /* chosen, keyed on the slide object. None to begin with: one press of
       Copy must not re-lay the whole talk */
    var msOn=new WeakMap();
    function has(s){return !!s&&msOn.has(s)&&s!==pres.slides[cur];}
    function idxs(){
      var out=[];
      (pres.slides||[]).forEach(function(s,i){if(has(s)) out.push(i);});
      return out;
    }
    function words(){
      var n=idxs().length;
      return n?(n+' slide'+(n===1?'':'s')+' will be re-laid out')
        :'No slides chosen';
    }
    function sync(){
      var c=$('#ms-count'); if(c) c.textContent=words();
      var ok=$('#ms-ok'),n=idxs().length;
      if(ok){ok.disabled=!n;
        ok.textContent=n?('Copy to '+n+' slide'+(n===1?'':'s')):'Copy';}
    }
    function build(){
      var w=$('#ms-what');
      if(w) w.innerHTML='Takes the layout of '
        +'<span class="aa-chip">slide '+slideNo(cur)+'</span>.';
      var host=$('#ms-scope'); if(!host) return;
      host.innerHTML='';
      sectionRuns().forEach(function(r){
        if(r.id){
          var h=document.createElement('div');h.className='aa-sech';
          var hck=document.createElement('input');hck.type='checkbox';
          var on=0,tot=0,i;
          for(i=r.at;i<r.at+r.n;i++){
            if(i===cur) continue;
            tot++; if(has(pres.slides[i])) on++;
          }
          hck.checked=on>0;
          hck.indeterminate=on>0&&on<tot;
          hck.disabled=!tot;
          hck.addEventListener('change',function(){
            for(var j=r.at;j<r.at+r.n;j++){
              if(j===cur) continue;
              if(hck.checked) msOn.set(pres.slides[j],1);
              else msOn['delete'](pres.slides[j]);
            }
            build();sync();
          });
          h.appendChild(hck);
          var ht=document.createElement('span');
          ht.textContent=r.name;h.appendChild(ht);
          host.appendChild(h);
        }
        var grid=document.createElement('div');grid.className='aa-grid';
        for(var k=r.at;k<r.at+r.n;k++)(function(i2){
          var sl=pres.slides[i2]; if(!sl) return;
          var lab=document.createElement('label');
          lab.className='find-ck'+(i2===cur?' aa-no':'');
          var ck=document.createElement('input');ck.type='checkbox';
          ck.checked=has(sl);
          /* the model cannot also be a destination */
          ck.disabled=(i2===cur);
          ck.addEventListener('change',function(){
            if(ck.checked) msOn.set(sl,1); else msOn['delete'](sl);
            sync();});
          lab.appendChild(ck);
          var n2=document.createElement('span');
          n2.className='aa-slide-n';n2.textContent=slideNo(i2);
          lab.appendChild(n2);
          var t=document.createElement('span');
          t.className='aa-slide-t';
          t.textContent=(i2===cur)?(slideTitle(sl)+' (the model)')
            :slideTitle(sl);
          lab.appendChild(t);
          lab.title=t.textContent;
          grid.appendChild(lab);
        })(k);
        host.appendChild(grid);
      });
    }
    function open(){
      if((pres.slides||[]).length<2){
        toast('There is only one slide to match');return;}
      msOn=new WeakMap();
      build();sync();dlg.hidden=false;
    }
    function close(){dlg.hidden=true;}
    $('#ms-ok').addEventListener('click',function(){
      var list=idxs(),moved=0,none=0;
      list.forEach(function(i){
        var r=matchSlide(cur,i);
        if(!r) return;
        if(r.moved) moved+=r.moved; else none++;
      });
      close();
      if(!moved){toast('Nothing on those slides matched');return;}
      var msg=moved+' item'+(moved===1?'':'s')+' re-laid out across '
        +list.length+' slide'+(list.length===1?'':'s');
      if(none) msg+=' — '+none+' had nothing in common with this one';
      markDirty();refresh();
      toast(msg+'. Ctrl+Z undoes the lot.');
    });
    $('#ms-cancel').addEventListener('click',close);
    $('#ms-close').addEventListener('click',close);
    dlg.addEventListener('click',function(e){if(e.target===dlg) close();});
    dlg.addEventListener('keydown',function(e){
      e.stopPropagation();
      if(e.key==='Escape'){e.preventDefault();close();}
    });
    $('#ms-all').addEventListener('click',function(){
      (pres.slides||[]).forEach(function(s){msOn.set(s,1);});
      build();sync();});
    $('#ms-none').addEventListener('click',function(){
      msOn=new WeakMap();
      build();sync();});
    window.SemDeckMatchMany=open;
  })();
  /* pick which slide to match, from a small list of the others */
  function openMatchMenu(btn){
    var old=$('#match-menu'); if(old) old.remove();
    var m=document.createElement('div');
    m.className='sh-menu match-menu';m.id='match-menu';
    /* Giving this slide's layout first, because it is the one that scales:
       the current slide looks right and the rest should follow. Both point
       at thumbnails, so no number has to be looked up; the list below is
       for a number you know, and the dialog ticks the slides from a
       list. */
    [['to','Copy this layout to',
      'Then click each slide in the strip that should take this arrangement'],
     ['from','Take the layout of',
      'Then click the slide in the strip to copy']].forEach(function(o){
      var b=document.createElement('button');
      b.className='dbtn vw-opt';
      b.innerHTML=bic('swap')+' ';
      b.appendChild(document.createTextNode(o[1]));
      b.title=o[2];
      b.addEventListener('click',function(e){
        e.stopPropagation();overlayDrop(m);armSlideMatch(o[0]);});
      m.appendChild(b);
    });
    /* the saved-arrangements library, in the same menu: matching to another
       slide and matching to a saved layout are the same action with a
       different model, so they sit one click apart */
    var arr=document.createElement('button');
    arr.className='dbtn vw-opt';
    arr.innerHTML=bic('layouts')+' Arrangements';
    arr.title='Your saved layouts, and the slides they fit';
    arr.addEventListener('click',function(e){
      e.stopPropagation();overlayDrop(m);
      if(typeof window.SemDeckArrange==='function') window.SemDeckArrange();
    });
    m.appendChild(arr);
    menuHead(m,'or take it from');
    var any=false;
    (pres.slides||[]).forEach(function(sl,i){
      if(i===cur) return;
      any=true;
      var b=document.createElement('button');
      b.className='dbtn vw-opt';
      var n=document.createElement('span');n.className='fh-n';
      n.textContent=slideNo(i);b.appendChild(n);
      var t=document.createElement('span');
      t.textContent=slideTitle(sl);b.appendChild(t);
      b.addEventListener('click',function(e){
        e.stopPropagation();overlayDrop(m);
        var r=matchSlide(i,cur);
        if(!r) return;
        if(!r.moved){
          toast('Nothing on those slides matched');
          return;
        }
        markDirty();refresh();
        var note='Matched '+r.moved+' item'+(r.moved===1?'':'s')
          +' to slide '+slideNo(i);
        if(r.missing.length)
          note+=' — '+r.missing.length+' kind'
            +(r.missing.length===1?'':'s')+' here had nothing to match';
        toast(note);
      });
      m.appendChild(b);
    });
    if(!any) menuHead(m,'there is only one slide');
    overlayMount(btn,m);               /* on the overlay stack */
  }
  /* One worded menu for lining up, spacing out and stacking, under three
     headings. It leaves out what stands beside it: the turns and flips
     (Rotate has them), Bring to front and Send to back (buttons on the
     row), the size matches (Same size holds them all) and the look
     actions and Select all like this (Match). Each is still one click away
     on the same tab. */
  wireFloatDropdown('fmt-alignwrap','fmt-align-btn','fmt-align-menu',
    [['left','Align left edges'],
     ['top','Align top edges'],
     ['hcenter','Align centres in a column'],
     ['vmiddle','Align centres in a row'],
     ['right','Align right edges'],
     ['bottom','Align bottom edges'],
     /* align to the page, not to each other: these centre a whole group on
        the page without first selecting something at its edge. With one
        object selected the six above line it up with the page too. "on
        page" stays in the labels. */
     ['p:hcenter','Centre on page left to right'],
     ['p:vmiddle','Centre on page top to bottom'],
     ['p:both','Centre on page both ways'],
     /* left to right beside top to bottom, in words that say which way each
        row moves things ("across" and "down" read as one) */
     ['d:h','Equal gaps left to right'],
     ['d:v','Equal gaps top to bottom'],
     ['g:h','Push together left to right'],
     ['g:v','Push together top to bottom'],
     ['o:row','Arrange in a row'],
     ['o:grid','Arrange in a grid'],
     ['o:front','Bring to front'],
     ['o:forward','Bring forward'],
     ['o:backward','Send backward'],
     ['o:back','Send to back']],'al',
    function(what){
      if(what.indexOf('d:')===0){distributeSel(what.slice(2));return;}
      if(what.indexOf('p:')===0){centreOnPage(what.slice(2));return;}
      if(what.indexOf('g:')===0){closeGaps(what.slice(2));return;}
      if(what.indexOf('o:')===0){
        /* drive the original buttons so each keeps its one implementation */
        var b=$({row:'#fmt-arline',grid:'#fmt-argrid',
          forward:'#fmt-forward',backward:'#fmt-backward',
          front:'#fmt-front',back:'#fmt-back'
        }[what.slice(2)]);
        if(b) b.click();
        return;
      }
      alignSel(what);
    },function(what){
      /* These rows are created after the page-level data-ic replacement
         pass, so give them their SVG now rather than leaving an empty i. */
      var i=document.createElement('span');
      i.className='sh-opt-ic';i.innerHTML=arIc(what);return i;
    });
  /* Every row draws what it does. The orange line is what things line up
     on, or the gap that is measured. */
  function arIc(what){
    function r(x,y,w,h){return '<rect x="'+x+'" y="'+y+'" width="'+w
      +'" height="'+h+'" rx="1" fill="currentColor" fill-opacity=".4"/>';}
    function g(d){return '<path d="'+d+'" stroke="var(--accent)"/>';}
    function turn(b){return '<g transform="rotate(90 12 12)">'+b+'</g>';}
    var page='<rect x="3" y="3" width="18" height="18" rx="2"/>';
    var gaps=r(3,5,4,11)+r(10,5,4,11)+r(17,5,4,11)+g('M7.5 20h2M14.5 20h2');
    var push=r(7,6,4.5,12)+r(12.5,6,4.5,12)
      +g('M1.5 12h3M3 10.2L4.8 12L3 13.8M22.5 12h-3M21 10.2L19.2 12L21 13.8');
    var art={left:g('M4 3v18')+r(4,6,14,5)+r(4,14,9,5),
      hcenter:g('M12 3v18')+r(5,6,14,5)+r(7.5,14,9,5),
      right:g('M20 3v18')+r(6,6,14,5)+r(11,14,9,5),
      top:g('M3 4h18')+r(6,4,5,14)+r(14,4,5,9),
      vmiddle:g('M3 12h18')+r(6,5,5,14)+r(14,7.5,5,9),
      bottom:g('M3 20h18')+r(6,6,5,14)+r(14,11,5,9),
      'p:hcenter':page+g('M12 3v18')+r(8,6,8,6),
      'p:vmiddle':page+g('M3 12h18')+r(6,8,6,8),
      'p:both':page+g('M12 3v18M3 12h18')+r(8,9,8,6),
      'd:h':gaps,'d:v':turn(gaps),'g:h':push,'g:v':turn(push),
      'o:row':g('M2 12h20')+r(2.5,8.5,5,7)+r(9.5,8.5,5,7)+r(16.5,8.5,5,7),
      'o:grid':r(3,4,5,7)+r(9.5,4,5,7)+r(16,4,5,7)
        +r(3,13,5,7)+r(9.5,13,5,7)+r(16,13,5,7)};
    if(what==='o:forward') return bic('forward');
    if(what==='o:front') return bic('front');
    if(what==='o:back') return bic('back');
    if(what==='o:backward') return bic('backward');
    return '<svg class="bic" viewBox="0 0 24 24" fill="none" '
      +'stroke="currentColor" stroke-width="1.6" stroke-linecap="round" '
      +'stroke-linejoin="round" aria-hidden="true">'+(art[what]||'')+'</svg>';
  }
  /* ...and its headings, each before the first row it names, from the
     boot sequence (99-boot.js). arrangeMenuSync hides one whose rows are
     all hidden, and says what a single object lines up with. */
  function arrangeHeadsBoot(){
    var menu=$('#fmt-align-menu'); if(!menu||$('#ar-h-align')) return;
    [['left','Align','ar-h-align'],['d:h','Space','ar-h-space'],
     ['o:front','Order','ar-h-order']].forEach(function(p){
      var at=menu.querySelector('[data-al="'+p[0]+'"]'); if(!at) return;
      var h=document.createElement('div');
      h.className='hd-lab';h.id=p[2];h.textContent=p[1];
      menu.insertBefore(h,at);
    });
    /* a grid of how many: either number sets the other from how many
       objects are selected. arrangeMenuSync fills them in, arrangeGrid
       reads them. */
    var gb=menu.querySelector('[data-al="o:grid"]'); if(!gb) return;
    var ag=document.createElement('div');
    ag.className='ar-grid';ag.id='ar-grid';ag.hidden=true;
    ag.innerHTML='<label>Columns<input id="ar-cols" type="number" min="1" '
      +'step="1" inputmode="numeric"></label><label>Rows<input id="ar-rows" '
      +'type="number" min="1" step="1" inputmode="numeric"></label>';
    menu.insertBefore(ag,gb);ag.insertBefore(gb,ag.firstChild);
    ag.addEventListener('click',function(e){
      if(e.target!==gb&&!gb.contains(e.target)) e.stopPropagation();});
    var ci=$('#ar-cols',ag),ri=$('#ar-rows',ag);
    ci.addEventListener('input',function(){
      var c=parseInt(ci.value,10);
      if(c>0&&ag._n) ri.value=Math.ceil(ag._n/c);});
    ri.addEventListener('input',function(){
      var r=parseInt(ri.value,10);
      if(r>0&&ag._n) ci.value=Math.ceil(ag._n/r);});
  }
  /* The Align group's buttons wear the menu's drawings (arIc) and call the
     menu's functions (alignDo), so the row and the menu cannot disagree.
     Called from the boot sequence. */
  function alignRowBoot(){
    $$('.al-sm[data-al-do]').forEach(function(b){
      if(b._alWired) return;
      b._alWired=true;
      var v=b.getAttribute('data-al-do');
      /* the page's own pass drew a placeholder; this is the real one */
      var i=b.firstElementChild;
      if(i&&/^(svg|i)$/i.test(i.tagName)) i.outerHTML=arIc(v);
      else b.insertAdjacentHTML('afterbegin',arIc(v));
      b.addEventListener('click',function(){alignDo(v);});
    });
  }
  var arRowBtn=$('#fmt-arline');
  if(arRowBtn) arRowBtn.addEventListener('click',arrangeRow);
  var arGridBtn=$('#fmt-argrid');
  if(arGridBtn) arGridBtn.addEventListener('click',arrangeGrid);
  /* every size match, in one place: the three to the biggest that sat
     in Arrange, then the four to one of them */
  wireFloatDropdown('fmt-samewrap','fmt-same','fmt-same-menu',
    [['w','Match widths to the widest'],
     ['h','Match heights to the tallest'],
     ['both','Match width and height to the biggest'],
     ['last','Same size as the one selected last'],
     ['first','Same size as the one selected first'],
     ['largest','Same size as the largest'],
     ['smallest','Same size as the smallest']],'same',
    function(mode){sameSize(mode);});
  /* Shadow: each row wears its own shadow as its picture. A preset sets the
     direction, distance, blur and opacity and keeps a shadow's own colour,
     which is a separate setting; "No shadow" takes everything. The menu
     stays open after a pick, so the numbers under the presets show what
     the preset is made of. */
  wireFloatDropdown('fmt-shdwrap','fmt-shd','fmt-shd-menu',
    [['none','No shadow'],['soft','Soft'],['hard','Hard'],
     ['lift','Lifted']],'shd',
    function(v){
      fmtApply(function(a){
        if(!SHADOWABLE[a.k]) return;
        if(v==='none'){delete a.shadow;return;}
        var c=shadowNums(a).c;
        if(c){var o=shadowNums({shadow:v});o.c=c;a.shadow=shadowNorm(o);}
        else a.shadow=v;
      });
    },function(v){
      var sw=document.createElement('span');
      sw.className='shd-sw';
      if(SHADOWS[v]) sw.style.boxShadow=shadowCss(SHADOWS[v],0.6,true);
      return sw;
    },true);
  /* ---- Shadow options ----
     Under the four presets: the shadow's colour and its numbers. Built
     once, the first time showFmt sees a shadowable selection. The rows are
     re-valued by fxSyncAll, never rebuilt, because a row rebuilt under the
     pointer dies mid-drag. Each change is one setting of every selected
     object (shadowSet), and an object with no shadow starts from Soft. */
  function shadowOptsBuild(menu){
    /* the first shadowable selected object: the one the pressed state reads */
    function shdFirst(){
      var s=pres.slides[cur]; if(!s) return null;
      var ix=selIdxs().filter(function(i){
        var x=(s.annots||[])[i];return x&&SHADOWABLE[x.k];});
      return ix.length?s.annots[ix[0]]:null;
    }
    function shdColNow(){return shadowNums(shdFirst()).c;}
    var block=document.createElement('div');
    block.className='shd-opts';
    var hd=document.createElement('div');
    hd.className='hd-lab';hd.textContent='Shadow options';
    block.appendChild(hd);
    var none=document.createElement('div');
    none.className='shd-none';
    none.textContent='No shadow yet: changing a shadow option below starts '
      +'from Soft.';
    block.appendChild(none);
    var cr=document.createElement('div');
    cr.className='fx-row';
    var cl=document.createElement('span');
    cl.className='fx-lab';cl.textContent='Colour';
    cr.appendChild(cl);
    var btn=document.createElement('button');
    btn.type='button';btn.className='dbtn shd-col';btn.id='fmt-shd-col';
    btn.setAttribute('aria-haspopup','true');
    btn.setAttribute('aria-expanded','false');
    btn.title='Shadow colour';
    var sw=document.createElement('span');
    sw.className='shd-colsw';sw.setAttribute('aria-hidden','true');
    var nm=document.createElement('span');
    nm.className='shd-colname';nm.textContent='Black';
    btn.appendChild(sw);btn.appendChild(nm);
    btn.addEventListener('click',function(e){
      e.stopPropagation();
      /* the door again closes the picker */
      if(cpEl&&!cpEl.hidden&&cpTarget==='for'&&cpFor&&cpFor.anchor===btn){
        overlayHide(cpEl);return;}
      cpOpenFor(btn,{head:'Shadow colour',cur:shdColNow,fallback:'#000000',
        tokens:true,opaque:true,
        mut:function(c){return function(a){
          if(!SHADOWABLE[a.k]) return;
          var o=shadowNums(a); o.c=c;
          var n=shadowNorm(o);
          if(n==null) delete a.shadow; else a.shadow=n;};}});
    });
    cr.appendChild(btn);
    block.appendChild(cr);
    /* in the menu before the rows are made: a row finds its menu to guard
       its keys and to settle a preview when the menu closes */
    menu.appendChild(block);
    fxKeyGuard(menu);
    fxRange(block,{id:'fmt-shd-op',label:'Opacity',aria:'Shadow opacity',
      min:0,max:100,step:1,unit:'%',words:'percent',
      tip:'How solid the shadow is: 100% is solid',
      get:function(){return Math.round(shadowNums(shdFirst()).a*100);},
      put:function(v,commit){shadowSet('a',v/100,commit);}});
    /* 62B: Blur, Distance and Angle rows go here, in that order */
    /* the shadow's own numbers. The ranges hold the model's units (px of a
       page 720 tall, the presets' own); the fields show points on this
       page, to two places, so a preset's distance typed back as shown is
       that preset again (within SHADOW_TOL) */
    var shdPt=function(){return pagePt(pageOf(pres.slides[cur]))/SW_REF_H;};
    fxRange(block,{id:'fmt-shd-blur',label:'Blur',aria:'Shadow blur',
      min:0,max:100,step:0.5,unit:'pt',words:'points',digits:2,
      tip:'How soft the shadow\u2019s edge is, in points on this page: 0 is '
        +'a hard edge',
      show:function(v){return v*shdPt();},
      read:function(n){return n/shdPt();},
      get:function(){return shadowNums(shdFirst()).b;},
      put:function(v,commit){shadowSet('b',v,commit);}});
    fxRange(block,{id:'fmt-shd-dist',label:'Distance',aria:'Shadow distance',
      min:0,max:100,step:0.5,unit:'pt',words:'points',digits:2,
      tip:'How far the shadow falls from the object, in points on this page',
      show:function(v){return v*shdPt();},
      read:function(n){return n/shdPt();},
      get:function(){return shadowNums(shdFirst()).d;},
      put:function(v,commit){shadowSet('d',v,commit);}});
    fxRange(block,{id:'fmt-shd-ang',label:'Angle',aria:'Shadow angle',
      min:0,max:359,step:1,unit:'\u00b0',words:'degrees',
      tip:'The direction the shadow falls: 0\u00b0 to the right, 90\u00b0 '
        +'straight down',
      get:function(){
        var g=+shadowNums(shdFirst()).ang||0;return ((g%360)+360)%360;},
      put:function(v,commit){shadowSet('ang',v,commit);}});
  }
  function shadowOptsSync(){
    var menu=$('#fmt-shd-menu'); if(!menu) return;
    if(!menu.querySelector('.shd-opts')) shadowOptsBuild(menu);
    var s=pres.slides[cur],all=[];
    if(s) selIdxs().forEach(function(i){
      var x=(s.annots||[])[i]; if(x&&SHADOWABLE[x.k]) all.push(x);});
    var c=shadowNums(all[0]||null).c,k=tokRef(c);
    var sw=menu.querySelector('.shd-colsw');
    if(sw) sw.style.background=shadowRgba(c||'#000000',1);
    var nm=menu.querySelector('.shd-colname');
    if(nm) nm.textContent=!c?'Black':k?(TOKEN_LABELS[k]||k)
      :String(c).toUpperCase();
    /* read aloud, the button says what it sets as well
       as the colour it shows ("Black, button" said neither) */
    var cb=menu.querySelector('#fmt-shd-col');
    if(cb&&nm) cb.setAttribute('aria-label','Shadow colour: '+nm.textContent);
    var none=menu.querySelector('.shd-none');
    if(none) none.hidden=!all.length||!all.every(function(x){
      return shadowNums(x).none;});
  }
  /* Rotate offers PowerPoint's four, then the small steps. Two rows of
     three: the quarter turn and a flip, the 15 degree steps and the other
     flip. Straighten is on the angle row under them (rotDegBoot), beside
     the angle it sets to 0. */
  /* the flips in the words the toasts and Help use ("Flip left to right") */
  /* Flip alone. The Angle box beside it turns an object, with its own
     arrows, so Rotate has no turns. */
  wireFloatDropdown('fmt-rotwrap','fmt-rot','fmt-rot-menu',
    [['f:h','Flip left to right'],['f:v','Flip top to bottom']],'rot',
    function(v){flipSel(v.slice(2));},
    function(){
      var i=document.createElement('span');
      i.innerHTML=bic('swap');
      return i.firstChild;
    });
  /* Straighten, at the foot of Flip, and the angle's arrows: a click is 1
     degree, Shift+click 15, Alt+click a tenth, and holding keeps going.
     One undo step for a
     press however long. Called from the boot sequence (99-boot.js). */
  function rotDegBoot(){
    var menu=$('#fmt-rot-menu');
    if(menu){
      var st=document.createElement('button');
      st.type='button';st.id='fmt-rot-0';st.className='dbtn rot-deg-0';
      st.innerHTML=bic('reset')+' Straighten';
      st.title='Turn back to 0°; a line goes level or upright';
      st.addEventListener('click',function(e){
        e.stopPropagation();turnSel(0);overlayHide(menu);});
      menu.appendChild(st);
    }
    var inp=$('#rb-rot');
    [['#rb-rot-up',1],['#rb-rot-dn',-1]].forEach(function(p){
      var b=$(p[0]); if(!b||!inp) return;
      var hold=0,rep=0;
      function step(big,fine){
        inp.value=String(rotStep(parseFloat(inp.value)||0,p[1],big,fine));
        inp.dispatchEvent(new Event('input',{bubbles:true}));
      }
      function stop(){
        clearTimeout(hold);clearInterval(rep);hold=rep=0;
        document.removeEventListener('mouseup',stop,true);
        fmtApply(function(){});   /* the press is one undo entry */
      }
      b.addEventListener('mousedown',function(e){
        e.preventDefault();e.stopPropagation();
        if(e.button!==0) return;
        var big=e.shiftKey,fine=e.altKey;
        step(big,fine);
        hold=setTimeout(function(){
          rep=setInterval(function(){step(big,fine);},70);},380);
        document.addEventListener('mouseup',stop,true);
      });
      /* (the mouse has stepped already; Enter and Space come here) */
      b.addEventListener('click',function(e){
        e.stopPropagation();
        if(e.detail===0){step(e.shiftKey,e.altKey);stop();}
      });
    });
  }
  var capBtn=$('#fmt-caption');
  if(capBtn) capBtn.addEventListener('click',function(){
    if(typeof selAnnot!=='number') return;
    var s3=pres.slides[cur],fa=s3&&(s3.annots||[])[selAnnot];
    if(!fa) return;
    var figs=capFigs();
    if(figs.length>1){captionSeveral(figs);return;}
    /* the same two states the button is showing */
    var ci=fa.cap?capOfFig(s3,fa):-1;
    /* The second state removes the caption. Untie caption would leave the
       words on the slide as a loose box, which then has to be found and
       deleted. Untie keeps its row on the right-click menu. The figure
       keeps its id, so a caption added again takes the same number and
       every reference to it comes back. */
    if(ci>=0){
      var before=s3.annots.slice(),ends=tiedEnds(s3);
      s3.annots.splice(ci,1);
      retieAfter(s3,before,ends);
      var fi=s3.annots.indexOf(fa);
      markDirty();
      var l3=stage.querySelector('.annot-layer');
      if(l3){renderAnnots(l3,s3);selectAnnot(l3,fi);}
      showFmt();
      toast('Caption removed. Ctrl+Z puts it back');
      return;
    }
    addCaption(selAnnot);
  });
  /* a caption's other actions on the row: the same functions the
     right-click rows call */
  function capBtnWire(id,fn){
    var b=$(id);
    if(b) b.addEventListener('click',function(e){
      e.stopPropagation();
      var s3=pres.slides[cur]; if(!s3) return;
      fn(s3,selIdxs(),s3.annots||[]);
      showFmt();
    });
  }
  capBtnWire('#fmt-captie',function(s3,cs,an){
    if(cs.length!==2) return;
    var fi=capTarget(an[cs[0]])?cs[0]:cs[1],ti=(fi===cs[0])?cs[1]:cs[0];
    if(tieCaption(fi,ti))
      toast('Caption attached. Its figure number updates when slides move');
  });
  capBtnWire('#fmt-capnum',function(s3,cs){
    if(cs.length===1) numberCaption(cs[0]);});
  capBtnWire('#fmt-capuntie',function(s3,cs){
    if(cs.length===1&&untieCaption(cs[0]))
      toast('Caption detached');});
  /* the caret in the box, noted as the button is pressed, by the note the
     Text tab's Reference takes. It includes the words before the caret, so
     "...and Figure" takes the number alone and does not read "Figure
     Figure 1". */
  var refAt=null,refBtn=$('#fmt-capref');
  if(refBtn) refBtn.addEventListener('mousedown',function(){
    refDlgNote();refAt=refCaret;refCaret=null;
  });
  capBtnWire('#fmt-capref',function(s3,cs){
    var at=refAt;refAt=null;
    if(cs.length===1) capRefPick(cs[0],at);});
  /* one figure is one click; several are named in a picker; none says
     how to get one */
  function capRefPick(i,at){
    /* Insert reference, showing the figures and tables of the whole
       project, by file, each with its words and its label */
    var fmap=figNumbers(),any=false;
    (pres.slides||[]).forEach(function(sl){
      (sl.annots||[]).forEach(function(x){
        if(capTarget(x)&&!x.hide&&x.cap&&fmap[x.cap]) any=true;});});
    if(!any&&!refIndex().list.some(function(t){
      return (t.kind==='figure'||t.kind==='table'||t.kind==='listing')&&t.n;})){
      toast('Nothing numbered yet: add a caption first');
      return;
    }
    refDlgOpen($('#fmt-capref'),{only:'figtab',idx:i,at:at});
  }
  /* Pinned to, as a window of choices like Paragraph's */
  function buildPinRows(){
    var host=$('#fmt-pin-rows'); if(!host) return;
    host.innerHTML='';
    var cs=selIdxs(); if(cs.length!==1) return;
    var a=(pres.slides[cur].annots||[])[cs[0]]; if(!a||a.k==='arrow') return;
    /* shown again: syncOptDoors hides the row, and its heading, while it is
       empty, so Pinned would otherwise open an empty box */
    host.hidden=false;
    var hl=host.previousElementSibling; if(hl) hl.hidden=false;
    var now=a.anch||'';
    optChip(host,'Top left, not pinned',!now,
      'Not pinned: measured from the top left',function(){setAnchor(cs[0],'');buildPinRows();
        showFmt();});
    ['tc','tr','cl','c','cr','bl','bc','br'].forEach(function(k){
      optChip(host,ANCHORS[k][0],now===k,
        'Keeps its distance from here if the page size changes',function(){
          setAnchor(cs[0],k);buildPinRows();showFmt();});
    });
  }
  var repBtn=$('#fmt-replace');
  if(repBtn) repBtn.addEventListener('click',function(){
    if(typeof selAnnot==='number') startPick(selAnnot);
  });
  /* Previous figure <-> Live figure: rescue one frame after a notebook
     re-run broke its plot, without giving up the other frames' updates */
  var revBtn=$('#fmt-revert');
  if(revBtn) revBtn.addEventListener('click',function(){
    var s=pres.slides[cur]; if(!s) return;
    var a=annotByIdx(s,selAnnot);
    if(!a||a.k!=='cell'||!a.ref) return;
    if(frozenFrames.has(a)){
      frozenFrames.delete(a);
      toast('Back to the live figure');
    } else {
      var prev=frameSnapsPrev[normRef(a.ref)];
      if(!prev){toast('No pre-refresh figure for this frame yet');return;}
      frozenFrames.set(a,prev);
      toast('Showing the figure from before the refresh');
    }
    var l=stage.querySelector('.annot-layer');
    if(l){renderAnnots(l,s);paintSel(l);}
    showFmt();
  });
  /* Lock figure <-> Unlock: pin a frame to its notebook's current git
     commit — refreshes stop touching it (and it renders even when the
     notebook is closed) */
  function lockFrame(a){
    var pr=splitRef(normRef(a.ref)||String(a.ref||''));
    var path=pr[0]?nbPathFor(pr[0]):null;
    if(!path||(/^https?:/i.test(path)&&!verGh(path))){
      toast(APP.mode==='web'?'Locking needs a notebook opened from GitHub'
        :'Locking needs a local notebook file');
      return Promise.resolve(false);
    }
    var sh=APP.shells[pr[0]];
    if(sh&&sh.version&&/^git:/.test(sh.version)){
      a.lockver={commit:sh.version.slice(4)};
      toast('Locked to '+a.lockver.commit+' (the version being viewed)');
      return Promise.resolve(true);
    }
    /* a GitHub notebook in the web build: its newest commit */
    if(verGh(path)) return APP.ghLatest(path).then(function(c){
      if(!c){toast('GitHub has no history for this notebook');return false;}
      a.lockver={commit:c.id,msg:c.msg,date:c.date};
      toast('Locked to '+c.id.slice(0,10)+(c.msg?' “'+c.msg+'”':''));
      return true;
    }).catch(function(e){
      toast('Lock failed: '+((e&&e.message)||e));
      return false;
    });
    return APP.api('/api/gitstate',{path:path}).then(function(g){
      if(!g||!g.repo||!g.commit){
        toast('Not in a git repository — commit the notebook first');
        return false;
      }
      a.lockver={commit:g.commit.id,msg:g.commit.msg||'',
        date:g.commit.date||''};
      toast('Locked to '+g.commit.id
        +(g.commit.msg?' “'+g.commit.msg+'”':''));
      return true;
    }).catch(function(e){
      toast('Lock failed: '+((e&&e.message)||e));
      return false;
    });
  }
  var lockVBtn=$('#fmt-lockver');
  if(lockVBtn) lockVBtn.addEventListener('click',function(){
    var s=pres.slides[cur]; if(!s) return;
    var a=annotByIdx(s,selAnnot);
    if(!a||a.k!=='cell'||!a.ref) return;
    function done(){
      markDirty();
      var l=stage.querySelector('.annot-layer');
      if(l){renderAnnots(l,s);paintSel(l);}
      showFmt();
    }
    if(a.lockver){
      delete a.lockver;
      toast('Unlocked — this figure follows notebook refreshes again');
      done();
      return;
    }
    lockFrame(a).then(function(ok){if(ok) done();});
  });
  /* Locate in notebook: leave the deck and land on the card this frame
     was placed from — its home in the notebook, scrolled to + flashed */
  var locBtn=$('#fmt-locate');
  if(locBtn) locBtn.addEventListener('click',function(){
    var s=pres.slides[cur]; if(!s) return;
    var a=annotByIdx(s,selAnnot);
    if(!a||a.k!=='cell'||!a.ref) return;
    var it=resolveRef(a.ref);
    var card=cardEl(a.ref);
    if(!it||!card){toast("That card's notebook is not open");return;}
    closeDeck();
    if(APP.activate) APP.activate(it.nb);
    setTimeout(function(){
      card.scrollIntoView({behavior:'smooth',block:'center'});
      card.classList.add('target-flash');
      setTimeout(function(){card.classList.remove('target-flash');},1400);
    },60);
  });
  var pickCancel=$('#pick-cancel');
  if(pickCancel) pickCancel.addEventListener('click',function(){
    endPick();
  });
  /* The primary button on the pick bar. #pick-done is shown by syncPickbar
     and bound here beside Cancel rather than inside syncPickbar, which
     re-runs on every pick and would stack listeners. endPick() with no ref
     is right: pickAdd commits each frame as it goes, and endPick records
     the one history entry for the batch. */
  var pickDone=$('#pick-done');
  if(pickDone) pickDone.addEventListener('click',function(){
    endPick();
  });
  /* There is no QR code generator. Decks that contain a QR code are
     unaffected: it was inserted as an ordinary image, so it still
     renders. */
  /* Line has no handler here: it is a tool (data-tool="line"), wired
     generically with every other .et button and drawn by dragging like a
     shape. A listener here would fire alongside that wiring, so a click
     would both arm the tool and drop a ready-made rule on the page. */
  /* ---- Equation ----
     A text box that starts with the LaTeX delimiters already in it. There
     is no new item kind and no new renderer: MathJax is configured on
     every page (render/page.py; its script is fetched on first need, by
     app.js jvMath) and renderSlide already calls typeset() on the finished
     slide. An ordinary text box whose words are "$$ ... $$" is typeset, and
     moves, colours, scales, exports and animates like any other text box.
     What this adds is re-typesetting after an edit: the annot layer is
     rebuilt on every change, which would otherwise throw away the rendered
     maths. */
  /* ---- The equation editor ----
     Type on the left, see it set on the right, click a symbol to drop it at
     the caret. A template like \frac{}{} leaves the caret in the first
     empty brace, so the user need not delete back from after the closing
     brace. */
  var EQ_PAL=[
    ['Structures',[
      ['\\frac{a}{b}','\\frac{}{}','fraction'],
      ['a^{b}','^{}','superscript / power'],
      ['a_{b}','_{}','subscript'],
      ['\\sqrt{x}','\\sqrt{}','square root'],
      ['\\sqrt[n]{x}','\\sqrt[]{}','nth root'],
      ['\\sum','\\sum_{i=1}^{n} ','sum'],
      ['\\prod','\\prod_{i=1}^{n} ','product'],
      ['\\int','\\int_{a}^{b} ','integral'],
      ['\\iint','\\iint ','double integral'],
      ['\\oint','\\oint ','contour integral'],
      ['\\lim','\\lim_{x \\to 0} ','limit'],
      ['(\\;)','\\left( \\right)','auto-sized brackets'],
      ['[\\;]','\\left[ \\right]','auto-sized square brackets'],
      ['\\{\\;\\}','\\left\\{ \\right\\}','auto-sized braces'],
      ['|\\;|','\\left| \\right|','absolute value'],
      ['\\binom{n}{k}','\\binom{}{}','binomial coefficient'],
      ['\\overline{x}','\\overline{}','overline / mean'],
      ['\\hat{x}','\\hat{}','hat'],
      ['\\vec{x}','\\vec{}','vector'],
      ['\\dot{x}','\\dot{}','time derivative'],
      ['\\text{if}','\\text{}','ordinary words inside maths'],
      ['2\\times2','\\begin{pmatrix} a & b \\\\ c & d \\end{pmatrix}',
       'matrix'],
      ['cases','\\begin{cases} a & x<0 \\\\ b & x\\ge 0 \\end{cases}',
       'a case split'],
      ['align','\\begin{aligned} a &= b \\\\ &= c \\end{aligned}',
       'several lines, aligned on =']]],
    ['Greek',[
      ['\\alpha','\\alpha ',''],['\\beta','\\beta ',''],
      ['\\gamma','\\gamma ',''],['\\delta','\\delta ',''],
      ['\\epsilon','\\varepsilon ',''],['\\zeta','\\zeta ',''],
      ['\\eta','\\eta ',''],['\\theta','\\theta ',''],
      ['\\kappa','\\kappa ',''],['\\lambda','\\lambda ',''],
      ['\\mu','\\mu ',''],['\\nu','\\nu ',''],['\\xi','\\xi ',''],
      ['\\pi','\\pi ',''],['\\rho','\\rho ',''],['\\sigma','\\sigma ',''],
      ['\\tau','\\tau ',''],['\\phi','\\varphi ',''],['\\chi','\\chi ',''],
      ['\\psi','\\psi ',''],['\\omega','\\omega ',''],
      ['\\Gamma','\\Gamma ',''],['\\Delta','\\Delta ',''],
      ['\\Theta','\\Theta ',''],['\\Lambda','\\Lambda ',''],
      ['\\Sigma','\\Sigma ',''],['\\Phi','\\Phi ',''],
      ['\\Psi','\\Psi ',''],['\\Omega','\\Omega ','']]],
    ['Operators & relations',[
      ['\\times','\\times ',''],['\\div','\\div ',''],
      ['\\pm','\\pm ',''],['\\mp','\\mp ',''],['\\cdot','\\cdot ',''],
      ['\\ast','\\ast ',''],['\\circ','\\circ ',''],
      ['\\leq','\\leq ',''],['\\geq','\\geq ',''],['\\neq','\\neq ',''],
      ['\\approx','\\approx ',''],['\\equiv','\\equiv ',''],
      ['\\sim','\\sim ',''],['\\propto','\\propto ',''],
      ['\\ll','\\ll ',''],['\\gg','\\gg ',''],
      ['\\in','\\in ',''],['\\notin','\\notin ',''],
      ['\\subset','\\subset ',''],['\\cup','\\cup ',''],
      ['\\cap','\\cap ',''],['\\forall','\\forall ',''],
      ['\\exists','\\exists ',''],['\\nabla','\\nabla ',''],
      ['\\partial','\\partial ',''],['\\infty','\\infty ',''],
      ['30^\\circ','^\\circ ','degrees']]],
    ['Arrows & accents',[
      ['\\to','\\to ',''],['\\gets','\\gets ',''],
      ['\\Rightarrow','\\Rightarrow ',''],
      ['\\Leftarrow','\\Leftarrow ',''],
      ['\\Leftrightarrow','\\Leftrightarrow ',''],
      ['\\mapsto','\\mapsto ',''],['\\uparrow','\\uparrow ',''],
      ['\\downarrow','\\downarrow ',''],
      ['\\tilde{x}','\\tilde{}',''],['\\bar{x}','\\bar{}',''],
      ['\\ddot{x}','\\ddot{}',''],['\\underline{x}','\\underline{}',''],
      ['\\mathbb{R}','\\mathbb{R}','the reals'],
      ['\\mathcal{L}','\\mathcal{}','script letter'],
      ['\\mathbf{v}','\\mathbf{}','bold (a vector)'],
      ['thin space','\\, ','a thin space'],
      ['wide space','\\quad ','a wide space']]],
    ['Ready-made',[
      ['E=mc^2','E = mc^2',''],
      ['quadratic','x = \\frac{-b \\pm \\sqrt{b^2-4ac}}{2a}',''],
      ['Gaussian','f(x) = \\frac{1}{\\sigma\\sqrt{2\\pi}}'
       +' e^{-\\frac{(x-\\mu)^2}{2\\sigma^2}}',''],
      ['mean','\\bar{x} = \\frac{1}{n}\\sum_{i=1}^{n} x_i',''],
      ['RMSE','\\mathrm{RMSE} = \\sqrt{\\frac{1}{n}'
       +'\\sum_{i=1}^{n}(y_i-\\hat{y}_i)^2',''],
      ['derivative','\\frac{\\partial u}{\\partial t}',''],
      ['integral','\\int_{a}^{b} f(x)\\,dx','']]]
  ];
  /* What a key says until the maths is set, and for good where the
     renderer cannot be reached: the symbol itself, never its LaTeX. */
  var EQ_UNI={alpha:'\u03b1',beta:'\u03b2',gamma:'\u03b3',delta:'\u03b4',
    epsilon:'\u03b5',zeta:'\u03b6',eta:'\u03b7',theta:'\u03b8',
    kappa:'\u03ba',lambda:'\u03bb',mu:'\u03bc',nu:'\u03bd',xi:'\u03be',
    pi:'\u03c0',rho:'\u03c1',sigma:'\u03c3',tau:'\u03c4',phi:'\u03c6',
    chi:'\u03c7',psi:'\u03c8',omega:'\u03c9',Gamma:'\u0393',
    Delta:'\u0394',Theta:'\u0398',Lambda:'\u039b',Sigma:'\u03a3',
    Phi:'\u03a6',Psi:'\u03a8',Omega:'\u03a9',times:'\u00d7',
    div:'\u00f7',pm:'\u00b1',mp:'\u2213',cdot:'\u00b7',ast:'\u2217',
    circ:'\u2218',leq:'\u2264',geq:'\u2265',neq:'\u2260',
    approx:'\u2248',equiv:'\u2261',sim:'\u223c',propto:'\u221d',
    ll:'\u226a',gg:'\u226b','in':'\u2208',notin:'\u2209',
    subset:'\u2282',cup:'\u222a',cap:'\u2229',forall:'\u2200',
    exists:'\u2203',nabla:'\u2207',partial:'\u2202',infty:'\u221e',
    to:'\u2192',gets:'\u2190',Rightarrow:'\u21d2',Leftarrow:'\u21d0',
    Leftrightarrow:'\u21d4',mapsto:'\u21a6',uparrow:'\u2191',
    downarrow:'\u2193',sum:'\u2211',prod:'\u220f','int':'\u222b',
    iint:'\u222c',oint:'\u222e'};
  /* the marks put over or under a letter */
  var EQ_OVER={overline:'\u0304',bar:'\u0304',hat:'\u0302',
    tilde:'\u0303',dot:'\u0307',ddot:'\u0308',vec:'<sup>\u2192</sup>',
    underline:'\u0332'};
  /* As HTML, for the raised and lowered letters (the labels are ours), in
     one span: a key lays its children out as boxes in a row. */
  function eqUni(t){
    return '<span>'+String(t)
      .replace(/\\frac\x7b(\w+)\x7d\x7b(\w+)\x7d/g,'$1\u2044$2')
      .replace(/\\binom\x7b(\w+)\x7d\x7b(\w+)\x7d/g,'($1 $2)')
      .replace(/\\sqrt\[(\w)\]\x7b(\w+)\x7d/g,'<sup>$1</sup>\u221a$2')
      .replace(/\\sqrt\x7b(\w+)\x7d/g,'\u221a$1')
      .replace(/\\mathbb\x7bR\x7d/g,'\u211d')
      .replace(/\\mathcal\x7bL\x7d/g,'\u2112')
      .replace(/\\(\w+)\x7b(\w+)\x7d/g,function(m,w,x){
        return x+(EQ_OVER[w]||'');})
      .replace(/\^\\circ/g,'\u00b0')
      .replace(/\^\x7b?(\w)\x7d?/g,'<sup>$1</sup>')
      .replace(/_\x7b?(\w)\x7d?/g,'<sub>$1</sub>')
      .replace(/\\([A-Za-z]+)/g,function(m,w){return EQ_UNI[w]||w;})
      .replace(/\\;/g,' ').replace(/\\/g,'')+'</span>';
  }
  /* an inline one's dollars touch it, as the one rule asks (texFind):
     "$ x = 2 $" is words */
  function eqWrap(tex,display){
    return display?('$$ '+tex+' $$'):('$'+tex+'$');
  }
  /* pull the LaTeX back out of a stored text item */
  function eqUnwrap(t){
    var m=/^\s*\$\$([\s\S]*)\$\$\s*$/.exec(t||'');
    if(m) return {tex:m[1].trim(),display:true};
    m=/^\s*\$([\s\S]*)\$\s*$/.exec(t||'');
    if(m) return {tex:m[1].trim(),display:false};
    return {tex:(t||'').trim(),display:true};
  }
  (function(){
    var dlg=$('#eq-dlg'); if(!dlg) return;
    var src=$('#eq-src'),prev=$('#eq-prev'),warn=$('#eq-warn'),
        pal=$('#eq-pal'),disp=$('#eq-display');
    var editIdx=null,prevT=null;
    /* The editor adds the dollars itself, so dollars typed by the user are
       absorbed: the LaTeX inside is kept, and $$ ticks display style.
       Otherwise a typed "$$ ... $$" would be stored as '$$ $$x^2$$ $$' and
       drawn as literal text. */
    function absorb(){
      var v=src.value;
      if(!/^\s*\$/.test(v)||!/\$\s*$/.test(v)) return;
      var u=eqUnwrap(v);
      if(u.tex===v.trim()) return;
      src.value=u.tex;disp.checked=u.display;
    }
    function render(){
      clearTimeout(prevT);
      prevT=setTimeout(function(){
        absorb();
        var tex=src.value.trim();
        prev.textContent=tex?eqWrap(tex,disp.checked):'';
        /* MathJax is loaded on first need now (app.js jvMath): a page
           whose notebooks hold no maths fetches it here, the first time
           the editor opens, and the preview waits for it */
        mathsThen(preview,function(){
          if(!tex) return;
          /* MathJax comes from a CDN. Offline, or on a network that blocks
             it, there is no renderer at all, and a blank preview would read
             as "your LaTeX is wrong" rather than "nothing here can draw
             it". */
          warn.hidden=false;
          /* what is missing, and when it comes back: the renderer is
             fetched once online and kept for offline use */
          warn.textContent='No preview: the maths renderer did not load (it needs one online visit). The LaTeX is saved.';
        });
      },160);
    }
    /* the preview's typeset goes through jvMath.run, so it never overlaps
       the page's own typesetting of the notebook behind this dialog */
    function preview(){
      warn.hidden=true;
      if(!src.value.trim()) return;       /* nothing typed, nothing wrong */
      mathsRun(function(){return MathJax.typesetPromise([prev]);})
        .then(function(){
        /* MathJax never rejects on bad input, and fails in two ways: a
           command it does not know gets a red "Math input error" box, while
           something it cannot parse at all (an unclosed brace, say) is left
           as raw "$$ ... $$" text with no container. Neither throws, so the
           test is whether a container came out and is clean, not whether
           anything rejected. */
        var bad=prev.querySelector('mjx-merror,.MathJax_Error');
        var setOk=prev.querySelector('mjx-container');
        if(setOk&&!bad) return;
        warn.hidden=false;
        warn.textContent=bad
          ?('That is not valid LaTeX yet — '
            +(bad.getAttribute('title')
              ||'check the braces and backslashes')
            +'. The red box shows where it gave up.')
          :('That did not typeset — usually an unclosed { or a '
            +'misspelt command. It is still saved exactly as you '
            +'typed it.');
      }).catch(function(e){
        warn.hidden=false;
        warn.textContent='That does not parse as LaTeX yet: '
          +(e&&e.message?e.message:'check the braces');
      });
    }
    function insert(txt){
      var a=src.selectionStart||0,b=src.selectionEnd||0;
      src.value=src.value.slice(0,a)+txt+src.value.slice(b);
      /* land the caret in the first empty pair of braces, not after the
         template — otherwise every insert is followed by arrowing back */
      var hole=txt.indexOf('{}');
      var at=hole>=0?(a+hole+1):(a+txt.length);
      src.focus();src.setSelectionRange(at,at);
      render();
    }
    function buildPal(){
      pal.innerHTML='';
      EQ_PAL.forEach(function(grp){
        var h=document.createElement('div');
        h.className='eq-palh';h.textContent=grp[0];
        pal.appendChild(h);
        var row=document.createElement('div');row.className='eq-palrow';
        grp[1].forEach(function(it){
          var b=document.createElement('button');
          b.type='button';b.className='eq-key';
          /* the key is set in maths, not spelled in LaTeX: a palette
             reading "\alpha \beta \gamma" makes the user look for a sigma by
             reading. Labels that are ordinary words stay words. */
          if(/[\\^_]/.test(it[0])){
            b.className+=' eq-key-tex';
            b.dataset.tex=it[0];b.innerHTML=eqUni(it[0]);
          } else b.textContent=it[0];
          b.title=(it[2]||it[1].trim())+'  →  '+it[1].trim();
          b.addEventListener('click',function(e){
            e.preventDefault();insert(it[1]);});
          row.appendChild(b);
        });
        pal.appendChild(row);
      });
      /* One typeset pass over the whole palette, once it is built --
         loading MathJax first when this page has not needed it yet */
      function keys(say){
        $$('.eq-key-tex',pal).forEach(function(b){
          b.innerHTML=say(b.dataset.tex);});
      }
      mathsRun(function(){
        keys(function(t){return '\\('+t+'\\)';});
      }).then(function(){
        return mathsRun(function(){return MathJax.typesetPromise([pal]);});
      }).then(function(){
        /* the key is the Tab stop, not the maths in it as well */
        $$('mjx-container',pal).forEach(function(m){m.tabIndex=-1;});
      }).catch(function(){keys(eqUni);});
    }
    /* Where the user is typing. Pressed with a caret in a text box, the
       equation goes into those words at the caret, inline ($ ... $, which a
       sentence already sets), and the dialog says so. Elsewhere it makes
       its own box. The caret is noted as the button is pressed, before the
       press takes the focus. */
    var inlineAt=null,caretSeen=null;
    function caretKeep(){
      var el=activeTextEditable(),sel=window.getSelection();
      var it=el&&el.closest?el.closest('.an-item[data-idx]'):null;
      if(!el||!it||!sel||!sel.rangeCount) return null;
      var r=sel.getRangeAt(0);
      if(!el.contains(r.startContainer)) return null;
      var ix=+it.getAttribute('data-idx');
      var a0=(pres.slides[cur].annots||[])[ix];
      if(!a0||a0.k!=='text'||isMaths(a0)) return null;
      return {idx:String(ix),o:runOffsets(el,r)};
    }
    /* The equation in the words that the caret (or the selection) is in:
       {s, e, tex, display}, or null. Offsets count the box's text. */
    function eqSpanAt(txt,o){
      var re=/\$\$[\s\S]+?\$\$|\\\[[\s\S]+?\\\]|\\\([\s\S]+?\\\)|\$[^$\n]+?\$/g,m;
      while((m=re.exec(txt))){
        if(m.index>0&&txt.charAt(m.index-1)==='\\') continue;
        var s=m.index,e=s+m[0].length;
        if(s<=o.s&&o.e<=e){
          var big=/^\$\$|^\\\[/.test(m[0]);
          var cut=(big||/^\\\(/.test(m[0]))?2:1;
          return {s:s,e:e,display:big,
            tex:m[0].slice(cut,m[0].length-cut).trim()};
        }
      }
      return null;
    }
    function open(idx,at){
      editIdx=(typeof idx==='number')?idx:null;
      inlineAt=(editIdx==null&&at)?at:null;
      var s2=pres.slides[cur];
      var a=(editIdx!=null)?(s2.annots||[])[editIdx]:null;
      var u=a?eqUnwrap(a.text):{tex:'',display:!inlineAt};
      /* with the caret in an equation in the words, that equation opens,
         and Update puts it back in its place */
      if(inlineAt&&inlineAt.o&&typeof keptBox==='function'){
        var kb=keptBox(inlineAt),sp=kb&&eqSpanAt(String(kb.textContent||''),
          inlineAt.o);
        if(sp){
          inlineAt.o={s:sp.s,e:sp.e};inlineAt.rep=1;
          u={tex:sp.tex,display:sp.display};
        }
      }
      src.value=u.tex;disp.checked=u.display;
      /* numbered when it has a label, or says so (one put in the words can
         be its paragraph's) */
      var nk=dlg.querySelector('.eq-num'),nl2=dlg.querySelector('.eq-lbl'),
        ln2=dlg.querySelector('.eq-lines');
      if(nk) nk.checked=!!(a&&(a.lbl||a.eqn||refEqLines(a.text).length));
      if(nl2) nl2.value=(a&&refNames(a.lbl)[0])||'';
      if(ln2) ln2.checked=!!(a&&refEqLines(a.text).length);
      dlg.dispatchEvent(new CustomEvent('eqno'));
      if(!pal.childNodes.length) buildPal();
      dlg.hidden=false;
      $('#eq-ok').textContent=(editIdx!=null||(inlineAt&&inlineAt.rep))
        ?'Update it':(inlineAt?'Insert in the text':'Insert');
      src.focus();src.select();
      render();
    }
    function close(){
      dlg.hidden=true;editIdx=null;
      /* the keys go back to a logbook's words, as after a question */
      if(typeof lbCaretBack==='function') lbCaretBack();
    }
    function commit(){
      absorb();
      var tex=src.value.trim();
      if(!tex){close();return;}
      var s2=pres.slides[cur];
      if(!s2){toast('Add a slide first');close();return;}
      /* a number is a display equation's; a \label on each line */
      var nk=dlg.querySelector('.eq-num'),lnk2=dlg.querySelector('.eq-lines'),
        lbl2=dlg.querySelector('.eq-lbl'),num=!!(nk&&nk.checked);
      if(num) disp.checked=true;
      if(eqManyLines(tex)||refEqLines(tex).length){
        if(num&&lnk2&&lnk2.checked){
          var tk={};
          Object.keys(refIndex().byName).forEach(function(n){tk[n]=1;});
          tex=eqLabelLines(tex,tk);
        } else if(lnk2) tex=eqUnlabelLines(tex);
      }
      var eqName=(num&&lbl2)?lbl2.value.trim().split(/\s+/)[0]:'';
      if(eqName&&!REF_NAME.test(eqName)){
        toast('A label is letters, numbers and : . _ / + - with no spaces, like eq:energy',6000);
        lbl2.focus();return;
      }
      var txt=eqWrap(tex,disp.checked);
      /* into the words, at the caret */
      if(inlineAt){
        var at=inlineAt;inlineAt=null;close();
        if(fontRunPut(at)){
          var r0=window.getSelection().getRangeAt(0);
          if(!at.rep) r0.collapse(false);
          var ed=activeTextEditable(),
            p0=ed&&paraAt(ed,r0.startContainer,r0.startOffset),
            first=p0&&paraAtStart(p0,r0.startContainer,r0.startOffset),
            /* a display equation with a line to itself: a space after it
               would be drawn as an empty line under it */
            lone=disp.checked&&p0&&!String(p0.textContent||'')
              .replace(/[\s\u200b]/g,'');
          try{document.execCommand('insertText',false,
            at.rep?txt:(first?'':' ')+txt+(lone?'':' '));}catch(e){}
          if(ed&&num) edOp(ed,function(){
            paraTouched(ed,true).filter(eqIsPara).slice(-1).forEach(function(p){
              p.setAttribute('data-eqn','1');
              if(eqName) p.setAttribute('data-lbl',
                refNamesPut(p.getAttribute('data-lbl'),eqName));
            });
          });
          if(num){refIdxMemo=null;refOpenMemo=null;}
          /* leaving the box commits the words and sets the maths; a
             logbook's next letters go on after it (57o lbTypeBack) */
          if(typeof lbCaretNote==='function') lbCaretNote();
          if(ed) ed.blur();
          toast(at.rep?'Equation updated':'Equation added where you were typing');
          return;
        }
      }
      s2.annots=s2.annots||[];
      var idx;
      if(editIdx!=null&&s2.annots[editIdx]){
        s2.annots[editIdx].text=txt;
        delete s2.annots[editIdx].html;
        idx=editIdx;
      } else {
        /* clear of the last one put in */
        var spot=freeSpot(28,40,44,disp.checked?14:10);
        s2.annots.push({k:'text',x:spot.x,y:spot.y,w:44,text:txt,
          size:bornSize('body',disp.checked?3.6:2.6),bg:0,align:'center',maths:1});
        idx=s2.annots.length-1;
      }
      /* Number this equation: ticked, it is given a label (eq:N, N the next
         free number) and so a number, (1), (2)...; unticked, its label goes
         and so does its number */
      var ea=s2.annots[idx];
      /* a \label typed in the LaTeX names this equation and numbers it (not
         one on a line of a multi-line equation) */
      if(ea&&String(ea.text||'').indexOf('\\label')>=0){
        var lre=new RegExp(LABEL_RE.source,'g'),lm,lg=[],ers=refEnvRanges(ea.text);
        while((lm=lre.exec(ea.text))) if(!refInEnv(ers,lm.index)) lg.push(lm[1]);
        lg.reverse().forEach(function(nm){ea.lbl=refNamesPut(ea.lbl,nm);});
        ea.text=refStripOutside(ea.text);
        if(lg.length) num=true;
      }
      if(nk&&ea){
        if(!num||refEqLines(ea.text).length){
          delete ea.lbl;delete ea.eqn;
        } else {
          ea.eqn=1;
          if(eqName) ea.lbl=refNamesPut(ea.lbl,eqName);
          else if(!ea.lbl){
            var I=refIndex(),taken={},k=1;
            Object.keys(I.byName).forEach(function(n){taken[n]=1;});
            I.list.forEach(function(t){if(t.kind==='equation'&&t.n) k++;});
            ea.lbl=refUnique('eq:'+k,taken);
          }
        }
        refIdxMemo=null;refOpenMemo=null;
      }
      markDirty();setTool('select');
      var l=stage.querySelector('.annot-layer');
      if(l){renderAnnots(l,s2);selectAnnot(l,idx);}
      else renderSlide();
      close();
    }
    src.addEventListener('input',render);
    src.addEventListener('keydown',function(e){
      e.stopPropagation();
      if(e.key==='Escape'){e.preventDefault();close();}
      else if(e.key==='Enter'&&(e.ctrlKey||e.metaKey)){
        e.preventDefault();commit();}
    });
    disp.addEventListener('change',render);
    $('#eq-ok').addEventListener('click',commit);
    $('#eq-cancel').addEventListener('click',close);
    $('#eq-close').addEventListener('click',close);
    shadeWatch(dlg);
    dlg.addEventListener('click',function(e){
      if(e.target===dlg&&!shadeTyped(dlg)) close();});
    var mb=$('#dc-maths');
    if(mb){
      mb.addEventListener('mousedown',function(){caretSeen=caretKeep();});
      mb.addEventListener('click',function(){
        var k=caretSeen||caretKeep();caretSeen=null;open(null,k);});
    }
    /* editing an existing one: the Text group grows an Edit button when
       the selected box is maths */
    var eb=$('#fmt-eqedit');
    if(eb) eb.addEventListener('click',function(){
      if(typeof selAnnot==='number') open(selAnnot);});
    window.SemDeckEquation=open;
    /* a double-click on an equation drawn in the words opens it */
    window.SemDeckEquationIn=function(ix,el,n){
      var re=/\$\$[\s\S]+?\$\$|\\\[[\s\S]+?\\\]|\\\([\s\S]+?\\\)|\$[^$\n]+?\$/g;
      var txt=String(el.textContent||''),m,k=0;
      while((m=re.exec(txt))){
        if(m.index>0&&txt.charAt(m.index-1)==='\\') continue;
        if(k++===n){
          open(null,{idx:String(ix),o:{s:m.index,e:m.index+m[0].length}});
          return true;
        }
      }
      return false;
    };
  })();
  /* ---- The Markdown editor ----
     The equation editor's shape, because both answer the same question:
     type a language, see it set, put it on the slide. Source on the left,
     live preview on the right, Ctrl+Enter commits, Esc leaves.

     Nothing new renders it. notesHtml is the small markdown subset written
     for speaker notes, and its rules matter here too: every character is
     escaped before a tag is added, links are whitelisted by scheme, and
     {fig:id} is the deck's own figure reference. A second markdown
     implementation would be a second set of answers to "is this safe" and
     "what does a reference mean".

     One new persisted field, `md`, on the annot. Annots are deep-copied on
     save and load, so it needs ANNOT_COMMON and DECK-FORMAT.md and nothing
     else. */
  (function(){
    var dlg=$('#md-dlg'); if(!dlg) return;
    var src=$('#md-src'),prev=$('#md-prev');
    var editIdx=null;
    function render(){
      prev.innerHTML=notesHtml(src.value||'');
    }
    function open(idx){
      editIdx=(typeof idx==='number')?idx:null;
      var s2=pres.slides[cur];
      var a=(editIdx!=null)?(s2&&s2.annots||[])[editIdx]:null;
      src.value=a?(a.text||''):'## A heading\n\nSome words, with '
        +'**emphasis** and a [link](https://example.org).\n\n'
        +'- a point\n- another one';
      dlg.hidden=false;
      $('#md-ok').textContent=(editIdx!=null)?'Update it'
        :'Insert';
      src.focus();src.select();
      render();
    }
    function close(){dlg.hidden=true;editIdx=null;}
    function commit(){
      var md=src.value.replace(/\s+$/,'');
      if(!md.trim()){close();return;}
      var s2=pres.slides[cur];
      if(!s2){toast('Add a slide first');close();return;}
      s2.annots=s2.annots||[];
      var idx;
      if(editIdx!=null&&s2.annots[editIdx]){
        s2.annots[editIdx].text=md;
        /* a markdown box has no rich-text layer: a.html would be a
           second, stale copy of the same words */
        delete s2.annots[editIdx].html;
        delete s2.annots[editIdx].list;
        idx=editIdx;
      } else {
        var spot=freeSpot(14,18,52,wordsTall(md,52));
        s2.annots.push({k:'text',x:spot.x,y:spot.y,w:52,text:md,
          size:bornSize('small',2.4),bg:0,align:'left',md:1});
        idx=s2.annots.length-1;
      }
      markDirty();setTool('select');
      var l=stage.querySelector('.annot-layer');
      if(l){renderAnnots(l,s2);selectAnnot(l,idx);}
      else renderSlide();
      close();
    }
    src.addEventListener('input',render);
    src.addEventListener('keydown',function(e){
      /* the canvas listens for single keys; a textarea must keep its
         own -- the same guard the equation source carries */
      e.stopPropagation();
      if(e.key==='Escape'){e.preventDefault();close();}
      else if(e.key==='Enter'&&(e.ctrlKey||e.metaKey)){
        e.preventDefault();commit();}
    });
    $('#md-ok').addEventListener('click',commit);
    $('#md-cancel').addEventListener('click',close);
    $('#md-close').addEventListener('click',close);
    shadeWatch(dlg);
    dlg.addEventListener('click',function(e){
      if(e.target===dlg&&!shadeTyped(dlg)) close();});
    var mb=$('#dc-md');
    if(mb) mb.addEventListener('click',function(){open(null);});
    var eb=$('#fmt-mdedit');
    if(eb) eb.addEventListener('click',function(){
      if(typeof selAnnot==='number') open(selAnnot);});
    window.SemDeckMarkdown=open;
  })();
  /* ---- The Apply dialog ----
     One surface for three questions: what type, which properties, which
     slides.

     It always writes the fields directly onto the matching items and never
     edits the style registry. A registry entry carries only the eight
     properties applyStyleTo writes, so it cannot express width, height, x,
     y, indentation or transparency, and it is one object for the whole
     deck, so it cannot express a slide subset. A path that switched between
     the two depending on which boxes were ticked would be untestable. The
     price is that the boxes stop matching their named style, so Re-apply
     would put them back; the toast says so. The two one-click registry
     actions in the Styles menu are untouched and are the right tool when a
     style is what is meant. */
  (function(){
    var dlg=$('#aa-dlg'); if(!dlg) return;
    var srcA=null,srcKey='',srcKind='text';
    function selNow(){
      var s=pres.slides[cur]; if(!s) return null;
      if(typeof selAnnot==='number') return annotByIdx(s,selAnnot);
      return null;
    }
    /* an item of the chosen type, for the wording. The type is choosable and
       not necessarily the source's own, so "text boxes at about 42 pt" must
       not describe the box copied from instead of the ones about to change.
       Falls back to the source when nothing else matches. */
    function keySample(){
      if(srcA&&typeKeyOf(srcA)===srcKey) return srcA;
      var found=null;
      (pres.slides||[]).forEach(function(sl){
        (sl.annots||[]).forEach(function(a){
          if(!found&&a&&!a.hide&&typeKeyOf(a)===srcKey) found=a;});
      });
      return found||srcA;
    }
    function close(){
      dlg.hidden=true;
      unmark();
      srcA=null;
    }
    function unmark(){
      $$('.an-typematch').forEach(function(n){
        n.classList.remove('an-typematch');});
    }
    /* outline the matching items on the slide behind the dialog. A class
       toggle over nodes that are already on the page — never a re-render,
       and never markDirty: looking at something is not an edit. */
    function mark(on){
      unmark();
      if(!on) return;
      var layer=stage&&stage.querySelector('.annot-layer');
      if(!layer) return;
      var s=pres.slides[cur]; if(!s) return;
      $$('[data-idx]',layer).forEach(function(n){
        var a=annotByIdx(s,+n.getAttribute('data-idx'));
        if(a&&typeKeyOf(a)===srcKey) n.classList.add('an-typematch');
      });
    }
    function buildWhat(){
      var host=$('#aa-what'); if(!host) return;
      host.innerHTML='';
      var lead=document.createElement('span');
      lead.textContent='Make every';
      host.appendChild(lead);
      /* the chip is a BUTTON, not a label. It names the type in the
         accent colour — which is what was asked for — and it opens the
         list of every other type in the deck, which is what makes the
         action usable after you have already changed the box you are
         copying from. */
      var chip=document.createElement('button');
      chip.className='aa-chip aa-chipbtn';
      chip.type='button';
      chip.textContent=typeLabel(srcKey,false,keySample())+' ▾';
      chip.title='Which kind of object to change; hover to outline them';
      chip.setAttribute('aria-haspopup','true');
      host.appendChild(chip);
      var tail=document.createElement('span');
      tail.textContent='look like this one.';
      host.appendChild(tail);
      var n=document.createElement('span');
      n.className='aa-n';n.id='aa-n';
      host.appendChild(n);
      var pick=document.createElement('div');
      pick.className='sh-menu aa-typemenu';pick.id='aa-typemenu';
      pick.hidden=true;
      host.appendChild(pick);
      chip.addEventListener('click',function(e){
        e.stopPropagation();
        var open=pick.hidden;
        if(open){
          pick.innerHTML='';
          menuHead(pick,'change every');
          var idxs=scopeIdxs();
          deckTypeKeys(idxs,srcA).forEach(function(t){
            var b=document.createElement('button');
            b.className='dbtn vw-opt';
            b.setAttribute('aria-pressed',(t.key===srcKey).toString());
            b.textContent=typeLabel(t.key,t.n!==1,t.sample)
              +'  ('+t.n+')';
            b.disabled=!t.n;
            b.addEventListener('click',function(ev){
              ev.stopPropagation();
              srcKey=t.key;pick.hidden=true;
              buildWhat();syncWords();
            });
            pick.appendChild(b);
          });
        }
        pick.hidden=!open;
      });
      chip.addEventListener('mouseenter',function(){mark(true);});
      chip.addEventListener('mouseleave',function(){mark(false);});
    }
    function buildProps(){
      var host=$('#aa-props'); if(!host) return;
      host.innerHTML='';
      APPLY_GROUPS.forEach(function(g){
        var rows=APPLY_PROPS.filter(function(r){return r[2]===g;});
        if(!rows.length) return;
        menuHead(host,g.toLowerCase());
        rows.forEach(function(r){
          var fits=applyRowFits(r,srcKind);
          var lab=document.createElement('label');
          lab.className='find-ck'+(fits?'':' aa-no');
          var ck=document.createElement('input');
          ck.type='checkbox';
          ck.checked=!!applyPick[r[0]];
          ck.disabled=!fits;
          ck.addEventListener('change',function(){
            if(ck.checked) applyPick[r[0]]=1; else delete applyPick[r[0]];
          });
          lab.appendChild(ck);
          lab.appendChild(document.createTextNode(' '+r[1]));
          if(!fits) lab.title=r[1]+' is not something '
            +(APPLY_WHYNOT[srcKind.split(' ').pop()]||'this')+' has.';
          host.appendChild(lab);
        });
      });
    }
    /* the scope column, grouped by section when there are any. Numbered
       titles rather than thumbnails: sixty pictures is a second filmstrip
       inside a dialog, and the thing you are picking here is a NAME. */
    function buildScope(){
      var host=$('#aa-scope'),col=$('#aa-scopecol');
      if(!host||!col) return;
      host.innerHTML='';
      sectionRuns().forEach(function(r){
        var grid;
        if(r.id){
          var h=document.createElement('div');h.className='aa-sech';
          var hck=document.createElement('input');hck.type='checkbox';
          var on=0,i;
          for(i=r.at;i<r.at+r.n;i++) if(scopeHas(pres.slides[i])) on++;
          hck.checked=on>0;
          /* a section that is half in and half out says so rather than
             lying in either direction */
          hck.indeterminate=on>0&&on<r.n;
          hck.addEventListener('change',function(){
            for(var j=r.at;j<r.at+r.n;j++)
              scopeSet(pres.slides[j],hck.checked);
            buildScope();syncWords();
          });
          h.appendChild(hck);
          var ht=document.createElement('span');
          ht.textContent=r.name;h.appendChild(ht);
          host.appendChild(h);
        }
        grid=document.createElement('div');grid.className='aa-grid';
        for(var k=r.at;k<r.at+r.n;k++)(function(i2){
          var sl=pres.slides[i2]; if(!sl) return;
          var lab=document.createElement('label');lab.className='find-ck';
          var ck=document.createElement('input');ck.type='checkbox';
          ck.checked=scopeHas(sl);
          ck.addEventListener('change',function(){
            scopeSet(sl,ck.checked);buildScope();syncWords();});
          lab.appendChild(ck);
          var n=document.createElement('span');
          n.className='aa-slide-n';n.textContent=slideNo(i2);
          lab.appendChild(n);
          var t=document.createElement('span');
          t.className='aa-slide-t';t.textContent=slideTitle(sl);
          lab.appendChild(t);
          lab.title=slideTitle(sl);
          grid.appendChild(lab);
        })(k);
        host.appendChild(grid);
      });
    }
    function syncWords(){
      var idxs=scopeIdxs();
      tieSync();
      var c=$('#aa-count');
      if(c) c.textContent=scopeWords();
      var n=$('#aa-n');
      var hits=typeCount(srcKey,idxs,srcA);
      if(n) n.textContent=hits+' to change';
      var ok=$('#aa-ok');
      if(ok){
        ok.disabled=!idxs.length||!hits;
        ok.textContent=hits
          ?('Apply to '+hits+' '+typeLabel(srcKey,hits!==1,keySample()))
          :'Nothing to change';
      }
    }
    function open(){
      var a=selNow();
      if(!a){toast('Select the object you want the others to match');
        return;}
      srcA=a;srcKey=typeKeyOf(a);
      srcKind=(selAnnot==='t'||selAnnot==='s')?'text'
        :isShapeText(a)?'text rect':a.k;   /* a shape with words in it */
      buildWhat();buildProps();buildScope();tieSync();syncWords();
      dlg.hidden=false;
    }
    /* the tie is only on offer when there is something to be a variation
       of: a box wearing a text style. isStyleKey answers exactly that. */
    function tieOn(){
      var w=$('#aa-tiewrap'),c=$('#aa-tie');
      return !!(w&&!w.hidden&&c&&c.checked);
    }
    function tieSync(){
      var w=$('#aa-tiewrap'),lab=$('#aa-tielab');
      if(!w) return;
      /* only while the boxes being changed are the source's own type. A
         chip set to another type would make Apply rewrite the source's type
         across the deck and leave the chosen one alone; that case is a
         direct write to the chosen boxes. */
      var ok=isStyleKey(srcKey)&&srcA&&srcA.style
        &&srcKey==='text:'+srcA.style
        &&!!STYLE_DEFAULTS[srcA.style];
      w.hidden=!ok;
      if(ok&&lab)
        lab.textContent=wholeType(scopeIdxs())
          ?('Make this the '+styleDef(srcA.style).label+' look')
          :('Keep them linked to '+styleDef(srcA.style).label);
    }
    function commit(){
      if(!srcA) return;
      var idxs=scopeIdxs();
      var want=applyFieldsFor(applyPick,srcKind);
      /* the words are read off a matching item, not off the source: once
         the type is choosable the two are different things, and "5 text
         boxes at about 42 pt" would be naming the size of the box you
         copied from rather than the ones that changed */
      var samp=keySample();
      if(tieOn()){commitAsVariation(idxs,want,samp);return;}
      var n=applyToType(srcKey,srcA,want,idxs);
      close();
      if(!n){toast('Nothing else on those slides is a '
        +typeLabel(srcKey,false,samp));return;}
      var msg=n+' '+typeLabel(srcKey,n!==1,samp)+' now match this one';
      /* the one real cost of writing the fields rather than the style,
         said plainly rather than discovered later */
      if(isStyleKey(srcKey))
        msg+=' — they no longer match the '
          +typeLabel(srcKey,false,samp)+' style, so Re-apply would put '
          +'them back';
      toast(msg+'. Ctrl+Z undoes the lot.');
    }
    /* Name it and wear it. Every matching box in scope, the source
       included, ends up wearing a new type whose parent is the style they
       all already wore. */
    /* does the scope hold every box of this type in the deck? */
    function wholeType(idxs){
      var on={},all=true;
      (idxs||[]).forEach(function(i){on[i]=1;});
      (pres.slides||[]).forEach(function(sl,si){
        if(on[si]) return;
        (sl.annots||[]).forEach(function(a){
          if(a&&a.k==='text'&&typeKeyOf(a)===srcKey) all=false;});
      });
      return all;
    }
    function commitToStyle(want,samp){
      var base=srcA.style,p=styleDef(base);
      var o=variantDeltaFrom(srcA,base,want);
      var rec=deckStyles()[base]||{};
      Object.keys(o).forEach(function(k){rec[k]=o[k];});
      rec.label=p.label;
      deckStyles()[base]=rec;
      var n=restyleAll([base]);
      close();
      toast(p.label+' now looks like this \u2014 all '+n+' '
        +typeLabel(srcKey,n!==1,samp)+', and its looks follow. Ctrl+Z '
        +'undoes it.',6000);
    }
    function commitAsVariation(idxs,want,samp){
      var base=srcA.style,p=styleDef(base);
      if(wholeType(idxs)){commitToStyle(want,samp);return;}
      askText({title:'New style based on '+p.label,label:'Name',
        value:'',ok:'Save',note:'Changes to '+p.label+' still reach this '
          +'style'},function(nm){
      if(nm===null) return;                    /* cancelled: stay open */
      nm=String(nm).trim();
      if(!nm){toast('A variation needs a name');return;}
      var hits=[];
      (idxs||[]).forEach(function(i){
        var sl=(pres.slides||[])[i]; if(!sl) return;
        (sl.annots||[]).forEach(function(a){
          if(a&&a.k==='text'&&typeKeyOf(a)===srcKey) hits.push(a);});
      });
      if(!hits.length){
        toast('Nothing on those slides is a '+typeLabel(srcKey,false,samp));
        return;
      }
      var v=addVariant(nm,base);
      if(!v){toast('Could not make that variation');return;}
      var o=variantDeltaFrom(srcA,base,want);
      if(Object.keys(o).length) deckStyles()[v.id]=o;
      hits.forEach(function(a){applyStyleTo(a,v.id);});
      markDirty();refresh();
      close();
      toast(hits.length+' '+typeLabel(srcKey,hits.length!==1,samp)
        +(hits.length===1?' now uses':' now use')+' \u201c'+nm
        +'\u201d \u2014 Ctrl+Z undoes',7000);
      });
    }
    /* The type list closes on a press off it, heard once for the dialog (not
       one document listener per draw), and on a press that stops its click
       (45-images pressLate). The list and its chip are the ones drawn
       last. */
    function typeList(){
      var p=$('#aa-typemenu');return p&&!p.hidden?p:null;}
    function typeHolds(t){
      var p=$('#aa-typemenu'),c=$('#aa-what .aa-chipbtn');
      return !!(p&&p.contains(t)||c&&c.contains(t));
    }
    function typeShut(){var p=$('#aa-typemenu');if(p) p.hidden=true;}
    document.addEventListener('click',function(e){
      if(typeList()&&!typeHolds(e.target)) typeShut();});
    pressOffAdd(typeList,typeHolds,typeShut);
    $('#aa-ok').addEventListener('click',commit);
    $('#aa-cancel').addEventListener('click',close);
    $('#aa-close').addEventListener('click',close);
    dlg.addEventListener('click',function(e){if(e.target===dlg) close();});
    dlg.addEventListener('keydown',function(e){
      /* stopPropagation because the canvas listens for Escape and for
         plain letters, and a dialog on top of it must not nudge a shape */
      e.stopPropagation();
      if(e.key==='Escape'){e.preventDefault();close();}
    });
    $('#aa-all-props').addEventListener('click',function(){
      applyPick=applyPickAll();buildProps();});
    $('#aa-no-props').addEventListener('click',function(){
      applyPick={};buildProps();});
    $('#aa-all-slides').addEventListener('click',function(){
      scopeAll();buildScope();syncWords();});
    window.SemDeckApplyDlg=open;
  })();
  /* is this text item an equation? either it was made as one or its words
     are wrapped in $ … $ */
  /* Two different questions; answering them with one predicate would break
     inline maths.

     isMaths: "this box is an equation". It gates the equation editor
     button, which opens the whole box as one formula, so it demands the
     text be nothing but maths.

     hasMaths: "this box contains maths anywhere". This is what the
     re-typeset gate in renderAnnots needs. Using isMaths there would
     typeset inline maths in an ordinary sentence once and then lose it on
     every rebuild of the annot layer (every drag, edit or selection
     change). inlineMath ['$','$'] is configured in mathjax.html.

     Kept cheap on purpose: renderAnnots runs on every mousemove of a drag,
     so the common no-maths case must cost one indexOf and no regex. */
  /* an equation box the editor wrote as "$ x $" becomes "$x$", or the rule
     every reader asks (texFind) would read words between its dollars
     (normPres: hoisted, and asks nothing declared later) */
  function eqTidy(a){
    var m=/^\s*\$(?!\$)([^$]*)\$\s*$/.exec(a.text||'');
    if(m&&m[1].trim()&&m[1]!==m[1].trim()) a.text='$'+m[1].trim()+'$';
  }
  function isMaths(a){
    if(!a||a.k!=='text') return false;
    if(a.maths) return true;
    var t=a.text||'';
    if(!/^\s*\$[\s\S]*\$\s*$/.test(t)) return false;
    /* one formula, the whole of it ("$5 and $10" is none) */
    var f=texFind(t);
    return f.length===1&&!t.slice(0,f[0].at).trim()&&!t.slice(f[0].end).trim();
  }
  /* The same question at the string level. A title slide's title and
     subtitle are plain strings on the slide rather than entries in
     s.annots, so callers that only ask about an annot would answer "no
     maths" for them, including the re-typeset gate. */
  function hasMathsStr(src){
    if(!src||(src.indexOf('$')<0&&src.indexOf('\\')<0)) return false;
    /* a formula by the one rule (texFind): "$5 and $10" is none, and must
       not drag the whole layer through MathJax on every frame; \(x\) is
       one, and must be typeset again after a redraw */
    return texFind(src).length>0;
  }
  function hasMaths(a){
    if(!a||a.k!=='text') return false;
    if(a.maths) return true;
    var t=a.text||'',h=a.html||'';
    return hasMathsStr((t.indexOf('$')>=0)?t:h);
  }
  /* "does anything on this slide need MathJax" — one function, because
     the answer is asked by the render gate and by the export, and the
     two disagreeing is exactly how the title case got lost. */
  function slideHasMaths(s){
    if(!s) return false;
    if((s.annots||[]).some(hasMaths)) return true;
    return s.layout==='title'
      &&(hasMathsStr(s.title||'')||hasMathsStr(s.sub||''));
  }
