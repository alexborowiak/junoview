/* 41c-values.js: named values, written once and read wherever they are
   used. Part of the deck editor's single IIFE (see 00-page.js); it does
   not parse on its own. */
  /* ---- Named values ----
     A number or a few words the file says in several places (a sample
     size, a date, a site's name) is written once, under a name, and each
     place holds the name between two pairs of braces. Wherever words are
     drawn or written out the name reads as the value (figSubst is the
     funnel, as for a citation), so changing the value changes every
     place. `pres.vals` is the list, [{n, v}], in the order made.
     In a logbook's column a value is an atom the caret steps over, its
     name kept underneath, so the words saved, searched and copied hold the
     name; a text box opens as its names and draws the values when it is
     left. A name no value has is left as it is written, and a name inside
     a formula is the formula's own.
     References > Values is the pane, in a logbook and in a presentation:
     a value to add (in a logbook the highlighted words become its first
     place), each value with what it says, how many places hold it, Put
     here, and Remove, which leaves the words behind. */
  var VAL_NAME='[A-Za-z][A-Za-z0-9_.-]{0,31}';
  var VAL_OPEN=String.fromCharCode(123,123),VAL_SHUT=String.fromCharCode(125,125);
  var VAL_RE=new RegExp('[{][{]('+VAL_NAME+')[}][}]','g');
  var VAL_MAX=200;     /* characters a value says */
  var VAL_MOST=300;    /* values in a file */
  /* the list as a file may hold it: each name a name and there once, each
     value one line; null when there is none */
  function valNorm(v){
    if(!Array.isArray(v)) return null;
    var out=[],seen={},nm=new RegExp('^'+VAL_NAME+'$');
    v.forEach(function(x){
      if(!x||typeof x.n!=='string'||!nm.test(x.n)||seen['$'+x.n]) return;
      if(out.length>=VAL_MOST) return;
      var say=valSay(x.v);
      if(!say) return;
      seen['$'+x.n]=1;
      out.push({n:x.n,v:say});
    });
    return out.length?out:null;
  }
  /* what a value says, as it is kept: one line, no longer than VAL_MAX */
  function valSay(v){
    return String(v==null?'':v).replace(/\s+/g,' ').trim().slice(0,VAL_MAX);
  }
  /* what was typed for a name, as a name: a space is an underscore, and
     letters, digits, _ . and - are kept, a letter first */
  function valName(s){
    s=String(s||'').trim().replace(/\s+/g,'_').replace(/[^A-Za-z0-9_.-]/g,'');
    return s.replace(/^[^A-Za-z]+/,'').slice(0,32);
  }
  function valTok(name){return VAL_OPEN+name+VAL_SHUT;}
  function valList(){
    return (pres&&Array.isArray(pres.vals))?pres.vals:[];
  }
  function valGet(name){
    var L=valList();
    for(var i=0;i<L.length;i++) if(L[i].n===name) return L[i];
    return null;
  }
  /* The substitution, on figSubst's funnel: every name in `t` that a
     value has, as what the value says. `html`: `t` is markup, so the
     words go in escaped. */
  function valSubst(t,html){
    t=String(t==null?'':t);
    if(t.indexOf(VAL_OPEN)<0) return t;
    var L=valList();
    if(!L.length) return t;
    var says={};
    L.forEach(function(x){says['$'+x.n]=x.v;});
    var rs=(t.indexOf('$')>=0||t.indexOf('\\')>=0)?refMathsRanges(t):[];
    return t.replace(new RegExp(VAL_RE.source,'g'),function(all,n,off){
      var v=says['$'+n];
      if(v==null) return all;
      if(rs.some(function(r){return off>=r[0]&&off<r[1];})) return all;
      return html?v.replace(/&/g,'&amp;').replace(/</g,'&lt;')
        .replace(/>/g,'&gt;').replace(/"/g,'&quot;'):v;
    });
  }
  /* do these words hold a name a value could answer? (tokHas) */
  function valHas(s){
    return s.indexOf(VAL_OPEN)>=0&&valList().length>0;
  }

  /* ---- Every piece of words in the file ----
     {get(), rep(start, length, words)}: a logbook's running text a
     section at a time, a title page's lines, each page of each text box
     and each cell of each table. A linked note's words are the note's. */
  function valFields(){
    var out=[],lb=isLogbook();
    if(lb&&pres.flow){
      lbSecList().forEach(function(r){
        out.push({get:function(){return textPage(lbFlowOf(r.id),0).t;},
          rep:function(st,ln,v){paraReplaceRange(lbFlowOf(r.id),0,st,ln,v);}});
      });
    }
    function line(o,k){
      out.push({get:function(){return String(o[k]||'');},
        rep:function(st,ln,v){
          var t=String(o[k]||'');o[k]=t.slice(0,st)+v+t.slice(st+ln);}});
    }
    (pres.slides||[]).forEach(function(s){
      if(s.layout==='title'){line(s,'title');line(s,'sub');}
      (s.annots||[]).forEach(function(a){
        if(!a) return;
        if(a.k==='table'){
          tableNormalise(a);
          a.rows.forEach(function(row){
            row.forEach(function(_,c){line(row,c);});});
          return;
        }
        if(a.k!=='text'||(a.flow&&lb)||(a.note&&a.note.id)) return;
        textPages(a).forEach(function(_,n){
          out.push({get:function(){return textPage(a,n).t;},
            rep:function(st,ln,v){paraReplaceRange(a,n,st,ln,v);}});
        });
      });
    });
    return out;
  }
  /* where the names are in a piece of words: [[place, name]]. One inside
     a formula is the formula's own, and no place. */
  function valFind(t){
    var out=[],m,re,rs;
    if(t.indexOf(VAL_OPEN)<0) return out;
    re=new RegExp(VAL_RE.source,'g');
    rs=(t.indexOf('$')>=0||t.indexOf('\\')>=0)?refMathsRanges(t):[];
    function inMaths(at){
      return rs.some(function(r){return at>=r[0]&&at<r[1];});
    }
    while((m=re.exec(t))) if(!inMaths(m.index)) out.push([m.index,m[1]]);
    return out;
  }
  /* where `words` are written in a piece of text as words of their own:
     not part of a longer word or number (the 42 of 142 or of 42.5), nor
     inside a formula or a name */
  var VAL_WORDCH=new RegExp('[A-Za-z0-9'+String.fromCharCode(192)+'-'
    +String.fromCharCode(591)+']');
  function valWordsIn(t,words){
    var out=[],at=t.indexOf(words),rs,toks=[],m,re,end,
      d0=/^[0-9]/.test(words),d1=/[0-9]$/.test(words);
    if(at<0||!words) return out;
    rs=(t.indexOf('$')>=0||t.indexOf('\\')>=0)?refMathsRanges(t):[];
    re=new RegExp(VAL_RE.source,'g');
    while((m=re.exec(t))) toks.push([m.index,m.index+m[0].length]);
    function inside(list,i){
      return list.some(function(r){return i>=r[0]&&i<r[1];});
    }
    function runsOn(i,step,digit){
      var c=t.charAt(i);
      if(!c) return false;
      if(VAL_WORDCH.test(c)) return true;
      /* a decimal point or a thousands comma carries a number on */
      return digit&&/[.,]/.test(c)&&/[0-9]/.test(t.charAt(i+step));
    }
    while(at>=0){
      end=at+words.length;
      if(!runsOn(at-1,-1,d0)&&!runsOn(end,1,d1)&&!inside(rs,at)
         &&!inside(toks,at)) out.push(at);
      at=t.indexOf(words,end);
    }
    return out;
  }
  /* how many places the words a value says are written as words */
  function valElsewhere(words){
    var k=0;
    valFields().forEach(function(f){k+=valWordsIn(f.get(),words).length;});
    return k;
  }
  /* how many places hold each name: {'$name': n} */
  function valUses(){
    var n={};
    valFields().forEach(function(f){
      valFind(f.get()).forEach(function(h){
        n['$'+h[1]]=(n['$'+h[1]]||0)+1;});
    });
    return n;
  }
  /* one name's places become `words`, last first so each is still where
     it was found; how many there were */
  function valSwap(name,words){
    var len=valTok(name).length,k=0;
    valFields().forEach(function(f){
      valFind(f.get()).filter(function(h){return h[1]===name;}).reverse()
        .forEach(function(h){f.rep(h[0],len,words);k++;});
    });
    return k;
  }

  /* in `slides`, copied from a file whose values are `L`, every name one
     of them has becomes what it says */
  function valFlat(slides,L){
    if(!Array.isArray(L)||!L.length
       ||JSON.stringify(slides).indexOf(VAL_OPEN)<0) return;
    withDeck({slides:slides,vals:L},function(){
      L.forEach(function(x){valSwap(x.n,x.v);});});
  }

  /* ---- A value in a logbook's column: an atom ---- */
  function lbValAtom(raw){
    var s=document.createElement('span');
    s.className='lb-val mathjax_ignore';
    s.setAttribute('contenteditable','false');
    var r=document.createElement('span');r.className='lb-val-raw';
    r.textContent=raw;
    s.appendChild(r);
    lbValLabel(s);
    return s;
  }
  function lbValLabel(s){
    var raw=(s.querySelector('.lb-val-raw')||s).textContent||'';
    var m=new RegExp('^'+VAL_RE.source+'$').exec(raw),v=m?valGet(m[1]):null;
    var show=v?v.v:raw;
    var tip=v?('The value “'+v.n+'”. Change it in References, Values')
      :'No value has this name';
    if(s.getAttribute('data-show')!==show) s.setAttribute('data-show',show);
    if(s.title!==tip) s.title=tip;
    s.classList.toggle('is-miss',!v);
  }
  /* each name a value answers, drawn as what the value says; and what
     the atoms already there say, again */
  function lbValDecorate(tx){
    if(!tx) return;
    var L=valList();
    if(L.length&&String(tx.textContent||'').indexOf(VAL_OPEN)>=0){
      var known={};
      L.forEach(function(x){known['$'+x.n]=1;});
      var re=new RegExp(VAL_RE.source,'g'),
        walk=document.createTreeWalker(tx,NodeFilter.SHOW_TEXT),hits=[],n;
      while((n=walk.nextNode())){
        var pe=n.parentNode;
        if(pe&&pe.closest&&pe.closest('.lb-val,.lb-cite,.lb-ref,mjx-container'))
          continue;
        re.lastIndex=0;
        if(re.test(n.nodeValue)) hits.push(n);
      }
      hits.forEach(function(tn){
        var v=tn.nodeValue,frag=document.createDocumentFragment(),at=0,m,
          before=refBeforeIn(tn),whole=before+v+refAfterIn(tn),any=false;
        re.lastIndex=0;
        while((m=re.exec(v))){
          if(!known['$'+m[1]]) continue;
          /* a name inside a formula is the formula's */
          if(texInside(whole,before.length+m.index)) continue;
          if(m.index>at)
            frag.appendChild(document.createTextNode(v.slice(at,m.index)));
          frag.appendChild(lbValAtom(m[0]));
          at=m.index+m[0].length;any=true;
        }
        if(!any) return;
        if(at<v.length) frag.appendChild(document.createTextNode(v.slice(at)));
        tn.parentNode.replaceChild(frag,tn);
      });
    }
    valRelabel(tx);
  }
  /* A name typed whole: its second closing brace has just been typed in a
     logbook's text (refTyped). A name a value has becomes its atom at
     once, one step of the column's undo; any other is left as typed. */
  function valClosedLb(el,node,off){
    if(!el||!node||node.nodeType!==3||!valList().length) return false;
    var v=node.nodeValue.slice(0,off);
    var m=new RegExp('(?:'+VAL_RE.source+')$').exec(v);
    if(!m||!valGet(m[1])) return false;
    /* not in a formula: an odd number of dollars before it */
    var pre=(refBeforeIn(node)+v.slice(0,m.index)).replace(/\\\$/g,'');
    if(((pre.match(/\$/g)||[]).length)%2===1) return false;
    var sel=window.getSelection(),len=m[0].length;
    edOp(el,function(){
      var s2=window.getSelection(),rr=s2.getRangeAt(0),atom=lbValAtom(m[0]);
      rr.insertNode(atom);
      var r2=document.createRange();r2.setStartAfter(atom);r2.collapse(true);
      s2.removeAllRanges();s2.addRange(r2);
      lbTrackNew(el,atom);
    },function(){
      var r=document.createRange();r.setStart(node,off-len);r.setEnd(node,off);
      sel.removeAllRanges();sel.addRange(r);
      document.execCommand('delete',false,null);
    });
    if(el.__jvSoon) el.__jvSoon();
    return true;
  }
  /* drawing, not typing: no step of the column's undo */
  function valRelabel(tx){
    tx=tx||(isLogbook()?lbTx():null);
    if(!tx) return;
    var atoms=tx.querySelectorAll('.lb-val');
    if(!atoms.length) return;
    refQuiet(tx,function(){[].forEach.call(atoms,lbValLabel);});
  }

  /* ---- The pane ---- */
  function valPane(){return $('#valpane');}
  function valOn(){var p=valPane();return !!p&&!p.hidden;}
  /* where the caret or the highlighted words were in the running text
     when the pane was last pressed: a field in the pane takes the focus */
  var valAt=null;
  /* the form's two fields, and what it filled the second with itself */
  var valForm=null;
  function valNote(){
    if(!isLogbook()){
      /* a text box on a slide: its highlighted words are offered as what
         the value says. They are left as they are, because the box is
         closed and drawn again the moment the pane takes the focus. */
      var box=activeTextEditable(),bs=window.getSelection();
      if(box&&bs&&bs.rangeCount&&box.contains(bs.anchorNode))
        valAt={pres:pres,c:null,words:bs.isCollapsed?'':valSay(String(bs))};
      return;
    }
    var c=lbCaretGet(),tx=lbTx(),s=window.getSelection();
    if(!c||!tx||!s||!s.rangeCount) return;
    var words='';
    if(!s.isCollapsed&&c.a===c.b){
      var r=s.getRangeAt(0),held=r.cloneContents();
      /* highlighted words that are only words: no value, citation or
         reference among them, and no formula */
      if(!held.querySelector('[contenteditable="false"],mjx-container'))
        words=valSay(String(s));
    }
    valAt={pres:pres,key:tx._lbKey,c:c,words:words};
  }
  /* the caret back where it was noted, in its section; the column */
  function valBack(over){
    var k=valAt;
    if(!isLogbook()) return null;
    if(!k||k.pres!==pres||!k.c){
      var t0=lbEnsureEditor();
      return t0||null;
    }
    if(k.key!==lbLiveKey()) lbEnterSection(k.key);
    var tx=lbTx();
    if(!tx) return null;
    var c=k.c;
    lbCaretPut(over?c:{a:c.b,ao:c.bo,b:c.b,bo:c.bo});
    return tx;
  }
  /* PUT HERE: the value where the caret is; `over`, in place of the
     highlighted words that were noted */
  function valPut(name,over){
    var tok=valTok(name),ae=activeTextEditable();
    /* a text box being typed in holds the name, and draws the value when
       it is left */
    if(ae&&!ae.classList.contains('lb-tx')){
      document.execCommand('insertText',false,tok);
      return true;
    }
    if(!isLogbook()){
      /* a text box that is selected takes it at the end of its words, as it
         takes a cross-reference */
      var a=(pres.slides[cur]&&pres.slides[cur].annots||[])[selAnnot],
        l=stage.querySelector('.annot-layer');
      if(l&&a&&a.k==='text'&&!isMaths(a)&&!lockedAll(a)){
        focusText(l,selAnnot);
        if(activeTextEditable()){
          window.getSelection().collapseToEnd();
          document.execCommand('insertText',false,tok);
          return true;
        }
      }
      toast('Click where the value goes in a text box first, then Put here');
      return false;
    }
    if(ae&&!over) valNote();
    var tx=valBack(over);
    if(!tx) return false;
    var s=window.getSelection();
    if(!s||!s.rangeCount) return false;
    edOp(tx,function(){
      var rr=s.getRangeAt(0);
      if(over){
        if(lbTrackOn()){
          rr=rr.cloneRange();lbTrackDelRange(tx,rr);rr.collapse(false);}
        else rr.deleteContents();
      } else rr.collapse(false);
      var atom=lbValAtom(tok);
      rr.insertNode(atom);
      var r2=document.createRange();r2.setStartAfter(atom);r2.collapse(true);
      s.removeAllRanges();s.addRange(r2);
      lbTrackNew(tx,atom);
    });
    if(tx.__jvFlush) tx.__jvFlush();
    markDirty();
    valNote();
    if(valAt) valAt.words='';
    lbSettleSoon(0);
    return true;
  }
  /* every page and every place drawn again with what the values say now */
  function valRedraw(){
    refIdxMemo=null;refOpenMemo=null;
    if(isLogbook()) lbRerender(); else refresh();
    valRelabel();
    valDraw();
  }
  /* ADD: a value under a name; with `over`, the highlighted words become
     its first place */
  function valAdd(name,say,over){
    var n=valName(name);
    say=valSay(say);
    if(!n){toast('A value needs a name: letters and numbers, a letter '
      +'first, as n_ships');return false;}
    if(valGet(n)){toast('“'+n+'” is a value already');return false;}
    if(!say){toast('Type a number or a few words for the value');
      return false;}
    if(valList().length>=VAL_MOST){
      toast('A file holds '+VAL_MOST+' values at most');return false;}
    flushTextEdits();
    if(!Array.isArray(pres.vals)) pres.vals=[];
    pres.vals.push({n:n,v:say});
    if(!(over&&valPut(n,true))) markDirty();
    /* a name written before it had a value reads as the value from now */
    if(isLogbook()){
      var tx=lbTx();
      if(tx) refQuiet(tx,function(){lbValDecorate(tx);});
      lbSettleSoon(0);
    } else if(valUses()['$'+n]) refresh();
    valDraw();
    /* the same words written elsewhere can be this value too */
    flushTextEdits();
    var more=say.length>1?valElsewhere(say):0;
    if(more) toastUndo('“'+(say.length>40?say.slice(0,40)+'…':say)
      +'” is written in '+more+(more===1?' other place':' other places'),
      'Use the value there',
      function(){valUseAll(n);},12000);
    return true;
  }
  /* every place the words a value says are written becomes the value */
  function valUseAll(name){
    var v=valGet(name);
    if(!v) return;
    var lb=isLogbook(),c=lb?lbCaretGet():null,tx=lb?lbTx():null,
      tok=valTok(name),k=0;
    flushTextEdits();
    if(tx&&document.activeElement===tx) tx.blur();
    valFields().forEach(function(f){
      valWordsIn(f.get(),v.v).reverse().forEach(function(at){
        f.rep(at,v.v.length,tok);k++;});
    });
    if(!k) return;
    markDirty();
    refresh();
    if(c) lbCaretPut(c);
    valDraw();
    toast('“'+name+'” is now used in '+k+(k===1?' more place':' more places')
      +'. Ctrl+Z undoes it');
  }
  /* what a value says, changed: every place follows. One step of Ctrl+Z,
     among the column's own when a logbook's words are being written. */
  function valSet(name,say){
    var v=valGet(name);
    say=valSay(say);
    if(!v||!say||say===v.v){valDraw();return;}
    flushTextEdits();
    if(typeof histTyped==='function') histTyped();
    var of=pres,was=v.v,tx=isLogbook()?lbTx():null;
    function put(x){
      var now=valGet(name);
      if(now) now.v=x;
    }
    put(say);
    markDirty();valRedraw();
    if(tx&&tx.__jvJ) edSwitch(lbTx()||tx,function(back){
      if(pres!==of) return;
      put(back?was:say);
      markDirty(true);valRedraw();
    });
  }
  /* REMOVE: the value leaves the list and its places keep its words */
  function valRemove(name){
    var v=valGet(name);
    if(!v) return;
    /* the words change in the file, under the column being typed in: it
       is left first, so that it is drawn again from them and not kept */
    var lb=isLogbook(),c=lb?lbCaretGet():null,tx=lb?lbTx():null;
    flushTextEdits();
    if(tx&&document.activeElement===tx) tx.blur();
    var k=valSwap(name,v.v);
    pres.vals=valList().filter(function(x){return x.n!==name;});
    if(!pres.vals.length) delete pres.vals;
    markDirty();
    refresh();
    if(c) lbCaretPut(c);
    valDraw();
    toast('“'+name+'” removed'+(!k?'':k===1?'. Its place is now plain text'
      :'. Its '+k+' places are now plain text'));
  }
  function valEl(tag,cls,text){
    var e=document.createElement(tag);
    if(cls) e.className=cls;
    if(text!=null) e.textContent=text;
    return e;
  }
  /* a button of the pane: pressing it leaves the caret in the words */
  function valBtn(cls,icon,words,tip,fn){
    var b=valEl('button',cls);
    b.type='button';
    b.innerHTML=bic(icon)+' ';
    b.appendChild(document.createTextNode(words));
    b.title=tip;
    b.addEventListener('mousedown',function(e){e.preventDefault();});
    b.addEventListener('click',function(e){e.stopPropagation();fn();});
    return b;
  }
  function valDraw(){
    var body=$('#valpane-body');
    if(!body||!valOn()) return;
    var L=valList(),uses=valUses(),top=body.scrollTop,
      held=(valAt&&valAt.pres===pres&&valAt.words)||'';
    /* what is being typed in the form stays through a redraw; what the
       form itself filled in follows the highlighted words */
    var F=valForm,typed=(F&&F.v.value!==F.auto)?F.v.value:'';
    body.innerHTML='';
    var form=valEl('form','val-new');
    form.setAttribute('autocomplete','off');
    var fn=valEl('input','val-in val-new-n');
    fn.type='text';fn.placeholder='Name, as n_ships';
    fn.setAttribute('aria-label','The new value’s name');
    fn.maxLength=32;fn.spellcheck=false;fn.value=F?F.n.value:'';
    var fv=valEl('input','val-in val-new-v');
    fv.type='text';fv.placeholder='What the value says, as 42';
    fv.setAttribute('aria-label','What the new value says');
    fv.maxLength=VAL_MAX;fv.value=typed||held;
    valForm={n:fn,v:fv,auto:typed?null:held};
    var over=!!held&&fv.value===held&&!!(valAt&&valAt.c);
    var add=valEl('button','dbtn val-add');
    add.type='submit';
    add.innerHTML=bic('plus')+' ';
    add.appendChild(document.createTextNode('Add value'));
    add.title='Save this value';
    form.appendChild(fn);form.appendChild(fv);form.appendChild(add);
    if(over) form.appendChild(valEl('div','cmt-empty val-note',
      'The highlighted words become the first place of the value.'));
    form.addEventListener('submit',function(e){
      e.preventDefault();
      var use=!!held&&valSay(fv.value)===held&&!!(valAt&&valAt.c);
      if(!valAdd(fn.value,fv.value,use)) return;
      valForm=null;valDraw();
      /* the form was drawn again under the caret: ready for the next */
      if(!activeTextEditable()&&valForm) valForm.n.focus();
    });
    body.appendChild(form);
    if(!L.length){
      body.appendChild(valEl('div','cmt-empty','Write a value once, use it anywhere, change it in one place.'));
    }
    L.forEach(function(x){
      var card=valEl('div','proof-card val-card');
      card.dataset.val=x.n;
      var n=uses['$'+x.n]||0,head=valEl('div','val-head');
      head.appendChild(valEl('span','val-name',x.n));
      head.appendChild(valEl('span','val-uses',
        n?(n+(n===1?' place':' places')):'not used yet'));
      card.appendChild(head);
      var inp=valEl('input','val-in val-say');
      inp.type='text';inp.value=x.v;inp.maxLength=VAL_MAX;
      inp.setAttribute('aria-label','What '+x.n+' says');
      inp.title='A change here shows everywhere the value is used';
      inp.addEventListener('change',function(){valSet(x.n,inp.value);});
      inp.addEventListener('keydown',function(e){
        if(e.key==='Enter'){e.preventDefault();inp.blur();}
        else if(e.key==='Escape'){e.preventDefault();e.stopPropagation();
          inp.value=x.v;inp.blur();}
      });
      card.appendChild(inp);
      var acts=valEl('div','val-acts');
      acts.appendChild(valBtn('dbtn cmt-act val-put','plus','Put here',
        'Put the value where you are typing',
        function(){valPut(x.n,false);valDraw();}));
      acts.appendChild(valBtn('dbtn cmt-act val-rm','trash','Remove',
        !n?'':n===1?'The value becomes plain text'
        :'The value becomes plain text in '+n+' places',
        function(){valRemove(x.n);}));
      card.appendChild(acts);
      body.appendChild(card);
    });
    body.scrollTop=top;
  }
  /* the pane brought up to date a moment after the words change, unless a
     field of the pane is being typed in: a redraw would take it away */
  var valDrawT=0;
  function valDrawSoon(ms){
    clearTimeout(valDrawT);
    if(!valOn()) return;
    valDrawT=setTimeout(function(){
      var p=valPane(),ae=document.activeElement;
      if(p&&ae&&p.contains(ae)&&/^(INPUT|TEXTAREA)$/.test(ae.tagName)) return;
      valDraw();
    },ms==null?400:ms);
  }
  /* Another file is on screen (kindApply, every time one is shown): the
     pane, its form and the noted place are the new file's. A starboard
     and a notes page have no Values. */
  var valFor=null;
  function valKind(){
    if(valFor===pres) return;
    valFor=pres;
    valAt=null;valForm=null;
    if(!valOn()) return;
    var k=presKind(pres);
    if(k&&k!=='logbook') paneHide('valpane'); else valDrawSoon(0);
  }
  function valShow(on){
    if(on){
      if(!pres) return;
      valNote();
      flushTextEdits();
      paneShow('valpane');
      valDraw();
    } else paneHide('valpane');
  }
  function valBoot(){
    var b=$('#lb-vals'),pane=valPane(),x=$('#valpane-close');
    if(!b||!pane) return;
    b.addEventListener('mousedown',function(e){e.preventDefault();});
    b.addEventListener('click',function(){valShow(pane.hidden);});
    if(x) x.addEventListener('click',function(){valShow(false);});
    pane.addEventListener('keydown',keysHeld);
    /* a presentation's boxes say nothing as they change: the places are
       counted again as the pointer comes to the pane */
    pane.addEventListener('pointerenter',function(){
      if(!isLogbook()) valDrawSoon(0);});
    /* the place in the text, before a press in the pane takes the focus */
    document.addEventListener('mousedown',function(e){
      if(e.target.closest&&e.target.closest('#valpane')) valNote();
    },true);
    /* ...and as words are highlighted, which the form offers to name */
    document.addEventListener('selectionchange',function(){
      if(!valOn()||!isLogbook()||!lbEditor()) return;
      var had=valAt?valAt.words:'';
      valNote();
      if((valAt?valAt.words:'')!==had) valDrawSoon(200);
    });
  }
