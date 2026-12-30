/* 60f-save-everything.js: everything kept only in this browser, saved to
   the computer by one button on Home, and the .zip it makes opened again.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Save everything ----
     A file kept only in this browser goes when the browser's data is
     cleared. Home's button takes all of them out at once. Where the
     browser can write to a folder (Chrome and Edge) they go into the
     default folder, chosen there and then when there is none: a file each,
     a project as its own folder, and each goes on saving there. In the app
     they go into the notebooks' folder. Anywhere else they come down as
     one .zip, a file each, and opening the .zip puts them back (evrOpen).
     The references, templates and styles go along in a file of their own
     (xtraObj). Home shows the button only while there is something to
     save. */
  var evrOn=false;
  /* what is only in this browser, or newer here than in its file:
     [{name, proj}]. A project's own files go with the project. */
  function evrList(){
    var names=draftNames(),inside={};
    names.forEach(function(nm){
      var f=presFacts(nm);
      if(!f||f.kind!=='binder') return;
      (f.own||[]).concat((f.members||[]).filter(folderIsOne))
        .forEach(function(m){if(m!==nm) inside[m]=1;});
    });
    return names.filter(function(nm){
      return !inside[nm]&&!evrNot(nm)&&evrOwed(nm);
    }).map(function(nm){
      return {name:nm,proj:(presFacts(nm)||{}).kind==='binder'};});
  }
  /* never saved from here: a shared presentation with copies off, or a
     project holding one, and the practice project of the guide being
     played */
  function evrNot(nm){
    var f=presFacts(nm);
    return !f||[nm].concat(f.members||[]).some(liveCopiesOff)
      ||(!!gdRun&&gdRun.proj===nm);
  }
  function evrOwed(nm){
    if((presFacts(nm)||{}).kind==='binder'&&folderDiskName(nm)) return false;
    var k=deckWhere(nm).kind;
    if(k==='browser'||k==='waiting') return true;
    /* a file the browser would not let be written */
    return k==='file'&&(fileOwed[nm]==='wait'
      ||!!(pres&&pres.name===nm&&fileWaits==='perm'));
  }
  /* where they would go: 'folder', 'project' (beside the notebooks, in the
     app), or 'zip' */
  function evrWay(){
    if(APP.mode==='app'&&!deckDirName&&defaultSaveTarget()!=='file')
      return 'project';
    return canPickDir?'folder':'zip';
  }
  /* what the button on Home says: null when there is nothing to save */
  function evrSays(){
    if(!draftsLoaded) return null;
    var n=evrList().length,way=evrWay();
    if(!n) return null;
    return {n:n,way:way,busy:evrOn,
      words:way==='zip'?'Download everything'
        :'Save everything to '+(way==='project'?'the notebooks\u2019 folder'
          :deckDirName||'a folder'),
      tip:n+' file'+(n===1?' is':'s are')+' kept only in this browser'};
  }
  function evrHome(){if(APP.homeLists) APP.homeLists();}
  function evrRun(){
    if(evrOn) return Promise.resolve(false);
    flushTextEdits();flushDraftWrite();
    var list=evrList(),way=evrWay();
    if(!list.length) return Promise.resolve(false);
    evrOn=true;evrHome();
    return (way==='zip'?evrZip(list):way==='project'?evrProject(list)
      :evrFolder(list)).then(function(r){return r;},function(e){
      if(!e||e.name!=='AbortError')
        toast('Not everything was saved: '+((e&&e.message)||e),9000);
      return false;
    }).then(function(r){evrOn=false;evrHome();return r;});
  }
  /* one after another, saying how far it is; resolves to the names that
     could not be saved */
  function evrEach(list,one){
    var not=[];
    return list.reduce(function(chain,x,i){
      return chain.then(function(){
        if(list.length>1) toast('Saving '+(i+1)+' of '+list.length,60000);
        return one(x);
      }).then(function(ok){if(!ok) not.push(x.name);},
        function(){not.push(x.name);});
    },Promise.resolve()).then(function(){return not;});
  }
  function evrDone(list,not,where){
    var n=list.length-not.length;
    if(!not.length) toast('Saved '+(n===1?'\u201c'+deckShownName(list[0].name)
      +'\u201d':n+' files')+' to '+where,7000);
    else toast('Could not save '+not.slice(0,3).map(function(x){
      return '\u201c'+deckShownName(x)+'\u201d';}).join(', ')
      +(not.length>3?' and '+(not.length-3)+' more':'')+' to '+where,12000);
    return !not.length;
  }
  /* ---- into the default folder ---- */
  function evrFolder(list){
    /* the click is what lets the picker open, and the folder be asked for */
    return (deckDir?permAsk(deckDir):pickSaveFolder()).then(function(ok){
      if(!ok){
        toast('The browser did not let Junoview write into '
          +(deckDirName||'the folder'),7000);
        return false;
      }
      /* new files go there too from now on */
      defaultTargetSet('file');
      return evrEach(list,function(x){
        return x.proj?evrProjTo(x.name):evrFileTo(x.name);
      }).then(function(not){
        renderTargetBtn();renderSaveBtn();status();
        return xtraWrite().then(null,function(){return false;})
          .then(function(){return evrDone(list,not,deckDirName);});
      });
    });
  }
  function evrFileTo(nm){
    function there(){return !evrOwed(nm);}
    if(pres&&pres.name===nm){
      if(saveTarget!=='file') setTarget('file',true);
      return saveToFile(true).then(there);
    }
    var h=fileHandles[nm];
    return (h?permAsk(h):Promise.resolve(true)).then(function(){
      deckMetaSet(nm,{home:'file'});
      fileOwed[nm]=1;
      return fileOwedWrite();
    }).then(there);
  }
  /* a project is a folder in it, with its files and their versions */
  function evrProjTo(bn){
    return folderHomeDir(bn).then(function(sd){
      if(!sd) return false;
      return folderFormWrite(bn,sd).then(function(){
        folderDirs[bn]=sd;folderDiskSet(bn,sd.name);
        idbPut(folderDirKey(bn),sd).catch(function(){});
        return true;
      });
    });
  }
  /* ---- beside the notebooks, in the app ---- */
  function evrProject(list){
    var names=[];
    defaultTargetSet('project');
    list.forEach(function(x){
      names.push(x.name);
      if(x.proj) folderFlat(x.name).forEach(function(m){names.push(m.deck);});
    });
    names.forEach(function(nm){
      if(pres&&pres.name===nm&&saveTarget!=='project') setTarget('project',true);
      deckMetaSet(nm,{home:'project'});
      cpsColKept(nm);
    });
    var on=pres&&names.indexOf(pres.name)>=0;
    return (on?saveToProject(true):Promise.resolve(true)).then(function(){
      return cpsColWrite();
    }).then(function(ok){
      return evrDone(list,ok===false?list.map(function(x){return x.name;}):[],
        'the notebooks\u2019 folder');
    });
  }
  /* ---- as one .zip ---- */
  var EVR_ZIP='Junoview files.zip';
  /* a name in the .zip told apart from the ones there already */
  function evrZipName(used,fn){
    var stem=fn.replace(/\.junoview\.html$/,''),k=1,to=fn;
    while(used[to.toLowerCase()]){k++;to=stem+' '+k+'.junoview.html';}
    used[to.toLowerCase()]=1;
    return to;
  }
  function evrText(x){
    if(x.proj) return binderFileText(x.name);
    var d=(pres&&pres.name===x.name)?pres:loadDraft(x.name);
    if(!d) return Promise.resolve('');
    return hfLoad(x.name,d).then(null,function(){}).then(function(){
      return junoviewFileHtml(d,deckFileName(x.name));});
  }
  function evrZip(list){
    var z=new JunoPptx._zip(),used={};
    return evrEach(list,function(x){
      return evrText(x).then(function(txt){
        if(!txt) return false;
        z.addText(evrZipName(used,deckFileName(x.name)),txt);
        return true;
      });
    }).then(function(not){
      return xtraObj().then(function(o){
        if(xtraAny(o)) z.addText(XTRA_FILE,JSON.stringify(o));
      },function(){}).then(function(){
        if(!z.files.length) return false;
        pptxDownload(z.blob('application/zip'),EVR_ZIP);
        if(not.length) return evrDone(list,not,EVR_ZIP);
        toast('Downloaded '+EVR_ZIP,7000);
        return true;
      });
    });
  }

  /* ---- A .zip of files, opened ----
     Every presentation, logbook, notes page, starboard and project in it,
     with the versions they carry. One the same as the file here is left
     alone. Those that differ from a file here are asked about once, all
     together, and a file that is replaced stays among its versions. */
  function evrIsZip(name){return /\.zip$/i.test(String(name||''));}
  function evrDecksIn(txt){
    var o=parseDeckText(txt);
    var l=(o&&Array.isArray(o.presentations))?o.presentations
      :(o&&Array.isArray(o.slides))?[o]:[];
    return l.filter(function(p){return p&&Array.isArray(p.slides);});
  }
  /* the presentation here called `nm`, as it is now */
  function evrHere(nm){
    return (pres&&pres.name===nm)?pres:(draftGet(nm)||savedByName(nm)||null);
  }
  function evrOpen(file){
    flushTextEdits();flushDraftWrite();
    return filesReady().then(function(){return file.arrayBuffer();})
      .then(dxiUnzip).then(null,function(){return null;}).then(function(z){
      if(!z){toast('Could not read '+file.name,7000);return 0;}
      /* `differ`: the presentations that are not as they are here. `said`
         and `fresh`: the files to name and to count, a project being one
         with the files in it. */
      var dec=new TextDecoder(),texts=[],extra=null,differ=[],said=[],fresh=[];
      function put(l,n){if(l.indexOf(n)<0) l.push(n);}
      Object.keys(z).sort().forEach(function(n){
        if(/(^|\/)(__MACOSX\/|\.)/.test(n)
          ||!/\.(junoview|html?|json)$/i.test(n)) return;
        var txt=dec.decode(z[n]),decks=null;
        try{
          decks=evrDecksIn(txt);
          if(!decks.length){
            var o=JSON.parse(txt);
            if(o&&o.kind===XTRA_KIND){extra=o;return;}
          }
        }catch(e){decks=null;}
        if(!decks||!decks.length) return;
        texts.push(txt);
        var pj=binderInFile(decks);
        if(pj){
          pj.differ.forEach(function(n){put(differ,n);});
          if(pj.differ.length) put(said,pj.nm);
          else if(pj.fresh) put(fresh,pj.nm);
        } else decks.forEach(function(p){
          var np=normPres(p),h=evrHere(np.name);
          if(!h) put(fresh,np.name);
          else if(!sameDeck(h,np)){put(differ,np.name);put(said,np.name);}
        });
      });
      if(!texts.length&&!extra){
        toast('That .zip holds no Junoview files',6000);
        return 0;
      }
      return evrDiffer(said).then(function(choice){
        var more=0;
        function take(){
          texts.forEach(function(t){importDeckText(t,false,choice,true);});}
        return Promise.resolve(choice==='replace'
          ?evrSwap(differ,file.name,take):take()).then(function(){
          return extra?xtraTake(extra):0;
        }).then(function(n){
          more=n;deckHomesBoot();evrHome();renderPresTabs();
          /* and what lists the files of the project on screen */
          if(!deckEl.hidden){shtWas='';shtRender();folderPageLive();pjtRender();}
          if(choice) said.forEach(function(x){put(fresh,x);});
          var k=fresh.length;
          toast(k?'Opened '+k+' file'+(k===1?'':'s')+' from '+file.name
            :more?'Added the references, templates and styles from '+file.name
            :'Everything in '+file.name+' is here already',7000);
          return k;
        });
      });
    }).then(null,function(e){
      toast('Could not open '+file.name+': '+((e&&e.message)||e),9000);
      return 0;
    });
  }
  /* 'replace', 'keep' (both, the file's under a new name) or '' (the ones
     here stay as they are) */
  function evrDiffer(names){
    if(!names.length) return Promise.resolve('keep');
    var one=names.length===1;
    return new Promise(function(res){
      askYes({title:one?'\u201c'+names[0]+'\u201d is already here'
          :names.length+' files are already here',
        what:one?'The copy in the .zip is different.'
          :'The copies in the .zip are different: '+names.slice(0,5).map(
            function(n){return '\u201c'+n+'\u201d';}).join(', ')
            +(names.length>5?' and '+(names.length-5)+' more':'')+'.',
        ok:one?'Replace it':'Replace all',alt:'Keep both',
        cancel:one?'Skip it':'Skip them',danger:true},
        function(y){res(y===true?'replace':y==='alt'?'keep':'');});
    });
  }
  /* The files here called `names` give way to those in `file`, which `put`
     opens. A presentation is kept among its versions first. A project has
     none, so where one gives way it is a step for File control's Undo. */
  function evrSwap(names,file,put){
    return evrKeepOld(names,file).then(function(){
      var proj=names.filter(folderIsOne);
      /* (what the step did is read once `put` is done) */
      if(proj.length) folderUndoPush('Opening of '
        +(file?'\u201c'+file+'\u201d':'a file'),names);
      var n=put();
      names.forEach(evrOwe);
      if(proj.length)
        toastUndo('Replaced the project \u201c'+proj[0]+'\u201d','Undo',
          fdpUndoThis());
      return n;
    });
  }
  /* one replaced here is written to the file it has on the computer, the
     one on screen by its own autosave */
  function evrOwe(nm){
    var bn=binderOwnOf(nm),home=deckMeta(nm).home;
    if(bn) folderOwe(bn);
    if(folderIsOne(nm)) folderOweFiles(nm);
    folderOwe(nm);
    if(pres&&pres.name===nm) scheduleAutosave(1500);
    else if(fileHandles[nm]||home==='file') fileOwe(nm);
    else if(home==='project'||savedDeck(projectPres,nm)) cpsColKept(nm);
  }
  /* the copies here, before the ones in `file` take their place */
  function evrKeepOld(names,file){
    file=String(file||'').split(/[\\/]/).pop().slice(0,120);
    return names.reduce(function(chain,nm){
      return chain.then(function(){
        var h=evrHere(nm);
        if(typeof h==='string') try{h=JSON.parse(h);}catch(e){h=null;}
        return (h&&h.kind!=='binder')
          ?histKeepCopy(nm,h,'',false,'before opening '+(file||'the file'))
          :null;
      }).then(null,function(){});
    },Promise.resolve());
  }

  /* ---- References, templates and styles, as a file ----
     The global references, the brand kits, the templates and the saved
     styles, colour themes and layouts belong to no one file, and live in
     this browser. With a default folder they are kept there too, in one
     file, written again whenever one of them changes. The file is read
     when the folder is chosen and when it has changed since (another
     computer that shares the folder): what is not here is added, and
     nothing here is taken away. */
  var XTRA_FILE='Junoview references, templates and styles.json',
    XTRA_KIND='junoview-references-templates-styles',
    XTRA_SEEN='semopts:'+SCOPE+':extrasseen',
    XTRA_LISTS=['kits','templates','logbooks','styleSets','colourThemes',
      'layouts'];
  /* read from the stores themselves: another window may have changed them
     since this one read its copies. A store that cannot be read fails the
     whole read, so an empty list is never written over a full one. */
  function xtraObj(){
    function list(x){
      try{x=typeof x==='string'?JSON.parse(x):x;}catch(e){x=null;}
      return Array.isArray(x)?x:[];
    }
    return Promise.all([RL_KEY,KIT_KEY,TPL_KEY,LB_TPL_KEY].map(function(k){
      return idbGet(k);})).then(function(v){
      var d=libData();
      return {kind:XTRA_KIND,v:1,refs:typeof v[0]==='string'?v[0]:'',
        kits:list(v[1]),templates:list(v[2]),logbooks:list(v[3]),
        styleSets:d.styleSets,colourThemes:d.colourThemes,layouts:d.layouts};
    });
  }
  function xtraAny(o){
    return !!(String(o.refs||'').trim()||XTRA_LISTS.some(function(k){
      return (o[k]||[]).length;}));
  }
  /* what `come` has that `have` does not, by id; `newer` says of two with
     one id whether the one that came replaces the one here */
  function xtraNew(have,come,newer){
    var by={};
    (have||[]).forEach(function(x){by[x.id]=x;});
    return (come||[]).filter(function(x){
      return !by[x.id]||!!(newer&&newer(x,by[x.id]));});
  }
  /* put in what is not here; the number added */
  function xtraTake(o){
    return new Promise(function(res){
      rlWhenLoaded(function(){kitLoad(function(){tplLoad(function(){
        lbTplLoad(function(){
          var n=0,got=bibParse(String(o.refs||'')).entries,mine=rlEntries();
          var refs=Object.keys(got).filter(function(k){return !mine[k];});
          if(refs.length)
            rlPutAll(refs.map(function(k){return [k,got[k]];}));
          var kits=xtraNew(kitMine,kitListNorm(o.kits),function(a,b){
            return a.v>b.v;}),ids={};
          kits.forEach(function(k){ids[k.id]=1;});
          if(kits.length){
            kitMine=kitMine.filter(function(k){return !ids[k.id];})
              .concat(kits);
            kitKeep();
          }
          var tpls=xtraNew(tplMine,tplListNorm(o.templates));
          if(tpls.length){tplMine=tplMine.concat(tpls);tplKeep();}
          var logs=xtraNew(lbTplMine,lbTplNorm(o.logbooks));
          if(logs.length){lbTplMine=lbTplMine.concat(logs);lbTplKeep();}
          var s=libMerge(myStyleSets(),o.styleSets),
            c=libMerge(myColourThemes(),o.colourThemes),
            l=libMerge(arrList(),o.layouts);
          if(s.added) saveMyStyleSets(s.list);
          if(c.added) saveMyColourThemes(c.list);
          if(l.added) arrSave(l.list);
          n=refs.length+kits.length+tpls.length+logs.length+s.added+c.added
            +l.added;
          res(n);
        });
      });});});
    });
  }
  /* the folder's file, when it is not the one last read or written here */
  function xtraRead(dir){
    return dir.getFileHandle(XTRA_FILE).then(function(h){return h.getFile();})
      .then(function(f){
        var st=folderStampOf(f);
        if(st===lsGet(XTRA_SEEN)) return 0;
        return f.text().then(function(t){
          var o=null;
          try{o=JSON.parse(t);}catch(e){}
          if(!o||o.kind!==XTRA_KIND) return 0;
          return xtraTake(o).then(function(n){lsSet(XTRA_SEEN,st);return n;});
        });
      },function(){return 0;});
  }
  var xtraT=null,xtraBusy=null;
  /* one of them has changed, or a folder has been chosen */
  function xtraOwe(){
    clearTimeout(xtraT);
    if(deckDirName) xtraT=setTimeout(function(){
      xtraWrite().then(null,function(){});},2000);
  }
  /* resolves to whether the folder holds them as they are now */
  function xtraWrite(){
    if(!deckDir) return Promise.resolve(false);
    if(xtraBusy) return xtraBusy.then(xtraWrite,xtraWrite);
    var dir=deckDir;
    clearTimeout(xtraT);
    xtraBusy=permOK(dir).then(function(ok){
      if(!ok) return false;
      return xtraRead(dir).then(xtraObj).then(function(o){
        /* no file is made for nothing; one that is there is emptied */
        if(!xtraAny(o)&&!lsGet(XTRA_SEEN)) return true;
        return folderWrite(dir,XTRA_FILE,JSON.stringify(o)).then(function(h){
          return h.getFile();
        }).then(function(f){lsSet(XTRA_SEEN,folderStampOf(f));return true;});
      });
    });
    function end(){xtraBusy=null;}
    xtraBusy.then(end,end);
    return xtraBusy;
  }
  /* the folder is back after a reload: what another computer put in its
     file since comes in, without asking for anything */
  function xtraBack(){
    if(!deckDir) return;
    permOK(deckDir).then(function(ok){
      return ok?xtraRead(deckDir):0;}).then(null,function(){});
  }
  /* ---- Boot (from the boot sequence) ---- */
  function saveEverythingBoot(){
    APP.deckOnlyHere=evrSays;
    APP.deckSaveAll=evrRun;
    APP.deckOpenZip=evrOpen;
  }
