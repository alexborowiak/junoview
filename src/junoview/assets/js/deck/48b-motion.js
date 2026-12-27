/* 48b-motion.js: movement that keeps going, with numbers on it, and the Animation panel that sets them.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Motion settings ----
     `a.motion` names the movement and `a.mo` carries its numbers: speed,
     distance, easing, start time, repeat count and direction. Each is a
     multiplier or plain value with a documented default, and `a.mo` is
     absent on a deck that does not use it.

     "How far" is a custom property (`--mo-amp`) that the keyframes
     multiply by, so one @keyframes per movement covers every amount. The
     other values are terms of the `animation` shorthand, written onto the
     element by motionPaint. An entrance goes into the same shorthand when
     there is one, because two animations on one element share one property
     and combining classes would need a rule per pair. */
  var MOTIONS=[
    ['wobble','Wobble',1.6,'ease-in-out','Rocks from side to side'],
    ['bob','Float',2.6,'ease-in-out','Floats up and down'],
    ['pulse','Pulse',1.8,'ease-in-out','Grows and shrinks'],
    ['sway','Sway',3,'ease-in-out','Slides left and right'],
    ['shake','Shake',0.6,'ease-in-out','Shakes quickly'],
    ['spin','Spin',6,'linear','Turns all the way round'],
    ['swing','Swing',2.4,'ease-in-out','Swings from its top edge'],
    ['breathe','Breathe',3.4,'ease-in-out','Fades softly in and out'],
    ['jelly','Jelly',1.4,'ease-in-out','Squashes and stretches'],
    ['drift','Drift',9,'linear','Wanders slowly in a small circle'],
    ['glow','Glow',2.2,'ease-in-out','Its edge brightens and fades'],
    ['tilt','Tilt',2.8,'ease-in-out','Leans one way and back'],
    ['flicker','Flicker',2.4,'linear','Flickers on and off']];
  function moBase(k){
    var r=null;
    MOTIONS.forEach(function(m){if(m[0]===k) r=m;});
    return r;
  }
  function moLabel(k){var b=moBase(k);return b?b[1]:'';}
  /* Icons are named literally. bic() with a computed key works at runtime
     but the icon contract test scans only for literal one-argument calls
     and would treat the artwork as unused. */
  function moIcon(k){
    if(k==='wobble') return bic('wobble');
    if(k==='bob') return bic('bob');
    if(k==='pulse') return bic('pulse');
    if(k==='sway') return bic('sway');
    if(k==='shake') return bic('shake');
    if(k==='spin') return bic('rotr');
    if(k==='swing') return bic('swing');
    if(k==='breathe') return bic('fade');
    if(k==='jelly') return bic('jelly');
    if(k==='drift') return bic('drift');
    if(k==='glow') return bic('star');
    if(k==='tilt') return bic('rotl');
    if(k==='flicker') return bic('flicker');
    return bic('none');
  }
  /* the six numbers, their defaults, and the bounds a slider offers */
  var MO_EASE=[['','As the movement likes'],['linear','Steady'],
    ['ease-in-out','Slow at both ends'],['ease-in','Slow to start'],
    ['ease-out','Slow to stop'],
    ['cubic-bezier(.34,1.56,.64,1)','Springy']];
  function moNum(v,def,lo,hi){
    var n=parseFloat(v);
    if(!isFinite(n)) return def;
    return Math.max(lo,Math.min(hi,n));
  }
  function moOpt(a){
    var o=(a&&a.mo)||{};
    return {sp:moNum(o.sp,1,0.2,5),amp:moNum(o.amp,1,0.1,5),
      ease:(typeof o.ease==='string')?o.ease:'',
      dl:moNum(o.dl,0,0,20),
      n:Math.round(moNum(o.n,0,0,50)),
      dir:(o.dir<0)?-1:1};
  }
  /* a value that is the default is not stored: a deck with nothing
     customised carries no `mo` at all, which is what keeps every deck
     saved before this byte-identical */
  function moWrite(a,key,val){
    var def={sp:1,amp:1,ease:'',dl:0,n:0,dir:1}[key];
    var mo=a.mo||{};
    if(val===def||val===''+def) delete mo[key];
    else mo[key]=val;
    if(Object.keys(mo).length) a.mo=mo; else delete a.mo;
  }
  /* how long one cycle takes, as the panel says it and the element
     plays it */
  function moDur(k,o){
    var b=moBase(k);
    return b?(b[2]/(o.sp||1)):1;
  }
  /* One element, painted. Called from the renderer's motion pass for
     every item that has one; a reduced-motion reader's !important rule
     still wins over this inline style, which is the whole reason the
     guard is written that way. */
  function motionPaint(el,a){
    if(!el||!a||!a.motion) return;
    /* An object that is leaving leaves: its way out (fxOut) has the
       element's one `animation`, or with none of its own the class's fade
       does, which an inline movement would outrank. */
    if(el.classList.contains('an-anim-out')){
      el.style.animation=el._fxOut||'';return;}
    var b=moBase(a.motion); if(!b) return;
    var o=moOpt(a);
    el.style.setProperty('--mo-amp',String(o.amp));
    /* it moves once it has arrived (fxArrive) */
    var x=el._fxIn,inL=x?fxCss(x):'',inSec=x?x.s:0;
    var layer='an-'+a.motion+' '+(b[2]/(o.sp||1)).toFixed(2)+'s '
      +(o.ease||b[3])+' '+(inSec+o.dl).toFixed(2)+'s '
      +(o.n>0?String(o.n):'infinite')+(o.dir<0?' reverse':'');
    el.style.animation=(inL?(inL+','):'')+layer;
  }
  /* ---- What the panel writes ----
     Every setter applies to the whole selection, as fmtApply does, and
     commits once. */
  function moItems(){
    var s=pres.slides[cur],out=[];
    selIdxs().forEach(function(i){
      var a=(s&&s.annots||[])[i]; if(a) out.push(a);});
    return out;
  }
  function moCommit(){
    markDirty();
    repaintAnimation();
    if(typeof motionSync==='function') motionSync();
    animCfgSync();
  }
  function motionApply(k){
    var items=moItems(); if(!items.length) return false;
    items.forEach(function(a){
      if(k) a.motion=k; else {delete a.motion;delete a.mo;}});
    moCommit();
    return true;
  }
  function motionOpt(key,val){
    var items=moItems(); if(!items.length) return false;
    items.forEach(function(a){if(a.motion) moWrite(a,key,val);});
    moCommit();
    return true;
  }
  /* ---- Make the slide come alive ----
     Each preset acts on the whole slide: it reads what is there and gives
     each kind of object a suitable movement or arrival. Each is a single
     undo step. */
  var LIFE=[
    ['calm','Gentle movement',
     'Slow, small movement on every object: pictures float, words fade '
     +'softly, shapes sway'],
    ['drift','Calm drift','Every object drifts very slowly'],
    ['attention','Attention','The biggest words pulse; nothing else moves'],
    ['cascade','Cascade in',
     'Every object arrives on its own click, floating up'],
    ['fadein','Fade, one per click',
     'Every object arrives on its own click, fading'],
    ['auto','Play by itself',
     'Each object arrives a second after the last, without clicks'],
    ['still','Stop all movement','Takes every movement off this slide']];
  function lifeIcon(id){
    if(id==='calm') return bic('bob');
    if(id==='drift') return bic('drift');
    if(id==='attention') return bic('pulse');
    if(id==='cascade') return bic('rise');
    if(id==='fadein') return bic('fade');
    if(id==='auto') return bic('play');
    return bic('none');
  }
  function lifeBig(s){
    /* the biggest words on the slide: the one "Attention" is about */
    var best=null,bs=-1;
    (s.annots||[]).forEach(function(a){
      if(!a||a.k!=='text'||a.hide) return;
      var sz=+a.size||((a.style&&typeof styleDef==='function')
        ?((styleDef(a.style)||{}).size||2.6):2.6);
      if(sz>bs){bs=sz;best=a;}
    });
    return best;
  }
  function lifeApply(id){
    var s=pres.slides[cur]; if(!s) return;
    var live=(s.annots||[]).filter(function(a){return a&&!a.hide;});
    if(!live.length){toast('Nothing on this slide yet');return;}
    function moveIt(a,k,amp,sp){
      a.motion=k;delete a.mo;
      moWrite(a,'amp',amp);moWrite(a,'sp',sp);
    }
    function stillAll(){
      live.forEach(function(a){delete a.motion;delete a.mo;});
    }
    var said='';
    if(id==='still'){stillAll();said='Movement removed';}
    else if(id==='drift'){
      live.forEach(function(a){moveIt(a,'drift',0.6,0.6);});
      said='Everything drifts';
    } else if(id==='attention'){
      stillAll();
      var big=lifeBig(s);
      if(!big){toast('No words on this slide to draw the eye to');return;}
      moveIt(big,'pulse',0.8,0.8);
      said='\u201c'+String(big.text||'that box').slice(0,24)+'\u201d pulses';
    } else if(id==='calm'){
      live.forEach(function(a){
        if(a.k==='image'||a.k==='flip'||a.k==='cell')
          moveIt(a,'bob',0.55,0.7);
        else if(a.k==='rect'||a.k==='draw') moveIt(a,'sway',0.5,0.5);
        else if(a.k==='text') moveIt(a,'breathe',0.4,0.7);
        else if(a.k==='arrow') moveIt(a,'tilt',0.5,0.6);
        /* a table, a chart, a clip, a web page: the quietest of them */
        else moveIt(a,'breathe',0.3,0.6);
      });
      said='Movement added';
    } else {
      /* the three arrival treatments: reading order, one click each */
      var order=(typeof orderedIdx==='function')
        ?orderedIdx(s):(s.annots||[]).map(function(a,i){return i;});
      var n=0;
      order.forEach(function(i){
        var a=(s.annots||[])[i];
        if(!a||a.hide) return;
        a.anim={type:(id==='cascade')?'rise':'fade',order:n};
        if(id==='auto'&&n>0) a.anim.after=1;
        n++;
      });
      if(!n){toast('Nothing on this slide yet');return;}
      mopLate(s);
      revealCount=0;
      said=(n===1)?(id==='auto'?'1 object plays by itself':'1 object, 1 click')
        :(id==='auto')
        ?(n+' objects play themselves, a second apart')
        :(n+' objects arrive one per click');
    }
    markDirty();repaintAnimation();
    if(typeof animPaneSync==='function') animPaneSync();
    animCfgSync();
    toast(said+' \u2014 Ctrl+Z undoes it');
  }
  /* ---- The animation panel ----
     Everything about the selected object's animation, and the slide's, in
     the pane that lists the clicks. Controls drive the ribbon's own
     buttons where one exists, and write the model directly only where the
     ribbon has nothing (all the numeric settings). */
  /* the deck's colours as dots, plus a picker for any other; the pressed
     one is the box's hlcol (@accent when unset) */
  var HL_TOKENS=[['@accent','Accent'],['@warm','Warm'],['@lift','Lift'],
    ['@calm','Calm'],['@heading','Heading'],['@ink','Ink']];
  function cfgHlColour(host,a){
    var row=cfgRow(host,'cfg-hlcol');
    var cur_=a.anim.hlcol||'@accent';
    HL_TOKENS.forEach(function(t){
      var c=cfgChip(row,'<i class="cfg-dot"></i>',t[1],cur_===t[0],
        'Theme colour '+t[1]+' \u2014 follows the theme colours',
        function(){animSetHl('hlcol',t[0]==='@accent'?'':t[0]);animCfgSync();});
      var dot=c.querySelector('.cfg-dot');
      if(dot) dot.style.background=tokVal(t[0]);
    });
    var pick=document.createElement('input');
    pick.type='color';
    var hex=/^#[0-9a-f]{6}$/i.test(cur_)?cur_:tokVal(cur_);
    pick.value=/^#[0-9a-f]{6}$/i.test(hex)?hex:'#39a9c0';
    pick.title='Any other colour';
    pick.setAttribute('aria-label','Highlight colour');
    pick.addEventListener('click',function(e){e.stopPropagation();});
    function sample(c){
      var pv=host.querySelector('.cfg-hlprev');
      if(pv) pv.style.setProperty('--hl-col',c);
    }
    /* live on the sample while the picker is open */
    pick.addEventListener('input',function(){sample(pick.value);});
    pick.addEventListener('cancel',function(){sample(tokVal(cur_));});
    pick.addEventListener('change',function(){
      animSetHl('hlcol',pick.value);animCfgSync();});
    row.appendChild(pick);
  }
  function cfgHlPreview(host,a){
    var pv=document.createElement('div');
    pv.className='cfg-hlprev';
    pv.setAttribute('data-hlfx',a.anim.hlfx||'both');
    pv.setAttribute('data-hlrest',a.anim.hlrest||'dim');
    pv.style.setProperty('--hl-col',tokVal(a.anim.hlcol||'@accent'));
    pv.style.setProperty('--hl-scale',
      String((a.anim.hlsize>0?a.anim.hlsize:104)/100));
    [['an-hl-rest','The bullet before it'],['an-hl','The one this click is about'],
     ['an-hl-wait an-hl-rest','The one still to come']].forEach(function(p){
      var sp=document.createElement('span');
      sp.className='an-part '+p[0];sp.textContent=p[1];
      pv.appendChild(sp);
    });
    host.appendChild(pv);
    return pv;
  }
  function cfgHead(host,txt){
    var h=document.createElement('div');
    h.className='anim-h';h.textContent=txt;host.appendChild(h);
    return h;
  }
  function cfgNote(host,txt){
    var n=document.createElement('div');
    n.className='cfg-note';n.textContent=txt;host.appendChild(n);
    return n;
  }
  function cfgChip(row,html,label,on,tip,fn){
    var b=document.createElement('button');
    b.type='button';b.className='cfg-chip'+(on?' on':'');
    b.setAttribute('aria-pressed',on?'true':'false');
    b.innerHTML=html;
    var sp=document.createElement('span');sp.textContent=label;
    b.appendChild(sp);
    if(tip) b.title=tip;
    b.addEventListener('click',function(e){e.stopPropagation();fn();});
    row.appendChild(b);
    return b;
  }
  function cfgRow(host,cls){
    var r=document.createElement('div');
    r.className='cfg-chips'+(cls?(' '+cls):'');
    host.appendChild(r);return r;
  }
  /* a number with a slider, a live readout and a reset -- the shape
     every one of the motion settings takes */
  function cfgRange(host,label,val,lo,hi,step,fmt,tip,fn){
    var w=document.createElement('label');w.className='cfg-range';
    var t=document.createElement('span');t.className='cfg-rl';
    t.textContent=label;w.appendChild(t);
    var i=document.createElement('input');
    i.type='range';i.min=String(lo);i.max=String(hi);i.step=String(step);
    i.value=String(val);
    i.setAttribute('aria-label',label);
    if(tip) w.title=tip;
    w.appendChild(i);
    var out=document.createElement('span');
    out.className='cfg-rv';out.textContent=fmt(val);
    w.appendChild(out);
    i.addEventListener('input',function(){out.textContent=fmt(+i.value);});
    i.addEventListener('change',function(){fn(+i.value);});
    host.appendChild(w);
    return i;
  }
  function cfgSelect(host,label,opts,val,fn){
    var w=document.createElement('label');w.className='cfg-sel';
    var t=document.createElement('span');t.className='cfg-rl';
    t.textContent=label;w.appendChild(t);
    var s=document.createElement('select');
    s.className='fp-tiesel';
    s.setAttribute('aria-label',label);
    opts.forEach(function(o){
      var op=document.createElement('option');
      op.value=o[0];op.textContent=o[1];
      if(o[0]===val) op.selected=true;
      s.appendChild(op);
    });
    s.addEventListener('change',function(){fn(s.value);});
    w.appendChild(s);host.appendChild(w);
    return s;
  }
  /* a ribbon control, pressed from here. Hidden or folded makes no
     difference: the element is in the DOM either way. */
  function cfgPress(id){
    var b=$(id);
    if(b&&!b.disabled) b.click();
  }
  function cfgOn(id){
    var b=$(id);
    return !!b&&b.getAttribute('aria-pressed')==='true';
  }
  /* ---- the sections ---------------------------------------------- */
  function cfgSeq(host){
    /* Quick animate's controls live here rather than on the ribbon, so
       they do not compete for ribbon space. */
    cfgHead(host,'quick animate \u2014 click things in order');
    var st=document.createElement('div');st.className='cfg-seqwhat';
    var done=seqArm.hits.length;
    st.innerHTML='<b>next: '+(seqArm.n+1)+'</b>, click the next '
      +'thing to appear'+(done?(', '+done+' placed'):'');
    host.appendChild(st);
    cfgNote(host,'Shift-click puts one on the same click as the last; '
      +'hold 1\u20139 while clicking for a pause instead of a click.');
    var row=cfgRow(host);
    /* the ones with a letter, and one without that was picked from all of
       them */
    SEQ_FX.forEach(function(f){
      if(!f[2]&&seqType!==f[0]) return;
      cfgChip(row,fxIcon(f[0]),f[1]+(f[2]?' ('+f[2]+')':''),seqType===f[0],
        f[3]+(f[2]?' \u2014 press '+f[2]:'')
        +(f[0]==='none'?'. Clicking then TAKES an animation away.'
          :'. Every click from now gives this.'),
        function(){seqType=f[0];seqSync();});
    });
    var all=cfgChip(row,bic('grid'),'All effects\u2026',false,
      'Choose from every effect',function(){
        fxpOpen(all,false,{now:function(){return seqType;},
          pick:function(t){seqType=t;seqSync();}});});
    all.id='cfg-fx-quick';
    /* how much of a text box each click gives */
    cfgHead(host,'a text box arrives');
    var rowb=cfgRow(host);
    SEQ_BY.forEach(function(f){
      cfgChip(rowb,bic(f[3]==='text'?'text':(f[3]==='indent'?'indent'
        :(f[3]==='spacing'?'spacing':'star'))),f[1]+' ('+f[2]+')',
        seqBy===f[0],f[1]+' \u2014 press '+f[2]+'. Every text box '
        +'clicked from now arrives this way.',
        function(){seqBy=f[0];seqSync();});
    });
    var acts=cfgRow(host,'cfg-acts');
    var u=document.createElement('button');
    u.type='button';u.className='anim-mini';
    u.textContent=done?('Undo last ('+done+')'):'Undo last';
    u.disabled=!done;
    u.addEventListener('click',function(){seqUndoOne();});
    acts.appendChild(u);
    var d=document.createElement('button');
    d.type='button';d.className='anim-mini primary';
    d.textContent=done?('Finish ('+done+')'):'Finish';
    d.addEventListener('click',function(){seqEnd(true);});
    acts.appendChild(d);
    var c=document.createElement('button');
    c.type='button';c.className='anim-mini';
    c.textContent='Cancel (Esc)';
    c.addEventListener('click',function(){seqEnd(false);});
    acts.appendChild(c);
  }
  function cfgArrival(host,a){
    cfgHead(host,'how it arrives');
    cfgEffects(host,false);
    if(!a.anim){
      cfgNote(host,'It is on the slide from the start.');
      cfgLeaves(host);
      return;
    }
    var by=cdmIn(a);
    if(by) cfgNote(host,'Its move, '+mopName(by)+', brings it in.');
    cfgHead(host,'when it starts');
    var r2=cfgRow(host);
    [['#anim-onclick','On click','locate'],
     ['#anim-withprev','With previous','together'],
     ['#anim-afterprev','After previous','reload']].forEach(function(p){
      var b=$(p[0]);
      var dis=!b||b.disabled;
      var c=cfgChip(r2,(p[2]==='locate'?bic('locate')
        :(p[2]==='together'?bic('together'):bic('reload'))),
        p[1],cfgOn(p[0]),'',function(){cfgPress(p[0]);animCfgSync();});
      if(dis) c.disabled=true;
      /* explains why the button can be greyed */
      if(dis&&p[0]==='#anim-withprev')
        c.title='The first click has nothing before it';
    });
    if(cfgOn('#anim-afterprev')){
      var sec=animAfterSec(($('#anim-delay')||{}).value)||1;
      /* tenths of a second up to 10 s; longer waits use a whole-second
         slider */
      var fine=sec<=10;
      cfgRange(host,'Wait',sec,fine?0.1:1,fine?10:60,fine?0.1:1,
        function(v){return animAfterSay(v);},
        'Seconds after the animation before this one',function(v){
        var di=$('#anim-delay');
        if(di){di.value=v;di.dispatchEvent(new Event('change'));}
        animCfgSync();
      });
    }
    if(a.k==='text'){
      cfgHead(host,'text sequence');
      var r3=cfgRow(host);
      [['#anim-by-all','Whole box','text'],
       ['#anim-by-para','By bullet','indent'],
       ['#anim-by-sent','By sentence','spacing']].forEach(function(p){
        cfgChip(r3,(p[2]==='text'?bic('text')
          :(p[2]==='indent'?bic('indent'):bic('spacing'))),
          p[1],cfgOn(p[0]),'',function(){cfgPress(p[0]);animCfgSync();});
      });
      /* how the words of each step arrive */
      cfgHead(host,'words flow in');
      var rc=cfgRow(host);
      [['#anim-casc-none','All at once','text'],
       ['#anim-casc-word','Word by word','stagger'],
       ['#anim-casc-letter','Letter by letter','typewriter']]
        .forEach(function(p){
        cfgChip(rc,bic(p[2]),p[1],cfgOn(p[0]),'',
          function(){cfgPress(p[0]);animCfgSync();});
      });
      var cc=cascOf(a);
      if(cc){
        cfgRange(host,'Gap',cascGap(a),0.02,cc==='letter'?0.3:1,0.01,
          function(v){return (+v).toFixed(2)+' s';},
          'Seconds between one '+(cc==='word'?'word':'letter')
          +' and the next',function(v){
          var gi=$('#anim-gap');
          if(gi){gi.value=v;gi.dispatchEvent(new Event('change'));}
          animCfgSync();
        });
      } else if((fxDef(a.anim.type)||{}).js)
        cfgNote(host,fxCascSay(a.anim.type)+'.');
      cfgHead(host,'what each text step does');
      var r4=cfgRow(host);
      [['#anim-by-reveal','Reveal','appear'],
       ['#anim-by-hlin','Appear + highlight','star'],
       ['#anim-by-hl','Highlight only','laser']].forEach(function(p){
        cfgChip(r4,bic(p[2]),p[1],
          cfgOn(p[0]),'',function(){cfgPress(p[0]);animCfgSync();});
      });
      /* The highlight's two choices once it is on, plus its colour and
         size, with a sample showing all four. */
      if(a.anim&&a.anim.hl){
        cfgHead(host,'the lit bullet — a sample');
        cfgHlPreview(host,a);
        cfgHead(host,'the lit bullet');
        var r5=cfgRow(host);
        HL_FX.forEach(function(p){
          cfgChip(r5,bic('star'),p[1],(a.anim.hlfx||'')===p[0],'',
            function(){animSetHl('hlfx',p[0]);animCfgSync();});
        });
        if((a.anim.hlfx||'')!=='grow'){
          cfgHead(host,'its colour');
          cfgHlColour(host,a);
        }
        if((a.anim.hlfx||'')!=='colour'){
          var sz=(a.anim.hlsize>0)?a.anim.hlsize:104;
          cfgRange(host,'Bigger by',sz,100,150,1,
            function(v){return (v-100)+'%';},
            'How much larger the lit bullet grows',function(v){
              animSetHl('hlsize',v===104?'':v);animCfgSync();});
        }
        cfgHead(host,'the other bullets');
        var r6=cfgRow(host);
        HL_REST.forEach(function(p){
          cfgChip(r6,bic(p[0]==='blur'?'none':(p[0]==='plain'?'text':'eye')),
            p[1],(a.anim.hlrest||'')===p[0],'',
            function(){animSetHl('hlrest',p[0]);animCfgSync();});
        });
      }
    }
    /* a figure arrives in panels: common grids as chips, exact numbers as
       two sliders */
    if(a.k==='cell'||a.k==='image'){
      cfgHead(host,'how much arrives at a time');
      var rp=cfgRow(host);
      var g=(typeof panelsOf==='function')?panelsOf(a):null;
      var gk=g?(g.c+'x'+g.r):'1x1';
      [['1x1','Whole figure'],['2x1','2 across'],['3x1','3 across'],
       ['2x2','2 \u00d7 2'],['3x2','3 \u00d7 2']].forEach(function(p){
        cfgChip(rp,bic('grid'),p[1],gk===p[0],'',
          function(){animSetPanels(p[0]);animCfgSync();});
      });
      if(g){
        cfgRange(host,'Across',g.c,1,6,1,function(v){return String(v);},
          'Panels across',function(v){
            animSetPanels(Math.round(v)+'x'+g.r);animCfgSync();});
        cfgRange(host,'Down',g.r,1,6,1,function(v){return String(v);},
          'Panels down',function(v){
            animSetPanels(g.c+'x'+Math.round(v));animCfgSync();});
        cfgNote(host,'Each panel is a click, left to right, then down.');
      }
    }
    cfgLeaves(host);
  }
  /* The common effects, the one it has if that is another, and the way to
     all of them; then which way and how long. `out`: how it leaves. */
  var CFG_FX=['appear','fade','rise','zoom','slide','wipe','draw'];
  function cfgEffects(host,out){
    var row=cfgRow(host,'cfg-fx'),now=fxpNow(out),sel=fxpSel();
    var list=CFG_FX.concat(now&&now!=='none'&&CFG_FX.indexOf(now)<0
      ?[now]:[]);
    function give(t){if(out) animOutSet(t); else animSetType(t);}
    cfgChip(row,bic('none'),out?'Stays':'From start',now==='none',
      out?'On the slide to the end':'On the slide from the start',
      function(){give('none');});
    /* one that stays has the one word that sends it away */
    if(out&&now==='none'){
      cfgChip(row,bic('exit'),'Disappear',false,
        'Leaves on a click of its own',function(){give('fade');});
      return;
    }
    list.forEach(function(t){
      var f=fxDef(t);
      if(f&&(t===now||fxpCan(sel,t))) cfgChip(row,fxIcon(t),fxName(t,out),
        t===now,out?f.bye:f.say,function(){give(t);});
    });
    var all=cfgChip(row,bic('grid'),'All effects\u2026',false,
      'Every effect, played on the object as you point at it',
      function(){fxpOpen(all,out);});
    all.id=out?'cfg-fx-out':'cfg-fx-in';
    fxpHang(all);
    var l=fxpLead(out);
    if(!l||!(l.x.s>0)) return;
    if(l.same&&l.f.d) cfgSelect(host,'Direction',fxpDirs(l.x,out),l.x.d,
      function(v){fxpKey(out,'dir',v);});
    cfgRange(host,'Duration',l.x.s,0.1,Math.max(5,Math.ceil(l.x.s)),0.05,
      function(v){return (+v).toFixed(2).replace(/0$/,'')+' s';},
      'How long it takes',function(v){fxpKey(out,'dur',v);});
  }
  /* How it leaves, and when, for any selected object. The ribbon's
     Disappear has the same two, and so has the Layers pane. */
  function cfgLeaves(host){
    cfgHead(host,'how it leaves');
    cfgEffects(host,true);
    var w=fxpWhen(); if(!w.length) return;
    cfgHead(host,'when it leaves');
    var row=cfgRow(host);
    w.forEach(function(q){
      cfgChip(row,bic(q.ic),q.say,q.on,
        q.ic==='together'?'One click swaps them':q.ic==='reload'
          ?'By itself, after what comes before it':'Adds a click at the end',
        function(){if(!q.on){q.set();fxpDone();}});});
    if(w[1].on) cfgRange(host,'Wait',w[1].after,0.1,Math.max(10,w[1].after),
      0.1,animAfterSay,'Seconds after what comes before it',
      function(v){fxpWhen()[1].set(v);fxpDone();});
  }
  /* the click on which it is the point */
  function cfgFocus(host,a){
    /* "Focus, on a click" did not say it is a later click or that Run the
       code lives under it */
    cfgHead(host,'on a later click');
    var row=cfgRow(host);
    var f=animFocus(a),now=f?f.fx:'';
    cfgChip(row,bic('none'),'Nothing',!f,'No highlight',
      function(){focusSet('');animCfgSync();});
    FOCUS_FX.forEach(function(p){
      /* Run the code applies only to a runnable code box, as on the
         ribbon */
      if(p[0]==='run'&&!(typeof cbExe==='function'&&cbExe(a))) return;
      cfgChip(row,bic(p[0]==='spot'?'eye':(p[0]==='zoom'?'expand'
          :(p[0]==='run'?'play':'find'))),
        p[1],now===p[0],p[2],function(){focusSet(p[0]);animCfgSync();});
    });
    if(!f) return;
    cfgHead(host,'when');
    focusWhenRows(host);
  }
  function cfgMotion(host,a){
    cfgHead(host,'movement, while it is on the slide');
    var row=cfgRow(host,'cfg-mo');
    cfgChip(row,bic('none'),'Still',!a.motion,
      'Still, once it has arrived',function(){motionApply('');});
    MOTIONS.forEach(function(m){
      cfgChip(row,moIcon(m[0]),m[1],a.motion===m[0],m[4],function(){
        motionApply(m[0]);
        if(typeof motionPreview==='function') motionPreview(m[0]);
      });
    });
    if(!a.motion){
      cfgNote(host,'Pick one and its speed, size and timing appear here.');
      return;
    }
    var o=moOpt(a),b=moBase(a.motion);
    cfgNote(host,b[4]+'.');
    cfgRange(host,'Speed',o.sp,0.2,5,0.05,function(v){
      return String(+v.toFixed(2))+'\u00d7, '
        +(b[2]/v).toFixed(1)+'s a cycle';},
      'How fast one cycle runs. 1 is the movement\u2019s own pace',
      function(v){motionOpt('sp',v);});
    cfgRange(host,'How far',o.amp,0.1,5,0.05,function(v){
      return String(+v.toFixed(2))+'\u00d7';},
      'How far it moves each cycle. 1 is the movement\u2019s own size',
      function(v){motionOpt('amp',v);});
    cfgSelect(host,'Easing',MO_EASE,o.ease,function(v){
      motionOpt('ease',v);});
    cfgRange(host,'Delay',o.dl,0,20,0.25,function(v){
      return v?(v+'s'):'none';},
      'Seconds after it arrives before it moves',function(v){motionOpt('dl',v);});
    cfgRange(host,'Repeat',o.n,0,50,1,function(v){
      return v?(v+(v===1?' time':' times')):'for ever';},
      'Cycles before it stops; 0 keeps going',
      function(v){motionOpt('n',v);});
    var dr=cfgRow(host);
    cfgChip(dr,bic('rotr'),'This way',o.dir>0,'',
      function(){motionOpt('dir',1);});
    cfgChip(dr,bic('rotl'),'The other way',o.dir<0,
      'Run the cycle the other way',function(){motionOpt('dir',-1);});
    var acts=cfgRow(host,'cfg-acts');
    var pv=document.createElement('button');
    pv.type='button';pv.className='anim-mini';
    pv.textContent='Play it here';
    pv.title='Play the movement on the slide';
    pv.addEventListener('click',function(){
      if(typeof motionPreview==='function') motionPreview(a.motion);});
    acts.appendChild(pv);
    var off=document.createElement('button');
    off.type='button';off.className='anim-mini';
    off.textContent='Take it off';
    off.addEventListener('click',function(){motionApply('');});
    acts.appendChild(off);
  }
  function cfgLife(host){
    /* the whole slide, under its own heading, separate from the selected
       object's settings */
    cfgHead(host,'the whole slide').classList.add('cfg-slide');
    var row=cfgRow(host,'cfg-life');
    LIFE.forEach(function(p){
      cfgChip(row,lifeIcon(p[0]),p[1],false,p[2],function(){
        lifeApply(p[0]);});
    });
  }
  /* ---- Configure and Order tabs ----
     Configure is what the selected object does: how it arrives, moves and
     leaves. Order is the list of clicks, and Quick animate lives there
     because clicking things in turn sets the order. Opening the pane
     always lands on Order, though the buttons that mean Configure (the
     highlight's) switch to it. */
  var animTab='ord';
  function animTabGet(){
    return animTab;
  }
  function animTabSet(which){
    animTab=(which==='cfg')?'cfg':'ord';
    animTabApply();
  }
  /* shows one host, hides the other, and lights the tab that won. Both
     halves are BUILT either way -- each is a few dozen nodes and the
     order list already redraws on every commit -- so switching tabs is
     only ever a class flip, never a rebuild that could lose a caret or
     a drag. */
  function animTabApply(){
    var cfg=$('#animpane-cfg'),ord=$('#animpane-body');
    var tc=$('#animpane-tab-cfg'),to=$('#animpane-tab-ord');
    if(!cfg||!ord) return;
    var on=animTabGet();
    cfg.hidden=(on!=='cfg');
    ord.hidden=(on!=='ord');
    if(tc) tc.setAttribute('aria-selected',(on==='cfg').toString());
    if(to) to.setAttribute('aria-selected',(on==='ord').toString());
  }
  function animTabBoot(){
    var tc=$('#animpane-tab-cfg'),to=$('#animpane-tab-ord');
    if(tc) tc.addEventListener('click',function(e){
      e.stopPropagation();animTabSet('cfg');});
    if(to) to.addEventListener('click',function(e){
      e.stopPropagation();animTabSet('ord');});
    animTabApply();
  }
  /* the whole panel, rebuilt from the selection. Cheap enough to
     rebuild: it is a few dozen nodes and it is only ever open while
     somebody is looking at it. */
  function animCfgSync(){
    var host=$('#animpane-cfg'); if(!host) return;
    var pane=$('#animpane');
    if(pane&&pane.hidden){host.innerHTML='';return;}
    host.innerHTML='';
    /* Quick animate lives on Order. Say so here rather than leave an
       empty tab, since arming it switches the pane over. */
    if(typeof seqOn==='function'&&seqOn()){
      cfgNote(host,'Quick animate is running. Its controls are on the Order tab.');
      return;
    }
    var s=pres.slides[cur];
    var a=(typeof selAnnot==='number')?annotByIdx(s,selAnnot):null;
    if(!a){
      cfgNote(host,'Select something on the slide to give it an '
        +'entrance or a movement.');
      cfgLife(host);
      return;
    }
    var who=document.createElement('div');
    who.className='cfg-who';
    who.innerHTML=bic('objects')+' ';
    var nm=document.createElement('span');
    nm.textContent=(typeof itemLabel==='function')
      ?itemLabel(s,selAnnot):'this object';
    who.appendChild(nm);
    var n=selIdxs().length;
    if(n>1){
      var more=document.createElement('span');
      more.className='cfg-more';
      more.textContent='and '+(n-1)+' more';
      who.appendChild(more);
    }
    host.appendChild(who);
    /* where the object is in the order, under its name, so what is set
       here can be found on the list */
    var cs=annotClicks(a,slideBuildSteps(s),flipPlan(s));
    var wc=document.createElement('div');wc.className='cfg-clicks';
    if(!cs.length) wc.textContent='On no click yet. Choose how it arrives below.';
    else cs.forEach(function(c,k){
      if(k) wc.appendChild(document.createTextNode(', '));
      var b=document.createElement('b');b.textContent='Click '+c.n;
      wc.appendChild(b);
      wc.appendChild(document.createTextNode(' '+c.say));
    });
    host.appendChild(wc);
    cfgArrival(host,a);
    cfgFilm(host,a);
    cfgSteps(host,a);
    cfgFocus(host,a);
    cfgPath(host,a);
    cfgMotion(host,a);
    cfgLife(host);
  }
  function animCfgBoot(){
    /* the panel follows the selection: showFmt already calls
       animPaneSync on every one, and that is where this hangs (see
       48-animation.js) */
    animTabBoot();
    animCfgSync();
  }
