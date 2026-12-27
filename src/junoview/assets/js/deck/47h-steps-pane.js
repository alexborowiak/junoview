/* 47h-steps-pane.js: the pane where the steps of an equation, a shape and a
   text box are made, and the lines of an equation.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- The Steps pane ----
     The steps box (47n) of the one object that is selected. A chart has its
     box in a tab of the Chart pane, beside all that a step may change, so
     with a chart selected it is that pane that is open. */
  function stpPaneItem(){
    var s=pres.slides[cur],a=s&&typeof selAnnot==='number'
      ?(s.annots||[])[selAnnot]:null;
    return a&&chsOk()&&selIdxs().length===1&&(a.k==='chart'||stpHas(a))
      ?a:null;
  }
  function stpPaneShow(on){
    var box=$('#stppane-body .chs-box');
    if(on){paneShow('stppane');stpPaneSync();return;}
    if(box) chsBoxFlush(box);
    paneHide('stppane');
  }
  function stpPaneSync(){
    var p=$('#stppane'),body=$('#stppane-body');
    if(!p||p.hidden||!body||chsWaits(stpPaneSync)) return;
    var a=stpPaneItem(),box=body.querySelector('.chs-box');
    if(a&&a.k!=='chart'){
      if(!box){
        body.textContent='';
        box=body.appendChild(mmdEl('div','chs-box'));
      }
      chsBox(box,a);
      return;
    }
    if(box) chsBoxFlush(box);
    p.classList.remove('code');
    body.textContent='';
    if(a){showChartPane(true,'steps');return;}
    if(!chsOk()){paneHide('stppane');return;}
    body.appendChild(mmdEl('p','scr-note','Select one chart, equation, shape '
      +'or text box on the slide, to make what it turns into.'));
  }

  /* ---- The lines of an equation ----
     One under another, as a derivation is written: the one on the slide as
     its LaTeX, to type in, and the others as they look. Enter in a line
     writes the next. */
  function stpLines(u,a){
    var list=chsShown(a),k=chsCur(a),many=chsOf(a).length>0;
    while(u.cards.length>list.length) u.cards.pop().el.remove();
    if(!u.addCard){
      u.addCard=chsKey(mmdEl('button','stp-add'),'chs-add');
      u.addCard.innerHTML=bic('plus')+' Add a line';
      u.addCard.title='What it turns into on the next click. Enter in a line '
        +'does the same';
      u.addCard.addEventListener('click',function(){
        chsBoxFlush(u.host);
        chsAdd(u.a,chsOf(u.a).length);});
    }
    list.forEach(function(e,at){
      var c=u.cards[at],lit=e.i===k||e.from<=k&&k<=e.to,first=e.from||e.i;
      if(!c||c.k!==e.i||!c.ta._is()){
        var n=stpLine(u,e.i),
          keys=c&&c.no===document.activeElement;
        if(c) c.el.replaceWith(n.el);
        if(keys) n.no.focus();     /* the keyboard was on its number */
        c=u.cards[at]=n;
      }
      c.e=e;
      c.el.classList.toggle('on',lit);
      c.no.classList.toggle('on',lit);
      c.no.setAttribute('aria-pressed',String(lit));
      c.no.firstChild.textContent=chsNo(a,first)
        +(e.to?'\u2013'+chsNo(a,e.to):'');
      c.no.lastChild.textContent=many?chsComes(a,first):'';
      c.no.title=(first<chsFirst(a)?'':'Step '+c.no.firstChild.textContent
        +': ')+chsSay(a,e.to||e.i);
      if(c.el.parentNode!==u.list) u.list.appendChild(c.el);
      c.ta._fit();
    });
    if(u.list.lastChild!==u.addCard) u.list.appendChild(u.addCard);
  }
  /* one of them: its number and how it comes, what it looks like, and its
     LaTeX */
  function stpLine(u,i){
    var c={k:i,el:mmdEl('div','stp-line'),e:{i:i}},
      no=c.no=c.el.appendChild(chsKey(mmdEl('button','stp-no'),'chs-'+i)),
      cell=c.el.appendChild(mmdEl('div','stp-cell'));
    no.appendChild(mmdEl('b'));no.appendChild(mmdEl('span'));
    no.addEventListener('click',function(){chsCardGo(u,c.e);});
    c.tx=cell.appendChild(mmdEl('div','stp-tx'));
    c.ta=cell.appendChild(stpField(u,i));
    c.bad=cell.appendChild(mmdEl('div','stp-bad'));
    c.bad.hidden=true;c.bad.setAttribute('role','status');
    /* pressed, it is there to be written in */
    c.tx.addEventListener('mousedown',function(e){
      e.preventDefault();c.ta.focus();
      c.ta.setSelectionRange(c.ta.value.length,c.ta.value.length);});
    stpLook(c,c.ta.value);
    return c;
  }
  /* What a line looks like. One that is not LaTeX yet is left as it was
     typed, and says what is wrong with it while it is typed in. */
  function stpLook(c,tex){
    c.tx.textContent=tex.trim()?'\\('+tex.trim()+'\\)':'';
    if(!tex.trim()){stpWrong(c,'');return;}
    Promise.resolve(typeset(c.tx)).then(function(){
      if(!c.tx.isConnected&&!c.el.parentNode) return;
      if(!window.MathJax||!MathJax.typesetPromise) return;
      var bad=c.tx.querySelector('mjx-merror');
      stpWrong(c,bad?(bad.getAttribute('data-mjx-error')
          ||'Something in it is not LaTeX')
        :c.tx.querySelector('mjx-container')?'':'Something in it is not LaTeX');
    });
  }
  function stpWrong(c,why){
    c.ta.setAttribute('aria-invalid',String(!!why));
    c.bad.hidden=!why;
    c.bad.textContent=why?'Not LaTeX yet: '
      +why.replace(/^./,function(x){return x.toLowerCase();}):'';
    c.el.classList.toggle('bad',!!why);
  }
  /* The LaTeX of step k. What is typed is on the slide a moment later, and
     the visit is one undo step, as typing in a text box is. */
  function stpField(u,k){
    var t=document.createElement('textarea'),was=eqUnwrap(stpAt(u.a,k).text);
    var said=was.tex,opened=said,timer=0;
    t.className='np-goal stp-tex';t.rows=1;t.spellcheck=false;
    ['autocomplete','autocorrect','autocapitalize'].forEach(function(q){
      t.setAttribute(q,'off');});
    t.value=said;t.dataset.ck='stl-'+k;
    t.placeholder='LaTeX, such as x^2 = 4';
    t.setAttribute('aria-label','Step '+chsNo(u.a,k)+', as LaTeX');
    t._fit=function(){
      t.style.height='auto';
      if(t.scrollHeight) t.style.height=t.scrollHeight+2+'px';};
    /* is it what the step says now? One with the caret in it is let be. */
    t._is=function(){
      return t===document.activeElement
        ||said===eqUnwrap(stpAt(u.a,k).text).tex;};
    function mine(){
      return u.cards.filter(function(c){return c.ta===t;})[0];}
    /* what is typed, in its step, whichever step is on the slide */
    t._put=function(done){
      clearTimeout(timer);
      var a=u.a,c=mine();
      if(t.value!==said){
        said=t.value;
        stpAs(a,k,function(){
          a.text=eqWrap(said.trim(),was.display);delete a.html;});
        if(chsIdx(a)>=0) renderSlide();
        if(c) stpLook(c,said);
        if(!done) markDirty(true);
      }
      if(done&&said!==opened){opened=said;markDirty();}
    };
    t.addEventListener('input',function(){
      t._fit();clearTimeout(timer);
      timer=setTimeout(t._put,180);});
    t.addEventListener('focus',function(){
      chsHalt();
      if(chsCur(u.a)!==k) chsGoTo(u.a,k);});
    /* the pane is drawn again once the caret is where it was going */
    t.addEventListener('blur',function(){
      var held=chsHeld;
      if(t.value===said&&said===opened) return;
      chsHeld=held||[];
      try{t._put(true);}finally{if(!held) chsLetGo();}
    });
    t.addEventListener('paste',function(e){
      /* a derivation, a line of it to a step, with nothing of how the lines
         were lined up */
      var x=e.clipboardData?e.clipboardData.getData('text/plain'):'',
        l=/\\begin\b/.test(x)?[]:x.split(/\r?\n/).map(function(q){
          return eqUnwrap(eqUnwrap(q).tex.replace(/\s*\\\\(\[[^\]]*\])?$/,'')
            .replace(/\\?&/g,function(m){return m==='&'?'':m;})).tex;
        }).filter(Boolean);
      if(l.length<2) return;
      e.preventDefault();
      t.setRangeText(l[0],t.selectionStart,t.selectionEnd,'end');
      stpWrite(u.a,k,l.slice(1).map(function(q){
        return {text:eqWrap(q,was.display)};}),t);
    });
    t.addEventListener('keydown',function(e){
      keysHeld(e);
      if(e.altKey||e.ctrlKey||e.metaKey||e.isComposing) return;
      if(e.key==='Escape'){e.preventDefault();t.blur();return;}
      if(e.key==='Enter'&&!e.shiftKey){
        e.preventDefault();
        if(t.value.trim()) stpWrite(u.a,k,[{}],t);
        return;
      }
      var at=t.selectionStart,one=at===t.selectionEnd;
      if(e.key==='Backspace'&&!t.value&&k>chsFirst(u.a)){
        e.preventDefault();t._put(true);t.blur();
        chsTakeOut(u.a,k);stpCaret(k-1);
      } else if(e.key==='ArrowUp'&&one&&t.value.lastIndexOf('\n',at-1)<0
        &&stpCaret(k-1)
        ||e.key==='ArrowDown'&&one&&t.value.indexOf('\n',at)<0
        &&stpCaret(k+1)) e.preventDefault();
    });
    return t;
  }
  /* the caret at the end of line k, if there is one; a line just made is
     the one before it, picked whole: typing writes another, and an arrow
     key keeps it to be changed */
  function stpCaret(k,made){
    var t=$('#stppane-body [data-ck="stl-'+k+'"]'); if(!t) return false;
    t.focus();
    t.setSelectionRange(made?0:t.value.length,t.value.length);
    return true;
  }
  /* steps written in after the k-th, from its line, and the caret in the
     last of them */
  function stpWrite(a,k,list,t){
    t._put(true);t.blur();
    chsEdit(a,k+list.length,function(){
      if(!Array.isArray(a.states)) a.states=[];
      a.states.splice.apply(a.states,[k,0].concat(list));});
    stpCaret(k+list.length,!list[0].text);
  }

  /* ---- Where the steps are ----
     Each may have a place and a size of its own */
  function stpBoxKeys(a){
    return ['x','y','w','rot'].concat(chsOf(stpBare(a)).some(function(st){
      return st&&st.k;})?[]:['h','fh']);}
  function stpPlaces(a){
    var q=stpBoxKeys(a);
    return chsOf(stpBare(a)).some(function(st){
      return st&&q.some(function(k){return k in st;});});
  }
  function stpGather(a){
    var k=chsCur(a),v=stpAt(a,k);
    chsEdit(a,k,function(){
      stpBoxKeys(a).forEach(function(q){
        if(v[q]==null) delete a[q]; else a[q]=v[q];
        chsOf(a).forEach(function(st){if(st) delete st[q];});});});
  }
