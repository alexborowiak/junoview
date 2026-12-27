/* 53f-code-walk.js: a code walkthrough, line by line.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Code walkthrough ----
     A code box's steps: at each step some lines are lit and the rest
     dimmed, with a few words under the code where the step has them. The
     show's clicks go through the steps as they go through a chart's series
     or a flip book's pages: a walkthrough is one more thing that takes
     clicks (extraStops, 15-annotations.js), so flipPlan says when, and the
     presenter window, the story, a PDF's page per click and the standalone
     page's player all get it from there.

     `a.walk` is {s: [{l, t, o}], f, r}. `l` is the lines lit, "3-5, 8",
     counted from 1 (absent means every line). `t` is the step's words. `o`
     is 1 for the step that lights the output, which is not on the slide
     before it. `f` is 1 when the first step is lit as the code arrives,
     with no click of its own. `r` is how many lines are shown at once when
     the code is longer than the box should be: the box keeps that height
     and the code moves under it to what is lit.

     At rest (the editor, a thumbnail, a PDF of whole pages) the code is
     whole. The line numbers follow the code as it is edited (cwFollow), so
     typing above a step does not leave it lighting the wrong line. */
  function cwOf(a){
    var w=a&&a.k==='code'&&a.walk;
    return (w&&typeof w==='object'&&Array.isArray(w.s))?w.s:[];
  }
  function cwClicks(a){
    var n=cwOf(a).length;
    return n?Math.max(0,n-(a.walk.f?1:0)):0;
  }
  function cwOnSlide(s){
    return ((s&&s.annots)||[]).some(function(a){
      return a&&!a.hide&&cwClicks(a)>0;});
  }
  function cwRows(a){
    var r=cwOf(a).length?Math.round(+a.walk.r):0;
    return (r>=2&&r<=200)?r:0;
  }
  /* "3-5, 8" as [[3,5],[8,8]]; what is not a line number is let go */
  function cwSpans(l){
    var out=[];
    String(l==null?'':l).split(/[,;\s]+/).forEach(function(p){
      var m=/^(\d+)(?:[-–](\d+))?$/.exec(p);
      if(!m) return;
      var x=+m[1],y=m[2]?+m[2]:x;
      if(x<1||y<1) return;
      out.push([Math.min(x,y),Math.max(x,y)]);
    });
    out.sort(function(p,q){return p[0]-q[0];});
    var got=[];
    out.forEach(function(p){
      var last=got[got.length-1];
      if(last&&p[0]<=last[1]+1) last[1]=Math.max(last[1],p[1]);
      else got.push(p);
    });
    return got;
  }
  function cwText(spans){
    return spans.map(function(p){
      return p[0]===p[1]?String(p[0]):p[0]+'-'+p[1];}).join(', ');
  }
  function cwLit(spans,n){
    return spans.some(function(p){return n>=p[0]&&n<=p[1];});
  }
  /* what a step is called: "Lines 3 to 5 and 8", "Output", "All the code" */
  function cwSay(st){
    if(st&&st.o) return 'Output';
    var sp=cwSpans(st&&st.l);
    if(!sp.length) return 'All the code';
    var one=sp.length===1&&sp[0][0]===sp[0][1];
    var w=sp.map(function(p){
      return p[0]===p[1]?String(p[0]):p[0]+' to '+p[1];});
    return (one?'Line ':'Lines ')+(w.length>1
      ?w.slice(0,-1).join(', ')+' and '+w[w.length-1]:w[0]);
  }
  /* Lines follow the code. Two texts share their first lines and their
     last: a number in the first stays, one in the last moves by how many
     lines were added or removed, and what lies in the changed middle keeps
     its place in it as far as there is one. */
  function cwFollow(a,was,now){
    if(!cwOf(a).length||was===now) return;
    var A=cbSrcLines(was),B=cbSrcLines(now),p=0,q=0;
    while(p<A.length&&p<B.length&&A[p]===B[p]) p++;
    while(q<A.length-p&&q<B.length-p
      &&A[A.length-1-q]===B[B.length-1-q]) q++;
    var mo=A.length-p-q,mn=B.length-p-q,by=B.length-A.length;
    function at(n,end){
      if(n<=p) return n;
      if(n>A.length-q) return n+by;
      if(!mn) return end?p:p+1;
      return p+((end&&n===p+mo)?mn:Math.min(mn,n-p));
    }
    a.walk.s.forEach(function(st){
      if(!st||!st.l) return;
      var out=[];
      cwSpans(st.l).forEach(function(sp){
        var x=at(sp[0],false),y=at(sp[1],true);
        if(y>=x) out.push([x,y]);
      });
      /* a step whose lines are gone lights none: it says so in the pane
         rather than lighting all of the code */
      st.l=out.length?cwText(cwSpans(cwText(out))):'0';
    });
  }
  /* which step is up: its number from 0, or -1 for the code at rest */
  var cwPrev=null;   /* the pane's: {a, k} */
  function cwAt(s,a){
    var n=cwOf(a).length;
    if(!n) return -1;
    var f=a.walk.f?1:0,cursor=null;
    if(mode==='view'){
      if(printAll) return -1;
      cursor=revealCount;
    } else if(typeof storyAt==='number') cursor=storyAt;
    else return (cwPrev&&cwPrev.a===a)?Math.min(n-1,cwPrev.k):-1;
    var base=stepBase(s,a);
    /* one step lit as the code arrives takes no click, so it is in no list
       of what does */
    if(base==null) return f?0:-1;
    var k=cursor-base-1+f;
    if(cwBuilt(s,a)>=cursor) return -1;      /* not on the slide yet */
    return Math.max(f?0:-1,Math.min(n-1,k));
  }
  /* the stop the box itself arrives on, or -1 */
  function cwBuilt(s,a){
    if(!a.anim) return -1;
    var st=slideBuildSteps(s).map[a.anim.order||0];
    if(st==null) return -1;
    var sp=flipPlan(s).stop[st];
    return sp==null?st:sp;
  }
  /* the first step with the output, or -1: before it the output is off */
  function cwOutAt(a){
    var at=-1;
    cwOf(a).forEach(function(st,k){if(at<0&&st&&st.o) at=k;});
    return at;
  }
  /* ---- on the slide ----
     The face's lines are each in a span of their own (cbFace), and the
     words of every step stand in one place under the code, as tall as the
     longest, so nothing on the slide moves as they change. What is lit is
     said on the elements that are there, not by drawing the box again: so
     the light moves and the code scrolls. */
  function cwLineHtml(h,n){
    return '<span class="cw-ln" data-ln="'+(n+1)+'">'+h+'</span>';
  }
  function cwSayEl(a){
    var st=cwOf(a);
    if(!st.some(function(x){return x&&String(x.t||'').trim();})) return null;
    var d=document.createElement('div');
    d.className='cw-say';
    st.forEach(function(x,k){
      var t=document.createElement('div');
      t.className='cw-t';t.setAttribute('data-k',k);
      t.textContent=String((x&&x.t)||'').trim();
      d.appendChild(t);
    });
    return d;
  }
  function cwPaint(layer,s){
    if(!layer||!s) return;
    (s.annots||[]).forEach(function(a,i){
      if(!a||a.hide||!cwOf(a).length) return;
      var el=layer.querySelector('div.an-item.an-code[data-idx="'+i+'"]');
      if(el) cwPaintEl(el,s,a);
    });
  }
  function cwPaintEl(el,s,a){
    var k=cwAt(s,a),st=k>=0?cwOf(a)[k]:null;
    var spans=st&&!st.o?cwSpans(st.l):[],dim=!!st&&(!!st.o||!!st.l);
    var rows=cwRows(a),pre=el.querySelector('.an-code-pre');
    el.classList.add('an-code-walk');
    el.classList.toggle('cw-dim',dim);
    el.classList.toggle('cw-lit-out',!!(st&&st.o));
    var oa=cwOutAt(a);
    el.classList.toggle('cw-no-out',oa>=0&&k<oa
      &&!(mode==='view'&&printAll)&&(mode==='view'||k>=0));
    $$('.cw-ln',el).forEach(function(ln){
      ln.classList.toggle('lit',dim&&cwLit(spans,+ln.getAttribute('data-ln')));});
    $$('.cw-t',el).forEach(function(t){
      t.classList.toggle('on',+t.getAttribute('data-k')===k
        &&!!t.textContent);});
    var src=el.querySelector('.an-code-src');
    if(src) src.style.setProperty('--cw-rows',rows||'');
    el.classList.toggle('cw-window',rows>0&&cbVis(a).rows.length>rows);
    if(!pre) return;
    var em=(rows>0&&st&&spans.length)?cwScroll(a,pre,spans,rows):0;
    pre.style.transform=em?'translateY(-'+em+'em)':'';
  }
  /* how far the code is moved up, in its own em, for the lit lines to be in
     the middle of what is shown: measured where it is laid out (a long line
     may wrap), counted where it is not */
  function cwScroll(a,pre,spans,rows){
    var LH=1.45,v=cbVis(a),first=-1,last=-1;
    v.rows.forEach(function(n,r){
      if(!cwLit(spans,n+1)) return;
      if(first<0) first=r;
      last=r;
    });
    if(first<0) return 0;
    var top=first*LH,foot=(last+1)*LH,all=v.rows.length*LH;
    var box=pre.getBoundingClientRect();
    if(box.height>0&&pre.offsetHeight>0){
      var k=box.height/pre.offsetHeight,fs=parseFloat(getComputedStyle(pre).fontSize)||16;
      var ln=pre.querySelectorAll('.cw-ln'),x=ln[first],y=ln[last];
      if(x&&y){
        var tx=x.getBoundingClientRect(),ty=y.getBoundingClientRect(),
          pad=parseFloat(getComputedStyle(pre).paddingTop)||0;
        var t0=box.top+pad*k;
        top=(tx.top-t0)/k/fs;foot=(ty.bottom-t0)/k/fs;
        all=(pre.offsetHeight-2*pad)/fs;
      }
    }
    var win=rows*LH,want=(top+foot)/2-win/2;
    /* lit lines taller than what is shown: their beginning */
    if(foot-top>win) want=top;
    return Math.round(Math.max(0,Math.min(want,all-win))*100)/100;
  }
  /* ---- the pane (Code › Walkthrough) ----
     The code, its lines numbered: drag over the ones a step is to light.
     Under it the steps, each with its lines, its words, and Earlier, Later
     and Delete; the one pressed is up on the slide. */
  var cwSel=null,cwK=-1,cwDrag=null,cwPick=null,cwTm=0;
  function cwBox(){
    var s=pres&&pres.slides&&pres.slides[cur],ix=selIdxs(),a=null;
    if(s&&ix.length===1) a=(s.annots||[])[ix[0]];
    return (a&&a.k==='code')?a:null;
  }
  function cwPaneOn(){
    var p=$('#cwpane');
    return !!p&&!p.hidden;
  }
  function cwPane(on){
    if(on){
      paneShow('cwpane');
      cwPick=null;
      var a=cwBox();
      cwK=a&&cwOf(a).length?0:-1;
      cwPaneSync(true);
    } else paneHide('cwpane');
  }
  /* the step up on the slide is the pane's, while the pane is open on the
     box that is selected */
  function cwShow(a,k){
    clearInterval(cwTm);cwTm=0;
    cwPrev=(a&&k>=0)?{a:a,k:k}:null;
    var l=stage.querySelector('.annot-layer');
    if(l&&mode==='edit') cwPaint(l,pres.slides[cur]);
  }
  function cwCommit(a){
    markDirty();
    var l=stage.querySelector('.annot-layer'),s=pres.slides[cur];
    if(l) renderAnnots(l,s);
    if(typeof renderFilm==='function') renderFilm();
    if(typeof animPaneSync==='function') animPaneSync();
    cwPaneSync(true);
  }
  /* the lines highlighted in the code being typed, or in the pane */
  function cwTyped(a){
    var l=stage.querySelector('.annot-layer'),s=pres.slides[cur],
      i=(s.annots||[]).indexOf(a);
    var ta=l&&l.querySelector('.an-item.an-code[data-idx="'+i+'"] .an-code-ta');
    if(ta) return cwTaLines(ta);
    return (cwSel&&cwSel.a===a&&cwSel.src===String(a.text||''))?cwSel.l:'';
  }
  function cwTaLines(ta){
    var v=ta.value,x=ta.selectionStart,y=ta.selectionEnd;
    if(y>x&&v.charAt(y-1)==='\n') y--;
    var from=v.slice(0,x).split('\n').length,to=v.slice(0,y).split('\n').length;
    return from===to?String(from):from+'-'+to;
  }
  /* called as a code box's editor is left (53b) */
  function cwNote(a,ta){
    cwSel={a:a,l:cwTaLines(ta),src:ta.value.replace(/\r/g,'')};
  }
  function cwAdd(st){
    var a=cwBox();
    if(!a) return;
    if(lockedAll(a)){toast('This code box is locked: unlock it on the Object tab');return;}
    if(!st){
      var l=cwPick&&cwPick.a===a?cwPick.l:cwTyped(a);
      if(!l){
        toast('Drag over lines, then press Add step',6000);
        return;
      }
      st={l:l};
    }
    flushTextEdits();
    if(typeof histSettle==='function') histSettle();
    if(!a.walk||typeof a.walk!=='object'||!Array.isArray(a.walk.s)) a.walk={s:[]};
    /* after the step that is up, so a step can be put between two */
    var at=(cwPaneOn()&&cwK>=0&&cwK<a.walk.s.length)?cwK+1:a.walk.s.length;
    a.walk.s.splice(at,0,st);
    cwK=at;cwPick=null;cwSel=null;
    cwPrev={a:a,k:at};
    cwCommit(a);
  }
  function cwMove(a,k,to){
    var s=a.walk.s;
    if(to<0||to>=s.length) return;
    var x=s.splice(k,1)[0];
    s.splice(to,0,x);
    cwK=to;cwPrev={a:a,k:to};
    cwCommit(a);
  }
  function cwDel(a,k){
    a.walk.s.splice(k,1);
    if(!a.walk.s.length) delete a.walk;
    cwK=Math.min(k,cwOf(a).length-1);
    cwPrev=cwK>=0?{a:a,k:cwK}:null;
    cwCommit(a);
  }
  /* the steps one after another on the slide, as the show has them */
  function cwPlay(a){
    var n=cwOf(a).length,k=-1;
    if(cwTm){cwShow(a,cwK);cwPaneSync(true);return;}
    cwShow(a,-1);
    cwTm=setInterval(function(){
      k++;
      if(k>=n||!cwPaneOn()||cwBox()!==a){
        clearInterval(cwTm);cwTm=0;
        cwPrev=cwK>=0?{a:a,k:cwK}:null;
        cwPaneSync(true);
      } else cwPrev={a:a,k:k};
      var l=stage.querySelector('.annot-layer');
      if(l) cwPaint(l,pres.slides[cur]);
      cwRowMark(cwTm?k:cwK);
    },1400);
    cwPaneSync(true);
  }
  function cwRowMark(k){
    $$('#cwpane .cw-row').forEach(function(r,i){r.classList.toggle('on',i===k);});
  }
  /* the pane drawn again; `force` even while one of its fields is typed in */
  function cwPaneSync(force){
    var p=$('#cwpane');
    if(!p||p.hidden) return;
    var body=$('#cwpane-body'),a=cwBox();
    if(!force&&body.contains(document.activeElement)
       &&/^(INPUT|TEXTAREA)$/.test(document.activeElement.tagName)) return;
    var key=a?(a.oid||'')+'|'+a.lang+'|'+a.cth+'|'+a.text+'|'+!!a.out
      +JSON.stringify(a.walk||0)+cwK+!!cwTm+(cwPick?cwPick.l:''):'';
    if(!force&&body._key===key) return;
    body._key=key;
    if(!a){
      body.innerHTML='';
      body.appendChild(cwEl('div','cw-note','Select a code box to set the '
        +'steps of its walkthrough.'));
      if(cwPrev){cwPrev=null;}
      return;
    }
    if(cwK>=cwOf(a).length) cwK=cwOf(a).length-1;
    if(cwPrev&&cwPrev.a!==a) cwPrev=null;
    var keep=body.scrollTop,list=body.querySelector('.cw-code'),
      at=list?list.scrollTop:0;
    body.innerHTML='';
    body.appendChild(cwEl('div','cw-note',cwOf(a).length
      ?'Drag over lines, then press Add step, or Use for this step.'
      :'Drag over lines, then press Add step. Each step is a click.'));
    var code=cwCodeEl(a);
    body.appendChild(code);
    code.scrollTop=at;
    body.appendChild(cwDoEl(a));
    cwOf(a).forEach(function(st,k){body.appendChild(cwRowEl(a,st,k));});
    if(cwOf(a).length) body.appendChild(cwMoreEl(a));
    body.scrollTop=keep;
    if(!cwTm){
      var l=stage.querySelector('.annot-layer');
      cwPrev=cwK>=0?{a:a,k:cwK}:null;
      /* (never the box being typed in: its lines are the editor's) */
      if(l&&mode==='edit'&&!l.querySelector('.an-code.an-editing'))
        cwPaint(l,pres.slides[cur]);
    }
  }
  function cwEl(tag,cls,txt){
    var e=document.createElement(tag);
    if(cls) e.className=cls;
    if(txt!=null) e.textContent=txt;
    if(tag==='button') e.type='button';
    return e;
  }
  function cwBtn(icon,word,tip,fn){
    var b=cwEl('button','dbtn cw-b');
    b.innerHTML=bic(icon)+' ';
    b.appendChild(document.createTextNode(word));
    b.title=tip;
    b.addEventListener('click',function(e){e.stopPropagation();fn();});
    return b;
  }
  /* the code, to drag over */
  function cwCodeEl(a){
    var T=cbTheme(a.cth),d=cwEl('div','cw-code');
    d.style.background=cbBoxBg(a,T);d.style.color=T.fg;
    var st=cwOf(a)[cwK],spans=cwSpans(cwPick&&cwPick.a===a?cwPick.l:st&&st.l);
    cbLines(String(a.text||''),a.lang,a.cth).forEach(function(h,n){
      var r=cwEl('div','cw-cl'+(cwLit(spans,n+1)?' on':''));
      r.setAttribute('data-n',n+1);
      r.innerHTML='<span class="cw-no">'+(n+1)+'</span><span class="cw-tx">'
        +(h||' ')+'</span>';
      d.appendChild(r);
    });
    function line(e){
      var r=e.target&&e.target.closest&&e.target.closest('.cw-cl');
      return r?+r.getAttribute('data-n'):0;
    }
    function mark(){
      var sp=cwSpans(cwPick.l);
      $$('.cw-cl',d).forEach(function(r){
        r.classList.toggle('on',cwLit(sp,+r.getAttribute('data-n')));});
    }
    d.addEventListener('pointerdown',function(e){
      var n=line(e);
      if(!n||e.button) return;
      e.preventDefault();
      /* Ctrl adds to what is chosen; a click on a chosen line takes the
         line away */
      var old=(e.ctrlKey||e.metaKey)?cwSpans(cwPick&&cwPick.a===a?cwPick.l
        :st&&st.l):[];
      if(old.length&&cwLit(old,n)){
        var left=[];
        old.forEach(function(p){
          for(var q=p[0];q<=p[1];q++) if(q!==n) left.push(q);});
        cwPick={a:a,l:left.join(',')?cwText(cwSpans(left.join(','))):''};
        mark();cwPaneSync(true);
        return;
      }
      cwDrag={from:n,old:old};
      cwPick={a:a,l:cwText(cwSpans(cwText(old.concat([[n,n]]))))};
      mark();
    });
    d.addEventListener('pointermove',function(e){
      if(!cwDrag||!e.buttons) return;
      var n=line(e); if(!n) return;
      cwPick={a:a,l:cwText(cwSpans(cwText(cwDrag.old.concat(
        [[Math.min(n,cwDrag.from),Math.max(n,cwDrag.from)]]))))};
      mark();
    });
    d.addEventListener('pointerup',function(){
      if(!cwDrag) return;
      cwDrag=null;cwPaneSync(true);
    });
    return d;
  }
  function cwDoEl(a){
    var d=cwEl('div','cw-do'),n=cwOf(a).length;
    var pick=cwPick&&cwPick.a===a&&cwPick.l?cwPick.l:'';
    var add=cwBtn('plus','Add step','A step that lights the lines chosen here, '
      +'or highlighted in the code'+(n?', after the step that is up':''),
      function(){cwAdd();});
    add.classList.add('primary');
    d.appendChild(add);
    if(pick&&cwK>=0&&cwOf(a)[cwK]&&!cwOf(a)[cwK].o)
      d.appendChild(cwBtn('tick','Use for this step','Light the lines chosen '
        +'here at step '+(cwK+1)+' instead',function(){
        a.walk.s[cwK].l=cwPick.l;cwPick=null;cwCommit(a);}));
    d.appendChild(cwBtn('code','All the code','A step that lights every line',
      function(){cwAdd({});}));
    if(a.out&&typeof a.out==='object'&&cwOutAt(a)<0)
      d.appendChild(cwBtn('output','Output','Add a step that shows the output',
        function(){cwAdd({o:1});}));
    if(n) d.appendChild(cwBtn(cwTm?'stop':'play',cwTm?'Stop':'Preview',
      cwTm?'Stop the preview':'Go through the steps on the slide',
      function(){cwPlay(a);}));
    return d;
  }
  function cwRowEl(a,st,k){
    var d=cwEl('div','cw-row'+(k===cwK?' on':'')),n=cwOf(a).length;
    var head=cwEl('button','cw-head');
    head.appendChild(cwEl('b','',String(k+1)));
    head.appendChild(cwEl('span','',st.l==='0'?'No line is lit: choose lines'
      :cwSay(st)));
    head.title='Show this step on the slide';
    head.setAttribute('aria-pressed',String(k===cwK));
    function up(){
      if(cwK===k&&!cwTm&&!cwPick) return;
      cwK=k;cwPick=null;cwShow(a,k);
      cwPaneSync(true);
    }
    head.addEventListener('click',up);
    d.appendChild(head);
    if(!st.o){
      var lw=cwEl('label','cw-f');
      lw.appendChild(cwEl('span','','Lines'));
      var li=cwEl('input','cw-in');
      li.type='text';li.value=st.l==='0'?'':(st.l||'');
      li.placeholder='all';li.spellcheck=false;
      li.title='The lines lit, such as 3-5, 8. Empty lights every line';
      li.addEventListener('keydown',function(e){
        e.stopPropagation();
        if(e.key==='Enter'){e.preventDefault();li.blur();}
      });
      li.addEventListener('change',function(){
        var v=cwText(cwSpans(li.value));
        if(v===(st.l||'')) {li.value=v;return;}
        if(v) st.l=v; else delete st.l;
        cwK=k;cwPick=null;cwCommit(a);
      });
      lw.appendChild(li);d.appendChild(lw);
    }
    var tw=cwEl('label','cw-f');
    tw.appendChild(cwEl('span','','Words'));
    var ta=cwEl('textarea','cw-in');
    ta.rows=Math.max(1,Math.min(4,String(st.t||'').split('\n').length));
    ta.value=st.t||'';ta.placeholder='under the code (optional)';
    ta.title='A few words shown under the code at this step';
    ta.addEventListener('keydown',keysHeld);
    ta.addEventListener('focus',function(){
      if(cwK!==k){cwK=k;cwPick=null;cwShow(a,k);cwRowMark(k);}});
    ta.addEventListener('input',function(){
      ta.rows=Math.max(1,Math.min(4,ta.value.split('\n').length));});
    ta.addEventListener('change',function(){
      var v=ta.value.replace(/\s+$/,'');
      if(v===(st.t||'')) return;
      if(v) st.t=v; else delete st.t;
      cwK=k;cwCommit(a);
    });
    tw.appendChild(ta);d.appendChild(tw);
    var b=cwEl('div','cw-do');
    var e1=cwBtn('up','Earlier','Show this step one click sooner',
      function(){cwMove(a,k,k-1);});
    var l1=cwBtn('down','Later','Show this step one click later',
      function(){cwMove(a,k,k+1);});
    e1.disabled=k===0;l1.disabled=k===n-1;
    b.appendChild(e1);b.appendChild(l1);
    b.appendChild(cwBtn('trash','Delete','Delete this step',
      function(){cwDel(a,k);}));
    d.appendChild(b);
    return d;
  }
  function cwMoreEl(a){
    var d=cwEl('div','cw-more');
    var l1=cwEl('label','md-check'),c=cwEl('input');
    c.type='checkbox';c.checked=!!a.walk.f;
    l1.appendChild(c);
    l1.appendChild(cwEl('span','','The first step is lit as the code appears'));
    c.addEventListener('change',function(){
      if(c.checked) a.walk.f=1; else delete a.walk.f;
      cwCommit(a);
    });
    d.appendChild(l1);
    var l2=cwEl('label','cw-f'),r=cwEl('input','cw-in cw-num');
    l2.appendChild(cwEl('span','','Lines shown at once'));
    r.type='number';r.min=2;r.max=200;r.placeholder='all';
    r.value=cwRows(a)||'';
    r.title='Lines tall; the code scrolls to the lit lines. Empty shows it all';
    r.addEventListener('keydown',function(e){
      e.stopPropagation();
      if(e.key==='Enter'){e.preventDefault();r.blur();}
    });
    r.addEventListener('change',function(){
      var v=Math.round(+r.value);
      if(v>=2) a.walk.r=Math.min(200,v); else delete a.walk.r;
      cwCommit(a);
    });
    l2.appendChild(r);d.appendChild(l2);
    d.appendChild(cwBtn('eraser','Remove the walkthrough','Take every step off '
      +'this code box',function(){
      delete a.walk;cwK=-1;cwPrev=null;cwCommit(a);}));
    return d;
  }
  function cwBoot(){
    var b=$('#cb-walk');
    if(b) b.addEventListener('click',function(e){
      e.stopPropagation();cwPane(!cwPaneOn());});
    var an=$('#anim-walk');
    if(an) an.addEventListener('click',function(e){
      e.stopPropagation();cwPane(!cwPaneOn());});
    var x=$('#cwpane-close');
    if(x) x.addEventListener('click',function(){cwPane(false);});
    var p=$('#cwpane');
    /* closed (or another pane in its place), the code is at rest again */
    if(p&&typeof MutationObserver==='function')
      new MutationObserver(function(){
        if(!p.hidden) return;
        clearInterval(cwTm);cwTm=0;
        if(!cwPrev) return;
        cwPrev=null;
        var l=stage.querySelector('.annot-layer');
        if(l&&mode==='edit') cwPaint(l,pres.slides[cur]);
      }).observe(p,{attributes:true,attributeFilter:['hidden']});
  }
  /* ---- a .pptx ----
     The code at rest, and under it one text box a step, the lines not lit
     mixed with the box's colour. On a step's click its box appears and the
     one over it fades away: so PowerPoint's show is ours, its normal view
     and its printed page are the code whole, and every one of them is code
     a person can copy. `base` the stop before the first click. */
  /* on a slide with a walkthrough every click is named by its stop: a
     build's own step counts builds alone, and would come between two of
     the walkthrough's */
  function cwPptxSteps(items){
    if(!items.some(function(it){
      return it.cwIn!=null||it.cwOut!=null||it.tied;})) return;
    items.forEach(function(it){
      if(it.animStep!=null&&it.animStop!=null) it.animStep=it.animStop;
      if(it.paraStops) it.paraSteps=it.paraStops;
      if(it.cwIn!=null){
        it.animStep=it.animStop=it.cwIn;it.animType='appear';
        delete it.after;delete it.animBy;delete it.casc;
        if(it.cwAfter) it.after=it.cwAfter;      /* a chart's step, 47c */
      }
      if(it.cwOut!=null) it.exitStep=it.cwOut;
      else if(it.exitStop!=null) it.exitStep=it.exitStop;
      /* and a path's */
      (it.mops||[]).forEach(function(m){if(m.stop!=null) m.step=m.stop;});
    });
  }
  function cwMix(c,bg,t){
    var p=parseColor(c),q=parseColor(bg);
    if(!p||!q) return c;
    return '#'+['r','g','b'].map(function(k){
      return ('0'+Math.round(q[k]+(p[k]-q[k])*t).toString(16)).slice(-2);
    }).join('');
  }
  var CW_DIM=0.32;
  function cwPptx(a,box,s,frame){
    var st=cwOf(a),T=cbTheme(a.cth),oa=cwOutAt(a),f=a.walk.f?1:0;
    var bg=cbBoxBg(a,T),page=pageBgOf(s);
    var base=frame==null?stepBase(s,a):null;
    if(base==null){
      /* a page of a flip book's: no clicks on it, so the code at rest */
      return [cbPptxItem(a,box,{rows:cwRows(a)})];
    }
    var deep=parseColor(bg)?bg:page,out=[];
    function item(k,step){
      var x=st[k],sp=x&&!x.o?cwSpans(x.l):[],dim=!!x&&(!!x.o||!!x.l);
      var it=cbPptxItem(a,box,{rows:cwRows(a),spans:sp,dim:dim,
        noOut:oa>=0&&k<oa,out:!!(x&&x.o),step:!!step,
        mix:function(c){return cwMix(c,deep,CW_DIM);},
        say:x?String(x.t||'').trim():''});
      if(k>=0) it.name=(a.name||(cbLangName(a.lang)+' code'))+', step '+(k+1)
        +' of '+st.length;
      return it;
    }
    /* the last first, so each lies under the one before it, and the code
       at rest (or, with the first step lit as it arrives, that step) on top */
    for(var k=st.length-1;k>=f;k--){
      var it=item(k,1);
      it.cwIn=base+k-f;
      if(k<st.length-1) it.cwOut=base+k-f+1;
      out.push(it);
    }
    var top=item(f?0:-1);
    top.cwOut=base;
    out.push(top);
    /* one height, the tallest's, or their feet stand out under the one on
       top in PowerPoint's normal view */
    var tall=0;
    out.forEach(function(x){tall=Math.max(tall,x.h);});
    out.forEach(function(x){x.h=tall;});
    return out;
  }
