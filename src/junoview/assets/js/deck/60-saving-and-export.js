/* 60-saving-and-export.js: persistence, autosave, and every way a deck leaves: PDF, PowerPoint, a file.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---------- persistence ---------- */
  var toastTimer;
  /* the notebook's reload toast gives way to the editor's own, or the
     answer Update gives would sit underneath it, unread */
  function docToastAway(){
    var d=document.getElementById('doc-toast');
    if(d&&!d.hidden){d.hidden=true;clearTimeout(d._tm);}
  }
  /* a message said while History, Review, the library or another panel on
     the body is open is said over it, not dimmed underneath, where its Undo
     could not be pressed; it goes back afterwards */
  function toastLift(t){
    if(!t) return;
    /* (Home over the editor hides what is in it) */
    var over=askOver()||openDlgUp()||!deckEl||deckEl.hidden;
    if(!t.jvHome) t.jvHome=t.parentNode;
    var host=over?document.body:t.jvHome;
    if(host&&t.parentNode!==host) host.appendChild(t);
    t.classList.toggle('over-panel',!!over);
    /* over the bar under the slide, not on it: its tabs and + Add are
       pressed while a message is up */
    var f=over?0:toastFloor();
    t.style.bottom=f?(f+10)+'px':'';
  }
  /* how far the bars at the window's foot stand up from it, where they
     are on screen: the bar under the slide and, standing on that, the bar
     of the slides picked on File control's page (its Move to and Copy to
     are pressed next) */
  var TOAST_BARS=['.deck-sheets','.fdp-pick'],TOAST_REACH=64;
  function toastFloor(){
    var up=0,h=window.innerHeight;
    TOAST_BARS.forEach(function(q,i){
      var el=deckEl?deckEl.querySelector(q):null;
      if(!el||!el.getClientRects().length) return;
      var r=el.getBoundingClientRect();
      /* (the first is at the foot or is not counted; the second counts
         wherever a message over the first would stand on it) */
      if(r.height&&r.bottom>h-up-(i?TOAST_REACH:4))
        up=Math.max(up,Math.round(h-r.top));
    });
    return up;
  }
  /* ...and one of those bars drawn where a message already stands: the
     message, the editor's or the page's own, goes over it */
  function toastClearOf(el){
    if(!el||!el.getClientRects().length) return;
    var r=el.getBoundingClientRect();
    ['deck-toast','doc-toast'].forEach(function(id){
      var t=document.getElementById(id);
      if(!t||t.hidden) return;
      var q=t.getBoundingClientRect();
      if(q.bottom>r.top&&q.top<r.bottom)
        t.style.bottom=Math.round(window.innerHeight-r.top+10)+'px';
    });
  }
  /* what message t says: of a board, "this slide" is the board; in a
     logbook, the page */
  function toastSays(t,msg){
    return t.classList.contains('over-panel')?msg:kindTip(msg,stage);
  }
  function toast(msg,ms){
    docToastAway();
    var t=$('#deck-toast');toastLift(t);
    t.textContent=toastSays(t,msg);t.hidden=false;
    clearTimeout(toastTimer);
    /* a warning about lost work has to outlast a confirmation of saved
       work, so the duration is a parameter */
    toastTimer=setTimeout(function(){t.hidden=true;},toastReadMs(msg,ms||3600));
  }
  /* never gone before it can be read: about a third of a second a word,
     with a second and a half to notice it */
  function toastReadMs(msg,ms){
    var words=String(msg||'').split(/\s+/).length;
    return Math.max(ms,Math.min(15000,1500+words*330));
  }
  /* an undo or redo takes away the message about what it stepped over:
     "2 slides deleted. Ctrl+Z brings them back" is no longer true */
  function toastAway(){
    var t=$('#deck-toast');
    if(t&&!t.hidden){clearTimeout(toastTimer);t.hidden=true;}
  }
  /* A toast that can be acted on. `toast` is text-only and stays that way;
     this is for the case where the message is "something was replaced" and
     the only useful reply is "put it back", and for "the ribbon is wider
     than the window", whose only useful reply is the Side toolbar. Longer
     by default, because a reply needs reading time. */
  function toastUndo(msg,label,fn,ms){
    var t=$('#deck-toast'); if(!t){toast(msg);return;}
    toastLift(t);
    docToastAway();
    t.textContent=toastSays(t,msg);
    t.hidden=false;
    toastAdd(label,fn,ms);
  }
  /* a reply added to the message that is up, said by what was called */
  function toastAdd(label,fn,ms){
    var t=$('#deck-toast'); if(!t||t.hidden) return;
    t.appendChild(document.createTextNode(' '));
    var b=document.createElement('button');
    b.type='button';b.className='toast-act';b.textContent=label;
    b.addEventListener('click',function(){t.hidden=true;fn();});
    t.appendChild(b);
    clearTimeout(toastTimer);
    toastTimer=setTimeout(function(){t.hidden=true;},
      toastReadMs(t.textContent,ms||9000));
  }
  /* the same, with more than one reply ([label, fn] pairs) */
  /* why a file did not open, in a reader's words (app.js openFailSays;
     a page without the app says what the error said) */
  function deckOpenFail(name,e){
    return APP.openFailSays?APP.openFailSays(name,e)
      :'Could not open '+(name||'that file')+': '+((e&&e.message)||e);
  }
  function toastActs(msg,acts,ms){
    var t=$('#deck-toast'); if(!t){toast(msg);return;}
    toastLift(t);
    docToastAway();
    t.textContent=toastSays(t,msg)+' ';
    (acts||[]).forEach(function(a){
      var b=document.createElement('button');
      b.type='button';b.className='toast-act';b.textContent=a[0];
      b.addEventListener('click',function(){t.hidden=true;a[1]();});
      t.appendChild(b);
    });
    t.hidden=false;
    clearTimeout(toastTimer);
    toastTimer=setTimeout(function(){t.hidden=true;},ms||9000);
  }
  /* ---- The editor's own question ---------------------------------------
     window.prompt is the browser's box: unstyled, un-themed, blocked
     outright in some embeddings, and unable to show what it is asking
     about. One small dialog on the .aa-dlg shell asks every question
     instead: a title, a line of help, a field pre-filled, a note under it,
     Cancel and a verb, Enter and Escape. cb(null) when cancelled, cb(text)
     otherwise, so every caller is a callback, as a dialog that is not
     modal to the whole browser has to be. */
  var askCb=null,askWired=false;
  /* where the keyboard was when the question opened, given back when it
     closes (askFocusReturn) */
  var askFocusBack=null;
  /* Only when the focus went down with the question (it is on nothing, or
     still inside the hidden box): an answer that put it somewhere, a
     logbook's caret or another question, keeps it there. What opened the
     question gets it back if it is still on screen; otherwise, with the
     editor open, the editor takes it (deckFocusTake), so the next key
     works on the file just made and Tab does not start again from the
     top of the page. */
  function askFocusReturn(){
    var dlg=$('#ask-dlg'),a=document.activeElement;
    var back=askFocusBack;askFocusBack=null;
    if(a&&a!==document.body&&!(dlg&&dlg.contains(a))) return;
    if(back&&back!==document.body&&back.isConnected&&back.focus
       &&back.getClientRects().length&&!back.closest('[inert]')){
      try{back.focus({preventScroll:true});}catch(e){}
      if(document.activeElement===back) return;
    }
    if(!deckEl.hidden&&typeof deckFocusTake==='function') deckFocusTake();
  }
  /* the app's "?" (app.js, the "?"), for what the editor builds in script.
     The component is the page's, not the editor's: it works before the
     editor loads, and one listener pair serves both. A page without app.js
     gets an empty comment, never a dead button. */
  function qBtn(text,topic){
    var A=window.SemApp;
    return A&&A.qBtn?A.qBtn(text,topic):document.createComment('q');
  }
  function qShut(){
    var A=window.SemApp;
    if(A&&A.qClose) A.qClose();
  }
  /* A small form. `o.rows` is a list of {k,label,type,value,...}: text
     (default), number (min/max/step, unit), select (options
     [[value,label]]), check, color (clear:true adds a Default button; ''
     means default), range (min/max/step, pct:true reads as a percentage).
     The callback receives {k:value} instead of a string. `o.alt` names a
     third button; it closes the question and calls back (null,'alt').
     Type 'password' shows dots as it is typed. `r.when(values)` makes a
     row shown only while it holds, asked again on every change. */
  var askRows=null,askChk=null,askSay='',askWas=null;
  /* A question for the name of something new, answered with nothing, stays
     up and says so. `o.blank` marks one where nothing is an answer. */
  function askNeedsName(o){
    return !o.blank&&(/^(New|Make a new|Join into) /.test(o.title||'')
      ||o.label==='Name');
  }
  /* what the question's fields hold now, to tell an answer begun */
  function askRaw(){
    return JSON.stringify($$('#ask-dlg input,#ask-dlg textarea,#ask-dlg select')
      .map(function(f){
        return /^(checkbox|radio)$/.test(f.type)?f.checked:f.value;}));
  }
  function askRowsWhen(){
    if(!askRows) return;
    var v=askRowsRead();
    askRows.forEach(function(x){
      if(typeof x.r.when!=='function') return;
      var off=!x.r.when(v);
      x.lab.hidden=off;x.cell.hidden=off;
      if(x.note) x.note.hidden=off||!x.note.textContent;
    });
  }
  /* An answer that is not one is reported and the question stays up: a day
     half typed in a date row (the browser reads one as no day at all), or
     what the question's own `o.check(values)` says of the answers ({k,
     say}). The row says so under its field, which takes the caret; a
     change to the field takes the text away. False when every answer is
     one. */
  function askRowSay(x,say){
    if(!x.note&&!say) return;
    if(!x.note){
      x.note=document.createElement('div');x.note.className='ask-row-note';
      x.cell.parentNode.insertBefore(x.note,x.cell.nextSibling);
    }
    x.note.textContent=say||x.say;
    x.note.classList.toggle('ask-row-bad',!!say);
    if(say) x.note.setAttribute('role','alert');
    else x.note.removeAttribute('role');
    x.note.hidden=x.cell.hidden||!x.note.textContent;
    if(say) x.el.setAttribute('aria-invalid','true');
    else x.el.removeAttribute('aria-invalid');
  }
  function askRowsBad(check){
    if(!askRows) return false;
    var bad=null;
    askRows.forEach(function(x){
      if(x.el.hasAttribute('aria-invalid')) askRowSay(x,'');
      if(bad||x.cell.hidden) return;
      if(x.r.type==='date'&&x.el.validity&&x.el.validity.badInput)
        bad={x:x,say:'Not a day: finish the date, or clear it'};
    });
    if(!bad&&check){
      var c=check(askRowsRead());
      if(c) askRows.forEach(function(x){
        if(!bad&&x.r.k===c.k&&!x.cell.hidden) bad={x:x,say:c.say};});
    }
    if(!bad) return false;
    askRowSay(bad.x,bad.say);
    try{bad.x.el.focus();}catch(e){}
    return true;
  }
  function askRowsBuild(host,rows){
    host.innerHTML='';
    askRows=[];
    rows.forEach(function(r,i){
      var id='ask-r'+i;
      var lab=document.createElement('label');
      lab.className='ask-row-lab';lab.htmlFor=id;
      lab.textContent=r.label||'';
      var cell=document.createElement('span');
      cell.className='ask-row-cell';
      var el,readout=null,clearBtn=null;
      var t=r.type||'text';
      if(t==='select'){
        el=document.createElement('select');
        el.className='ask-in ask-sel';
        (r.options||[]).forEach(function(op){
          var o2=document.createElement('option');
          o2.value=op[0];o2.textContent=op[1];
          if(String(op[0])===String(r.value)) o2.selected=true;
          el.appendChild(o2);
        });
      } else if(t==='check'){
        el=document.createElement('input');
        el.type='checkbox';el.className='ask-check';
        el.checked=!!r.value;
      } else if(t==='color'){
        el=document.createElement('input');
        el.type='color';el.className='ask-color';
        var hex=/^#[0-9a-f]{6}$/i.test(String(r.value||''))?r.value:'';
        el.value=hex||'#888888';
        el.dataset.cleared=hex?'':'1';
        if(r.clear){
          clearBtn=document.createElement('button');
          clearBtn.type='button';clearBtn.className='dbtn ask-clear';
          clearBtn.textContent='Default';
          if(r.clearTitle) clearBtn.title=r.clearTitle;
          clearBtn.setAttribute('aria-pressed',hex?'false':'true');
          clearBtn.addEventListener('click',function(e){
            e.stopPropagation();
            el.dataset.cleared='1';
            clearBtn.setAttribute('aria-pressed','true');
          });
          el.addEventListener('change',function(){
            el.dataset.cleared='';
            clearBtn.setAttribute('aria-pressed','false');
          });
        }
      } else if(t==='range'){
        el=document.createElement('input');
        el.type='range';el.className='ask-range';
        if(r.min!=null) el.min=r.min;
        if(r.max!=null) el.max=r.max;
        if(r.step!=null) el.step=r.step;
        el.value=r.value==null?'':r.value;
        readout=document.createElement('span');
        readout.className='ask-unit';
        var say=function(){
          readout.textContent=r.pct?(Math.round(parseFloat(el.value)*100)+'%')
            :el.value+(r.unit?(' '+r.unit):'');};
        el.addEventListener('input',say);say();
      } else if(t==='date'){
        /* a day, with the browser's own calendar to pick it from (as a
           note's reminder and a Date property have it) */
        el=document.createElement('input');
        el.type='date';el.className='ask-in ask-date';
        el.value=/^\d{4}-\d\d-\d\d$/.test(String(r.value||''))?r.value:'';
      } else {
        el=document.createElement('input');
        el.type=(t==='number'||t==='password')?t:'text';
        el.className='ask-in'+(t==='number'?' ask-num':'');
        if(t==='number'){
          if(r.min!=null) el.min=r.min;
          if(r.max!=null) el.max=r.max;
          if(r.step!=null) el.step=r.step;
        }
        /* the form's text rows are names and {codes}: unchecked, like
           #ask-in's own markup; a password row says which kind it is,
           so a browser does not fill in a saved one */
        el.setAttribute('spellcheck','false');
        el.autocomplete=t==='password'?(r.autocomplete||'new-password')
          :'off';
        el.value=(r.value==null)?'':String(r.value);
        el.placeholder=r.placeholder||'';
      }
      el.id=id;
      cell.appendChild(el);
      if(readout) cell.appendChild(readout);
      else if(r.unit&&t!=='range'){
        var u=document.createElement('span');
        u.className='ask-unit';u.textContent=r.unit;
        cell.appendChild(u);
      }
      if(clearBtn) cell.appendChild(clearBtn);
      host.appendChild(lab);host.appendChild(cell);
      var n=null;
      if(r.note){
        n=document.createElement('div');
        n.className='ask-row-note';n.textContent=r.note;
        host.appendChild(n);
      }
      var row={r:r,el:el,lab:lab,cell:cell,note:n,say:r.note||''};
      askRows.push(row);
      /* what was said of an answer goes as the answer changes */
      ['input','change'].forEach(function(k){
        el.addEventListener(k,function(){
          if(el.hasAttribute('aria-invalid')) askRowSay(row,'');});
      });
    });
    if(!rows.some(function(r){return typeof r.when==='function';})) return;
    askRows.forEach(function(x){
      x.el.addEventListener('change',askRowsWhen);
      x.el.addEventListener('input',askRowsWhen);
    });
    askRowsWhen();
  }
  function askRowsRead(){
    var out={};
    (askRows||[]).forEach(function(x){
      var r=x.r,el=x.el,t=r.type||'text';
      if(t==='check') out[r.k]=!!el.checked;
      else if(t==='color') out[r.k]=el.dataset.cleared?'':el.value;
      else if(t==='number'||t==='range'){
        var n=parseFloat(el.value);
        out[r.k]=isFinite(n)?n:(r.value==null?null:r.value);
      } else out[r.k]=el.value;
    });
    return out;
  }
  /* The question goes where you are looking. The dialog lives in the
     editor, and the editor is hidden while the library, the Home screen or
     a notebook is on screen, so a question asked from there would go into
     a hidden box. It moves to the page body while the editor is hidden
     (its colours are :root tokens, so it looks the same there) and back
     inside the editor when it is not. */
  function askOver(){
    return document.querySelector('body>.deck-history,body>.deck-review,'
      +'body>.deck-design,body>.deck-notesed,body>.deck-overview,'
      +'body>.deck-scroll,'
      +'body>.aa-dlg:not([hidden]):not(.ask-dlg)');
  }
  /* the body's own dialogs that open over the editor: the Open dialog and
     the library */
  function openDlgUp(){
    return document.querySelector('#opendlg:not([hidden]),'
      +'#presentation-hub:not([hidden])');
  }
  function askHost(dlg){
    var host=(deckEl&&!deckEl.hidden)?deckEl:document.body;
    /* the Contents view is in #deck, over the slide, and its questions
       stay there with it */
    /* ...and so do the body's own dialogs that open over the editor: a
       failed Open from the editor would be reported underneath the Open
       dialog, unseen, holding the keyboard. */
    if(openDlgUp()) host=document.body;
    /* ...and so do the questions of the whole-screen panels and windows on
       the body (History, Review, the Style system, the notes editor,
       Overview, the scrolling page, Saved layouts).
       Inside #deck, whose z-index of 100 is a stacking context, no z-index
       could lift the question over their 400, so History's Save a
       checkpoint..., Name this version, Branch and Go back would open
       their question underneath it, unseen and unclickable. */
    if(askOver()) host=document.body;
    var fs=document.fullscreenElement;
    if(fs&&fs!==document.documentElement&&!fs.contains(host)) host=fs;
    if(dlg.parentNode!==host) host.appendChild(dlg);
  }
  /* a button's text, and its icon where the question names one (o.okIc,
     o.altIc, o.cancelIc) */
  function askLabel(b,t,ic){
    b.textContent=t;
    if(ic&&bic(ic)) b.insertAdjacentHTML('afterbegin',bic(ic)+' ');
  }
  function askText(o,cb){
    var dlg=$('#ask-dlg');
    if(!dlg){cb(null);return;}
    o=o||{};
    askHost(dlg);
    /* o.yes: a question with no field at all, answered by its buttons
       (askYes); o.tell: a notice with one button (askTell) */
    var yes=!!(o.yes||o.tell);
    dlg.classList.toggle('ask-yes',yes);
    var multi=!yes&&!!o.multi,rows=!yes&&Array.isArray(o.rows)&&o.rows.length;
    var inp=$('#ask-in'),area=$('#ask-area'),rowsEl=$('#ask-rows');
    $('#ask-t').textContent=o.title||'Name';
    /* the longer explanation, behind the title's "?" */
    var askQ=$('#ask-q');
    qShut();
    if(askQ){
      askQ.hidden=!o.help;
      askQ.setAttribute('data-q',o.help||'');
      askQ.setAttribute('aria-label','Help: '+(o.title||''));
    }
    var what=$('#ask-what');
    what.textContent=o.what||'';what.hidden=!o.what;
    var lab=$('#ask-lab');
    lab.textContent=o.label||'';lab.hidden=!o.label||rows||yes;
    var note=$('#ask-note');
    note.textContent=o.note||'';
    var okb=$('#ask-ok');
    askLabel(okb,o.ok||'OK',o.okIc);
    okb.classList.toggle('dbtn-warn',!!o.danger);
    var cnb=$('#ask-cancel');
    askLabel(cnb,o.cancel||'Cancel',o.cancelIc);cnb.hidden=!!o.tell;
    var alt=$('#ask-alt'),alt2=$('#ask-alt2');
    if(alt){askLabel(alt,o.alt||'',o.altIc);alt.hidden=!o.alt;}
    if(alt2){askLabel(alt2,o.alt2||'');alt2.hidden=!o.alt2;}
    inp.hidden=multi||rows||yes;area.hidden=!multi||rows||yes;
    if(rowsEl){rowsEl.hidden=!rows;if(rows) askRowsBuild(rowsEl,o.rows);
      else askRows=null;}
    /* (a form opens on its first row, or on the one that says `focus`) */
    var first=rows?(askRows.filter(function(x){
      return x.r.focus&&!x.cell.hidden;})[0]||askRows[0]):null;
    var field=yes?okb:rows?(first&&first.el):multi?area:inp;
    if(!rows&&!yes){
      /* with no words over the box, the title is its name */
      field.setAttribute('aria-labelledby',lab.hidden?'ask-t':'ask-lab');
      field.value=(o.value==null)?'':String(o.value);
      field.placeholder=o.placeholder||'';
    }
    /* something of the question's own, under the field */
    var moreEl=$('#ask-more');
    if(moreEl){
      moreEl.textContent='';moreEl.hidden=!o.more;
      dlg.classList.toggle('ask-wide',!!o.more);
      /* (wider still for a row of cards, or as wide as what is in it: what
         draws them says so) */
      dlg.classList.remove('ask-cards','ask-fit');
      if(o.more) o.more(moreEl);
    }
    /* A question asked over another answers that one: it is replaced, as a
       Cancel would (v null, why 'replaced'), once this one is up, so a
       caller waiting on the answer is not left waiting for ever. Without
       this, a notebook's question replaced by a PowerPoint file's from the
       same pick would hold up every file opened after it until the page was
       reloaded. */
    var was=askCb;
    askCb=cb;
    if(dlg.hidden||!dlg.contains(document.activeElement))
      askFocusBack=document.activeElement;
    askChk=typeof o.check==='function'?o.check:null;
    if(!rows&&!yes&&askNeedsName(o)){
      var chk=askChk;
      askChk=function(v){
        return String(v||'').trim()?(chk?chk(v):''):'Type a name';};
    }
    askSay=o.note||'';askWas=yes?null:askRaw();
    note.classList.remove('ask-row-bad');
    dlg.classList.toggle('ask-form',!!rows);
    dlg.hidden=false;
    dockTuckAll();
    /* Focus now, and again a tick later only if the focus went. Chrome runs
       queued key input ahead of timers, so an answer typed straight after
       Ctrl+K would land in the text box being edited, over the highlighted
       text, and not in the question. The late grab is for a caller inside a
       click, whose own default takes the focus back; it must not run when
       the focus stayed, or its select() would take whatever had been typed
       meanwhile and the next key would replace it. */
    function grab(){
      if(!field) return;
      try{field.focus();}catch(e){}
      if(!multi&&o.select!==false&&field.select&&field.type!=='color'){
        field.select();
        /* (o.ending: a file's, left as it is by a new name typed) */
        if(o.ending) field.setSelectionRange(0,
          field.value.length-o.ending.length);
      }
    }
    grab();
    setTimeout(function(){
      if(field&&document.activeElement!==field) grab();},0);
    if(was&&was!==cb) was(null,'replaced');
    if(askWired) return;
    askWired=true;
    function done(v,why){
      qShut();
      dlg.hidden=true;
      var mh=$('#ask-more');   /* nothing of it stays in the page */
      if(mh){mh.textContent='';mh.hidden=true;}
      var f=askCb;askCb=null;
      if(f) f(v,why||'');
      /* a logbook's words have the keys again (57o), unless the answer
         asked another question */
      if(dlg.hidden&&typeof lbCaretBack==='function') lbCaretBack();
      if(dlg.hidden) askFocusReturn();
    }
    function ok(){
      /* an answer that is not one is reported, and the question stays */
      var one=area.hidden?inp:area;
      if(askRows&&!rowsEl.hidden&&askRowsBad(askChk)) return;
      /* (a question of its own, `more`, looks at its own fields) */
      var say=!askRows&&askChk&&(!one.hidden||!$('#ask-more').hidden)
        ?askChk(one.value):'';
      if(say){
        note.textContent=say;note.classList.add('ask-row-bad');
        try{one.focus();}catch(e){}
        return;
      }
      done(askRows?askRowsRead():one.value);
    }
    [inp,area,$('#ask-more')].forEach(function(f){
      f.addEventListener('input',function(){
        if(!note.classList.contains('ask-row-bad')) return;
        note.classList.remove('ask-row-bad');note.textContent=askSay;
      });
    });
    if(alt) alt.addEventListener('click',function(e){
      e.stopPropagation();done(null,'alt');});
    if(alt2) alt2.addEventListener('click',function(e){
      e.stopPropagation();done(null,'alt2');});
    $('#ask-ok').addEventListener('click',function(e){
      e.stopPropagation();ok();});
    $('#ask-cancel').addEventListener('click',function(e){
      e.stopPropagation();done(null);});
    $('#ask-close').addEventListener('click',function(e){
      e.stopPropagation();done(null);});
    dlg.addEventListener('click',function(e){
      /* the box, not the shade: a click on the shade cancels, unless an
         answer has been typed, which only Cancel or Escape throws away; a
         click inside must not reach the overlay owner underneath, which
         would pop the menu the question was asked from */
      e.stopPropagation();
      if(e.target===dlg&&(askWas==null||askRaw()===askWas)) done(null);
    });
    dlg.addEventListener('mousedown',function(e){e.stopPropagation();});
    /* On window, in capture. A question asked from inside a menu sits over
       an overlay whose own Escape listener is on document in capture and
       wins against anything on the dialog: Escape would close the menu
       under the question and leave the question standing. Window capture
       fires before document capture, so while the dialog is open its keys
       are its own. */
    window.addEventListener('keydown',function(e){
      if(dlg.hidden) return;
      if(!dlg.contains(e.target)&&e.target!==document.body) return;
      e.stopImmediatePropagation();
      if(e.key==='Escape'){e.preventDefault();if(!dlgOwnEsc(e.target)) done(null);}
      else if(e.key==='Enter'&&(e.target===inp||(e.target===area&&e.ctrlKey)
        ||e.target.hasAttribute('data-ok')
        ||(askRows&&rowsEl&&rowsEl.contains(e.target)
          &&e.target.tagName!=='BUTTON'))){
        e.preventDefault();ok();}
    },true);
  }
  /* the browser's confirm(), in the editor's own dialog. Verbs on the
     buttons ("Delete" / "Keep it"), never OK / Cancel with the meaning
     spelled out in a paragraph above them. cb(true) for the verb,
     cb(false) for cancel, Escape or the shade, cb('alt') for a third
     button when o.alt names one, and cb('alt2') for a fourth. */
  function askYes(o,cb){
    askText({yes:true,title:o.title,what:o.what,note:o.note,help:o.help,
      ok:o.ok||'OK',okIc:o.okIc,cancel:o.cancel,alt:o.alt,alt2:o.alt2,
      danger:o.danger},
      function(v,why){cb(why==='alt'||why==='alt2'?why:v!==null);});
  }
  /* ...and its alert(): one button, and whatever you do closes it */
  function askTell(o,cb){
    if(typeof o==='string') o={title:'Junoview',what:o};
    askText({tell:true,title:o.title||'Junoview',what:o.what,
      note:o.note,help:o.help,ok:o.ok||'OK'},function(){if(cb) cb();});
  }
  /* ---- Every dialog answers the same keys -----------------------------
     Cancel on the left and the verb on the right is the markup's
     convention, and the keys follow it. A box only hears a key when the
     focus is inside it, which it never is after a ribbon button opens it,
     so a per-dialog Escape would let the key go past the dialog to the
     canvas behind. One listener on window, in capture (before the canvas
     and the overlay owner), answers for whichever of these is open:
     Escape presses its Cancel (or its close), Enter in a field presses its
     verb (a text area needs Ctrl+Enter; a button, link or list answers
     Enter itself), and any other key aimed past the dialog stops there, so
     Delete cannot reach a shape under the shade. The question (#ask-dlg)
     keeps its own keys; while it is open, over one of these or not, this
     stands down. */
  var DLG_KEYED='#eq-dlg,#md-dlg,#aa-dlg,#ar-dlg,#ss-dlg,#ms-dlg,#ts-dlg,'
    +'#anr-dlg,'   /* the animation rule */
    +'#pz-dlg,'    /* the Combine tab's Settings */
    +'#spl-dlg,'   /* Split */
    +'#fsh-dlg,'   /* a folder's custom shows */
    +'#rs-dlg,'    /* Reuse slides */
    +'#fsz-dlg,'   /* File size */
    +'#pic-dlg,'   /* a slide as a picture */
    +'#mmd-dlg,'    /* a diagram typed as text */
    +'#fpk-dlg,'    /* an animated drawing, picked */
    +'#wpk-dlg,'    /* a way for something to change, picked */
    +'#pdfin-dlg,'  /* the pages of a PDF */
    +'#dgm-dlg,#chart-data';
  /* A click on a dialog's shade closes it only while nothing in it has
     been typed: words typed are not thrown away by a click that missed
     the box (Cancel and Esc still close it). shadeWatch(d) once, as the
     dialog is wired; shadeTyped(d) as its shade is clicked. */
  function shadeWatch(d){
    if(!d||d.__jvShade) return;
    d.__jvShade=1;
    d.addEventListener('input',function(){d.__jvTyped=1;},true);
    new MutationObserver(function(){if(d.hidden) d.__jvTyped=0;})
      .observe(d,{attributes:true,attributeFilter:['hidden']});
  }
  function shadeTyped(d){return !!(d&&d.__jvTyped);}
  function dlgShown(el){
    if(!el||el.hidden||el.closest('[hidden]')) return false;
    var r=el.getBoundingClientRect();
    return r.width>0&&r.height>0;
  }
  /* By id, one at a time. dlgTop runs on every key (a slide change, a
     letter typed in a box), and a selector list misses the browser's id
     fast path: querySelectorAll(DLG_KEYED) would walk every element on the
     page, a notebook's thousands included. One id at a time is a lookup
     each; sorted back into document order it is the same list, so the last
     shown is still the one on top. */
  var DLG_IDS=DLG_KEYED.split(',');
  function dlgTop(){
    var list=[];
    DLG_IDS.forEach(function(sel){
      [].push.apply(list,document.querySelectorAll(sel));});
    list.sort(function(a,b){
      return (a.compareDocumentPosition(b)
        &Node.DOCUMENT_POSITION_FOLLOWING)?-1:1;});
    list=list.filter(dlgShown);
    return list.length?list[list.length-1]:null;
  }
  /* every dialog that is up, shut by its own Cancel or its × */
  function dlgsShut(){
    var d,n=0;
    while((d=escDlgUp()||dlgTop())&&n++<9){
      var x=d.querySelector('.aa-head .dc-icon,.eq-head .dc-icon,'
        +'[id$="-close"],[id$="-cancel"]');
      if(x) x.click();
      if(!d.isConnected||d.hidden) continue;
      if(d.id==='chart-data') d.remove(); else d.hidden=true;
    }
  }
  function dlgButton(d,which){
    var sel=which==='verb'?'.primary'
      :'[id$="-cancel"],[id$="-close"],[data-dlg-cancel]';
    var hit=null;
    [].slice.call(d.querySelectorAll(sel)).forEach(function(b){
      if(b.tagName==='BUTTON'&&dlgShown(b)&&!b.disabled&&!hit) hit=b;});
    return hit;
  }
  /* a dialog comes up with the focus in it: its first field, else its
     verb, else the box -- so Tab walks the dialog, not the ribbon behind */
  function dlgFocus(d){
    if(!d||d.contains(document.activeElement)) return;
    var f=null;
    [].slice.call(d.querySelectorAll('input,textarea,select'))
      .forEach(function(x){
        if(!f&&dlgShown(x)&&!x.disabled&&x.type!=='hidden') f=x;});
    f=f||dlgButton(d,'verb')||dlgButton(d,'cancel');
    if(!f){if(!d.hasAttribute('tabindex')) d.tabIndex=-1;f=d;}
    try{f.focus({preventScroll:true});}catch(e){}
  }
  /* ---- A key pressed in the dialog stops at the page -------------------
     A key aimed past a dialog is stopped (above), but a key pressed on the
     dialog itself would go on to the editor's shortcuts, which stand down
     only for a field. (File size opens with the focus on Done, where
     Delete would delete the picture selected behind the shade, the arrows
     would move it, PageDown change the slide, Ctrl+D duplicate it and
     Ctrl+Z undo.) So the key is noted on its way down (window, in capture)
     and stopped on its way up at the body, after the dialog's own
     listeners have had the key and before the document's and the window's.
     Tab, a button's Space and Enter and a list's arrows are still the
     dialog's, and nothing behind the shade hears them. A field that is
     typed in keeps what it had: the editor's shortcuts already stand down
     for one, and Ctrl+Z there is the field's own. A tick box, a radio
     button and a slider are not typed in, and count as buttons.
     Ctrl+S is still taken from the browser, whose "Save page as" would
     open over the dialog (as it is taken while presenting), and saves
     nothing. An Alt chord has no meaning on a button, and two of them are
     heard in capture on the document, before any button (Alt+Q, the
     command search; Ctrl+Alt+M, a comment): those stop at the window. */
  var dlgKeyHeld=null;
  /* Is this key a dialog's own, noted on its way down to be stopped at the
     body? For a listener that hears keys in capture on the document, which
     is before the dialog's button hears the key and before the body stops
     it: such a listener acts behind the shade unless it asks. Starboard's
     Space and Home (57i sbKey) is the one such listener that is always
     there and answers a plain key wherever it was pressed; the others are
     a surface's own, there while the surface is open, an Escape, or an Alt
     chord, which stops at the window below. */
  function dlgOwnKey(e){return dlgKeyHeld===e;}
  /* a field inside a dialog with a Cancel of its own (a name typed in
     place) takes Escape for that, and the dialog stays */
  function dlgOwnEsc(t){
    if(!t||!t.closest||!t.closest('[data-own-esc]')) return false;
    t.dispatchEvent(new Event('jv-esc'));
    return true;
  }
  function dlgField(t){
    var tag=t&&t.tagName;
    if(tag==='TEXTAREA'||tag==='SELECT') return true;
    if(tag==='INPUT')
      return !/^(checkbox|radio|button|submit|reset|range|color|file|image)$/i
        .test(t.type||'');
    return !!(t&&t.isContentEditable);
  }
  /* a window keeps its top where it was as its rows come and go (app.js).
     One made after the page was is told of here, so escDlgUp looks again. */
  function dlgStill(d){
    escDlgs=null;
    if(APP.winStill) APP.winStill(d,d.querySelector('.aa-box'));}
  function dlgKeysBoot(){
    $$('.aa-dlg').forEach(dlgStill);
    if(typeof MutationObserver==='function'){
      [].slice.call(document.querySelectorAll(DLG_KEYED)).forEach(function(d){
        new MutationObserver(function(){
          if(dlgShown(d)) dlgFocus(d);
        }).observe(d,{attributes:true,attributeFilter:['hidden']});
      });
    }
    document.body.addEventListener('keydown',function(e){
      if(dlgKeyHeld!==e) return;
      dlgKeyHeld=null;
      e.stopPropagation();
      if((e.ctrlKey||e.metaKey)&&!e.altKey&&(e.key==='s'||e.key==='S'))
        e.preventDefault();
    });
    window.addEventListener('keydown',function(e){
      dlgKeyHeld=null;
      var ask=$('#ask-dlg');
      if(ask&&dlgShown(ask)) return;
      var d=dlgTop(); if(!d) return;
      var t=e.target,inside=d.contains(t);
      /* the chart's numbers are a popover beside the canvas, not a
         shade over it: only keys typed in it are its own */
      if(!inside&&d.id==='chart-data') return;
      /* a menu opened from inside the dialog answers its own keys */
      if(!inside&&t&&t.closest&&t.closest('.dc-menu,.sh-menu'))
        return;
      if(e.key==='Escape'){
        var c=dlgButton(d,'cancel');
        e.preventDefault();e.stopImmediatePropagation();
        if(inside&&dlgOwnEsc(t)) return;
        if(c) c.click();
        else if(d.id==='chart-data') d.remove();
        else d.hidden=true;
        return;
      }
      if(e.key==='Enter'&&!e.shiftKey&&!e.altKey&&!e.isComposing){
        var tag=t&&t.tagName;
        var own=inside&&(tag==='BUTTON'||tag==='A'||tag==='SELECT'
          ||tag==='SUMMARY'||(t.isContentEditable)
          ||(tag==='TEXTAREA'&&!(e.ctrlKey||e.metaKey))
          /* a grid moves down a column on Enter, as a sheet does; Ctrl+Enter
             is still the verb */
          ||(!(e.ctrlKey||e.metaKey)&&t.closest
            &&t.closest('[data-own-enter]')));
        if(own){
          /* the button's own press, and no shortcut of the editor's */
          if(!dlgField(t)) dlgKeyHeld=e;
          return;
        }
        var v=dlgButton(d,'verb');
        e.preventDefault();e.stopImmediatePropagation();
        if(v) v.click();
        return;
      }
      if(!inside){e.stopImmediatePropagation();return;}
      /* (a field's, but for Quick note and Go to note, which would open
         behind the dialog) */
      if(dlgField(t)&&!(e.altKey&&e.shiftKey&&/^Key[NO]$/.test(e.code)))
        return;
      if(e.altKey){e.stopImmediatePropagation();return;}
      dlgKeyHeld=e;
    },true);
    /* ...and what the clipboard keys bring. Ctrl+V is two events: the key,
       stopped above, and the browser's own `paste`, which the editor hears
       on the document and answers by pasting onto the slide, behind the
       shade. A paste, a copy or a cut that is not in a field of the dialog
       stops at the window; a field's is the field's, and selected text in
       a dialog still copies, which is the browser's own doing. The
       question (#ask-dlg) is the same. */
    ['paste','copy','cut'].forEach(function(kind){
      window.addEventListener(kind,function(e){
        var t=e.target,ask=$('#ask-dlg');
        if(ask&&dlgShown(ask)){
          if((ask.contains(t)&&!dlgField(t))||t===document.body)
            e.stopImmediatePropagation();
          return;
        }
        var d=dlgTop(); if(!d) return;
        var inside=d.contains(t);
        if(!inside&&d.id==='chart-data') return;
        if(!inside&&t&&t.closest&&t.closest('.dc-menu,.sh-menu'))
          return;
        if(inside&&dlgField(t)) return;
        e.stopImmediatePropagation();
      },true);
    });
  }
  /* every saved deck, with the one on screen as it is now. The other decks
     go by reference: they are not being edited, the request body is
     serialised the moment it is sent, and the list becomes projectPres on
     success (which is what they already are), so deep-copying every deck
     in the project on every autosave would buy nothing. A notebook's own
     decks are not among them: they come back with the notebook, and written
     here as well each would be listed twice at the next visit. One becomes
     the project's when it is saved, moved or renamed (nbAdopt). The deck on
     screen is copied: it goes on changing while the request is out.
     A new deck nobody has edited is not one of them. New presentation, a
     template, New poster and New custom view put a deck on screen that
     saves only once it is edited, but every write carried the deck on
     screen, so the 20-second consolidation left from the deck before
     would put an empty "presentation" in the project file. Such a deck
     (deckFresh) is left out unless a deliberate Save (`asked`) wants it
     there; one the project already holds still goes in as it is. */
  function mergedPresentations(asked){
    var out=projectPres.filter(function(p){return p.name!==pres.name;});
    if(asked||!deckFresh()){var cp=deep(pres);delete cp.origin;out.push(cp);}
    /* the collections edited outside their own tab, as they are now */
    return cpsColsInto(out);
  }
  function deckSaveSig(p){
    try{
      var c=deep(p);delete c.origin;return JSON.stringify(c);
    }catch(e){return null;}
  }
  /* what a save was sent with, to ask on its return whether the deck on
     screen is still that deck (see deckGen, 10-decks.js) */
  function deckGenSig(){return {deck:pres,gen:deckGen};}
  function stillSaved(name,sig){
    return !!sig&&!!pres&&sig.deck===pres&&pres.name===name
      &&sig.gen===deckGen;
  }
  /* ---- The idle consolidation sends only what the file lacks ----------
     Twenty seconds after the last edit the project file is made
     self-contained again (scheduleAutosave). Re-embedding every deck in
     the project, with every figure each one shows, would freeze the page
     and send a very large request after every pause. The server keeps a
     deck's stored copies when a write leaves them out
     (state._keep_embedded), so a deck goes lean unless what the file holds
     for it may differ from what this window would write:
       - it was changed since its last self-contained write, or
       - it shows a copy the file does not hold, or holds another of
         (a figure refreshed in another deck, a new placement), or
       - it shows a figure an open notebook could give that has no
         kept copy yet (the capture embedAssets makes), or
       - it shows a live link whose notebook was read again since
         (embLooked), or
       - it plays a clip the file does not hold.
     A deliberate Save still writes every deck whole. */
  function embRefsOf(p){
    var refs=isColPres(p)?colRefsOf(p):[];
    (p.slides||[]).concat(lecSlides(p)).forEach(function(s){
      (s.annots||[]).forEach(function(a){
        if(!a) return;
        if(a.k==='cell'&&a.ref) refs.push(a.ref);
        else if(a.k==='flip') flipFrames(a).forEach(function(f){
          if(f&&f.ref) refs.push(f.ref);});
      });
    });
    return refs;
  }
  /* would embedAssets write this ref differently from what the file
     holds for the deck? The same choices embedAssets makes, without the
     clone and re-serialisation that make it expensive: a figure an open
     notebook can give is written with that card's title and kind, the
     kept copy's body (the notebook's, for a live link or no copy yet)
     and the code facet when the card has one (kept first, then the
     notebook's); any other is written as the copy this session holds. The
     presentation it is in is the one in `pres` (embNeedsSend). */
  function embDiffers(ref,h){
    var it=resolveRef(ref),e=embFor(ref);
    if(embLacks(ref)) return false;
    if(it&&!it.emb){
      if(!e||!h||(refIsLive(ref)&&!embLooked[embLiveKey(ref)])) return true;
      if(h.html!==e.html||(h.title||'')!==(it.title||'')
         ||(h.kind||'')!==(it.kind||'')) return true;
      if(!it.hasCode) return !!h.code;
      return !h.code||(!!e.code&&h.code!==e.code);
    }
    if(!e||!e.html) return false;   /* nothing this window could write */
    return !h||h.html!==e.html||(h.code||'')!==(e.code||'')
      ||(h.title||'')!==(e.title||'')||(h.kind||'')!==(e.kind||'');
  }
  /* a version whose own copy is not in this window shows the cell's
     (embKeyRaw), and that one is not written in its place */
  function embLacks(ref){
    return !!refVer(ref)&&!EMBED[ref]&&!refIsLive(ref);
  }
  function embNeedsSend(p){
    if(!p||!p.name||p.kind==='view') return false;
    if((embDirtyAt[p.name]||0)>(embSentAt[p.name]||0)) return true;
    var held=embHeld[p.name]||{},heldC=embHeldClips[p.name]||{};
    if(withDeck(p,function(){
      return embRefsOf(p).some(function(r){return embDiffers(r,held[r]);});
    })) return true;
    var clip=false;
    (p.slides||[]).forEach(function(s){
      (s.annots||[]).forEach(function(a){
        if(a&&a.k==='video'&&a.vkey&&!heldC[a.vkey]
           &&(mediaStore()[a.vkey]||{}).src) clip=true;
      });
      var nk=s.narr&&s.narr.vkey;
      if(nk&&!heldC[nk]&&(mediaStore()[nk]||{}).src) clip=true;
    });
    return clip;
  }
  /* a deck the file now holds as sent: what the next consolidation
     compares against. `g` is deckGen when the body was built; a deck
     that went out with no copies at all left the stored ones in place
     (state._keep_embedded), so what is held is unchanged. */
  function embNoteHeld(p,g){
    if(!p||!p.name) return;
    if(g!=null) embSentAt[p.name]=g;
    if(p.emb&&typeof p.emb==='object'){
      var h={};
      Object.keys(p.emb).forEach(function(r){
        var e=p.emb[r]; if(e&&e.html) h[r]=e;});
      embHeld[p.name]=h;
      embWasDone(Object.keys(h));
    }
    if(p.media&&typeof p.media==='object'){
      var c={};
      Object.keys(p.media).forEach(function(k){c[k]=1;});
      embHeldClips[p.name]=c;
    }
  }
  /* the file has the new copy of a figure in every presentation that shows
     it: what it took the place of is nobody's any more (embWas) */
  function embWasDone(keys){
    var any=false;
    keys.forEach(function(k){
      var e=EMBED[k];
      if(!e||!e.was||!Object.keys(embHeld).every(function(nm){
        var h=embHeld[nm][k];return !h||embIs(e,h);})) return;
      delete e.was;any=true;
    });
    if(any) embSaveSoon();
  }
  function shallowDeck(p){return Object.assign({},p);}
  /* test hooks: the 20-second consolidation, now, and where the copies
     stand (tests/test_lean_boot_in_the_browser.py) */
  window.SemDeckConsolidate=function(){return saveToProject(true,true);};
  window.SemDeckEmbState=function(){
    return {lazy:embLazy,loaded:embLoaded,syncFetches:embSyncN,
      keys:Object.keys(EMBED).sort(),weak:Object.keys(embWeak).sort(),
      held:JSON.parse(JSON.stringify(embHeld)),
      needs:embLoaded?allSaved().filter(embNeedsSend)
        .map(function(p){return p.name;}):null};
  };
  /* strip "stem::" when only one notebook is open, so decks saved from a
     single tab stay compatible with sidecars and --embed-deck. The copies
     are in already (embedAssets): each is looked up by the figure's whole
     ref, as the slide on screen does */
  function plainIfSingle(list){
    if(APP.order.length!==1) return list;
    var pfx=APP.order[0]+'::';
    function strip(a){
      return (a&&String(a).indexOf(pfx)===0)
        ?String(a).slice(pfx.length):a;
    }
    return list.map(function(p){
      /* (the copies are megabytes: carried, not copied) */
      var emb=p.emb,media=p.media,c=Object.assign({},p);
      delete c.emb;delete c.media;c=deep(c);
      if(emb&&typeof emb==='object'){
        c.emb={};
        Object.keys(emb).forEach(function(k){c.emb[strip(k)]=emb[k];});
      }
      if(media) c.media=media;
      c.slides=(c.slides||[]).map(function(s){
        s.panes=(s.panes||[]).map(strip);
        (s.annots||[]).forEach(function(a){
          if(a.k==='cell'&&a.ref) a.ref=strip(a.ref);
          /* a flip book's frames are refs too, and they were already
             being stripped nowhere -- see the same omission normPres
             had to fix (10-decks.js:262) */
          if(a.k==='flip'&&Array.isArray(a.frames))
            a.frames.forEach(function(f){
              if(f&&f.ref) f.ref=strip(f.ref);});
        });
        if(Array.isArray(s.hidden)) s.hidden=s.hidden.map(strip);
        return s;});
      /* Liveness is keyed by ref, so it has to be stripped with the refs
         and with `emb`; leaving `live` namespaced would make the two halves
         of every single-notebook .junoview.html disagree about the same
         figure, and refIsLive would answer "kept" for a ref the author had
         explicitly made live. */
      if(c.live&&typeof c.live==='object'){
        var lv={};
        Object.keys(c.live).forEach(function(k){
          if(c.live[k]) lv[strip(k)]=1;});
        c.live=lv;
      }
      return c;});
  }
  function requireName(){
    if(pres.name) return true;
    toast('Give the presentation a name first');
    var ni=$('#pres-name');ni.hidden=false;ni.focus();
    return false;
  }
  /* ---------- app mode: save to project + autosave ---------- */
  function projectSaved(next,silent,conflict,savedName,savedSig){
    /* The request wrote the click-time copy. If the user typed or renamed
       while it was in flight, that newer live deck is still a draft: do
       not delete its pending browser copy, report it as saved, or replace
       projectPres with the stale request. The last point matters on a
       rename: doing so resurrects the old name beside the live new one. */
    /* A new deck that was never edited is not sent (mergedPresentations).
       The file does not hold it, so this save says nothing about it: it
       must not mark it saved and stamp it, or the readout would say
       "autosaved to project" of a deck the file never had. The list sent
       is still what the file holds now. */
    var sent=(next||[]).some(function(p){return p&&p.name===savedName;});
    var still=stillSaved(savedName,savedSig);
    var exact=sent&&still;
    /* before the draft goes: the other windows take what was saved, not
       the last draft they were told of, which may be some words older */
    if(sent&&typeof winPost==='function')
      winPost({t:'saved',name:savedName,rev:projectRev,
        json:exact?JSON.stringify(savedDeck(next,savedName)):''});
    /* whether the deck sent is still the one on screen (edited or renamed
       since). Another deck on screen has a state of its own, which this
       save must not stamp, or it would mark that deck a draft, write a
       draft of it, and stamp its readout with a save of the deck left. The
       one sent was left owed (deckLeaving) and is written from its own
       draft. */
    var here=sent&&!!savedSig&&savedSig.deck===pres;
    if(exact){
      projectPres=next;
      cancelDraftWrite();
      draftDel(savedName||'untitled');
      source='saved';
    } else if(here){
      source='draft';scheduleDraftWrite();
    } else if(!sent&&still) projectPres=next;
    cpsColsSaved(next);   /* the collections it carried are no longer owed */
    if(here){
      saveStamp=new Date();saveKind=silent?'auto':'manual';
      saveWhere='project';
    }
    if(sent) deckMetaSet(savedName,{saved:Date.now(),home:'project'});
    status();renderPresRow(conflict?undefined:'save');
    if(conflict){
      renderPresTabs();
      if(typeof conflict==='string')
        toast('“'+savedName+'” was changed in another window too. That '
          +'version is kept as “'+conflict+'”',12000);
      else docToastOnce('Saved, with the changes another window made to your '
        +'other files');
    } else if(!silent){
      toast('Saved');
    }
    return true;
  }
  /* ---- A write to the project file that failed ----
     Why, in words ('' while they land). The app may be closed, or started
     again (this page holds the last run's key); anything else is the
     server's own sentence. The readout says it, one message does, and the
     write is asked for again until it lands. */
  var projWhy='',projAgainT=null;
  function projLanded(){
    clearTimeout(projAgainT);projAgainT=null;
    if(projWhy){projWhy='';status();}
  }
  function projFailed(e,silent,again){
    var st=e&&e.status,first=!projWhy;
    projWhy=st===403?'Junoview was started again. Carry on in the window it '
        +'opened: your changes are there'
      :st?String((e&&e.message)||e)
      :'Junoview is not running. Start it again to save: your changes are '
        +'kept in this browser';
    if(!silent||first) toast('Not saved. '+projWhy,9000);
    clearTimeout(projAgainT);projAgainT=null;
    if(again&&st!==403) projAgainT=setTimeout(function(){
      projAgainT=null;again();},15000);
    status();
  }
  /* ---- Two windows, one presentation ----
     The file's version of the presentation being saved, when something
     this window has not seen changed it since: another browser, a synced
     folder, a git pull. projKeep puts it beside this window's; null when
     there is nothing to keep. Windows of one browser tell each other what they saved (projSeen). */
  var projSeen={},projLater={};
  function projNew(data,name,rev){
    return (+(data.changed||{})[name]||0)>Math.max(rev,projSeen[name]||0);
  }
  function projSame(a,b){
    if(!a||!b) return false;
    a=normPres(deep(a));
    return deckSaveSig(a)
      ===deckSaveSig(refsLike(normPres(deep(b)),a,true));
  }
  /* `t` kept in `list` under a name of its own, which is returned: "X
     (other window)", then "(other window 2)". The same version is kept
     once, and one that only adds to a kept version takes its place, or two
     windows typing at once would keep a copy of every save. */
  function projKeep(list,t){
    var base=t.name.replace(/ \(other window(?: \d+)?\)$/,'');
    for(var n=1;;n++){
      var c=Object.assign({},t,
        {name:base+' (other window'+(n>1?' '+n:'')+')'});
      var had=savedDeck(list,c.name);
      if(had&&projSame(had,c)) return c.name;
      var used=(pres&&pres.name===c.name)||loadDraft(c.name);
      var np=had&&!used&&normPres(deep(had));
      if(np&&projAdds(np,refsLike(normPres(deep(c)),np,true))){
        list[list.indexOf(had)]=c;return c.name;
      }
      if(!had&&!used&&!savedDeck(projectPres,c.name)){
        list.push(c);return c.name;
      }
    }
  }
  /* PURE. `b` holds all that `a` does, with nothing taken out or changed:
     words typed into a text, things added to a list */
  function projAdds(a,b){
    if(a===b) return true;
    if(typeof a==='string'&&typeof b==='string'){
      var i=0,j=0;
      while(i<a.length&&a[i]===b[i]) i++;
      while(j<a.length-i&&a[a.length-1-j]===b[b.length-1-j]) j++;
      return i+j===a.length&&b.length>=a.length;
    }
    if(!a||!b||typeof a!=='object'||typeof b!=='object'
       ||Array.isArray(a)!==Array.isArray(b)) return false;
    if(!Array.isArray(a)) return Object.keys(a).every(function(k){
      return k in b&&projAdds(a[k],b[k]);});
    var at=0;
    return a.every(function(x){
      while(at<b.length&&!projAdds(x,b[at])) at++;
      return at++<b.length;
    });
  }
  function projClash(data,name,rev,mine){
    var t=savedDeck(data.presentations,name);
    if(!t||!projNew(data,name,rev)||projSame(t,mine)
       /* written again by another window, and nothing in it changed */
       ||projSame(t,savedDeck(projectPres,name))) return null;
    return t;
  }
  /* The file's list is what this window knows, and writes, from now on.
     `mine` are the names this window is writing itself. The presentation
     on screen, or one with a draft, that changed in the file too: shown as
     the file has it when it is unedited here, else the file's version
     waits in projLater to be kept beside this window's when that is
     written, which no refusal will ask for again. */
  function projMeet(data,list,rev,mine){
    var had=projectPres,again=false;
    var keep=had.filter(function(p){return p&&mine[p.name];});
    projectPres=projAsKnown(list).filter(function(p){
      return !mine[p.name];}).concat(keep);
    (list||[]).forEach(function(t){
      if(!t||mine[t.name]||!projNew(data,t.name,rev)) return;
      var open=!!pres&&pres.name===t.name;
      var here=open?pres:loadDraft(t.name),was=savedDeck(had,t.name);
      if(!here||projSame(here,t)||projSame(t,was)) return;
      if(projSame(here,was)){
        draftDel(t.name);
        if(open) again=true;
      } else projLater[t.name]=normPres(deep(t));
    });
    if(again) winReload();
  }
  /* the file's list as this window keeps it: normalised, the kept copies
     in the store (projectPres holds no `emb`). A figure updated here that
     the file does not have yet stays as it is here */
  function projAsKnown(list){
    return (list||[]).filter(Boolean).map(function(p){
      return normPres(deep(p),null,{older:1});});
  }
  function savedDeck(list,name){
    return list.filter(function(p){return p&&p.name===name;})[0];
  }
  /* One write at a time. Two in flight carry the same revision, so the
     second comes back a conflict: this window colliding with itself, which
     it would put down to another window. What is asked for while one is out
     waits for it and then writes what is on screen, and several such asks
     become one: a Save if any was pressed, the consolidation if any asked
     for it. */
  var projSaving=null,projSaveNext=null;
  /* `op` is the write that is out, until it is over: one whose answer could
     not be dealt with is over as well, or nothing would be saved again */
  function projWriting(op){
    function over(){if(projSaving===op) projSaving=null;}
    projSaving=op;
    op.then(over,over);
  }
  function saveToProject(silent,embed){
    if(projSaving){
      if(!projSaveNext){
        var nx=projSaveNext={silent:true,embed:false,p:null};
        var go=function(){
          projSaveNext=null;return saveToProject(nx.silent,nx.embed);};
        nx.p=projSaving.then(go,go);
      }
      if(embed) projSaveNext.embed=true;
      if(!silent) projSaveNext.silent=false;
      return projSaveNext.p;
    }
    flushTextEdits();   /* the words still in the DOM are part of the save */
    /* Mint slide ids before both payloads are frozen. History and the
       successful file must describe the same bytes, not adjacent states. */
    var savedHist=!silent?histCapture():null;
    var savedName=pres.name||'untitled',savedSig=deckGenSig();
    var merged=mergedPresentations(!silent);   /* Save keeps a new deck */
    var later=projLater[savedName],kept='';
    if(later&&!projSame(later,pres)&&savedDeck(merged,savedName)){
      merged=merged.slice();
      kept=projKeep(merged,later);
    }
    /* a deliberate Save writes the self-contained form (figures inside)
       into junoview_project.json; the every-second autosave stays refs-
       only so editing does not rewrite megabytes to a synced disk each
       keystroke. `projectPres` keeps the lean copy either way -- the
       copies ride on shallow copies of the decks, never on `merged`.
       `embed` is the idle consolidation from scheduleAutosave: silent,
       but self-contained, so the file does not sit refs-only between a
       manual Save and the next one -- and only for the decks whose
       copies the file may not hold (embNeedsSend). */
    var body=merged,whole=[];
    /* the idle consolidation is built and sent in slices
       (consolidateSliced, projSendSliced); every other save is not */
    var sliced=!!(silent&&embed&&embEnsure());
    if(!silent) body=embedAssets(whole=merged.map(shallowDeck),{project:1});
    /* the copies could not be fetched: embedAssets left them lean */
    if(!embLoaded) whole=[];
    /* a consolidation with no copies owed and nothing asked to be saved
       since the last write that landed has nothing to write */
    if(silent&&embed&&!sliced&&projAsked===projAnswered)
      return Promise.resolve(true);
    var sentGen=deckGen,asked=projAsked;
    /* (autosave off: only a press on Save writes) */
    var again=silent?function(){
      if(autosaveOn&&autoSecs&&saveTarget==='project') autoSaveNow();}:null;
    function landed(j){
      if(j&&typeof j.rev==='number') projectRev=j.rev;
      projAnswered=asked;projLanded();
      whole.forEach(function(p){embNoteHeld(p,sentGen);});
      delete projLater[savedName];
      return projectSaved(merged,silent,kept,savedName,savedSig);
    }
    function refused(e){
      /* Another window got there first. This payload is every presentation
         the tab knows about, so without a revision the loser of the race
         would erase the winner's work: a deck created in one window would
         vanish when the other typed a character. So take their list, keep
         the one deck this window is actually editing, and write that. */
      if(e&&e.status===409&&e.data&&Array.isArray(e.data.presentations)){
        /* Reconcile the frozen request, not whichever deck/name happens
           to be live when the 409 arrives. A rename while the request
           is in flight must not make `mine` vanish from the retry. */
        var clash=projClash(e.data,savedName,projectRev,pres);
        /* unedited here: the file's stands, and is shown */
        if(clash&&projSame(savedDeck(merged,savedName),
           savedDeck(projectPres,savedName))){
          projMeet(e.data,e.data.presentations,projectRev,{});
          projectRev=e.data.rev;
          projAnswered=asked;projLanded();
          status();renderPresRow();
          return true;
        }
        var theirs=e.data.presentations.filter(function(p){
          return !p||p.name!==savedName;});
        var mine=merged.filter(function(p){
          return p&&p.name===savedName;});
        /* the version waiting from an earlier meeting goes too */
        if(kept) kept=projKeep(theirs,later);
        if(clash) kept=projKeep(theirs,clash);
        var own={};own[savedName]=1;
        projMeet(e.data,theirs,projectRev,own);
        projectRev=e.data.rev;
        var reconciled=theirs.concat(mine);
        return APP.api('/api/save',
          {presentations:reconciled,rev:projectRev})
          .then(function(j2){
            if(j2&&typeof j2.rev==='number') projectRev=j2.rev;
            projAnswered=asked;projLanded();
            delete projLater[savedName];
            /* their copies are the file's now; this deck's went lean
               and stays owed to the next consolidation */
            theirs.forEach(function(p){embNoteHeld(p,null);});
            return projectSaved(projAsKnown(reconciled),silent,
              kept||true,savedName,savedSig);
          }).catch(function(e2){
            projFailed(e2,silent,again);
            return false;
          });
      }
      projFailed(e,silent,again);
      return false;
    }
    var op;
    if(sliced){
      op=consolidateSliced(merged).then(function(b){
        /* a Save pressed meanwhile writes every copy itself, and newer */
        if(projSaveNext&&!projSaveNext.silent) return true;
        body=b.body;whole=embLoaded?b.whole:[];
        if(!whole.length&&asked===projAnswered) return true;
        return projSendSliced(body).then(landed).catch(refused);
      },function(){return false;});
    } else {
      op=APP.api('/api/save',{presentations:body,rev:projectRev})
        .then(landed).catch(refused);
    }
    /* Enqueued immediately but gated on op=true: a rename after this
       click waits behind the saved snapshot and migrates it as one unit. */
    if(savedHist) snapTake('saved',savedHist,op);
    if(typeof vsSaveSeen==='function') vsSaveSeen(op);   /* no older version is moved across a save */
    projWriting(op);
    return op;
  }
  /* ---- The idle consolidation in slices ---------------------------------
     Twenty seconds after the last edit the project file is made
     self-contained again. As one task (every owed deck's copies embedded,
     the whole body stringified, and fetch() encoding the string) it would
     block the page for a noticeable time at a moment nobody chose. So each
     owed deck is embedded in a task of its own, at idle (until nothing
     more is owed, four passes at most: embedding one deck can refresh a
     copy another shows); then the body is turned into bytes a piece at a
     time (a deck's own fields, then each of its copies), about 25 ms of
     work per task, and fetch() is handed the finished Blob. The request is
     the same JSON (the order of a deck's keys aside). The lean autosave and
     a deliberate Save are not sliced: the one is small, the other is asked
     for. */
  function idleSoon(fn){
    if(typeof requestIdleCallback==='function')
      requestIdleCallback(fn,{timeout:1000});
    else setTimeout(fn,0);
  }
  function consolidateSliced(merged){
    var body=merged.slice(),whole=[],pass=0,queue=[];
    return new Promise(function(res,rej){
      function step(){
        try{
          if(!queue.length){
            if(pass>=4){res({body:body,whole:whole});return;}
            pass++;
            body.forEach(function(p,i){
              if(whole.indexOf(p)<0&&embNeedsSend(p)) queue.push(i);});
            if(!queue.length){res({body:body,whole:whole});return;}
          }
          var i=queue.shift(),c=shallowDeck(body[i]);
          body[i]=c;embedAssets([c],{project:1});whole.push(c);
        }catch(e){rej(e);return;}
        idleSoon(step);
      }
      step();
    });
  }
  /* a deck's JSON as pieces: its own fields at once, then each copy it
     carries (emb, media) on its own -- the copies are the megabytes */
  function deckJsonJobs(p){
    var big=['emb','media'].filter(function(k){
      return p[k]&&typeof p[k]==='object';});
    if(!big.length) return [function(){return JSON.stringify(p);}];
    var lean={};
    Object.keys(p).forEach(function(k){if(big.indexOf(k)<0) lean[k]=p[k];});
    var n=Object.keys(lean).filter(function(k){
      return lean[k]!==undefined&&typeof lean[k]!=='function';}).length;
    /* the deck's own fields, open; its closing brace goes last */
    var own='';
    var jobs=[function(){own=JSON.stringify(lean);return own.slice(0,-1);}];
    big.forEach(function(k,b){
      jobs.push(((n||b)?',':'')+JSON.stringify(k)+':{');
      var first=true;
      Object.keys(p[k]).forEach(function(r){
        var v=p[k][r];
        if(v===undefined||typeof v==='function') return;
        var lead=first?'':',';first=false;
        jobs.push(function(){return lead+JSON.stringify(r)+':'+JSON.stringify(v);});
      });
      jobs.push('}');
    });
    jobs.push(function(){return own.slice(-1);});
    return jobs;
  }
  function projSendSliced(list){
    var enc=new TextEncoder(),parts=[],jobs=['{"presentations":['];
    list.forEach(function(p,k){
      if(k) jobs.push(',');
      jobs.push.apply(jobs,deckJsonJobs(p));
    });
    return new Promise(function(res,rej){
      var i=0;
      (function step(){
        var t0=performance.now();
        try{
          while(i<jobs.length){
            var j=jobs[i++];
            parts.push(enc.encode(typeof j==='function'?j():j));
            if(performance.now()-t0>25) break;
          }
        }catch(e){rej(e);return;}
        if(i<jobs.length){idleSoon(step);return;}
        /* the revision as it is when the body goes, as it always was */
        parts.push(enc.encode('],"rev":'+JSON.stringify(projectRev)+'}'));
        res(APP.api('/api/save',new Blob(parts,{type:'application/json'})));
      })();
    });
  }
  /* one conflict notice per settling period: the autosave retries every
     1.2s, and a notice per retry would be a strobe */
  var conflictT=null;
  function docToastOnce(msg){
    if(conflictT) return;
    toast(msg,7000);
    conflictT=setTimeout(function(){conflictT=null;},8000);
  }
  /* ---------- Where this presentation is saved -----------------------
     'project' (app mode: junoview_project.json), 'browser' (this browser,
     the default everywhere else) or 'file' (a .junoview file you pick).
     A picked file is remembered: the FileSystemFileHandle is stored in
     IndexedDB, so the next visit saves straight back to the same place
     without asking again (the browser only re-asks for permission). */
  var TGKEY='semopts:'+SCOPE+':savetarget';
  var HKEY='deck:'+SCOPE;
  /* The default folder. One directory handle, remembered like the file
     handle beside it, from which Junoview mints its own file the first
     time it needs one, so "save on this computer" is the default rather
     than a dialog to answer. Its name is kept in localStorage as well,
     because the menu has to say which folder before IndexedDB has
     answered. */
  var DKEY='deckdir:'+SCOPE;
  var DNKEY='semopts:'+SCOPE+':savedirname';
  var canPickDir=!!window.showDirectoryPicker;
  var deckDir=null,deckDirName=lsGet(DNKEY)||'';
  var canPickFile=!!window.showSaveFilePicker;
  /* TGKEY is the default: where a deck saves when it has no home of its
     own yet. `saveTarget` is the deck on screen's, set from its own record
     on every switch (fileSync). */
  function defaultSaveTarget(){
    /* A remembered folder makes local the default when nobody has said
       otherwise. It is read here so the answer is the same before the
       folder's handle has come back as after; writing TGKEY when the
       handle came back would override an explicit "This browser", and
       every deck following the default would change home. */
    var t=lsGet(TGKEY)||(APP.mode==='app'?'project'
      :deckDirName?'file':'browser');
    if(t==='project'&&APP.mode!=='app') t='browser';
    if(t==='file'&&!canPickFile) t='browser';
    return t;
  }
  var saveTarget=defaultSaveTarget();
  var fileHandle=null,fileName='';
  /* ---- A file belongs to one presentation ------------------------------
     One remembered handle for every deck would write the next autosave of
     another deck into the first deck's file, and a deck too big for the
     draft store, kept only in that file, would be lost from it. So a
     handle is bound to the deck it was saved from or opened into
     (fileFor), and fileSync() makes fileHandle/fileName the current deck's
     whenever the deck changes, on every status(). A deck with no file of
     its own has none, and Save asks, or the folder mints one. The last
     binding is remembered (HKEY + HNKEY) so the next visit can offer the
     file back. */
  var HNKEY='semopts:'+SCOPE+':filefor';
  /* and every deck's own handle, under its own key, so a reload loses none
     of them; HKEY above is still the last one, whose deck the boot can
     reopen */
  var HKEYD=HKEY+'::';
  var fileFor='',fileHandles={};
  function bindFile(name,h){
    fileFor=name||'';
    if(fileHandles[fileFor]!==h) deckMetaSet(fileFor,{disk:null});
    fileHandles[fileFor]=h||null;
    fileHandle=h||null;fileName=h?(h.name||''):'';
    if(h){idbPut(HKEY,h).catch(function(){});lsSet(HNKEY,fileFor,true);}
    else {idbDel(HKEY).catch(function(){});lsDel(HNKEY);}
    /* this deck's own, and its record names the file */
    if(fileFor){
      if(h){
        idbPut(HKEYD+fileFor,h).catch(function(){});
        deckMetaSet(fileFor,{file:h.name||'',home:'file'});
      } else {
        idbDel(HKEYD+fileFor).catch(function(){});
        deckMetaSet(fileFor,{file:null});
      }
      /* the other windows keep the same one (57x winFileIn) */
      if(typeof winPost==='function')
        winPost({t:'file',name:fileFor,h:h||null});
    }
    /* a file bound by hand settles what the boot readout was waiting on,
       so "click to reopen" does not keep showing after a file has been
       opened and saved */
    if(fileWaits==='reopen') fileWaits='';
    if(fileReopen&&(!name||fileReopen.name===name)) fileReopen=null;
  }
  function fileSync(){
    var nm=(pres&&pres.name)||'';
    if(nm===fileFor) return;
    fileFor=nm;
    var h=fileHandles[nm]||null;
    fileHandle=h;fileName=h?(h.name||''):'';
    if(fileWaits!=='reopen') fileWaits='';
    /* The deck saves where it lives. One destination setting for every
       deck would make a deck kept here, following one kept in a file,
       begin asking for a file. */
    var home=deckHomeOf(nm);
    if(home!==saveTarget){
      saveTarget=home;
      if(typeof renderTargetBtn==='function') renderTargetBtn();
      if(typeof renderSaveBtn==='function') renderSaveBtn();
      if(typeof renderAutosaveItem==='function') renderAutosaveItem();
    }
  }
  /* a deck's home: the one it was given (a Save, a pick, a file opened
     into it, or the default when it was first kept), else the file it
     holds a handle to, else the home a new deck is given now
     (deckHomeNew), each only where this page can save there */
  function deckHomeOf(nm){
    var m=(nm&&deckMeta(nm).home)||'';
    if(m==='project'&&APP.mode!=='app') m='';
    if(m==='file'&&!canPickFile&&!fileHandles[nm]) m='';
    if(!m&&fileHandles[nm]) m='file';
    return m||deckHomeNew();
  }
  /* idb / idbPut / idbDel / idbGet live in 10-decks.js (the draft store
     needs them too); the 'handles' store is their default */
  function permOK(h){
    if(!h||!h.queryPermission) return Promise.resolve(!!h);
    return h.queryPermission({mode:'readwrite'})
      .then(function(s){return s==='granted';}).catch(function(){
        return false;});
  }
  /* reading needs less than writing — a handle whose write grant lapsed
     can often still be read, which is enough to restore what it holds */
  function permReadOK(h){
    if(!h||!h.queryPermission) return Promise.resolve(!!h);
    return h.queryPermission({mode:'read'})
      .then(function(s){return s==='granted';}).catch(function(){
        return false;});
  }
  /* ...and asked for, to read a file again (Refresh from source): no more
     than reading is asked for */
  function permReadAsk(h){
    if(!h) return Promise.resolve(false);
    return permReadOK(h).then(function(ok){
      if(ok||!h.requestPermission) return ok;
      return h.requestPermission({mode:'read'})
        .then(function(s){return s==='granted';})
        .catch(function(){return false;});
    });
  }
  function permAsk(h){
    if(!h) return Promise.resolve(false);
    return permOK(h).then(function(ok){
      if(ok||!h.requestPermission) return ok;
      return h.requestPermission({mode:'readwrite'})
        .then(function(s){return s==='granted';})
        .catch(function(){return false;});
    });
  }
  /* a file name this deck can be found by, from the deck's own name, or
     another deck's, by its name */
  function deckFileName(nm){
    var n=String((nm==null?pres.name:nm)||'presentation').trim()
      .replace(/[\\/:*?"<>|]+/g,'-').replace(/\s+/g,' ').slice(0,60);
    return (n?deviceSafe(n):'presentation')+'.junoview.html';
  }
  /* The name a deck's file takes in the default folder: its own, or with a
     number after it where that would write over another deck's file. Two
     names can come to one file name (a/b and a-b; Talk and talk on
     Windows; long names alike to the end), and a file already in the
     folder that this deck has not written may be anything. */
  function deckFileFree(dir,nm,fn0){
    var stem=fn0.replace(/\.junoview\.html$/,''),used={};
    var all=deckMetaAll();
    Object.keys(all).concat(Object.keys(fileHandles)).forEach(function(n){
      if(n===nm) return;
      [(all[n]||{}).file,(fileHandles[n]||{}).name].forEach(function(f){
        if(f) used[String(f).toLowerCase()]=1;});
    });
    var own=String((all[nm]||{}).file||(fileHandles[nm]||{}).name||'')
      .toLowerCase();
    function at(k){
      var fn=stem+(k>1?' '+k:'')+'.junoview.html',low=fn.toLowerCase();
      if(used[low]) return at(k+1);
      if(low===own||k>99) return Promise.resolve(fn);
      return dir.getFileHandle(fn).then(function(h){
        return h.getFile?h.getFile():null;
      }).then(function(f){return f&&f.size?at(k+1):fn;},
        function(){return fn;});
    }
    return at(1);
  }
  function pickSaveFolder(){
    if(!canPickDir) return Promise.resolve(null);
    return window.showDirectoryPicker({mode:'readwrite',
      id:'junoview-decks'}).then(function(d){
      deckDir=d;deckDirName=d.name||'';
      lsSet(DNKEY,deckDirName);
      idbPut(DKEY,d).catch(function(){});
      if(typeof winPost==='function') winPost({t:'file',dir:d});
      if(typeof xtraOwe==='function') xtraOwe();
      return d;
    });
  }
  /* the file inside the default folder, made if it is not there yet.
     `silent` is an autosave, which has no user gesture behind it and
     so must never raise a permission prompt. */
  /* `nm`: the deck the file is for, named when it called. The permission
     answer comes back later, and by then the deck on screen may be another
     one, whose name would make the file and take its handle. */
  function folderFile(silent,nm){
    if(!deckDir) return Promise.resolve(null);
    nm=(nm==null)?pres.name:nm;
    /* A binder's own file goes into the binder's folder, not into the
       default folder beside everything else (folderHomeFile). */
    var bo=(typeof binderOwnOf==='function')?binderOwnOf(nm):'';
    if(bo&&typeof folderHomeFile==='function')
      return folderHomeFile(bo,nm,silent);
    var fn=deckFileName(nm);
    var may=false;
    return (silent?permOK(deckDir):permAsk(deckDir)).then(function(ok){
      may=ok;
      return ok?fileCameTake(nm):null;
    }).then(function(came){
      return came||(may?deckFileFree(deckDir,nm,fn):null);
    }).then(function(free){
      if(!free) return null;
      if(typeof free!=='string') return free;   /* the file it came from */
      fn=free;
      /* a file made here is marked: a save that then cannot fill it takes
         it away again (fileDropFresh) */
      var fresh=false;
      return deckDir.getFileHandle(fn).catch(function(){
        fresh=true;
        return deckDir.getFileHandle(fn,{create:true});
      }).then(function(h){
          if(fresh) h.__jvFresh=1;
          bindFileOf(nm,h);   /* this deck's file */
          if(pres&&pres.name===nm&&!fileName) fileName=fn;
          return h;
        }).catch(function(){return null;});
    });
  }
  /* Removes a file this page created but could not fill, so failed saves
     leave no empty .junoview.html files in the default folder. Only a
     file made by this page, and only while it is empty. The deck stops
     naming it. */
  function fileDropFresh(nm,h){
    if(!h||!h.__jvFresh||!deckDir) return Promise.resolve(false);
    return h.getFile().then(function(f){
      if(f.size) return false;
      return deckDir.removeEntry(h.name).then(function(){
        if(pres&&pres.name===nm&&fileHandle===h) bindFile(nm,null);
        else if(fileHandles[nm]===h){
          delete fileHandles[nm];
          idbDel(HKEYD+nm).catch(function(){});
          deckMetaSet(nm,{file:null});
        }
        return true;
      });
    }).catch(function(){return false;});
  }
  /* A deck that is not on screen takes its file without touching the
     on-screen deck's fileFor, fileHandle and fileName. */
  function bindFileOf(nm,h){
    if(pres&&pres.name===nm){bindFile(nm,h);return;}
    if(fileHandles[nm]!==h) deckMetaSet(nm,{disk:null});
    fileHandles[nm]=h;
    idbPut(HKEYD+nm,h).catch(function(){});
    deckMetaSet(nm,{file:h.name||'',home:'file'});
    if(typeof winPost==='function') winPost({t:'file',name:nm,h:h});
  }
  /* ---- A file changed elsewhere ----
     What was last read here from a presentation's file or written into
     it is noted with its other facts (deckMeta `disk`), as
     "time:size:sum of the text:when". Another computer on a shared drive
     or another browser can write the file in between, and a save would
     put older work over work nobody here has seen. So each save looks at
     the file first (fileElsewhere). A presentation with nothing noted is
     written as it is. */
  var fileOurs={};   /* the sums of the texts written or read here */
  function textSum(t){
    var h=2166136261,k,n=t.length;
    for(k=0;k<n;k++) h=Math.imul(h^t.charCodeAt(k),16777619);
    return (h>>>0).toString(36);
  }
  /* `at`: when the text was made */
  function fileNoted(nm,h,txt,at){
    if(!h||!h.getFile||typeof txt!=='string') return Promise.resolve();
    var sum=textSum(txt);
    fileOurs[sum]=1;
    return h.getFile().then(function(f){
      deckMetaSet(nm,{disk:[+f.lastModified||0,+f.size||0,sum,
        at||Date.now()].join(':')});
      /* on screen before its file was noted */
      if(pres&&pres.name===nm&&!editedDecks[nm]&&fileAsLeft(nm)){
        source='saved';status();}
    }).catch(function(){});
  }
  /* the deck on screen reads as changes (its browser copy is kept beside
     the file) and has none since its file was last read or written here */
  function fileAsLeft(nm){
    var note=String(deckMeta(nm).disk||'').split(':');
    return source==='draft'&&note.length>3&&!fileOwed[nm]
      &&deckHomeOf(nm)==='file'&&(+deckMeta(nm).edited||0)<=+note[3];
  }
  /* the copy here was changed without being edited (closedDeckEdit): its
     file has not had that */
  function fileStale(nm){
    var n=String(deckMeta(nm).disk||'').split(':');
    if(n.length>3) deckMetaSet(nm,{disk:n.slice(0,3).join(':')+':0'});
  }
  /* nothing changed here in `nm` since `at` */
  function fileUntouched(nm,at){
    if(fileOwed[nm]) return false;
    if(pres&&pres.name===nm&&source==='draft'&&editedDecks[nm]) return false;
    return (+deckMeta(nm).edited||0)<=at;
  }
  /* what somebody else has put in `nm`'s file since it was noted:
     {d: the presentation, hist: the versions it carries, t: the text,
     at: when it was noted}, or null when the file is as it was left (or
     holds no presentation) */
  function fileTheirs(nm,h){
    var was=String(deckMeta(nm).disk||'').split(':');
    if(was.length<4||!h||!h.getFile) return Promise.resolve(null);
    return h.getFile().then(function(f){
      return (+f.lastModified===+was[0]&&+f.size===+was[1])?'':f.text();
    }).catch(function(){return '';}).then(function(t){
      if(!t) return null;
      var sum=textSum(t);
      if(sum===was[2]||fileOurs[sum]) return null;
      return fileDeckOf(nm,t).then(function(x){
        var mine=(pres&&pres.name===nm)?pres:(loadDraft(nm)||savedByName(nm));
        return x&&mine&&!sameDeck(mine,x.d,true)
          ?{d:x.d,t:t,at:+was[3],hist:x.hist}:null;
      });
    });
  }
  /* the presentation in a file's text `t`, as `nm`'s: {d, hist: the
     versions it carries}, or null */
  function fileDeckOf(nm,t){
    var o=null,d=null,hist=null;
    try{o=parseDeckText(t);d=folderFirstDeck(o);}catch(e){d=null;}
    if(!d) return Promise.resolve(null);
    hist=folderVersionsOf(o,d);
    /* the pictures a project's file names, from the project's store */
    var got={};
    return filesReady().then(function(){
      d=normPres(d);d.name=nm;
      return Promise.all(Object.keys(projRefsIn(d,{})).map(function(id){
        return projBlobGet(id).then(function(b){if(b) got[id]=b;});
      }));
    }).then(function(){
      projRefsSwap(d,got);
      return {d:d,hist:hist};
    });
  }
  /* The copy here of `nm` becomes what its file holds, with nothing left
     to save. The lists and every opening read that copy, so it is replaced
     and never only dropped. False when the file cannot be read: the copy
     stays as it is. */
  function fileReadBack(nm,h){
    var t='';
    return permReadAsk(h).then(function(ok){
      return ok?h.getFile().then(function(f){return f.text();}):'';
    }).then(function(x){
      t=x;
      return fileDeckOf(nm,t);
    }).then(function(x){
      if(!x) return false;
      if(pres&&pres.name===nm){
        if(typeof quietSettle==='function') quietSettle();
        cancelDraftWrite();cancelAutosave();
      }
      delete editedDecks[nm];delete fileOwed[nm];
      draftSet(nm,JSON.stringify(x.d),true);
      return fileNoted(nm,h,t).then(function(){return true;});
    }).catch(function(){return false;});
  }
  /* Before `nm`'s file is written. Resolves to true when it may be, and to
     'kept' when what somebody else has put in it went into History first
     (a message says so, and is not to be written over). With `yields`, a
     presentation nothing was changed in here gives way: it becomes the
     file's (left alone while it is on screen), and the answer is false. */
  function fileElsewhere(nm,h,yields){
    return fileTheirs(nm,h).then(function(x){
      if(!x) return true;
      var says='\u201c'+deckShownName(nm)+'\u201d was changed elsewhere';
      if(yields&&fileUntouched(nm,x.at)){
        if(pres&&pres.name===nm) return false;
        return fileGiveWay(nm,h,x).then(function(){
          toast(says+' and is loaded again',8000);
          return false;
        });
      }
      var mine=(pres&&pres.name===nm)?pres:(loadDraft(nm)||savedByName(nm));
      return histKeepCopy(nm,x.d,'Changed elsewhere').then(function(id){
        hfAdopt(nm,x.hist,true);
        histComesFrom(nm,id,x.hist);
        if(id&&mfCan(mine,x.d))
          toastUndo(says+' too. That copy is in History','Merge',
            function(){mfGo(nm,id);},12000);
        else toast(says+' too. That copy is in History',12000);
        return 'kept';
      });
    });
  }
  /* the copy here becomes the file's, and is kept as a version first */
  function fileGiveWay(nm,h,x){
    var mine=(pres&&pres.name===nm)?pres:(loadDraft(nm)||savedByName(nm));
    return histKeepCopy(nm,mine,'').catch(function(){}).then(function(){
      draftSet(nm,JSON.stringify(x.d),true);
      hfAdopt(nm,x.hist);
      return fileNoted(nm,h,x.t);
    });
  }
  /* The presentation on screen, when it is opened and when the window
     comes to the front: its file changed elsewhere and nothing changed
     here, it is loaded again. */
  var fileLooking=false;
  function fileLook(){
    var nm=pres&&pres.name,h=nm&&fileHandles[nm];
    if(!h||fileLooking||deckEl.hidden||presenting()) return;
    fileLooking=true;
    permReadOK(h).then(function(ok){return ok?fileTheirs(nm,h):null;})
      .then(function(x){
        function same(){
          return !!pres&&pres.name===nm&&fileUntouched(nm,x&&x.at);}
        if(!x) return fileBehind(nm,h);
        if(!same()) return;
        return fileGiveWay(nm,h,x).then(function(){
          if(!pres||pres.name!==nm) return;
          presAgain('saved');
          toast('\u201c'+deckShownName(nm)+'\u201d was changed elsewhere and '
            +'is loaded again',8000);
        });
      }).catch(function(){}).then(function(){fileLooking=false;});
  }
  /* The copy here of the file on screen was replaced (its file changed
     elsewhere, or one opened took its place): shown as it is now, on the
     slide it was on. `from`: what it was read from (`source`). */
  function presAgain(from){
    var at=cur;
    cancelDraftWrite();
    loadPresentation(pres.name);
    if(from) source=from;
    cur=Math.max(0,Math.min(at,(pres.slides||[]).length-1));
    activePane=-1;selAnnot=null;selSet=[];
    status();
    if(!deckEl.hidden) refresh();
    else if(isColPres(pres)) colRefresh(pres.name);
  }
  /* The page closed before a change reached the file: the copy here is
     ahead of a file nobody has touched since. It is written now, as the
     autosave would have. */
  function fileBehind(nm,h){
    var n=String(deckMeta(nm).disk||'').split(':');
    function mine(){
      return !!pres&&pres.name===nm&&source==='draft'&&!editedDecks[nm]
        &&!autoTimer&&deckHomeOf(nm)==='file'&&!fileUntouched(nm,+n[3]);}
    if(n.length<4||!mine()) return;
    return permOK(h).then(function(ok){return ok?h.getFile():null;})
      .then(function(f){
        if(f&&+f.lastModified===+n[0]&&+f.size===+n[1]&&mine())
          scheduleAutosave(1500);
      });
  }
  function pickSaveFile(){
    if(!canPickFile) return Promise.resolve(null);
    var opts={
      /* .junoview.html so double-clicking the file opens a browser; the
         picker API only takes single-dot extensions, so the double suffix
         goes in the suggested name */
      suggestedName:(pres.name||'presentation')+'.junoview.html',
      types:[{description:'Junoview presentation',
        accept:{'text/html':['.html']}}]
    };
    /* open where this file is, else in the default folder */
    if(fileHandle||deckDir) opts.startIn=fileHandle||deckDir;
    return window.showSaveFilePicker(opts).then(function(h){
      /* remembering the file is best-effort and must not delay the save,
         so it runs in the background */
      bindFile(pres.name,h);
      followFileName();
      return h;
    });
  }
  /* ---- The file's name is the presentation's name ----
     The stem of the file chosen in Save as becomes the presentation's
     name, through the same rename everything else uses. If the name is
     taken, the old name stays and the rename says so. */
  function fileStem(name){
    return String(name||'').replace(/\.junoview\.html$/i,'')
      .replace(/\.(html|junoview|json)$/i,'').trim();
  }
  function followFileName(){
    var stem=fileStem(fileName);
    if(!stem||stem===pres.name) return false;
    return renamePresentation(stem);
  }
  /* ---- make the saved deck carry its own pictures ---------------------
     Every placed card's rendered body (figures are data: URIs already) is
     written into the presentation as `p.emb`, keyed by the ref exactly as
     it is saved — so a deck opened with no notebook, and no internet to
     re-fetch one, still shows every frame. Open notebooks are captured
     fresh at save time (the deck tracks the notebook, as ever); a card
     whose notebook is closed keeps its last saved copy instead of losing
     it. normPres absorbs `emb` back into the session store on load. */
  function embedAssets(list,opts){
    /* Self-contained writes need the project's copies. The page boots
       without them (embEnsure, 10-decks.js), and a write made before they
       arrive would carry only what the open notebooks can give, and the
       notebook's version of a figure instead of the kept one. So every
       such write passes through here, and the copies are fetched if
       missing. For the project file, a failed fetch writes nothing
       self-contained: the file stays lean and the server keeps every
       copy. A file is written with whatever is available. */
    if(!embEnsure()&&opts&&opts.project){lastEmbCount=0;return list;}
    list.forEach(function(p){
      if(p.kind==='view') return;
      var emb={};
      /* a collection's cells are refs exactly as a frame's are and travel
         the same way, so it also opens with no notebook */
      var refs=isColPres(p)?colRefsOf(p):[];
      (p.slides||[]).concat(lecSlides(p)).forEach(function(s){
        /* Every notebook card this slide places, from both kinds that can
           hold one. A flip book's frames are refs like a placed cell's,
           and leaving them out would open a self-contained deck with
           blank frames. Refs are deduplicated, so a flip book costs the
           same as placing its figures one by one. */
        (s.annots||[]).forEach(function(a){
          if(!a) return;
          if(a.k==='cell'&&a.ref) refs.push(a.ref);
          else if(a.k==='flip') flipFrames(a).forEach(function(f){
            if(f&&f.ref) refs.push(f.ref);});
        });
      });
      /* read as this presentation's own: a live link is one file's */
      withDeck(p,function(){
        refs.forEach(function(ref){
          /* (the project file's own copy of it stays: _keep_embedded) */
          if(emb[ref]||(opts&&opts.project&&embLacks(ref))) return;
          var it=resolveRef(ref),e=embTaken(ref);
          if(!e) return;
          emb[ref]=e;
          if(!it||it.emb) return;
          /* keep the session copy fresh; what a live link shows is no
             step to undo */
          var at=embAt(ref);
          if(!refIsLive(ref)){embStore(at,e);return;}
          if(!EMBED[at]||EMBED[at].html!==e.html
             ||EMBED[at].code!==(e.code||'')) embPut(at,e);
          embLooked[at]=1;
        });
      });
      if(Object.keys(emb).length) p.emb=emb;
      /* the clips, from the session store: the only copy a self-contained
         save can be made from */
      if(typeof mediaEmbed==='function') mediaEmbed(p);
    });
    /* how many embedded items travelled, for the save messages */
    lastEmbCount=list.reduce(function(n,p){
      return n+(p.emb?Object.keys(p.emb).length:0);},0);
    embSaveSoon();
    return list;
  }
  var lastEmbCount=0;
  /* ---- A file holds one presentation ----
     A .junoview.html carries only the presentation it was saved from, so
     opening it brings back one deck and Save writes that deck back to its
     own file. The project file (app mode) is still the whole library. */
  /* `d`: the deck to write, or the one on screen when none is named. A
     deck still owed to its file is written from its draft. */
  function filePresentations(d){
    /* a list is several decks in one file, such as a binder's download:
       its presentations, then the binder */
    if(Array.isArray(d)) return d.map(function(x){
      var c=deep(x);delete c.origin;return c;});
    /* the deck on screen carries the global references it cites */
    if((!d||d===pres)&&typeof rlCarry==='function') rlCarry();
    var cp=deep(d||pres);delete cp.origin;
    return [cp];
  }
  function deckFileText(opts,d){
    var list=plainIfSingle(embedAssets(filePresentations(d)));
    /* A comment belongs to the working deck, never to an export. The
       standalone page carries the deck so it can be opened again, but not
       the notes people left on it. */
    if(opts&&opts.noComments) list=list.map(function(p){
      if(!p||!Array.isArray(p.slides)) return p;
      var q={};
      Object.keys(p).forEach(function(k){q[k]=p[k];});
      q.slides=p.slides.map(function(s){
        if(!s||!s.comments) return s;
        var t={};
        Object.keys(s).forEach(function(k){if(k!=='comments') t[k]=s[k];});
        return t;
      });
      return q;
    });
    var out={junoview:1,presentations:list};
    /* A saved file carries each deck's versions (45-images.js hfFiles); an
       export, a live share and a comment-free copy do not. The history is
       made here against the presentation as written, as File size's choice
       of versions does (fszHist): a picture the presentation still holds
       is kept, one it no longer holds becomes a small placeholder, unless
       every picture was asked for. */
    if(opts&&opts.hist){
      var hist=hfHistory(list,fszHist(),null);
      if(hist) out.history=hist;
    }
    /* `obj` returns the object itself (File size weighs it). How it
       becomes text is the caller's choice (deckObjText). */
    if(opts&&opts.obj) return out;
    return deckObjText(out,opts);
  }
  /* ---- A saved file writes each long string once, and compact ----
     Only the file's text changes; in memory a.src is still a data: URI
     and the versions keep their `big`. deckPackText turns the finished
     object into form 2:
       {"junoview":2,"decks":[...],"history":{...},"strings":[...]}
     The presentations are under `decks`. Every string value under decks
     and history longer than fszLong() is written once in `strings` and
     named where it was used. So is a data: URI over fszLong() inside a
     longer string (a kept notebook card's html, a text box's), and each
     stretch over fszLong() between two of those. A name is NUL, the
     entry's number and ";". A NUL in the text itself is written twice, so
     any text round-trips exactly. Entries are literal and never read for
     names.
     deckUnpack reverses this on the parsed object, and parseDeckText
     applies it, so every reader sees the same object as before. A name
     whose entry is missing (a damaged file) becomes an empty string.
     Form 1 files still open.
     An older Junoview must refuse a form 2 file rather than half-read it
     and save it back with the names in place of the pictures. Two things
     make it refuse: the data block has another id (deckBlockTag:
     "junoview-data-2"), and the presentations are under `decks`, which
     the old importer does not know. deckUnpack puts `decks` back as
     `presentations`. With "Write each picture once" off (File size) a
     file is form 1 under the old id.
     notebook/deck_pack.py is the Python twin of these two functions, held
     to the same text by tests/test_a_saved_file_writes_each_picture_once.py.
     The threshold is 1024: under it there is little to gain and ordinary
     text stays readable.
     This is a hoisted function, not a var, because parseDeckText may run
     before this part's own line does. */
  function fszLong(){return 1024;}
  /* one file's table in the making: `enc` is a string as it is written
     where it was used, `tab` the strings written once, `use` how often
     each was named from the presentations (0) and the versions (1) */
  function fszPacker(){
    var T=fszLong(),N=String.fromCharCode(0),tab=[],at=new Map(),
      use=[[],[]],zone=0;
    /* ASCII classes only: deck_pack.py cuts with the same expression */
    var re=/data:[A-Za-z0-9.+\/-]*(?:;[A-Za-z0-9.+=_-]+)*;base64,[A-Za-z0-9+\/=]*/g;
    /* The table is found by a short key, not by the string. The engine
       hashes a string over 16,383 characters by its length alone, so a Map
       keyed by the pictures put every picture of one length in one bucket
       and walked it each time. The key is the length plus five short
       stretches, and the few strings that share a key are compared
       whole. */
    function key(s){
      var n=s.length,q=n>>2;
      return n+':'+s.substr(64,24)+s.substr(q,24)+s.substr(q*2,24)
        +s.substr(q*3,24)+s.substr(n-24,24);
    }
    function ref(s){
      var k=key(s),same=at.get(k),i=-1,j;
      if(same===undefined){same=[];at.set(k,same);}
      for(j=0;j<same.length;j++) if(tab[same[j]]===s){i=same[j];break;}
      if(i<0){
        i=tab.length;tab.push(s);same.push(i);use[0].push(0);use[1].push(0);
      }
      use[zone][i]++;
      return N+i+';';
    }
    function lit(s){return s.indexOf(N)<0?s:s.split(N).join(N+N);}
    function part(s){return s.length>T?ref(s):lit(s);}
    function enc(s){
      if(s.length<=T) return lit(s);
      /* a data: URI itself -- a picture's own src -- is one entry, and
         is not read through for another inside it (looking cost 38 ms
         over 114 MB of pictures: more than making the table); so is a
         string with none inside */
      if(s.lastIndexOf('data:',0)===0||s.indexOf('data:')<0) return ref(s);
      var out='',last=0,m;
      re.lastIndex=0;
      while((m=re.exec(s))){
        if(m[0].length<=T) continue;
        out+=part(s.slice(last,m.index))+ref(m[0]);
        last=m.index+m[0].length;
      }
      return out+part(s.slice(last));
    }
    return {enc:enc,tab:tab,use:use,
      zone:function(z){zone=z;}};
  }
  /* The object as form 2 text, in one pass: a long string is taken out as
     it is met and never written in place, so the whole text is not built
     first and then shrunk. `indent` is 0 or 2. `safe` makes the text fit
     for a script block (deckScriptSafe). The table is written apart, as
     the last key, exactly as one JSON.stringify of the whole would write
     it; a replacer was measurably slower on large decks. */
  function deckPackText(out,indent,safe,swap){
    var pk=fszPacker(),o={},top='';
    /* the presentations go under `decks`, where they were: a Junoview
       from before form 2 then finds no presentation, and refuses */
    Object.keys(out).forEach(function(k){
      if(k!=='strings') o[k==='presentations'?'decks':k]=out[k];});
    o.junoview=2;
    var head=JSON.stringify(o,function(k,v){
      if(this===o){
        top=k;
        if(k==='history') pk.zone(1);
      }
      return (typeof v==='string'
        &&(top==='decks'||top==='history'))?pk.enc(v):v;
    },indent||undefined);
    /* the object's closing brace (and, indented, its line) comes off the
       text and goes back on after the table -- taken from the text, not
       written here, so this function's own braces still balance for the
       tests that lift it out to run */
    var tab=pk.tab,cut=indent?2:1,end=head.slice(-cut),tail;
    /* `swap` returns what an entry is written as instead (a picture of a
       project is named in the project's file and kept once in its folder:
       57w projMemberSwap). Every use of the picture, on the slides and in
       the versions, is that one entry. */
    if(swap) tab=tab.map(function(x){
      var r=swap(x);return typeof r==='string'?r:x;});
    head=head.slice(0,-cut);
    if(indent) tail=',\n  "strings": '+(tab.length
      ?'[\n    '+tab.map(function(s){return JSON.stringify(s);})
        .join(',\n    ')+'\n  ]':'[]')+end;
    else tail=',"strings":'+JSON.stringify(tab)+end;
    return safe?deckScriptSafe(head)+deckScriptSafe(tail):head+tail;
  }
  /* a parsed file with every string back where it is used: form 2 made
     form 1, in place -- `decks` is `presentations` again, where it was.
     Anything else is handed back untouched. (A form 2 object that keeps
     its presentations under `presentations` is read too: the first files
     of this form were written so, and reading them costs nothing.) */
  function deckUnpack(obj){
    if(!obj||typeof obj!=='object'||Array.isArray(obj)||obj.junoview!==2)
      return obj;
    var N=String.fromCharCode(0);
    var tab=Array.isArray(obj.strings)?obj.strings:[];
    var whole=/^\x00([0-9]+);$/,any=/\x00(?:\x00|([0-9]+);)/g;
    function entry(n){
      /* a number of more than twelve digits names nothing -- thirteen
         zeros are not entry 0 (deck_pack.py's rule, the same here) */
      var t=n.length>12?undefined:tab[+n];
      return typeof t==='string'?t:'';   /* damaged: empty, never the name */
    }
    function dec(s){
      if(s.indexOf(N)<0) return s;
      /* a picture's src is its entry, the very string: no copy made, and
         every use of the picture shares it */
      var w=whole.exec(s);
      if(w) return entry(w[1]);
      return s.replace(any,function(m,n){
        return n===undefined?N:entry(n);});
    }
    /* a stack, not recursion: a file is not trusted to be shallow */
    var stack=[],i,x,v,ks;
    var has=Object.prototype.hasOwnProperty.call(obj,'decks');
    [has?'decks':'presentations','history'].forEach(function(k){
      if(obj[k]&&typeof obj[k]==='object') stack.push(obj[k]);});
    while(stack.length){
      v=stack.pop();
      if(Array.isArray(v)){
        for(i=0;i<v.length;i++){
          x=v[i];
          if(typeof x==='string') v[i]=dec(x);
          else if(x&&typeof x==='object') stack.push(x);
        }
      } else {
        ks=Object.keys(v);
        for(i=0;i<ks.length;i++){
          x=v[ks[i]];
          if(typeof x==='string') v[ks[i]]=dec(x);
          else if(x&&typeof x==='object') stack.push(x);
        }
      }
    }
    if(has){
      /* the keys again in the order they had, `decks` named
         `presentations` (a `presentations` beside `decks` is not this
         form's, and goes): the object a form 1 file of the same
         presentation gives, key for key. Defined, not assigned -- a key
         called __proto__ stays a key */
      ks=Object.keys(obj);
      var vals=ks.map(function(k){return obj[k];});
      ks.forEach(function(k){delete obj[k];});
      ks.forEach(function(k,j){
        if(k==='strings'||k==='presentations') return;
        Object.defineProperty(obj,k==='decks'?'presentations':k,
          {value:vals[j],writable:true,enumerable:true,configurable:true});
      });
    } else delete obj.strings;
    obj.junoview=1;
    return obj;
  }
  /* the object as text: `once` writes form 2; `indent` is 2 spaces a
     level when it is left out (what a caller that names no options
     always got), none when it is false; `safe` for a script block */
  function deckObjText(out,opts){
    var ind=(opts&&opts.indent!==undefined&&!opts.indent)?0:2;
    var safe=!!(opts&&opts.safe);
    /* form 2 is a file's own shape -- an object holding `presentations`
       -- and one with a `decks` of its own has nowhere to put them
       (deck_pack.pack's rule, the same here) */
    if(opts&&opts.once&&out&&Array.isArray(out.presentations)
       &&!Object.prototype.hasOwnProperty.call(out,'decks'))
      return deckPackText(out,ind,safe,opts.swap||null);
    var text=ind?JSON.stringify(out,null,ind):JSON.stringify(out);
    return safe?deckScriptSafe(text):text;
  }
  /* The opening tag of a page's data block, chosen by the form of the text
     inside. Form 2 has its own id, so a Junoview from before form 2,
     whose reader matches the old tag exactly, reports no Junoview data
     and leaves the file alone. Form 1 keeps the old id, which every
     Junoview reads. */
  function deckBlockTag(json){
    return '<script type="application/json" id="'
      +(/^\{\s*"junoview":\s*2[,}\s]/.test(json)?'junoview-data-2'
        :'junoview-data')+'">';
  }
  /* the whole block, as a saved file and a standalone page carry it (the
     closing tag is split: this file runs inline in the page, and a whole
     one would end the editor's own script there) */
  function deckBlock(json){
    return deckBlockTag(json)+'\n'+json+'\n</'+'script>';
  }
  /* JSON that cannot end or derail the script block it is written into.
     Two things can: a less-than sign and a slash open an end tag, and a
     less-than sign, "!" and two dashes enter the escaped states, where a
     less-than sign and "script" then hide the block's real end tag. Slash is
     written as backslash-slash, and the less-than sign as its backslash-u
     escape before every "!". Both escapes are read by JSON.parse and
     Python's json.loads. Any other less-than sign stays one byte. This is
     spelled out because the file runs inline in the page. */
  function deckScriptSafe(json){
    json=String(json);
    /* text with no less-than sign at all -- a table of pictures -- is
       looked through once, at the speed of a search for one character */
    if(json.indexOf('<')<0) return json;
    return json.replace(/<\//g,'<\\/')
      .replace(/<(?=!|script)/gi,'\\u003c');
  }
  /* how many decks a file's text holds, for the doors that open one */
  function fileDeckCount(txt){
    try{
      var obj=parseDeckText(txt);
      var list=(obj&&Array.isArray(obj.presentations))?obj.presentations
        :Array.isArray(obj)?obj:(obj&&Array.isArray(obj.slides))?[obj]:[];
      return list.filter(function(p){return p&&Array.isArray(p.slides);})
        .length;
    }catch(e){return 0;}
  }
  /* ---- The saved file is an HTML page with the JSON inside ----
     Saved as name.junoview.html, the OS opens a browser and the page
     identifies itself: the Junoview logo, the name, what it holds and how
     to open it for editing. The data rides in a
     <script type="application/json"> block. Both loaders (here and the
     Python sidecar reader) unwrap it, and old bare .junoview files still
     parse. `<` is escaped inside the JSON so no content can close the
     script block. */
  /* ---- Opening a saved file ----
     The page carries Open in Junoview (saved-file.js, the page's own copy
     of #jv-savedfile-js): a new tab on the Junoview it was saved from, or
     on the web, which asks and then opens the deck through File > Open's
     importer (handoffBoot, below). It lists the slides by name so files
     can be told apart before opening. The app on this computer cannot be
     linked back to, because its address carries a session token that is
     not written into files, so a file saved there offers the web and says
     how to open it in the app. Every closing tag below is split because
     this file runs inline in the page and a whole one would end the
     script. */
  var JV_WEB='https://junoview.com/';
  function handoffAppUrl(){
    if(APP.mode==='app') return '';
    var u=String(location.href||'').split('#')[0];
    return /^(https?|file):/i.test(u)?u:'';
  }
  var SAVED_FILE_CSS='body{margin:0;min-height:100vh;display:flex;'
    +'align-items:center;justify-content:center;background:#0b141d;'
    +'color:#dce6ee;font-family:system-ui,sans-serif}'
    +'main{text-align:center;padding:40px 24px;max-width:600px;width:100%;'
    +'box-sizing:border-box}img{width:88px;height:88px}h1{font-size:22px;'
    +'margin:16px 0 4px}p{color:#8ba0b2;font-size:14px;line-height:1.6;'
    +'margin:8px 0}code{background:#16273a;border-radius:4px;'
    +'padding:1px 6px;font-size:13px}[hidden]{display:none!important}'
    +'.jv-actions{display:flex;gap:8px;justify-content:center;'
    +'flex-wrap:wrap;margin:14px 0 4px}button{font:inherit;font-size:14px;'
    +'border-radius:8px;padding:9px 18px;cursor:pointer;'
    +'border:1px solid #2c4257;background:#16273a;color:#dce6ee}'
    +'button:hover{border-color:#e8a33d}.jv-primary{background:#e8a33d;'
    +'border-color:#e8a33d;color:#1a1206;font-weight:600;font-size:15px;'
    +'padding:11px 26px}.jv-primary:hover{background:#f0b65a}'
    +'.jv-msg{min-height:1.6em;color:#dce6ee}.jv-warn{color:#f0a848}'
    +'.jv-ok{color:#46a892}.jv-slides{text-align:left;margin:20px auto 8px;'
    +'padding:12px 16px 12px 42px;max-height:38vh;overflow:auto;'
    +'background:#0f1c29;border:1px solid #1d3246;border-radius:10px;'
    +'font-size:13.5px;line-height:1.75;color:#b8c7d3}'
    +'.jv-slides i{color:#6f8597}.jv-small{font-size:12.5px;margin-top:16px}';
  /* the slides by what they are called in the strip -- a heading where
     there is one -- one line each */
  function savedSlideNames(d){
    return ((d||pres).slides||[]).map(function(s){
      var t='';
      try{t=(typeof slideHeading==='function'&&slideHeading(s))
        ||slideTitle(s)||'';}catch(e){t='';}
      return String(t).replace(/\s+/g,' ').trim().slice(0,90);
    });
  }
  /* What the page calls the file and lists of it: {w: the word for it,
     n: how much is in it, in words ('' for a board), names: a line each,
     apart: a project's files are beside this one, in its folder}. `d`: a
     deck, or a list of them, a project's record last; `slides`: how many
     they have. */
  function savedFileSays(d,slides){
    var list=Array.isArray(d),b=list?d[d.length-1]:d,k=presKind(b);
    function of(n,one){return n+' '+one+(n===1?'':'s');}
    if(b&&b.kind==='binder'){
      var ms=b.members||[],names=ms.map(function(m){
        return binderShort(b.name,m);})
        .concat((b.files||[]).map(function(f){return projBase(f.path);}));
      return {w:'project',n:of(names.length,'file'),names:names,
        apart:ms.some(function(m){return m.file||m.link||m.dir;})};
    }
    if(list) return {w:'presentation',n:of(slides,'slide'),names:[]};
    if(k==='starboard') return {w:'starboard',n:'',names:[]};
    if(k==='notes'){
      var ns=jnPick(d.cards,{view:'notes'});
      return {w:'notes page',n:of(ns.length,'note'),names:ns.map(jnName)};
    }
    var poster=false;
    try{poster=!k&&lkWith(d,function(){return !!pageOf().poster;});}
    catch(e){}
    if(poster&&slides===1) return {w:'poster',n:'',names:[]};
    return {w:k||(poster?'poster':'presentation'),
      n:of(slides,k?'page':'slide'),
      names:k?savedHeadings(d):savedSlideNames(d)};
  }
  /* a logbook's headings, which its pages have no names of their own for */
  function savedHeadings(d){
    var out=[];
    lkWith(d,function(){
      lbSecList().forEach(function(r){
        var f=lbFlowOf(r.id);
        parasFrom(f,f.text,f.html||'').forEach(function(p){
          var t=/^(title|h1|h2)$/.test(p.st||'')&&valSubst(paraPlain(p.h))
            .replace(/\u200b/g,'').replace(/\s+/g,' ').trim();
          if(t) out.push(t.slice(0,90));});});});
    return out;
  }
  /* `d`, `fname`: another deck than the one on screen, and the name of
     the file it goes into */
  /* The data's text, when File size has already made it and is weighing
     the page around it. Set for the length of that one call (fszMeasure),
     the way withDeck lends `pres`. */
  var fszText=null;
  /* `how.member`: the project whose folder this file belongs to. Its
     pictures are named rather than written where File size says so
     (57w projMemberSwap). A copy elsewhere and a download name none. */
  function junoviewFileHtml(d,fname,how){
    d=d||pres;
    var swap=(how&&how.member&&typeof projMemberSwap==='function')
      ?projMemberSwap(how.member,d):null;
    var json=typeof fszText==='string'?fszText
      :deckFileText(fszOpts({hist:1,safe:1,swap:swap}),d);
    var list=plainIfSingle(filePresentations(d));
    var slides=(Array.isArray(list)?list:[list]).reduce(function(k,p2){
      return k+((p2&&p2.slides&&p2.slides.length)||0);},0);
    var icon=(document.querySelector('link[rel="icon"]')||{}).href||'';
    /* a list's file is named after its last item, a binder's after the
       binder */
    var main=Array.isArray(d)?d[d.length-1]:d;
    var nm=main.name||APP.order[0]||'presentation';
    var name=esc(nm);
    var says=savedFileSays(d,slides),names=says.names;
    var cfg=JSON.stringify({name:nm,
      file:fname||(d===pres?fileName:'')||deckFileName(main.name),
      app:handoffAppUrl(),web:JV_WEB,from:APP.mode||'page'})
      .replace(/</g,'\\u003c');
    var js=String(($('#jv-savedfile-js')||{}).textContent||'')
      .replace(/<\/(script)/gi,'<\\/$1');
    return '<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
      +'<meta name="viewport" content="width=device-width,initial-scale=1">'
      +'<title>'+name+' — Junoview '+says.w+'</title>'
      +(icon?'<link rel="icon" href="'+icon+'">':'')
      +'<style>'+SAVED_FILE_CSS+'</style></head><body><main>'
      +(icon?'<img src="'+icon+'" alt="Junoview">':'')
      +'<h1>'+name+'</h1>'
      +'<p>A saved <b>Junoview</b> '+says.w+(says.n?' &mdash; '+says.n:'')
      +'.</p>'
      +(js?'<p class="jv-actions"><button type="button" id="jv-open" '
        +'class="jv-primary">Open in Junoview</button></p>'
        /* what shows where the script never runs: a preview of the file
           in an email or a cloud drive (saved-file.js replaces it) */
        +'<p class="jv-msg" id="jv-open-msg" role="status" '
        +'aria-live="polite">If the button does nothing, this is a preview. '
        +'Download the file and open it from there, or drop it onto '
        +'junoview.com.</p>'
        +'<p class="jv-actions"><button type="button" id="jv-open-next" '
        +'hidden></button><button type="button" id="jv-open-close" hidden>'
        +'Close this tab</button></p>':'')
      +(names.length?'<ol class="jv-slides">'+names.map(function(t,i){
          return '<li>'+(t?esc(t):'<i>slide '+(i+1)+'</i>')+'</li>';
        }).join('')+'</ol>':'')
      +'<p class="jv-small">'+(says.apart
        ?'The files are beside this one, in the project&rsquo;s folder. '
          +'Press <b>Open in Junoview</b>. If the folder is on your '
          +'computer, then press <b>Open the folder</b>.'
        :'This file <i>is</i> the '+says.w+'. Press <b>Open in Junoview</b>, '
          +'or drop the file onto a Junoview window.')+'</p>'
      +'</main><script type="application/json" id="junoview-open">'+cfg
      +'</'+'script>'+deckBlock(json)
      +(js?'<script>'+js+'</'+'script>':'')
      +'</body></html>\n';
  }
  /* Both file forms (the HTML wrapper and a bare-JSON .junoview) and both
     ways strings are written (deckUnpack) hand back the same object, under
     either id of the data block (deckBlockTag). */
  function parseDeckText(txt){
    var t=String(txt||'').trim();
    if(t.charAt(0)==='<'){
      var m2=t.match(
        /<script type="application\/json" id="junoview-data(?:-2)?">([\s\S]*?)<\/script>/);
      if(!m2) throw new Error('no Junoview data in that HTML file');
      t=m2[1];
    }
    return deckUnpack(JSON.parse(t));
  }
  /* write to the remembered file. `silent` = an autosave: never pops a
     permission prompt (there is no user gesture behind it) */
  /* Why the file is not being written, when it is not. An autosave to a
     file that stands down (no file chosen yet, or write permission not
     re-granted since the reload) records the reason, and the readout names
     it and the click that fixes it. */
  var fileWaits='';
  /* ...and what the file refused with, for fileWaits 'fail' */
  var fileWhy='';
  /* The first autosave that stands down for want of permission says so
     once per page in a toast whose Allow button presses Save, the click
     the browser's own "allow" needs (permAsk, inside that click). */
  var permSaid=false;
  function permSay(){
    if(permSaid) return;
    permSaid=true;
    var where=fileHandle?(fileName||'its file')
      :(deckDirName||'the default folder');
    toastUndo('Autosave is waiting: this browser needs your OK before '
      +'Junoview writes into '+where+' again',
      'Allow',function(){var sb=$('#dc-save'); if(sb) sb.click();},20000);
  }
  function saveToFile(silent){
    /* its file is being renamed (fileRename): written when that is done */
    if(fileHandle&&fileHandle.__jvMoving)
      return fileHandle.__jvMoving.then(function(){
        return saveToFile(silent);});
    flushTextEdits();
    /* a slide just made has its id in the file: named at the next opening,
       that would be a change to save again */
    if(typeof ensureSids==='function') ensureSids();
    flushDraftWrite();   /* noted as changed before the file is made */
    /* An autosave with no file can still make one if there is a default
       folder. Without one it stands down: an autosave must never open a
       file dialog. */
    if(!fileHandle&&!deckDir&&silent){
      fileWaits='pick';status();
      return Promise.resolve(false);
    }
    var savedHist=!silent?histCapture():null;
    var savedName=pres.name||'untitled',savedSig=deckGenSig();
    var fileText,madeAt=Date.now();
    /* the file of a project kept as a folder names the project's pictures
       (folderMemberOf: the file the folder bound) */
    var member=(typeof folderMemberOf==='function')
      ?folderMemberOf(pres.name,fileHandle):'';
    try{fileText=junoviewFileHtml(undefined,undefined,{member:member});}
    catch(e){
      if(!silent) toast('Save failed: '+((e&&e.message)||e));
      return Promise.resolve(false);
    }
    var op=(fileHandle?Promise.resolve(fileHandle)
      :(deckDir?folderFile(silent)
        :(silent?Promise.resolve(null):pickSaveFile())))
      .then(function(h){
        if(!h){
          /* The folder would not take the file: the browser's grant has
             lapsed (every new session) or the folder is gone. The readout
             must say so, or the deck would sit unsaved and unreported. */
          if(!fileHandle&&deckDir&&savedSig.deck===pres){
            if(!silent) toast('The browser did not let Junoview write into '
              +(deckDirName||'the folder'),7000);
            fileWaits='perm';status();
            if(silent) permSay();
          }
          return false;
        }
        /* Picking a file may have renamed the deck after it, and the text
           was rendered before the pick. Only this deck renamed counts, not
           another deck opened meanwhile, whose text this file is not. */
        if(savedSig.deck===pres&&pres.name!==savedName){
          savedName=pres.name||'untitled';savedSig=deckGenSig();
          fileText=junoviewFileHtml(undefined,undefined,
            {member:(typeof folderMemberOf==='function')
              ?folderMemberOf(pres.name,h):''});
        }
        /* the deck on screen may change before each step answers; its
           readout and file state belong to the deck itself */
        var here=function(){return savedSig.deck===pres;};
        var said=false;   /* changed elsewhere too: that message stays */
        return (silent?permOK(h):permAsk(h)).then(function(ok){
          if(!ok){
            if(!silent) toast('Junoview needs permission to write '
              +(fileName||'that file'));
            if(here()){fileWaits='perm';status();}
            if(here()&&silent) permSay();
            fileDropFresh(savedName,h);
            return false;
          }
          return fileElsewhere(savedName,h).then(function(x){
            said=x==='kept';
            return h.createWritable();
          }).then(function(w){
            return Promise.resolve(w.write(fileText))
              .then(function(){return w.close();});
          }).then(null,function(e){
            return fileDropFresh(savedName,h).then(function(){throw e;});
          }).then(function(){
            return fileNoted(savedName,h,fileText,madeAt);
          }).then(function(){
            delete h.__jvFresh;
            /* The browser copy stays. Deleting it would make the file the
               only copy, and nothing reads the file back at startup. */
            if(here()){
              fileWaits='';
              saveStamp=new Date();saveKind=silent?'auto':'manual';
              saveWhere=fileName||'file';
            }
            deckMetaSet(savedName,{saved:Date.now(),home:'file',
              file:h.name||fileName||''});
            /* A file of a project is written with File size's current
               settings. When those changed since the project's folder was
               last written whole, every other file follows (57v
               folderFormFollow). */
            if(typeof folderFormFollow==='function')
              folderFormFollow(savedName,silent);
            if(stillSaved(savedName,savedSig)){
              source='saved';projCopyOf(pres);
            } else if(here()){source='draft';scheduleDraftWrite();}
            status();renderTargetBtn();renderPresRow();
            if(!silent&&!said) toast('Saved to '+(fileName||'your file'));
            /* the click that allowed this file to be written may also
               allow the folder, so the decks waiting for it are written
               too */
            if(!silent) deckHomesOwe();
            return true;
          });
        });
      }).catch(function(e){
        if(!silent&&(!e||e.name!=='AbortError'))
          toast('Save failed: '+((e&&e.message)||e));
        /* The readout says so too, and an autosave is tried again: a file
           can be busy for a moment (a synced folder), and with no edit to
           come nothing else would write it. */
        if(!(e&&e.name==='AbortError')&&savedSig.deck===pres
           &&saveTarget==='file'){
          fileWaits='fail';fileWhy=String((e&&e.message)||e||'');
          status();
          if(silent) scheduleAutosave();
        }
        return false;
      });
    if(savedHist) snapTake('saved',savedHist,op);
    if(typeof vsSaveSeen==='function') vsSaveSeen(op);
    return op;
  }
  /* Says where the save goes, never which file. The filename is the
     widest thing that could land in this bar and changes when another
     file is picked. The filename is in the tooltip. */
  function targetLabel(){
    if(saveTarget==='project') return 'In the notebooks\u2019 folder';
    if(saveTarget==='file'&&fileName) return fileName;
    if(saveTarget==='file')
      return deckDirName?('Your '+deckDirName+' folder')
        :'On this computer';
    return 'In this browser';
  }
  /* the same destination as a phrase after "to", since "Saving to In this
     browser" reads as two sentences */
  function targetPhrase(){
    if(saveTarget==='project') return 'the notebooks’ folder';
    if(saveTarget==='file'&&fileName) return fileName;
    if(saveTarget==='file')
      return deckDirName?('your '+deckDirName+' folder')
        :'a file on this computer';
    return 'this browser';
  }
  function renderTargetBtn(){
    var b=$('#dc-target'); if(!b) return;
    /* The label is just the destination, and "Saved to:" is in the
       tooltip. The long form was the widest thing in the ribbon's File
       group and wrapped the toolbar. */
    /* the chevron of a split button: "Save" is its label. The destination
       is named in the menu this opens, and in the tooltip — in the ribbon
       it was a second, wordier control that looked like a rival Save. */
    b.innerHTML='&#9662;';
    b.title='Saving to '+targetPhrase()+'. Click to change this';
    /* where it is saved. The name has its own row (#sv-name), so Location
       is the place alone */
    /* in a binder, the binder's name and folder */
    var bn=(typeof binderOn==='function')?binderOn():'';
    var nmIn=$('#sv-name');
    var nl=$('#sv-name-label'),nw=bn?'Project':'File name';
    if(nl&&nl.textContent!==nw) nl.textContent=nw;
    /* in a project: the project's name, then the file in hand, a row
       each (no sentence over them naming the project again) */
    var sp=$('#sv-proj');
    if(sp) sp.hidden=true;
    var sfl=$('#sv-file-lab'),sf=$('#sv-file');
    /* (a page of the project's own is no file to save by itself) */
    var ofFile=!!(bn&&pres)&&!projUp();
    if(sfl) sfl.hidden=!ofFile;
    if(sf){
      sf.hidden=!ofFile;
      var sfw=bn&&pres?binderShort(bn,{deck:pres.name,own:1}):'';
      if(sf.textContent!==sfw) sf.textContent=sfw;
    }
    if(bn) b.title='Where this project is saved, and autosave';
    if(nmIn&&document.activeElement!==nmIn){
      /* a project's file open by itself goes by its own name in it */
      var stem=nameOnScreen();
      if(nmIn.value!==stem) nmIn.value=stem;
      nmIn.disabled=!pres;
    }
    var ext=$('#sv-ext'),extW=bn?'.junoview':'.junoview.html';
    if(ext&&ext.textContent!==extW) ext.textContent=extW;
    var sw=$('#sv-where'),loc=svWhere(bn);
    if(sw){
      if(sw.textContent!==loc.where) sw.textContent=loc.where;
      sw.title=loc.tip;
    }
    var ol=$('#sv-openloc');
    if(ol) ol.hidden=!loc.open||!window.showOpenFilePicker;
    /* a project's file open by itself saves in the project's place, which
       is changed in the project; a copy can go anywhere */
    var al=typeof projAlone==='function'?projAlone():'';
    var sa=$('#sv-alone');
    if(sa){
      sa.hidden=!(ofFile||al)||!canPickFile;
      if(ofFile||al){
        var sn=binderShort(bn||al,{deck:pres.name,own:1});
        var saw='Save \u201c'+sn+'\u201d outside the project\u2026';
        if(sa.textContent!==saw) sa.textContent=saw;
        sa.title='Save a separate copy of “'+sn+'”';
      }
    }
    b.classList.toggle('tg-file',saveTarget==='file');
    var pj=$('#tg-project');
    if(pj) pj.hidden=(APP.mode!=='app'||saveTarget==='project');
    /* one button, for the default folder */
    var fd=$('#tg-folder');
    if(fd){
      fd.hidden=!canPickDir;
      var fdw=deckDirName?'Change':'Choose';
      if(fd.textContent!==fdw) fd.textContent=fdw;
    }
    /* this file's own place, shown apart from the default */
    var here=$('#tg-here');
    if(here){
      here.hidden=bn?!canPickDir:!!al||!canPickFile;
      var hw=bn&&!folderDiskName(bn)?'Choose':'Change';
      if(here.textContent!==hw) here.textContent=hw;
      here.title=bn?'Choose the folder the project saves into'
        :'Choose the file this '+(kindWord(presKind(pres))||'presentation')
          +' saves to';
    }
    /* the default folder is where NEW presentations outside a project
       go: in a project it is not this save's, and is not shown */
    var od=$('#sv-opendef');
    if(od) od.hidden=!!(bn||al)||!deckDir||!window.showOpenFilePicker;
    var dh=$('#tg-dhead'),ds=$('#sv-default'),dbs=$('#sv-dbtns');
    if(dh) dh.hidden=!!(bn||al)||!canPickDir;
    if(dbs) dbs.hidden=!!(bn||al);
    if(ds){
      ds.hidden=!!(bn||al)||!canPickDir;
      var dt=defaultSaveTarget();
      var dsay=deckDirName||'None';
      if(ds.textContent!==dsay) ds.textContent=dsay;
      ds.title=deckDirName?'New files are saved in '+deckDirName
        :dt==='project'?'New files are saved in the project file'
        :dt==='file'?'Save asks where each new file goes'
        :'New files stay in this browser';
    }
  }
  /* ---- Where it is, as a path where one can be given ----
     A web page is never told a file's folder. It can only tell where a
     file lies inside the default folder (resolve), so a file there, or a
     binder's folder there, reads as a path from it: "09_teaching ›
     post-doc.junoview.html". Anywhere else it shows the file's name, and
     Open location shows the folder in the computer's own window. */
  var svRelMemo={k:null,p:null};
  function svRel(k,handleP){
    if(!deckDir||!deckDir.resolve) return null;
    if(svRelMemo.k===k) return svRelMemo.p;
    svRelMemo={k:k,p:null};
    Promise.resolve(handleP).then(function(h){
      return h?deckDir.resolve(h):null;
    }).then(function(p){
      if(svRelMemo.k!==k||!p) return;
      svRelMemo.p=p;renderTargetBtn();
    }).catch(function(){});
    return null;
  }
  function svPath(parts){return [deckDirName].concat(parts).join(' \u203a ');}
  function svWhere(bn){
    if(bn){
      var disk=folderDiskName(bn);
      if(!disk) return {where:'This browser only',open:false,
        tip:'Kept in this browser only'};
      var r=svRel('b:'+bn,folderDirOf(bn));
      return {where:r?svPath(r):disk,open:true,
        tip:'The project’s folder on this computer'};
    }
    if(saveTarget==='project') return {where:'The project file, '
      +'junoview_project.json',open:false,
      tip:'Beside your notebooks'};
    if(saveTarget==='file'){
      if(fileHandle){
        var rf=svRel(fileHandle,fileHandle);
        return {where:rf?svPath(rf):fileName,open:true,
          tip:rf?'In your default folder':'The file '+fileName+'. Open location '
            +'shows its folder'};
      }
      /* Named explicitly, never by deckFileName()'s own read of pres: the
         menu is drawn at boot before any deck is open, and a throw here
         would stop the editor booting for anyone with a default folder. */
      if(deckDirName) return {where:svPath([deckFileName(
        (pres&&pres.name)||'presentation')]),open:false,
        tip:'The file will be saved in your default folder'};
      return {where:'A file you choose the first time it saves',open:false,
        tip:'Save asks where'};
    }
    return {where:'This browser only',open:false,
      tip:canPickDir?'Kept in this browser. Change saves it as a file'
        :'Kept in this browser. File › Download a copy saves a file'};
  }
  /* the computer's own file window, opened where it is kept; a file
     picked there opens, as File \u203a Open does */
  function svOpenAt(hP){
    if(!window.showOpenFilePicker) return;
    Promise.resolve(hP).then(function(h){
      if(!h){toast('Not saved on this computer yet',5000);return;}
      return window.showOpenFilePicker({startIn:h}).then(function(hs){
        if(hs&&hs.length) return openDeckHandles(hs);
      });
    }).catch(function(e){
      if(e&&e.name!=='AbortError')
        toast('Could not open the location: '+((e&&e.message)||e),6000);
    });
  }
  /* one presentation of a binder, saved apart: a copy, where you choose */
  /* `name`: another file of the project than the one on screen (File
     control's Save a copy elsewhere) */
  function svSaveAlone(name){
    var bn=(typeof projMine==='function')?projMine():'';
    var nm=name||(pres&&pres.name);
    if(!nm||!canPickFile) return;
    var here=!!(pres&&pres.name===nm);
    if(here) flushTextEdits();
    var d=here?pres:(typeof folderDeck==='function'?folderDeck(nm):null);
    if(!d){toast('“'+nm+'” is not in this browser to save',6000);
      return;}
    var sn=bn?binderShort(bn,{deck:nm,own:1}):nm;
    var opts={suggestedName:deckFileName(sn),
      types:[{description:'Junoview presentation',
        accept:{'text/html':['.html']}}]};
    if(deckDir) opts.startIn=deckDir;
    window.showSaveFilePicker(opts).then(function(h){
      var html=junoviewFileHtml(d,h.name||deckFileName(sn));
      return h.createWritable().then(function(w){
        return Promise.resolve(w.write(html)).then(function(){
          return w.close();});
      }).then(function(){
        toast('Saved a copy of “'+sn+'” as '+(h.name||'a file'),
          7000);
      });
    }).catch(function(e){
      if(e&&e.name!=='AbortError')
        toast('Could not save it: '+((e&&e.message)||e),7000);
    });
  }
  /* sets the default target alone; boot does not write it */
  function defaultTargetSet(t){lsSet(TGKEY,t);}
  /* `own`: set this deck's home alone and leave the default as it is */
  function setTarget(t,own){
    saveTarget=t;
    if(!own) lsSet(TGKEY,t);
    /* this deck's home, and the default for decks with none */
    if(pres&&pres.name) deckMetaSet(pres.name,{home:t});
    renderTargetBtn();renderSaveBtn();status();
    /* the Autosave item's text names the destination too, so it must
       follow a target change */
    if(typeof renderAutosaveItem==='function') renderAutosaveItem();
  }
  /* Picks a folder once, for everything saved afterwards. Shared by the
     menu row's handler and the first-run prompt so both run the same
     code. `none` runs when the computer's window is shut with no folder
     picked. */
  function chooseSaveFolder(none){
    if(!canPickDir){
      toast('This browser cannot pick a folder. Use File › Download a '
        +'copy');
      return Promise.resolve(false);
    }
    if(!requireName()) return Promise.resolve(false);
    return pickSaveFolder().then(function(d){
      if(!d) return false;
      /* The default is for what has no place yet. Changing the folder
         does not move the deck on screen if it already has a file or is in
         the project file. A deck kept in this browser has no place of its
         own and goes into the new folder. */
      if(saveTarget==='project'||(saveTarget==='file'&&fileName)){
        defaultTargetSet('file');
        renderTargetBtn();renderSaveBtn();
        toast('New presentations now save to '+deckDirName+'. This one '
          +'stays where it is',6000);
        return true;
      }
      /* a new folder means a new file: forget the old handle, or
         the next save would write the file you just moved away from */
      bindFile(pres.name,null);
      setTarget('file');
      return saveToFile(false).then(function(ok){
        if(ok) toast('Presentations now save to '+deckDirName,6000);
        return true;
      });
    }).catch(function(e){
      if(!e||e.name!=='AbortError')
        toast('Could not use that folder: '+((e&&e.message)||e));
      else if(none) none();
      return false;
    });
  }
  /* Chooses where this file saves, and only this file. The old file stays
     where it was as a copy. TGKEY and the folder are not touched. */
  function chooseThisFile(){
    if(!canPickFile){
      toast('This browser cannot pick a file. Use File › Download a '
        +'copy');
      return Promise.resolve(false);
    }
    if(!requireName()) return Promise.resolve(false);
    return pickSaveFile().then(function(h){
      if(!h) return false;
      setTarget('file',true);
      return saveToFile(false).then(function(ok){
        if(ok) toast('This presentation now saves to '+fileName,6000);
        return ok;
      });
    }).catch(function(e){
      if(!e||e.name!=='AbortError')
        toast('Could not use that file: '+((e&&e.message)||e));
      return false;
    });
  }
  /* ---- Asking where a new deck will live ----
     Every destination already exists behind the chevron beside Save, but
     a deck used to default silently to browser storage, and learning it
     has a quota at the moment it fills is the worst time. So a new file's
     one question (57g askNewFileName) asks it too, until it has been
     answered once: answering writes TGKEY, and the presence of TGKEY is
     the whole condition. */
  function saveTargetAsked(){return !!lsGet(TGKEY);}
  /* Where a file may be kept: [key, its words, what it means]. "For now"
     and a warning on the browser's: the one answer that can lose work,
     though still the right one for someone who just wants to start. */
  function saveWhereOpts(){
    var l=[];
    if(APP.mode==='app') l.push(['project','In the notebooks\u2019 folder','']);
    if(canPickDir) l.push(['folder','A folder on this computer',
      'No size limit']);
    l.push(['browser','This browser, for now',
      'Lost if you clear your browsing data']);
    return l;
  }
  function saveWhereTake(k){
    if(k==='project') setTarget('project');
    /* no folder after all: the file is made and stays in this browser,
       and the next new file asks again */
    else if(k==='folder') chooseSaveFolder(function(){
      toast('No folder chosen, so this file is kept in this browser',7000);});
    else {
      setTarget('browser');
      toast('Kept in this browser, not in a file',7000);
    }
  }
  /* not answered yet (a folder already answers it) */
  function saveWhereAsks(){return !saveTargetAsked()&&!deckDirName;}
  /* what each place means, behind the question's "?" */
  function saveWhereHelp(){
    return (APP.mode==='app'?'In the notebooks\u2019 folder: saved next to the '
      +'notebook it came from.\n\n':'')
      +(canPickDir?'A folder on this computer: new presentations save there too, '
        +'with no '
        +'size limit.\n\n':'')
      +'This browser: no file. Clearing the browser’s site data loses the '
      +'file, and space is limited.\n\nChange it with ▾ beside Save.';
  }
  var AUTOKEY='semopts:'+SCOPE+':autosave';
  /* How often to autosave, not just whether. It is a countdown that can be
     read and set. "Off" is the same fact as the on/off flag, so both
     controls write one setting and cannot disagree. */
  var AUTOSECKEY='semopts:'+SCOPE+':autosecs';
  var autosaveOn=lsGet(AUTOKEY)!=='0';
  /* any whole number of seconds, typed or stepped */
  var autoSecs=(function(){
    var n=parseInt(lsGet(AUTOSECKEY),10);
    return n>=2&&n<=3600?n:15;
  })();
  /* ...or after every so many edits (each one Ctrl+Z would undo). A
     two-minute backstop still writes work that never ends an edit, such
     as a long paragraph typed without leaving its box. */
  var AUTOMODEKEY='semopts:'+SCOPE+':automode';
  var AUTOEDKEY='semopts:'+SCOPE+':autoedits';
  var autoMode=lsGet(AUTOMODEKEY)==='edits'?'edits':'time';
  var autoEditsN=(function(){
    var n=parseInt(lsGet(AUTOEDKEY),10);
    return n>=1&&n<=500?n:10;
  })();
  var autoEdits=0,AUTO_BACKSTOP_MS=120000;
  function autoEditCount(){autoEdits++;}
  var autoTimer=null,autoDue=0,autoTick=null;
  function autoSecsLabel(s){
    return s<60||s%60?(s+' seconds'):((s/60)+' minute'+(s>60?'s':''));
  }
  /* The browser is a destination too. Its deck is written to localStorage
     300ms after every keystroke by scheduleDraftWrite; this stamps that
     write so the readout and the autosave control work on this target. */
  function autoSaveBrowser(){
    flushTextEdits();
    flushDraftWrite();
    if(lsIsFull()){status();return;}
    saveStamp=new Date();saveKind='auto';source='saved';
    saveWhere='browser';
    status();
  }
  function cancelAutosave(){
    clearTimeout(autoTimer);autoTimer=null;autoDue=0;
    clearInterval(autoTick);autoTick=null;
  }
  /* ---- Not during the talk ----
     An edit made just before Present arms the autosave and the 20-second
     consolidation, and both would fire mid-talk and freeze the page. A
     write to the project or a file waits for the show to end and then runs
     when the page is idle. The browser's own copy is not held back: it is
     the draft, flushed when the show starts and on every edit since. */
  var savesHeld=null;
  function presenting(){
    return mode==='view'&&typeof deckEl!=='undefined'&&deckEl&&!deckEl.hidden;
  }
  function holdSave(embed){
    savesHeld=savesHeld||{auto:false,embed:false};
    if(embed) savesHeld.embed=true; else savesHeld.auto=true;
  }
  function releaseSaves(){
    var h=savesHeld; savesHeld=null;
    if(!h) return;
    (window.requestIdleCallback||function(f){return setTimeout(f,300);})(
      function(){
        if(presenting()){savesHeld=h;return;}   /* another show began */
        /* the consolidation writes everything the autosave would, so
           when both were held it is the one write */
        if(h.embed&&saveTarget==='project'&&APP.mode==='app'&&autosaveOn)
          saveToProject(true,true);
        else if(h.auto&&!autoTimer) autoSaveNow();
      },{timeout:3000});
  }
  /* ...but the edit made just before Present is written as the show
     STARTS, not held for its end: a talk ended by closing the tab or the
     lid never reaches releaseSaves, and that edit then lived nowhere but
     this browser's draft. Only the plain autosave -- the consolidation,
     the heavy one, still waits for the end of the talk. It runs once the
     first slide has painted, so Present is not slower for it (a frame,
     or a quarter second where frames are not drawn: a hidden tab). */
  function saveBeforeShow(){
    if(!autoTimer||saveTarget==='browser') return;
    cancelAutosave();
    var done=false;
    function go(){
      if(done) return; done=true;
      if(saveTarget==='file') saveToFile(true);
      else if(saveTarget==='project'&&APP.mode==='app') saveToProject(true);
      renderAutoTick();
    }
    requestAnimationFrame(function(){setTimeout(go,0);});
    setTimeout(go,250);
  }
  function autoSaveNow(){
    autoTimer=null;autoDue=0;autoEdits=0;
    clearInterval(autoTick);autoTick=null;
    if(saveTarget!=='browser'&&presenting()){holdSave(false);return;}
    if(saveTarget==='file'){
      /* another file asked for this save, and the one on screen has all
         there is: only looking at a file never writes it */
      if(!(source==='saved'&&fileHandle&&!fileWaits)) saveToFile(true);
    }
    else if(saveTarget==='project'&&APP.mode==='app') saveToProject(true);
    else autoSaveBrowser();
    renderAutoTick();
  }
  /* every request for a save (scheduleAutosave) against the last that
     reached the project: the idle consolidation writes nothing when
     the two agree and no deck owes the file a copy */
  var projAsked=0,projAnswered=0;
  /* `soon` (ms): a deck just made (deckMadeNew) is written that soon, at
     idle, not at the end of the interval. A countdown due later is
     brought forward, never put back. */
  function scheduleAutosave(soon){
    projAsked++;
    /* a guide's practice file is written nowhere but the drafts */
    if(typeof gdScratchHeld==='function'&&gdScratchHeld()){
      cancelAutosave();renderAutoTick();return;
    }
    /* nor is a visited one, anywhere (57z3) */
    if(typeof visitHeld==='function'&&visitHeld()){
      cancelAutosave();renderAutoTick();return;
    }
    /* nor is a file with a guide's practice slide in it: the guide's end
       asks for the save */
    if(typeof gdPracticeOn==='function'&&gdPracticeOn()){
      cancelAutosave();renderAutoTick();return;
    }
    /* a remembered file autosaves too — silently, and only while the
       browser still grants write permission (after a reload it waits for
       the first Save click, which carries the user gesture it needs) */
    if(!autosaveOn||!autoSecs
      ||(saveTarget==='project'&&APP.mode!=='app')){
      cancelAutosave();renderAutoTick();return;
    }
    /* in edits mode, reaching the count means a save in a moment */
    if(autoMode==='edits'&&autoEdits>=autoEditsN) soon=Math.min(soon||400,400);
    var span=autoMode==='edits'?AUTO_BACKSTOP_MS:autoSecs*1000;
    if(soon>0&&soon<span&&(!autoTimer||autoDue-Date.now()>soon)){
      clearTimeout(autoTimer);
      autoDue=Date.now()+soon;
      var t=autoTimer=setTimeout(function(){
        var idle=window.requestIdleCallback
          ||function(f){return setTimeout(f,0);};
        /* still this countdown: a Save or a show since cancelled it */
        idle(function(){if(autoTimer===t) autoSaveNow();},{timeout:2000});
      },soon);
    }
    /* A timer, not a debounce: a countdown already running is left to
       finish, or "every 5 minutes" would never arrive while you typed —
       which is the only stretch of time it is there for. */
    if(!autoTimer){
      autoDue=Date.now()+span;
      autoTimer=setTimeout(autoSaveNow,span);
      clearInterval(autoTick);
      /* The interval is visible in the label. A seconds countdown made
         the whole save area twitch once a second and added no useful
         information while somebody was typing. */
    }
    /* Put the figures back. The short autosave is deliberately refs-only,
       because embedding rewrites megabytes to a synced disk on every
       keystroke, but it is also the last writer and would leave a
       self-contained file refs-only. So a second, lazier timer
       consolidates once typing has stopped for about 20 seconds. */
    embedSoon();
  }
  var embedTimer=null;
  function embedSoon(){
    clearTimeout(embedTimer);
    embedTimer=setTimeout(function(){
      if(saveTarget==='project'&&APP.mode==='app'&&autosaveOn){
        if(presenting()){holdSave(true);return;}   /* after the talk */
        saveToProject(true,true);
      }
    },20000);
  }
  /* "15s", "1m" or "off": the File row and the bar's chip show the same
     short text */
  function autoShort(on){
    if(!on) return 'off';
    if(autoMode==='edits') return autoEditsN+' edit'+(autoEditsN===1?'':'s');
    return autoSecs<60||autoSecs%60?(autoSecs+'s'):((autoSecs/60)+'m');
  }
  function autoSaysLong(){
    return autoMode==='edits'?('after every '+autoEditsN+' edit'
      +(autoEditsN===1?'':'s')):('every '+autoSecsLabel(autoSecs));
  }
  function renderAutosaveItem(){
    /* Two controls, one state: the File menu, and the top bar, where it
       can be read without opening a menu. */
    var on=autosaveOn&&!!autoSecs;
    var mi=$('#mi-autosave');
    if(mi){
      /* not in File: the Save button shows it and its menu sets it */
      mi.hidden=true;
      mi.textContent='Autosave: '+autoShort(on);
      mi.title=on?('Saving '+autoSaysLong()):'Autosave is off';
    }
    /* the Save button shows it and the menu beside it sets it */
    var sb=$('#dc-save');
    if(sb){
      var lab=bic('reload')+' '+(on
        ?'<span class="qat-long">Autosave</span><span class="qat-short">'
          +'Auto</span> '+autoShort(on)
        :'Save');
      /* (saying Saved, it comes back to these when that is over) */
      if(sb.__lab!==lab&&!sb.classList.contains('sv-saved')){
        sb.__lab=lab;sb.innerHTML=lab;}
      sb.classList.toggle('sv-auto',on);
    }
    autoMenuFill();
    var qa=$('#qat-auto');
    if(qa){
      qa.hidden=true;
      /* the reload icon plus a two-width label: fitQat's compaction rung
         swaps "Autosave" for "Auto" — shortened, never hidden. The
         countdown is its own span so the tick can rewrite four
         characters a second without re-measuring the bar. */
      qa.innerHTML=bic('reload')
        +' <span class="qat-long">Autosave</span>'
        +'<span class="qat-short">Auto</span> '+autoShort(on)
        +'<span class="qat-tick" id="qat-tick"></span>';
      qa.setAttribute('aria-pressed',on?'true':'false');
      qa.title=on
        ?('Saving to '+whereSaved()+' '+autoSaysLong()
          +'. Click to change.')
        :'Autosave is off. Click to turn it on.';
      renderAutoTick();
      /* the label just changed width — re-judge the thin bar */
      requestAnimationFrame(fitQat);
    }
  }
  /* A save the user pressed is shown on the button. For a moment it says
     Saved, at the width it had: the row is fitted, and a narrower button
     would move everything after it. Called by saveMirror, so every kind
     of save takes it from the one stamp. */
  var saveFlashT=0;
  function saveFlash(){
    var sb=$('#dc-save'); if(!sb) return;
    if(!sb.classList.contains('sv-saved'))
      sb.style.minWidth=sb.offsetWidth+'px';
    clearTimeout(saveFlashT);
    sb.classList.add('sv-saved');
    sb.__lab='';sb.innerHTML=bic('tick')+' Saved';
    saveFlashT=setTimeout(function(){
      sb.classList.remove('sv-saved');sb.style.minWidth='';
      sb.__lab='';renderAutosaveItem();
    },1600);
  }
  /* the countdown, and only the countdown: no innerHTML, no fitQat. A
     once-a-second re-measure of a fourteen-control bar is how a visible
     timer turns into a stutter. */
  function renderAutoTick(){
    var t=$('#qat-tick');
    if(!t) return;
    t.textContent='';
  }
  /* One writer for both doors. secs===0 is "off" and leaves the chosen
     interval remembered, so turning it back on restores it. */
  function setAutosave(secs){
    autosaveOn=!!secs;
    if(secs) autoSecs=secs;
    lsSet(AUTOKEY,autosaveOn?'1':'0');
    lsSet(AUTOSECKEY,String(autoSecs));
    cancelAutosave();
    renderAutosaveItem();renderSaveBtn();status();
    if(autosaveOn){
      scheduleAutosave();
      toast('Autosaving to '+whereSaved()+' '+autoSaysLong());
    } else toast('Autosave is off. Press Save to save your changes');
  }
  /* by time or by edits, and how many */
  function setAutoMode(mode,n){
    autoMode=mode==='edits'?'edits':'time';
    lsSet(AUTOMODEKEY,autoMode);
    if(autoMode==='edits'&&n>=1){
      autoEditsN=Math.min(500,Math.round(n));lsSet(AUTOEDKEY,String(autoEditsN));}
    if(autoMode==='time'&&n>=2) autoSecs=Math.min(3600,Math.round(n));
    autoEdits=0;
    setAutosave(autoSecs);
  }
  /* the picker: a menu behind the button's aria-haspopup. Floated like
     every other menu in this bar so the qat's scroll floor cannot clip
     it. */
  /* Save's menu sets how often to autosave: every so many seconds, after
     every so many edits, or off, with the numbers typed or stepped
     (#sv-auto in deck.html). Drawn from the settings, never over a number
     being typed. */
  function autoMenuFill(){
    var on=autosaveOn&&!!autoSecs;
    [['sv-am-time',on&&autoMode==='time'],['sv-am-edits',on&&autoMode==='edits'],
     ['sv-am-off',!on]].forEach(function(p){
      var r=$('#'+p[0]); if(r&&r.checked!==p[1]) r.checked=p[1];});
    [['sv-secs',autoSecs],['sv-edits',autoEditsN]].forEach(function(p){
      var i=$('#'+p[0]);
      if(i&&document.activeElement!==i&&i.value!==String(p[1]))
        i.value=String(p[1]);
    });
  }
  (function(){
    function num(id,lo,hi){
      var i=$('#'+id),v=i?parseInt(i.value,10):NaN;
      return v>=lo?Math.min(hi,v):null;
    }
    function pick(mode){
      if(mode==='off'){setAutosave(0);return;}
      var n=mode==='edits'?num('sv-edits',1,500):num('sv-secs',2,3600);
      setAutoMode(mode,n);
    }
    ['time','edits','off'].forEach(function(m){
      var r=$('#sv-am-'+m);
      if(r) r.addEventListener('change',function(){if(r.checked) pick(m);});
    });
    [['sv-secs','time'],['sv-edits','edits']].forEach(function(p){
      var i=$('#'+p[0]); if(!i) return;
      i.addEventListener('change',function(){pick(p[1]);});
      /* typing a number is the menu's, not the editor's shortcuts */
      i.addEventListener('keydown',function(e){
        keysHeld(e);
        if(e.key==='Enter'){e.preventDefault();pick(p[1]);}
      });
      i.addEventListener('click',function(e){e.stopPropagation();});
    });
    var box=$('#sv-auto');
    if(box) box.addEventListener('click',function(e){e.stopPropagation();});
  })();
  (function(){
    var btn=$('#qat-auto'),menu=$('#qat-auto-menu');
    if(!btn||!menu) return;
    function close(){overlayHide(menu);}
    function build(){}
    btn.addEventListener('click',function(e){
      e.stopPropagation();
      if(menu.hidden){
        build();overlayShow(btn,menu);floatMenu(btn,menu);
      } else overlayHide(menu);
    });
    /* No outside-click closer here: overlayShow registers the menu with
       the single overlay owner, whose document-click handler closes it on
       an outside click and whose capture-phase Escape handler closes it on
       Escape. */
  })();
  var miAuto=$('#mi-autosave');
  if(miAuto) miAuto.addEventListener('click',function(){
    closeMenu();
    setAutosave(autosaveOn?0:autoSecs);
  });

  /* always-visible Save button; the File menu keeps the rest */
  var saveBtn=$('#dc-save');
  function renderSaveBtn(){
    /* File's "Save in the notebooks' folder" is there where File's Save
       does not already save there */
    var beside=$('#mi-save');
    if(beside&&APP.mode==='app') beside.hidden=saveTarget==='project';
    if(!saveBtn) return;
    if(saveTarget==='file'){
      saveBtn.setAttribute('data-tip','Save to '
        +(fileName||'a .junoview file you choose')+' (Ctrl+S)');
    } else if(saveTarget==='project'&&APP.mode==='app'){
      saveBtn.setAttribute('data-tip',
        'Save to junoview_project.json (Ctrl+S)');
    } else {
      saveBtn.setAttribute('data-tip','Kept in this browser as you edit. ▾ saves '
        +'it as a file'
        /* the browser was asked to keep it (keepStorage) and refused */
        +(storeKept===false?'. The browser may clear it when it runs out of '
          +'space':''));
    }
    saveBtn.removeAttribute('title');
  }
  /* ---- Closing with unsaved changes asks ----
     The browser copy is written as you type, so nothing is lost inside the
     browser. But a deck whose home is a file or the project file has
     changes that are not there until the next Save or autosave lands, and
     a full browser keeps nothing. Closing the tab, reloading and closing
     the deck's row in the rail ask in those cases and nowhere else. */
  /* ---- A deck left for another still reaches its home ----
     The autosave countdown, the readout and the leave guard belong to the
     deck on screen. Leaving a deck settles what it owes first. An edit its
     home has not had makes it owed: to the project file, by the ledger
     kept for collections (64b cpsLeaving, written lean from its draft at
     idle and carried by every save meanwhile), or to its own file, by
     fileOwed below. The countdown belonged to the deck left, so it stops.
     The readout and the leave guard count every deck still owed
     (owedElsewhere). A deck gone back to before its write went out takes
     its own autosave back (deckArriving). A deck kept in this browser owes
     nothing, since its draft is its home. Every path that puts another
     deck on screen comes through here: loadPresentation,
     loadPresentationObj and the four New paths (50-review). */
  /* the presentation that was on screen in the editor when another took
     its place: what a new file that is not made after all goes back to
     (57g newFileDrop) */
  var deckLeft='',deckLeftAt=0;
  function deckOnStage(){return mode==='edit'&&!deckEl.hidden;}
  /* The words being typed are the file's they were typed in: their box is
     left before the file is. A menu keeps the caret where it was, so New
     pressed in one left the box open; shut as the next file was drawn, it
     counted as that file's first change, and a new file nobody had
     touched was kept. */
  function deckEndTyping(){
    if(typeof chartDlgLeave==='function') chartDlgLeave();
    var ae=document.activeElement;
    if(ae&&ae.isContentEditable&&deckEl.contains(ae)){
      try{ae.blur();}catch(e){}
    }
    flushTextEdits();
  }
  /* `to`: the file that comes next. The same one loaded again is not left,
     and what is open over it stays. */
  function deckLeaving(to){
    /* a guide's practice slide goes before the file is left */
    if(typeof gdLeaving==='function') gdLeaving();
    if(!(to&&pres&&pres.name===to)){
      if(typeof jnShut==='function') jnShut();
      if(typeof overShut==='function') overShut();
    }
    /* a view's bar goes with the view, its last change taken first */
    if(pres&&pres.kind==='view'&&typeof window!=='undefined'
       &&window.SemApp&&window.SemApp.exitStyling) window.SemApp.exitStyling();
    /* (typeof: tests run this lifted, with no editor around it) */
    deckLeft=(pres&&pres.name&&typeof deckOnStage==='function'
      &&deckOnStage())?pres.name:'';
    deckLeftAt=typeof cur==='number'?cur:0;
    if(!pres||!pres.name) return;
    /* where it is scrolled to, for coming back to it (54b) */
    if(typeof viewKeep==='function') viewKeep();
    if(typeof deckEndTyping==='function') deckEndTyping();
    if(typeof liveLeaving==='function') liveLeaving();
    flushDraftWrite();
    if(typeof histKeep==='function') histKeep();
    /* a logbook's zoom, for coming back to it (57h lbZoomKeep) */
    if(typeof lbZoomKeep==='function') lbZoomKeep();
    var owes=source==='draft'&&!!editedDecks[pres.name];
    if(owes) cancelAutosave();
    /* deleted, its draft with it (deletePresByName): nothing to owe. Nor
       has a visited file a home to be owed to (57z3) */
    if(draftGet(pres.name)==null) return;
    if(typeof visitIs==='function'&&visitIs(pres.name)) return;
    cpsLeaving();
    if(owes&&saveTarget==='file') fileOwe(pres.name);
  }
  function deckArriving(){
    var nm=pres&&pres.name;
    if(!nm) return;
    if(typeof gdArriving==='function') gdArriving();
    /* the Present tab's two switches are this presentation's */
    if(typeof presentRowsSync==='function') presentRowsSync();
    /* a folder's page follows the file on screen, and goes when that file
       is not in the folder */
    if(typeof folderPageFollow==='function') folderPageFollow();
    /* its file was written while it was away, from the draft it opens
       from: saved. A deck kept in a file keeps its browser copy too, so
       the open read that copy as changes ("unsaved — saving…", with
       nothing to save) */
    var held=fileHolds[nm];delete fileHolds[nm];
    if(held!=null&&source==='draft'&&held===draftGet(nm)) source='saved';
    /* nor has one unchanged since its file was last read or written here */
    if(fileAsLeft(nm)) source='saved';
    /* its file may be newer than the copy here */
    if(typeof fileLook==='function') setTimeout(fileLook,0);
    /* a deck its folder does not hold yet is written now, or its readout
       says what it waits on (saveToFile's fileWaits) */
    if(!editedDecks[nm]&&!fileOwed[nm]&&deckHomeOf(nm)==='file'
       &&deckWhere(nm).kind==='waiting'){
      scheduleAutosave(1500);return;
    }
    if(!editedDecks[nm]||!(fileOwed[nm]||cpsColOwed[nm])) return;
    /* its own save writes it now: fileOwed lets go, and the ledger skips
       the deck on screen once it is edited (64b cpsColWrite) */
    delete fileOwed[nm];
    scheduleAutosave(1500);
  }
  /* name -> 1 (to be written at idle) or 'wait' (no file chosen yet, or
     the browser's write permission lapsed: only a click on Save in that
     deck can write it) */
  var fileOwed={},fileOwedT=null;
  /* name -> the draft text its file was last written from here */
  var fileHolds={};
  function fileOwe(nm){fileOwed[nm]=1;fileOwedSoon(1500);}
  function fileOwedSoon(ms){
    clearTimeout(fileOwedT);fileOwedT=null;
    if(!autosaveOn||!autoSecs) return;   /* off: Save in that deck writes it */
    fileOwedT=setTimeout(function(){
      fileOwedT=null;
      (window.requestIdleCallback||function(f){return setTimeout(f,0);})(
        fileOwedWrite,{timeout:2000});
    },ms);
  }
  /* resolves when every write it started has landed or failed */
  function fileOwedWrite(){
    var out=[];
    Object.keys(fileOwed).forEach(function(nm){
      if(pres&&pres.name===nm) return;   /* on screen: its own autosave */
      var raw=draftGet(nm),d=loadDraft(nm);
      if(!d){delete fileOwed[nm];return;}   /* deleted meanwhile */
      /* A binder is no file of its own: its folder's group file is
         written by folderOwe. Written here like any deck, it would leave
         "<binder>.junoview.html" empty in the default folder. */
      if(d.kind==='binder'){delete fileOwed[nm];return;}
      var h=fileHandles[nm]||null,made=null;
      /* being renamed: written when that is done, to the file it has then */
      if(h&&h.__jvMoving){
        h.__jvMoving.then(function(){fileOwedSoon(1500);});return;}
      out.push((h?Promise.resolve(h):deckDir?folderFile(true,nm):Promise.resolve(null))
        .then(function(h){
          made=h;
          if(!h) return false;
          return permOK(h).then(function(ok){
            if(!ok) return false;
            /* its versions go too (a store that will not answer writes
               the file without them). `d` is the presentation the file is
               written for; the versions' pictures are judged against the
               pictures `d` holds. */
            return hfLoad(nm,d).then(function(){return true;});
          }).then(function(ok){
            if(!ok) return false;
            var txt=junoviewFileHtml(d,h.name||'',
              {member:(typeof folderMemberOf==='function')
                ?folderMemberOf(nm,h):''}),madeAt=Date.now();
            return fileElsewhere(nm,h).then(function(){
              return h.createWritable();
            }).then(function(w){
              return Promise.resolve(w.write(txt))
                .then(function(){return w.close();});
            }).then(function(){
              return fileNoted(nm,h,txt,madeAt);
            }).then(function(){
              delete h.__jvFresh;
              deckMetaSet(nm,{saved:Date.now(),home:'file',
                file:h.name||''});
              projCopyOf(d);
              /* ...and the project's other files, when File size's
                 settings changed since they were written */
              if(typeof folderFormFollow==='function')
                folderFormFollow(nm,true);
              /* its row names the file now */
              if(typeof homesRedraw==='function') homesRedraw();
              fileHolds[nm]=raw;
              /* its draft changed while the write was out (a link
                 following a rename): owed still, written again */
              if(draftGet(nm)===raw) delete fileOwed[nm];
              else fileOwedSoon(1500);
              return true;
            });
          });
        }).then(function(wrote){
          if(!wrote&&fileOwed[nm]) fileOwed[nm]='wait';
          if(!wrote) fileDropFresh(nm,made);
          status();
          return !!wrote;
        },function(){
          fileDropFresh(nm,made);
          fileOwedSoon(15000);status();return false;}));
    });
    return Promise.all(out);
  }
  /* ---- Save just this one, or the whole group ----
     The arrow beside Save, when this presentation has others with it (the
     ones linked into it, or the group it is shown in). Saving the group
     saves this one, then writes each of the others where it lives, the
     project file or its own file, instead of at the next idle moment. One
     kept in this browser is already saved, since its browser copy is its
     home. */
  function saveGroupNames(){
    if(!pres) return [];
    var bn=(typeof binderOn==='function')?binderOn():'';
    var r=bn?binderRec(bn):null;
    var names=r?[bn].concat(r.members.map(function(m){return m.deck;}))
      :(typeof partLinksOf==='function'?partLinksOf(pres):[]);
    return names.filter(function(n,i){
      return n&&n!==pres.name&&names.indexOf(n)===i&&!!presentationByName(n);});
  }
  var saveOut=null;   /* the last Save's own answer: false, not written */
  function saveGroup(){
    var names=saveGroupNames();
    if(!saveBtn) return;
    /* a linked slide edited here goes back to its presentation first */
    flushDraftWrite();
    saveOut=null;
    saveBtn.click();
    if(!names.length) return;
    var own=saveOut,on=pres.name||'',
      bn=(typeof binderOn==='function')?binderOn():'';
    /* fileOwedWrite writes without asking (permOK), so after a browser
       restart with the folder's grant lapsed nothing is written. The click
       is the one moment a lapsed grant can be asked for again, so it is
       asked for here. Then each file is written once and the toast names
       any that were not. */
    var files=[],proj=[];
    names.forEach(function(nm){
      if(!draftGet(nm)) return;
      var home=deckHomeOf(nm);
      if(home==='file'){fileOwed[nm]=1;files.push(nm);}
      else if(home==='project'&&APP.mode==='app'){cpsColKept(nm);proj.push(nm);}
    });
    var asks=[];
    if(files.length&&deckDir) asks.push(permAsk(deckDir));
    files.forEach(function(nm){
      if(fileHandles[nm]) asks.push(permAsk(fileHandles[nm]));});
    Promise.all(asks).then(function(){
      return Promise.all([files.length?fileOwedWrite():null,
        proj.length?cpsColWrite().then(function(r){return r!==false;},
          function(){return false;}):true,own]);
    }).then(function(r){
      var bad=files.filter(function(nm){return !!fileOwed[nm];})
        .concat(r[1]?[]:proj);
      function said(n){
        return '“'+(deckShownName(n)||'this presentation')+'”';}
      var me=bn?'the project “'+bn+'”':said(on),lost=r[2]===false;
      if(!bad.length){
        /* the file on screen was not written: its Save has said why */
        if(!lost) toast('Saved '+me+(bn?'':' and '+(names.length===1
          ?said(names[0]):(names.length+' others'))),5000);
        return;
      }
      if(lost) bad.unshift(on);
      toast((lost?'Not saved: ':'Saved '+me+', but not ')
        +bad.map(said).join(lost?', ':' or ')+': '
        +(bad.length===1?'its file':'their files')+' could not be written',
        9000);
    },function(e){
      toast('Not all of them saved: '+((e&&e.message)||e),8000);
    });
  }
  function saveGroupSync(){
    /* in a binder, Save saves the binder (every file in it) and one
       presentation alone is Save just to a file. The two rows are a linked
       talk's. */
    var bn=(typeof binderOn==='function')?binderOn():'';
    var names=saveGroupNames(),on=!bn&&names.length>0;
    ['#sv-head','#sv-this','#sv-group'].forEach(function(s){
      var el=$(s); if(el) el.hidden=!on;});
    /* with a group, its two rows take Save now's place */
    var nw=$('#sv-now'); if(nw) nw.hidden=on;
    if(nw){
      var label=bn?'Save project now':'Save now';
      var txt=nw.querySelector('.sv-now-label');
      if(txt&&txt.textContent!==label) txt.textContent=label;
    }
    var g=$('#sv-group');
    if(g&&on) g.title='Also saves '+names.map(function(n){
      return '“'+n+'”';}).join(', ');
  }
  /* ---- A deck waiting for its home gets there ----
     A deck whose home is the project or a folder that does not hold it yet
     (deckWhere 'waiting': the page closed before its first write, the
     folder's grant lapsed, or it was kept here before it had a home on
     record) would stay in this browser's drafts until opened and edited.
     It is written wherever nobody has to be asked: the project at once, by
     the ledger (64b cpsColKept); the folder when the browser allows it, at
     boot if the grant has held, else after the next Save that was allowed
     to write into it. Called when the drafts are in (10-decks
     deckHomesBoot), when the folder is back, after a Save into a file, and
     by a waiting deck being opened (deckArriving). One with no folder to
     go to waits for its own Save, and its row says so. */
  function deckHomesOwe(){
    if(!draftsLoaded) return;
    var on=(pres&&pres.name)||'',files=[];
    draftNames().forEach(function(nm){
      /* a project's record is dropped from here once the file has it */
      if(APP.mode==='app'&&!cpsColOwed[nm]&&savedDeck(projectPres,nm)
         &&isBinderPres(loadDraft(nm))){cpsColKept(nm);return;}
      if(deckWhere(nm).kind!=='waiting') return;
      if(deckMeta(nm).home==='project'){
        if(!cpsColOwed[nm]) cpsColKept(nm);
        return;
      }
      /* on screen: its own autosave writes it, or says what it waits on */
      if(nm===on){if(!autoTimer) scheduleAutosave(1500);return;}
      /* a deck left for another while the folder refused it is owed
         'wait' and nothing retried it, so it is tried now */
      if(deckDir&&fileOwed[nm]!==1) files.push(nm);
    });
    if(!files.length) return;
    /* only when it can be written now: owed and refused, every one would
       ask "leave site?" on every visit until a Save */
    permOK(deckDir).then(function(ok){
      if(!ok) return;
      files.forEach(function(nm){if(fileOwed[nm]!==1) fileOwe(nm);});
    });
  }
  /* a deck written where it lives while Home or the library is showing
     it: the row's words follow ("this browser, not yet in Talks" read on
     after the file was there). Once for a run of writes landing, and
     only what is on screen. */
  var homesRedrawT=null;
  function homesRedraw(){
    if(homesRedrawT) return;
    homesRedrawT=setTimeout(function(){
      homesRedrawT=null;
      if(document.body.classList.contains('welcoming')&&APP.refreshChrome)
        APP.refreshChrome();
      renderPresentationHub();   /* nothing, while the library is shut */
    },60);
  }
  /* the first deck, not the one on screen, whose home lacks an edit:
     {name, where, wait} -- `wait` when only that deck's own Save can
     write it now */
  function owedElsewhere(){
    var n=cpsColOwedName();
    if(n) return {name:n,where:'junoview_project.json',wait:false};
    var f=Object.keys(fileOwed||{}).filter(function(x){
      return !(pres&&pres.name===x);})[0];
    if(!f) return null;
    var h=fileHandles[f];
    return {name:f,where:(h&&h.name)||deckMeta(f).file||'its file',
      wait:fileOwed[f]==='wait'||!autosaveOn||!autoSecs};
  }
  function unsavedWhere(){
    /* a collection edited outside its own tab, or a deck left for another,
       not yet written where it lives */
    var o=owedElsewhere();
    if(o) return o.where;
    return deckUnsavedWhere();
  }
  /* the deck on screen's own: what closing it asks about (closeGuard).
     Another deck owed goes on being written whether this one closes. */
  function deckUnsavedWhere(){
    if(!pres||!pres.slides||!editsThisVisit) return '';
    if(typeof gdScratchHeld==='function'&&gdScratchHeld()) return '';
    if(typeof visitHeld==='function'&&visitHeld()) return '';
    /* a deck with no file yet goes into the folder, by name */
    if(saveTarget==='file') return source==='draft'
      ?(fileName||(deckDirName?('your '+deckDirName+' folder'):'a file')):'';
    if(saveTarget==='project'&&APP.mode==='app')
      return source==='draft'?'junoview_project.json':'';
    return draftsFull()?'nowhere':'';
  }
  function saveNow(){
    /* another window is editing it, so that window saves it */
    if(typeof winRefuse==='function'&&winRefuse()) return Promise.resolve(false);
    if(typeof visitHeld==='function'&&visitHeld()) return Promise.resolve(false);
    if(saveTarget==='file') return saveToFile(false);
    if(saveTarget==='project'&&APP.mode==='app') return saveToProject(false);
    return Promise.resolve(false);
  }
  /* resolves true when the deck may close: nothing unsaved, or saved
     now, or the loss accepted out loud */
  function closeGuard(nm){
    if(typeof jnShut==='function') jnShut();
    flushTextEdits();
    /* a guide's practice file was never anyone's work: it just goes */
    if(typeof gdScratchHeld==='function'&&gdScratchHeld()){
      closeDropChanges();
      return Promise.resolve(true);
    }
    var w=deckUnsavedWhere();
    if(!w) return Promise.resolve(true);
    nm=deckShownName(nm||pres.name)||'this presentation';
    if(w==='nowhere')
      return new Promise(function(res){
        askYes({title:'Close \u201c'+nm+'\u201d and lose its changes?',
          what:'These changes are not saved anywhere: this browser’s storage '
            +'is full.',
          ok:'Close and lose them',cancel:'Keep it open to save it',
          danger:true},function(y){res(y===true);});
      });
    return new Promise(function(res){
      askYes({title:'Save \u201c'+nm+'\u201d before closing?',
        what:'There are changes not yet saved to '+w+'.'
          +(fileHandles[pres.name]||savedByName(pres.name)?''
            :' Closing without saving removes it from this browser.'),
        ok:'Save and close',cancel:'Keep it open',
        alt:'Close without saving'},function(y){res(y);});
    }).then(function(y){
      if(y==='alt') return closeDropChanges().then(function(){return true;});
      if(y!==true) return false;
      return saveNow().then(function(ok){
        if(!ok) toast('Not closed, because the file could not be saved',6000);
        return !!ok;
      });
    });
  }
  window.addEventListener('beforeunload',function(e){
    try{flushTextEdits();}catch(err){}
    if(!unsavedWhere()&&!narrHolding()) return;
    e.preventDefault();
    e.returnValue='';   /* the browser's own "leave site?" prompt */
  });
  if(saveBtn) saveBtn.addEventListener('click',function(){
    if(!requireName()) return;
    /* Save on a guide's practice file keeps it as a file */
    if(typeof gdScratchKeep==='function') gdScratchKeep();
    if(saveTarget==='project'&&APP.mode==='app'){
      saveOut=saveToProject(false);return;}
    if(saveTarget==='file'){saveOut=saveToFile(false);return;}
    /* the typed word first: a paragraph still in the DOM is not in the
       deck, and Save must not report a state it did not save */
    flushTextEdits();
    var savedHist=histCapture(); /* also mints ids before serialisation */
    /* the draft store keeps it in memory at once and in IndexedDB a moment
       later, so only a refused IndexedDB write can fail it */
    var ok=draftSet(pres.name||'untitled',JSON.stringify(pres))
      &&!draftsFull();
    /* The pointer is convenient, not the save. Its quota result must not
       reverse or clear the outcome of writing the actual deck. */
    if(ok){
      try{localStorage.setItem(PFX+'last',pres.name||'untitled');}
      catch(e){}
      ssSet(PFX+'last',pres.name||'untitled');
    }
    if(!ok){
      /* Do not stamp a save that did not happen. A write that threw on
         quota must not render "saved to browser". */
      saveOut=Promise.resolve(false);
      status();
      toast('Not saved: the browser is full. File \u203a Download '
        +'a copy',11000);
      return;
    }
    /* Every explicit save is a version worth keeping, as with the
       notebook's snapshots. */
    if(savedHist){
      var snapNm=pres.name||'untitled',snapLen=savedHist.txt.length;
      snapTake('saved',savedHist).then(function(){
        return histIndexAt(snapNm);
      }).then(function(ix){
        /* In this browser the save and the autosave write the same draft,
           so the version a Save took is the saved copy, named here for
           Discard changes to go back to. A deduplicated snapshot leaves
           the newest entry holding the same text, so that is the one
           either way. A failed write names nothing. */
        var e=ix[ix.length-1];
        if(e&&e.len===snapLen) deckMetaSet(snapNm,{savedSnap:e.id});
      }).catch(function(){});
    }
    saveStamp=new Date();saveKind='manual';
    saveWhere='browser';
    deckMetaSet(pres.name||'untitled',{saved:Date.now(),
      home:'browser'});
    status();
    /* The toast says what just happened. Where it is kept and what the
       caret beside Save does are on the button's tooltip. */
    toast('Saved to this browser');
  });
  /* ---- the "Saved to" picker ---- */
  (function(){
    var btn=$('#dc-target'),menu=$('#target-menu');
    if(!btn||!menu) return;
    function close(){overlayHide(menu);}
    btn.addEventListener('click',function(e){
      e.stopPropagation();
      if(menu.hidden){
        saveGroupSync();
        renderTargetBtn(); /* the name and places as they are now */
        /* a page is told no path, but can ask whether a file is in here */
        if(saveTarget==='file'&&fileHandle&&deckDir&&deckDir.resolve)
          deckDir.resolve(fileHandle).then(function(p){
            var sw=$('#sv-where');
            if(p&&sw&&!menu.hidden) sw.textContent=deckDirName;
          }).catch(function(){});
        /* floated so the qat's scroll floor can never clip it */
        overlayShow(btn,menu);floatMenu(btn,menu);
      } else overlayHide(menu);
    });
    var now=$('#sv-now');
    if(now) now.addEventListener('click',function(){
      close();
      var bn=(typeof binderOn==='function')?binderOn():'';
      if(bn) saveGroup(); else if(saveBtn) saveBtn.click();
    });
    /* what to save */
    var svThis=$('#sv-this'),svGroup=$('#sv-group');
    if(svThis) svThis.addEventListener('click',function(){
      close();if(saveBtn) saveBtn.click();});
    if(svGroup) svGroup.addEventListener('click',function(){
      close();saveGroup();});
    var pj=$('#tg-project');
    if(pj) pj.addEventListener('click',function(){
      close();setTarget('project',true);
      toast('Saving now writes junoview_project.json');
    });
    var hr=$('#tg-here');
    if(hr) hr.addEventListener('click',function(){
      close();
      var bn=(typeof binderOn==='function')?binderOn():'';
      if(bn) folderSaveDisk(bn,true); else chooseThisFile();
    });
    var ol=$('#sv-openloc');
    if(ol) ol.addEventListener('click',function(){
      close();
      var bn=(typeof binderOn==='function')?binderOn():'';
      svOpenAt(bn?folderDirOf(bn):fileHandle);
    });
    var odf=$('#sv-opendef');
    if(odf) odf.addEventListener('click',function(){close();svOpenAt(deckDir);});
    var sal=$('#sv-alone');
    if(sal) sal.addEventListener('click',function(){close();svSaveAlone();});
    /* the name, typed: Enter or leaving the box renames the presentation
       and so its file (renamePresentation -> fileRename); Escape puts it
       back */
    var nmIn=$('#sv-name');
    if(nmIn){
      var nmDone=function(){
        var v=nmIn.value.trim().replace(/\.junoview(\.html)?$/i,'');
        /* in a binder, the binder's name */
        var bn=(typeof binderOn==='function')?binderOn():'';
        if(bn){
          /* a project is renamed only when asked: every file in it is
             renamed too */
          nmIn.value=bn;
          if(v&&v!==bn) askYes({title:'Rename the project',
            what:'Rename the project \u201c'+bn+'\u201d to \u201c'+v
              +'\u201d? Its files are renamed with it.',ok:'Rename'},
            function(yes){
              if(!yes) return;
              var why=renamePresByName(bn,v);
              if(why&&typeof why==='string') toast(why,6000);
              nmIn.value=binderOn()||bn;
              renderTargetBtn();
            });
        }
        else if(pres&&v&&v!==nameOnScreen()&&!renameOnScreen(v))
          nmIn.value=nameOnScreen();
        renderTargetBtn();
      };
      nmIn.addEventListener('keydown',function(e){
        keysHeld(e);
        if(e.key==='Enter'){e.preventDefault();nmIn.blur();}
        else if(e.key==='Escape'){e.preventDefault();
          nmIn.value=nameOnScreen();nmIn.blur();}
      });
      nmIn.addEventListener('change',nmDone);
    }
    /* pick the folder, and everything after it goes there */
    var fd=$('#tg-folder');
    if(fd) fd.addEventListener('click',function(){close();chooseSaveFolder();});
    /* The folder is remembered between visits, like the file, and kept
       whether or not the browser lets it be written yet. Kept only when
       it could be read: a new browser session, whose grants have all
       lapsed, would otherwise have no folder, and every new deck would
       read "click Save to choose the file". Kept, the autosave says it is
       waiting on one click (saveToFile, fileWaits 'perm'), which is the
       browser's own "allow" for the folder (folderFile's permAsk). */
    idbGet(DKEY).then(function(d){
      if(!d) return;
      deckDir=d;deckDirName=d.name||deckDirName;
      lsSet(DNKEY,deckDirName);
      /* A remembered folder means local is the default, including for a
         presentation made after it was chosen. defaultSaveTarget reads the
         folder's name for that, so nothing is written here. A project
         build keeps writing junoview_project.json. */
      /* the default: a deck given this browser as its home by name keeps
         it, and the one on screen follows its own record */
      var home0=deckHomeOf((pres&&pres.name)||'');
      if(home0!==saveTarget){saveTarget=home0;status();}
      renderTargetBtn();renderSaveBtn();
      /* the decks waiting for this folder, now it is here */
      deckHomesOwe();
      if(typeof xtraBack==='function') xtraBack();
    }).catch(function(){});
    /* a file chosen on an earlier visit is still remembered */
    idbGet(HKEY).then(function(h){
      if(!h) return;
      return rememberedFileBoot(h,lsGet(HNKEY)||lsGet(PFX+'last')||'');
    }).catch(function(){});
    fileHandlesBoot();
    renderTargetBtn();
  })();
  /* ---- File size ----
     File > Make this file smaller (and "file size" in the command search) shows what
     this presentation's file weighs as it would be written now: the whole
     file, its pictures, the versions it carries and everything else, plus
     the two switches a file is written by. It is weighed when the dialog
     opens, on Refresh and when a switch changes, never on an edit.
     The switches are per browser and read when a file is written
     (fszOpts). Every writer of a .junoview.html asks them: Save and
     autosave, a project's files and group file, the one-file project
     download, Download a copy, a copy saved outside the project, a
     rename's rewrite, and the deck inside a standalone page. Live share
     sends its own text and does not.
     They are kept under one key for the browser, outside the drafts' own
     names. PFX is where presentations kept in this browser are named, so a
     switch stored there would be taken for a draft from an older build
     and moved away (draftsLoadLocal).
     The body is a list of rows (fszRows) drawn by one function, so a new
     setting is one more row. There are also rows for choosing among
     several options (the versions a file carries) and for what this
     browser keeps of the versions, with the button that moves an older
     Junoview's over. */
  function fszKept(){
    var o=null;
    try{o=JSON.parse(lsGet('junoview:file-size')||'null');}catch(e){o=null;}
    return (o&&typeof o==='object'&&!Array.isArray(o))?o:{};
  }
  function fszKeep(k,on){
    var o=fszKept();
    /* `hist` is one of three; the one a browser starts with is not
       written down */
    if(k!=='hist') o[k]=!!on;
    else if(on==='all'||on==='none') o.hist=on;
    else delete o.hist;
    lsSet('junoview:file-size',JSON.stringify(o),true);
  }
  function fszOnce(){return fszKept().once!==false;}
  function fszIndent(){return fszKept().indent===true;}
  /* In a project, a picture pasted or dropped from this computer stays in
     the presentation, as anywhere, and is listed with the rest under All
     images; filed as a picture of the project's images folder only once
     turned on. */
  function fszProjPics(){return fszKept().projpics===true;}
  /* A project kept as a folder keeps each picture once, in its own file
     there (on unless turned off). */
  function fszProjOnce(){return fszKept().projonce!==false;}
  /* Each new picture is made smaller as it is added (off unless turned
     on: the box a picture lands in is not the size it is used at). */
  function fszSmallNew(){return fszKept().smallnew===true;}
  /* What a file carries of its presentation's versions: 'all' is every
     version with every picture; 'lean' is every version without the
     pictures no longer in the presentation (the browser's starting
     choice); 'none' is no versions. Read when a file is written
     (deckFileText, 45-images.js hfFor). */
  function fszHist(){
    var h=fszKept().hist;
    return (h==='all'||h==='none')?h:'lean';
  }
  /* bytes, in words: gigabytes where a megabyte figure has four digits */
  function fszFmt(n){
    return n>=1073741824
      ?(n/1073741824).toFixed(n<10737418240?2:1)+' GB':partFmtBytes(n);
  }
  /* how this browser was told to write files, onto a writer's options */
  function fszOpts(o){o.once=fszOnce();o.indent=fszIndent();return o;}
  /* the bytes text is in a file (UTF-8) */
  function fszBytes(s){
    try{return new Blob([s]).size;}catch(e){return String(s).length;}
  }
  /* the bytes one table entry is: plain base64 is written as it is --
     its length and two quotes -- so a picture is counted without making
     its text again */
  function fszEntryBytes(s){
    if(s.lastIndexOf('data:',0)===0&&!/[^A-Za-z0-9.+\/=;:,_-]/.test(s))
      return s.length+2;
    return fszBytes(deckScriptSafe(JSON.stringify(s)));
  }
  /* What the file weighs. The object a save takes, once; the text a save
     would write, for the whole file's bytes; then the packer over the
     presentations and the versions apart, for what each part is and how
     often each long string is used. The same packer is used however the
     file is written, so the saving can be reported when it is off. */
  function fszMeasure(){
    var out=deckFileText({hist:1,obj:1},pres),o=fszOpts({safe:1});
    var m={once:o.once,indent:o.indent,whole:0,hist:fszHist(),histBytes:{}};
    var json=deckObjText(out,o);
    fszText=json;
    try{m.whole=fszBytes(junoviewFileHtml(pres));}
    finally{fszText=null;}
    /* What each choice of versions makes this file weigh. The one in use
       is the file as weighed. Each other is the same file with that
       choice's versions in it, made by the same writer. A picture that is
       in no presentation and not in memory is a stand-in where the picture
       would be written, and its true length (held in its name) is added
       for each time the stand-in is written. */
    var was=fszBytes(json);
    ['all','lean','none'].forEach(function(c){
      if(c===m.hist){m.histBytes[c]=m.whole;return;}
      var used={},o2={junoview:1,presentations:out.presentations};
      var h=hfHistory(out.presentations,c,{used:used});
      if(h) o2.history=h;
      var add=0,names=Object.keys(used);
      if(names.length){
        var hs=JSON.stringify(h),cnt={},mm,
          re=/JVM\/([ix][0-9a-z]+)\/([0-9a-f]{64})\//g;
        while((mm=re.exec(hs))){
          var nm=mm[1]+'-'+mm[2];
          cnt[nm]=(cnt[nm]||0)+1;
        }
        names.forEach(function(nm){
          var k=cnt[nm]||0;
          if(o.once&&k>1) k=1;
          add+=k*(vsNameLen(nm)-used[nm]);
        });
      }
      m.histBytes[c]=m.whole-was+fszBytes(deckObjText(o2,o))+add;
    });
    var pk=fszPacker(),rep=function(k,x){
      return typeof x==='string'?pk.enc(x):x;};
    var P=JSON.stringify(out.presentations,rep);
    pk.zone(1);
    var H=out.history?JSON.stringify(out.history,rep):'';
    /* 7: what form 2 costs before any string is shared -- 13 for the
       table's own key and brackets and 2 for the longer id of the block,
       less the 8 that `decks` is shorter than `presentations` */
    var pics=0,vers=H?fszBytes(deckScriptSafe(H)):0,saves=-7,shared=0;
    pk.tab.forEach(function(s,i){
      var L=fszEntryBytes(s),uL=pk.use[0][i],uH=pk.use[1][i],u=uL+uH;
      var R=7+String(i).length;        /* a name, as JSON writes it */
      var pic=s.lastIndexOf('data:',0)===0;
      if(o.once){
        if(!uL) vers+=L+1;             /* only the versions use it */
        else if(pic) pics+=L+1;
      } else {
        if(pic) pics+=uL*(L-2);
        vers+=uH*(L-2-R);
      }
      saves+=u*(L-2)-(L+1)-u*R;
      if(pic&&u>1) shared++;
    });
    m.pics=pics;m.vers=vers;
    m.rest=Math.max(0,m.whole-pics-vers);
    m.saves=Math.max(0,saves);m.shared=shared;
    /* indenting adds the same to either form: a line and its spaces for
       every value, counted on the text with its long strings taken out */
    var lean={junoview:2,presentations:JSON.parse(P)};
    if(H) lean.history=JSON.parse(H);
    m.indentAdds=JSON.stringify(lean,null,2).length
      -JSON.stringify(lean).length
      +(o.once&&pk.tab.length?pk.tab.length*5+3:0);
    return m;
  }
  /* Where the presentation on screen is kept, for the dialog's words.
     `file` is the name of the file a save writes. Where no save writes
     one, `kept` says where the presentation is and `copy` names the file
     File > Download a copy would write, which is what is weighed. `proj`
     is the project the presentation is in. */
  function fszHome(){
    var nm=(pres&&pres.name)||'presentation';
    var bn=(typeof projMine==='function')?projMine():'';
    if(bn){
      /* a project is a file for each of its files in its folder on this
         computer, or is kept in this browser */
      var b=binderRec(bn);
      var f=b?projBase(folderFileNames(b,folderIsOne)[nm]||''):'';
      f=f||deckFileName(nm);
      return folderDiskName(bn)?{file:f,proj:bn}
        :{file:'',copy:f,proj:bn,kept:'this browser only'};
    }
    if(saveTarget==='file') return {file:fileName||deckFileName(nm)};
    return {file:'',copy:deckFileName(nm),
      kept:saveTarget==='project'?'the project file, junoview_project.json'
        :'this browser only'};
  }
  /* The rows, in order: {head, why} starts a section; {figs} is the
     file's parts; {say, text(m)} a sentence; {check, label, get, set,
     why(m)} a switch. `m` is the weighing, or null while it is made. */
  function fszRows(){
    var kw=(pres&&kindWord(presKind(pres)))||'presentation';
    var h=fszHome();
    return [
      /* the file by its name, as Save's own menu names the file; where
         no save writes a file of the presentation, said so */
      h.file?{head:h.file+', if saved now'}
        :{head:h.copy+', if downloaded now',
          why:'This '+kw+' is kept in '+h.kept
            +(saveTarget==='project'&&!h.proj
              ?'. Save writes the project file, not measured here.'
              :'. Save writes no separate file.')},
      {figs:[
        ['fsz-whole','The whole file','','whole'],
        ['fsz-pics','Pictures, video and sound',
          'On the slides and inside kept notebook figures','pics'],
        ['fsz-vers','Versions kept in the file',
          'Earlier versions for History, and their pictures','vers'],
        ['fsz-rest','Everything else',
          'The words, the layout and the opening page','rest']]},
      /* the one thing most people come for, then the rest behind More */
      {button:'fsz-small',icon:'image',label:'Make pictures smaller',
        why:'Drops cropped parts, fits the resolution and stores as WebP.',
        run:function(){fszClose();picSmallAsk('deck');}},
      {more:'fsz-more',label:'More: how files are written'},
      {head:'This file'},
      {say:'fsz-saves',text:function(m){
        if(m.once) return m.saves
          ?'Each picture is written once. That makes this file '
            +partFmtBytes(m.saves)+' smaller'
            +(m.shared?': '+m.shared+(m.shared===1?' picture is'
              :' pictures are')+' used more than once, on the slides or '
              +'in the versions.':'.')
          :'Each picture is written once. No picture is used twice yet.';
        return m.saves
          ?'Each picture is written for every use. Writing each once would save '
            +partFmtBytes(m.saves)+'.'
          :'No picture in this file is used twice.';
      }},
      /* In a project a save writes the file on screen, and each other file
         only when it has changed. Once a setting has changed, the whole
         folder follows the next save (57v folderFormFollow), and the words
         say which of the two holds. */
      {head:'Every file saved from this browser',
        why:!h.file?''
          :!h.proj?'The next save writes '+h.file+' with these settings.'
          :folderFormDue(h.proj)?'The next save rewrites every file in “'
            +h.proj+'”.'
          :'Each file in “'+h.proj+'” uses these settings when saved.'},
      {check:'fsz-once',label:'Write each picture once',get:fszOnce,
        set:function(on){fszKeep('once',on);},
        why:function(){
          return 'Smaller files. Turn off only for a file that an older '
            +'Junoview has to open.';}},
      {check:'fsz-indent',label:'Put each value on a separate line',get:fszIndent,
        set:function(on){fszKeep('indent',on);},
        why:function(m){
          return 'For comparing two files line by line.'
            +(m?' Adds about '+partFmtBytes(m.indentAdds)+' to this file.'
              :'');}},
      /* what a file carries of the versions, one of three, each with what
         the choice makes this file weigh now */
      {radio:'fsz-hist',legend:'The versions a file carries',
        why:'History in this browser keeps every version either way.',
        get:fszHist,set:function(v){fszKeep('hist',v);},
        /* "every picture" writes pictures that are read from this
           browser's store first */
        after:function(){return hfLoad(pres&&pres.name);},
        options:[
          {v:'all',label:'Every version, with every picture',
            why:function(m){
              return 'A deleted or replaced picture stays in the file while a version '
                +'shows the picture.'+fszHistSays(m,'all');}},
          {v:'lean',label:'Every version, without the pictures that are '
            +'no longer in the presentation',
            why:function(m){
              return 'Old versions show a small placeholder for deleted '
                +'pictures.'+fszHistSays(m,'lean');}},
          {v:'none',label:'No versions',
            why:function(m){
              return 'Opened in another browser, History starts '
                +'empty.'+fszHistSays(m,'none');}}]},
      {head:'Versions kept in this browser',
        why:'After deleting, the browser can take a while to show the '
          +'space as free.'},
      {kept:'fsz-kept'},
      /* a picture pasted or dropped in a project is filed in the project
         (57w projPasteTakes) */
      {head:'Pictures in a project',
        why:'Kept in this browser, for every project.'},
      {check:'fsz-projpics',label:'Keep a pasted or dropped picture as a '
        +'picture of the project',get:fszProjPics,
        set:function(on){fszKeep('projpics',on);},
        why:function(){
          return 'New pictures go into the project’s images folder.';}},
      {check:'fsz-projonce',label:'Keep each picture of a project once, '
        +'in the project’s folder',get:fszProjOnce,
        set:function(on){fszKeep('projonce',on);},
        why:function(){
          return 'The files point to the project’s pictures instead of '
            +'holding copies. A downloaded file always holds the pictures.';}},
      /* the switch for new pictures (Make pictures smaller is at the top) */
      {head:'New pictures',
        why:'Kept in this browser, for every file.'},
      {check:'fsz-smallnew',label:'Make each new picture smaller as the '
        +'picture is added',get:fszSmallNew,
        set:function(on){fszKeep('smallnew',on);},
        why:function(){
          return 'Each picture is stored at the size shown. The '
            +'original stays in this browser for exports.';}}
    ];
  }
  /* what one choice of versions makes the file weigh, as a sentence */
  function fszHistSays(m,c){
    if(!m||!m.histBytes||m.histBytes[c]==null) return '';
    return ' This file '+(m.hist===c?'is ':'would be ')
      +partFmtBytes(m.histBytes[c])+'.';
  }
  /* What this browser keeps of the versions, and the versions an older
     Junoview kept, with the button that moves those over. `c` is the count
     (46b-version-store.js vsCount), null while it is being made. Each line
     names what it counts. */
  var fszCount=null,fszCountRun=0;
  function fszKeptLines(c){
    var nm=(pres&&pres.name)||'presentation',out=[];
    function vers(n){return n+(n===1?' version':' versions');}
    function decks(n){return n+(n===1?' presentation':' presentations');}
    if(!c) return [['fsz-kept-mine','Counting the versions kept in this '
      +'browser']];
    out.push(['fsz-kept-mine',c.mine.n
      ?'“'+nm+'”: '+vers(c.mine.n)+', '+fszFmt(c.mine.bytes)
      :'“'+nm+'”: no version is kept in this browser yet',
      c.mine.n,c.mine.bytes]);
    out.push(['fsz-kept-all','Every presentation: '
      +(c.all.n?vers(c.all.n)+' of '+decks(c.all.decks)+', '
        +fszFmt(c.all.bytes):'no version is kept in this browser yet'),
      c.all.n,c.all.bytes]);
    if(c.old.n) out.push(['fsz-kept-old','Old versions taking too much '
      +'space: '+vers(c.old.n)+' of '
      +decks(c.old.decks)+', at least '+fszFmt(c.old.chars)
      +'. Junoview moves these versions over while the page is '
        +'idle.',c.old.n,c.old.chars]);
    return out;
  }
  /* what the move is doing, or why it stopped */
  function fszMoveSays(c){
    if(vsMove.err==='full') return 'This browser’s storage is full. Nothing was '
      +'deleted.';
    if(vsMove.manual) return 'Moving the older versions: '+vsMove.moved
      +' moved'+(c&&c.old.n?', '+c.old.n+' to go.':'.');
    if(vsMove.err==='failed') return 'Some older versions could not be moved. '
      +'Nothing was deleted.';
    return '';
  }
  function fszKeptEl(){
    var c=fszCount,box=fszEl('div','fsz-kept');
    box.id='fsz-kept';
    fszKeptLines(c).forEach(function(l){
      var p=fszEl('p','fsz-keptline',l[1]);
      p.id=l[0];
      if(l[2]!=null) p.setAttribute('data-n',String(l[2]));
      if(l[3]!=null) p.setAttribute('data-bytes',String(l[3]));
      box.appendChild(p);
    });
    var say=fszEl('p','pz-why fsz-say',fszMoveSays(c));
    say.id='fsz-move-say';say.setAttribute('role','status');
    say.hidden=!say.textContent;
    box.appendChild(say);
    if(vsMove.manual||(c&&c.old.n)){
      var b=fszEl('button','dbtn');
      b.type='button';b.id='fsz-move';
      if(vsMove.manual){
        b.innerHTML=bic('stop')+' Stop moving the older versions';
        b.setAttribute('data-moving','1');
        b.disabled=!!vsMove.stop;
        b.addEventListener('click',function(){
          vsMoveStop();b.disabled=true;});
      } else {
        b.innerHTML=bic('versions')+' Shrink old versions now';
        b.title='Store the old versions in less space';
        b.addEventListener('click',function(){
          vsMoveNow().then(fszKeptSoon,fszKeptSoon);
          fszKeptSoon();
        });
      }
      box.appendChild(b);
    }
    /* presentations a project set aside, listed nowhere else */
    var gone=fszGone;
    if(gone&&gone.length){
      var tot=gone.reduce(function(n,x){return n+(x.bytes||0);},0);
      var gp=fszEl('p','fsz-keptline','Left over from a project and not '
        +'listed anywhere: '+gone.length+(gone.length===1?' presentation':
        ' presentations')+' ('+gone.map(function(x){
          return '“'+x.nm+'”';}).join(', ')+'), about '+fszFmt(tot)
        +' in this browser with their versions.');
      gp.id='fsz-gone';gp.setAttribute('data-n',String(gone.length));
      gp.setAttribute('data-bytes',String(tot));
      box.appendChild(gp);
      var gb=fszEl('button','dbtn');
      gb.type='button';gb.id='fsz-gone-del';
      gb.innerHTML=bic('trash')+' ';
      gb.appendChild(document.createTextNode(gone.length===1
        ?'Delete the set-aside presentation'
        :'Delete the set-aside presentations'));
      gb.title='Delete the copies a project set aside';
      gb.addEventListener('click',function(){fszGoneDelete(gone,tot);});
      box.appendChild(gb);
    }
    return box;
  }
  /* ---- Presentations a project set aside ----
     A project sets a presentation aside when its own files take the
     presentation's place (the older of two twins, binderTwins, or a file
     split into one presentation each, folderOneEach) and lists the name
     under `gone`, which keeps it out of every list. Its text and versions
     stay in this browser, so File size lists them with what they weigh and
     deletes them, each through the ordinary delete of a presentation
     (deletePresByName: its text, its file's handle, its versions in both
     stores) and off the project's `gone` list. It never deletes the
     presentation on screen, a member of a project or a file on disk. */
  var fszGone=null;
  function fszGoneNames(){
    var out=[],seen={};
    savedNameList().concat(draftNames()).forEach(function(n){
      var f=presFacts(n);
      if(!f||f.kind!=='binder') return;
      var b=binderRec(n);
      (f.gone||[]).forEach(function(g){
        if(!g||seen[g]) return;
        if(b&&b.members.some(function(m){return m.deck===g;})) return;
        if(pres&&pres.name===g) return;
        seen[g]=1;out.push({bn:n,nm:g});
      });
    });
    return out;
  }
  /* what each weighs in this browser: its text, its versions' texts and
     pictures, and the versions an older Junoview kept of it */
  function fszGoneWeigh(list){
    return Promise.all(list.map(function(x){
      var raw=draftGet(x.nm),K=vsKey(x.nm);
      var text=typeof raw==='string'?raw.length:0;
      var vers=vsIndex(K).then(function(r){
        var b=0;
        r.ix.forEach(function(e){b+=(r.pv[e.id]&&+r.pv[e.id].b)||0;});
        return b;
      }).catch(function(){return 0;});
      var pics=vsTx('readonly',function(s){return s.keys('pictures',K);})
        .then(function(ks){
          return ks.reduce(function(n,k){return n+vsNameLen(k);},0);
        }).catch(function(){return 0;});
      var old=idbGet('dhist:'+K).then(function(ox){
        return Array.isArray(ox)?ox.reduce(function(n,e){
          return n+((e&&+e.len)||0);},0):0;
      }).catch(function(){return 0;});
      return Promise.all([vers,pics,old]).then(function(a){
        x.bytes=text+a[0]+a[1]+a[2];return x;});
    }));
  }
  function fszGoneDelete(list,tot){
    var names=list.map(function(x){return '“'+x.nm+'”';}).join(', ');
    var one=list.length===1;
    askYes({title:'Delete '+list.length+' set-aside presentation'
      +(one?'':'s')+'?',
      what:names+', set aside by a project, '+(one?'is':'are')+' deleted from '
        +'this browser with '+(one?'its':'their')+' versions, about '
        +fszFmt(tot)+'. Files on disk stay. This cannot be undone.',
      ok:one?'Delete the presentation':'Delete the presentations',
      cancel:one?'Keep the presentation':'Keep the presentations',
      danger:true},function(y){
      if(y!==true) return;
      var n=0;
      list.forEach(function(x){
        if(pres&&pres.name===x.nm) return;
        var b=binderRec(x.bn);
        if(b&&b.members.some(function(m){return m.deck===x.nm;})) return;
        deletePresByName(x.nm);
        binderEdit(x.bn,function(r){
          if(!Array.isArray(r.gone)) return false;
          var was=r.gone.length;
          r.gone=r.gone.filter(function(g){return g!==x.nm;});
          if(!r.gone.length) delete r.gone;
          return (r.gone?r.gone.length:0)!==was;
        });
        n++;
      });
      toast('Deleted '+n+' set-aside presentation'+(n===1?'':'s')
        +' and '+(n===1?'its':'their')+' versions',7000);
      fszGone=null;
      fszKeptSoon();
    });
  }
  /* count again, and draw the rows in place -- the dialog's other rows
     and the focus are left as they are */
  var fszKeptT=null;
  function fszKeptSoon(){
    if(fszKeptT) return;
    fszKeptT=setTimeout(function(){
      fszKeptT=null;
      var d=$('#fsz-dlg'),run=++fszCountRun;
      if(!d||d.hidden||!pres) return;
      Promise.all([vsCount(pres.name),
        fszGoneWeigh(fszGoneNames()).catch(function(){return [];})])
        .then(function(both){
        var c=both[0];
        if(run!==fszCountRun||d.hidden) return;
        fszCount=c;fszGone=both[1];
        var host=document.getElementById('fsz-kept');
        if(!host) return;
        var had=document.activeElement===document.getElementById('fsz-move');
        var el=fszKeptEl();
        host.parentNode.replaceChild(el,host);
        var b=document.getElementById('fsz-move');
        if(had&&b&&!b.disabled) try{b.focus({preventScroll:true});}catch(e){}
        else if(had){
          var done=$('#fsz-done');
          if(done) try{done.focus({preventScroll:true});}catch(e){}
        }
      },function(){});
    },250);
  }
  function fszEl(tag,cls,text){
    var e=document.createElement(tag);
    if(cls) e.className=cls;
    if(text!=null) e.textContent=text;
    return e;
  }
  /* the file's parts, a line each: what the part is, its size, and its
     share of the whole file as a bar */
  function fszFigs(rows,m){
    var g=fszEl('div','fsz-figs');
    rows.forEach(function(r){
      var k=fszEl('span','fsz-k');
      k.appendChild(fszEl('b','',r[1]));
      if(r[2]) k.appendChild(fszEl('span','pz-why',r[2]));
      var v=fszEl('span','fsz-v');v.id=r[0];
      var bar=fszEl('span','fsz-bar'),fill=fszEl('i');
      bar.appendChild(fill);
      if(!m||m.err){v.textContent=m?'—':'Measuring…';}
      else {
        var n=m[r[3]];
        v.textContent=(r[3]==='vers'&&!n)?'None':partFmtBytes(n);
        v.setAttribute('data-bytes',String(n));
        var pct=m.whole?Math.round(n/m.whole*100):0;
        fill.style.width=Math.max(n?2:0,Math.min(100,pct))+'%';
        bar.title=pct+'% of the whole file';
      }
      if(r[3]==='whole') bar.style.visibility='hidden';
      g.appendChild(k);g.appendChild(v);g.appendChild(bar);
    });
    return g;
  }
  var fszNow=null,fszRun=0;
  function fszDraw(m){
    var body=$('#fsz-body'); if(!body) return;
    fszNow=m;
    var had=document.activeElement,hadId=(had&&body.contains(had)&&had.id)||'';
    var keep=body.scrollTop,set=null,host=body;
    body.innerHTML='';
    fszRows().forEach(function(r){
      /* the rows after this one fold under More, kept open or shut
         across the redraws a weighing makes */
      if(r.more){
        var dt=fszEl('details','fsz-more');dt.id=r.more;
        dt.open=fszMoreOpen;
        var sm=fszEl('summary','',r.label);sm.id=r.more+'sum';
        dt.appendChild(sm);
        dt.addEventListener('toggle',function(){fszMoreOpen=dt.open;});
        body.appendChild(dt);
        host=dt;set=null;
        return;
      }
      if(r.head){
        set=fszEl('fieldset','pz-set');
        set.appendChild(fszEl('legend','',r.head));
        if(r.why) set.appendChild(fszEl('p','pz-why',r.why));
        host.appendChild(set);
        return;
      }
      if(!set){set=fszEl('fieldset','pz-set');host.appendChild(set);}
      if(r.figs) set.appendChild(fszFigs(r.figs,m));
      else if(r.say){
        var p=fszEl('p','pz-why fsz-say',m?(m.err
          ?'Junoview could not measure this file: '+m.err:r.text(m)):'');
        p.id=r.say;p.hidden=!m;
        set.appendChild(p);
      } else if(r.check){
        var lab=fszEl('label','pz-opt'),inp=fszEl('input');
        inp.type='checkbox';inp.id=r.check;inp.checked=!!r.get();
        var words=fszEl('span');
        words.appendChild(fszEl('b','',r.label));
        words.appendChild(fszEl('span','pz-why',
          r.why(m&&!m.err?m:null)));
        lab.appendChild(inp);lab.appendChild(words);
        inp.addEventListener('change',function(){
          r.set(inp.checked);
          fszWeigh();        /* the figures are of the file as written */
        });
        set.appendChild(lab);
      } else if(r.radio){
        /* one of several, each a row like a switch's */
        var grp=fszEl('div','fsz-radio');
        grp.setAttribute('role','radiogroup');
        grp.setAttribute('aria-labelledby',r.radio+'-t');
        var gt=fszEl('b','fsz-legend',r.legend);
        gt.id=r.radio+'-t';
        grp.appendChild(gt);
        if(r.why) grp.appendChild(fszEl('span','pz-why',r.why));
        r.options.forEach(function(op){
          var ol=fszEl('label','pz-opt'),oi=fszEl('input');
          oi.type='radio';oi.name=r.radio;oi.id=r.radio+'-'+op.v;
          oi.value=op.v;oi.checked=r.get()===op.v;
          var ow=fszEl('span');
          ow.appendChild(fszEl('b','',op.label));
          ow.appendChild(fszEl('span','pz-why',op.why(m&&!m.err?m:null)));
          ol.appendChild(oi);ol.appendChild(ow);
          oi.addEventListener('change',function(){
            if(!oi.checked) return;
            r.set(op.v);
            /* what the choice needs is read first; the figures follow */
            Promise.resolve(r.after?r.after():null)
              .then(fszWeigh,fszWeigh);
          });
          grp.appendChild(ol);
        });
        set.appendChild(grp);
      } else if(r.kept){
        set.appendChild(fszKeptEl());
      } else if(r.button){
        /* a button of its own, with words and an icon */
        var bw=fszEl('div','fsz-act'),bb=fszEl('button','dbtn');
        bb.type='button';bb.id=r.button;
        bb.innerHTML=bic(r.icon||'image')+' ';
        bb.appendChild(document.createTextNode(r.label));
        bb.addEventListener('click',function(){r.run();});
        bw.appendChild(bb);
        if(r.why) bw.appendChild(fszEl('span','pz-why',r.why));
        set.appendChild(bw);
      }
    });
    body.scrollTop=keep;
    var again=hadId&&document.getElementById(hadId);
    if(again) try{again.focus({preventScroll:true});}catch(e){}
  }
  /* weigh it a moment after the dialog says it is measuring: the
     weighing is one long task, and the words go up before it */
  function fszWeigh(){
    var d=$('#fsz-dlg'),run=++fszRun;
    if(!d||d.hidden) return;
    fszDraw(null);
    setTimeout(function(){
      if(run!==fszRun||d.hidden) return;
      var m;
      try{
        if(!pres) throw new Error('no presentation is open');
        flushTextEdits();   /* as a save does first */
        m=fszMeasure();
      }catch(e){m={err:(e&&e.message)||String(e)};}
      fszDraw(m);
    },40);
    fszKeptSoon();
  }
  /* `from`: the control the dialog was opened from, which gets the focus
     back when the dialog closes, for keyboard users */
  var fszFrom=null,fszMoreOpen=false;
  function fszOpen(from){
    var d=$('#fsz-dlg');
    if(!d||!pres) return;
    fszFrom=from||null;
    fszCount=null;
    /* the move of the older versions is shown as it goes */
    vsMove.note=fszKeptSoon;
    d.hidden=false;
    /* the focus goes to Done, not to the first switch: Space on a switch
       nobody looked at would change how files are written */
    var done=$('#fsz-done');
    if(done) try{done.focus({preventScroll:true});}catch(e){}
    fszWeigh();
  }
  function fszClose(){
    var d=$('#fsz-dlg'),from=fszFrom,was=d&&!d.hidden;
    fszRun++;fszNow=null;fszFrom=null;
    fszCountRun++;vsMove.note=null;
    if(d) d.hidden=true;
    if(was&&from&&dlgShown(from))
      try{from.focus({preventScroll:true});}catch(e){}
  }
  function fszBoot(){
    var d=$('#fsz-dlg');
    if(!d) return;
    var row=$('#sv-size');
    if(row) row.addEventListener('click',function(){
      overlayHide($('#dc-menu'));
      /* the row goes with its menu: File, which opened the menu, is the
         control to go back to */
      fszOpen($('#dc-file'));
    });
    ['fsz-close','fsz-done'].forEach(function(id){
      var b=document.getElementById(id);
      if(b) b.addEventListener('click',fszClose);
    });
    var rf=document.getElementById('fsz-refresh');
    if(rf) rf.addEventListener('click',fszWeigh);
    /* a click on the shade closes, as the other dialogs' does */
    d.addEventListener('click',function(e){if(e.target===d) fszClose();});
  }
  /* browser-verification hooks: the weighing on show, and a file's text
     read back as every reader reads it */
  window.SemDeckFileSize=function(){return fszNow;};
  window.SemDeckFileKept=function(){return fszCount;};
  window.SemDeckParse=function(t){return parseDeckText(t);};
  /* ---- The remembered file, on the next visit ----
     The file is bound to the deck it was for. When write permission has
     lapsed (it always does after a reload) the target stays "file" and the
     readout asks for the one click that re-grants it. If the file can be
     read now, the deck it holds is restored: into the library when it
     fits, and opened from the object in hand when it is the deck this
     visit opened on and the store has no copy. If it cannot be read
     without a click, the readout offers "click to reopen". */
  var fileReopen=null;
  function deckHas(name){
    return !!(name&&(draftGet(name)||savedByName(name)));
  }
  function rememberedFileBoot(h,forName){
    if(!h) return Promise.resolve();
    forName=forName||'';
    fileHandles[forName]=h;
    var mine=(forName===((pres&&pres.name)||''));
    if(mine){fileHandle=h;fileName=h.name||'';fileFor=forName;}
    return permOK(h).then(function(ok){
      if(!ok&&mine&&saveTarget==='file') fileWaits='perm';
      renderTargetBtn();renderSaveBtn();status();
      /* whether this browser has the deck, and with newer words than the
         file, is only known once its store has answered */
      return filesReady();
    }).then(function(){
      return permReadOK(h).then(function(ok){
        if(ok) return h.getFile().then(function(f){return f.text();})
          .then(function(txt){
            var had=deckHas(forName);
            fileRestore(txt,forName);
            /* (a copy already here is not the file's: fileLook compares) */
            if(!had) return fileNoted(forName,h,txt);
            fileLook();
          });
        fileReopen={h:h,name:forName};
        if(!deckHas(forName)){
          fileWaits='reopen';status();
          /* Say it out loud: the page has just opened on a default deck in
             this one's place, and the pill beside Save was the only thing
             that knew where the real one was. */
          toast('“'+deckShownName(forName)+'” is in a file. Open it '
            +'again beside Save',12000);
        }
      });
    }).catch(function(){});
  }
  window.SemDeckFileBoot=rememberedFileBoot;   /* browser-verification hook */
  /* ---- Every deck's file, back after a reload ----
     Only the handles are restored; nothing is read, since a read may need
     a click. A deck already bound this visit keeps its binding. When the
     deck on screen had none and now does, it re-syncs so its readout and
     Save name its file. */
  function fileHandlesBoot(){
    return idbAll('handles').then(function(rows){
      (rows||[]).forEach(function(r){
        if(!r||typeof r.key!=='string'||r.key.indexOf(HKEYD)!==0) return;
        var nm=r.key.slice(HKEYD.length);
        if(nm&&r.value&&fileHandles[nm]===undefined) fileHandles[nm]=r.value;
      });
      var cur0=(pres&&pres.name)||'';
      if(cur0&&!fileHandle&&fileHandles[cur0]){fileFor='';fileSync();}
      status();
      fileLook();
      if(typeof renderPresentationHub==='function') renderPresentationHub();
      if(APP.refreshChrome) APP.refreshChrome();
    }).catch(function(){});
  }
  /* A remembered bundle is let go. A handle bound before a file held one
     deck may be a file of every deck, and the next autosave would write
     one deck over all of them. Its decks come into the library and the
     binding is dropped, with a message, so Save asks where. */
  function dropBundleHandle(txt,forName){
    var n=fileDeckCount(txt);
    if(n<2) return false;
    var h=fileHandles[forName]||null;
    var nm=(h&&h.name)||'that file';
    fileHandles[forName]=null;
    if(fileHandle===h){fileHandle=null;fileName='';}
    idbDel(HKEY).catch(function(){});lsDel(HNKEY);
    importDeckText(txt,true);
    if(saveTarget==='file'&&!fileHandle) fileWaits='pick';
    status();renderTargetBtn();renderSaveBtn();renderPresTabs();
    toast(n+' presentations opened',6000);
    return true;
  }
  function fileRestore(txt,forName,force){
    var obj;
    try{obj=parseDeckText(txt);}catch(e){return false;}
    if(dropBundleHandle(txt,forName)) return false;
    var list=(obj&&Array.isArray(obj.presentations))?obj.presentations
      :Array.isArray(obj)?obj:(obj&&Array.isArray(obj.slides))?[obj]:[];
    /* everything that fits goes into the library, quietly */
    importDeckText(txt,true);
    var hit=null;
    list.forEach(function(pr){
      if(!hit&&pr&&Array.isArray(pr.slides)&&(pr.name||'')===forName) hit=pr;});
    if(!hit||(pres&&pres.name===forName)) return false;
    /* the deck this visit opened on, or nothing real is open yet, or the
       click that asked for it, whatever else was touched since. While the
       store has not answered, the default deck on screen is only standing
       in for the one shown last, which the boot opens once its draft
       arrives: a remembered file of another deck must not take its place
       (or the name of the deck shown last) on every reload. */
    var last=lsGet(PFX+'last')||'';
    var waits=!!last&&(deckHas(last)||!draftsLoaded);
    var want=force||last===forName
      ||((!pres||!pres.slides||source==='auto')&&!waits);
    if(!want) return false;
    /* from the library when the silent import could keep it there,
       else from the object in hand */
    if(deckHas(forName)){lsSet(PFX+'last',forName,true);loadPresentation(forName);}
    else {var np=normPres(hit);np.name=forName;loadPresentationObj(np);}
    fileFor=forName;fileHandle=fileHandles[forName]||null;
    fileName=fileHandle?(fileHandle.name||''):'';
    cur=0;activePane=-1;
    if(saveTarget!=='file') setTarget('file');
    status();refresh();
    toast('Reopened \u201c'+forName+'\u201d from '+(fileName||'its file'),
      6000);
    return true;
  }
  function reopenFile(){
    if(!fileReopen) return Promise.resolve(false);
    var h=fileReopen.h,nm=fileReopen.name;
    return permAsk(h).then(function(ok){
      if(!ok){
        toast('Junoview was not allowed to read '+(h.name||'the file'));
        return false;
      }
      return h.getFile().then(function(f){return f.text();})
        .then(function(txt){
          fileReopen=null;fileWaits='';
          if(fileDeckCount(txt)>1){dropBundleHandle(txt,nm);return true;}
          if(!fileRestore(txt,nm,true)){status();toast('\u201c'+nm
            +'\u201d is already open');}
          return true;
        });
    }).catch(function(e){
      toast('Could not reopen: '+((e&&e.message)||e),8000);return false;});
  }
  window.SemDeckReopen=reopenFile;   /* browser-verification hook */

  /* direct save-into-.ipynb is parked for now (kept for later) */
  var ENABLE_SAVE_TO_IPYNB=false;
  var writeBtn=$('#mi-save');
  if(APP.mode==='app'){
    writeBtn.textContent='Save in the notebooks\u2019 folder';
    writeBtn.addEventListener('click',function(){
      closeMenu();
      if(!requireName()) return;
      saveToProject(false);
    });
  } else if(ENABLE_SAVE_TO_IPYNB
      &&APP.order.length===1&&window.showOpenFilePicker){
    writeBtn.addEventListener('click',function(){
      closeMenu();
      if(!requireName()) return;
      var savedHist=histCapture();
      var savedName=pres.name||'untitled',savedSig=deckGenSig();
      var savedMerged=mergedPresentations(true);
      var op=(async function(){
        try{
          var picks=await window.showOpenFilePicker({types:[{
            description:'Jupyter notebook',
            accept:{'application/json':['.ipynb']}}]});
          var h=picks[0];
          var f=await h.getFile();
          var nb=JSON.parse(await f.text());
          nb.metadata=nb.metadata||{};
          nb.metadata.semantic=nb.metadata.semantic||{};
          nb.metadata.semantic.presentations=
            plainIfSingle(savedMerged);
          delete nb.metadata.semantic.deck;
          var w=await h.createWritable();
          await w.write(JSON.stringify(nb,null,1));
          await w.close();
          var stem0=APP.order[0];
          nbPres=savedMerged.map(function(p){
            var c=normPres(p,null);c.origin=stem0;return c;});
          if(stillSaved(savedName,savedSig)){
            cancelDraftWrite();
            draftDel(savedName);
            source='saved';
          } else {
            source='draft';scheduleDraftWrite();
          }
          saveStamp=new Date();saveKind='manual';
          saveWhere=f.name||'file';
          status();renderPresRow();
          toast('Saved “'+savedName+'” to '+f.name);
          return true;
        }catch(e){
          if(!e||e.name!=='AbortError')
            toast('Save failed: '+(e&&e.message?e.message:e));
          return false;
        }
      })();
      if(savedHist) snapTake('saved',savedHist,op);
    });
  } else {
    writeBtn.hidden=true;
  }
  menuAction('#mi-dl',function(){
    /* copies off for a live presentation (66-live.js) */
    if(typeof liveNoCopy==='function'&&liveNoCopy()) return;
    var blob=new Blob([junoviewFileHtml()],{type:'text/html'});
    var a=document.createElement('a');
    a.href=URL.createObjectURL(blob);
    /* the deck's own name, not "project"; the file holds that one deck */
    a.download=spBase(APP.order.length===1?APP.order[0]:'project')
      +'.junoview.html';
    a.click();
    setTimeout(function(){URL.revokeObjectURL(a.href);},2000);
    /* The words say how the file is opened. It is named after the deck,
       and loader.py takes every .junoview.html beside the notebook that is
       not another notebook's, and the toast names the other way. */
    toast('Downloaded '+a.download+mediaLostSay(pres));
  });
  window.SemDeckOpenFile=openDeckFile;   /* the rail's "+ New" row */
  /* ---- Export PDF / print: render every slide at a fixed size (so text,
     which is sized from the layer height, comes out right) into off-screen
     pages, then hand off to the browser's Print -> Save as PDF ---- */
  /* build the fixed-size print/export pages off-screen. Shared by the
     PDF path (window.print) and the standalone-HTML export. */
  /* One page of the deck as a picture: the slide, its items drawn the way
     the show draws them, its furniture and its number, into a .print-page
     that is already in the document (a detached layer measures 0 and its
     text bakes in too small). The caller puts the renderer in view mode,
     fully built, with nothing selected, and restores it afterwards. Used
     by buildPrintRoot for the exports and by the scroll view for slides it
     is not editing. `i` is the slide's place in the deck, whatever page of
     an export it is on: its master, header and number are that slide's. */
  function fillPrintPage(page,s,i,pg,viewH){
    var slideEl=document.createElement('div');
    if(s&&s.layout==='title'){
      slideEl.className='slide slide-titlefree';
      slideEl.innerHTML='<p class="ttl-eyebrow">'+esc(pres.name||'')+'</p>';
    } else slideEl.className='slide slide-blank';
    /* the page's own colour: the slide's, else its master's, else the
       deck's. Asking only for s.bg printed a master's white background
       navy. */
    if(s)
      slideEl.style.setProperty('background',pageBgOf(s),'important');
    if(s&&s.border) slideEl.style.boxShadow='inset 0 0 0 '
      +((s.border.w||4)/SW_REF_H
        *(viewH||Math.round(pg.mm[1]/25.4*96))).toFixed(2)
      +'px '+(tokVal(s.border.c||'@accent')||'#39a9c0');
    page.appendChild(slideEl);
    page._jvS=s;
    /* a board's frame where it lies in the whole board */
    if(typeof sbExportPg!=='undefined'&&sbExportPg) sbExportPlace(slideEl);
    if(s) attachAnnots(slideEl,s);     /* view-style; fontPx reads 720px */
    paintFurniture(slideEl,i);
    paperPaint(slideEl,s);
    return slideEl;
  }
  /* a PDF's and an HTML page's links. Linked words get the address of the
     page they go to, and a linked object one laid over it (what plays or
     is worked with by hand keeps its own presses). A link to a slide the
     export does not hold gets none. */
  function pageLinksOut(root){
    var first={};
    $$(':scope>.print-page',root).forEach(function(p){
      var s=pres.slides[+p.getAttribute('data-jv-s')];
      if(!s||!s.sid||first[s.sid]) return;
      first[s.sid]=1;
      if(!p.id) p.id='jvp-'+s.sid;
    });
    function to(sid){return first[sid]?'#jvp-'+sid:'';}
    function away(a){
      if(/^https?:/i.test(a.getAttribute('href')||'')){
        a.target='_blank';a.rel='noopener noreferrer';}
    }
    $$('.print-page .an-item a',root).forEach(function(a){
      var sid=a.getAttribute('data-sid');
      if(sid&&!a.getAttribute('data-to')){
        if(to(sid)) a.setAttribute('href',to(sid));
        else a.removeAttribute('href');
      }
      away(a);
    });
    $$('.print-page .an-linked[data-link]',root).forEach(function(el){
      var k=el.getAttribute('data-link'),
        h=k==='url'?el.getAttribute('data-href')
          :k==='slide'?to(el.getAttribute('data-sid')):'';
      if(!h||el.querySelector('video,audio,iframe')) return;
      /* its own linked words stay over it */
      $$('a',el).forEach(function(w){
        w.style.position='relative';w.style.zIndex=2;});
      var a=document.createElement('a');
      a.className='an-linkover';a.setAttribute('href',h);
      a.setAttribute('aria-label',el.title||'Link');
      a.style.cssText='position:absolute;inset:0;z-index:1;';
      away(a);
      el.appendChild(a);
    });
  }
  function buildPrintRoot(opts){
    var old=document.getElementById('print-root');
    if(old) old.remove();
    /* a board prints as one page the size of everything on it, measured
       while the editor's layer can still say where words end */
    var sbWas=sbExportPg;
    /* (or the starting view alone, for a picture of that) */
    if(typeof isStarboard==='function'&&isStarboard())
      sbExportPg=(opts&&opts.board==='start')?sbStartPage():sbExportPage();
    var savedMode=mode,savedReveal=revealCount,savedCur=cur;
    mode='view';revealCount=99999;              /* all builds fully revealed */
    /* The pages are a picture of the deck, not of the editor. renderAnnots
       marks item selAnnot on whatever slide it draws, so with the first
       box selected every exported page would carry a dashed selection
       ring. */
    var savedSel=selAnnot,savedSet=selSet;
    selAnnot=null;selSet=[];
    var root=document.createElement('div');root.id='print-root';
    /* attach the container first (off-screen but laid out) so each slide has a
       real 720px height when its text is sized from the layer — otherwise a
       detached layer measures 0 and text bakes in ~17% too small */
    document.body.appendChild(root);
    /* a custom page (4:3 or an A-series poster) exports at its own size,
       not 16:9, and each slide at its own, so a deck of an A0 and an A1 is
       a PDF of an A0 and an A1 */
    /* a picture says which pages it wants, which may include a version or
       a hidden slide on screen */
    var ents=(opts&&opts.ents)||outputSlides(),sizes={},sizeIds=[];
    ents.forEach(function(e){
      var p=pageOf(e.s);
      if(!sizes[p.id]){sizes[p.id]=p;sizeIds.push(p.id);}});
    var mixed=sizeIds.length>1;
    var pg=sizeIds.length?sizes[sizeIds[0]]:pageOf();
    /* Crop marks: some print shops ask for them, and they need somewhere
       to sit, so the sheet grows by the bleed while the page inside keeps
       its exact size — an A0 poster stays 841x1189mm either way. */
    var bleed=(pres&&pres.cropMarks&&!(opts&&opts.noCrop))?BLEED_MM:0;
    var bpx=Math.round(bleed/25.4*96);
    function sheetOf(p){
      /* a 16:9 page is .print-page's own 1280x720, as the sheet is */
      var px=(p.id==='16x9'&&!bleed);
      return {pw:px?1280:Math.round(p.mm[0]/25.4*96),
        ph:px?720:Math.round(p.mm[1]/25.4*96),
        size:px?'1280px 720px'
          :(p.mm[0]+2*bleed)+'mm '+(p.mm[1]+2*bleed)+'mm'};
    }
    /* every size is written, 16:9 too: the stylesheet names none, or a
       notebook would print on slide-shaped sheets */
    var pst=document.createElement('style');
    if(mixed){
      /* named pages: the one way a printed sheet changes size mid-run */
      var widest=0,rules='';
      sizeIds.forEach(function(id){
        var sh=sheetOf(sizes[id]),sel='.print-page[data-page="'+id+'"]';
        /* (a page name is a CSS name: a size of its own in mm, such as
           c215.9x355.6, has a point that is not) */
        var nm='jv-'+String(id).replace(/[^A-Za-z0-9_-]/g,'_');
        widest=Math.max(widest,sh.pw);
        rules+=sel+'{width:'+sh.pw+'px;height:'+sh.ph+'px;'
          +(bleed?'margin:'+bpx+'px;':'')+'}'
          +'@page '+nm+'{size:'+sh.size+';margin:0;}'
          +'@media print{'+sel+'{page:'+nm+';}}';
      });
      pst.textContent='#print-root{width:'+(widest+2*bpx)+'px;}'+rules;
    } else {
      var sh1=sheetOf(pg);
      pst.textContent='#print-root{width:'+(sh1.pw+2*bpx)+'px;}'
        +'.print-page{width:'+sh1.pw+'px;height:'+sh1.ph+'px;'
        +(bleed?'margin:'+bpx+'px;':'')+'}'
        +'@media print{@page{size:'+sh1.size+';'
        +'margin:0;}}';
    }
    root.appendChild(pst);
    /* the page's own background rides into the export, so a white poster
       prints white */
    var bg=deckPageBg();
    /* Not root.classList.toggle('page-light'): that lights every page for
       the deck's page, so a slide on its own white background would print
       white words on white. Each page is lit for itself in attachAnnots
       (slideContext). */
    var bst=document.createElement('style');
    /* Print the ink. Chrome and Edge default the print dialog's
       "Background graphics" box to off, and everything that carries the
       deck's colour is a CSS background (the page, the slide, shape fills,
       gradients, text panels). Without this declaration a default dark
       deck exports as white pages with white text. Both spellings are
       needed: the unprefixed property is the standard, and the -webkit-
       one is what Chrome and Edge still honour. */
    bst.textContent='.print-page,.print-page .slide{background:'+bg
      +'!important;}@media print{html,body{background:'+bg+'!important;}}'
      +'.print-page,.print-page *{-webkit-print-color-adjust:exact!important;'
      +'print-color-adjust:exact!important;}'
      +'@media print{html,body{-webkit-print-color-adjust:exact!important;'
      +'print-color-adjust:exact!important;}}';
    root.appendChild(bst);
    /* An exported page shows every moment at once. mode='view' with
       revealCount=99999 means "fully built", which to a chart revealed one
       series at a time reads as the last stop, so an item tied to an
       earlier series would be missing from the PDF and the standalone
       HTML. A flip book explodes into one page per frame, but a chart
       exports as one plot, so every series tie fails open here instead
       (seriesShows). Cleared beside flipForce below, with the same
       lifetime. */
    printAll=1;
    /* one page height for the whole build (layerH) */
    printPageH={root:root,h:0};
    try{
    ents.forEach(function(ent){
      var s=ent.s;
      cur=ent.i;
      /* the page renders for its frame, and the bindings follow */
      flipForce=ent.f;
      var page=document.createElement('div');page.className='print-page';
      if(mixed){page.dataset.page=pageOf(s).id;printPageH.h=0;}
      root.appendChild(page);            /* in the DOM before annots render */
      /* (the slide's own place, its number and its master's furniture) */
      function fill(){fillPrintPage(page,s,ent.i,pageOf(s));}
      /* a page of a lecture is the slide as it stood, with its ink */
      if(ent.lec){
        lecPaint(ent,fill);fxFinish(page);lecInkOn(page,ent.ink);}
      else fill();
      page.setAttribute('data-jv-s',ent.i);
      if(isLogbook()) lbLinksOut(page,s);
      /* trim marks at the four corners, drawn outside the page in the
         bleed so they never touch the artwork */
      if(bleed){
        page.classList.add('has-crop');
        ['tl','tr','bl','br'].forEach(function(c){
          var cm=document.createElement('span');
          cm.className='cropmark cm-'+c;
          page.appendChild(cm);
        });
      }
    });
    /* and the show's frames, for a page that can be presented */
    if(opts&&opts.frames) printFrames(root,ents,mixed);
    /* ...or a page for each click, in place (PDF and print) */
    if(opts&&opts.steps) printStepsInline(root,ents,mixed);
    } finally {printPageH=null;}
    /* (a picture of a slide has no links, unless it is a page of the PDF
       file, nor has the scrolling show) */
    if(!opts||opts.links||!(opts.ents||opts.nolinks)) pageLinksOut(root);
    if(sbExportPg) sbPageGrid(root);
    sbExportPg=sbWas;
    mode=savedMode;revealCount=savedReveal;cur=savedCur;
    selAnnot=savedSel;selSet=savedSet;
    /* ...and whatever a render path still marked, off: the ring is the
       editor's, and no page is the editor */
    $$('.sel,.grpsel',root).forEach(function(el){
      el.classList.remove('sel','grpsel','an-grouped');});
    $$('.an-grpframe',root).forEach(function(el){el.remove();});
    /* put the editor back on its own frame, or every flip book on screen
       would be left showing whatever the last exported page wanted */
    flipForce=null;
    printAll=0;
    if(typeset) typeset(root);
    return root;
  }
  /* Wait for MathJax to finish on the built pages before using them. The
     print dialog tolerates late typesetting (the live DOM keeps working
     underneath it), but a serialised export is a hard cutoff: unfinished
     maths would ship as raw TeX. */
  /* Swap in the originals before an export takes the page. Every path
     that turns a print root into a file goes through afterTypeset, so this
     is the one place all of them share: the PDF, the standalone HTML and
     anything added later get it automatically.

     The canvas keeps the display copy, because a 6000px PNG drawn at 30%
     of a slide costs time on every repaint for detail no screen can show.
     Only the export wants the full bytes, and it is already asynchronous
     for MathJax, so waiting on IndexedDB costs it nothing extra. */
  function useOriginals(root){
    var jobs=[];
    function swap(o){
      if(!o||!o.okey||!o.src) return;
      jobs.push(originalOf(o).then(function(full){
        if(!full||full===o.src) return;
        $$('.an-imgel,img',root).forEach(function(im){
          if(im.getAttribute('src')===o.src) im.src=full;});
      }));
    }
    (pres.slides||[]).concat(lecSlides(pres)).forEach(function(sl){
      (sl.annots||[]).forEach(function(a){
        if(!a) return;
        if(a.k==='image'){swap(a);return;}
        /* A flip book's frames are pictures too. They are the fourth way a
           picture comes in, and without this a flip book would print its
           display copies while every other picture printed at full
           resolution. */
        if(a.k==='flip'&&Array.isArray(a.frames)) a.frames.forEach(swap);
      });
    });
    if(!jobs.length) return Promise.resolve();
    return Promise.all(jobs).catch(function(){});
  }
  /* Waits until every Plotly figure is drawn. Plotly is fetched for the
     first figure there is to draw, and an export made before it arrived
     would leave a blank in the PDF and on the standalone page. The wait is
     bounded, and skips a figure that cannot be drawn. */
  function plotsDrawn(root,ms){
    var ps=$$('.plotly-embed[data-plotly]',root).filter(function(d){
      var p=d.closest('.figpage');
      return !p||p.classList.contains('current');});
    function drawn(){return ps.every(function(d){
      return d.__jvPlotBad||!d.isConnected||d.querySelector('.main-svg');});}
    if(!ps.length||drawn()) return Promise.resolve();
    var till=Date.now()+ms;
    return new Promise(function(res){
      (function look(){
        if(drawn()||Date.now()>till||(!window.Plotly&&window.__plLoading===0)){
          setTimeout(res,120);return;}
        setTimeout(look,80);
      })();
    });
  }
  /* An export takes its time, and another file can be opened meanwhile.
     `fn`, called later, runs with the presentation that was on screen when
     asNow() was, and on the paper it was on (onPaper): what it reads, and
     the name it saves under, are that one's. It has to finish at once; what
     it leaves for later needs an asNow of its own. */
  var presAway=false;   /* the presentation being read is not on screen */
  function asNow(fn){
    var of=pres,out=paperOut,white=paperWhite;
    return function(){
      var keep=pres,was=presAway,o0=paperOut,w0=paperWhite,away=keep!==of;
      paperOut=out;paperWhite=white;
      if(away){pres=of;presAway=true;syncCustomTypes();}
      try{return fn.apply(null,arguments);}
      finally{
        paperOut=o0;paperWhite=w0;
        if(away){pres=keep;presAway=was;syncCustomTypes();}
      }
    };
  }
  function afterTypeset(root,fn){
    var go=function(){
      /* jvMath loads MathJax if this page has not needed it yet (a
         notebook with no maths, a deck with an equation) and waits for
         it -- but never for ever: an unreachable CDN still exports, with
         the LaTeX as written, after 15 s. Every open notebook's maths is
         set first, as it was at load before the page typeset as it is
         read: a kept copy on a slide is MathJax markup whose glyphs are
         drawn by rules written for what this page has set (styleText). */
      try{
        if(window.jvMath){
          var M=window.jvMath,done=false;
          var once=function(){if(!done){done=true;fn();}};
          M.all().then(function(){return M.typeset(root);}).then(once,once);
          setTimeout(once,15000);
          return undefined;
        }
        if(window.MathJax&&MathJax.typesetPromise)
          return MathJax.typesetPromise([root])
            .catch(function(){}).then(fn);
      }catch(e){}
      setTimeout(fn,200);
    };
    /* and every HTML box's frame has drawn. Listened for now, as the root
       is built, so a quick one that has already loaded is not missed. */
    var framed=hbFramesReady(root).then(function(){
      /* ...and every picture drawn again with its filters */
      return spWithin(pfxSettled(),20000,null);}),typeset=go;
    go=function(){return framed.then(function(){
      return plotsDrawn(root,10000);}).then(function(){
      return plotGl(root);}).then(typeset,typeset);};
    try{return useOriginals(root).then(go);}catch(e){}
    go();
    return undefined;
  }
  /* ---- Handouts and notes pages ----
     Three print layouts beside Full page slides: a handout of three slides
     a sheet with lines to write beside each, one of six, and notes pages
     with each slide above its speaker notes. They are layouts of the same
     pages: buildPrintRoot draws every slide exactly as the PDF does, and
     these lay those pages out, scaled, on A4 sheets, so a handout never
     shows a slide the PDF would not. The sheets are white, with the deck's
     name and the page along the top. */
  var PRINT_LAYOUTS=[['slides','Slides'],
    ['ho3','Handout, 3 a page, with note lines'],
    ['ho6','Handout, 6 a page'],
    ['notes','Notes pages']];
  var SHEET_W=794,SHEET_H=1123;     /* A4 at 96 px to the inch */
  function handoutify(root,kind,list,tag){
    var pages=$$('.print-page',root);
    if(!pages.length) return;
    var per=kind==='ho6'?6:kind==='ho3'?3:1;
    root.classList.add('ho-mode');
    var st=document.createElement('style');
    st.textContent='@media print{@page{size:A4 portrait;margin:0;}'
      +'html,body{background:#fff!important;}}';
    root.appendChild(st);
    var sheet=null,n=0,sheets=0,when=new Date().toLocaleDateString();
    function newSheet(){
      sheets++;
      sheet=document.createElement('div');sheet.className='ho-sheet ho-k-'+kind;
      var hd=document.createElement('div');hd.className='ho-head';
      var nm=document.createElement('span');
      nm.textContent=(pres.name||'')+(tag?', '+tag:'');
      var pg=document.createElement('span');
      pg.textContent=when+', page '+sheets;
      hd.appendChild(nm);hd.appendChild(pg);
      sheet.appendChild(hd);
      var body=document.createElement('div');body.className='ho-body';
      sheet.appendChild(body);
      root.appendChild(sheet);
      return body;
    }
    var body=null;
    var slotW=kind==='notes'?600:kind==='ho3'?330:320;
    pages.forEach(function(page,i){
      /* each page by its own size */
      var pw=page.offsetWidth||1280,ph=page.offsetHeight||720;
      var k=slotW/pw;
      if(n%per===0) body=newSheet();
      n++;
      var row=document.createElement('div');row.className='ho-row';
      var slot=document.createElement('div');slot.className='ho-slot';
      slot.style.width=slotW+'px';slot.style.height=Math.round(ph*k)+'px';
      page.style.transformOrigin='0 0';
      page.style.transform='scale('+k.toFixed(4)+')';
      page.style.margin='0';
      slot.appendChild(page);
      /* the slide's number, as the show counts it, under its picture. The
         page says which slide it is of: with a page for each click there
         are more pages than slides */
      var si=+page.getAttribute('data-jv-s');
      var num=document.createElement('div');num.className='ho-num';
      num.textContent='Slide '+slideNo(si);
      var cell=document.createElement('div');cell.className='ho-cell';
      cell.appendChild(slot);cell.appendChild(num);
      row.appendChild(cell);
      if(kind==='ho3'){
        var lines=document.createElement('div');lines.className='ho-lines';
        for(var l=0;l<8;l++){
          var ln=document.createElement('div');ln.className='ho-line';
          lines.appendChild(ln);
        }
        row.appendChild(lines);
      }
      if(kind==='notes'){
        /* a lecture's copy of its slide has no notes of its own */
        var ent=list&&list[i],sl=(pres.slides||[])[si];
        if(ent&&ent.lec) sl=(pres.slides||[]).filter(function(x){
          return x&&x.sid===ent.s.sid;})[0];
        var nt=document.createElement('div');nt.className='ho-notes';
        var txt=sl&&String(sl.notes||'').trim();
        if(txt) nt.innerHTML=notesHtml(sl.notes);
        else {
          /* no notes: lines to write on, not a blank half sheet */
          nt.classList.add('ho-nonotes');
          for(var nl=0;nl<12;nl++){
            var nln=document.createElement('div');nln.className='ho-line';
            nt.appendChild(nln);
          }
        }
        row.appendChild(nt);
      }
      body.appendChild(row);
    });
  }
  /* The comments on paper. They are included only when asked for, since a
     PDF usually goes to an audience. They go on sheets after the slides:
     each slide's comments under its number and title, with who wrote them,
     their replies and which are resolved. */
  function pdfCommentCount(){
    var n=0;
    (pres.slides||[]).forEach(function(sl,i){
      if(exportOnly&&exportOnly.indexOf(i)<0) return;
      n+=(Array.isArray(sl.comments)?sl.comments.length:0);});
    return n;
  }
  function pdfCommentSheet(root){
    var page=document.createElement('div');
    page.className='print-page print-comments';
    var h=document.createElement('h2');h.textContent='Comments';
    page.appendChild(h);
    (pres.slides||[]).forEach(function(sl,i){
      /* of the slides the pages are of, by their own numbers */
      if(exportOnly&&exportOnly.indexOf(i)<0) return;
      var cms=Array.isArray(sl.comments)?sl.comments:[];
      if(!cms.length) return;
      var sh=document.createElement('h3');
      sh.textContent='Slide '+slideNo(i)+(filmText(sl)?': '+filmText(sl):'');
      page.appendChild(sh);
      var ul=document.createElement('ul');
      cms.forEach(function(c){
        var li=document.createElement('li');
        li.textContent=(c.done?'(resolved) ':'')+(c.by?c.by+': ':'')
          +String(c.text||'');
        var re=Array.isArray(c.re)?c.re:[];
        if(re.length){
          var ul2=document.createElement('ul');
          re.forEach(function(rp){
            var l2=document.createElement('li');
            l2.textContent=(rp.by?rp.by+': ':'')+String(rp.text||'');
            ul2.appendChild(l2);});
          li.appendChild(ul2);
        }
        ul.appendChild(li);
      });
      page.appendChild(ul);
    });
    root.appendChild(page);
  }
  /* The pages a print has, one set or two. `more.hoh` is what to do with
     the words and objects hidden in handouts: '' or 'show' as on the
     slide, 'blank', 'answers', or 'both' (the second set after the first).
     `more.lec` is a lecture whose ink is on the pages, with which slides
     (`which`) and a page for each time the ink was cleared or one a slide
     (`each`). Each page records how it is to be read (_jvHoh), and hohPaint
     applies it once the maths on it is set. */
  function printRootFor(kind,steps,more){
    var m=more||{},L=m.lec?lecById(m.lec):null;
    var ents=L?lecEnts(L,m.which,m.each):null;
    var how=m.hoh==='both'?['blank','answers']
      :[(m.hoh==='blank'||m.hoh==='answers')?m.hoh:''];
    var root=null;
    how.forEach(function(h,n){
      if(root) root.id='print-root-1';
      var o=steps?{steps:true}:undefined;
      if(ents) o={ents:ents};
      /* on paper, a logbook on Auto is white (onPaper) */
      var r=onPaper(function(){
        return onWhitePaper(!!m.paper,function(){return buildPrintRoot(o);});});
      $$('.print-page',r).forEach(function(p){p._jvHoh=h;});
      if(kind&&kind!=='slides')
        handoutify(r,kind,ents||undefined,h==='answers'?'answers':'');
      if(!root){root=r;return;}
      [].slice.call(r.childNodes).forEach(function(c){root.appendChild(c);});
      r.remove();
      root.id='print-root';
      if(kind&&kind!=='slides') root.classList.add('ho-mode');
    });
    return root;
  }
  function printDeck(kind,withComments,steps,more){
    if(!(pres.slides||[]).length){toast('No slides to export yet');return;}
    /* copies off for a live presentation: File's row is hidden, and
       Ctrl+P comes here too (66-live.js liveNoCopy) */
    if(typeof liveNoCopy==='function'&&liveNoCopy()) return;
    flushTextEdits();
    var root=printRootFor(kind,steps,more);
    if(!$('.print-page',root)){root.remove();spNone();return;}
    if(withComments&&pdfCommentCount()) pdfCommentSheet(root);
    document.body.classList.add('printing');
    var done=false;
    function cleanup(){
      if(done) return;done=true;
      document.body.classList.remove('printing');
      /* remove our root by reference: an id lookup could tear down a newer
         root built by a crossing export or print */
      if(root.parentNode) root.remove();
      window.removeEventListener('afterprint',cleanup);
    }
    window.addEventListener('afterprint',cleanup);
    /* Goes through afterTypeset like every other export, so useOriginals
       runs for the PDF too. Printing straight after a guessed delay would
       give the one output printed on paper the display copies.
       afterTypeset also waits for MathJax. */
    afterTypeset(root,function(){
      hohPaint(root);
      try{window.print();}catch(e){}
      setTimeout(cleanup,800);
    });
    return root;   /* returned for headless testing */
  }
  window.SemDeckPrint=printDeck;   /* test hook */
  /* the pages a PDF with a page for each click would print */
  window.SemDeckStepsRoot=function(){
    return onPaper(function(){return buildPrintRoot({steps:true});});};
  /* a handout's sheets, built and kept for a test to read */
  window.SemDeckHandout=function(kind,more){
    var root=printRootFor(kind,false,more);
    hohPaint(root);return root;};
  /* the pages an export will actually write, flip books already exploded;
     a hook because that can only be checked from outside */
  window.SemDeckRefreshImages=refreshImagesReport;   /* test hook */
  window.SemDeckLinkedImages=linkedImages;          /* test hook */
  window.SemDeckPlaceAddress=placeFromAddress;
  window.SemDeckPages=outputSlides;
  /* as the PDF builds it, on paper */
  window.SemDeckPrintRoot=function(o){
    return onPaper(function(){return buildPrintRoot(o);});};
  /* History and Checkpoint are Home buttons. They are things done while
     building, not ways of getting a file out, which is what the File menu
     is left holding. */
  function versionDoorsBoot(){
    var hb=$('#hm-history');
    if(hb) hb.addEventListener('click',function(e){
      e.stopPropagation();openHistory();});
    var cb=$('#hm-check');
    if(cb) cb.addEventListener('click',function(e){
      e.stopPropagation();histCheckpoint(null);});
  }
  /* the checkpoint row, through the same helper every other File row
     uses, so it closes the menu the way its neighbours do */
  (function(){
    var b=$('#dsg-design-btn');
    /* a row of the Text styles window: the window closes as the screen
       opens, like the other rows there */
    if(b) b.addEventListener('click',function(){
      if(typeof overlayClose==='function') overlayClose();
      openDesign();});
  })();
  menuAction('#mi-review',openReview);
  /* What is printed of what is hidden in handouts. A handout leaves its
     marked words blank unless asked for them. The slides, an ordinary PDF,
     have everything on them unless asked for blanks. */
  var PRINT_HOH=[['blank','Blanks to fill in'],
    ['both','Blanks to fill in, then a copy with the answers'],
    ['answers','A copy with the answers'],
    ['show','Everything, as on the slides']];
  var PRINT_LEC=[['all','Every slide'],['shown','The slides that were shown'],
    ['ink','The slides with ink']];
  /* Which layout, asked each time, the last answer first. `o`: the
     Present tab's Handouts ({handout}) and a lecture's ink ({lec}) come to
     the same question. */
  function printAsk(o){
    o=o||{};
    var last='slides',lastSteps=false,lastHo='ho3',lastHoh='blank';
    try{last=localStorage.getItem('jv-print-layout')||'slides';
      lastSteps=localStorage.getItem('jv-print-steps')==='1';
      lastHo=localStorage.getItem('jv-print-handout')||'ho3';
      lastHoh=localStorage.getItem('jv-print-hoh')||'blank';}catch(e){}
    if(o.handout) last=lastHo;
    var clicks=exportStepsCount(),hid=hohList().length;
    var lecs=(pres.lecs||[]).slice().reverse();
    /* dark slides: as on screen, or on white paper to save ink */
    var dark=deckIsDark(),lastPaper='screen';
    try{lastPaper=localStorage.getItem('jv-print-paper')||'screen';}catch(e){}
    function ho(v){return v.lay!=='slides';}
    function lecOn(v){return !!v.lec;}
    /* a board is one sheet: no handouts, no slides to pick */
    var board=typeof isStarboard==='function'&&isStarboard();
    function notBoard(){return !board;}
    /* a logbook's sheets are its pages: no handouts of slides */
    var book=isLogbook(),them=book?'pages':'slides';
    if(book) last='slides';
    /* PDF file (60e) writes the .pdf at once, a picture a page, beside the
       print window's, whose words can be selected */
    var direct=!o.handout&&!o.lec&&typeof pdfFileAsk==='function';
    askText({title:o.handout?'Handouts':o.lec?'Lecture ink':'PDF / print',
      what:'To keep the words selectable, choose \u201cSave as PDF\u201d in '
        +'the print window.',
      alt:direct?'PDF file':'',altIc:direct?'download':'',
      rows:[{k:'lay',label:'Each sheet',type:'select',
        value:board?'slides':last,options:PRINT_LAYOUTS,
        when:function(){return !board&&!book;}},
        /* all of them, or some */
        {k:'range',label:(book?'Pages':'Slides')+' (all, or e.g. 2-6, 9)',
          value:'all',
          when:notBoard}]
        .concat(dark?[{k:'paper',label:board?'A dark board':'Dark '+them,
          type:'select',
          value:lastPaper,options:[['screen','As on screen'],
            ['white','On white paper (saves ink)']]}]:[])
        .concat(hid?[{k:'hoh',label:'Hidden in handouts ('+hid+')',
          type:'select',value:lastHoh,options:PRINT_HOH,when:ho},
          {k:'hohs',label:(book?'Blanks to fill in':'Hidden in handouts')
            +' ('+hid+')',type:'select',value:'show',
          options:PRINT_HOH.map(function(p){
            return [p[0],p[1].replace('slides',them)];}),
          when:function(v){return !ho(v);}}]:[])
        .concat(lecs.length?[{k:'lec',label:'Lecture ink',type:'select',
          value:o.lec||'',options:[['','No ink']].concat(lecs.map(function(L){
            return [L.id,lecName(L)];}))},
          {k:'which',label:'Which slides',type:'select',value:'all',
          options:PRINT_LEC,when:lecOn}]:[])
        .concat(lecs.some(lecWiped)?[{k:'each',label:'Ink cleared during the '
          +'show',type:'select',value:'board',
          options:[['board','A page for each time'],
            ['slide','Left out: one page for each slide']],
          when:function(v){
            var L=v.lec&&lecById(v.lec);return !!L&&lecWiped(L)>0;}}]:[])
        /* only when something on the slides is built by clicks */
        .concat(clicks?[{k:'steps',label:'A page for each click of the '
          +'animations',type:'check',value:lastSteps,
          when:function(v){return !v.lec;}}]:[])
        .concat(pdfCommentCount()?[{k:'cm',
        label:'With the comments ('+pdfCommentCount()+'), after the '+them,
        type:'check',value:false}]:[]),ok:'Print'},function(v,why){
      /* after this question has closed, so the next one is its own */
      if(why==='alt'){setTimeout(pdfFileAsk,0);return;}
      if(!v) return;
      try{if(!board&&!book) localStorage.setItem('jv-print-layout',v.lay);
        if(dark) localStorage.setItem('jv-print-paper',v.paper);
        if(v.lay!=='slides') localStorage.setItem('jv-print-handout',v.lay);
        if(hid&&v.lay!=='slides') localStorage.setItem('jv-print-hoh',v.hoh);
        if(clicks&&!v.lec)
          localStorage.setItem('jv-print-steps',v.steps?'1':'0');}
      catch(e){}
      var rg=exportRangeParse(v.range);
      if(rg===false){toast((book?'Pages':'Slides')
        +' are numbers and ranges, like 2-6, 9',6000);return;}
      exportOnly=rg;
      try{printDeck(v.lay,!!v.cm,!!v.steps&&!v.lec,
        {hoh:hid?(v.lay==='slides'?v.hohs:v.hoh):'',lec:v.lec||'',
          which:v.which,each:v.each,paper:dark&&v.paper==='white'});}
      finally{exportOnly=null;}
    });
  }
  menuAction('#mi-pdf',function(){printAsk();});
  /* ---- Standalone HTML export ----
     One self-contained .html anyone can open without Junoview. The page's
     styles are copied in as text (pageCssText), and every notebook figure
     is a data: URI, so the file travels whole. It reads as stacked pages,
     arrow keys step through them, and Ctrl+P prints at true page size (the
     same @page rules ride along). ---- */
  /* The page's own CSS, as text. A single-file export carries its
     stylesheets inline as <style>, but the app and the web build load them
     as content-hashed files (<link rel="stylesheet">, see render/static.py)
     so the browser can cache them, and a copy that read only <style>
     elements would arrive unstyled. Both kinds are read, in document
     order. A linked sheet is fetched for its exact source text (same
     origin and immutable, so it comes from the browser's cache), and is
     rebuilt from its parsed rules only if that fails. */
  function sheetRulesText(sheet){
    var out='';
    try{
      [].forEach.call(sheet.cssRules,function(r){out+=r.cssText+'\n';});
    }catch(e){}
    return out;
  }
  function pageCssText(root){
    var els=$$('style,link[rel="stylesheet"]',root);
    return Promise.all(els.map(function(el){
      if(el.tagName==='STYLE') return Promise.resolve(styleText(el));
      return fetch(el.href).then(function(r){
        if(!r.ok) throw new Error(String(r.status));
        return r.text();
      }).catch(function(){return sheetRulesText(el.sheet);});
    })).then(function(parts){
      return parts.map(function(t){return t+'\n';}).join('');
    });
  }
  /* the same, synchronously, for a caller that cannot wait (the
     presenter window is written in the click that opens it): a linked
     sheet comes from its parsed rules, which is exact for a copy shown
     in this same browser */
  function pageCssTextNow(root){
    var css='';
    $$('style,link[rel="stylesheet"]',root).forEach(function(el){
      css+=(el.tagName==='STYLE'?styleText(el):sheetRulesText(el.sheet))
        +'\n';
    });
    return css;
  }
  /* The fonts ride inside. MathJax's stylesheet is copied into the
     standalone page with its @font-face url(https://cdn.jsdelivr.net/...)
     rules, so without this the page would show every equation in a
     fallback face offline. The fonts the page used are fetched (from the
     service worker's cache when there is no network) and written in as
     data: URIs. One that cannot be fetched is left as its URL and the
     toast says so. */
  function inlineFontUrls(css){
    /* only the faces this page has actually loaded -- MathJax declares
       all 22 up front and fetches per glyph, so packing every one in
       would add ~600KB for a deck with one equation. document.fonts
       .ready first: the print root was typeset a moment ago and its
       faces may still be on their way in. */
    var ready;
    try{ready=document.fonts.ready;}catch(e){}
    return Promise.resolve(ready).catch(function(){}).then(function(){
      return inlineFontUrls2(css);});
  }
  function inlineFontUrls2(css){
    var loaded={},anyLoaded=false;
    try{
      document.fonts.forEach(function(f){
        if(f.status==='loaded'||f.status==='loading'){
          loaded[String(f.family).replace(/^["']|["']$/g,'')]=1;anyLoaded=true;}
      });
    }catch(e){}
    var seen={},list=[];
    css.replace(/@font-face[^{]*\{([^}]*)\}/g,function(m,body){
      var fam=/font-family:\s*["']?([^;"']+)/.exec(body);
      var u=/url\((["']?)(https:\/\/cdn\.jsdelivr\.net\/[^)"']+?\.woff2?)\1\)/.exec(body);
      if(!u) return m;
      if(anyLoaded&&fam&&!loaded[fam[1].trim()]) return m;
      if(!seen[u[2]]){seen[u[2]]=1;list.push(u[2]);}
      return m;
    });
    if(!list.length) return Promise.resolve({css:css,missed:0});
    return Promise.all(list.map(function(u){
      return fetch(u).then(function(r){return r.ok?r.blob():null;})
        .then(function(b){
          if(!b) return null;
          return new Promise(function(res){
            var fr=new FileReader();
            fr.onload=function(){res(fr.result);};
            fr.onerror=function(){res(null);};
            fr.readAsDataURL(b);
          });
        }).catch(function(){return null;})
        .then(function(d){return [u,d];});
    })).then(function(pairs){
      var missed=0;
      pairs.forEach(function(p){
        if(p[1]) css=css.split(p[0]).join(p[1]); else missed++;});
      return {css:css,missed:missed};
    });
  }
  /* ---- An exported page that can be presented ----
     The pages above show every moment at once, for reading and printing.
     For a talk the standalone export also carries the show's frames: each
     slide painted by the show's own renderer at every stop, the start and
     then after each click (as the animation story paints its thumbnails,
     56-story.js). A small player (htmlPlayer, below) puts them on the
     screen one at a time, full screen, with the show's keys. A slide with
     no clicks is its printed page and is not painted twice. What arrives
     on a click carries its entrance so the player plays it, what is still
     to come is held back, what has left is gone, and a flip book is on its
     page. Each frame is marked data-jv-f (its place in the show) and
     data-jv-s (its slide). The animations-off switch belongs to the room,
     so it is off while these are painted. */
  /* ---- A page for each click ----
     A slide with builds prints once before its first click and once after
     each, in its own place. The page that was already there is its last
     step, painted again where something has moved or gone by then. A slide
     with no builds prints once, and a flip book's frames,
     already a page each, are left as they are. */
  function printStepsInline(root,ents,mixed){
    var pages=[].slice.call(root.querySelectorAll(':scope>.print-page'));
    var many={},added=0;
    ents.forEach(function(e){many[e.i]=(many[e.i]||0)+1;});
    var saved={reveal:revealCount,all:printAll,force:flipForce,
      seen:flipSeen,turn:flipTurn,nb:talkNoBuilds,story:storyPaint,cur:cur};
    try{
      talkNoBuilds=0;
      ents.forEach(function(ent,pi){
        var pg=pages[pi],s=ent.s;
        if(!pg||many[ent.i]>1) return;
        var n=+slideStops(s)||0;
        if(!n) return;
        cur=ent.i;printAll=0;flipForce=null;
        if(mixed&&printPageH) printPageH.h=0;
        /* a walkthrough's last step has a page of its own, because the
           page that was there has the code whole */
        var to=n+(cwOnSlide(s)?1:0);
        function still(page,k){
          revealCount=k;flipSeen={};flipTurn={};storyPaint=true;
          fillPrintPage(page,s,ent.i,pageOf(s));
          fxFinish(page);
          storyPaint=false;
        }
        for(var k=0;k<to;k++){
          var page=document.createElement('div');
          page.className='print-page jv-step';
          if(mixed) page.dataset.page=pageOf(s).id;
          root.insertBefore(page,pg);
          still(page,k);
          page.setAttribute('data-jv-s',ent.i);
          page.setAttribute('data-jv-k',k);
          added++;
        }
        pg.setAttribute('data-jv-k',n);
        /* the last of them is without what has gone, with what the last click
           points out, and has what moved where it ends */
        if(to===n&&(s.annots||[]).some(function(a){
          return a&&!a.hide&&(animOut(a)!=null||a.focus);})){
          pg.innerHTML='';still(pg,n);
        } else if(typeof mopAny==='function'&&mopAny(s)
          ||typeof flmClicks==='function'&&(s.annots||[]).some(flmClicks)){
          pg.innerHTML='';
          printAll=saved.all;mopWhole=flmWhole=true;
          try{fillPrintPage(pg,s,ent.i,pageOf(s));}
          finally{mopWhole=flmWhole=false;}
        }
      });
    } finally {
      revealCount=saved.reveal;printAll=saved.all;flipForce=saved.force;
      flipSeen=saved.seen;flipTurn=saved.turn;talkNoBuilds=saved.nb;
      storyPaint=saved.story;cur=saved.cur;
    }
    return added;
  }
  /* how many clicks the slides an export takes hold, all told */
  function exportStepsCount(){
    var n=0;
    try{
      outputSlides().forEach(function(e){
        n+=(+slideStops(e.s)||0)+(cwOnSlide(e.s)?1:0);});
    }catch(err){n=0;}
    return n;
  }
  function printFrames(root,ents,mixed){
    var box=document.createElement('div');box.id='jv-frames';
    root.appendChild(box);
    var pages=[].slice.call(root.querySelectorAll(':scope>.print-page'));
    var many={},done={},order=0,films=typeof flmMark==='function';
    if(films) flmOut=[];
    ents.forEach(function(e){many[e.i]=(many[e.i]||0)+1;});
    /* its slide's number, how long each frame stays when the next one comes
       by itself, that the next one is part of the same click (After
       previous), and that a press does not move its slide on */
    var loops=!!(pres.auto&&pres.auto.on);
    function timeIt(page,s,k,n){
      page.setAttribute('data-jv-n',slideNo(pres.slides.indexOf(s)));
      var w=advWait(s,k,loops);
      if(w) page.setAttribute('data-jv-w',w);
      if(k<n&&autoAfter(s,k)>0) page.setAttribute('data-jv-a','1');
      if(s.advc&&k>=n) page.setAttribute('data-jv-nc','1');
    }
    /* how its slide arrives, and for how long, and, where a slide comes by
       Move, what each thing is called on the frames it moves between */
    var moves=ents.some(function(e){return transBase(transFor(e.i))==='move';});
    function transIt(page,ent){
      var k=transFor(ent.i);
      k=transBase(k)==='move'?'move':transCross(k);
      if(k) page.setAttribute('data-jv-t',k+' '+transDurMs(ent.i));
      if(pres.xfer&&pres.xfer.tr)
        page.setAttribute('data-jv-r',ent.s.sec||'');
      if(!moves) return;
      var keys=flipKeys(ent.s);
      $$('.an-item[data-idx]',page).forEach(function(el){
        var o=keys[el.getAttribute('data-idx')];
        if(o) el.setAttribute('data-jv-o',o);
      });
    }
    var saved={reveal:revealCount,all:printAll,force:flipForce,
      seen:flipSeen,turn:flipTurn,nb:talkNoBuilds,story:storyPaint,cur:cur,
      rest:fxRest,tail:cascTail};
    try{
      talkNoBuilds=0;fxRest=false;fxFrames=true;
      ents.forEach(function(ent,pi){
        if(done[ent.i]) return;
        done[ent.i]=1;
        var s=ent.s;
        cur=ent.i;printAll=0;flipForce=null;
        var n=+slideStops(s)||0;
        if(!n&&many[ent.i]===1&&pages[pi]){
          pages[pi].setAttribute('data-jv-f',order++);
          timeIt(pages[pi],s,0,0);
          transIt(pages[pi],ent);
          if(films) flmMark(pages[pi],s,0);
          return;
        }
        for(var k=0;k<=n;k++){
          revealCount=k;flipSeen={};flipTurn={};storyPaint=true;cascTail=0;
          var page=document.createElement('div');
          page.className='print-page jv-frame';
          if(mixed) page.dataset.page=pageOf(s).id;
          box.appendChild(page);
          fillPrintPage(page,s,ent.i,pageOf(s));
          /* how long what arrives or leaves on this click takes, seconds */
          if(cascTail>0) page.setAttribute('data-jv-l',+cascTail.toFixed(2));
          page.setAttribute('data-jv-f',order++);
          page.setAttribute('data-jv-s',ent.i);
          page.setAttribute('data-jv-k',k);
          timeIt(page,s,k,n);
          transIt(page,ent);
          if(k&&typeof mopMark==='function') mopMark(page,s,k);
          if(films) flmMark(page,s,k);
          storyPaint=false;
        }
        /* and the page itself, which has the slide whole */
        if(films) ents.forEach(function(e,j){
          if(e.i===ent.i&&pages[j]) flmMark(pages[j],s,null);});
      });
    } finally {
      revealCount=saved.reveal;printAll=saved.all;flipForce=saved.force;
      flipSeen=saved.seen;flipTurn=saved.turn;talkNoBuilds=saved.nb;
      storyPaint=saved.story;cur=saved.cur;
      fxRest=saved.rest;fxFrames=false;cascTail=saved.tail;
    }
    return order;
  }
  /* A picture or a clip is written once. A frame per click repeats each
     one on its slide once a frame, as data: URLs, so each distinct one is
     taken out of the markup into a table (JV_IMGS) and put back as the page
     loads (htmlPlayer). {list} */
  function htmlPicTable(root){
    var list=[],at=new Map();
    $$(['img','video','audio'].map(function(k){
      return k+'[src^="data:"]';}).join(),root).forEach(function(im){
      var u=im.getAttribute('src');
      if(u.length<2048) return;
      var i=at.get(u);
      if(i===undefined){i=list.length;list.push(u);at.set(u,i);}
      im.setAttribute('data-jv-img',i);im.removeAttribute('src');
    });
    return list;
  }
  /* The player, in the exported page. Turned into text (String) and run
     there, so it uses nothing from this closure -- and no "<" followed
     by "/", which would end its script. Present (or F5) starts it from
     the slide in view; then the show's keys: Right, Down, Space, Page
     Down, Enter or a click for the next click; Left, Up, Page Up or
     Backspace for the one before; Home and End; F for full screen;
     Escape to stop. By touch, a tap is the next click, a sideways swipe
     the next or the one before, and Back and End show come up after a
     touch. The counter says the slide, and the click of it. */
  /* Play with narration. A deck with recorded narration is exported with
     each slide's recording (NARR: slide -> {src, dur, clk, n0}), and its
     page has a second button beside Present. The show then runs by
     itself: each slide speaks when it arrives, its recorded clicks come
     when they were made (timed off the voice), and the next slide follows
     when the voice ends, as in Junoview's own show. The viewer's own key
     or click takes that slide back, and the next slide runs itself again.
     Present alone stays silent. */
  function htmlNarrTable(){
    var out={},jobs=[];
    (pres.slides||[]).forEach(function(s,i){
      var n=(typeof narrOf==='function')?narrOf(s):null;
      if(!n||s.hide) return;
      jobs.push(mediaGet(n.vkey).then(function(rec){
        if(!rec||typeof rec.src!=='string'||rec.src.indexOf('data:')) return;
        var e={src:rec.src,dur:+n.dur||0};
        if(Array.isArray(n.clk)) e.clk=n.clk;
        if(n.n0) e.n0=n.n0;
        out[i]=e;
      }).catch(function(){}));
    });
    return Promise.all(jobs).then(function(){return out;});
  }
  /* The times (a frame's data-jv-w, the seconds until the next one comes
     by itself) and LOOP, a show that runs by itself from its end to its
     start. It stops while somebody is at the screen and for twenty seconds
     after, as in the app. S pauses the times and resumes them. */
  /* A slide arrives as the show has it arrive. A frame stands in a box of
     its own with its sheet (what transDraw, DRAW here, moves, clips and
     fades). Nothing in either slide is taken out of the page and put back,
     which would replay its entrances. Move takes each thing on both slides
     from where it was. XFER is the talk's way into its next presentation,
     for a slide with none of its own. */
  /* Motion paths. A frame has each object where it ends. What moves to get
     there on its click says how (data-jv-p), and MOVE, the app's mopMove,
     plays it. One still going when the next click comes goes on in the
     next frame. A step back, or a slide arrived at, plays none.
     A chart that turns into another on its click (47c) has with it the
     drawings it goes through and how long each change takes (data-jv-c);
     MORPH and TWEEN are the app's chartMorph and chartTween, there when a
     chart needs them. So has an equation or a shape (data-jv-m); ITEM and
     ITWEEN are itemMorph and itemTween (47g). One still going when the next
     click comes goes on as a movement does, unless what it is of has
     another change on that click. A mark on it goes along (data-jv-h: where
     it is as each begins, how long they take and what it is on); MARK is the
     app's mkGo (48q3). */
  /* Animated drawings. FILMS has each once, for the colours of its slide;
     KIT, SHOW and FRAME are the app's filmKit, filmShow and filmFrame. One
     plays in the show as its frames say, and on the page, straight through,
     from when it is first scrolled to. */
  /* What arrives or leaves on a click plays when the show goes on to that
     click, and only then: on a slide that is gone back to, or with motion
     turned down, it is simply there, or gone (FINISH, fxFinish). What a
     stylesheet cannot draw is marked on the frames (data-fx), and FX is the
     app's fxKit, there when some is.
     What is pointed out on a click (48r) is drawn on its frames as it looks
     when it is there. GO and WAS, focusGo and focusWas, play it from how the
     frame before was. WINDS is clipWinds (49), for a page with a clip. */
  function htmlPlayer(W,IMGS,NARR,LOOP,DRAW,XFER,MOVE,MORPH,TWEEN,ITEM,
      ITWEEN,FILMS,KIT,SHOW,FRAME,FINISH,FX,GO,WAS,WINDS,MARK){
    var d=W.document;
    NARR=NARR||{};
    /* A clip plays from a blob: URL, one for all its copies: each would
       read a data: URL whole. */
    var blobs={};
    function blobOf(i,u){
      if(!blobs[i]) try{
        var m=/^data:([^,]*?);base64,/.exec(u),b=W.atob(u.slice(m[0].length)),
          n=b.length,a=new W.Uint8Array(n);
        while(n--) a[n]=b.charCodeAt(n);
        blobs[i]=W.URL.createObjectURL(new W.Blob([a],{type:m[1]}));
      }catch(e){blobs[i]=u;}
      return blobs[i];
    }
    [].forEach.call(d.querySelectorAll('[data-jv-img]'),function(im){
      var i=+im.getAttribute('data-jv-img'),u=IMGS[i];
      if(u) im.setAttribute('src',im.tagName==='IMG'?u:blobOf(i,u));
    });
    var frames=[].slice.call(d.querySelectorAll('[data-jv-f]'))
      .sort(function(a,b){
        return (+a.getAttribute('data-jv-f'))-(+b.getAttribute('data-jv-f'));});
    if(!frames.length) return;
    var slides=[],numbers={},at=0,ov=null,stage=null,num=null;
    frames.forEach(function(f){
      var sl=f.getAttribute('data-jv-s');
      if(slides.indexOf(sl)>=0) return;
      slides.push(sl);
      numbers[sl]=+f.getAttribute('data-jv-n');
    });
    var btn=d.createElement('button');
    btn.type='button';btn.id='jv-present';
    btn.innerHTML='<svg viewBox="0 0 16 16" width="14" height="14" '
      +'aria-hidden="true"><path d="M4 2.5v11l9-5.5z" fill="currentColor">'
      +'</path></svg> Present';
    btn.title='Present full screen (F5)';
    d.body.appendChild(btn);
    /* the recorded voice, its clicks, and the move on */
    var auto=false,heard=null,run=null,voice=null,tick=0,nb=null;
    if(Object.keys(NARR).length){
      nb=d.createElement('button');
      nb.type='button';nb.id='jv-narrate';
      nb.innerHTML='<svg viewBox="0 0 16 16" width="14" height="14" '
        +'aria-hidden="true"><path d="M2 6h3l4-3.5v11L5 10H2z" '
        +'fill="currentColor"></path><path d="M11 5.5q1.6 2.5 0 5M12.8 '
        +'3.8q3 4.2 0 8.4" fill="none" stroke="currentColor" '
        +'stroke-width="1.4" stroke-linecap="round"></path></svg>'
        +' Play with narration';
      nb.title='Play with the recorded narration';
      d.body.appendChild(nb);
      var place=function(){nb.style.right=(16+btn.offsetWidth+10)+'px';};
      place();W.addEventListener('load',place);
      nb.addEventListener('click',function(){start(here(),true);});
    }
    var tmr=0,left=0,due=0,hands=false,handsT=0,pt=null,still=false,wake=null;
    function timeRun(){
      if(!left||hands||still||tmr||!ov) return;
      due=Date.now()+left;
      tmr=W.setTimeout(timeUp,left);
    }
    function timeHold(){
      if(!tmr) return;
      W.clearTimeout(tmr);tmr=0;left=Math.max(50,due-Date.now());
    }
    function timeOff(){if(tmr) W.clearTimeout(tmr);tmr=0;left=0;}
    function timeUp(){
      tmr=0;
      if(!ov) return;
      /* not over a voice, which moves its own slide on, or a film */
      var busy=(run&&run.follow)||(auto&&voice&&voice.src&&!voice.paused
        &&!voice.ended);
      [].forEach.call(stage.querySelectorAll('video,audio'),function(v){
        if(!v.paused&&!v.ended&&!v.loop&&!clip(v)[2]) busy=true;});
      if(busy){left=500;timeRun();return;}
      left=0;
      if(frames.length>at+1) show(at+1,true); else round();
    }
    function round(){
      if(!LOOP) return false;
      heard=null;show(0,true);
      return true;
    }
    function timeSet(){
      timeOff();
      var w=+frames[at].getAttribute('data-jv-w')||0;
      if(w>0&&(LOOP||frames.length>at+1)){left=w*1000+wait;timeRun();}
    }
    function hand(e){
      if(!ov||!LOOP) return;
      if(e.type==='pointermove'){
        var was=pt;
        pt=[e.screenX,e.screenY];
        if(!was||3>Math.abs(pt[0]-was[0])+Math.abs(pt[1]-was[1])) return;
      }
      hands=true;timeHold();
      W.clearTimeout(handsT);
      handsT=W.setTimeout(function(){hands=false;timeRun();},20000);
    }
    ['pointermove','pointerdown','keydown','wheel'].forEach(function(k){
      d.addEventListener(k,hand,true);});
    function slideFrames(sl){
      var o=[];
      frames.forEach(function(f,j){
        if(f.getAttribute('data-jv-s')===sl) o.push(j);});
      return o;
    }
    /* the frame of slide sl with k clicks shown */
    function frameAt(sl,k){
      var o=slideFrames(sl);
      if(!o.length) return at;
      for(var j=0;j!==o.length;j++)
        if((+frames[o[j]].getAttribute('data-jv-k')||0)===k) return o[j];
      return k<=0?o[0]:o[o.length-1];
    }
    function speak(sl){
      heard=sl;run=null;
      if(!voice){voice=new W.Audio();voice.addEventListener('ended',ended);}
      try{voice.pause();}catch(e){}
      var n=NARR[sl];
      if(!n){voice.removeAttribute('src');return;}
      run={sl:sl,n:n,i:0,follow:Array.isArray(n.clk)};
      voice.src=n.src;
      var p=voice.play();
      if(p&&p.catch) p.catch(function(){if(run) run.follow=false;});
      if(run.follow&&n.n0) show(frameAt(sl,n.n0),true);
    }
    function follow(){
      if(!run||!run.follow||!voice||voice.paused) return;
      var t=voice.currentTime||0,c=run.n.clk;
      while(run&&run.i<c.length&&c[run.i][0]<=t){
        var k=c[run.i][1];run.i++;
        show(frameAt(run.sl,k),true);
      }
    }
    function ended(){
      if(!run||!run.follow||!ov) return;
      var c=run.n.clk,sl=run.sl;
      while(run.i<c.length){var k=c[run.i][1];run.i++;show(frameAt(sl,k),true);}
      for(var j=at+1;j<frames.length;j++)
        if(frames[j].getAttribute('data-jv-s')!==sl){show(j,true);return;}
      round();
    }
    var fitW=0,fitH=0;
    function fit(){
      if(!stage) return;
      /* the overlay's own size: the window's counts the scrollbar of
         the page underneath */
      fitW=ov.clientWidth;fitH=ov.clientHeight;
      [].forEach.call(stage.querySelectorAll('.print-page'),function(f){
        var w=f.offsetWidth||1280,h=f.offsetHeight||720;
        var k=Math.min((fitW||W.innerWidth)/w,(fitH||W.innerHeight)/h);
        f.style.transform='translate(-50%,-50%) scale('+k+')';
      });
    }
    /* The overlay is watched as well as the window. A phone makes it as
       wide as the page behind, and htmlPageFit narrows that page after
       #present has put up the first slide, or after the phone is turned:
       no resize event says so. The watch also reports as it begins, so
       only a new size ends what is moving. */
    function refit(){
      if(!ov||(ov.clientWidth===fitW&&ov.clientHeight===fitH)) return;
      over();fit();
    }
    var ro=W.ResizeObserver?new W.ResizeObserver(refit):null;
    var kit=FILMS&&KIT(),films=kit&&SHOW(kit),filmsOn={};
    function calm(){
      try{return W.matchMedia('(prefers-reduced-motion: reduce)').matches;}
      catch(e){return false;}
    }
    function filmsPlay(box){
      if(!films) return;
      var was=filmsOn;
      films.off(box);
      filmsOn=FRAME(box,was,FILMS,kit,films,calm());
      Object.keys(filmsOn).forEach(function(n){
        var r=filmsOn[n];
        if(r!==was[n]&&!r.rest&&r.part>0)
          wait=Math.max(wait,films.lasts(FILMS[n],r.part)*1000);
      });
    }
    function filmsInPage(){
      if(!films||calm()||!W.IntersectionObserver) return;
      var io=new W.IntersectionObserver(function(es){
        es.forEach(function(e){
          if(!e.isIntersecting) return;
          io.unobserve(e.target);
          FRAME(e.target,{},FILMS,kit,films,false);
        });},{threshold:0.35});
      [].forEach.call(d.querySelectorAll('#print-root>.print-page'),
        function(p){if(p.querySelector('[data-jv-d]')) io.observe(p);});
    }
    var fx=FX&&FX();
    function stepOn(a,b){
      function k(f){return +f.getAttribute('data-jv-k')||0;}
      return a.getAttribute('data-jv-s')===b.getAttribute('data-jv-s')
        &&k(b)-k(a)===1;
    }
    function effects(box,f,on){
      if(!on||calm()){FINISH(box);return;}
      wait=Math.max(wait,(+f.getAttribute('data-jv-l')||0)*1000);
      if(fx) [].forEach.call(box.querySelectorAll('[data-fx]'),fx.go);
    }
    function pointed(was,box,a,b){
      var to=box.querySelector('.slide'),old=was&&a.getAttribute('data-jv-s')
        ===b.getAttribute('data-jv-s')&&was.querySelector('.slide');
      if(GO&&to&&!calm()) GO(to,old?WAS(old):null,!(was&&stepOn(a,b)));
    }
    /* A clip goes on from where it was as its slide goes on, and one that
       starts by itself does so as it arrives. (data-jv-v: where it starts
       and stops, and whether it goes round, starts by itself and leaves on
       this click; mediaElement, 49.) */
    var clipAt={};
    function clip(v){return JSON.parse(v.getAttribute('data-jv-v')||'[]');}
    function clipsOn(was,box,same){
      function each(b,f){
        [].forEach.call(b.querySelectorAll('[data-jv-v]'),function(v){
          f(v,v.closest('.an-item').getAttribute('data-idx'),
            !v.closest('.an-prebuild'));});
      }
      if(!same) clipAt={};
      else each(was,function(v,i,here){
        if(!here) clipAt[i]=null;
        else if(v.readyState) clipAt[i]={t:v.currentTime,
          on:!v.paused&&!v.ended,vol:v.volume,mute:v.muted};
      });
      each(box,function(v,i,here){
        var a=clipAt[i],c=clip(v);
        if(!here) return;
        if(a){v.currentTime=a.t;v.volume=a.vol;v.muted=a.mute;}
        if(c[4]||!(a?a.on:c[3])) return;
        var p=v.play();
        if(p&&p.catch) p.catch(function(){});
      });
    }
    var going=[],turning=[],wait=0;
    function long(m){return m.n?m.w+m.d*m.n*(m.b?2:1):Infinity;}
    function glide(box,from,to){
      var lay=box.querySelector('.annot-layer'),now=W.performance.now();
      var same=from&&from.getAttribute('data-jv-s')
        ===to.getAttribute('data-jv-s');
      var step=same?(+to.getAttribute('data-jv-k')||0)
        -(+from.getAttribute('data-jv-k')||0):0;
      wait=0;
      if(!same||0>step){going=[];turning=[];}
      try{
        if(W.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
      }catch(e){}
      if(!lay) return;
      if(step===1) [].forEach.call(box.querySelectorAll('[data-jv-p]'),
        function(e){
          JSON.parse(e.getAttribute('data-jv-p')).forEach(function(m){
            going.push({i:e.getAttribute('data-idx'),m:m,t0:now});
            if(isFinite(long(m))) wait=Math.max(wait,long(m));
          });
        });
      if(step===1) ['data-jv-c','data-jv-m'].forEach(function(k){
        [].forEach.call(box.querySelectorAll('['+k+']'),function(e){
          var i=e.getAttribute('data-idx'),ms=JSON.parse(e.getAttribute(k)),
            n=ms.reduce(function(a,b){return a+b;},0);
          turning=turning.filter(function(g){return g.i!==i&&g.on!==i;});
          turning.push({i:i,ms:ms,n:n,t0:now,chart:k==='data-jv-c',
            was:[].slice.call(e.querySelector('template').content.children)});
          wait=Math.max(wait,n);
        });});
      if(step===1) [].forEach.call(box.querySelectorAll('[data-jv-h]'),
        function(e){
          var i=e.getAttribute('data-idx'),
            h=JSON.parse(e.getAttribute('data-jv-h'));
          turning=turning.filter(function(g){return g.i!==i;});
          turning.push({i:i,ms:h[1],n:h[1].reduce(function(a,b){
            return a+b;},0),t0:now,mark:h[0],on:String(h[2])});
        });
      turning.forEach(function(g){
        var t=now-g.t0,e=box.querySelector('.an-item[data-idx="'+g.i+'"]');
        if(!e||t>=g.n) return;
        if(g.mark){MARK(e,g.mark,g.ms,t,g.on);return;}
        try{
          if(g.chart) MORPH(e,g.was.concat(e.querySelector('.an-chartsvg')),
            g.ms,t,TWEEN);
          else ITEM(e,g.was,g.ms,t,ITWEEN);
        }catch(x){}              /* it is there as it will be */
      });
      going.forEach(function(g){
        if(now-g.t0>=long(g.m)) return;
        [].forEach.call(box.querySelectorAll('[data-idx="'+g.i+'"]'),
          function(e){MOVE(e,g.m,lay.offsetWidth,lay.offsetHeight,now-g.t0);});
      });
    }
    var ending=null;
    function over(){if(ending) ending();}
    function arrives(a,b){
      if(a.getAttribute('data-jv-s')===b.getAttribute('data-jv-s')) return '';
      try{
        if(W.matchMedia('(prefers-reduced-motion: reduce)').matches) return '';
      }catch(e){}
      var t=b.getAttribute('data-jv-t');
      return t||(a.getAttribute('data-jv-r')!==b.getAttribute('data-jv-r')
        ?XFER:'')||'';
    }
    function cross(was,now,how){
      var ms=+how.split(' ')[1]||500,kind=how.split(' ')[0];
      var a=was.querySelector('.print-page'),b=now.querySelector('.print-page');
      if(kind==='move'){
        fly(a,b,ms);was.remove();
        return;
      }
      [].forEach.call(was.querySelectorAll('video,audio,iframe'),
        function(m){m.remove();});
      var r=a.getBoundingClientRect(),q=b.getBoundingClientRect();
      var same=['left','top','width','height'].every(function(k){
        return 1>Math.abs(r[k]-q[k]);});
      var sheet=was.firstChild;
      if(same) [was,now].forEach(function(e){
        e.style.left=r.left+'px';e.style.top=r.top+'px';
        e.style.width=r.width+'px';e.style.height=r.height+'px';});
      else sheet.style.background='#000';
      ending=DRAW(sheet,now,kind,ms,function(){
        ending=null;was.remove();
        now.style.left=now.style.top='';
        now.style.width=now.style.height='';
      });
    }
    function fly(a,b,ms){
      var at0={},k=b.getBoundingClientRect().width/(b.offsetWidth||1);
      [].forEach.call(a.querySelectorAll('[data-jv-o]'),function(e){
        at0[e.getAttribute('data-jv-o')]=e.getBoundingClientRect();});
      var on=[];
      [].forEach.call(b.querySelectorAll('[data-jv-o]'),function(e){
        var w=at0[e.getAttribute('data-jv-o')],n=e.getBoundingClientRect();
        if(!w||!w.width||!w.height||!n.width||!n.height) return;
        var dx=w.left-n.left,dy=w.top-n.top,sx=w.width/n.width,
          sy=w.height/n.height;
        if(1>Math.abs(dx)&&1>Math.abs(dy)&&0.01>Math.abs(sx-1)
          &&0.01>Math.abs(sy-1)) return;
        var base=e.style.transform||'';
        on.push(e.animate([{transformOrigin:'0 0',transform:'translate('
            +dx/k+'px,'+dy/k+'px) scale('+sx+','+sy+') '+base},
          {transformOrigin:'0 0',transform:base||'none'}],
          {duration:ms,easing:'cubic-bezier(.4,0,.2,1)'}));
      });
      ending=function(){
        ending=null;
        on.forEach(function(x){try{x.cancel();}catch(e){}});};
    }
    /* One screen over the slide: black, white, or the end of the show.
       `w` is which, and the same again takes it away. */
    var cover=null,digits='',digitsT=0,restT=0;
    function covered(w){return !!cover&&cover.className==='jv-cover '+w;}
    function covers(w){
      var was=covered(w);
      if(cover){cover.remove();cover=null;}
      if(!w||was) return;
      cover=d.createElement('div');cover.className='jv-cover '+w;
      if(w==='end') cover.textContent='End of the show. Click to leave.';
      ov.insertBefore(cover,bar);
    }
    /* the pointer goes while it rests on the show */
    function rests(e){
      if(!ov) return;
      W.clearTimeout(restT);
      if(ov.className&&!e.movementX&&!e.movementY) return;
      ov.className='';
      restT=W.setTimeout(function(){if(ov) ov.className='jv-rest';},2500);
    }
    function show(i,self){
      if(!ov) return;
      covers('');
      i=Math.max(0,Math.min(frames.length-1,i));
      /* Next at the end, Back at the start: what is up stays, with its
         entrances and its videos as they are */
      if(stage.lastChild&&i===at&&!LOOP) return;
      over();
      var was=stage.lastChild,from=frames[at];
      at=i;
      var c=frames[at].cloneNode(true);
      c.removeAttribute('data-jv-f');
      var box=d.createElement('div'),sheet=d.createElement('div');
      box.className='jv-box';sheet.className='jv-sheet';
      sheet.appendChild(c);box.appendChild(sheet);
      stage.insertBefore(box,was);fit();
      clipsOn(was,box,!!was&&from.getAttribute('data-jv-s')
        ===frames[at].getAttribute('data-jv-s'));
      glide(box,was?from:null,frames[at]);
      filmsPlay(box);
      effects(box,frames[at],!!was&&stepOn(from,frames[at]));
      pointed(was,box,from,frames[at]);
      var how=was?arrives(from,frames[at]):'';
      if(how) cross(was,box,how);
      else if(was) was.remove();
      if(was&&!how) walk(from,c);
      var sl=frames[at].getAttribute('data-jv-s'),k=0,n=0;
      frames.forEach(function(f,j){
        if(f.getAttribute('data-jv-s')!==sl) return;
        n++;if(j<at) k++;});
      num.textContent=(slides.indexOf(sl)+1)+' / '+slides.length
        +(n>1?', click '+k+' of '+(n-1):'');
      /* a slide arriving speaks, and the viewer's own step on a speaking
         slide takes it back from the recording */
      if(auto){
        if(sl!==heard) speak(sl);
        else if(!self&&run) run.follow=false;
      }
      tools();
      timeSet();
    }
    /* A code walkthrough's light moves and its code scrolls from one frame
       of a slide to the next, as in the show. Both steps are recorded on
       the frames, so what is animated is read off them. */
    function walk(a,b){
      if(a.getAttribute('data-jv-s')!==b.getAttribute('data-jv-s')) return;
      [].forEach.call(b.querySelectorAll('.an-code-walk'),function(n){
        var o=a.querySelector('.an-code-walk[data-idx="'
          +n.getAttribute('data-idx')+'"]');
        if(!o) return;
        var p=o.querySelector('.an-code-pre'),q=n.querySelector('.an-code-pre');
        function go(e,k,x,y){
          if(x===y) return;
          var f=[{},{}];f[0][k]=x;f[1][k]=y;
          e.animate(f,{duration:450,easing:'cubic-bezier(.4,0,.2,1)'});
        }
        if(p&&q) go(q,'transform',p.style.transform||'none',
          q.style.transform||'none');
        function lit(box,e){
          return !box.classList.contains('cw-dim')||e.classList.contains('lit');}
        var was=o.querySelectorAll('.cw-ln');
        [].forEach.call(n.querySelectorAll('.cw-ln'),function(e,i){
          if(was[i]) go(e,'opacity',lit(o,was[i])?1:0.28,lit(n,e)?1:0.28);});
      });
    }
    function full(on){
      try{
        if(on&&!d.fullscreenElement&&ov.requestFullscreen)
          ov.requestFullscreen().catch(function(){});
        else if(!on&&d.fullscreenElement) d.exitFullscreen();
      }catch(e){}
    }
    function step(n){
      /* the end screen, and one more Next leaves; Back is the slide again */
      if(covered('end')){if(n>0) stop(); else covers('');return;}
      if(cover){covers('');return;}
      if(n>0&&at===frames.length-1){
        if(LOOP) round(); else if(!auto) covers('end');
      }
      else show(n>0?at+1:before());
    }
    /* the frame Back goes to: before the last click, and with it what came
       by itself after it (stopBack, 15) */
    function before(){
      var j=at-1;
      while(j>=0&&frames[j].getAttribute('data-jv-a')) j--;
      return j>=0?j:at;
    }
    /* By touch (or with a pen). The buttons come up once the finger has
       been off the screen for a moment, and go by themselves: so none
       comes up under a second quick tap, and none before the tap's own
       click, which iOS drops when something new to press has appeared. A
       mouse or a key never brings them up. */
    var finger=false,press=null,gone=0,bar=null,barT=0,back=null,onward=null;
    function tool(word,path,go){
      var b=d.createElement('button');
      b.type='button';b.tabIndex=-1;
      b.innerHTML='<svg viewBox="0 0 16 16" width="14" height="14" '
        +'aria-hidden="true" fill="none" stroke="currentColor" '
        +'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        +'<path d="'+path+'"/>';
      b.appendChild(d.createTextNode(word));
      b.addEventListener('click',go);
      bar.appendChild(b);
      return b;
    }
    /* A woken HTML box takes every touch on it. Is there no room beside it
       to touch the show? */
    function filled(){
      var b=stage.querySelector('.an-awake'),r=b&&b.getBoundingClientRect();
      return !!r&&40>r.left&&40>r.top&&40>fitW-r.right&&40>fitH-r.bottom;
    }
    /* Back from the second step on, and Next as far as the last. One that
       goes leaves its place empty, and the place is still the bar's: under
       a quick finger nothing moves, and a tap where Back was is not a step
       forward. */
    function tools(){
      back.hidden=!at;
      if(onward) onward.hidden=!LOOP&&at===frames.length-1;
    }
    /* Next is for a show with something a tap does not step past: a slide
       that no click moves on, an HTML box, a clip. */
    function taps(){
      return !frames.some(function(f){
        return f.getAttribute('data-jv-nc')
          ||f.querySelector('.an-html-live,.an-video');});
    }
    function barUp(){
      W.clearTimeout(barT);
      barT=W.setTimeout(function(){
        tools();bar.className='jv-bar on';
        barT=W.setTimeout(barDown,4000);
      },400);
    }
    function barDown(){
      if(filled()) barT=W.setTimeout(barDown,1000);
      else bar.className='jv-bar';
    }
    /* what a stroke across the screen is: 1 on, -1 back, 0 neither */
    function stroke(dx,dy,ms){
      if(ms>700||60>Math.abs(dx)||1.5*Math.abs(dy)>Math.abs(dx)) return 0;
      return dx>0?-1:1;
    }
    /* While the page is pinched bigger, one finger looks about it. Else its
       strokes are the show's, not the browser's (touch-action). */
    var vv=W.visualViewport;
    function big(){return !!vv&&vv.scale>1.01;}
    function room(){if(ov) ov.style.touchAction=big()?'auto':'';}
    if(vv) vv.addEventListener('resize',room);
    /* A second finger makes it no stroke. Nor is a press on a live HTML box
       one: it is the box's, and does not get here (hbKeyGuard). Along a
       clip's controls it winds the clip. */
    function pressed(e){
      press=null;
      if(!finger) return;
      W.clearTimeout(barT);
      if(e.isPrimary&&!big()&&!(WINDS&&WINDS(e)))
        press=[e.clientX,e.clientY,Date.now()];
    }
    /* Chrome lets a stroke it may not scroll by coast on unseen, and the
       next tap only stops that, unless the stroke is taken here. A tap that
       trembles stays a tap. */
    function moved(e){
      var t=e.touches[0];
      if(press&&e.cancelable
        &&Math.abs(t.clientX-press[0])+Math.abs(t.clientY-press[1])>6)
        e.preventDefault();
    }
    function lifted(e){
      var p=press;press=null;
      if(!finger) return;
      barUp();
      if(!p||e.type!=='pointerup') return;
      var n=stroke(e.clientX-p[0],e.clientY-p[1],Date.now()-p[2]);
      if(n) step(n);
    }
    d.addEventListener('pointerdown',function(e){
      finger=e.pointerType!=='mouse';},true);
    d.addEventListener('fullscreenchange',function(){
      if(ov&&finger&&!d.fullscreenElement) barUp();});
    function start(i,narrated){
      /* End show is where Present is: not the second of two quick taps */
      if(ov||(finger&&500>Date.now()-gone)) return;
      auto=!!narrated;heard=null;run=null;
      if(auto) tick=W.setInterval(follow,100);
      ov=d.createElement('div');ov.id='jv-show';
      ov.setAttribute('role','dialog');
      ov.setAttribute('aria-label','Presentation');
      stage=d.createElement('div');stage.className='jv-stage';
      num=d.createElement('div');num.className='jv-num';
      bar=d.createElement('div');bar.className='jv-bar';
      back=tool('Back','M10 3 5 8l5 5',function(){step(-1);});
      onward=taps()?null:tool('Next','M6 3l5 5-5 5',function(){step(1);});
      tool('End show','M4 4l8 8M12 4l-8 8',stop);
      ov.appendChild(stage);ov.appendChild(num);ov.appendChild(bar);
      /* First in the page: url(#id) finds the first element of that id, and
         a gradient or a clip in a frame that is hidden paints nothing. */
      d.body.insertBefore(ov,d.body.firstChild);
      d.documentElement.style.overflow='hidden';   /* no page scrolling under it */
      /* ...nor the strip the page keeps for its scroll bar */
      d.documentElement.style.scrollbarGutter='auto';
      /* pinched bigger, a finger that goes past the page's edge would have
         the browser go back a page, or load this one again */
      d.documentElement.style.overscrollBehavior='none';
      /* a clip playing on the page stops for the show */
      [].forEach.call(d.querySelectorAll('#print-root video,#print-root audio'),
        function(v){v.pause();});
      if(ro) ro.observe(ov);
      ov.addEventListener('click',function(e){
        /* a link within the file goes there in the show */
        var l=e.target.closest&&e.target.closest('a[href^="#jv"]');
        if(l){
          e.preventDefault();
          var t=d.getElementById(l.getAttribute('href').slice(1)),
            p=t&&t.closest('.print-page');
          if(p) show(frameAt(p.getAttribute('data-jv-s'),0));
          return;
        }
        /* a press on a clip is the clip's (htmlClips) */
        if(e.target.closest&&e.target.closest('a,button,input,textarea,'
          +'select,video,iframe,.an-video,.jv-bar')) return;
        if(frames[at].getAttribute('data-jv-nc')&&!cover) return;
        step(1);
      });
      ov.addEventListener('mousemove',rests);
      ov.addEventListener('pointerdown',pressed);
      ov.addEventListener('touchmove',moved,{passive:false});
      ov.addEventListener('pointerup',lifted);
      ov.addEventListener('pointercancel',lifted);
      if(films) films.only(ov);
      room();
      if(finger) barUp();
      full(true);
      hands=false;still=false;pt=null;
      if(LOOP) try{W.navigator.wakeLock.request('screen').then(function(w){
        if(ov) wake=w; else w.release();},function(){});}catch(e){}
      show(i);
    }
    function stop(){
      if(!ov) return;
      /* the voice stops with the show */
      auto=false;heard=null;run=null;
      if(tick){W.clearInterval(tick);tick=0;}
      if(voice){try{voice.pause();}catch(e){}}
      over();
      timeOff();W.clearTimeout(handsT);
      W.clearTimeout(barT);gone=Date.now();
      if(wake){try{wake.release();}catch(e){} wake=null;}
      full(false);
      var sl=frames[at].getAttribute('data-jv-s');
      if(ro) ro.disconnect();
      ov.remove();ov=null;stage=null;cover=null;
      filmsOn={};
      if(films) films.only(null);
      d.documentElement.style.overflow='';
      d.documentElement.style.scrollbarGutter='';
      d.documentElement.style.overscrollBehavior='';
      W.clearTimeout(restT);
      var pg=d.querySelector('#print-root>.print-page[data-jv-s="'+sl+'"]');
      if(pg&&pg.scrollIntoView) pg.scrollIntoView();
    }
    /* the slide in view, when the show starts: the last to begin in the
       first third of the window, but none past a slide still half in view,
       as a tall window shows several */
    function here(){
      var pages=d.querySelectorAll('#print-root>.print-page'),sl=null,mid=-1;
      [].forEach.call(pages,function(p){
        var r=p.getBoundingClientRect();
        if(mid>=0||r.top>W.innerHeight/3) return;
        mid=r.top+r.height/2;
        sl=p.getAttribute('data-jv-s');});
      if(sl==null) return 0;
      for(var j=0;j!==frames.length;j++)
        if(frames[j].getAttribute('data-jv-s')===sl) return j;
      return 0;
    }
    btn.addEventListener('click',function(){start(here());});
    d.addEventListener('keydown',function(e){
      finger=false;
      if(e.altKey||e.ctrlKey||e.metaKey) return;
      var k=e.key;
      if(!ov){
        if(k==='F5'){e.preventDefault();start(e.shiftKey?here():0);}
        return;
      }
      var next={ArrowRight:1,ArrowDown:1,' ':1,PageDown:1,Enter:1,n:1,N:1};
      var prev={ArrowLeft:1,ArrowUp:1,PageUp:1,Backspace:1,p:1,P:1};
      /* a slide's number, then Enter */
      if(/^[0-9]$/.test(k)){
        digits=(digits+k).slice(-4);
        W.clearTimeout(digitsT);
        digitsT=W.setTimeout(function(){digits='';},2500);
        return;
      }
      var want=k==='Enter'?digits:'';
      digits='';
      if(want){
        var to=slides.filter(function(sl){return numbers[sl]===+want;})[0];
        if(to!=null) show(frameAt(to,0));
      }
      else if(k==='b'||k==='B'||k==='.') covers('black');
      else if(k==='w'||k==='W'||k===',') covers('white');
      else if(next[k]) step(1);
      else if(prev[k]) step(-1);
      else if(k==='s'||k==='S'){
        still=!still;
        if(still) timeHold();
        else{hands=false;W.clearTimeout(handsT);timeRun();}
      }
      else if(k==='Home') show(0);
      else if(k==='End') show(frameAt(slides[slides.length-1],0));
      else if(k==='Escape'){if(cover&&!covered('end')) covers(''); else stop();}
      else if(k==='f'||k==='F') full(!d.fullscreenElement);
      else return;
      e.preventDefault();e.stopImmediatePropagation();
    },true);
    W.addEventListener('resize',refit);
    filmsInPage();
    /* the browser's own Escape ends full screen first: the show stays,
       as a presentation program's does, and Escape again ends it */
    if(/^#present$/.test(W.location.hash)) start(0);
  }
  /* (the padding is Present's row, over the first page) */
  var HTML_PLAYER_CSS='#jv-frames{display:none!important;}'
    /* what is on a page takes no presses, but its links and clips do */
    +'.print-page a[href]{pointer-events:auto;cursor:pointer;}'
    +'.print-page .an-video{pointer-events:auto;}'
    +'@media screen{body{padding-top:44px!important;}}'
    +'#jv-present{position:fixed;top:14px;right:16px;z-index:20;'
    +'display:inline-flex;align-items:center;gap:7px;padding:8px 16px;'
    +'font:600 14px system-ui,sans-serif;color:#1a1206;background:#e8a33d;'
    +'border:0;border-radius:8px;cursor:pointer;'
    +'box-shadow:0 4px 18px #0008;}'
    +'#jv-present:hover{background:#f0b65a;}'
    /* Play with narration, beside Present (its right edge is set by the
       player from Present's width) */
    +'#jv-narrate{position:fixed;top:14px;right:120px;z-index:20;'
    +'display:inline-flex;align-items:center;gap:7px;padding:8px 16px;'
    +'font:600 14px system-ui,sans-serif;color:#dbe7ef;background:#2b3640;'
    +'border:1px solid #e8a33d;border-radius:8px;cursor:pointer;'
    +'box-shadow:0 4px 18px #0008;}'
    +'#jv-narrate:hover{background:#34424e;}'
    +'@media print{#jv-narrate{display:none!important;}}'
    +'#jv-show{position:fixed;inset:0;z-index:30;background:#000;'
    +'overflow:hidden;cursor:default;touch-action:pinch-zoom;}'
    +'#jv-show.jv-rest,#jv-show.jv-rest *{cursor:none!important;}'
    +'#jv-show .jv-cover{position:absolute;inset:0;display:flex;'
    +'align-items:center;justify-content:center;background:#000;'
    +'color:#ffffffb0;font:16px system-ui,sans-serif;}'
    +'#jv-show .jv-cover.white{background:#fff;}'
    +'#jv-show .jv-box{position:absolute;left:0;top:0;width:100%;'
    +'height:100%;overflow:hidden;}'
    +'#jv-show .jv-sheet{position:absolute;inset:0;}'
    /* a click is not a slide arriving: the page's own little fade-in */
    +'#jv-show .slide{animation:none!important;}'
    +'#jv-show .jv-sheet>.print-page{position:absolute;left:50%;top:50%;'
    +'margin:0!important;box-shadow:none!important;'
    +'transform-origin:center center;}'
    +'#jv-show .jv-num{position:absolute;right:14px;bottom:10px;'
    +'font:12px system-ui,sans-serif;color:#ffffff88;'
    +'text-shadow:0 1px 3px #000;pointer-events:none;}'
    /* Back and End show, in Present's corner. Out of sight they are still
       a screen reader's to press. */
    +'#jv-show .jv-bar{position:absolute;top:14px;right:16px;display:flex;'
    +'gap:8px;opacity:0;pointer-events:none;transition:opacity .2s;}'
    +'#jv-show .jv-bar.on{opacity:1;pointer-events:auto;}'
    +'#jv-show .jv-bar button{display:inline-flex;align-items:center;gap:7px;'
    +'min-height:44px;padding:8px 14px;font:600 14px system-ui,sans-serif;'
    +'color:#dbe7ef;background:#2b3640;border:1px solid #4a5a68;'
    +'border-radius:8px;cursor:pointer;box-shadow:0 4px 18px #0008;}'
    +'#jv-show .jv-bar button[hidden]{visibility:hidden;}'
    /* a phone on its side has more room beside the slide than over it */
    +'@media (max-height:480px){#jv-show .jv-bar{'
    +'flex-direction:column-reverse;}}'
    +'@media print{#jv-present,#jv-show{display:none!important;}}';
  /* Runs in the exported file, like htmlPlayer: the pages no wider than
     the window. The browser's own zoom changes the window's width too, and
     is left to enlarge a page rather than undone. */
  function htmlPageFit(W){
    var r=W.document.getElementById('print-root'),dpr=W.devicePixelRatio;
    if(!r) return;
    function fit(){
      if(W.devicePixelRatio!==dpr){dpr=W.devicePixelRatio;return;}
      r.style.zoom='';
      var w=0,v=W.document.documentElement.clientWidth-24;
      [].forEach.call(r.querySelectorAll('.print-page'),function(p){
        w=Math.max(w,p.offsetWidth);});
      if(w>v&&v>0) r.style.zoom=(v/w).toFixed(4);
    }
    fit();
    W.addEventListener('resize',fit);
  }
  /* Runs in the exported file, like htmlPlayer. Each page of a logbook
     holds its section's whole text, moved up and clipped to the page's own
     lines. The other lines are hidden, which keeps their room, so Select
     all, Find and a screen reader have each word once. Measured in the file
     as it is read, so a reader without its typeface loses no line. */
  function htmlOwnWords(W){
    var d=W.document,undo=[],late=0;
    function hide(el){
      var was=el.style.visibility;
      el.style.visibility='hidden';
      undo.push(function(){el.style.visibility=was;});
    }
    function part(t,a,b){
      var r=d.createRange(),s=d.createElement('span');
      r.setStart(t,a);r.setEnd(t,b);r.surroundContents(s);
      s.style.visibility='hidden';
      undo.push(function(){
        var p=s.parentNode;
        while(s.firstChild) p.insertBefore(s.firstChild,s);
        p.removeChild(s);p.normalize();
      });
    }
    /* the first character of `t` on a line whose middle is past `y` */
    function past(t,y){
      var r=d.createRange(),n=t.length,lo=0,hi=n;
      function is(k){
        for(;k!==n;k++){
          r.setStart(t,k);r.setEnd(t,k+1);
          var q=r.getClientRects(),e=q[q.length-1];
          if(e&&e.height) return (e.top+e.bottom)/2>=y;
        }
        return true;
      }
      while(lo!==hi){var m=(lo+hi)>>1;if(is(m)) hi=m; else lo=m+1;}
      return lo;
    }
    function lines(t,R){
      var s=t.data,n=t.length,a=past(t,R.top),b=past(t,R.bottom),
        in1=/[^\s\u2e80-\uffff]/;
      /* a word broken between two pages is on both, or it would no longer
         break where it does */
      function mid(k){return k&&k!==n&&in1.test(s[k-1])&&in1.test(s[k]);}
      if(b!==n){while(mid(b)) b++;if(b!==n) part(t,b,n);}
      while(mid(a)) a--;
      if(a) part(t,0,a);
    }
    function walk(el,R){
      [].slice.call(el.childNodes).forEach(function(c){
        if(c.nodeType===3){lines(c,R);return;}
        if(c.nodeType!==1) return;
        var r=c.getBoundingClientRect(),m=(r.top+r.bottom)/2;
        if(!r.height) return;
        if(R.top>=r.bottom||r.top>=R.bottom) hide(c);
        else if(r.top>=R.top&&R.bottom>=r.bottom) return;
        /* an equation or a picture is whole, on the page its middle is on */
        else if(/^(svg|img|mjx-)/i.test(c.tagName)){
          if(R.top>=m||m>=R.bottom) hide(c);
        } else walk(c,R);
      });
    }
    function own(){
      undo.reverse().forEach(function(f){f();});undo=[];
      [].forEach.call(d.querySelectorAll('#print-root .lb-body .lb-tx'),
        function(tx){
          var R=tx.closest('.lb-body').getBoundingClientRect();
          if(R.height) walk(tx,R);
        });
    }
    d.fonts.ready.then(own);
    W.addEventListener('resize',function(){
      W.clearTimeout(late);late=W.setTimeout(own,200);});
  }
  /* Runs in the exported file, like htmlPlayer: Right, Space and Page Down
     go to the next page down the file, Left and Page Up back. (Present has
     keys of its own, and stops these while it is on.) */
  function htmlPageKeys(W){
    var d=W.document,to=-1,when=0;
    d.addEventListener('keydown',function(e){
      var k=e.key,by={ArrowRight:1,PageDown:1,' ':1,ArrowLeft:-1,PageUp:-1}[k];
      if(!by||e.altKey||e.ctrlKey||e.metaKey) return;
      if(k===' '&&e.shiftKey) by=-1;
      /* Space on a button and the arrows on a clip are theirs */
      if(e.target&&e.target.closest&&e.target.closest(
        'input,select,textarea,audio,video'
          +(k===' '?',a,button,summary':''))) return;
      /* (the show's frames, in #jv-frames, are pages too, never drawn) */
      var p=d.querySelectorAll('#print-root>.print-page'),n=p.length;
      if(!n) return;
      /* the page in view by where it is drawn: offsetTop counts from a
         positioned parent and ignores a scale, so it can stop moving */
      var i=0,H=W.innerHeight,now=W.performance.now();
      for(var j=0;j!==n;j++) if(p[j].getBoundingClientRect().top<=24) i=j;
      /* keys pressed quickly go on from the page the window is still on its
         way to; at the foot of the file the last pages cannot reach the top */
      if(to>=0&&now-when<900) i=to;
      else {
        if(W.pageYOffset+H>=d.documentElement.scrollHeight-2)
          i=to>i?to:n-1;
        /* a page much taller than the window is scrolled through first */
        var r=p[i].getBoundingClientRect();
        if(!/^Arrow/.test(k)&&(by>0?r.bottom-H:-r.top)>H/4) return;
      }
      e.preventDefault();
      if(!p[i+by]) return;
      to=i+by;when=now;
      p[to].scrollIntoView();
    });
  }
  function exportDeckHtml(){
    if(!(pres.slides||[]).length){toast('No slides to export yet');return;}
    if(typeof liveNoCopy==='function'&&liveNoCopy()) return;
    if(!outputSlides().length){spNone();return;}
    flushTextEdits();
    mediaAll(pres).then(asNow(function(){
    var root=onPaper(function(){
      return buildPrintRoot({frames:1});});
    var drawn=flmOut;      /* (the next pages to be built have their own) */
    afterTypeset(root,asNow(function(){
      stpMarkLate(root);
      pageCssText(document.head).then(inlineFontUrls).then(asNow(function(fo){
      /* and each slide's recording, for Play with narration */
      return htmlNarrTable().then(asNow(function(narr){
      var css=fo.css;
      var pics=htmlPicTable(root);
      var xfk=transCross(pres.xfer&&pres.xfer.tr);
      /* A board has no clicks to step through: its page is moved about and
         zoomed (htmlBoard, 57i), and its Present is that, full screen. */
      var board=typeof isStarboard==='function'&&isStarboard()
        &&typeof htmlBoard==='function';
      if(board) $$('[data-jv-f]',root).forEach(function(f){
        f.removeAttribute('data-jv-f');});
      var films=!!root.querySelector('[data-jv-d]');
      /* the app's own functions, for a page that has something for them */
      function carry(sel,fns){
        var on=!!root.querySelector(sel);
        return fns.map(function(f){return on?String(f):'null';});
      }
      var boardJs=board?'<scr'+'ipt>('+String(htmlBoard)+')(window,'
        +JSON.stringify(sbStart())+');</scr'+'ipt>':'';
      /* a board's keys move it about (htmlBoard) */
      var nav=(board?'':'<scr'+'ipt>('+String(htmlPageKeys)
        +')(window);</scr'+'ipt>')
        /* an HTML box whose scripts run takes the keys only once clicked,
           here as in the show: the same function, as text */
        +'<scr'+'ipt>('+String(hbKeyGuard)+')(window,{wake:1});</scr'+'ipt>'
        +(root.querySelector('[data-jv-v]')?'<scr'+'ipt>('+String(htmlClips)
          +')(window);('+String(clipKeys)+')(window);</scr'+'ipt>':'');
      /* a board fits itself (htmlBoard) */
      var fitJs=board?'':'<scr'+'ipt>('+String(htmlPageFit)
        +')(window);</scr'+'ipt>'
        +(root.querySelector('.lb-tx')?'<scr'+'ipt>('+String(htmlOwnWords)
          +')(window);</scr'+'ipt>':'');
      /* lang, because a screen reader has to pick a voice and this
         file is the artefact a colleague actually receives */
      var doc='<!doctype html><html lang="en"><head><meta charset="utf-8">'
        +'<meta name="viewport" content="width=device-width">'
        +'<title>'+esc(pres.name||'presentation')+'</title>'
        +'<style>'+css+'</style>'
        /* the padding is the app's, for its bar and its outline; so is the
           room a page scrolled to would leave above itself */
        +'<style>html{scroll-padding:0!important;}'
        +'body{margin:0;padding:0!important;'
        +'background:#20262c!important;}'
        +'#print-root{position:static!important;left:auto!important;'
        +'width:auto!important;}'
        /* No max-width: the pages are fixed-px boxes and clamping the
           width alone would break their aspect. A page wider than the
           window is zoomed down to it (pageFit). */
        +'.print-page{margin:18px auto!important;box-shadow:0 8px 40px #0008;}'
        +'@media print{#print-root{zoom:1!important;}'
        +'body{background:none!important;}'
        +'.print-page{margin:0!important;box-shadow:none;}}'
        +HTML_PLAYER_CSS+(board?HTML_BOARD_CSS:'')
        +'</style></head><body>'
        +nav+root.outerHTML
        /* the pictures back in, and the player */
        +'<scr'+'ipt>('+String(htmlPlayer)+')(window,'
        +[JSON.stringify(pics).replace(/</g,'\\u003c'),JSON.stringify(narr),
          pres.auto&&pres.auto.on?1:0,String(transDraw),
          JSON.stringify(xfk?xfk+' '+transDefMs(xfk):''),String(mopMove)]
          .concat(carry('[data-jv-c]',[chartMorph,chartTween]),
            carry('[data-jv-m]',[itemMorph,itemTween]),
            films?JSON.stringify(drawn).replace(/</g,'\\u003c'):'null',
            carry('[data-jv-d]',[filmKit,filmShow,filmFrame]),
            String(fxFinish),carry('[data-fx]',[fxKit]),
            carry('.an-fc,.an-spotlit,[data-fc],[data-fz]',
              [focusGo,focusWas]),carry('[data-jv-v]',[clipWinds]),
            carry('[data-jv-h]',[mkGo])).join(',')
        +');</scr'+'ipt>'+boardJs+fitJs
        /* The deck rides inside. Without it a standalone page is pictures
           of slides and cannot be opened for editing again. It is the same
           data block a .junoview.html carries, so Open a file takes it too,
           written as a file's is (each picture once, compact, under the id
           of its form), since the same reader, parseDeckText, reads it
           back. */
        +deckBlock(deckFileText(fszOpts({noComments:1,safe:1})))
        +'</body></html>';
      var blob=new Blob([doc],{type:'text/html'});
      var a=document.createElement('a');
      a.href=URL.createObjectURL(blob);
      a.download=spBase()+'.html';
      document.body.appendChild(a);a.click();a.remove();
      setTimeout(function(){URL.revokeObjectURL(a.href);},4000);
      if(root.parentNode) root.remove();   /* by reference, never by id */
      toast('HTML saved'+(fo.missed
          ?'. Its equations need the internet the first time':'')
        +mediaLostSay(pres),7000);
      }));}));
    }));
    }));
  }
  menuAction('#mi-html',function(){exportDeckHtml();});
  /* ---- PowerPoint (.pptx) export: native shapes, not pictures of slides.
     Text becomes a real PowerPoint text box you can retype, figures and
     images become pictures, boxes and arrows become shapes — so a poster
     lands in PowerPoint editable rather than as one flat image.

     What cannot come across: a placed notebook cell showing code, a table
     or an xarray repr is arbitrary HTML with no PowerPoint equivalent, and
     rasterising it in the browser would need a library we deliberately do
     not ship. Those frames are counted and reported rather than silently
     dropped — the toast says how many, and PDF export carries them
     perfectly. Crops are dropped for the same reason (a CSS clip-path is
     not a PowerPoint crop), so a cropped item is reported too. ---- */
  /* textContent welds block elements together ("...reanalysiswould
     contain"), so read innerText instead. It depends on layout, so the
     node must really be rendered: display:none returns textContent and
     visibility:hidden returns "". Hence a real mount, parked off-screen. */
  function blockText(node,oms){
    if(!node) return '';
    var host=document.createElement('div');
    host.style.cssText='position:absolute;left:-99999px;top:0;width:800px;';
    host.appendChild(node);
    document.body.appendChild(host);
    /* MathJax lays every glyph out as its own box, so innerText would put
       each character of an equation on its own line. Collapse each formula
       to one inline string instead. The characters come from the assistive
       MathML, not the visible output: MathJax v3's CHTML draws glyphs
       through CSS ::before rules, so the container's own textContent is
       empty. */
    $$('mjx-container',host).forEach(function(n){
      if(!n.parentNode) return;
      var mml=n.querySelector('mjx-assistive-mml');
      var t=String((mml&&mml.textContent)||n.textContent||'')
        .replace(/\s+/g,' ').trim();
      /* its place is kept, for a writer that has maths of its own */
      var mq=oms&&mml?mml.querySelector('math'):null;
      var ox=mq?omFromMml(new XMLSerializer().serializeToString(mq)):null;
      if(ox){
        var od=n.getAttribute('display')==='true';
        oms.push({om:ox,d:od?1:0,t:t});
        t=''+(oms.length-1)+'';
        if(od) t='\n'+t+'\n';
      }
      n.parentNode.replaceChild(
        document.createTextNode(t?' '+t+' ':' '),n);
    });
    var out='';
    try{out=String(host.innerText||host.textContent||'');}
    catch(e){out=String(host.textContent||'');}
    host.remove();
    return out.replace(/\n{3,}/g,'\n\n').trim();
  }
  /* ---- An equation, flattened to characters ----
     A text box built by the Maths button must not reach the .pptx as the
     literal "$$ E = mc^2 $$", so equations are flattened to characters.
     They are flattened from the source, not from the rendered MathJax that
     blockText lifts for cells. Only the slide on screen has typeset
     output, and this export is synchronous, so reading the DOM would give
     real characters on one slide and raw LaTeX on the next.

     The vocabulary is the equation palette's own: what the app offers to
     write is what it undertakes to read back. Anything else keeps its
     command word, spelled without the backslash. */
  var TEX_CHAR={
    alpha:'α',beta:'β',gamma:'γ',delta:'δ',
    epsilon:'ε',varepsilon:'ε',zeta:'ζ',eta:'η',
    theta:'θ',vartheta:'ϑ',iota:'ι',kappa:'κ',
    lambda:'λ',mu:'μ',nu:'ν',xi:'ξ',pi:'π',
    rho:'ρ',sigma:'σ',tau:'τ',upsilon:'υ',
    phi:'φ',varphi:'φ',chi:'χ',psi:'ψ',
    omega:'ω',
    Gamma:'Γ',Delta:'Δ',Theta:'Θ',Lambda:'Λ',
    Xi:'Ξ',Pi:'Π',Sigma:'Σ',Phi:'Φ',Psi:'Ψ',
    Omega:'Ω',
    times:'×',div:'÷',pm:'±',mp:'∓',cdot:'·',
    ast:'∗',circ:'∘',leq:'≤',le:'≤',geq:'≥',
    ge:'≥',neq:'≠',ne:'≠',approx:'≈',
    equiv:'≡',sim:'∼',propto:'∝',ll:'≪',
    gg:'≫','in':'∈',notin:'∉',subset:'⊂',
    cup:'∪',cap:'∩',forall:'∀',exists:'∃',
    nabla:'∇',partial:'∂',infty:'∞',
    sum:'∑',prod:'∏',int:'∫',iint:'∬',
    oint:'∮',lim:'lim',
    to:'→',gets:'←',rightarrow:'→',leftarrow:'←',
    mapsto:'↦',Rightarrow:'⇒',Leftarrow:'⇐',
    Leftrightarrow:'⇔',uparrow:'↑',downarrow:'↓'
  };
  var TEX_SUP={'0':'⁰','1':'¹','2':'²','3':'³',
    '4':'⁴','5':'⁵','6':'⁶','7':'⁷','8':'⁸',
    '9':'⁹','+':'⁺','-':'⁻','=':'⁼','(':'⁽',
    ')':'⁾',n:'ⁿ',i:'ⁱ'};
  var TEX_SUB={'0':'₀','1':'₁','2':'₂','3':'₃',
    '4':'₄','5':'₅','6':'₆','7':'₇','8':'₈',
    '9':'₉','+':'₊','-':'₋','=':'₌','(':'₍',
    ')':'₎',a:'ₐ',e:'ₑ',i:'ᵢ',j:'ⱼ',
    k:'ₖ',l:'ₗ',m:'ₘ',n:'ₙ',o:'ₒ',
    p:'ₚ',r:'ᵣ',s:'ₛ',t:'ₜ',u:'ᵤ',
    v:'ᵥ',x:'ₓ'};
  /* {a}{b} after a command, or the single token that stands in for a
     brace group ("x^2"). Returns [body, rest] or null. */
  function texGroup(src){
    if(src.charAt(0)!=='{'){
      if(!src) return null;
      return [src.charAt(0),src.slice(1)];
    }
    var d=0;
    for(var i=0;i<src.length;i++){
      var c=src.charAt(i);
      if(c==='{') d++;
      else if(c==='}'&&!--d) return [src.slice(1,i),src.slice(i+1)];
    }
    return null;
  }
  /* PURE. A fraction on one line, with the brackets it needs to be read
     right: b/(2a), (a + b)/c. A number, a letter or dx under the line needs
     none. */
  function texOver(num,den){
    num=num.trim();den=den.trim();
    return (/[\s+\-−±=<>\/,]/.test(num)?'('+num+')':num)+'/'
      +(/^([\d.]+|[d∂]?[^\s\d+\-−±=<>\/(][²³¹⁰-⁹₀-₉']*)!?$/.test(den)
        ?den:'('+den+')');
  }
  function texScript(body,table){
    var out='';
    for(var i=0;i<body.length;i++){
      var ch=table[body.charAt(i)];
      if(ch===undefined) return null;
      out+=ch;
    }
    return out;
  }
  function texPlain(src){
    var out='',rest=String(src||''),g;
    while(rest){
      var m=/^\\([A-Za-z]+)/.exec(rest);
      if(m){
        rest=rest.slice(m[0].length);
        var name=m[1];
        /* the wrappers whose whole job is how a thing is set, not what
           it says: their contents are the text and they go away */
        if(/^(text|mathrm|mathbf|mathbb|mathcal|mathit|operatorname|bar|overline|hat|vec|dot|ddot|tilde|underline|boxed|cancel|left|right|displaystyle)$/
            .test(name)){
          if(name==='left'||name==='right'||name==='displaystyle') continue;
          g=texGroup(rest);
          if(g){out+=texPlain(g[0]);rest=g[1];}
          continue;
        }
        /* a colour, a label, and what is only there to take room */
        if(/^(nonumber|notag)$/.test(name)) continue;
        if(/^(textcolor|color|label|phantom|hphantom|vphantom|end)$/.test(name)){
          g=texGroup(rest);
          if(g) rest=g[1];
          continue;
        }
        /* a brace with its name: the name goes after it, in brackets */
        if(name==='underbrace'||name==='overbrace'){
          g=texGroup(rest);
          if(!g) continue;
          out+=texPlain(g[0]).trim();rest=g[1];
          var tag=/^\s*[_^]\s*/.exec(rest);
          g=tag&&texGroup(rest.slice(tag[0].length));
          if(g){out+=' ('+texPlain(g[0]).trim()+') ';rest=g[1];}
          continue;
        }
        /* a matrix, row by row; anything else set in lines, as its lines */
        if(name==='begin'){
          g=texGroup(rest);
          if(!g) continue;
          var env=g[0],stop=g[1].indexOf('\\end{'+env+'}');
          rest=g[1];
          if(stop<0) continue;
          var br={matrix:['',''],pmatrix:['(',')'],bmatrix:['[',']'],
            Bmatrix:['{','}'],vmatrix:['|','|'],Vmatrix:['‖','‖']}[
              env.replace('*','')],lines=rest.slice(0,stop);
          out+=br?br[0]+lines.split('\\\\').filter(function(l){
              return l.trim();}).map(function(l){
              return l.split('&').map(function(c){
                return texPlain(c).trim();}).join(', ');}).join('; ')+br[1]
            :texPlain(lines);
          rest=rest.slice(stop+env.length+6);
          continue;
        }
        if(name==='frac'||name==='binom'){
          g=texGroup(rest);
          if(!g){out+=name;continue;}
          var num=texPlain(g[0]),g2=texGroup(g[1]);
          if(!g2){out+=num;rest=g[1];continue;}
          out+=(name==='frac')?texOver(num,texPlain(g2[0]))
                              :('C('+num+', '+texPlain(g2[0])+')');
          rest=g2[1];
          /* what it is multiplied by is not under the line */
          if(name==='frac'&&/^[A-Za-z0-9\\({]/.test(rest)) out+=' ';
          continue;
        }
        if(name==='sqrt'){
          var root='';
          var rm=/^\[([^\]]*)\]/.exec(rest);
          if(rm){root=texPlain(rm[1]);rest=rest.slice(rm[0].length);}
          g=texGroup(rest);
          out+=root+'√('+(g?texPlain(g[0]):'')+')';
          if(g) rest=g[1];
          continue;
        }
        out+=(TEX_CHAR[name]!==undefined?TEX_CHAR[name]:name);
        /* The space after a command word, which LaTeX reads as the
           delimiter that ends the name rather than as a space. It is eaten
           only when it was doing that job, that is, when a letter or digit
           follows ("\partial u" -> "∂u"). Eating it unconditionally would
           weld the symbol to the next token ("\alpha + \beta" -> "α+ β"). */
        if(/^ [A-Za-z0-9]/.test(rest)) rest=rest.slice(1);
        continue;
      }
      var c0=rest.charAt(0);
      if(c0==='\\'){
        /* \, \; \: \! and \\ : spacing and a line break */
        var c1=rest.charAt(1);
        out+=(c1==='!'||c1===undefined)?'':(c1==='\\'?' ':' ');
        rest=rest.slice(2);
        continue;
      }
      if(c0==='^'||c0==='_'){
        g=texGroup(rest.slice(1));
        if(!g){rest=rest.slice(1);continue;}
        var inner=texPlain(g[0]);
        var lifted=texScript(inner,c0==='^'?TEX_SUP:TEX_SUB);
        out+=(lifted!==null)?lifted:(c0+'('+inner+')');
        rest=g[1];
        continue;
      }
      if(c0==='{'||c0==='}'||c0==='&'){rest=rest.slice(1);continue;}
      out+=c0;rest=rest.slice(1);
    }
    return out;
  }
  /* Which dollars are maths. "$5 and $10" is prose and must leave the
     export as typed. The formulas are found by the screen's own rule
     (15-annotations.js texFind). A box the Maths button built is one whole
     formula, which is what `sure` says. */
  function mathsPlain(src,sure){
    var s=String(src||''),out='',at=0,fs=texFind(s,sure);
    fs.forEach(function(f){
      out+=s.slice(at,f.at)+texPlain(f.tex).replace(/\s+/g,' ').trim();
      at=f.end;
    });
    return {text:out+s.slice(at),hit:fs.length>0};
  }
  /* An unset colour means "whatever the page CSS says", which is dark ink on
     a light poster and white on a dark one. PowerPoint has no such cascade,
     so the default is resolved here — baking a plain '#ffffff' would put
     white text on a white poster, the exact bug the live view already had. */
  var PPTX_DIMS={text:[34,8],image:[30,24],rect:[20,14],draw:[10,10],
    table:[40,20],flip:[40,32],cell:[30,24],video:[40,22]};
  function pptxBox(a,centred){
    var d=centred?[80,8]:(PPTX_DIMS[a.k]||[0,0]);
    var w=a.w||d[0],h=a.h||d[1],p=anchorPos(a,w,h);
    return {x:p.x,y:p.y,w:w,h:h};
  }
  /* The box as paragraphs and runs. A Markdown box renders through
     notesHtml and a rich box through sanitizeRich, the same HTML the slide
     shows, and that HTML is walked into the writer's run model: block
     elements are paragraphs (an <li> a bullet at its nesting level, an
     <hN> a heading), and inline marks are per-run bold, italic, underline,
     strike and colour. Links keep their words. */
  /* one inline element's marks on top of its parent's: bold, italic,
     underline, strike, raised or lowered, colour, a highlighter mark and
     a link */
  function pptxColOf(n){
    var c=n.style&&n.style.color; if(!c) return '';
    var m=/^#([0-9a-f]{6})$/i.exec(c); if(m) return c;
    var r=rgbOf(c); return r?('#'+[r[0],r[1],r[2]].map(function(v){
      return ('0'+Math.round(v).toString(16)).slice(-2);}).join('')):'';
  }
  function pptxStyleOf(n,st){
    var tag=n.tagName.toLowerCase(),s2={};
    for(var k in st) s2[k]=st[k];
    if(tag==='b'||tag==='strong') s2.b=1;
    if(tag==='i'||tag==='em') s2.i=1;
    if(tag==='u') s2.u=1;
    if(tag==='s'||tag==='strike'||tag==='del') s2.s=1;
    if(tag==='sup'){s2.sup=1;s2.sub=0;}
    if(tag==='sub'){s2.sub=1;s2.sup=0;}
    /* words with a size of their own, in em of the box's */
    if(tag==='span'&&n.style&&/em$/.test(n.style.fontSize||'')){
      var fem=parseFloat(n.style.fontSize);
      if(fem>0) s2.em=(st.em||1)*fem;
    }
    var col=pptxColOf(n); if(col) s2.color=col;
    /* words wearing a word style get its look written out, since a .pptx
       run has no style to point at */
    var csId=n.getAttribute&&n.getAttribute('data-cs');
    var csD=(tag==='span'&&csId)?tstyleDef(csId):null;
    if(csD){
      ['b','i','u'].forEach(function(k){
        if(csD[k]!==undefined) s2[k]=csD[k]?1:0;});
      if(csD.color){
        var cr=rgbOf(tokVal(csD.color));
        if(cr) s2.color='#'+[cr[0],cr[1],cr[2]].map(function(v){
          return ('0'+Math.round(v).toString(16)).slice(-2);}).join('');
      }
      if(csD.font) s2.font=fontPpt(csD.font);
      if(csD.size>0) s2.em=(st.em||1)*csD.size;
      if(csD.bg){
        var br=rgbOf(tokVal(csD.bg));
        if(br) s2.hl='#'+[br[0],br[1],br[2]].map(function(v){
          return ('0'+Math.round(v).toString(16)).slice(-2);}).join('');
      }
    }
    /* words a handout leaves blank */
    if(tag==='span'&&n.getAttribute&&n.getAttribute('data-hh')==='1') s2.hh=1;
    /* words with effects of their own, over what they are in */
    var tfx=n.getAttribute&&n.getAttribute('data-tfx');
    if(tag==='span'&&tfx){
      s2.tfx={};
      [st.tfx||{},tfxParse(tfx)].forEach(function(o){
        Object.keys(o).forEach(function(k){s2.tfx[k]=o[k];});});
    }
    /* words in a face of their own */
    var dfn=n.getAttribute&&n.getAttribute('data-font');
    if(tag==='span'&&dfn) s2.font=fontPpt(dfn);
    /* a highlighter mark (only a marked run is one) */
    if(n.getAttribute&&n.getAttribute('data-hl')==='1'&&n.style
       &&n.style.backgroundColor){
      var hr=rgbOf(n.style.backgroundColor);
      if(hr) s2.hl='#'+[hr[0],hr[1],hr[2]].map(function(v){
        return ('0'+Math.round(v).toString(16)).slice(-2);}).join('');
    }
    /* linked words: a web address, or a slide by its index turned into an
       output slide number with the objects' links */
    if(tag==='a'){
      var ws=n.getAttribute('data-sid'),wh=mdHref(n.getAttribute('href')||'');
      /* a Markdown box's [words](#7) says its slide by number */
      var wn=n.getAttribute('data-slide');
      var wat=(wn&&/^\d+$/.test(wn))?slideAtNumber(+wn):-1;
      if(ws){var wi=linkSlideIdx(ws); if(wi>=0) s2.link={to:'slide',si:wi};}
      else if(wat>=0) s2.link={to:'slide',si:wat};
      else if(wh&&wh.charAt(0)!=='#') s2.link={to:'url',href:wh};
    }
    return s2;
  }
  function pptxRun(t,st){
    return {t:t,b:!!st.b,i:!!st.i,u:!!st.u,strike:!!st.s,
      color:st.color||'',sup:!!st.sup,sub:!!st.sub,hl:st.hl||'',
      em:st.em||1,link:st.link||null,font:st.font||'',
      fx:st.tfx?pptxFx(st.tfx):null,hh:st.hh?1:0};
  }
  /* text effects as the writer draws them: sizes as fractions of the
     page's height, colours as they are now, 0 for "not here" */
  function pptxFx(f){
    var o={};
    if(f.chs!==undefined) o.chs=f.chs;
    if(f.tol!==undefined) o.ln=f.tol
      ?{w:f.tol.w/SW_REF_H,color:tokVal(f.tol.c)}:0;
    if(f.tsh!==undefined){
      var r=f.tsh?f.tsh.ang*Math.PI/180:0;
      o.sh=(f.tsh&&f.tsh.a>0)?{dx:f.tsh.d*Math.cos(r)/SW_REF_H,
        dy:f.tsh.d*Math.sin(r)/SW_REF_H,blur:f.tsh.b/SW_REF_H,alpha:f.tsh.a,
        color:tokVal(f.tsh.c||'#000000')}:0;
    }
    if(f.tgl!==undefined) o.gl=(f.tgl&&f.tgl.a>0)
      ?{rad:f.tgl.b/SW_REF_H,alpha:f.tgl.a,color:tokVal(f.tgl.c)}:0;
    return o;
  }
  /* A box's paragraphs as the slide draws them (THE paragraph,
     20-notes-and-tables.js): one <a:p> each, at its own level with its own
     marker (the kind drawn at that level, its number's start, colour and
     size). Its words sit at the slide's indent (marL in em of the box's
     type) and the gap above it is the slide's (spcBef). A line break inside
     a paragraph is <a:br/> (Shift+Enter), not a paragraph of its own at
     the margin. */
  function pptxRunsOf(h){
    var t=document.createElement('template');t.innerHTML=String(h||'');
    var runs=[];
    (function walk(n,st){
      [].forEach.call(n.childNodes,function(c){
        if(c.nodeType===3){
          String(c.nodeValue).split('\n').forEach(function(seg,j){
            if(j) runs.push({t:'',br:1});
            if(seg) runs.push(pptxRun(seg,st));
          });
          return;
        }
        if(c.nodeType!==1) return;
        if(c.tagName==='BR'){runs.push({t:'',br:1});return;}
        walk(c,pptxStyleOf(c,st));
      });
    })(t.content,{});
    return runs;
  }
  function pptxParas(ps,pspace){
    var mk=parasMarks(ps),prevList=false;
    return ps.map(function(p,i){
      var m=mk[i],listed=!!p.list;
      var gap=Math.max(i?(+pspace||0):0,(listed||(i&&prevList))?0.18:0);
      prevList=listed;
      return {runs:pptxRunsOf(p.h),bullet:listed&&!m.ord,num:listed&&m.ord,
        lvl:p.lvl||0,head:0,lkind:m.k,lstart:m.ord?m.first:0,
        lcol:p.lc?tokVal(p.lc):'',lsz:p.ls||0,
        marEm:m.pos,hangEm:paraHang(p.lvl||0,p.list),spcEm:gap};
    });
  }
  /* The build step each paragraph of a bullet-by-bullet box arrives on,
     null for one with no words, which takes no click. The show counts the
     words between line breaks as pieces, so a paragraph with a break in it
     arrives with its first. */
  function pptxParaSteps(a,map,paras){
    var at=pieceSteps({map:map},a),k=0;
    var out=(paras||[]).map(function(p){
      var n=0,on=false;
      (p.runs||[]).forEach(function(r){
        if(r.br){on=false;return;}
        if(!on&&(r.om||String(r.t||'').trim())){on=true;n++;}
      });
      if(!n) return null;
      var b=at[Math.min(k,at.length-1)];
      k+=n;
      return b==null?null:b;
    });
    /* a box with no words at all is still one click */
    if(!k&&out.length&&at[0]!=null) out[0]=at[0];
    return out;
  }
  /* The margins a box from a .pptx keeps for each level (a.mar for lists,
     a.tmar for plain paragraphs, a.mind where the marker sits), which the
     slide draws in place of its own steps. In percent of the page height. */
  function pptxMargins(a,paras){
    (paras||[]).forEach(function(p){
      var l=Math.min(PARA_LVL_MAX,p.lvl||0),li=p.bullet||p.num,
        m=(li?a.mar:a.tmar)||{};
      if(!p.marEm||!(+m[l]>=0)) return;
      p.marPct=+m[l];
      if(li&&a.mind&&isFinite(+a.mind[l])) p.indPct=+a.mind[l];
    });
  }
  function pptxParasFromHtml(html,pre){
    var doc;
    try{doc=new DOMParser().parseFromString('<div>'+html+'</div>','text/html');}
    catch(e){return null;}
    var root=doc.body&&doc.body.firstChild; if(!root) return null;
    var paras=[],cur=null;
    function para(kind,lvl,head){
      cur={runs:[],bullet:kind==='ul',num:kind==='ol',lvl:lvl||0,head:head||0};
      paras.push(cur);return cur;
    }
    function walk(n,st,lvl){
      if(n.nodeType===3){
        /* a rich box is pre-wrap: its hard \n is a line of its own, as it
           is on the slide (a Markdown box's \n is only a space) */
        var segs=pre?String(n.nodeValue).split('\n'):[n.nodeValue];
        segs.forEach(function(seg,j){
          if(j) cur=null;
          var t=seg.replace(/\s+/g,' ');
          if(!t.trim()&&!cur) return;
          if(!cur) para('',0,0);
          cur.runs.push(pptxRun(t,st));
        });
        return;
      }
      if(n.nodeType!==1) return;
      var tag=n.tagName.toLowerCase(),s2=pptxStyleOf(n,st);
      if(tag==='br'){cur=null;return;}
      var hd=/^h([1-6])$/.exec(tag);
      if(hd){para('',0,+hd[1]);[].forEach.call(n.childNodes,function(c){walk(c,s2,lvl);});cur=null;return;}
      if(tag==='p'||tag==='div'||tag==='blockquote'||tag==='pre'||tag==='hr'){
        para('',0,0);[].forEach.call(n.childNodes,function(c){walk(c,s2,lvl);});
        cur=null;return;
      }
      if(tag==='ul'||tag==='ol'){
        [].forEach.call(n.childNodes,function(c){
          /* Tab nests the sub-list beside the items, not inside one: it
             is a level down all the same */
          if(c.nodeType===1&&/^(ul|ol)$/i.test(c.tagName)){
            walk(c,s2,lvl+1);return;}
          if(c.nodeType!==1||c.tagName.toLowerCase()!=='li'){walk(c,s2,lvl);return;}
          para(tag,lvl,0);
          [].forEach.call(c.childNodes,function(g){walk(g,s2,lvl+1);});
          cur=null;
        });
        return;
      }
      [].forEach.call(n.childNodes,function(c){walk(c,s2,lvl);});
    }
    [].forEach.call(root.childNodes,function(c){walk(c,{},0);});
    paras=paras.filter(function(p){return p.runs.some(function(r){return r.t.trim();});});
    paras.forEach(function(p){
      if(p.runs.length){p.runs[0].t=p.runs[0].t.replace(/^\s+/,'');
        p.runs[p.runs.length-1].t=p.runs[p.runs.length-1].t.replace(/\s+$/,'');}
    });
    return paras.length?paras:null;
  }
  /* `ink` and `face` are what the slide gives words with none of their
     own: the deck's Body text or Heading text and its face, for this
     slide's page (slideLook) */
  function pptxTextItem(a,centred,ink,box,face){
    var b=box||pptxBox(a,centred);
    return {t:'text',x:b.x,y:b.y,w:b.w,h:b.h,
      rot:a.rot,op:a.op,txop:a.txop,centred:!!centred,name:a.name||'',
      text:a.text,sizePct:a.size,color:tokVal(a.color)||ink,
      b:a.b,i:a.i,u:a.u,strike:a.strike,align:a.align||(centred?'center':''),
      bullets:!!listOf(a),
      bgc:fpOf(a)&&!isShapeText(a)?fpFlat(fpOf(a))
        :(a.bg!==0&&a.bgc)?tokVal(a.bgc):'',
      /* its edge colour, which the canvas draws ('none' is no edge). Fill
         None takes the edge too on the canvas (.an-text.nobg has no
         border), so it does here, gated like bgc */
      /* a border chosen in Box style shows with no fill too, as on the
         canvas, at its weight (a.bw px on a 720 page) */
      bdc:(a.bdc&&a.bdc!=='none')?tokVal(a.bdc):'',
      bwPt:(a.bdc&&a.bdc!=='none'&&a.bw>0)?a.bw*pagePt()/720:0,
      /* which marker, its colour and size, and where numbering starts. The
         box's own apply only to a box with no paragraphs (a title); a text
         box's paragraphs carry their own (pptxParas). */
      lkind:listOf(a)||'',lcol:a.lcol?tokVal(a.lcol):'',lsz:a.lsz||0,
      lstart:a.lstart||0,
      /* the box indent (Paragraph > Box indent) and the gap between
         paragraphs, in em of the words, as the slide draws them */
      indEm:+a.ind||0,
      /* its insets, whether its words wrap, and its tab stops */
      ins:a.k==='text'&&!isShapeText(a)?boxIns(a):null,
      nowrap:a.nowrap,tabPct:+a.tab||0,
      /* line spacing (a multiple) and the space after each paragraph (em),
         as PowerPoint's lnSpc and spcAft */
      lh:+a.lh||0,aftEm:+a.paft||0,
      arc:a.arc,font:fontPpt(a.font||face),
      fx:tfxHas(a)?pptxFx(tfxOf(a)):null,
      /* a box that keeps its height, with its words placed in it */
      va:(a.fh&&(a.va==='m'||a.va==='b'))?a.va:'',
      /* AutoFit: 'shrink' (normAutofit), 'fixed' (noAutofit) or '' for a
         box that grows with its words (spAutoFit) */
      fit:!a.fh?'':(a.fit==='shrink'?'shrink':'fixed'),
      /* its columns and the gap between them (em of its words); a curved
         box has none, as on the canvas */
      ncol:(a.ncol>1&&!a.arc)?Math.min(3,a.ncol):0,
      colGapEm:(a.ncol>1&&!a.arc)
        ?((a.cgap!=null)?+a.cgap:COL_GAP_DEF):0};
  }
  /* one slide's annots -> spec items, plus a tally of what could not go */
  /* `layer` is the rendered annotation layer for this slide, or null. It
     must be a real parameter: reading an undeclared identifier throws a
     ReferenceError, which would abort the export of any deck or poster
     containing a line or arrow before any message was shown. */
  /* the retained original for a display copy, or the display copy when
     there is none — one lookup, so no branch can forget it */
  function pptxSrc(note,src){
    return (note&&note.orig&&note.orig[src])||src;
  }
  /* a title slide's title ('t') or subtitle ('s') as it goes out: a
     reference in it as what it reads, as the slide draws it, never
     `\autoref{fig:ice}` */
  function pptxTitleWords(s,which){
    var v=(which==='t')?s.title:s.sub;
    return String(v||'').trim()?figSubst(String(v),null):v;
  }
  /* `look` is slideLook(s): the page this slide is printed on and the
     deck's colours for it. The ink comes from the slide's tokens, so a
     slide with its own white background does not get white words. */
  function pptxItems(s,note,look,layer){
    var items=[],ink=look.ink;
    var fitHost=null;
    /* which click each annot appears on, the same grouping the badges and
       playback use, exported as real PowerPoint timing */
    var bsteps=slideBuildSteps(s).map;
    /* and the show's stop each click is (a chart revealed series by series
       has stops between the builds), which is what a recorded narration's
       clicks count */
    var bstop=[];
    try{bstop=flipPlan(s).stop||[];}catch(e){bstop=[];}
    /* one page of a flip book holds only the clicks made while it is up */
    var pgc=bookPageClicks(s,note.frame);
    if(s.layout==='title'){
      ['t','s'].forEach(function(which){
        var p=titleProps(s,which),val=pptxTitleWords(s,which);
        if(!String(val||'').trim()) return;
        var it=pptxTextItem(p,true,look.heading,null,
          deckFace(which==='t'?'title':'subtitle'));
        /* a title carries LaTeX as readily as a text box does, so it is
           flattened too */
        var mp=mathsPlain(val,false);
        it.text=mp.text;
        /* and its formulas as Office maths, where possible */
        var mg=mp.hit?omParas(String(val).split('\n').map(function(l){
          return {runs:[pptxRun(l,{})]};}),false,note):null;
        if(mg&&mg.n){it.paras=mg.paras;it.omk=1.04;it.descr=val;}
        else if(mp.hit&&!mg) note.maths++;
        if(hohOf(p)) it.hoh=hohOf(p);
        items.push(it);
      });
    }
    /* (an equation or a shape is as many objects as it has steps, 47f: `st`
       says which, and `at` where the object is on its slide) */
    var clk=note.frame==null||!!pgc;
    stpPptx(s,note,clk).forEach(function(q){
      var a=q[0],st=q[1],at=st?st.i:(s.annots||[]).indexOf(a);
      if(!a) return;
      /* PowerPoint does not go through renderAnnots, so it asks the same
         question here rather than inheriting the answer. A private note
         must never reach a .pptx. */
      if(a.priv) return;
      if(a.hide) return;
      /* a placeholder is a hint about the shape of the slide and is drawn
         in no export. This writer does not go through renderAnnots, so
         without this check "Title" and "Body text" would go out as real
         text. A shape waiting for its words goes as the shape it is. */
      if(a.k==='text'&&a.ph&&!isShapeText(a)) return;
      /* an item tied to a figure other than this page's does not belong
         on this page. note.frame is set by the exploding enumerator; with
         no flip book on the slide it is null and nothing is filtered. */
      if(a.fb){
        var fbk=flipById(s,a.fb);
        var atk=(note.frame!=null)?note.frame:(fbk?(fbk.at||0):0);
        if(!flipShowsFrame(s,a,atk)) return;
      }
      /* A crop is carried unless it is one of the two the writer cannot
         express: a hand-drawn outline (custGeom, not a preset) and a trim
         that leaves nothing. Only what is really lost is counted. */
      if(a.crop&&a.crop.path) note.cropped++;
      /* Every editable box leaves in PAGE coordinates. An anchored
         object's stored x/y are distances from an edge or centre, and
         its export fallback size matters to that conversion. */
      /* a text box that keeps its height (AutoFit's Shrink or Fixed, or
         words in its middle or at its foot) leaves at that height, not at
         a guess */
      var box=(a.k==='arrow')?null:pptxBox((a.k==='text'&&a.fh>0)
        ?Object.assign({},a,{h:a.fh}):a,false);
      var pushedAt=items.length;
      if(a.k==='text'){
        var ti=pptxTextItem(a,false,(a.style&&isHeadingStyle(a.style))
          ?look.heading:ink,box,look.font);
        if(isShapeText(a)) shpPptxWords(ti,a,s,box);
        ti.fp=fpPptx(fpOf(a),fpBox(a,s),note,s);
        ti.bgop=a.bgop;
        /* a box whose fill was never chosen is drawn on a soft ground
           with a hairline round it (.an-text) */
        if(a.bg!==0&&!ti.bgc&&!ti.fp&&!isShapeText(a)){
          ti.bgc=look.box;
          if(a.bgop==null) ti.bgop=0.85;
          if(!a.bdc) ti.bdc=look.edge;
        }
        /* ...and a shrunk box takes the scale the slide drew it at, as
           PowerPoint's own fontScale: PowerPoint only works the shrink
           out again once the words are edited, so without it the words
           would open at full size, running out of the box. Only the
           slide on screen has a live layer; another is drawn off screen
           once, the way the presenter view draws its previews. */
        if(a.fit==='shrink'&&a.fh){
          if(!fitHost){
            var fsi=(pres.slides||[]).indexOf(s);
            fitHost=layer||(fsi>=0&&typeof buildSlideNode==='function'
              ?buildSlideNode(fsi):null)||false;
          }
          var fel=!fitHost?null:st?stpDraw(stpOf(a),s,st.k,
              fitHost.querySelector('.annot-layer')||fitHost)
            :fitHost.querySelector('div.an-item[data-idx="'+at+'"]');
          var fk=fel?parseFloat(fel.style.getPropertyValue('--an-fit')):NaN;
          if(fk>0&&fk<1) ti.fontScale=fk;
        }
        /* The page this output slide is about. A box with pages would
           otherwise export as N identical slides of page one. textAt
           honours flipForce, which the exporter sets per output page the
           way the print root does. {fig}, {fig:id} and [@key] go out as
           the numbers the slide and the PDF show, through the same funnel
           every render path uses (figSubst), and a references box exports
           its list. */
        var _pn=(typeof textAt==='function')?textAt(s,a):0;
        var _pg=a.ph?{t:'',h:''}:textPage(a,_pn<0?0:_pn);
        ti.text=a.bib&&typeof bibBoxText==='function'?bibBoxText(a,false)
          :figSubst(_pg.t,a,note.figs);
        /* as PowerPoint's own maths, or a picture of the equation */
        var rawT=ti.text,rawH=a.bib?'':a.md?notesHtml(figSubst(_pg.t,a,note.figs))
          :(_pg.h?figSubst(_pg.h,a,note.figs,true):'');
        if(!a.bib&&hasMaths(a)
           &&omPptxBox(ti,a,s,rawT,rawH,note,items,
             omBoxKey((pres.slides||[]).indexOf(s),at,st?st.k:null))){
          if(ti.paras){
            ti.text=mathsPlain(rawT,!!a.maths).text;
            items.splice(pushedAt,0,ti);
          }
          if(/<a\s[^>]*href/i.test(rawH)) note.links=(note.links||0)+1;
        } else {
        /* `a.maths` means the Maths button built this box, so the whole of
           it is the equation. An ordinary box has to earn the flattening. */
        var tp=mathsPlain(ti.text,!!a.maths);
        if(tp.hit) note.maths++;
        ti.text=tp.text;
        /* a labelled equation goes out with its number, as the slide draws
           it */
        var eqNo=((a.lbl||a.eqn)&&typeof refEqNo==='function')?refEqNo(a):'';
        if(eqNo) ti.text+='   '+eqNo;
        /* A Markdown or rich box leaves as paragraphs and runs, from the
           HTML the slide itself shows. Every other text box leaves as its
           paragraphs (pptxParas), plain ones too, so a level, a marker, a
           line break and the box indent reach PowerPoint as the slide draws
           them. */
        if(!a.bib){
          var html=a.md?notesHtml(figSubst(_pg.t,a,note.figs))
            :(_pg.h?figSubst(_pg.h,a,note.figs,true):'');
          /* a box with no markup is its lines with the maths already
             flattened (ti.text): a display formula over several lines
             is one match, which no line of it is on its own */
          var paras=a.md?pptxParasFromHtml(html,false)
            :pptxParas(parasFrom(a,ti.text,html),a.pspace);
          if(paras&&!paras.length) paras=null;
          /* a link goes out on its words; only one the runs lost (a box
             left as plain lines) is said */
          if(/<a\s[^>]*href/i.test(html)&&!(paras&&paras.some(function(p){
            return p.runs.some(function(r){return r.link;});})))
            note.links=(note.links||0)+1;
          if(paras){
            paras.forEach(function(p){p.runs.forEach(function(r){
              var t2=mathsPlain(r.t,!!a.maths); r.t=t2.text;});});
            /* its number at the end of its last line (words with no markup
               were read from ti.text, which has it) */
            var lpE=(eqNo&&html)?paras[paras.length-1]:null,
              lrE=lpE&&lpE.runs.length?lpE.runs[lpE.runs.length-1]:null;
            if(lrE) lrE.t=String(lrE.t||'')+'   '+eqNo;
            ti.paras=paras;
            /* the writer's plain-text bullets flag is the box's list;
               with paragraphs it is per paragraph */
            ti.bullets=false;
          }
        }
        items.push(ti);
        }
      } else if(a.k==='image'){
        var pSrc=picSrc(a,s);
        /* drawn in its own shape inside its box, unless it was cropped or
           stretched to fill it */
        var pNat=(note.orig&&note.orig.$dims||{})[pSrc]||picDims(pSrc),
          pBox=a.crop||a.win||a.stretch?box:figBox(s,box,pNat[0],pNat[1]);
        if(pSrc&&!/^data:/i.test(pptxSrc(note,pSrc)))
          note.far=(note.far|0)+1;
        else if(pSrc) items.push({t:'image',x:pBox.x,y:pBox.y,w:pBox.w,h:pBox.h,
          rot:a.rot,op:a.op,src:pptxSrc(note,pSrc),
          svg:/^data:image\/svg/.test(pSrc)&&pptxSrc(note,pSrc)!==pSrc
            &&!isFilm(a)?pSrc:'',      /* (a drawing is a GIF, which moves) */
          /* what the picture shows, for PowerPoint's accessibility checker
             and for a screen reader opening the deck */
          alt:mmdAlt(a),dec:a.dec,
          /* a path crop has no preset to become, so it is not sent. A
             window onto the picture is a crop in PowerPoint's terms:
             srcRect trims the source to the window. */
          crop:(a.crop&&!a.crop.path)?a.crop:null,
          win:(a.win&&a.win.w>0&&a.win.h>0)
            ?{x:a.win.x||0,y:a.win.y||0,w:a.win.w,h:a.win.h}
            :a.crop?coverWin(s,box,pNat[0],pNat[1]):null,
          cropShape:(a.crop&&!a.crop.path)?a.crop.shape:''});
        else note.skipped++;
      } else if(a.k==='video'){
        /* The clip and its poster travel as PowerPoint's own media shape.
           The bytes were fetched by pptxOriginals. An audio clip has no
           frame, so it is given a tile to stand on. */
        var vsrc=note.orig&&note.orig[a.vkey];
        var vpost=a.poster||(a.audio?mediaTile(a):'');
        if(vsrc&&vpost) items.push({t:'video',x:box.x,y:box.y,w:box.w,
          h:box.h,rot:a.rot,op:a.op,src:vsrc,poster:vpost,
          audio:!!a.audio,name:a.name||'',alt:a.alt});
        else note.clips=(note.clips|0)+1;
      } else if(a.k==='rect'){
        /* `a.fill` is a boolean — "tint with my own line colour" — so the
           actual paint has to be resolved here. Passing the boolean
           through made every filled shape export solid black. */
        var lineCol=strokeCol(a,s);
        var grad=tokenGradient(a.grad,lineCol);
        var fillCol='';
        if(grad) fillCol='';
        else if(a.fill) fillCol=fpOf(a)?fpFlat(fpOf(a))
          :tokVal(a.fillc)||shapeFill(lineCol,0x2b/255);
        /* an icon goes as its own lines, in the square it is drawn in
           (meet), so PowerPoint does not stretch it */
        var lic=(typeof lineIcon==='function')?lineIcon(a.shape):null;
        var ibox=box;
        if(lic){
          var pgI=pageOf(s);
          var wmm=box.w/100*pgI.mm[0],hmm=box.h/100*pgI.mm[1];
          var side=Math.min(wmm,hmm);
          var nw=side/pgI.mm[0]*100,nh=side/pgI.mm[1]*100;
          ibox={x:box.x+(box.w-nw)/2,y:box.y+(box.h-nh)/2,w:nw,h:nh};
        }
        /* PowerPoint's own preset and its values. One of the older shapes
           goes as the preset it is nearest, where it is drawn. */
        var sg=lic?null:shpPptx(a,box,s);
        if(sg&&sg.text){items.push(sg.text);}
        else {
          if(sg) ibox=sg.box;
          items.push({t:'rect',x:ibox.x,y:ibox.y,w:ibox.w,h:ibox.h,rot:a.rot,
            op:a.op,color:lineCol,fill:lic&&!a.fill?'':fillCol,grad:grad,
            swPct:swOf(a)/SW_REF_H*100,bgop:a.bgop,
            fp:fpPptx(fpOf(a),fpBox(a,s),note,s),
            prst:sg?sg.prst:'',adj:sg?sg.adj:null,join:sg?sg.join:'',
            noline:a.color==='none'?1:0,
            dash:LINE_PPT[lineStyle(a)],shape:a.shape,
            icon:lic?lic[3]:null,
            /* a merged shape goes as its own outline (35b) */
            rings:a.shape==='free'?a.rings:null});
        }
      } else if(a.k==='draw'){
        /* every stroke of a joined drawing, at the brush's width and
           see-through, with pressure as its average */
        var dlk=brushLook(brushOf(a)),dst=drawStrokes(a),pk=0,pn=0;
        dst.forEach(function(st){(st.pw||[]).forEach(function(v){
          pk+=pressK(v);pn++;});});
        items.push({t:'draw',x:box.x,y:box.y,w:box.w,h:box.h,rot:a.rot,
          op:(a.op==null?1:a.op)*dlk.op,color:strokeCol(a,s),
          swPct:swOf(a)/SW_REF_H*100*dlk.k*(pn?pk/pn:1),
          dash:LINE_PPT[lineStyle(a)],pts:a.pts||[],
          smooth:!a.sharp,strokes:dst.map(function(st){return st.pts;})});
      } else if(a.k==='arrow'){
        var ea=arrowEnds(layer,s,a,0);
        var hz=headSize(a);
        items.push({t:'line',x1:ea.x1,y1:ea.y1,x2:ea.x2,y2:ea.y2,
          color:strokeCol(a,s),swPct:swOf(a)/SW_REF_H*100,
          dash:LINE_PPT[lineStyle(a)],op:a.op,
          head:(HEAD_BY[headEnd(a)]||{}).ppt||'none',
          tail:(HEAD_BY[headStart(a)]||{}).ppt||'none',
          hsz:hz.ppt,curve:a.curve,bend:a.bend,mid:arrowMids(a),
          sharp:a.sharp});
      } else if(a.k==='table'){
        /* PowerPoint has a real table shape, so pptx.js has a builder for
           it rather than flattening a table into a grid of rectangles,
           which would be hard to edit */
        /* the formatted rows, with the group row on top and the footer
           underneath, so the .pptx shows the table the slide shows rather
           than the raw cells */
        var tgs=tableGroups(a),toff=tgs?1:0;
        /* Merged cells go as PowerPoint's own merges, and every cell's
           fill, words and weight are resolved to plain colours (a cell's
           own fill, its column's rule, the table's look). The group row, if
           there is one, is the view's first row, so the regions move down
           one and it wears the header's look. */
        var tlook=tableResolvedLook(a),thd=tableLook(a);
        if(tgs){
          var grow=[];
          for(var gk=0;gk<(tlook[0]||[]).length;gk++)
            grow.push({bg:tblHex(thd.hd||tableHeadTint(a,thd))||'',
              ink:thd.hdInk||'',b:true});
          tlook.unshift(grow);
        }
        /* the footer is heavier, as on the slide */
        if(tableHasCalc(a)) tlook.push((tlook[0]||[]).map(function(){
          return {b:true};}));
        items.push({t:'table',x:box.x,y:box.y,w:box.w,h:box.h,
          rot:a.rot,op:a.op,
          /* a cell's reference as the slide draws it */
          rows:tableViewRows(a).map(function(r){return r.map(function(v){
            return (typeof v==='string'&&tokHas(v))?figSubst(v,null):v;});}),
          cols:tableCols(a),thead:!!a.thead,grid:a.grid!==0,
          /* the spans of the group row, so PowerPoint merges it too */
          spans:tgs?tgs.map(function(g){return g.n;}):null,
          merge:tableMerges(a).map(function(m){
            return [m.r+toff,m.c,m.rs,m.cs];}),
          looks:tlook,fps:tableFps(a,toff,note,s),band:!!a.band,first:!!a.first,
          sizePct:a.size||2.2,color:tokVal(a.color)||ink,
          /* its rules, as the canvas draws them (tableLine), at their own
             weight, which a .pptx read back keeps */
          line:tableLine(a)||'',swPct:swOf(a)/SW_REF_H*100,
          align:a.align||'',aligns:tableColMeta(a).map(function(m){
            return a.align||m.align||'';}),
          font:fontPpt(a.font||look.font)});
      } else if(a.k==='chart'){
        /* the numbers travel (chartSpecItem, 47b), and those of each chart
           it turns into (47c) */
        chsPptx(a,s,look,note,clk).forEach(function(cit){
          ['x','y','w','h'].forEach(function(k){cit[k]=box[k];});
          items.push(cit);});
      } else if(a.k==='flip'){
        /* The frame this exported page is for. pptxItems is handed the
           slide plus, for an exploded page, which frame it represents, so
           one flip book of six figures becomes six PowerPoint slides. A
           placed notebook figure already exports as a picture, so this
           reuses that path. */
        var fsel=flipFrames(a)[(note.frame!=null)?note.frame:(a.at||0)];
        var fsrc=null;
        if(fsel&&fsel.src) fsrc=fsel.src;
        else if(fsel&&fsel.ref){
          var fit=resolveRef(fsel.ref);
          var fnd=fit?framePart(fit.ns,fsel.part):null;
          var fig=fnd?fnd.querySelector('img'):null;
          if(fig&&fig.src&&fig.src.indexOf('data:')===0) fsrc=fig.src;
          else fsrc=plotPicture(fnd,note.orig)||null;
        }
        var fz=picDims(fsrc);
        /* in its own shape, unless the book was resized freely */
        if(fsrc&&!a.stretch) box=figBox(s,box,fz[0],fz[1]);
        if(fsrc) items.push({t:'image',x:box.x,y:box.y,w:box.w,h:box.h,
          rot:a.rot,op:a.op,src:pptxSrc(note,fsrc),
          name:(fsel&&fsel.label)||'Figure',alt:a.alt,dec:a.dec});
        /* a page that is its own object is exported as that object (it is
           tied to this page), so the blank leaf is not counted as a figure
           that went missing */
        else if(fsel&&!fsel.own) note.skipped++;
      } else if(a.k==='code'){
        /* an empty one is not a dark bar in the file (cbBlankOut) */
        if(!String(a.text||'').trim()) return;
        /* a real text box, monospace, with a coloured run per token */
        var cws=cwOf(a).length?cwPptx(a,box,s,clk):null;
        var cbi=cws?cws[cws.length-1]:cbPptxItem(a,box);
        if(cws) cws.forEach(function(it){items.push(it);});
        else items.push(cbi);
        /* and its plots, as pictures under it */
        cbPptxFigs(a,cbi,note).forEach(function(it){
          if(cws){
            var co=cwOutAt(a),cb=clk?stepBase(s,a):null;
            if(co>=0&&cb!=null) it.cwIn=cb+co-(a.walk.f?1:0);
          }
          items.push(it);
        });
      } else if(a.k==='html'){
        /* a picture of how it looks, made before the build
           (hbPptxPictures), or its source in a text box when none could be
           made */
        var hit=hbPptxFor(a,s,box,note);
        if(hit) items.push(hit);
      } else if(a.k==='web'){
        /* PowerPoint has no shape for a live page, so its kept picture goes
           instead, when it has one */
        if(a.snap) items.push({t:'image',x:box.x,y:box.y,w:box.w,h:box.h,
          rot:a.rot,op:a.op,src:a.snap,name:'Web page: '+webHost(a.url),
          alt:a.alt||('Web page: '+webHost(a.url)),dec:a.dec});
        else note.web=(note.web||0)+1;
      } else if(a.k==='camera'){
        /* PowerPoint cannot show a live camera: a dark box that says
           Camera stands in its place, counted in the report */
        items.push({t:'text',x:box.x,y:box.y,w:box.w,h:box.h,rot:a.rot,
          op:a.op,text:'Camera',geom:'rect',adj:null,fill:'#10151c',
          va:'m',align:'center',color:'#c9d3de',sizePct:2.4,name:'Camera'});
        note.cam=(note.cam||0)+1;
      } else if(a.k==='cell') pptxCellItems(a,box,items,note,ink,s);
      /* Build timing and click actions ride on whatever the branch above
         pushed for this annot, each effect as PowerPoint's own (fxPptx) or
         the nearest it has, which the export dialog says. A link to a
         slide leaves as the deck index here, and the builder maps it to the
         output page, because a flip book explodes one slide into several. */
      /* A series tie leaves as a real build: the words arrive on the click
         that plots their series, and ('only' and 'until') leave on the one
         that plots the next. The arithmetic is the one seriesShows uses,
         base+i. It counts the show's stops, so on such a slide every other
         build does too (cwPptxSteps), and the click rehearsed is the click
         PowerPoint gives. */
      blendPptx(a,s,items,pushedAt,note);
      /* the click it leaves on. One that has none here (a flip book's
         pages are slides of their own) stays, and is counted. */
      var gone=(typeof animOut==='function')?animOut(a):null;
      var gstep=gone==null?null:bsteps[gone];
      if(gone!=null&&gstep==null) note.exits=(note.exits|0)+1;
      /* (a mark also goes with what it is on, and once its clicks have
         been: a stop, which need not be a build's) */
      var mstop=mkOf(a)?animOutStop(s,a):null;
      var xt=(typeof seriesTie==='function')?seriesTie(a):null;
      var xstep=null,xtied=0;
      if(xt&&!a.anim){
        var xch=annotByOid(s,xt.id);
        if(xch&&xch.k==='chart'&&xch.anim&&xch.anim.by==='series'){
          var xn=chartSeriesNames(xch),xi=xn.indexOf(xt.at);
          var xb=(xi<0)?null:stepBase(s,xch);
          if(xb!=null){
            xtied=1;
            if(xt.m!=='until') xstep=xb+xi;
            if((xt.m==='only'||xt.m==='until')&&gone==null
               &&xi+1<xn.length) gstep=xb+xi+1;
          }
        }
      }
      if(a.k==='text'&&!a.md) for(var pm=pushedAt;pm<items.length;pm++)
        pptxMargins(a,items[pm].paras);
      for(var pq=pushedAt;pq<items.length;pq++){
        /* a mirrored picture, shape or clip is PowerPoint's own flipH or
           flipV (a notebook figure or a book's page leaves as a picture and
           takes them the same way) */
        var fpt=items[pq].t;
        /* a picture's corrections and its shadow, each in a function of its
           own, below */
        if(hohOf(a)) items[pq].hoh=hohOf(a);
        /* the name it has in Objects */
        if(st) stpPptxItem(items[pq],st);
        if(a.name&&!items[pq].name) items[pq].name=a.name;
        if(a.grp!=null) items[pq].grp=a.grp;
        if((gstep!=null||mstop!=null)&&items[pq].cwOut==null){
          items[pq].exitStep=gstep;
          items[pq].exitStop=!xtied&&bstop[gstep]!=null?bstop[gstep]:gstep;
          if(mstop!=null){
            items[pq].exitStep=items[pq].exitStop=mstop;items[pq].tied=1;}
          var goes=fxPptx(a,true);
          items[pq].exitType=goes.t;items[pq].exitDir=goes.d;
          items[pq].exitDur=goes.s;
          if(goes.casc&&items[pq].t==='text'){
            items[pq].exitCasc=goes.casc;items[pq].exitFor=goes.over;}
          if(a.outfx&&a.outfx.after)
            items[pq].exitAfter=animAfterSec(a.outfx.after);
        }
        if(xtied) items[pq].tied=1;
        pptxPicItem(a,items[pq],note);
        pptxShadowItem(a,items[pq]);
        if(fpt==='image'||fpt==='rect'||fpt==='video'){
          if(a.flipH) items[pq].flipH=1;
          if(a.flipV) items[pq].flipV=1;
        }
        if(xstep!=null){
          items[pq].animStep=xstep;
          items[pq].animType=(a.anim&&a.anim.type)||'fade';
          items[pq].animStop=xstep;
        }
        /* A highlight-only box is there from the start. Its words are all
           on the slide before any click and each click only lights one, so
           it leaves with no entrance, and the export says the highlight
           stays behind. */
        var hlOnly=a.anim&&a.k==='text'&&a.anim.hl===1;
        if(a.anim&&!hlOnly){
          var comes=fxPptx(a);
          items[pq].animStep=bsteps[a.anim.order||0];
          items[pq].animType=comes.t;
          if(comes.d) items[pq].animDir=comes.d;
          if(comes.casc&&items[pq].t==='text'){
            items[pq].casc=comes.casc;items[pq].cascFor=comes.over;}
          /* the stop it arrives on */
          var bst=items[pq].animStep;
          items[pq].animStop=(bst!=null&&bstop[bst]!=null)?bstop[bst]:bst;
          /* a bullet-by-bullet build leaves as PowerPoint's own paragraph
             build: the writer (pptx.js timingXml) reads `by` and `paras`,
             which must be handed to it, or every one leaves as one click
             for the whole box */
          if(a.k==='text'&&a.anim.by==='para'&&items[pq].t==='text'
             &&!items[pq].eqno){
            items[pq].animBy='para';
            /* each paragraph's click, and the show's stop it is */
            items[pq].paraSteps=pptxParaSteps(a,bsteps,items[pq].paras);
            items[pq].paraStops=items[pq].paraSteps.map(function(b){
              return b!=null&&bstop[b]!=null?bstop[b]:b;});
          }
          /* a build that runs itself carries its wait out to PowerPoint,
             which has the same idea (after-previous with a delay), so it
             survives the round trip instead of becoming a loss line */
          if(a.anim.after) items[pq].after=animAfterSec(a.anim.after);
          /* words that flow in: PowerPoint's Animate text */
          if(cascOf(a)){items[pq].casc=cascOf(a);items[pq].cascGap=cascGap(a);}
          /* and its length, which PowerPoint calls the duration. A plain
             fade that names none has PowerPoint's own. */
          if(comes.t!=='appear'&&(comes.t!=='fade'||+a.anim.dur>0||comes.like))
            items[pq].animDur=comes.s;
        }
        /* and the paths it moves along */
        var mops=mopPptxList(a,bsteps,bstop,pgc?pgc[0]:0);
        if(mops.length) items[pq].mops=mops;
        if(mops.left) pptxLeft(items[pq],mops.left);
        if(a.link&&a.link.to==='url'&&a.link.href){
          items[pq].link={to:'url',href:a.link.href};
        } else if(a.link&&a.link.to==='slide'&&a.link.sid){
          var lsi=-1;
          (pres.slides||[]).forEach(function(s9,i9){
            if(lsi<0&&s9.sid===a.link.sid) lsi=i9;});
          if(lsi>=0) items[pq].link={to:'slide',si:lsi};
        }
      }
    });
    if(pgc) items=pptxPageClicks(items,pgc[0],pgc[1]);
    cwPptxSteps(items);
    return items;
  }
  /* PURE. The items of one page of a flip book, whose clicks are `from` up
     to `to` (bookPageClicks): what arrived before them is there, what left
     before them is gone, and what comes after them is not there yet. */
  function pptxPageClicks(its,from,to){
    return its.filter(function(it){
      /* what an object is in turn, one after another (cwPptxSteps) */
      if(it.cwOut!=null&&it.cwOut<from||it.cwIn!=null&&it.cwIn>=to)
        return false;
      if(it.cwOut!=null&&it.cwOut>=to) it.cwOut=null;
      if(it.cwIn!=null&&it.cwIn<from) it.cwIn=it.cwAfter=null;
      var x=it.exitStep==null?null:it.exitStop!=null?it.exitStop:it.exitStep;
      if(x!=null&&x<from) return false;
      if(x!=null&&x>=to) it.exitStep=it.exitStop=null;
      if(it.mops) it.mops=it.mops.filter(function(m){return m.stop<to;});
      if(it.animStep==null) return true;
      var st=it.animStop!=null?it.animStop:it.animStep,on=st>=from;
      if(it.animBy==='para'&&it.paraStops){
        var here=0,first=true;
        on=false;
        it.paraStops.forEach(function(b,k){
          if(b==null) return;
          if(b<to) here++;
          /* the words still to come keep their line */
          else it.paras[k]=Object.assign({},it.paras[k],
            {runs:[],bullet:false,num:false});
          if(b>=from&&b<to) on=true;
          else it.paraSteps[k]=it.paraStops[k]=null;
          /* the wait is the first paragraph's */
          if(first&&b<from) delete it.after;
          first=false;
        });
        if(!here) return false;
      } else if(st>=to) return false;
      if(!on) ['animStep','animStop','animType','animDir','animBy','animDur',
        'after','paraSteps','paraStops','casc','cascGap','cascFor']
        .forEach(function(k){delete it[k];});
      return true;
    });
  }
  /* PURE. An object of such a page as the moves made before the page left it
     (`left` in mopPptxList): where, how turned and sized, and how solid. Its
     words are sized with it. */
  function pptxLeft(it,l){
    ['x','y','x1','y1','x2','y2'].forEach(function(k){
      if(typeof it[k]==='number') it[k]+=l[k.charAt(0)];});
    if(it.w>0&&it.h>0){
      var w=it.w*Math.abs(l.sx),h=it.h*Math.abs(l.sy);
      it.x+=(it.w-w)/2;it.y+=(it.h-h)/2;it.w=w;it.h=h;
      if(it.sizePct) it.sizePct*=Math.abs(l.sy);
      if(l.turn) it.rot=(+it.rot||0)+l.turn;
    }
    if(l.op!==1) it.op=(it.op==null?1:+it.op)*l.op;
  }
  /* ---- A notebook figure leaves whole ----
     The post-pass above hands its build step, click link, flips,
     corrections and shadow to whatever a branch pushed for an object. A
     notebook figure's branch and a scraped table's must not `return`
     before it runs, or the figure reaches PowerPoint without them. The
     branch is a function of its own, whose returns leave only itself. (A
     scraped table gains the build step and the link. Only a picture, a
     shape and a clip are flipped.) */
  /* A picture's corrections. A saturation other than none and as taken has
     no PowerPoint twin the writer can trust, and says so. What goes out is
     the stored form, clamped (pfxTidy). PowerPoint keeps its own
     saturation as a14:saturation over a picture it has already redrawn
     with the effect (the blip is a re-rendered PNG, the untouched original
     an hdphoto layer), so writing a14:saturation over the untouched
     picture would show it unsaturated in PowerPoint. */
  function pptxPicItem(a,it,note){
    if(it.t!=='image'||!a.pfx) return;
    it.pfx=pfxTidy(deep(a.pfx));
    pfxPptx(a,it,note);
    if(a.pfx.s!=null&&a.pfx.s!==0&&a.pfx.s!==100) note.sat=(note.sat|0)+1;
  }
  /* The part of a figure's frame the figure is in, as a slide draws the
     figure (figFit): all of it, in its own shape. Filling the whole frame
     would stretch a figure whose frame is another shape. */
  function figBox(s,box,w,h){
    if(!(w>0)||!(h>0)) return box;
    var pg=pageOf(s),k=pg.aw/pg.ah,fw=box.w*k,r=w/h,
      w2=Math.min(fw,box.h*r),h2=w2/r;
    return {x:box.x+(fw-w2)/2/k,y:box.y+(box.h-h2)/2,w:w2/k,h:h2};
  }
  /* What a cropped picture is cropped from. The slide fills the box with
     the picture and lets the rest run over the edges (object-fit:cover),
     which is a window onto the picture here; null when both are the same
     shape. */
  function coverWin(s,box,w,h){
    var pg=pageOf(s),k=(w>0&&h>0&&box.h>0)
      ?box.w*pg.aw/pg.ah/box.h/(w/h):1;
    if(Math.abs(k-1)<0.005) return null;
    return k<1?{x:50-k*50,y:0,w:k*100,h:100}
      :{x:0,y:50-50/k,w:100,h:100/k};
  }
  /* a picture's own size: off the picture, or its first bytes */
  function picDims(src,im){
    if(im&&im.naturalWidth) return [im.naturalWidth,im.naturalHeight];
    return picSizeIn(picHead(src,/^data:image\/jp/i.test(src||'')?400000:64));
  }
  /* The SVG that is a placed cell's figure, as an address: the picture it
     is in, or the drawing itself where that is in the page */
  function cellDrawing(node){
    var p=node&&node.querySelector('img,.figframe>svg');
    if(!p||p.localName==='img')
      return p&&/^data:image\/svg/.test(p.src||'')?p.src:'';
    return mmdUriOf(new XMLSerializer().serializeToString(p));
  }
  /* a notebook figure: its picture, else a table, else its words */
  /* A placed cell's prose as paragraphs and runs, from the HTML the slide
     shows, so its bold words, headings and lists go out as themselves.
     Its formulas are blockText's marks by now: each goes back in as the
     maths it stands for, a display one a paragraph of its own. */
  function pptxCellParas(node,oms){
    var el=node&&node.querySelector('.note');
    var ps=el?pptxParasFromHtml(el.innerHTML,false):null,out=[];
    if(!ps) return null;
    ps.forEach(function(p){
      var cur=[],own=true;
      function flush(){
        if(cur.some(function(r){return r.om||String(r.t||'').trim();}))
          out.push(Object.assign({},p,{runs:cur},
            own?{}:{bullet:false,num:false}));
        cur=[];own=false;
      }
      p.runs.forEach(function(r){
        String(r.t||'').split(/\ue000(\d+)\ue001/).forEach(function(t,k){
          if(!(k%2)){if(t) cur.push(Object.assign({},r,{t:t}));return;}
          var o=oms[+t]; if(!o) return;
          if(!o.d){cur.push({t:o.t,om:o.om,d:0});return;}
          flush();
          out.push(Object.assign({},p,{runs:[{t:o.t,om:o.om,d:1}],eq:1,
            bullet:false,num:false}));
        });
      });
      flush();
    });
    /* the space .note p leaves; the items of one list have none between
       them, and a display formula brings its own */
    out.forEach(function(p,i){
      var q=out[i-1],li=p.bullet||p.num;
      if(q&&!p.eq&&!q.eq&&!(li&&(q.bullet||q.num))) p.spcEm=0.75;
    });
    return out.length?out:null;
  }
  function pptxCellItems(a,box,items,note,ink,s){
    /* an empty frame is a slot to fill, not something left out */
    if(!a.ref) return;
    var it=a.ref?resolveRef(a.ref):null;
    var node=it?framePart(it.ns,a.part):null;
    /* (the buttons over a figure are none of its words) */
    if(node) $$('.figzoom',node).forEach(function(z){z.remove();});
    var img=node?node.querySelector('img'):null,drawn=cellDrawing(node);
    /* the figure in its own shape inside its frame, or cropped in it */
    function put(src,alt){
      var z=(note.orig&&note.orig.$dims||{})[src]
          ||picDims(src,src===(img&&img.src)?img:null),c=a.crop,
        b=c?box:figBox(s,box,z[0],z[1]),png=pptxSrc(note,src);
      items.push({t:'image',x:b.x,y:b.y,w:b.w,h:b.h,rot:a.rot,op:a.op,
        src:png,svg:png===src?'':src,
        name:(it&&it.title)||'Figure',alt:a.alt||alt||'',dec:a.dec,
        crop:(c&&!c.path)?c:null,cropShape:(c&&!c.path)?c.shape:'',
        win:c?coverWin(s,box,z[0],z[1]):null});
    }
    if(drawn){put(drawn,img&&img.alt);return;}
    if(img&&img.src&&img.src.indexOf('data:')===0){
      put(img.src,img.alt);
      return;
    }
    var still=plotPicture(node,note.orig);
    if(still){put(still,'');return;}
    /* No figure to lift, but prose and code are just text, and a text box
       beats an empty slide. A rich repr is neither: its meaning is in a
       layout PowerPoint cannot rebuild, so it is reported instead of being
       flattened into gibberish. A table is the exception: pptx.js has a
       real table builder that tolerates the shape a scrape produces (a
       missing `cols` falls back to an equal split and a short row yields
       '' per cell), so the table stays editable. */
    var tbl=node&&node.querySelector('table');
    var isTable=!!tbl;
    if(isTable){
      var rows=scrapeTable(tbl);
      if(rows.length){
        items.push({t:'table',x:box.x,y:box.y,w:box.w,h:box.h,
          rot:a.rot,op:a.op,rows:rows,
          /* grid:1 or the rules vanish and a scraped table arrives
             as loose text in a box */
          thead:!!tbl.querySelector('thead th, thead td'),grid:1,
          sizePct:1.6,color:tokVal(a.txcol)||ink,
          name:(it&&it.title)||'Table'});
        return;
      }
    }
    /* a <pre> means the frame is code; a bare inline <code> is just
       prose with a code span in it, and setting the whole note in
       monospace for one `groupby(...)` reads as a bug */
    var code=node&&node.querySelector('pre');
    /* typeset maths survives only as its flattened characters, legible but
       no longer an equation. Counted so the toast can say so. */
    if(node) note.maths+=node.querySelectorAll('mjx-container').length;
    /* each one Office maths where it can be */
    var oms=[],txt=(node&&!isTable)?blockText(node,code?null:oms):'',omP=null;
    if(oms.length){
      note.maths-=oms.length;
      omP=txt.split('\n').map(function(l){
        var runs=[],k=0;
        l.split(/(\d+)/).forEach(function(b){
          if(k++%2){var o=oms[+b];runs.push({t:o.t,om:o.om,d:o.d});}
          else if(b) runs.push({t:b});
        });
        var said=runs.filter(function(r){return r.om||r.t.trim();});
        if(said.length===1&&said[0].om&&said[0].d) return {runs:said,eq:1};
        runs.forEach(function(r){if(r.om) r.d=0;});
        return {runs:runs};
      });
      txt=txt.replace(/(\d+)/g,function(x,i){return oms[+i].t;});
    }
    if(!code&&txt) omP=pptxCellParas(node,oms)||omP;
    /* the size the slide draws it at (deck.css: .an-auto-note .note,
       .an-cell .note, pre.code), and a listing no bigger than keeps every
       line of it in its frame, which PowerPoint does not scroll */
    var pt=(code?12.5:a.autoNote?28:13)*(+a.ts||1)/SW_REF_H*100;
    if(code) pt=Math.min(pt,Math.max(1,box.h/(txt.split('\n').length*1.25)));
    /* ...and maths MathJax never set goes as the TeX it was written
       in, delimiters and all -- counted (pptxMathsWait). Not in a
       code frame, where a $ or a \\( is the code's own */
    if(txt&&!code&&(mathsPlain(txt,false).hit||/\\[(\[]|\\begin\s*\{/.test(txt)))
      note.tex=(note.tex||0)+1;
    if(txt){
      items.push({t:'text',x:box.x,y:box.y,w:box.w,h:box.h,
        rot:a.rot,op:a.op,text:txt,sizePct:pt,
        lh:a.autoNote?1.35:0,
        color:tokVal(a.txcol)||ink,font:code?'Consolas'
          :/Georgia/.test(getComputedStyle(document.body)
            .getPropertyValue('--serif'))?'Georgia':'',
        name:(it&&it.title)||'Text',paras:omP,omk:1.04,descr:omP?txt:''});
    } else note.skipped++;
  }
  /* An object's shadow, as fractions of the page's height. It is in the
     slide's frame, the way the canvas draws it: mirrored where the canvas
     mirrors it (shadowMirrors), then turned with the object, with its
     colour (a deck colour resolved here, so @section follows the slide).
     pptx.js writes rotWithShape="0", as PowerPoint's own presets do, and
     the reader undoes both. A clip's shadow leaves too. */
  function pptxShadowItem(a,it){
    var fpt=it.t,shp=SHADOWABLE[a.k]&&shadowOf(a);
    if(!shp||!(fpt==='image'||fpt==='rect'||fpt==='text'||fpt==='video')) return;
    var x=shp.x,y=shp.y;
    if(shadowMirrors(a)){if(a.flipH) x=-x; if(a.flipV) y=-y;}
    var r=(+a.rot||0)*Math.PI/180;
    if(r){var x2=x*Math.cos(r)-y*Math.sin(r); y=x*Math.sin(r)+y*Math.cos(r); x=x2;}
    it.shadow={dx:x/SW_REF_H,dy:y/SW_REF_H,blur:shp.b/SW_REF_H,alpha:shp.a,
      color:shp.c?(tokVal(shp.c)||'#000000'):'#000000'};
  }
  /* A rendered table, back into rows of strings. Deliberately the
     visible text and nothing else: colspans, nested markup and the
     pandas index are all layout, and a scrape that tried to keep them
     would produce a table that is wrong rather than plain. The cap is
     what PowerPoint stays usable at; past it the frame is better as a
     picture, and says so. */
  var SCRAPE_ROWS=60, SCRAPE_COLS=20;
  function scrapeTable(tbl){
    var out=[],n=0;
    var trs=tbl.querySelectorAll('tr');
    for(var i=0;i<trs.length&&out.length<SCRAPE_ROWS;i++){
      var cells=trs[i].querySelectorAll('th,td');
      if(!cells.length) continue;
      var row=[];
      for(var j=0;j<cells.length&&j<SCRAPE_COLS;j++)
        row.push((cells[j].textContent||'').trim());
      if(row.join('')==='') continue;
      n=Math.max(n,row.length);
      out.push(row);
    }
    /* tableShape reads the column count off row 0, so a header shorter
       than its body would truncate every row under it */
    return out.map(function(r){
      while(r.length<n) r.push('');
      return r;
    });
  }
  /* Every original this export will need, resolved before the build.
     JunoPptx.build is synchronous and pptxItems with it, so the IndexedDB
     lookup cannot happen inside them. It happens once, here, and is handed
     down as a plain {displaySrc: fullBytes} map. */
  /* The maths, and no longer than it takes. The export does not wait for
     every open notebook's maths to be typeset: with MathJax unreachable
     that would stall every .pptx export, equations or not. What it needs
     MathJax for is much less:
       a text box's equation is flattened from its own source (texPlain);
       a placed cell's kept copy is cloned as it was kept (cloneBody);
       a placed cell live from its notebook is set when it is cloned
         (jvMath.settle), provided MathJax is there.
     So it waits only for MathJax to arrive, only while a live cell still
     has maths to set, and only briefly. What is still unset then goes as
     the TeX it was written in, and the message says so (note.tex). */
  var PPTX_MATHS_WAIT=2500;
  /* A frame cloned while MathJax was away keeps its TeX in the frame cache
     after MathJax has come and set the card and the slide, so exported it
     would go as LaTeX the screen no longer shows. With MathJax here, those
     frames are cloned again and set. */
  function frameHoldsTex(r,M){
    /* the card wears the data-math mark, not its body: what a cloned
       body still holds is its TeX (the test jvMath's own typeset asks).
       Not a code frame, whose $ is the code's own -- the same rule
       note.tex counts by (pptxItems) */
    var p=r+'::';
    return Object.keys(frameNodeCache).some(function(k){
      var n=frameNodeCache[k];
      return k.indexOf(p)===0&&!!n&&!n.querySelector('pre')
        &&M.hint(n.textContent||'');
    });
  }
  function pptxMathsWait(){
    var M=window.jvMath;
    if(!M) return null;
    var ready=M.ready(),refs=[];
    (pres.slides||[]).forEach(function(sl){
      (sl.annots||[]).forEach(function(a){
        if(!a||a.k!=='cell'||!a.ref) return;
        /* the copy cloneBody will use: kept, unless the frame is live */
        if(!refIsLive(a.ref)&&embBody(a.ref)) return;
        var c=cardEl(a.ref),r=normRef(a.ref)||a.ref;
        if(!c||refs.indexOf(r)>=0) return;
        if(ready?frameHoldsTex(r,M):M.pending(c)) refs.push(r);
      });
    });
    if(!refs.length) return null;
    if(ready){refs.forEach(dropFrameCache);return null;}
    return M.arrive(PPTX_MATHS_WAIT).then(function(ok){
      /* a frame cloned while MathJax was away holds its TeX, and
         typesetting the card does not drop it: cloned again, it is set */
      if(ok) refs.forEach(dropFrameCache);
    });
  }
  /* ...and how it is said: N cells whose maths went as TeX, and why */
  function pptxTexNote(n){
    if(!n) return '';
    var M=window.jvMath;
    return n+' placed cell'+(n===1?'':'s')+' kept '
      +(n===1?'its':'their')+' equations as the LaTeX they were written '
      +'in'+((M&&!M.ready())?', because MathJax has not loaded':'');
  }
  function pptxOriginals(){
    var jobs=[],out={};
    var mw=pptxMathsWait();
    if(mw) jobs.push(mw);
    /* each picture's own size, by its address */
    var dims={};
    Object.defineProperty(out,'$dims',{value:dims});
    function measure(src){
      if(!src||dims[src]) return;
      dims[src]=[0,0];
      jobs.push(new Promise(function(ok){
        var im=new Image();
        im.onload=function(){
          dims[src]=[im.naturalWidth,im.naturalHeight];ok();};
        im.onerror=function(){ok();};
        im.src=src;
      }));
    }
    function want(o){
      if(!o||!o.okey||!o.src||out[o.src]!==undefined) return;
      out[o.src]=null;
      jobs.push(originalOf(o).then(function(full){
        if(full&&full!==o.src) out[o.src]=full;}));
    }
    /* a picture kept as a link: a .pptx holds the picture itself, so it is
       read from where it is */
    function fromLink(src){
      if(!src||/^data:/i.test(src)||out[src]!==undefined) return;
      out[src]=null;
      jobs.push(spData(src).then(function(d){
        if(/^data:/i.test(d||'')) out[src]=d;}).catch(function(){}));
    }
    /* a cell's SVG figure, and the PNG that PowerPoint draws it beside */
    function drawing(a){
      var it=resolveRef(a.ref),
        src=it?cellDrawing(framePart(it.ns,a.part)):'';
      if(!src||out[src]!==undefined) return;
      out[src]=null;measure(src);
      jobs.push(mmdPng(src).then(function(png){if(png) out[src]=png;}));
    }
    (pres.slides||[]).forEach(function(sl){
      (sl.annots||[]).forEach(function(a){
        if(!a) return;
        if(a.k==='image'){
          want(a);measure(picSrc(a,sl));fromLink(picSrc(a,sl));}
        else if(a.k==='cell'&&a.ref) drawing(a);
        else if(a.k==='flip'&&Array.isArray(a.frames)) a.frames.forEach(want);
        /* a clip's bytes, keyed by its vkey */
        else if(a.k==='video'&&a.vkey&&out[a.vkey]===undefined){
          out[a.vkey]=null;
          jobs.push(mediaGet(a.vkey).then(function(r){
            if(r&&r.src) out[a.vkey]=r.src;}));
        }
      });
    });
    /* and each slide's narration */
    (pres.slides||[]).forEach(function(sl){
      var nv=sl&&sl.narr&&sl.narr.vkey;
      if(nv&&out[nv]===undefined){
        out[nv]=null;
        jobs.push(mediaGet(nv).then(function(r){if(r&&r.src) out[nv]=r.src;}));
      }
    });
    flmPptx(out,jobs);
    mmdOriginals(out,jobs);
    omOriginals(out,jobs);
    fpOriginals(out,jobs);
    blendOriginals(out,jobs);
    /* every HTML box's picture, as it looks */
    hbPptxPictures(out,jobs);
    plotPictures(out,jobs);
    if(!jobs.length) return pfxOriginals(out);
    /* ...and the filters, of what those found */
    return Promise.all(jobs).then(function(){return out;},
      function(){return out;}).then(pfxOriginals);
  }
  /* When each animated item of a slide first appears in its recorded
     narration: the seconds of the first click that showed its stop. A stop
     already shown when the take began is there at 0. One the take never
     reached comes as the voice ends, as the show reveals it then. A
     paragraph build has a time per paragraph. */
  function narrPptxTimes(its,n){
    if(!n||!Array.isArray(n.clk)) return;
    function at(stop){
      if(stop==null) return null;
      if(stop<(n.n0|0)) return 0;
      for(var i=0;i<n.clk.length;i++)
        if(n.clk[i][1]>=stop+1) return n.clk[i][0];
      return n.dur||0;
    }
    its.forEach(function(it){
      ((it&&it.mops)||[]).forEach(function(m){m.narrT=at(m.stop);});
      if(it&&it.exitStep!=null)
        it.exitT=at(it.exitStop!=null?it.exitStop:it.exitStep);
      if(!it||it.animStep==null) return;
      if(it.animBy==='para'&&(it.paras||[]).length>1&&it.paraStops){
        it.narrT=it.paraStops.map(function(b){return at(b);});
      } else it.narrT=at(it.animStop!=null?it.animStop:it.animStep);
    });
  }
  /* A slide's times in PowerPoint's terms. PowerPoint counts a slide's
     After from the slide's start, so it is every wait on the slide plus
     the move on. When each click happens by itself the builds go in the
     group that starts with the slide, each at its own time (the
     narration's way). While one of them waits for a press they stay
     clicks, and After is the move on alone. A recorded narration with its
     clicks times the slide itself. A flip book's pages are slides of their
     own, so each takes the book's click and the last takes the move on. */
  function pptxTimes(ent,its,narr){
    var s=ent.s,loops=!!(pres.auto&&pres.auto.on);
    var o={adv:0,noClick:!!s.advc,timed:null};
    if(narr&&Array.isArray(narr.clk)) return o;
    if(ent.f!=null){
      o.adv=(ent.f>=bookWalk(s).length-1)?advWait(s,slideStops(s),loops)
        :(advSec(s.advb)||(loops?advAutoB():0));
      return o;
    }
    var ws=advWaits(s,loops),n=ws.length-1,t=0,clk=[],all=n>0;
    for(var k=0;k<n;k++){
      if(!ws[k]) all=false;
      t=Math.round((t+ws[k])*10)/10;
      clk.push([t,k+1]);
    }
    if(all){
      o.timed={clk:clk,n0:0,dur:t};
      narrPptxTimes(its,o.timed);
      o.adv=ws[n]?Math.round((t+ws[n])*10)/10:0;
    } else o.adv=ws[n];
    /* a voice is heard out */
    if(o.adv&&narr&&narr.dur>o.adv) o.adv=narr.dur;
    return o;
  }
  function exportDeckPptx(){
    if(!(pres.slides||[]).length){toast('No slides to export yet');return;}
    if(typeof liveNoCopy==='function'&&liveNoCopy()) return;
    if(!window.JunoPptx){toast('.pptx export unavailable here');return;}
    flushTextEdits();
    /* what this will cost, before the file is in the downloads folder.
       Silent when there is nothing to lose. */
    /* a .pptx leaves this machine and is re-scaled by whoever opens it, so
       it is one of the two consumers that most wants the full bytes, not
       a.src, which is the shrunk display copy */
    /* the originals come first, so the dry run sees the same bytes the
       build will: without them every video or audio clip counted as
       "a placed cell with no .pptx shape" and the question was asked of
       every deck with a clip in it, about a clip that exports fine */
    /* every code box runs first, so the slides carry its output as the
       code is now (53c-code-run.js) */
    return cbRunAllForExport().then(asNow(function(){return pptxOriginals();}))
      .then(asNow(function(orig){
        return pptxConfirmLosses(orig).then(asNow(function(go){
          if(go) return onPaper(function(){return pptxBuildAndSave(orig);});
        }));
      }));
  }
  /* What this export will cost, said before it happens. It runs the same
     enumeration as the export, dry, and asks only when something really
     will be lost. Nothing to lose means no dialog, so the ordinary export
     stays one click. */
  function pptxLosses(orig){
    /* (dry: what is only counted is not placed, mkPptx) */
    var note={skipped:0,cropped:0,maths:0,exits:0,orig:orig||{},dry:1};
    var lost=[];
    /* the tallies count source slides, since an exploded flip book would
       multiply every count on its slide by its frames. The figure numbers
       are computed once because they depend on order. */
    note.figs=(typeof figNumbers==='function')?figNumbers():null;
    (pres.slides||[]).forEach(function(s,i){
      if(slideIsAlt(i)) return;
      note.frame=null;flipForce=null;
      paintSlide=s;
      pptxItems(s,note,slideLook(s),null);
    });
    if(note.skipped) lost.push(note.skipped+' figure'
      +(note.skipped===1?'':'s')+' that cannot be drawn in PowerPoint (left out)');
    if(note.far) lost.push(note.far+' linked picture'
      +(note.far===1?'':'s')+' that could not be read (left out)');
    if(note.clips) lost.push(note.clips+' clip'
      +(note.clips===1?'':'s')+' this browser does not have (left out)');
    if(note.web) lost.push(note.web+' live web page'
      +(note.web===1?'':'s')+' (left out)');
    if(note.cam) lost.push(note.cam+' camera'
      +(note.cam===1?'':'s')+' (a box that says Camera in its place)');
    /* an HTML box goes as a picture of it; these are the ones it could
       not be, reported for what they are instead */
    if(note.htmlSrc) lost.push(note.htmlSrc+' HTML box'
      +(note.htmlSrc===1?'':'es')+' (as HTML source in a text box)');
    if(note.htmlJs) lost.push(note.htmlJs+' HTML box'
      +(note.htmlJs===1?'':'es')+' with scripts (without what the scripts draw)');
    if(note.maths) lost.push(note.maths+' equation'
      +(note.maths===1?'':'s')+' (as plain text)');
    if(note.tex) lost.push(pptxTexNote(note.tex));
    /* Markdown and rich boxes travel as paragraphs and runs, links on
       their words included; a box drawn as an equation keeps its words
       only */
    if(note.links) lost.push(note.links+' link'+(note.links===1?'':'s')
      +' in text (words only)');
    if(note.exits) lost.push(note.exits+' exit animation'
      +(note.exits===1?'':'s')+' (they stay on)');
    if(note.cropped) lost.push(note.cropped+' crop outline'
      +(note.cropped===1?'':'s')+' (trim kept)');
    /* PowerPoint mixes nothing with what is under it, and a file has no
       words for a blur or a sharpened picture */
    var mixed=0,drawn=0;
    (pres.slides||[]).forEach(function(s,i){
      if(!s||slideIsAlt(i)) return;
      (s.annots||[]).forEach(function(a){
        if(!a||a.hide||a.priv) return;
        if(blendOf(a)) mixed++;
        else if(/^(image|cell|flip)$/.test(a.k)&&pfxBaked(a.pfx)) drawn++;
      });
    });
    if(mixed>(note.blend|0)) lost.push((mixed-(note.blend|0))+' blended object'
      +(mixed-(note.blend|0)===1?'':'s')
      +' (as a picture, mixed with what is under the object)');
    if(note.blend) lost.push(note.blend+' blended object'
      +(note.blend===1?'':'s')+' (not blended: no picture could be made)');
    if(drawn) lost.push(drawn+' picture'+(drawn===1?'':'s')
      +' with a blur, a sharpen or a see-through colour (drawn into the picture)');
    if(note.bands) lost.push(note.bands+' confidence band'
      +(note.bands===1?'':'s')+' (line only)');
    if(note.steps) lost.push(note.steps+' chart step'
      +(note.steps===1?'':'s')+' (one chart replaces another, all at once)');
    if(note.turns) lost.push(note.turns+' equation or shape step'
      +(note.turns===1?'':'s')+' (one replaces another, all at once)');
    /* An effect PowerPoint has nothing like leaves as the nearest it has,
       and each is named with what it becomes. The rest that moves and has
       no twin there is counted: looping motions, focuses (48r) and
       Highlight-only builds. */
    var near={},nearN=0,loops=0,lit={},litN=0,hl1=0,hl2=0;
    function each(o){
      return Object.keys(o).map(function(k){
        return (o[k]>1?o[k]+' ':'')+k;}).join(', ');}
    (pres.slides||[]).forEach(function(sl,si){
      if(slideIsAlt(si)) return;
      (sl.annots||[]).forEach(function(a){
        if(!a||a.hide) return;
        [a.anim&&a.anim.hl!==1,animOut(a)!=null].forEach(function(on,out){
          var q=on?fxPptx(a,!!out):null;
          if(!q||!q.like) return;
          var say=fxName(fxNow(a,!!out).t,out)+' as '+q.like;
          near[say]=(near[say]|0)+1;nearN++;
        });
        if(a.motion) loops++;
        animFocuses(a).forEach(function(q){
          if(q.f.fx==='run') return;
          var say=focusName(q.f);
          lit[say]=(lit[say]|0)+1;litN++;
        });
        if(a.anim&&a.k==='text'&&a.anim.hl===1) hl1++;
        else if(a.anim&&a.k==='text'&&a.anim.hl===2) hl2++;
      });
    });
    if(nearN) lost.push(nearN+' animation'+(nearN===1?'':'s')
      +' as the nearest PowerPoint has ('+each(near)+')');
    if(loops) lost.push(loops+' looping motion'+(loops===1?'':'s')
      +' (left out: the object stays still)');
    if(litN) lost.push(litN+' thing'+(litN===1?'':'s')
      +' lit up or moved in on (left out: '+each(lit)+')');
    if(hl1) lost.push(hl1+' Highlight animation'+(hl1===1?'':'s')
      +' (the words are there from the start, without the highlight)');
    if(hl2) lost.push(hl2+' Highlight animation'+(hl2===1?'':'s')
      +' (bullet by bullet, without the highlight)');
    /* Narration travels: it plays by itself in PowerPoint, with its
       recorded clicks and the move on. A flip book leaves as a slide per
       page, so its narration plays on the first of them and turning the
       pages is up to the viewer. */
    var narrN=0;
    try{
      outputSlides().forEach(function(e){
        if(e.f===0&&e.s&&e.s.narr&&Array.isArray(e.s.narr.clk)) narrN++;});
    }catch(err){}
    if(narrN) lost.push(narrN+' recorded narration'+(narrN===1?'':'s')
      +' on a flip book (it plays on the book’s first slide only)');
    /* Text builds. Bullet by bullet travels -- it leaves as a real
       PowerPoint paragraph build. The other two are named. */
    var sent=0;
    (pres.slides||[]).forEach(function(sl){
      (sl.annots||[]).forEach(function(a){
        if(a&&a.k==='text'&&a.anim&&a.anim.by==='sent') sent++;
      });});
    if(sent) lost.push(sent+' sentence-by-sentence animation'
      +(sent===1?'':'s')+' (whole box)');
    return lost;
  }
  function pptxConfirmLosses(orig){
    var lost=pptxLosses(orig);
    if(!lost.length) return Promise.resolve(true);
    return new Promise(function(res){
      askYes({title:'Export .pptx?',
        what:'Not everything comes across as it is:\n\n\u2022 '
          +lost.join('\n\u2022 '),
        note:'Standalone HTML keeps everything.',
        help:'A .pptx has no live web pages and no chart bands. Its '
          +'animations are PowerPoint\u2019s own: nothing there blurs the '
          +'rest, moves in on a thing or highlights words, and text comes a '
          +'paragraph at a time. A link inside an equation\u2019s '
          +'box arrives as plain words, and an HTML box as a picture of '
          +'the rendered HTML.\n\nExport '
          +'Standalone HTML to keep everything as it plays, or a PDF to '
          +'keep how it looks.',
        ok:'Export .pptx',cancel:'Not now'},function(y){res(y===true);});
    });
  }
  /* ---- A .pptx that opens ready to edit ----
     The file is sound, but Windows marks everything a browser downloads as
     from the internet, and PowerPoint opens every such file in Protected
     View. No page can download a file without that mark. The Junoview app
     on this computer does not need to: the server writes the bytes into
     Downloads the way a desktop program writes a file, unmarked
     (server/exports.py), and the toast can open it or show it in its
     folder. In a browser the download is all there is, so the first one on
     Windows says why PowerPoint will ask and how to stop it asking. */
  var PV_TOLD_KEY='semopts:pptx-protected-told';
  function pptxDownload(blob,fname){
    var a=document.createElement('a');
    a.href=URL.createObjectURL(blob);
    a.download=fname;
    document.body.appendChild(a);a.click();a.remove();
    setTimeout(function(){URL.revokeObjectURL(a.href);},4000);
  }
  function pptxProtectedHelp(app){
    app=app||'PowerPoint';
    askTell({title:'Why '+app+' opens it in Protected View',
      what:'Windows marks downloads as from the internet, so '+app+' opens '
        +'them read-only until you press Enable Editing. The file is '
        +'fine.\n\nTo stop it, either:\n'
        +'\u2022 in '+app+', File \u203a Options \u203a Trust Center '
        +'\u203a Trust Center Settings\u2026 \u203a Trusted Locations '
        +'› Add new location…, and add your Downloads folder, or\n'
        +'\u2022 right-click the file \u203a Properties \u203a tick '
        +'Unblock \u203a OK (that file only).',
      note:'Files saved by the Junoview app open ready to edit.'});
  }
  function pptxDeliver(blob,fname,msg){
    if(APP.mode==='app'&&APP.api){
      readAsDataURL(blob).then(function(url){
        return APP.api('/api/export',{name:fname,
          b64:String(url).split(',')[1]||''});
      }).then(function(j){
        function reveal(how){
          APP.api('/api/reveal',{path:j.path,how:how}).catch(function(e){
            toast('Could not open it: '+((e&&e.message)||e),8000);});
        }
        toastActs(msg.replace(/^\.(pptx|docx) saved/,'Saved '+j.name),
          [['Open it',function(){reveal('open');}],
           ['Show in folder',function(){reveal('folder');}]],12000);
      }).catch(function(e){
        /* the server could not write it: the browser still can */
        pptxDownload(blob,fname);
        toast(msg+' (downloaded by the browser: '
          +((e&&e.message)||e)+')',9000);
      });
      return;
    }
    pptxDownload(blob,fname);
    msg=msg.replace(/^\.(pptx|docx) saved/,'Downloaded '+fname);
    var windows=/Windows/i.test(String(navigator.userAgent||''));
    if(windows&&lsGet(PV_TOLD_KEY)!=='1'){
      lsSet(PV_TOLD_KEY,'1',true);
      var app=/\.docx$/i.test(fname)?'Word':'PowerPoint';
      toastActs(msg+'. Press Enable Editing in '+app,
        [['Why?',function(){pptxProtectedHelp(app);}]],14000);
      return;
    }
    toast(msg);
  }
  /* A slide's furniture as text boxes: the watermark, the header and
     footer, the references along its foot, the presentation's name and the
     number, at the places and sizes paintFurniture gives them (sizes in
     percent of the page height) */
  /* what each of a slide's groups is called, for those with a name */
  function pptxGroups(s){
    var o={};
    Object.keys(s.grpmeta||{}).forEach(function(g){
      var n=s.grpmeta[g]&&s.grpmeta[g].name;
      if(n) o[g]=String(n);});
    return o;
  }
  /* `at` is the page's number in the .pptx, which a flip book's pages can
     put past the slide's own */
  function pptxFurniture(i,look,at){
    var back=[],front=[],ink=(look&&look.ink)||'#888888',
      quiet=(look&&look.quiet)||ink;
    function box(x,y,w,h,text,o){
      var it={t:'text',x:x,y:y,w:w,h:h,text:text,sizePct:o.size,
        color:o.color,align:o.align||'',name:o.name};
      if(o.rot) it.rot=o.rot;
      if(o.op!=null) it.op=o.op;
      if(o.b) it.b=1;
      return it;
    }
    var w=pres.wmark;
    if(w&&String(w.text||'').trim()){
      var ws=w.size==null?12:+w.size;
      back.push(box(4,50-ws*0.75,92,ws*1.5,
        furnText(w.text,i).toUpperCase(),
        {size:ws,color:w.color?tokVal(w.color):ink,align:'center',b:1,
          rot:w.rot==null?-28:+w.rot,op:w.op==null?0.12:+w.op,
          name:'Watermark'}));
    }
    [['head','Header'],['foot','Footer']].forEach(function(f){
      var v=pres[f[0]];
      if(!v||!String(v.text||'').trim()||(v.skipFirst&&i===0)) return;
      var sz=v.size==null?2:+v.size,h=sz*1.6;
      front.push(box(4,f[0]==='head'?2.4:100-2.4-h,f[0]==='foot'?88.5:92,h,
        furnText(v.text,i),{size:sz,color:v.color?tokVal(v.color):quiet,
          align:v.align||'',name:f[1]}));
    });
    var refs=citeFootFor((pres.slides||[])[i]);
    if(refs){
      /* as many lines as they run to, standing on the strip's bottom: a
         letter is about half as wide as it is high */
      var ra=citeFootAt(i),pgr=pageOf((pres.slides||[])[i]),
        rh=Math.ceil(refs.length*ra.size*0.5/(88.5*pgr.aw/pgr.ah))
          *ra.size*1.35+0.6;
      front.push(box(4,100-ra.bottom-rh,88.5,rh,refs,
        {size:ra.size,color:quiet,name:'References'}));
    }
    var mark=pzLabelOf(i),corner=pzMark().at;
    if(mark){
      var rt=corner.charAt(1)==='r';
      front.push(box(rt?(corner==='br'?47:52):4,
        corner.charAt(0)==='t'?2.4:100-2.4-3.2,44,3.2,mark,
        {size:2,color:quiet,align:rt?'right':'',name:'Presentation name'}));
    }
    if(pres.showNums){
      var nt=String((typeof pzPageNo==='function')?pzPageNo(i):(i+1));
      var nb=box(80,100-3.2-3.6,17.4,3.6,nt,
        {size:2.4,color:quiet,align:'right',name:'Slide number'});
      /* PowerPoint's own number, which follows the slide when it moves */
      if(nt===String(at)) nb.num=1;
      front.push(nb);
    }
    return {back:back,front:front};
  }
  function pptxBuildAndSave(orig){
    var note={skipped:0,cropped:0,maths:0,exits:0,
        orig:orig||{}};
    var bg=deckPageBg();
    /* a slide-jump names a DECK slide; the .pptx page it lands on is
       the first output page that slide produced (flip books explode) */
    /* a hidden slide goes too, hidden there as well (show="0") */
    var ents=outputSlides(true);
    /* A .pptx has one page size for the whole file. The first slide's size
       is used, and a slide of another size is fitted inside it, centred and
       unstretched, and counted in the toast. */
    /* a board is one slide the size of the whole board (PowerPoint takes
       56 inches at most; past that the page is scaled, keeping the
       proportions) */
    var sbWasP=sbExportPg;
    if(typeof isStarboard==='function'&&isStarboard()){
      sbExportPg=sbExportPage();
      var sbBig=Math.max(sbExportPg.mm[0],sbExportPg.mm[1]);
      if(sbBig>1422){
        var sbK=1422/sbBig;
        sbExportPg={id:sbExportPg.id,label:sbExportPg.label,
          aw:sbExportPg.aw,ah:sbExportPg.ah,ext:sbExportPg.ext,
          mm:[sbExportPg.mm[0]*sbK,sbExportPg.mm[1]*sbK]};
      }
    }
    /* its grid, and its own ground behind it */
    var sbGridBg=sbExportPg?sbPptxGrid():null;
    if(sbExportPg&&ents.length) bg=pageBgOf(ents[0].s);
    var pg=ents.length?pageOf(ents[0].s):pageOf(),fitted=0;
    var firstOut={};
    ents.forEach(function(ent,oi){
      if(!(ent.i in firstOut)) firstOut[ent.i]=oi+1;});
    note.figs=(typeof figNumbers==='function')?figNumbers():null;
    var spec={
      title:pres.name||'presentation',
      widthMm:pg.mm[0],heightMm:pg.mm[1],bg:bg,
      loop:!!(pres.auto&&pres.auto.on),
      slides:ents.map(function(ent,oi){
        /* only the slide on screen has a live layer; the rest resolve
           attached arrow ends from their stored coordinates */
        var lay=(ent.i===cur&&!presAway)
          ?stage.querySelector('.annot-layer'):null;
        note.frame=ent.f;
        flipForce=ent.f;
        paintSlide=ent.s;
        /* the words lit for this slide's page and the deck's colours, not
           one ink chosen from the deck's page */
        var look=slideLook(ent.s);
        var its=pptxItems(ent.s,note,look,lay);
        /* the watermark under the slide's objects, the header, footer and
           number over them, where the slide draws them */
        if(!sbExportPg){
          var fur=pptxFurniture(ent.i,look,oi+1);
          its=fur.back.concat(its,fur.front);
        }
        if(sbExportPg) its=sbPptxRemap(its);
        note.frame=null;flipForce=null;
        /* The master's look is baked into the export: furniture items
           first (under the content) and the inherited background.
           PowerPoint-side inheritance would need real slideLayout parts
           per master, so the pixels are right but the linkage does not
           travel. */
        var mm3=mastOf(ent.s);
        if(mm3&&(mm3.cmp||mm3.cmp2)){
          var msyn3=mastSynth(mm3);
          /* (its groups are not the slide's) */
          if(msyn3) its=pptxItems(msyn3,note,look,null).map(function(it){
            delete it.grp;return it;}).concat(its);
        }
        its.forEach(function(it){
          if(it.link&&it.link.to==='slide')
            it.link=(it.link.si in firstOut)
              ?{to:'slide',slide:firstOut[it.link.si]}:null;
          /* and the words' own */
          (it.paras||[]).forEach(function(p){
            (p.runs||[]).forEach(function(r){
              if(r.link&&r.link.to==='slide')
                r.link=(r.link.si in firstOut)
                  ?{to:'slide',slide:firstOut[r.link.si]}:null;
            });
          });
        });
        /* The slide's narration goes as a sound in its corner, PowerPoint's
           own media shape. It plays by itself when the slide comes up (the
           writer's timing), and a take recorded with its clicks gives them
           their times and the slide its advance, so the .pptx presents
           itself as the show does. */
        var nk=ent.s.narr&&ent.s.narr.vkey,nsrc=nk&&note.orig&&note.orig[nk];
        var narrOut=null;
        if(nsrc&&(!ent.f)){
          its.push({t:'video',x:93,y:88,w:5,h:8,src:nsrc,
            poster:mediaTile({audio:1,name:'Narration'}),audio:true,
            name:'Narration',narr:true});
          narrOut={dur:+ent.s.narr.dur||0};
          /* a flip book's pages are slides of their own (ent.f): its
             clicks are slide changes, which this does not time */
          if(Array.isArray(ent.s.narr.clk)&&ent.f==null)
            narrOut.clk=ent.s.narr.clk;
          if(ent.s.narr.n0) narrOut.n0=ent.s.narr.n0;
          narrPptxTimes(its,narrOut);
        }
        var tms=pptxTimes(ent,its,narrOut);
        if(ent.s.border) its.unshift({t:'rect',x:0,y:0,w:100,h:100,
          color:tokVal(ent.s.border.c||'@accent')||'#39a9c0',
          swPct:(ent.s.border.w||4)/SW_REF_H*100,fill:'',name:'Border'});
        /* transFor() reads the slide's own transition, else its
           section's -- the same answer present mode uses. ent.i is the
           SOURCE slide index, which matters because a flip book
           explodes one slide into several output slides. */
        /* sl.notes is what the Notes pane writes and the presenter
           console reads; PowerPoint's Notes page is plain text, so it
           goes across as it is. A flip book's extra output slides share
           the source slide's notes, which is the same thing the
           presenter sees on each of them. */
        return {bg:bgSolid(tokVal(ent.s.bg)
            ||(mm3&&tokVal(mm3.bg))||bg),items:its,
          tile:sbGridBg,
          fp:sbExportPg?null:fpPptx(fpPageOf(ent.s),null,note,ent.s),
          pageMm:pptxFit(ent.s),
          /* (a flip book's page turn is not the slide's transition) */
          trans:ent.f?'':transFor(ent.i),notes:ent.s.notes||'',
          /* and how long, so PowerPoint plays it at that length */
          tdur:!ent.f&&transFor(ent.i)?transDurMs(ent.i):0,
          /* the narration's length and recorded clicks */
          narr:narrOut,
          /* and the slide's own times */
          adv:tms.adv,noClick:tms.noClick,timed:tms.timed,
          /* the slide's section, by name, for the writer's list */
          section:(ent.s.sec&&typeof secName==='function')?secName(ent.s.sec):'',
          /* its groups' names */
          groups:pptxGroups(ent.s),
          hide:!!ent.s.hide};
      }),
    };
    sbExportPg=sbWasP;
    function pptxFit(s){
      var p=pageOf(s);
      if(p.id===pg.id) return null;
      fitted++;
      return p.mm;
    }
    /* PowerPoint shows a photo as it is kept, not the way up it says */
    var up=picsUpright(spec.slides);
    return up?up.then(asNow(function(){return pptxSave(spec,note,fitted,pg);}))
      :pptxSave(spec,note,fitted,pg);
  }
  function pptxSave(spec,note,fitted,pg){
    var out=JunoPptx.build(spec),fname=spBase()+'.pptx';
    /* what did not travel was asked about before (Export .pptx?). The
       toast adds the two counts not on that list. */
    var msg='.pptx saved',tail=[];
    if(fitted) tail.push(fitted+' slide'+(fitted===1?'':'s')+' fitted to '
      +pg.label+': a .pptx has one page size (the PDF keeps them all)');
    var left=note.skipped+out.skipped;
    if(left) tail.push(left+' figure'+(left===1?'':'s')+' left out');
    if(note.far) tail.push(note.far+' linked picture'
      +(note.far===1?'':'s')+' left out');
    if(note.clips) tail.push(note.clips+' clip'
      +(note.clips===1?'':'s')+' left out');
    if(note.sat) tail.push(note.sat+' picture'
      +(note.sat===1?'\u2019s':'s\u2019')+' saturation not kept');
    if(tail.length) msg+=' ('+tail.join(', ')+')';
    /* equations kept as their TeX because MathJax was away are learnt
       only while the file is written, so the toast says so too */
    if(note.tex) msg+='. '+pptxTexNote(note.tex);
    pptxDeliver(out.blob,fname,msg);
    /* one honest tally for the caller: the builder counts items it could not
       write, this counts cells that never became items — reporting only one
       of the two reads as "nothing was lost" when something was */
    return {blob:out.blob,slides:out.slides,cropped:note.cropped,
      skipped:note.skipped+out.skipped};
  }
  /* ---- Background, on the row ----
     Three things on the row, the way Word's Page colour and Page borders
     sit on its Design tab:
     * Page colour opens the colour menu a text box's Fill has (Recently
       used, Theme colours, Standard colours, Any other colour with the eye
       dropper), with Auto at the top and the page grounds (PAGE_BGS) as a
       row of their own. Hovering a colour shows it on the page.
     * Border: the weights drawn as frames, and its colour from the same
       rows, Accent (the theme's) first.
     * Apply to says what both change: this slide, all of them, or slides
       typed as an export's range is ("2-5, 8"). A logbook starts on All
       pages, a presentation on This slide, and each kind remembers its
       own. All slides sets the deck's page colour, so a slide made later
       wears it too, and the slides' own colours are cleared.
     bgSync keeps the controls' readouts on this slide's values, called from
     renderSlide. */
  var BG_STD=[['#e5484d','Red'],['#ff6b57','Coral'],['#f0a848','Amber'],
    ['#39a9c0','Cyan'],['#46a892','Green'],['#ffffff','White'],
    ['#16202b','Ink']];
  var BG_WS=[[0,'None'],[2,'Thin'],[4,'Medium'],[9,'Thick'],[14,'Extra thick']];
  /* slide or page: what this file calls one */
  function bgUnit(){
    if(isStarboard()) return 'board';
    var pg=(typeof pageOf==='function')?pageOf():null;
    return ((typeof isLogbook==='function'&&isLogbook())||(pg&&pg.poster))
      ?'page':'slide';
  }
  function bgScopeKey(){
    return 'junoview:bg-scope:'+((typeof isLogbook==='function'&&isLogbook())
      ?'logbook':'deck');
  }
  function bgScope(){
    if(isStarboard()) return 'all';
    var v=lsGet(bgScopeKey());
    if(['this','all','range'].indexOf(v)>=0) return v;
    return (typeof isLogbook==='function'&&isLogbook())?'all':'this';
  }
  function bgScopeSet(v){lsSet(bgScopeKey(),v);bgSync();}
  /* the slides Apply to names: {all, idx}, or null (said why) */
  function bgTargets(){
    var sc=bgScope(),n=(pres.slides||[]).length,u=bgUnit();
    if(sc==='all'){
      var every=[];for(var i=0;i<n;i++) every.push(i);
      return {all:true,idx:every};
    }
    if(sc==='range'){
      var inp=$('#bg-range'),rg=exportRangeParse(inp?inp.value:'');
      if(!rg){
        toast(rg===null?'Type the '+u+'s first, like 2-5, 8'
          :u.charAt(0).toUpperCase()+u.slice(1)+'s are numbers and ranges, '
            +'like 2-5, 8 (this file has '+slideCount()+')',6000);
        if(inp) inp.focus();
        return null;
      }
      return {all:false,idx:rg};
    }
    return {all:false,idx:[cur]};
  }
  /* what Apply to says, for the menus' heads and the toasts */
  function bgScopeWords(){
    var sc=bgScope(),u=bgUnit();
    if(u==='board') return 'this board';
    if(sc==='all') return 'all '+u+'s';
    if(sc==='range'){
      var v=String(($('#bg-range')||{}).value||'').trim();
      return v?u+'s '+v:u+'s (type which)';
    }
    return 'this '+u;
  }
  function bgDone(msg){
    /* refresh, not renderSlide alone: the strip draws every slide the
       change reached (the deck's page is in each thumbnail's key) */
    markDirty();applyPageBg();applyZoom();refresh();bgSync();
    if(msg) toast(msg);
  }
  /* a page colour ('' is Auto) on the slides Apply to names */
  function bgPutColour(c){
    var t=bgTargets(); if(!t) return false;
    c=c||'';
    /* the page's own token is Auto; a deck colour on the deck's page is
       that colour, not a name for itself */
    if(c==='@page') c='';
    if(t.all){
      if(c&&c.charAt(0)==='@') c=tokVal(c)||'';
      pres.tokens=pres.tokens||{};
      if(c){
        pres.tokens.c=pres.tokens.c||{};pres.tokens.c.page=c;
        /* a logbook's chosen white stays white (normPres) */
        if(typeof isLogbook==='function'&&isLogbook()) pres.tokens.pgSet=1;
      } else {
        if(pres.tokens.c){delete pres.tokens.c.page;
          if(!Object.keys(pres.tokens.c).length) delete pres.tokens.c;}
        delete pres.tokens.pgSet;
        if(!Object.keys(pres.tokens).length) delete pres.tokens;
      }
      (pres.slides||[]).forEach(function(x){if(x){delete x.bg;delete x.bgp;}});
      if(typeof quickSwatchSync==='function') quickSwatchSync(true);
    } else t.idx.forEach(function(i){
      var x=pres.slides[i]; if(!x) return;
      delete x.bgp;
      if(c) x.bg=c; else delete x.bg;
    });
    if(c&&c.charAt(0)!=='@'&&c.indexOf('gradient')<0) pushRecentColor(c);
    bgDone(bgUnit()==='board'?(c?'Background changed':'Background: Auto')
      :(c?'Page colour':'Auto page colour')+' on '+bgScopeWords());
    return true;
  }
  /* a border on the slides Apply to names: a weight (0 takes it off), a
     colour ('' is the deck's Accent), either left as it is when null */
  function bgPutBorder(w,c){
    var t=bgTargets(); if(!t) return false;
    t.idx.forEach(function(i){
      var x=pres.slides[i]; if(!x) return;
      if(w===0){delete x.border;return;}
      var b=x.border?{w:x.border.w,c:x.border.c}:{w:4};
      if(w!=null) b.w=w;
      if(c!=null){if(c) b.c=c; else delete b.c;}
      if(!b.c) delete b.c;
      x.border=b;
    });
    if(c&&c.charAt(0)!=='@') pushRecentColor(c);
    bgDone(w===0?'Border off '+bgScopeWords()
      :'Border on '+bgScopeWords());
    return true;
  }
  /* the colour Auto would give this slide: the deck's page, or the app's
     theme for a logbook (15-annotations.js tokDefaults) */
  function bgAutoNow(){return tokVal('@page');}
  /* the hover preview: the live page wears it, nothing in the deck moves */
  function bgPv(c){
    if(typeof pvEnd==='function') pvEnd(true);
    var lp=stage&&stage.firstElementChild;
    if(!lp||!lp.classList.contains('slide')) return;
    var v=c?(tokVal(c)||c):bgAutoNow();
    /* a board's ground is the stage's, under its grid (57i) */
    if(isStarboard()){pvLiveOn(stage,'pv-board',v);sbPvOn(v);return;}
    if(typeof pvLiveOn==='function') pvLiveOn(lp,'pv-page',v);
  }
  function bgPvBorder(w,c){
    if(typeof pvEnd==='function') pvEnd(true);
    var lp=stage&&stage.firstElementChild;
    if(!lp||!lp.classList.contains('slide')) return;
    var s=pres.slides[cur]||{},b=s.border||{};
    var ww=w==null?(b.w||4):w,cc=c==null?(b.c||''):c;
    var px=ww?(ww/SW_REF_H*lp.getBoundingClientRect().height):0;
    if(typeof pvLiveOn==='function')
      pvLiveOn(lp,'pv-border',ww?('inset 0 0 0 '+px.toFixed(2)+'px '
        +(tokVal(cc||'@accent')||'#39a9c0')):'none');
  }
  function bgSw(host,c,title,cls){
    var b=document.createElement('button');
    b.type='button';b.className='sw'+(cls?' '+cls:'');
    b.dataset.c=c;b.title=title;b.setAttribute('aria-label',title);
    b.style.background=tokVal(c)||c;
    host.appendChild(b);
    return b;
  }
  function bgLab(host,words,title){
    var l=document.createElement('span');
    l.className='fmt-lab';l.textContent=words;
    if(title) l.title=title;
    host.appendChild(l);
    return l;
  }
  /* the rows every colour menu has: recent, the deck's, the standard */
  function bgColourRows(m,cur0,withPages){
    var rec=document.createElement('span');rec.className='sw-recrow';
    m.appendChild(rec);
    renderSwRecents(m);
    var tr=document.createElement('span');tr.className='sw-tokrow';
    bgLab(tr,deckColWord(),'Change these in Design › '+deckColWord());
    var t=tokens(),seen={};
    Object.keys(t.c).forEach(function(k){
      var ck=String(t.c[k]).toLowerCase();
      if(seen[ck]) return;
      seen[ck]=1;
      var b=bgSw(tr,'@'+k,(TOKEN_LABELS[k]||k)+', a theme colour','sw-tok');
      b.setAttribute('aria-pressed',String(cur0==='@'+k));
    });
    m.appendChild(tr);
    if(withPages){
      bgLab(m,'Page colours','');
      PAGE_BGS.forEach(function(q){
        var b=bgSw(m,q[0],q[1],'bg-pg'+(q[2]?' is-light':''));
        b.setAttribute('aria-pressed',String(cur0===q[0]));
      });
    }
    bgLab(m,'Standard colours','');
    BG_STD.forEach(function(q){
      var b=bgSw(m,q[0],q[1]);
      b.setAttribute('aria-pressed',String(String(cur0).toLowerCase()===q[0]));
    });
  }
  function bgMenuEl(id,label){
    var m=$('#'+id);
    if(m) return m;
    m=document.createElement('div');
    m.id=id;m.className='sh-menu sw-menu bg-menu';m.hidden=true;
    m.setAttribute('role','dialog');m.setAttribute('aria-label',label);
    deckEl.appendChild(m);
    /* a click inside is the menu's: the ribbon's outside-click never
       sees it, and the hover preview goes before a colour is put on */
    m.addEventListener('click',function(){pvEnd(false);},true);
    m.addEventListener('mouseleave',function(){
      pvEnd(false);if(typeof cpPreview==='function') cpPreview();});
    new MutationObserver(function(){
      if(!m.hidden) return;
      pvEnd(false);
      if(cpEl&&m.contains(cpEl)) cpUnmount();
      if(cpFor&&cpFor.bg) cpFor=null;
      $$('.bg-door[aria-expanded="true"]').forEach(function(b){
        b.setAttribute('aria-expanded','false');});
    }).observe(m,{attributes:true,attributeFilter:['hidden']});
    return m;
  }
  function bgShow(btn,m){
    btn.setAttribute('aria-expanded','true');
    overlayShow(btn,m);
    floatMenu(btn,m);
  }
  function bgColourMenu(btn){
    var m=bgMenuEl('bg-colour-menu','Page colour');
    if(!m.hidden){overlayHide(m);return;}
    var s=pres.slides[cur]||{},sc=bgScope();
    var own=sc==='all'?((pres.tokens&&pres.tokens.c&&pres.tokens.c.page)||'')
      :(s.bg||'');
    m.innerHTML='';
    var hd=document.createElement('div');hd.className='hd-lab sw-sec';
    var bd=isStarboard();
    hd.textContent=bd?'Background':'Page colour, '+bgScopeWords();
    m.appendChild(hd);
    /* Auto first: what it follows, said */
    var lb=typeof isLogbook==='function'&&isLogbook();
    var au=document.createElement('button');
    au.type='button';au.className='dbtn bg-auto-row';
    au.setAttribute('aria-pressed',String(!own));
    var aw=document.createElement('span');aw.className='bg-auto-sw';
    au.appendChild(aw);
    var at=document.createElement('span');at.className='bg-auto-t';
    at.innerHTML='<b>Auto</b>, ';
    var follows=sc==='all'
      ?(lb?'the app\u2019s theme on screen, white when printed'
        :'as set in Design \u2192 '+deckColWord())
      :'the colour of all '+bgUnit()+'s';
    at.appendChild(document.createTextNode(follows));
    au.appendChild(at);
    m.appendChild(au);
    /* the swatch shows what Auto gives where Apply to points */
    var keepTok=pres.tokens,ms=(typeof mastOf==='function')?(mastOf(s)||{}):{};
    try{
      if(sc==='all'){pres.tokens=deep(pres.tokens||{});
        if(pres.tokens.c) delete pres.tokens.c.page;}
      aw.style.background=(sc!=='all'&&ms.bg)?tokVal(ms.bg):tokVal('@page');
    }finally{pres.tokens=keepTok;}
    au.addEventListener('mouseenter',function(){bgPv('');});
    au.addEventListener('click',function(e){
      e.stopPropagation();overlayHide(m);bgPutColour('');});
    bgColourRows(m,own,true);
    fpPageBlock(m);
    /* Any other colour, the eye dropper: the picker every colour menu has */
    cpFor={bg:1,head:bd?'Background':'Page colour',anchor:btn,
      cur:function(){return own||bgAutoNow();},
      put:function(c){bgPutColour(c);},
      pv:function(c){bgPv(c);},
      mut:function(){return function(){};},
      fallback:bgAutoNow(),opaque:true};
    cpMountInline(m,'for');
    var ch=$('#cp-head');
    if(ch) ch.textContent=bd?'Any other background colour':'Any other page colour';
    if(cpEl) cpEl.classList.add('cp-opaque');   /* a page has no opacity */
    if(bd) sbLookFoot(m);
    bgShow(btn,m);
  }
  function bgFrameIcon(w){
    var sv=document.createElementNS('http://www.w3.org/2000/svg','svg');
    sv.setAttribute('viewBox','0 0 40 28');sv.setAttribute('width','40');
    sv.setAttribute('height','28');sv.setAttribute('class','bg-frame-ic');
    var r=document.createElementNS('http://www.w3.org/2000/svg','rect');
    var k=Math.max(0.6,w*0.42);
    r.setAttribute('x',String(2+k/2));r.setAttribute('y',String(2+k/2));
    r.setAttribute('width',String(36-k));r.setAttribute('height',String(24-k));
    r.setAttribute('fill','none');
    r.setAttribute('stroke',w?'currentColor':'none');
    r.setAttribute('stroke-width',String(k));
    sv.appendChild(r);
    if(!w){
      var d=document.createElementNS('http://www.w3.org/2000/svg','rect');
      d.setAttribute('x','2.5');d.setAttribute('y','2.5');
      d.setAttribute('width','35');d.setAttribute('height','23');
      d.setAttribute('fill','none');d.setAttribute('stroke','currentColor');
      d.setAttribute('stroke-width','1');d.setAttribute('stroke-dasharray','2 3');
      d.setAttribute('opacity','.55');
      sv.appendChild(d);
    }
    return sv;
  }
  function bgBorderMenu(btn){
    var m=bgMenuEl('bg-border-menu','Border');
    if(!m.hidden){overlayHide(m);return;}
    var s=pres.slides[cur]||{},bw=(s.border&&s.border.w)||0,
      bc=(s.border&&s.border.c)||'';
    m.innerHTML='';
    var hd=document.createElement('div');hd.className='hd-lab sw-sec';
    hd.textContent='Border, '+bgScopeWords();
    m.appendChild(hd);
    var ws=document.createElement('div');ws.className='bg-ws';
    ws.setAttribute('role','group');ws.setAttribute('aria-label','Weight');
    BG_WS.forEach(function(p){
      var b=document.createElement('button');
      b.type='button';b.className='dbtn bg-w';
      b.dataset.w=String(p[0]);
      b.setAttribute('aria-pressed',String(p[0]===bw));
      b.appendChild(bgFrameIcon(p[0]));
      var t=document.createElement('span');t.textContent=p[1];
      b.appendChild(t);
      b.title=p[0]?p[1]+' border':'No border';
      b.addEventListener('mouseenter',function(){bgPvBorder(p[0],null);});
      b.addEventListener('click',function(e){
        e.stopPropagation();overlayHide(m);bgPutBorder(p[0],null);});
      ws.appendChild(b);
    });
    m.appendChild(ws);
    var sec=document.createElement('div');sec.className='hd-lab sw-sec bg-sec2';
    sec.textContent='Border colour';
    m.appendChild(sec);
    var ac=bgSw(m,'','Accent','bg-acc');
    ac.style.background=tokVal('@accent');
    ac.setAttribute('aria-pressed',String(!!bw&&!bc));
    bgColourRows(m,bc,false);
    cpFor={bg:2,head:'Border colour',anchor:btn,
      cur:function(){return tokVal(bc||'@accent');},
      put:function(c){bgPutBorder(null,c);},
      pv:function(c){bgPvBorder(null,c);},
      mut:function(){return function(){};},
      fallback:tokVal('@accent'),opaque:true};
    cpMountInline(m,'for');
    var ch=$('#cp-head'); if(ch) ch.textContent='Any other border colour';
    if(cpEl) cpEl.classList.add('cp-opaque');   /* a page has no opacity */
    bgShow(btn,m);
  }
  /* the doors' readouts and the scope's words, for the slide on screen */
  function bgSync(){
    var cb=$('#bg-colour-btn'); if(!cb||!pres) return;
    var s=pres.slides[cur]||{},u=bgUnit(),sc=bgScope();
    var bar=$('#bg-colour-bar'),now=pageBgOf(s);
    /* a board's is its Background, here as on its Home tab */
    var nm=(u==='board'?'Background':'Page colour')+' ▾';
    var lab=cb.querySelector('.bg-door-t');
    if(lab&&lab.textContent.replace(/\s+/g,' ')!==nm) lab.textContent=nm;
    if(bar) bar.style.background=now;
    cb.title='Change the background colour';
    var bb=$('#bg-border-btn'),bbar=$('#bg-border-bar'),bd=s.border;
    if(bbar){
      bbar.style.background=bd?(tokVal(bd.c||'@accent')||'#39a9c0'):'';
      bbar.classList.toggle('is-off',!bd);
    }
    if(bb){
      bb.title='Draw a line round the edge of the page';
      bb.setAttribute('aria-pressed',String(!!bd));
    }
    $$('#bg-scope .bg-sc').forEach(function(b){
      var k=b.dataset.sc,t=b.querySelector('.bg-sc-t');
      if(t) t.textContent=(k==='this'?'This ':k==='all'?'All ':'Some ')+u
        +(k==='this'?'':'s');
      b.setAttribute('aria-pressed',String(k===sc));
      b.title=k==='this'?'Change this '+u+' only'
        :k==='all'?'Change every '+u
        :'Type the '+u+'s to change, such as 2-5, 8';
    });
    var ri=$('#bg-range');
    if(ri){
      ri.placeholder='e.g. 2-5, 8';
      ri.setAttribute('aria-label','Which '+u+'s, like 2-5, 8');
      ri.classList.toggle('is-on',sc==='range');
    }
  }
  function bgBoot(){
    var cb=$('#bg-colour-btn'),bb=$('#bg-border-btn');
    if(cb) cb.addEventListener('click',function(e){
      e.stopPropagation();bgColourMenu(cb);});
    if(bb) bb.addEventListener('click',function(e){
      e.stopPropagation();bgBorderMenu(bb);});
    $$('#bg-scope .bg-sc').forEach(function(b){
      b.addEventListener('click',function(e){
        e.stopPropagation();
        bgScopeSet(b.dataset.sc);
        if(b.dataset.sc==='range'){var ri=$('#bg-range');if(ri) ri.focus();}
      });
    });
    var ri=$('#bg-range');
    if(ri){
      /* typing a range is choosing it */
      ri.addEventListener('input',function(){
        if(bgScope()!=='range') bgScopeSet('range');});
      ri.addEventListener('keydown',function(e){
        keysHeld(e);
        if(e.key==='Enter'){e.preventDefault();ri.blur();}
        if(e.key==='Escape'){ri.blur();}
      });
      ri.addEventListener('click',function(e){e.stopPropagation();});
    }
    /* every swatch in either menu: what it colours, by which menu */
    function sw(e){
      var m=e.target.closest&&e.target.closest('#bg-colour-menu,#bg-border-menu');
      var b=m&&e.target.closest('.sw,.sw-rc');
      return b?{m:m,c:b.dataset.c==null?'':b.dataset.c}:null;
    }
    deckEl.addEventListener('mouseover',function(e){
      var h=sw(e); if(!h) return;
      if(h.m.id==='bg-colour-menu') bgPv(h.c); else bgPvBorder(null,h.c);
    });
    deckEl.addEventListener('click',function(e){
      var h=sw(e); if(!h) return;
      e.stopPropagation();
      overlayHide(h.m);
      if(h.m.id==='bg-colour-menu') bgPutColour(h.c);
      else bgPutBorder(null,h.c);
    });
  }
  window.SemDeckPptx=exportDeckPptx;   /* test hook */
  menuAction('#mi-pptx',function(){exportDeckPptx();});
  /* some slides as a .pptx; the ordinary export stays one click */
  menuAction('#mi-pptx-some',function(){
    askText({title:'Some slides as PowerPoint',
      label:'Slides (e.g. 2-6, 9)',value:String(slideNo(cur)),ok:'Export .pptx'},
    function(raw){if(raw!=null) exportSomePptx(raw);});
  });
  function exportSomePptx(raw){
    var rg=exportRangeParse(raw);
    if(!rg){toast('Slides are numbers and ranges, like 2-6, 9',6000);
      return null;}
    exportOnly=rg;
    var p=exportDeckPptx();
    if(p&&p.then) return p.then(function(r){exportOnly=null;return r;},
      function(e){exportOnly=null;throw e;});
    exportOnly=null;return p;
  }
  window.SemDeckPptxSome=exportSomePptx;   /* test hook */
  /* page background swatches (File menu) */
  /* one importer for every way a saved file comes back in: the File-menu
     picker, the launcher's "+ New… → Open a .junoview file…" row, and the
     silent startup restore from a remembered file handle. `silent` never
     renames, never toasts and never steals the view — it only fills in
     presentations the browser does not already have. */
  /* the copy here (the deck on screen, a draft's JSON, or a saved deck)
     against a deck just read from a file: the same presentation, or
     not. The deck on screen first: a Save mints slide ids into it
     that the draft written before the click does not carry. `older`:
     whether a figure updated here since is no difference (embSame). */
  function sameDeck(have,np,older){
    try{
      var h=typeof have==='string'?JSON.parse(have):have;
      if(np.kind==='binder')
        return h.kind==='binder'&&binderSig(h)===binderSig(np);
      h=normPres(h);
      var a=deckNoOids(h),b=refsLike(deckNoOids(np),h,older);
      /* a slide's name (sid) too, where one of the two has yet to give it
         one: a slide gets it the first time it is shown */
      (a.slides||[]).forEach(function(s,i){
        var t=(b.slides||[])[i];
        if(s&&t&&!s.sid!==!t.sid){delete s.sid;delete t.sid;}});
      return deckSaveSig(a)===deckSaveSig(b);
    }catch(e){return false;}
  }
  /* An object's id (oid) is bookkeeping the editor mints the first time it
     shows the object, not content, and so are a figure's name (cap) that no
     caption or reference uses, the empty lists of styles and references it
     makes ready, a style's record with nothing in it, where a mark was
     drawn, which is worked out from what it is on (mgBare), and how a linked
     presentation stood when it was last read. Without this, a file that had
     none would count as a different deck the second time it was opened. */
  function deckNoOids(p){
    var c=deep(p),st=c.styles,used=histCapsUsed(JSON.stringify(c));
    (c.slides||[]).forEach(function(s){
      (s&&s.annots||[]).forEach(function(a,i,l){
        if(!a) return;
        delete a.oid;
        if(a.cap&&!used[a.cap]) delete a.cap;
        l[i]=mgBare(a);
      });});
    if(st&&typeof st==='object') Object.keys(st).forEach(function(k){
      var v=st[k];
      if(v&&typeof v==='object'&&!Object.keys(v).length) delete st[k];});
    Object.keys(c.sections||{}).forEach(function(k){
      var l=(c.sections[k]||{}).link;
      if(l&&typeof l==='object'){delete l.sig;delete l.at;}});
    Object.keys(c).forEach(function(k){
      var v=c[k];
      if(v&&typeof v==='object'&&k!=='slides'&&!Object.keys(v).length)
        delete c[k];});
    return c;
  }
  /* A file of a deck that is already here asks, in the editor's dialog,
     before the import; the import itself never asks. The answer goes back
     in as `choice`; Cancel, Esc or the window's x opens nothing. A copy
     that is replaced stays in the deck's History. No answer (a caller that
     did not ask) keeps both. `file`: the name of the file `txt` was read
     from. Another copy of the deck here can be merged into it (60g). A
     project's file is asked about in the same way, once for all of it
     (57d binderInFile). Resolves to how many decks were opened. */
  /* `first`: done before what the file holds is opened, and not when the
     answer is Cancel */
  function importDeckTextAsk(txt,file,first){
    /* (a deck of the same name is only seen once the store has answered) */
    if(!filesHere) return filesReady().then(function(){
      return importDeckTextAsk(txt,file,first);});
    flushTextEdits();
    var obj=parseDeckText(txt),np=null,nm='',both=false;
    var list=(obj&&Array.isArray(obj.presentations))?obj.presentations
      :Array.isArray(obj)?obj:(obj&&Array.isArray(obj.slides))?[obj]:null;
    var pr=list&&list.length===1?list[0]:null;
    /* (a folder the desktop app read is not a file: folderImportObj) */
    var pj=list&&!obj.junoviewFolder?binderInFile(list):null;
    if(pj&&pj.differ.length) nm=pj.nm;
    else if(!pj&&pr&&Array.isArray(pr.slides)){
      np=normPres(pr);
      var name=np.name||'imported',here=evrHere(name),clash=!!here;
      if(typeof here==='string'){
        /* (null: a copy that cannot be read, which is not the same) */
        try{here=JSON.parse(here);}catch(e){here=null;}
      }
      if(clash&&!sameDeck(here,np)){
        nm=name;both=!!file&&mfCan(here,np);}
    }
    function take(choice){
      if(first) first();
      return importDeckText(txt,false,choice);
    }
    if(!nm) return Promise.resolve(take());
    function swap(){return take('replace');}
    return new Promise(function(res){
      askYes(Object.assign({title:'\u201c'+nm+'\u201d is already here',
        alt:'Keep both',cancel:'Cancel'},both?{
          what:'Merge brings what changed in the file into your copy. '
            +'Keep both opens the file under a new name.',
          ok:'Merge',okIc:'merge',alt2:'Replace your copy'}:{
          what:'Replace your copy with the file, or keep both and open '
            +'the file under a new name.',
          ok:'Replace your copy',danger:true}),
        function(y){
        if(both&&y===true){
          res(mfOpen(nm,np,folderVersionsOf(obj,pr),file));return;}
        if(y===true||y==='alt2')
          res(evrSwap(pj?pj.differ:[nm],file,swap));
        else if(y==='alt') res(take('keep'));
        else res(0);
      });
    });
  }
  /* the last import opened its deck as a copy under a new name: the deck
     already here keeps the file, so the copy is not bound to it (two decks
     saving to one file would each write over the other) */
  var deckImportCopy=false;
  /* `quiet`: one of many files opened together (60f evrOpen). Nothing is
     said and nothing is shown, and `choice` answers for every presentation
     in the file: 'replace', 'keep' (both), or '' for the one here.
     `how`: normPres's. */
  function importDeckText(txt,silent,choice,quiet,how){
    deckImportCopy=false;
    var obj=parseDeckText(txt);
    /* a .junoview folder, read by the desktop app's server */
    if(obj&&obj.junoviewFolder&&typeof folderImportObj==='function')
      return folderImportObj(obj);
    var list=(obj&&Array.isArray(obj.presentations))
      ?obj.presentations
      :Array.isArray(obj)?obj
      :(obj&&Array.isArray(obj.slides))?[obj]:null;
    if(!list||!list.length){
      if(!silent) toast('That file does not look like a saved presentation');
      return 0;
    }
    var imported=0,dropped=0,first=null,loose=null;
    /* the names the import had to change, and the binders it brought,
       whose members are named as the file named them */
    var renamed={},binders=[];
    /* the versions the file carries, by the name the file gave */
    var hist=(obj&&obj.history&&typeof obj.history==='object'
      &&!Array.isArray(obj.history))?obj.history:null;
    /* A project's file (57d binderInFile), and the names its files take
       here. Where the project here differs: `swap`, it gives way; `skip`,
       it stays, and nothing new comes in from the file. */
    var pj=silent?null:binderInFile(list),odd=!!pj&&pj.differ.length>0,
      swap=odd&&choice==='replace',skip=odd&&!!quiet&&!choice,
      as=pj&&!skip?binderFileAs(pj,list,swap):{},again=false;
    list.forEach(function(pr){
      if(!pr||!Array.isArray(pr.slides)) return;
      var np=normPres(pr,null,how);
      var base=np.name||'imported',nm=as[base]||base,k=1;
      var adopt=function(to){
        if(hist&&Object.prototype.hasOwnProperty.call(hist,base))
          hfAdopt(to,hist[base]);
      };
      if(silent&&(savedByName(nm)||draftGet(nm))){adopt(nm);return;}
      /* A file of a deck that is already here asks. Silently minting
         "talk-2" and showing it would make an old file look as if it had
         replaced the current deck. The choice is to replace, or keep both
         under a new name, asked once, on a file the user chose. */
      var clash=(savedByName(nm)||draftGet(nm));
      /* The same deck is not a new deck. A file of a deck that is already
         here and unchanged opens that deck, with no question and no
         "talk-2". */
      if(clash&&sameDeck(evrHere(nm),np)
         /* (a project whose files had to take other names is not it, and
            the record of one that gives way is replaced too) */
         &&!(np.kind==='binder'&&(swap||(np.members||[]).some(function(m){
           return renamed[m.deck]&&renamed[m.deck]!==m.deck;})))){
        adopt(nm);
        imported++;renamed[base]=nm;
        if(np.kind==='binder') binders.push(nm);
        if(!first) first={name:nm,pres:np,kept:true};
        return;
      }
      if(clash&&quiet&&!choice){adopt(nm);renamed[base]=nm;return;}
      if(skip) return;
      if(clash&&!silent&&(list.length===1||quiet||pj)){
        if(choice==='replace'){
          np.name=nm;
          draftSet(nm,JSON.stringify(np),true);
          if(pres&&pres.name===nm) again=true;
          adopt(nm);
          imported++;first={name:nm,pres:np,kept:true};
          renamed[base]=nm;
          if(np.kind==='binder') binders.push(nm);
          return;
        }
      }
      while(savedByName(nm)||draftGet(nm)){
        k++;nm=base+'-'+k;
      }
      if(nm!==base&&!silent&&list.length===1) deckImportCopy=true;
      np.name=nm;
      adopt(nm);   /* under the name it opens as: "talk-2"'s, not "talk"'s */
      /* the store reports whether it kept the deck, so this cannot lie (in
         memory it always does; a refused IndexedDB write shows on the
         readout) */
      var kept=draftSet(nm,JSON.stringify(np),true);
      if(kept){
        imported++;renamed[base]=nm;
        if(np.kind==='binder') binders.push(nm);
        if(!first) first={name:nm,pres:np,kept:true};
        return;
      }
      /* No room in the browser is not "cannot open". A deck with a few
         pasted pictures can be bigger than localStorage will take, and the
         file, the copy that matters, is in hand all along. A deck that did
         not fit opens from the object in hand, and only the browser copy
         is missing. It is the one that opens even when smaller decks in
         the same file did fit: those are in the library now, while a deck
         that is only in this object would be lost with the next click. A
         file written by Download a copy holds every deck, the current one
         last, which is how the big one comes to be dropped. */
      if(!silent&&!quiet&&!loose){
        loose={name:nm,pres:np,kept:false};imported++;}
      else dropped++;
    });
    if(loose) first=loose;
    /* a file's binder follows the decks it had to rename, and is what
       opens, since the file was the binder */
    binders.forEach(function(b){binderImported(b,renamed);
      /* a project's pictures into this browser's store */
      if(typeof projAbsorb==='function') projAbsorb(b);});
    /* the file on screen gave way (one opened alone is shown below) */
    if(again&&(quiet||binders.length)) presAgain();
    if(!imported){
      if(!silent&&!quiet)
        toast(dropped
          ?'This browser is full. Delete a presentation you no longer need'
          :'No presentations found in that file');
      return 0;
    }
    if(silent||quiet){renderPresTabs();return imported;}
    if(binders.length){
      projOpenOn(binders[binders.length-1]);
      /* all of it goes where new files are kept, not only the one shown */
      deckHomesOwe();
      toast('Opened the project “'+binders[binders.length-1]+'”'
        +(dropped?'. '+dropped+' did not fit in this browser':''),5000);
      return imported;
    }
    if(first.kept){
      lsSet(PFX+'last',first.name,true);
      loadPresentation(first.name);
    } else loadPresentationObj(first.pres);
    /* (what was selected was in the file on screen before this one) */
    cur=0;activePane=-1;selAnnot=null;selSet=[];
    /* openDeck is what puts a deck on the open list (its tab) and in
       Recent. A file opened with the editor already up skips it, so its
       tab showed only while it was the deck on screen and went the moment
       you switched away -- with no tab to come back by. */
    if((!deckEl.hidden||isViewPres(pres))
       &&typeof notePresentationOpen==='function')
      notePresentationOpen(pres.name);
    /* a collection and a saved view have pages of their own, and no slides
       to edit */
    var wasHidden=deckEl.hidden,paged=isColPres(pres)||isViewPres(pres);
    if(isColPres(pres)) openCollection(pres.name);
    else if(paged) openCustomView();
    /* picked from the launcher: go straight into the editor — the whole
       point of opening a file is to get back to the presentation in it */
    /* ...where openDeck has already drawn the strip and the slide
       (setUIMode) and named it in the URL: a refresh after it built
       both a second time, 170-610 ms at 4x on Create slides and every
       File > Open (critic #1b). An editor already open is drawn here. */
    else if(wasHidden) openDeck('edit');
    status();
    if(!wasHidden&&!paged) refresh();
    /* ...and the keyboard goes to it, as openDeck hands it over: File >
       Open a presentation closed its dialog before the file was chosen,
       so with the editor already up the keyboard was left on the page */
    if(!wasHidden&&!paged&&mode==='edit') deckFocusTake();
    toast('Opened “'+first.name+'”'
      +(imported>1?' and '+(imported-1)+' other file'
        +(imported>2?'s':''):'')
      +(dropped?'. '+dropped+' did not fit in this browser':''),6000);
    if(!dropped) viewNbSay();
    return imported;
  }
  window.SemDeckImport=importDeckText;       /* browser-verification hook */
  window.SemDeckAsk=askText;
  window.SemDeckImportAsk=importDeckTextAsk;
  window.SemDeckFileHtml=function(){return junoviewFileHtml();};
  /* ---- A saved file hands its presentation over ----
     The other end of a saved file's Open in Junoview (saved-file.js). The
     file opens this page at #junoview-handoff and waits. Once the draft
     store has answered (a deck of the same name kept here is only visible
     after it has, and the replace-or-keep question depends on seeing it)
     this tab says it is ready and the file posts its deck. The deck is
     taken only from the window that opened this one, only once, and only
     after one question, because any web page could open Junoview this way:
     the click that opens a presentation must always be the person's. After
     that it is File > Open's importer, question included, and the deck is
     bound to the file's name, and to the file itself when it sits in the
     folder Junoview already saves into. A page cannot be handed a file it
     did not pick, so otherwise the first Save asks where, and the toast
     says to pick the same file. A project whose page is on a website asks
     nothing, as none of it is kept (60h wlHanded). */
  var handoffTaken=false;
  function handoffBoot(){
    if(!/^#junoview-handoff/.test(String(location.hash||''))) return;
    try{history.replaceState(null,'',location.pathname+location.search);}
    catch(e){}
    var src=window.opener;
    if(!src){
      toast('Nothing to open. Drop the file again',9000);
      return;
    }
    window.addEventListener('message',function(e){
      if(handoffTaken||e.source!==src) return;
      var d=e.data||{};
      if(d.junoview!=='deck'||typeof d.text!=='string') return;
      handoffTaken=true;
      handoffOpen(d,function(word){
        try{src.postMessage({junoview:word},'*');}catch(err){}
      },e.origin);
    });
    handoffReady(src,0);
  }
  /* "ready" waits for the draft store, up to eight seconds */
  function handoffReady(src,n){
    if(APP.draftsPending&&APP.draftsPending()&&n<80){
      setTimeout(function(){handoffReady(src,n+1);},100);
      return;
    }
    /* `reads`: the newest form of a file this Junoview opens (2, each
       picture written once). A file of that form hands itself only to a
       Junoview that says so, because an older one would refuse the file
       and the file's page would not know why (saved-file.js). */
    try{src.postMessage({junoview:'ready',reads:2},'*');}catch(e){}
  }
  function handoffOpen(d,reply,from){
    var f=wlFound(d.text);
    if(!f){
      reply('declined');
      toast('That file holds no presentation Junoview can read',8000);
      return;
    }
    /* a project on a website: to look at, and none of it is kept */
    var seen=wlHanded(d.path,from,f);
    if(seen){
      seen.then(function(){reply('opened');},function(e){
        reply('declined');
        askTell({title:'That did not open',what:e.message});});
      return;
    }
    var file=String(d.file||'').replace(/[\\/]/g,'').slice(0,160);
    askYes({title:'Open \u201c'+f.name+'\u201d?',
      what:f.what+', from '+(file||'a saved presentation file')
        +'. If you did not just press Open in Junoview, choose Cancel.',
      ok:'Open it',cancel:'Cancel'},function(y){
      if(y!==true){reply('declined');return;}
      Promise.resolve(importDeckTextAsk(d.text,file)).then(function(got){
        if(!got){reply('declined');return;}
        /* (a project's file is no one presentation's: folderTextIs) */
        if(f.one&&!isBinderPres(f.deck))
          handoffBind(file,String(d.path||''),f.deck).then(viewNbSay);
        reply('opened');
      }).catch(function(e){
        reply('declined');
        toast(deckOpenFail(file||'',e),9000);
      });
    });
  }
  /* the name of the folder a file: address is in */
  function handoffFolder(path){
    var p=String(path||'').split('?')[0].split('#')[0];
    try{p=decodeURIComponent(p);}catch(e){}
    var parts=p.split(/[\\/]/).filter(Boolean);
    return parts.length>1?parts[parts.length-2]:'';
  }
  /* The file a handed-over presentation came from. Its page can hand over
     the presentation, not the file, so the file is found again where it
     can be: the one this presentation was bound to, or the one of that
     name in the default folder. It must hold just what was handed over,
     since another folder can have the same name. Found, it is what Save
     writes; not found, the presentation gets a file of its own. Looked for
     as it opens, without a question, and again by the first save that may
     read the folder (folderFile). */
  var fileCame=null;   /* {name, file, had: a handle, deck, at} */
  function fileCameTake(nm){
    var c=fileCame;
    if(!c||c.name!==nm) return Promise.resolve(null);
    function holds(h){
      if(!h) return null;
      return permReadOK(h).then(function(ok){
        return ok?h.getFile().then(function(f){return f.text();}):'';
      }).then(function(t){
        return fileDeckOf(nm,t).then(function(x){
          if(!x||!sameDeck(c.deck,x.d)) return null;
          fileCame=null;
          bindFileOf(nm,h);
          return fileNoted(nm,h,t,c.at).then(function(){return h;});
        });
      }).catch(function(){return null;});
    }
    return Promise.resolve(holds(c.had)).then(function(h){
      if(h||!deckDir) return h;
      return permReadOK(deckDir).then(function(ok){
        return ok?deckDir.getFileHandle(c.file):null;
      }).then(holds).catch(function(){return null;});
    });
  }
  function handoffBind(file,path,one){
    if(!pres||!file) return Promise.resolve();
    var dir=handoffFolder(path),was=pres.name;
    /* a file whose deck was kept beside one of the same name ("keep
       both") is not the file of the deck on screen */
    var same=(was===String(one&&one.name||''));
    var stem=fileStem(file),had=fileHandles[was]||null,at=Date.now();
    /* the file it had is let go first: a rename would move that one */
    fileForget(was);
    /* the file's name is the deck's name, when it is free */
    if(same&&stem&&stem!==was&&!savedByName(stem)&&!draftGet(stem))
      renamePresentation(stem);
    var nm=pres.name;
    bindFile(nm,null);
    fileCame=same?{name:nm,file:file,had:had,at:at,
      deck:Object.assign({},one,{name:nm})}:null;
    return fileCameTake(nm).then(function(h){
      if(!pres||pres.name!==nm) return;
      if(h){
        setTarget('file');
        toast('Opened. Saves to '+(dir?dir+'/':'')+(h.name||file),8000);
        return;
      }
      if(deckDir){
        /* the folder Junoview saves into mints this deck's file there */
        setTarget('file');
        return deckFileFree(deckDir,nm,deckFileName(nm)).then(function(fn){
          if(same&&dir&&dir===deckDirName&&file===fn)
            toast('Opened. Saves to '+dir+'/'+file,8000);
          else
            toast('Opened from '+file+'. It saves into your '+deckDirName
              +' folder as '+fn,12000);
        });
      }
      fileName=file;
      if(canPickFile){
        setTarget('file');
        toast('Opened. The first Save asks where to keep the file',9000);
      } else {
        setTarget('browser');
        toast('Opened. Kept only in this browser. File › Download a copy saves '
          +'a file',10000);
      }
    });
  }
  /* ---- Opening a .junoview file ----
     Where the File System Access API exists we ask for a real handle, so
     Save writes straight back to the file that was opened. Where it does
     not (Firefox, Safari) an <input type=file> gives contents but no
     handle, so nothing can write back to it. The target is then set to "on
     this computer" and the first Save asks once where to put it. */
  /* A file of several decks is a bundle from before a file held one. Its
     decks go into the library, nothing binds to it, and the toast says
     where each one saves from now on. */
  function bundleOpened(n,name){
    if(n<2) return false;
    if(saveTarget==='file'&&!fileHandle) fileWaits='pick';
    status();renderTargetBtn();renderSaveBtn();
    toast(n+' presentations opened',6000);
    return true;
  }
  /* Opens several files at once. The picker takes many and each file is
     opened in turn: its deck lands, and a single-deck file binds to the
     deck it opened, as one file always did. The last one is on screen. */
  function openDeckHandles(hs){
    var opened=0,last='';
    return hs.reduce(function(chain,h){
      return chain.then(function(){
        return h.getFile().then(function(f){
          if(evrIsZip(f.name)) return evrOpen(f);
          return f.text().then(function(txt){
            var n=fileDeckCount(txt);
            /* a folder's group file holds the folder, not a presentation,
               so nothing is renamed after it or bound to it */
            var fold=typeof folderTextIs==='function'&&folderTextIs(txt);
            return importDeckTextAsk(txt,f.name).then(function(got){
              if(got&&!fold) landed(n,f,h,txt);});
          });
        });
      });
    },Promise.resolve()).then(function(){
      if(opened>1)
        toast('Opened '+opened+' files',5000);
      else if(opened&&last)
        toast('Opened. Saves to '+last);
      if(opened) viewNbSay();
    });
    /* what landing one file does, once its question (if it had one) is
       answered */
    function landed(n,f,h,txt){
            opened++;
            if(bundleOpened(n,f.name||'')) return;
            if(deckImportCopy){importCopySay();return;}
            /* the handle is what makes Save write back to this very file.
               It is bound to the deck it opened, under HKEY and not
               'deckFile', so the next visit remembers it. */
            bindFile(pres.name,h);
            if(!fileName) fileName=f.name||'';
            /* the file's name is the deck's name through this path too (the
               picked and dropped file already do this; the opened one kept
               whatever name was inside) */
            followFileName();
            fileNoted(pres.name,h,txt);
            setTarget('file');
            last=fileName;
    }
  }
  /* a dropped file with a handle goes through the same path */
  APP.deckOpenHandles=openDeckHandles;
  function importCopySay(){
    toast('Opened a copy, \u201c'+pres.name+'\u201d, kept in this browser',
      7000);
  }
  function openDeckFile(){
    if(window.showOpenFilePicker){
      window.showOpenFilePicker({
        types:[{description:'Junoview presentation',
          accept:{'text/html':['.html','.junoview'],
            'application/json':['.json'],'application/zip':['.zip']}}],
        multiple:true
      }).then(function(hs){
        if(!hs||!hs.length) return;
        return openDeckHandles(hs);
      }).catch(function(e){
        /* a cancelled picker is silent; anything else is reported, so a
           file that would not open gives a reason */
        if(e&&e.name==='AbortError') return;
        toast(deckOpenFail('',e),9000);
      });
      return;
    }
    var fi=document.getElementById('deckfile');
    if(fi) fi.click();
  }
  (function(){
    var fi=document.getElementById('deckfile');
    if(!fi) return;
    fi.addEventListener('change',function(){
      var files=Array.prototype.slice.call(this.files||[]);
      this.value='';
      /* several at once, one after the other */
      files.reduce(function(chain,f){
        return chain.then(function(){return openDeckInputFile(f);});
      },Promise.resolve());
    });
    function openDeckInputFile(f){
      var nm=f.name||'';
      if(evrIsZip(nm)) return evrOpen(f);
      return f.text().then(function(txt){
        var n=fileDeckCount(txt);
        var fold=typeof folderTextIs==='function'&&folderTextIs(txt);
        return importDeckTextAsk(txt,nm).then(function(got){
          if(got&&!fold){landedInput(n,nm);viewNbSay();}});
      }).catch(function(e){toast(deckOpenFail(nm,e),9000);});
    }
    /* the input path's landing, after any question */
    function landedInput(n,nm){
        if(bundleOpened(n,nm)) return;
        if(deckImportCopy){importCopySay();return;}
        /* An <input> gives no handle, so we cannot write back to the file
           itself, but the destination is still "a file on your computer"
           and the first Save asks where once. It is bound to the deck it
           opened, and the deck takes the file's name as a picked file
           does. */
        bindFile(pres.name,null);
        fileName=nm;
        followFileName();
        /* ...and it can only ask where if this browser has a save picker.
           Without one, pickSaveFile resolves null, so every Save and
           autosave would do nothing and say nothing. This path is also
           Chrome's "+ New > Open a .junoview file", where the picker exists
           and the promise above holds. */
        if(canPickFile){
          setTarget('file');
          toast('Opened. Save keeps a file on your computer');
        } else {
          setTarget('browser');
          toast('Opened. Kept only in this browser. File › Download a copy saves a file');
        }
    }
  })();
  menuAction('#mi-discard',function(){
    /* Discard goes back to the saved copy. A deck kept in a file is
       re-read from it. A deck with no saved copy asks before it is
       replaced with the notebook's own deck. */
    var nm=pres.name||'untitled',said=deckShownName(nm);
    /* kept in this browser, the version the last Save took: an autosave
       writes the same copy, and is no Save */
    var sp=saveTarget==='browser'?deckMeta(nm).savedSnap:null;
    /* Discard asks every time, and says what it goes back to. There is
       nothing to ask about when nothing has changed. */
    if(saveKind==='manual'||(source==='saved'&&!sp)){
      toast('Nothing to discard');
      return;
    }
    if(saveTarget==='file'&&fileHandle&&fileHandle.getFile){
      askYes({title:'Discard your changes to “'+said+'”?',
        what:'The file goes back to the copy saved in '+(fileName||'its file')
          +'. Everything changed since then is lost.',
        ok:'Discard changes',cancel:'Keep editing',danger:true},
        function(y){if(y===true) discardFromFile(nm);});
      return;
    }
    if(sp){
      var at=deckMeta(nm).saved;
      flushTextEdits();
      snapRead(sp).then(function(then){
        if(!pres||pres.name!==nm) return;
        if(!then||!Array.isArray(then.slides)){
          toast('That save is gone. History has the versions still kept');
          return;
        }
        if(sameDeck(JSON.stringify(Object.assign({},then,{name:nm})),pres)){
          toast('Nothing to discard');return;}
        askYes({title:'Discard your changes to “'+said+'”?',
          what:'The file goes back to how it was at the last save'
            +(at&&typeof histWhen==='function'?' ('+histWhen(at)+')':'')
            +'. Everything changed since then is lost.',
          ok:'Discard changes',cancel:'Keep editing',danger:true},
          function(y){
            if(y!==true||!pres||pres.name!==nm) return;
            histRestoreDeck(then,sp);
            toast('Changes discarded. Ctrl+Z brings them back');
          });
      });
      return;
    }
    if(!savedByName(nm)){
      askYes({title:'Discard “'+said+'”?',
        what:'There is no saved copy to go back to, so discarding deletes the '
          +'file from this browser.',
        ok:'Discard',cancel:'Keep editing',danger:true},function(y){
        if(y===true) discardNow(nm);});
      return;
    }
    askYes({title:'Discard your changes to “'+said+'”?',
      what:'The file goes back to the last save. Everything changed since then is lost.',
      ok:'Discard changes',cancel:'Keep editing',danger:true},
      function(y){
        if(y!==true) return;
        discardNow(nm);
        toast('Changes to “'+said+'” discarded');
      });
  });
  /* a deck kept in a file is re-read from it */
  function discardFromFile(nm){
    var h=fileHandle,fn=fileName||'the file';
    if(!h||!h.getFile) return;
    /* nothing typed is written after */
    if(typeof jnShut==='function') jnShut();
    flushTextEdits();flushDraftWrite();
    fileReadBack(nm,h).then(function(ok){
      if(!ok){toast('Could not read '+fn);return;}
      if(!pres||pres.name!==nm) return;
      loadPresentation(nm);source='saved';
      cur=0;activePane=-1;status();refresh();
      toast('Back to \u201c'+deckShownName(nm)+'\u201d as saved in '+fn);
    });
  }
  /* Close without saving: the deck on screen loses what it has not saved
     and opens next time as its file, its project or its notebook last had
     it. One that nothing else holds is gone (closeGuard says so). The
     presentation in hand goes with its draft: Home would list it, and
     open it, as it was with its changes. */
  function closeDropChanges(){
    var nm=pres&&pres.name;
    if(!nm) return Promise.resolve();
    cancelDraftWrite();cancelAutosave();
    var h=saveTarget==='file'?fileHandles[nm]:null;
    if(h) return fileReadBack(nm,h).then(function(ok){
      if(!ok){
        /* (once the editor has closed, which would hide it) */
        setTimeout(function(){
          toast('\u201c'+deckShownName(nm)+'\u201d keeps its changes in this '
            +'browser: '+(h.name||'its file')+' could not be read',9000);},0);
        return;
      }
      editsThisVisit=false;
      if(pres&&pres.name===nm){loadPresentation(nm);source='saved';}
    });
    draftDel(nm);
    delete editedDecks[nm];
    editsThisVisit=false;
    /* (a guide's practice file is put away as its tab closes) */
    if(typeof gdScratchIs==='function'&&gdScratchIs(nm))
      return Promise.resolve();
    if(savedByName(nm)) loadPresentation(nm); else deckNone();
    return Promise.resolve();
  }
  /* No file in hand: what the editor holds once the one it held is gone,
     an empty presentation in no store and on no list */
  function deckNone(){
    cancelDraftWrite();
    pres=defaultPres();
    if(typeof binderFreeName==='function') pres.name=binderFreeName(pres.name);
    /* a new pres passes through histReset, as loadPresentation's does: the
       undo history and the custom types were the other file's, and a hidden
       editor resumes rather than reopens, so nothing else clears them */
    source='auto';histReset();
    cur=0;activePane=-1;
  }
  function discardNow(nm){
    /* what a note open is writing goes too, and a write still pending would
       resurrect what is discarded */
    if(typeof jnShut==='function') jnShut();
    cancelDraftWrite();
    draftDel(nm);
    loadPresentation(pres.name);
    cur=0;activePane=-1;
    status();
    refresh();
  }
  /* One project save, shared by rename and delete. It uses embedAssets,
     not the lean list: `projectPres` can never carry `emb` (normPres
     absorbs it into the session store), so posting it raw would strip
     every embedded figure out of junoview_project.json and the file would
     stop being self-contained. */
  /* ---- A rename and a delete honour the revision too ----
     The whole project list is posted with `rev`, so a second window
     creating a deck while this one writes is detected instead of erased,
     and errors are not swallowed. This tab's projectRev is updated so the
     next autosave does not pay for a needless 409 round trip. `change`
     says what the write was for, so a conflict can re-apply the same
     intent to the list the other window wrote rather than losing it:
     {drop:name}, {from:old,to:new} or {copy:file,was:sum} (projCopyOf). */
  function projectApply(list,change){
    if(!change||!Array.isArray(list)) return null;
    if(change.copy)
      return list.map(function(p){
        return p&&p.name===change.copy.name
          &&textSum(JSON.stringify(projBare(p)))===change.was?change.copy:p;});
    if(change.drop!=null)
      return list.filter(function(p){return !p||p.name!==change.drop;});
    if(change.from!=null)
      return list.map(function(p){
        if(p&&p.name===change.from) p.name=change.to;
        return p;});
    return null;
  }
  /* One write at a time, as an autosave has it (projSaving): two at one
     revision would refuse each other. What is asked for while one is out
     goes together in the next, so a project's files deleted together are
     one write. */
  var projAsks=null;
  function saveProject(change){
    if(APP.mode!=='app') return Promise.resolve(false);
    if(!projAsks){
      var all={list:[],p:null};
      projAsks=all;
      all.p=Promise.resolve().then(function go(){
        if(projSaving) return projSaving.then(go,go);
        projAsks=null;
        return projectWrite(all.list);
      });
    }
    projAsks.list.push(change);
    return projAsks.p;
  }
  function projectWrite(changes){
    /* shallow copies carry the copies: projectPres stays lean, and
       nothing in it needed a deep copy to be read */
    var list=projectPres.map(shallowDeck);
    /* a copy that follows its file takes its own figures along: the
       server keeps every other file's */
    var whole=embedAssets(!changes.every(function(c){return c.copy;})?list
      :list.filter(function(p){return changes.some(function(c){
        return c.copy.name===p.name;});}),{project:1});
    var sentGen=deckGen;
    function again(){changes.forEach(saveProject);}
    /* this browser's other windows know of it: not a change to keep beside
       their own (projNew) */
    function told(){
      if(typeof winPost==='function') changes.forEach(function(c){
        var nm=c.to||(c.copy&&c.copy.name);
        if(nm) winPost({t:'saved',name:nm,rev:projectRev,json:''});});
    }
    var op=APP.api('/api/save',
      {presentations:list,rev:projectRev})
      .then(function(j){
        if(j&&typeof j.rev==='number') projectRev=j.rev;
        if(embLoaded) whole.forEach(function(p){embNoteHeld(p,sentGen);});
        projLanded();told();
        return true;
      }).catch(function(e){
        if(!(e&&e.status===409&&e.data&&Array.isArray(e.data.presentations))){
          projFailed(e,true,again);
          return false;
        }
        var rev=projectRev;
        projectRev=e.data.rev;
        /* their list, with this window's rename or delete re-applied. It
           is what this window writes from now on: with its own older
           copies kept, the next save, whose revision is current, would put
           them over what the other window wrote. */
        var merged=changes.reduce(function(list,change){
          return projectApply(list,change);},e.data.presentations);
        if(!merged) return false;
        var at=e.data.changed||{};
        changes.forEach(function(change){
          if(change.to) at[change.to]=at[change.from];});
        projMeet(e.data,merged,rev,{});
        return APP.api('/api/save',{presentations:merged,rev:projectRev})
          .then(function(j2){
            if(j2&&typeof j2.rev==='number') projectRev=j2.rev;
            projLanded();told();
            return true;
          }).catch(function(e2){
            projFailed(e2,true,again);
            return false;});
      });
    projWriting(op);
    return op;
  }
  /* ---- The copy beside the notebooks of a file kept in a folder ----
     The app writes a new file beside the notebooks. Kept in a folder it is
     saved there from then on, and the first copy is what another browser
     shows, so it follows each save. One changed somewhere else is left:
     `copy`, on the file's record, is what it held when this browser last
     wrote it. */
  function projBare(p){
    var c=normPres(deep(p));delete c.name;delete c.origin;return c;
  }
  function projCopyOf(p){
    if(APP.mode!=='app'||!p||!savedDeck(projectPres,p.name)) return;
    (window.requestIdleCallback||function(f){return setTimeout(f,0);})(
      function(){
        var had=savedDeck(projectPres,p.name);
        if(!had) return;
        var mine=projBare(p),theirs=projBare(had),
          sum=textSum(JSON.stringify(mine)),was=textSum(JSON.stringify(theirs));
        if(sum===was||(deckMeta(p.name).copy!==was&&!projAdds(theirs,mine)))
          return;
        mine.name=p.name;
        projectPres=projectPres.map(function(q){return q===had?mine:q;});
        saveProject({copy:mine,was:was}).then(function(ok){
          if(ok&&projectPres.indexOf(mine)>=0)
            deckMetaSet(mine.name,{copy:sum});});
      },{timeout:4000});
  }
  /* one delete, callable for any presentation: the File menu and the rail
     rows' bins both land here */
  /* `shown`: the name the toast says, when that is not the one kept
     (a binder's file is kept as "<binder> - <name>") */
  function deletePresByName(nm,shown){
    /* a deck made from a collection that is going keeps working, unlinked.
       Asked while the collection is still here to ask, and said in the
       toast below. */
    var unlinked=cpsDeleted(nm);
    if(pres&&nm===pres.name) cancelDraftWrite();
    draftDel(nm);
    /* the handle to its file goes too; the file itself stays */
    delete fileHandles[nm];
    /* or a new one of this name made in another window would be written
       over the file this one leaves behind */
    if(typeof winPost==='function'){
      winPost({t:'file',name:nm,h:null});winPost({t:'gone',name:nm});}
    delete fileOwed[nm];
    idbDel(HKEYD+nm).catch(function(){});
    histDrop(nm);
    if(typeof forgetRememberedPresentation==='function')
      forgetRememberedPresentation(nm);
    /* embedded-in-a-notebook presentations come back on reload — say so,
       whichever door the delete came through */
    var raw=savedRawByName(nm);   /* listed as "name (notebook)", maybe */
    var wasEmbedded=nbPres.some(function(p){return p===raw||p.name===nm;});
    projectPres=projectPres.filter(function(p){return p.name!==nm;});
    nbPres=nbPres.filter(function(p){return p!==raw&&p.name!==nm;});
    saveProject({drop:nm});
    if(nm===pres.name) deckNext(); else renderPresTabs();
    /* an undo that takes a deck or a collection back says so its own way
       ('' for nothing at all) */
    var said=(typeof cpsDeleteSaid==='function')?cpsDeleteSaid(nm):null;
    if(typeof said==='string'){if(said) toast(said,7000);return;}
    toast((wasEmbedded
      ?('Deleted “'+(shown||nm)+'” from this browser. Its notebook has a '
        +'copy, which shows again when the notebook is opened')
      :('Deleted “'+(shown||nm)+'”'))+unlinked,unlinked?7000:0);
  }
  /* The file on screen deleted: the last of the tabs still open comes
     forward, or the editor closes. A file nobody opened is neither shown
     nor put first among the recent, and a project's record is never held
     as a presentation. Behind Home, and under a page of a project, nothing
     is opened at all. */
  function deckNext(){
    var was=pres.name;
    deckNone();
    if(binderCtx&&binderCtx.under===was) binderCtx.under=pres.name;
    status();
    if(deckEl.hidden){renderPresTabs();return;}
    if(histOnFiles()){refresh();return;}
    var next=openPresentationNames().filter(function(x){
      return !/^(view|collection)$/.test((presFacts(x)||{}).kind||'');}).pop();
    if(next) choosePresentation(next); else closeDeck();
  }
  (function(){
    var b=$('#pr-newbtn'),m=$('#pr-newmenu');
    if(!b||!m) return;
    b.addEventListener('click',function(e){
      e.stopPropagation();
      m.hidden=!m.hidden;
      b.setAttribute('aria-expanded',(!m.hidden).toString());
    });
    $$('.pr-mi',m).forEach(function(mi){
      mi.addEventListener('click',function(e){
        e.stopPropagation();
        m.hidden=true;b.setAttribute('aria-expanded','false');
        var real=$('#'+mi.dataset.for);
        if(real) real.click();
      });
    });
    function shut(){m.hidden=true;b.setAttribute('aria-expanded','false');}
    document.addEventListener('click',function(e){
      if(!m.hidden&&!m.contains(e.target)&&e.target!==b) shut();
    });
    /* (and a press that stops its click, 45-images pressLate) */
    pressOffAdd(function(){return m.hidden?null:m;},
      function(t){return m.contains(t)||b.contains(t);},shut);
  })();
  window.SemDeckDelete=deletePresByName;   /* rail rows + tests */
  /* ---- One rename, for every entry point ----
     There are three (the title bar, File > Rename..., and the rail), and
     all go through this one implementation. A rename moves the work, not
     just the label: the browser draft, the project entry, and the folder
     the presentation was filed in. */
  /* the project file keeps a deck's figure and clip copies under its
     NAME (server state._keep_embedded), so a rename's save has to carry
     them itself -- and cannot while they have not been fetched (the lean
     boot, 10-decks.js embEnsure). Refused rather than written without
     them: the new name would hold no copy at all. */
  function renameNeedsCopies(){
    if(embEnsure()) return false;
    toast('Not renamed: figures are still loading. Try again in a moment',7000);
    return true;
  }
  function renamePresentation(nm,quiet){
    nm=String(nm||'').trim();
    var old=pres&&pres.name;
    if(!nm||!old||nm===old) return false;
    if(renameNeedsCopies()) return false;
    var taken=allSaved().map(function(p){return p.name;})
      .concat(draftNames());
    if(taken.indexOf(nm)>=0||draftUnread(nm)){
      toast('“'+nm+'” is taken. Pick another name');
      return false;
    }
    /* a guide's practice slide goes before the name changes */
    if(typeof gdLeaving==='function') gdLeaving();
    /* the draft moves with the name, rather than being deleted under the
       old one and re-created under the new one on the next save */
    flushTextEdits();
    flushDraftWrite();   /* migrate the current state, not a stale draft */
    var kept=partOwnKeep(pres);
    /* Rename itself is an unsaved edit, even when this deck had no draft
       before. Put the complete current state under the new key now; the
       debounced markDirty below is redundancy, not the only copy. */
    var moved=deep(pres);moved.name=nm;
    /* The draft store keeps it whatever its size, so the old key is only
       dropped once the new one holds the deck. Dropping it on faith would
       leave a deck too big for localStorage nowhere but in memory. */
    if(!draftSet(nm,JSON.stringify(moved),true)){
      toast('Could not rename. The name is still “'+old+'”',9000);
      if(kept) delete pres.ownName;
      return false;
    }
    draftDel(old);
    /* the folder rides on the presentation object itself (p.folder), so
       it needs no separate move — but the SAVED copies are matched by
       name and do */
    projectPres.forEach(function(p){if(p.name===old) p.name=nm;});
    nbPres.forEach(function(p){if(p.name===old) p.name=nm;});
    /* Queued behind any Save already in flight. Snapshot JSON can keep
       its historical name because restore deliberately preserves `nm`. */
    histRename(old,nm);
    if(typeof rehRenamed==='function') rehRenamed(old,nm);
    pres.name=nm;
    if(typeof renameRememberedPresentation==='function')
      renameRememberedPresentation(old,nm);
    /* every talk showing it and every deck made from it follows the name,
       before the rename's project write, which carries the closed ones
       changed in place (closedDeckEdit) */
    partRenamed(old,nm);
    cpsRenamed(old,nm);
    binderRenamed(old,nm);
    saveProject({from:old,to:nm});
    fileRename(old,nm);
    markDirty();status();renderPresTabs();renderPresRow();
    /* a talk of parts heads its own slides, and names their sheet tab,
       with its name */
    if(!deckEl.hidden) renderFilm();
    if(!quiet) toast('Renamed to “'+(typeof deckShownName==='function'
      ?deckShownName(nm):nm)+'”');
    return true;
  }
  /* ---- Renaming a deck that is not on screen ----
     The library lists every saved presentation, so its rename cannot be
     the one above, which moves `pres`. The deck on screen still goes
     through that one, because only it can carry the unflushed edits, the
     dirty mark and the title bar. Everything else is the same moves
     without them: the draft, the project entries, the history, the
     remembered name and the file binding. */
  function renamePresByName(old,nm,quiet){
    old=String(old||'');nm=String(nm||'').trim();
    if(!old||!nm||nm===old) return false;
    if(pres&&pres.name===old) return renamePresentation(nm,quiet);
    if(renameNeedsCopies()) return false;
    var taken=allSaved().map(function(p){return p.name;})
      .concat(draftNames());
    if(taken.indexOf(nm)>=0||draftUnread(nm)){
      toast('“'+nm+'” is taken. Pick another name');
      return false;
    }
    var raw=draftGet(old);
    if(raw){
      var moved;
      try{moved=JSON.parse(raw);}catch(e){moved=null;}
      if(moved){partOwnKeep(moved);moved.name=nm;raw=JSON.stringify(moved);}
      if(!draftSet(nm,raw,true)){
        toast('Could not rename. The name is still “'+old+'”',9000);
        return false;
      }
      draftDel(old);
    }
    nbAdopt(old);
    projectPres.forEach(function(p){
      if(p.name===old){partOwnKeep(p);p.name=nm;}});
    nbPres.forEach(function(p){if(p.name===old){partOwnKeep(p);p.name=nm;}});
    histRename(old,nm);
    if(typeof rehRenamed==='function') rehRenamed(old,nm);
    if(typeof renameRememberedPresentation==='function')
      renameRememberedPresentation(old,nm);
    if(typeof renameOpenPresentation==='function')
      renameOpenPresentation(old,nm);
    partRenamed(old,nm);
    cpsRenamed(old,nm);
    binderRenamed(old,nm);
    /* what it owes its file goes with it */
    if(fileOwed[old]!=null){fileOwed[nm]=fileOwed[old];delete fileOwed[old];}
    saveProject({from:old,to:nm});
    fileRename(old,nm);
    status();renderPresTabs();renderPresRow();
    if(!quiet) toast('Renamed \u201c'+old+'\u201d to \u201c'+nm+'\u201d');
    return true;
  }
  window.SemDeckRename=renamePresByName;   /* library rows + tests */
  /* askText's `check` for a new name for the file `old`: a name another
     file has is said in the question, which keeps what was typed */
  function renameCheck(old){
    return function(v){
      v=String(v||'').trim();
      return v&&v!==old&&(savedByName(v)||draftGet(v)||draftUnread(v))
        ?'There is already a file called “'+v+'”':'';};
  }
  /* ---- The file follows the name ----
     In the default folder the file is Junoview's own, so it is renamed
     outright: the new name is written and the old file removed. A file
     picked elsewhere is moved where the browser can move a file. Where it
     cannot, the old file keeps being written and a toast says which click
     renames it.
     The deck renamed is not always the one on screen: the library renames
     any deck (renamePresByName). So everything below works from the
     renamed deck's own handle and name, and the on-screen deck's file
     state (fileHandle, fileName, fileWaits, the binding the next visit
     reopens) is touched only when it is that deck. Otherwise two decks
     would end up saving into one file, each write destroying the
     other's. */
  /* A deck lets go of the file it was bound to, which stays as it is on
     disk. A binder's file saved as its own file leaves the binder's
     folder (whose copy the folder takes away), and renaming it would move
     that copy within the folder. */
  function fileForget(nm){
    if(fileHandles[nm]===undefined&&fileFor!==nm) return;
    delete fileHandles[nm];
    delete fileOwed[nm];
    idbDel(HKEYD+nm).catch(function(){});
    if(lsGet(HNKEY)===nm){idbDel(HKEY).catch(function(){});lsDel(HNKEY);}
    deckMetaSet(nm,{file:null});
    if(fileFor===nm){fileFor='';fileHandle=null;fileName='';}
    if(typeof winPost==='function') winPost({t:'file',name:nm,h:null});
  }
  function fileRename(old,nm){
    var had=(fileHandles[old]!==undefined)||fileFor===old;
    if(!had) return Promise.resolve(false);
    var h=fileHandles[old]||null;
    delete fileHandles[old];fileHandles[nm]=h;
    /* its own key moves with it */
    idbDel(HKEYD+old).catch(function(){});
    if(h) idbPut(HKEYD+nm,h).catch(function(){});
    if(fileFor===old){fileFor=nm;fileHandle=h;fileName=h?(h.name||''):'';}
    /* asked again after every wait: another file may have been opened */
    function mine(){return fileFor===nm||!!(pres&&pres.name===nm);}
    /* the file it has now, for the other windows */
    function tell(){
      if(typeof winPost==='function')
        winPost({t:'file',name:nm,h:fileHandles[nm]||null});}
    tell();
    /* the last binding, which the next visit reopens, only if it was
       this deck's -- it names the handle HKEY holds */
    if(h&&lsGet(HNKEY)===old) lsSet(HNKEY,nm,true);
    if(!h||fileStem(h.name)===nm) return Promise.resolve(false);
    /* A file of a project kept as a folder, or that project, is the
       folder's to name: its next write puts the file under the new name
       and takes the old one away (folderWriteAll, folderSweep), so it is
       neither moved here nor asked about at the next Save */
    if(typeof folderProjOfDeck==='function'&&(folderProjOfDeck(nm)
       ||(typeof folderDiskName==='function'&&folderDiskName(nm))))
      return Promise.resolve(false);
    var oldFile=h.name||'',newName=deckFileName(nm);
    /* the new name makes the same file name (Talk to talk, a-b to a/b):
       the file is already where it would go */
    if(oldFile.toLowerCase()===newName.toLowerCase())
      return Promise.resolve(false);
    /* The old file is let go, not written on. Where the browser cannot move
       a picked file (Chrome cannot) the deck would otherwise keep
       autosaving into the file with the old name. Instead the binding is
       dropped: the old file keeps what it had under its old name, the
       readout says "click Save to choose the file", and the next Save asks
       where to write the new name (an autosave never opens a dialog).
       Junoview's own folder still renames outright. */
    function say(){
      fileHandles[nm]=null;
      if(mine()){fileHandle=null;fileName='';}
      if(lsGet(HNKEY)===nm){idbDel(HKEY).catch(function(){});lsDel(HNKEY);}
      idbDel(HKEYD+nm).catch(function(){});
      deckMetaSet(nm,{file:null});tell();
      if(mine()&&saveTarget==='file') fileWaits='pick';
      renderTargetBtn();renderSaveBtn();status();
      toast('Renamed. The next Save asks where to keep the file',9000);
      return false;
    }
    function moveOrSay(){
      if(typeof h.move!=='function') return say();
      return h.move(newName).then(function(){
        var now=h.name||newName;
        if(mine()) fileName=now;
        deckMetaSet(nm,{file:now});tell();
        renderTargetBtn();renderSaveBtn();status();
        toast('The file is '+now+' now');
        return true;
      }).catch(function(){return say();});
    }
    /* what somebody else has put in the old file is in History before it
       goes: once the versions have moved to the new name (histRename),
       which takes the place of any kept under it */
    var theirs=false;   /* it was, and the message about that stands */
    function oldSeen(){
      return histOps.then(function(){return fileTheirs(nm,h);})
        .then(function(x){theirs=!!x;return fileElsewhere(nm,h);});
    }
    function nowSay(fn){if(!theirs) toast('The file is '+fn+' now');}
    /* another deck's file in the folder is written from that deck into a
       file of its own new name (folderFile binds it to the deck, not to
       the one on screen) */
    function rewriteTheirs(seen){
      var d=presentationByName(nm);
      if(!d) return Promise.resolve(say());
      return (seen||oldSeen()).then(function(){
        fileHandles[nm]=null;
        return folderFile(true,nm);
      }).then(function(h2){
        if(!h2) return say();
        return hfLoad(nm,d).then(function(){
          return h2.createWritable();
        }).then(function(w){
          return Promise.resolve(w.write(junoviewFileHtml(d,h2.name||'')))
            .then(function(){return w.close();});
        }).then(function(){
          deckMetaSet(nm,{saved:Date.now(),home:'file',file:h2.name||''});
          return deckDir.removeEntry(oldFile).catch(function(){})
            .then(function(){nowSay(h2.name||newName);return true;});
        });
      });
    }
    if(!deckDir) return moveOrSay();
    var op=deckDir.getFileHandle(oldFile).then(function(oh){
      return (h.isSameEntry?h.isSameEntry(oh):Promise.resolve(false));
    }).then(function(same){
      if(!same) return moveOrSay();
      return permOK(deckDir).then(function(ok){
        if(!ok) return say();
        if(!mine()) return rewriteTheirs();
        /* ours: write the new file, then drop the old. A save writes the
           deck on screen, so one left meanwhile is written by its name. */
        var seen=oldSeen();
        return seen.then(function(){
          if(!(pres&&pres.name===nm)) return rewriteTheirs(seen);
          bindFile(nm,null);
          return saveToFile(true).then(function(wrote){
            if(!wrote) return false;
            var now=(fileHandles[nm]||{}).name||newName;
            return deckDir.removeEntry(oldFile).catch(function(){})
              .then(function(){nowSay(now);return true;});
          });
        });
      });
    }).catch(function(){return moveOrSay();});
    /* any other save waits for this: written to the old file, it would
       bring that back beside the new one */
    h.__jvMoving=op.then(function(){delete h.__jvMoving;});
    return op;
  }
  menuAction('#mi-del',function(){
    /* in a binder, the file on screen, asked as File control asks */
    if(typeof fdpDeleteHere==='function'&&fdpDeleteHere()) return;
    /* a project's own file, open by itself, leaves the project's list too;
       Undo brings it back on screen */
    var nm=pres.name;
    if(fdpDeleteOwned(nm,function(){
      if(pres.name!==nm&&folderSnap(nm)) choosePresentation(nm);})) return;
    /* the same question the library asks before it deletes */
    askDeleteDeck(nm,function(){deletePresByName(nm);});
  });
  /* the one "delete a presentation" question, shared by the File menu,
     the library and the open list */
  function askDeleteDeck(nm,go){
    /* a project says what goes with it, and asks what becomes of its own
       files */
    var bf=presFacts(nm);
    if(bf&&bf.kind==='binder'){binderAskDelete(nm,bf.own,go);return;}
    /* any other file by its own kind's word */
    var kw=!bf?'presentation':bf.kind==='collection'?'collection'
      :bf.kind==='view'?'custom view'
      :(kindWord(bf.kind)||'presentation');
    var at=deckWhere(nm);
    askYes({title:'Delete \u201c'+deckShownName(nm)+'\u201d?',
      what:(at.kind==='file'?'Its file '+at.text
        +' stays on your computer. ':'')+DEL_UNDO_SAY,
      ok:'Delete '+kw,cancel:'Keep '+kw,danger:true},function(y){
      if(y!==true) return;
      var back=deckHold([nm]);
      go();
      toastAdd('Undo',back,15000);});
  }
  /* ---- Undo for a deletion ----
     What a deleted file needs to come back: itself and its versions (a
     step of File control's Undo, folderUndoPush, 57v), and what goes with
     it that is kept in other places: its pin, its place among the recent
     files, its tab and the slide it was on, its file on disk, its place in
     the project file or in a notebook, and the presentations linked to it
     when it is a collection. A project comes back with its files, its
     pictures and the file it was on. */
  var DEL_UNDO_SAY='Undo, in the message that follows, brings it back.';
  /* `names`: what is about to go, the file or the project first. Gives the
     Undo. `files`: the ids of a project's pictures and other files.
     `freed`: its own files are about to become files of no project. */
  function deckHold(names,files,freed){
    flushTextEdits();
    function kept(k){
      var l=null;
      try{l=JSON.parse(lsGet(k)||'[]');}catch(e){}
      return Array.isArray(l)?l:[];}
    var nm=names[0],f=presFacts(nm)||{},proj=f.kind==='binder',
      up=!deckEl.hidden&&(pres.name===nm||(proj&&binderOn()===nm)),
      recent=kept(PRESENT_RECENT_KEY),pins=pinnedPresentationNames(),
      open=rawOpenNames(),at=openSlideMap(),on=proj?binderAt(nm):'';
    var was=names.map(function(n){
      return {n:n,meta:Object.assign({},deckMeta(n)),at:at[n],
        h:fileHandles[n],owed:!!fileOwed[n],draft:!!draftGet(n),
        kept:!!savedDeck(projectPres,n),
        nb:nbPres.filter(function(p){
          return p===savedRawByName(n)||p.name===n;})};});
    var made=f.kind!=='collection'?[]:cpsDecksOf(nm).map(function(n){
      var d=(pres&&pres.name===n)?pres:loadDraft(n)||savedByName(n);
      return {n:n,col:d&&d.col?deep(d.col):null};});
    folderUndoPush('Delete of \u201c'+deckShownName(nm)+'\u201d',
      names.concat(made.map(function(l){return l.n;})),files);
    var u=folderUndos[folderUndos.length-1];
    u.then=function(x,ren){
      function to(n){return ren[n]||n;}
      /* in the place it had, among what has come since */
      function again(had,now){
        had.forEach(function(n,i){
          if(names.indexOf(n)>=0&&now.indexOf(to(n))<0)
            now.splice(Math.min(i,now.length),0,to(n));});
        return JSON.stringify(now);}
      var own=proj?(binderRec(to(nm))||{members:[]}).members
        .filter(function(m){return m.own;}):[];
      if(freed) own.forEach(function(m){
        /* named for the project again, and not on Home by itself */
        var pre=to(nm)+' - ';
        if(recent.indexOf(m.deck)<0) dropRecentPresentation(m.deck);
        if(m.deck.indexOf(pre)!==0)
          renamePresByName(m.deck,binderFreeName(pre+m.deck),true);});
      lsSet(PRESENT_RECENT_KEY,again(recent,kept(PRESENT_RECENT_KEY)));
      lsSet(PRESENT_PIN_KEY,again(pins,pinnedPresentationNames()));
      ssSet(OPEN_PRES_KEY,again(open,rawOpenNames()));
      was.forEach(function(w){
        var n=to(w.n);
        if(w.h) bindFileOf(n,w.h);
        deckMetaSet(n,w.meta);
        if(w.at!=null) noteOpenSlide(n,w.at);
        if(w.owed) fileOwe(n);
        if(w.kept) projectKeepNew(loadDraft(n));
        if(w.nb.length){
          nbPres=nbPres.concat(w.nb);
          if(!w.draft&&n===w.n) draftDel(n);
        }
      });
      made.forEach(function(l){
        function link(d){
          if(d.col||!l.col) return false;
          d.col=Object.assign(deep(l.col),{name:to(nm)});return true;}
        if(pres&&pres.name===l.n){if(link(pres)) markDirty(true);}
        else closedDeckEdit(l.n,link);});
      if(f.kind==='collection'){
        delete cpsGoneCols[to(nm)];cpsColKept(to(nm));
        cpsToolsSyncFor(to(nm));cpsChipSync();}
      if(on) binderAtSet(to(nm),on);
      if(up) choosePresentation(to(nm));
      renderPresTabs();renderDeckPresentationDrawer();renderPresentationHub();
      if(APP.homeLists) APP.homeLists();
      toast('\u201c'+deckShownName(to(nm))+'\u201d is back');
    };
    return function(){folderUndo(false,u);};
  }

  /* ---- Find and replace ----
     Searches the model, not the rendered page: every text box, list item,
     table, slide title and subtitle on every slide, and its speaker notes,
     whether or not that slide is the one on screen. A browser find only sees
     the one slide that is rendered. A placed notebook card is deliberately
     not searchable: its words belong to the notebook, and rewriting them
     here would put the slide and its source out of step. */
  (function(){
    var pop=$('#find-pop');
    if(!pop) return;
    var qi=$('#find-q'),ri=$('#find-r'),listEl=$('#find-list');
    var cntEl=$('#find-count'),ckCase=$('#find-case'),ckWord=$('#find-word');
    /* Pattern: what is typed is a regular expression, and $1 in Replace
       with is what its first brackets found */
    var ckRx=$('#find-regex'),rxBad=false;
    function rxOn(){return !!(ckRx&&ckRx.checked);}
    var hits=[],at=-1;
    var rgSel=$('#find-range'),rgFrom=$('#find-from'),rgTo=$('#find-to');
    /* the slides it looks in: all of them, the presentation the slide on
       screen is in (its run), or a span you type */
    function inRange(si){
      var v=rgSel?rgSel.value:'all';
      if(v==='here'){
        var r=null;
        sectionRuns().forEach(function(x){
          if(cur>=x.at&&cur<x.at+x.n) r=x;});
        return !r||(si>=r.at&&si<r.at+r.n);
      }
      if(v==='span'){
        var a=parseInt(rgFrom.value,10)||1,b=parseInt(rgTo.value,10)
          ||(pres.slides||[]).length;
        if(a>b){var t=a;a=b;b=t;}
        return si>=a-1&&si<=b-1;
      }
      return true;
    }
    function rangeSync(){
      var sp=$('#find-span'),v=rgSel?rgSel.value:'all';
      if(sp) sp.hidden=v!=='span';
      var n=(pres&&pres.slides||[]).length;
      if(rgFrom&&!rgFrom.value) rgFrom.value='1';
      if(rgTo&&!rgTo.value) rgTo.value=String(n||1);
      [rgFrom,rgTo].forEach(function(x){if(x) x.max=String(n||1);});
      /* "this presentation" only means something with others in it */
      var hr=$('#find-range-here');
      if(hr) hr.hidden=!(pres&&(pres.slides||[]).some(function(s){
        return s&&s.sec;}));
      if(hr&&hr.hidden&&v==='here') rgSel.value='all';
      /* a logbook has pages and sections, not slides and presentations,
         and its words are one running text that a span of pages does not
         divide */
      if(rgSel){
        var lbk=typeof isLogbook==='function'&&isLogbook();
        /* a board is one page: nothing to choose */
        var one=isStarboard();
        rgSel.parentNode.hidden=one;
        if(one&&v!=='all'){rgSel.value='all';if(sp) sp.hidden=true;}
        var wd=lbk?['All pages','This section','Pages']
          :['All slides','This presentation','Slides'];
        rgSel.setAttribute('aria-label',lbk?'Which pages':'Which slides');
        for(var oi=0;oi<rgSel.options.length&&oi<3;oi++)
          if(rgSel.options[oi].textContent!==wd[oi])
            rgSel.options[oi].textContent=wd[oi];
        if(rgSel.options[2]) rgSel.options[2].hidden=lbk;
        if(lbk&&rgSel.value==='span'){rgSel.value='all';if(sp) sp.hidden=true;}
      }
    }
    /* every writable string in the deck, as {si, idx, get, set, label} */
    function fields(){
      var out=[];
      /* a logbook's running text is one field, wherever its words are on
         the pages, and a hit selects the words themselves */
      /* one field per section, each its own running text */
      if(typeof isLogbook==='function'&&isLogbook()&&pres.flow){
        var fnN=0;
        lbSecList().forEach(function(r){
          var notes=lbFnIdsOf(r.id),n0=fnN;
          fnN+=notes.length;
          if(!inRange(r.at)) return;
          /* the paragraph a place in the words is in */
          function paraOf(st){
            var off=0;
            return parasOf(lbFlowOf(r.id),0).filter(function(q){
              var at=off;off+=paraPlain(q.h).length+1;
              return st>=at&&st<off;})[0]||{};
          }
          out.push({si:r.at,idx:'flow',label:r.id?secName(r.id):'',
            flow:true,key:r.id,
            get:function(){return textPage(lbFlowOf(r.id),0).t;},
            /* a linked note's paragraphs are the note's */
            held:function(st){return !!paraOf(st).nt;},
            row:function(st){return !!paraOf(st).tbl;},
            rep:function(st,ln,v){paraReplaceRange(lbFlowOf(r.id),0,st,ln,v);}});
          /* its footnotes, by the number their marks have */
          notes.forEach(function(id,k){
            out.push({si:r.at,idx:'fn',label:'Footnote '+(n0+k+1),
              fn:id,key:r.id,get:function(){return lbFnText(id);},
              set:function(v){lbFnStore()[id]={t:v};}});
          });
        });
      }
      (pres.slides||[]).forEach(function(s,si){
        if(!inRange(si)) return;
        if(s.layout==='title'){
          out.push({si:si,idx:'t',label:'Title',
            get:function(){return s.title||'';},
            set:function(v){s.title=v;}});
          out.push({si:si,idx:'s',label:'Subtitle',
            get:function(){return s.sub||'';},
            set:function(v){s.sub=v;}});
        }
        (s.annots||[]).forEach(function(a,i){
          /* (a layout's empty box holds the name of what goes in it, which
             is not on the slide) */
          if(!a||a.ph) return;
          /* a fully locked object's words are found, never replaced */
          var shut=lockedAll(a),held=shut?function(){return true;}:null;
          if(a.k==='code'){
            out.push({si:si,idx:i,label:itemLabel(s,i),shut:shut,held:held,
              of:'.an-code-pre',
              get:function(){return String(a.text||'');},
              set:function(v){a.text=v;}});
            return;
          }
          if(a.k==='table'){
            /* A table is many independent strings, not one blob: a hit
               names the exact cell, selects its table on arrival, and a
               replacement cannot spill across a cell boundary. */
            tableNormalise(a);
            a.rows.forEach(function(row,r){
              row.forEach(function(_,c){
                out.push({si:si,idx:i,label:itemLabel(s,i)+', row '
                  +(r+1)+', column '+(c+1),shut:shut,held:held,
                  of:'td[data-r="'+r+'"][data-c="'+c+'"]',
                  get:function(){
                    var v=a.rows[r][c];
                    return v==null?'':String(v);
                  },
                  set:function(v){a.rows[r][c]=v;}});
              });
            });
            return;
          }
          /* one that turns into others (47f): the words of each step */
          if(a.k!=='chart'&&chsOf(a).length){
            stpTexts(a).forEach(function(q){
              out.push({si:si,idx:i,box:true,a:a,step:q[0],
                label:itemLabel(s,i)+(q[0]?', step '+chsNo(a,q[0]):''),
                get:function(){return String(stpAt(a,q[0]).text||'');},
                rep:function(st,ln,v){stpAs(a,q[0],function(){
                  paraReplaceRange(a,0,st,ln,v);});}});
            });
            return;
          }
          if(a.k!=='text'||a.flow&&isLogbook()) return;
          /* a linked note's words are the note's: found, never replaced
             here */
          var linked=!!(a.note&&a.note.id);
          /* every page of the box, and a replacement keeps the look of the
             words it lands in (paraReplaceRange). The one place it falls
             back to plain text is a match across paragraphs. */
          textPages(a).forEach(function(_,n,all){
            out.push({si:si,idx:i,
              label:itemLabel(s,i)+(n?', page '+(n+1):''),a:a,
              box:true,paged:all.length>1,
              get:function(){return textPage(a,n).t;},shut:shut,
              held:linked?function(){return true;}:held,
              rep:function(st,ln,v){paraReplaceRange(a,n,st,ln,v);}});
          });
        });
        /* what is said over it: the Speaker notes pane (20) */
        if(s.notes&&!isLogbook())
          out.push({si:si,idx:'n',label:'Notes',said:true,
            get:function(){return String(s.notes||'');},
            set:function(v){if(v.trim()) s.notes=v; else delete s.notes;}});
      });
      return out;
    }
    function rx(){
      var q=qi.value;
      if(!q) return null;
      var src=rxOn()?q:q.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');
      /* in a pattern, ^ and $ are the start and the end of a paragraph */
      var fl=(ckCase.checked?'g':'gi')+(rxOn()?'m':'');
      rxBad=false;
      if(ckWord.checked){
        /* a whole word has no letter or number, of any alphabet, beside it
           (\b knows the English ones only, and is for a pattern that reads
           another way with the u flag) */
        var w='[\\p{L}\\p{N}\\p{M}_]';
        try{return new RegExp('(?<!'+w+')(?:'+src+')(?!'+w+')',fl+'u');}
        catch(e){src='\\b(?:'+src+')\\b';}
      }
      try{return new RegExp(src,fl);}
      catch(e){rxBad=rxOn();return null;}
    }
    /* A pattern's match that runs over the end of a paragraph, or of a
       table's cell, is not offered: replacing it would join the two. */
    function runsOver(f,m){
      return rxOn()&&(m[0].indexOf('\n')>=0
        ||(m[0].indexOf('\t')>=0&&!!f.row&&f.row(m.index)));
    }
    /* A match is a place in the words it was found in: once they change
       (typing, Undo, another file) the matches are found again before one
       is stepped to or replaced, and soon after in the list. */
    var foundGen=-1,foundIn=null,foundOf='',soonT=0;
    function fresh(){
      flushTextEdits();
      if(foundGen!==deckGen||foundIn!==pres) scan();
    }
    function freshSoon(){
      clearTimeout(soonT);
      if(foundGen===deckGen&&foundIn===pres) return;
      soonT=setTimeout(function(){
        if(pop.hidden||mode!=='text'
           ||(foundGen===deckGen&&foundIn===pres)) return;
        scan();
      },250);
    }
    function scan(){
      hits=[];
      /* another file is looked through from its start */
      if(pres&&foundOf!==pres.name){foundOf=pres.name;at=-1;from=null;}
      foundGen=deckGen;foundIn=pres;
      var re=rx();
      if(re) fields().forEach(function(f,fi){
        var txt=f.get(),m;re.lastIndex=0;f.ord=fi;
        while((m=re.exec(txt))){
          if(runsOver(f,m)){
            if(!m[0].length) re.lastIndex++;
            continue;
          }
          if(!tokInside(txt,m.index,m[0].length))
            hits.push({f:f,start:m.index,len:m[0].length});
          if(!m[0].length) re.lastIndex++;   /* never loop on an empty match */
        }
      });
      if(at>=hits.length) at=hits.length-1;
      paint();render();
    }
    /* Where you are, which is where Find starts: {si: the slide on screen,
       ord and start: the match last shown}, or in a logbook {si: the page
       its section starts on, start: the letter the caret is at, flow:1}.
       Null is the start of the file. */
    var from=null;
    function firstFrom(){
      for(var i=0;from&&i<hits.length;i++){
        var h=hits[i],f=h.f;
        if(from.flow&&!f.flow) continue;
        if(f.si>from.si||(f.si===from.si&&(from.ord==null||f.ord>from.ord
           ||(f.ord===from.ord&&h.start>=from.start)))) return i;
      }
      return 0;
    }
    /* ...read off a logbook's caret, or off the slide on screen */
    function fromHere(c){
      var pl=c&&typeof lbPlaces==='function'?lbPlaces():null;
      if(!pl){from=pres&&!isLogbook()?{si:cur}:null;return;}
      var run=lbRunOf(pl.key);
      from={si:run.at,ord:-1,start:pl.from(c),flow:1};
      fields().forEach(function(f,i){
        if(f.flow&&f.key===pl.key) from.ord=i;});
    }
    function preview(h){
      /* the words round it as they read: "Figure 1", not its source */
      var t0=h.f.get(),say=function(x){return figSubst(x,h.f.a||null);};
      var pre=say(t0.slice(0,h.start)),hit=t0.substr(h.start,h.len);
      var t=pre+hit+say(t0.slice(h.start+h.len));
      h={start:pre.length,len:hit.length};
      /* a line, cut where the panel ends (.find-hit) */
      var a=Math.max(0,h.start-24),b=Math.min(t.length,h.start+h.len+80);
      var frag=document.createDocumentFragment();
      if(a>0) frag.appendChild(document.createTextNode('…'));
      frag.appendChild(document.createTextNode(t.slice(a,h.start)));
      var mk=document.createElement('mark');
      mk.textContent=t.substr(h.start,h.len);
      frag.appendChild(mk);
      frag.appendChild(document.createTextNode(t.slice(h.start+h.len,b)));
      if(b<t.length) frag.appendChild(document.createTextNode('…'));
      return frag;
    }
    function render(){
      cntEl.textContent=hits.length
        ?((at>=0?at:firstFrom())+1)+' of '+hits.length
        :(qi.value?(rxBad?'not a pattern':'no matches'):'');
      listEl.innerHTML='';
      var now=null;
      hits.slice(0,120).forEach(function(h,k){
        var b=document.createElement('button');
        b.className='find-hit'+(k===at?' cur':'');
        var n=document.createElement('span');n.className='fh-n';
        /* a box named by its own first words would say them twice */
        var fl=String(h.f.label||'').replace(/\s+/g,' '),fw='';
        try{fw=String(h.f.get()||'').replace(/\s+/g,' ').trim();}catch(e){}
        if(fl&&fw.indexOf(fl.replace(/\u2026$/,'').trim())===0) fl='';
        n.textContent=(h.f.flow||h.f.fn?'':slideNo(h.f.si)+'.'+(fl?' ':''))
          +fl;
        /* a logbook's words before its first section have no name */
        if(n.textContent) b.appendChild(n);
        b.appendChild(preview(h));
        b.addEventListener('click',function(){
          fresh();at=Math.min(k,hits.length-1);
          /* (the row pressed is drawn again: the keys go to the box) */
          qi.focus({preventScroll:true});
          goHit();});
        listEl.appendChild(b);
        if(k===at) now=b;
      });
      if(now) listEl.scrollTop=now.offsetTop-listEl.offsetTop-60;
      if(hits.length>120){
        var more=document.createElement('div');
        more.className='selpane-empty';
        more.textContent='…and '+(hits.length-120)+' more';
        listEl.appendChild(more);
      }
    }
    /* land on the hit: go to its slide and select the item, so you can see
       what you are about to change. In a logbook the page goes to the
       words, and the keys stay where they were: in Find, or in the words,
       where the match is then selected. */
    function goHit(){
      var h=hits[at],ae=document.activeElement,r; if(!h) return;
      var keys=pop.contains(ae)?ae:null;
      from={si:h.f.si,ord:h.f.ord,start:h.start};
      if(h.f.fn) lbFnReveal(h.f.fn,h.f.key,h.start,h.len);
      else if(h.f.flow){
        from.flow=1;
        if(!keys) lbRevealText(h.start,h.len,h.f.key);
        else lbEnterSection(h.f.key);
        r=paint();
        if(r&&keys) lbShow(r);
      } else {
        if(cur!==h.f.si){cur=h.f.si;refresh();}
        if(h.f.step!=null&&chsOk()&&chsCur(h.f.a)!==h.f.step){
          ensureOids(pres.slides[cur]);chsGoTo(h.f.a,h.f.step);}
        var l=stage.querySelector('.annot-layer');
        if(l) selectAnnot(l,h.f.said?null:h.f.idx);
        if(h.f.said) saidOpen();
        r=paint();
        if(r&&r===saidAt) r.scrollTop=r._hitY-r.clientHeight/2;
      }
      if(r) clearOf(r);
      render();
      if(keys&&keys.isConnected&&document.activeElement!==keys)
        keys.focus({preventScroll:true});
    }
    /* ---- A match in the speaker notes ----
       The pane is opened at the slide's own and the line of the match is
       marked. A text area has no ranges and draws its selection only while
       it has the keys, which stay in Find, so the line is a stripe of its
       background. The words as far as the match say how far down that is. */
    var saidAt=$('#np-notes');
    function saidOff(){if(saidAt) saidAt.classList.remove('np-hit');}
    if(saidAt) saidAt.addEventListener('input',saidOff);
    function saidOpen(){
      var tb=$('#np-tabs .np-tab[data-np="slide"]'),pane=$('#notespane');
      if(pane&&pane.hidden) paneShow('notespane');
      if(tb&&tb.getAttribute('aria-selected')!=='true') tb.click();
      renderNotesPane();
    }
    function saidMark(h){
      var ta=saidAt,t=h.f.get();
      /* (words being typed there are left alone) */
      if(!ta||!ta.offsetWidth||document.activeElement===ta) return null;
      var was=ta.style.cssText,top=ta.scrollTop,cs=getComputedStyle(ta),
        lh=parseFloat(cs.lineHeight)||19,foot=parseFloat(cs.paddingBottom),y;
      ta.value=t.slice(0,h.start+h.len);
      ta.style.cssText=was+';height:0;min-height:0';
      y=ta.scrollHeight-foot-lh;
      ta.style.cssText=was;
      ta.value=t;
      ta.scrollTop=top;
      ta.setSelectionRange(h.start,h.start+h.len);
      ta.style.setProperty('--hit-y',y+'px');
      ta.style.setProperty('--hit-h',lh+'px');
      ta.classList.add('np-hit');
      ta._hitY=y;
      return ta;
    }
    /* The words found are lit where they stand, the match Find is at and,
       more lightly, every other on the page. Highlights, not a selection:
       the keys stay in Find, so what is typed next is still what to look
       for. Returns the range of the match Find is at. */
    var litIn=null;
    function unlight(){
      litIn=null;saidOff();
      if(window.CSS&&CSS.highlights){
        CSS.highlights.delete('jv-find');CSS.highlights.delete('jv-found');}
    }
    function paint(){
      unlight();
      if(pop.hidden||mode!=='text'||!hits.length||!window.CSS
         ||!CSS.highlights||typeof window.Highlight!=='function') return null;
      var lb=isLogbook(),pl=lb?lbPlaces():null,now=null,
        l=stage.querySelector('.annot-layer'),all=new window.Highlight();
      litIn=lb?lbTx():l;
      hits.slice(0,LIT_MOST).forEach(function(h,i){
        var r=h.f.flow?(pl&&pl.key===h.f.key?pl.range(h.start,h.len):null)
          :h.f.si===cur&&l&&!h.f.said?boxRange(h,l):null;
        if(!r) return;
        if(i===at) now=r; else all.add(r);
      });
      if(all.size) CSS.highlights.set('jv-found',all);
      if(now) CSS.highlights.set('jv-find',new window.Highlight(now));
      var h=hits[at];
      return h&&h.f.said&&h.f.si===cur?saidMark(h):now;
    }
    var LIT_MOST=3000;
    /* A box's words are its paragraphs with no line break between them, and
       what is lit is checked against what was found, so a page of the box
       that is not the one drawn lights nothing. */
    function boxRange(h,l){
      var tx=l.querySelector('.an-item[data-idx="'+h.f.idx+'"] '
        +(h.f.of||'.an-tx'));
      if(!tx) return null;
      var t=h.f.get(),w=t.substr(h.start,h.len);
      var s0=h.start-t.slice(0,h.start).split('\n').length+1;
      var r=runRange(tx,{s:s0,e:s0+h.len});
      return r&&r.toString()===w?r:h.f.paged?null:drawnRange(tx,t,h.start,w);
    }
    /* `w`, found at `st` of the words `t`, where `tx` draws them another way
       (code with its buttons, Markdown, an equation among them): the same
       one of the same words, when as many are drawn as are written. */
    function drawnRange(tx,t,st,w){
      var tw=document.createTreeWalker(tx,NodeFilter.SHOW_TEXT,null),n,p,
        ns=[],s='',in0=null,k=t.slice(0,st).split(w).length-1;
      while((n=tw.nextNode())){
        if(n.parentNode.closest('mjx-container')) continue;
        p=n.parentNode.closest('p,li,td,h1,h2,h3,h4,pre')||tx;
        if(p!==in0&&in0) s+='\n';
        in0=p;
        ns.push([n,s.length]);s+=n.nodeValue;
      }
      var at=-1,all=s.split(w).length;
      if(!w||all!==t.split(w).length) return null;
      do at=s.indexOf(w,at<0?0:at+w.length); while(k--);
      function put(x){
        var q=ns.filter(function(y){return y[1]<=x;}).pop();
        return [q[0],Math.min(x-q[1],q[0].length)];
      }
      var a=put(at),b=put(at+w.length-1),r=document.createRange();
      r.setStart(a[0],a[1]);r.setEnd(b[0],b[1]+1);
      return r;
    }
    /* words of a logbook brought into view, clear of Find's own panel,
       which stands over the right of the page */
    function lbShow(r){
      var w=r.getBoundingClientRect(),sr=stage.getBoundingClientRect(),
        p=pop.getBoundingClientRect(),
        side=w.right>p.left-6&&w.left<p.right+6;
      var under=side&&w.bottom>p.top-6&&w.top<p.bottom+6;
      if(!under&&w.top>=sr.top+30&&w.bottom<=sr.bottom-30) return;
      var to=sr.top+sr.height/3;
      if(side&&to<p.bottom+14&&p.bottom+14+w.height<sr.bottom-30)
        to=p.bottom+14;
      if(typeof svIgnoreUntil==='number')
        svIgnoreUntil=performance.now()+250;
      stage.scrollTop+=w.top-to;
    }
    /* The panel stands clear of the words it found: where it opens, or
       under them, or at the other side of the page. */
    function panelHome(){
      pop.style.top=pop.style.left=pop.style.right='';
      floatBelowRibbon(pop);
    }
    function clearOf(r){
      if(pop.style.left||pop._under) panelHome();
      pop._under=false;
      var w=r.getBoundingClientRect(); if(!w.width) return;
      function over(){
        var p=pop.getBoundingClientRect();
        return w.right>p.left-6&&w.left<p.right+6
          &&w.bottom>p.top-6&&w.top<p.bottom+6;
      }
      if(!over()) return;
      var h=pop.offsetHeight;
      if(w.bottom+14+h<=window.innerHeight-8){
        pop.style.top=(w.bottom+14)+'px';pop._under=true;return;}
      pop.style.left=(stage.getBoundingClientRect().left+12)+'px';
      pop.style.right='auto';
      if(over()) panelHome();
    }
    function step(d){
      fresh();
      if(!hits.length) return;
      at=at>=0?(at+d+hits.length)%hits.length
        :(firstFrom()+(d<0?-1:0)+hits.length)%hits.length;
      goHit();
    }
    /* one run of a field becomes v: a text box keeps its formatting
       (f.rep), and a title or a table cell is plain words anyway */
    function putRun(f,st,ln,v){
      /* with changes tracked in a logbook, the words found stay struck
         through beside the new ones */
      if(f.flow&&lbTrackOn()){
        var ae=document.activeElement;
        lbRevealText(st,ln,f.key);
        var tx=lbEditor();
        if(tx){
          if(v) lbTrackInsert(tx,v); else lbTrackDelete(tx,'deleteByCut');
          flushTextEdits();
          if(pop.contains(ae)) ae.focus({preventScroll:true});
          return;
        }
      }
      if(f.rep) f.rep(st,ln,v);
      else{var t=f.get();f.set(t.slice(0,st)+v+t.slice(st+ln));}
    }
    /* what the `ln` found words at `st` of `t` become: the words typed, or
       with a pattern the words typed with $1, $2 filled in from what was
       found. It is matched where it stands, for a pattern that looks at the
       words beside it. */
    function repOf(t,st,ln){
      var re=rxOn()?rx():null;
      if(!re) return ri.value;
      var one=new RegExp(re.source,re.flags.replace('g','y'));
      one.lastIndex=st;
      var r=t.replace(one,ri.value);
      return r.slice(st,r.length-(t.length-st-ln));
    }
    function replaceOne(){
      fresh();
      var h=hits[at]||hits[firstFrom()]; if(!h) return;
      if(h.f.shut){
        var pid=partOfSlide(pres.slides[h.f.si]);
        toast(pid?partSays(pid)
          :'The object is locked. Unlock it from the right-click menu',6000);
        return;
      }
      if(h.f.held&&h.f.held(h.start)){
        toast('These words come from a linked note. Edit or unlink the note',6000);
        return;
      }
      var v=repOf(h.f.get(),h.start,h.len),to=h.start+v.length;
      putRun(h.f,h.start,h.len,v);
      markDirty();refresh();scan();
      /* on to the next match after the new words, which may hold the words
         looked for themselves */
      at=0;
      hits.some(function(x,i){
        if(x.f.ord<h.f.ord||(x.f.ord===h.f.ord&&x.start<to)) return false;
        at=i;return true;});
      caretAfter(h.f,to);
      /* the next one is shown before it is replaced, wherever it is (Enter in
         Replace with goes on replacing: the keys stay there) */
      if(hits.length) goHit();
      else{paint();render();}
      toast('Replaced 1');
    }
    /* where the caret goes back to when Find closes: after the words last
       replaced. The place it had is of the words before. */
    function caretAfter(f,to){
      if(!findLb) return;
      var tx=lbTx();
      if(!f.flow||!tx||tx._lbKey!==f.key){findLb=null;return;}
      /* the paragraph is counted in paragraphs: a line break in one is a
         "\n" in the words too */
      var ps=parasOf(lbFlowOf(f.key),0),i=0,o=to;
      while(i<ps.length-1&&o>paraPlain(ps[i].h).length)
        o-=paraPlain(ps[i++].h).length+1;
      findLb={a:i,ao:o,b:i,bo:o,plain:1};
    }
    function replaceAll(){
      flushTextEdits();
      var re=rx(); if(!re) return;
      var n=0,left=0,shut=0;
      function every(){fields().forEach(function(f){
        var t=f.get(),m,runs=[];re.lastIndex=0;
        while((m=re.exec(t))){
          if(!m[0].length) re.lastIndex++;
          else if(tokInside(t,m.index,m[0].length)) continue;
          else if(f.shut) shut++;
          else if(f.held&&f.held(m.index)) left++;
          else if(runsOver(f,m)) continue;
          else runs.push([m.index,m[0].length]);
        }
        /* last first, so each run's place is still where it was found */
        runs.reverse().forEach(function(r){
          var v=repOf(t,r[0],r[1]);
          putRun(f,r[0],r[1],v);n++;
          caretAfter(f,r[0]+v.length);});
      });}
      /* (all of them are one step of Undo) */
      histHeld++;
      try{every();}finally{histHeld--;}
      var also=left?'. '+left+' in linked notes '+(left===1?'was':'were')
        +' left: edit the notes to change '+(left===1?'it':'them'):'';
      if(shut) also+='. '+shut+' in locked objects '
        +(shut===1?'was':'were')+' left';
      if(!n){toast(also?'Nothing replaced'+also:'Nothing to replace',6000);return;}
      at=-1;
      markDirty();refresh();scan();
      toast('Replaced '+n+(n===1?' match':' matches')+also,also?6000:undefined);
    }
    /* ---- Find & replace: formatting ------------------------------
       Text replace above answers "every 'SST' becomes 'sea surface
       temperature'". This answers "every 18pt Georgia heading becomes
       20pt Inter" — the sweep you need when a deck has to change face,
       and the one that otherwise costs an afternoon of clicking.

       Find is T5's criteria table, used and not duplicated: the ticked
       rows and together, and every one of them is read off the object
       you have SELECTED. Describing a look in the abstract is a form
       nobody fills in correctly — picking an example of it is one
       click, and it is the same gesture T5 already taught.

       Change is a short list of fields, not a whole look. Copying a
       whole look onto everything of a type is the Apply dialog's job
       and it already does it well; this is the surgical one — change
       exactly these fields, on exactly the things that answer this
       description, and leave the rest alone. Nothing here writes
       a.style, for the reason the Apply dialog gives: re-tagging a box
       changes what it is, not how it looks. */
    var FMT_CHANGES=[
      /* key, label, kinds it means anything for, write(a,v) */
      ['font','Typeface','text',function(a,v){
        if(v) a.font=v; else delete a.font;}],
      ['size','Text size','text table',function(a,v){a.size=ptSize(v);}],
      ['color','Colour','text arrow rect draw',function(a,v){
        a.color=v;}]
    ];
    var fmtPanel=$('#find-fmt'),mode='text',fmtBuiltFor=null;
    function fmtRef(){
      var s2=pres.slides[cur];
      /* The ribbon and every inspector describe the primary selection.
         In a multi-selection, clicking another selected member changes
         selAnnot without reordering selSet, so selSet's last index can
         point at a different object from the one the user just chose. */
      return (s2&&typeof selAnnot==='number')
        ?((s2.annots||[])[selAnnot]||null):null;
    }
    /* Which objects a sweep touches — and it is not annotsBy's rule.
       annotsBy answers "what can I select", so it leaves out hidden
       items: you cannot select what is not on the page. A sweep is a
       different question. `hide` means "hidden while EDITING, still
       shown when presenting", so an item skipped here would keep the
       old face through the whole talk — the exact failure the sweep
       exists to prevent. Fully locked items are still out: a lock is an
       explicit "not this one". */
    function sweep(crit,scope){
      var out=[];
      var ids=(scope==='deck')
        ?(pres.slides||[]).map(function(_,i){return i;}):[cur];
      ids.forEach(function(i){
        var sl=(pres.slides||[])[i]; if(!sl) return;
        (sl.annots||[]).forEach(function(a,j){
          if(!a||lockedAll(a)) return;
          if(critsMatch(a,crit)) out.push({si:i,i:j,a:a});
        });
      });
      return out;
    }
    function fmtBuild(){
      if(!fmtPanel) return;
      fmtPanel.innerHTML='';
      var ref=fmtRef();
      fmtBuiltFor=ref;
      if(!ref){
        var p0=document.createElement('div');
        p0.className='ff-none';
        p0.textContent='Select an object first to find others like it.';
        fmtPanel.appendChild(p0);
        return;
      }
      function head(t){menuHead(fmtPanel,t);}
      function ck(label,on){
        var l=document.createElement('label');
        l.className='find-ck';
        var b=document.createElement('input');
        b.type='checkbox';b.checked=!!on;
        l.appendChild(b);
        l.appendChild(document.createTextNode(' '+label));
        return {el:l,box:b};
      }
      /* ---- what to find ---- */
      head('find objects that are');
      var crits=[];
      SELECT_CRIT.forEach(function(c,n){
        var v=c[1](ref);
        if(v==null) return;
        /* the first row (the type) starts ticked: on its own it is
           already a useful sweep, and a dialog that starts matching
           nothing reads as broken */
        var r=ck(c[2](v,ref),crits.length===0);
        crits.push({key:c[0],val:v,box:r.box});
        fmtPanel.appendChild(r.el);
        r.box.addEventListener('change',recount);
      });
      /* ---- what to change ---- */
      head('and change');
      var chs=[];
      FMT_CHANGES.forEach(function(c){
        var row=document.createElement('div');row.className='ff-row';
        var r=ck(c[1],false);
        row.appendChild(r.el);
        var inp;
        if(c[0]==='font'){
          inp=document.createElement('select');
          var o0=document.createElement('option');
          o0.value='';o0.textContent='(default)';inp.appendChild(o0);
          FONTS.forEach(function(fo){
            var o=document.createElement('option');
            o.value=fo.id;o.textContent=fo.label;inp.appendChild(o);});
          inp.value=ref.font||'';
        } else if(c[0]==='size'){
          inp=document.createElement('input');
          inp.type='number';inp.min='6';inp.max='240';
          inp.value=String(Math.round(sizePt(ref.size||2.6)));
        } else {
          inp=document.createElement('input');
          inp.type='color';
          inp.value=/^#[0-9a-f]{6}$/i.test(ref.color||'')
            ?ref.color:'#ffffff';
        }
        inp.className='ff-in';
        row.appendChild(inp);
        fmtPanel.appendChild(row);
        chs.push({key:c[0],kinds:c[2],write:c[3],box:r.box,inp:inp});
        r.box.addEventListener('change',recount);
      });
      /* ---- over what ---- */
      head('over');
      var scope=document.createElement('select');
      scope.className='ff-in';scope.style.width='100%';
      (isLogbook()?[['deck','The whole logbook'],['slide','This page only']]
        :isStarboard()?[['deck','The whole board']]
        :[['deck','The whole presentation'],['slide','This slide only']])
        .forEach(function(o){
          var e=document.createElement('option');
          e.value=o[0];e.textContent=o[1];scope.appendChild(e);});
      scope.addEventListener('change',recount);
      fmtPanel.appendChild(scope);
      /* ---- the count, and the button ---- */
      var foot=document.createElement('div');foot.className='find-foot';
      var cnt=document.createElement('span');cnt.className='find-count';
      foot.appendChild(cnt);
      var spring=document.createElement('span');
      spring.className='deck-spring';foot.appendChild(spring);
      var go=document.createElement('button');
      go.className='dbtn';go.textContent='Change them';
      foot.appendChild(go);
      fmtPanel.appendChild(foot);
      function picked(){
        return crits.filter(function(c){return c.box.checked;})
          .map(function(c){return {key:c.key,val:c.val};});
      }
      function edits(){
        return chs.filter(function(c){return c.box.checked;});
      }
      function recount(){
        var crit=picked();
        var hitn=crit.length?sweep(crit,scope.value):[];
        var sl={};hitn.forEach(function(h){sl[h.si]=1;});
        var ns=Object.keys(sl).length;
        cnt.textContent=!crit.length
          ?'tick what to find'
          :hitn.length
            ?(hitn.length+' object'+(hitn.length===1?'':'s')
              +' on '+ns+' '+spWord()+(ns===1?'':'s'))
            :'nothing matches';
        go.disabled=!hitn.length||!edits().length;
      }
      go.addEventListener('click',function(){
        var crit=picked(),ed=edits();
        if(!crit.length||!ed.length) return;
        var hitn=sweep(crit,scope.value);
        var n=0;
        hitn.forEach(function(h){
          var did=false;
          ed.forEach(function(c){
            /* a field that means nothing for this kind is not written:
               a `size` on a shape would be a junk key that every export
               then has to ignore */
            if(c.kinds.indexOf(h.a.k)<0) return;
            var v=(c.key==='size')?(+c.inp.value||0):c.inp.value;
            if(c.key==='size'&&!(v>0)) return;
            c.write(h.a,v);did=true;
          });
          if(did) n++;
        });
        if(!n){toast('Nothing to change in what you matched');return;}
        markDirty();refresh();
        toast('Changed '+n+' object'+(n===1?'':'s'));
        fmtBuild();
      });
      recount();
    }
    /* showFmt runs for every real selection change, but also for hover
       previews and continuous gestures that reselect the same object.
       Rebuilding for those would erase the criteria and edits a person
       has already ticked into this non-modal popover. */
    function fmtSync(){
      if(pop.hidden) return;
      if(mode==='text'){
        freshSoon();
        /* the words were drawn again: lit where they are now */
        if(litIn&&!litIn.isConnected) litSoon();
      }
      if(mode!=='fmt') return;
      if(fmtRef()===fmtBuiltFor) return;
      fmtBuild();
    }
    var litT=0;
    function litSoon(){
      clearTimeout(litT);
      litT=setTimeout(function(){
        if(!pop.hidden&&foundGen===deckGen&&foundIn===pres) paint();},60);
    }
    function setMode(m){
      mode=m;
      if(m==='text') litSoon(); else unlight();
      $$('#find-pop [data-fmode]').forEach(function(el){
        el.hidden=(el.getAttribute('data-fmode')!==m);});
      if(fmtPanel) fmtPanel.hidden=(m!=='fmt');
      var bt=$('#find-m-text'),bf=$('#find-m-fmt');
      if(bt){bt.classList.toggle('on',m==='text');
        bt.setAttribute('aria-selected',String(m==='text'));}
      if(bf){bf.classList.toggle('on',m==='fmt');
        bf.setAttribute('aria-selected',String(m==='fmt'));}
      var bg=$('#find-m-go');
      if(bg){bg.classList.toggle('on',m==='go');
        bg.setAttribute('aria-selected',String(m==='go'));}
      if(m==='fmt') fmtBuild();
      if(m==='go') lbGotoDraw();
    }
    (function(){
      var bt=$('#find-m-text'),bf=$('#find-m-fmt'),bg=$('#find-m-go');
      if(bg) bg.addEventListener('click',function(){setMode('go');});
      if(bt) bt.addEventListener('click',function(){setMode('text');});
      if(bf) bf.addEventListener('click',function(){setMode('fmt');});
    })();
    /* where the caret was in a logbook's words when Find was opened from
       them (Ctrl+F), to go back to when Find closes with no match shown */
    var findLb=null;
    /* the words highlighted in the page, when they are on one line */
    function marked(){
      var s=window.getSelection(),t=s&&s.rangeCount&&!s.isCollapsed
        &&activeTextEditable()?String(s).replace(/\u200b/g,''):'';
      return t.trim()&&t.length<=200&&!/[\n\t]/.test(t)?t.trim():'';
    }
    function open(q){
      /* an open menu would stand over it */
      popsShut();if(APP.menusShut) APP.menusShut();
      /* on a notes page, the notes' own search */
      if(typeof jnFindOpen==='function'&&jnFindOpen(q)) return;
      /* (asked again with the keys in Find, they say nothing new) */
      var words=marked(),c=lbHere();
      if(pop.hidden||c) findLb=c;
      if(pop.hidden||c||words){
        foundOf=pres?pres.name:'';fromHere(c);at=-1;}
      /* from Search, with what was typed there; else what is highlighted */
      if(typeof q==='string'&&q) qi.value=q;
      else if(words) qi.value=words;
      rangeSync();
      /* on the overlay owner's stack, so a top-bar menu closes it rather
         than opening underneath it */
      if(typeof overlayShow==='function')
        overlayShow($('#rbn-search-in')||null,pop);
      pop.hidden=false;
      /* clear of the ribbon, however deep it stands */
      pop.style.top='';floatBelowRibbon(pop);
      /* a re-open re-reads the selection: the whole find half is
         seeded by example, and a stale example is worse than none */
      if(mode==='fmt') fmtBuild();
      if(mode===(isLogbook()?'fmt':'go')) setMode('text');
      qi.focus();qi.select();
      scan();
      /* the words highlighted are themselves a match: the one it is at */
      if(words&&hits.length){at=firstFrom();paint();render();}
    }
    function close(){
      if(typeof overlayHide==='function') overlayHide(pop);
      pop.hidden=true;}
    [qi,ri].forEach(function(el){
      el.addEventListener('keydown',function(e){
        keysHeld(e);
        if(e.key==='F3'||(e.key==='Enter'&&el===qi)){
          e.preventDefault();step(e.shiftKey?-1:1);}
        else if(e.key==='Enter'){e.preventDefault();replaceOne();}
        else if(e.key==='Escape'){e.preventDefault();close();}
      });
    });
    /* the caret in a logbook's words, or null with the keys elsewhere */
    function lbHere(){
      return typeof isLogbook==='function'&&isLogbook()
        &&typeof lbCaretGet==='function'?lbCaretGet():null;
    }
    /* With the keys in a logbook's words and Find open, F3 is the next
       match from the caret and Escape closes Find. Every other key is the
       words': they can be put right with Find standing by. */
    document.addEventListener('keydown',function(e){
      if(pop.hidden||e.ctrlKey||e.metaKey||e.altKey) return;
      if(e.key!=='F3'&&e.key!=='Escape') return;
      var c=lbHere();
      if(!c) return;
      e.preventDefault();e.stopPropagation();
      if(e.key==='Escape'){close();return;}
      fresh();
      /* (past the match the caret is on, which is selected) */
      fromHere({a:c.b,ao:c.bo});at=-1;step(e.shiftKey?-1:1);
    },true);
    /* back in Find from the words, it goes on from the caret there */
    qi.addEventListener('focus',function(e){
      var t=e.relatedTarget;
      if(!t||!t.classList||!t.classList.contains('lb-tx')) return;
      var k=typeof lbCaretKept==='function'?lbCaretKept():null;
      if(!k||!k.c||k.key!==t._lbKey) return;
      fromHere(k.c);findLb=k.c;at=-1;
      if(foundGen===deckGen&&foundIn===pres){paint();render();}
      else freshSoon();
    });
    qi.addEventListener('input',function(){at=-1;scan();});
    [ckCase,ckWord,ckRx,rgSel,rgFrom,rgTo].forEach(function(c){
      if(c) c.addEventListener('change',function(){
        rangeSync();at=-1;scan();});});
    [rgFrom,rgTo].forEach(function(c){
      if(c) c.addEventListener('keydown',keysHeld);});
    /* Back to the words. Escape closes Find through the overlay owner,
       which hands the keys to the control Find hangs from: the Search box
       at the top. Left there, the next words typed would go into Search
       and its list of recent commands would open, so Search is closed
       again. In a logbook the match Find was at is then selected, as Word
       leaves it, or with none shown the caret goes back where it was,
       unless the keys had gone elsewhere (keysIn). Watched on the panel
       itself, because Escape does not go through close(). */
    var keysIn=false;
    document.addEventListener('focusin',function(e){
      if(!pop.hidden) keysIn=pop.contains(e.target);},true);
    if(window.MutationObserver) new MutationObserver(function(){
      if(!pop.hidden) return;
      unlight();
      pop.style.left=pop.style.right='';pop._under=false;
      var back=findLb,h=hits[at],mine=keysIn;findLb=null;at=-1;keysIn=false;
      var sb=document.activeElement;
      if(sb&&sb.id==='rbn-search-in'&&typeof cmdClose==='function') cmdClose();
      if(!mine||!(typeof isLogbook==='function'&&isLogbook())) return;
      if(!(h&&h.f.flow&&foundGen===deckGen&&foundIn===pres)) h=null;
      if(!back&&!h) return;
      setTimeout(function(){
        if(!pop.hidden) return;
        if(h) lbRevealText(h.start,h.len,h.f.key);
        else if(typeof lbCaretPut==='function') lbCaretPut(back);
      },0);
    }).observe(pop,{attributes:true,attributeFilter:['hidden']});
    $('#find-next').addEventListener('click',function(){step(1);});
    $('#find-prev').addEventListener('click',function(){step(-1);});
    $('#find-rep').addEventListener('click',replaceOne);
    $('#find-repall').addEventListener('click',replaceAll);
    $('#find-close').addEventListener('click',close);
    /* its entry points are the Search box (what was typed there) and
       Ctrl+F */
    window.SemDeckFind=open;       /* the Ctrl+F binding, below */
    /* from showFmt (another thing selected, Undo) and markDirty */
    window.SemDeckFindSync=fmtSync;
  })();

  /* ---------- tabs opened / closed while the page lives ---------- */
  /* The notebook buttons with no notebook open. The Insert tile and the
     flip book's "+ Figures" pick from an open notebook's cards, and with
     none open they would lead to an empty picker: a press then opens the
     way to a notebook, and the title says so. Never greyed, which was a
     button that did nothing. */
  var NB_DOORS=[
    ['#et-cell','Draw a frame, then fill it with a notebook figure or a picture'],
    ['#fp-add-cells','Pick figures from your notebook, in order'],
    ['#fmt-figures','Add figures from a notebook as pages']];
  function nbOpenNow(){return !!(APP.order&&APP.order.length);}
  function nbDoorsSync(){
    var open=nbOpenNow();
    NB_DOORS.forEach(function(d){
      var b=$(d[0]); if(!b) return;
      b.title=open?d[1]:('No notebook is open. Press to open a notebook');
    });
  }
  function nbDoorsBoot(){
    NB_DOORS.forEach(function(d){
      var b=$(d[0]); if(!b) return;
      /* first, before the tool the button arms */
      b.addEventListener('click',function(e){
        if(nbOpenNow()) return;
        e.preventDefault();e.stopImmediatePropagation();
        toast('Open a notebook first',5000);
        var tb=$('#tab-open');
        if(tb) tb.click();
      },true);
    });
    nbDoorsSync();
  }
  document.addEventListener('sem:shell',function(e){
    if(typeof storyInvalidate==='function') storyInvalidate();
    nbDoorsSync();
    /* the tab was read: Source freshness no longer says that Update could
       not read its file */
    if(typeof updUnread!=='undefined') delete updUnread[e.detail.stem];
    /* ...nor holds Update's choice of it (updHeld) */
    if(typeof updHeld!=='undefined') Object.keys(updHeld).forEach(function(s){
      if(updHeld[s]&&updHeld[s].to===e.detail.stem) delete updHeld[s];});
    viewNbOpened(e.detail.stem);
    var root=nbFamOf(e.detail.stem);
    if(e.detail.replaced){
      /* The notebook was reloaded: what every frame showed until now
         becomes the "previous figure" it can revert to. This includes the
         frames that name the notebook's own tab, when this tab is a second
         one of it (nbTabOf). */
      [e.detail.stem,root].forEach(function(s){
        if(!s) return;
        var pfx=s+'::';
        Object.keys(frameSnaps).forEach(function(k){
          if(k.indexOf(pfx)===0){
            frameSnapsPrev[k]=frameSnaps[k];delete frameSnaps[k];}
        });
      });
    }
    /* invalidation point 1 (see frameNodeCache): the notebook's cards
       changed (reload) or just became the live source (fresh open) —
       cached frame nodes for this stem must rebuild, which also refills
       frameSnaps for the next revert */
    dropFrameCache(e.detail.stem);
    nbFamDrop(e.detail.stem,root);
    /* a reload can add or remove figures, and a close ends the card list
       entirely, so the ordinal the Images rows quote has to be recomputed
       with the frames */
    if(typeof figOrderMemo!=='undefined') delete figOrderMemo[e.detail.stem];
    registerShell(e.detail.stem,e.detail.data||{});
    if(source==='auto'&&(!pres.slides||!pres.slides.length)){
      pres=defaultPres();
      if(!deckEl.hidden) autoArriving();
    }
    if(!deckEl.hidden) refresh();
    else renderPresTabs();
    /* the open panes that compare a figure with its notebook say so again */
    if(typeof updPaneAgain==='function') updPaneAgain();
  });
  document.addEventListener('sem:shellclosed',function(e){
    if(typeof storyInvalidate==='function') storyInvalidate();
    nbDoorsSync();
    /* invalidation point 2: frames fall back to the embedded copy */
    dropFrameCache(e.detail.stem);
    nbFamDrop(e.detail.stem,nbFamOf(e.detail.stem));
    /* a reload can add or remove figures, and a close ends the card list
       entirely, so the ordinal the Images rows quote has to be recomputed
       with the frames */
    if(typeof figOrderMemo!=='undefined') delete figOrderMemo[e.detail.stem];
    unregisterShell(e.detail.stem);
    if(!deckEl.hidden) refresh();
    else renderPresTabs();
  });
  /* The tab a notebook's figures are read from can change without that
     tab's own event. The slides' figures of a notebook open in several
     tabs are read from its newest tab (nbTabOf), and their frames are
     cached under the notebook's own name. So a second tab of it opening,
     reloading or closing (`root`: the notebook it is a tab of), a tab found
     to hold the same notebook (sem:nbcopy, app.js nbLink), or a tab of a
     closed tab's file name (the download-numbered re-run) draws those
     frames again too. Web build only: the app answers each notebook with
     its own tab. */
  function nbFamOf(stem){
    return (typeof APP!=='undefined'&&APP&&typeof APP.nbRootOf==='function'
      &&APP.nbRootOf(stem))||'';
  }
  /* Drops the frames of every tab of the notebook (APP.nbFamily). Only
     dropping the notebook's own tab would leave a frame naming a second
     tab's key ("sea_ice-2::...", a figure placed from that tab) showing
     the figure of the tab it was drawn from. */
  function nbFamDrop(stem,root){
    if(APP.mode!=='web') return;
    var seen={},fam={};
    seen[stem]=seen[root||stem]=fam[stem]=fam[root||stem]=1;
    if(root&&root!==stem) dropFrameCache(root);
    ((typeof APP.nbFamily==='function')?APP.nbFamily(root||stem):[])
      .forEach(function(s){
        fam[s]=1;
        if(seen[s]) return;
        seen[s]=1;dropFrameCache(s);
      });
    ((pres&&pres.slides)||[]).forEach(function(sl){
      ((sl&&sl.annots)||[]).forEach(function(a){
        provRefs(a).forEach(function(r){
          var s=splitRef(String(r||''))[0];
          if(!s||seen[s]) return;
          seen[s]=1;
          /* a key whose own tab holds another notebook today is read
             through one of these tabs (nbTabOf), so it is drawn again too */
          if(!APP.shells[s]||fam[nbTabOf(s)]) dropFrameCache(s);
        });
      });
    });
  }
  /* Sent too when the new tab is found to hold another notebook
     (detail.same false). The frames naming its key were drawn from it at
     its mount, before nbLink said so, and a figure from another day under
     that key is now read through the notebook it came from (app.js
     nbTabsOf's `seen`). */
  document.addEventListener('sem:nbcopy',function(e){
    var root=e.detail&&e.detail.of;
    if(!root) return;
    dropFrameCache(root);
    if(e.detail.stem) dropFrameCache(e.detail.stem);
    nbFamDrop(root,root);
    if(!deckEl.hidden) refresh();
  });

  /* Embedded card snapshots from earlier sessions (IndexedDB, per scope).
     Without this, a deck imported from a self-contained file would keep
     its figures only until the tab closed, because the drafts it leaves
     behind are refs-only by design. A copy absorbed this session is
     fresher and is never overwritten, except by the one that took its
     place here (`was`): the window was closed before the project file had
     that. Called from the boot sequence once the project's own copies are
     in, and it settles embIdbDone either way, which the whole-store write
     in embSaveSoon waits for. */
  function embRehydrate(){
    return idbGet('emb:'+SCOPE).then(function(m){
      var n=embReadBack(m);
      if(n.late){embSaveSoon();embedSoon();}
      if(!n.added) return;
      if(!deckEl.hidden) refresh(); else renderPresTabs();
    }).catch(function(){}).then(function(){embIdbSettle(true);});
  }
  /* the stored copies `m` into the store, or with `add` those it has no
     copy for: how many, and how many of them in the place of one that was
     there */
  function embReadBack(m,add){
    var n={added:0,late:0},moved=[];
    Object.keys(m&&typeof m==='object'?m:{}).forEach(function(k){
      var e=m[k],at=EMBED[k],late=at&&!embWeak[k];
      if(!e||typeof e.html!=='string'||!e.html) return;
      if(!Array.isArray(e.was)) delete e.was;
      if(late&&(add||!(e.was&&e.was.indexOf(embSum(at))>=0))) return;
      if(!embTakeOver(k,e,moved)) return;
      n.added++;if(late) n.late++;
      /* the project's copies never arrived: theirs still win if a
         later fetch brings them (embApply) */
      if(!embLoaded) embWeak[k]=1;
    });
    embMoved(moved);
    if(embLoaded) embWeak={};
    return n;
  }
