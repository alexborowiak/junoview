/* 57h3-logbook-letters.js: hyphenation and drop caps in a logbook.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Hyphenation ----
     Automatic: words at a line's end are broken where the document's
     language breaks them (`pres.lbhy`), by the browser's own dictionary
     (CSS hyphens:auto, which needs to know the language). `pres.lblang`
     is set to the browser's language when hyphenation is turned on, so
     the document breaks at the same words for whoever opens it, and is
     changed on the same menu. Headings, contents, tables and code are
     never hyphenated. An optional hyphen (U+00AD, Word's Ctrl+-) is a
     character of the words: it shows where a word breaks at it, with
     hyphenation on or off. */
  var LB_LANGS=[['en-GB','English (UK)'],['en-US','English (US)'],
    ['af','Afrikaans'],['eu','Basque'],['bg','Bulgarian'],['hr','Croatian'],
    ['cs','Czech'],['da','Danish'],['nl','Dutch'],['et','Estonian'],
    ['fr','French'],['gl','Galician'],['de','German'],['el','Greek'],
    ['hu','Hungarian'],['ga','Irish'],['it','Italian'],['la','Latin'],
    ['lv','Latvian'],['lt','Lithuanian'],['nb','Norwegian (Bokmål)'],
    ['nn','Norwegian (Nynorsk)'],['pt','Portuguese'],['ru','Russian'],
    ['sk','Slovak'],['sl','Slovenian'],['es','Spanish'],['sv','Swedish'],
    ['uk','Ukrainian'],['cy','Welsh']];
  function lbLangOk(v){
    return typeof v==='string'&&/^[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8}){0,3}$/.test(v)?v:'';
  }
  /* the language of the list nearest to one a browser or a file names */
  function lbLangFit(v){
    v=lbLangOk(v);
    if(!v) return 'en-GB';
    var lo=v.toLowerCase(),base=lo.split('-')[0],hit='';
    LB_LANGS.forEach(function(x){if(x[0].toLowerCase()===lo) hit=x[0];});
    if(hit) return hit;
    if(base==='en') return (lo==='en'||lo.indexOf('en-us')===0)?'en-US':'en-GB';
    if(base==='no') return 'nb';
    LB_LANGS.forEach(function(x){if(x[0]===base) hit=base;});
    return hit||v;
  }
  function lbLangName(v){
    var n='';
    LB_LANGS.forEach(function(x){if(x[0]===v) n=x[1];});
    return n||v;
  }
  function lbLang(){
    return lbLangOk(pres&&pres.lblang)
      ||lbLangFit((typeof navigator!=='undefined'&&navigator.language)||'');
  }
  /* the column in its language, its words broken or not (lbDress) */
  function lbLangDress(tx){
    var on=!!(pres&&pres.lbhy),want=on?lbLang():lbLangOk(pres&&pres.lblang);
    if(tx.classList.contains('lb-hyph')!==on) tx.classList.toggle('lb-hyph',on);
    if((tx.getAttribute('lang')||'')!==want){
      if(want) tx.setAttribute('lang',want); else tx.removeAttribute('lang');}
  }
  /* changed: every page laid out again, the caret where it was */
  function lbHyphRelay(){
    lbEnsure();
    markDirty();
    lbRelayoutAll();
    lbRerender();
  }
  function lbHyphSet(on){
    if(!!pres.lbhy===!!on) return;
    lbFileBefore();
    if(on){
      pres.lbhy=1;
      if(!lbLangOk(pres.lblang)) pres.lblang=lbLang();
    } else delete pres.lbhy;
    lbHyphRelay();
    toast(on?'Words are hyphenated in '+lbLangName(pres.lblang)
      :'Words are not hyphenated',5000);
  }
  function lbLangForm(){
    var el=lbEditor(),keep=el?keepTypingAt(el):null,now=lbLang(),
      ops=LB_LANGS.slice();
    if(!ops.some(function(x){return x[0]===now;})) ops.unshift([now,now]);
    askText({title:'Language',what:'The language the words are broken in',
      rows:[{k:'l',label:'Language',type:'select',value:now,options:ops}],
      ok:'Set the language'},function(v){
      if(v&&lbLangOk(v.l)&&v.l!==pres.lblang){
        flushTextEdits();
        pres.lblang=v.l;
        lbHyphRelay();
      }
      if(keep) keep(function(){});
    });
  }
  function lbHyphBoot(){
    var b=$('#lb-hyph'),m=$('#lb-hyph-menu');
    if(!b||!m) return;
    function item(label,title,role,fn){
      var it=document.createElement('button');it.type='button';
      it.className='dc-mi'+(role?' lb-tickmi':'');
      if(role) it.setAttribute('role',role);
      it.textContent=label;it.title=title;
      it.addEventListener('mousedown',function(e){e.preventDefault();});
      it.addEventListener('click',function(){
        overlayHide(m);b.setAttribute('aria-expanded','false');fn();});
      m.appendChild(it);
      return it;
    }
    var off=item('Off','Words are never broken at the end of a line',
      'menuitemradio',function(){lbHyphSet(false);});
    var auto=item('Automatic','Words are broken at the end of a line where their '
      +'language breaks them. Headings, tables and code are not',
      'menuitemradio',function(){lbHyphSet(true);});
    var lang=item('Language…','The language the words are broken in','',lbLangForm);
    item('Optional hyphen here','A place the word the caret is in may break: a '
      +'hyphen shows only when the word breaks there','',function(){
      lbInsText('­');});
    b.addEventListener('mousedown',function(e){e.preventDefault();lbInsKeep();});
    b.addEventListener('click',function(e){
      e.stopPropagation();
      if(m.hidden){
        off.setAttribute('aria-checked',String(!pres.lbhy));
        auto.setAttribute('aria-checked',String(!!pres.lbhy));
        lang.textContent='Language: '+lbLangName(lbLang())+'…';
        overlayShow(b,m);floatMenu(b,m);b.setAttribute('aria-expanded','true');
      } else{overlayHide(m);b.setAttribute('aria-expanded','false');}
    });
  }
  /* ---- Drop caps ----
     A paragraph's first letter as tall as two, three or four of its
     lines: dropped into them, or in the margin beside them. Stored as `dc`
     on the paragraph ("d3", "m2") and nothing else: the words are
     unchanged and the browser draws the letter (CSS initial-letter,
     deck.css), so it is typed over, searched, copied and spelt as the
     letter it is. In the margin, the letter's own width is taken off in
     front of it (--dcw, worked out from the type), which leaves the lines
     where they were. The lines beside it are one block: a page never ends
     among them (57h2). */
  var LB_DC=/^[dm][2-4]$/;
  var LB_DCS=[['','None'],['d2','Dropped, 2 lines'],['d3','Dropped, 3 lines'],
    ['d4','Dropped, 4 lines'],['m2','In margin, 2 lines'],
    ['m3','In margin, 3 lines'],['m4','In margin, 4 lines']];
  /* what the browser makes a first letter of: the letter, and a quotation
     mark or a bracket before or after it */
  var LB_DC_LETTER=/^[\p{Ps}\p{Pe}\p{Pi}\p{Pf}\p{Po}]*[\p{L}\p{N}][\p{Ps}\p{Pe}\p{Pi}\p{Pf}\p{Po}]*/u;
  function lbDcLetter(t){
    var m=LB_DC_LETTER.exec(String(t||'').replace(/^[​\s]+/,''));
    return m?m[0]:'';
  }
  var lbDcPen=null,lbDcMemo={};
  /* how wide that letter is drawn over n lines of type `fs` px, in ems of
     its paragraph: its ink, not its advance, is what the browser sets */
  function lbDcWide(ch,n,lh,fs){
    var fam='sans-serif';
    try{
      var tx=lbTx()||deckEl;
      if(tx) fam=getComputedStyle(tx).fontFamily||fam;
    }catch(e){}
    var key=[ch,n,lh,fs,fam].join('|');
    if(lbDcMemo[key]!=null) return lbDcMemo[key];
    var w=0;
    try{
      var pen=lbDcPen=lbDcPen||document.createElement('canvas').getContext('2d');
      pen.font='100px '+fam;
      var cap=(pen.measureText('H').actualBoundingBoxAscent||70)/100;
      /* the size that makes a capital reach from the first line's capitals
         down to the last line's foot */
      pen.font=(fs*((n-1)*lh+cap)/cap).toFixed(2)+'px '+fam;
      var m=pen.measureText(ch);
      w=Math.ceil(m.actualBoundingBoxRight)+Math.ceil(m.actualBoundingBoxLeft);
    }catch(e){}
    if(!(w>0)) w=fs*n*0.7;
    /* (a hair less, so the lines are never drawn into the margin) */
    return (lbDcMemo[key]=Math.max(0,Math.round((w-0.5)/fs*100)/100));
  }
  /* what a paragraph wears for it (paraCss): its words `t` */
  function lbDcCss(p,t){
    var dc=String(p.dc||'');
    if(!LB_DC.test(dc)||dc.charAt(0)!=='m') return '';
    var ch=lbDcLetter(t);
    if(!ch) return '';
    var b=lbBodyOf((pres&&pres.slides||[])[0])||{},
      lh=paraLh(p.lh)?paraLh(p.lh)*1.2:(b.lh||LB_LH),
      fs=pageOf((pres&&pres.slides||[])[0]).mm[1]/25.4*96*(b.size||LB_SIZE)/100;
    return '--dcw:'+lbDcWide(ch,+dc.charAt(1),lh,fs)+'em;';
  }
  /* the words of a paragraph from its drop cap's letter on: the browser
     says the letter is a line above where it draws it */
  function lbDcSkip(el,rg){
    if(!el.hasAttribute('data-dc')) return;
    var w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT),n=w.nextNode();
    while(n&&!n.nodeValue.replace(/[​\s]/g,'')) n=w.nextNode();
    if(!n) return;
    var lead=/^[​\s]*/.exec(n.nodeValue)[0].length,
      len=lbDcLetter(n.nodeValue).length;
    if(len&&lead+len<=n.nodeValue.length) rg.setStart(n,lead+len);
  }
  /* the lines it stands beside are one (lbBrkRead) */
  function lbDcLines(el,lines){
    var m=/^[dm]([2-4])$/.exec(el.getAttribute('data-dc')||'');
    if(!m||lines.length<2) return lines;
    var n=Math.min(+m[1],lines.length);
    return [{t:lines[0].t,b:lines[n-1].b}].concat(lines.slice(n));
  }
  /* as a letter in the margin is typed over */
  function lbDcFit(tx){
    var ps=tx?tx.querySelectorAll('p[data-dc^="m"]'):[];
    for(var i=0;i<ps.length;i++){
      var css=lbDcCss(paraAttrs(ps[i]),ps[i].textContent),
        v=css?css.slice(6,-1):'';
      if(ps[i].style.getPropertyValue('--dcw').trim()!==v){
        if(v) ps[i].style.setProperty('--dcw',v);
        else ps[i].style.removeProperty('--dcw');
      }
    }
  }
  /* where the caret is: the paragraph, if it can have one */
  function lbDcPara(){
    var tx=lbEditor(),s=window.getSelection();
    if(!tx||!s||!s.rangeCount) return null;
    var r=s.getRangeAt(0),p=paraAt(tx,r.startContainer,r.startOffset);
    return (p&&!p.hasAttribute('data-tbl')&&!p.hasAttribute('data-obj')
      &&!p.hasAttribute('data-list')&&p.getAttribute('data-st')!=='pre'
      &&lbDcLetter(p.textContent))?p:null;
  }
  function lbDcSet(v){
    if(!lbEnsureEditor()) return;
    var tx=lbEditor(),p=lbDcPara();
    if(!p){toast('Put the caret in a paragraph that starts with a letter',5000);return;}
    paraEdit(tx,[p],function(q){if(v) q.dc=v; else delete q.dc;},true);
    lbSettleSoon(0);
  }
  function lbDcBoot(){
    var b=$('#lb-dc'),m=$('#lb-dc-menu');
    if(!b||!m) return;
    LB_DCS.forEach(function(x){
      var it=document.createElement('button');it.type='button';
      it.className='dc-mi lb-tickmi';it.dataset.dc=x[0];
      it.setAttribute('role','menuitemradio');
      it.textContent=x[1];
      it.addEventListener('mousedown',function(e){e.preventDefault();});
      it.addEventListener('click',function(){
        overlayHide(m);b.setAttribute('aria-expanded','false');lbDcSet(x[0]);});
      m.appendChild(it);
    });
    b.addEventListener('mousedown',function(e){e.preventDefault();});
    b.addEventListener('click',function(e){
      e.stopPropagation();
      if(m.hidden){
        var p=lbDcPara(),now=(p&&p.getAttribute('data-dc'))||'';
        $$('.dc-mi',m).forEach(function(i){
          i.setAttribute('aria-checked',String(!!p&&i.dataset.dc===now));});
        overlayShow(b,m);floatMenu(b,m);b.setAttribute('aria-expanded','true');
      } else{overlayHide(m);b.setAttribute('aria-expanded','false');}
    });
  }
  /* ---- in the Word file ------------------------------------------------ */
  /* the letter, as Word writes it: a paragraph of its own in a frame
     beside the words that follow. Takes the letter out of `h`; '' when the
     words start with anything else. `base` is the type in points, `lh` a
     line of it (of the size, as in Word) */
  /* a letter's ink, in ems of the column's type: how far it goes up (`a`),
     down (`d`) and past its own width (`r`), and a capital's height */
  function lbDcInk(ch){
    var k={cap:0.65,a:0.65,d:0,r:0};
    try{
      var tx=lbTx()||deckEl,
        pen=lbDcPen=lbDcPen||document.createElement('canvas').getContext('2d');
      var fam=(tx&&getComputedStyle(tx).fontFamily)||'sans-serif';
      pen.font='200px '+fam;
      var c=pen.measureText('H').actualBoundingBoxAscent/200,m=pen.measureText(ch);
      if(c>0.3&&c<1.2) k={cap:c,a:Math.max(0.1,m.actualBoundingBoxAscent/200),
        d:Math.max(0,m.actualBoundingBoxDescent/200),
        r:Math.max(0,(m.actualBoundingBoxRight-m.width)/200)};
      /* the font Word will draw the letter in is not here to be measured */
      if(/[Qgjpqy,;]/.test(ch)&&!dxHasFont(fam.split(',')[0].replace(/["']/g,'').trim()))
        k.d=Math.max(k.d,0.23);
    }catch(e){}
    return k;
  }
  /* ...and how big it can be in Word, {size, up}: Word cuts a letter at the
     head and the foot of its lines, and the foot is a fifth of a line under
     the last one's baseline. One that hangs lower (a Q, a g) or stands
     higher (an accent) is as big as it can be whole, as Word's own are --
     the hanging one from the first line's capitals down, so `up` from the
     baseline by what it hangs too low. */
  function lbDcFitWord(k,lines,pitch,base){
    var first=(lines-1)*pitch,foot=0.2*pitch,
      size=(first+k.cap*base)/k.cap;          /* as it is here */
    if(k.d*size>foot){
      size=Math.min(size,(first+k.cap*base+foot)/(k.a+k.d));
      return {size:size,up:Math.max(0,k.d*size-foot)};
    }
    return {size:Math.min(size,(first+pitch-foot)/k.a),up:0};
  }
  function lbDcXml(p,h,base,lh){
    var t=document.createElement('template');t.innerHTML=String(h||'');
    var w=document.createTreeWalker(t.content,NodeFilter.SHOW_TEXT),n=w.nextNode();
    while(n&&!n.nodeValue.replace(/​/g,'')) n=w.nextNode();
    var v=n?String(n.nodeValue).replace(/^​+/,''):'',ch=lbDcLetter(v);
    if(!ch||v.indexOf(ch)!==0||!LB_DC.test(p.dc||'')) return null;
    n.nodeValue=v.slice(ch.length);
    var lines=+p.dc.charAt(1),pitch=lh*base;
    var k=lbDcInk(ch),f=lbDcFitWord(k,lines,pitch,base),
      over=Math.ceil(k.r*f.size*20);   /* a tail past its width is cut there */
    var rp='<w:rPr>'+(over?'<w:spacing w:val="'+over+'"/>':'')
      +'<w:position w:val="'+Math.round(2*f.up-0.4*(lines-1)*pitch)
      +'"/><w:sz w:val="'+Math.floor(f.size*2)+'"/></w:rPr>';
    return {h:t.innerHTML,xml:'<w:p><w:pPr><w:keepNext/><w:framePr w:dropCap="'
      +(p.dc.charAt(0)==='m'?'margin':'drop')+'" w:lines="'+lines
      +'" w:wrap="around" w:vAnchor="text" w:hAnchor="'
      +(p.dc.charAt(0)==='m'?'page':'text')+'"/><w:spacing w:before="0" w:after="0" '
      /* (a hair under its lines, or Word puts one line more beside it) */
      +'w:line="'+Math.floor(lines*pitch*20-8)+'" w:lineRule="exact"/></w:pPr><w:r>'
      +rp+'<w:t xml:space="preserve">'+dxEsc(ch)+'</w:t></w:r></w:p>'};
  }
  /* ...and read: a paragraph that is a drop cap's letter, {dc, t}, or null */
  function lbDcFromXml(ppr,pe){
    var fr=dxiKid(ppr,'framePr'),k=fr&&dxiA(fr,'dropCap');
    if(k!=='drop'&&k!=='margin') return null;
    var n=Math.max(2,Math.min(4,Math.round(+dxiA(fr,'lines')||3)));
    var t='';
    Array.prototype.forEach.call(pe.getElementsByTagNameNS(DXI_W,'t'),function(x){
      t+=x.textContent;});
    return {dc:(k==='margin'?'m':'d')+n,t:t.trim()};
  }
