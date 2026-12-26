/* 47h-steps-pane.js: the pane where an equation's and a shape's steps are
   made.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- The Steps pane ----
     An equation's steps are its lines, one under another, each a box of
     LaTeX. The line being typed is the one on the slide, and Enter writes
     the next. A shape's are numbers, and what one is like is changed on the
     slide, with whatever changes a shape.

     The buttons they have in common with a chart's, and how a step comes,
     are chsChips, chsActs and chsHow (47c); a chart's steps are in the
     Chart pane. */
  var stpPaneAt=null;            /* the object the pane is about */
  function stpPaneItem(){
    var s=pres.slides[cur],a=s&&typeof selAnnot==='number'
      ?(s.annots||[])[selAnnot]:null;
    return a&&chsOk()&&selIdxs().length===1&&stpCan(a)?a:null;
  }
  function stpPaneShow(on){
    if(on){paneShow('stppane');stpPaneSync(true);} else paneHide('stppane');}
  function stpPaneSync(now){
    var p=$('#stppane'),body=$('#stppane-body');
    if(!p||p.hidden||!body||chsWaits(stpPaneSync)) return;
    var a=stpPaneItem(),at=document.activeElement;
    if(!p.contains(at)) at=null;
    /* never under the caret (chartPaneSync): a line that is being typed
       stays, and what is under the lines is about the step that is lit */
    if(now!==true&&a&&a===stpPaneAt&&at&&at.classList.contains('np-goal')){
      if(!at.closest('.chs-how')){stpPaneLit(a);stpPaneRest(a);}
      return;
    }
    $$('.stp-tex',body).forEach(function(t){t._put(true);});
    stpPaneAt=a;
    if(!a){paneHide('stppane');return;}
    var down=body.scrollTop,eq=isMaths(a),ui=cpKit(body,null);
    body.innerHTML='';
    var list=ui.row();
    list.className+=eq?' stp-lines':' chs-row';
    var acts=eq?ui.row():list;
    chsChips(a,list,function(host,words,on,fn,tip,key){
      var k=/^chs-(\d+)$/.exec(key);
      if(!k||!eq&&!isShp(a)) return ui.btn(acts,words,on,fn,tip,key);
      if(!eq){
        var v=stpAt(a,+k[1]),b=ui.btn(list,words,on,fn,tip,key);
        b.classList.add('stp-shp');
        if(isShp(v)) b.appendChild(shapeIcon(v.shape||'rect',v.rings));
        return b;
      }
      var line=document.createElement('div');line.className='stp-line';
      list.appendChild(line);
      b=ui.btn(line,words,on,fn,tip,key);
      line.appendChild(stpField(a,+k[1]));
      return b;
    },0,eq);
    chsActs(a,ui,acts);
    chsHowBox(body);
    stpPaneRest(a);
    $$('.stp-tex',body).forEach(function(t){t._fit();});
    body.scrollTop=down;
    var same=at&&at.localName==='button'&&at.dataset.ck
      &&body.querySelector('[data-ck="'+at.dataset.ck+'"]');
    if(same) same.focus();
  }
  /* the number of the step on the slide */
  function stpPaneLit(a){
    var on='chs-'+chsCur(a);
    $$('#stppane-body [data-ck^="chs-"]').forEach(function(b){
      if(!/\d$/.test(b.dataset.ck)) return;
      b.classList.toggle('on',b.dataset.ck===on);
      b.setAttribute('aria-pressed',String(b.dataset.ck===on));});
  }
  /* what is asked of the step that is lit */
  function stpPaneRest(a){
    var box=$('#stppane-body .chs-how'); if(!box) return;
    var ui=cpKit(box,function(fn){fn(a);markDirty();renderSlide();});
    box.innerHTML='';
    chsHow(a,ui);
    var r=ui.row();
    if(isMaths(a)) ui.btn(r,'Equation editor',false,function(){
      window.SemDeckEquation(chsIdx(a));},
      'Its symbols, fractions and brackets, for this step','stp-eq');
    if(isShp(a)){
      var b=ui.btn(r,'Another shape',false,function(){
        var m=document.createElement('div');
        m.className='sh-menu shape-menu';m.id='stp-shapes';
        shpGalleryFill(m,b);
        overlayMount(b,m);
      },'Every shape there is, for this step','stp-shape');
      b.setAttribute('aria-haspopup','menu');
    }
    if(stpPlaces(a)) ui.btn(r,'Every step here',false,function(){
      stpGather(a);},'Give every step the place and size of the one on the '
        +'slide','stp-here');
  }

  /* ---- A line of an equation ----
     The LaTeX of step k. What is typed is on the slide a moment later, and
     the visit is one undo step, as typing in a text box is. */
  function stpField(a,k){
    var t=document.createElement('textarea'),was=eqUnwrap(stpAt(a,k).text);
    var said=was.tex,opened=said,timer=0;
    t.className='np-goal stp-tex';t.rows=1;t.spellcheck=false;
    ['autocomplete','autocorrect','autocapitalize'].forEach(function(q){
      t.setAttribute(q,'off');});
    t.value=said;t.dataset.ck='stl-'+k;
    t.placeholder='LaTeX, such as x^2 = 4';
    t.setAttribute('aria-label','Step '+chsNo(a,k)+', as LaTeX');
    t._fit=function(){
      t.style.height='auto';t.style.height=t.scrollHeight+2+'px';};
    /* MathJax says nothing of what it cannot read: that has a red box, or
       is left as it was typed */
    function judge(){
      var el=chsCur(a)===k?chsEl(a):null,now=said;
      if(el) Promise.resolve(typeset(el)).then(function(){
        if(said!==now||!window.MathJax||!MathJax.typesetPromise) return;
        var bad=!!now.trim()&&(!el.querySelector('mjx-container')
          ||!!el.querySelector('mjx-merror'));
        t.setAttribute('aria-invalid',String(bad));
        t.title=bad?'Not LaTeX yet: check its braces and backslashes':'';
      });
    }
    /* what is typed, in its step, whichever step is on the slide */
    t._put=function(done){
      clearTimeout(timer);
      if(t.value!==said){
        said=t.value;
        stpAs(a,k,function(){
          a.text=eqWrap(said.trim(),was.display);delete a.html;});
        if(chsIdx(a)>=0) renderSlide();
        judge();
        if(!done) markDirty(true);
      }
      if(done&&said!==opened){opened=said;markDirty();}
    };
    t.addEventListener('input',function(){
      t._fit();clearTimeout(timer);
      timer=setTimeout(t._put,180);});
    t.addEventListener('focus',function(){
      chsHalt();
      if(chsCur(a)!==k) chsGoTo(a,k);});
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
      stpWrite(a,k,l.slice(1).map(function(q){
        return {text:eqWrap(q,was.display)};}),t);
    });
    t.addEventListener('keydown',function(e){
      keysHeld(e);
      if(e.altKey||e.ctrlKey||e.metaKey||e.isComposing) return;
      if(e.key==='Escape'){e.preventDefault();t.blur();return;}
      if(e.key==='Enter'&&!e.shiftKey){
        e.preventDefault();
        if(t.value.trim()) stpWrite(a,k,[{}],t);
        return;
      }
      var at=t.selectionStart,one=at===t.selectionEnd;
      if(e.key==='Backspace'&&!t.value&&k>chsFirst(a)){
        e.preventDefault();t._put(true);t.blur();
        chsTakeOut(a,k);stpCaret(k-1);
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
