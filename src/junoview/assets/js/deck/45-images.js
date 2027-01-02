/* 45-images.js: placing images, where they came from, and cropping them.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- add an image: read the file as a data URI, embed + place it ---- */
  /* ---- Images that remember where they came from ----
     The picture itself stays embedded, because a deck has to survive being
     sent to somebody and a path on one machine means nothing on another.
     Kept beside it is a file handle, the browser's own idea of "this exact
     file on disk": it survives a reload, can be re-read on demand, and asks
     permission rather than granting the page a filesystem.

     Handles cannot be JSON, so they live in IndexedDB (the same store the
     project handle and the embedded cards use), keyed by an id on the
     annot. `a.fname` is kept on the annot too, so the "could not refresh"
     list can name the files that went missing. */
  var FHKEY='imgfile:';
  var fhSeq=0;
  function newFileKey(){
    fhSeq++;
    return FHKEY+Date.now().toString(36)+fhSeq.toString(36);
  }
  function readAsDataURL(file){
    return new Promise(function(res,rej){
      var rd=new FileReader();
      rd.onload=function(){res(rd.result);};
      rd.onerror=function(){rej(rd.error);};
      rd.readAsDataURL(file);
    });
  }
  /* shrink on the way in, exactly as the insert path does, so a refreshed
     picture is the same weight as the one it replaces */
  function shrinkDataUrl(src){
    return new Promise(function(res){
      var probe=new Image();
      /* the same edge the two insert paths and paste pass (IMG_VIEW_EDGE,
         1600). Omitting it would fall back to IMG_MAX_EDGE (2400) and a
         refreshed picture would come back heavier than the one it
         replaced. */
      probe.onload=function(){res(shrinkImage(probe,src,IMG_VIEW_EDGE));};
      probe.onerror=function(){res(src);};
      probe.src=src;
    });
  }
  /* every image on the deck that was put there from a local file */
  function linkedImages(only){          /* a slide, or the deck */
    var out=[];
    (pres.slides||[]).forEach(function(sl,si){
      if((only>=0&&si!==only)||slideReadOnly(sl)) return;
      (sl.annots||[]).forEach(function(a,ai){
        /* an address is a source too, and the only one that is re-read on
           every render. Leaving it out would tell a slide whose only content
           is a linked picture that it has "nothing with a source to
           re-read". */
        if(a&&a.k==='image'&&(a.fkey||picState(a)==='link'))
          out.push({si:si,ai:ai,a:a});});
    });
    return out;
  }
  /* re-read every linked picture from disk. Nothing is changed unless its
     file actually reads: a picture whose file has moved keeps the copy it
     already had, and is named in the report instead — losing a figure
     because a folder was renamed would be much worse than a stale one. */
  function refreshLinkedImages(list){
    var items=list||linkedImages();
    if(!items.length) return Promise.resolve({ok:0,lost:[]});
    var ok=0,lost=[];
    /* Where the bytes come from, in one place. linkedImages includes
       address-backed pictures, but an address picture has no fkey, so
       idbGet(e.a.fkey) would reject and every one would be reported "could
       not be read" on every refresh. The landing half below (shrink, swap
       a.src, move the original) is shared. */
    function picBytes(a){
      var addr=picAddr(a);
      if(addr&&!a.fkey){
        /* a web address reads itself, in every build */
        if(/^https?:\/\//i.test(addr)) return fetchDataUrl(addr);
        if(!picCanEmbed())
          return Promise.reject(new Error('needs the Junoview app'));
        return APP.api('/api/readimage',{path:addr})
          .then(function(r){
            if(!r||!r.src) throw new Error('no picture came back');
            return r.src;
          });
      }
      return idbGet(a.fkey).then(function(h){
        if(!h) throw 0;
        return permAsk(h).then(function(granted){
          if(!granted) throw 0;
          return h.getFile();
        });
      }).then(function(f){return readAsDataURL(f);});
    }
    return items.reduce(function(chain,e){
      return chain.then(function(){
        return picBytes(e.a).then(function(src){
          return shrinkDataUrl(src).then(function(small){
            return {full:src,small:small};});
        }).then(function(r){
          var src=r.small;
          if(!src||src===e.a.src) {ok++;return;}
          /* a picture that lived at its address now holds the bytes, and
             keeps the address beside them to re-read */
          var wasLink=picState(e.a)==='link',addr0=picAddr(e.a);
          e.a.src=src;ok++;
          if(wasLink&&addr0) e.a.psrc=addr0;
          /* The original moves with the picture. Only a.src was replaced, so
             a.okey would go on naming the bytes of the file as first
             inserted, and every export that swaps originals in would put
             the old picture on the page. The old bytes stay in the store:
             Undo brings back the picture they belong to. */
          var was=e.a.okey;
          if(r.full&&r.full!==src) keepOriginal(e.a,r.full);
          else if(was) delete e.a.okey;
        }).catch(function(){
          lost.push({si:e.si,name:e.a.fname||'a picture'});
        });
      });
    },Promise.resolve()).then(function(){
      if(ok){markDirty();refresh();}
      return {ok:ok,lost:lost};
    });
  }
  /* the user-facing verb: refresh, then SAY what happened — including,
     by name, anything that could not be found */
  /* `quiet` hands the reporting to the merged action, which has a figure
     half to report as well and one #deck-toast to say it in. Reporting from
     both would race for that element and lose half the answer. It resolves
     what happened either way, so the merged action can write one
     sentence. */
  function refreshImagesReport(list,quiet){
    var items=list||linkedImages();
    var n=items.length;
    if(!n){
      /* suppressed under the merged verb: on a deck that is all figures
         this sentence is exactly the wrong thing to say */
      if(!quiet)
        toast('No linked pictures to update');
      return Promise.resolve({ok:0,lost:[],n:0});
    }
    if(!quiet) toast('Re-reading '+n+' picture'+(n===1?'':'s')+'…');
    return refreshLinkedImages(items).then(function(r){
      r.n=n;
      if(quiet) return r;
      if(!r.lost.length){
        toast(r.ok+' picture'+(r.ok===1?'':'s')+' refreshed from disk');
        return r;
      }
      var names=r.lost.slice(0,4).map(function(l){
        return l.name+' (slide '+slideNoSay(l.si)+')';}).join(', ');
      if(r.lost.length>4) names+=' and '+(r.lost.length-4)+' more';
      toast((r.ok?(r.ok+' refreshed. '):'')
        +r.lost.length+' could not be read: '+names,9000);
      return r;
    });
  }
  /* ---- One action for both halves ----
     "Update figures" and "Reload pictures" are two mechanisms (a figure
     re-reads its notebook through APP.reloadTab; a picture re-reads a file
     handle out of IndexedDB). What is merged is the question and the
     answer: one tile, with a scope. Both halves run quiet and this writes
     the one sentence, because there is one #deck-toast. */
  function updateFromSources(slideOnly){
    var only=slideOnly?cur:-1;
    var where=slideOnly?'this slide':'the presentation';
    var pics=linkedImages(only);
    /* "does anything here have a source", which is not the same question
       as staleFigures' "is anything here out of date" -- asking the
       second would tell a slide whose figure is perfectly up to date
       that it has nothing to re-read. provRef is the one predicate that
       answers it for cells, charts and flip frames alike. */
    var figs=0;
    (pres.slides||[]).forEach(function(sl,si){
      if(only>=0&&si!==only) return;
      (sl.annots||[]).forEach(function(a){
        if(a&&!a.hide&&typeof provRef==='function'&&provRef(a)) figs++;});
    });
    /* a third half: the project's pictures used here that were taken from a
       file of your computer or a notebook, read again */
    var pfs=(typeof projSrcUsedIds==='function')?projSrcUsedIds(only):[];
    if(!pics.length&&!figs&&!pfs.length){
      /* say which of the two it looked for, or "nothing to update" reads
         as "this button is broken" on a deck full of pasted pictures */
      toast('Nothing here to update');
      return;
    }
    toast('Re-reading '+where+'\u2026');
    var jobs=[
      (typeof resyncAllFigures==='function')
        ? resyncAllFigures(only,true)
        : Promise.resolve({n:0,reread:0,bad:[],tried:0}),
      pics.length ? refreshImagesReport(pics,true)
        : Promise.resolve({ok:0,lost:[],n:0}),
      pfs.length ? projSrcUpdate(pfs) : Promise.resolve({ok:0,lost:[]})
    ];
    Promise.all(jobs).then(function(res){
      var f=res[0]||{n:0,bad:[]},p=res[1]||{ok:0,lost:[]},q=res[2]||{ok:0,lost:[]};
      var qa=q.ask||[],qc=q.closed||[];
      if(q.ok||q.lost.length||qa.length||qc.length)
        p={ok:(p.ok||0)+q.ok,lost:(p.lost||[]).concat(q.lost),n:(p.n||0)+pfs.length,
          ask:qa,closed:qc};
      var msg=updSays(f,p,where),ms=/\. /.test(msg)?9000:0;
      /* the figures it rewrote can be put back from this sentence too, as
         from the Check pane's */
      if(f.touched&&f.touched.length&&typeof figsPutBack==='function')
        toastUndo(msg,'Put the old figures back',function(){
          figsPutBack(f.touched);},ms?12000:9000);
      else toast(msg,ms);
    });
  }
  /* The answer Update gives, for the figures (f, from resyncAllFigures) and
     the pictures (p, refreshImagesReport; null where only the figures were
     read). One wording for each entry point that runs it: Home > Update and
     the Check pane's Source freshness. It never says a figure matches what
     nothing was compared with: a notebook this browser cannot read again
     matched "as Junoview last read the file", and a notebook that is not
     open was not compared at all (updNote says how to compare each).
     It does not open with "Everything" or "Every figure" when some figures
     were left out (a cell gone, a notebook not open, a source not read): it
     counts the figures that were compared (f.cmp, updSeen) and claims only
     those. A source that could not be read is named first and nothing read
     from it is called a match (resyncMsg's rule). */
  function updSays(f,p,where){
    f=f||{n:0,bad:[]};p=p||{ok:0,lost:[]};
    var bits=[],msg;
    if(f.n) bits.push(f.n+' figure'+(f.n===1?'':'s'));
    if(p.ok) bits.push(p.ok+' picture'+(p.ok===1?'':'s'));
    var asRead=f.asRead||[],bad=f.bad||[],to={};
    (f.used||[]).forEach(function(u){if(!u.closed) to[u.to]=u;});
    var short=bad.length||(f.closed||[]).length||(f.gone||[]).length
      ||(f.sleeping||[]).length;
    var cmp=+f.cmp||0,one=!short||cmp===1;
    var subj=!short?'Every figure on '+where
      :cmp===1?'The one figure on '+where+' that was compared'
      :'The '+cmp+' figures on '+where+' that were compared';
    var files=asRead.map(function(x){
      return (x.file||x.stem)+(to[x.stem]?' in the tab '+x.stem+' ('
        +updWhyShort(to[x.stem])+')':'');}).join(', ')
      +' as Junoview last read '
      +(asRead.length===1?'the file':'the files');
    /* a source that could not be read again, by its file's name where that
       is known, in the desktop app too; any other source by its tab */
    var badAt=f.badAt||[];
    var badNm=bad.map(function(st,i){
      var x=badAt[i];
      return x&&x.stem===st&&x.file?x.file:st;});
    /* figures taken from such a source are reported one way from both entry
       points (the Check pane: "updated from the copy last read"; Home >
       Update: "1 figure (from the copy last read) updated") */
    var old=Math.min(+f.old||0,+f.n||0),oldFrom='';
    if(old){
      var oldNm=badNm.length===1?badNm[0]:badNm.length
        ?badNm.slice(0,-1).join(', ')+' and '+badNm[badNm.length-1]
        :'the notebook';
      oldFrom=' from '+oldNm+' as Junoview last read '
        +(badNm.length>1?'the files':'the file');
    }
    if(f.cancelled) msg=bits.length
      ?bits.join(' and ')+' updated on '+where
        +'; figure updates kept as they were'
      :'Kept the current figure copies';
    else if(bits.length){
      msg=bits.join(' and ')+' updated on '+where;
      if(old) msg+=old===f.n&&bits.length===1?oldFrom
        :', '+(old===f.n?(f.n===1?'the figure':'the '+f.n+' figures')
          :old+' of the '+f.n+' figures')+oldFrom;
    }
    else if(short&&!cmp)
      msg='No figure on '+where+' was compared with its notebook';
    else if(updAsReadAll(f)) msg=subj+(one?' matches ':' match ')+files;
    else if(asRead.length) msg=subj+' already '
      +(one?'matches its source':'match their sources')+' ('+files+')';
    else if(short) msg=subj+' already '
      +(one?'matches its source':'match their sources');
    /* a project picture not compared (its file needs the browser's
       permission again, its notebook is not open) is not said to match */
    else if((p.ask||[]).length||(p.closed||[]).length)
      msg='Everything on '+where+' that was compared already matches its source';
    /* a picture whose file is missing is said first, and only the rest is
       said to match */
    else if(p.lost&&p.lost.length&&!(p.ask||[]).length&&!(p.closed||[]).length)
      return p.lost.length+' picture file'+(p.lost.length===1?'':'s')
        +' could not be found, and '+(p.lost.length===1?'was':'were')
        +' left as before'
        +(cmp?'. Everything else on '+where+' already matches its source':'');
    else msg='Everything on '+where+' already matches its source';
    if(bad.length) msg='Could not read '+bad.length+' source'
      +(bad.length===1?'':'s')+': '+badNm.join(', ')+'. '+msg;
    var trouble=[];
    if(p.lost&&p.lost.length)
      trouble.push(p.lost.length+' picture file'
        +(p.lost.length===1?'':'s')+' could not be found, and '
        +(p.lost.length===1?'was':'were')+' left as before');
    var pa=p.ask||[],pc=p.closed||[];
    if(pa.length)
      trouble.push(pa.length+' picture'+(pa.length===1?' needs':'s need')
        +' you to allow reading '+(pa.length===1?'its file':'their files')
        +' (Refresh from source): '+pa.slice(0,3).join(', ')
        +(pa.length>3?' and '+(pa.length-3)+' more':''));
    if(pc.length)
      trouble.push(pc.length+' picture'+(pc.length===1?'':'s')+' from a '
        +'notebook that is not open: '+pc.slice(0,3).join(', ')
        +(pc.length>3?' and '+(pc.length-3)+' more':''));
    if(trouble.length) msg+='. '+trouble.join('. ');
    var said=(typeof updNote==='function')?updNote(f):'';
    if(said) msg+='. '+said;
    return msg;
  }
  /* a tab group's page refreshes a presentation by its name: it is opened,
     and its figures and pictures read again, as Update does */
  window.SemApp.deckUpdateFigures=function(nm){
    choosePresentation(nm);
    if(pres&&pres.name===nm) updateFromSources(false);
  };
  /* ---- All images ----
     Every picture and figure across the deck in one list: the slide, the
     kind, where it came from (a picture's file, a figure's notebook), and
     its lock, toggled from the row. The full-screen list is rendered on
     open, never from markDirty, because that survey walks every slide; the
     pane lists one slide and follows its edits (imgPaneKeep). */
  /* one slide's pictures and figures, in slide order */
  function imgSurvey(si){
    var s=pres.slides[si],rows=[];
    if(!s) return rows;
    (s.annots||[]).forEach(function(a,ai){
      if(!a) return;
      if(a.k==='image'){
        var st=picState(a);
        rows.push({si:si,ai:ai,a:a,kind:'Picture',pic:st,
          from:st==='link'?String(a.src)
            :st==='path'?String(a.psrc)
            :st==='file'?(a.fname||'a file on this computer')
            :a.mmd?'drawn from Mermaid text'   /* a Mermaid diagram */
            :a.film?'drawn by code'
            :'pasted or dropped in'});
      }
      /* A notebook cell can be prose, code, output or a figure. Only the
         last is an image; counting auto-generated markdown frames would
         inflate the image inventory. */
      else if(a.k==='cell'&&a.ref&&partOf(a)==='figure')
        rows.push(imgFigRow(si,ai,a,a.ref));
      /* a flip book is as many figures as it has pages, and a chart has a
         source too. provRef already says they have one, so they must be
         listed here or a deck whose figures are all flip books would read
         "No pictures or figures on this slide". */
      else if(a.k==='flip'){
        flipFrames(a).forEach(function(f,fi){
          if(f&&f.ref) rows.push(imgFigRow(si,ai,a,f.ref,fi));
        });
      }
      else if(a.k==='chart'&&a.ref) rows.push(imgFigRow(si,ai,a,a.ref));
    });
    return rows;
  }
  /* one figure row, whatever is carrying it. `fi` is the page of a flip
     book, so the row can name itself and act on its ref rather than on
     whichever page the book happens to be showing. */
  function imgFigRow(si,ai,a,ref,fi){
    var ci=resolveRef(ref);
    var holder=(a.k==='flip')?(flipFrames(a)[fi|0]||{}):a;
    /* the notebook's address when the figure remembers one, and the stem
       only as the fallback for figures placed before it did. Elided in the
       middle, because a path's useful half is its tail and CSS ellipsis
       would cut the filename off. */
    var p=holder&&holder.nbpath;
    var r={si:si,ai:ai,a:a,ref:ref,kind:'Figure',
      path:p||'',
      from:p?midElide(String(p),52):((ci&&(ci.stem||ci.nb))||String(ref))};
    if(a.k==='flip'){r.fi=fi;r.kind='Page '+((fi|0)+1);}
    else if(a.k==='chart') r.kind='Chart';
    return r;
  }
  function midElide(s,n){
    if(s.length<=n) return s;
    return s.slice(0,Math.max(0,Math.floor(n/3)))+'\u2026'
      +s.slice(s.length-Math.ceil(n*2/3));
  }
  /* What a picture is: one of three states.
       link  a.src is an address. The browser re-reads it on every render,
             and it can go missing.
       file  a.src holds the bytes and a.fkey names the file they came
             from, so it can be re-read but cannot go missing.
       kept  a.src holds the bytes and nothing else.
     The state is read from src itself: everything the app embeds is a
     data: URI, and the path route (placeImage(p,0) with no link) leaves
     the address there instead. */
  function picState(a){
    if(!a||a.k!=='image') return '';
    var s=String(a.src||'');
    if(s&&s.indexOf('data:')!==0) return 'link';
    /* Embedded and still knows where it came from: once the bytes are in
       a.src the address is no longer visible there, so it is kept beside
       them and the picture can be refreshed from it. */
    if(a.psrc) return 'path';
    return a.fkey?'file':'kept';
  }
  /* the address a picture can be re-read from, whichever way it holds
     one: typed-and-embedded, or still living at it */
  function picAddr(a){
    if(!a||a.k!=='image') return '';
    if(a.psrc) return String(a.psrc);
    return picState(a)==='link'?String(a.src||''):'';
  }
  /* app mode can read a path off the disk; nothing else can, so nothing
     else offers to */
  function picCanEmbed(){return APP.mode==='app';}
  /* Which figure this is, and what can be done to it. Everything about a
     picture's source (the number, the commit, the refresh and the
     live-link switch) is on its row here, as labelled buttons. */
  var figOrderMemo={};
  function figOrder(stem){
    /* An empty array is truthy, so a memoised [] would never be
       recomputed. With the notebook shut SHELLITEMS[stem] is missing;
       that case is answered here, before the memo. */
    if(!SHELLITEMS[stem]) return [];
    if(figOrderMemo[stem]) return figOrderMemo[stem];
    var out=[];
    (SHELLITEMS[stem]||[]).forEach(function(k){
      try{if(cellFacets(k).figure) out.push(k);}catch(e){}
    });
    figOrderMemo[stem]=out;
    return out;
  }
  /* The figure's number among the notebook's figures, not among all its
     cards. Empty when the notebook is shut, since an ordinal that cannot
     be checked is worse than none. */
  function figNumber(ref){
    var n=normRef(ref)||String(ref||''),pr=splitRef(n);
    if(!pr[0]) return '';
    var ord=figOrder(pr[0]),i=ord.indexOf(refCell(n));
    return i<0?'':('figure '+(i+1)+' of '+ord.length);
  }
  function imgRefreshRow(r){
    var s2=pres.slides[r.si],a2=s2&&(s2.annots||[])[r.ai];
    if(!a2) return;
    if(a2.k==='image'){
      /* Only the 'kept' state has no source to re-read. A link can be
         re-read, and can go missing. */
      if(picState(a2)==='kept'){
        if(isMmd(a2)){toast('Double-click to edit the Mermaid text');return;}
        toast('This picture was pasted, so it has no file to refresh from');
        return;
      }
      if(picState(a2)==='link'&&!picCanEmbed()
         &&!/^https?:\/\//i.test(picAddr(a2))){
        toast('Loaded from '+midElide(picAddr(a2),40),7000);
        return;
      }
      refreshImagesReport([{si:r.si,ai:r.ai,a:a2}]);
      return;
    }
    /* The tab the figure was compared with, when another tab holds its
       notebook too, and why that tab (Home > Update names the same tab in
       the same words: updWhy). One figure, and the way back out of it,
       worded as the provenance pane's "Take the notebook's version" is
       (figOneDone, deck/35). */
    reviewOneFigure(a2,r.ref).then(function(got){
      figOneDone(got,a2,r.ref,imgPaneRefresh);
    });
  }
  function imgPaneRefresh(){
    renderImgPane();
    var ov=$('#img-ov'); if(ov&&!ov.hidden) renderImgOverview();
  }
  function imgActs(r){
    var acts=document.createElement('div');acts.className='img-acts';
    function act(label,title,fn,on){
      var b=document.createElement('button');
      b.type='button';b.className='img-act'+(on?' on':'');
      b.textContent=label;b.title=title;
      b.addEventListener('click',function(e){
        e.stopPropagation();e.preventDefault();fn();});
      acts.appendChild(b);return b;
    }
    /* The row's ref. A flip book has one per page and a chart keeps its
       table's, so r.a.ref would be wrong for both. */
    var ref=r.ref||((r.kind==='Figure')&&r.a.ref);
    if(ref){
      var num=figNumber(ref);
      if(num){
        var sp=document.createElement('span');
        sp.className='img-num';sp.textContent=num;
        acts.appendChild(sp);
      }
    }
    /* one arm per state, since each means something different by
       refresh */
    /* link only is a switch on the row */
    if(r.kind==='Picture'&&(r.pic==='link'||r.pic==='path')){
      act(r.pic==='link'?'Link only':'Embedded',
        r.pic==='link'?'Keep the picture in this file instead'
          :'Keep only the picture’s address, so this file is smaller',
        function(){
          var s2=pres.slides[r.si],a2=s2&&(s2.annots||[])[r.ai];
          if(a2) picSetLink(a2,r.pic!=='link');
        },r.pic==='link');
    }
    /* (a pasted picture has no file to read, and a linked one is read each
       time it is shown) */
    if(ref||r.pic==='path'||r.pic==='file')
      act('Refresh',ref?'Read this figure again'
          :'Read the picture again from '+r.from,
        function(){imgRefreshRow(r);});
    if(ref){
      var live=(typeof refIsLive==='function')&&refIsLive(ref);
      act(live?'Live link':'Kept',
        live?'Keep a copy in this file instead'
          :'Read the figure from the notebook each time instead',
        function(){
          if(refIsLive(ref)) refUnlink(ref); else setRefLive(ref,1);
          markDirty();
          var l=stage.querySelector('.annot-layer');
          if(l) renderAnnots(l,pres.slides[cur]);
          imgPaneRefresh();
        },live);
      /* the git commit, and the verb that moves it; app mode only,
         because a pin needs a repository */
      if(APP.mode==='app'){
        var lv=r.a.lockver&&r.a.lockver.commit;
        act(lv?String(lv):'Pin to commit',
          lv?'Use the latest commit instead'
          :'Keep the figure as it is in this commit',
          function(){
            var s2=pres.slides[r.si],a2=s2&&(s2.annots||[])[r.ai];
            if(!a2) return;
            lockFrame(a2).then(function(ok){
              if(!ok) return;
              markDirty();
              var l=stage.querySelector('.annot-layer');
              if(l) renderAnnots(l,pres.slides[cur]);
              imgPaneRefresh();
            });
          },!!lv);
      }
    }
    return acts;
  }
  /* one row: thumbnail, kind, where from, the pin. `after` runs once
     the row has taken you to the thing (the full-screen view closes) */
  function imgRow(r,after){
    var row=document.createElement('div');row.className='img-row';
    var th=document.createElement('div');th.className='img-th';
    if(r.kind==='Picture'&&r.a.src){
      var im=document.createElement('img');im.src=picSrc(r.a,pres.slides[r.si]);im.alt='';
      th.appendChild(im);
    } else th.innerHTML=bic('cellcard');
    row.appendChild(th);
    var mid=document.createElement('div');mid.className='img-mid';
    var t=document.createElement('div');t.className='img-t';
    t.textContent=r.kind;
    mid.appendChild(t);
    var f=document.createElement('div');f.className='img-from';
    f.textContent=r.from;f.title=r.path||r.from;
    mid.appendChild(f);
    var acts=imgActs(r);
    if(acts.firstChild) mid.appendChild(acts);
    row.appendChild(mid);
    var lm=lockMode(r.a);
    var lk=document.createElement('button');
    lk.className='sp-act'+(lm?' on':'')+(lm==='pos'?' half':'');
    lk.type='button';
    lk.innerHTML=bic(lm==='pos'?'pin':'lock');
    lk.title=lm===''?'Lock the position':'Unlock the object';
    lk.setAttribute('aria-label',lk.title);
    lk.addEventListener('click',function(e){
      e.stopPropagation();
      var s2=pres.slides[r.si],a2=s2&&(s2.annots||[])[r.ai];
      if(!a2) return;
      if(lockMode(a2)) delete a2.lock; else a2.lock='pos';
      markDirty();
      if(r.si===cur){
        var l=stage.querySelector('.annot-layer');
        if(l){renderAnnots(l,s2);paintSel(l);}
      }
      renderImgPane();
      var ov=$('#img-ov'); if(ov&&!ov.hidden) renderImgOverview();
    });
    row.appendChild(lk);
    row.title='Select this picture';
    row.addEventListener('click',function(){
      if(r.si!==cur) go(r.si);
      var l=stage.querySelector('.annot-layer');
      if(l) selectAnnot(l,r.ai);
      if(after) after();
    });
    return row;
  }
  /* The rows name their objects by place, so after an edit the pane is
     drawn again if its list is no longer the slide's. */
  var imgPaneSig='';
  function imgPaneSigOf(rows){
    return JSON.stringify([cur,rows.map(function(r){
      return [r.ai,r.a.oid,r.fi,r.kind,r.ref,r.from,r.pic,lockMode(r.a),
        String(r.a.src||'').length,!!(r.ref&&refIsLive(r.ref))];})]);
  }
  function imgPaneKeep(){
    var p=$('#imgpane');
    if(p&&!p.hidden&&imgPaneSigOf(imgSurvey(cur))!==imgPaneSig)
      renderImgPane();
  }
  /* The pane lists this slide's images only. */
  function renderImgPane(){
    var list=$('#imgpane-list'); if(!list) return;
    list.innerHTML='';
    var rows=imgSurvey(cur);
    imgPaneSig=imgPaneSigOf(rows);
    if(!rows.length){
      list.innerHTML='<div class="selpane-empty">None on this '
        +pageWord()+'.</div>';
      return;
    }
    rows.forEach(function(r){list.appendChild(imgRow(r));});
  }
  /* The full-screen view lists every slide's images, under a heading per
     slide that folds. */
  function renderImgOverview(){
    var body=$('#img-ov-body'); if(!body) return;
    body.innerHTML='';
    var total=0,withAny=0;
    (pres.slides||[]).forEach(function(s,si){
      var rows=imgSurvey(si);
      if(!rows.length) return;
      withAny++;total+=rows.length;
      var d=document.createElement('details');d.className='img-sec';
      d.open=true;
      var sm=document.createElement('summary');
      sm.textContent=isStarboard()?'Board':'Slide '+slideNoSay(si)+': '
        +(String(slideTitle(s)||'').trim()||'untitled').slice(0,60);
      var sn=document.createElement('span');sn.className='img-sec-n';
      sn.textContent=rows.length+' image'+(rows.length===1?'':'s');
      sm.appendChild(sn);
      d.appendChild(sm);
      var grid=document.createElement('div');grid.className='img-rows';
      rows.forEach(function(r){
        grid.appendChild(imgRow(r,function(){overlayHide($('#img-ov'));}));
      });
      d.appendChild(grid);
      body.appendChild(d);
    });
    var sub=$('#img-ov-sub');
    if(sub) sub.textContent=!total?'No images in this '
        +(kindWord(presKind(pres))||'presentation')
      :total+' image'+(total===1?'':'s')+' on '+(isStarboard()?'the board'
      :withAny+' slide'+(withAny===1?'':'s'));
    ovBare(body,!total);
    /* one slide's pictures have nothing to fold away from */
    ['#img-ov-open','#img-ov-fold'].forEach(function(id){
      var b=$(id); if(b) b.hidden=withAny<2;});
  }
  function imgPaneBoot(){
    var btn=$('#hm-images'),pane=$('#imgpane');
    if(!btn||!pane) return;
    function set(open){
      if(open){paneShow('imgpane');renderImgPane();}
      else paneHide('imgpane');
    }
    btn.addEventListener('click',function(e){
      e.stopPropagation();set(pane.hidden);});
    var cl=$('#imgpane-close');
    if(cl) cl.addEventListener('click',function(){set(false);});
    /* the full-screen view is an overlay closed with Escape */
    var all=$('#imgpane-all'),ov=$('#img-ov');
    if(all&&ov) all.addEventListener('click',function(e){
      e.stopPropagation();renderImgOverview();overlayShow(all,ov);});
    var oc=$('#img-ov-close');
    if(oc) oc.addEventListener('click',function(){overlayHide(ov);});
    var oo=$('#img-ov-open');
    if(oo) oo.addEventListener('click',function(){
      $$('.img-sec',ov).forEach(function(d){d.open=true;});});
    var of=$('#img-ov-fold');
    if(of) of.addEventListener('click',function(){
      $$('.img-sec',ov).forEach(function(d){d.open=false;});});
  }
  (function(){
    /* the Home tab's buttons call the update verb directly */
    /* One tile with a menu: the scope to update, and the locks. Which
       figures have a source is in the Images pane, beside it. */
    var hub=$('#hm-update'),hum=$('#hm-upd-menu');
    if(hub&&hum) hub.addEventListener('click',function(e){
      e.stopPropagation();
      if(!hum.hidden){overlayHide(hum);return;}
      hum.innerHTML='';
      /* a file of one page has the one scope, so its row says it all */
      var more=(pres.slides||[]).length>1&&!isLogbook();
      if(more) menuHead(hum,'update from sources');
      (more?[['Just this slide',true,
        'Read the pictures on this slide again'],
       ['The whole presentation',false,
        'Read every picture in the file again']]
       :[['Update every figure and picture',false,
        'Read every picture in the file again']])
        .forEach(function(r){
          var b=document.createElement('button');
          b.className='dbtn vw-opt';
          b.innerHTML=bic('reload')+' '+esc(r[0]);
          b.title=r[2];
          b.addEventListener('click',function(){
            overlayHide(hum);updateFromSources(r[1]);});
          hum.appendChild(b);
        });
      /* the three lock verbs: a locked figure is one an update leaves
         alone. App mode only, with the reason in the title. */
      var appMode=(APP.mode==='app');
      menuLine(hum);
      [['lock','Lock all figures',
        appMode?('Pin every figure to its notebook’s current git commit')
          :('Needs the Junoview app (not a standalone export)'),
        function(){lockAllFrames();}],
       ['unlock','Unlock all figures',
        'Let every figure follow its notebook again',
        function(){unlockAllFrames();}],
       ['reload','Load locked versions',
        'Load every locked figure from git',
        function(){loadLockedVersions();}]]
        .forEach(function(r){
          var b=document.createElement('button');
          b.className='dbtn vw-opt';
          b.disabled=!appMode;
          b.innerHTML=bic(r[0])+' '+esc(r[1]);
          b.title=r[2];
          b.addEventListener('click',function(){overlayHide(hum);r[3]();});
          hum.appendChild(b);
        });
      /* a deck made from a collection updates from it here too */
      cpsUpdMenu(hum);
      overlayShow(hub,hum);floatMenu(hub,hum);
    });
    var one=$('#fmt-imgrefresh');
    if(one) one.addEventListener('click',function(e){
      e.stopPropagation();
      var sl=pres.slides[cur],hits=[];
      selIdxs().forEach(function(i){
        var a=(sl&&sl.annots||[])[i];
        /* a file, a path or an address: anything re-readable */
        if(a&&a.k==='image'&&(a.fkey||picAddr(a)))
          hits.push({si:cur,ai:i,a:a});});
      refreshImagesReport(hits);
    });
    /* the Link only switch on the Object tab */
    var lk=$('#fmt-imglink');
    if(lk) lk.addEventListener('click',function(e){
      e.stopPropagation();
      var sl=pres.slides[cur],a=(sl&&sl.annots||[])[selAnnot];
      if(!a||a.k!=='image'||!picAddr(a)) return;
      picSetLink(a,picState(a)!=='link').then(function(){showFmt();});
    });
  })();
  /* A path is read, a URL is linked. A computer path resolves to a file:
     URL, which an http document cannot load as a subresource. In app mode
     the server reads it (images only, magic-checked, size-capped) and the
     bytes are kept with the address beside them. A web address stays a
     link: it already works, and proxying it would make the server
     reachable as one. */
  /* ---- Embedded by default ----
     Every route reads the picture into the deck and keeps its address
     beside the bytes. "Link only" is chosen on the picture, as a size
     saving, and undone by Refresh. */
  function fetchDataUrl(url){
    return fetch(url,{mode:'cors'}).then(function(r){
      if(!r.ok) throw new Error('HTTP '+r.status);
      return r.blob();
    }).then(function(b){
      if(b.type&&b.type.indexOf('image/')!==0)
        throw new Error('not a picture');
      return readAsDataURL(b);
    });
  }
  /* one picture: hold the bytes (off) or live at its address (on) */
  function picSetLink(a,on){
    if(!a||a.k!=='image') return Promise.resolve(false);
    var addr=picAddr(a);
    if(!addr) return Promise.resolve(false);
    if(on){
      if(picState(a)==='link') return Promise.resolve(true);
      a.src=addr;delete a.psrc;
      /* the original's bytes stay in the store: a duplicate names them
         too, and undoing this puts the name back */
      delete a.okey;
      markDirty();refresh();imgPaneRefresh();
      toast('Linked only. The picture will be missing when '+midElide(addr,40)
        +' is offline',9000);
      return Promise.resolve(true);
    }
    if(picState(a)!=='link') return Promise.resolve(true);
    var si=cur,ai=(pres.slides[cur].annots||[]).indexOf(a);
    return refreshImagesReport([{si:si,ai:ai,a:a}],true).then(function(r){
      var ok=!!(r&&r.ok);
      toast(ok?'Saved in this file'
        :'Could not read '+midElide(addr,40)+', so the picture stays a link',6000);
      imgPaneRefresh();
      return ok;
    });
  }
  /* ---- Where a picture on its way goes ----
     A web address or a large clip takes seconds to read, and by then
     another slide or file may be open. The slide is noted when the picture
     is asked for, with the empty frame that asked, if one did. */
  function placeAsk(){
    ensureSids();
    var s=pres.slides[cur],f=objInto>=0&&s?(s.annots||[])[objInto]:null;
    objInto=-1;
    return {p:pres,deck:pres.name,nm:nameOnScreen(),sid:s?s.sid:'',
      f:f?f.oid:''};
  }
  /* that slide as it is now: null when it is gone, or its file is not the
     one open. The pages of a logbook move as it is written. */
  function placeSlide(ask){
    if(!ask) return pres.slides[cur]||null;
    if(!pres||(pres!==ask.p&&pres.name!==ask.deck)) return null;
    return (pres.slides||[]).filter(function(s){return s.sid===ask.sid;})[0]
      ||(isLogbook()&&pres.slides[cur])||null;
  }
  function placeFrame(ask,s){
    return ask.f&&(s.annots||[]).filter(function(a){
      return a&&a.oid===ask.f&&a.k==='cell'&&!a.ref;})[0]||null;
  }
  /* Said once it has arrived: `words` for the slide on screen, else which
     slide has it, or why none does. `a`: what was placed. */
  function placeSaid(ask,a,what,words,ms){
    var s=a?placeSlide(ask):null;
    if(!s) toast(what+' was not placed: '+(pres&&(pres===ask.p
      ||pres.name===ask.deck)?'the slide was deleted'
      :'\u201c'+ask.nm+'\u201d is not open'),8000);
    else if(s!==pres.slides[cur]) toast(what+' is on '
      +(isLogbook()?'page ':'slide ')+slideNo(pres.slides.indexOf(s)),7000);
    else if(words) toast(words,ms);
  }
  /* height over width of a loaded picture, 0 when it has no size */
  function picShape(im){
    return im&&im.naturalWidth?im.naturalHeight/im.naturalWidth:0;}
  /* how large a new picture or clip is put on a page `asp` times as wide as
     high, in per cent of it: in its own shape (`ar`, height over width),
     and no taller than most of the page */
  function newPicSize(ar,asp){
    var w=40,h=w*asp*ar;
    return h>86?{w:w*86/h,h:86}:{w:w,h:h};
  }
  function placeFromAddress(addr){
    var isUrl=/^https?:\/\//i.test(addr);
    if(isUrl){
      /* read and kept, with the address beside it; only a site that
         refuses the read leaves a link, and that is reported */
      var ask=placeAsk();
      toast('Reading '+midElide(addr,40)+'\u2026');
      fetchDataUrl(addr).then(function(full){
        return picSmallLoad(full).then(function(im){
          if(!im) throw new Error('not a picture');
          return shrinkDataUrl(full).then(function(small){
            placeSaid(ask,placeImage(small,picShape(im),{psrc:addr},
              full!==small?full:null,ask),'The picture',
              'Saved in this file. Refresh reads it again from '
              +midElide(addr,40));
            imgPaneRefresh();
          });
        });
      }).catch(function(){
        /* a page may be refused what a picture tag is given, so the
           address is tried as a picture: only one that loads is linked */
        return picSmallLoad(addr).then(function(im){
          if(!im){
            toast('No picture could be read from '+midElide(addr,40),8000);
            return;}
          placeSaid(ask,placeImage(addr,picShape(im),null,null,ask),
            'The picture','Placed as a link to '+midElide(addr,40),9000);
        });
      });
      return;
    }
    if(!picCanEmbed()){
      toast('Choose the file with Insert \u203a Image',7000);
      placeImage(addr,0);
      return;
    }
    var ask2=placeAsk();
    toast('Reading '+addr+'\u2026');
    APP.api('/api/readimage',{path:addr}).then(function(r){
      if(!r||!r.src) throw new Error('no picture came back');
      return Promise.all([shrinkDataUrl(r.src),picSmallLoad(r.src)])
        .then(function(got){
        /* the address rides on the picture, so the row can show it and
           Refresh can go back to it */
        placeSaid(ask2,placeImage(got[0],picShape(got[1]),
          {psrc:addr,ppath:r.path||'',name:r.name||''},
          r.src!==got[0]?r.src:null,ask2),'The picture',
          'Saved in this file. Refresh reads it again from '
          +(r.name||addr));
        imgPaneRefresh();
      });
    }).catch(function(e){
      toast('Could not read that: '+((e&&e.message)||e),7000);
    });
  }
  /* `full` is the original bytes when `src` is a shrunken copy of them.
     All three routes that insert a picture (the file picker, the <input>
     fallback and paste) go through here, so the original is kept aside
     in one place. */
  /* A waiting frame takes picture `src` (`ar` its height over its width):
     a slot for a picture keeps the picture's shape inside it (a
     background fills it); a plain frame is filled as it is. */
  function frameTake(into,src,ar,s){
    var want=into.want;delete into.want;
    var slotRect=want?{k:'cell',want:want,x:into.x,y:into.y,w:into.w,
      h:into.h}:null;
    into.k='image';into.src=src;delete into.ref;
    if(slotRect&&ar>0){
      var pgi=pageOf(s);
      into.h=into.w*(pgi.mm[0]/pgi.mm[1])*ar;
      slotFit(into,slotRect,s);
    }
  }
  /* ---- Another picture in the same place ----
     The old one's place, frame, caption, link and animations stay; what was
     about its contents goes: its crop (not the shape it is cut to), its alt
     text, and the file it came from. The new one keeps its own shape inside
     the old one's box (frameTake, as in a panel for a picture). */
  function picChange(i){
    var a=((pres.slides[cur]||{}).annots||[])[i];
    if(!picCanChange(a)) return;
    ensureSids();
    imgPickComputer(a.oid);
  }
  /* (one drawn from Mermaid text or by a film is changed there) */
  function picCanChange(a){return !!a&&a.k==='image'&&!a.mmd&&!a.film;}
  function picChanging(ask,s){
    var a=ask&&ask.oid&&(s.annots||[]).filter(function(x){
      return x&&x.oid===ask.oid;})[0];
    if(!picCanChange(a)) return null;
    var at=anchorPos(a,a.w,a.h),cut=a.crop&&a.crop.shape;
    /* its caption goes along with it */
    var l=s===pres.slides[cur]&&stage.querySelector('.annot-layer');
    if(l) ask.hold=capHold(l,s,s.annots.indexOf(a));
    a.x=at.x;a.y=at.y;
    ['anch','crop','win','stretch','alt','dec','fkey','fname','okey','pf',
      'kp','psrc','ppath'].forEach(function(k){delete a[k];});
    if(cut) a.crop={shape:cut};
    a.want='picture';
    return a;
  }
  /* `ask`: where it was asked for (placeAsk), else the slide on screen.
     Returns the picture placed, null with nowhere to put it. */
  function placeImage(src,ar,link,full,ask){
    var s=placeSlide(ask); if(!s) return null;
    var here=s===pres.slides[cur],pg=pageOf(s).mm;
    var l=here?stage.querySelector('.annot-layer'):null;
    var lr=l?l.getBoundingClientRect():null;
    /* Into a frame, when one asked for this picture: an object frame
       waiting on a source is filled in place and keeps its rect, rather
       than the picture landing centred at a size of its own. objInto is
       cleared by takeObjInto either way. */
    var into=ask?picChanging(ask,s)||placeFrame(ask,s):takeObjInto();
    if(!into&&!(link&&link.kp)){
      into=panelWaiting('picture',s);
      /* the picture's own shape, as large as the panel holds */
      if(into&&!into.want) into.want='picture';
    }
    if(into){
      frameTake(into,src,ar,s);
      if(link&&link.key){into.fkey=link.key;into.fname=link.name||'';}
      /* a picture from the project's files remembers which */
      if(link&&link.pf){into.pf=link.pf;delete into.fkey;delete into.okey;}
      if(link&&link.kp){into.kp=link.kp;into.fname=link.name||'';}
      /* the label given before it was placed comes with it */
      if(link&&link.pf&&typeof refPfLabelTake==='function') refPfLabelTake(into);
      placeSource(into,link);
      if(full&&full!==src) keepOriginal(into,full);
      if(ask&&ask.hold&&here) capsFollow(l,s,[ask.hold]);
      markDirty();
      if(!here){renderFilm();return into;}
      setTool('select');
      if(l){renderAnnots(l,s);
        selectAnnot(l,(s.annots||[]).indexOf(into));}
      return into;
    }
    var w=40,h=32;
    if(ar){
      var fit=newPicSize(ar,lr&&lr.height?lr.width/lr.height:pg[0]/pg[1]);
      w=fit.w;h=fit.h;
    }
    s.annots=s.annots||[];
    var at=!here?{x:50-w/2,y:Math.max(2,50-h/2),w:w,h:h}
      :dropTake(w,h)||roomSpot(w,h);
    var img={k:'image',x:at.x,y:at.y,w:at.w,h:at.h,src:src};
    /* the link, when the browser gave us a real handle to keep */
    if(link&&link.key){img.fkey=link.key;img.fname=link.name||'';}
    if(link&&link.pf) img.pf=link.pf;
    if(link&&link.kp){img.kp=link.kp;img.fname=link.name||'';}
    /* the label given before it was placed comes with it */
    if(link&&link.pf&&typeof refPfLabelTake==='function') refPfLabelTake(img);
    placeSource(img,link);
    s.annots.push(img);
    /* only when it really is bigger: otherwise the display copy is the
       original and a second copy of it would be pure waste */
    if(full&&full!==src) keepOriginal(img,full);
    if(here){setTool('select');dropIn(at,s,img);}
    else {markDirty();renderFilm();}
    picSmallNew(img,s);
    return img;
  }
  /* the address a picture was read from, on it before the undo step */
  function placeSource(a,link){
    if(!link||!link.psrc) return;
    a.psrc=link.psrc;
    if(link.ppath) a.ppath=link.ppath;
    if(link.name) a.fname=link.name;
  }
  /* ---- The frames pane ----
     A flip book is a little deck inside a slide, so its frames are listed
     and reordered like the slide strip: one row each, with move,
     duplicate and remove buttons, and a click to go to it. */
  var flipPaneIdx=-1,flipDrag=-1; /* pane item, and page being dragged */
  /* the selected items as indexes, the same rule fmtApply follows: the
     whole multi-selection when there is one, else the primary. Tying six
     labels to one figure has to be one gesture, not six. */
  function selIdxs(){
    var m=selSet.filter(function(i){return typeof i==='number';});
    if(m.length) return m;
    return (typeof selAnnot==='number')?[selAnnot]:[];
  }
  function flipPaneItem(){
    var s=pres.slides[cur];
    var a=s&&(s.annots||[])[flipPaneIdx];
    return (a&&a.k==='flip')?a:null;
  }
  /* the name a frame goes by: yours, else the card's own title, else its
     number. A bound caption has to be able to say which figure it belongs
     to, and "Frame 3" is no help when there are nine of them. */
  function frameLabel(f,i){
    if(!f) return 'Frame '+(i+1);
    if(f.label) return f.label;
    if(f.own) return 'Page '+(i+1)+', its own object';
    if(f.ref){
      var it=resolveRef(f.ref);
      if(it&&it.title) return it.title;
      return 'Figure '+(i+1)+' (notebook closed)';
    }
    return 'Picture '+(i+1);
  }
  function showFlipPane(on,idx){
    var p=$('#flippane'); if(!p) return;
    if(on){
      if(typeof idx==='number') flipPaneIdx=idx;
      /* paneShow un-hides before renderFlipPane runs: it bails on a
         hidden pane (it is called from showFmt on every canvas click
         and must not rebuild a list nobody is looking at) */
      paneShow('flippane');
      renderFlipPane();
    } else paneHide('flippane');
  }
  /* The picture a page shows, for its card in the pane: the page's own
     picture, the object a page taken out of the book became, or a
     notebook figure's drawn picture. '' when there is none to show. */
  function flipPageSrc(s,a,f,i){
    if(!f) return '';
    if(typeof projRefFix==='function') projRefFix(f);
    if(f.src) return f.src;
    if(f.own){var o=flipOwnObj(s,a,i);return (o&&o.k==='image'&&o.src)||'';}
    if(f.ref){
      var nd=framePart(f.ref,f.part);
      var im=nd&&nd.querySelector?nd.querySelector('img'):null;
      return (im&&im.src)||'';
    }
    return '';
  }
  /* the name a page takes from its file: the file's own name, without the
     folder or the extension */
  function flipNameOf(n){
    return String(n||'').replace(/^.*[\\/]/,'').replace(/\.[a-z0-9]{1,5}$/i,'')
      .trim().slice(0,80);
  }
  function renderFlipPane(){
    var p=$('#flippane'); if(!p||p.hidden) return;
    var list=$('#flippane-list'),ttl=$('#flippane-t'),adds=$('#fp-adds');
    var a=flipPaneItem();
    if(!a){
      if(ttl) ttl.textContent='Configure pages';
      if(adds) adds.hidden=true;
      if(list) list.innerHTML='<div class="selpane-empty">Select a flip '
        +'book on the slide to see its pages.</div>';
      var tie0=$('#fp-tie'); if(tie0) tie0.hidden=true;
      var op0=$('#fp-opt'); if(op0) op0.hidden=true;
      return;
    }
    if(adds) adds.hidden=false;
    var s=pres.slides[cur],fr=flipFrames(a);
    if(ttl) ttl.textContent='Configure pages';
    /* how it steps is this book's own property, so the chooser follows
       the pane's item rather than showing the last thing you picked */
    var op=$('#fp-opt'); if(op) op.hidden=fr.length<2;
    var how=a.fside?'side':a.fbtn?'btn':'';
    $$('#fp-nav [data-nav]').forEach(function(b){
      b.setAttribute('aria-pressed',b.dataset.nav===how?'true':'false');});
    list.innerHTML='';
    if(!fr.length){
      list.innerHTML='<div class="selpane-empty">No pages yet.';
    }
    fr.forEach(function(f,i){
      var row=document.createElement('div');
      row.className='fp-row'+(i===(a.at||0)?' current':'')
        +(f&&f.own?' own':'');
      row.draggable=true;
      row.dataset.frame=String(i);
      row.title='Click to show this page. Drag it to change the order';
      var pic=document.createElement('span');
      pic.className='fp-pic';
      var src=flipPageSrc(s,a,f,i);
      if(src){
        var im=document.createElement('img');
        im.alt='';im.draggable=false;im.src=src;
        pic.appendChild(im);
      } else pic.innerHTML=bic(f&&f.ref?'cellcard':'image');
      var n=document.createElement('span');
      n.className='fp-n';n.textContent=String(i+1);
      pic.appendChild(n);
      row.appendChild(pic);
      var meta=document.createElement('span');
      meta.className='fp-meta';
      var t=document.createElement('input');
      t.className='fp-t';t.type='text';
      t.value=f.label||'';
      t.placeholder=(f&&f.own)?('Picture '+(i+1)):frameLabel(f,i);
      t.title='This page\u2019s name';
      t.setAttribute('aria-label','Name of page '+(i+1));
      t.addEventListener('keydown',function(e){
        keysHeld(e);
        if(e.key==='Enter'||fileKey(e)) t.blur();});
      /* committed on blur, not per keystroke: renaming rebuilds this
         list, and rebuilding it under the caret loses focus */
      t.addEventListener('blur',function(){
        var v=t.value.trim();
        if(v===(f.label||'')) return;
        if(v) f.label=v; else delete f.label;
        markDirty();renderFlipPane();});
      meta.appendChild(t);
      if(f&&f.own) meta.appendChild(pfEl('span','fp-note',
        'Sized on its own on the slide'));
      var acts=document.createElement('span');
      acts.className='fp-acts';
      function act(html,tip,fn,cls){
        var b=document.createElement('button');
        b.type='button';b.className='dbtn fp-act'+(cls?' '+cls:'');
        b.innerHTML=html;b.title=tip;
        b.addEventListener('click',function(ev){ev.stopPropagation();fn();});
        acts.appendChild(b);
      }
      if(f&&f.own)
        act(bic('link')+' Back in book','Give this page the size of the others',function(){flipRelink(a,i);},
          'fp-own');
      else if(f&&(f.src||f.ref))
        act(bic('width')+' Resize page','Give this page a size of its own',
          function(){flipUnlink(a,i);},'fp-own');
      act(bic('trash')+' Remove','',
        function(){flipDrop(i);},'fp-rm');
      meta.appendChild(acts);
      row.appendChild(meta);
      row.addEventListener('click',function(e){
        if(e.target.closest&&e.target.closest('input,button')) return;
        a.at=i;markDirty(true);renderSlide();renderFlipPane();});
      row.addEventListener('dragstart',function(e){
        if(e.target&&e.target.closest&&e.target.closest('input,button')){
          e.preventDefault();return;
        }
        flipDrag=i;row.classList.add('dragging');
        if(e.dataTransfer){e.dataTransfer.effectAllowed='move';
          e.dataTransfer.setData('text/plain',String(i));}
      });
      row.addEventListener('dragover',function(e){
        if(flipDrag<0) return;
        e.preventDefault();
        var r=row.getBoundingClientRect(),after=e.clientY>(r.top+r.bottom)/2;
        row.classList.toggle('drop-before',!after);
        row.classList.toggle('drop-after',after);
      });
      row.addEventListener('dragleave',function(){
        row.classList.remove('drop-before','drop-after');});
      row.addEventListener('drop',function(e){
        if(flipDrag<0) return;
        e.preventDefault();e.stopPropagation();
        var r=row.getBoundingClientRect(),slot=i
          +(e.clientY>(r.top+r.bottom)/2?1:0),from=flipDrag;
        flipDrag=-1;flipMoveTo(from,slot);
      });
      row.addEventListener('dragend',function(){
        flipDrag=-1;
        $$('.fp-row',list).forEach(function(x){
          x.classList.remove('dragging','drop-before','drop-after');});
      });
      list.appendChild(row);
    });
    renderTiePanel(a);
  }
  /* moving a frame must carry its bindings with it, or captions tied to
     figure 4 silently start belonging to whatever slid into slot 4 */
  function flipRemap(a,map){
    var s=pres.slides[cur];
    (s.annots||[]).forEach(function(x){
      if(!x||x.fb!==a.fid) return;
      var to=map[x.fbf||0];
      if(to==null) delete x.fb, delete x.fbf, delete x.fbm;
      else x.fbf=to;
    });
  }
  function flipMove(i,d){
    var a=flipPaneItem(); if(!a) return;
    var fr=flipFrames(a).slice(),j=i+d;
    if(j<0||j>=fr.length) return;
    var t=fr[i];fr[i]=fr[j];fr[j]=t;
    a.frames=fr;
    var map={};fr.forEach(function(_,k){map[k]=k;});
    map[i]=j;map[j]=i;
    flipRemap(a,map);
    if((a.at||0)===i) a.at=j; else if((a.at||0)===j) a.at=i;
    markDirty();renderSlide();renderFlipPane();
  }
  /* A drop names an insertion slot, including the two ends. Tags carry
     each old index through the reorder so every page binding follows the
     page rather than silently attaching itself to its former position. */
  function flipMoveTo(from,slot){
    var a=flipPaneItem(); if(!a) return;
    var tagged=flipFrames(a).map(function(f,i){return {f:f,old:i};});
    if(from<0||from>=tagged.length) return;
    var take=tagged.splice(from,1)[0];
    if(slot>from) slot--;
    slot=Math.max(0,Math.min(tagged.length,slot));
    tagged.splice(slot,0,take);
    if(slot===from) return;
    var map={};tagged.forEach(function(o,i){map[o.old]=i;});
    a.frames=tagged.map(function(o){return o.f;});
    flipRemap(a,map);a.at=map[a.at||0];
    markDirty();renderSlide();renderFlipPane();
  }
  function flipDrop(i){
    var a=flipPaneItem(); if(!a) return;
    var fr=flipFrames(a).slice();
    if(i<0||i>=fr.length) return;
    fr.splice(i,1);
    a.frames=fr;
    /* a caption tied to the frame that just went loses its binding rather
       than pointing at a stranger — and it stays visible, because an item
       that silently disappears forever is the worst thing here */
    var map={};
    for(var k=0;k<=fr.length;k++) map[k]=(k<i)?k:(k===i?null:k-1);
    flipRemap(a,map);
    a.at=Math.max(0,Math.min(fr.length-1,a.at||0));
    markDirty();renderSlide();renderFlipPane();
  }
  /* ---- The book's box hugs its pictures ----
     The box is one size for every page (a caption tied to it must not
     move as the pages turn), but no bigger than its pictures need: its
     shape is kept between the narrowest and the widest picture's, so the
     outline sits on the picture rather than around empty space. Measured
     once per picture; the box only ever shrinks, about its centre. */
  var flipNat={};   /* picture -> width/height, 0 while loading, -1 unknown */
  function flipNatAR(src,then){
    var k=src.length+':'+src.slice(-48);
    if(flipNat[k]!=null) return flipNat[k];
    flipNat[k]=0;
    var im=new Image();
    im.onload=function(){
      flipNat[k]=(im.naturalWidth&&im.naturalHeight)
        ?im.naturalWidth/im.naturalHeight:-1;
      then();
    };
    im.onerror=function(){flipNat[k]=-1;};
    im.src=src;
    return 0;
  }
  /* A notebook figure that is one picture is a page as a picture is:
     drawn fitted to the box, which hugs it. The picture's address, or ''
     for a figure of another kind (several plots, a table, an interactive
     one), which is drawn as the notebook draws it. */
  function flipFigPic(f){
    if(!f||!f.ref||f.src||f.own) return '';
    var nd=framePart(f.ref,f.part);
    if(!nd||!nd.querySelector||nd.querySelector('.figpager')) return '';
    var ims=$$('.figframe img',nd);
    return (ims.length===1&&ims[0].getAttribute('src'))||'';
  }
  /* true when the box was changed */
  function flipHug(s,a){
    /* (one resized freely keeps the shape it was given: a.stretch) */
    if(!a||a.rot||a.stretch||a.lock) return false;
    var ars=[],wait=false;
    flipFrames(a).forEach(function(f){
      var src=f&&(f.src||flipFigPic(f));
      if(!src) return;
      var r=flipNatAR(src,function(){
        if(mode==='edit'&&pres.slides[cur]===s&&flipHug(s,a)){
          markDirty(true);renderSlide();}
      });
      if(r===0) wait=true; else if(r>0) ars.push(r);
    });
    if(wait||!ars.length) return false;
    var lo=Math.min.apply(null,ars),hi=Math.max.apply(null,ars);
    var pg=pageOf(s),pw=pg.mm[0],ph=pg.mm[1];
    var bw=(a.w||40)*pw/100,bh=(a.h||32)*ph/100,ar=bw/bh;
    /* a link holding the box's height or width keeps that side */
    var held={};
    (a.lnk||[]).forEach(function(l){if(l&&l.k) held[l.k]=1;});
    var fw=bw,fh=bh;
    if(ar>hi*1.01&&!held.w&&!held.x) fw=bh*hi;
    else if(ar<lo/1.01&&!held.h&&!held.y) fh=bw/lo;
    else return false;
    function r2(v){return Math.round(v*100)/100;}
    var was=[a.x,a.y,a.w,a.h];
    a.x=r2((a.x||0)+(bw-fw)/2/pw*100);a.y=r2((a.y||0)+(bh-fh)/2/ph*100);
    a.w=r2(fw/pw*100);a.h=r2(fh/ph*100);
    histAdoptBox(a,was);
    return true;
  }
  /* ---- A page as its own object ----
     A book's pages share one box. A page that needs its own place is
     taken out of the box and tied to it: the picture (or notebook
     figure) becomes an ordinary object on the slide, shown with this page
     only (a.fb/a.fbf, the tie captions use). The page stays in the book
     as a blank leaf ({own:1}), so the book's click stops, numbering and
     other ties are unchanged. "Back in book" reverses it. */
  function flipOwnObj(s,a,i){
    var hit=null;
    ((s&&s.annots)||[]).forEach(function(x){
      if(hit||!x||!a.fid||x.fb!==a.fid||(x.fbf|0)!==i) return;
      if(x.k==='image'||x.k==='cell') hit=x;
    });
    return hit;
  }
  /* a page's picture between the book and an object of its own, with its
     original and the project's file it is */
  function flipPicTake(to,from){
    ['src','okey','pf'].forEach(function(k){
      if(from[k]) to[k]=from[k];});
  }
  function flipUnlink(a,i){
    var s=pres.slides[cur]; if(!s||!a) return null;
    var fr=flipFrames(a).slice(),f=fr[i];
    if(!f||f.own) return null;
    if(!a.fid) a.fid=flipId();
    var o={x:a.x,y:a.y,w:a.w||40,h:a.h||32,fb:a.fid,fbf:i,fbm:'only'};
    if(f.src){o.k='image';flipPicTake(o,f);}
    else if(f.ref){
      o.k='cell';o.ref=f.ref;
      if(f.part) o.part=f.part;
      if(f.nbpath) o.nbpath=f.nbpath;
      if(f.lockver) o.lockver=deep(f.lockver);
      if(a.ts) o.ts=a.ts;
    } else return null;
    if(a.op!=null) o.op=a.op;
    if(a.rot) o.rot=a.rot;
    var leaf={own:1};
    if(f.label) leaf.label=f.label;
    fr[i]=leaf;a.frames=fr;a.at=i;
    s.annots=s.annots||[];
    s.annots.push(o);
    var idx=s.annots.length-1;
    markDirty();
    /* the picture's own shape: the frame was letterboxed into the
       book's box, so the object takes the box the picture filled */
    if(o.k==='image') fitObjToPicture(o,s);
    renderSlide();renderFlipPane();
    var l=stage.querySelector('.annot-layer');
    if(l) selectAnnot(l,idx);
    return idx;
  }
  function fitObjToPicture(o,s){
    if(!o||!o.src) return;
    var im=new Image();
    im.onload=function(){
      var nw=im.naturalWidth,nh=im.naturalHeight;
      if(!nw||!nh||(s.annots||[]).indexOf(o)<0) return;
      var pg=pageOf(),pw=pg.mm[0],ph=pg.mm[1];
      var bw=o.w*pw/100,bh=o.h*ph/100,ar=nw/nh;   /* the box, in mm */
      var fw=bw,fh=bh;
      if(bw/bh>ar) fw=bh*ar; else fh=bw/ar;
      o.x=Math.round((o.x+(bw-fw)/2/pw*100)*100)/100;
      o.y=Math.round((o.y+(bh-fh)/2/ph*100)*100)/100;
      o.w=Math.round(fw/pw*100*100)/100;
      o.h=Math.round(fh/ph*100*100)/100;
      markDirty(true);renderSlide();
    };
    im.src=o.src;
  }
  function flipRelink(a,i){
    var s=pres.slides[cur]; if(!s||!a) return false;
    var fr=flipFrames(a).slice(),f=fr[i];
    if(!f||!f.own) return false;
    var o=flipOwnObj(s,a,i);
    if(!o){toast('Its object is no longer on this slide');return false;}
    var back={};
    if(o.k==='image') flipPicTake(back,o);
    else {
      back.ref=o.ref;
      if(o.part) back.part=o.part;
      if(o.nbpath) back.nbpath=o.nbpath;
      if(o.lockver) back.lockver=deep(o.lockver);
    }
    if(f.label) back.label=f.label;
    fr[i]=back;a.frames=fr;a.at=i;
    var at=s.annots.indexOf(o);
    if(at>=0){
      var was=s.annots.slice(),ends=tiedEnds(s);
      s.annots.splice(at,1);retieAfter(s,was,ends);
    }
    markDirty();renderSlide();renderFlipPane();
    var l=stage.querySelector('.annot-layer');
    var bi=s.annots.indexOf(a);
    if(l&&bi>=0) selectAnnot(l,bi);
    return true;
  }
  /* ---- Tying an item to a figure ----
     Lives in the frames pane because it needs the frame list to be
     visible. Acts on the whole selection, so several labels can be tied
     to one figure at once. */
  function tieSel(a,frame,mode){
    var s=pres.slides[cur],hits=selIdxs();
    var n=0;
    hits.forEach(function(i){
      var x=(s.annots||[])[i];
      if(!x||x.k==='flip') return;    /* a flip book cannot bind to itself */
      if(frame==null){delete x.fb;delete x.fbf;delete x.fbm;}
      else {x.fb=a.fid;x.fbf=frame;x.fbm=mode||'only';}
      n++;
    });
    if(n){markDirty();renderSlide();renderFlipPane();}
    return n;
  }
  function renderTiePanel(a){
    var host=$('#fp-tie'); if(!host) return;
    var s=pres.slides[cur],hits=selIdxs().filter(function(i){
      var x=(s.annots||[])[i];return x&&x.k!=='flip';});
    host.innerHTML='';
    if(!flipFrames(a).length){
      host.hidden=true;
      return;
    }
    /* When nothing is selected the pane says what this is for, so it can
       be found. */
    var head=document.createElement('div');
    head.className='fp-tiehead';
    head.textContent='Show with a page';
    host.appendChild(head);
    if(!hits.length){
      host.hidden=false;
      var hint=document.createElement('div');
      hint.className='fp-tielab';
      hint.textContent='Select a caption on the slide, then pick its page here.';
      host.appendChild(hint);
      return;
    }
    host.hidden=false;
    var lab=document.createElement('div');
    lab.className='fp-tielab';
    lab.textContent=hits.length===1
      ?('“'+annotLabel((s.annots||[])[hits[0]]).slice(0,28)+'” shows on')
      :('These '+hits.length+' objects show on');
    host.appendChild(lab);
    var cur0=(s.annots||[])[hits[0]]||{};
    var sel=document.createElement('select');
    sel.className='fp-tiesel';
    var o0=document.createElement('option');
    o0.value='';o0.textContent='Every page';
    sel.appendChild(o0);
    flipFrames(a).forEach(function(f,i){
      var o=document.createElement('option');
      o.value=String(i);o.textContent='Page '+(i+1)+': '+frameLabel(f,i);
      sel.appendChild(o);
    });
    sel.value=(cur0.fb===a.fid&&cur0.fbf!=null)?String(cur0.fbf):'';
    host.appendChild(sel);
    var mode=document.createElement('select');
    mode.className='fp-tiesel';
    FLIP_MODES.forEach(function(m){
      var o=document.createElement('option');
      o.value=m[0];o.textContent=m[1];
      mode.appendChild(o);
    });
    mode.value=cur0.fbm||'only';
    mode.disabled=sel.value==='';
    host.appendChild(mode);
    function commit(){
      mode.disabled=sel.value==='';
      tieSel(a,sel.value===''?null:+sel.value,mode.value);
    }
    sel.addEventListener('change',commit);
    mode.addEventListener('change',commit);
  }
  /* ---- Flip book buttons ----
     What can be done to a book's contents is shown as four buttons, not
     a menu: Figures (a notebook route), Pictures, Pages, and the page
     shown as its own object or back in the book. The pane keeps its own
     two buttons. */
  function flipSelIdx(){
    var s=pres.slides[cur],idx=null;
    selIdxs().forEach(function(i){
      var x=(s&&s.annots||[])[i];
      if(idx===null&&x&&x.k==='flip') idx=i;});
    return idx;
  }
  /* How a flip book steps: arrows (''), one button per page ('btn') or
     clicks on the picture's sides ('side'). One setter, so the book never
     carries both fbtn and fside. */
  function flipNavSet(a,how){
    delete a.fbtn;delete a.fside;
    if(how==='btn') a.fbtn=1;
    else if(how==='side') a.fside=1;
  }
  (function(){
    function door(id,fn){
      var b=$(id);
      if(b) b.addEventListener('click',function(e){
        e.stopPropagation();
        var idx=flipSelIdx();
        if(idx===null) return;
        fn(idx);
      });
    }
    door('#fmt-figures',function(idx){startPick(idx,true);});
    door('#fmt-flip-imgs',function(idx){
      flipPaneIdx=idx;
      var fi=$('#fp-img-file');
      if(fi){fi.value='';fi.click();}
    });
    door('#fmt-flip-proj',function(idx){picIntoFlip(idx);});
    door('#fmt-flip-pages',function(idx){showFlipPane(true,idx);});
    /* the page showing, as its own object (unlink this frame) */
    door('#fmt-flip-own',function(idx){
      var bk=(pres.slides[cur].annots||[])[idx];
      var pgAt=bk?(bk.at||0):0,pgF=bk?flipFrames(bk)[pgAt]:null;
      if(!pgF) return;
      if(pgF.own) flipRelink(bk,pgAt); else flipUnlink(bk,pgAt);
      showFmt();
    });
    var cl=$('#flippane-close');
    if(cl) cl.addEventListener('click',function(){showFlipPane(false);});
    $$('#fp-nav [data-nav]').forEach(function(b){
      b.addEventListener('click',function(){
      var a=flipPaneItem(); if(!a) return;
      flipNavSet(a,b.dataset.nav);
      markDirty();renderSlide();renderFlipPane();
    });
    });
    var ac=$('#fp-add-cells');
    if(ac) ac.addEventListener('click',function(){
      if(flipPaneItem()) startPick(flipPaneIdx,true);});
    var ai=$('#fp-add-img'),fi=$('#fp-img-file');
    if(ai&&fi) ai.addEventListener('click',function(){
      if(!flipPaneItem()) return;
      fi.value='';fi.click();});
    var ap=$('#fp-add-proj');
    if(ap) ap.addEventListener('click',function(){
      if(flipPaneItem()) picIntoFlip(flipPaneIdx);});
    /* picture files dropped on the list are pages, in the order given */
    var fl=$('#flippane-list');
    function filesOf(e){
      var dt=e.dataTransfer;
      return dt?Array.prototype.slice.call(dt.files||[]).filter(function(f){
        return /^image\//.test(f.type||'');}):[];
    }
    if(fl){
      fl.addEventListener('dragover',function(e){
        if(flipDrag>=0||!flipPaneItem()) return;
        var dt=e.dataTransfer,types=dt?Array.prototype.slice.call(dt.types||[]):[];
        if(types.indexOf('Files')<0) return;
        e.preventDefault();fl.classList.add('fp-dropping');
      });
      fl.addEventListener('dragleave',function(e){
        if(!fl.contains(e.relatedTarget)) fl.classList.remove('fp-dropping');});
      fl.addEventListener('drop',function(e){
        fl.classList.remove('fp-dropping');
        var a=flipPaneItem(),files=filesOf(e);
        if(flipDrag>=0||!a||!files.length) return;
        e.preventDefault();e.stopPropagation();
        flipAddFiles(a,files,function(n){
          toast(n+' picture'+(n===1?'':'s')+' added as pages');});
      });
    }
    /* several pictures at once, in the order the browser hands them over —
       adding twelve frames one file dialog at a time is how a feature
       goes unused */
    if(fi) fi.addEventListener('change',function(){
      var a=flipPaneItem(),files=this.files;
      if(!a||!files||!files.length) return;
      flipAddFiles(a,Array.prototype.slice.call(files));
    });
  })();
  /* Files become pages. The file input and the paste handler
     (30-format-bar.js) both land here, so a picture arrives in a flip
     book the same way either way. `done2`, if given, is called with the
     number of pages made once the last file has been read. */
  function flipAddFiles(a,list,done2){
    var got=[],done=0;
    if(!a||!list||!list.length) return;
    list.forEach(function(f,i){
      var rd=new FileReader();
      rd.onload=function(){
        var probe=new Image();
        probe.onload=function(){
          var small=shrinkImage(probe,rd.result);
          got[i]={src:small};
          var nm=flipNameOf(f&&f.name);
          if(nm) got[i].label=nm;
          /* placeImage keeps the original aside, and so must this route.
             A frame is not an annot, so it carries its own okey and
             useOriginals walks frames. */
          if(rd.result&&rd.result!==small)
            keepOriginal(got[i],rd.result);
          fin();};
        probe.onerror=function(){
          got[i]={src:rd.result};
          var nm=flipNameOf(f&&f.name);
          if(nm) got[i].label=nm;
          fin();};
        probe.src=rd.result;
      };
      rd.onerror=function(){got[i]=null;fin();};
      rd.readAsDataURL(f);
    });
    function fin(){
      if(++done<list.length) return;
      a.frames=flipFrames(a).slice();
      var n=0;
      got.forEach(function(g){if(g){a.frames.push(g);n++;}});
      a.at=a.frames.length-1;
      /* One history entry for the whole batch */
      markDirty();renderSlide();renderFlipPane();
      if(done2) done2(n);
    }
  }
  /* ---- What goes in an object frame ----
     An empty frame is a hole of known size and position; this menu fills
     it. Every row lands in that frame rather than placing something
     centred on the slide. */
  var objInto=-1;      /* the frame the next placeImage should fill */
  function takeObjInto(){
    var i=objInto; objInto=-1;
    var s=pres.slides[cur];
    var a=s&&(s.annots||[])[i];
    return (a&&a.k==='cell'&&!a.ref)?a:null;
  }
  /* The empty panel something new goes into when no frame asked for it:
     the one selected, or else the first of the slide's layout that has
     room for `kind`. A brand kit's logo is not put in one. */
  function panelWaiting(kind,sl){
    var s=sl||pres.slides[cur],an=(s&&s.annots)||[];
    function ok(a){return !!a&&a.k==='cell'&&!a.ref&&!a.hide;}
    var on=s===pres.slides[cur]&&typeof selAnnot==='number'?an[selAnnot]:null;
    if(ok(on)) return on;
    return an.filter(function(a){
      return ok(a)&&a.slot&&(!a.want||a.want===kind);})[0]||null;
  }
  /* what an object that takes an empty panel's place has from it: its slot,
     its turn, its place in the order, how it moves, its caption, its group
     and what it is linked to */
  function panelInto(n,p){
    ['slot','rot','anim','out','outfx','focus','motion','mo','paths','lid',
      'lnk','oid','zk','cap','grp']
      .forEach(function(k){if(p[k]!=null) n[k]=p[k];});
  }
  /* Aim the next picture at an empty frame: frame `a` again after a wait
     (a project file being written; found by itself, as its index may have
     moved), or else the selected frame, so a picture pasted while an empty
     frame is selected fills it, as a pasted figure does. */
  function aimAtFrame(a){
    var s=pres.slides[cur],an=(s&&s.annots)||[];
    var i=a?an.indexOf(a):(objInto<0&&typeof selAnnot==='number'?selAnnot:-1);
    var f=an[i];
    if(f&&f.k==='cell'&&!f.ref) objInto=i;
  }
  function openObjSrc(btn,idx){
    var m=$('#obj-src-menu');
    if(!m){
      m=document.createElement('div');
      /* vw-menu, or the rows tile: a bare .sh-menu is the shape
         gallery's three-column grid, which is why every worded menu in
         this file names the class that makes it a column */
      m.className='sh-menu vw-menu obj-src-menu';m.id='obj-src-menu';
      overlayHide(m);
      ((typeof deckEl!=='undefined'&&deckEl)||document.body).appendChild(m);
    }
    m.innerHTML='';
    menuHead(m,'fill this panel');
    /* the icons are written out as literal bic() calls rather than
       looked up from a key in the row: the icon contract test reads this
       source, and artwork reached through a loop variable looks to it
       like artwork nobody consumes */
    var srcRows=[[bic('text'),'Words',
      'A text box the size of this panel',
      function(){objInto=-1;slotMake(idx,'text');}],
     [bic('table'),'A table',
      'A three by three table the size of this panel',
      function(){objInto=-1;slotMake(idx,'table');}],
     [bic('graph'),'A chart',
      'A bar chart the size of this panel',
      function(){objInto=-1;slotMake(idx,'chart');}],
     [bic('cellcard'),'A figure from a notebook',
      'Any figure, table or note in an open notebook',
      function(){
        objInto=-1;
        /* with no notebook open there is nothing to pick from, so asking
           for a figure opens a notebook */
        if(!(APP.order&&APP.order.length)){
          var tb=$('#tab-open');
          if(tb){toast('Open a notebook to pick a figure from');tb.click();
            return;}
        }
        startPick(idx);}],
     [bic('image'),'A picture from this computer',
      'Choose a picture file',
      function(){objInto=idx;var b=$('#et-image'); if(b) b.click();}],
     [bic('paste'),'A picture on the clipboard',
      'Paste a screenshot or a copied picture',
      function(){objInto=idx;pasteObjImage();}],
     [bic('link'),'Picture from a path or web address',
      '',
      function(){
        askText({title:'Picture from an address',
          label:picCanEmbed()?'Path on this computer, or web address'
            :'Web address',value:'',ok:'Place picture',
          placeholder:picCanEmbed()?'C:\\figures\\map.png or https://'
            :'https://'},function(p){
        if(!p||!p.trim()) return;
        objInto=idx;placeFromAddress(p.trim());
        });}]
    ];
    /* a slot made for a picture offers pictures first */
    var fr=(pres.slides[cur]&&(pres.slides[cur].annots||[])[idx])||{};
    if(fr.want&&fr.want!=='table'&&fr.want!=='chart')
      srcRows=srcRows.slice(4).concat(srcRows.slice(0,4));
    /* a page without the app has no paths to read */
    if(!picCanEmbed()) srcRows.forEach(function(r){
      if(r[1]==='A picture by its path or web address')
        r[1]='A picture from a web address';});
    srcRows.forEach(function(r){
      var b=document.createElement('button');
      b.className='dbtn vw-opt';
      b.title=r[2];
      b.innerHTML=r[0]+' '+r[1];
      b.addEventListener('click',function(e){
        e.stopPropagation();overlayHide(m);r[3]();});
      m.appendChild(b);
    });
    overlayShow(btn,m);
    floatMenu(btn,m);
  }
  /* Ctrl+V already puts a clipboard image on the slide; this is the same
     road with a destination. navigator.clipboard.read is the only way to
     pull rather than wait for a paste event, and it is permissioned and
     missing on some engines -- so it says what to do instead rather than
     failing silently. */
  function pasteObjImage(){
    function giveUp(){
      objInto=-1;
      toast('Click the frame and press Ctrl+V');
    }
    if(!navigator.clipboard||!navigator.clipboard.read){giveUp();return;}
    navigator.clipboard.read().then(function(items){
      for(var i=0;i<items.length;i++){
        var ts=items[i].types||[];
        for(var j=0;j<ts.length;j++){
          if(ts[j].indexOf('image/')===0)
            return items[i].getType(ts[j]).then(function(b){
              if(!pasteImageFile(b)) giveUp();});
        }
      }
      giveUp();
    }).catch(giveUp);
  }
  var etImage=$('#et-image'),imgFile=$('#img-file');
  if(etImage&&imgFile) etImage.addEventListener('click',function(e){
    /* a frame asked for a picture from this computer (openObjSrc): the
       file picker, straight */
    if(objInto>=0){imgPickComputer();return;}
    /* From computer, From notebook, From web, From files: a small pop-up
       under the button (45b-insert-picture.js) */
    if(e) e.stopPropagation();
    picSrcOpen(etImage);
  });
  /* A picture from this computer, kept in the presentation. The frame that
     asked, if one did, is noted first, so a file window closed with Cancel
     leaves none waiting. `oid`: the picture it takes the place of. */
  var imgAsk=null;
  function imgPickComputer(oid){
    if(!imgFile) return;
    var ask=imgAsk=placeAsk();
    if(typeof oid==='string') ask.oid=oid;
    /* showOpenFilePicker returns a handle, which lets the picture be
       re-read from disk later; the <input> only gives the bytes. It is
       tried first, and the input is the fallback. */
    if(!window.showOpenFilePicker){imgFile.value='';imgFile.click();return;}
    window.showOpenFilePicker({multiple:false,types:[{
      description:'Images',
      accept:{'image/*':['.png','.jpg','.jpeg','.gif','.webp','.svg',
        '.bmp','.avif']}}]})
      .then(function(picks){
        var h=picks&&picks[0]; if(!h) return;
        var key=newFileKey();
        return idbPut(key,h).catch(function(){return null;})
          .then(function(){return h.getFile();})
          .then(function(f){
            return readAsDataURL(f).then(function(src){
              var probe=new Image();
              probe.onload=function(){
                placeSaid(ask,placeImage(shrinkImage(probe,src,IMG_VIEW_EDGE),
                  (probe.naturalHeight||3)/(probe.naturalWidth||4),
                  {key:key,name:h.name||f.name||''},src,ask),'The picture');};
              probe.onerror=function(){
                placeImage(src,0,{key:key,name:h.name||''},null,ask);};
              probe.src=src;
            });
          });
      }).catch(function(e){
        if(e&&e.name==='AbortError') return;   /* Cancel */
        toast('Could not read the picture: '+((e&&e.message)||e),7000);
      });
  }
  if(imgFile) imgFile.addEventListener('change',function(){
    var f=this.files&&this.files[0],ask=imgAsk; imgAsk=null;
    if(!f) return;
    var rd=new FileReader();
    rd.onload=function(){
      var src=rd.result;
      var probe=new Image();
      probe.onload=function(){
        placeSaid(ask||placeAsk(),placeImage(
          shrinkImage(probe,src,IMG_VIEW_EDGE),
          (probe.naturalHeight||3)/(probe.naturalWidth||4),null,src,ask),
          'The picture');};
      probe.onerror=function(){placeImage(src,0,null,null,ask);};
      probe.src=src;
    };
    rd.readAsDataURL(f);
  });
  /* the format bar scrolls horizontally (overflow), which would CLIP a normal
     absolute dropdown — so the Crop / Animate menus float with position:fixed,
     positioned under their button each time they open */
  function floatMenu(btn,menu){
    menu._floatBtn=btn;menu._underRibbon=false;
    if(floated.indexOf(menu)<0) floated.push(menu);
    /* A previous tall open may have left an inline clamp behind. Measure
       this opening from the menu's own CSS again. */
    menu.style.maxHeight='';menu.style.overflowY='';
    menu.style.position='fixed';
    menu.style.zIndex='240';
    menu.style.right='auto';menu.style.bottom='auto';
    /* measure after it is positionable, and clamp on both axes: a tall
       catalogue opened from low down, or a wide one opened from the
       right-hand toolbar, would otherwise leave the screen */
    var r=btn.getBoundingClientRect();
    var mw=menu.offsetWidth||170;
    /* the visible width: the body keeps a scrollbar gutter and clips what
       passes it, so a wide menu near the right edge would lose its last
       column */
    var vw=Math.min(document.documentElement.clientWidth||window.innerWidth,
      (document.body&&document.body.clientWidth)||Infinity);
    menu.style.left=Math.max(8,Math.min(r.left,vw-mw-8))+'px';
    var mh=menu.offsetHeight||0,below=window.innerHeight-r.bottom-12,
      above=r.top-12;
    /* below, or above where it fits whole only there; a menu too tall for
       either takes the larger side. The app's tab strip is over the top of
       the page, so the room above starts under it. */
    var down=below>=mh||below>=above||(below>=240&&above-44<mh);
    var room=Math.max(120,down?below:above);
    if(menu.scrollHeight>room){
      menu.style.maxHeight=Math.floor(room)+'px';menu.style.overflowY='auto';
      mh=menu.offsetHeight||room;
    }
    var top=down?r.bottom+4:Math.max(8,r.top-4-mh);
    menu.style.top=top+'px';
  }
  /* A panel opened from the ribbon (a window of settings, not a short
     list) starts under the ribbon, so the ribbon's own buttons stay in
     view. Called once the panel is showing. */
  function floatBelowRibbon(menu){
    var rb=$('#edit-tools');
    if(!menu||!rb||!rb.getClientRects().length) return;
    menu._underRibbon=true;
    var b=rb.getBoundingClientRect().bottom;
    if(menu.getBoundingClientRect().top>=b+4) return;
    menu.style.top=(b+4)+'px';
    var room=window.innerHeight-b-16;
    if(menu.offsetHeight>room){
      menu.style.maxHeight=Math.max(120,Math.floor(room))+'px';
      menu.style.overflowY='auto';
    }
  }
  /* The window changes size with a menu open: the menu goes along with its
     button, or keeps its place inside the window when it was opened at the
     pointer or its button has been folded away. Two frames on, when the
     ribbon has been fitted at the new width. */
  var floated=[],floatsFrame=null;
  function floatsSoon(){
    if(floatsFrame!=null||!floated.length) return;
    floatsFrame=requestAnimationFrame(function(){
      floatsFrame=requestAnimationFrame(function(){
        floatsFrame=null;floatsRefit();});
    });
  }
  function floatsRefit(){
    floated=floated.filter(function(m){return m.isConnected&&!m.hidden;});
    floated.slice().forEach(function(m){
      if(!m.getClientRects().length) return;
      var b=m._floatBtn,low=m._underRibbon,at=m.scrollTop;
      if(b&&b.getClientRects&&b.getClientRects().length){
        floatMenu(b,m);
        if(low) floatBelowRibbon(m);
      } else {
        var w=m.offsetWidth,vw=document.documentElement.clientWidth
          ||window.innerWidth;
        if(m.getBoundingClientRect().right>vw-8)
          m.style.left=Math.max(8,vw-8-w)+'px';
        menuFitUp(m);
      }
      m.scrollTop=at;
    });
  }
  /* ---- The overlay owner ----
     At most one transient menu shows. Showing a second closes the first,
     and hiding always resets the trigger's aria-expanded. The outside
     click and Escape handlers live here once, installed by overlayBoot
     from the boot sequence, never at eval. Inspector panes have their own
     owner. */
  /* Overlays nest. A menu opened from inside an open one (Background in
     the folded Slide popover, a swatch in the Font window, the layout
     grid in a folded Layout group) must not close its parent. The owner
     keeps a stack: showing a menu closes everything that does not
     contain it. An outside click closes, innermost first, every menu it
     was outside of and stops at the first it was inside. Escape closes
     only the innermost. `overlayNow` is the innermost open menu, for
     guards that ask whether anything is open. */
  var overlayStack=[];
  var overlayNow=null;
  function overlaySync(){
    overlayNow=overlayStack.length?overlayStack[overlayStack.length-1]:null;
  }
  function overlayCloseOne(o){
    o.menu.hidden=true;
    if(o.btn&&o.btn.setAttribute) o.btn.setAttribute('aria-expanded','false');
  }
  function overlayClose(){                     /* the innermost */
    if(!overlayStack.length) return;
    overlayCloseOne(overlayStack.pop());
    overlaySync();
  }
  function overlayCloseAll(){
    while(overlayStack.length) overlayClose();
  }
  function overlayShow(btn,menu){
    if(!menu) return;
    /* its button on show as it opens, or not: All shapes hangs its window
       from one that never is (ribbonLostMenus) */
    var seen=!!(btn&&btn.getClientRects&&btn.getClientRects().length);
    var keep=[];
    overlayStack.forEach(function(o){
      if(o.menu===menu) return;                /* re-shown: pushed again */
      var inside=o.menu.contains(menu)||(btn&&o.menu.contains(btn));
      if(inside) keep.push(o); else overlayCloseOne(o);
    });
    overlayStack=keep;
    menu.hidden=false;
    if(btn&&btn.setAttribute) btn.setAttribute('aria-expanded','true');
    overlayStack.push({btn:btn,menu:menu,seen:seen});
    /* a ribbon row that slides is a scroll box, which would cut a menu
       hung from its button, and one near the window's edge would run past
       it; once floated a menu is always placed anew */
    var bar=btn&&menu.closest&&menu.closest('#edit-tools');
    if(bar&&(menu._slid||getComputedStyle(menu).position==='absolute'
       &&(bar.classList.contains('rbn-slides')
         ||menu.getBoundingClientRect().right>window.innerWidth-4))){
      menu._slid=true;floatMenu(btn,menu);}
    overlaySync();
  }
  function overlayHide(menu){
    if(!menu) return;
    var at=-1;
    overlayStack.forEach(function(o,i){if(o.menu===menu) at=i;});
    if(at<0){menu.hidden=true;return;}
    /* closing a menu closes the ones opened from inside it */
    overlayStack.splice(at).reverse().forEach(overlayCloseOne);
    overlaySync();
  }
  /* A runtime-built menu: appended inside the editor's layer, shown
     through the owner, floated under its button and removed when the
     owner hides it. `overlayDrop` is what a row calls after a pick, so
     the stack never holds a dead node. */
  function overlayMount(btn,m){
    ((typeof deckEl!=='undefined'&&deckEl)||document.body).appendChild(m);
    m.hidden=true;
    overlayShow(btn,m);
    if(btn) floatMenu(btn,m);
    new MutationObserver(function(){
      if(m.hidden&&m.parentNode) m.remove();
    }).observe(m,{attributes:true,attributeFilter:['hidden']});
  }
  function overlayDrop(m){
    if(!m) return;
    overlayHide(m);
    if(m.parentNode) m.remove();
  }
  /* The menus a press at `t` is outside of, innermost first, stopping at
     the first it is inside (or whose button it is). */
  function overlayOutsideOf(t){
    var out=[];
    for(var i=overlayStack.length-1;i>=0;i--){
      var o=overlayStack[i];
      if(o.menu.contains(t)) break;
      /* a panel worked beside the page (Find & replace: find, fix a word
         by hand, go on) stays; another menu opening still closes it */
      if(o.menu.hasAttribute('data-stays')) continue;
      var b=o.btn;
      if(b&&(t===b||(b.contains&&b.contains(t)))) break;
      out.push(o);
    }
    return out;
  }
  /* closes those of the listed menus that are still open (the list may
     have been taken when the press began) */
  function overlayShut(list){
    list.forEach(function(o){
      var i=overlayStack.indexOf(o);
      if(i>=0){overlayCloseOne(o);overlayStack.splice(i,1);}
    });
    overlaySync();
  }
  /* ---- Presses that stop their click ----
     Every "a press outside closes it" handler (right-click menu, New
     menu, a collection's menu, a figure's filter menu) hears the click on
     the document. A button or surface that stops its click there would
     leave every open menu open. So every trusted click is weighed in
     capture as it begins, while its target is still in place, and the
     open menus it is outside of are noted. If the click never reaches
     the document, those menus are closed once it is done. A menu the
     press itself opened is never one of them, and a press in #ask-dlg or
     #color-pop (shown over a menu) counts as that menu's own.
     Register a closer with pressOffAdd: open() returns the menu while it
     is open, holds(t) says whether a press at t is the menu's own, and
     close() closes it. */
  var pressOffs;           /* (no initialiser: one is added at eval, by 55) */
  var pressNow=null;
  function pressOffAdd(open,holds,close){
    (pressOffs=pressOffs||[]).push({open:open,holds:holds,close:close});
  }
  function pressOffDel(close){
    if(pressOffs) pressOffs=pressOffs.filter(function(x){return x.close!==close;});
  }
  function pressBoot(){
    document.addEventListener('click',function(e){
      var t=e.target;
      if(!e.isTrusted||!t||t.nodeType!==1) return;
      if(t.closest&&t.closest('#ask-dlg,#color-pop')) return;
      var shut=overlayStack.length?overlayOutsideOf(t):[],offs=[];
      (pressOffs||[]).forEach(function(x){
        try{
          var m=x.open();
          if(m&&!x.holds(t)) offs.push({x:x,m:m});
        }catch(err){}
      });
      if(!shut.length&&!offs.length) return;
      var p={e:e,heard:false,shut:shut,offs:offs};
      pressNow=p;
      setTimeout(function(){pressLate(p);},0);
    },true);
  }
  function pressLate(p){
    if(pressNow===p) pressNow=null;
    if(p.heard) return;
    if(p.shut.length) overlayShut(p.shut);
    p.offs.forEach(function(o){
      if(pressOffs&&pressOffs.indexOf(o.x)>=0&&o.x.open()===o.m) o.x.close();
    });
  }
  function overlayBoot(){
    /* A browser moves focus on mousedown, before a button's click handler
       can act. Keep the live text caret while using any ribbon or menu
       button; inputs and keyboard focus still work normally. */
    document.addEventListener('mousedown',function(e){
      if(!activeTextEditable()||!e.target||!e.target.closest) return;
      var b=e.target.closest('button');
      if(b&&(b.closest('.rbn-tabs')||b.closest('.edit-tools.ribbon')
          ||b.closest('.sh-menu'))) e.preventDefault();
    },true);
    document.addEventListener('click',function(e){
      if(pressNow&&pressNow.e===e) pressNow.heard=true;
      if(!overlayStack.length) return;
      /* A control whose handler draws its surface again, or closes it and
         opens another, is no longer in the document by the time the click
         bubbles here, so `contains` says "outside" of whatever is open
         now. Such a click is weighed as it was when it began (pressBoot):
         a row of a menu was inside it, a file's tab, drawn again by its
         own press, was not. */
      if(e.target&&e.target.nodeType===1&&!document.contains(e.target)){
        if(pressNow&&pressNow.e===e) overlayShut(pressNow.shut);
        return;
      }
      overlayShut(overlayOutsideOf(e.target));
    });
    window.addEventListener('resize',floatsSoon);
    pressBoot();
    /* Capture, and stopped there. An open menu is the innermost state, so
       Escape closes it and does nothing else; otherwise the ladder in
       55-sections-and-strip.js (drop the tool, drop the selection, leave
       the editor) would fire on the same key. The gallery and the notes
       editor do the same. */
    document.addEventListener('keydown',function(e){
      if(e.key!=='Escape'||!overlayStack.length) return;
      e.preventDefault();e.stopPropagation();
      var b=overlayNow&&overlayNow.btn,handed=showHand;
      overlayClose();
      /* except while text is being edited: focus leaving the box closes
         the menu and takes the highlighted text with it */
      if(cpRunBack()||activeTextEditable()) return;
      /* in a logbook the words had the caret, and have it back (57o) */
      if(typeof lbCaretBack==='function'&&lbCaretBack()) return;
      /* keyboard dismissal returns focus to the trigger; in the show, one
         pressed with the mouse leaves the keys to the talk (showKeysKeep) */
      if(b&&b.focus&&!(mode==='view'&&handed)) b.focus();
    },true);
    document.addEventListener('keydown',overlayArrowKey,true);
  }
  /* Up and Down move through the open menu's rows, Home and End to its
     ends, as in any program's menus; from the menu's own button Down goes
     to the first row. A field in the menu keeps its own arrows. */
  function overlayArrowKey(e){
    if(overlayNow) menuArrowKey(e,overlayNow.menu,overlayNow.btn);
  }
  /* `btn` is the menu's button. With the keyboard on the slide, or on
     nothing, the open menu takes the arrows: they must not move what is
     selected behind it. A menu at the pointer (floatAt) has no button and
     takes them wherever the keyboard was. */
  function menuArrowKey(e,m,btn){
    var k=e.key;
    if(e.altKey||e.ctrlKey||e.metaKey||cmFlyKey(e,m)) return;
    if(k!=='ArrowDown'&&k!=='ArrowUp'&&k!=='Home'&&k!=='End') return;
    var a=document.activeElement;
    if(!m||m.hidden||!a) return;
    var inMenu=m.contains(a);
    /* (tiles go up and down by their own rows: fxpKeys) */
    if(inMenu?!!a.closest('.ck-grid')||k[0]==='A'&&!!a.closest('.fxp-list')
      :(btn&&a!==btn&&a!==document.body&&a.id!=='deck-stage')) return;
    if(inMenu&&(a.isContentEditable||(/^(textarea|select)$/i.test(a.tagName))
       ||(a.tagName==='INPUT'&&!/^(radio|checkbox|button)$/.test(a.type))))
      return;
    if(!inMenu&&(k==='Home'||k==='End')) return;
    /* a flyout's rows are its own list, and one that is open shuts as the
       keyboard goes on past its row */
    var list=inMenu&&a.closest('.cm-fly')||m;
    if(list===m) cmFlyShut(m);
    var rows=[].slice.call(list.querySelectorAll('button,[role^="menuitem"],'
      +'input[type=radio],input[type=checkbox]')).filter(function(r){
      return !r.disabled&&r.getClientRects().length>0;});
    if(!rows.length) return;
    e.preventDefault();e.stopPropagation();
    var i=rows.indexOf(a),n=rows.length;
    if(k==='Home') i=0;
    else if(k==='End') i=n-1;
    else if(i<0) i=(k==='ArrowUp')?n-1:0;
    else i=(i+(k==='ArrowDown'?1:n-1))%n;
    rows[i].focus();
  }
  /* ---- A sheet closes on a press outside it ----
     The work views are sheets over a dimmed editor, and the dimmed part
     is each sheet's transparent ::before, so a press there targets the
     sheet itself from outside its box. That press closes the sheet
     (through its own Close) and goes no further. A press inside the box,
     or while no sheet is open, is not handled here. */
  var SHEETS='.deck-history,.deck-design,.deck-review,.deck-notesed,'
    +'.img-ov,.vfull,.sh-menu.lay-ideas';
  function sheetOutside(e){
    var t=e.target;
    if(!t||t.nodeType!==1||!t.matches||!t.matches(SHEETS)) return null;
    var r=t.getBoundingClientRect();
    if(e.clientX>=r.left&&e.clientX<=r.right
        &&e.clientY>=r.top&&e.clientY<=r.bottom) return null;
    return t;
  }
  function sheetClose(sh){
    var x=sh.querySelector('[id$="-close"],[id$="-done"]')
      ||[].slice.call(sh.querySelectorAll('button')).filter(function(b){
        return /^\s*(Close|Done|Cancel)\b/.test(b.textContent||'');})[0];
    if(x) x.click();
    else if(sh.classList.contains('lay-ideas')&&typeof overlayHide==='function')
      overlayHide(sh);
    else sh.hidden=true;
  }
  /* Where the press began. A drag that starts in the sheet and is
     released over the shade clicks the sheet itself, which would read as
     a press outside. Kept from pointerdown, because a swallowed
     pointerdown is followed by no mousedown or mouseup, though the click
     still comes. */
  var sheetDown=null;
  function sheetBoot(){
    ['pointerdown','mousedown','mouseup'].forEach(function(k){
      document.addEventListener(k,function(e){
        var sh=sheetOutside(e);
        if(k!=='mouseup') sheetDown=sh;
        if(!sh||!sheetDown) return;
        e.preventDefault();e.stopPropagation();
      },true);
    });
    document.addEventListener('click',function(e){
      var sh=sheetOutside(e),down=sheetDown;
      sheetDown=null;
      if(!sh||sh!==down) return;
      e.preventDefault();e.stopPropagation();
      sheetClose(sh);
    },true);
  }
  /* ---- What is open over a page goes with it ----
     Menus and sheets are about the file under them, and two things change
     that file or cover it without a press outside them: the browser's Back,
     which brings another file, and F5, which starts the show. History left
     up over the next file would put an old version of the first one into
     it, and a show would run behind it. So deckLeaving shuts the menus and
     the sheets (overShut), and the start of a show and Back shut Contents,
     the Quick note, the dialogs and the page's own windows as well
     (overShutAll), each through its own Close or Cancel. A note open and its
     windows are jnShut's. A dialog is not shut as a file is left:
     it may be the one that opens the next. A panel worked beside the page
     (data-stays: Find & replace) goes on with the next file, and is shut
     only with `all`: at the start of a show, and as the editor closes.
     A key opens a window the same way, over whatever is up: the menus, the
     sheets, and the page's windows drawn over the new one, go first
     (overMakeWay), or it would come up behind them and take what is typed
     out of sight. */
  function overShut(all){popsShut(all);sheetsShut();}
  /* the menus and pop-ups alone */
  function popsShut(all){
    if(all) overlayCloseAll(); else overlayShut(overlayOutsideOf(null));
    (pressOffs||[]).slice().forEach(function(x){
      try{if(x.open()) x.close();}catch(err){}
    });
  }
  function sheetsShut(){
    /* (a sheet that asks before it closes has asked already) */
    if(dlgShown($('#ask-dlg'))) return;
    $$(SHEETS+',.deck-overview,.deck-scroll').forEach(function(sh){
      if(dlgShown(sh)) sheetClose(sh);});
  }
  function overMakeWay(){
    if(APP.nbOverShut) APP.nbOverShut();
    var hub=$('#presentation-hub');
    if(hub&&!hub.hidden) closePresentationHub();
    overShut();
  }
  function overShutAll(all){
    dlgsShut();
    $$('.col-pick,.deck-dlg,.presentation-hub').forEach(function(d){
      if(dlgShown(d)) sheetClose(d);});
    if(APP.winsShut) APP.winsShut();
    if($('#deck-parts')) partsClose();
    if(jnQuickNow) jnQuickNow.close();   /* what was written is kept */
    overShut(all);
  }
  /* ---- The keyboard stays with what is in front ----
     The page behind an open sheet or dialog is covered but not inert, and
     a menu or panel sits at the end of the page, far from its button in
     Tab's order. So a Tab that lands on something the sheet covers goes to
     the sheet's first control (Shift+Tab: its last), and Tab goes round an
     open menu and its button. A control drawn over the sheet keeps the
     keyboard. Escape that closes a sheet, or Enter on its Close or Cancel,
     gives the keyboard back to the control it was opened from. */
  var KEY_SHEETS=SHEETS+',.aa-dlg,.eq-dlg,'
    +'.deck-overview,.deck-dlg,.col-pick,.pfp-pop,.jn-modal,'
    +'.auto-slides-dialog,.presentation-hub,.opendlg,.note-dlg,'
    +'.helpdlg,.tour';
  var keyTab=0,                    /* 1 or -1 while a Tab is being done */
    keyOut=null;                   /* the last control used behind a sheet */
  function keyStops(box){
    return [].slice.call(box.querySelectorAll('button,a[href],input,select,'
      +'textarea,summary,[tabindex],[contenteditable="true"]'))
      .filter(function(n){
        return !n.disabled&&n.tabIndex>=0&&n.getClientRects().length>0
          &&getComputedStyle(n).visibility!=='hidden';});
  }
  /* the sheet drawn over the middle of the window */
  function keySheet(){
    var t=document.elementFromPoint(window.innerWidth/2,window.innerHeight/2);
    return t&&t.closest?t.closest(KEY_SHEETS):null;
  }
  /* ...and its keys. Delete, the arrows or Ctrl+D, pressed on one of its
     buttons or with nothing in hand, would change what lies behind it, out
     of sight. So everything that acts on the page for a key asks this first
     (55, 57i, 57v, 57w, 58, 59c, 63). Not held: Escape; the file's own keys;
     undo and redo over a sheet about the file (its history, the checks, the
     layouts), whose changes they take back; and a new slide over the
     sorter, which shows it. Over a show only a window that is not about the
     file holds them: a clicker is never dead. */
  function sheetHolds(e){
    if(e.key==='Escape'||fileKey(e)) return false;
    var sh=keySheet(),c=(e.ctrlKey||e.metaKey)&&!e.altKey;
    if(!sh) return false;
    if(sh.matches('.deck-overview'))
      return mode==='edit'&&!(c&&/^m$/i.test(e.key));
    return !(sh.matches(SHEETS)
      &&(mode==='view'||(c&&/^[zy]$/i.test(e.key))));
  }
  function keyCovered(t,sheet){
    var r=t.getBoundingClientRect(),
      h=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);
    return !h||h===sheet||sheet.contains(h);
  }
  function keyFocus(e){
    var t=e.target;
    if(!t||t.nodeType!==1) return;
    var sheet=keySheet(),dir=keyTab;
    if(!sheet) keyOut=t;
    if(!dir) return;
    keyTab=0;
    var o=overlayNow,to=null,st;
    if(sheet){
      if(sheet.contains(t)||!keyCovered(t,sheet)) return;
      st=keyStops(sheet);
      to=st[dir>0?0:st.length-1];
    } else if(o&&!o.menu.hidden&&o.btn&&o.btn.isConnected
        &&!o.menu.hasAttribute('data-stays')){
      if(overlayStack.some(function(x){return x.menu.contains(t);})) return;
      var was=e.relatedTarget;
      if(was&&o.menu.contains(was)) to=o.btn;
      else if(was===o.btn){
        st=keyStops(o.menu);to=st[dir>0?0:st.length-1];}
    }
    if(to&&to!==t) try{to.focus();}catch(err){}
  }
  /* From the last control the browser would leave the page: round to the
     first, or to the menu's button. (Tab is a character in a textarea.) */
  function keyRound(e,dir){
    var a=document.activeElement,o=overlayNow,sheet=keySheet(),
      box=sheet||(o&&!o.menu.hidden&&o.btn&&o.btn.isConnected
        &&!o.menu.hasAttribute('data-stays')?o.menu:null);
    if(!box||!a||!box.contains(a)||a.tagName==='TEXTAREA'
      ||a.isContentEditable) return;
    var st=keyStops(box);
    if(a!==st[dir>0?st.length-1:0]) return;
    e.preventDefault();
    (sheet?st[dir>0?0:st.length-1]:o.btn).focus();
  }
  function keyBoot(){
    window.addEventListener('keydown',function(e){
      if(e.key==='Tab'&&!e.ctrlKey&&!e.altKey&&!e.metaKey){
        keyTab=e.shiftKey?-1:1;
        setTimeout(function(){keyTab=0;},0);
        keyRound(e,keyTab);
        return;
      }
      var a=document.activeElement;
      if(e.key!=='Escape'&&!((e.key==='Enter'||e.key===' ')&&a
        &&a.tagName==='BUTTON'&&(/-(close|cancel|x)$/.test(a.id)
          ||/^\s*(Close|Cancel)\s*$/.test(a.getAttribute('aria-label')
            ||a.textContent)))) return;
      var sheet=keySheet(),to=keyOut;
      if(!sheet||!to) return;
      /* a button's Enter is its click, and Space clicks as it comes up */
      setTimeout(function(){
        /* (a control just hidden is still the active one until the page
           is next drawn) */
        var n=document.activeElement;
        if((n&&n!==document.body&&n.getClientRects().length)||keySheet()
          ||!to.isConnected||to.isContentEditable||to.disabled||!to.getClientRects().length)
          return;
        if(typeof lbCaretBack==='function'&&lbCaretBack()) return;
        try{to.focus();}catch(err){}
      },e.key===' '?160:0);
    },true);
    document.addEventListener('focusin',keyFocus,true);
  }
  /* Open/close for the worded dropdowns below and the drawn ones (line
     style, weight, ends, route): registration with the overlay owner,
     which makes every wired menu exclusive and keeps aria-expanded
     correct. */
  function wireMenuToggle(wrapId,btnId,menuId){
    var wrap=$('#'+wrapId),btn=$('#'+btnId),menu=$('#'+menuId);
    if(!wrap||!btn||!menu) return null;
    btn.addEventListener('click',function(e){
      e.stopPropagation();
      if(menu.hidden){overlayShow(btn,menu);floatMenu(btn,menu);}
      else overlayHide(menu);
    });
    return {wrap:wrap,btn:btn,menu:menu};
  }
  /* `keep` leaves the menu open after a pick (the Shadow menu, whose
     options sit under its presets); only what was opened from inside the
     menu (the shadow colour's picker) closes. */
  function wireFloatDropdown(wrapId,btnId,menuId,opts,attr,onPick,iconFn,keep){
    var wrap=$('#'+wrapId),btn=$('#'+btnId),menu=$('#'+menuId);
    if(!wrap||!btn||!menu) return;
    opts.forEach(function(p){
      var o=document.createElement('button');
      o.className='sh-opt';o.setAttribute('data-'+attr,p[0]);o.title=p[1];
      if(iconFn){
        var ic=iconFn(p[0]); if(ic) o.appendChild(ic);
        var lbl=document.createElement('span');
        lbl.className='sh-opt-t';lbl.textContent=p[1];o.appendChild(lbl);
      } else o.textContent=p[1];
      o.addEventListener('click',function(e){
        e.stopPropagation();onPick(p[0]);
        if(keep){
          while(overlayNow&&overlayNow.menu!==menu
                &&overlayStack.some(function(s){return s.menu===menu;}))
            overlayClose();
          return;
        }
        overlayHide(menu);   /* through the overlay owner */
      });
      menu.appendChild(o);
    });
    wireMenuToggle(wrapId,btnId,menuId);
  }
  /* ---- crop-to-shape dropdown (images + notebook cells) ---- */
  /* ---- Drag-to-trim ----
     Rectangle with no insets is the uncropped state, so picking it from
     the menu would do nothing. Trim mode shows edge and corner handles on the
     selected frame instead; dragging writes a.crop insets live, and Esc
     or reselecting leaves the mode. ---- */
  var cropMode=false;
  function setCropMode(on){
    on=!!on;
    if(on&&!cropMode) cropBegin();
    var ended=!on&&cropMode;
    cropMode=on;
    if(ended) cropFinish();
    var l=stage.querySelector('.annot-layer');
    if(l&&pres.slides[cur]){renderAnnots(l,pres.slides[cur]);paintSel(l);}
    if(on) toast(CROP_SAYS);
    cropLook();
  }
  var CROP_SAYS='Drag the edges or corners to trim. Enter finishes.';
  /* Crop is lit while the handles are out, and what it says to do goes
     with them */
  function cropLook(){
    var b=$('#fmt-crop'),t=$('#deck-toast');
    if(b){b.classList.toggle('on',cropMode);
      b.setAttribute('aria-pressed',cropMode?'true':'false');}
    if(!cropMode&&t&&t.textContent===CROP_SAYS) t.hidden=true;
  }
  /* the ways OUT that are not setCropMode -- selecting something else,
     arming a tool -- end the trim the same way; they re-render anyway */
  function cropModeOff(){
    if(!cropMode) return;
    cropMode=false;cropFinish();cropLook();
  }
  /* ---- A finished crop is the frame ----
     A picture's trim is edited on the whole picture (cropBegin puts the
     frame back round all of it, with insets over the hidden part). When
     the trim ends, the frame becomes the part kept and the picture wears
     that part as its window (a.win, as a zoom callout does; it exports as
     PowerPoint's srcRect). A shape crop rides along inside the new frame.
     A drawn outline (a.crop.path) is in the box's own coordinates and is
     unchanged. */
  var cropOn=null;
  function cropBegin(){
    cropOn=null;
    var s=pres.slides[cur],i=selAnnot;
    var a=(typeof i==='number'&&s&&s.annots)?s.annots[i]:null;
    if(!a||a.k!=='image') return;
    var l=stage.querySelector('.annot-layer');
    var im=l&&l.querySelector('.an-item[data-idx="'+i+'"] .an-imgel');
    var lr=l?l.getBoundingClientRect():null;
    /* How the picture lies in its box stays put while trimming: a
       finished trim is the frame round the picture's own rect (fill),
       a picture not yet cropped is contained or stretched, and an old
       mask covers. The bake measures the window the same way. */
    var fit=a.win?'fill':(im&&getComputedStyle(im).objectFit)||'contain';
    cropOn={s:s,a:a,orig:deep(a),fit:fit,
      nat:(im&&im.naturalWidth&&im.naturalHeight)
        ?[im.naturalWidth,im.naturalHeight]:null,
      ar:(lr&&lr.width&&lr.height)?lr.width/lr.height:0,
      /* where undo and redo stood: a whole trim, however many drags, is one
         step, and one with nothing trimmed is none */
      depth:undoStack.length,snap:histSnap,redo:redoStack.slice(),
      cap:l?capHold(l,s,i):null};
    cropUnbake(a);
    cropOn.trim=JSON.stringify(a.crop||null);
  }
  function cropFinish(){
    var c=cropOn; cropOn=null;
    if(!c||!c.s.annots||c.s.annots.indexOf(c.a)<0) return;
    var a=c.a;
    /* nothing trimmed: put back exactly what was there, so looking at
       the handles and leaving costs no rounding and no undo entry */
    if(JSON.stringify(a.crop||null)===c.trim){
      Object.keys(a).forEach(function(k){delete a[k];});
      Object.keys(c.orig).forEach(function(k){a[k]=c.orig[k];});
      cropHistFold(c,true);
      return;
    }
    if(cropBake(a,c.nat,c.ar,c.fit)){
      /* its caption goes along, as when it is resized: by the numbers, as
         another slide may be on the stage by now */
      if(c.cap){
        capFollowResize(c.cap.a,c.cap.o,c.cap.fig,a);
        capGap(c.cap,annotTurnedPct(null,c.s,c.s.annots.indexOf(a)));
      }
      markDirty();
    }
    cropHistFold(c,false);
  }
  /* The drags of one trim were steps of their own, and an undo after it
     stopped on a half-made crop (insets on the whole picture, out of trim
     mode). They become the one step from before the trim to its end. */
  function cropHistFold(c,none){
    if(c.snap==null||undoStack.length<c.depth) return;
    undoStack.length=c.depth;
    if(none) histSnap=c.snap;
    else if(c.snap!==histSnap) undoStack.push(c.snap);
    redoStack.length=0;
    if(none) redoStack.push.apply(redoStack,c.redo);
    updateUndoBtns();
  }
  /* Undo or Redo inside a trim: it goes on with the picture as it came
     back, whole under its handles. Undone past its own start, or with the
     picture gone, the trim is over. */
  function cropAfterUndo(){
    if(!cropMode||!cropOn) return;
    var s=pres.slides[cur],a=typeof selAnnot==='number'&&s
      ?(s.annots||[])[selAnnot]:null;
    if(!a||a.k!=='image'||a.oid!==cropOn.a.oid
       ||undoStack.length<cropOn.depth){
      cropOn=null;cropMode=false;cropLook();return;}
    cropOn.s=s;cropOn.a=a;
    var ci=cropOn.cap?capOfFig(s,a):-1;
    if(ci<0) cropOn.cap=null; else cropOn.cap.a=s.annots[ci];
    cropUnbake(a);
  }
  function cropRound(v){return Math.round(v*1e4)/1e4;}
  /* the window back into a whole-picture frame with insets over it */
  function cropUnbake(a){
    var wn=a&&a.win;
    if(!a||a.k!=='image'||!wn||!(wn.w>0&&wn.h>0)) return false;
    if(a.crop&&a.crop.path) return false;
    var aw=a.w||30,ah=a.h||24,p=anchorPos(a,aw,ah);
    var fw=aw*100/wn.w,fh=ah*100/wn.h;
    var d=cropTurn(a,(50-(wn.x||0)-wn.w/2)*fw/100,
      (50-(wn.y||0)-wn.h/2)*fh/100,cropPageAr());
    var fx=p.x+aw/2+d.x-fw/2,fy=p.y+ah/2+d.y-fh/2;
    var c={},e={t:wn.y||0,l:wn.x||0,
      r:100-(wn.x||0)-wn.w,b:100-(wn.y||0)-wn.h};
    Object.keys(e).forEach(function(k){if(e[k]>0.01) c[k]=cropRound(e[k]);});
    if(a.crop&&a.crop.shape) c.shape=a.crop.shape;
    delete a.win;
    a.w=cropRound(fw);a.h=cropRound(fh);anchorSet(a,fx,fy,a.w,a.h);
    if(Object.keys(c).length) a.crop=c; else delete a.crop;
    return true;
  }
  /* ...and the trimmed frame into the part kept, wearing it as a window.
     A cropped picture is drawn object-fit:cover in its box, so the
     window is measured off the picture as `fit` lays it there: cover (an
     old mask, the default), contain (a picture not cropped before: the
     part kept stops at the picture, never in the empty bands round it)
     or fill (a stretched picture, or one trimmed before). `ar` is the
     page's width over its height, for the box's true shape. */
  function cropBake(a,nat,ar,fit){
    if(!a||a.k!=='image'||!a.crop||a.crop.path||a.win||!ar) return false;
    fit=fit||'cover';
    if(fit!=='fill'&&!nat) return false;
    var c=a.crop,t=+c.t||0,r=+c.r||0,b=+c.b||0,l=+c.l||0;
    if(!(t||r||b||l)||t+b>=100||l+r>=100) return false;
    var aw=a.w||30,ah=a.h||24;
    var W=aw/100*ar,H=ah/100,PW=W,PH=H;
    if(fit!=='fill'){
      var sc=(fit==='contain'?Math.min:Math.max)(W/nat[0],H/nat[1]);
      PW=nat[0]*sc;PH=nat[1]*sc;
    }
    var ox=(W-PW)/2,oy=(H-PH)/2;
    var vx=l/100*W,vy=t/100*H,vw=(100-l-r)/100*W,vh=(100-t-b)/100*H;
    if(fit==='contain'){
      var x0=Math.max(vx,ox),y0=Math.max(vy,oy),
        x1=Math.min(vx+vw,ox+PW),y1=Math.min(vy+vh,oy+PH);
      if(x1-x0<=0||y1-y0<=0) return false;
      vx=x0;vy=y0;vw=x1-x0;vh=y1-y0;
      l=vx/W*100;t=vy/H*100;r=100-(vx+vw)/W*100;b=100-(vy+vh)/H*100;
    }
    var wn={x:cropRound((vx-ox)/PW*100),y:cropRound((vy-oy)/PH*100),
      w:cropRound(vw/PW*100),h:cropRound(vh/PH*100)};
    /* the whole picture kept (only empty bands trimmed): no window */
    if(!(wn.x<=0.01&&wn.y<=0.01&&wn.w>=99.99&&wn.h>=99.99)) a.win=wn;
    var p=anchorPos(a,aw,ah);
    var nw=cropRound(aw*(100-l-r)/100),nh=cropRound(ah*(100-t-b)/100);
    var d=cropTurn(a,aw*(l-r)/200,ah*(t-b)/200,ar);
    a.w=nw;a.h=nh;
    anchorSet(a,cropRound(p.x+aw/2+d.x-nw/2),cropRound(p.y+ah/2+d.y-nh/2),
      nw,nh);
    if(c.shape) a.crop={shape:c.shape}; else delete a.crop;
    return true;
  }
  /* An offset from the box's centre, in page percent, as it lies on the
     page: the picture's content is mirrored with its flips and the box
     turns about its centre. `ar` is the page's width over its height. */
  function cropTurn(a,dx,dy,ar){
    if(a.flipH) dx=-dx;
    if(a.flipV) dy=-dy;
    var t=(+a.rot||0)*Math.PI/180;
    if(!t||!ar) return {x:dx,y:dy};
    var px=dx*ar;
    return {x:(px*Math.cos(t)-dy*Math.sin(t))/ar,
      y:px*Math.sin(t)+dy*Math.cos(t)};
  }
  function cropPageAr(){
    var l=stage.querySelector('.annot-layer');
    var r=l?l.getBoundingClientRect():null;
    return (r&&r.width&&r.height)?r.width/r.height:16/9;
  }
  /* ---- Making pictures smaller ----
     Three options:
       Cropped-away parts go: the visible part becomes the picture, and
         the box shows what it showed before (an outline crop is kept).
       Resolution fits the size shown: at most twice the pixels the box
         covers on a slide 1920 pixels wide (a page in millimetres, or a
         poster, is measured at 200 pixels an inch).
       WebP: 90% quality, or exact.
     A picture changes only where the result is smaller. Its original
     stays in this browser for exports and Undo (keepOriginal), cropped
     the same way where the crop goes. One undo step covers the
     presentation on screen. Pictures tied to a project file (`pf`), SVG
     and GIF are left as they are. Available in File size (this
     presentation or the whole project) and on the picture's right-click;
     File size can also shrink each new picture as it is added (off by
     default). */
  var PIC_SMALL_REF=1920;
  function picSmallLoad(src){
    return new Promise(function(res){
      var im=new Image();
      im.onload=function(){res(im);};
      im.onerror=function(){res(null);};
      im.src=src;
    });
  }
  /* can this picture be made smaller here at all? */
  function picSmallable(a){
    return !!(a&&a.k==='image'&&!a.pf&&typeof a.src==='string'
      &&/^data:image\/(png|jpe?g|webp|bmp);base64,/i.test(a.src));
  }
  /* the canvas's encoding of a picture: WebP where asked and the browser
     writes it, else the picture's own kind */
  function picSmallEncode(cv,src,how){
    var out='';
    if(how==='near'||how==='exact'){
      try{out=cv.toDataURL('image/webp',how==='exact'?1:0.9);}catch(e){out='';}
      if(out.indexOf('data:image/webp')!==0) out='';
    }
    if(!out){
      try{out=/^data:image\/png/i.test(src)?cv.toDataURL('image/png')
        /* a WebP stays WebP: as a JPEG it would lose its transparent
           parts */
        :/^data:image\/webp/i.test(src)?cv.toDataURL('image/webp',1)
        :cv.toDataURL('image/jpeg',0.92);}catch(e){out='';}
    }
    return out;
  }
  /* What one picture would become. `pg` is its slide's page, `o` the
     choices {crop, fit, webp: 'near'|'exact'|'keep'}. Returns null (left
     as it is), or {src, before, after, bake (the crop as a window, and
     the box it then has), reg (the part kept, as fractions of the
     picture)}. */
  function picSmallOne(a,o,pg){
    if(!(o.cut?picCuttable(a):picSmallable(a))) return Promise.resolve(null);
    var src=a.src;
    return picSmallLoad(src).then(function(img){
      if(!img) return null;
      var nw=img.naturalWidth,nh=img.naturalHeight;
      if(!nw||!nh) return null;
      var ar=pg.mm[0]/pg.mm[1],bake=null,win=a.win||null;
      var cut=o.crop&&!(a.crop&&a.crop.path);
      if(cut&&!win&&a.crop){
        bake=JSON.parse(JSON.stringify(a));
        if(cropBake(bake,[nw,nh],ar)) win=bake.win; else bake=null;
      }
      if(!cut) win=null;
      if(o.cut&&!win) return null;
      var reg={x:0,y:0,w:1,h:1};
      if(win) reg={x:Math.max(0,(+win.x||0)/100),y:Math.max(0,(+win.y||0)/100),
        w:Math.min(1,(+win.w||100)/100),h:Math.min(1,(+win.h||100)/100)};
      reg.w=Math.min(reg.w,1-reg.x);reg.h=Math.min(reg.h,1-reg.y);
      var rw=nw*reg.w,rh=nh*reg.h;
      if(rw<1||rh<1) return null;
      var tw=rw,th=rh;
      if(o.fit){
        var box=bake||a;
        /* a slide is 1920 pixels wide; a page meant for paper (A4, a
           poster) is its millimetres at 200 pixels an inch */
        var refW=/^(16x9|4x3)$/.test(pg.id||'')?PIC_SMALL_REF
          :Math.max(PIC_SMALL_REF,pg.mm[0]/25.4*200);
        var refH=refW/ar;
        var k=Math.min(1,Math.max(((box.w||30)/100*refW*2)/rw,
          ((box.h||24)/100*refH*2)/rh));
        tw=rw*k;th=rh*k;
      }
      tw=Math.max(1,Math.round(tw));th=Math.max(1,Math.round(th));
      var same=!win&&tw===nw&&th===nh&&o.webp==='keep';
      if(same) return null;
      var cv=document.createElement('canvas');
      cv.width=tw;cv.height=th;
      var cx=cv.getContext('2d');
      if(!cx) return null;
      cx.imageSmoothingQuality='high';
      cx.drawImage(img,nw*reg.x,nh*reg.y,rw,rh,0,0,tw,th);
      var out=picSmallEncode(cv,src,o.webp);
      if(!out||(!o.cut&&out.length>=src.length)) return null;
      return {src:out,before:src.length,after:out.length,
        bake:win?(bake||true):null,reg:reg};
    });
  }
  /* the original kept for exports and Undo, its key on the picture at
     once -- a presentation not on screen is written before the store
     answers. A key whose bytes never arrived reads as the picture itself
     (originalOf) */
  function picSmallKeep(a,data){
    var k=okeyNew();
    a.okey=k;
    if(typeof data==='string') idbPut(k,data).catch(function(){});
    return k;
  }
  /* the change put on the picture; `r` from picSmallOne. The original kept
     for exports is the part kept, at the original's own resolution */
  function picSmallPut(a,r){
    var old=a.src,had=a.okey;
    if(r.bake){
      if(r.bake!==true){
        ['x','y','w','h','crop','anchor','ax','ay'].forEach(function(k){
          if(r.bake[k]===undefined) delete a[k]; else a[k]=r.bake[k];});
      }
      delete a.win;
      if(a.crop&&a.crop.shape) a.crop={shape:a.crop.shape};
      else delete a.crop;
    }
    a.src=r.src;
    if(!r.bake){
      if(!had) picSmallKeep(a,old);
      return;
    }
    /* the original, cut the same way, so an export shows what the box shows */
    var k=picSmallKeep(a,null);
    (had?idbGet(had).catch(function(){return null;}):Promise.resolve(old))
      .then(function(full){
        if(typeof full!=='string') return;
        return picSmallLoad(full).then(function(img){
          if(!img) return;
          var nw=img.naturalWidth,nh=img.naturalHeight,g=r.reg;
          var cv=document.createElement('canvas');
          cv.width=Math.max(1,Math.round(nw*g.w));
          cv.height=Math.max(1,Math.round(nh*g.h));
          var cx=cv.getContext('2d');
          if(!cx) return;
          cx.drawImage(img,nw*g.x,nh*g.y,nw*g.w,nh*g.h,0,0,cv.width,cv.height);
          var keep=/^data:image\/png/i.test(full)?cv.toDataURL('image/png')
            :cv.toDataURL('image/jpeg',0.95);
          if(keep) return idbPut(k,keep);
        });
      }).catch(function(){});
  }
  /* every picture of a presentation, in one order: [{a, s}] */
  function picSmallList(d){
    var out=[];
    (d&&d.slides||[]).forEach(function(s){
      if(slideReadOnly(s,d)) return;   /* made smaller in its own file */
      projEachImage({slides:[s]},function(a){out.push({a:a,s:s});});
    });
    return out;
  }
  /* Work out, then ask, then do. `scope` is 'sel' (the selected
     pictures), 'deck' or 'project'. */
  var picSmallBusy=false;
  function picSmallAsk(scope){
    if(picSmallBusy){toast('Already working out a saving');return;}
    var bn=(typeof projPicProject==='function')?projPicProject():'';
    var opts=[['deck','The pictures of “'+(pres.name||'presentation')+'”']];
    var sel=selIdxs().filter(function(i){
      var a=(pres.slides[cur].annots||[])[i];return a&&a.k==='image';});
    if(sel.length) opts.unshift(['sel',sel.length===1?'The selected picture'
      :'The '+sel.length+' selected pictures']);
    if(bn) opts.push(['project','The pictures of every presentation of the '
      +'project “'+bn+'”']);
    if(!opts.some(function(x){return x[0]===scope;})) scope=opts[0][0];
    var last=picSmallPrefs();
    askText({title:'Make pictures smaller',
      what:'Only pictures that get smaller change. Originals stay in this browser for exports and Undo.',
      rows:[
        {k:'scope',type:'select',label:'Which pictures',options:opts,value:scope},
        {k:'crop',type:'check',label:'Delete the cropped-away parts',
          value:last.crop!==false,
          note:'The part of the picture the crop shows becomes the picture.'},
        {k:'fit',type:'check',label:'Fit the resolution to the size shown',
          value:last.fit!==false,
          note:'At most twice the pixels its box covers on a 1920-pixel slide.'},
        {k:'webp',type:'select',label:'Store as',value:last.webp||'near',
          options:[['near','WebP, 90% quality (smallest)'],
            ['exact','WebP, exact'],['keep','The kind each picture is now']]}],
      ok:'Work out the saving',okIc:'image'},function(v){
      if(!v||typeof v!=='object') return;
      picSmallPrefsSet({crop:!!v.crop,fit:!!v.fit,webp:v.webp});
      picSmallRun(v.scope,{crop:!!v.crop,fit:!!v.fit,webp:v.webp||'near'},sel,bn);
    });
  }
  var PIC_SMALL_KEY='junoview:pictures-smaller';
  function picSmallPrefs(){
    var o=null;
    try{o=JSON.parse(lsGet(PIC_SMALL_KEY)||'null');}catch(e){o=null;}
    return (o&&typeof o==='object')?o:{};
  }
  function picSmallPrefsSet(o){lsSet(PIC_SMALL_KEY,JSON.stringify(o),true);}
  /* the presentations of a run: [{name, d, here}] */
  function picSmallDecks(scope,bn){
    if(scope!=='project'||!bn) return [{name:pres.name,d:pres,here:true}];
    return folderFlat(bn).map(function(m){return m.deck;}).filter(Boolean)
      .map(function(nm){
        var here=!!(pres&&pres.name===nm);
        return {name:nm,d:here?pres:projDeckOf(nm),here:here};
      }).filter(function(x){return x.d&&x.d.slides;});
  }
  function picSmallRun(scope,o,sel,bn){
    var decks=picSmallDecks(scope,bn),jobs=[];
    decks.forEach(function(x){
      var list=picSmallList(x.d);
      list.forEach(function(it,i){
        if(scope==='sel'&&x.here){
          var ai=(pres.slides[cur].annots||[]).indexOf(it.a);
          if(it.s!==pres.slides[cur]||sel.indexOf(ai)<0) return;
        }
        jobs.push({deck:x,i:i,a:it.a,s:it.s});
      });
    });
    var skipped=0;
    jobs=jobs.filter(function(j){
      if(picSmallable(j.a)) return true;
      if(j.a.pf) skipped++;
      return false;
    });
    if(!jobs.length){
      toast(skipped
        ?'The pictures here are files of the project, so they are left as they '
          +'are':'No picture to make smaller',6000);
      return;
    }
    picSmallBusy=true;
    var done=0,found=[];
    toast('Working out the saving: 0 of '+jobs.length+' pictures',60000);
    jobs.reduce(function(p,j){
      return p.then(function(){
        var pg=withDeck(j.deck.d,function(){return pageOf(j.s);});
        return picSmallOne(j.a,o,pg).then(function(r){
          done++;
          if(r){r.pg=pg;found.push({j:j,r:r});}
          if(done%3===0||done===jobs.length)
            toast('Working out the saving: '+done+' of '+jobs.length
              +' pictures',60000);
        });
      }).then(function(){return new Promise(function(res){setTimeout(res,0);});});
    },Promise.resolve()).then(function(){
      picSmallBusy=false;
      if(!found.length){
        toast('No picture would get smaller',7000);
        return;
      }
      var before=0,after=0;
      found.forEach(function(f){before+=f.r.before;after+=f.r.after;});
      askYes({title:'Make '+found.length+' picture'+(found.length===1?'':'s')
        +' smaller?',
        what:'The '+found.length+' picture'+(found.length===1?'':'s')+' go'
          +(found.length===1?'es':'')+' from '+partFmtBytes(before)+' to '
          +partFmtBytes(after)+' in the presentation'
          +(decks.length>1?'s':'')+(skipped?('; '+skipped+' picture'
          +(skipped===1?' is a file':'s are files')+' of the project, left '
          +'as '+(skipped===1?'that file is':'those files are')):'')+'.',
        ok:'Make the pictures smaller',okIc:'image',cancel:'Not now'},
        function(y){
        if(y!==true) return;
        picSmallApply(found,decks);
        toast(found.length+' picture'+(found.length===1?'':'s')+' made '
          +'smaller: '+partFmtBytes(before)+' → '+partFmtBytes(after),7000);
      });
    },function(){picSmallBusy=false;});
  }
  /* each result put on its picture: the presentation on screen in one
     undo step; another presentation through its own copy, the picture
     found again by its place in the order and its very characters */
  function picSmallApply(found,decks){
    var byDeck={};
    found.forEach(function(f){
      (byDeck[f.j.deck.name]=byDeck[f.j.deck.name]||[]).push(f);});
    decks.forEach(function(x){
      var fs=byDeck[x.name];
      if(!fs) return;
      if(x.here){
        histSettle();
        fs.forEach(function(f){
          if(f.j.a.src.length===f.r.before) picSmallPut(f.j.a,f.r);});
        markDirty();renderSlide();
        if(typeof imgPaneRefresh==='function') imgPaneRefresh();
        return;
      }
      closedDeckEdit(x.name,function(d){
        var list=picSmallList(d),k=0;
        fs.forEach(function(f){
          var it=list[f.j.i];
          if(it&&it.a.src&&it.a.src.length===f.r.before
             &&it.a.src===f.j.a.src){picSmallPut(it.a,f.r);k++;}
        });
        return k>0;
      });
      if(typeof folderOweDeck==='function') folderOweDeck(x.name);
    });
  }
  /* ---- Delete the cropped regions ----
     The Crop menu action: what the crop hides is removed from the
     picture whatever the result weighs, and the picture keeps its kind
     and resolution. A picture that is a project file becomes the
     presentation's own copy; the file and its other uses stay whole. */
  function picCuttable(a){
    return !!(a&&a.k==='image'&&typeof a.src==='string'
      &&/^data:image\/(png|jpe?g|webp|bmp);base64,/i.test(a.src));
  }
  /* does a crop hide part of this picture? (a drawn outline or a shape
     alone has no straight edge to cut to) */
  function picCropHides(a){
    if(!a||a.k!=='image'||(a.crop&&a.crop.path)) return false;
    var c=a.crop||{},w=a.win;
    return !!(+c.t||+c.r||+c.b||+c.l
      ||(w&&(+w.x>0.01||+w.y>0.01||+w.w<99.99||+w.h<99.99)));
  }
  /* A picture as its slide shows it: the part its crop keeps, with its
     flips and corrections, for a place that has none of them of its own. A
     promise of its data URL, '' for a picture shown whole and as it is. */
  function picAsShown(a,s){
    var cc=cropCss(a),fx=pfxCss(a),hv=pfxHeavy(a.pfx),w=a.win;
    var src=String(picSrc(a,s)||'');
    if(src.lastIndexOf('data:image/',0)!==0
       ||!(cc||fx||hv||w||a.flipH||a.flipV)) return Promise.resolve('');
    var pg=pageOf(s).mm,ar=(a.w||30)*pg[0]/((a.h||24)*pg[1]);
    function box(x,y,wd,ht,fit){
      return 'position:absolute;max-width:none;left:'+x+'%;top:'+y
        +'%;width:'+wd+'%;height:'+ht+'%;object-fit:'+fit+';';}
    return (hv?pfxDraw(src,a.pfx,pfxWide(a,s),true):Promise.resolve(src))
      .then(function(pic){return spLoad(pic).then(function(im){
        /* as many pixels as the part shown has */
        var W=Math.max(1,Math.round(Math.min(4096,
          (im.naturalWidth||1200)*(w?w.w/100:1))));
        var H=Math.max(1,Math.round(W/ar));
        var svg='<svg xmlns="http://www.w3.org/2000/svg" width="'+W
          +'" height="'+H+'"><foreignObject width="'+W+'" height="'+H
          +'"><div xmlns="http://www.w3.org/1999/xhtml" style="position:'
          +'relative;width:'+W+'px;height:'+H+'px;overflow:hidden;transform:'
          +'scale('+(a.flipH?-1:1)+','+(a.flipV?-1:1)+');'
          +(cc&&w?'clip-path:'+cc+';':'')+'"><img src="'+esc(pic)+'" style="'
          +(w?box(-(w.x||0)*100/w.w,-(w.y||0)*100/w.h,1e4/w.w,1e4/w.h,'fill')
            :box(0,0,100,100,a.crop?'cover':a.stretch?'fill':'contain')
              +(cc?'clip-path:'+cc+';':''))
          +(fx?'filter:'+fx+';':'')+'"/></div></foreignObject></svg>';
        return spLoad('data:image/svg+xml;charset=utf-8,'
          +encodeURIComponent(svg)).then(function(sh){
          return (sh.decode?sh.decode():Promise.resolve()).catch(function(){})
            .then(function(){
              var cv=document.createElement('canvas');
              cv.width=W;cv.height=H;
              cv.getContext('2d').drawImage(sh,0,0,W,H);
              /* a photograph stays one, unless its outline leaves parts
                 of it see-through */
              return /^data:image\/jpe?g/i.test(src)&&!cc
                ?picSmallEncode(cv,src):cv.toDataURL('image/png');
            });
        });
      });});
  }
  /* ---- Which way up a photo is ----
     A phone keeps a photo as its sensor saw it, with a note of the turn
     that makes it upright (the EXIF orientation of a JPEG). A browser
     follows the note. PowerPoint and Word do not: they show the picture
     as it is kept, and turn its frame. So a photo with a note is drawn
     upright before it leaves for either, and one that comes from Word
     follows the turn of its frame (dxuPhoto). */
  /* where a JPEG's bytes keep the note, {at, le, v}; null with none */
  function exifNote(b){
    if(!b||b[0]!==0xFF||b[1]!==0xD8) return null;
    for(var i=2;i+12<b.length&&b[i]===0xFF;){
      var t=b[i+1];
      if(t===0xFF){i++;continue;}
      if(t===0xDA||t===0xD9) return null;     /* the picture itself */
      if(t===0xE1&&b[i+4]===0x45&&b[i+5]===0x78&&b[i+6]===0x69
         &&b[i+7]===0x66) return exifNoteIn(b,i+10);
      i+=2+((b[i+2]<<8)|b[i+3]);
    }
    return null;
  }
  function exifNoteIn(b,o){
    var le=b[o]===0x49;
    function n(p,c){
      var v=0;
      for(var k=0;k<c;k++) v=v*256+(b[p+(le?c-1-k:k)]||0);
      return v;}
    var d=o+n(o+4,4),many=n(d,2);
    for(var j=0;j<many;j++){
      var e=d+2+12*j;
      if(e+12>b.length) return null;
      if(n(e,2)===0x0112) return {at:e+8,le:le,v:n(e+8,2)};
    }
    return null;
  }
  /* the first bytes of the picture in a data address, null for no such */
  function picHead(src,many){
    var m=/^data:image\/[^,;]*;base64,/i.exec(String(src||'').slice(0,60));
    if(!m) return null;
    var s=src.slice(m[0].length,m[0].length+many);
    try{
      var t=atob(s.slice(0,s.length-s.length%4)),b=new Uint8Array(t.length);
      for(var i=0;i<t.length;i++) b[i]=t.charCodeAt(i);
      return b;
    }catch(e){return null;}
  }
  /* a data address's note, 1 (as it is kept) for a picture with none; the
     note is within the first 64 kB of a JPEG */
  function picNote(src){
    var e=/^data:image\/jp/i.test(String(src||'').slice(0,16))
      ?exifNote(picHead(src,92000)):null;
    return e&&e.v>1&&e.v<9?e.v:1;
  }
  /* A picture's width and height as a browser shows it, read from its
     first bytes: a PNG, a GIF or a JPEG. [0,0] when they do not say. */
  function picSizeIn(b){
    function n(i,le){return le?b[i]|(b[i+1]<<8):(b[i]<<8)|b[i+1];}
    if(!b||b.length<24) return [0,0];
    if(b[0]===0x89&&b[1]===0x50)
      return [n(16)*65536+n(18),n(20)*65536+n(22)];
    if(b[0]===0x47&&b[1]===0x49) return [n(6,1),n(8,1)];
    for(var i=2;b[0]===0xFF&&b[1]===0xD8&&i+9<b.length&&b[i]===0xFF;){
      var t=b[i+1];
      if(t===0xFF){i++;continue;}
      if(t>=0xC0&&t<=0xCF&&t!==0xC4&&t!==0xC8&&t!==0xCC){
        var e=exifNote(b),side=e&&e.v>4&&e.v<9;
        return side?[n(i+5),n(i+7)]:[n(i+7),n(i+5)];
      }
      i+=2+n(i+2);
    }
    return [0,0];
  }
  /* a photo drawn the way up a browser shows it; any other picture as it
     is. A promise of its data address. */
  function picUpright(src){
    if(picNote(src)===1) return Promise.resolve(src);
    return spLoad(src).then(function(im){
      var cv=document.createElement('canvas');
      cv.width=im.naturalWidth;cv.height=im.naturalHeight;
      cv.getContext('2d').drawImage(im,0,0);
      return cv.toDataURL('image/jpeg',0.92);
    }).catch(function(){return src;});
  }
  /* every such photo in what is about to be written (nested lists and
     objects), one after another: a photo is large while it is drawn. null
     when there is none, else a promise. */
  function picsUpright(what){
    var hits=[],made=new Map(),been=new Set();
    (function walk(o){
      if(!o||typeof o!=='object'||o.nodeType||been.has(o)) return;
      been.add(o);
      Object.keys(o).forEach(function(k){
        var v=o[k];
        if(typeof v!=='string') walk(v);
        else if(v.slice(0,13)==='data:image/jp'){
          if(!made.has(v)) made.set(v,picNote(v)>1?'':v);
          if(!made.get(v)) hits.push({o:o,k:k,v:v});
        }
      });
    })(what);
    if(!hits.length) return null;
    return hits.reduce(function(p,h){
      return p.then(function(){return made.get(h.v)||picUpright(h.v);})
        .then(function(u){made.set(h.v,u);h.o[h.k]=u;});
    },Promise.resolve());
  }
  function picCropCutDeck(){
    return picSmallList(pres).filter(function(it){
      return picCropHides(it.a)&&picCuttable(it.a);});
  }
  function picCropCutSel(){
    var s=pres.slides[cur],an=(s&&s.annots)||[];
    return selIdxs().map(function(i){return {a:an[i],s:s};})
      .filter(function(it){return picCropHides(it.a)&&picCuttable(it.a);});
  }
  function picCropDelete(every){
    if(picSmallBusy){toast('Already working out a saving');return;}
    if(cropMode) setCropMode(false);   /* the trim is the window first */
    var list=every?picCropCutDeck():picCropCutSel();
    if(!list.length){
      toast(every?'No picture in this presentation has a cropped region'
        :'The selected picture has no cropped region');
      return;
    }
    picSmallBusy=true;
    var found=[];
    list.reduce(function(p,it){
      return p.then(function(){
        return picSmallOne(it.a,{cut:1,crop:true,webp:'keep'},pageOf(it.s))
          .then(function(r){if(r) found.push({a:it.a,r:r});});
      });
    },Promise.resolve()).then(function(){
      picSmallBusy=false;
      if(!found.length){toast('No cropped region could be deleted');return;}
      var n=found.length,before=0,after=0;
      found.forEach(function(f){before+=f.r.before;after+=f.r.after;});
      var pics=n===1?'1 picture':n+' pictures';
      function go(){
        histSettle();
        found.forEach(function(f){
          if(f.a.src.length!==f.r.before) return;
          picSmallPut(f.a,f.r);
          delete f.a.pf;
        });
        markDirty();renderSlide();showFmt();
        if(typeof imgPaneRefresh==='function') imgPaneRefresh();
        toast('Cropped regions deleted from '+pics+': '
          +partFmtBytes(before)+' → '+partFmtBytes(after),7000);
      }
      if(!every){go();return;}
      askYes({title:'Delete the cropped regions of '+pics+'?',
        what:'What the crop hides is taken out of '+(n===1?'the picture'
          :'each picture')+', and the slides look the same. The '+pics
          +' go'+(n===1?'es':'')+' from '+partFmtBytes(before)+' to '
          +partFmtBytes(after)+'.',
        ok:'Delete the cropped regions',okIc:'trash',cancel:'Not now'},
        function(y){if(y===true) go();});
    },function(){picSmallBusy=false;});
  }
  /* A new picture made smaller as it is added (File size's switch, off by
     default): resolution fitted to its box and WebP at 90%, never its
     crop, which a new picture does not have yet. */
  function picSmallNew(a,s){
    if(typeof fszSmallNew!=='function'||!fszSmallNew()||!picSmallable(a))
      return;
    var pg=pageOf(s);
    picSmallOne(a,{crop:false,fit:true,webp:'near'},pg).then(function(r){
      if(!r||a.src.length!==r.before) return;
      picSmallPut(a,r);
      markDirty(true);
      if(!deckEl.hidden&&(!s||s===pres.slides[cur])) renderSlide();
    });
  }
  /* ---- Free crop: draw the outline ----
     A lasso over the selected picture. Points are collected in percent
     of the item's own box, as all geometry in this format is, so a drawn
     crop survives a resize, a page-size change and an export without
     conversion.

     It runs on an overlay over the annot layer rather than through the
     canvas mousedown handler, which already deals with selection,
     marquee, resize, rotate, group entry and eight tools. Points are
     thinned by a fixed minimum spacing, which is enough at clip-path
     sizes. */
  var freeArm=null;
  /* a pointer as percent of an object's own box (`r` and `lr`: the box and
     the slide on screen), its turn undone about the box's centre */
  function boxPoint(a,r,lr,ev){
    var bw=((a.w||30)/100*lr.width)||1,bh=((a.h||24)/100*lr.height)||1;
    var th=-(+a.rot||0)*Math.PI/180;
    var dx=ev.clientX-r.left-r.width/2,dy=ev.clientY-r.top-r.height/2;
    return [(dx*Math.cos(th)-dy*Math.sin(th)+bw/2)/bw*100,
      (dx*Math.sin(th)+dy*Math.cos(th)+bh/2)/bh*100];
  }
  /* ...and as percent of the picture in the box, which its flips mirror (a
     notebook figure is cut before its picture is flipped) */
  function boxMirror(a,p){
    var m=a.k==='image';
    return [m&&a.flipH?100-p[0]:p[0],m&&a.flipV?100-p[1]:p[1]];
  }
  /* is the selected picture cut to an outline drawn by hand? It has no edge
     to drag, so Crop draws the outline again. */
  function cropDrawn(){
    var s=pres.slides[cur],a=typeof selAnnot==='number'&&s
      ?(s.annots||[])[selAnnot]:null;
    return !!(a&&a.crop&&a.crop.path);
  }
  /* a trim takes a drawn outline's place: the trim begins, on the whole
     picture */
  function cropOutlineOff(){
    if(!cropDrawn()) return;
    fmtApply(function(a){
      if(!a.crop) return;
      delete a.crop.path;
      if(!Object.keys(a.crop).length) delete a.crop;
    });
    setCropMode(true);
  }
  /* What takes the drag, for a drawn outline and for the callout's box: a
     dim sheet over the slide, with its hint. A picture on a board may stand
     anywhere, so there the sheet lies over what is in view, and sbPlace
     lays it again as the view moves. */
  function lassoSheet(ov,says){
    var sh=document.createElement('div');sh.className='cl-sheet';
    var hint=document.createElement('div');hint.className='cl-hint';
    hint.textContent=says;
    sh.appendChild(hint);ov.appendChild(sh);
  }
  function lassoLay(){
    var sh=stage.querySelector('.crop-lasso>.cl-sheet');
    if(!sh||!isStarboard()) return;
    var v=sbViewRect();
    sh.style.left=v.x+'%';sh.style.top=v.y+'%';
    sh.style.width=v.w+'%';sh.style.height=v.h+'%';
  }
  function armFreeCrop(){
    /* a trim in hand ends first: the outline is on the frame it leaves */
    if(cropMode) setCropMode(false);
    var s=pres.slides[cur];
    var idx=(typeof selAnnot==='number')?selAnnot:null;
    var a=(idx!=null)&&(s&&s.annots||[])[idx];
    if(!a||(a.k!=='image'&&a.k!=='cell')){
      toast('Select a picture or a figure first');
      return;
    }
    var layer=stage.querySelector('.annot-layer');
    var host=layer&&layer.querySelector('.an-item[data-idx="'+idx+'"]');
    if(!layer||!host){toast('Select a picture or a figure first');return;}
    if(freeArm) endFreeCrop(false);
    var ov=document.createElement('div');
    ov.className='crop-lasso';
    var svg=document.createElementNS(SVGNS,'svg');
    svg.setAttribute('class','cl-ink');
    svg.setAttribute('preserveAspectRatio','none');
    svg.setAttribute('viewBox','0 0 100 100');
    var path=document.createElementNS(SVGNS,'polygon');
    path.setAttribute('class','cl-poly');
    svg.appendChild(path);
    lassoSheet(ov,'Drag around what you want to keep. Esc stops');
    ov.appendChild(svg);
    layer.appendChild(ov);
    lassoLay();
    /* the whole picture shows while an outline is drawn again */
    host.classList.add('an-outlining');
    freeArm={idx:idx,ov:ov,poly:path,pts:[],ink:[],host:host,layer:layer};
    var box=host.getBoundingClientRect(),page=layer.getBoundingClientRect();
    function push(ev){
      var p=boxMirror(a,boxPoint(a,box,page,ev));
      var pts=freeArm.pts,last=pts[pts.length-1];
      if(last&&Math.abs(last[0]-p[0])<1.2&&Math.abs(last[1]-p[1])<1.2)
        return;
      pts.push([Math.max(-5,Math.min(105,p[0])),
                Math.max(-5,Math.min(105,p[1]))]);
      /* the line itself is drawn over the slide, under the pointer */
      freeArm.ink.push(
        ((ev.clientX-page.left)/(page.width||1)*100).toFixed(2)+','
        +((ev.clientY-page.top)/(page.height||1)*100).toFixed(2));
      freeArm.poly.setAttribute('points',freeArm.ink.join(' '));
    }
    ov.addEventListener('pointerdown',function(ev){
      if(ev.button) return;
      ev.preventDefault();ev.stopPropagation();
      box=host.getBoundingClientRect();page=layer.getBoundingClientRect();
      freeArm.pts=[];freeArm.ink=[];freeArm.drawing=1;
      try{ov.setPointerCapture(ev.pointerId);}catch(e){}
      push(ev);
    });
    ov.addEventListener('pointermove',function(ev){
      if(!freeArm||!freeArm.drawing) return;
      ev.preventDefault();push(ev);
    });
    ov.addEventListener('pointerup',function(ev){
      if(!freeArm||!freeArm.drawing) return;
      ev.preventDefault();ev.stopPropagation();
      freeArm.drawing=0;
      endFreeCrop(true);
    });
    toast('Drag around the part of the picture you want to keep');
  }
  function endFreeCrop(commit){
    if(!freeArm) return;
    var f=freeArm; freeArm=null;
    if(f.ov&&f.ov.parentNode) f.ov.parentNode.removeChild(f.ov);
    if(f.host) f.host.classList.remove('an-outlining');
    if(!commit) return;
    if(f.pts.length<3){
      toast('Outline too small to crop');
      return;
    }
    var s=pres.slides[cur],a=(s&&s.annots||[])[f.idx];
    if(!a) return;
    a.crop=a.crop||{};
    a.crop.path=f.pts.map(function(p){
      return [Math.round(p[0]*100)/100,Math.round(p[1]*100)/100];});
    markDirty();
    var l=stage.querySelector('.annot-layer');
    if(l){renderAnnots(l,s);selectAnnot(l,f.idx);}
    toast('Cropped to shape');
  }
  /* ---- Zoom callout ----
     Drag a box on the picture and three grouped things appear: an
     outline where you dragged, a second picture wearing that box as its
     window (a.win) to show the part enlarged, and a line between them.
     The callout arrives with a Grow, on a build of its own. It uses an
     overlay like free crop. */
  var zcArm=null;
  function armZoomCall(){
    var s=pres.slides[cur];
    var idx=(typeof selAnnot==='number')?selAnnot:null;
    var a=(idx!=null)&&(s&&s.annots||[])[idx];
    if(!a||a.k!=='image'||!a.src){toast('Select a picture first');return;}
    var layer=stage.querySelector('.annot-layer');
    var host=layer&&layer.querySelector('.an-item[data-idx="'+idx+'"]');
    if(!layer||!host){toast('Select a picture first');return;}
    if(zcArm) endZoomCall(false);
    var ov=document.createElement('div');
    ov.className='crop-lasso';
    var box=document.createElement('div');box.className='zc-box';
    box.hidden=true;
    lassoSheet(ov,'Drag a box over the part to enlarge. Esc stops');
    ov.appendChild(box);
    layer.appendChild(ov);
    lassoLay();
    zcArm={idx:idx,ov:ov,box:box,host:host,layer:layer,p0:null,p1:null};
    var hr=host.getBoundingClientRect(),lr=layer.getBoundingClientRect();
    function at(ev){
      return boxPoint(a,hr,lr,ev).map(function(v){
        return Math.max(0,Math.min(100,v));});
    }
    function paint(){
      var r=zcRegion(); if(!r||!r.w||!r.h){box.hidden=true;return;}
      var aw=a.w||30,ah=a.h||24,p=anchorPos(a,aw,ah);
      box.hidden=false;
      box.style.left=(p.x+aw*r.x/100)+'%';
      box.style.top=(p.y+ah*r.y/100)+'%';
      box.style.width=(aw*r.w/100)+'%';
      box.style.height=(ah*r.h/100)+'%';
      /* turned with the picture, about the picture's centre */
      box.style.transform=a.rot?'rotate('+(+a.rot)+'deg)':'';
      box.style.transformOrigin=((50-r.x)/r.w*100)+'% '
        +((50-r.y)/r.h*100)+'%';
    }
    /* held to the end of the drag, which may be past the slide's edge */
    ov.addEventListener('pointerdown',function(ev){
      if(ev.button) return;
      ev.preventDefault();ev.stopPropagation();
      hr=host.getBoundingClientRect();lr=layer.getBoundingClientRect();
      try{ov.setPointerCapture(ev.pointerId);}catch(e){}
      zcArm.p0=at(ev);zcArm.p1=zcArm.p0;paint();
    });
    ov.addEventListener('pointermove',function(ev){
      if(!zcArm||!zcArm.p0) return;
      zcArm.p1=at(ev);paint();
    });
    ov.addEventListener('pointerup',function(ev){
      if(!zcArm||!zcArm.p0) return;
      ev.preventDefault();ev.stopPropagation();
      zcArm.p1=at(ev);endZoomCall(true);
    });
    document.addEventListener('keydown',zcKey,true);
  }
  function zcRegion(){
    if(!zcArm||!zcArm.p0||!zcArm.p1) return null;
    var x=Math.min(zcArm.p0[0],zcArm.p1[0]),y=Math.min(zcArm.p0[1],zcArm.p1[1]);
    var w=Math.abs(zcArm.p1[0]-zcArm.p0[0]),h=Math.abs(zcArm.p1[1]-zcArm.p0[1]);
    return {x:x,y:y,w:w,h:h};
  }
  function zcKey(e){
    /* the slide was drawn again, or left, with the box still to draw */
    if(!zcArm||!zcArm.ov.isConnected){
      zcArm=null;document.removeEventListener('keydown',zcKey,true);return;}
    if(e.key==='Escape'){e.preventDefault();e.stopPropagation();endZoomCall(false);}
  }
  function endZoomCall(commit){
    if(!zcArm) return;
    var z=zcArm; zcArm=null;
    document.removeEventListener('keydown',zcKey,true);
    if(z.ov&&z.ov.parentNode) z.ov.parentNode.removeChild(z.ov);
    if(!commit) return;
    var r=zcRegionOf(z);
    if(!r||r.w<3||r.h<3){
      toast('That box is too small to enlarge');
      return;
    }
    /* kept to the picture, which may stand in a wider or taller frame */
    var s=pres.slides[cur],a=s&&(s.annots||[])[z.idx];
    var lie=picInBox(a,z.host.querySelector('.an-imgel'));
    var x=Math.max(r.x,lie.x),y=Math.max(r.y,lie.y);
    r={x:x,y:y,w:Math.min(r.x+r.w,lie.x+lie.w)-x,
      h:Math.min(r.y+r.h,lie.y+lie.h)-y};
    if(!(r.w>0&&r.h>0)){
      toast('Draw the box on the picture');
      return;
    }
    makeZoomCallout(z.idx,r,lie);
  }
  /* where the picture stands in its box, in percent of the box: all of it,
     or less where the two are not the same shape */
  function picInBox(a,im){
    var fit=!a||a.win?'fill':(im&&getComputedStyle(im).objectFit)||'contain';
    var nw=im&&im.naturalWidth,nh=im&&im.naturalHeight;
    if(!/^(contain|cover)$/.test(fit)||!nw||!nh)
      return {x:0,y:0,w:100,h:100};
    var pg=pageOf().mm,k=(nw/nh)/((a.w||30)*pg[0]/((a.h||24)*pg[1]));
    var wide=(fit==='contain')===(k>1);
    var w=wide?100:k*100,h=wide?100/k:100;
    return {x:(100-w)/2,y:(100-h)/2,w:w,h:h};
  }
  function zcRegionOf(z){
    var x=Math.min(z.p0[0],z.p1[0]),y=Math.min(z.p0[1],z.p1[1]);
    return {x:Math.round(x*10)/10,y:Math.round(y*10)/10,
      w:Math.round(Math.abs(z.p1[0]-z.p0[0])*10)/10,
      h:Math.round(Math.abs(z.p1[1]-z.p0[1])*10)/10};
  }
  /* `win`: the part boxed, in percent of the frame as it is seen; `lie`:
     where the picture stands in the frame (picInBox) */
  function makeZoomCallout(idx,win,lie){
    var s=pres.slides[cur],a=s&&s.annots&&s.annots[idx];
    if(!a) return;
    lie=lie||{x:0,y:0,w:100,h:100};
    var page=pageOf(),pw=page.mm[0],ph=page.mm[1];
    var aw=a.w||30,ah=a.h||24,ap=anchorPos(a,aw,ah);
    /* The picture's centre. Of a box turned as the picture is: half the
       room it takes, and how far its edge is straight across (ex) and
       straight down (ey) from its centre. */
    var acx=ap.x+aw/2,acy=ap.y+ah/2,q=(+a.rot||0)*Math.PI/180;
    function half(w,h){
      var c=Math.abs(Math.cos(q)),n=Math.abs(Math.sin(q));
      var u=h*ph/pw,v=w*pw/ph;
      return {x:(w*c+u*n)/2,y:(h*c+v*n)/2,
        ex:Math.min(w/c,u/n)/2,ey:Math.min(h/c,v/n)/2};
    }
    /* the window's shape in millimetres, so the callout's box has the
       same shape and the picture is not stretched into it */
    var wmm=aw/100*pw*win.w/100,hmm=ah/100*ph*win.h/100;
    var wc=Math.max(12,Math.min(34,aw*0.6));
    var hc=(wc/100*pw*(hmm/wmm))/ph*100;
    if(hc>60){hc=60;wc=(hc/100*ph*(wmm/hmm))/pw*100;}
    var P=half(aw,ah),K=half(wc,hc),gap=2,cx,cy,side;
    if(isStarboard()||acx+P.x+gap+2*K.x<=100){
      cx=acx+P.x+gap+K.x;side='right';}
    else if(acx-P.x-gap-2*K.x>=0){cx=acx-P.x-gap-K.x;side='left';}
    else {cx=Math.max(0,Math.min(100-2*K.x,acx-P.x))+K.x;side='below';}
    cy=(side==='below')?Math.min(100-2*K.y,acy+P.y+gap)+K.y
      :pageKeep(acy-K.y,0,100-2*K.y)+K.y;
    var rw=aw*win.w/100,rh=ah*win.h/100,R=half(rw,rh);
    var d=cropTurn({rot:a.rot},aw*(win.x+win.w/2-50)/100,
      ah*(win.y+win.h/2-50)/100,pw/ph),rx=acx+d.x,ry=acy+d.y;
    var col='#39a9c0';
    var outline={k:'rect',x:rx-rw/2,y:ry-rh/2,w:rw,h:rh,color:col};
    outline.sw=SW_DEFAULT;
    /* The box dragged is in percent of the frame; the window is in percent
       of the picture, mirrored with its flips. A cropped picture is itself
       a window onto its source, so the callout's window is that part of
       the part it already shows. */
    var cwin={x:(win.x-lie.x)/lie.w*100,y:(win.y-lie.y)/lie.h*100,
      w:win.w/lie.w*100,h:win.h/lie.h*100};
    if(a.flipH) cwin.x=100-cwin.x-cwin.w;
    if(a.flipV) cwin.y=100-cwin.y-cwin.h;
    var sw0=a.win&&a.win.w>0&&a.win.h>0?a.win:null;
    if(sw0) cwin={x:(sw0.x||0)+cwin.x*sw0.w/100,
      y:(sw0.y||0)+cwin.y*sw0.h/100,
      w:cwin.w*sw0.w/100,h:cwin.h*sw0.h/100};
    var call={k:'image',x:cx-wc/2,y:cy-hc/2,w:wc,h:hc,src:picSrc(a,s),
      win:{x:cropRound(cwin.x),y:cropRound(cwin.y),w:cropRound(cwin.w),
        h:cropRound(cwin.h)},
      anim:{type:'zoom',order:nextAnimOrder(s)}};
    /* the same picture: its corrections, its flips, and where it came
       from, so a Refresh reaches both */
    ['okey','alt','pfx','flipH','flipV','pf','fkey','fname','psrc','ppath']
      .forEach(function(k){
        if(a[k]!=null) call[k]=typeof a[k]==='object'?deep(a[k]):a[k];});
    if(a.rot) outline.rot=call.rot=a.rot;
    var line=(side==='right')
      ?{k:'arrow',x1:rx+R.ex,y1:ry,x2:cx-K.ex,y2:cy}
      :(side==='left')
      ?{k:'arrow',x1:rx-R.ex,y1:ry,x2:cx+K.ex,y2:cy}
      :{k:'arrow',x1:rx,y1:ry+R.ey,x2:cx,y2:cy-K.ey};
    line.nohead=1;line.color=col;line.sw=SW_DEFAULT;
    var gid=nextGrp(s);
    outline.grp=gid;line.grp=gid;call.grp=gid;
    s.annots.push(outline);s.annots.push(line);s.annots.push(call);
    markDirty();
    var l=stage.querySelector('.annot-layer');
    if(l){renderAnnots(l,s);selectAnnot(l,s.annots.length-1);}
    if(typeof renderFilm==='function') renderFilm();
    toast('Zoom callout added');
  }
  /* ---- Pictures that zoom together ----
     a.sync is a per-slide number, like a.grp: pictures with the same one
     come up side by side when any of them is enlarged in the show. The
     button links the selection, or unlinks it when it is already one
     set. */
  function syncIdxs(){
    var s=pres.slides[cur];
    return selIdxs().filter(function(i){
      var a=(s&&s.annots||[])[i];
      return a&&(a.k==='image'||a.k==='cell');});
  }
  /* the next number free on slide `s` */
  function nextSync(s){
    return (s.annots||[]).reduce(function(n,a){
      return a&&a.sync>=n?a.sync+1:n;},0);
  }
  function linkZoomSel(){
    var s=pres.slides[cur],idxs=syncIdxs();
    if(idxs.length<2){toast('Select two or more pictures first');return;}
    var first=s.annots[idxs[0]].sync;
    var same=first!=null&&idxs.every(function(i){
      return s.annots[i].sync===first;});
    if(same){
      idxs.forEach(function(i){delete s.annots[i].sync;});
      toast('These no longer zoom together');
    } else {
      var next=nextSync(s);
      idxs.forEach(function(i){s.annots[i].sync=next;});
      toast(idxs.length+' pictures zoom together');
    }
    markDirty();
    var l=stage.querySelector('.annot-layer');
    if(l){renderAnnots(l,s);paintSel(l);}
    pictureSync();
  }
  function pictureSync(){
    var b=$('#fmt-linkzoom'); if(!b) return;
    var s=pres.slides[cur],idxs=syncIdxs();
    b.disabled=idxs.length<2;
    var first=idxs.length?s.annots[idxs[0]].sync:null;
    var on=idxs.length>=2&&first!=null&&idxs.every(function(i){
      return s.annots[i].sync===first;});
    b.setAttribute('aria-pressed',on.toString());
    b.title=on?'Stop these getting bigger together'
      :'Select two or more pictures first';
  }
  /* how far one edge's trim may go: up to the opposite edge's trim, less
     the sliver of picture that must remain */
  var CROP_KEEP=4;
  function cropRoom(a,side){
    var opp={t:'b',b:'t',l:'r',r:'l'}[side];
    var o=(a&&a.crop&&+a.crop[opp])||0;
    return Math.max(0,100-o-CROP_KEEP);
  }
  function mkCropHandles(host,layer,s2,idx){
    var a=s2.annots[idx]; if(!a) return;
    /* the whole picture, faint, under the part being kept */
    var gsrc=a.k==='image'&&!a.win?picSrc(a,s2):'';
    if(gsrc){
      var gh=document.createElement('img');
      gh.className='an-crop-ghost';gh.src=gsrc;gh.alt='';gh.draggable=false;
      gh.setAttribute('aria-hidden','true');
      /* The ghost is fitted the way the picture is (contained in the
         box, not covering it), so a picture of another shape than its box
         gets a matching ghost. */
      var real=host.querySelector('.an-imgel');
      if(real){
        var rcs=getComputedStyle(real);
        gh.style.objectFit=rcs.objectFit;
        gh.style.objectPosition=rcs.objectPosition;
      }
      host.insertBefore(gh,host.firstChild);
    }
    /* A grip is named for the edge it sits on; the inset it writes is the
       picture's own, which a flip mirrors. */
    function msd(v){
      if(a.flipH&&(v==='l'||v==='r')) return v==='l'?'r':'l';
      if(a.flipV&&(v==='t'||v==='b')) return v==='t'?'b':'t';
      return v;
    }
    /* a corner grip trims the two edges it joins */
    ['t','r','b','l','tl','tr','bl','br'].forEach(function(side){
      var h=document.createElement('div');
      h.className='an-crop-h an-crop-'+side;
      var c2=a.crop||{};
      /* Each grip sits at the middle of the part kept: the side grips half
         way down the kept part, the top and bottom grips half way across
         it. A grip is redrawn on every move, so each follows the others'
         trims. */
      var cl=+c2[msd('l')]||0,cr=+c2[msd('r')]||0,
        ct=+c2[msd('t')]||0,cb=+c2[msd('b')]||0;
      if(side==='t'||side==='b') h.style.left=(cl+(100-cl-cr)/2)+'%';
      if(side==='l'||side==='r') h.style.top=(ct+(100-ct-cb)/2)+'%';
      var on=side.split('');
      on.forEach(function(e){
        h.style[{t:'top',b:'bottom',l:'left',r:'right'}[e]]
          ={t:ct,b:cb,l:cl,r:cr}[e]+'%';});
      h.title='Trim the '+on.map(function(e){
        return {t:'top',r:'right',b:'bottom',l:'left'}[e];}).join(' ')
        +(on.length>1?' corner':' edge');
      h.addEventListener('pointerdown',function(ev){
        ev.stopPropagation();ev.preventDefault();
        /* the rect first: the shape-drop below re-renders and detaches
           this host, and a detached rect is all zeros. clip-path does not
           affect layout, so the captured rect stays valid for the drag. */
        /* The pointer in the box's own frame, unturned: the box's
           centre is its outline's centre, and its size is its share of
           the page. A shape crop stays, cut inside the trim. */
        var r=host.getBoundingClientRect(),lr=layer.getBoundingClientRect();
        var cx=r.left+r.width/2,cy=r.top+r.height/2;
        var bw=(a.w||30)/100*lr.width,bh=(a.h||24)/100*lr.height;
        var th=-(+a.rot||0)*Math.PI/180;
        function mv(e2){
          var dx=e2.clientX-cx,dy=e2.clientY-cy;
          var lx=(dx*Math.cos(th)-dy*Math.sin(th)+bw/2)/bw*100,
            ly=(dx*Math.sin(th)+dy*Math.cos(th)+bh/2)/bh*100;
          a.crop=a.crop||{};
          on.forEach(function(e){
            var v=e==='t'?ly:e==='b'?100-ly:e==='l'?lx:100-lx,key=msd(e);
            /* A handle may go up to the opposite trim, leaving CROP_KEEP
               percent of the picture. */
            v=Math.max(0,Math.min(cropRoom(a,key),Math.round(v*10)/10));
            if(v) a.crop[key]=v; else delete a.crop[key];
          });
          renderAnnots(layer,s2);paintSel(layer);
        }
        function up(){
          document.removeEventListener('pointermove',mv);
          document.removeEventListener('pointerup',up);
          if(a.crop&&!a.crop.shape&&!a.crop.t&&!a.crop.r
            &&!a.crop.b&&!a.crop.l) delete a.crop;
          markDirty();
          renderAnnots(layer,s2);paintSel(layer);
        }
        document.addEventListener('pointermove',mv);
        document.addEventListener('pointerup',up);
      });
      host.appendChild(h);
    });
  }
  /* ...on the CARET, not on the button: the button is the trim now */
  wireFloatDropdown('fmt-cropwrap','fmt-crop-caret','fmt-crop-menu',
    CROP_SHAPES,'shape',function(shape){
      fmtApply(function(a){
        a.crop=a.crop||{};
        delete a.crop.path;   /* the shape picked takes a drawn one's place */
        if(shape==='rect'){
          delete a.crop.shape;
          if(!(a.crop.t||a.crop.r||a.crop.b||a.crop.l)) delete a.crop;
        } else a.crop.shape=shape;
      });
    },cropIcon);
  /* ---- Rectangular trim ----
     Four steppers in the crop menu, live on the selection, over the
     t/r/b/l inset percentages in the model. ---- */
  (function(){
    var menu=$('#fmt-crop-menu'),btn=$('#fmt-crop-caret');
    if(!menu||!btn) return;
    /* the button itself arms the trim; the menu has no row for it */
    var cb=$('#fmt-crop');
    if(cb) cb.addEventListener('click',function(e){
      e.stopPropagation();
      overlayHide(menu);
      if(!cropMode&&cropDrawn()){armFreeCrop();return;}
      setCropMode(!cropMode);
    });
    /* Draw the outline by hand: the shape gallery's presets cannot follow
       an irregular edge. */
    var fc=document.createElement('button');fc.type='button';
    fc.className='dbtn vw-opt';
    fc.innerHTML=bic('pen')+'<span>Draw the crop yourself</span>';
    fc.title='Drag around the part to keep';
    fc.addEventListener('click',function(e){
      e.stopPropagation();
      overlayHide(menu);
      armFreeCrop();
    });
    menu.insertBefore(fc,menu.firstChild);
    menuLine(menu);
    menuHead(menu,'Trim the edges (%)');
    var row=document.createElement('div');row.className='crop-inset';
    var SIDES=[['t','top'],['r','right'],['b','bottom'],['l','left']];
    var inputs={};
    SIDES.forEach(function(p){
      var inp=document.createElement('input');
      inp.type='number';inp.min='0';inp.max=String(100-CROP_KEEP);
      inp.step='1';
      inp.placeholder='0';
      inp.title='Trim the '+p[1]+' edge (% of the frame)';
      inp.addEventListener('click',function(e){e.stopPropagation();});
      inp.addEventListener('input',function(){
        var v0=Math.max(0,parseFloat(inp.value)||0);
        if(cropDrawn()&&!v0) return;
        cropOutlineOff();
        fmtApply(function(a){
          a.crop=a.crop||{};
          var v=Math.min(v0,cropRoom(a,p[0]));
          if(v) a.crop[p[0]]=v; else delete a.crop[p[0]];
          if(!a.crop.shape&&!a.crop.t&&!a.crop.r&&!a.crop.b&&!a.crop.l)
            delete a.crop;
        },true);              /* live preview, no history */
      });
      /* the gesture's END (blur / spinner release) commits one entry */
      inp.addEventListener('change',function(){
        fmtApply(function(){});
      });
      var f=document.createElement('label');f.className='ci-field';
      var fl=document.createElement('span');
      fl.textContent=p[1].charAt(0).toUpperCase()+p[1].slice(1);
      f.appendChild(fl);f.appendChild(inp);
      inputs[p[0]]=inp;row.appendChild(f);
    });
    menu.appendChild(row);
    function act(ic,words,title,fn){
      var b=document.createElement('button');b.type='button';
      b.className='dbtn vw-opt ci-act';
      b.innerHTML=bic(ic)+'<span>'+words+'</span>';
      b.title=title;
      b.addEventListener('click',function(e){e.stopPropagation();fn();});
      return b;
    }
    /* Reset removes everything: trim, shape and drawn outline. The
       picture itself is never altered, so nothing is lost. */
    var rs=act('reset','Remove the crop','Show the whole picture again',function(){
      fmtApply(function(a){
        /* a finished trim lives in the window, so Reset also puts the
           window back to the whole picture */
        if(a.k==='image') cropUnbake(a);
        if(a.crop) delete a.crop;
      });
      sync();
    });
    rs.classList.add('ci-reset');
    /* permanent removal (picCropDelete) */
    var dl=act('trash','Delete the cropped regions',
      'Make the file smaller',
      function(){overlayHide(menu);picCropDelete(false);});
    var da=act('trash','Delete the cropped regions of every picture',
      'Make the file smaller',
      function(){overlayHide(menu);picCropDelete(true);});
    /* ---- The frame's shape ----
       A row of ratios: each trims two opposite edges, centred, so the box
       shows that shape of the picture. */
    menuHead(menu,'Trim to a frame');
    var ar=document.createElement('div');ar.className='crop-inset crop-aspect';
    [['16:9',16/9],['4:3',4/3],['1:1',1],['3:2',1.5],['2:3',2/3]]
      .forEach(function(pr){
        var b=document.createElement('button');b.type='button';
        b.className='dbtn';b.textContent=pr[0];
        b.title='Trim the edges so the frame is '+pr[0];
        b.addEventListener('click',function(e){
          e.stopPropagation();
          cropOutlineOff();
          var page=pageOf();
          fmtApply(function(a){
            var R=((a.w||30)/100*page.mm[0])/((a.h||24)/100*page.mm[1]);
            var c={};
            if(a.crop&&a.crop.shape) c.shape=a.crop.shape;
            if(R>pr[1]){c.l=c.r=Math.round((1-pr[1]/R)/2*1000)/10;}
            else {c.t=c.b=Math.round((1-R/pr[1])/2*1000)/10;}
            ['t','r','b','l'].forEach(function(k){
              if(c[k]!=null) c[k]=Math.min((100-CROP_KEEP)/2,c[k]);});
            a.crop=c;
          });
          sync();
        });
        ar.appendChild(b);
      });
    menu.appendChild(ar);
    var rl=menuLine(menu);
    menu.appendChild(rs);menu.appendChild(dl);menu.appendChild(da);
    /* the numbers say what the selection has now, and a row that removes
       is there while there is something for it to remove */
    function sync(){
      var s=pres.slides[cur]; if(!s) return;
      var a=annotByIdx(s,selAnnot)
        ||(selSet.length?s.annots[selSet[0]]:null);
      SIDES.forEach(function(p){
        var v=(a&&a.crop&&+a.crop[p[0]])||0;
        inputs[p[0]].value=v?String(Math.round(v*10)/10):'';
      });
      rs.disabled=!(a&&(a.crop||(a.k==='image'&&a.win)));
      dl.disabled=!picCropCutSel().length;
      da.disabled=!picCropCutDeck().length;
      [rs,dl,da].forEach(function(b){b.hidden=b.disabled;});
      rl.hidden=rs.hidden&&dl.hidden&&da.hidden;
    }
    /* the callout and the zoom link share a group */
    var zc=$('#fmt-zoomcall');
    if(zc) zc.addEventListener('click',function(e){
      e.stopPropagation();armZoomCall();});
    var lz=$('#fmt-linkzoom');
    if(lz) lz.addEventListener('click',function(e){
      e.stopPropagation();linkZoomSel();});
    /* opening the menu shows the selection's current trim on the whole
       picture, so it is the trim mode the Crop button opens (the numbers
       and the handles are one trim) */
    btn.addEventListener('click',function(){
      var s=pres.slides[cur]; if(!s) return;
      if(!cropMode&&typeof selAnnot==='number'&&!cropDrawn())
        setCropMode(true);
      sync();
    });
  })();
  /* ---- Reading order ----
     The one place the slide's sequence is authored. orderedIdx's sweep
     (top-to-bottom, left-to-right) is the default; this panel writes
     `sl.rord`, a list of oids first to last, and the resolver in
     35-arranging overlays it, so builds, figure numbers, flip matching
     and the review export all follow it.
     The overlay closes with Esc or the close button, not on a click away,
     because objects on the canvas must stay clickable while the numbers
     show. The number badges are CSS-gated on this panel being open, as
     the build bubbles are. */
  var rdDraw=null;       /* the open panel's rows, drawn anew */
  function rdClose(){
    var p=$('#rd-order'); if(p) p.remove();
    rdDraw=null;
    /* the badges' gate (deck.css), beside the panel it stands for */
    document.body.classList.remove('rd-order-on');
    document.removeEventListener('keydown',rdKey,true);
  }
  function rdKey(e){
    if(e.key!=='Escape') return;
    if(!$('#rd-order')) return;
    e.preventDefault();e.stopPropagation();rdClose();
  }
  /* The panel is of the slide on the stage: another slide, an undo or a new
     object is another list (renderSlide asks this). It goes with the
     editor. */
  function rdSync(){
    if(!rdDraw) return;
    if(mode==='edit') rdDraw(); else rdClose();
  }
  /* The reveal follows the reading order too. Quick animate writes both,
     so the arrows must as well: the clicks things arrive on (the ones in
     use, including ones shared by "with previous") are dealt back out to
     the slide's animated objects in the new reading order. */
  function rdAnimFollow(s2,ord){
    timelineWrite(s2,rdDeal(timelineOf(s2),ord));
  }
  /* PURE. `tl` is timelineOf's list of clicks. What has clicks of its own
     straight after it arrives, its next bullets or what it turns into,
     takes those along, and a bullet further on is not left before the
     first. An exit, a focus or a move stays on its click. */
  function rdDeal(tl,ord){
    var at={},run={},put=[],out=[];
    var keep=tl.map(function(c,k){return c.filter(function(q){
      if(!(q.k==='in'||q.k==='p')||q.i in at) return true;
      at[q.i]=k;run[q.i]=[[q]];
      return false;});});
    tl.forEach(function(c,k){
      function own(q){return at[q.i]===k&&(q.k==='p'||q.k==='step');}
      for(var n=k+1;tl[n]&&tl[n].length&&tl[n].every(own);n++){
        tl[n].forEach(function(q){
          (run[q.i][n-k]||(run[q.i][n-k]=[])).push(q);});
        keep[n]=[];
      }
    });
    var who=ord.filter(function(i){return i in at;});
    who=who.concat(Object.keys(at).map(Number).filter(function(i){
      return who.indexOf(i)<0;}));
    who.map(function(i){return at[i];}).sort(function(x,y){return x-y;})
      .forEach(function(k,j){
        var i=who[j];
        for(var n=at[i]+1;n<=k;n++) keep[n]=keep[n].filter(function(q){
          if(q.i!==i||q.k!=='p') return true;
          run[i].push([q]);
          return false;});
        (put[k]||(put[k]=[])).push(run[i]);
      });
    keep.forEach(function(c,k){
      var b=out.push(c)-1;
      (put[k]||[]).forEach(function(r){r.forEach(function(l,n){
        out[b+n]=(out[b+n]||[]).concat(l);});});
    });
    return out.filter(function(c){return c.length;});
  }
  function openReadingOrder(){
    rdClose();
    var s=pres.slides[cur];
    if(!s||!(s.annots||[]).length){
      toast('Put something on this slide first');
      return;
    }
    ensureOids(s);
    var p=document.createElement('div');
    p.className='sh-menu rd-order';p.id='rd-order';
    /* (a board is no slide, and nothing on it is animated) */
    var board=typeof isStarboard==='function'&&isStarboard();
    var head=menuHead(p,board?'order on the board':'order on this slide');
    var x=document.createElement('button');
    x.className='dbtn dc-icon rd-close';x.type='button';
    x.setAttribute('aria-label','Close');x.title='Close';
    x.innerHTML=bic('exit')||'\u2715';
    x.addEventListener('click',function(e){e.stopPropagation();
      rdClose();});
    head.appendChild(x);
    var note=document.createElement('div');note.className='rd-note';
    p.appendChild(note);
    var state=document.createElement('div');state.className='rd-state';
    var list=document.createElement('div');list.className='rd-list';
    p.appendChild(state);p.appendChild(list);
    var reset=document.createElement('button');
    reset.className='anim-mini wide rd-reset';
    reset.textContent='Back to automatic';
    reset.title='From top to bottom and left to right';
    reset.addEventListener('click',function(e){e.stopPropagation();
      var s2=pres.slides[cur]; if(!s2) return;
      delete s2.rord;
      rdAnimFollow(s2,orderedIdx(s2));
      changed();
      toast('The reading order is automatic again');
    });
    p.appendChild(reset);
    function rdRepaint(){
      var s2=pres.slides[cur],l=stage.querySelector('.annot-layer');
      if(l&&s2){renderAnnots(l,s2);paintSel(l);}
    }
    function move(pos,dir){
      var s2=pres.slides[cur]; if(!s2) return;
      ensureOids(s2);
      var ord=orderedIdx(s2);
      var to=pos+dir;
      if(to<0||to>=ord.length) return;
      var t=ord[pos];ord[pos]=ord[to];ord[to]=t;
      /* the full list every time: stale oids drop out, and what you
         see in the panel is exactly what is stored */
      s2.rord=ord.map(function(i){return s2.annots[i].oid;});
      rdAnimFollow(s2,ord);
      changed();
    }
    /* the clicks went along, so the thumbnail, the Animation pane and the
       Story are drawn again with the panel */
    function changed(){
      markDirty();rdRepaint();render2();
      repaintAnimation();animPaneSync();
    }
    function render2(){
      var s2=pres.slides[cur];
      /* what the order is for, and what a move here does to the clicks */
      note.textContent='Things are numbered and read out in this order.'
        +(board||!timelineOf(s2).length?''
          :' Moving one here moves its click too.');
      state.textContent=!(s2&&(s2.annots||[]).length)
        ?'Nothing here yet'
        :(Array.isArray(s2.rord)&&s2.rord.length)
        ?'Set by you. Anything added later comes last'
        :'Automatic: top to bottom, left to right';
      reset.hidden=!(s2&&Array.isArray(s2.rord)&&s2.rord.length);
      list.innerHTML='';
      var ord=s2?orderedIdx(s2):[];
      ord.forEach(function(idx,pos){
        var row=document.createElement('div');row.className='rd-row';
        var n=document.createElement('span');n.className='rd-num';
        n.textContent=(pos+1);row.appendChild(n);
        var lab=document.createElement('span');lab.className='rd-lab';
        lab.textContent=itemLabel(s2,idx);
        lab.title=lab.textContent;
        row.appendChild(lab);
        [['\u2191',-1,'Read this earlier'],
         ['\u2193',1,'Read this later']].forEach(function(m){
          var b=document.createElement('button');b.className='anim-mini';
          b.textContent=m[0];b.title=m[2];
          b.setAttribute('aria-label',m[2]);
          b.disabled=(m[1]<0?pos===0:pos===ord.length-1);
          b.addEventListener('click',function(e){e.stopPropagation();
            move(pos,m[1]);});
          row.appendChild(b);});
        list.appendChild(row);
      });
    }
    render2();
    rdDraw=render2;
    document.body.appendChild(p);
    /* in the corner of the slide's own room: clear of the ribbon, and of
       the tabs and the panel at the side */
    var rm=($('#deck-stagewrap')||stage).getBoundingClientRect();
    p.style.top=Math.max(8,rm.top+8)+'px';
    p.style.right=window.innerWidth-rm.right+6+Math.max(
      deckEl.classList.contains('rail-right')?42:2,
      parseFloat(getComputedStyle(stage).paddingRight)||0)+'px';
    /* the number badges show while this class is on; a body:has(#rd-order)
       selector re-checked the whole document on every DOM change */
    document.body.classList.add('rd-order-on');
    document.addEventListener('keydown',rdKey,true);
    rdRepaint();   /* badges are built on render; make them current */
  }
  window.SemDeckReadingOrder=openReadingOrder;
  /* Once per frame, at the new size. Rendering every item inside each
     resize event would draw at the page's old size, since the page is
     re-fitted later, and the frame would then render them all again
     through applyZoom (scheduleRibbonFit, the ribbon's resize
     listener). */
  window.addEventListener('resize',function(){
    if(deckEl.hidden) return;
    scheduleRibbonFit();
  });
  /* ---- Presenter view ----
     A second window holding what the audience must not see: notes, the
     next slide and a clock.

     It is a popup you drag to the other display, not an automatic
     placement: the Window Management API is Chromium-only and needs a
     permission prompt.

     The slides in it are real renders: buildSlideNode uses the same
     renderAnnots as every other output, so the view cannot drift from the
     screen. Sync is a BroadcastChannel where there is one and a storage
     event where there is not; state goes one way and commands the
     other. */
  var presWin=null,presCh=null,presStart=0,presPaused=0,presPauseAt=0;
  /* The clock starts with the talk, not when the presenter window opens,
     since the behind/ahead badge is read from it. Called from
     setUIMode's startingTalk branch, beside rehStart. */
  function presTimerStart(){
    presStart=Date.now();presPaused=0;presPauseAt=0;
    presFrom=0;presHad={};
  }
  /* ...and reads 0:00 again when the talk ends, for the next one */
  function presTimerStop(){
    if(!presStart) return;
    presStart=0;presPaused=0;presPauseAt=0;
    presenterPush();
  }
  /* the clock's seconds, from the state the window is handed. A window
     opened before Present has start 0, so it reads 0:00 until the talk
     starts instead of the time since the epoch. */
  function presElapsedSec(st,now){
    if(!st||!st.start) return 0;
    return Math.max(0,
      Math.round(((st.pauseAt||now)-st.start-st.paused)/1000));
  }
  function presNow(){
    return presElapsedSec({start:presStart,paused:presPaused,
      pauseAt:presPauseAt},Date.now());
  }
  /* A project's show goes from file to file on one clock, and each file's
     plan starts at nothing. presFrom is what the clock said when the file
     on screen began, or would have, had the show been on nothing else
     since; presHad is the time each file has had. */
  var presFrom=0,presHad={};
  function presFileOff(){presHad[pres.name]=presNow()-presFrom;}
  function presFileOn(){presFrom=presNow()-(presHad[pres.name]||0);}
  function presChannel(){
    if(presCh) return presCh;
    try{
      presCh=new BroadcastChannel('junoview-presenter:'+SCOPE);
      presCh.onmessage=function(e){presenterCommand(e.data);};
    }catch(err){presCh=null;}
    return presCh;
  }
  /* the other window asked for something */
  function presenterCommand(msg){
    if(!msg||msg.jv!=='cmd') return;
    /* a manual action in the presenter window counts as touching the
       show, as one on the screen does */
    if(/^(next|prev|goto|part)$/.test(msg.do)) advTouched();
    if(msg.do==='next') advance();
    else if(msg.do==='prev') backStep();
    else if(msg.do==='goto'&&typeof msg.n==='number') goFresh(msg.n);
    /* the part before or after, from the presenter window */
    else if(msg.do==='part'&&(msg.dir===1||msg.dir===-1)) partJump(msg.dir);
    else if(msg.do==='timer'){
      if(msg.act==='reset'){
        if(presPauseAt&&typeof narrPause==='function') narrPause(false);
        presTimerStart();rehResume();}
      else if(msg.act==='pause'&&!presPauseAt){
        presPauseAt=Date.now();rehPause();
        if(typeof narrPause==='function') narrPause(true);}
      else if(msg.act==='resume'&&presPauseAt){
        presPaused+=Date.now()-presPauseAt;presPauseAt=0;rehResume();
        if(typeof narrPause==='function') narrPause(false);}
      advHold();   /* the slide's time is held with the clock */
    }
    else if(msg.do==='late'){
      /* Just enough names the slides it skips */
      if(typeof runLate==='function')
        runLate(msg.only&&msg.only.length?true:lateFrom<0,msg.only);
    }
    /* black out the room's screen, and end the show, from here */
    else if(msg.do==='black'){
      if(typeof talkBlack==='function') talkBlack();
    }
    else if(msg.do==='white') talkBlack(null,true);
    else if(msg.do==='slide') talkBlack(false);
    else if(msg.do==='anims'){
      if(mode==='view') talkBuilds(!talkNoBuilds);
    }
    else if(msg.do==='times') advStopToggle();
    else if(msg.do==='end'){
      var xb=$('#deck-exit');
      if(xb) xb.click();
      return;
    }
    else if(msg.do==='closed'){presWin=null;return;}
    /* the laser or the magnifier, moved from the presenter window;
       nothing in the window changes, so nothing is redrawn */
    else if(msg.do==='point'){
      if(typeof talkPointAt==='function') talkPointAt(msg.tool,msg.x,msg.y);
      return;
    }
    presenterPush();
  }
  /* the scale that fits a buildSlideNode page into a box w by h */
  function slideNodeK(node,w,h){
    return Math.min(w/(parseFloat(node.style.width)||960),
      h/(parseFloat(node.style.height)||540));
  }
  /* one slide, rendered the way every other output renders it */
  /* `priv` is opt-in, so the default is the safe one: a render path added
     later shows nothing private unless it asks for it. */
  /* `rv` draws it at that click (0: as it arrives); left out, it is drawn
     fully built. It shows where things stand: nothing on it arrives. */
  function buildSlideNode(i,priv,rv){
    var sl=(pres.slides||[])[i];
    if(!sl) return null;
    var savedMode=mode,savedReveal=revealCount,savedCur=cur;
    var savedPriv=privCtx,savedRest=fxRest,savedTail=cascTail;
    var savedSel=selAnnot,savedSet=selSet;
    privCtx=!!priv;fxRest=true;
    selAnnot=null;selSet=[];   /* what is selected is the editor's */
    mode='view';revealCount=(rv==null?99999:rv);cur=i;
    var host=document.createElement('div');
    host.className='jvp-slidehost';
    host.style.cssText='position:fixed;left:-99999px;top:0;'
      +'width:960px;height:540px;';
    document.body.appendChild(host);
    /* [w, h] in pixels; left out, 540 tall in the slide's own page shape
       (slideNodeK fits it to a box) */
    var pg=pageOf(sl);
    var wh=arguments[3]||[Math.round(540*pg.aw/pg.ah)||960,540];
    host.style.width=wh[0]+'px';host.style.height=wh[1]+'px';
    var el=document.createElement('div');
    el.className='slide-copy '+((sl.layout==='title')?'slide slide-titlefree'
      :'slide slide-blank');
    el.style.cssText='width:'+wh[0]+'px;height:'+wh[1]
      +'px;position:relative;';
    if(sl.layout==='title')
      el.innerHTML='<p class="ttl-eyebrow">'+esc(pres.name||'')+'</p>';
    var bg=pageBgOf(sl);
    el.style.setProperty('background',bg,'important');
    host.appendChild(el);
    try{attachAnnots(el,sl);paintFurniture(el,i);}catch(err){}
    mode=savedMode;revealCount=savedReveal;cur=savedCur;
    privCtx=savedPriv;selAnnot=savedSel;selSet=savedSet;
    fxRest=savedRest;cascTail=savedTail;
    host.removeChild(el);
    host.remove();
    /* a page that is zoomed in on (48r) is in a frame of its own size, for
       whoever scales what they are given */
    if(el.style.transform){
      var fr=document.createElement('div');
      fr.style.cssText='width:'+wh[0]+'px;height:'+wh[1]
        +'px;position:relative;overflow:hidden;';
      fr.appendChild(el);
      return fr;
    }
    return el;
  }
  /* MathJax writes the rule of a symbol when it first draws one, which can
     be after the window took the page's CSS: its own copy is kept up */
  function presMathsCss(doc){
    var st=document.getElementById('MJX-CHTML-styles');
    var n=st&&st.sheet?st.sheet.cssRules.length:0;
    if(!n||doc._jvMjx===n) return;
    doc._jvMjx=n;
    var to=doc.getElementById('jvp-mjx');
    if(!to){
      to=doc.createElement('style');to.id='jvp-mjx';
      doc.head.appendChild(to);
    }
    to.textContent=styleText(st);
  }
  function presenterPush(){
    if(!presWin||presWin.closed){presWin=null;return;}
    var doc=presWin.document;
    if(!doc||!doc.getElementById('jvp-now')) return;
    var n=(pres.slides||[]).length;
    var sl=pres.slides[cur]||{};
    var shown=shownSlides(),shownAt=shown.indexOf(cur);
    var next=nextShown(cur,1);
    /* The slide as the room sees it, and the click that is coming. In the
       show the current slide is drawn at the click it is on, with its
       ink. While it has clicks left, Next is this slide one click on, and
       only after the last is it the next slide. Outside the show both are
       drawn whole. */
    var inShow=(mode==='view');
    /* past the last slide the room has the end screen, and so has this */
    var over=inShow&&showEndIs();
    /* ...unless the show goes on: into the project's next file, or round to
       its start */
    var file='';
    if(inShow&&next<0&&folderPlay){
      var run=folderRunNext(folderPlay.i,1)||advLoops()&&folderRunNext(-1,1);
      if(run) file=deckShownName(run.r.deck);
    } else if(inShow&&next<0&&advLoops()) next=nextShown(-1,1);
    var stops=inShow?slideStops(sl):0;
    var rvNow=inShow?revealCount:null;
    var nextClick=inShow&&revealCount<stops;
    var inkL=(inShow&&typeof inkStore!=='undefined'&&inkStore.get(sl))||[];
    var inkSig=inkL.length+':'+inkL.reduce(function(t,st){
      return t+st.pts.length;},0);
    /* The pair is redrawn only when it can differ: another slide or next
       slide, the click it is on, an edit (filmGen, deckGen), a figure
       that changed under the deck (deckViewGen), another deck, or boxes of
       another size. Rebuilding both previews on every push is costly on
       the main thread the audience's screen runs on. */
    var nb=doc.getElementById('jvp-now'),xb=doc.getElementById('jvp-next');
    var pairKey=[cur,next,n,filmGen,deckGen,deckViewGen,rvNow,nextClick,
      inkSig,over,file,
      nb?nb.clientWidth+'x'+nb.clientHeight:'',
      xb?xb.clientWidth+'x'+xb.clientHeight:''].join('|');
    var samePair=(doc._jvPair===pairKey&&doc._jvPres===pres);
    doc._jvPair=pairKey;doc._jvPres=pres;
    /* the two slide previews */
    var nlab=doc.getElementById('jvp-nextlab');
    if(nlab) nlab.textContent=over?'next leaves the show':nextClick
      ?('next click, '+(revealCount+1)+' of '+stops)
      :file?'next file':next<0?'next':'next slide';
    if(!samePair) [['jvp-now',cur,rvNow],
      ['jvp-next',nextClick?cur:next,nextClick?revealCount+1:(inShow?0:null)]]
      .forEach(function(pr){
      var box=doc.getElementById(pr[0]);
      if(!box) return;
      box.innerHTML='';
      /* The presenter view is the private one: the same slide is drawn
         twice, and only this copy carries the speaker's notes. */
      var node=(!over&&pr[1]>=0&&pr[1]<n)
        ?buildSlideNode(pr[1],true,pr[2]):null;
      if(node){
        presMathsCss(doc);
        var im=doc.importNode(node,true);
        box.appendChild(im);
        /* the node is built 540 tall so its percentage geometry has
           something real to measure against; it is scaled into
           whatever box it lands in rather than re-rendered per size */
        var bw=box.clientWidth||480,bh=box.clientHeight||270;
        var k=slideNodeK(im,bw,bh);
        im.style.transform='scale('+(k||0.5).toFixed(4)+')';
        im.style.flex='none';
        /* motion shown in the room is mirrored here */
        if(pr[0]==='jvp-now'&&inShow&&typeof mopCopy==='function')
          mopCopy(im,sl,parseFloat(im.style.width),540);
        if(pr[0]==='jvp-now'&&inShow&&typeof flmCopy==='function')
          flmCopy(im,sl);
        /* a slider moved here moves in the room */
        if(pr[0]==='jvp-now'&&inShow&&typeof sldCopy==='function')
          sldCopy(im,sl);
        /* the ink on the slide the room is looking at */
        if(pr[0]==='jvp-now'&&inkL.length&&typeof inkStrokeEl==='function'){
          var sv=doc.createElementNS(SVGNS,'svg');
          sv.setAttribute('class','jv-ink');
          sv.setAttribute('viewBox','0 0 100 100');
          sv.setAttribute('preserveAspectRatio','none');
          sv.setAttribute('style','position:absolute;left:0;top:0;'
            +'width:100%;height:100%;pointer-events:none;');
          inkL.forEach(function(st){
            sv.appendChild(doc.importNode(inkStrokeEl(st,540*(k||0.5)),true));});
          (im.querySelector('.slide')||im).appendChild(sv);
        }
      }
      else if(!over||pr[0]==='jvp-now'){
        var say=doc.createElement('div');say.className='jvp-end';
        say.textContent=pr[0]==='jvp-next'&&file||'End of the show';
        box.appendChild(say);
      }
    });
    var nt=doc.getElementById('jvp-notes');
    /* Markdown, through the same notesHtml the editor previews. It
       escapes first and whitelists URL schemes, which makes it safe to
       show a deck that came from someone else. */
    if(nt){
      nt.innerHTML=(sl.notes||'').trim()
        ?notesHtml(sl.notes)
        :'<p class="jvp-nonotes">No notes</p>';
      /* another slide's notes start at their top */
      var ntAt=(pres.name||'')+'|'+cur;
      if(doc._jvNotesAt!==ntAt){doc._jvNotesAt=ntAt;nt.scrollTop=0;}
    }
    var ct=doc.getElementById('jvp-count');
    if(ct) ct.textContent=(shownAt>=0?shownAt+1:0)+' / '+shown.length
      +(stops?', click '+revealCount+' of '+stops:'');
    var gl=doc.getElementById('jvp-goal');
    if(gl){
      var g=slideGoal(sl),st=rehFor(sl),bits=[];
      if(g) bits.push('target '+fmtMins(g));
      /* the time actually taken on this slide */
      if(st) bits.push('usually '+fmtMins(st.mean/60));
      gl.textContent=bits.join(', ');
    }
    var tt=doc.getElementById('jvp-talk');
    if(tt){
      var want=pres.talkMins||0,tot=goalTotal();
      tt.textContent=want?('talk '+want+' min')
        :(tot?('planned '+fmtMins(tot)):'');
    }
    /* ---- Running late ----
       Shows whether you are behind for where you are. Planned-so-far is
       the sum of the per-slide targets up to and including this one; with
       no targets set it is the slot shared out evenly. */
    var planned=0;
    if(shownAt>=0){
      var goals=0,any=false;
      shown.slice(0,shownAt+1).forEach(function(ix){
        var g=slideGoal(pres.slides[ix]);
        if(g){goals+=g;any=true;}
      });
      if(any) planned=goals*60;
      else if(pres.talkMins&&shown.length)
        planned=pres.talkMins*60*(shownAt+1)/shown.length;
    }
    presWin.__jvState={start:presStart,paused:presPaused,
      pauseAt:presPauseAt,goal:slideGoal(sl),
      talk:pres.talkMins||0,slide:shownAt,count:shown.length,
      planned:planned?presFrom+Math.round(planned):0,from:presFrom,
      slideIndex:cur};
    /* Black screen shows its state too */
    var bk=doc.getElementById('jvp-black');
    if(bk){
      var blackOn=(typeof talkBlackEl!=='undefined'&&!!talkBlackEl);
      bk.setAttribute('aria-pressed',blackOn?'true':'false');
      bk.textContent=!blackOn?'Black screen'
        :talkBlackEl.classList.contains('white')?'Screen is white'
        :'Screen is black';
    }
    var an=doc.getElementById('jvp-anims');
    if(an) an.hidden=!(inShow&&talkNoBuilds);
    /* the button shows the state, like the show's own */
    var lb2=doc.getElementById('jvp-late');
    if(lb2){
      var lateOn=(typeof lateFrom==='number'&&lateFrom>=0);
      lb2.hidden=!lateCan();
      lb2.textContent=lateOn?'Running late: on':'Running late';
      lb2.setAttribute('aria-pressed',lateOn?'true':'false');
      lb2.title=lateOn?'Show the optional slides again (L)'
        :'Skip the optional slides that are left (L)';
    }
  }
  function presenterHtml(){
    /* every stylesheet the deck uses, so the imported slide nodes look
       exactly as they do on screen -- linked ones included (the app
       serves its CSS as files; see pageCssTextNow) */
    var css=pageCssTextNow(document);
    /* This body is not the app's. The copy brings app.css's
       body{padding-top:var(--chrome-h);padding-left:var(--presrail-w)}
       and body:not(.light)'s background, so body.jvp-win outranks both.
       The columns are minmax(0,..) because a bare fr track will not go
       below its content's min-content, and the next slide is laid out
       960px wide before it is scaled. */
    return '<!doctype html><html lang="en"><head><meta charset="utf-8">'
      +'<title>Presenter view</title><style>'+css
      +'\nhtml,body.jvp-win{margin:0;padding:0;height:100%;'
      +'background:#070d13;color:#dce6ee;'
      +'font-family:var(--sans,system-ui);overflow:hidden;'
      +'scrollbar-gutter:auto;}'
      +'.jvp{display:grid;'
      +'grid-template-columns:minmax(0,1.35fr) minmax(0,1fr);'
      +'grid-template-rows:auto 1fr auto;gap:12px;height:100%;'
      +'box-sizing:border-box;padding:12px;}'
      /* what does not fit on one row goes on to a second: in a small
         window End show would be past its edge. The rows end at that
         edge, so End show is always in the corner. */
      +'.jvp-bar{grid-column:1/-1;display:flex;flex-wrap:wrap;'
      +'justify-content:flex-end;align-items:center;gap:8px 10px;}'
      +'.jvp-bar>*{flex:none;white-space:nowrap;}'
      +'.jvp-b[aria-pressed="true"]{background:#c9573e;border-color:#c9573e;'
      +'color:#fff;}'
      /* the app's own lettering and buttons: the window is Junoview's,
         its figures in even widths so the clock does not jitter */
      +'.jvp-clock{font-family:var(--sans,system-ui);font-size:44px;'
      +'font-weight:600;line-height:1;font-variant-numeric:tabular-nums;}'
      +'.jvp-clock.over{color:#ff8a7a;}'
      +'.jvp-sub{font-family:var(--sans,system-ui);font-size:12px;'
      +'color:#8ea4b6;display:flex;flex-direction:column;gap:2px;}'
      +'.jvp-pace{font-family:var(--sans,system-ui);font-size:15px;'
      +'padding:5px 11px;border-radius:8px;white-space:nowrap;'
      +'border:1px solid #ffffff2b;background:#ffffff0f;}'
      +'.jvp-pace:empty{display:none;}'
      +'.jvp-pace.late{background:#ff6b571f;border-color:#ff6b57;'
      +'color:#ff9d8c;}'
      +'.jvp-pace.ahead{background:#46a8921f;border-color:#46a892;'
      +'color:#7fd7c0;}'
      +'#jvp-adv{color:#fff;font-size:14px;white-space:nowrap;}'
      +'#jvp-adv:empty{display:none;}'
      +'.jvp-sp,.jvp-bar>.jvp-sp{flex:1;}'
      +'.jvp-saves{font-size:13px;color:#8ea4b6;}'
      +'.jvp-saves:empty,#jvp-enough[hidden]{display:none;}'
      +'.jvp-b{font-family:var(--sans,system-ui);font-size:13px;'
      +'padding:7px 11px;border-radius:7px;cursor:pointer;'
      +'background:#ffffff0f;border:1px solid #ffffff2b;color:#dce6ee;}'
      +'.jvp-b:hover{border-color:var(--accent,#e8a33d);color:#fff;}'
      +'.jvp-b.primary{background:var(--accent,#e8a33d);'
      +'border-color:var(--accent,#e8a33d);color:var(--on-accent,#1a1206);'
      +'font-weight:600;}'
      +'.jvp-stage{position:relative;background:#000;border-radius:10px;'
      +'overflow:hidden;display:flex;align-items:center;'
      +'justify-content:center;min-height:0;min-width:0;}'
      +'.jvp-stage .slide{transform-origin:center center;}'
      +'.jvp-stage :is(.annot-layer,.slide-mast){overflow:clip;}'
      /* a placeholder nothing is in is not on the room's screen */
      +'.jvp-stage .an-cell.empty,.jvp-thumb .an-cell.empty{display:none;}'
      +'.jvp-side{display:flex;flex-direction:column;gap:10px;min-height:0;'
      +'min-width:0;}'
      +'.jvp-nextwrap{flex:0 0 34%;display:flex;flex-direction:column;'
      +'gap:4px;min-height:0;}.jvp-nextwrap .jvp-stage{flex:1;}'
      +'.jvp-lab{font:600 12px system-ui,-apple-system,"Segoe UI",sans-serif;'
      +'color:#93a8ba;}.jvp-lab::first-letter{text-transform:uppercase;}'
      +'.jvp-notes{flex:1;min-height:0;overflow-y:auto;'
      +'font-size:19px;line-height:1.5;background:#0e1926;border-radius:10px;'
      +'padding:14px 16px;border:1px solid #ffffff1a;}'
      /* the small markdown, at reading-from-a-lectern size */
      +'.jvp-notes p{margin:0 0 .6em;}'
      +'.jvp-notes h3,.jvp-notes h4,.jvp-notes h5{margin:.2em 0 .4em;'
      +'font-size:1.05em;color:#fff;}'
      +'.jvp-notes ul,.jvp-notes ol{margin:.2em 0 .6em;padding-left:1.3em;}'
      +'.jvp-notes li{margin:.15em 0;}'
      +'.jvp-notes code{font-family:var(--mono,monospace);font-size:.85em;'
      +'background:#ffffff14;padding:.1em .35em;border-radius:4px;}'
      +'.jvp-notes blockquote{margin:.3em 0 .6em;padding-left:.8em;'
      +'border-left:3px solid #ffffff2b;color:#a9bccc;}'
      +'.jvp-notes hr{border:0;border-top:1px solid #ffffff26;'
      +'margin:.7em 0;}'
      +'.jvp-notes a{color:#6fd0e4;}'
      +'.jvp-notes .jvn-goto{cursor:pointer;text-decoration:underline '
      +'dotted;}'
      +'.jvp-nonotes{color:#6e8394;}'
      +'.jvp-end{color:#6e8394;font-size:13px;}'
      +'.jvp-find{flex:0 0 auto;font-family:var(--sans,system-ui);'
      +'font-size:14px;padding:8px 11px;border-radius:8px;'
      +'background:#0e1926;color:#dce6ee;border:1px solid #ffffff2b;}'
      +'.jvp-find:focus{outline:none;border-color:var(--accent,#e8a33d);}'
      +'.jvp-hits{flex:0 0 auto;max-height:24%;overflow-y:auto;'
      +'display:none;flex-direction:column;gap:2px;}'
      +'.jvp-hits.on{display:flex;}'
      +'.jvp-hit{text-align:left;background:#ffffff08;color:#dce6ee;'
      +'border:1px solid #ffffff17;border-radius:7px;padding:6px 9px;'
      +'cursor:pointer;font-size:12.5px;line-height:1.35;}'
      +'.jvp-hit:hover{border-color:var(--accent,#e8a33d);}'
      +'.jvp-hit b{font-size:10px;'
      +'color:#8ea4b6;font-weight:400;margin-right:6px;}'
      +'.jvp-hit i{color:#8ea4b6;font-style:normal;}'
      +'.jvp-nohit{color:#6e8394;font-size:12px;padding:6px 2px;}'
      +'.jvp-foot{grid-column:1/-1;display:flex;gap:8px;align-items:center;}'
      +'.jvp-notesh{display:flex;align-items:center;gap:6px;}'
      +'.jvp-mini{font-size:10px;padding:1px 7px;}'
      +'#jvp-tod{font-size:15px;color:#dce6ee;}'
      /* the laser and magnifier aim on the current slide; the grid covers
         the window */
      +'.jvp-stage.aim{cursor:crosshair;}'
      +'.jvp-aimdot{position:absolute;width:12px;height:12px;margin:-6px 0 0 -6px;'
      +'border-radius:50%;background:#ff3b30;box-shadow:0 0 10px #ff3b30;'
      +'pointer-events:none;display:none;z-index:9;}'
      +'.jvp-aimdot.lens{width:46px;height:46px;margin:-23px 0 0 -23px;'
      +'background:transparent;border:2px solid #fff;box-shadow:0 0 0 2px #0008;}'
      +'.jvp-gridbox{position:fixed;inset:0;z-index:20;background:#070d13f2;'
      +'display:none;flex-direction:column;gap:10px;padding:14px;'
      +'box-sizing:border-box;}'
      +'.jvp-gridbox.on{display:flex;}'
      +'.jvp-gridhead{display:flex;align-items:center;gap:10px;}'
      +'.jvp-cells{flex:1;overflow-y:auto;display:grid;gap:12px;'
      +'grid-template-columns:repeat(auto-fill,minmax(200px,1fr));'
      +'align-content:start;}'
      +'.jvp-cell{background:#0e1926;border:2px solid #ffffff1a;'
      +'border-radius:8px;padding:6px;cursor:pointer;color:#dce6ee;'
      +'display:flex;flex-direction:column;gap:5px;text-align:left;'
      +'font:12px var(--sans,system-ui);}'
      +'.jvp-cell:hover{border-color:#39a9c0;}'
      +'.jvp-cell.cur{border-color:#ff9d3c;}'
      +'.jvp-thumb{position:relative;aspect-ratio:16/9;overflow:hidden;'
      +'background:#000;border-radius:4px;}'
      +'.jvp-thumb .slide{position:absolute;left:0;top:0;'
      +'transform-origin:0 0;}'
      +'.jvp-cell b{font-family:var(--mono,monospace);font-weight:400;'
      +'color:#8ea4b6;margin-right:6px;}'
      +'</style></head><body class="jvp-win"><div class="jvp">'
      +'<div class="jvp-bar">'
      +'<span class="jvp-clock" id="jvp-clock">0:00</span>'
      +'<span class="jvp-sub"><span id="jvp-count"></span>'
      /* A in the show has no sign on the audience's screen: said here */
      +'<span id="jvp-anims" hidden>Animations off</span>'
      /* how long until the slide, or its next click, comes by itself, in
         the clock's column: a separate chip pushes End show off a window
         1100 wide */
      +'<span id="jvp-adv"></span>'
      +'<span id="jvp-goal"></span><span id="jvp-talk"></span>'
      +'<span id="jvp-slideclock"></span></span>'
      +'<span class="jvp-pace" id="jvp-pace"></span>'
      +'<span class="jvp-sp"></span>'
      /* Running late, in the window that shows you are behind. The same
         verb as the show's bar, on the same runLate. */
      +'<button class="jvp-b" id="jvp-late" aria-pressed="false">'
      +'Running late</button>'
      /* what it saves, and the fewest slides that catch you up */
      +'<span class="jvp-saves" id="jvp-saves"></span>'
      +'<button class="jvp-b" id="jvp-enough" hidden></button>'
      +'<button class="jvp-b" id="jvp-pause">Pause</button>'
      +'<button class="jvp-b" id="jvp-reset" title="Reset the clock">'
      +'Reset</button>'
      /* time of day, a black screen for the room, and a way to end the
         show */
      +'<span class="jvp-sub" id="jvp-tod" title="The time now"></span>'
      +'<button class="jvp-b" id="jvp-laser" aria-pressed="false" '
      +'title="Show a red dot on the audience’s screen (P)">Laser</button>'
      +'<button class="jvp-b" id="jvp-lens" aria-pressed="false" '
      +'title="Magnify part of the slide for the audience (M)">Magnifier</button>'
      +'<button class="jvp-b" id="jvp-grid" aria-pressed="false" '
      +'title="Show all slides (G)">'
      +'Slides</button>'
      +'<button class="jvp-b" id="jvp-black" aria-pressed="false" '
      +'title="Black out the audience’s screen (B)">Black screen</button>'
      +'<button class="jvp-b" id="jvp-end">End show</button>'
      +'</div>'
      +'<div class="jvp-stage" id="jvp-now"></div>'
      +'<div class="jvp-side">'
      +'<div class="jvp-nextwrap"><span class="jvp-lab" id="jvp-nextlab">'
      +'next</span>'
      +'<div class="jvp-stage" id="jvp-next"></div></div>'
      /* the notes' text size, kept in this browser */
      +'<span class="jvp-lab jvp-notesh">Notes'
      +'<button class="jvp-b jvp-mini" id="jvp-nsmall" '
      +'title="Smaller notes">A\u2212 smaller</button>'
      +'<button class="jvp-b jvp-mini" id="jvp-nbig" '
      +'title="Larger notes">A+ larger</button></span>'
      +'<div class="jvp-notes" id="jvp-notes"></div>'
      /* Search, using the same slideHits the map filters with. */
      +'<input class="jvp-find" id="jvp-find" type="search" '
      +'placeholder="Find a slide\u2026" aria-label="Find a slide">'
      +'<div class="jvp-hits" id="jvp-hits"></div></div>'
      +'<div class="jvp-foot">'
      +'<button class="jvp-b" id="jvp-prev">&#8592; Back</button>'
      +'<button class="jvp-b primary" id="jvp-next-b">Next &#8594;</button>'
      +'<span class="jvp-sp"></span>'
      +'</div></div>'
      +'<div class="jvp-gridbox" id="jvp-gridbox" role="dialog" '
      +'aria-label="Every slide"><div class="jvp-gridhead">'
      +'<span class="jvp-lab">Every slide: click one to go there</span>'
      +'<span class="jvp-sp"></span>'
      +'<button class="jvp-b" id="jvp-gridx">Close</button></div>'
      +'<div class="jvp-cells" id="jvp-cells"></div></div>'
      +'</body></html>';
  }
  /* the window ends with the show, and with the page that drives it */
  function presenterClose(){
    if(presWin&&!presWin.closed) try{presWin.close();}catch(e){}
    presWin=null;
  }
  /* A browser leaves full screen for a window it opens over it, so a show
     that opens this one can be in a window a moment later. That is not its
     end: it goes on there, as one started In a window does (51), until F
     fills the screen again. Asked by the fullscreenchange handler (55). */
  var presOpenT=-1e9;
  function presenterTookFull(){
    if(!presWin||presWin.closed||Date.now()-presOpenT>2500) return false;
    presOpenT=-1e9;
    return true;
  }
  function openPresenter(){
    if(presWin&&!presWin.closed){presWin.focus();presenterPush();return;}
    var w=null;
    if(document.fullscreenElement) presOpenT=Date.now();
    try{
      w=window.open('','junoview-presenter',
        'width=1100,height=720,menubar=no,toolbar=no');
    }catch(err){w=null;}
    if(!w){
      toast('The browser blocked the presenter window. Allow pop-ups for this '
        +'page and try again');
      return;
    }
    presWin=w;
    w.document.open();
    w.document.write(presenterHtml());
    w.document.close();
    /* an HTML box in the previews cannot keep this window's keys */
    hbKeyGuard(w,{});
    /* only if a talk is already running: opening the presenter view is
       setup, not the talk (see presTimerStart) */
    if(!presStart&&typeof rehOn!=='undefined'&&rehOn) presStart=Date.now();
    var d=w.document;
    function send(m){
      /* same-window handle first: it always works, channel or not */
      presenterCommand(m);
    }
    d.getElementById('jvp-prev').onclick=function(){
      send({jv:'cmd',do:'prev'});};
    d.getElementById('jvp-next-b').onclick=function(){
      send({jv:'cmd',do:'next'});};
    d.getElementById('jvp-reset').onclick=function(){
      send({jv:'cmd',do:'timer',act:'reset'});};
    var lb=d.getElementById('jvp-late');
    if(lb) lb.onclick=function(){send({jv:'cmd',do:'late'});};
    var jeb=d.getElementById('jvp-enough');
    if(jeb) jeb.onclick=function(){
      send({jv:'cmd',do:'late',only:(jeb.dataset.only||'').split(',')
        .filter(Boolean).map(Number)});};
    var bkb=d.getElementById('jvp-black');
    if(bkb) bkb.onclick=function(){send({jv:'cmd',do:'black'});};
    var enb=d.getElementById('jvp-end');
    if(enb) enb.onclick=function(){send({jv:'cmd',do:'end'});};
    /* The show's laser, magnifier and slide grid, from this window. Aim
       on the current slide: the pointer position, as a share of the
       slide, goes to the show, which puts its own laser dot or magnifier
       at the same place on the room's screen (talkPointAt). Leaving the
       slide puts the tool down; pressing the button again stops it. */
    var ptool='';
    var nowBox=d.getElementById('jvp-now');
    var aim=d.createElement('div');aim.className='jvp-aimdot';
    nowBox.appendChild(aim);
    function aimSync(){
      [['jvp-laser','laser'],['jvp-lens','lens']].forEach(function(p){
        var b=d.getElementById(p[0]);
        if(b) b.setAttribute('aria-pressed',(ptool===p[1]).toString());});
      nowBox.classList.toggle('aim',!!ptool);
      aim.classList.toggle('lens',ptool==='lens');
      if(!ptool) aim.style.display='none';
    }
    function setPtool(t){
      if(ptool) send({jv:'cmd',do:'point',tool:ptool,x:null});
      ptool=(t===ptool)?'':t;
      aimSync();
    }
    d.getElementById('jvp-laser').onclick=function(){setPtool('laser');};
    d.getElementById('jvp-lens').onclick=function(){setPtool('lens');};
    nowBox.addEventListener('mousemove',function(e){
      if(!ptool) return;
      var sl0=nowBox.querySelector('.slide'); if(!sl0) return;
      var r=sl0.getBoundingClientRect();
      var x=(e.clientX-r.left)/(r.width||1)*100,y=(e.clientY-r.top)/(r.height||1)*100;
      if(x<0||y<0||x>100||y>100){
        aim.style.display='none';
        send({jv:'cmd',do:'point',tool:ptool,x:null});return;}
      if(aim.parentNode!==nowBox) nowBox.appendChild(aim);
      var nb2=nowBox.getBoundingClientRect();
      aim.style.left=(e.clientX-nb2.left)+'px';aim.style.top=(e.clientY-nb2.top)+'px';
      aim.style.display='block';
      send({jv:'cmd',do:'point',tool:ptool,x:Math.round(x*100)/100,
        y:Math.round(y*100)/100});
    });
    nowBox.addEventListener('mouseleave',function(){
      if(!ptool) return;
      aim.style.display='none';
      send({jv:'cmd',do:'point',tool:ptool,x:null});
    });
    var gridBox=d.getElementById('jvp-gridbox'),cells=d.getElementById('jvp-cells');
    var gridT=0;
    /* a slide in its cell, a page narrower than 16:9 in the middle */
    function gridFit(th){
      var im=th.querySelector('.slide'); if(!im) return;
      var tw=th.clientWidth||200,k=slideNodeK(im,tw,tw*9/16);
      im.style.transform='scale('+k.toFixed(4)+')';
      im.style.left=Math.max(0,(tw-k*parseFloat(im.style.width))/2)+'px';
    }
    function gridShow(on){
      gridBox.classList.toggle('on',!!on);
      d.getElementById('jvp-grid').setAttribute('aria-pressed',(!!on).toString());
      w.clearTimeout(gridT);
      if(!on){cells.innerHTML='';return;}
      cells.innerHTML='';
      var list=shownSlides(),at=0;
      /* drawn a few at a time: a long deck must not freeze the show */
      (function more(){
        var end=Math.min(list.length,at+6);
        for(;at<end;at++){
          var ix=list[at];
          var c=d.createElement('button');
          c.className='jvp-cell'+(ix===cur?' cur':'');
          var th=d.createElement('div');th.className='jvp-thumb';
          c.appendChild(th);
          var cap=d.createElement('span');
          var nb=d.createElement('b');nb.textContent=String(slideNo(ix));
          cap.appendChild(nb);
          cap.appendChild(d.createTextNode(filmText(pres.slides[ix])||''));
          c.appendChild(cap);
          (function(ix0,th0){
            c.onclick=function(){gridShow(false);send({jv:'cmd',do:'goto',n:ix0});};
            cells.appendChild(c);     /* its width is read below */
            var node=buildSlideNode(ix0,true);
            if(node){
              th0.appendChild(d.importNode(node,true));gridFit(th0);
            }
          })(ix,th);
        }
        if(at<list.length) gridT=w.setTimeout(more,0);
        else {var cc=cells.querySelector('.jvp-cell.cur');
          if(cc&&cc.scrollIntoView) cc.scrollIntoView({block:'center'});}
      })();
    }
    d.getElementById('jvp-grid').onclick=function(){
      gridShow(!gridBox.classList.contains('on'));};
    d.getElementById('jvp-gridx').onclick=function(){gridShow(false);};
    var NOTES_PX_KEY='jv-presenter-notes-px';
    var notesPx=function(){
      var v=18;
      try{v=+localStorage.getItem(NOTES_PX_KEY)||18;}catch(err){}
      return Math.max(12,Math.min(44,v));
    };
    var setNotesPx=function(v){
      v=Math.max(12,Math.min(44,v));
      try{localStorage.setItem(NOTES_PX_KEY,String(v));}catch(err){}
      var nn=d.getElementById('jvp-notes');
      if(nn) nn.style.fontSize=v+'px';
    };
    setNotesPx(notesPx());
    var nsm=d.getElementById('jvp-nsmall'),nbg=d.getElementById('jvp-nbig');
    if(nsm) nsm.onclick=function(){setNotesPx(notesPx()-2);};
    if(nbg) nbg.onclick=function(){setNotesPx(notesPx()+2);};
    var pb=d.getElementById('jvp-pause');
    pb.onclick=function(){
      var paused=!!(presWin.__jvState&&presWin.__jvState.pauseAt);
      send({jv:'cmd',do:'timer',act:paused?'resume':'pause'});
    };
    /* Type to find a slide. Built here because the popup has no script of
       its own: everything it does is wired from this side, which keeps
       the two windows in step. */
    var fi=d.getElementById('jvp-find'),hits=d.getElementById('jvp-hits');
    function drawHits(){
      var q=fi.value.trim();
      hits.innerHTML='';
      hits.classList.toggle('on',!!q);
      if(!q) return;
      var found=slideHits(q);
      /* a number is a slide number first, as in PowerPoint */
      if(/^[0-9]{1,4}$/.test(q)){
        var at=slideAtNumber(+q);
        if(at>=0){
          var gb=d.createElement('button');
          gb.className='jvp-hit';
          var gn=d.createElement('b');gn.textContent=q;
          gb.appendChild(gn);
          gb.appendChild(d.createTextNode('Go to slide '+q+': '
            +(filmText(pres.slides[at])||'')));
          gb.onclick=function(){send({jv:'cmd',do:'goto',n:at});findDone();};
          hits.appendChild(gb);
        }
      }
      if(!found.length){
        if(hits.firstChild) return;   /* the number found one */
        var no=d.createElement('div');
        no.className='jvp-nohit';no.textContent='No match';
        hits.appendChild(no);return;
      }
      found.forEach(function(h){
        var b=d.createElement('button');
        b.className='jvp-hit';
        var num=d.createElement('b');
        num.textContent=slideNo(h.i);
        b.appendChild(num);
        if(h.where){
          var wh=d.createElement('i');
          wh.textContent=h.where+': ';
          b.appendChild(wh);
        }
        b.appendChild(d.createTextNode(h.snip));
        b.onclick=function(){send({jv:'cmd',do:'goto',n:h.i});findDone();};
        hits.appendChild(b);
      });
    }
    /* found, or looked for no more: the keys, and the clicker's, are the
       show's again */
    function findDone(){fi.value='';drawHits();fi.blur();}
    fi.addEventListener('input',drawHits);
    fi.addEventListener('keydown',function(e){
      e.stopPropagation();      /* the arrow keys below drive the TALK */
      if(e.key==='Escape') findDone();
      else if(e.key==='Enter'){
        var first=hits.querySelector('.jvp-hit');
        if(first) first.click();
      }
    });
    /* A reference like [the method](#7) in a note jumps the talk there,
       using the existing `goto` command. */
    d.getElementById('jvp-notes').addEventListener('click',function(e){
      var a=e.target.closest&&e.target.closest('.jvn-goto');
      if(!a) return;
      e.preventDefault();
      var at=slideAtNumber(+a.dataset.slide);
      if(at>=0) send({jv:'cmd',do:'goto',n:at});
    });
    /* the arrow keys work in the presenter window too - you will have the
       clicker pointed at whichever window has focus */
    var pvNum='',pvNumT=0;
    showKeysKeep(d,function(){return mode==='view';});
    d.addEventListener('keydown',function(e){
      /* a slider that was reached with Tab has the keys until Escape */
      if(e.target.closest&&e.target.closest('.an-kn')){
        if(e.key==='Escape') e.target.blur();
        return;
      }
      /* a number then Enter, and B, as in the show */
      if(/^[0-9]$/.test(e.key)){
        pvNum=(pvNum+e.key).slice(-4);
        clearTimeout(pvNumT);
        pvNumT=setTimeout(function(){pvNum='';},2500);
        return;
      }
      if(e.key==='Enter'&&pvNum){
        e.preventDefault();
        var at=slideAtNumber(+pvNum);pvNum='';
        if(at>=0) send({jv:'cmd',do:'goto',n:at});
        return;
      }
      pvNum='';
      if(e.key==='b'||e.key==='B'||e.key==='.'){
        e.preventDefault();send({jv:'cmd',do:'black'});return;}
      if(e.key==='w'||e.key==='W'||e.key===','){
        e.preventDefault();send({jv:'cmd',do:'white'});return;}
      /* Home and End work here too */
      if(e.key==='Home'||e.key==='End'){
        var sh0=shownSlides();
        if(sh0.length){e.preventDefault();
          send({jv:'cmd',do:'goto',n:e.key==='Home'?sh0[0]:sh0[sh0.length-1]});}
        return;
      }
      /* the show's own letters, and G for the grid. Escape puts away what
         is up, and then ends the show */
      if(!e.ctrlKey&&!e.metaKey&&!e.altKey){
        if(e.key==='p'||e.key==='P'){e.preventDefault();setPtool('laser');return;}
        if(e.key==='m'||e.key==='M'){e.preventDefault();setPtool('lens');return;}
        if(e.key==='g'||e.key==='G'){e.preventDefault();
          gridShow(!gridBox.classList.contains('on'));return;}
        if(e.key==='l'||e.key==='L'){e.preventDefault();
          if(lateCan()) send({jv:'cmd',do:'late'});
          return;}
        if(e.key==='a'||e.key==='A'){
          e.preventDefault();send({jv:'cmd',do:'anims'});return;}
        if(e.key==='s'||e.key==='S'){
          e.preventDefault();send({jv:'cmd',do:'times'});return;}
        if(e.key==='/'){e.preventDefault();fi.focus();return;}
        if(e.key==='Escape'){
          e.preventDefault();
          if(ptool||gridBox.classList.contains('on')){
            gridShow(false);if(ptool) setPtool(ptool);}
          else if(mode==='view')
            send({jv:'cmd',do:talkBlackEl?'slide':'end'});
          return;}
      }
      else if((e.ctrlKey||e.metaKey)&&(e.key==='f'||e.key==='F')){
        e.preventDefault();fi.focus();return;}
      /* the part-jump keys, as in the show (Left and Right, or Shift with
         them) */
      var pj=(typeof partKeyDir==='function')?partKeyDir(e,false):0;
      var pk=!e.ctrlKey&&!e.metaKey&&!e.altKey&&!e.shiftKey
        &&typeof partKeysArrows==='function'&&partKeysArrows();
      if(pj){
        e.preventDefault();
        send({jv:'cmd',do:'part',dir:pj});}
      /* (Enter on a button is that button's) */
      else if(e.key==='ArrowRight'||e.key==='PageDown'||e.key===' '
         ||e.key==='ArrowDown'||(e.key==='Enter'
           &&!(e.target.closest&&e.target.closest('button,a')))){
        e.preventDefault();send({jv:'cmd',do:'next'});}
      else if(e.key==='ArrowLeft'||e.key==='PageUp'||e.key==='ArrowUp'
         ||e.key==='Backspace'){
        e.preventDefault();send({jv:'cmd',do:'prev'});}
    });
    w.addEventListener('beforeunload',function(){
      /* what it was pointing with goes from the room's screen too */
      if(ptool) setPtool(ptool);
      presWin=null;
    });
    window.addEventListener('pagehide',presenterClose);
    /* The window may be dragged to another screen and made full size
       after the slides were scaled for its opening size, and the bar over
       them takes a second row when it has more to say. presenterPush
       redraws the pair when its boxes change size; waiting until the
       dragging stops is soon enough. */
    var presRzT=0;
    function presRz(){
      w.clearTimeout(presRzT);presRzT=w.setTimeout(function(){
        cells.querySelectorAll('.jvp-thumb').forEach(gridFit);
        presenterPush();
      },150);
    }
    w.addEventListener('resize',presRz);
    if(w.ResizeObserver){
      var presRo=new w.ResizeObserver(presRz);
      presRo.observe(nowBox);presRo.observe(d.getElementById('jvp-next'));
    }
    /* the clock ticks in the presenter window, off state the main window
       owns - so pausing on either side agrees */
    w.setInterval(function(){
      var st=w.__jvState; if(!st) return;
      var tod=d.getElementById('jvp-tod');   /* the time now */
      if(tod) tod.textContent=new Date().toLocaleTimeString([],
        {hour:'2-digit',minute:'2-digit'});
      var sec=presElapsedSec(st,Date.now());
      /* (Reset, and the end of the talk, set a stopped clock going) */
      var pw=st.pauseAt?'Resume':'Pause';
      if(pb.textContent!==pw) pb.textContent=pw;
      var cl=d.getElementById('jvp-clock');
      cl.textContent=Math.floor(sec/60)+':'+('0'+(sec%60)).slice(-2);
      var over=st.talk&&sec-st.from>st.talk*60;
      cl.classList.toggle('over',!!over);
      /* behind or ahead of where the plan says you should be */
      var pc=d.getElementById('jvp-pace');
      if(pc){
        /* before the talk there is no pace to be behind */
        if(!st.planned||!st.start){pc.textContent='';pc.className='jvp-pace';}
        else {
          var off=sec-st.planned;
          var mm=Math.floor(Math.abs(off)/60),
              ss=('0'+(Math.abs(off)%60)).slice(-2);
          pc.textContent=Math.abs(off)<30?'on time'
            :(mm+':'+ss+(off>0?' behind':' ahead'));
          pc.className='jvp-pace'
            +(Math.abs(off)<30?'':(off>0?' late':' ahead'));
          pc.title=Math.abs(off)<30?'You are on time'
            :'You planned to be at '+Math.floor(st.planned/60)+':'
              +('0'+(st.planned%60)).slice(-2)+' by now';
        }
      }
      /* what Running late saves (how far behind is already the pace
         chip's), and a Skip button while a few slides would catch up */
      var lsv=d.getElementById('jvp-saves'),jen=d.getElementById('jvp-enough');
      if(lsv&&typeof lateSays==='function'){
        var say=(mode==='view')?lateSays():null;
        lsv.textContent=say?say.saves:'';
        if(jen){
          jen.hidden=!(say&&say.enough);
          if(say&&say.enough){
            jen.textContent='Skip just '+lateNames(say.enough.pick)
              +', '+lateClock(say.enough.sec);
            jen.title='Skip just enough slides to catch up';
            jen.dataset.only=say.enough.pick.map(function(x){return x.i;})
              .join(',');
          }
        }
      }
      var av=d.getElementById('jvp-adv'),avs=advSay();
      if(av&&av.textContent!==avs) av.textContent=avs;
      var sc=d.getElementById('jvp-slideclock');
      if(sc){
        if(!st.talk) sc.textContent='';
        else {
          var left=Math.round(st.talk*60-sec);
          sc.textContent=left>=0
            ?(Math.floor(left/60)+':'+('0'+(left%60)).slice(-2)+' left')
            :(Math.floor(-left/60)+':'+('0'+((-left)%60)).slice(-2)
              +' OVER');
        }
      }
    },250);
    presenterPush();
    /* said once, here, when it is needed; the Present step only before the
       show, since during one this toast is on the audience's screen */
    toast('Presenter view is open. Drag it to your other screen'
      +(mode==='view'?'':', then press Present'));
  }
  /* the main window tells the presenter whenever anything moves */
  function presenterSync(){
    /* Running late's wording follows the slide */
    if(typeof syncLateButton==='function') syncLateButton();
    if(presWin&&!presWin.closed) presenterPush();
    /* ...and a live presentation's followers */
    if(typeof liveLeadSoon==='function') liveLeadSoon();
    /* ...and a phone used as the remote (66b) */
    if(typeof prmSoon==='function') prmSoon();
  }
  function buildsForSlide(i){
    /* stepping backwards into a slide shows it as you left it: fully
       built, and every flip book on its last frame */
    var s=pres.slides[i];return s?slideStops(s):0;
  }
  /* ---- How a slide arrives, and what travels with it ----

     1. Each slide has `s.trans`, its transition. It is per slide because
        a deck-wide setting cannot express one slide flying in from the
        last. A section may set a default.

     2. Objects are matched across slides by `oid`. ensureOids
        de-duplicates within a slide but not across slides, so a
        duplicated slide keeps its source's oids and its objects match for
        free. matchKey is the fallback for slides built separately.

     3. The animation is FLIP, which needs no second renderer: measure the
        outgoing slide's items, let renderSlide rebuild the page as usual,
        then put each surviving item back where it was with a transform
        and remove the transform. The browser animates the difference. The
        page underneath is already correct.

     4. FLIP composes with rotation. applyCommon writes `transform` for
        a.rot, so the FLIP transform is prefixed onto the existing value
        and removed by restoring the original string, never by clearing
        it. Clearing it would un-rotate every rotated object mid-talk. */
  var TRANS=[
    ['','Cut','The next slide appears at once'],
    ['fade','Fade','The old slide fades into the new slide'],
    ['black','Fade through black','The old slide fades to black, then the new one appears'],
    ['push','Push','The new slide pushes the old slide off'],
    ['wipe','Wipe','An edge sweeps across to show the new slide'],
    /* more kinds (45c-transitions.js has their directions) */
    ['cover','Cover','The new slide moves in over the old slide'],
    ['uncover','Uncover','The old slide moves off the new slide'],
    ['split','Split','The new slide opens from or closes to the middle'],
    ['zoom','Zoom','The old slide grows and fades into the new slide'],
    ['move','Move matching objects',
     'Objects on both slides move and resize between them']
  ];
  var TRANS_MS=420;
  /* How long. Each kind has its own natural length: a push as slow as a
     fade looks sluggish, and a wipe as quick looks like a glitch. A
     slide's s.tdur, in seconds, overrides it. */
  var TRANS_DEF_MS={fade:420,black:800,push:600,wipe:700,cover:600,
    uncover:600,split:700,zoom:500,move:420};
  function transDefMs(k){return TRANS_DEF_MS[transBase(k)]||TRANS_MS;}
  function transDurMs(i){
    var sl=(pres.slides||[])[i];
    var d=sl&&+sl.tdur;
    if(d>0) return Math.round(Math.max(0.1,Math.min(10,d))*1000);
    return transDefMs(transFor(i));
  }
  function transLabel(kind){
    var lab='',base=transBase(kind),way=transDirWords(kind);
    TRANS.forEach(function(t){if(t[0]===base) lab=t[1];});
    /* and the direction */
    return lab+(lab&&way?' '+way.toLowerCase():'');
  }
  /* the transition to use arriving at slide i: the slide's own, else its
     section's, else none. */
  function transFor(i){
    var sl=(pres.slides||[])[i];
    if(!sl) return '';
    if(typeof sl.trans==='string') return sl.trans;
    var sec=sl.sec&&(pres.sections||{})[sl.sec];
    if(sec&&typeof sec.trans==='string') return sec.trans;
    return '';
  }
  /* What an object is called when matching it across two slides: its oid
     when there is one (a duplicated slide keeps them), otherwise matchKey
     plus its position in reading order, the pairing Match slide uses. */
  function flipKeys(sl){
    var out={},seen={};
    var ord=orderedIdx(sl||{});
    ord.forEach(function(i){
      var a=(sl.annots||[])[i];
      if(!a||a.hide) return;
      var k=a.oid?('o:'+a.oid):null;
      if(!k){
        var mk=matchKey(a);
        seen[mk]=(seen[mk]||0)+1;
        k='m:'+mk+':'+seen[mk];
      }
      out[i]=k;
    });
    return out;
  }
  /* Whose decision this is. core.css already turns every transition off
     under prefers-reduced-motion, so asking here makes the preference
     explicit and lets the menu say so instead of offering a control that
     does nothing. Windows with animation effects switched off reports
     this, and so does headless Edge. */
  /* a press that plays motion (Preview, Play from here) plays it in full:
     what is asked inside motionAsk is answered yes */
  var motionAsked=0;
  function motionAsk(fn){
    motionAsked++;
    try{return fn();}finally{motionAsked--;}
  }
  function motionOK(){
    if(motionAsked) return true;
    try{
      return !window.matchMedia
        ||!matchMedia('(prefers-reduced-motion: reduce)').matches;
    }catch(e){return true;}
  }
  var _flipFrom=null,_transOld=null;
  /* measure the outgoing slide, before renderSlide empties the stage */
  function captureFlip(fromIdx){
    transStop();          /* one still playing is over */
    _flipFrom=null;_transOld=null;
    if(mode!=='view') return;
    /* and keep the outgoing slide itself. renderSlide empties the stage
       with innerHTML, so the element survives, detached and intact. Push,
       wipe, zoom and cross-fade need it, and nothing is drawn twice. */
    var oldEl=stage?stage.querySelector('.slide'):null;
    if(oldEl){
      var orr=oldEl.getBoundingClientRect();
      /* and its background and light, which are the next slide's by the
         time it plays */
      if(orr.width&&orr.height) _transOld={el:oldEl,r:orr,
        cls:oldEl.className,bg:deckEl.style.getPropertyValue('--page-bg')};
    }
    var sl=(pres.slides||[])[fromIdx];
    var layer=stage?stage.querySelector('.annot-layer'):null;
    if(!sl||!layer) return;
    var lr=layer.getBoundingClientRect();
    if(!lr.width||!lr.height) return;
    var keys=flipKeys(sl),map={};
    Object.keys(keys).forEach(function(i){
      var el=layer.querySelector('.an-item[data-idx="'+i+'"]');
      if(!el) return;
      var r=el.getBoundingClientRect();
      if(!r.width||!r.height) return;
      map[keys[i]]={x:r.left-lr.left,y:r.top-lr.top,
        w:r.width,h:r.height,in:flipInnerState(el)};
    });
    _flipFrom={map:map,lr:{w:lr.width,h:lr.height}};
  }
  /* The content, not the box. A content zoom (a.ts, written as `zoom` on
     the body node) and a crop (a.crop, a clip-path on the same node)
     change what shows inside an item without moving the .an-item, so
     playFlip's "nothing moved" guard would skip them.
     They are found by the style the renderer writes, not by class name,
     because a cell body, a locked version card and an image get the same
     two properties from three different branches. They are not flipped by
     rect: the body's box is the frame's, so there is nothing to see, and
     where the frame moves the body would be squashed a second time. Both
     properties are animatable, so each is transitioned from the old value
     to the new one and no rect is read. */
  function flipInnerEl(el){
    if(!el||!el.querySelector) return null;
    return el.querySelector('[style*="zoom"],[style*="clip-path"]');
  }
  function flipInnerState(el){
    var n=flipInnerEl(el); if(!n) return null;
    return {zoom:parseFloat(n.style.zoom)||0,
      clip:n.style.clipPath||n.style.webkitClipPath||''};
  }
  /* clip-path interpolates between two shapes of the same kind, and an
     uncropped body has none: stand an inset of nothing in for it, so
     cropping in (or out) is a transition like cropping further */
  function flipClip(s,other){
    return (!s&&/^inset\(/.test(other))?'inset(0% 0% 0% 0%)':s;
  }
  /* put the survivors back where they were, then let them travel */
  function playFlip(){
    var from=_flipFrom;
    _flipFrom=null;
    /* "skip animations" covers the transition between slides too: holding
       back builds while a transition still played would be only half of
       "no animations" */
    if(!from||mode!=='view'||!motionOK()||talkNoBuilds) return;
    var kind=transFor(cur),dur=transDurMs(cur);
    /* into another presentation, the talk's transition, where the slide
       has none of its own */
    var xk=(typeof pzCrossTake==='function')?pzCrossTake():'';
    if(!kind&&xk){kind=xk;dur=transDefMs(xk);}
    var base=transBase(kind);
    var old=_transOld;_transOld=null;
    var sl=pres.slides[cur];
    var layer=stage?stage.querySelector('.annot-layer'):null;
    if(!sl||!layer) return;
    var two=transCross(kind);     /* drawn with both slides: not Move */
    if(two){
      if(!playSlideTrans(two,old,dur)&&(base==='fade'||base==='black')){
        /* no old slide to fade from (the first slide of a talk): the
           new one fades in from the page, as it always did */
        var sEl=stage.querySelector('.slide');
        if(sEl){
          sEl.style.transition='none';
          sEl.style.opacity='0';
          void sEl.offsetWidth;
          sEl.style.transition='opacity '+dur+'ms ease';
          sEl.style.opacity='';
          setTimeout(function(){
            sEl.style.transition='';},dur+60);
        }
      }
      return;
    }
    if(base!=='move') return;
    var lr=layer.getBoundingClientRect();
    if(!lr.width||!lr.height) return;
    /* Measure where each figure settles, not where it was drawn. A placed
       figure is aspect-fitted a frame or two after its slide is in
       (fitFigFrame), so measured now it still has its stored box and the
       flip would squash it for the length of the transition. Fit them now,
       in this task, before any rect is read. A figure whose picture has
       not loaded keeps its own retries. */
    $$('.an-item',layer).forEach(function(el){
      if(el._fitNow) el._fitNow();});
    var keys=flipKeys(sl),moved=[],clipped=[],zoomed=[];
    Object.keys(keys).forEach(function(i){
      var was=from.map[keys[i]];
      if(!was) return;
      var el=layer.querySelector('.an-item[data-idx="'+i+'"]');
      if(!el) return;
      var r=el.getBoundingClientRect();
      if(!r.width||!r.height) return;
      var now={x:r.left-lr.left,y:r.top-lr.top,w:r.width,h:r.height};
      var dx=was.x-now.x,dy=was.y-now.y;
      var sx=was.w/now.w,sy=was.h/now.h;
      /* The same, one level in: what changes inside the frame. Done before
         the box's own guard, so a zoom or crop that left the box alone
         still animates. Neither reads a rect (see flipInnerEl). */
      var innerEl=flipInnerEl(el),wasIn=was.in;
      if(innerEl&&wasIn){
        var nowIn=flipInnerState(el);
        if(nowIn){
          /* a text size: `zoom` goes back to the old value and transitions
             to the new, so the words grow where they stand */
          if(wasIn.zoom>0&&nowIn.zoom>0
             &&Math.abs(wasIn.zoom/nowIn.zoom-1)>=0.01){
            innerEl.dataset.jvZoom=nowIn.zoom;
            innerEl.style.transition='none';
            innerEl.style.zoom=wasIn.zoom;
            zoomed.push(innerEl);
          }
          /* a crop is a clip-path, which the browser will interpolate
             between two insets — so hand it the old one and let the
             transition do the rest. Cropping in from nothing, or out to
             nothing, interpolates against an empty inset. */
          var wc=flipClip(wasIn.clip,nowIn.clip),
              nc=flipClip(nowIn.clip,wasIn.clip);
          if(wc&&nc&&wc!==nc&&/^inset\(/.test(wc)&&/^inset\(/.test(nc)){
            innerEl.dataset.jvClip=nc;
            innerEl.dataset.jvClipEnd=nowIn.clip;
            innerEl.style.transition='none';
            innerEl.style.clipPath=wc;
            innerEl.style.webkitClipPath=wc;
            clipped.push(innerEl);
          }
        }
      }
      /* a pixel here and there is not a move; animating it would only
         add a shimmer to a slide that did not change */
      if(Math.abs(dx)<1&&Math.abs(dy)<1
         &&Math.abs(sx-1)<0.01&&Math.abs(sy-1)<0.01) return;
      /* Prefixed, and restored by putting the original string back:
         applyCommon owns this property for a.rot, and clearing it would
         un-rotate every rotated object mid-talk */
      var base=el.style.transform||'';
      el.dataset.jvFlip=base;
      el.style.transformOrigin='0 0';
      el.style.transition='none';
      el.style.transform='translate('+dx+'px,'+dy+'px) scale('
        +sx.toFixed(4)+','+sy.toFixed(4)+') '+base;
      moved.push(el);
    });
    if(!moved.length&&!clipped.length&&!zoomed.length) return;
    void layer.offsetWidth;         /* one reflow for the whole set */
    moved.forEach(function(el){
      el.style.transition='transform '+dur+'ms cubic-bezier('
        +'.4,0,.2,1)';
      el.style.transform=el.dataset.jvFlip||'';
    });
    /* one body can be both zoomed and cropped, so each adds its property
       to whatever the other left in `transition` */
    function flipTrans(el,prop){
      var tr=el.style.transition;
      el.style.transition=(tr&&tr!=='none'?tr+',':'')
        +prop+' '+dur+'ms cubic-bezier(.4,0,.2,1)';
    }
    zoomed.forEach(function(el){
      flipTrans(el,'zoom');
      el.style.zoom=el.dataset.jvZoom;
    });
    clipped.forEach(function(el){
      flipTrans(el,'clip-path');
      el.style.clipPath=el.dataset.jvClip;
      el.style.webkitClipPath=el.dataset.jvClip;
    });
    setTimeout(function(){
      moved.forEach(function(el){
        el.style.transition='';
        el.style.transformOrigin='';
        /* restore, never clear: the base string is what applyCommon
           wrote and may carry a rotation */
        el.style.transform=el.dataset.jvFlip||'';
        delete el.dataset.jvFlip;
      });
      zoomed.forEach(function(el){
        el.style.transition='';
        delete el.dataset.jvZoom;
      });
      clipped.forEach(function(el){
        el.style.transition='';
        /* and the REAL end of it: an empty inset stood in for "no crop",
           which must not be left behind as one */
        var end=el.dataset.jvClipEnd;
        if(end){el.style.clipPath=end;el.style.webkitClipPath=end;}
        else{el.style.removeProperty('clip-path');
          el.style.removeProperty('-webkit-clip-path');}
        delete el.dataset.jvClip;
        delete el.dataset.jvClipEnd;
      });
    },dur+80);
  }
  /* Cut is an answer, not the absence of one. TRANS[0][0] is '', so
     `null` clears a slide's transition and '' is a real override of the
     section's default. Otherwise "arrives cut" and "follow the section"
     would be the same write. A section needs no such distinction, since
     nothing sits above it, so setSectionTrans still deletes. */
  function setTrans(i,kind){
    var ix=filmMeant(i),n=ix.length;
    if(!(pres.slides||[])[i]) return;
    ix.forEach(function(k){
      var sl=pres.slides[k];
      if(kind==null) delete sl.trans; else sl.trans=String(kind);});
    markDirty();
    if(typeof transRibbonSync==='function') transRibbonSync();
    toast(kind==null
      ?((n>1?n+' slides use their':'This slide uses its')
        +' section’s transition: '+transLabel(transFor(i)).toLowerCase())
      :('Slide transition'+(n>1?', '+n+' slides':'')+': '
        +transLabel(kind).toLowerCase()));
    if(i===cur) transPreview();
  }
  /* ---- The ribbon's controls for the above ----
     Declarations only; transRibbonBoot runs from the boot sequence. */
  function transRibbonBoot(){
    TRANS.forEach(function(t){
      var b=$(transBtnId(t[0]));
      if(!b) return;
      b.addEventListener('click',function(e){
        e.stopPropagation();
        setTrans(cur,transPick(transFor(cur),t[0]));
        transRibbonSync();
      });
    });
    var door=$('#trans-scope');
    if(door) door.addEventListener('click',function(e){
      e.stopPropagation();openTransScope(door);});
    transDirBoot();
    transPreviewBoot();
    /* how long this slide's transition takes, in seconds, like
       PowerPoint's Duration box. The kind's own length is shown until you
       change it, and putting that back stores nothing. */
    var du=$('#trans-dur');
    if(du) du.addEventListener('change',function(){
      var sl=(pres.slides||[])[cur]; if(!sl) return;
      var v=parseFloat(du.value);
      var def=transDefMs(transFor(cur))/1000;
      if(!(v>0)||Math.abs(v-def)<0.005) delete sl.tdur;
      else sl.tdur=Math.round(Math.max(0.1,Math.min(10,v))*100)/100;
      markDirty();transRibbonSync();
      toast('This slide\u2019s transition takes '
        +(transDurMs(cur)/1000)+' s');
    });
  }
  /* ---- Who gets this transition ----
     A menu of scopes: this slide, all slides, a range, sections. Every
     scope writes the transition onto each slide it names. It does not
     write a section default for the section scope: a default and a
     per-slide override cannot both apply, the slide wins, so setting the
     default on a section whose slides carry their own would appear to do
     nothing. `pres.sections[id].trans` is left alone, so a default set
     from the filmstrip menu still governs slides with no answer of their
     own. */
  function transKindNow(){
    /* the effective one, so a scope means what you can see on this
       slide -- inside a section that may be the section's */
    var sl=(pres.slides||[])[cur];
    return (sl&&typeof sl.trans==='string')?sl.trans:transFor(cur);
  }
  function transGiveTo(idxs,kind,what){
    if(!idxs||!idxs.length) return;
    /* and its length, as it is on this slide */
    var td=(pres.slides||[])[cur]&&(pres.slides||[])[cur].tdur;
    idxs.forEach(function(i){
      var s=(pres.slides||[])[i]; if(!s) return;
      s.trans=String(kind);
      if(td) s.tdur=td; else delete s.tdur;
    });
    markDirty();renderFilm();transRibbonSync();
    toast(what+': '+transLabel(kind).toLowerCase());
  }
  function transAllIdxs(){
    return (pres.slides||[]).map(function(s,i){return i;});
  }
  function openTransScope(btn){
    var old=$('#trans-scope-menu'); if(old) old.remove();
    var m=document.createElement('div');
    m.className='sh-menu match-menu';m.id='trans-scope-menu';
    var kind=transKindNow();
    function row(icon,label,fn){
      var b=document.createElement('button');
      b.className='dbtn vw-opt';
      b.innerHTML=bic(icon)+' ';
      /* a section name is user data and stays a text node */
      b.appendChild(document.createTextNode(label));
      b.addEventListener('click',function(e){
        e.stopPropagation();overlayDrop(m);fn();});
      m.appendChild(b);
      return b;
    }
    if(typeof menuHead==='function')
      menuHead(m,'give \u201c'+transLabel(kind).toLowerCase()+'\u201d to');
    row('frame','This slide',function(){
      transGiveTo([cur],kind,'This slide arrives');});
    var runs=(typeof sectionRuns==='function')
      ?sectionRuns().filter(function(r){return r.id;}):[];
    runs.forEach(function(r){
      var idxs=[],i;
      for(i=r.at;i<r.at+r.n;i++) idxs.push(i);
      row('film',r.name,function(){
        transGiveTo(idxs,kind,'Every slide in \u201c'+r.name+'\u201d arrives');});
    });
    row('together','All slides',function(){
      transGiveTo(transAllIdxs(),kind,'Every slide arrives');});
    row('scope','Choose slides',function(){transScopeDlg(kind);});
    overlayMount(btn,m);
  }
  /* The tick list, which is where "in range" lives: a list grouped by
     section with a tri-state header per section can express a range, a
     section, several sections or an arbitrary handful. Its exclusion map
     is keyed on the slide object rather than its index, as the Apply
     dialog's is, because a splice from move/delete/duplicate would
     silently re-point an index-keyed set. */
  /* Also used for the code's colours (cbThemeScope): `opt` gives the
     wording and what Give does: {what, give(list)} */
  function transScopeDlg(kind,opt){
    var dlg=$('#ts-dlg'); if(!dlg) return;
    var off=new WeakMap();
    function has(s){return !!s&&!off.has(s);}
    function idxs(){
      var out=[];
      (pres.slides||[]).forEach(function(s,i){if(has(s)) out.push(i);});
      return out;
    }
    function sync(){
      var n=idxs().length,ok=$('#ts-ok');
      if(ok){ok.disabled=!n;
        ok.textContent=n?('Apply to '+n+' slide'+(n===1?'':'s')):'Apply';}
    }
    function build(){
      var w=$('#ts-what');
      if(w) w.textContent=opt?opt.what:('Gives “'+transLabel(kind)
        +'” to the slides you tick.');
      var host=$('#ts-scope'); if(!host) return;
      host.innerHTML='';
      ((typeof sectionRuns==='function')?sectionRuns():[{id:'',name:'',
        at:0,n:(pres.slides||[]).length}]).forEach(function(r){
        var i;
        if(r.id){
          var h=document.createElement('div');h.className='aa-sech';
          var hck=document.createElement('input');hck.type='checkbox';
          var on=0;
          for(i=r.at;i<r.at+r.n;i++) if(has(pres.slides[i])) on++;
          hck.checked=on>0;hck.indeterminate=on>0&&on<r.n;
          hck.addEventListener('change',function(){
            for(var j=r.at;j<r.at+r.n;j++){
              var s2=pres.slides[j]; if(!s2) continue;
              if(hck.checked) off.delete(s2); else off.set(s2,1);
            }
            build();sync();});
          h.appendChild(hck);
          var ht=document.createElement('span');
          ht.textContent=r.name;h.appendChild(ht);
          host.appendChild(h);
        }
        var grid=document.createElement('div');grid.className='aa-grid';
        for(i=r.at;i<r.at+r.n;i++)(function(i2){
          var sl=(pres.slides||[])[i2]; if(!sl) return;
          var lab=document.createElement('label');lab.className='find-ck';
          var ck=document.createElement('input');ck.type='checkbox';
          ck.checked=has(sl);
          ck.addEventListener('change',function(){
            if(ck.checked) off.delete(sl); else off.set(sl,1);
            build();sync();});
          lab.appendChild(ck);
          var n2=document.createElement('span');
          n2.className='aa-slide-n';n2.textContent=slideNo(i2);lab.appendChild(n2);
          var t2=document.createElement('span');
          t2.className='aa-slide-t';
          t2.textContent=(typeof slideTitle==='function')?slideTitle(sl):'';
          lab.appendChild(t2);
          lab.title=t2.textContent;
          grid.appendChild(lab);
        })(i);
        host.appendChild(grid);
      });
    }
    function close(){dlg.hidden=true;}
    function bind(id,fn){
      var b=$('#'+id); if(!b) return;
      b.onclick=function(e){e.stopPropagation();fn();};
    }
    bind('ts-all',function(){off=new WeakMap();build();sync();});
    bind('ts-none',function(){
      (pres.slides||[]).forEach(function(s){off.set(s,1);});build();sync();});
    bind('ts-close',close);
    bind('ts-cancel',close);
    bind('ts-ok',function(){
      var list=idxs();close();
      if(opt){opt.give(list);return;}
      transGiveTo(list,kind,list.length===1?'That slide arrives'
        :(list.length+' slides arrive'));});
    /* the canvas listens for Escape and for plain letters, so a dialog
       on top of it stops the key before it can nudge a shape */
    dlg.onkeydown=function(e){
      e.stopPropagation();
      if(e.key==='Escape'){e.preventDefault();close();}};
    dlg.onclick=function(e){if(e.target===dlg) close();};
    build();sync();
    dlg.hidden=false;
  }
  function transBtnId(kind){
    return '#trans-'+(kind===''?'cut':kind);
  }
  function transRibbonSync(){
    if(!(pres.slides||[]).length) return;
    var now=transFor(cur);
    TRANS.forEach(function(t){
      var b=$(transBtnId(t[0]));
      if(b) b.setAttribute('aria-pressed',
        (transBase(now)===t[0]).toString());
    });
    transDirSync(now);
    var pv=$('#trans-preview');   /* a cut is nothing to see: no Preview */
    if(pv&&pv.hidden===!!now){pv.hidden=!now;rbnRegroupFor(pv);}
    /* a cut takes no time */
    var du=$('#trans-dur');
    if(du){
      du.disabled=!now;
      du.value=now?String(transDurMs(cur)/1000):'';
    }
    advRibbonSync();   /* the slide's times, the same way */
  }
  /* A section's own colour. '' puts it back on the automatic cycle.
     Refreshes, because a heading wearing '@section' must repaint and the
     strip's dot must follow. */
  function setSectionColor(id,hex){
    var m=(pres.sections||{})[id]; if(!m) return;
    if(/^#[0-9a-f]{6}$/i.test(hex||'')) m.color=hex; else delete m.color;
    markDirty();refresh();
    toast(m.color?('This section\u2019s colour is '+m.color)
      :'This section is back on the automatic colour');
  }
  function setSectionTrans(id,kind){
    var m=(pres.sections||{})[id]; if(!m) return;
    if(kind) m.trans=kind; else delete m.trans;
    markDirty();renderFilm();
    /* the Animation tab's tiles describe the current slide, and its
       section default just changed, so they are synced again */
    if(typeof transRibbonSync==='function') transRibbonSync();
    var lab=transLabel(kind);
    var here=(pres.slides||[])[cur];   /* preview if this slide follows the section default */
    if(here&&here.sec===id&&typeof here.trans!=='string') transPreview();
    toast('Every slide in this section arrives: '+lab.toLowerCase());
  }
  /* ---- Finding a slide while presenting ----
     One matcher serves both windows: `slideHits` answers "where is the
     slide about X" for the presenter view and for the single-screen show,
     so the two cannot disagree.

     A slide's words are its name, every piece of text on it (text boxes,
     table cells, captions, a title slide's title and subtitle) and its
     speaker notes. A hit only in the notes says so, because jumping to a
     slide expecting to see the word on screen and not finding it is worse
     than not finding the slide.

     The map is the search results: a search box filters the overview
     (every slide, in its sections, click to go), which also makes the map
     reachable while presenting. */
  function slideWords(sl){
    if(!sl) return {on:'',notes:''};
    var on=[];
    if(sl.label) on.push(sl.label);
    if(sl.layout==='title'){on.push(sl.title||'');on.push(sl.sub||'');}
    (sl.annots||[]).forEach(function(a){
      if(!a||a.hide) return;
      /* and those of what it turns into (47f) */
      if(a.k==='text'||a.k==='rect') stpTexts(a).forEach(function(t){
        if(t[1]) on.push(t[1]);});
      if(a.k==='table'&&Array.isArray(a.rows))
        a.rows.forEach(function(r){
          (r||[]).forEach(function(c){
            if(typeof c==='string'&&c) on.push(c);
            else if(c&&typeof c.t==='string'&&c.t) on.push(c.t);
          });
        });
      if(a.cap&&typeof a.cap==='string') on.push(a.cap);
      /* what a picture says it shows: a PDF page's words, a Mermaid
         diagram's */
      if(a.k==='image'&&!a.dec)
        on.push(a.mmd&&a.mmd.t?String(a.mmd.t):String(a.alt||''));
      /* A notebook card's words are on the slide. Cells were reached only
         through the single slideTitle() call below, which returns one
         title, so prose placed from a notebook would be missed by search.
         embBody has already parsed the html for cellFacets. */
      if(a.k==='cell'&&a.ref){
        var it=resolveRef(a.ref);
        if(it&&it.title) on.push(it.title);
        var bn=(typeof embBody==='function')?embBody(a.ref):null;
        /* A live page keeps the card in the notebook's own DOM rather
           than in the embedded map, and a deck can be opened either way
           — so ask the map first and the page second, and never come
           back with nothing when the words are plainly there. */
        var live=(!bn&&typeof cardEl==='function')?cardEl(a.ref):null;
        var bt=String((bn&&bn.textContent)||(live&&live.textContent)||'')
          .replace(/\s+/g,' ').trim();
        /* The code counts too. A frame showing a code card draws the
           code, so a name defined in it is as visible on the slide as a
           paragraph is, and the function that made a figure is the
           commonest thing to hunt a slide by. */
        var ef=(typeof embFor==='function')?embFor(a.ref):null;
        var ct=(ef&&ef.code)?String(ef.code).replace(/\s+/g,' ').trim():'';
        /* Generous, because this string is what the search matches and
           the snippet is cut from around the hit rather than from the
           front of it — a tight cap here would put a word plainly on
           the slide back out of reach, which is the whole defect. The
           bound is only about the cost of running this per keystroke. */
        [bt,ct].forEach(function(w){
          if(w) on.push(w.length>4000?w.slice(0,4000):w);});
      }
    });
    var t=slideTitle(sl);
    if(t) on.push(t);
    /* slideTitle usually returns one of the pieces already collected --
       a slide whose only text is its heading is named by that heading --
       so the snippet would otherwise read "the word · the word" */
    var seen={},uniq=[];
    on.forEach(function(p){
      var k=String(p).trim(); if(!k||seen[k]) return;
      seen[k]=1;uniq.push(k);
    });
    return {on:uniq.join(', '),notes:(sl.notes||'')};
  }
  /* every slide whose words contain the query, in deck order, each with
     enough context to tell one hit from another */
  function slideHits(q){
    q=String(q||'').trim().toLowerCase();
    if(!q) return [];
    var out=[];
    (pres.slides||[]).forEach(function(sl,i){
      var w=slideWords(sl);
      var inOn=w.on.toLowerCase().indexOf(q)>=0;
      var inNotes=w.notes.toLowerCase().indexOf(q)>=0;
      if(!inOn&&!inNotes) return;
      /* the snippet comes from wherever the hit actually was */
      var src=inOn?w.on:w.notes;
      var at=src.toLowerCase().indexOf(q);
      var from=Math.max(0,at-28);
      out.push({i:i,onSlide:inOn,
        where:inOn?'':'in the notes',
        snip:(from?'…':'')+src.slice(from,at+q.length+34).trim()
          +((at+q.length+34)<src.length?'…':'')});
    });
    return out;
  }
  /* ---- Deck history ----
     Snapshots on save, a slide-by-slide comparison of two versions, and
     recovery of a destroyed slide.

     1. IndexedDB, not localStorage. A snapshot is the whole deck,
        including placed images as data URIs, and localStorage's quota is
        too small for twenty copies (it is why self-contained decks keep
        figures out of the pres object). IndexedDB is already open for
        file handles.
        There is one record per snapshot, plus a small index holding only
        what the list needs to draw itself (as `pres.cuts` holds only
        names). Keeping the list in one record would rewrite every
        snapshot on every save.

     2. The notebook's rule: one version on open, one on every explicit
        save, deduplicated when nothing changed, capped. The dedupe is what
        makes "open, look, close" free.

     3. The comparison pairs slides by `sid`. Pairing by index reports
        everything below an inserted slide as changed. With a durable name
        per slide the answer is accurate: changed, moved, new or gone. A
        sid is minted whenever a deck is recorded. Snapshots from before
        that fall back to positional pairing, and the panel says so.

     4. A mini diagram first, the real render on demand. Rendering forty
        slides twice in full is slow and most rows are identical. The
        strip's thumbnail shows a moved box or a lost figure at a glance;
        opening a row renders both sides with the same renderer. */
  var HIST_KEEP=20,histOps=Promise.resolve();
  /* ---- Branches ----
     The history is a tree, not a list: going back to an older version and
     carrying on must fork rather than rewrite what "before" means.

     `histHead` is where the live deck sits: the snapshot it descends
     from. Every new snapshot records it as `p`, then becomes it. Going
     back to an older version moves the head there, so the next save
     forks.

     `br` is the branch's name, inherited from the parent so a branch
     costs one naming, not one per save.

     HIST_KEEP=20 still evicts the oldest entry, which can be one that
     others descend from, so eviction splices: every child of a dropped
     entry is re-pointed at that entry's own parent first. Otherwise rows
     would point at an id that no longer exists. */
  var histHead=null;   /* the snapshot the live deck descends from */
  var histBranch='';   /* ...and the branch it is on ('' = the trunk) */
  /* A snapshot is one write, and so is each thing that reads a list and
     writes it back. Serialising them keeps two quick Saves from
     interleaving, and a rename waits behind a save already in flight. The
     write itself is one transaction that reads the list again inside it
     (46b-version-store.js vsAdd), which keeps two tabs from erasing each
     other's entry. */
  function histRun(fn){
    var run=histOps.then(fn).catch(function(){return false;});
    histOps=run.then(function(){});
    return run;
  }
  /* Where you are in the tree, kept between sessions. The pointer is one
     small value stored with the index. Seeding validates it against the
     index (the snapshot it points at may have been evicted), and a
     history with no pointer falls back to the tip, the linear
     assumption, instead of re-rooting. Without the stored pointer a
     reload would forget the head and the next save would write a
     parentless root. */
  function histPtrSave(name){
    var ptr={h:histHead||'',br:histBranch||''};
    return vsEdit(vsKey(name),function(cur){cur.ptr=ptr;return true;})
      .catch(function(){}).then(function(){hfLoad(name);});
  }
  function histSeed(){
    var name=pres&&pres.name;
    if(!name) return Promise.resolve(false);
    return histRun(function(){
      var K=vsKey(name);
      /* what an older Junoview left under this name comes over first
         (vsTake) */
      return vsTake(K).then(function(){return vsIndex(K);})
        .then(function(rec){
          var ptr=rec.ptr,ix=rec.ix;
          /* the deck can have been switched while this read was queued;
             writing the OLD deck's pointer onto the new one would be
             the exact cross-parenting loadPresentation guards against */
          if(!pres||pres.name!==name) return false;
          var hit=null;
          ix.forEach(function(e){
            if(ptr&&e.id===ptr.h) hit=e;});
          if(hit){
            histHead=hit.id;
            histBranch=(ptr.br!=null&&ptr.br!=='')?ptr.br:(hit.br||'');
          } else if(ix.length){
            var tip=ix[ix.length-1];
            histHead=tip.id;histBranch=tip.br||'';
          } else {histHead=null;histBranch='';}
          hfLoad(name);   /* what a file save of it carries */
          return true;
        });
    });
  }
  /* the list of a presentation's versions. Whatever looks at a
     presentation's versions asks this first, and this first takes in what
     lies under the older keys for the name */
  function histIndexAt(name){
    var K=vsKey(name);
    return vsTake(K).then(function(){return vsIndex(K);})
      .then(function(rec){return rec.ix;});
  }
  function histIndex(){
    var name=pres.name;
    return histOps.then(function(){return histIndexAt(name);})
      .catch(function(){return [];});
  }
  /* the whole deck as it stands, in the form a save would write */
  function histText(){
    ensureSids(true);
    return JSON.stringify(normPres(pres));
  }
  /* Capture synchronously. No delayed IndexedDB callback is allowed to
     discover that the deck was renamed, edited, or given another slide
     while a file/server write was awaiting its result. */
  function histCapture(){
    if(!pres||!pres.slides) return null;
    /* deck and deckGen come after txt (a literal's values are read in
       order) because histText's ensureSids can mint ids, which changes the
       deck (deckGen; see histClean), though it is no undo step */
    try{return {name:pres.name||'untitled',txt:histText(),
      n:pres.slides.length,deck:pres,gen:deckGen};}
    catch(e){return null;}
  }
  /* ---- Opening an unchanged deck takes no snapshot ----
     Serialising the whole deck on every arrival, then reading the last
     stored snapshot back to find it identical, is wasted work. This is
     the deck object and edit count (deckGen) at the last stored-or-matched
     snapshot: the same deck at the same count has nothing new to keep. */
  var histClean=null;
  function histUnchanged(){
    return !!(histClean&&pres&&histClean.deck===pres
      &&histClean.gen===deckGen&&histClean.name===(pres.name||'untitled'));
  }
  /* ---- A checkpoint is a snapshot you meant ----
     Every other snapshot is a side-effect of opening, saving or
     restoring, and the keep-the-newest-twenty rule discards them in
     arrival order. `mark` names a snapshot and keeps it. */
  function snapTake(why,captured,ready,mark){
    /* a guide's practice file keeps no versions, nor does a file while its
       practice slide is in it, nor a visited one (57z3) */
    if(typeof gdScratchHeld==='function'&&(gdScratchHeld()||gdPracticeOn()))
      return Promise.resolve(false);
    if(typeof visitHeld==='function'&&visitHeld())
      return Promise.resolve(false);
    var cap=captured||histCapture();
    if(!cap) return Promise.resolve(false);
    var gate=(ready===undefined)
      ?Promise.resolve(true)
      :Promise.resolve(ready).catch(function(){return false;});
    /* Queue now, even when the successful write is still pending. A
       rename initiated after the Save then waits behind this operation
       and migrates the snapshot to the new name. */
    return histRun(function(){
      return gate.then(function(ok){
        if(!ok) return false;
        return histIndexAt(cap.name).then(function(ix){
          /* the text cut at its pictures and each picture named: what is
             written, and what the last version is compared with (pieces
             against pieces: no stored text is read back) */
          return vsPack(cap.txt).then(function(pk){
            var last=ix[ix.length-1];
            var write=function(){
              return snapWrite(cap,ix,why,mark,pk).then(function(r){
                if(r) histKept(cap);return r;});
            };
            /* a merge is recorded even where every choice was to keep
               what is here, so settled choices are not asked again */
            if(cap.mg) return write();
            /* Deduped. Open, look, close should cost nothing, and a
               history with the same deck in it nine times cannot be
               read. A checkpoint is taken even when nothing changed:
               you are marking this moment, not this content */
            if(!last||mark||last.len!==cap.txt.length||last.n!==cap.n)
              return write();
            return vsIs(vsKey(cap.name),last.id,pk,cap.txt)
              .then(function(same){
                if(same){histKept(cap);return false;}
                return write();
              });
          });
        });
      });
    });
  }
  /* the stored history now ends with this capture's content */
  function histKept(cap){
    histClean=cap&&cap.deck?{deck:cap.deck,gen:cap.gen,name:cap.name}:null;
  }
  /* A checkpoint is never the one thrown away. Only unmarked entries are
     candidates, oldest first; if a deck were all checkpoints the list
     simply grows. Takes them out of `next` and hands them back. */
  /* Nor is a branch. The newest version of every branch is kept, and the
     version two branches parted at, since a merge is worked out against
     it. The version a merge took a slide from is kept for the same
     reason, as is the version the merge made. */
  function histKeepers(next){
    var keep={},by={},tip={};
    next.forEach(function(e){by[e.id]=e;});
    if(next.every(function(e){return (e.br||'')===(next[0].br||'')&&!e.mg;}))
      return keep;                     /* one branch: the rule as it was */
    next.forEach(function(e){
      var br=e.br||'',t=tip[br],p=by[e.p];
      if(!t||(e.at||0)>=(t.at||0)) tip[br]=e;
      if(p&&(p.br||'')!==br) keep[p.id]=1;
      (Array.isArray(e.mg)?e.mg:[]).forEach(function(m){
        if(m&&by[m.v]) keep[m.v]=1;});
    });
    Object.keys(tip).forEach(function(br){keep[tip[br].id]=1;});
    return keep;
  }
  function histEvict(next){
    var over=next.length-HIST_KEEP,drop=[],keep=over>0?histKeepers(next):{};
    for(var di=0;di<next.length&&over>0;di++){
      if(next[di].mk||keep[next[di].id]) continue;
      drop.push(next[di]);over--;
    }
    /* Splice, don't sever. The dropped entries are the oldest, and on a
       tree they can have children; re-point each child at its grandparent
       so the tree stays connected and merely gets shallower. Done
       oldest-first, and over the dropped entries as well as the kept
       ones, so a run of dropped ancestors collapses in one pass (a merge
       can drop several at once). */
    var all=next.slice();
    drop.forEach(function(d){
      all.forEach(function(e2){
        if(e2.p===d.id){
          if(d.p) e2.p=d.p; else delete e2.p;
        }
      });
    });
    drop.forEach(function(d){
      var at=next.indexOf(d); if(at>=0) next.splice(at,1);
    });
    return drop;
  }
  /* `pk`: the capture's text, cut and named (vsPack) */
  function snapWrite(cap,ix,why,mark,pk){
    var id='v'+(Date.now().toString(36))
      +Math.random().toString(36).slice(2,5);
    var ent={id:id,at:Date.now(),why:why||'saved',
      n:cap.n,len:cap.txt.length};
    /* absent-is-default, the rule the deck format follows everywhere: a
       trunk snapshot with no parent stores neither key, so a history
       written before branches existed reads as a trunk and is right */
    if(histHead) ent.p=histHead;
    if(histBranch) ent.br=histBranch;
    if(mark) ent.mk=1;              /* a checkpoint is kept, and shown as kept */
    if(cap.mg) ent.mg=cap.mg;       /* what a merge took from */
    histHead=id;
    histNoteWrite();      /* the idle rule's clock */
    var br=histBranch||'';
    /* One transaction: the pictures the store lacks, the version, the
       list with the head on the new version, then what eviction lets go
       and the pictures nobody names any more. A crash anywhere leaves the
       history as it was. */
    return vsAdd(vsKey(cap.name),[{e:ent,pk:pk}],
      {ptr:function(){return {h:id,br:br};}}).then(function(){
      /* what a file carries of the new version, from the pieces in hand:
         no version is read back to save a file */
      hfNote(id,pk);
      return histPtrSave(cap.name);   /* the head moved */
    }).then(function(){return true;}).catch(function(){return false;});
  }
  /* A version's text is its pieces and its pictures, read and put
     together again; this can take a moment for a presentation of many
     pictures. `asIs`: its figures by the names it has them under, and not
     by the ones they go by now (refsNow). */
  function snapRead(id,asIs){
    var K=vsKey(pres.name);
    return histOps.then(function(){return vsTake(K);}).then(function(){
      return vsText(K,id);
    }).then(function(t){
      if(typeof t!=='string') return null;
      try{t=JSON.parse(t);}catch(e){return null;}
      return asIs||!t||!Array.isArray(t.slides)?t:refsNow(t,pres);
    }).catch(function(){return null;});
  }
  /* A copy of presentation `name` that is about to be lost from where it
     was (its file, changed elsewhere, is written again; a newer file takes
     its place), kept among its versions: on a branch of its own, `br`, or
     where the presentation is in its history, unless the last version is
     that very copy. `alone`: it comes from no version here (histComesFrom
     says what it does come from). `why`: what History says of it. Resolves
     to its id, '' when it is there already. Not through the queue
     (histRun): a save waits for this, and the queue may be waiting for that
     save. */
  function histKeepCopy(name,deck,br,alone,why){
    var K=vsKey(name),d=normPres(deep(deck));
    d.name=name;
    var txt=JSON.stringify(d),kept='';
    return vsTake(K).then(function(){return vsPack(txt,true);})
      .then(function(pk){
        return vsIndex(K).then(function(rec){
          var at=rec.ptr&&rec.ptr.h,last=rec.ix[rec.ix.length-1];
          var e={id:'v'+(Date.now().toString(36))
            +Math.random().toString(36).slice(2,5),at:Date.now(),
            why:why||'saved',n:d.slides.length,len:txt.length};
          if(alone){
            if(br) e.br=br;
          } else if(rec.ix.some(function(x){return x.id===at;})){
            e.p=at;
            if(br||rec.ptr.br) e.br=br||rec.ptr.br;
          }
          return (br||!last?Promise.resolve(false):vsIs(K,last.id,pk,txt))
            .then(function(same){
              if(same) return null;
              kept=e.id;
              return vsAdd(K,[{e:e,pk:pk}],{sort:true});});
        });
      }).then(function(){
        if(pres&&pres.name===name) hfLoad(name);
        return kept;});
  }
  /* The version `id` is a file's own copy, kept by histKeepCopy; `h` is
     the versions the file carries, taken in since (hfAdopt). It comes from
     the version the file was at, or the nearest before that which is kept
     here, so what the file and the presentation here share is known
     (mgBaseId). */
  function histComesFrom(name,id,h){
    var by={},at=h&&h.head;
    ((h&&Array.isArray(h.versions)&&h.versions)||[]).forEach(function(v){
      if(v&&v.e&&typeof v.e.id==='string') by[v.e.id]=v.e;});
    if(!id||typeof at!=='string') return Promise.resolve(false);
    return histRun(function(){
      return vsEdit(vsKey(name),function(cur){
        var e=null,have={},seen={};
        cur.ix.forEach(function(x){
          if(x.id===id) e=x; else have[x.id]=1;});
        while(at&&have[at]!==1&&!seen[at]){
          seen[at]=1;at=by[at]&&typeof by[at].p==='string'?by[at].p:'';}
        if(!e||have[at]!==1||e.p===at) return false;
        e.p=at;
        return true;
      });
    }).then(function(did){if(did) hfLoad(name);return did;});
  }
  /* A deleted presentation's history goes with it. Kept under its name,
     it would become the history of the next presentation given that name
     (New picks the first free "presentation-N"), whose History would list
     the deleted deck's versions and could put them back. Queued like a
     rename, so it cannot cut across a snapshot still being written. What
     an older Junoview left under the name goes too.
     What goes is read first, and is in histGone until the page's next
     turn: the step of File control's Undo that deleted the file takes it
     from there (folderUndoDid), to bring it back with the file. */
  var histGone={};     /* name -> a promise of its versions (vsHold) */
  function histDrop(name){
    if(!name) return Promise.resolve(false);
    var K=vsKey(name);
    histGone[name]=histRun(function(){return vsHold(K);});
    setTimeout(function(){delete histGone[name];},0);
    return histRun(function(){
      return vsOldDrop(K).then(function(){return vsDropAll(K);})
        .then(function(){
          delete hfFiles[name];delete vsMoveSt[K];return true;});
    });
  }
  /* ...and back, under the name its file came back by */
  function histPutBack(name,gone){
    return histRun(function(){
      return gone.then(function(had){
        return had?vsPutBack(vsKey(name),had):false;});
    });
  }
  /* Move every version with the deck: the pictures move with the
     versions, in one transaction (vsRenameAll), so an interruption
     leaves the history under one name or the other, whole. */
  function histRename(oldName,newName){
    if(!oldName||!newName||oldName===newName)
      return Promise.resolve(false);
    return histRun(function(){
      var K1=vsKey(oldName),K2=vsKey(newName);
      return vsTake(K1).then(function(){return vsIndex(K1);})
        .then(function(rec){
          if(!rec.ix.length) return false;
          /* nothing an older Junoview left under the new name is taken
             for this presentation's later */
          return vsOldDrop(K2).then(function(){
            return vsRenameAll(K1,K2);
          }).then(function(moved){
            if(!moved) return false;
            delete hfFiles[oldName];hfLoad(newName);return true;});
        });
    });
  }
  /* ---- The history travels with the file ----
     Versions live in this browser's IndexedDB under the deck's name,
     twenty deep. A file carries them beside the deck (`history`, by deck
     name, next to `presentations`), and opening it restores any this
     browser lacks, by id. A file opened twice adds nothing the second
     time, and two computers saving into one file end up with both sets.

     To keep the file small the versions share what they have in common.
     Each is its deck with the slides taken out plus a list of slides.
     Every distinct slide and every distinct deck-without-slides is
     written once in `pool`. A string over HF_BIG (such as a picture) is
     written once in `big` and named in the pool (NUL + "jvf<n>", as
     histBigRep names them for undo). The deck keeps its `slides` key, as
     0, so a version unpacked here is the very text it was stored as and
     snapTake's dedupe still sees it as the same.

     A file is written synchronously (its text is taken before the save
     dialog), so what it needs is ready beforehand: hfFiles holds it per
     deck, refreshed whenever the store or its pointer changes. Writers
     for decks not on screen load theirs first.

     A save reads no version back. What is kept ready is each version's
     split form made from its pieces: the text between its pictures, with
     a short token where each picture was (hfLean). It is read once, holds
     no picture, and for a version this page wrote is made from the pieces
     in hand (hfNote). The `history` object is made when the file is
     (hfFor): a picture the presentation still holds is the presentation's
     own string, found by its name, so no picture is read from the store.

     What a file carries of its versions is a choice (File size, fszHist):
       'all'   every version with every picture;
       'lean'  every version, without the pictures no longer in the
               presentation (the default). Such a picture is written as
               one small placeholder (hfGone) in place of its bytes, so
               deleting a picture makes the file smaller at the next save.
               Every box keeps its place, size, crop and words; only
               pictures (data:image URIs) are left out, never text;
       'none'  no versions.
     The file format is unchanged (DECK-FORMAT.md, `history`). In this
     browser nothing is lost: the store keeps every picture, and a version
     this browser has is never replaced by a file's (hfAdopt asks for the
     id before it unpacks anything). The placeholder carries the name of
     the picture it stands for, so a version taken in from a file gets the
     picture back where this browser's store still holds one of that name
     (vsPack, vsPutOne). */
  var HF_BIG=8192,HF_NUL=String.fromCharCode(0);
  var hfParts={};      /* version id -> its split form, made once */
  var hfFiles={};      /* deck name -> what a file of it is written from */
  var hfWaiting={};    /* deck name -> a load queued and not yet begun */
  /* The split form of a stored version, with no picture read: its pieces
     joined by a token where each picture was (NUL, "jvp", the picture's
     name, ";", inside the JSON string the picture was in), read as JSON
     with the slides taken out. Returns {d, s, p}, or null where the
     pieces cannot be read so: a text that already holds such a token, a
     picture cut where no JSON string is (a key), or no JSON at all. That
     version is split whole, pictures and all (hfRaw). */
  function hfLean(rec){
    if(!rec||!Array.isArray(rec.t)||!Array.isArray(rec.p)
       ||rec.t.length!==rec.p.length+1) return null;
    var esc='\\u0000jvp',tok=HF_NUL+'jvp',lean=rec.t[0],i,n=0,o;
    if(lean.indexOf(esc)>=0) return null;
    for(i=0;i<rec.p.length;i++){
      if(rec.t[i+1].indexOf(esc)>=0) return null;
      lean+=esc+rec.p[i]+';'+rec.t[i+1];
    }
    try{
      o=JSON.parse(lean,function(k,v){
        if(typeof v==='string'&&v.indexOf(tok)>=0)
          n+=v.split(tok).length-1;
        return v;
      });
    }catch(e){return null;}
    /* every token came out inside a value, where a file's writer puts
       the picture back */
    if(n!==rec.p.length||!o||typeof o!=='object'||Array.isArray(o))
      return null;
    var sl=Array.isArray(o.slides)?o.slides:[];
    o.slides=0;
    return {d:JSON.stringify(o),
      s:sl.map(function(x){return JSON.stringify(x);}),p:rec.p.slice()};
  }
  /* ...and of a whole text, its pictures in it */
  function hfRaw(txt){
    var o=JSON.parse(txt);
    var sl=(o&&Array.isArray(o.slides))?o.slides:[];
    o.slides=0;
    return {d:JSON.stringify(o),
      s:sl.map(function(x){return JSON.stringify(x);}),raw:1};
  }
  /* a version this page has just written: its split form from the
     pieces it was written from */
  function hfNote(id,pk){
    try{
      var pt=pk.w!=null?hfRaw(pk.w):hfLean({t:pk.t,p:pk.p});
      if(pt) hfParts[id]=pt;
    }catch(e){}
  }
  /* the split form of every version of `ix`, read where it is not known */
  function hfSplits(K,ix){
    return vsSeq(ix,function(e){
      if(hfParts[e.id]) return null;
      return vsRec(K,e.id).then(function(rec){
        var pt=null;
        try{pt=hfLean(rec);}catch(err){pt=null;}
        if(pt){hfParts[e.id]=pt;return null;}
        return (rec&&typeof rec.w==='string'?Promise.resolve(rec.w)
          :vsText(K,e.id)).then(function(txt){
          if(typeof txt==='string') hfParts[e.id]=hfRaw(txt);
        });
      }).catch(function(){});
    });
  }
  /* The placeholder: a small picture that says, in words, that the
     picture was not kept with this version of the file. An SVG with no
     size of its own, so it fills the box the picture had and its words
     are never stretched. It carries the name of the picture it stands
     for (a parameter of the data: URI, which every browser reads past),
     and is shorter than the store's limit, so it stays in a version's
     text as the words it is. */
  var hfGoneB64='';
  function hfGoneBody(){
    if(!hfGoneB64) hfGoneB64=btoa('<svg xmlns="http://www.w3.org/2000/svg" '
      +'viewBox="0 0 320 180"><rect x="-4000" y="-4000" width="8320" '
      +'height="8180" fill="#e7ecf1"/><rect x="5" y="5" width="310" '
      +'height="170" rx="6" fill="none" stroke="#7d8fa1" stroke-width="2" '
      +'stroke-dasharray="9 7"/><g font-family="system-ui,Segoe UI,Arial,'
      +'sans-serif" font-size="17" fill="#2f4254" text-anchor="middle">'
      +'<text x="160" y="84">Picture not kept with</text>'
      +'<text x="160" y="108">this version of the file</text></g></svg>');
    return hfGoneB64;
  }
  function hfGone(name){
    return 'data:image/svg+xml;jvp='+name+';base64,'+hfGoneBody();
  }
  /* a placeholder in a text; [1] is the name of the picture it stands for */
  function hfGoneRe(){
    return new RegExp('data:image/svg\\+xml;jvp=([ix][0-9a-z]+-[0-9a-f]{64})'
      +';base64,'+hfGoneBody().replace(/\+/g,'\\+'),'g');
  }
  /* for File size, weighing a choice that is not the one in use: a
     picture that is not in memory, as a string that is written where the
     picture would be -- once over HF_BIG, as the picture is -- and whose
     true length the weighing adds (fszMeasure) */
  function hfStandIn(name){
    var len=vsNameLen(name),head='data:image/x;base64,JVM/'
      +name.replace('-','/')+'/';
    var n=Math.max(head.length,Math.min(len,HF_BIG+8));
    return head+new Array(n-head.length+1).join('A');
  }
  /* the pictures of a presentation as a file writes it, by name: the
     ones this page has named, and -- named here and now -- one that it
     has not but that is as long as a picture the versions name (`lens`).
     Not its kept notebook figures or clips (`emb`, `media`): a version
     holds neither. */
  function hfHas(deck,lens){
    var has={};
    if(!deck||typeof deck!=='object') return has;
    Object.keys(deck).forEach(function(k){
      if(k==='emb'||k==='media') return;
      vsPicsIn(deck[k],function(s){
        var n=vsKnownGet(s);
        if(!n&&lens[s.length]){
          try{n=vsNameNow(s);vsKnownSet(s,n,true);}catch(e){n='';}
        }
        if(n) has[n]=s;
      });
    });
    return has;
  }
  /* The `history` object of a file, from the split forms: `f` is {ix,
     ptr, parts}, `pic(name)` the string a picture is written as. Every
     distinct slide and deck-without-slides once in `pool`, every string
     over HF_BIG once in `big`. */
  function hfBuild(f,pic){
    var pool=[],atL=new Map(),atR=new Map(),bigL=new Map(),bigR=new Map(),
      vers=[],big={},nb=0,tok=HF_NUL+'jvp';
    var one=/^\x00jvp([ix][0-9a-z]+-[0-9a-f]{64});$/,
      any=/\x00jvp([ix][0-9a-z]+-[0-9a-f]{64});/g;
    function named(map,key,str){
      var id=map.get(key);
      if(!id){id='jvf'+(++nb);map.set(key,id);big[id]=str;}
      return HF_NUL+id;
    }
    function lean(k,v){
      if(typeof v!=='string') return v;
      var out=v,m;
      if(v.indexOf(tok)>=0){
        /* a picture's own src is the picture's string itself: no copy */
        m=one.exec(v);
        out=m?pic(m[1]):v.replace(any,function(x,n){return pic(n);});
      }
      return out.length>HF_BIG?named(bigL,v,out):out;
    }
    function raw(k,v){
      return (typeof v==='string'&&v.length>HF_BIG)?named(bigR,v,v):v;
    }
    function add(str,isRaw){
      var at=isRaw?atR:atL,i=at.get(str);
      if(i===undefined){
        var o=JSON.parse(str,isRaw?raw:lean);
        i=pool.length;pool.push(o);at.set(str,i);
      }
      return i;
    }
    f.ix.forEach(function(e){
      var pt=e&&f.parts[e.id];
      if(!pt) return;
      try{
        var d=add(pt.d,pt.raw);
        vers.push({e:e,d:d,
          s:pt.s.map(function(x){return add(x,pt.raw);})});
      }catch(err){}
    });
    if(!vers.length) return null;
    return {v:1,head:(f.ptr&&f.ptr.h)||'',br:(f.ptr&&f.ptr.br)||'',
      versions:vers,pool:pool,big:big};
  }
  /* What a file of `deck` carries of its versions, made now. `choice` is
     'all', 'lean' or 'none' (fszHist). `measure` (File size) is {used};
     a picture that is not in memory is a stand-in, noted there. */
  function hfFor(name,deck,choice,measure){
    var f=hfFiles[name];
    if(!f||choice==='none'||!f.ix.length) return null;
    var lens={},any=false;
    f.ix.forEach(function(e){
      var pt=f.parts[e.id];
      if(pt&&pt.p) pt.p.forEach(function(n){
        lens[vsNameLen(n)]=1;any=true;});
    });
    var has=any?hfHas(deck,lens):{};
    f.used=Date.now();
    return hfBuild(f,function(n){
      var s=has[n];
      if(s) return s;
      /* not in the presentation: every picture under 'all', and what is
         no picture (a font, a sound) always -- as the store holds it */
      if(choice==='all'||n.charAt(0)!=='i'){
        s=f.extra[n]||vsKnownStr(n);
        if(s) return s;
        if(measure){
          s=hfStandIn(n);measure.used[n]=s.length;
          return s;
        }
      }
      return hfGone(n);
    });
  }
  /* the `history` of a file holding these presentations, or null */
  function hfHistory(list,choice,measure){
    var hist={},any=false;
    list.forEach(function(p){
      var h=(p&&p.name)?hfFor(p.name,p,choice,measure):null;
      if(h){hist[p.name]=h;any=true;}
    });
    return any?hist:null;
  }
  /* the pictures a file needs that the presentation does not hold: read
     from the store, the ones read before kept */
  function hfExtras(K,ix,parts,inDeck,was){
    var choice=fszHist(),want=[],seen={},extra={};
    if(choice==='none') return Promise.resolve(extra);
    ix.forEach(function(e){
      var pt=parts[e.id];
      if(pt&&pt.p) pt.p.forEach(function(n){
        if(seen[n]) return;
        seen[n]=1;
        if(inDeck&&inDeck[n]) return;
        if(choice!=='all'&&n.charAt(0)==='i') return;
        if(was&&was[n]) extra[n]=was[n]; else want.push(n);
      });
    });
    return vsPics(K,want).then(function(got){
      Object.keys(got).forEach(function(n){extra[n]=got[n];});
      return extra;
    },function(){return extra;});
  }
  /* What a file of the deck is written from, into hfFiles: one load at a
     time per deck however many changes asked for one. `deck` is the
     presentation the file is written for, when it is not the one on
     screen (its pictures are named here, off the page's thread, so the
     write finds them). Reads the list, the split form of any version it
     does not know yet, and nothing else. */
  function hfLoad(name,deck){
    if(!name) return Promise.resolve(null);
    var w=hfWaiting[name];
    if(w){if(deck) w.deck=deck;return w.run;}
    w=hfWaiting[name]={deck:deck||null,run:null};
    w.run=histRun(function(){
      delete hfWaiting[name];
      var K=vsKey(name),own=!!(pres&&pres.name===name);
      var d=w.deck||(own?pres:null);
      return vsTake(K).then(function(){return vsIndex(K);})
        .then(function(rec){
          var ix=rec.ix,parts={};
          if(!ix.length){delete hfFiles[name];return null;}
          return hfSplits(K,ix).then(function(){
            ix.forEach(function(e){
              if(hfParts[e.id]) parts[e.id]=hfParts[e.id];});
            return d?vsLearn(d,d===pres):null;
          }).then(function(inDeck){
            var was=hfFiles[name]&&hfFiles[name].extra;
            return hfExtras(K,ix,parts,inDeck,was).then(function(extra){
              var f={ix:ix,ptr:rec.ptr,parts:parts,extra:extra,
                own:own,used:Date.now()};
              hfFiles[name]=f;
              /* the pictures kept for the presentation on screen are
                 the ones it has now -- let go here, with the new load
                 in place, never between the two */
              if(d&&d===pres&&inDeck) vsKnownDrop(function(row){
                return !!row.g||!!inDeck[row.n];});
              /* the split forms are a cache: a long session of many
                 decks starts it again rather than keep them all */
              if(Object.keys(hfParts).length>400) hfParts={};
              if(!own) vsKnownIdle();
              return f;
            });
          });
        });
    });
    return w.run;
  }
  /* what was readied for a file that is not on screen is let go once the
     page has been quiet (vsKnownIdle) */
  function hfForget(){
    Object.keys(hfFiles).forEach(function(nm){
      if(!(pres&&pres.name===nm)) delete hfFiles[nm];});
  }
  /* the history a file carries, back as stored entries and texts.
     `want(id)`: asked before a version is unpacked -- a version this
     browser has is not put together again to be thrown away */
  function hfUnpack(h,want){
    if(!h||typeof h!=='object'||!Array.isArray(h.versions)
       ||!Array.isArray(h.pool)) return [];
    var big=(h.big&&typeof h.big==='object')?h.big:{};
    var has=Object.prototype.hasOwnProperty;
    function back(x){
      return JSON.parse(JSON.stringify(x),function(k,v){
        return (typeof v==='string'&&v.charAt(0)===HF_NUL
          &&has.call(big,v.slice(1)))?String(big[v.slice(1)]):v;});
    }
    var out=[],seen={};
    h.versions.forEach(function(v){
      var e=v&&v.e;
      if(!e||typeof e!=='object'||typeof e.id!=='string'
         ||!/^v[0-9a-z]{1,24}$/.test(e.id)||seen[e.id]
         ||typeof e.at!=='number'||!isFinite(e.at)) return;
      if(want&&!want(e.id)) return;
      var d=h.pool[v.d];
      if(!d||typeof d!=='object'||Array.isArray(d)||!Array.isArray(v.s))
        return;
      try{
        var o=back(d);
        o.slides=v.s.map(function(i){
          var sl=h.pool[i];
          if(!sl||typeof sl!=='object') throw new Error('no slide');
          return back(sl);
        });
        var txt=JSON.stringify(o),ent={};
        /* only the plain fields an entry has: id, at, why, n, len, p,
           br, mk, nm */
        Object.keys(e).forEach(function(k){
          var x=e[k];
          if(/^(id|at|why|n|p|br|mk|nm)$/.test(k)
             &&(typeof x==='string'||typeof x==='number')) ent[k]=x;
        });
        /* the versions a merge took slides from */
        var mg=(Array.isArray(e.mg)?e.mg:[]).filter(function(m){
          return m&&/^v[0-9a-z]{1,24}$/.test(String(m.v||''))
            &&/^[A-Za-z0-9_-]{1,40}$/.test(String(m.s||''));
        }).slice(0,1000).map(function(m){
          return {v:String(m.v),s:String(m.s)};});
        if(mg.length) ent.mg=mg;
        ent.len=txt.length;ent.n=o.slides.length;
        seen[e.id]=1;
        out.push({e:ent,txt:txt});
      }catch(err){}
    });
    return out;
  }
  /* put what a file carries into this browser's history of `name`.
     `stay`: the presentation here is not the file's, so it stays where it
     is in its history */
  function hfAdopt(name,h,stay){
    if(!name||!h||typeof h!=='object'||!Array.isArray(h.versions))
      return Promise.resolve(0);
    return histRun(function(){
      var K=vsKey(name);
      return histIndexAt(name).then(function(ix){
        var have={},fresh={};
        ix.forEach(function(e){have[e.id]=e;});
        /* A version this browser has is its own, pictures and all: never
           the file's copy, and not even unpacked. Which of the file's
           versions are new here is found from their ids alone... */
        hfUnpack(h,function(id){
          if(!have[id]) fresh[id]=1;
          return false;
        });
        /* ...and which of those would stay, by their entries alone: the
           list as it would be, evicted as every history is (on copies:
           the store's own list is read again where it is written) */
        var next=ix.map(function(e){
          var c={id:e.id,at:e.at};
          if(e.p) c.p=e.p;
          if(e.mk) c.mk=e.mk;
          return c;
        });
        h.versions.forEach(function(v){
          var e=v&&v.e;
          if(!e||fresh[e.id]!==1) return;
          fresh[e.id]={id:e.id,at:e.at};
          if(typeof e.p==='string') fresh[e.id].p=e.p;
          if(e.mk) fresh[e.id].mk=e.mk;
          next.push(fresh[e.id]);
        });
        next.sort(function(a,b){return a.at-b.at;});
        var gone={};
        histEvict(next).forEach(function(d){gone[d.id]=1;});
        var come=hfUnpack(h,function(id){
          return !!fresh[id]&&!gone[id];});
        if(!come.length) return 0;
        /* a version whose parent went on the way in descends from the
           parent's own parent, as eviction joins them */
        come.forEach(function(x){
          var c=fresh[x.e.id];
          if(c&&c.p) x.e.p=c.p; else delete x.e.p;
        });
        var items=[];
        return vsSeq(come,function(x){
          /* cut and named; a placeholder becomes the picture it names
             where this presentation's store still holds that picture */
          return vsPack(x.txt,true).then(function(pk){
            items.push({e:x.e,pk:pk});});
        }).then(function(){
          return vsAdd(K,items,{sort:true,ptr:function(ptr,byId){
            /* where the deck is: the file's place when it is the newer
               (the deck that opens is the file's), else as it was */
            if(stay&&ptr) return ptr;
            var mine=ptr&&byId[ptr.h],theirs=byId[h.head];
            return (theirs&&(!mine||theirs.at>mine.at))
              ?{h:theirs.id,br:typeof h.br==='string'?h.br:(theirs.br||'')}
              :ptr;
          }});
        }).then(function(r){return r.added.length;});
      });
    }).then(function(n){
      if(n){
        hfLoad(name);
        if(pres&&pres.name===name) histSeed();
      }
      return n||0;
    });
  }
  /* Where the versions are, in words, for History's head, and what a file
     carries of the versions, as File size has it */
  function histWhere(){
    var keep='The last '+HIST_KEEP+' versions, every checkpoint and the '
      +'newest version of each branch ';
    var how=fszHist();
    if(saveTarget==='file'){
      if(how==='none')
        return keep+'are kept in this browser only (File › Make this file smaller writes no versions into the file).';
      return keep+'are kept in this browser, and each save writes the versions into the file'
        +(how==='all'?', with every picture'
          :', without removed pictures')
        +'. Anyone you send the file to can see the versions. File › Make this file smaller changes this.';
    }
    if(saveTarget==='project')
      return keep+'are kept in this browser only, not in the project’s file.';
    return keep+'are kept in this browser only. Saved to a file, the versions go inside the file.';
  }
  /* ...and in a line, which is what History's head shows; the longer
     wording is behind the head's "?" */
  function histWhereLine(){
    if(saveTarget==='file')
      return fszHist()==='none'
        ?'Versions are kept in this browser only, not in the file.'
        :'Versions are kept in this browser and in the file.';
    if(saveTarget==='project')
      return 'Versions are kept in this browser only, not in the '
        +'project’s file.';
    return 'Versions are kept in this browser only.';
  }
  /* run something with a DIFFERENT deck in place. buildSlideNode and
     miniDiagram both read the live `pres`, and giving either a "which
     deck" parameter would mean threading it through everything they
     call; swapping the one global for the length of a synchronous call
     is the same trick buildSlideNode already plays with `mode`. */
  function withDeck(obj,fn){
    var saved=pres;
    pres=obj;
    try{return fn();}finally{pres=saved;}
  }
  function slideSig(sl){
    if(!sl) return '';
    var c={};
    Object.keys(sl).forEach(function(k){
      if(k!=='sid') c[k]=sl[k];});
    /* without the oids renderAnnots mints on first showing: a slide not
       looked at since the snapshot would read as "changed", with a "Use
       the old one" button, while By slide listed nothing (the rule
       histSlideSig also follows). Nor where a mark was drawn (mgBare). */
    try{return JSON.stringify(c,function(k,v){
      return k==='oid'?undefined:mgBare(v);});}
    catch(e){return '';}
  }
  /* The longest run of these places that still rises, as {index: 1}: what
     kept its order while others were moved round it. -1 is no place. */
  function deckInOrder(at){
    var len=[],from=[],best=-1,keep={};
    at.forEach(function(v,i){
      if(v<0) return;
      len[i]=1;from[i]=-1;
      for(var j=0;j<i;j++)
        if(at[j]>=0&&at[j]<v&&len[j]+1>len[i]){len[i]=len[j]+1;from[i]=j;}
      if(best<0||len[i]>len[best]) best=i;
    });
    for(;best>=0;best=from[best]) keep[best]=1;
    return keep;
  }
  /* What changed, as rows in reading order: every slide that is in
     either version, paired by name where both versions have names. */
  function deckDiff(then,now){
    var A=(then&&then.slides)||[],B=(now&&now.slides)||[];
    if(!A.length&&!B.length) return {rows:[],byName:true};
    var byName=A.every(function(s2){return s2&&s2.sid;})
      &&B.every(function(s2){return s2&&s2.sid;})
      &&A.length&&B.length;
    var rows=[];
    if(!byName){
      /* Positional, and said out loud: a snapshot from before slides
         were named cannot be paired any other way */
      var n=Math.max(A.length,B.length);
      for(var i=0;i<n;i++)
        rows.push({a:A[i]||null,b:B[i]||null,ai:i,bi:i,
          st:!A[i]?'added':!B[i]?'removed'
            :(slideSig(A[i])===slideSig(B[i])?'same':'changed')});
      return {rows:rows,byName:false};
    }
    var posB={};
    B.forEach(function(s2,i){posB[s2.sid]=i;});
    var seen={};
    /* only a slide taken out of its order has moved; one that others were
       put before or taken from before has not */
    var stay=deckInOrder(B.map(function(b){
      for(var j=0;j<A.length;j++) if(A[j].sid===b.sid) return j;
      return -1;}));
    B.forEach(function(b,i){
      var ai=-1;
      A.forEach(function(a,j){if(a.sid===b.sid) ai=j;});
      var a=ai>=0?A[ai]:null;
      if(a) seen[a.sid]=1;
      rows.push({a:a,b:b,ai:ai,bi:i,
        st:!a?'added'
          :slideSig(a)!==slideSig(b)?'changed'
          :stay[i]?'same':'moved'});
    });
    /* the ones that are gone, put back where they used to be so the list
       still reads like the old deck at the point they vanished */
    A.forEach(function(a,j){
      if(seen[a.sid]) return;
      var at=rows.length;
      for(var k=0;k<rows.length;k++)
        if(rows[k].ai>j){at=k;break;}
      rows.splice(at,0,{a:a,b:null,ai:j,bi:-1,st:'removed'});
    });
    return {rows:rows,byName:true};
  }
  /* The panel is in 46-history.js. What is left here is the store: the
     index, the records, the head pointer and the eviction rule. deckDiff
     stays with the store because the panel is not its only caller, and
     "which slides differ" is a fact about two decks. */
