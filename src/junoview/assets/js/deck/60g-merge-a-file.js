/* 60g-merge-a-file.js: a file that is another copy of one already here,
   merged into the copy here.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Merge a file ----
     Opening a file of something that is here already, and not the same,
     asks (importDeckTextAsk); its Merge is this. What changed in the file
     comes into the copy here, the way that kind of file is merged:
       a presentation, a poster or a starboard on the merge screen (46d),
         slide by slide;
       a logbook a paragraph at a time (lbMergeApply, 57q5);
       a notes page a note at a time (mfNotes).
     The file is only read: nothing is bound to it, and the copy here goes
     on saving where it did.

     The file's copy is kept among the versions here first, on a branch
     named after the file, with the versions the file carries. So what the
     two started from is known (mgBaseId), and a file merged once is not
     asked about again. */

  /* the kinds that can be merged; '' for the others: a project (its files
     are merged one by one), a notebook's view, a collection */
  function mfKind(p){
    return !p||p.kind==='binder'||isViewPres(p)||isColPres(p)?''
      :presKind(p)||'slides';
  }
  /* Can the two be merged: one kind, and one file once. Two copies of a
     file have a slide, a page or a note in common; two files that only
     share a name have none. */
  function mfCan(a,b){
    var k=mfKind(a),has={};
    if(!k||k!==mfKind(b)) return false;
    function ids(p){
      return (p.slides||[]).map(function(s){return s&&s.sid?'s'+s.sid:'';})
        .concat((p.cards||[]).map(function(n){return n&&n.id?'n'+n.id:'';}))
        .filter(Boolean);
    }
    ids(a).forEach(function(x){has[x]=1;});
    return ids(b).some(function(x){return has[x]===1;});
  }
  /* a version made of a whole file says so with this in place of a
     slide's id (mgBaseId) */
  var MF_ALL='all';

  /* `np`, read from `file` with the versions it carries (`h`), merged into
     `nm`. Resolves to 0: no file was opened */
  function mfOpen(nm,np,h,file){
    file=String(file).split(/[\\/]/).pop().slice(0,120);
    return mfShow(nm).then(function(on){
      if(!on||roHere()){if(on) roSay();return 0;}
      flushTextEdits();
      /* the copy here has a version before the file's come in: without
         one it would take the file's place in the history as its own */
      return snapTake('before merging '+file).then(function(){
        return histKeepCopy(nm,np,file,true);
      }).then(function(id){
        return hfAdopt(nm,h,true).then(function(){
          return histComesFrom(nm,id,h);
        }).then(function(){return mfGo(nm,id);});
      }).then(function(){return 0;});
    });
  }
  /* `nm` on screen, in the editor */
  function mfShow(nm){
    if(!(pres&&pres.name===nm&&!deckEl.hidden)) choosePresentation(nm);
    return histIndex().then(function(){return !!pres&&pres.name===nm;});
  }
  /* the version `id`, a file's copy of `nm`, merged into it */
  function mfGo(nm,id){
    return mfShow(nm).then(function(on){
      if(!on) return 0;
      if(isLogbook()||isNotesPage()) return mfWhole(nm,id);
      mgOpen({vid:id,file:true});
      return 0;
    });
  }
  /* a logbook or a notes page, all of it at once */
  function mfWhole(nm,id){
    if(roHere()){roSay();return Promise.resolve(0);}
    return histIndex().then(function(ix){
      var from=mgBaseId(ix,histHead,id,MF_ALL),
        e=ix.filter(function(x){return x.id===id;})[0]||{};
      return Promise.all([mgDeckRead(id,true),from?mgDeckRead(from):null,e]);
    }).then(function(r){
      var theirs=r[0],base=r[1],name=mgBranchName(r[2].br);
      if(!theirs||!pres||pres.name!==nm) return 0;
      if(base) mgGoneFill([base],[pres,theirs],function(d){return d;});
      var at={h:histHead,br:histBranch},step=histSnap,
        got=isLogbook()?lbMergeApply(base,theirs):mfNotesIn(base,theirs);
      if(got.changed) markDirty();
      /* a logbook's words were settled into it: drawn again either way */
      refresh();
      if(isLogbook()) lbReviewSync();
      if(!got.changed){
        toast('Nothing to merge: “'+deckShownName(nm)
          +'” already has what the file has',6000);
        return 0;
      }
      if(histSnap!==step) histMarkHead(at,{h:histHead,br:histBranch});
      toast(mfSays(got.conflicts,isLogbook()),9000);
      var cap=histCapture();
      if(cap) cap.mg=[{v:id,s:MF_ALL}];
      return snapTake('merged '+name,cap).then(function(){
        histMarkHeadNow();return 0;});
    });
  }
  /* what a merge says it did, `n` being the places both changed */
  function mfSays(n,book){
    if(!n) return 'Merged the file. Ctrl+Z takes the merge back';
    if(book) return 'Merged the file. '+n+' place'+(n===1?'':'s')
      +' changed in both: pick one with Accept or Reject';
    return 'Merged the file. '+n+' note'+(n===1?'':'s')
      +' changed in both, so both versions are kept';
  }

  /* ---- Three ways ----
     One value as it was where the two parted (`o`, undefined when nobody
     knows), here (`a`) and in the file (`b`). What one side changed is
     that side's. An object is merged key by key, and a list of things with
     ids thing by thing. A value both changed stays as it is here, and is
     counted (`st.n`). Pure, as is everything down to mfNotesIn. */
  function mf3(o,a,b,st){
    if(mgSame(a,b)||mgSame(b,o)) return a;
    if(mgSame(a,o)) return b;
    if(mfIds(a)&&mfIds(b)) return mfList(mfIds(o)?o:null,a,b,st);
    if(mfStrings(a)&&mfStrings(b)) return mfSet(mfStrings(o)?o:null,a,b);
    if(mfMap(a)&&mfMap(b)){
      var out={},was=mfMap(o)?o:{},ks={};
      Object.keys(a).concat(Object.keys(b)).forEach(function(k){ks[k]=1;});
      Object.keys(ks).forEach(function(k){
        var v=mf3(was[k],a[k],b[k],st);
        if(v!==undefined) out[k]=v;
      });
      return out;
    }
    st.n++;
    return a;
  }
  function mfMap(v){return !!v&&typeof v==='object'&&!Array.isArray(v);}
  function mfIds(v){
    return Array.isArray(v)&&v.every(function(x){
      return mfMap(x)&&typeof x.id==='string';});
  }
  function mfStrings(v){
    return Array.isArray(v)&&v.every(function(x){return typeof x==='string';});
  }
  /* a list of plain words (labels): what either side added, without what
     either side took away */
  function mfSet(o,a,b){
    o=o||[];
    return a.filter(function(x){return b.indexOf(x)>=0||o.indexOf(x)<0;})
      .concat(b.filter(function(x){
        return a.indexOf(x)<0&&o.indexOf(x)<0;}));
  }
  /* Things with ids, in the order they have here. One taken away on one
     side goes unless the other side changed it. One only the file has goes
     after the one it follows there. `each(o, a, b, st)` merges one, and may
     answer with several (an array). */
  function mfList(o,a,b,st,each){
    function by(l){
      var m={};(l||[]).forEach(function(x){m['i'+x.id]=x;});return m;}
    var O=by(o),A=by(a),B=by(b),out=[];
    a.forEach(function(x){
      var y=B['i'+x.id],w=O['i'+x.id];
      if(!y){if(!w||!mgSame(w,x)) out.push(x);return;}
      out=out.concat((each||mf3)(w,x,y,st));
    });
    b.forEach(function(y,i){
      var w=O['i'+y.id],at=-1,k;
      if(A['i'+y.id]||(w&&mgSame(w,y))) return;
      for(k=i-1;k>=0&&at<0;k--)
        at=out.map(function(x){return x.id;}).lastIndexOf(b[k].id);
      out.splice(at+1,0,y);
    });
    return out;
  }

  /* ---- Two copies of a notes page ----
     The page's own things that are merged; its notes are `cards`. */
  var MF_NOTES=['cards','labels','ntypes','nboard','nviews','ntbl'];
  /* {the merged values, both: how many notes both changed}. `o` null: the
     two have no version in common */
  function mfNotes(o,a,b){
    var st={n:0},rest={n:0},out={};
    o=o||{};
    MF_NOTES.forEach(function(k){
      out[k]=k==='cards'
        ?mfList(o[k]||null,a[k]||[],b[k]||[],st,mfNote)
        :mf3(o[k],a[k],b[k],rest);
    });
    out.both=st.n;
    return out;
  }
  /* One note both have. Its words are merged a paragraph at a time. Where
     both changed one thing about it, each keeps its own: the note here as
     it is, and after it the file's as a note of its own. */
  function mfNote(w,x,y,st){
    function bare(n){
      if(!n) return undefined;
      var c=Object.assign({},n);
      delete c.at;delete c.made;delete c.told;
      return c;
    }
    var W=bare(w),X=bare(x),Y=bare(y),s={n:0};
    if(mgSame(X,Y)||mgSame(Y,W)) return x;
    var t=mgSame(X.text,Y.text)&&mgSame(X.html,Y.html)?null:mfText(W,X,Y);
    if(t) [X,Y].forEach(function(n){
      n.text=t.text;if(t.html) n.html=t.html; else delete n.html;});
    var v=mf3(W,X,Y,s);
    if(s.n){
      var c=Object.assign({},y,{id:jnId()});
      /* (a day has one daily note, and there is one template for them) */
      delete c.day;delete c.tday;
      st.n++;
      return [x,c];
    }
    v.made=x.made;v.at=Math.max(+x.at||0,+y.at||0);
    if(x.told) v.told=x.told;
    return v;
  }
  /* a note's words from both, null where both changed one paragraph (or
     one of the two is a checklist) */
  function mfText(w,x,y){
    function ps(n){
      return n&&typeof n.text==='string'
        ?parasOf({k:'text',text:n.text,html:n.html||''},0):null;}
    var O=ps(w),A=ps(x),B=ps(y),out=[],box={k:'text'};
    if(!A||!B) return null;
    var clash=mgDiff3(O&&O.map(mgParaLine),A.map(mgParaLine),
      B.map(mgParaLine)).some(function(c){
      if(c.st==='both'||c.st==='diff') return true;
      out=out.concat(c.st==='theirs'?B.slice(c.b[0],c.b[1])
        :A.slice(c.a[0],c.a[1]));
      return false;
    });
    if(clash) return null;
    parasStore(box,0,out);
    return {text:box.text,html:box.html||''};
  }
  /* ...into the notes page on screen: {changed, conflicts} */
  function mfNotesIn(base,theirs){
    jnSettle();
    var got=mfNotes(base,pres,theirs),n=0;
    MF_NOTES.forEach(function(k){
      if(mgSame(got[k],pres[k])) return;
      n++;
      if(got[k]===undefined) delete pres[k]; else pres[k]=got[k];
    });
    if(n){
      jnNormCards(pres,pres);
      jnNamesSoon();
    }
    return {changed:n,conflicts:got.both};
  }
