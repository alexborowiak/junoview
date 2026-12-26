  /* ================================================================
     23e-ref-pane.js: the References pane

     Part of the deck editor's single IIFE (see 00-page.js); it does not
     parse on its own. Its only load-time code is rpBoot(), called from the
     boot sequence.

     The Citations pane is the References pane, down the side as Layers and
     Notes are (with an edge tab of its own once it has been opened):
       Find               author, title, year, journal, DOI or key
       Used here / Not used / All, with how many of each
       Kept in            everywhere the file can cite from: the file
                          itself, each .bib of the project, Global
       Citation / Title / Key   how each row reads
       a row              Cite puts it where you were typing; pressed, the
                          row opens to its full reference, Edit and Remove
       Maximise           the pane over the whole page, every row with its
                          full reference (Restore brings the page back)
       Open as a tab      the References page, or, showing one .bib of
                          the project, that file's own tab
     and at its foot Add source, Import .bib, Export .bib (what is listed),
     New .bib file in a project, and the reference style. */

  var rpView='',rpIn='',rpOpenKey='',rpMore=0,rpAt=null,rpPres=null,rpShowV='';
  var RP_PAGE=150;
  function rpShowMode(){
    if(!rpShowV){
      var v=lsGet('jv-refs-show');
      rpShowV=(v==='title'||v==='key')?v:'cite';
    }
    return rpShowV;
  }
  function rpKind(){
    return (typeof kindWord==='function'&&kindWord(presKind(pres)))||'presentation';
  }
  /* where a source is kept, as Kept in names the place */
  function rpWhere(k){
    var kind=(typeof bibSrcKind==='function')?bibSrcKind(k):'own';
    if(kind==='project'){
      var f=projBibEntries().src[k];
      return {id:f?'p:'+f.id:'project',name:f?projBase(f.path):'The project'};
    }
    if(kind==='global') return {id:'global',name:'Global'};
    if(kind==='carried') return {id:'global',name:'Global (a copy)'};
    return {id:'own',name:'This '+rpKind()};
  }
  function rpTitle(e){return String((e&&e.title)||'').replace(/[{}]/g,'').trim();}
  function rpLabel(k,e){
    var m=rpShowMode();
    if(m==='key') return k;
    if(m==='title') return rpTitle(e)||bibShort(e);
    return bibShort(e);
  }
  /* the .bib of the project the open pane is showing, or '' */
  function rpBibFid(){
    var p=$('#citepane');
    return (p&&!p.hidden&&rpIn.indexOf('p:')===0)?rpIn.slice(2):'';
  }
  /* the caret as the pane is first pressed, before the press takes it */
  function rpNote(e){
    var p=$('#citepane');
    if(!p||(document.activeElement&&p.contains(document.activeElement)
       &&document.activeElement!==document.body)) return;
    if(e&&e.target&&e.target.closest&&e.target.closest('.selpane-h')) return;
    citeNoteCaret();rpAt=citeAt;
  }

  /* ---- The pane's bones, made once --------------------------------------- */
  var RP_VIEWS=[['used','Used here','Sources this file cites, in order of first citation'],
    ['unused','Not used','Sources this file can cite and does not yet'],
    ['all','All','Every reference this file can cite, used or not']];
  var RP_SHOWS=[['cite','Citation','Each as it is cited: Smith et al. 2020'],
    ['title','Title','Each by its title'],
    ['key','Key','Each by the key [@key] cites it by']];
  function rpSkel(body){
    if(body.querySelector('#refp-q')) return;
    body.classList.add('refp-body');
    function seg(list,cls,data,label){
      return '<div class="refp-seg '+cls+'s" role="group" aria-label="'+label+'">'
        +list.map(function(v){
          return '<button type="button" class="'+cls+'" data-'+data+'="'+v[0]
            +'" aria-pressed="false" title="'+esc(v[2])+'"><span>'+esc(v[1])
            +'</span>'+(data==='view'?' <span class="refp-n"></span>':'')+'</button>';
        }).join('')+'</div>';
    }
    body.innerHTML='<div class="refp-top">'
      +'<div class="refp-qwrap">'+bic('find')+'<input type="search" class="refp-q" id="refp-q"'
      +' spellcheck="false" autocomplete="off" placeholder="Find a source: author, title,'
      +' year or key" aria-label="Find a source"></div>'
      +seg(RP_VIEWS,'refp-view','view','Which sources')
      +'<div class="refp-opts"><label class="refp-inl"><span>Kept in</span><select class="refp-in"'
      +' id="refp-in" aria-label="Where the sources listed are kept"></select></label>'
      +'<div class="refp-showl"><span>Show as</span>'
      +seg(RP_SHOWS,'refp-show','show','Show each as')+'</div></div>'
      +'<div class="refp-bibbar" id="refp-bibbar" hidden><span class="refp-bibnm"></span>'
      +'<button type="button" class="dbtn refp-act" id="refp-bibtab" title="Open this .bib file on its own tab">'+bic('window')
      +' Open as a tab</button></div>'
      +'</div>'
      +'<div class="refp-list" id="refp-list" role="list" aria-label="Sources"></div>'
      +'<div class="refp-foot">'
      +'<div class="refp-acts">'
      +'<button type="button" class="dbtn refp-act" id="refp-add" title="Add an article, book, thesis or web page, typed or from its DOI">'
      +bic('plus')+' Add reference</button>'
      +'<button type="button" class="dbtn refp-act" id="refp-import" title="Import sources from a BibTeX file (.bib)">'+bic('upload')+' Import .bib</button>'
      +'<button type="button" class="dbtn refp-act" id="refp-export" title="Save these sources as a BibTeX file (.bib)">'+bic('download')+' Export .bib</button>'
      +'<button type="button" class="dbtn refp-act" id="refp-newbib" hidden title="A new .bib file in this project">'
      +bic('doc')+' New .bib file</button>'
      +'</div>'
      +'<div class="refp-style"><label class="refp-stl">Style <select class="ct-style"'
      +' id="ct-style" aria-label="The reference style" title="How citations and the reference list are written"></select></label>'
      +'<button type="button" class="dbtn refp-act" id="refp-foot" aria-pressed="false"'
      +' title="List each slide’s sources along its bottom edge">'+bic('footer')
      +' Sources on each slide</button></div>'
      +'<div class="refp-preview ct-preview" id="refp-preview"></div>'
      +'</div>';
    var sel=body.querySelector('#ct-style');
    CITE_STYLES.forEach(function(s){
      var o=document.createElement('option');o.value=s.id;o.textContent=s.name;
      sel.appendChild(o);
    });
    sel.addEventListener('change',function(){citeStyleSet(sel.value);});
    body.querySelector('#refp-q').addEventListener('input',function(){rpMore=0;rpDraw();});
    body.querySelector('#refp-q').addEventListener('keydown',function(e){
      if(e.key==='Escape'&&this.value){e.preventDefault();e.stopPropagation();
        this.value='';rpDraw();}
    });
    $$('.refp-view',body).forEach(function(b){
      b.addEventListener('click',function(){rpView=b.dataset.view;rpMore=0;rpDraw();});});
    $$('.refp-show',body).forEach(function(b){
      b.addEventListener('click',function(){
        rpShowV=b.dataset.show;lsSet('jv-refs-show',rpShowV);rpDraw();});});
    body.querySelector('#refp-in').addEventListener('change',function(){
      rpIn=this.value;rpMore=0;rpDraw();});
    body.querySelector('#refp-bibtab').addEventListener('click',rpOpenTab);
    body.querySelector('#refp-add').addEventListener('click',function(){
      citeAddSource(rpAt);});
    body.querySelector('#refp-import').addEventListener('click',citeImportAsk);
    body.querySelector('#refp-export').addEventListener('click',function(){
      var r=rpListed();
      citeExportBib(r.keys,r.lib,r.name);
    });
    body.querySelector('#refp-newbib').addEventListener('click',citeNewBib);
    body.querySelector('#refp-foot').addEventListener('click',function(){
      var cfg=citeCfg();
      pres.cite=pres.cite||{};
      if(cfg.foot) delete pres.cite.foot; else pres.cite.foot=1;
      markDirty();renderSlide();rpDraw();
    });
  }

  /* ---- What is listed ---- */
  var rpLast=null;
  function rpRows(){
    var lib=bibLib()||{},used=citeOrder();
    var q=String(($('#refp-q')||{}).value||'').trim().toLowerCase();
    var words=q?q.split(/\s+/):[];
    var rows=Object.keys(lib).map(function(k){
      return {k:k,e:lib[k],w:rpWhere(k),n:used[k]||0};});
    /* cited and found nowhere: listed, to be added */
    Object.keys(used).forEach(function(k){
      if(!lib[k]) rows.push({k:k,e:null,w:{id:'?',name:'Not found'},n:used[k],miss:1});
    });
    rows=rows.filter(function(r){
      if(rpIn&&r.w.id!==rpIn&&!r.miss) return false;
      if(rpIn&&r.miss) return false;
      if(!words.length) return true;
      var hay=(r.k+' '+(r.e?bibFormat(r.e)+' '+(r.e.author||'')+' '
        +(r.e.journal||r.e.booktitle||''):'')).toLowerCase();
      return words.every(function(w){return hay.indexOf(w)>=0;});
    });
    return {rows:rows,lib:lib,used:used,q:q};
  }
  /* the rows the list shows now, as Export .bib saves them */
  function rpListed(){
    var R=rpRows(),view=rpView||'all';
    var keys=R.rows.filter(function(r){
      return !r.miss&&(view==='all'||(view==='used'?r.n:!r.n));}).map(function(r){return r.k;});
    var nm=(pres&&pres.name)||'references';
    if(rpIn.indexOf('p:')===0){
      var f=projFile(projMine(),rpIn.slice(2));
      if(f) nm=projBase(f.path).replace(/\.bib$/i,'');
    } else if(rpIn==='global') nm='Global references';
    if(view==='used') nm+=' - cited';
    return {keys:keys,lib:R.lib,name:nm};
  }

  /* ---- The pane, drawn ---- */
  /* no source anywhere the file cites from, and nothing cited */
  function rpNone(){
    return !Object.keys(bibLib()||{}).length&&!Object.keys(citeOrder()).length;
  }
  function rpDraw(){
    rpExportSync();
    var p=$('#citepane'),body=$('#citepane-body');
    if(!p||p.hidden||!body) return;
    rpSkel(body);
    if(rpPres!==pres){rpPres=pres;rpOpenKey='';rpMore=0;}
    var bn=(typeof projMine==='function')?projMine():'';
    var bibs=bn?projBibFiles():[];
    /* Kept in: everywhere, this file, each .bib of the project, Global */
    var kw=rpKind();
    var opts=[['','Everywhere this '+kw+' can cite from'],['own','Only this '+kw]];
    bibs.forEach(function(f){opts.push(['p:'+f.id,projBase(f.path)]);});
    opts.push(['global','Global references']);
    if(!opts.some(function(o){return o[0]===rpIn;})) rpIn='';
    var sel=$('#refp-in'),sig=opts.map(function(o){return o.join('=');}).join('|');
    if(sel.dataset.sig!==sig){
      sel.innerHTML='';
      opts.forEach(function(o){
        var e=document.createElement('option');e.value=o[0];e.textContent=o[1];
        sel.appendChild(e);});
      sel.dataset.sig=sig;
    }
    sel.value=rpIn;
    /* one .bib of the project: its name, and its own tab a press away */
    var bar=$('#refp-bibbar'),bf=rpIn.indexOf('p:')===0?projFile(bn,rpIn.slice(2)):null;
    bar.hidden=!bf;
    var tabB=$('#citepane-tab');
    if(tabB) tabB.title=bf?('Open '+projBase(bf.path)+' on a tab of its own')
      :'Open the References page on its own tab';
    /* with no sources the pane is that, and the two ways to add one: the
       search, the views and the style are for a list */
    body.classList.toggle('refp-bare',rpNone());
    var R=rpRows(),cfg=citeCfg(),st=cfg.style;
    var num=citeStyleOf(st).kind==='num',house=citeStyleHouse(st);
    var letters=house?csLetters(st,Object.keys(R.used),R.lib):{};
    var nU=R.rows.filter(function(r){return r.n;}).length,nAll=R.rows.length;
    if(!rpView) rpView=Object.keys(R.used).length?'used':'all';
    var cnt={used:nU,unused:nAll-nU,all:nAll};
    $$('.refp-view',p).forEach(function(b){
      var on=b.dataset.view===rpView;
      b.classList.toggle('on',on);b.setAttribute('aria-pressed',String(on));
      b.querySelector('.refp-n').textContent=String(cnt[b.dataset.view]);
    });
    $$('.refp-show',p).forEach(function(b){
      var on=b.dataset.show===rpShowMode();
      b.classList.toggle('on',on);b.setAttribute('aria-pressed',String(on));
    });
    if(bf){
      var inBib=R.rows.length;
      bar.querySelector('.refp-bibnm').textContent=projBase(bf.path)+', '+inBib
        +' source'+(inBib===1?'':'s')+(R.q?' found':'');
    }
    var rows=R.rows.filter(function(r){
      return rpView==='all'||(rpView==='used'?r.n:!r.n);});
    rows.sort(function(a,b){
      if(rpView==='used') return a.n-b.n;
      var la=(a.e?rpLabel(a.k,a.e):a.k).toLowerCase(),lb=(b.e?rpLabel(b.k,b.e):b.k).toLowerCase();
      return la<lb?-1:la>lb?1:a.k.localeCompare(b.k);
    });
    var list=$('#refp-list');
    var keepTop=list.scrollTop;
    list.innerHTML='';
    if(!rows.length){
      var none=document.createElement('div');none.className='refp-none';
      var any=Object.keys(R.lib).length;
      none.textContent=R.q?('No source matches “'+R.q+'”.')
        :!any?(bf?projBase(bf.path)+' has no sources yet.':'No sources yet.')
        :rpView==='used'?'Nothing cited yet. Not used lists what you can cite.'
        :rpView==='unused'?'Every reference here is cited.'
        :bf?(projBase(bf.path)+' has no sources yet.')
        :rpIn==='global'?'No global references yet.'
        :'No sources yet.';
      list.appendChild(none);
    }
    var lim=RP_PAGE*(rpMore+1);
    rows.slice(0,lim).forEach(function(r){list.appendChild(rpRow(r,num,house,st,letters));});
    if(rows.length>lim){
      var more=document.createElement('button');
      more.type='button';more.className='dbtn refp-more-b';
      more.textContent='Show '+Math.min(RP_PAGE,rows.length-lim)+' more of '
        +(rows.length-lim);
      more.addEventListener('click',function(){rpMore++;rpDraw();});
      list.appendChild(more);
    }
    list.scrollTop=keepTop;
    /* the foot: New .bib file in a project; the style and how it reads */
    var nb=$('#refp-newbib');nb.hidden=!bn||citeUiOnPage();
    $('#refp-export').disabled=!rows.some(function(r){return !r.miss;});
    var ss=$('#ct-style');if(ss.value!==st) ss.value=st;
    var fb=$('#refp-foot');
    fb.hidden=(typeof isLogbook==='function'&&isLogbook());
    fb.setAttribute('aria-pressed',String(!!cfg.foot));fb.classList.toggle('on',!!cfg.foot);
    var pv=citeStylePreview(st),pe=$('#refp-preview');
    pe.innerHTML='';
    if(pv){
      pe.appendChild(document.createTextNode('In the words: '+pv.mark+'; in the list: '));
      var ph=document.createElement('span');ph.innerHTML=pv.html;pe.appendChild(ph);
    }
  }
  function rpRow(r,num,house,st,letters){
    var k=r.k,e=r.e;
    var row=document.createElement('div');
    row.className='refp-row ct-entry'+(r.n?' used':'')+(r.miss?' missing':'')
      +(rpOpenKey===k?' open':'');
    row.setAttribute('role','listitem');row.dataset.key=k;
    var main=document.createElement('button');
    main.type='button';main.className='refp-main';
    main.setAttribute('aria-expanded',String(rpOpenKey===k));
    var nb=document.createElement('span');nb.className='ct-num';
    nb.textContent=r.n?(num?('['+r.n+']'):'cited'):'';
    nb.title=r.n?('Cited in this '+rpKind()+(num?(' as ['+r.n+']'):'')):'';
    main.appendChild(nb);
    var lab=document.createElement('span');
    lab.className='ct-ref'+(rpShowMode()==='key'||r.miss?' refp-mono':'');
    lab.textContent=r.miss?k:rpLabel(k,e);
    lab.title=k;
    main.appendChild(lab);
    var fr=document.createElement('span');
    fr.className='ct-from'+(r.w.id==='global'?' ct-global':r.miss?' ct-miss':'');
    fr.textContent=r.w.name;
    main.appendChild(fr);
    var full=r.miss?('Cited as [@'+k+'] and in none of the places this '+rpKind()
      +' cites from'):(house?csText(citeStyleEntry(st,e,letters[k])):bibFormat(e));
    main.title=full;
    main.addEventListener('click',function(){
      rpOpenKey=rpOpenKey===k?'':k;
      var was=$$('.refp-row.open',row.parentNode);
      was.forEach(function(x){if(x!==row){x.classList.remove('open');
        var m=x.querySelector('.refp-main');if(m) m.setAttribute('aria-expanded','false');}});
      row.classList.toggle('open',rpOpenKey===k);
      main.setAttribute('aria-expanded',String(rpOpenKey===k));
    });
    row.appendChild(main);
    var cite=document.createElement('button');
    cite.type='button';cite.className='dbtn ct-btn refp-cite';
    if(r.miss){
      cite.innerHTML=bic('plus')+' Add';
      cite.title='Add the source [@'+k+'] stands for';
      cite.addEventListener('click',function(){rpAddMissing(k);});
    } else {
      cite.innerHTML=bic('quote')+' Cite';
      cite.title='Put [@'+k+'] where you were typing';
      cite.addEventListener('click',function(){citeInsertAt(k,rpAt);});
    }
    row.appendChild(cite);
    var more=document.createElement('div');more.className='refp-more';
    var fl=document.createElement('div');fl.className='refp-full';
    if(!r.miss&&house) fl.innerHTML=citeStyleEntry(st,e,letters[k]);
    else fl.textContent=full;
    more.appendChild(fl);
    var ky=document.createElement('div');ky.className='refp-key';
    ky.textContent='[@'+k+'], '+r.w.name;
    more.appendChild(ky);
    if(!r.miss){
      var bs=document.createElement('div');bs.className='refp-btns';
      var b=function(ic,label,title,fn){
        var x=document.createElement('button');
        x.type='button';x.className='dbtn ct-btn';
        x.innerHTML=bic(ic)+' '+esc(label);x.title=title;
        x.addEventListener('click',function(ev){ev.stopPropagation();fn();});
        bs.appendChild(x);return x;
      };
      b('pen','Edit','Change what this source says (its key stays '+k+')',
        function(){citeEditEntry(k);});
      b('trash','Remove','Take this source out of '+r.w.name,function(){rpRemove(k,r);});
      if(e.doi) b('link','Open DOI','Open https://doi.org/'+e.doi+' in your browser',
        function(){window.open('https://doi.org/'+encodeURI(String(e.doi)),'_blank','noopener');});
      more.appendChild(bs);
    }
    row.appendChild(more);
    return row;
  }
  /* a source taken out of where it is kept: a global one only when asked
     twice over, a cited one only when told what that does */
  function rpRemove(k,r){
    var kind=(typeof bibSrcKind==='function')?bibSrcKind(k):'own';
    var own=bibOf(),from=r.w.name;
    if(kind==='global'){
      askYes({title:'Remove “'+k+'” from Global?',
        what:'Removed from Global for every file. Files that cite it keep their copy.',
        ok:'Remove reference',cancel:'Keep reference',danger:true},function(y){
        if(y===true) rlDrop(k);});
      return;
    }
    if(kind==='carried'){
      citeLibStep(function(){delete pres.bibg[k];});return;}
    function drop(){
      citeLibStep(function(){
        if(own[k]) delete own[k];
        else if(typeof projBibDrop==='function') projBibDrop(k);
      });
    }
    if(!r.n){drop();return;}
    askYes({title:'Remove “'+k+'”?',
      what:'It is taken out of '+from+'. It is cited in this '+rpKind()
        +': the citation will read ?'+k+' until it is added back.',
      ok:'Remove reference',cancel:'Keep reference',danger:true},function(y){
      if(y===true) drop();});
  }
  /* a key cited and found nowhere: the form, its key already given */
  function rpAddMissing(k){
    srcFormOpen({key:k,title:'Add the source [@'+k+'] cites',ok:'Add',
      places:citeUiPlaces(),cite:false},function(key,ent,place){
      var where=citeUiKeep(place,[[key,ent]]);
      renderSlide();citePaneSync();
      toast('Added [@'+key+'] to '+where,5000);
    });
  }

  /* ---- Opened, maximised, on a tab ---- */
  /* o: {view, in} */
  function refPaneOpen(o){
    o=o||{};
    if(o.view) rpView=o.view;
    if(o.in!=null) rpIn=o.in;
    rpMore=0;
    var p=$('#citepane');
    if(!p) return;
    if(p.hidden) paneShow('citepane');
    rpDraw();
    rpDoorsSync();
  }
  function rpMaxSet(on){
    var p=$('#citepane'),b=$('#citepane-max');
    if(!p) return;
    p.classList.toggle('pane-max',on);
    if(b){
      b.innerHTML=bic(on?'collapse':'expand')+' '+(on?'Restore':'Maximise');
      b.setAttribute('aria-pressed',String(on));
      b.title=on?'Back to the side, with the page beside it'
        :'Show the list full page, with full references';
    }
    syncPaneDock();
  }
  function rpOpenTab(){
    var bn=projMine(),fid=rpIn.indexOf('p:')===0?rpIn.slice(2):'';
    if(bn&&fid&&projFile(bn,fid)){projTabShow(bn,'f:'+fid);return;}
    if(APP&&typeof APP.refsShow==='function')
      APP.refsShow({view:rpIn==='global'?'global':'all'});
  }
  /* New .bib file: named, made in the project, and shown in the pane --
     its own tab only when asked for */
  function citeNewBib(){
    var bn=(typeof projMine==='function')?projMine():'';
    if(!bn){
      toast('A .bib file needs a project, and this '+rpKind()+' is not in one',7000);
      return;
    }
    var b=projRec(bn);
    if(!b) return;
    askText({title:'A new .bib file in “'+bn+'”',
      label:'Name',
      value:projFreePath(b,'references.bib'),ok:'Create'},function(v){
      if(v==null) return;
      var nm=String(v).trim().replace(/[\\/:*?"<>|]+/g,' ').trim();
      if(!nm) return;
      if(!/\.bib$/i.test(nm)) nm+='.bib';
      var f=rlProjMakeBib(bn,nm);
      if(!f) return;
      refPaneOpen({in:'p:'+f.id,view:'all'});
      toast('Made '+f.path+': Add reference '
        +'and Import .bib keep sources in it',6000);
    });
  }
  /* Export .bib on the ribbon: there when there is something to save, as
     the pane's */
  function rpExportSync(){
    var ex=$('#ref-export'),none=!Object.keys(bibLib()||{}).length;
    if(ex&&ex.hidden!==none){ex.hidden=none;rbnRegroupFor(ex);}
  }
  /* the doors that change with the file: New .bib file is there in a
     project, where one can be kept; the pane follows the file on screen */
  function rpDoorsSync(){
    var bn=(typeof projMine==='function')?projMine():'';
    var nb=$('#ref-file');
    if(nb){
      if(nb.hidden!==!bn){nb.hidden=!bn;rbnRegroupFor(nb);}
      if(bn) nb.title='A new BibTeX file (.bib) in “'+bn+'”';
    }
    rpExportSync();
    var p=$('#citepane');
    if(p&&!p.hidden&&rpPres!==pres) rpDraw();
  }
  function rpBoot(){
    var p=$('#citepane');
    if(!p) return;
    /* the caret before a press in the pane takes it */
    p.addEventListener('mousedown',rpNote,true);
    var mx=$('#citepane-max');
    if(mx) mx.addEventListener('click',function(e){
      e.stopPropagation();rpMaxSet(!p.classList.contains('pane-max'));});
    var tb=$('#citepane-tab');
    if(tb) tb.addEventListener('click',function(e){e.stopPropagation();rpOpenTab();});
    p.addEventListener('keydown',function(e){
      if(e.key==='Escape'&&p.classList.contains('pane-max')
         &&!(e.target&&e.target.closest&&e.target.closest('input,select'))){
        e.stopPropagation();rpMaxSet(false);}
    });
    /* the ribbon's doors: All references is this pane, never another page */
    var all=$('#lb-refs-tab');
    if(all) all.addEventListener('click',function(e){
      e.stopPropagation();
      if(p.hidden) refPaneOpen({}); else paneHide('citepane');});
    var nb=$('#ref-file');
    if(nb) nb.addEventListener('click',function(e){e.stopPropagation();citeNewBib();});
    var ex=$('#ref-export');
    if(ex) ex.addEventListener('click',function(e){
      e.stopPropagation();
      var lib=bibLib()||{},cited=citeUsed().filter(function(k){return !!lib[k];});
      if(cited.length) citeExportBib(cited,lib,((pres&&pres.name)||'references')+' - cited');
      else citeExportBib(Object.keys(lib),lib,(pres&&pres.name)||'references');
    });
    /* Insert caption: the Picture tab's Caption, from here too, as Word has
       it under References */
    var cap=$('#ref-cap');
    if(cap) cap.addEventListener('click',function(e){
      e.stopPropagation();
      var s3=pres.slides[cur],a=(typeof selAnnot==='number'&&s3)?(s3.annots||[])[selAnnot]:null;
      if(!a||!capTarget(a)){
        /* a logbook's table is in its words: the one the caret is in */
        var lbk=isLogbook();
        if(lbk&&(!a||a.flow)&&!activeTextEditable()) lbCaretLast();
        var tb=lbk?lbTblAt():null;
        if(tb){lbTblCaption(tb);return;}
        toast(lbk?'Click in a table, or select a picture, chart or code box first'
          :'Select a picture, chart, table or code box first',6000);
        return;
      }
      if(capHasOne(a)){
        var ci=capOfFig(s3,a),l=stage.querySelector('.annot-layer');
        if(ci>=0&&l){selectAnnot(l,ci);showFmt();}
        toast('This '+capWord(a).toLowerCase()+' already has a caption; it is now selected',5000);
        return;
      }
      addCaption(selAnnot);
    });
    rpDoorsSync();
    window.SemDeckRefPane={open:refPaneOpen,max:rpMaxSet,draw:rpDraw,
      newBib:citeNewBib};
  }
