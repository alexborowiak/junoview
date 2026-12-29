/* 48t2-slider-pick.js: which values of some code have a slider on the slide.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- An animated drawing's ----
     In its pane, under its settings: a tick for each setting that can be a
     slider on the slide. How many there are. */
  function sldTicks(host,a){
    var on=(Array.isArray(a.sliders)?a.sliders:[]).map(function(x){
        return x&&x.n;}),
      ks=knobsOf(sldSrc(a),sldLang(a)).filter(function(k){
        return k.kind!=='words'&&k.kind!=='color';}),
      key=JSON.stringify(ks.map(function(k){return [k.name,k.label];})),
      W=host._sld;
    if(!W||W.key!==key){
      host.textContent='';
      W=host._sld={key:key,rows:ks.map(function(k){
        return knobRow(host,{name:k.name,kind:'tick',label:k.label,value:false},
          function(v){sldTick(k.name,v);});})};
    }
    ks.forEach(function(k,i){W.rows[i](on.indexOf(k.name)>=0);});
    return ks.length;
  }
  function sldTick(name,v){
    var t=fpnSel(),list;
    if(!t) return;
    histSettle();
    list=(Array.isArray(t.a.sliders)?t.a.sliders:[]).filter(function(x){
      return x&&x.n!==name;});
    if(v) list.push({n:name});
    if(list.length) t.a.sliders=list; else delete t.a.sliders;
    fpnKept(t);
  }

  /* ---- A code box's ----
     Code > Sliders: every plain value in the code, with a tick, where it
     goes from and to (or the words to pick from), and what it is called on
     the slide. The code is left as it was typed. */
  function sldAsk(a){
    if(!a||!cbRunnable(a)) return;
    flushTextEdits();
    var lang=sldLang(a),ks=knobsMay(sldSrc(a),lang),was={},rows=[];
    if(!ks.length){
      askTell({title:'Sliders',what:'This code has no value for a slider. Add '
        +'a line such as '+(lang==='r'?'freq <- 2':'freq = 2')
        +', then press Sliders again.'});
      return;
    }
    (Array.isArray(a.sliders)?a.sliders:[]).forEach(function(x){
      if(x&&typeof x==='object') was[x.n]=x;});
    askText({yes:true,title:'Sliders',ok:'OK',
      what:'Values ticked here can be changed on the slide, also while '
        +'presenting',
      more:function(h){
        var g=mmdEl('div','sld-ask'),num=ks.some(function(k){
          return k.kind==='number';});
        ['Value',num?'From':'',num?'To':'','Name on the slide']
          .forEach(function(t){g.appendChild(mmdEl('span','sld-h',t));});
        rows=ks.map(function(k){
          return sldAskRow(g,k,was[k.name],
            ks.length===1&&!Object.keys(was).length);});
        h.appendChild(g);
        /* the question is as wide as its rows (deck.css .ask-fit) */
        var dlg=$('#ask-dlg');
        if(dlg) dlg.classList.add('ask-fit');
      },
      check:function(){
        return rows.map(function(r){return r.says();})
          .filter(Boolean)[0]||'';}
    },function(v){
      if(v===null||!cbPlaced(a)) return;
      var list=rows.map(function(r){return r.read();}).filter(Boolean);
      histSettle();
      if(list.length) a.sliders=list; else delete a.sliders;
      markDirty();
      refresh();
      cbTabSync(a);
    });
  }
  /* One value's row. says(): what is wrong with it, and read(): what of it is
     kept, null when it is not ticked. Only what the code does not say. */
  function sldAskRow(g,k,x,on){
    var o=sldKnob(k,x||{}),own=sldKnob(k,{}),first=mmdEl('label','sld-v'),
      tick=mmdEl('input'),lo,hi,opts,name;
    tick.type='checkbox';tick.checked=!!x||on;
    first.appendChild(tick);
    first.appendChild(mmdEl('code','',k.name));
    g.appendChild(first);
    function field(type,v,says,on){
      var f=mmdEl('input','kn-text');
      f.type=type;f.value=v;
      if(type==='number') f.step='any';
      f.setAttribute('aria-label',k.name+', '+says);
      f.setAttribute('data-ok','');
      f.addEventListener('input',function(){tick.checked=true;});
      (on||g).appendChild(f);
      return f;
    }
    function n(v){return String(+(+v).toPrecision(12));}
    if(k.kind==='number'){
      lo=field('number',n(o.lo),'from');hi=field('number',n(o.hi),'to');
    } else if(k.kind==='choice'){
      opts=mmdEl('label','sld-wide sld-on','Choices');
      g.appendChild(opts);
      opts=field('text',o.opts.join(', '),'choices, with commas between',opts);
    } else g.appendChild(mmdEl('span','sld-wide sld-on','On or off'));
    name=field('text',o.label,'name on the slide');
    function list(){
      return opts.value.split(',').map(function(t){return t.trim();})
        .filter(function(t,i,all){return t&&all.indexOf(t)===i;});}
    return {says:function(){
      if(!tick.checked) return '';
      if(lo&&(lo.value===''||hi.value===''||+lo.value===+hi.value))
        return 'Type where '+k.name+' goes from and to';
      return opts&&list().length<2
        ?'Type two or more choices for '+k.name+', with commas between':'';
    },read:function(){
      if(!tick.checked) return null;
      var r={n:k.name},t=name.value.trim(),l;
      if(lo&&(k.guess||+lo.value!==own.lo||+hi.value!==own.hi)){
        r.lo=Math.min(+lo.value,+hi.value);r.hi=Math.max(+lo.value,+hi.value);
        if(x&&+x.step>0&&r.lo===x.lo&&r.hi===x.hi) r.step=+x.step;
      }
      if(opts){
        l=list();
        if(k.guess||l.join('\n')!==own.opts.join('\n')) r.opts=l;
      }
      if(t&&t!==own.label) r.label=t;
      return r;
    }};
  }
