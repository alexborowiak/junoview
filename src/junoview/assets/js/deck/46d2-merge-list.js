/* 46d2-merge-list.js holds what is different, chosen one by one, and the
   merge itself.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. The screen it is in: 46d-merge-screen.js. */
  /* ---- the slide picked on the left -------------------------------------- */
  function mgSlide(){
    var st=mgNow;
    if(!st||!st.theirs) return;
    if(!st.sid){
      mgSayIn('Every '+mgWord()+' is the same on '+mgHere()+' and '
        +mgThere()+'.');
      st.c=null;
      mgFoot();
      return;
    }
    st.c=mgCtx(st.sid);
    st.cmp=mgCompare(st.c);
    mgFrames();
    mgTools();
    mgList();
    mgFoot();
  }
  function mgAllRows(){
    var st=mgNow;
    return [].concat.apply([],st.cmp.objs.map(function(o){return o.rows;}))
      .concat(st.cmp.slide);
  }
  /* everything the other branch did that this one did not undo: never a
     conflict, and never what only this branch changed */
  function mgEvery(){
    var st=mgNow;
    st.pick.whole=0;
    mgAllRows().forEach(function(w){
      if(w.st==='theirs'||w.st==='diff') st.pick[w.id]='take';});
  }
  function mgCount(){
    var st=mgNow,n={take:0,conflicts:0,open:0,settled:0,can:0};
    if(!st.c||!st.c.ms||!st.c.ts) return n;
    mgAllRows().forEach(function(w){
      var p=st.pick[w.id];
      if(p==='take'||p==='both') n.take++;
      if(w.st==='both'){
        n.conflicts++;
        if(!p) n.open++; else if(p==='keep') n.settled++;
      } else if(w.st!=='mine') n.can++;
    });
    return n;
  }
  function mgBtn(icon,label,title,fn){
    var b=document.createElement('button');
    b.type='button';b.className='dbtn';
    b.innerHTML=bic(icon)+' ';
    b.appendChild(document.createTextNode(label));
    b.title=title;
    b.addEventListener('click',fn);
    return b;
  }
  function mgTools(){
    var st=mgNow,host=$('#mg-tools'),c=st.c,n=mgCount(),w=mgWord();
    host.textContent='';
    function tog(b,on){b.setAttribute('aria-pressed',String(!!on));}
    if(!c.ms||!c.ts){
      var one=c.ms
        ?mgBtn('exit','Delete this '+w+' here too',
          mgThere()+' has deleted it. Ctrl+Z brings it back here',function(){
            st.pick.del=st.pick.del?0:1;mgChosen();})
        :mgBtn('plus','Put this '+w+' in',
          'It goes after the '+w+' it follows on '+mgThere(),function(){
            st.pick.whole=st.pick.whole?0:1;mgChosen();});
      tog(one,c.ms?st.pick.del:st.pick.whole);
      host.appendChild(one);
      return;
    }
    if(!n.can&&!n.conflicts&&!mgAllRows().length) return;
    if(n.can) host.appendChild(mgBtn('download',
      'Take every change from '+mgThere(),
      n.can+' change'+(n.can===1?'':'s')+' that only '+mgThere()+' made',
      function(){mgEvery();mgChosen(true);}));
    var wh=mgBtn('copy','Take the whole '+w,
      'This '+w+' becomes the one on '+mgThere()+', with its notes, builds, '
      +'comments and links. What only this branch changed goes with it',
      function(){st.pick.whole=st.pick.whole?0:1;mgChosen(true);});
    wh.id='mg-whole';
    tog(wh,st.pick.whole);
    host.appendChild(wh);
    var kp=mgBtn('undo','Keep this '+w+' as it is','Nothing is taken',
      function(){st.pick={};mgChosen(true);});
    host.appendChild(kp);
    if(n.conflicts){
      var lab=document.createElement('label');
      lab.className='dh-every';
      var cb=document.createElement('input');
      cb.type='checkbox';cb.checked=st.only;cb.id='mg-only';
      cb.addEventListener('change',function(){st.only=cb.checked;mgList();});
      lab.appendChild(cb);
      lab.appendChild(document.createTextNode(' Only what both branches changed ('
        +n.conflicts+')'));
      host.appendChild(lab);
    }
  }
  /* a choice was made: the last frame, the counts, and, when several were
     made at once, the list */
  function mgChosen(all){
    var st=mgNow;
    st.said='';
    mgTools();
    if(all) mgList(); else mgListSync();
    mgFoot();
    clearTimeout(st.t);
    st.t=setTimeout(function(){
      if(mgNow===st&&st.c) mgAfterNow();},60);
  }
  function mgAfterNow(){
    var st=mgNow,y=$('#mg-list')?$('#mg-list').parentNode.scrollTop:0;
    mgAfter();
    if($('#mg-list')) $('#mg-list').parentNode.scrollTop=y;
  }

  /* ---- the list ------------------------------------------------------------ */
  var MG_KIND_IC={text:'text',image:'image',video:'film',cell:'frame',
    table:'table',chart:'plots',flip:'flipbook',rect:'shapes',arrow:'arrow',
    draw:'pen',code:'code',html:'html',web:'zoomlink'};
  function mgObjName(o){
    var a=o.r.m||o.r.t,c=mgNow.c;
    return withDeck(o.r.m?c.mine:c.theirs,function(){
      var n=chRole(a),w=mgWordsOf(a).replace(/\s+/g,' ').trim();
      n=n.charAt(0).toUpperCase()+n.slice(1);
      if(a.name) return n+' “'+a.name+'”';
      if(w&&a.k!=='chart'&&a.k!=='table') return n+' “'
        +(w.length>44?w.slice(0,43)+'…':w)+'”';
      if(a.k==='cell'&&a.ref){
        var it=resolveRef(a.ref);
        if(it&&it.title) return n+' “'+it.title+'”';
      }
      return n;
    });
  }
  function mgStSay(w,o){
    var T=mgThere();
    if(w.whole==='add') return 'Only on '+T;
    if(w.whole==='back') return o.clash?'Deleted here, changed on '+T
      :'Deleted here';
    if(w.whole==='del') return !mgNow.c.bs?'Only here'
      :o.clash?'Deleted on '+T+', changed here':'Deleted on '+T;
    return w.st==='both'?'Changed on both branches'
      :w.st==='theirs'?'Changed on '+T
      :w.st==='mine'?'Changed here only':'Not the same';
  }
  function mgList(){
    var st=mgNow,host=$('#mg-list'),c=st.c;
    host.textContent='';
    function say(t){
      var p=document.createElement('div');
      p.className='selpane-empty';p.textContent=t;host.appendChild(p);}
    if(!c.ms){
      say(c.bs?'This '+mgWord()+' was deleted here and is still on '+mgThere()
        +'.':'This '+mgWord()+' is only on '+mgThere()+'.');
      return;
    }
    if(!c.ts){
      say(c.bs?'This '+mgWord()+' was deleted on '+mgThere()+' and is still here.'
        :'This '+mgWord()+' is only on this branch.');
      return;
    }
    if(!mgAllRows().length){
      say('This '+mgWord()+' is the same on both.');return;}
    if(st.pick.whole){
      say('The whole '+mgWord()+' is taken from '+mgThere()+'. Press Take the '
        +'whole '+mgWord()+' again to choose one by one.');
      return;
    }
    var blocks=st.cmp.objs.map(function(o){return {o:o,rows:o.rows};});
    if(st.cmp.slide.length) blocks.push({o:null,rows:st.cmp.slide});
    /* what both changed first: it is what has to be decided */
    blocks.forEach(function(b,i){
      b.n=b.rows.some(function(w){return w.st==='both';})?0
        :b.rows.every(function(w){return w.st==='mine';})?2:1;
      b.i=i;
    });
    blocks.sort(function(x,y){return (x.n-y.n)||(x.i-y.i);});
    var any=false;
    blocks.forEach(function(b){
      var rows=st.only?b.rows.filter(function(w){return w.st==='both';}):b.rows;
      if(!rows.length) return;
      any=true;
      host.appendChild(mgBlock(b.o,rows));
    });
    if(!any) say('Nothing both branches changed.');
    mgListSync();
  }
  function mgBlock(o,rows){
    var st=mgNow,el=document.createElement('div');
    el.className='mg-obj';
    el.dataset.key=o?o.key:'slide';
    var h=document.createElement('div');
    h.className='mg-objh';
    var t=document.createElement('span');
    t.className='mg-objt';
    t.innerHTML=bic(o?(MG_KIND_IC[(o.r.m||o.r.t).k]||'objects'):'film')+' ';
    t.appendChild(document.createTextNode(o?mgObjName(o)
      :'The '+mgWord()+' itself'));
    h.appendChild(t);
    /* a whole object at once, when it is more than one thing */
    if(o&&!o.st&&rows.length>1){
      var b=mgBtn('download','Take all of this object',
        'Every change to it on '+mgThere(),function(){
          rows.forEach(function(w){st.pick[w.id]='take';});mgChosen();});
      h.appendChild(b);
    }
    el.appendChild(h);
    rows.forEach(function(w){el.appendChild(mgRowEl(o,w));});
    if(o){
      el.addEventListener('mouseenter',function(){mgShow(o,true);});
      el.addEventListener('mouseleave',function(){mgShow(o,false);});
      el.addEventListener('focusin',function(){mgShow(o,true);});
    }
    return el;
  }
  function mgRowEl(o,w){
    var st=mgNow,el=document.createElement('div'),T=mgThere();
    el.className='mg-row st-'+w.st;
    el.dataset.id=w.id;
    var l=document.createElement('div');
    l.className='mg-rowh';
    var what=document.createElement('span');
    what.className='mg-what';
    var b=document.createElement('b');
    b.textContent=w.whole?{add:'The whole object',back:'The whole object',
      del:'The whole object'}[w.whole]
      :w.name||(w.g==='all'?'The whole object'
        :mgGroupName(w.g,(o.r.m||o.r.t).k));
    what.appendChild(b);
    if(w.say) what.appendChild(document.createTextNode(' '+w.say));
    l.appendChild(what);
    var s=document.createElement('span');
    s.className='mg-st';s.textContent=mgStSay(w,o||{});
    l.appendChild(s);
    if(w.st!=='both'||w.whole) l.appendChild(mgSeg(w));
    el.appendChild(l);
    if(w.st==='both'&&!w.whole) el.appendChild(mgCards(o,w));
    else if(w.a!=null||w.t!=null){
      if(w.a||w.t){
        var d=document.createElement('div');
        d.className='mg-words';
        d.innerHTML=mgDiffHtml(w.a,w.t);
        d.title='As '+mgHere()+' has it, with what '+T+' has in its place';
        el.appendChild(d);
      }
    }
    return el;
  }
  function mgSeg(w){
    var st=mgNow,seg=document.createElement('span');
    seg.className='mg-seg';seg.setAttribute('role','group');
    var T=mgThere();
    var words=w.whole==='add'?['Leave out','Add']
      :w.whole==='back'?['Leave out','Put back']
      :w.whole==='del'?['Keep','Delete here']:['Keep','Take'];
    [['keep',words[0],'As this branch has it'],
     ['take',words[1],'As '+T+' has it']].forEach(function(p){
      var b=document.createElement('button');
      b.type='button';b.className='dbtn';b.dataset.v=p[0];
      b.innerHTML=bic(p[0]==='keep'?'tick':p[1]==='Delete here'?'exit'
        :'download')+' ';
      b.appendChild(document.createTextNode(p[1]));
      b.title=p[2];
      b.addEventListener('click',function(){
        if(p[0]==='keep'&&w.st!=='both') delete st.pick[w.id];
        else st.pick[w.id]=p[0];
        mgChosen();});
      seg.appendChild(b);
    });
    return seg;
  }
  /* the two, side by side: one is pressed */
  function mgCards(o,w){
    var st=mgNow,host=document.createElement('div');
    host.className='mg-cards';
    host.setAttribute('role','group');
    var words=(w.g==='words'||w.g==='notes')&&(w.a||w.t);
    [['keep',mgHere(),'a'],['take',mgThere(),'t']].forEach(function(p){
      var b=document.createElement('button');
      b.type='button';b.className='mg-card';b.dataset.v=p[0];
      var t=document.createElement('span');
      t.className='mg-cap';
      t.textContent=(p[0]==='keep'?'Keep what '+p[1]+' has'
        :'Take what '+p[1]+' has');
      b.appendChild(t);
      if(words){
        var d=document.createElement('span');
        d.className='mg-words';
        d.innerHTML=mgDiffHtml(w.o||'',w[p[2]]||'')||'(no words)';
        b.appendChild(d);
      } else {
        if(o&&w.units){
          var r=o.r,to=p[2]==='a'?r.m:r.t,ts=document.createElement('span');
          ts.className='mg-cardsay';
          ts.textContent=w.units.map(function(u){
            return mgUnitIs(u,r.b||{},to,st.c.ms);}).join(', ');
          b.appendChild(ts);
        } else if(w.keys){
          var kv=document.createElement('span');
          kv.className='mg-cardsay';
          kv.textContent=mgSlideVal(w,p[2]==='a'?st.c.ms:st.c.ts);
          b.appendChild(kv);
        }
        var f=p[2]==='a'?st.fr.m:st.fr.t;
        if(f&&(o||w.g==='look'||w.g==='title')){
          var pg=document.createElement('span');
          pg.className='mg-page mg-zoom';
          b.appendChild(pg);
          b._zoom={f:f,o:o,g:w.g,i:o?(p[2]==='a'?o.r.mi:o.r.ti):-1,box:pg};
        }
      }
      b.addEventListener('click',function(){
        st.pick[w.id]=p[0];mgChosen();});
      host.appendChild(b);
    });
    if(words&&w.chunk!=null){
      var both=mgBtn('objects','Keep both, one under the other',
        'The passage as '+mgHere()+' has it, and then as '+mgThere()+' has it',
        function(){st.pick[w.id]='both';mgChosen();});
      both.classList.add('mg-both');both.dataset.v='both';
      host.appendChild(both);
    }
    /* drawn once the card has a width */
    setTimeout(function(){
      [].slice.call(host.querySelectorAll('.mg-card')).forEach(function(b){
        var z=b._zoom;
        if(!z||!z.box.isConnected) return;
        var n=z.f.node.cloneNode(true),at={x:0,y:0,w:z.f.pg.w,h:z.f.pg.h};
        [].slice.call(n.querySelectorAll('.mg-hi')).forEach(function(x){
          x.classList.remove('mg-hi');});
        var e=z.i>=0?z.f.node.querySelector('.an-item[data-idx="'+z.i+'"]')
          :null;
        /* the object, with a little of the slide round it */
        if(e&&e.offsetWidth&&z.g!=='place'){
          var p=Math.max(14,0.12*Math.max(e.offsetWidth,e.offsetHeight));
          at={x:e.offsetLeft-p,y:e.offsetTop-p,w:e.offsetWidth+2*p,
            h:e.offsetHeight+2*p};
          /* as much of the page as the card is wide, and none of what is
             beside the page where there is page to show */
          var bw=z.box.clientWidth||300,
            wide=Math.max(at.w,bw*Math.max(at.w/bw,at.h/110));
          at.x=at.x-(wide-at.w)/2;at.w=wide;
          if(at.w<=z.f.pg.w) at.x=Math.max(0,Math.min(z.f.pg.w-at.w,at.x));
          if(at.h<=z.f.pg.h) at.y=Math.max(0,Math.min(z.f.pg.h-at.h,at.y));
        } else if(z.i>=0){
          var q=n.querySelector('.an-item[data-idx="'+z.i+'"]');
          if(q){q.classList.add('mg-hi');q.style.setProperty('--mg-w','5px');}
        }
        n.removeAttribute('style');
        n.style.width=z.f.pg.w+'px';n.style.height=z.f.pg.h+'px';
        n.style.background=z.f.node.style.background;
        mgFit(z.box,n,z.f.pg,at,110);
      });
    },0);
    return host;
  }
  function mgSlideVal(w,s){
    return w.keys.map(function(k){
      var v=s[k];
      if(k==='bg') return 'background '+(v?chVal('color',v):'automatic');
      if(k==='trans') return 'transition '+(v?transLabel(v).toLowerCase():'none');
      if(k==='title'||k==='sub') return '“'+(v||'')+'”';
      if(v==null||v===''||v===0) return mgSlideSay([k])+': none';
      if(typeof v==='number') return mgSlideSay([k])+' '+(Math.round(v*10)/10);
      if(typeof v==='string'&&k!=='lay'&&k!=='mast'&&k!=='page')
        return mgSlideSay([k])+' '+v;
      return mgSlideSay([k]);
    }).join(', ');
  }
  /* what is taken out struck through, what is put in underlined */
  function mgDiffHtml(from,to){
    from=String(from||'');to=String(to||'');
    if(!from) return '<ins>'+esc(to)+'</ins>';
    if(!to) return '<del>'+esc(from)+'</del>';
    var cut=/(\s+|[.,;:!?()[\]“”"])/,out='',i=0,j=0;
    var A=from.split(cut).filter(Boolean),B=to.split(cut).filter(Boolean);
    function run(tag,x,y,L){
      var t=L.slice(x,y).join('');
      return t?'<'+tag+'>'+esc(t)+'</'+tag+'>':'';
    }
    mgLcs(A,B).concat([[A.length,B.length]]).forEach(function(p){
      out+=run('del',i,p[0],A)+run('ins',j,p[1],B);
      if(p[0]<A.length) out+=esc(A[p[0]]);
      i=p[0]+1;j=p[1]+1;
    });
    return out.replace(/<\/del><del>|<\/ins><ins>/g,'');
  }
  /* which of each row's buttons is pressed */
  function mgListSync(){
    var st=mgNow;
    [].slice.call(st.ov.querySelectorAll('.mg-row')).forEach(function(el){
      var p=st.pick[el.dataset.id]
        ||(el.classList.contains('st-both')?'':'keep');
      [].slice.call(el.querySelectorAll('[data-v]')).forEach(function(b){
        b.setAttribute('aria-pressed',String(b.dataset.v===p));});
      el.classList.toggle('taken',p==='take'||p==='both');
    });
  }

  /* ---- Merge ---------------------------------------------------------------- */
  function mgFoot(){
    var st=mgNow,go=$('#mg-go'),say=$('#mg-say'),un=$('#mg-undo');
    if(!st||!go) return;
    var c=st.c,n=c?mgCount():null,w=mgWord(),ok=false,t='';
    go.innerHTML=bic('merge')+' ';
    go.appendChild(document.createTextNode(
      c&&!c.ms?'Put this '+w+' in':c&&!c.ts?'Delete this '+w
        :'Merge into this '+w));
    if(c&&(!c.ms||!c.ts)) ok=!!(st.pick.whole||st.pick.del);
    else if(c){
      ok=!!(st.pick.whole||n.take||n.settled);
      if(st.pick.whole) t='The whole '+w+' from '+mgThere();
      else {
        t=n.take?n.take+' change'+(n.take===1?'':'s')+' taken':'';
        if(n.open) t+=(t?'. ':'')+n.open+' conflict'+(n.open===1?'':'s')
          +' not chosen: '+(n.open===1?'it stays':'they stay')+' as '
          +mgHere()+' has '+(n.open===1?'it':'them');
      }
    }
    go.disabled=!ok||!!st.busy;
    say.textContent=st.busy?'Merging…':(st.said||t);
    un.hidden=!(undoStack.length>st.depth);
  }
  function mgGo(){
    var st=mgNow;
    if(!st||st.busy||!st.c||!st.theirs) return;
    if(typeof winRefuse==='function'&&winRefuse()) return;
    if(st.c.mi>=0&&typeof partGuardMove==='function'&&partGuardMove(st.c.mi))
      return;
    var e=mgEnt(st.vid),there=mgThere(),sid=st.sid,w=mgWord(),
      no=w==='board'?w:w+' '+mgNo({c:st.c}),n=mgCount();
    st.busy=1;st.said='';
    mgFoot();
    snapTake('before merging '+no).then(function(){
      if(mgNow!==st) return false;
      /* read again: the slide is written from the deck as it is now */
      var ends=st.c.ends;
      st.c=mgCtx(sid);st.c.ends=ends;
      st.cmp=mgCompare(st.c);
      var c=st.c,made=mgMadeNow(),del=!!(c.ms&&!c.ts&&st.pick.del);
      if(!made&&!del) return false;
      var from={h:histHead,br:histBranch},step=histSnap,
        at=mgAt(pres,sid),s=made&&made.slide;
      if(del){
        if(pres.slides.length<2){
          toast('A presentation keeps one '+w,5000);return false;}
        pres.slides.splice(at,1);
        at=Math.max(0,at-1);
      } else if(at<0){
        at=mgPlaceOf(c,pres,sid);
        if(typeof partSafeAt==='function') at=partSafeAt(at);
        var by=pres.slides[at-1]||pres.slides[at];
        if(by&&by.sec&&!(typeof partLink==='function'&&partLink(by.sec)))
          s.sec=by.sec;
        pres.slides.splice(at,0,s);
      } else pres.slides[at]=s;
      if(s){
        mgCarry(c,pres,s);
        syncCustomTypes();
        mgLinks(c,pres,at,made.list);
      }
      cur=at;activePane=-1;selAnnot=null;selSet=[];
      normSections();
      markDirty();
      if(typeof projHydrateHere==='function') projHydrateHere();
      if(histSnap!==step)
        histMarkHead(from,{h:histHead,br:histBranch});
      refresh();
      st.said=del?'Deleted '+no
        :!c.ms?'Put '+w+' '+(slideNo(at))+' in from '+there
        :made.whole?'Took the whole of '+no+' from '+there
        :n.take?'Took '+n.take+' change'+(n.take===1?'':'s')+' into '+no+' from '
          +there:'Kept '+no+' as '+mgHere()+' has it';
      /* the version this makes says which version it took from */
      var cap=histCapture();
      if(cap&&e) cap.mg=[{v:e.id,s:sid}];
      return snapTake((del?'deleted ':made.took?'merged ':'settled ')+no+' from '
        +there,cap).then(function(){histMarkHeadNow();return true;});
    }).then(function(did){
      if(mgNow!==st) return;
      st.busy=0;
      mgAgain(did);
    });
  }
  /* the history, the versions in common and the screen, read again */
  function mgAgain(fresh){
    var st=mgNow;
    if(!st) return;
    var said=st.said;
    histIndex().then(function(ix){
      if(mgNow!==st) return null;
      st.ix=ix;
      return mgBasesRead();
    }).then(function(ok){
      if(mgNow!==st||!ok) return;
      if(fresh){st.pick={};st.only=false;}
      mgFromFill();
      mgDraw();
      st.said=said;
      mgFoot();
    });
  }
  /* test hook: the sheet, and a merge of three decks with no screen */
  window.SemDeckMerge={open:mgOpen,diff3:mgDiff3,base:mgBaseId,
    merge:function(v,sid,pick){
      var base=v.base?normPres(v.base):null,c={base:base,mine:normPres(v.mine),
        theirs:normPres(v.theirs)};
      c.mi=mgAt(c.mine,sid);c.ti=mgAt(c.theirs,sid);c.bi=mgAt(base,sid);
      c.ms=c.mine.slides[c.mi];c.ts=c.theirs.slides[c.ti];
      c.bs=c.bi<0?null:base.slides[c.bi];
      c.ends=v.ends||null;
      var cmp=mgCompare(c),rows=[];
      cmp.objs.forEach(function(o){o.rows.forEach(function(w){
        rows.push({id:w.id,st:w.st,g:w.g,say:w.say,whole:w.whole||'',
          a:w.a,t:w.t,o:w.o});});});
      cmp.slide.forEach(function(w){
        rows.push({id:w.id,st:w.st,g:w.g,say:w.say,a:w.a,t:w.t,o:w.o});});
      var p=typeof pick==='string'?{}:pick||{};
      if(typeof pick==='string') rows.forEach(function(w){
        if(pick==='all'||w.st===pick) p[w.id]='take';});
      var made=mgMake(c,cmp,p),d=deep(c.mine);
      d.slides[c.mi]=made.slide;
      mgCarry(c,d,made.slide);
      mgLinks(c,d,c.mi,made.list);
      return {rows:rows,took:made.took,deck:deep(d),slide:deep(made.slide)};
    }};
  function mgUndo(again){
    var st=mgNow;
    if(!st||st.busy) return;
    if(again){if(!redoStack.length) return;redo();}
    else {
      if(undoStack.length<=st.depth) return;
      undo();
    }
    st.said=again?'Done again':'Taken back';
    mgAgain(true);
  }
