  /* ================================================================
     45b-insert-picture.js holds Insert > Image: where a picture comes
     from.

     Part of the deck editor's single IIFE (see 00-page.js); it does not
     parse on its own. Its only load-time code is picBoot(), called from
     the boot sequence.

       Image          a small pop-up under the button: From computer, From
                      notebook, From web, From a PDF, From files.
       From files     every picture already added (the project's picture
                      files and every picture inside its files, or outside
                      a project this presentation's), searched by name and
                      narrowed to one file, in a list the size of a
                      dialog.
       All images     the same search and file filter (projImagesPage). */

  /* ---- The pictures already added ---- */
  /* rows as All images has them (projImageRows): {k:'file', f, uses} for a
     picture file of the project, {k:'inside', src, uses, fname} for a
     picture inside a presentation; outside a project, this
     presentation's alone */
  function picAddedRows(){
    var bn=(typeof projPicProject==='function')?projPicProject():'';
    if(bn) return projImageRows(bn,true);
    var rows=[],bySrc={};
    projEachImage(pres,function(a,si){
      if(!/^data:image\//.test(a.src)&&!/^https?:/.test(a.src)) return;
      var key=a.src.length+':'+a.src.slice(-64);
      var r=bySrc[key];
      if(!r){
        r=bySrc[key]={k:'inside',src:a.src,uses:[],fname:a.fname||'',
          bytes:Math.round(a.src.length*0.75)};
        rows.push(r);
      }
      r.uses.push({deck:pres.name,slide:si,a:a});
      if(a.fname&&!r.fname) r.fname=a.fname;
    });
    return rows;
  }
  /* the name a file of the project is called by in a list */
  function picDeckName(bn,deck){
    return (bn&&typeof binderShort==='function')?binderShort(bn,{deck:deck}):deck;
  }
  function picName(bn,r){
    if(r.k==='file') return projBase(r.f.path);
    return r.fname||('A picture in “'+picDeckName(bn,(r.uses[0]||{}).deck||'')+'”');
  }
  /* the files a picture is used in, each once */
  function picDecks(r){
    var out=[];
    (r.uses||[]).forEach(function(u){if(out.indexOf(u.deck)<0) out.push(u.deck);});
    return out;
  }
  function picWhere(bn,r){
    var ds=picDecks(r);
    if(!ds.length) return 'Not used yet'+(r.k==='file'?', '+(projParent(r.f.path)||'top folder'):'');
    var cur0=pres&&pres.name;
    var names=ds.map(function(d){return d===cur0?'this file':picDeckName(bn,d);});
    return 'In '+(names.length>2?(names.slice(0,2).join(', ')+' and '+(names.length-2)
      +' more'):names.join(' and '));
  }
  /* what a search reads: the name, the path, where it came from, and the
     files it is in */
  function picHay(bn,r){
    return (picName(bn,r)+' '+(r.k==='file'?r.f.path:'')+' '+(r.fname||'')+' '
      +picDecks(r).map(function(d){return picDeckName(bn,d);}).join(' '))
      .toLowerCase();
  }
  /* q: words; inn: '' every file, 'd:<name>' used in that file,
     'unused' used nowhere */
  function picMatch(bn,r,q,inn){
    if(inn==='unused'&&picDecks(r).length) return false;
    if(inn&&inn.indexOf('d:')===0&&picDecks(r).indexOf(inn.slice(2))<0) return false;
    q=String(q||'').trim().toLowerCase();
    if(!q) return true;
    var hay=picHay(bn,r);
    return q.split(/\s+/).every(function(w){return hay.indexOf(w)>=0;});
  }
  /* the file filter: Every file, this file, the project's others, and
     Not used yet (not in All images, which lists only pictures in use) */
  function picInSelect(bn,val,usedOnly){
    var s=document.createElement('select');
    s.className='rbn-sel pic-in';
    s.setAttribute('aria-label','Pictures in which file');
    function opt(v,t){
      var o=document.createElement('option');o.value=v;o.textContent=t;s.appendChild(o);}
    opt('','In every file');
    var cur0=pres&&pres.name;
    if(cur0) opt('d:'+cur0,'In this file ('+picDeckName(bn,cur0)+')');
    var b=bn?projRec(bn):null;
    (b?b.members:[]).forEach(function(m){
      if(m.deck!==cur0) opt('d:'+m.deck,'In '+picDeckName(bn,m.deck));});
    if(bn&&!usedOnly) opt('unused','Not used in any file yet');
    s.value=val||'';
    if(s.value!==(val||'')) s.value='';
    return s;
  }

  /* ---- The pop-up: the places a picture comes from ---- */
  function picSrcEl(){
    var m=$('#pic-src');
    if(m) return m;
    m=document.createElement('div');
    /* vw-menu makes a bare .sh-menu a column (45-images.js openObjSrc) */
    m.id='pic-src';m.className='sh-menu vw-menu pic-src';m.hidden=true;
    m.setAttribute('role','menu');m.setAttribute('aria-label','Insert a picture');
    m.addEventListener('keydown',function(e){
      if(e.key==='Escape'){e.preventDefault();e.stopPropagation();overlayHide(m);return;}
      if(e.key==='ArrowDown'||e.key==='ArrowUp'){
        e.preventDefault();e.stopPropagation();
        var bs=$$('.pic-src-row',m),i=bs.indexOf(document.activeElement);
        i=(i+(e.key==='ArrowDown'?1:bs.length-1))%bs.length;
        try{bs[i].focus();}catch(x){}
      }
    });
    (deckEl||document.body).appendChild(m);
    return m;
  }
  function picSrcOpen(btn){
    var m=picSrcEl(),bn=(typeof projPicProject==='function')?projPicProject():'';
    var toProj=bn&&!(typeof fszProjPics==='function'&&!fszProjPics());
    m.innerHTML='';
    menuHead(m,'Insert a picture');
    /* written out as literal bic() calls: the icon contract test reads
       this source (45-images.js openObjSrc says why) */
    [[bic('upload'),'From computer',toProj
      ?'Kept in the project’s images folder':'','computer',picFromComputer],
     [bic('cellcard'),'From notebook','Kept up to date','notebook',picFromNotebook],
     [bic('link'),'From web','','web',picFromWeb],
     [bic('doc'),'From a PDF','Pick pages','pdf',function(){
        openPdfFile(isLogbook()?'text':'here');}],
     [bic('folder'),'From files',bn?('Pictures already in “'+bn+'”')
      :'Pictures already in this '+(kindWord(presKind(pres))||'presentation'),
      'files',function(){picFilesOpen();}]
    ].concat(kitPics().length?[[bic('brandkit'),'From the brand kit',
      'A logo or a picture of “'+pres.kit.name+'”','kit',
      function(){kitPicsOpen(btn);}]]:[]).forEach(function(r){
      var b=document.createElement('button');
      b.type='button';b.className='dbtn vw-opt pic-src-row';
      b.setAttribute('role','menuitem');b.setAttribute('data-src',r[3]);
      b.innerHTML=r[0]+'<span class="pic-src-w"><span class="pic-src-t">'+esc(r[1])
        +'</span><span class="pic-src-h">'+esc(r[2])+'</span></span>';
      b.addEventListener('click',function(e){e.stopPropagation();overlayHide(m);r[4]();});
      m.appendChild(b);
    });
    /* a tick later: an overlay shown from a click is otherwise closed by
       that same click reaching the document */
    setTimeout(function(){
      overlayShow(btn||null,m);
      if(btn&&btn.offsetWidth) floatMenu(btn,m);
      else {
        /* pressed from a menu, the button off the ribbon: in the middle */
        m.style.position='fixed';m.style.zIndex='240';
        m.style.left=Math.max(8,(innerWidth-m.offsetWidth)/2)+'px';
        m.style.top=Math.round(innerHeight*0.18)+'px';
      }
      var f=m.querySelector('.pic-src-row');
      if(f) try{f.focus({preventScroll:true});}catch(e){}
    },0);
  }
  /* From computer: in a project, into its images folder and onto the
     slide tied to the file; outside one, kept in the presentation */
  function picFromComputer(){
    var bn=(typeof projPicProject==='function')?projPicProject():'';
    if(!bn||(typeof fszProjPics==='function'&&!fszProjPics())){imgPickComputer();return;}
    projUploadAsk(bn,'images',function(keys){
      var fs=(keys||[]).filter(function(k){return k.indexOf('f:')===0;});
      if(fs.length===1) projPlaceImage(bn,fs[0].slice(2));
      else if(fs.length>1){
        toast(fs.length+' pictures added to the project: pick the one for this slide',5000);
        picFilesOpen();
      }
    },'image/*');
  }
  /* From notebook: a frame made for it in the middle of the slide, and the
     notebook's figures to pick from (the From notebook tile's way, without
     drawing the frame first). Escape leaves no empty frame behind
     (endPick, 30-format-bar.js). */
  var picNbMade=-1;
  function picFromNotebook(){
    if(!(APP.order&&APP.order.length)){
      var tb=$('#tab-open');
      toast('Open a notebook first: From notebook picks one of its figures',5000);
      if(tb) tb.click();
      return;
    }
    var s=pres.slides[cur];
    if(!s) return;
    s.annots=s.annots||[];
    s.annots.push({k:'cell',x:25,y:22,w:50,h:56,ref:null});
    var idx=s.annots.length-1;
    markDirty();
    var l=stage.querySelector('.annot-layer');
    if(l){renderAnnots(l,s);selectAnnot(l,idx);}
    picNbMade=idx;
    startPick(idx);
  }
  /* From web: a picture by its address -- read and kept in the file where
     the site allows it, else shown from the address, and said */
  function picFromWeb(){
    askText({title:'A picture from the web',label:'The picture’s web address',
      value:'',ok:'Place it',placeholder:'https://…/picture.png'},function(p){
      if(!p||!p.trim()) return;
      placeFromAddress(p.trim());
    });
  }

  /* ---- From files: every picture already added --------------------------- */
  /* picCap: the name of the tab of a picture's notes that becomes its
     caption ('' none) */
  var picQ='',picIn='',picCap='';
  /* the flip book the list adds pages to, while it is opened for one:
     each click adds a page and the list stays open for the next */
  var picFlip=null;
  function picIntoFlip(idx){
    var s=pres.slides[cur],a=s&&(s.annots||[])[idx];
    if(!a||a.k!=='flip') return;
    picFilesOpen();
    picFlip=a;
    picFilesDraw();
  }
  function picToFlip(bn,r,tile){
    var a=picFlip,s=pres.slides[cur];
    if(!a||!s||(s.annots||[]).indexOf(a)<0){
      toast('That flip book is no longer on this slide');return;}
    (r.k==='file'?projBlobGet(r.f.id):Promise.resolve(r.src)).then(function(src){
      if(!src){toast('This picture is not stored in this browser');return;}
      var fr={src:src};
      var nm=flipNameOf(r.k==='file'?r.f.path:(r.fname||''));
      if(nm) fr.label=nm;
      if(r.k==='file') fr.pf=r.f.id;
      a.frames=flipFrames(a).slice();a.frames.push(fr);
      a.at=a.frames.length-1;
      markDirty();renderSlide();
      if(typeof renderFlipPane==='function') renderFlipPane();
      if(tile) tile.classList.add('pp-added');
      toast('Added as page '+a.frames.length+(nm?(': '+nm):''));
    });
  }
  function picFilesEl(){
    var d=$('#pic-pick');
    if(d) return d;
    d=document.createElement('div');
    d.id='pic-pick';d.className='sh-menu pic-pick';d.hidden=true;
    d.tabIndex=-1;
    d.setAttribute('role','dialog');d.setAttribute('aria-label','Pictures already added');
    d.innerHTML='<div class="pp-head"><span class="pp-t ovw-t">Pictures already added</span>'
      +'<span class="pp-sub" id="pic-pick-sub"></span><span class="deck-spring"></span>'
      +'<button class="dbtn dc-icon" id="pic-pick-x" type="button" aria-label="Close"'
      +' title="Close (Esc)">'+bic('exit')+'</button></div>'
      +'<div class="pp-bar"><input class="ask-in pp-q" id="pic-pick-q" type="search"'
      +' spellcheck="false" autocomplete="off" placeholder="Find a picture by name"'
      +' aria-label="Find a picture"><span id="pic-pick-in-w"></span>'
      +'<span class="pfp-vlab">Picture size</span><span id="pic-pick-sz"></span></div>'
      +'<div class="pp-grid" id="pic-pick-grid" role="listbox"></div>'
      +'<div class="pp-foot"><span class="pp-n" id="pic-pick-n"></span>'
      +'<span class="deck-spring"></span><span id="pic-pick-acts"></span></div>';
    d.addEventListener('mousedown',function(e){
      if(e.target.closest&&e.target.closest('input,select,textarea')) return;
      /* the press keeps the focus in the list, so its Escape closes it
         (a click on a heading would otherwise leave the keys with the
         page) */
      e.preventDefault();
      try{d.focus({preventScroll:true});}catch(x){}
    });
    d.addEventListener('keydown',function(e){
      if(e.key==='Escape'){e.preventDefault();e.stopPropagation();overlayHide(d);return;}
      e.stopPropagation();
      if(e.key==='Enter'&&e.target.id==='pic-pick-q'){
        var t=d.querySelector('.pjt-tile');
        if(t){e.preventDefault();t.click();}
      }
    });
    (deckEl||document.body).appendChild(d);
    d.querySelector('#pic-pick-x').addEventListener('click',function(){overlayHide(d);});
    d.querySelector('#pic-pick-q').addEventListener('input',function(){
      picQ=this.value;picFilesDraw();});
    return d;
  }
  function picFilesDraw(){
    var d=picFilesEl(),bn=(typeof projPicProject==='function')?projPicProject():'';
    var rows=picAddedRows();
    var w=d.querySelector('#pic-pick-in-w');w.innerHTML='';
    var sel=picInSelect(bn,picIn);sel.id='pic-pick-in';
    picIn=sel.value;
    sel.addEventListener('change',function(){picIn=sel.value;picFilesDraw();});
    w.appendChild(sel);
    /* the names of the tabs of notes with words in them, among these
       pictures: one becomes the caption of the picture placed */
    var capNames=[],capSeen={},notes=bn?pnAll(bn):{};
    if(bn) rows.forEach(function(r){
      pnTabsOf(bn,pnKeyOf(r),notes).forEach(function(t){
        var k=t.name.toLowerCase();
        if(t.text.trim()&&!capSeen[k]){capSeen[k]=1;capNames.push(t.name);}
      });
    });
    /* (a page of a flip book has no caption) */
    if(capNames.length&&!picFlip){
      var cs=document.createElement('select');
      cs.className='rbn-sel pic-in';cs.id='pic-pick-cap';
      cs.setAttribute('aria-label','Caption from the picture’s notes');
      cs.title='A picture with a tab of notes of this name gets its words as '
        +'its caption';
      [['','No caption']].concat(capNames.map(function(n){
        return [n,'Caption: '+n];})).forEach(function(p){
        var o=document.createElement('option');
        o.value=p[0];o.textContent=p[1];cs.appendChild(o);
      });
      cs.value=capNames.indexOf(picCap)>=0?picCap:'';
      picCap=cs.value;
      cs.addEventListener('change',function(){picCap=cs.value;});
      w.appendChild(cs);
    } else if(!picFlip) picCap='';
    /* the picture size All images has, shared with it */
    var pref=(typeof projImgPrefs==='function')?projImgPrefs():{size:'s'};
    d.setAttribute('data-isz',pref.size);
    var szw=d.querySelector('#pic-pick-sz');szw.innerHTML='';
    [['s','Small'],['m','Medium'],['l','Large']].forEach(function(p){
      var b=pfBtn('',p[1],'Picture size: '+p[1],function(){
        if(typeof projImgPrefsSet==='function') projImgPrefsSet('size',p[0]);
        picFilesDraw();});
      b.setAttribute('aria-pressed',String(pref.size===p[0]));
      szw.appendChild(b);
    });
    d.querySelector('#pic-pick-sub').textContent=picFlip
      ?'Click pictures to add them as pages of the flip book'
      :(bn?('in “'+bn+'”'):'');
    d.querySelector('.pp-t').textContent=picFlip?'Add pages':'Pictures already added';
    var grid=d.querySelector('#pic-pick-grid');grid.innerHTML='';
    var shown=rows.filter(function(r){return picMatch(bn,r,picQ,picIn);});
    /* this file's first, then the project's files, then the rest */
    var cur0=pres&&pres.name;
    shown.sort(function(a,b){
      var ha=picDecks(a).indexOf(cur0)>=0?0:1,hb=picDecks(b).indexOf(cur0)>=0?0:1;
      return ha-hb||(a.k===b.k?0:a.k==='file'?-1:1)
        ||picName(bn,a).localeCompare(picName(bn,b));
    });
    if(!shown.length){
      grid.appendChild(pfEl('p','pfp-hint pp-none',rows.length
        ?'No picture matches. Try another name, or In every file.'
        :(bn?'No pictures in the project yet.'
          :'No pictures in this '+(kindWord(presKind(pres))||'presentation')
          +' yet. From computer adds one.')));
    }
    shown.forEach(function(r){
      var cell=pfEl('div','pjt-cell');
      var t=document.createElement('button');
      t.type='button';t.className='pjt-tile';t.setAttribute('role','option');
      var nm=picName(bn,r);
      t.title=picFlip?('Add '+(r.k==='file'?('“'+r.f.path+'”'):'this picture')
        +' as a page'):('Put '+(r.k==='file'?('“'+r.f.path+'”'):'this picture')
        +' on the slide');
      var box=pfEl('span','pjt-thumb');
      var im=document.createElement('img');im.alt='';im.loading='lazy';
      box.appendChild(im);t.appendChild(box);
      t.appendChild(pfEl('span','pjt-tile-nm',nm));
      t.appendChild(pfEl('span','pjt-tile-in',picWhere(bn,r)));
      if(r.k==='file') projBlobGet(r.f.id).then(function(x){if(x) im.src=x;});
      else im.src=r.src;
      t.addEventListener('click',function(e){
        e.stopPropagation();
        if(picFlip){picToFlip(bn,r,t);return;}
        overlayHide(d);picPut(bn,r,im);});
      cell.appendChild(t);
      /* Copy, to paste into another file of the project */
      if(r.k==='file'){
        var cp=pfBtn(bic('copy'),'Copy','Copy “'+r.f.path+'”; Ctrl+V pastes it into any file of the project',
          function(){overlayHide(d);projPicCopy(bn,r.f.id);});
        cp.className+=' pjt-copy';
        cell.appendChild(cp);
      }
      grid.appendChild(cell);
    });
    d.querySelector('#pic-pick-n').textContent=shown.length+' of '+rows.length
      +' picture'+(rows.length===1?'':'s');
    var acts=d.querySelector('#pic-pick-acts');acts.innerHTML='';
    if(picFlip){
      var done=pfBtn(bic('tick'),'Done','Close this list',function(){overlayHide(d);});
      done.id='pic-pick-done';
      acts.appendChild(done);
    } else if(bn){
      var up=pfBtn(bic('upload'),'Upload pictures','Add pictures to the project’s images folder',function(){
          projUploadAsk(bn,'images',function(){picFilesDraw();},'image/*');});
      up.id='pic-pick-up';
      acts.appendChild(up);
      acts.appendChild(pfBtn(bic('image'),'All images','Every picture of the '
        +'project, with its size, where it is used and its path',function(){
          overlayHide(d);projTabShow(bn,'g:images');}));
    } else {
      acts.appendChild(pfBtn(bic('upload'),'From computer','A picture file '
        +'from this computer',function(){overlayHide(d);imgPickComputer();}));
    }
  }
  /* a picture of the list onto the slide: a file of the project tied to
     the file; one inside a presentation, copied into this one */
  function picPut(bn,r,im){
    var cap='';
    if(bn&&picCap) pnTabsOf(bn,pnKeyOf(r)).forEach(function(t){
      if(!cap&&t.name.toLowerCase()===picCap.toLowerCase()) cap=t.text;});
    function captioned(){if(cap.trim()) pnCaptionNew(cap);}
    if(r.k==='file'){projPlaceImage(bn,r.f.id,'',null,captioned);return;}
    var ar=(im&&im.naturalWidth)?(im.naturalHeight/im.naturalWidth):0;
    /* the copy keeps the link to the file on this computer the picture
       came from, so Refresh reads it again for this use too */
    var from=null;
    (r.uses||[]).forEach(function(u){
      if(!from&&u.a&&u.a.fkey) from={key:u.a.fkey,name:u.a.fname||r.fname||''};});
    placeImage(r.src,ar,from);
    toast('Added '+(r.fname?('“'+r.fname+'”'):'the picture'));
    captioned();
  }
  function picFilesOpen(){
    picFlip=null;
    var d=picFilesEl();
    d.querySelector('#pic-pick-q').value=picQ;
    picFilesDraw();
    setTimeout(function(){
      overlayShow(null,d);
      floatBelowRibbon(d);
      try{d.querySelector('#pic-pick-q').focus({preventScroll:true});}catch(e){}
    },0);
  }

  /* ---- All images: the same search and file filter --------------------- */
  var picAllQ='',picAllIn='';
  /* the bar over All images' list; `els` pairs each row's element with
     its row, and the ones that do not match are hidden where they are */
  function picAllBar(bn,col,pairs){
    var bar=pfEl('div','pfp-acts pfp-imgfind');
    var q=document.createElement('input');
    q.type='search';q.className='ask-in pp-q';q.id='pfp-img-find';
    q.placeholder='Find a picture by name';q.setAttribute('aria-label','Find a picture');
    q.value=picAllQ;
    var sel=picInSelect(bn,picAllIn,true);sel.id='pfp-img-in';
    picAllIn=sel.value;
    var n=pfEl('span','pfp-vlab pp-n');
    var none=pfEl('p','pfp-hint pp-none','No picture matches. Try another '
      +'name, or In every file.');
    none.hidden=true;
    /* narrowed to one file, the way back to the whole project's */
    var every=pfBtn(bic('open'),'Every file','Show the pictures of every file of the '
      +'project',function(){sel.value='';picAllIn='';apply();});
    every.id='pfp-img-every';
    function apply(){
      var k=0;
      pairs.forEach(function(p){
        var on=picMatch(bn,p[1],picAllQ,picAllIn);
        p[0].hidden=!on;
        if(on) k++;
      });
      n.textContent=k+' of '+pairs.length+' shown';
      none.hidden=!!k||!pairs.length;
      every.hidden=!picAllIn;
    }
    q.addEventListener('input',function(){picAllQ=q.value;apply();});
    q.addEventListener('keydown',function(e){e.stopPropagation();});
    sel.addEventListener('change',function(){picAllIn=sel.value;apply();});
    bar.appendChild(q);bar.appendChild(sel);bar.appendChild(every);
    bar.appendChild(n);
    col.appendChild(bar);
    col.appendChild(none);
    return apply;
  }

  function picBoot(){
    var pi=$('#et-pimage');
    if(pi) pi.addEventListener('click',function(e){e.stopPropagation();picFilesOpen();});
    var A=window.SemApp;
    if(A){
      /* for the tests and the shell */
      A.picSrc=function(){picSrcOpen($('#et-image'));};
      A.picFiles=picFilesOpen;
    }
  }
