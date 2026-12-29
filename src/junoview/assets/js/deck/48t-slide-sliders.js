/* 48t-slide-sliders.js: sliders on the slide, for a drawing or some code.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Sliders on the slide ----
     An animated drawing (48l) and a code box that runs (53c) may have some
     of the values in their code (48k) as sliders on the slide:

       a.sliders = [{n: 'turns'}, {n: 'freq', lo: 0, hi: 10, label: 'Hz'}]

     `n` is the value's name in the code. What it may be is what its comment
     says, or what is written here: `lo`, `hi` and `step` for a number,
     `opts` for words to pick from, and `label`.

     They are in the object's own box, under the drawing and between code
     and what it printed, so they cover nothing and go where it goes. On the
     slide in the editor, in the show and in the presenter's window; never in
     a print, a picture or an exported page, which have the object as it is.

     In the show the file stays as it is. What a slider has made of an
     object is held in `sldNow` until the show ends, and everything that
     draws the object asks here first (sldFilm, sldAs). In the editor a
     slider changes the code, as typing the value would. */
  var sldNow=new Map();     /* film or code box -> what sldState says */
  var sldRows=[];           /* the rows on the screens: {a, s, el, sig, show} */
  var sldHeld=null;         /* {oid, n}: the slider that has the keys */
  var sldAway=null;         /* {root, s}: the presenter's copy of slide s */

  /* PURE. An object's sliders as knobs (48k), in the order of the code */
  function sldKnobs(list,src,lang){
    var by={};
    (Array.isArray(list)?list:[]).forEach(function(x){
      if(x&&typeof x==='object'&&typeof x.n==='string') by[x.n]=x;});
    return knobsMay(src,lang).filter(function(k){return by[k.name];})
      .map(function(k){return sldKnob(k,by[k.name]);})
      .filter(function(k){return k.kind!=='choice'||k.opts.length>1;});
  }
  /* PURE. Knob `k` as `x`, an entry of a.sliders, has it */
  function sldKnob(k,x){
    var lo=x.lo==null||x.lo===''?NaN:+x.lo,hi=x.hi==null||x.hi===''?NaN:+x.hi,
      own=isFinite(lo)&&isFinite(hi)&&lo!==hi,o={},name;
    Object.keys(k).forEach(function(p){o[p]=k[p];});
    if(k.kind==='number'){
      if(own){
        o.lo=Math.min(lo,hi,k.value);o.hi=Math.max(lo,hi,k.value);
        o.step=+x.step>0?+x.step
          :knobStep(Math.min(lo,hi),Math.max(lo,hi),
            [String(lo),String(hi),k.raw]);
      }
    } else if(k.kind==='choice'&&Array.isArray(x.opts)&&x.opts.length){
      o.opts=x.opts.map(String);
      if(o.opts.indexOf(k.value)<0) o.opts.unshift(k.value);
    }
    name=typeof x.label==='string'&&x.label.trim()||k.label||k.name;
    o.label=knobUp(name);
    return o;
  }
  /* PURE. a.sliders for the same code in the other language, where a value
     may have another name (knobsCarry) */
  function sldRename(list,src,lang,to,toLang){
    var was=knobsOf(src,lang).map(function(k){return k.name;}),
      now=knobsOf(to,toLang);
    return list.map(function(x){
      var o={},i=was.indexOf(x&&x.n);
      Object.keys(x||{}).forEach(function(p){o[p]=x[p];});
      if(i>=0&&now[i]) o.n=now[i].name;
      return o;});
  }
  /* the code of an object and its language, whichever kind it is */
  function sldSrc(a){return isFilm(a)?String(a.film.src||''):String(a.text||'');}
  function sldLang(a){
    return isFilm(a)?a.film.lang==='python'?'python':'javascript'
      :cbLangOr(a.lang).id;}
  function sldKey(a){return isFilm(a)?a.film:a;}
  function sldCan(a){return isFilm(a)||!!a&&a.k==='code'&&cbRunnable(a);}
  /* the code with the values its sliders are at */
  function sldText(a){
    var st=sldNow.get(sldKey(a)),D=mode==='edit'&&isFilm(a)&&fpnDraft;
    return D&&D.oid===a.oid?D.src:st?st.src:sldSrc(a);
  }
  /* its sliders, at those values */
  function sldOf(a){
    return a&&a.sliders&&sldCan(a)
      ?sldKnobs(a.sliders,sldText(a),sldLang(a)):[];}
  /* are they there? Not while code keeps what it prints for its click */
  function sldUp(a,s){return !!sldOf(a).length&&(isFilm(a)||cbRunReached(s,a));}

  /* ---- What a slider has made of an object ----
     {src the code with the values it is at, m the drawing or out what the
     code printed, ms how long it took, job the run going on, want the one
     after it}. */
  function sldState(a){
    var k=sldKey(a),st=sldNow.get(k);
    if(!st){
      st={a:a,src:sldSrc(a),lang:sldLang(a),ms:0,job:null,want:''};
      sldNow.set(k,st);}
    return st;
  }
  /* the drawing a slider has made of a film, for the player (flmPlays) */
  function sldFilm(f){
    var st=sldNow.get(f);
    return st&&st.m||null;}
  /* is a code box at another value than the file has? */
  function sldMoved(a){
    var st=sldNow.get(a);
    return !!st&&mode==='view'&&st.src!==String(a.text||'');}
  /* `fn` with a code box as its sliders have it, for whatever draws it on a
     screen: its words and what it printed. Put back at once. */
  function sldAs(a,fn){
    var st=printAll?null:sldNow.get(a),text,out;
    if(!st) return fn();
    text=a.text;out=a.out;
    a.text=st.src;
    if(st.out) a.out=st.out;
    try{return fn();}
    finally{a.text=text;if(out===undefined) delete a.out;else a.out=out;}
  }
  /* it has been typed in (codeEditOpen), and the file has what was typed */
  function sldTyped(a,v){
    var st=sldNow.get(a);
    if(st) st.src=v;
    if(a.sliders) sldBoxes(a).forEach(function(box){
      sldInto(box,a,pres.slides[cur]);});
  }
  /* the file has what the box printed: that is what is shown */
  function sldKept(a){
    var st=sldNow.get(a);
    if(st&&st.src===String(a.text||'')) sldNow.delete(a);}
  /* The show has ended. Code that ran with other values left them with the
     code it shares its variables with: each such box is run again as the
     file has it, unseen. */
  function sldOver(){
    var again=pres&&!pres.cbIso&&sldNow.size?cbAllBoxes().filter(function(x){
      var st=sldNow.get(x.a);
      return st&&(st.ran||st.job);}):[];
    sldNow.clear();
    sldHeld=null;
    again.forEach(function(x){sldGo(sldLang(x.a),String(x.a.text||''));});
  }

  /* ---- The row ---- */
  /* what has to be the same for a row to stay: all but the values */
  function sldSig(ks){
    return JSON.stringify(ks.map(function(k){
      return [k.name,k.kind,k.label,k.lo,k.hi,k.step,k.opts];}));}
  /* a row for `a` of slide s, in document `d` */
  function sldRow(a,s,d){
    if(!sldUp(a,s)) return null;
    var ks=sldOf(a),el=d.createElement('div'),g=d.createElement('div');
    el.className='an-kn';g.className='an-kn-g';
    el.appendChild(g);
    var R={a:a,s:s,el:el,sig:sldSig(ks),show:{}};
    ks.forEach(function(k){g.appendChild(sldOne(R,k,d));});
    /* a press on a slider is the slider's: it moves no object, and one
       beside it does not move the talk on */
    ['pointerdown','mousedown','click','dblclick'].forEach(function(t){
      el.addEventListener(t,function(e){
        if(mode==='edit'){
          if(tool!=='select'){if(t==='mousedown') e.preventDefault();return;}
          if(!e.target.closest('input,select')) return;
          if(t==='mousedown') sldPick(a);
        }
        e.stopPropagation();});});
    sldRows.push(R);
    return el;
  }
  /* one of them: its name, the control, and for a number what it is at */
  function sldOne(R,k,d){
    var w=d.createElement('label'),lab=d.createElement('span'),el,out;
    w.className='an-kn-i an-kn-'+k.kind;
    lab.className='an-kn-l';lab.textContent=k.label;
    if(k.kind==='choice'){
      el=d.createElement('select');
      k.opts.forEach(function(o){
        var x=d.createElement('option');
        x.value=o;
        /* (a drawing's as in its pane, code's as they were typed) */
        x.textContent=isFilm(R.a)?knobUp(o):o;
        el.appendChild(x);});
    } else {
      el=d.createElement('input');
      el.type=k.kind==='tick'?'checkbox':'range';
      if(k.kind==='number'){
        el.min=k.lo;el.max=k.hi;el.step=k.step;
        out=d.createElement('span');out.className='an-kn-v';
        /* as wide as its longest, so that nothing moves with it */
        out.style.minWidth=Math.max(knobShown(k.lo,k.step).length,
          knobShown(k.hi,k.step).length)+'ch';
      }
    }
    el.setAttribute('aria-label',k.label);
    el.setAttribute('data-knob',k.name);
    if(mode==='edit'&&lockedAll(R.a)) el.disabled=true;
    if(k.kind==='tick') w.appendChild(el);
    w.appendChild(lab);
    if(k.kind!=='tick') w.appendChild(el);
    if(out) w.appendChild(out);
    function show(v){
      if(k.kind==='tick'){el.checked=!!v;return;}
      if(el.value!==String(v)) el.value=v;
      /* (what a copy of the slide has chosen is what is marked) */
      if(k.kind==='choice') [].forEach.call(el.options,function(o){
        o.defaultSelected=o.value===String(v);});
      if(!out) return;
      out.textContent=knobShown(v,k.step);
      el.style.setProperty('--kn-at',
        ((v-k.lo)/((k.hi-k.lo)||1)*100).toFixed(2)+'%');
    }
    function now(){return k.kind==='tick'?el.checked
      :k.kind==='number'?+el.value:el.value;}
    if(k.kind==='number') el.addEventListener('input',function(){
      sldMove(R,k.name,now(),false);});
    el.addEventListener('change',function(){sldMove(R,k.name,now(),true);});
    /* In the show the keys are the talk's: let go, a slider gives them back,
       and a clicker's are never a slider's. One reached with Tab keeps the
       rest until Escape. */
    var byHand=false;
    function leave(){
      if(byHand&&mode==='view') d.defaultView.setTimeout(function(){
        el.blur();},0);}
    w.addEventListener('pointerdown',function(){byHand=true;});
    if(k.kind!=='choice') w.addEventListener('click',leave);
    el.addEventListener('change',leave);
    el.addEventListener('pointercancel',leave);
    el.addEventListener('keydown',function(e){
      byHand=false;
      if(mode!=='view'||e.key!=='PageDown'&&e.key!=='PageUp') return;
      e.preventDefault();e.stopPropagation();
      el.blur();
      if(e.key==='PageDown') advance(); else backStep();});
    el.addEventListener('focus',function(){
      sldHeld={oid:R.a.oid,n:k.name,d:d};});
    el.addEventListener('blur',function(){
      if(el.isConnected) sldHeld=null;});
    R.show[k.name]=show;
    show(k.value);
    return w;
  }
  /* every row of an object, at the values it is at */
  function sldShow(a){
    var ks=sldOf(a),st=sldNow.get(sldKey(a)),busy=!!(st&&st.job);
    sldRows.forEach(function(R){
      if(R.a!==a) return;
      ks.forEach(function(k){if(R.show[k.name]) R.show[k.name](k.value);});
      R.el.classList.toggle('busy',busy);});
  }
  /* in the editor, the object whose slider is pressed is the one selected */
  function sldPick(a){
    var s=pres.slides[cur],i=s?(s.annots||[]).indexOf(a):-1,
      l=stage.querySelector('.annot-layer');
    if(i>=0&&l&&selAnnot!==i&&!lockedAll(a)) selectAnnot(l,i);
  }
  /* on the stage, once a slide is drawn. A code box has its row from the
     start (codeBoxEl), since what is beside it goes by how tall it is; an
     object that was left where it was has the one it had. */
  function sldOnStage(layer){
    return !printAll&&(mode==='edit'||mode==='view')&&!isLogbook()
      &&!!layer&&!!stage&&stage.contains(layer)
      &&layer.classList.contains('annot-layer')
      &&!(typeof storyPaint!=='undefined'&&storyPaint);
  }
  function sldPaint(layer,s){
    if(!sldOnStage(layer)) return;
    sldRows=sldRows.filter(function(R){
      return R.el.isConnected&&R.el.ownerDocument.defaultView;});
    (s.annots||[]).forEach(function(a,i){
      if(!a||!sldCan(a)||a.hide) return;
      var box=layer.querySelector('.an-item[data-idx="'+i+'"]');
      if(box) sldInto(box,a,s);});
    /* one that had the keys has them again, unless it is not here */
    var h=sldHeld;
    if(h&&h.d===document&&!sldRows.some(function(R){
      var el=R.a.oid===h.oid&&layer.contains(R.el)
        &&R.el.querySelector('[data-knob="'+h.n+'"]');
      if(el&&document.activeElement!==el) el.focus({preventScroll:true});
      return !!el;})) sldHeld=null;
    sldWarm(s);
  }
  /* the row of `a` in `box`, wherever that is: the stage, the presenter's
     slide, one blown up. `lay` is the layer the box is going on. */
  function sldInto(box,a,s,lay){
    lay=lay||box.closest('.annot-layer');
    var was=box.querySelector('.an-kn'),row,at,
      R=was&&sldRows.filter(function(x){return x.el===was;})[0];
    if(R&&R.a===a&&R.sig===sldSig(sldOf(a))&&sldUp(a,s)){sldShow(a);return;}
    if(was) was.remove();
    row=sldRow(a,s,box.ownerDocument);
    if(isFilm(a)){
      box.classList.toggle('an-has-kn',!!row);
      /* on a drawing that is the whole slide it lies over the foot */
      box.classList.toggle('an-kn-over',!!row&&(a.h||24)>=99);
    }
    if(!row) return;
    row.style.fontSize=lay?sldType(a,lay):was?was.style.fontSize:'';
    if(isFilm(a)) box.appendChild(row);
    else {
      at=box.querySelector('.cw-say')||box.querySelector('.an-code-src');
      box.insertBefore(row,at?at.nextSibling:box.firstChild);
    }
    sldShow(a);
  }
  /* as large as the code beside it, and never too small to read */
  function sldType(a,layer){
    return 'calc('+fontPx(layer,isFilm(a)?2.4:Math.max(2.1,cbSize(a)))
      +' * var(--talk-text,1))';}
  /* a copy of what is on the stage, which has the row and nothing that
     listens to it: the presenter's slide, one object blown up */
  function sldCopy(root,s){
    sldAway={root:root,s:s};
    (s.annots||[]).forEach(function(a){
      var box=a&&a.sliders&&!a.hide&&sldThere(a);
      if(box) sldInto(box,a,s);});
  }
  /* an object in the presenter's copy */
  function sldThere(a){
    var w=sldAway,i=w?(w.s.annots||[]).indexOf(a):-1;
    return i>=0&&w.root.isConnected&&w.root.ownerDocument.defaultView
      ?w.root.querySelector('.annot-layer>.an-item[data-idx="'+i+'"]'):null;
  }
  function sldTwin(item,clone){
    var s=pres.slides[cur],a=s&&(s.annots||[])[+item.getAttribute('data-idx')],
      was=item.querySelector('.an-kn'),c,row;
    if(!a||!a.sliders||!was) return;
    c=getComputedStyle(was);
    sldInto(clone,a,s);
    /* it is off the slide, whose colours these are */
    row=clone.querySelector('.an-kn');
    if(!row) return;
    row.style.color=c.color;
    row.style.setProperty('--kn-ink',c.getPropertyValue('--kn-ink'));
  }

  /* ---- Moved ---- */
  function sldMove(R,name,v,done){
    var a=R.a,st,k;
    if(mode==='edit'&&isFilm(a)){
      /* the drawing's own pane does this, open or not */
      sldPick(a);
      fpnKnob(name,v,done);
      sldShow(a);
      return;
    }
    if(mode==='edit'&&!sldNow.has(a)) histSettle();
    st=sldState(a);
    k=sldOf(a).filter(function(x){return x.name===name;})[0];
    if(!k) return;
    /* (somebody following a talk is looking on their own now) */
    if(typeof liveFollowOwn==='function') liveFollowOwn();
    st.src=knobWrite(st.src,st.lang,k,v);
    if(!isFilm(a)) sldWords(a);
    if(mode==='edit'&&done){sldKeep(a);return;}
    if(done||sldQuick(st)) sldRun(st,R.s,done);
    sldShow(a);
    sldTell();
  }
  /* quick enough to follow a slider as it is dragged */
  function sldQuick(st){return st.lang==='javascript'||st.ms>0&&st.ms<500;}
  /* in the editor, let go: the file has the value and what it printed, and
     so have the boxes that go on from it, as one step of undo */
  function sldKeep(a){
    var st=sldNow.get(a),src=st.src;
    st.want='';
    if(src===String(a.text||'')&&!st.ran&&!st.job){
      sldNow.delete(a);sldBox(a);return;}
    a.text=src;
    markDirty(true);
    [a].concat(sldNext(a)).reduce(function(p,b){
      return p.then(function(){
        if(!cbPlaced(b)){sldNow.delete(b);return null;}
        return cbExec(b,true,true).then(function(){
          return sldSeen(b.out);}).then(function(){
            /* unless it has been moved again since */
            if(b===a&&a.text!==src) return;
            sldNow.delete(b);sldBox(b);});
      });
    },Promise.resolve()).then(function(){
      if(cbPlaced(a)&&a.text===src) markDirty();});
  }
  /* One run at a time, and the latest value next, so what is on the slide is
     never behind by more than one. `done`, and all of a drawing is drawn. */
  function sldRun(st,s,done){
    if(st.job){st.want=done||st.want==='all'?'all':'look';return st.end;}
    var a=st.a;
    st.want='';st.job=1;
    st.end=(isFilm(a)?sldDraw(st,s,done):sldCode(st,st.src)).then(function(r){
      st.job=0;
      if(sldNow.get(sldKey(a))!==st) return r;
      if(st.want) return sldRun(st,s,st.want==='all');
      sldShow(a);
      return r;
    });
    sldShow(a);
    return st.end;
  }
  function sldDraw(st,s,all){
    var a=st.a,f=a.film,dur=flmOpt(f).dur;
    return flmRun({lang:st.lang,src:st.src,dur:dur,aspect:flmAspect(a,s),
      count:all?0:flmLook(dur)}).done.then(function(r){
      st.ms=r.ms||1;
      /* one that cannot be drawn leaves the last that could */
      if(!r.raw||sldNow.get(f)!==st) return r;
      st.m=flmModel(f,s,r.raw);
      flmShow().swap(f,st.m);
      if(st.lang!=='javascript'){st.raw=r.raw;st.out=null;sldTell();}
      return r;
    });
  }
  /* PURE. Does what a run said mean that code before it has not been run? */
  function sldLacks(t){
    return /\bNameError: name|ReferenceError: \S+ is not defined|object '[^']+' not found|could not find function/
      .test(String(t||''));}
  function sldGo(lang,src){
    return cbRunCode(lang,src,null,cbNs(),null,
      lang==='python'?cbDataPrep:null).done;}
  /* the boxes before `a` in the presentation, in its language */
  function sldBefore(a){
    var all=cbAllBoxes().map(function(x){return x.a;}),i=all.indexOf(a),
      lang=sldLang(a);
    return all.slice(0,Math.max(0,i)).filter(function(x){
      return sldLang(x)===lang;});
  }
  function sldCode(st,src){
    var a=st.a,lang=st.lang;
    if(typeof scrInitFor==='function') scrInitFor(lang);
    return sldGo(lang,src).then(function(r){
      /* the code it goes on from has not been run since the file was
         opened: that first, once, and nothing of it is kept */
      if(r.ok||pres.cbIso||st.tried===cbRunners[lang]||!sldLacks(r.out))
        return r;
      st.tried=cbRunners[lang];
      sldBefore(a).forEach(function(x){sldGo(lang,sldText(x));});
      return sldGo(lang,src);
    }).then(function(r){
      if(sldNow.get(a)!==st) return r;
      st.ms=r.ms||1;
      if(r.ok) st.ran=1;
      if(r.stopped) return r;
      var out=cbResult(r,function(u){return {k:'live',src:u};});
      return sldSeen(out).then(function(){
        if(sldNow.get(a)!==st) return r;
        st.out=out;
        sldBox(a);
        sldTell();
        if(r.ok&&mode==='view') sldOn(st);
        return r;
      });
    });
  }
  /* the pictures of an output, ready to be shown: one that is not would
     leave its place empty for a moment. No longer than a moment. */
  function sldSeen(out){
    return Promise.race([
      new Promise(function(r){setTimeout(r,400);}),
      Promise.all(((out&&out.img)||[]).map(function(f){
        var im=new Image(),src=cbFigSrc(f);
        if(!src||!im.decode) return null;
        im.src=src;
        return im.decode().catch(function(){});}))]);
  }
  /* Run, on a box whose sliders have been moved (cbExec) */
  function sldAgain(a){
    var st=sldNow.get(a);
    return sldRun(st,pres.slides[cur],true)||Promise.resolve({ok:true});
  }

  /* ---- Code that goes on from it ----
     PURE. The names some code sets for the code after it: what it gives a
     value or defines, at the start of a line. Not what it imports, which is
     the same whenever it is run. */
  function sldSets(t,lang){
    var out=[],names=lang==='r'?/[A-Za-z.][\w.]*/g:/[A-Za-z_$][\w$]*/g;
    String(t||'').split('\n').forEach(function(l){
      if(!/^\s/.test(l)) l.split(';').forEach(function(s){
        s=s.trim();
        var m=/^(?:async\s+)?(?:def|class|function\*?)\s+([\w$]+)/.exec(s),v;
        if(m){out.push(m[1]);return;}
        /* what is to the left of its first = or <- */
        m=/^((?:const|let|var)\s+)?([^=(#]*?)\s*(?:[-+*\/%|&^]*=(?![=>])|<<?-)/
          .exec(s);
        if(!m) return;
        v=m[2].replace(/:.*$/,'').replace(/([\w$])\[.*$/,'$1');
        if(lang!=='r') v=v.replace(/\.[\w$.]*/g,'');
        out=out.concat(v.replace(/\$[\w.]+$/,'').match(names)||[]);
        /* const a = 1, b = 2 */
        if(m[1]) s.replace(/,\s*([A-Za-z_$][\w$]*)\s*=(?![=>])/g,
          function(_,n){out.push(n);});
      });});
    return out;
  }
  /* PURE. Which of `list`, the code of each box after one whose code is
     `src`, goes on from what it sets, or from one that does: the places in
     the list. */
  function sldFrom(src,list,lang){
    var given={},out=[];
    function gives(t){
      sldSets(t,lang).forEach(function(n){given['~'+n]=1;});}
    function takes(t){
      return (String(t).match(/[A-Za-z_$.][\w$.]*/g)||[]).some(function(w){
        return given['~'+w]||given['~'+w.split(/[.$]/)[0]];});
    }
    gives(src);
    list.forEach(function(t,i){
      if(takes(t)){out.push(i);gives(t);}});
    return out;
  }
  /* the boxes further down the slide that do, and show what they printed */
  function sldNext(a){
    var s=pres.slides[cur],lang=sldLang(a),all,rest;
    if(pres.cbIso||!s||(s.annots||[]).indexOf(a)<0) return [];
    all=cbAllBoxes().filter(function(x){
      return pres.slides[x.si]===s&&sldLang(x.a)===lang;})
      .map(function(x){return x.a;});
    rest=all.slice(all.indexOf(a)+1);
    return sldFrom(sldText(a),rest.map(sldText),lang).map(function(i){
      return rest[i];}).filter(function(b){
        return !b.hide&&cbRunReached(s,b)
          &&!!(b.out||(sldNow.get(b)||{}).out);});
  }
  /* ...run again in their turn: what they print follows too */
  function sldOn(st){
    sldNext(st.a).forEach(function(b){
      sldRun(sldState(b),pres.slides[cur],true);});
  }

  /* ---- Shown ---- */
  /* the code with the value in it, everywhere the box is */
  function sldWords(a){
    var ed=mode==='edit';
    sldBoxes(a).forEach(function(box){
      var c=box.querySelector('.an-code-pre code');
      if(!c||box.querySelector('.an-code-ta')) return;
      sldAs(a,function(){
        c.innerHTML=cbFace(a,ed,cbGut(ed));
        if(cwOf(a).length) cwPaintEl(box,pres.slides[cur],a);});
    });
  }
  function sldBoxes(a){
    return [cbBoxOf(a),sldThere(a)].concat(sldRows.map(function(R){
      return R.a===a&&R.el.isConnected&&R.el.closest('.an-item');}))
      .filter(function(x,i,all){return x&&all.indexOf(x)===i;});
  }
  /* ...and what it printed */
  function sldBox(a){
    sldWords(a);
    sldBoxes(a).forEach(function(box){
      var now=sldAs(a,function(){return cbOutEl(a,mode==='edit');});
      cbOutPut(box,now&&box.ownerDocument!==document
        ?box.ownerDocument.importNode(now,true):now);
    });
    sldShow(a);
  }

  /* ---- For the people who follow along ----
     The followers of a live share (66-live.js) see what the presenter's
     sliders make of a slide. They are sent the values the sliders are at,
     what code printed, and what a drawing made in Python drew. A drawing in
     JavaScript is drawn again on their own screens as the values come, and
     no other code is run there: it may need files only the presenter has,
     or a language that a phone would first have to fetch. */
  function sldTell(){
    if(mode==='view'&&typeof liveLeadSoon==='function') liveLeadSoon();}
  /* the objects of slide s that are not as the file has them, each with the
     values that are others: {oid: {name: value}} */
  function sldValues(s){
    var out={};
    ((s&&s.annots)||[]).forEach(function(a){
      var st=a&&a.oid&&sldNow.get(sldKey(a)),src=st&&sldSrc(a),was,v={};
      if(!st||st.src===src&&!st.out) return;
      if(a.sliders&&st.src!==src){
        was=sldKnobs(a.sliders,src,st.lang);
        sldOf(a).forEach(function(k,i){
          if(!was[i]||was[i].value!==k.value) v[k.name]=k.value;});
      }
      out[a.oid]=v;
    });
    return out;
  }
  /* what code on slide s has printed since it was last sent, or drawn as a
     film keeps it: {oid: out}, null when there is nothing new */
  function sldPrinted(s){
    var out=null;
    ((s&&s.annots)||[]).forEach(function(a){
      var st=a&&a.oid&&sldNow.get(sldKey(a)),p;
      if(st&&st.raw&&!st.out){
        p=flmPack(st.raw);
        if(p.d.length>FLM_TOO_BIG) return;
        st.out={film:{n:p.n,d:p.d,h:st.raw.h,s:st.raw.s}};
      }
      if(st&&st.out&&st.sent!==st.out){out=out||{};out[a.oid]=st.out;}});
    return out;
  }
  /* `ran`, from sldPrinted, was sent, or did not arrive */
  function sldSent(ran,ok){
    sldNow.forEach(function(st){
      if(st.out&&ran[st.a.oid]===st.out) st.sent=ok?st.out:null;});
  }
  /* PURE but for the kit. An output from another computer: words, pictures
     and tables, and nothing else, or a drawing's numbers. null when it is
     none */
  function sldSafe(o){
    if(!o||typeof o!=='object') return null;
    if(o.film) return sldSafeFilm(o.film);
    var out={ok:o.ok!==false,t:String(o.t||'').slice(0,CB_OUT_KEEP+80)},
      img=(Array.isArray(o.img)?o.img:[]).filter(function(f){
        return f&&/^data:image\/png;base64,[A-Za-z0-9+\/=]+$/.test(f.src);})
        .map(function(f){
          return {k:'live',src:f.src,w:+f.w||0,h:+f.h||0};}),
      tab=cbTabsKeep(o.tab);
    if(img.length) out.img=img;
    if(tab.length) out.tab=tab;
    return out;
  }
  function sldSafeFilm(f){
    var F=null;
    try{F=flmKit().read(f.d,Math.max(1,Math.min(4000,f.n|0)));}
    catch(e){}                      /* no drawing */
    F=flmSound({f:F,s:f.s,h:f.h});
    return F&&{film:F};
  }
  /* the code of `a` with `v`, the values of some of its sliders */
  function sldWith(a,v){
    var src=sldSrc(a),lang=sldLang(a);
    Object.keys(v||{}).forEach(function(n){
      var k=sldKnobs(a.sliders,src,lang).filter(function(x){
        return x.name===n;})[0];
      if(k&&(k.kind!=='choice'||k.opts.indexOf(v[n])>=0))
        src=knobWrite(src,lang,k,v[n]);});
    return src;
  }
  /* a follower's slide s made as the presenter's is: `v` from sldValues
     there, and `ran`, a Map of what code printed (sldSafe) */
  function sldFollow(s,v,ran){
    ((s&&s.annots)||[]).forEach(function(a){
      if(!a||!a.oid||!sldCan(a)) return;
      var key=sldKey(a),st=sldNow.get(key),on=v&&v[a.oid],
        here=isFilm(a)&&sldLang(a)==='javascript',src=sldWith(a,on),
        out=on&&!here&&ran&&ran.get(a.oid)||null;
      if(out&&isFilm(a)!==!!out.film) out=null;
      if(src===sldText(a)&&(here||(st&&st.out||null)===out)) return;
      if(src===sldSrc(a)&&!out){
        /* as the file has it again */
        clearTimeout(st.t);sldNow.delete(key);
        if(!isFilm(a)) sldBox(a);
        else if((st=flmPlays(a.film,s))) flmShow().swap(a.film,st);
      } else {
        /* (a run of this follower's own that is still going on is not to
           put what it makes here) */
        if(!here) sldNow.delete(key);
        st=sldState(a);st.src=src;
        if(here) sldAfter(st,s);
        else {
          st.out=out;
          if(!isFilm(a)) sldBox(a);
          else if(out) flmShow().swap(a.film,st.m=flmModel(a.film,s,out.film));
        }
      }
      sldShow(a);
    });
  }
  /* drawn as the values come, where that is quick, and in full once they
     have stopped */
  function sldAfter(st,s){
    clearTimeout(st.t);
    st.t=setTimeout(function(){
      if(sldNow.get(sldKey(st.a))===st) sldRun(st,s,true);},400);
    if(sldQuick(st)) sldRun(st,s,false);
  }

  /* ---- Ready before it is wanted ----
     Python and R take some seconds to start, and so do the packages the
     code imports. In a show they are started as a slide with sliders in
     them comes up, or the one before it: the language, and the packages of
     this list, and none of the presentation's code. Not on the screens of
     people who follow along. */
  var SLD_PACKS=['numpy','matplotlib','pandas','scipy','sympy','sklearn'],
    sldWarmed={},sldWarmT=0;
  function sldWarm(s){
    if(mode!=='view'||typeof LIVE!=='undefined'&&LIVE
      &&(LIVE.role==='follow'||LIVE.following)) return;
    clearTimeout(sldWarmT);
    sldWarmT=setTimeout(function(){
      if(mode!=='view'||!pres) return;
      [s,pres.slides[nextShown(pres.slides.indexOf(s),1)]].forEach(function(x){
        ((x&&x.annots)||[]).forEach(function(a){
          if(a&&!a.hide&&sldOf(a).length) sldWarmFor(sldLang(a),sldSrc(a));});
      });
    },600);
  }
  /* PURE. What of the list some Python imports */
  function sldPacks(src){
    return SLD_PACKS.filter(function(n){
      return new RegExp('^\\s*(?:import|from)\\s+(?:.*,\\s*)?'+n+'\\b','m')
        .test(src);});
  }
  function sldWarmFor(lang,src){
    if(lang==='javascript') return;
    var R=cbRunners[lang],need=lang==='python'?sldPacks(src).filter(
      function(n){return !(R&&sldWarmed[n]===R);}):[];
    if(R&&R.warm&&!need.length) return;
    if(sldWarmed[lang]&&sldWarmed[lang]===R&&!need.length) return;
    cbRunCode(lang,lang==='python'
      ?need.map(function(n){return 'import '+n
        +(n==='matplotlib'?'.pyplot':'');}).join('\n')||'pass'
      :'invisible(NULL)',function(){
        if(cbRunners[lang]) cbRunners[lang].warm=true;},'');
    R=cbRunners[lang];
    sldWarmed[lang]=R;
    need.forEach(function(n){sldWarmed[n]=R;});
  }
