/* 57q3-logbook-proof.js: Proofread, a logbook's check of its own words.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Proofread ----
     Review › Proofread opens a pane that reads the whole logbook (57q2
     has the rules) and lists what it found by kind: notes to yourself
     left in, a word twice in a row, a term written two ways, an
     abbreviation never spelled out, a figure the text never mentions, a
     heading with nothing under it, long sentences. A press on a row goes
     to the words (or to the figure). Where there is one right answer the row has a button
     that makes the change (a tracked change while Track changes is on),
     and Ignore puts a finding away with the file (`pres.lbok`).
     While the pane is open the words found are tinted in the text, a
     colour for each kind, with the browser's own highlight ranges:
     nothing is added to the words, so none of it is saved, printed or
     exported. The logbook is read again a moment after its words change.
     The section being typed in is read off its column, where a place in a
     paragraph's words is a place on the page (lbProofWords keeps the
     map); the other sections are read from their stored paragraphs, and a
     press on one of their rows goes into that section first.
     Which kinds are checked is a habit of the person, kept in this
     browser. Passive voice starts switched off: a methods section is
     written in it. */
  var LB_PROOF_OFF_KEY='jv-lbproof-off';
  var LB_PROOF_SHOW=6;            /* rows of a kind before "Show all" */
  var LB_PROOF_MOST=150;          /* ...and the most it ever draws */
  /* the kinds whose every change is safe to make at once */
  var LB_PROOF_ALL={rep:1,space:1,two:1};
  var lbProofGot=[],lbProofParas=[],lbProofNums=null;
  var lbProofT=null,lbProofOpenAll={};
  function lbProofPane(){return $('#proofpane');}
  function lbProofOn(){
    var p=lbProofPane();
    return !!p&&!p.hidden&&isLogbook()&&mode==='edit';
  }
  function lbProofOff(){
    var v=null,o={};
    try{v=JSON.parse(lsGet(LB_PROOF_OFF_KEY)||'null');}catch(e){}
    if(!Array.isArray(v)) v=['passive'];
    v.forEach(function(k){o[k]=1;});
    return o;
  }
  function lbProofOk(){
    var o={};
    (pres&&Array.isArray(pres.lbok)?pres.lbok:[]).forEach(function(k){o[k]=1;});
    return o;
  }
  /* what a file may say it ignores: short strings, a few hundred at most */
  function lbProofOkNorm(v){
    if(!Array.isArray(v)) return null;
    var seen={},out=[];
    v.forEach(function(k){
      if(typeof k!=='string'||!k||k.length>120||seen[k]||out.length>=400) return;
      seen[k]=1;out.push(k);
    });
    return out.length?out:null;
  }
  /* ---- the words, as the page has them ---------------------------------- */
  /* A paragraph's words as the rules read them, and where each run of
     them is: {t, runs: [{n, o, at, len}]}. A tracked deletion is not among
     the words, nor a note's mark; a table's cells are a tab apart and a
     line break is a line; what cannot be typed in (a citation, set maths)
     is one blank. A reference drawn as what it reads is one blank too, and
     its token is kept in `refs`: [{a, b, raw, w}]. */
  function lbProofWords(p){
    var t='',runs=[],refs=[],ZW=String.fromCharCode(8203);
    function text(n){
      var v=n.nodeValue,from=0,k;
      while(from<v.length){
        k=v.indexOf(ZW,from);
        if(k<0) k=v.length;
        if(k>from){
          runs.push({n:n,o:from,at:t.length,len:k-from});
          t+=v.slice(from,k);
        }
        from=k+1;
      }
    }
    function walk(e){
      for(var c=e.firstChild;c;c=c.nextSibling){
        if(c.nodeType===3){text(c);continue;}
        if(c.nodeType!==1) continue;
        var tg=c.tagName;
        if(tg==='DEL') continue;
        if(tg==='SUP'&&(c.hasAttribute('data-fn')||c.hasAttribute('data-en')))
          continue;
        if(tg==='BR'){if(c.nextSibling) t+='\n';continue;}
        if(c.getAttribute('contenteditable')==='false'||tg==='MJX-CONTAINER'){
          var rr=c.classList.contains('lb-ref')?c.querySelector('.lb-ref-raw'):null;
          if(rr) refs.push({a:t.length,b:t.length+1,raw:rr.textContent||'',
            w:c.getAttribute('data-show')||rr.textContent||''});
          runs.push({n:c,o:-1,at:t.length,len:1});
          t+=LB_PROOF_BLANK;
          continue;
        }
        if(c.hasAttribute('data-td')&&t&&!/[\t\n]$/.test(t)) t+='\t';
        else if(c.hasAttribute('data-tp')&&t&&!/[\t\n]$/.test(t)) t+='\n';
        walk(c);
      }
    }
    walk(p);
    return {t:t,runs:runs,refs:refs};
  }
  /* the names in a reference token: `\cref{a,b}` names a and b */
  function lbProofRefNames(raw){
    var m=new RegExp(REF_RE.source).exec(raw);
    return m?m[3].split(',').map(function(n){return n.trim();}):[];
  }
  /* A paragraph's references: [{a, b, w, names}]. Those drawn as what they
     read, then any still written as their token (a section not on screen
     is read from its stored words), and `{fig:id}`. */
  function lbProofRefs(W){
    var out=W.refs.map(function(r){
      return {a:r.a,b:r.b,w:r.w,names:lbProofRefNames(r.raw)};});
    var t=W.t,m,re=new RegExp(REF_RE.source,'g');
    if(t.indexOf('\\')>=0) while((m=re.exec(t)))
      out.push({a:m.index,b:m.index+m[0].length,w:m[0],
        names:m[3].split(',').map(function(n){return n.trim();})});
    re=/\{fig:([A-Za-z0-9_]+)\}/g;
    while((m=re.exec(t)))
      out.push({a:m.index,b:m.index+m[0].length,w:m[0],names:[m[1]]});
    return out;
  }
  /* does a section have a figure or table that floats on its pages, out of
     line with the words? */
  function lbProofFloats(r){
    for(var j=0;j<r.n;j++){
      var s=pres.slides[r.at+j];
      if(((s&&s.annots)||[]).some(function(a){
        return a&&!a.flow&&!a.hide&&a.wrap!=='inline'&&capTarget(a);}))
        return true;
    }
    return false;
  }
  /* what is wrong with a name that leads nowhere */
  function lbProofMissSay(h){
    if(h.miss==='unplaced') return h.file+' is not placed yet';
    if(h.miss==='nonum') return h.name+' has no numbered caption';
    return 'A reference to nothing: nothing is labelled '+h.name;
  }
  /* This logbook's numbered figures and tables, for the rules, and each
     paragraph's references looked up in the project's index (a name may be
     something in another file of the project). */
  function lbProofThings(paras){
    var I=null,things=[],byName={};
    try{I=refIndex();}catch(e){I=null;}
    ((I&&I.open&&I.open.list)||[]).forEach(function(t){
      if((t.kind!=='figure'&&t.kind!=='table')||!t.n) return;
      var k=things.length,loc=t.loc||{};
      things.push({kind:t.kind,n:t.n,
        w:(t.kind==='table'?'Table ':'Figure ')+t.n,
        words:lbProofClip(t.words,60),key:t.cap||t.names[0]||t.kind+t.n,
        go:{cap:t.cap||'',oid:loc.oid||''}});
      t.names.forEach(function(n){byName[n]=k;});
    });
    paras.forEach(function(p){
      p.refs=(p.refAt||[]).map(function(r){
        var to=[],miss=[];
        r.names.forEach(function(n){
          if(byName[n]!=null){to.push(byName[n]);return;}
          var h=I?refLook(I,n):null;
          if(h&&!h.t&&h.miss!=='unread') miss.push(lbProofMissSay(h));
        });
        return {a:r.a,b:r.b,w:r.w,to:to,miss:miss};
      });
    });
    return things;
  }
  /* the words from a to b of a paragraph read by lbProofWords, as a range
     in the column */
  function lbProofRange(W,a,b){
    var rs=W.runs,i,x,sa=null,sb=null;
    for(i=0;i<rs.length&&!sa;i++){x=rs[i];if(a<x.at+x.len) sa=x;}
    for(i=rs.length-1;i>=0&&!sb;i--){x=rs[i];if(b>x.at) sb=x;}
    if(!sa||!sb||!sa.n.isConnected||!sb.n.isConnected) return null;
    var r=document.createRange();
    try{
      if(sa.o<0) r.setStartBefore(sa.n);
      else r.setStart(sa.n,sa.o+Math.max(0,a-sa.at));
      if(sb.o<0) r.setEndAfter(sb.n);
      else r.setEnd(sb.n,sb.o+Math.min(sb.len,Math.max(0,b-sb.at)));
    }catch(e){return null;}
    return r;
  }
  /* every paragraph of the logbook, in order: {key, n, t, st, tb, skip, W}
     -- its section and its number there, and W where it is on the page */
  function lbProofRead(){
    var live=lbTx(),out=[],host=null;
    lbSecList().forEach(function(r){
      var flo=lbProofFloats(r);
      if(live&&live._lbKey===r.id&&!live.__lbDead){
        paraEls(live).forEach(function(e,i){
          var W=lbProofWords(e);
          out.push({key:r.id,n:i,t:W.t,W:W,st:e.getAttribute('data-st')||'',
            tb:e.hasAttribute('data-tbl'),obj:e.hasAttribute('data-obj'),
            fl:flo,refAt:lbProofRefs(W),
            /* a linked note's words are the note's; a picture's line has
               none */
            skip:e.hasAttribute('data-nt')||e.hasAttribute('data-obj')});
        });
        return;
      }
      var fl=lbFlowOf(r.id);
      host=host||document.createElement('div');
      parasFrom(fl,fl.text,fl.html||'').forEach(function(p,i){
        host.innerHTML=p.h||'';
        var W=lbProofWords(host);
        out.push({key:r.id,n:i,t:W.t,st:p.st||'',tb:!!p.tbl,obj:!!p.obj,
          fl:flo,refAt:lbProofRefs(W),skip:!!(p.nt||p.obj)});
      });
    });
    return out;
  }
  /* is what was read still what is on the page? A column drawn again has
     new nodes, and the tints went with the old ones */
  function lbProofFresh(){
    var tx=lbTx();
    return lbProofParas.some(function(p){
      return p.W&&p.W.runs.length&&tx&&tx.contains(p.W.runs[0].n);});
  }
  /* ---- reading, and the tints ------------------------------------------- */
  function lbProofNow(){
    clearTimeout(lbProofT);lbProofT=null;
    if(!lbProofOn()){lbProofClear();return;}
    lbProofParas=lbProofRead();
    var things=lbProofThings(lbProofParas);
    lbProofGot=lbProofRun(lbProofParas,{lang:lbLang(),off:lbProofOff(),
      ok:lbProofOk(),things:things});
    lbProofNums=lbProofNumbers(lbProofParas);
    lbProofPaint();
    lbProofDraw();
  }
  /* soon: at once when the column was drawn again, after a pause in the
     typing otherwise */
  function lbProofSoon(ms){
    if(!lbProofOn()) return;
    clearTimeout(lbProofT);
    lbProofT=setTimeout(lbProofNow,ms!=null?ms:lbProofFresh()?700:60);
  }
  function lbProofClear(){
    if(!window.CSS||!CSS.highlights) return;
    LB_PROOF_KINDS.forEach(function(k){CSS.highlights.delete('lb-proof-'+k[0]);});
  }
  function lbProofPaint(){
    lbProofClear();
    if(!window.CSS||!CSS.highlights||typeof window.Highlight!=='function') return;
    var by={};
    lbProofGot.forEach(function(f){
      var p=lbProofParas[f.i],r=p&&p.W?lbProofRange(p.W,f.a,f.b):null;
      if(r) (by[f.k]||(by[f.k]=[])).push(r);
    });
    Object.keys(by).forEach(function(k){
      var h=new window.Highlight();
      by[k].forEach(function(r){h.add(r);});
      CSS.highlights.set('lb-proof-'+k,h);
    });
  }
  /* ---- going to a finding, and changing it ------------------------------ */
  /* the same finding after the logbook was read again: by what it says and
     where it was */
  function lbProofAgain(f,was){
    var same=lbProofGot.filter(function(g){
      var p=lbProofParas[g.i];
      return g.key===f.key&&g.k===f.k&&p&&p.key===was.key;
    });
    var here=same.filter(function(g){return lbProofParas[g.i].n===was.n;});
    var list=here.length?here:same,best=null;
    list.forEach(function(g){
      if(!best||Math.abs(g.a-f.a)<Math.abs(best.a-f.a)) best=g;});
    return best;
  }
  /* to a figure or table, selected on its page */
  function lbProofGoObj(g){
    var hit=null;
    (pres.slides||[]).some(function(s,si){
      return ((s&&s.annots)||[]).some(function(a,i){
        if(a&&((g.cap&&a.cap===g.cap)||(g.oid&&a.oid===g.oid))){
          hit={si:si,i:i};return true;}
        return false;
      });
    });
    if(!hit) return false;
    flushTextEdits();
    cmpGoTo({si:hit.si,idxs:[hit.i]});
    return true;
  }
  /* To the words of a finding: their section, the caret in the text, them
     selected and in view. Returns {f, r, tx}, the finding as it is now, or
     null when the words have gone. A finding about a figure that is not
     in the words goes to the figure. */
  function lbProofGo(f){
    if(f.go) return lbProofGoObj(f.go)?{f:f}:null;
    var was=lbProofParas[f.i];
    if(!was||!lbEnterSection(was.key)) return null;
    var tx=lbEnsureEditor();
    if(!tx) return null;
    var p=lbProofParas[f.i];
    if(!p||!p.W||!lbProofFresh()){
      lbProofNow();
      f=lbProofAgain(f,was);
      p=f&&lbProofParas[f.i];
    }
    var r=f&&p&&p.W?lbProofRange(p.W,f.a,f.b):null;
    if(!r) return null;
    try{
      var s=window.getSelection();s.removeAllRanges();s.addRange(r);
    }catch(e){return null;}
    var rr=r.getBoundingClientRect(),sr=stage.getBoundingClientRect();
    if(rr.top<sr.top+30||rr.bottom>sr.bottom-30){
      if(typeof svIgnoreUntil==='number') svIgnoreUntil=performance.now()+250;
      stage.scrollTop+=rr.top-sr.top-sr.height/3;
    }
    lbFollowCaret();
    return {f:f,r:r,tx:tx};
  }
  /* the words of `r` become `fix`: a tracked change while changes are
     tracked, and one step of the text's undo either way */
  function lbProofPut(tx,r,fix){
    var s=window.getSelection();
    if(lbTrackOn()){
      if(fix){
        s.removeAllRanges();s.addRange(r);
        lbTrackInsert(tx,fix);
      } else{
        edOp(tx,function(){lbTrackDelRange(tx,r);lbTrackMerge(tx);});
        lbTracked(tx);
      }
      return;
    }
    edOp(tx,function(){
      r.deleteContents();
      if(!fix) return;
      var tn=document.createTextNode(fix);
      r.insertNode(tn);
      var r2=document.createRange();r2.setStartAfter(tn);r2.collapse(true);
      s.removeAllRanges();s.addRange(r2);
    });
  }
  function lbProofDone(tx){
    if(tx.__jvFlush) tx.__jvFlush();
    markDirty();
    lbSettleSoon(0);
    lbProofSoon(0);
  }
  function lbProofFix(f){
    var at=lbProofGo(f);
    if(!at||at.f.fix==null){
      toast('These words have changed since they were read',4000);
      lbProofSoon(0);
      return;
    }
    lbProofPut(at.tx,at.r,at.f.fix);
    lbProofDone(at.tx);
  }
  /* every finding of a kind that has an answer, in every section */
  function lbProofFixAll(kind){
    var n=0,last=null;
    lbSecList().forEach(function(sec){
      if(!lbProofGot.some(function(f){
        var p=lbProofParas[f.i];
        return f.k===kind&&f.fix!=null&&p&&p.key===sec.id;})) return;
      if(!lbEnterSection(sec.id)) return;
      var tx=lbEnsureEditor();
      if(!tx) return;
      lbProofNow();
      var todo=[];
      lbProofGot.forEach(function(f){
        var p=lbProofParas[f.i];
        if(f.k!==kind||f.fix==null||!p||!p.W) return;
        var r=lbProofRange(p.W,f.a,f.b);
        if(r) todo.push({r:r,fix:f.fix});
      });
      if(!todo.length) return;
      n+=todo.length;
      /* The last first, so each place is still where it was read. One step
         of the text's undo for the lot; tracked, each is a change of its
         own to accept or reject. */
      todo.reverse();
      if(lbTrackOn()) todo.forEach(function(x){lbProofPut(tx,x.r,x.fix);});
      else edOp(tx,function(){
        todo.forEach(function(x){
          x.r.deleteContents();
          if(x.fix) x.r.insertNode(document.createTextNode(x.fix));
        });
      });
      if(tx.__jvFlush) tx.__jvFlush();
      last=tx;
    });
    if(!n) return;
    markDirty();
    lbSettleSoon(0);
    lbProofSoon(0);
    toast(n+(n===1?' change':' changes')+' made'
      +(lbTrackOn()?', each a tracked change':''),4000);
    return last;
  }
  function lbProofIgnore(f){
    histTyped();
    var ok=Array.isArray(pres.lbok)?pres.lbok:(pres.lbok=[]);
    if(ok.indexOf(f.key)<0) ok.push(f.key);
    pres.lbok=lbProofOkNorm(ok)||[];
    markDirty();
    lbProofNow();
  }
  function lbProofUnignore(){
    histTyped();
    delete pres.lbok;
    markDirty();
    lbProofNow();
  }
  /* ---- the pane ---------------------------------------------------------- */
  function lbProofEl(tag,cls,text){
    var e=document.createElement(tag);
    if(cls) e.className=cls;
    if(text!=null) e.textContent=text;
    if(tag==='button'){
      e.type='button';
      /* the caret stays in the words */
      e.addEventListener('mousedown',function(ev){ev.preventDefault();});
    }
    return e;
  }
  function lbProofClip(s,n){
    s=String(s||'').replace(/\s+/g,' ').trim();
    return s.length>n?s.slice(0,n-1).replace(/\s+[^\s]*$/,'')+'…':s;
  }
  /* what the button that makes the change says */
  function lbProofFixWord(f){
    if(f.k==='rep') return 'Take one out';
    if(f.k==='space') return 'Put right';
    if(f.fix===''||(f.fix.length===1&&f.w&&f.b-f.a>f.w.length)) return 'Take out';
    return 'Change to “'+lbProofClip(f.fix,28)+'”';
  }
  function lbProofCard(f){
    var card=lbProofEl('div','proof-card');
    var go=lbProofEl('button','proof-go');
    go.title=f.go?'Go to it on its page':'Go to these words';
    go.appendChild(lbProofEl('span','proof-w',lbProofClip(f.w,90)));
    go.appendChild(lbProofEl('span','proof-say',f.say));
    go.addEventListener('click',function(){
      if(!lbProofGo(f)){
        toast('These words have changed since they were read',4000);
        lbProofSoon(0);
      }
    });
    card.appendChild(go);
    var acts=lbProofEl('div','cmt-acts');
    if(f.fix!=null){
      var fx=lbProofEl('button','dbtn cmt-act proof-fix',lbProofFixWord(f));
      fx.title='Makes the change in the text'
        +(lbTrackOn()?', as a tracked change':'');
      fx.addEventListener('click',function(){lbProofFix(f);});
      acts.appendChild(fx);
    }
    var ig=lbProofEl('button','dbtn cmt-act proof-ok','Ignore');
    ig.title='Do not list this again in this logbook';
    ig.addEventListener('click',function(){lbProofIgnore(f);});
    acts.appendChild(ig);
    card.appendChild(acts);
    return card;
  }
  /* Flesch's score in plain words */
  function lbProofEase(n){
    return n>=90?'very easy':n>=80?'easy':n>=70?'fairly easy'
      :n>=60?'plain English':n>=50?'fairly hard':n>=30?'hard':'very hard';
  }
  function lbProofNumRow(host,label,value,title){
    var d=lbProofEl('div','proof-num');
    d.appendChild(lbProofEl('span','',label));
    d.appendChild(lbProofEl('b','',value));
    if(title) d.title=title;
    host.appendChild(d);
    return d;
  }
  /* minutes as they are said: 1 min at least, hours past sixty */
  function lbProofMins(n,words){
    if(!words) return '0 min';
    n=Math.max(1,n);
    return n<60?n+' min':Math.floor(n/60)+' h '+(n%60)+' min';
  }
  function lbProofDraw(){
    var body=$('#proofpane-body');
    if(!body||!lbProofOn()) return;
    var top=body.scrollTop,N=lbProofNums||{},words=lbWordsNow();
    body.innerHTML='';
    var nums=lbProofEl('div','proof-nums');
    /* the count the ribbon shows, so the two never differ */
    lbProofNumRow(nums,'Words',words.toLocaleString());
    lbProofNumRow(nums,'Sentences',(N.sents||0).toLocaleString());
    lbProofNumRow(nums,'Words a sentence',N.per||0,
      'On average. The longest sentence has '+(N.longest||0)+' words');
    lbProofNumRow(nums,'To read',lbProofMins(Math.round(words/238),words),
      'At 238 words a minute');
    lbProofNumRow(nums,'To say aloud',
      lbProofMins(Math.round(words/130),words),
      'At 130 words a minute');
    if(N.ease!=null&&/^en/i.test(lbLang()))
      lbProofNumRow(nums,'Reading ease',N.ease+' of 100, '+lbProofEase(N.ease),
        'Flesch reading ease. 60 and over reads as plain English; a journal '
        +'paper is often between 20 and 40').classList.add('proof-wide');
    body.appendChild(nums);
    var by={},any=false;
    lbProofGot.forEach(function(f){(by[f.k]||(by[f.k]=[])).push(f);});
    LB_PROOF_KINDS.forEach(function(K){
      var list=by[K[0]];
      if(!list) return;
      any=true;
      var sec=lbProofEl('section','proof-kind');
      sec.dataset.kind=K[0];
      var h=lbProofEl('div','proof-kh');h.title=K[2];
      h.appendChild(lbProofEl('i','proof-sw proof-sw-'+K[0]));
      h.appendChild(lbProofEl('span','proof-kt',K[1]));
      h.appendChild(lbProofEl('span','proof-kn',String(list.length)));
      var can=list.filter(function(f){return f.fix!=null;}).length;
      if(LB_PROOF_ALL[K[0]]&&can>1){
        var all=lbProofEl('button','dbtn cmt-act proof-all','Change all '+can);
        all.title='Makes every one of these changes in the text'
          +(lbTrackOn()?', each as a tracked change':'');
        all.addEventListener('click',function(){lbProofFixAll(K[0]);});
        h.appendChild(all);
      }
      sec.appendChild(h);
      var open=!!lbProofOpenAll[K[0]];
      list.slice(0,open?LB_PROOF_MOST:LB_PROOF_SHOW).forEach(function(f){
        sec.appendChild(lbProofCard(f));});
      if(open&&list.length>LB_PROOF_MOST)
        sec.appendChild(lbProofEl('div','cmt-empty','and '
          +(list.length-LB_PROOF_MOST).toLocaleString()+' more, listed as '
          +'these are changed or ignored'));
      if(list.length>LB_PROOF_SHOW){
        var more=lbProofEl('button','cmt-link proof-more',
          open?'Show fewer':'Show all '+list.length);
        more.addEventListener('click',function(){
          lbProofOpenAll[K[0]]=!open;lbProofDraw();});
        sec.appendChild(more);
      }
      body.appendChild(sec);
    });
    if(!any) body.appendChild(lbProofEl('div','cmt-empty',
      'Nothing found. The logbook is read again as you type.'));
    var ok=(pres&&Array.isArray(pres.lbok))?pres.lbok.length:0;
    if(ok){
      var row=lbProofEl('div','proof-ignored');
      row.appendChild(lbProofEl('span','',ok+(ok===1?' finding is':' findings are')
        +' ignored in this logbook'));
      var back=lbProofEl('button','cmt-link','Stop ignoring');
      back.title='Lists every ignored finding again';
      back.addEventListener('click',lbProofUnignore);
      row.appendChild(back);
      body.appendChild(row);
    }
    body.scrollTop=top;
  }
  /* ---- the doors -------------------------------------------------------- */
  function lbProofShow(on){
    if(on){
      if(!isLogbook()) return;
      flushTextEdits();
      paneShow('proofpane');
      lbProofNow();
    } else{
      paneHide('proofpane');
      lbProofClear();
    }
  }
  /* another kind of file is on screen: the pane is a logbook's */
  function lbProofKind(on){
    var p=lbProofPane();
    if(!on&&p&&!p.hidden) paneHide('proofpane');
    if(!on) lbProofClear();
  }
  function lbProofBoot(){
    var b=$('#lb-proof'),pane=lbProofPane(),x=$('#proofpane-close');
    if(!b||!pane) return;
    b.addEventListener('mousedown',function(e){e.preventDefault();});
    b.addEventListener('click',function(){lbProofShow(pane.hidden);});
    if(x) x.addEventListener('click',function(){lbProofShow(false);});
    /* another pane opening closes this one without asking it */
    new MutationObserver(function(){
      if(pane.hidden) lbProofClear(); else lbProofSoon(0);
    }).observe(pane,{attributes:true,attributeFilter:['hidden']});
    pane.addEventListener('keydown',function(e){e.stopPropagation();});
    /* an undo or a redo changes the words with no typing: read again once
       it has been made */
    document.addEventListener('keydown',function(e){
      if(!(e.ctrlKey||e.metaKey)||!lbProofOn()) return;
      var k=String(e.key||'').toLowerCase();
      if(k==='z'||k==='y') lbProofSoon(250);
    },true);
    var kb=$('#proof-kinds'),km=$('#proof-kinds-menu');
    if(!kb||!km) return;
    var items=LB_PROOF_KINDS.map(function(K){
      var it=document.createElement('button');it.type='button';
      it.className='dc-mi lb-tickmi';it.setAttribute('role','menuitemcheckbox');
      it.textContent=K[1];it.title=K[2];it.dataset.kind=K[0];
      it.addEventListener('mousedown',function(e){e.preventDefault();});
      it.addEventListener('click',function(){
        var off=lbProofOff();
        if(off[K[0]]) delete off[K[0]]; else off[K[0]]=1;
        lsSet(LB_PROOF_OFF_KEY,JSON.stringify(Object.keys(off)),true);
        it.setAttribute('aria-checked',String(!off[K[0]]));
        lbProofNow();
      });
      km.appendChild(it);
      return it;
    });
    kb.addEventListener('mousedown',function(e){e.preventDefault();});
    kb.addEventListener('click',function(e){
      e.stopPropagation();
      if(!km.hidden){overlayHide(km);kb.setAttribute('aria-expanded','false');return;}
      var off=lbProofOff();
      items.forEach(function(it){
        it.setAttribute('aria-checked',String(!off[it.dataset.kind]));});
      overlayShow(kb,km);floatMenu(kb,km);
    });
  }
