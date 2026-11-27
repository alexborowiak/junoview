/* 42c-brand-kits.js: the brand kits you have, and where each is kept.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. What a kit is: 42b-brand-kit.js; the screen that
   changes one: 42d-brand-kit-sheet.js. */
  /* ---- Where a kit is kept ----
     In this browser (IndexedDB), in a project as a file of the project's own
     (brand kits/Name.junoview-kit, a real file on disk beside the others),
     and inside every presentation using it. One kit has one id wherever it
     is: a change is written to every place that has it. */
  var KIT_KEY='jv-brand-kits',kitMine=[],kitGot=false;
  function kitListNorm(v){
    var out=[],seen={};
    try{v=typeof v==='string'?JSON.parse(v):v;}catch(e){v=null;}
    (Array.isArray(v)?v:[]).forEach(function(x){
      var k=kitNorm(x);
      if(k&&!seen[k.id]){seen[k.id]=1;out.push(k);}
    });
    return out;
  }
  function kitLoad(fn){
    if(kitGot){fn();return;}
    idbGet(KIT_KEY).then(function(v){
      kitMine=kitListNorm(v);kitGot=true;fn();
    },function(){kitGot=true;fn();});
  }
  function kitKeep(fn){
    idbPut(KIT_KEY,JSON.stringify(kitMine)).then(function(){if(fn) fn(true);},
      function(e){
        toast('This browser had no room for the brand kit: '
          +((e&&e.message)||e),8000);
        if(fn) fn(false);
      });
  }
  function kitProj(){
    var bn=projOn(),b=bn?projRec(bn):null;
    return (b&&!b.group)?bn:'';
  }
  function kitIsFile(f){return /\.junoview-kit$/i.test((f&&f.path)||'');}
  /* a project's kits: [{kit, fid}] */
  function kitProjList(bn){
    var b=bn?projRec(bn):null,out=[];
    ((b&&b.files)||[]).forEach(function(f){
      if(!kitIsFile(f)||!f.text) return;
      var k=kitParse(f.text);
      if(k) out.push({kit:k,fid:f.id});
    });
    return out;
  }
  function kitParse(txt){
    var d=null;
    try{d=JSON.parse(txt);}catch(e){}
    return (d&&d.kind===KITKIND)?kitNorm(d.kit):null;
  }
  var KITKIND='junoview-brand-kit';
  function kitText(kit){
    return JSON.stringify({kind:KITKIND,v:1,kit:kitNorm(kit)},null,1);}
  function kitFileName(kit){
    return (String(kit.name).replace(/[\\\/:*?"<>|]+/g,' ').replace(/\s+/g,' ')
      .trim().slice(0,50)||'Brand kit')+'.junoview-kit';
  }
  function kitProjPut(bn,kit){
    var txt=kitText(kit),had=kitProjList(bn).filter(function(x){
      return x.kit.id===kit.id;})[0],id=had?had.fid:projNewId();
    if(txt.length>PROJ_TEXT_MAX){
      toast('The kit’s pictures come to more than 4 MB, which is more than a '
        +'project keeps in one file. The kit stays in this browser',8000);
      return false;
    }
    projEdit(bn,function(r){
      var f=r.files.filter(function(x){return x.id===id;})[0];
      if(f){f.text=txt;f.size=txt.length;return;}
      r.files.push({id:id,path:projFreePath(r,projJoin('brand kits',
        kitFileName(kit))),type:'application/json',size:txt.length,text:txt});
    });
    projDirty(bn,id);
    if(typeof projPageDraw==='function'&&projPageKey) projPageDraw();
    return true;
  }
  function kitProjDrop(bn,id){
    var had=kitProjList(bn).filter(function(x){return x.kit.id===id;})[0];
    if(!had) return;
    projEdit(bn,function(r){
      r.files=r.files.filter(function(f){return f.id!==had.fid;});
      if(r.kit===id) delete r.kit;});
  }
  /* every kit there is, each once, its newest version: {kit, mine, proj,
     here} says where */
  function kitAll(){
    var by={},out=[];
    function add(kit,where){
      if(!kit) return;
      var e=by[kit.id];
      if(!e){e=by[kit.id]={kit:kit};out.push(e);}
      else if(kit.v>=e.kit.v) e.kit=kit;   /* what is kept over a copy */
      e[where]=1;
    }
    if(pres&&pres.kit) add(kitNorm(pres.kit),'here');
    kitMine.forEach(function(k){add(k,'mine');});
    var bn=kitProj();
    if(bn) kitProjList(bn).forEach(function(x){add(x.kit,'proj');});
    return out.sort(function(a,b){return a.kit.name.localeCompare(b.kit.name);});
  }
  function kitById(id){
    return kitAll().filter(function(e){return e.kit.id===id;})[0]||null;}
  /* write a kit to every place that keeps it; `to` {mine, proj} adds places */
  function kitStore(kit,to,fn){
    var e=kitById(kit.id)||{},bn=kitProj();
    to=to||{};
    var mine=to.mine!=null?to.mine:e.mine,proj=to.proj!=null?to.proj:e.proj;
    if(bn){
      if(proj){if(!kitProjPut(bn,kit)){proj=false;mine=true;}}
      else if(e.proj) kitProjDrop(bn,kit.id);
    }
    kitMine=kitMine.filter(function(k){return k.id!==kit.id;});
    if(mine||!proj) kitMine.push(kitNorm(kit));
    kitKeep(fn);
  }
  function kitDelete(id,fn){
    var bn=kitProj();
    if(bn) kitProjDrop(bn,id);
    kitMine=kitMine.filter(function(k){return k.id!==id;});
    kitKeep(fn);
  }
  /* the kit a project's new files start with */
  function kitOfProject(bn){
    var b=bn?projRec(bn):null;
    if(!b||!b.kit) return null;
    var x=kitProjList(bn).filter(function(y){return y.kit.id===b.kit;})[0];
    return x?x.kit:(kitMine.filter(function(k){return k.id===b.kit;})[0]||null);
  }
  function kitProjStart(bn,id){
    projEdit(bn,function(r){if(id) r.kit=id; else delete r.kit;});}
  /* a deck just made, in the project's kit; true when it has one */
  function kitStart(d,bn){
    var kit=kitOfProject(bn);
    if(!kit) return false;
    var keep=pres;pres=d;
    try{kitInto(kit,{});}finally{pres=keep;syncCustomTypes();}
    return true;
  }

  /* ---- A changed kit reaches what uses it ---- */
  function kitDeckOf(n){
    return (pres&&pres.name===n)?pres:(loadDraft(n)||savedByName(n)||null);}
  /* the open presentations with an older version of it */
  function kitUsers(kit){
    var names=openPresentationNames(),bn=kitProj(),out=[];
    if(pres&&names.indexOf(pres.name)<0) names.push(pres.name);
    if(bn) projTabs(bn).forEach(function(k){
      if(k.indexOf('d:')===0&&names.indexOf(k.slice(2))<0) names.push(k.slice(2));});
    names.forEach(function(n){
      var d=kitDeckOf(n);
      if(d&&d.kit&&d.kit.id===kit.id&&!kitSame(d.kit,kit)
         &&!(typeof winReadOnly==='function'&&winReadOnly(n))) out.push(n);});
    return out;
  }
  function kitShort(n){
    var bn=kitProj();
    return bn?binderShort(bn,{deck:n,own:1}):n;
  }
  function kitNames(list){
    var w=list.slice(0,4).map(function(n){return '“'+kitShort(n)+'”';});
    return w.join(', ')+(list.length>4?' and '+(list.length-4)+' more':'');
  }
  /* what is different between two versions of a kit, in words: the colours,
     fonts, styles and pictures by name */
  function kitChangesSay(a,b){
    var out=[];
    function by(list,key){
      var m={};
      (list||[]).forEach(function(x){m[x[key]]=x;});
      return m;
    }
    function each(x,y,name){
      var ks={};
      Object.keys(x).concat(Object.keys(y)).forEach(function(k){ks[k]=1;});
      Object.keys(ks).forEach(function(k){
        if(mgSame(x[k],y[k])) return;
        var w=name(k,y[k]||x[k]);
        if(w&&out.indexOf(w)<0) out.push(w);});
    }
    each(by(a.colours,'k'),by(b.colours,'k'),function(k,c){return c.name||c.c;});
    each(by(a.fonts,'r'),by(b.fonts,'r'),function(k){
      return k==='title'?'the headings font':k==='body'?'the words font'
        :'a font';});
    each(a.styles||{},b.styles||{},function(k,s){
      var r=KIT_STYLE_ROWS.filter(function(x){return x[0]===k;})[0];
      return s.label||(r?r[1]:k);});
    each(by(a.pics,'id'),by(b.pics,'id'),function(k,p){return p.name;});
    if((a.rad||0)!==(b.rad||0)) out.push('the corner radius');
    return out.length>6?out.slice(0,5).join(', ')+' and '+(out.length-5)+' more'
      :out.join(', ');
  }
  function kitAskUpdate(kit,done){
    var us=kitUsers(kit);
    if(!us.length){done(0);return;}
    var was=kitDeckOf(us[0]),ch=was&&was.kit?kitChangesSay(kitNorm(was.kit)||{},
      kit):'';
    askYes({title:'Update the open presentation'+(us.length===1?'':'s')
        +' using “'+kit.name+'”?',
      what:kitNames(us)+'. '+(ch?'Changed in the kit: '+ch+'. ':'')
        +'A colour or a style changed in a presentation since it was given the '
        +'kit stays as it is there.',
      ok:'Update '+(us.length===1?'the presentation':us.length
        +' presentations'),cancel:'Not now'},function(y){
      if(y!==true){done(0);return;}
      var n=0;
      us.forEach(function(nm){
        if(pres&&pres.name===nm){kitGive(kit,{});n++;}
        else if(kitGiveClosed(kit,nm)) n++;
      });
      renderPresTabs();
      done(n);
    });
  }
  /* a presentation opened with an older version of a kit that is here says
     so, once a visit */
  var kitTold={};
  function kitOpened(){
    var p=pres;
    if(!p||!p.kit) return;
    kitLoad(function(){
      if(pres!==p||!p.kit||kitTold[p.name]) return;
      var e=kitById(p.kit.id);
      if(!e||!e.kit||e.kit.v<=p.kit.v||kitSame(e.kit,p.kit)) return;
      kitTold[p.name]=1;
      toast('The brand kit “'+e.kit.name+'” has changed since this '
        +'presentation was given it. Design › Brand kit updates it here',9000);
    });
  }
  /* what the ribbon's button says of it */
  function kitBtnSync(){
    var b=$('#dsg-kit');
    if(!b) return;
    var k=pres&&pres.kit;
    b.title=(k?'This presentation uses the brand kit “'+k.name+'”. ':'')
      +'Named colours, fonts, text styles, logos and pictures under one '
      +'name, to give to any presentation and change in one place';
    b.setAttribute('aria-pressed',String(!!k));
  }

  /* ---- Out and in ---- */
  function kitExport(kit){
    var a=document.createElement('a');
    a.href=URL.createObjectURL(new Blob([kitText(kit)],{type:'application/json'}));
    a.download=kitFileName(kit)+'.json';
    a.click();
    setTimeout(function(){URL.revokeObjectURL(a.href);},2000);
    toast('Downloaded '+a.download,5000);
  }
  function kitTakeText(txt,fn){
    var k=kitParse(txt);
    if(!k){
      toast('That file is not a Junoview brand kit',6000);
      fn(null);return;
    }
    kitLoad(function(){
      var e=kitById(k.id);
      function put(){
        /* as it came, and newer than what is here, so what uses it is asked */
        if(e&&k.v<=e.kit.v&&!kitSame(e.kit,k)) k.v=e.kit.v+1;
        kitStore(k,{mine:true},function(ok){fn(ok?k:null);});
      }
      if(!e||(!e.mine&&!e.proj)||kitSame(e.kit,k)){put();return;}
      askYes({title:'“'+e.kit.name+'” is here already',
        what:'The file has another version of this brand kit.',
        ok:'Replace the kit here',alt:'Keep both',cancel:'Cancel'},function(y){
        if(y===true) put();
        else if(y==='alt'){
          k.id=kitNewId();k.name=kitStr(k.name+' 2',60);
          kitStore(k,{mine:true},function(ok){fn(ok?k:null);});
        } else fn(null);
      });
    });
  }
  function kitImport(fn){
    var inp=document.createElement('input');
    inp.type='file';inp.accept='.json,.junoview-kit,application/json';
    inp.id='kit-file';
    inp.addEventListener('change',function(){
      var f=inp.files&&inp.files[0];
      if(!f) return;
      f.text().then(function(t){kitTakeText(t,fn);},function(){
        toast('That file could not be read',6000);});
    });
    inp.click();
  }

  /* ---- Its pictures, on a slide ---- */
  function kitPlace(p){
    var im=new Image();
    function put(ar){placeImage(p.src,ar,{kp:p.id,name:p.name});}
    im.onload=function(){put((im.naturalHeight||3)/(im.naturalWidth||4));};
    im.onerror=function(){put(0);};
    im.src=p.src;
  }
  function kitPics(){
    return ((pres&&pres.kit&&pres.kit.pics)||[]);}
  /* Insert > Image > From the brand kit: its pictures, a press places one */
  function kitPicsOpen(btn){
    var old=$('#kit-pics'); if(old) old.remove();
    var m=document.createElement('div');
    m.id='kit-pics';m.className='sh-menu canvas-menu kit-pics';
    menuHead(m,pres.kit?pres.kit.name:'brand kit');
    var g=document.createElement('div');g.className='kit-picgrid';
    kitPics().forEach(function(p){
      var b=document.createElement('button');
      b.type='button';b.className='kit-pic';b.title='Put “'+p.name+'” on this slide';
      var im=document.createElement('img');im.src=p.src;im.alt='';
      b.appendChild(im);
      var n=document.createElement('span');n.textContent=p.name;
      b.appendChild(n);
      b.addEventListener('click',function(e){
        e.stopPropagation();overlayHide(m);kitPlace(p);});
      g.appendChild(b);
    });
    m.appendChild(g);
    (deckEl||document.body).appendChild(m);
    m.hidden=true;
    setTimeout(function(){
      overlayShow(btn||null,m);
      if(btn&&btn.offsetWidth) floatMenu(btn,m);
      else {
        m.style.position='fixed';m.style.zIndex='240';
        m.style.left=Math.max(8,(innerWidth-m.offsetWidth)/2)+'px';
        m.style.top=Math.round(innerHeight*0.18)+'px';
      }
    },0);
    new MutationObserver(function(){
      if(m.hidden&&m.parentNode) m.remove();
    }).observe(m,{attributes:true,attributeFilter:['hidden']});
  }
