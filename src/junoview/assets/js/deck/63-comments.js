/* 63-comments.js: comments pinned to a slide or an object.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Comments ----
     Notes left on a slide, like PowerPoint's Comments, that are part of
     the working document and never part of the talk. A comment is pinned
     to an object (by its durable oid, so it follows the object through
     every move, restyle and reorder) or to a spot on the slide, lives in
     `s.comments`, can be answered and resolved, and is listed in a
     Comments pane beside the page. It is never presented, printed or
     exported: the markers are drawn only while editing, a .pptx and the
     review markdown never read them, and the standalone page leaves them
     out of the deck it carries. A project save and a .junoview file keep
     them, as they keep speaker notes.
     Model: s.comments = [{id, text, t, oid?, x?, y?, done?, re?}], where
     `t` is when (ms since 1970), `oid` the object it is on, `x`/`y` the
     spot (page percent) when it is on the slide, `done` 1 once resolved
     and `re` the replies, [{text, t}]. */
  var cmtScope='slide';       /* the pane lists this slide, or every slide */
  var cmtPending=null;        /* where the next comment goes, when a door
                                (the right-click, Ctrl+Alt+M) said so */
  var cmtFlash=null;          /* the comment a marker click asked to see */
  var cmtReplyTo=null;        /* the comment whose reply box is open */
  var cmtDoneOpen=false;      /* the list of resolved ones is unfolded */
  var cmtReplyFocus=false;    /* focus that box once, when Reply opens it:
                                 every later redraw of the pane rebuilt it
                                 and pulled the keys off the slide */
  /* what is half written in the new-comment box and the reply box: the
     pane is redrawn whenever the selection or the slide changes, and a
     redraw is a fresh box */
  var cmtDraft='',cmtReplyDraft='';
  var cmtSeq=0;
  function cmtId(){
    cmtSeq++;
    return 'c'+Date.now().toString(36)+cmtSeq.toString(36);
  }
  function cmtList(s){
    return (s&&Array.isArray(s.comments))?s.comments:[];
  }
  function cmtOpen(s){
    return cmtList(s).filter(function(c){return c&&!c.done;}).length;
  }
  /* the object a comment is on, as an index on its slide, or -1 (a
     comment on the slide, or on an object since deleted -- which then
     reads as a comment on the slide, rather than vanishing) */
  function cmtIdx(s,c){
    if(!c||!c.oid) return -1;
    var an=(s&&s.annots)||[];
    for(var i=0;i<an.length;i++) if(an[i]&&an[i].oid===c.oid) return i;
    return -1;
  }
  function cmtWhere(s,c){
    /* on words of a logbook */
    if(c&&c.cm) return 'on “'+(c.q||'words')+'”'
      +(lbCmtSec(c.cm)==null?', since removed':'');
    var i=cmtIdx(s,c);
    if(i>=0) return 'on '+itemLabel(s,i);
    return c&&c.oid?'on an object since removed':'on the '+cmtUnit();
  }
  function cmtWhen(t){
    var d=Date.now()-(+t||0);
    if(!(d>=0)) return '';
    if(d<60000) return 'just now';
    if(d<3600000) return Math.round(d/60000)+' min ago';
    if(d<86400000) return Math.round(d/3600000)+' h ago';
    try{
      return new Date(+t).toLocaleDateString(undefined,
        {day:'numeric',month:'short',year:'numeric'});
    }catch(e){return '';}
  }
  /* where a new comment will go: what a door named, else the one object
     selected, else the slide */
  function cmtTarget(){
    var s=pres.slides[cur]; if(!s) return null;
    if(cmtPending&&cmtPending.s===s) return cmtPending;
    var ix=selIdxs().filter(function(i){return typeof i==='number';});
    if(ix.length===1){
      ensureOids(s);
      var a=(s.annots||[])[ix[0]];
      /* (a logbook's running text is the page itself, not an object on it) */
      if(a&&a.oid&&!a.flow) return {s:s,oid:a.oid,i:ix[0]};
    }
    return {s:s};
  }
  function cmtTargetWords(tg){
    if(!tg) return '';
    if(tg.oid){
      var i=cmtIdx(tg.s,{oid:tg.oid});
      return i>=0?('on '+itemLabel(tg.s,i)):'on the '+cmtUnit();
    }
    if(tg.sel) return 'on “'+tg.sel.q+'”';
    return tg.x!=null?'on the spot you chose':'on this '+cmtUnit();
  }
  /* a logbook has pages, so its Comments pane says page, not slide */
  function cmtUnit(){
    if(typeof isStarboard==='function'&&isStarboard()) return 'board';
    return (typeof isLogbook==='function'&&isLogbook())?'page':'slide';
  }
  /* Who wrote it. A deck shared live is many people's, and a comment and
     a reply carry the name its writer gave live share (66-live.js), which
     the card shows. Alone, with no name given, there is none to show. */
  /* Outside live share, the name given here, kept in this browser. */
  var CMT_NAME_KEY='jv-cmt-name';
  function cmtOwnName(){return String(lsGet(CMT_NAME_KEY)||'').slice(0,60);}
  function cmtBy(){
    var n=typeof liveNick==='function'?String(liveNick()||'').slice(0,60):'';
    return n||cmtOwnName();
  }
  function cmtWho(c,when){
    return (c&&c.by?c.by+', ':'')+when+(c&&c.ed?', edited':'');
  }
  /* the words of a posted comment or reply, changed in place */
  var cmtEditing=null;   /* {id, re: index of a reply or -1} */
  function cmtAdd(text){
    text=String(text||'').trim();
    var tg=cmtTarget(); if(!text||!tg) return null;
    var c={id:cmtId(),text:text,t:Date.now()};
    if(cmtBy()) c.by=cmtBy();
    if(tg.oid) c.oid=tg.oid;
    else if(tg.x!=null){c.x=+tg.x.toFixed(2);c.y=+tg.y.toFixed(2);}
    /* on words of a logbook: they are lit once the comment is in the
       file, which makes the two one step of undo */
    if(tg.sel&&typeof lbCmtMark==='function'){
      c.cm=lbCmtId();c.q=tg.sel.q;
      tg.s.comments=cmtList(tg.s).concat([c]);
      if(lbCmtMark(tg.sel,c.cm)) cmtStep(tg.s,c,true);
      else {delete c.cm;delete c.q;}
    } else tg.s.comments=cmtList(tg.s).concat([c]);
    cmtPending=null;
    if(c.cm&&typeof lbCmtDecorate==='function'&&lbTx()) lbCmtDecorate(lbTx());
    markDirty();
    cmtRefresh();
    return c;
  }
  /* the comment goes and comes with the light on its words, in the undo of
     the logbook's column (edAlso). `added`: the step put it in. The slide
     is found again by its id: an undo of the file's puts new ones there. */
  function cmtStep(s,c,added){
    var of=pres,at=Math.max(0,pres.slides.indexOf(s)),sid=s.sid;
    edAlso(lbTx(),function(back){
      if(pres!==of) return;
      var h=cmtFind(c.id);
      if(added===!!back){
        if(!h) return;
        h.s.comments=cmtList(h.s).filter(function(x){return x!==h.c;});
        if(!h.s.comments.length) delete h.s.comments;
      } else if(!h){
        var to=pres.slides.filter(function(x){return sid&&x.sid===sid;})[0]
          ||pres.slides[Math.min(at,pres.slides.length-1)];
        to.comments=cmtList(to).concat([c]);
      }
      if(lbTx()) lbCmtDecorate(lbTx());
      cmtRefresh();
    });
  }
  /* a comment by its id -- on slide `on` first, when the caller knows
     it: a duplicated slide carries copies of its comments, ids and all,
     and Resolve on one must not resolve its twin */
  function cmtFind(id,on){
    var hit=null;
    (pres.slides||[]).forEach(function(s,si){
      cmtList(s).forEach(function(c){
        if(c.id===id&&(!hit||(s===on&&hit.s!==on))) hit={s:s,si:si,c:c};
      });
    });
    return hit;
  }
  function cmtEdit(id,fn,on){
    var h=cmtFind(id,on); if(!h) return;
    fn(h.c,h.s);
    if(!h.s.comments.length) delete h.s.comments;
    markDirty();
    cmtRefresh();
  }
  /* the toast's Undo puts back this comment, where it was, not the deck's
     last edit, which by the time it is pressed may be something else */
  function cmtDelete(id,on){
    var h=cmtFind(id,on); if(!h) return;
    var at=cmtList(h.s).indexOf(h.c);
    h.s.comments=cmtList(h.s).filter(function(c){return c!==h.c;});
    if(!h.s.comments.length) delete h.s.comments;
    /* (after it has left the file: the two are one step of undo) */
    var lit=h.c.cm&&typeof lbCmtUnmark==='function'?lbCmtUnmark(h.c.cm):null;
    if(lit) cmtStep(h.s,h.c,false);
    markDirty();
    cmtRefresh();
    toastUndo('Comment deleted','Undo',function(){cmtRestore(h.s,h.c,at,lit);});
  }
  function cmtRestore(s,c,at,lit){
    /* the slide went, or an undo or another deck replaced it */
    if((pres.slides||[]).indexOf(s)<0){
      toast('The comment could not be put back. Use Ctrl+Z instead');
      return;
    }
    var l=cmtList(s).slice();
    if(l.indexOf(c)>=0) return;
    l.splice(Math.max(0,Math.min(at,l.length)),0,c);
    s.comments=l;
    /* its words lit again */
    if(lit&&lbCmtMark(lit,c.cm)) cmtStep(s,c,true);
    markDirty();
    cmtRefresh();
  }
  /* ---- The markers -------------------------------------------------------
     While editing only. One marker per thing commented on -- an object's
     top-right corner, or the spot -- carrying how many open comments are
     there; resolved ones leave no marker. A press on one opens the pane
     at its comments and goes no further (it is not the object). */
  function cmtMount(layer,s){
    if(!layer) return;
    $$('.cmt-pins',layer).forEach(function(n){n.remove();});
    /* the live page only: never a thumbnail, a ghost page, a print
       page or a History render, which draw slides through here too */
    if(mode!=='edit'||!s||!stage||!stage.contains(layer)) return;
    var open=cmtList(s).filter(function(c){return c&&!c.done;});
    if(!open.length) return;
    var host=document.createElement('div');host.className='cmt-pins';
    var groups={};
    open.forEach(function(c){
      var i=cmtIdx(s,c),key,x,y;
      if(i>=0){
        var r=annotTurnedPct(layer,s,i);
        if(!r) return;
        key='o'+i;x=r.r;y=r.t;
      } else if(c.x!=null&&c.y!=null){
        key='p'+c.x+','+c.y;x=c.x;y=c.y;
      } else {key='slide';x=98.5;y=1.5;}
      (groups[key]=groups[key]||{x:x,y:y,ids:[]}).ids.push(c.id);
    });
    Object.keys(groups).forEach(function(k){
      var g=groups[k];
      var b=document.createElement('button');
      b.type='button';b.className='cmt-pin';
      b.style.left=Math.max(0,Math.min(100,g.x))+'%';
      b.style.top=Math.max(0,Math.min(100,g.y))+'%';
      b.innerHTML=bic('comment')+(g.ids.length>1
        ?'<span class="cmt-n">'+g.ids.length+'</span>':'');
      var first=(cmtFind(g.ids[0],s)||{}).c;
      b.title=(g.ids.length>1?g.ids.length+' comments: ':'')
        +(first?first.text.slice(0,120):'');
      b.setAttribute('aria-label',g.ids.length+' comment'
        +(g.ids.length===1?'':'s'));
      b.addEventListener('mousedown',function(e){
        e.preventDefault();e.stopPropagation();});
      b.addEventListener('click',function(e){
        e.preventDefault();e.stopPropagation();
        cmtFlash=g.ids[0];cmtScope='slide';cmtShow(true);
      });
      host.appendChild(b);
    });
    layer.appendChild(host);
  }
  /* ---- The pane ------------------------------------------------------- */
  function cmtShow(on){
    var p=$('#compane'); if(!p) return;
    if(on){paneShow('compane');cmtRender();}
    else paneHide('compane');
  }
  function cmtRefresh(){
    var layer=stage&&stage.querySelector('.annot-layer');
    if(layer) cmtMount(layer,pres.slides[cur]);
    cmtRender();
    if(typeof renderFilm==='function') renderFilm();
  }
  /* what each card says its comment is on, after its words were deleted
     or brought back */
  function cmtWhereSync(){
    var cards=$$('#compane .cmt-card');
    if(!cards.length) return;
    (pres.slides||[]).forEach(function(s){cmtList(s).forEach(function(c){
      if(c&&c.cm) cards.forEach(function(k){
        var b=k.dataset.cm===c.id&&k.querySelector('.cmt-link'),
          w=b?cmtWhere(s,c):'';
        if(b&&b.textContent!==w) b.textContent=w;});});});
  }
  /* typing in the pane is not interrupted by a redraw of it */
  function cmtBusy(){
    var p=$('#compane'),a=document.activeElement;
    return !!(p&&a&&p.contains(a)&&a.tagName==='TEXTAREA'
      &&(a.value||a.classList.contains('cmt-edit')));
  }
  /* a duplicated slide's comments arrive with their twins' ids; give the
     copies their own before the pane keys its cards (and its reply box)
     by id. Nothing is lost or added, so no undo step */
  function cmtUniq(){
    var seen={};
    (pres.slides||[]).forEach(function(s){
      cmtList(s).forEach(function(c){
        if(!c) return;
        if(!c.id||seen[c.id]) c.id=cmtId();
        seen[c.id]=1;
      });
    });
  }
  function cmtRender(force){
    var p=$('#compane'),body=$('#compane-body');
    if(!p||p.hidden||!body) return;
    if(!force&&cmtBusy()) return;
    cmtUniq();
    body.innerHTML='';
    var s=pres.slides[cur];
    /* which comments: this slide's, or every slide's */
    var tabs=document.createElement('div');
    tabs.className='anim-tabs cmt-tabs';tabs.setAttribute('role','tablist');
    var cu=cmtUnit();
    /* (a board is one page: its comments are all of them, one tab) */
    if(cu==='board') cmtScope='slide';
    [['slide',cu==='page'?'This page':cu==='board'?'The board':'This slide',
      cmtOpen(s)],
     ['all',cu==='page'?'All pages':'All slides',(pres.slides||[]).reduce(function(n,x){
       return n+cmtOpen(x);},0)]].filter(function(t){
       return !(cu==='board'&&t[0]==='all');}).forEach(function(t){
      var b=document.createElement('button');
      b.type='button';b.className='anim-tab';b.setAttribute('role','tab');
      b.setAttribute('aria-selected',(cmtScope===t[0]).toString());
      b.textContent=t[1]+(t[2]?' ('+t[2]+')':'');
      b.addEventListener('click',function(){cmtScope=t[0];cmtRender(true);});
      tabs.appendChild(b);
    });
    body.appendChild(tabs);
    /* the composer: what you write, and where it will go */
    var tg=cmtTarget();
    var comp=document.createElement('div');comp.className='cmt-compose';
    var lab=document.createElement('div');lab.className='cmt-on';
    var tw=cmtTargetWords(tg);
    lab.textContent='New comment '+tw;
    /* the way back to the whole page only while the comment is aimed at
       something on it */
    if(cmtPending&&tg===cmtPending&&tw!=='on the '+cu&&tw!=='on this '+cu){
      var clr=document.createElement('button');
      clr.type='button';clr.className='cmt-link';clr.textContent='on the '+cu+' instead';
      clr.addEventListener('click',function(){cmtPending=null;cmtRender(true);});
      lab.appendChild(document.createTextNode(', '));lab.appendChild(clr);
    }
    comp.appendChild(lab);
    var ta=document.createElement('textarea');
    ta.className='ask-in ask-area cmt-ta';ta.id='cmt-new';ta.rows=3;
    ta.setAttribute('aria-label','New comment');
    ta.value=cmtDraft;
    ta.addEventListener('input',function(){cmtDraft=ta.value;});
    comp.appendChild(ta);
    var row=document.createElement('div');row.className='cmt-row';
    var post=document.createElement('button');
    post.type='button';post.className='dbtn primary';post.textContent='Post';
    post.title='Post (Ctrl+Enter)';
    function doPost(){
      if(!ta.value.trim()){ta.focus();return;}
      var c=cmtAdd(ta.value);
      if(c){cmtFlash=c.id;ta.value='';cmtDraft='';cmtRender(true);}
    }
    post.addEventListener('click',doPost);
    ta.addEventListener('keydown',function(e){
      keysHeld(e);
      if(e.key==='Enter'&&(e.ctrlKey||e.metaKey)){e.preventDefault();doPost();}
      if(e.key==='Escape'){e.preventDefault();ta.blur();}
    });
    row.appendChild(post);
    /* who you are, when live share has not said */
    var nm=document.createElement('button');
    nm.type='button';nm.className='cmt-link cmt-name';
    var own=cmtBy();
    nm.textContent=own?('as '+own):'Add your name';
    nm.title='Your name on comments';
    nm.addEventListener('click',function(){
      askText({title:'Your name on comments',label:'Name',value:cmtOwnName(),
        ok:'Save name',blank:true,
        note:'Kept in this browser and used in live share.'},function(v){
        if(v==null) return;
        v=String(v).trim().slice(0,60);
        if(v) lsSet(CMT_NAME_KEY,v); else lsSet(CMT_NAME_KEY,'');
        cmtRender(true);
      });
    });
    row.insertBefore(nm,post);
    comp.appendChild(row);
    body.appendChild(comp);
    /* the list */
    var rows=[];
    (pres.slides||[]).forEach(function(sl,si){
      if(cmtScope==='slide'&&sl!==s) return;
      cmtList(sl).forEach(function(c){rows.push({s:sl,si:si,c:c});});
    });
    var open=rows.filter(function(r){return !r.c.done;});
    var done=rows.filter(function(r){return r.c.done;});
    if(!rows.length){
      var none=document.createElement('div');none.className='cmt-empty';
      none.textContent=cmtScope==='slide'?'No comments on this '+cu+'.'
        :(cu==='page'?'No comments in this logbook.'
          :'No comments in this presentation.');
      body.appendChild(none);
    }
    var lastSi=-1;
    function slideHead(r,host){
      if(cmtScope!=='all'||r.si===lastSi) return;
      lastSi=r.si;
      var h=document.createElement('button');
      h.type='button';h.className='cmt-slide';
      var U=cmtUnit();
      h.textContent=U.charAt(0).toUpperCase()+U.slice(1)+' '+slideNoSay(r.si)+': '
        +(U==='page'?'':(filmText(r.s)||''));
      h.title='Go to this '+U;
      h.addEventListener('click',function(){
        if(r.si!==cur){go(r.si);}
      });
      host.appendChild(h);
    }
    open.forEach(function(r){slideHead(r,body);body.appendChild(cmtCard(r));});
    if(done.length){
      var det=document.createElement('details');det.className='cmt-done';
      /* as it was left, and open on the one being changed or asked for */
      if(done.some(function(r){return r.c.id===cmtFlash||r.c.id===cmtReplyTo
        ||!!cmtEditing&&r.c.id===cmtEditing.id;})) cmtDoneOpen=true;
      det.open=cmtDoneOpen;
      det.addEventListener('toggle',function(){cmtDoneOpen=det.open;});
      var sum=document.createElement('summary');
      sum.textContent='Resolved ('+done.length+')';
      det.appendChild(sum);
      lastSi=-1;
      done.forEach(function(r){slideHead(r,det);det.appendChild(cmtCard(r));});
      body.appendChild(det);
    }
    if(cmtFlash){
      var el=body.querySelector('[data-cm="'+cmtFlash+'"]');
      if(el){
        el.classList.add('cmt-flash');
        try{el.scrollIntoView({block:'nearest'});}catch(e){}
        setTimeout(function(){el.classList.remove('cmt-flash');},1600);
      }
      cmtFlash=null;
    }
  }
  /* the caret in a box just opened, its buttons in view with it */
  function cmtWrite(box,row){
    setTimeout(function(){
      try{box.focus();row.scrollIntoView({block:'nearest'});}catch(e){}},0);
  }
  function cmtCard(r){
    var c=r.c,s=r.s;
    var card=document.createElement('div');
    card.className='cmt-card'+(c.done?' done':'');
    card.dataset.cm=c.id;
    /* a press on the card goes to what it is about: not one on its buttons,
       nor the end of highlighting its words */
    card.addEventListener('click',function(e){
      if(!e.target.closest('button,a,input,select,textarea')
         &&getSelection().isCollapsed) cmtReveal(r);});
    var head=document.createElement('div');head.className='cmt-head';
    var on=document.createElement('button');
    on.type='button';on.className='cmt-link';on.textContent=cmtWhere(s,c);
    on.title='Go to the comment';
    on.addEventListener('click',function(){cmtReveal(r);});
    var when=document.createElement('span');when.className='cmt-when';
    when.textContent=cmtWho(c,cmtWhen(c.t));
    head.appendChild(on);head.appendChild(when);
    card.appendChild(head);
    /* the words, or the box changing them */
    function words(host,text,ri){
      if(cmtEditing&&cmtEditing.id===c.id&&cmtEditing.re===ri){
        var ea=document.createElement('textarea');
        ea.className='ask-in ask-area cmt-ta cmt-edit';ea.rows=2;ea.value=text;
        var er=document.createElement('div');er.className='cmt-row';
        var ec=document.createElement('button');
        ec.type='button';ec.className='dbtn';ec.textContent='Cancel';
        var es=document.createElement('button');
        es.type='button';es.className='dbtn primary';es.textContent='Save';
        function save(){
          var v=ea.value.trim(); if(!v) return;
          cmtEditing=null;
          cmtEdit(c.id,function(cc){
            var o=(ri<0)?cc:(cc.re||[])[ri]; if(!o) return;
            if(o.text!==v){o.text=v;o.ed=Date.now();}
          },s);
          cmtRender(true);
        }
        ec.addEventListener('click',function(){cmtEditing=null;cmtRender(true);});
        es.addEventListener('click',save);
        ea.addEventListener('keydown',function(e){
          keysHeld(e);
          if(e.key==='Enter'&&(e.ctrlKey||e.metaKey)){e.preventDefault();save();}
          if(e.key==='Escape'){e.preventDefault();cmtEditing=null;cmtRender(true);}
        });
        er.appendChild(ec);er.appendChild(es);
        host.appendChild(ea);host.appendChild(er);
        /* once, as the editing starts -- not on every redraw */
        if(cmtEditing.focus){cmtEditing.focus=false;cmtWrite(ea,er);}
        return;
      }
      var t0=document.createElement('div');t0.className='cmt-text';
      t0.textContent=text;host.appendChild(t0);
    }
    words(card,c.text,-1);
    (Array.isArray(c.re)?c.re:[]).forEach(function(rp,ri){
      var re=document.createElement('div');re.className='cmt-re';
      words(re,rp.text,ri);
      var rf=document.createElement('div');rf.className='cmt-refoot';
      var rw=document.createElement('span');rw.className='cmt-when';
      rw.textContent=cmtWho(rp,cmtWhen(rp.t));
      rf.appendChild(rw);re.appendChild(rf);
      if(!(cmtEditing&&cmtEditing.id===c.id&&cmtEditing.re===ri)){
        var reb=document.createElement('button');
        reb.type='button';reb.className='cmt-link cmt-reedit';
        reb.textContent='Edit';reb.title='Change the words of this reply';
        reb.addEventListener('click',function(e){e.stopPropagation();
          cmtEditing={id:c.id,re:ri,focus:true};cmtRender(true);});
        rf.appendChild(reb);
      }
      card.appendChild(re);
    });
    if(cmtReplyTo===c.id){
      var ra=document.createElement('textarea');
      ra.className='ask-in ask-area cmt-ta';ra.rows=2;
      ra.setAttribute('aria-label','Reply');
      ra.value=cmtReplyDraft;
      ra.addEventListener('input',function(){cmtReplyDraft=ra.value;});
      var rr=document.createElement('div');rr.className='cmt-row';
      var rc=document.createElement('button');
      rc.type='button';rc.className='dbtn';rc.textContent='Cancel';
      rc.addEventListener('click',function(){
        cmtReplyTo=null;cmtReplyDraft='';cmtRender(true);});
      var rp2=document.createElement('button');
      rp2.type='button';rp2.className='dbtn primary';rp2.textContent='Reply';
      function send(){
        var v=ra.value.trim(); if(!v) return;
        cmtReplyTo=null;cmtReplyDraft='';cmtFlash=c.id;
        cmtEdit(c.id,function(cc){
          var rep={text:v,t:Date.now()};
          if(cmtBy()) rep.by=cmtBy();
          cc.re=(Array.isArray(cc.re)?cc.re:[]).concat([rep]);
          /* answering a resolved comment opens it again */
          delete cc.done;
        },s);
        cmtRender(true);
      }
      rp2.addEventListener('click',send);
      ra.addEventListener('keydown',function(e){
        keysHeld(e);
        if(e.key==='Enter'&&(e.ctrlKey||e.metaKey)){e.preventDefault();send();}
        if(e.key==='Escape'){e.preventDefault();
          cmtReplyTo=null;cmtReplyDraft='';cmtRender(true);}
      });
      rr.appendChild(rc);rr.appendChild(rp2);
      card.appendChild(ra);card.appendChild(rr);
      if(cmtReplyFocus){
        cmtReplyFocus=false;cmtWrite(ra,rr);
      }
    }
    var acts=document.createElement('div');acts.className='cmt-acts';
    function act(label,title,fn){
      var b=document.createElement('button');
      b.type='button';b.className='dbtn cmt-act';b.textContent=label;
      b.title=title;
      b.addEventListener('click',function(e){e.stopPropagation();fn();});
      acts.appendChild(b);
    }
    if(!(cmtEditing&&cmtEditing.id===c.id&&cmtEditing.re===-1))
      act('Edit','',function(){
        cmtEditing={id:c.id,re:-1,focus:true};cmtRender(true);});
    if(cmtReplyTo!==c.id)
      act('Reply','',function(){
        cmtReplyTo=c.id;cmtReplyDraft='';cmtReplyFocus=true;
        cmtRender(true);});
    act(c.done?'Reopen':'Resolve',c.done?'Open the comment again':'Mark the comment as done',
      function(){cmtEdit(c.id,function(cc){
        if(cc.done) delete cc.done; else cc.done=1;},s);});
    act('Delete','Delete the comment and its replies',function(){
      cmtDelete(c.id,s);});
    card.appendChild(acts);
    return card;
  }
  /* go to what a comment is on: its slide, and its object selected */
  function cmtReveal(r){
    if(r.c&&r.c.cm&&typeof lbCmtReveal==='function'&&lbCmtReveal(r.c.cm)) return;
    var si=(pres.slides||[]).indexOf(r.s); if(si<0) return;
    if(si!==cur) go(si);
    var i=cmtIdx(r.s,r.c);
    var layer=stage&&stage.querySelector('.annot-layer');
    if(i>=0&&layer) selectAnnot(layer,i);
  }
  /* ---- The doors ------------------------------------------------------
     New comment on what is selected (or the slide), from the right-click
     menu (which also knows the spot you clicked) and PowerPoint's own
     Ctrl+Alt+M. Each opens the pane with the box ready to type in. */
  function cmtNew(at){
    var s=pres.slides[cur]; if(!s||mode!=='edit') return;
    var ix=selIdxs().filter(function(i){return typeof i==='number';});
    /* in a logbook's running text, on the words selected */
    var lbt=(typeof lbCmtTarget==='function')?lbCmtTarget():null;
    if(lbt) cmtPending={s:s,sel:lbt};
    else if(ix.length===1){
      ensureOids(s);
      var a=(s.annots||[])[ix[0]];
      cmtPending=(a&&a.oid)?{s:s,oid:a.oid}:{s:s};
    } else if(at&&isFinite(at.x)&&isFinite(at.y)){
      cmtPending={s:s,x:at.x,y:at.y};
    } else cmtPending={s:s};
    cmtScope='slide';
    cmtShow(true);
    var ta=$('#cmt-new'); if(ta) try{ta.focus();}catch(e){}
  }
  /* the right-click menus' row (25b) */
  function cmtMenuRows(sec,row,at){
    sec('comment');
    row('New comment','Ctrl+Alt+M',function(){cmtNew(at);},
      'Comments are never shown or printed','comment');
  }
  function commentsBoot(){
    var b=$('#comments-btn'),p=$('#compane');
    if(b&&p) b.addEventListener('click',function(){cmtShow(p.hidden);});
    var cl=$('#compane-close');
    if(cl) cl.addEventListener('click',function(){cmtShow(false);});
    document.addEventListener('keydown',function(e){
      if(!(e.ctrlKey||e.metaKey)||!e.altKey) return;
      /* AltGr is Ctrl+Alt to a browser: AltGr+M types a character (\u00b5
         on a German keyboard) and must reach the box it is typed in */
      if(e.getModifierState&&e.getModifierState('AltGraph')) return;
      if(String(e.key).toLowerCase()!=='m'&&e.code!=='KeyM') return;
      if(deckEl.hidden||mode!=='edit'||sheetHolds(e)) return;
      e.preventDefault();e.stopPropagation();
      cmtNew(null);
    },true);
  }
