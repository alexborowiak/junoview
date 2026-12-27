  /* ================================================================
     23b-ref-library.js: references across Junoview

     Part of the deck editor's single IIFE (see 00-page.js); it does not
     parse on its own. Its only load-time code is rlBoot(), called from the
     boot sequence.

     A reference is kept in one of three places, and a key is looked up in
     this order (bibAll, 57w-projects.js): the file's own (pres.bib, local,
     no project needed), then its project's .bib files, then the global
     references, which every file of Junoview cites from. Last come the
     file's carried copies (below).

     The global references are one BibTeX text in this browser's IndexedDB
     (the 'handles' store, key RL_KEY, not scoped, so every notebook folder
     and every project shares it), with a copy in memory that every citation
     is drawn from. It is not in localStorage, whose ~5 MB is shared with
     everything else kept there and which a growing library would crowd out.
     Another window of this browser is told of each change ('refs',
     57x-windows.js) and takes it at once.

     A file carries what it cites: the global references a file cites and
     does not hold itself are copied into it as `bibg` at each draft write
     (rlCarry), so a file sent to someone else, or opened on another
     computer, still reads "[1] Smith 2020" from its carried copy. Here the
     global reference always wins over the copy, so an edit to it reaches
     every file that cites it.

     The References tab (app.js, REFERENCES) is a page where Home is, as the
     Servers page is: All, Global, By project and By file. This file draws
     it (rlPageDraw); app.js shows and hides it. */

  /* ---- The global references ---- */
  var RL_KEY='jv-refs:global';
  var rlText='',rlLoaded=false,rlMemo=null,rlWaiting=[];
  function rlEntries(){
    if(!rlMemo||rlMemo.text!==rlText){
      var got=bibParse(rlText);
      rlMemo={text:rlText,all:got.entries,
        n:Object.keys(got.entries).length,bad:got.bad};
    }
    return rlMemo.all;
  }
  function rlCount(){rlEntries();return rlMemo.n;}
  /* a change asked for before the store has answered waits for it: made
     on an empty library it would have written over the kept one */
  function rlWhenLoaded(fn){
    if(rlLoaded){fn();return;}
    rlWaiting.push(fn);
  }
  function rlWrite(text){
    rlText=String(text||'');rlMemo=null;
    idbPut(RL_KEY,rlText).catch(function(e){
      rlSay('Could not save the global references: '
        +((e&&e.message)||e),8000);
    });
    if(typeof winPost==='function') winPost({t:'refs',text:rlText});
    rlChanged();
  }
  /* another window of this browser changed them */
  function rlIn(text){
    if(typeof text!=='string'||text===rlText) return;
    rlText=text;rlMemo=null;rlLoaded=true;
    rlChanged();
  }
  /* one reference put in (in its place when the key is there), or taken
     out; several at once in one write */
  function rlTextPut(text,key,ent){
    var sp=projBibSpans(text).filter(function(s){return s.key===key;})[0];
    var one=projBibEntryText(key,ent);
    return sp?text.slice(0,sp.a)+one+text.slice(sp.b)
      :text.replace(/\s*$/,'')+(text.trim()?'\n\n':'')+one+'\n';
  }
  function rlTextDrop(text,key){
    var sp=projBibSpans(text).filter(function(s){return s.key===key;})[0];
    if(!sp) return text;
    return (text.slice(0,sp.a)+text.slice(sp.b)).replace(/\n{3,}/g,'\n\n');
  }
  function rlPutAll(pairs){
    rlWhenLoaded(function(){
      var t=rlText;
      pairs.forEach(function(p){t=rlTextPut(t,p[0],p[1]);});
      if(t!==rlText) rlWrite(t);
    });
  }
  function rlPut(key,ent){rlPutAll([[key,ent]]);}
  function rlDrop(key){
    rlWhenLoaded(function(){
      var t=rlTextDrop(rlText,key);
      if(t!==rlText) rlWrite(t);
    });
  }
  /* everything that shows a reference, drawn again */
  var rlRedrawT=null;
  function rlChanged(){
    if(typeof citePaneSync==='function') citePaneSync();
    if(rlPageOn()) rlPageDraw();
    clearTimeout(rlRedrawT);
    rlRedrawT=setTimeout(function(){
      if(!pres||deckEl.hidden) return;
      /* not while words are being typed: a redraw shuts the text box */
      var ae=document.activeElement;
      if(ae&&ae.isContentEditable) return;
      if(!citeUsed().length) return;
      renderSlide();
    },60);
  }
  /* what is said, where it can be seen: the editor's toast while the
     editor is up, the page's own otherwise */
  function rlSay(msg,ms){
    if(deckEl.hidden&&APP&&typeof APP.docToast==='function'){
      APP.docToast(msg,null,null,ms||4500);return;}
    toast(msg,ms);
  }

  /* ---- A file carries what it cites (from writeDraftNow) ---- */
  function rlCarry(){
    if(!pres||!rlLoaded) return;
    var g=rlEntries(),old=(pres.bibg&&typeof pres.bibg==='object')?pres.bibg:null;
    if(!rlMemo.n&&!old) return;
    var own=(pres.bib&&typeof pres.bib==='object')?pres.bib:{};
    var proj=(typeof projMine==='function'&&projMine())
      ?projBibEntries().all:{};
    var out={},n=0;
    citeUsed().forEach(function(k){
      if(own[k]||proj[k]) return;
      /* the global one, else the copy this file came with (it may be the
         only one there is on this computer) */
      var e=g[k]||(old&&old[k]);
      if(e){out[k]=e;n++;}
    });
    if(n) pres.bibg=out; else delete pres.bibg;
  }
  /* where a key the file on screen cites is found: 'own', 'project',
     'global', 'carried' or '' */
  function bibSrcKind(key){
    if(pres&&pres.bib&&pres.bib[key]) return 'own';
    if(typeof projMine==='function'&&projMine()&&projBibEntries().all[key])
      return 'project';
    if(rlEntries()[key]) return 'global';
    if(pres&&pres.bibg&&pres.bibg[key]) return 'carried';
    return '';
  }

  /* ---- What each file and project holds ---- */
  /* a .bib's entries, read once per text */
  var rlBibMemo={},rlBibMemoN=0;
  function rlBibOf(text){
    text=String(text||'');
    var m=rlBibMemo[text];
    if(m) return m;
    if(++rlBibMemoN>60){rlBibMemo={};rlBibMemoN=1;}
    return (rlBibMemo[text]=bibParse(text).entries);
  }
  /* a file's own references and its carried copies, read without opening
     it: the file on screen from itself, a draft parsed once per write (a
     draft is a string every write replaces), a saved one as it is */
  var rlDeckMemo={};
  function rlDeckBib(nm){
    function of(d){
      return {own:(d&&d.bib&&typeof d.bib==='object')?d.bib:{},
        carried:(d&&d.bibg&&typeof d.bibg==='object')?d.bibg:{}};
    }
    if(pres&&pres.name===nm) return of(pres);
    var raw=draftGet(nm);
    if(!raw){delete rlDeckMemo[nm];return of(savedRawByName(nm));}
    var m=rlDeckMemo[nm];
    if(m&&m.raw===raw) return m.v;
    var d=null;
    try{d=JSON.parse(raw);}catch(e){d=null;}
    rlDeckMemo[nm]={raw:raw,v:of(d)};
    return rlDeckMemo[nm].v;
  }
  /* every file and every project this browser knows: the files with
     their projects, the projects with their .bib files */
  function rlScan(){
    var seen={},files=[],projs=[],inProj={};
    savedNameList().concat(draftNames()).forEach(function(nm){
      if(!nm||seen[nm]) return;
      seen[nm]=1;
      var f=presFacts(nm);
      if(!f) return;
      if(f.kind==='binder'){projs.push(nm);return;}
      if(f.kind==='view'||f.kind==='collection') return;
      files.push({name:nm,kind:presKind(f)||''});
    });
    var pinfo=projs.map(function(bn){
      var b=null;
      try{b=projRec(bn);}catch(e){b=null;}
      b=b||{members:[],files:[]};
      (b.members||[]).forEach(function(m){
        if(!m||!m.deck) return;
        var l=inProj[m.deck]||(inProj[m.deck]=[]);
        if(l.indexOf(bn)<0) l.push(bn);
      });
      var bibs=(b.files||[]).filter(function(x){
        return projKindOf(x)==='bib';}).map(function(x){
        return {id:x.id,path:x.path,from:!!x.from,ents:rlBibOf(x.text)};});
      return {bn:bn,bibs:bibs,members:(b.members||[]).map(function(m){
        return m&&m.deck;}).filter(Boolean)};
    });
    files.forEach(function(f){f.projs=inProj[f.name]||[];});
    function cmp(a,b){return a.toLowerCase()<b.toLowerCase()?-1:1;}
    files.sort(function(a,b){return cmp(a.name,b.name);});
    pinfo.sort(function(a,b){return cmp(a.bn,b.bn);});
    return {files:files,projs:pinfo};
  }
  /* one entry, fields in a fixed order, to tell two versions apart */
  function rlSig(ent){
    var e=ent||{};
    return Object.keys(e).sort().map(function(k){
      return k+'='+String(e[k]==null?'':e[k]).replace(/\s+/g,' ').trim();
    }).join('\u0001');
  }
  /* Everything, one row per reference (per version of it, when two places
     hold the same key with different words), and where each is kept. A
     file's carried copy is listed only where Global no longer has the key;
     otherwise it is a copy of a row already there. */
  function rlAllRows(sc){
    var by={},g=rlEntries();
    function add(key,ent,place){
      var sig=rlSig(ent),vs=by[key]||(by[key]=[]);
      var v=vs.filter(function(x){return x.sig===sig;})[0];
      if(!v){v={key:key,ent:ent,sig:sig,places:[]};vs.push(v);}
      v.places.push(place);
    }
    Object.keys(g).forEach(function(k){add(k,g[k],{k:'global'});});
    sc.projs.forEach(function(p){
      p.bibs.forEach(function(b){
        Object.keys(b.ents).forEach(function(k){
          add(k,b.ents[k],{k:'proj',bn:p.bn,id:b.id,path:b.path});});
      });
    });
    sc.files.forEach(function(f){
      var bb=rlDeckBib(f.name);
      Object.keys(bb.own).forEach(function(k){
        add(k,bb.own[k],{k:'file',nm:f.name});});
      Object.keys(bb.carried).forEach(function(k){
        if(!g[k]) add(k,bb.carried[k],{k:'carried',nm:f.name});});
    });
    var out=[];
    Object.keys(by).sort(function(a,b){
      return a.toLowerCase()<b.toLowerCase()?-1:1;}).forEach(function(k){
      by[k].forEach(function(v){out.push(v);});});
    return out;
  }

  /* ---- Putting a reference in a project --------------------------------- */
  /* the .bib of project `bn` a key goes into: the one that has it, else
     the first not kept in step with a file on your computer, else the
     first; null when the project has none */
  function rlProjBibs(bn){
    var b=projRec(bn);
    return b?(b.files||[]).filter(function(f){return projKindOf(f)==='bib';}):[];
  }
  function rlProjBibFor(bn,key){
    var bibs=rlProjBibs(bn);
    return bibs.filter(function(f){return !!rlBibOf(f.text)[key];})[0]
      ||bibs.filter(function(f){return !f.from;})[0]||bibs[0]||null;
  }
  /* a project with no .bib gets references.bib, at its top */
  function rlProjMakeBib(bn,name){
    var b=projRec(bn);
    if(!b) return null;
    var id=projNewId(),path=projFreePath(b,name||'references.bib');
    projEdit(bn,function(r){
      r.files.push({id:id,path:path,type:PROJ_TYPES.bib,
        size:PROJ_BIB_START.length,text:PROJ_BIB_START});});
    projDirty(bn,id);
    return projFile(bn,id);
  }
  /* references into project `bn`: each into the .bib that has its key,
     the rest into one (`fid`, else rlProjBibFor's) -- each file written
     once. Returns the file the new ones went into, or null. */
  function rlProjPutAll(bn,pairs,fid){
    if(!bn||!pairs.length) return null;
    var into=(fid&&projFile(bn,fid))||rlProjBibFor(bn,pairs[0][0])
      ||rlProjMakeBib(bn);
    if(!into) return null;
    var bibs=rlProjBibs(bn),texts={};
    bibs.forEach(function(f){texts[f.id]=f.text||'';});
    if(!(into.id in texts)) texts[into.id]=into.text||'';
    pairs.forEach(function(p){
      var at=bibs.filter(function(f){return !!rlBibOf(texts[f.id])[p[0]];})[0];
      var id=(!fid&&at)?at.id:into.id;
      texts[id]=rlTextPut(texts[id],p[0],p[1]);
    });
    Object.keys(texts).forEach(function(id){
      var f=projFile(bn,id);
      if(f&&(f.text||'')!==texts[id]) projBibWrote(bn,f,texts[id]);
    });
    return into;
  }
  function rlProjDrop(bn,key,fid){
    var f=fid?projFile(bn,fid):rlProjBibFor(bn,key);
    if(!f) return false;
    var t=rlTextDrop(f.text||'',key);
    if(t===(f.text||'')) return false;
    projBibWrote(bn,f,t);
    return true;
  }

  /* ---- Putting a reference in a file (its own, "local") ------------------ */
  /* op: {set:{key:entry}, del:[key]} -- data, so another window editing the
     file can be asked to make the change itself (WIN_OPS.bib) */
  function rlApplyOp(d,op){
    if(!d||!op) return false;
    var hit=false;
    d.bib=(d.bib&&typeof d.bib==='object')?d.bib:{};
    Object.keys(op.set||{}).forEach(function(k){
      d.bib[k]=op.set[k];hit=true;
      /* its own now: the carried copy goes */
      if(d.bibg&&d.bibg[k]) delete d.bibg[k];
    });
    (op.del||[]).forEach(function(k){
      if(d.bib[k]){delete d.bib[k];hit=true;}
      if(op.carried&&d.bibg&&d.bibg[k]){delete d.bibg[k];hit=true;}
    });
    if(!Object.keys(d.bib).length) delete d.bib;
    if(d.bibg&&!Object.keys(d.bibg).length) delete d.bibg;
    return hit;
  }
  function rlFileOp(nm,op){
    if(pres&&pres.name===nm){
      if(typeof winReadOnly==='function'&&winReadOnly(nm)){
        rlSay('“'+nm+'” is being edited in another window — change it there',
          6000);
        return false;
      }
      if(!rlApplyOp(pres,op)) return false;
      markDirty();
      if(!deckEl.hidden) renderSlide();
      return true;
    }
    var held=(typeof winHolderOf==='function')&&winHolderOf(nm);
    function here(){
      var hit=closedDeckEdit(nm,function(d){return rlApplyOp(d,op);});
      delete rlDeckMemo[nm];
      if(hit&&typeof folderOweDeck==='function') folderOweDeck(nm);
      return hit;
    }
    if(held&&typeof winOpSend==='function'){
      winOpSend(nm,'bib',op,function(){here();rlPageDraw();});
      return true;
    }
    return here();
  }

  /* ---- The references page ---- */
  var RL_STATE_KEY='junoview:refs-view';
  var rlv={view:'all',proj:'',file:'',q:'',lq:'',add:''};
  function rlStateLoad(){
    try{
      var s=JSON.parse(sessionStorage.getItem(RL_STATE_KEY)||'null');
      if(s&&typeof s==='object'){
        if(['all','global','proj','file'].indexOf(s.view)>=0) rlv.view=s.view;
        if(typeof s.proj==='string') rlv.proj=s.proj;
        if(typeof s.file==='string') rlv.file=s.file;
      }
    }catch(e){}
  }
  function rlStateKeep(){
    try{sessionStorage.setItem(RL_STATE_KEY,JSON.stringify({view:rlv.view,
      proj:rlv.proj,file:rlv.file}));}catch(e){}
  }
  function rlPageOn(){
    var p=document.getElementById('refs-page');
    return !!(p&&!p.hidden&&APP&&typeof APP.refsOn==='function'&&APP.refsOn());
  }
  /* shown by app.js: o.view, o.proj, o.file pick what it opens on */
  function rlPageShow(o){
    rlStateLoad();
    o=o||{};
    if(o.view&&['all','global','proj','file'].indexOf(o.view)>=0) rlv.view=o.view;
    if(typeof o.proj==='string') rlv.proj=o.proj;
    if(typeof o.file==='string') rlv.file=o.file;
    rlv.add='';
    rlStateKeep();
    rlPageDraw();
  }
  function rlEl(tag,cls,words){
    var e=document.createElement(tag);
    if(cls) e.className=cls;
    if(words!=null) e.textContent=words;
    return e;
  }
  /* a button: words plus an icon, always */
  function rlBtn(icon,label,title,fn,cls){
    var b=document.createElement('button');
    b.type='button';b.className='dbtn rf-b'+(cls?' '+cls:'');
    if(icon&&bic(icon)) b.innerHTML=bic(icon)+' ';
    b.appendChild(document.createTextNode(label));
    if(title) b.title=title;
    b.addEventListener('click',function(e){e.stopPropagation();fn(b);});
    return b;
  }
  var RL_VIEWS=[['all','quote','All','Every reference in Junoview, and where each one is kept'],
    ['global','star','Global','References every file can cite'],
    ['proj','folder','By project','Each project’s .bib files, cited by its files'],
    ['file','newdeck','By file','One file’s own references: only that file cites them']];
  function rlPageDraw(){
    var host=document.getElementById('rf-body');
    if(!host) return;
    var keepFocus=document.activeElement,keepId=keepFocus&&keepFocus.id,
      keepSel=keepFocus&&keepFocus.selectionStart;
    var sc=rlScan();
    if(rlv.view==='proj'&&rlv.proj&&!sc.projs.some(function(p){return p.bn===rlv.proj;}))
      rlv.proj='';
    if(rlv.view==='file'&&rlv.file&&!sc.files.some(function(f){return f.name===rlv.file;}))
      rlv.file='';
    host.innerHTML='';
    /* the four views, and Find */
    var bar=rlEl('div','rf-bar');
    var views=rlEl('div','rf-views');
    views.setAttribute('role','group');
    views.setAttribute('aria-label','Show the references');
    RL_VIEWS.forEach(function(v){
      var b=rlBtn(v[1],v[2],v[3],function(){
        rlv.view=v[0];rlv.add='';rlv.lq='';rlStateKeep();rlPageDraw();},'rf-view');
      b.dataset.view=v[0];
      b.setAttribute('aria-pressed',rlv.view===v[0]?'true':'false');
      views.appendChild(b);
    });
    bar.appendChild(views);
    var find=rlEl('input','rf-find');
    find.id='rf-find';find.type='search';find.spellcheck=false;
    find.autocomplete='off';
    find.placeholder='Find a source';
    find.setAttribute('aria-label','Find a source by its key, authors, title or year');
    find.value=rlv.q;
    find.addEventListener('input',function(){rlv.q=find.value;rlv.add='';rlPageDraw();});
    bar.appendChild(find);
    host.appendChild(bar);
    if(rlv.view==='all') rlDrawAll(host,sc);
    else if(rlv.view==='global') rlDrawGlobal(host,sc);
    else if(rlv.view==='proj') rlDrawProj(host,sc);
    else rlDrawFile(host,sc);
    if(keepId){
      var back=document.getElementById(keepId);
      if(back&&back!==keepFocus){
        try{back.focus({preventScroll:true});
          if(keepSel!=null&&back.setSelectionRange) back.setSelectionRange(keepSel,keepSel);
        }catch(e){}
      }
    }
  }
  /* whether a reference answers the Find */
  function rlMatch(key,ent){
    var q=String(rlv.q||'').trim().toLowerCase();
    if(!q) return true;
    var hay=(key+' '+bibFormat(ent)).toLowerCase();
    return q.split(/\s+/).every(function(w){return hay.indexOf(w)>=0;});
  }
  function rlHint(host,words,cls){
    host.appendChild(rlEl('p','rf-hint'+(cls?' '+cls:''),words));
  }
  /* a place, as a chip: Global, a project, a file */
  function rlChip(pl){
    var c=rlEl('span','rf-chip rf-'+pl.k);
    if(pl.k==='global'){
      c.innerHTML=bic('star')+' ';c.appendChild(document.createTextNode('Global'));
      c.title='In the global references: every file can cite it';
    } else if(pl.k==='proj'){
      c.innerHTML=bic('folder')+' ';c.appendChild(document.createTextNode(pl.bn));
      c.title='In the project “'+pl.bn+'”, in '+pl.path;
    } else {
      c.innerHTML=bic('newdeck')+' ';
      c.appendChild(document.createTextNode(pl.nm+(pl.k==='carried'?' (copy)':'')));
      c.title=pl.k==='carried'
        ?'A copy kept by “'+pl.nm+'”; Global no longer has it'
        :'One of “'+pl.nm+'”’s own references';
    }
    return c;
  }
  /* one reference's row: its key, how it reads, where it is kept, and
     what can be done with it (acts: [icon, words, tip, fn]) */
  function rlRow(host,key,ent,places,acts,rowId){
    var r=rlEl('div','rf-row');
    r.dataset.key=key;
    var main=rlEl('div','rf-main');
    main.appendChild(rlEl('span','rf-key','[@'+key+']'));
    main.appendChild(rlEl('span','rf-ref',bibFormat(ent)));
    r.appendChild(main);
    if(places&&places.length){
      var w=rlEl('div','rf-where');
      places.forEach(function(pl){w.appendChild(rlChip(pl));});
      r.appendChild(w);
    }
    var a=rlEl('div','rf-acts');
    acts.forEach(function(x){if(x) a.appendChild(rlBtn(x[0],x[1],x[2],x[3]));});
    r.appendChild(a);
    host.appendChild(r);
    if(rowId&&rlv.add===rowId) rlAddStrip(host,key,ent,places);
    return r;
  }
  /* "Add to project": the projects it is not in, as buttons, under it */
  function rlAddStrip(host,key,ent,places){
    var sc=rlScan(),inP=rlInProj(places);
    var s=rlEl('div','rf-addto');
    s.appendChild(rlEl('span','rf-addto-t','Add [@'+key+'] to:'));
    var any=false;
    sc.projs.forEach(function(p){
      if(inP[p.bn]) return;
      any=true;
      s.appendChild(rlBtn('folder',p.bn,'Put it in a .bib file of “'+p.bn+'”'
        +(p.bibs.length?'':' (a references.bib is made for it)'),function(){
        rlProjPutAll(p.bn,[[key,ent]]);
        rlv.add='';
        rlSay('[@'+key+'] added to “'+p.bn+'”');
        rlPageDraw();
      }));
    });
    if(!any) s.appendChild(rlEl('span','rf-hint',sc.projs.length
      ?'It is in every project already.'
      :'There are no projects yet. Make one on Home.'));
    s.appendChild(rlBtn('exit','Cancel','',function(){rlv.add='';rlPageDraw();}));
    host.appendChild(s);
  }
  /* the projects a reference is in already: those of its row, and the one
     whose references are on screen */
  function rlInProj(places){
    var inP={};
    (places||[]).forEach(function(pl){if(pl.k==='proj') inP[pl.bn]=1;});
    if(rlv.view==='proj'&&rlv.proj) inP[rlv.proj]=1;
    return inP;
  }
  function rlAddAct(rowId,places,sc){
    var inP=rlInProj(places);
    if(!sc.projs.some(function(p){return !inP[p.bn];})) return null;
    return ['folder','Add to project','Put this reference in another project',
      function(){rlv.add=(rlv.add===rowId)?'':rowId;rlPageDraw();}];
  }
  function rlGlobalAct(key,ent){
    var g=rlEntries()[key];
    if(g&&rlSig(g)===rlSig(ent)) return null;
    return ['star',g?'Use this in Global':'Add to Global',g
      ?'Global has a different “'+key+'”: put this version there instead'
      :'Add it to Global so every file can cite it',
      function(){rlPut(key,ent);rlSay('[@'+key+'] is in the global references');}];
  }

  /* -- All -- */
  function rlDrawAll(host,sc){
    rlHint(host,'Every reference. When two share a key, a file uses its own '
      +'first, then its project’s, then Global’s.');
    var rows=rlAllRows(sc).filter(function(v){return rlMatch(v.key,v.ent);});
    var list=rlEl('div','rf-list');
    if(!rows.length) rlHint(list,rlv.q?'No reference matches “'+rlv.q+'”.'
      :'No references yet.','rf-empty');
    rows.forEach(function(v,i){
      var id='a:'+v.key+':'+i;
      rlRow(list,v.key,v.ent,v.places,[
        ['pen','Edit','Change what it says, everywhere this version is kept',
          function(){rlEditAll(v);}],
        rlAddAct(id,v.places,sc),rlGlobalAct(v.key,v.ent)],id);
    });
    host.appendChild(list);
  }
  /* an edit of one version, written to every place that keeps it; a
     carried copy is put in Global (the copy itself follows Global) */
  function rlEditAll(v){
    citeEntryForm(v.key,v.ent,{say:rlSay},function(k,ent){
      var toG=false,files=0;
      v.places.forEach(function(pl){
        if(pl.k==='global'||pl.k==='carried') toG=true;
        else if(pl.k==='proj') rlProjPutAll(pl.bn,[[v.key,ent]],pl.id);
        else if(pl.k==='file'){
          var set={};set[v.key]=ent;
          if(rlFileOp(pl.nm,{set:set})) files++;
        }
      });
      if(toG) rlPut(v.key,ent);
      rlSay('Saved [@'+v.key+'] in '+v.places.length+' place'
        +(v.places.length===1?'':'s'));
      rlPageDraw();
    });
  }

  /* -- Global -- */
  function rlDrawGlobal(host,sc){
    rlHint(host,'The global references: every file of Junoview can cite '
      +'these with [@key], in a project or not. Kept in this browser; a file '
      +'carries a copy of each one it cites.');
    rlLibActs(host,'global',null);
    var g=rlEntries(),inP={};
    sc.projs.forEach(function(p){
      p.bibs.forEach(function(b){
        Object.keys(b.ents).forEach(function(k){
          (inP[k]=inP[k]||[]).push({k:'proj',bn:p.bn,id:b.id,path:b.path});});
      });
    });
    var keys=Object.keys(g).sort(function(a,b){
      return a.toLowerCase()<b.toLowerCase()?-1:1;})
      .filter(function(k){return rlMatch(k,g[k]);});
    var list=rlEl('div','rf-list');
    if(!keys.length) rlHint(list,rlv.q&&rlCount()?'No reference matches “'+rlv.q+'”.'
      :'No global references yet.','rf-empty');
    keys.forEach(function(k,i){
      var id='g:'+k;
      rlRow(list,k,g[k],inP[k]||[],[
        ['pen','Edit','Change what it says',function(){
          citeEntryForm(k,g[k],{say:rlSay},function(k2,ent){
            rlPut(k,ent);rlSay('Saved [@'+k+']');});}],
        rlAddAct(id,inP[k],sc),
        ['trash','Remove','Take it out of the global references',function(){
          askYes({title:'Remove “'+k+'” from Global?',
            what:'Files that cite it keep their copy. Other files will not find it.',
            ok:'Remove reference',cancel:'Keep reference',danger:true},function(y){
            if(y===true){rlDrop(k);rlSay('Removed [@'+k+'] from Global');}});}]],id);
    });
    host.appendChild(list);
    if(rlMemo&&rlMemo.bad) rlHint(host,rlMemo.bad+' entr'+(rlMemo.bad===1?'y':'ies')
      +' in the global references could not be read.','rf-warn');
  }

  /* the buttons that add to (and export) one place */
  function rlLibActs(host,where,arg){
    var acts=rlEl('div','rf-acts rf-lib');
    function taken(k){
      if(where==='global') return !!rlEntries()[k];
      if(where==='proj') return rlProjBibs(arg).some(function(f){
        return !!rlBibOf(f.text)[k];});
      return !!rlDeckBib(arg).own[k];
    }
    function had(){
      if(where==='global') return rlEntries();
      if(where!=='proj') return rlDeckBib(arg).own;
      return rlProjBibs(arg).reduce(function(o,f){
        return Object.assign(o,rlBibOf(f.text));},{});
    }
    function put(pairs){
      if(where==='global') rlPutAll(pairs);
      else if(where==='proj') rlProjPutAll(arg,pairs);
      else {
        var set={};pairs.forEach(function(p){set[p[0]]=p[1];});
        rlFileOp(arg,{set:set});
      }
      rlPageDraw();
    }
    var into=where==='global'?'the global references'
      :where==='proj'?'“'+arg+'”':'“'+arg+'”’s own references';
    acts.appendChild(rlBtn('plus','Add reference',
      'Add an article, book or web page to '+into,
      function(){
        citeEntryForm(null,null,{say:rlSay,taken:taken},function(k,ent){
          put([[k,ent]]);rlSay('Added — cite it as [@'+k+']');});}));
    var doi=rlBtn('link','Add by DOI','Look up a DOI and add it to '+into,function(){
        citeDoiAsk(function(ents){
          /* a DOI already here is not added twice: it says where it is */
          var t=bibTake(had(),ents,'',0);
          if(!t.put.length){rlSay(t.said,t.ms);return;}
          put(t.put);
          rlSay('Added '+t.put.map(function(p){return p[0];}).join(', ')
            +' — cite it as [@'+t.put[0][0]+']',6000);
        },rlSay);});
    acts.appendChild(doi);
    acts.appendChild(rlBtn('upload','Import .bib','Read the entries of a BibTeX '
      +'file from this computer into '+into,function(){
        citeFilePick(function(text,name){
          var got=bibParse(text),ks=Object.keys(got.entries);
          if(!ks.length){rlSay('No BibTeX entries in '+(name||'that file'));return;}
          var t=bibTake(had(),got.entries,name,got.bad);
          if(t.put.length) put(t.put);
          rlSay(t.said,t.ms);
        });}));
    acts.appendChild(rlBtn('download','Export .bib','Save '+into+' as a BibTeX '
      +'file',function(){rlExport(where,arg);}));
    host.appendChild(acts);
  }
  function rlExport(where,arg){
    var text='',name='references';
    if(where==='global'){text=rlText;name='global-references';}
    else if(where==='proj'){
      text=rlProjBibs(arg).map(function(f){return f.text||'';}).join('\n\n');
      name=arg;
    } else {
      var bb=rlDeckBib(arg),all=Object.assign({},bb.carried,bb.own);
      text=Object.keys(all).sort().map(function(k){
        return projBibEntryText(k,all[k]);}).join('\n\n')+'\n';
      name=arg;
    }
    if(!rlBibOf(text)||!Object.keys(rlBibOf(text)).length){
      rlSay('No references to export yet');return;}
    var blob=new Blob([text],{type:'application/x-bibtex'});
    var a=document.createElement('a');
    a.href=URL.createObjectURL(blob);
    a.download=String(name).replace(/[\\/:*?"<>|]+/g,' ').trim()+'.bib';
    document.body.appendChild(a);a.click();a.remove();
    setTimeout(function(){URL.revokeObjectURL(a.href);},2000);
    rlSay('Saved '+a.download);
  }

  /* the list to pick a project or a file from, with its own Find */
  function rlPicker(host,items,cur,word,pick,none){
    var col=rlEl('div','rf-pick');
    var f=rlEl('input','rf-find rf-pick-find');
    f.id='rf-pick-find';f.type='search';f.spellcheck=false;f.autocomplete='off';
    f.placeholder='Find a '+word;
    f.setAttribute('aria-label','Find a '+word);
    f.value=rlv.lq;
    f.addEventListener('input',function(){rlv.lq=f.value;rlPageDraw();});
    col.appendChild(f);
    var q=String(rlv.lq||'').trim().toLowerCase();
    var list=rlEl('div','rf-pick-list');
    list.setAttribute('role','listbox');
    list.setAttribute('aria-label',word==='project'?'Projects':'Files');
    var shown=items.filter(function(it){
      return !q||it.name.toLowerCase().indexOf(q)>=0;});
    if(!shown.length) list.appendChild(rlEl('div','rf-hint',items.length
      ?'No '+word+' is called anything like “'+rlv.lq+'”.'
      :(none||(word==='project'?'No projects yet.':'No files yet.'))));
    shown.forEach(function(it){
      var b=document.createElement('button');
      b.type='button';b.className='rf-pick-row'+(it.name===cur?' is-on':'');
      b.setAttribute('role','option');
      b.setAttribute('aria-selected',it.name===cur?'true':'false');
      b.innerHTML=it.icon+' ';
      b.appendChild(rlEl('span','rf-pick-t',it.name));
      if(it.n!=null) b.appendChild(rlEl('span','rf-pick-n',String(it.n)));
      b.title=it.tip||it.name;
      b.addEventListener('click',function(){pick(it.name);});
      list.appendChild(b);
    });
    col.appendChild(list);
    host.appendChild(col);
  }

  /* -- By project -- */
  function rlDrawProj(host,sc){
    var two=rlEl('div','rf-two');
    rlPicker(two,sc.projs.map(function(p){
      var n=0;p.bibs.forEach(function(b){n+=Object.keys(b.ents).length;});
      return {name:p.bn,icon:bic('folder'),n:n,
        tip:p.bn+': '+n+' reference'+(n===1?'':'s')
          +(p.bibs.length?' in '+p.bibs.map(function(b){
            return projBase(b.path);}).join(', '):' (no .bib file yet)')};
    }),rlv.proj,'project',function(nm){
      rlv.proj=nm;rlv.add='';rlStateKeep();rlPageDraw();});
    var side=rlEl('div','rf-side');
    var p=sc.projs.filter(function(x){return x.bn===rlv.proj;})[0];
    if(!p){
      /* with none, the list beside it already says so */
      if(sc.projs.length)
        rlHint(side,'Pick a project to see its references.','rf-empty');
    } else {
      side.appendChild(rlEl('h3','rf-h',p.bn));
      rlHint(side,p.bibs.length?'Every file of “'+p.bn+'” cites from '
        +p.bibs.map(function(b){return projBase(b.path);}).join(', ')
        +', then from Global.'
        :'“'+p.bn+'” has no .bib file yet. Adding a reference makes references.bib.');
      rlLibActs(side,'proj',p.bn);
      var g=rlEntries(),list=rlEl('div','rf-list'),n=0;
      p.bibs.forEach(function(b){
        Object.keys(b.ents).sort().forEach(function(k){
          var ent=b.ents[k];
          if(!rlMatch(k,ent)) return;
          n++;
          /* its other places: Global, when it holds the same */
          var id='p:'+b.id+':'+k,pl=[];
          if(g[k]&&rlSig(g[k])===rlSig(ent)) pl.push({k:'global'});
          rlRow(list,k,ent,pl,[
            ['pen','Edit','Change what it says in '+projBase(b.path),function(){
              citeEntryForm(k,ent,{say:rlSay},function(k2,e2){
                rlProjPutAll(p.bn,[[k,e2]],b.id);rlSay('Saved [@'+k+']');rlPageDraw();});}],
            rlAddAct(id,pl,sc),rlGlobalAct(k,ent),
            ['trash','Remove','Take it out of '+projBase(b.path),function(){
              askYes({title:'Remove “'+k+'” from “'+p.bn+'”?',
                what:'It is taken out of '+projBase(b.path)+'. Files citing it will show ?'+k+' unless Global has it.',
                ok:'Remove reference',cancel:'Keep reference',danger:true},function(y){
                if(y===true){rlProjDrop(p.bn,k,b.id);rlPageDraw();}});}]],id);
        });
      });
      if(!n) rlHint(list,rlv.q?'No reference of “'+p.bn+'” matches “'+rlv.q+'”.'
        :'No references in “'+p.bn+'” yet.','rf-empty');
      side.appendChild(list);
    }
    two.appendChild(side);
    host.appendChild(two);
  }

  /* -- By file -- */
  function rlDrawFile(host,sc){
    var two=rlEl('div','rf-two');
    /* the files that keep references of their own; one with none is
       listed when it is the one picked or Find names it */
    rlPicker(two,sc.files.map(function(f){
      var bb=rlDeckBib(f.name),n=Object.keys(bb.own).length;
      return {name:f.name,icon:f.kind?kindIconOf(f.kind):bic('newdeck'),n:n,
        tip:f.name+': '+n+' reference'+(n===1?'':'s')+' of its own'
          +(f.projs.length?', in '+f.projs.join(', '):'')};
    }).filter(function(it){
      return it.n>0||it.name===rlv.file||String(rlv.lq||'').trim();
    }),rlv.file,'file',function(nm){
      rlv.file=nm;rlv.add='';rlStateKeep();rlPageDraw();},
      sc.files.length?'No file keeps references of its own. Find one '
        +'by name to add some.':'');
    var side=rlEl('div','rf-side');
    var f=sc.files.filter(function(x){return x.name===rlv.file;})[0];
    if(!f){
      rlHint(side,'Pick a file to see its own references.','rf-empty');
    } else {
      side.appendChild(rlEl('h3','rf-h',f.name));
      rlHint(side,'The references “'+f.name+'” keeps itself. Only it cites them, and it checks them first.');
      if(f.projs.length){
        var pl=rlEl('p','rf-hint');
        pl.appendChild(document.createTextNode('It is in '
          +(f.projs.length===1?'the project ':'the projects ')));
        f.projs.forEach(function(bn,i){
          if(i) pl.appendChild(document.createTextNode(', '));
          pl.appendChild(rlBtn('folder',bn,'See the references of “'+bn+'”, '
            +'which it cites from too',function(){
              rlv.view='proj';rlv.proj=bn;rlv.lq='';rlv.add='';
              rlStateKeep();rlPageDraw();},'rf-inline'));
        });
        side.appendChild(pl);
      }
      rlLibActs(side,'file',f.name);
      var bb=rlDeckBib(f.name),g=rlEntries(),list=rlEl('div','rf-list'),n=0;
      Object.keys(bb.own).sort().forEach(function(k){
        var ent=bb.own[k];
        if(!rlMatch(k,ent)) return;
        n++;
        var id='f:'+k;
        rlRow(list,k,ent,null,[
          ['pen','Edit','Change what it says in this file',function(){
            citeEntryForm(k,ent,{say:rlSay},function(k2,e2){
              var set={};set[k]=e2;rlFileOp(f.name,{set:set});
              rlSay('Saved [@'+k+']');rlPageDraw();});}],
          rlAddAct(id,null,sc),rlGlobalAct(k,ent),
          ['trash','Remove','Take it out of this file’s own references',function(){
            rlFileOp(f.name,{del:[k]});rlPageDraw();}]],id);
      });
      Object.keys(bb.carried).sort().forEach(function(k){
        var ent=bb.carried[k];
        if(bb.own[k]||!rlMatch(k,ent)) return;
        n++;
        var id='c:'+k;
        var r=rlRow(list,k,ent,[{k:'carried',nm:f.name}],[
          rlAddAct(id,null,sc),g[k]?null:rlGlobalAct(k,ent)],id);
        r.classList.add('rf-carried');
        r.title=g[k]?'A copy of a global reference, kept so the file reads anywhere'
          :'A copy saved in this file. Global no longer has this reference';
      });
      if(!n) rlHint(list,rlv.q?'No reference of “'+f.name+'” matches “'+rlv.q+'”.'
        :'“'+f.name+'” keeps no references of its own.','rf-empty');
      side.appendChild(list);
    }
    two.appendChild(side);
    host.appendChild(two);
  }

  /* ---- Boot (from the boot sequence) ---- */
  function rlBoot(){
    idbGet(RL_KEY).then(function(v){
      /* a change from another window may have come first: it is newer */
      if(!rlLoaded&&typeof v==='string') rlText=v;
      rlLoaded=true;rlMemo=null;
      var w=rlWaiting;rlWaiting=[];
      w.forEach(function(fn){try{fn();}catch(e){}});
      if(rlCount()) rlChanged();
    },function(){
      rlLoaded=true;
      var w=rlWaiting;rlWaiting=[];
      w.forEach(function(fn){try{fn();}catch(e){}});
    });
    /* a file another window is editing: that window makes the change to
       its own copy (A0, 57x-windows.js) */
    if(typeof WIN_OPS==='object'&&WIN_OPS) WIN_OPS.bib=function(op,deck){
      if(!pres||pres.name!==deck) return;
      if(rlApplyOp(pres,op)){markDirty();if(!deckEl.hidden) renderSlide();}
    };
    /* the ribbon's All references is the References pane (23e-ref-pane.js);
       this page is its Open as a tab */
    window.SemDeckRefs={show:rlPageShow,draw:rlPageDraw,
      count:rlCount,entries:rlEntries,
      /* test hooks */
      put:rlPut,drop:rlDrop,text:function(){return rlText;},
      loaded:function(){return rlLoaded;},scan:rlScan,rows:function(){
        return rlAllRows(rlScan());}};
  }
