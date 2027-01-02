/* 50b-all-text.js: All text, every text box of a presentation in one table.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- All text ----
     A screen over the editor, as the Style system is, opened from the Text
     tab: a row for each text box of the presentation, its words in a box
     wide enough to read, drawn as the slide draws them and edited in place,
     and beside them its style, size, colour and font, and where it sits.
     The filter lists only the styles the presentation uses. The size,
     colour, font and place cells are the Style system's own controls
     (dgNum, dgColCell, dgFaceCell) on the boxes themselves, so an edit here
     is an edit on the slide, and Ctrl+Z takes it back. Placement is the
     same boxes drawn on the page (50a). */
  var atxType='';   /* the style shown: '' every one, '-' boxes of none */
  function atxKey(a){
    return (a.style&&styleDef(a.style))?a.style:'-';
  }
  function atxTypeName(k){
    return k==='-'?'No style':((styleDef(k)||{}).label||k);
  }
  /* (numbered as the Style system's rows are, for dgRowKey) */
  function atxRows(){
    var out=[];
    (pres.slides||[]).forEach(function(s,si){
      (s.annots||[]).forEach(function(a,ai){
        if(a&&a.k==='text') out.push({a:a,si:si,ai:ai});
      });
    });
    return out;
  }
  /* the styles in use, in the Style system's order, then boxes of none */
  function atxTypes(rows){
    var has={};
    rows.forEach(function(r){has[atxKey(r.a)]=1;});
    var out=styleOrder().filter(function(id){return has[id];});
    if(has['-']) out.push('-');
    return out;
  }
  function atxClose(){
    var ov=$('#deck-alltext');
    if(!ov) return;
    /* the box being typed in keeps its words: a focused node taken out of
       the page gets no blur */
    var ae=document.activeElement;
    if(ae&&ov.contains(ae)&&ae.__jvFlush) ae.__jvFlush();
    ov.remove();dgAgain=null;
    document.removeEventListener('keydown',atxKeyDown,true);
  }
  function atxKeyDown(e){
    if(!$('#deck-alltext')||e.key!=='Escape') return;
    e.preventDefault();e.stopPropagation();
    atxClose();
  }
  /* the box on its slide, selected */
  function atxGo(r){atxClose();plcGo(r);}
  /* The words, edited where they are shown. The paragraphs are drawn by
     the slide's own drawer and read back by its own reader (paraCommit),
     so lists, levels and runs survive the edit. `__jvA` and `__jvFlush`
     make it an editor of its own box: B, I and U on the ribbon's keys
     change these words, never the box selected on the slide. A Markdown
     box and an equation are their source, typed as it is. */
  function atxWords(r){
    var shut=dgShut(r);
    var a=r.a,st=a.style?styleDef(a.style):null;
    var col=a.color||(st&&st.color),fam=a.font||(st&&st.font);
    var el,same;
    if(a.md||a.maths){
      el=document.createElement('textarea');
      el.className='atx-w atx-src';el.value=a.ph?'':String(a.text||'');
      el.rows=Math.min(12,Math.max(2,el.value.split('\n').length));
      el.defaultValue=el.value;
      same=function(){return el.value===el.defaultValue;};
      el.addEventListener('change',function(){
        a.text=el.value;delete a.ph;dgEdited([r]);});
    } else {
      el=document.createElement('div');
      el.className='atx-w';el.contentEditable='true';el.spellcheck=true;
      /* a placeholder's prompt is not words on the slide: its row is
         empty, and stands for the box to be filled from here */
      if(!a.ph) parasDraw(el,parasOf(a,0));
      var was=el.innerHTML;
      same=function(){return el.innerHTML===was;};
      el.__jvA=a;
      el.__jvFlush=function(){
        if(el.innerHTML===was||(a.ph&&!el.textContent.trim())) return;
        delete a.ph;
        paraCommit(a,0,el);
        was=el.innerHTML;
        dgEdited([r]);
      };
      el.addEventListener('focusout',function(){el.__jvFlush();});
    }
    el.dataset.ck='words:'+dgRowKey(r);
    if(shut){
      if(a.md||a.maths) el.readOnly=true; else el.contentEditable='false';
      el.title=atxWhyShut(r);
    }
    el.setAttribute('aria-label','The words of this box, slide '
      +slideNoSay(r.si));
    el.style.color=tokVal(col||'@ink');
    if(fam) el.style.fontFamily=fontCss(fam);
    if(a.b||(st&&st.b)) el.style.fontWeight='700';
    if(a.i||(st&&st.i)) el.style.fontStyle='italic';
    if(a.align) el.style.textAlign=a.align;
    el.addEventListener('keydown',function(e){
      if(e.key!=='Escape') dgKeys(e,same());});
    return el;
  }
  function atxWhyShut(r){
    return slideReadOnly(pres.slides[r.si])
      ?'Slide '+slideNoSay(r.si)+' is read only here':'Locked on its slide';
  }
  /* the style it wears, and the others it could */
  function atxStyleCell(r){
    var sel=document.createElement('select'),now=atxKey(r.a);
    sel.className='dgt-face dgt-facesel';
    (now==='-'?['-']:[]).concat(styleOrder()).forEach(function(k){
      var o=document.createElement('option');
      o.value=k;o.textContent=atxTypeName(k);sel.appendChild(o);
    });
    sel.value=now;
    sel.title='Style';
    sel.dataset.ck='style:'+dgRowKey(r);
    sel.disabled=dgShut(r);
    sel.addEventListener('keydown',function(e){dgKeys(e,true);});
    sel.addEventListener('change',function(){
      applyStyleTo(r.a,sel.value);dgEdited([r]);});
    return sel;
  }
  function atxTable(ov){
    var was=dgHeld(ov);
    atxDraw(ov);
    dgHeldBack(ov,was);
  }
  function atxDraw(ov){
    var host=ov.querySelector('#atx-body');
    if(!host) return;
    var top=host.scrollTop;
    host.innerHTML='';
    var all=atxRows(),types=atxTypes(all);
    dgMeasurePins(all);
    if(atxType&&types.indexOf(atxType)<0) atxType='';
    var rows=atxType?all.filter(function(r){return atxKey(r.a)===atxType;}):all;
    var sel=ov.querySelector('#atx-type');
    if(sel){
      sel.innerHTML='';
      [['','Every style']].concat(types.map(function(k){
        return [k,atxTypeName(k)];})).forEach(function(p){
        var o=document.createElement('option');
        o.value=p[0];o.textContent=p[1];sel.appendChild(o);
      });
      sel.value=atxType;
    }
    var n=ov.querySelector('#atx-n');
    if(n) n.textContent=rows.length+' text box'+(rows.length===1?'':'es')
      +(atxType?' of '+all.length:'');
    if(!rows.length){
      host.appendChild(pfEl('p','atx-none','No text boxes yet.'));
      return;
    }
    var t=document.createElement('table');t.className='atx-t';t.id='atx-t';
    var hr=document.createElement('tr');
    ['Slide','Words','Style','Size (pt)','Colour','Font','X (mm)','Y (mm)',
      'Width (mm)'].forEach(function(h){
        var th=document.createElement('th');th.textContent=h;hr.appendChild(th);});
    var th0=document.createElement('thead');th0.appendChild(hr);t.appendChild(th0);
    var tb=document.createElement('tbody');
    rows.forEach(function(r){
      var tr=document.createElement('tr');tr.className='atx-row';
      function td(node,cls){
        var c=document.createElement('td');
        if(cls) c.className=cls;
        if(node) c.appendChild(node);
        tr.appendChild(c);
        return c;
      }
      var gb=document.createElement('button');
      gb.type='button';gb.className='plc-chip';
      gb.textContent=slideNoSay(r.si);
      if(dgShut(r)) gb.insertAdjacentHTML('beforeend',bic('lock'));
      gb.dataset.ck='go:'+dgRowKey(r);
      gb.title='Go to this box on slide '+slideNoSay(r.si)
        +(dgShut(r)?'. '+atxWhyShut(r):'');
      gb.addEventListener('click',function(e){e.stopPropagation();atxGo(r);});
      td(gb,'atx-si');
      td(atxWords(r),'atx-wc');
      td(atxStyleCell(r),'atx-tyc');
      td(dgNum(r,'size'),'atx-num');
      td(dgColCell(r,'color',false),'atx-colc');
      td(dgFaceCell(r),'atx-face');
      td(dgNum(r,'x'),'atx-num');
      td(dgNum(r,'y'),'atx-num');
      td(dgNum(r,'w'),'atx-num');
      tb.appendChild(tr);
    });
    t.appendChild(tb);
    host.appendChild(t);
    host.scrollTop=top;
  }
  function openAllText(){
    atxClose();
    if(typeof dgClose==='function') dgClose();
    var ov=document.createElement('div');
    ov.className='deck-design deck-alltext';ov.id='deck-alltext';
    ov.setAttribute('role','dialog');ov.setAttribute('aria-label','All text');
    ov.innerHTML='<div class="dh-head">'
      +'<span class="dh-t">All text in “'+esc(pres.name||'this presentation')
      +'”</span><span class="atx-n" id="atx-n"></span>'
      +'<span class="deck-spring"></span>'
      +'<label class="atx-tl" for="atx-type">Style</label>'
      +'<select class="rbn-sel atx-type" id="atx-type"></select>'
      +'<button class="dbtn" id="atx-place" title="See where these boxes sit '
      +'on the page">'+bic('layouts')+' Placement</button>'
      +'<button class="dbtn" id="atx-close">'+bic('exit')+' Close</button>'
      +'</div><div class="atx-body" id="atx-body"></div>';
    /* the words are drawn on the page's colour, so white words on a dark
       slide read as they do there (the screen is mounted outside .deck) */
    try{ov.style.setProperty('--page-bg',
      getComputedStyle(deckEl).getPropertyValue('--page-bg')||deckPageBg());
    }catch(err){}
    document.body.appendChild(ov);
    ov.querySelector('#atx-close').addEventListener('click',atxClose);
    var sel=ov.querySelector('#atx-type');
    sel.addEventListener('change',function(){atxType=sel.value;atxTable(ov);});
    ov.querySelector('#atx-place').addEventListener('click',function(){
      atxClose();
      openDesignAt(!atxType?'obj:text':atxType==='-'?'obj:loose':atxType,
        'place');
    });
    dgAgain=paneRebuild(ov,function(){if(ov.isConnected) atxTable(ov);});
    document.addEventListener('keydown',atxKeyDown,true);
    atxTable(ov);
  }
  /* undo and redo with the screen open: the rows are drawn again from the
     boxes as they now are */
  function atxHistSync(){
    var ov=$('#deck-alltext');
    if(ov) atxTable(ov);
  }
  /* The Text tab's Contents: All text, and in a project the project's All
     images narrowed to this presentation (pjtPaneSync shows it) */
  function allTextBoot(){
    var b=$('#dsg-alltext');
    if(b) b.addEventListener('click',function(){if(pres) openAllText();});
    var ai=$('#dsg-allimages');
    if(ai) ai.addEventListener('click',function(){
      var bn=projOn();
      if(!bn||!pres) return;
      picAllQ='';picAllIn='d:'+pres.name;
      projTabShow(bn,'g:images');
    });
  }
