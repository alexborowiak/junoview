/* 59d-notes-in.js: notes in a presentation, a logbook or a starboard:
   Paste in and Link in, and the Notes pane they are done from.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Paste in, Link in ----
     Paste in puts a note's text (and its pictures) in as the document's
     own. Link in puts them in and keeps them the note's: when the note
     changes, they change, whether it is edited, changed in another
     window, or the document is next opened.
       On a slide or a board, a note is a text box in its colour, with its
         pictures over it. A linked one carries `a.note` {id, p (the notes
         page it was on), s (what it last took), c (the colour it took)};
         a linked picture {id, p, pic}. Its place, size and look are the
         slide's. Its text is the note's: a double-click opens the note.
         One object of a note on a slide also has `k`, the note's pictures
         it has taken: one the note gains comes in beside it, one the note
         loses goes, and one deleted from the slide is not brought back.
         `nw`: the note had no text, so text it gains comes in.
       In a logbook, a note is paragraphs at the caret, its title in bold.
         A linked one's paragraphs carry data-nt, the note's id (the
         paragraph, 20-notes-and-tables.js), and are not typed in: a
         double-click opens the note.
     Nothing marks a linked note in the document. Right-click it for Edit
     the note, Open the notes page and Unlink. */
  function jnSig(n){
    var s=JSON.stringify([n.title||'',n.text||'',n.html||'',
      (n.items||[]).map(function(i){return [i.t,i.c||0,i.l||0];})])
      /* and the names of the notes it links to, as they are now */
      +(typeof jnLinkSay==='function'?jnLinkSay(n):'')
      /* and the notes its notes lists pick now */
      +(typeof jnNqSig==='function'?jnNqSig(n):''),h=5381;
    for(var i=0;i<s.length;i++) h=((h<<5)+h+s.charCodeAt(i))|0;
    return (h>>>0).toString(36)+'.'+s.length;
  }
  /* a note's colour on paper: a pale wash of it, dark words over it */
  function jnWash(k){
    var c=jnColor(k)[2];
    if(!c) return '';
    function mix(i){
      var v=parseInt(c.slice(1+i*2,3+i*2),16);
      v=Math.round(255-(255-v)*.3);
      return (v<16?'0':'')+v.toString(16);
    }
    return '#'+mix(0)+mix(1)+mix(2);
  }
  /* `part`: a slide made of a note has its title in one box and its words
     in another ('t', 'b'); any other box holds both */
  function jnBoxWords(a,n){
    var part=(a.note||{}).part;
    if(part==='t'){
      textPageSet(a,0,String(n.title||'').trim(),'');
      delete a.pg;return;
    }
    var ps=jnParas(n,part==='b'?{noTitle:true}:null);
    textPageSet(a,0,parasText(ps),parasPlain(ps,a)?'':parasHtml(ps));
    delete a.pg;
  }
  function jnBoxColor(a,k){
    var w=jnWash(k);
    if(w){a.bg=1;a.bgc=w;a.color='#1f2328';}
    else {delete a.bg;delete a.bgc;delete a.color;}
  }
  function jnBox(n,size){
    var a={k:'text',x:8,y:14,w:36,text:''};
    if(size) a.size=size;
    jnBoxWords(a,n);
    jnBoxColor(a,n.color);
    return a;
  }
  /* ---- on a slide or a board --------------------------------------------- */
  /* where `w` by `h` (percent) covers nothing on the slide: the middle,
     then the left, then the right, from the top down; where nothing is
     free, where it always went */
  function jnFreeSpot(w,h,x0,y0){
    var l=stage.querySelector('.annot-layer');
    if(!l||!l.clientWidth) return [x0,y0];
    var R=l.getBoundingClientRect(),took=[];
    $$('.an-item[data-idx]',l).forEach(function(e){
      var r=e.getBoundingClientRect();
      if(r.width<2||r.height<2) return;
      took.push([(r.left-R.left)/R.width*100-1,(r.top-R.top)/R.height*100-1.5,
        (r.right-R.left)/R.width*100+1,(r.bottom-R.top)/R.height*100+1.5]);
    });
    function free(x,y){
      return !took.some(function(t){
        return x<t[2]&&x+w>t[0]&&y<t[3]&&y+h>t[1];});
    }
    var xs=[x0,5,Math.max(1,95-w)];
    for(var y=y0;y+h<=96;y+=3)
      for(var k=0;k<xs.length;k++) if(free(xs[k],y)) return [xs[k],y];
    for(var y2=3;y2<y0;y2+=3)
      for(var j=0;j<xs.length;j++) if(free(xs[j],y2)) return [xs[j],y2];
    return [x0,y0];
  }
  function jnOnSlide(list,linked,at){
    var s=pres.slides[cur];
    if(!s||!list.length) return 0;
    flushTextEdits();
    s.annots=s.annots||[];
    var pg=pageOf(s),ratio=pg.mm[0]/pg.mm[1];
    var n=list.length,cols=Math.min(3,n),w=n===1?42:n===2?42:29,gap=3;
    var x0=n===1?(at?pageKeep(at.x-w/2,1,99-w):29)
      :(100-(w*cols+gap*(cols-1)))/2,y0=at&&n===1?pageKeep(at.y,2,80):14;
    /* about as tall as it will be: the words at their width, the pictures */
    function tall(note){
      var t=0;
      (note.pics||[]).forEach(function(p){
        t+=Math.min(48,p.w&&p.h?w*ratio*p.h/p.w:24)+1;});
      if(String(note.title||'').trim()||jnWords(note).trim())
        t+=4+parasText(jnParas(note)).split('\n').reduce(function(s2,l){
          return s2+Math.max(1,Math.ceil(l.length/(w*.9)))*(n===1?4.6:4);},0);
      return t;
    }
    if(!at&&!isStarboard()){
      var need=Math.max.apply(null,list.map(function(g){return tall(g.note);}));
      var spot=jnFreeSpot(n===1?w:w*cols+gap*(cols-1),need,x0,y0);
      x0=spot[0];y0=spot[1];
    }
    var idx=[],cells=[],tops=[];
    for(var i=0;i<cols;i++) tops.push(y0);
    list.forEach(function(g){
      var note=g.note,col=0;
      for(var j=1;j<cols;j++) if(tops[j]<tops[col]-.5) col=j;
      var x=x0+col*(w+gap),cell={col:col,parts:[]};
      (note.pics||[]).forEach(function(p){
        var h=p.w&&p.h?w*ratio*p.h/p.w:24,pw=w;
        if(h>48){pw=w*48/h;h=48;}
        var im={k:'image',x:x,y:tops[col],w:pw,h:h,src:p.src};
        if(linked) im.note={id:note.id,p:g.page,pic:p.id};
        s.annots.push(im);
        idx.push(s.annots.length-1);cell.parts.push(im);
        tops[col]+=h+1;
      });
      if(String(note.title||'').trim()||jnWords(note).trim()){
        var a=jnBox(note,n===1?3.2:2.7);
        a.x=x;a.y=tops[col];a.w=w;
        if(linked) a.note={id:note.id,p:g.page,s:jnSig(note),
          c:note.color||''};
        s.annots.push(a);
        idx.push(s.annots.length-1);cell.parts.push(a);
        tops[col]+=4+parasText(jnParas(note)).split('\n').reduce(function(t,l){
          return t+Math.max(1,Math.ceil(l.length/(w*.9)))*4;},0);
      }
      tops[col]+=gap;
      if(linked) jnPicsMark(cell.parts,note);
      cells.push(cell);
    });
    if(!idx.length) return 0;
    markDirty();
    renderSlide();
    /* each under the one over it, at the height its words really take */
    var l=stage.querySelector('.annot-layer');
    if(l&&cells.length>1){
      var H=l.clientHeight||1,tp=[],moved=false;
      for(var c2=0;c2<cols;c2++) tp.push(y0);
      cells.forEach(function(cell){
        cell.parts.forEach(function(a){
          if(Math.abs(a.y-tp[cell.col])>.4){a.y=tp[cell.col];moved=true;}
          var el=l.querySelector('.an-item[data-idx="'+s.annots.indexOf(a)+'"]');
          tp[cell.col]+=(el?el.offsetHeight/H*100:(a.h||10))+1;
        });
        tp[cell.col]+=gap-1;
      });
      if(moved){markDirty(true);renderSlide();}
    }
    l=stage.querySelector('.annot-layer');
    if(l){
      selSet=idx.slice();selAnnot=idx[idx.length-1];
      paintSel(l);
      if(typeof showFmt==='function') showFmt();
    }
    return list.length;
  }
  /* which of these objects of one note says what pictures it has had */
  function jnPicsMark(parts,note){
    var h=parts.filter(function(a){return a.k==='text'&&a.note;})[0]
      ||parts.filter(function(a){return a.note;})[0];
    if(!h) return;
    h.note.k=(note.pics||[]).map(function(q){return q.id;});
    if(h.k!=='text') h.note.nw=1;
  }
  /* about where an object is, on its page */
  function jnRectOf(a){
    var w=a.w||20,h=a.h;
    if(!h&&a.k==='text') h=4+String(a.text||'').split('\n').reduce(
      function(t,l){return t+Math.max(1,Math.ceil(l.length/(w*.9)))*4.6;},0);
    return {x:a.x||0,y:a.y||0,w:w,h:h||20};
  }
  /* a new picture of a linked note, near what it already has here: under
     its last picture, beside or under its words, else the nearest place
     that is on the page and covers nothing -- smaller where a larger one
     does not fit */
  function jnPicPlace(s,mine,im,w0,tallOf){
    var board=isStarboard(),rs=(s.annots||[]).filter(function(a){
      return a&&a.k!=='arrow'&&a!==im;}).map(jnRectOf);
    var pics=mine.filter(function(a){return a.k==='image';}),
      box=jnRectOf(mine.filter(function(a){return a.k==='text';})[0]||mine[0]),
      got=null;
    function free(x,y,w,h){
      if(!board&&(x<1||y<1||x+w>99||y+h>99)) return false;
      return !rs.some(function(r){
        return x<r.x+r.w&&x+w>r.x&&y<r.y+r.h&&y+h>r.y;});
    }
    [w0,w0*.75,w0*.55,w0*.4].forEach(function(w){
      if(got) return;
      var h=tallOf(w),at=[];
      if(h>44){w=w*44/h;h=44;}
      if(pics.length){
        var l=jnRectOf(pics[pics.length-1]);
        at.push([l.x,l.y+l.h+1.5],[l.x+l.w+1.5,l.y],[l.x-w-1.5,l.y]);
      }
      at.push([box.x+box.w+1.5,box.y],[box.x-w-1.5,box.y],
        [box.x,box.y+box.h+1.5]);
      at.some(function(c){
        if(!free(c[0],c[1],w,h)) return false;
        got=[c[0],c[1],w,h];return true;});
      if(got||board) return;
      /* the nearest free place to its words */
      var best=1e9;
      for(var y=2;y+h<=98;y+=3) for(var x=2;x+w<=98;x+=3){
        var d=Math.abs(x+w/2-box.x-box.w/2)+Math.abs(y+h/2-box.y-box.h/2);
        if(d<best&&free(x,y,w,h)){best=d;got=[x,y,w,h];}
      }
    });
    if(!got){
      var hh=tallOf(w0*.4);
      got=[pageKeep(box.x+3,0,100-w0*.4),pageKeep(box.y+3,0,100-hh),w0*.4,hh];
    }
    im.x=got[0];im.y=got[1];im.w=got[2];im.h=got[3];
  }
  /* ---- a linked note's pictures follow it, on a slide or a board -------- */
  function jnPicsFollow(s,id,g){
    if(!g||g.note.bin) return 0;
    var note=g.note,n=0,ids=(note.pics||[]).map(function(q){return q.id;});
    function mine(){
      return (s.annots||[]).filter(function(a){
        return a&&a.note&&a.note.id===id;});}
    var hs=mine().filter(function(a){return Array.isArray(a.note.k);});
    /* (linked before this was kept: what it has now is what it has had) */
    if(!hs.length){jnPicsMark(mine(),note);return 0;}
    hs.forEach(function(h){
      var gone=h.note.k.filter(function(x){return ids.indexOf(x)<0;}),
        neu=(note.pics||[]).filter(function(q){return h.note.k.indexOf(q.id)<0;}),
        words=h.note.nw&&(String(note.title||'').trim()||jnWords(note).trim());
      if(!gone.length&&!neu.length&&!words) return;
      h.note.k=ids.slice();
      if(words){
        /* words for a note that was only a picture */
        var r=jnRectOf(h),b=jnBox(note,3.2);
        b.x=r.x;b.y=Math.min(isStarboard()?1e6:92,r.y+r.h+1);
        b.w=Math.max(r.w,24);
        b.note={id:id,p:g.page,s:jnSig(note),c:note.color||'',k:ids.slice()};
        delete h.note.k;delete h.note.nw;
        s.annots.push(b);n++;
      }
      neu.forEach(function(q){
        var own=mine(),ratio=1;
        try{var pg=pageOf(s);ratio=pg.mm[0]/pg.mm[1];}catch(e){}
        var im={k:'image',x:0,y:0,w:0,h:0,src:q.src,
          note:{id:id,p:g.page,pic:q.id}};
        jnPicPlace(s,own,im,Math.min(30,jnRectOf(own[0]).w),function(w){
          return q.w&&q.h?w*ratio*q.h/q.w:w*ratio*.66;});
        s.annots.push(im);n++;
      });
      var out=mine().filter(function(a){
        return a.note.pic&&gone.indexOf(a.note.pic)>=0;});
      /* the last of it on the slide stays: the slide still says the note */
      if(!out.length||out.length===mine().length) return;
      var was=s.annots.slice(),ends=null;
      try{ends=tiedEnds(s);}catch(e){}
      s.annots=s.annots.filter(function(a){return out.indexOf(a)<0;});
      retieAfter(s,was,ends);
      n+=out.length;
      if(out.indexOf(h)>=0&&Array.isArray(h.note.k)){
        var to=mine().filter(function(a){return !Array.isArray(a.note.k);})[0];
        if(to){to.note.k=ids.slice();if(h.note.nw) to.note.nw=1;}
      }
      if(s===pres.slides[cur]){selAnnot=null;selSet=[];}
    });
    return n;
  }
  /* ---- in a logbook's text ---------------------------------------------- */
  /* a note as a logbook's paragraphs. `linked`: each says whose it is.
     Its pictures go in line, each on a line of its own, over its words;
     `have` maps a note's picture to the object that already shows it. */
  function jnLbParas(g,linked,slide,have){
    var ps=jnParas(g.note),out=[];
    /* Pasted into a logbook, or made into one, a task says its type and key
       and its fields after its title, as its slide does, one line per
       field. Not linked: a linked note's paragraphs follow its text. */
    if(!linked&&typeof jnFieldWords==='function'){
      var fw=jnFieldWords(g.note,g.page),fl=(fw[0]?[fw[0]]:[]).concat(
        fw[1].map(function(r){return r[0]+': '+r[1];}));
      if(fl.length){
        var at=String(g.note.title||'').trim()?1:0;
        ps=ps.slice(0,at).concat(fl.map(function(l){return paraNew({},esc(l));}),
          ps.slice(at));
      }
    }
    (g.note.pics||[]).forEach(function(p){
      var oid=have&&have[p.id];
      if(!oid){
        var pg=pageOf(slide),m=lbMarg(),wmm=pg.mm[0]-m.l-m.r;
        var wp=Math.min(wmm*.6,p.w?p.w*.2646:wmm*.6),
          hp=p.w&&p.h?wp*p.h/p.w:wp*.66,max=(pg.mm[1]-m.t-m.b)*.6;
        if(hp>max){wp*=max/hp;hp=max;}
        var im={k:'image',x:m.l/pg.mm[0]*100,y:m.t/pg.mm[1]*100,
          w:wp/pg.mm[0]*100,h:hp/pg.mm[1]*100,src:p.src,wrap:'inline'};
        if(linked) im.note={id:g.note.id,p:g.page,pic:p.id};
        slide.annots.push(im);
        ensureOids(slide);
        oid=im.oid;
      }
      out.push(paraNew({obj:oid},'​'));
    });
    ps.forEach(function(p){out.push(p);});
    if(linked) out.forEach(function(p){p.nt=g.note.id;});
    return out;
  }
  /* A note's title among its paragraphs in a logbook: a heading of style
     `st`, with its label, not the bold line it begins as. A logbook then has
     Headings, and can have Contents. */
  function jnLbHead(ps,n,st,lbl){
    var p=ps.filter(function(x){return !x.obj;})[0],
      m=p&&String(n.title||'').trim()?/^<b>([\s\S]*)<\/b>$/.exec(p.h):null;
    if(!m) return;
    p.h=m[1];p.st=st;
    if(lbl) p.lbl=lbl;
  }
  function jnInLogbook(list,linked){
    var slide=pres.slides[cur],key=lbLiveKey();
    if(!slide||!list.length) return 0;
    var lc=lbLastCaret,c=lbCaretGet();
    var ps=lbObjWords(key);
    var i=c?c.b:(lc&&lc.pres===pres&&lc.key===key)?lc.i:ps.length-1;
    i=Math.max(0,Math.min(i,ps.length-1));
    /* an empty line is what a note goes in place of; after words, it goes
       after their paragraph -- and never inside a table or a linked note */
    var put=[],bare=ps[i]&&!paraPlain(ps[i].h).replace(/​/g,'').trim()
      &&!ps[i].tbl&&!ps[i].obj&&!ps[i].nt&&!ps[i].pb;
    list.forEach(function(g,k){
      var got=jnLbParas(g,linked,slide);
      if(!got.length) return;
      /* a line between one note and the next */
      if(put.length) put.push(paraNew({},''));
      put=put.concat(got);
    });
    if(!put.length) return 0;
    var at;
    if(!ps.length) at=0;
    else if(bare){ps.splice(i,1);at=i;}
    else {
      at=i+1;
      while(at<ps.length&&((ps[at].tbl&&ps[at-1].tbl===ps[at].tbl)
        ||(ps[at].nt&&ps[at-1].nt===ps[at].nt))) at++;
    }
    ps.splice.apply(ps,[at,0].concat(put));
    var end=at+put.length;
    /* a linked note is not typed in: the caret goes on after it, on a line
       of its own. After pasted words it goes at their end. */
    if(linked||put[put.length-1].obj){
      if(end>=ps.length||paraPlain(ps[end].h).trim()||ps[end].tbl||ps[end].obj
         ||ps[end].nt) ps.splice(end,0,paraNew({},''));
    } else end--;
    lbSecStore(key,ps);
    markDirty();
    lbRerender();
    lbCaretTo(end,linked?0:1e6);
    lbLastCaret={key:key,i:end,pres:pres,t:Date.now()};
    if(typeof lbCaretReveal==='function') setTimeout(function(){
      try{lbCaretReveal();}catch(e){}},0);
    lbSettleSoon(0);
    return list.length;
  }
  /* ---- the two verbs ---- */
  function jnPutIn(items,linked,at){
    if(!pres||deckEl.hidden||isNotesPage()) return 0;
    var list=items.map(function(x){return jnFind(x.id,x.page);})
      .filter(function(g){return g&&!jnEmpty(g.note);});
    if(!list.length){toast('That note is empty');return 0;}
    var n=isLogbook()?jnInLogbook(list,linked):jnOnSlide(list,linked,at);
    if(!n) return 0;
    /* the keys leave the notes pane for what was put in, as after any
       paste: Ctrl+Z takes it off the slide again */
    var ae=document.activeElement;
    if(!isLogbook()&&ae&&ae.closest&&ae.closest('#jnpane')) ae.blur();
    var what=n===1?'“'+jnName(list[0].note)+'”':n+' notes';
    toast(linked?what+' linked in. Double-click to edit the note'
      :what+' pasted in',4500);
    return n;
  }

  /* ---- A linked note follows its note ----
     `quiet`: the document is only just opened (no undo step, and nothing
     to save: what it shows is what the note says). */
  var jnFollowing=false;
  /* the note a link is to. A notes page brought into a project is a copy
     there (the project's record says of which), with the same notes: a
     document of the project is linked to the project's copy from then on,
     not to the one left outside. */
  function jnFindLinked(id,p){
    var bn=jnProjHere(),b=bn?binderRec(bn):null,got=null;
    if(b&&p&&!b.members.some(function(m){return m.deck===p;}))
      b.members.forEach(function(m){
        if(got||(m.src!==p&&m.deck!==bn+' - '+p)) return;
        jnNotesOf(m.deck).forEach(function(n){
          if(!got&&n.id===id) got={page:m.deck,note:n};});
      });
    return got||jnFind(id,p);
  }
  function jnLinksFollow(quiet){
    if(jnFollowing||!pres||!pres.slides||isNotesPage()) return 0;
    if(pres.kind&&!isLogbook()&&!isStarboard()) return 0;
    if(typeof winReadOnly==='function'&&winReadOnly(pres.name)) return 0;
    var n=0,memo={};
    function find(id,p){
      var k=id+'|'+(p||'');
      if(!(k in memo)) memo[k]=jnFindLinked(id,p);
      return memo[k];
    }
    jnFollowing=true;
    try{
      pres.slides.forEach(function(s){
        (s.annots||[]).forEach(function(a){
          if(!a||!a.note||!a.note.id) return;
          var g=find(a.note.id,a.note.p);
          if(!g||g.note.bin) return;
          if(g.page!==a.note.p) a.note.p=g.page;
          if(a.note.pic||a.k!=='text') return;
          var sg=jnSig(g.note),c=g.note.color||'';
          if(sg!==a.note.s){jnBoxWords(a,g.note);a.note.s=sg;n++;}
          if(!a.note.part&&c!==(a.note.c||'')){
            /* unless its colour was changed on the slide since */
            var was=jnWash(a.note.c);
            if(was?(a.bg&&a.bgc===was):!a.bg) jnBoxColor(a,c);
            a.note.c=c;n++;
          }
        });
        if(isLogbook()) return;
        var ids={};
        (s.annots||[]).forEach(function(a){
          if(a&&a.note&&a.note.id) ids[a.note.id]=a.note.p||'';});
        Object.keys(ids).forEach(function(id){
          n+=jnPicsFollow(s,id,find(id,ids[id]));});
      });
      if(isLogbook()) n+=jnLbFollow(find);
    } finally {jnFollowing=false;}
    if(n&&!quiet){
      markDirty(true);
      if(!deckEl.hidden){
        if(isLogbook()){lbRerender();lbSettleSoon(0);}
        else {
          /* the note editor's words are an .an-tx too: typing there
             still redraws the slide behind it */
          var ae=activeTextEditable();
          if(!ae||ae.closest('.jn-ed')) renderSlide();
        }
      }
      refreshThumb(cur);
    }
    return n;
  }
  function jnLbFollow(find){
    var n=0,keys=[''].concat(Object.keys(pres.flows||{}));
    keys.forEach(function(key){
      var f=key?pres.flows[key]:pres.flow;
      if(!f||String(f.html||'').indexOf('data-nt=')<0) return;
      var live=lbTx()&&lbTx()._lbKey===key;
      var ps=live?lbObjWords(key):parasFrom(f,f.text,f.html||''),out=[],hit=false;
      var run=lbRunOf(key),slide=pres.slides[run.at];
      for(var i=0;i<ps.length;){
        var id=ps[i].nt;
        if(!id){out.push(ps[i++]);continue;}
        var old=[];
        while(i<ps.length&&ps[i].nt===id) old.push(ps[i++]);
        var g=find(id,'');
        if(!g||g.note.bin||!slide){out=out.concat(old);continue;}
        /* its pictures, by the note's own ids */
        var have={},objs={};
        old.forEach(function(p){
          if(!p.obj) return;
          var o=lbObjFind(p.obj,key);
          if(o&&o.a.note&&o.a.note.pic){have[o.a.note.pic]=p.obj;objs[p.obj]=o;}
        });
        var now=jnLbParas(g,true,slide,have);
        /* (its title stays the heading it is in the logbook) */
        var hd=old.filter(function(p){return !p.obj;})[0];
        if(hd&&/^h[123]$/.test(hd.st||'')) jnLbHead(now,g.note,hd.st,hd.lbl);
        if(!now.length) now=[paraNew({nt:id},'')];
        var keyOf=function(p){return paraKey(p)+'|'+p.h;};
        var same=now.length===old.length&&now.every(function(p,k){
          return p.obj?p.obj===old[k].obj:keyOf(p)===keyOf(old[k]);});
        if(same){out=out.concat(old);continue;}
        hit=true;n++;
        /* a picture the note no longer has goes from the page too */
        Object.keys(objs).forEach(function(oid){
          if(now.some(function(p){return p.obj===oid;})) return;
          var o=lbObjFind(oid,key);
          if(o) o.s.annots.splice(o.i,1);
        });
        out=out.concat(now);
      }
      if(hit) lbSecStore(key,out);
    });
    return n;
  }
  /* histReset: every presentation as it is put on screen */
  function jnLinksOnLoad(){
    try{jnLinksFollow(true);}catch(e){}
  }
  /* ---- what can be done with a linked one ---- */
  function jnLinkedAt(idx){
    if(typeof idx!=='number') return null;
    var s=pres&&pres.slides&&pres.slides[cur],a=s&&(s.annots||[])[idx];
    return a&&a.note&&a.note.id?a:null;
  }
  /* a linked box is written in as a note (20 beginEdit asks first) */
  function jnEditsNote(idx){
    var a=jnLinkedAt(idx);
    if(!a||a.note.pic||mode!=='edit') return false;
    setTimeout(function(){jnEditLinked(a);},0);
    return true;
  }
  function jnEditLinked(a){
    if(jnOpenNow) return;
    var g=jnFind(a.note.id,a.note.p);
    if(!g||g.note.bin){
      toastActs(g?'The note is in the bin of “'+jnPageName(g.page)+'”'
        :'The note this was linked to has been deleted',
        [[g?'Restore the note':'Unlink',function(){
          if(g) jnSet([{page:g.page,id:g.note.id}],{bin:null});
          else {delete a.note;markDirty();renderSlide();}
        }]],8000);
      return;
    }
    jnOpen(g.page,g.note.id);
  }
  function jnOpenPage(page){
    var bn=typeof binderOn==='function'&&binderOn();
    if(bn&&jnProjPages(bn).indexOf(page)>=0){projTabShow(bn,'d:'+page);return;}
    choosePresentation(page);
  }
  /* the object menu's rows (25-selecting.js), for one linked object */
  function jnObjRows(m,row){
    var sel=selIdxs(),a=sel.length===1?jnLinkedAt(sel[0]):null;
    if(!a) return;
    var g=jnFind(a.note.id,a.note.p);
    menuHead(m,'linked note');
    if(g) row('Edit the note','',function(){jnEditLinked(a);},
      'Open the note “'+jnName(g.note)+'”. The linked copy changes with '
      +'the note','text');
    if(g) row('Open the notes page','',function(){jnOpenPage(g.page);},
      'Go to “'+jnPageName(g.page)+'”','notes');
    row('Unlink','',function(){
      delete a.note;markDirty();renderSlide();
      toast('Unlinked: the words are this '+(kindWord(presKind(pres))
        ||'presentation')+'’s own now');
    },'Keep the words here as they are; they stop following the note','unlink');
  }
  /* a logbook's linked paragraphs, dressed as they are drawn (57h lbDress):
     not typed in, and the pointer says what they are */
  function jnLbDress(tx){
    $$('p[data-nt]',tx).forEach(function(p){
      if(p.getAttribute('contenteditable')!=='false')
        p.setAttribute('contenteditable','false');
    });
  }
  function jnLbBlock(p){
    var id=p.getAttribute('data-nt'),out=[p],q;
    for(q=p.previousElementSibling;q&&q.getAttribute('data-nt')===id;
      q=q.previousElementSibling) out.unshift(q);
    for(q=p.nextElementSibling;q&&q.getAttribute('data-nt')===id;
      q=q.nextElementSibling) out.push(q);
    return out;
  }
  function jnLbAt(t){
    if(!isLogbook()||mode!=='edit'||deckEl.hidden||!t||!t.closest) return null;
    var p=t.closest('.lb-tx p[data-nt]');
    return p&&stage.contains(p)?p:null;
  }
  function jnLbMenu(p,ev){
    var id=p.getAttribute('data-nt'),g=jnFind(id),m=jnMenu();
    menuHead(m,'Linked note');
    if(g) pjtMenuRow(m,bic('text'),'Edit the note',function(){
      jnOpen(g.page,id);});
    if(g) pjtMenuRow(m,bic('notes'),'Open the notes page',function(){
      jnOpenPage(g.page);});
    /* the paragraphs by their places, in the model */
    var tx=p.closest('.lb-tx'),key=tx._lbKey,
      ix=jnLbBlock(p).map(function(q){return paraEls(tx).indexOf(q);});
    function edit(fn){
      var ps=lbObjWords(key),a=Math.min.apply(null,ix),z=Math.max.apply(null,ix);
      ps=ps.filter(function(q,i){
        if(i<a||i>z||q.nt!==id) return true;
        return fn(q)!==false;
      });
      lbSecStore(key,ps);
      markDirty();lbRerender();lbSettleSoon(0);
    }
    pjtMenuRow(m,bic('unlink'),'Unlink',function(){
      edit(function(q){
        delete q.nt;
        if(q.obj){var o=lbObjFind(q.obj,key);if(o) delete o.a.note;}
      });
      toast('Unlinked: the words are this logbook’s own now');
    },'Keep the words here as they are; they stop following the note');
    pjtMenuRow(m,bic('trash'),'Remove from this logbook',function(){
      edit(function(q){
        if(q.obj){
          var o=lbObjFind(q.obj,key);
          if(o) o.s.annots.splice(o.i,1);
        }
        return false;
      });
    },'Take the note out of this logbook. The note itself is not changed','warn');
    jnMenuAt(null,m,ev);
  }

  /* ---- A new presentation or logbook of notes ----------------------------- */
  function jnUseRows(m,items,o){
    if(isNotesPage()||deckEl.hidden||$('#deck-folder')){
      menuHead(m,'Use in');
      pjtMenuRow(m,bic('present'),'New presentation',function(){
        if(o.close) o.close();jnMakeFrom('deck',items);},
        items.length===1?'A slide of this note':'A slide for each note');
      pjtMenuRow(m,bic('logbook'),'New logbook',function(){
        if(o.close) o.close();jnMakeFrom('logbook',items);},
        'A logbook of '+(items.length===1?'this note':'these notes'));
    } else if(pres&&!$('#deck-folder')&&!$('#deck-pfile')){
      menuHead(m,'Use in this '+(kindWord(presKind(pres))||'presentation'));
      pjtMenuRow(m,bic('paste'),'Paste in',function(){jnPutIn(items,false);},
        JN_PASTE_TIP);
      pjtMenuRow(m,bic('link'),'Link in',function(){jnPutIn(items,true);},
        JN_LINK_TIP);
    }
  }
  var JN_PASTE_TIP='Adds an independent copy: changing the note later does '
    +'not change the copy';
  var JN_LINK_TIP='Stays connected: the linked copy updates when the note '
    +'changes';
  function jnMakeFrom(kind,items){
    var list=items.map(function(x){return jnFind(x.id,x.page);})
      .filter(function(g){return g&&!jnEmpty(g.note);});
    if(!list.length){toast('There are no notes to use');return;}
    var what=list.length===1?'this note':'these '+list.length+' notes';
    askYes({title:kind==='logbook'?'A new logbook of '+what
      :'A new presentation of '+what,
      what:'Paste in adds an independent copy. Link in stays connected: the '
        +(kind==='logbook'?'logbook':'presentation')
        +' updates when a note changes.',
      ok:'Paste in',alt:'Link in',cancel:'Cancel'},function(y){
      if(y!==true&&y!=='alt') return;
      jnMake(kind,list,y==='alt');
    });
  }
  function jnMake(kind,list,linked){
    var bn=jnProjHere(),from=list[0].page;
    if($('#deck-folder')) folderPageClose();
    var stem=(bn&&typeof binderShort==='function'&&jnProjPages(bn).indexOf(from)>=0
      ?bn+' - '+binderShort(bn,{deck:from}):from)
      +(kind==='logbook'?' logbook':' slides');
    var name=(typeof binderFreeName==='function')?binderFreeName(stem)
      :kindFreeName(stem),d,keep=pres;
    flushTextEdits();
    if(kind==='logbook'){
      d={name:name,kind:'logbook',page:'a4p',
        foot:{text:'{n}',size:1.15,align:'center'},
        flow:{k:'text',text:''},slides:[]};
      pres=d;
      try{
        var s0=lbPageNew();d.slides.push(s0);
        var ps=[];
        list.forEach(function(g,k){
          if(ps.length) ps.push(paraNew({},''));
          var lp=jnLbParas(g,linked,s0);
          jnLbHead(lp,g.note,'h1');
          ps=ps.concat(lp);
        });
        ps.push(paraNew({},''));
        lbSecStore('',ps);
      } finally {pres=keep;}
    } else {
      d={name:name,slides:[]};
      list.forEach(function(g){jnSlideParts(g,linked).forEach(function(x){
        d.slides.push(jnSlideOf(x,linked));});});
    }
    if(!draftSet(name,JSON.stringify(d),true)){
      toast('This browser had no room for the new file',8000);return;}
    if(typeof projectKeepNew==='function') projectKeepNew(d);
    if(bn&&projRec(bn)){
      binderEdit(bn,function(b){b.members.push({deck:name,own:1});});
      /* from a notes page open by itself, the new file is in the project
         and opens by itself */
      if(projAlone()) choosePresentation(name);
      else projTabShow(bn,'d:'+name);
    } else choosePresentation(name);
    toast('Made “'+(bn?binderShort(bn,{deck:name,own:1}):name)+'” from '
      +(list.length===1?'the note':list.length+' notes')
      +(linked?', linked':''),5000);
  }
  /* the lines a paragraph takes on a note's slide, about */
  function jnSlideRows(p,pics){
    return Math.max(1,Math.ceil(paraPlain(p.h).length/(pics?36:68)));
  }
  /* What each slide of a note says: the note, or a part of it for each when
     its words are more than one slide holds or it has more than the four
     pictures a slide shows. A linked slide follows its whole note: one. */
  function jnSlideParts(g,linked){
    var n=g.note,pics=n.pics||[],ps=linked?[]:jnParas(n,{noTitle:true}),
      all=0,rows=0,runs=[[]],out=[];
    ps.forEach(function(p){all+=jnSlideRows(p,pics.length);});
    if(linked||(all<=20&&pics.length<=4)) return [g];
    ps.forEach(function(p){
      var h=jnSlideRows(p,pics.length);
      if(all>20&&rows&&rows+h>12){runs.push([]);rows=0;}
      if(!rows&&runs.length>1&&!paraPlain(p.h).trim()) return;
      runs[runs.length-1].push(p);rows+=h;
    });
    for(var i=0;i<runs.length||i*4<pics.length;i++){
      var r=runs[i]||[],o=i?{}:deep(n);   /* (its fields on the first alone) */
      delete o.items;
      o.id=n.id;o.title=n.title;o.pics=pics.slice(i*4,i*4+4);
      o.text=parasText(r);o.html=parasHtml(r);
      out.push({page:g.page,note:o});
    }
    return out;
  }
  /* a slide of one note: its title over its words, its pictures beside */
  function jnSlideOf(g,linked){
    var n=g.note,s=emptySlide(),t=String(n.title||'').trim(),
      pics=n.pics||[],words=jnWords(n).trim(),y=7;
    s.annots=[];
    function mark(a,extra){
      if(!linked) return a;
      a.note={id:n.id,p:g.page};
      Object.keys(extra||{}).forEach(function(k){a.note[k]=extra[k];});
      return a;
    }
    if(linked&&(!t||!words)){
      /* one box while the note has only a title or only words: whichever
         is written later comes in with it */
      var one=mark({k:'text',x:6,y:y,w:pics.length?48:88,text:'',size:4.4},
        {s:jnSig(n),c:n.color||''});
      jnBoxWords(one,n);
      if(t||words||!pics.length) s.annots.push(one);
    } else {
      if(t){
        var ta=mark({k:'text',x:6,y:y,w:88,text:t,size:6.2,b:1},
          {part:'t',s:jnSig(n)});
        /* (longer than a line: smaller, in the room above the words) */
        if(t.length>38){ta.fh=15;ta.fit='shrink';}
        s.annots.push(ta);
        y+=16;
      }
      /* A task, a meeting or a book on a slide says its type and key and its
         fields, as its card and its saved text do. Not on a linked slide,
         whose boxes follow the note's title and text. */
      var fw=!linked&&typeof jnFieldWords==='function'?jnFieldWords(n,g.page)
        :['',[]];
      if(fw[0]||fw[1].length){
        var fl=(fw[0]?[fw[0]]:[]).concat(fw[1].map(function(r){
          return r[0]+': '+r[1];}));
        s.annots.push({k:'text',x:6,y:y,w:pics.length?48:88,
          text:fl.join('\n'),size:3.2});
        y+=4+4.4*fl.length;
      }
      if(words){
        var a=mark({k:'text',x:6,y:y,w:pics.length?48:88,text:'',size:4},
          {part:'b',s:jnSig(n)});
        var ps=jnParas(n,{noTitle:true});
        textPageSet(a,0,parasText(ps),parasPlain(ps,a)?'':parasHtml(ps));
        /* more lines than the slide has room for are smaller, as in an
           AutoFit box */
        var rows=0;
        ps.forEach(function(p){rows+=jnSlideRows(p,pics.length);});
        if(rows*5.5>94-y){a.fh=94-y;a.fit='shrink';}
        s.annots.push(a);
      }
    }
    var beside=words||(linked&&t);
    var py=t&&words?23:8,px=beside?58:8,pw=beside?36:84;
    if(t&&!words&&!linked) py=23;
    var max=(92-py)/Math.min(4,pics.length)-2;    /* each one's share */
    pics.slice(0,4).forEach(function(p){
      var h=p.w&&p.h?pw*(16/9)*p.h/p.w:40,w=pw;
      if(h>max){w=pw*max/h;h=max;}
      s.annots.push(mark({k:'image',x:px+(pw-w)/2,y:py,w:w,h:h,src:p.src},{pic:p.id}));
      py+=h+2;
    });
    if(linked) jnPicsMark(s.annots,n);
    return s;
  }

  /* ---- The notes pane ----
     Down the side as Layers is (Insert > From notes): the notes
     of every notes page, the project's first, each with Paste in and Link
     in. A note can be taken, opened and changed there, and dragged onto a
     slide. */
  var jnPaneB=null;
  function jnPaneOpen(on){
    var p=$('#jnpane');
    if(!p) return;
    if(on===false){paneHide('jnpane');return;}
    paneShow('jnpane');
    jnPaneDraw();
  }
  function jnPaneDraw(){
    var p=$('#jnpane'),body=$('#jnpane-body');
    if(!p||p.hidden||!body) return;
    if(!jnPaneB||jnPaneB.host!==body||!body.firstChild){
      jnPaneB=jnBoard(body,{kind:'pane',pages:jnPages,
        none:'No notes pages yet. A notes page holds your notes and checklists.',
        make:function(){jnPaneMake();},
        /* with no notes page there is nothing to search or paste */
        drawn:function(){p.classList.toggle('jn-nopages',!jnPages().length);},
        foot:function(card,page,n){
          var f=document.createElement('div');f.className='jn-use';
          f.appendChild(jnBtn(bic('paste'),'Paste in',JN_PASTE_TIP,function(){
            jnPutIn([{page:page,id:n.id}],false);}));
          f.appendChild(jnBtn(bic('link'),'Link in',JN_LINK_TIP,function(){
            jnPutIn([{page:page,id:n.id}],true);}));
          card.appendChild(f);
        },
        dropOut:function(how,ev,page,n){
          if(isLogbook()) return false;
          var l=stage.querySelector('.annot-layer');
          if(!l) return false;
          var r=l.getBoundingClientRect();
          var over=ev.clientX>=r.left&&ev.clientX<=r.right
            &&ev.clientY>=r.top&&ev.clientY<=r.bottom
            &&!$('#jnpane').contains(document.elementFromPoint(ev.clientX,ev.clientY));
          if(over&&how==='drop') jnPutIn([{page:page,id:n.id}],false,
            {x:(ev.clientX-r.left)/r.width*100,y:(ev.clientY-r.top)/r.height*100});
          return over;
        }});
      return;
    }
    jnPaneB.draw();
  }
  /* the pane's own New notes page: in the project, or on its own, without
     leaving the document */
  function jnPaneMake(){
    var bn=jnProjHere();
    if(bn&&projRec(bn)){if(!jnProjNewPage(bn)) return;}
    else {
      var name=kindFreeName('notes');
      var d={name:name,kind:'notes',cards:[],slides:[emptySlide()]};
      if(!draftSet(name,JSON.stringify(d),true)) return;
      projectKeepNew(d);
    }
    jnBoardsDraw();
    if(jnPaneB) setTimeout(function(){jnPaneB.takeOpen('text');},60);
  }
  function jnInBoot(){
    var p=$('#jnpane');
    ['#et-notes'].forEach(function(id){
      var b=$(id);
      if(b) b.addEventListener('click',function(e){
        e.stopPropagation();jnPaneOpen(p.hidden);});
    });
    var cl=$('#jnpane-close');
    if(cl) cl.addEventListener('click',function(){paneHide('jnpane');});
    if(p) p.addEventListener('keydown',keysHeld);
    stage.addEventListener('dblclick',function(e){
      var q=jnLbAt(e.target);
      if(!q) return;
      e.preventDefault();e.stopPropagation();
      var g=jnFind(q.getAttribute('data-nt'));
      if(g&&!g.note.bin) jnOpen(g.page,g.note.id);
      else toast(g?'The note is in the bin of “'+jnPageName(g.page)+'”'
        :'The note this was linked to has been deleted. Right-click to unlink',6000);
    },true);
    var A=window.SemApp;
    if(!A) return;
    A.notesPutIn=function(ids,linked){
      return jnPutIn(ids.map(function(id){
        var g=jnFind(id);return {page:g&&g.page,id:id};}),linked);};
    A.notesFollow=function(){return jnLinksFollow();};
    A.notesPane=function(on){jnPaneOpen(on);};
  }
