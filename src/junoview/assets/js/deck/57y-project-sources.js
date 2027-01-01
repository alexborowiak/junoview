/* 57y-project-sources.js: a project's files and where they came from.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Pictures in project folders ----
     Pictures, .bib and text files (a whole folder from the desktop too)
     go into any folder of the project, a new one included: by Upload (the
     browser's own picker, which hands over the file itself, not only its
     bytes), by a drop on the tree, on File control's rows or on a
     picture's page, or from a notebook's figures (Add notebook figure). Each
     file keeps where it was taken from on its record (`from`, 57w
     projFromNorm): a file of this computer, its handle kept in this
     browser under projSrcKey, or a notebook's figure. Refresh from source
     reads it again and puts it in every place the file is used, in every
     file of the project. A project kept in a folder on disk writes only
     the files changed here, and never over a file changed on disk since
     it was last read (57v folderWriteFiles). Nothing here runs at load
     time: projSrcBoot() is called from the boot sequence. */

  /* ---- The source's handle, and small pure helpers ---------------------- */
  function projSrcKey(id){return 'pfsrc:'+SCOPE+':'+id;}
  function projSrcHandle(id){
    return idbGet(projSrcKey(id)).then(function(h){return h||null;},
      function(){return null;});
  }
  function projSrcHandlePut(id,h){
    if(!h) return Promise.resolve();
    return idbPut(projSrcKey(id),h).catch(function(){});
  }
  function projSrcHandleDel(id){
    return idbDel(projSrcKey(id)).catch(function(){});
  }
  /* FNV-1a, in base 36: a figure as it was, in a few characters */
  function projSig(s){
    s=String(s==null?'':s);
    var h=0x811c9dc5;
    for(var i=0;i<s.length;i++){
      h^=s.charCodeAt(i);
      h=Math.imul(h,0x01000193)>>>0;
    }
    return h.toString(36);
  }
  /* a file name made of words: "Extent anomaly (2020)" -> "extent-anomaly-2020" */
  function projSlug(s){
    var t=String(s||'');
    if(t.normalize) t=t.normalize('NFKD');
    /* an accent goes, any other letter not in ASCII parts words */
    t=t.replace(/[^\x00-\x7f]/g,function(c){
      var k=c.charCodeAt(0);return (k>=0x300&&k<=0x36f)?'':'-';
    }).toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-+|-+$/g,'');
    return t.slice(0,40).replace(/-+$/,'');
  }
  /* "fig.pdf, run.nc and 3 more" */
  function projNamesSay(list){
    var s=list.slice(0,4).join(', ');
    return list.length>4?s+' and '+(list.length-4)+' more':s;
  }
  /* what an upload would make of a name: 'deck', 'image', 'bib', 'text',
     or '' (not kept in a project) */
  function projUploadKind(name){
    name=String(name||'');
    if(/\.junoview(\.html)?$/i.test(name)) return 'deck';
    return PROJ_TYPES[projExt(name)]?projKindOf({path:name}):'';
  }
  /* What an upload makes of a file, reading as little as it must. A name
     the project lists is that kind; a file known not to be text (a PDF,
     an EPS, a NetCDF, an archive, an Office file) is refused by its name;
     any other is kept as text when it is text (a .tex, .py, .R or .yaml).
     Text is a file with no NUL byte in its first 64 KB; a listed .bib or
     text file that fails that is refused too, so nothing binary is stored
     as text. */
  var PROJ_BINARY=new RegExp('^(pdf|eps|ps|ai|tiff?|heic|heif|psd|ico|nc|nc4|'
    +'h5|hdf5?|he5|grib2?|grb2?|npy|npz|mat|pkl|pickle|parquet|feather|zip|gz|'
    +'tgz|bz2|xz|7z|rar|tar|docx?|xlsx?|pptx?|potx|ppsx|pptm|odt|ods|odp|mp4|'
    +'m4v|mov|avi|mkv|webm|mp3|m4a|wav|ogg|flac|exe|dll|so|dylib|bin|class|'
    +'jar|pyc|sqlite3?|db|woff2?|ttf|otf)$');
  var PROJ_TEXT_MAX=4*1048576;
  function projUploadKindOf(file){
    var nm=String((file&&file.name)||''),k=projUploadKind(nm);
    if(k==='deck'||k==='image') return Promise.resolve(k);
    if(!k&&PROJ_BINARY.test(projExt(nm))) return Promise.resolve('');
    return projLooksText(file).then(function(t){return t?(k||'text'):'';});
  }
  function projLooksText(file){
    if(!file||typeof file.slice!=='function') return Promise.resolve(false);
    var part=file.slice(0,65536);
    var read=part.arrayBuffer?part.arrayBuffer():new Response(part).arrayBuffer();
    return read.then(function(buf){
      var u=new Uint8Array(buf);
      for(var i=0;i<u.length;i++) if(u[i]===0) return false;
      return true;
    },function(){return false;});
  }
  function projFromFile(file){
    return projFromNorm({k:'file',name:file&&file.name,
      mod:file&&file.lastModified,size:file&&file.size});
  }

  /* ---- Getting files in ----
     projUploadMany(bn, dir, [{file, handle?, dir?, from?}]) reads every
     file, puts its bytes into the store, then makes one change to the
     record for all of them (a folder of 200 pictures is one step and one
     write to disk). `dir` on an item is its own folder (a dropped folder
     keeps its folders); `from` is a source other than the file itself (a
     notebook's figure). `o.placed`: it goes on a slide next, whose own Undo
     takes it off again. A group of documents keeps no files: nothing is
     stored. */
  var PROJ_ASK_BYTES=100*1048576,PROJ_ASK_FILES=300;
  function projUploadMany(bn,dir,items,o){
    var b=projRec(bn);
    if(!b) return Promise.resolve([]);
    if(b.group){
      toast('Make a project first, then add files to it',7000);
      return Promise.resolve([]);
    }
    var list=(items||[]).filter(function(it){return it&&it.file;});
    return Promise.all(list.map(function(it){
      return projUploadKindOf(it.file).then(function(k){it.kind=k;});
    })).then(function(){return projUploadSorted(bn,dir,list,o);});
  }
  function projUploadSorted(bn,dir,list,o){
    var ok=[],no=[];
    list.forEach(function(it){
      if(it.kind) ok.push(it);
      else no.push(String(it.file.name||'a file'));
    });
    var refused=no.length?'Not added: '+projNamesSay(no)
      +'. A project keeps pictures, .bib and text files':'';
    if(refused) toast(refused,8000);
    if(!ok.length) return Promise.resolve([]);
    /* said again with what was added, so neither hides the other */
    o=Object.assign({},o||{},{refused:refused});
    var bytes=ok.reduce(function(s,it){return s+(+it.file.size||0);},0);
    if(bytes>PROJ_ASK_BYTES||ok.length>PROJ_ASK_FILES){
      return new Promise(function(res){
        askYes({title:'Add '+ok.length+' files ('+projSizeWords(bytes)
          +') to the project?',
          what:'This is a lot of files. Adding them may be slow.',
          ok:'Add the files',cancel:'Not now'},function(y){
          res(y===true?projUploadGo(bn,dir,ok,o):[]);
        });
      });
    }
    return projUploadGo(bn,dir,ok,o);
  }
  function projUploadGo(bn,dir,items,o){
    o=o||{};
    var b0=projRec(bn),recs=[],hands={},keys=[],dirs=[];
    var taken={files:(b0.files||[]).map(function(f){return {id:f.id,path:f.path};}),
      dirs:(b0.dirs||[]).slice(),
      /* one answer for every picture of an upload of several */
      many:items.length>1,paste:!!o.paste};
    return projDiskOf(bn).then(function(dh){
      return items.reduce(function(p,it){
        return p.then(function(){
          return projUploadEach(bn,it.dir!=null?it.dir:dir,it,taken,dh,recs,hands);
        }).then(function(k){if(k) keys.push(k);})
          .catch(function(e){
            toast('Could not read “'+it.file.name+'”: '+((e&&e.message)||e),7000);});
      },Promise.resolve());
    }).then(function(){
      if(recs.length){
        projEdit(bn,function(r){
          var ds=r.dirs.slice(),had=ds.slice();
          recs.forEach(function(x){
            r.files.push(x.rec);
            var d=projParent(x.rec.path);
            if(d) ds.push(d);
          });
          if(dir) ds.push(dir);
          r.dirs=projDirsNorm(ds);
          dirs=r.dirs.filter(function(d){return had.indexOf(d)<0;});
        });
        recs.forEach(function(x){if(x.dirty) projDirty(bn,x.rec.id);});
        Object.keys(hands).forEach(function(id){projSrcHandlePut(id,hands[id]);});
      }
      if(!keys.length) return keys;
      /* A step of File control's Undo, but for a picture placed on a slide
         (the slide's own Undo) and for a file taken in where it is on
         disk: gone from the project, the file itself would go. */
      if(!o.placed){
        var made=recs.filter(function(x){return x.dirty;}).map(function(x){
          return 'f:'+x.rec.id;}).concat(keys.filter(function(k){
            return k.indexOf('d:')===0;}));
        projMade(bn,'Adding '+projKeysSay(bn,made),made,{dirs:dirs});
      }
      if(dir) pjtShutSet(bn,dir,false);
      pjtSel=keys[keys.length-1];
      pjtRender();
      var also=o.refused?'. '+o.refused:'';
      /* a picture the project already had, used again, is reported as such */
      var reused=taken.reused||0,added=keys.length-reused;
      if(reused) toast((added?added+' file'+(added===1?'':'s')+' added to “'
          +(dir||bn)+'”. ':'')+reused+' picture'
        +(reused===1?' was':'s were')+' already in the project'+also,
        also?9000:5000);
      else if(keys.length>1) toast(keys.length+' files added to “'+(dir||bn)+'”'+also,
        also?9000:5000);
      else if(keys[0].indexOf('f:')===0){
        /* (a .bib alone keeps its own word: how many references) */
        var f=projFile(bn,keys[0].slice(2));
        if(f&&(also||(f.from&&f.from.k==='nb')))
          toast('Added '+f.path+(f.from&&f.from.k==='nb'?(' from the notebook “'
            +(f.from.nbtitle||splitRef(f.from.ref)[0])+'”'):'')+also,also?9000:4000);
      }
      if(projPageKey==='empty') projPageDraw(); else albPicDraw();
      if($('#deck-folder')&&typeof folderPageDraw==='function') folderPageDraw();
      return keys;
    });
  }
  /* one file: its place (free in the record and, on disk, in the folder),
     its bytes into the store; the record is pushed into `recs` */
  function projUploadEach(bn,dir,it,taken,dh,recs,hands){
    var file=it.file,name=projPathNorm(String(file.name||'file'));
    if(name.indexOf('/')>=0) name=projBase(name);
    if(!name) return Promise.resolve('');
    var kind=it.kind||projUploadKind(name)||'text';
    if(kind==='deck') return projUploadDeck(bn,dir,file);
    if(kind!=='image'&&file.size>PROJ_TEXT_MAX){
      toast('“'+name+'” was not added: it is too large ('
        +projSizeWords(file.size)+')',7000);
      return Promise.resolve('');
    }
    /* A picture the project already has (the same picture under any name,
       or another picture at the same place) is asked about first
       (projDupAsk, 57w): used again, put in place of the project's, or
       added beside it. A notebook's figure is not asked about. */
    if(kind==='image'&&!it.from&&!it.noAsk){
      return projDupAsk(bn,projJoin(dir,name),file,taken).then(function(ans){
        if(ans.use){taken.reused=(taken.reused||0)+1;return 'f:'+ans.use;}
        if(ans.replace){
          taken.reused=(taken.reused||0)+1;
          return projReplaceGo(bn,ans.replace,file,it.handle||null)
            .then(function(){return 'f:'+ans.replace;});
        }
        if(ans.skip) return '';
        it.noAsk=true;
        return projUploadEach(bn,dir,it,taken,dh,recs,hands);
      });
    }
    var from=it.from?projFromNorm(it.from):projFromFile(file);
    return projDiskFree(taken,projJoin(dir,name),dh,it.handle).then(function(at){
      if(!at) return '';
      var id=projNewId();
      /* a text file of a name the project does not list (a .tex): text */
      var rec={id:id,path:at.path,
        type:PROJ_TYPES[projExt(at.path)]||(/^text\//.test(file.type||'')
          ?file.type:'text/plain')};
      /* the project's own file on disk, taken in where it is: no outside
         source, and nothing to write */
      if(from&&!at.own) rec.from=from;
      taken.files.push({id:id,path:at.path});
      var x={rec:rec,dirty:!at.own};
      function keep(){
        recs.push(x);
        if(it.handle&&rec.from&&rec.from.k==='file') hands[id]=it.handle;
        return 'f:'+id;
      }
      if(kind==='image'){
        return projReadData(file).then(function(data){
          return projImageDims(data).then(function(wh){
            rec.size=file.size||Math.round(data.length*0.75);
            if(wh.w){rec.w=wh.w;rec.h=wh.h;}
            return projBlobPut(id,data,{noCache:true});
          });
        }).then(keep);
      }
      return file.text().then(function(t){
        rec.size=t.length;rec.text=t;
        if(kind==='bib'){
          var n=Object.keys(bibParse(t).entries).length;
          toast('“'+projBase(at.path)+'” added, with '+n+' reference'
            +(n===1?'':'s'),5000);
        }
        return keep();
      });
    });
  }
  /* the project's folder on disk, when it may be read without asking */
  function projDiskOf(bn){
    if(typeof folderDiskName!=='function'||!folderDiskName(bn))
      return Promise.resolve(null);
    return folderDirOf(bn).then(function(h){
      if(!h) return null;
      return permReadOK(h).then(function(ok){return ok?h:null;});
    }).catch(function(){return null;});
  }
  function projDiskEntry(dh,path){
    if(!dh||!path) return Promise.resolve(null);
    return projDirAt(dh,projParent(path),false).then(function(d){
      return d.getFileHandle(projBase(path));
    }).catch(function(){return null;});
  }
  /* a path free in the record -- and, the project being on disk, free in
     its folder too, unless the file there is the one being added (then it
     is kept where it is: {own:true}). Resolves to {path, own}, or null
     for a file already in the project at that very place. */
  function projDiskFree(taken,want,dh,h){
    var inRec=taken.files.some(function(f){
      return f.path.toLowerCase()===want.toLowerCase();});
    function free(n){
      var p=projFreePath(taken,want);
      if(!dh||n>40) return Promise.resolve({path:p,own:false});
      return projDiskEntry(dh,p).then(function(fh){
        if(!fh) return {path:p,own:false};
        /* someone's file at that name: the next name */
        taken.dirs.push(p);
        return free(n+1).then(function(r){
          taken.dirs.splice(taken.dirs.indexOf(p),1);
          return r;
        });
      });
    }
    if(!dh||!h||typeof h.isSameEntry!=='function') return free(0);
    return projDiskEntry(dh,want).then(function(fh){
      if(!fh) return free(0);
      return h.isSameEntry(fh).then(function(same){
        if(!same) return free(0);
        if(inRec){
          toast('“'+projBase(want)+'” is in the project already, at '+want,6000);
          return null;
        }
        return {path:want,own:true};
      },function(){return free(0);});
    });
  }
  /* Upload: the browser's picker, which hands over each file itself (so it
     can be read again), else the plain file field. `o`: as for
     projUploadMany. */
  var PROJ_IMG_EXTS=['.png','.jpg','.jpeg','.gif','.webp','.svg','.bmp'];
  function projUploadAsk(bn,dir,then,accept,o){
    var imgs=accept==='image/*';
    function done(keys){if(then&&keys&&keys.length) then(keys);}
    function input(){
      var fi=$('#pjt-file');
      if(!fi) return;
      fi.value='';fi.accept=accept||'';
      fi.onchange=function(){
        var fs=[].slice.call(fi.files||[]);
        fi.value='';
        projUploadMany(bn,dir,fs.map(function(f){return {file:f};}),o)
          .then(done);
      };
      fi.click();
    }
    if(typeof window.showOpenFilePicker!=='function'){input();return;}
    var po={multiple:true};
    if(imgs) po.types=[{description:'Pictures',accept:{'image/*':PROJ_IMG_EXTS}}];
    window.showOpenFilePicker(po).then(function(hs){
      return Promise.all(hs.map(function(h){
        return h.getFile().then(function(f){return {file:f,handle:h};});
      })).then(function(items){
        return projUploadMany(bn,dir,items,o).then(done);
      });
    },function(e){
      if(e&&e.name==='AbortError') return;
      input();
    });
  }
  /* a whole folder of this computer into folder `dir` */
  function projUploadDirAsk(bn,dir){
    if(typeof window.showDirectoryPicker==='function'){
      window.showDirectoryPicker({mode:'read'}).then(function(dh){
        return projDropHandles(bn,dir,[dh]);
      }).catch(function(e){
        if(e&&e.name!=='AbortError')
          toast('Could not read the folder: '+((e&&e.message)||e),7000);
      });
      return;
    }
    var fi=document.createElement('input');
    fi.type='file';fi.multiple=true;fi.hidden=true;
    fi.setAttribute('webkitdirectory','');
    fi.onchange=function(){
      var items=[].slice.call(fi.files||[]).map(function(f){
        var rel=String(f.webkitRelativePath||f.name).split('/');
        rel.pop();
        return {file:f,dir:projPathNorm(projJoin(dir,rel.join('/')))};
      }).filter(function(it){
        return !String(it.file.webkitRelativePath||'').split('/').some(function(s){
          return s.charAt(0)==='.';});
      });
      fi.remove();
      projUploadMany(bn,dir,items);
    };
    document.body.appendChild(fi);
    fi.click();
  }
  /* "Upload into [folder ▾]": every folder of the project, `def` chosen
     (it is made by the upload when it is not there yet) */
  function projDirSelect(bn,def){
    var b=projRec(bn),sel=document.createElement('select');
    sel.className='pfp-dirsel';
    sel.setAttribute('aria-label','The folder new files go into');
    var all={};
    projTreeModel(b||{},{}).forEach(function(r){if(r.k==='dir') all[r.path]=1;});
    if(def) all[def]=1;
    var top=document.createElement('option');
    top.value='';top.textContent='the top of the project';
    sel.appendChild(top);
    Object.keys(all).sort(nameCmp).forEach(function(d){
      var op=document.createElement('option');
      op.value=d;op.textContent=d;
      sel.appendChild(op);
    });
    sel.value=def||'';
    sel.addEventListener('click',function(e){e.stopPropagation();});
    /* the deck's own keys never see the list's letters, but Escape goes on
       to the picker or page around the list, which it closes */
    sel.addEventListener('keydown',function(e){
      if(e.key!=='Escape') keysHeld(e,true);});
    return sel;
  }

  /* ---- Replace and untie ----
     Replace… puts another file in this one's place, and the chosen file
     becomes its source. With the plain file field there is no handle to
     keep, and the old one is dropped (it named the file replaced). */
  function projReplaceAsk(bn,id){
    var f=projFile(bn,id);
    if(!f) return;
    var img=projKindOf(f)==='image';
    function input(){
      var fi=$('#pjt-file');
      if(!fi) return;
      fi.value='';fi.accept=img?'image/*':'';
      fi.onchange=function(){
        var file=fi.files&&fi.files[0];
        fi.value='';
        if(file) projReplaceWith(bn,id,file,null);
      };
      fi.click();
    }
    if(typeof window.showOpenFilePicker!=='function'){input();return;}
    var o={multiple:false};
    if(img) o.types=[{description:'Pictures',accept:{'image/*':PROJ_IMG_EXTS}}];
    window.showOpenFilePicker(o).then(function(hs){
      var h=hs&&hs[0];
      if(!h) return;
      return h.getFile().then(function(file){projReplaceWith(bn,id,file,h);});
    },function(e){
      if(e&&e.name==='AbortError') return;
      input();
    });
  }
  /* A picture is replaced by a picture, a .bib or text file by text no
     bigger than an upload keeps. The picker's "All files" would otherwise
     let a PDF in, stored as a .bib's text or as a picture. */
  function projReplaceWith(bn,id,file,h){
    var f=projFile(bn,id);
    if(!f) return Promise.resolve();
    var img=projKindOf(f)==='image',nm=projBase(f.path);
    return projUploadKindOf(file).then(function(k){
      if(img?k!=='image':(k!=='bib'&&k!=='text')){
        toast('“'+nm+'” can only be replaced by '
          +(img?'a picture':'a .bib or text file'),8000);
        return;
      }
      if(!img&&file.size>PROJ_TEXT_MAX){
        toast('Not replaced: '+file.name+' is too large ('
          +projSizeWords(file.size)+')',8000);
        return;
      }
      return projReplaceGo(bn,id,file,h);
    });
  }
  function projReplaceGo(bn,id,file,h){
    var f=projFile(bn,id);
    if(!f) return Promise.resolve();
    var img=projKindOf(f)==='image',nm=projBase(f.path);
    var fr=projFromFile(file);
    function after(){
      if(h) projSrcHandlePut(id,h); else projSrcHandleDel(id);
      projDirty(bn,id);
      projSrcSet(id,'same');
      if(projPageKey) projPageDraw();
    }
    if(!img){
      return file.text().then(function(t){
        projEdit(bn,function(r){
          r.files.forEach(function(x){
            if(x.id!==id) return;
            x.text=t;x.size=t.length;
            if(fr) x.from=fr; else delete x.from;
          });
        });
        projBibMemo=null;
        clearTimeout(projBibT);
        projPageNoKeep=true;
        after();
        toast('Replaced “'+nm+'” with '+file.name,5000);
      }).catch(function(e){toast('Could not read '+file.name+': '+((e&&e.message)||e),7000);});
    }
    return projReadData(file).then(function(data){
      return projImageDims(data).then(function(wh){
        return projBlobPut(id,data).then(function(){
          projEdit(bn,function(r){
            r.files.forEach(function(x){
              if(x.id!==id) return;
              x.size=file.size||Math.round(data.length*0.75);
              x.type=PROJ_TYPES[projExt(file.name)]||file.type||x.type;
              if(wh.w){x.w=wh.w;x.h=wh.h;}
              if(fr) x.from=fr; else delete x.from;
            });
          });
          after();
          var n=projUsesOf(bn,id).length;
          if(!n){toast('Replaced “'+nm+'” with '+file.name,5000);return;}
          askYes({title:'Update the picture in the '+n+' place'+(n===1?'':'s')
            +' it is used?',
            what:'Each use of “'+nm+'” takes the new picture, keeping the '
              +'place and size on the slide.',
            ok:'Update the pictures',cancel:'Not now'},function(y){
            if(y===true) projRefreshUses(bn,id);});
        });
      });
    }).catch(function(e){toast('Could not read the picture: '
      +((e&&e.message)||e),7000);});
  }
  /* Untie: the file is the project's own from now on, with nothing to read
     it again from, and (a .bib or text file) changed here again. `typed`:
     the text was changed on the file's page, which unties it (an upload
     is editable, as on Overleaf); the page keeps the box being typed
     in. */
  function projSrcUntie(bn,id,typed){
    var f=projFile(bn,id);
    if(!f||!f.from) return;
    var was=projSrcWhat(f);
    projEdit(bn,function(r){
      r.files.forEach(function(x){if(x.id===id) delete x.from;});});
    projSrcHandleDel(id);
    delete projSrcSt[id];
    if(typed) toast('Changed here, so “'+projBase(f.path)+'” no longer '
      +'updates from '+was,6000);
    else{
      projPageNoKeep=true;
      toast('“'+projBase(f.path)+'” is no longer linked to '+was
        +(projKindOf(f)==='image'?'':'. The words can be changed here now'),6000);
    }
    if(projPageKey) projPageDraw();
    pjtRender();
  }
  /* what a source is, in words: "map.png on your computer", "the figure
     “Extent anomaly” of “Sea ice”" */
  function projSrcWhat(f){
    var fr=f&&f.from;
    if(!fr) return 'nothing';
    if(fr.k==='nb') return 'the figure “'+(fr.title||'figure')+'” of “'
      +(fr.nbtitle||splitRef(fr.ref)[0]||'a notebook')+'”';
    return (fr.name||projBase(f.path))+' on your computer';
  }

  /* ---- Refresh from source ----
     Resolves to what happened: {ok:1, n} read again with n uses
     refreshed; {same}, {ask} (permission not given), {refused}, {gone},
     {bad}, {closed} (the notebook is not open), {picked} (a picker
     opened). The bytes change only if the source was read. `quiet`: no
     toast (the caller reports once); `noAsk`: never a permission prompt
     or a picker (Refresh all, Update). */
  function projSrcRefresh(bn,id,quiet,noAsk){
    var f=projFile(bn,id);
    if(!f) return Promise.resolve({});
    var nm=projBase(f.path);
    if(!f.from){
      if(!quiet) toast('“'+nm+'” has no source. Use Replace… to choose one',6000);
      return Promise.resolve({none:1});
    }
    if(f.from.k==='nb') return projNbRefresh(bn,id,quiet);
    /* the source's words win over an edit to this page still waiting */
    if(projPageKey==='f:'+id) clearTimeout(projBibT);
    var src=f.from.name||nm;
    return projSrcHandle(id).then(function(h){
      if(!h){
        if(noAsk) return {ask:1};
        projReplaceAsk(bn,id);
        return {picked:1};
      }
      return (noAsk?permReadOK(h):permReadAsk(h)).then(function(granted){
        if(!granted){
          projSrcSet(id,'ask');
          if(noAsk) return {ask:1};
          if(!quiet) toast('Junoview was not allowed to read '+src,7000);
          return {refused:1};
        }
        return h.getFile().then(function(file){
          return projSrcTake(bn,id,file,quiet);
        },function(e){
          if(e&&e.name==='NotFoundError'){
            projSrcSet(id,'gone');
            if(!quiet) toast(src+' was moved, renamed or deleted. Choose the '
              +'file again with Replace…',9000);
            return {gone:1};
          }
          projSrcSet(id,'unreadable');
          if(!quiet) toast(src+' could not be read: '+((e&&e.message)||e),7000);
          return {bad:1};
        });
      });
    });
  }
  /* the source's file, read: its bytes into the store and every use. A
     source that is no longer the kind of file it was (or text grown past
     what a project keeps) is not read in, and the file stays as it is. */
  function projSrcTake(bn,id,file,quiet){
    var f=projFile(bn,id);
    if(!f) return Promise.resolve({});
    var img=projKindOf(f)==='image';
    var src=(f.from&&f.from.name)||projBase(f.path);
    return projUploadKindOf(file).then(function(k){
      var big=!img&&file.size>PROJ_TEXT_MAX;
      if(big||(img?k!=='image':(k!=='bib'&&k!=='text'))){
        projSrcSet(id,'unreadable');
        if(!quiet) toast(src+(big?' is too large ('
          +projSizeWords(file.size)+')':img?' is not a picture now':' is not text now')
          +': '+projBase(f.path)+' was left unchanged',8000);
        return {bad:1};
      }
      return projSrcTakeGo(bn,id,file,quiet);
    });
  }
  function projSrcTakeGo(bn,id,file,quiet){
    var f=projFile(bn,id);
    if(!f) return Promise.resolve({});
    var src=(f.from&&f.from.name)||projBase(f.path);
    var fr=projFromFile(file)||f.from;
    function stamp(){
      /* the same bytes, touched: the record says when, so the check stops
         calling it changed */
      if(f.from&&(f.from.mod!==fr.mod||f.from.size!==fr.size))
        projEdit(bn,function(r){
          r.files.forEach(function(x){if(x.id===id) x.from=fr;});});
      projSrcSet(id,'same');
      /* If the source is unchanged, a use that fell behind the file
         (Replace…, then Not now) still takes it; otherwise every entry
         point would report nothing to do while the slide kept the old
         picture. */
      var uses=projKindOf(f)==='image'?projRefreshUses(bn,id,true)
        :Promise.resolve(0);
      return uses.then(function(n){
        n=n||0;
        if(!quiet) toast(n?n+' use'+(n===1?'':'s')+' of '+projBase(f.path)+' refreshed'
          :src+' has not changed',5000);
        return {same:1,n:n};
      });
    }
    if(projKindOf(f)!=='image'){
      return file.text().then(function(t){
        if(t===(f.text||'')) return stamp();
        projEdit(bn,function(r){
          r.files.forEach(function(x){
            if(x.id===id){x.text=t;x.size=t.length;x.from=fr;}});
        });
        projDirty(bn,id);
        projBibMemo=null;
        clearTimeout(projBibT);
        projPageNoKeep=true;
        projSrcSet(id,'same');
        if(projPageKey==='f:'+id) projPageDraw();
        var ae=document.activeElement;
        if(pres&&!deckEl.hidden&&!(ae&&ae.isContentEditable)) renderSlide();
        if(!quiet) toast('Read '+src+' again',5000);
        return {ok:1,n:0};
      });
    }
    return projReadData(file).then(function(data){
      return projBlobGet(id).then(function(have){
        if(have===data) return stamp();
        return projImageDims(data).then(function(wh){
          var was={w:f.w,h:f.h};
          return projBlobPut(id,data).then(function(){
            projEdit(bn,function(r){
              r.files.forEach(function(x){
                if(x.id!==id) return;
                x.size=file.size||Math.round(data.length*0.75);
                x.type=PROJ_TYPES[projExt(x.path)]||x.type;
                if(wh.w){x.w=wh.w;x.h=wh.h;}
                x.from=fr;
              });
            });
            projDirty(bn,id);
            projSrcSet(id,'same');
            return projRefreshUses(bn,id,true).then(function(n){
              n=n||0;
              var shape=(wh.w&&was.w&&(wh.w!==was.w||wh.h!==was.h))
                ?', now '+wh.w+'×'+wh.h+', was '+was.w+'×'+was.h:'';
              if(!quiet) toast('Read '+src+' again: '+n+' use'+(n===1?'':'s')
                +' refreshed'+shape,7000);
              if(projPageKey) projPageDraw();
              return {ok:1,n:n,shape:shape};
            });
          });
        });
      });
    });
  }
  /* Refresh all: what can be read without asking is read; the files that
     need a click (permission, a closed notebook) are named */
  function projSrcRefreshAll(bn){
    var b=projRec(bn);
    var ids=((b&&b.files)||[]).filter(function(f){return f.from;})
      .map(function(f){return f.id;});
    return projSrcRefreshMany(bn,ids).then(function(r){
      var bits=[];
      if(r.files) bits.push('Read '+r.files+' file'+(r.files===1?'':'s')
        +' again: '+r.n+' use'+(r.n===1?'':'s')+' refreshed');
      if(r.ask.length) bits.push('Press Refresh from source to allow reading '
        +projNamesSay(r.ask));
      if(r.closed.length) bits.push('Pictures whose notebooks are not open: '
        +projNamesSay(r.closed));
      if(r.lost.length) bits.push('Could not read: '+projNamesSay(r.lost.map(function(l){
        return l.name;})));
      return r.reread.then(function(k){
        k+=r.behind||0;
        if(k) bits.push(k+' other use'+(k===1?'':'s')+' of the project’s '
          +'pictures refreshed');
        toast(bits.length?bits.join('. '):'Every file already matches its source',
          bits.length>1?11000:5000);
        albPicDraw();
        return r;
      });
    });
  }
  /* each of `ids` read again, quietly, without asking; then every
     picture's uses take the file as it is, including a picture with a
     source, whose uses can be left behind the file (Replace…, then Not
     now) */
  function projSrcRefreshMany(bn,ids){
    var out={files:0,n:0,ask:[],closed:[],lost:[],ok:0,behind:0};
    var chain=ids.reduce(function(p,id){
      return p.then(function(){
        var f=projFile(bn,id);
        if(!f) return;
        return projSrcRefresh(bn,id,true,true).then(function(r){
          r=r||{};
          if(r.ok){out.files++;out.n+=r.n||0;out.ok+=r.n||0;}
          else if(r.same) out.behind+=r.n||0;
          else if(r.ask) out.ask.push(projBase(f.path));
          else if(r.closed) out.closed.push(projBase(f.path));
          else if(r.gone||r.bad||r.moved){
            var u=projUsesOf(bn,id)[0];
            out.lost.push({si:u?u.slide:0,name:projBase(f.path)});
          }
        });
      });
    },Promise.resolve());
    return chain.then(function(){
      var b=projRec(bn);
      var rest=((b&&b.files)||[]).filter(function(f){
        return projKindOf(f)==='image';}).map(function(f){return f.id;});
      out.reread=rest.reduce(function(p,id){
        return p.then(function(k){
          return projRefreshUses(bn,id,true).then(function(m){return k+(m||0);});
        });
      },Promise.resolve(0));
      return out;
    });
  }
  /* the project's files with a source used in the deck on screen (slide
     `only`, or every slide when it is -1): the third half of Update */
  function projSrcUsedIds(only){
    var bn=projMine();
    if(!bn||!pres) return [];
    var ids=[];
    projEachImage(pres,function(a,si){
      if(only>=0&&si!==only) return;
      if(!a.pf||ids.indexOf(a.pf)>=0) return;
      var f=projFile(bn,a.pf);
      if(f&&f.from) ids.push(a.pf);
    });
    return ids;
  }
  /* ...and read again, for Update's one sentence ({ok, lost} as the
     pictures' half says it; `ask` and `closed` are the pictures not
     compared). A picture whose file only needed the browser's permission
     again must not be counted as lost. */
  function projSrcUpdate(ids){
    var bn=projMine();
    if(!bn||!ids.length) return Promise.resolve({ok:0,lost:[],ask:[],closed:[]});
    var out={ok:0,lost:[],ask:[],closed:[]};
    return ids.reduce(function(p,id){
      return p.then(function(){
        var f=projFile(bn,id);
        if(!f) return;
        return projSrcRefresh(bn,id,true,true).then(function(r){
          r=r||{};
          if(r.ok) out.ok+=Math.max(1,r.n||0);
          else if(r.same) out.ok+=r.n||0;
          else if(r.ask) out.ask.push(projBase(f.path));
          else if(r.closed) out.closed.push(projBase(f.path));
          else {
            var u=projUsesOf(bn,id).filter(function(x){
              return pres&&x.deck===pres.name;})[0];
            out.lost.push({si:u?u.slide:0,name:projBase(f.path)});
          }
        });
      });
    },Promise.resolve()).then(function(){return out;});
  }

  /* ---- A notebook's figure ----
     Read only from a live card: the notebook's newest tab of that file (by
     its path first; the stem is only a name for the tab). An asleep tab is
     woken behind; a closed notebook is opened only by a click; a kept copy
     never stands in for the notebook. */
  function nbFigOf(host){
    var frames=host?host.querySelectorAll('.figframe'):[];
    for(var i=0;i<frames.length;i++){
      var fr=frames[i];
      var pl=fr.querySelector('.plotly-embed[data-plotly]');
      if(pl) return {kind:'plotly',el:pl};
      if(fr.querySelector('video')) continue;
      var im=fr.querySelector('img');
      if(im) return {kind:'img',el:im};
      var sv=fr.querySelector('svg');
      if(sv) return {kind:'svg',el:sv};
    }
    return null;
  }
  function nbFigText(fig){
    if(!fig) return '';
    if(fig.kind==='img') return fig.el.getAttribute('data-jvsrc')
      ||fig.el.getAttribute('src')||'';
    if(fig.kind==='plotly') return fig.el.getAttribute('data-plotly')||'';
    try{return new XMLSerializer().serializeToString(fig.el);}catch(e){return '';}
  }
  function nbFigSig(fig){return projSig(nbFigText(fig));}
  /* the figure's place in a card: its page of a pager, or the card */
  function nbFigHost(card,page){
    if(!card) return null;
    var pgs=card.querySelectorAll('.figpager .figpage');
    if(typeof page==='number'&&pgs.length) return pgs[page]||null;
    return card;
  }
  /* text as UTF-8 in base 64 (an SVG's U+2212 minus stays one) */
  function projB64(text){
    var u=new TextEncoder().encode(String(text||'')),bin='';
    for(var i=0;i<u.length;i+=0x8000)
      bin+=String.fromCharCode.apply(null,u.subarray(i,i+0x8000));
    return btoa(bin);
  }
  function projPlotly(){
    return new Promise(function(res,rej){
      if(window.Plotly&&window.Plotly.toImage){res(window.Plotly);return;}
      var ep=APP.ensurePlotly;
      if(typeof ep!=='function'){rej(new Error('Plotly could not be loaded'));return;}
      var t=setTimeout(function(){rej(new Error('Plotly could not be loaded'));},10000);
      ep(function(){
        clearTimeout(t);
        if(window.Plotly&&window.Plotly.toImage) res(window.Plotly);
        else rej(new Error('Plotly could not be loaded'));
      });
    });
  }
  /* the figure's bytes: {data, ext, sig} */
  function nbFigData(card,page){
    var host=nbFigHost(card,page),fig=nbFigOf(host);
    if(!fig) return Promise.reject(new Error('that figure is no longer in the notebook'));
    var sig=nbFigSig(fig);
    if(fig.kind==='svg'){
      var xml=nbFigText(fig);
      if(!/^<svg[^>]*xmlns=/.test(xml))
        xml=xml.replace(/^<svg/,'<svg xmlns="http://www.w3.org/2000/svg"');
      return Promise.resolve({data:'data:image/svg+xml;base64,'+projB64(xml),
        ext:'svg',sig:sig});
    }
    if(fig.kind==='plotly'){
      var spec=null;
      try{spec=JSON.parse(fig.el.getAttribute('data-plotly')||'null');}catch(e){spec=null;}
      if(!spec) return Promise.reject(new Error('the Plotly figure could not be read'));
      var L=spec.layout||{};
      return projPlotly().then(function(P){
        return P.toImage({data:spec.data||[],layout:L},{format:'png',
          width:L.width||900,height:L.height||560,scale:2});
      }).then(function(url){
        if(!/^data:image\//.test(String(url||'')))
          throw new Error('Plotly made no picture');
        return {data:url,ext:'png',sig:sig};
      });
    }
    var src=nbFigText(fig);
    var got=/^data:image\//.test(src)?Promise.resolve(src)
      :fetch(src).then(function(r){return r.blob();}).then(function(bl){
        return new Promise(function(res,rej){
          var fr=new FileReader();
          fr.onload=function(){res(String(fr.result||''));};
          fr.onerror=function(){rej(fr.error);};
          fr.readAsDataURL(bl);
        });
      });
    return got.then(function(d){
      var m=/^data:image\/([a-z0-9.+-]+)/i.exec(d),t=m?m[1].toLowerCase():'png';
      var ext=t==='jpeg'?'jpg':t==='svg+xml'?'svg':(PROJ_TYPES[t]?t:'png');
      return {data:d,ext:ext,sig:sig};
    });
  }
  /* where a notebook source is now: {card, stem, anchor} live; {asleep};
     {closed}; {missing} (the notebook is open, the figure is not in it) */
  function projNbLive(fr){
    var pr=splitRef(String(fr.ref||'')),stem=pr[0],anchor=String(pr[1]);
    var tab='';
    if(fr.nbpath){
      APP.order.forEach(function(st){
        var sh=APP.shells[st];
        if(!sh||sh.path!==fr.nbpath) return;
        if(!tab||(+sh.openedAt||0)>=(+APP.shells[tab].openedAt||0)) tab=st;
      });
    }
    if(!tab&&stem){
      var t2=(typeof nbTabOf==='function')?nbTabOf(stem):stem;
      if(APP.shells[t2]) tab=t2;
      else if(APP.shells[stem]) tab=stem;
    }
    if(!tab) return {closed:1};
    var sh=APP.shells[tab];
    if(sh.asleep) return {asleep:tab};
    var card=sh.el&&sh.el.querySelector('.card[data-anchor="'
      +anchor.replace(/["\\]/g,'\\$&')+'"]');
    return card?{card:card,stem:tab,anchor:anchor}:{missing:1,stem:tab};
  }
  /* the click that opens a notebook that is not open, where this build
     can open it (the desktop app: a path; the web build: an address or
     a path beside the page) */
  function projNbOpenAct(path){
    if(!path||typeof APP.openPath!=='function') return null;
    if(APP.mode==='web'){
      if(/^https?:/i.test(path)||!/^([A-Za-z]:|[\\/])/.test(path))
        return function(){APP.openPath(path);};
      return null;
    }
    var op=(typeof cellOpenAct==='function')?cellOpenAct({path:path,where:''}):null;
    return op?op[1]:null;
  }
  function projNbRefresh(bn,id,quiet,woke){
    var f=projFile(bn,id);
    if(!f||!f.from) return Promise.resolve({});
    var fr=f.from,nm=projBase(f.path);
    var what='“'+(fr.nbtitle||splitRef(fr.ref)[0]||'the notebook')+'”';
    var at=projNbLive(fr);
    if(at.asleep&&!woke&&typeof APP.napWake==='function'){
      return Promise.resolve(APP.napWake(at.asleep,true)).then(function(){
        return projNbRefresh(bn,id,quiet,true);});
    }
    if(at.closed||at.asleep){
      projSrcSet(id,'closed');
      if(!quiet){
        var msg='The notebook '+what+' is not open: open the notebook, then '
          +'press Refresh from notebook';
        var op=projNbOpenAct(fr.nbpath);
        if(op) toastActs(msg,[['Open the notebook',op]]); else toast(msg,8000);
      }
      return Promise.resolve({closed:1});
    }
    if(at.missing){
      projSrcSet(id,'missing');
      if(!quiet) toast('The figure “'+(fr.title||nm)+'” is no longer in '+what,7000);
      return Promise.resolve({gone:1});
    }
    /* a figure known by its place in the notebook: what is at that place
       now must still be the figure taken */
    if(/^cell:p\d+$/.test(at.anchor)&&fr.title){
      var it=ITEMS[nsKey(at.stem,at.anchor)],now=it&&it.title;
      if(now&&now!==fr.title){
        projSrcSet(id,'missing');
        if(!quiet) toast('The figure there is now “'+now+'”, not “'+fr.title
          +'”, so '+nm+' was left as it was',9000);
        return Promise.resolve({moved:1});
      }
    }
    return nbFigData(at.card,fr.page).then(function(x){
      return projBlobGet(id).then(function(have){
        var stamp={};
        for(var k in fr) stamp[k]=fr[k];
        stamp.sig=x.sig;
        if(have===x.data){
          if(fr.sig!==x.sig) projEdit(bn,function(r){
            r.files.forEach(function(y){if(y.id===id) y.from=projFromNorm(stamp);});});
          projSrcSet(id,'same');
          /* a use that fell behind the file still takes it */
          return projRefreshUses(bn,id,true).then(function(n){
            n=n||0;
            if(!quiet) toast(n?n+' use'+(n===1?'':'s')+' of '+nm+' refreshed'
              :nm+' has not changed',5000);
            return {same:1,n:n};
          });
        }
        stamp.mod=Date.now();
        return projImageDims(x.data).then(function(wh){
          var was={w:f.w,h:f.h};
          return projBlobPut(id,x.data).then(function(){
            projEdit(bn,function(r){
              r.files.forEach(function(y){
                if(y.id!==id) return;
                y.size=Math.round((x.data.length-x.data.indexOf(',')-1)*0.75);
                if(wh.w){y.w=wh.w;y.h=wh.h;}
                y.from=projFromNorm(stamp);
              });
            });
            projDirty(bn,id);
            projSrcSet(id,'same');
            return projRefreshUses(bn,id,true).then(function(n){
              n=n||0;
              var shape=(wh.w&&was.w&&(wh.w!==was.w||wh.h!==was.h))
                ?', now '+wh.w+'×'+wh.h+', was '+was.w+'×'+was.h:'';
              if(!quiet) toast('Read “'+(fr.title||nm)+'” from '+what+' again: '+n
                +' use'+(n===1?'':'s')+' refreshed'+shape,7000);
              if(projPageKey) projPageDraw();
              return {ok:1,n:n};
            });
          });
        });
      });
    },function(e){
      projSrcSet(id,'unreadable');
      if(!quiet) toast('“'+(fr.title||nm)+'” could not be read from '+what+': '
        +((e&&e.message)||e),8000);
      return {bad:1};
    });
  }
  /* Open the notebook: its tab brought forward at the figure, or a
     closed one opened */
  function projNbShow(fr){
    var at=projNbLive(fr);
    if(at.card||at.missing){
      if(typeof APP.activate==='function') APP.activate(at.stem);
      if(at.card) setTimeout(function(){
        try{at.card.scrollIntoView({block:'center'});}catch(e){}},80);
      return;
    }
    if(at.asleep&&typeof APP.napWake==='function'){
      APP.napWake(at.asleep,false);return;}
    var op=projNbOpenAct(fr.nbpath);
    if(op) op();
    else toast('Open the notebook '+(fr.nbpath||fr.nbtitle||'')
      +' with Open, then Refresh from notebook',7000);
  }

  /* ---- The check: has the source changed since it was taken? -------------
     Never writes: a file of this computer is compared by its time and size
     (only when this browser may read it without asking -- otherwise it
     says Refresh asks), a notebook's figure by its hash. At most once in
     15 s a file, unless asked now (projSrcCheckNow). */
  var projSrcSt={},projSrcRedrawT=0,PROJ_CHECK_MS=15000;
  function projSrcState(id){return (projSrcSt[id]&&projSrcSt[id].s)||'';}
  function projSrcSet(id,s){
    var was=projSrcState(id);
    projSrcSt[id]={s:s,at:Date.now()};
    if(was!==s) projSrcRedrawSoon();
  }
  function projSrcSig(){
    return Object.keys(projSrcSt).sort().map(function(k){
      return k+':'+projSrcSt[k].s;}).join(',');
  }
  function projSrcRedrawSoon(){
    if(projSrcRedrawT) return;
    projSrcRedrawT=setTimeout(function(){
      projSrcRedrawT=0;
      if(typeof pjtRender==='function') pjtRender();
      var ov=$('#deck-pfile'),ae=document.activeElement;
      if(projPageKey&&projPageKey!=='empty'
         &&!(ov&&ae&&ov.contains(ae)&&/^(TEXTAREA|INPUT|SELECT)$/.test(ae.tagName)))
        projPageDraw();
      if($('#deck-folder')&&typeof folderPageDraw==='function') folderPageDraw();
    },60);
  }
  /* `f`: the file, when the caller holds the record already. The 15 s
     throttle is tested before the record is read, and a check of every
     file reads the record once. Otherwise each check would read and
     normalise the whole record, and a draw of File control or All images
     would cost one read per file. */
  function projSrcCheck(bn,id,now,f){
    var st=projSrcSt[id];
    if(!now&&st&&Date.now()-st.at<PROJ_CHECK_MS) return Promise.resolve(st.s);
    f=f||projFile(bn,id);
    if(!f||!f.from) return Promise.resolve('');
    /* claimed now: a second draw does not ask again */
    projSrcSt[id]={s:st?st.s:'',at:Date.now()};
    if(f.from.k==='nb'){
      var s=projNbCheckOne(f);
      projSrcSet(id,s);
      return Promise.resolve(s);
    }
    var fr=f.from;
    return projSrcHandle(id).then(function(h){
      if(!h) return 'none';
      return permReadOK(h).then(function(ok){
        if(!ok) return 'ask';
        return h.getFile().then(function(file){
          /* a source whose time and size were never known (a picture kept
             as a file from a slide without them) is not called changed */
          if(typeof fr.mod!=='number'||typeof fr.size!=='number') return '';
          return (Math.floor((+file.lastModified||0)+0.5)===fr.mod
            &&(+file.size||0)===fr.size)?'same':'changed';
        },function(e){
          return (e&&e.name==='NotFoundError')?'gone':'unreadable';
        });
      });
    }).then(function(s){
      projSrcSet(id,s);
      return s;
    },function(){return '';});
  }
  function projNbCheckOne(f){
    var at=projNbLive(f.from);
    if(at.closed) return 'closed';
    if(at.asleep) return 'asleep';
    if(at.missing) return 'missing';
    var fig=nbFigOf(nbFigHost(at.card,f.from.page));
    if(!fig) return 'missing';
    return (!f.from.sig||nbFigSig(fig)===f.from.sig)?'same':'changed';
  }
  function projSrcCheckAll(bn,now){
    var b=projRec(bn);
    return Promise.all(((b&&b.files)||[]).filter(function(f){return f.from;})
      .map(function(f){return projSrcCheck(bn,f.id,now,f);}));
  }
  /* a notebook opened or run again: its figures taken into the project
     compared, and nothing drawn but the marks */
  function projSrcShell(stem){
    var bn=projOn();
    if(!bn) return;
    var b=projRec(bn),sh=APP.shells[stem];
    ((b&&b.files)||[]).forEach(function(f){
      var fr=f.from;
      if(!fr||fr.k!=='nb') return;
      var pr=splitRef(fr.ref);
      if(pr[0]!==stem&&!(sh&&fr.nbpath&&sh.path===fr.nbpath)) return;
      var s=projNbCheckOne(f);
      projSrcSt[f.id]={s:s,at:Date.now()};
    });
    if(typeof pjtRender==='function') pjtRender();
  }
  /* the words for a state, and its mark. Each reads on its own, after
     "From map.png" in File control and All images as on the picture's
     page. */
  var PROJ_SRC_WORDS={changed:'changed since taken',gone:'moved, renamed or deleted',
    unreadable:'could not be read',ask:'Refresh from source asks to read the file',
    none:'Refresh from source chooses the file again',closed:'the notebook is not open',
    asleep:'the notebook is asleep',missing:'no longer in the notebook',
    same:'unchanged'};
  function projSrcBadge(id){
    var s=projSrcState(id);
    /* only what has happened to it: how Refresh would read it again is
       said when it is pressed */
    if(!/^(changed|gone|unreadable|missing)$/.test(s)) return null;
    var b=pfEl('span','pfp-srcst pfp-st-'+s,PROJ_SRC_WORDS[s]||s);
    return b;
  }
  var PROJ_MONTHS=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct',
    'Nov','Dec'];
  function projWhen(ms){
    if(!ms) return '';
    var d=new Date(ms);
    function two(n){return (n<10?'0':'')+n;}
    return d.getDate()+' '+PROJ_MONTHS[d.getMonth()]
      +(d.getFullYear()!==new Date().getFullYear()?' '+d.getFullYear():'')
      +', '+two(d.getHours())+':'+two(d.getMinutes());
  }
  /* "From your computer: map.png · taken 13 Nov, 14:02 · changed since"
     with its buttons, on a picture's page (and a text file's) */
  function projSrcLine(col,bn,f){
    var fr=f.from,line=pfEl('div','pfp-from');
    line.id='pfp-from';
    var ic=pfEl('span','pfp-from-ic');
    ic.innerHTML=bic(fr.k==='nb'?'nb':'link');
    line.appendChild(ic);
    var words=pfEl('span','pfp-from-w');
    if(fr.k==='nb'){
      words.textContent='From the notebook “'+(fr.nbtitle||splitRef(fr.ref)[0])
        +'”, figure “'+(fr.title||'figure')+'”'
        +(typeof fr.page==='number'?' (figure '+(fr.page+1)+' of its cell)':'');
    } else {
      words.textContent='From your computer: '+(fr.name||projBase(f.path))
        +(fr.mod?', taken '+projWhen(fr.mod):'');
    }
    line.appendChild(words);
    var st=projSrcBadge(f.id);
    if(st&&projSrcState(f.id)!=='same'){
      words.appendChild(document.createTextNode(', '));
      words.appendChild(st);
    }
    var acts=pfEl('span','pfp-from-acts');
    if(fr.k==='nb'){
      acts.appendChild(pfBtn(bic('reload'),'Refresh from notebook','Read the figure from the notebook again',function(){projSrcRefresh(bn,f.id);}));
      acts.appendChild(pfBtn(bic('nb'),'Open the notebook','Open the notebook '
        +'the figure came from',function(){projNbShow(fr);}));
    } else {
      acts.appendChild(pfBtn(bic('reload'),'Refresh from source','Read '
        +(fr.name||'the file')+' again',function(){projSrcRefresh(bn,f.id);}));
      acts.appendChild(pfBtn(bic('upload'),'Replace','Use another file from '
        +'this computer instead',function(){projReplaceAsk(bn,f.id);}));
    }
    acts.appendChild(pfBtn(bic('unlink'),'Unlink','Stop reading the file from '+projSrcWhat(f),function(){projSrcUntie(bn,f.id);}));
    line.appendChild(acts);
    col.appendChild(line);
    projSrcCheck(bn,f.id,false,f);
    return line;
  }
  /* a sourced .bib or text file: its words kept in step until they are
     changed here, which unties it */
  function projSrcTextLine(col,bn,f){
    var line=pfEl('div','pfp-from pfp-from-text');
    line.id='pfp-from';
    var ic=pfEl('span','pfp-from-ic');ic.innerHTML=bic('link');
    line.appendChild(ic);
    line.appendChild(pfEl('span','pfp-from-w','Updates from '
      +(f.from.name||projBase(f.path))+' on your computer, until its words '
      +'are changed here. '));
    var st=projSrcBadge(f.id);
    if(st&&projSrcState(f.id)!=='same'){line.appendChild(st);
      line.appendChild(document.createTextNode(' '));}
    var acts=pfEl('span','pfp-from-acts');
    acts.appendChild(pfBtn(bic('reload'),'Refresh from source','Read '
        +(f.from.name||'the file')+' again',function(){projSrcRefresh(bn,f.id);}));
    acts.appendChild(pfBtn(bic('unlink'),'Unlink','Stop reading the file from '
        +(f.from.name||'the file'),
      function(){projSrcUntie(bn,f.id);}));
    line.appendChild(acts);
    col.appendChild(line);
    projSrcCheck(bn,f.id,false,f);
    return line;
  }

  /* ---- Figures from notebooks: the picker ----
     Every figure of every open notebook, by notebook (in tab order) and
     section; a cell of several figures gets one tile each. A tile adds the
     figure as a file of the project, tied to it; a figure already in the
     project says where, and refreshes. */
  function projNbFigs(stem){
    var sh=APP.shells[stem];
    if(!sh||sh.asleep||!sh.el) return [];
    var out=[];
    $$('.card[data-anchor]',sh.el).forEach(function(card){
      var anchor=card.getAttribute('data-anchor'),ref=nsKey(stem,anchor);
      var it=ITEMS[ref]||{};
      if(it.kind&&it.kind!=='figure'&&it.kind!=='diagnostic') return;
      var title=it.title||((card.querySelector('.ctitle,.card-title,h3,h4')||{})
        .textContent||'').trim()||'Figure';
      var pgs=card.querySelectorAll('.figpager .figpage');
      var base={stem:stem,anchor:anchor,ref:ref,card:card,title:title,
        sec:it.sectitle||''};
      if(pgs.length){
        [].forEach.call(pgs,function(pg,i){
          var fig=nbFigOf(pg);
          if(fig) out.push(Object.assign({},base,{page:i,fig:fig,n:pgs.length}));
        });
      } else {
        var fig=nbFigOf(card);
        if(fig) out.push(Object.assign({},base,{page:null,fig:fig}));
      }
    });
    return out;
  }
  /* the notebooks the project uses that are not open: [{path, title}] */
  function projNbUsed(bn){
    var b=projRec(bn),seen={},out=[];
    function add(path,title){
      if(!path||seen[path]) return;
      seen[path]=1;out.push({path:path,title:title||projBase(path)});
    }
    ((b&&b.files)||[]).forEach(function(f){
      if(f.from&&f.from.k==='nb') add(f.from.nbpath,f.from.nbtitle);});
    ((b&&b.members)||[]).forEach(function(m){
      var d=projDeckOf(m.deck);
      ((d&&d.slides)||[]).forEach(function(s){
        (s.annots||[]).forEach(function(a){
          if(a&&a.nbpath) add(a.nbpath,a.nbtitle||a.nbfile);});
      });
    });
    return out.filter(function(x){
      return !APP.order.some(function(st){
        return APP.shells[st]&&APP.shells[st].path===x.path;});
    });
  }
  /* the project's file already taken from this figure, or null */
  function projNbHave(bn,fg){
    var b=projRec(bn),sh=APP.shells[fg.stem];
    return ((b&&b.files)||[]).filter(function(f){
      var fr=f.from;
      if(!fr||fr.k!=='nb') return false;
      if((typeof fr.page==='number'?fr.page:null)!==fg.page) return false;
      var pr=splitRef(fr.ref);
      if(String(pr[1])!==String(fg.anchor)) return false;
      return pr[0]===fg.stem||!!(sh&&fr.nbpath&&fr.nbpath===sh.path);
    })[0]||null;
  }
  var projNbQ='';
  function projNbPick(bn,dir,place){
    bn=bn||projOn()||(typeof fdpName==='function'?fdpName():'');
    var b=projRec(bn);
    if(!b){toast('A notebook figure goes into a project: open a project first');return;}
    if(b.group){toast('Make a project first, then add files to it',7000);
      return;}
    var old=$('#pjt-nbpick');
    if(old) old.remove();
    var ov=document.createElement('div');
    ov.className='deck-overview pjt-pick pjt-nbpick';ov.id='pjt-nbpick';
    ov.setAttribute('role','dialog');
    ov.setAttribute('aria-label','Figures from notebooks');
    /* a click on the heading or an empty part focuses the picker, not the
       page, so its own Escape still closes it (otherwise the editor's
       Escape would drop the slide's selection under the picker) */
    ov.tabIndex=-1;
    ov.hidden=true;
    var head=pfEl('div','ovw-head');
    head.appendChild(pfEl('span','ovw-t','Figures from notebooks into'));
    var sel=projDirSelect(bn,typeof dir==='string'?dir:'figures');
    sel.id='pjt-nbpick-dir';
    head.appendChild(sel);
    var find=document.createElement('input');
    find.type='search';find.className='rp-find pjt-nbfind';
    find.placeholder='Find a figure';find.setAttribute('aria-label','Find a figure');
    find.value=projNbQ;
    head.appendChild(find);
    head.appendChild(pfEl('span','deck-spring'));
    head.appendChild(pfBtn(bic('exit'),'Close','Close (Esc)',function(){
      ov.hidden=true;}));
    ov.appendChild(head);
    var body=pfEl('div','pjt-nbbody');
    ov.appendChild(body);
    function filter(){
      var q=find.value.trim().toLowerCase();
      projNbQ=find.value;
      $$('.pjt-nbtile',body).forEach(function(t){
        t.hidden=!!q&&String(t.dataset.find||'').indexOf(q)<0;});
      $$('.pjt-nbsec',body).forEach(function(s){
        s.hidden=!!q&&!s.querySelector('.pjt-nbtile:not([hidden])');});
    }
    find.addEventListener('input',filter);
    function draw(){
      body.innerHTML='';
      var any=false;
      APP.order.forEach(function(stem){
        var sh=APP.shells[stem];
        if(!sh) return;
        var sec=pfEl('div','pjt-nbsec');
        var hd=pfEl('div','pjt-nbhd');
        var ic=pfEl('span','pfp-from-ic');ic.innerHTML=bic('nb');
        hd.appendChild(ic);
        hd.appendChild(pfEl('span','pjt-nbname',sh.title||(sh.data&&sh.data.title)
          ||stem));
        sec.appendChild(hd);
        if(sh.asleep){
          hd.appendChild(pfBtn(bic('reload'),'Wake','Load the notebook again',
            function(){
              Promise.resolve(APP.napWake&&APP.napWake(stem,true)).then(draw);}));
          body.appendChild(sec);any=true;
          return;
        }
        var figs=projNbFigs(stem);
        if(!figs.length){
          sec.appendChild(pfEl('p','pfp-hint','No figures in this notebook.'));
          body.appendChild(sec);
          return;
        }
        var lastSec=null,grid=null;
        figs.forEach(function(fg){
          if(fg.sec!==lastSec||!grid){
            lastSec=fg.sec;
            if(fg.sec) sec.appendChild(pfEl('div','pjt-nbsub',fg.sec));
            grid=pfEl('div','pjt-grid');
            grid.setAttribute('role','listbox');
            sec.appendChild(grid);
          }
          grid.appendChild(projNbTile(bn,fg,sel,place,ov,draw));
        });
        body.appendChild(sec);any=true;
      });
      projNbUsed(bn).forEach(function(x){
        var sec=pfEl('div','pjt-nbsec pjt-nbclosed');
        var hd=pfEl('div','pjt-nbhd');
        var ic=pfEl('span','pfp-from-ic');ic.innerHTML=bic('nb');
        hd.appendChild(ic);
        hd.appendChild(pfEl('span','pjt-nbname',x.title));
        hd.appendChild(pfEl('span','pjt-tile-in','not open'));
        var op=projNbOpenAct(x.path);
        if(op) hd.appendChild(pfBtn(bic('open'),'Open','Open the notebook to '
          +'pick figures from',function(){op();setTimeout(draw,1500);}));
        sec.appendChild(hd);
        body.appendChild(sec);any=true;
      });
      if(!any){
        /* nothing to pick from: say so and offer the Open window's
           notebook tab, which is where one is opened */
        var none=pfEl('div','pjt-nbnone');
        none.appendChild(pfEl('p','pfp-hint','No notebook is open. Open one '
          +'to take its figures into the project.'));
        var tb=$('#tab-open');
        if(tb) none.appendChild(pfBtn(bic('nb'),'Open a notebook',
          'Open a notebook to pick figures from',function(){
            ov.hidden=true;tb.click();}));
        body.appendChild(none);
      }
      filter();
    }
    draw();
    ov.addEventListener('keydown',function(e){
      e.stopPropagation();
      if(e.key==='Escape'){e.preventDefault();ov.hidden=true;}
    });
    deckEl.appendChild(ov);
    new MutationObserver(function(){if(ov.hidden) ov.remove();})
      .observe(ov,{attributes:true,attributeFilter:['hidden']});
    ov.hidden=false;
    var first=ov.querySelector('.pjt-nbtile')||find;
    try{first.focus();}catch(e){}
    return ov;
  }
  function projNbTile(bn,fg,sel,place,ov,redraw){
    var t=document.createElement('button');
    t.type='button';t.className='pjt-tile pjt-nbtile';
    t.setAttribute('role','option');
    t.dataset.ref=fg.ref;
    if(fg.page!=null) t.dataset.page=String(fg.page);
    var name=fg.title+(fg.n>1?', figure '+(fg.page+1)+' of '+fg.n:'');
    t.dataset.find=(name+' '+fg.sec+' '+fg.stem).toLowerCase();
    var box=pfEl('span','pjt-thumb');
    if(fg.fig.kind==='plotly'){
      var pl=pfEl('span','pjt-plotly');
      pl.innerHTML=bic('plots')+' ';
      pl.appendChild(document.createTextNode('Plotly figure'));
      box.appendChild(pl);
    } else {
      var im=document.createElement('img');im.alt='';im.loading='lazy';
      if(fg.fig.kind==='img') im.src=fg.fig.el.getAttribute('src')||'';
      else {
        var xml=nbFigText(fg.fig);
        if(!/^<svg[^>]*xmlns=/.test(xml))
          xml=xml.replace(/^<svg/,'<svg xmlns="http://www.w3.org/2000/svg"');
        im.src='data:image/svg+xml;base64,'+projB64(xml);
      }
      box.appendChild(im);
    }
    t.appendChild(box);
    t.appendChild(pfEl('span','pjt-tile-nm',name));
    var st=pfEl('span','pjt-tile-in');
    t.appendChild(st);
    var have=projNbHave(bn,fg);
    if(have){
      st.textContent='In the project as '+have.path;
      t.title='Get “'+name+'” from the notebook again';
    } else {
      st.textContent='Add to the project';
      t.title='Add “'+name+'” to the project';
    }
    t.addEventListener('click',function(e){
      e.stopPropagation();
      var h2=projNbHave(bn,fg);
      if(h2){
        st.textContent='Reading the figure again…';
        projSrcRefresh(bn,h2.id).then(function(){
          st.textContent='In the project as '+h2.path;
          if(place){ov.hidden=true;projPlaceImage(bn,h2.id);}
        });
        return;
      }
      st.textContent='Adding…';
      projNbTake(bn,sel.value,fg,place).then(function(f){
        if(!f){st.textContent='Not added';return;}
        st.textContent='Added ✓ '+f.path;
        t.classList.add('is-added');
        if(place){ov.hidden=true;projPlaceImage(bn,f.id);}
      },function(err){
        st.textContent='Could not be added';
        toast('“'+name+'” could not be added: '+((err&&err.message)||err),8000);
      });
    });
    return t;
  }
  /* one figure saved into the project: <slug>.png|svg in `dir`. `placed`:
     it goes on a slide next. */
  function projNbTake(bn,dir,fg,placed){
    var sh=APP.shells[fg.stem]||{};
    return nbFigData(fg.card,fg.page).then(function(x){
      var slug=projSlug(fg.title)||'figure';
      if(fg.n>1) slug+='-'+(fg.page+1);
      var name=slug+'.'+x.ext;
      var blob=projDataBlob(x.data);
      var file;
      try{file=new File([blob],name,{type:blob.type,lastModified:Date.now()});}
      catch(e){file=blob;file.name=name;file.lastModified=Date.now();}
      var from={k:'nb',ref:fg.ref,title:fg.title,nbpath:sh.path,
        nbtitle:sh.title||(sh.data&&sh.data.title)||fg.stem,mod:Date.now(),sig:x.sig};
      if(fg.page!=null) from.page=fg.page;
      return projUploadMany(bn,dir,[{file:file,from:from}],
        {placed:!!placed}).then(function(keys){
        var k=keys&&keys[0];
        if(!k) return null;
        var f=projFile(bn,k.slice(2));
        if(f) projSrcSt[f.id]={s:'same',at:Date.now()};
        return f;
      });
    });
  }

  /* ---- Files dropped from the desktop ----
     Files dropped on the tree, on File control's rows (a folder's row or
     its empty zone: that folder; a file's row: its folder; a
     presentation's: the folder it is in) or on a picture's page (that
     picture's folder) go into the project, never onto the slide hidden
     under the page. app.js's window drop asks here first
     (APP.projDropTake). */
  function projDropDirAt(x,y,target){
    var el=(typeof x==='number'&&typeof y==='number')?document.elementFromPoint(x,y):null;
    el=el||target;
    if(!el||!el.closest||pjShowOn()) return null;
    if(el.closest('#pjt-list')){
      var bn=projOn();
      if(!bn) return null;
      var d=pjtDropDirAt(x,y);
      if(d&&d.indexOf('a:')===0)
        return {bn:bn,dir:'images',where:'tree',album:d.slice(2)};
      return {bn:bn,dir:d==null?'':d,where:'tree'};
    }
    /* All images, under the tree, is the images folder */
    if(el.closest('#pjt-all-images')&&projOn())
      return {bn:projOn(),dir:'images',where:'tree'};
    var fc=el.closest('#deck-folder');
    if(fc){
      var nm=(typeof fdpName==='function')?fdpName():'';
      if(!nm||!projRec(nm)) return null;
      /* a photo album: its pictures are kept in the images folder */
      var al=el.closest('.pjt-album');
      if(al) return {bn:nm,dir:'images',where:'fc',el:al,
        album:albIdOf(al.dataset.key)};
      var row=el.closest('.pjt-row,.pjt-dropzone,.fdp-row,.fdp-images,'
        +'.fdp-icon-dir,.fdp-crumb,.fdp-ig');
      var dir='',hit=null;
      /* Large icons show one folder: off its tiles, anywhere on the page,
         is that folder */
      var shown=fc.querySelector('.fdp-icons .fdp-ig');
      if(!row&&shown){dir=shown.dataset.path||'';hit=shown;}
      /* ...and on a folder's tile, or a folder named in the row over the
         tiles, is that one */
      if(row&&row.matches('.fdp-icon-dir,.fdp-crumb,.fdp-ig')){
        dir=row.dataset.path||'';hit=row;
      } else if(row&&row.classList.contains('fdp-images')){
        /* (the pictures folder as the project spells it) */
        dir=(typeof fdpImagesDir==='function')?fdpImagesDir(nm):'images';
        hit=row;
      } else if(row&&row.classList.contains('pjt-dropzone')){
        dir=row.dataset.path||'';hit=row;
      } else if(row&&row.classList.contains('pjt-row')){
        var k=row.dataset.key||'';
        if(k.indexOf('p:')===0) dir=k.slice(2);
        else if(k.indexOf('f:')===0){
          var f=projFile(nm,k.slice(2));dir=f?projParent(f.path):'';}
        else if(k==='g:images') dir='images';
        hit=row;
      } else if(row&&row.classList.contains('fdp-row')){
        dir=row.dataset.folder||'';hit=row;
      }
      return {bn:nm,dir:dir,where:'fc',el:hit};
    }
    if(el.closest('#deck-pfile')){
      var pb=projPageBn;
      if(!pb||!projRec(pb)) return null;
      if(projPageKey==='g:images') return {bn:pb,dir:'images',where:'page'};
      if(projPageKey.indexOf('a:')===0) return {bn:pb,dir:'images',
        where:'page',album:projPageKey.slice(2)};
      var pf=projPageKey.indexOf('f:')===0?projFile(pb,projPageKey.slice(2)):null;
      return {bn:pb,dir:pf?projParent(pf.path):'',where:'page'};
    }
    return null;
  }
  function projDropMark(t){
    document.body.classList.toggle('pj-dropping',!!t);
    if(typeof pjtMark==='function') pjtMark(t&&t.where==='tree'?t.dir:null);
    var host=$('#pjt-list');
    if(host&&!(t&&t.where==='tree')) host.classList.remove('dropping-top');
    $$('#deck-folder .fdp-drop-in').forEach(function(r){r.classList.remove('fdp-drop-in');});
    if(t&&t.where==='fc'&&t.el) t.el.classList.add('fdp-drop-in');
    var pg=$('#deck-pfile');
    if(pg) pg.classList.toggle('pfp-dropping',!!(t&&t.where==='page'));
  }
  function projDragFiles(e){
    var t=e&&e.dataTransfer&&e.dataTransfer.types;
    return !!t&&[].indexOf.call(t,'Files')>=0;
  }
  function projDropTake(e){
    var dt=e&&e.dataTransfer;
    var t=dt?projDropDirAt(e.clientX,e.clientY,e.target):null;
    projDropMark(null);
    /* nothing goes into a project being shown (57z2), nor opens over it */
    if(pjShowOn()) return true;
    if(!t||!dt) return false;
    var items=[].slice.call(dt.items||[]).filter(function(it){return it.kind==='file';});
    var files=[].slice.call(dt.files||[]);
    var dirs={};
    items.forEach(function(it){
      var en=it.webkitGetAsEntry&&it.webkitGetAsEntry();
      if(en&&en.isDirectory) dirs[en.name]=en;
    });
    /* a .junoview folder opens as a project, as it always did */
    if(Object.keys(dirs).some(function(n){return /\.junoview$/i.test(n);})) return false;
    var plain=files.filter(function(f){return !dirs[f.name];});
    if(!plain.length&&!Object.keys(dirs).length) return false;
    /* Presentations, Word files and notebooks keep their own way in, by
       app.js's predicates (so a .qmd, .tex or .potx is not refused here
       and never opened), less the kinds a project keeps (a .md, a .csv:
       into the folder). */
    var opens=(typeof APP.dropOpensFile==='function')?APP.dropOpensFile
      :function(n){return /\.(pptx|docx|ipynb)$/i.test(n);};
    if(!Object.keys(dirs).length&&plain.every(function(f){
      var n=String(f.name||'');
      return opens(n)&&!PROJ_TYPES[projExt(n)];})) return false;
    if(e.preventDefault) e.preventDefault();
    /* the handles are asked for now: they cannot be later */
    var hs=items.map(function(it){
      return it.getAsFileSystemHandle?it.getAsFileSystemHandle():null;});
    var withHandles=hs.length&&hs.every(Boolean);
    function plainly(){
      var list=plain.map(function(f){return {file:f};});
      var ens=Object.keys(dirs).map(function(n){return dirs[n];});
      return projDropEntries(t.dir,ens).then(function(more){
        return projUploadMany(t.bn,t.dir,list.concat(more));
      });
    }
    /* onto a photo album: what was kept goes into the album too */
    function into(keys){
      if(t.album) albAddKeys(t.bn,t.album,keys);
      return keys;
    }
    if(withHandles){
      Promise.all(hs).then(function(got){
        if(got.length&&got.every(Boolean)) return projDropHandles(t.bn,t.dir,got);
        return plainly();
      },plainly).then(into);
    } else plainly().then(into);
    return true;
  }
  /* handles dropped (or a folder picked): a file goes into `dir`, a folder
     becomes a folder under it -- walked six deep, files and folders whose
     names start with a dot left out */
  function projDropHandles(bn,dir,handles){
    var items=[];
    function walk(h,at,depth){
      if(!h||String(h.name||'').charAt(0)==='.') return Promise.resolve();
      if(h.kind==='file'){
        return h.getFile().then(function(f){
          items.push({file:f,handle:h,dir:at});},function(){});
      }
      if(h.kind!=='directory'||depth>6) return Promise.resolve();
      var sub=projPathNorm(projJoin(at,h.name));
      var kids=[];
      return (function next(it){
        return it.next().then(function(r){
          if(r.done) return;
          kids.push(r.value);
          return next(it);
        });
      })(h.values()).then(function(){
        kids.sort(function(a,c){return a.name<c.name?-1:a.name>c.name?1:0;});
        return kids.reduce(function(p,k){
          return p.then(function(){return walk(k,sub,depth+1);});
        },Promise.resolve());
      }).catch(function(){});
    }
    return (handles||[]).reduce(function(p,h){
      return p.then(function(){return walk(h,dir,1);});
    },Promise.resolve()).then(function(){
      return projUploadMany(bn,dir,items);
    });
  }
  /* the same for a browser that hands over entries only */
  function projDropEntries(dir,entries){
    var items=[];
    function walk(en,at,depth){
      if(!en||String(en.name||'').charAt(0)==='.') return Promise.resolve();
      if(en.isFile) return new Promise(function(res){
        en.file(function(f){items.push({file:f,dir:at});res();},function(){res();});
      });
      if(!en.isDirectory||depth>6) return Promise.resolve();
      var sub=projPathNorm(projJoin(at,en.name)),rd=en.createReader(),all=[];
      return new Promise(function(res){
        (function more(){
          rd.readEntries(function(list){
            if(!list.length){res();return;}
            all=all.concat([].slice.call(list));more();
          },function(){res();});
        })();
      }).then(function(){
        return all.reduce(function(p,k){
          return p.then(function(){return walk(k,sub,depth+1);});
        },Promise.resolve());
      });
    }
    return (entries||[]).reduce(function(p,en){
      return p.then(function(){return walk(en,dir,1);});
    },Promise.resolve()).then(function(){return items;});
  }

  /* ---- A folder on disk, looked at again ----
     When the window regains focus (or its tab is shown again) while a
     project kept on disk is on screen, its own files are compared with
     what was last read, quietly, and anything changed or added outside is
     read in (57v folderRecheckFiles). Never while a write of its own is
     owed or under way. */
  var projRecheckAt=0;
  function projDiskRecheck(){
    if(typeof fileLook==='function') fileLook();   /* the file on screen */
    var bn=projOn();
    if(!bn||typeof folderDiskName!=='function'||!folderDiskName(bn)) return;
    if(Date.now()-projRecheckAt<4000) return;
    if(folderOwed[bn]||folderWriting[bn]) return;
    projRecheckAt=Date.now();
    folderDirOf(bn).then(function(h){
      if(!h) return;
      return permReadOK(h).then(function(ok){
        if(ok&&!folderOwed[bn]&&!folderWriting[bn])
          return folderTakeIn(bn,h).then(function(){
            return folderRecheckFiles(bn,h);});
      });
    }).catch(function(){});
  }

  /* ---- Boot ---------------------------------------------------------------- */
  function projSrcBoot(){
    var nb=$('#pjt-nb');
    if(nb) nb.addEventListener('click',function(){
      var bn=projOn();
      if(bn) projNbPick(bn,pjtHereDir()||'figures');
    });
    var fn=$('#fc-from-nb');
    if(fn) fn.addEventListener('click',function(){
      var nm=projOn()||(typeof fdpName==='function'?fdpName():'');
      if(nm) projNbPick(nm,pjtHereDir()||'figures');
    });
    /* a file dragged over the window: the folder it would go into is
       marked, and the "drop to open" sheet stands aside */
    document.addEventListener('dragover',function(e){
      if(!projDragFiles(e)) return;
      projDropMark(projDropDirAt(e.clientX,e.clientY,e.target));
    });
    /* after the drop is placed: an empty folder's zone shows only while
       a file is over the page, and taken away first it moved the rows
       under the pointer (projDropTake clears the marks itself) */
    document.addEventListener('drop',function(){
      setTimeout(function(){projDropMark(null);},0);},true);
    document.addEventListener('dragleave',function(e){
      if(!e.relatedTarget&&(e.clientX<=0||e.clientY<=0||e.clientX>=innerWidth
         ||e.clientY>=innerHeight)) projDropMark(null);
    });
    document.addEventListener('dragend',function(){projDropMark(null);});
    /* the window back in front: a folder on disk may have changed */
    window.addEventListener('focus',projDiskRecheck);
    document.addEventListener('visibilitychange',function(){
      if(!document.hidden) projDiskRecheck();});
    /* a notebook opened or run again: its figures in the project compared */
    document.addEventListener('sem:shell',function(e){
      var st=e&&e.detail&&e.detail.stem;
      if(st) projSrcShell(st);
    });
    /* The window holding a file puts the refreshed picture in its own
       copy, without redrawing the slide under the text being typed. */
    WIN_OPS.pfuses=function(a,deck){
      if(!a||!a.id||!pres||pres.name!==deck) return;
      delete projBlobs[a.id];
      projBlobGet(a.id).then(function(data){
        if(!data||!pres||pres.name!==deck) return;
        var k=0;
        projEachImage(pres,function(x){
          if(x.pf!==a.id||x.src===data) return;
          x.src=data;delete x.okey;k++;   /* (the original's bytes stay: 57w) */
        });
        if(!k) return;
        markDirty();
        var ae=document.activeElement;
        if(!deckEl.hidden&&!(ae&&ae.isContentEditable)) renderSlide();
      });
    };
    var A=window.SemApp;
    if(!A) return;
    /* app.js's window drop asks this first */
    window.SemApp.projDropTake=projDropTake;
    /* for the tests */
    A.projDropHandles=function(dir,hs){
      var bn=projOn();return bn?projDropHandles(bn,dir,hs):Promise.resolve([]);};
    A.projUploadMany=function(dir,items){
      var bn=projOn();return bn?projUploadMany(bn,dir,items):Promise.resolve([]);};
    A.projSrcCheckNow=function(bn){
      bn=bn||projOn();return bn?projSrcCheckAll(bn,true):Promise.resolve([]);};
    A.projSrcState=projSrcState;
    A.projSrcRefresh=function(id,quiet){
      var bn=projOn();return bn?projSrcRefresh(bn,id,quiet):Promise.resolve({});};
    A.projSrcRefreshAll=function(){
      var bn=projOn();return bn?projSrcRefreshAll(bn):Promise.resolve({});};
    A.projSrcUntie=function(id){var bn=projOn();if(bn) projSrcUntie(bn,id);};
    A.projSrcHandle=projSrcHandle;
    A.projNbPick=function(dir,place){return projNbPick(projOn(),dir,place);};
    A.projDiskRecheck=function(){projRecheckAt=0;projDiskRecheck();};
    A.projUploadInto=function(bn,dir,items){return projUploadMany(bn,dir,items);};
    A.projBlob=function(id){return projBlobGet(id);};
    /* every file of the project shown with its pictures back */
    A.projHydrate=function(){
      var bn=projOn();return bn?projHydrate(bn):Promise.resolve(0);};
    A.projRefPic=function(id,path){return projRefPic(id,path);};
    A.projBlobDrop=function(id){
      delete projBlobs[id];return idbDel(projBlobKey(id)).catch(function(){});};
    A.projDirtyMark=function(id){projDirty(projOn(),id);};
    A.projMoveTo=function(key,dir){var bn=projOn();return bn?projMoveTo(bn,key,dir):false;};
  }
