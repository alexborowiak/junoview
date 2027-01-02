/* 20-notes-and-tables.js: the scratchpad, the style manager, lists, tables, and things only you can see.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- The scratchpad ----
     Loose notes, in folders, belonging to the presentation rather than to
     any one slide. It is a place to put a thought without deciding where it
     goes. Stored on pres.pad, so it travels with the file. */
  function padList(){
    if(!Array.isArray(pres.pad)) pres.pad=[];
    return pres.pad;
  }
  /* a box of the scratchpad or of the whole talk's notes. What is typed is
     kept as it is typed and is one undo step when the box is left, as a
     slide's own notes are: a step for each key would push fifty edits of
     the slides off the end of the stack */
  function padField(el,write){
    el.addEventListener('keydown',keysHeld);
    el.addEventListener('input',function(){write(el.value);markDirty(true);});
    el.addEventListener('blur',function(){
      if(typeof histPush==='function') histPush();});
  }
  function renderPad(){
    var host=$('#np-padlist'); if(!host) return;
    host.innerHTML='';
    var items=padList();
    if(!items.length){
      host.innerHTML='<div class="selpane-empty">Nothing here yet.</div>';
      return;
    }
    /* folders first, each with the notes filed under it, then the loose
       ones - the same shape the Layers pane uses for groups */
    var folders=items.filter(function(n){return n.t==='f';});
    function noteRow(n,i){
      var row=document.createElement('div');row.className='np-note';
      var head=document.createElement('div');head.className='np-nhead';
      var ttl=document.createElement('input');
      ttl.className='np-ntitle';ttl.type='text';
      ttl.value=n.title||'';ttl.placeholder='Title';
      ttl.setAttribute('aria-label','Title');
      padField(ttl,function(v){n.title=v;});
      head.appendChild(ttl);
      if(folders.length){
        var sel=document.createElement('select');
        sel.className='np-nfold';
        var o0=document.createElement('option');
        o0.value='';o0.textContent='No folder';sel.appendChild(o0);
        folders.forEach(function(f){
          var o=document.createElement('option');
          o.value=f.id;o.textContent=f.title||'folder';
          sel.appendChild(o);});
        sel.value=n.folder||'';
        sel.title='The folder this note is in';
        sel.addEventListener('change',function(){
          if(sel.value) n.folder=sel.value; else delete n.folder;
          markDirty();renderPad();});
        head.appendChild(sel);
      }
      var x=document.createElement('button');
      x.className='dbtn dc-icon np-nx';x.innerHTML=bic('exit');
      x.title='Delete this note';
      x.addEventListener('click',function(){
        var at=padList().indexOf(n);
        if(at>=0) padList().splice(at,1);
        markDirty();renderPad();});
      head.appendChild(x);
      row.appendChild(head);
      var body=document.createElement('textarea');
      body.className='np-nbody';body.value=n.body||'';
      body.setAttribute('aria-label','Note');
      padField(body,function(v){n.body=v;});
      row.appendChild(body);
      return row;
    }
    folders.forEach(function(f){
      var box=document.createElement('div');box.className='np-fold';
      var fh=document.createElement('div');fh.className='np-fhead';
      var ft=document.createElement('input');
      ft.className='np-ftitle';ft.type='text';
      ft.value=f.title||'';ft.placeholder='Folder name';
      ft.setAttribute('aria-label','Folder name');
      padField(ft,function(v){f.title=v;});
      fh.appendChild(ft);
      var fx=document.createElement('button');
      fx.className='dbtn dc-icon np-nx';fx.innerHTML=bic('exit');
      fx.title='Delete the folder and keep its notes';
      fx.addEventListener('click',function(){
        padList().forEach(function(n){
          if(n.folder===f.id) delete n.folder;});
        var at=padList().indexOf(f);
        if(at>=0) padList().splice(at,1);
        markDirty();renderPad();});
      fh.appendChild(fx);
      box.appendChild(fh);
      items.forEach(function(n,i){
        if(n.t==='f'||n.folder!==f.id) return;
        box.appendChild(noteRow(n,i));});
      host.appendChild(box);
    });
    items.forEach(function(n,i){
      if(n.t==='f'||n.folder) return;
      host.appendChild(noteRow(n,i));});
  }
  /* The rehearsals, under Timing. Per slide and per section, because a section is the
     unit you actually cut, and sectionRuns() already knows the grouping, so
     this reads the same clusters the strip and the overview map draw. */
  function renderReh(){
    var host=$('#np-rehlist'); if(!host) return;
    host.innerHTML='';
    var st=rehStats();
    if(!st.runs.length) return;
    var lab=document.createElement('div');
    lab.className='np-lab';lab.textContent='Rehearsals';
    host.appendChild(lab);
    /* (`cls` must not be one of the page's own, as .slide is) */
    function line(cls,label,secs,extra){
      var r=document.createElement('div');
      r.className='np-rehrow'+(cls?(' '+cls):'');
      var a=document.createElement('span');
      a.className='np-rehlab';a.textContent=label;
      var b=document.createElement('span');
      b.className='np-rehnum';b.textContent=fmtMins(secs/60);
      r.appendChild(a);r.appendChild(b);
      if(extra){
        var c=document.createElement('span');
        c.className='np-rehex';c.textContent=extra;
        r.appendChild(c);
      }
      host.appendChild(r);
      return r;
    }
    var head=document.createElement('div');
    head.className='np-rehhead';
    var tot=0;
    st.runs.forEach(function(r){tot+=r.total||0;});
    /* which show these are, and how many of the others there are */
    var shown=st.show&&typeof cutMap==='function'&&cutMap()[st.show];
    head.textContent=st.runs.length+' rehearsal'
      +(st.runs.length===1?'':'s')
      +(shown?(' of \u201c'+(shown.name||'this custom show')+'\u201d')
        :(st.other?' of the whole talk':''))+', '
      +fmtMins(tot/st.runs.length/60)+' on average'
      +(st.runs.length>=REH_KEEP
        ?(' (the last '+REH_KEEP+' are kept)'):'');
    host.appendChild(head);
    /* whole talk against the slot, which is the number you act on */
    if(pres.talkMins){
      var avg=tot/st.runs.length, want=pres.talkMins*60;
      line(avg>want?'over':'', 'against your '+pres.talkMins+'-minute slot',
        Math.abs(avg-want),
        avg>want?'over':'to spare');
    }
    sectionRuns().forEach(function(run){
      var secTot=0,secN=0;
      for(var k=0;k<run.n;k++){
        var sl=pres.slides[run.at+k];
        var a=sl&&sl.sid&&st.by[sl.sid];
        if(a){secTot+=a.mean;secN++;}
      }
      if(run.id||sectionRuns().length>1)
        line('sec',run.id?(run.name||'Section')
          :(typeof partTalkHeads==='function'&&partTalkHeads()?partOwnBase():'(no section)'),secTot,
          secN?(secN+' timed'):'none timed');
      for(var j=0;j<run.n;j++){
        (function(i){
          var sl=pres.slides[i];
          var a=sl&&sl.sid&&st.by[sl.sid];
          var g=slideGoal(sl);
          var row=line('of-slide',(i+1)+'. '+(filmText(sl)||'—'),
            a?a.mean:0,
            !a?'not timed'
              :g?((a.mean>g*60?'over ':'under ')+'target '+fmtMins(g))
              :(a.n+' run'+(a.n===1?'':'s')));
          if(a&&g&&a.mean>g*60) row.classList.add('over');
          row.addEventListener('click',function(){
            cur=i;selAnnot=null;selSet=[];refresh();});
        })(run.at+j);
      }
    });
    var clr=document.createElement('button');
    clr.className='dbtn np-padb';
    clr.innerHTML=bic('exit')+' Forget these rehearsals';
    clr.addEventListener('click',function(){
      askYes({title:'Forget '+st.runs.length+' rehearsal'
          +(st.runs.length===1?'':'s')+'?',
        what:'Deletes the timings of every run. Slides and notes stay.',
        ok:'Forget rehearsals',cancel:'Keep rehearsals',danger:true},function(y){
        if(y!==true) return;
        try{lsSet(rehKey(),'[]');}catch(e){}
        renderReh();renderNotesPane();
      });
    });
    host.appendChild(clr);
  }
  function renderNotesPane(){
    var pane=$('#notespane');
    if(!pane||pane.hidden) return;
    /* this slide's narration, to hear or delete */
    if(typeof narrPaneSync==='function') narrPaneSync();
    var sl=pres.slides[cur];
    var ta=$('#np-notes'),gi=$('#np-goal'),ti=$('#np-total'),
        tot=$('#np-tot');
    if(ta&&document.activeElement!==ta) ta.value=(sl&&sl.notes)||'';
    /* the target is stored in minutes and typed in two boxes, so 2:20 is
       sayable */
    var gs=$('#np-goalsec'),g0=slideGoal(sl)||0;
    if(gi&&document.activeElement!==gi)
      gi.value=g0?Math.floor(g0):'';
    if(gs&&document.activeElement!==gs)
      gs.value=g0?Math.round((g0-Math.floor(g0))*60):'';
    var gc=$('#np-goalclear'); if(gc) gc.hidden=!g0;
    if(ti&&document.activeElement!==ti)
      ti.value=pres.talkMins||'';
    var dn=$('#np-decknotes');
    if(dn&&document.activeElement!==dn) dn.value=pres.notes||'';
    /* what you actually take here, beside the target you set */
    var rh=$('#np-reh');
    if(rh){
      var st=rehFor(sl);
      if(!st) rh.textContent='';
      else {
        var g=slideGoal(sl);
        rh.textContent='You average '+fmtMins(st.mean/60)+' here over '
          +st.n+' rehearsal'+(st.n===1?'':'s')
          +(g?(st.mean>g*60
              ?(', '+fmtMins(st.mean/60-g)+' over target')
              :(', inside your target')):'');
        rh.classList.toggle('over',!!g&&st.mean>g*60);
      }
    }
    renderPad();
    if(tot){
      var g=goalTotal(),want=pres.talkMins||0;
      if(!g&&!want) tot.textContent='';
      else {
        var n=(pres.slides||[]).filter(function(x){
          return slideGoal(x);}).length;
        var txt=n+' slide'+(n===1?'':'s')+' timed, '
          +fmtMins(g)+' total';
        if(want){
          var d=g-want;
          txt+=d>0.008?(', which is '+fmtMins(d)+' OVER your '
              +want+' minutes')
            :d<-0.008?(', leaving '+fmtMins(-d)+' of your '
              +want+' minutes')
            :', exactly your slot';
        }
        tot.textContent=txt;
        tot.classList.toggle('over',!!want&&g-want>0.008);
      }
    }
  }
  /* the pane opened by hand is ready to type in: without the caret, words
     typed next are the slide's shortcuts */
  function notesCaret(){
    var t=$('#np-notes');
    if(t&&t.offsetWidth) try{t.focus({preventScroll:true});}catch(e){}
  }
  (function(){
    var btn=$('#notes-btn'),pane=$('#notespane');
    if(!btn||!pane) return;
    function set(open){
      if(open){paneShow('notespane');renderNotesPane();notesCaret();}
      else paneHide('notespane');
    }
    btn.addEventListener('click',function(e){
      e.stopPropagation();set(pane.hidden);});
    var big=$('#np-big');
    if(big) big.addEventListener('click',function(){openNotesEditor(cur);});
    var ta=$('#np-notes');
    if(ta){
      ta.addEventListener('keydown',keysHeld);
      /* Escape gives the keys back to the slide */
      ta.addEventListener('keydown',function(e){
        if(e.key==='Escape'&&!e.isComposing) ta.blur();});
      /* The words at once, the bookkeeping at most every 300 ms. A whole
         markDirty per keystroke (the readout, the Objects and numbers
         panes, the thumbnail, the draft and autosave timers) competes with
         typing on a slow laptop. The note is in the model the moment it is
         typed; the quiet markDirty that counts it runs once per 300 ms of
         typing (a timer, not a debounce, so a long note still arms the
         autosave as it is typed), and anything that saves, re-renders or
         leaves the page settles it first (quietSettle, from
         flushTextEdits), as the blur does. */
      var notesT=null,notesPres=null;
      var notesDirty=function(){
        clearTimeout(notesT);notesT=null;quietPaid(notesDirty);
        /* a deck changed under the typing is not the deck it went into */
        if(pres===notesPres) markDirty(true);
      };
      ta.addEventListener('input',function(){
        var sl=pres.slides[cur]; if(!sl) return;
        var v=ta.value;
        if(v.trim()) sl.notes=v; else delete sl.notes;
        /* quiet, and one undo entry on blur, as in the notes editor's copy
           of this handler */
        if(!notesT){
          notesPres=pres;quietOwe(notesDirty);
          notesT=setTimeout(notesDirty,300);
        }
        presenterPush();
      });
      ta.addEventListener('blur',function(){
        if(notesT) notesDirty();
        if(typeof histPush==='function') histPush();});
    }
    /* the target is two boxes, minutes and seconds, and both write the one
       stored number, which is still minutes, so existing decks read back
       unchanged */
    function goalWrite(){
      var sl=pres.slides[cur]; if(!sl) return;
      var gi2=$('#np-goal'),gs2=$('#np-goalsec');
      var m=parseFloat(gi2&&gi2.value)||0;
      var sec=parseFloat(gs2&&gs2.value)||0;
      var v=Math.round((m+sec/60)*1000)/1000;
      if(v>0) sl.goal=v; else delete sl.goal;
      markDirty(true);presenterPush();
    }
    var gs=$('#np-goalsec');
    if(gs){
      gs.addEventListener('keydown',keysHeld);
      gs.addEventListener('input',goalWrite);
      gs.addEventListener('blur',function(){
        if(typeof histPush==='function') histPush();
        renderNotesPane();});
    }
    var gi=$('#np-goal');
    if(gi){
      gi.addEventListener('keydown',keysHeld);
      /* Quiet, and one undo entry on blur, the rule #np-notes above
         follows. Typing "10.5" here would push four whole-deck snapshots
         and the history keeps twenty, so setting times on a few slides
         would evict real work from the undo stack. The pane is not redrawn
         on every keystroke either: that would rewrite the two boxes under
         the caret. */
      gi.addEventListener('input',goalWrite);
      gi.addEventListener('blur',function(){
        if(typeof histPush==='function') histPush();
        renderNotesPane();});
    }
    var gc=$('#np-goalclear');
    if(gc) gc.addEventListener('click',function(){
      var sl=pres.slides[cur]; if(!sl) return;
      delete sl.goal;markDirty();renderNotesPane();presenterPush();
    });
    var ti=$('#np-total');
    if(ti){
      ti.addEventListener('keydown',keysHeld);
      /* ...and the whole-talk total beside it, which has the same
         handler and the same defect. Neither branch caught this one. */
      ti.addEventListener('blur',function(){
        if(typeof histPush==='function') histPush();});
      ti.addEventListener('input',function(){
        var v=parseFloat(ti.value);
        if(v>0) pres.talkMins=v; else delete pres.talkMins;
        markDirty(true);renderNotesPane();presenterPush();
      });
    }
    /* three kinds of note, one pane: this slide, the whole talk, and a
       scratchpad that belongs to neither */
    $$('#np-tabs .np-tab').forEach(function(t){
      t.addEventListener('click',function(){
        $$('#np-tabs .np-tab').forEach(function(o){
          o.setAttribute('aria-selected',o===t?'true':'false');});
        var which=t.dataset.np;
        var b1=$('#notespane-body'),b2=$('#notespane-deck'),
            b3=$('#notespane-pad');
        if(b1) b1.hidden=(which!=='slide');
        if(b2) b2.hidden=(which!=='deck');
        if(b3) b3.hidden=(which!=='pad');
        var b5=$('#notespane-time');
        if(b5) b5.hidden=(which!=='time');
        if(which==='pad') renderPad();
        if(which==='time') renderReh();
      });
    });
    var dn=$('#np-decknotes');
    if(dn) padField(dn,function(v){
      if(v.trim()) pres.notes=v; else delete pres.notes;});
    var an=$('#np-addnote');
    if(an) an.addEventListener('click',function(){
      padList().push({t:'n',id:'n'+padList().length+'-'+Math.floor(
        performance.now()),title:'',body:''});
      markDirty();renderPad();
    });
    var af=$('#np-addfold');
    if(af) af.addEventListener('click',function(){
      padList().push({t:'f',id:'f'+padList().length+'-'+Math.floor(
        performance.now()),title:'New folder'});
      markDirty();renderPad();
    });
    window.SemDeckNotes=function(){set(true);};
  })();
  /* ---- The style manager ----
     The deck's type, editable without selecting anything. Re-stamping is
     explicit rather than automatic: applyStyleTo writes a style's
     properties onto an item, so changing the registry moves nothing until
     something walks the deck and says so. */
  /* `scope` is an array of slide indexes, or null/omitted for the whole
     deck, so the Apply dialog can restyle a chosen run of slides.
     `keep` is a Map from a box to what it said for itself over its style
     (styleOwnFields, read before the registry changed): such a box is
     re-stamped from the new definition and then given its own fields back,
     so a colour theme does not discard a colour chosen for one heading. */
  function restyleAll(ids,scope,keep){
    var n=0;
    /* Restyling a parent restyles its family. applyStyleTo bakes, so a box
       wearing a variation of Heading 1 carries Heading 1's old size until
       something re-stamps it. Matching a.style exactly would move plain
       headings and leave every variation of them at the old numbers, though
       styleDef already resolves them to the new ones. */
    var want=null;
    if(ids){
      want={};
      ids.forEach(function(id){
        want[id]=1;
        if(typeof variantsOf==='function')
          variantsOf(id).forEach(function(v){want[v]=1;});
      });
    }
    (pres.slides||[]).forEach(function(sl,si){
      if(scope&&scope.indexOf(si)<0) return;
      (sl.annots||[]).forEach(function(a){
        if(a&&a.k==='text'&&a.style&&(!want||want[a.style])){
          if(keep&&keep.has(a)) restampStyle(a,keep.get(a));
          else applyStyleTo(a,a.style);
          n++;
        }
      });
    });
    markDirty();refresh();
    /* the Text tab's tiles are specimens of these styles and must be
       rebuilt when a style changes, or a Heading 1 made red, serif and
       italic stays white bold sans on its tile with the old point size in
       the tooltip */
    if(typeof txStripSync==='function') txStripSync(true);
    return n;
  }
  /* a change to the definitions of `ids` (null: all of them), made by
     `edit`: the boxes follow it and keep what was set by hand. restyleAll is
     for the verbs that say "make them all look like this" */
  function styleEdit(ids,edit){
    var held=styleHold(ids);
    edit();
    var r=held.apply();
    styleSettle();
    return r;
  }
  function styleSettle(){
    markDirty();refresh();
    if(typeof txStripSync==='function') txStripSync(true);
  }
  /* every style one step up or down, in proportion - the whole deck's
     type at once, which is the thing you actually want when a room turns
     out to be bigger than you expected */
  function scaleStyles(k){
    var held=styleHold(null);
    styleOrder().forEach(function(id){
      /* A variation has no size of its own. Writing one here would give it
         an own size on the first press of Bigger, after which it would never
         follow its parent, and the press would also scale it twice, once
         through the parent it inherits from and once through the copy. Its
         parent is in this same loop and moving it moves the family. */
      if(typeof parentOf==='function'&&parentOf(id)) return;
      var d=styleDef(id);
      var over=deckStyles()[id]||{};
      over.label=d.label;
      over.size=sizeClamp(Math.round(d.size*k*100)/100);
      STYLE_FIELDS.forEach(function(pr){
        if(d[pr]!==undefined) over[pr]=d[pr];});
      deckStyles()[id]=over;
    });
    var r=held.apply();
    /* a size set by hand moves too: this is the whole deck's type */
    r.kept.forEach(function(x){
      if(x.part==='size'&&x.a.size)
        x.a.size=sizeClamp(Math.round(x.a.size*k*100)/100);
    });
    styleSettle();
    var n=r.n;
    toast(n?'Text is '+(k>1?'bigger':'smaller')+' in '+n+' box'
      +(n===1?'':'es'):'Text styles are '+(k>1?'bigger':'smaller'));
  }
  /* the open window redraws its list when something outside build() changes
     the styles: the whole-deck scale and Re-apply sit inside it, so a click
     on Bigger must show the new sizes */
  var styleMgrSync=null;
  (function(){
    var btn=$('#dsg-styles'),menu=$('#dsg-style-menu');
    if(!btn||!menu) return;
    styleMgrSync=function(){if(!menu.hidden) build();};
    var openEdit='';   /* which row's arrow is open; one at a time */
    /* the expander behind one style's arrow. Everything here writes an
       override into pres.styles (or, for a rename, into the custom type
       itself) and then re-stamps the boxes wearing it — the registry
       never moves anything on its own, which is the contract
       applyStyleTo's comment sets out. */
    function styleEditor(id,d,build){
      var box=document.createElement('div');box.className='stm-edit';
      var custom=BUILTIN_STYLE_IDS.indexOf(id)<0;
      function over(){
        var o=deckStyles()[id]||{};
        /* carry the whole resolved definition, not just the one field being
           changed: styleDef merges the override over the base, so a partial
           override plus a later base change reads as a style that
           half-followed.
           Except for a variation, where half-following is the point:
           materialising the resolved definition would freeze the parent's
           size, weight and colour into the child the first time any toggle
           was touched, and it would stop following its parent. A variation
           writes only what it actually says. */
        var varying=(typeof parentOf==='function')&&!!parentOf(id);
        o.label=d.label;
        if(!varying) o.size=d.size;
        STYLE_FIELDS.forEach(function(k){
          if(varying) return;
          if(d[k]!==undefined) o[k]=d[k]; else delete o[k];});
        deckStyles()[id]=o;
        return o;
      }
      function toggle(label,key,title){
        var b=document.createElement('button');
        b.className='dbtn stm-tg';b.textContent=label;
        /* "counts as a heading" is answered by isHeadingStyle, which knows
           the four built-in headings; d.head is unset for them, so the
           toggle would read off on Heading 1 */
        var onNow=(key==='head'&&typeof isHeadingStyle==='function')
          ?isHeadingStyle(id):!!d[key];
        b.setAttribute('aria-pressed',onNow.toString());
        b.title=title;
        if(key==='head'&&onNow&&HEADING_STYLES.indexOf(id)>=0){
          b.disabled=true;b.title='Always a heading';
        }
        b.addEventListener('click',function(e){
          e.stopPropagation();
          /* Off is a value. Deleting the override would leave the base's
             own bold or italic in force, so B and I could never be turned
             off on Title, the headings or Caption. styleDef lays the
             override over the base, and applyStyleTo reads 0 as "not
             bold". */
          styleEdit([id],function(){
            var o=over();
            if(d[key]) o[key]=0; else o[key]=1;
          });
          build();
        });
        return b;
      }
      var row=document.createElement('div');row.className='stm-erow';
      row.appendChild(toggle('B','b','Bold in the whole file'));
      row.appendChild(toggle('I','i','Italic in the whole file'));
      /* "counts as a heading" stopped being a fixed list of four the
         moment types could be invented: only you know whether your
         "Section label" is one */
      row.appendChild(toggle('¶ Heading','head',
        'List these in the outline'));
      box.appendChild(row);
      /* ---- The rest of what a style is ----
         The typeface, the colour of the words, the colour behind them and
         the colour of the edge. Each writes the same override record the
         toggles do and re-stamps every box wearing it. */
      var crow=document.createElement('div');crow.className='stm-erow';
      var fsel=document.createElement('select');
      fsel.className='stm-font';
      fsel.title='The font of every box with this style';
      [['','Default face'],['sans','Sans'],['serif','Serif'],
       ['mono','Mono'],['system','System'],['hand','Handwritten']]
        .forEach(function(pr){
          var o=document.createElement('option');
          o.value=pr[0];o.textContent=pr[1];
          if((d.font||'')===pr[0]) o.selected=true;
          fsel.appendChild(o);
        });
      fsel.addEventListener('click',function(e){e.stopPropagation();});
      fsel.addEventListener('change',function(){
        styleEdit([id],function(){
          var o=over();
          if(fsel.value) o.font=fsel.value; else delete o.font;
        });
        build();
      });
      crow.appendChild(fsel);
      /* a colour, and a way to say NONE -- which is a different
         answer from not having said anything */
      function colCtl(key,label,fallback,none){
        var wrap=document.createElement('span');
        wrap.className='stm-col';
        var lb=document.createElement('span');
        lb.className='stm-collab';lb.textContent=label;
        wrap.appendChild(lb);
        var ci=document.createElement('input');
        ci.type='color';ci.className='stm-colin';
        var v=d[key];
        /* a deck colour shows as what it resolves to, not the fallback */
        var rv=tokVal(v);
        ci.value=(v&&v!=='none'&&/^#[0-9a-f]{6}$/i.test(rv))?rv:fallback;
        ci.title=label;
        ci.addEventListener('click',function(e){e.stopPropagation();});
        ci.addEventListener('change',function(){
          styleEdit([id],function(){over()[key]=ci.value;});
          build();
        });
        wrap.appendChild(ci);
        if(none){
          var nb=document.createElement('button');
          nb.className='dbtn stm-tg';nb.textContent=none;
          nb.title='No '+label.toLowerCase();
          nb.setAttribute('aria-pressed',(v==='none').toString());
          nb.addEventListener('click',function(e){
            e.stopPropagation();
            styleEdit([id],function(){
              var o=over();
              if(v==='none') delete o[key]; else o[key]='none';
            });
            build();
          });
          wrap.appendChild(nb);
        }
        return wrap;
      }
      /* the format bar's words (Text, Fill, Border), not a second
         vocabulary */
      crow.appendChild(colCtl('color','Text','#e6eef5',''));
      crow.appendChild(colCtl('bg','Fill','#16273a','None'));
      crow.appendChild(colCtl('bdc','Border','#8aa0b0','None'));
      box.appendChild(crow);
      var ren=document.createElement('input');
      ren.className='stm-ren';ren.type='text';ren.value=d.label;
      ren.placeholder='name for this style';
      ren.title='The name of this style';
      ren.addEventListener('keydown',function(e){
        keysHeld(e);
        if(e.key==='Enter'||fileKey(e)) ren.blur();
      });
      /* committed on blur, not per keystroke: a rename that fired on every
         letter would push a dozen undo steps and rebuild the menu under the
         caret */
      ren.addEventListener('blur',function(){
        var v=ren.value.trim(); if(!v||v===d.label) return;
        if(custom) customTypes().forEach(function(t){
          if(t&&t.id===id) t.label=v;});
        var o=over();o.label=v;
        syncCustomTypes();markDirty();build();
      });
      box.appendChild(ren);
      var act=document.createElement('button');
      act.className='dbtn vw-opt stm-del';
      if(custom){
        act.innerHTML=bic('exit')+' Delete this style';
        act.title='The boxes keep their look';
        act.addEventListener('click',function(e){
          e.stopPropagation();
          var n=deleteCustomType(id);
          openEdit='';markDirty();build();
          toast('“'+d.label+'” removed'
            +(n?'. '+n+' box'+(n===1?' keeps':'es keep')+' the look':''));
        });
      } else {
        act.innerHTML=bic('reset')+' Back to the built-in "'
          +esc(STYLE_DEFAULTS[id].label)+'"';
        act.title='Undo your changes to this style';
        act.disabled=!(pres.styles&&pres.styles[id]);
        act.addEventListener('click',function(e){
          e.stopPropagation();
          styleEdit([id],function(){
            if(pres.styles) delete pres.styles[id];});
          build();
        });
      }
      box.appendChild(act);
      return box;
    }
    function build(){
      /* into the list, not the menu: the whole-deck buttons below it are
         real controls in the markup and survive every rebuild */
      var list=$('#dsg-style-list')||menu;
      list.innerHTML='';
      /* First, above the individual styles: picking a whole look is done
         once at the start, and tuning one style afterwards. */
      var sets=document.createElement('button');
      sets.className='dbtn vw-opt';
      sets.innerHTML=bic('styles')+'<span>Style sets</span>';
      sets.title='Ready-made looks, and looks you saved';
      sets.addEventListener('click',function(e){
        e.stopPropagation();overlayHide(menu);
        if(typeof window.SemDeckStyleSets==='function')
          window.SemDeckStyleSets();
      });
      list.appendChild(sets);
      /* This is an editor for styles the presentation actually wears, not
         a catalogue of every possible heading. The full Style system still
         lets a reader inspect text and non-text objects together. */
      var worn={};
      (pres.slides||[]).forEach(function(sl){
        (sl.annots||[]).forEach(function(a){
          if(a&&a.k==='text'&&a.style) worn[a.style]=1;});});
      var ids=styleOrder().filter(function(id){return worn[id]||id===openEdit;});
      /* a list of what is in use: no heading over nothing */
      if(ids.length) menuHead(list,'in this file');
      /* Smaller, Bigger and Re-apply act on boxes wearing a style, so they
         are there once a box does */
      ['#dsg-scale-down','#dsg-scale-up','#dsg-restyle'].forEach(function(s){
        var b=$(s); if(b) b.disabled=!ids.length;});
      var all=$('#dsg-all-text');
      if(all) all.hidden=!ids.length;
      ids.forEach(function(id){
        var d=styleDef(id);
        var row=document.createElement('div');row.className='stm-row';
        var spec=document.createElement('span');
        spec.className='stm-spec';spec.textContent=d.label;
        spec.style.fontWeight=d.b?'700':'400';
        if(d.i) spec.style.fontStyle='italic';
        spec.style.fontSize=Math.max(11,Math.min(22,d.size*3.1))+'px';
        if(d.color) spec.style.color=tokVal(d.color);
        if(d.font) spec.style.fontFamily=fontCss(d.font);
        specimenGround(spec,d);
        row.appendChild(spec);
        var sz=document.createElement('span');sz.className='stm-sz';
        sz.textContent=Math.round(sizePt(d.size))+' pt';
        row.appendChild(sz);
        [['\u2212',1/1.12],['+',1.12]].forEach(function(pr){
          var b=document.createElement('button');
          b.className='dbtn stm-b';b.textContent=pr[0];
          b.title='Make '+d.label+(pr[1]>1?' bigger':' smaller')+' everywhere';
          b.addEventListener('click',function(e){
            e.stopPropagation();
            var held=styleHold([id]);
            var over=deckStyles()[id]||{};
            over.label=d.label;   /* the name you gave it stays */
            over.size=sizeClamp(Math.round(d.size*pr[1]*100)/100);
            /* a variation writes only what it says. Copying the resolved
               weight, face and colour into it would freeze its parent's
               look into the child. A root style keeps the full copy, for
               the reason over() in the editor gives. */
            var varying=(typeof parentOf==='function')&&!!parentOf(id);
            if(!varying) STYLE_FIELDS.forEach(function(k2){
              if(d[k2]!==undefined) over[k2]=d[k2];});
            deckStyles()[id]=over;
            held.apply();styleSettle();
            build();
          });
          row.appendChild(b);
        });
        /* An inline expander rather than a second floating menu: floatMenu
           positions fixed and clamps without scrolling, so a menu hanging
           off a menu would need its own dismissal and clamping, and
           somewhere to go when the first is at the bottom of the screen. */
        var arw=document.createElement('button');
        arw.className='dbtn stm-b stm-arrow';
        arw.innerHTML=(openEdit===id)?'&#9662;':'&#9656;';
        arw.title='Change how “'+d.label+'” looks';
        arw.addEventListener('click',function(e){
          e.stopPropagation();
          openEdit=(openEdit===id)?'':id;
          build();
        });
        row.appendChild(arw);
        list.appendChild(row);
        if(openEdit===id) list.appendChild(styleEditor(id,d,build));
      });
      /* "people could create their own types" \u2014 the seven built-ins are a
         scale, not a vocabulary, and a deck that needs a Quote had
         nowhere to put one */
      var add=document.createElement('button');
      add.className='dbtn vw-opt';
      add.innerHTML=bic('plus')+'<span>New style</span>';
      add.title='Make a style of your own';
      add.addEventListener('click',function(e){
        e.stopPropagation();
        var t=addCustomType('My style','body');
        openEdit=t.id;
        markDirty();build();
      });
      list.appendChild(add);
      /* (only with a changed style to reset) */
      if(!Object.keys(pres.styles||{}).length) return;
      var rst=document.createElement('button');
      rst.className='dbtn vw-opt';
      rst.innerHTML=bic('reset')+'<span>Reset sizes</span>';
      /* it clears the overrides, and it must never touch pres.types:
         "back to the built-in sizes" is not "throw away the types I
         invented" */
      rst.title='Put every style back to its first size';
      rst.addEventListener('click',function(e){
        e.stopPropagation();
        styleEdit(null,function(){delete pres.styles;});
        build();
        toast('Styles reset');
      });
      list.appendChild(rst);
    }
    /* not wireFloatDropdown: this menu rebuilds itself on every open
       (build()), so the static options list the helper wants never fits */
    btn.addEventListener('click',function(e){
      e.stopPropagation();
      if(!menu.hidden){overlayHide(menu);return;}
      build();
      overlayShow(btn,menu);floatMenu(btn,menu);
    });
  })();
  (function(){
    var d=$('#dsg-scale-down');
    if(d) d.addEventListener('click',function(e){
      e.stopPropagation();scaleStyles(1/1.12);
      if(styleMgrSync) styleMgrSync();});
    var u=$('#dsg-scale-up');
    if(u) u.addEventListener('click',function(e){
      e.stopPropagation();scaleStyles(1.12);
      if(styleMgrSync) styleMgrSync();});
    var r=$('#dsg-restyle');
    if(r) r.addEventListener('click',function(e){
      e.stopPropagation();
      var n=restyleAll(null);
      toast(n?('Re-applied the styles to '+n+' box'+(n===1?'':'es'))
        :'No box uses a text style yet');
      if(styleMgrSync) styleMgrSync();
    });
  })();
  /* ---- Lists ----
     A text box is a list when a.list says so: 'bullet' or 'number'. The
     items live in a.html as plain <li>…</li> (no wrapper), so switching
     bullets to numbering is a one-word model change that rewrites no
     content, and a.text keeps the flat plain-text projection everything
     else reads (pptx, export, search, the Layers pane). There is one
     content field, converted on the way in and on the way out. Two states
     that each remembered the other's content would lose what was typed as
     a list when bullets were turned off.
     a.list, with a.lcol / a.lsz / a.lstart, is now only how an older deck
     says its whole box is a list. The paragraphs carry their own markers
     (see the paragraph section below) and parasFrom reads a.list into
     them; the box-wide fields go the first time the box is edited. */
  /* ---- Kinds of list ----
     `a.list` holds the style name, the rendered element carries it as a
     class, and the content is only the items, so each kind is one entry and
     one CSS rule, and switching between them rewrites nothing. The marker
     in the third column is what the picker draws and what `::marker` shows,
     so the gallery cannot disagree with the page. */
  var LIST_KINDS=[
    ['bullet','Dot','\u2022',0],
    ['circle','Ring','\u25e6',0],
    ['square','Square','\u25aa',0],
    ['dash','Dash','\u2013',0],
    ['arrow','Arrow','\u25b8',0],
    ['check','Tick','\u2713',0],
    ['number','1. 2. 3.','1.',1],
    ['paren','1) 2) 3)','1)',1],
    ['alpha','a. b. c.','a.',1],
    ['alpha-upper','A. B. C.','A.',1],
    ['roman','i. ii. iii.','i.',1],
    ['roman-upper','I. II. III.','I.',1]
  ];
  function listKind(id){
    var hit=null;
    LIST_KINDS.forEach(function(k){if(!hit&&k[0]===id) hit=k;});
    return hit;
  }
  function listIsOrdered(id){
    var k=listKind(id);
    return !!(k&&k[3]);
  }
  /* the nth marker a kind draws, for the gallery's preview */
  function listMarker(id,n){
    var k=listKind(id); if(!k) return '\u2022';
    if(!k[3]) return k[2];
    var tail=(id==='paren')?')':'.';
    if(id==='alpha') return 'abc'.charAt(n-1)+tail;
    if(id==='alpha-upper') return 'ABC'.charAt(n-1)+tail;
    if(id==='roman') return ['i','ii','iii'][n-1]+tail;
    if(id==='roman-upper') return ['I','II','III'][n-1]+tail;
    return n+tail;
  }
  function listOf(a){
    /* an older deck stored a.list as the boolean 1 */
    var v=a&&a.list?(a.list===true||a.list===1?'bullet':a.list):0;
    /* a kind this build does not know falls back to its family's
       default rather than to no list at all */
    if(v&&!listKind(v)) v=(v==='number')?'number':'bullet';
    return v;
  }
  /* strip markup for the plain projection (one inert template, reused:
     a commit asks this of every paragraph of the box) */
  var plainTpl=null;
  function plainOf(html){
    var t=plainTpl||(plainTpl=document.createElement('template'));
    t.innerHTML=String(html||'');
    var v=t.content.textContent||'';
    t.innerHTML='';
    return v;
  }
  /* ---- The paragraph ----
     A text box is an ordered run of paragraphs, as in PowerPoint. Each
     paragraph has its own level (0-8) and, optionally, its own marker: the
     kind, the number a numbered run starts at, and the marker's colour and
     size. They are stored flat in a.html as sibling <p>s:
       <p data-lvl="1" data-list="number" data-start="5" data-lc="@warm"
          data-ls="1.5">words</p>
     There is no ul/ol/li nesting. A line break inside a paragraph
     (Shift+Enter) is a "\n" or a <br> inside its <p>. a.text is the plain
     projection, one line per paragraph, and a box with no levels, markers
     or formatting is stored as a.text alone.

     parasFrom/parasParse read every shape a box has been stored in: a.text
     lines, the older box-wide a.list (items, nested levels, colour, size
     and start copied onto each paragraph), ul/ol sections with data-list,
     and the <div> and <br> lines of the block editor. A box is written
     back in the canonical form only when it is edited (parasStore), and
     the box-wide fields are dropped then, for every page of the box.

     parasDraw makes the same <p class="an-p">s for the editor, the show,
     the strip's thumbnails, the presenter, the scrolling page, the print
     root and the build pieces. paraDecorate works out what each one shows
     (parasMarks: the marker, its number, and where the words start), so
     every surface and the .pptx export agree. The marker is the
     paragraph's own ::marker (display:list-item) placed by a margin, so
     each column of a two-column box can have its own gutter. */
  var PARA_LVL_MAX=8;
  /* A dot, a ring and a square take turns down the levels, as 1. a. i.
     do, so a sub-point never looks like its parent; any other marker you
     picked stays at every level. The stored kind is the one the
     paragraph would wear at the first level (paraBaseKind). */
  var PARA_RINGS=[['bullet','circle','square'],['number','alpha','roman']];
  function paraRing(k){
    for(var i=0;i<PARA_RINGS.length;i++)
      if(PARA_RINGS[i].indexOf(k)>=0) return PARA_RINGS[i];
    return null;
  }
  function paraDrawKind(k,l){
    var r=paraRing(k);
    return r?r[(r.indexOf(k)+(l||0))%r.length]:k;
  }
  function paraBaseKind(drawn,l){
    var r=paraRing(drawn); if(!r) return drawn;
    var n=r.length;
    return r[(((r.indexOf(drawn)-(l||0))%n)+n)%n];
  }
  /* What a point says of its own look beside its marker's kind, colour and
     size, a data-* attribute each (Format panel > Dot points):
       lm  its marker, a symbol or a few letters, in place of the kind's
       lf  the words round a number, "Step #:" (# is the number)
       li  how far in its marker ends, and lg how far past that its words
           start, in em of the box's type
       lt  the space above it, in em of the box's type
       wz  the size of its words, a multiple of the box's; wc their colour
     They are kept only beside data-list, so what does not know them still
     draws the kind. */
  var PARA_LOOK=[['lm',paraLm],['lf',paraLf],
    ['li',function(v){return paraEm(v,0,24);}],
    ['lg',function(v){return paraEm(v,0,12);}],
    ['lt',function(v){return paraEm(v,0,12);}],
    ['wz',function(v){v=paraEm(v,0.3,3);return v===1?null:v;}],
    ['wc',function(v){return PARA_LC.test(v||'')?v:'';}]];
  /* the space between a marker and its words when neither li nor lg says */
  var PARA_GAP=0.25;
  /* (no quote, backslash, space or angle bracket: it is written into an
     attribute and into a CSS string) */
  function paraLm(v){
    return Array.from(String(v==null?'':v)
      .replace(/</g,'\u2039').replace(/>/g,'\u203a')
      .replace(/[\u0000-\u0020\u007f-\u00a0\u2028\u2029"\\&]/g,''))
      .slice(0,12).join('');
  }
  function paraLf(v){
    v=String(v==null?'':v).replace(/</g,'\u2039').replace(/>/g,'\u203a')
      .replace(/[\u0000-\u001f\u007f-\u009f\u2028\u2029"\\&]/g,'');
    return v.length<=24&&/^[^#]*#[^#]*$/.test(v)?v:'';
  }
  function paraEm(v,lo,hi){
    if(v==null||v==='') return null;
    v=+v;
    return isFinite(v)&&v>=lo&&v<=hi?Math.round(v*100)/100:null;
  }
  function paraLooks(p){
    return !!p&&(!!p.lc||!!p.ls||PARA_LOOK.some(function(q){
      return p[q[0]]!=null&&p[q[0]]!=='';}));
  }
  /* another point's look, its kind with it */
  function paraLookCopy(p,q){
    p.list=q.list;p.lc=q.lc||'';p.ls=q.ls||0;
    PARA_LOOK.forEach(function(k){
      if(q[k[0]]!=null&&q[k[0]]!=='') p[k[0]]=q[k[0]]; else delete p[k[0]];});
  }
  /* A point new at a level (moved there, or just given a marker) looks as
     the points already there do: `near` finds the nearest one of its level
     and family. With none there it keeps its look, as far in again as the
     level is. `l0` is the level it came from, null for a new point. */
  function paraLookTake(p,l0,near){
    var q=near(p.lvl||0,listIsOrdered(p.list));
    if(q){if(paraLooks(q)||paraLooks(p)) paraLookCopy(p,q);return;}
    if(l0==null||p.li==null) return;
    p.li=paraEm(Math.max(0,Math.min(24,p.li
      +((p.lvl||0)-l0)*(listIsOrdered(p.list)?1.25:1.5))),0,24);
  }
  /* a marker colour is a deck token or a colour, never anything that
     could carry markup into an attribute */
  var PARA_LC=/^(@[a-z][a-z0-9-]{0,24}|#[0-9a-f]{3,8}|rgba?\([0-9., %]{1,40}\)|[a-z]{3,24})$/i;
  /* What a logbook paragraph can also carry: its own style (a heading
     inside running text), its own alignment, a page break before it, and
     `cont`, meaning it continues the paragraph that ended the previous
     page (57h-logbook.js splits a paragraph across pages and joins it
     again). Each is a data-* attribute on the <p>, checked here so the
     sanitizer passes them as it passes the level. */
  /* Also endnotes (enh the Notes heading, en a note), and the lists of
     figures (lofh, lof) and of tables (loth, lot), and a table's caption
     (tcap), the line over it that wears its number */
  var PARA_ST=/^(title|subtitle|h1|h2|h3|quote|pre|toch|toc1|toc2|toc3|bibh|bib|enh|en|lofh|lof|loth|lot|abbh|abb|tcap)$/;
  var PARA_AL=/^(l|c|r|j)$/;
  /* Spacing, as in Word's Line and Paragraph Spacing: `lh` is the line
     spacing as a multiple of single (1, 1.15, 1.5, 2, 2.5, 3; a single
     line is 1.2 of the type), `sb` and `sa` are the space before and after
     in points (0 is a valid value, meaning no space). */
  function paraLh(v){v=+v;return (v>=0.5&&v<=5)?Math.round(v*100)/100:0;}
  /* A row of a table in the text is also a paragraph: `tbl` is the table
     it belongs to, `cw` its column widths as shares ("3,4,3"), and `th` is
     1 for a header row. Its cells are <span data-td>s laid out as a grid.
     A row is a block of its own, so a row cut by the page foot moves to
     the next page whole and a long table runs on across pages row by row. */
  var PARA_TBL=/^[A-Za-z0-9_-]{1,24}$/;
  /* Row height, as in Word: `rh` is "a" and points (at least this tall,
     taller if the words need it) or "x" and points (exactly this tall,
     words cut off below) */
  function paraRh(v){
    var m=/^([ax])(\d{1,4}(?:\.\d{1,2})?)$/.exec(String(v||''));
    return m&&+m[2]>=1&&+m[2]<=1584?m[1]+(+m[2]):'';
  }
  /* A row or a column's cell added or deleted with changes tracked: `rc`
     on the row, data-cc on the cell. "i" or "d", then the time (ms since
     1970), then the author, e.g. "i1764000000000:Ann" */
  /* a paragraph's change of look: "f", the time, the author; and its
     settings before, as JSON */
  var PARA_PF=/^f\d{1,15}(?::[\w .\x27-]{1,40})?$/;
  function paraPfw(v){
    v=String(v||'');
    if(v.length>2000) return '{}';
    try{var o=JSON.parse(v);return o&&typeof o==='object'?v:'{}';}
    catch(e){return '{}';}
  }
  function paraTc(v){
    var m=/^([id])(\d{1,15})(?::([\w .'-]{1,40}))?$/.exec(String(v||''));
    return m?m[1]+m[2]+(m[3]?':'+m[3]:''):'';
  }
  /* A paragraph in a cell, <span data-tp="1"> inside the cell's span: which
     list it belongs to, its level and its alignment. A cell with one
     paragraph keeps its words loose. */
  function tpLook(e){
    var o={},v,k=e.getAttribute('data-list')||'';
    if(k) o['data-list']=(typeof LIST_KINDS!=='undefined'&&listKind(k))?k:'bullet';
    var l=parseInt(e.getAttribute('data-lvl'),10);
    if(l>0) o['data-lvl']=String(Math.min(8,l));
    if(/^[crj]$/.test(v=e.getAttribute('data-al')||'')) o['data-al']=v;
    return o;
  }
  /* How the table looks, stored on every row of it: `ts` is the look's
     name and switches ("head band first once"), `tb` the table's own
     borders ("t1.5 h0 u0.75#c00000"). A cell stores its own settings on
     its span: data-gc and data-gr are the columns and rows it is merged
     over, data-cv marks the cells beneath it, kept empty (1 not drawn, 2
     holding its place in a row below), data-ca and data-va are alignment,
     data-sh shading and data-bd borders. These functions read only their
     arguments, so the sanitizer may call them before this file's vars are
     set up. */
  function paraTs(v){
    var w=String(v||'').split(' '),out=[],look='';
    w.forEach(function(x){
      if(/^(plain|rows|lines|head|soft)$/.test(x)&&!look) look=x;});
    if(look) out.push(look);
    ['band','first','once','tight'].forEach(function(x){
      if(w.indexOf(x)>=0) out.push(x);});
    return out.join(' ');
  }
  /* borders: an edge (t r b l; a table's h and v between its cells, u
     under its header), its weight in points (0: none) and its colour */
  function paraBd(v){
    var seen={},out=[];
    String(v||'').split(' ').forEach(function(x){
      var m=/^([trblhvu])(\d(?:\.\d{1,2})?)(#[0-9a-f]{6}|@[a-z][a-z0-9-]{0,24})?$/i.exec(x);
      if(!m||seen[m[1]]||+m[2]>6) return;
      seen[m[1]]=1;
      out.push(m[1]+(+m[2])+(+m[2]?(m[3]||'').toLowerCase():''));
    });
    return out.join(' ');
  }
  function paraSh(v){
    v=String(v||'');
    return /^(#[0-9a-f]{6}|@[a-z][a-z0-9-]{0,24})$/i.test(v)?v.toLowerCase():'';
  }
  /* what a cell's span says of its cell, every value checked */
  function tdLook(e){
    var o={},v;
    function whole(a,top){
      var n=/^\d{1,3}$/.test(e.getAttribute(a)||'')?+e.getAttribute(a):0;
      return n>1&&n<=top?n:0;
    }
    if((v=e.getAttribute('data-cv')||'')==='1'||v==='2'){
      o['data-cv']=v;
      if((v=paraTc(e.getAttribute('data-cc')))) o['data-cc']=v;
      return o;
    }
    if((v=whole('data-gc',16))) o['data-gc']=String(v);
    if((v=whole('data-gr',300))) o['data-gr']=String(v);
    if(/^[lcrj]$/.test(v=e.getAttribute('data-ca')||'')) o['data-ca']=v;
    if(/^[mb]$/.test(v=e.getAttribute('data-va')||'')) o['data-va']=v;
    if((v=paraSh(e.getAttribute('data-sh')))) o['data-sh']=v;
    if((v=paraBd(e.getAttribute('data-bd')))) o['data-bd']=v;
    if((v=paraTc(e.getAttribute('data-cc')))) o['data-cc']=v;
    /* a total of the numbers above it (57n7) */
    if(typeof lbSumKind==='function'&&(v=lbSumKind(e.getAttribute('data-sum'))))
      o['data-sum']=v;
    return o;
  }
  /* Which list a numbered paragraph belongs to (`ln`, shared by the
     paragraphs of one list). A restarted list has an id of its own; a
     continued one has the id of the list it continues, across whatever
     stands between them. With no `ln`, numbers run on as usual. */
  var PARA_LN=/^[A-Za-z0-9_-]{1,24}$/;
  /* Where a page may end inside the paragraph, as in Word's Line and Page
     Breaks: `kn` keeps it with the next paragraph, `kl` keeps its lines
     together, `nw` turns off widow and orphan control (on by default). */
  /* Drop cap: "d" dropped into its lines or "m" in the margin, then how
     many lines tall */
  var PARA_DC=/^[dm][2-4]$/;
  /* `cb`: a code line's block, "language,theme,1" -- a code box's language
     and theme ids, either empty for the one guessed or given a new box,
     and 1 for line numbers (59f2 jnCbOf). Kept only on a code line. */
  var PARA_CB=/^[a-z0-9_-]{0,20},[a-z0-9_-]{0,20},1?$/;
  function paraCbOk(v,st){return st==='pre'&&PARA_CB.test(String(v||''))&&v!==',,';}
  /* `nl`: the paragraph's lines are left out of line numbering */
  /* A heading's or equation's label: the names a \ref finds it by
     (41-refs.js), separated by spaces, the one in use first. Kept only on
     a heading (h1-h3), a table's caption or a paragraph holding "$$", the
     things a reference can point at, so a paragraph typed after one (which the browser copies)
     does not inherit it. */
  var PARA_LBL=new RegExp('^[A-Za-z0-9:._/+-]{1,64}( [A-Za-z0-9:._/+-]{1,64}){0,7}$');
  function paraLblOk(p,e){
    return /^(h[123]|tcap)$/.test((p&&p.st)||'')
      ||String((p&&p.h)||'').indexOf('$$')>=0
      ||!!(e&&String(e.textContent||'').indexOf('$$')>=0);
  }
  /* `eqn`: the display formula is numbered, with a label or without. Kept
     only on a paragraph holding "$$", like a label. */
  function paraEqnOk(p,e){
    return String((p&&p.h)||'').indexOf('$$')>=0
      ||!!(e&&(String(e.textContent||'').indexOf('$$')>=0
        ||(e.querySelector&&e.querySelector('mjx-container[display="true"]'))));
  }
  function paraCw(v){
    var a=String(v||'').split(',').map(function(x){return +x;});
    if(!a.length||a.length>16) return '';
    if(!a.every(function(x){return isFinite(x)&&x>0&&x<=100;})) return '';
    return a.map(function(x){return Math.round(x*100)/100;}).join(',');
  }
  function paraPt(v){
    if(v==null||v==='') return null;
    v=+v;return (isFinite(v)&&v>=0&&v<=200)?Math.round(v*10)/10:null;
  }
  function paraNew(at,h){
    at=at||{};
    var p={lvl:at.lvl||0,list:at.list||'',start:at.start||0,lc:at.lc||'',
      ls:at.ls||0,h:h||''};
    /* the four are there only when said, so a paragraph that says none
       of them is the shape it always was */
    if(at.list) PARA_LOOK.forEach(function(q){
      var v=at[q[0]];
      if(v!=null&&v!==''&&(v=q[1](v))!=null&&v!=='') p[q[0]]=v;});
    if(at.st) p.st=at.st;
    if(at.ln&&PARA_LN.test(at.ln)) p.ln=at.ln;
    if(at.al) p.al=at.al;
    if(at.pb) p.pb=1;
    if(at.cont) p.cont=1;
    if(at.kn) p.kn=1;
    if(at.kl) p.kl=1;
    if(at.nw) p.nw=1;
    if(at.nl) p.nl=1;
    if(at.ph&&paraPh(at.ph)) p.ph=paraPh(at.ph);
    if(at.dc&&PARA_DC.test(at.dc)) p.dc=at.dc;
    if(paraLh(at.lh)) p.lh=paraLh(at.lh);
    if(at.obj&&PARA_TBL.test(at.obj)) p.obj=at.obj;
    if(at.ver&&PARA_TBL.test(at.ver)) p.ver=at.ver;   /* a page's version */
    if(typeof at.lbl==='string'&&at.lbl) p.lbl=at.lbl;
    if(at.eqn) p.eqn=1;
    if(at.nt&&/^[A-Za-z0-9_-]{1,40}$/.test(at.nt)) p.nt=at.nt;   /* a linked note's id */
    if(at.cb&&paraCbOk(at.cb,at.st)) p.cb=at.cb;
    if(at.tbl&&PARA_TBL.test(at.tbl)){
      p.tbl=at.tbl;
      if(paraCw(at.cw)) p.cw=paraCw(at.cw);
      if(at.th) p.th=1;
      if(paraTs(at.ts)) p.ts=paraTs(at.ts);
      if(paraBd(at.tb)) p.tb=paraBd(at.tb);
      if(paraRh(at.rh)) p.rh=paraRh(at.rh);
    }
    if(paraTc(at.rc)) p.rc=paraTc(at.rc);
    /* a change of its look, tracked: who and when, and its settings before
       (57q Tracked changes of format) */
    if(PARA_PF.test(String(at.pf||''))){p.pf=at.pf;p.pfw=paraPfw(at.pfw);}
    if(paraPt(at.sb)!=null) p.sb=paraPt(at.sb);
    if(paraPt(at.sa)!=null) p.sa=paraPt(at.sa);
    return p;
  }
  /* what one <p> says about itself, every value checked */
  function paraAttrs(e){
    var at=paraNew();
    var l=parseInt(e.getAttribute('data-lvl'),10);
    if(l>0) at.lvl=Math.min(PARA_LVL_MAX,l);
    var k=e.getAttribute('data-list')||'';
    /* a kind a later build invented is still a list */
    if(k) at.list=listKind(k)?k:'bullet';
    if(at.list){
      var st=parseInt(e.getAttribute('data-start'),10);
      if(st>=1&&st<=999&&listIsOrdered(at.list)) at.start=st;
      var ln=e.getAttribute('data-ln')||'';
      if(PARA_LN.test(ln)&&listIsOrdered(at.list)) at.ln=ln;
      var lc=e.getAttribute('data-lc')||'';
      if(PARA_LC.test(lc)) at.lc=lc;
      var ls=parseFloat(e.getAttribute('data-ls'));
      if(ls>=0.5&&ls<=3&&ls!==1) at.ls=Math.round(ls*100)/100;
      PARA_LOOK.forEach(function(q){
        var v=e.getAttribute('data-'+q[0]);
        if(v!=null&&(v=q[1](v))!=null&&v!=='') at[q[0]]=v;});
    }
    var st=e.getAttribute('data-st')||'';
    if(PARA_ST.test(st)) at.st=st;
    var cb=e.getAttribute('data-cb')||'';
    if(cb&&paraCbOk(cb,at.st)) at.cb=cb;
    var al=e.getAttribute('data-al')||'';
    if(PARA_AL.test(al)&&al!=='l') at.al=al;
    if(e.getAttribute('data-pb')==='1') at.pb=1;
    if(e.getAttribute('data-cont')==='1') at.cont=1;
    if(e.getAttribute('data-kn')==='1') at.kn=1;
    if(e.getAttribute('data-kl')==='1') at.kl=1;
    if(e.getAttribute('data-nw')==='1') at.nw=1;
    if(e.getAttribute('data-nl')==='1') at.nl=1;
    var ph=e.getAttribute('data-ph');
    if(ph&&paraPh(ph)) at.ph=paraPh(ph);
    var dc=e.getAttribute('data-dc')||'';
    if(PARA_DC.test(dc)) at.dc=dc;
    var lh=paraLh(e.getAttribute('data-lh'));
    if(lh) at.lh=lh;
    /* a line a picture holds, by the picture's id */
    var ob=e.getAttribute('data-obj')||'';
    if(/^[A-Za-z0-9_-]{1,40}$/.test(ob)) at.obj=ob;
    var vr=e.getAttribute('data-ver')||'';
    if(PARA_TBL.test(vr)) at.ver=vr;
    var lb=e.getAttribute('data-lbl')||'';
    if(lb&&PARA_LBL.test(lb)) at.lbl=lb;
    if(e.getAttribute('data-eqn')==='1') at.eqn=1;
    var nt=e.getAttribute('data-nt')||'';
    if(/^[A-Za-z0-9_-]{1,40}$/.test(nt)) at.nt=nt;
    var tbl=e.getAttribute('data-tbl')||'';
    if(PARA_TBL.test(tbl)){
      at.tbl=tbl;
      var cw=paraCw(e.getAttribute('data-cw'));
      if(cw) at.cw=cw;
      if(e.getAttribute('data-th')==='1') at.th=1;
      var ts=paraTs(e.getAttribute('data-ts')),tb=paraBd(e.getAttribute('data-tb'));
      if(ts) at.ts=ts;
      if(tb) at.tb=tb;
      var rh=paraRh(e.getAttribute('data-rh'));
      if(rh) at.rh=rh;
    }
    /* a tracked change of the paragraph itself: a table's row put in or
       deleted, or a paragraph made (i) or joined to the one before (d) */
    var rc=paraTc(e.getAttribute('data-rc'));
    if(rc) at.rc=rc;
    var pf=e.getAttribute('data-pf')||'';
    if(PARA_PF.test(pf)){at.pf=pf;at.pfw=paraPfw(e.getAttribute('data-pfw'));}
    var sb=paraPt(e.getAttribute('data-sb')),sa=paraPt(e.getAttribute('data-sa'));
    if(sb!=null) at.sb=sb;
    if(sa!=null) at.sa=sa;
    return at;
  }
  function paraAttrsSet(e,p){
    function put(n,v){
      if(v) {if(e.getAttribute(n)!==String(v)) e.setAttribute(n,String(v));}
      else if(e.hasAttribute(n)) e.removeAttribute(n);
    }
    put('data-lvl',p.lvl||'');
    put('data-list',p.list||'');
    put('data-start',p.list&&p.start?p.start:'');
    put('data-ln',p.list&&p.ln&&PARA_LN.test(p.ln)?p.ln:'');
    put('data-lc',p.list&&p.lc?p.lc:'');
    put('data-ls',p.list&&p.ls?p.ls:'');
    PARA_LOOK.forEach(function(q){
      var v=p.list?q[1](p[q[0]]):'';
      put('data-'+q[0],v==null?'':String(v));});
    put('data-st',p.st&&PARA_ST.test(p.st)?p.st:'');
    put('data-cb',p.cb&&paraCbOk(p.cb,p.st)?p.cb:'');
    put('data-al',p.al&&PARA_AL.test(p.al)&&p.al!=='l'?p.al:'');
    put('data-pb',p.pb?1:'');
    put('data-cont',p.cont?1:'');
    put('data-kn',p.kn?1:'');
    put('data-kl',p.kl?1:'');
    put('data-nw',p.nw?1:'');
    put('data-nl',p.nl?1:'');
    put('data-ph',p.ph?paraPh(p.ph):'');
    put('data-dc',p.dc&&PARA_DC.test(p.dc)?p.dc:'');
    put('data-lh',paraLh(p.lh)||'');
    put('data-obj',(p.obj&&/^[A-Za-z0-9_-]{1,40}$/.test(p.obj))?p.obj:'');
    put('data-ver',(p.ver&&PARA_TBL.test(p.ver))?p.ver:'');
    put('data-lbl',(p.lbl&&PARA_LBL.test(p.lbl)&&paraLblOk(p,e))?p.lbl:'');
    put('data-eqn',(p.eqn&&paraEqnOk(p,e))?1:'');
    put('data-nt',(p.nt&&/^[A-Za-z0-9_-]{1,40}$/.test(p.nt))?p.nt:'');
    var tb=(p.tbl&&PARA_TBL.test(p.tbl))?p.tbl:'';
    put('data-tbl',tb);
    put('data-cw',tb?paraCw(p.cw):'');
    put('data-th',tb&&p.th?1:'');
    put('data-ts',tb?paraTs(p.ts):'');
    put('data-tb',tb?paraBd(p.tb):'');
    put('data-rh',tb?paraRh(p.rh):'');
    put('data-rc',paraTc(p.rc));
    var pfOn=PARA_PF.test(String(p.pf||''));
    put('data-pf',pfOn?p.pf:'');
    put('data-pfw',pfOn?paraPfw(p.pfw):'');
    /* 0 points is said, as Word's "remove space after" is */
    var sb=paraPt(p.sb),sa=paraPt(p.sa);
    if(sb!=null){if(e.getAttribute('data-sb')!==String(sb)) e.setAttribute('data-sb',String(sb));}
    else if(e.hasAttribute('data-sb')) e.removeAttribute('data-sb');
    if(sa!=null){if(e.getAttribute('data-sa')!==String(sa)) e.setAttribute('data-sa',String(sa));}
    else if(e.hasAttribute('data-sa')) e.removeAttribute('data-sa');
  }
  function paraKey(p){
    return [p.lvl,p.list,p.start,p.ln||'',p.lc,p.ls,p.st||'',p.al||'',p.pb?1:0,
      p.cont?1:0,p.lh||0,p.sb==null?'':p.sb,p.sa==null?'':p.sa,
      p.tbl||'',p.cw||'',p.th?1:0,p.obj||'',p.ver||'',p.lbl||'',
      p.nt||'',(p.kn?1:0)+(p.kl?2:0)+(p.nw?4:0)+(p.nl?8:0),p.dc||'',
      p.ts||'',p.tb||'',p.ph||'',p.eqn?1:0,p.rh||'',p.rc||'',p.pf||'',
      p.pfw||'',p.cb||''].join('|')+(p.list?PARA_LOOK.map(function(q){
        return '|'+(p[q[0]]==null?'':p[q[0]]);}).join(''):'');
  }
  /* The reader. `box` is the box-wide list of an older deck ({list, lc,
     ls, start}); its items arrive wrapped in a root list so they are read
     as they were drawn. Outside a <p> or an <li>, a "\n", a <br> and a
     block each begin a line. Inside one they are a line break within the
     paragraph. A run that spans a break is closed and re-opened so bold
     stays bold on both lines. */
  var PARA_BLOCK=/^(DIV|H[1-6]|BLOCKQUOTE|PRE|SECTION|ARTICLE|TABLE|TBODY|THEAD|TR|TD|TH)$/;
  function parasParse(html,box){
    var t=document.createElement('template');t.innerHTML=String(html||'');
    var out=[],cur=null;
    function para(at){cur=paraNew(at,'');out.push(cur);return cur;}
    /* a line ends -- with none open, it was an empty line of its own */
    function hard(cx){if(!cur) para(cx.at);cur=null;}
    function put(h,cx){if(!cur) para(cx.at);cur.h+=h;}
    function walk(n,cx){
      for(var c=n.firstChild;c;c=c.nextSibling){
        if(c.nodeType===3){
          var v=String(c.nodeValue);
          if(cx.soft){if(v) put(cx.w[0]+esc(v)+cx.w[1],cx);continue;}
          v.split('\n').forEach(function(p,j){
            if(j) hard(cx);
            if(p) put(cx.w[0]+esc(p)+cx.w[1],cx);
          });
          continue;
        }
        if(c.nodeType!==1) continue;
        var tg=c.tagName;
        if(tg==='BR'){if(cx.soft) put(cx.w[0]+'<br>'+cx.w[1],cx); else hard(cx);continue;}
        if(tg==='P'){
          /* a <p> inside an item (as a pasted list brings them) is that
             item's words, and a second one a line of it */
          if(cx.li){
            if(cur&&cur.h) put('<br>',cx);
            walk(c,{w:cx.w,soft:true,d:cx.d,lk:cx.lk,at:cx.at,root:cx.root,
              li:true});
            continue;
          }
          cur=null;para(paraAttrs(c));
          walk(c,{w:['',''],soft:true,d:cx.d,lk:cx.lk,at:cx.at,root:cx.root});
          /* a picture's line holds no words on screen (its box is drawn),
             and is stored as it is made, a zero-width space: read back as
             nothing, the first save after a picture went in would differ
             from it and be one more step of undo */
          if(cur&&cur.obj&&!cur.h) cur.h=String.fromCharCode(8203);
          cur=null;continue;
        }
        if(tg==='UL'||tg==='OL'){
          cur=null;
          var d=cx.d+1,ord=(tg==='OL'),own=c.getAttribute('data-list')||'',k;
          /* a list's own kind, at the depth it sits at; one that says
             nothing wears its family's first kind, which the levels
             then turn (circle under a dot, a. under 1.) as they did */
          if(own&&listKind(own)&&listIsOrdered(own)===ord)
            k=paraBaseKind(own,d-1);
          else k=ord?'number':'bullet';
          /* words loose in a list, outside any item, sit where its items'
             words do, with no marker */
          walk(c,{w:['',''],soft:false,d:d,lk:k,
            at:{lvl:Math.min(PARA_LVL_MAX,d)},root:cx.root});
          cur=null;continue;
        }
        if(tg==='LI'){
          cur=null;
          var at={lvl:Math.min(PARA_LVL_MAX,Math.max(0,cx.d-1)),
            list:cx.lk||'bullet'};
          if(cx.root){
            at.lc=cx.root.lc;at.ls=cx.root.ls;
            if(cx.d===1&&listIsOrdered(at.list)) at.start=cx.root.start;
          }
          para(at);
          walk(c,{w:['',''],soft:true,d:cx.d,lk:cx.lk,at:at,root:cx.root,
            li:true});
          cur=null;continue;
        }
        if(PARA_BLOCK.test(tg)){cur=null;walk(c,cx);cur=null;continue;}
        /* a <span> that says nothing -- what the sanitizer leaves of the
           browser's tab span, or of an outdent's font-size -- is only its
           words, and is no reason to keep a plain box as markup */
        if(tg==='SPAN'&&!c.attributes.length){walk(c,cx);continue;}
        /* a bookmark that marks a place has no words to be kept by */
        if(tg==='SPAN'&&c.getAttribute('data-bm')&&!c.firstChild&&cx.soft){
          put(cx.w[0]+c.outerHTML+cx.w[1],cx);
          continue;
        }
        /* A cell is always one cell, whatever is in it. It is closed and
           reopened around each of its runs; otherwise a cell with a bold
           word or a line break was read back as several cells, an empty
           one as none, and the row's words shifted along a column.
           A highlight is one too, or it would end at each bold word in it. */
        if(cx.soft&&tg==='SPAN'&&(c.getAttribute('data-td')==='1'
           ||(c.getAttribute('data-hl')==='1'&&c.textContent
             &&!c.querySelector('p,ul,ol,li,div,[data-td],[data-tp]')))){
          var tdo=c.cloneNode(false).outerHTML;
          put(tdo.slice(0,tdo.length-7),cx);
          walk(c,{w:cx.w,soft:true,d:cx.d,lk:cx.lk,at:cx.at,root:cx.root,
            li:cx.li});
          put('</span>',cx);
          continue;
        }
        var tag=tg.toLowerCase(),o=c.cloneNode(false).outerHTML;
        o=o.slice(0,o.length-tag.length-3);
        walk(c,{w:[cx.w[0]+o,'</'+tag+'>'+cx.w[1]],soft:cx.soft,d:cx.d,
          lk:cx.lk,at:cx.at,root:cx.root,li:cx.li});
      }
    }
    walk(t.content,{w:['',''],soft:false,d:0,lk:'',at:{},root:box||null});
    /* a block's last <br> is the browser's placeholder, not a line */
    out.forEach(function(p){
      p.h=p.h.replace(/<br>((?:<\/[a-z0-9]+>)*)$/i,'$1');
      /* ...and so is a table cell's last one */
      if(p.tbl) p.h=p.h.replace(/<br>(<\/span>)/gi,'$1');
      if(!paraPlain(p.h)) p.h=p.h.replace(/^(?:<([a-z0-9]+)[^>]*><\/\1>)+$/i,'');
    });
    return parasMaths(out);
  }
  /* A display formula is one paragraph. "$$", a line of LaTeX, "$$" (typed
     with Enter, or from an older box's a.text lines) would otherwise be
     three paragraphs, and MathJax never pairs "$$" across a block (only a
     <br> counts as a newline to it), so the raw LaTeX would be printed.
     The lines from one that leaves a display formula open ("$$" or "\[")
     to the one that closes it are therefore read as one paragraph with its
     lines kept. Only plain lines at one level qualify, never a bullet, and
     never a formula that does not close. `open` is what was open at the
     start of `s`; the result is what is open at its end. */
  function mathsOpen(s,open){
    for(var i=0;i<s.length;){
      var c=s.charAt(i);
      if(c==='\\'){
        var nx=s.charAt(i+1);
        if(!open&&nx==='['){open=']';i+=2;continue;}
        if(open===']'&&nx===']'){open='';i+=2;continue;}
        i+=2;continue;            /* \$ is a dollar, \\ a LaTeX newline */
      }
      if(c==='$'&&s.charAt(i+1)==='$'){
        if(!open) open='$'; else if(open==='$') open='';
        i+=2;continue;
      }
      i++;
    }
    return open;
  }
  function parasMaths(ps){
    var out=[],i=0;
    function may(p){return !p.list&&(p.h.indexOf('$$')>=0||p.h.indexOf('\\')>=0);}
    while(i<ps.length){
      var p=ps[i],o=may(p)?mathsOpen(paraPlain(p.h),''):'';
      if(o){
        var j=i+1,st=o;
        for(;j<ps.length;j++){
          var q=ps[j];
          if(q.list||(q.lvl||0)!==(p.lvl||0)){j=ps.length;break;}
          st=mathsOpen(paraPlain(q.h),st);
          if(!st) break;
        }
        if(j<ps.length){
          var m=paraNew(p,'');
          m.h=ps.slice(i,j+1).map(function(q){return q.h;}).join('\n');
          out.push(m);i=j+1;continue;
        }
      }
      out.push(p);i++;
    }
    return out;
  }
  /* The paragraphs of a box, from any page's words: `t` and `h` are that
     page's (figSubst'd by a renderer, raw for an editor). The strip, the
     slide, the buttons' state and the build pieces all ask this of the same
     box, and each answer costs a sanitise and a parse, so the result is
     memoised by the words it was read from and each caller gets its own
     copy to change. */
  var parasMemo=new Map();
  function parasBox(a){
    var lst=a&&a.k==='text'?listOf(a):0;
    return lst?{list:lst,lc:(a.lcol&&PARA_LC.test(a.lcol))?a.lcol:'',
      ls:(+a.lsz>=0.5&&+a.lsz<=3&&+a.lsz!==1)?+a.lsz:0,
      start:(a.lstart>1&&listIsOrdered(lst))?Math.min(999,a.lstart|0):0}:null;
  }
  function parasKey(a,t,h,box){
    return (box?[box.list,box.lc,box.ls,box.start].join('|'):'')
      +(a&&a.maths?'\u0001m':'')+(h?'\u0002'+h:'\u0003'+String(t||''));
  }
  function parasCopy(got){
    return got.map(function(p){return paraNew(p,p.h);});
  }
  function parasFrom(a,t,h){
    var box=parasBox(a),key=parasKey(a,t,h,box);
    var got=parasMemo.get(key);
    if(!got){
      got=parasRead(a,t,h,box);
      if(parasMemo.size>=600) parasMemo.clear();
      parasMemo.set(key,got);
    }
    return parasCopy(got);
  }
  /* ...only if they have been read already, or null: for a surface that
     can draw the words first and the markers when there is time */
  function parasKnown(a,t,h){
    var got=parasMemo.get(parasKey(a,t,h,parasBox(a)));
    return got?parasCopy(got):null;
  }
  function parasRead(a,t,h,box){
    var lst=box?box.list:0;
    if(h){
      h=sanitizeRich(h).html;
      if(box){
        var tg=listIsOrdered(lst)?'ol':'ul';
        h='<'+tg+' data-list="'+lst+'">'+h+'</'+tg+'>';
      }
      return parasParse(h,box);
    }
    t=String(t||'');
    if(box) return t.split('\n').map(function(l){
      return paraNew({list:lst,start:box.start,lc:box.lc,ls:box.ls},esc(l));});
    if(!t) return [];
    /* an equation is one paragraph: a display formula over several lines
       has to reach MathJax as one run of text */
    if(a&&a.maths) return [paraNew({},esc(t))];
    return parasMaths(t.split('\n').map(function(l){return paraNew({},esc(l));}));
  }
  function parasOf(a,n){
    var pg=textPage(a,n||0);
    return parasFrom(a,pg.t,pg.h);
  }
  /* written as it is read: every value checked again, so nothing a
     form handed over reaches the stored markup unexamined */
  function paraOpen(p){
    var s='<p',l=Math.min(PARA_LVL_MAX,Math.max(0,p.lvl|0));
    if(l) s+=' data-lvl="'+l+'"';
    if(p.list){
      s+=' data-list="'+(listKind(p.list)?p.list:'bullet')+'"';
      if(p.start>=1&&p.start<=999) s+=' data-start="'+(p.start|0)+'"';
      if(p.ln&&PARA_LN.test(p.ln)&&listIsOrdered(p.list))
        s+=' data-ln="'+p.ln+'"';
      if(p.lc&&PARA_LC.test(p.lc)) s+=' data-lc="'+p.lc+'"';
      if(+p.ls>=0.5&&+p.ls<=3&&+p.ls!==1) s+=' data-ls="'+(+p.ls)+'"';
      PARA_LOOK.forEach(function(q){
        var v=p[q[0]];
        if(v!=null&&v!==''&&(v=q[1](v))!=null&&v!=='')
          s+=' data-'+q[0]+'="'+v+'"';});
    }
    if(p.st&&PARA_ST.test(p.st)) s+=' data-st="'+p.st+'"';
    if(p.cb&&paraCbOk(p.cb,p.st)) s+=' data-cb="'+p.cb+'"';
    if(p.al&&PARA_AL.test(p.al)&&p.al!=='l') s+=' data-al="'+p.al+'"';
    if(p.pb) s+=' data-pb="1"';
    if(p.cont) s+=' data-cont="1"';
    if(p.kn) s+=' data-kn="1"';
    if(p.kl) s+=' data-kl="1"';
    if(p.nw) s+=' data-nw="1"';
    if(p.nl) s+=' data-nl="1"';
    if(p.ph&&paraPh(p.ph)) s+=' data-ph="'+paraPh(p.ph)+'"';
    if(p.dc&&PARA_DC.test(p.dc)) s+=' data-dc="'+p.dc+'"';
    if(paraLh(p.lh)) s+=' data-lh="'+paraLh(p.lh)+'"';
    if(paraPt(p.sb)!=null) s+=' data-sb="'+paraPt(p.sb)+'"';
    if(paraPt(p.sa)!=null) s+=' data-sa="'+paraPt(p.sa)+'"';
    if(p.obj&&/^[A-Za-z0-9_-]{1,40}$/.test(p.obj)) s+=' data-obj="'+p.obj+'"';
    if(p.ver&&PARA_TBL.test(p.ver)) s+=' data-ver="'+p.ver+'"';
    if(p.lbl&&PARA_LBL.test(p.lbl)&&paraLblOk(p)) s+=' data-lbl="'+p.lbl+'"';
    if(p.eqn&&paraEqnOk(p)) s+=' data-eqn="1"';
    if(p.nt&&/^[A-Za-z0-9_-]{1,40}$/.test(p.nt)) s+=' data-nt="'+p.nt+'"';
    if(p.tbl&&PARA_TBL.test(p.tbl)){
      s+=' data-tbl="'+p.tbl+'"';
      if(paraCw(p.cw)) s+=' data-cw="'+paraCw(p.cw)+'"';
      if(p.th) s+=' data-th="1"';
      if(paraTs(p.ts)) s+=' data-ts="'+paraTs(p.ts)+'"';
      if(paraBd(p.tb)) s+=' data-tb="'+paraBd(p.tb)+'"';
      if(paraRh(p.rh)) s+=' data-rh="'+paraRh(p.rh)+'"';
    }
    if(paraTc(p.rc)) s+=' data-rc="'+paraTc(p.rc)+'"';
    if(PARA_PF.test(String(p.pf||''))) s+=' data-pf="'+p.pf+'" data-pfw="'
      +esc(paraPfw(p.pfw)).replace(/"/g,'&quot;')+'"';
    return s+'>';
  }
  function parasHtml(ps){
    /* a paragraph ending in a break is written with the placeholder
       after it, as it is drawn (paraDrawH), or reading it back took the
       break for the placeholder and the line was gone */
    return ps.map(function(p){
      return paraOpen(p)+(p.h?paraDrawH(p.h):'')+'</p>';}).join('');
  }
  /* strip markup for the plain projection: a line break inside a
     paragraph is still a line. Words with no markup and no entity are
     their own plain text -- most paragraphs, and no parse at all. */
  function paraPlain(h){
    h=String(h||'');
    if(h.indexOf('<')<0&&h.indexOf('&')<0) return h;
    /* a tracked deletion is not among the words */
    if(h.indexOf('<del')>=0) h=h.replace(/<del\b[^>]*>[\s\S]*?<\/del>/gi,'');
    /* a table row's cells are separated by a tab */
    if(h.indexOf('data-td')>=0)
      h=h.replace(/<\/span>(?=<span data-td)/g,'</span>\t');
    /* a cell's paragraphs are a line each */
    if(h.indexOf('data-tp')>=0)
      h=h.replace(/<\/span>(?=<span data-tp)/g,'</span>\n');
    return plainOf(h.replace(/<br\s*\/?>/gi,'\n'));
  }
  /* is `e` a cell, or a line of a cell, after another? paraPlain says a tab
     or a line break between the two, which is nowhere in the markup */
  function paraCellGap(e){
    return e.nodeName==='SPAN'
      &&(e.hasAttribute('data-td')||e.hasAttribute('data-tp'))
      &&!!e.previousSibling&&e.previousSibling.nodeName==='SPAN';
  }
  function parasText(ps){
    return ps.map(function(p){return paraPlain(p.h);}).join('\n');
  }
  /* can these be kept as a.text alone? Only plain lines: no level, no
     marker, no markup and no line break inside a paragraph (a.text's
     "\n" means a new paragraph). An equation's one paragraph is its
     text, line breaks and all. */
  function parasPlain(ps,a){
    function bare(p){return !p.lvl&&!p.list&&!p.st&&!p.al&&!p.pb&&!p.cont
      &&!p.lh&&p.sb==null&&p.sa==null&&!p.tbl&&!p.obj&&!p.ver&&!p.lbl&&!p.nt
      &&!p.eqn&&!p.rc&&!p.pf
      &&!p.kn&&!p.kl&&!p.nw&&!p.nl&&!p.ph&&!p.dc
      &&p.h.indexOf('<')<0;}
    if(a&&a.maths&&ps.length===1&&bare(ps[0])) return true;
    if(!ps.every(bare)) return false;
    if(ps.every(function(p){return p.h.indexOf('\n')<0;})) return true;
    /* a display formula's lines are one paragraph (parasMaths) that a.text
       says as lines: plain, if reading the lines back makes these very
       paragraphs again */
    var back=parasMaths(ps.map(function(p){return p.h;}).join('\n').split('\n')
      .map(function(l){return paraNew({},l);}));
    return back.length===ps.length&&back.every(function(q,i){
      return q.h===ps[i].h;});
  }
  /* empty plain paragraphs at the end are not words (the plain text
     always dropped its trailing newlines); an empty bullet is the
     marker you are about to type after, and stays */
  function parasTrim(ps){
    while(ps.length){
      var p=ps[ps.length-1];
      /* an empty paragraph that starts a page or has a style is a page or
         heading about to be typed, and stays */
      if(p.list||p.lvl||p.pb||p.st||p.obj||p.tbl||p.nt||p.ph
         ||paraPlain(p.h).replace(/\u200b/g,'')) break;
      ps.pop();
    }
    return ps;
  }
  /* the box-wide list of an older deck, baked into the paragraphs of
     every page but `skip`, then gone */
  function parasMigrate(a,skip){
    if(!a) return;
    if(a.list&&listOf(a)) textPages(a).forEach(function(pg,n){
      if(n===skip) return;
      var ps=parasTrim(parasFrom(a,pg.t,pg.h));
      textPageSet(a,n,parasText(ps),parasPlain(ps,a)?'':parasHtml(ps));
    });
    delete a.list;delete a.lcol;delete a.lsz;delete a.lstart;
  }
  /* write one page's paragraphs (an editor's commit) */
  function parasStore(a,n,ps){
    parasMigrate(a,n||0);
    /* (a logbook's empty lines at its end stay, as a document's do: the
       caret is often on one) */
    if(!(typeof lbFlowIs==='function'&&lbFlowIs(a))) ps=parasTrim(ps);
    /* A label belongs to one thing. Enter at a heading's end or start
       copies its paragraph, label included, so the label stays on the first
       copy that has words in it. */
    var keep={};
    ps.forEach(function(p,i){
      if(!p.lbl) return;
      var full=!!paraPlain(p.h).trim(),k=keep[p.lbl];
      if(!k) keep[p.lbl]={i:i,full:full};
      else if(full&&!k.full) keep[p.lbl]={i:i,full:true};
    });
    ps.forEach(function(p,i){if(p.lbl&&keep[p.lbl].i!==i) delete p.lbl;});
    textPageSet(a,n||0,parasText(ps),parasPlain(ps,a)?'':parasHtml(ps));
    /* a list's markers have no place in a shape */
    if(ps.some(function(p){return p.list;})){delete a.arc;delete a.warp;}
  }
  /* change a box's paragraphs as a whole, every page: fn(p, i, page) */
  function parasEdit(a,fn){
    if(!a||a.k!=='text'||a.md) return false;
    var pages=textPages(a).map(function(pg){
      var ps=parasFrom(a,pg.t,pg.h);
      /* an empty box is one empty paragraph to put a marker on */
      return ps.length?ps:[paraNew({},'')];
    });
    parasMigrate(a,-1);
    var anyList=false;
    pages.forEach(function(ps,n){
      var moved=[];
      ps.forEach(function(p,i){
        var l0=p.list?p.lvl||0:null;
        fn(p,i,n);
        if(p.list&&(p.lvl||0)!==l0) moved.push([i,l0]);
      });
      moved.forEach(function(m){
        var i=m[0];
        paraLookTake(ps[i],m[1],function(l,ord){
          for(var d=1;d<ps.length;d++) for(var k=0;k<2;k++){
            var j=k?i+d:i-d,q=ps[j];
            if(q&&q.list&&(q.lvl||0)===l&&listIsOrdered(q.list)===ord
               &&!moved.some(function(x){return x[0]===j;})) return q;
          }
          return null;
        });
      });
      if(ps.some(function(p){return p.list;})) anyList=true;
      ps=parasTrim(ps);
      textPageSet(a,n,parasText(ps),parasPlain(ps,a)?'':parasHtml(ps));
    });
    if(anyList){delete a.arc;delete a.warp;}
    return true;
  }
  /* What each paragraph draws. A numbered run counts on at its level while
     the paragraphs at that level keep the same kind. A paragraph nearer
     the margin, or of a different kind (or none) at the same level, ends
     the run, and data-start begins a new one at that number. A paragraph
     whose start is the run's own keeps counting (Enter copies it). A
     paragraph with a start, after a plain one at its level that ended a run
     with that same start, takes that list up again, as Word does, so
     taking "6." out of a list that starts at 5 leaves the next one 6. `pos`
     is where the words start, in em of the box's type: the bullet gutter
     (1.7em) plus a step per level (1.5em for a marker, 1.25em for a
     number). A plain paragraph sits under the words of the level above.
     `first` is the number the run began at (a .pptx stores it as startAt). */
  function paraPos(l,k){
    if(k) return Math.round((1.7+l*(listIsOrdered(k)?1.25:1.5))*100)/100;
    return l?Math.round((1.7+1.5*(l-1))*100)/100:0;
  }
  /* Restart, continue, start at (Word's three). `all` is every paragraph's
     attributes in order; `at` is the index of the one the caret is in. The
     list is the run of numbered paragraphs at that level: deeper ones
     between them belong to it, anything nearer the margin, plain, or
     marked otherwise ends it. Returns {index: {ln, start, list?}} for the
     paragraphs to change, or null when there is nothing to do. */
  function listRunOf(all,at){
    var p=all[at];
    if(!p||!p.list||!listIsOrdered(p.list)) return null;
    var L=p.lvl||0,out=[at],i;
    function mine(q){return q.list===p.list&&(q.lvl||0)===L
      &&(q.ln||'')===(p.ln||'');}
    function over(q){return q.list&&(q.lvl||0)>L;}
    for(i=at-1;i>=0;i--){
      if(mine(all[i])) out.unshift(i); else if(!over(all[i])) break;}
    for(i=at+1;i<all.length;i++){
      if(mine(all[i])) out.push(i); else if(!over(all[i])) break;}
    return out;
  }
  function listRenumber(all,at,how,n,newId){
    var run=listRunOf(all,at);
    if(!run) return null;
    var p=all[at],L=p.lvl||0,set={};
    if(how==='continue'){
      /* the numbered paragraph at this level before the list */
      for(var i=run[0]-1;i>=0;i--){
        var q=all[i];
        if(!q.list||(q.lvl||0)!==L||!listIsOrdered(q.list)) continue;
        var prev=listRunOf(all,i),id=q.ln||newId;
        if(!q.ln) prev.forEach(function(k){set[k]={ln:id,start:all[k].start||0};});
        run.forEach(function(k){
          set[k]={ln:id,start:q.start||0,list:q.list};});
        return set;
      }
      return null;
    }
    /* from the caret's paragraph down, as Word's do; those above stay in
       the list they are in */
    run.filter(function(k){return k>=at;}).forEach(function(k){
      set[k]={ln:newId,start:(how==='at'&&n>1)?n:0};});
    return set;
  }
  function paraHang(l,k){
    if(!k) return 0;
    return l?(listIsOrdered(k)?1.25:1.5):1.7;
  }
  /* A line of a code block (data-st="pre"): its spaces, tabs and Enter are
     code's, and a run of these lines is one block. parasMarks says which
     are the first (1) and last (2). */
  function paraIsCode(e){
    return !!(e&&e.getAttribute)&&e.getAttribute('data-st')==='pre';
  }
  function parasCodeEdges(ps,mk){
    ps.forEach(function(p,i){
      if(p.st!=='pre') return;
      var up=ps[i-1],dn=ps[i+1];
      mk[i].pre=(up&&up.st==='pre'&&!p.pb?0:1)|(dn&&dn.st==='pre'&&!dn.pb?0:2);
    });
    return mk;
  }
  function parasMarks(ps){
    var runs=[],gone=[],byLn={};   /* each list's last number */
    return parasCodeEdges(ps,ps.map(function(p){
      var L=p.lvl||0;
      if(runs.length>L+1) runs.length=L+1;
      if(gone.length>L+1) gone.length=L+1;
      while(runs.length<L+1) runs.push(null);
      while(gone.length<L+1) gone.push(null);
      if(!p.list){
        if(runs[L]&&runs[L].n) gone[L]=runs[L];
        runs[L]=null;
        return {k:'',n:0,first:0,ord:false,pos:paraPos(L,'')};
      }
      var ord=listIsOrdered(p.list),r=runs[L],g=gone[L],n=0,run;
      var id=p.ln||'',was=id?byLn[L+'|'+id]:null;
      if(!ord) run={list:p.list,n:0,start:0,first:0};
      else if(r&&r.list===p.list&&(r.ln||'')===id
         &&(id||!p.start||p.start===r.start))
        run={list:p.list,n:r.n+1,start:r.start,first:r.first};
      /* a list taken up again by its name */
      else if(was) run={list:p.list,n:was.n+1,start:was.start,first:was.n+1};
      else if(!id&&!r&&p.start&&g&&!g.ln&&g.list===p.list&&g.start===p.start)
        run={list:p.list,n:g.n+1,start:p.start,first:g.n+1};
      else run={list:p.list,n:p.start||1,start:p.start||0,
        first:p.start||1};
      if(id){
        run.ln=id;byLn[L+'|'+id]=run;
        /* an item of the list begins its sub-lists again */
        for(var d=L+1;d<=PARA_LVL_MAX;d++) delete byLn[d+'|'+id];
      }
      runs[L]=run;gone[L]=null;n=run.n;
      var k=paraDrawKind(p.list,L);
      return {k:k,n:n,first:run.first,ord:ord,pos:paraPos(L,p.list),
        t:paraOwnMark(p,k,n)};
    }));
  }
  /* the marker each kind draws -- the browser's own shapes and counters,
     so a dot is the dot every list here has always had */
  /* (1) 2) 3) is deck.css's @counter-style jv-paren: a counter style
     counts with the paragraphs, where a ::marker's counter() did not) */
  var PARA_LST={bullet:'disc',circle:'circle',square:'square',
    dash:'"\u2013\u00a0"',arrow:'"\u25b8\u00a0"',check:'"\u2713\u00a0"',
    number:'decimal',paren:'jv-paren',alpha:'lower-alpha',
    'alpha-upper':'upper-alpha',roman:'lower-roman',
    'roman-upper':'upper-roman'};
  /* Puts each paragraph of `host` where it goes, wearing its marker. Only
     what changed is written, so running it on every structural keystroke
     costs a walk over the box's few paragraphs.
     A number is written only where counting on would not reach it. The
     paragraphs are siblings and the browser counts every one with a marker
     from the one before (1. 2. 3., as an <ol> did). Writing every
     paragraph's number would make one Enter near the top of a long list
     rewrite the style of every paragraph below it, so only a paragraph
     that begins a run, picks one up again, or follows a sub-list carries
     its number. */
  /* A marker is hung in the margin where the words begin at the left. Where
     they are centred, or at the right, it is in the line, or it would be
     left behind there. `box`: the box's words are; a point's own alignment
     beats it. */
  function paraInLine(p,box){return p.al?p.al==='c'||p.al==='r':!!box;}
  /* (in the line there is no margin for a distance of a point's own) */
  function paraCss(p,m,cnt,box){
    var css='',z=(p.list&&p.wz)||1,own=!!p.list&&(p.li!=null||p.lg!=null),
      inn=paraInLine(p,box);
    /* (distances are in the box's em; the paragraph's own is its words') */
    function em(v){return Math.round(v/z*1000)/1000+'em';}
    /* a box can say where each level's words start (--an-m0..8, from a
       .pptx's marL); the deck's own em ladder is the fallback */
    var pl=Math.min(PARA_LVL_MAX,Math.max(0,p.lvl|0));
    if(own&&!inn)
      css+='margin-left:'+(p.li!=null?em(p.li):'calc(var(--an-m'+pl+','
        +em(m.pos)+') - '+em(PARA_GAP)+')')+';padding-left:'
        +em(p.lg!=null?p.lg:PARA_GAP)+';';
    else if(m.pos) css+=p.list?'margin-left:var(--an-m'+pl+','+em(m.pos)+');'
      :'margin-left:var(--an-t'+pl+','+m.pos+'em);';
    /* a code block's first and last lines round its corners */
    if(m.pre&1) css+='margin-top:.6em;padding-top:.5em;'
      +'border-top-left-radius:.35em;border-top-right-radius:.35em;';
    if(m.pre&2) css+='margin-bottom:.6em;padding-bottom:.5em;'
      +'border-bottom-left-radius:.35em;border-bottom-right-radius:.35em;';
    /* its own spacing (paraLh: a single line is 1.2 of the type) */
    if(paraLh(p.lh)) css+='line-height:'+(Math.round(paraLh(p.lh)*120)/100)+';';
    if(paraPt(p.sb)!=null) css+='margin-top:'+paraPt(p.sb)+'pt;';
    else if(p.list&&p.lt!=null) css+='margin-top:'+em(p.lt)+';';
    if(paraPt(p.sa)!=null) css+='padding-bottom:'+paraPt(p.sa)+'pt;';
    /* the room a letter in the margin takes back */
    if(p.dc&&typeof lbDcCss==='function')
      css+=lbDcCss(p,p.fl!=null?p.fl:paraPlain(p.h));
    /* a table row's columns */
    if(p.tbl&&paraCw(p.cw))
      css+='grid-template-columns:'+paraCw(p.cw).split(',').map(function(x){
        return x+'fr';}).join(' ')+';';
    /* row height: "at least" lets the row grow to it; "exactly" fixes the
       height and keeps the cells' words inside it */
    var rh=p.tbl?paraRh(p.rh):'';
    if(rh) css+=rh.charAt(0)==='x'?'height:'+rh.slice(1)+'pt;grid-template-rows:minmax(0,1fr);'
      :'min-height:'+rh.slice(1)+'pt;';
    if(p.list){
      /* (a marker with a distance of its own ends where its text does: the
         browser's own shapes and numbers bring a space with them) */
      var mt=m.t||(own?paraMarkText(m.k,m.n):'');
      css+='list-style-type:'+(mt?'"'+mt+(own&&!inn?'':'\u00a0')+'"'
        :PARA_LST[m.k])+';';
      /* A number may sit inside the line, where a .pptx puts it: at its
         first-line offset (--an-i<level>) with the words after it. An
         outside "1." is wider than PowerPoint's hang and was drawn off the
         slide's edge. Unset, it is outside. */
      if(own&&!inn) css+='list-style-position:outside;text-indent:0;';
      else {
        /* (the box says what its points are, where one does not) */
        if(inn!==!!box||(inn&&m.ord))
          css+='list-style-position:'+(inn?'inside':'outside')+';';
        else if(m.ord) css+='list-style-position:var(--an-lsp,outside);';
        if(m.ord) css+='text-indent:var(--an-i'+pl+',0px);';
      }
      cnt.v++;
      if(m.ord&&m.n!==cnt.v){css+='counter-set:list-item '+m.n+';';cnt.v=m.n;}
      if(p.lc) css+='--an-lc:'+tokVal(p.lc)+';';
      if(p.ls) css+='--an-ls:'+p.ls+';';
      if(z!==1) css+='font-size:'+z+'em;';
      if(p.wc) css+='color:'+tokVal(p.wc)+';';
    }
    return css;
  }
  function paraDecorate(host){
    var els=[],ps=[];
    for(var c=host.firstElementChild;c;c=c.nextElementSibling)
      if(c.tagName==='P'){
        var at=paraAttrs(c);
        if(at.dc) at.fl=c.textContent;
        els.push(c);ps.push(at);
      }
    var mk=parasMarks(ps),cnt={v:0};
    els.forEach(function(e,i){
      var m=mk[i],css=paraCss(ps[i],m,cnt,host.__lsIn);
      /* (the space above a logbook's table is its first row's) */
      var tb=e.getAttribute('data-tbl'),up=tb&&els[i-1],
        cl=tb&&!(up&&up.nextElementSibling===e&&up.getAttribute('data-tbl')===tb)
          ?'an-p tbl-first':'an-p';
      if(e.className!==cl) e.className=cl;
      /* an equation's number, which its drawn formula shows (refEqPut) */
      var no=e.getAttribute('data-eqno');
      if(no) css+='--eqno:'+JSON.stringify(no)+';';
      if((e.getAttribute('style')||'')!==css){
        if(css) e.setAttribute('style',css); else e.removeAttribute('style');}
      var dk=m.k||'';
      if((e.getAttribute('data-k')||'')!==dk){
        if(dk) e.setAttribute('data-k',dk); else e.removeAttribute('data-k');}
      /* no spellcheck underlines under code */
      if(ps[i].st==='pre'){
        if(e.getAttribute('spellcheck')!=='false')
          e.setAttribute('spellcheck','false');
      } else if(e.hasAttribute('spellcheck')) e.removeAttribute('spellcheck');
    });
    host.__jvN=host.childNodes.length;
  }
  /* A paragraph's words as drawn. An empty one holds the browser's
     placeholder <br>, and so does one that ends in a line break, because
     the parse takes a block's last <br> as that placeholder (paraParse).
     Without a <br> put back at the end, a trailing break (a .pptx's
     <a:br/> before its end, or Shift+Enter) would draw no line. */
  function paraDrawH(h){
    if(!h) return '<br>';
    return /<br>(?:<\/[a-z0-9]+>)*$/i.test(h)?h+'<br>':h;
  }
  /* The one drawer: the paragraphs as one piece of markup, already wearing
     what paraDecorate would give them. One parse for the box, rather than
     one per paragraph. */
  function parasDraw(host,ps){
    if(host.firstElementChild){
      ps.forEach(function(p){
        var e=document.createElement('p');
        paraAttrsSet(e,p);
        e.innerHTML=paraDrawH(p.h);
        host.appendChild(e);
      });
      paraDecorate(host);
      tfxRuns(host);hlsRuns(host);
      return;
    }
    var mk=parasMarks(ps),cnt={v:0},out='';
    ps.forEach(function(p,i){
      var m=mk[i],css=paraCss(p,m,cnt,host.__lsIn),o=paraOpen(p);
      out+=o.slice(0,-1)+' class="an-p"'
        +(css?' style="'+css.replace(/&/g,'&amp;').replace(/"/g,'&quot;')+'"':'')
        +(m.k?' data-k="'+m.k+'"':'')+'>'+paraDrawH(p.h)+'</p>';
    });
    host.insertAdjacentHTML('beforeend',out);
    host.__jvN=host.childNodes.length;
    if(out.indexOf('data-tfx')>=0) tfxRuns(host);
    if(out.indexOf('data-hs')>=0) hlsRuns(host);
  }
  /* a marker of the point's own: its symbol, or its number in its words */
  function paraOwnMark(p,k,n){
    if(!listIsOrdered(p.list)) return p.lm||'';
    return p.lf?p.lf.replace('#',paraMarkText(k,n).slice(0,-1)):'';
  }
  /* The marker as a character: what a paragraph's ::marker shows, for a
     surface that draws only words (the strip) */
  var PARA_CH={bullet:'\u2022',circle:'\u25e6',square:'\u25aa',dash:'\u2013',
    arrow:'\u25b8',check:'\u2713'};
  function paraMarkText(k,n){
    if(PARA_CH[k]) return PARA_CH[k];
    var v=String(n),x=n;
    if(k==='alpha'||k==='alpha-upper'){
      v='';
      while(x>0){x--;v=String.fromCharCode(97+x%26)+v;x=Math.floor(x/26);}
    } else if(k==='roman'||k==='roman-upper'){
      v='';
      [[1000,'m'],[900,'cm'],[500,'d'],[400,'cd'],[100,'c'],[90,'xc'],
       [50,'l'],[40,'xl'],[10,'x'],[9,'ix'],[5,'v'],[4,'iv'],[1,'i']]
        .forEach(function(r){while(x>=r[0]){v+=r[1];x-=r[0];}});
    }
    if(/-upper$/.test(k)) v=v.toUpperCase();
    return v+(k==='paren'?')':'.');
  }
  /* how far in a point's marker ends, in em of its box's type: as far as it
     says, or just short of where the words of its level start */
  function paraMarkEnd(p,a){
    var l=p.lvl||0,m=a&&a.mar;
    return p.li!=null?p.li:(m&&+m[l]>=0?+m[l]/(+a.size||2.6)
      :paraPos(l,p.list))-PARA_GAP;
  }
  /* a canvas to measure words with, where there is a page to make one in */
  var textPen=null;
  function textCan(){
    if(!textPen&&typeof document!=='undefined')
      textPen=document.createElement('canvas').getContext('2d');
    return textPen;
  }
  /* how wide a few characters are, in em of their size */
  function textEm(t,font){
    if(!textCan()) return 0.55*Array.from(t).length;
    textPen.font='100px '+(fontCss(font)||'sans-serif');
    return textPen.measureText(t).width/100;
  }
  /* A box as lines of words, each wearing its marker and set in by its
     level. This is what the strip's thumbnail draws: one text node, since
     building a <p> per paragraph made every list box of every thumbnail
     sanitise, parse and lay out again as the strip scrolled. */
  /* The same lines as nodes, for a box some of whose words have effects of
     their own or a highlight: those words go in spans that carry them */
  function parasLinesFx(t,ps){
    var mk=parasMarks(ps);
    t.textContent='';
    function put(host,s){if(s) host.appendChild(document.createTextNode(s));}
    ps.forEach(function(p,i){
      var m=mk[i],at=m.pos-paraHang(p.lvl||0,p.list);
      var pad=new Array(Math.max(0,Math.round(at))+1).join('\u2003');
      put(t,(i?'\n':'')+pad
        +(p.list?(m.t||paraMarkText(m.k,m.n))+'\u00a0':''));
      var tp=document.createElement('template');tp.innerHTML=p.h||'';
      (function walk(n,host){
        [].forEach.call(n.childNodes,function(c){
          if(c.nodeType===3){put(host,c.nodeValue);return;}
          if(c.nodeType!==1) return;
          if(c.tagName==='BR'){put(host,'\n'+pad+(p.list?'\u2003':''));return;}
          if(c.hasAttribute('data-tfx')||c.hasAttribute('data-hl')){
            var sp=document.createElement('span'),hl=hlsGet(c);
            if(c.hasAttribute('data-tfx'))
              sp.setAttribute('data-tfx',c.getAttribute('data-tfx'));
            if(hl) hlsPut(sp,hl);
            host.appendChild(sp);walk(c,sp);return;
          }
          walk(c,host);
        });
      })(tp.content,t);
    });
    tfxRuns(t);hlsRuns(t);
  }
  function parasLines(ps){
    var mk=parasMarks(ps);
    return ps.map(function(p,i){
      var m=mk[i],at=m.pos-paraHang(p.lvl||0,p.list);
      var pad=new Array(Math.max(0,Math.round(at))+1).join('\u2003');
      var lead=p.list?(m.t||paraMarkText(m.k,m.n))+'\u00a0':'';
      return pad+lead+paraPlain(p.h).replace(/\n/g,'\n'+pad
        +(p.list?'\u2003':''));
    }).join('\n');
  }
  /* the box as a whole, for the controls that show a state: the kind
     every paragraph with words shares, or '' */
  function boxListKind(a){
    if(!a||a.k!=='text'||a.md) return '';
    var ps=parasOf(a,0),full=ps.filter(function(p){
      return paraPlain(p.h).trim();});
    if(!full.length) full=ps;
    if(!full.length||!full.every(function(p){return p.list;})) return '';
    var fam=listIsOrdered(full[0].list);
    return full.every(function(p){return listIsOrdered(p.list)===fam;})
      ?paraDrawKind(full[0].list,full[0].lvl):'';
  }
  /* any marker or level at all -- a box that is more than its lines */
  function boxHasList(a){
    if(!a||a.k!=='text'||a.md) return false;
    if(listOf(a)) return true;
    if(!a.html) return false;
    return parasOf(a,0).some(function(p){return p.list||p.lvl;});
  }
  /* New words for a box whose paragraphs keep their markers and levels:
     one line per paragraph (find and replace, the style table). a.text has
     a line for every paragraph and for every line break inside one
     (Shift+Enter), so lines are handed out by how many each paragraph has.
     A break stays a break inside its bullet. A paragraph whose words did
     not change keeps its formatting too. */
  function parasReplaceText(a,v){
    v=String(v||'');
    var ps=parasOf(a,0),lines=v.split('\n');
    var marked=ps.some(function(p){return p.list||p.lvl;});
    if(marked||a.html){
      var has=ps.map(function(p){return paraPlain(p.h).split('\n');});
      var total=has.reduce(function(n,l){return n+l.length;},0);
      if(ps.length&&total===lines.length){
        var k=0;
        parasStore(a,0,ps.map(function(p,i){
          var mine=lines.slice(k,k+has[i].length);k+=has[i].length;
          if(mine.join('\n')===has[i].join('\n')) return p;
          return paraNew(p,mine.map(esc).join(p.h.indexOf('<br')>=0?'<br>':'\n'));
        }));
        return;
      }
    }
    var same=ps.length&&ps.every(function(p){return paraKey(p)===paraKey(ps[0]);});
    if(marked&&same){
      parasStore(a,0,lines.map(function(l){return paraNew(ps[0],esc(l));}));
      return;
    }
    parasMigrate(a,0);
    a.text=v;delete a.html;
  }
  /* Replaces a run of words and keeps their look. Characters
     start..start+len of page n's plain text (as parasText counts them, a
     <br> being one "\n", the edge between two cells a tab, words tracked as
     deleted none) are found across the paragraph's text nodes. The
     replacement goes into the node holding the first of them, so it wears
     that word's look as in Word, and the rest of the run is removed from
     the nodes after it. A match that crosses a paragraph, or a replacement
     containing a line break, falls back to a plain-text rebuild; one that
     crosses into another cell is left alone. */
  function paraReplaceRange(a,n,start,len,rep){
    n=n||0;rep=String(rep==null?'':rep);
    var pg=textPage(a,n),t=pg.t;
    var whole=t.slice(0,start)+rep+t.slice(start+len);
    function plainly(){
      if(!n) parasReplaceText(a,whole); else textPageSet(a,n,whole,'');
    }
    if(a.md||!len||rep.indexOf('\n')>=0) return plainly();
    var ps=parasOf(a,n);
    if(!ps.length||parasText(ps)!==t) return plainly();
    var off=0,i=0;
    for(;i<ps.length;i++){
      var L=paraPlain(ps[i].h).length;
      if(start>=off&&start+len<=off+L) break;
      off+=L+1;
    }
    if(i>=ps.length) return plainly();
    var tpl=document.createElement('template');tpl.innerHTML=ps[i].h;
    var s0=start-off,e0=s0+len,pos=0,done=false,nodes=[],cut=false;
    var w=document.createTreeWalker(tpl.content,
      NodeFilter.SHOW_TEXT|NodeFilter.SHOW_ELEMENT);
    while(w.nextNode()) nodes.push(w.currentNode);
    function gone(nd){
      var e=nd.parentNode;
      return !!(e&&e.closest&&e.closest('del'));
    }
    /* where the edge between two cells is, before anything is written */
    nodes.forEach(function(nd){
      if(nd.nodeType===1&&paraCellGap(nd)){
        if(pos>=s0&&pos<e0) cut=true;
        pos++;
      } else if((nd.nodeType===3||nd.tagName==='BR')&&!gone(nd))
        pos+=nd.nodeType===3?nd.data.length:1;
    });
    if(cut) return;
    pos=0;
    nodes.forEach(function(nd){
      var br=nd.nodeType===1&&nd.tagName==='BR';
      if(nd.nodeType===1&&!br){if(paraCellGap(nd)) pos++;return;}
      if(gone(nd)) return;
      var L=br?1:nd.data.length,a0=pos,b0=pos+L;pos=b0;
      if(b0<=s0||a0>=e0) return;
      if(br){
        if(!done){nd.parentNode.insertBefore(document.createTextNode(rep),nd);
          done=true;}
        nd.parentNode.removeChild(nd);
        return;
      }
      var cs=Math.max(s0,a0)-a0,ce=Math.min(e0,b0)-a0;
      nd.data=nd.data.slice(0,cs)+(done?'':rep)+nd.data.slice(ce);
      done=true;
    });
    if(!done) return plainly();
    /* a run emptied by the replacement leaves no empty <b></b> behind */
    [].slice.call(tpl.content.querySelectorAll('*')).reverse().forEach(
      function(el){
        if(el.tagName==='BR'||el.tagName==='IMG'
           ||el.hasAttribute('data-td')) return;
        if(!el.textContent&&!el.querySelector('br,img'))
          el.parentNode.removeChild(el);
      });
    ps[i].h=tpl.innerHTML;
    parasStore(a,n,ps);
  }
  /* ---- The paragraphs of the box being typed in ----
     The editor is a block of the same <p>s (parasDraw), so the browser
     makes a paragraph per Enter, and Enter copies the paragraph's own
     attributes: its level and marker carry on, as in PowerPoint. */
  function paraEls(el){
    var o=[];
    for(var c=el.firstElementChild;c;c=c.nextElementSibling)
      if(c.tagName==='P') o.push(c);
    return o;
  }
  /* is `el` already exactly these paragraphs, as parasDraw would make
     them? (its own attributes and words; what paraDecorate draws aside) */
  var PARA_OWN=/^(class|style|data-k|data-lvl|data-list|data-start|data-ln|data-lc|data-ls|data-lm|data-lf|data-li|data-lg|data-lt|data-wz|data-wc|data-st|data-al|data-pb|data-cont|data-kn|data-kl|data-nw|data-nl|data-ph|data-dc|data-emp|data-pbe|data-tbl|data-cw|data-th|data-ts|data-tb|data-rh|data-rc|data-rsp|data-eqn|spellcheck)$/;
  function paraSame(el,ps){
    var i=0;
    for(var c=el.firstChild;c;c=c.nextSibling,i++){
      if(c.nodeType!==1||c.tagName!=='P'||i>=ps.length) return false;
      for(var k=0;k<c.attributes.length;k++)
        if(!PARA_OWN.test(c.attributes[k].name)) return false;
      if(paraKey(paraAttrs(c))!==paraKey(ps[i])
         ||(ps[i].tbl?tdBare(c.innerHTML)!==tdBare(ps[i].h)
            :c.innerHTML!==(ps[i].h||'<br>'))) return false;
    }
    return i===ps.length;
  }
  /* a row's cells without what lbTblDress draws on them */
  function tdBare(h){
    return String(h||'').replace(/(<span data-t[dp]="1"[^>]*?) style="[^"]*"/g,'$1');
  }
  /* the paragraph (a <p> of the editor) a boundary point is in */
  function paraAt(el,n,off){
    if(!n||!el.contains(n)) return null;
    if(n===el){
      var k=el.childNodes; if(!k.length) return null;
      n=k[Math.min(off,k.length-1)];
    }
    while(n&&n.parentNode!==el) n=n.parentNode;
    return (n&&n.nodeType===1&&n.tagName==='P')?n:null;
  }
  /* Two lines joined by the browser (a key at a line's edge, words
     highlighted across one deleted, cut or written over): on the words it
     moves it writes the look their own line gave them, so a heading's stay
     large in a plain line, and a line joined to a heading is larger still.
     Called with what is to go, `r`, before that; what it returns, called
     after, takes off every look neither line's words had. And where whole
     lines are deleted (`del`), the line they ran up to stays what it was:
     the browser would give a heading the style of the line above it. So
     does one line whose every word goes, which the browser makes anew from
     the line above when it ends in an atom (a note's mark, a citation). */
  function paraJoinLook(el,r,del){
    if(!r||r.collapsed) return null;
    var a=paraAt(el,r.startContainer,r.startOffset),
      b=paraAt(el,r.endContainer,r.endOffset),had={},stays=null;
    if(!a||!b) return null;
    if(a===b){
      if(a.hasAttribute('data-tbl')||a.hasAttribute('data-obj')
         ||!paraAtStart(a,r.startContainer,r.startOffset)
         ||!paraAtEnd(a,r.endContainer,r.endOffset)) return null;
      stays=paraAttrs(a);
    }
    /* the marks the one line has none of: the browser would keep a
       heading's weight as bold on the words that take its place */
    var plain=a===b?['b,strong','i,em','u','s,strike','font'].filter(
      function(q){return !a.querySelector(q);}).join(','):'';
    var before=a.previousElementSibling,after=b.nextElementSibling;
    if(a!==b&&del&&paraAtStart(a,r.startContainer,r.startOffset)
       &&!/ data-(tbl|obj|nt)=/.test(b.cloneNode(false).outerHTML)){
      stays=paraAttrs(b);
      /* (a page broken before the lines is still broken there) */
      if(a.getAttribute('data-pb')==='1') stays.pb=1;
    }
    function each(p,fn){
      $$('[style]',p).forEach(function(n){
        if(n.nodeName==='LB-GAP'||n.closest('[contenteditable="false"]')) return;
        [].slice.call(n.style).forEach(function(k){
          fn(n,k,k+':'+n.style.getPropertyValue(k));});
      });
    }
    [a,b].forEach(function(p){each(p,function(n,k,v){had[v]=1;});});
    return function(){
      /* (a line taken away whole leaves the words typed over it bare) */
      if(a===b){
        if(a.parentNode===el) return;
        paraNormalize(el);
      }
      var p=before?before.nextElementSibling:el.firstElementChild;
      if(stays&&p&&p.tagName==='P'&&p.nextElementSibling===after
         &&(a===b||!paraEmpty(p))&&!p.hasAttribute('data-tbl'))
        paraAttrsSet(p,stays);
      if(p&&p!==after&&plain) $$(plain,p).forEach(function(n){
        while(n.firstChild) n.parentNode.insertBefore(n.firstChild,n);
        n.parentNode.removeChild(n);
      });
      for(;p&&p!==after;p=p.nextElementSibling)
        each(p,function(n,k,v){
          if(had[v]) return;
          n.style.removeProperty(k);
          if(n.getAttribute('style')) return;
          n.removeAttribute('style');
          if(n.nodeName!=='SPAN'||n.attributes.length||!n.parentNode) return;
          while(n.firstChild) n.parentNode.insertBefore(n.firstChild,n);
          n.parentNode.removeChild(n);
        });
    };
  }
  /* the words highlighted, deleted by the browser (`del`: that is all, with
     nothing to go in their place) */
  function paraDelSel(el,del){
    var s=window.getSelection(),
      look=s&&s.rangeCount?paraJoinLook(el,s.getRangeAt(0),del):null,
      did=document.execCommand('delete',false,null);
    if(look) look();
    return did;
  }
  /* A triple click's line, held to its own paragraph. The browser's runs
     on to the start of the next one, so what is typed over it, or Delete,
     would take that paragraph's break and join the two. */
  function paraLineOnly(el){
    var s=window.getSelection();
    if(!s||!s.rangeCount||s.isCollapsed) return;
    var r=s.getRangeAt(0),p0=paraAt(el,r.startContainer,r.startOffset),
      p1=paraAt(el,r.endContainer,r.endOffset);
    if(!p0||!p1||p0===p1||!paraAtStart(p1,r.endContainer,r.endOffset))
      return;
    var q=p1.previousSibling;
    while(q&&q.nodeType!==1) q=q.previousSibling;
    if(!q) return;
    var last=q.lastChild;
    var r2=r.cloneRange();
    if(last&&last.nodeName==='BR') r2.setEndBefore(last);
    else r2.setEnd(q,q.childNodes.length);
    if(r2.collapsed) return;
    s.removeAllRanges();s.addRange(r2);
  }
  /* nothing but empty markup between the paragraph's start and (n,off) */
  function paraAtStart(p,n,off){
    var r=document.createRange();
    try{r.setStart(p,0);r.setEnd(n,off);}catch(e){return false;}
    return r.toString().replace(/\u200b/g,'')==='';
  }
  /* nothing but empty markup, or a line's placeholder, after (n,off) */
  function paraAtEnd(p,n,off){
    var r=document.createRange();
    try{r.setStart(n,off);r.setEnd(p,p.childNodes.length);}
    catch(e){return false;}
    /* (an atom the place is inside of comes with it as an empty shell) */
    return r.toString().replace(/\u200b/g,'')===''
      &&![].some.call(r.cloneContents().querySelectorAll(
        'img,[contenteditable="false"]'),function(e){
          return e.nodeName==='IMG'||!!e.textContent;});
  }
  function paraEmpty(p){
    return !String(p.textContent||'').replace(/\u200b/g,'');
  }
  /* a line of code in by a tab, or out by one (or by up to four spaces),
     in its own words: the live caret moves with the characters */
  function codeIndent(p,out){
    var w=document.createTreeWalker(p,NodeFilter.SHOW_TEXT),t=w.nextNode();
    while(t&&!t.nodeValue) t=w.nextNode();
    if(!out){
      /* a logbook's code is indented with spaces, as it is copied */
      var tab=paraIsCode(p)?'    ':'\t';
      if(t) t.insertData(0,tab);
      else p.insertBefore(document.createTextNode(tab),p.firstChild);
      return;
    }
    if(!t) return;
    var m=/^(\t| {1,4})/.exec(t.nodeValue);
    if(m) t.deleteData(0,m[0].length);
  }
  /* Enter in a code block continues the block, indented like the line it
     ends (one step further after a line ending in ":", "{", "(" or "["). On
     a second empty line at the block's end it leaves the block, removing
     the two empty lines. In a logbook's text, a line that is ``` (and a
     language) starts a block, and ``` inside a block ends it. Returns true
     when the key was handled. */
  function paraCodeEnter(el,p){
    var s=window.getSelection();
    if(!s||!s.rangeCount||!s.isCollapsed) return false;
    var txt=String(p.textContent||'').replace(/[\u200b]/g,'');
    var fence=/^\s*```+[ \t]*[A-Za-z0-9_+#.-]*\s*$/.test(txt);
    function bare(q){while(q.firstChild) q.removeChild(q.firstChild);
      q.appendChild(document.createElement('br'));}
    function caretIn(q){
      var r=document.createRange();r.setStart(q,0);r.collapse(true);
      s.removeAllRanges();s.addRange(r);}
    function done(){
      paraDecorate(el);
      if(el.__jvSoon) el.__jvSoon();
      return true;
    }
    if(!paraIsCode(p)){
      if(!fence||!el.classList.contains('lb-tx')||p.hasAttribute('data-tbl'))
        return false;
      edOp(el,function(){
        bare(p);
        paraAttrsSet(p,paraNew({st:'pre',pb:p.getAttribute('data-pb')==='1'}));
        caretIn(p);
      });
      return done();
    }
    var up=p.previousElementSibling,dn=p.nextElementSibling;
    var twice=!txt.trim()&&paraIsCode(up)&&!paraIsCode(dn)
      &&!String(up.textContent||'').trim();
    if(fence||twice){
      edOp(el,function(){
        if(twice) up.parentNode.removeChild(up);
        bare(p);
        paraAttrsSet(p,paraNew());
        caretIn(p);
      });
      return done();
    }
    var r=s.getRangeAt(0),head=document.createRange();
    head.setStart(p,0);head.setEnd(r.startContainer,r.startOffset);
    var before=head.toString().replace(/[\u200b]/g,'').replace(/\u00a0/g,' ');
    var ind=(/^[ \t]*/.exec(before)||[''])[0];
    if(/[:{(\[]\s*$/.test(before)) ind+='    ';
    edOp(el,function(){
      document.execCommand('insertParagraph');
      if(ind) document.execCommand('insertText',false,ind);
    });
    return done();
  }
  /* every paragraph the selection touches, first to last whichever way it
     was dragged (a range runs start to end), or the caret's one. A drag
     that ends at the very start of a paragraph does not include it. */
  function paraTouched(el,look){
    /* a command puts stray words into paragraphs first; a look (the
       buttons' state, as the caret moves) changes nothing */
    if(!look) paraNormalize(el);
    var s=window.getSelection();
    if(!s||!s.rangeCount) return [];
    var r=s.getRangeAt(0);
    if(!el.contains(r.startContainer)||!el.contains(r.endContainer)) return [];
    var a=paraAt(el,r.startContainer,r.startOffset),
        b=paraAt(el,r.endContainer,r.endOffset);
    if(!a||!b) return [];
    if(a===b) return [a];
    /* from the first to the last, walking only the paragraphs between
       them: the buttons ask this on every caret move, and a box's other
       paragraphs are none of their business */
    var out=[];
    for(var c=a;c;c=c.nextElementSibling){
      if(c.tagName==='P') out.push(c);
      if(c===b) break;
    }
    if(out[out.length-1]!==b) return [a];
    if(!r.collapsed&&paraAtStart(b,r.endContainer,r.endOffset)) out.pop();
    return out;
  }
  /* where the selection is, and back -- by node, so the text nodes a
     step moves keep the caret */
  function edSel(el){
    var s=window.getSelection();
    if(!s||!s.rangeCount) return null;
    var r=s.getRangeAt(0);
    if(!el.contains(r.startContainer)) return null;
    return {sc:r.startContainer,so:r.startOffset,ec:r.endContainer,
      eo:r.endOffset};
  }
  function edSelPut(x){
    if(!x) return;
    try{
      var r=document.createRange();
      r.setStart(x.sc,x.so);r.setEnd(x.ec,x.eo);
      var s=window.getSelection();s.removeAllRanges();s.addRange(r);
    }catch(e){}
  }
  /* A step can leave the caret between two paragraphs (the one it was in
     went), where what is typed next would be in none. It goes in the one
     after, or the end of the last; in a table's row, its first cell. */
  function edSelIn(el){
    var s=window.getSelection();
    if(!s||!s.rangeCount||!s.isCollapsed) return;
    var ps=el.children,n=ps.length,i=s.anchorOffset,r=document.createRange(),
      at=s.anchorNode;
    /* (between two cells of a row: the cell a deleted column's gave way to) */
    if(at.parentNode===el&&at.hasAttribute&&at.hasAttribute('data-tbl')
       &&at.children.length){
      r.selectNodeContents(at.children[Math.min(i,at.children.length-1)]);
      r.collapse(true);s.removeAllRanges();s.addRange(r);
      return;
    }
    if(at!==el) return;
    if(!n||ps[0].nodeName!=='P') return;
    var p=ps[Math.min(i,n-1)],td=p.querySelector(':scope>span[data-td]');
    r.selectNodeContents(td||p);r.collapse(i<n);
    s.removeAllRanges();s.addRange(r);
  }
  /* ...and by letters counted from the start of the words. A command that
     changes only the look (bold or a colour from the ribbon) leaves them
     as they were, while the nodes it made, which held the selection, are
     gone once it is undone. */
  function edSelTxt(el){
    var s=window.getSelection();
    if(!s||!s.rangeCount) return null;
    var r=s.getRangeAt(0);
    if(!el.contains(r.startContainer)||!el.contains(r.endContainer)) return null;
    function at(c,o){
      var g=document.createRange();g.selectNodeContents(el);g.setEnd(c,o);
      return g.toString().length;
    }
    return {a:at(r.startContainer,r.startOffset),b:at(r.endContainer,r.endOffset)};
  }
  function edSelTxtPut(el,x){
    var w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT),t,n=0,last=null;
    var sa=null,sb=null;
    while((t=w.nextNode())){
      var L=t.nodeValue.length;
      if(!sa&&x.a<n+L) sa=[t,x.a-n];
      if(!sb&&x.b<=n+L) sb=[t,x.b-n];
      if(sa&&sb) break;
      n+=L;last=t;
    }
    if(last&&!sb) sb=[last,last.nodeValue.length];
    if(x.a===x.b||!sa) sa=sb;
    if(!sa) return;
    try{
      var r=document.createRange();
      r.setStart(sa[0],sa[1]);r.setEnd(sb[0],sb[1]);
      var s=window.getSelection();s.removeAllRanges();s.addRange(r);
    }catch(e){}
  }
  /* Everything in a <p>. Words typed into an empty editor, a <div> line
     or a list that arrived some other way are taken into paragraphs of
     their own, nodes and caret kept. */
  /* a note's embed or notes list stands for a line of its own, a box the
     browser would not keep inside a <p> (see jnBoxHtml, 59f2) */
  function paraBoxLine(n){
    return n.nodeType===1&&n.tagName==='DIV'&&!!n.classList
      &&(n.classList.contains('jn-emb')||n.classList.contains('jn-nq'));
  }
  function paraNormalize(el){
    var bad=false,c;
    for(c=el.firstChild;c;c=c.nextSibling){
      if(c.nodeType===1&&c.tagName==='P') continue;
      if(paraBoxLine(c)) continue;
      if(c.nodeType===3&&!c.nodeValue) continue;
      bad=true;break;
    }
    if(!bad){
      if(!el.firstChild&&el.isContentEditable){
        var e0=document.createElement('p');
        e0.appendChild(document.createElement('br'));
        el.appendChild(e0);
        edSelPut({sc:e0,so:0,ec:e0,eo:0});
        paraDecorate(el);
      }
      return false;
    }
    var sv=edSel(el),run=null,prev=null;
    [].slice.call(el.childNodes).forEach(function(n){
      if(n.nodeType===1&&n.tagName==='P'){run=null;prev=n;return;}
      if(paraBoxLine(n)){run=null;return;}
      if(n.nodeType===3&&!n.nodeValue) return;
      if(n.nodeType===1&&(n.tagName==='UL'||n.tagName==='OL')){
        var f=document.createElement('div');
        parasDraw(f,parasParse(sanitizeRich(n.outerHTML).html,null));
        var last=null;
        while(f.firstChild){last=f.firstChild;el.insertBefore(last,n);}
        el.removeChild(n);run=null;prev=last;return;
      }
      if(n.nodeType===1&&PARA_BLOCK.test(n.tagName)){
        /* a line the browser made a block of: a paragraph like the one
           before it, as an Enter there would have made */
        var p=prev?prev.cloneNode(false):document.createElement('p');
        el.insertBefore(p,n);
        while(n.firstChild) p.appendChild(n.firstChild);
        el.removeChild(n);
        if(!p.firstChild) p.appendChild(document.createElement('br'));
        run=null;prev=p;return;
      }
      if(!run){
        run=prev?prev.cloneNode(false):document.createElement('p');
        el.insertBefore(run,n);prev=run;
      }
      run.appendChild(n);
    });
    edSelPut(sv);
    paraDecorate(el);
    return true;
  }
  /* what a paste brings, as words and structure only: no colour of its
     own, nothing a page carries besides its text (Word's <style> block,
     a <meta>) */
  /* Words copied out of Junoview keep their look. Our copies are marked
     (copyParas); marked words go through the editor's own allow-list
     (sanitizeRich: word colours, sizes, typefaces, highlights, word
     styles), whereas anyone else's lose their colours and sizes for the
     page's. Returns the words of the marked block, or '' when unmarked,
     without a link to a slide that is not here. */
  function pasteOurs(html){
    if(!/data-jv-copy="1"/.test(String(html||''))) return '';
    var t=document.createElement('template');t.innerHTML=String(html);
    var box=t.content.querySelector('[data-jv-copy="1"]');
    if(!box) return '';
    var w=[sanitizeRich(box.innerHTML).html];
    linksHere(w,null,pres.slides);
    return w[0];
  }
  /* ---- What copied words point at ----
     A mark in the words names something kept elsewhere in their file: a
     citation its source, {{a value}} what it says, a footnote and an
     endnote their words. The copy carries those too, in the clipboard's own
     markup, and a paste puts in the ones its file does not have. */
  function copyNeeds(ps){
    var h=ps.map(function(p){return p.h;}).join('\n'),n=marksNeed(h)||{};
    function put(k,id,v){if(v){n[k]=n[k]||{};n[k][id]=v;}}
    function marks(at,fn){
      var re=new RegExp('<sup[^>]*\\b'+at+'="([\\w-]+)"','g'),m;
      while((m=re.exec(h))) fn(m[1]);
    }
    if(isLogbook()){
      marks('data-fn',function(id){put('fn',id,lbFnText(id));});
      marks('data-en',function(id){put('en',id,lbEnWords(id));});
    }
    return Object.keys(n).length?n:null;
  }
  /* the sources and values `t` names, null for none: words, or objects
     and slides copied (their pictures' data left out) */
  function marksNeed(t){
    var n={},lib=bibLib();
    function put(k,id,v){if(v){n[k]=n[k]||{};n[k][id]=v;}}
    if(typeof t!=='string') t=JSON.stringify(t,function(k,v){
      return k==='src'||k==='emb'?undefined:v;})||'';
    citeKeysIn(t).forEach(function(k){put('bib',k,lib[k]);});
    t.replace(new RegExp(VAL_RE.source,'g'),function(all,nm){
      put('vals',nm,(valGet(nm)||{}).v);return all;});
    return Object.keys(n).length?n:null;
  }
  /* ...read back off the clipboard, every part checked */
  function needsRead(html){
    if(!/data-jv-need=/.test(String(html||''))) return null;
    var t=document.createElement('template'),o,out={};
    t.innerHTML=String(html);
    var box=t.content.querySelector('[data-jv-copy="1"]');
    try{o=JSON.parse(box.getAttribute('data-jv-need'));}catch(e){return null;}
    if(!o||typeof o!=='object') return null;
    function each(k,ok,read){
      var m=o[k];
      if(m&&typeof m==='object') Object.keys(m).slice(0,2000).forEach(
        function(id){
          var v=ok.test(id)?read(m[id]):null;
          if(v){out[k]=out[k]||{};out[k][id]=v;}
        });
    }
    function words(v){return typeof v==='string'?v:'';}
    each('bib',/^[^\s;,\]{}]{1,120}$/,function(v){
      var e={};
      if(!v||typeof v!=='object') return null;
      Object.keys(v).forEach(function(f){
        if(/^[A-Za-z_-]{1,40}$/.test(f)&&typeof v[f]==='string') e[f]=v[f];});
      return Object.keys(e).length?e:null;
    });
    each('vals',new RegExp('^'+VAL_NAME+'$'),valSay);
    each('fn',/^[\w-]{1,40}$/,words);
    each('en',/^[\w-]{1,40}$/,words);
    return out;
  }
  /* the sources and values `n` has and this file has not, put in it. What
     comes back puts them in and takes them out again, for the undo step */
  function needsPut(n){
    var lib=bibLib(),bib={},vals=[],of=pres;
    Object.keys((n&&n.bib)||{}).forEach(function(k){
      if(!lib[k]) bib[k]=n.bib[k];});
    Object.keys((n&&n.vals)||{}).forEach(function(k){
      if(!valGet(k)&&valList().length+vals.length<VAL_MOST)
        vals.push({n:k,v:n.vals[k]});});
    if(!Object.keys(bib).length&&!vals.length) return null;
    function put(on){
      if(pres!==of) return;
      Object.keys(bib).forEach(function(k){
        if(on) bibOf()[k]=deep(bib[k]); else delete bibOf()[k];});
      var left=valList().filter(function(x){
        return !vals.some(function(v){return v.n===x.n;});});
      if(on) left=left.concat(deep(vals));
      if(left.length) pres.vals=left; else delete pres.vals;
      if(typeof citePaneSync==='function') citePaneSync();
    }
    put(true);
    return put;
  }
  /* the words of the notes whose marks are in `ps`, in a logbook. A
     footnote copied within its file is a note of its own */
  function needsNotes(n,ps){
    Object.keys((n&&n.fn)||{}).forEach(function(id,i){
      var to=id;
      if(lbFnMarked(id)){
        to='n'+Date.now().toString(36)+'p'+i;
        ps.forEach(function(p){
          p.h=p.h.split('data-fn="'+id+'"').join('data-fn="'+to+'"');});
      }
      lbFnStore()[to]={t:n.fn[id]};
    });
    var en=Object.keys((n&&n.en)||{}).filter(function(id){
      return !lbEnFind(id,true)&&!ps.some(function(p){
        return p.st==='en'&&p.h.indexOf('data-en="'+id+'"')>=0;});});
    if(en.length) ps.after=function(tx){
      lbEnTake(tx,en.map(function(id){return [id,n.en[id]];}));};
  }
  function pasteClean(html){
    var ours=pasteOurs(html);
    if(ours) return ours;
    var t=document.createElement('template');t.innerHTML=String(html||'');
    $$('style,script,meta,title,head,link,xml',t.content).forEach(function(n){
      n.remove();});
    pasteWordLists(t.content);
    pasteStyles(t.content);
    pasteLooks(t.content);
    $$('[style],[color]',t.content).forEach(function(n){
      n.removeAttribute('style');n.removeAttribute('color');});
    return sanitizeRich(t.innerHTML).html;
  }
  /* Word copies a list as ordinary paragraphs, each with its level in an
     mso-list style and its marker as words in a span of its own. */
  function pasteWordLists(root){
    $$('p[style*="mso-list"]',root).forEach(function(p){
      var m=/mso-list\s*:\s*l\d+\s+level(\d+)/i.exec(p.getAttribute('style'));
      var mk=p.querySelector('[style*="mso-list"]');
      if(!m||!mk||!/ignore/i.test(mk.getAttribute('style'))) return;
      var w=(mk.textContent||'').replace(/[\s\u00a0]+/g,'');
      mk.parentNode.removeChild(mk);
      var n=/^\(?(?:(\d+)|([ivx]+)|([IVX]+)|([a-z])|([A-Z]))([.)])$/.exec(w);
      p.setAttribute('data-list',!n
        ?(w==='o'?'circle':w==='\u00a7'?'square':'bullet')
        :n[1]?(n[6]===')'?'paren':'number')
        :n[2]?'roman':n[3]?'roman-upper':n[4]?'alpha':'alpha-upper');
      if(+m[1]>1) p.setAttribute('data-lvl',String(+m[1]-1));
    });
  }
  /* A web page's or Word's paragraph styles, made ours before the styling
     is stripped: its headings, a Word title, subtitle or quote, a
     blockquote, and lines set centred, right or justified. */
  function pasteStyles(root){
    var HS={h1:'h1',h2:'h2',h3:'h3',h4:'h3',h5:'h3',h6:'h3'};
    function al(n){
      var m=/text-align\s*:\s*(center|right|justify)/i
        .exec(n.getAttribute('style')||'');
      var a=(m?m[1]:(n.getAttribute('align')||'')).toLowerCase();
      return a==='center'?'c':a==='right'?'r':a==='justify'?'j':'';
    }
    $$('h1,h2,h3,h4,h5,h6',root).forEach(function(h){
      var p=document.createElement('p');
      p.setAttribute('data-st',HS[h.tagName.toLowerCase()]);
      if(al(h)) p.setAttribute('data-al',al(h));
      while(h.firstChild) p.appendChild(h.firstChild);
      h.parentNode.replaceChild(p,h);
    });
    $$('p[class]',root).forEach(function(p){
      var c=p.getAttribute('class')||'';
      var st=/\bMsoTitle\b/.test(c)?'title':/\bMsoSubtitle\b/.test(c)?'subtitle'
        :/\bMso(Intense)?Quote\b/.test(c)?'quote':'';
      if(st&&!p.hasAttribute('data-st')) p.setAttribute('data-st',st);
    });
    $$('blockquote',root).forEach(function(b){
      var ps=$$('p',b);
      if(ps.length) ps.forEach(function(p){
        if(!p.hasAttribute('data-st')) p.setAttribute('data-st','quote');});
      else{
        var q=document.createElement('p');q.setAttribute('data-st','quote');
        while(b.firstChild) q.appendChild(b.firstChild);
        b.appendChild(q);
      }
      while(b.firstChild) b.parentNode.insertBefore(b.firstChild,b);
      b.parentNode.removeChild(b);
    });
    $$('p,div',root).forEach(function(p){
      var a=al(p);
      if(a&&!p.hasAttribute('data-al')) p.setAttribute('data-al',a);
    });
  }
  /* Google Docs, Word and web pages say bold, italic and the rest as
     styles as often as with tags: made tags, which is what a box keeps. A
     <b> or <i> whose own style takes its look back says nothing and goes
     (Google Docs wraps a whole copy in a <b> of normal weight). */
  function pasteLooks(root){
    $$('[style]',root).forEach(function(n){
      var s=n.style,tag=n.tagName.toLowerCase(),w=String(s.fontWeight||''),
        dec=String(s.textDecorationLine||s.textDecoration||''),
        va=String(s.verticalAlign||''),add=[];
      var heavy=/^(bold|bolder|[6-9]00)$/.test(w);
      if(((tag==='b'||tag==='strong')&&w&&!heavy)
         ||((tag==='i'||tag==='em')&&s.fontStyle==='normal')){
        while(n.firstChild) n.parentNode.insertBefore(n.firstChild,n);
        n.parentNode.removeChild(n);
        return;
      }
      /* (a heading's weight is its style's) */
      if(heavy&&!n.closest('b,strong,[data-st]')) add.push('b');
      if(/italic|oblique/.test(s.fontStyle)&&!n.closest('i,em'))
        add.push('i');
      if(/underline/.test(dec)&&!n.closest('u,a')&&!n.querySelector('a'))
        add.push('u');
      if(/line-through/.test(dec)&&!n.closest('s,strike,del')) add.push('s');
      if(/^(super|sub)$/.test(va)&&!n.closest('sup,sub'))
        add.push(va==='super'?'sup':'sub');
      if(!add.length||!n.firstChild||n.querySelector(
        'p,div,ul,ol,li,table,tr,td,h1,h2,h3,h4,h5,h6')) return;
      add.forEach(function(k){
        var t=document.createElement(k);
        while(n.firstChild) t.appendChild(n.firstChild);
        n.appendChild(t);
      });
    });
  }
  /* A word keeps the run it sits in. cloneContents holds only what the
     range holds, and a word inside a coloured <span> holds no span, so the
     run's colour would be lost. The runs around the range are put back, up
     to the paragraph. */
  function runClone(r,el){
    var out=r.cloneContents(),n=r.commonAncestorContainer;
    if(n.nodeType!==1) n=n.parentNode;
    while(n&&n!==el&&n.parentNode!==el){
      var w=n.cloneNode(false);w.appendChild(out);
      out=document.createDocumentFragment();out.appendChild(w);
      n=n.parentNode;
    }
    return out;
  }
  function paraTrim(ps){
    function blank(q){return !paraPlain(q.h).replace(/[\s\u200b]+/g,'');}
    var a=0,b=ps.length;
    while(a<b&&blank(ps[a])) a++;
    while(b>a&&blank(ps[b-1])) b--;
    return ps.slice(a,b);
  }
  /* put pasted paragraphs in at the caret: the first joins the caret's
     paragraph, the words after the caret follow the last, and each new
     one is a copy of the caret's paragraph -- its level and marker --
     unless it brought a marker of its own (its level then counted from
     the caret's) */
  function paraPaste(el,ps){
    var s=window.getSelection();
    if(!s||!s.rangeCount) return;
    paraNormalize(el);
    edOp(el,function(){
      var s2=window.getSelection(); if(!s2.rangeCount) return;
      var r=s2.getRangeAt(0),p0=paraAt(el,r.startContainer,r.startOffset);
      if(!p0) return;
      var tail=document.createRange();
      tail.setStart(r.startContainer,r.startOffset);
      tail.setEnd(p0,p0.childNodes.length);
      var rest=tail.extractContents();
      var empty0=paraEmpty(p0);
      if(empty0) while(p0.firstChild) p0.removeChild(p0.firstChild);
      var at0=paraAttrs(p0),last=p0,made=[p0],ids={};
      /* in a logbook, a paste that brings its paragraph styles (a copy of
         ours, a page, a document) keeps each paragraph's own, as Word's
         does; plain lines take the caret's */
      var ownSt=!!ps.own&&el.classList.contains('lb-tx');
      /* a table's rows pasted into a logbook's text are a table */
      var rowsIn=el.classList.contains('lb-tx')&&!p0.hasAttribute('data-tbl')
        &&ps.some(function(q){return q.tbl;});
      /* A version of a page (57r) is one run of paragraphs: what is pasted
         is in the run the caret is in, or in none. A whole version that was
         cut, which nothing holds any more, is pasted as one. */
      var cutVer={};
      function verOf(q){
        var v=q.ver||'';
        if(v&&!(v in cutVer)) cutVer[v]=el.classList.contains('lb-tx')
          &&!!(pres.lbver||{})[v]&&!lbVerRun(v);
        return v&&cutVer[v]?v:(at0.ver||'');
      }
      ps.forEach(function(q){verOf(q);});
      ps.forEach(function(q,i){
        var e=p0;
        if(rowsIn&&q.tbl){
          if(!ids[q.tbl]) ids[q.tbl]=lbTblId()+Object.keys(ids).length;
          e=document.createElement('p');
          var qt=paraNew(q,'');qt.tbl=ids[q.tbl];qt.ver=verOf(q);
          paraAttrsSet(e,qt);
          e.innerHTML=q.h;
          el.insertBefore(e,last.nextSibling);
          if(!i&&empty0&&p0.parentNode){el.removeChild(p0);made=[];}
          made.push(e);last=e;
          return;
        }
        if(i){e=p0.cloneNode(false);el.insertBefore(e,last.nextSibling);
          made.push(e);
          /* a copy of the caret's paragraph is not what the caret's label
             names, so the copy does not keep it */
          e.removeAttribute('data-lbl');e.removeAttribute('data-eqn');}
        if(q.list&&(i||empty0)){
          var at=paraNew(q,'');
          at.lvl=Math.min(PARA_LVL_MAX,(at0.lvl||0)+(q.lvl||0));
          at.ver=verOf(q);
          paraAttrsSet(e,at);
        }
        else if(ownSt&&(i||empty0)){
          if(q.st&&PARA_ST.test(q.st)) e.setAttribute('data-st',q.st);
          else e.removeAttribute('data-st');
          if(q.al) e.setAttribute('data-al',q.al);
          else e.removeAttribute('data-al');
          if(verOf(q)) e.setAttribute('data-ver',verOf(q));
        }
        var tp=document.createElement('template');tp.innerHTML=q.h;
        e.appendChild(tp.content);
        /* A label the paste kept (a labelled equation or heading that was
           cut and pasted, which nothing holds once it is cut) goes on the
           paragraph the words land in, once they are in (paraLblOk reads
           the "$$"). Otherwise every \eqref to the equation would read
           "[missing eq:...]". The paragraph the cut left behind lets the
           label go, or the store would keep that one first and lose both. */
        if(q.lbl&&PARA_LBL.test(q.lbl)&&!e.getAttribute('data-lbl')
           &&paraLblOk(q,e)){
          e.setAttribute('data-lbl',q.lbl);
          paraEls(el).forEach(function(o){
            if(o!==e&&o.getAttribute('data-lbl')===q.lbl
               &&!paraLblOk({st:o.getAttribute('data-st')||''},o))
              o.removeAttribute('data-lbl');
          });
        }
        /* a numbered equation that is pasted stays numbered */
        if(q.eqn&&paraEqnOk(q,e)) e.setAttribute('data-eqn','1');
        last=e;
      });
      /* (the words after the caret go on below the table) */
      if(rowsIn&&last.hasAttribute('data-tbl')){
        var be=document.createElement('p');
        paraAttrsSet(be,at0);be.removeAttribute('data-lbl');
        be.removeAttribute('data-eqn');
        el.insertBefore(be,last.nextSibling);
        made.push(be);last=be;
      }
      var at1=last.childNodes.length;
      /* the words after the caret follow the last line; an empty
         paragraph's placeholder <br> is not words */
      if(String(rest.textContent||'').replace(/​/g,''))
        last.appendChild(rest);
      made.forEach(function(e){
        if(!e.firstChild) e.appendChild(document.createElement('br'));});
      /* pasted words that carry effects of their own keep them */
      if(ps.some(function(q){return String(q.h).indexOf('data-tfx')>=0;}))
        tfxRuns(el);
      if(ps.some(function(q){return String(q.h).indexOf('data-hs')>=0;}))
        hlsRuns(el);
      if(ps.after) ps.after(el);
      edSelPut({sc:last,so:at1,ec:last,eo:at1});
    },s.isCollapsed?null:function(){paraDelSel(el);});
    paraDecorate(el);
    if(el.__jvFlush) el.__jvFlush();
  }
  /* ---- Words dropped where words are written ----
     The page's own drop (app.js), which takes dropped files, stops every
     drop. Without this, words dragged onto a slide's text box or a
     logbook's page would put nothing in. Dropped words go in where they
     fall, as a paste does. */
  /* words being dropped: plain words or markup, no files, and not one of
     the page's own things being dragged (app.js APP.dropWords knows which
     a drag is; a page without app.js has no drop of its own to stop) */
  function wordsDrop(e){
    if(APP.dropWords) return APP.dropWords(e);
    var ty=[].slice.call((e.dataTransfer||{}).types||[]);
    return ty.indexOf('Files')<0
      &&(ty.indexOf('text/plain')>=0||ty.indexOf('text/html')>=0);
  }
  /* `el` takes words dropped on it: `put(t, h, e)` with the caret where
     they fell, the drop's plain words and markup. `o.open()` readies an
     `el` not open for typing (a slide's box opens on a drop as on a
     double-click) and says whether it is; `o.at(r)` moves where they go.
     Words dragged within the same words are the browser's to move; from
     anywhere else they are a copy. */
  function wordsDropWire(el,put,o){
    o=o||{};
    el.addEventListener('dragstart',function(){el.__wdDrag=1;});
    el.addEventListener('dragend',function(){el.__wdDrag=0;});
    wordsMoveWire(el);
    el.addEventListener('dragover',function(e){
      if(!wordsDrop(e)||!(el.isContentEditable||o.open)) return;
      e.stopPropagation();
      /* (a move within the words is the browser's own drag, which puts
         them in on the drop only where its dragover was left to it) */
      if(el.__wdDrag&&el.isContentEditable) return;
      e.preventDefault();
      try{e.dataTransfer.dropEffect='copy';}catch(x){}
    });
    el.addEventListener('drop',function(e){
      if(!wordsDrop(e)) return;
      if(el.__wdDrag&&el.isContentEditable){
        el.__wdDrag=0;e.stopPropagation();return;}
      el.__wdTake(e);
    });
    /* the drop itself, which the page's own drop hands on too (see
       deckDropWords): words dropped on a page that was a picture until the
       drop (a logbook's other pages, the scroll view's), or on a logbook's
       page away from its words. Returns whether it took them. */
    el.__wdTake=function(e){
      var dt=e.dataTransfer,t='',h='';
      try{t=dt.getData('text/plain')||'';h=dt.getData('text/html')||'';}
      catch(x){}
      if(!t&&!h) return false;
      var own=el.__wdDrag&&el.isContentEditable&&selectionInside(el);
      if(!el.isContentEditable&&!(o.open&&o.open())) return false;
      e.preventDefault();e.stopPropagation();
      var r=wordsDropAt(el,e.clientX,e.clientY),s=getSelection();
      if(o.at) r=o.at(r)||r;
      function into(){
        try{el.focus({preventScroll:true});}catch(x){}
        s.removeAllRanges();s.addRange(r);
        put(t,h,e);
      }
      /* its own words, let go of beside the lines: moved, as they are when
         let go of on one */
      if(!own) into();
      else edOneStep(el,function(){
        var whole=wdWhole(el),a,b;
        paraDelSel(el);
        if(whole) wdCloseUp(el);
        s.removeAllRanges();s.addRange(r);
        a=edSelTxt(el);into();b=edSelTxt(el);
        if(!whole||!a||!b) return;
        edSelTxtPut(el,{a:a.a,b:b.b});
        if(selectionInside(el)) wdMakeRoom(el,s.getRangeAt(0));
      });
      el.__wdDrag=0;
      return true;
    };
  }
  /* Whole words moved within a text leave one space where they were and
     have one each side where they land, as Word's do: a double-click takes
     the word without its space. Words picked up with a space of their own,
     or from the middle of a word, go as they are. */
  var WD_IN=/[^\s([{\u201c\u2018"'\/-]/,WD_OUT=/[^\s)\]}\u201d\u2019"'.,;:!?\/-]/;
  /* the letter before a place and the one after it, in its paragraph */
  function wdBeside(el,n,o){
    var p=paraAt(el,n,o)||el,a=document.createRange(),b=document.createRange();
    a.setStart(p,0);a.setEnd(n,o);
    b.setStart(n,o);b.setEnd(p,p.childNodes.length);
    var x=a.toString().replace(/\u200b/g,''),y=b.toString().replace(/\u200b/g,'');
    return [x.slice(-1),y.charAt(0)];
  }
  function wordsMoveWire(el){
    var whole=false;
    el.addEventListener('beforeinput',function(e){
      if(e.inputType==='deleteByDrag') whole=wdWhole(el);
    });
    el.addEventListener('input',function(e){
      if(!whole) return;
      if(e.inputType==='deleteByDrag'){wdCloseUp(el);return;}
      whole=false;
      var s=window.getSelection();
      if(e.inputType!=='insertFromDrop'||!selectionInside(el)) return;
      wdMakeRoom(el,s.getRangeAt(0));
      var j=edFlush(el);
      if(j&&j.open) j.open.after=edSel(el);
      if(el.__jvSoon) el.__jvSoon();
    });
  }
  /* whether whole words are highlighted, without a space of their own. With
     changes tracked only `trk` asks: their move is two changes (57q
     lbTrackMove). */
  function wdWhole(el,trk){
    var s=window.getSelection(),r=s.rangeCount&&s.getRangeAt(0);
    if(!r||!/^\S([\s\S]*\S)?$/.test(r.toString())
       ||(!trk&&el.classList.contains('lb-tx')&&lbTrackOn())) return false;
    return !CW_LETTER.test(wdBeside(el,r.startContainer,r.startOffset)[0])
      &&!CW_LETTER.test(wdBeside(el,r.endContainer,r.endOffset)[1]);
  }
  /* the caret is where words were taken out: a space that is now one too
     many goes */
  function wdCloseUp(el){
    var s=window.getSelection(),r=s.getRangeAt(0),
      d=wdSpare(wdBeside(el,r.startContainer,r.startOffset));
    if(!d) return;
    s.modify('extend',d,'character');
    if(/^\s$/.test(s.toString())) s.getRangeAt(0).deleteContents();
  }
  /* on which side of words taken out a space is now one too many, from the
     letters before and after them */
  function wdSpare(at){
    return /\s/.test(at[0])&&!WD_OUT.test(at[1])?'backward'
      :!at[0]&&/\s/.test(at[1])?'forward':'';
  }
  /* `r` holds words just put in: a space each side that has words */
  function wdMakeRoom(el,r){
    var s=window.getSelection(),
      a=wdBeside(el,r.startContainer,r.startOffset)[0],
      b=wdBeside(el,r.endContainer,r.endOffset)[1];
    if(WD_OUT.test(b)) wdSpaceIn(r,false);
    if(WD_IN.test(a)) wdSpaceIn(r,true);
    s.removeAllRanges();s.addRange(r);
  }
  /* a space put in at a range's start or end, outside the range */
  function wdSpaceIn(r,start){
    var n=start?r.startContainer:r.endContainer,
      o=start?r.startOffset:r.endOffset;
    if(n.nodeType===3){
      n.insertData(o,' ');
      if(start) r.setStart(n,o+1); else r.setEnd(n,o);
      return;
    }
    var t=document.createTextNode(' ');
    n.insertBefore(t,n.childNodes[o]||null);
    if(start) r.setStartAfter(t); else r.setEndBefore(t);
  }
  /* where words dropped at (x, y) go in `el`: where they fell, or, off
     its words (a logbook page's margin, below the last line, the gap
     between two pages), beside the nearest line -- the end of the words
     only when no line is on screen to be near */
  function wordsDropAt(el,x,y){
    var cr=document.caretRangeFromPoint?function(a,b){
      return document.caretRangeFromPoint(a,b);}:function(){return null;};
    var r=cr(x,y);
    if(r&&el.contains(r.startContainer)) return r;
    /* the line of words nearest the drop (a line above or below is
       nearer than one as far across) */
    var w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT),n,best=null,
      bn=null,bd=Infinity,rg=document.createRange();
    while((n=w.nextNode())){
      if(!/\S/.test(n.nodeValue)) continue;
      rg.selectNodeContents(n);
      [].forEach.call(rg.getClientRects(),function(b){
        if(!b.width||!b.height) return;
        var dy=y<b.top?b.top-y:y>b.bottom?y-b.bottom:0,
          dx=x<b.left?b.left-x:x>b.right?x-b.right:0;
        if(dy*4+dx<bd){bd=dy*4+dx;best=b;bn=n;}
      });
    }
    if(best){
      /* across its paragraph, so a drop past the end of the line is
         the line's end and one before its start the line's start */
      var blk=bn.parentNode;
      while(blk&&blk!==el&&getComputedStyle(blk).display.indexOf('inline')===0)
        blk=blk.parentNode;
      var pb=(blk||el).getBoundingClientRect();
      r=cr(Math.max(pb.left+1,Math.min(pb.right-1,x)),
        (best.top+best.bottom)/2);
      if(r&&el.contains(r.startContainer)) return r;
    }
    r=document.createRange();r.selectNodeContents(el);r.collapse(false);
    return r;
  }
  /* ---- The editor's own undo ----
     A level or a marker is an attribute the browser's editing commands
     know nothing of (execCommand's indent makes <blockquote>s, splits the
     list at the first level and nests <ul> in <ul>), so the paragraph
     commands write the DOM themselves, which the browser's undo cannot see.
     A box of paragraphs therefore keeps one undo stack of its own for every
     step: typing, Enter, a paste, a cut, a Tab, a marker. The browser's
     stack is never used in such a box; mixing the two lets them drift.
     A step is the mutation records it made, undone in reverse and redone
     in order. Typing is one step while it continues where the last key
     left the caret, as in Word; Enter, a paste, a cut and every command are
     a step each. What paraDecorate draws (style, class, data-k) is not a
     step: it follows from the paragraphs and is redrawn after each undo.
     Nor is a note mark's number and look (lbEnDecorate, lbFnDecorate). */
  var ED_DRAWN=/^(style|class|data-k|data-emp)$/;
  var ED_DRAWN_MARK=/^(class|title|contenteditable|data-enn)$/;
  function edDrawn(el,r){
    var t=r.target;
    return t===el||(t.parentNode===el&&ED_DRAWN.test(r.attributeName))
      ||(t.nodeName==='SUP'&&ED_DRAWN_MARK.test(r.attributeName)
        &&(t.hasAttribute('data-en')||t.hasAttribute('data-fn')))
      /* what a citation reads as */
      ||(t.nodeName==='SPAN'&&t.classList.contains('lb-cite'));
  }
  function edStart(el){
    edStop(el);
    var j={st:[],re:[],open:null,dirty:false,mute:0,inp:null};
    j.mo=new MutationObserver(function(rs){edTake(el,rs);});
    j.mo.observe(el,{subtree:true,childList:true,attributes:true,
      attributeOldValue:true,characterData:true,characterDataOldValue:true});
    el.__jvJ=j;
    if(el.classList.contains('lb-tx')) lbFileMark();
  }
  function edStop(el){
    var j=el&&el.__jvJ;
    if(!j) return;
    try{j.mo.disconnect();}catch(e){}
    delete el.__jvJ;
  }
  /* records into the step that is open (a new one if none is) */
  function edTake(el,rs){
    var j=el.__jvJ;
    if(!j||!rs.length||j.mute) return;
    var keep=[];
    rs.forEach(function(r){
      if(r.type==='attributes'&&edDrawn(el,r)) return;
      keep.push({type:r.type,t:r.target,name:r.attributeName,old:r.oldValue,
        add:[].slice.call(r.addedNodes||[]),rem:[].slice.call(r.removedNodes||[]),
        prev:r.previousSibling,next:r.nextSibling});
    });
    if(!keep.length) return;
    /* A logbook's gaps (57t) are drawing, not a step. They join the open
       step, or the last one, so undoing it puts them back with the words
       they were for. Either way a redo that no longer matches the page is
       discarded. */
    if(j.gap){
      var top=j.open||j.st[j.st.length-1];
      if(top) top.recs.push.apply(top.recs,keep);
      j.re.length=0;
      return;
    }
    j.dirty=true;
    if(!j.open) j.open=edPush(j,{kind:'',recs:[],before:j.sel||null,after:null});
    j.open.recs.push.apply(j.open.recs,keep);
    j.re.length=0;
  }
  /* whatever the observer still holds, into the open step, now */
  function edFlush(el){
    var j=el&&el.__jvJ;
    if(j) edTake(el,j.mo.takeRecords());
    return j;
  }
  /* the open step is done: nothing more joins it */
  function edSeal(el){
    var j=edFlush(el);
    if(j){
      if(j.open) j.open.after=j.open.after||edSel(el);
      j.open=null;j.sel=edSel(el);
    }
    return j;
  }
  /* A command written in several moves (execCommand, then tidying what it
     made) is one step: undoing it must not stop at the half-made state */
  function edOneStep(el,fn){
    var j=edSeal(el),n0=j?j.st.length:0;
    try{return fn();}
    finally{
      j=edFlush(el);
      if(j&&j.st.length>n0+1){
        var parts=j.st.splice(n0);
        var m={kind:'',recs:[],before:parts[0].before,after:null};
        parts.forEach(function(x){m.recs.push.apply(m.recs,x.recs);});
        j.st.push(m);j.open=m;
      }
      if(j) edSeal(el);
    }
  }
  function edSame(x,y){
    return !!(x&&y&&x.sc===y.sc&&x.so===y.so&&x.ec===y.ec&&x.eo===y.eo);
  }
  function edPush(j,st){
    j.st.push(st);
    if(j.st.length>200) j.st.shift();
    return st;
  }
  /* a key the browser is about to act on (beforeinput): the same step
     as the one before while you keep typing (or deleting) where the last
     key left you, a step of its own otherwise */
  var ED_RUN={insertText:'type',insertCompositionText:'type',
    deleteContentBackward:'del',deleteContentForward:'del',
    deleteWordBackward:'del',deleteWordForward:'del'};
  function edBefore(el,t){
    var j=edFlush(el);
    if(!j) return;
    /* the browser's input follows in this same task; one it never sends
       (a Backspace with nothing before it) must not make the next
       command's input look like this key's */
    j.inp=true;
    clearTimeout(j.inpT);
    j.inpT=setTimeout(function(){j.inp=false;},0);
    var kind=ED_RUN[t]||t,now=edSel(el),o=j.open;
    /* words dragged to another place: taken out, then put in, is one step */
    if(o&&t==='insertFromDrop'&&o.kind==='deleteByDrag') return;
    if(o&&ED_RUN[t]&&o.kind===kind
       &&(t==='insertCompositionText'||edSame(now,o.after))) return;
    if(o&&!o.recs.length){o.kind=kind;o.before=now;o.after=null;return;}
    if(o) o.after=o.after||now;
    j.open=edPush(j,{kind:kind,recs:[],before:now,after:null});
  }
  /* ...and done (input): where it left the caret. An input with no
     beforeinput is a command the browser ran for this page (execCommand:
     bold, a colour from the ribbon) -- a step of its own: what the last
     key did was taken into its step as that key's input arrived. */
  function edAfter(el){
    var j=el&&el.__jvJ;
    if(!j) return;
    if(!j.inp){
      if(j.open) j.open.after=j.open.after||edSel(el);
      j.open=null;j.sel=edSel(el);
      edFlush(el);
      if(j.open){j.open.kind='cmd';j.open.txt=edSelTxt(el);}
      edSeal(el);
      return;
    }
    j.inp=false;
    edFlush(el);
    if(j.open) j.open.after=edSel(el);
  }
  /* a pause in the typing: what comes next is a step of its own */
  function edPause(el){
    var j=edSeal(el),top=j&&j.st[j.st.length-1];
    if(top) top.run='';
  }
  /* One step of ours: fn's writes (and `native`'s first, a browser
     command the step begins with -- the typed "- " an auto-list
     deletes), so the first Ctrl+Z after an auto-list gives the "- " back.
     One that writes nothing is no step, and typing goes on as one. */
  function edOp(el,fn,native){
    var j=edFlush(el),prev=j?j.open:null;
    if(j){j.open=null;j.sel=edSel(el);}
    el.__jvOp=1;
    try{
      if(native) native();
      fn();
    }finally{el.__jvOp=0;}
    if(!j) return true;
    edFlush(el);
    if(!j.open){j.open=prev;return false;}
    j.open.kind='op';
    if(prev) prev.after=prev.after||j.open.before;
    edSeal(el);
    return true;
  }
  /* the step just made continues the one before when that was of the same
     kind and left the caret where this one found it: tracked typing, a
     letter at a time, is one step as plain typing is. `whole`: one
     command's steps, joined wherever the caret went between them */
  function edRun(el,kind,whole){
    var j=el&&el.__jvJ,b=j&&j.st.pop(),a;
    if(!b) return;
    b.run=kind;
    do{a=j.st.pop();}while(a&&!a.recs.length&&!a.put);
    if(a&&a.run===kind&&(whole||edSame(a.after,b.before))){
      a.recs.push.apply(a.recs,b.recs);
      a.after=b.after;b=a;
    } else if(a) j.st.push(a);
    j.st.push(b);
  }
  /* A switch of the file's, pressed with the caret in the words: a step
     among the editor's own, in its place. `put(back)` turns the switch. */
  function edSwitch(el,put){
    var j=edSeal(el);
    if(!j) return;
    edPush(j,{kind:'op',recs:[],put:put,before:j.sel,after:j.sel});
    j.re.length=0;
  }
  /* The step just made changed something of the file's too: `put(back)`
     goes with it, so one Ctrl+Z takes both back. */
  function edAlso(el,put){
    var j=el&&el.__jvJ,b=j&&j.st[j.st.length-1];
    if(b) b.also=put;
  }
  /* What is in a node, all the way down, and the same put back in it. A
     command may move words into an element before it puts that on the page:
     the observer sees them leave where they were and never sees them
     arrive, so a redo has to bring the element back with its words. */
  function edHeld(n){
    return [].map.call(n.childNodes,function(c){return [c,edHeld(c)];});}
  function edHold(n,held){
    held.forEach(function(h,i){
      if(n.childNodes[i]!==h[0]) n.insertBefore(h[0],n.childNodes[i]||null);
      edHold(h[0],h[1]);
    });
  }
  function edPut(r,fwd){
    if(r.type==='attributes'){
      if(!fwd) r.now=r.t.getAttribute(r.name);
      var v=fwd?r.now:r.old;
      if(v==null) r.t.removeAttribute(r.name); else r.t.setAttribute(r.name,v);
    } else if(r.type==='characterData'){
      if(!fwd) r.now=r.t.nodeValue;
      r.t.nodeValue=fwd?r.now:r.old;
    } else {
      var out=fwd?r.rem:r.add,inn=fwd?r.add:r.rem;
      if(!fwd) r.held=r.add.map(edHeld);
      else if(r.held) r.add.forEach(function(n,i){edHold(n,r.held[i]);});
      out.forEach(function(n){if(n.parentNode===r.t) r.t.removeChild(n);});
      var ref=(r.next&&r.next.parentNode===r.t)?r.next
        :(r.prev&&r.prev.parentNode===r.t)?r.prev.nextSibling:null;
      inn.forEach(function(n){r.t.insertBefore(n,ref);});
    }
  }
  /* Ctrl+Z (back) or Ctrl+Y (forward) in a box of paragraphs. A step's
     records are put back in reverse (each record's value after it is
     read as it is undone, for the redo) and the caret goes where the
     step found it, or left it. */
  function edHistory(el,back){
    /* The words are the file's: what was typed until now is a step of the
       file's undo before this one is taken, and where this one lands is
       another (histTyped). A command on highlighted words is a step of
       both, so each undone here is undone there, or it would come back
       later from the file's. */
    var own=!!txOwnA(el),lb=el.classList.contains('lb-tx')&&el.__jvFlush,
      sl=!lb&&!own&&el.__jvFlush;
    if(lb||sl) el.__jvFlush();
    if(sl) histPush();
    var j=edSeal(el);
    if(!j) return;
    var from=back?j.st:j.re,to=back?j.re:j.st;
    while(from.length&&!from[from.length-1].recs.length
      &&!from[from.length-1].put) from.pop();
    var top=from.pop();
    if(!top){
      /* before the first words there is the file */
      if(el.classList.contains('lb-tx')) lbHistOn(back);
      else if(!own) edHistOn(el,back);
      return;
    }
    /* the records name the lines as typed: every equation is its code
       again first, and drawn again after (Equations drawn while typing) */
    eqOpenAll(el);
    if(top.put){to.push(top);top.put(back);eqSoon();return;}
    var was=el.innerHTML,idle=false;
    j.mute++;
    try{
      var i;
      if(back){
        for(i=top.recs.length-1;i>=0;i--) edPut(top.recs[i],false);
        var bx=top.before;
        if(top.txt&&!(bx&&el.contains(bx.sc)&&el.contains(bx.ec)))
          edSelTxtPut(el,top.txt);
        else edSelPut(bx);
      } else {
        for(i=0;i<top.recs.length;i++) edPut(top.recs[i],true);
        edSelPut(top.after);
      }
    }catch(e){}
    paraDecorate(el);
    /* a table's drawn look, which came back with its old cells */
    if(typeof lbTblDress==='function'&&el.classList.contains('lb-tx'))
      lbTblDress(el,true);
    if(top.also) top.also(back);
    else idle=el.innerHTML===was;
    edSelIn(el);
    edFlush(el);
    j.mute--;
    to.push(top);
    j.dirty=true;j.sel=edSel(el);
    var at=histSnap;
    if(lb||sl) el.__jvFlush(back?-1:1);
    else if(el.__jvSoon) el.__jvSoon();
    if(sl) histTyped(back?-1:1);
    /* (nothing of the file's moved and the words read the same) */
    if((lb||sl)&&!idle&&!top.also&&histSnap===at)
      idle=sanitizeRich(was).html===sanitizeRich(el.innerHTML).html;
    /* (what was brought back may stand for something that changed while it
       was out of the words: a note's embed, 59b jnTxWire) */
    if(own) try{el.dispatchEvent(new CustomEvent('jvhistory'));}catch(e){}
    eqSoon();
    /* a step that comes to nothing (a Delete with nothing after it) is no
       step: the press goes on to the one before */
    if(idle&&el.isConnected) edHistory(el,back);
  }
  /* A slide's box with nothing of its own left to take back (or bring back):
     the press is the file's, and the typing goes on in the box after it, as
     in PowerPoint. What was taken back here is ahead of it in the file's
     own steps (edHistory), for Ctrl+Y. */
  function edHistOn(el,back){
    var j=el.__jvJ,top=undoStack[undoStack.length-1];
    if(!j||!(back?undoStack:redoStack).length||(!back&&j.st.length)) return;
    var was=cur,id=boxIdOf(el),at=caretAt(el);
    el.blur();
    if(back&&undoStack[undoStack.length-1]!==top) undo();
    if(back) undo(); else redo();
    if(cur===was) boxOpenAgain(id,at);
  }
  /* The box an editor is in, by what stays the same over an undo: its own id,
     or 't' and 's' for a title slide's two lines. */
  function boxIdOf(el){
    var it=el.closest('.an-item[data-idx]'),i=it&&it.dataset.idx;
    if(i==='t'||i==='s') return i;
    var a=it&&annotByIdx(pres.slides[cur],+i);
    return (a&&a.oid)||null;
  }
  /* ...and that box open again with its caret, where it is still on the
     slide. Fewer words than there were: the caret is after the last. */
  function boxOpenAgain(id,at){
    var s=pres.slides[cur],layer=stage.querySelector('.annot-layer'),i=id;
    if(!id||!s||!layer) return;
    if(id!=='t'&&id!=='s')
      i=(s.annots||[]).findIndex(function(a){return !!a&&a.oid===id;});
    var tx=i===-1?null
      :layer.querySelector('.an-item[data-idx="'+i+'"] .an-tx');
    if(!tx||!tx._beginEdit) return;
    selectAnnot(layer,i);
    tx._beginEdit();
    var n=tx.textContent.length;
    if(at) caretPut(tx,at.s+at.n<=n?at:{s:n,n:0});
  }
  /* One change to some of the editor's paragraphs: fn(p, i, element) on
     each one's attributes. `loud` is a ribbon command -- a step of the
     deck's undo too, as every other format change is; a key (Tab,
     Backspace, Enter) is part of the typing, committed as typing is. */
  function paraEdit(el,ps,fn,loud){
    if(!el||!ps||!ps.length) return false;
    if(loud) histSettle();
    /* with changes tracked, a logbook's paragraph says its look changed */
    var pf=typeof lbPfOn==='function'&&lbPfOn(el);
    var did=edOp(el,function(){
      ps.forEach(function(e,i){
        var p=paraAttrs(e),was=paraKey(p),old=pf?JSON.stringify(p):'',
          l0=p.list?p.lvl||0:null;
        fn(p,i,e);
        if(p.list&&(p.lvl||0)!==l0) paraLookTake(p,l0,function(l,ord){
          return paraNear(e,ps,l,ord);});
        if(paraKey(p)!==was){
          paraAttrsSet(e,p);
          if(pf) lbPfMark(e,old);
        }
      });
    });
    paraDecorate(el);
    if(loud){
      if(el.__jvFlush) el.__jvFlush();
      if(did&&!txOwnA(el)) markDirty();
    } else {
      if(el.__jvSoon) el.__jvSoon();
      /* List and Numbered say what the caret's paragraph now is */
      listButtonsSync(el,true);
    }
    caretSaysSoon();
    return did;
  }
  /* the point nearest `e` of a level and family, among the box's (in a
     logbook, the list's) own; `ps` are the ones being changed */
  function paraNear(e,ps,l,ord){
    var up=e,dn=e,lb=!!(e.closest&&e.closest('.lb-tx'));
    function next(x,way){
      x=x&&x[way];
      return x&&x.tagName==='P'&&(!lb||x.hasAttribute('data-list'))?x:null;
    }
    while(up||dn){
      up=next(up,'previousElementSibling');
      dn=next(dn,'nextElementSibling');
      for(var k=0;k<2;k++){
        var x=k?dn:up;
        if(!x||ps.indexOf(x)>=0||!x.hasAttribute('data-list')) continue;
        var q=paraAttrs(x);
        if((q.lvl||0)===l&&listIsOrdered(q.list)===ord) return q;
      }
    }
    return null;
  }
  /* the paragraphs a command found in the search box is about: noted as
     the search opened, while the box was still being typed in
     (58-command-search.js) -- {a, n (its page), set (indices), t} */
  var paraHint=null;
  /* the three things a paragraph command does to one paragraph */
  /* a paragraph moved to another level joins the run there (or begins
     one at a. or 1.) -- a start it carried was its old run's */
  function paraLevel(p,d){
    var l=Math.max(0,Math.min(PARA_LVL_MAX,(p.lvl||0)+d));
    if(l!==(p.lvl||0)) p.start=0;
    p.lvl=l;
  }
  /* a marker on (a kind) or OFF (''). The List and Numbered buttons'
     plain dot and 1. take the levels' turns; a kind picked from a gallery
     is what every level draws */
  function paraListSet(p,kind){
    if(!kind){
      p.list='';p.start=0;p.lc='';p.ls=0;
      PARA_LOOK.forEach(function(q){delete p[q[0]];});
      return;
    }
    p.list=(kind==='bullet'||kind==='number')?kind:paraBaseKind(kind,p.lvl||0);
    /* (a kind picked takes the place of a symbol) */
    delete p.lm;
    if(!listIsOrdered(p.list)){p.start=0;delete p.lf;}
  }
  /* the List / Numbered toggle over a set of paragraphs: OFF when every
     one already has a marker of that family, otherwise on for those
     that do not (one that has that family's marker keeps its kind) */
  function paraListToggle(list,kind){
    var ord=listIsOrdered(kind);
    var on=list.length&&list.every(function(p){
      return p.list&&listIsOrdered(p.list)===ord;});
    return function(p){
      if(on) paraListSet(p,'');
      else if(!(p.list&&listIsOrdered(p.list)===ord)) paraListSet(p,kind);
    };
  }
  function activeTextEditable(){
    var ae=document.activeElement;
    if(ae&&ae.classList&&ae.classList.contains('an-tx')&&ae.isContentEditable
       &&ae.contentEditable!=='plaintext-only') return ae;
    return null;
  }
  /* an editor whose words are a document, not a box: a logbook's, a note's */
  function edIsPage(el){
    return !!el&&(el.classList.contains('lb-tx')||!!txOwnA(el));
  }
  /* With only a caret in such words, a command for words (A+, a font,
     Case, Shift+F3, a link) takes the word the caret is in, as Word's do,
     never the whole of them: the word is highlighted here. 'word' when one
     is highlighted now, 'none' when the caret is between words, '' where
     this does not apply. `inside`: a caret at a word's first or last letter
     is between words. It is where typing leaves it, and a colour, a face or
     a size asked for there is for what is typed next, as Bold is. */
  var CW_LETTER=/[A-Za-z0-9\u00C0-\u024F\u0370-\u03FF\u0400-\u04FF'\u2019_-]/;
  function lbCaretWord(inside){
    var el=activeTextEditable();
    if(!edIsPage(el)) return '';
    var sel=window.getSelection();
    if(!sel||!sel.rangeCount||!sel.isCollapsed) return '';
    var r=sel.getRangeAt(0),n=r.startContainer,o=r.startOffset;
    if(!el.contains(n)) return '';
    if(n.nodeType!==3){
      var after=n.childNodes[o],before=n.childNodes[o-1];
      if(after&&after.nodeType===3){n=after;o=0;}
      else if(before&&before.nodeType===3){n=before;o=before.length;}
      else return 'none';
    }
    var t=n.data,a=o,b=o;
    while(a>0&&CW_LETTER.test(t.charAt(a-1))) a--;
    while(b<t.length&&CW_LETTER.test(t.charAt(b))) b++;
    if(a===b||(inside&&(a===o||b===o))) return 'none';
    var nr=document.createRange(),was=edSelTxt(el);
    nr.setStart(n,a);nr.setEnd(n,b);
    sel.removeAllRanges();sel.addRange(nr);
    lbWordAt=was&&{el:el,at:was.a,w:edSelTxt(el)};
    return 'word';
  }
  /* The word a caret's command highlighted stays lit, so the command can
     be pressed again; the next key typed goes in where the caret was, not
     over the word. */
  var lbWordAt=null;
  function lbWordBack(el,e){
    if(/^(Control|Shift|Alt|Meta)$/.test(e.key)) return;
    var k=lbWordAt,cmd=e.ctrlKey||e.metaKey;
    if(cmd&&!/^[vV]$/.test(e.key)) return;
    lbWordAt=null;
    if(!(cmd||e.key.length===1
      ||/^(Enter|Tab|Backspace|Delete|Process)$/.test(e.key))){
      lbNext=null;return;}
    var now=k&&k.el===el&&edSelTxt(el);
    if(now&&now.a===k.w.a&&now.b===k.w.b)
      edSelTxtPut(el,{a:k.at,b:k.at});
  }
  /* A size, a face or a colour set with the caret between words is for the
     words typed there next: {el, at, size, font, color, hl}. */
  var lbNext=null;
  function lbNextAt(el){
    var n=lbNext,s=n&&n.el===el&&edSelTxt(el);
    return s&&s.a===s.b&&s.a===n.at?n:null;
  }
  function lbNextSet(key,v){
    var el=activeTextEditable(),s=el&&edSelTxt(el); if(!s) return;
    var n=lbNextAt(el)||{el:el,at:s.a};
    n[key]=v;lbNext=n;
    if(typeof showFmt==='function') showFmt();
  }
  /* `txt`: what was just typed */
  function lbNextTyped(el,txt){
    var n=lbNext,s=n&&n.el===el&&edSelTxt(el);
    lbNext=null;
    if(!s||!txt||s.a!==s.b||s.a!==n.at+txt.length) return;
    edSelTxtPut(el,{a:n.at,b:s.a});
    if(!selectionInside(el)) return;
    if(n.size) sizeSelection(n.size);
    if(n.font) fontSelection(n.font);
    if(n.color) colorSelection(n.color);
    if(n.hl!=null) highlightSelection(n.hl);
    edSelTxtPut(el,{a:s.a,b:s.a});
  }
  /* A word double-clicked in words being typed in is the word alone.
     Chrome on Windows takes the space after it too, and a word typed over
     that ran into the next one. */
  function wordAlone(){
    var el=liveTextEditable(),s=window.getSelection();
    if(!el||!s||!s.rangeCount||!/\S\s+$/.test(s.toString())) return;
    var r=s.getRangeAt(0),n=r.endContainer,o=r.endOffset;
    if(n.nodeType!==3||!el.contains(n)) return;
    while(o>0&&/[ \u00a0]/.test(n.data.charAt(o-1))) o--;
    if(o===r.endOffset) return;
    r.setEnd(n,o);
    s.removeAllRanges();s.addRange(r);
  }
  function selectionInside(el){
    var sel=window.getSelection();
    if(!sel||sel.rangeCount===0||sel.isCollapsed) return false;
    var r=sel.getRangeAt(0);
    return el.contains(r.startContainer)&&el.contains(r.endContainer);
  }
  /* ---- An editor with words of its own ----
     A note's words are typed in this editor as a text box's and a
     logbook's are (editableText), and the ribbon's Font, Paragraph and
     Styles reach them, but they are not a box on the slide. Such an editor
     carries `__jvA`, a stand-in for the box (its size and face, for the
     size and face controls to measure against), and keeps its own words:
     what a control changes is kept by the editor's own hook (__jvFlush),
     never written into the box selected on the slide. */
  function txOwnA(el){return (el&&el.__jvA)||null;}
  /* ...and whether they are a note's (59b). A note is in no presentation,
     whose theme could change its colours, it has no Format panel, and its
     card shows its words as they are written. So they take a plain marker
     in a colour of its own, and no text effects. */
  function txIsNote(el){
    return !!(txOwnA(el)&&el.closest&&el.closest('.jn-ed'));}
  /* the box an editor's words are, for the controls: its stand-in, or the
     box selected on the slide */
  function txBoxOf(el){
    var own=txOwnA(el),s=pres.slides[cur];
    return own||(s?annotByIdx(s,selAnnot):null);
  }
  /* what a control changed, kept: by the editor's own hook, or into the
     selected box (the page it is turned to) and the deck */
  function txCommitTo(el,a){
    if(txOwnA(el)){if(el.__jvFlush) el.__jvFlush();return;}
    if(!a) return;
    var s=pres.slides[cur],n=textAt(s,a); if(!(n>0)) n=0;
    paraCommit(a,n,el);
    markDirty();
  }
  /* a caret in such an editor: B, I and U there are Word's, set for the
     words typed next */
  function txOwnCaret(el){
    if(!txOwnA(el)) return false;
    var sel=window.getSelection();
    return !!(sel&&sel.rangeCount&&el.contains(sel.getRangeAt(0).startContainer));
  }
  /* the words of an EDITOR, one line per paragraph */
  function editorText(el){
    return parasText(parasParse(el.innerHTML,null));
  }
  /* A caption opened for typing shows its number as the number, not as
     "{fig}": an atom the caret steps over, which holds the token as
     its words (hidden, as a logbook's reference atom holds its own, 41
     lbRefAtom) so the caption still renumbers. sanitizeRich turns it back
     into the token. */
  var FIG_TOK='\u007bfig\u007d';
  function figAtoms(el,a){
    if(!el||String(el.textContent||'').indexOf(FIG_TOK)<0) return;
    var w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT,null),n,hits=[];
    while((n=w.nextNode())){
      if(n.data.indexOf(FIG_TOK)>=0&&!(n.parentNode.closest
         &&n.parentNode.closest('.an-figno'))) hits.push(n);
    }
    var show=typeof figSubst==='function'?figSubst(FIG_TOK,a):'';
    hits.forEach(function(tn){
      var parts=tn.data.split(FIG_TOK),frag=document.createDocumentFragment();
      parts.forEach(function(p,k){
        if(p) frag.appendChild(document.createTextNode(p));
        if(k===parts.length-1) return;
        var at=document.createElement('span');
        at.className='an-figno mathjax_ignore';
        at.setAttribute('contenteditable','false');
        at.setAttribute('data-show',show);
        at.title='This number changes when the figure’s does';
        var rw=document.createElement('span');rw.className='lb-ref-raw';
        rw.textContent=FIG_TOK;at.appendChild(rw);
        frag.appendChild(at);
      });
      tn.parentNode.replaceChild(frag,tn);
    });
  }
  /* ---- Equations drawn while typing ----
     A box of paragraphs being typed in shows its equations as maths, and
     only the lines the caret or the selection is in as their code. An
     equation on any other line is an atom the caret steps over: its code
     is kept underneath (hidden, as a caption's number keeps its token,
     figAtoms) and sanitizeRich turns it back into the code, so what is
     committed, saved and copied is the code. A click on one opens its line
     with the caret in its code.
     The atoms are drawing, not typing: made and taken away outside the
     box's undo (eqQuiet). Nothing the browser or a command moves is ever
     an atom: the lines a selection touches are open, Backspace or Delete
     at a line's edge opens the line it would join, and undo and redo run
     with every line open (edHistory). Opening a line gives the text node
     each equation was cut from its words back, so the undo's records,
     which name that node, still apply. */
  var EQ_MADE={};     /* an equation's code -> its drawing, cloned again */
  var EQ_LINE='p,li,td,th,h1,h2,h3,h4,h5,h6';
  var EQ_SKIP='.an-eqat,.lb-ref,.lb-cite,.an-figno,code,pre,'
    +'[contenteditable="false"]';
  var eqWired=false,eqT=0;
  function eqQuiet(el,fn){
    var j=el&&el.__jvJ;
    if(!j){fn();return;}
    edFlush(el);j.mute++;
    try{fn();}finally{try{j.mo.takeRecords();}catch(e){}j.mute--;}
  }
  /* the line a node is on: a paragraph, an item or a table cell */
  function eqLine(el,n){
    var e=n&&(n.nodeType===1?n:n.parentNode);
    var b=e&&e.closest?e.closest(EQ_LINE):null;
    return b&&b!==el&&el.contains(b)?b:null;
  }
  function eqLines(el){
    return [].slice.call(el.querySelectorAll(EQ_LINE)).filter(function(b){
      return !b.querySelector(EQ_LINE);});
  }
  function eqRaw(a){
    var rw=a.querySelector('.lb-ref-raw');
    return rw?rw.textContent||'':'';
  }
  function eqAtom(raw,d,todo){
    var a=document.createElement('span');
    a.className='an-eqat mathjax_ignore'+(d?' is-d':'');
    a.setAttribute('contenteditable','false');
    a.setAttribute('aria-label',raw);
    a.title='Change this equation';
    var rw=document.createElement('span');rw.className='lb-ref-raw';
    rw.textContent=raw;a.appendChild(rw);
    var v=document.createElement('span');v.className='an-eqat-v';
    var got=EQ_MADE[raw];
    if(got) v.appendChild(got.cloneNode(true));
    else {v.setAttribute('data-raw',raw);todo.push({raw:raw,v:v});}
    a.appendChild(v);
    return a;
  }
  /* a line's equations into atoms */
  function eqCut(B,todo){
    var s=B.textContent||'';
    if(s.indexOf('$')<0&&s.indexOf('\\')<0) return;
    var w=document.createTreeWalker(B,NodeFilter.SHOW_TEXT,null),n,ts=[];
    while((n=w.nextNode())){
      var pe=n.parentNode,sk=pe!==B&&pe.closest?pe.closest(EQ_SKIP):null;
      if(sk&&B.contains(sk)) continue;
      ts.push(n);
    }
    ts.forEach(function(T){
      var D=T.data,fs=texFind(D);
      if(!fs.length) return;
      var par=T.parentNode,ref=T.nextSibling,made=[];
      T.data=D.slice(0,fs[0].at);
      fs.forEach(function(f,k){
        var at=eqAtom(D.slice(f.at,f.end),f.d,todo);
        par.insertBefore(at,ref);made.push(at);
        var tail=D.slice(f.end,k+1<fs.length?fs[k+1].at:D.length);
        if(tail){
          var tn=document.createTextNode(tail);tn.__eqW=tail;
          par.insertBefore(tn,ref);made.push(tn);
        }
      });
      T.__eqD=D;T.__eqN=made;
    });
  }
  /* a line's atoms back into its code: the text node each was cut from
     gets its words back when its pieces are as they were made */
  function eqOpen(B){
    if(!B||!B.querySelector('.an-eqat')) return;
    var w=document.createTreeWalker(B,NodeFilter.SHOW_TEXT,null),n,cut=[];
    while((n=w.nextNode())) if(n.__eqN) cut.push(n);
    cut.forEach(function(T){
      var ok=true,prev=T;
      T.__eqN.forEach(function(m){
        if(prev.nextSibling!==m||(m.nodeType===3&&m.data!==m.__eqW)) ok=false;
        prev=m;
      });
      if(ok){
        T.data=T.__eqD;
        T.__eqN.forEach(function(m){m.parentNode.removeChild(m);});
      }
      delete T.__eqN;delete T.__eqD;
    });
    [].slice.call(B.querySelectorAll('.an-eqat')).forEach(function(a){
      a.parentNode.replaceChild(document.createTextNode(eqRaw(a)),a);});
  }
  /* drawn off the page, all at once, then moved into their atoms */
  function eqDraw(todo){
    if(!todo.length) return;
    var st=document.createElement('div');
    st.className='an-eqat-stage';st.setAttribute('aria-hidden','true');
    todo.forEach(function(t){
      t.s=document.createElement('span');t.s.textContent=t.raw;
      st.appendChild(t.s);
    });
    document.body.appendChild(st);
    Promise.resolve(typeset(st)).then(function(){
      todo.forEach(function(t){
        var c=t.s.querySelector('mjx-container');
        if(!c) return;
        /* (its spoken copy would read twice to whatever walks the words;
           the atom's label says it) */
        var m=c.querySelector('mjx-assistive-mml');
        if(m) m.parentNode.removeChild(m);
        EQ_MADE[t.raw]=c.cloneNode(true);
        if(!t.v.isConnected) return;
        eqQuiet(t.v.closest('.an-tx'),function(){
          t.v.textContent='';t.v.removeAttribute('data-raw');
          t.v.appendChild(c);
        });
      });
      if(st.parentNode) st.parentNode.removeChild(st);
    });
  }
  /* a place in a line as the count of its characters before it, an atom
     counting as its code: the same place once the line is open */
  function eqOff(B,node,off){
    try{
      var r=document.createRange();r.setStart(B,0);r.setEnd(node,off);
      var f=r.cloneContents();
      [].slice.call(f.querySelectorAll('.an-eqat')).forEach(function(a){
        a.parentNode.replaceChild(document.createTextNode(eqRaw(a)),a);});
      return f.textContent.length;
    }catch(e){return -1;}
  }
  function eqAt(B,k){
    var w=document.createTreeWalker(B,NodeFilter.SHOW_TEXT,null),n;
    while((n=w.nextNode())){
      var len=n.data.length,pe=n.parentNode;
      var lock=pe!==B&&pe.closest?pe.closest('[contenteditable="false"]'):null;
      if(lock&&!B.contains(lock)) lock=null;
      if(k<=len){
        if(!lock) return {n:n,o:k};
        var p=lock.parentNode;
        return {n:p,o:[].indexOf.call(p.childNodes,lock)+1};
      }
      k-=len;
    }
    return {n:B,o:B.childNodes.length};
  }
  function eqSel(a,b){
    var r=document.createRange();
    r.setStart(a.n,a.o);r.setEnd(b.n,b.o);
    var s=window.getSelection();s.removeAllRanges();s.addRange(r);
  }
  function eqSync(){
    var el=activeTextEditable();
    if(!el||!el.__eqOn) return;
    var sel=window.getSelection();
    if(!sel||!sel.rangeCount) return;
    var r=sel.getRangeAt(0);
    if(!el.contains(r.startContainer)||!el.contains(r.endContainer)) return;
    var a=eqLine(el,r.startContainer),
      b=r.collapsed?a:eqLine(el,r.endContainer),open=[];
    if(a===b){if(a) open=[a];}
    else{
      var ls=eqLines(el),i=ls.indexOf(a),k=ls.indexOf(b);
      open=(i<0||k<0)?ls:ls.slice(Math.min(i,k),Math.max(i,k)+1);
    }
    var was=el.__eqOpen||[];
    if(!el.__eqAll&&open.length===was.length
       &&open.every(function(B,q){return B===was[q];})) return;
    var shut=open.some(function(B){return B.querySelector('.an-eqat');});
    var ka=shut&&a?eqOff(a,r.startContainer,r.startOffset):-1,
      kb=shut&&b?eqOff(b,r.endContainer,r.endOffset):-1;
    eqQuiet(el,function(){
      var todo=[];
      open.forEach(eqOpen);
      (el.__eqAll?eqLines(el):was).forEach(function(B){
        if(open.indexOf(B)<0&&el.contains(B)) eqCut(B,todo);});
      el.__eqAll=false;el.__eqOpen=open;
      if(ka>=0&&kb>=0) eqSel(eqAt(a,ka),eqAt(b,kb));
      eqDraw(todo);
    });
  }
  function eqSoon(){
    if(eqT) return;
    eqT=requestAnimationFrame(function(){eqT=0;eqSync();});
  }
  /* every line open (an undo, the box left) */
  function eqOpenAll(el){
    if(!el.querySelector('.an-eqat')) return;
    eqQuiet(el,function(){
      var seen=[];
      [].slice.call(el.querySelectorAll('.an-eqat')).forEach(function(a){
        var B=eqLine(el,a);
        if(B&&seen.indexOf(B)<0){seen.push(B);eqOpen(B);}
      });
    });
    el.__eqAll=true;el.__eqOpen=[];
  }
  /* Backspace or Delete at a line's edge joins two lines: the other one is
     opened first, so what the browser moves is never an atom. An arrow
     key leaving a line opens the one it goes to, so a line that is only
     an equation is not stepped over. */
  var EQ_KEYS={Backspace:-1,ArrowLeft:-1,ArrowUp:-1,
    Delete:1,ArrowRight:1,ArrowDown:1};
  function eqKey(e){
    var dir=EQ_KEYS[e.key];
    if(!dir||e.shiftKey&&e.key.indexOf('Arrow')<0) return;
    var el=e.currentTarget;
    if(!el.__eqOn) return;
    var sel=window.getSelection();
    if(!sel||!sel.rangeCount||!sel.isCollapsed) return;
    var r=sel.getRangeAt(0),B=eqLine(el,r.startContainer);
    if(!B) return;
    var back=dir<0;
    if(e.key==='ArrowUp'||e.key==='ArrowDown'){
      /* only from the line's first row up, or its last row down */
      var rc=r.getClientRects()[0],lb=B.getBoundingClientRect();
      if(rc&&rc.height&&(back?rc.top-lb.top>rc.height*0.6
                         :lb.bottom-rc.bottom>rc.height*0.6)) return;
    } else {
      var k=eqOff(B,r.startContainer,r.startOffset);
      if(back?k!==0:k!==eqOff(B,B,B.childNodes.length)) return;
    }
    var ls=eqLines(el),i=ls.indexOf(B),O=ls[back?i-1:i+1];
    if(!O||!O.querySelector('.an-eqat')) return;
    eqQuiet(el,function(){eqOpen(O);});
    if((el.__eqOpen||[]).indexOf(O)<0) (el.__eqOpen||[]).push(O);
  }
  /* a click on an equation: its line opens with the caret in its code,
     before the mark that closes it */
  function eqPress(e){
    var at=e.target&&e.target.closest&&e.target.closest('.an-eqat');
    if(!at) return;
    var el=at.closest('.an-tx');
    if(!el||!el.isContentEditable||!el.__eqOn) return;
    e.preventDefault();
    if(e.type!=='pointerdown') return;
    var B=eqLine(el,at);
    if(!B) return;
    var raw=eqRaw(at),p=at.parentNode,
      k=eqOff(B,p,[].indexOf.call(p.childNodes,at));
    var end=/(\$\$|\\\]|\\\))$/.test(raw)?2:/\$$/.test(raw)?1
      :(/\\end\s*\x7b[^\x7d]*\x7d$/.exec(raw)||[''])[0].length;
    eqQuiet(el,function(){eqOpen(B);});
    var pt=eqAt(B,k+raw.length-end);
    eqSel(pt,pt);
  }
  /* the box opened for typing: its equations drawn now, before the caret
     is placed, so a click lands where the equation was seen */
  function eqStart(el){
    if(el.__eqOn) return;
    if(!eqWired){
      eqWired=true;
      document.addEventListener('selectionchange',eqSoon);
      document.addEventListener('pointerdown',eqPress,true);
      document.addEventListener('mousedown',eqPress,true);
    }
    if(!el.__eqKey){el.__eqKey=1;el.addEventListener('keydown',eqKey);}
    el.__eqOn=true;el.__eqOpen=[];el.__eqAll=false;
    var s=el.textContent||'';
    if(s.indexOf('$')<0&&s.indexOf('\\')<0) return;
    eqQuiet(el,function(){
      var todo=[];
      eqLines(el).forEach(function(B){eqCut(B,todo);});
      eqDraw(todo);
    });
    eqSoon();
  }
  function eqStop(el){
    if(!el.__eqOn) return;
    eqOpenAll(el);
    el.__eqOn=false;el.__eqOpen=null;
  }
  /* an editor's words into the page it is turned to */
  function paraCommit(a,n,el){
    parasStore(a,n,parasParse(sanitizeRich(el.innerHTML).html,null));
  }
  /* Every paragraph of a box, which may be the one being typed in: its own
     words are changed then as well, since they are stored again when it is
     drawn anew. fn(p, i, page) is asked for both, so it says what a
     paragraph is to be and not how it differs. */
  function parasEvery(a,fn){
    var el=activeTextEditable(),n;
    if(el&&!txOwnA(el)&&txBoxOf(el)===a){
      n=textAt(pres.slides[cur],a); if(!(n>0)) n=0;
      paraEls(el).forEach(function(e,i){
        var p=paraAttrs(e);fn(p,i,n);paraAttrsSet(e,p);});
      paraCommit(a,n,el);
    }
    parasEdit(a,fn);
  }
  /* colour just the highlighted run inside the text box being edited;
     returns false when there is no live selection to recolour */
  /* ---- Editing the highlighted run ----
     The write-back is the fiddly part (sanitise, find which page of a
     multi-page box is showing, write both the plain text and the rich
     html), so it is shared by every control that edits a run rather than
     copied. Returns false when there is no caret selection, which tells
     the caller to fall back to the box-level property. */
  function richSelectionEdit(run){
    var el=activeTextEditable();
    if(!el||!(selectionInside(el)||txOwnCaret(el))) return false;
    histSettle();   /* the typing is its own history entry, under this one */
    /* with changes tracked, a logbook's words say their look changed: one
       step of the words' undo with the command (57q) */
    var fc=typeof lbFcBefore==='function'?lbFcBefore(el):null;
    if(fc){
      lbFcBusy=true;
      try{edOneStep(el,function(){run();lbFcAfter(el,fc);});}
      finally{lbFcBusy=false;}
    } else if(typeof jnTitleWeigh==='function') jnTitleWeigh(el,run);  /* 59b */
    else run();
    if(txOwnA(el)){txCommitTo(el);return true;}   /* a note's words */
    var s=pres.slides[cur],a=annotByIdx(s,selAnnot);
    if(a){
      /* write to the page the box is turned to, not always page one.
         renderAnnots binds the editor's get/set to textAt(s,a) via
         textPage/textPageSet; assigning a.text/a.html directly would
         overwrite page one with page two's words. textAt returns 0 for a
         single-page box and for the title/subtitle annots. */
      var n=textAt(s,a); if(!(n>0)) n=0;
      paraCommit(a,n,el);
      markDirty();
    }
    return true;
  }
  /* A mark the browser can only make as CSS: a colour, a size, a typeface.
     Whether it writes tags or CSS is one switch for the whole document, and
     its own Ctrl+B reads it, so the switch is off again after each: a bold
     written as CSS is one sanitizeRich takes away. */
  function cssMark(run){
    try{document.execCommand('styleWithCSS',false,true);}catch(e){}
    try{run();}catch(e){}
    try{document.execCommand('styleWithCSS',false,false);}catch(e){}
  }
  /* B / I / U / S on the highlighted words. styleWithCSS FALSE on
     purpose: we want real <b>/<i>/<u>/<strike> tags; sanitizeRich
     canonicalises Chromium's obsolete <strike> spelling to <s>. With it
     true the browser emits
     <span style="font-weight:bold">, and sanitizeRich strips every
     inline style except colour -- so the run would look right until the
     next blur and then quietly lose its weight. */
  function runStyleSelection(cmd){
    if(lbTblEach(function(){runStyleSelection(cmd);},cmd)) return true;
    return richSelectionEdit(function(){
      function go(){
        try{document.execCommand('styleWithCSS',false,false);}catch(e){}
        try{document.execCommand(cmd,false,null);}catch(e){}
      }
      /* (a line the whole box has is its words' first, or the browser could
         not take it off these: boxLineDown) */
      var key={underline:'u',strikeThrough:'strike'}[cmd],
        el=key&&activeTextEditable(),s=pres.slides[cur],
        a=el&&!txOwnA(el)&&!el.classList.contains('lb-tx')
          ?annotByIdx(s,selAnnot):null,down=null;
      if(!a||!boxLineOf(a,key)){go();return;}
      edOneStep(el,function(){
        down=boxLineDown(a,key,el,Math.max(0,textAt(s,a)));go();});
      if(down) edAlso(el,down);
    });
  }
  /* B, I, U or S with only a caret in the words, as in Word: the word the
     caret is in takes the look, and between words the next words typed
     do. The box keeps its own look and stays open; toggling the whole box
     from a caret shut the box and read as the bold coming and going. */
  var RUN_WORD_CH=/[^\s.,;:!?()[\]{}"“”‘]/;
  function runStyleCaret(cmd){
    var el=activeTextEditable(),sel=window.getSelection();
    if(!el||!sel||!sel.rangeCount||!sel.isCollapsed
       ||!el.contains(sel.anchorNode)) return false;
    var node=sel.anchorNode,off=sel.anchorOffset;
    var t=node.nodeType===3?node.nodeValue:'';
    if(!(off>0&&off<t.length&&RUN_WORD_CH.test(t.charAt(off-1))
         &&RUN_WORD_CH.test(t.charAt(off)))){
      /* between words: the browser keeps the look for the next typed */
      try{document.execCommand('styleWithCSS',false,false);}catch(e){}
      try{document.execCommand(cmd,false,null);}catch(e){}
      return true;
    }
    var a=off,b=off;
    while(a>0&&RUN_WORD_CH.test(t.charAt(a-1))) a--;
    while(b<t.length&&RUN_WORD_CH.test(t.charAt(b))) b++;
    var r=document.createRange();r.setStart(node,a);r.setEnd(node,b);
    sel.removeAllRanges();sel.addRange(r);
    if(!runStyleSelection(cmd)) return false;
    /* the caret back where it was in the word */
    try{
      sel.collapseToStart();
      for(var k=a;k<off;k++) sel.modify('move','forward','character');
    }catch(e){}
    return true;
  }
  /* The highlighter: a marker colour behind the highlighted words, or
     none, which takes it off. Words that have a highlight keep its style,
     and others take the style last chosen (20d, which writes them: one
     span marked data-hl, so the sanitizer can tell a highlight from a
     pasted background). It commits the same way as colorSelection. */
  var HL_MARKS=[['#fff176','Yellow'],['#aef0b4','Green'],['#9ee7f5','Blue'],
    ['#ffb3d1','Pink'],['#ffd08a','Orange']];
  function highlightSelection(col){
    if(lbTblEach(function(){highlightSelection(col);})) return true;
    /* (a caret in a document's words: its word, or what is typed next) */
    if(lbCaretWord(true)==='none'){lbNextSet('hl',col);return true;}
    var el=activeTextEditable();
    if(!el||!selectionInside(el)) return false;
    histSettle();
    hlsLive(el,runOffsets(el,window.getSelection().getRangeAt(0)),
      function(f){return col?hlsAgain(f,col):null;});
    if(txOwnA(el)){txCommitTo(el);return true;}   /* a note's words */
    var s=pres.slides[cur],a=annotByIdx(s,selAnnot);
    if(a){
      var n=textAt(s,a); if(!(n>0)) n=0;
      paraCommit(a,n,el);
      markDirty();
    }
    return true;
  }
  /* a stored paragraph's words with one marker behind them all, or with
     every marker off */
  function hlWords(h,col,g){
    var t=document.createElement('template');t.innerHTML=h||'';
    hlsWrap(t.content,0,t.content.textContent.length,
      function(f){return col?hlsAgain(f,col):null;},g);
    return sanitizeRich(t.innerHTML).html;
  }
  /* a box selected with nothing highlighted: every word in it, the same
     rule B, I and U follow; with several selected, every text box's */
  function highlightBox(col){
    if(activeTextEditable()||typeof selAnnot!=='number') return false;
    function can(a){return !!a&&a.k==='text'&&!a.md&&!a.maths;}
    var an=pres.slides[cur].annots||[];
    if(selSet.filter(function(i){return can(an[i]);}).length>1){
      fmtApply(function(a){
        if(!can(a)) return;
        var g=hlsGround(a,pres.slides[cur]);
        parasEdit(a,function(p){p.h=hlWords(p.h,col,g);});});
      return true;
    }
    var l=stage.querySelector('.annot-layer');
    var nt=l&&l.querySelector('.an-item[data-idx="'+selAnnot+'"] .an-tx');
    if(!nt||!nt._beginEdit) return false;
    nt._beginEdit();nt.focus();
    window.getSelection().selectAllChildren(nt);
    var ok=highlightSelection(col);
    nt.blur();
    return ok;
  }
  /* the marker row, for the Text colour door and the mini toolbar */
  function hlRow(host,compact){
    var row=document.createElement('div');
    row.className='hl-row'+(compact?' hl-compact':'');
    HL_MARKS.forEach(function(m){
      var b=document.createElement('button');
      b.type='button';b.className='hl-sw';b.dataset.hl=m[0];
      b.id=compact?'':('fmt-hl-'+m[1].toLowerCase());
      if(!b.id) b.removeAttribute('id');
      b.style.background=m[0];
      b.title=m[1]+' highlight';
      b.setAttribute('aria-label',m[1]+' highlight');
      row.appendChild(b);
    });
    var no=document.createElement('button');
    no.type='button';no.className='dbtn hl-none';no.dataset.hl='';
    if(!compact) no.id='fmt-hl-none';
    /* words with the icon, on the mini toolbar too */
    no.innerHTML=bic('none')+(compact?' None':' No highlight');
    no.title='Take the highlight off';
    no.setAttribute('aria-label','No highlight');
    row.appendChild(no);
    row.addEventListener('mousedown',function(e){e.preventDefault();});
    /* a marker previews on the words, as a colour does */
    row.addEventListener('mouseover',function(e){
      var b=e.target.closest&&e.target.closest('.hl-sw');
      if(b) pvMark(b.dataset.hl);
    });
    row.addEventListener('mouseleave',function(){pvEnd(false);cpPreview();});
    row.addEventListener('click',function(e){
      var b=e.target.closest&&e.target.closest('[data-hl]');
      if(!b) return;
      e.stopPropagation();
      pvEnd(false);
      cpRunBack();       /* the colour menu's Hex box may have closed the box */
      /* the words are drawn already. A redraw would shut the box and drop
         the selection, and the bar with it */
      if(highlightSelection(b.dataset.hl)||highlightBox(b.dataset.hl)){
        if(typeof showFmt==='function') showFmt();
      } else toast('Highlight some words first');
      var om=row.closest('.sh-menu'); if(om) overlayHide(om);
    });
    host.appendChild(row);
    return row;
  }
  function colorSelection(col){
    if(lbTblEach(function(){colorSelection(col);})) return true;
    /* (a caret in a document's words: its word, or what is typed next) */
    if(lbCaretWord(true)==='none'){lbNextSet('color',col);return true;}
    var el=activeTextEditable();
    if(!el||!selectionInside(el)) return false;
    histSettle();   /* as richSelectionEdit */
    /* a deck colour is a name (@accent) only this page can read, so it is
       resolved here; the browser would ignore it */
    tfxPlain(el,function(){cssMark(function(){
      document.execCommand('foreColor',false,tokVal(col)||col);});});
    if(txOwnA(el)){txCommitTo(el);return true;}   /* a note's words */
    var s=pres.slides[cur],a=annotByIdx(s,selAnnot);
    if(a){
      /* write to the page the box is turned to, not always page one.
         renderAnnots binds the editor's get/set to textAt(s,a) via
         textPage/textPageSet; assigning a.text/a.html directly would
         overwrite page one with page two's words. textAt returns 0 for a
         single-page box and for the title/subtitle annots. */
      var n=textAt(s,a); if(!(n>0)) n=0;
      paraCommit(a,n,el);
      markDirty();
    }
    return true;
  }
  /* ---- A size for the highlighted words ----
     The words take a size of their own, in em of the box's so it scales
     with the page as a.size does. It is applied through the run the
     browser makes for a font size, re-expressed against its own parent so
     nesting never compounds. The box's size is A- and A+ on the ribbon;
     this is the words'. */
  /* the size the size boxes (the ribbon's and the pop-up's) show and set:
     the highlighted words', or, with none highlighted, the box's */
  function wordsHeld(){
    var el=activeTextEditable(),sel=window.getSelection();
    return !!(el&&sel&&sel.rangeCount&&!sel.isCollapsed
      &&selectionInside(el));
  }
  function selRunPt(){
    var el=activeTextEditable(); if(!el) return 0;
    var s=pres.slides[cur],a=txBoxOf(el); if(!a) return 0;
    var sel=window.getSelection(); if(!sel||!sel.rangeCount) return 0;
    var nx=lbNextAt(el); if(nx&&nx.size) return nx.size;
    var n=sel.getRangeAt(0).startContainer;
    if(n.nodeType===3) n=n.parentNode;
    /* a selection that starts at the very end of one run starts in the
       next one's words */
    var r0=sel.getRangeAt(0);
    if(r0.startContainer.nodeType===3
       &&r0.startOffset>=r0.startContainer.nodeValue.length){
      var w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT,null);
      w.currentNode=r0.startContainer;
      var nx=w.nextNode(); if(nx&&r0.intersectsNode(nx)) n=nx.parentNode;
    }
    if(!el.contains(n)) n=el;
    var bx=parseFloat(getComputedStyle(el).fontSize)||16;
    var px=parseFloat(getComputedStyle(n).fontSize)||bx;
    return sizePt(a.size||2.6)*txFitOf(el)*px/bx;
  }
  /* Shrink to fit draws a box's words smaller than its size says, as a
     factor on the box (--an-fit, fitEach). The size boxes show and set
     the size on screen, so they take it in. */
  function txFitOf(el){
    var it=el&&el.closest?el.closest('.an-item'):null;
    return (it&&parseFloat(it.style.getPropertyValue('--an-fit')))||1;
  }
  /* The sizes the words are drawn at, in points as a size box shows them:
     the highlighted words', or, with none, every word of the box (the one
     being typed in, or else the selected one). A logbook's column and a
     note are documents, not boxes: with no words highlighted they show
     the size at the caret, as Word does. Words given a size of their own
     and shrink to fit both count. {lo, hi}, or null. */
  function drawnPts(idx){
    /* `idx`: a selected box to measure, where it is not the primary */
    var el=idx==null?activeTextEditable():null,a=null,box=el,r=null;
    if(idx==null) idx=selAnnot;
    if(el){
      var hi0=el.closest?el.closest('.an-item[data-idx]'):null;
      a=txOwnA(el)||(hi0&&/^\d+$/.test(hi0.getAttribute('data-idx'))
        ?(pres.slides[cur].annots||[])[+hi0.getAttribute('data-idx')]
        :txBoxOf(el));
      if(wordsHeld()) r=window.getSelection().getRangeAt(0);
    } else if(typeof idx==='number'){
      a=annotByIdx(pres.slides[cur],idx);
      var layer=stage.querySelector('.annot-layer');
      var it=layer&&layer.querySelector('.an-item[data-idx="'+idx+'"]');
      box=it&&(it.querySelector('.an-tx')||it);
    }
    if(!a||!box) return null;
    var base=sizePt(a.size||2.6)*txFitOf(box);
    var bx=parseFloat(getComputedStyle(box).fontSize)||16;
    if(el&&!r&&(txOwnA(el)||(isLogbook()&&el.closest&&el.closest('.lb-tx')))){
      var cs=window.getSelection(),cn=cs&&cs.rangeCount?cs.anchorNode:null;
      if(cn&&el.contains(cn)){
        var ce=cn.nodeType===3?cn.parentNode:cn,nx=lbNextAt(el);
        if(nx&&nx.size) return {lo:ptShow(nx.size),hi:ptShow(nx.size)};
        var at=ptShow(base*(parseFloat(getComputedStyle(ce).fontSize)||bx)/bx);
        return {lo:at,hi:at};
      }
    }
    var lo=Infinity,hi=0,n;
    var w=document.createTreeWalker(box,NodeFilter.SHOW_TEXT,null);
    while((n=w.nextNode())){
      if(!n.nodeValue.trim()) continue;
      /* words the highlight holds, not ones it only touches: a line
         highlighted by a triple click ends at the start of the next */
      if(r){
        var nr=document.createRange();nr.selectNodeContents(n);
        if(r.compareBoundaryPoints(Range.START_TO_END,nr)<=0
           ||r.compareBoundaryPoints(Range.END_TO_START,nr)>=0) continue;
      }
      var px=parseFloat(getComputedStyle(n.parentNode).fontSize)||bx;
      var pt=ptShow(base*px/bx);
      if(pt<lo) lo=pt;
      if(pt>hi) hi=pt;
    }
    if(!hi){lo=hi=ptShow(base);}
    return {lo:lo,hi:hi};
  }
  /* ...and over everything selected that has a text size. A table and a
     code box are read from the size they keep. */
  function selPts(){
    var ix=selIdxs(),lo=Infinity,hi=0;
    if(activeTextEditable()||!ix.length) return drawnPts();
    ix.forEach(function(i){
      var a=annotByIdx(pres.slides[cur],i);
      if(!a||!wordsTake(a,'size')) return;
      var p=ptShow(sizePt(a.k==='code'?cbSize(a):a.size||2.2));
      var d=a.k==='text'?drawnPts(i):{lo:p,hi:p};
      if(!d) return;
      lo=Math.min(lo,d.lo);hi=Math.max(hi,d.hi);
    });
    return hi?{lo:lo,hi:hi}:null;
  }
  /* A size box showing drawnPts: one size as its number, several as the
     smallest with a plus, which a number box can only hold as its
     placeholder */
  function ptFieldShow(inp,d){
    if(!inp) return;
    if(!d){inp.value='';inp.placeholder='';return;}
    if(d.lo===d.hi){inp.value=String(d.lo);inp.placeholder='';return;}
    inp.value='';inp.placeholder=d.lo+'+';
  }
  /* The run the browser has just marked, as a span. It marks a span or a
     font of its own, or, where the highlighted words are exactly a run
     that is already there (bold words, a link), that run: which keeps what
     it is, and is given a span inside it for what the words are given.
     `prop`: the style the mark was made in. */
  function txRunSpan(sp,prop){
    if(sp.tagName==='SPAN') return sp;
    var ns=document.createElement('span');
    while(sp.firstChild) ns.appendChild(sp.firstChild);
    if(sp.tagName==='FONT'){
      if(sp.getAttribute('color')) ns.style.color=sp.getAttribute('color');
      sp.parentNode.replaceChild(ns,sp);
      return ns;
    }
    sp.style[prop]='';
    if(!(sp.getAttribute('style')||'').trim()) sp.removeAttribute('style');
    sp.appendChild(ns);
    return ns;
  }
  /* The words highlighted again, over the runs just given a size or a
     face: words moved into a span of their own are let go of by the
     selection, and the bar beside them would go with it. `runs`: [the run
     as the browser marked it, the span it now is]. */
  function txRunsKeep(runs){
    if(!runs.some(function(x){return x[0]!==x[1];})) return;
    var l=runs.map(function(x){return x[1];}).filter(function(x){
      return x.isConnected;});
    if(!l.length) return;
    var r=document.createRange(),z=l[l.length-1];
    r.setStart(l[0],0);r.setEnd(z,z.childNodes.length);
    var s=window.getSelection();
    s.removeAllRanges();s.addRange(r);
  }
  function txNodesIn(el){
    var w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT,null),l=[],n;
    while((n=w.nextNode())) l.push(n);
    return l;
  }
  /* `step` (A+ / A-: 1 or -1) steps each run from its own size, so a
     heading highlighted with its text stays the larger; without it every
     highlighted word takes `pt` */
  function sizeSelection(pt,step){
    if(lbTblEach(function(){sizeSelection(pt,step);})) return true;
    var el=activeTextEditable();
    if(!el||!selectionInside(el)) return false;
    var s=pres.slides[cur],a=txBoxOf(el); if(!a) return false;
    var boxPt=sizePt(a.size||2.6)*txFitOf(el);
    pt=sizePt(sizeClamp(ptSize(pt)));
    histSettle();   /* as richSelectionEdit */
    var bx=parseFloat(getComputedStyle(el).fontSize)||16;
    var want=bx*pt/boxPt,had=[],lit=[],moved=false;
    /* what the words at a place were drawn at before the browser's mark,
       which takes the place of the size they had */
    function hadAt(node){
      var at=0,px=0;
      txNodesIn(el).some(function(n){
        if(n===node) return true;
        at+=n.nodeValue.length;return false;});
      had.some(function(h){px=h[1];return at<h[0];});
      return px||bx;
    }
    function stepped(own,par){
      var ptOwn=own/bx*boxPt;
      var ptTo=sizePt(sizeClamp(ptSize(ptStep(ptOwn,step))));
      return ptOwn>0?Math.round(ptTo/ptOwn*own/par*10000)/10000:1;
    }
    /* the browser's mark and the run made of it are one step of the box's
       undo: apart, Ctrl+Z stopped at the mark, drawn at the largest size */
    edOp(el,function(){
      [].slice.call(el.querySelectorAll('*')).forEach(function(sp){
        var big=(sp.tagName==='FONT'&&sp.getAttribute('size')==='7')
          ||/xxx-large/.test((sp.style&&sp.style.fontSize)||'');
        if(!big) return;
        var was=sp;
        lit=lit.concat(txNodesIn(sp));
        sp=txRunSpan(sp,'fontSize');
        if(sp!==was) moved=true;
        sp.style.fontSize='';
        var par=parseFloat(getComputedStyle(sp.parentNode).fontSize)||bx;
        var em=Math.round(want/par*10000)/10000;
        if(step){
          /* its own size, one step on; words of several sizes that the
             mark made one run each keep their own */
          var own=txNodesIn(sp).filter(function(n){return n.nodeValue;})
            .map(function(n){return [n,hadAt(n)];});
          if(own.some(function(o){return Math.abs(o[1]-own[0][1])>0.01;})){
            own.forEach(function(o){
              var e2=stepped(o[1],par),one;
              if(Math.abs(e2-1)<0.001) return;
              moved=true;
              one=document.createElement('span');
              one.style.fontSize=e2+'em';
              o[0].parentNode.insertBefore(one,o[0]);one.appendChild(o[0]);
            });
            return;
          }
          em=stepped(own.length?own[0][1]:par,par);
        }
        if(Math.abs(em-1)<0.001){
          /* back to the size around it: no run needed */
          if(!sp.getAttribute('style')){
            moved=true;
            while(sp.firstChild) sp.parentNode.insertBefore(sp.firstChild,sp);
            sp.parentNode.removeChild(sp);
          }
          return;
        }
        sp.style.fontSize=em+'em';
      });
    },function(){
      var end=0;
      if(step) had=txNodesIn(el).map(function(n){
        end+=n.nodeValue.length;
        return [end,parseFloat(getComputedStyle(n.parentNode).fontSize)||bx];});
      cssMark(function(){document.execCommand('fontSize',false,'7');});
    });
    /* highlighted still, whatever became of the runs: a press after this
       one is for the same words */
    if(moved&&lit.length){
      var z=lit[lit.length-1];
      edSelPut({sc:lit[0],so:0,ec:z,eo:z.nodeValue.length});
    }
    txCommitTo(el,a);
    return true;
  }
  /* A typeface for some words. The highlighted words become a run with
     data-font (the font list's id), drawn in that face; the box's own face
     removes it. Runs inside take the new face. It works like sizeSelection:
     the browser wraps the words and this marks the wrapper. */
  function fontSelection(id){
    if(lbTblEach(function(){fontSelection(id);})) return true;
    var el=activeTextEditable();
    if(!el||!selectionInside(el)) return false;
    var sel=window.getSelection();
    if(!sel||!sel.rangeCount||sel.isCollapsed) return false;
    var s=pres.slides[cur],a=txBoxOf(el); if(!a) return false;
    var boxFace=a.font||'sans';
    histSettle();
    var runs=[];
    /* one step of the box's undo, mark and run together (sizeSelection) */
    edOp(el,function(){
      [].slice.call(el.querySelectorAll('*')).forEach(function(sp){
        var mk=(sp.tagName==='FONT'&&sp.getAttribute('face')==='jvfontmark')
          ||/jvfontmark/.test((sp.style&&sp.style.fontFamily)||'');
        if(!mk) return;
        var was=sp;
        sp=txRunSpan(sp,'fontFamily');
        runs.push([was,sp]);
        sp.style.fontFamily='';
        [].slice.call(sp.querySelectorAll('[data-font]')).forEach(function(d){
          d.removeAttribute('data-font');d.style.fontFamily='';});
        if(id===boxFace){
          sp.removeAttribute('data-font');
          if(!(sp.getAttribute('style')||'').trim()){
            while(sp.firstChild) sp.parentNode.insertBefore(sp.firstChild,sp);
            sp.parentNode.removeChild(sp);
          }
          return;
        }
        sp.setAttribute('data-font',id);sp.style.fontFamily=fontCss(id);
      });
    },function(){
      cssMark(function(){
        document.execCommand('fontName',false,'jvfontmark');});
    });
    txRunsKeep(runs);
    txCommitTo(el,a);
    return true;
  }
  /* the face at the start of the highlighted words */
  function selRunFont(){
    var el=activeTextEditable(),sel=window.getSelection();
    var a=txBoxOf(el);
    var face=(a&&a.font)||'sans';
    if(!el||!sel||!sel.rangeCount) return face;
    var nx=lbNextAt(el); if(nx&&nx.font) return nx.font;
    var n=sel.getRangeAt(0).startContainer;
    for(;n&&n!==el;n=n.parentNode)
      if(n.nodeType===1&&n.getAttribute('data-font'))
        return n.getAttribute('data-font');
    return face;
  }
  /* A word style for some words (Emphasis, Term, Code). The highlighted
     words carry its name (data-cs), drawn by the deck's stylesheet
     (tstylesCss), so changing the style changes them all. Pressed again on
     words that already wear it, it removes it. */
  function selRunWordStyle(){
    var el=activeTextEditable(),sel=window.getSelection();
    if(!el||!sel||!sel.rangeCount) return '';
    var n=sel.getRangeAt(0).startContainer;
    for(;n&&n!==el;n=n.parentNode)
      if(n.nodeType===1&&n.getAttribute('data-cs'))
        return n.getAttribute('data-cs');
    return '';
  }
  function wordStyleSelection(id){
    if(!TSTYLE_WORD[id]) return false;
    if(lbTblEach(function(){wordStyleSelection(id);})) return true;
    lbCaretWord();
    var el=activeTextEditable();
    if(!el||!selectionInside(el)) return false;
    var sel=window.getSelection();
    if(!sel||!sel.rangeCount||sel.isCollapsed) return false;
    var s=pres.slides[cur],a=txBoxOf(el); if(!a) return false;
    histSettle();
    function unwrap(sp){
      while(sp.firstChild) sp.parentNode.insertBefore(sp.firstChild,sp);
      sp.parentNode.removeChild(sp);
    }
    edOneStep(el,function(){
    if(selRunWordStyle()===id){
      var r=sel.getRangeAt(0);
      [].slice.call(el.querySelectorAll('span[data-cs="'+id+'"]'))
        .forEach(function(sp){if(r.intersectsNode(sp)) unwrap(sp);});
    } else {
      cssMark(function(){
        document.execCommand('fontName',false,'jvcsmark');});
      [].slice.call(el.querySelectorAll('span,font')).forEach(function(sp){
        var mk=(sp.tagName==='FONT'&&sp.getAttribute('face')==='jvcsmark')
          ||/jvcsmark/.test(sp.style.fontFamily||'');
        if(!mk) return;
        if(sp.tagName==='FONT'){
          var ns=document.createElement('span');
          while(sp.firstChild) ns.appendChild(sp.firstChild);
          if(sp.getAttribute('color')) ns.style.color=sp.getAttribute('color');
          sp.parentNode.replaceChild(ns,sp);sp=ns;
        }
        sp.style.fontFamily='';
        if(!(sp.getAttribute('style')||'').trim()) sp.removeAttribute('style');
        /* one style at a time: any worn inside comes off */
        [].slice.call(sp.querySelectorAll('[data-cs]')).forEach(function(d){
          d.removeAttribute('data-cs');
          if(!d.attributes.length) unwrap(d);
        });
        sp.setAttribute('data-cs',id);
      });
    }
    });
    txCommitTo(el,a);
    return true;
  }
  /* ---- Clear formatting and change case ----
     PowerPoint's eraser (Ctrl+Space) and its Aa (Shift+F3 steps through
     the cases). Both follow the rule B, I and U follow: the highlighted
     words while typing, the whole box otherwise.
     A whole box goes back to its text style (Body when it has none, which
     is what every drawn box starts with); that is the editor's default
     formatting. A paragraph's alignment, spacing and bullets, and the
     box's fill and edge, are not formatting of the words and are left
     alone, as PowerPoint's Ctrl+Space leaves them. */
  /* the box being typed in, rich or plain: a title, a subtitle and a
     Markdown box edit as plain text, and a case change, or a caret kept
     across a redraw, means them as well (activeTextEditable is the rich
     ones alone, because only those can hold a run of bold) */
  function liveTextEditable(){
    var ae=document.activeElement;
    return (ae&&ae.classList&&ae.classList.contains('an-tx')
      &&ae.isContentEditable)?ae:null;
  }
  /* where the caret is, as characters into the box, and back again --
     the node it sat in may not survive what happens in between */
  function caretAt(el){
    try{
      var sel=window.getSelection();
      if(!sel||!sel.rangeCount) return null;
      var r=sel.getRangeAt(0),pre=r.cloneRange();
      if(!el.contains(r.startContainer)) return null;
      pre.selectNodeContents(el);pre.setEnd(r.startContainer,r.startOffset);
      return {s:pre.toString().length,n:r.toString().length};
    }catch(e){return null;}
  }
  function caretPut(el,at){
    if(!el||!at) return;
    try{
      var walk=document.createTreeWalker(el,NodeFilter.SHOW_TEXT,null);
      var node,seen=0,rg=document.createRange(),started=false;
      while((node=walk.nextNode())){
        var len=node.nodeValue.length;
        if(!started&&seen+len>=at.s){
          rg.setStart(node,at.s-seen);started=true;}
        if(started&&seen+len>=at.s+at.n){
          rg.setEnd(node,at.s+at.n-seen);break;}
        seen+=len;
      }
      if(started){
        var sl=window.getSelection();sl.removeAllRanges();sl.addRange(rg);}
    }catch(e){}
  }
  /* the place in the words under a point of the screen, as a range with
     nothing in it, or null (Firefox has its own way to ask) */
  function rangeAtPoint(x,y){
    var r=null,p;
    try{
      if(document.caretRangeFromPoint) r=document.caretRangeFromPoint(x,y);
      else if(document.caretPositionFromPoint
              &&(p=document.caretPositionFromPoint(x,y))){
        r=document.createRange();r.setStart(p.offsetNode,p.offset);
      }
      if(r) r.collapse(true);
    }catch(e){r=null;}
    return r;
  }
  /* the caret where the pointer is in these words; false when the point is
     over none of them */
  function caretToPoint(el,x,y){
    var r=rangeAtPoint(x,y),sel=window.getSelection();
    if(!r||!el.contains(r.startContainer)) return false;
    sel.removeAllRanges();sel.addRange(r);
    return true;
  }
  /* the words and their lines without their looks: every inline wrapper
     comes off (bold, a colour, a highlight, a raised run, a face) and the
     structure stays -- the lines, and a list's items and marker kind */
  var PLAIN_DROP={b:1,strong:1,i:1,em:1,u:1,s:1,strike:1,sup:1,sub:1,
    font:1,span:1};
  function plainRuns(html){
    var t=document.createElement('template');t.innerHTML=String(html||'');
    [].slice.call(t.content.querySelectorAll('*')).reverse()
      .forEach(function(n){
        if(!PLAIN_DROP[(n.tagName||'').toLowerCase()]) return;
        while(n.firstChild) n.parentNode.insertBefore(n.firstChild,n);
        n.parentNode.removeChild(n);
      });
    return t.innerHTML;
  }
  /* a whole box's words, back to the style it wears */
  function clearBoxLook(a,which){
    if(!a) return;
    if(which==='t'||which==='s'){
      /* a title slide's two lines wear no style: their look is the one
         titleProps gives them on a fresh slide */
      ['b','i','u','strike','font'].concat(TFX_KEYS)
        .forEach(function(k){delete a[k];});
      a.size=(which==='t')?6:2.6;
      if(which==='s') a.color='@quiet'; else delete a.color;
      return;
    }
    if(a.k!=='text') return;
    var d=styleDef(a.style&&styleDef(a.style)?a.style:'body')||{};
    if(d.size) a.size=d.size;
    if(d.b) a.b=1; else delete a.b;
    if(d.i) a.i=1; else delete a.i;
    if(d.font) a.font=d.font; else delete a.font;
    if(d.color) a.color=d.color; else delete a.color;
    delete a.u;delete a.strike;
    TFX_KEYS.forEach(function(k){
      if(d[k]) a[k]=deep(d[k]); else delete a[k];});
    textPages(a).forEach(function(p,n){
      if(!p.h) return;
      var r=sanitizeRich(plainRuns(p.h));
      /* a line break inside a paragraph (Shift+Enter) is not a new
         paragraph, which is all the plain text could say */
      textPageSet(a,n,p.t,(r.rich||/<br\b/i.test(r.html))?r.html:'');
    });
  }
  /* the highlighted run, stripped by the browser's own removeFormat --
     it splits the bold or the colour at the run's edges, which is the
     fiddly half -- and committed like every other run edit */
  function clearRunSelection(){
    if(lbTblEach(function(){clearRunSelection();})) return true;
    return richSelectionEdit(function(){
      try{document.execCommand('removeFormat',false,null);}catch(e){}
      tfxClearRun(activeTextEditable());
    });
  }
  /* Change case. What each character becomes -- 'U', 'L' or '' to leave
     it -- is decided over the whole run of words, because a sentence or
     a word does not end where a text node does, and applied only where
     asked. Maths, code, a {field}, a [@citation] and a web address stay
     exactly as typed: upper-casing \alpha, {fig:a} or a link breaks it. */
  var CASE_MODES=[['sentence','Sentence case.'],['lower','lowercase'],
    ['upper','UPPERCASE'],['title','Capitalise Each Word'],
    ['toggle','tOGGLE cASE']];
  /* (maths: the formulas texFind finds) */
  var CASE_KEEP=new RegExp(['`[^`\\n]*`','\\{[^{}\\n]*\\}',
    '\\[@[^\\]\\n]*\\]','\\\\[a-zA-Z]+(\\{[^}\\n]*\\})?',
    '\\]\\([^)\\n]*\\)','(https?:\\/\\/|www\\.)[^\\s<>"]+',
    '[^\\s@<>"()]+@[^\\s@<>"()]+\\.[a-zA-Z]{2,}'].join('|'),'g');
  function caseIsLetter(c){return c.toUpperCase()!==c.toLowerCase();}
  function caseWordStart(str,i){
    if(i<=0) return true;
    var p=str.charAt(i-1);
    if(caseIsLetter(p)||/[0-9]/.test(p)) return false;
    /* don't, it's: an apostrophe between two letters is inside a word */
    if((p==='\''||p==='\u2019')&&i>1&&caseIsLetter(str.charAt(i-2)))
      return false;
    return true;
  }
  function caseMarks(str,mode){
    var n=str.length,out=[],keep=[],m,k;
    CASE_KEEP.lastIndex=0;
    while((m=CASE_KEEP.exec(str))){
      for(k=m.index;k<m.index+m[0].length;k++) keep[k]=1;
      if(!m[0].length) CASE_KEEP.lastIndex++;
    }
    texFind(str).forEach(function(f){
      for(k=f.at;k<f.end;k++) keep[k]=1;});
    var start=true,ended=false;
    for(var i=0;i<n;i++){
      var c=str.charAt(i);
      out[i]='';
      if(keep[i]){start=false;ended=false;continue;}
      if(!caseIsLetter(c)){
        if(c==='\n'){start=true;ended=false;}
        else if(/[.!?]/.test(c)) ended=true;
        else if(/\s/.test(c)){if(ended){start=true;ended=false;}}
        else if(/[0-9]/.test(c)){start=false;ended=false;}
        continue;
      }
      if(mode==='upper') out[i]='U';
      else if(mode==='lower') out[i]='L';
      else if(mode==='toggle') out[i]=(c===c.toUpperCase())?'L':'U';
      else if(mode==='title') out[i]=caseWordStart(str,i)?'U':'L';
      else out[i]=start?'U':'L';
      start=false;ended=false;
    }
    return out;
  }
  /* one character; a mapping that would change the length (ß to SS)
     leaves it alone, so every caret offset still means the same place */
  function caseChar(c,mk){
    if(!mk) return c;
    var x=(mk==='U')?c.toUpperCase():c.toLowerCase();
    return x.length===c.length?x:c;
  }
  function caseString(str,mode){
    str=String(str||'');
    var mk=caseMarks(str,mode),o='';
    for(var i=0;i<str.length;i++) o+=caseChar(str.charAt(i),mk[i]);
    return o;
  }
  /* Shift+F3's next step, PowerPoint's order: lowercase becomes
     Capitalise Each Word, that becomes uppercase, and uppercase comes
     back down to lowercase */
  function caseNext(sample){
    sample=String(sample||'');
    if(sample.toUpperCase()===sample&&sample.toLowerCase()!==sample)
      return 'lower';
    if(sample.toLowerCase()===sample) return 'title';
    return 'upper';
  }
  /* the text nodes of a box in reading order, with a line break where a
     line or a list item begins, so a sentence ends where a line does */
  function caseNodes(root){
    var list=[],full='';
    function brk(){if(full&&full.charAt(full.length-1)!=='\n') full+='\n';}
    (function walk(n){
      for(var c=n.firstChild;c;c=c.nextSibling){
        if(c.nodeType===3){list.push({n:c,at:full.length});full+=c.nodeValue;}
        else if(c.nodeType===1){
          if(c.tagName==='BR'){full+='\n';continue;}
          var blk=/^(DIV|P|LI|UL|OL|H[1-6])$/.test(c.tagName);
          if(blk) brk();
          walk(c);
          if(blk) brk();
        }
      }
    })(root);
    return {list:list,full:full};
  }
  /* change the case of a box's words in place: inside `range`, or all
     of them. Text nodes are rewritten, never replaced, so the bold and
     the colours around them stay exactly where they were. Every edit is
     worked out before the first is written: writing a node moves a live
     range's boundary inside it, and the range is what says where the
     next node's edit starts. */
  function caseDom(root,mode,range){
    var cn=caseNodes(root),mk=caseMarks(cn.full,mode),edits=[];
    cn.list.forEach(function(e){
      var t=e.n.nodeValue,from=0,to=t.length;
      if(range){
        if(!range.intersectsNode(e.n)) return;
        if(e.n===range.startContainer) from=range.startOffset;
        if(e.n===range.endContainer) to=range.endOffset;
      }
      var o=t.slice(0,from);
      for(var i=from;i<to;i++) o+=caseChar(t.charAt(i),mk[e.at+i]);
      o+=t.slice(to);
      if(o!==t) edits.push([e.n,o]);
    });
    edits.forEach(function(x){x[0].nodeValue=x[1];});
    return edits.length>0;
  }
  /* a whole box, in the model: every page of it, its plain words and its
     rich ones alike. An equation's words are LaTeX and are left alone. */
  function caseBox(a,which,s,mode){
    if(which==='t'){s.title=caseString(s.title,mode);return;}
    if(which==='s'){s.sub=caseString(s.sub,mode);return;}
    if(!a||a.k!=='text'||a.maths) return;
    textPages(a).forEach(function(p,n){
      var h='';
      if(p.h){
        var t=document.createElement('template');t.innerHTML=p.h;
        caseDom(t.content,mode,null);
        h=t.innerHTML;
      }
      textPageSet(a,n,caseString(p.t,mode),h);
    });
  }
  /* the words the next Shift+F3 is about, for deciding where it goes */
  function caseSample(){
    var el=liveTextEditable();
    if(el){
      var sel=window.getSelection();
      if(sel&&sel.rangeCount&&!sel.isCollapsed&&el.contains(sel.anchorNode))
        return sel.toString();
      return el.textContent||'';
    }
    var s=pres.slides[cur];
    if(selAnnot==='t') return (s&&s.title)||'';
    if(selAnnot==='s') return (s&&s.sub)||'';
    var a=s&&annotByIdx(s,selAnnot);
    return (a&&a.k==='text')?(textPage(a,0).t||''):'';
  }
  /* Change case, from the door or the key. Typing: the highlighted
     words (or, with none, the whole box) change where they stand, the
     highlight stays so Shift+F3 can go round again, and the box commits
     through its own editor. Otherwise every selected text box, in the
     model. Returns false when there is no text to change. */
  function applyCase(mode){
    if(mode==='next') mode=caseNext(caseSample());
    var el=liveTextEditable();
    if(el){
      var sel=window.getSelection(),rg=null;
      /* (a logbook's caret: its word, lbCaretWord) */
      var cw=lbCaretWord();
      if(cw==='none'){toast('Highlight the words to change');return true;}
      if(sel&&sel.rangeCount&&!sel.isCollapsed){
        var r=sel.getRangeAt(0);
        if(el.contains(r.startContainer)&&el.contains(r.endContainer)) rg=r;
      }
      var at=caretAt(el);
      histSettle();
      caseDom(el,mode,rg);
      if(typeof el.__jvFlush==='function') el.__jvFlush();
      if(!txOwnA(el)) markDirty();
      caretPut(el,at);
      return true;
    }
    var s=pres.slides[cur]; if(!s) return false;
    var any=selAnnot==='t'||selAnnot==='s';
    selIdxs().forEach(function(i){
      var x=(s.annots||[])[i]; if(x&&x.k==='text'&&!x.maths) any=true;});
    if(!any) return false;
    fmtApply(function(a){
      caseBox(a,a===s.tprops?'t':a===s.sprops?'s':'',s,mode);
    });
    return true;
  }
  /* there is no move handle: everything drags from its own body */
  /* Eight resize handles. A corner anchors the opposite corner; a side
     anchors the opposite edge and leaves the other axis alone, so one
     dimension can change on its own. A corner keeps the item's shape
     (startResize). `noH` drops the top and bottom handles for an item with
     no height of its own, such as a code box, whose height is its lines.
     `tip` is one title for every handle, or {c, s}: the corners' and the
     sides'. Without one, `a` is the item, whose corners say what Shift
     does to its shape (arHeld). */
  function mkResize(tip,noH,a){
    var frag=document.createDocumentFragment();
    var sides=noH?['nw','ne','sw','se','e','w']
      :['nw','ne','sw','se','n','e','s','w'];
    var t=(typeof tip==='string')?{c:tip,s:tip}:(tip||{});
    sides.forEach(function(cn){
      var r=document.createElement('span');
      r.className='an-resize an-rs-'+cn;
      r.dataset.corner=cn;
      r.title=(cn.length===2?t.c:t.s)||(cn.length===2
        ?(arHeld(a)?'Drag to resize (Shift to stretch)'
          :'Drag to resize (Shift to keep the shape)')
        :(cn==='e'||cn==='w')?'Drag to change the width'
        :'Drag to change the height');
      frag.appendChild(r);
    });
    return frag;
  }
  /* the grip above the item, and a zone just outside each corner that
     turns the item from where you take hold, as PowerPoint and Figma do */
  function mkRotate(){
    var f=document.createDocumentFragment();
    var r=document.createElement('span');r.className='an-rotate';
    r.title='Drag to turn (Shift for 15° steps)';
    f.appendChild(r);
    ['nw','ne','se','sw'].forEach(function(c){
      var z=document.createElement('span');
      z.className='an-rotz an-rotz-'+c;z.dataset.corner=c;
      z.title='Drag to turn (Shift for 15° steps)';
      f.appendChild(z);
    });
    return f;
  }
  function attachAnnots(slideEl,s){
    /* Every real slide path comes through here: canvas, playback,
       presenter previews, print and standalone HTML. The deck CSS tokens
       go on the page before any object asks for them, and the page is lit
       for itself (the print root, the scroll show and the presenter each
       light their own pages). */
    slideContext(slideEl,s);
    var layer=document.createElement('div');
    layer.className='annot-layer tool-'+tool;
    /* while editing the layer does not clip, so an item nudged past the
       edge stays visible and can be dragged back. Playback and every
       export clip to the page. */
    if(mode==='edit') layer.classList.add('an-spill');
    slideEl.appendChild(layer);
    renderAnnots(layer,s);
    if(mode==='edit') wireEditor(layer,s);
  }
  /* Commit every live on-canvas edit into the model, right now. Anything
     that is about to persist, re-render or tear down the page calls this
     first; see the long note in editableText for what each of those used
     to lose. Safe to call when nothing is being edited. */
  /* The open editors, kept as they open. Finding the box being typed in
     with a selector over the whole document (the notebook behind the
     editor included, tens of thousands of nodes) on every render, save,
     slide change and format click was too slow. Only four things become
     editable: a text box (beginEdit), a table cell (startTableEdit), a
     code box (codeEditOpen) and an HTML box's source (hbEditOpen), and each
     registers here as it opens. A member counts while it is still in the
     page and still editable, and one that has left the page is dropped the
     next time anyone asks. */
  var liveEds=new Set();
  function liveEdOn(el){if(el) liveEds.add(el);}
  function liveEdOff(el){if(el) liveEds.delete(el);}
  function liveEditors(){
    var out=[];
    liveEds.forEach(function(el){
      if(!el.isConnected){liveEds.delete(el);return;}
      var ce=el.getAttribute('contenteditable');
      /* ...and a code box's editor, a textarea while it is open, as an
         HTML box's is */
      if(ce==='true'||ce==='plaintext-only'||el.tagName==='TEXTAREA')
        out.push(el);
    });
    return out;
  }
  /* Deferred commits. An input that would otherwise call markDirty on
     every keystroke (the slide notes) writes the model at once and owes the
     bookkeeping a moment later. Anything about to save, re-render or leave
     the page settles what is owed first, here, so the draft and the save
     always see it counted. */
  var quietOwed=[];
  function quietOwe(fn){if(quietOwed.indexOf(fn)<0) quietOwed.push(fn);}
  function quietPaid(fn){
    var k=quietOwed.indexOf(fn); if(k>=0) quietOwed.splice(k,1);}
  function quietSettle(){
    while(quietOwed.length){
      var f=quietOwed.shift();
      try{f();}catch(e){}
    }
  }
  function flushTextEdits(){
    /* Nothing is typed into a talk. Every step of a show re-renders the
       slide, and each render asked the whole page (the notebook behind it
       included) for live editors, which was slow. An editor exists only
       while editing (wireEditor), and the one switch into a talk commits
       whatever was still open before it changes anything (setUIModeRun's
       first line). */
    /* ...and nothing is settled in one either. View mode here is a render
       borrowing the moment -- a print page, the presenter's previews, a
       History thumbnail of another deck, a ghost of another slide -- with
       cur, the selection or the deck itself swapped out, and the owed
       markDirty would fill the panes from that, or (another deck) be
       dropped. What is owed stays owed for the real moment. */
    if(mode==='view') return;
    quietSettle();
    if(!liveEds.size) return;
    var live=liveEditors();
    for(var i=0;i<live.length;i++){
      var f=live[i].__jvFlush;
      if(typeof f==='function'){try{f();}catch(e){}}
    }
  }
  window.SemDeckFlush=flushTextEdits;   /* test hook */
  /* The last chance. A tab can be closed, crashed or backgrounded without
     ever firing blur. pagehide and visibilitychange are the pair that fire
     reliably (beforeunload is skipped on mobile and unreliable on a
     crash). Both are cheap, because the flush's own markDirty writes the
     draft. */
  (function(){
    function lastChance(e){
      try{flushTextEdits();}catch(e){}
      /* a picture's notes, typed a moment ago */
      try{pnFlush();}catch(e){}
      /* a talk's address waits for its clicks to pause; not for this */
      try{if(typeof routeFlush==='function') routeFlush();}catch(e){}
      /* the draft write is debounced now — a closing tab cannot wait */
      try{flushDraftWrite();}catch(e){}
      /* ...and nor can IndexedDB: what it has not confirmed goes where
         the next page reads it before it opens anything (10-decks.js) */
      try{draftsLastChance();}catch(e){}
      /* the figures' kept copies wait a second for more of them */
      try{embFlush();}catch(e){}
      try{if(typeof lbZoomKeep==='function') lbZoomKeep();}catch(err){}
      if(e&&e.type==='pagehide'){
        try{rehStop();}catch(err){}
        /* the microphone goes down with the page */
        try{if(typeof narrHalt==='function') narrHalt();}catch(err){}
      }
    }
    /* Only leaving the page ends the run. Visibility hidden also fires
       when the speaker changes windows, and must remain a flush rather
       than cutting the rehearsal in two. */
    window.addEventListener('pagehide',lastChance);
    document.addEventListener('visibilitychange',function(){
      if(document.visibilityState==='hidden') lastChance();
    });
  })();
  function editableText(layer,el,getVal,setVal,idx,rich,getHtml,getParas){
    /* Text is not editable on contact. Click selects and drags like any
       other object; double-click types. Otherwise clicking the words would
       put a caret in them instead of picking the box up. */
    var editMode=(el.tagName==='UL'||rich)?'true':'plaintext-only';
    /* a rich box is edited as paragraphs: its <p>s, their levels and
       markers (see The paragraph). A title, a subtitle and a Markdown box
       are typed as plain text and have none. */
    var paraOn=(editMode==='true'&&typeof getParas==='function');
    /* What you edit is what you typed. Two renderers replace the text node
       with markup of their own: MathJax with an <mjx-container>, and
       notesHtml with the <h4>/<ul>/<p> of a markdown box. The blur commit
       reads the element back as the new source, so without a fix a caret
       landing in either, plus one keystroke, would turn "$$E = mc^2$$" or
       "## Results" into whatever those glyphs flatten to.

       The maths case must not be gated on `rich`: the annot call site
       passes `!a.md`, so rich is true for every text box that is not a
       markdown box, including the equation editor's own box (which writes
       {k:'text',...,maths:1} and no html). Titles and subtitles pass no
       rich argument at all.

       Ask what the box actually holds, not a flag: a rich box restores its
       stored markup through the sanitiser, anything else restores the
       model's string. */
    function restoreSource(){
      if(!el.querySelector) return;
      /* A box being typed in is ahead of the file by whatever was typed
         since its last commit, which comes a moment after the last key.
         Opened again while it is open (a double-click on a word just
         typed, a command that opens the box it works on), it is left as
         it is: drawn again from the file, those words would go. */
      if(el.isContentEditable) return;
      if(el.classList.contains('an-md')){
        var md=getVal();
        if(md) el.textContent=md;
        return;
      }
      /* ...and the tokens. A caption's "Figure {fig}." is drawn as
         "Figure 2.". A box opened for typing must show the token, or the
         first edit (or a caption made and left with Escape) would write
         "2" into it for good and it would never renumber. A figure number
         or a citation opens as its token. */
      var srcTok=String((getHtml&&getHtml())||getVal()||'');
      /* ...and a reference or a label (tokHas, 41-refs.js) */
      var hasTok=tokHas(srcTok);
      if(!el.querySelector('mjx-container')&&!hasTok) return;
      /* a box of paragraphs is drawn again from them, markers and all */
      var aF=typeof idx==='number'&&pres.slides[cur]
        ?annotByIdx(pres.slides[cur],idx):null;
      if(paraOn){
        el.innerHTML='';parasDraw(el,getParas());
        /* a logbook's column draws its own things over the words */
        if(el._redress) el._redress();
        if(aF) figAtoms(el,aF);
        return;
      }
      var h=getHtml&&getHtml();
      if(h){el.innerHTML=sanitizeRich(h).html;tfxRuns(el);hlsRuns(el);}
      else {
        var raw=getVal();
        if(raw) el.textContent=raw;
      }
      if(aF) figAtoms(el,aF);
    }
    /* An empty box opens empty. A box of paragraphs keeps one, with its
       marker: an empty bullet is not an empty element, since the dot is
       the caret target. A box with words keeps them. A plain one opens
       with nothing in it so it still shows its "Type..." hint while the
       caret waits; the first key makes it a paragraph. */
    function openEmpty(){
      if(getVal()) return;
      /* ...and a box being typed in is not emptied on the file's word
         that it has none: the first words typed into an empty box are
         not in the file until that commit (restoreSource) */
      if(el.isContentEditable) return;
      if(!paraOn){if(!el.querySelector('li')) el.textContent='';return;}
      var first=paraEls(el)[0];
      if(!first||(!first.hasAttribute('data-list')
                  &&!first.hasAttribute('data-lvl'))){
        if(el.firstChild) el.innerHTML='';
        el.__jvN=0;
        return;
      }
      if(el.childNodes.length===1&&paraEmpty(first)) return;
      var keep=first.cloneNode(false);
      keep.appendChild(document.createElement('br'));
      el.innerHTML='';el.appendChild(keep);
      paraDecorate(el);
    }
    function beginEdit(){
      /* nothing is typed into a file that is read only here */
      if(typeof roHere==='function'&&roHere()){roSay();return;}
      /* a shape left with no words is a shape again, and what is pressed
         may still be the box it was: it opens as one does */
      var shA=typeof idx==='number'&&pres.slides[cur]
        ?(pres.slides[cur].annots||[])[idx]:null;
      if(shA&&shA.k==='rect') shpWords(shA);
      /* a linked note's words are the note's, so the note opens */
      if(typeof jnEditsNote==='function'&&jnEditsNote(idx)) return;
      restoreSource();
      /* An empty box opens empty, and a placeholder is an empty box wearing
         a hint (getVal answers '' for one). Done here and not only on
         `focus`, because focus does not fire when the element already holds
         it, which would leave the hint there to be selected and deleted. */
      /* An empty LIST is not an empty element: its first <li><br></li>
         is the marker and caret target. Clearing the root here removed
         that item immediately after dash-to-bullet rebuilt the editor,
         and the apparently-created box then vanished. */
      if(!el.isContentEditable) openStored=storedNow();
      openEmpty();
      /* opened again after it was left, it commits again (leaving takes its
         hooks off). Otherwise a page break, note or bookmark inserted by a
         command would not be in the file until the next key. */
      if(!el.__jvFlush) el.__jvFlush=flushWalk;
      if(!el.__jvSoon) el.__jvSoon=function(){
        clearTimeout(typeT);
        typeT=setTimeout(function(){commitNow(true);},900);};
      lastCommit=null;
      /* Words being typed are never typeset. A redraw under the caret (a
         page added to a logbook, a picture moved) would typeset the
         equations of the column being typed in, and the next commit would
         store what they looked like ("E=mc2" for "$$E=mc^2$$"), losing the
         LaTeX. */
      el.classList.add('mathjax_ignore');
      try{el.contentEditable=editMode;}catch(e){el.contentEditable='true';}
      liveEdOn(el);   /* the open editors (flushTextEdits) */
      if(typeof mkSoon==='function') mkSoon();   /* a formula is its source */
      /* focus() centres what it focuses, which would throw a zoomed page
         sideways on every click into a box, so scrolling is prevented */
      el.focus({preventScroll:true});
      /* the box's own undo (THE editor's own UNDO), from the words it
         opened with; a double-click inside a box being typed in keeps
         the one it has */
      if(paraOn&&!el.__jvJ){
        /* (the names a drawing gave are no change of the words: what this
           box's undo lands on is compared with the file's steps) */
        if(!el.classList.contains('lb-tx')&&!txOwnA(el)) histAdoptIds();
        edStart(el);
      }
      /* its equations drawn but on the caret's line (Equations drawn
         while typing) */
      if(paraOn) eqStart(el);
      var host=el.closest?el.closest('.an-item'):null;
      if(host) host.classList.add('an-editing');
    }
    function endEdit(){
      eqStop(el);
      /* (a note's words keep their own undo while the note is open, through
         a dialog or a press on the ribbon: they are not a box left) */
      if(!txOwnA(el)) edStop(el);
      el.classList.remove('mathjax_ignore');
      el.contentEditable='false';
      liveEdOff(el);
      var host=el.closest?el.closest('.an-item'):null;
      if(host) host.classList.remove('an-editing');
    }
    el.contentEditable='false';
    /* a just-drawn box must open ready to type without a double-click.
       focus() on a non-editable span silently does nothing, so focusText
       could never land the caret. */
    el._beginEdit=beginEdit;
    el.addEventListener('pointerdown',function(e){
      var mj=e.target&&e.target.closest?e.target.closest('mjx-container'):null;
      if(mj&&el.contains(mj)) el.__jvMj={t:Date.now(),
        n:[].indexOf.call(el.querySelectorAll('mjx-container'),mj)};
      else if(el.__jvMj&&Date.now()-el.__jvMj.t>900) el.__jvMj=null;
    },true);
    el.addEventListener('dblclick',function(e){
      if(tool!=='select') return;
      /* a member of a Layers group opens like any other box: a group only
         files objects, so there is no step in first */
      var sg=pres.slides[cur],ag=sg&&annotByIdx(sg,idx);
      e.stopPropagation();
      /* A maths box opens in the equation editor, so the equation can be
         edited there. A double-click would otherwise put a bare caret on
         the LaTeX. */
      if(typeof idx==='number'&&ag&&typeof isMaths==='function'
         &&isMaths(ag)&&window.SemDeckEquation){
        window.SemDeckEquation(idx);return;
      }
      /* Which click this is. Placing the caret below is right for the
         double-click that opens the box, but not for one inside a box
         already being edited: caretRangeFromPoint returns a collapsed
         range, which would discard the word the browser just selected and
         leave a bare caret. */
      /* an equation drawn in the words opens in the equation editor, on
         that equation: the n-th drawn is the n-th written. The first click
         of the two has already opened the words and taken the drawing
         away, so the press noted which one it was. */
      var mjN=(el.__jvMj&&Date.now()-el.__jvMj.t<900)?el.__jvMj.n:-1;
      el.__jvMj=null;
      var wasEditing=el.isContentEditable;
      beginEdit();
      if(mjN>=0&&typeof idx==='number'&&window.SemDeckEquationIn
         &&window.SemDeckEquationIn(idx,el,mjN)) return;
      if(wasEditing) return;   /* let the browser select the word */
      /* put the caret where the words were double-clicked, not at the end,
         with the word there selected, as a double-click does in PowerPoint
         (without the space after it: a word typed over would run into the
         next one) */
      try{
        var r=document.caretRangeFromPoint
          ? document.caretRangeFromPoint(e.clientX,e.clientY):null;
        if(r){
          var wn=r.startContainer,wd=wn.nodeType===3?wn.data:'';
          var wa=r.startOffset,wb=wa,WCH=/[\p{L}\p{N}_'’]/u;
          while(wa>0&&WCH.test(wd.charAt(wa-1))) wa--;
          while(wb<wd.length&&WCH.test(wd.charAt(wb))) wb++;
          if(wb>wa){r.setStart(wn,wa);r.setEnd(wn,wb);}
          var sel=window.getSelection();sel.removeAllRanges();
          sel.addRange(r);}
      }catch(err){}
    });
    /* ...and the fourth click takes the whole box. Two and three are the
       browser's own (word, then line); there is no native fourth, and
       "select everything in here" is the one people reach for before
       restyling a caption. `detail` counts the clicks in a run. */
    el.addEventListener('click',function(e){
      if(e.detail===3&&el.isContentEditable){paraLineOnly(el);return;}
      if(e.detail<4||!el.isContentEditable) return;
      e.preventDefault();e.stopPropagation();
      try{
        var r2=document.createRange();
        r2.selectNodeContents(el);
        var s3=window.getSelection();
        s3.removeAllRanges();s3.addRange(r2);
      }catch(err){}
    });
    /* Spellcheck is on while editing, so typos are flagged before they
       reach a printed poster. Only editable text is checked, so Present,
       print and every export stay clean: editableText is wired in edit
       mode alone. */
    el.spellcheck=true;
    el.addEventListener('focus',function(){
      /* a tool in hand is for the slide: a quick note over it is typed in */
      if(tool!=='select'&&stage.contains(el)) el.blur();
    });
    el.addEventListener('focus',function(){
      /* beginEdit already preserves an empty list's first paragraph;
         focus must make the same distinction or it erases that caret
         target one event later. */
      openEmpty();
    });
    /* The caret never enters a build wrapper. The pieces a text build is
       cut into are render-time <span>s (17-text-builds.js): typing inside
       one would put the caret in markup that is about to be thrown away,
       and Enter inside one would split the wrapper in two. They come off
       here and go back on in the blur below, which has to do it itself
       because committing a box writes into the element in place and never
       re-renders the layer.
       Words still open -- a logbook's column moved by a redraw -- have
       none, and joining their text pieces again would be a step of their
       undo that undoes nothing and ends the redo. */
    el.addEventListener('focus',function(){
      if(!el.__jvJ||el.querySelector('[data-part]')) unsplitParts(el);});
    /* What has been typed is not in the deck until this runs, so it must
       not depend on `blur` alone. Ctrl+S while typing, a notebook refresh,
       a slide change (renderAnnots' `layer.innerHTML=''` removes the focused
       node, which fires no blur in Chrome or Firefox) and closing the tab
       would otherwise lose the text. markDirty must also run, or the
       autosave does not start during typing. This is a named flush the
       other paths can call, plus a debounced one while typing, so a crash
       costs a phrase rather than a slide. */
    /* What this box last committed, so the same words are not committed
       twice. Every save flushes the box being typed in, the flush calls
       markDirty, and markDirty arms the next autosave, so a caret left in a
       box would save the whole project repeatedly and keep re-arming the
       consolidation timer. Words that changed since the last commit still
       commit; the blur below always commits. */
    var lastCommit=null;
    /* What the box held as it was opened. A click in and out that changed
       nothing leaves the file saved; anything else is the visit's one undo
       step, made as it is left. Compared with the opening, not with the last
       commit: a pause in the typing has stored the words already. */
    var openStored=null;
    function storedNow(){
      /* (a picture's line reads back with a zero-width space in it) */
      try{return JSON.stringify([getVal(),getHtml?getHtml():null,
        getParas?getParas():null]).split(String.fromCharCode(8203)).join('');
      }catch(e){return null;}
    }
    /* The editor's words, read once: the sanitised markup, its paragraphs
       and their plain lines. A commit that read the box three or four times
       (plain text, sanitiser, paragraphs, paragraphs again to store them)
       was slow in a long list. */
    function readNow(){
      var r=rich?sanitizeRich(el.innerHTML):null;
      var ps=(r&&paraOn)?parasParse(r.html,null):null;
      var v=(ps?parasText(ps):editorText(el)).replace(/\r/g,'')
        .replace(/\n+$/,'');
      return {v:v,r:r,ps:ps};
    }
    function commitNow(quiet,walk){
      if(!el.isContentEditable||el.__jvGone) return;
      /* nothing changed since the last commit, so there is nothing to read.
         A ribbon command settles the typing first, and without this check
         that read the whole box even with nothing typed. */
      var j=paraOn?edFlush(el):null;
      if(j&&!j.dirty) return;
      var w=readNow();
      if(j) j.dirty=false;
      var sig=w.v+'\u0000'+(w.r?w.r.html:'');
      if(sig===lastCommit) return;
      lastCommit=sig;
      setVal(w.v,w.r,w.ps);
      if(!txOwnA(el)) markDirty(quiet);
      /* a logbook's running text: each pause in the typing is a step of
         the deck's undo (histTyped, 10-decks.js) */
      if(quiet&&!histHeld&&el.classList.contains('lb-tx')
         &&typeof histTyped==='function'){
        /* what the layout writes of its own (a total, the reference list)
           is part of this step */
        histHeld++;
        try{if(typeof lbSettleNow==='function') lbSettleNow();}
        finally{histHeld--;}
        histTyped(walk);
        /* ...and of the text's own undo, so the two keep in step */
        if(!walk&&j) edPause(el);
      }
      /* a slide's box: a pause in the typing ends a step of its own undo
         too, as in Word (the deck's step is the box, made as it is left) */
      else if(quiet&&!walk&&j) edPause(el);
    }
    /* `walk`: the text's own undo (-1) or redo (1) changed the words, so
       they are no new step of the file's (histTyped). Blur takes this off
       the box and typing in it again puts it back (beginEdit). */
    function flushWalk(walk){commitNow(true,walk===1||walk===-1?walk:0);}
    el.__jvFlush=flushWalk;
    var typeT=null;
    /* a commit owed, as typing owes one: an undo or a redo */
    el.__jvSoon=function(){
      clearTimeout(typeT);
      typeT=setTimeout(function(){commitNow(true);},900);
    };
    el.addEventListener('input',function(e){
      clearTimeout(typeT);
      typeT=setTimeout(function(){commitNow(true);},900);
      if(typeof mkSoon==='function') mkSoon();   /* the marks on its words */
      tfxFit(el);                          /* its gradient, across them all */
      /* AutoCorrect, as the last character of a rule lands (in a box of
         paragraphs, as a step of its undo, below) */
      if(el.isContentEditable&&!paraOn){
        var s5=pres.slides[cur];
        autoCorrect(el,e,s5&&annotByIdx(s5,idx));
      }
      /* a box set to shrink its words shrinks them as they are typed,
         not all at once when the box is left */
      var s6=pres.slides[cur],a6=s6&&typeof idx==='number'?(s6.annots||[])[idx]:null;
      if(a6&&a6.k==='text'&&a6.fit==='shrink'&&a6.fh&&!txOwnA(el)){
        clearTimeout(el.__jvFitT);
        el.__jvFitT=setTimeout(function(){
          var s7=pres.slides[cur];
          if(s7===s6&&layer.isConnected) fitTexts(layer,s7,true);
        },120);
      }
    });
    el.addEventListener('blur',function(){
      clearTimeout(typeT);
      /* this box became a code box under the caret (a paste of code, a
         typed ```): what is left here is not its words */
      /* a logbook's running text lifted out for a moment to move to another
         page (57h lbRerender) is not being left */
      if(el.__jvGone) return;
      if(el.__lbMoving) return;
      /* nor is one whose words' effects are being chosen (20b) */
      if(el.__tfxHold) return;
      delete el.__jvFlush;
      delete el.__jvSoon;
      /* an auto-list sets the paragraph's marker in place and does not
         replace this node, so there is no stale blur to skip */
      var w=readNow();
      setVal(w.v,w.r,w.ps);
      /* A typed \label is lifted onto what it names (a caption's figure, an
         equation, the slide) and never shown; the box is drawn again
         without it below. A logbook's text is excluded: it lifts the label
         as its brace is typed (refTyped). */
      var lifted=(!el.classList.contains('lb-tx')&&!txOwnA(el)
        &&w.v.indexOf('\\label')>=0
        &&typeof refLiftBox==='function')?refLiftBox(idx):false;
      endEdit();
      /* An empty box is still an object the author placed. Keep it: its
         visible edit-state outline says where it is, and Delete remains the
         explicit way to remove it. */
      var s2=pres.slides[cur],a2=s2&&(s2.annots||[])[idx];
      /* a shape with no words in it is a shape again */
      var shpGone=false;
      if(isShapeText(a2)&&shpLeft(layer,idx,el)){a2=null;shpGone=true;}
      if(lifted&&!paraOn) el.textContent=getVal();
      /* Markdown just typed. Committing a text box writes into the element
         in place, so renderAnnots (the only thing that turns source into
         markup) never runs and the box would keep showing its asterisks.
         This runs before the maths gate below, because the fit pass at the
         end of this handler measures what is on screen. It re-renders one
         element, not the whole layer: `el` just lost focus and is still in
         the DOM, and re-rendering a layer from inside a blur is more than
         this needs. */
      if(a2&&a2.md&&String(a2.text||'').trim())
        el.innerHTML=notesHtml(figSubst(a2.text,a2));
      /* The box is drawn again from the paragraphs it now holds. A commit
         does not redraw, so anything the browser left on screen that the
         model does not keep (a <blockquote> from an indent, an empty last
         line) would stay until the next render. */
      else if(paraOn&&a2&&!a2.ph){
        /* ...unless it already is exactly what was stored, as it nearly
           always is: redrawing rebuilt every paragraph of a long list on
           every click away. w.ps is what the commit stored, trimmed as it
           was stored. */
        if(lifted||!(w.ps&&paraSame(el,w.ps))){el.innerHTML='';parasDraw(el,getParas());
          /* a logbook's column draws its own things over the words, and a
             line that holds a picture is never "the same" as its stored
             paragraph. Without a redress, a click away from the text would
             draw the column bare: the picture's line would lose its height
             and the words would run up underneath the picture. */
          if(el._redress) el._redress();
        }
      }
      /* the tokens it opened with (restoreSource) are drawn as their
         numbers again, as renderAnnots draws them */
      if(a2&&!a2.md){
        var tokNow=String(a2.html||a2.text||'');
        if(tokHas(tokNow)){
          el.innerHTML=figSubst(el.innerHTML,a2,null,true);
          tfxRuns(el);hlsRuns(el);
        }
      }
      /* ...and a title's */
      if((idx==='t'||idx==='s')&&tokHas(getVal()))
        el.textContent=figSubst(getVal(),null);
      /* Maths just typed. Committing a text box writes into the element in
         place, so renderAnnots (which carries the re-typeset gate) never
         runs and the maths would stay as raw "$x$" until something else
         rebuilt the layer. */
      /* a title or subtitle is a string on the slide, not an annot, so a2
         is undefined for it and the gate above never fires for it */
      if((idx==='t'||idx==='s')
         ?hasMathsStr((idx==='t'?(s2&&s2.title):(s2&&s2.sub))||'')
         :hasMaths(a2)) typeset(layer);
      /* a logbook's words are not its box's, so its equations would stay as
         LaTeX until something else drew the page again */
      else if(el.classList.contains('lb-tx')&&hasMathsStr(el.textContent)){
        typeset(el);
        if(typeof lbSettleSoon==='function') lbSettleSoon(0);
      }
      /* ...and the build pieces back on, for the reason given on the
         focus handler above: nothing else is going to re-render this
         layer, so without this the bubbles and the split vanish the
         moment you click into a box and click out of it again. After
         the markdown fixup, which rewrites innerHTML, and before the
         fit pass, which measures what is finally there. */
      if(a2&&a2.k==='text'&&textBy(a2)&&!twpOn(a2))
        splitParts(el,textBy(a2));
      /* words in a shape take it again */
      if(a2&&twpOf(a2)&&!txOwnA(el)) twpDraw(el.parentNode,el,a2,
        pageScale(layer));
      /* and re-fit, for the same reason: the words that just arrived are
         the ones the fit height is about */
      /* (a note's words are the note's: its own hook kept them) */
      if(txOwnA(el)) return;
      fitTexts(layer,s2,true);
      olkReflect(layer,s2);       /* (of the words as they are now) */
      if(typeof mkFollow==='function') mkFollow(layer,s2);
      if(lifted||shpGone||openStored===null||storedNow()!==openStored)
        markDirty();
    });
    /* Auto-bullets on any paragraph. "- ", "* " or "• " typed at the start
       of a paragraph makes it a bullet, "1. " a number and "1) " a 1) 2) 3)
       list. Only on a paragraph with no marker yet, never in a Markdown box
       (where "- " is a bullet the author meant), and only for a marker
       typed, not one left behind by deleting the words after a literal
       "- ". The marker is deleted through the browser and the new marker is
       set as one step of the editor's undo, so the first Ctrl+Z puts back
       the "- " that was typed, as AutoFormat's does. */
    function autoList(e){
      if(!e||e.inputType!=='insertText'||el.__jvOp) return;
      /* every marker ends in the space just typed: any other key costs
         nothing here */
      if(e.data!==' '&&e.data!=='\u00a0') return;
      /* an automatic list belongs to AutoCorrect, as in PowerPoint
         (AutoFormat as you type): with the switch off, "- " stays "- " */
      if(typeof acOn==='function'&&!acOn()) return;
      /* a note's words use their own stand-in */
      var s4=pres.slides[cur],a4=txOwnA(el)||(s4&&annotByIdx(s4,idx));
      /* nor in code, whose "- " is code */
      if(!a4||a4.k!=='text'||a4.md||a4.font==='mono') return;
      var f4=(window.getSelection()||{}).focusNode;
      if(f4&&paraIsCode((f4.nodeType===3?f4.parentNode:f4).closest('p'))) return;
      var sel4=window.getSelection();
      if(!sel4||!sel4.rangeCount||!sel4.isCollapsed) return;
      var tn=sel4.focusNode,off4=sel4.focusOffset;
      if(!tn||tn.nodeType!==3||!el.contains(tn)) return;
      var p4=paraAt(el,tn,off4);
      if(p4&&autoCheck(p4,tn,off4)) return;
      if(!p4||p4.hasAttribute('data-list')) return;
      var r4=document.createRange();
      try{r4.setStart(p4,0);r4.setEnd(tn,off4);}catch(err){return;}
      /* In a logbook's text, Markdown's marks for a heading and a quotation
         make them: "# " is Heading 1, "## " and "### " the two under it,
         "> " a quotation. As with a list, the marks are deleted through the
         browser, so the first Ctrl+Z puts back what was typed. */
      var h4=el.classList.contains('lb-tx')&&!p4.getAttribute('data-st')
        ?/^(#{1,3}|>)[ \xa0]$/.exec(r4.toString()):null;
      if(h4&&off4>=h4[0].length){
        var st4=h4[1]==='>'?'quote':'h'+h4[1].length;
        edOp(el,function(){
          var s7=window.getSelection(),
              p7=s7.rangeCount?paraAt(el,s7.focusNode,s7.focusOffset):null;
          if(!p7) return;
          var at7=paraAttrs(p7);at7.st=st4;paraAttrsSet(p7,at7);
        },function(){
          var r7=document.createRange();
          r7.setStart(tn,off4-h4[0].length);r7.setEnd(tn,off4);
          sel4.removeAllRanges();sel4.addRange(r7);
          document.execCommand('delete',false,null);
        });
        paraDecorate(el);
        commitNow(true);
        return;
      }
      var m4=/^([-*\u2022]|1[.)])[ \u00a0]$/.exec(r4.toString());
      /* the whole marker in the words the caret is in */
      if(!m4||off4<m4[0].length) return;
      var kind=m4[1]==='1.'?'number':m4[1]==='1)'?'paren':'bullet';
      edOp(el,function(){
        var s6=window.getSelection(),
            p6=s6.rangeCount?paraAt(el,s6.focusNode,s6.focusOffset):null;
        if(!p6) return;
        var at=paraAttrs(p6);paraListSet(at,kind);
        paraLookTake(at,null,function(l,ord){return paraNear(p6,[p6],l,ord);});
        paraAttrsSet(p6,at);
      },function(){
        var r5=document.createRange();
        r5.setStart(tn,off4-m4[0].length);r5.setEnd(tn,off4);
        sel4.removeAllRanges();sel4.addRange(r5);
        document.execCommand('delete',false,null);
      });
      paraDecorate(el);
      commitNow(true);
      /* no toast: the bullet is the message */
    }
    /* "[] " or "[x] " at the start of a logbook's line makes it a
       checklist's (57h): the box takes their place, and that of a bullet
       they were typed after ("- [ ] "). */
    function autoCheck(p,tn,off){
      if(!el.classList.contains('lb-tx')) return false;
      var r=document.createRange(),s=window.getSelection();
      try{r.setStart(p,0);r.setEnd(tn,off);}catch(err){return false;}
      var m=/^\[([ \xa0xX]?)\][ \xa0]$/.exec(r.toString());
      if(!m||off<m[0].length) return false;
      edOp(el,function(){
        var q=s.rangeCount?paraAt(el,s.focusNode,s.focusOffset):null;
        if(!q||!q.hasAttribute('data-list')) return;
        var at=paraAttrs(q);paraListSet(at,'');paraAttrsSet(q,at);
      },function(){
        r.setStart(tn,off-m[0].length);
        s.removeAllRanges();s.addRange(r);
        document.execCommand('insertText',false,
          (/x/i.test(m[1])?LB_CHK_DONE:LB_CHK_OPEN)+' ');
      });
      paraDecorate(el);
      commitNow(true);
      return true;
    }
    /* ...and what the browser's own steps did to the paragraphs: a <div>
       or bare words taken into a <p>, the numbers and the places worked
       out again. Not on a plain keystroke that changed no paragraph --
       typing a word costs nothing here. */
    /* the browser is about to act on a key: a step of the box's undo
       begins, or typing goes on in the one open (THE editor's own UNDO).
       Undo and Redo from the menu are the box's own as well. */
    el.addEventListener('beforeinput',function(e){
      if(!el.isContentEditable||!paraOn||el.__jvOp) return;
      var t=(e&&e.inputType)||'';
      if(t==='historyUndo'||t==='historyRedo'){
        e.preventDefault();
        edHistory(el,t==='historyUndo');
        return;
      }
      edBefore(el,t);
      joinLook=/^(delete|insert)/.test(t)&&e.getTargetRanges
        ?paraJoinLook(el,e.getTargetRanges()[0],t.charAt(0)==='d'):null;
      if(joinLook) setTimeout(function(){joinLook=null;},0);
    });
    /* (a line joined, its words' look put right once they are there: the
       input follows in this same task, or never) */
    var joinLook=null;
    el.addEventListener('input',function(e){
      /* a command of ours writes its own step and draws it itself */
      if(!el.isContentEditable||!paraOn||el.__jvOp) return;
      if(joinLook){joinLook();joinLook=null;}
      var t=(e&&e.inputType)||'';
      if(t==='insertText'||t==='insertCompositionText'){
        /* never move the words an input method is still composing */
        if(e.isComposing){edAfter(el);return;}
        /* the first words in an empty box arrive bare: a paragraph first,
           so a marker typed there is the paragraph's */
        var f0=el.firstChild;
        if(el.childNodes.length!==el.__jvN||(f0&&f0.nodeName!=='P')){
          paraNormalize(el);paraDecorate(el);}
        edAfter(el);
        /* AutoCorrect, as the last character of a rule lands. It is a step
           of its own, so Ctrl+Z straight after puts back what was typed.
           Only for a key that can end a rule; a letter costs nothing here. */
        var ch5=String(e.data||'');ch5=ch5.charAt(ch5.length-1);
        /* (a space ends a word: a slip put right, an address made a link) */
        if(acMay(ch5)){
          var s5=pres.slides[cur],a5=s5&&annotByIdx(s5,idx);
          edOp(el,function(){autoCorrect(el,e,a5);});
        }
        autoList(e);
        if(lbNext) lbNextTyped(el,e.data);
        return;
      }
      paraNormalize(el);
      paraDecorate(el);
      edAfter(el);
    });
    el.addEventListener('compositionend',function(){
      if(!el.isContentEditable||!paraOn) return;
      var f1=el.firstChild;
      if(el.childNodes.length!==el.__jvN||(f1&&f1.nodeName!=='P')){
        paraNormalize(el);paraDecorate(el);}
    });
    /* Typing `\ref{`, `\label{`, `\cite{` or `[@` opens the list of what
       can go there (41-refs.js). It comes after every listener above so the
       words it reads are the ones on screen. */
    el.addEventListener('input',function(e){
      if(typeof refTyped==='function') refTyped(el,e,idx);
    });
    /* The paragraph keys, as in PowerPoint and Word:
       * Tab and Shift+Tab move the paragraph(s) the caret or selection is
         in a level in or out, bullet or plain alike, never the whole box
         and never out of the box. Mid-line in a plain paragraph Tab types
         a tab. At the first level Shift+Tab does nothing.
       * Backspace at the very start of a paragraph with a marker or a
         level takes a sub-bullet up a level, or the bullet off, leaving the
         words on their line. The next Backspace joins the lines.
       * Enter on an empty bullet takes it up a level, or off, which is how
         a list is left.
       * Ctrl+Z / Ctrl+Y (and Ctrl+Shift+Z) are the box's own undo and
         redo (edHistory, see The editor's own undo). */
    el.addEventListener('mousedown',function(){lbWordAt=lbNext=null;});
    el.addEventListener('keydown',function(e){
      if(!el.isContentEditable) return;
      if(lbWordAt||lbNext) lbWordBack(el,e);
      /* Escape ends the edit, as it does in a table cell */
      /* (a note's own Escape closes the note: 59b) */
      if(e.key==='Escape'&&!txOwnA(el)){
        e.preventDefault();e.stopPropagation();
        /* the words let go of are not left lit: a blur keeps the range */
        var sgE=window.getSelection();
        if(sgE&&sgE.rangeCount&&el.contains(sgE.anchorNode))
          sgE.removeAllRanges();
        el.blur();return;}
      /* ...and its [[ list's Enter and arrows are the list's */
      if(txOwnA(el)&&e.defaultPrevented) return;
      if(e.key==='Enter'&&!e.ctrlKey&&!e.metaKey&&!e.altKey&&!e.isComposing
         &&typeof idx==='number'){
        var sW=pres.slides[cur],aW=sW&&annotByIdx(sW,idx);
        if(paraOn) edOp(el,function(){acEnter(el,aW);});
        else acEnter(el,aW);
      }
      /* ``` and a language, typed as the whole of a text box, then Enter:
         the box becomes a code box in that language. Never in a Markdown
         box, where ``` is the box's own code block. */
      if(e.key==='Enter'&&!e.shiftKey&&!e.ctrlKey&&!e.metaKey&&!e.altKey
         &&typeof idx==='number'){
        var sF=pres.slides[cur],aF=sF&&annotByIdx(sF,idx);
        /* (never a logbook's running text: there it starts a code block;
           nor a shape, which would lose its outline and its fill) */
        var lgF=(aF&&aF.k==='text'&&!aF.flow&&!aF.md&&!aF.maths&&!aF.bib
            &&!isShapeText(aF))
          ?cbFenceTyped(editorText(el)):null;
        if(lgF){
          e.preventDefault();e.stopPropagation();
          clearTimeout(typeT);endEdit();el.__jvGone=1;delete el.__jvFlush;
          cbBecome(aF,'',lgF);
          markDirty();
          var lF=stage.querySelector('.annot-layer');
          if(lF){renderAnnots(lF,sF);selectAnnot(lF,idx);codeEditOpen(lF,idx);}
          toast(cbLangName(lgF)+' code box');
          return;
        }
      }
      var mod=e.ctrlKey||e.metaKey;
      if(e.key==='Tab'&&!mod&&!e.altKey){
        e.preventDefault();e.stopPropagation();
        /* a title, a subtitle or a Markdown box has no levels: Tab types
           a tab there, as PowerPoint's title does, and Shift+Tab nothing
           -- neither leaves the box */
        if(!paraOn){
          if(!e.shiftKey){
            try{document.execCommand('insertText',false,'\t');}catch(err){}
          }
          return;
        }
        var ps=paraTouched(el),s7=window.getSelection();
        if(!ps.length) return;
        /* Code is indented by its own characters. In a code box Tab puts a
           tab at the caret, or at the start of each line a selection
           touches, and Shift+Tab takes one off (or up to four spaces), so
           the code, a copy of it and the export carry the indent. A level
           belongs to a paragraph, and code has none. */
        var s9=pres.slides[cur],a9=s9&&annotByIdx(s9,idx);
        var code9=ps.every(paraIsCode);
        if(code9||(a9&&a9.font==='mono')){
          if(!e.shiftKey&&s7.isCollapsed)
            edOp(el,function(){
              document.execCommand('insertText',false,code9?'    ':'\t');});
          else {
            edOp(el,function(){
              ps.forEach(function(q){codeIndent(q,e.shiftKey);});});
            /* the browser keeps the caret it had before the line's
               characters went, and would refuse the next Enter from there */
            var an=s7.anchorNode,ao=s7.anchorOffset,fn=s7.focusNode,
              fo=s7.focusOffset;
            if(an&&fn){s7.removeAllRanges();s7.setBaseAndExtent(an,ao,fn,fo);}
          }
          if(el.__jvSoon) el.__jvSoon();
          return;
        }
        if(!e.shiftKey&&ps.length===1&&s7.isCollapsed
           &&!ps[0].hasAttribute('data-list')
           &&!paraAtStart(ps[0],s7.focusNode,s7.focusOffset)){
          edOp(el,function(){
            document.execCommand('insertText',false,'\t');});
          if(el.__jvSoon) el.__jvSoon();
          return;
        }
        paraEdit(el,ps,function(p){paraLevel(p,e.shiftKey?-1:1);});
        return;
      }
      if(paraOn){
        if(mod&&!e.altKey&&(e.key==='z'||e.key==='Z'||e.key==='y'||e.key==='Y')){
          /* the box's own undo, always: the browser's knows only some of
             its steps (THE editor's own UNDO) */
          e.preventDefault();e.stopPropagation();
          edHistory(el,(e.key==='z'||e.key==='Z')&&!e.shiftKey);
          return;
        }
        var s8=window.getSelection();
        var p8=(s8&&s8.rangeCount&&s8.isCollapsed)
          ?paraAt(el,s8.focusNode,s8.focusOffset):null;
        if(p8&&e.key==='Backspace'&&!e.shiftKey&&!mod&&!e.altKey
           &&(p8.hasAttribute('data-list')||p8.hasAttribute('data-lvl'))
           &&paraAtStart(p8,s8.focusNode,s8.focusOffset)){
          e.preventDefault();e.stopPropagation();
          paraEdit(el,[p8],function(p){
            if(p.list&&!p.lvl) paraListSet(p,''); else paraLevel(p,-1);
          });
          return;
        }
        if(p8&&e.key==='Enter'&&!e.shiftKey&&!mod&&!e.altKey
           &&paraCodeEnter(el,p8)){
          e.preventDefault();e.stopPropagation();
          return;
        }
        /* Backspace at the start of a block's first line makes the line
           ordinary. At the start of the line below a code line it joins as
           any paragraph does. */
        if(p8&&e.key==='Backspace'&&!e.shiftKey&&!mod&&!e.altKey
           &&paraIsCode(p8)&&!paraIsCode(p8.previousElementSibling)
           &&paraAtStart(p8,s8.focusNode,s8.focusOffset)){
          e.preventDefault();e.stopPropagation();
          paraEdit(el,[p8],function(p){p.st='';});
          return;
        }
        if(p8&&e.key==='Enter'&&!e.shiftKey&&!mod&&!e.altKey
           &&p8.hasAttribute('data-list')&&paraEmpty(p8)){
          e.preventDefault();e.stopPropagation();
          paraEdit(el,[p8],function(p){
            if(p.lvl) paraLevel(p,-1); else paraListSet(p,'');
          });
          return;
        }
      }
      /* Some keys belong to the deck even while typing: the file's own (F5,
         Save, Print: fileKey) and Find, whose browser twin sees one slide.
         Stopped here they would never reach the deck's handler (55), which
         keeps the words and does what they say; in a logbook, where the
         caret is nearly always in the words, none of them would work from
         the keyboard at all. The PowerPoint text keys (Ctrl+L/E/R align,
         Ctrl+Shift+> / < size) act on the box being typed in. */
      if(fileKey(e)||findKey(e)) return;
      if(pptTextKey(e)){e.preventDefault();e.stopPropagation();return;}
      /* while typing, the deck's own single-letter shortcuts (R, G, …)
         must not fire — they would arm a tool mid-sentence. (A note's words
         go on to the note, whose Escape closes it and which stops every
         key itself: 59b jnEditor) */
      if(!txOwnA(el)) e.stopPropagation();
    });
    /* Paste code, get code. It applies only into an empty box: converting a
       box that is half written would rewrite its font, background and width
       under the caret. An inline monospace run inside a prose box is not
       possible either, because sanitizeRich keeps colour and nothing else,
       so the span would lose its font at the next blur. A paste into a box
       with words in it falls through to the browser's plain paste.
       Ctrl+Shift+V means plain paste. It is armed on keydown for a moment
       rather than read off the paste event, which carries no modifiers (the
       same approach as tookPaste in 30-format-bar.js). Inside a text box
       that chord is free: the keydown handler above stops it reaching the
       canvas's paste-in-place. */
    var codePlain=0;
    el.addEventListener('keydown',function(e){
      if((e.ctrlKey||e.metaKey)&&e.shiftKey
         &&(e.key==='v'||e.key==='V')){
        codePlain=1;
        setTimeout(function(){codePlain=0;},300);
      }
    });
    /* Watch the words leave. A caret copy inside a box never reaches
       copySel (the deck keydown returns early on a contenteditable target),
       so the object buffer would not know this box exists and the next
       canvas paste would build an untyped one. The box is recorded here,
       where `idx` is known, and pasteTextBox puts it back if the words on
       the clipboard are still these. Cleared when the selection is empty,
       so a copy of nothing cannot leave a stale type behind. */
    var copiedParas=null;
    function rememberTextCopy(txt){
      var s7=pres.slides[cur],a7=s7&&annotByIdx(s7,idx);
      var sl=String((typeof txt==='string')?txt
        :((window.getSelection&&window.getSelection().toString())||''))
        .replace(/\r/g,'').trim();
      lastTextCopy=(a7&&a7.k==='text'&&sl)?{txt:sl,a:deep(a7),
        ps:copiedParas,need:copiedParas&&copyNeeds(copiedParas)}:null;
      copiedParas=null;
      if(sl) wordsCopied();             /* the newest copy wins */
    }
    /* A copy is one line per paragraph. The browser writes the plain text
       of <p>s with a blank line between every two (innerText's rule for
       <p>), so three lines would paste as five. The plain text is written
       here from the paragraphs, one line each (a Shift+Enter break is a
       line too), together with the markup: each paragraph as the slide
       draws it, with its level and marker, which a paste back into a box
       keeps (pasteParas). */
    function copyParas(e,cut){
      if(!paraOn||!el.isContentEditable||!e.clipboardData) return null;
      var sel=window.getSelection();
      if(!sel||!sel.rangeCount||sel.isCollapsed) return null;
      var r=sel.getRangeAt(0);
      if(!el.contains(r.startContainer)||!el.contains(r.endContainer)) return null;
      var box=document.createElement('div');
      box.appendChild(runClone(r,el));
      var ps=parasParse(sanitizeRich(box.innerHTML).html,null);
      /* a selection that ends at the very start of a paragraph does not
         take it (paraTouched's rule) */
      if(ps.length>1&&!paraPlain(ps[ps.length-1].h)) ps.pop();
      if(!ps.length) return null;
      /* A labelled paragraph's whole words carry its label. When the pick
         is inside the paragraph (a drag over "$$a=b$$", nothing of the next
         one), the copy stops at the paragraph and the label would be lost,
         so a cut and paste of the equation would break every \eqref to it.
         The words carry the label when they are all of the paragraph's (or
         every "$$" of it). pasteParas drops it again while the label is
         still held, so a copy does not duplicate it. */
      if(ps.length===1&&!(ps[0].lbl&&ps[0].eqn)){
        var lp=paraAt(el,r.startContainer,r.startOffset),
          lv=lp&&lp.getAttribute('data-lbl'),
          le=lp&&lp.getAttribute('data-eqn')==='1';
        if((lv||le)&&lp===paraAt(el,r.endContainer,r.endOffset)){
          var bare=function(v){return String(v||'').replace(/[\s\u200b]+/g,'');};
          var got=String(r.toString()),all=String(lp.textContent||'');
          if(bare(got)===bare(all)||(got.split('$$').length>2
             &&got.split('$$').length===all.split('$$').length)){
            if(lv) ps[0].lbl=lv;
            if(le||lv) ps[0].eqn=1;
          }
        }
      }
      var txt=parasText(ps).replace(/\u200b/g,'');
      var host=document.createElement('div');
      parasDraw(host,ps);
      [].forEach.call(host.children,function(q){
        if(q.hasAttribute('data-list')) q.style.display='list-item';});
      try{
        e.clipboardData.setData('text/plain',txt);
        /* marked as ours, so a paste anywhere this page is not (another
           window, the page opened again) keeps the look */
        var need=copyNeeds(ps);
        e.clipboardData.setData('text/html','<div data-jv-copy="1"'
          +(need?' data-jv-need="'+esc(JSON.stringify(need))
            .replace(/"/g,'&quot;')+'"':'')+'>'
          +host.innerHTML+'</div>');
      }catch(err){return null;}
      copiedParas=ps;
      e.preventDefault();
      if(cut){
        var del=function(){
          var done=false;
          /* (with changes tracked the words cut stay, struck through) */
          if(el.classList.contains('lb-tx')&&lbTrackOn()){
            lbTrackDelete(el,'deleteByCut');return true;}
          if(el.classList.contains('lb-tx')&&lbTblMixDel(el)) return true;
          edOp(el,function(){
            done=paraDelSel(el,true);
            paraNormalize(el);});
          paraDecorate(el);
          if(el.__jvSoon) el.__jvSoon();
          return done;
        };
        /* inside the browser's own cut command (the ribbon's Cut runs
           execCommand('cut')) a nested command does nothing, so the words
           go once that command has finished */
        if(!del()) setTimeout(del,0);
      }
      return txt;
    }
    el.addEventListener('copy',function(e){
      rememberTextCopy(copyParas(e,false));});
    el.addEventListener('cut',function(e){
      rememberTextCopy(copyParas(e,true));});
    /* Several paragraphs pasted are several paragraphs. Left to the
       browser, lines pasted as plain text would stay "\n"s inside the
       caret's paragraph: three lines under one bullet, and in the .pptx two
       of them unbulleted at the margin. As in PowerPoint and Word, each line
       is a paragraph of its own and takes the caret paragraph's level and
       marker; a pasted list keeps its own. Colours are the page's, not the
       source's (PowerPoint's "use destination theme"), since a copy from
       this editor carries the white the words were drawn in. It is one step
       of the editor's undo. */
    function pasteParas(cd,plainOnly,e){
      var html='',txt='',ps=null;
      try{txt=String(cd.getData('text/plain')||'').replace(/\r\n?/g,'\n');}
      catch(err){}
      /* into a code block, the words as typed, one line each */
      var sp=window.getSelection(),pp=(sp&&sp.rangeCount)
        ?paraAt(el,sp.getRangeAt(0).startContainer,sp.getRangeAt(0).startOffset)
        :null;
      if(txt&&paraIsCode(pp)){
        e.preventDefault();e.stopPropagation();
        paraPaste(el,txt.replace(/^\n+|\s+$/g,'').split('\n').map(function(l){
          return paraNew({},esc(l));}));
        return true;
      }
      if(!plainOnly){try{html=cd.getData('text/html')||'';}catch(err){}}
      /* words copied out of a box of ours carry only the colours put on
         them, not the white they were drawn in, so they keep them */
      var mem=plainOnly?null:(lastTextCopy&&lastTextCopy.ps
          &&lastTextCopy.txt===txt.trim())?lastTextCopy
        :typeof clipParas==='function'?clipParas(txt):null,mine=!!mem;
      var need=mine?mem.need:needsRead(html),
        inLb=paraOn&&el.classList.contains('lb-tx'),
        brought=needsPut(need),mps=mine?deep(mem.ps):null;
      if(mps) linksHere(mps,null,pres.slides);
      if(need&&mps&&inLb) needsNotes(need,mps);
      function step(){
        if(brought) edAlso(el,function(back){brought(!back);});
        /* the marks drawn as what they read, in the paste's own step */
        if(need&&inLb&&el._redress) lbDrawJoin(el,function(){
          /* a node of its own keeps the caret after a mark redrawn */
          var sl=window.getSelection(),at=document.createTextNode('');
          if(!sl.rangeCount||!el.contains(sl.anchorNode)){
            el._redress();return;}
          sl.getRangeAt(0).insertNode(at);
          el._redress();
          var r=document.createRange();
          r.setStartBefore(at);at.remove();
          sl.removeAllRanges();sl.addRange(r);
        });
      }
      /* cells, and a table, pasted into a logbook's text */
      if(inLb){
        var tbIn=lbTblPaste(el,mine?'<div data-jv-copy="1">'
          +parasHtml(mps)+'</div>':html,txt,plainOnly,e);
        if(tbIn===true){step();return true;}
        if(tbIn&&!mine) html=tbIn;
      }
      var own=false;
      if(mine){ps=paraTrim(mps);own=true;}
      else if(html&&/<(p|div|li|br|h[1-6]|tr|pre|blockquote)\b/i.test(html)){
        ps=paraTrim(parasParse(pasteClean(html),null));own=true;}
      if((!ps||ps.length<2)&&(txt.trim().indexOf('\n')>=0
         ||(!ps&&txt.indexOf('\n')>=0))){
        ps=txt.replace(/\n+$/,'').split('\n').map(function(l){
          return paraNew({},esc(l));});
        own=false;
      }
      /* Pasted words are just the words, with no extra lines around them. A
         page or a document puts its words in a block, often with a blank
         line at either end. One paragraph was left to the browser, which
         split the line the caret was on to fit the block in; several kept
         their blank ends. The ends are trimmed, and a single paragraph
         joins the caret's like any first paragraph. A blank line between
         pasted lines is the writer's and stays. */
      ps=paraTrim(ps||[]);
      if(!ps.length) return false;
      /* a copied heading is not the one the references point at: its label
         stays only when nothing holds it any more (a cut) */
      ps.forEach(function(p){
        if(p.lbl&&!(typeof refHeld==='function'&&!refHeld(p.lbl))){
          if(paraEqnOk(p)) p.eqn=1;   /* the copy is numbered too */
          delete p.lbl;
        }
        if(p.eqn&&p.h.indexOf('\\label')>=0&&typeof refLinesNew==='function')
          p.h=refLinesNew(p.h,refHeld);
        /* nor does a copy take a bookmark along */
        p.h=lbBmStrip(p.h,el.classList.contains('lb-tx'));});
      /* the lines of a page of a PDF are its paragraphs again (22b) */
      var pj=null,raw=ps;
      if(!mine&&ps.length>2&&typeof pdfJoin==='function'&&!looksLikeCode(txt)
         &&ps.every(function(q){
           return !q.list&&!q.lvl&&!q.st&&!q.tbl&&q.h.indexOf('<')<0;}))
        pj=pdfJoin(ps.map(function(q){return paraPlain(q.h);}).join('\n'));
      if(pj){ps=pj.paras.map(function(l){return paraNew({},esc(l));});own=false;}
      ps.own=own;
      if(mps) ps.after=mps.after;
      else if(need&&inLb&&!plainOnly) needsNotes(need,ps);
      e.preventDefault();e.stopPropagation();
      paraPaste(el,ps);
      step();
      if(pj) pdfJoinTell(el,pj,raw);
      return true;
    }
    el.addEventListener('paste',function(e){
      if(!el.isContentEditable) return;
      var cd=e.clipboardData;
      /* plain paste: the browser's own, and nobody else's (the document's
         handler would turn a copied figure's words into a figure). Its
         lines are still lines. */
      if(codePlain){
        codePlain=0;e.stopPropagation();
        if(paraOn&&cd) pasteParas(cd,true,e);
        return;
      }
      if(!cd) return;
      /* a notebook figure this page has belongs to the slide, not this box
         (the document's paste puts it there); one it does not have is words
         like any others */
      var cc5=cellClipOf(cd);
      if(cc5&&cellRefHere(cc5)) return;
      /* and so do objects copied off a slide (the same) */
      if(!txOwnA(el)&&stage.contains(el)&&typeof clipThings==='function'
         &&clipThings(cd)) return;
      var txt='';
      try{txt=cd.getData('text/plain')||'';}catch(err){return;}
      var s5=pres.slides[cur],a5=s5&&annotByIdx(s5,idx);
      /* a title, a subtitle and a bullet list all reach editableText and
         none of them is a thing to turn into a code block */
      /* ...and not a markdown box: a fenced paste is markdown's own code
         block, which notesHtml colours in the fence's language */
      var code5=!!txt&&!!a5&&a5.k==='text'&&!a5.md&&!isShapeText(a5)
        &&!boxHasList(a5)
        &&!paraEls(el).some(function(q){return q.hasAttribute('data-list');})
        &&!String(el.innerText||'').trim()&&looksLikeCode(txt);
      var f5=code5?codeFence(txt):null;
      var src5=code5?(f5?f5.src:txt).replace(/\r/g,'').replace(/\s+$/,''):'';
      if(!src5){
        if(paraOn) pasteParas(cd,false,e);
        return;
      }
      e.preventDefault();e.stopPropagation();
      /* The box becomes a code box: the source is kept as typed, its
         language comes from the fence or a guess, and it is coloured from
         then on. */
      cbBecome(a5,src5,f5?f5.lang:'');
      /* the model is already right, so do not go through commitNow: it
         would read the words back out of innerText and give whitespace
         one more chance to be normalised. Re-render instead, which ends
         the edit -- correct, the box is finished. Removing a focused
         node fires no blur in Chrome or Firefox; the editor is shut
         first anyway, and a late blur stands down (__jvGone), because
         its words would now be written into a code box.
         markDirty is loud on purpose: the toast promises an undo and
         histPush is what makes that true. */
      clearTimeout(typeT);endEdit();el.__jvGone=1;delete el.__jvFlush;
      markDirty();
      var l5=stage.querySelector('.annot-layer');
      if(l5){renderAnnots(l5,s5);selectAnnot(l5,idx);}
      toast('Pasted as '+cbLangName(a5.lang)+' code');
    });
    /* Words dropped on the box go in where they fall, as pasted ones do. In
       a box of paragraphs a line is a paragraph and the words take the
       page's colours (pasteParas); in a title they are words. A box not
       open for typing opens at the drop, as on a double-click. An
       equation's box (its editor) and a linked note's (the note's words)
       are not typed in, so they take no drop. */
    wordsDropWire(el,function(t,h,e){
      if(paraOn&&pasteParas(e.dataTransfer,false,e)) return;
      var hc=(editMode==='true'&&h)?pasteClean(h):'';
      function put(){
        if(hc) document.execCommand('insertHTML',false,hc);
        else document.execCommand('insertText',false,
          String(t).replace(/\r/g,''));
      }
      if(!paraOn){put();return;}
      edOp(el,function(){put();paraNormalize(el);});
      paraDecorate(el);
      if(el.__jvSoon) el.__jvSoon();
    },{open:function(){
      if(tool!=='select') return false;
      var sd=pres.slides[cur],ad=typeof idx==='number'&&sd?annotByIdx(sd,idx):null;
      if(ad&&typeof isMaths==='function'&&isMaths(ad)) return false;
      var ld=typeof jnLinkedAt==='function'?jnLinkedAt(idx):null;
      if(ld&&!ld.note.pic) return false;
      if(ad&&!el.classList.contains('lb-tx')&&selAnnot!==idx)
        selectAnnot(layer,idx);
      beginEdit();
      return el.isContentEditable;
    }});
    el.addEventListener('mousedown',function(e){
      if(tool!=='select') return;   /* placing mode: draw over me */
      /* the span owns the mouse only while typing (caret placement).
         Otherwise the event must bubble to the layer handler, the only
         place startMove is armed. Stopping it unconditionally would let a
         text box be selected but never dragged, and would break shift
         multi-select. */
      if(el.isContentEditable) e.stopPropagation();
    });
  }
  /* a figure frame hugs its plot: the frame element is sized to the
     image's contained fit inside the stored rect, so the selection outline
     + resize handle sit exactly on the plot with no letterbox gap. The
     stored rect is left alone at render time (a slide renders at several
     scales — stage, film thumbnails, vpage — and mutating the model from
     whichever layer happens to render would compound); only an explicit
     resize gesture normalises it (startResize). */
  function figFit(layer,a,img){
    if(!img||!img.naturalWidth||!img.naturalHeight) return null;
    var lw=layer.clientWidth,lh=layer.clientHeight;
    if(!lw||!lh) return null;
    var aw=a.w||34,ah=a.h||30,ap=anchorPos(a,aw,ah);
    var fw=lw*aw/100,fh=lh*ah/100;
    var r=img.naturalWidth/img.naturalHeight;
    var w2=Math.min(fw,fh*r),h2=w2/r;
    return {x:ap.x+(fw-w2)/2/lw*100,
            y:ap.y+(fh-h2)/2/lh*100,
            w:w2/lw*100,h:h2/lh*100,ratio:r};
  }
  function figImg(c){
    if(c.querySelector('.figpager')) return null;   /* pager: several plots */
    var imgs=$$('.figframe img',c),pl=$$('.plot-fit',c);
    /* a Plotly figure's drawing has a size as a picture has */
    if(!imgs.length&&pl.length===1)
      return {naturalWidth:+pl[0].getAttribute('data-pw'),
        naturalHeight:+pl[0].getAttribute('data-ph')};
    return imgs.length===1?imgs[0]:null;   /* bokeh/html figs: no fit */
  }
  function fitFigFrame(layer,a,c){
    var img=figImg(c); if(!img) return;
    var tries=0,raf=0;
    function go(){
      /* One retry chain, however go was reached: _fitNow (below) calls it
         out of turn, and a second chain would double the tries */
      if(raf){cancelAnimationFrame(raf);raf=0;}
      /* the slide renders detached (no layout yet) and a freshly cloned
         <img> can lack its natural size — retry over a few frames until
         both have real dimensions; a replaced render just stops */
      var f=c.isConnected?figFit(layer,a,img):null;
      if(!f){if(tries++<8) raf=requestAnimationFrame(go);return;}
      var moved=(c.style.left!==f.x+'%'||c.style.top!==f.y+'%'
        ||c.style.width!==f.w+'%'||c.style.height!==f.h+'%');
      c.style.left=f.x+'%';c.style.top=f.y+'%';
      c.style.width=f.w+'%';c.style.height=f.h+'%';
      /* The frame has just moved, and any arrow attached to it was routed
         to where it used to be: annotRectPct measures the rendered element
         for an aspect-fitted figure, and this fit lands a frame or two
         after the arrows were drawn. Redraw arrows only. Redrawing the
         figures from here would fit them again and never settle. */
      if(moved) scheduleArrowRedraw(layer);
    }
    /* The fit, on demand. It lands a frame or two after the slide is drawn
       (detached, then the image's size), and the Move transition measures
       the box the moment the slide is in. Without a fit first it would take
       the stored box for where the figure is and play it from a box it is
       about to leave. playFlip asks for the fit first. */
    c._fitNow=go;
    if(!img.naturalWidth){
      img.addEventListener('load',go,{once:true});
      if(img.decode) img.decode().then(go).catch(function(){});
    }
    go();
  }
  /* One arrow, drawn. It is lifted out of the render loop so it can run in
     a second pass, after every other item is in the DOM (see the two-pass
     comment in renderAnnots), and so a figure that finishes fitting later
     can ask for the arrows alone to be redrawn (redrawArrows). */
  /* Where an arrow's ink goes. Normally on top of everything, but an arrow
     that keeps its place in the stacking order (a.zk, which a .pptx import
     sets on a line that something drawn later covers, such as a red
     underline hidden by a black box) draws its stroke in an svg of its own,
     just before the first item above it, so what PowerPoint drew over it
     covers it again. The svg is click-transparent, like the top layer, and
     its markers stay in the top layer's defs (url(#id) reaches across). */
  function arrowInkHost(layer,a,i,svgTop){
    if(!a||!a.zk) return svgTop;
    var z=layer.querySelector('svg.an-svgz[data-z="'+i+'"]');
    if(z) return z;
    z=document.createElementNS(AN_NS,'svg');
    z.setAttribute('class','an-svgz');
    z.setAttribute('data-z',i);
    var vb=svgTop.getAttribute('viewBox');
    if(vb) z.setAttribute('viewBox',vb);
    var pa=svgTop.getAttribute('preserveAspectRatio');
    if(pa) z.setAttribute('preserveAspectRatio',pa);
    var next=null;
    for(var c=layer.firstElementChild;c;c=c.nextElementSibling){
      var di=c.getAttribute('data-idx');
      if(di!=null&&+di>i&&!c.closest('svg')){next=c;break;}
    }
    if(next) layer.insertBefore(z,next);
    else if(svgTop.parentNode===layer) layer.insertBefore(z,svgTop);
    else layer.appendChild(z);
    return z;
  }
  var anMkSeq=0;
  function drawArrow(layer,s,a,i,svg,svgTop,defs,editing){
    var col=strokeCol(a,s);   /* and an arrow follows it too */
    /* inside a render, measured up front with the rest (paintAnnots) */
    var pre=layer._hPass&&layer._hPass.arrows;
    var ends=(pre&&pre.ends[i])||arrowEnds(layer,s,a,i);
    var hs=headSize(a),sw=a.sw||3,swPx=strokePx(a,layer);
    /* a head is scaled by the LINE's width as well as its own size
       setting, so a fat arrow does not end in a pinhead.
       This reads the STORED weight, never the resolved pixels:
       markerUnits defaults to strokeWidth, so the head already grows
       with the page for free. Clamping on pixels instead would make
       the head-to-line ratio change with the zoom. */
    var mw=hs.mul*Math.max(0.55,Math.min(2.2,sw/3));
    /* an imported head keeps PowerPoint's own multiple of the line's width
       (a.hmul) until a size is picked here */
    if(+a.hmul>0) mw=Math.max(1.5,Math.min(12,+a.hmul));
    function mkHead(which,type){
      var h=HEAD_BY[type];
      if(!h||type==='none'||!h.path) return '';
      /* named per drawn slide: a printed or scrolled page holds many
         slides, and a head named by place alone would be another slide's */
      if(!layer._mkId) layer._mkId=++anMkSeq;
      var id='an-h'+which+'-'+layer._mkId+'-'+i;
      var mk=document.createElementNS(AN_NS,'marker');
      mk.setAttribute('id',id);
      mk.setAttribute('viewBox','0 0 10 10');
      mk.setAttribute('refX',h.open?'9':'8');
      mk.setAttribute('refY','5');
      mk.setAttribute('markerWidth',mw);
      mk.setAttribute('markerHeight',mw);
      /* auto-start-reverse points a START marker back down the line,
         so one path definition serves both ends */
      mk.setAttribute('orient','auto-start-reverse');
      var mp=document.createElementNS(AN_NS,'path');
      mp.setAttribute('d',h.path);
      if(h.open){
        mp.setAttribute('fill','none');
        mp.setAttribute('stroke',col);
        mp.setAttribute('stroke-width','1.8');
        mp.setAttribute('stroke-linecap','round');
      } else mp.setAttribute('fill',col);
      mk.appendChild(mp);defs.appendChild(mk);
      return 'url(#'+id+')';
    }
    var mEnd=mkHead('e',headEnd(a)),mStart=mkHead('s',headStart(a));
    var lrA=(pre&&pre.lr)||layer.getBoundingClientRect();
    var d=arrowPath(ends,a,lrA.width,lrA.height);
    var ln=document.createElementNS(AN_NS,'path');
    ln.setAttribute('d',d);
    ln.setAttribute('class','an-arrow-line'+(selAnnot===i?' sel':''));
    ln.setAttribute('data-idx',i);
    ln.setAttribute('stroke',col);
    ln.setAttribute('fill','none');
    ln.setAttribute('stroke-width',swPx);
    ln.setAttribute('stroke-linecap',
      lineStyle(a)==='dot'?'round':'butt');
    ln.setAttribute('stroke-linejoin','round');
    var dsh=dashPx(a,layer);
    if(dsh) ln.setAttribute('stroke-dasharray',dsh);
    if(a.op!=null&&a.op<1) ln.style.opacity=a.op;
    var lfx=olkFilter(null,a,shadowOf(a),pageScale(layer));
    if(lfx) ln.style.filter=lfx;
    if(mEnd) ln.setAttribute('marker-end',mEnd);
    if(mStart) ln.setAttribute('marker-start',mStart);
    arrowInkHost(layer,a,i,svgTop).appendChild(ln);
    var hit=document.createElementNS(AN_NS,'path');
    hit.setAttribute('d',d);
    hit.setAttribute('fill','none');
    /* the grab path is Chrome, so its 16px stays screen-measured and
       does not scale with the page — otherwise a zoomed-out poster
       would leave a 2px target. But the ink can now be wider than 16px
       on a big page, so take whichever is larger. */
    hit.setAttribute('stroke-width',Math.max(16,swPx+10));
    hit.setAttribute('class','an-arrow-hit an-item');
    hit.setAttribute('data-idx',i);
    /* While editing, the grab path is on top with the ink. Underneath the
       items it kept frames clickable but made an arrow drawn over a picture
       unclickable, because the picture took every click. The ink is always
       on top, so what you can see is what you get; a frame under it stays
       clickable everywhere except the arrow's own band. svgTop is
       pointer-events:none, and only this path (an .an-item) takes clicks
       inside it. Presenting keeps it underneath, so tapping a picture to
       zoom still reaches it. */
    (editing?svgTop:svg).appendChild(hit);
    if(editing&&!pinned(a)){  /* a pinned arrow gets no live endpoints */
      /* A handle per corner. A faint one halfway along each segment adds a
         corner there, but only while bending (Bend line, or a double-click
         on the line). Otherwise those dots would sit on the line where it
         is grabbed to move it, and a drag would bend it. */
      var bending=lineBendFor===a;
      if(bending) arrowMids(a).forEach(function(m,mi){
        var h=document.createElement('span');
        h.className='an-endpt an-mid'+(selAnnot===i?' sel':'');
        h.style.left=m[0]+'%';h.style.top=m[1]+'%';
        h.setAttribute('data-idx',i);
        h.setAttribute('data-mid',mi);
        h.title='Drag to bend the line. Alt+click to remove this corner';
        layer.appendChild(h);
      });
      if(selAnnot===i&&bending){
        var pts0=[[ends.x1,ends.y1]].concat(
          arrowMids(a).map(function(m){return [m[0],m[1]];}),
          [[ends.x2,ends.y2]]);
        for(var sgi=0;sgi<pts0.length-1;sgi++){
          var ad=document.createElement('span');
          ad.className='an-endpt an-addpt';
          ad.style.left=((pts0[sgi][0]+pts0[sgi+1][0])/2)+'%';
          ad.style.top=((pts0[sgi][1]+pts0[sgi+1][1])/2)+'%';
          ad.setAttribute('data-idx',i);
          ad.setAttribute('data-addat',sgi);
          ad.title='Drag to bend the line here';
          layer.appendChild(ad);
        }
      }
      ['1','2'].forEach(function(which){
        /* an endpoint pinned to an item is not free to drag: it
           reports the attachment instead, and moves when that item
           moves */
        var tied=(which==='1'?a.c1:a.c2);
        var ep=document.createElement('span');
        ep.className='an-endpt an-endpt-'+which
          +(tied?' tied':'')+(selAnnot===i?' sel':'');
        ep.style.left=(which==='1'?ends.x1:ends.x2)+'%';
        ep.style.top=(which==='1'?ends.y1:ends.y2)+'%';
        ep.setAttribute('data-idx',i);
        ep.setAttribute('data-ep',which);
        ep.title=tied
          ?(tied.end?'Joined to another line. Drag away to separate'
            :'Attached to an object. Drag to detach')
          :'Drag to move this end. Drop the end on an object to attach it';
        layer.appendChild(ep);
      });
    }
  }
  /* One marking pass for both ordinary HTML items and the visible SVG
     stroke an arrow or line owns. It is a separate function because fitted
     figures redraw their attached arrows after the main render pass. */
  function markPrivateItems(layer,s){
    if(!privShown()) return;
    $$('.an-item[data-idx],.an-arrow-line[data-idx]',layer)
      .forEach(function(el){
        var a=(s.annots||[])[+el.getAttribute('data-idx')];
        if(a&&a.priv) el.classList.add('an-priv');
      });
  }
  /* what drawArrow writes on a stroke and on its grab path; and which of
     the two a path is, of which arrow */
  var ARROW_INK=['d','stroke','stroke-width','stroke-dasharray',
    'stroke-linecap','marker-start','marker-end'];
  function arrowBit(n){
    return (n.classList.contains('an-arrow-hit')?'h':'l')
      +n.getAttribute('data-idx');
  }
  /* An arrow whose moment this is not (it has left, or it is tied to
     another figure of a flip book) is not drawn in the show. The pass that
     removes everything else of that kind runs before any arrow is drawn,
     so without this check an arrow that had left would come back on the
     next click. */
  function arrowOff(s,a){
    return mode!=='edit'&&stepTied(a)&&!stepShows(s,a);
  }
  /* Redraws just the arrows against the layer as it stands now. A figure
     frame settles into its aspect-fitted box asynchronously (fitFigFrame
     retries until the <img> reports a natural size), so an arrow attached
     to one is first routed to the pre-fit rect and must be told when the
     figure has moved. */
  /* `live`: a drag or a held arrow key is moving things right now. The
     selection cannot change mid-gesture, so the arrows' own selection
     marks are put on the strokes just drawn (paintSelArrows) instead of
     a whole paintSel -- a class walk over every item and a measure of
     the selected one, on every mousemove. */
  function redrawArrows(layer,s,live,pic){
    if(!layer||!layer.isConnected||!s) return;
    var svg=layer.querySelector('svg:not(.an-svgtop)');
    var svgTop=layer.querySelector('svg.an-svgtop');
    if(!svg||!svgTop) return;
    var defs=svgTop.querySelector('defs');
    if(!defs){defs=document.createElementNS(AN_NS,'defs');
      svgTop.insertBefore(defs,svgTop.firstChild);}
    $$('.an-endpt',layer).forEach(function(n){n.remove();});
    /* The strokes and the grab paths (either svg) stay and keep what is
       drawn below. What the slide's builds, exits, story and links say is
       on them, and a stroke made afresh would have none of it: with a
       notebook figure on the slide, an arrow still to come would be
       visible from the start once the figure had been fitted. One that is
       arriving goes on arriving. */
    var was={};
    $$('.an-arrow-line,.an-arrow-hit',layer).forEach(function(n){
      was[arrowBit(n)]=n;});
    $$('marker',defs).forEach(function(n){n.remove();});
    var editing=(mode==='edit');
    var draw=[];
    (s.annots||[]).forEach(function(a,i){
      if(!a||a.k!=='arrow') return;
      /* a picture of a slide at one click: the arrows it has */
      if(pic){if(was['l'+i]) draw.push(i);return;}
      if(a.hide) return;                     /* hidden is hidden */
      if(a.priv&&!privShown()) return;
      if(arrowOff(s,a)) return;
      draw.push(i);
    });
    /* Every end is measured before any arrow is drawn, and the page's
       height with them (paintAnnots does the same). Each arrow drawn puts
       paths and handles into the layer, so measuring the next one's ends
       would lay the page out again, per arrow, per mousemove, during every
       drag on a slide with a diagram. Nothing an arrow draws moves an item,
       so the boxes measured first are the same boxes. */
    var own=!layer._hPass,pass=own?{h:0}:layer._hPass,outer=pass.arrows;
    if(own) layer._hPass=pass;
    try{
      if(draw.length){
        var pre={ends:{},lr:null};
        draw.forEach(function(i){
          pre.ends[i]=arrowEnds(layer,s,s.annots[i],i);});
        pre.lr=layer.getBoundingClientRect();
        layerH(layer);
        pass.arrows=pre;
      }
      draw.forEach(function(i){
        drawArrow(layer,s,s.annots[i],i,svg,svgTop,defs,editing);
      });
    } finally {
      pass.arrows=outer;
      if(own) layer._hPass=undefined;
    }
    $$('.an-arrow-line,.an-arrow-hit',layer).forEach(function(n){
      var o=was[arrowBit(n)];
      if(!o||o===n||o.parentNode!==n.parentNode) return;
      ARROW_INK.forEach(function(k){
        if(n.hasAttribute(k)) o.setAttribute(k,n.getAttribute(k));
        else o.removeAttribute(k);
      });
      o.style.opacity=n.style.opacity;o.style.filter=n.style.filter;
      o.classList.toggle('sel',n.classList.contains('sel'));
      n.remove();was[arrowBit(o)]=null;
    });
    Object.keys(was).forEach(function(k){if(was[k]) was[k].remove();});
    markPrivateItems(layer,s);
    if(editing){
      if(live) paintSelArrows(layer);
      else paintSel(layer);
    }
  }
  /* several figures on a slide all settle within a frame or two of each
     other, so coalesce their redraw requests into one */
  var arrowRedrawT=null;
  function scheduleArrowRedraw(layer){
    /* A layer that is a picture of another slide (the scroll view's), or a
       page drawn for an export, redraws its own slide's arrows, the way
       the show draws them, on a timer of its own. Through the shared one
       below it would draw `cur`'s arrows into the picture and cancel the
       live page's pending redraw. */
    if(layer&&layer.closest&&layer.closest('.sv-pic,.print-page')){
      if(typeof svArrowsSoon==='function') svArrowsSoon(layer);
      return;
    }
    clearTimeout(arrowRedrawT);
    arrowRedrawT=setTimeout(function(){
      var s=pres&&pres.slides&&pres.slides[cur];
      if(!s||!layer||!layer.isConnected) return;
      redrawArrows(layer,s);
      if(typeof mkFollow==='function') mkFollow(layer,s);
    },0);
  }
  /* ---- Tables ---------------------------------------------------------
     a.rows is an array of arrays of plain strings; a.thead marks the first
     row as headings; a.grid draws the rules; a.sw and a.color are the same
     stroke currency every other item uses, so the lines scale with the
     page like everything else instead of being a fixed pixel hairline that
     vanishes on an A0 poster.
     Column widths are equal unless a.cols says otherwise (percentages that
     sum to 100), which is what the column-drag handles write. */
  function tableRows(a){
    var r=a&&a.rows;
    return (Array.isArray(r)&&r.length)?r:[['']];
  }
  function tableCols(a){
    var n=(tableRows(a)[0]||[]).length||1;
    var c=a&&a.cols;
    if(Array.isArray(c)&&c.length===n) return c;
    var out=[],i;
    for(i=0;i<n;i++) out.push(100/n);
    return out;
  }
  /* keep every row the same length: a ragged model would put the column
     handles and the exports out of step with what is on screen */
  function tableNormalise(a){
    var rows=tableRows(a),n=0,i,j;
    for(i=0;i<rows.length;i++) n=Math.max(n,rows[i].length);
    n=Math.max(1,n);
    for(i=0;i<rows.length;i++){
      for(j=rows[i].length;j<n;j++) rows[i][j]='';
      rows[i].length=n;
    }
    a.rows=rows;
    if(Array.isArray(a.cols)&&a.cols.length!==n) delete a.cols;
    return a;
  }
  /* where a cell's words sit in it (a.va, a text box's own letters) */
  var TBL_VA={m:'middle',b:'bottom'};
  /* A table's rules. Its own line colour; else, for a table with no colour
     of its own, the deck's Lines and edges once that has been chosen; else
     '', which is the colour of its words (currentColor), which is the
     deck's Body text on every surface because the slide carries it
     (.slide in deck.css). The .pptx writer asks the same question. */
  function tableLine(a){
    return tokVal(a.line)||(a.color?'':tokOwn('line'));
  }
  /* a cell's own colour of words and weight, as rows parallel to a.rows
     (a.fills' twins); '' / null where it says none */
  function tableInkAt(a,ri,ci){
    var r=Array.isArray(a.inks)&&a.inks[ri];
    var v=Array.isArray(r)?r[ci]:'';
    return (typeof v==='string'&&v)?v:'';
  }
  function tableBoldAt(a,ri,ci){
    var r=Array.isArray(a.bolds)&&a.bolds[ri];
    if(!Array.isArray(r)||r[ci]==null) return null;
    return !!r[ci];
  }
  function drawTable(layer,s,a,i,editing,place){
    tableNormalise(a);
    var rows=tableRows(a),cols=tableCols(a);
    var host=document.createElement('div');
    host.className='an-item an-table'+(selAnnot===i?' sel':'')
      +(a.grid===0?' nogrid':'')
      +(a.tstyle?' tst-'+a.tstyle:'');
    var ap0=anchorPos(a,a.w,a.h);
    host.style.left=ap0.x+'%';host.style.top=ap0.y+'%';
    host.style.width=(a.w||40)+'%';host.style.height=(a.h||20)+'%';
    host.style.fontSize='calc('+fontPx(layer,a.size||2.2)
      +' * var(--talk-text,1))';
    if(a.lh) host.style.lineHeight=a.lh;
    if(a.font) host.style.fontFamily=fontCss(a.font);
    if(a.color) host.style.color=tokVal(a.color);
    if(a.va) host.style.setProperty('--tbl-va',TBL_VA[a.va]||'top');
    /* a.bg===0 means no fill, as the format bar's swatch reads it. The
       renderer must honour it as well as a.bgc, or the colour would stay
       on the page while the swatch says none. */
    if(a.bg!==0&&a.bgc) host.style.background=tokVal(a.bgc);
    /* the rules are page-relative like every other stroke on the canvas */
    host.style.setProperty('--tbl-sw',strokePx(a,layer).toFixed(2)+'px');
    /* a cell's margins as a .pptx states them (a.ins, in percent of the
       page height); the em padding was twice PowerPoint's at slide sizes
       and a styled table overflowed */
    if(Array.isArray(a.ins)&&a.ins.length===4){
      var tH=(layerH(layer)||600)/100;
      host.style.setProperty('--tbl-pad',[a.ins[1],a.ins[2],a.ins[3],
        a.ins[0]].map(function(v){return ((+v||0)*tH).toFixed(2)+'px';})
        .join(' '));
    }
    /* the table's rules, or its words' colour. It is the table's, not a
       cell's: currentColor would make the rules white round a cell whose
       dark fill turns its words white, and the .pptx draws them all one
       colour */
    host.style.setProperty('--tbl-line',tableLine(a)||tblGround(a,s).ink);
    applyCommon(host,a);
    applyCrop(host,a);
    host.setAttribute('data-idx',i);
    var tbl=document.createElement('table');
    tbl.className='an-tbl';
    var cg=document.createElement('colgroup');
    cols.forEach(function(w){
      var c=document.createElement('col');
      c.style.width=w+'%';cg.appendChild(c);});
    tbl.appendChild(cg);
    /* What each column holds, and everything that follows from it:
       alignment, decimals, unit, colour rule and footer. Computed once per
       draw and never stored, so editing a cell updates all five and none
       can go stale. */
    var metas=tableColMeta(a);
    var ranges=metas.map(function(m,ci){
      return tableRuleScales(a,ci)   /* and the two-colour scale */
        ?tableColRange(a,ci,tableBodyFrom(a)):null;});
    var groups=tableGroups(a);
    /* who draws each cell (a region's top-left draws it all), the look the
       table wears, and which cells are picked */
    var cover=tableCover(a),look=tableLook(a);
    var pick=(editing&&selAnnot===i)?tblPick(a):null;
    /* only some of its lines: each cell says which are its own */
    var sides=/^(all|none)$/.test(tableLines(a))?null:tableSidesOf(a);
    function edged(td,r,c,m){
      if(sides) td.style.borderWidth=
        tableSidesCss(sides(r,c,m),'var(--tbl-sw,1px)');
    }
    if(groups){
      var gtr=document.createElement('tr'),gc=0;
      gtr.className='an-tbl-head an-tbl-grouprow';
      groups.forEach(function(g){
        var gth=document.createElement('th');
        gth.colSpan=g.n;gth.textContent=g.text;
        edged(gth,0,gc,{rs:1,cs:g.n});gc+=g.n;
        if(!g.text) gth.className='an-tbl-gapgroup';
        if(look.hd){gth.style.background=look.hd;gth.style.color=look.hdInk;}
        gtr.appendChild(gth);
      });
      tbl.appendChild(gtr);
    }
    /* an even share each, as a hint: a browser treats a row height as a
       minimum, so short rows sit on the grid the box was drawn to and a
       long one still grows rather than clipping its own words */
    var drawn=rows.length+(groups?1:0)+(tableHasCalc(a)?1:0);
    var rowPct=(100/Math.max(1,drawn)).toFixed(4)+'%';
    rows.forEach(function(row,ri){
      var tr=document.createElement('tr');
      tr.style.height=rowPct;
      if(a.thead&&ri===0) tr.className='an-tbl-head';
      row.forEach(function(val,ci){
        var cov=cover[ri]&&cover[ri][ci];
        if(cov&&cov.at) return;          /* drawn by its region's corner */
        var isHead=(a.thead&&ri===0);
        var td=document.createElement(isHead?'th':'td');
        if(cov){td.rowSpan=cov.rs;td.colSpan=cov.cs;}
        edged(td,ri+(groups?1:0),ci,cov);
        var m=metas[ci]||{};
        td.textContent=isHead?(val==null?'':String(val))
          :tableFmtCell(val,m);
        /* a reference in a cell reads as what it points at (the cell opens
           as its token: startTableEdit) */
        if(typeof val==='string'&&tokHas(val)) td.textContent=figSubst(val,null);
        /* the box's own alignment still wins where it is set; a numeric
           column falls to the right, which with a shared number of
           decimals is alignment on the point */
        if(a.align) td.style.textAlign=a.align;
        else if(!isHead&&m.align) td.style.textAlign=m.align;
        /* a cell's own fill, else its column's colour rule, else the
           table's look; the look's words and weight likewise */
        var lk=tableCellLook(a,look,ri,ci,isHead);
        var own=tableFillAt(a,ri,ci);
        /* a rule may paint the ground, the words or the weight */
        var rlk=isHead?null:tableRuleLook(a,ci,val,ranges[ci]);
        var fill=(rlk&&rlk.bg)||'';
        var ofp=fpCell(a,own);
        if(ofp) fpPut(td,ofp,pageScale(layer),1);
        else if(own) td.style.background=tokVal(own);
        else if(fill) td.style.background=fill;
        else if(lk.bg) td.style.background=lk.bg;
        var oink=own?tableInkOver(a,ofp?fpFlat(ofp):own)
          :fill?tableInkOver(a,tableRuleFlat(a,fill)):'';
        /* a cell's own words and weight (a.inks, a.bolds), as a .pptx table
           style gives them, such as white on the header */
        var cink=tableInkAt(a,ri,ci);
        if(cink) td.style.color=tokVal(cink);
        else if(rlk&&rlk.ink) td.style.color=rlk.ink;
        else if(oink||lk.ink) td.style.color=oink||lk.ink;
        var cb=tableBoldAt(a,ri,ci);
        if(cb!=null) td.style.fontWeight=cb?'700':'400';
        else if(lk.b||(rlk&&rlk.b)) td.style.fontWeight='700';
        if(!isHead&&m.t==='num') td.classList.add('an-tbl-num');
        td.dataset.r=ri;td.dataset.c=ci;
        if(pick&&ri>=pick.r0&&ri<=pick.r1&&ci>=pick.c0&&ci<=pick.c1)
          tblPickMark(td,pick);
        if(editing){
          /* the whole table drags from any cell but the one being typed
             in; a click that does not move it is the cell's (cellPress) */
          var down=null;
          td.addEventListener('mousedown',function(e){
            down={x:e.clientX,y:e.clientY};});
          td.addEventListener('click',function(e){
            if(!down||e.detail>1) return;
            if(Math.abs(e.clientX-down.x)>4||Math.abs(e.clientY-down.y)>4)
              return;
            cellPress(td,e);
          });
          td.addEventListener('dblclick',function(e){
            e.stopPropagation();cellTwice(td);});
        }
        tr.appendChild(td);
      });
      tbl.appendChild(tr);
    });
    /* the footer, computed from the cells above it every time */
    var calc=tableCalcRow(a,metas);
    if(calc){
      var ctr=document.createElement('tr');
      ctr.className='an-tbl-calc';
      ctr.style.height=rowPct;
      calc.forEach(function(v,ci){
        var ctd=document.createElement('td');
        ctd.textContent=v;
        edged(ctd,drawn-1,ci);
        if(a.align) ctd.style.textAlign=a.align;
        else if((metas[ci]||{}).align) ctd.style.textAlign=metas[ci].align;
        ctr.appendChild(ctd);
      });
      tbl.appendChild(ctr);
    }
    host.appendChild(tbl);
    /* A still click on a cell picks it, and on a table that was the
       selection already it puts the caret there as well, as the second click
       on a text box does. Shift+click stretches the pick to a rectangle. */
    var ready=false,fresh=null;
    function cellPress(td,e){
      if(td.isContentEditable) return;
      var r=+td.dataset.r,c=+td.dataset.c;
      tblPickCell(i,r,c,!!e.shiftKey);
      if(!ready||e.shiftKey) return;
      startTableEdit(layer,s,a,i,td,r,c);
      if(!caretToPoint(td,e.clientX,e.clientY)) caretEnd(td);
      fresh=td;
    }
    /* A double-click types over what the cell holds (its first click may
       have put the caret there); in a cell already being typed in it takes
       a word, as the browser has it. */
    function cellTwice(td){
      if(!td.isContentEditable)
        startTableEdit(layer,s,a,i,td,+td.dataset.r,+td.dataset.c);
      else if(fresh===td) caretAll(td);
    }
    if(editing){
      host.appendChild(mkResize({c:'Drag to resize'}));
      host.appendChild(mkRotate());
      /* a still press on a column's grip, or one that selecting the table
         has just put a grip over, is a press on the cell below it */
      var at0=null;
      var cellBelow=function(e){
        if(e.target!==host&&!e.target.classList.contains('an-tblgrip'))
          return null;
        if(!at0||Math.abs(e.clientX-at0[0])>2||Math.abs(e.clientY-at0[1])>2)
          return null;
        var td=document.elementsFromPoint(e.clientX,e.clientY)
          .filter(function(x){return host.contains(x)
            &&x.hasAttribute('data-r');})[0];
        return td&&!td.isContentEditable?td:null;
      };
      host.addEventListener('mousedown',function(e){
        at0=[e.clientX,e.clientY];
        if(e.detail>1) return;
        fresh=null;
        ready=mode==='edit'&&tool==='select'&&!canvasAsks()&&e.button===0
          &&!e.ctrlKey&&!e.metaKey&&!e.altKey
          &&selSet.length===1&&selAnnot===i;
      },true);
      host.addEventListener('click',function(e){
        var td=e.detail>1?null:cellBelow(e);
        if(td) cellPress(td,e);
      });
      host.addEventListener('dblclick',function(e){
        var td=cellBelow(e); if(!td) return;
        e.stopPropagation();cellTwice(td);
      });
    }
    if(place) place(host); else layer.appendChild(host);
  }
  /* A selected table's column grips, one on each boundary, so widths
     are dragged rather than typed into a dialog. Drawn with the selection
     (paintSel). A grip is only where the edge is drawn: a merged cell that
     runs over the edge keeps the presses on its middle. */
  function tblGrips(layer){
    $$('.an-tblgrip',layer).forEach(function(g){g.remove();});
    var s=pres.slides[cur],i=selAnnot,a=s&&(s.annots||[])[i];
    if(!a||a.k!=='table'||selSet.length!==1||lockedAll(a)) return;
    var host=layer.querySelector('.an-table[data-idx="'+i+'"]');
    if(!host) return;
    var cols=tableCols(a),acc=0;
    var ms=tableMerges(a).sort(function(p,q){return p.r-q.r;});
    function grip(at,left,top,end){
      var g=document.createElement('span');
      g.className='an-tblgrip';
      g.style.left=left+'%';
      if(end!=null){
        if(end-top<4) return;
        g.style.top=top+'px';g.style.height=(end-top)+'px';
        g.style.bottom='auto';
      }
      g.title='Drag to resize this column';
      g.addEventListener('mousedown',function(ev){
        startColDrag(layer,s,a,i,at,ev);});
      host.appendChild(g);
    }
    cols.forEach(function(w,at){
      if(at===cols.length-1) return;
      acc+=w;
      var from=0,cut=false;
      ms.forEach(function(m){
        if(m.c>at||m.c+m.cs-1<=at) return;
        var td=host.querySelector('[data-r="'+m.r+'"][data-c="'+m.c+'"]');
        if(!td) return;
        cut=true;
        grip(at,acc,from,td.offsetTop);
        from=td.offsetTop+td.offsetHeight;
      });
      if(cut) grip(at,acc,from,host.offsetHeight); else grip(at,acc);
    });
  }
  /* is the caret on the first (up) or last line of the cell's words? An
     empty cell, or a caret the browser gives no box, counts as one line */
  function cellEdgeLine(td,up){
    var sel=window.getSelection();
    if(!sel.rangeCount) return false;
    var r=sel.getRangeAt(0).cloneRange();r.collapse(up);
    var rc=r.getClientRects()[0]||r.getBoundingClientRect();
    var all=document.createRange();all.selectNodeContents(td);
    var b=all.getBoundingClientRect();
    if(!b.height) return true;
    if(!rc||!rc.height) return !/\n/.test(td.innerText.replace(/\n+$/,''));
    var m=(rc.top+rc.bottom)/2;
    return up?m-b.top<rc.height:b.bottom-m<rc.height;
  }
  /* all of these words highlighted, and the caret after the last of them */
  function caretAll(el){
    try{
      var r=document.createRange();r.selectNodeContents(el);
      var sel=window.getSelection();sel.removeAllRanges();sel.addRange(r);
    }catch(e){}
  }
  function caretEnd(el){
    caretAll(el);
    try{window.getSelection().collapseToEnd();}catch(e){}
  }
  /* type into one cell. contenteditable on the <td> itself, so the caret,
     selection and spellcheck all behave the way they do in a text box. */
  function startTableEdit(layer,s,a,idx,td,ri,ci){
    if(lockedAll(a)) return;
    /* the cell being typed in is the picked cell, so Cell fill and Merge
       act on it without leaving the words, and the colour, B and Delete are
       for it and not for the table (tblBlock) until Escape or another pick */
    tblSel={s:s,i:idx,r0:ri,c0:ci,r1:ri,c1:ci,own:1};
    /* what the listeners below ask: a cell opened again has those of each
       time before, and only the last are its own */
    var visit=td.__jvCell={};
    /* a cell with a reference opens as its token, or the number drawn would
       be what is written back */
    var raw0=a.rows&&a.rows[ri]?a.rows[ri][ci]:null;
    if(typeof raw0==='string'&&tokHas(raw0)) td.textContent=raw0;
    td.contentEditable='plaintext-only';
    liveEdOn(td);   /* the open editors (flushTextEdits) */
    td.spellcheck=true;
    td.focus({preventScroll:true});
    tblPaint();
    caretAll(td);
    fmtPaneSync();   /* (it is the picked cell now: the panel's Cell) */
    /* a press in it is the words', as in a text box: it puts the caret there
       or highlights, and does not take hold of the table */
    td.addEventListener('mousedown',function(e){
      if(td.__jvCell===visit&&td.isContentEditable&&tool==='select')
        e.stopPropagation();});
    function writeCell(){
      a.rows[ri][ci]=(td.innerText||'').replace(/\r/g,'')
        .replace(/\n+$/,'');
    }
    /* a table cell is a text edit too, and needs the same flush as a box
       (see commitNow). It commits words that changed since the last
       commit, and only those. */
    var cellWas=null;
    function flushCell(){
      var v=(td.innerText||'').replace(/\r/g,'').replace(/\n+$/,'');
      if(v===cellWas) return;
      cellWas=v;
      writeCell();markDirty(true);
    }
    td.__jvFlush=flushCell;
    /* The browser's own undo takes back what was typed in the cell. `own`:
       there is something of it to take back, `ahead`: words taken back that
       Ctrl+Y brings again, `last`: those words. */
    var cellIs=td.innerText,own=false,ahead=false,last='';
    var cellT=null;
    td.addEventListener('input',function(e){
      if(td.__jvCell!==visit) return;
      if(e.inputType==='historyUndo'){ahead=true;own=td.innerText!==cellIs;}
      else {
        own=true;
        if(e.inputType!=='historyRedo'){ahead=false;last=td.innerText;}
      }
      clearTimeout(cellT);
      cellT=setTimeout(flushCell,900);
      autoCorrect(td,e,a);
      /* and takes a reference as a box does */
      if(typeof refTyped==='function') refTyped(td,e);
    });
    function commit(){
      clearTimeout(cellT);
      delete td.__jvFlush;
      writeCell();
      td.contentEditable='false';
      liveEdOff(td);
      markDirty();
      /* ...and reads as what it points at again, once nothing reads the
         cell back (a Tab's commit is followed by the blur's) */
      setTimeout(function(){
        var v=a.rows&&a.rows[ri]?a.rows[ri][ci]:null;
        if(!td.isContentEditable&&typeof v==='string'&&tokHas(v))
          td.textContent=figSubst(v,null);
      },0);
    }
    td.addEventListener('blur',commit,{once:true});
    td.addEventListener('keydown',function(e){
      if(td.__jvCell!==visit) return;
      /* the deck's own keys work from a cell, as from a text box */
      if(fileKey(e)||findKey(e)) return;
      if((e.ctrlKey||e.metaKey)&&!e.altKey&&!e.shiftKey&&/^b$/i.test(e.key)){
        e.preventDefault();e.stopPropagation();tblBlockBold();return;}
      if(pptTextKey(e)){e.preventDefault();e.stopPropagation();return;}
      e.stopPropagation();
      /* with nothing typed in the cell, Ctrl+Z and Ctrl+Y are the file's */
      if((e.ctrlKey||e.metaKey)&&!e.altKey&&/^[zy]$/i.test(e.key)){
        var bk=/z/i.test(e.key)&&!e.shiftKey;
        if(own||(ahead&&!bk)) return;
        e.preventDefault();
        if(ahead) td.textContent=last;
        tblHistOn(td,a,idx,bk);
        return;
      }
      /* Enter and Tab end the word before the caret, as a space does */
      if((e.key==='Enter'||e.key==='Tab')&&!e.isComposing) acLeave(td,a);
      /* a new line in the cell: Shift+Enter, as in a text box, and Alt+Enter,
         as in a spreadsheet */
      if(e.key==='Enter'&&(e.shiftKey||e.altKey)&&!e.isComposing){
        e.preventDefault();
        document.execCommand('insertLineBreak');
        return;
      }
      /* Tab along, Enter down - the two moves that make a table usable
         without reaching for the mouse between every cell */
      var nr=ri,nc=ci;
      if(e.key==='Tab'){e.preventDefault();
        nc=ci+(e.shiftKey?-1:1);
        if(nc>=a.rows[ri].length){nc=0;nr=ri+1;}
        else if(nc<0){nc=a.rows[ri].length-1;nr=ri-1;}
        /* Tab out of the last cell adds a row, as PowerPoint does, rather
           than ending the edit */
        if(nr>=a.rows.length&&!e.shiftKey){tableGrow(a,'row',1);}
      } else if(e.key==='Enter'){e.preventDefault();nr=ri+1;}
      /* Escape is back to the table, which Delete and the arrows are then
         for */
      else if(e.key==='Escape'){
        e.preventDefault();td.blur();
        if(tblSel) tblSel.own=0;
        tblPaint();showFmt();
        return;
      }
      /* Up from a cell's first line and Down from its last go to the cell
         above or below, as in PowerPoint; inside the cell they move the
         caret, and past the table's edge they do nothing more */
      else if((e.key==='ArrowUp'||e.key==='ArrowDown')&&!e.shiftKey
              &&!e.altKey&&!e.ctrlKey&&!e.metaKey
              &&cellEdgeLine(td,e.key==='ArrowUp')){
        nr=ri+(e.key==='ArrowUp'?-1:1);
        if(nr<0||nr>=a.rows.length) return;
        e.preventDefault();
      }
      else return;
      var up=e.key==='ArrowUp';
      commit();
      /* past the cells a region covers, to the next one drawn: a region's
         corner is reached from its own row and column */
      var cv=tableCover(a),guard=0;
      while(nr>=0&&nr<a.rows.length&&nc>=0&&nc<a.rows[0].length
            &&cv[nr][nc]&&cv[nr][nc].at&&guard++<500){
        var anc=cv[nr][nc].at;
        if(e.key==='Tab'){
          /* jump to a corner only on the row being entered. A corner a row
             up (a vertical region's) is behind us, and going back to it
             would loop Tab round it forever. */
          if((anc[0]===ri&&anc[1]===ci)||anc[0]!==nr){
            nc+=e.shiftKey?-1:1;
            if(nc>=a.rows[nr].length){nc=0;nr++;}
            else if(nc<0){nc=a.rows[0].length-1;nr--;}
          } else {nr=anc[0];nc=anc[1];}
        } else {
          if(anc[0]===ri&&anc[1]===ci) nr+=up?-1:1;
          else {nr=anc[0];nc=anc[1];}
        }
      }
      if(nr<0||nr>=a.rows.length||nc<0||nc>=a.rows[0].length){
        td.blur();return;
      }
      renderAnnots(layer,s);selectAnnot(layer,idx);
      var nxt=layer.querySelector('.an-item[data-idx="'+idx+'"] '
        +'[data-r="'+nr+'"][data-c="'+nc+'"]');
      if(nxt) startTableEdit(layer,s,a,idx,nxt,nr,nc);
    });
  }
  /* Ctrl+Z (`back`) or Ctrl+Y from a cell with nothing of its own to take
     back: the cell is left, the file takes a step, and the keys go to the
     cell whose words it changed. Words typed in the cell and taken back
     (`td` holds them again) stay ahead of the step. */
  function tblHistOn(td,a,idx,back){
    if(!(back?undoStack:redoStack).length) return;
    var top=undoStack[undoStack.length-1],oid=a.oid;
    td.blur();
    if(back&&undoStack[undoStack.length-1]!==top) undo();
    var s=pres.slides[cur],b=s&&(s.annots||[])[idx];
    var was=b&&b.oid===oid?JSON.stringify(b.rows):'';
    if(back) undo(); else redo();
    var s2=pres.slides[cur],a2=s2&&(s2.annots||[])[idx],at=null;
    if(!was||!a2||a2.oid!==oid||a2.k!=='table') return;
    JSON.parse(was).forEach(function(row,r){row.forEach(function(v,c){
      if(!at&&a2.rows[r]&&c<a2.rows[r].length&&a2.rows[r][c]!==v) at=[r,c];});});
    var layer=stage.querySelector('.annot-layer'),td2=at&&layer
      &&layer.querySelector('.an-item[data-idx="'+idx+'"] [data-r="'+at[0]
        +'"][data-c="'+at[1]+'"]');
    if(!td2) return;
    selectAnnot(layer,idx);
    startTableEdit(layer,s2,a2,idx,td2,at[0],at[1]);
  }
  /* The caret in the selected table's picked cell, or in its first: a new
     table is ready for its words, and a character typed with a table
     selected goes in it (55 typeIntoSelected). The caret is after what the
     cell holds. Returns whether a cell took it. */
  function tableTypeIn(layer,idx){
    var s=pres.slides[cur],a=s&&(s.annots||[])[idx];
    if(!a||a.k!=='table'||lockedAll(a)) return false;
    var p=tblPick(a),at='.an-item[data-idx="'+idx+'"] ';
    var td=(p&&layer.querySelector(at+'[data-r="'+p.r0+'"][data-c="'
      +p.c0+'"]'))||layer.querySelector(at+'[data-r]');
    if(!td) return false;
    startTableEdit(layer,s,a,idx,td,+td.dataset.r,+td.dataset.c);
    caretEnd(td);
    return document.activeElement===td;
  }
  /* the cell being typed in, if one is */
  function liveCell(){
    var ae=document.activeElement;
    return ae&&ae.isContentEditable&&ae.closest
      ?ae.closest('.an-table [data-r]'):null;
  }
  /* keepTyping (30) for a cell: it is opened again, its caret where it was,
     after a change that draws the table anew and leaves its rows and columns
     as they were. */
  function cellKeep(td,fn){
    var i=+td.closest('.an-item').dataset.idx,at=caretAt(td),
      r=+td.dataset.r,c=+td.dataset.c;
    function shape(){
      var a=annotByIdx(pres.slides[cur],i);
      return a&&a.k==='table'
        ?tableRows(a).length+'x'+(tableRows(a)[0]||[]).length:'';
    }
    var was=shape();
    fn();
    if((td.isConnected&&td.isContentEditable)||shape()!==was) return;
    var layer=stage.querySelector('.annot-layer'),s=pres.slides[cur],
      nt=layer&&layer.querySelector('.an-item[data-idx="'+i+'"] [data-r="'
        +r+'"][data-c="'+c+'"]');
    if(!nt) return;
    startTableEdit(layer,s,s.annots[i],i,nt,r,c);
    caretPut(nt,at);
  }
  /* drag a column boundary. Only the two columns either side of the grip
     change, so the table's own width never moves. */
  function startColDrag(layer,s,a,idx,at,ev0){
    ev0.preventDefault();ev0.stopPropagation();
    var cols=tableCols(a).slice();
    var lr=layer.getBoundingClientRect();
    var tw=(a.w||40)/100*lr.width;
    var x0=ev0.clientX,a0=cols[at],b0=cols[at+1],went=false,was=deep(a);
    function mm(ev){
      if(!went&&Math.abs(ev.clientX-x0)<3) return;
      went=true;
      var d=(ev.clientX-x0)/(tw||1)*100;
      d=Math.max(-(a0-6),Math.min(b0-6,d));
      cols[at]=a0+d;cols[at+1]=b0-d;
      a.cols=cols.slice();
      renderAnnots(layer,s);selectAnnot(layer,idx);
    }
    function mu(){if(went) markDirty();}
    dragHold(mm,mu,function(){
      if(went){dragPut(a,was);dragUndone(layer,s);}});
  }
  /* add / remove rows and columns, relative to nothing in particular -
     the ribbon buttons act on the END, which is what you want 90% of the
     time and needs no cell to be selected first */
  /* Goes through tblInsert / tblDelete, so merged regions, cell fills and
     the per-column lists move with the line that went. `at` is the line to
     add after or remove, the end when absent. */
  function tableGrow(a,what,by,at){
    tableNormalise(a);
    var rows=a.rows,n=(rows[0]||[]).length;
    var len=what==='row'?rows.length:n;
    if(by>0){
      var to=at==null?len:at+1;
      tblInsert(a,what,to);tblLineLook(a,what,to);
    }
    else tblDelete(a,what,at==null?len-1:at);
    tableNormalise(a);
  }
  /* the fit pass itself. Called from renderAnnots and from the text
     commit -- see the note at its call site. */
  function fitTexts(layer,s,editing,kept){
    if(!layer||!s) return;
    /* no box keeps a height, nothing to fit -- and nothing to restyle:
       the class below re-styles every handle on the slide twice */
    if(!(s.annots||[]).some(function(a){
      return a&&a.k==='text'&&a.fh&&!a.hide;})) return;
    /* The selection's handles hang below a box (bottom:-7px, -16px on a
       small one) and scrollHeight counts them, so a selected box sized
       exactly to its fit line would read as overflowing and be flagged or
       have its words shrunk. They are left out of the measure while it
       runs. */
    layer.classList.add('an-fitting');
    try{fitEach(layer,s,editing,kept);}
    finally{layer.classList.remove('an-fitting');}
  }
  function fitEach(layer,s,editing,kept){
      (s.annots||[]).forEach(function(a,i){
        if(!a||a.k!=='text'||!a.fh) return;
        if(a.hide) return;                   /* hidden is hidden */
        if(twpOn(a)) return;                 /* (a shape fits itself) */
        var el=layer.querySelector('div.an-item[data-idx="'+i+'"]');
        if(!el||(kept&&kept.has(el))) return;
        if(isShapeText(a)){shpFit(layer,a,el);return;}
        var lr=layer.getBoundingClientRect();
        var want=a.fh/100*(lr.height||600);
        if(!(want>0)) return;
        el.style.removeProperty('--an-fit');
        var got=el.scrollHeight||el.getBoundingClientRect().height||0;
        if(!(got>0)) return;
        if(a.fit==='shrink'&&got>want){
          /* One ratio, then one refinement. Line wrapping is not linear
             in font size — shrinking can pull a word up onto the line
             above and free a whole line — so a single division
             overshoots. Two passes lands within a line; a loop would
             cost a layout per step for a difference nobody can see. */
          var k=Math.max(FIT_MIN,want/got);
          el.style.setProperty('--an-fit',k.toFixed(3));
          var got2=el.scrollHeight||0;
          if(got2>want&&got2>0){
            k=Math.max(FIT_MIN,k*(want/got2));
            el.style.setProperty('--an-fit',k.toFixed(3));
          }
          /* it can still fail: FIT_MIN is a floor, because text shrunk past
             legibility is not a fit but a different problem hidden. Nothing
             marks the box when it does; the overrun is plain to see. */
        }
      });
  }
  /* ---- Things only you can see ----
     Annotations visible only in presenter view, never to the audience or in
     exports.

     One predicate, at the one funnel. renderAnnots is the funnel every
     slide render passes through (the stage, the presenter view, the notes
     editor's preview and the PDF pages), so "should this be drawn" is asked
     once, next to the `hide` flag, rather than in each caller, where one
     could disagree and leak.

     What makes a render private: editing is private by definition. Every
     other render must say it is private, so the default is safe and a new
     render path shows nothing private unless it asks.

     What this does not claim: a private annotation is not drawn for the
     audience and never reaches a PDF or a .pptx, but it is stored in the
     deck, like speaker notes, so a deck file handed to somebody contains
     it. Dropping it from the save would mean a private note does not
     survive a reload. The menu says which of the two it is. */
  var privCtx=false;
  function privShown(){return privCtx||mode==='edit';}
  /* What a picture says it shows. Every image the deck draws goes through
     here: buildSlideNode and buildPrintRoot both funnel through
     renderAnnots, and exportDeckHtml serialises buildPrintRoot, so present
     mode, the presenter view, PDF and the standalone HTML all follow.

     Three states. `a.dec` means the author said it is decorative: alt=""
     is then correct and is paired with aria-hidden so nothing announces
     it. `a.alt` is what the author wrote. With neither, the fallback is
     whatever the object is already called (its name, caption or title). */
  function altAttrs(img,a,extra){
    if(a&&a.dec){
      img.alt='';
      img.setAttribute('aria-hidden','true');
      return;
    }
    var t=(a&&a.alt)||annotLabel(a)||'';
    if(extra&&t&&String(extra).trim()) t+='. '+extra;
    else if(extra&&!t) t=String(extra);
    img.alt=t;
  }
  /* ---- Shadows ----
     Four answers, cut down from PowerPoint's Shadow gallery: none, soft
     (just off the page), hard (a flat offset copy, no blur) and lifted (a
     card held up). The numbers are px on a 720px-tall page (SW_REF_H),
     scaled like a stroke, so a shadow is the same share of the page in the
     editor, a thumbnail and full screen. What casts it depends on the
     thing: a box (a figure, a table, a book, a clip, a filled text box, a
     plain rectangle or ellipse) casts a box-shadow from the item, which its
     handles never share. A drawn shape and a picture cast one from their
     own ink (drop-shadow on the SVG or the picture), so a star's shadow is a
     star. A text box with no fill shadows its words, as PowerPoint does. A
     cropped picture casts from the item, since a crop would clip a shadow
     drawn inside it. A chart, a line and a drawing cast one from their ink
     too. Which part of an object that is, olkCast says (45f). */
  var SHADOWS={soft:{x:0,y:3,b:10,a:0.45},hard:{x:4,y:4,b:0,a:0.55},
    lift:{x:0,y:9,b:20,a:0.42}};
  var SHADOWABLE={rect:1,image:1,cell:1,table:1,text:1,flip:1,video:1,
    chart:1,code:1,draw:1,arrow:1,web:1,html:1,camera:1};
  /* a picture's corrections as a CSS filter, '' for none, and under a tint,
     which is laid over them (45e pfxAll) */
  function pfxCss(a){
    return a&&a.pfx&&!pfxAll(a.pfx)?pfxCssOf(a.pfx):'';}
  function pfxCssOf(p){
    var f=[];
    if(p.b) f.push('brightness('+(1+p.b/100).toFixed(2)+')');
    if(p.c) f.push('contrast('+(1+p.c/100).toFixed(2)+')');
    if(p.s!=null&&p.s!==100) f.push('saturate('+(p.s/100).toFixed(2)+')');
    if(p.hu) f.push('hue-rotate('+p.hu+'deg)');
    if(p.g) f.push('grayscale(1)');
    return f.join(' ');
  }
  function picPaint(layer,s){
    if(!layer||!s) return;
    (s.annots||[]).forEach(function(a,i){
      if(!a||(a.k!=='image'&&a.k!=='flip'&&a.k!=='cell')) return;
      var el=layer.querySelector('div.an-item[data-idx="'+i+'"]');
      if(!el) return;
      var f=pfxCss(a),heavy=pfxHeavy(a.pfx),wide=heavy?pfxWide(a,s):0;
      [].forEach.call(el.querySelectorAll('img'),function(im){
        /* the filters a picture is drawn again for */
        var bl=(heavy||im.__pfx0)?pfxImg(im,a.pfx,wide,function(){
          if(layer.isConnected){picPaint(layer,s);shadowPaint(layer,s);
            olkReflect(layer,s);}}):'';
        im.style.filter=(f?f+' ':'')+bl;});
    });
  }
  function shadowCss(p,k,box){
    var f=function(v){return (v*k).toFixed(1)+'px';};
    var c=p.c?shadowRgba(p.c,p.a):'rgba(0,0,0,'+p.a+')';
    return box?(f(p.x)+' '+f(p.y)+' '+f(p.b)+' '+c)
      :('drop-shadow('+f(p.x)+' '+f(p.y)+' '+f(p.b/2)+' '+c+')');
  }
  function shadowPaint(layer,s){
    if(!layer||!s) return;
    var k=null;
    (s.annots||[]).forEach(function(a,i){
      /* (a line's is put on as it is drawn, drawArrow) */
      if(!a||!SHADOWABLE[a.k]||a.k==='arrow') return;
      var p=shadowOf(a); if(!p&&!olkGlow(a)&&!olkSoft(a)) return;
      var el=layer.querySelector('div.an-item[data-idx="'+i+'"]');
      if(!el) return;
      if(k===null) k=pageScale(layer);
      olkCast(el,a,p,k);
    });
  }
  /* ---- A shadow's own numbers ----
     a.shadow is a preset's name (soft, hard or lift, always valid) or the
     shadow's own numbers {ang, d, b, a, c}: the direction it falls in
     degrees (0 to the right, 90 straight down), how far and how soft in px
     of a page 720 tall (SW_REF_H, the presets' own units), its opacity from
     0 to 1 and its colour (a colour or a token; absent is black, which is
     never stored). All of this is read lazily (at paint, in the Shadow menu
     and in the export) and never by normPres, which runs while this file is
     still being evaluated. */
  var SHADOW_TOL={ang:0.5,d:0.05,b:0.05,a:0.005};
  /* the shadow to draw, {x,y,b,a,c}, or null. A preset is SHADOWS' own
     entry, so a preset's CSS is exactly what it always was. */
  function shadowOf(a){
    var s=a&&a.shadow;
    if(typeof s==='string') return SHADOWS[s]||null;
    if(!s||typeof s!=='object') return null;
    var n=shadowNums(a);
    if(!isFinite(n.ang)||!isFinite(n.d)||!isFinite(n.b)||!isFinite(n.a)
       ||n.a<=0) return null;
    var r=n.ang*Math.PI/180;
    return {x:n.d*Math.cos(r),y:n.d*Math.sin(r),b:Math.max(0,n.b),
      a:Math.min(1,n.a),c:n.c};
  }
  /* the numbers a shadow is made of, for the controls; none reads as Soft
     (none:true), and a number an object leaves out is Soft's */
  function shadowNums(a){
    var s=a&&a.shadow,p=(typeof s==='string')?SHADOWS[s]:null;
    var q=p||SHADOWS.soft;
    var r6=function(v){return Math.round(v*1e6)/1e6;};
    var base={ang:r6(((Math.atan2(q.y,q.x)*180/Math.PI)%360+360)%360),
      d:r6(Math.sqrt(q.x*q.x+q.y*q.y)),b:q.b,a:q.a};
    if(p) return {ang:base.ang,d:base.d,b:base.b,a:base.a,c:'',none:false};
    if(s&&typeof s==='object'){
      var own=function(k){return s[k]==null?base[k]:+s[k];};
      return {ang:own('ang'),d:own('d'),b:own('b'),a:own('a'),
        c:typeof s.c==='string'?s.c:'',none:false};
    }
    return {ang:base.ang,d:base.d,b:base.b,a:base.a,c:'',none:true};
  }
  /* the preset whose numbers these are, colour aside, or '' */
  function shadowMatch(n){
    if(!n) return '';
    var names=Object.keys(SHADOWS);
    for(var i=0;i<names.length;i++){
      var q=shadowNums({shadow:names[i]});
      var da=Math.abs((((n.ang-q.ang)%360)+540)%360-180);
      if(da<=SHADOW_TOL.ang&&Math.abs(n.d-q.d)<=SHADOW_TOL.d
         &&Math.abs(n.b-q.b)<=SHADOW_TOL.b&&Math.abs(n.a-q.a)<=SHADOW_TOL.a)
        return names[i];
    }
    return '';
  }
  /* the stored form: a known preset name as is; numbers clamped and
     rounded, black left out, a preset's name when the numbers are a
     preset's and there is no colour; null for anything else. A FRESH
     object, so nothing the controls carry (none) is ever stored. */
  function shadowNorm(o){
    if(typeof o==='string') return SHADOWS[o]?o:null;
    if(!o||typeof o!=='object') return null;
    var ang=+o.ang,d=+o.d,b=+o.b,al=+o.a;
    if(!isFinite(ang)||!isFinite(d)||!isFinite(b)||!isFinite(al)) return null;
    var r2=function(v,lo,hi){
      return Math.round(Math.max(lo,Math.min(hi,v))*100)/100;};
    ang=Math.round((((ang%360)+360)%360)*10)/10;
    if(ang>=360) ang=0;
    var out={ang:ang,d:r2(d,0,100),b:r2(b,0,100),a:r2(al,0,1)};
    var c=(typeof o.c==='string')?o.c.trim():'';
    if(c&&!/^(#000|#000000|black)$/i.test(c)) out.c=c;
    else {var m=shadowMatch(out); if(m) return m;}
    return out;
  }
  /* 'rgba(r,g,b,A)' for a shadow's colour (a token resolved now, at
     paint, so it follows the theme and the section); A is the colour's
     own opacity times the shadow's; black when the colour cannot be read */
  function shadowRgba(c,a){
    var p=(typeof parseColor==='function')?parseColor(tokVal(c)):null;
    if(!p) p={r:0,g:0,b:0,a:1};
    return 'rgba('+p.r+','+p.g+','+p.b+','
      +(Math.round(p.a*a*1000)/1000)+')';
  }
  /* one setting of every selected object's shadow: each keeps its own
     other numbers, and one with no shadow starts from Soft */
  function shadowSet(key,v,commit){
    fmtApply(function(a){
      if(!SHADOWABLE[a.k]) return;
      var o=shadowNums(a); o[key]=v;
      var n=shadowNorm(o);
      if(n==null) delete a.shadow; else a.shadow=n;
    },!commit);
  }
  /* The canvas mirrors a shadow that sits on the flipped element itself: an
     uncropped picture's .an-imgel/.an-imgwin and a drawn shape's SVG
     (deck.css mirrors those, filter and all). A box-shadow on the item, a
     cropped picture's item filter and a text box's words are not mirrored.
     The .pptx writer and reader turn a shadow's direction by this, so
     PowerPoint draws what the page does. */
  function shadowMirrors(a){
    if(!a) return false;
    if(a.k==='image') return !a.crop;
    if(isShp(a)) return !!(a.shape&&a.shape!=='rect'&&a.shape!=='ellipse');
    return false;
  }
  /* The other pictures. A placed picture and a flip book's page take their
     alt text as they are drawn (altAttrs, above). A figure placed from a
     notebook, a chart and a clip are drawn by code of their own, so the
     author's text is put on them here, after the layer is built. A notebook
     figure with nothing written keeps the notebook's own alt; the author's
     words, or "decorative", win. */
  function altPaint(layer,s){
    if(!layer||!s) return;
    (s.annots||[]).forEach(function(a,i){
      if(!a||!(a.alt||a.dec)) return;
      if(a.k!=='cell'&&a.k!=='chart'&&a.k!=='video') return;
      var el=layer.querySelector('div.an-item[data-idx="'+i+'"]');
      if(!el) return;
      if(a.k==='cell'){
        [].forEach.call(el.querySelectorAll('img'),function(im){
          altAttrs(im,a);});
        return;
      }
      var tgt=(a.k==='video')?(el.querySelector('video,audio')||el):el;
      if(a.dec){
        tgt.setAttribute('aria-hidden','true');
        tgt.removeAttribute('aria-label');
      } else {
        if(a.k==='chart') tgt.setAttribute('role','img');
        tgt.setAttribute('aria-label',String(a.alt));
        tgt.removeAttribute('aria-hidden');
      }
    });
  }
  /* Only animation edits and playback use this key. Content/geometry
     edits still take the normal render path, so large image payloads
     never need serialising just to advance a bullet. */
  function annotRenderKey(s,a,steps,plan){
    var st=a.anim?steps.map[a.anim.order||0]:null;
    var sp=st==null?null:plan.stop[st];
    if(sp==null) sp=st;
    var cursor=mode==='view'?revealCount:
      (typeof storyAt==='number'?storyAt:null);
    var pieces=[];
    if(st!=null&&(cursor!=null||mode==='edit')){
      var pst=pieceSteps(steps,a);   /* a piece's own step */
      for(var j=0;j<pst.length;j++){
        var p=plan.stop[pst[j]];if(p==null) p=pst[j];
        /* Editor badges number actual clicks, even in Whole slide mode. */
        if(mode==='edit') pieces.push(p);
        pieces.push(cursor==null?null:(p<cursor?1:0));
        if(a.anim&&a.anim.hl) pieces.push(p===cursor-1?1:0);
      }
    }
    var out=animOut(a);
    var exitStep=out==null?null:steps.map[out];
    return JSON.stringify([a.anim||null,a.out,a.outfx,a.focus,a.paths,
      /* its badge */
      mode==='edit'&&(a.paths||a.focus)?annotClicks(a,steps,plan):null,
      a.motion,a.mo,a.fanim,
      st,sp,cursor==null?null:(sp==null||sp<cursor),pieces,
      exitStep,plan.stop[exitStep],animGoing(s,a),animGone(s,a),
      /* (a focus is drawn over what is there, but code that runs on its
         click has another output) */
      a.k==='code'&&a.focus?[cbRunReached(s,a),cbRunNow(s,a)]:null,
      a.k==='flip'?flipAtNow(s,a):null,
      a.k==='chart'?[chartSeriesShown(s,a),chsNow(s,a)]
        :a.states?chsNow(s,a):null,
      a.k==='text'?textAt(s,a):null,
      cursor==null?null:stepShows(s,a)]);
  }
  /* The editor's click badge: every click an object has, on one amber
     badge: "1" where it arrives, "▸2" where its code runs, "◎2" a focus,
     "✕3" where it leaves. Each number is the click the space bar counts,
     which is what the animation pane numbers; the build's stop index skips
     a flip book's page turns and would disagree. Entrances, code runs,
     focuses and exits all get a number. */
  function clickBadge(el,a,steps,plan){
    /* an arrow's badge goes on its stroke, not its grab path too */
    if(el.classList.contains('an-arrow-hit')) return;
    var cs=annotClicks(a,steps,plan);
    if(!cs.length) return;
    var bd=document.createElement('span');
    bd.className='an-buildno';
    bd.textContent=cs.map(function(c){return c.mark+c.n;}).join(' ');
    bd.title=cs.map(function(c){return 'Click '+c.n+': '+c.say;})
      .join('\n');
    badgeHost(el).appendChild(bd);
    partBadges(el,a,steps,plan);
  }
  /* An arrow's stroke is SVG, where a span is never drawn, so its badges
     hang off a holder on the layer at the stroke's top-left corner. The
     holder goes with the svg layers when the slide is drawn again. */
  function badgeHost(el){
    if(!(el instanceof SVGElement)) return el;
    var svg=el.ownerSVGElement,lay=svg&&svg.parentNode;
    if(!lay) return el;
    var lr=lay.getBoundingClientRect(),br=el.getBoundingClientRect();
    if(!lr.width||!lr.height) return el;
    var h=document.createElement('span');
    h.className='an-lineno';
    h.style.left=((br.left-lr.left)/lr.width*100)+'%';
    h.style.top=((br.top-lr.top)/lr.height*100)+'%';
    lay.appendChild(h);
    return h;
  }
  /* A box arriving bullet by bullet: every bullet after the first that
     has a click of its own wears that click's number, as the box does.
     The box's own badge is the first bullet's. The badges sit on the box,
     beside the words at the bullet's height, never inside the words: what
     is inside them is saved. */
  function partBadges(el,a,steps,plan){
    if(!a.anim||typeof textBy!=='function'||!textBy(a)) return;
    var tx=el.querySelector('.an-tx'); if(!tx) return;
    var ir=el.getBoundingClientRect();
    var k=el.offsetHeight?ir.height/el.offsetHeight:0;
    if(!(k>0)) return;
    var pst=pieceSteps(steps,a),was=null;
    pst.forEach(function(st,j){
      if(st==null) return;
      var c=plan.stop[st]; c=(c==null?st:c)+1;
      if(j===0||c===was){was=c;return;}
      was=c;
      var p=tx.querySelector('[data-part="'+j+'"]'); if(!p) return;
      var b=document.createElement('span');
      b.className='an-buildno an-partno';
      b.contentEditable='false';b.setAttribute('aria-hidden','true');
      b.textContent=c;b.title='Click '+c;
      b.style.top=Math.round((p.getBoundingClientRect().top-ir.top)/k-8)+'px';
      el.appendChild(b);
    });
  }
  /* ...and the list it is drawn from, which the Configure tab reads
     too: [{n: the click, mark, say}] in the order they happen */
  function annotClicks(a,steps,plan){
    var out=[];
    function put(order,mark,say){
      var st=steps.map[order]; if(st==null) return;
      var c=plan.stop[st];
      out.push({n:(c==null?st:c)+1,mark:mark,say:say});
    }
    if(!a) return out;
    var paths=typeof animPaths==='function'?animPaths(a):[],
      by=paths.filter(function(q){return q.p.in;})[0];
    if(a.anim) put(a.anim.order||0,'',by?'comes in ('+mopName(by.p)+')'
      :'arrives ('+fxName(fxNow(a).t)+')');
    animFocuses(a).forEach(function(q){
      var f=q.f,w=f.t&&String(f.w||'').trim();
      if(f.fx==='run') put(f.at,'\u25b8','the code runs');
      else put(f.at,'\u25ce',focusName(f).toLowerCase()
        +(w?' (\u201c'+labelCut(w,24)+'\u201d)':f.c?' (cells)'
          :f.r?' (part of it)':''));});
    paths.forEach(function(q){
      if(q!==by) put(q.p.at,'\u2192',q.p.k==='code'
        ?'moves ('+mopName(q.p)+')':'moves along its path');});
    var o=animOut(a);
    if(o!=null) put(o,'\u2715','leaves ('+fxName(fxNow(a,true).t,true)+')');
    return out.sort(function(x,y){return x.n-y.n;});
  }
  /* One measure of the page per render. Every text size and stroke weight
     on a layer is a share of the layer's height (fontPx, pageScale), and
     asking for that height item by item, each time just after placing the
     previous item, makes the browser style and lay out the page again: a
     forced layout per text box or figure. A layer is position:absolute;
     inset:0, so nothing placed in it can change its height. For the
     length of one render the first measure is kept on the layer (layerH)
     and the rest read it back. A render nested inside another keeps its own
     and puts the outer one back. */
  function renderAnnots(layer,s,incremental){
    if(layer._carry) zoomSetDown(layer);      /* (a zoom under way, 00) */
    var was=layer._hPass;layer._hPass={h:0};
    layer._zoomStamp=null;   /* a render that throws leaves none */
    try{paintAnnots(layer,s,incremental);}
    finally{layer._hPass=was;if(layer._undress) stpUndress(layer);}
    /* what applyZoom asks before re-rendering */
    if(typeof zoomStampMark==='function') zoomStampMark(layer,s);
  }
  function paintAnnots(layer,s,incremental){
    /* the one funnel every slide render passes through, which makes it the
       only place identity has to be minted (see What has this object looked
       like). Idempotent, and it re-mints a duplicate, so no copy site has
       to remember to strip one. */
    ensureOids(s);
    /* which slide '@section' resolves against. A master-synth slide is not
       in pres.slides and must not overwrite the wearer's. */
    if(s&&(pres.slides||[]).indexOf(s)>=0) paintSlide=s;
    var editing=(mode==='edit');
    /* removing a focused node fires no blur in Chrome or Firefox, so
       without this every rebuild (a slide change, a notebook refresh, the
       arrival of embedded cards) would silently discard whatever was being
       typed */
    flushTextEdits();
    /* what is measured from here on is the page as it is, not zoomed in on */
    var focusHad=typeof focusOff==='function'?focusOff(layer):null;
    if(typeof stpDress==='function') stpDress(layer,s);
    var prior=incremental&&layer._paintSlide===s&&layer._paintMode===mode
      ?layer._paintItems:null;
    var kept=new Set(),nextItems={},changed=[],motionTimes=[];
    var keySteps=slideBuildSteps(s),keyPlan=flipPlan(s),paintKey='';
    if(typeof mopBegin==='function') mopBegin(layer,s,keySteps,keyPlan);
    if(!prior) layer.innerHTML='';
    else {
      /* Preserve the actual nodes: moving an iframe or animated element
         through a detached fragment would restart it as well. */
      Array.from(layer.children).forEach(function(el){
        if(el.tagName.toLowerCase()==='svg'
           ||el.classList.contains('an-endpt')
           ||el.classList.contains('an-lineno'))
          el.remove();
      });
    }
    function placeAnnot(el){
      var idx=el.getAttribute('data-idx'),old=prior&&prior[idx];
      /* its corners, its outline and a layer for its effects (45f) */
      if(idx!=='t'&&idx!=='s')
        olkDress(el,(s.annots||[])[+idx],s,pageScale(layer));
      if(!prior){
        layer.appendChild(el);
      } else if(old&&old.el.parentNode===layer){
        var a=(s.annots||[])[+idx];
        if(a&&a.motion&&old.el.getAnimations){
          old.el.getAnimations().forEach(function(an){
            if(an.animationName==='an-'+a.motion)
              motionTimes.push({el:el,name:an.animationName,time:an.currentTime});
          });
        }
        layer.replaceChild(el,old.el);
      } else {
        var after=Array.from(layer.children).find(function(n){
          var k=n.getAttribute('data-idx');
          return k!=null&&isFinite(+k)&&+k>+idx;
        });
        layer.insertBefore(el,after||null);
      }
      nextItems[idx]={el:el,key:paintKey};changed.push(el);
      /* where a motion path has taken it, before the arrows tied to it are
         drawn */
      if(idx!=='t'&&idx!=='s'&&typeof mopPlace==='function')
        mopPlace(layer,s,+idx,el,keySteps,keyPlan);
    }
    /* two svg layers: the visible strokes on top of everything
       (click-transparent) so arrows are never hidden behind frames, and the
       fat invisible hit-lines, on top with them while editing and under
       the items while presenting, where frames take the taps */
    var svg=document.createElementNS(AN_NS,'svg');
    layer.insertBefore(svg,layer.firstChild);
    var svgTop=document.createElementNS(AN_NS,'svg');
    svgTop.setAttribute('class','an-svgtop');
    var defs=document.createElementNS(AN_NS,'defs');
    svgTop.appendChild(defs);

    if(s.layout==='title'){
      ['t','s'].forEach(function(which){
        if(prior&&prior[which]){
          nextItems[which]=prior[which];kept.add(prior[which].el);return;
        }
        var p=titleProps(s,which);
        var d=document.createElement('div');
        d.className='an-item an-title'+(which==='t'?' t-main':'')
          +(selAnnot===which?' sel':'');
        d.style.left=p.x+'%';d.style.top=p.y+'%';
        /* a title slide's title and subtitle are headings for the per-type
           control's purposes */
        d.style.fontSize='calc('+fontPx(layer,p.size)
          +' * var(--talk-text,1) * var(--talk-head,1))';
        if(p.color) d.style.color=tokVal(p.color); /* default lives in CSS */
        if(p.b) d.style.fontWeight='700';
        /* ...and tell the span too. Its own CSS weight is more specific than
           anything inherited from here, so the div's 700 would never reach
           the words. Three states: untouched keeps the designed 600, on is
           700, and off is a real 400, which makes the toggle a toggle. */
        if(p.b!==undefined)
          d.style.setProperty('--ttl-w',p.b?'700':'400');
        if(p.i) d.style.fontStyle='italic';
        if(p.align) d.style.textAlign=p.align;
        if(p.font) d.style.fontFamily=fontCss(p.font);
        applyCommon(d,p,'translate(-50%,-50%)');
        d.setAttribute('data-idx',which);
        if(editing){
          d.appendChild(mkRotate());}
        var tx=document.createElement('span');tx.className='an-tx';
        if(tfxHas(p)) tfxPaint(tx,p,pageScale(layer));
        tfxDeco(d,tx,p);
        var val=which==='t'?s.title:s.sub;
        /* a reference in a title reads as what it points at (the editor
           opens it as its token: restoreSource) */
        tx.textContent=(val&&tokHas(val)?figSubst(val,null):val)
          ||(editing?(which==='t'?'Click to edit title':'subtitle'):'');
        if(editing){
          editableText(layer,tx,
            function(){return which==='t'?s.title:s.sub;},
            function(v){
              if(which==='t') s.title=v.trim();
              else s.sub=v.trim();
              renderFilm();renderControls();
            },which);
        }
        d.appendChild(tx);
        placeAnnot(d);
      });
    }

    /* Two passes. An attached endpoint is derived from where its target
       item is on the layer, and annotRectPct measures the rendered element
       for anything auto-sized (text) or aspect-fitted (a figure frame). An
       arrow drawn in the same pass as its target would measure an element
       not yet in the DOM whenever the target came later in the array, and
       fall back to its stored coordinates. Deferring every arrow to a
       second pass makes attachment order-independent. It does not change
       z-order: the visible strokes go into svgTop, which is appended
       last. */
    /* anchored items are placed from measurement before the arrows go
       down, because an attached endpoint is derived from where its
       target sits — and again after fitTexts below, which can change a
       box's height. Both calls are cheap: they touch anchored items
       only, and a deck has none unless someone asked for them. */
    var _anchorFixWanted=(s.annots||[]).some(function(a){
      return a&&a.anch;});
    /* one walk of the deck per render, not one per text box: figNumbers
       walks every slide and a poster can hold thirty captions */
    var _figMap=null;
    var _arrows=[];
    (s.annots||[]).forEach(function(a,i){
      /* Hidden is hidden. A hidden object is not on the slide: not while
         editing, not in playback, not in print or PowerPoint, and it claims
         no click (slideBuildSteps). */
      if(a.hide) return;
      /* ...and the other way round: a private object is the author's, so
         it is not rendered in playback, print or PowerPoint */
      if(a.priv&&!privShown()) return;
      /* an empty code box, outside the editor (53b cbBlankOut) */
      if(a.k==='code'&&cbBlankOut(a,editing)) return;
      /* a logbook's page shows its share of the running text */
      if(a.flow&&typeof isLogbook==='function'&&isLogbook()){
        lbRenderBody(layer,s,a,i,editing,placeAnnot);return;}
      if(a.k==='arrow'){_arrows.push(i);return;}
      paintKey=annotRenderKey(s,a,keySteps,keyPlan);
      var old=prior&&prior[i];
      if(old&&old.key===paintKey&&old.el.parentNode===layer){
        nextItems[i]=old;kept.add(old.el);
        if(typeof mopPlace==='function')
          mopPlace(layer,s,i,old.el,keySteps,keyPlan);
        return;
      }
      if(a.k==='rect'){
        var shp=a.shape||'rect';
        /* a shape with no colour of its own follows "Lines and edges" once
           that has been changed: the literal stays the default and the
           token answers when somebody picks one. The rule lives in
           defaultLine, which every renderer asks, and a newborn shape is
           colourless. */
        var col=strokeCol(a,s);
        var r=document.createElement('div');
        var svgShape=!!(SHAPE_PATHS[shp]||SHAPE_GLYPH[shp]
          ||(shp!=='rect'&&shp!=='ellipse'&&shpHas(shp))||shp==='free'
          ||(typeof lineIcon==='function'&&lineIcon(shp)));
        r.className='an-item an-rect'+(svgShape?' an-svgshape':'')
          +(selAnnot===i?' sel':'');
        var ap1=anchorPos(a,a.w,a.h);
        r.style.left=ap1.x+'%';r.style.top=ap1.y+'%';
        r.style.width=(a.w||10)+'%';r.style.height=(a.h||10)+'%';
        if(svgShape){
          r.appendChild(drawShapeSvg(shp,col,strokePx(a,layer),a,i,layer));
        } else {
          r.style.borderColor=col;
          r.style.borderWidth=strokePx(a,layer)+'px';
          var lsD=dashFor(a);
          r.style.borderStyle=lsD
            ?(lineStyle(a)==='dot'?'dotted':'dashed'):'solid';
          if(fpOf(a)) fpPut(r,fpOf(a),pageScale(layer),a.bgop);
          else r.style.background=cssFill(a,col);
          if(shp==='ellipse') r.style.borderRadius='50%';
        }
        applyCommon(r,a);
        r.setAttribute('data-idx',i);
        if(editing){r.appendChild(mkResize(null,0,a));
          r.appendChild(mkRotate());shpHandles(a,r);}
        placeAnnot(r);
      } else if(a.k==='draw'){
        var dv=document.createElement('div');
        dv.className='an-item an-rect an-svgshape an-draw'
          +(mkOf(a)?' an-mark mk-'+a.mk.f:'')+(selAnnot===i?' sel':'');
        var ap2=anchorPos(a,a.w,a.h);
        dv.style.left=ap2.x+'%';dv.style.top=ap2.y+'%';
        dv.style.width=(a.w||10)+'%';dv.style.height=(a.h||10)+'%';
        dv.appendChild(mkOf(a)?mkSvg(a,layer,s):drawFreeSvg(a,layer,s));
        applyCommon(dv,a);
        dv.setAttribute('data-idx',i);
        if(editing){dv.appendChild(mkResize(null,0,a));
          dv.appendChild(mkRotate());}
        placeAnnot(dv);
      } else if(a.k==='cell'){
        var c=document.createElement('div');
        var it=a.ref?resolveRef(a.ref):null;
        var locked=!!(a.lockver&&a.lockver.commit);
        var lkCard=locked?verCardFor(a):null;
        c.className='an-item an-cell'+(a.autoNote?' an-auto-note':'')
          +((it||locked)?'':' empty')
          +(selAnnot===i?' sel':'');
        var ap3=anchorPos(a,a.w,a.h);
        c.style.left=ap3.x+'%';c.style.top=ap3.y+'%';
        c.style.width=(a.w||34)+'%';c.style.height=(a.h||30)+'%';
        applyCommon(c,a);
        c.setAttribute('data-idx',i);
        /* text inside a cell is page-relative like everything else: the
           body renders at its natural size and is zoomed by a.ts x
           pageScale, so zooming the page cannot change a markdown table's
           size relative to the poster */
        var kz=pageScale(layer)||1;
        if(locked&&lkCard){
          /* pinned to a git commit: render that version's card — refresh
             never touches it, the notebook needn't even be open */
          c.title=(lkCard.title||'')+' @ '+a.lockver.commit;
          var vb=frameFromVerCard(lkCard,a.part);
          if(vb){
            vb.style.zoom=(a.ts||1)*kz;
            applyCrop(vb,a);
            if(a.crop) c.classList.add('an-cropped');
            c.appendChild(vb);
            if(!a.crop&&vb.querySelector(
                '.figframe,.figpager,.plotframe')){
              c.classList.add('an-figonly');
              fitFigFrame(layer,a,c);
            }
          }
          lockChip(c,a,true);
          applyCellColor(c,a);
        } else if(locked&&lkCard===undefined){
          var w8=document.createElement('div');w8.className='an-verwait';
          w8.innerHTML=bic('lock')+' '+esc(String(a.lockver.commit).slice(0,10))
            +', loading';
          c.appendChild(w8);
        } else if(locked&&!it){
          var w9=document.createElement('div');w9.className='an-verwait';
          w9.innerHTML=bic('lock')+' '+esc(String(a.lockver.commit).slice(0,10))
            +', not available';
          c.appendChild(w9);
          lockChip(c,a,false);
        } else if(it){
          if(locked) lockChip(c,a,false);  /* lock set, live fallback */
          c.title=it.nb+': '+it.title;
          var pt0=partOf(a),facs0=facetList(it.ns);
          /* a figure frame carries no title header, even selected — a
             placed plot is just the plot (its name lives in the tooltip
             and the ribbon's Locate in notebook) */
          if(pt0!=='figure'){
            var ch=document.createElement('div');
            ch.className='an-cellhead';
            var chT=document.createElement('span');
            chT.className='an-cellhead-t';
            chT.textContent=it.title;
            ch.appendChild(chT);
            if(facs0.length>1||pt0==='code'){
              var pl=document.createElement('span');
              pl.className='an-cellpart';pl.textContent=pt0;
              ch.appendChild(pl);
            }
            if(multiNb()) ch.appendChild(nbChip('spane-nb',it.nb));
            ch.style.zoom=kz;
            c.appendChild(ch);
          }
          var fro=frozenFrames.get(a);
          var b=fro?framePartFromSnap(fro,a.part):framePart(it.ns,a.part);
          if(fro&&!b) b=framePart(it.ns,a.part);
          if(b){
            b.style.zoom=(a.ts||1)*kz;
            applyCrop(b,a);
            if(a.crop) c.classList.add('an-cropped');
            c.appendChild(b);
          }
          /* said in Object info, never on the frame */
          if(fro) c.classList.add('an-frozen');
          if(pt0==='figure'&&!a.crop){
            c.classList.add('an-figonly');
            fitFigFrame(layer,a,c);
          }
          applyCellColor(c,a);
          /* never of a figure another tab of its notebook answers (cardEl,
             through nbTabOf): a key from another day ("sea_ice-2") read
             through the tab sea_ice would show "its notebook is not open"
             while Update compared it there */
          /* the notebook isn't open: the frame shows the copy saved inside
             the deck. This is said in Object info, never on the frame. */
          if(it.emb&&editing&&!cardEl(a.ref)) c.classList.add('an-embedded');
          /* No on-frame Replace / part-picker / caption: those controls now
             live in the top ribbon's Object group (cleaner), and a placed
             figure is just the figure — so the selection outline hugs the
             content instead of a caption-padded box. */
        } else if(editing){
          var pb=document.createElement('button');
          pb.className='an-cellpick';
          /* sized off the page like every other piece of text on it. At a
             fixed 11px it would be the only thing that did not shrink when
             zooming out, and an empty frame's placeholder would swell to
             fill the poster. */
          /* ...but never below a readable floor */
          pb.style.fontSize='max(10px,'+fontPx(layer,1.15)+')';
          pb.textContent=a.ref?('missing: '+a.ref)
            :((a.want&&SLOT_WANT_SAY[a.want])||'Click to fill');
          pb.addEventListener('mousedown',function(e){
            if(tool==='select') e.stopPropagation();});
          pb.addEventListener('click',function(e){
            if(tool!=='select') return;
            e.stopPropagation();
            /* a frame that has lost its card wants that card back, so it
               goes straight to the picker; an empty one has not decided yet
               and is asked */
            if(a.ref){startPick(i);return;}
            /* a slot for a table or a chart makes one there */
            if(a.want==='table'||a.want==='chart'){slotMake(i);return;}
            /* selected too, so Ctrl+V puts a picture in it (aimAtFrame) */
            if(selAnnot!==i) selectAnnot(layer,i);
            openObjSrc(pb,i);});
          c.appendChild(pb);
        }
        if(editing){
          if(cropMode&&selAnnot===i) mkCropHandles(c,layer,s,i);
          else {c.appendChild(mkResize(null,0,a));
            c.appendChild(mkRotate());}
        }
        placeAnnot(c);
      } else if(a.k==='text'){
        if(!_figMap&&String(a.text||a.html||'').indexOf('{fig')>=0)
          _figMap=figNumbers();
        var d2=document.createElement('div');
        d2.className='an-item an-text'+(a.bg===0?' nobg':'')
          +(selAnnot===i?' sel':'')
          /* a heading wears the deck's Heading text colour (the CSS reads
             --tk-heading off the class), so Theme colours' Heading text
             governs text boxes as well as .an-title */
          +((a.style&&typeof isHeadingStyle==='function'
             &&isHeadingStyle(a.style))?' an-head':'');
        var ap4=anchorPos(a,a.w,a.h);
        d2.style.left=ap4.x+'%';d2.style.top=ap4.y+'%';
        /* Where the words sit, in a box that keeps a height (the fit line,
           a.fh): the middle or the foot of it. Only then, since a box that
           grows with its words has no spare room to sit anywhere in. The
           height is drawn either way, or a box dragged taller with its words
           at the top would stay the height of its words. */
        if(a.fh){
          /* the whole box is the fit line. core.css makes every box
             border-box, so min-height already counts the .35em padding and
             the 1px border. Taking them off again would draw the box 0.7em
             + 2px short of its height, shorter than the .pptx writes it, and
             off-centre for an arrow attached to it, which measures the
             stored box. */
          d2.style.minHeight=a.fh+'%';
          if(a.va==='m'||a.va==='b') d2.classList.add('an-va-'+a.va);
        }
        /* the fit multiplier rides on the element as a variable, so
           shrink-to-fit never rewrites a.size */
        /* --talk-text is 1 everywhere but a live talk. It rides in the same
           calc as the fit multiplier because both scale what a.size asked
           for and neither writes the model. */
        d2.style.fontSize='calc('+fontPx(layer,a.size)
          +' * var(--an-fit,1) * var(--talk-text,1) * var('
          +talkVarFor(a)+',1))';
        /* only an explicit colour goes inline: the default comes from CSS
           so .page-light can flip it. A baked '#ffffff' default would make
           every template text white on white on a light poster. */
        if(a.color) d2.style.color=tokVal(a.color);
        if(a.b) d2.style.fontWeight='700';
        if(a.i) d2.style.fontStyle='italic';
        if(a.align) d2.style.textAlign=a.align;
      /* Markers travel with the words. `list-style-position` defaults to
         `outside`, which pins every bullet to the fixed 1.15em gutter, so a
         centred or right-aligned list would have its words in the middle
         and its bullets stranded at the left margin. Only for the
         alignments where that is wrong: a left-aligned list wants the
         hanging indent it already has. */
      if(a.align==='center'||a.align==='right')
        d2.style.listStylePosition='inside';
        if(a.font) d2.style.fontFamily=fontCss(a.font);
        /* a.lh is a multiple of the type size, as every word processor
           states it, so it survives every zoom and page size. a.pspace is
           the gap between paragraphs in the same units. */
        if(a.lh) d2.style.lineHeight=a.lh;
        if(a.pspace) d2.style.setProperty('--an-pspace',a.pspace+'em');
        /* a gap that was set, zero included, is the gap: a list's own .18em
           between items gives way to it */
        if(a.pspace!=null&&isFinite(a.pspace)){
          d2.style.setProperty('--an-pspace',(+a.pspace)+'em');
          d2.classList.add('an-pgap');
        }
        if(a.mind&&typeof a.mind==='object'){
          var iH=(layerH(layer)||600)/100;
          d2.style.setProperty('--an-lsp','inside');
          Object.keys(a.mind).forEach(function(k){
            if(/^[0-8]$/.test(k)&&isFinite(+a.mind[k]))
              d2.style.setProperty('--an-i'+k,(+a.mind[k]*iH).toFixed(2)+'px');
          });
        }
        /* each level's margin: a list's (--an-m) and a plain
           paragraph's (--an-t), which a .pptx can set apart */
        [['mar','--an-m'],['tmar','--an-t']].forEach(function(f){
          var o=a[f[0]];
          if(!o||typeof o!=='object') return;
          var mH=(layerH(layer)||600)/100;
          Object.keys(o).forEach(function(k){
            if(/^[0-8]$/.test(k)&&+o[k]>=0)
              d2.style.setProperty(f[1]+k,(+o[k]*mH).toFixed(2)+'px');
          });
        });
        /* ...and the space after each paragraph, added to the next one's
           space before rather than merged with it, as PowerPoint adds them
           (deck.css: a padding, which does not collapse as margins do) */
        if(a.paft) d2.style.setProperty('--an-paft',a.paft+'em');
        /* indentation, in em of the box's own type size, so it means the
           same on a 16:9 slide and on an A0 poster, as a.lh and a.pspace
           do */
        if(a.ind) d2.style.setProperty('--an-ind',a.ind+'em');
        else d2.style.removeProperty('--an-ind');
        if(a.bg!==0&&a.bgc){
          d2.style.setProperty('--an-box-bg',tokVal(a.bgc));
          if(a.bgop==null) d2.style.setProperty('--an-bg-op','100%');
          d2.style.borderColor='transparent';
        }
        if(a.bgop!=null)
          d2.style.setProperty('--an-bg-op',(a.bgop*100)+'%');
        /* a picture or a pattern behind the words */
        if(!isShapeText(a)&&fpOf(a)){
          fpPut(d2,fpOf(a),pageScale(layer),a.bgop);
          d2.style.borderColor='transparent';
        } else if(olkGrad(a)){   /* ...or a gradient */
          d2.style.background=cssFill(a,defaultLine(a,s));
          d2.style.borderColor='transparent';
        }
        /* an explicit edge colour wins over both the default and the
           transparent edge a background sets */
        if(a.bdc) d2.style.borderColor=
          (a.bdc==='none')?'transparent':tokVal(a.bdc);
        /* A border you chose shows, on a box with no fill as well
           (.an-text.nobg has none), such as a caption's from Box style. Its
           weight is a.bw pixels on a page 720 tall, as a code box's. */
        if(a.bdc&&a.bdc!=='none'){
          d2.style.borderStyle=olkBorder(a.bds);
          d2.style.borderWidth=(a.bw>0
            ?Math.max(0.5,a.bw*pageScale(layer)):1)+'px';
        }
        /* Words with nothing round them line up. The inset was in em, so
           bigger type sat further in and two boxes with their left edges
           level did not look it. With no fill and no border the words are
           the only visible edge, so they get one inset at every size, as
           PowerPoint's boxes do. The far side gets the same inset: an
           honest box beats preserving unused room to keep its old total
           padding. A box with a visible edge keeps the inset that suits its
           type (deck.css). */
        if(a.bg===0&&(!a.bdc||a.bdc==='none')){
          var inK=(layerH(layer)||600)*(pageOf().poster?0.5:1)/100;
          d2.classList.add('an-inset');
          d2.style.setProperty('--in-x',inK.toFixed(2)+'px');
          d2.style.setProperty('--in-y',(inK*0.6).toFixed(2)+'px');
          if(a.align==='center'||a.align==='right')
            d2.classList.add('an-al-'+a.align.charAt(0));
        }
        /* A box's own insets (a.ins: left, top, right, bottom in percent of
           the page height, as a .pptx states them), so the words sit and
           break where PowerPoint put them, at every size. With no edge
           chosen the box draws none, as PowerPoint's boxes do. */
        if(Array.isArray(a.ins)&&a.ins.length===4){
          var inH=(layerH(layer)||600)/100;
          d2.style.padding=[a.ins[1],a.ins[2],a.ins[3],a.ins[0]]
            .map(function(v){return ((+v||0)*inH).toFixed(2)+'px';})
            .join(' ');
          if(!a.bdc||a.bdc==='none') d2.style.borderWidth='0';
        }
        /* ...whether its words wrap at all (PowerPoint's "Wrap text in
           shape" off), and its tab stops, in the same currency */
        if(a.nowrap) d2.classList.add('an-nowrap');
        if(a.tab>0) d2.style.tabSize=((layerH(layer)||600)*a.tab/100)
          .toFixed(2)+'px';
        if(a.w){d2.style.width=a.w+'%';d2.style.maxWidth='none';}
        /* on a board a box can sit past the frame's right edge, where a box
           that grows with its words would have no room left and set them one
           word a line. It takes its words' width, up to the usual limit. */
        else if(typeof isStarboard==='function'&&isStarboard())
          d2.style.width='max-content';
        applyCommon(d2,a);
        d2.setAttribute('data-idx',i);
        
        /* a shape with words in it */
        if(isShapeText(a)) shpTextPaint(layer,s,a,i,d2);
        /* Every text box has its height to drag. Without this a box had
           width handles only, unless the Fit menu had given it a height. */
        if(editing){d2.appendChild(mkResize({c:'Drag to resize'}));
          d2.appendChild(mkRotate());
          if(isShapeText(a)) shpHandles(a,d2);}
        /* {fig} resolves at render, never in the stored words. Not while the
           box is being edited: what you type is what is stored, and a caret
           inside a substituted number would be a caret in text that does
           not exist. */
        /* Which page. A box with one page is a.text/a.html and nothing below
           this line changes; a book turns to the page its walk says. -1
           means this book has nothing to say about the figure showing now:
           it renders its first page and the pass at the end of renderAnnots
           takes it off the slide. */
        var _pn=textAt(s,a),_pi=(_pn<0?0:_pn),_pg=textPage(a,_pi);
        /* A references box draws the bibliography rather than storing it, so
           it is right the moment a citation is added, removed or moved and
           there is nothing to regenerate. */
        var showTx=(editing&&document.activeElement
                    &&d2.contains(document.activeElement)&&!a.bib)
          ?(_pg.t||'')
          :(a.bib?bibBoxText(a,editing):figSubst(_pg.t,a,_figMap));
        /* with nothing cited yet the box says what it is for, in the editor
           only (the same an-ph rule as a placeholder: never in the show,
           never printed) */
        var _bibHint=!!(a.bib&&!showTx&&mode==='edit');
        if(_bibHint) showTx=a.bibCont
          ?'The references run on here once the box before is full'
          :'The sources you cite are listed here';
        var showHtml=(a.bib||!_pg.h)?null:figSubst(_pg.h,a,_figMap,true);
        /* a placeholder is metadata about the shape of the slide, not words.
           Its box stays visible while editing; only a prompt a template
           wrote (ph 2, 00 phOf) is drawn there, faint. A slot's bare name
           is not, and nothing of either is drawn outside the editor. */
        var _isPh=!!a.ph||_bibHint;
        var _phSay=a.ph===2&&mode==='edit'&&!printAll;
        if(_phSay){showTx=String(a.text||'');showHtml=null;}
        else if(a.ph||(_isPh&&mode!=='edit')){showTx='';showHtml=null;}
        /* The box as its paragraphs (see The paragraph): one <p> each with
           its level and marker, the same in the editor and in the show.
           Using a block means the browser makes a paragraph per Enter;
           inside a <span> Enter would be a bare "\n", and a list typed out
           of would lose its next item the first time the box was drawn
           again. A Markdown box renders from its source instead. */
        var tx2=document.createElement(a.md?'span':'div');
        /* A Markdown box renders from its source, every time. `a.text` is
           the markdown typed and the only copy stored; the markup is derived
           here and dies with the layer, so it cannot go stale against the
           words (which `a.html` has to guard against). It uses the same
           notesHtml as the notes pane, the notes overlay and the presenter
           view, so there is one markdown in this editor, a small subset that
           escapes every character before it marks anything up. It is
           checked ahead of a.html on purpose: a stale rich copy left from
           an earlier state of the box must not outrank the source. */
        tx2.className='an-tx'+(a.md?' an-md':'');
        if(a.align==='center'||a.align==='right') tx2.__lsIn=true;
        if(a.txop!=null) tx2.style.opacity=a.txop;
        /* spacing, outline, shadow and glow, before its words are drawn
           (parasDraw paints the words' own over the box's) */
        tfxPaint(tx2,a,pageScale(layer));
        tfxDeco(d2,tx2,a);
        if(a.md) tx2.innerHTML=notesHtml(showTx);
        /* a placeholder outside the editor is nothing at all, not even the
           empty bullet an older box-wide list would draw */
        else if(!(_isPh&&mode!=='edit'))
          parasDraw(tx2,(a.bib||_bibHint)?parasFrom(null,showTx,
              (a.bib&&!_bibHint&&typeof bibBoxHtml==='function')?bibBoxHtml(a,editing):'')
            :parasFrom(a,showTx,showHtml||''));
        /* Text in columns. The words' own element is the multi-column box,
           so its paragraphs (each with its own marker gutter) and a Markdown
           box all flow the same way, and balancing makes a growing box as
           tall as its longest column. Words in a shape take none. */
        var shaped=twpOn(a);
        if(a.ncol>1&&!shaped){
          tx2.style.columnCount=String(Math.min(3,a.ncol));
          tx2.style.columnGap=((a.cgap!=null)?+a.cgap:COL_GAP_DEF)+'em';
          tx2.classList.add('an-cols');
        }
        if(editing){
          /* The page, through the same two closures. editableText is handed
             accessors and never knew where the words lived, so pointing them
             at a page is the whole change; the caret, the debounced commit,
             __jvFlush, the blur flush, Tab-to-indent, paste-as-code and the
             maths and markdown re-render gates keep working untouched. */
          if(_isPh) tx2.classList.add('an-ph');
          /* a references box is drawn from the deck's citations and has no
             words of its own to edit; otherwise the editor would open blank
             on a double-click and the list would vanish */
          if(a.bib){
            tx2.title='Every reference this file can cite';
            /* where it stops, and the slide the rest runs on to */
            if(!_bibHint) bibFitSoon(d2,tx2,a);
          } else
          editableText(layer,tx2,
            /* the editor opens empty on a placeholder, so the first keystroke
               is the first word rather than something to select and delete
               first */
            function(){return a.ph?'':textPage(a,_pi).t;},
            /* rich both ways. Saving a list as plain lines only would throw
               away bold inside a bullet, or a sub-level, as soon as the box
               lost focus. */
            function(v,r,ps){
              /* the first real character makes the words yours. Leaving
                 without typing keeps the empty placeholder; otherwise the
                 empty-box rule below would delete every slot in a template
                 as soon as it was clicked through. */
              if(a.ph){
                /* Left without typing: keep the slot, but never put its
                   old hint words back into the live editing element. */
                if(!String(v||'').trim()){
                  /* ...but only once you have left. A commit while the caret
                     is still in the box (the one an auto bullet makes, or the
                     pause after typing) would draw the sample words into the
                     editor under the caret, and the next keystroke would
                     make them real. */
                  var fe=document.activeElement;
                  if(fe&&(fe===tx2||tx2.contains(fe))) return;
                  tx2.innerHTML='';
                  return;
                }
                delete a.ph;
                /* committing writes into the element in place and never
                   re-renders the layer (see the blur comment above), so
                   the faint class has to come off here or the words you
                   just typed stay ghosted until the next full render */
                tx2.classList.remove('an-ph');
              }
              /* the editor's paragraphs are the box: every level and marker
                 on them, an older box-wide list included (parasStore takes it
                 off the box) */
              if(r) parasStore(a,_pi,ps||parasParse(r.html,null));
              else textPageSet(a,_pi,v,'');},
            /* a markdown box is not rich: what you edit is the source, so
               plaintext-only is the right editor (Enter must give a newline,
               not a <div>) and `a.html` must stay empty, or a copy of the
               rendered markup would be saved beside the words and outlive
               them.
               The seventh argument lets a typeset box get its own formatting
               back rather than only its plain string: with no a.html there
               is nothing to restore but the LaTeX, and with one the box
               keeps its bold and colours too. */
            i,!a.md,function(){return textPage(a,_pi).h;},
            /* ...and a box of paragraphs is drawn again from them */
            function(){return parasOf(a,_pi);});
        }
        d2.appendChild(tx2);
        /* a labelled equation wears its number, "(2)" at the right, outside
           what MathJax sets. It is drawn, never stored. */
        var _eqn=((a.lbl||a.eqn)&&typeof refEqNo==='function')?refEqNo(a):'';
        if(_eqn){
          var eqno=document.createElement('span');
          eqno.className='an-eqno'+(pres.eqno&&pres.eqno.s==='l'?' is-l':'');
          eqno.textContent=_eqn;
          eqno.setAttribute('aria-hidden','true');
          d2.appendChild(eqno);
          d2.classList.add('an-numbered');
        } else if(typeof refEqNos==='function'&&refIsEq(a)&&!a.md){
          /* a box of words: each display formula's own */
          var _eqp=refEqNos(a,_pi);
          if(_eqp) refEqDress(tx2,_eqp);
        }
        /* Cut it into pieces (17-text-builds.js), after the content is in
           and before the item joins the layer, so the split sees exactly the
           markup the reader will.
           Not while the caret is in this box: the wrappers come off at focus
           and go back on at blur, so a re-render mid-typing must not put
           them back under the caret.
           Not on words in a shape either: they are drawn as SVG and their
           .an-tx is hidden, so there is nothing on screen for a piece to
           be. They build as one box. */
        if(typeof textBy==='function'&&textBy(a)&&!shaped
           &&!(editing&&document.activeElement
               &&d2.contains(document.activeElement)))
          splitParts(tx2,textBy(a));
        /* ---- Turning the pages ----
           The same bar as a figure book's, with pips instead of a counter.
           Dots under words read as "there is more here", and cost no width
           on a box the words have already claimed.
           A book walking with a flip book draws nothing: the figure's
           arrows are the only cursor, which keeps the frame out of a second
           piece of state. On an exported page there is nowhere to go (each
           page is one page), so the arrows are left off and the pips stay as
           the printed index of where you are. */
        var _pgs=textPages(a);
        if(_pgs.length>1&&!(a.fb&&flipById(s,a.fb))){
          var pbar=document.createElement('div');
          pbar.className='an-flipbar an-pgbar';
          pbar.style.justifyContent=(a.align==='center')?'center'
            :(a.align==='right')?'flex-end':'flex-start';
          var pgNav=function(dz,tip){
            if(flipForce!=null) return;
            var nb=document.createElement('button');
            nb.className='an-flipnav';nb.type='button';
            nb.textContent=dz<0?'‹':'›';nb.title=tip;
            nb.disabled=dz<0?(_pi<=0):(_pi>=_pgs.length-1);
            nb.addEventListener('click',function(ev){
              ev.stopPropagation();ev.preventDefault();textStep(i,dz);});
            /* the layer's own mousedown starts a MOVE on whatever is
               under the pointer; without this, dragging off an arrow
               drags the whole text box across the slide */
            nb.addEventListener('mousedown',function(ev){
              ev.stopPropagation();});
            pbar.appendChild(nb);
          };
          pgNav(-1,'Back');
          var pips=document.createElement('span');
          pips.className='an-pgpips';
          _pgs.forEach(function(_pv,pj){
            var dot=document.createElement('button');
            dot.className='an-pgpip'+(pj===_pi?' on':'');
            dot.type='button';
            dot.title=(pj+1)+' of '+_pgs.length;
            dot.setAttribute('aria-label',dot.title);
            if(pj===_pi) dot.setAttribute('aria-current','true');
            if(flipForce!=null) dot.disabled=true;
            dot.addEventListener('click',function(ev){
              ev.stopPropagation();ev.preventDefault();textGo(i,pj);});
            dot.addEventListener('mousedown',function(ev){
              ev.stopPropagation();});
            pips.appendChild(dot);
          });
          pbar.appendChild(pips);
          pgNav(1,'Forward');
          d2.appendChild(pbar);
        }
        placeAnnot(d2);
        /* Words in a shape (20c): SVG over the flat words, which are what
           is edited, so only when the box is not being typed into. Drawn
           once the box is in the page, because it is made from where the
           flat letters are. */
        if(shaped&&!d2.contains(document.activeElement))
          twpDraw(d2,tx2,a,pageScale(layer));
        else if(a.tgr) tfxFit(tx2);
      } else if(a.k==='table'){
        drawTable(layer,s,a,i,editing,placeAnnot);
      } else if(a.k==='chart'){
        drawChart(layer,s,a,i,placeAnnot);
      } else if(a.k==='image'){
        var im=document.createElement('div');
        im.className='an-item an-image'+(selAnnot===i?' sel':'');
        var ap5=anchorPos(a,a.w,a.h);
        im.style.left=ap5.x+'%';im.style.top=ap5.y+'%';
        im.style.width=(a.w||30)+'%';im.style.height=(a.h||24)+'%';
        applyCommon(im,a);
        im.setAttribute('data-idx',i);
        var img=document.createElement('img');
        img.className='an-imgel';img.src=picSrc(a,s);
        img.draggable=false;
        altAttrs(img,a);
        if(a.crop) im.classList.add('an-cropped');
        /* while trimming, the picture lies in its box as it did before
           (cropBegin) */
        if(cropMode&&cropOn&&cropOn.a===a&&cropOn.fit)
          img.style.objectFit=cropOn.fit;
        /* resized freely, it takes its box's shape (25 startResize) */
        if(a.stretch) im.classList.add('an-stretch');
        /* A window onto the picture. a.win names a region of the picture, in
           percent of the picture, and the box shows that, filled: the
           picture is scaled so the window fills the box. A zoom callout is an
           ordinary picture wearing a window, and so is every picture whose
           trim is finished.
           The window clips in a wrapper of its own, and a shape crop is cut
           there too: on the <img> it would be measured on the whole picture,
           and on the item it would cut off the handles. */
        if(a.win&&a.win.w>0&&a.win.h>0){
          im.classList.add('an-win');
          img.style.width=(10000/a.win.w).toFixed(2)+'%';
          img.style.height=(10000/a.win.h).toFixed(2)+'%';
          img.style.left=(-(a.win.x||0)*100/a.win.w).toFixed(2)+'%';
          img.style.top=(-(a.win.y||0)*100/a.win.h).toFixed(2)+'%';
          var iw=document.createElement('div');iw.className='an-imgwin';
          applyCrop(iw,a);
          iw.appendChild(img);im.appendChild(iw);
        } else {applyCrop(img,a);im.appendChild(img);}
        /* a drawn crop has no edges to drag: the outline is the crop, and
           four inset handles over it would claim to move something they
           cannot */
        if(editing){if(cropMode&&selAnnot===i&&!(a.crop&&a.crop.path))
            mkCropHandles(im,layer,s,i);
          else {im.appendChild(mkResize({
      c:'Drag to resize (Shift to stretch)',
      s:a.lockar?'Drag to resize (Shift to stretch)'
        :'Drag to resize (Shift to keep the shape)'}));
            im.appendChild(mkRotate());}}
        placeAnnot(im);
      } else if(a.k==='video'){
        /* a clip. The element plays from a blob: URL minted from the deck's
           own store; inside a print root (a standalone export) the bytes go
           inline so the file plays anywhere. */
        var mv=document.createElement('div');
        mv.className='an-item an-video'+(a.audio?' an-audio':'')
          +(selAnnot===i?' sel':'');
        var apv=anchorPos(a,a.w,a.h);
        mv.style.left=apv.x+'%';mv.style.top=apv.y+'%';
        mv.style.width=(a.w||40)+'%';mv.style.height=(a.h||22)+'%';
        applyCommon(mv,a);
        mv.setAttribute('data-idx',i);
        var inlineSrc=!!(layer.closest&&layer.closest('#print-root'));
        /* a sound has no picture: its face is a speaker and its name,
           with the player under it in the show */
        if(a.audio){
          var af=document.createElement('div');
          af.className='an-audface';
          af.innerHTML=bic('sound')||'';
          var an=document.createElement('span');
          an.textContent=a.alt||a.name||'';
          af.appendChild(an);
          mv.appendChild(af);
        }
        mv.appendChild(mediaElement(a,i,editing,inlineSrc));
        /* its name is in Object info, never over the clip */
        if(editing){
          mv.appendChild(mkResize('Drag to resize'));
          mv.appendChild(mkRotate());
        }
        placeAnnot(mv);
      } else if(a.k==='code'){
        /* a box of code, its face coloured from its source on every draw
           (53b-code-box.js) */
        placeAnnot(sldAs(a,function(){
          return codeBoxEl(layer,s,a,i,editing);}));
      } else if(a.k==='html'){
        /* a box of HTML, drawn as it renders in a sealed frame
           (53d-html-box.js) */
        placeAnnot(htmlBoxEl(layer,s,a,i,editing));
      } else if(a.k==='camera'){
        /* the computer's camera, live on the slide on screen and its
           face anywhere else (53g-camera.js) */
        placeAnnot(camBoxEl(layer,s,a,i,editing));
      } else if(a.k==='web'){
        /* a live page. Sandboxed, lazy, and covered while editing so the box
           can be picked up, since an iframe eats the pointer. */
        var wb=document.createElement('div');
        wb.className='an-item an-web'+(selAnnot===i?' sel':'');
        var apw=anchorPos(a,a.w,a.h);
        wb.style.left=apw.x+'%';wb.style.top=apw.y+'%';
        wb.style.width=(a.w||60)+'%';wb.style.height=(a.h||60)+'%';
        applyCommon(wb,a);
        wb.setAttribute('data-idx',i);
        if(webUseSnap(a)){
          /* the kept picture, where a live page cannot be shown */
          var wsi=document.createElement('img');
          wsi.className='an-websnap';wsi.src=a.snap;
          wsi.alt=a.alt||('Web page: '+webHost(a.url));
          wb.appendChild(wsi);
        } else if(webUrlOk(a.url)){
          var ifr=document.createElement('iframe');
          ifr.className='an-webframe';
          ifr.setAttribute('sandbox',WEB_SANDBOX);
          ifr.setAttribute('loading','lazy');
          ifr.setAttribute('referrerpolicy','no-referrer');
          ifr.setAttribute('title',a.name||('Web page: '+webHost(a.url)));
          ifr.src=a.url;
          webFrameZoom(ifr,a);
          wb.appendChild(ifr);
        } else {
          var bad=document.createElement('div');
          bad.className='an-webempty';
          bad.textContent='No web address yet';
          wb.appendChild(bad);
        }
        if(editing){
          var cov=document.createElement('div');
          cov.className='an-webcover';
          var lab=document.createElement('span');
          lab.textContent=webHost(a.url)||'web page';
          cov.appendChild(lab);
          wb.appendChild(cov);
          wb.appendChild(mkResize('Drag to resize'));
          wb.appendChild(mkRotate());
        }
        placeAnnot(wb);
      } else if(a.k==='flip'){
        /* the box no bigger than its pictures (45-images.js flipHug) */
        if(editing&&flipHug(s,a)) setTimeout(function(){markDirty(true);},0);
        var fr=flipFrames(a),at=flipAtNow(s,a),fdef=fr[at]||null;
        var fpic=flipFigPic(fdef);
        var fl=document.createElement('div');
        fl.className='an-item an-flip'+(selAnnot===i?' sel':'')
          +(fr.length?'':' empty')+(a.stretch?' an-stretch':'');
        var ap6=anchorPos(a,a.w,a.h);
        /* The arrows hang under the box, so the box is the picture's own
           outline and they never cover the figure; a book at the foot of
           the page has no room below, so they sit above it instead */
        var flipBarUp=!isStarboard()&&ap6.y+(a.h||32)>92;
        fl.style.left=ap6.x+'%';fl.style.top=ap6.y+'%';
        fl.style.width=(a.w||40)+'%';fl.style.height=(a.h||32)+'%';
        applyCommon(fl,a);
        fl.setAttribute('data-idx',i);
        /* the frame is letterboxed into a box that never changes size.
           Frames differ in shape — a wide plot, then the same plot with a
           legend — and a box that hugged each one would move every caption
           tied to it on every click, which is precisely the jitter people
           duplicate slides to avoid. */
        var fst=document.createElement('div');
        fst.className='an-flipstage';
        /* The page turn, as an effect. Turning a page costs a click in the
           show but would look like a cut, so the class is added to give it an
           animation. It is added only when the frame changed since the last
           render, so an edit elsewhere on the slide does not replay it. */
        var fkey=a.fid||(cur+':'+i);
        if(flipSeen[fkey]!==at){
          /* not on the first sight of a book: opening a slide is not
             a page turn */
          if(flipSeen[fkey]!=null) flipTurn[fkey]=Date.now();
          flipSeen[fkey]=at;
        }
        if(a.fanim&&motionOK()&&flipTurn[fkey]
          &&(Date.now()-flipTurn[fkey])<FTURN_MS)
          fst.className+=' fturn fturn-'+a.fanim;
        if(!fr.length){
          var fph=document.createElement('div');
          fph.className='an-flipempty';
          fph.textContent=editing
            ?'Empty flip book: add pages from the Object tab'
            :'';
          fst.appendChild(fph);
        } else if(fdef&&(fdef.src||fpic)){
          /* a page kept in its project's folder, from the project */
          if(typeof projRefFix==='function') projRefFix(fdef);
          var fim=document.createElement('img');
          fim.className='an-flipimg';fim.src=fdef.src||fpic;
          fim.draggable=false;
          /* a flip book's frames are one figure shown many ways, so the
             book's alt text describes each of them; a named frame adds
             which one is showing */
          altAttrs(fim,a,fdef&&fdef.label);
          fst.appendChild(fim);
        } else if(fdef&&fdef.ref){
          var fnode=framePart(fdef.ref,fdef.part);
          if(fnode){
            /* the same currency a placed cell uses: natural size, zoomed
               by a.ts x pageScale, so the page's zoom cannot change how
               big the figure is relative to the slide */
            fnode.style.zoom=(a.ts||1)*(pageScale(layer)||1);
            fst.appendChild(fnode);
          } else {
            var fmiss=document.createElement('div');
            fmiss.className='an-flipempty';
            fmiss.textContent=editing
              ?'Notebook not open, and no saved copy of this frame'
              :'';
            fst.appendChild(fmiss);
          }
        } else if(fdef&&fdef.own&&editing){
          /* the page's picture is an object of its own on the slide, tied to
             this page; the leaf in the book is blank */
          var fown=document.createElement('div');
          fown.className='an-flipempty an-flipown';
          /* blank: nothing is written over the slide */
          fown.setAttribute('aria-label','This page is its own object on '
            +'the slide');
          fst.appendChild(fown);
        }
        fl.appendChild(fst);
        if(fr.length>1&&a.fside&&flipForce==null){
          /* No buttons: the left half of the picture goes back a page and
             the right half forward. The click stops here, so a page turn
             is not also the show's click to advance. In the editor the
             book is selected and dragged by a press, so only a click on a
             book already selected, without a drag, turns the page. An
             exported page is one frame and takes the counter below. */
          fl.classList.add('an-flipside');
          var fsd=null;
          var fsHalf=function(ev){
            var rc=fl.getBoundingClientRect();
            return ev.clientX<rc.left+rc.width/2?-1:1;
          };
          var fsCan=function(d){
            return d<0?at>0:at<fr.length-1;
          };
          fl.addEventListener('mousemove',function(ev){
            if(editing&&selAnnot!==i){fl.style.cursor='';return;}
            var d=fsHalf(ev);
            fl.style.cursor=fsCan(d)?(d<0?'w-resize':'e-resize'):'default';
          });
          fl.addEventListener('mousedown',function(ev){
            fsd={x:ev.clientX,y:ev.clientY,sel:selAnnot===i};
          });
          fl.addEventListener('click',function(ev){
            if(editing&&!(fsd&&fsd.sel&&Math.abs(ev.clientX-fsd.x)<4
              &&Math.abs(ev.clientY-fsd.y)<4)) return;
            var d=fsHalf(ev);
            ev.stopPropagation();ev.preventDefault();
            if(fsCan(d)) flipStep(i,d);
          });
        } else if(fr.length>1&&a.fbtn){
          /* One button per figure. The arrows are a walk; these are a menu,
             so with nine figures reaching figure 7 in front of an audience is
             not six clicks. They are real <button>s, like the arrows: the
             click-to-advance handler already skips button,a,input,select, so
             jumping to a figure cannot also advance the slide. A named frame
             names its button, so the row reads like the frames pane. */
          var fbtns=document.createElement('div');
          fbtns.className='an-flipbar an-flipbtns';
          fr.forEach(function(fd,fi){
            var jb=document.createElement('button');
            jb.className='an-flipbtn'+(fi===at?' on':'');
            jb.type='button';
            jb.textContent=(fd&&fd.label)?fd.label:String(fi+1);
            jb.title='Go to '+frameLabel(fd,fi);
            if(fi===at) jb.setAttribute('aria-current','true');
            /* an exported page is one frame, so there is nowhere to go:
               the row stays as the printed index of where you are, which
               is what tells a reader on paper this is step 2 of 3 */
            if(flipForce!=null) jb.disabled=true;
            jb.addEventListener('click',function(ev){
              ev.stopPropagation();ev.preventDefault();flipGo(i,fi);});
            /* the layer's own mousedown starts a MOVE on whatever is
               under the pointer; without this, dragging off a button
               drags the whole flip book across the slide */
            jb.addEventListener('mousedown',function(ev){
              ev.stopPropagation();});
            fbtns.appendChild(jb);
          });
          fl.appendChild(fbtns);
          if(flipBarUp) fbtns.classList.add('an-flipbar-up');
        } else if(fr.length>1){
          var fbar=document.createElement('div');
          fbar.className='an-flipbar';
          /* real <button>s, which makes them safe in playback: the
             click-to-advance handler already skips button,a,input,select, so
             stepping a frame cannot also advance the slide.
             On an exported page there is nothing to click (each page is one
             frame), so the arrows are left off and only the counter goes on,
             which tells a reader on paper that they are looking at step 2 of
             3. */
          function flipNav(d,tip){
            if(flipForce!=null) return;
            var nb=document.createElement('button');
            nb.className='an-flipnav';nb.type='button';
            nb.textContent=d<0?'‹':'›';nb.title=tip;
            nb.disabled=d<0?(at<=0):(at>=fr.length-1);
            nb.addEventListener('click',function(ev){
              ev.stopPropagation();ev.preventDefault();flipStep(i,d);});
            /* the layer's own mousedown starts a MOVE on whatever is
               under the pointer; without this, dragging off an arrow
               drags the whole flip book across the slide */
            nb.addEventListener('mousedown',function(ev){
              ev.stopPropagation();});
            fbar.appendChild(nb);
          }
          flipNav(-1,'Previous figure');
          var fn=document.createElement('span');
          fn.className='an-flipn';
          fn.textContent=(at+1)+' / '+fr.length;
          if(fdef&&fdef.label) fn.title=fdef.label;
          fbar.appendChild(fn);
          flipNav(1,'Next figure');
          fl.appendChild(fbar);
          if(flipBarUp) fbar.classList.add('an-flipbar-up');
        }
        if(editing){
          fl.appendChild(mkResize(null,0,a));fl.appendChild(mkRotate());
          /* the book's pages, one press from the book itself (shown while
             it is selected) */
          var fpb=document.createElement('button');
          fpb.type='button';
          fpb.className='an-flippages'+(ap6.x+(a.w||40)>95?' on-left':'');
          fpb.innerHTML=bic('pages')+'<span>Configure pages</span>';
          fpb.title='Change the order and names of the pages';
          fpb.addEventListener('mousedown',function(ev){ev.stopPropagation();});
          fpb.addEventListener('click',function(ev){
            ev.stopPropagation();ev.preventDefault();showFlipPane(true,i);});
          fl.appendChild(fpb);
        }
        placeAnnot(fl);
      }
    });
    if(prior) Object.keys(prior).forEach(function(k){
      if(!nextItems[k]&&prior[k].el.parentNode===layer) prior[k].el.remove();
    });
    /* ---- What belongs to another frame ----
       Done as a pass over the rendered layer rather than inside the loop
       above, like the build animations: every kind builds its own element,
       and one predicate applied afterwards cannot be forgotten by a branch
       added later.
       In playback an item of another frame is removed. In the editor it is
       dimmed and left where it is, so the caption about to be tied to frame
       4 can be seen and clicked while standing on frame 1.
       A tie to a chart's series comes through the same predicate and takes
       the removal branch only. It never dims: a chart is whole in the
       editor by design and has no arrows to step, so a dim would be
       permanent (see seriesShows). */
    (s.annots||[]).forEach(function(a,i){
      /* the fast path has to know about every reason an object might not be
         on screen (both kinds of tie, and an exit), or a feature is skipped
         here and quietly does nothing. One predicate, so adding the next
         kind of stop is one edit. */
      if(!a) return;
      if(!(typeof stepTied==='function'?stepTied(a):a.fb)) return;
      /* A text book is not hidden by its tie, because the tie turns its
         pages. It goes only on a figure it has no page for, which is
         different from having run out: stale words beside a new figure is
         the failure this feature exists to prevent. */
      /* One question, however many kinds of stop can answer it: a flip
         book's figure, and a chart's series. stepShows asks both, and each
         half returns true for an item that carries no tie of its own, so a
         deck written before either existed is unchanged. */
      var gone=(a.k==='text'&&textPages(a).length>1)
        ?(textAt(s,a)<0)
        :!((typeof stepShows==='function')?stepShows(s,a):flipShows(s,a));
      if(!gone) return;
      var fel=layer.querySelector('[data-idx="'+i+'"]');
      if(!fel) return;
      /* A picture of another page is hidden while editing, not dimmed:
         dimmed, it showed through the page on top as a ghost. Words stay
         dimmed, to be seen and tied while standing on another page. */
      if(editing) fel.classList.add(/^(image|cell|chart|flip|video|media)$/
        .test(a.k)?'an-fbhide':'an-fbother');
      else if(fel.parentNode) fel.parentNode.removeChild(fel);
    });
    /* Before the arrows: an attached endpoint is derived from where its
       target sits, and an anchored target has not finished moving until
       anchorFix has measured it */
    /* ...and every end is measured before any arrow is drawn. Drawing one
       puts its paths and handles into the layer, so measuring the next
       arrow would lay the page out again, once per arrow. Nothing an arrow
       draws moves an item, so measuring first finds the same boxes;
       drawArrow reads them back. */
    _arrows=_arrows.filter(function(i){
      return !arrowOff(s,(s.annots||[])[i]);});
    var _pre={ends:{},lr:null};
    if(_anchorFixWanted) anchorFix(layer,s);
    _arrows.forEach(function(i){
      _pre.ends[i]=arrowEnds(layer,s,(s.annots||[])[i],i);});
    if(_arrows.length){
      _pre.lr=layer.getBoundingClientRect();
      layer._hPass.arrows=_pre;
    }
    _arrows.forEach(function(i){
      drawArrow(layer,s,(s.annots||[])[i],i,svg,svgTop,defs,editing);
    });
    layer._hPass.arrows=null;
    /* The visible strokes live in svgTop. Attach it before the shared
       privacy/build passes query the layer; it is still the last child, so
       the z-order promise above is unchanged. */
    layer.appendChild(svgTop);
    if(typeof mopPlaceArrows==='function')
      mopPlaceArrows(layer,s,_arrows,keySteps,keyPlan);
    /* the dimming the pass above gives everything but an arrow */
    if(editing) _arrows.forEach(function(i){
      var aa=(s.annots||[])[i];
      if(stepTied(aa)&&!stepShows(s,aa))
        $$('.an-arrow-line[data-idx="'+i+'"]',layer).forEach(function(n){
          n.classList.add('an-fbother');});
    });
    /* One marking pass rather than a class in each of the nine branches
       that build an item. A private thing has to look private in both
       places it is drawn, the editor and the presenter view, or you cannot
       tell what the audience is seeing. */
    markPrivateItems(layer,s);
    /* the layer is rebuilt on every change, which throws away whatever
       MathJax had typeset, so ask for it again, but only when the slide
       carries maths. Typesetting a whole layer on every mousemove of a drag
       would be a real cost for nothing. Use slideHasMaths, not
       `s.annots.some(hasMaths)`: a title slide's title and subtitle are
       strings on the slide, so the annot-only question would throw their
       LaTeX away on every rebuild. */
    if(slideHasMaths(s)){
      if(prior) changed.forEach(function(el){typeset(el);});
      else typeset(layer);
      if(!prior&&typeof mkMaths==='function') mkMaths(layer,s);
    }
    /* build animations: number the builds in the editor; in playback, hide
       the ones not yet revealed and animate the one just revealed.
       The editor's .an-buildno badges are built on every render, but
       deck.css shows them only while the Timeline pane (#animpane) is open.
       Do not "fix" the missing bubbles here: the pane is the one place
       build numbers are read, and everywhere else they are clutter. The
       filmstrip's ▸N mark says a slide is animated when the pane is shut. */
    /* reading-order badges: built on every render like the build bubbles
       below, and CSS-gated the same way, shown only while the Reading order
       panel (#rd-order) is open. Cyan and top-right so an open Timeline's
       amber top-left build numbers can be read at the same time. */
    if(editing){
      var rmap={},rn=0;
      orderedIdx(s).forEach(function(ri){rmap[ri]=++rn;});
      $$('.an-item[data-idx],.an-arrow-line[data-idx]',layer)
        .forEach(function(el){
          if(kept.has(el)) return;
          var raw=el.getAttribute('data-idx');
          if(raw==='t'||raw==='s') return;
          if(rmap[+raw]==null) return;
          /* an arrow's badge goes on its stroke, not its grab path too */
          if(el.classList.contains('an-arrow-hit')) return;
          var rb=document.createElement('span');
          rb.className='an-readno';rb.textContent=rmap[+raw];
          rb.title='Reading order: '+rmap[+raw];
          badgeHost(el).appendChild(rb);
        });
    }
    /* an exit is a build too, so a slide whose only animation is something
       leaving still needs this pass, and so does a focus, for its badge */
    if(s.annots&&s.annots.some(function(a){
      return a&&(a.anim||animOut(a)!=null||a.paths||a.focus);})){
      var steps=slideBuildSteps(s),plan=flipPlan(s);
      /* .an-arrow-line is the visible stroke and carries no .an-item class
         (the fat invisible hit path under the items does), so an animated
         arrow would never be hidden before its build and would sit on the
         slide from the first frame */
      $$('.an-item[data-idx],.an-arrow-line[data-idx]',layer).forEach(function(el){
        var raw=el.getAttribute('data-idx');
        if(raw==='t'||raw==='s') return;
        var bi=+raw,ba=(s.annots||[])[bi];
        if(!ba) return;
        /* its way out, on the one stop it goes */
        if(mode==='view'&&animGoing(s,ba)){
          if(typeof fxOut==='function') fxOut(el,ba);
          else el.classList.add('an-anim-out');
        }
        if(kept.has(el)) return;
        /* The story. Editing at stop k, an object that has already left is
           not on the slide (not dimmed, not there), so what is under it can
           be reached. Checked before the entrance, because an object that
           simply sits there can still leave. */
        var storyK=(editing&&typeof storyAt==='number')?storyAt:null;
        if(storyK!=null){
          var so=animOutStop(s,ba);
          if(so!=null){
            if(storyK>so) el.classList.add('an-storyout');
          }
        }
        if(editing) clickBadge(el,ba,steps,plan);
        if(!ba.anim) return;
        var st=steps.map[ba.anim.order||0];   /* which build step (0-based) */
        if(st==null) return;
        if(editing){
          /* ...and what has not arrived by stop k is not there either; a box
             arriving in pieces shows the pieces that have */
          if(storyK!=null){
            var spk=plan.stop[st]; if(spk==null) spk=st;
            /* text that is all there is there at every stop */
            var hlAll=(ba.anim.hl===1||ba.anim.hl===true)
              &&typeof textBy==='function'&&!!textBy(ba);
            if(hlAll){}
            else if(spk>=storyK) el.classList.add('an-storyout');
            else if(typeof textBy==='function'&&textBy(ba)){
              var spst=pieceSteps(steps,ba);
              $$('[data-part]',el).forEach(function(pe){
                var j=+pe.getAttribute('data-part');
                var jb=spst[j]; if(jb==null) jb=st+j;
                var jp=plan.stop[jb]; if(jp==null) jp=jb;
                pe.style.visibility=(jp>=storyK)?'hidden':'';
              });
            }
          }
          /* the grid of covers, faint and numbered while editing */
          if(typeof panelPaint==='function') panelPaint(el,ba,s,st,plan,true,storyK);
        } else if(mode==='view'){
          /* Which stop, not which build number: a flip book with a build of
             its own puts its frames straight after itself, so anything built
             behind one sits later in the sequence than its build number
             says. The badge above stays the build number, which is what the
             animation pane counts. */
          var sp=plan.stop[st];
          if(sp==null) sp=st;
          /* Piece by piece. A cut box is on screen from its own build (the
             frame it occupies must not jump as bullets arrive) and its pieces
             come one per stop after it, read off the same cursor everything
             else uses. `visibility`, not `display`, so nothing reflows
             underneath the words. */
          var now=[];            /* the pieces that arrive on this click */
          if(typeof textBy==='function'&&textBy(ba)){
            /* piece j lives on build step st+j, so it is showing exactly when
               its own stop has been taken, read off the same plan everything
               else uses. With anim.hl the pieces are never hidden: the one
               whose stop was just taken is lit, the ones still to come sit
               quiet, and the ones already done are plain. */
            var hl=!!ba.anim.hl;
            /* Appear + highlight (anim.hl 2). The pieces still to come are
               hidden as Reveal hides them, the one arriving is lit, and "the
               rest" are the ones already said, so the dimmed / blurred choice
               acts on those. */
            var hlIn=(ba.anim.hl===2);
            if(hl) el.setAttribute('data-hlin',hlIn?'1':'0');
            /* the lit piece's look and the rest's, as data the CSS reads
               (hlfx: bigger & coloured / bigger / coloured; hlrest: dimmed /
               blurred / as they are) */
            if(hl){
              el.setAttribute('data-hlfx',ba.anim.hlfx||'both');
              el.setAttribute('data-hlrest',ba.anim.hlrest||'dim');
              /* its colour and its size: two more facts on the box, read by
                 the CSS as variables. hlcol is a deck colour (@accent by
                 default) or a hex, hlsize a percent. */
              el.style.setProperty('--hl-col',tokVal(ba.anim.hlcol||'@accent'));
              el.style.setProperty('--hl-scale',
                String((ba.anim.hlsize>0?ba.anim.hlsize:104)/100));
            }
            var vpst=pieceSteps(steps,ba);
            $$('[data-part]',el).forEach(function(pe){
              var j=+pe.getAttribute('data-part');
              var jb=vpst[j]; if(jb==null) jb=st+j;
              var jp=plan.stop[jb];
              if(jp==null) jp=jb;
              var wait=(mode==='view'&&jp>=revealCount);
              pe.style.visibility=(wait&&(!hl||hlIn))?'hidden':'';
              if((!hl||hlIn)&&jp===revealCount-1&&!wait) now.push(pe);
              /* a paragraph (or item) whose first words are still to come
                 holds its marker back with them (deck.css, .an-mk-wait); a
                 dot on its own in front of nothing reads as a fault. The
                 words may sit in a run of their own (a size, a colour), so
                 the bullet is the nearest one above, and this piece holds
                 its dot when it is the bullet's first. */
              var bp=pe.classList.contains('an-blk')?pe
                :(pe.parentNode&&pe.parentNode.closest
                  ?pe.parentNode.closest('li,.an-p'):null);
              if(bp&&bp!==pe&&!el.contains(bp)) bp=null;
              if(bp&&bp!==pe&&bp.querySelector('[data-part]')===pe)
                bp.classList.toggle('an-mk-wait',
                  pe.style.visibility==='hidden');
              if(hl&&mode==='view'){
                pe.classList.toggle('an-hl',jp===revealCount-1);
                pe.classList.toggle('an-hl-wait',wait);
                pe.classList.toggle('an-hl-rest',jp!==revealCount-1);
              }
            });
            /* a later bullet has the box's entrance on its own click */
            if(now.length&&sp!==revealCount-1&&typeof fxArrive==='function')
              fxArrive(el,ba,now,false);
          }
          /* a figure in panels: cover k lifts on build step st+k, read off
             the same plan as a text piece */
          if(typeof panelPaint==='function') panelPaint(el,ba,s,st,plan,false,null);
          /* Highlight only is text that is all there: on the slide from the
             start, every piece waiting to be lit, so the box is never held
             back and has no entrance to play */
          var allThere=(ba.anim.hl===1||ba.anim.hl===true)
            &&typeof textBy==='function'&&!!textBy(ba);
          if(allThere){}
          else if(sp>=revealCount) el.classList.add('an-prebuild');
          else if(sp===revealCount-1&&typeof fxArrive==='function')
            fxArrive(el,ba,now,true);   /* its way in (48a) */
        }
      });
    }
    /* ---- Motion that keeps going ----
       One class per item. A pass of its own, like the builds above, so no
       kind's branch can forget it. It plays in the editor too, otherwise
       applying a motion would change nothing on screen and read as broken.
       The selected item alone stays still (deck.css), so a wobbling box can
       still be grabbed. */
    if(s.annots&&s.annots.some(function(a){
      return a&&a.motion;})){
      $$('.an-item[data-idx]',layer).forEach(function(el){
        if(kept.has(el)) return;
        var raw=el.getAttribute('data-idx');
        if(raw==='t'||raw==='s') return;
        var ma=(s.annots||[])[+raw];
        if(ma&&ma.motion){
          el.classList.add('an-move-'+ma.motion);
          /* and the numbers on it: speed, how far, easing, when it starts,
             how many times, which way round */
          if(typeof motionPaint==='function') motionPaint(el,ma);
        }
      });
    }
    /* ---- Shrink to fit, and say so when it cannot ----
       Two halves of one question: does this text fit in the space it was
       meant to have, and what should happen when it does not.

       A text box has no box to overflow. `a.h` is not a text property (the
       renderer never reads it for text, sameSize excludes text from height,
       and APPLY_PROPS says a ticked Height on a heading would do nothing).
       Text auto-heights from its words, which is right and unchanged.

       So the fit target is a separate, opt-in field: `a.fh`, the height the
       words are asked to live within, in % of the page. It is not the box's
       height: the box still grows with its content, which makes the overflow
       visible instead of clipped. With no `a.fh`, nothing here does
       anything.

       Shrinking is a render-time scale, never a rewrite of a.size. Writing
       the size would bake it in, fight the style system on the next
       Re-apply, and lose the original once the words were shortened again.
       A multiplier on the element leaves the model saying what was asked for
       and the screen showing what fits.

       fitTexts runs here, with the strays pass, because both need a DOM that
       has been laid out. It also runs again at the text commit, because
       committing a box writes into the element in place and never rebuilds
       the layer, so a box just filled past its fit height would otherwise
       be measured before the words arrived. */
    /* a code walkthrough's step */
    if(typeof cwPaint==='function') cwPaint(layer,s);
    fitTexts(layer,s,editing,kept);
    altPaint(layer,s);    /* charts, clips and notebook figures */
    picPaint(layer,s);    /* picture corrections */
    shadowPaint(layer,s);
    blendPaint(layer,s);
    olkReflect(layer,s);  /* what an object looks like by now, under it */
    /* ...and after the fit pass, which can change a box's height */
    if(_anchorFixWanted) anchorFix(layer,s);
    /* ---- Strays ----
       Anything sitting outside the page. The stage would clip these and
       they would be unreachable, so they are marked here and the stage is
       told so it can grow scrollbars. The print check flags them too, but
       flagging a thing you cannot get to is only half an answer.
       Every box is measured before any is marked: a mark between two
       measures makes the browser lay the page out again for each. */
    if(editing){
      var spill=false,strays={};
      (s.annots||[]).forEach(function(a,i){
        if(!a||a.hide) return;
        var r=annotSeenPct(layer,s,i);
        if(!r) return;
        strays[i]=(r.l<-1||r.t<-1||r.r>101||r.b>101);
        if(strays[i]) spill=true;
      });
      $$('.an-item[data-idx]',layer).forEach(function(el){
        var out=strays[el.getAttribute('data-idx')];
        if(out!==undefined) el.classList.toggle('an-offpage',out);
      });
      stage.classList.toggle('spill',spill);
    }
    /* Fully locked: visible but untouchable on the canvas (an-locked is
       pointer-events:none). Position locked is a different animal — it
       stays clickable and resizable, and only says so with a cursor. */
    if(editing) (s.annots||[]).forEach(function(a,i){
      var lm=lockMode(a); if(!lm) return;
      $$('.an-item[data-idx="'+i+'"]',layer).forEach(function(el){
        el.classList.add(lm==='all'?'an-locked':'an-pinned');});
    });
    /* the comment markers, while editing only, after the items whose boxes
       they sit on */
    /* Run beside each button that runs a script */
    if(typeof scrPinMount==='function') scrPinMount(layer,s);
    if(typeof cmtMount==='function') cmtMount(layer,s);
    layer._paintSlide=s;layer._paintMode=mode;layer._paintItems=nextItems;
    if(typeof stpPlay==='function') stpPlay(layer,s,kept);
    if(typeof flmPaint==='function') flmPaint(layer,s,keyPlan);
    /* the sliders of a drawing and of code (48t) */
    if(typeof sldPaint==='function') sldPaint(layer,s);
    if(layer._mopc&&typeof mopFollow==='function') mopFollow(layer,s);
    /* last, as it measures what is on the slide: each mark where its
       object is (48q) */
    if(typeof mkFollow==='function') mkFollow(layer,s);
    /* Replacing the object whose contents changed must not reset its
       independent looping motion. Unchanged objects never leave the DOM. */
    motionTimes.forEach(function(m){
      if(m.time==null||!m.el.getAnimations) return;
      m.el.getAnimations().forEach(function(an){
        if(an.animationName===m.name) an.currentTime=m.time;
      });
    });
    /* what is the point of this click, now everything is in its place (48r) */
    if(typeof focusPaint==='function') focusPaint(layer,s,focusHad);
    /* draw any Plotly figures cloned into cell frames (json specs only —
       cloned scripts would clash on duplicate ids) */
    (prior?changed:[layer]).forEach(function(el){
      if(prior&&el.parentNode!==layer) return;
      if(window.SemActivate) window.SemActivate(el,true);
      plotGl(el);
    });
  }
  function selectAnnot(layer,idx,additive){
    if(cropMode&&idx!==selAnnot){
      cropModeOff();
      /* the picture has just taken its trimmed frame; draw it now, before
         anything that follows measures the layer */
      if(layer&&pres.slides[cur]) renderAnnots(layer,pres.slides[cur]);
    }
    var s=pres.slides[cur];
    if(idx===null){selAnnot=null;selSet=[];}
    else {
      var mem=groupMembers(s,idx);
      if(additive&&typeof idx==='number'){
        if(selSet.indexOf(idx)>=0){
          selSet=selSet.filter(function(i){return mem.indexOf(i)<0;});
          selAnnot=selSet.length?selSet[selSet.length-1]:null;
        } else {
          mem.forEach(function(i){if(selSet.indexOf(i)<0) selSet.push(i);});
          selAnnot=idx;
        }
      } else {selAnnot=idx;selSet=mem.slice();}
    }
    paintSel(layer);
    /* The ribbon following a selection must not be able to cancel it. Every
       gesture on the canvas (a resize handle, a rotate grip, an arrow's end)
       selects first and starts its drag second, so a throw anywhere in
       showFmt's many syncs would end the gesture before it began and leave
       a box selectable but impossible to resize. The fault is still
       reported, loudly, in the console; the drag goes ahead. */
    try{showFmt();}
    catch(err){
      if(window.console&&console.error)
        console.error('Junoview: the ribbon could not follow the selection',
          err);
    }
    /* refresh the Objects pane only when the selection actually changed
       (resize/endpoint drags re-select every mousemove) */
    var sig=String(selAnnot)+'|'+selSet.join(',');
    if(sig!==lastSelSig){
      lastSelSig=sig;renderSelPane();
      /* a line's corner handles, and the faint ones that add a corner, only
         exist for the selected line and are drawn by renderAnnots. Selecting
         is not a re-render (paintSel only toggles classes), so without this
         the handles would not appear on a line just drawn or clicked.
         Arrows only: it is cheap, and nothing else on the layer cares about
         selection at render time. */
      if(mode==='edit'&&layer&&(s&&s.annots||[]).some(function(a){
        return a&&a.k==='arrow';})) redrawArrows(layer,s);
    }
  }
  var lastSelSig='';
  /* select a whole BATCH at once. selectAnnot(...,true) toggles, so
     looping it over a set whose members share a group takes them back
     out again -- which is why the marquee sets selSet directly too. */
  function selectMany(layer,idxs){
    selSet=idxs.slice();
    selAnnot=idxs.length?idxs[idxs.length-1]:null;
    lastSelSig='';
    if(layer) paintSel(layer);
    showFmt();renderSelPane();
  }
  /* what a colourless object is drawn in, for the swatch that says so (the
     deck's answer, not a literal of its own) */
  function defaultColor(kind,a){
    return kind==='text'?slideLook(pres.slides[cur]).ink:defaultLine(a);
  }
