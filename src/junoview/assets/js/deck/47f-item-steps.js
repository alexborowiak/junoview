/* 47f-item-steps.js: an equation that turns into other equations, a shape
   into other shapes and words into other words, a click at a time.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- The steps of an equation, a shape or a text box ----
     They are kept as a chart's are (47c): `a.states` is what the object
     turns into on its clicks, in order, an entry holds only what is
     different from the step before it, and the same four keys say how it
     comes.

       {text:'$$ a = c - b $$'}                    the next line
       {shape:'ellipse', x:60, fill:'#e07a9a'}     another shape, elsewhere

     A step may change what the object looks like, what it says, and its
     place, size and turn: STP_KEYS. Its name, when it arrives and leaves,
     what it is tied to and the paths it moves along belong to the object.

     How one is drawn turning into the next is 47g-item-morph.js. */
  var STP_KEYS=('k shape adj rings x y w h rot flipH flipV op fill fillc '
    +'grad fp color sw style shadow blend text html md maths size font b i u '
    +'strike align list lh pspace paft ind arc bg bgc bgop bdc bw bds fh fit '
    +'va ins ncol cgap nowrap tab mar tmar mind lcol lsz lstart txop chs tol '
    +'tsh tgl tgr tul tcs warp rad glow soft refl').split(' ');
  var STP_IS={};
  STP_KEYS.forEach(function(k){STP_IS[k]=1;});
  /* Can it have steps? Words that run on from page to page, a list of
     references and a box with pages of its own cannot. */
  function stpHas(a){
    return !!a&&(a.k==='rect'||a.k==='text')&&!a.flow&&!a.bib
      &&!(Array.isArray(a.pg)&&a.pg.length);
  }
  function stpCopy(v){return v&&typeof v==='object'?deep(v):v;}
  /* `v` made what the first `n` of these steps make of it. What it was made
     from is not touched. */
  function stpInto(v,states,n){
    (states||[]).slice(0,n).forEach(function(d){
      if(d&&typeof d==='object') Object.keys(d).forEach(function(q){
        if(!STP_IS[q]) return;
        if(q==='k'){if(d.k==='rect'||d.k==='text') v.k=d.k;}
        else if(d[q]==null) delete v[q];
        else v[q]=stpCopy(d[q]);
      });
    });
    return v;
  }

  /* ---- Worn ----
     Every tool of the editor changes the object it is given: a drag, the
     Format pane, the equation editor. So on the slide an object is the step
     that is lit. It has that step's values as its own, and

       a.stp = {k: which step, was: what the object has by itself}

     and whatever a tool changes then is changed in that step. A file never
     has `stp`. An object in a slide or a deck is written as it is by itself
     (stpJson), its keys in the order they had, and a step that was looked at
     and not changed as it was: what undo and a save compare is then the same
     text for the same object. */
  function stpBare(a){           /* PURE. The object as a file has it */
    var w=a&&a.stp;
    if(!w) return a;
    var out={},was=w.was||{},st=null,k=w.k|0;
    Object.keys(was).forEach(function(q){
      if(STP_IS[q]) out[q]=was[q];
      else if(q in a) out[q]=a[q];});
    Object.keys(a).forEach(function(q){
      if(q!=='stp'&&!(q in was)&&!(STP_IS[q]&&w.was)) out[q]=a[q];});
    if(w.was&&Array.isArray(out.states)) st=out.states[k-1];
    if(!st||typeof st!=='object') return out;
    var from=stpInto(Object.assign({},out),out.states,k-1),
      made=stpInto(Object.assign({},from),[st],1);
    if(!STP_KEYS.every(function(q){return chsSame(made[q],a[q]);})){
      out.states=out.states.slice();
      out.states[k-1]=Object.assign(stpHow(st),chsDiff(from,a));
    }
    return out;
  }
  function stpHow(st){           /* what an entry says of how it comes */
    var o={};
    Object.keys(st).forEach(function(q){if(!STP_IS[q]) o[q]=st[q];});
    return o;
  }
  /* The object by itself again, in place, and each entry the object it
     was */
  function stpOff(a){
    if(!a||!a.stp) return a;
    var b=stpBare(a),st=a.states,k=(a.stp.k|0)-1;
    if(b.states!==st){
      var e=st[k],now=b.states[k];
      Object.keys(e).forEach(function(q){delete e[q];});
      Object.assign(e,now);
      b.states=st;
    }
    Object.keys(a).forEach(function(q){delete a[q];});
    delete a.toJSON;
    return Object.assign(a,b);
  }
  /* The object as its k-th step. One that is that step already is left as
     it is, with what has been changed since. */
  function stpWear(a,k){
    k=Math.min(k|0,chsOf(a).length);
    if(a.stp&&a.stp.k===k&&a.stp.was&&a.toJSON===stpJson) return;
    stpOff(a);
    if(!(k>0)) return;
    var was={};
    Object.keys(a).forEach(function(q){
      was[q]=STP_IS[q]?a[q]:0;
      if(STP_IS[q]) a[q]=stpCopy(a[q]);});
    stpInto(a,a.states,k);
    a.stp={k:k,was:was};
    Object.defineProperty(a,'toJSON',{value:stpJson,configurable:true,
      writable:true,enumerable:false});
  }
  /* A copy of the object alone, deep(a), is of what is on the slide, for a
     drag to go back to; in a slide or a deck it is the object by itself */
  function stpJson(key){
    return key===''||!this.stp?Object.assign({},this):stpBare(this);}
  /* The object after `k` of its steps, with no steps of its own; 0 is what
     it is by itself */
  function stpAt(a,k){
    var v=Object.assign({},stpBare(a)),st=v.states;
    delete v.states;delete v.gen;delete v.stp;
    stpWhose.set(v,[stpOf(a),Math.max(0,k|0)]);
    return stpInto(v,Array.isArray(st)?st:[],Math.max(0,k|0));
  }
  /* ...and the one in the deck it is a step of: what is known of an object
     by which it is, such as an equation's number, is known of that. stpNth
     is which of its steps. */
  var stpWhose=new WeakMap();
  function stpOf(a){return (stpWhose.get(a)||[a])[0];}
  function stpNth(a){return (stpWhose.get(a)||[a,0])[1];}
  /* `fn` with the object as its k-th step, whichever is on the slide */
  function stpAs(a,k,fn){
    var on=a.stp?a.stp.k:0;
    stpWear(a,k);
    try{return fn(a);}finally{stpWear(a,on);}
  }
  /* `fn` done to it at every step, for what is done to all there is on a
     slide: a page of another shape, another corner to be measured from */
  function stpEvery(a,fn){
    var how=[null].concat(chsOf(stpOff(a))),all=chsAll(a);
    all.forEach(fn);
    chsPut(a,all,how,chsFirst(a));
  }
  /* PURE. Its words, and those of each step that has its own: [[step,
     words]] */
  function stpTexts(a){
    var b=stpBare(a),out=[[0,String(b.text||'')]];
    chsOf(b).forEach(function(st,i){
      if(st&&st.text!=null) out.push([i+1,String(st.text)]);});
    return out;
  }
  /* the object a small picture of its slide has: the one it arrives as */
  function stpSeen(a){
    return a&&a.k!=='chart'&&chsOf(a).length?stpAt(a,chsFirst(a)):a;}
  /* ...and the slide, for a picture of it or its name */
  function stpArrives(s){
    var an=(s&&s.annots)||[];
    return an.some(function(a){return stpSeen(a)!==a;})
      ?Object.assign({},s,{annots:an.map(function(a){
        return mkOf(a)?mkSeen(s,a):stpSeen(a);})}):s;
  }

  /* Before a slide is drawn (paintAnnots): everything on it that has steps
     becomes the one this drawing shows, which the layer keeps (_stpOn). On
     the stage it stays that, for the tools; for any other picture of the
     slide it is put back afterwards. */
  var stpLive=[];                /* [object, the layer it is drawn in] */
  function stpDress(layer,s){
    if(layer._alone) return;     /* stpDraw */
    layer._stpOn=null;
    var here=!printAll&&!!stage&&stage.contains(layer),
      list=(s&&s.annots)||[],back=[];
    if(here) stpLive=stpLive.filter(function(q){
      if(q[1]!==layer&&stage.contains(q[1])) return true;
      if(q[1]!==layer||list.indexOf(q[0])<0) stpOff(q[0]);
      return false;
    });
    list.forEach(function(a){
      if(!a||a.k==='chart'||!(a.stp||a.states)) return;
      var had=a.stp?a.stp.k:0,k=chsOf(a).length?chsNow(s,a,layer):0;
      stpWear(a,k);
      if(!layer._stpOn) layer._stpOn=new Map();
      layer._stpOn.set(a,k);
      if(!here) back.push([a,had]);
      else if(a.stp) stpLive.push([a,layer]);
    });
    layer._undress=back;
  }
  function stpUndress(layer){
    var l=layer._undress||[];
    layer._undress=null;
    l.forEach(function(q){stpWear(q[0],q[1]);});
  }
  /* `fn`, with everything on the stage as the file has it: for what copies
     values from one object to another by their names */
  function stpBareFor(fn){
    var on=stpLive.map(function(q){return [q[0],q[0].stp?q[0].stp.k:0];});
    on.forEach(function(q){stpOff(q[0]);});
    try{return fn();}
    finally{on.forEach(function(q){stpWear(q[0],q[1]);});}
  }

  /* ---- Kept right ---- */
  /* What a file has, made fit to be drawn (normPres) */
  function stpNorm(a){
    if(a.stp) stpOff(a);
    if(a.k==='chart'||!Array.isArray(a.states)) return;
    a.states.forEach(function(st){
      if(!st||typeof st!=='object') return;
      if(st.rings!=null){
        var r=shbRingsNorm(st.rings);
        if(r) st.rings=r; else delete st.rings;
      }
      if(st.fp) fpTidy(st);
    });
  }
  /* A copy of the object put somewhere else goes there at every step */
  function stpShift(a,dx,dy){
    if(a.k==='chart') return;
    chsOf(a).forEach(function(st){
      if(!st) return;
      if(typeof st.x==='number') st.x+=dx;
      if(typeof st.y==='number') st.y+=dy;
    });
  }
  /* A shape that is given words, or loses them, is another kind of object,
     which has its height and its line under other names (shpWords, shpBare):
     so have the steps after this one, as far as the next that is another
     kind. `words`: is it given them. */
  var STP_NAMES=[['h','fh'],['color','bdc'],['sw','bw'],['style','bds']];
  function stpKind(a,words){
    chsOf(a).slice(a.stp?a.stp.k:0).every(function(st){
      if(!st||st.k) return !st;
      STP_NAMES.forEach(function(p){
        var from=p[words?0:1],to=p[words?1:0];
        if(!(from in st)) return;
        st[to]=st[from];delete st[from];
      });
      return true;
    });
  }

  /* ---- In words ----
     What a step does, for the lists of what happens on a click (chsSay) */
  function stpSay(a,k){
    var x=stpAt(a,k-1),y=stpAt(a,k),d=chsDiff(x,y),n=Object.keys(d);
    function has(l){return n.some(function(q){return l.indexOf(q)>=0;});}
    if(isShp(x)&&isShp(y)&&(x.shape||'rect')!==(y.shape||'rect'))
      return 'Turns into: '+shpNameOf(y.shape||'rect').toLowerCase();
    if(d.text!=null){
      var t=String(d.text).replace(/\s+/g,' ').trim();
      /* (an equation as it reads, not as it is written) */
      if(isMaths(y)) t=texPlain(t.replace(/^\$+\s*|\s*\$+$/g,''))
        .replace(/\s+/g,' ').trim();
      if(t) return '\u201c'+(t.length>40?t.slice(0,39)+'\u2026':t)
        +'\u201d';
    }
    if(!n.length) return 'No change yet';
    if(has(['shape','adj','rings'])) return 'Another shape';
    if(has(['x','y'])) return 'Moves';
    if(has(['w','h','fh','size'])) return 'Another size';
    return has(['rot'])&&n.length===1?'Turns':'A new look';
  }

  /* ---- In a .pptx ----
     PowerPoint has nothing that turns one object into another. It gets each
     step as an object of its own, the one before leaving on the click that
     brings the next; a run's last is the one it gets (as chsPptx has it for
     a chart), and a mark on it goes the same way (mkPptx, 48q3). The slide's
     objects: [object, null], and [the object at a step, what is said of it]
     for one that has any. `clk`: the slide has its clicks there; a board has
     none. */
  function stpPptx(s,note,clk){
    var plan=flipPlan(s),out=[];
    (s.annots||[]).forEach(function(a,i){
      var marks=a&&!a.hide&&!note.dry&&mkOf(a)?mkPptx(s,a,plan,clk):null;
      if(marks){
        marks.forEach(function(q){q[1].i=i;out.push(q);});
        return;
      }
      if(!a||a.k==='chart'||!chsOf(a).length){out.push([a,null]);return;}
      var n=chsClicks(a),ts=clk?chsStops(s,a,plan):[];
      function put(k,o){
        var v=stpAt(a,k);
        delete v.blend;o.i=i;o.k=k;out.push([v,o]);}
      /* a picture of what is under it cannot be of each: not blended */
      if(blendOf(a)) note.blend=(note.blend|0)+1;
      if(!n||!ts.length){put(chsAfterClick(a,n),{});return;}
      note.turns=(note.turns|0)+n;
      var is=a.name||chsNoun(a).replace(/^./,function(c){
        return c.toUpperCase();});
      for(var k=0;k<=n;k++) put(chsAfterClick(a,k),{own:a.name,
        name:is+', step '+(k+1)+' of '+(n+1),
        cwIn:k?ts[k-1]:null,cwOut:k<n?ts[k]:null,
        cwAfter:k?autoAfter(s,ts[k-1]):0});
    });
    return out;
  }
  function stpPptxItem(it,st){   /* one of its items */
    if(!it.name||it.name===st.own||it.name==='Equation')
      it.name=st.name||it.name;
    ['cwIn','cwOut','cwAfter'].forEach(function(q){
      if(st[q]!=null) it[q]=st[q];});
  }
  /* A slide like `s` with these alone on it, each simply there: to draw an
     object at one of its steps by itself */
  function stpSheet(s,list){
    return Object.assign({},s,{layout:'blank',annots:list.map(function(a){
      var v=Object.assign({},a);
      STP_STILL.forEach(function(q){delete v[q];});
      stpWhose.set(v,[stpOf(a),stpNth(a)]);
      return v;})});
  }

  /* ---- Drawn ----
     The object at one of its steps, drawn by itself for the change to be
     read off: beside its layer, in a layer of its own, by the renderer that
     draws the slide. Null when it has an equation that is not typeset. */
  var STP_STILL=('anim out outfx paths focus motion mo fanim fb fbf fbm tie hide '
    +'priv lock grp sync anch').split(' ');
  function stpDraw(a,s,k,layer){
    var sl=stpSheet(s,[stpAt(a,k)]),el=null;
    stpBeside(layer,function(L){
      el=stpAlone(L,sl);
      if(el&&hasMaths(sl.annots[0])&&!el.querySelector('mjx-container')) el=null;
    });
    if(el) el.removeAttribute('data-idx');
    return el;
  }
  /* `fn` with a layer beside this one, as big as it is and not seen */
  function stpBeside(layer,fn){
    var L=document.createElement('div');
    L.className='annot-layer';
    L.style.visibility='hidden';L.style.pointerEvents='none';
    layer.parentNode.insertBefore(L,layer.nextSibling);
    try{fn(L);}finally{L.remove();}
  }
  /* A slide drawn in a layer that is no part of the editor, as the show has
     it at its start; and the first thing on it */
  function stpAlone(L,sl){
    var was=[mode,selAnnot,selSet,storyPaint,revealCount];
    L._alone=true;
    try{
      mode='view';selAnnot=null;selSet=[];storyPaint=true;revealCount=0;
      renderAnnots(L,sl);
    } finally {
      mode=was[0];selAnnot=was[1];selSet=was[2];storyPaint=was[3];
      revealCount=was[4];
    }
    return L.querySelector('.an-item[data-idx="0"]');
  }
  /* The change that ends as `el`, from the steps `ks` before it */
  function stpRun(el,s,a,ks,ms,at){
    try{
      return itemMorph(el,ks.map(function(k){return function(){
        return stpDrawFor(el,a,s,k);};}),ms,at,itemTween);
    }catch(e){return null;}
  }
  /* `el` may be in the presenter's window, which is another page: its steps
     are drawn in this one, on a slide of the same size out of sight */
  function stpDrawFor(el,a,s,k){
    var by=el.parentNode;
    return el.ownerDocument===document?stpDraw(a,s,k,by)
      :stpAway(s,by.offsetWidth,by.offsetHeight,function(layer){
        return stpDraw(a,s,k,layer);});
  }
  /* `fn` with the layer of an empty page like the slide's, that size and out
     of sight */
  function stpAway(s,w,h,fn){
    var host=document.createElement('div'),
      page=host.appendChild(document.createElement('div')),
      layer=page.appendChild(document.createElement('div'));
    host.className='jvp-slidehost';
    host.style.cssText='position:fixed;left:-99999px;top:0';
    page.className='slide slide-blank';
    page.style.cssText='position:relative;width:'+w+'px;height:'+h+'px';
    layer.className='annot-layer';
    document.body.appendChild(host);
    try{slideContext(page,s);return fn(layer);}
    finally{host.remove();}
  }
  /* A frame of an exported page (chsMark): the drawings the object goes
     through on its click, kept with it. One with an equation that is not
     typeset yet gets them once it is (stpMarkLate). */
  function stpMark(el,s,a,ks,ms){
    var was=ks.map(function(k){return stpDraw(a,s,k,el.parentNode);});
    el._stpWait=was.every(Boolean)?null:[s,a,ks,ms];
    if(el._stpWait) return;
    var t=document.createElement('template');
    was.forEach(function(w){t.content.appendChild(w);});
    el.appendChild(t);
    el.setAttribute('data-jv-m',JSON.stringify(ms));
  }
  function stpMarkLate(root){
    $$('.an-item',root).forEach(function(el){
      if(el._stpWait) stpMark.apply(null,[el].concat(el._stpWait));});
  }
  /* Once a slide is drawn (the end of paintAnnots, when its words have their
     size): the changes that are going on. What was kept from the last
     drawing is still playing its own. */
  function stpPlay(layer,s,kept){
    if(layer._mopc) (s.annots||[]).forEach(function(a,i){
      if(!a||a.k==='chart'||!a.stp||!chsClicks(a)) return;
      var el=layer.querySelector('.an-item[data-idx="'+i+'"]');
      if(el&&!kept.has(el)) chsPlay(layer._mopc,s,a,i,el,a.stp.k);});
  }
