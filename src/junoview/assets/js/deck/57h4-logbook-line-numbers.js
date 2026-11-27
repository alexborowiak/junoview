/* 57h4-logbook-line-numbers.js: line numbers in a logbook's margin.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Line numbers ----
     `pres.lbln` {m, n}: m "doc" counts through the document, "page"
     restarts on each page, "sec" in each section; n says every how many
     lines a number is shown. Absent is off. What is counted is what Word
     counts: every line of the running text, an empty one and a picture's
     too, never a table's rows, a note or a header, and not a paragraph
     that says it is left out (`nl`, data-nl).
     The lines are already read. The settle (57h2 lbBrkRead) reads where
     each line of the column is, and the numbers are where those lines are
     (lbLnLines), kept with the section's layout, so an export and another
     section's page draw their own from that. In the editor the column is
     every page at once, and only the pages in view have their numbers
     drawn (and again as they are scrolled to): typing costs one pass over
     numbers already in hand, whatever the length of the document. They are
     drawn beside the column, outside its words, so they are never copied,
     searched or counted. */
  var LB_LN_GAP=6.35;            /* mm from the text, Word's Auto */
  var LB_LN_SZ=0.8;              /* of the running text's type */
  var LB_LN_MS=[['','Off','No line numbers'],
    ['doc','Through the document','1, 2, 3 from the first page to the last'],
    ['page','Start again on each page','Each page counted from 1'],
    ['sec','Start again in each section','Each section counted from 1']];
  var LB_LN_NS=[[1,'Every line'],[2,'Every 2nd line'],[5,'Every 5th line'],
    [10,'Every 10th line']];
  function lbLnNorm(v){
    if(!v||typeof v!=='object'||Array.isArray(v)) return null;
    if(v.m!=='doc'&&v.m!=='page'&&v.m!=='sec') return null;
    var n=Math.floor(+v.n);
    return {m:v.m,n:(n>=1&&n<=100)?n:1};
  }
  function lbLnOn(){return lbLnNorm(pres&&pres.lbln);}
  /* each page's numbered lines, down the page from its first: where a number
     stands so that it is on its line's own baseline */
  function lbLnLines(M,c){
    var out=[],P=M.P,U=M.U,fn=c.font*LB_LN_SZ,total=0;
    for(var u=0;u<U.length;u++){
      var x=U[u],p=P[x.i];
      if(p.tb||p.nl) continue;
      var pg=Math.max(0,x.pg),top=pg*c.pitch,
        y=p.ob?x.b-top-fn*0.6:(x.t+x.b)/2-top+0.35*((p.fs||c.font)-fn);
      (out[pg]||(out[pg]=[])).push(Math.round(y*10)/10);
      total++;
    }
    out.total=total;
    return out;
  }
  /* how many lines are numbered before section `key`: as its sections were
     last laid out */
  function lbLnBefore(key){
    var n=0;
    lbSecList().some(function(r){
      if(r.id===key) return true;
      var L=lbCache[r.id];
      if(!L||L.of!==pres||!L.lns) L=lbLayoutOf(r.id);
      n+=(L.lns&&L.lns.total)||0;
      return false;
    });
    return n;
  }
  /* the number of the line before each page's first */
  function lbLnStarts(lns,o,key){
    var at=o.m==='doc'?lbLnBefore(key):0,out=[];
    for(var p=0;p<lns.length;p++){
      out.push(o.m==='page'?0:at);
      at+=(lns[p]||[]).length;
    }
    return out;
  }
  function lbLnHtml(ys,from,n){
    var h='';
    for(var i=0;i<ys.length;i++){
      var k=from+i+1;
      if(k%n===0) h+='<i style="top:'+ys[i]+'px">'+k+'</i>';
    }
    return h;
  }
  /* drawn: the pages in view of the column being typed in, or the one page
     a page of its own shows */
  function lbLnPaint(d2){
    var c=d2&&d2._lb,wrap=d2&&d2.firstElementChild;
    if(!c||!wrap) return;
    var o=lbLnOn(),lns=d2._lbLns,old=wrap._lnp||{},now={};
    if(o&&lns){
      var a=c.at,b=c.at;
      if(c.live&&stage){
        var s=stage.getBoundingClientRect(),w=wrap.getBoundingClientRect(),
          step=c.pitch*(c.k||1);
        a=Math.floor((s.top-w.top)/step)-1;b=Math.floor((s.bottom-w.top)/step)+1;
      }
      var st=d2._lbLnAt||(d2._lbLnAt=lbLnStarts(lns,o,c.key)),
        gap=Math.min(LB_LN_GAP/25.4*96,c.bx*0.45);
      for(var p=Math.max(0,a);p<=b&&p<lns.length;p++){
        if(!lns[p]) continue;
        var el=old[p],h=lbLnHtml(lns[p],st[p],o.n);
        if(!el){
          el=document.createElement('div');el.className='lb-lnp';
          el.setAttribute('aria-hidden','true');
          wrap.appendChild(el);
        }
        if(el._h!==h){el.innerHTML=h;el._h=h;}
        var top=(p*c.pitch).toFixed(2)+'px',left=(-gap).toFixed(1)+'px';
        if(el.style.top!==top) el.style.top=top;
        if(el.style.left!==left) el.style.left=left;
        now[p]=el;
      }
    }
    Object.keys(old).forEach(function(p){if(!now[p]) old[p].remove();});
    wrap._lnp=now;
  }
  /* what a settle found, or a layout kept, is what is drawn */
  function lbLnTake(d2,lns){
    d2._lbLns=lns||null;d2._lbLnAt=null;
    lbLnPaint(d2);
  }
  /* ---- The doors: Layout › Line numbers, and the right-click menu ----------- */
  function lbLnSet(m,n){
    var was=lbLnOn(),o=m?{m:m,n:n||(was&&was.n)||1}:null;
    lbFileBefore();
    if(o) pres.lbln=o; else delete pres.lbln;
    lbEnsure();
    markDirty();
    lbRelayoutAll();
    lbRerender();
  }
  function lbLnSkipped(){
    var tx=lbEditor(),ps=tx?paraTouched(tx,true):[];
    return {any:ps.length>0,on:ps.length>0&&ps.every(function(p){
      return p.getAttribute('data-nl')==='1';})};
  }
  function lbLnSkip(){
    if(!lbEnsureEditor()) return;
    var on=!lbLnSkipped().on;
    paraCmd(function(p){if(on) p.nl=1; else delete p.nl;});
    lbSettleSoon(0);
  }
  function lbLnBoot(){
    var b=$('#lb-lnum'),m=$('#lb-lnum-menu');
    if(!b||!m) return;
    function item(label,title,role,fn){
      var it=document.createElement('button');it.type='button';
      it.className='dc-mi lb-tickmi';it.setAttribute('role',role);
      it.textContent=label;it.title=title;
      it.addEventListener('mousedown',function(e){e.preventDefault();});
      it.addEventListener('click',function(){
        overlayHide(m);b.setAttribute('aria-expanded','false');fn();});
      m.appendChild(it);
      return it;
    }
    var ms=LB_LN_MS.map(function(x){
      var it=item(x[1],x[2],'menuitemradio',function(){lbLnSet(x[0]);});
      it.dataset.lnm=x[0];return it;});
    menuHead(m,'numbers shown');
    var ns=LB_LN_NS.map(function(x){
      var it=item(x[1],'Every line is counted; '+(x[0]===1?'each has its number'
        :'one in '+x[0]+' has its number'),'menuitemradio',function(){
        var o=lbLnOn();lbLnSet(o?o.m:'doc',x[0]);});
      it.dataset.lnn=String(x[0]);return it;});
    menuHead(m,'the paragraph the caret is in');
    var sk=item('Leave out of the numbers','Its lines have no number and are not '
      +'counted','menuitemcheckbox',lbLnSkip);
    sk.id='lb-lnum-skip';
    b.addEventListener('mousedown',function(e){e.preventDefault();});
    b.addEventListener('click',function(e){
      e.stopPropagation();
      if(m.hidden){
        var o=lbLnOn(),s=lbLnSkipped();
        ms.forEach(function(it){
          it.setAttribute('aria-checked',String(it.dataset.lnm===(o?o.m:'')));});
        ns.forEach(function(it){
          it.setAttribute('aria-checked',String(!!o&&+it.dataset.lnn===o.n));});
        sk.setAttribute('aria-checked',String(s.on));sk.disabled=!s.any;
        overlayShow(b,m);floatMenu(b,m);b.setAttribute('aria-expanded','true');
      } else{overlayHide(m);b.setAttribute('aria-expanded','false');}
    });
    /* the pages scrolled to have theirs drawn */
    var raf=0;
    if(stage) stage.addEventListener('scroll',function(){
      if(raf||!isLogbook()||!lbLnOn()) return;
      raf=requestAnimationFrame(function(){raf=0;var d2=lbLive();if(d2) lbLnPaint(d2);});
    },{passive:true});
  }
  /* ---- .docx: Word's own, out and in ------------------------------------------ */
  var LB_LN_DX={doc:'continuous',page:'newPage',sec:'newSection'};
  function lbLnDx(){
    var o=lbLnOn();
    return o?'<w:lnNumType w:countBy="'+o.n+'" w:restart="'+LB_LN_DX[o.m]+'"/>':'';
  }
  function lbLnDxIn(sects){
    var out=null;
    sects.forEach(function(sp){
      var e=dxiKid(sp,'lnNumType');
      if(!e||out) return;
      var r=dxiA(e,'restart')||'newPage';
      out=lbLnNorm({m:r==='continuous'?'doc':r==='newSection'?'sec':'page',
        n:+dxiA(e,'countBy')||1});
    });
    return out;
  }
