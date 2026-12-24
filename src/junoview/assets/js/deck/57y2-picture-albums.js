/* 57y2-picture-albums.js: notes on a project's pictures, photo albums,
   and a picture saved into a folder or a photo album.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. Nothing here runs at load time.

     Notes        each picture of a project has notes, in tabs that are
                  named, renamed, added and deleted. All images and every
                  album show them in their Notes view and in a picture's
                  details; a tab's words become the picture's caption on
                  a slide or a page.
     Photo albums a kind of folder that holds pictures only. It opens as a
                  small All images (the same views, the same notes); a
                  picture in it stays where it is in the project, still in
                  All images, and may be in several albums.
     Save to      "Save to folder or photo album" on a picture's
                  right-click wherever it is shown. */

  /* ---- Notes on a picture, as data (pure) ----
     A project's record keeps `pnotes`: each picture's notes as named tabs,
     {key: [{id, name, text}]}. A picture file of the project is keyed 'f:'
     and its id; a picture held only inside a presentation 's:' and picSig
     of its bytes, the identity All images lists it by. A tab's name is 1
     to 60 characters ('Notes' otherwise); a picture has at most twelve
     tabs. The notes of a file the project no longer has are dropped.
     Python's picture_notes keeps the same (the parity test runs both). */
  var PN_TABS_MAX=12;
  function pnNorm(raw,files){
    var out={},have=null;
    if(Array.isArray(files)){
      have=Object.create(null);
      files.forEach(function(f){if(f&&typeof f.id==='string') have[f.id]=1;});
    }
    if(!raw||typeof raw!=='object'||Array.isArray(raw)) return out;
    Object.keys(raw).sort().forEach(function(k){
      if(!/^(f:[A-Za-z0-9_-]{1,40}|s:[a-z0-9]{1,16})$/.test(k)) return;
      if(have&&k.charAt(0)==='f'&&!have[k.slice(2)]) return;
      var tabs=[],ids=Object.create(null);
      (Array.isArray(raw[k])?raw[k]:[]).forEach(function(t){
        if(!t||typeof t!=='object'||Array.isArray(t)) return;
        if(tabs.length>=PN_TABS_MAX) return;
        var id=(typeof t.id==='string'&&/^[A-Za-z0-9_-]{1,16}$/.test(t.id))
          ?t.id:'';
        if(!id||ids[id]) return;
        ids[id]=1;
        tabs.push({id:id,
          name:(typeof t.name==='string'&&t.name&&t.name.length<=60)
            ?t.name:'Notes',
          text:typeof t.text==='string'?t.text:''});
      });
      if(tabs.length) out[k]=tabs;
    });
    return out;
  }
  /* ---- Photo albums, as data (pure) ----
     `albums`: [{id, name, loc, pics}]. An album holds pictures of the
     project by file id (`pics`, in the album's order, each once, only
     files the project has); `loc` is the folder of the project it sits
     in, absent at the top. A name is 1 to 80 characters ('Photo album'
     otherwise). Python's project_albums keeps the same. */
  function albNorm(raw,files){
    var have=null,out=[],ids=Object.create(null);
    if(Array.isArray(files)){
      have=Object.create(null);
      files.forEach(function(f){if(f&&typeof f.id==='string') have[f.id]=1;});
    }
    (Array.isArray(raw)?raw:[]).forEach(function(a){
      if(!a||typeof a!=='object'||Array.isArray(a)) return;
      var id=(typeof a.id==='string'&&/^[A-Za-z0-9_-]{1,40}$/.test(a.id))
        ?a.id:'';
      if(!id||ids[id]) return;
      ids[id]=1;
      var o={id:id,name:(typeof a.name==='string'&&a.name
        &&a.name.length<=80)?a.name:'Photo album'};
      var loc=projPathNorm(a.loc);
      if(loc) o.loc=loc;
      var seen=Object.create(null);
      o.pics=(Array.isArray(a.pics)?a.pics:[]).filter(function(p){
        if(typeof p!=='string'||seen[p]||(have&&!have[p])) return false;
        seen[p]=1;
        return true;
      });
      out.push(o);
    });
    return out;
  }
  /* The identity of a picture held only inside a presentation: a short
     hash of its length and last characters, the same two things All
     images lists such a picture by (one row however often it is used). */
  function picSig(src){
    var s=String(src||''),k=s.length+':'+s.slice(-64),h=0x811c9dc5;
    for(var i=0;i<k.length;i++){
      h^=k.charCodeAt(i);
      h=Math.imul(h,16777619)>>>0;
    }
    return h.toString(36);
  }
  /* a picture named inside a sentence (its name: 45b picName): a file's
     name as it is, a picture held only inside a presentation as "a
     picture in “Talk”" */
  function picNameIn(bn,r){
    var t=picName(bn,r);
    return r.k!=='file'&&!r.fname?t.charAt(0).toLowerCase()+t.slice(1):t;
  }
  /* and quoted where it is a name, never a quote around a quote */
  function picQuoted(bn,r){
    return r.k!=='file'&&!r.fname?picNameIn(bn,r):'“'+picName(bn,r)+'”';
  }

  /* ---- A picture's notes, read and written ---------------------------- */
  function pnKeyOf(r){return r.k==='file'?'f:'+r.f.id:'s:'+picSig(r.src);}
  /* every picture's notes, read once for a list of pictures */
  function pnAll(bn){var b=projRec(bn);return (b&&b.pnotes)||{};}
  function pnTabsOf(bn,key,all){
    var t=(all||pnAll(bn))[key];
    return Array.isArray(t)&&t.length?deep(t):[];
  }
  /* a picture with no notes shows one empty tab, kept only once something
     is written in it or it is renamed */
  function pnShown(bn,key,all){
    var t=pnTabsOf(bn,key,all);
    return t.length?t:[{id:'t1',name:'Notes',text:''}];
  }
  function pnBlank(tabs){
    return !tabs.length||(tabs.length===1&&tabs[0].name==='Notes'
      &&!tabs[0].text);
  }
  function pnWrite(bn,key,tabs){
    projEdit(bn,function(r){
      var all=r.pnotes||{};
      if(pnBlank(tabs)) delete all[key]; else all[key]=tabs;
      if(Object.keys(all).length) r.pnotes=all; else delete r.pnotes;
    });
  }
  /* the notes of a picture follow it when it becomes a file of the
     project (projInsideToFile), inside the record being edited */
  function pnMoveKey(r,from,to){
    if(!r.pnotes||!r.pnotes[from]) return;
    if(!r.pnotes[to]) r.pnotes[to]=r.pnotes[from];
    delete r.pnotes[from];
  }
  function pnNewId(tabs){
    var k=tabs.length+1;
    while(tabs.some(function(t){return t.id==='t'+k;})) k++;
    return 't'+k;
  }
  /* the tab of each picture on screen, for this visit: key -> tab id */
  var pnCur={};
  var pnTimers={};
  function pnText(bn,key,id,v){
    var tabs=pnShown(bn,key),hit=false;
    tabs.forEach(function(t){if(t.id===id&&t.text!==v){t.text=v;hit=true;}});
    if(hit) pnWrite(bn,key,tabs);
  }
  function pnTextSoon(bn,key,id,v){
    var k=bn+'\u0001'+key+'\u0001'+id;
    clearTimeout(pnTimers[k]&&pnTimers[k].t);
    pnTimers[k]={t:setTimeout(function(){
      delete pnTimers[k];pnText(bn,key,id,v);},450),
      go:function(){pnText(bn,key,id,v);}};
  }
  /* words still waiting are written now (a tab changed, a page closed) */
  function pnFlush(){
    Object.keys(pnTimers).forEach(function(k){
      var p=pnTimers[k];delete pnTimers[k];
      clearTimeout(p.t);p.go();
    });
  }
  function pnTabNew(bn,r,then){
    pnFlush();
    var key=pnKeyOf(r),tabs=pnShown(bn,key);
    if(tabs.length>=PN_TABS_MAX){toast('A picture has twelve tabs of notes at '
      +'most');return;}
    var names=tabs.map(function(t){return t.name.toLowerCase();});
    var guess=names.indexOf('caption')<0?'Caption':'Notes '+(tabs.length+1);
    askText({title:'New tab of notes for '+picQuoted(bn,r),label:'Its name',
      value:guess,ok:'Add the tab'},function(v){
      var nm=String(v||'').replace(/\s+/g,' ').trim().slice(0,60);
      if(!nm) return;
      if(names.indexOf(nm.toLowerCase())>=0){
        toast(picName(bn,r)+' has a tab called “'+nm+'” already');return;}
      var id=pnNewId(tabs);
      tabs.push({id:id,name:nm,text:''});
      pnWrite(bn,key,tabs);
      pnCur[key]=id;
      if(then) then();
    });
  }
  function pnTabRename(bn,r,id,then){
    pnFlush();
    var key=pnKeyOf(r),tabs=pnShown(bn,key);
    var t=tabs.filter(function(x){return x.id===id;})[0];
    if(!t) return;
    askText({title:'Rename the tab “'+t.name+'”',label:'Its name',value:t.name,
      ok:'Rename'},function(v){
      var nm=String(v||'').replace(/\s+/g,' ').trim().slice(0,60);
      if(!nm||nm===t.name) return;
      if(tabs.some(function(x){return x.id!==id
        &&x.name.toLowerCase()===nm.toLowerCase();})){
        toast(picName(bn,r)+' has a tab called “'+nm+'” already');return;}
      t.name=nm;
      pnWrite(bn,key,tabs);
      if(then) then();
    });
  }
  function pnTabDelete(bn,r,id,then){
    pnFlush();
    var key=pnKeyOf(r),tabs=pnShown(bn,key);
    var t=tabs.filter(function(x){return x.id===id;})[0];
    if(!t) return;
    function go(){
      var rest=pnShown(bn,key).filter(function(x){return x.id!==id;});
      pnWrite(bn,key,rest);
      if(pnCur[key]===id) delete pnCur[key];
      if(then) then();
    }
    if(!t.text.trim()){go();return;}
    askYes({title:'Delete the tab “'+t.name+'”?',what:'Its notes on '
      +picNameIn(bn,r)+' are deleted with it. This cannot be undone.',
      ok:'Delete the tab',cancel:'Keep it',danger:true},function(y){
      if(y===true) go();});
  }

  /* ---- The notes, on screen ----
     One picture's notes: its tabs along the top (a double-click renames
     one), New tab after them, the words of the tab in front, and under
     them what can be done with that tab. `o.alb`: the album on screen. */
  function pnTabIn(bn,key,tabs){
    var id=pnCur[key];
    return tabs.some(function(t){return t.id===id;})?id:tabs[0].id;
  }
  function pnEditor(bn,r,o){
    o=o||{};
    var key=pnKeyOf(r),tabs=pnShown(bn,key),cid=pnTabIn(bn,key,tabs);
    var tab=tabs.filter(function(t){return t.id===cid;})[0];
    var name=picNameIn(bn,r);
    var ed=pfEl('div','pn-ed');ed.dataset.key=key;
    function again(){
      if(!ed.parentNode) return;
      ed.parentNode.replaceChild(pnEditor(bn,r,o),ed);
      if(o.redrawn) o.redrawn();
    }
    var strip=pfEl('div','pn-tabs');
    strip.setAttribute('role','tablist');
    strip.setAttribute('aria-label','Notes on '+name);
    tabs.forEach(function(t){
      var b=document.createElement('button');
      b.type='button';b.className='pn-tab';
      b.setAttribute('role','tab');
      b.setAttribute('aria-selected',String(t.id===cid));
      b.textContent=t.name;
      b.title=t.id===cid?('“'+t.name+'”: a double-click renames the tab')
        :('Show the tab “'+t.name+'”');
      b.addEventListener('click',function(e){
        e.stopPropagation();
        if(t.id===cid) return;
        pnFlush();pnCur[key]=t.id;again();
      });
      b.addEventListener('dblclick',function(e){
        e.stopPropagation();pnTabRename(bn,r,t.id,again);});
      strip.appendChild(b);
    });
    if(tabs.length<PN_TABS_MAX){
      var nb=pfBtn(bic('plus'),'New tab','Another tab of notes on '+name
        +', with a name of its own: a caption, a reviewer’s comments',
        function(){pnTabNew(bn,r,function(){
          again();
          /* the new tab's box, wherever the redraw left it, takes the
             typing */
          var k=key+'|'+(pnCur[key]||'');
          var t=[].filter.call(document.querySelectorAll('.pn-text'),
            function(x){return x.dataset.pn===k;})[0];
          if(t) try{t.focus({preventScroll:true});}catch(e){}
        });},'pn-new');
      strip.appendChild(nb);
    }
    ed.appendChild(strip);
    var ta=document.createElement('textarea');
    ta.className='pn-text';ta.dataset.pn=key+'|'+cid;
    ta.value=tab.text;ta.rows=o.rows||5;
    ta.setAttribute('aria-label',tab.name+', '+name);
    var acts=pfEl('div','pfp-acts pn-acts');
    ta.addEventListener('input',function(){
      pnTextSoon(bn,key,cid,ta.value);
      if(capB) capB.hidden=!ta.value.trim();
      if(delB) delB.hidden=!(tabs.length>1||ta.value||tab.name!=='Notes');
    });
    ta.addEventListener('blur',pnFlush);
    ed.appendChild(ta);
    acts.appendChild(pfBtn(bic('pen'),'Rename tab','Rename the tab “'+tab.name
      +'”',function(){pnTabRename(bn,r,cid,again);}));
    var delB=pfBtn(bic('trash'),'Delete tab','Delete the tab “'+tab.name
      +'” and its notes',function(){pnTabDelete(bn,r,cid,again);},'warn');
    delB.hidden=pnBlank(tabs);
    acts.appendChild(delB);
    var capB=null;
    var pp=projPutOn(bn);
    if(pp&&pp.word!=='board'){
      capB=pfBtn(bic('caption'),'Insert with this caption','Put '+name
        +' on '+pp.where+', its caption the words of “'+tab.name+'”',function(){
          if(o.close) o.close();
          pnPlace(bn,r,ta.value);});
      capB.hidden=!tab.text.trim();
      acts.appendChild(capB);
    }
    ed.appendChild(acts);
    return ed;
  }

  /* ---- A tab's words as the picture's caption ----
     The caption is the one a figure has (40 addCaption: tied, under the
     figure at its width, in the Caption style, numbered). A picture that
     has a caption keeps it and its number, with the words changed. */
  function pnCaption(i,text){
    var s2=pres&&pres.slides[cur];
    var f=s2&&(s2.annots||[])[i];
    var words=String(text||'').trim();
    if(!f||!capTarget(f)||!words) return false;
    var l=stage.querySelector('.annot-layer');
    var ci=capOfFig(s2,f);
    if(ci>=0){
      var c=s2.annots[ci];
      var lead=/^\s*(Figure|Table|Listing) \{fig\}\.\s*/.exec(String(c.text||''));
      c.text=(lead?lead[0]:'')+words;
      delete c.html;
      markDirty();
      if(l){renderAnnots(l,s2);selectAnnot(l,ci);}
      toast('The caption now has the words of the notes');
      return true;
    }
    if(!f.cap) f.cap=figId();
    var rc=l?annotRectPct(l,s2,i):null;
    var nc={k:'text',x:Math.max(0,rc?rc.l:(f.x||10)),
      y:Math.min(96,(rc?rc.b:((f.y||10)+(f.h||20)))+1),
      w:Math.max(6,rc?(rc.r-rc.l):(f.w||40)),size:1.8,bg:0,style:'caption',
      text:capWord(f)+' {fig}. '+words};
    applyStyleTo(nc,'caption');
    if(nc.bg==null) nc.bg=0;
    s2.annots.push(nc);
    var at=s2.annots.length-1;
    tieCaption(i,at);
    var l2=stage.querySelector('.annot-layer');
    if(l2) selectAnnot(l2,at);
    toast('Caption added from the notes: it follows the picture and numbers '
      +'itself');
    return true;
  }
  /* the picture onto the slide of the file under the page, captioned */
  function pnPlace(bn,r,text){
    pnFlush();
    projImgAdd(bn,r,function(){pnCaptionNew(text);});
  }
  /* the picture just placed is the one selected, whether it was added or
     filled an empty frame */
  function pnCaptionNew(text){
    var ix=selIdxs(),n0=undoStack.length;
    if(ix.length===1) pnCaption(ix[0],text);
    /* the picture and its caption are one step: one Ctrl+Z takes both */
    if(undoStack.length>n0){undoStack.length=n0;updateUndoBtns();}
  }

  /* ---- The Notes view: every picture with its notes ----
     A card each: the picture, its name and where it is used, beside its
     notes. With more than one name of tab in use, "Tab" brings the tab of
     that name forward on every picture that has one. */
  /* the names of the tabs in use among these pictures, each once */
  function pnNames(bn,rows,all){
    var names=[],seen=Object.create(null);
    all=all||pnAll(bn);
    rows.forEach(function(r){
      pnTabsOf(bn,pnKeyOf(r),all).forEach(function(t){
        var k=t.name.toLowerCase();
        if(!seen[k]){seen[k]=1;names.push(t.name);}
      });
    });
    return names;
  }
  function pnBoard(col,bn,rows,o,pairs){
    var all=pnAll(bn),names=pnNames(bn,rows,all);
    /* a tab added, renamed or deleted changes the Tab row: the page is
       drawn again when the names in use are not the ones it was drawn
       with */
    var sig=names.join('\n').toLowerCase();
    function redrawn(){
      if(pnNames(bn,rows).join('\n').toLowerCase()!==sig) projPageDraw();
    }
    var board=pfEl('div','pn-board');board.id='pfp-images';
    if(names.length>1){
      var bar=pfEl('div','pfp-acts pn-which');
      bar.appendChild(pfEl('span','pfp-vlab','Tab'));
      names.forEach(function(n){
        var on=rows.every(function(r){
          var key=pnKeyOf(r),tabs=pnShown(bn,key,all);
          var has=tabs.filter(function(t){
            return t.name.toLowerCase()===n.toLowerCase();})[0];
          return !has||pnTabIn(bn,key,tabs)===has.id;
        });
        var b=pfBtn('',n,'Show the tab “'+n+'” of every picture that has one',
          function(){
            pnFlush();
            var now=pnAll(bn);
            rows.forEach(function(r){
              var key=pnKeyOf(r);
              var has=pnShown(bn,key,now).filter(function(t){
                return t.name.toLowerCase()===n.toLowerCase();})[0];
              if(has) pnCur[key]=has.id;
            });
            projPageDraw();
          });
        b.setAttribute('aria-pressed',String(on));
        bar.appendChild(b);
      });
      col.appendChild(bar);
    }
    rows.forEach(function(r){
      var card=pfEl('div','pn-card pfp-'+r.k);
      card.dataset.key=pnKeyOf(r);
      var side=pfEl('div','pn-pic');
      var im=document.createElement('img');im.alt='';
      if(r.k==='file') projBlobGet(r.f.id).then(function(d){if(d) im.src=d;});
      else im.src=r.src;
      im.title=picName(bn,r)+': click for its details';
      im.addEventListener('click',function(e){
        e.stopPropagation();projImgPop(bn,r,o.alb);});
      side.appendChild(im);
      side.appendChild(pfEl('span','pn-nm',picName(bn,r)));
      side.appendChild(projUsesList(bn,r.uses,'Not used yet'));
      card.appendChild(side);
      card.appendChild(pnEditor(bn,r,{alb:o.alb,redrawn:redrawn}));
      card.addEventListener('contextmenu',function(e){
        if(e.target.closest&&e.target.closest('textarea')) return;
        e.preventDefault();picRowMenu(bn,r,e,o.alb);
      });
      board.appendChild(card);
      pairs.push([card,r]);
    });
    col.appendChild(board);
  }

  /* ---- Photo albums ---------------------------------------------------- */
  function albList(bn){var b=projRec(bn);return (b&&b.albums)||[];}
  function albGet(bn,id){
    return albList(bn).filter(function(a){return a.id===id;})[0]||null;}
  function albEdit(bn,id,fn){
    return projEdit(bn,function(r){
      var a=(r.albums||[]).filter(function(x){return x.id===id;})[0];
      if(!a) return false;
      return fn(a,r);
    });
  }
  /* A row of the tree is keyed 'a:'+id for an album and 'a:'+id+'/'+file
     id for a picture listed under it, which stands for that file. */
  function albIdOf(k){
    return String(k||'').indexOf('a:')===0?k.slice(2).split('/')[0]:'';}
  function pjtFileKey(k){
    return albIdOf(k)&&k.indexOf('/')>0?'f:'+k.slice(k.indexOf('/')+1):k;}
  /* the albums whose pictures the tree lists, kept per project in this
     browser: {id:1} */
  var ALB_FOLD_KEY=PFX+'proj-albums-open';
  function albFoldsAll(){
    var o=null;
    try{o=JSON.parse(lsGet(ALB_FOLD_KEY)||'null');}catch(e){o=null;}
    return (o&&typeof o==='object')?o:{};
  }
  function albFolds(bn){
    var o=albFoldsAll()[bn];return (o&&typeof o==='object')?o:{};}
  function albFold(bn,id,want){
    var all=albFoldsAll(),o=albFolds(bn);
    if(want==null?!o[id]:want) o[id]=1; else delete o[id];
    if(Object.keys(o).length) all[bn]=o; else delete all[bn];
    lsSet(ALB_FOLD_KEY,JSON.stringify(all),true);
    pjtRender();
  }
  /* an album's pictures as All images has them, in the album's order,
     used on a slide or not */
  function albRows(bn,alb,all){
    all=all||projImageRows(bn,true);
    return alb.pics.map(function(id){
      return all.filter(function(r){return r.k==='file'&&r.f.id===id;})[0];
    }).filter(Boolean);
  }
  /* All images or an album, when it is the page on screen, drawn again */
  function albPicDraw(){
    if(projPageKey==='g:images'||projPageKey.indexOf('a:')===0) projPageDraw();
  }
  function albNew(bn,dir,then){
    var taken=albList(bn).map(function(a){return a.name.toLowerCase();});
    askText({title:dir?('New photo album in “'+dir+'”'):'New photo album',
      label:'Name',value:'',
      what:'A photo album holds pictures only. A picture put in it stays '
        +'where it is in the project and in All images, and can be in any '
        +'number of albums.',ok:'Create'},function(v){
      var nm=String(v||'').replace(/\s+/g,' ').trim().slice(0,80);
      if(!nm) return;
      if(taken.indexOf(nm.toLowerCase())>=0){
        toast('There is a photo album called “'+nm+'” already');return;}
      var id='a'+Date.now().toString(36)+Math.random().toString(36).slice(2,6);
      projEdit(bn,function(r){
        var o={id:id,name:nm,pics:[]};
        if(dir){
          o.loc=dir;
          if(r.dirs.indexOf(dir)<0) r.dirs=projDirsNorm(r.dirs.concat([dir]));
        }
        r.albums=(r.albums||[]).concat([o]);
      });
      if(dir) pjtShutSet(bn,dir,false);
      if(then){then(id);return;}
      /* picked where it now is, as a file just made is */
      pjtSel='a:'+id;
      pjtRender();
      if($('#deck-folder')) projShowRow(bn,pjtSel);
      toast('Made the photo album “'+nm+'”. Double-click it to open it',5000);
    });
  }
  /* file ids into an album, at its end; resolves to how many went in */
  function albAdd(bn,id,ids,quiet){
    var a=albGet(bn,id),n=0;
    if(!a) return 0;
    var add=(ids||[]).filter(function(x,i,all){
      var f=projFile(bn,x);
      return f&&projKindOf(f)==='image'&&a.pics.indexOf(x)<0&&all.indexOf(x)===i;});
    if(add.length) albEdit(bn,id,function(al){
      add.forEach(function(x){if(al.pics.indexOf(x)<0){al.pics.push(x);n++;}});
      return n>0;
    });
    if(!quiet){
      var one=add.length===1?projFile(bn,add[0]):null;
      toast(n?((one?'“'+projBase(one.path)+'” is':n+' pictures are')
        +' in the photo album “'+a.name+'” now'):'Those pictures are in “'
        +a.name+'” already',5000);
    }
    albPicDraw();
    return n;
  }
  /* what an upload or a drop made ('f:'+id keys) into an album */
  function albAddKeys(bn,id,keys){
    var ids=(keys||[]).filter(function(k){return k.indexOf('f:')===0;})
      .map(function(k){return k.slice(2);});
    if(ids.length) albAdd(bn,id,ids);
  }
  function albTake(bn,id,fid){
    var a=albGet(bn,id),f=projFile(bn,fid);
    if(!a) return;
    var at=-1;
    albEdit(bn,id,function(al){
      var i=al.pics.indexOf(fid);
      if(i<0) return false;
      at=i;al.pics.splice(i,1);
    });
    /* put back where it was in the album, from the message or by Undo */
    function back(){
      albEdit(bn,id,function(al){
        if(al.pics.indexOf(fid)>=0) return false;
        al.pics.splice(Math.min(at,al.pics.length),0,fid);
      });
      albPicDraw();
    }
    if(at>=0) folderUndoKeep({label:'Take out of the album',run:back});
    toastActs((f?'“'+projBase(f.path)+'”':'The picture')+' is out of the album “'
      +a.name+'”; it is still in the project',
      at>=0?[['Undo',back]]:[],5000);
    albPicDraw();
  }
  function albRename(bn,id,then){
    var a=albGet(bn,id);
    if(!a) return;
    askText({title:'Rename the photo album “'+a.name+'”',label:'Its name',
      value:a.name,ok:'Rename'},function(v){
      var nm=String(v||'').replace(/\s+/g,' ').trim().slice(0,80);
      if(!nm||nm===a.name) return;
      if(albList(bn).some(function(x){return x.id!==id
        &&x.name.toLowerCase()===nm.toLowerCase();})){
        toast('There is a photo album called “'+nm+'” already');return;}
      albEdit(bn,id,function(al){al.name=nm;});
      renderPresTabs();
      if(projPageKey==='a:'+id) projPageDraw();
      if(then) then();
    });
  }
  function albMove(bn,id,dir){
    var a=albGet(bn,id);
    if(!a||(a.loc||'')===(dir||'')) return false;
    return !!albEdit(bn,id,function(al,r){
      if(dir){
        al.loc=dir;
        if(r.dirs.indexOf(dir)<0) r.dirs=projDirsNorm(r.dirs.concat([dir]));
      } else delete al.loc;
    });
  }
  function albDelete(bn,id){
    var a=albGet(bn,id);
    if(!a) return;
    function go(){
      folderUndoPush('Delete of the photo album “'+a.name+'”',[bn]);
      /* its tab and page go first, as a deleted file's do (57w
         projDeleteFile): projTabs leaves out an album that is gone */
      if(projTabs(bn).indexOf('a:'+id)>=0){
        var fc=!!$('#deck-folder');
        if(fc&&projPageKey==='a:'+id) projPageClose(true);
        projTabClose(bn,'a:'+id,fc);
      }
      projEdit(bn,function(r){
        r.albums=(r.albums||[]).filter(function(x){return x.id!==id;});
        if(!r.albums.length) delete r.albums;
      });
      if(pjtSel==='a:'+id) pjtSel='';
      pjtRender();
      toastUndo('Deleted the photo album “'+a.name+'”. '
        +(a.pics.length?'Its pictures are still in the project':''),
        'Undo',fdpUndo);
    }
    if(!a.pics.length){go();return;}
    askYes({title:'Delete the photo album “'+a.name+'”?',what:'Its '
      +a.pics.length+' picture'+(a.pics.length===1?' stays':'s stay')
      +' in the project, in All images and in any other album.',
      ok:'Delete the album',cancel:'Keep it',danger:true},function(y){
      if(y===true) go();});
  }
  /* a row of the tree dropped on an album: a picture goes in and stays
     where it is; anything else is refused */
  function albDropOn(bn,key,id){
    var f=key.indexOf('f:')===0?projFile(bn,key.slice(2)):null;
    if(!f||projKindOf(f)!=='image'){
      if(key!=='a:'+id) toast('A photo album holds pictures only',4000);
      return false;
    }
    return albAdd(bn,id,[f.id])>0;
  }
  /* the album rows of the tree's menu (57w pjtMenu) */
  function albMenuRows(m,bn,a){
    var key='a:'+a.id;
    menuHead(m,'the photo album “'+a.name+'”');
    pjtMenuRow(m,bic('open'),'Open',function(){projTabShow(bn,key);});
    pjtWinRow(m,bn,key,a.name);
    pjtMenuRow(m,bic('plus'),'Add pictures',function(){albPick(bn,a.id);},
      'Pictures of the project to put in the album; each stays where it is');
    pjtMenuRow(m,bic('upload'),'Upload into the album',function(){
      albUpload(bn,a.id);},
      'Pictures from this computer, kept in the project’s images folder and '
      +'put in the album');
    pjtMenuRow(m,bic('pen'),'Rename',function(){albRename(bn,a.id);});
    pjtMoveRows(m,bn,key);
    pjtMenuRow(m,bic('trash'),'Delete the album',function(){albDelete(bn,a.id);},
      'The pictures stay in the project','warn');
  }
  function albUpload(bn,id){
    projUploadAsk(bn,'images',function(keys){albAddKeys(bn,id,keys);},'image/*');
  }

  /* ---- An album's page: All images, for the album's pictures ---- */
  function albPageTop(col,bn,a,rows){
    projPageHead(col,bic('album')||bic('image'),a.name,'Photo album in “'+bn
      +'”'+(rows.length?': '+rows.length+' picture'
      +(rows.length===1?'':'s'):''));
    var ov=$('#deck-pfile');
    if(ov) ov.setAttribute('aria-label',a.name);
    var acts=pfEl('div','pfp-acts');
    var add=pfBtn(bic('plus'),'Add pictures','Pictures of the project to put '
      +'in the album; each stays where it is',function(){albPick(bn,a.id);});
    add.id='alb-add';
    acts.appendChild(add);
    acts.appendChild(pfBtn(bic('upload'),'Upload into the album','Pictures '
      +'from this computer, kept in the project’s images folder and put in '
      +'the album',function(){albUpload(bn,a.id);}));
    acts.appendChild(pfBtn(bic('pen'),'Rename','Rename the album',function(){
      albRename(bn,a.id);}));
    acts.appendChild(pfBtn(bic('trash'),'Delete the album','Delete the album; '
      +'its pictures stay in the project',function(){albDelete(bn,a.id);},'warn'));
    col.appendChild(acts);
  }
  /* Add pictures: every picture of the project not in the album yet, a
     press picking or letting go of each, and Add for the ones picked. A
     picture held only inside a presentation becomes a file of the project
     as it goes in. */
  function albPick(bn,id){
    var a=albGet(bn,id);
    if(!a) return;
    var old=$('#alb-pick');if(old) old.remove();
    var rows=projImageRows(bn,true).filter(function(r){
      return !(r.k==='file'&&a.pics.indexOf(r.f.id)>=0);});
    var d=document.createElement('div');
    d.id='alb-pick';d.className='sh-menu pic-pick alb-pick';d.tabIndex=-1;
    d.setAttribute('role','dialog');
    d.setAttribute('aria-label','Add pictures to “'+a.name+'”');
    var hd=pfEl('div','pp-head');
    hd.appendChild(pfEl('span','pp-t ovw-t','Add pictures to “'+a.name+'”'));
    hd.appendChild(pfEl('span','deck-spring'));
    var x=pfBtn(bic('exit'),'Close','Close (Esc)',function(){overlayHide(d);});
    hd.appendChild(x);
    d.appendChild(hd);
    var grid=pfEl('div','pp-grid');grid.setAttribute('role','listbox');
    grid.setAttribute('aria-multiselectable','true');
    var picked=[];
    var foot=pfEl('div','pp-foot');
    var n=pfEl('span','pp-n','');
    var go=pfBtn(bic('plus'),'Add to the album','Put the pictures picked in “'
      +a.name+'”',function(){
        overlayHide(d);
        picsToAlbum(bn,picked,id);
      });
    go.id='alb-pick-go';
    function count(){
      n.textContent=picked.length?(picked.length+' of '+rows.length+' picked')
        :(rows.length+' picture'+(rows.length===1?'':'s')+' not in the album');
      go.hidden=!picked.length;
    }
    if(!rows.length) grid.appendChild(pfEl('p','pfp-hint pp-none',
      'Every picture of the project is in the album. Upload into the album '
      +'adds new ones.'));
    rows.forEach(function(r){
      var cell=pfEl('div','pjt-cell');
      var t=document.createElement('button');
      t.type='button';t.className='pjt-tile';t.setAttribute('role','option');
      t.setAttribute('aria-selected','false');
      var box=pfEl('span','pjt-thumb');
      var im=document.createElement('img');im.alt='';im.loading='lazy';
      box.appendChild(im);t.appendChild(box);
      t.appendChild(pfEl('span','pjt-tile-nm',picName(bn,r)));
      /* under the name, where it is used, as Project image says it: the
         path would say the name a second time */
      t.appendChild(pfEl('span','pjt-tile-in',typeof picWhere==='function'
        ?picWhere(bn,r):r.k==='file'?r.f.path:'Only inside a presentation'));
      t.title='Pick '+picName(bn,r);
      if(r.k==='file') projBlobGet(r.f.id).then(function(v){if(v) im.src=v;});
      else im.src=r.src;
      t.addEventListener('click',function(e){
        e.stopPropagation();
        var i=picked.indexOf(r);
        if(i<0) picked.push(r); else picked.splice(i,1);
        t.setAttribute('aria-selected',String(i<0));
        count();
      });
      cell.appendChild(t);
      grid.appendChild(cell);
    });
    d.appendChild(grid);
    foot.appendChild(n);
    foot.appendChild(pfEl('span','deck-spring'));
    foot.appendChild(go);
    d.appendChild(foot);
    count();
    d.addEventListener('keydown',function(e){
      if(e.key==='Escape'){e.preventDefault();e.stopPropagation();overlayHide(d);return;}
      e.stopPropagation();
    });
    (deckEl||document.body).appendChild(d);
    setTimeout(function(){
      overlayShow(null,d);
      if(typeof floatBelowRibbon==='function') floatBelowRibbon(d);
      try{d.focus({preventScroll:true});}catch(e){}
    },0);
  }

  /* ---- Save to folder or photo album ----
     One menu for a picture wherever it is shown: on a slide or a page (its
     right-click), in All images and in an album (a picture's right-click,
     its details), in the project's files. The project's photo albums come
     first, then its folders. A picture file of the project goes into an
     album and stays where it is, or moves to a folder with every use still
     tied to it. A picture held only inside a presentation becomes a file
     of the project first (in the folder chosen; for an album, in the
     images folder), every use tied to the file and its notes kept. */
  function picKeepAsk(bn,r,at,btn){
    var old=$('#pic-keep');if(old) overlayDrop(old);
    var m=document.createElement('div');
    m.className='sh-menu sht-menu pj-menu pic-keep';m.id='pic-keep';
    var name=picNameIn(bn,r);
    menuHead(m,'save '+picQuoted(bn,r)+' to');
    var albs=albList(bn).slice().sort(function(x,y){
      return x.name.toLowerCase()<y.name.toLowerCase()?-1:1;});
    if(albs.length) menuHead(m,'photo albums');
    albs.forEach(function(a){
      var inIt=r.k==='file'&&a.pics.indexOf(r.f.id)>=0;
      var row=pjtMenuRow(m,bic('album')||bic('image'),a.name,function(){
        if(inIt) albTake(bn,a.id,r.f.id); else picsToAlbum(bn,[r],a.id);},
        inIt?('In the album; a press takes '+name+' out of it (it stays in '
          +'the project)'):('Put '+name+' in the album “'+a.name+'”'));
      row.classList.add('pic-keep-alb');
      if(inIt) row.classList.add('on');
    });
    pjtMenuRow(m,bic('plus'),'New photo album',function(){
      albNew(bn,'',function(id){picsToAlbum(bn,[r],id);});},
      'A new photo album of the project, with '+name+' in it').id='pic-keep-new-alb';
    menuHead(m,'folders');
    var here=r.k==='file'?projParent(r.f.path):null;
    var dirs={};
    projTreeModel(projRec(bn),{}).forEach(function(x){
      if(x.k==='dir') dirs[x.path]=1;});
    var top=pjtMenuRow(m,bic('folder'),'The top of the project',function(){
      picToFolder(bn,r,'');});
    if(here==='') top.classList.add('on');
    Object.keys(dirs).sort().forEach(function(dd){
      var row=pjtMenuRow(m,bic('folder'),dd,function(){picToFolder(bn,r,dd);},
        r.k==='file'?(here===dd?(name+' is in '+dd):('Move '+name+' to '+dd
          +'; every use stays linked to it')):('Keep '+name+' as a file in '+dd
          +', every use linked to the file'));
      row.classList.add('pic-keep-dir');
      if(dd===here) row.classList.add('on');
    });
    pjtMenuRow(m,bic('plus'),'New folder',function(){
      askText({title:'Save '+picQuoted(bn,r)+' to a new folder',label:'Name',
        value:'',ok:'Create'},function(v){
        var p=projPathNorm(v||'');
        if(!p) return;
        if((projRec(bn).dirs||[]).indexOf(p)<0)
          projEdit(bn,function(x){x.dirs=projDirsNorm(x.dirs.concat([p]));});
        picToFolder(bn,r,p);
      });
    },'A new folder of the project, with '+name+' in it');
    if(!at&&!btn) at={clientX:Math.max(8,innerWidth/2-120),
      clientY:Math.round(innerHeight/4)};
    pjtMenuAt(m,at||null,btn||null);
  }
  /* A picture held only inside a presentation, made a file of the
     project in `dir`; resolves to the new file's id ('' if it could not
     be). */
  function picFileOf(bn,r,dir){
    if(r.k==='file') return Promise.resolve(r.f.id);
    return projInsideToFile(bn,r,false,dir).then(function(path){
      var f=path&&(projRec(bn).files||[]).filter(function(x){
        return x.path===path;})[0];
      return f?f.id:'';
    },function(){return '';});
  }
  function picsToAlbum(bn,rows,id){
    var a=albGet(bn,id);
    if(!a||!rows.length) return Promise.resolve(0);
    return rows.reduce(function(p,r){
      return p.then(function(ids){
        return picFileOf(bn,r,'images').then(function(fid){
          if(fid) ids.push(fid);
          return ids;
        });
      });
    },Promise.resolve([])).then(function(ids){
      /* none could be kept as a file, which has been said */
      return ids.length?albAdd(bn,id,ids):0;
    });
  }
  function picToFolder(bn,r,dir){
    if(r.k==='file'){
      if(projParent(r.f.path)===dir) return;
      if(projMoveTo(bn,'f:'+r.f.id,dir)){
        var f=projFile(bn,r.f.id);
        toast('“'+projBase(r.f.path)+'” is in '+(dir||'the top of the project')
          +' now'+(f?(', as '+f.path):''),5000);
        albPicDraw();
      }
      return;
    }
    picFileOf(bn,r,dir).then(function(fid){
      var f=fid?projFile(bn,fid):null;
      if(f) toast('Kept as '+f.path+', every use linked to it',5000);
      albPicDraw();
    });
  }

  /* ---- A picture's right-click ----
     In All images and an album: the picture's details, Save to folder or
     photo album, Copy, and in an album Take out of the album. */
  function picRowMenu(bn,r,ev,albId){
    var m=document.createElement('div');
    m.className='sh-menu sht-menu pj-menu';m.id='pic-row-menu';
    var name=picNameIn(bn,r);
    menuHead(m,picQuoted(bn,r));
    pjtMenuRow(m,bic('image'),'Details and notes',function(){
      projImgPop(bn,r,albId);});
    pjtMenuRow(m,bic('album')||bic('image'),'Save to folder or photo album',
      function(){picKeepAsk(bn,r,ev);},
      'Keep '+name+' in a folder or a photo album of the project')
      .id='pic-row-keep';
    if(r.k==='file'){
      pjtMenuRow(m,bic('copy'),'Copy',function(){projPicCopy(bn,r.f.id);},
        'Ctrl+V puts the picture on a slide of any file of the project, tied '
        +'to '+r.f.path);
    }
    var pp=projPutOn(bn);
    if(pp) pjtMenuRow(m,bic('image'),'Put on the '+pp.word,function(){
      projImgAdd(bn,r);},'Put '+name+' on '+pp.where);
    var a=albId?albGet(bn,albId):null;
    if(a&&r.k==='file') pjtMenuRow(m,bic('minus'),'Take out of the album',
      function(){albTake(bn,a.id,r.f.id);},
      name+' stays in the project and in All images');
    pjtMenuAt(m,ev);
  }

  /* ---- A picture's right-click on a slide or a page ----
     Rows for the menu that knows what was clicked (25 openCanvasMenu):
     with one picture selected in a file of a project, Save to folder or
     photo album, and each tab of its notes with words in it as the
     picture's caption. */
  function picRowOf(bn,a){
    if(!a||a.k!=='image'||typeof a.src!=='string') return null;
    var rows=projImageRows(bn);
    if(a.pf){
      var f=rows.filter(function(r){return r.k==='file'&&r.f.id===a.pf;})[0];
      if(f) return f;
    }
    return rows.filter(function(r){return r.k==='inside'&&r.src===a.src;})[0]
      ||null;
  }
  function picKeepRows(m,row){
    var bn=(typeof projPicProject==='function')?projPicProject():'';
    if(!bn) return;
    var ix=selIdxs();
    if(ix.length!==1) return;
    var i=ix[0],a=((pres.slides[cur]||{}).annots||[])[i];
    var r=picRowOf(bn,a);
    if(!r) return;
    var name=picNameIn(bn,r);
    menuHead(m,'picture');
    row('Save to folder or photo album','',function(){
      var el=stage.querySelector('.annot-layer .an-item[data-idx="'+i+'"]');
      var rc=el?el.getBoundingClientRect():null;
      picKeepAsk(bn,r,rc?{clientX:rc.left+rc.width/2,
        clientY:rc.top+Math.min(rc.height/2,40)}:null);
    },'Keep '+name+' in a folder or a photo album of the project','album');
    var tabs=pnTabsOf(bn,pnKeyOf(r)).filter(function(t){return t.text.trim();});
    if(!tabs.length) return;
    var has=capOfFig(pres.slides[cur],a)>=0;
    tabs.forEach(function(t){
      row('Caption from the notes: '+t.name,'',
        function(){pnCaption(i,t.text);},
        has?('The caption takes the words of “'+t.name+'”, keeping its number')
          :('A caption under the picture with the words of “'+t.name+'”'),
        'caption');
    });
  }
