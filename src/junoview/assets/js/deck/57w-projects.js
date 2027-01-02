/* 57w-projects.js: projects, a file tree with tabs for what is open.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- A project is a file tree ----
     A project is the record binders always were (kind 'binder', its
     members the presentations, logbooks and starboards in it, 57d/57v)
     with three additions:
       - each member's `loc`, the folder of the project it sits in;
       - `dirs`, the project's folders, so an empty one is kept;
       - `files`, what is not a presentation: pictures, a references (.bib)
         file, plain text. A picture's bytes are kept in this browser's
         store under its id, never in the record, which is parsed every
         time a tab is drawn; a text file's text is kept in the record.
     While a project's file is on screen the side pane (#filespane) is the
     project's tree. A double-click (or Enter) opens a file as a tab. The
     tabs along the top are the project's open files only (the notebooks'
     tabs return at Home), and the bar under the slide holds the file's
     own parts. A picture, a references file and the generated list of
     every picture open as pages in the slide's place, each a tab like a
     presentation. Nothing here runs at load time: projectsBoot() is
     called from the boot sequence. */

  /* ---- Paths and files, as data (pure) -------------------------------- */
  /* A name Windows reserves for a device (con, nul.md, COM1.csv: any case,
     anything after the first dot) cannot be a file, and a browser will not
     create one in a picked folder on any system. `_` is put before it, as
     a browser names such a download (Python's device_safe is the same
     rule). */
  function deviceSafe(s){
    return /^(con|prn|aux|nul|conin\$|conout\$|(com|lpt)[1-9¹²³]) *(\.|$)/i
      .test(s)?'_'+s:s;
  }
  /* what is wrong with a typed file or folder name, said in its question:
     the characters a computer's files cannot have would otherwise be
     dropped without a word */
  function projNameSays(v){
    return /[\/\\<>:"|?*]/.test(String(v||''))
      ?'Names cannot have / \\ < > : " | ? *':'';
  }
  function projPathNorm(p){
    if(typeof p!=='string') return '';
    var out=[];
    /* eighty characters at most: a long name keeps its ending, which says
       what the file is */
    function cut(s){
      var m=s.length>80&&/\.[A-Za-z0-9]{1,8}$/.exec(s),e=m?m[0]:'';
      return s.slice(0,80-e.length)+e;
    }
    p.replace(/\\/g,'/').split('/').forEach(function(seg){
      var s=seg.replace(/[\u0000-\u001f<>:"|?*]/g,'').trim();
      if(!s||s==='.'||s==='..') return;
      out.push(cut(deviceSafe(cut(s))));
    });
    return out.slice(0,12).join('/');
  }
  function projBase(p){var i=p.lastIndexOf('/');return i<0?p:p.slice(i+1);}
  function projParent(p){var i=p.lastIndexOf('/');return i<0?'':p.slice(0,i);}
  function projJoin(dir,name){return dir?dir+'/'+name:name;}
  function projExt(p){
    var m=/\.([A-Za-z0-9]{1,8})$/.exec(projBase(String(p||'')));
    return m?m[1].toLowerCase():'';
  }
  var PROJ_TYPES={png:'image/png',jpg:'image/jpeg',jpeg:'image/jpeg',
    gif:'image/gif',webp:'image/webp',svg:'image/svg+xml',bmp:'image/bmp',
    bib:'text/x-bibtex',ref:'text/x-bibtex',txt:'text/plain',
    md:'text/markdown',csv:'text/csv',json:'application/json'};
  /* what a file is, by its name first (a .bib is references whatever
     type the browser guessed) */
  function projKindOf(f){
    var e=projExt(f&&f.path);
    if(e==='bib'||e==='ref') return 'bib';
    if(/^image\//.test(String(f&&f.type||''))||/^(png|jpe?g|gif|webp|svg|bmp)$/.test(e))
      return 'image';
    return 'text';
  }
  function projDirsNorm(raw){
    var seen={},out=[];
    (Array.isArray(raw)?raw:[]).forEach(function(d){
      var p=projPathNorm(d);
      if(p&&!seen[p]){seen[p]=1;out.push(p);}
    });
    return out.sort();
  }
  function projFilesNorm(raw){
    var ids={},paths={},out=[];
    (Array.isArray(raw)?raw:[]).forEach(function(f){
      if(!f||typeof f!=='object') return;
      var id=(typeof f.id==='string'&&/^[A-Za-z0-9_-]{1,40}$/.test(f.id))?f.id:'';
      var path=projPathNorm(f.path);
      if(!id||!path||ids[id]||paths[path.toLowerCase()]) return;
      ids[id]=1;paths[path.toLowerCase()]=1;
      var o={id:id,path:path,
        type:(typeof f.type==='string'&&f.type.length<80)?f.type
          :(PROJ_TYPES[projExt(path)]||'application/octet-stream')};
      /* floor(v+0.5): Python's project_files rounds the same way */
      ['size','w','h'].forEach(function(k){
        if(typeof f[k]==='number'&&isFinite(f[k])&&f[k]>=0) o[k]=Math.floor(f[k]+0.5);});
      if(typeof f.text==='string') o.text=f.text;
      /* where the file was taken from */
      var fr=projFromNorm(f.from);
      if(fr) o.from=fr;
      /* a picture's label, for references before it is placed; names as a
         label's are (refNames), the one in use first */
      if(typeof f.lbl==='string'){
        var ln=f.lbl.split(/\s+/).filter(function(n,i,a){
          return /^[A-Za-z0-9:._\/+-]{1,64}$/.test(n)&&a.indexOf(n)===i;}).slice(0,8);
        if(ln.length) o.lbl=ln.join(' ');
      }
      /* a picture's bytes in transit (a downloaded project, a project read
         from disk): taken into the store as the project opens
         (projAbsorb) and dropped from the record */
      if(typeof f.data==='string'&&/^data:/.test(f.data)) o.data=f.data;
      out.push(o);
    });
    return out;
  }
  /* Where a file was taken from, kept on its record as `from`: a file of
     this computer {k:'file', name, mod, size} (name, last-modified time
     and size when taken), or a notebook's figure {k:'nb', ref, page,
     title, nbpath, nbtitle, mod, sig}, where `page` is the figure's place
     in a pager and `sig` a short hash of the figure as it was. Pure;
     Python's project_file_from keeps the same. A string over 300 units
     drops that one field (never cut short); a `from` without what it
     needs is dropped whole. */
  function projFromNorm(raw){
    if(!raw||typeof raw!=='object'||Array.isArray(raw)) return null;
    var k=raw.k;
    if(k!=='file'&&k!=='nb') return null;
    var o={k:k};
    (k==='file'?['name']:['ref','title','nbpath','nbtitle']).forEach(function(x){
      var v=raw[x];
      if(typeof v==='string'&&v.length>0&&v.length<=300) o[x]=v;
    });
    if(k==='file'&&!o.name) return null;
    if(k==='nb'&&!(o.ref&&o.ref.indexOf('::')>=0)) return null;
    (k==='file'?['mod','size']:['mod']).forEach(function(x){
      var v=raw[x];
      if(typeof v==='number'&&isFinite(v)&&v>=0) o[x]=Math.floor(v+0.5);
    });
    if(k==='nb'){
      var p=raw.page;
      if(typeof p==='number'&&isFinite(p)&&Math.floor(p)===p&&p>=0&&p<=99) o.page=p;
      if(typeof raw.sig==='string'&&/^[a-z0-9]{1,16}$/.test(raw.sig)) o.sig=raw.sig;
    }
    return o;
  }
  /* The tree as data, pure so a test can run what ships. `b` is the
     project's record; o.kindOf(deck) gives a member's kind, o.here(deck)
     whether it is in this browser, o.shut {path:1} the folded folders,
     o.open {key:1} the open tabs, o.cur the key on screen, o.q a
     lower-case filter. Folders come first by name, then photo albums,
     then files by name. With o.albOpen {id:1} (the tree's) an album has a
     fold, and an open one's pictures follow it. All images and All
     references are not files: they are the buttons under the tree
     (#pjt-all). */
  function projTreeModel(b,o){
    o=o||{};
    var shut=o.shut||{},open=o.open||{},q=o.q||'';
    var kids={},dirs={'':1};
    function ensure(p){
      while(p&&!dirs[p]){dirs[p]=1;p=projParent(p);}
    }
    (b.dirs||[]).forEach(ensure);
    /* a photo album sits among the folders of the folder it is in */
    var albs={};
    (b.albums||[]).forEach(function(a){
      var at=a.loc||'';
      ensure(at);
      (albs[at]||(albs[at]=[])).push(a);
    });
    function put(dir,item){ensure(dir);(kids[dir]||(kids[dir]=[])).push(item);}
    (b.members||[]).forEach(function(m){
      var kind=o.kindOf?o.kindOf(m.deck):'';
      put(m.loc||'',{k:'deck',key:'d:'+m.deck,deck:m.deck,
        name:binderShort(b.name,m),kind:kind||'',own:!!m.own,ro:!!m.ro,
        missing:o.here?!o.here(m.deck):false});
    });
    /* `src`: the kind of source a file is tied to ('file', 'nb'), so a row
       can show it without reading the record again */
    (b.files||[]).forEach(function(f){
      put(projParent(f.path),{k:'file',key:'f:'+f.id,id:f.id,path:f.path,
        name:projBase(f.path),kind:projKindOf(f),src:(f.from&&f.from.k)||''});
    });
    function match(it){return !q||it.name.toLowerCase().indexOf(q)>=0;}
    /* does anything under `p` match the filter? */
    function any(p){
      if((kids[p]||[]).some(match)||(albs[p]||[]).some(match)) return true;
      return Object.keys(dirs).some(function(d){
        return d&&projParent(d)===p&&(match({name:projBase(d)})||any(d));});
    }
    var rows=[];
    function walk(p,depth){
      var sub=Object.keys(dirs).filter(function(d){
        return d&&projParent(d)===p;}).sort(nameCmp);
      sub.forEach(function(d){
        if(q&&!match({name:projBase(d)})&&!any(d)) return;
        var n=(kids[d]||[]).length+(albs[d]||[]).length
          +Object.keys(dirs).filter(function(x){
            return x&&projParent(x)===d;}).length;
        var isShut=!q&&!!shut[d];
        rows.push({k:'dir',key:'p:'+d,path:d,name:projBase(d),depth:depth,
          shut:isShut,n:n});
        if(!isShut) walk(d,depth+1);
      });
      (albs[p]||[]).slice().sort(function(a,c){return nameCmp(a.name,c.name);})
        .forEach(function(a){
          if(!match(a)) return;
          var r={k:'album',key:'a:'+a.id,id:a.id,name:a.name,depth:depth,
            n:a.pics.length,open:!!open['a:'+a.id],cur:o.cur==='a:'+a.id};
          rows.push(r);
          if(!o.albOpen||q||!a.pics.length) return;
          r.fold=!!o.albOpen[a.id];
          /* its pictures, each a second row of the file it is */
          if(r.fold) a.pics.forEach(function(id){
            var f=(b.files||[]).filter(function(x){return x.id===id;})[0];
            if(f) rows.push({k:'file',key:'a:'+a.id+'/'+id,id:id,
              path:f.path,name:projBase(f.path),kind:projKindOf(f),
              src:(f.from&&f.from.k)||'',depth:depth+1,
              open:!!open['f:'+id],cur:o.cur==='f:'+id});
          });
        });
      (kids[p]||[]).slice().sort(function(a,c){return nameCmp(a.name,c.name);})
        .forEach(function(it){
          if(!match(it)) return;
          var r=Object.assign({},it);
          r.depth=depth;r.open=!!open[it.key];r.cur=o.cur===it.key;
          rows.push(r);
        });
    }
    walk('',0);
    return rows;
  }
  /* a name not taken in that folder: "map.png", "map 2.png", ... */
  function projFreePath(b,path,except){
    var taken={};
    (b.files||[]).forEach(function(f){
      if(f.id!==except) taken[f.path.toLowerCase()]=1;});
    (b.dirs||[]).forEach(function(d){taken[d.toLowerCase()]=1;});
    var dir=projParent(path),base=projBase(path),e=projExt(base),
      stem=e?base.slice(0,-(e.length+1)):base,k=2,nm;
    /* the number and the ending fit in the eighty characters a name has
       (projPathNorm): cut off again, two files would share one path and
       the record would keep one */
    function at(n){
      var end=n+(e?'.'+e:'');
      return projJoin(dir,stem.slice(0,80-end.length)+end);
    }
    if(base.length>80) path=at('');
    if(!taken[path.toLowerCase()]) return path;
    do{nm=at(' '+k);k++;}
    while(taken[nm.toLowerCase()]);
    return nm;
  }
  function projNewId(){
    return 'f'+Date.now().toString(36)+Math.random().toString(36).slice(2,7);
  }
  /* in the same units as a presentation's size (partFmtBytes), so one
     column of the File control reads one way */
  function projSizeWords(n){
    n=+n||0;
    return n>=1048576?(n/1048576).toFixed(1)+' MB'
      :n>=1024?Math.round(n/1024)+' KB':n+' B';
  }

  /* ---- The project on screen, and its record --------------------------- */
  function projOn(){
    return (typeof binderOn==='function')?binderOn():'';
  }
  /* The project the file on screen is kept in, open in the project or by
     itself: its pictures, references and brand kits reach the file either
     way. Tabs, panes and pages are projOn's. A project found is looked up
     again only once the file is out of it; none found is kept a second,
     since a page of citations asks once for each. */
  var projMineMemo={nm:'',bn:'',at:0};
  function projMine(){
    var bn=projOn(),nm=(pres&&pres.name)||'',m=projMineMemo;
    if(bn||!nm) return bn;
    if(m.nm===nm&&(m.bn?((presFacts(m.bn)||{}).own||[]).indexOf(nm)>=0
      :Date.now()-m.at<1000)) return m.bn;
    projMineMemo={nm:nm,bn:binderOwnOf(nm),at:Date.now()};
    return projMineMemo.bn;
  }
  /* ...and that project only while the file is open by itself */
  function projAlone(){return projOn()?'':projMine();}
  /* ---- The project's name, beside Save ----
     A project's file open by itself has none of the project's tabs or
     panes: this button says which project it is in, and opens the project
     with the file still on screen. Hidden in the project, where the tabs
     say it, and on a file of no project. */
  function projNameSync(){
    var b=$('#qat-proj'); if(!b) return;
    var nm=(pres&&pres.name)||'',ps=projOn()||!nm?[]:folderOf(nm),
      own=ps.length?projMine():'';
    if(own) ps=[own].concat(ps.filter(function(p){return p!==own;}));
    var key=ps.join('\n');
    if(b.dataset.projects===key) return;
    b.dataset.projects=key;
    b.hidden=!ps.length;
    if(ps.length){
      b.querySelector('.qat-proj-n').textContent=ps[0]
        +(ps.length>1?' +'+(ps.length-1):'');
      b.title='Open the project “'+ps[0]+'”';
      b.setAttribute('aria-label',b.title);
    }
    /* the row has one more thing to fit, or one fewer */
    if(typeof fitTabStrip==='function') requestAnimationFrame(fitTabStrip);
  }
  function projNameOpen(){
    var b=$('#qat-proj'),bn=((b&&b.dataset.projects)||'').split('\n')[0];
    if(bn&&pres) folderOpenNamed(bn,pres.name);
  }
  function projRec(bn){return bn?binderRec(bn):null;}
  function projFile(bn,id){
    var b=projRec(bn);
    return b?((b.files||[]).filter(function(f){return f.id===id;})[0]||null):null;
  }
  /* a change to the project's own folders and files -- the record's one
     writer (binderEdit) does the rest: the tree, the page, the disk */
  function projEdit(bn,fn){
    if(typeof folderOweFiles==='function') folderOweFiles(bn);
    return binderEdit(bn,function(b){
      b.files=b.files||[];b.dirs=b.dirs||[];
      return fn(b);
    });
  }
  /* A file whose bytes or place changed here, which a project kept on disk
     writes next time (folderWriteFiles writes only these, never over a
     file changed outside since it was read). */
  function projDirty(bn,id){
    if(!bn||!id||typeof folderFilesDirty==='undefined') return;
    (folderFilesDirty[bn]||(folderFilesDirty[bn]={}))[id]=1;
  }
  /* Project `bn`'s record goes from `was` to `now` all at once (its file
     opened in its place, an undo). A file is written again in the folder
     when its words are others, or when another file had its place there;
     one with nothing at its place is written anyway. */
  function projDirtyBy(bn,was,now){
    var at={};
    ((was&&was.files)||[]).forEach(function(f){at[f.path]=f;});
    ((now&&now.files)||[]).forEach(function(f){
      var w=at[f.path];
      if(w&&(w.id!==f.id||(w.text||'')!==(f.text||''))) projDirty(bn,f.id);});
  }

  /* ---- A picture's bytes, kept in this browser's store by its id -------- */
  var projBlobs={};
  function projBlobKey(id){return 'pfile:'+SCOPE+':'+id;}
  /* `o.noCache`: an upload of many pictures is not held in memory as well
     as in the store */
  function projBlobPut(id,data,o){
    if(o&&o.noCache) delete projBlobs[id]; else projBlobs[id]=data;
    return idbPut(projBlobKey(id),data).then(function(){
      /* another window drawing it reads it again */
      if(typeof winPost==='function') winPost({t:'blob',id:id});
    },function(e){
      toast('This browser would not keep the picture: '+((e&&e.message)||e),8000);
      throw e;
    });
  }
  function projBlobGet(id){
    if(projBlobs[id]) return Promise.resolve(projBlobs[id]);
    return idbGet(projBlobKey(id)).then(function(v){
      if(typeof v==='string') projBlobs[id]=v;
      return typeof v==='string'?v:'';
    }).catch(function(){return '';});
  }
  /* bytes that came in with the record (a download, a folder on disk)
     go into the store, and out of the record */
  function projAbsorb(bn){
    var b=projRec(bn);
    if(!b) return Promise.resolve();
    var carry=(b.files||[]).filter(function(f){return f.data;});
    if(!carry.length) return Promise.resolve();
    return Promise.all(carry.map(function(f){
      return projBlobPut(f.id,f.data).catch(function(){});
    })).then(function(){
      projEdit(bn,function(r){
        r.files.forEach(function(f){delete f.data;});});
      /* the files that name those pictures get them back */
      return projHydrate(bn);
    });
  }

  /* ---- A project's files, carried and on disk ---------------------------
     In one downloaded file a picture rides as `data` (projAbsorb takes it
     back into the store); in the project's folder on disk every file is
     a real file at its path (images/map.png beside group.junoview.html),
     so the folder is the project, as Overleaf's download is. */
  function projFilesCarry(b){
    var fs=(b&&b.files)||[];
    return Promise.all(fs.map(function(f){
      var o={id:f.id,path:f.path,type:f.type};
      ['size','w','h','text','lbl'].forEach(function(k){
        if(f[k]!=null) o[k]=f[k];});
      if(f.from) o.from=deep(f.from);
      if(projKindOf(f)!=='image') return Promise.resolve(o);
      return projBlobGet(f.id).then(function(d){if(d) o.data=d;return o;});
    }));
  }
  function projDataBlob(data){
    var m=/^data:([^;,]*)(;base64)?,(.*)$/.exec(String(data||''));
    if(!m) return new Blob([]);
    if(!m[2]) return new Blob([decodeURIComponent(m[3])],{type:m[1]});
    var bin=atob(m[3]),u=new Uint8Array(bin.length);
    for(var i=0;i<bin.length;i++) u[i]=bin.charCodeAt(i);
    return new Blob([u],{type:m[1]});
  }
  /* the directory at `path` under `dh`, made as needed */
  function projDirAt(dh,path,make){
    var segs=path?path.split('/'):[];
    return segs.reduce(function(p,seg){
      return p.then(function(h){return h.getDirectoryHandle(seg,{create:!!make});});
    },Promise.resolve(dh));
  }
  /* Only what changed here is written. A file is written when it changed
     here (folderFilesDirty, 57w projDirty) or is not on disk at its path
     yet. A file changed both here and on disk since it was last read or
     written (its time:size against folderStampsAll) keeps the disk copy,
     which is read in instead. A picture whose bytes are not in this
     browser is skipped and reported, and its old file is left where it
     was. Every file written is stamped again. `out`: {skip:{id:1},
     stamps:{path:stamp}, moved:{id:path}} for folderWriteAll. Resolves to
     the number written.
     A file renamed or moved here onto a name that a file the project does
     not know already has on disk is saved under a free name instead
     (out.moved, and the record follows); otherwise the group file would
     name the other file as the project's and the sweep would delete it.
     Changed files come off the list only once written: a failed write
     puts back what it did not reach. */
  function folderWriteFiles(b,dh,before,nm,out){
    out=out||{};out.skip=out.skip||{};out.stamps=out.stamps||{};
    out.moved=out.moved||{};
    var n=0,dirty=(nm&&folderFilesDirty[nm])||{},tracked={},oldPath={},done={};
    /* taken off now, so a change made while this write runs is marked
       afresh; what this write does not get to goes back if it fails */
    if(nm) delete folderFilesDirty[nm];
    var stamps=(nm&&typeof folderStampsAll==='function'&&folderStampsAll()[nm])||{};
    ((before&&before.files)||[]).forEach(function(o){
      if(!o||!o.path) return;
      tracked[o.path]=1;
      if(o.id) oldPath[o.id]=o.path;
    });
    /* its own file on disk, under a name that differs only in capitals,
       where the disk takes the two for the same */
    function recased(f){
      var was=oldPath[f.id];
      if(!was||was===f.path||was.toLowerCase()!==f.path.toLowerCase())
        return Promise.resolve(false);
      return folderTwo(dh,was,f.path).then(function(two){return !two;});
    }
    var taken={files:((b&&b.files)||[]).map(function(f){return {id:f.id,path:f.path};}),
      dirs:((b&&b.dirs)||[]).slice()};
    var said=[];
    function again(id){
      if(!nm) return;
      (folderFilesDirty[nm]||(folderFilesDirty[nm]={}))[id]=1;
    }
    function stampOf(fh){
      return fh.getFile().then(function(file){
        return (+file.lastModified||0)+':'+(+file.size||0);
      },function(){return '';});
    }
    /* a picture's bytes: the store's, else its file before a move */
    function bytes(f){
      if(projKindOf(f)!=='image') return Promise.resolve(f.text||'');
      return projBlobGet(f.id).then(function(d){
        if(d) return projDataBlob(d);
        var was=oldPath[f.id];
        if(!was||was===f.path) return null;
        return projDiskEntry(dh,was).then(function(fh){
          return fh?fh.getFile():null;});
      });
    }
    /* file `f` written at `path` (`fh`: what is there now) */
    function put(f,path,fh){
      var had=stamps[path]||(tracked[path]?'':stamps[oldPath[f.id]]);
      var go=fh&&had?stampOf(fh).then(function(st){
        if(!st||st===had) return true;
        /* changed on disk since: the disk copy is kept */
        out.stamps[path]=st;done[f.id]=1;
        return fh.getFile().then(function(file){
          return folderDiskWins(nm,f,file);}).then(function(){return false;});
      }):Promise.resolve(true);
      return go.then(function(write){
        if(!write) return;
        return bytes(f).then(function(x){
          if(x==null){
            out.skip[f.id]=1;again(f.id);done[f.id]=1;
            said.push(f.path+' was not saved: its picture is not in this '
              +'browser yet');
            return;
          }
          return folderWriteTracked(dh,path,x,tracked[path]||!!fh)
            .then(function(wh){
              n++;done[f.id]=1;
              return wh?stampOf(wh).then(function(st){
                if(st) out.stamps[path]=st;}):null;
            });
        });
      });
    }
    return ((b&&b.files)||[]).reduce(function(p,f){
      return p.then(function(){
        return projDiskEntry(dh,f.path).then(function(fh){
          if(fh&&!dirty[f.id]) return;
          return (fh&&!tracked[f.path]?recased(f):Promise.resolve(true))
            .then(function(mine){return place(f,fh,mine);});
        });
      });
    },Promise.resolve()).then(function(){
      follow();
      /* the folders, even empty ones, are folders on disk too */
      return ((b&&b.dirs)||[]).reduce(function(p,d){
        return p.then(function(){
          return projDirAt(dh,d,true);});
      },Promise.resolve());
    }).then(function(){
      if(said.length) toast(said.slice(0,3).join('. ')
        +(said.length>3?' (and '+(said.length-3)+' more)':''),9000);
      return n;
    },function(e){
      follow();
      /* what this write did not get to is still owed */
      Object.keys(dirty).forEach(function(id){if(!done[id]) again(id);});
      throw e;
    });
    /* `fh`: the file at its path now; `mine`: it is this very file */
    function place(f,fh,mine){
      if(!fh||mine) return put(f,f.path,fh);
      /* a file the project does not know has that name on disk: a name
         free on disk and in the record */
      return projDiskFree(taken,f.path,dh,null).then(function(at){
        var to=at&&at.path;
        if(!to||to.toLowerCase()===f.path.toLowerCase()){
          out.skip[f.id]=1;again(f.id);done[f.id]=1;
          said.push(f.path+' is already in the project’s folder on '
            +'disk and was not written over');
          return;
        }
        taken.files.push({id:f.id,path:to});
        out.moved[f.id]=to;
        said.push(f.path+' was already on disk, so the project’s file was '
          +'saved as '+to);
        return put(f,to,null);
      });
    }
    /* the record names the free names taken (once) */
    function follow(){
      var mv=out.moved,ids=Object.keys(mv).filter(function(id){return done[id];});
      if(!nm||!ids.length||out.followed) return;
      out.followed=1;
      projEdit(nm,function(r){
        r.files.forEach(function(x){if(ids.indexOf(x.id)>=0) x.path=mv[x.id];});});
    }
  }
  /* a file changed on disk outside Junoview while it was changed here
     too: the disk's is kept -- read into the project, and every use of a
     picture takes it */
  function folderDiskWins(nm,f,file){
    toast(f.path+' changed on disk. The copy on disk was kept',8000);
    if(projKindOf(f)!=='image'&&file.size>PROJ_TEXT_MAX) return Promise.resolve();
    if(projKindOf(f)!=='image'){
      return file.text().then(function(t){
        projEdit(nm,function(r){
          r.files.forEach(function(x){if(x.id===f.id){x.text=t;x.size=t.length;}});});
        projBibMemo=null;
        if(projPageKey==='f:'+f.id){projPageNoKeep=true;projPageDraw();}
      }).catch(function(){});
    }
    return projReadData(file).then(function(d){
      return projBlobPut(f.id,d).then(function(){
        return projImageDims(d);
      }).then(function(wh){
        projEdit(nm,function(r){
          r.files.forEach(function(x){
            if(x.id!==f.id) return;
            x.size=file.size||x.size;
            if(wh.w){x.w=wh.w;x.h=wh.h;}
          });
        });
        return projRefreshUses(nm,f.id,true);
      });
    }).catch(function(){});
  }
  /* each file the group file names, read from its path, all at once: a
     text file's words as `text`; a picture only its size -- its bytes
     come after the project is on screen (folderImagesSoon) */
  function folderReadFiles(rec,dh){
    var fs=Array.isArray(rec.files)?rec.files:[];
    return Promise.all(fs.map(function(f){
      var path=projPathNorm(f&&f.path);
      if(!path) return null;
      return projDirAt(dh,projParent(path),false).then(function(sd){
        return sd.getFileHandle(projBase(path));
      }).then(function(fh){return fh.getFile();}).then(function(file){
        if(projKindOf(f)==='image'){f.size=file.size;return null;}
        return file.text().then(function(t){f.text=t;f.size=t.length;});
      }).catch(function(){});
    }));
  }
  /* A project's pictures are read from its folder after the project is on
     screen: those not in the store yet, and those whose file changed
     (`changed`, paths). Then it is redrawn. */
  /* resolves to the ids it read in ([] for none) */
  function folderImagesSoon(bn,dh,changed){
    var b=projRec(bn);
    var imgs=((b&&b.files)||[]).filter(function(f){
      return projKindOf(f)==='image';});
    if(!imgs.length||!dh) return Promise.resolve([]);
    return Promise.all(imgs.map(function(f){
      return projBlobGet(f.id).then(function(have){
        if(have&&!(changed&&changed[f.path])) return 0;
        var path=projPathNorm(f.path);
        if(!path) return 0;
        return projDirAt(dh,projParent(path),false).then(function(sd){
          return sd.getFileHandle(projBase(path));
        }).then(function(fh){return fh.getFile();}).then(projReadData)
          .then(function(d){
            if(!d||d===have) return 0;
            return projBlobPut(f.id,d).then(function(){return f.id;});
          });
      }).catch(function(){return 0;});
    })).then(function(ns){
      var ids=ns.filter(Boolean);
      if(!ids.length) return ids;
      if($('#deck-folder')) folderPageDraw();
      var ae=document.activeElement;
      if(pres&&!deckEl.hidden&&!(ae&&ae.isContentEditable)) renderSlide();
      return ids;
    });
  }

  /* ---- The open tabs of each project -----------------------------------
     Kept per project in this browser: 'd:'+a member, 'f:'+a file's id,
     'g:images' the list, 'a:'+id a photo album (57y2), 'n:'+id+':'+page a
     note opened as a page (59f2 jnTabKey). */
  var PROJ_TABS_KEY=PFX+'proj-tabs';
  function projTabsAll(){
    var o=null;
    try{o=JSON.parse(lsGet(PROJ_TABS_KEY)||'null');}catch(e){o=null;}
    return (o&&typeof o==='object'&&!Array.isArray(o))?o:{};
  }
  function projTabKeyOk(b,k){
    if(k==='g:images') return true;
    if(k.indexOf('a:')===0) return (b.albums||[]).some(function(a){
      return a.id===k.slice(2);});
    if(k.indexOf('d:')===0) return b.members.some(function(m){
      return m.deck===k.slice(2)&&binderMemberHere(m.deck)
        &&!(typeof folderIsOne==='function'&&folderIsOne(m.deck));});
    if(k.indexOf('f:')===0) return (b.files||[]).some(function(f){
      return f.id===k.slice(2);});
    if(k.indexOf('n:')===0){
      var np=jnTabParse(k);
      return !!np&&!!jnTabNote(k)&&b.members.some(function(m){
        return m.deck===np.page;});
    }
    return false;
  }
  /* the list as kept: a file made a moment ago may not be saved yet,
     so adding or closing a tab never drops a key the record cannot
     vouch for at this instant */
  function projTabsRaw(bn,b){
    var raw=projTabsAll()[bn];
    if(!Array.isArray(raw)){
      /* the first time: the file shown last */
      var at=binderAt(bn)||(b&&b.at);
      raw=at?['d:'+at]:[];
    }
    var seen={};
    return raw.filter(function(k){
      if(typeof k!=='string'||seen[k]) return false;
      seen[k]=1;return true;
    });
  }
  function projTabs(bn){
    var b=projRec(bn);
    if(!b) return [];
    return projTabsRaw(bn,b).filter(function(k){return projTabKeyOk(b,k);});
  }
  function projTabsSet(bn,list){
    var o=projTabsAll();
    o[bn]=list;
    lsSet(PROJ_TABS_KEY,JSON.stringify(o),true);
    if(typeof shtRender==='function') setTimeout(function(){
      shtWas='';shtRender();},0);
  }
  /* the project's tabs in the order they were put in along the top; `keys`
     are that strip's own (projTabPres) */
  APP.projTabsOrder=function(bn,keys){
    var b=projRec(bn);
    if(!b) return;
    var raw=projTabsRaw(bn,b),at=[],mine=[];
    raw.forEach(function(k,i){
      var j=keys.indexOf('pres:'+projTabPres(bn,k));
      if(j>=0){at.push(i);mine.push([j,k]);}
    });
    mine.sort(function(x,y){return x[0]-y[0];});
    if(!at.some(function(i,n){return raw[i]!==mine[n][1];})) return;
    at.forEach(function(i,n){raw[i]=mine[n][1];});
    projTabsSet(bn,raw);
  };
  function projTabAdd(bn,key){
    var t=projTabsRaw(bn,projRec(bn));
    /* the first list is made from the file shown last, which changes
       with the next file opened: it is kept as soon as there is one */
    var kept=Array.isArray(projTabsAll()[bn]);
    if(t.indexOf(key)>=0&&kept) return false;
    if(t.indexOf(key)<0) t.push(key);
    projTabsSet(bn,t);
    return true;
  }
  /* the files of project `b` that are open by themselves, in the order
     they were opened */
  function projLoose(b){
    var of={};
    b.members.forEach(function(m){of[m.deck]=1;});
    return rawOpenNames().filter(function(n){
      return of[n]&&binderMemberHere(n)&&!folderIsOne(n);});
  }
  /* The tabs a project opens with from outside: those it has, when it is
     open already, then its files open by themselves. null when that is
     none: it opens with nothing open. */
  function projTabsNow(bn){
    var b=projRec(bn);
    if(!b) return null;
    var on=rawOpenNames().indexOf(bn)>=0,t=on?projTabsRaw(bn,b):[];
    projLoose(b).forEach(function(n){
      if(t.indexOf('d:'+n)<0) t.push('d:'+n);});
    return on||t.length?t:null;
  }
  /* A project opened from outside (Home, the library, its tab, a file, a
     folder) is seen on File control, with those tabs. */
  function projOpenOn(bn,member){
    var tabs=member?null:projTabsNow(bn);
    binderOpen(bn,member);
    if(!member) folderPageSoon(bn,tabs?'back':false,tabs);
  }
  /* A project opened takes its files that are open by themselves in as
     tabs of its own: beside it they would be shown nowhere. One of the
     project's own is then no longer open by itself. */
  function projTabsTake(bn){
    var b=projRec(bn),loose=b?projLoose(b):[];
    if(!loose.length) return;
    var kept=Array.isArray(projTabsAll()[bn]),t=kept?projTabsRaw(bn,b):[];
    loose.forEach(function(n){
      if(t.indexOf('d:'+n)<0) t.push('d:'+n);
      if(b.members.some(function(m){return m.deck===n&&m.own;}))
        binderTabDrop(n);
    });
    projTabsSet(bn,t);
  }
  /* a file or a project renamed (binderRenamed): the tabs open for it,
     and a renamed project's folded folders, follow the new name */
  function projRenamed(old,nm){
    if(!old||!nm||old===nm) return;
    if(APP&&APP.routeRenamed) APP.routeRenamed(old,nm);
    if(APP&&APP.tabsProjectRenamed) APP.tabsProjectRenamed(old,nm);
    if(projPageBn===old) projPageBn=nm;
    projUpWas='';projUpSync();
    var colors={};
    try{colors=JSON.parse(lsGet('junoview:tab-colors')||'{}');}catch(e){}
    if(colors&&typeof colors==='object'){
      Object.keys(colors).forEach(function(k){
        var parts=k.split('\u0001');
        if(parts.length!==2) return;
        if(parts[0]===old) parts[0]=nm;
        if(parts[1]==='d:'+old) parts[1]='d:'+nm;
        var next=parts.join('\u0001');
        if(next!==k){colors[next]=colors[k];delete colors[k];}
      });
      lsSet('junoview:tab-colors',JSON.stringify(colors),true);
    }
    var o=projTabsAll(),hit=false;
    if(o[old]){o[nm]=o[old];delete o[old];hit=true;}
    Object.keys(o).forEach(function(bn){
      if(!Array.isArray(o[bn])) return;
      o[bn]=o[bn].map(function(k){
        if(k==='d:'+old){hit=true;return 'd:'+nm;}
        var np=k.indexOf('n:')===0?jnTabParse(k):null;
        if(np&&np.page===old){hit=true;return jnTabKey(nm,np.id);}
        return k;
      });
    });
    if(hit) lsSet(PROJ_TABS_KEY,JSON.stringify(o),true);
    var sh=null;
    try{sh=JSON.parse(lsGet(PJT_SHUT_KEY)||'{}');}catch(e){sh=null;}
    if(sh&&typeof sh==='object'&&sh[old]){
      sh[nm]=sh[old];delete sh[old];
      lsSet(PJT_SHUT_KEY,JSON.stringify(sh),true);
    }
    var af=albFoldsAll();
    if(af[old]){
      af[nm]=af[old];delete af[old];
      lsSet(ALB_FOLD_KEY,JSON.stringify(af),true);
    }
    if(pjtSel==='d:'+old) pjtSel='d:'+nm;
  }
  function projTabsSig(){
    return projOn()?(lsGet(PROJ_TABS_KEY)||'')+'\u0001'+projPageKey
      +'\u0001'+projUp():'';
  }
  /* the deck names of the open tabs, for the strip (presentationTabNames) */
  function projTabDecks(bn){
    var out=projTabs(bn).filter(function(k){return k.indexOf('d:')===0;})
      .map(function(k){return k.slice(2);});
    /* the file on screen is a tab -- but not one only loaded under a page
       of the project's (File control with every tab closed, a picture) */
    if(pres&&pres.name&&out.indexOf(pres.name)<0&&!projPageKey)
      out.push(pres.name);
    return out;
  }
  /* the key on screen */
  function projCurKey(){
    return projPageKey||(pres&&pres.name?'d:'+pres.name:'');
  }
  /* a tab brought forward: a file to the editor, a page into the slide's
     place */
  function projTabShow(bn,key){
    if(!bn||!key) return;
    if(projFileDoor(bn,key)) return;
    /* in the project's show (57z2): what is read leaves the file's show
       it would open in, and what is played is played */
    var show=typeof pjShowOn==='function'&&pjShowOn();
    if(show) pjShowRest(key);
    /* (read, a file or a note is a page drawn from it, not opened) */
    if(show&&pjShowReads(key)){
      projPageOpen(bn,key);
      pjShowLaid();
      return;
    }
    /* a note: its page opens, and the note on it as a page */
    if(key.indexOf('n:')===0){
      jnTabShow(key);
      return;
    }
    projTabAdd(bn,key);
    if(key.indexOf('d:')===0){
      var deck=key.slice(2);
      if(jnPgNow) jnPgNow.close();
      /* (File control first: closed over no page of the project's, it
         draws the file loaded behind it, which would get a tab) */
      if(typeof folderPageClose==='function'&&$('#deck-folder')) folderPageClose();
      if(projPageKey) projPageClose(true);
      if(binderCtx&&binderCtx.name===bn&&!deckEl.hidden)
        binderShow(deck,show?pjShowFrom(deck):undefined);
      else binderOpen(bn,deck);
      renderPresTabs();
      if(projJustMade===deck){
        projJustMade='';
        if(isLogbook()&&typeof lbCaretStart==='function') lbCaretStart();
      }
      if(show) pjShowPlay();
      return;
    }
    projPageOpen(bn,key);
  }
  /* a tab closed: the one beside it comes forward, or -- the last one
     gone -- the page that says how to open one */
  /* `stay`: File control's eye -- the tab goes, the page stays up */
  function projTabClose(bn,key,stay){
    var t=projTabs(bn),i=t.indexOf(key);
    if(i<0) return;
    /* a note's tab: the note goes back to its board, which is a tab (read
       in the project's show, it is a page like any other) */
    if(key.indexOf('n:')===0&&projPageKey!==key){
      if(!stay&&jnTabCur()===key) jnPgNow.close();
      projTabsSet(bn,projTabsRaw(bn,projRec(bn)).filter(function(k){
        return k!==key;}));
      renderPresTabs();
      return;
    }
    var onScreen=!stay&&projCurKey()===key;
    t.splice(i,1);
    var next=onScreen?(t[Math.min(i,t.length-1)]||''):'';
    /* In the project's show (57v) a file being played leaves its show
       before its tab goes, unless the next file is played in its place:
       left afterwards, the editor would open on the file and its tab
       would come back (projSync). */
    if(onScreen&&typeof pjShowRest==='function') pjShowRest(next);
    projTabsSet(bn,projTabsRaw(bn,projRec(bn)).filter(function(k){
      return k!==key;}));
    if(typeof APP!=='undefined'&&APP.tabsForget)
      APP.tabsForget('pres:'+projTabPres(bn,key));
    if(!onScreen) renderPresTabs();
    else if(next) projTabShow(bn,next);
    else projPageOpen(bn,'empty');
    /* after the file beside it has come forward, which keeps them */
    if(key.indexOf('d:')===0) histForget(key.slice(2));
  }
  /* Files of project `bn` going (`gone`, by name; `act` deletes them or
     takes them out). With the one on screen among them the project is left
     on File control, with the tabs it had: another of its files is loaded
     under the page, with no tab, since deleting the one on screen would
     load whichever file came first, in the project or not. */
  function projFilesGo(bn,gone,act){
    var b=projRec(bn);
    if(!b||deckEl.hidden||!pres||gone.indexOf(pres.name)<0
       ||binderOn()!==bn){act();return;}
    var tabs=projTabsRaw(bn,b).filter(function(k){
      return k.indexOf('d:')!==0||gone.indexOf(k.slice(2))<0;});
    var nx=b.members.filter(function(m){
      return gone.indexOf(m.deck)<0&&binderMemberHere(m.deck)
        &&!folderIsOne(m.deck);})[0];
    flushTextEdits();flushDraftWrite();
    if(nx) binderShow(nx.deck);
    else {
      pres=defaultPres();pres.name=binderFreeName(pres.name);
      source='auto';histReset();cur=0;activePane=-1;status();refresh();
    }
    act();
    if(nx) projTabsSet(bn,tabs);
    else {
      /* (the empty presentation under the page is never kept) */
      cancelDraftWrite();
      projEmptyHand(bn);projTabsSet(bn,tabs);
    }
    projEmptyOpen(bn);
    if($('#deck-folder')) folderPageDraw();
  }
  /* The project closed from inside it, by its chip's × (app.js tgHead),
     as its own tab's × closes it from Home: the file on screen is let go
     first, and asked about if it has changes nothing has kept. */
  function projClose(bn){
    var cur=pres&&pres.name;
    var go=(cur&&!deckEl.hidden&&typeof closeGuard==='function')
      ?closeGuard(cur):Promise.resolve(true);
    go.then(function(ok){
      if(!ok) return;
      if(typeof flushTextEdits==='function') flushTextEdits();
      if($('#deck-folder')) folderPageClose();
      if(projPageKey) projPageClose(true);
      if(!deckEl.hidden) closeDeck();
      closeOpenPresentation(bn);
      if(binderCtx&&binderCtx.name===bn) binderCtx=null;
      renderPresTabs();
      if(APP.goHome) APP.goHome(true);
    });
  }
  APP.projectClose=projClose;
  /* The project renamed from its chip on the tab strip (app.js
     tgProjRename), as File control's title renames it */
  APP.projectRename=function(old,nm){
    if(!projRec(old)) return;
    var why=renamePresByName(old,nm);
    if(typeof why==='string') toast(why,6000);
    if($('#deck-folder')&&typeof folderPageDraw==='function') folderPageDraw();
  };
  /* what an asset tab is called in the strip's order (tabKeyOf reads
     data-pres); a member's tab is its deck's name, as everywhere */
  function projTabPres(bn,key){
    return key.indexOf('d:')===0?key.slice(2):'⁣'+bn+'⁣'+key;
  }
  function projTabWords(bn,key){
    if(key==='g:images') return {name:'All images',icon:bic('image'),
      tip:'See every picture in the project'};
    if(key==='empty') return {name:'',icon:bic('folder'),tip:''};
    if(key.indexOf('a:')===0){
      var al=albGet(bn,key.slice(2));
      return {name:al?al.name:'(gone)',icon:bic('album')||bic('image'),
        tip:al?('Photo album in “'+bn+'”: '+al.pics.length+' picture'
          +(al.pics.length===1?'':'s')):''};
    }
    if(key.indexOf('n:')===0){
      var nn=jnTabNote(key),np=jnTabParse(key);
      return {name:nn?jnName(nn):'(gone)',icon:kindIconOf('notes'),
        tip:np?'A note on the notes page “'+jnPageName(np.page)+'”':''};
    }
    var f=projFile(bn,key.slice(2));
    if(!f) return {name:'(gone)',icon:bic('image'),tip:''};
    var k=projKindOf(f);
    return {name:projBase(f.path),icon:k==='image'?bic('image'):k==='bib'?bic('quote'):bic('text'),
      tip:f.path+', in the project “'+bn+'”'};
  }
  /* the strip's tabs for the project's open pictures, references and
     the list -- the same two skins presItem draws, beside them */
  function projAssetTabs(host,top){
    var bn=projOn();
    if(!bn||!host||visitIs(bn)) return;
    /* Keep the project group reachable after its last file is closed. */
    if(top&&projPageKey==='empty'){
      var lead=document.createElement('div');
      lead.className='tab top-pres-tab project-empty-lead';
      lead.dataset.pres=projTabPres(bn,'empty');host.appendChild(lead);
    }
    projTabs(bn).forEach(function(key){
      if(key.indexOf('d:')===0) return;
      var w=projTabWords(bn,key),isCur=projPageKey===key||jnTabCur()===key;
      var t=document.createElement(top?'div':'button');
      if(!top) t.type='button';
      t.className=(top?'tab top-pres-tab':'pr-item ptab')+' pjt-tab'
        +(isCur?' current editing':'');
      t.dataset.pres=projTabPres(bn,key);
      t.dataset.pfile=key;
      var action=top?document.createElement('button'):t;
      if(top){
        action.type='button';action.className='top-pres-main';
        action.setAttribute('role','tab');
        action.setAttribute('aria-selected',isCur?'true':'false');
      } else t.setAttribute('role','tab');
      action.title=w.tip;
      var ic=document.createElement('span');
      ic.className=top?'tab-ico':'pr-ico';
      ic.innerHTML=w.icon;
      action.appendChild(ic);
      var lbl=document.createElement('span');lbl.className=top?'tab-t':'pr-t';
      lbl.textContent=w.name;
      action.appendChild(lbl);
      var del=document.createElement('button');
      del.type='button';del.className=top?'tab-b':'pr-del';
      del.title='Close “'+w.name+'”';
      del.setAttribute('aria-label','Close “'+w.name+'”');
      del.innerHTML=bic('exit')||'&#10005;';
      del.addEventListener('click',function(e){
        e.stopPropagation();e.preventDefault();projTabClose(bn,key);});
      if(top) t.appendChild(action);
      t.appendChild(del);
      action.addEventListener('click',function(){
        if(!isCur) projTabShow(bn,key);});
      host.appendChild(t);
    });
  }

  /* ---- Entering and leaving a project ----------------------------------
     Asked from the top of every tab build (renderPresTabs): whether a
     project's file is on screen. The body's class tells the CSS (the
     notebooks' tabs rest, the bar under the slide is the file's).
     Anything shown in a project is one of its tabs, however it was opened
     (its tab, Left and Right between files, Present all). */
  var projWas='',projPrevDeck='';
  var PROJ_TOP_KEY='junoview:project-top-tabs';
  function projTopTabsOn(){return lsGet(PROJ_TOP_KEY)!=='0';}
  function projTopTabsSet(on){
    lsSet(PROJ_TOP_KEY,on?'1':'0',true);
    document.body.classList.toggle('proj-hide-top-tabs',!on);
    if(on&&APP.tgProjectUnfold) APP.tgProjectUnfold();
    if(APP.refreshOpenTabsRow) APP.refreshOpenTabsRow();
    /* File control's tick follows the chip's arrow */
    if($('#deck-folder')&&typeof folderPageDraw==='function') folderPageDraw();
  }
  APP.projTopTabsOn=projTopTabsOn;   /* the chip's arrow, app.js */
  APP.projTopTabsSet=projTopTabsSet;

  /* the project being opened (binderOpen), for the length of that task:
     the file loaded under the page of the one being left is no tab */
  var projGoing='';
  function projSync(){
    var bn=projOn();
    var cl=document.body.classList;
    cl.toggle('proj-hide-top-tabs',!!bn&&!projTopTabsOn());
    if(cl.contains('proj-on')!==!!bn){
      cl.toggle('proj-on',!!bn);
      /* the ribbon gains or loses Project image: it fits itself again */
      setTimeout(function(){
        try{window.dispatchEvent(new Event('resize'));}catch(e){}},0);
    }
    if(bn!==projWas){
      var was=projWas;
      projWas=bn;
      if(!bn){
        if(projPageKey) projPageClose(true);
        /* the project's File control goes with it: a new file made there
           would otherwise open behind the page */
        if($('#deck-folder')&&fdpFor===was) folderPageClose();
      }
      if(bn){
        projAbsorb(bn);
        /* a project made from the file on screen (+ Add under the slide
           makes one): that file keeps its tab, before the new one */
        var rb=projRec(bn);
        if(!was&&projPrevDeck&&projPrevDeck!==(pres&&pres.name)&&rb
          &&rb.members.some(function(m){return m.deck===projPrevDeck;}))
          projTabAdd(bn,'d:'+projPrevDeck);
        if(was!==bn) pjtSel='';
      }
      dockTabsPaint();          /* Files, or File control */
    }
    if(bn&&pres&&pres.name&&!projPageKey&&(!projGoing||projGoing===bn))
      projTabAdd(bn,'d:'+pres.name);
    projPrevDeck=(pres&&!deckEl.hidden&&pres.name)||'';
    pjtPaneSync();
  }
  /* the side pane: the project's files while one is on screen, every
     presentation otherwise (57b) */
  function pjtPaneSync(){
    var bn=projOn();
    var lib=$('#pj-pres'),tree=$('#pjt');
    if(lib) lib.hidden=!!bn;
    if(tree) tree.hidden=!bn;
    var t=$('#fs-title-w');
    if(t){
      t.textContent=bn||'Files';
      t.title=bn?'Double-click to rename the project':'';
    }
    var pane=$('#filespane');
    if(pane) pane.setAttribute('aria-label',bn?('Project “'+bn+'”'):'Files');
    var n=$('#pj-pres-n');
    if(n) n.hidden=!!bn;
    /* a group of documents keeps no files */
    var grp=!!(bn&&(projRec(bn)||{}).group);
    ['#pjt-upload','#pjt-nb'].forEach(function(id){
      var e=$(id);if(e&&e.hidden!==grp) e.hidden=grp;});
    /* the Text tab's All images is the project's page */
    var vai=$('#dsg-allimages');
    if(vai&&vai.hidden!==!bn) vai.hidden=!bn;
    if(bn) pjtRender();
  }

  /* ---- The tree ---------------------------------------------------------- */
  var PJT_SHUT_KEY='junoview:project-shut';
  var pjtQ='',pjtSel='',pjtWas='',pjtDrag=null;
  function pjtShut(bn){
    var o=null;
    try{o=JSON.parse(lsGet(PJT_SHUT_KEY)||'{}');}catch(e){o=null;}
    o=(o&&typeof o==='object')?o:{};
    return (o[bn]&&typeof o[bn]==='object')?o[bn]:{};
  }
  function pjtShutSet(bn,path,on){
    var o=null;
    try{o=JSON.parse(lsGet(PJT_SHUT_KEY)||'{}');}catch(e){o=null;}
    o=(o&&typeof o==='object')?o:{};
    var m=(o[bn]&&typeof o[bn]==='object')?o[bn]:{};
    if(on) m[path]=1; else delete m[path];
    o[bn]=m;
    lsSet(PJT_SHUT_KEY,JSON.stringify(o),true);
  }
  function pjtRows(bn,all){
    var b=projRec(bn);
    if(!b) return [];
    var open={};
    projTabs(bn).forEach(function(k){open[k]=1;});
    return projTreeModel(b,{
      kindOf:function(d){var f=presFacts(d);return f?presKind(f):'';},
      here:binderMemberHere,shut:pjtShut(bn),open:open,cur:projCurKey(),
      q:all?'':pjtQ,albOpen:all?null:albFolds(bn)});
  }
  function pjtIcon(it){
    if(it.k==='dir') return bic(it.shut?'folder':'open')||bic('folder');
    if(it.k==='album') return bic('album')||bic('image');
    if(it.k==='file') return it.kind==='image'?bic('image')
      :it.kind==='bib'?bic('quote'):kitIsFile(it)?bic('brandkit')
      :tplIsFile(it)?bic('template'):bic('text');
    return (it.kind&&kindIconOf(it.kind))||bic('present');
  }
  /* what colours a row's icon (deck.css [data-kind]) */
  function pjtKind(it){
    if(it.k==='dir') return 'dir';
    if(it.k==='album') return 'image';
    if(it.k==='file') return it.kind==='image'?'image':it.kind==='bib'?'bib'
      :'file';
    return it.kind||'deck';
  }
  function pjtRow(it){
    var b=document.createElement('div');
    b.className='rp-row pjt-row pjt-'+it.k+(it.open?' is-open':'')
      +(it.cur?' is-cur':'')+(it.missing?' rp-dim':'')
      +(pjtSel===it.key?' is-sel':'');
    b.setAttribute('role','treeitem');
    b.tabIndex=-1;
    b.dataset.key=it.key;
    b.dataset.kind=pjtKind(it);
    if(it.path!=null) b.dataset.path=it.path;
    if(it.deck) b.dataset.deck=it.deck;
    b.setAttribute('aria-level',String(it.depth+1));
    b.style.paddingLeft=(8+it.depth*14)+'px';
    var chev=document.createElement('span');chev.className='rp-chev';
    if(it.k==='dir'){
      chev.textContent=it.shut?'▸':'▾';
      b.setAttribute('aria-expanded',String(!it.shut));
    }
    /* a photo album with pictures folds too, on its arrow alone: a
       double-click opens it */
    if(it.k==='album'&&it.fold!=null){
      chev.textContent=it.fold?'▾':'▸';
      b.setAttribute('aria-expanded',String(it.fold));
    }
    b.appendChild(chev);
    var ic=document.createElement('span');ic.className='rp-ic';
    ic.innerHTML=pjtIcon(it);
    b.appendChild(ic);
    var nm=document.createElement('span');nm.className='nm';
    nm.textContent=it.name||'(unnamed)';
    b.appendChild(nm);
    if(it.k==='album'){
      var an=document.createElement('span');an.className='rp-n';
      an.textContent=it.n?String(it.n):'';
      b.appendChild(an);
      b.title='Double-click to open. Drop a picture here to add it';
    } else if(it.k==='deck'){
      if(it.ro){
        var r=document.createElement('span');r.className='pj-tag';
        r.textContent='read only';b.appendChild(r);}
      if(!it.own){
        var l=document.createElement('span');l.className='pj-tag pjt-out';
        l.innerHTML=bic('link');
        l.title='Kept outside the project';
        b.appendChild(l);}
      b.title=it.missing?'This file is not in this browser'
        :(it.own?'':'Kept outside the project. ')+'Double-click to open';
    } else if(it.k==='file'){
      b.title=it.path+'. Double-click to open'+(b.dataset.kind==='image'
        ?', or drag it onto the slide':'');
      /* changed at its source since it was taken (the row holds the kind
         of source, so there is no read of the record per row) */
      if(typeof projSrcState==='function'&&projSrcState(it.id)==='changed'){
        var st=document.createElement('span');st.className='pjt-stale';
        st.title=it.src==='nb'?'The notebook has a newer version'
          :'The file on your computer is newer';
        st.setAttribute('aria-label',st.title);
        b.appendChild(st);
      }
    } else {
      var n=document.createElement('span');n.className='rp-n';
      n.textContent=it.n?String(it.n):'';
      b.appendChild(n);
      b.title='Drop files here to move them in';
    }
    return b;
  }
  function pjtRender(){
    var host=$('#pjt-list'),bn=projOn();
    if(!host||!bn) return;
    var pane=$('#filespane');
    if(!pane||pane.hidden) return;
    var rows=pjtRows(bn);
    var sig=JSON.stringify([bn,rows,pjtSel,
      typeof projSrcSig==='function'?projSrcSig():'']);
    if(sig===pjtWas&&host.firstChild) return;
    pjtWas=sig;
    var ae=document.activeElement,had=(ae&&host.contains(ae)&&ae.dataset)
      ?ae.dataset.key:'';
    var top=host.scrollTop;
    host.innerHTML='';
    rows.forEach(function(it){host.appendChild(pjtRow(it));});
    var ai=$('#pjt-all-images');
    if(ai) ai.classList.toggle('is-cur',projCurKey()==='g:images');
    if(!rows.length&&!pjtQ){
      var e=document.createElement('div');e.className='selpane-empty';
      e.textContent='Nothing in the project yet. New makes a file. Add '
        +'files brings in pictures and .bib files.';
      host.appendChild(e);
    } else if(pjtQ&&!rows.length){
      var e2=document.createElement('div');e2.className='selpane-empty';
      e2.textContent='No file matches “'+pjtQ+'”.';
      host.appendChild(e2);
    }
    host.scrollTop=top;
    var focusOn=had?pjtRowFor(had):null;
    var stop=focusOn||host.querySelector('.pjt-row.is-sel')
      ||host.querySelector('.pjt-row.is-cur')||host.querySelector('.pjt-row');
    if(stop) stop.tabIndex=0;
    if(focusOn) try{focusOn.focus({preventScroll:true});}catch(err){}
  }
  function pjtRowFor(key){
    var host=$('#pjt-list');
    return host?[].filter.call(host.querySelectorAll('.pjt-row'),function(r){
      return r.dataset.key===key;})[0]||null:null;
  }
  function pjtSelect(row,focus){
    var host=$('#pjt-list');
    if(!row||!host) return;
    if($('#deck-folder')) fdpPicked(row.dataset.key);
    else pjtSel=row.dataset.key;
    $$('.pjt-row',host).forEach(function(r){
      r.classList.toggle('is-sel',r===row);r.tabIndex=r===row?0:-1;});
    if(focus) try{row.focus({preventScroll:false});}catch(e){}
  }
  /* a row double-clicked, or Enter: a file opens as a tab; a folder folds */
  function pjtOpen(row){
    var bn=projOn(),key=row&&row.dataset.key;
    if(!bn||!key) return;
    if(key.indexOf('p:')===0){pjtFold(row);return;}
    key=pjtFileKey(key);
    /* a .bib opens in the References pane beside the file on screen, with
       its Open as a tab; with no file on screen it opens as a page, as
       other files do */
    if(pjtRefsSide()&&key.indexOf('f:')===0
       &&projKindOf(projFile(bn,key.slice(2))||{})==='bib'){
      refPaneOpen({view:'all',in:'p:'+key.slice(2)});
      return;
    }
    if(row.classList.contains('rp-dim')){
      toast('“'+row.textContent+'” is not in this browser. File control '
        +'can find it',6000);
      return;
    }
    projTabShow(bn,key);
  }
  /* is a slide on screen for the References pane to stand beside? */
  function pjtRefsSide(){
    /* not under File control, which covers the slide the pane would be
       beside */
    return !deckEl.classList.contains('pfp-open')&&!$('#deck-folder')
      &&!!stage.querySelector('.slide');
  }
  /* All references: the References pane beside the file on screen, or with
     none, the References tab (Junoview's, not one of the project's tabs) */
  function pjtRefsOpen(bn){
    if(pjtRefsSide()) refPaneOpen({view:'all',in:''});
    else if(APP&&typeof APP.refsShow==='function')
      APP.refsShow({view:'proj',proj:bn});
  }
  function pjtFold(row,want){
    var bn=projOn(),path=row.dataset.path;
    if(bn&&albIdOf(row.dataset.key)){
      albFold(bn,albIdOf(row.dataset.key),want);return;}
    if(!bn||path==null) return;
    var shut=row.getAttribute('aria-expanded')!=='false';
    if(typeof want==='boolean') shut=!want;
    pjtShutSet(bn,path,shut);
    pjtRender();
  }
  /* the folder a new thing goes into: the selected folder, or the folder
     of the selected file, or the top */
  function pjtHereDir(){
    var k=pjtSel||'',bn=projOn(),b=projRec(bn);
    /* (a folder deleted, or taken back by Undo, is no place) */
    if(b&&k.indexOf('p:')===0&&projDirsAll(b).indexOf(k.slice(2))>=0)
      return k.slice(2);
    /* (File control's Large icons show one folder at a time: that one,
       whether or not the Files panel lists the selected file) */
    var shown=$('#deck-folder .fdp-icons .fdp-ig');
    if(shown) return shown.dataset.path||'';
    /* the file's row, in File control's list or the panel */
    if(!$$('#deck-folder .fdp-files>[data-key]').some(function(r){
      return r.dataset.key===k;})&&!pjtRowFor(k)) return '';
    if(k.indexOf('f:')===0){
      var f=projFile(bn,k.slice(2));return f?projParent(f.path):'';}
    if(k.indexOf('d:')===0&&b){
      var m=b.members.filter(function(x){return x.deck===k.slice(2);})[0];
      return (m&&m.loc)||'';
    }
    if(k.indexOf('a:')===0){
      var al=albGet(bn,albIdOf(k));return (al&&al.loc)||'';}
    return '';
  }

  /* ---- Making, moving, renaming, deleting ------------------------------ */
  /* A new presentation, logbook, starboard or notes page in folder `dir`.
     Its name, and what it starts as, are asked first; then it is made and
     shown where it now is, in File control with its row picked. It is not
     opened: a double-click on the row does that. `tpl`: one of the
     project's templates it is made from. */
  function projNewIn(bn,dir,kind,tpl){
    if(!projRec(bn)) return;
    if(projPageKey&&projPageKey!=='empty') projPageClose(true);
    if(kind==='bib'){projNewText(bn,dir,'references.bib');return;}
    if(['logbook','starboard','notes'].indexOf(kind)<0) kind='deck';
    var word={deck:'Presentation',logbook:'Logbook',starboard:'Starboard',
      notes:'Notes'}[kind];
    function free(w){
      return binderFreeName(bn+' - '+w).slice((bn+' - ').length);}
    var pick={kind:kind,t:tpl||null,kit:null,
      name:function(t){return free(t?t.label:word);}};
    var strip=tpl?null:kind==='logbook'
      ?function(h){lbTplStrip(h,false,true,pick);}
      :kind==='notes'?null:function(h){tplStrip(h,false,pick);};
    askText({title:NEW_SAYS[kind]+(dir?' in “'+dir+'”':''),
      label:'Name',value:free(tpl?tpl.label:word),
      ok:'Create',more:strip},function(v){
      var nm=(v==null)?'':String(v).trim();
      if(nm) projNewMake(bn,dir,kind,nm,pick);
    });
  }
  /* ...and made: kept, in its folder, and picked in File control */
  function projNewMake(bn,dir,kind,short,pick){
    flushTextEdits();
    var name=binderFreeName(bn+' - '+short),d;
    if(kind==='logbook'&&pick.t) d=lbTplBuild(pick.t);
    else if(pick.t) d=tplBuild(pick.t);
    else d=kind==='deck'?binderNewDeck(bn,name):folderKindDeck(bn,kind,name);
    if(pick.kit&&kind!=='logbook'&&kind!=='notes'){
      var keep=pres;pres=d;
      try{kitInto(pick.kit,{});}finally{pres=keep;syncCustomTypes();}
    }
    d.name=name;
    if(!draftSet(name,JSON.stringify(d),true)){
      toast('This browser had no room for the new file',8000);return;}
    projectKeepNew(d);
    binderEdit(bn,function(b){
      var m={deck:name,own:1};
      if(dir) m.loc=dir;
      b.members.push(m);
    });
    /* (a practice project's file goes with it: 67 gdProjFile) */
    if(typeof gdProjFile==='function') gdProjFile(bn,name);
    if(dir) pjtShutSet(bn,dir,false);
    projJustMade=name;
    /* A project with none of its files in hand (a new, empty one) takes
       this file as the one under File control, as a project opened with
       nothing open has: the project is then the one in hand, its tree and
       its doors with it. In one task, so the file is never painted. */
    if(!binderOwnOn(bn)){
      binderOpen(bn,name);
      projEmptyOpen(bn);
    }
    projMade(bn,NEW_SAYS[kind]+' “'+binderShort(bn,{deck:name})+'”',
      ['d:'+name]);
    projShowRow(bn,'d:'+name);
  }
  /* the file just made: a logbook opened the first time takes the caret,
     ready for its first words (projTabShow) */
  var projJustMade='';
  /* File control up, with the row of `key` picked and in view */
  function projShowRow(bn,key){
    pjtSel=key;
    if(typeof pjtRender==='function') pjtRender();
    if($('#deck-folder')) folderPageDraw();
    else if(typeof folderPage==='function') folderPage(bn);
    setTimeout(function(){
      var row=null;
      /* (the row or tile itself: its tick carries the same key) */
      $$('#deck-folder .fdp-files [data-key]:not(.fdp-tick)').forEach(
        function(r){if(r.dataset.key===key) row=r;});
      if(!row) return;
      $$('#deck-folder .is-sel').forEach(function(x){
        x.classList.toggle('is-sel',false);});
      row.classList.add('is-sel');
      try{row.scrollIntoView({block:'nearest'});}catch(e){}
    },60);
  }
  var PROJ_BIB_START='% References for this project, in BibTeX. Cite one '
    +'as [@key] in any text, or press Cite beside it.\n\n';
  function projNewText(bn,dir,name){
    var b=projRec(bn);
    if(!b) return;
    var id=projNewId(),path=projFreePath(b,projJoin(dir,name));
    var text=projExt(path)==='bib'?PROJ_BIB_START:'';
    projEdit(bn,function(r){
      r.files.push({id:id,path:path,type:PROJ_TYPES[projExt(path)]||'text/plain',
        size:text.length,text:text});});
    projDirty(bn,id);
    projMade(bn,'New file “'+projBase(path)+'”',['f:'+id]);
    pjtSel='f:'+id;
    projTabShow(bn,'f:'+id);
  }
  /* every folder of the project, one known only by what is in it too */
  function projDirsAll(b){
    return projTreeModel(b,{}).filter(function(r){return r.k==='dir';})
      .map(function(r){return r.path;});
  }
  /* the folder typed as `path`, as it is spelt in the project when it is
     there */
  function projDirAs(b,path){
    return projDirsAll(b).filter(function(d){
      return d.toLowerCase()===path.toLowerCase();})[0]||path;
  }
  /* why nothing else can be called `path` in the project, or '': a folder or
     a file there has the name, whatever its capitals (a disk takes them for
     the same). `self`: the folder or file renamed, which may keep it. */
  function projPathSays(bn,path,self){
    var b=projRec(bn),low=path.toLowerCase();
    function has(p){return p!==self&&p.toLowerCase()===low;}
    return projDirsAll(b).some(has)
      ?'There is a folder called “'+projBase(path)+'” already'
      :(b.files||[]).some(function(f){return has(f.path);})
        ?'There is a file called “'+projBase(path)+'” already':'';
  }
  /* askText's check of a new folder's name, where a / makes a folder in a
     folder */
  function projFolderSays(v){
    return projNameSays(String(v||'').replace(/[\/\\]/g,''))
      &&'Names cannot have < > : " | ? *';
  }
  function projNewFolder(bn,parent){
    askText({title:parent?('New folder in “'+parent+'”'):'New folder',
      label:'Name',value:'',ok:'Create',placeholder:'images',
      check:function(v){
        return projFolderSays(v)
          ||projPathSays(bn,projJoin(parent,projPathNorm(v||'')));
      }},function(v){
      var nm=projPathNorm(v||'');
      if(!nm) return;
      var path=projJoin(parent,nm);
      projStep(bn,'New folder “'+nm+'”',function(){
        projEdit(bn,function(r){r.dirs=projDirsNorm(r.dirs.concat([path]));});
        return true;});
      if(parent) pjtShutSet(bn,parent,false);
      /* the new folder is the one picked, in File control's list and in
         the panel: what is made next goes into it */
      if($('#deck-folder')){projShowRow(bn,'p:'+path);return;}
      pjtSel='p:'+path;
      pjtRender();
      var row=pjtRowFor('p:'+path);
      if(row) pjtSelect(row,true);
    });
  }
  /* what is in a folder, everything under it: members, files, folders,
     photo albums */
  function projUnder(b,path){
    var pre=path+'/';
    function inIt(p){return p===path||p.indexOf(pre)===0;}
    return {
      members:b.members.filter(function(m){return inIt(m.loc||'');}),
      files:(b.files||[]).filter(function(f){return inIt(projParent(f.path));}),
      dirs:(b.dirs||[]).filter(function(d){return d!==path&&inIt(d);}),
      albums:(b.albums||[]).filter(function(a){return inIt(a.loc||'');})};
  }
  /* A change of the project's record as a step of File control's Undo (57v
     folderUndos), called `label`. `fn` makes it; nothing true from it is
     nothing done. */
  function projStep(bn,label,fn){
    var was=folderSnap(bn),ok=fn();
    if(ok&&was){var sn={};sn[bn]=was;
      folderUndoKeep({label:label,snaps:sn});}
    return ok;
  }
  /* ---- What a step made, taken away again ----
     A new file, a copy, files added and a file linked in are steps of File
     control's Undo as well. Undo takes away what the step made, as a row's
     Delete does (a file linked in only leaves the project), and Redo
     brings it back as the undo of a delete does. What was changed since,
     or is in use, stays, and the page says so (57v folderStays). */
  /* The rows `keys` of project `bn` made by the step called `label`.
     `o.also`: another project it is a step of; `o.dirs`: the folders made
     for them. */
  function projMade(bn,label,keys,o){
    var b=projRec(bn),u={label:label,made:1,names:[bn],was:[''],files:{},
      cites:{},dirs:(o&&o.dirs)||[]};
    if(!b||!keys.length) return;
    if(o&&o.also){u.names.push(o.also);u.was.push('');}
    keys.forEach(function(k){
      if(k.indexOf('d:')!==0) return;
      u.names.push(k.slice(2));u.was.push(folderSnap(k.slice(2)));});
    (b.files||[]).forEach(function(f){
      if(keys.indexOf('f:'+f.id)<0) return;
      u.files[f.id]=projFileSum(b,f);
      if(projKindOf(f)==='bib') u.cites=projCites(b);
    });
    folderUndoKeep(u);
  }
  /* ...the same, for the presentations just put in its list */
  function projMadeDecks(bn,members){
    var ks=members.map(function(m){return 'd:'+m.deck;});
    projMade(bn,'Adding '+projKeysSay(bn,ks),ks);
  }
  /* “map.png”, or "3 files" */
  function projKeysSay(bn,keys){
    if(keys.length!==1) return keys.length+' files';
    var n=keys[0].slice(2),f=keys[0].indexOf('f:')===0&&projFile(bn,n);
    return '“'+(f?projBase(f.path):binderShort(bn,{deck:n}))+'”';
  }
  /* what a file of the project is, to know it again: its size, its words
     and its notes */
  function projFileSum(b,f){
    return JSON.stringify([f.size,f.w,f.h,f.text,
      (b.pnotes||{})['f:'+f.id]]);
  }
  /* the references the project's files cite, by key */
  function projCites(b){
    var out={};
    b.members.forEach(function(m){
      citeKeysIn(folderSnap(m.deck)).forEach(function(k){out['@'+k]=1;});});
    return out;
  }
  /* The undo of a delete brought back the presentations `came`, and what
     files the record `was` did not have: the step that deletes them over
     again. What is in use goes with it, as it went the first time (`gone`),
     and a file linked in is deleted. */
  function projGoneStep(label,bn,came,was){
    var b=projRec(bn),u={label:label,made:1,gone:1,names:[bn].concat(came),
      was:[''].concat(came.map(function(n){return folderSnap(n);})),
      files:{},cites:{},dirs:[]};
    if(!b) return null;
    (b.files||[]).forEach(function(f){
      if(!(was.files||[]).some(function(x){return x.id===f.id;}))
        u.files[f.id]=projFileSum(b,f);});
    return u;
  }
  /* Why presentation `n` stays: another file or a custom show shows it
     ('used', no reason to a step that is `gone`), or it is no longer as it
     was made, `was` ('changed'; opening it changes nothing that counts,
     sameDeck). '' when it may go. */
  function projDeckStays(b,n,was,gone){
    var now=folderSnap(n);
    if(!gone&&((b.shows||[]).some(function(s){
      return s.runs.some(function(r){return r.deck===n;});})
      ||savedNameList().concat(draftNames()).some(function(x){
        var f=presFacts(x);
        return !!f&&((f.parts||[]).indexOf(n)>=0
          ||(x!==b.name&&(f.members||[]).indexOf(n)>=0));}))) return 'used';
    if(now===was) return '';
    try{
      var d=normPres(JSON.parse(now)),w=JSON.parse(was);
      w.name=d.name;
      return sameDeck(w,d)?'':'changed';
    }catch(e){return 'changed';}
  }
  /* why each picture, references or text file of step `u` stays, by id */
  function projFilesStay(bn,u){
    var b=projRec(bn),out={},used={},now=null,other={};
    projImageRows(bn,true).forEach(function(r){
      if(r.k==='file'&&r.uses.length) used[r.f.id]=1;});
    (b.albums||[]).forEach(function(a){
      a.pics.forEach(function(id){used[id]=1;});});
    function keys(f){
      return Object.keys(bibParse(f.text||'').entries).map(function(k){
        return '@'+k;});}
    (b.files||[]).forEach(function(f){
      if(!(f.id in u.files)&&projKindOf(f)==='bib')
        keys(f).forEach(function(k){other[k]=1;});});
    (b.files||[]).forEach(function(f){
      if(!(f.id in u.files)) return;
      /* cited since, with no other file here to read the reference from */
      if(projKindOf(f)==='bib'&&keys(f).some(function(k){
        now=now||projCites(b);
        return now[k]&&!u.cites[k]&&!other[k];})) used[f.id]=1;
      out[f.id]=used[f.id]&&!u.gone?'used'
        :projFileSum(b,f)!==u.files[f.id]?'changed':'';
    });
    return out;
  }
  /* `stay`: [name, why] of each */
  function projStaySays(stay){
    if(!stay.length) return '';
    var one=stay.length===1,all=stay.map(function(x){return x[1];}),
      says=[all.indexOf('used')>=0&&'in use',
        all.indexOf('changed')>=0&&'changed since'].filter(Boolean);
    return projNamesSay(stay.map(function(x){return '“'+x[0]+'”';}))+' '
      +(one?says[0]==='in use'?'is':'was':says[0]==='in use'?'are':'were')+' '
      +says.join(' or ')+', so '+(one?'it stays':'they stay');
  }
  /* The undo of such a step: the step that brings it all back (Redo), or
     null when nothing could go. */
  function projUnmake(u){
    flushTextEdits();
    var bn=u.names[0],b=projRec(bn),decks=[],stay=[],ids=[],back;
    function goes(m){return m.own||u.gone;}
    if(!b) return null;
    u.names.forEach(function(n,i){
      var m=u.was[i]&&b.members.filter(function(x){return x.deck===n;})[0];
      if(!m) return;
      var why=goes(m)?projDeckStays(b,n,u.was[i],u.gone):'';
      if(why) stay.push([binderShort(bn,m),why]); else decks.push(m);
    });
    if(Object.keys(u.files).length){
      var whys=projFilesStay(bn,u);
      (b.files||[]).forEach(function(f){
        if(whys[f.id]) stay.push([projBase(f.path),whys[f.id]]);
        else if(f.id in whys) ids.push(f.id);});
    }
    folderStays=projStaySays(stay);
    if(!decks.length&&!ids.length) return null;
    back={label:u.label,snaps:{},names:u.names.slice()};
    if(!u.gone) back.again=u;
    [bn].concat(decks.filter(goes).map(function(m){
      return m.deck;})).forEach(function(n){back.snaps[n]=folderSnap(n);});
    if(ids.length) back.bytes=projFilesHold(ids);
    if(decks.length) projFilesGo(bn,decks.map(function(m){return m.deck;}),
      function(){
        decks.forEach(function(m){
          binderRemove(bn,m.deck,true);
          if(goes(m)) deletePresByName(m.deck,binderShort(bn,m));
        });
      });
    if(ids.length) projFilesDrop(bn,ids);
    /* the folders made for them, the empty ones, inner ones first */
    if(u.dirs.length) projEdit(bn,function(r){
      var n=r.dirs.length;
      u.dirs.slice().sort().reverse().forEach(function(d){
        var x=projUnder(r,d);
        if(!x.members.length&&!x.files.length&&!x.dirs.length&&!x.albums.length)
          r.dirs=r.dirs.filter(function(y){return y!==d;});});
      return r.dirs.length<n;
    });
    return back;
  }
  /* a folder renamed or moved: everything under it follows */
  function projMoveDir(bn,from,to){
    if(!to||from===to) return false;
    if(to.indexOf(from+'/')===0){
      toast('A folder cannot go inside itself');return false;}
    var pre=from+'/';
    function re(p){return p===from?to:p.indexOf(pre)===0?to+p.slice(from.length):p;}
    var say=projPathSays(bn,to,from);
    if(say){
      toast(say+(projParent(to)?' in “'+projParent(to)+'”':''));return false;}
    /* Folded or open as it was, and each folder in it; picked, and on
       screen in Large icons, under its new name. Before the edit, which
       draws the list. */
    Object.keys(pjtShut(bn)).forEach(function(p){
      if(re(p)!==p){pjtShutSet(bn,p,false);pjtShutSet(bn,re(p),true);}});
    if(pjtSel.indexOf('p:')===0) pjtSel='p:'+re(pjtSel.slice(2));
    if(fdpIconAt.nm===bn) fdpIconAt.dir=re(fdpIconAt.dir);
    projEdit(bn,function(r){
      r.dirs=projDirsNorm(r.dirs.map(re).concat([to]).filter(function(d){
        return d!==from;}));
      r.files.forEach(function(f){
        var to=re(f.path);
        if(to!==f.path){f.path=to;projDirty(bn,f.id);}
      });
      r.members.forEach(function(m){if(m.loc) m.loc=re(m.loc);});
      (r.albums||[]).forEach(function(a){if(a.loc) a.loc=re(a.loc);});
    });
    return true;
  }
  /* a file or member to folder `dir` ('' the top); `dir` 'a:'+id is a
     photo album, which a picture goes into and stays where it is (a
     folder's path never holds a colon) */
  function projMoveTo(bn,key,dir){
    /* (into a photo album: a step of its own, 57y2 albAdd) */
    if(String(dir||'').indexOf('a:')===0) return projMoveDo(bn,key,dir);
    return projStep(bn,'Move',function(){return projMoveDo(bn,key,dir);});
  }
  function projMoveDo(bn,key,dir){
    if(dir&&dir.indexOf('a:')===0)
      return albDropOn(bn,pjtFileKey(key),dir.slice(2));
    if(key.indexOf('a:')===0) return albMove(bn,key.slice(2),dir);
    if(key.indexOf('p:')===0){
      var from=key.slice(2);
      return projMoveDir(bn,from,projJoin(dir,projBase(from)));
    }
    if(key.indexOf('d:')===0){
      var deck=key.slice(2);
      return !!projEdit(bn,function(r){
        var hit=false;
        r.members.forEach(function(m){
          if(m.deck!==deck||(m.loc||'')===dir) return;
          if(dir) m.loc=dir; else delete m.loc;
          hit=true;
        });
        if(!hit) return false;
        if(dir&&r.dirs.indexOf(dir)<0) r.dirs=projDirsNorm(r.dirs.concat([dir]));
      });
    }
    if(key.indexOf('f:')===0){
      var id=key.slice(2),b=projRec(bn),f=projFile(bn,id);
      if(!f||projParent(f.path)===dir) return false;
      var to=projFreePath(b,projJoin(dir,projBase(f.path)),id);
      projDirty(bn,id);
      return !!projEdit(bn,function(r){
        r.files.forEach(function(x){if(x.id===id) x.path=to;});
        if(dir&&r.dirs.indexOf(dir)<0) r.dirs=projDirsNorm(r.dirs.concat([dir]));
      });
    }
    return false;
  }
  /* the ending of the file at `path`, its dot and all ('' for none, as in
     "Fig 1.2") */
  function projEnding(path){
    var m=/\.(junoview-(kit|template)|\d*[a-z][a-z0-9]{0,7})$/i
      .exec(projBase(path));
    return m?m[0]:'';
  }
  /* The name typed for the file at `path`, as it is kept: with the ending
     the file has when none is typed. Without it a references file is no
     references, a brand kit no kit, and a picture opens in no program. (A
     picture named "map.final" has none typed.) */
  function projNamed(path,v){
    var nm=projPathNorm(v||''),end=projEnding(path),e=projExt(nm);
    if(!nm||!end||nm.slice(-end.length).toLowerCase()===end.toLowerCase())
      return nm;
    return !/^\.junoview-/i.test(end)&&(PROJ_TYPES[e]
      ||/[a-z]/.test(e)&&projKindOf({path:path})==='text')?nm
      :projPathNorm(nm+end);
  }
  function projRename(bn,key,then,more){
    var b=projRec(bn);
    if(!b) return;
    key=pjtFileKey(key);
    if(key.indexOf('a:')===0){albRename(bn,key.slice(2),then);return;}
    if(key.indexOf('d:')===0){
      var m=b.members.filter(function(x){return x.deck===key.slice(2);})[0];
      if(m) fdpRename(bn,m,then,more);
      return;
    }
    if(key.indexOf('p:')===0){
      var from=key.slice(2);
      askText({title:'Rename the folder “'+projBase(from)+'”',
        value:projBase(from),ok:'Rename',check:function(v){
          return projNameSays(v)||projPathSays(bn,
            projJoin(projParent(from),projPathNorm(v||'')),from);}},
        function(v){
        var nm=projPathNorm(v||'');
        if(!nm||nm===projBase(from)) return;
        projStep(bn,'Rename of the folder “'+projBase(from)+'”',function(){
          return projMoveDir(bn,from,projJoin(projParent(from),nm));});
      });
      return;
    }
    var id=key.slice(2),f=projFile(bn,id);
    if(!f) return;
    askText({title:'Rename “'+projBase(f.path)+'”',value:projBase(f.path),
      ending:projEnding(f.path),ok:'Rename',check:function(v){
        return projNameSays(v)||projPathSays(bn,
          projJoin(projParent(f.path),projNamed(f.path,v)),f.path);}},
      function(v){
      var nm=projNamed(f.path,v);
      if(!nm||nm===projBase(f.path)) return;
      var to=projJoin(projParent(f.path),nm);
      /* nor a file the project does not know, on disk (a name differing
         only in case is the same file there) */
      var same=nm.toLowerCase()===projBase(f.path).toLowerCase();
      (same?Promise.resolve(null):projDiskOf(bn).then(function(dh){
        return dh?projDiskEntry(dh,to):null;})).then(function(fh){
        if(fh){
          toast('There is a file called “'+nm+'” in the project’s folder on '
            +'disk already',7000);
          return;
        }
        projStep(bn,'Rename of “'+projBase(f.path)+'”',function(){
          projDirty(bn,id);
          projEdit(bn,function(r){
            r.files.forEach(function(x){if(x.id===id) x.path=to;});});
          return true;});
        renderPresTabs();
        if(projPageKey==='f:'+id) projPageDraw();
      });
    });
  }
  /* what deleting these files takes out of the store, read before it goes:
     their bytes, and where each was taken from */
  function projFilesHold(ids){
    return Promise.all(ids.map(function(id){
      return Promise.all([projBlobGet(id),projSrcHandle(id)])
        .then(function(v){return {id:id,data:v[0],src:v[1]};});
    }));
  }
  /* ...and put back, by the undo */
  function projFilesBack(list){
    return Promise.all(list.map(function(x){
      if(x.src) projSrcHandlePut(x.id,x.src);
      return x.data?projBlobPut(x.id,x.data).catch(function(){}):null;
    })).then(projAfterDup);
  }
  /* files of the project gone, all in one change of its record: their
     tabs, their bytes, and where each was taken from */
  function projFilesDrop(bn,ids){
    if(!ids.length) return;
    /* a tab goes first, while the file is still there to find it by
       (projTabs leaves out a file that is gone); under File control the
       page behind goes too, and File control stays */
    var fc=!!$('#deck-folder'),tabs=projTabs(bn);
    ids.forEach(function(id){
      var key='f:'+id;
      if(tabs.indexOf(key)<0) return;
      if(fc&&projPageKey===key) projPageClose(true);
      projTabClose(bn,key,fc);
    });
    projEdit(bn,function(r){
      r.files=r.files.filter(function(x){return ids.indexOf(x.id)<0;});});
    ids.forEach(function(id){
      delete projBlobs[id];
      idbDel(projBlobKey(id)).catch(function(){});
      projSrcHandleDel(id);
    });
    albPicDraw();
  }
  function projDeleteFile(bn,id){
    var f=projFile(bn,id);
    if(!f) return;
    function go(){
      folderUndoPush('Delete of “'+projBase(f.path)+'”',[bn],[id]);
      projFilesDrop(bn,[id]);
      toastUndo('Deleted “'+f.path+'”','Undo',fdpUndoThis());
    }
    var uses=projKindOf(f)==='image'?projUsesOf(bn,id).length:0;
    askYes({title:'Delete “'+projBase(f.path)+'”?',
      what:(uses?('It is used in '+uses+' place'+(uses===1?'':'s')
        +(uses===1?'. The picture stays there, but is no longer linked to '
          +'this file. '
          :'. The pictures stay there, but are no longer linked to this '
          +'file. '))
        :'')+'Undo brings it back.',
      ok:'Delete file',cancel:'Keep file',danger:true},function(y){
      if(y===true) go();});
  }
  /* a member deleted for good, asked first (57v fdpDelete) */
  function projDeleteDeck(bn,deck){
    var b=projRec(bn),m=b&&b.members.filter(function(x){
      return x.deck===deck;})[0];
    if(m) fdpDelete(bn,m);
  }
  function projDeleteDir(bn,path){
    var b=projRec(bn),u=projUnder(b,path);
    function go(){
      folderUndoPush('Delete of the folder “'+projBase(path)+'”',[bn],
        u.files.map(function(f){return f.id;}));
      projFilesDrop(bn,u.files.map(function(f){return f.id;}));
      projEdit(bn,function(r){
        var pre=path+'/';
        r.dirs=r.dirs.filter(function(d){return d!==path&&d.indexOf(pre)!==0;});
        /* presentations and photo albums are never deleted with a folder:
           they move up */
        r.members.concat(r.albums||[]).forEach(function(m){
          if(m.loc&&(m.loc===path||m.loc.indexOf(pre)===0)){
            var up=projParent(path);
            if(up) m.loc=up; else delete m.loc;
          }
        });
      });
      pjtSel='';
      var said='Deleted the folder “'+path+'”'+(u.members.length?('. '
        +u.members.length+' file'+(u.members.length===1?'':'s')
        +' moved up a folder'):'');
      toastUndo(said,'Undo',fdpUndoThis());
    }
    if(!u.files.length&&!u.members.length&&!u.dirs.length){go();return;}
    askYes({title:'Delete the folder “'+projBase(path)+'”?',
      what:(u.files.length?(u.files.length===1
        ?'The picture or other file in it is deleted. '
        :'The '+u.files.length+' files in it (pictures, references) are '
          +'deleted. '):'')+(u.members.length?(u.members.length===1
        ?'The presentation, logbook or starboard in it is kept and moves '
          +'up a folder. '
        :'The '+u.members.length+' presentations, logbooks or starboards '
          +'in it are kept and move up a folder. '):'')
        +'Undo brings it back.',
      ok:'Delete the folder',cancel:'Keep the folder',danger:true},function(y){
      if(y===true) go();});
  }

  /* ---- Upload: pictures, references, text, and .junoview files --------- */
  function projImageDims(data){
    return new Promise(function(res){
      var im=new Image();
      im.onload=function(){res({w:im.naturalWidth||0,h:im.naturalHeight||0});};
      im.onerror=function(){res({w:0,h:0});};
      im.src=data;
    });
  }
  /* The type comes from the name's extension: a file read from a folder
     on disk often reports none (application/octet-stream), and a picture
     whose data URL says so is not a picture. */
  function projReadData(file){
    var t=PROJ_TYPES[projExt(file&&file.name)]||'';
    return new Promise(function(res,rej){
      var r=new FileReader();
      r.onload=function(){
        var s=String(r.result||'');
        if(t&&/^image\//.test(t)) s=s.replace(/^data:[^;,]*/,'data:'+t);
        res(s);
      };
      r.onerror=function(){rej(r.error);};
      r.readAsDataURL(file);
    });
  }
  /* a .junoview file from this computer: the presentation in it becomes
     a file of the project, in folder `dir`; resolves to its key, '' for
     nothing. (Pictures, references and text: projUploadMany, 57y.) */
  function projUploadDeck(bn,dir,file){
    var name=projPathNorm(file.name||'file');
    return file.text().then(function(t){
      var d=null;
      try{d=folderFirstDeck(t);}catch(e){d=null;}
      if(!d){toast('“'+name+'” holds no presentation',6000);return '';}
      var nm=binderFreeName(bn+' - '+(String(d.name||'').trim()
        ||name.replace(/\.junoview(\.html)?$/i,'')));
      var np=normPres(deep(d));np.name=nm;delete np.origin;
      if(!draftSet(nm,JSON.stringify(np),true)){
        toast('This browser had no room for “'+name+'”',8000);return '';}
      projectKeepNew(np);
      binderEdit(bn,function(r){
        var m={deck:nm,own:1};if(dir) m.loc=dir;r.members.push(m);});
      return 'd:'+nm;
    });
  }
  /* files from this computer (a file field's list) into folder `dir` */
  function projUpload(bn,dir,files,then){
    var list=[].slice.call(files||[]);
    if(!list.length) return Promise.resolve([]);
    return projUploadMany(bn,dir,list.map(function(f){return {file:f};}))
      .then(function(keys){
        if(keys&&keys.length&&then) then(keys);
        return keys;
      });
  }

  /* ---- The tree's menus ------------------------------------------------- */
  function pjtMenuRow(m,icon,label,fn,title,cls){
    var x=document.createElement('button');
    x.type='button';x.className='dbtn vw-opt'+(cls?' '+cls:'');
    x.innerHTML=icon+' ';
    x.appendChild(document.createTextNode(label));
    if(title) x.title=title;
    x.addEventListener('click',function(e){
      e.stopPropagation();overlayDrop(m);fn();});
    m.appendChild(x);
    return x;
  }
  function pjtMenuAt(m,ev,btn){
    overlayMount(btn||null,m);
    if(ev){
      m.style.position='fixed';m.style.zIndex='240';
      var mw=m.offsetWidth||220,mh=m.offsetHeight||0;
      m.style.left=Math.max(8,Math.min(ev.clientX,innerWidth-mw-8))+'px';
      m.style.top=Math.max(8,(ev.clientY+mh+8>innerHeight)
        ?innerHeight-mh-8:ev.clientY)+'px';
    }
    var first=m.querySelector('.vw-opt');
    if(first) try{first.focus();}catch(e){}
  }
  /* New, the four kinds of file -- into the selected folder; `ev`: the
     right-click it came from, which places it at the pointer */
  function pjtNewMenu(bt,dir,ev){
    var bn=projOn();
    if(!bn) return;
    if(typeof dir!=='string') dir=pjtHereDir();
    var m=document.createElement('div');m.className='sh-menu sht-menu pj-menu';
    m.id='pjt-new-menu';
    if(dir) menuHead(m,'in '+dir);
    pjtMenuRow(m,bic('newdeck'),'Presentation',function(){projNewIn(bn,dir,'pres');},
      'Slides').id='pjt-new-pres';
    pjtMenuRow(m,bic('logbook'),'Logbook',function(){projNewIn(bn,dir,'logbook');},
      'Running text on pages').id='pjt-new-log';
    pjtMenuRow(m,bic('starboard'),'Starboard',function(){projNewIn(bn,dir,'starboard');},
      'One endless board').id='pjt-new-star';
    pjtMenuRow(m,bic('notes'),'Notes',function(){projNewIn(bn,dir,'notes');},
      'Notes and checklists').id='pjt-new-notes';
    pjtMenuRow(m,bic('quote'),'References (.bib)',function(){projNewIn(bn,dir,'bib');},
      'Sources to cite').id='pjt-new-bib';
    pjtMenuRow(m,bic('text'),'Text file',function(){
      askText({title:'New text file',label:'Name',value:'notes.txt',
        ending:'.txt',ok:'Create',check:projNameSays},function(v){
        var nm=projNamed('notes.txt',v);
        if(nm) projNewText(bn,dir,nm);});
    },'Plain text, Markdown or CSV').id='pjt-new-text';
    pjtMenuRow(m,bic('album')||bic('image'),'Photo album',function(){
      albNew(bn,dir);},
      'A set of the project’s pictures')
      .id='pjt-new-album';
    pjtMenuAt(m,ev||null,bt);
  }
  function pjtMenu(row,ev){
    var inFc=!!(row.closest&&row.closest('#deck-folder'));
    var bn=projOn()||(inFc&&typeof fdpName==='function'?fdpName():''),
      key=row.dataset.key;
    if(!bn||!key||!projRec(bn)) return;
    key=pjtFileKey(key);
    var m=document.createElement('div');m.className='sh-menu sht-menu pj-menu';
    m.id='pjt-menu';
    var b=projRec(bn);
    /* a ticked row of File control, with others ticked: the menu is the
       ticked files' */
    var tk=inFc&&typeof fdpTicked==='function'?fdpTicked():[];
    if(tk.length>1&&tk.indexOf(key)>=0){
      menuHead(m,tk.length+' selected');
      fdpSelRows(m,bn);
      pjtMenuAt(m,ev);
      return;
    }
    if(key==='g:images'){
      menuHead(m,'All images');
      pjtMenuRow(m,bic('open'),'Open',function(){projTabShow(bn,key);});
      pjtWinRow(m,bn,key,'All images');
    } else if(key.indexOf('p:')===0){
      var path=key.slice(2);
      menuHead(m,'the folder “'+projBase(path)+'”');
      pjtMenuRow(m,bic('plus'),'New file here',function(){
        pjtNewMenu(null,path,ev);});
      pjtMenuRow(m,bic('folder'),'New folder here',function(){projNewFolder(bn,path);});
      pjtMenuRow(m,bic('album')||bic('image'),'New photo album here',function(){
        albNew(bn,path);});
      pjtMenuRow(m,bic('upload'),'Add files here',function(){projUploadAsk(bn,path);},
        'Add pictures, .bib or text files from this computer');
      if(!b.group){
        pjtMenuRow(m,bic('folder'),'Add a folder here',function(){
          projUploadDirAsk(bn,path);},
          'Add a folder from this computer').id='pjt-up-dir';
        pjtMenuRow(m,bic('nb'),'Add notebook figure here',function(){
          projNbPick(bn,path);},
          'Add a figure from an open notebook').id='pjt-nb-here';
      }
      pjtMenuRow(m,bic('open'),'Add an existing presentation here',function(){
        projAddExisting(bn,path);});
      pjtMenuRow(m,bic('pen'),'Rename',function(){projRename(bn,key);});
      pjtMoveRows(m,bn,key);
      menuLine(m);
      pjtMenuRow(m,bic('trash'),'Delete the folder',function(){projDeleteDir(bn,path);},
        'Delete the folder’s pictures and references, and move other files up',
        'warn');
    } else if(key.indexOf('a:')===0){
      var al=albGet(bn,key.slice(2));
      if(!al) return;
      albMenuRows(m,bn,al);
    } else if(key.indexOf('d:')===0){
      var deck=key.slice(2);
      var mm=b.members.filter(function(x){return x.deck===deck;})[0]||{};
      var dsn=binderShort(bn,mm),dhere=binderMemberHere(deck);
      menuHead(m,'“'+dsn+'”');
      if(dhere){
        pjtMenuRow(m,bic('open'),'Open',function(){projTabShow(bn,key);});
        pjtWinRow(m,bn,key,dsn);
      } else if(!mm.own){
        /* a file kept outside the project that cannot be found */
        m.appendChild(pfEl('div','lk-say','Not in this browser: renamed, or '
          +'kept on another computer.'));
        pjtMenuRow(m,bic('find'),'Find among your files',function(){
          binderAddDialog(bn,'relink:'+deck);});
        pjtMenuRow(m,bic('find'),'Find on this computer',function(){
          folderRelinkFromComputer(bn,deck);});
      } else if(window.showDirectoryPicker){
        pjtMenuRow(m,bic('open'),'Open the project’s folder',folderOpenDisk,
          'Choose the project’s folder on this computer');
      }
      /* (notes are read and written, never presented) */
      if(dhere&&(presFacts(deck)||{}).kind!=='notes')
        pjtMenuRow(m,bic('play'),'Present',function(){
          folderPresent(bn,'',deck);},
          'Present from the first slide');
      if(dhere) pjtMenuRow(m,bic('newdeck'),'Open without the project',
        function(){
          if($('#deck-folder')&&typeof folderPageClose==='function')
            folderPageClose();
          binderCtx=null;binderAlone=deck;choosePresentation(deck);},
        '');
      pjtMenuRow(m,bic('pen'),'Rename',function(){projRename(bn,key);});
      if(mm.own){
        pjtMenuRow(m,bic('copy'),'Duplicate here',function(){
          projDupDeck(bn,deck);},
          '');
        if(typeof svSaveAlone==='function'&&window.showSaveFilePicker)
          pjtMenuRow(m,bic('download'),'Save a copy elsewhere',function(){
            svSaveAlone(deck);},
            'Save a copy outside the project');
      }
      if(!mm.own) pjtMenuRow(m,bic('copy'),'Copy into project',function(){
        folderCopyIn(bn,[deck]);},
        'Keep a whole copy in the project');
      if(mm.own) pjtSendRows(m,bn,key,ev);
      pjtMoveRows(m,bn,key);
      menuLine(m);
      if(!mm.own||dhere)
        pjtMenuRow(m,bic('minus'),'Take out of the project',function(){
          fdpTakeOut(bn,mm);},
          'Keep the file among your other files');
      pjtMenuRow(m,bic('trash'),'Delete',function(){projDeleteDeck(bn,deck);},
        'You will be asked first','warn');
    } else {
      var f=projFile(bn,key.slice(2));
      if(!f) return;
      menuHead(m,'“'+projBase(f.path)+'”');
      pjtMenuRow(m,bic('open'),'Open',function(){projTabShow(bn,key);});
      pjtWinRow(m,bn,key,projBase(f.path));
      var pp=projKindOf(f)==='image'&&projPutOn(bn);
      if(pp) pjtMenuRow(m,bic('image'),'Put on the '+pp.word,function(){
        projPlaceImage(bn,f.id);},'Put '+projBase(f.path)+' on '+pp.where);
      /* Copy, to paste into any file of the project */
      if(projKindOf(f)==='image')
        pjtMenuRow(m,bic('copy'),'Copy',function(){projPicCopy(bn,f.id);},
          'Copy the picture, to paste on a slide').id='pjt-copy';
      if(projKindOf(f)==='image')
        pjtMenuRow(m,bic('album')||bic('image'),'Save to folder or photo album',
          function(){picKeepAsk(bn,{k:'file',f:f,uses:[]},ev);},
          '')
          .id='pjt-keep';
      /* the row of a picture inside an open album */
      var inAl=albGet(bn,albIdOf(row.dataset.key));
      if(inAl) pjtMenuRow(m,bic('minus'),'Take out of the album',function(){
        albTake(bn,inAl.id,f.id);},'Keep the picture in the project');
      /* its source, read again or let go */
      if(projKindOf(f)==='image'||f.from)
        pjtMenuRow(m,bic('upload'),'Replace',function(){projReplaceAsk(bn,f.id);},
          'Use another file from this computer instead').id='pjt-replace';
      if(f.from){
        pjtMenuRow(m,bic('reload'),'Refresh from source',function(){
          projSrcRefresh(bn,f.id);},'Read '+projSrcWhat(f)+' again').id='pjt-refresh-src';
        pjtMenuRow(m,bic('unlink'),'Unlink',function(){
          projSrcUntie(bn,f.id);},'Stop reading the file from '+projSrcWhat(f)).id='pjt-untie';
      }
      pjtMenuRow(m,bic('pen'),'Rename',function(){projRename(bn,key);});
      pjtMenuRow(m,bic('copy'),'Duplicate here',function(){
        projDupFile(bn,f.id);},'');
      pjtMenuRow(m,bic('download'),'Save a copy elsewhere',function(){
        projSaveFileAs(bn,f.id);},
        'Save a copy outside the project');
      pjtSendRows(m,bn,key,ev);
      pjtMoveRows(m,bn,key);
      menuLine(m);
      pjtMenuRow(m,bic('trash'),'Delete',function(){projDeleteFile(bn,f.id);},
        'You will be asked first','warn');
    }
    pjtMenuAt(m,ev);
  }
  /* ---- Duplicate ------------------------------------------------------- */
  /* a presentation, logbook or starboard copied into the project, under
     the original, in the same folder: "Talk copy". `many`: one of several,
     whose one step the caller keeps. */
  function projDupDeck(bn,deck,many){
    var b=projRec(bn);
    var mm=b&&b.members.filter(function(x){return x.deck===deck;})[0];
    if(!mm) return '';
    if(pres&&pres.name===deck) flushTextEdits();
    var src=(pres&&pres.name===deck)?pres:folderDeck(deck);
    if(!src){toast('“'+binderShort(bn,mm)+'” is not in this '
      +'browser to copy',6000);return '';}
    var nm=binderFreeName(deck+' copy');
    var copy=deep(src);copy.name=nm;delete copy.origin;
    if(!draftSet(nm,JSON.stringify(copy),true)){
      toast('This browser had no room for the copy',8000);return '';}
    projectKeepNew(copy);
    binderEdit(bn,function(r){
      var at=-1;
      r.members.forEach(function(x,i){if(x.deck===deck) at=i;});
      var o={deck:nm,own:1};if(mm.loc) o.loc=mm.loc;
      r.members.splice(at+1,0,o);
    });
    if(!many) projMade(bn,'Duplicate of '+projKeysSay(bn,['d:'+deck]),
      ['d:'+nm]);
    toast('Duplicated: “'+binderShort(bn,{deck:nm})+'” is beside '
      +'the original',5000);
    projAfterDup(bn,many?'':'d:'+nm);
    return nm;
  }
  /* a picture, references or text file copied beside itself: "map 2.png" */
  function projDupFile(bn,id,many){
    var f=projFile(bn,id);
    if(!f) return Promise.resolve('');
    var nid=projNewId();
    var bytes=projKindOf(f)==='image'?projBlobGet(id):Promise.resolve(null);
    return bytes.then(function(d){
      if(projKindOf(f)==='image'&&!d){
        toast('This picture is not stored in this browser',6000);
        return '';
      }
      return Promise.resolve(d?projBlobPut(nid,d):null).then(function(){
        /* the copy keeps the same source */
        return f.from?projSrcHandle(id).then(function(h){
          return projSrcHandlePut(nid,h);}):null;
      }).then(function(){
        var path='';
        projEdit(bn,function(r){
          var o=deep(f);o.id=nid;delete o.data;
          o.path=path=projFreePath(r,f.path);
          r.files.push(o);
        });
        projDirty(bn,nid);
        if(!many) projMade(bn,'Duplicate of '+projKeysSay(bn,['f:'+id]),
          ['f:'+nid]);
        toast('Duplicated: “'+projBase(path)+'” is beside the original',5000);
        projAfterDup(bn,many?'':'f:'+nid);
        return nid;
      });
    });
  }
  /* ---- To another project ----------------------------------------------
     A presentation, logbook, starboard or notes page of the project's own,
     or a picture, references or text file, copied or moved into another
     project, at its top: one step of File control's Undo, in either
     project. */
  function projOthers(bn){
    var seen={},out=[];
    savedNameList().concat(draftNames()).forEach(function(n){
      if(n===bn||seen[n]) return;
      seen[n]=1;
      var f=presFacts(n);
      if(f&&f.kind==='binder') out.push(n);
    });
    return out.sort(nameCmp);
  }
  function pjtSendRows(m,bn,key,ev){
    if(!projOthers(bn).length) return;
    function pick(move){
      var mm=document.createElement('div');
      mm.className='sh-menu sht-menu pj-menu';
      menuHead(mm,move?'Move to':'Copy to');
      projOthers(bn).forEach(function(to){
        pjtMenuRow(mm,bic('folder'),to,function(){
          if(key.indexOf('d:')===0) projSendDeck(bn,key.slice(2),to,move);
          else projSendFile(bn,key.slice(2),to,move);
        });
      });
      pjtMenuAt(mm,ev);
    }
    pjtMenuRow(m,bic('copy'),'Copy to project',function(){
      setTimeout(function(){pick(false);},0);},
      'Put a copy in another project');
    pjtMenuRow(m,bic('folder'),'Move to project',function(){
      setTimeout(function(){pick(true);},0);},
      '');
  }
  /* what Undo puts back after a move: both projects and the file as they
     were, and the copy made gone. `names`: the files the step names, kept
     up with renames; `before` reads what was done to the copy since into
     the step; `after` is given the names that had to change too (`ren`,
     folderUndoPuts); `redo` moves it over again. */
  function projSendUndo(label,snaps,names,before,after,redo){
    folderUndoKeep({label:label,snaps:snaps,names:names,before:before,
      then:function(u,ren){after(u,ren);projAfterDup();},redo:redo});
  }
  /* (`true`, or a promise from the next one, when there is such a file) */
  function projSendDeck(bn,deck,to,move){
    var b=projRec(bn);
    var mm=b&&b.members.filter(function(x){return x.deck===deck;})[0];
    if(!mm) return;
    if(pres&&pres.name===deck) flushTextEdits();
    var src=(pres&&pres.name===deck)?pres:folderDeck(deck);
    var sn=binderShort(bn,mm);
    if(!src){toast('“'+sn+'” is not in this browser to copy',6000);return;}
    var snaps={};
    [bn,deck,to].forEach(function(n){var j=folderSnap(n);if(j) snaps[n]=j;});
    var nm=binderFreeName(to+' - '+sn),as=nm.slice(to.length+3);
    as=as===sn?'':' as “'+as+'”';
    var copy=deep(src);copy.name=nm;delete copy.origin;
    if(!draftSet(nm,JSON.stringify(copy),true)){
      toast('This browser had no room for the copy',8000);return;}
    projectKeepNew(copy);
    binderEdit(to,function(r){r.members.push({deck:nm,own:1});});
    if(move){
      /* its versions go with it, before the original is deleted with
         what versions it has */
      histRename(deck,nm);
      projFilesGo(bn,[deck],function(){
        binderRemove(bn,deck,true);
        deletePresByName(deck,sn);
      });
      projSendUndo('Move of “'+sn+'” to “'+to+'”',snaps,[nm,deck,bn,to],
        function(u){
          var c=folderSnap(u.names[0]),w=u.snaps[u.names[1]];
          if(!c||!w) return;
          c=JSON.parse(c);w=JSON.parse(w);
          c.name=u.names[1];if(w.origin) c.origin=w.origin;
          u.snaps[c.name]=JSON.stringify(c);
        },function(u,ren){
          histRename(u.names[0],ren[u.names[1]]||u.names[1]);
          deletePresByName(u.names[0],u.names[0]);
        },
        function(u){
          return projSendDeck(u.names[2],u.names[1],u.names[3],true);});
      toastUndo('Moved “'+sn+'” to the project “'+to+'”'+as,'Undo',
        fdpUndoThis());
    } else {
      projMade(to,'Copy of “'+sn+'” to “'+to+'”',['d:'+nm],{also:bn});
      toast('Copied “'+sn+'” to the project “'+to+'”'+as,5000);
    }
    projAfterDup();
    return true;
  }
  function projSendFile(bn,id,to,move){
    var f=projFile(bn,id);
    if(!f) return;
    var pic=projKindOf(f)==='image',nid=projNewId();
    /* a picture's notes go with it (57y2) */
    var notes=(projRec(bn).pnotes||{})['f:'+id];
    var snaps={};
    [bn,to].forEach(function(n){var j=folderSnap(n);if(j) snaps[n]=j;});
    return (pic?projBlobGet(id):Promise.resolve(null)).then(function(d){
      if(pic&&!d){toast('This picture is not stored in this browser',6000);return;}
      return Promise.resolve(d?projBlobPut(nid,d):null).then(function(){
        var path='';
        projEdit(to,function(r){
          var o=deep(f);o.id=nid;delete o.data;delete o.from;
          o.path=path=projFreePath(r,projBase(f.path));
          r.files.push(o);
          if(notes){
            r.pnotes=r.pnotes||{};r.pnotes['f:'+nid]=deep(notes);}
        });
        projDirty(to,nid);
        if(move){
          projFilesDrop(bn,[id]);
          projSendUndo('Move of “'+projBase(f.path)+'” to “'+to+'”',snaps,
            [bn,to],function(u){
              var g=projFile(u.names[1],nid),r=u.snaps[u.names[0]];
              if(!g||typeof g.text!=='string'||!r) return;
              r=JSON.parse(r);
              r.files.forEach(function(x){
                if(x.id===id){x.text=g.text;x.size=g.size;}});
              u.snaps[u.names[0]]=JSON.stringify(r);
            },function(){
              if(d) projBlobPut(id,d);
              delete projBlobs[nid];
              idbDel(projBlobKey(nid)).catch(function(){});
            },function(u){
              return projSendFile(u.names[0],id,u.names[1],true);});
        } else projMade(to,'Copy of “'+projBase(f.path)+'” to “'+to+'”',
          ['f:'+nid],{also:bn});
        var said='“'+projBase(f.path)+'” to the project “'+to+'”'
          +(projBase(path)===projBase(f.path)?''
            :' as “'+projBase(path)+'”');
        if(move) toastUndo('Moved '+said,'Undo',fdpUndoThis());
        else toast('Copied '+said,5000);
        projAfterDup();
      });
    });
  }
  /* The lists drawn again after a copy. `key`: the copy, which is picked as
     a file just made is, so F2 names it and not the original. */
  function projAfterDup(bn,key){
    if(key&&projOn()===bn){
      if($('#deck-folder')){projShowRow(bn,key);return;}
      pjtSel=key;
    }
    if(typeof pjtRender==='function') pjtRender();
    if($('#deck-folder')&&typeof folderPageDraw==='function') folderPageDraw();
  }
  /* a file of the project saved as a file of its own, where you choose */
  function projSaveFileAs(bn,id){
    var f=projFile(bn,id);
    if(!f) return;
    if(!window.showSaveFilePicker){projDownloadFile(bn,id);return;}
    var get=projKindOf(f)==='image'?projBlobGet(id).then(projDataBlob)
      :Promise.resolve(new Blob([f.text||''],{type:f.type||'text/plain'}));
    window.showSaveFilePicker({suggestedName:projBase(f.path)}).then(function(h){
      return get.then(function(blob){
        return h.createWritable().then(function(w){
          return Promise.resolve(w.write(blob)).then(function(){return w.close();});
        });
      }).then(function(){
        toast('Saved a copy of '+projBase(f.path)+' as '+(h.name||'a file')
          +'. The project keeps its own',6000);
      });
    }).catch(function(e){
      if(e&&e.name!=='AbortError')
        toast('Could not save it: '+((e&&e.message)||e),7000);
    });
  }
  /* a file in a window of its own, beside this one (57x-windows.js) */
  function pjtWinRow(m,bn,key,name){
    if(typeof winOpenNew!=='function') return;
    pjtMenuRow(m,bic('window'),'Open in a new window',function(){
      winOpenNew(bn,key);},
      '')
      .classList.add('pjt-win');
  }
  /* "Move to": every folder of the project, the one it is in ticked; no
     heading at all while there is nowhere else for it to go */
  function pjtMoveRows(m,bn,key){
    var b=projRec(bn),here='',self=key.indexOf('p:')===0?key.slice(2):null;
    if(key.indexOf('d:')===0){
      var mm=b.members.filter(function(x){return x.deck===key.slice(2);})[0];
      here=(mm&&mm.loc)||'';
    } else if(key.indexOf('f:')===0){
      var f=projFile(bn,key.slice(2));here=f?projParent(f.path):'';
    } else if(key.indexOf('a:')===0){
      var al=albGet(bn,key.slice(2));here=(al&&al.loc)||'';
    } else if(self!=null) here=projParent(self);
    var all={};
    projTreeModel(b,{}).forEach(function(r){if(r.k==='dir') all[r.path]=1;});
    var list=Object.keys(all).filter(function(d){
      return self==null||(d!==self&&d.indexOf(self+'/')!==0);}).sort(nameCmp);
    if(!here&&!list.length) return;
    menuHead(m,'move to');
    var top=pjtMenuRow(m,bic('folder'),'The top of the project',function(){
      projMoveTo(bn,key,'');});
    if(!here) top.classList.add('on');
    list.forEach(function(d){
      var r=pjtMenuRow(m,bic('folder'),d,function(){projMoveTo(bn,key,d);});
      if(d===here) r.classList.add('on');
    });
  }

  /* ---- Dragging rows onto folders (pointer events) --------------------- */
  function pjtDropDirAt(x,y){
    var el=document.elementFromPoint(x,y),host=$('#pjt-list');
    if(!el||!host||!host.contains(el)) return null;
    var row=el.closest&&el.closest('.pjt-row');
    if(!row) return '';
    var k=row.dataset.key||'';
    if(k.indexOf('p:')===0) return k.slice(2);
    /* a photo album, or a picture listed under it, takes a picture in
       (projMoveTo) */
    if(k.indexOf('a:')===0) return 'a:'+albIdOf(k);
    /* onto a file: into the folder it is in */
    var bn=projOn(),b=projRec(bn);
    if(k.indexOf('f:')===0){var f=projFile(bn,k.slice(2));return f?projParent(f.path):'';}
    if(k.indexOf('d:')===0&&b){
      var m=b.members.filter(function(x){return x.deck===k.slice(2);})[0];
      return (m&&m.loc)||'';
    }
    return '';
  }
  function pjtDown(e){
    if(e.button!==0) return;
    var row=e.target.closest&&e.target.closest('.pjt-row');
    if(!row) return;
    pjtDrag={row:row,x:e.clientX,y:e.clientY,on:false,to:null};
    document.addEventListener('pointermove',pjtMove,true);
    document.addEventListener('pointerup',pjtUp,true);
    document.addEventListener('keydown',pjtDragKey,true);
  }
  /* ---- A picture dragged out of the list onto the slide ----
     A picture file of the project dragged from the list and let go over
     the slide lands where it was let go, tied to the file; let go over a
     flip book, it is the book's next page. Only a slide deck's page (not
     a logbook, a board or notes), in the editor. */
  function pjtSlideAt(row,x,y){
    var k=pjtFileKey(row&&row.dataset.key||'');
    if(k.indexOf('f:')!==0||deckEl.hidden||mode!=='edit'||presKind(pres))
      return null;
    var f=projFile(projOn(),k.slice(2));
    if(!f||projKindOf(f)!=='image') return null;
    var el=document.elementFromPoint(x,y);
    if(!el||!stage.contains(el)||!el.closest('.slide')) return null;
    var fl=el.closest('.an-flip');
    return {id:f.id,flip:fl?+fl.getAttribute('data-idx'):-1};
  }
  function pjtSlideMark(t,x,y,row){
    stage.classList.toggle('pj-drop-slide',!!t);
    $$('.an-flip.pj-drop-flip',stage).forEach(function(e){
      e.classList.remove('pj-drop-flip');});
    if(t&&t.flip>=0){
      var fe=stage.querySelector('.an-flip[data-idx="'+t.flip+'"]');
      if(fe) fe.classList.add('pj-drop-flip');
    }
    var g=$('#pjt-ghost');
    if(!t){if(g) g.remove();return;}
    if(!g){
      g=document.createElement('div');g.id='pjt-ghost';g.className='pjt-ghost';
      document.body.appendChild(g);
    }
    var nm=(row.querySelector('.nm')||row).textContent.trim();
    g.textContent=(t.flip>=0?'Add as a page: ':'Put on the slide: ')+nm;
    g.style.left=(x+14)+'px';g.style.top=(y+12)+'px';
  }
  function projDropOnSlide(bn,id,x,y,fi){
    var f=projFile(bn,id);
    if(!f) return;
    projBlobGet(id).then(function(data){
      if(!data){toast('This picture is not stored in this browser');return;}
      var s=pres.slides[cur];
      if(!s) return;
      s.annots=s.annots||[];
      var fl=fi>=0?s.annots[fi]:null;
      if(fl&&fl.k==='flip'){
        var fr={src:data,pf:id},nm=flipNameOf(f.path);
        if(nm) fr.label=nm;
        fl.frames=flipFrames(fl).slice();fl.frames.push(fr);
        fl.at=fl.frames.length-1;
        markDirty();renderSlide();
        if(typeof renderFlipPane==='function') renderFlipPane();
        toast('Added “'+projBase(f.path)+'” as page '+fl.frames.length
          +' of the flip book');
        return;
      }
      var l=stage.querySelector('.annot-layer'),
        lr=l?l.getBoundingClientRect():null,ok=lr&&lr.width&&lr.height;
      var fit=newPicSize((f.w&&f.h)?f.h/f.w:0.75,ok?lr.width/lr.height:16/9),
        w=r2(fit.w),h=fit.h;
      var cx=ok?(x-lr.left)/lr.width*100:50,cy=ok?(y-lr.top)/lr.height*100:50;
      function r2(v){return Math.round(v*100)/100;}
      var img={k:'image',w:w,h:r2(h),src:data,pf:id,
        x:r2(pageKeep(cx-w/2,0,100-w)),y:r2(pageKeep(cy-h/2,0,100-h))};
      if(typeof refPfLabelTake==='function') refPfLabelTake(img);
      s.annots.push(img);
      markDirty();
      setTool('select');
      if(l){renderAnnots(l,s);selectAnnot(l,s.annots.length-1);}
      toast('Added “'+projBase(f.path)+'”');
    });
  }
  function pjtMark(dir){
    var host=$('#pjt-list');
    if(!host) return;
    $$('.dropping',host).forEach(function(r){r.classList.remove('dropping');});
    host.classList.toggle('dropping-top',dir==='');
    if(dir){
      var r=pjtRowFor(dir.indexOf('a:')===0?dir:'p:'+dir);
      if(r) r.classList.add('dropping');
    }
  }
  function pjtMove(e){
    if(!pjtDrag) return;
    if(!pjtDrag.on){
      if(Math.abs(e.clientX-pjtDrag.x)+Math.abs(e.clientY-pjtDrag.y)<6) return;
      pjtDrag.on=true;
      pjtDrag.row.classList.add('pj-dragging');
      document.body.classList.add('pj-drag-on');
    }
    e.preventDefault();
    var to=pjtDropDirAt(e.clientX,e.clientY),from=pjtDrag.row.dataset.key;
    /* a picture dragged out of an album goes onto the slide or into
       another album; its file stays in its folder */
    if(pjtFileKey(from)!==from&&(to||'').indexOf('a:')!==0) to=null;
    pjtDrag.to=to;
    pjtMark(to);
    pjtDrag.slide=pjtSlideAt(pjtDrag.row,e.clientX,e.clientY);
    pjtSlideMark(pjtDrag.slide,e.clientX,e.clientY,pjtDrag.row);
  }
  function pjtEnd(){
    document.removeEventListener('pointermove',pjtMove,true);
    document.removeEventListener('pointerup',pjtUp,true);
    document.removeEventListener('keydown',pjtDragKey,true);
    if(pjtDrag&&pjtDrag.row) pjtDrag.row.classList.remove('pj-dragging');
    document.body.classList.remove('pj-drag-on');
    pjtMark(null);
    pjtSlideMark(null);
    var host=$('#pjt-list');
    if(host) host.classList.remove('dropping-top');
  }
  function pjtUp(e){
    var d=pjtDrag;
    pjtEnd();
    pjtDrag=null;
    if(!d||!d.on) return;
    e.preventDefault();e.stopPropagation();
    /* the click this release makes is the drop's, not a click */
    var eat=function(ev){ev.stopPropagation();ev.preventDefault();
      document.removeEventListener('click',eat,true);};
    document.addEventListener('click',eat,true);
    setTimeout(function(){document.removeEventListener('click',eat,true);},0);
    if(d.slide){
      projDropOnSlide(projOn(),d.slide.id,e.clientX,e.clientY,d.slide.flip);
      return;
    }
    if(d.to==null) return;
    var bn=projOn();
    if(bn&&projMoveTo(bn,d.row.dataset.key,d.to)){
      if(d.to) pjtShutSet(bn,d.to,false);
      pjtSel=d.row.dataset.key.indexOf('p:')===0
        ?'p:'+projJoin(d.to,projBase(d.row.dataset.key.slice(2)))
        :d.row.dataset.key;
      pjtRender();
    }
  }
  function pjtDragKey(e){
    if(e.key!=='Escape') return;
    e.preventDefault();e.stopPropagation();
    pjtEnd();pjtDrag=null;
  }

  /* ---- The tree's keys: a tree, as the keyboard expects one ------------- */
  function pjtKey(e){
    var host=$('#pjt-list');
    var row=e.target.closest&&e.target.closest('.pjt-row');
    if(!row||!host) return;
    var rows=$$('.pjt-row',host),i=rows.indexOf(row);
    function go(j){
      var r=rows[Math.max(0,Math.min(rows.length-1,j))];
      if(r){e.preventDefault();pjtSelect(r,true);}
    }
    /* a folder, or a photo album with pictures */
    var dir=row.hasAttribute('aria-expanded');
    switch(e.key){
      case 'ArrowDown':go(i+1);break;
      case 'ArrowUp':go(i-1);break;
      case 'Home':go(0);break;
      case 'End':go(rows.length-1);break;
      case 'ArrowRight':
        if(dir&&row.getAttribute('aria-expanded')==='false'){
          e.preventDefault();pjtFold(row,true);}
        else go(i+1);
        break;
      case 'ArrowLeft':
        if(dir&&row.getAttribute('aria-expanded')==='true'){
          e.preventDefault();pjtFold(row,false);}
        break;
      case 'Enter':e.preventDefault();pjtOpen(row);break;
      case 'F2':e.preventDefault();projRename(projOn(),row.dataset.key);break;
      case 'Delete':
        e.preventDefault();
        var bn=projOn(),k=row.dataset.key;
        if(pjtFileKey(k)!==k) albTake(bn,albIdOf(k),pjtFileKey(k).slice(2));
        else if(k.indexOf('a:')===0) albDelete(bn,k.slice(2));
        else if(k.indexOf('f:')===0) projDeleteFile(bn,k.slice(2));
        else if(k.indexOf('p:')===0) projDeleteDir(bn,k.slice(2));
        else if(k.indexOf('d:')===0) projDeleteDeck(bn,k.slice(2));
        break;
      case 'ContextMenu':
        e.preventDefault();
        var r=row.getBoundingClientRect();
        pjtMenu(row,{clientX:r.left+24,clientY:r.bottom});
        break;
      default:
        if(e.key==='F10'&&e.shiftKey){
          e.preventDefault();
          var rr=row.getBoundingClientRect();
          pjtMenu(row,{clientX:rr.left+24,clientY:rr.bottom});
          return;
        }
        if(e.key==='Escape'){
          e.preventDefault();
          try{(stage||document.body).focus();}catch(err){}
          return;
        }
        return;
    }
    /* the editor never hears a key meant for the tree */
    e.stopPropagation();
  }

  /* ---- A file opened as a page, in the slide's place --------------------
     A picture, a references file, a text file and the list of every
     picture are pages, not decks: each opens over the editor (the ribbon
     rests, as it does under File control) and is a tab of its own. */
  /* `projPageNext`: the page an address names, in a project on its way
     (folderPageNow) */
  var projPageKey='',projPageBn='',projPageNoKeep=false,projPageNext='';
  /* A page of the project's own on screen: 'files' with File control up,
     'page' with a picture, a references file, a text file or an album up;
     '' with a file open. The file the editor holds under such a page is
     out of sight, so nothing outside the page acts on it or speaks of it:
     the ribbon, File, Present, the save menu, Search, the word count and
     the guides all ask here. */
  function projUp(){
    if(deckEl.hidden) return '';
    return $('#deck-folder')?'files'
      :(projPageKey&&projPageKey!=='empty')?'page':'';
  }
  /* what is drawn from it, as such a page comes or goes */
  var projUpWas='';
  function projUpSync(){
    var up=projUp();
    deckEl.classList.toggle('proj-up',!!up);
    /* the slide under it is out of sight, and Tab does not go there */
    stage.inert=!!up;
    /* (a notes page's rules hide the stage these pages are placed by) */
    deckEl.classList.toggle('kind-notes',!up&&presKind(pres)==='notes');
    /* File control up: the project's name is the tab on screen (app.js
       tgHead), and none of its files is */
    var fc=up==='files'?fdpName():'';
    document.body.classList.toggle('proj-files',!!fc);
    if(fc) document.body.dataset.projFiles=fc;
    else delete document.body.dataset.projFiles;
    if(typeof pjShowDraw==='function') pjShowDraw();
    if(up===projUpWas) return;
    projUpWas=up;
    setTimeout(renderPresTabs,0);
    if(typeof syncRibbonGroups==='function') syncRibbonGroups();
    if(typeof syncTabStrip==='function') syncTabStrip();
    if(typeof renderTargetBtn==='function') renderTargetBtn();
  }
  /* No file open means File control. The state is still `empty` (the
     presentation loaded under it is no tab and shows no slides), but the
     page over the editor is File control. It stays up until a file or a
     page is opened: a press outside, Escape or its own button does not
     close it, since nothing is behind it. */
  function projEmptyOpen(bn){
    projPageClose(true);
    if(typeof overviewClose==='function') overviewClose();
    projPageKey='empty';projPageBn=bn;
    deckEl.classList.add('pfp-empty');
    if($('#deck-folder')&&fdpFor!==bn) folderPageClose();
    if(!$('#deck-folder')) folderPage(bn);
    renderPresTabs();
    shtWas='';shtRender();
    /* the address is the project's now, not the file under the page */
    if(typeof routeSync==='function') routeSync();
  }
  /* The editor, opened under a project's page with whatever it holds. A
     collection or a saved view is put down first: it has no slides, and
     the editor would give it one. */
  function projEditorUnder(bn){
    if(!deckEl.hidden) return;
    var before=rawOpenNames().slice(),tabs=projTabsAll();
    if(isColPres(pres)||isViewPres(pres)){deckLeaving();deckNone();}
    openDeck('edit');
    /* (nor is a file of another project a tab of that project) */
    lsSet(PROJ_TABS_KEY,JSON.stringify(tabs),true);
    /* What the editor loaded under the page is not opened by this: no
       tab for the last file used (another project's, say), and the empty
       presentation a first visit starts with (in no store yet) is not
       kept. */
    rawOpenNames().forEach(function(n){
      if(n===bn||before.indexOf(n)>=0) return;
      closeOpenPresentation(n);
      if(pres&&pres.name===n&&!savedByName(n)
         &&!loadDraft(n)){
        cancelDraftWrite();
        var rc=[];
        try{rc=JSON.parse(lsGet(PRESENT_RECENT_KEY)||'[]');}catch(e){}
        if(Array.isArray(rc)) lsSet(PRESENT_RECENT_KEY,JSON.stringify(
          rc.filter(function(x){return x!==n;})));
        deckMetaDrop(n);
      }
    });
  }
  /* A project with no file of its own to load (a new, empty one) is made
     the project in hand on File control, over whatever the editor holds. */
  function projEmptyHand(bn){
    if(!bn||!projRec(bn)) return;
    projEditorUnder(bn);
    noteSessionOpen(bn);
    /* the file under the page, so that opening another one ends it */
    binderCtx={name:bn,under:pres&&pres.name};
    projOpenBare(bn);
  }
  /* A project opened from Home, the library, a file or Open opens with
     nothing open, on File control. */
  function projOpenBare(bn){
    if(!bn||!projRec(bn)) return;
    projTabsSet(bn,[]);
    projEmptyOpen(bn);
  }
  function projPageOpen(bn,key){
    if(!bn) return;
    if(key==='empty'){projEmptyOpen(bn);return;}
    if(typeof jnShut==='function') jnShut();
    if(typeof folderPageClose==='function'&&$('#deck-folder')) folderPageClose();
    if(typeof overviewClose==='function') overviewClose();
    var ov=$('#deck-pfile');
    if(!ov){
      ov=document.createElement('div');
      ov.className='deck-parts deck-pfile';ov.id='deck-pfile';
      ov.setAttribute('role','region');ov.tabIndex=-1;
      ov.hidden=true;
      ov.addEventListener('keydown',function(e){keysHeld(e,true);});
      deckEl.appendChild(ov);
      document.addEventListener('keydown',projPageKeyCap,true);
      window.addEventListener('resize',projPageFit);
    }
    projPageKey=key;projPageBn=bn;
    projTabAdd(bn,key);
    projUpSync();
    deckEl.classList.add('pfp-open');
    deckEl.classList.toggle('pfp-images-open',key==='g:images'
      ||key.indexOf('a:')===0);
    ov.hidden=false;
    projPageFit();
    projPageDraw();
    renderPresTabs();
    shtWas='';shtRender();
    if(typeof routeSync==='function') routeSync();
  }
  function projPageClose(quiet){
    var ov=$('#deck-pfile');
    if(ov){pjReadOff(ov);ov.remove();}
    document.removeEventListener('keydown',projPageKeyCap,true);
    window.removeEventListener('resize',projPageFit);
    deckEl.classList.remove('pfp-open','pfp-images-open','pfp-empty');
    var was=projPageKey;
    projPageKey='';projPageBn='';
    projUpSync();
    if(was){shtWas='';shtRender();}
    if(was&&!quiet) renderPresTabs();
  }
  function projPageFit(){
    var ov=$('#deck-pfile'),st=$('#deck-stage');
    if(!ov||!st) return;
    var rs=st.getBoundingClientRect(),left=rs.left,top=rs.top,
      bottom=rs.bottom,right=pageRightEdge(rs.right);
    /* Keep the project tabs and thumbnails accessible beside asset pages. */
    ov.style.position='fixed';
    ov.style.left=left+'px';ov.style.width=Math.max(200,right-left)+'px';
    ov.style.top=top+'px';ov.style.height=Math.max(160,bottom-top)+'px';
    pjReadFit();
  }
  /* a key from outside the page never reaches the slide under it (Delete
     took the picture you could not see); typing in the tree, the tabs
     and any field still works, and so do the file's own keys */
  function projPageKeyCap(e){
    var ov=$('#deck-pfile');
    if(!ov||ov.hidden){document.removeEventListener('keydown',projPageKeyCap,true);return;}
    /* File control, up over the page, has the keys: Undo taken here and
       there would be two steps (57v folderPageKey) */
    if($('#deck-folder')) return;
    /* in the project's show the page is read (57z2) */
    if(typeof pjShowOn==='function'&&pjShowOn()){pjReadKey(e);return;}
    var t=e.target,k=String(e.key).toLowerCase(),
      free=!(t&&t.closest&&t.closest('input,textarea,select,[role="dialog"],'
        +'[contenteditable="true"]'))&&!sheetHolds(e);
    /* Undo is the project's own here (10 histOnFiles) */
    if((e.ctrlKey||e.metaKey)&&!e.altKey&&(k==='z'||k==='y')&&free){
      e.preventDefault();e.stopPropagation();
      if(k==='y'||e.shiftKey) redo(); else undo();
      return;
    }
    if(free&&openKey(e)) return;
    if(ov.contains(t)) return;
    if(t&&t.closest&&t.closest('input,textarea,select,[contenteditable="true"],'
      +'#filespane,#top-tabstrip,#deck-sheets,.presrail,#ask-dlg,.sh-menu,.deck-overview,'
      +'[role="dialog"],#rbn-tabs,#deck-top-bar')) return;
    if(fileKey(e)) return;
    e.stopPropagation();
  }
  function pfEl(tag,cls,words){
    var e=document.createElement(tag);
    if(cls) e.className=cls;
    if(words!=null) e.textContent=words;
    return e;
  }
  function pfBtn(icon,label,title,fn,cls){
    var b=document.createElement('button');
    b.type='button';b.className='dbtn prt-b'+(cls?' '+cls:'');
    b.innerHTML=icon+' ';
    b.appendChild(document.createTextNode(label));
    b.title=title;
    b.addEventListener('click',function(e){e.stopPropagation();fn(b);});
    return b;
  }
  function projPageDraw(){
    var ov=$('#deck-pfile'),bn=projPageBn,key=projPageKey;
    if(!ov||!bn) return;
    var keepTop=ov.scrollTop,keepFocus=document.activeElement;
    var col=pfEl('div','ct-col pfp-col');
    col.id='pfp-col';
    /* with every file closed the last file's slides would stay down the
       side; with no file open there are no slides */
    var alb=key.indexOf('a:')===0;
    /* read, in the project's show (57z2): drawn, with nothing to change */
    if(key!=='empty'&&pjReadGot(bn,key)){
      deckEl.classList.remove('pfp-empty');
      pjReadDraw(ov,bn,key);
      return;
    }
    pjReadOff(ov);
    deckEl.classList.toggle('pfp-empty',key==='empty'
      ||(key!=='g:images'&&!alb&&!projFile(bn,key.slice(2))));
    if(key==='empty'){
      if($('#deck-folder')&&fdpFor===bn){folderPageDraw();return;}
      projEmptyOpen(bn);return;
    }
    else if(key==='g:images') projImagesPage(col,bn);
    else if(alb){
      /* an album gone from the project: nothing to show, so File control */
      if(!albGet(bn,key.slice(2))){projEmptyOpen(bn);return;}
      projImagesPage(col,bn,key.slice(2));
    }
    else {
      var f=projFile(bn,key.slice(2));
      /* a file gone from the project: nothing to show, so File control */
      if(!f){projEmptyOpen(bn);return;}
      else {
        var k=projKindOf(f);
        ov.setAttribute('aria-label',projBase(f.path));
        if(k==='image') projImagePage(col,bn,f);
        else if(k==='bib') projBibPage(col,bn,f);
        else projTextPage(col,bn,f);
      }
    }
    /* The references page keeps its field (and the caret in it) while the
       list beside it is redrawn, but not text that Refresh from source
       has just replaced. */
    var keep=projPageNoKeep||ov.__jvKey!==key?null:$('#pfp-src');
    projPageNoKeep=false;
    /* a picture's notes being typed into keep their field and caret too */
    var pnKeep=(keepFocus&&keepFocus.classList&&ov.contains(keepFocus)
      &&keepFocus.classList.contains('pn-text'))?keepFocus:null;
    /* the field being typed in is never taken out of the page, even for a
       moment: a field taken out and put back has lost its undo. The page
       around it is drawn anew instead (pfpAround). */
    var newSrc=col.querySelector('#pfp-src'),oldCol=$('#pfp-col');
    if(keep&&newSrc&&keepFocus===keep&&!newSrc.readOnly&&oldCol
       &&oldCol.parentNode===ov&&pfpAround(oldCol,col,keep,newSrc)){
      ov.scrollTop=keepTop;
      return;
    }
    ov.innerHTML='';
    ov.appendChild(col);
    ov.__jvKey=key;   /* the field kept only on its own file's page */
    if(pnKeep){
      var pnNew=[].filter.call(col.querySelectorAll('.pn-text'),function(t){
        return t.dataset.pn===pnKeep.dataset.pn;})[0];
      if(pnNew){
        pnNew.replaceWith(pnKeep);
        try{pnKeep.focus({preventScroll:true});}catch(e){}
      }
    }
    if(keep&&$('#pfp-src')&&keep!==$('#pfp-src')&&keepFocus===keep
       &&!$('#pfp-src').readOnly){
      $('#pfp-src').replaceWith(keep);
      try{keep.focus({preventScroll:true});}catch(e){}
    }
    ov.scrollTop=keepTop;
  }
  /* The new page's nodes put around the old page's field `keep`, in the
     place the new page has its own field `put`; false (and nothing
     changed) when the two are not at the same depth. */
  function pfpAround(oldCol,newCol,keep,put){
    var np=[],op=[],n;
    for(n=put;n&&n!==newCol;n=n.parentNode) np.unshift(n);
    for(n=keep;n&&n!==oldCol;n=n.parentNode) op.unshift(n);
    if(!n||np.length!==op.length) return false;
    var oP=oldCol,nP=newCol;
    np.forEach(function(nk,i){
      var ok=op[i],after=false;
      [].slice.call(oP.childNodes).forEach(function(c){
        if(c!==ok) oP.removeChild(c);});
      [].slice.call(nP.childNodes).forEach(function(c){
        if(c===nk){after=true;return;}
        if(after) oP.appendChild(c); else oP.insertBefore(c,ok);
      });
      if(ok!==keep) ok.className=nk.className;
      oP=ok;nP=nk;
    });
    oldCol.className=newCol.className;
    return true;
  }
  function projPageHead(col,icon,title,sub){
    var head=pfEl('div','prt-head pfp-head');
    var ic=pfEl('span','pfp-ic');ic.innerHTML=icon;
    head.appendChild(ic);
    var tt=pfEl('div','pfp-tt');
    tt.appendChild(pfEl('span','ovw-t',title));
    if(sub) tt.appendChild(pfEl('span','pfp-sub',sub));
    head.appendChild(tt);
    head.appendChild(pfEl('span','deck-spring'));
    col.appendChild(head);
    return head;
  }

  /* ---- A page of the project's own, on paper ----
     Ctrl+P on one, in the editor and in the show, where a logbook and
     notes are such a page too (57z2) and print as they do in the editor. A
     picture has a sheet to itself, and an album's go one under the other. */
  function projPagePrint(bn,key){
    var k=key.slice(0,2),id=key.slice(2),d=k==='d:'?folderDeck(id):null,
      one=k==='n:'?jnTabNote(key):null,f=k==='f:'?projFile(bn,id):null,
      pic=!!f&&projKindOf(f)==='image',alb=k==='a:'?albGet(bn,id):null,p;
    if(d&&presKind(d)==='logbook'){
      lkWith(d,function(){printDeck();});return;}
    if(d||one){
      jnPrintNotes((one?[one]:pjReadNotes(d)).map(function(n){
        return {note:n,page:d?d.name:jnTabParse(key).page};}),
        d?binderShort(bn,{deck:d.name}):jnName(one));
      return;
    }
    if(pic||alb||key==='g:images'){
      Promise.all((pic?[{f:f}]:alb?alb.pics.map(function(x){
        return {f:projFile(bn,x)};}):projImageRows(bn)).map(function(r){
          return r.src||(r.f?projBlobGet(r.f.id):'');})).then(function(l){
        l=l.filter(Boolean);
        if(!l.length){toast('There are no pictures to print');return;}
        pagePrint('pfp-print',pic?projBase(f.path):alb?alb.name:'All images',
          'img{display:block;margin:0 auto 6mm;max-width:100%;max-height:'
          +(pic?'97vh':'46vh')+';break-inside:avoid}',l.map(function(s){
            return '<img src="'+esc(s).replace(/"/g,'&quot;')+'">';}).join(''));
      });
      return;
    }
    p=f&&!kitIsFile(f)&&!tplIsFile(f)&&(f.text||'').trim()
      &&pjReadPart(bn,key,null,null);
    if(!p){toast('There is nothing on this page to print');return;}
    pagePrint('pfp-print',p.name,'body{overflow-wrap:anywhere}'
      +'pre{white-space:pre-wrap;font:10pt/1.5 ui-monospace,monospace}'
      +'a{color:inherit}h1:first-child{margin-top:0}',
      '<h1>'+esc(p.name)+'</h1>'+p.el.innerHTML);
  }
  /* ---- A picture's page ---------------------------------------------- */
  function projImagePage(col,bn,f){
    var uses=projUsesOf(bn,f.id);
    projPageHead(col,bic('image'),projBase(f.path),f.path
      +(f.w?(', '+f.w+' × '+f.h+' px'):'')+(f.size?(', '+projSizeWords(f.size)):''));
    var acts=pfEl('div','pfp-acts');
    var pp=projPutOn(bn);
    if(pp) acts.appendChild(pfBtn(bic('image'),'Put on the '+pp.word,
      '',
      function(){projPlaceImage(bn,f.id);}));
    /* (a file taken from your computer has Replace… on its source's line) */
    if(!f.from||f.from.k!=='file')
      acts.appendChild(pfBtn(bic('upload'),'Replace','Use another picture from '
        +'this computer instead',
        function(){projReplaceAsk(bn,f.id);}));
    acts.appendChild(pfBtn(bic('download'),'Download','Save the picture to this computer',function(){projDownloadFile(bn,f.id);}));
    /* a label to refer to it by before it is placed */
    if(typeof refPfLabelAsk==='function')
      acts.appendChild(pfBtn(bic('tag'),f.lbl?'Label: '+f.lbl.split(' ')[0]:'Label',
        'Give the picture a label to refer to',
        function(){refPfLabelAsk(bn,f.id);}));
    acts.appendChild(pfBtn(bic('pen'),'Rename','',function(){
      projRename(bn,'f:'+f.id);}));
    acts.appendChild(pfBtn(bic('trash'),'Delete','Delete the file from the project',
      function(){projDeleteFile(bn,f.id);},'warn'));
    col.appendChild(acts);
    /* where it was taken from, and whether that changed since */
    if(f.from) projSrcLine(col,bn,f);
    var fig=pfEl('div','pfp-pic');
    var im=document.createElement('img');
    im.alt=projBase(f.path);
    fig.appendChild(im);
    col.appendChild(fig);
    projBlobGet(f.id).then(function(d){
      if(d) im.src=d; else fig.appendChild(pfEl('p','pfp-hint',
        'This picture is not stored in this browser.'));
    });
    col.appendChild(pfEl('div','np-lab','Used in'));
    col.appendChild(projUsesList(bn,uses,'Not used on any slide yet.'));
  }
  function projUsesList(bn,uses,none){
    var ul=pfEl('div','pfp-uses');
    if(!uses.length){ul.appendChild(pfEl('span','pfp-hint',none));return ul;}
    var by={};
    uses.forEach(function(u){(by[u.deck]||(by[u.deck]=[])).push(u.slide);});
    Object.keys(by).forEach(function(d){
      var sl=by[d].filter(function(x,i,a){return a.indexOf(x)===i;})
        .sort(function(a,c){return a-c;});
      sl.forEach(function(s){
        var b=document.createElement('button');
        b.type='button';b.className='pfp-use';
        var pw=(typeof presFacts==='function'&&(presFacts(d)||{}).kind==='logbook')
          ?'page':'slide';
        b.textContent=binderShort(bn,{deck:d})+' › '+pw+' '+(s+1);
        b.title='Go to '+pw+' '+(s+1)+' of “'+binderShort(bn,{deck:d})+'”';
        b.addEventListener('click',function(e){
          e.stopPropagation();projGoTo(bn,d,s);});
        ul.appendChild(b);
      });
    });
    return ul;
  }
  function projGoTo(bn,deck,slide){
    if(projPageKey) projPageClose(true);
    projTabAdd(bn,'d:'+deck);
    if(binderCtx&&binderCtx.name===bn&&!deckEl.hidden) binderShow(deck,slide);
    else binderOpen(bn,deck,slide);
    renderPresTabs();
  }
  function projDownloadFile(bn,id){
    var f=projFile(bn,id);
    if(!f) return;
    var get=projKindOf(f)==='image'?projBlobGet(id)
      :Promise.resolve('data:'+(f.type||'text/plain')+';charset=utf-8,'
        +encodeURIComponent(f.text||''));
    get.then(function(href){
      if(!href){toast('This file is not stored in this browser');return;}
      var a=document.createElement('a');
      a.href=href;a.download=projBase(f.path);
      document.body.appendChild(a);a.click();a.remove();
    });
  }
  /* ---- Pictures on slides, tied to a file of the project ----
     A picture put on a slide from the project is an ordinary picture (its
     bytes in the deck, so the deck opens anywhere) with `pf`, the file it
     came from. All images uses `pf` to show where each file is used, and
     Refresh uses it to put a replaced file's new bytes back. A flip book's
     pages that are pictures count as pictures. */
  function projEachImage(d,fn){
    (d&&d.slides||[]).forEach(function(s,si){
      (function walk(v){
        if(!v||typeof v!=='object') return;
        if(Array.isArray(v)){v.forEach(walk);return;}
        if(v.k==='image'&&typeof v.src==='string') fn(v,si);
        if(v.k==='flip'&&Array.isArray(v.frames)) v.frames.forEach(function(f){
          if(f&&typeof f.src==='string'&&/^data:image\//.test(f.src)) fn(f,si);});
        Object.keys(v).forEach(function(k){
          var x=v[k];
          if(x&&typeof x==='object') walk(x);
        });
      })(s);
    });
  }
  function projDeckOf(name){
    return (pres&&pres.name===name)?pres:(loadDraft(name)||savedByName(name));
  }
  function projUsesOf(bn,id){
    var b=projRec(bn),out=[];
    (b?b.members:[]).forEach(function(m){
      var d=projDeckOf(m.deck);
      projEachImage(d,function(a,si){
        if(a.pf===id) out.push({deck:m.deck,slide:si,a:a});});
    });
    return out;
  }
  /* every use of file `id` takes its bytes as they are now, in every file
     of the project except those kept read only in it. A file another
     window is editing is changed by that window (winOpSend), or its next
     save would overwrite the change; a closed file is also written to its
     own file on disk. Resolves to the number of uses changed. */
  function projRefreshUses(bn,id,quiet){
    var b=projRec(bn);
    return projBlobGet(id).then(function(data){
      if(!data){if(!quiet) toast('This file is not stored in this browser');return 0;}
      var n=0,drew=false;
      function swap(d){
        var k=0;
        projEachImage(d,function(a){
          if(a.pf!==id||a.src===data) return;
          /* The original kept beside a smaller copy named the old picture,
             which is no longer this one's. Its bytes stay in the store: a
             copy of the picture (a flip book's frame, a duplicate) shares
             the key and keeps its original by it, and undoing this puts
             the key back. */
          a.src=data;delete a.okey;k++;
        });
        return k;
      }
      function count(d){
        var k=0;
        projEachImage(d,function(a){if(a.pf===id&&a.src!==data) k++;});
        return k;
      }
      function closed(deck){
        var k2=0;
        var hit=closedDeckEdit(deck,function(d){
          var k=swap(d);k2=Math.max(k2,k);return k>0;});
        if(hit&&typeof folderOweDeck==='function') folderOweDeck(deck);
        return hit?k2:0;
      }
      (b?b.members:[]).forEach(function(m){
        if(m.ro) return;
        var here=!!(pres&&pres.name===m.deck);
        var ro=here&&typeof winReadOnly==='function'&&winReadOnly(m.deck);
        if(here&&!ro){
          var k=swap(pres);
          if(k){n+=k;markDirty();drew=true;}
          return;
        }
        var held=typeof winHolderOf==='function'&&winHolderOf(m.deck);
        if(ro||held){
          var k3=count(here?pres:projDeckOf(m.deck));
          if(!k3) return;
          n+=k3;
          winOpSend(m.deck,'pfuses',{bn:bn,id:id},function(){closed(m.deck);});
          return;
        }
        n+=closed(m.deck);
      });
      var ae=document.activeElement;
      if(drew&&!deckEl.hidden&&!(ae&&ae.isContentEditable)) renderSlide();
      if(!quiet) toast(n?('Refreshed '+n+' picture'+(n===1?'':'s'))
        :'Nothing to refresh',4000);
      albPicDraw();
      return n;
    });
  }
  /* the picture onto the slide of the file under the page. `said`: what
     the toast says instead (a paste says what became of it); `into`: the
     empty frame it fills, when one asked; `then`: run once it is placed,
     with it selected */
  function projPlaceImage(bn,id,said,into,then){
    var f=projFile(bn,id);
    if(!f) return;
    projBlobGet(id).then(function(data){
      if(!data){toast('This picture is not stored in this browser');return;}
      if(projPageKey) projPageClose(true);
      renderPresTabs();
      var ar=(f.w&&f.h)?f.h/f.w:0.75;
      if(into) aimAtFrame(into);
      placeImage(data,ar,{pf:id,name:projBase(f.path)});
      toast(said||('Added “'+projBase(f.path)+'”'),
        said?6000:4000);
      if(then) then();
    });
  }

  /* ---- A picture of the project, used again ----
     * Image (the Insert tab) in a project opens the project's
       pictures (From files in 45b-insert-picture.js, beside From
       computer, From notebook and From web).
     * Copy on a picture of the project puts it on the clipboard as a
       picture copied off a slide is (30 clipPutPicture). Ctrl+V in any
       file of the project pastes it tied to the file (`pf`), and a
       picture copied off a slide keeps its tie the same way. Pasted
       outside the project, the tie goes (projPicTieHere).
     * A picture going into the project that it already has (the same
       picture under any name, or another at the same place) is asked
       about (projDupAsk).
     * A picture pasted or dropped from this computer into a project
       becomes a file of the project's images folder under the file's name
       (projPasteTakes); a screenshot, which has none, is named for when it
       was pasted. A browser never says which folder a file was in, so the
       path a picture gets is its place in the project. File size has the
       switch. */
  /* the project of the file on screen, '' outside one (a group of
     documents keeps no files) */
  function projPicProject(){
    var bn=projMine(),b=bn&&projRec(bn);
    return (b&&!b.group)?bn:'';
  }
  /* is `id` a file of the project of the file on screen? */
  function projPicTieHere(id){
    var bn=projPicProject();
    return !!(bn&&projFile(bn,id));
  }
  /* Pictures brought from another file: a tie to a picture file this
     project does not hold goes. `list`: slides, or objects. */
  function projPicUntie(list){
    projEachImage({slides:list},function(a){
      if(a.pf&&!projPicTieHere(a.pf)) delete a.pf;});
  }
  /* COPY: the picture of the project onto the clipboard */
  function projPicCopy(bn,id){
    var f=projFile(bn,id);
    if(!f) return;
    projBlobGet(id).then(function(data){
      if(!data){toast('This picture is not stored in this browser');return;}
      clipPutPicture({k:'image',src:data,pf:id},
        (f.w&&f.h)?f.h/f.w:0.75);
      toast('Copied “'+projBase(f.path)+'”. Ctrl+V puts it on a slide',7000);
    });
  }
  /* COPY: several pictures of the project at once, each tied to its file */
  function projPicsCopy(bn,ids){
    var fs=ids.map(function(id){return projFile(bn,id);}).filter(function(f){
      return f&&projKindOf(f)==='image';});
    if(!fs.length) return;
    Promise.all(fs.map(function(f){return projBlobGet(f.id);})).then(function(ds){
      var list=[];
      ds.forEach(function(d,i){
        var f=fs[i];
        if(d) list.push({a:{k:'image',src:d,pf:f.id},
          ar:(f.w&&f.h)?f.h/f.w:0.75});
      });
      if(!list.length){toast('These pictures are not stored in this browser');return;}
      clipPutPictures(list);
      toast('Copied '+(list.length===1?'“'+projBase(fs[0].path)+'”'
          :list.length+' pictures')+'. Ctrl+V puts '
        +(list.length===1?'it':'them')+' on a slide',7000);
    });
  }
  /* Which picture of the project is this one? Each picture's length and
     last characters are kept once read (projSigs, by file id and size),
     and only a picture that matches those is read whole and compared.
     Pictures in the store are read straight from it, never all held in
     memory. Returns the project's file, or null. */
  var projSigs={};
  function projSigOf(s){return s.length+':'+s.slice(-64);}
  function projDupFind(bn,data){
    var b=projRec(bn),sig=projSigOf(data);
    var list=(b&&b.files||[]).filter(function(f){
      return projKindOf(f)==='image';});
    return list.reduce(function(p,f){
      return p.then(function(hit){
        if(hit) return hit;
        var k=projSigs[f.id];
        var known=(k&&k.size===f.size)?Promise.resolve(k.sig)
          :(projBlobs[f.id]?Promise.resolve(projBlobs[f.id])
            :idbGet(projBlobKey(f.id)).catch(function(){return '';}))
            .then(function(d){
              if(typeof d!=='string'||!d) return '';
              projSigs[f.id]={size:f.size,sig:projSigOf(d)};
              return projSigs[f.id].sig;
            });
        return known.then(function(s){
          if(s!==sig) return null;
          return projBlobGet(f.id).then(function(d){return d===data?f:null;});
        });
      });
    },Promise.resolve(null));
  }
  /* A picture going into the project at `want` that the project already
     has: the same picture anywhere in the project, or another picture at
     `want`. Returns {use: id} (the project's picture, kept once),
     {replace: id} (the new picture in place of the project's), {add: 1}
     or {skip: 1}; {} for a picture the project does not have. In an upload
     of several, one answer of each kind applies to the rest (`taken`,
     57y). */
  function projDupAsk(bn,want,file,taken){
    taken=taken||{};
    return projReadData(file).then(function(data){
      return projDupFind(bn,data).then(function(same){
        var b=projRec(bn),lw=want.toLowerCase();
        var at=(b&&b.files||[]).filter(function(f){
          return projKindOf(f)==='image'&&f.path.toLowerCase()===lw;})[0]||null;
        if(!same&&!at) return {};
        var kind=same?'same':'path',memo=taken.dupAns||(taken.dupAns={});
        if(memo[kind]) return memo[kind](same,at);
        var note=taken.many?'The same answer goes for the others.':'';
        return new Promise(function(res){
          function done(f){if(taken.many) memo[kind]=f;res(f(same,at));}
          if(same) askYes({title:'The project has this picture already',
            what:'“'+projBase(want)+'” is the same picture as '+same.path
              +' in the project “'+bn+'”. Used again, the picture is kept '
              +'once in the project, and every use is linked to '
              +same.path+'.',
            note:note,ok:'Use '+projBase(same.path)+' again',
            alt:'Add a second copy',
            cancel:taken.paste?'Do not paste':'Do not add'},function(y){
            done(y===true?function(s){return {use:s.id};}
              :y==='alt'?function(){return {add:1};}
              :function(){return {skip:1};});
          });
          else askYes({title:'“'+at.path+'” is in the project already',
            what:'The project “'+bn+'” has a different picture at '+at.path
              +'. Replacing it changes every use of '+projBase(at.path)+'. Keeping '
              +'both gives the new file a new name.',
            note:note,ok:'Replace picture',alt:'Keep both',
            cancel:'Use the project’s picture'},function(y){
            done(y===true?function(s,a){return {replace:a.id};}
              :y==='alt'?function(){return {add:1};}
              :function(s,a){return {use:a.id};});
          });
        });
      });
    });
  }
  /* ---- A project picture is kept once on disk ----
     A project kept as a folder writes each picture as a real file
     (images/plot.png), and each presentation's file would otherwise hold
     the picture again. So a presentation's file names a picture of the
     project instead of holding it, when the picture on the slide is
     exactly the project's file: the file's one entry for the picture (the
     File size table, covering every use on the slides and in the
     versions) is a small reference picture. The reference is a real SVG
     that says in words which project picture it stands for and where the
     project keeps it, and it carries the file's id (`jvpf=`), so a file
     opened alone shows what is missing.
     Opening the project puts the pictures back from this browser's store,
     which the folder's picture files fill (projHydrate, after the
     folder's pictures are read; projAbsorb after a download or the desktop
     app's reading; and when a presentation is shown). Only that file is
     written this way: a copy saved elsewhere, a download and a file saved
     by Save as each hold every picture (60 junoviewFileHtml's `member`,
     57v folderMemberOf). File size has the switch (on). */
  function projRefPic(id,path){
    function esc(t){return String(t).replace(/[&<>"]/g,function(c){
      return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
    var svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 180">'
      +'<rect x="-4000" y="-4000" width="8320" height="8180" fill="#eef2f5"/>'
      +'<rect x="5" y="5" width="310" height="170" rx="6" fill="none" '
      +'stroke="#7d8fa1" stroke-width="2" stroke-dasharray="9 7"/>'
      +'<g font-family="system-ui,Segoe UI,Arial,sans-serif" font-size="15" '
      +'fill="#2f4254" text-anchor="middle">'
      +'<text x="160" y="70">Kept in the project’s folder as</text>'
      +'<text x="160" y="96" font-family="monospace">'+esc(path)+'</text>'
      +'<text x="160" y="122">Open the project to see it here</text>'
      +'</g></svg>';
    return 'data:image/svg+xml;jvpf='+id+';base64,'
      +btoa(unescape(encodeURIComponent(svg)));
  }
  /* the id of the project's file a reference stands for, '' for none */
  function projRefId(src){
    if(typeof src!=='string'||src.lastIndexOf('data:image/svg+xml;jvpf=',0)!==0)
      return '';
    var m=/^data:image\/svg\+xml;jvpf=([A-Za-z0-9_.-]{1,80});base64,/.exec(src);
    return m?m[1]:'';
  }
  /* What a file of project `bn` writes in place of a picture: for each
     picture of `d` tied to a file of the project whose bytes it is exactly
     (the bytes held here: placed, pasted or put back from the project),
     the file's reference. Returns a function from a string to its
     reference (or undefined), or null when there is nothing to name or
     File size says no. */
  function projMemberSwap(bn,d){
    if(typeof fszProjOnce==='function'&&!fszProjOnce()) return null;
    var b=projRec(bn);
    if(!b||b.group) return null;
    var refs=[];   /* [bytes, reference]: few, so a list */
    (Array.isArray(d)?d:[d]).forEach(function(x){
      projEachImage(x,function(a){
        var bytes=a.pf&&projBlobs[a.pf];
        if(!bytes||a.src!==bytes) return;
        a.src=bytes;   /* the same characters: the one string, held once */
        if(refs.some(function(r){return r[0]===bytes;})) return;
        var f=projFile(bn,a.pf);
        if(f) refs.push([bytes,projRefPic(f.id,f.path)]);
      });
    });
    if(!refs.length) return null;
    return function(s){
      for(var i=0;i<refs.length;i++)
        if(refs[i][0].length===s.length&&refs[i][0]===s) return refs[i][1];
      return undefined;
    };
  }
  /* the bytes of each picture of project `bn` that the presentations
     `names` use, read into memory for projMemberSwap to compare with */
  function projPrefetch(bn,names){
    var ids={};
    (names||[]).forEach(function(nm){
      projEachImage(projDeckOf(nm),function(a){
        if(a.pf&&!projBlobs[a.pf]&&projFile(bn,a.pf)) ids[a.pf]=1;});
    });
    return Promise.all(Object.keys(ids).map(function(id){
      return projBlobGet(id);}));
  }
  /* the ids every reference in a presentation stands for */
  function projRefsIn(d,ids){
    (function walk(v){
      if(typeof v==='string'){var id=projRefId(v);if(id) ids[id]=1;return;}
      if(!v||typeof v!=='object') return;
      if(Array.isArray(v)){for(var i=0;i<v.length;i++) walk(v[i]);return;}
      Object.keys(v).forEach(function(k){walk(v[k]);});
    })(d&&d.slides);
    return ids;
  }
  /* each reference in a presentation made the picture again; the number */
  function projRefsSwap(d,got){
    var n=0;
    (function walk(o){
      if(!o||typeof o!=='object') return;
      var ks=Array.isArray(o)?null:Object.keys(o),len=ks?ks.length:o.length,
        i,k,v,id;
      for(i=0;i<len;i++){
        k=ks?ks[i]:i;v=o[k];
        if(typeof v==='string'){
          id=projRefId(v);
          if(id&&got[id]){o[k]=got[id];n++;}
        } else if(v&&typeof v==='object') walk(v);
      }
    })(d&&d.slides);
    return n;
  }
  /* Every file of project `bn` with its pictures back. Not an edit: the
     file on disk already names those pictures, so nothing is owed to it
     and no undo step is made. Returns how many presentations changed. */
  function projHydrate(bn,ask){
    var b=projRec(bn);
    if(!b||b.group) return Promise.resolve(0);
    var names=(typeof folderFlat==='function'?folderFlat(bn):b.members)
      .map(function(m){return m.deck;}).filter(Boolean);
    var want={};
    names.forEach(function(nm){projRefsIn(projDeckOf(nm),want);});
    var ids=Object.keys(want);
    if(!ids.length) return Promise.resolve(0);
    var got={};
    return Promise.all(ids.map(function(id){
      return projBlobGet(id).then(function(s){if(s) got[id]=s;});
    })).then(function(){
      /* one this browser does not hold is read from the folder, where it
         is a file at its path */
      var miss=ids.filter(function(id){return !got[id]&&projFile(bn,id);});
      return miss.length?projDiskPics(bn,miss,got,ask):null;
    }).then(function(){
      var n=0,drew=false;
      names.forEach(function(nm){
        if(pres&&pres.name===nm){
          if(projRefsSwap(pres,got)){n++;drew=true;}
          return;
        }
        if(typeof closedDeckEdit==='function'&&closedDeckEdit(nm,function(d){
          return projRefsSwap(d,got)>0;})) n++;
      });
      if(drew){
        if(typeof scheduleDraftWrite==='function') scheduleDraftWrite();
        var ae=document.activeElement;
        if(!deckEl.hidden&&!(ae&&ae.isContentEditable)) renderSlide();
      }
      return n;
    });
  }
  /* Pictures `ids` of project `bn` read from the project's folder on disk
     into `got` and into the store. A folder this browser may no longer
     read without asking is asked for on a click: `ask` is that click, or
     the reply offers one (at most once a minute a project, as every
     presentation shown hydrates). */
  var projPicsAskedAt={};
  function projDiskPics(bn,ids,got,ask){
    if(typeof folderDiskName!=='function'||!folderDiskName(bn))
      return Promise.resolve();
    return folderDirOf(bn).then(function(h){
      if(!h) return;
      return (ask?permReadAsk(h):permReadOK(h)).then(function(ok){
        if(!ok){
          var now=Date.now();
          if(!ask&&now-(projPicsAskedAt[bn]||0)>60000){
            projPicsAskedAt[bn]=now;
            toastActs('The pictures of “'+bn+'” are on disk. Allow this browser to '
              +'read them.',
              [['Show the pictures',function(){projHydrate(bn,true);}]],
              20000);
          }
          return;
        }
        return Promise.all(ids.map(function(id){
          var f=projFile(bn,id);
          return projDiskEntry(h,projPathNorm(f&&f.path)).then(function(fh){
            return fh?fh.getFile():null;
          }).then(function(file){
            return file?projReadData(file):'';
          }).then(function(d){
            if(!d) return;
            got[id]=d;
            return projBlobPut(id,d);
          }).catch(function(){});
        }));
      });
    }).catch(function(){});
  }
  /* the presentation shown, when it names pictures of its project (a
     presentation opened, a version gone back to, a file opened from the
     folder before the folder's pictures were read) */
  function projHydrateHere(){
    if(!pres) return;
    var bn=projPicProject();
    var ids=Object.keys(projRefsIn(pres,{}));
    if(!ids.length) return;
    /* a file opened on its own still has a project that keeps its
       pictures: each comes from this browser's store or that folder */
    if(!bn){ids.forEach(projRefLoad);return;}
    projHydrate(bn).then(function(){
      Object.keys(projRefsIn(pres,{})).forEach(projRefLoad);});
  }
  /* ---- A picture of a project is drawn from the project ----
     A picture that still wears its reference when it is drawn takes its
     bytes from this browser's store, or else from the folder of the
     project that has the file, whichever project is open, or none. An
     undo step, a slide pasted, a version gone back to or a file read
     again can each bring a reference back after the opening put the
     pictures back, so every drawing asks (picSrc, a flip book's page),
     not only the opening. Not an edit: the file on disk names the
     picture either way. */
  var projRefAsked={};
  function projRefFix(o){
    var id=o&&projRefId(o.src);
    if(!id) return;
    /* only a picture tied to a file was ever written as its reference */
    if(!o.pf) o.pf=id;
    if(projBlobs[id]){o.src=projBlobs[id];return;}
    projRefLoad(id);
  }
  function projRefLoad(id){
    /* one look a minute for a picture nowhere to be found */
    if(projRefAsked[id]&&Date.now()-projRefAsked[id]<60000) return;
    projRefAsked[id]=Date.now();
    projBlobGet(id).then(function(s){
      return s||projRefFromDisk(id);
    }).then(function(s){
      if(!s||!pres) return;
      delete projRefAsked[id];
      var got={};got[id]=s;
      if(!projRefsSwap(pres,got)) return;
      if(typeof scheduleDraftWrite==='function') scheduleDraftWrite();
      var ae=document.activeElement;
      if(!deckEl.hidden&&!(ae&&ae.isContentEditable)) renderSlide();
      if(typeof renderFilm==='function') renderFilm();
    },function(){});
  }
  /* the folder of the project the file is in: the project on screen
     first, then any project this browser knows that has the file */
  function projRefFromDisk(id){
    var bn=projPicProject();
    if(!(bn&&projFile(bn,id))){
      bn='';
      savedNameList().concat(draftNames()).forEach(function(nm){
        if(bn) return;
        var f=presFacts(nm);
        if(f&&f.kind==='binder'&&projFile(nm,id)) bn=nm;
      });
    }
    if(!bn) return Promise.resolve('');
    var got={};
    return projDiskPics(bn,[id],got,false).then(function(){
      return got[id]||'';});
  }
  /* the name a screenshot is given, which has none of its own */
  function projPasteName(file){
    var t=String((file&&file.type)||'image/png').toLowerCase();
    var ext={'image/jpeg':'jpg','image/svg+xml':'svg','image/gif':'gif',
      'image/webp':'webp','image/bmp':'bmp','image/avif':'avif'}[t]||'png';
    var d=new Date();
    function two(n){return (n<10?'0':'')+n;}
    return 'pasted '+d.getFullYear()+'-'+two(d.getMonth()+1)+'-'
      +two(d.getDate())+' '+two(d.getHours())+'.'+two(d.getMinutes())+'.'
      +two(d.getSeconds())+'.'+ext;
  }
  /* A picture pasted or dropped from this computer into a project: a file
     of the project's images folder, then placed on the slide tied to the
     file. Returns true when it is taken (the paste is then this
     function's). */
  function projPasteTakes(file,said){
    if(!file||!/^image\//i.test(file.type||'')) return false;
    if(typeof fszProjPics==='function'&&!fszProjPics()) return false;
    var bn=projPicProject();
    if(!bn||deckEl.hidden||mode!=='edit') return false;
    /* an empty frame that asked for it is filled once the file is made */
    var into=takeObjInto();
    var nm=pasteNameOf(file)||projPasteName(file),f2=file;
    if(nm!==file.name){
      try{f2=new File([file],nm,{type:file.type,
        lastModified:file.lastModified||Date.now()});}catch(e){f2=file;}
    }
    var deck=pres&&pres.name;
    projUploadMany(bn,'images',[{file:f2}],{paste:true,placed:true})
      .then(function(keys){
      var k=(keys||[]).filter(function(x){return x.indexOf('f:')===0;})[0];
      if(!k) return;
      /* the file on screen is still the one pasted into */
      if(!pres||pres.name!==deck||deckEl.hidden) return;
      var f=projFile(bn,k.slice(2));
      projPlaceImage(bn,k.slice(2),f?('Pasted as '+f.path+', a picture of '
        +'the project'):'',into);
      if(said) said();
    });
    return true;
  }

  /* ---- All images: every picture in the project ----
     A generated page: a table with the image, its size, where it is used,
     its file path and a refresh button. It is every picture the project's
     files show, not its images folder, so there are two kinds of row: each
     picture file of the project that a slide uses, with every slide using
     it; and each picture that is only inside a presentation (pasted, or
     added from this computer), the same picture used twice listed once.
     `withUnused` adds the picture files no slide uses (the Image pop-up's
     own list, to place one). Refresh: a file's uses take the file as it is
     now; a picture added from a file on this computer is read from that
     file again. */
  function projImageRows(bn,withUnused){
    var b=projRec(bn),rows=[],bySrc={};
    var have=Object.create(null),uses=Object.create(null);
    if(!b) return rows;
    (b.files||[]).forEach(function(f){
      have[f.id]=1;
      if(projKindOf(f)!=='image') return;
      uses[f.id]=[];
      rows.push({k:'file',f:f,uses:uses[f.id]});
    });
    /* each presentation is read once, for the files' uses and the pictures
       only inside it, rather than once per file */
    b.members.forEach(function(m){
      var d=projDeckOf(m.deck);
      projEachImage(d,function(a,si){
        if(a.pf&&uses[a.pf]) uses[a.pf].push({deck:m.deck,slide:si,a:a});
        if(a.pf&&have[a.pf]) return;
        var key=a.src.length+':'+a.src.slice(-64);
        var r=bySrc[key];
        if(!r){
          r=bySrc[key]={k:'inside',src:a.src,uses:[],fname:a.fname||'',
            linked:!!a.fkey,bytes:Math.round(a.src.length*0.75)};
          rows.push(r);
        }
        r.uses.push({deck:m.deck,slide:si,a:a});
        if(a.fkey) r.linked=true;
        if(a.fname&&!r.fname) r.fname=a.fname;
      });
    });
    return withUnused?rows:rows.filter(function(r){return r.uses.length;});
  }
  /* `albId`: a photo album's page, the same page for the album's
     pictures (57y2) */
  function projImagesPage(col,bn,albId){
    var alb=albId?albGet(bn,albId):null;
    /* every picture of the project, the files no slide uses yet too */
    var rows=projImageRows(bn,true);
    if(alb){
      rows=albRows(bn,alb,rows);
      albPageTop(col,bn,alb,rows);
    } else projImagesTop(col,bn,rows);
    if(!rows.length){
      col.appendChild(pfEl('p','pfp-hint',alb?('No pictures in the album '
        +'yet. Add pictures, or drop some here.')
        :'The project has no pictures yet.'));
      return;
    }
    projImagesBody(col,bn,rows,alb);
  }
  /* All images' own head and buttons */
  function projImagesTop(col,bn,rows){
    var nFile=rows.filter(function(r){return r.k==='file';}).length,
      nIn=rows.length-nFile,said=[];
    if(nFile) said.push(nFile+' picture file'+(nFile===1?'':'s'));
    if(nIn) said.push(nIn+' picture'+(nIn===1?'':'s')
      +' inside its presentations');
    projPageHead(col,bic('image'),'All images','In “'+bn+'”'
      +(said.length?': '+said.join(' and '):''));
    var ov=$('#deck-pfile');
    if(ov) ov.setAttribute('aria-label','All images');
    if(!rows.length) return;
    var acts=pfEl('div','pfp-acts');
    /* every picture held only inside a presentation becomes a file of the
       images folder, kept once in the project's folder with every use tied
       to the file */
    var inside=projImageRows(bn).filter(function(r){return r.k==='inside'
      &&/^data:image\//.test(r.src);});
    var every=pfBtn(bic('folder'),'Every picture as a file','Save the pictures inside files as files of their own',function(){projInsideAll(bn);});
    every.id='pfp-every-file';
    if(inside.length) acts.appendChild(every);
    acts.appendChild(pfBtn(bic('reload'),'Refresh all','Read every picture again from where it came from',
      function(){projRefreshAll(bn);}));
    col.appendChild(acts);
    projSrcCheckAll(bn);
  }
  /* the pictures: a list, a grid, or each with its notes */
  function projImagesBody(col,bn,rows,alb){
    var albId=alb?alb.id:'';
    /* image size preference (data-isz) */
    var pref=projImgPrefs();
    col.setAttribute('data-isz',pref.size);
    var vw=pfEl('div','pfp-acts pfp-imgview');
    var head=col.querySelector('.pfp-head');
    /* found by name, narrowed to one file (45b picAllBar) */
    var pairs=[],picApply=null;
    function choice(lab,words,key,val,icon){
      var b=pfBtn(icon?bic(icon):'',words,lab+': '+words,function(){
        projImgPrefsSet(key,val);projPageDraw();});
      b.setAttribute('aria-pressed',String(pref[key]===val));
      return b;
    }
    vw.appendChild(pfEl('span','pfp-vlab','View'));
    vw.appendChild(choice('View','List','view','list','outline'));
    vw.appendChild(choice('View','Pictures','view','grid','image'));
    vw.appendChild(choice('View','Notes','view','notes','notes'));
    vw.appendChild(pfEl('span','pfp-vlab','Picture size'));
    [['s','Small'],['m','Medium'],['l','Large']].forEach(function(p){
      vw.appendChild(choice('Picture size',p[1],'size',p[0]));});
    if(head) head.appendChild(vw); else col.appendChild(vw);
    picApply=picAllBar(bn,col,pairs);
    if(pref.view==='notes'){
      pnBoard(col,bn,rows,{alb:albId},pairs);
      picApply();
      return;
    }
    if(pref.view==='grid'){
      var grid=pfEl('div','pfp-grid');grid.id='pfp-images';
      rows.forEach(function(r){
        var t=document.createElement('button');
        t.type='button';t.className='pfp-tile pfp-'+r.k;
        var im=document.createElement('img');im.alt='';
        if(r.k==='file'){
          t.dataset.id=r.f.id;
          projBlobGet(r.f.id).then(function(d){if(d) im.src=d;});
        } else im.src=r.src;
        t.appendChild(im);
        var nm=r.k==='file'?projBase(r.f.path)
          :('Inside “'+binderShort(bn,{deck:r.uses[0].deck})+'”');
        t.appendChild(pfEl('span','pfp-tile-nm',nm));
        t.title='See more about this picture';
        t.addEventListener('click',function(e){
          e.stopPropagation();projImgPop(bn,r,albId);});
        t.addEventListener('contextmenu',function(e){
          e.preventDefault();picRowMenu(bn,r,e,albId);});
        grid.appendChild(t);
        pairs.push([t,r]);
      });
      col.appendChild(grid);
      picApply();
      return;
    }
    var tb=document.createElement('table');tb.className='pfp-table';
    tb.id='pfp-images';
    var th=document.createElement('thead');
    var hr=document.createElement('tr');
    ['Image','Size','Used in','Path',''].forEach(function(h){
      hr.appendChild(pfEl('th','',h));});
    th.appendChild(hr);tb.appendChild(th);
    var body=document.createElement('tbody');
    rows.forEach(function(r){
      var tr=document.createElement('tr');
      tr.className='pfp-img-row pfp-'+r.k;
      tr.addEventListener('contextmenu',function(e){
        if(e.target.closest&&e.target.closest('button')) return;
        e.preventDefault();picRowMenu(bn,r,e,albId);});
      pairs.push([tr,r]);
      var c1=pfEl('td','pfp-thumb-c');
      var im=document.createElement('img');im.alt='';im.className='pfp-thumb';
      c1.appendChild(im);tr.appendChild(c1);
      var c2=pfEl('td','pfp-size');
      tr.appendChild(c2);
      var c3=pfEl('td','pfp-used');
      c3.appendChild(projUsesList(bn,r.uses,'Not used yet'));
      tr.appendChild(c3);
      var c4=pfEl('td','pfp-path');
      var c5=pfEl('td','pfp-act');
      if(r.k==='file'){
        var f=r.f;
        tr.dataset.id=f.id;
        var pb=document.createElement('button');
        pb.type='button';pb.className='pfp-pathb';pb.textContent=f.path;
        pb.title='Open '+f.path;
        pb.addEventListener('click',function(e){
          e.stopPropagation();projTabShow(bn,'f:'+f.id);});
        c4.appendChild(pb);
        if(f.from){
          var fw=pfEl('span','pfp-from-cell',' from '+(f.from.k==='nb'
            ?('the notebook “'+(f.from.nbtitle||splitRef(f.from.ref)[0])+'”')
            :(f.from.name||projBase(f.path))));
          /* (only news: the source changed since it was taken) */
          var bdg=projSrcBadge(f.id);
          if(bdg&&projSrcState(f.id)==='changed'){
            fw.appendChild(document.createTextNode(' '));fw.appendChild(bdg);}
          c4.appendChild(fw);
        }
        c2.textContent=(f.w?(f.w+' × '+f.h+' px\n'):'')+projSizeWords(f.size||0);
        projBlobGet(f.id).then(function(d){if(d) im.src=d;});
        /* the size the picture is, once it is loaded */
        im.addEventListener('load',function(){
          c2.textContent=im.naturalWidth+' × '+im.naturalHeight+' px\n'
            +projSizeWords(f.size||Math.round(im.src.length*0.75));
        });
        /* One Refresh: a picture taken from somewhere is read from there
           again, every use taking the new picture; a picture with no source
           puts the file as it is back into its uses. None where there is
           nothing to do. */
        var rb=pfBtn(bic('reload'),'Refresh',f.from?'Read '+projSrcWhat(f)+' again'
        :'Use the file as it is now, everywhere',function(){
            if(f.from) projSrcRefresh(bn,f.id); else projRefreshUses(bn,f.id);});
        if(f.from||r.uses.length) c5.appendChild(rb);
        /* Put on the slide puts it on the slide behind this page; Copy, to
           paste into any file of the project */
        var add1=projImgAddBtn(bn,r);
        if(add1) c5.insertBefore(add1,c5.firstChild);
        c5.appendChild(pfBtn(bic('copy'),'Copy','Copy the picture, to paste on '
          +'a slide',function(){projPicCopy(bn,f.id);}));
        if(alb) c5.appendChild(pfBtn(bic('minus'),'Take out',
          'Take the picture out of the album',
          function(){albTake(bn,albId,f.id);}));
      } else {
        im.src=r.src;
        c2.textContent=projSizeWords(r.bytes);
        im.addEventListener('load',function(){
          c2.textContent=im.naturalWidth+' × '+im.naturalHeight+' px\n'
            +projSizeWords(r.bytes);
        });
        var first=r.uses[0];
        c4.appendChild(pfEl('span','pfp-in','Inside “'
          +binderShort(bn,{deck:first.deck})+'”'
          +(r.fname?(', from '+r.fname):'')));
        /* (a picture pasted with no file behind it has nothing to read) */
        if(r.linked) c5.appendChild(pfBtn(bic('reload'),'Refresh','Read '
        +(r.fname||'the file')+' again',function(){
            projRefreshInside(bn,r);}));
        var add2=projImgAddBtn(bn,r);
        if(add2) c5.appendChild(add2);
        c5.appendChild(pfBtn(bic('copy'),'Copy','Copy the picture, to paste on '
          +'a slide',function(){projInsideCopy(r);}));
        c5.appendChild(pfBtn(bic('folder'),'Save as file','Save the picture as '
          +'a file in the images folder',function(){projInsideToFile(bn,r);}));
      }
      tr.appendChild(c4);tr.appendChild(c5);
      body.appendChild(tr);
    });
    tb.appendChild(body);
    var wrap=pfEl('div','pfp-table-wrap');
    wrap.appendChild(tb);
    col.appendChild(wrap);
    picApply();
  }
  /* All images' view and picture size, this browser's (a convenience) */
  var PFP_IMG_KEY=PFX+'pfp-images';
  function projImgPrefs(){
    var o=null;
    try{o=JSON.parse(lsGet(PFP_IMG_KEY)||'null');}catch(e){o=null;}
    o=(o&&typeof o==='object')?o:{};
    return {view:['grid','notes'].indexOf(o.view)>=0?o.view:'list',
      size:['s','m','l'].indexOf(o.size)>=0?o.size:'s'};
  }
  function projImgPrefsSet(k,v){
    var p=projImgPrefs();p[k]=v;
    lsSet(PFP_IMG_KEY,JSON.stringify(p),true);
  }
  /* one picture of All images, in a pop-up: the picture large, its size,
     where it is used, where it is kept, its notes, and what can be done
     with it. `albId`: the photo album it was opened from. */
  function projImgPop(bn,r,albId){
    var ov=$('#deck-pfile'); if(!ov) return;
    var old=$('#pfp-pop'); if(old) old.remove();
    var file=r.k==='file';
    var name=file?projBase(r.f.path)
      :('Inside “'+binderShort(bn,{deck:r.uses[0].deck})+'”');
    var bg=pfEl('div','pfp-pop');bg.id='pfp-pop';
    var card=pfEl('div','pfp-pop-card');
    card.setAttribute('role','dialog');card.setAttribute('aria-modal','true');
    card.setAttribute('aria-label',name);
    /* the page behind may show the picture's notes too: drawn again when
       they changed in here */
    var notes0=JSON.stringify(pnTabsOf(bn,pnKeyOf(r)));
    function close(){
      pnFlush();bg.remove();
      if($('#deck-pfile .pn-board')
         &&JSON.stringify(pnTabsOf(bn,pnKeyOf(r)))!==notes0) albPicDraw();
    }
    var hd=pfEl('div','pfp-pop-head');
    hd.appendChild(pfEl('span','pfp-pop-t',name));
    hd.appendChild(pfEl('span','deck-spring'));
    var x=pfBtn(bic('exit'),'Close','Close (Esc)',close);
    hd.appendChild(x);
    card.appendChild(hd);
    var body=pfEl('div','pfp-pop-body');
    var pic=pfEl('div','pfp-pop-pic');
    var im=document.createElement('img');im.alt=name;pic.appendChild(im);
    body.appendChild(pic);
    var info=pfEl('dl','pfp-pop-info');
    function item(k,v){
      info.appendChild(pfEl('dt','',k));
      var dd=pfEl('dd','');
      if(typeof v==='string') dd.textContent=v; else dd.appendChild(v);
      info.appendChild(dd);return dd;
    }
    var bytes=file?(r.f.size||0):r.bytes;
    var sz=item('Size',projSizeWords(bytes));
    im.addEventListener('load',function(){
      sz.textContent=im.naturalWidth+' × '+im.naturalHeight+' px, '
        +projSizeWords(bytes||Math.round(im.src.length*0.75));
    });
    if(file) projBlobGet(r.f.id).then(function(d){if(d) im.src=d;});
    else im.src=r.src;
    item('Used in',projUsesList(bn,r.uses,'Not used yet'));
    if(file) item('File',r.f.path);
    else item('Kept','Inside the presentation'+(r.fname?(', from '+r.fname):'')
      +': no file of its own');
    var side=pfEl('div','pfp-pop-side');
    side.appendChild(info);
    side.appendChild(pnEditor(bn,r,{rows:6,close:close}));
    body.appendChild(side);
    card.appendChild(body);
    var acts=pfEl('div','pfp-acts pfp-pop-acts');
    var addP=projImgAddBtn(bn,r,close);
    if(addP) acts.appendChild(addP);
    acts.appendChild(pfBtn(bic('copy'),'Copy','Copy the picture, to paste on a '
      +'slide',function(){
        close();if(file) projPicCopy(bn,r.f.id); else projInsideCopy(r);}));
    var keep=pfBtn(bic('album')||bic('image'),'Save to folder or photo album',
      '',function(b){
        var rc=b.getBoundingClientRect();
        close();
        picKeepAsk(bn,r,{clientX:rc.left,clientY:rc.top});
      });
    keep.id='pfp-pop-keep';
    acts.appendChild(keep);
    var inAlb=albId&&file?albGet(bn,albId):null;
    if(inAlb&&inAlb.pics.indexOf(r.f.id)>=0)
      acts.appendChild(pfBtn(bic('minus'),'Take out of the album',
        'Keep the picture in the project',function(){
          close();albTake(bn,albId,r.f.id);}));
    if(file){
      acts.appendChild(pfBtn(bic('open'),'Open the picture’s page','Replace, download, '
        +'rename or delete the picture',function(){
          close();projTabShow(bn,'f:'+r.f.id);}));
      if(r.f.from||r.uses.length) acts.appendChild(pfBtn(bic('reload'),
        'Refresh',r.f.from?'Read '+projSrcWhat(r.f)+' again'
        :'Use the file as it is now, everywhere',function(){
          close();
          if(r.f.from) projSrcRefresh(bn,r.f.id); else projRefreshUses(bn,r.f.id);
        }));
    } else {
      if(r.linked) acts.appendChild(pfBtn(bic('reload'),'Refresh','Read '
        +(r.fname||'the file')+' again',function(){
          close();projRefreshInside(bn,r);}));
      acts.appendChild(pfBtn(bic('folder'),'Save as file','Save the picture as '
        +'a file in the images folder',function(){close();projInsideToFile(bn,r);}));
    }
    card.appendChild(acts);
    bg.appendChild(card);
    bg.addEventListener('click',function(e){if(e.target===bg) close();});
    bg.addEventListener('keydown',function(e){
      if(e.key==='Escape'){e.preventDefault();e.stopPropagation();close();}});
    ov.appendChild(bg);
    try{x.focus({preventScroll:true});}catch(e){}
  }
  /* The file of the project that was on screen before this page, for a
     picture to be put on: {word:'slide', where:'slide 3 of “Talk”'}. Null
     with none of its files open, or with notes, which have no slide. */
  function projPutOn(bn){
    if(!pres||!pres.slides||!pres.slides.length||deckEl.hidden
       ||presKind(pres)==='notes'
       ||projTabs(bn).indexOf('d:'+pres.name)<0) return null;
    var w=isLogbook()?'page':isStarboard()?'board':'slide';
    return {word:w,where:(w==='board'?'':w+' '+(cur+1)+' of ')
      +'“'+binderShort(bn,{deck:pres.name})+'”'};
  }
  /* PUT ON THE SLIDE: the picture onto the slide of the file behind the
     page, a file of the project tied to the file */
  function projImgAddBtn(bn,r,before){
    var pp=projPutOn(bn);
    if(!pp) return null;
    var b=pfBtn(bic('image'),'Put on the '+pp.word,'',function(){
        if(before) before();
        projImgAdd(bn,r);
      });
    b.classList.add('pfp-add');
    return b;
  }
  /* `then`: run once it is placed, with it selected */
  function projImgAdd(bn,r,then){
    if(r.k==='file'){projPlaceImage(bn,r.f.id,'',null,then);return;}
    projInsideAr(r).then(function(ar){
      if(projPageKey) projPageClose(true);
      var from=null;
      (r.uses||[]).forEach(function(u){
        if(!from&&u.a&&u.a.fkey) from={key:u.a.fkey,name:u.a.fname||r.fname||''};});
      placeImage(r.src,ar,from);
      toast('Added '+(r.fname?('“'+r.fname+'”'):'the picture'));
      if(then) then();
    });
  }
  /* the height over the width of a picture inside a presentation */
  function projInsideAr(r){
    return new Promise(function(res){
      var im=new Image();
      im.onload=function(){
        res(im.naturalWidth?im.naturalHeight/im.naturalWidth:0.75);};
      im.onerror=function(){res(0.75);};
      im.src=r.src;
    });
  }
  /* COPY: a picture inside a presentation onto the clipboard, as one
     copied off a slide is */
  function projInsideCopy(r){
    projInsideAr(r).then(function(ar){
      var o={k:'image',src:r.src};
      if(r.fname) o.fname=r.fname;
      clipPutPicture(o,ar);
    });
  }
  function projRefreshAll(bn){
    var linked=projImageRows(bn).filter(function(r){
      return r.k==='inside'&&r.linked;});
    /* each file with a source is read again (projSrcRefreshAll says which
       need a click), then the pictures added from this computer inside the
       presentations */
    return projSrcRefreshAll(bn).then(function(){
      return linked.reduce(function(p,r){
        return p.then(function(){return projRefreshInside(bn,r,true);});
      },Promise.resolve());
    }).then(albPicDraw);
  }
  /* a picture added from a file on this computer, read again where it is
     on screen -- the deck's own Refresh (refreshLinkedImages) for the
     file on screen; another file of the project is opened first */
  function projRefreshInside(bn,r,quiet){
    var onScreen=r.uses.filter(function(u){
      return pres&&u.deck===pres.name&&u.a.fkey;});
    var others=r.uses.filter(function(u){
      return !(pres&&u.deck===pres.name);});
    if(!onScreen.length){
      if(!quiet) toast('Open “'+binderShort(bn,{deck:(others[0]||r.uses[0]).deck})
        +'” to read its picture from this computer again',6000);
      return Promise.resolve(0);
    }
    var list=[];
    (pres.slides||[]).forEach(function(sl,si){
      (sl.annots||[]).forEach(function(a,ai){
        if(onScreen.some(function(u){return u.a===a;}))
          list.push({si:si,ai:ai,a:a});});
    });
    return refreshLinkedImages(list).then(function(res){
      var ok=(res&&res.ok)||0;
      if(ok){markDirty();renderSlide();}
      if(!quiet) toast(ok?('Read '+ok+' picture'+(ok===1?'':'s')+' again')
        :'The file could not be read again',5000);
      if(!quiet) albPicDraw();
      return ok;
    });
  }
  /* a picture inside the presentations made a file of the project: every
     use of it tied to the new file */
  /* Every picture as a file: each picture only inside a presentation of
     the project, one after another, as the slides show it. The same
     picture in several presentations is one row of All images, so one
     file. Asked first, because it changes every presentation using a
     picture. */
  function projInsideAll(bn){
    var rows=projImageRows(bn).filter(function(r){
      return r.k==='inside'&&/^data:image\//.test(r.src);});
    if(!rows.length) return;
    var uses=rows.reduce(function(n,r){return n+r.uses.length;},0);
    askYes({title:'Save '+rows.length+' picture'+(rows.length===1?'':'s')
      +' as files in the project?',
      what:'Each picture that is only inside a presentation of “'+bn+'” ('
        +uses+' use'+(uses===1?'':'s')+') becomes a file in the project’s images '
          +'folder.',
      ok:'Make the files',cancel:'Not now'},function(y){
      if(y!==true) return;
      var made=0;
      rows.reduce(function(p,r){
        return p.then(function(){return projInsideToFile(bn,r,true);})
          .then(function(path){if(path) made++;},function(){});
      },Promise.resolve()).then(function(){
        toast(made+' picture'+(made===1?'':'s')+' kept as files of the '
          +'project, in its images folder',6000);
        albPicDraw();
      });
    });
  }
  /* `shown` (Every picture as a file): the picture as the slides show it,
     not the full-size original, so the file is the slides' own picture,
     kept once in the folder in place of each copy. `dir`: the folder it
     goes in (Save to folder or photo album), else the images folder. Its
     notes follow it. */
  function projInsideToFile(bn,r,shown,dir){
    if(dir==null) dir='images';
    var b=projRec(bn),ext=(/^data:image\/(png|jpeg|gif|webp|svg\+xml)/i
      .exec(r.src)||[])[1]||'png';
    ext=ext.toLowerCase()==='jpeg'?'jpg':ext.toLowerCase()==='svg+xml'?'svg'
      :ext.toLowerCase();
    var base=(r.fname||'').replace(/\.[^.]+$/,'')||'picture';
    var path=projFreePath(b,projJoin(dir,projPathNorm(base)+'.'+ext));
    var id=projNewId();
    /* the full-size original (not the smaller copy on the slide), and the
       file of this computer it was added from, which becomes its source */
    var fk=(r.uses.filter(function(u){return u.a.fkey;})[0]||{}).a;
    var full=shown?Promise.resolve(r.src)
      :originalOf(r.uses[0]&&r.uses[0].a).then(function(d){return d||r.src;});
    var hand=fk?idbGet(fk.fkey).catch(function(){return null;}):Promise.resolve(null);
    /* ...with its time and size as it is now, read without asking (the
       check called a source with neither "changed since") */
    var meta=hand.then(function(h){
      if(!h||!h.getFile) return null;
      return permReadOK(h).then(function(ok){
        return ok?h.getFile().then(function(file){
          return {mod:file.lastModified,size:file.size};}):null;
      }).catch(function(){return null;});
    });
    return Promise.all([full,hand,meta]).then(function(got){
      var data=got[0],h=got[1],mt=got[2]||{};
      return projImageDims(data).then(function(wh){
      return projBlobPut(id,data).then(function(){
        if(h) projSrcHandlePut(id,h);
        projEdit(bn,function(x){
          var o={id:id,path:path,type:PROJ_TYPES[ext]||'image/png',
            size:Math.round((data.length-data.indexOf(',')-1)*0.75)||r.bytes};
          if(wh.w){o.w=wh.w;o.h=wh.h;}
          var fr=fk&&r.fname?projFromNorm({k:'file',name:r.fname,mod:mt.mod,
            size:mt.size}):null;
          if(fr) o.from=fr;
          x.files.push(o);
          if(dir&&x.dirs.indexOf(dir)<0) x.dirs=projDirsNorm(x.dirs.concat([dir]));
          pnMoveKey(x,'s:'+picSig(r.src),'f:'+id);
        });
        projDirty(bn,id);
        var decks={};
        r.uses.forEach(function(u){decks[u.deck]=1;});
        Object.keys(decks).forEach(function(dn){
          function tie(d){
            var k=0;
            projEachImage(d,function(a){
              if(a.src!==r.src||(a.pf&&projFile(bn,a.pf))) return;
              a.pf=id;delete a.fkey;k++;});
            return k;
          }
          if(pres&&pres.name===dn){if(tie(pres)) markDirty();}
          else closedDeckEdit(dn,function(d){return tie(d)>0;});
        });
        if(!shown) toast('Kept in the project as '+path,5000);
        if(!shown) albPicDraw();
        return path;
      });
      });
    });
  }

  /* ---- A references (.bib) file's page ----
     The project's .bib files are its library: every presentation of the
     project cites from them (bibAll, 23-citations.js) and the Citations
     pane lists them. This page is the file itself: its BibTeX to edit,
     and each entry with Cite, which puts [@key] where you were in the file
     you came from. */
  /* What is typed in the field of a .bib or text file's page is kept when
     the typing stops, and owed until then (quietOwe): a save, or the page
     reloaded, a moment after the last word has that word too.
     `keep` puts the field's words in the file and `then` draws what shows
     them. */
  var projTextT=0,projTextWait=null;
  function projTextFlush(){
    var keep=projTextWait;
    projTextWait=null;quietPaid(projTextFlush);
    if(keep) keep();
  }
  /* words waiting are not kept: the file's were read again or replaced */
  function projTextDrop(){
    clearTimeout(projTextT);projTextWait=null;quietPaid(projTextFlush);
  }
  function projTextTyped(ta,keep,then){
    ta.addEventListener('input',function(){
      clearTimeout(projTextT);
      if(projTextWait!==keep) projTextFlush();   /* another file's */
      projTextWait=keep;quietOwe(projTextFlush);
      projTextT=setTimeout(function(){
        projTextFlush();if(then) then();},450);
    });
  }
  function projBibPage(col,bn,f){
    var got=bibParse(f.text||''),keys=Object.keys(got.entries);
    /* its folder only when it is in one: the name is the title above */
    projPageHead(col,bic('quote'),projBase(f.path),
      (f.path!==projBase(f.path)?f.path+', ':'')+keys.length
      +' source'+(keys.length===1?'':'s')
      +(got.bad?(', '+got.bad+' could not be read'):''));
    var back=projBackDeck(bn);
    var acts=pfEl('div','pfp-acts');
    acts.appendChild(pfBtn(bic('plus'),'Add reference',
      'Type in a source',function(){
        projBibTarget=f.id;citeEditEntry(null);}));
    acts.appendChild(pfBtn(bic('link'),'Add by DOI','Look up a DOI and add the '
      +'reference',function(){
        projBibTarget=f.id;citeAddByDoi();}));
    acts.appendChild(pfBtn(bic('upload'),'Import .bib','Add the references in a BibTeX file',function(){
        projBibTarget=f.id;citeFilePick(null);}));
    acts.appendChild(pfBtn(bic('download'),'Download','Save the file to this computer',function(){projDownloadFile(bn,f.id);}));
    acts.appendChild(pfBtn(bic('pen'),'Rename','',function(){
      projRename(bn,'f:'+f.id);}));
    acts.appendChild(pfBtn(bic('trash'),'Delete','Delete the file from the project',
      function(){projDeleteFile(bn,f.id);},'warn'));
    /* opens every reference in Junoview, with this project's picked */
    acts.appendChild(pfBtn(bic('quote'),'All references','See every source you have',function(){
        if(APP&&typeof APP.refsShow==='function')
          APP.refsShow({view:'proj',proj:bn});}));
    col.appendChild(acts);
    var two=pfEl('div','pfp-bib');
    var left=pfEl('div','pfp-bib-src');
    left.appendChild(pfEl('div','np-lab','BibTeX'));
    var ta=document.createElement('textarea');
    ta.id='pfp-src';ta.className='pfp-src';ta.spellcheck=false;
    ta.value=f.text||'';
    ta.setAttribute('aria-label','The BibTeX of '+projBase(f.path));
    /* A file kept in step with a file on your computer stays so until it
       is changed here, which unties it. Refresh from source drops an edit
       still waiting. */
    projTextTyped(ta,function(){projTextKeep(bn,f.id,ta.value);},function(){
      projPageDraw();
      if(!deckEl.hidden) renderSlide();
    });
    if(f.from) projSrcTextLine(left,bn,f);
    left.appendChild(ta);
    two.appendChild(left);
    var right=pfEl('div','pfp-bib-list');
    right.appendChild(pfEl('div','np-lab','Sources'
      +(back?('. Cite puts [@key] in “'+binderShort(bn,{deck:back})+'”'):'')));
    if(!keys.length) right.appendChild(pfEl('p','pfp-hint','No sources yet.'));
    var used=(typeof citeOrder==='function'&&back===(pres&&pres.name))?citeOrder():{};
    keys.sort().forEach(function(k){
      var e=got.entries[k];
      var r=pfEl('div','pfp-ref');
      var tt=pfEl('div','pfp-ref-t');
      tt.appendChild(pfEl('span','pfp-key','[@'+k+']'));
      if(used[k]) tt.appendChild(pfEl('span','pfp-cited','cited'));
      tt.appendChild(pfEl('span','pfp-ref-w',bibFormat(e)));
      r.appendChild(tt);
      var cb=pfBtn(bic('quote'),'Cite',back?'Cite the reference in “'
        +binderShort(bn,{deck:back})+'”':'Open a file to cite the reference in',function(){projCite(bn,k);});
      cb.disabled=!back;
      r.appendChild(cb);
      right.appendChild(r);
    });
    two.appendChild(right);
    col.appendChild(two);
  }
  /* the file the page was opened over -- the one Cite cites in */
  function projBackDeck(bn){
    var b=projRec(bn);
    return (b&&pres&&pres.name&&b.members.some(function(m){
      return m.deck===pres.name;}))?pres.name:'';
  }
  /* a selected text box (or a logbook's caret) takes the citation; with
     neither, the slide gets a small text box holding it, selected -- a
     Cite never ends in "select something first" */
  function projCite(bn,key){
    var deck=projBackDeck(bn);
    if(!deck) return;
    projPageClose(true);
    renderPresTabs();
    if(typeof routeSync==='function') routeSync();
    setTimeout(function(){
      var s=pres.slides[cur];
      var a=(s&&typeof selAnnot==='number')?(s.annots||[])[selAnnot]:null;
      var lb=typeof isLogbook==='function'&&isLogbook();
      if(lb||(a&&a.k==='text')){citeInsert(key);return;}
      if(!s) return;
      s.annots=s.annots||[];
      s.annots.push({k:'text',x:8,y:82,w:50,h:8,size:2.6,text:'[@'+key+']'});
      markDirty();
      setTool('select');
      var l=stage.querySelector('.annot-layer');
      if(l){renderAnnots(l,s);selectAnnot(l,s.annots.length-1);}
      toast('Cited in a new text box on slide '+slideNo(cur),5000);
    },40);
  }
  /* a text file's words, kept */
  function projTextSet(bn,id,text){
    projDirty(bn,id);
    projEdit(bn,function(r){
      r.files.forEach(function(x){if(x.id===id){x.text=text;x.size=text.length;}});
    });
    projBibMemo=null;
  }
  /* words typed on the file's page, which unties it from its source */
  function projTextKeep(bn,id,text){
    var f=projFile(bn,id);
    if(!f||f.text===text) return;
    projTextSet(bn,id,text);
    if(f.from) projSrcUntie(bn,id,true);
  }
  function projTextPage(col,bn,f){
    projPageHead(col,bic('text'),projBase(f.path),f.path+', '
      +projSizeWords((f.text||'').length));
    var acts=pfEl('div','pfp-acts');
    acts.appendChild(pfBtn(bic('download'),'Download','Save the file to this computer',function(){projDownloadFile(bn,f.id);}));
    acts.appendChild(pfBtn(bic('pen'),'Rename','',function(){
      projRename(bn,'f:'+f.id);}));
    acts.appendChild(pfBtn(bic('trash'),'Delete','Delete the file from the project',
      function(){projDeleteFile(bn,f.id);},'warn'));
    col.appendChild(acts);
    var ta=document.createElement('textarea');
    ta.id='pfp-src';ta.className='pfp-src pfp-text';ta.spellcheck=true;
    ta.value=f.text||'';
    ta.setAttribute('aria-label','The words of '+projBase(f.path));
    if(f.from) projSrcTextLine(col,bn,f);
    projTextTyped(ta,function(){projTextKeep(bn,f.id,ta.value);});
    col.appendChild(ta);
  }

  /* ---- The project's references, for citing ----
     Every .bib file of the project on screen, read once per change of its
     text. A deck's own library (pres.bib) still counts, and wins for a key
     both have because it is more specific. */
  var projBibMemo=null,projBibTarget='';
  function projBibFiles(){
    var bn=projMine(),b=projRec(bn);
    return b?(b.files||[]).filter(function(f){return projKindOf(f)==='bib';}):[];
  }
  function projBibEntries(){
    var fs=projBibFiles();
    var sig=fs.map(function(f){return f.id+':'+(f.text||'').length+':'
      +(f.text||'').slice(-40)+(f.from?':s':'');}).join('|');
    if(projBibMemo&&projBibMemo.sig===sig) return projBibMemo;
    var all={},src={};
    /* a key in a file kept in step with your computer and in one of the
       project's own: the project's own wins, since it is where a change to
       the entry is written */
    fs.filter(function(f){return !f.from;}).concat(fs.filter(function(f){
      return f.from;})).forEach(function(f){
      var e=bibParse(f.text||'').entries;
      Object.keys(e).forEach(function(k){
        if(!all[k]){all[k]=e[k];src[k]=f;}});
    });
    projBibMemo={sig:sig,all:all,src:src};
    return projBibMemo;
  }
  /* The .bib a new reference goes into: the one whose page asked, else the
     project's first not kept in step with a file on your computer, else
     its first, else none (the deck keeps it). Every upload is kept in
     step, so a change made with the page's buttons lands in the file and
     unties it, as typing does (projSrcUntie). */
  function projBibInto(){
    var all=projBibFiles();
    if(!all.length) return null;
    var t=projBibTarget&&all.filter(function(f){return f.id===projBibTarget;})[0];
    return t||all.filter(function(f){return !f.from;})[0]||all[0];
  }
  /* one entry as BibTeX (the same shape citeBibText writes) */
  function projBibEntryText(k,e){
    var fs=Object.keys(e||{}).filter(function(x){
      return x!=='type'&&e[x]!=null&&String(e[x]).trim();});
    return '@'+((e&&e.type)||'misc')+BIB_OPEN+k+',\n'
      +fs.map(function(x){return '  '+x+' = '+bibValue(e[x],x);}).join(',\n')
      +'\n'+BIB_CLOSE;
  }
  /* where each entry's text is in a .bib: [{key, a, b}] */
  function projBibSpans(text){
    var src=String(text||''),out=[],i=0;
    while(i<src.length){
      var at=src.indexOf('@',i);
      if(at<0) break;
      var open=src.indexOf(BIB_OPEN,at);
      if(open<0) break;
      var depth=0,end=-1;
      for(var j=open;j<src.length;j++){
        if(src[j]===BIB_OPEN) depth++;
        else if(src[j]===BIB_CLOSE){depth--;if(!depth){end=j;break;}}
      }
      if(end<0) break;
      var body=src.slice(open+1,end),comma=body.indexOf(',');
      var key=(comma<0?body:body.slice(0,comma)).trim();
      out.push({key:key,a:at,b:end+1});
      i=end+1;
    }
    return out;
  }
  /* a reference written into a .bib file of the project: in its place
     when the key is there (in whichever file has it), else at the end.
     True when written. A file kept in step with your computer is untied
     by the change, as typing on its page unties it. */
  function projBibPut(key,ent){
    var bn=projMine(),f=projBibInto();
    if(!bn||!f) return false;
    var cur=projBibEntries().src[key];
    if(cur) f=cur;
    var text=f.text||'',sp=projBibSpans(text).filter(function(s){
      return s.key===key;})[0];
    var one=projBibEntryText(key,ent);
    text=sp?text.slice(0,sp.a)+one+text.slice(sp.b)
      :text.replace(/\s*$/,'')+(text.trim()?'\n\n':'')+one+'\n';
    projBibWrote(bn,f,text);
    return true;
  }
  function projBibDrop(key){
    var bn=projMine(),f=projBibEntries().src[key];
    if(!bn||!f) return false;
    var text=f.text||'',sp=projBibSpans(text).filter(function(s){
      return s.key===key;})[0];
    if(!sp) return false;
    projBibWrote(bn,f,(text.slice(0,sp.a)+text.slice(sp.b))
      .replace(/\n{3,}/g,'\n\n'));
    return true;
  }
  /* the .bib's new words kept; tied to a file, it is untied (which draws
     the page again), else its page shows the words */
  function projBibWrote(bn,f,text){
    projTextSet(bn,f.id,text);
    if(f.from&&typeof projSrcUntie==='function'){
      var nm=projBase(f.path),was=projSrcWhat(f);
      /* the field shows the file's words now, not what was in it */
      if(projPageKey==='f:'+f.id) projPageNoKeep=true;
      projSrcUntie(bn,f.id,true);
      /* Add by hand, Add by DOI and Add a .bib say what was added at once,
         over the untie message: the untie is added to the button's
         words */
      var t0=$('#deck-toast'),said=t0?t0.textContent:'';
      setTimeout(function(){
        var t=$('#deck-toast');
        if(!t||t.hidden||t.textContent===said
          ||t.textContent.indexOf('no longer')>=0) return;
        toast(t.textContent+'. “'+nm+'” no longer updates from '
          +was,6000);
      },0);
    } else if(projPageKey==='f:'+f.id) projPageDraw();
  }
  /* The library a citation is drawn from: the file's own first, then its
     project's .bib files, then the global references every file cites
     from, then the copies the file carries of global references
     (23b-ref-library.js), which matter only where Global lacks them. */
  function bibAll(){
    var own=bibOf();
    var gN=(typeof rlCount==='function')?rlCount():0;
    var carried=(pres&&pres.bibg&&typeof pres.bibg==='object')?pres.bibg:null;
    var p=projMine()?projBibEntries().all:null;
    if(!(p&&Object.keys(p).length)&&!gN&&!carried) return own;
    return Object.assign({},carried||{},gN?rlEntries():{},p||{},own);
  }
  /* which .bib a key comes from ('' the deck's own); 'Global', or
     'carried' for a copy of a global reference this computer lacks */
  function bibSrcName(key){
    if(pres&&pres.bib&&pres.bib[key]) return '';
    if(projMine()){
      var f=projBibEntries().src[key];
      if(f) return projBase(f.path);
    }
    if(typeof rlEntries==='function'&&rlEntries()[key]) return 'Global';
    if(pres&&pres.bibg&&pres.bibg[key]) return 'carried';
    return '';
  }

  /* ---- Add an existing presentation: copy, move or link it in -------- */
  var projAddDir='';
  function projAddExisting(bn,dir){
    projAddDir=dir||'';
    binderAddDialog(bn,'open');
  }
  /* ---- A file of no project into one ----
     It becomes the project's own, named for it, with its versions; a
     project that links it links it still (renamePresByName). A file of it
     on this computer is let go of and stays there. Gives its name in the
     project, '' when it could not go. `loc`: the folder it goes into. */
  function projMoveIn(bn,src,loc){
    if(!projRec(bn)||fileOwnProject(src)) return '';
    flushTextEdits();
    if(rawOpenNames().indexOf(src)>=0&&!(pres&&pres.name===src))
      closeOpenPresentation(src);
    fileForget(src);
    var as=binderFreeName(bn+' - '+src);
    if(renamePresByName(src,as,true)!==true) return '';
    binderEdit(bn,function(r){
      var m=r.members.filter(function(x){return x.deck===as;})[0];
      /* (one it only linked is its own now) */
      if(!m) r.members.push(m={deck:as});
      m.own=1;delete m.ro;
      if(loc) m.loc=loc;
    });
    return as;
  }
  /* several, as one step of File control's Undo: null when none went */
  function projMoveAll(bn,srcs,loc){
    var files=srcs.map(function(s){return fileHandles[s];}),as=[],held=[];
    srcs.forEach(function(s,i){
      var n=projMoveIn(bn,s,loc);
      if(n){as.push(n);held.push(files[i]);}});
    return as.length?{names:[bn].concat(as),run:projMoveOut,held:held,
      label:'Move of '+projKeysSay(bn,as.map(function(n){return 'd:'+n;}))
        +' into “'+bn+'”'}:null;
  }
  /* ...undone: files of no project again, each with its file on this
     computer. Gives the step that moves them in over again. */
  function projMoveOut(u){
    var bn=u.names[0],out=[];
    u.names.slice(1).forEach(function(n,i){
      var m=(projRec(bn)||{members:[]}).members.filter(function(x){
        return x.deck===n&&x.own;})[0];
      if(!m||!folderSnap(n)) return;
      projFilesGo(bn,[n],function(){
        binderRemove(bn,n,true);
        var now=fdpFreed(bn,n);
        if(u.held[i]) bindFileOf(now,u.held[i]);
        out.push(now);
      });
    });
    projAfterDup();
    return out.length?{label:u.label,names:[bn].concat(out),
      run:function(v){return projMoveAll(v.names[0],v.names.slice(1));}}:null;
  }
  /* The projects a file can go into, as a menu; `then` once it is in.
     From Home (app.js homeRowMenu) the list is Home's own. */
  function fileToProject(nm,bn,then){
    var on=!deckEl.hidden&&pres&&pres.name===nm,u=projMoveAll(bn,[nm]);
    if(!u) return;
    folderUndoKeep(u);
    if(on) projOpenOn(bn,u.names[1]);
    else {renderPresTabs();renderPresentationHub();}
    var back=fdpUndoThis();
    toastUndo('“'+nm+'” is in the project “'+bn+'”','Undo',function(){
      back();
      var was=(folderRedos[folderRedos.length-1]||{names:[]}).names[1];
      if(on&&was) choosePresentation(was);
      if(then) then();});
    if(then) then();
  }
  function fileToProjectMenu(nm,ev){
    var m=document.createElement('div');
    m.className='sh-menu sht-menu pj-menu';
    menuHead(m,'Move to');
    projOthers('').forEach(function(bn){
      pjtMenuRow(m,bic('folder'),bn,function(){fileToProject(nm,bn);});});
    pjtMenuAt(m,ev);
  }
  /* (a collection or a custom view is not a project's) */
  function fileCanMoveIn(nm){
    var f=presFacts(nm);
    return !!f&&!/^(binder|collection|view)$/.test(f.kind)
      &&!fileOwnProject(nm)&&!!projOthers('').length;
  }

  /* ---- Boot --------------------------------------------------------------- */
  function projectsBoot(){
    menuAction('#mi-toproj',function(){
      var r=$('#dc-file').getBoundingClientRect();
      /* (once the press that closed File is over, or it closes this too) */
      setTimeout(function(){fileToProjectMenu(pres.name,
        {clientX:r.left,clientY:r.bottom+4});},0);});
    window.SemApp.deckToProject=fileToProject;
    window.SemApp.deckProjectsFor=function(nm){
      return fileCanMoveIn(nm)?projOthers(''):[];};
    var host=$('#pjt-list');
    if(host){
      host.addEventListener('click',function(e){
        var row=e.target.closest&&e.target.closest('.pjt-row');
        if(!row) return;
        pjtSelect(row,false);
        if(row.dataset.key.indexOf('p:')===0
           &&(e.target.closest('.rp-chev')||e.detail===1)){
          /* a folder folds on one click, as Overleaf's do */
          pjtFold(row);
        }
        if(row.dataset.key.indexOf('a:')===0&&e.target.closest('.rp-chev'))
          pjtFold(row);
      });
      host.addEventListener('dblclick',function(e){
        var row=e.target.closest&&e.target.closest('.pjt-row');
        if(!row||row.dataset.key.indexOf('p:')===0) return;
        e.preventDefault();
        pjtOpen(row);
      });
      host.addEventListener('keydown',pjtKey);
      host.addEventListener('pointerdown',pjtDown);
      host.addEventListener('contextmenu',function(e){
        var row=e.target.closest&&e.target.closest('.pjt-row');
        if(!row) return;
        e.preventDefault();
        pjtSelect(row,false);
        pjtMenu(row,e);
      });
      /* (files dropped from the desktop: the window's drop, 57y
         projDropTake, into the folder under the pointer) */
    }
    var qp=$('#qat-proj');
    if(qp) qp.addEventListener('click',projNameOpen);
    /* All images and All references, under the tree: as their rows in
       File control open them */
    var ai=$('#pjt-all-images');
    if(ai) ai.addEventListener('click',function(){
      var bn=projOn();if(bn) projTabShow(bn,'g:images');});
    var ar=$('#pjt-all-refs');
    if(ar) ar.addEventListener('click',function(){
      var bn=projOn();if(bn) pjtRefsOpen(bn);});
    var nb=$('#pjt-new');
    if(nb) nb.addEventListener('click',function(e){
      e.stopPropagation();pjtNewMenu(nb);});
    var fb=$('#pjt-folder');
    if(fb) fb.addEventListener('click',function(){
      var bn=projOn();if(bn) projNewFolder(bn,pjtHereDir());});
    var ub=$('#pjt-upload');
    if(ub) ub.addEventListener('click',function(){
      var bn=projOn();if(bn) projUploadAsk(bn,pjtHereDir());});
    var ab=$('#pjt-add');
    if(ab) ab.addEventListener('click',function(){
      var bn=projOn();if(bn) projAddExisting(bn,pjtHereDir());});
    var sb=$('#pjt-settings');
    if(sb) sb.addEventListener('click',function(){
      var bn=projOn();
      if(!bn) return;
      if(projPageKey) projPageClose(true);
      if(typeof folderPage==='function'&&!$('#deck-folder')) folderPage(bn);
    });
    var fi=$('#pjt-find');
    if(fi){
      fi.addEventListener('input',function(){
        pjtQ=fi.value.trim().toLowerCase();pjtRender();});
      fi.addEventListener('keydown',function(e){
        if(e.key==='Escape'&&fi.value){
          e.stopPropagation();fi.value='';pjtQ='';pjtRender();}
        else if(e.key==='ArrowDown'){
          var row=host&&host.querySelector('.pjt-row');
          if(row){e.preventDefault();pjtSelect(row,true);}
        } else if(e.key==='Enter'){
          var r2=host&&host.querySelector('.pjt-row:not(.pjt-dir):not(.pjt-gen)');
          if(r2){e.preventDefault();pjtOpen(r2);}
        }
      });
    }
    /* Project image is From files (45b-insert-picture.js picBoot) */
    /* the project's name over its list renames it, as File control's
       does: a double-click */
    var tw=$('#fs-title-w');
    if(tw) tw.addEventListener('dblclick',function(e){
      var bn=projOn(),A=window.SemApp||{};
      if(!bn||!A.deckFolderRename) return;
      e.preventDefault();
      A.deckFolderRename(bn,function(){renderPresTabs();pjtPaneSync();});
    });
    window.addEventListener('resize',function(){if(projPageKey) projPageFit();});
    var A=window.SemApp;
    if(!A) return;
    /* for the tests and the shell; app.js's Open reads the project too */
    window.SemApp.projOn=projOn;
    A.projTabs=projTabs;
    A.projTabShow=function(key){var bn=projOn();if(bn) projTabShow(bn,key);};
    A.projFiles=function(){var b=projRec(projOn());return b?(b.files||[]):[];};
    A.projDirs=function(){var b=projRec(projOn());return b?(b.dirs||[]):[];};
    A.projNotes=function(){var b=projRec(projOn());return b?(b.pnotes||{}):{};};
    A.projAlbums=function(){var b=projRec(projOn());return b?(b.albums||[]):[];};
    A.projPage=function(){return projPageKey;};
    A.projUpload=function(dir,files){var bn=projOn();
      return bn?projUpload(bn,dir,files):Promise.resolve([]);};
    A.projUses=function(id){return projUsesOf(projOn(),id).length;};
  }
