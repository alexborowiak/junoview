/* 57l-logbook-hf.js: a logbook's header and footer, edited where they
   are. Part of the deck editor's single IIFE (see 00-page.js); it does
   not parse on its own. */
  /* ---- Header and footer, Word's way ----
     The header and footer are the deck's (pres.head, pres.foot: words with
     codes, size, alignment, colour, "not on the first page"), drawn on
     every page by paintFurniture and set in a form under Design. A word
     processor has them in the margins and edits them in place, so on a
     logbook:
       - they sit in the page's top and bottom margins, across the text's
         width (lbFurnPlace, called by paintFurniture for every surface);
       - a double-click in a margin of the page you are on, or Layout ›
         Header / Footer, opens it there to type in, with its codes shown
         as what they say (the page number, the number of pages, the
         section's name, the date, the title) and a bar to put one in, to
         align it, and Different first page (`skipFirst`);
       - Page number puts the page number where Word's menu does.
     Closing writes the words back with their codes, as the form does; an
     empty one goes.
     Odd and even pages (Word's Different Odd & Even Pages): with
     pres.lbeo the pages whose number is even wear head.even / foot.even
     {text, align}, a book's left-hand pages with the page numbers at the
     outside edge, and the others wear the header and footer themselves.
     Opened on an even page, the even one is typed in, and the bar says
     which. Turning the switch on starts the even pages' as the odd pages'
     are; turned off, they are kept for the next time.
     The first page's own, as Word's Different First Page has: with
     `skipFirst` on, the first page wears head.first / foot.first {text,
     align}, or nothing; opened there, the first page's is typed in. */
  /* ---- The number a page shows ----
     A section's pages are numbered 1, 2, 3 and go on from the section
     before, unless the section says otherwise: pres.lbpn = {<section id,
     '' for the first run>: {f, s}}, f 'i', 'I', 'a' or 'A' (absent: 1, 2,
     3), s the number its first page has (absent: one more than the page
     before). A section split in two keeps its format on both halves
     (lbSecSplit), as a Word section does.
     One function says the number (lbPageNoIn): the {n} of a header or
     footer, the contents, the lists of figures and tables, a page
     reference, the thumbnails and the Word file all ask it, so a page is
     called one thing everywhere. {N} is how many pages there are, as
     Word's NUMPAGES is. */
  var LB_PNF=[['1','1, 2, 3'],['i','i, ii, iii'],['I','I, II, III'],
    ['a','a, b, c'],['A','A, B, C']];
  /* the shape of a saved one, or null (normPres) */
  function lbPnNorm(v){
    if(!v||typeof v!=='object'||Array.isArray(v)) return null;
    var out={};
    Object.keys(v).forEach(function(id){
      var e=v[id],o={};
      if(!/^[A-Za-z0-9_-]{0,40}$/.test(id)||!e||typeof e!=='object') return;
      if(typeof e.f==='string'&&/^[iIaA]$/.test(e.f)) o.f=e.f;
      if(typeof e.s==='number'&&e.s>=0&&e.s<=9999&&Math.floor(e.s)===e.s)
        o.s=e.s;
      if(o.f||o.s!=null) out[id]=o;
    });
    return Object.keys(out).length?out:null;
  }
  /* number n written in format f: Word's letters go a to z, then aa, bb */
  function lbPnText(n,f){
    n=n|0;
    if((f==='i'||f==='I')&&n>0&&n<4000){
      var r=lbEnRoman(n);
      return f==='I'?r.toUpperCase():r;
    }
    if((f==='a'||f==='A')&&n>0&&n<=780){
      var c=String.fromCharCode((f==='a'?97:65)+(n-1)%26),s=c;
      for(var k=Math.floor((n-1)/26);k>0;k--) s+=c;
      return s;
    }
    return String(n);
  }
  /* the number page `idx` of deck `d` shows: {n, text, f}, and `r`, which
     run of pages it is in (numbers of two sections are not one range) */
  function lbPageNoIn(d,idx){
    var sl=(d&&d.slides)||[],m=(d&&d.lbpn)||{},n=0,f='1',key=null,r=-1;
    for(var i=0;i<=idx&&i<sl.length;i++){
      var k=(sl[i]&&sl[i].sec)||'';
      if(k!==key){
        var e=m[k]||{},f0=f;
        f=e.f||'1';
        if(key===null||f!==f0||e.s!=null) r++;
        key=k;
        n=e.s!=null?e.s:n+1;
      } else n++;
    }
    /* a page the settle has not made yet, past the last */
    if(idx>=sl.length) n+=idx-sl.length+1;
    return {n:n,text:lbPnText(n,f),f:f,r:r};
  }
  function lbPageNoOf(idx){return lbPageNoIn(pres,idx);}
  /* every page's, for a list of them all (null: they are 1, 2, 3 ...) */
  function lbPageTexts(){
    if(!isLogbook()||!pres.lbpn) return null;
    return (pres.slides||[]).map(function(s,i){return lbPageNoOf(i).text;});
  }
  function lbPnPut(d,key,f,s){
    var m=(d.lbpn&&typeof d.lbpn==='object')?d.lbpn:{},o={};
    if(f&&f!=='1') o.f=f;
    if(s!=null) o.s=s;
    if(o.f||o.s!=null) m[key]=o; else delete m[key];
    if(Object.keys(m).length) d.lbpn=m; else delete d.lbpn;
  }
  /* a section's numbering under another id: named, or the only one left */
  function lbPnMove(from,to){
    var e=(pres.lbpn||{})[from];
    if(!e) return;
    delete pres.lbpn[from];
    lbPnPut(pres,to,e.f,e.s);
  }
  /* ...and in a file of its own (57v): section `key` of `src` as the one
     section of `d` */
  function lbPnTake(src,key,d){
    var e=(src.lbpn||{})[key];
    delete d.lbpn;
    if(e) lbPnPut(d,'',e.f,e.s);
  }
  /* Number format, on Page number's menu: the section on screen */
  function lbPnForm(){
    if(!isLogbook()) return;
    var el=lbEditor(),keep=el?keepTypingAt(el):null;
    var key=lbLiveKey(),runs=lbSecList(),at=0;
    runs.forEach(function(r,i){if(r.id===key) at=i;});
    var run=runs[at];
    if(!run) return;
    var e=(pres.lbpn||{})[key]||{},no=lbPageNoOf(run.at),many=runs.length>1;
    var rows=[{k:'f',label:'Format',type:'select',value:e.f||'1',options:LB_PNF}];
    if(at>0) rows.push({k:'how',label:'Numbering',type:'select',
      value:e.s==null?'on':'at',
      options:[['on','Continue from the section before'],['at','Start at a number']]});
    rows.push({k:'s',label:'Start at',type:'number',value:no.n,min:0,max:9999,step:1});
    askText({title:'Page number format',
      what:many?('The pages of the section \u201c'+secName(key)+'\u201d'):'',
      note:many?'':'A section break (Layout) can have its own number format',
      rows:rows,ok:'Set the format'},function(v){
      if(v) lbPnSet(key,v,at>0);
      if(keep) keep(function(){});
    });
    /* a number typed is a number to start at, as in Word's box */
    if(at>0&&askRows&&askRows[2]) askRows[2].el.addEventListener('input',function(){
      askRows[1].el.value='at';});
  }
  function lbPnSet(key,v,later){
    var s=null,n=Math.round(+v.s);
    if(!later||v.how==='at'){
      if(!(n>=0&&n<=9999)){toast('A number from 0 to 9999',5000);return;}
      if(later||n!==1) s=n;
    }
    var was=JSON.stringify(pres.lbpn||null);
    lbFileBefore();
    lbPnPut(pres,key,/^[iIaA]$/.test(v.f)?v.f:'',s);
    if(JSON.stringify(pres.lbpn||null)===was) return;
    markDirty();lbKeeping(refresh);
    var run=lbRunOf(key),a=lbPageNoOf(run.at).text,
      z=lbPageNoOf(run.at+Math.max(1,run.n)-1).text;
    var toc=lbSecList().some(function(r){
      return /data-st="(toc|lo[ft])/.test(lbFlowOf(r.id).html||'');});
    var shown=['head','foot'].some(function(k){
      var w=pres[k];
      return !!w&&/\{n\}/.test(String(w.text||'')+((w.even&&w.even.text)||''));});
    toast((a===z?'Page ':'Pages ')+a+(a===z?'':' to '+z)
      +(toc?'. Press Contents again to bring the contents up to date'
        :shown?'':'. Page number, Bottom of page puts the numbers on the pages'),7000);
  }
  /* ---- Odd and even pages ------------------------------------------- */
  function lbEoOn(){return !!(pres&&pres.lbeo&&isLogbook());}
  function lbEoEven(idx){return lbEoOn()&&lbPageNoOf(idx).n%2===0;}
  /* what page `idx` wears: the header (or footer) itself, or on an even
     page its even words in the same size and colour */
  function lbHfOn(k,idx){
    var v=pres[k],o;
    /* (a later section's first page with none of its own wears none) */
    if(v&&lbHfFirst(v,idx)&&(v.first||idx>0)){
      o=lbHfAs(v,v.first||{text:''});
      delete o.skipFirst;
      return o;
    }
    if(!v||!lbEoEven(idx)) return v;
    return lbHfAs(v,v.even);
  }
  /* is page `idx` a first page, with one of its own? The logbook's first
     page by the header's or footer's own switch; a later section's first
     page by that section's (pres.lbsp, 57h7), for both, as Word's is */
  function lbHfFirst(v,idx){
    if(!isLogbook()) return false;
    if(idx===0) return !!(v&&v.skipFirst);
    return typeof lbSpFirstPage==='function'&&lbSpFirstPage(idx);
  }
  /* the section page `idx` is in when it is not the first section (whose
     Different first page is the header's own skipFirst), else null */
  function lbHfSecOf(idx){
    var k=lbKey((pres.slides||[])[idx]),runs=lbSecList();
    return (!runs.length||runs[0].id===k)?null:k;
  }
  /* the look of `v` on the words of `w` */
  function lbHfAs(v,w){
    var o={},e=(w&&typeof w==='object')?w:{};
    Object.keys(v).forEach(function(x){
      if(x!=='even'&&x!=='first') o[x]=v[x];});
    o.text=String(e.text||'');
    if(e.align) o.align=e.align; else delete o.align;
    return o;
  }
  /* the even pages start as the odd pages are, words and alignment, so
     ticking the switch moves nothing until the even pages are changed */
  function lbHfSame(v){
    var o={text:String(v.text||'')},al=v.align||'left';
    if(al!=='left') o.align=al;
    return o;
  }
  function lbEoSet(on){
    if(!on){delete pres.lbeo;return;}
    pres.lbeo=1;
    ['head','foot'].forEach(function(k){
      var v=pres[k];
      if(v&&!v.even&&String(v.text||'').trim()) v.even=lbHfSame(v);
    });
  }
  /* a header or footer with no words on any page is none at all */
  function lbHfTidy(k){
    var v=pres[k];
    if(!v) return;
    ['even','first'].forEach(function(p){
      if(v[p]&&!String(v[p].text||'').trim()) delete v[p];});
    if(!v.even&&!v.first&&!String(v.text||'').trim()) delete pres[k];
  }
  /* the shape of a saved one's even words, and its first page's (normPres) */
  function lbEvenNorm(v){
    if(v) ['even','first'].forEach(function(p){
      if(v[p]===undefined) return;
      var e=v[p],o=null;
      if(e&&typeof e==='object'&&!Array.isArray(e)&&typeof e.text==='string'){
        o={text:e.text};
        if(e.align==='center'||e.align==='right') o.align=e.align;
      }
      if(o) v[p]=o; else delete v[p];
    });
  }
  /* "Even page header": which one is being typed in */
  function lbHfWords(k,even,first){
    var w=k==='head'?'header':'footer';
    return first?'First page '+w:lbEoOn()?((even?'Even page ':'Odd page ')+w)
      :w.charAt(0).toUpperCase()+w.slice(1);
  }
  var LB_HF_CODES=[['{n}','Page number','#'],['{N}','Number of pages','##'],
    ['{sec}','Section name','Section'],['{date}','Date','Date'],
    ['{name}','Title','Title']];
  /* in the margins, across the text's width (a percent of the page) */
  function lbFurnPlace(el,k,idx){
    if(!isLogbook()) return;
    var s=(pres.slides||[])[idx],pg=pageOf(s),m=lbMarg(lbKey(s));
    el.style.left=(m.l/pg.mm[0]*100).toFixed(3)+'%';
    el.style.right=(m.r/pg.mm[0]*100).toFixed(3)+'%';
    el.style.paddingRight='0';
    /* the same size in points on a section's own paper (57h7) */
    var fk=typeof lbSpFontK==='function'?lbSpFontK(lbKey(s)):1;
    if(fk!==1&&parseFloat(el.style.fontSize))
      el.style.fontSize=(parseFloat(el.style.fontSize)*fk).toFixed(2)+'px';
    if(k==='head'){
      el.style.top=(m.t/2/pg.mm[1]*100).toFixed(3)+'%';
      el.style.transform='translateY(-50%)';
    } else {
      el.style.bottom=(m.b/2/pg.mm[1]*100).toFixed(3)+'%';
      el.style.transform='translateY(50%)';
    }
    el.classList.add('lb-hf');
  }
  /* the codes as chips showing what they say on this page */
  function lbHfChipHtml(code,idx){
    /* what it reads here, or (a section with no name yet) what it is */
    var shown=furnText(code,idx),short=code;
    LB_HF_CODES.forEach(function(c){if(c[0]===code) short=c[2];});
    shown=shown||short;
    return '<span class="lb-code" contenteditable="false" data-code="'
      +esc(code)+'" title="'+esc(lbHfName(code))+'">'+esc(shown)+'</span>';
  }
  function lbHfName(code){
    var n='';
    LB_HF_CODES.forEach(function(c){if(c[0]===code) n=c[1];});
    return n||code;
  }
  function lbHfToHtml(text,idx){
    var out='',re=/\{(n|N|sec|date|date:long|name|sn|sN)\}/g,at=0,m;
    text=String(text||'');
    while((m=re.exec(text))){
      out+=esc(text.slice(at,m.index))+lbHfChipHtml(m[0],idx);
      at=m.index+m[0].length;
    }
    return out+esc(text.slice(at));
  }
  function lbHfFromEl(el){
    var t='';
    (function walk(n){
      for(var c=n.firstChild;c;c=c.nextSibling){
        if(c.nodeType===3) t+=c.nodeValue;
        else if(c.nodeType===1){
          if(c.getAttribute('data-code')) t+=c.getAttribute('data-code');
          else if(c.tagName==='BR') t+=' ';
          else walk(c);
        }
      }
    })(el);
    return t.replace(/ /g,' ').replace(/\s+/g,' ').trim();
  }
  var lbHfOpen=null;     /* {k, ed, bar, slide} while one is being typed in */
  /* the caret the last one closed was to go back to: the press on Footer
     that opens the footer has closed the header first */
  var lbHfWas=null;
  function lbHfEdit(k,skip){
    if(!isLogbook()||mode!=='edit') return;
    /* where the caret was in the words, to go back to (lbHfDone) */
    var back=(lbHfOpen&&lbHfOpen.back)||lbCaretGet()
      ||(lbHfWas&&lbHfWas.of===pres?lbHfWas.back:null);
    lbHfClose(true);
    var sl=stage.querySelector('.slide.sv-live')||stage.querySelector('.slide');
    if(!sl) return;
    flushTextEdits();
    var v=pres[k]||{};
    var idx=cur,pg=pageOf(pres.slides[cur]),m=lbMarg();
    /* the words of the page it is opened on; with Different first page
       on, the first page's own (`skip`: just pressed). In a section after
       the first, Different first page is that section's (57h7). */
    var sk=lbHfSecOf(idx);
    if(skip==null) skip=sk==null?!!v.skipFirst:!!lbSpOf(sk).fp;
    var first=skip&&(sk==null?idx===0:lbRunOf(sk).at===idx),
      even=!first&&lbEoEven(idx),
      w=(first?(v.first||{}):lbHfOn(k,idx))||{},name=lbHfWords(k,even,first);
    var al0=String(w.text||'').trim()?(w.align||'left')
      :(w.align||(k==='foot'?'center':'left'));
    var ed=document.createElement('div');
    ed.className='lb-hf-ed lb-hf-ed-'+k;
    ed.contentEditable='true';
    ed.spellcheck=true;
    ed.setAttribute('role','textbox');
    ed.setAttribute('aria-label',name);
    var ph=sl.getBoundingClientRect().height||720;
    ed.style.fontSize=Math.max(8,ph*((v.size==null?1.15:v.size)/100)).toFixed(2)+'px';
    ed.style.textAlign=al0;
    if(v.color) ed.style.color=tokVal(v.color);
    ed.style.left=(m.l/pg.mm[0]*100).toFixed(3)+'%';
    ed.style.right=(m.r/pg.mm[0]*100).toFixed(3)+'%';
    if(k==='head') ed.style.top=(m.t/2/pg.mm[1]*100).toFixed(3)+'%';
    else ed.style.bottom=(m.b/2/pg.mm[1]*100).toFixed(3)+'%';
    ed.innerHTML=lbHfToHtml(w.text||'',idx)||'<br>';
    lbHfAside(k,sl);
    sl.appendChild(ed);
    /* in two, one at the page's edge and one the other side of the words
       being typed: what goes in, and how it sits */
    var bar=document.createElement('div'),put=document.createElement('div'),
      sits=document.createElement('div');
    bar.className='lb-hf-tools';
    bar.setAttribute('role','toolbar');
    bar.setAttribute('aria-label',name+' tools');
    put.className='lb-hf-bar lb-hf-put';sits.className='lb-hf-bar lb-hf-sits';
    bar.appendChild(put);bar.appendChild(sits);
    var lab=document.createElement('span');lab.className='lb-hf-lab';
    lab.textContent=name;
    put.appendChild(lab);
    LB_HF_CODES.forEach(function(c){
      var b=document.createElement('button');b.type='button';
      b.className='dbtn rbn-sm';b.textContent=c[1];
      b.title='Add “'+c[1]+'” here';
      b.addEventListener('mousedown',function(e){e.preventDefault();});
      b.addEventListener('click',function(){lbHfPut(c[0]);});
      put.appendChild(b);
    });
    [['left','alignleft','Left'],['center','aligncentre','Centre'],
     ['right','alignright','Right']].forEach(function(a){
      var b=document.createElement('button');b.type='button';
      b.className='dbtn rbn-sm lb-hf-al';b.dataset.al=a[0];
      b.innerHTML=bic(a[1])+' '+a[2];
      b.setAttribute('aria-pressed',String(ed.style.textAlign===a[0]));
      b.addEventListener('mousedown',function(e){e.preventDefault();});
      b.addEventListener('click',function(){
        ed.style.textAlign=a[0];
        $$('.lb-hf-al',bar).forEach(function(x){
          x.setAttribute('aria-pressed',String(x.dataset.al===a[0]));});
      });
      sits.appendChild(b);
    });
    var fp=document.createElement('label');fp.className='lb-hf-first';
    var cb=document.createElement('input');cb.type='checkbox';
    cb.checked=!!skip;
    fp.appendChild(cb);
    fp.appendChild(document.createTextNode(sk==null?' Different first page'
      :' Different first page in this section'));
    fp.title='Give the first page '+(sk==null?'':'of this section ')
      +'a '+(k==='head'?'header':'footer')+' of its own';
    cb.addEventListener('change',function(){lbFirstToggle(k,cb.checked);});
    sits.appendChild(fp);
    var ep=document.createElement('label');ep.className='lb-hf-first lb-hf-eo';
    var eb=document.createElement('input');eb.type='checkbox';
    eb.checked=lbEoOn();
    ep.appendChild(eb);
    ep.appendChild(document.createTextNode(' Different odd and even pages'));
    ep.title='Give even pages a header and footer of their own';
    eb.addEventListener('change',function(){lbEoToggle(k,eb.checked);});
    sits.appendChild(ep);
    var close=document.createElement('button');close.type='button';
    close.className='dbtn rbn-sm lb-hf-close';
    close.innerHTML=bic('tick')+' Close';
    close.title='Close (Esc)';
    close.addEventListener('mousedown',function(e){e.preventDefault();});
    close.addEventListener('click',function(){lbHfDone();});
    put.appendChild(close);
    /* the bars sit in the margin, clear of the words being typed and of
       the text */
    sl.appendChild(bar);
    lbHfBarsPlace(k,sl,ed,put,sits);
    lbHfShow(sl,ed,bar);
    lbHfOpen={k:k,ed:ed,bar:bar,skip:!!skip,slide:sl,even:even,first:first,
      back:back,sk:sk,was:JSON.stringify(pres[k]||null)};
    /* What is typed is stored as it goes, so a save, an autosave or a
       closed tab has it; closing makes it one undo step. */
    var of=pres,typeT=null,o=lbHfOpen;
    function keep(){
      clearTimeout(typeT);
      if(lbHfOpen!==o||pres!==of) return;
      var w0=JSON.stringify(pres[k]||null);
      lbHfStore(o);
      if(JSON.stringify(pres[k]||null)!==w0) markDirty(true);
    }
    ed.__jvFlush=keep;
    liveEdOn(ed);
    ed.addEventListener('input',function(){
      clearTimeout(typeT);typeT=setTimeout(keep,900);});
    ed.addEventListener('keydown',function(e){
      /* (Save is the file's, not the header's) */
      if((e.ctrlKey||e.metaKey)&&!e.altKey&&(e.key==='s'||e.key==='S')){
        keep();return;}
      e.stopPropagation();
      if(e.key==='Escape'||(e.key==='Enter'&&!e.shiftKey)){
        e.preventDefault();lbHfDone();}
    });
    ed.addEventListener('mousedown',function(e){e.stopPropagation();});
    ed.addEventListener('click',function(e){e.stopPropagation();});
    ed.addEventListener('dblclick',function(e){e.stopPropagation();});
    bar.addEventListener('mousedown',function(e){e.stopPropagation();});
    bar.addEventListener('click',function(e){e.stopPropagation();});
    bar.addEventListener('dblclick',function(e){e.stopPropagation();});
    setTimeout(function(){
      try{
        ed.focus({preventScroll:true});
        var r=document.createRange();r.selectNodeContents(ed);r.collapse(false);
        var s=window.getSelection();s.removeAllRanges();s.addRange(r);
      }catch(e){}
      document.addEventListener('mousedown',lbHfOutside,true);
    },0);
  }
  /* The box being typed in and its bars, brought into sight: zoomed in,
     a footer would open below the window, with the keys going into a box
     nobody can see. The nearest scrolling box round the page moves. */
  function lbHfShow(sl,ed,bar){
    var sc=sl.parentNode;
    while(sc&&sc!==document.body){
      var oy=getComputedStyle(sc).overflowY;
      if((oy==='auto'||oy==='scroll')&&sc.scrollHeight>sc.clientHeight+1)
        break;
      sc=sc.parentNode;
    }
    if(!sc||sc===document.body) return;
    var t=Infinity,b=-Infinity;
    [ed].concat($$('.lb-hf-bar',bar)).forEach(function(n){
      var q=n.getBoundingClientRect();
      if(q.height){t=Math.min(t,q.top);b=Math.max(b,q.bottom);}
    });
    if(t===Infinity) return;
    var v=sc.getBoundingClientRect(),pad=12;
    if(b>v.bottom-pad) sc.scrollTop+=Math.min(b-v.bottom+pad,t-v.top-pad);
    else if(t<v.top+pad) sc.scrollTop-=v.top+pad-t;
  }
  /* one bar at the page's edge (past it, when the margin has no room for
     one), the other between the words being typed and the text */
  function lbHfBarsPlace(k,sl,ed,put,sits){
    var s=sl.getBoundingClientRect(),e=ed.getBoundingClientRect(),
      hp=put.offsetHeight,hs=sits.offsetHeight,
      tx=sl.querySelector('.lb-tx'),gap=4;
    /* a small page has less room above its text: the bar is closed up to
       the header, and slimmer, before it would cover the first line */
    if(k==='head'&&tx){
      var room=tx.getBoundingClientRect().top-e.bottom;
      if(hs+gap>room){
        sits.classList.add('lb-hf-slim');hs=sits.offsetHeight;
        gap=Math.max(0,Math.min(gap,room-hs));
      }
    }
    if(k==='head'){
      put.style.top=Math.min(4,e.top-s.top-hp-4).toFixed(1)+'px';
      sits.style.top=(e.bottom-s.top+gap).toFixed(1)+'px';
    } else {
      put.style.bottom=Math.min(4,s.bottom-e.bottom-hp-4).toFixed(1)+'px';
      sits.style.bottom=(s.bottom-e.top+4).toFixed(1)+'px';
    }
  }
  /* the drawn one steps aside while its words are being typed */
  function lbHfAside(k,sl){
    $$(k==='head'?'.slide-head':'.slide-foot',sl).forEach(function(n){
      n.style.visibility='hidden';});
  }
  /* the page was fitted again with the words still being typed (a narrower
     window, a panel opened beside it): the bars go where they now belong */
  function lbHfFit(){
    var o=lbHfOpen;
    if(!o||!o.bar.isConnected) return;
    var put=$('.lb-hf-put',o.bar),sits=$('.lb-hf-sits',o.bar);
    lbHfAside(o.k,o.slide);
    sits.classList.remove('lb-hf-slim');
    lbHfBarsPlace(o.k,o.slide,o.ed,put,sits);
  }
  function lbHfOutside(e){
    if(!lbHfOpen) return;
    if(lbHfOpen.ed.contains(e.target)||lbHfOpen.bar.contains(e.target)) return;
    /* A press that leaves the header is a press in the words. Closing
       draws the page again, so the press would land on a page that is no
       longer there, leaving the header kept and no caret anywhere. A press
       on the text or on the bare page puts the caret where it was pressed
       (57h lbCaretAtPoint), and a drag from there highlights. A press on a
       picture or a button is still its own. */
    var t=e.target,words=!!(e.button===0&&t&&t.closest
      &&(t.closest('.lb-body.lb-live')
         ||(typeof lbMarginPress==='function'&&lbMarginPress(e))));
    var back=lbHfOpen.back;
    lbHfClose(false);
    /* the ribbon works on the text: the caret goes back there first */
    if(lbOnRibbon(e)&&lbEnsureEditor()){
      if(back) lbCaretPut(back);
      lbRibbonHold(e);
    }
    if(!words||typeof lbCaretAtPoint!=='function') return;
    var tx=lbCaretAtPoint(e.clientX,e.clientY,false);
    if(!tx) return;
    e.preventDefault();e.stopPropagation();
    lbMg={tx:tx,at:Date.now()};
  }
  /* a code where the caret is */
  function lbHfPut(code){
    if(!lbHfOpen) return;
    var ed=lbHfOpen.ed,s=window.getSelection();
    ed.focus({preventScroll:true});
    var r=(s&&s.rangeCount&&ed.contains(s.getRangeAt(0).startContainer))
      ?s.getRangeAt(0):null;
    if(!r){r=document.createRange();r.selectNodeContents(ed);r.collapse(false);}
    r.deleteContents();
    var t=document.createElement('template');t.innerHTML=lbHfChipHtml(code,cur);
    var chip=t.content.firstChild;
    r.insertNode(chip);
    var sp=document.createTextNode(' ');
    chip.parentNode.insertBefore(sp,chip.nextSibling);
    var r2=document.createRange();r2.setStartAfter(sp);r2.collapse(true);
    s.removeAllRanges();s.addRange(r2);
  }
  /* the switch, pressed in the bar: what was typed is kept, and the one
     this page now wears is opened, as one step of Ctrl+Z */
  function lbEoToggle(k,on){
    var was=JSON.stringify([pres.lbeo||0,pres.head||null,pres.foot||null]);
    lbHfClose(false,true);
    lbEoSet(on);
    if(JSON.stringify([pres.lbeo||0,pres.head||null,pres.foot||null])!==was){
      markDirty();refresh();
      if(typeof syncFurnBtns==='function') syncFurnBtns();
    }
    lbHfEdit(k);
  }
  /* and Different first page, the same way */
  function lbFirstToggle(k,on){
    /* in a section after the first, that section's switch (57h7) */
    var sk=lbHfOpen?lbHfOpen.sk:lbHfSecOf(cur);
    var was=JSON.stringify([pres[k]||null,pres.lbsp||null]),v;
    lbHfClose(false,true);
    v=pres[k];
    if(sk!=null) lbSpPut(sk,{fp:on?1:null});
    else if(v){if(on) v.skipFirst=1; else delete v.skipFirst;}
    if(JSON.stringify([pres[k]||null,pres.lbsp||null])!==was){
      markDirty();refresh();
      if(typeof syncFurnBtns==='function') syncFurnBtns();
    }
    lbHfEdit(k,on);
  }
  /* Escape, Enter or Close: what was typed is kept and the caret goes back
     to where it was in the words, as Word goes back to the document */
  function lbHfDone(){
    var o=lbHfOpen;
    lbHfClose(false);
    if(o&&o.back&&lbCaretPut(o.back)) lbCaretReveal();
  }
  /* close it, keeping what was typed (or nothing, `drop`; `quiet`: the
     caller says it changed) */
  function lbHfClose(drop,quiet){
    var o=lbHfOpen;
    if(!o) return;
    lbHfOpen=null;
    lbHfWas={of:pres,back:o.back};
    document.removeEventListener('mousedown',lbHfOutside,true);
    liveEdOff(o.ed);
    o.ed.remove();o.bar.remove();
    $$('.slide-head,.slide-foot',o.slide).forEach(function(n){
      n.style.visibility='';});
    if(drop) return;
    lbHfStore(o);
    if(!quiet&&JSON.stringify(pres[o.k]||null)!==o.was){
      markDirty();refresh();
      if(typeof syncFurnBtns==='function') syncFurnBtns();
    }
  }
  /* the words of the open header or footer, into the file */
  function lbHfStore(o){
    var text=lbHfFromEl(o.ed),al=o.ed.style.textAlign,skip=o.skip;
    if(!text&&!pres[o.k]) return;
    var v=pres[o.k]=pres[o.k]||{},w=v;
    ['even','first'].forEach(function(p){
      if(o[p]) w=v[p]=(v[p]&&typeof v[p]==='object')?v[p]:{};});
    w.text=text;
    if(al&&al!=='left') w.align=al; else delete w.align;
    if(v.text==null) v.text='';
    if(v.size==null) v.size=lbPt(1.15);
    /* (a later section's switch is its own, set as it is pressed) */
    if(o.sk==null){if(skip) v.skipFirst=1; else delete v.skipFirst;}
    lbHfTidy(o.k);
  }
  /* Page number, where Word's menu puts it */
  var LB_PNUM=[['foot','center','{n}','Bottom of page, centre'],
    ['foot','right','{n}','Bottom of page, right'],
    ['head','right','{n}','Top of page, right'],
    ['foot','center','Page {n} of {N}','Page X of Y, bottom centre'],
    /* a book's: right on the odd pages, left on the even */
    ['foot','out','{n}','Bottom of page, outside edge']];
  /* which of LB_PNUM the pages have now, or -1: the last that fits, so
     "Page X of Y" wins over a bare number and the outside edge over right */
  function lbPageNumNow(){
    var hit=-1;
    LB_PNUM.forEach(function(e,i){
      var v=pres[e[0]];
      if(!v||String(v.text||'').indexOf(e[2])<0) return;
      var al=v.align||'left';
      if(e[1]==='out'){
        if(pres.lbeo&&al==='right'&&v.even&&(v.even.align||'left')==='left') hit=i;
      } else if(al===e[1]) hit=i;
    });
    return hit;
  }
  function lbNoNumber(w){
    return String((w&&w.text)||'').replace(/(Page )?\{n\}( of \{N\})?/g,'').trim();
  }
  function lbPageNum(i){
    var e=LB_PNUM[i];
    if(!e) return;
    flushTextEdits();
    if(e[1]==='out') lbEoSet(true);
    var other=e[0]==='head'?'foot':'head';
    /* a number already on the other edge, alone, moves */
    var o=pres[other];
    if(o) [o,o.even,o.first].forEach(function(w){
      if(w&&/^(Page )?\{n\}( of \{N\})?$/.test(String(w.text||'').trim())) w.text='';});
    lbHfTidy(other);
    var v=pres[e[0]]=pres[e[0]]||{};
    if(v.size==null) v.size=lbPt(1.15);
    function put(w,al,first){
      var t=lbNoNumber(w);
      w.text=!t?e[2]:first?(e[2]+'  '+t):(t+'  '+e[2]);
      if(al!=='left') w.align=al; else delete w.align;
    }
    put(v,e[1]==='out'?'right':e[1]);
    /* and the even pages' */
    if(pres.lbeo) put(v.even=(v.even&&typeof v.even==='object')?v.even:{},
      e[1]==='out'?'left':e[1],e[1]==='out');
    markDirty();lbKeeping(refresh);
    if(typeof syncFurnBtns==='function') syncFurnBtns();
    toast('Page numbers: '+e[3].toLowerCase(),4000);
  }
  function lbPageNumOff(){
    flushTextEdits();
    var any=false;
    ['head','foot'].forEach(function(k){
      var v=pres[k];
      if(!v) return;
      [v,v.even,v.first].forEach(function(w){
        var t=lbNoNumber(w);
        if(w&&t!==String(w.text||'').trim()){any=true;w.text=t;}
      });
      lbHfTidy(k);
    });
    if(any){markDirty();lbKeeping(refresh);
      if(typeof syncFurnBtns==='function') syncFurnBtns();}
    toast(any?'Page numbers removed':'There are no page numbers to remove',4000);
  }
  /* a double-click in the top or bottom margin of the page you are on */
  function lbHfDbl(e){
    if(!isLogbook()||mode!=='edit') return;
    var sl=e.target.closest&&e.target.closest('#deck-stage>.slide');
    if(!sl||e.target.closest('.lb-hf-ed,.lb-hf-bar')) return;
    var r=sl.getBoundingClientRect(),pg=pageOf(pres.slides[cur]),m=lbMarg();
    var y=(e.clientY-r.top)/r.height*pg.mm[1];
    if(y<m.t*0.92){e.preventDefault();e.stopPropagation();lbHfEdit('head');}
    else if(y>pg.mm[1]-m.b*0.92){e.preventDefault();e.stopPropagation();lbHfEdit('foot');}
  }
  function lbHfBoot(){
    stage.addEventListener('dblclick',lbHfDbl,true);
    var h=$('#lb-head'),f=$('#lb-foot');
    /* (the press leaves the caret in the words, for Escape to go back to) */
    [h,f].forEach(function(b){
      if(b) b.addEventListener('mousedown',function(e){e.preventDefault();});});
    if(h) h.addEventListener('click',function(){lbHfEdit('head');});
    if(f) f.addEventListener('click',function(){lbHfEdit('foot');});
    var b=$('#lb-pnum'),mn=$('#lb-pnum-menu');
    if(b&&mn){
      LB_PNUM.forEach(function(e,i){
        var it=document.createElement('button');it.type='button';
        it.className='dc-mi lb-tickmi';it.textContent=e[3];
        it.setAttribute('role','menuitemradio');it.dataset.pn=String(i);
        it.addEventListener('mousedown',function(ev){ev.preventDefault();});
        it.addEventListener('click',function(){
          overlayHide(mn);b.setAttribute('aria-expanded','false');lbPageNum(i);});
        mn.appendChild(it);
      });
      /* i, ii, iii and where a section's numbers start */
      var nf=document.createElement('button');nf.type='button';
      nf.className='dc-mi';nf.id='lb-pnfmt';nf.textContent='Number format';
      nf.title='Change how the page numbers look';
      /* the caret stays in the text, for the form to put back */
      nf.addEventListener('mousedown',function(e){e.preventDefault();});
      nf.addEventListener('click',function(){
        overlayHide(mn);b.setAttribute('aria-expanded','false');lbPnForm();});
      mn.appendChild(nf);
      var off=document.createElement('button');off.type='button';
      off.className='dc-mi';off.textContent='Remove page numbers';
      off.addEventListener('mousedown',function(e){e.preventDefault();});
      off.addEventListener('click',function(){
        overlayHide(mn);b.setAttribute('aria-expanded','false');lbPageNumOff();});
      mn.appendChild(off);
      b.addEventListener('mousedown',function(e){e.preventDefault();});
      b.addEventListener('click',function(e){
        e.stopPropagation();
        if(mn.hidden){
          var now=lbPageNumNow();
          $$('.dc-mi[data-pn]',mn).forEach(function(x){
            x.setAttribute('aria-checked',String(+x.dataset.pn===now));});
          overlayShow(b,mn);b.setAttribute('aria-expanded','true');
        }
        else{overlayHide(mn);b.setAttribute('aria-expanded','false');}
      });
    }
  }
