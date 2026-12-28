  /* ================================================================
     23d-cite-ui.js: adding a source and citing it

     Part of the deck editor's single IIFE (see 00-page.js); it does not
     parse on its own. Its only load-time code is citeUiBoot(), called from
     the boot sequence.

     The References tab is on every file, as it is in Word, with:
       Add source       a form for a journal article, a book, a chapter, a
                        conference paper, a thesis, a report or a web
                        page, with the fields that kind has; Find by DOI
                        fills it in (doi.org, from the app or the site);
                        and where it is kept: the project's references
                        file, this file only, or the Global references
                        every file can cite.
       Import .bib      a BibTeX file's entries, kept the same way.
       New .bib file    a named .bib in the project, shown in the
                        References pane (23e-ref-pane.js).
       All references   the References pane down the side.
       Insert citation  a small list to pick from, searched as you type,
                        put where you were typing.
       Bibliography, Style, Cross-reference (references to the file's own
       figures, tables, equations and slides; the name "Reference" would be
       ambiguous with citations). */

  /* ---- Where a source is kept ---- */
  /* a project's own page (a references file, a picture) is up in the
     slide's place: there is no "this file" to keep a source in or cite */
  function citeUiOnPage(){return !!(deckEl&&deckEl.classList.contains('pfp-open'));}
  function citeUiPlaces(){
    var bn=(typeof projMine==='function')?projMine():'';
    var out=[];
    if(bn) out.push({id:'project',label:'This project’s references file',
      hint:'Every file of “'+bn+'” can cite the reference'});
    if(!citeUiOnPage())
      out.push({id:'file',label:'Only this '+(kindWord(presKind(pres))||'presentation'),
        hint:'Kept inside this file'});
    out.push({id:'global',label:'Global references',
      hint:'Every file of Junoview can cite the reference'});
    return out;
  }
  function citeUiTaken(k){
    var lib=bibLib();
    return !!(lib&&lib[k]);
  }
  /* a source kept where `place` says */
  function citeUiKeep(place,pairs){
    if(place==='global'){rlPutAll(pairs);return 'the Global references';}
    if(place==='project'){
      var bn=projMine();
      if(bn){
        /* on a references file's page, into that file */
        var fid=(typeof projPageKey==='string'&&projPageKey.indexOf('f:')===0)
          ?projPageKey.slice(2):'';
        /* or the .bib the References pane is showing */
        if(!fid&&typeof rpBibFid==='function') fid=rpBibFid();
        var pf=fid?projFile(bn,fid):null;
        var f=rlProjPutAll(bn,pairs,(pf&&projKindOf(pf)==='bib')?fid:null);
        return f?projBase(f.path):'the project’s references file';
      }
    }
    citeLibStep(function(){pairs.forEach(function(p){
      bibOf()[p[0]]=p[1];
      if(pres.bibg&&pres.bibg[p[0]]) delete pres.bibg[p[0]];
    });});
    return 'this file';
  }

  /* ---- The DOI, looked up ---- */
  /* the BibTeX doi.org holds for a DOI: from the app through its own
     server, from the site straight from doi.org (it answers any page) */
  function citeDoiBib(doi){
    doi=String(doi||'').trim().replace(/^https?:\/\/(dx\.)?doi\.org\//i,'')
      .replace(/^doi:\s*/i,'');
    if(!/^10\.\d{4,9}\/\S+$/.test(doi))
      return Promise.reject(new Error('Not a DOI: it should start “10.” and have a slash'));
    if(APP.mode==='app'&&typeof APP.api==='function')
      return APP.api('/api/doi',{doi:doi}).then(function(j){return String((j&&j.bibtex)||'');});
    return fetch('https://doi.org/'+encodeURI(doi),{headers:{
      Accept:'application/x-bibtex; charset=utf-8'}}).then(function(r){
      if(!r.ok) throw new Error(r.status===404?'doi.org does not know that DOI'
        :'doi.org answered '+r.status);
      return r.text();
    });
  }

  /* ---- The Add source form ---- */
  var SRC_TYPES=[
    ['article','Journal article',['author','title','journal','year','volume','number','pages','doi']],
    ['book','Book',['author','title','publisher','address','year','edition','doi']],
    ['incollection','Chapter in a book',['author','title','booktitle','editor','publisher','year','pages','doi']],
    ['inproceedings','Conference paper',['author','title','booktitle','year','pages','publisher','doi']],
    ['phdthesis','Thesis',['author','title','school','year','url']],
    ['techreport','Report',['author','title','institution','number','year','url']],
    ['online','Web page',['author','title','organization','year','url','urldate']],
    ['misc','Other',['author','title','howpublished','year','url']]];
  var SRC_LABELS={author:'Authors',editor:'Editors',title:'Title',journal:'Journal',
    booktitle:'Book title',publisher:'Publisher',address:'Place published',
    edition:'Edition',year:'Year',volume:'Volume',number:'Issue',pages:'Pages',
    doi:'DOI',url:'Link',school:'University',institution:'Institution',
    organization:'Website',urldate:'Accessed on',howpublished:'Published in'};
  /* how to type it, never an example that looks typed */
  var SRC_HINTS={author:'One per line: Family, Given (Smith, Jane A.)',
    editor:'One per line: Family, Given',doi:'10.…',url:'https://…',
    urldate:'YYYY-MM-DD'};
  /* fields drawn side by side, small */
  var SRC_SMALL={year:1,volume:1,number:1,pages:1,edition:1,urldate:1};
  function srcTypeOf(t){
    t=String(t||'').toLowerCase();
    if(t==='inbook') t='incollection';
    if(t==='conference') t='inproceedings';
    if(t==='mastersthesis'||t==='thesis') t='phdthesis';
    if(t==='report') t='techreport';
    if(t==='booklet') t='book';
    for(var i=0;i<SRC_TYPES.length;i++) if(SRC_TYPES[i][0]===t) return SRC_TYPES[i];
    return t==='online'||t==='electronic'?SRC_TYPES[6]:SRC_TYPES[7];
  }
  /* "A and B" -> one per line, and back */
  function srcNamesIn(v){return String(v||'').split(/\s+and\s+/i).map(function(s){
    return s.trim();}).filter(Boolean).join('\n');}
  function srcNamesOut(v){
    return String(v||'').split(/\n|;/).map(function(s){return s.trim();})
      .filter(Boolean).join(' and ');}
  /* a key from the first author and the year: smith2020, smith2020b... */
  function srcKeyFor(ent){
    var ns=bibNameList(ent,'author');
    var fam=ns.length?ns[0].family:(String(ent.title||'').split(/\s+/)[0]||'source');
    try{fam=fam.normalize('NFKD');}catch(e){}
    fam=fam.toLowerCase().replace(/[^a-z0-9]/g,'')||'source';
    var k=fam+(bibYear(ent)||''),n=0,base=k;
    while(citeUiTaken(k)&&n<30){n++;k=base+String.fromCharCode(97+n);}
    return k;
  }
  var srcState=null;
  function srcHost(dlg){
    var host=(deckEl&&!deckEl.hidden)?deckEl:document.body;
    if(dlg.parentNode!==host) host.appendChild(dlg);
  }
  function srcEl(){
    var d=$('#src-dlg');
    if(d) return d;
    d=document.createElement('div');
    d.id='src-dlg';d.className='aa-dlg src-dlg';d.hidden=true;
    d.setAttribute('role','dialog');d.setAttribute('aria-modal','true');
    d.setAttribute('aria-labelledby','src-t');
    d.innerHTML='<div class="aa-box src-box">'
      +'<div class="aa-head"><span class="eq-t" id="src-t">Add a reference</span>'
      +'<span class="deck-spring"></span>'
      +'<button class="dbtn dc-icon" id="src-close" type="button" aria-label="Cancel"'
      +' title="Cancel (Esc)">'+bic('exit')+'</button></div>'
      +'<div class="src-doi" id="src-doi-row"><label for="src-find">DOI</label>'
      +'<input class="ask-in" id="src-find" type="text" spellcheck="false" autocomplete="off"'
      +' placeholder="10.1038/s41586-020-2649-2">'
      +'<button class="dbtn" id="src-find-go" type="button">'+bic('find')+' Fill in</button></div>'
      +'<div class="src-said" id="src-said" hidden></div>'
      /* the fields scroll; the DOI above and the verbs below stay put */
      +'<div class="src-body">'
      +'<div class="src-types" id="src-types" role="radiogroup" aria-label="What it is"></div>'
      +'<div class="src-fields" id="src-fields"></div>'
      +'</div>'
      +'<div class="src-where" id="src-where"></div>'
      +'<div class="src-key"><label for="src-key">Cite it as</label>'
      +'<span class="src-keyb">[@</span><input class="ask-in" id="src-key" type="text"'
      +' spellcheck="false" autocomplete="off"><span class="src-keyb">]</span></div>'
      +'<div class="aa-foot"><span class="aa-count src-warn" id="src-warn"></span>'
      +'<span class="deck-spring"></span>'
      +'<button class="dbtn" id="src-cancel" type="button">Cancel</button>'
      +'<button class="dbtn" id="src-ok" type="button"></button>'
      +'<button class="dbtn primary" id="src-cite" type="button"></button></div></div>';
    shadeWatch(d);
    d.addEventListener('mousedown',function(e){
      if(e.target===d&&!shadeTyped(d)) srcClose();});
    d.addEventListener('keydown',function(e){
      e.stopPropagation();
      if(e.key==='Escape'){e.preventDefault();srcClose();}
      else if(e.key==='Enter'&&e.target.tagName==='INPUT'&&e.target.id!=='src-find'){
        e.preventDefault();srcDone(!!(srcState&&srcState.o.cite));
      } else if(e.key==='Enter'&&e.target.id==='src-find'){e.preventDefault();srcDoi();}
    });
    (deckEl||document.body).appendChild(d);
    dlgStill(d);
    d.querySelector('#src-close').addEventListener('click',srcClose);
    d.querySelector('#src-cancel').addEventListener('click',srcClose);
    d.querySelector('#src-ok').addEventListener('click',function(){srcDone(false);});
    d.querySelector('#src-cite').addEventListener('click',function(){srcDone(true);});
    d.querySelector('#src-find-go').addEventListener('click',srcDoi);
    d.querySelector('#src-key').addEventListener('input',function(){srcState.keyTyped=true;});
    return d;
  }
  /* the form, for one kind: its fields with what is filled in kept */
  function srcDraw(){
    var d=srcEl(),st=srcState,T=srcTypeOf(st.ent.type);
    var types=d.querySelector('#src-types');types.innerHTML='';
    SRC_TYPES.forEach(function(t){
      var b=document.createElement('button');
      b.type='button';b.className='dbtn src-type';b.textContent=t[1];
      b.setAttribute('role','radio');
      b.setAttribute('aria-checked',t[0]===T[0]?'true':'false');
      b.addEventListener('click',function(){srcRead();st.ent.type=t[0];srcDraw();});
      types.appendChild(b);
    });
    var box=d.querySelector('#src-fields');box.innerHTML='';
    var small=null;
    /* the DOI is the field at the top, unless that is put away */
    var top=!d.querySelector('#src-doi-row').hidden;
    T[2].forEach(function(f){
      if(f==='doi'&&top) return;
      var lab=document.createElement('label');lab.className='src-f'+(SRC_SMALL[f]?' src-small':'');
      var nm=document.createElement('span');nm.className='src-fl';
      nm.textContent=(f==='booktitle'&&T[0]==='inproceedings')?'Conference'
        :(f==='number'&&T[0]==='techreport')?'Report number':SRC_LABELS[f];
      lab.appendChild(nm);
      var multi=(f==='author'||f==='editor');
      var inp=document.createElement(multi?'textarea':'input');
      inp.className='ask-in';inp.id='src-'+f;inp.setAttribute('data-f',f);
      if(multi) inp.rows=2; else inp.type='text';
      inp.spellcheck=(f==='title');inp.autocomplete='off';
      if(SRC_HINTS[f]) inp.placeholder=SRC_HINTS[f];
      var v=st.ent[f]||(f==='journal'?st.ent.journaltitle:'')||'';
      inp.value=multi?srcNamesIn(v):String(v).replace(/--/g,'–');
      /* "Cite it as" follows the first author and the year as they are
         typed, until it is typed itself */
      if(f==='author'||f==='year'||f==='title') inp.addEventListener('input',srcKeyLive);
      lab.appendChild(inp);
      if(SRC_SMALL[f]){
        if(!small){small=document.createElement('div');small.className='src-row';box.appendChild(small);}
        small.appendChild(lab);
      } else {small=null;box.appendChild(lab);}
    });
    var wh=d.querySelector('#src-where');wh.innerHTML='';
    wh.hidden=!st.o.places;
    if(st.o.places){
      var h=document.createElement('label');h.className='src-fl';
      h.htmlFor='src-place';h.textContent='Keep in';
      wh.appendChild(h);
      var pl=document.createElement('select');pl.className='ask-in';pl.id='src-place';
      st.o.places.forEach(function(p){
        var op=document.createElement('option');op.value=p.id;op.textContent=p.label;
        pl.appendChild(op);});
      pl.value=st.place;
      wh.appendChild(pl);
      var hn=document.createElement('span');hn.className='src-ph';
      wh.appendChild(hn);
      function said(){
        st.place=pl.value;
        hn.textContent=st.o.places.filter(function(p){
          return p.id===st.place;})[0].hint;
      }
      pl.addEventListener('change',said);said();
    }
    var key=d.querySelector('#src-key');
    key.value=st.key;key.readOnly=!!st.o.key;
    key.title=st.o.key?'The key cannot change, because citations use it'
      :'The short name used in citations';
  }
  /* what is typed, into the entry (BibTeX's field names) */
  function srcDoiBare(v){
    return String(v||'').trim().replace(/^https?:\/\/(dx\.)?doi\.org\//i,'')
      .replace(/^doi:\s*/i,'');
  }
  function srcRead(){
    var d=srcEl(),st=srcState;
    if(!d.querySelector('#src-doi-row').hidden){
      var doi=srcDoiBare(d.querySelector('#src-find').value);
      if(doi) st.ent.doi=doi; else delete st.ent.doi;
    }
    $$('[data-f]',d).forEach(function(inp){
      var f=inp.getAttribute('data-f'),v=String(inp.value||'').trim();
      if(f==='author'||f==='editor') v=srcNamesOut(v);
      if(f==='pages') v=v.replace(/\s*[–—-]+\s*/g,'--');
      if(f==='doi') v=srcDoiBare(v);
      if(v) st.ent[f]=v; else delete st.ent[f];
    });
    if(!st.o.key&&!st.keyTyped) st.key=srcKeyFor(st.ent);
    else st.key=String(d.querySelector('#src-key').value||'').trim();
  }
  function srcKeyLive(){
    var st=srcState;
    if(!st||st.o.key||st.keyTyped) return;
    srcRead();
    var k=$('#src-key');
    if(k) k.value=st.key;
  }
  function srcSay(msg,bad){
    var s=$('#src-said');
    if(!s) return;
    s.textContent=msg;s.hidden=!msg;s.classList.toggle('bad',!!bad);
  }
  function srcDoi(){
    var d=srcEl(),v=String(d.querySelector('#src-find').value||'').trim();
    if(!v){srcSay('Paste the DOI first (it starts “10.”)',true);return;}
    srcSay('Asking doi.org…');
    citeDoiBib(v).then(function(text){
      var got=bibParse(text),ks=Object.keys(got.entries);
      if(!ks.length){srcSay('No details found for that DOI. Check it, or type them in',true);return;}
      var e=got.entries[ks[0]];
      srcState.ent=Object.assign({},e);
      /* the key made the way every other is (smith2020), not doi.org's */
      if(!srcState.o.key&&!srcState.keyTyped) srcState.key=srcKeyFor(e);
      srcDraw();
      srcSay('Filled in from doi.org: check it, then add it');
    }).catch(function(e){srcSay(citeNetSay(e),true);});
  }
  /* o: {key (editing one: kept), old, places, place, cite (offer Add and
     cite), title, ok}; cb(key, entry, place, andCite) */
  function srcFormOpen(o,cb){
    o=o||{};
    var d=srcEl();
    srcState={o:o,cb:cb,ent:Object.assign({type:'article'},o.old||{}),
      key:o.key||'',keyTyped:false,
      place:o.place||(o.places&&o.places[0]&&o.places[0].id)||''};
    if(!srcState.key) srcState.key=o.old?srcKeyFor(srcState.ent):'';
    d.querySelector('#src-t').textContent=o.title||(o.key?'Edit “'+o.key+'”':'Add a reference');
    d.querySelector('#src-find').value=(o.old&&o.old.doi)||'';
    d.querySelector('#src-doi-row').hidden=!!o.key&&!!(o.old&&o.old.doi);
    var ok=d.querySelector('#src-ok'),ci=d.querySelector('#src-cite');
    ok.innerHTML=bic(o.key?'tick':'plus')+' '+esc(o.ok||(o.key?'Save':'Add'));
    ci.innerHTML=bic('quote')+' Add and cite';
    ci.hidden=!o.cite;
    ok.classList.toggle('primary',!o.cite);
    d.querySelector('#src-warn').textContent='';
    srcSay('');
    srcDraw();
    srcHost(d);
    d.hidden=false;
    var first=d.querySelector(o.key?'#src-title':'#src-find');
    setTimeout(function(){try{(first||d.querySelector('#src-title')).focus();}catch(e){}},0);
  }
  function srcClose(){
    var d=$('#src-dlg');
    if(d) d.hidden=true;
    srcState=null;
    if(typeof lbCaretBack==='function') lbCaretBack();
  }
  function srcDone(andCite){
    var st=srcState;
    if(!st) return;
    srcRead();
    var w=$('#src-warn');
    if(!st.ent.author&&!st.ent.title){w.textContent='A source needs its authors or its title';return;}
    if(!/^[A-Za-z0-9_:.+-]{1,60}$/.test(st.key)){
      w.textContent='“Cite it as”: letters, numbers and _ : . - + only, no spaces';return;}
    if(!st.o.key&&st.o.taken&&st.o.taken(st.key)){
      w.textContent='[@'+st.key+'] is taken by another source: change “Cite it as”';return;}
    /* a field of another kind, typed before the kind was changed, goes
       (the DOI is asked for every kind) */
    var keep=srcTypeOf(st.ent.type)[2];
    SRC_TYPES.forEach(function(t){t[2].forEach(function(f){
      if(f!=='doi'&&keep.indexOf(f)<0&&!(st.o.old&&st.o.old[f]))
        delete st.ent[f];});});
    var ent=st.ent,key=st.key,place=st.place,cb=st.cb;
    srcClose();
    cb(key,ent,place,andCite);
  }

  /* ---- Citing -------------------------------------------------------------- */
  /* where the words were being typed as a door was pressed */
  var citeAt=null;
  function citeNoteCaret(){
    citeAt=null;
    if(typeof isLogbook==='function'&&isLogbook()){
      if(typeof lbCaretNote==='function') lbCaretNote();
      citeAt={lb:1};
      return;
    }
    if(typeof refDlgNote==='function'){refDlgNote();citeAt=refCaret;refCaret=null;}
  }
  /* [@key] where the caret was, else at the end of the selected text box,
     else in a small new box on the slide; in a logbook, at its caret */
  function citeInsertAt(key,at){
    if(typeof isLogbook==='function'&&isLogbook()){
      if(lbCiteInsert(key)){citePaneSync();toast('Cited [@'+key+'] where you were');}
      return;
    }
    var tok='[@'+key+']';
    if(at&&at.idx!=null&&typeof fontRunPut==='function'&&fontRunPut(at)){
      var ed=activeTextEditable(),sel=window.getSelection();
      var r0=sel.rangeCount?sel.getRangeAt(0):null;
      if(r0){
        r0.collapse(false);
        var sc=r0.startContainer,prev=(sc.nodeType===3&&r0.startOffset>0)
          ?sc.nodeValue.charAt(r0.startOffset-1):'';
        var put=(prev&&!/[\s(\[]/.test(prev)?' ':'')+tok;
        if(ed&&ed.__jvJ) edOp(ed,function(){
          try{document.execCommand('insertText',false,put);}catch(e){}});
        else try{document.execCommand('insertText',false,put);}catch(e){}
        if(ed) ed.blur();
        citePaneSync();
        toast('Cited [@'+key+'] where you were typing');
        return;
      }
    }
    var s=pres.slides[cur];
    if(!s) return;
    var a=(typeof selAnnot==='number')?(s.annots||[])[selAnnot]:null;
    if(a&&a.k==='text'&&!a.bib&&!a.maths){
      var add=(a.text?' ':'')+tok;
      a.text=String(a.text||'')+add;
      if(a.html) a.html=richSuffix(a.html,add);
      markDirty();
      var la=stage.querySelector('.annot-layer');
      if(la){renderAnnots(la,s);paintSel(la);}
      citePaneSync();
      toast('Cited [@'+key+'] at the end of the selected text box');
      return;
    }
    s.annots=s.annots||[];
    var spot=freeSpot(8,82,50,8);
    s.annots.push({k:'text',x:spot.x,y:spot.y,w:50,h:8,size:2.6,text:tok});
    markDirty();
    setTool('select');
    var l=stage.querySelector('.annot-layer');
    if(l){renderAnnots(l,s);selectAnnot(l,s.annots.length-1);}
    citePaneSync();
    toast('Cited [@'+key+'] in a new text box',5000);
  }
  /* Add source, from the References tab: kept where it is asked to be,
     and cited at once when that is what was pressed */
  function citeAddSource(at){
    srcFormOpen({places:citeUiPlaces(),cite:!citeUiOnPage(),taken:citeUiTaken},
      function(key,ent,place,andCite){
        var where=citeUiKeep(place,[[key,ent]]);
        if(andCite) citeInsertAt(key,at);
        else {
          if(isLogbook()) lbRerender(); else renderSlide();
          citePaneSync();
          toast('Added [@'+key+'] to '+where,5000);
        }
      });
  }

  /* ---- Insert citation: a list to pick from ------------------------------ */
  function citePickEl(){
    var p=$('#cite-pick');
    if(p) return p;
    p=document.createElement('div');
    p.id='cite-pick';p.className='sh-menu cite-pick';p.hidden=true;
    p.setAttribute('role','dialog');p.setAttribute('aria-label','Insert a citation');
    p.innerHTML='<div class="cp-head"><span class="cp-t">Insert a citation</span>'
      +'<input class="ask-in cp-q" id="cite-pick-q" type="search" spellcheck="false"'
      +' autocomplete="off" placeholder="Find by author, title or year"'
      +' aria-label="Find a source"></div>'
      +'<div class="cp-list" id="cite-pick-list" role="listbox"></div>'
      +'<div class="cp-foot"><button class="dbtn" id="cite-pick-add" type="button">'
      +bic('plus')+' Add reference</button>'
      +'<button class="dbtn" id="cite-pick-all" type="button">'
      +bic('quote')+' All references</button></div>';
    p.addEventListener('mousedown',function(e){
      if(!(e.target.closest&&e.target.closest('input'))) e.preventDefault();});
    p.addEventListener('keydown',function(e){
      if(e.key==='Escape'){e.preventDefault();e.stopPropagation();overlayHide(p);return;}
      e.stopPropagation();
      if(e.key==='Enter'){
        var on=p.querySelector('.cp-row.on')||p.querySelector('.cp-row');
        if(on){e.preventDefault();on.click();}
      } else if(e.key==='ArrowDown'||e.key==='ArrowUp'){
        e.preventDefault();
        var rs=$$('.cp-row',p),i=rs.indexOf(p.querySelector('.cp-row.on'));
        i=Math.max(0,Math.min(rs.length-1,i+(e.key==='ArrowDown'?1:-1)));
        rs.forEach(function(r,k){r.classList.toggle('on',k===i);});
        if(rs[i]) rs[i].scrollIntoView({block:'nearest'});
      }
    });
    (deckEl||document.body).appendChild(p);
    p.querySelector('#cite-pick-q').addEventListener('input',citePickDraw);
    p.querySelector('#cite-pick-add').addEventListener('click',function(){
      var at=citeAt;overlayHide(p);citeAddSource(at);});
    p.querySelector('#cite-pick-all').addEventListener('click',function(){
      overlayHide(p);refPaneOpen({view:'all'});});
    return p;
  }
  function citePickDraw(){
    var p=citePickEl(),list=p.querySelector('#cite-pick-list');
    var q=String(p.querySelector('#cite-pick-q').value||'').trim().toLowerCase();
    var lib=bibLib(),used=citeOrder();
    list.innerHTML='';
    var keys=Object.keys(lib||{}).filter(function(k){
      if(!q) return true;
      var e=lib[k],hay=(k+' '+(e.author||'')+' '+(e.title||'')+' '+bibYear(e)+' '
        +(e.journal||e.booktitle||e.publisher||'')).toLowerCase();
      return q.split(/\s+/).every(function(w){return hay.indexOf(w)>=0;});
    });
    /* the first author typed comes before a co-author of that name, and
       both before a word found elsewhere */
    var w0=q.split(/\s+/)[0],rank={};
    if(q) keys.forEach(function(k){
      var au=bibAuthors(lib[k]).map(function(n){return n.toLowerCase();});
      rank[k]=au[0]&&au[0].indexOf(w0)===0||k.toLowerCase().indexOf(w0)===0?0
        :au.some(function(n){return n.indexOf(w0)===0;})?1:2;
    });
    keys.sort(function(a,b){
      var ua=used[a]?0:1,ub=used[b]?0:1;
      return (rank[a]||0)-(rank[b]||0)
        ||ua-ub||bibShort(lib[a]).localeCompare(bibShort(lib[b]));
    });
    if(!keys.length){
      var none=document.createElement('div');none.className='cp-none';
      none.textContent=Object.keys(lib||{}).length
        ?'No source matches “'+q+'”.'
        :'No sources yet.';
      list.appendChild(none);
      return;
    }
    keys.slice(0,200).forEach(function(k,i){
      var e=lib[k],r=document.createElement('button');
      r.type='button';r.className='cp-row'+(i===0?' on':'');
      r.setAttribute('role','option');
      var w=document.createElement('span');w.className='cp-who';
      w.textContent=bibShort(e);r.appendChild(w);
      var t=document.createElement('span');t.className='cp-ti';
      t.textContent=e.title||'(no title)';r.appendChild(t);
      var kind=(typeof bibSrcKind==='function')?bibSrcKind(k):'own';
      var b=document.createElement('span');b.className='cp-at';
      /* where it is kept, said as the References pane says it */
      b.textContent=rpWhere(k).name;
      r.appendChild(b);
      if(used[k]){var c=document.createElement('span');c.className='cp-used';
        c.textContent='cited';r.appendChild(c);}
      r.title='[@'+k+'] '+bibFormat(e);
      r.addEventListener('click',function(){
        var at=citeAt;overlayHide(p);citeInsertAt(k,at);});
      list.appendChild(r);
    });
  }
  function citePickOpen(btn){
    var p=citePickEl();
    p.querySelector('#cite-pick-q').value='';
    citePickDraw();
    /* a tick later: an overlay shown from a click is otherwise closed by
       that same click reaching the document */
    setTimeout(function(){
      overlayShow(btn||null,p);
      /* under the door it came from, kept inside the window */
      var r=(btn&&btn.getBoundingClientRect)?btn.getBoundingClientRect():null;
      if(r&&!r.width) r=null;
      var w=p.offsetWidth||440,h=p.offsetHeight||300;
      var left=r?r.left:(innerWidth-w)/2,top=r?r.bottom+6:innerHeight*0.14;
      left=Math.max(16,Math.min(left,innerWidth-w-16));
      if(top+h>innerHeight-12) top=Math.max(12,innerHeight-h-12);
      p.style.left=Math.round(left)+'px';p.style.top=Math.round(top)+'px';
      try{p.querySelector('#cite-pick-q').focus({preventScroll:true});}catch(e){}
    },0);
  }

  /* ---- The References tab's buttons ---- */
  /* Bibliography in a presentation: the list of references already on a
     slide, gone to; else a box on this slide that fills itself from the
     citations (and runs on to the next box when it is full) */
  function citeBibDoor(){
    var at=-1,ai=-1;
    (pres.slides||[]).forEach(function(sl,i){
      if(at>=0) return;
      (sl.annots||[]).forEach(function(a,j){
        if(at<0&&a&&a.bib&&!a.bibCont){at=i;ai=j;}});
    });
    if(at<0){
      /* the list is made of what is cited, so there is none before that */
      if(!citeUsed().length)
        toast('Nothing is cited yet. Press Insert citation first',5000);
      else citeInsertBibBox();
      return;
    }
    if(at!==cur) go(at);
    var l=stage.querySelector('.annot-layer');
    if(l) selectAnnot(l,ai);
    toast('The references are on slide '+slideNo(at),5000);
  }
  function citeImportAsk(){
    var bn=(typeof projMine==='function')?projMine():'';
    citeFilePick(function(text,name){
      var got=bibParse(text),ks=Object.keys(got.entries);
      if(!ks.length){toast('No BibTeX entries in '+(name||'that file'));return;}
      var t=bibTake(bibLib(),got.entries,name,got.bad);
      if(t.put.length) citeUiKeep(bn?'project':'file',t.put);
      /* (a logbook's caret stays in its words) */
      if(isLogbook()) lbRerender(); else renderSlide();
      citePaneSync();
      toast(t.said,t.ms);
    });
  }
  function citeUiBoot(){
    function door(id,fn,note){
      var b=$(id);
      if(!b) return;
      var noted=false;
      /* the caret as the door is pressed, before the press takes the
         focus; pressed from the keyboard, as it is clicked */
      if(note) b.addEventListener('mousedown',function(e){
        e.preventDefault();citeNoteCaret();noted=true;});
      b.addEventListener('click',function(e){
        e.stopPropagation();
        if(note&&!noted) citeNoteCaret();
        noted=false;
        fn(b);
      });
    }
    door('#ref-add',function(){citeAddSource(citeAt);},true);
    door('#ref-import',citeImportAsk,true);
    door('#lb-cite',function(b){citePickOpen(b);},true);
    window.SemDeckSource={open:srcFormOpen,doiBib:citeDoiBib,pick:citePickOpen};
  }
