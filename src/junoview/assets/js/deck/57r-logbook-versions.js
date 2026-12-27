/* 57r-logbook-versions.js: versions of a logbook's page.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Versions of a page ----
     A slide's version is another slide (sl.alt); a logbook's page is its
     share of flowing words, so a version of a page is another version of
     the words on it: the paragraphs the page shows when the version is
     made become a group (each paragraph data-ver, the group's id), and
     the group's other versions are kept in pres.lbver[id] = {on, v:[{name,
     html}]}. The version on show is the words in the text (edited,
     printed, exported, counted like any others) and the rest wait; to
     switch is to put the words on show away as theirs and the chosen
     version's in their place. Words around the group flow as ever, so a
     longer version pushes the pages after it on.
     The page's thumbnail says how many versions it holds and opens them;
     its right-click menu adds one (a copy of the words to change), and the
     menu switches, renames, deletes, or keeps the one on show and lets the
     others go. Every step is one Ctrl+Z. (Nothing marks the words in the
     column: a mark on a paragraph that starts a page would sit in the gap
     between the pages.) */
  function lbVerStore(){
    if(!pres.lbver||typeof pres.lbver!=='object') pres.lbver={};
    return pres.lbver;
  }
  /* the words of the versions that are not on show, as markup: a note whose
     mark is in one of them is still in use */
  function lbVerHtml(){
    var st=pres.lbver||{};
    return Object.keys(st).map(function(id){
      var g=st[id]||{};
      return (g.v||[]).map(function(v,n){
        return n===g.on?'':String((v&&v.html)||'');}).join('');}).join('');
  }
  function lbVerId(){
    return 'v'+Date.now().toString(36)+Math.floor(Math.random()*1296).toString(36);
  }
  /* the paragraphs of section `key` (live column flushed first) */
  function lbVerParas(key){
    var tx=lbTx();
    if(tx&&tx._lbKey===key){
      if(tx.__jvFlush) tx.__jvFlush();
      flushTextEdits();
      markDirty();
      tx.__lbDead=1;
    }
    var fl=lbFlowOf(key);
    return parasFrom(fl,fl.text,fl.html||'');
  }
  /* the page each paragraph of a section is on (the live column's own, or
     its layout's), as deck indices */
  function lbVerPages(key){
    var run=lbRunOf(key),tx=lbTx();
    if(tx&&tx._lbKey===key&&typeof lbParaPages==='function'){
      var pp=lbParaPages(tx);
      if(pp) return pp;
    }
    return (lbLayoutOf(key).pp||[]).map(function(v){
      return run.at+Math.min(run.n-1,v||0);});
  }
  /* the version groups on page k: [id] */
  function lbVerOnPage(k){
    var s=pres.slides[k];
    if(!s||!pres.lbver) return [];
    var key=lbKey(s),fl=lbFlowOf(key),h=String(fl.html||'');
    if(h.indexOf('data-ver=')<0) return [];
    var ps=parasFrom(fl,fl.text,h),pp=lbVerPages(key),out=[];
    ps.forEach(function(p,i){
      if(p.ver&&pres.lbver[p.ver]&&pp[i]===k&&out.indexOf(p.ver)<0) out.push(p.ver);});
    return out;
  }
  /* the group's run in its section: {key, i0, i1} */
  function lbVerRun(gid){
    var hit=null;
    lbSecList().some(function(r){
      var fl=lbFlowOf(r.id),h=String(fl.html||'');
      var tx=lbTx(),live=tx&&tx._lbKey===r.id;
      if(!live&&h.indexOf('data-ver="'+gid+'"')<0) return false;
      var ps=live?paraEls(tx).map(function(e){return paraAttrs(e);})
        :parasFrom(fl,fl.text,h);
      var i0=-1,i1=-1;
      ps.forEach(function(p,i){if(p.ver===gid){if(i0<0) i0=i;i1=i+1;}});
      if(i0<0) return false;
      hit={key:r.id,i0:i0,i1:i1};
      return true;
    });
    return hit;
  }
  /* Paragraphs moved in the column (a heading's part) join the version of a
     page they land in, and leave one whose other paragraphs stayed behind:
     a version is one run, and a switch takes all between its ends. */
  function lbVerMoved(tx,mv){
    function ver(p){return (p&&p.getAttribute('data-ver'))||'';}
    var pv=ver(mv[0].previousElementSibling),
      nx=ver(mv[mv.length-1].nextElementSibling),stayed={};
    paraEls(tx).forEach(function(p){
      if(ver(p)&&mv.indexOf(p)<0) stayed[ver(p)]=1;});
    mv.forEach(function(p){
      var k=ver(p);
      if(k&&stayed[k]&&k!==pv&&k!==nx){p.removeAttribute('data-ver');k='';}
      if(!k&&pv&&pv===nx) p.setAttribute('data-ver',pv);
    });
  }
  /* a version's name when it is made: the first number not in use */
  function lbVerName(g){
    var n=g.v.length+1;
    while(g.v.some(function(v){return v.name==='Version '+n;})) n++;
    return 'Version '+n;
  }
  /* Add a version of the words on page k */
  function lbVerAdd(k){
    var s=pres.slides[k];
    if(!s) return;
    var key=lbKey(s),pp=lbVerPages(key);
    var ps=lbVerParas(key);
    var idx=[];
    pp.forEach(function(pg,i){if(pg===k&&i<ps.length) idx.push(i);});
    if(!idx.length){toast('That page has no words of its own to make a version of',5000);return;}
    var i0=idx[0],i1=idx[idx.length-1]+1;
    /* a group already there on the page: a version more of it */
    var gid=null;
    for(var i=i0;i<i1&&!gid;i++) if(ps[i].ver&&pres.lbver&&pres.lbver[ps[i].ver]) gid=ps[i].ver;
    var st=lbVerStore();
    if(gid){
      var run=lbVerRun(gid);
      if(run){i0=run.i0;i1=run.i1;}
      var g=st[gid];
      g.v[g.on].html=parasHtml(ps.slice(i0,i1));
      g.v.push({name:lbVerName(g),html:g.v[g.on].html});
      g.on=g.v.length-1;
    } else {
      gid=lbVerId();
      for(var j=i0;j<i1;j++) ps[j].ver=gid;
      var html=parasHtml(ps.slice(i0,i1));
      st[gid]={on:1,v:[{name:'Version 1',html:html},{name:'Version 2',html:html}]};
    }
    lbSecStore(key,ps);
    markDirty();
    refresh();
    toast(st[gid].v[st[gid].on].name+' of this page: change its words; the page’s thumbnail switches between versions',7000);
  }
  /* Switch group `gid` to version `n` */
  function lbVerSwitch(gid,n){
    var g=(pres.lbver||{})[gid],run=lbVerRun(gid);
    if(!g||!run||!g.v[n]||n===g.on) return;
    var ps=lbVerParas(run.key);
    g.v[g.on].html=parasHtml(ps.slice(run.i0,run.i1));
    var nv=parasParse(g.v[n].html,null);
    nv.forEach(function(p){p.ver=gid;});
    if(!nv.length) nv=[paraNew({ver:gid},'')];
    ps.splice.apply(ps,[run.i0,run.i1-run.i0].concat(nv));
    g.on=n;
    lbSecStore(run.key,ps);
    markDirty();
    refresh();
    toast('Showing '+g.v[n].name,3000);
  }
  function lbVerRename(gid,n){
    var g=(pres.lbver||{})[gid];
    if(!g||!g.v[n]) return;
    askText({title:'Name this version',value:g.v[n].name,ok:'Rename'},function(v){
      v=(v==null)?'':String(v).trim();
      if(!v) return;
      g.v[n].name=v.slice(0,60);
      markDirty();refresh();
    });
  }
  /* delete version n (never the last); the one on show goes to its
     neighbour first */
  function lbVerDelete(gid,n){
    var g=(pres.lbver||{})[gid];
    if(!g||!g.v[n]) return;
    if(g.v.length<=2){lbVerKeep(gid,n===0?1:0,true);return;}
    if(n===g.on) lbVerSwitch(gid,n>0?n-1:1);
    g.v.splice(n,1);
    if(g.on>n) g.on--;
    markDirty();refresh();
  }
  /* KEEP version n: it is the words, and the group is gone */
  function lbVerKeep(gid,n,quiet){
    var g=(pres.lbver||{})[gid];
    if(!g) return;
    if(n!==g.on) lbVerSwitch(gid,n);
    var run=lbVerRun(gid);
    if(run){
      var ps=lbVerParas(run.key);
      for(var i=run.i0;i<run.i1;i++) delete ps[i].ver;
      lbSecStore(run.key,ps);
    }
    delete pres.lbver[gid];
    if(!Object.keys(pres.lbver).length) delete pres.lbver;
    markDirty();refresh();
    if(!quiet) toast('Kept '+g.v[n].name+'; the other versions are gone (Ctrl+Z brings them back)',6000);
  }
  /* the versions menu of a group */
  function lbVerMenu(gid,ev){
    var g=(pres.lbver||{})[gid];
    if(!g) return;
    var old=$('#film-menu'); if(old) old.remove();
    var m=document.createElement('div');
    m.className='sh-menu film-menu';m.id='film-menu';
    function row(label,fn,title,on){
      var b=document.createElement('button');
      b.className='dbtn vw-opt'+(on?' on':'');
      b.textContent=label;
      if(title) b.title=title;
      b.addEventListener('click',function(e){e.stopPropagation();m.remove();fn();});
      m.appendChild(b);
      return b;
    }
    menuHead(m,'versions of this page');
    g.v.forEach(function(v,n){
      row((n===g.on?'● ':'○ ')+v.name,function(){lbVerSwitch(gid,n);},
        n===g.on?'On show':'Show this version',n===g.on);
    });
    menuHead(m,g.v[g.on].name);
    row('Rename this version',function(){lbVerRename(gid,g.on);});
    row('Delete this version',function(){lbVerDelete(gid,g.on);});
    row('Keep only this version',function(){lbVerKeep(gid,g.on);});
    floatAt(m,ev);
  }
  /* the rows the page's right-click menu adds (57k) */
  function lbVerMenuRows(m,row,k){
    var gs=lbVerOnPage(k);
    row(gs.length?'Add a version of this page':'Make a version of this page',
      function(){lbVerAdd(k);},
      'Another version of the words on this page, to change; the page '
      +'switches between them','versions');
    gs.forEach(function(gid){
      var g=pres.lbver[gid];
      row('Switch version ('+g.v.length+' of them)',function(){
        lbVerMenu(gid,{clientX:120,clientY:200});},null,'versions');
    });
  }
  /* each page's thumbnail says how many versions its words have */
  function lbFilmBadges(){
    if(!isLogbook()||!pres.lbver) {
      $$('#film-list .lb-verb').forEach(function(b){b.remove();});
      return;
    }
    $$('#film-list .film-row').forEach(function(row){
      var k=+row.dataset.idx,gs=lbVerOnPage(k),b=row.querySelector('.lb-verb');
      if(!gs.length){if(b) b.remove();return;}
      var g=pres.lbver[gs[0]];
      if(!b){
        b=document.createElement('button');b.type='button';b.className='lb-verb';
        b.addEventListener('click',function(e){
          e.stopPropagation();
          var gid=b.dataset.gid;
          if(gid) lbVerMenu(gid,e);
        });
        var lab=row.querySelector('.film-label')||row;
        lab.appendChild(b);
      }
      b.dataset.gid=gs[0];
      b.innerHTML=bic('versions')+' '+(g.on+1)+'/'+g.v.length;
      b.title=g.v[g.on].name+' of '+g.v.length+' versions: click to switch';
    });
  }
