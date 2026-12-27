/* 57m2-logbook-endnotes.js: a logbook's endnotes.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Endnotes ----
     Word's endnotes: a mark in the running text, numbered i, ii, iii
     through the whole logbook, and its note in a list at the end of the
     logbook under "Notes". A note is an ordinary paragraph of the last
     section's text (data-st="en") that starts with an atom naming its mark
     (the same <sup data-en="id"> the mark is), so a note is typed,
     printed, found, counted and sent to Word like any other words, and
     nothing about it is kept anywhere else. The numbers are drawn, never
     stored (data-enn, set as the column is dressed), so they cannot go
     stale: move a mark and every number follows.
     Insert endnote (References › Footnotes) puts a mark at the caret and
     its note in its place in the list, under a "Notes" heading made the
     first time, with the caret in it, as Word goes to the note. A
     double-click on a mark goes to its note; on a note's number, back to
     its mark. A note whose mark has been deleted reads "–" until the next
     Insert endnote clears it away, so Ctrl+Z can still bring both back. */
  var LB_EN_ZW=String.fromCharCode(8203),LB_EN_NB=String.fromCharCode(160);
  var LB_EN_DASH=String.fromCharCode(8211);
  function lbEnRoman(n){
    var v=[[1000,'m'],[900,'cm'],[500,'d'],[400,'cd'],[100,'c'],[90,'xc'],
      [50,'l'],[40,'xl'],[10,'x'],[9,'ix'],[5,'v'],[4,'iv'],[1,'i']],s='';
    n=n|0;
    v.forEach(function(p){while(n>=p[0]){s+=p[1];n-=p[0];}});
    return s;
  }
  function lbEnIsNote(st){return st==='en';}
  /* the marks in the words -- not a note's own -- through every section,
     in order: {id: n} */
  function lbEnNumbers(){
    var map={},n=0,tx=lbTx();
    lbSecList().forEach(function(r){
      if(tx&&tx._lbKey===r.id){
        $$('sup[data-en]',tx).forEach(function(s){
          var id=s.getAttribute('data-en');
          if(id&&!s.closest('p[data-st="en"]')&&!(id in map)) map[id]=++n;
        });
        return;
      }
      lbEnIdsOf(r.id).forEach(function(id){if(!(id in map)) map[id]=++n;});
    });
    return map;
  }
  /* a section not on screen: its marks' ids, read once per change of its
     words (the column is dressed as it is typed in) */
  var lbEnMemo={};
  function lbEnIdsOf(key){
    var fl=lbFlowOf(key),h=String(fl.html||'');
    var m0=lbEnMemo[key];
    if(m0&&m0.h===h&&m0.of===pres) return m0.ids;
    var ids=[];
    if(h.indexOf('data-en=')>=0)
      parasFrom(fl,fl.text,h).forEach(function(p){
        if(lbEnIsNote(p.st)) return;
        var re=/<sup[^>]*\bdata-en="([^"]+)"/g,m;
        while((m=re.exec(String(p.h||'')))) ids.push(m[1]);
      });
    lbEnMemo[key]={h:h,of:pres,ids:ids};
    return ids;
  }
  /* the marks and notes of a column, numbered and made atoms */
  function lbEnDecorate(tx){
    if(!tx||!tx.querySelector('sup[data-en]')) return;
    var map=lbEnNumbers();
    $$('sup[data-en]',tx).forEach(function(s){
      if(s.getAttribute('contenteditable')!=='false')
        s.setAttribute('contenteditable','false');
      if(!s.firstChild) s.textContent=LB_EN_ZW;
      var id=s.getAttribute('data-en'),n=map[id]||0;
      var own=!!s.closest('p[data-st="en"]');
      var lab=n?lbEnRoman(n):(own?LB_EN_DASH:'?');
      if(s.getAttribute('data-enn')!==lab) s.setAttribute('data-enn',lab);
      if(!s.classList.contains('lb-enref')) s.classList.add('lb-enref');
      s.classList.toggle('lb-enown',own);
      var t=own?(n?'Endnote '+lab+'. Double-click to go back to its mark'
        :lbVerHtml().indexOf('data-en="'+id+'"')>=0
          ?'Its mark is in another version of a page'
        :'Its mark was deleted: the next Insert endnote clears this note away')
        :'Endnote '+lab+'. Double-click to go to its note';
      if(s.title!==t) s.title=t;
    });
  }
  /* the section whose words end the logbook: the notes are there */
  function lbEnLastKey(){
    var s=lbSecList();
    return s.length?s[s.length-1].id:'';
  }
  /* Insert endnote */
  function lbEnInsert(){
    var tx=lbEnsureEditor();
    if(!tx) return;
    var s=window.getSelection();
    if(!s||!s.rangeCount||!tx.contains(s.getRangeAt(0).startContainer)) return;
    var r0=s.getRangeAt(0),pc=paraAt(tx,r0.startContainer,r0.startOffset);
    if(pc&&lbEnIsNote(pc.getAttribute('data-st')||'')){
      toast('An endnote’s mark goes in the running text, not in another note',5000);
      return;
    }
    if(tx.__jvFlush) tx.__jvFlush();
    var id='e'+Date.now().toString(36)+Math.floor(Math.random()*1296).toString(36);
    edOp(tx,function(){
      var r=s.getRangeAt(0);
      r.collapse(false);
      var sup=document.createElement('sup');
      sup.setAttribute('data-en',id);
      sup.setAttribute('contenteditable','false');
      sup.textContent=LB_EN_ZW;
      r.insertNode(sup);
      var r2=document.createRange();r2.setStartAfter(sup);r2.collapse(true);
      s.removeAllRanges();s.addRange(r2);
      lbTrackNew(tx,sup);
    });
    edRun(tx,id);
    /* written back before another section is opened; in this one, with the
       note, as one step */
    if(lbEnLastKey()!==tx._lbKey){
      if(tx.__jvFlush) tx.__jvFlush();
      markDirty();
    }
    /* the note, at the end of the logbook */
    if(!lbEnterSection(lbEnLastKey())) return;
    var t2=lbEnsureEditor();
    if(!t2) return;
    var map=lbEnNumbers(),n=map[id]||0,ps=paraEls(t2);
    var head=ps.filter(function(p){return p.getAttribute('data-st')==='enh';})[0]||null;
    var note=null;
    edOp(t2,function(){
      /* notes whose mark has gone, cleared away (one in a version of a page
         that is not on show has not) */
      var waits=lbVerHtml();
      ps.forEach(function(p){
        if(!lbEnIsNote(p.getAttribute('data-st')||'')) return;
        var m=p.querySelector('sup[data-en]'),k=m&&m.getAttribute('data-en');
        if(!k||(!map[k]&&waits.indexOf('data-en="'+k+'"')<0)) p.remove();
      });
      if(!head){
        head=document.createElement('p');
        head.setAttribute('data-st','enh');
        head.textContent='Notes';
        if(lbTrackOn()) head.setAttribute('data-rc',lbTrkStamp('i'));
        t2.appendChild(head);
      }
      note=document.createElement('p');
      note.setAttribute('data-st','en');
      if(lbTrackOn()) note.setAttribute('data-rc',lbTrkStamp('i'));
      var mk=document.createElement('sup');
      mk.setAttribute('data-en',id);
      mk.setAttribute('contenteditable','false');
      mk.textContent=LB_EN_ZW;
      note.appendChild(mk);
      note.appendChild(document.createTextNode(LB_EN_NB));
      /* in its place by number: before the first note numbered after it */
      var notes=paraEls(t2).filter(function(p){
        return lbEnIsNote(p.getAttribute('data-st')||'');});
      var before=null;
      notes.some(function(p){
        var m=p.querySelector('sup[data-en]'),k=m?(map[m.getAttribute('data-en')]||0):0;
        if(k>n){before=p;return true;}
        return false;
      });
      if(before) t2.insertBefore(note,before);
      else t2.insertBefore(note,(notes.length?notes[notes.length-1]:head).nextSibling);
      var r3=document.createRange();r3.setStartAfter(note.lastChild);r3.collapse(true);
      var s3=window.getSelection();s3.removeAllRanges();s3.addRange(r3);
    });
    /* the mark and its note go together, when one section holds both */
    if(t2===tx) edRun(t2,id,true);
    paraDecorate(t2);
    lbEnDecorate(t2);
    if(t2.__jvFlush) t2.__jvFlush();
    markDirty();
    lbSettleSoon(0);
    lbFollowCaret();
    /* the note is typed clear of the view's foot, where the message is */
    lbCaretReveal(true);
    toast('Endnote '+lbEnRoman(n||1)+': type the note. Double-click its number to go back',5000);
  }
  /* a mark's note, or a note's mark: [section key, paragraph index] */
  function lbEnFind(id,note){
    var tx=lbTx(),hit=null;
    lbSecList().some(function(r){
      if(tx&&tx._lbKey===r.id){
        paraEls(tx).some(function(p,i){
          var isN=lbEnIsNote(p.getAttribute('data-st')||'');
          if(isN===note&&p.querySelector('sup[data-en="'+id+'"]')){hit=[r.id,i];return true;}
          return false;
        });
        return !!hit;
      }
      var fl=lbFlowOf(r.id);
      if(String(fl.html||'').indexOf('data-en="'+id+'"')<0) return false;
      parasFrom(fl,fl.text,fl.html||'').some(function(p,i){
        if(lbEnIsNote(p.st)===note&&String(p.h||'').indexOf('data-en="'+id+'"')>=0){
          hit=[r.id,i];return true;}
        return false;
      });
      return !!hit;
    });
    return hit;
  }
  /* a note's words, less its mark ('' for none), and notes put after those
     here: a copy of words with an endnote brings its note (copyNeeds, 20) */
  function lbEnWords(id){
    var hit=lbEnFind(id,true),tx=lbTx(),fl;
    if(!hit) return '';
    fl=lbFlowOf(hit[0]);
    var h=tx&&tx._lbKey===hit[0]?paraEls(tx)[hit[1]].innerHTML
      :parasFrom(fl,fl.text,fl.html||'')[hit[1]].h;
    return sanitizeRich(h).html
      .replace(/^\s*<sup[^>]*data-en=[^>]*>[^<]*<\/sup>(?:&nbsp;|\s)*/,'');
  }
  function lbEnTake(tx,notes){
    var key=lbEnLastKey(),live=tx._lbKey===key,fl=lbFlowOf(key),
      ps=live?paraEls(tx):parasFrom(fl,fl.text,fl.html||''),at=-1;
    ps.forEach(function(p,i){
      if(/^enh?$/.test((live?p.getAttribute('data-st'):p.st)||'')) at=i;});
    var add=notes.map(function(x){
      return paraNew({st:'en'},'<sup data-en="'+esc(x[0])+'">'+LB_EN_ZW
        +'</sup>&nbsp;'+sanitizeRich(x[1]).html);});
    if(at<0){add.unshift(paraNew({st:'enh'},'Notes'));at=ps.length-1;}
    if(!live){
      ps.splice.apply(ps,[at+1,0].concat(add));
      parasStore(fl,0,ps);
      return;
    }
    var t=document.createElement('template');
    t.innerHTML=parasHtml(add);
    tx.insertBefore(t.content,ps[at]?ps[at].nextSibling:null);
  }
  function lbEnGo(id,note){
    var hit=lbEnFind(id,note);
    if(!hit){
      toast(note?'This endnote’s note is gone'
        :'This note’s mark was deleted',4000);
      return;
    }
    lbGoPara(hit[1],hit[0]);
    var tx=lbTx(),p=tx&&paraEls(tx)[hit[1]];
    var mk=p&&p.querySelector('sup[data-en="'+id+'"]');
    if(!mk) return;
    try{
      var r=document.createRange();
      r.setStartAfter(note?(mk.nextSibling||mk):mk);r.collapse(true);
      var s=window.getSelection();s.removeAllRanges();s.addRange(r);
    }catch(e){}
  }
  function lbEnBoot(){
    var b=$('#lb-en');
    if(b){
      b.addEventListener('mousedown',function(e){e.preventDefault();});
      b.addEventListener('click',lbEnInsert);
    }
    /* a double-click on a mark goes to its note; on a note's number, back */
    document.addEventListener('dblclick',function(e){
      var s=e.target&&e.target.closest&&e.target.closest('.lb-tx sup[data-en]');
      if(!s||!isLogbook()) return;
      e.preventDefault();e.stopPropagation();
      var own=!!s.closest('p[data-st="en"]');
      lbEnGo(s.getAttribute('data-en'),!own);
    },true);
  }
