/* 53e-scripts.js: the presentation's scripts: .py, .js and .R files
   kept in the deck, run where its code boxes run.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Scripts ----
     pres.scripts = [{id, name, text, init}]: a file's name (its extension
     gives its language: .py Python, .js JavaScript, .R R), its source,
     and init 1 for Run at start. Kept in the presentation's file and
     carried by normPres, histState and as_presentations like every deck
     key. What a run printed is not saved.

     A script runs in the same shared variables as the code boxes, so a
     function it defines is available to every box after it has run.
     Run at start is lazy and on request: the marked scripts run first,
     in their order, before the first code that runs in this presentation
     (after opening it, and again after Restart), never on opening the
     file, so a presentation from someone else runs nothing until you
     press Run, exactly as its code boxes do. With Share variables off
     every run starts from nothing and a script shares nothing; the pane
     says so.

     Add button puts a text box on the slide, styled as a button, whose
     link (one of the allow-listed link actions) is {to:'script', id}: in
     the show a click runs the script, and in the editor a Run tag beside
     it does. The Code tab's Scripts opens the pane (one pane at a time,
     docked on the right like the rest). Its editor is the code box's own
     (colours, keys, undo) and goes full screen. */

  /* ---- The names (pure: tests/test_scripts.py runs this half) ---------- */
  var SCR_EXT={py:'python',js:'javascript',mjs:'javascript',r:'r'};
  var SCR_MAX=200000;   /* characters a script may keep */
  function scrLang(name){
    var m=/\.([A-Za-z0-9]+)$/.exec(String(name||''));
    return (m&&SCR_EXT[m[1].toLowerCase()])||'';
  }
  /* a name the user typed or a file brought, as a script's name: the
     path and stray spaces gone, and .py where it named no language */
  function scrClean(name){
    var n=String(name||'').replace(/^.*[\\/]/,'').replace(/\s+/g,' ').trim();
    if(!n) n='script';
    return scrLang(n)?n:n+'.py';
  }
  /* the name, made unique among names: helpers.py, helpers (2).py */
  function scrUnique(name,taken){
    var lower=taken.map(function(t){return String(t).toLowerCase();});
    if(lower.indexOf(name.toLowerCase())<0) return name;
    var m=/^(.*?)(\.[A-Za-z0-9]+)$/.exec(name),base=m?m[1]:name,ext=m?m[2]:'';
    base=base.replace(/ \(\d+\)$/,'');
    for(var n=2;;n++){
      var c=base+' ('+n+')'+ext;
      if(lower.indexOf(c.toLowerCase())<0) return c;
    }
  }
  /* what a run said, cut to one line for a toast: the last line of an
     error (Python's traceback ends with what went wrong), the first of
     an output */
  function scrLine(t,ok){
    var ls=String(t||'').replace(/\r/g,'').split('\n').filter(function(l){
      return /\S/.test(l);});
    var l=ok?(ls[0]||''):(ls[ls.length-1]||'');
    return l.length>140?l.slice(0,139)+'\u2026':l;
  }

  /* ---- The scripts in the presentation ---- */
  function scrList(){return (pres&&Array.isArray(pres.scripts))?pres.scripts:[];}
  function scrById(id){
    var hit=null;
    scrList().forEach(function(sc){if(sc&&sc.id===id&&!hit) hit=sc;});
    return hit;
  }
  function scrNewId(){
    return 'sc'+Date.now().toString(36)+Math.random().toString(36).slice(2,6);
  }
  function scrLangName(sc){return CB_RUNS[scrLang(sc.name)]||'Python';}
  /* one change to the list, one undo step */
  function scrChange(fn){
    if(typeof histSettle==='function') histSettle();
    if(!Array.isArray(pres.scripts)) pres.scripts=[];
    fn(pres.scripts);
    if(!pres.scripts.length) delete pres.scripts;
    markDirty();
    scrRender(true);
  }
  function scrAdd(name,text){
    var sc={id:scrNewId(),name:scrUnique(scrClean(name),
      scrList().map(function(x){return x.name;})),text:String(text||'')};
    scrChange(function(l){l.push(sc);});
    scrSel=sc.id;
    scrRender(true);
    return sc;
  }

  /* ---- Running one ------------------------------------------------------
     scrOut holds what each script's last run said, by id, for this
     session: {state, lang, ok, t, figs, status, id}. */
  var scrOut={};
  function scrExec(sc,atStart){
    var lang=scrLang(sc.name)||'python';
    var R0=cbRunners[lang];
    var o={state:(cbBig(lang)&&!(R0&&R0.warm))?'loading':'running',lang:lang};
    scrOut[sc.id]=o;
    scrPaintOut();
    var job=cbRunCode(lang,String(sc.text||''),function(){
      var R1=cbRunners[lang]; if(R1) R1.warm=true;
      if(scrOut[sc.id]===o){o.state='running';o.status='';scrPaintOut();}
    },cbNs(),function(text){
      if(scrOut[sc.id]===o){o.status=text;scrPaintOut();}
    },lang==='python'?cbDataPrep:null);
    o.id=job.id;
    return job.done.then(function(r){
      if(scrOut[sc.id]===o){
        o.state='done';o.ok=!!r.ok;o.t=String(r.out||'');
        o.figs=Array.isArray(r.figs)?r.figs:[];
        scrPaintOut();
      }
      if(atStart&&!r.ok)
        toast(sc.name+' (Run at start) stopped at an error: '
          +scrLine(r.out,false),9000);
      return r;
    });
  }
  /* Run at start, for the language about to run: the marked scripts, in
     order, queued ahead of the run that asked (cbRunCode keeps a runner's
     runs in the order they were requested). Done once per namespace,
     until Restart (cbRestart) or the runner stopping (a new runner has no
     record) clears it. skip: a marked script that is itself about to
     run. */
  function scrInitFor(lang,skip){
    var ns=cbNs();
    if(!ns) return;   /* Share variables off: nothing carries over */
    var list=scrList().filter(function(sc){
      return sc&&sc.init&&(scrLang(sc.name)||'python')===lang;});
    if(!list.length) return;
    var R=cbRunnerFor(lang);
    R.scrInit=R.scrInit||{};
    if(R.scrInit[ns]) return;
    R.scrInit[ns]=1;
    list.forEach(function(sc){if(sc.id!==skip) scrExec(sc,true);});
  }
  /* Run, from the pane, the button on a slide or its Run tag: the
     scripts marked Run at start first, then this one. Stop while it runs. */
  function scrRun(sc,from){
    if(!sc) return null;
    var o=scrOut[sc.id];
    if(o&&o.state!=='done'){
      var R=cbRunners[o.lang];
      if(R&&R.jobs[o.id]) cbRunnerStop(R,o.id,'Stopped.');
      return null;
    }
    var ta=$('#scrpane .scr-ta');
    if(ta&&ta.__jvFlush) ta.__jvFlush();
    var lang=scrLang(sc.name)||'python';
    scrInitFor(lang,sc.id);
    var p=scrExec(sc,false);
    if(from==='button'){
      toast('Running '+sc.name+'\u2026');
      p.then(function(r){
        if(r.stopped) return;
        var l=scrLine(r.out,r.ok);
        toast(r.ok?'Ran '+sc.name+(l?' \u2014 '+l:'')
          :sc.name+' stopped at an error: '+l,r.ok?5000:9000);
      });
    }
    return p;
  }
  function scrRunById(id){
    var sc=scrById(id);
    if(!sc){
      toast('That script is no longer in this presentation');
      return;
    }
    scrRun(sc,'button');
  }

  /* ---- The button on a slide ----
     A text box that looks like a button and is linked to the script. In
     every other way it is an ordinary text box: moved, styled on the
     Style tab, renamed in Layers, and exported as its words. */
  function scrAddButton(sc){
    var s=pres.slides[cur]; if(!s||!sc) return;
    if(typeof histSettle==='function') histSettle();
    s.annots=s.annots||[];
    var at=freeSpot(38,82,24,8);
    var a={k:'text',x:at.x,y:at.y,w:24,text:'Run '+sc.name,size:2.4,b:1,
      align:'center',bgc:'@accent',color:'@page',bdc:'none',
      name:'Button: run '+sc.name,link:{to:'script',id:sc.id}};
    s.annots.push(a);
    ensureOids(s);
    markDirty();
    var l=stage.querySelector('.annot-layer');
    if(l){renderAnnots(l,s);selectAnnot(l,s.annots.length-1);}
    toast('A button on this slide runs '+sc.name+' when clicked while '
      +'presenting. Run beside it runs the script here');
  }
  /* in the editor, a Run tag beside each button that runs a script --
     the button itself is selected by a click, as every object is */
  function scrPinMount(layer,s){
    if(!layer) return;
    $$('.scr-pins',layer).forEach(function(n){n.remove();});
    if(mode!=='edit'||!s||!stage||!stage.contains(layer)) return;
    var host=null;
    (s.annots||[]).forEach(function(a,i){
      var l=linkOf(a); if(!l||l.to!=='script') return;
      var r=annotRectPct(layer,s,i); if(!r) return;
      var sc=scrById(l.id);
      if(!host){host=document.createElement('div');host.className='scr-pins';}
      var b=document.createElement('button');
      b.type='button';b.className='scr-pin';
      b.style.left=Math.max(0,Math.min(100,r.r))+'%';
      b.style.top=Math.max(0,Math.min(100,r.t))+'%';
      b.innerHTML=bic('play')+'<span>Run</span>';
      b.title=sc?'Run '+sc.name+', as clicking the button in the show does'
        :'The script this button ran is no longer in this presentation';
      ['mousedown','pointerdown','dblclick'].forEach(function(t){
        b.addEventListener(t,function(e){e.preventDefault();e.stopPropagation();});});
      b.addEventListener('click',function(e){
        e.preventDefault();e.stopPropagation();scrRunById(l.id);});
      host.appendChild(b);
    });
    if(host) layer.appendChild(host);
  }

  /* ---- The pane --------------------------------------------------------
     A list of the scripts (each with its Run at start box), then the one
     selected: its actions, its editor and what its last run said. The
     list and the editor are built again only when something about them
     changed -- never under the caret. */
  var scrSel='',scrSig='',scrFull=false;
  function scrPane(){return $('#scrpane');}
  function scrShow(on){
    var p=scrPane(); if(!p) return;
    if(on){paneShow('scrpane');scrRender(true);}
    else{scrFullSet(false);paneHide('scrpane');}
  }
  function scrBusy(){
    var p=scrPane(),a=document.activeElement;
    return !!(p&&a&&p.contains(a)&&a.classList.contains('scr-ta'));
  }
  function scrRender(force){
    var p=scrPane(),body=$('#scrpane-body');
    if(!p||p.hidden||!body) return;
    var list=scrList();
    if(!scrById(scrSel)) scrSel=list.length?list[0].id:'';
    var sig=(pres&&pres.name)+'|'+scrSel+'|'+cbNs()+'|'+list.map(function(sc){
      return sc.id+':'+sc.name+':'+(sc.init?1:0)+':'+String(sc.text||'').length;
    }).join(',');
    if(!force&&sig===scrSig) return;
    if(scrBusy()&&!force) return;
    scrSig=sig;
    body.innerHTML='';
    /* the two ways in, and the third (a drop) said under them */
    var bar=document.createElement('div');bar.className='scr-bar';
    bar.appendChild(scrBtn('plus','New script',
      'Start an empty Python script in this presentation',function(){
        var sc=scrAdd('script.py','');
        scrFocusEd(sc);
      }));
    bar.appendChild(scrBtn('open','Add files',
      'Add .py, .js or .R files from this computer to this presentation',
      scrPick));
    body.appendChild(bar);
    if(!cbNs()){
      var w=document.createElement('p');w.className='scr-note scr-warn';
      w.textContent='Share variables is off on the Code tab, so scripts do not '
        +'reach the '
        +'code boxes.';
      body.appendChild(w);
    }
    if(!list.length){
      var e=document.createElement('p');e.className='selpane-empty';
      e.textContent='No scripts yet. Press New script, or drop .py, .js or '
        +'.R files here. Once a script has run, every code box can use what '
        +'it defines.';
      body.appendChild(e);
      return;
    }
    var ul=document.createElement('div');ul.className='scr-list';
    ul.setAttribute('role','listbox');ul.setAttribute('aria-label','Scripts');
    list.forEach(function(sc){
      var row=document.createElement('div');
      row.className='scr-row'+(sc.id===scrSel?' on':'');
      var nb=document.createElement('button');
      nb.type='button';nb.className='scr-name';
      nb.setAttribute('role','option');
      nb.setAttribute('aria-selected',String(sc.id===scrSel));
      nb.innerHTML=bic('doc')+'<span>'+cbEsc(sc.name)+'</span>'
        +'<span class="scr-lang">'+cbEsc(scrLangName(sc))+'</span>';
      nb.title='Open '+sc.name+' in the editor below';
      nb.addEventListener('click',function(){scrSel=sc.id;scrRender(true);});
      row.appendChild(nb);
      var lab=document.createElement('label');lab.className='scr-init';
      lab.title='Run '+sc.name+' before any other code, and after Restart';
      var cb=document.createElement('input');cb.type='checkbox';
      cb.checked=!!sc.init;
      cb.setAttribute('aria-label','Run '+sc.name+' at start');
      cb.addEventListener('change',function(){
        var on=cb.checked;
        scrChange(function(){
          var x=scrById(sc.id); if(!x) return;
          if(on) x.init=1; else delete x.init;
        });
        toast(on?sc.name+' runs before any other code'
          :sc.name+' no longer runs at start');
      });
      lab.appendChild(cb);
      lab.appendChild(document.createTextNode(' Run at start'));
      row.appendChild(lab);
      ul.appendChild(row);
    });
    body.appendChild(ul);
    var sc=scrById(scrSel);
    if(sc) body.appendChild(scrEditor(sc));
  }
  function scrBtn(ic,words,title,fn){
    var b=document.createElement('button');
    b.type='button';b.className='dbtn etm';
    b.innerHTML=bic(ic)+' '+cbEsc(words);b.title=title;
    b.addEventListener('click',function(e){e.stopPropagation();fn(b);});
    return b;
  }
  /* the selected script: its actions, its editor, its output */
  function scrEditor(sc){
    var box=document.createElement('div');box.className='scr-ed-box';
    var h=document.createElement('div');h.className='scr-ed-h';
    var t=document.createElement('span');t.className='scr-ed-t';
    t.textContent=sc.name;h.appendChild(t);
    box.appendChild(h);
    var acts=document.createElement('div');acts.className='scr-acts';
    var run=scrBtn('play','Run','Run '+sc.name+' (Shift+Enter while typing '
      +'in it). Scripts marked Run at start run first',function(){scrRun(sc);});
    run.classList.add('scr-run');
    acts.appendChild(run);
    acts.appendChild(scrBtn('plus','Add button','Put a button on this '
      +'slide that runs '+sc.name+' when clicked while presenting',function(){
        scrAddButton(scrById(sc.id));}));
    acts.appendChild(scrBtn('expand',scrFull?'Exit full screen':'Full screen',
      scrFull?'Back to the pane beside the slide (Escape)'
        :'Edit '+sc.name+' across the whole window',function(){
        scrFullSet(!scrFull);}));
    acts.appendChild(scrBtn('pen','Rename','Rename '+sc.name,function(){
      scrRename(sc.id);}));
    acts.appendChild(scrBtn('exit','Delete','Delete '+sc.name
      +' from this presentation',function(){scrDelete(sc.id);}));
    box.appendChild(acts);
    var lang=scrLang(sc.name)||'python',id=sc.id;
    box.appendChild(scrTextarea({value:sc.text,lang:lang,
      label:sc.name+', '+scrLangName(sc)+' code',
      hint:'Type or paste '+scrLangName(sc)+' code: functions and '
        +'variables the code boxes will use',
      keep:function(v){
        var x=scrById(id); if(!x) return false;
        x.text=v;
        return true;
      },
      key:function(e,ta){scrKey(e,ta,id,lang);}}));
    var out=document.createElement('div');out.className='scr-out';
    out.setAttribute('role','status');
    box.appendChild(out);
    scrPaintOut(box);
    return box;
  }
  /* The code box's editor, a textarea over the coloured copy, for code a
     pane keeps: o = {value, lang, label, hint, keep(text), key(event,
     textarea)}. keep stores the text and says whether there was anywhere
     to; it is asked as the typing pauses, and a visit is one undo step. */
  function scrTextarea(o){
    var ed=document.createElement('div');ed.className='scr-ed';
    var T=cbTheme('');
    ed.style.background=T.bg;ed.style.color=T.fg;
    ed.style.setProperty('--cb-sel',cbDark(T)?'#ffffff38':'#1f6feb2e');
    var pre=document.createElement('pre');pre.className='scr-pre';
    var code=document.createElement('code');pre.appendChild(code);
    var ta=document.createElement('textarea');ta.className='scr-ta';
    ta.spellcheck=false;
    ['autocomplete','autocorrect','autocapitalize'].forEach(function(k){
      ta.setAttribute(k,'off');});
    ta.setAttribute('aria-label',o.label);
    ta.placeholder=o.hint;
    ta.style.caretColor=T.fg;
    ta.value=String(o.value||'');
    function paint(){
      code.innerHTML=ta.value?cbHtml(ta.value,o.lang,'')
        +(/\n$/.test(ta.value)?' ':''):' ';
    }
    paint();
    var last=ta.value,opened=ta.value,timer=null;
    function commit(quiet){
      var v=ta.value.replace(/\r/g,'');
      if(v===last) return;
      if(v.length>SCR_MAX){
        toast('A script keeps at most '+SCR_MAX.toLocaleString()
          +' characters: the rest was not kept');
        v=v.slice(0,SCR_MAX);
      }
      if(!o.keep(v)) return;
      last=v;
      markDirty(quiet);
    }
    cbHistory(ta);
    ta.__jvFlush=function(){clearTimeout(timer);commit(true);};
    ta.addEventListener('input',function(){
      paint();
      clearTimeout(timer);
      timer=setTimeout(function(){commit(true);},900);
    });
    ta.addEventListener('keydown',function(e){o.key(e,ta);});
    ta.addEventListener('blur',function(){
      clearTimeout(timer);commit(true);
      /* the visit is one undo step, as typing in a code box is */
      if(ta.value!==opened){opened=ta.value;markDirty();}
    });
    ed.appendChild(pre);ed.appendChild(ta);
    return ed;
  }
  function scrFocusEd(){
    var ta=$('#scrpane .scr-ta');
    if(ta) ta.focus();
  }
  /* the keys of a code box's editor (cbKey), for a script */
  function scrKey(e,ta,id,lang){
    e.stopPropagation();
    var mod=e.ctrlKey||e.metaKey;
    if(e.key==='Escape'){
      e.preventDefault();
      if(scrFull) scrFullSet(false); else ta.blur();
      return;
    }
    if(mod&&!e.altKey&&(e.key==='s'||e.key==='S')){
      e.preventDefault();
      if(ta.__jvFlush) ta.__jvFlush();
      var sb=$('#dc-save'); if(sb) sb.click();
      return;
    }
    if(e.key==='Enter'&&(e.shiftKey||mod)&&!e.altKey){
      e.preventDefault();scrRun(scrById(id));return;}
    scrTypeKey(e,ta,lang);
  }
  /* undo, indent, brackets and comments, as in a code box */
  function scrTypeKey(e,ta,lang){
    var mod=e.ctrlKey||e.metaKey;
    if(mod&&!e.altKey&&ta.__jvHist&&/^[zy]$/i.test(e.key)){
      e.preventDefault();
      if(e.key==='y'||e.key==='Y'||e.shiftKey) ta.__jvHist.redo();
      else ta.__jvHist.undo();
      return;
    }
    if(e.isComposing||e.altKey) return;
    var v=ta.value,s=ta.selectionStart,en=ta.selectionEnd,ed=null;
    if(e.key==='Tab'&&!mod){e.preventDefault();ed=cbKeyTab(v,s,en,lang,e.shiftKey);}
    else if(e.key==='Enter') ed=cbKeyEnter(v,s,en,lang);
    else if(e.key==='Backspace'&&!mod&&!e.shiftKey) ed=cbKeyBack(v,s,en,lang);
    else if(mod&&(e.key==='/'||e.code==='Slash')) ed=cbKeyComment(v,s,en,lang);
    else if(!mod&&e.key.length===1) ed=cbKeyType(v,s,en,e.key,lang);
    if(ed){e.preventDefault();cbApply(ta,ed);}
  }
  /* what the selected script's last run said, and Run or Stop */
  function scrPaintOut(root){
    var box=root||$('#scrpane .scr-ed-box'); if(!box) return;
    var out=box.querySelector('.scr-out'),run=box.querySelector('.scr-run');
    if(!out) return;
    var o=scrOut[scrSel],busy=!!o&&o.state!=='done';
    if(run){
      run.innerHTML=bic(busy?'stop':'play')+' '+(busy?'Stop':'Run');
      run.classList.toggle('busy',busy);
    }
    out.innerHTML='';
    out.className='scr-out'+(o?(busy?' busy':(o.ok?'':' bad')):' empty');
    var pre=document.createElement('pre');pre.className='scr-out-tx';
    pre.textContent=!o?'Not run yet.'
      :busy?(o.status||(o.state==='loading'?'Starting '+CB_RUNS[o.lang]
        +'\u2026':'Running\u2026'))
      :(o.t.replace(/\n$/,'')||'Ran. It printed nothing.');
    out.appendChild(pre);
    if(o&&!busy) (o.figs||[]).forEach(function(f,n){
      if(!f||typeof f.png!=='string') return;
      var im=document.createElement('img');im.className='scr-fig';
      im.alt='Plot '+(n+1)+' drawn by this script';
      im.src='data:image/png;base64,'+f.png;
      out.appendChild(im);
    });
  }
  function scrFullSet(on){
    scrFull=!!on;
    var p=scrPane(); if(!p) return;
    p.classList.toggle('scr-full',scrFull);
    /* the Files tab on the window's edge would lie over the script's name:
       it stands down while the script fills the window (app.css fp-under),
       however the pane is later shut */
    var ft=document.getElementById('filespane-tab');
    if(ft&&scrFull&&!ft.classList.contains('fp-under')){
      ft.classList.add('fp-under');
      var t=setInterval(function(){
        var q=scrPane();
        if(q&&!q.hidden&&q.classList.contains('scr-full')) return;
        clearInterval(t);ft.classList.remove('fp-under');
      },500);
    }
    var had=scrBusy();
    scrRender(true);
    if(had||scrFull) scrFocusEd();
  }
  function scrRename(id){
    var sc=scrById(id); if(!sc) return;
    askText({title:'Rename script',label:'Name, with .py, .js or .R for its '
      +'language',value:sc.name,ok:'Rename',okIc:'pen'},function(got){
      if(got===null) return;
      var n=scrClean(got);
      if(n===sc.name) return;
      n=scrUnique(n,scrList().filter(function(x){return x.id!==id;})
        .map(function(x){return x.name;}));
      scrChange(function(){var x=scrById(id); if(x) x.name=n;});
      toast('Renamed to '+n);
    });
  }
  function scrDelete(id){
    var sc=scrById(id); if(!sc) return;
    askText({yes:true,title:'Delete script',
      what:'Delete '+sc.name+' from this presentation? Buttons that run it '
        +'stop working. Ctrl+Z brings it back.',
      ok:'Delete',okIc:'exit',danger:true},function(v){
      if(v===null) return;
      scrChange(function(l){
        for(var i=l.length-1;i>=0;i--) if(l[i]&&l[i].id===id) l.splice(i,1);});
      delete scrOut[id];
      toast('Deleted '+sc.name+' \u2014 Ctrl+Z brings it back');
    });
  }
  /* ---- Files in: a picker, or a drop on the pane ----------------------- */
  function scrTake(files){
    var fs=[].slice.call(files||[]),bad=[],added=[];
    var reads=fs.map(function(f){
      if(!scrLang(f.name)){bad.push(f.name);return Promise.resolve();}
      return f.text().then(function(t){
        t=String(t).replace(/\r\n?/g,'\n');
        if(t.length>SCR_MAX){bad.push(f.name+' (over '
          +SCR_MAX.toLocaleString()+' characters)');return;}
        added.push({name:f.name,text:t});
      },function(){bad.push(f.name);});
    });
    return Promise.all(reads).then(function(){
      if(added.length){
        if(typeof histSettle==='function') histSettle();
        if(!Array.isArray(pres.scripts)) pres.scripts=[];
        var last=null;
        added.forEach(function(x){
          last={id:scrNewId(),name:scrUnique(scrClean(x.name),
            pres.scripts.map(function(y){return y.name;})),text:x.text};
          pres.scripts.push(last);
        });
        markDirty();
        scrSel=last.id;
        scrRender(true);
      }
      if(bad.length)
        toast('Only .py, .js and .R files can be scripts \u2014 not added: '
          +bad.join(', '),9000);
      else if(added.length)
        toast('Added '+added.map(function(x){return x.name;}).join(', ')
          +' to this presentation\u2019s scripts');
    });
  }
  function scrPick(){
    var inp=document.createElement('input');
    inp.type='file';inp.multiple=true;inp.accept='.py,.js,.mjs,.r,.R';
    inp.addEventListener('change',function(){scrTake(inp.files);});
    inp.click();
  }
  function scriptsBoot(){
    var b=$('#cb-scripts'),p=scrPane();
    if(b&&p) b.addEventListener('click',function(){scrShow(p.hidden);});
    var cl=$('#scrpane-close');
    if(cl) cl.addEventListener('click',function(){scrShow(false);});
    if(!p) return;
    function files(e){
      var ty=e.dataTransfer&&e.dataTransfer.types;
      return !!ty&&[].indexOf.call(ty,'Files')>=0;
    }
    ['dragenter','dragover'].forEach(function(t){
      p.addEventListener(t,function(e){
        if(!files(e)) return;
        e.preventDefault();e.stopPropagation();
        e.dataTransfer.dropEffect='copy';
        p.classList.add('scr-drop');
      });
    });
    p.addEventListener('dragleave',function(e){
      if(!p.contains(e.relatedTarget)) p.classList.remove('scr-drop');});
    p.addEventListener('drop',function(e){
      p.classList.remove('scr-drop');
      if(!files(e)) return;
      e.preventDefault();e.stopPropagation();
      scrTake(e.dataTransfer.files);
    });
    /* Escape out of full screen from anywhere in the pane */
    p.addEventListener('keydown',function(e){
      if(e.key==='Escape'&&scrFull){e.preventDefault();e.stopPropagation();
        scrFullSet(false);}
    });
  }
