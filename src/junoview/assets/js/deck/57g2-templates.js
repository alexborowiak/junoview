/* 57g2-templates.js: a presentation, a poster or a board kept as a
   template, and what a new one starts as.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. A logbook's templates are in
   57h5-logbook-templates.js. */
  /* ---- Save as template ----
     File > Save as template keeps the file on screen (its page, colours,
     types, masters, layouts, header and footer, brand kit, and the slides
     picked as examples) in this browser, or in the project as a file of
     its own (templates/Name.junoview-template, a real file on disk beside
     the others). Templates are offered where a new file is made: the New
     presentation dialog, and under the question that names a new
     presentation, poster or board, as a picture of its first slide with
     Rename and Remove. A notebook's figure on an example slide travels
     with the template, as it does with a downloaded file (embedAssets). */
  var TPL_KEY='jv-templates',tplMine=[],tplGot=false,TPLKIND='junoview-template';
  function tplKindOf(p){
    if(isLogbook(p)) return 'logbook';
    if(isStarboard(p)) return 'starboard';
    var keep=pres,k='deck';
    pres=p;
    try{if(pageOf(p.slides&&p.slides[0]).poster) k='poster';}
    finally{pres=keep;}
    return k;
  }
  function tplOne(t){
    if(!t||typeof t!=='object'||!t.deck||typeof t.deck!=='object') return null;
    if(!/^[A-Za-z0-9_-]{1,40}$/.test(String(t.id||''))) return null;
    if(!Array.isArray(t.deck.slides)||!t.deck.slides.length) return null;
    if(!/^(deck|poster|starboard|logbook)$/.test(String(t.kind||''))) return null;
    return {id:String(t.id),label:kitStr(t.label,60)||'Template',own:1,
      when:kitStr(t.when,40),kind:t.kind,deck:t.deck};
  }
  function tplListNorm(v){
    var out=[],seen={};
    try{v=typeof v==='string'?JSON.parse(v):v;}catch(e){v=null;}
    (Array.isArray(v)?v:[]).forEach(function(x){
      var t=tplOne(x);
      if(t&&!seen[t.id]){seen[t.id]=1;out.push(t);}
    });
    return out;
  }
  function tplLoad(fn){
    if(tplGot){fn();return;}
    idbGet(TPL_KEY).then(function(v){
      tplMine=tplListNorm(v);tplGot=true;fn();
    },function(){tplGot=true;fn();});
  }
  function tplPlain(t){
    return {id:t.id,label:t.label,when:t.when,kind:t.kind,deck:t.deck};}
  function tplKeep(fn){
    idbPut(TPL_KEY,JSON.stringify(tplMine.map(tplPlain))).then(function(){
      if(fn) fn(true);
    },function(e){
      toast('This browser had no room for the template: '+((e&&e.message)||e),8000);
      if(fn) fn(false);
    });
  }
  /* a project's templates: files of the project */
  function tplIsFile(f){return /\.junoview-template$/i.test((f&&f.path)||'');}
  function tplProjList(bn,kind){
    var b=bn?projRec(bn):null,out=[];
    ((b&&b.files)||[]).forEach(function(f){
      if(!tplIsFile(f)||!f.text) return;
      var d=null;
      try{d=JSON.parse(f.text);}catch(e){}
      var t=(d&&d.kind===TPLKIND)?tplOne(d.template):null;
      if(!t||(kind&&t.kind!==kind)) return;
      t.fid=f.id;t.proj=bn;
      out.push(t);
    });
    return out;
  }
  function tplText(t){
    return JSON.stringify({kind:TPLKIND,v:1,template:tplPlain(t)});}
  function tplProjPut(bn,t){
    var txt=tplText(t);
    if(txt.length>PROJ_TEXT_MAX){
      toast('The template’s pictures are over 4 MB, so it is kept in this browser '
        +'instead of the project',9000);
      return false;
    }
    var id=t.fid||projNewId();
    projEdit(bn,function(r){
      var f=r.files.filter(function(x){return x.id===id;})[0];
      if(f){f.text=txt;f.size=txt.length;return;}
      r.files.push({id:id,path:projFreePath(r,projJoin('templates',
        (String(t.label).replace(/[\\\/:*?"<>|]+/g,' ').replace(/\s+/g,' ').trim()
          .slice(0,50)||'Template')+'.junoview-template')),
        type:'application/json',size:txt.length,text:txt});
    });
    projDirty(bn,id);
    if(typeof projPageDraw==='function'&&projPageKey) projPageDraw();
    return true;
  }
  /* what a new file of a kind can start as: yours, this project's first */
  function tplList(kind){
    var bn=kitProj();
    return (bn?tplProjList(bn,kind):[]).concat(tplMine.filter(function(t){
      return t.kind===kind;}));
  }
  function tplById(id){
    return ['deck','poster','starboard'].map(tplList).reduce(function(a,b){
      return a.concat(b);},[]).filter(function(t){return t.id===id;})[0]||null;
  }
  /* the deck a template of yours makes, its slides with names of their own */
  function tplDeck(t){
    var d=normPres(deep(t.deck));
    d.name='';
    d.slides.forEach(function(s){delete s.sid;delete s.lk;});
    return d;
  }
  /* the file on screen without what is its own alone, and with the slides
     `pick` names (every one when none is named); none picked is one empty
     slide, in the look */
  function tplOf(p,pick){
    var d=deep(normPres(p));
    ['name','group','col','live','cbDir','pzMark','ownName','cuts','folder',
      'talkMins'].forEach(function(k){delete d[k];});
    if(pick){
      var ix=0;
      d.slides=d.slides.filter(function(s){return pick.indexOf(ix++)>=0;});
    }
    d.slides.forEach(function(s){
      delete s.comments;delete s.sid;delete s.narr;delete s.lk;
      if(!pick||d.slides.length) delete s.cuts;});
    if(!d.slides.length){
      var keep=pres;pres=d;
      try{
        var s0=emptySlide(),first=(p.slides||[])[0];
        if(first&&first.mast) s0.mast=first.mast;
        if(isStarboard(d)) s0.annots=[];
        d.slides.push(s0);
      }finally{pres=keep;}
    }
    /* sections no slide is in any more, and the linked ones, go */
    if(d.sections){
      var used={};
      d.slides.forEach(function(s){if(s.sec) used[s.sec]=1;});
      Object.keys(d.sections).forEach(function(k){
        if(!used[k]) delete d.sections[k]; else delete d.sections[k].link;});
      if(!Object.keys(d.sections).length) delete d.sections;
    }
    try{embedAssets([d]);}catch(e){}
    return d;
  }
  /* where it is kept, asked when there is a project: radio rows */
  function tplWhere(host,at){
    var bn=kitProj();
    if(!bn) return;
    var box=document.createElement('div');box.className='tpl-where';
    [['mine','This browser'],['proj','The project “'+bn+'”']].forEach(function(p){
      var l=document.createElement('label');l.className='dh-every';
      var r=document.createElement('input');
      r.type='radio';r.name='tpl-where';r.value=p[0];r.checked=at.to===p[0];
      r.addEventListener('change',function(){if(r.checked) at.to=p[0];});
      l.appendChild(r);l.appendChild(document.createTextNode(' '+p[1]));
      box.appendChild(l);
    });
    var lab=document.createElement('div');lab.className='ask-lab';
    lab.textContent='Keep the template in';
    host.appendChild(lab);host.appendChild(box);
  }
  function tplStore(t,to,done){
    tplLoad(function(){
      var bn=kitProj(),had;
      if(to==='proj'&&bn){
        had=tplProjList(bn,t.kind).filter(function(x){return x.label===t.label;})[0];
        if(had) t.fid=had.fid;       /* one of that name is replaced */
        if(tplProjPut(bn,t)){done('proj');return;}
      }
      tplMine=tplMine.filter(function(x){
        return !(x.kind===t.kind&&x.label===t.label);});
      tplMine.push(t);
      tplKeep(function(ok){if(ok) done('mine');});
    });
  }
  var TPL_WORDS={deck:['New presentation','presentation'],
    poster:['New poster','poster'],starboard:['New starboard','starboard'],
    logbook:['New logbook','logbook']};
  function tplSave(){
    if(isLogbook()){lbTplSave();return;}
    if(isViewPres(pres)||presKind(pres)==='notes') return;
    flushTextEdits();
    var kind=tplKindOf(pres),board=kind==='starboard',on={},
      at={to:kitProj()?'proj':'mine'},n=(pres.slides||[]).length,w=TPL_WORDS[kind];
    for(var i=0;i<n;i++) on[i]=!slideIsAlt(i);
    askText({title:'Save as template',
      what:w[0]+' then offers the template'+(board?', with everything on the board.'
        :': the page, colours, styles, layouts and the slides you pick.'),
      label:'What the template is called',value:kitShort(pres.name),ok:'Save',
      more:function(h){
        if(!board&&n>1) tplPickGrid(h,on);
        tplWhere(h,at);
      }},function(v){
      var nm=kitStr(v,60);
      if(!nm) return;
      var pick=board?null:Object.keys(on).filter(function(k){
        return on[k];}).map(Number);
      var t={id:'u'+Date.now().toString(36)+Math.random().toString(36).slice(2,5),
        label:nm,own:1,kind:kind,when:new Date().toLocaleDateString(),
        deck:tplOf(pres,pick)};
      tplStore(t,at.to,function(where){
        toast('“'+nm+'” is offered by '+w[0]+' now'
          +(where==='proj'?', in this project':''),6000);});
    });
  }
  /* the slides, each a thumbnail that is pressed while it is an example */
  function tplPickGrid(host,on){
    var lab=document.createElement('div');lab.className='ask-lab tpl-pickh';
    lab.textContent='Example slides';
    var all=document.createElement('button');all.type='button';all.className='dbtn';
    function sync(){
      var any=$$('.tpl-pick',grid).some(function(b){return on[b.dataset.i];});
      all.innerHTML=bic(any?'minus':'tick')+' '+(any?'None of the slides'
        :'Every slide');
      $$('.tpl-pick',grid).forEach(function(b){
        b.setAttribute('aria-pressed',String(!!on[b.dataset.i]));});
    }
    var grid=document.createElement('div');grid.className='tpl-pickgrid';
    (pres.slides||[]).forEach(function(s,i){
      var b=document.createElement('button');
      b.type='button';b.className='tpl-pick';b.dataset.i=String(i);
      try{b.appendChild(miniOf(s));}catch(e){}
      var t=document.createElement('span');
      t.textContent=slideNo(i)+'  '+(slideTitle(s)||'');
      b.appendChild(t);
      b.addEventListener('click',function(e){
        e.stopPropagation();on[i]=!on[i];sync();});
      grid.appendChild(b);
    });
    all.addEventListener('click',function(e){
      e.stopPropagation();
      var any=Object.keys(on).some(function(k){return on[k];});
      for(var i=0;i<pres.slides.length;i++) on[i]=!any;
      sync();
    });
    lab.appendChild(all);
    host.appendChild(lab);host.appendChild(grid);
    sync();
    /* a last row cut by a sliver reads as cut off, not as more below:
       then the grid shows whole, and a real overflow keeps its scroll */
    requestAnimationFrame(function(){
      var f=grid.firstElementChild,over=grid.scrollHeight-grid.clientHeight;
      if(f&&over>0&&over<f.offsetHeight*0.5) grid.style.maxHeight='none';
    });
  }
  /* Rename and Remove, under a template of yours (a logbook's too) */
  function tplTools(t,redraw){
    var box=document.createElement('div');box.className='tpl-tools';
    box.setAttribute('data-own-enter','');   /* a name typed is not the verb */
    function btn(icon,label,title,fn){
      var b=document.createElement('button');b.type='button';
      b.className='dbtn lb-tplx';
      b.innerHTML=bic(icon)+' '+label;b.title=title;
      b.addEventListener('mousedown',function(e){e.preventDefault();});
      b.addEventListener('click',function(e){e.stopPropagation();fn(b);});
      box.appendChild(b);
      return b;
    }
    btn('pen','Rename','Another name for this template',function(){
      /* in place: the question that names the file is open over this */
      var f=document.createElement('input');
      f.className='aa-sel tpl-ren';f.value=t.label;f.setAttribute('aria-label',
        'The template’s name');
      box.textContent='';box.appendChild(f);
      f.focus();f.select();
      var gone=false;
      function end(keep){
        if(gone) return;
        gone=true;
        var nm=keep?kitStr(f.value,60):'';
        if(nm&&nm!==t.label){t.label=nm;tplWrite(t);}
        redraw();
      }
      /* (in the question that names a file, no key reaches this field's own
         listeners -- the question has the keys -- but Enter is a change) */
      f.setAttribute('data-own-esc','');
      f.addEventListener('jv-esc',function(){end(false);});
      f.addEventListener('change',function(){end(true);});
      f.addEventListener('keydown',function(e){
        e.stopPropagation();
        if(e.key==='Enter'){e.preventDefault();end(true);}
        else if(e.key==='Escape'){e.preventDefault();end(false);}
      });
      f.addEventListener('blur',function(){end(true);});
    });
    btn('minus','Remove',t.proj?'Take this template out of the project'
      :'Remove this template',function(b){
      if(b.dataset.sure!=='1'){
        b.dataset.sure='1';b.textContent='Remove it?';
        setTimeout(function(){
          if(b.isConnected){b.dataset.sure='';b.innerHTML=bic('minus')+' Remove';}
        },4000);
        return;
      }
      tplDrop(t);redraw();
    });
    return box;
  }
  function tplWrite(t){
    if(t.proj){tplProjPut(t.proj,t);return;}
    if(t.kind==='logbook'||!t.kind){lbTplKeep();return;}
    tplMine.forEach(function(x){if(x.id===t.id) x.label=t.label;});
    tplKeep();
  }
  function tplDrop(t){
    if(t.proj){
      projEdit(t.proj,function(r){
        r.files=r.files.filter(function(f){return f.id!==t.fid;});});
      return;
    }
    if(t.kind==='logbook'||!t.kind){
      lbTplMine=lbTplMine.filter(function(x){return x.id!==t.id;});
      lbTplKeep();
      return;
    }
    tplMine=tplMine.filter(function(x){return x.id!==t.id;});
    tplKeep();
  }

  /* ---- What a new one starts as --------------------------------------- */
  /* a template's first slide, drawn as its thumbnail is */
  function tplPic(d,w,h){
    var keep={p:pres,paint:paintSlide,h:miniHNow},m;
    try{
      pres=d;
      var pg=pageOf(d.slides[0]),k=Math.min(w/pg.aw,h/pg.ah);
      miniHNow=Math.round(pg.ah*k);
      m=miniDiagram(d.slides[0]);
      m.style.width=Math.round(pg.aw*k)+'px';
      m.style.height=Math.round(pg.ah*k)+'px';
    }catch(e){m=document.createElement('span');m.className='mini-diagram free';}
    finally{pres=keep.p;paintSlide=keep.paint;miniHNow=keep.h;}
    m.setAttribute('aria-hidden','true');
    var sh=document.createElement('span');sh.className='tpl-pic';
    sh.style.height=h+'px';
    sh.appendChild(m);
    return sh;
  }
  function tplBlank(kind){
    var d={name:'',slides:[emptySlide()]};
    if(kind==='poster'){
      d.slides[0].annots=[];d.page='a0p';d.scale=posterScale();
      d.tokens={c:{page:'#ffffff'}};}
    else if(kind==='starboard') d=sbDress({name:'',kind:'starboard',
      slides:[emptySlide()]});
    return d;
  }
  function tplBuilt(kind){
    return kind==='starboard'?[]:DECK_TEMPLATES.filter(function(t){
      return (kind==='poster')===!!t.page;});
  }
  /* What a new file of a kind is offered to start as, after Blank: [the
     ones that come with Junoview, yours]. A new presentation is offered a
     poster too, which is a presentation of one large page. */
  function tplOffers(kind){
    var also=kind==='deck'?'poster':'';
    return [tplBuilt(kind).concat(also?tplBuilt(also):[]),
      tplList(kind).concat(also?tplList(also):[])];
  }
  /* "7 slides", "1 page": what a card says beside its name */
  function tplCount(t,d,kind){
    /* a board is one endless page: nothing to count */
    if(kind==='starboard'||(t&&t.kind==='starboard')) return '';
    var n=d.slides.length,pg=kind==='poster'||(t&&(t.page||t.kind==='poster'));
    return n+(pg?' page':' slide')+(n===1?'':'s');
  }
  function tplMakes(t,kind){return t?tplBuild(t):tplBlank(kind);}
  /* The new file on screen, made from a template. It is a file nobody
     has changed yet (or one just made in a project): it becomes the
     template's, in the brand kit picked, and keeps its name. */
  function tplApply(t,kind,kit,keepIt){
    flushTextEdits();
    var d=tplMakes(t,kind),name=pres.name,src=source;
    if(kit){
      var keep=pres;pres=d;
      try{kitInto(kit,{});}finally{pres=keep;}
    }
    Object.keys(pres).forEach(function(k){if(k!=='name') delete pres[k];});
    Object.keys(d).forEach(function(k){if(k!=='name') pres[k]=d[k];});
    pres.name=name;
    /* (a presentation made a poster has no pane to fill) */
    cur=0;activePane=tplKindOf(pres)==='deck'?0:-1;selAnnot=null;selSet=[];
    deckZoom=0;
    histReset();
    source=src;
    if(typeof applyPage==='function') applyPage();
    if(typeof applyPageBg==='function') applyPageBg();
    refresh();
    if(typeof renderFilm==='function') renderFilm();
    if(keepIt) markDirty();
  }
  /* Under the question that names a new file: what it starts as, and in
     which brand kit. `was` is the template it was already made from.
     With `pick` ({kind}) nothing is made yet: the choice is kept on it
     (pick.t, pick.kit) for the file made once the question is answered,
     and pick.name(t) is the name a card puts in an untouched Name. */
  var tplWas='blank';
  function tplStrip(host,keepIt,pick){
    var kind=pick?pick.kind:tplKindOf(pres),now=pick?'blank':tplWas,
      inp=$('#ask-in'),auto=inp?inp.value:'';
    /* a project's own kit, which the file was made in */
    var pk=kitProj()?kitOfProject(kitProj()):null,
      kitNowId=pk&&(pick||(pres.kit&&pres.kit.id===pk.id))?pk.id:'';
    var lab=document.createElement('div');lab.className='ask-lab lb-tpl-lab';
    lab.textContent='Start as';
    var grid=document.createElement('div');grid.className='nt-grid tpl-grid';
    /* the question is as wide as the row of cards (deck.css .ask-cards) */
    var askDlg=host.closest?host.closest('.ask-dlg'):null;
    if(askDlg) askDlg.classList.add('ask-cards');
    grid.setAttribute('role','list');
    host.appendChild(lab);host.appendChild(grid);
    function kitOf(){
      var e=kitNowId?kitById(kitNowId):null;
      return e?e.kit:null;
    }
    function find(id){
      var o=tplOffers(kind);
      return id==='blank'?null:o[0].concat(o[1])
        .filter(function(t){return t.id===id;})[0]||null;}
    /* what a card makes, in the kit picked */
    function made(t){
      var d=tplMakes(t,kind),k=kitOf(),keep=pres;
      if(k){
        pres=d;
        try{kitInto(k,{});}finally{pres=keep;syncCustomTypes();}
      }
      return d;
    }
    function again(){
      if(pick){
        pick.t=find(now);pick.kit=kitOf();kitRow();
        if(inp){inp.focus();inp.select();}
        return;
      }
      tplApply(find(now),kind,kitOf(),keepIt);
      kitRow();
      if(inp){inp.focus();inp.select();}
    }
    function card(t){
      var d=made(t),b=document.createElement('button');
      b.type='button';b.className='nt-card tpl-card';b.setAttribute('role','listitem');
      b.dataset.tpl=t?t.id:'blank';
      b.setAttribute('aria-pressed',String(b.dataset.tpl===now));
      /* one of Junoview's own is prompts, which a thumbnail does not draw:
         its first four slides, as the New presentation dialog has them */
      b.appendChild(t&&!t.own?ntSheet(d):tplPic(d,160,94));
      var nm=document.createElement('span');nm.className='nt-name';
      nm.textContent=t?t.label:'Blank';
      /* how much it is, and in a line what it is for */
      var cn=document.createElement('span');cn.className='nt-n';
      cn.textContent=tplCount(t,d,kind);
      nm.appendChild(cn);
      b.appendChild(nm);
      var say=t?(t.blurb||('Saved '+(t.when||'')+(t.proj?' in this project':'')))
        :'Nothing on it';
      var bl=document.createElement('span');bl.className='nt-blurb';
      bl.textContent=say;
      b.appendChild(bl);
      b.title=say;
      b.addEventListener('mousedown',function(e){e.preventDefault();});
      b.addEventListener('click',function(e){
        e.stopPropagation();
        if(b.dataset.tpl===now) return;
        now=tplWas=b.dataset.tpl;
        $$('.tpl-card',grid).forEach(function(x){
          x.setAttribute('aria-pressed',String(x.dataset.tpl===now));});
        /* a name nobody has typed says what it is */
        if(inp&&inp.value===auto&&pick&&pick.name){
          auto=pick.name(t);inp.value=auto;}
        else if(inp&&inp.value===auto&&!kitProj()){
          auto=kindFreeName(t?(t.stem||t.label)
            :kind==='poster'?'poster':kind==='starboard'?'starboard'
            :'presentation',pick?'':pres.name);
          inp.value=auto;}
        again();
      });
      return b;
    }
    function draw(){
      var o=tplOffers(kind);
      grid.textContent='';
      /* Blank alone is no choice: no row of one card */
      lab.hidden=grid.hidden=!o[0].length&&!o[1].length;
      [null].concat(o[0]).forEach(function(t){grid.appendChild(card(t));});
      o[1].forEach(function(t){
        var w=document.createElement('span');w.className='lb-tplown';
        w.appendChild(card(t));
        w.appendChild(tplTools(t,draw));
        grid.appendChild(w);
      });
    }
    draw();
    /* (no room for the kits' row until the kits are read and there is
       one to offer: an empty row is still a gap in the question) */
    var kr=document.createElement('label');kr.className='tpl-kit';
    kr.hidden=true;
    function kitRow(){
      var all=kitAll(),own=find(now)?tplMakes(find(now),kind).kit:null;
      kr.textContent='';kr.hidden=!all.length;
      if(!all.length) return;
      kr.appendChild(document.createTextNode('Brand kit '));
      var s=document.createElement('select');s.className='aa-sel';s.id='tpl-kit';
      [['',own?'The template’s: '+own.name:'None']].concat(all.filter(function(e){
        return !own||e.kit.id!==own.id;}).map(function(e){
        return [e.kit.id,e.kit.name];})).forEach(function(o){
        var x=document.createElement('option');x.value=o[0];x.textContent=o[1];
        s.appendChild(x);});
      s.value=kitNowId;
      s.addEventListener('change',function(){kitNowId=s.value;draw();again();});
      kr.appendChild(s);
    }
    host.appendChild(kr);
    if(pick){pick.t=null;pick.kit=kitOf();}
    kitLoad(function(){if(kitNowId) draw();kitRow();if(pick) pick.kit=kitOf();});
    if(!tplGot) tplLoad(function(){if(grid.isConnected) draw();});
  }
  /* what the question that names a new file has under it, or nothing */
  function tplMore(){
    if(isViewPres(pres)||presKind(pres)==='notes'||isLogbook()
       ||(typeof isColPres==='function'&&isColPres(pres))) return null;
    return function(h){tplStrip(h,!deckFresh());};
  }
  /* a press on a project's kit or template file opens what it is */
  function projFileDoor(bn,key){
    if(String(key).indexOf('f:')!==0) return false;
    var f=projFile(bn,key.slice(2));
    if(kitIsFile(f)){
      var k=kitParse(f.text||'');
      if(!k) return false;
      kitOpen({id:k.id});
      return true;
    }
    if(!tplIsFile(f)) return false;
    var t=tplProjList(bn).filter(function(x){return x.fid===f.id;})[0];
    if(!t) return false;
    /* the question that names it is the one asked */
    projNewIn(bn,projParent(f.path)==='templates'?'':projParent(f.path),
      t.kind==='poster'?'deck':t.kind,t);
    return true;
  }
  function tplBoot(){
    /* test hook */
    window.SemDeckTemplates={of:function(p,pick){return tplOf(p||pres,pick);},
      load:function(){return new Promise(function(res){tplLoad(function(){
        res(tplMine.map(function(t){return tplPlain(t);}));});});}};
  }
