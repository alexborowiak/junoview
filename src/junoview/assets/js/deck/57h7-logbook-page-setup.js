/* 57h7-logbook-page-setup.js: a section's own page set-up, and columns.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- A section's own page ----
     A logbook's paper and margins are the whole logbook's (pres.page,
     pres.lbm) unless a section says otherwise, as a Word section can:
     pres.lbsp = {<section id, '' for the first run>: {pg, m, cols, fp}}.
     pg is a page id (the paper, and which way up), m the margins
     {t, r, b, l} in mm, cols 2 or 3 columns of text, fp 1 when the
     section's first page wears the first-page header and footer (Word's
     Different First
     Page for a section after the first; the first section's is the
     header's and footer's own skipFirst, 57l). A page of a section with
     its own paper carries it as its s.page (lbEnsure), so everything that
     draws, prints or exports a page reads it there.
     Layout's Margins, Portrait, Landscape, Size and Columns act on the
     section the caret is in or on every page, as the button beside them
     says; that button is there only while there are sections. A section
     split in two keeps its set-up on both halves (lbSecSplit), as a Word
     section does. */
  var LB_SP_GAP=12.7;            /* mm between columns: Word's 1.27 cm */
  var LB_SP_COLS=[[1,'One'],[2,'Two'],[3,'Three']];
  /* the shape of a saved one, or null (normPres) */
  function lbSpNorm(v){
    if(!v||typeof v!=='object'||Array.isArray(v)) return null;
    var out={};
    Object.keys(v).forEach(function(id){
      var e=v[id],o={};
      if(!/^[A-Za-z0-9_-]{0,40}$/.test(id)||!e||typeof e!=='object'
         ||Array.isArray(e)) return;
      if(typeof e.pg==='string'&&/^[A-Za-z0-9.]{1,24}$/.test(e.pg)) o.pg=e.pg;
      var m=e.m;
      if(m&&typeof m==='object'&&['t','r','b','l'].every(function(k){
        return typeof m[k]==='number'&&isFinite(m[k])&&m[k]>=0&&m[k]<=500;}))
        o.m={t:m.t,r:m.r,b:m.b,l:m.l};
      if(e.cols===2||e.cols===3) o.cols=e.cols;
      if(e.fp===1||e.fp===true) o.fp=1;
      if(Object.keys(o).length) out[id]=o;
    });
    return Object.keys(out).length?out:null;
  }
  /* section `key`'s own set-up ({} when it has none) */
  function lbSpOf(key){
    var m=pres&&pres.lbsp;
    return (m&&typeof m==='object'&&m[key||''])||{};
  }
  /* set some of a section's own: a null or false takes that one away */
  function lbSpPut(key,e){
    key=key||'';
    var m=(pres.lbsp&&typeof pres.lbsp==='object')?pres.lbsp:{},
      was=m[key]||{},o={};
    Object.keys(was).forEach(function(k){o[k]=was[k];});
    Object.keys(e).forEach(function(k){
      if(e[k]==null||e[k]===false) delete o[k]; else o[k]=e[k];});
    if(Object.keys(o).length) m[key]=o; else delete m[key];
    if(Object.keys(m).length) pres.lbsp=m; else delete pres.lbsp;
  }
  /* a section's set-up under another id (lbSecShape, 57k) */
  function lbSpMove(from,to){
    var m=pres&&pres.lbsp,e=m&&m[from];
    if(!e) return;
    delete m[from];
    m[to]=e;
  }
  /* ...a copy of it on a section split off (lbSecSplit) */
  function lbSpCopy(from,to){
    var e=(pres.lbsp||{})[from];
    if(e) lbSpPut(to,JSON.parse(JSON.stringify(e)));
  }
  /* ...and in a file of its own (57v): section `key` of `src` as the one
     section of `d` */
  function lbSpTake(src,key,d){
    var e=(src.lbsp||{})[key];
    delete d.lbsp;
    if(e) d.lbsp={'':JSON.parse(JSON.stringify(e))};
  }
  /* the paper section `key`'s pages are on */
  function lbSpPage(key){
    return pageById(lbSpOf(key).pg||(pres&&pres.page));
  }
  /* A text size is a share of its page's height, so on a section's own
     paper it is scaled by this to keep its size in points: 11 pt stays
     11 pt on a landscape page or on A3, as it does in Word. */
  function lbSpFontK(key){
    var own=lbSpOf(key).pg;
    if(!own) return 1;
    return pageById(pres.page).mm[1]/pageById(own).mm[1];
  }
  /* ---- Columns ----
     A section in two or three columns is laid out as one column a column
     wide, each of its pages being `cols` pages of that layout (lbCtx), so
     page breaks, headings kept with the next, widows, notes and pictures
     the words go round are worked out as for any page. It is drawn by the
     browser's own multi-column layout, a column `pitch` tall and a row of
     columns a page (column-height, column-wrap), which puts each stretch
     of the one column where its page's column is. A browser without
     column-wrap draws the section as one column; the Word file has its
     columns either way. */
  var lbColsWrap=null;
  function lbColsCan(){
    if(lbColsWrap===null){
      try{
        lbColsWrap=!!(window.CSS&&CSS.supports&&CSS.supports('column-wrap','wrap')
          &&CSS.supports('column-height','10px'));
      }catch(e){lbColsWrap=false;}
    }
    return lbColsWrap;
  }
  /* the columns section `key` is drawn in (1 where they cannot be) */
  function lbSpCols(key){
    var n=lbSpOf(key).cols;
    return (n===2||n===3)&&lbColsCan()?n:1;
  }
  /* the running text's box drawn in its columns, or as one */
  function lbColsStyle(wrap,c,on){
    var st=wrap.style;
    if(!on){
      if(st.columnCount){
        st.columnCount='';st.columnGap='';st.columnFill='';st.rowGap='';
        st.removeProperty('column-height');st.removeProperty('column-wrap');
      }
      return;
    }
    st.columnCount=String(c.cols);
    st.columnGap=c.cg.toFixed(2)+'px';
    st.columnFill='auto';
    st.rowGap='0px';
    st.setProperty('column-height',c.pitch.toFixed(2)+'px');
    st.setProperty('column-wrap','wrap');
  }
  /* is page `idx` the first page of a section after the first that has a
     first page of its own? (lbHfFirst, 57l) */
  function lbSpFirstPage(idx){
    var s=(pres.slides||[])[idx],k=lbKey(s);
    if(!s||!k||!lbSpOf(k).fp) return false;
    return lbRunOf(k).at===idx;
  }
  /* ---- This section or the whole logbook ----
     Which the Layout buttons change. A logbook with no section of its own
     set-up starts on the whole logbook, one with some on this section,
     and a choice holds for the logbook it was made in. */
  var lbSpScopeOf=null,lbSpScopeIs='';
  function lbSpScope(){
    if(lbSecList().length<2) return 'all';
    if(lbSpScopeOf===pres&&lbSpScopeIs) return lbSpScopeIs;
    var m=pres.lbsp||{};
    return Object.keys(m).some(function(k){
      var e=m[k];return !!(e&&(e.pg||e.m||e.cols));})?'sec':'all';
  }
  function lbSpScopeToggle(){
    lbSpScopeOf=pres;
    lbSpScopeIs=lbSpScope()==='sec'?'all':'sec';
    lbSpSync();
    toast(lbSpScopeIs==='sec'
      ?'Margins, Orientation, Size and Columns now change this section only'
      :'Margins, Orientation, Size and Columns now change the whole logbook',6000);
  }
  function lbSpSame(a,b){
    return !!a&&!!b&&a.t===b.t&&a.r===b.r&&a.b===b.b&&a.l===b.l;
  }
  /* a section's own margins, or none when they are the logbook's */
  function lbSpSetM(key,m){
    lbSpPut(key,{m:lbSpSame(m,lbMargLb())?null:m});
  }
  /* a section's own paper, or none when it is the logbook's; its pages
     wear it (lbEnsure), or the logbook's again */
  function lbSpSetPg(key,id){
    var mine=id!==(pres.page||'');
    lbSpPut(key,{pg:mine?id:null});
    if(!mine) (pres.slides||[]).forEach(function(s){
      if(lbKey(s)===(key||'')) delete s.page;});
  }
  /* Columns: one, two or three, for the section the caret is in or for
     every section */
  function lbColsSet(n){
    if(!isLogbook()) return;
    lbFileBefore();
    var keys=lbSpScope()==='sec'?[lbLiveKey()]
      :lbSecList().map(function(r){return r.id;});
    keys.forEach(function(k){lbSpPut(k,{cols:n>1?n:null});});
    lbEnsure();
    markDirty();
    lbRelayoutAll();
    lbRerender();
    lbSpSync();
    var where=keys.length>1||lbSecList().length<2?'':' in this section';
    if(n>1&&!lbColsCan())
      toast(LB_SP_COLS[n-1][1]+' columns'+where+' in the Word file. This '
        +'browser draws them as one column',8000);
    else toast(n>1?LB_SP_COLS[n-1][1]+' columns'+where
      +'. A page break in them starts the next column':'One column'+where,6000);
  }
  /* Layout's buttons say what the page on screen has */
  function lbSpSync(){
    if(!isLogbook()) return;
    var b=$('#lb-spscope');
    if(b){
      var many=lbSecList().length>1,one=lbSpScope()==='sec';
      if(b.hidden===many){
        b.hidden=!many;
        if(typeof fitEditRibbon==='function') fitEditRibbon();
      }
      var t=b.querySelector('span'),w=one?'This section':'Whole logbook';
      if(t&&t.textContent!==w) t.textContent=w;
      b.setAttribute('aria-pressed',String(one));
      b.title=one
        ?'Margins, Orientation, Size and Columns change the section the caret is in. Click to change the whole logbook'
        :'Margins, Orientation, Size and Columns change the whole logbook. Click to change only the section the caret is in';
    }
    var ct=$('#lb-cols-t');
    if(ct){
      var n=lbSpOf(lbLiveKey()).cols||1,cw='Columns: '+LB_SP_COLS[n-1][1];
      if(ct.textContent!==cw) ct.textContent=cw;
    }
    /* Margins and Size, when the page on screen has others */
    var sig=pageOf().id+'|'+JSON.stringify(lbMarg());
    if(sig!==lbSpSyncWas){lbSpSyncWas=sig;lbMarginsSync();lbOrientSync();}
  }
  var lbSpSyncWas='';
  function lbSpBoot(){
    var b=$('#lb-spscope');
    if(b){
      b.addEventListener('mousedown',function(e){e.preventDefault();});
      b.addEventListener('click',lbSpScopeToggle);
    }
    var cb=$('#lb-cols'),cm=$('#lb-cols-menu');
    if(cb&&cm){
      LB_SP_COLS.forEach(function(e){
        var r=document.createElement('button');r.type='button';
        r.className='dc-mi lb-mi lb-tickmi';r.dataset.cols=String(e[0]);
        r.setAttribute('role','menuitemradio');
        r.textContent=e[1];
        r.addEventListener('mousedown',function(ev){ev.preventDefault();});
        r.addEventListener('click',function(){
          overlayHide(cm);cb.setAttribute('aria-expanded','false');
          lbColsSet(e[0]);});
        cm.appendChild(r);
      });
      cb.addEventListener('mousedown',function(e){e.preventDefault();});
      cb.addEventListener('click',function(e){
        e.stopPropagation();
        var open=cm.hidden;
        /* a tick beside the columns the page on screen has */
        if(open){
          var now=lbSpOf(lbLiveKey()).cols||1;
          $$('.dc-mi[data-cols]',cm).forEach(function(x){
            x.setAttribute('aria-checked',String(+x.dataset.cols===now));});
          overlayShow(cb,cm);cb.setAttribute('aria-expanded','true');
        } else {overlayHide(cm);cb.setAttribute('aria-expanded','false');}
      });
    }
  }
