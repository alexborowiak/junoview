/* 57h6-logbook-word-count.js: a logbook's word count, what it leaves out
   and its word limit. Part of the deck editor's single IIFE (see
   00-page.js); it does not parse on its own. */
  /* ---- The word count ----
     The count on Review › Proofing, and at the foot of the window, is the
     words a limit is about, which is seldom every word in the file.
     `pres.lbwc` says what is left out and what the limit is:
       off  the Heading 1s whose words are not counted (References,
            Appendix), by their words in lower case; "" is what stands
            before the first heading;
       no   the parts not counted: "tbl" tables in the text, "cite"
            citations, "fn" footnotes and endnotes, "box" captions and text
            boxes, "bib" the reference list, "toc" contents and the lists of
            figures and of tables;
       n    the word limit;
       lim  a limit for the words under one heading, {heading: n}.
     Absent, everything is counted and there is no limit, which is what
     Word counts: the text with its tables, notes, captions and text
     boxes.
     A word is what stands between spaces. A citation counts as it reads on
     the page ("[1]" is one word, "(Smith et al., 2020)" four), a tracked
     deletion is not counted, and a header or a footer never is. The
     section being typed in is read off its column, so the count is of the
     words on screen; the others are read from their stored paragraphs.
     A press on the count opens what it is made of: the pages, characters
     and paragraphs, each Heading 1 with its words and a tick to count it,
     the parts with theirs, and the limit. With words highlighted the
     count says how many of them there are. */
  var LB_WC_PARTS=[['tbl','Tables'],['cite','Citations'],
    ['fn','Footnotes and endnotes'],['box','Captions and text boxes'],
    ['bib','Reference list'],['toc','Contents and lists']];
  var LB_WC_TOC=/^(toch|toc[123]|lofh|lof|loth|lot|abbh|abb)$/;
  var LB_WC_MAX=9999999;
  var LB_WC_ZW=String.fromCharCode(8203);
  /* what a heading is known by: its words, lower case */
  function lbWcKey(name){
    return String(name||'').split(LB_WC_ZW).join('').replace(/\s+/g,' ').trim()
      .toLowerCase().slice(0,80);
  }
  function lbWcNorm(v){
    if(!v||typeof v!=='object'||Array.isArray(v)) return null;
    var o={},n=Math.floor(+v.n),off=[],no=[];
    if(n>=1&&n<=LB_WC_MAX) o.n=n;
    (Array.isArray(v.off)?v.off:[]).forEach(function(k){
      if(typeof k!=='string') return;
      k=lbWcKey(k);
      if(off.indexOf(k)<0&&off.length<60) off.push(k);
    });
    if(off.length) o.off=off;
    /* the parts in their own order, whatever order the file has them in */
    if(Array.isArray(v.no)) LB_WC_PARTS.forEach(function(p){
      if(v.no.indexOf(p[0])>=0) no.push(p[0]);});
    if(no.length) o.no=no;
    if(v.lim&&typeof v.lim==='object'&&!Array.isArray(v.lim)){
      var lim={},c=0;
      Object.keys(v.lim).forEach(function(k){
        var m=Math.floor(+v.lim[k]);
        if(m>=1&&m<=LB_WC_MAX&&c<60){lim[lbWcKey(k)]=m;c++;}
      });
      if(c) o.lim=lim;
    }
    return Object.keys(o).length?o:null;
  }
  function lbWcOf(){return lbWcNorm(pres&&pres.lbwc)||{};}
  function lbWcWords(t){
    t=String(t||'');
    if(t.indexOf(LB_WC_ZW)>=0) t=t.split(LB_WC_ZW).join('');
    return (t.match(/[^\s]+/g)||[]).length;
  }
  /* an equation is a word, drawn or as its code */
  function lbWcMaths(t){
    var fs=t.indexOf('$')<0&&t.indexOf('\\')<0?[]:texFind(t);
    for(var i=fs.length-1;i>=0;i--)
      t=t.slice(0,fs[i].at)+' x '+t.slice(fs[i].end);
    return t;
  }
  /* ---- reading the paragraphs -------------------------------------------- */
  /* citations taken out of a paragraph's words, each kept as it reads;
     `map` is asked for only when there is one */
  function lbWcCites(o,map){
    if(o.t.indexOf('[@')<0&&o.t.indexOf('\\cite')<0) return o;
    var re=new RegExp(CITE_RE.source,'g'),m=map();
    o.t=o.t.replace(re,function(all){
      o.cites.push(citeSubst(all,m));return ' ';});
    return o;
  }
  /* a paragraph of the column being typed in: {st, tb, t, cites, fns} --
     its style, whether it is a table's row, its words, its citations as
     they read and the notes it has marks for */
  function lbWcLive(e,map){
    var o={st:e.getAttribute('data-st')||'',tb:e.hasAttribute('data-tbl'),
      t:'',cites:[],fns:[]};
    (function walk(n){
      for(var c=n.firstChild;c;c=c.nextSibling){
        if(c.nodeType===3){o.t+=c.nodeValue;continue;}
        if(c.nodeType!==1) continue;
        var tg=c.tagName;
        if(tg==='DEL') continue;
        if(tg==='BR'){o.t+=' ';continue;}
        if(tg==='SUP'&&c.hasAttribute('data-fn')){
          o.fns.push(c.getAttribute('data-fn'));continue;}
        if(tg==='SUP'&&c.hasAttribute('data-en')) continue;
        if(tg==='MJX-CONTAINER'||c.classList.contains('an-eqat')){
          o.t+=' x ';continue;}
        if(c.classList.contains('lb-val')){
          o.t+=c.getAttribute('data-show')||'';continue;}
        if(c.classList.contains('lb-cite')){
          o.cites.push(c.getAttribute('data-show')||'');o.t+=' ';continue;}
        if(c.hasAttribute('data-td')||c.hasAttribute('data-tp')) o.t+=' ';
        walk(c);
      }
    })(e);
    /* (the line being typed in has its equations as code) */
    o.t=lbWcMaths(o.t);
    return lbWcCites(o,map);
  }
  /* ...and one as it is stored */
  function lbWcStored(p,map){
    var h=String(p.h||''),o={st:p.st||'',tb:!!p.tbl,
      t:lbWcMaths(valSubst(paraPlain(h))),cites:[],
      fns:[]},m,re=/<sup[^>]*data-fn="([^"]+)"/g;
    while((m=re.exec(h))) o.fns.push(m[1]);
    return lbWcCites(o,map);
  }
  /* the stored sections' paragraphs are read once for the words they hold */
  var lbWcSeen={};
  function lbWcRows(key,map){
    var live=lbTx();
    if(live&&live._lbKey===key&&!live.__lbDead)
      return paraEls(live).map(function(e){return lbWcLive(e,map);});
    var fl=lbFlowOf(key),sig=JSON.stringify([fl.html||fl.text||'',
      pres.cite||'']),got=lbWcSeen[key];
    if(got&&got.of===pres&&got.sig===sig) return got.rows;
    var rows=parasFrom(fl,fl.text,fl.html||'').map(function(p){
      return lbWcStored(p,map);});
    lbWcSeen[key]={of:pres,sig:sig,rows:rows};
    return rows;
  }
  /* ---- the count ---------------------------------------------------------
     {w, all, c, cn, p, pages, heads, parts}: the words counted and the
     words there are, the counted characters (and without spaces) and
     paragraphs, each Heading 1 as {key, name, w, on, lim} and each part
     there is as {id, name, w, on}. A heading's words are those its ticked
     parts give it, and a part's those under the ticked headings: what a
     tick would add or take away. */
  function lbWcTally(){
    var W=lbWcOf(),off={},no={},cmap=null;
    (W.off||[]).forEach(function(k){off[k]=1;});
    (W.no||[]).forEach(function(k){no[k]=1;});
    function map(){return cmap||(cmap=citeOrder());}
    var g={key:'',name:'',w:0,any:false},heads=[g],by={'':g},parts={},
      T={w:0,all:0,c:0,cn:0,p:0};
    function put(part,grp,words,text){
      if(!words) return;
      var pOn=part==='text'||!no[part],gOn=!grp||!off[grp.key];
      T.all+=words;
      if(part!=='text'){
        var P=parts[part]||(parts[part]={w:0});
        if(gOn) P.w+=words;
      }
      if(grp){grp.any=true;if(pOn) grp.w+=words;}
      if(!pOn||!gOn) return;
      T.w+=words;
      if(text!=null){
        var t=text.split(LB_WC_ZW).join('');
        T.c+=t.replace(/\n/g,'').length;T.cn+=t.replace(/\s/g,'').length;
      }
    }
    lbSecList().forEach(function(r){
      lbWcRows(r.id,map).forEach(function(o){
        var st=o.st,n=lbWcWords(o.t);
        if(st==='h1'){
          var key=lbWcKey(o.t);
          /* two headings with the same words are counted as one */
          g=by[key];
          if(!g){g=by[key]={key:key,name:o.t.split(LB_WC_ZW).join('').trim(),
            w:0,any:false};heads.push(g);}
        }
        /* the lists made from the document, and the endnotes at its end,
           are under no heading of their own */
        if(st==='bib'||st==='bibh') put('bib',null,n,o.t);
        else if(LB_WC_TOC.test(st)) put('toc',null,n,o.t);
        else if(st==='en'||st==='enh') put('fn',null,n,o.t);
        else{
          put(o.tb?'tbl':'text',g,n,o.t);
          if(n&&!(o.tb&&no.tbl)&&!off[g.key]) T.p++;
        }
        o.cites.forEach(function(c){put('cite',g,lbWcWords(c),c);});
        o.fns.forEach(function(id){
          var t=String(lbFnText(id)).replace(/<[^>]*>/g,' ');
          put('fn',g,lbWcWords(t),t);
        });
      });
    });
    /* captions and text boxes, on whichever page they are */
    (pres.slides||[]).forEach(function(s){
      (s.annots||[]).forEach(function(a){
        if(!a||a.k!=='text'||a.flow||a.hide) return;
        var t=String(a.text||'');
        put('box',null,lbWcWords(t),t);
      });
    });
    T.pages=(pres.slides||[]).length;
    T.heads=heads.filter(function(h){return h.any;}).map(function(h){
      return {key:h.key,name:h.name,w:h.w,on:!off[h.key],
        lim:(W.lim||{})[h.key]||0};
    });
    /* one heading is no choice */
    if(T.heads.length<2&&!(W.off||[]).length&&!W.lim) T.heads=[];
    T.parts=LB_WC_PARTS.filter(function(p){return parts[p[0]];})
      .map(function(p){
        return {id:p[0],name:p[1],w:parts[p[0]].w,on:!no[p[0]]};});
    T.n=W.n||0;
    return T;
  }
  /* how many words now, as the count shows them */
  function lbWordsNow(){return isLogbook()?lbWcTally().w:0;}
  /* the words highlighted in the text, or 0 */
  function lbWcSel(){
    var tx=lbTx(),s=window.getSelection();
    if(!tx||!s||!s.rangeCount||s.isCollapsed) return 0;
    var r=s.getRangeAt(0);
    if(!tx.contains(r.startContainer)||!tx.contains(r.endContainer)) return 0;
    return lbWcWords(String(s));
  }
  function lbWcNum(n){return (n||0).toLocaleString();}
  /* ---- Today's words ----
     How far the count has moved since this logbook was first on screen
     today, and an aim for the day to write towards. Both are the writer's
     and not the file's, so they are kept in the browser: the count the
     day began at, by the logbook's name, and one aim for every logbook. */
  var LB_DAY_KEY='jv-lbday',LB_DAY_AIM_KEY='jv-lbday-aim';
  function lbDayStamp(){
    var d=new Date();
    return d.getFullYear()+'-'+(d.getMonth()+1)+'-'+d.getDate();
  }
  /* the count this logbook began the day at: `w`, the first time today */
  function lbDayStart(w){
    var all={},name=String(pres.name||''),day=lbDayStamp();
    try{all=JSON.parse(lsGet(LB_DAY_KEY)||'{}')||{};}catch(e){all={};}
    var r=all[name];
    if(r&&r.d===day&&typeof r.w==='number') return r.w;
    /* a logbook named after it opened (a new one is named once it is
       made) keeps the count it opened with, held on it, never saved */
    var mem=pres&&pres.__lbDay;
    if(mem&&mem.d===day&&typeof mem.w==='number') w=mem.w;
    else{
      try{Object.defineProperty(pres,'__lbDay',{value:{d:day,w:w},
        enumerable:false,writable:true,configurable:true});}catch(e){}
    }
    /* a day begun: the days before it are let go */
    Object.keys(all).forEach(function(k){
      if(!all[k]||all[k].d!==day) delete all[k];});
    all[name]={d:day,w:w};
    lsSet(LB_DAY_KEY,JSON.stringify(all),true);
    return w;
  }
  function lbDayAim(){
    var v=Math.floor(+lsGet(LB_DAY_AIM_KEY));
    return v>=1&&v<=LB_WC_MAX?v:0;
  }
  /* "+312" or, when more was cut than written, a minus and the number */
  function lbDaySay(n){
    return (n<0?'\u2212':'+')+lbWcNum(Math.abs(n));
  }
  /* ---- the count on the ribbon and at the foot of the window ------------- */
  function lbCountSync(){
    var foot=$('#sht-words'),on=isLogbook();
    if(foot&&foot.hidden===on) foot.hidden=!on;
    if(!on) return;
    var T=lbWcTally(),sel=lbWcSel(),words,state='';
    if(sel) words=lbWcNum(sel)+' of '+lbWcNum(T.w)+' words';
    else if(T.n){
      words=lbWcNum(T.w)+' / '+lbWcNum(T.n)+' words';
      state=T.w>T.n?'over':T.w>=T.n*0.9?'near':'';
    } else words=lbWcNum(T.w)+' word'+(T.w===1?'':'s');
    /* with an aim for the day, the foot of the window says how the day
       is going; the ribbon's count stays the width it is */
    T.day=T.w-lbDayStart(T.w);
    var aim=lbDayAim(),today=(aim&&!sel)?', '+lbDaySay(T.day)+' today':'';
    ['lb-count','sht-words'].forEach(function(id){
      var b=$('#'+id),t=b&&b.querySelector('.lb-count-t');
      if(!t) return;
      var say=words+(id==='sht-words'?today:'');
      if(t.textContent!==say) t.textContent=say;
      if((b.getAttribute('data-limit')||'')!==state){
        if(state) b.setAttribute('data-limit',state);
        else b.removeAttribute('data-limit');
      }
    });
    if(typeof lbNavSoon==='function'&&(T.n||lbWcOf().lim)) lbNavSoon();
    lbWcDraw(T);
  }
  /* ---- changing what is counted ------------------------------------------ */
  function lbWcSet(fn){
    flushTextEdits();histTyped();
    var W=lbWcOf();
    fn(W);
    W=lbWcNorm(W);
    if(W) pres.lbwc=W; else delete pres.lbwc;
    markDirty();
    lbNavSig='';
    lbCountSync();
    lbWcDraw(null,true);
    if(typeof lbNavSync==='function') lbNavSync();
    if(typeof lbProofSoon==='function') lbProofSoon(0);
  }
  function lbWcToggle(list,key,on){
    return function(W){
      var a=(W[list]||[]).filter(function(k){return k!==key;});
      if(!on) a.push(key);
      W[list]=a;
    };
  }
  /* ---- the pop-up: what the count is made of ----------------------------- */
  var lbWcMenuEl=null;
  function lbWcRow(m,name,n,on,title,change){
    var row=document.createElement('label');row.className='lb-wc-row';
    var ck=document.createElement('input');ck.type='checkbox';ck.checked=on;
    ck.addEventListener('change',function(){change(ck.checked);});
    var nm=document.createElement('span');nm.className='lb-wc-name';
    nm.textContent=name;
    var num=document.createElement('span');num.className='lb-wc-n';
    num.textContent=lbWcNum(n);
    row.appendChild(ck);row.appendChild(nm);row.appendChild(num);
    row.title=title;
    m.appendChild(row);
    return row;
  }
  function lbWcNumBox(value,label,hint,put){
    var inp=document.createElement('input');
    inp.type='number';inp.min='1';inp.step='1';inp.className='pz-num lb-wc-lim';
    inp.setAttribute('aria-label',label);inp.title=label;
    inp.placeholder=hint;
    if(value) inp.value=String(value);
    inp.addEventListener('keydown',function(e){
      if(e.key==='Enter'){e.preventDefault();inp.blur();}
      if(e.key!=='Escape') e.stopPropagation();
    });
    inp.addEventListener('change',function(){
      var v=Math.floor(+inp.value);
      put(v>=1&&v<=LB_WC_MAX?v:0);
    });
    return inp;
  }
  function lbWcStat(host,label,value){
    var d=document.createElement('div');d.className='proof-num';
    var a=document.createElement('span');a.textContent=label;
    var b=document.createElement('b');b.textContent=value;
    d.appendChild(a);d.appendChild(b);host.appendChild(d);
  }
  /* Drawn again as the words change, but never under a number being
     typed; a change made in it (`own`) draws it at once, and the box the
     keyboard was in has the keyboard again. */
  function lbWcDraw(T,own){
    var m=lbWcMenuEl;
    if(!m||!m.isConnected||m.hidden) return;
    var ae=document.activeElement,at=-1;
    if(ae&&m.contains(ae)){
      if(!own&&ae.type==='number') return;
      at=[].indexOf.call(m.querySelectorAll('input'),ae);
    }
    T=T||lbWcTally();
    var top=m.scrollTop;
    m.innerHTML='';
    var nums=document.createElement('div');nums.className='proof-nums lb-wc-nums';
    lbWcStat(nums,'Words',lbWcNum(T.w));
    lbWcStat(nums,'Pages',lbWcNum(T.pages));
    lbWcStat(nums,'Characters',lbWcNum(T.c));
    lbWcStat(nums,'Paragraphs',lbWcNum(T.p));
    lbWcStat(nums,'Without spaces',lbWcNum(T.cn));
    if(T.day==null) T.day=T.w-lbDayStart(T.w);
    lbWcStat(nums,'Today',lbDaySay(T.day)+(Math.abs(T.day)===1?' word'
      :' words'));
    var sel=lbWcSel();
    if(sel) lbWcStat(nums,'Highlighted',lbWcNum(sel)+(sel===1?' word':' words'));
    m.appendChild(nums);
    if(T.w!==T.all){
      var all=document.createElement('div');all.className='lb-wc-note';
      all.textContent=lbWcNum(T.all)+' words with everything counted';
      m.appendChild(all);
    }
    if(T.heads.length){
      menuHead(m,'counted, heading by heading');
      T.heads.forEach(function(h){
        var row=lbWcRow(m,h.name||'Before the first heading',h.w,h.on,
          h.on?'Counted. Untick to leave these words out of the count'
            :'Left out of the count',
          function(on){lbWcSet(lbWcToggle('off',h.key,on));});
        if(h.lim&&h.w>h.lim) row.classList.add('lb-wc-over');
        row.appendChild(lbWcNumBox(h.lim,'A word limit for the words under '
          +(h.name?'“'+h.name+'”':'the first heading'),'limit',function(v){
          lbWcSet(function(W){
            var lim=W.lim||{};
            if(v) lim[h.key]=v; else delete lim[h.key];
            W.lim=lim;
          });
        }));
      });
    }
    if(T.parts.length){
      menuHead(m,'counted as well');
      T.parts.forEach(function(p){
        lbWcRow(m,p.name,p.w,p.on,
          p.on?'Counted. Untick to leave these words out of the count'
            :'Left out of the count',
          function(on){lbWcSet(lbWcToggle('no',p.id,on));});
      });
    }
    menuHead(m,'word limit');
    var lr=document.createElement('div');lr.className='lb-wc-limrow';
    lr.appendChild(lbWcNumBox(T.n,'The word limit for the whole logbook',
      'e.g. 3000',
      function(v){lbWcSet(function(W){if(v) W.n=v; else delete W.n;});}));
    var say=document.createElement('span');say.className='lb-wc-say';
    if(T.n){
      var d=T.n-T.w;
      say.textContent=d>=0?lbWcNum(d)+(d===1?' word':' words')+' left'
        :lbWcNum(-d)+(d===-1?' word':' words')+' over the limit';
      if(d<0) say.classList.add('lb-wc-over');
    } else say.textContent='No limit set';
    lr.appendChild(say);
    m.appendChild(lr);
    /* an aim for the day: the writer's, for every logbook */
    menuHead(m,'aim for today');
    var dr=document.createElement('div');dr.className='lb-wc-limrow';
    var aim=lbDayAim();
    dr.appendChild(lbWcNumBox(aim,'How many words to write in a day',
      'e.g. 500',function(v){
        lsSet(LB_DAY_AIM_KEY,v?String(v):'',true);
        lbCountSync();lbWcDraw(null,true);
      }));
    var ds=document.createElement('span');ds.className='lb-wc-say';
    ds.textContent=!aim?'No aim set'
      :T.day>=aim?'Reached: '+lbWcNum(T.day)+' words today'
      :lbWcNum(aim-Math.max(0,T.day))+' to go';
    dr.appendChild(ds);
    m.appendChild(dr);
    m.scrollTop=top;
    lbWcPlace(m);
    var back=at>=0?m.querySelectorAll('input')[at]:null;
    if(back) try{back.focus({preventScroll:true});}catch(e){}
  }
  /* under the button on the ribbon; over the one at the foot of the
     window, its right edge on the button's, however tall it has grown */
  function lbWcPlace(m){
    var btn=m._lbBtn;
    if(!btn||!btn.isConnected) return;
    floatMenu(btn,m);
    if(btn.id!=='sht-words') return;
    var r=btn.getBoundingClientRect(),h=m.offsetHeight,w=m.offsetWidth;
    m.style.top=Math.max(8,Math.round(r.top-h-6))+'px';
    m.style.left=Math.max(8,Math.round(Math.min(r.right,window.innerWidth-8)
      -w))+'px';
  }
  function lbWcOpen(btn){
    var m=document.createElement('div');
    m.className='sh-menu lb-wc-menu';m.id='lb-count-menu';
    m.addEventListener('keydown',function(e){
      if(e.key!=='Escape') e.stopPropagation();});
    lbWcMenuEl=m;m._lbBtn=btn;
    flushTextEdits();
    overlayMount(btn,m);
    lbWcDraw();
  }
  /* ---- the Headings pane ------------------------------------------------- */
  /* With a limit set, each Heading 1 in the Navigation pane says its
     words, and its own limit when it has one. `heads` are lbHeadings'. */
  function lbWcNavOn(){var W=lbWcOf();return !!(W.n||W.lim);}
  function lbWcNavSay(){
    if(!lbWcNavOn()) return null;
    var out={};
    lbWcTally().heads.forEach(function(h){out[h.key]=h;});
    return out;
  }
  function lbWcNavMark(b,hd,say){
    if(!say||hd.st!=='h1') return;
    var h=say[lbWcKey(hd.t)];
    if(!h) return;
    b.appendChild(document.createTextNode(' '));
    var n=document.createElement('span');n.className='lb-nav-n';
    n.textContent=h.on?lbWcNum(h.w)+(h.lim?' / '+lbWcNum(h.lim):''):'not counted';
    if(h.on&&h.lim&&h.w>h.lim) n.classList.add('lb-wc-over');
    b.appendChild(n);
    b.title+=h.on?' ('+lbWcNum(h.w)+' words)':' (not counted)';
  }
  /* ---- the doors --------------------------------------------------------- */
  function lbWcBoot(){
    ['lb-count','sht-words'].forEach(function(id){
      var b=$('#'+id);
      if(!b) return;
      b.addEventListener('mousedown',function(e){e.preventDefault();});
      b.addEventListener('click',function(e){
        e.stopPropagation();
        if(b.getAttribute('aria-expanded')==='true'){
          overlayDrop(lbWcMenuEl);
          b.setAttribute('aria-expanded','false');
        } else lbWcOpen(b);
      });
    });
    /* words highlighted are counted on their own: the count is read again
       only as a highlight comes, changes or goes */
    var t=null,was=0;
    document.addEventListener('selectionchange',function(){
      if(!isLogbook()||mode!=='edit') return;
      clearTimeout(t);
      t=setTimeout(function(){
        var now=lbWcSel();
        if(now===was) return;
        was=now;lbCountSync();
      },180);
    });
  }
