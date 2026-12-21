/* 41b-equation-numbers.js: an equation's number: whether it has one,
   where it is drawn and how it reads. Part of the deck editor's single
   IIFE (see 00-page.js); it does not parse on its own. */
  /* ---- Equation numbers ----
     What is numbered: an equation that says so, `eqn` on the box or on the
     paragraph, whether or not references have a name for it (a label still
     numbers one). The count is refWalk's, one for the file in reading
     order; nothing is stored in the words.
     How it reads is the file's, `pres.eqno` {s, by, br}: s "l" puts the
     number on the left (absent: on the right, as a paper's); by "sec"
     starts from 1 again in each section with the section's number in front
     (absent: through the file); br "sq" gives [1], "no" gives 1 (absent:
     (1)). A reference reads the same. */
  function eqnoNorm(v){
    if(!v||typeof v!=='object'||Array.isArray(v)) return null;
    var o={};
    if(v.s==='l') o.s='l';
    if(v.by==='sec') o.by='sec';
    if(v.br==='sq'||v.br==='no') o.br=v.br;
    return Object.keys(o).length?o:null;
  }
  function eqnoSay(no,c){
    var b=c&&c.br;
    return b==='sq'?'['+no+']':b==='no'?String(no):'('+no+')';
  }
  /* one of the file's three ways changed: one step of Ctrl+Z */
  function eqnoSet(k,v){
    if(!pres) return;
    flushTextEdits();histTyped();
    var of=pres,was=eqnoNorm(pres.eqno),o=Object.assign({},was||{});
    if(v) o[k]=v; else delete o[k];
    var now=eqnoNorm(o),lb=typeof isLogbook==='function'&&isLogbook(),
      el=lb?lbEditor():null;
    function put(x){
      if(x) pres.eqno=x; else delete pres.eqno;
      refIdxMemo=null;refOpenMemo=null;
    }
    function draw(){
      if(lb) lbRerender(); else renderSlide();
      eqnoSync();
    }
    put(now);
    markDirty();draw();
    /* with the caret in a logbook's words, Ctrl+Z is the column's own */
    if(el) edSwitch(lbEditor()||el,function(back){
      if(pres!==of) return;
      put(back?was:now);
      markDirty(true);histTyped();draw();
    });
  }
  /* ---- which equations the buttons are about ----------------------------- */
  function eqIsPara(p){
    return String(p.textContent||'').indexOf('$$')>=0
      ||!!p.querySelector('mjx-container[display="true"]');
  }
  /* {el, ps}: paragraphs of the words the caret is in; {s, idx}: the boxes
     selected; or null */
  function eqPick(){
    if(!pres||mode!=='edit') return null;
    var el=activeTextEditable(),lb=typeof isLogbook==='function'&&isLogbook();
    if(!el&&lb&&typeof selAnnot!=='number'){
      var tx=lbTx(),sel=window.getSelection();
      if(tx&&sel&&sel.rangeCount&&tx.contains(sel.getRangeAt(0).startContainer)) el=tx;
    }
    if(el){
      var ps=paraTouched(el,true).filter(eqIsPara);
      return ps.length?{el:el,ps:ps}:null;
    }
    var s=pres.slides[cur],idx=selIdxs().filter(function(i){
      return s&&refIsEq((s.annots||[])[i]);});
    return idx.length?{s:s,idx:idx}:null;
  }
  function eqNumbered(pk){
    if(!pk) return false;
    if(pk.ps) return pk.ps.every(function(p){
      return p.getAttribute('data-eqn')==='1'||p.hasAttribute('data-lbl');});
    return pk.idx.every(function(i){
      var a=pk.s.annots[i];
      return refEqWhole(a)?!!(a.eqn||a.lbl):refEqParas(a).every(function(p){
        return p.eqn||p.lbl;});
    });
  }
  /* a box's equations numbered or not (the words of a box's paragraphs are
     stored with it) */
  function eqNumberBox(a,on){
    if(refEqWhole(a)){
      if(on) a.eqn=1; else {delete a.eqn;delete a.lbl;}
      return;
    }
    if(!on){delete a.eqn;delete a.lbl;}
    textPages(a).forEach(function(pg,n){
      if((pg.t+pg.h).indexOf('$$')<0) return;
      var ps=parasFrom(a,pg.t,pg.h),any=false;
      ps.forEach(function(p){
        if(paraPlain(p.h).indexOf('$$')<0) return;
        any=true;
        if(on) p.eqn=1; else {delete p.eqn;delete p.lbl;}
      });
      if(any) parasStore(a,n,ps);
    });
  }
  /* An equation in line with the words ($ ... $) has no number; one that
     is all its paragraph holds is made a display one ($$ ... $$), which
     has. Returns what the caret is in: 'done', 'words' (an equation with
     words round it) or ''. */
  function eqInlineShow(el){
    var said='',go=[];
    paraTouched(el,true).forEach(function(p){
      var t=String(p.textContent||'').replace(/\u200b/g,'').trim();
      var m=/^\$([^$]+)\$$/.exec(t);
      if(m) go.push([p,m[1].trim()]);
      else if(/\$[^$\s][^$]*\$/.test(t)||p.querySelector('mjx-container')) said='words';
    });
    if(!go.length) return said;
    edOp(el,function(){
      go.forEach(function(x){x[0].textContent='$$ '+x[1]+' $$';});
      var r=document.createRange();
      r.selectNodeContents(go[go.length-1][0]);r.collapse(false);
      var s=window.getSelection();s.removeAllRanges();s.addRange(r);
    });
    return 'done';
  }
  function eqNumberDo(){
    var pk=eqPick(),said='';
    if(!pk){
      /* the words closed as an equation went in: the caret is still where
         it was left */
      var o=typeof selAnnot==='number'?(pres.slides[cur].annots||[])[selAnnot]:null;
      if(isLogbook()&&!activeTextEditable()&&(!o||o.flow)) lbCaretLast();
      var el=activeTextEditable();
      if(el){eqSync();pk=eqPick();}
      if(el&&!pk){said=eqInlineShow(el);if(said==='done') pk=eqPick();}
    }
    if(!pk){
      toast(said==='words'?'Only an equation on a line of its own can have a '
        +'number: put it on its own line first'
        :'Select an equation, or click in the paragraph it is in, to number it',5000);
      return false;
    }
    var on=!eqNumbered(pk);
    if(pk.ps){
      edOp(pk.el,function(){
        pk.ps.forEach(function(p){
          if(on) p.setAttribute('data-eqn','1');
          else {p.removeAttribute('data-eqn');p.removeAttribute('data-lbl');}
        });
      });
      refIdxMemo=null;refOpenMemo=null;
      if(pk.el.__jvFlush) pk.el.__jvFlush();
      markDirty();
      if(pk.el.classList.contains('lb-tx')){
        refRelabel(pk.el);
        if(typeof lbSettleSoon==='function') lbSettleSoon(0);
      }
    } else {
      pk.idx.forEach(function(i){eqNumberBox(pk.s.annots[i],on);});
      refIdxMemo=null;refOpenMemo=null;
      markDirty();
      var l=stage.querySelector('.annot-layer'),keep=pk.idx.slice();
      if(l){renderAnnots(l,pk.s);selectMany(l,keep);}
      else renderSlide();
    }
    eqnoSync();
    var n=pk.ps?pk.ps.length:pk.idx.length;
    toast(on?(n>1?n+' equations are numbered':'The equation is numbered')
      :(n>1?'The numbers are taken off':'The number is taken off'));
    return true;
  }
  /* every display formula of the file: [{a, si}] and the logbook's columns */
  function eqNumberAll(on){
    if(!pres) return;
    var n=0,lb=typeof isLogbook==='function'&&isLogbook(),tx=lb?lbTx():null;
    flushTextEdits();
    (pres.slides||[]).forEach(function(s){
      ((s&&s.annots)||[]).forEach(function(a){
        if(!refIsEq(a)) return;
        n++;eqNumberBox(a,on);
      });
    });
    if(lb){
      [''].concat(Object.keys(pres.flows||{})).forEach(function(k){
        var f=k?pres.flows[k]:pres.flow;
        if(!f||String((f.text||'')+(f.html||'')).indexOf('$$')<0) return;
        /* the column on screen, as its own step */
        if(tx&&tx._lbKey===k&&tx.__jvJ){
          edOp(tx,function(){
            paraEls(tx).filter(eqIsPara).forEach(function(p){
              n++;
              if(on) p.setAttribute('data-eqn','1');
              else {p.removeAttribute('data-eqn');p.removeAttribute('data-lbl');}
            });
          });
          if(tx.__jvFlush) tx.__jvFlush();
          return;
        }
        var ps=parasFrom(f,f.text||'',f.html||''),any=false;
        ps.forEach(function(p){
          if(paraPlain(p.h).indexOf('$$')<0) return;
          n++;any=true;
          if(on) p.eqn=1; else {delete p.eqn;delete p.lbl;}
        });
        if(any) parasStore(f,0,ps);
      });
    }
    if(!n){toast('There are no display equations in this file',5000);return;}
    refIdxMemo=null;refOpenMemo=null;
    markDirty();
    if(lb) lbRerender(); else renderSlide();
    eqnoSync();
    toast(on?(n===1?'The equation is numbered':n+' equations are numbered')
      :'Every equation number is taken off');
  }
  /* ---- the menu ------------------------------------------------------------ */
  function eqnoMenu(m){
    m.innerHTML='';
    var c=eqnoNorm(pres&&pres.eqno)||{};
    var lb=typeof isLogbook==='function'&&isLogbook();
    var secs=lb||(typeof sectionRuns==='function'&&sectionRuns().some(function(r){return r.id;}));
    function row(icon,words,more,on,fn,off){
      var b=document.createElement('button');
      b.type='button';b.className='dc-mi lb-mi eqno-mi'+(on?' on':'');
      b.innerHTML=bic(icon)+' <b></b> <span class="lb-insw"></span>';
      b.querySelector('b').textContent=words;
      b.querySelector('span').textContent=more||'';
      if(on!=null){
        b.setAttribute('role','menuitemradio');
        b.setAttribute('aria-checked',String(!!on));
      }
      if(off) b.disabled=true;
      b.addEventListener('mousedown',function(e){e.preventDefault();});
      b.addEventListener('click',function(e){
        e.stopPropagation();
        fn();
        if(on==null) overlayHide(m); else eqnoMenu(m);
      });
      m.appendChild(b);
    }
    menuHead(m,'where the number is');
    row('alignright','On the right','',!c.s,function(){eqnoSet('s','');});
    row('alignleft','On the left','',c.s==='l',function(){eqnoSet('s','l');});
    menuHead(m,'how equations are counted');
    row('numbers','1, 2, 3','through the whole file',!c.by,function(){eqnoSet('by','');});
    row('numbers','1.1, 1.2, 2.1',lb?'by Heading 1'
      :secs?'by section':'needs sections',c.by==='sec',
      function(){eqnoSet('by','sec');},!secs&&c.by!=='sec');
    menuHead(m,'how a number reads');
    var ex=c.by==='sec'?'2.1':'1';
    row('tag','('+ex+')','',!c.br,function(){eqnoSet('br','');});
    row('tag','['+ex+']','',c.br==='sq',function(){eqnoSet('br','sq');});
    row('tag',ex,'no brackets',c.br==='no',function(){eqnoSet('br','no');});
    menuHead(m,'every equation');
    row('maths','Number every equation','',null,
      function(){eqNumberAll(true);});
    row('trash','Remove every number','',null,function(){eqNumberAll(false);});
  }
  /* ---- the buttons' state ---------------------------------------------------- */
  function eqnoSync(){
    var pk=null;
    try{pk=eqPick();}catch(e){pk=null;}
    var on=eqNumbered(pk);
    ['#eq-number','#fmt-eqnum'].forEach(function(id){
      var b=$(id);
      if(!b) return;
      b.setAttribute('aria-pressed',String(on));
      b.classList.toggle('on',on);
    });
  }
  var eqnoSyncT=0;
  function eqnoSyncSoon(){
    if(eqnoSyncT) return;
    eqnoSyncT=requestAnimationFrame(function(){
      eqnoSyncT=0;
      var b=$('#eq-number'),f=$('#fmt-eqnum');
      if((b&&b.offsetParent)||(f&&f.offsetParent)) eqnoSync();
    });
  }
  /* ---- the equation editor's own row: Number this equation, its label ------- */
  function eqnoDlgBoot(){
    var dsp=$('#eq-display'),lab=dsp&&dsp.closest('label');
    if(!lab||lab.parentNode.querySelector('.eq-num')) return;
    var l2=document.createElement('label');l2.className='find-ck eq-numck';
    l2.title='Number the equation so a cross-reference can point to it';
    var ck=document.createElement('input');ck.type='checkbox';ck.className='eq-num';
    l2.appendChild(ck);
    l2.appendChild(document.createTextNode(' Number this equation'));
    lab.parentNode.insertBefore(l2,lab.nextSibling);
    /* the name references find the equation by: \eqref{eq:energy} */
    var l3=document.createElement('label');l3.className='eq-lblw';l3.hidden=true;
    l3.title='The name references use, as in \\eqref{eq:energy}';
    l3.appendChild(document.createTextNode('Label '));
    var inp=document.createElement('input');inp.type='text';inp.className='eq-lbl';
    inp.spellcheck=false;inp.autocomplete='off';inp.maxLength=64;
    inp.setAttribute('aria-label','Label');
    inp.addEventListener('keydown',function(e){
      e.stopPropagation();
      if(e.key==='Enter'){e.preventDefault();$('#eq-ok').click();}
      else if(e.key==='Escape'){e.preventDefault();$('#eq-cancel').click();}
    });
    l3.appendChild(inp);
    lab.parentNode.insertBefore(l3,l2.nextSibling);
    /* a formula of several lines, a number on each */
    var l4=document.createElement('label');l4.className='find-ck eq-linesck';l4.hidden=true;
    l4.title='Number each line of an align or gather';
    var ck4=document.createElement('input');ck4.type='checkbox';ck4.className='eq-lines';
    l4.appendChild(ck4);
    l4.appendChild(document.createTextNode(' A number on each line'));
    lab.parentNode.insertBefore(l4,l3.nextSibling);
    function show(){
      l3.hidden=!ck.checked||(!l4.hidden&&ck4.checked);
      l4.hidden=!ck.checked||!eqManyLines($('#eq-src').value);
      if(l4.hidden) ck4.checked=false;
      l3.hidden=!ck.checked||ck4.checked;
    }
    ck.addEventListener('change',show);
    ck4.addEventListener('change',show);
    $('#eq-src').addEventListener('input',show);
    $('#eq-dlg').addEventListener('eqno',show);
  }
  /* several lines of one formula: an align, a gather, an aligned */
  function eqManyLines(t){
    var re=new RegExp(REF_ENV_RE.source),m=re.exec(String(t||''));
    return !!m&&m[2].split(/\\\\/).filter(function(l){return l.trim();}).length>1;
  }
  /* a \label on each line that has none (not one that says \nonumber) */
  function eqLabelLines(t,taken){
    return String(t||'').replace(new RegExp(REF_ENV_RE.source,'g'),function(all,env,body){
      var ls=body.split(/\\\\/),k=1;
      var out=ls.map(function(l,i){
        if(!l.trim()||/\\(nonumber|notag)\b/.test(l)||/\\label\b/.test(l)
           ||/\\tag\b/.test(l)) return l;
        while(taken['eq:'+k]) k++;
        var nm='eq:'+k;taken[nm]=1;
        return l.replace(/\s*$/,'')+' \\label\x7b'+nm+'\x7d'+(i<ls.length-1?' ':'');
      });
      return '\\begin\x7b'+env+'\x7d'+out.join('\\\\')+'\\end\x7b'+env+'\x7d';
    });
  }
  /* ...and every label of the lines taken off again */
  function eqUnlabelLines(t){
    return String(t||'').replace(new RegExp(REF_ENV_RE.source,'g'),function(all){
      return all.replace(new RegExp('\\s*'+LABEL_RE.source,'g'),'');});
  }
  function eqnoBoot(){
    eqnoDlgBoot();
    ['#eq-number','#fmt-eqnum'].forEach(function(id){
      var b=$(id);
      if(!b) return;
      b.addEventListener('mousedown',function(e){e.preventDefault();});
      b.addEventListener('click',function(e){e.stopPropagation();eqNumberDo();});
    });
    var mb=$('#eq-nums'),mm=$('#eq-nums-menu');
    if(mb&&mm){
      mb.addEventListener('mousedown',function(e){e.preventDefault();});
      mb.addEventListener('click',function(e){
        e.stopPropagation();
        if(mm.hidden){eqnoMenu(mm);overlayShow(mb,mm);floatMenu(mb,mm);
          mb.setAttribute('aria-expanded','true');}
        else{overlayHide(mm);mb.setAttribute('aria-expanded','false');}
      });
    }
    document.addEventListener('selectionchange',eqnoSyncSoon);
  }
