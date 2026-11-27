/* 51c-lecture-ink.js: a lecture's ink, kept and printed.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- A lecture's ink ----
     The show's ink (51) lasts the show: at its end it becomes drawings on
     the slides or is gone. The question at the end also offers Keep for a
     PDF, and what it keeps is the lecture:

       pres.lecs  [{id, at, name, seen: [sid], b: [board], sl: {sid: slide}}]
       a board    {sid, n, k, ink: [{t, c, sw, pts}]}

     A board is a slide's ink up to when it was wiped, or up to the end. `k`
     is the click the slide was at, so a board drawn over a slide half
     built, or over a flip book's third figure, is printed over that. `sl` is
     each slide with ink as it was (a slide changed or deleted since still
     prints as the room saw it), without its speaker notes, comments or
     narration. Its pictures are the ones the file holds, since a saved file
     writes each long string once. The slides themselves are not touched.

     Printing uses the one printer (60): every slide, the slides that were
     shown or the slides with ink, a page a board or a page a slide, as full
     pages, handouts or notes pages, with or without blanks. */
  /* the show that is on: {decks, k, b}, k and b by slide, of every file the
     show has been on */
  var lecShow=null;
  function lecTrack(){
    var s=pres&&(pres.slides||[])[cur];
    if(mode!=='view'||!s||deckEl.hidden) return;
    if(!lecShow) lecShow={decks:[],k:new Map(),b:new Map()};
    if(lecShow.decks.indexOf(pres)<0) lecSeeDeck(pres);
    lecShow.k.set(s,revealCount);
  }
  /* Present all goes from file to file, and the lecture must not begin
     again at each, so every file shown is kept. A file shown again in the
     same show (Left, back into the file before) is a new copy of it, so
     what was drawn on the old copy's slides goes onto the same slides of
     this one: by their ids, or else by their places. */
  function lecSeeDeck(d){
    var old=null;
    lecShow.decks=lecShow.decks.filter(function(x){
      if(x!==d&&x.name&&x.name===d.name){old=x;return false;}
      return true;
    });
    lecShow.decks.push(d);
    if(!old) return;
    var ns=d.slides||[],bySid={};
    ns.forEach(function(s){if(s.sid) bySid[s.sid]=s;});
    var same=(old.slides||[]).length===ns.length;
    (old.slides||[]).forEach(function(s,i){
      var t=s.sid?bySid[s.sid]:(same?ns[i]:null);
      if(!t||t===s) return;
      [lecShow.k,lecShow.b,inkStore].forEach(function(m){
        if(!m.has(s)) return;
        if(!m.has(t)||!(m.get(t)||[]).length) m.set(t,m.get(s));
        m.delete(s);
      });
    });
  }
  /* the files the show was on, with what each holds (inkLeave) */
  function lecDecks(show,store,also){
    var ds=(show?show.decks:[]).slice();
    if(also&&ds.indexOf(also)<0) ds.push(also);
    return ds.map(function(d){
      var keep=[],wiped=0;
      (d.slides||[]).forEach(function(s){
        var l=store.get(s)||[];
        if(l.length) keep.push([s,l]);
        if(show) wiped+=(show.b.get(s)||[]).length;
      });
      return {deck:d,keep:keep,wiped:wiped};
    }).filter(function(x){return x.keep.length||x.wiped;});
  }
  function lecBoards(s){
    return ((lecShow&&lecShow.b.get(s))||[]).slice();}
  function lecBoardsPut(s,list){
    if(lecShow) lecShow.b.set(s,(list||[]).slice());}
  /* the slide's ink is being wiped: what was on it is a board */
  function lecWipe(s,ink){
    lecTrack();
    if(!lecShow||!s||!ink.length) return;
    lecBoardsPut(s,lecBoards(s).concat([{k:revealCount,ink:ink.slice()}]));
  }
  /* ---- checked, as it is kept and as it is read -------------------------- */
  function lecStroke(st){
    if(!st||typeof st!=='object'||!Array.isArray(st.pts)) return null;
    var c=String(st.c||'');
    if(!/^#[0-9a-f]{3,8}$/i.test(c)) return null;
    var pts=st.pts.filter(function(q){
      return Array.isArray(q)&&isFinite(q[0])&&isFinite(q[1])
        &&typeof q[0]==='number'&&typeof q[1]==='number';
    }).slice(0,8000).map(function(q){
      return [Math.round(q[0]*100)/100,Math.round(q[1]*100)/100];});
    var sw=+st.sw;
    if(!pts.length||!(sw>0&&sw<=200)) return null;
    return {t:st.t==='hl'?'hl':'pen',c:c,sw:sw,pts:pts};
  }
  function lecBoard(b){
    if(!b||typeof b!=='object'||typeof b.sid!=='string'||!b.sid
       ||!Array.isArray(b.ink)) return null;
    var ink=b.ink.map(lecStroke).filter(Boolean);
    if(!ink.length) return null;
    function whole(v){v=+v;return v>0&&isFinite(v)?Math.floor(v):0;}
    return {sid:b.sid,n:whole(b.n),k:whole(b.k),ink:ink};
  }
  /* what a saved file says (normPres; runs as the file is read, so it
     leans on nothing but functions) */
  function lecNorm(list,stem){
    var out=[];
    (Array.isArray(list)?list:[]).forEach(function(L){
      if(!L||typeof L!=='object'
         ||!/^[A-Za-z0-9_-]{1,40}$/.test(String(L.id||''))) return;
      var b=(Array.isArray(L.b)?L.b:[]).map(lecBoard).filter(Boolean);
      if(!b.length) return;
      var at=+L.at,o={id:String(L.id),
        at:at>0&&isFinite(at)?Math.round(at):0};
      if(typeof L.name==='string'&&L.name.trim())
        o.name=L.name.trim().slice(0,80);
      o.seen=(Array.isArray(L.seen)?L.seen:[]).filter(function(x){
        return typeof x==='string'&&x;});
      o.b=b;
      var sl=(L.sl&&typeof L.sl==='object'&&!Array.isArray(L.sl))?L.sl:{};
      var ids=Object.keys(sl).filter(function(id){
        return sl[id]&&typeof sl[id]==='object'
          &&b.some(function(x){return x.sid===id;});});
      o.sl={};
      if(ids.length) normPres({name:'-',
        slides:ids.map(function(id){return sl[id];})},stem).slides
        .forEach(function(s,i){s.sid=ids[i];o.sl[ids[i]]=s;});
      out.push(o);
    });
    return out;
  }
  /* every slide a file keeps for its lectures: what the kept copies of
     figures, and the originals of pictures, are asked for */
  function lecSlides(p){
    var out=[];
    ((p&&p.lecs)||[]).forEach(function(L){
      Object.keys((L&&L.sl)||{}).forEach(function(k){
        if(L.sl[k]) out.push(L.sl[k]);});});
    return out;
  }
  function lecCopy(s){
    var c=deep(s);
    ['notes','comments','narr','cuts','opt','alt'].forEach(function(k){
      delete c[k];});
    return c;
  }
  /* the show that has ended, as a lecture: null when there is no ink */
  function lecOf(deck,show,store){
    if(!deck) return null;
    if(deck===pres&&typeof ensureSids==='function') ensureSids();
    var o={id:'l'+Math.random().toString(36).slice(2,9),at:Date.now(),
      seen:[],b:[],sl:{}};
    (deck.slides||[]).forEach(function(s,i){
      var last=store.get(s)||[],k=show?show.k.get(s):undefined;
      var bs=(show&&show.b.get(s))||[];
      if(k===undefined&&!last.length&&!bs.length) return;
      if(!s.sid) s.sid='s'+Math.random().toString(36).slice(2,8);
      o.seen.push(s.sid);
      bs.concat(last.length?[{k:k||0,ink:last}]:[]).forEach(function(b){
        var x=lecBoard({sid:s.sid,n:i,k:b.k,ink:b.ink});
        if(x) o.b.push(x);
      });
      if(last.length||bs.length) o.sl[s.sid]=lecCopy(s);
    });
    return o.b.length?o:null;
  }
  function lecKeep(deck,rec){
    if(!deck||!rec) return;
    deck.lecs=(deck.lecs||[]).concat([rec]);
    var here=deck===pres;
    if(here) markDirty(); else talkKeepInto(deck);
    var say='Ink kept'+(here?'':' with “'+(deck.name||'untitled')+'”')
      +'. The slides have not changed';
    if(here) toastActs(say,[['PDF or handouts',function(){
      printAsk({lec:rec.id});}]],15000);
    else toast(say+'. Present, Lecture ink prints the ink',9000);
  }
  /* ---- read --------------------------------------------------------------- */
  function lecById(id){
    return ((pres&&pres.lecs)||[]).filter(function(L){return L.id===id;})[0]
      ||null;}
  function lecName(L){
    if(L.name) return L.name;
    try{
      return 'Lecture, '+new Date(L.at).toLocaleString(undefined,
        {day:'numeric',month:'long',year:'numeric',hour:'2-digit',
          minute:'2-digit'});
    }catch(e){return 'Lecture';}
  }
  function lecWiped(L){
    var seen={},n=0;
    L.b.forEach(function(b){if(seen[b.sid]) n++;seen[b.sid]=1;});
    return n;
  }
  function lecSay(L){
    var sl={};
    L.b.forEach(function(b){sl[b.sid]=1;});
    var n=Object.keys(sl).length,m=L.seen.length;
    return 'Ink on '+n+' slide'+(n===1?'':'s')
      +(m>n?' of the '+m+' shown':'')
      +(lecWiped(L)?', '+L.b.length+' pages of ink':'');
  }
  /* ---- printed ------------------------------------------------------------
     The pages, in the file's order: `which` is 'all', 'shown' or 'ink';
     `each` is 'board' (a page for every board) or 'slide' (one, its last).
     A slide gone from the file is put where it was. */
  function lecEnts(L,which,each){
    var out=[],did={};
    function boards(sid){
      var bs=L.b.filter(function(b){return b.sid===sid;});
      return each==='slide'?bs.slice(-1):bs;
    }
    function put(b,i){
      return {s:L.sl[b.sid]||(pres.slides||[])[i],i:i,f:null,lec:1,k:b.k,
        ink:b.ink,n:b.n};
    }
    outputSlides().forEach(function(e){
      var sid=e.s.sid,bs=sid?boards(sid):[];
      if(bs.length){
        if(did[sid]) return;         /* a flip book's other pages */
        did[sid]=1;
        bs.forEach(function(b){out.push(put(b,e.i));});
        return;
      }
      if(which==='ink'||(which==='shown'&&L.seen.indexOf(sid)<0)) return;
      out.push(e);
    });
    /* shown and drawn on, and not among the slides printed now: deleted
       since, or hidden or another version of its slide (a range asked for
       is a range of the slides there are) */
    if(!exportOnly) L.b.forEach(function(b){
      if(did[b.sid]||!L.sl[b.sid]) return;
      did[b.sid]=1;
      var bs=boards(b.sid).map(function(x){
        return put(x,Math.min(x.n,Math.max(0,(pres.slides||[]).length-1)));});
      /* after the last page of the slide shown before it that there is */
      var at=0;
      for(var q=L.seen.indexOf(b.sid)-1;q>=0&&!at;q--)
        out.forEach(function(e,j){if(e.s.sid===L.seen[q]) at=j+1;});
      out.splice.apply(out,[at,0].concat(bs));
    });
    return out;
  }
  /* a page as it stood: the slide that was, at the click it was at */
  function lecPaint(ent,fn){
    var sl=pres.slides,n=+slideStops(ent.s)||0;
    var was={all:printAll,reveal:revealCount,force:flipForce,seen:flipSeen,
      turn:flipTurn,nb:talkNoBuilds,story:storyPaint};
    var part=ent.k<n||bookWalk(ent.s).length>1;
    pres.slides=sl.slice();pres.slides[ent.i]=ent.s;
    try{
      if(part){
        talkNoBuilds=0;printAll=0;revealCount=Math.min(ent.k,n);
        flipForce=null;flipSeen={};flipTurn={};storyPaint=true;
      }
      fn();
    }finally{
      pres.slides=sl;
      printAll=was.all;revealCount=was.reveal;flipForce=was.force;
      flipSeen=was.seen;flipTurn=was.turn;talkNoBuilds=was.nb;
      storyPaint=was.story;
    }
  }
  /* the strokes over it, in the page's own pixels: a handout draws the page
     smaller, and a stroke that kept its width would be three times as fat */
  function lecInkOn(page,ink){
    var sl=page.querySelector('.slide'); if(!sl||!ink) return;
    var w=sl.offsetWidth||1280,h=sl.offsetHeight||720;
    var svg=document.createElementNS(SVGNS,'svg');
    svg.setAttribute('class','jv-ink lec-ink');
    svg.setAttribute('viewBox','0 0 '+w+' '+h);
    svg.setAttribute('preserveAspectRatio','none');
    svg.setAttribute('aria-hidden','true');
    ink.forEach(function(st){
      var p=inkStrokeEl(st,h);
      p.removeAttribute('vector-effect');
      p.setAttribute('d',String(p.getAttribute('d')).replace(
        /(-?[\d.]+(?:e-?\d+)?)[ ,]+(-?[\d.]+(?:e-?\d+)?)/g,
        function(all,x,y){
          return (x*w/100).toFixed(2)+' '+(y*h/100).toFixed(2);}));
      svg.appendChild(p);
    });
    sl.appendChild(svg);
  }
  /* ---- the menu ------------------------------------------------------------ */
  function lecOpen(btn){
    var old=$('#lec-menu');
    if(old){overlayDrop(old);return;}
    var m=document.createElement('div');
    m.className='sh-menu hoh-menu lec-menu';m.id='lec-menu';
    m.setAttribute('role','menu');
    var list=((pres&&pres.lecs)||[]).slice().reverse();
    if(!list.length){
      var p=document.createElement('div');
      p.className='hoh-none';
      p.textContent='No ink kept yet. Draw during the show (I for the pen, H '
        +'for the highlighter), and when the show ends choose Keep for a PDF. '
        +'The slides are printed from here as at the end of the lecture, ink '
        +'and all.';
      m.appendChild(p);
    }
    list.forEach(function(L){
      var h=document.createElement('div');
      h.className='hd-lab hoh-head';h.textContent=lecName(L);
      m.appendChild(h);
      var d=document.createElement('div');
      d.className='lec-say';d.textContent=lecSay(L);
      m.appendChild(d);
      function row(icon,label,title,fn){
        var b=document.createElement('button');
        b.type='button';b.className='dbtn vw-opt hoh-row';
        b.innerHTML=bic(icon)+' ';
        b.appendChild(document.createTextNode(label));
        b.title=title;
        b.addEventListener('click',function(e){
          e.stopPropagation();overlayDrop(m);fn();});
        m.appendChild(b);
      }
      row('handout','PDF or handouts','Print the slides as at the end of the '
        +'lecture, with this ink',function(){printAsk({lec:L.id});});
      row('pen','Put on the slides','Each stroke becomes a drawing to move, '
        +'recolour or delete. Where the ink was cleared, the last ink on the '
        +'slide',function(){lecToSlides(L);});
      row('text','Rename','Give this lecture a name of your own',
        function(){lecRename(L);});
      row('trash','Delete','Delete the ink kept from this lecture. The slides '
        +'are not changed',function(){lecDrop(L);});
    });
    overlayMount(btn,m);
  }
  function lecToSlides(L){
    var made=0,lost=0;
    histSettle();
    var last={};
    L.b.forEach(function(b){last[b.sid]=b;});
    Object.keys(last).forEach(function(sid){
      var s=(pres.slides||[]).filter(function(x){return x&&x.sid===sid;})[0];
      if(!s){lost++;return;}
      last[sid].ink.forEach(function(st){
        var a=inkToDraw(st); if(!a) return;
        s.annots=s.annots||[];s.annots.push(a);made++;
      });
    });
    if(!made){toast('The slides this ink was drawn on are gone');return;}
    markDirty();renderSlide();
    if(typeof renderFilm==='function') renderFilm();
    toast(made+' drawing'+(made===1?'':'s')+' put on the slides'
      +(lost?'; '+lost+' slide'+(lost===1?' is':'s are')+' gone':'')
      +'. Ctrl+Z takes the drawings off',8000);
  }
  function lecRename(L){
    askText({title:'Name this lecture',value:lecName(L),ok:'Rename'},
      function(v){
        if(v===null) return;
        v=String(v).trim().slice(0,80);
        if(v) L.name=v; else delete L.name;
        markDirty();
      });
  }
  function lecDrop(L){
    pres.lecs=pres.lecs.filter(function(x){return x!==L;});
    if(!pres.lecs.length) delete pres.lecs;
    markDirty();
    toast('Lecture ink deleted. Ctrl+Z brings the ink back');
  }
  function lecBoot(){
    var b=$('#pr-lecink');
    if(b) b.addEventListener('click',function(e){
      e.stopPropagation();lecOpen(b);});
  }
