/* 57o2-logbook-bookmarks.js: a logbook's bookmarks.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Bookmarks ----
     A bookmark is a named place in the text: words in a
     <span data-bm="Name">, or an empty one, a place between two letters.
     It is in the text, so it is undone, cut and pasted, split into
     sections, kept in versions and saved with the words, and goes when its
     words go.
     A name is one place's: given again, it is moved; words copied (not
     cut) leave the name behind where it was (lbBmStrip, as a label does).
     A name is Word's: a letter, then letters, digits and _, forty at most;
     a space typed is a _.
     A link goes to one, or to a heading: <a data-to="b:Name"> or
     <a data-to="h:label">, the heading's own label (41-refs.js; one is
     given to it when it has none, so the link holds when its words
     change). The Link question has them beside an address and a page
     (Ctrl+K). Ctrl and a click follows a link while typing, as in Word; in
     a PDF or an HTML page every link is one (lbLinksOut), Contents' lines
     too.
     Find & replace has Go to: a page by its number, the bookmarks, the
     headings (Ctrl+G in the text). */
  function lbBmOk(v){
    v=String(v||'');
    if(!v) return '';
    return new RegExp('^\\p{L}[\\p{L}\\p{N}_]{0,39}$','u').test(v)?v:'';
  }
  /* what is typed as a name: spaces are _, what a name cannot hold goes */
  function lbBmName(v){
    v=String(v||'').trim().replace(/[\s .-]+/g,'_');
    v=v.replace(new RegExp('[^\\p{L}\\p{N}_]','gu'),'')
      .replace(new RegExp('^[^\\p{L}]+','u'),'');
    return lbBmOk(v.slice(0,40));
  }
  /* where a link in the text goes, checked: "b:Name" or "h:label" */
  function lbToOk(v){
    v=String(v||'');
    if(v.slice(0,2)==='b:') return lbBmOk(v.slice(2))?v:'';
    return /^h:[A-Za-z0-9:._\/+-]{1,64}$/.test(v)?v:'';
  }
  /* ---- the bookmarks there are: [{name, key, pi, words}] in reading order,
     a section's column read where it is being typed in */
  function lbBmIn(h,found,key,pi){
    if(String(h).indexOf('data-bm=')<0) return;
    var t=document.createElement('template');t.innerHTML=h;
    $$('span[data-bm]',t.content).forEach(function(s){
      var n=lbBmOk(s.getAttribute('data-bm'));
      if(!n) return;
      var w=String(s.textContent||'').replace(/​/g,''),was=found.by[n];
      if(!was){
        was=found.by[n]={name:n,key:key,pi:pi,words:'',near:''};
        found.list.push(was);
        /* a place with no words of its own is known by what is round it */
        was.near=paraPlain(h).replace(/\s+/g,' ').trim().slice(0,60);
      }
      if(was.key===key) was.words+=w;
    });
  }
  function lbBmList(){
    var found={by:{},list:[]},live=lbTx();
    lbSecList().forEach(function(r){
      if(live&&live._lbKey===r.id){
        paraEls(live).forEach(function(p,i){lbBmIn(p.innerHTML,found,r.id,i);});
        return;
      }
      var fl=lbFlowOf(r.id);
      if(String(fl.html||'').indexOf('data-bm=')<0) return;
      parasFrom(fl,fl.text,fl.html||'').forEach(function(p,i){
        lbBmIn(p.h,found,r.id,i);});
    });
    return found.list;
  }
  /* the page a paragraph starts on, as the page shows it */
  function lbPlacePage(key,pi){
    var live=lbTx(),pp=null,pg;
    if(live&&live._lbKey===key){
      pp=lbParaPages(live);
      pg=pp&&pp[pi];
    } else {
      var run=lbRunOf(key);
      pp=lbLayoutOf(key).pp||[];
      pg=run.at+Math.min(Math.max(0,run.n-1),pp[pi]||0);
    }
    return pg==null?'':lbPageNoOf(pg).text;
  }
  /* ---- making, moving, renaming, deleting ------------------------------------ */
  function lbBmUnwrap(root,name){
    $$('span[data-bm]',root).forEach(function(s){
      if(s.getAttribute('data-bm')!==name) return;
      var p=s.parentNode;
      if(!p) return;
      s.removeAttribute('data-bm');
      if(s.attributes.length&&s.firstChild) return;
      while(s.firstChild) p.insertBefore(s.firstChild,s);
      p.removeChild(s);
      p.normalize();
    });
  }
  /* a change to every section's markup (`fn`), the one being typed in by
     its own elements (`dom`), in a step of its undo; the versions of pages
     that are not on show are changed too */
  function lbBmChange(fn,dom){
    var tx=lbTx(),ed=tx&&tx.isContentEditable&&tx.__jvJ?tx:null,did=false,seen=false;
    if(tx&&tx.__jvFlush) tx.__jvFlush();
    lbSecList().forEach(function(r){
      if(ed&&ed._lbKey===r.id) return;
      var fl=lbFlowOf(r.id),h=String(fl.html||''),n=h&&fn(h);
      if(n&&n!==h){
        fl.html=n;did=true;
        fl.text=parasText(parasFrom(fl,fl.text,n));
        if(tx&&tx._lbKey===r.id) seen=true;
      }
    });
    Object.keys(pres.lbver||{}).forEach(function(id){
      ((pres.lbver[id]||{}).v||[]).forEach(function(v){
        if(v&&v.html) v.html=fn(v.html);});
    });
    if(ed&&dom) edOp(ed,function(){dom(ed);});
    if(ed&&ed.__jvFlush) ed.__jvFlush();
    markDirty();
    if(seen) lbRerender();
    lbSettleSoon(0);
    return did;
  }
  function lbBmOutOf(h,name){
    if(h.indexOf('data-bm="'+name+'"')<0) return h;
    var t=document.createElement('template');t.innerHTML=h;
    lbBmUnwrap(t.content,name);
    return t.innerHTML;
  }
  /* the name on the words highlighted, or at the caret; from wherever it
     was */
  function lbBmPut(name,rg){
    var tx=lbEnsureEditor();
    if(!tx||!name) return false;
    var s=window.getSelection();
    if(rg&&tx.contains(rg.startContainer)){s.removeAllRanges();s.addRange(rg);}
    if(!s.rangeCount||!tx.contains(s.getRangeAt(0).startContainer)){
      toast('Click in the text where the bookmark should be first',4000);
      return false;
    }
    if(tx.__jvFlush) tx.__jvFlush();
    var moved=lbBmList().some(function(b){return b.name===name;});
    if(moved) lbBmChange(function(h){return lbBmOutOf(h,name);},null);
    edOp(tx,function(){
      lbBmUnwrap(tx,name);
      var r=s.getRangeAt(0);
      function span(){
        var e=document.createElement('span');e.setAttribute('data-bm',name);return e;}
      if(r.collapsed){
        var one=span();
        r.insertNode(one);
        var after=document.createRange();after.setStartAfter(one);after.collapse(true);
        s.removeAllRanges();s.addRange(after);
        return;
      }
      /* the words, a paragraph (and in a table a cell) at a time */
      var hosts=[],ps=paraTouched(tx,true),sc=r.startContainer,so=r.startOffset,
        ec=r.endContainer,eo=r.endOffset,first=null,last=null;
      ps.forEach(function(p){
        if(p.hasAttribute('data-tbl')) lbTblCells(p).forEach(function(c){
          if(!c.hasAttribute('data-cv')&&r.intersectsNode(c)) hosts.push(c);});
        else hosts.push(p);
      });
      hosts.forEach(function(h){
        var q=document.createRange();q.selectNodeContents(h);
        if(h.contains(sc)) q.setStart(sc,so);
        if(h.contains(ec)) q.setEnd(ec,eo);
        if(q.collapsed||!String(q.toString()).replace(/​/g,'')) return;
        var e=span();
        e.appendChild(q.extractContents());
        q.insertNode(e);
        first=first||e;last=e;
        /* (an end the cut left empty) */
        [e.previousSibling,e.nextSibling].forEach(function(n){
          if(n&&n.nodeType===1&&!n.firstChild&&!/^(BR|IMG)$/.test(n.tagName)
             &&!n.hasAttribute('data-bm')&&!n.hasAttribute('data-td')) n.remove();
          else if(n&&n.nodeType===3&&!n.nodeValue) n.remove();
        });
      });
      if(first){
        var keep=document.createRange();
        keep.setStart(first,0);keep.setEnd(last,last.childNodes.length);
        s.removeAllRanges();s.addRange(keep);
      }
    });
    if(tx.__jvFlush) tx.__jvFlush();
    markDirty();
    lbSettleSoon(0);
    toast('Bookmark '+name+(moved?' moved here':' added'),4000);
    return true;
  }
  function lbBmDel(name){
    lbBmChange(function(h){return lbBmOutOf(h,name);},
      function(tx){lbBmUnwrap(tx,name);});
  }
  function lbBmRename(was,name){
    if(!name||name===was) return false;
    if(lbBmList().some(function(b){return b.name===name;})){
      toast('There is a bookmark called '+name+' already',4000);return false;}
    function sw(h){
      return h.replace(new RegExp('data-bm="'+was+'"','g'),'data-bm="'+name+'"')
        .replace(new RegExp('data-to="b:'+was+'"','g'),'data-to="b:'+name+'"');}
    lbBmChange(sw,function(tx){
      $$('span[data-bm]',tx).forEach(function(s){
        if(s.getAttribute('data-bm')===was) s.setAttribute('data-bm',name);});
      $$('a[data-to]',tx).forEach(function(a){
        if(a.getAttribute('data-to')==='b:'+was) a.setAttribute('data-to','b:'+name);});
    });
    return true;
  }
  /* words pasted leave behind a name that is held already: the place has
     it still (a cut took it out, so it comes along) */
  function lbBmStrip(h,lb){
    h=String(h||'');
    if(h.indexOf('data-bm=')<0&&(lb||h.indexOf('data-to=')<0)) return h;
    var held={};
    if(lb) lbBmList().forEach(function(b){held[b.name]=1;});
    var t=document.createElement('template');t.innerHTML=h;
    var names={};
    $$('span[data-bm]',t.content).forEach(function(s){
      names[s.getAttribute('data-bm')]=1;});
    Object.keys(names).forEach(function(n){
      if(!lb||held[n]) lbBmUnwrap(t.content,n);});
    /* out of a logbook, a link to a place in it leads nowhere */
    if(!lb) $$('a[data-to]',t.content).forEach(function(a){
      while(a.firstChild) a.parentNode.insertBefore(a.firstChild,a);
      a.remove();});
    return t.innerHTML;
  }
  /* ---- Going to one: its section's column, words highlighted, in view */
  function lbShowRange(r){
    var s=window.getSelection();
    s.removeAllRanges();s.addRange(r);
    var q=r.getClientRects()[0]||r.getBoundingClientRect(),sr=stage.getBoundingClientRect();
    if(!q.height){
      var n=r.startContainer;n=n.nodeType===1?n:n.parentNode;
      q=n.getBoundingClientRect();
    }
    if(q.top<sr.top+40||q.bottom>sr.bottom-40){
      if(typeof svIgnoreUntil==='number') svIgnoreUntil=performance.now()+250;
      stage.scrollTop+=q.top-sr.top-sr.height/3;
    }
    lbFollowCaret();
  }
  function lbBmGo(name){
    var b=lbBmList().filter(function(x){return x.name===name;})[0];
    if(!b){toast('There is no bookmark called '+name+' any more',4000);return false;}
    if(!lbEnterSection(b.key)) return false;
    var tx=lbTx();
    if(!tx) return false;
    if(!tx.isContentEditable&&tx._beginEdit) tx._beginEdit();
    else tx.focus({preventScroll:true});
    var ss=$$('span[data-bm]',tx).filter(function(s){
      return s.getAttribute('data-bm')===name;});
    if(!ss.length) return false;
    var r=document.createRange();
    r.setStart(ss[0],0);
    r.setEnd(ss[ss.length-1],ss[ss.length-1].childNodes.length);
    lbShowRange(r);
    return true;
  }
  /* a link in the text, followed */
  function lbFollow(a){
    var to=lbToOk(a.getAttribute('data-to'));
    if(!to) return followLink(a);
    if(to.charAt(0)==='b') return lbBmGo(to.slice(2));
    if(!refIndex().byName[to.slice(2)]){
      toast('The place this link went to is no longer here',4000);return false;}
    refGo(to.slice(2));
    return true;
  }
  /* the words of a place a link goes to */
  function lbToLabel(to){
    if(to.charAt(0)==='b') return 'the bookmark '+to.slice(2);
    var n=to.slice(2),hd=lbLinkHeads().filter(function(h){
      return h.lbls.indexOf(n)>=0;})[0];
    return hd?('the heading “'+hd.t+'”'):'a heading that is no longer here';
  }
  /* ---- A link's question in a logbook: an address, a page, a heading or a
     bookmark ---------------------------------------------------------------- */
  /* the headings, with the labels they have and the target refMint takes */
  function lbLinkHeads(){
    refOpenMemo=null;refIdxMemo=null;
    var w=refIndex().open,list=(w&&w.list)||[],by={};
    list.forEach(function(t){
      if(t.kind==='section'&&t.loc&&t.loc.pi!=null)
        by[(t.loc.sec||'')+'|'+t.loc.pi]=t;});
    return lbHeadings().filter(function(h){return h.t;}).map(function(h){
      var t=by[(h.key||'')+'|'+h.i]||null;
      return {key:h.key||'',pi:h.i,st:h.st,t:h.t,target:t,lbls:(t&&t.lbls)||[]};
    });
  }
  function lbLinkAsk(words,inA,done){
    var heads=lbLinkHeads().filter(function(h){return h.target;}),bms=lbBmList(),
      to=inA?lbToOk(inA.getAttribute('data-to')):'',was={where:'url',url:'',h:'',b:''};
    var sid=inA&&inA.getAttribute('data-sid'),at=sid?linkSlideIdx(sid):0,
      gone=at<0;
    if(sid) was.url=gone?'':String(lbPageNoOf(at).text);
    else if(inA) was.url=inA.getAttribute('href')||'';
    /* a link to a place since removed is asked for again: the lists would
       show their first row as if it went there */
    if(to.charAt(0)==='b'){
      if(bms.some(function(b){return b.name===to.slice(2);})){
        was.where='b';was.b=to.slice(2);
      } else gone=true;
    }
    else if(to){
      gone=!heads.some(function(h,i){
        if(h.lbls.indexOf(to.slice(2))<0) return false;
        was.where='h';was.h=String(i);return true;});
    }
    var opts=[['url','A web address or a page']];
    if(heads.length) opts.push(['h','A heading of this logbook']);
    if(bms.length) opts.push(['b','A bookmark of this logbook']);
    if(inA) opts.push(['none','Nowhere: remove the link']);
    askText({title:'Link these words',
      what:'“'+words.slice(0,60)+(words.length>60?'…':'')+'”. Ctrl+click follows '
        +'the link.'+(gone?' The place it went to is no longer here.':''),
      rows:[{k:'where',label:'Goes to',type:'select',options:opts,value:was.where},
        {k:'url',label:'Address or page',value:was.url,focus:true,
          placeholder:'https://… or 7',
          when:function(v){return v.where==='url';}},
        {k:'h',label:'Heading',type:'select',value:was.h,options:heads.map(function(h,i){
          return [String(i),(h.st==='h2'?'  ':h.st==='h3'?'    ':'')+h.t];}),
          when:function(v){return v.where==='h';}},
        {k:'b',label:'Bookmark',type:'select',value:was.b,options:bms.map(function(b){
          return [b.name,b.name];}),when:function(v){return v.where==='b';}}],
      check:function(v){
        if(v.where!=='url') return null;
        var u=String(v.url||'').trim();
        if(!u) return inA?null:{k:'url',say:'Type an address or a page number'};
        if(lbPageByNo(u.replace(/^page\s+/i,''))>=0) return null;
        var t=linkTarget(u);
        return t&&t.err?{k:'url',say:t.err}:null;
      },
      ok:'Link'},function(v){
      if(!v){done(undefined);return;}
      if(v.where==='none'){done(null);return;}
      if(v.where==='b'&&lbBmOk(v.b)){done({to:'place',place:'b:'+v.b});return;}
      if(v.where==='h'){
        var h=heads[+v.h],n=h&&refMint(h.target);
        if(n){done({to:'place',place:'h:'+n});return;}
        done({err:'That heading is no longer there'});return;
      }
      /* a page by the number it shows */
      var u=String(v.url||'').trim(),pg=u?lbPageByNo(u.replace(/^page\s+/i,'')):-1;
      if(pg>=0){
        ensureSids();
        done({to:'slide',sid:pres.slides[pg].sid});return;
      }
      done(linkTarget(u));
    });
  }
  /* the page that shows a number, or -1 */
  function lbPageByNo(n){
    n=String(n||'').trim().toLowerCase();
    if(!n) return -1;
    for(var i=0;i<(pres.slides||[]).length;i++)
      if(String(lbPageNoOf(i).text).toLowerCase()===n) return i;
    return -1;
  }
  /* ---- Insert › bookmark ------------------------------------------------------ */
  var LB_BMSHOW='junoview:deck:lbbmshow';
  function lbBmShow(on){
    deckEl.classList.toggle('lb-bmshow',!!on);
  }
  var lbBmRange=null;
  function lbBmDlg(){
    var old=$('#lb-bmdlg');
    if(old){overlayDrop(old);return;}
    var tx=lbEditor(),sel=window.getSelection();
    lbBmRange=(tx&&sel&&sel.rangeCount&&tx.contains(sel.getRangeAt(0).startContainer))
      ?sel.getRangeAt(0).cloneRange():null;
    var words=lbBmRange&&!lbBmRange.collapsed?String(lbBmRange):'';
    var at=lbBmRange?lbCaretGet():null;
    var d=document.createElement('div');
    d.className='sh-menu ref-dlg lb-bmdlg';d.id='lb-bmdlg';
    d.setAttribute('role','dialog');d.setAttribute('aria-label','Bookmarks');
    d.innerHTML='<div class="ref-dlg-head"><span class="ref-dlg-t">Bookmarks</span>'
      +'<input type="text" class="ref-dlg-q" id="lb-bm-name" maxlength="60" '
      +'spellcheck="false" autocomplete="off" placeholder="Name of a new bookmark" '
      +'aria-label="Name of a new bookmark"><button type="button" class="dbtn" '
      +'id="lb-bm-add">'+bic('bookmark')+' Add</button></div>'
      +'<div class="ref-dlg-body" id="lb-bm-list"></div>'
      +'<label class="tbl-opt lb-bm-show"><input type="checkbox" id="lb-bm-show">'
      +'<span><b>Show bookmarks in the text</b></span></label>'
      +'<p class="ref-dlg-foot">'+(words
        ?'On the highlighted words.':'Where the caret is.')
      +' A name is letters, numbers and _ (a space becomes _).</p>';
    var q=d.querySelector('#lb-bm-name'),list=d.querySelector('#lb-bm-list'),
      ck=d.querySelector('#lb-bm-show');
    q.value=words?lbBmName(words.split(/\s+/).slice(0,3).join('_')):'';
    ck.checked=deckEl.classList.contains('lb-bmshow');
    ck.addEventListener('change',function(){
      lsSet(LB_BMSHOW,ck.checked?'on':'',true);lbBmShow(ck.checked);});
    d.addEventListener('keydown',function(e){
      if(e.key!=='Escape') e.stopPropagation();
      if(e.key==='Enter'&&e.target===q){e.preventDefault();add();}
    });
    function shut(){overlayDrop(d);}
    function add(){
      var n=lbBmName(q.value);
      if(!n){toast('A name begins with a letter',4000);q.focus();return;}
      var rg=lbBmRange;
      shut();
      /* the caret back where it was, in the text as it is now */
      if(at) lbCaretPut(at);
      lbBmPut(n,at?null:rg);
    }
    d.querySelector('#lb-bm-add').addEventListener('click',add);
    function draw(){
      list.textContent='';
      var bms=lbBmList();
      if(!bms.length){
        var none=document.createElement('p');none.className='ref-dlg-none';
        none.textContent='No bookmarks yet.';
        list.appendChild(none);return;
      }
      bms.forEach(function(b){
        var row=document.createElement('div');row.className='ref-dlg-row lb-bmrow';
        row.dataset.bm=b.name;
        var pg=lbPlacePage(b.key,b.pi);
        row.innerHTML='<span class="ref-dlg-th">'+bic('bookmark')+'</span>'
          +'<span class="ref-dlg-n">'+esc(b.name)+'</span>'
          +'<span class="ref-dlg-w">'+esc((b.words||b.near).slice(0,80))+'</span>'
          +'<span class="ref-dlg-n">'+(pg?'page '+esc(pg):'')+'</span>';
        [['Go to','Go to this bookmark',function(){shut();lbBmGo(b.name);}],
         ['Rename','Another name for it; links to it follow',function(){
           var nm=row.querySelector('.ref-dlg-n'),inp=document.createElement('input');
           if(row.querySelector('input')) return;
           inp.type='text';inp.className='ref-dlg-q';inp.value=b.name;
           inp.setAttribute('aria-label','Another name for '+b.name);
           inp.setAttribute('spellcheck','false');
           nm.textContent='';nm.appendChild(inp);inp.focus();inp.select();
           function take(){
             var n=lbBmName(inp.value);
             if(n&&n!==b.name) lbBmRename(b.name,n);
             draw();
           }
           inp.addEventListener('keydown',function(e){
             if(e.key==='Enter'){e.preventDefault();e.stopPropagation();take();}
             else if(e.key==='Escape'){e.preventDefault();e.stopPropagation();draw();}
           });
           inp.addEventListener('blur',function(){
             setTimeout(function(){if(inp.isConnected) take();},0);});
         }],
         ['Delete','Take the bookmark off; its words stay',function(){
           lbBmDel(b.name);draw();}]].forEach(function(x){
          var bt=document.createElement('button');bt.type='button';bt.className='dbtn';
          bt.textContent=x[0];bt.title=x[1];
          bt.addEventListener('click',function(e){e.stopPropagation();x[2]();});
          row.appendChild(bt);
        });
        row.addEventListener('dblclick',function(){shut();lbBmGo(b.name);});
        list.appendChild(row);
      });
    }
    draw();
    overlayMount(null,d);
    q.focus();q.select();
  }
  /* ---- Find & replace › GO to -------------------------------------------------- */
  function lbGotoDraw(){
    var host=$('#find-go');
    if(!host) return;
    host.textContent='';
    var q=document.createElement('input');
    q.type='text';q.className='find-in';q.id='find-go-q';q.autocomplete='off';
    q.placeholder='A page number, or part of a name';
    q.setAttribute('aria-label','Go to');q.setAttribute('spellcheck','false');
    var list=document.createElement('div');list.className='find-list lb-goto';
    host.appendChild(q);host.appendChild(list);
    var bms=lbBmList(),heads=lbHeadings().filter(function(h){return h.t;});
    function row(icon,name,words,pg,fn){
      var b=document.createElement('button');b.type='button';b.className='lb-goto-r';
      b.innerHTML='<span class="lb-goto-ic">'+icon+'</span><span class="lb-goto-n">'
        +esc(name)+'</span><span class="lb-goto-w">'+esc(words)+'</span>'
        +'<span class="lb-goto-p">'+(pg?'page '+esc(pg):'')+'</span>';
      b.addEventListener('click',fn);
      list.appendChild(b);
    }
    function draw(){
      list.textContent='';
      var v=q.value.trim().toLowerCase(),pg=lbPageByNo(v.replace(/^page\s+/,''));
      if(pg>=0) row(bic('pagep'),'Page '+lbPageNoOf(pg).text,'','',function(){
        lbGotoPage(pg);});
      var bs=bms.filter(function(b){return (b.name+' '+b.words).toLowerCase().indexOf(v)>=0;}),
        hs=heads.filter(function(h){return h.t.toLowerCase().indexOf(v)>=0;});
      if(bs.length) menuHead(list,'bookmarks');
      bs.forEach(function(b){
        row(bic('bookmark'),b.name,(b.words||b.near).slice(0,60),
          lbPlacePage(b.key,b.pi),function(){lbBmGo(b.name);});});
      if(hs.length) menuHead(list,'headings');
      hs.forEach(function(h){
        row(bic('styles'),(h.st==='h2'?' ':h.st==='h3'?'  ':'')+h.t,'',
          lbPlacePage(h.key,h.i),function(){lbGoPara(h.i,h.key);});});
      if(!list.firstChild){
        var n=document.createElement('p');n.className='ref-dlg-none';
        n.textContent=v?'Nothing here is called that.'
          :'Bookmarks (Insert › Bookmark) and headings are listed here.';
        list.appendChild(n);
      }
    }
    q.addEventListener('input',draw);
    q.addEventListener('keydown',function(e){
      e.stopPropagation();
      if(e.key==='Enter'){
        e.preventDefault();
        var first=list.querySelector('.lb-goto-r');
        if(first) first.click();
      } else if(e.key==='Escape'){
        e.preventDefault();
        var x=$('#find-close');if(x) x.click();
      }
    });
    draw();
    q.focus();
  }
  function lbGotoPage(i){
    if(!lbEnterSection(lbKey(pres.slides[i]))) return;
    flushTextEdits();
    go(i);
    /* the caret in the first words of the page */
    var tx=lbTx(),pp=tx&&lbParaPages(tx);
    if(!pp) return;
    for(var k=0;k<pp.length;k++)
      if(pp[k]>=i){lbCaretTo(k,0);break;}
    var el=stage.querySelector('.slide.sv-live');
    if(el){
      if(typeof svIgnoreUntil==='number') svIgnoreUntil=performance.now()+250;
      stage.scrollTop+=el.getBoundingClientRect().top-stage.getBoundingClientRect().top-12;
    }
  }
  /* ---- a PDF's and an HTML page's links: every place in the text a link
     goes to has an id on the page it is on, and every link an address */
  function lbLinksOut(page,s){
    var body=page.querySelector('.lb-body');
    if(!body) return;
    if(s&&s.sid) page.id='jvp-'+s.sid;
    var as=$$('a[data-to],a[data-sid]',body),
      ts=$$('span[data-bm],p[data-lbl]',body);
    if(!as.length&&!ts.length) return;
    var r=body.getBoundingClientRect();
    ts.forEach(function(e){
      var q=e.getBoundingClientRect(),m=(q.top+Math.min(q.bottom,q.top+12))/2;
      if(m<r.top||m>=r.bottom) return;
      var ids=e.tagName==='P'
        ?refNames(e.getAttribute('data-lbl')).map(function(n){return 'jvh-'+n;})
        :['jvb-'+e.getAttribute('data-bm')];
      ids.forEach(function(id,i){
        if(document.getElementById(id)) return;
        if(!i&&!e.id){e.id=id;return;}
        var x=document.createElement('span');x.id=id;e.insertBefore(x,e.firstChild);
      });
    });
    as.forEach(function(a){
      var to=lbToOk(a.getAttribute('data-to')),sid=a.getAttribute('data-sid');
      a.setAttribute('href',to?(to.charAt(0)==='b'?'#jvb-':'#jvh-')+to.slice(2):'#jvp-'+sid);
    });
  }
  /* ---- .docx ------------------------------------------------------------------- */
  /* out: how many parts each bookmark's words are in, through the document;
     the first begins it, the last ends it */
  function lbBmDxCount(ps){
    var n={};
    ps.forEach(function(p){
      String(p.h||'').replace(/<span\b[^>]*\bdata-bm="([^"]+)"/g,function(m,k){
        n[k]=(n[k]||0)+1;return m;});});
    return {left:n,id:{},next:2000,heads:{}};
  }
  function lbBmDxStart(cx,name){
    var B=cx.bm;
    if(!B) return '';
    if(B.id[name]!=null) return '';
    B.id[name]=B.next++;
    return '<w:bookmarkStart w:id="'+B.id[name]+'" w:name="'+dxEsc(name)+'"/>';
  }
  /* one whose last words were not written (a contents line is written from
     its page): ended at the document's end */
  function lbBmDxRest(cx){
    var B=cx.bm;
    return Object.keys(B.id).filter(function(n){return B.left[n]>0;})
      .map(function(n){return '<w:bookmarkEnd w:id="'+B.id[n]+'"/>';}).join('');
  }
  function lbBmDxEnd(cx,name){
    var B=cx.bm;
    if(!B||B.id[name]==null) return '';
    B.left[name]=(B.left[name]||1)-1;
    return B.left[name]>0?'':'<w:bookmarkEnd w:id="'+B.id[name]+'"/>';
  }
  /* a heading's label as a name of Word's, hidden as its own are */
  function lbBmDxHead(label){
    return '_Jv_'+String(label).replace(/[^A-Za-z0-9_]/g,'_').slice(0,32);
  }
  /* the headings the links of the document go to */
  function lbBmDxHeads(ps){
    var n={};
    ps.forEach(function(p){
      String(p.h||'').replace(/\bdata-to="h:([^"]+)"/g,function(m,k){n[k]=1;return m;});});
    return n;
  }
  function lbBmDxAnchor(to){
    return to.charAt(0)==='b'?to.slice(2):lbBmDxHead(to.slice(2));
  }
  /* in: `\u0002B+Name\u0002` and `\u0002B-Name\u0002` in the words (57s) are
     a bookmark's ends; `env` {open} carries one over from paragraph to
     paragraph, {hid} what the links go to of Word's hidden ones */
  function lbBmFromMarks(ps,env){
    var want=env.want||{};
    ps.forEach(function(p){
      if(String(p.h).indexOf('\u0002')<0&&!env.open.length) return;
      var t=document.createElement('template');t.innerHTML=p.h;
      var w=document.createTreeWalker(t.content,NodeFilter.SHOW_TEXT),list=[],n;
      while((n=w.nextNode())) list.push(n);
      list.forEach(function(tn){
        var parts=tn.nodeValue.split('\u0002'),f=document.createDocumentFragment();
        parts.forEach(function(x,i){
          if(i%2===0){
            if(!x) return;
            var node=document.createTextNode(x);
            env.open.forEach(function(b){
              var sp=document.createElement('span');sp.setAttribute('data-bm',b.name);
              sp.appendChild(node);node=sp;b.said=1;});
            f.appendChild(node);
            return;
          }
          var name=x.slice(2);
          if(x.charAt(1)==='+'){
            /* one of Word's own (_Toc, _Ref), on a heading a link goes to */
            if(name.charAt(0)==='_'){
              if(want[name]&&!env.hid[name]) env.hid[name]={p:p};
              return;
            }
            var ok=lbBmName(name);
            if(ok&&!env.seen[ok]){
              env.seen[ok]=1;env.map[name]=ok;
              env.open.push({raw:name,name:ok,said:0});
            }
          } else {
            env.open=env.open.filter(function(b){
              if(b.raw!==name) return true;
              if(!b.said){
                var e=document.createElement('span');e.setAttribute('data-bm',b.name);
                f.appendChild(e);
              }
              return false;
            });
          }
        });
        tn.parentNode.replaceChild(f,tn);
      });
      p.h=t.innerHTML;
    });
  }
  /* ...and the links: to a bookmark, or to the heading one of Word's hidden
     ones is on, which is given a label to be found by */
  function lbBmLinksIn(secs,env){
    var taken={};
    secs.forEach(function(s){s.ps.forEach(function(p){
      refNames(p.lbl).forEach(function(n){taken[n]=1;});});});
    Object.keys(env.hid).forEach(function(n){
      var p=env.hid[n].p;
      if(!/^h[123]$/.test(p.st||'')) return;
      if(!p.lbl){
        p.lbl=refUnique(refSlug('sec:',[paraPlain(p.h)]),taken);taken[p.lbl]=1;}
      env.map[n]='h:'+refNames(p.lbl)[0];
    });
    secs.forEach(function(s){s.ps.forEach(function(p){
      if(String(p.h).indexOf('data-wa="')<0) return;
      var t=document.createElement('template');t.innerHTML=p.h;
      $$('a[data-wa]',t.content).forEach(function(a){
        var n=env.map[a.getAttribute('data-wa')],
          to=n?lbToOk(n.slice(0,2)==='h:'?n:'b:'+n):'';
        a.removeAttribute('data-wa');
        if(to){
          a.setAttribute('data-to',to);
          /* a contents line here is its words, linked, and its page */
          var tw=String(a.textContent||''),tb=tw.lastIndexOf('\t');
          if(tb>0&&/^toc[123]$/.test(p.st||'')){
            a.textContent=tw.slice(0,tb).trim();
            a.parentNode.insertBefore(document.createTextNode(tw.slice(tb+1).trim()),
              a.nextSibling);
          }
          return;
        }
        while(a.firstChild) a.parentNode.insertBefore(a.firstChild,a);
        a.remove();
      });
      p.h=t.innerHTML;
    });});
  }
  function lbBmBoot(){
    var b=$('#lb-bm');
    if(b){
      b.addEventListener('mousedown',function(e){e.preventDefault();});
      b.addEventListener('click',function(e){e.stopPropagation();lbBmDlg();});
    }
    lbBmShow(lsGet(LB_BMSHOW)==='on');
    /* Ctrl and a click follows a link, as in Word */
    document.addEventListener('click',function(e){
      if(!isLogbook()||mode!=='edit'||!(e.ctrlKey||e.metaKey)) return;
      var a=e.target.closest&&e.target.closest('.lb-tx a');
      if(!a||!stage.contains(a)) return;
      e.preventDefault();e.stopPropagation();
      lbFollow(a);
    },true);
    /* Ctrl+G in the text is Word's Go to */
    document.addEventListener('keydown',function(e){
      if(!(e.ctrlKey||e.metaKey)||e.shiftKey||e.altKey||(e.key!=='g'&&e.key!=='G')) return;
      if(!isLogbook()||!lbEditor()) return;
      e.preventDefault();e.stopPropagation();
      if(window.SemDeckFind) window.SemDeckFind();
      var g=$('#find-m-go');if(g) g.click();
    },true);
  }
