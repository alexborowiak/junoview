/* 15-annotations.js: what can sit on a slide: text, shapes, frames, flip books, styles and tokens.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Spotlight: blow one item up, mid-talk ----
     A click on the slide already advances the build, so a plain click
     cannot also mean spotlight. A normal click still advances; Alt+click
     (or a click on the magnifier shown when hovering an item) spotlights.
     Z zooms whatever the pointer is over, for use from a lectern. It is a
     FLIP: the item is cloned, the clone is placed exactly over the
     original and then transformed to the centre, so it grows out of where
     it was and the original never moves. */
  var spotEl=null,spotHover=null;
  document.addEventListener('mousemove',function(e){
    if(mode!=='view'||deckEl.hidden) return;
    spotHover={clientX:e.clientX,clientY:e.clientY};
  });
  /* Z: what is under the pointer as the key goes down, so a slide that
     came in under a still pointer counts too */
  function spotUnder(){
    if(!spotHover) return null;
    return spotTarget({clientX:spotHover.clientX,clientY:spotHover.clientY,
      target:document.elementFromPoint(spotHover.clientX,spotHover.clientY)});
  }
  function closeSpot(){
    if(!spotEl) return;
    var el=spotEl;spotEl=null;
    el.classList.remove('on');
    setTimeout(function(){if(el.parentNode) el.remove();},220);
    document.body.classList.remove('jv-spot');
  }
  /* Pictures that zoom together. An item with a.sync brings up every item
     on the slide with the same number: they appear side by side in one
     spotlight, each as big as its share of the row allows. */
  function syncMates(item){
    var s=pres.slides[cur]; if(!s||!item||!item.getAttribute) return [item];
    var raw=item.getAttribute('data-idx');
    var a=(s.annots||[])[+raw];
    if(!a||a.sync==null||raw==='t'||raw==='s') return [item];
    var layer=item.parentNode,out=[];
    if(!layer) return [item];
    $$('.an-item[data-idx]',layer).forEach(function(el){
      var x=(s.annots||[])[+el.getAttribute('data-idx')];
      if(x&&x.sync===a.sync&&!el.classList.contains('an-prebuild'))
        out.push(el);
    });
    return out.length>1?out:[item];
  }
  function spotClone(item){
    var clone=item.cloneNode(true);
    ['.an-resize','.an-rotate','.an-rotz','.an-adj','.an-buildno','.an-endpt',
     '.an-cellbtn','.cellparts','.an-marquee']
      .forEach(function(sel){
        Array.prototype.slice.call(clone.querySelectorAll(sel))
          .forEach(function(n){n.remove();});
      });
    clone.classList.remove('sel','grpsel','an-prebuild','an-ingrp');
    clone.style.position='absolute';
    clone.style.left='0';clone.style.top='0';
    clone.style.width='100%';clone.style.height='100%';
    clone.style.margin='0';
    return clone;
  }
  function spotlightMany(items){
    closeSpot();
    var rects=items.map(function(it){return it.getBoundingClientRect();});
    if(rects.some(function(r){return !r.width||!r.height;})) return;
    var wrap=document.createElement('div');
    wrap.className='jv-spot-wrap';
    var n=items.length,pad=0.86,gap=18;
    var share=(innerWidth*pad-gap*(n-1))/n;
    /* one scale for all, so two pictures of the same size stay the same
       size beside each other */
    var k=Infinity;
    rects.forEach(function(r){
      k=Math.min(k,share/r.width,innerHeight*pad/r.height);});
    k=Math.max(1,k);
    var total=0;
    rects.forEach(function(r){total+=r.width*k;});
    total+=gap*(n-1);
    var x0=innerWidth/2-total/2,inners=[];
    items.forEach(function(it,j){
      var r=rects[j];
      var inner=document.createElement('div');
      inner.className='jv-spot-inner';
      inner.style.left=r.left+'px';inner.style.top=r.top+'px';
      inner.style.width=r.width+'px';inner.style.height=r.height+'px';
      var clone=spotClone(it);
      inner.appendChild(clone);
      wrap.appendChild(inner);
      var tw=r.width*k;
      var cx=(x0+tw/2)-(r.left+r.width/2);
      var cy=innerHeight/2-(r.top+r.height/2);
      x0+=tw+gap;
      inners.push({el:inner,cx:cx,cy:cy,of:it,clone:clone});
    });
    var x=document.createElement('button');
    x.className='dbtn jv-spot-x';
    x.innerHTML=bic('exit')+' Close';x.title='Esc';
    x.addEventListener('click',function(e){e.stopPropagation();closeSpot();});
    wrap.appendChild(x);
    wrap.addEventListener('click',function(e){e.stopPropagation();closeSpot();});
    document.body.appendChild(wrap);
    /* a drawing goes on moving, and its sliders work */
    inners.forEach(function(q){
      flmTwin(q.of,q.clone);sldTwin(q.of,q.clone);});
    document.body.classList.add('jv-spot');
    spotEl=wrap;
    requestAnimationFrame(function(){
      inners.forEach(function(q){
        q.el.style.transform='translate('+q.cx+'px,'+q.cy+'px) scale('
          +k.toFixed(3)+')';});
      wrap.classList.add('on');
    });
  }
  function spotlight(item){
    if(!item||mode!=='view') return;
    var mates=syncMates(item);
    if(mates.length>1){spotlightMany(mates);return;}
    closeSpot();
    var r=item.getBoundingClientRect();
    if(!r.width||!r.height) return;
    var wrap=document.createElement('div');
    wrap.className='jv-spot-wrap';
    var inner=document.createElement('div');
    inner.className='jv-spot-inner';
    /* start exactly over the original, in viewport coordinates */
    inner.style.left=r.left+'px';
    inner.style.top=r.top+'px';
    inner.style.width=r.width+'px';
    inner.style.height=r.height+'px';
    var clone=item.cloneNode(true);
    /* the clone is a picture, not a control: strip the editing chrome and
       anything that could take a click */
    /* the old drag handle is deliberately not in this list: nothing has
       built one since items began dragging from their own body, and a
       test pins that it never returns */
    ['.an-resize','.an-rotate','.an-rotz','.an-adj','.an-buildno','.an-endpt',
     '.an-cellbtn','.cellparts','.an-marquee']
      .forEach(function(sel){
        Array.prototype.slice.call(clone.querySelectorAll(sel))
          .forEach(function(n){n.remove();});
      });
    clone.classList.remove('sel','grpsel','an-prebuild','an-ingrp');
    clone.style.position='absolute';
    clone.style.left='0';clone.style.top='0';
    clone.style.width='100%';clone.style.height='100%';
    clone.style.margin='0';
    inner.appendChild(clone);
    wrap.appendChild(inner);
    /* the way out has to be visible or it does not exist */
    var x=document.createElement('button');
    x.className='dbtn jv-spot-x';
    x.innerHTML=bic('exit')+' Close';x.title='Esc';
    x.addEventListener('click',function(e){
      e.stopPropagation();closeSpot();});
    wrap.appendChild(x);
    wrap.addEventListener('click',function(e){
      e.stopPropagation();closeSpot();});
    document.body.appendChild(wrap);
    if(typeof flmTwin==='function') flmTwin(item,clone);
    if(typeof sldTwin==='function') sldTwin(item,clone);
    document.body.classList.add('jv-spot');
    spotEl=wrap;
    /* now FLIP it to the middle, as big as it can be without distorting */
    var pad=0.86;
    var k=Math.min(innerWidth*pad/r.width,innerHeight*pad/r.height);
    /* never shrink something that is already big; a spotlight that makes
       the figure smaller is a bug wearing a feature's clothes */
    k=Math.max(1,k);
    var cx=innerWidth/2-(r.left+r.width/2);
    var cy=innerHeight/2-(r.top+r.height/2);
    requestAnimationFrame(function(){
      inner.style.transform='translate('+cx+'px,'+cy+'px) scale('
        +k.toFixed(3)+')';
      wrap.classList.add('on');
    });
  }
  /* what, under this pointer, is worth blowing up? */
  function spotTarget(ev){
    var t=ev.target;
    if(!t||!t.closest) return null;
    var hit=t.closest('.an-item,.card,.figframe');
    if(hit||!t.closest('.slide')) return hit;
    /* in the show a press goes through a slide's objects, to advance: the
       one on top at that place is found by where it is */
    return $$('.an-item[data-idx]',t.closest('.slide')).filter(function(el){
      var r=el.getBoundingClientRect();
      return !el.classList.contains('an-prebuild')
        &&ev.clientX>=r.left&&ev.clientX<=r.right
        &&ev.clientY>=r.top&&ev.clientY<=r.bottom;}).pop()||null;
  }
  function traceStep(st,k,g,multi,isHidden,spec,doRebuild){
    var box=document.createElement('div');
    box.className='vo-step'+(isHidden?' hidden':'');
    box.setAttribute('data-ns',st.ns);
    box.setAttribute('data-ck',(st.codeKinds&&st.codeKinds[0])||'code');
    box.setAttribute('data-ot',stepOt(st));
    var h=document.createElement('button');h.className='vo-step-h';
    h.title='Expand this cell';
    var n=document.createElement('span');n.className='vo-num';
    n.textContent=(k+1);
    if(multi){n.style.background=g.color+'26';n.style.color=g.color;}
    h.appendChild(n);
    var bd=document.createElement('span');
    var cks=st.codeKinds||(st.codeKind?[st.codeKind]:['code']);
    var codey=st.kind!=='figure'&&st.kind!=='diagnostic'
      &&!(cks.length===1&&cks[0]==='code');
    bd.className='chain-badge '+(codey?('ckmain-'+cks[0]):'');
    bd.textContent=codey?cks.slice(0,3).join(', '):st.kind;
    h.appendChild(bd);
    var bt=document.createElement('span');bt.className='vo-step-t';
    bt.textContent=st.title;h.appendChild(bt);
    if(multiNb()) h.appendChild(nbChip('spane-nb',st.nb));
    /* eyeball: hide this step while presenting (persists per slide) */
    var eye=document.createElement('span');
    eye.className='vo-eye'+(isHidden?' off':'');
    eye.innerHTML=bic('eye');
    eye.title=isHidden?'Show this step again':'Hide this step';
    eye.addEventListener('click',function(e){
      e.stopPropagation();spec.toggle(st.ns);doRebuild();});
    h.appendChild(eye);
    var fb=document.createElement('span');fb.className='vo-full';
    fb.innerHTML=bic('expand');fb.title='View this cell full screen';
    fb.addEventListener('click',function(e){
      e.stopPropagation();openVFull(st);});
    h.appendChild(fb);
    var ch=document.createElement('span');ch.className='vo-chev';
    ch.innerHTML='&#8250;';
    h.appendChild(ch);
    var body=document.createElement('div');body.className='vo-step-b';
    h.addEventListener('click',function(){
      var open=box.classList.toggle('open');
      if(open&&!body.firstChild){
        var c=cloneCode(st.ns);
        if(c) body.appendChild(c);
        else{
          var no=document.createElement('p');no.className='vstep-none';
          no.textContent='(no code on this card)';
          body.appendChild(no);
        }
        typeset(body);
      }
    });
    box.appendChild(h);box.appendChild(body);
    return box;
  }
  /* ---- Repository files in the code trail ----
     The trail uses the same lineage as the plot trace tab, so it takes the
     same repository files the cells bring in, asked of app.js once for
     both (SemApp.repoTrace, kept 30 s). Each file is a step of its own,
     ahead of the cell that brings it in, and its code shows under its line
     numbers when opened. With no repository open the trail says which
     imports could be followed, as the trace tab does. */
  function traceRepoStep(f,label){
    var A=window.SemApp;
    var box=document.createElement('div');box.className='vo-step vo-repo';
    box.setAttribute('data-ck','code');box.setAttribute('data-repo',f.path);
    var h=document.createElement('button');h.className='vo-step-h';
    h.title='Show the code this trail uses from '+f.path;
    var n=document.createElement('span');n.className='vo-num';
    h.appendChild(n);
    var bd=document.createElement('span');bd.className='chain-badge';
    bd.textContent='repository file';h.appendChild(bd);
    var bt=document.createElement('span');bt.className='vo-step-t';
    bt.textContent=f.path;h.appendChild(bt);
    var ch=document.createElement('span');ch.className='vo-chev';
    ch.innerHTML='&#8250;';h.appendChild(ch);
    var body=document.createElement('div');body.className='vo-step-b';
    h.addEventListener('click',function(){
      var open=box.classList.toggle('open');
      if(open&&!body.firstChild&&A&&A.rtCard){
        var c=A.rtCard(f,0,label);
        var via=c.querySelector('.repo-card-via'),inner=$('.codeinner',c);
        if(via) body.appendChild(via);
        if(inner) body.appendChild(inner);
      }
    });
    box.appendChild(h);box.appendChild(body);
    return box;
  }
  /* `mk(st)` draws a cell's step as traceNode draws the others: a cell
     whose %run brings in what the lineage reads is outside the lineage
     the notebook's chains drew (they never saw the names bound), and
     joins the trail here, ahead of the first step that reads them */
  function traceRepoTrail(col,g,mk){
    var A=window.SemApp;
    if(!A||!A.repoTrace||!g||!g.it) return;
    var ids=[];
    g.steps.forEach(function(s){
      if(s.card&&ids.indexOf(s.card)<0) ids.push(s.card);});
    A.repoTrace(g.it.nb,ids).then(function(o){
      if(!col.isConnected) return;
      var res=o.res||{},files=res.files||[];
      var note=function(text,bad){
        var p=document.createElement('p');
        p.className='vo-repo-note'+(bad?' vo-repo-bad':'');
        p.textContent=text;
        var hd=col.querySelector('.vo-col-h'),last=null;
        $$('.vo-repo-note',col).forEach(function(x){last=x;});
        col.insertBefore(p,last?last.nextSibling
          :(hd?hd.nextSibling:col.firstChild));
      };
      if(!res.repo){
        var say=A.rtHintText?A.rtHintText(o,'this code trail'):'';
        if(say) note(say);
        return;
      }
      /* what could not be followed, as the plot trace says it */
      (res.problems||[]).forEach(function(t){note(t,true);});
      var steps=$$('.vo-step',col),head=steps[0]||null,byCard={};
      g.steps.forEach(function(s){
        var box=steps.filter(function(x){
          return x.getAttribute('data-ns')===s.ns;})[0];
        if(box&&s.card) byCard[s.card]=box;
      });
      var readers=res.readers||{};
      var pos=A.rtNotebookOrder?A.rtNotebookOrder(g.it.nb):{};
      (res.runs||[]).forEach(function(id){
        if(byCard[id]||!mk) return;
        var st=itemByCard(g.it.nb,id);
        if(!st) return;
        /* in the notebook's order, as the plot trace has it: ahead of the
           first step whose cell comes after it -- else of the first that
           reads what it brings in */
        var at=null;
        if(pos[id]!==undefined) g.steps.forEach(function(s){
          if(!at&&byCard[s.card]&&pos[s.card]>pos[id]) at=byCard[s.card];});
        at=at||(readers[id]||[]).map(function(c){return byCard[c];})
          .filter(Boolean)[0]||head;
        var box=mk(st);
        if(at) at.parentNode.insertBefore(box,at); else col.appendChild(box);
        byCard[id]=box;
        if(at===head) head=box;
      });
      if(!files.length&&!(res.runs||[]).length) return;
      var label=A.rtRepoName(o);
      /* in the order they run: each ahead of the step that brings it in,
         or, when that step is not in this trail, ahead of every step */
      files.forEach(function(f){
        var at=byCard[f.before]||head;
        var box=traceRepoStep(f,label);
        /* several before one step keep their own order */
        if(at) at.parentNode.insertBefore(box,at); else col.appendChild(box);
      });
      /* the steps are numbered in the order they now run */
      $$('.vo-step .vo-num',col).forEach(function(n,i){
        n.textContent=String(i+1);});
      /* and the trail's own Code types filter reaches the steps added */
      var vt=col.closest?col.closest('.vtrace'):null;
      if(vt) applyTraceFilter(vt);
    },function(){});
  }
  function setAllSteps(v,open){
    $$('.vo-step',v).forEach(function(box){
      if(open===box.classList.contains('open')) return;
      if(open) box.querySelector('.vo-step-h').click();
      else box.classList.remove('open');
    });
  }
  /* the code trail's own Code-types / Output-types filters (mirror the docs
     ones): each hides trace steps by their primary code kind / output kind */
  var traceCkHidden={},traceOtHidden={};
  function stepOt(st){
    var kd=st.kind;
    if(kd==='text'||kd==='metric') return 'print';
    if(kd==='dataset') return 'dataset';
    if(kd==='error') return 'error';
    return '';   /* figures / code / notes are not an output kind */
  }
  function applyTraceFilter(v){
    $$('.vo-step',v).forEach(function(st){
      var ck=st.getAttribute('data-ck')||'code',ot=st.getAttribute('data-ot');
      st.classList.toggle('vo-filtered',
        !!traceCkHidden[ck]||(!!ot&&!!traceOtHidden[ot]));
    });
  }
  /* Every code-trail filter menu ever made, so a click that closes an open
     one searches this list rather than querying the whole page. Held
     weakly: a menu whose view was thrown away goes with it, and one built
     before its view was on the page is still found once it is there. */
  var voMenus=[];
  function voMenuKeep(m){
    voMenus.push(typeof WeakRef==='function'?new WeakRef(m):{deref:function(){return m;}});
  }
  function voMenusLive(){
    var out=[];
    voMenus=voMenus.filter(function(r){
      var m=r.deref(); if(!m) return false;
      if(m.isConnected) out.push(m);
      return true;
    });
    return out;
  }
  function traceFilterDropdown(kind,present,state,v){
    var wrap=document.createElement('span');wrap.className='vo-fdrop';
    var btn=document.createElement('button');
    btn.className='vo-fbtn'+(Object.keys(state).length?' on':'');
    btn.textContent=(kind==='code'?'Code types':'Output types')+' ▾';
    var menu=document.createElement('div');menu.className='vo-fmenu';
    menu.hidden=true;
    voMenuKeep(menu);   /* the outside-click closer's list (voMenusLive) */
    present.forEach(function(t){
      var row=document.createElement('label');row.className='ckf-row';
      var cb=document.createElement('input');cb.type='checkbox';
      cb.checked=!state[t];
      cb.addEventListener('change',function(){
        if(cb.checked) delete state[t]; else state[t]=1;
        btn.classList.toggle('on',Object.keys(state).length>0);
        applyTraceFilter(v);});
      var sw=document.createElement('span');
      sw.className='ckf-dot '+(kind==='code'?'ckmain-'+t:'ot-sw-'+t);
      var tx=document.createElement('span');tx.textContent=t;
      row.appendChild(cb);row.appendChild(sw);row.appendChild(tx);
      menu.appendChild(row);});
    btn.addEventListener('click',function(e){
      e.stopPropagation();menu.hidden=!menu.hidden;});
    wrap.appendChild(btn);wrap.appendChild(menu);
    return wrap;
  }
  function traceNode(spec,rebuild){
    var groups=spec.groups||[];
    var hidden=hiddenSet({hidden:spec.list()});
    /* count distinct hidden cells (a shared upstream cell can appear in
       several plot columns but is one step to the user) */
    var counted={},nHidden=0;
    groups.forEach(function(g){g.steps.forEach(function(st){
      if(hidden[refCell(st.ns)]&&!counted[st.ns]){counted[st.ns]=1;nHidden++;}});});
    var showHidden=spec.showHiddenRef.v;
    /* the visible groups drive both the plot strip and the columns, so
       they always line up even when a whole plot's trace is hidden */
    var visGroups=groups.map(function(g){
      return {g:g,vis:g.steps.filter(function(st){
        return showHidden||!hidden[refCell(st.ns)];})};
    }).filter(function(x){return x.vis.length;});
    var multi=visGroups.length>1;
    if(traceSel>=visGroups.length) traceSel=0;
    var v=document.createElement('div');v.className='vtrace';
    var doRebuild=function(){rebuild(v);};
    var tl=document.createElement('div');tl.className='vo-title';
    /* the same lineage two ways: a readable list of Cells, or the
       expandable dependency Tree (the docs tree, reused) */
    var isTree=(traceView==='tree');
    [[bic('menu')+' Cells','cells',
      'The trace as a list of cells'],
     [bic('tree')+' Tree','tree','The trace as a tree, one column for each '
       +'step']].forEach(function(bv){
      var b=document.createElement('button');
      b.className='vo-xall'+((traceView===bv[1])?' on':'');
      b.innerHTML=bv[0];b.title=bv[2];
      b.addEventListener('click',function(){
        if(traceView!==bv[1]){traceView=bv[1];doRebuild();}});
      tl.appendChild(b);
    });
    var xa=document.createElement('button');xa.className='vo-xall';
    xa.textContent='Expand all';
    xa.title='Show the code of every step';
    xa.addEventListener('click',function(){setAllSteps(v,true);});
    var ca=document.createElement('button');ca.className='vo-xall';
    ca.textContent='Collapse all';
    ca.title='Fold every step';
    ca.addEventListener('click',function(){setAllSteps(v,false);});
    if(!isTree){tl.appendChild(xa);tl.appendChild(ca);}
    if(!isTree&&nHidden){
      var sh=document.createElement('button');
      sh.className='vo-xall'+(showHidden?' on':'');
      sh.textContent=showHidden?'Hide hidden'
        :('Show hidden ('+nHidden+')');
      sh.title=showHidden?'Hide those steps again'
        :'Show the steps you hid';
      sh.addEventListener('click',function(){
        spec.showHiddenRef.v=!spec.showHiddenRef.v;doRebuild();});
      tl.appendChild(sh);
    }
    /* the trail's own Code-types / Output-types filters (present kinds only) */
    var ckSet={},otSet={};
    groups.forEach(function(g){g.steps.forEach(function(st){
      ckSet[(st.codeKinds&&st.codeKinds[0])||'code']=1;
      var ot=stepOt(st); if(ot) otSet[ot]=1;});});
    var ckList=Object.keys(ckSet),otList=Object.keys(otSet);
    if(!isTree&&ckList.length)
      tl.appendChild(traceFilterDropdown('code',ckList,traceCkHidden,v));
    if(!isTree&&otList.length)
      tl.appendChild(traceFilterDropdown('output',otList,traceOtHidden,v));
    v.appendChild(tl);
    /* several plots: the thumbnails PICK whose trace shows (one at a
       time), instead of every trace rendering side by side */
    if(multi){
      var strip=document.createElement('div');strip.className='vo-plots';
      visGroups.forEach(function(x,i){
        var th=plotThumb(x.g,i===traceSel);
        th.classList.add('vo-thumb-btn');
        if(i===traceSel) th.classList.add('sel');
        th.title='Show the code trail for “'+x.g.it.title+'”';
        th.addEventListener('click',function(){
          if(traceSel!==i){traceSel=i;doRebuild();}});
        strip.appendChild(th);
      });
      v.appendChild(strip);
    }
    if(isTree){
      var tg=visGroups[traceSel];
      if(tg) v.appendChild(traceTreeNode(tg.g));
      applyTraceFilter(v);
      return v;
    }
    var cols=document.createElement('div');cols.className='vo-groups';
    [visGroups[traceSel]].filter(Boolean).forEach(function(x){
      var g=x.g,vis=x.vis;
      var col=document.createElement('div');col.className='vo-col';
      if(multi){
        col.style.borderColor=g.color;
        col.style.boxShadow='0 0 16px '+g.color+'44';
      }
      var h=document.createElement('div');h.className='vo-col-h';
      if(multi) h.style.color=g.color;
      var hs=document.createElement('span');
      hs.textContent=g.it.title;h.appendChild(hs);
      col.appendChild(h);
      /* partition the steps under their notebook section (## heading) and
         subsection (### heading). Each section is a collapsible + hideable
         block, mirroring the docs — its steps live in a .vo-sec-body. */
      var lastSec=null,lastSub=null,secBody=col,secNs=[],secHdr=null;
      function wireSecEye(){
        if(!secHdr) return;
        var nss=secNs.slice();
        secHdr.querySelector('.vo-sec-eye').addEventListener('click',
          function(e){
            e.stopPropagation();
            var hid=hiddenSet({hidden:spec.list()});
            var anyVis=nss.some(function(c){return !hid[c];});
            nss.forEach(function(c){
              if(anyVis?!hid[c]:hid[c]) spec.toggle(c);});
            doRebuild();
          });
      }
      vis.forEach(function(st,k){
        /* partition by section ID, not title — two "### Summary" sections
           under different chapters must not merge into one block */
        var sec=st.section||st.sectitle||'',sub=st.subsection||'';
        if(sec!==lastSec){
          wireSecEye();                       /* finish the previous section */
          secNs=[];secHdr=null;
          if(sec){
            var sd=document.createElement('div');sd.className='vo-sec';
            var chev=document.createElement('span');
            chev.className='vo-sec-chev';chev.innerHTML='&#9662;';
            var lab=document.createElement('span');
            lab.className='vo-sec-lab';
            lab.textContent=(st.secnum?st.secnum+' ':'')
              +(st.sectitle||sec);
            var eye=document.createElement('span');
            eye.className='vo-sec-eye';eye.innerHTML=bic('eye');
            eye.title='Hide or show this whole section';
            sd.appendChild(chev);sd.appendChild(lab);sd.appendChild(eye);
            col.appendChild(sd);
            secBody=document.createElement('div');
            secBody.className='vo-sec-body';col.appendChild(secBody);
            secHdr=sd;
            /* capture sd + secBody per-section (both are function-scoped vars
               reused across steps) so each chevron folds its own body */
            (function(hdr,bdy){
              var fold=function(){
                var c=hdr.classList.toggle('collapsed');
                bdy.classList.toggle('vo-sec-fold',c);};
              chev.addEventListener('click',function(e){
                e.stopPropagation();fold();});
              lab.addEventListener('click',fold);
            })(sd,secBody);
          } else {
            secBody=col;   /* steps with no section go straight in the column */
          }
          lastSec=sec;lastSub=null;
        }
        if(sub!==lastSub){
          if(sub){
            var sbh=document.createElement('div');sbh.className='vo-subsec';
            sbh.textContent=sub;secBody.appendChild(sbh);
          }
          lastSub=sub;
        }
        secNs.push(refCell(st.ns));
        secBody.appendChild(
          traceStep(st,k,g,multi,!!hidden[refCell(st.ns)],spec,doRebuild));
      });
      wireSecEye();                            /* finish the final section */
      cols.appendChild(col);
      traceRepoTrail(col,g,function(st){
        return traceStep(st,0,g,multi,!!hidden[refCell(st.ns)],spec,doRebuild);});
    });
    v.appendChild(cols);
    applyTraceFilter(v);   /* reflect the current trail filters on rebuild */
    /* in the show the room sees the code, every step open, one per screen;
       folded titles are for the editor's trail */
    if(mode==='view') setAllSteps(v,true);
    return v;
  }
  function updateVNav(){
    var down=$('#deck-down'),up=$('#deck-up');
    var inView=(mode==='view');
    var hasTrace=inView&&!!stage.querySelector('.vtrace');
    var atTop=(stage.scrollTop||0)<60;
    if(down) down.hidden=!(hasTrace&&atTop);
    if(up) up.hidden=!(hasTrace&&!atTop);
    var c=$('#deck-count');
    /* mains only, the number the talk and the paper agree on. In the show,
       the slides the show will play, as the presenter window counts, so the
       two do not disagree once a version or Running late skips one. */
    if(c){
      var shown=(mode==='view'&&typeof shownSlides==='function')?shownSlides():null;
      if(shown&&shown.length){
        var at=shown.indexOf(cur);
        c.textContent=(at>=0?at+1:slideNo(cur))+' / '+shown.length;
      } else c.textContent=pres.slides.length
        ?(slideNo(cur)+' / '+slideCount()):'0 / 0';
    }
    syncWhere();
  }
  /* ---- Where you are ----
     The slide you are on, of how many, its version and its section, using
     the same main-only numbers as the strip and the talk. Click it for the
     Overview map, every slide as a tile. It sits at the head of the slide
     list. */
  function syncWhere(){
    var t=$('#where-t'); if(!t||!pres) return;
    var sl=pres.slides||[],s=sl[cur],n=slideCount();
    var txt=n?('Slide '+slideNo(cur)+' of '+n):'No slides';
    if(s&&slideIsAlt(cur)){
      var ar=altRun(cur);
      txt+=', '+(s.label||('Version '+(cur-ar.at+1)));
    }
    if(s&&s.sec) txt+=', '+secName(s.sec);
    /* the word in a span of its own, so a corner sharing its line with a
       chip (a deck made from a collection) can drop the word and keep the
       count ("2 of 14"); what follows the count (a version, a section) is
       in another span, the only part that gives way there */
    if(t._txt!==txt){
      t._txt=txt;
      var lead=n?'Slide ':'';
      var head=n?(lead+slideNo(cur)+' of '+n):txt;
      t.textContent='';
      if(lead){
        var w=document.createElement('span');w.className='where-w';
        w.textContent=lead;t.appendChild(w);
      }
      var c=document.createElement('span');c.className='where-n';
      c.textContent=head.slice(lead.length);t.appendChild(c);
      if(txt.length>head.length){
        var r=document.createElement('span');r.className='where-s';
        r.textContent=txt.slice(head.length);t.appendChild(r);
      }
    }
    var b=$('#where-btn');
    if(b) b.title='See every slide at once';
    /* and where this slide comes from, or what this deck is part of */
    if(typeof partChipSync==='function') partChipSync();
    /* and the collection it is made from, one click back */
    if(typeof cpsChipSync==='function') cpsChipSync();
  }
  function whereBoot(){
    var b=$('#where-btn');
    if(b) b.addEventListener('click',function(){openOverview();});
    /* and View's own button for the Slide Sorter */
    var srt=$('#vw-sorter');
    if(srt) srt.addEventListener('click',function(e){
      e.stopPropagation();openOverview();});
    syncWhere();
  }
  function scrollToTrace(){
    var tr=stage.querySelector('.vtrace');
    if(tr) tr.scrollIntoView({behavior:'smooth',block:'start'});
  }
  function scrollToSlide(){
    stage.scrollTo({top:0,behavior:'smooth'});
  }
  stage.addEventListener('scroll',function(){
    if(mode==='view') updateVNav();
  });
  /* ---- Print-resolution warning ----
     A default-dpi matplotlib PNG stretched over a poster column prints
     fuzzy. On poster pages, any raster figure whose effective print density
     is under 150dpi gets a small warning chip with the fix in its tooltip.
     SVG figures are vector and never flagged. */
  /* every picture is checked, not only a notebook's figures: a placed
     picture and a flip book's figure too */
  /* Measured, never drawn on the slide. The pre-print check lists a soft
     picture (00-page.js), and Object info says how many dpi the selected
     one prints at. */
  function figDpiOf(cell,slideEl,pg){
    pg=pg||pageOf();
    if(!pg.poster||!pg.mm||!cell||!slideEl) return 0;
    var img=cell.querySelector('img');
    if(!img||!img.naturalWidth) return 0;
    if(/^data:image\/svg/i.test(img.src||'')) return 0;
    var sr=slideEl.getBoundingClientRect();
    /* the image's own drawn rect, not the frame's: a letterboxed figure
       prints far narrower than its cell, and judging the cell would flag
       sharp figures */
    var ir=img.getBoundingClientRect();
    var cr=ir.width?ir:cell.getBoundingClientRect();
    if(!sr.width||!cr.width) return 0;
    var mmw=cr.width/sr.width*pg.mm[0];
    return Math.round(img.naturalWidth/(mmw/25.4))||0;
  }
  /* the pictures of a drawn slide that print soft: [{idx, dpi}] */
  function figDpiList(slideEl){
    var pg=pageOf(),out=[];
    if(!pg.poster||!pg.mm||!slideEl) return out;
    $$('.an-cell,.an-image,.an-flip',slideEl).forEach(function(cell){
      var dpi=figDpiOf(cell,slideEl,pg);
      if(!dpi||dpi>=150) return;
      var idx=+cell.getAttribute('data-idx');
      out.push({idx:isNaN(idx)?null:idx,dpi:dpi});
    });
    return out;
  }
  /* ---- Repeated furniture: watermark, header, footer ----
     All three are one piece of deck-level content painted onto every page.
     Like slide numbers, they live on `pres` and are drawn after the annots,
     so they are not items you can select, drag or delete by accident. One
     function, called by renderSlide for the canvas and by buildPrintRoot
     for PDF and standalone HTML, so the export and the screen cannot drift
     apart. The placeholders are the usual office-suite ones, so a footer of
     "{n} / {N}" says what you would expect. */
  function furnText(txt,idx){
    /* {n}/{N} are the deck's numbers; {sn}/{sN} ask the same of the
       section, for a talk that runs in parts. Both are resolved here, the
       one place furniture text is resolved. */
    var sp=sectionPos(idx);
    return String(txt||'')
      .replace(/\{sn\}/g,String(sp.n))
      .replace(/\{sN\}/g,String(sp.of))
      .replace(/\{sec\}/g,sp.name||'')
      /* a logbook's pages use their own numbers (i, ii, 1, 2) */
      .replace(/\{n\}/g,(typeof isLogbook==='function'&&isLogbook())
        ?lbPageNoOf(idx).text:String(slideNo(idx)))
      .replace(/\{N\}/g,String(slideCount()))
      .replace(/\{name\}/g,pres.name||'')
      /* PowerPoint's self-updating date in two forms: {date:long} written
         out ("1 October 2026") and {date} short. A date typed as words is
         PowerPoint's Fixed one. */
      .replace(/\{date:long\}/g,new Date().toLocaleDateString(undefined,
        {day:'numeric',month:'long',year:'numeric'}))
      .replace(/\{date\}/g,new Date().toLocaleDateString());
  }
  function paintFurniture(slideEl,idx){
    if(!slideEl) return;
    /* idempotent: applyZoom calls this again on every resize so the
       furniture rescales with the page, and appending a second copy would
       stack watermarks */
    $$('.slide-wmark,.slide-head,.slide-foot,.slide-mast,.slide-citefoot,'
      +'.slide-pzlabel,.slide-pageno',slideEl).forEach(function(n){n.remove();});
    /* percent of page height, resolved to px here, as fontPx does for text
       items. A CSS percentage would resolve against the parent's font size
       instead of the page. Measured the first time a piece asks: a deck
       with no furniture -- most of them -- has nothing sized here, and the
       measure is a forced layout on every slide change. */
    var ph=0;
    function px(pct,dflt){
      if(!ph) ph=slideEl.getBoundingClientRect().height||720;
      return Math.max(1,ph*(pct==null?dflt:pct)/100).toFixed(2)+'px';
    }
    /* the references this slide cites, along its bottom edge, in the deck's
       own numbering. Furniture rather than an item: it is not selectable
       and has to rescale with the page like the footer. */
    if(typeof citeFootFor==='function'){
      var cfoot=citeFootFor((pres.slides||[])[idx]);
      if(cfoot){
        var cf=document.createElement('div');
        cf.className='slide-citefoot';
        cf.textContent=cfoot;
        var cfAt=citeFootAt(idx);
        cf.style.fontSize=px(cfAt.size);
        cf.style.bottom=cfAt.bottom+'%';
        slideEl.appendChild(cf);
      }
    }
    /* the master's furniture, behind everything like the watermark. It is
       resolved from the component definition on every paint, so editing the
       component updates every slide that uses it. Rendered through
       renderAnnots in view mode; the layer is inert (pointer-events none,
       no .annot-layer class), so the editor cannot select into it. */
    var mm=mastOf(pres.slides[idx]);
    if(mm&&(mm.cmp||mm.cmp2)){
      var msyn=mastSynth(mm);
      if(msyn){
        var ml=document.createElement('div');
        ml.className='slide-mast';
        /* what is selected is on the slide, not in here */
        var sa0=selAnnot,ss0=selSet;selAnnot=null;selSet=[];
        var m0=mode;mode='view';
        try{renderAnnots(ml,msyn);}
        finally{mode=m0;selAnnot=sa0;selSet=ss0;}
        slideEl.insertBefore(ml,slideEl.firstChild);
      }
    }
    var w=pres.wmark;
    if(w&&String(w.text||'').trim()){
      var wm=document.createElement('div');
      wm.className='slide-wmark';
      wm.textContent=furnText(w.text,idx);
      /* sized in the page's own currency (percent of page height), so a
         watermark reads the same on a 16:9 slide and on an A0 poster */
      wm.style.fontSize=px(w.size,12);
      wm.style.opacity=(w.op==null?0.12:w.op);
      wm.style.transform='translate(-50%,-50%) rotate('
        +(w.rot==null?-28:w.rot)+'deg)';
      if(w.color) wm.style.color=tokVal(w.color);
      /* Behind everything: a watermark that covers a figure is a mistake,
         not a design */
      slideEl.insertBefore(wm,slideEl.firstChild);
      /* Confidential at 12%% of an A4 page is wider than the page. Rather
         than wrap it (a two-line watermark reads as a paragraph) or clip
         it, shrink it to fit with a margin - so any word works at any
         page size without anyone having to tune the number. */
      var wr=wm.getBoundingClientRect(),pw2=slideEl.clientWidth*0.92;
      if(wr.width>pw2&&wr.width>0){
        var k=pw2/wr.width;
        wm.style.transform+=' scale('+k.toFixed(3)+')';
      }
    }
    [['head','slide-head'],['foot','slide-foot']].forEach(function(f){
      var v=pres[f[0]];
      /* a logbook's even pages may have words of their own */
      if(v&&typeof lbHfOn==='function') v=lbHfOn(f[0],idx);
      if(!v||!String(v.text||'').trim()) return;
      /* the first slide is usually a title slide and usually wants
         neither of them */
      if(v.skipFirst&&idx===0) return;
      var el=document.createElement('div');
      el.className=f[1];
      el.textContent=furnText(v.text,idx);
      el.style.fontSize=px(v.size,2);
      if(v.align) el.style.textAlign=v.align;
      if(v.color) el.style.color=tokVal(v.color);
      /* a logbook's furniture sits in its margins, across the text */
      if(typeof lbFurnPlace==='function') lbFurnPlace(el,f[0],idx);
      slideEl.appendChild(el);
    });
    if(pres.showNums){
      var pn=document.createElement('div');
      pn.className='slide-pageno';
      pn.textContent=(typeof isLogbook==='function'&&isLogbook())
        ?lbPageNoOf(idx).text
        :(typeof pzPageNo==='function')?pzPageNo(idx):(idx+1);
      pn.style.fontSize=px(2.4,2.4);
      slideEl.appendChild(pn);
    }
    /* the name of the presentation this slide is in */
    if(typeof pzLabelPaint==='function') pzLabelPaint(slideEl,idx,px);
    /* the page's picture or pattern, under all of it */
    paperPaint(slideEl,(pres.slides||[])[idx]);
  }
  function renderSlide(buildOnly){
    var s=pres.slides[cur];
    /* stop any transition preview in progress */
    if(typeof transPreviewStop==='function') transPreviewStop();
    /* typeof: a test lifts renderSlide alone */
    if(typeof tstylesApply==='function') tstylesApply();
    /* the scroll view's place in the column, saved before the stage is
       emptied and the scroll collapses to the top */
    var svTop=stage.scrollTop,svLeft=stage.scrollLeft;
    /* ...and the zoomed page's, for the same reason. An edit repaints the
       slide, and a repaint is not a request to go anywhere: the view moves
       only when you scroll, zoom or change slide. */
    var sameSlide=stage._shows===pres&&stage._showsAt===cur;
    /* ...and it fades in only where there was no slide, and as a show
       begins: on a slide that takes another's place the fade would be a
       blink of the empty stage between the two (how one goes to the next
       is its transition, 45c) */
    var stays=!!stage.querySelector('.slide')
      &&(mode!=='view'||stage._showsIn==='view');
    stage._shows=pres;stage._showsAt=cur;stage._showsIn=mode;
    if(typeof storyOpen==='function'&&storyOpen()
       &&(storySource!==s||storyDeck!==pres)){
      storyAt=null;storySlide=cur;storySoon();
      deckEl.classList.remove('storying');
    }
    var live=buildOnly&&mode==='view'&&stage.querySelector('.annot-layer');
    /* what comes in and goes out is worked out for the stage alone (48a) */
    var play=typeof fxStage==='function'?fxStage:function(f){f();};
    if(live&&live._paintSlide===s&&live._paintMode===mode){
      play(function(){renderAnnots(live,s,true);});
      stage.scrollTop=0;updateVNav();syncBuildNav(s);
      if(typeof lecTrack==='function') lecTrack();
      return;
    }
    /* Quick animate numbers one slide's clicks. Every way of leaving a
       slide (go, New slide, the film strip, a section jump) comes through
       here, so this is where the mode finishes instead of carrying its
       count onto another slide. seqEnd clears the mode before it renders,
       so there is no loop. */
    if(typeof seqOn==='function'&&seqOn()&&seqArm&&seqArm.slide!==cur)
      seqEnd(true);
    /* the talk's text multiplier, applied to the stage and so to every
       layer under it. Forced back to 1 outside a talk so it never reaches
       the editor, a print or an export. */
    stage.style.setProperty('--talk-text',
      (mode==='view'?talkText:1).toFixed(3));
    stage.style.setProperty('--talk-head',
      (mode==='view'?talkType.head:1).toFixed(3));
    stage.style.setProperty('--talk-body',
      (mode==='view'?talkType.body:1).toFixed(3));
    stage.style.setProperty('--talk-cap',
      (mode==='view'?talkType.cap:1).toFixed(3));
    applyPageBg();          /* this slide may carry its own background */
    if(mode==='edit') renderTokenSwatches();
    stage.innerHTML='';
    vGroups=[];
    traceSel=0;   /* each slide starts on its first plot's trace */
    closeVFull();
    if(!s&&mode==='edit'){
      /* An editor opens on a blank page, not on a notice that there is no
         page: "No slides yet" also disabled every layout button, because
         applyLayout bails when there is nothing to apply it to. */
      pres.slides=pres.slides||[];
      pres.slides.push(emptySlide());
      cur=pres.slides.length-1;
      s=pres.slides[cur];
      /* on the stand-in shown when there is no file, this is no edit: it
         would keep a file nobody made. Nor is it one in a file that came
         with no slide: undoing it would only have it made again, and that
         would end the redo. A logbook's is kept all the same, and so are
         the pages its words are laid out on next: they are what it says it
         has, and it may be left on one of them */
      if(deckFresh()||!(undoStack.length||redoStack.length)){
        if(isLogbook()){lbEnsure();if(!deckFresh()) markDirty(true);}
        histReset();
      } else markDirty();
      renderFilm();
    }
    if(!s){
      stage.innerHTML='<div class="slide slide-empty"><p>No slides yet.'
        +'<br>Press <b>+ Add slide</b> to make one.</p></div>';
    } else if(s.layout==='title'){
      /* title + sub are movable items drawn by the annotation layer */
      var ts=document.createElement('div');
      ts.className='slide slide-titlefree';
      ts.innerHTML='<p class="ttl-eyebrow">'+esc(pres.name||'')+'</p>';
      stage.appendChild(ts);
    } else {
      var bs=document.createElement('div');
      bs.className='slide slide-blank';
      stage.appendChild(bs);
    }
    var slideEl=stage.firstElementChild;
    if(slideEl&&stays) slideEl.classList.add('slide-stays');
    if(s&&slideEl){
      /* size the page before annots render, so % geometry, fonts and
         figure fits all read the final canvas dimensions */
      applyPage();
      /* every mode: playback letterboxes to the page too. `true`: the
         furniture is painted below, after the annots */
      applyZoom(true);
      play(function(){attachAnnots(slideEl,s);});
      /* the layer marks only selAnnot as it builds; the rest of a
         surviving selection (its other members, a group's frame, the
         small-item handles) is paintSel's. The deferred re-fit that used
         to repaint it after every render is gone, so it is asked here */
      if(mode==='edit'){
        var selL=slideEl.querySelector('.annot-layer');
        if(selL) paintSel(selL);
      }
      /* An empty slide says nothing. The ribbon already offers every way to
         add content: Notebook cell, Image, Text, Table, Shape. */
      typeset(slideEl);
      if(mode==='edit'&&typeof cmpDoorSync==='function') cmpDoorSync();
      if(mode==='edit'&&typeof bgSync==='function') bgSync();
      if(mode==='edit'&&typeof rpDoorsSync==='function') rpDoorsSync();
      /* the annot layer exists only now, and the rulers shade the
         selection's extent from it */
      if(mode==='edit') syncGuides();
      if(mode==='view'){
        /* click anywhere on the slide advances the build / next slide */
        slideEl.style.cursor='pointer';
        /* tap-to-enlarge makes every item a target (deck.css) */
        slideEl.classList.toggle('tapzoom',!!pres.tapzoom);
        slideEl.addEventListener('keydown',linkKey);
        slideEl.addEventListener('click',function(e){
          /* linked words are handled before the guard below lets any <a>
             do its own thing, which would take this window to the page or
             to a hash the app routes on */
          var wl=e.target.closest&&e.target.closest('.an-tx a');
          if(wl&&followLink(wl)){e.preventDefault();e.stopPropagation();return;}
          /* so is a link in a placed cell, where tap to enlarge has it take
             the press */
          var cl=e.target.closest&&e.target.closest('.an-cell a');
          if(cl){
            var ch=mdHref(cl.getAttribute('href')
              ||cl.getAttribute('xlink:href')||'');
            e.preventDefault();
            if(/:/.test(ch)) window.open(ch,'_blank','noopener,noreferrer');
            return;
          }
          if(e.target.closest&&e.target.closest('button,a,input,select'))
            return;
          /* a press that puts a pop-up away does only that */
          if(overlayNow) return;
          /* Alt+click blows the thing under the pointer up instead of
             advancing. A plain click must still advance: it is the gesture
             a talk runs on. */
          if(e.altKey){
            var tg=spotTarget(e);
            if(tg){e.stopPropagation();spotlight(tg);return;}
          }
          /* A link beats advancing, and only a link does. A plain click
             advances, so this claims the object itself and nothing else, as
             tapzoom does. */
          /* A clip claims its own clicks. With controls showing the element
             handles them; without, a click toggles play. Either way the
             talk does not advance under a film. */
          var mvc=e.target.closest&&e.target.closest('.an-video');
          if(mvc){
            e.stopPropagation();
            var me=mvc.querySelector('.an-mediael');
            if(me&&!me.controls){
              if(me.paused) me.play().catch(function(){}); else me.pause();
            }
            return;
          }
          var lk=e.target.closest&&e.target.closest('.an-linked');
          if(lk&&followLink(lk)){e.stopPropagation();return;}
          if(spotEl){closeSpot();return;}
          /* Tap an item to enlarge it. This conflicts with "a plain click
             advances", so it is a per-deck setting and it claims only the
             item itself: the rest of the slide still advances on a plain
             click. When off, a plain click always advances. */
          if(pres.tapzoom){
            var tz=e.target.closest&&e.target.closest('.an-item');
            if(tz&&!tz.classList.contains('an-prebuild')){
              e.stopPropagation();spotlight(tz);return;}
          }
          /* PowerPoint's On Mouse Click, unticked */
          if(advNoClick()) return;
          advance();
        });
      }
      paintFurniture(slideEl,cur);
      if(typeof flmBack==='function') flmBack(slideEl,s);
      /* a linked slide's tab and read-only cover */
      if(mode==='edit'&&typeof partShield==='function') partShield(slideEl);
      syncOtherSlideGhosts();
    }
    renderSelPane();   /* keep the Objects pane on the current slide */
    renderNotesPane(); /* ...and the notes, which are per slide */
    if(typeof rdSync==='function') rdSync(); /* ...and its order (45) */
    /* ...and the Images pane, which lists this slide's pictures */
    if(typeof renderImgPane==='function'){
      var ip=$('#imgpane'); if(ip&&!ip.hidden) renderImgPane();}
    /* Slide navigation clears the selection and reaches renderSlide
       without passing through showFmt. Open selection inspectors still
       have to drop the previous slide's subject, and so does the ribbon:
       its Object tab, Paint style and the sizes shown were about what was
       selected there. */
    if(mode==='edit'&&fmtSelSig&&selAnnot===null&&!selSet.length) showFmt();
    else syncInspectorPanes();
    if(window.SemDeckFindSync) window.SemDeckFindSync();
    /* playback: the code trace flows beneath the slide — scroll (or
       ArrowDown) between them; steps expand in place */
    stage.classList.remove('scrolly');
    /* hideTrace is one gate for four things: no .vtrace node means
       updateVNav finds nothing and leaves #deck-down and #deck-up hidden,
       .scrolly is never added so the stage does not scroll, and the .vpage
       wrapper is never built so the slide keeps the whole stage. lineageFor
       is skipped outright, so the work is suppressed, not just hidden. */
    if(mode==='view'&&s&&!pres.hideTrace){
      var lin=lineageFor(s);
      vGroups=lin.groups;
      if(vGroups.length){
        var page=document.createElement('div');
        page.className='vpage';
        while(stage.firstChild) page.appendChild(stage.firstChild);
        /* (what keeps a zoomed page in its frame, 48r) */
        page.style.clipPath=stage.style.clipPath;stage.style.clipPath='';
        stage.appendChild(page);
        stage.appendChild(buildTrace(s));
        stage.classList.add('scrolly');
      }
    }
    if(mode==='edit'&&sameSlide){
      stage.scrollTop=svTop;stage.scrollLeft=svLeft;
    } else stage.scrollTop=0;
    updateVNav();
    syncBuildNav(s);
    /* the talk's ink goes back on over the slide it was drawn on */
    if(typeof inkMount==='function') inkMount();
    /* the other slides around this one, and the column's place */
    /* a board is placed on its plane (it is never a column) */
    if(typeof sbAfterRender==='function') sbAfterRender();
    if(typeof svAfterRender==='function') svAfterRender(svTop,svLeft);
  }
  function syncBuildNav(s){
    /* Next stays live while builds remain on the last slide; Prev while any
       build can be stepped back on the first slide */
    var moreBuilds=(mode==='view'&&s&&revealCount<slideStops(s));
    var fewerBuilds=(mode==='view'&&revealCount>0);
    $('#deck-prev').disabled=(cur<=0&&!fewerBuilds);
    $('#deck-next').disabled=(cur>=pres.slides.length-1&&!moreBuilds);
  }

  /* ---------- free annotations: text, arrows, boxes, cell frames -----
     Stored per slide as s.annots, coordinates in % of the slide box so
     they scale with the screen; text size is % of slide height. Title
     slides also carry movable title/sub text (s.tprops / s.sprops,
     addressed with the special indices 't' / 's'). */
  var AN_NS='http://www.w3.org/2000/svg';
  /* One table, three consumers: the picker, the canvas CSS and the .pptx
     writer (which needs a REAL family name, not a CSS variable). A poster
     usually has to obey a departmental typeface, so the list goes beyond
     the generic five — and `a.font` may also be any font name you type,
     which falls through to the browser and to PowerPoint unchanged. */
  var FONTS=[
    {id:'sans',label:'Sans',css:'var(--sans)',ppt:'Calibri'},
    {id:'serif',label:'Serif',css:'var(--serif)',ppt:'Georgia'},
    {id:'mono',label:'Mono',css:'var(--mono)',ppt:'Consolas'},
    {id:'system',label:'System',css:'system-ui,sans-serif',ppt:'Calibri'},
    {id:'arial',label:'Arial',css:'Arial,Helvetica,sans-serif',ppt:'Arial'},
    {id:'helvetica',label:'Helvetica',
      css:'Helvetica,Arial,sans-serif',ppt:'Helvetica'},
    {id:'calibri',label:'Calibri',css:'Calibri,sans-serif',ppt:'Calibri'},
    {id:'verdana',label:'Verdana',css:'Verdana,Geneva,sans-serif',
      ppt:'Verdana'},
    {id:'tahoma',label:'Tahoma',css:'Tahoma,Geneva,sans-serif',ppt:'Tahoma'},
    {id:'trebuchet',label:'Trebuchet',
      css:'"Trebuchet MS",sans-serif',ppt:'Trebuchet MS'},
    {id:'times',label:'Times',css:'"Times New Roman",Times,serif',
      ppt:'Times New Roman'},
    {id:'georgia',label:'Georgia',css:'Georgia,serif',ppt:'Georgia'},
    {id:'cambria',label:'Cambria',css:'Cambria,Georgia,serif',ppt:'Cambria'},
    {id:'garamond',label:'Garamond',
      css:'Garamond,"EB Garamond",serif',ppt:'Garamond'},
    {id:'hand',label:'Handwritten',css:"'Segoe Print','Comic Sans MS',cursive",
      ppt:'Segoe Print'}];
  var FONTMAP={},FONTPPT={},FONTLAB={};
  FONTS.forEach(function(f){FONTMAP[f.id]=f.css;FONTPPT[f.id]=f.ppt;
    FONTLAB[f.id]=f.label;});
  /* A menu of the typefaces, at `now`; `none` is what having none of its
     own is called there. A typed family is not in the table, and is offered
     as itself. One list is made and copied, for a table has a menu on every
     row. */
  var fontMenu0=null;
  function fontMenu(now,none){
    function add(to,v,l){
      var o=document.createElement('option');
      o.value=v;o.textContent=l;to.appendChild(o);
    }
    if(!fontMenu0){
      fontMenu0=document.createElement('select');
      add(fontMenu0,'','');
      FONTS.forEach(function(f){add(fontMenu0,f.id,f.label);});
    }
    var sel=fontMenu0.cloneNode(true);
    sel.options[0].textContent=none;
    if(now&&!FONTMAP[now]) add(sel,now,now);
    sel.value=now||'';
    return sel;
  }
  /* the third thing a font id turns into: WORDS. A custom family is
     typed in by hand and is not in the table, so it answers with itself
     — which is exactly what the picker shows for it too. */
  function fontLabel(v){
    if(!v) return 'the default typeface';
    return FONTLAB[v]||String(v);
  }
  /* An unrecognised value is a family's name, typed or a file's. A device
     that has no such font (Aptos, Word's own, is on few) shows one of its
     kind, not the browser's Times. */
  function fontCss(v){
    if(!v) return '';
    if(FONTMAP[v]) return FONTMAP[v];
    var n=String(v).replace(/"/g,'');
    return '"'+n+'",'+(/mono|code|consol|courier|typewriter/i.test(n)
      ?'Consolas,monospace'
      :!/sans|gothic/i.test(n)&&/serif|roman|times|georgia|garamond|cambria|palatino|book|century|constantia|baskerville|didot|bodoni|caslon|minion|charter|cmu|libertin/i.test(n)
      ?'Georgia,serif':'"Segoe UI",system-ui,sans-serif');
  }
  function fontPpt(v){
    if(!v) return '';
    return FONTPPT[v]||String(v);
  }
  var tool='select', selAnnot=null, picking=-1;
  /* set for the one showFmt that follows a fresh draw (startDraw) or an
     undo (histRestore): the tab does not follow the selection then */
  var justDrew=false;
  /* selSet = every item in the current selection (a group, or a shift-click
     multi-select); selAnnot is the primary one that drives the format bar */
  var selSet=[];
  /* Kept as a compatibility state for old saved sessions and key paths.
     Layers groups are organisational: a member is always itself. */
  var inGroup=null;
  function leaveGroup(layer){
    if(inGroup===null) return;
    inGroup=null;
    if(layer) paintSel(layer);
  }
  /* every selected item is a member of one group you have not stepped
     into: the selection is the group */
  function selIsOneGroup(){
    return false;
  }
  function groupMembers(s,idx){
    return [idx];
  }
  function nextGrp(s){
    var mx=0;(s.annots||[]).forEach(function(x){
      if(typeof x.grp==='number'&&x.grp>mx) mx=x.grp;});
    /* a number that still has a name and a colour kept for it is not given
       to another group */
    Object.keys(s.grpmeta||{}).forEach(function(k){if(+k>mx) mx=+k;});
    return mx+1;
  }
  /* build animations: items carrying a.anim reveal one step at a time during
     playback (click / arrow / space); revealCount is how many are shown */
  var revealCount=0;
  /* ---- What the talk itself can be told ----
     Two settings concern the room rather than the deck, so neither is
     persisted: they survive between runs in this session because a
     projector does not change between runs, and they apply only while
     mode==='view', so nothing they do can reach a PDF, a .pptx or the
     editor.
       talkNoBuilds -- every build appears at once and slide transitions
         stop playing. Flip books still step, because their frames are
         content and not decoration.
       talkText     -- a multiplier over every text size on the page. A
         multiplier, not a rewrite of a.size, so there is no undo entry and
         nothing to put back afterwards.
       talkType     -- the same multiplier per kind of text: headings, body,
         captions, each on top of talkText. The bucket comes from the box's
         named style, the only vocabulary of "heading" the deck has. */
  var talkNoBuilds=0, talkText=1;
  var talkType={head:1,body:1,cap:1};
  /* which per-type multiplier sizes this text box */
  function talkVarFor(a){
    if(!a) return '--talk-body';
    if(a.capOf||a.style==='caption') return '--talk-cap';
    if(a.style&&isHeadingStyle(a.style)) return '--talk-head';
    return '--talk-body';
  }
  /* ---- The flip book ----
     One item holding an ordered list of frames, each a notebook card or an
     image, of which exactly one shows at a time. A figure built up in six
     steps is one box on one slide, not six overlaid pictures or six
     duplicated slides.

     Other items on the slide tie themselves to a frame (a.fb / a.fbf /
     a.fbm), so a caption can belong to figure 3 and either vanish with it
     or stay up once it has appeared. Because the deck knows which items
     belong to which frame, the exporter can expand one flip book of six
     frames into six slides in .pptx and six pages in the PDF.

     During playback the frame is derived, never stored. A slide already
     has one playback cursor (revealCount), and a second piece of state
     beside it would have to be kept in step. `a.at` is the editor's cursor
     only. */
  var flipSeq=0,flipForce=null;
  function flipId(){
    /* opaque and stable, like a.grp: a binding cannot be keyed on an array
       index, because every reorder, delete, duplicate and paste in this
       file splices s.annots and would silently re-point it at a stranger */
    flipSeq++;
    return 'k'+Date.now().toString(36)+flipSeq.toString(36);
  }
  function flipFrames(a){
    return (a&&Array.isArray(a.frames))?a.frames:[];
  }
  /* ---- The same book, with words in it ----
     A text box with pages. It is deliberately not a new kind and not a
     flip book holding text frames: the caret and the many properties of a
     text box (size, colour, alignment, lists, markdown, maths, named
     styles, shrink to fit) are written on the annot, a flip book annot
     carries none of them, and showFmt maps '#fmt-figures' to it, so text
     frames inside one could not be styled. A new kind would mean writing
     the text renderer twice.
     Page one is a.text/a.html itself, and a.pg carries pages two onward.
     Anything that reads a.text (an older junoview, the .pptx text writer,
     search, the Objects pane, every export) keeps seeing page one. Swapping
     the current page into a.text would be a second piece of state.
     The form is box-wide and the words are per page: a.list, a.md and
     a.maths stay properties of the box, because the renderer picks its
     element (ul/ol vs span) from the box and a form that changed per page
     would swap the element under the caret. */
  function textPages(a){
    if(!a||a.k!=='text') return [];
    var out=[{t:String(a.text||''),h:a.html||'',
      f:(a.fbf!=null?(a.fbf|0):null)}];
    if(Array.isArray(a.pg)) a.pg.forEach(function(p){
      if(!p||typeof p!=='object') return;
      out.push({t:String(p.t||''),h:p.h||'',
        f:(p.f!=null?(p.f|0):null)});
    });
    return out;
  }
  /* One page, read and written where it actually lives. The text editor
     was always talking to two closures, so pointing them at a page is
     the whole of the change -- no swap, no register, one copy of each
     page's words. */
  function textPage(a,n){
    if(!a) return {t:'',h:''};
    if(!n) return {t:String(a.text||''),h:a.html||''};
    var p=(Array.isArray(a.pg)?a.pg[n-1]:null)||{};
    return {t:String(p.t||''),h:p.h||''};
  }
  function textPageSet(a,n,t,h){
    if(!a) return;
    if(!n){
      a.text=String(t||'');
      if(h) a.html=h; else delete a.html;
      return;
    }
    if(!Array.isArray(a.pg)) a.pg=[];
    while(a.pg.length<n) a.pg.push({t:''});
    var p=a.pg[n-1]||(a.pg[n-1]={});
    p.t=String(t||'');
    if(h) p.h=h; else delete p.h;
  }
  function flipsOn(s){
    var out=[];
    ((s&&s.annots)||[]).forEach(function(a,i){
      if(a&&a.k==='flip') out.push({a:a,i:i});});
    return out;
  }
  /* ---- What else consumes a stop ----
     `flipPlan` below was written for flip books, but "one annotation
     consumes several playback stops" applies to every progressive reveal.
     A chart built by series is the same: its skeleton lands on the build's
     own stop and each series takes one after it.

     Kept as a separate list from flipsOn on purpose. Everything that asks
     "is this a flip book?" (flipBase, flipAtNow, flipShowsFrame, the frame
     arrows) must keep getting flip books only; only the timeline cares
     that both kinds consume stops. */
  function extraStops(a){
    if(!a) return 0;
    if(a.k==='flip') return Math.max(0,flipFrames(a).length-1);
    /* what it turns into: a chart, after its series (47c), an equation or
       a shape (47f), unless that is in the list of clicks (stepSplit) */
    if(a.states&&chsOf(a).length)
      return chsLead(a)+(stepSplit(a)?0:chsClicks(a));
    /* A cut text box is not counted here. `slideBuildSteps` already
       expands it (`sub[o]` gives the build as many steps as the box has
       pieces), so counting it again would make a three-bullet box worth
       five clicks instead of three. */
    if(a.k==='text') return Math.max(0,textPages(a).length-1);
    if(a.k==='chart'&&a.anim&&a.anim.by==='series')
      return chartSeriesCount(a);
    if(a.k==='code') return cwClicks(a);   /* a walkthrough's steps */
    if(a.film) return flmClicks(a);   /* where a drawing waits (48l) */
    return 0;
  }
  /* ---- Which figure each page belongs to ----
     A page names its own figure only where the figure changes; every other
     page inherits the one before it, so "these three paragraphs go with
     figure 1" is one setting. Page one's figure is a.fbf, so a box with a
     single page is exactly the plain tie.
     An out-of-range figure is clamped rather than dropped. An unresolvable
     binding fails open, and for a page that has to mean reachable: a page
     you can never turn to is a lost paragraph, which is worse than a
     caption that shows too often. */
  function pageFigs(s,fb,a){
    var nf=Math.max(1,flipFrames(fb).length),out=[],at=0;
    textPages(a).forEach(function(p){
      if(p.f!=null) at=p.f;
      out.push(Math.max(0,Math.min(nf-1,at)));
    });
    return out;
  }
  /* every text book walking with this flip book */
  function booksWith(s,fb){
    var out=[];
    ((s&&s.annots)||[]).forEach(function(x){
      if(x&&x.k==='text'&&x.fb&&fb&&x.fb===fb.fid
         &&textPages(x).length>1) out.push(x);});
    return out;
  }
  /* ---- The pair walk ----
     A flip book with words walking beside it takes one stop per (figure,
     page of that figure), not one per figure. Figure 2 with three
     paragraphs is three stops, and figure 3 arrives on the fourth.
     Math.max(1,...) is load-bearing: a figure nobody wrote about is still
     a figure, and summing raw page counts would give it zero stops and
     skip it silently.
     Two books on the same figure walk in lockstep, as two columns of one
     walk. The shorter one holds its last page, which reads as "this label
     applies throughout". */
  function flipSlots(s,fb){
    var nf=flipFrames(fb).length,c=[],k;
    for(k=0;k<nf;k++) c[k]=1;
    booksWith(s,fb).forEach(function(x){
      var n=[];
      pageFigs(s,fb,x).forEach(function(f){n[f]=(n[f]||0)+1;});
      for(k=0;k<nf;k++) if((n[k]||0)>c[k]) c[k]=n[k];
    });
    return c;
  }
  /* the walk as [{k:figure, j:slot within that figure}] */
  function flipWalk(s,fb){
    var out=[];
    flipSlots(s,fb).forEach(function(n,k){
      for(var j=0;j<n;j++) out.push({k:k,j:j});
    });
    return out;
  }
  /* the walk position a figure's own button jumps to */
  function flipFirstSlot(s,a,k){
    var walk=flipWalk(s,a);
    for(var d=0;d<walk.length;d++)
      if(walk[d].k===k&&walk[d].j===0) return d;
    return 0;
  }
  /* and back: which figure a walk position is on */
  function flipFigAt(s,a,d){
    var walk=flipWalk(s,a);
    if(!walk.length) return 0;
    var w=walk[Math.max(0,Math.min(walk.length-1,d|0))];
    return w?w.k:0;
  }
  /* ---- What it is worth on this slide ----
     extraStops asks what an annotation is worth on its own, which is still
     right for a chart and is what the lifted-out unit test calls. But a
     flip book with words walking beside it is worth more than its own
     figures, and a text book that walks with one is worth nothing of its
     own, since its pages are already stops of that book's walk. That is a
     fact about the slide, so it takes the slide. The `>0` filter in
     steppersOn then drops a walking text book, which is right: stepBase
     must return null for it, so that it reads the figure book's base. */
  function stopsFor(s,a){
    if(!a) return 0;
    if(a.k==='flip') return flipSplit(a)?0:Math.max(0,flipWalk(s,a).length-1);
    if(a.k==='text'&&a.fb&&flipById(s,a.fb)) return 0;
    return extraStops(a);
  }
  /* A flip book whose page turns were given clicks of their own
     (a.pgAt): each turn is a claim in the slide's list of clicks, as a
     bullet's piece is, on the order pgAt names, instead of a run of stops
     straight after the book arrives. Other builds can then sit between two
     turns. A turn the list does not reach (a page added later) takes a
     click of its own after the last one it names, as a piece does
     (pieceClaimsN). The turns are all "the next page", so the page on
     screen is how many of them have passed (flipPlan's syncStops). A show
     that skips the animations has no such list, and there they are a run
     again. */
  function flipSplit(a){
    return !!a&&a.k==='flip'&&Array.isArray(a.pgAt)&&a.pgAt.length>0
      &&!(talkNoBuilds&&mode==='view');
  }
  function flipTurnClaims(s,a){
    if(!flipSplit(a)||a.hide) return [];
    var n=Math.max(0,flipWalk(s,a).length-1);
    if(!n) return [];
    return pieceClaimsN({order:a.pgAt[0],parts:a.pgAt},n);
  }
  /* What a chart, an equation, a shape or a text box turns into (47c) is a
     run of stops as well, straight after the object arrives. Once something
     else comes between two of its clicks, each is a claim in the list, on
     the order the first of its steps names (`at`). They stay in the order
     of the steps. One that names none has a click of its own straight after
     the one before it, or before the rest where it is the first. */
  var stepAsRun=null;            /* one that is tried as a run (stepRuns) */
  function stepOrders(a){
    return chsClicks(a)?chsGroups(a).map(function(g){
      var v=(chsOf(a)[g[0]]||{}).at;
      return typeof v==='number'&&isFinite(v)&&v>=0?v:null;}):[];
  }
  function stepSplit(a){
    return !!a&&!!a.states&&a!==stepAsRun&&!(talkNoBuilds&&mode==='view')
      &&stepOrders(a).some(function(v){return v!=null;});
  }
  function stepClaims(a){
    if(!a||a.hide||!stepSplit(a)) return [];
    var at=stepOrders(a),n=0,sub=-1,named=at.filter(function(v){
      return v!=null;}).sort(function(x,y){return x-y;}),o=named[0];
    return at.map(function(v){
      if(v!=null) v=named[n++];
      if(v==null||v===o) sub++; else{o=v;sub=0;}
      return {o:o,sub:sub};});
  }
  function steppersOn(s){
    var out=[];
    ((s&&s.annots)||[]).forEach(function(a,i){
      if(a&&!a.hide&&stopsFor(s,a)>0) out.push({a:a,i:i});});
    return out;
  }
  /* The frame each flip book was last drawn at, and when it last moved.
     Two are kept because one arrow press rebuilds the stage more than once
     (flipGo calls markDirty and then renderSlide, and markDirty renders
     too), so "did it change since the last render" would fire on the first
     pass and the second pass would rebuild the node without the class.
     The turn is a moment instead: the render stamps the clock when the
     frame moves, and every render within the next FTURN_MS carries the
     keyframe. */
  var flipSeen={},flipTurn={},FTURN_MS=400;
  function flipById(s,id){
    var hit=null;
    flipsOn(s).forEach(function(p){if(!hit&&p.a.fid===id) hit=p.a;});
    return hit;
  }
  /* ---- The one timeline ----
     Every stop on a slide, the builds and the flip books' frames, in one
     sequence. This is the only place that says what order they come in.

     Builds come first, then the frames, because a build is usually the
     heading or the frame itself arriving and the figure walking through
     its steps is what you then talk over. A flip book that has a build has
     said where in the talk it belongs, so its frames follow it there: the
     figure appears on step 2, walks through its frames, and the conclusion
     arrives on step 3. A flip book with no build keeps the order above,
     unless it leaves: then its frames come before the click it leaves on.

     Returns {count, stop, base}: `count` is every stop on the slide,
     `stop[b]` is the stop the build step b occupies, and `base[i]` is how
     many stops precede the first advance of the flip book at annot i, so
     its frame is revealCount-base[i], clamped. There is still one cursor,
     and the frame is derived from it rather than stored. `turns[i]` is
     the stop of each click on which the object at annot i turns into
     something else, whether they are a run or not. */
  function flipPlan(s){
    var steps=slideBuildSteps(s),anch={},tail=[],synced={};
    /* A flip book that turns with the bullets. A text box built in pieces
       can name a flip book (anim.sync = the book's fid): figure k shows
       with piece k, on the same click, and the book has no stops of its
       own. Its base is the piece build's first stop, so the walk index is
       the piece index. Drop the `by`, or the book, or skip the animations,
       and the book goes back to its own stops. */
    var syncText={};
    ((s&&s.annots)||[]).forEach(function(a){
      if(a&&a.anim&&a.anim.sync&&!a.hide&&textBy(a)
         &&steps.map[a.anim.order||0]!=null&&flipById(s,a.anim.sync)){
        synced[a.anim.sync]=a.anim.order||0;syncText[a.anim.sync]=a;}
    });
    var pre={};
    steppersOn(s).forEach(function(p){
      if(p.a.k==='flip'&&p.a.fid&&synced[p.a.fid]!=null) return;
      var b=(p.a&&p.a.anim)?steps.map[p.a.anim.order||0]:null;
      var o=p.a.out!=null||p.a.outfx?animOut(p.a):null;
      if(o!=null) o=steps.map[o];
      if(b==null&&o!=null) (pre[o]||(pre[o]=[])).push(p);
      else if(b==null) tail.push(p);
      else (anch[b]||(anch[b]=[])).push(p);
    });
    var n=0,stop=[],base={},syncStops={};
    function frames(p){
      base[p.i]=n;
      n+=stopsFor(s,p.a);
    }
    for(var b=0;b<steps.count;b++){
      (pre[b]||[]).forEach(frames);
      stop[b]=n;n++;
      (anch[b]||[]).forEach(frames);
    }
    tail.forEach(frames);
    steppersOn(s).forEach(function(p){
      if(!(p.a.k==='flip'&&p.a.fid&&synced[p.a.fid]!=null)) return;
      var b0=steps.map[synced[p.a.fid]];
      /* +1: piece k is on screen once revealCount has passed its stop,
         and the walk index is revealCount minus base -- so figure 1
         stays up until the first piece arrives, and turns with the
         second (driven: without it the book was a page ahead) */
      if(b0!=null) base[p.i]=stop[b0]+1;
      /* pieces on clicks of their own are not a run of stops, so the book
         counts the pieces that have arrived instead of subtracting a base.
         The answer is the same for a block and right for a box whose
         bullets have photos between them */
      var ta=syncText[p.a.fid];
      if(ta&&piecePartsOf(ta)) syncStops[p.i]=pieceSteps(steps,ta)
        .map(function(b){return b==null?null:stop[b];});
    });
    /* a book whose turns are clicks of the list: the page is how many of
       them have passed (the -1 is the first page, always passed) */
    flipsOn(s).forEach(function(p){
      if(!flipSplit(p.a)||p.a.hide) return;
      syncStops[p.i]=[-1].concat(flipTurnClaims(s,p.a).map(function(c){
        var b=steps.map[c.o];return b==null?null:stop[b+c.sub];}));
    });
    var turns={};
    ((s&&s.annots)||[]).forEach(function(a,i){
      if(!a||!a.states||a.hide) return;
      var cs=stepClaims(a);
      if(cs.length) turns[i]=cs.map(function(c){
        var b=steps.map[c.o];return b==null?null:stop[b+c.sub];});
      else if(base[i]!=null) turns[i]=chsOf(a).slice(0,chsClicks(a))
        .map(function(_,k){return base[i]+chsLead(a)+k;});
    });
    /* `anch`, `pre` and `tail` are handed back so the animations pane can
       show the same sequence playback walks, instead of re-deriving a
       weaker one from slideBuildSteps. */
    return {count:n,stop:stop,base:base,anch:anch,pre:pre,tail:tail,
      synced:synced,syncStops:syncStops,turns:turns};
  }
  /* ---- A stop that runs itself ----
     `a.anim.after` is a number of seconds, in steps of a tenth: this build
     runs that long after the one before it, with no click. Absent means
     wait for the space bar.
     It is a property of the stop, and every item on that stop carries the
     same value, because two things arriving together cannot arrive at two
     different times.
     A build can carry one, and so can a chart's, an equation's or a
     shape's step (47c). A flip book's
     frames and a chart's series are positions in a walk, not objects with
     an `anim`, so they always wait: those are the stops a presenter talks
     over. */
  /* Waits are in tenths of a second, so a cascade (three pictures 0.3 s
     apart) is possible. Every reader goes through this one normaliser: 0
     (absent) means wait for the click, anything else is 0.1 to 60 in
     tenths, so a hand-edited 0.04 is a tenth and never a stop that fires
     before it is drawn. */
  function animAfterSec(v){
    v=+v;
    if(!isFinite(v)||v<=0) return 0;
    return Math.max(0.1,Math.min(60,Math.round(v*10)/10));
  }
  /* how a wait reads: "0.5 s", "2 s" */
  function animAfterSay(v){
    v=animAfterSec(v);
    return (v%1?v.toFixed(1):String(v))+' s';
  }
  function autoAfter(s,stop){
    if(!s||stop==null) return 0;
    var plan=flipPlan(s),steps=slideBuildSteps(s),b=-1;
    for(var i=0;i<plan.stop.length;i++) if(plan.stop[i]===stop) b=i;
    /* steps (47c) are not builds, and may come by themselves too */
    if(b<0) return typeof chsAfter==='function'?chsAfter(s,stop,plan):0;
    /* the builds whose order begins on step b. Indexing animSeq by the step
       is the same number only while no box on the slide spends more than
       one click */
    var out=0;
    function see(v){v=animAfterSec(v);if(v>out) out=v;}
    (s.annots||[]).forEach(function(a){
      if(!a||a.hide) return;
      if(a.anim&&steps.map[a.anim.order||0]===b) see(a.anim.after);
      if(a.outfx&&animOut(a)!=null&&steps.map[animOut(a)]===b)
        see(a.outfx.after);
      if(a.focus) animFocuses(a).forEach(function(q){
        if(steps.map[q.f.at]===b) see(q.f.after);});
      if(typeof animPaths==='function') animPaths(a).forEach(function(o){
        if(steps.map[o.p.at]===b) see(o.p.after);});
    });
    if(typeof chsAfter==='function') see(chsAfter(s,stop,plan));
    return out;
  }
  /* The stop of the n-th click after the stop `c`. What comes by itself
     is not a click. */
  function stopClicks(s,c,n){
    for(;n>0;n--) do c++; while(autoAfter(s,c)>0);
    return c;
  }
  /* Where Back goes from the stop `c`: before the last click, and with it
     what came by itself after it. -1 is off the start of the slide. */
  function stopBack(s,c){
    do c--; while(c>=0&&autoAfter(s,c)>0);
    return c;
  }
  /* With the animations skipped, pages and steps are all that is left to
     step through. The stop at which each is where it was at the stop `c` of
     the plan `was`, or further on. */
  function stopsKept(s,was,c){
    var now=flipPlan(s),k=0;
    Object.keys(now.base).forEach(function(i){
      var a=s.annots[i],turned=was.syncStops[i],b=was.base[i],n=0;
      function past(l){
        return l.filter(function(x){return x!=null&&x<c;}).length;}
      if(turned) n=past(turned)-1;
      else if(b!=null) n=c-b;
      else if(was.turns[i]&&(n=past(was.turns[i]))) n+=chsLead(a);
      n=Math.min(n,stopsFor(s,a));
      if(n>0) k=Math.max(k,now.base[i]+n);
    });
    return k;
  }
  function slideStops(s){
    return flipPlan(s).count;
  }
  /* how many stops come before this flip book's first advance, or null
     when it is not on this slide at all */
  function flipBase(s,a){
    var plan=flipPlan(s),base=null;
    flipsOn(s).forEach(function(p){if(p.a===a) base=plan.base[p.i];});
    return base;
  }
  /* the same question for anything that steps, charts included */
  function stepBase(s,a){
    var plan=flipPlan(s),base=null;
    steppersOn(s).forEach(function(p){if(p.a===a) base=plan.base[p.i];});
    return base;
  }
  /* How many series are showing right now. Read off the one cursor, never
     stored beside it, as flipAtNow does. When the chart first appears,
     revealCount===base and this is 0: the skeleton alone, axes and
     gridlines and nothing plotted. Each stop after that adds one series.
     Outside playback a chart is simply whole. */
  function chartSeriesShown(s,a){
    var n=chartSeriesCount(a);
    if(!n||!(a.anim&&a.anim.by==='series')) return n;
    if(mode!=='view') return n;
    var base=stepBase(s,a);
    if(base==null) return n;
    return Math.max(0,Math.min(n,revealCount-base));
  }
  /* which frame this flip book is showing right now. In the editor that is
     wherever you left its arrows; in playback it is read off revealCount,
     with each flip book on the slide consuming its own frames in reading
     order. */
  /* Where in the walk. The flip book's stop index, which is the figure
     number only when nothing walks beside it. a.at and flipForce are both
     walk indices, so there is one cursor, not two. */
  function flipStepNow(s,a){
    var walk=flipWalk(s,a),last=Math.max(0,walk.length-1);
    if(flipForce!=null){
      if(slideBook(s)===a) return Math.max(0,Math.min(last,flipForce));
      return Math.max(0,Math.min(last,a.at||0));
    }
    /* a book turning with bullets that have clicks of their own is on the
       page of the last bullet to arrive */
    function synced(cursor){
      var plan=flipPlan(s),hit=null;
      flipsOn(s).forEach(function(p){
        if(p.a===a&&plan.syncStops[p.i]) hit=plan.syncStops[p.i];});
      if(!hit) return null;
      var n=hit.filter(function(sp){return sp!=null&&sp<cursor;}).length;
      return Math.max(0,Math.min(last,n-1));
    }
    if(mode!=='view'){
      /* the editor at a stop of the story reads the story's cursor the way
         the show reads its own */
      if(typeof storyAt==='number'){
        var sy=synced(storyAt); if(sy!=null) return sy;
        var sb=flipBase(s,a);
        if(sb==null) return 0;
        return Math.max(0,Math.min(last,storyAt-sb));
      }
      return Math.max(0,Math.min(last,a.at||0));
    }
    var sv=synced(revealCount); if(sv!=null) return sv;
    var base=flipBase(s,a);
    if(base==null) return 0;
    return Math.max(0,Math.min(last,revealCount-base));
  }
  /* Which page a walking text book is on. The flip book's stop names a
     (figure, slot) pair; this book's pages for that figure are taken in
     order and the slot picks one, holding the last when it has fewer than
     the slot asks for. -1 means it has nothing to say about this figure
     and must not be on screen, which is different from simply running out
     of pages: stale words beside a new figure would be wrong. */
  function pagePos(s,fb,a){
    var walk=flipWalk(s,fb);
    if(!walk.length) return 0;
    var d=flipStepNow(s,fb);
    var at=walk[Math.max(0,Math.min(walk.length-1,d))];
    if(!at) return 0;
    var mine=[];
    pageFigs(s,fb,a).forEach(function(f,j){if(f===at.k) mine.push(j);});
    if(!mine.length) return -1;
    return mine[Math.min(mine.length-1,at.j)];
  }
  /* Which page a text box is showing. -1 when it walks with a flip book
     that is standing on a figure it has no page for. */
  function textAt(s,a){
    var n=textPages(a).length,last=Math.max(0,n-1);
    if(n<2) return 0;
    var fb=a.fb?flipById(s,a.fb):null;
    if(fb){
      var p=pagePos(s,fb,a);
      return p<0?-1:Math.max(0,Math.min(last,p));
    }
    if(flipForce!=null&&slideBook(s)===a)
      return Math.max(0,Math.min(last,flipForce));
    if(mode!=='view') return Math.max(0,Math.min(last,a.at||0));
    var base=stepBase(s,a);
    if(base==null) return 0;
    return Math.max(0,Math.min(last,revealCount-base));
  }
  /* The slide's book: the one thing an exported page is a page of. A
     flip book when there is one -- the figure is the spine and the words
     walk beside it -- otherwise a text book turning its own pages. One
     force variable for both, because two would be two cursors. */
  function slideBook(s){
    var fl=flipsOn(s)[0];
    if(fl) return fl.a;
    var tb=null;
    ((s&&s.annots)||[]).forEach(function(x){
      if(!tb&&x&&x.k==='text'&&!x.fb&&textPages(x).length>1) tb=x;});
    return tb;
  }
  /* how many pages the slide's book turns -- the number of output pages
     this slide explodes into */
  function bookWalk(s){
    var b=slideBook(s);
    if(!b) return [];
    if(b.k==='flip') return flipWalk(s,b);
    return textPages(b).map(function(_,j){return {k:0,j:j};});
  }
  /* Page f of the slide's book as a slide of its own: the clicks that are
     made while it is up, [from, to), counted in the show's stops. The click
     that turns to the next page is on neither. Null when the slide has no
     book that turns. */
  function bookPageClicks(s,f){
    var b=slideBook(s),i=((s&&s.annots)||[]).indexOf(b),n=bookWalk(s).length;
    if(f==null||i<0||n<2) return null;
    var plan=flipPlan(s),hits=plan.syncStops[i];
    if(hits) hits=hits.filter(function(x){return x!=null;})
      .sort(function(x,y){return x-y;});
    else if(plan.base[i]==null) return null;
    function at(k){
      if(k<=0) return 0;
      if(k>=n) return Infinity;
      if(hits) return k<hits.length?hits[k]+1:Infinity;
      return plan.base[i]+k;
    }
    var a=at(f);
    return [a===Infinity?plan.count:a,at(f+1)-1];
  }
  function flipAtNow(s,a){
    var fr=flipFrames(a),last=Math.max(0,fr.length-1);
    return Math.max(0,Math.min(last,flipFigAt(s,a,flipStepNow(s,a))));
  }
  /* is this item's frame the one showing? An item with no binding always
     shows, and so does one whose flip book has been deleted or whose frame
     no longer exists: every unresolvable binding fails open, since an item
     that silently becomes invisible forever is worse than one shown too
     often. */
  function flipShowsFrame(s,a,at){
    if(!a||!a.fb) return true;
    /* A text book is not hidden by its tie. The tie turns its pages, so the
       box is always up and a.fbm means nothing to it; whether it has
       anything to say about the figure showing is a separate question,
       asked by textAt and answered in the hide pass. Gated on more than one
       page, so older ties behave as before. */
    if(a.k==='text'&&textPages(a).length>1) return true;
    var fb=flipById(s,a.fb); if(!fb) return true;
    var fr=flipFrames(fb); if(!fr.length) return true;
    var f=a.fbf||0; if(f>=fr.length) return true;
    var m=a.fbm||'only';
    if(m==='from') return at>=f;      /* appears here and stays up */
    if(m==='until') return at<=f;     /* here and everything before it */
    return at===f;                    /* just this one */
  }
  /* the same question against the frame showing now. Split from the above
     because the exporter has to ask it about a frame that is not the one
     on screen — that is what lets one flip book become several pages. */
  function flipShows(s,a){
    if(!a||!a.fb) return true;
    var fb=flipById(s,a.fb); if(!fb) return true;
    return flipShowsFrame(s,a,flipAtNow(s,fb));
  }
  var FLIP_MODES=[['only','Just this figure'],
    ['from','This figure and every one after'],
    ['until','This figure and every one before']];
  /* ---- Tying to a moment, not only to a page ----
     Flip-book pages are tied by a.fb / a.fbf / a.fbm above. A chart built
     by series is the second thing on a slide that steps, and the same idea
     has to work for it: "this line appears when the treatment line does".

     Stored shape: one optional object rather than a second trio of flat
     keys:

         a.tie = {to:'series', id:<the chart's oid>, at:<the series NAME>,
                  m:'from'|'only'|'until'}

     `to` names what kind of stop is pointed at, so a third stepper adds a
     value rather than three more keys. `id` is the chart's `oid`, never its
     index, because every paste, delete and Bring forward splices s.annots
     (as flipId also argues). `at` is the series name, never its index:
     chartResyncAll replaces a.series wholesale on a refresh and matches by
     name to carry colour across, so a tie keyed the same way survives a
     column being added, removed or reordered upstream.

     The flip tie keeps its older keys (flipRemap, tieSel, renderTiePanel,
     pptxItems and the pinned bytes of the rendered page all read a.fb). A
     deck is a file people hand each other, and an older build ignores a
     key it does not know, so a.tie fails open there, whereas a flip tie
     rewritten into a.tie would silently show every caption on every
     figure. `stepShows` is the one predicate both answer to. */
  /* set by buildPrintRoot for the length of an export. See seriesShows. */
  var printAll=0;
  /* A series build is cumulative where frames are exclusive (series 1 is
     still on the axes when series 2 lands), so the three modes mean
     slightly different things here, and 'from' rather than 'only' is the
     sensible default. Listed first because these rows are read in order. */
  var SERIES_MODES=[['from','This series and every one after'],
    ['only','Just this series'],
    ['until','This series and every one before']];
  var SERIES_TIPS={
    from:'Arrives with the series and stays.',
    only:'Shows only while the series is the newest.',
    until:'Shows from the start and goes when the next series arrives.'};
  /* an annot on this slide by its durable name. Slide-scoped on purpose:
     ensureOids de-duplicates within a slide only, so a chart dragged to
     another slide stops resolving here -- which is the fail-open case
     below rather than a wrong answer. */
  function annotByOid(s,id){
    var hit=null;
    ((s&&s.annots)||[]).forEach(function(x){
      if(!hit&&x&&x.oid===id) hit=x;});
    return hit;
  }
  /* the tie, or null. Validated in one place rather than at each call
     site, because a hand-edited deck can carry anything at all. */
  function seriesTie(a){
    var t=a&&a.tie;
    if(!t||t.to!=='series') return null;
    if(typeof t.id!=='string'||!t.id) return null;
    if(typeof t.at!=='string') return null;
    return t;
  }
  /* series i, against a build that has shown `shown` of them so far */
  function seriesShowsAt(i,shown,m){
    if(m==='only') return shown===i+1;    /* while it is the newest */
    if(m==='until') return shown<=i+1;    /* up to and including it */
    return shown>=i+1;                    /* from it onwards */
  }
  function seriesShows(s,a){
    var t=seriesTie(a); if(!t) return true;
    /* The editor and the exported page show every moment at once, so
       neither is a moment this can be measured against.
       Editor: a chart is whole there by design and there is no series
       cursor to step, so a series tie behaves like a build: fully drawn
       while editing, held back only in playback.
       Export: buildPrintRoot renders with mode='view' and
       revealCount=99999, which reads as the last stop, so without printAll
       every 'only' and 'until' item would be missing from the PDF and the
       standalone HTML. A flip book answers that by exploding into one page
       per frame; a chart exports as one plot and cannot, so it fails open
       here. */
    if(mode!=='view'||printAll) return true;
    /* Every unresolvable binding fails open, as in flipShowsFrame: the
       chart was deleted or moved to another slide, what resolved is no
       longer a chart, the build was turned off, or the series was dropped
       or renamed by a data refresh. Every one of them shows. */
    var ch=annotByOid(s,t.id);
    if(!ch||ch.k!=='chart') return true;
    if(!(ch.anim&&ch.anim.by==='series')) return true;
    var i=chartSeriesNames(ch).indexOf(t.at);
    if(i<0) return true;
    return seriesShowsAt(i,chartSeriesShown(s,ch),t.m||'from');
  }
  /* Is this item's moment the one on screen? One question for every kind
     of tie, so the hide pass in renderAnnots cannot learn about a new
     stepper and forget an old one. flipShows already returns true for an
     item with no a.fb. */
  function stepShows(s,a){
    if(typeof mkShows==='function'&&!mkShows(s,a)) return false;
    return flipShows(s,a)&&seriesShows(s,a)&&!animGone(s,a);
  }
  /* does this item point at any moment at all -- the fast path the hide
     pass takes on the ordinary item, which is nearly every item */
  function stepTied(a){
    if(typeof mkOf==='function'&&mkOf(a)) return true;
    return !!(a&&(a.fb||seriesTie(a)||animOut(a)!=null));
  }
  /* step a flip book's arrows. In playback the frames are stops in the one
     playback sequence, so an arrow moves the talk — otherwise the arrow
     and the space bar would disagree about where you are. */
  function flipStep(idx,d){
    var s=pres.slides[cur],a=((s&&s.annots)||[])[idx];
    if(!a||a.k!=='flip') return;
    /* by a stop, not by a figure: with words walking beside the book,
       one press of the arrow turns the page and the next one brings the
       next figure. Stepping by figure would skip every paragraph. */
    flipGo(idx,flipStepNow(s,a)+d);
  }
  /* stepping a text book's own pages, when nothing else is driving it.
     Same shape as flipStep/flipGo and for the same reason: in playback
     the pages are stops in the one sequence, so an arrow moves the talk
     -- otherwise the arrow and the space bar would disagree about where
     you are. */
  /* ---- Making a book out of a box ----
     Appending parks the editor on the new page and returns its index so
     the caller can put the caret there. */
  function textAddPage(idx){
    var s=pres.slides[cur],a=((s&&s.annots)||[])[idx];
    if(!a||a.k!=='text') return null;
    if(!Array.isArray(a.pg)) a.pg=[];
    a.pg.push({t:'',h:''});
    a.at=textPages(a).length-1;
    markDirty();
    return a.at;
  }
  /* ...and the way back. Removing the last remaining extra page takes
     `pg` away entirely, so the box is byte-for-byte an ordinary text box
     again -- a deck should not carry the ghost of a book somebody
     unmade. Page one is never removable: it is a.text, i.e. the box. */
  function textDropPage(idx,n){
    var s=pres.slides[cur],a=((s&&s.annots)||[])[idx];
    if(!a||a.k!=='text'||!Array.isArray(a.pg)) return;
    if(!n||n>a.pg.length) return;
    a.pg.splice(n-1,1);
    if(!a.pg.length) delete a.pg;
    var last=textPages(a).length-1;
    if((a.at||0)>last) a.at=last;
    if(!a.at) delete a.at;
    markDirty();
  }
  /* ---- Which figure a page belongs to ----
     `pageFigs` carries the figure forward, so a page names one only where
     it changes: five pages across three figures is two settings, not five.
     Page one is a special case only in where it is kept: it has no `pg`
     entry, so its figure is `a.fbf`, the key the tie panel has always
     written. */
  function textPageFig(a,n){
    var pg=Array.isArray(a&&a.pg)?a.pg:[];
    if(!n) return (a&&a.fbf!=null)?(a.fbf|0):null;
    var p=pg[n-1];
    return (p&&p.f!=null)?(p.f|0):null;
  }
  function textPageFigSet(a,n,fig){
    if(!a) return;
    if(fig==null){
      if(!n) delete a.fbf;
      else if(Array.isArray(a.pg)&&a.pg[n-1]) delete a.pg[n-1].f;
    } else if(!n){
      a.fbf=fig|0;
    } else if(Array.isArray(a.pg)&&a.pg[n-1]){
      a.pg[n-1].f=fig|0;
    }
    markDirty();
  }
  function textStep(idx,d){
    var s=pres.slides[cur],a=((s&&s.annots)||[])[idx];
    if(!a||a.k!=='text') return;
    textGo(idx,Math.max(0,textAt(s,a))+d);
  }
  function textGo(idx,to){
    var s=pres.slides[cur],a=((s&&s.annots)||[])[idx];
    if(!a||a.k!=='text') return;
    var n=textPages(a).length;
    if(n<2||(a.fb&&flipById(s,a.fb))) return;
    to=Math.max(0,Math.min(n-1,to));
    if(mode==='view'){
      var base=stepBase(s,a);
      if(base==null) return;
      revealCount=base+to;
      renderSlide(true);presenterSync();
      advStepped();
      if(typeof narrStepped==='function') narrStepped();
      return;
    }
    a.at=to;
    /* markDirty(true): turning your own pages to read them is not an
       edit and must not fill the undo stack */
    markDirty(true);renderSlide();renderFlipPane();
  }
  /* Straight to a figure. One button per figure jumps and the arrows step,
     and both land here: a jump that meant anything the arrows did not
     would be a second cursor. */
  function flipGo(idx,to){
    var s=pres.slides[cur],a=((s&&s.annots)||[])[idx];
    if(!a||a.k!=='flip') return;
    /* The walk, not the frame list. A one-figure book with three pages
       of text walking beside it really does step, and `fr.length<2`
       would refuse to move it. */
    var walk=flipWalk(s,a);
    if(walk.length<2) return;
    to=Math.max(0,Math.min(walk.length-1,to));
    if(mode==='view'){
      var base=flipBase(s,a);
      if(base==null) return;
      revealCount=base+to;
      renderSlide(true);presenterSync();
      advStepped();
      if(typeof narrStepped==='function') narrStepped();
      return;
    }
    a.at=to;
    /* markDirty(true): flipping through your own figures to look at them
       is not an edit and must not fill the undo stack */
    markDirty(true);renderSlide();renderFlipPane();
  }
  function slideBuildIdx(s){
    var arr=[];
    (s&&s.annots||[]).forEach(function(a,i){if(a&&a.anim) arr.push(i);});
    arr.sort(function(x,y){
      return ((s.annots[x].anim.order||0)-(s.annots[y].anim.order||0));});
    return arr;
  }
  /* a build "step" is one click. It is usually a distinct anim.order --
     items sharing an order appear together -- but a text box that
     arrives a piece at a time (17-text-builds.js) spends several clicks
     on one order, because anim.order is per-annotation and the whole
     ordering algebra above is built on that.
     Returns {map: order->first step of that order, sub: order->how many
     clicks it costs, last: order->its last step, count: every click}. */
  function slideBuildSteps(s){
    /* The one gate. Everything downstream reads this: flipPlan counts its
       stops from it, so the space bar walks straight to the next slide, and
       the reveal pass returns early when a build's step is missing from
       `map`, so nothing is held back. mode==='view' only, so the editor and
       the filmstrip's build mark keep telling the truth about what the deck
       contains. */
    if(talkNoBuilds&&mode==='view')
      return {map:{},sub:{},last:{},count:0};
    /* a board has no animation, and neither does a logbook: an object
       carried in from a slide keeps its build but never waits for a click
       there */
    if(typeof presKind==='function'&&presKind(pres))
      return {map:{},sub:{},last:{},count:0};
    var seen={},show=(mode==='view');
    (s&&s.annots||[]).forEach(function(a){
      /* a hidden object is not on the slide, so it claims no click;
         otherwise the show would stop on nothing */
      if(!a||!a.anim||a.hide) return;
      /* the widest claim on an order wins: two boxes on one build, one of
         them split four ways, is four clicks and the other box arrives on
         the first. A box whose pieces were given clicks of their own
         (anim.parts) claims one click on each of those orders instead;
         pieceClaims says which. */
      /* an empty slot claims no click in the show (emptySlot) */
      if(show&&emptySlot(a)) return;
      pieceClaims(a).forEach(function(c){
        var need=c.sub+1;
        if(!(c.o in seen)||need>seen[c.o]) seen[c.o]=need;});});
    /* An exit is a claim on a stop too. Usually it lands on a build that
       already exists (the click the replacement arrives on) and this
       changes nothing. It matters for the last one: "goes on one more
       click at the end" has to be a click, or the slide would end while the
       object was still there. */
    (s&&s.annots||[]).forEach(function(a){
      if(!a||a.hide) return;
      if(show&&emptySlot(a)) return;
      var o=animOut(a);
      if(o!=null&&!(o in seen)) seen[o]=1;
      /* a split flip book's page turns, as pieces claim theirs, and what
         an object turns into once that is split */
      flipTurnClaims(s,a).concat(a.states?stepClaims(a):[])
        .forEach(function(c){
        var need=c.sub+1;
        if(!(c.o in seen)||need>seen[c.o]) seen[c.o]=need;});
      /* and a focus, which is a click of its own in the same way */
      animFocuses(a).forEach(function(q){
        if(!(q.f.at in seen)) seen[q.f.at]=1;});
      /* and a path it moves along */
      if(typeof animPaths==='function') animPaths(a).forEach(function(o){
        if(!(o.p.at in seen)) seen[o.p.at]=1;});});
    var keys=Object.keys(seen).map(Number).sort(function(x,y){return x-y;});
    var map={},sub={},last={},at=0;
    keys.forEach(function(o){
      map[o]=at;sub[o]=seen[o];at+=seen[o];last[o]=at-1;});
    return {map:map,sub:sub,last:last,count:at};
  }
  /* An empty slot claims no click in the show. A placeholder's words and an
     empty frame are drawn only while editing, so an entrance on one (which
     a deck's animation rule gives every new slide's slots) would be a click
     on which nothing appears. Editing still counts it, so the badge and the
     pane show the click it takes once filled in. */
  function emptySlot(a){
    return !!a&&((a.k==='text'&&!!a.ph)||(a.k==='cell'&&!a.ref));
  }
  /* ordered list of steps for the animation pane: [{order, items:[idx,…]}] */
  function animSeq(s){
    var by={},order=[];
    (s&&s.annots||[]).forEach(function(a,i){
      if(a&&a.anim&&!a.hide){var o=a.anim.order||0;
        if(!by[o]){by[o]=[];order.push(o);}by[o].push(i);}});
    order.sort(function(x,y){return x-y;});
    return order.map(function(o){return {order:o,items:by[o]};});
  }
  function nextAnimOrder(s){
    var mx=-1;(s&&s.annots||[]).forEach(function(a){
      /* an object with no entrance still claims the click its exit or focus
         is on, or two exits could be handed the same click and a later
         entrance could land on a focus's click */
      if(!a) return;
      if(a.anim&&(a.anim.order||0)>mx) mx=a.anim.order||0;
      /* a piece on a click of its own claims that order too */
      if(a.anim) pieceClaims(a).forEach(function(c){if(c.o>mx) mx=c.o;});
      /* an exit claims an order too, or asking twice for "on one more click
         at the end" would hand out the same number twice and the second
         object would leave on the first one's click */
      var o=animOut(a); if(o!=null&&o>mx) mx=o;
      flipTurnClaims(s,a).concat(a.states?stepClaims(a):[])
        .forEach(function(c){if(c.o>mx) mx=c.o;});
      animFocuses(a).forEach(function(q){if(q.f.at>mx) mx=q.f.at;});
      if(typeof animPaths==='function') animPaths(a).forEach(function(q){
        if(q.p.at>mx) mx=q.p.at;});});
    return mx+1;
  }
  /* The order an entrance these objects are given goes on: one more click at
     the end, or, where one of them leaves already, a click of its own put in
     before that. */
  function arriveOrder(s,list){
    var at=null;
    list.forEach(function(a){
      var o=a&&!a.anim?animOut(a):null;
      if(o!=null&&(at==null||o<at)) at=o;});
    if(at==null) return nextAnimOrder(s);
    animOrders(s.annots,function(v){return v>=at?v+1:v;});
    return at;
  }
  /* Some things arrive on other clicks now (`was`: the list of clicks
     before). One that left before it would come leaves all the same: with
     what came on that click, where that is later still, or else on one more
     click at the end. */
  function leaveAfter(s,was){
    was.forEach(function(c){
      var end=null;
      c.forEach(function(q){
        var a=(s.annots||[])[q.i],at=null;
        if(q.k!=='out'||!a||!a.anim||animOut(a)!=null) return;
        c.forEach(function(w){
          var p=(w.k==='in'||w.k==='p')&&pieceClaims(s.annots[w.i])[w.j|0];
          if(p&&p.o>(a.anim.order||0)&&(at==null||p.o<at)) at=p.o;});
        if(at==null) at=end!=null?end:(end=nextAnimOrder(s));
        animOutPut(a,at);
      });
    });
  }
  /* every order these objects have a claim on, given to `fn`, which says
     what it is from now on */
  function animOrders(list,fn){
    function to(v){return typeof v==='number'?fn(v):v;}
    list.forEach(function(a){
      if(!a) return;
      if(a.anim){
        a.anim.order=to(a.anim.order||0);
        if(Array.isArray(a.anim.parts)) a.anim.parts=a.anim.parts.map(to);
      }
      if(typeof a.out==='number') a.out=to(a.out);
      if(a.outfx&&a.outfx.at!=null) a.outfx.at=to(a.outfx.at);
      [].concat(a.focus||[]).forEach(function(f){
        if(f&&typeof f==='object') f.at=to(f.at);});
      if(Array.isArray(a.pgAt)) a.pgAt=a.pgAt.map(to);
      if(Array.isArray(a.states)) a.states.forEach(function(st){
        if(st&&st.at!=null) st.at=to(st.at);});
      if(Array.isArray(a.paths)) a.paths.forEach(function(p){
        if(p) p.at=to(p.at);});
    });
  }
  /* What is new to a slide, copied or from another one, takes clicks after
     its last: what shared a click shares one again, and what came first
     comes first. How it all moves is kept, and the copies of what moves
     together move together. Before they are put on the slide. */
  function animAnew(s,list){
    var from=nextAnimOrder(s),at=[],gs={};
    animOrders(list,function(v){
      if(at.indexOf(v)<0) at.push(v);
      return v;});
    at.sort(function(x,y){return x-y;});
    animOrders(list,function(v){return from+at.indexOf(v);});
    list.forEach(function(a){
      if(a&&Array.isArray(a.paths)) a.paths.forEach(function(p){
        if(p&&p.g) (gs[p.g]||(gs[p.g]=[])).push(p);});});
    Object.keys(gs).forEach(function(g){
      var mark='m'+Math.random().toString(36).slice(2,8);
      gs[g].forEach(function(p){
        if(gs[g].length>1) p.g=mark; else delete p.g;});});
  }
  /* ---- A piece on a click of its own ----
     A box built in pieces would otherwise spend a block of consecutive
     clicks on its one anim.order, with nothing else able to sit inside the
     block, so a photo meant for the first bullet could only arrive after
     the last.

     `a.anim.parts` is an optional list of build orders, one per piece:
     piece j arrives on the click of order parts[j]. It shares that click
     with anything else on the same order (the photo beside its bullet),
     and other builds can sit between two pieces. Absent, it is the plain
     block: every piece on anim.order, one sub-click each, which is what
     pieceClaimsN returns for it.

     A piece the list does not reach (a bullet typed after the clicks were
     arranged) takes a click of its own straight after the last piece it
     does name.

     anim.order stays the box's own arrival, its earliest piece, so every
     reader that asks when the box arrives (the badge, Layers, Start, the
     .pptx writer) is unchanged. timelineWrite keeps it so. */
  /* PURE, and lifted out by the tests: the {o: order, sub: click within
     that order's block} of each of n pieces */
  function pieceClaimsN(anim,n){
    var o0=(anim&&anim.order)||0,out=[],j;
    var p=(n>1&&anim&&Array.isArray(anim.parts)&&anim.parts.length)
      ?anim.parts:null;
    if(!p){for(j=0;j<n;j++) out.push({o:o0,sub:j});return out;}
    var last=o0,P=Math.min(p.length,n);
    for(j=0;j<P;j++){
      var v=p[j];
      /* a hand-edited hole joins the piece before it rather than
         inventing an order nobody chose */
      if(typeof v!=='number'||!isFinite(v)||v<0) v=last;
      out.push({o:v,sub:0});last=v;
    }
    for(j=P;j<n;j++) out.push({o:last,sub:j-P+1});
    return out;
  }
  /* the box has been given clicks per piece, not the old block */
  function piecePartsOf(a){
    var p=a&&a.anim&&a.anim.parts;
    return (Array.isArray(p)&&p.length&&pieceClaims(a).length>1)?p:null;
  }
  function pieceClaims(a){
    if(!a||!a.anim) return [];
    var n=(typeof pieceCount==='function')?pieceCount(a)
      :(textBy(a)?textPieceCount(a):1);   /* panels count too */
    return pieceClaimsN(a.anim,n);
  }
  /* the build step each piece lands on */
  function pieceSteps(steps,a){
    return pieceClaims(a).map(function(c){
      var b=steps.map[c.o];
      return b==null?null:b+c.sub;
    });
  }
  /* The slide as a list of clicks. clicks[b] is everything that happens on
     build step b: {i, k:'in'} an entrance, {i, k:'p', j} piece j of a box,
     {i, k:'out'} an exit, {i, k:'focus', j} its j-th focus, {i, k:'path',
     j} its j-th motion path, {i, k:'page', j} a split flip book's (j+1)-th
     page turn, {i, k:'step', j} the (j+1)-th click on which an object that
     is split turns into something else. The pane, the Story and Start all
     rearrange this list (timelineAll, for what an object turns into) and
     hand it to timelineWrite, so there is one way to move a click and it
     keeps parts, exits and focuses in step. */
  function timelineOf(s){
    var steps=slideBuildSteps(s),clicks=[],k;
    for(k=0;k<steps.count;k++) clicks.push([]);
    function put(b,cl){if(b!=null&&clicks[b]) clicks[b].push(cl);}
    ((s&&s.annots)||[]).forEach(function(a,i){
      if(!a||a.hide) return;
      if(a.anim){
        var cs=pieceClaims(a);
        if(cs.length>1) cs.forEach(function(c,j){
          var b=steps.map[c.o];
          put(b==null?null:b+c.sub,{i:i,k:'p',j:j});});
        else put(steps.map[a.anim.order||0],{i:i,k:'in'});
      }
      var o=animOut(a); if(o!=null) put(steps.map[o],{i:i,k:'out'});
      animFocuses(a).forEach(function(q){
        put(steps.map[q.f.at],{i:i,k:'focus',j:q.j});});
      /* (a move that brings the object in is its entrance, not one more) */
      if(typeof animPaths==='function') animPaths(a).forEach(function(q){
        if(!(q.p.in&&a.anim)) put(steps.map[q.p.at],{i:i,k:'path',j:q.j});});
      flipTurnClaims(s,a).forEach(function(c,j){
        var b=steps.map[c.o];
        put(b==null?null:b+c.sub,{i:i,k:'page',j:j});});
      if(a.states) stepClaims(a).forEach(function(c,j){
        var b=steps.map[c.o];
        put(b==null?null:b+c.sub,{i:i,k:'step',j:j});});
    });
    return clicks;
  }
  /* The same list with every run of steps in it, a click for each, for what
     shows the clicks and moves them: the Animation pane, the Story, Start.
     A run is still one when it is written back with nothing in between
     (stepRuns).
       {tl, plan: flipPlan's, stop: the stop each click of it is,
        pre, anch, tail: the runs that are not in it, by the click of `tl`
        they come before or after, or after all of them. `open` is on one
        of which only the start is left, a chart's series}
     A flip book's pages, a chart's series, a code box's steps are such
     runs. What an object turns into stays one only where that comes before
     one of those: then no list of clicks could say so. */
  function timelineAll(s){
    var plan=flipPlan(s),
      out={tl:[],plan:plan,stop:[],pre:{},anch:{},tail:[]};
    function can(p){
      return !!p.a.states&&chsClicks(p.a)>0&&!stepSplit(p.a);}
    function open(p){
      (plan.turns[p.i]||[]).forEach(function(sp,j){
        out.tl.push([{i:p.i,k:'step',j:j}]);out.stop.push(sp);});
      p.open=true;
    }
    /* before a click, and after the last, those that are not in the list
       are the later ones */
    function first(list){
      var n=0;
      while(n<list.length&&can(list[n])) open(list[n++]);
      return list.slice(n);
    }
    timelineOf(s).forEach(function(c,b){
      var rest=first(plan.pre[b]||[]),runs=plan.anch[b]||[],n=runs.length;
      if(rest.length) out.pre[out.tl.length]=rest;
      out.tl.push(c);out.stop.push(plan.stop[b]);
      /* ...and after a click the earlier ones: a chart's own series, too */
      while(n>0&&can(runs[n-1])&&!(runs[n]&&chsLead(runs[n].a))) n--;
      rest=runs.slice(0,n+(runs[n]&&chsLead(runs[n].a)?1:0));
      if(rest.length) out.anch[out.tl.length-1]=rest;
      runs.slice(n).forEach(open);
    });
    out.tail=first(plan.tail);
    return out;
  }
  /* PURE. One claim -- clicks[c][x] -- to click t: 'with' joins it,
     'before' / 'after' gives it a click of its own there. Indices are
     the list as it stands; an emptied click goes. */
  function tlMove(clicks,c,x,t,how){
    var out=clicks.map(function(cl){return cl.slice();});
    if(!out[c]||!out[c][x]||!out[t]) return out;
    var it=out[c].splice(x,1)[0];
    if(how==='with') out[t].push(it);
    else out.splice(how==='after'?t+1:t,0,[it]);
    return out.filter(function(cl){return cl.length;});
  }
  /* PURE. A whole click to another place, or onto another click */
  function tlMoveClick(clicks,f,t,how){
    var out=clicks.map(function(cl){return cl.slice();});
    if(f===t||!out[f]||!out[t]) return out;
    var moving=out[f];out[f]=[];
    if(how==='with') out[t]=out[t].concat(moving);
    else out.splice(how==='after'?t+1:t,0,moving);
    return out.filter(function(cl){return cl.length;});
  }
  /* PURE. How many of the clicks straight after click c have nothing on
     them but what the things that arrive on it turn into: they go along
     when it moves. `x`: one claim of it, or none for all it has. */
  function tlRun(clicks,c,x){
    var n=0,on=(x==null?clicks[c]||[]:[(clicks[c]||[])[x]])
      .filter(function(q){return q&&q.k==='in';});
    while(on.length&&clicks[c+n+1]&&clicks[c+n+1].every(function(q){
      return q.k==='step'&&on.some(function(o){return o.i===q.i;});})) n++;
    return n;
  }
  /* PURE. tlMove, or tlMoveClick with no `x`, and those clicks with it,
     straight after it still */
  function tlMoveRun(clicks,c,x,t,how){
    var n=tlRun(clicks,c,x),me=(clicks[c]||[])[x|0],all=clicks.slice(),run,
      out;
    if(n&&t>c&&t<=c+n) return all;       /* onto its own: it stays */
    run=all.splice(c+1,n);
    if(t>c) t-=n;
    out=x==null?tlMoveClick(all,c,t,how):tlMove(all,c,x,t,how);
    out.some(function(l,k){
      if(l.indexOf(me)<0) return false;
      out.splice.apply(out,[k+1,0].concat(run));
      return true;
    });
    return out;
  }
  /* PURE. Nothing leaves before it has arrived: an exit dragged onto or
     before its object's entrance gets a click of its own straight after
     the object's last piece, and a focus before the arrival joins it --
     rather than being silently ignored by animOut / animFocuses, which is
     what fails open means for a deck but is not what a drag meant. What it
     turns into, and a flip book's next page, comes after it has arrived. */
  function tlFix(clicks){
    var out=clicks.map(function(c){return c.slice();}),first={},last={},bad=[];
    out.forEach(function(c,k){c.forEach(function(cl){
      if(cl.k!=='in'&&cl.k!=='p') return;
      if(!(cl.i in first)) first[cl.i]=k;
      last[cl.i]=k;});});
    out.forEach(function(c,k){
      for(var x=c.length-1;x>=0;x--){
        var cl=c[x];
        if(!(cl.i in first)) continue;
        if(cl.k==='out'&&k<=first[cl.i]
          ||(cl.k==='step'||cl.k==='page')&&k<=last[cl.i])
          bad.push(c.splice(x,1)[0]);
        else if((cl.k==='focus'||cl.k==='path')&&k<first[cl.i]){
          c.splice(x,1);out[first[cl.i]].push(cl);}
      }
    });
    bad.sort(function(p,q){return last[q.i]-last[p.i]
      ||(q.k==='out')-(p.k==='out');})
      .forEach(function(cl){out.splice(last[cl.i]+1,0,[cl]);});
    return out.filter(function(c){return c.length;});
  }
  /* PURE. ...and a mark (48q) is drawn on something that is there: one
     before what it is on has come, or after it has gone, gets a click of
     its own straight after the one or before the other. So does a focus on
     words, or on anything that leaves, and what an object turns into and a
     book's next page, which are never on the click it arrives on or leaves
     on. A move is over by the click on which the first of what goes with
     it leaves. What shared a click stays together. `on`: {the mark,
     'object/its j-th focus', 'object/turn' or 'object/path/its j-th':
     [[the object it is on, which piece of it]]}. */
  function tlMarks(clicks,on){
    var out=clicks.map(function(c){return c.slice();}),at={},gone={},put=[];
    out.forEach(function(c,k){c.forEach(function(cl){
      if(cl.k==='in'||cl.k==='p'&&!(cl.i in at)) at[cl.i]=k;
      if(cl.k==='p') at[cl.i+'/'+cl.j]=k;
      if(cl.k==='out') gone[cl.i]=k;});});
    function most(v){return Math.max.apply(null,v);}
    out.forEach(function(c,k){
      var move={};
      for(var x=c.length-1;x>=0;x--){
        var cl=c[x],turn=cl.k==='step'||cl.k==='page',path=cl.k==='path',
          h=cl.k==='in'?on[cl.i]:cl.k==='focus'?on[cl.i+'/'+cl.j]
          :turn?on[cl.i+'/turn']:path?on[cl.i+'/path/'+cl.j]:null;
        if(!h) continue;
        var from=most(h.map(function(q){
          var v=at[q[0]+'/'+q[1]];
          if(v==null) v=at[q[0]];
          return v==null?-1:v;}));
        var to=(path?Math.min:Math.max).apply(null,h.map(function(q){
          return q[0] in gone?gone[q[0]]:Infinity;}));
        var n=path?(k>to?to:null)
          :k<from||turn&&k===from?from+1:k>=to&&to>from?to:null;
        if(n!=null) (move[n]||(move[n]=[])).unshift(c.splice(x,1)[0]);
      }
      Object.keys(move).forEach(function(n){
        put.push({n:+n,k:k,c:move[n]});});
    });
    put.sort(function(p,q){return q.n-p.n||q.k-p.k;})
      .forEach(function(q){out.splice(q.n,0,q.c);});
    return out.filter(function(c){return c.length;});
  }
  /* PURE. The list as it can be: what is moved by the one may have to be by
     the other, an exit that goes back after its entrance and a focus that
     has to come before it */
  function tlRight(clicks,on){
    for(var n=0,was;n<9;n++){
      was=JSON.stringify(clicks);
      clicks=tlFix(on?tlMarks(clicks,on):clicks);
      if(JSON.stringify(clicks)===was) break;
    }
    return clicks;
  }
  /* PURE. The list once everything on the slide arrives anew. `now`: the
     clicks things arrive on from now on; `was`: the list before. What else
     was on a click, an exit, a focus, a move, is on the click of what
     arrived there, the first of them to come; where that is too soon for
     it, or nothing arrived there, it has a click of its own after what came
     before. */
  function tlAnew(was,now){
    var at={},end={},put=[],behind=-1,out=now.map(function(c,k){
      c.forEach(function(q){
        if(!(q.i in at)) at[q.i]=k;
        at[q.i+'/'+(q.j|0)]=end[q.i]=k;});
      return c.slice();});
    was.forEach(function(c,k){
      var own=[],to=Infinity,here={};
      c.forEach(function(q){
        if(q.k!=='in'&&q.k!=='p'||!(q.i in at)) return;
        var n=at[q.i+'/'+(q.j|0)];
        if(n==null) n=at[q.i];
        here[q.i]=n;to=Math.min(to,n);behind=Math.max(behind,n);});
      c.forEach(function(q){
        if(q.k==='in'||q.k==='p') return;
        var e=q.i in end?end[q.i]:-1;
        if(q.k!=='out'&&q.i in here) out[here[q.i]].push(q);
        else if(to<Infinity&&e<to) out[to].push(q);
        else {own.push(q);behind=Math.max(behind,e);}
      });
      if(own.length) put.push({n:behind+1,k:k,c:own});
    });
    put.sort(function(p,q){return q.n-p.n||q.k-p.k;})
      .forEach(function(p){out.splice(p.n,0,p.c);});
    return out.filter(function(c){return c.length;});
  }
  /* Every object of the slide arrives anew, in reading order: on a click of
     its own, and a piece at a time where it comes in pieces, or with `one`
     all of them on one. `dress` is given the entrance there is and says what
     it is from now on. How many objects that was. */
  function animDeal(s,one,dress){
    var ord=orderedIdx(s),now=one?[[]]:[],was;
    ord.forEach(function(i){tlJoin(s.annots[i]);});
    was=timelineOf(s);
    ord.forEach(function(i){
      var a=s.annots[i],n;
      a.anim=dress(a.anim||{type:'fade'});
      a.anim.order=0;
      delete a.anim.parts;
      n=pieceClaims(a).length;
      if(one) now[0].push({i:i,k:'in'});
      else for(var j=0;j<n;j++) now.push([n>1?{i:i,k:'p',j:j}:{i:i,k:'in'}]);
    });
    timelineWrite(s,tlAnew(was,now));
    return ord.length;
  }
  /* Writes a list of clicks back: click k is order k, for everything. A box
     whose pieces ended up on consecutive clicks with nothing else on the
     later ones goes back to a plain block (no `parts`), so a deck only
     carries the list when it says something. The same goes for what an
     object turns into. */
  function timelineWrite(s,clicks){
    clicks=tlRight(clicks,typeof mkTies==='function'?mkTies(s):null);
    var per={},split=[];
    clicks.forEach(function(c,k){c.forEach(function(cl){
      var r=per[cl.i]||(per[cl.i]={p:[],inn:null,out:null});
      if(cl.k==='p') r.p[cl.j]=k;
      else if(cl.k==='in') r.inn=k;
      else if(cl.k==='out') r.out=k;
      else if(cl.k==='focus') (r.focus||(r.focus={}))[cl.j|0]=k;
      else if(cl.k==='path') (r.path||(r.path={}))[cl.j]=k;
      else if(cl.k==='page') (r.pg||(r.pg=[]))[cl.j]=k;
      else if(cl.k==='step') (r.st||(r.st=[])).push(k);
    });});
    Object.keys(per).forEach(function(key){
      var i=+key,a=(s.annots||[])[i],r=per[key];
      if(!a) return;
      if(a.anim){
        if(r.p.length){
          var ks=[];
          for(var j=0;j<r.p.length;j++)
            ks.push(r.p[j]!=null?r.p[j]:(j?ks[j-1]:0));
          var block=ks.every(function(k,j){return k===ks[0]+j;})
            &&ks.slice(1).every(function(k){
              return clicks[k].every(function(cl){
                return cl.i===i&&cl.k==='p';});});
          a.anim.order=Math.min.apply(null,ks);
          if(block) delete a.anim.parts; else a.anim.parts=ks;
        } else if(r.inn!=null){
          a.anim.order=r.inn;delete a.anim.parts;
        }
      }
      if(r.out!=null) animOutPut(a,r.out);
      if(r.focus) [].concat(a.focus||[]).forEach(function(f,j){
        if(f&&r.focus[j]!=null) f.at=r.focus[j];});
      if(r.path&&Array.isArray(a.paths)) Object.keys(r.path)
        .forEach(function(j){if(a.paths[j]) a.paths[j].at=r.path[j];});
      if(a.anim&&Array.isArray(a.paths)) a.paths.forEach(function(p){
        if(p&&p.in) p.at=a.anim.order;});
      /* the turns in the order they happen: every turn is the next page,
         so the first to come is page 2 whichever row was moved */
      if(r.pg&&a.k==='flip'){
        var tk=[];
        for(var q=0;q<r.pg.length;q++)
          tk.push(r.pg[q]!=null?r.pg[q]:(q?tk[q-1]:0));
        a.pgAt=tk.sort(function(x,y){return x-y;});
      }
      if(r.st&&a.states){stepWrite(a,r.st);split.push(a);}
    });
    if(split.length) stepRuns(s,split);
    return clicks;
  }
  /* The clicks of what an object turns into, in the order they come: the
     first is the first of its steps, whichever row was moved. Two that are
     on one click now are one run in that click. */
  function stepWrite(a,ks){
    var st=chsOf(a),was=null;
    ks.sort(function(x,y){return x-y;});
    chsGroups(a).forEach(function(g,n){
      var h=st[g[0]],k=ks[n];
      if(!h||typeof h!=='object') h=st[g[0]]={};
      g.slice(1).forEach(function(i){if(st[i]) delete st[i].at;});
      if(k==null) delete h.at;
      else if(k===was){h.on=1;delete h.at;delete h.after;}
      else h.at=was=k;
    });
  }
  /* What happens at each stop of the slide, to be compared */
  function tlSeen(s){
    var plan=flipPlan(s),out=[];
    function put(sp,what){(out[sp]||(out[sp]=[])).push(what);}
    timelineOf(s).forEach(function(c,b){c.forEach(function(cl){
      if(cl.k!=='step') put(plan.stop[b],[cl.i,cl.k,cl.j|0].join());});});
    steppersOn(s).forEach(function(p){
      var n=stopsFor(s,p.a);
      if(p.a.states) n=chsLead(p.a);
      for(var j=0;j<n;j++) put(plan.base[p.i]+j,[p.i,'run',j].join());});
    Object.keys(plan.turns).forEach(function(i){
      plan.turns[i].forEach(function(sp,j){
        put(sp,[i,'step',j].join());});});
    return JSON.stringify(out.map(function(l){return l.sort();}));
  }
  /* These, whose steps have clicks of their own, a run of stops again where
     that comes to the same */
  function stepRuns(s,list){
    var seen=tlSeen(s),n,same;
    do{
      n=list.length;
      list=list.filter(function(a){
        stepAsRun=a;
        try{same=tlSeen(s)===seen;}finally{stepAsRun=null;}
        if(same) stepJoin(a);
        return !same;});
    }while(list.length<n);
  }
  /* what it turns into on clicks one after another, wherever they were */
  function stepJoin(a){
    chsOf(a).forEach(function(st){if(st) delete st.at;});}
  /* ...and a flip book's pages, straight after it arrives */
  function tlJoin(a){
    delete a.pgAt;
    if(a.states) stepJoin(a);
  }
  /* The clicks something could go on: every click after this object's own
     arrival on which something else arrives, bullets included, named by
     what arrives. `now` is the click this object's `kind` claim (the j-th,
     of what it can have several of) is on, or -1. */
  function arrivalClicks(s,idx,kind,j){
    var tl=timelineOf(s),mine=-1,now=-1,list=[];
    tl.forEach(function(c,k){c.forEach(function(cl){
      if(cl.i!==idx) return;
      if((cl.k==='in'||cl.k==='p')&&mine<0) mine=k;
      if(cl.k===kind&&cl.j===j) now=k;});});
    tl.forEach(function(c,k){
      if(k<=mine) return;
      var who=[];
      c.forEach(function(cl){
        if(cl.i===idx) return;
        var a=(s.annots||[])[cl.i];
        if(cl.k==='in') who.push(annotLabel(a));
        else if(cl.k==='p'){
          var w=textBy(a)?textPieces(a)[cl.j]:'';
          who.push(w?('\u2022 '+w):('panel '+(cl.j+1)+' of '+annotLabel(a)));
        }
      });
      if(who.length) list.push({c:k,who:who.join(', ')});
    });
    return {tl:tl,list:list,now:now};
  }
  /* ...and put this object's exit or focus on click c of that list, or
     on a click of its own at the end when c is null */
  function claimSet(s,tl,idx,kind,c,j){
    var me={i:idx,k:kind},next=tl.map(function(cl){
      return cl.filter(function(x){
        return !(x.i===idx&&x.k===kind&&x.j===j);});});
    if(j!=null) me.j=j;
    if(c==null||!next[c]) next.push([me]);
    else next[c].push(me);
    timelineWrite(s,next.filter(function(cl){return cl.length;}));
  }
  /* ---- The walk-through ----
     Five findings, five plots, one sentence each, in order: the commonest
     shape a talk has. Pairs are made in reading order on both sides, using
     the same sweep as the rest of the deck (orderedIdx), so the pairing is
     the one you would make by hand and re-running it after nudging a box
     gives the same answer.

     Never silently truncated: with three sentences against five figures it
     pairs what it can and the toast says what was left over. */
  function walkPairs(s,bookIdx,idxs){
    var bk=(s&&s.annots||[])[bookIdx];
    if(!bk) return null;
    var slots=[];
    if(bk.k==='flip'){
      flipFrames(bk).forEach(function(f,k){slots.push(k);});
    } else if(bk.k==='chart'){
      chartSeriesNames(bk).forEach(function(nm){slots.push(nm);});
    }
    if(!slots.length) return null;
    /* the words in reading order, the book itself never among them */
    var ord=[];
    orderedIdx(s).forEach(function(i){
      if(i!==bookIdx&&idxs.indexOf(i)>=0) ord.push(i);});
    /* anything selected but hidden is skipped by orderedIdx; keep it
       out rather than pairing it invisibly */
    return {kind:bk.k,book:bk,slots:slots,words:ord,
      n:Math.min(slots.length,ord.length)};
  }
  function walkApply(bookIdx,idxs,m){
    var s=pres.slides[cur];
    var w=walkPairs(s,bookIdx,idxs);
    if(!w||!w.n) return;
    ensureOids(s);
    for(var k=0;k<w.n;k++){
      var a=(s.annots||[])[w.words[k]]; if(!a) continue;
      /* one tie replaces the other: an object bound to a figure and to
         a series would be asked two questions with one answer */
      delete a.tie; delete a.fb; delete a.fbf; delete a.fbm;
      if(w.kind==='flip'){
        a.fb=w.book.fid;a.fbf=w.slots[k];a.fbm=m;
      } else {
        a.tie={to:'series',id:w.book.oid,at:w.slots[k],m:m};
      }
    }
    markDirty();renderSlide();renderFilm();
    if(typeof renderSelPane==='function') renderSelPane();
    var left=w.words.length-w.n;
    toast(w.n+' paired up in order'
      +(left?('. '+left+' had nothing to pair with'):''));
  }
  /* ---- Leaving ----
     `a.out` is a build order: the click on which this object goes away
     again. Absent means it stays. A code box's `out` is what its last run
     printed, so its click is with how it leaves, in `a.outfx.at`.

     It lets one picture replace another: A goes on the click B arrives, and
     the Layers pane says so on both rows. It is an order, not a stop,
     because stops shift when a flip book is added anywhere earlier, and a
     swap that drifted apart would be worse than none. */
  function animOut(a){
    if(!a) return null;
    var o=a.k==='code'&&a.outfx&&a.outfx.at!=null?a.outfx.at:a.out;
    if(typeof o!=='number'||!isFinite(o)||o<0) return null;
    /* A peer of `anim`, not part of it. The commonest swap is "this
       picture is simply there, and that one replaces it on the first
       click", and an object that is simply there has no `anim` to hang an
       exit off. Putting the exit inside the entrance would make the
       ordinary case need a click nobody asked for.
       An object that does arrive on a click cannot leave before or on that
       same click: nobody would ever see it. */
    if(a.anim&&o<=(a.anim.order||0)) return null;
    return o|0;
  }
  function animOutPut(a,at){
    if(a.k!=='code'){a.out=at;return;}
    if(typeof a.out==='number') delete a.out;
    (a.outfx||(a.outfx={type:'fade'})).at=at;
  }
  /* The stop it goes on, null when it stays: its own exit, or, for a mark
     (48q), also the click after it came or the one its object goes on */
  function animOutStop(s,a){
    var o=animOut(a),sp=null;
    if(o!=null){
      var st=slideBuildSteps(s).map[o];
      if(st!=null){             /* (the build went: it stays) */
        sp=flipPlan(s).stop[st];
        if(sp==null) sp=st;
      }
    }
    return typeof mkOutStop==='function'?mkOutStop(s,a,sp):sp;
  }
  /* has this object's exit been reached? Editing and export are every
     moment at once, so neither is a moment this can be asked about --
     the same reason seriesShows fails open there. */
  function animGone(s,a){
    if(mode!=='view'||printAll) return false;
    var sp=animOutStop(s,a);
    if(sp==null) return false;
    /* The click it goes on keeps the element, so leaving can be an effect
       rather than a cut: the renderer fades it out there and it is
       opacity:0 and inert from then on. Every later stop drops it for real,
       and so does the every-moment-at-once reading an export takes. */
    return revealCount>sp+1;
  }
  /* ---- A focus is a click of its own ----
     PowerPoint calls these emphasis effects: something already on the
     slide gets a click on which it is the point ("blur everything else",
     "zoom in here", "magnify this box"). Like the exit it is a peer of
     `anim`, not part of it, since the commonest case is a figure that is
     simply there and is wanted in focus three clicks in.

     `a.focus` is one of these, or a list of them:

       at     the order it comes on, which claims a stop as `a.out` does
       fx     what it does, one of FOCUS_FX
       after  seconds: it comes by itself, that long after what is before it
       stay   how many clicks it lasts: 1 when it is left out, and 0 is to
              the end of the slide
       dur    how many seconds a zoom takes
       color  what a glow is in
       t w k  the words it is on, or
       c      the cells of a table, or
       r      the part, all as a mark has them (48q). With none of these it
              is on the whole object

     When it is over the slide is as it was. 48r-focus.js draws them. */
  var FOCUS_FX=[
    ['zoom','Zoom in','The page moves in on the object'],
    ['lens','Magnify','A larger copy floats over the slide'],
    ['spot','Blur the rest','Everything else softens and dims'],
    ['glow','Glow','The object lights up, brighter and dimmer'],
    ['shine','Shine','A band of light crosses the object once'],
    /* for a code box only: on its click the code runs and its output
       appears (53c-code-run.js, cbShowRun). Unlike the others it leaves
       the output behind and puts nothing back on the next click.
       (No apostrophes in here: lift_var, which tests lift this table with,
       reads quotes and not comments.) */
    ['run','Run the code','The code runs and the output appears underneath']];
  /* the ones an object has that can happen, [{j: its place in the list, f}] */
  function animFocuses(a){
    var out=[];
    if(!a||!a.focus) return out;
    [].concat(a.focus).forEach(function(f,j){
      if(!f||typeof f!=='object') return;
      if(typeof f.at!=='number'||!isFinite(f.at)||f.at<0) return;
      if(!FOCUS_FX.some(function(p){return p[0]===f.fx;})) return;
      /* only a code box has code to run */
      if(f.fx==='run'&&a.k!=='code') return;
      /* a focus before the object has arrived is a focus on nothing, the
         same rule animOut has for an exit */
      if(a.anim&&f.at<(a.anim.order||0)) return;
      out.push({j:j,f:f});
    });
    return out;
  }
  /* one more, or one fewer: a list only while there are several. The new
     one's place in it is returned. */
  function focusAdd(a,f){
    var l=[].concat(a.focus||[],f);
    a.focus=l.length>1?l:f;
    return l.length-1;
  }
  function focusDrop(a,j){
    var l=[].concat(a.focus||[]);
    l.splice(j,1);
    if(l.length) a.focus=l.length>1?l:l[0]; else delete a.focus;
  }
  function focusName(f){
    return (FOCUS_FX.filter(function(p){return p[0]===f.fx;})[0]||[])[1]||'';}
  /* The focuses a slide shows where the show is, [{i, a, j, f, at: the stop
     it came on}]. One lasts until its clicks have been, or until another of
     its kind comes, so a zoom goes from one thing straight to the next. Code
     runs once. */
  function focusNow(s){
    var l=[],top={},map,stop;
    if(mode!=='view'||printAll) return l;
    ((s&&s.annots)||[]).forEach(function(a,i){
      if(a&&a.focus&&!a.hide) animFocuses(a).forEach(function(q){
        l.push({i:i,a:a,j:q.j,f:q.f});});});
    if(!l.length) return l;
    map=slideBuildSteps(s).map;stop=flipPlan(s);
    if(revealCount>stop.count) return [];      /* a slide drawn whole */
    stop=stop.stop;
    l=l.filter(function(q){
      var st=map[q.f.at],n=q.f.stay==null?1:+q.f.stay||0;
      if(st==null) return false;
      q.at=stop[st]==null?st:stop[st];
      if(revealCount<=q.at) return false;
      if(q.f.fx==='run'){if(revealCount>q.at+1) return false;}
      else if(animGone(s,q.a)||n&&revealCount>stopClicks(s,q.at,n))
        return false;
      if(!(q.at<=top[q.f.fx])) top[q.f.fx]=q.at;
      return true;
    });
    return l.filter(function(q){return q.at===top[q.f.fx];});
  }
  /* ...and the one stop where it is on its way out */
  function animGoing(s,a){
    if(mode!=='view'||printAll) return false;
    var sp=animOutStop(s,a);
    if(sp==null) return false;
    return revealCount===sp+1;
  }
  /* what an object is tied to, in words, for a surface that has to say
     so in one short line. Null when it is tied to nothing. */
  function tieWhat(s,a){
    if(!a) return null;
    var t=seriesTie(a);
    if(t){
      var ch=annotByOid(s,t.id);
      return '\u201c'+t.at+'\u201d'
        +(ch?(' in '+(annotLabel(ch)||'a chart')):'');
    }
    if(a.fb&&a.fbf!=null) return 'figure '+((a.fbf|0)+1)+' of a flip book';
    if(a.fb) return 'a flip book';
    return null;
  }
  function itemLabel(s,idx){
    var a=(s&&s.annots||[])[idx]; if(!a) return 'item';
    /* annotLabel's ladder in miniature: these rows are narrower than the
       Objects pane's, so text and cell titles truncate shorter and the
       wording is terser (and, unlike there, a name wins for cells too).
       The why-a-name-wins comment lives on annotLabel. */
    if(a.k==='text'&&a.maths) return 'Equation';
    if(a.k==='text') return labelCut(a.text,28)||'Text';
    if(a.name) return a.name;
    if(typeof mkOf==='function'&&mkOf(a)) return mkName(s,a);
    if(a.k==='rect') return a.shape?shpNameOf(a.shape):'Shape';
    if(a.k==='cell'){var it=a.ref&&resolveRef(a.ref);
      return it&&it.title?labelCut(it.title,28):'Empty frame';}
    /* a code box by its first line, so two code boxes do not both read
       "item" in the Animation pane */
    if(a.k==='code')
      return 'Code: '+(labelCut((a.text||'').trim().split('\n')[0],22)
        ||'(empty)');
    return annotLabel(a)||'Object';
  }
  function paintSel(layer){
    var multi=selSet.length>1;
    /* a table's picked cells go with the table's selection */
    if(typeof tblSel!=='undefined'&&tblSel&&tblSel.i!==selAnnot) tblUnpick();
    $$('.an-grpframe',layer).forEach(function(f){f.remove();});
    $$('[data-idx]',layer).forEach(function(el){
      var raw=el.getAttribute('data-idx');
      var key=(raw==='t'||raw==='s')?raw:+raw;
      var on=selSet.indexOf(key)>=0;
      el.classList.toggle('sel',on);
      el.classList.toggle('grpsel',on&&multi);
      /* A small thing keeps its middle. Eight 15px handles round a 20px dot
         would cover all of it, so it could be resized but never moved;
         under 48px the side bars go and the corners stand off */
      var small=false;
      if(on&&!multi&&el.classList.contains('an-item')
         &&!el.classList.contains('an-arrow-hit')){
        var br=el.getBoundingClientRect();
        small=br.width<48||br.height<48;
      }
      el.classList.toggle('an-small',small);
      /* a code or HTML box's tab stays on the slide by its right edge
         (53d-html-box.js) */
      if(on&&(el.classList.contains('an-html')
         ||el.classList.contains('an-code'))) hbTabFit(el,layer);
      el.classList.remove('an-grouped','an-ingrp');
    });
    /* and under a clone or a linked object, what it is linked to */
    if(typeof cmpChipPaint==='function') cmpChipPaint(layer);
    /* a table's column edges, to be dragged */
    tblGrips(layer);
    /* several selected items wear one frame, with handles for all of them */
    selFramePaint(layer);
    if(typeof miniSoon==='function') miniSoon();
    /* the path of what is selected, while it is looked at */
    if(typeof mopPaint==='function') mopPaint();
  }
  /* paintSel's marks for the arrows alone, measuring nothing: what a
     gesture that redraws only the arrows (redrawArrows' `live`) needs,
     because every other item kept its marks and its size. The rules are
     paintSel's own for these elements -- none of them is ever `small`
     (that is for boxes). */
  function paintSelArrows(layer){
    /* the selection's frame is drawn round the members' measured union, so
       a nudge that moved them takes the whole paintSel */
    if(layer&&layer.querySelector('.an-selframe')){paintSel(layer);return;}
    var multi=selSet.length>1;
    $$('.an-arrow-line[data-idx],.an-arrow-hit[data-idx],.an-endpt[data-idx]',
       layer).forEach(function(el){
      var key=+el.getAttribute('data-idx');
      var on=selSet.indexOf(key)>=0;
      el.classList.toggle('sel',on);
      el.classList.toggle('grpsel',on&&multi);
      el.classList.toggle('an-small',false);
      el.classList.toggle('an-grouped',false);
      el.classList.remove('an-ingrp');
    });
  }
  var pendingShape='rect';   /* which shape the "+ Shapes" tool draws */
  /* which named type the next text box is born wearing, '' for a plain
     one. Module-local like pendingShape, so a type chosen earlier does not
     persist across reloads and make headings by accident. */
  var pendingStyle='';
  /* every text box drawn on the canvas is born here. Factored out of
     startDraw so the armed type has one place to be honoured: a user who
     never opens the caret gets a byte-identical annot, because
     applyStyleTo is not called at all unless a type is armed and
     resolves.
     Deliberately not honoured elsewhere: the equation commit (an equation
     is maths, not a heading), applyLayout and the slide templates (a
     template already says what its boxes are), and paste (a pasted box
     keeps what it was copied as). */
  /* What a table, an equation or a code box is typed at: `n` on a slide,
     and on a poster the same share of the poster's own body or small type,
     or a table's words would stand taller than the headings. */
  function bornSize(style,n){
    var sc=pres&&pres.scale&&pres.scale[style];
    if(!(sc>0)||!pageOf().poster) return n;
    return Math.round(n*sc/({body:3.9,small:2}[style])*100)/100;
  }
  function textBorn(p0){
    var a={k:'text',x:p0.x,y:p0.y,w:0,h:0,text:'',size:3.9,bg:0};
    /* Plain text belongs to Body too: changing its default must affect
       the next box, not only boxes created through the type picker. */
    applyStyleTo(a,pendingStyle&&styleDef(pendingStyle)?pendingStyle:'body');
    /* a style that says nothing of a fill leaves the box without one, as
       a layout's boxes are */
    if(a.bg==null) a.bg=0;
    /* in a logbook, the page's own words: their size, and no box behind */
    if(typeof isLogbook==='function'&&isLogbook()){
      var fl=null;
      (pres.slides||[]).some(function(s){
        (s.annots||[]).some(function(x){if(x&&x.flow) fl=x;return !!fl;});
        return !!fl;});
      a.size=(fl&&fl.size)||1.31;a.bg=0;
    }
    return a;
  }
  function titleProps(s,which){
    var key=which==='t'?'tprops':'sprops';
    if(!s[key]) s[key]=(which==='t')
      ?{x:50,y:42,size:6}          /* colours come from the page theme */
      :{x:50,y:58,size:2.6,color:'@quiet'};
    return s[key];
  }
  function annotByIdx(s,idx){
    if(idx==='t'||idx==='s') return titleProps(s,idx);
    if(typeof idx==='number') return (s.annots||[])[idx];
    return null;
  }
  /* how far shrink-to-fit is allowed to go. Below about two thirds the
     text stops being the size you chose and starts being a different
     size that happens to fit, which is the behaviour every "autofit"
     everybody hates actually is. Past the floor it stops and says so. */
  var FIT_MIN=0.62;
  function fontPx(layer,size){
    var h=layerH(layer)||600;
    /* No legibility floor. Text is a percentage of the page height and
       everything around it (boxes, figures, spacing) scales with the page.
       A 9px minimum would stop scaling while its box kept shrinking, so at
       10% zoom text would break out of its frame. Tiny text on a
       zoomed-out page is correct. The 0.5px guard only stops a collapse to
       zero. */
    return Math.max(0.5,h*(size||2.6)/100)+'px';
  }
  /* A linked object is marked in the DOM rather than wired here: the slide
     already has one delegated click handler for playback, and a listener
     per object would have to be removed on every re-render. The class is
     what present mode looks for and what the stylesheet reaches. */
  function linkAttrs(el,a){
    var l=linkOf(a);
    if(!l) return;
    el.classList.add('an-linked');
    el.setAttribute('data-link',l.to);
    if(l.to==='url') el.setAttribute('data-href',l.href);
    else if(l.to==='script') el.setAttribute('data-script',l.id);
    else el.setAttribute('data-sid',l.sid);
    if(mode!=='edit'){
      /* only while presenting: in the editor a click selects the object,
         and announcing it as a link would be a lie about what happens */
      el.setAttribute('role','link');
      el.setAttribute('tabindex','0');
    }
    el.title=(l.to==='script'
      ?(mode==='edit'?'While presenting, clicking this runs ':'Run ')
      :(mode==='edit'?'Links to ':'Go to '))+linkLabel(l);
  }
  function applyCommon(el,a,extraTransform){
    linkAttrs(el,a);
    if(a.op!=null&&a.op<1) el.style.opacity=a.op;
    var tr=extraTransform||'';
    if(a.rot) tr+=(tr?' ':'')+'rotate('+a.rot+'deg)';
    if(tr) el.style.transform=tr;
    /* a mirrored picture, shape, figure, book or clip. The item carries the
       flip as a class and deck.css mirrors its content, so the box, its
       handles and the rotate grip stay where they are, as in PowerPoint. */
    el.classList.toggle('an-flh',!!a.flipH);
    el.classList.toggle('an-flv',!!a.flipV);
    /* Behind text on a logbook page draws under the words */
    el.classList.toggle('lb-behind',a.wrap==='behind'&&!a.flow);
  }
  /* a markdown cell frame can carry its own text + background colour, so the
     note is readable on any slide (the default light-box grey is not) */
  function applyCellColor(el,a){
    if(a.txcol) el.style.setProperty('--nb-tx',tokVal(a.txcol));
    else el.style.removeProperty('--nb-tx');
    /* (deck.css carries it to everything in the note) */
    el.classList.toggle('an-nbtx',!!a.txcol);
    if(a.bgcol) el.style.setProperty('--nb-bg',
      a.bgcol==='none'?'transparent':tokVal(a.bgcol));
    else el.style.removeProperty('--nb-bg');
  }
  /* crop masks: images and notebook cells (figures, markdown, code) can be
     clipped to a shape, or trimmed with a rectangular inset. clip-path scales
     with the element, so it survives responsive slide sizing. */
  var CROP_SHAPES=[['rect','No shape'],['round','Rounded'],
    ['ellipse','Ellipse'],['circle','Circle'],['triangle','Triangle'],
    ['diamond','Diamond'],['pentagon','Pentagon'],['hexagon','Hexagon'],
    ['star','Star'],['arrow','Arrow']];
  /* The shapes are points, not finished clip-path strings. As strings,
     cropCss returned the string and returned, so a shape crop threw the
     trim insets away and the shape stayed a full-bleed one stretched over
     the whole frame, with no way to move or size it. As points, the trim
     box is the shape's box: the four edge handles move and size the shape
     over the picture, so trim and shape crops work together. */
  var CROP_POLY={
    triangle:[[50,0],[100,100],[0,100]],
    diamond:[[50,0],[100,50],[50,100],[0,50]],
    pentagon:[[50,0],[100,38],[82,100],[18,100],[0,38]],
    hexagon:[[25,0],[75,0],[100,50],[75,100],[25,100],[0,50]],
    star:[[50,0],[61,35],[98,35],[68,57],[79,91],[50,70],
      [21,91],[32,57],[2,35],[39,35]],
    arrow:[[0,30],[55,30],[55,8],[100,50],[55,92],[55,70],[0,70]]};
  /* the icons and the shape gallery want the shape at full size; the
     page wants it in its trim box. One table, two readers. */
  var CROP_CLIP={
    round:'inset(0 round 14%)',
    ellipse:'ellipse(50% 50% at 50% 50%)',
    circle:'circle(closest-side)'};
  Object.keys(CROP_POLY).forEach(function(k){
    CROP_CLIP[k]=polyClip(CROP_POLY[k],0,0,0,0);});
  function polyClip(pts,t,r,b,l){
    var w=100-l-r,h=100-t-b;
    return 'polygon('+pts.map(function(p){
      return (l+p[0]*w/100).toFixed(2)+'% '
        +(t+p[1]*h/100).toFixed(2)+'%';}).join(',')+')';
  }
  function cropCss(a){
    if(!a||!a.crop) return '';
    var c=a.crop,sh=c.shape||'rect';
    var t=+c.t||0,r=+c.r||0,b=+c.b||0,l=+c.l||0;
    /* A shape you drew yourself wins over everything: it is already in the
       box's own coordinates, so no trim is applied over it. The outline
       you drew is the crop. */
    if(c.path&&c.path.length>2) return polyClip(c.path,0,0,0,0);
    if(sh==='rect')
      return (t||r||b||l)?('inset('+t+'% '+r+'% '+b+'% '+l+'%)'):'';
    var w=100-l-r,h=100-t-b;
    /* trimmed past itself: show nothing rather than an inside-out shape */
    if(w<=0||h<=0) return 'inset(50%)';
    if(sh==='round')
      return 'inset('+t+'% '+r+'% '+b+'% '+l+'% round '
        +(Math.min(w,h)*0.14).toFixed(2)+'%)';
    if(sh==='ellipse')
      return 'ellipse('+(w/2).toFixed(2)+'% '+(h/2).toFixed(2)+'% at '
        +(l+w/2).toFixed(2)+'% '+(t+h/2).toFixed(2)+'%)';
    /* (a percent in circle() is of the box's diagonal, and would cut the
       circle off at the shorter sides) */
    if(sh==='circle'&&!(t||r||b||l)) return CROP_CLIP.circle;
    if(sh==='circle')
      return 'circle('+(Math.min(w,h)/2).toFixed(2)+'% at '
        +(l+w/2).toFixed(2)+'% '+(t+h/2).toFixed(2)+'%)';
    if(CROP_POLY[sh]) return polyClip(CROP_POLY[sh],t,r,b,l);
    return (t||r||b||l)?('inset('+t+'% '+r+'% '+b+'% '+l+'%)'):'';
  }
  function applyCrop(el,a){
    if(!el) return;
    var cc=cropCss(a);
    if(cc){el.style.clipPath=cc;el.style.webkitClipPath=cc;}
    /* a cleared crop must also clear a stale inline clip: renderAnnots
       rebuilds nodes in the editor, which hides this, but the export path
       reuses them */
    else{el.style.removeProperty('clip-path');
      el.style.removeProperty('-webkit-clip-path');}
  }
  /* a little filled preview of a crop shape (uses the very same clip-path) */
  function cropIcon(shape){
    var d=document.createElement('span');d.className='crop-ico';
    var cc=CROP_CLIP[shape];
    if(cc){d.style.clipPath=cc;d.style.webkitClipPath=cc;}
    return d;
  }
  /* rich text: a text box can carry per-character colour (highlight a run and
     recolour just it). Stored as sanitised HTML in a.html; a.text keeps the
     plain fallback. Only colour + basic inline styles survive the sanitiser. */
  /* ul/ol/li are here because a bullet list is rich text like any other
     run, not a separate mode. Without them, every list is flattened to its
     plain lines when it round-trips through the sanitiser, losing bold
     inside a bullet or a sub-level. */
  /* `p` is a paragraph, the unit a text box is made of: its level and its
     marker ride on it as data-* (20-notes-and-tables.js, the paragraph
     section), each one checked below, and nothing else does */
  var RICH_TAGS={span:1,div:1,b:1,strong:1,i:1,em:1,u:1,s:1,br:1,font:1,
    ul:1,ol:1,li:1,sup:1,sub:1,    /* m², CO₂ */
    a:1,                           /* a link on words */
    ins:1,del:1,                   /* a logbook's tracked changes */
    p:1};
  function sanitizeRich(html){
    /* parse into an inert template fragment — no image loads, no inline event
       handlers ever run (unlike a live-document div), so merely sanitising
       hostile HTML can never execute code */
    var tpl=document.createElement('template');
    tpl.innerHTML=String(html||'');
    /* A build wrapper never reaches the model. 17-text-builds.js cuts a
       text box into pieces by wrapping runs in <span class="an-part"> at
       render time. `span` is a rich tag and everything but colour is
       stripped below, so without this the wrappers would come back through
       commitNow/blur as a growing pile of bare <span>s in a.html. It is
       done here, the choke point every caller goes through, rather than at
       each caller. */
    /* ...nor does a caption's number drawn for typing (20 figAtoms): it is
       its token again */
    (function(){
      var f=tpl.content.querySelectorAll('span.an-figno'),j;
      for(j=0;j<f.length;j++){
        var rw=f[j].querySelector('.lb-ref-raw');
        f[j].parentNode.replaceChild(document.createTextNode(
          rw?rw.textContent:''),f[j]);
      }
    })();
    /* ...nor an equation drawn while its box is typed in (20 eqAtom): it
       is its code again */
    (function(){
      var q=tpl.content.querySelectorAll('span.an-eqat'),j;
      for(j=0;j<q.length;j++){
        var rw=q[j].querySelector('.lb-ref-raw');
        q[j].parentNode.replaceChild(document.createTextNode(
          rw?rw.textContent:''),q[j]);
      }
    })();
    (function(){
      var w=tpl.content.querySelectorAll('[data-part]'),j,e;
      for(j=0;j<w.length;j++){
        e=w[j];
        if((e.tagName||'').toLowerCase()==='span'
           &&e.classList.contains('an-part')
           &&!e.classList.contains('an-blk')){
          while(e.firstChild) e.parentNode.insertBefore(e.firstChild,e);
          e.parentNode.removeChild(e);
          continue;
        }
        /* a promoted <li> or <p>: only the marks come off */
        e.removeAttribute('data-part');
        e.classList.remove('an-part','an-blk','an-prebuild');
        var ct=e.getAttribute('class');
        if(ct!=null&&!ct.trim()) e.removeAttribute('class');
      }
    })();
    /* walk with a live cursor (not a stale snapshot) so nodes promoted by
       unwrapping an unknown tag are also inspected — otherwise a dangerous
       element nested one level in survives */
    (function walk(node){
      var n=node.firstChild;
      while(n){
        var next=n.nextSibling;
        if(n.nodeType===3){n=next;continue;}      /* text node: keep */
        if(n.nodeType!==1){node.removeChild(n);n=next;continue;}
        var tag=(n.tagName||'').toLowerCase();
        /* Chromium's execCommand('strikeThrough') still emits the obsolete
           <strike> spelling even with styleWithCSS=false. The model and
           every exporter speak <s>; normalise before the allow-list or the
           sanitizer unwraps the selected run and Strikethrough appears to
           do nothing. */
        if(tag==='strike'){
          var sTag=document.createElement('s');
          while(n.firstChild) sTag.appendChild(n.firstChild);
          node.replaceChild(sTag,n);n=sTag;tag='s';
        }
        /* A link on words goes somewhere this deck may follow (a web
           address mdHref allows, or a slide by its sid), or it is just
           words and is unwrapped like any other unknown tag */
        var aHref='',aSid='',aTo='',aJn='',aEm=false,aHd='',aAs='',aNq='';
        if(tag==='a'){
          aTo=lbToOk(n.getAttribute('data-to'));
          aHref=mdHref(n.getAttribute('href')||'');
          if(aHref.charAt(0)==='#') aHref='';
          aSid=String(n.getAttribute('data-sid')||'');
          if(!/^[A-Za-z0-9_-]{1,40}$/.test(aSid)) aSid='';
          /* a note, by its id (59e) */
          aJn=String(n.getAttribute('data-jn')||'');
          if(!/^[A-Za-z0-9_-]{1,40}$/.test(aJn)) aJn='';
          /* shown inside the note, not only linked (59f2) */
          aEm=!!aJn&&n.getAttribute('data-em')==='1';
          /* to a heading of the note, by the heading's label; and the other
             name of the note it was made with (59e) */
          aHd=aJn?String(n.getAttribute('data-hd')||''):'';
          if(!/^[A-Za-z0-9:._\/+-]{1,64}$/.test(aHd)) aHd='';
          aAs=aJn?String(n.getAttribute('data-as')||'').slice(0,200):'';
          /* a notes list, by what it shows (59j) */
          aNq=n.hasAttribute('data-nq')?String(n.getAttribute('data-nq')):'';
          if(!/^[A-Za-z0-9*._~%+=&-]{0,2000}$/.test(aNq)) aNq='';
          if(n.hasAttribute('data-nq')&&!aNq) aNq='s=edited';
        }
        if(!RICH_TAGS[tag]||(tag==='a'&&!aHref&&!aSid&&!aTo&&!aJn&&!aNq)){  /* unwrap unknown tags */
          var first=n.firstChild;
          while(n.firstChild) node.insertBefore(n.firstChild,n);
          node.removeChild(n);
          n=first||next;continue;                  /* re-walk promoted nodes */
        }
        var color=(tag!=='p'&&n.style&&n.style.color)||
          (tag==='font'?(n.getAttribute('color')||''):'');
        /* a paragraph's level and marker, read the way the paragraph
           model reads them (paraAttrs: every value checked) -- its style
           is the drawing's, and is never stored */
        var pAt=(tag==='p')?paraAttrs(n):null;
        /* A mixed text box keeps each list's marker kind on the list
           itself. It is the one safe structural attribute rich text
           needs: the value must be one of LIST_KINDS and must agree
           with ul/ol, so pasted markup cannot smuggle arbitrary data or
           styling through the sanitizer. */
        var listStyle=(tag==='ul'||tag==='ol')
          ?(n.getAttribute('data-list')||''):'';
        /* A highlight, and only a highlight. The highlighter marks its runs
           data-hl; a background that arrived any other way (a paste from a
           web page) is not one, and is dropped like every other style. */
        var hlBg=(n.getAttribute('data-hl')==='1'&&n.style)
          ?(n.style.backgroundColor||''):'';
        if(/transparent|rgba\(0, 0, 0, 0\)/.test(hlBg)) hlBg='';
        /* a size of their own, for highlighted words (the mini toolbar's
           size). Only a span's, and only in em, so it is relative to the box
           and scales with the page as a.size does, within what sizeClamp
           allows any text */
        var runEm='';
        if(tag==='span'&&n.style&&/^\d*\.?\d+em$/.test(n.style.fontSize||'')){
          var emV=parseFloat(n.style.fontSize);
          /* (0.2 pt in a 240 pt box) */
          if(emV>=0.0005&&emV<=20&&Math.abs(emV-1)>0.001)
            runEm=(Math.round(emV*10000)/10000)+'em';
        }
        /* a typeface of their own, for highlighted words. Kept as the id
           the font list uses (or a family typed by name, plain characters
           only) and drawn from it, never a style that came in with a paste */
        var runFont='';
        if(tag==='span'){
          var dfn=String(n.getAttribute('data-font')||'');
          if(dfn&&(FONTMAP[dfn]||/^[A-Za-z0-9 _.'-]{1,60}$/.test(dfn)))
            runFont=dfn;
        }
        /* character spacing, an outline, a shadow or a glow of their own:
           what they are, never the style they are drawn with */
        var runTfx=(tag==='span')?tfxAttr(n.getAttribute('data-tfx')):'';
        /* words a handout leaves blank */
        var runHh=(tag==='span'&&n.getAttribute('data-hh')==='1');
        /* a footnote's mark names its note, and nothing else */
        var fnId=(tag==='sup')?String(n.getAttribute('data-fn')||''):'';
        /* and an endnote's, its mark in the words or its note's own */
        var enId=(tag==='sup')?String(n.getAttribute('data-en')||''):'';
        if(!/^[A-Za-z0-9_-]{1,40}$/.test(enId)) enId='';
        var tdOn=(tag==='span'&&n.getAttribute('data-td')==='1');
        var tdAt=tdOn?tdLook(n):null;
        /* a paragraph of a cell */
        var tpOn=(tag==='span'&&!tdOn&&n.getAttribute('data-tp')==='1');
        var tpAt=tpOn?tpLook(n):null;
        /* words wearing a word style, by its name */
        var csId=(tag==='span')?String(n.getAttribute('data-cs')||''):'';
        if(!TSTYLE_ID.test(csId)) csId='';
        /* a bookmark's words, or its place */
        var bmN=(tag==='span')?lbBmOk(n.getAttribute('data-bm')):'';
        /* a comment's words, and a change's who and when */
        var cmId=(tag==='span')?String(n.getAttribute('data-cm')||''):'';
        if(!/^[A-Za-z0-9_-]{1,40}$/.test(cmId)) cmId='';
        var chA=(tag==='ins'||tag==='del')
          ?String(n.getAttribute('data-a')||'').replace(/[^\w .'-]/g,'').slice(0,40):'';
        var chT=(tag==='ins'||tag==='del')
          ?String(n.getAttribute('data-t')||''):'';
        /* words given a new look with changes tracked: who and when, and
           the words as they looked before (57q), kept as text until a
           Reject puts them back through this function */
        var fcSt=(tag==='span')?String(n.getAttribute('data-fc')||''):'';
        if(!/^f\d{1,15}(?::[\w .\x27-]{1,40})?$/.test(fcSt)) fcSt='';
        var fcWas=fcSt?String(n.getAttribute('data-was')||'').slice(0,20000):'';
        if(!/^\d{1,15}$/.test(chT)) chT='';
        if(!/^[A-Za-z0-9_-]{1,40}$/.test(fnId)) fnId='';
        var names=[],k;
        for(k=0;k<n.attributes.length;k++) names.push(n.attributes[k].name);
        names.forEach(function(nm){n.removeAttribute(nm);});
        if(fnId) n.setAttribute('data-fn',fnId);
        if(enId) n.setAttribute('data-en',enId);
        /* a table row's cell */
        if(tdOn) n.setAttribute('data-td','1');
        if(tdAt) for(k in tdAt) n.setAttribute(k,tdAt[k]);
        if(tpOn) n.setAttribute('data-tp','1');
        if(tpAt) for(k in tpAt) n.setAttribute(k,tpAt[k]);
        if(csId) n.setAttribute('data-cs',csId);
        if(bmN) n.setAttribute('data-bm',bmN);
        if(cmId) n.setAttribute('data-cm',cmId);
        if(chA) n.setAttribute('data-a',chA);
        if(chT) n.setAttribute('data-t',chT);
        if(fcSt){n.setAttribute('data-fc',fcSt);n.setAttribute('data-was',fcWas);}
        if(color) n.style.color=color;
        if(runEm) n.style.fontSize=runEm;
        if(runFont){n.setAttribute('data-font',runFont);
          n.style.fontFamily=fontCss(runFont);}
        if(runTfx) n.setAttribute('data-tfx',runTfx);
        if(runHh) n.setAttribute('data-hh','1');
        if(hlBg){n.style.backgroundColor=hlBg;n.setAttribute('data-hl','1');}
        if(aSid) n.setAttribute('data-sid',aSid);
        else if(aTo) n.setAttribute('data-to',aTo);
        else if(aNq) n.setAttribute('data-nq',aNq);
        else if(aJn){n.setAttribute('data-jn',aJn);if(aEm) n.setAttribute('data-em','1');
          if(aHd) n.setAttribute('data-hd',aHd);
          if(aAs) n.setAttribute('data-as',aAs);}
        else if(aHref) n.setAttribute('href',aHref);
        if(listStyle&&listKind(listStyle)
           &&listIsOrdered(listStyle)===(tag==='ol'))
          n.setAttribute('data-list',listStyle);
        if(pAt) paraAttrsSet(n,pAt);
        walk(n);
        n=next;
      }
    })(tpl.content);
    /* Browsers leave the old inline wrapper behind when its last character
       is deleted (for example <b><br></b>). Keeping that empty wrapper
       makes the next character bold again. An empty list is different: its
       one blank item is the bullet and caret target, so it remains real. */
    var hasList=!!tpl.content.querySelector('li,p[data-list],p[data-lvl]');
    /* a paragraph that is a heading, aligned, or starts or continues a
       logbook page is structure too, words or none */
    var paraOwn=!!tpl.content.querySelector(
      'p[data-st],p[data-al],p[data-pb],p[data-cont],p[data-tbl],'
      +'p[data-lh],p[data-sb],p[data-sa],p[data-obj],p[data-ver],p[data-lbl],'
      +'p[data-ln],p[data-kn],p[data-kl],p[data-nw],p[data-nl],p[data-ph],'
      +'p[data-dc],p[data-eqn],p[data-rh],p[data-rc],p[data-pf]');
    if(!hasList&&!String(tpl.content.textContent||'').trim())
      tpl.innerHTML='';
    var richMore=!!tpl.content.querySelector(
      'ins,del,span[data-cm],span[data-td],span[data-cs],span[data-bm],'
      +'span[data-tfx],span[data-hh],span[data-tp],span[data-fc]');
    return {html:tpl.innerHTML,
      /* a list is structure worth keeping even with no inline styling in
         it. Without ul/ol here a plain bullet list reported rich:false and
         the caller threw a.html away.
         `li` belongs in this list too: the editable element is the <ul>, so
         el.innerHTML is a bare run of <li> with no wrapper, and querying
         for ul/ol finds nothing. Without li, every unstyled list reports
         rich:false and has its markup deleted on every blur, which lets an
         empty one look abandoned and delete itself, and makes leaving a
         list impossible because the structure is rebuilt from a.list on
         the next render. */
      /* (a <p> that says nothing is a line, which plain text says too) */
      /* a table's cells, a change, a comment's words */
      rich:richMore||hasList||paraOwn||!!tpl.content.querySelector(
        'span[style],font,b,strong,i,em,u,s,ul,ol,li,sup,sub,a')};
  }
  /* ---- Pasted code ----
     This section decides that a paste is code: the fence, the shape of its
     lines, the prose vetoes. What it then becomes is a code box
     (53b-code-box.js): its source kept as typed and its colours drawn from
     it in its language. */
  /* the prose veto's vocabulary. Every word that is also a Python keyword
     is deliberately absent (in, is, for, with, and, or, not, as, from), or
     the veto would fire hardest on the most code-shaped paste there is.
     "a" and "an" too: a one-letter variable and a .csv extension are not
     an English article. */
  var PROSE_WORDS={};
  ('the an of to that this these those its we our you your they '
   +'their there was were been are have has had will would should could '
   +'can may but so because however therefore also very more most such '
   +'than then when which who what about into over under after before '
   +'between each both some any'
  ).split(' ').forEach(function(w){PROSE_WORDS[w]=1;});
  /* A fence is not a guess: it is somebody saying this is code, so it
     skips the heuristic and the fence itself is stripped. */
  function codeFence(txt){
    var m=/^\s*```+[ \t]*([A-Za-z0-9_+#-]*)[ \t]*\r?\n([\s\S]*?)\r?\n?```+\s*$/
      .exec(String(txt||''));
    return m?{src:m[2],lang:(m[1]||'').toLowerCase()}:null;
  }
  /* six things a line can do that prose does not. NAMED, because the
     rule below is "two DIFFERENT ones": one signal repeating down a page
     is a coincidence, two is a grammar. */
  var CODE_TESTS=[
    ['kw',/^\s*(def|class|import|from|return|raise|yield|assert|elif|else|for|while|if|try|except|finally|with|async|await|print|@\w)\b/],
    ['set',/^\s*[A-Za-z_][\w.]*(\[[^\]]*\])?\s*(=|\+=|-=|\*=|\/=)[^=]/],
    ['call',/[A-Za-z_]\w*\([^)]*\)/],
    ['open',/[:{[(,;]\s*$/],
    ['hash',/^\s*#(?!\s*[A-Z][a-z]+\s)/],
    ['ind',/^(\t| {2,})\S/]];
  /* Does this look like code? Returns 0, or why. A false positive (a
     sentence becomes a black rectangle) is far worse than a false negative
     (it stays prose), so every gate is a veto and all of them have to
     pass.
     A one-line paste is never code: "I set x = 3 and it worked" matches any
     assignment regex and is a sentence.
     Then two distinct kinds of line, half the lines carrying one, and one
     of keyword/assignment/comment among them: a call plus a trailing comma
     is a bibliography, not a program.
     Then the prose vetoes. Function-word density is the strong one:
     English runs 30-40% of the list above and code under 3%, so 18% is the
     empty middle, and it waits for enough words to mean anything. Sentence
     shape catches a paragraph that happens to be full of brackets. */
  function looksLikeCode(txt){
    var s=String(txt||'').replace(/\r/g,'');
    if(codeFence(s)) return 'fence';
    if(s.length>20000) return 0;      /* a document, not a snippet */
    var live=s.split('\n').filter(function(l){return l.trim();});
    if(live.length<2||live.length>400) return 0;
    /* markdown's other code block: every line indented four spaces */
    if(live.every(function(l){return /^(\t| {4})\S/.test(l);}))
      return 'block';
    var hits={},kinds=0,n=0;
    live.forEach(function(l){
      var got=0;
      CODE_TESTS.forEach(function(t){
        if(t[1].test(l)){if(!hits[t[0]]){hits[t[0]]=1;kinds++;}got=1;}});
      if(got) n++;
    });
    if(kinds<2||n<live.length*0.5) return 0;
    if(!hits.kw&&!hits.set&&!hits.hash) return 0;
    var words=s.toLowerCase().match(/[a-z']+/g)||[],stop=0;
    words.forEach(function(w){if(PROSE_WORDS[w]) stop++;});
    if(words.length>=25&&stop/words.length>0.18) return 0;
    var sent=0;
    live.forEach(function(l){
      if(/^["'(]?[A-Z].*[.!?]["')]?$/.test(l.trim())) sent++;});
    if(sent>live.length*0.4) return 0;
    return 'shape';
  }
  /* ---- Text styles ----
     A named look a text box wears rather than a set of properties it
     carries. A box records `a.style` and nothing else; the numbers come
     from pres.styles, so restyling every heading in a deck is one edit to
     one object.
     The defaults are a type scale: each step is about 1.3x the one below.
     Sizes are percent of page height, the same unit a.size uses, so a style
     means the same on a 16:9 slide and on an A0 poster.
     An override still wins: colour a styled heading red and it stays red,
     because a.color is read after the style is applied. A style sets, it
     does not lock. */
  /* a title and its subtitle are centred, as every layout and poster that
     stamps them already has them, so a Title box put down from the Text
     tab is centred too */
  var STYLE_DEFAULTS={
    title:  {label:'Title',      size:7.2, b:1, align:'center'},
    /* the eighth. The four headings are bold and body/small are body copy;
       a subtitle (the line under a title, an author-and-affiliation line)
       is neither. */
    subtitle:{label:'Subtitle',  size:3.4, align:'center'},
    h1:     {label:'Heading 1',  size:5.0, b:1},
    h2:     {label:'Heading 2',  size:3.8, b:1},
    h3:     {label:'Heading 3',  size:3.0, b:1},
    /* Body is 21pt by default (size is page-height percent; 3.9*5.4).
       It remains editable per deck, but new body text should be readable
       without first opening the style system. */
    body:   {label:'Body',       size:3.9},
    small:  {label:'Small',      size:2.0},
    caption:{label:'Caption',    size:1.7, i:1, color:'@quiet'}
  };
  var STYLE_ORDER=BUILTIN_STYLE_IDS.slice();
  /* the heading styles, for "apply to all headings" */
  var HEADING_STYLES=['title','h1','h2','h3'];
  /* ---- Design tokens ----
     A style set says what a heading looks like. Tokens say what the deck
     is made of: its accent colours, its corner radius, the gap it spaces
     things at. They differ from a style in one way.

     applyStyleTo bakes: it writes size, weight and colour onto every box
     wearing a style (every export, the pptx writer and the thumbnails read
     a.size, and teaching five of them about styles would be five places to
     get it wrong). The cost is that changing a definition later means
     re-stamping, and anything that drifted since is silently overwritten
     or left behind.

     A token is a reference, not a copy. An item stores the string '@accent'
     in its colour field and the value lives in one place, so changing it
     changes every item referencing it. Nothing is re-stamped and nothing
     drifts.

     The resolver is an identity for everything else: tokVal('#ff6b57') is
     '#ff6b57', so every call site is a no-op for a deck that never uses a
     token. A reference is only ever a string beginning with '@'.

     Corner radius and the spacing scale need no per-item reference: there
     is one radius and one gap for the whole deck, so they go onto the slide
     as CSS custom properties and every shape picks them up. */
  /* Four more names, so a colour theme can say where the page, a box, a
     heading and an edge come from. The defaults reproduce the look of a
     deck without them, so a theme is only a different answer to the same
     ten questions. */
  var TOKENS_DEFAULT={
    c:{accent:'#39a9c0',warm:'#ff6b57',lift:'#f0a848',
       calm:'#46a892',ink:'#ffffff',quiet:'#8aa0b0',
       page:'#0b141d',surface:'#16273a',heading:'#ffffff',line:'#8aa0b0'},
    rad:4,      /* px, the corner of a drawn box */
    gap:3       /* % of the page, the rhythm the arrange verbs use */
  };
  /* ---- What a style can say ----
     One list, because separate lists drift: syncCustomTypes, addCustomType,
     the style editor and applyStyleTo each kept their own, and a field
     added to a style had to be remembered in all of them.
     `bg` and `bdc` take a colour or the string 'none'; 'none' is a real
     answer, different from not saying, so they are not just absent-or-set. */
  /* underline, strike, the space after a paragraph, the indent, opacity and
     shadow are a style's too. Apply style (STYLE_LOOK) copies them onto
     every box of a kind, so a saved style must hold them or the next new
     caption comes out without the shadow given to every caption. Handled
     alike in styleFromBox, applyStyleTo and variantDeltaFrom: on, or taken
     off. */
  var STYLE_MORE=['u','strike','paft','ind','op','shadow',
    'chs','tol','tsh','tgl'];
  var STYLE_FIELDS=['b','i','font','color','align','lh','pspace',
    'head','bg','bdc','bw'].concat(STYLE_MORE);
  /* Named for the job, not for the slot. Five of these are the deck (the
     page it is printed on, the words on it, the headings, the boxes, the
     lines), which makes the palette something you can reason about. The
     other five have no job: they are colours you can put on anything.
     TOKEN_SPARE says which are which so the panel can group them. */
  var TOKEN_LABELS={accent:'Accent',warm:'Warm',lift:'Lift',
    calm:'Calm',ink:'Body text',quiet:'Muted',
    page:'Page background',surface:'Box background',
    heading:'Heading text',line:'Lines and edges',
    section:'Section colour'};
  var TOKEN_SPARE={accent:1,warm:1,lift:1,calm:1,quiet:1};
  /* ---- A colour that depends on the section ----
     '@section' is a reserved reference, not a key of the palette. It is
     resolved when a slide is painted, from the section the slide is in, so
     a box holds the reference and never a stamped colour. Move the slide to
     another section and it repaints; delete a section and the survivors
     renumber; nothing has to be re-stamped. The exporters get a concrete
     hex through the same tokVal.

     Six hues because the chart palette has six: the dark column is chosen
     for >= 6.5:1 on the built-in page, and each has a partner for a light
     page. A seventh section wraps. A section can also be given its own
     colour, which wins. */
  var SECTION_HUES=[['#4fb3d9','#0b6f86'],['#f0a848','#a04a00'],
    ['#8fd18a','#256d3a'],['#e07a9a','#a8265c'],
    ['#b39ddb','#5d3aa8'],['#f2d16b','#7a5a00']];
  /* the slide being painted right now: set by the render funnels and
     the exporters, read only by the '@section' branch of tokVal */
  var paintSlide=null;
  function sectionOrdinal(id){
    if(!id||typeof sectionRuns!=='function') return -1;
    var runs=sectionRuns().filter(function(r){return r.id;});
    for(var i=0;i<runs.length;i++) if(runs[i].id===id) return i;
    return -1;
  }
  function sectionColorFor(sl){
    var id=sl&&sl.sec; if(!id) return '';
    var d=(pres&&pres.sections||{})[id];
    if(d&&/^#[0-9a-f]{6}$/i.test(d.color||'')) return d.color;
    var k=sectionOrdinal(id); if(k<0) return '';
    var bg=pageBgOf(sl);
    var light=(typeof pageIsLight==='function')?pageIsLight(bg):false;
    return SECTION_HUES[k%SECTION_HUES.length][light?1:0];
  }
  /* The defaults follow the page. On a light page (every poster) the
     ink/heading tokens would read #ffffff while the page paints #1b2733.
     The CSS flips its fallbacks under .page-light, so the resolver must
     too, or everything that asks it (the panel, the swatches, the specimen,
     the check) gets the dark page's answer on a white one. */
  var TOKENS_LIGHT={ink:'#1b2733',heading:'#16222c',quiet:'#5f6f7d',
    surface:'#ffffff',line:'#d9dee3'};
  /* ---- A logbook's Auto page follows the app theme ----
     A logbook with no page colour of its own is drawn on screen in the app
     theme's paper and ink (Forest's dark green and pale words, Light's
     near-white and dark ones) and changes with the theme. On paper it is
     white with dark words, as Word prints a dark-mode document: while a
     PDF, a web page, a .pptx or a .docx is written (paperOut). A chosen
     page colour (Background > Page colour, Theme colours, a colour theme) is
     that colour everywhere. A new logbook has no page colour stamped on it,
     and normPres lets an old one go (lbPageAuto). */
  var paperOut=0,appPaperC=null;
  function appPaper(){
    if(appPaperC) return appPaperC;
    var cs=null;
    try{cs=getComputedStyle(document.body);}catch(e){}
    function v(n,d){
      var x=cs?String(cs.getPropertyValue(n)||'').trim():'';
      return /^#[0-9a-f]{6}$/i.test(x)?x.toLowerCase():d;
    }
    /* a scheme's own document page (--doc-*), or Theme > Logbook pages'
       Light paper or White, ahead of its --paper */
    appPaperC={page:v('--doc-page',v('--paper','#ffffff')),
      ink:v('--doc-ink',v('--ink','#16202b')),
      ink2:v('--doc-ink-2',v('--ink-2','#465767')),
      surface:v('--doc-surface',v('--paper-3','#e2e8ee')),
      line:v('--doc-line',v('--ink-3','#596b7d'))};
    return appPaperC;
  }
  /* on screen, and not being written out: the page follows the app */
  function lbPageFollowsApp(){
    var t=(pres&&pres.tokens)||{};
    return !paperOut&&!(t.c&&t.c.page)
      &&typeof isLogbook==='function'&&isLogbook();
  }
  /* run `fn` with Auto meaning paper; what it returns */
  function onPaper(fn){
    paperOut++;
    try{return fn();}finally{paperOut--;}
  }
  /* a dark deck printed on white paper (the print window's Paper row):
     while its pages are drawn the page is white and the words take the
     light set's inks; the accents stay */
  var paperWhite=0;
  function onWhitePaper(on,fn){
    if(!on) return fn();
    paperWhite++;
    try{return fn();}finally{paperWhite--;}
  }
  function deckIsDark(){
    var pg=tokens().c.page;
    return typeof pageIsLight==='function'&&!pageIsLight(pg);
  }
  function tokDefaults(){
    var t=(pres&&pres.tokens)||{};
    var lbAuto=!(t.c&&t.c.page)&&typeof isLogbook==='function'&&isLogbook();
    var page=(t.c&&t.c.page)
      ||(lbAuto?(paperOut?'#ffffff':appPaper().page):TOKENS_DEFAULT.c.page);
    var d={};
    Object.keys(TOKENS_DEFAULT.c).forEach(function(k){d[k]=TOKENS_DEFAULT.c[k];});
    d.page=page;
    if(typeof pageIsLight==='function'&&pageIsLight(page))
      Object.keys(TOKENS_LIGHT).forEach(function(k){d[k]=TOKENS_LIGHT[k];});
    if(lbAuto&&!paperOut){
      var ap=appPaper();
      d.ink=ap.ink;d.heading=ap.ink;d.quiet=ap.ink2;
      d.surface=ap.surface;d.line=ap.line;
    }
    return d;
  }
  /* the app's theme changed: a logbook on Auto is drawn again in it */
  function lbAutoBoot(){
    if(typeof MutationObserver!=='function') return;
    var was='';
    new MutationObserver(function(){
      appPaperC=null;
      var now=JSON.stringify(appPaper());
      if(now===was) return;
      was=now;
      if(!lbPageFollowsApp()||deckEl.hidden) return;
      if(typeof applyPageBg==='function') applyPageBg();
      /* the page and every thumbnail (the strip's key holds the paper) */
      if(typeof refresh==='function') refresh();
      if(typeof bgSync==='function') bgSync();
    }).observe(document.body,{attributes:true,attributeFilter:['class']});
    was=JSON.stringify(appPaper());
  }
  /* ---- Dark words on the app's dark paper ----
     Words given a dark colour (a Word file's navy) are lost on a dark
     theme's page, so there they are drawn in a lighter shade of it: a rule
     for each such colour, for a page that is dark. The file, what is copied
     and what is written out have the colour chosen. Words on a highlight or
     in a filled cell stay as they are. */
  var lbLitWas=null;
  function lbLitWords(){
    var on=lbPageFollowsApp()&&deckIsDark(),page=on?tokens().c.page:'',
      words=!on?[]:[pres.flow].concat(Object.keys(pres.flows||{})
        .map(function(k){return pres.flows[k];}))
        .map(function(f){return (f&&f.html)||'';});
    if(lbLitWas&&lbLitWas.page===page&&lbLitWas.words.length===words.length
       &&words.every(function(w,i){return w===lbLitWas.words[i];})) return;
    lbLitWas={page:page,words:words};
    var css={};
    words.forEach(function(w){
      (w.match(/[^-]color: ?(#[0-9a-f]{6}|rgb\([\d ,]+\))/gi)||[])
        .forEach(function(m){
          var c=rgbOf(m.slice(7)),hex=c&&tokShade('rgb('+c.join()+')','l0');
          if(!hex||css[hex]!=null) return;
          css[hex]='';
          for(var n=0,lit=hex;contrast(lit,page)<4.5&&n<90;)
            lit=tokShade(hex,'l'+(n+=5));
          if(lit===hex) return;
          css[hex]=':is(.slide,.mini-diagram):not(.page-light) .lb-tx '
            +'[style*="color: rgb('+c.join(', ')+')"]'
            +':not([style*="background"],.lb-tx [style*="background"] *)'
            +'{color:'+lit+'!important}';
        });});
    var el=$('#lb-lit');
    css=Object.keys(css).map(function(k){return css[k];}).join('');
    if(!el&&!css) return;
    if(!el){
      el=document.createElement('style');el.id='lb-lit';
      deckEl.appendChild(el);
    }
    el.textContent=css;
  }
  function tokens(){
    var t=(pres&&pres.tokens)||{};
    var out={c:{},rad:TOKENS_DEFAULT.rad,gap:TOKENS_DEFAULT.gap};
    var dd=tokDefaults();
    Object.keys(dd).forEach(function(k){out.c[k]=dd[k];});
    if(t.c) Object.keys(t.c).forEach(function(k){
      if(t.c[k]) out.c[k]=t.c[k];});
    if(t.rad!=null&&isFinite(t.rad)) out.rad=+t.rad;
    if(t.gap!=null&&isFinite(t.gap)&&+t.gap>0) out.gap=+t.gap;
    /* typeof: a test lifts tokens() alone */
    if(typeof paperWhite!=='undefined'&&paperWhite
       &&typeof pageIsLight==='function'&&!pageIsLight(out.c.page)){
      out.c.page='#ffffff';
      Object.keys(TOKENS_LIGHT).forEach(function(k){out.c[k]=TOKENS_LIGHT[k];});
    }
    return out;
  }
  /* A shade of a deck colour. A reference may carry a shade after a ~:
     '@accent~l40' is the accent 40% of the way to white, '@accent~d25' a
     quarter of the way to black, as PowerPoint's Lighter and Darker, and it
     follows the deck colour: change the accent and its shades change.
     tokRef is the colour's name without the shade, so every reader that
     asks which deck colour a field wears still knows. */
  var TOK_SHADES=['l80','l60','l40','d25','d50'];
  function tokRef(v){
    if(typeof v!=='string'||v.charAt(0)!=='@') return '';
    var i=v.indexOf('~');
    return i>0?v.slice(1,i):v.slice(1);
  }
  function tokShadeOf(v){
    var i=(typeof v==='string')?v.indexOf('~'):-1;
    var sh=i>0?v.slice(i+1):'';
    return /^[ld]\d{1,2}$/.test(sh)?sh:'';
  }
  function tokShade(hex,sh){
    var m=/^([ld])(\d{1,2})$/.exec(sh||''),rgb=m&&rgbOf(hex);
    if(!rgb) return hex;
    var t=Math.min(100,+m[2])/100,to=m[1]==='l'?255:0;
    return '#'+rgb.map(function(x){
      var y=Math.round(x+(to-x)*t);
      return ('0'+Math.max(0,Math.min(255,y)).toString(16)).slice(-2);
    }).join('');
  }
  /* what a shade is called: "lighter 40%", "darker 25%" */
  function tokShadeSay(sh){
    var m=/^([ld])(\d{1,2})$/.exec(sh||'');
    return m?((m[1]==='l'?'lighter ':'darker ')+m[2]+'%'):'';
  }
  /* resolve against a given palette: a theme card has to be painted with
     the theme's own colours, not the deck's current ones */
  function tokValIn(v,c){
    var k=tokRef(v);
    if(!k) return v;
    var base=(c&&c[k])||TOKENS_DEFAULT.c[k]||'#39a9c0';
    /* (guarded: the resolver is lifted alone by the tests, and a shade
       is the only thing it needs from beside it) */
    var sh=(typeof tokShadeOf==='function')?tokShadeOf(v):'';
    return sh?tokShade(base,sh):base;
  }
  /* The one resolver. Identity for anything that is not a reference. */
  function tokVal(v){
    var k=tokRef(v);
    if(!k) return v;
    /* '' on a slide in no section means "the page's ink" at every
       `if(a.color) ... tokVal(a.color)` site, which is the right answer
       for a heading that asked to follow a section it is not in */
    var sh=(typeof tokShadeOf==='function')?tokShadeOf(v):'';
    if(k==='section'){
      var sc=sectionColorFor(paintSlide||(pres&&pres.slides||[])[cur])||'';
      return (sh&&sc)?tokShade(sc,sh):sc;
    }
    var c=tokens().c;
    var base=c[k]||TOKENS_DEFAULT.c[k]||'#39a9c0';
    return sh?tokShade(base,sh):base;
  }
  /* the deck's corner radius, written where CSS can see it */
  /* the name of Design's colours button, which a logbook calls its own
     (57g KIND_SAYS) */
  function deckColWord(){
    return typeof isLogbook==='function'&&isLogbook()?'Logbook colours'
      :'Theme colours';
  }
  /* ---- Theme colours govern what has no colour of its own ----
     A colour follows a token only if the object carries '@ink' in its own
     field, which happens only if you pick from the Deck row in a colour
     menu. So the five base colours are also written onto the slide and the
     CSS defaults read them: everything not given a colour of its own
     follows the deck's, and an explicit colour is still an inline style and
     still wins.
     They are written only when they differ from the default, and removed
     when they do not. That keeps the literal in the CSS the one source of
     the default, so a deck nobody has recoloured renders byte for byte as
     before. (--tk-rad works the same way.) */
  var TOK_BASE={ink:1,page:1,surface:1,heading:1,line:1};
  /* what the CSS reads besides the five base colours: the accent (a title
     slide's eyebrow) and Quiet (the slide number, header and footer), and
     the deck's typefaces, below. The panel's "everything else" stays the
     five. */
  var TOK_CSS=['ink','page','surface','heading','line','accent','quiet'];
  function applyTokens(slideEl){
    if(!slideEl) return;
    var t=tokens(),d=tokDefaults();   /* the page's own defaults */
    slideEl.style.setProperty('--tk-rad',t.rad+'px');
    TOK_CSS.forEach(function(k){
      var v=t.c[k];
      if(v&&v!==d[k]) slideEl.style.setProperty('--tk-'+k,v);
      else slideEl.style.removeProperty('--tk-'+k);
    });
    /* The deck's typefaces. A face would otherwise live only on a named
       style, baked onto the boxes that wear one, so a table, a chart's
       labels and a title slide's title, which wear none, would keep the
       app's sans under a serif deck. Body text's face is the deck's face;
       Title's and Subtitle's are a title slide's. Absent when the style
       names none. */
    [['font','body'],['tfont','title'],['sfont','subtitle']]
      .forEach(function(p){
        var f=deckFace(p[1]);
        if(f) slideEl.style.setProperty('--tk-'+p[0],fontCss(f));
        else slideEl.style.removeProperty('--tk-'+p[0]);
      });
  }
  /* the face a named style gives its words, or '' for the default */
  /* the room between a text box and its words as it is drawn: [left, top,
     right, bottom] in percent of the page's height (.an-text and
     .an-inset, deck.css) */
  function boxIns(a){
    if(Array.isArray(a.ins)&&a.ins.length===4) return a.ins;
    var em=+a.size||2.6,x=em*0.55,t=em*0.35,b=t;
    if(a.bg===0&&(!a.bdc||a.bdc==='none')){
      x=pageOf().poster?0.5:1;
      if(a.va!=='m'){
        t=x*0.6;b=Math.max(0,em*0.7-t);
        if(a.va==='b') t=[b,b=t][0];
      }
    }
    return [x,t,x,b];
  }
  function deckFace(id){
    var d=(typeof styleDef==='function')?styleDef(id):null;
    return (d&&d.font)||'';
  }
  /* ---- One slide, one colour context ----
     Every picture of a slide (the canvas, each thumbnail, each printed
     page, the presenter's previews, the story strip) is its own context:
     the deck's tokens are set on it and it is lit for its own page
     (pageBgOf: slide, then master, then deck). The CSS gives a .slide and a
     .mini-diagram a base colour from those, so nothing on a slide inherits
     the editor's chrome colours. */
  function slideContext(el,s){
    if(!el) return;
    applyTokens(el);
    el.classList.toggle('page-light',
      pageIsLight(s?pageBgOf(s):deckPageBg()));
  }
  /* the deck's own choice for a colour, or '' while it is the default its
     page gives it (the literal stays the default; the token answers once
     somebody picks one) */
  function tokOwn(k){
    /* asked per stroke and per chart, so it reads the stored value and
       builds the page's defaults only when there is one to compare --
       tokens() would build them twice, for the same answer */
    var c=(pres&&pres.tokens&&pres.tokens.c)||{},v=c[k];
    return (v&&v!==tokDefaults()[k])?v:'';
  }
  /* The answers a slide's own page gives for what has no colour of its own,
     for renderers that are not CSS (the chart, the .pptx), so they say what
     the CSS fallbacks say, page by page. */
  var LOOK_LIT={
    dark:{ink:'#ffffff',heading:'#f0f6fa',quiet:'#8aa0b0',
      chartInk:'#dbe7ef',grid:'#8aa0b033',box:'#0e1926',edge:'#ffffff2e'},
    light:{ink:'#1b2733',heading:'#16222c',quiet:'#4a5b68',
      chartInk:'#0b141d',grid:'#4a5b6833',box:'#ffffff',edge:'#00000024'}};
  function slideLook(s){
    var page=s?pageBgOf(s):deckPageBg(),light=pageIsLight(page);
    var lit=LOOK_LIT[light?'light':'dark'];
    var ink=tokOwn('ink'),line=tokOwn('line');
    return {page:page,light:light,
      ink:ink||lit.ink,heading:tokOwn('heading')||lit.heading,
      /* a chart's words, its quiet labels and its rules */
      chartInk:ink||lit.chartInk,quiet:tokOwn('quiet')||lit.quiet,
      grid:line?(/^#[0-9a-f]{6}$/i.test(line)?line+'33':line):lit.grid,
      axis:line||tokOwn('quiet')||lit.quiet,
      /* the ground and hairline of a text box with none of its own */
      box:tokOwn('surface')||lit.box,edge:line||lit.edge,
      font:deckFace('body')};
  }
  /* What a stroke with no colour of its own is drawn in, asked by every
     renderer (canvas, thumbnail, .pptx) rather than each keeping its own
     '#ff6b57'. A shape and an arrow follow "Lines and edges" once the deck
     has chosen one; until then they are coral, and a line or a freehand
     drawing is the quiet grey of its own page. Nothing is stamped on the
     drawing, so a theme chosen afterwards reaches it. */
  function defaultLine(a,s){
    var own=tokOwn('line');
    if(own) return own;
    if(a&&(a.k==='draw'||(a.k==='arrow'&&a.nohead))){
      var pg=pageBgOf(s||paintSlide||((pres&&pres.slides)||[])[cur]);
      return pageIsLight(pg)?'#44525c':'#8aa0b0';
    }
    return '#ff6b57';
  }
  /* A line or drawing made earlier carries the old default. The Line and
     Draw tools used to stamp the quiet grey of their page ('#8aa0b0', or
     '#44525c' on a light one) onto each at birth, so such lines stayed grey
     under a theme. Neither grey is a swatch, so on a line or a drawing it
     can only be that stamp, and it reads as no colour. (A shape or arrow's
     old coral is a swatch and may have been picked, so it is left alone.) */
  var OLD_LINE_GREY=/^#(8aa0b0|44525c)$/i;
  function strokeCol(a,s){
    var c=isShapeText(a)?a.bdc:(a&&a.color);
    if(c==='none') return 'transparent';
    if(c&&(a.k==='draw'||(a.k==='arrow'&&a.nohead))&&OLD_LINE_GREY.test(c))
      c='';
    return (c&&tokVal(c))||defaultLine(a,s);
  }
  /* ---- Who wears this colour ----
     A count of what each deck colour is actually on, because on a deck
     where nothing wears a token, changing one changes nothing on screen.
     Deep-walked rather than checked field by field, because a token can sit
     in a.color, bgc, txcol, fillc, line, bgcol, bdc, a slide's bg or
     border, a gradient stop or a style definition, and a field added later
     would silently stop being counted. */
  function tokUses(k){
    var ref='@'+k,out={boxes:0,slides:0,other:0};
    function hits(v,depth){
      /* a shade of it wears it too */
      if(typeof v==='string') return v===ref||v.indexOf(ref+'~')===0;
      if(!v||typeof v!=='object'||depth>6) return false;
      if(Array.isArray(v)){
        for(var i=0;i<v.length;i++) if(hits(v[i],depth+1)) return true;
        return false;
      }
      for(var q in v) if(hits(v[q],depth+1)) return true;
      return false;
    }
    (pres&&pres.slides||[]).forEach(function(sl){
      (sl.annots||[]).forEach(function(a){if(hits(a,0)) out.boxes++;});
      if(hits(sl.bg,0)||hits(sl.border,0)) out.slides++;
    });
    if(hits(pres&&pres.styles,0)) out.other++;
    if(hits(pres&&pres.components,0)) out.other++;
    if(hits(pres&&pres.masters,0)) out.other++;
    return out;
  }
  /* "3 boxes", "2 boxes · 1 slide", or plainly nothing */
  function tokUsesLabel(u,base){
    var bits=[];
    if(u.boxes) bits.push(u.boxes+' box'+(u.boxes===1?'':'es'));
    if(u.slides) bits.push(u.slides+' slide'+(u.slides===1?'':'s'));
    if(u.other) bits.push('the presentation');
    /* one of the five base colours is never unused: it is what everything
       falls back to. A base colour shows only its real counts, or nothing,
       rather than "not used yet" beside a slide full of colour. */
    return bits.length?bits.join(', '):(base?'':'not used yet');
  }
  /* changing a token is an ordinary edit: one markDirty, one undo step,
     and a refresh — which is the cascade, since nothing held a copy */
  /* The token swatches, injected at the head of both colour menus. They are
     ordinary .sw chips carrying data-c="@accent", so the delegated handler
     that drives every preset swatch drives these too and stores the
     reference rather than the colour. */
  function renderTokenSwatches(){
    /* Rebuilt only when what it shows changed. renderSlide asks on every
       slide change, and rebuilding both rows inside the ribbon would make
       every ribbon watcher look at the bar again. What they show is the
       deck's colours and, for text only, whether there are sections and the
       colour this slide's section resolves to; the row keeps the stamp it
       was built from. */
    var t0=tokens();
    var secOn=!!(pres&&pres.sections&&Object.keys(pres.sections).length);
    var sig=JSON.stringify([t0.c,secOn,secOn?(tokVal('@section')||''):'']);
    ['#fmt-txcol-menu','#fmt-fillcol-menu'].forEach(function(sel){
      var menu=$(sel); if(!menu) return;
      var row=menu.querySelector('.sw-tokrow');
      if(row&&row._tokSig===sig) return;
      if(!row){
        row=document.createElement('span');
        row.className='sw-tokrow';
        /* under Recently used, over Standard */
        menu.insertBefore(row,menu.querySelector('.sw-stdlab'));
      }
      row._tokSig=sig;
      row.innerHTML='';
      var isFill=(sel==='#fmt-fillcol-menu');
      var lab=document.createElement('span');
      lab.className='fmt-lab';
      /* One name, Theme colours: the row, the chips and the panel all use the
         name of the ribbon button. */
      lab.textContent=deckColWord();
      lab.title='Change these in Design \u203a '+deckColWord();
      row.appendChild(lab);
      var t=tokens(),seen={},shadeKeys=[];
      Object.keys(t.c).forEach(function(k){
        /* one chip a colour; "Heading text" and "Body text" are often one
           ink, and two white dots read as a mistake */
        var ck=String(t.c[k]).toLowerCase();
        if(seen[ck]) return;
        seen[ck]=1;
        var b=document.createElement('button');
        b.className='sw sw-tok';
        b.setAttribute('data-c','@'+k);
        b.style.background=t.c[k];
        var nm=TOKEN_LABELS[k]||k;
        b.title=nm;
        b.setAttribute('aria-label',nm+' (shared colour)');
        /* Wired here, not by the boot-time sweep. That sweep takes one
           snapshot of $$('#et-fmt .sw...') at load, so a chip built
           afterwards would look right and do nothing. */
        b.addEventListener('mousedown',function(e){
          if(activeTextEditable()) e.preventDefault();});
        /* the tab the menu is on: Border's deck colours set the border,
           Highlight's the highlight; elsewhere they set the fill and the
           text */
        b.addEventListener('click',function(){
          var m=b.closest('.sw-menu'),tg=m&&m.dataset.colorTarget;
          if(tg) applyColourTarget(tg,'@'+k);
          else if(isFill) applyFillColor('@'+k); else applyTextColor('@'+k);});
        row.appendChild(b);
        shadeKeys.push(k);
      });
      /* the shades, under the deck colours: a column of each, lighter to
         darker, as PowerPoint's theme colours are. Every one is a
         reference, so it follows when the deck colour changes */
      var grid=menu.querySelector('.sw-tokshades');
      if(!grid){
        grid=document.createElement('span');grid.className='sw-tokshades';
        row.parentNode.insertBefore(grid,row.nextSibling);
      }
      grid.innerHTML='';
      grid.style.gridTemplateColumns='repeat('+Math.max(1,shadeKeys.length)
        +',22px)';
      TOK_SHADES.forEach(function(sh){
        shadeKeys.forEach(function(k){
          var ref='@'+k+'~'+sh;
          var b=document.createElement('button');
          b.className='sw sw-tok sw-shade';
          b.setAttribute('data-c',ref);
          b.style.background=tokVal(ref);
          var nm=TOKEN_LABELS[k]||k;
          b.title=nm+', '+tokShadeSay(sh);
          b.setAttribute('aria-label',nm+', '+tokShadeSay(sh));
          b.addEventListener('mousedown',function(e){
            if(activeTextEditable()) e.preventDefault();});
          b.addEventListener('click',function(){
            var m=b.closest('.sw-menu'),tg=m&&m.dataset.colorTarget;
            if(tg) applyColourTarget(tg,ref);
            else if(isFill) applyFillColor(ref); else applyTextColor(ref);});
          grid.appendChild(b);
        });
      });
      /* One chip that means "whichever colour this slide's section has": a
         box given it follows the section, and "Update the style from this
         box" or "New variation of Heading 1" carries it into a style. Text
         only; a fill that changed colour per section is not offered. */
      if(!isFill&&pres&&pres.sections&&Object.keys(pres.sections).length){
        var sb=document.createElement('button');
        sb.className='sw sw-tok sw-sec';
        sb.setAttribute('data-c','@section');
        sb.style.background=tokVal('@section')||'#8aa0b0';
        sb.title='The colour of this slide’s section';
        sb.setAttribute('aria-label','Section colour (shared colour)');
        sb.addEventListener('mousedown',function(e){
          if(activeTextEditable()) e.preventDefault();});
        sb.addEventListener('click',function(){applyTextColor('@section');});
        row.appendChild(sb);
      }
    });
  }
  /* the editor for the registry itself */
  function openTokenPicker(anchor){
    var layoutPop=$('#deck-layout-pop');
    if(layoutPop) overlayHide(layoutPop);
    var old=$('#tok-pop'); if(old) old.remove();
    var m=document.createElement('div');
    m.className='sh-menu tok-pop';m.id='tok-pop';
    /* what the panel is, behind its heading's "?" */
    menuHead(m,deckColWord().toLowerCase()).appendChild(qBtn('The five colours every '
      +'slide is built from. Change one and everything without its own '
      +'colour follows. A saved style set carries them.',deckColWord()));
    var t=tokens();
    /* A picture of what the rows are. The five rows below are the page, its
       words, its headings, its boxes and its lines; the preview is a slide
       made of exactly those five, repainted as each one changes. */
    var pv=document.createElement('div');pv.className='tok-preview';
    pv.innerHTML='<div class="tok-pv-page"><div class="tok-pv-h">Heading'
      +'</div><div class="tok-pv-t">Body text on the page</div>'
      +'<div class="tok-pv-box">A box, with its edge</div></div>';
    function paintPv(){
      var c=tokens().c;
      var pg=pv.querySelector('.tok-pv-page');
      pg.style.background=tokVal(c.page||'#0b141d');
      pg.style.color=tokVal(c.ink||'#dce6ee');
      pv.querySelector('.tok-pv-h').style.color=tokVal(c.heading||c.ink||'');
      var bx=pv.querySelector('.tok-pv-box');
      bx.style.background=tokVal(c.surface||'');
      bx.style.borderColor=tokVal(c.line||'');
    }
    paintPv();
    m.appendChild(pv);
    /* what the panel is, not how the mechanism works */
    /* ...and what is true of style sets. The six built-in sets carry type,
       not colour (none defines `tokens`). A set you save does capture this
       palette (40-captions-and-components.js, tokens:deep(tokens())). */
    /* the explanation is in the heading's "?" */
    function tokRow(k){
      var row=document.createElement('div');row.className='ff-row';
      var sw=document.createElement('span');
      sw.className='sw sw-tok';sw.style.background=t.c[k];
      row.appendChild(sw);
      var nm=document.createElement('span');
      nm.className='tok-nm';nm.textContent=TOKEN_LABELS[k]||k;
      row.appendChild(nm);
      /* what this colour is actually on, so the rows are not abstract
         names */
      var use=document.createElement('span');
      var u=tokUses(k),base=!!TOK_BASE[k];
      use.className='tok-use'
        +((base||u.boxes||u.slides||u.other)?'':' tok-none');
      use.textContent=tokUsesLabel(u,base);
      use.title=base?'Used by everything without a colour of its own'
        :'Nothing uses this colour yet';
      row.appendChild(use);
      var inp=document.createElement('input');
      inp.type='color';inp.className='ff-in';
      inp.value=/^#[0-9a-f]{6}$/i.test(t.c[k])?t.c[k]:'#39a9c0';
      inp.setAttribute('aria-label',(TOKEN_LABELS[k]||k)+' colour');
      inp.addEventListener('change',function(){
        setToken('c',k,inp.value);
        sw.style.background=inp.value;
        paintPv();
      });
      row.appendChild(inp);
      return row;
    }
    /* Two lists, because these are two kinds of thing. Five of them are the
       deck (its page, words, headings, boxes, lines) and changing one
       changes the look of everything. The other five have no job: they are
       colours you can put on something, and mean nothing until you do. */
    var jobs=[],spare=[];
    Object.keys(t.c).forEach(function(k){
      (TOKEN_SPARE[k]?spare:jobs).push(k);});
    jobs.forEach(function(k){m.appendChild(tokRow(k));});
    if(spare.length){
      var used=[],idle=[];
      spare.forEach(function(k){
        var u=tokUses(k);
        ((u.boxes||u.slides||u.other)?used:idle).push(k);});
      /* a heading and its note only over extra colours something wears */
      if(used.length){
        menuHead(m,'extra colours');
        var note2=document.createElement('div');
        note2.className='ff-none';
        note2.textContent='A change here reaches every box using the colour.';
        m.appendChild(note2);
      }
      used.forEach(function(k){m.appendChild(tokRow(k));});
      /* the ones nothing wears wait behind one button, so the list holds
         only what is in use and they can still be set */
      if(idle.length){
        var more=document.createElement('button');
        more.className='dbtn vw-opt';more.type='button';
        more.innerHTML=bic('plus')+'<span>'
          +(used.length?'More extra colours':'Extra colours')+'</span>';
        more.title='Colours no box uses yet';
        more.addEventListener('click',function(e){
          e.stopPropagation();
          more.remove();
          idle.forEach(function(k){m.appendChild(tokRow(k));});
        });
        m.appendChild(more);
      }
    }
    /* Corner and spacing settings have their own Corners and gaps door. A
       panel called Shared colours ends when the colours end. */
    ((typeof deckEl!=='undefined'&&deckEl)||document.body).appendChild(m);
    m.hidden=true;
    overlayShow(anchor,m);
    floatMenu(anchor||$('#dsg-styles')||$('#edit-tools'),m);
    if(typeof floatBelowRibbon==='function') floatBelowRibbon(m);
    new MutationObserver(function(){
      if(m.hidden&&m.parentNode) m.remove();
    }).observe(m,{attributes:true,attributeFilter:['hidden']});
  }
  /* Deck-wide geometry is useful, just not inside a colour editor. Keep
     both settings together because each controls spacing shared by many
     objects rather than the selected object's own size or position. */
  function openDeckLayoutPicker(anchor){
    var colours=$('#tok-pop');
    if(colours) overlayHide(colours);
    var old=$('#deck-layout-pop');
    if(old){overlayHide(old);return;}
    var m=document.createElement('div');
    m.className='sh-menu tok-pop deck-layout-pop';
    m.id='deck-layout-pop';
    var t=tokens();
    var rr=document.createElement('div');rr.className='ff-row';
    var rl=document.createElement('span');
    rl.className='tok-nm';rl.textContent='Roundness of box corners';
    rr.appendChild(rl);
    var ri=document.createElement('input');
    ri.type='number';ri.min='0';ri.max='40';ri.className='ff-in';
    ri.value=String(t.rad);
    ri.setAttribute('aria-label','Corner radius in pixels');
    ri.addEventListener('change',function(){
      var v=Math.max(0,Math.min(40,+ri.value||0));
      setToken('rad',null,v);
    });
    rr.appendChild(ri);
    var ru=document.createElement('span');
    ru.className='fmt-unit';ru.textContent='px';rr.appendChild(ru);
    m.appendChild(rr);
    var gr=document.createElement('div');gr.className='ff-row';
    var gl=document.createElement('span');
    /* plain wording for the gap the align/distribute commands use (see
       35-arranging.js) */
    gl.className='tok-nm';gl.textContent='Space between arranged boxes';
    gr.appendChild(gl);
    var gi=document.createElement('input');
    gi.type='number';gi.min='0.5';gi.max='20';gi.step='0.5';
    gi.className='ff-in';gi.value=String(t.gap);
    gi.setAttribute('aria-label','Spacing gap, in percent of the page');
    gi.addEventListener('change',function(){
      var v=Math.max(0.5,Math.min(20,+gi.value||3));
      setToken('gap',null,v);
    });
    gr.appendChild(gi);
    var gu=document.createElement('span');
    gu.className='fmt-unit';gu.textContent='%';gr.appendChild(gu);
    m.appendChild(gr);
    /* inside the editor's layer and on the overlay stack: Escape and an
       outside click close it as they close every other menu, and a colour
       picker opened from inside it does not close it */
    ((typeof deckEl!=='undefined'&&deckEl)||document.body).appendChild(m);
    m.hidden=true;
    overlayShow(anchor,m);
    floatMenu(anchor||$('#dsg-styles')||$('#edit-tools'),m);
    if(typeof floatBelowRibbon==='function') floatBelowRibbon(m);
    new MutationObserver(function(){
      if(m.hidden&&m.parentNode) m.remove();
    }).observe(m,{attributes:true,attributeFilter:['hidden']});
  }
  (function(){
    var b=$('#dsg-tokens');
    if(b) b.addEventListener('click',function(e){
      e.stopPropagation();
      var open=$('#tok-pop');
      if(open){overlayHide(open);return;}
      openTokenPicker(this);});
    var l=$('#dsg-layout');
    if(l) l.addEventListener('click',function(e){
      e.stopPropagation();openDeckLayoutPicker(this);});
  })();
  function setToken(kind,key,val){
    pres.tokens=pres.tokens||{};
    if(kind==='c'){
      pres.tokens.c=pres.tokens.c||{};
      pres.tokens.c[key]=val;
    } else pres.tokens[kind]=val;
    markDirty();
    /* the ribbon's quick row paints deck references live, so it has to be
       repainted when one of them changes */
    quickSwatchSync(true);
    refresh();
  }
  /* ---- Style sets ----
     A style set is the whole type registry in one named object: every
     style's size, weight, face and colour together. `pres.styles` already
     is that object, so applying a set is one assignment and one re-stamp,
     and saving one is a copy.

     Called a style set, not a theme, because "Theme" in this app is the
     chrome's colour scheme (app.js SCHEMES), and two things with the same
     word one bar apart would be unreadable. Word uses "style set" for
     this.

     Sizes are percentages of page height, the same unit a.size uses, so a
     set means the same on a 16:9 slide and on an A0 poster. */
  var STYLE_SETS=[
    {id:'clean',label:'Clean',
     note:'Sans throughout, the built-in scale. A safe default.',
     styles:{
       title:{size:7.2,b:1},subtitle:{size:3.4},
       h1:{size:5.0,b:1},h2:{size:3.8,b:1},
       h3:{size:3.0,b:1},body:{size:3.9},small:{size:2.0},
       caption:{size:1.7,i:1,color:'@quiet'}}},
    {id:'editorial',label:'Editorial',
     note:'Serif headings, sans body text, wide spacing.',
     styles:{
       title:{size:7.6,b:1,font:'serif'},
       subtitle:{size:3.4,i:1,font:'serif',color:'@quiet'},
       h1:{size:5.2,b:1,font:'serif'},
       h2:{size:3.9,b:1,font:'serif'},
       h3:{size:3.0,b:0,i:1,font:'serif'},
       body:{size:2.5,lh:1.5},small:{size:1.95,lh:1.4},
       caption:{size:1.6,i:1,font:'serif',color:'@quiet'}}},
    {id:'bold',label:'Bold',
     note:'Heavy sans and big titles, for large rooms.',
     styles:{
       title:{size:9.0,b:1},subtitle:{size:4.0,color:'@quiet'},
       h1:{size:6.2,b:1},h2:{size:4.4,b:1},
       h3:{size:3.3,b:1},body:{size:3.0,b:0},small:{size:2.3},
       caption:{size:1.9,b:1,color:'@quiet'}}},
    {id:'academic',label:'Academic',
     note:'Serif everywhere, modest sizes, generous leading.',
     styles:{
       title:{size:6.4,b:1,font:'serif'},
       subtitle:{size:3.0,i:1,font:'serif',color:'@quiet'},
       h1:{size:4.4,b:1,font:'serif'},
       h2:{size:3.4,b:1,font:'serif'},
       h3:{size:2.8,b:0,i:1,font:'serif'},
       body:{size:2.4,font:'serif',lh:1.5,pspace:0.5},
       small:{size:1.9,font:'serif',lh:1.4},
       caption:{size:1.6,i:1,font:'serif',color:'@quiet'}}},
    {id:'minimal',label:'Minimal',
     note:'Light weights and small headings, so the figures stand out.',
     styles:{
       title:{size:5.6},subtitle:{size:2.8,color:'@quiet'},
       h1:{size:4.0},h2:{size:3.1},h3:{size:2.6},
       body:{size:2.4,lh:1.55},small:{size:1.9,lh:1.45},
       caption:{size:1.55,color:'@quiet'}}},
    {id:'poster',label:'Poster',
     note:'Sized for a printed sheet read from a metre away.',
     styles:{
       title:{size:4.6,b:1},subtitle:{size:2.2,color:'@quiet'},
       h1:{size:3.2,b:1},h2:{size:2.5,b:1},
       h3:{size:2.1,b:1},body:{size:1.7},small:{size:1.45},
       caption:{size:1.25,i:1,color:'@quiet'}}}
  ];
  /* ---- Colour themes ----
     A second axis beside the style sets. A set is the type (sizes, weights,
     faces) and is colour neutral. A theme is the colour: a palette of the
     ten deck tokens, plus which token each built-in style wears for its
     ink, its ground and its edge. The two are independent, so Editorial
     type under Business colours is a real choice.

     A theme never writes a literal into a style. Every colour a style says
     is '@name' and the palette says what the name means, so applying a
     second theme re-resolves every box, and a variation (which keeps only
     its own delta) re-resolves too. Built-in themes name all ten tokens and
     all eight built-in styles, so no zero-fill list is needed. */
  var COLOUR_THEMES=[
    {id:'business',label:'Business',
     note:'Slate boxes, deep-blue headings, a light page.',
     page:'@page',
     tokens:{c:{page:'#eef1f4',surface:'#d9dee5',heading:'#1c3d6e',
       ink:'#1f2933',accent:'#2f6db5',line:'#b9c2cc',quiet:'#5f6f80',
       warm:'#c0392b',lift:'#d98e04',calm:'#2e8b6f'}},
     styles:{
       title:{color:'@heading',bg:'@surface',bdc:'@line'},
       subtitle:{color:'@quiet',bg:'@surface',bdc:'@line'},
       h1:{color:'@heading',bg:'@surface',bdc:'@line'},
       h2:{color:'@heading',bg:'@surface',bdc:'@line'},
       h3:{color:'@heading',bg:'@surface',bdc:'@line'},
       body:{color:'@ink',bg:'@surface',bdc:'@line'},
       small:{color:'@ink',bg:'@surface',bdc:'@line'},
       caption:{color:'@quiet',bg:'none',bdc:'none'}}},
    {id:'exciting',label:'Exciting',
     note:'A dark page, coral headings, no boxes.',
     page:'@page',
     tokens:{c:{page:'#120a1f',surface:'#1f1233',heading:'#ff6b57',
       ink:'#f6f0ff',accent:'#ffb347',line:'#5a3d8a',quiet:'#b39ddb',
       warm:'#ff4d6d',lift:'#ffd166',calm:'#4dd0e1'}},
     styles:{
       title:{color:'@heading',bg:'none',bdc:'none'},
       subtitle:{color:'@quiet',bg:'none',bdc:'none'},
       h1:{color:'@heading',bg:'none',bdc:'none'},
       h2:{color:'@accent',bg:'none',bdc:'none'},
       h3:{color:'@accent',bg:'none',bdc:'none'},
       body:{color:'@ink',bg:'none',bdc:'none'},
       small:{color:'@ink',bg:'none',bdc:'none'},
       caption:{color:'@quiet',bg:'none',bdc:'none'}}},
    {id:'paper',label:'Paper',
     note:'Near-white page, near-black ink, one muted accent.',
     page:'@page',
     tokens:{c:{page:'#fbfaf6',surface:'#f1efe8',heading:'#1a1a1a',
       ink:'#2b2b2b',accent:'#8a5a2b',line:'#d8d3c6',quiet:'#7a7468',
       warm:'#b5473a',lift:'#c98a2a',calm:'#4f7f6a'}},
     styles:{
       title:{color:'@heading',bg:'none',bdc:'none'},
       subtitle:{color:'@quiet',bg:'none',bdc:'none'},
       h1:{color:'@heading',bg:'none',bdc:'none'},
       h2:{color:'@heading',bg:'none',bdc:'none'},
       h3:{color:'@accent',bg:'none',bdc:'none'},
       body:{color:'@ink',bg:'none',bdc:'none'},
       small:{color:'@ink',bg:'none',bdc:'none'},
       caption:{color:'@quiet',bg:'none',bdc:'none'}}},
    {id:'midnight',label:'Midnight',
     note:'The built-in dark page, with boxed body text.',
     page:'@page',
     tokens:{c:{page:'#0b141d',surface:'#16273a',heading:'#ffffff',
       ink:'#e6eef5',accent:'#39a9c0',line:'#2c4257',quiet:'#8aa0b0',
       warm:'#ff6b57',lift:'#f0a848',calm:'#46a892'}},
     styles:{
       title:{color:'@heading',bg:'none',bdc:'none'},
       subtitle:{color:'@quiet',bg:'none',bdc:'none'},
       h1:{color:'@heading',bg:'none',bdc:'none'},
       h2:{color:'@accent',bg:'none',bdc:'none'},
       h3:{color:'@accent',bg:'none',bdc:'none'},
       body:{color:'@ink',bg:'@surface',bdc:'@line'},
       small:{color:'@ink',bg:'@surface',bdc:'@line'},
       caption:{color:'@quiet',bg:'none',bdc:'none'}}}
  ];
  /* ---- Ready-made looks for a heading ----
     A preset is a variation that does not exist until it is asked for. Each
     row in the Text styles menu names a delta; the first click mints the
     variation (addVariant) with exactly that delta and stamps the box. From
     then on it is an ordinary variation: it has a rail row and a swatch
     chip in the Style system, follows its parent for everything the delta
     does not say, and is deleted like any other. Nothing is added to a deck
     that never clicks.

     Every colour is a '@name' reference, so a preset resolves against
     whatever colour theme the deck wears rather than fixing a hex. */
  var PRESET_LOOKS=[
    {id:'business',label:'Business',
     note:'boxed, in the heading colour',
     delta:{color:'@heading',bg:'@surface',bdc:'@line'}},
    {id:'exciting',label:'Exciting',
     note:'the warm colour, unboxed',
     delta:{color:'@warm',bg:'none',bdc:'none'}},
    {id:'accent',label:'Accent',
     note:'the accent colour',
     delta:{color:'@accent'}},
    {id:'quiet',label:'Muted',
     note:'the muted colour, not bold',
     delta:{color:'@quiet',b:0}},
    {id:'by-section',label:'By section',
     note:'takes its section\u2019s colour',
     delta:{color:'@section'}}
  ];
  /* the variation this preset already made under this parent, if any:
     by (parent, label), which is what the user sees and what makes a
     second click on the same row a no-op rather than a second copy */
  function presetVariantOf(base,look){
    var hit=null;
    variantsOf(base).forEach(function(v){
      var d=styleDef(v);
      if(d&&d.label===look.label) hit=v;
    });
    return hit;
  }
  function ensurePresetLook(base,look){
    var have=presetVariantOf(base,look);
    if(have) return have;
    var v=addVariant(look.label,base);
    if(!v) return null;
    deckStyles()[v.id]=deep(look.delta);
    return v.id;
  }
  var THEMEKEY='jv-deck-colours:';
  function myColourThemes(){
    try{
      var l=JSON.parse(lsGet(THEMEKEY+SCOPE)||'[]');
      return Array.isArray(l)?l:[];
    }catch(e){return [];}
  }
  function saveMyColourThemes(list){
    lsSet(THEMEKEY+SCOPE,JSON.stringify(list));
    if(typeof xtraOwe==='function') xtraOwe();
  }
  function allColourThemes(){
    return COLOUR_THEMES.concat(myColourThemes());
  }
  function colourThemeById(id){
    var hit=null;
    allColourThemes().forEach(function(t){if(t&&t.id===id) hit=t;});
    return hit;
  }
  /* the palette a theme resolves against: its own over the defaults,
     so a saved theme that named eight tokens still answers all ten */
  function themePalette(t){
    var c={};
    Object.keys(TOKENS_DEFAULT.c).forEach(function(k){c[k]=TOKENS_DEFAULT.c[k];});
    if(t&&t.tokens&&t.tokens.c)
      Object.keys(t.tokens.c).forEach(function(k){
        if(t.tokens.c[k]) c[k]=t.tokens.c[k];});
    return c;
  }
  /* ---- A theme can leave the background alone ----
     The page is one of a palette's colours, so picking a theme would turn
     every slide of a dark deck light whether or not the page was what you
     were changing. A tick box beside the theme cards says whether the page
     comes along. Ticked, the theme sets the page, which its inks were
     chosen against; unticked, the deck keeps its page and the theme brings
     everything else. A style set that carries a palette replaces the same
     pres.tokens, so the same box governs it. A slide's own background and a
     master's are untouched either way. Remembered per project, like the
     other options. */
  var THEMEBG_KEY='semopts:'+SCOPE+':theme-page';
  function themeTakesPage(){return lsGet(THEMEBG_KEY)!=='0';}
  function setThemeTakesPage(on){lsSet(THEMEBG_KEY,on?'1':'0');}
  /* put the deck's own page back over a palette that has just replaced
     it: the colour it named, or none at all when it named none -- a
     deck on the default page stays on the default page */
  function keepDeckPage(prev){
    var pg=prev&&prev.c&&prev.c.page;
    pres.tokens=pres.tokens||{};
    if(pg){pres.tokens.c=pres.tokens.c||{};pres.tokens.c.page=pg;}
    else if(pres.tokens.c) delete pres.tokens.c.page;
  }
  /* apply a theme: the palette replaces (a colour the theme does not name
     is the built-in one, not whatever the last theme left), the colour
     fields of every root style are written or cleared, a variation keeps
     its own delta, and every wearer is re-stamped. The type (size, weight,
     face) is the set's and is not touched.
     What a box said for itself stays: the re-stamp would write the style's
     colours over every wearer, so a Heading 1 coloured by hand would lose
     it. As in PowerPoint, direct formatting survives a theme change: the
     fields a box holds against its style are read before the registry
     changes and given back after (the paste re-stamp's own helpers). */
  function applyColourTheme(id){
    var t=colourThemeById(id); if(!t) return 0;
    var keep=new Map();
    (pres.slides||[]).forEach(function(sl){
      (sl.annots||[]).forEach(function(a){
        var o=styleOwnFields(a);
        if(o&&Object.keys(o).length) keep.set(a,o);
      });
    });
    var prevTok=deep(pres.tokens||{});
    pres.tokens=deep(t.tokens||{});
    var st=deckStyles();
    styleOrder().forEach(function(k){
      if(parentOf(k)) return;
      var src=(t.styles||{})[k];
      var rec=st[k]||(st[k]={});
      if(STYLE_DEFAULTS[k]&&!rec.label) rec.label=STYLE_DEFAULTS[k].label;
      ['color','bg','bdc'].forEach(function(p){
        if(src&&src[p]) rec[p]=src[p]; else delete rec[p];});
    });
    /* a theme's page colour is the page token (a saved theme carries it
       inside tokens.c already; `page` is the older field) */
    if(t.page&&t.page!=='@page'){
      pres.tokens.c=pres.tokens.c||{};pres.tokens.c.page=t.page;}
    if(!themeTakesPage()) keepDeckPage(prevTok);
    if(typeof applyPageBg==='function') applyPageBg();
    return restyleAll(null,null,keep);
  }
  /* whether the headings and the body text still read on the page they
     have landed on: asked after a theme that kept the deck's page, whose
     inks were chosen for another one. The ground is the style's own box
     where it has one, else the page. */
  function themeReadsOnPage(){
    var pg=tokVal('@page'),bad=0;
    [['h1','@heading'],['body','@ink']].forEach(function(p){
      var d=styleDef(p[0])||{};
      var gr=(d.bg&&d.bg!=='none')?tokVal(d.bg):pg;
      var c=contrast(tokVal(d.color||p[1]),gr);
      if(c!=null&&c<3) bad++;
    });
    return !bad;
  }
  /* a theme of your own: the resolved palette, so every name is present
     even on a deck that only ever changed one, and the colour fields of
     each root style as they stand */
  function saveColourTheme(nm){
    var st={};
    styleOrder().forEach(function(id){
      if(parentOf(id)) return;
      var d=styleDef(id); if(!d) return;
      var o={};
      ['color','bg','bdc'].forEach(function(p){if(d[p]) o[p]=d[p];});
      if(Object.keys(o).length) st[id]=o;
    });
    var t={id:'ct'+Date.now().toString(36),label:nm,
      note:'Saved from \u201c'+(pres.name||'a presentation')+'\u201d.',
      page:tokens().c.page||'',tokens:{c:tokens().c,rad:tokens().rad,
      gap:tokens().gap},styles:st};
    var list=myColourThemes();list.push(t);saveMyColourThemes(list);
    return t;
  }
  /* sets you saved yourself live in localStorage rather than on the deck:
     the whole point of naming a look is using it on the next presentation
     too, and anything on `pres` travels with one file only. */
  var SETKEY='jv-deck-sets:';
  function myStyleSets(){
    try{
      var l=JSON.parse(lsGet(SETKEY+SCOPE)||'[]');
      return Array.isArray(l)?l:[];
    }catch(e){return [];}
  }
  function saveMyStyleSets(list){
    lsSet(SETKEY+SCOPE,JSON.stringify(list));
    if(typeof xtraOwe==='function') xtraOwe();
  }
  function allStyleSets(){
    return STYLE_SETS.concat(myStyleSets());
  }
  /* ---- Your styles and layouts, as a file ----
     Saved type sets, colour themes and slide layouts live in this
     browser's storage and apply to every deck opened here. They go out as
     one .json file and come back in: what is already here is kept, an
     entry the same but for its id is taken once, and one whose id is taken
     by something different is given a new id. */
  var LIBKIND='junoview-styles-and-layouts';
  function libData(){
    return {kind:LIBKIND,v:1,styleSets:myStyleSets(),
      colourThemes:myColourThemes(),layouts:arrList()};
  }
  function libCount(d){
    var n=(d.styleSets||[]).length+(d.colourThemes||[]).length
      +(d.layouts||[]).length;
    return n+' saved style'+(n===1?'':'s')+' and layout'+(n===1?'':'s');
  }
  /* is anything saved? Export is there only when there is */
  function libAny(){
    var d=libData();
    return !!(d.styleSets.length||d.colourThemes.length||d.layouts.length);
  }
  function libExport(){
    var d=libData();
    var a=document.createElement('a');
    a.href=URL.createObjectURL(new Blob([JSON.stringify(d,null,1)],
      {type:'application/json'}));
    a.download='Junoview styles and layouts.json';
    a.click();
    setTimeout(function(){URL.revokeObjectURL(a.href);},2000);
    toast('Downloaded '+a.download);
  }
  /* `have` + `come`, by id: pure, so the rules are tested as they run */
  function libSig(x){
    var c={};
    Object.keys(x).sort().forEach(function(k){if(k!=='id') c[k]=x[k];});
    return JSON.stringify(c);
  }
  function libMerge(have,come){
    var out=(have||[]).slice(),added=0,ids={},sig={};
    out.forEach(function(x){
      if(!x||typeof x!=='object') return;
      if(x.id) ids[x.id]=1;
      sig[libSig(x)]=1;
    });
    (Array.isArray(come)?come:[]).forEach(function(x,i){
      if(!x||typeof x!=='object'||Array.isArray(x)) return;
      var j=libSig(x);
      if(sig[j]) return;
      var y=JSON.parse(JSON.stringify(x));
      if(!y.id||ids[y.id])
        y.id=(y.id||'imp')+'-'+Date.now().toString(36)+i;
      ids[y.id]=1;sig[j]=1;out.push(y);added++;
    });
    return {list:out,added:added};
  }
  /* `done` redraws whichever dialog asked */
  function libImport(done){
    var inp=document.createElement('input');
    inp.type='file';inp.accept='.json,application/json';
    inp.addEventListener('change',function(){
      var f=inp.files&&inp.files[0]; if(!f) return;
      f.text().then(function(t){
        var d=null;
        try{d=JSON.parse(t);}catch(e){}
        if(!d||d.kind!==LIBKIND){
          toast('That file is not a Junoview styles and layouts file',6000);
          return;
        }
        var s1=libMerge(myStyleSets(),d.styleSets),
            c1=libMerge(myColourThemes(),d.colourThemes),
            l1=libMerge(arrList(),d.layouts);
        if(s1.added) saveMyStyleSets(s1.list);
        if(c1.added) saveMyColourThemes(c1.list);
        if(l1.added) arrSave(l1.list);
        var n=s1.added+c1.added+l1.added;
        toast(n?'Added '+libCount({styleSets:new Array(s1.added),
          colourThemes:new Array(c1.added),layouts:new Array(l1.added)})
          :'Everything in that file is here already',5000);
        if(n&&typeof done==='function') done();
      },function(){toast('That file could not be read',6000);});
    });
    inp.click();
  }
  function styleSetById(id){
    var hit=null;
    allStyleSets().forEach(function(t){if(t&&t.id===id) hit=t;});
    return hit;
  }
  /* apply a set: replace the registry and re-stamp every box wearing a
     name. Custom TYPES are kept — they are your vocabulary, not the
     look — and a set that says nothing about one keeps whatever it had. */
  function applyStyleSet(id){
    var t=styleSetById(id); if(!t) return 0;
    var next={};
    Object.keys(t.styles||{}).forEach(function(k){
      var o=deep(t.styles[k]);
      /* a name you gave a built-in survives a set */
      if(STYLE_DEFAULTS[k]) o.label=styleDef(k).label;
      /* Spell out the properties the set does not want. styleDef merges an
         override over the built-in, so a key the set omits keeps whatever
         the built-in said: "Bold", whose caption is upright, would still
         give italic captions because the built-in Caption is italic.
         Writing a falsy value makes applyStyleTo's `if(d.i) … else delete`
         clear it, so a set means exactly what it says. */
      /* the one list (STYLE_FIELDS), so no field is left out: a set that
         said nothing about backgrounds would otherwise leave the previous
         set's boxes standing under its headings. Zero is safe for every
         field: applyStyleTo deletes on falsy, and align has no else at
         all. */
      STYLE_FIELDS.forEach(function(p){
        if(o[p]===undefined) o[p]=0;});
      /* On a poster the set brings its faces, weights and colours and the
         page keeps its scale. A set's sizes are the 16:9 ladder's (Bold's
         9.0% title is a third of an A0 sheet), so where the template seeded
         a scale, the page's size for that type wins. The replace below
         still replaces, and the seed survives it. */
      if(pres.scale&&pres.scale[k]>0) o.size=pres.scale[k];
      next[k]=o;
    });
    /* a custom type keeps the size it had unless the set names it, so
       applying a set does not silently flatten types you invented */
    (pres.types||[]).forEach(function(ct){
      if(ct&&ct.id&&!next[ct.id]&&pres.styles&&pres.styles[ct.id])
        next[ct.id]=pres.styles[ct.id];
    });
    pres.styles=next;
    /* a set may bring its own tokens. It replaces rather than merges,
       for the reason applyStyleSet spells out about styles: a set means
       exactly what it says, and a colour it does not name should be the
       built-in one rather than whatever the last set happened to leave
       behind. */
    var prevTok=deep(pres.tokens||{});
    if(t.tokens) pres.tokens=deep(t.tokens);
    if(t.tokens&&!themeTakesPage()) keepDeckPage(prevTok);
    return restyleAll(null);
  }
  /* ---- AUTO-STYLE ------------------------------------------------------
     The half that matters. Most decks have never used a named style, so
     applying a set to one changes nothing — there is nothing wearing a
     name to re-stamp. So the boxes are named first, by what they already
     look like, using the bands the standardise check already computes.

     This is the opposite of stdAdopt, deliberately. Adopting a band keeps
     the band's own numbers so nothing moves; auto-styling replaces them,
     because moving is the entire request ("instead of having to go
     through and do everything yourself"). */
  function autoStyleDeck(id){
    var t=styleSetById(id); if(!t) return null;
    var boxes=stdBoxes().filter(function(p){
      return !(p.a.style&&STYLE_DEFAULTS[p.a.style]);});
    var named=0;
    if(boxes.length){
      var bands=stdName(stdBands(boxes));
      bands.forEach(function(b){
        b.boxes.forEach(function(p){
          p.a.style=b.suggest;named++;});
      });
    }
    var n=applyStyleSet(id);
    return {named:named,styled:n,set:t};
  }
  /* ---- Types of your own ----
     The seven built-ins are a type scale, not a vocabulary. A deck that
     wants a "Quote" or a "Source note" would otherwise format those boxes
     by hand and let them drift apart, which named styles exist to stop.

     A custom type is a full definition on pres.types, and
     syncCustomTypes() grafts it into STYLE_DEFAULTS at load. Four places
     index STYLE_DEFAULTS[id] directly, and every menu, specimen row,
     applyStyleTo and the exporters read the registry without asking whether
     an id is built in, so one live registry fixes all of them at once.

     It is an array, not a map, because the order is the feature: a type
     scale reads top to bottom. It is a separate key from pres.styles
     because the style manager's reset does `delete pres.styles`: "back to
     the built-in sizes" must never throw away the types you made. */
  function customTypes(){
    if(!Array.isArray(pres.types)) pres.types=[];
    return pres.types;
  }
  /* rebuild STYLE_DEFAULTS from the built-ins plus this deck's types.
     It has to run on every path that installs a new `pres`, or deck A's
     types leak into deck B - which is why it is the first thing
     histReset() does, that being the one funnel every new presentation
     passes through. */
  function syncCustomTypes(){
    /* Impossible by construction: the first presentation loads from the
       boot sequence at the end of the file, after STYLE_DEFAULTS is
       assigned, so this guard never fires. It stays as a pure bail-out in
       case a future caller runs earlier. */
    if(!STYLE_DEFAULTS) return;
    Object.keys(STYLE_DEFAULTS).forEach(function(id){
      if(BUILTIN_STYLE_IDS.indexOf(id)<0) delete STYLE_DEFAULTS[id];
    });
    (Array.isArray(pres&&pres.types)?pres.types:[]).forEach(function(t){
      if(!t||!t.id||BUILTIN_STYLE_IDS.indexOf(t.id)>=0) return;
      var d={label:String(t.label||'Style')};
      /* A variation leaves out what it does not change, so a missing size
         means "my parent's", not 2.6. A variation meaning "Heading 1, but
         navy" defaulted here would be grafted at body size, applyStyleTo
         would shrink every box wearing it, and the family would report as
         drift. A type with no parent keeps the default: it has nothing to
         inherit. */
      if(typeof t.size==='number'&&t.size>0) d.size=t.size;
      else if(!t.of) d.size=3.9;
      /* the parent, carried explicitly rather than through STYLE_FIELDS:
         in that list it would also be copied by addCustomType's loop, so
         a plain new type based on a variation would silently become a
         variation of the same parent. Basing a type on one is not the
         same act as varying it. */
      if(t.of&&t.of!==t.id) d.of=String(t.of);
      STYLE_FIELDS.forEach(function(k){
        if(t[k]!==undefined) d[k]=t[k];});
      STYLE_DEFAULTS[t.id]=d;
    });
    /* a type of your own gets a tile on Text. This runs after the registry
       is written: styleOrder() drops an id that is not yet in
       STYLE_DEFAULTS, so running first would leave a new style without a
       tile until something rebuilt the strip. */
    if(typeof txStripSync==='function') txStripSync(true);
    if(typeof kitSync==='function') kitSync();
  }
  /* the order the menus walk: the built-in scale first, then yours, in
     the order you made them. STYLE_ORDER itself stays exactly as it was -
     it is the built-in list, and BUILTIN_STYLE_IDS is taken from it. */
  function styleOrder(){
    var out=STYLE_ORDER.slice();
    (Array.isArray(pres&&pres.types)?pres.types:[]).forEach(function(t){
      if(t&&t.id&&out.indexOf(t.id)<0&&STYLE_DEFAULTS[t.id]) out.push(t.id);
    });
    return out;
  }
  /* "is this a heading" stopped being a fixed list of four the moment you
     could invent a type: your "Section label" probably is one and your
     "Pull quote" is not, and only you can say. The built-ins keep their
     answer, so nothing that worked yesterday changes. */
  function isHeadingStyle(id){
    if(HEADING_STYLES.indexOf(id)>=0) return true;
    /* Asked of the resolved definition, not the raw entry. A variation
       stores only what it changes, so a variation of Heading 1 says nothing
       about `head`. The root check covers a variation of a built-in heading
       (whose head-ness is the HEADING_STYLES literal, not a field); the
       resolved flag covers a variation of a custom one. Without this a
       variation would fall outside the outline, "apply to all headings"
       and the talk panel's heading bucket. */
    if(HEADING_STYLES.indexOf(styleRoot(id))>=0) return true;
    var d=styleDef(id);
    return !!(d&&d.head);
  }
  function headingStyles(){
    return styleOrder().filter(isHeadingStyle);
  }
  /* an id must never collide with a built-in: a deck file naming its own
     type "h1" would silently redefine Heading 1 for everyone who opened
     it. Minted from a counter rather than from the label, so renaming a
     type does not orphan every box wearing it. */
  function mintTypeId(){
    var n=1,ids={};
    customTypes().forEach(function(t){if(t&&t.id) ids[t.id]=1;});
    while(ids['t'+n]||BUILTIN_STYLE_IDS.indexOf('t'+n)>=0) n++;
    return 't'+n;
  }
  function addCustomType(label,base){
    var b=styleDef(base)||STYLE_DEFAULTS.body;
    var t={id:mintTypeId(),label:String(label||'My style'),size:b.size};
    /* `head` travels too now: a style based on Heading 2 is a
       heading, and the old list quietly said otherwise */
    STYLE_FIELDS.forEach(function(k){
      if(b[k]!==undefined) t[k]=b[k];});
    /* isHeadingStyle answers for title/h1/h2/h3 out of the HEADING_STYLES
       literal, so those four bases carry no `head` key for the loop above
       to find. Asked of isHeadingStyle rather than of the field, so a type
       based on one is still a heading (outline, "apply to all headings",
       the talk panel's heading size bucket, standardise's heading rule). */
    if(isHeadingStyle(base)) t.head=1;
    customTypes().push(t);
    syncCustomTypes();
    return t;
  }
  /* a variation, as opposed to a new type based on one. It records the
     parent and nothing else, so it looks like its parent until something
     is changed and follows the parent for everything left alone.
     addCustomType is the other verb: a full copy that goes its own way. */
  function addVariant(label,parent){
    if(!STYLE_DEFAULTS[parent]) return null;
    var t={id:mintTypeId(),label:String(label||'Variation'),
      of:String(parent)};
    customTypes().push(t);
    syncCustomTypes();
    return t;
  }
  /* What this box says that its parent does not. This is the difference
     between a variation and a copy: a property the box shares with Heading
     1 is left unsaid, so it still follows Heading 1. `want` is the dialog's
     "what travels" map, or null for everything.
     Storing the neutral value is a real answer, not a gap: styleDef merges
     it over the parent and applyStyleTo reads `if(d.b)`, so b:0 clears the
     bold the parent set.
     Declared here, beside addVariant, because two entry points build a
     variation and must share this. */
  /* What a box looks like, said the way a style says it. "Update the style
     from this box" and "Apply this look to all headings" use it so that
     promoting a painted box keeps its background. applyStyleTo maps a
     style's `bg` onto a.bg/a.bgc; this reads it back through the same
     mapping, as variantDeltaFrom does. */
  function styleFromBox(a){
    var o={};
    if(!a) return o;
    /* Neutral values are decisions too. Without them an unbold heading
       could never replace the built-in bold default: the missing key
       simply exposed the old default again. */
    o.b=a.b?1:0;o.i=a.i?1:0;
    o.font=a.font||'';o.color=a.color||'';o.align=a.align||'left';
    o.lh=a.lh||0;o.pspace=a.pspace||0;
    o.bg=a.bg?(a.bgc||'none'):'none';
    o.bdc=a.bdc||'none';
    o.bw=(a.bdc&&a.bdc!=='none'&&a.bw>0)?a.bw:0;
    /* a shadow may be an object, held by value so two boxes never share
       one */
    STYLE_MORE.forEach(function(k){
      var v=a[k]||0; o[k]=(v&&typeof v==='object')?deep(v):v;});
    return o;
  }
  /* Promote a hand-tuned box into the registry without forcing existing
     boxes to change. The right-click menu can then offer that registry
     change separately from applying it to a chosen slide scope. */
  function promoteStyleFromBox(a,restamp,quiet){
    if(!a||a.k!=='text'||!a.style||!STYLE_DEFAULTS[a.style]) return false;
    var id=a.style,d=styleDef(id)||{},out={size:a.size,label:d.label};
    if(d.head) out.head=1;
    var look=parentOf(id)?variantDeltaFrom(a,parentOf(id),null)
      :styleFromBox(a);
    Object.keys(look).forEach(function(k){out[k]=look[k];});
    deckStyles()[id]=out;
    if(restamp) restyleAll([id]);
    else {markDirty();if(!quiet) refresh();}
    return true;
  }
  /* a specimen is chosen by looking, so a style with a ground shows it
     -- the gallery card, the menu row, the window row and the design
     rail all painted colour and face and never the box behind them */
  function specimenGround(el,d){
    if(!el||!d) return;
    if(d.bg&&d.bg!=='none'){
      el.style.background=tokVal(d.bg);
      el.style.padding='1px 6px';el.style.borderRadius='4px';
    }
    if(d.bdc&&d.bdc!=='none') el.style.border='1px solid '+tokVal(d.bdc);
  }
  function variantDeltaFrom(a,parentId,want){
    var p=styleDef(parentId)||{},o={};
    function take(k){return !want||want[k];}
    if(take('size')&&typeof a.size==='number'
       &&Math.abs(a.size-(p.size||0))>0.005) o.size=a.size;
    ['b','i','lh','pspace'].forEach(function(k){
      if(!take(k)) return;
      var mine=a[k]||0,theirs=p[k]||0;
      if(mine!==theirs) o[k]=mine;
    });
    ['font','color','align'].forEach(function(k){
      if(!take(k)) return;
      var mine=a[k]||'',theirs=p[k]||'';
      if(mine!==theirs) o[k]=mine;
    });
    /* applyStyleTo maps a style's `bg` onto a.bg/a.bgc; read it back
       through the same mapping or a variation could never carry the
       one thing a colour variation most often is */
    if(take('bg')){
      var mine=(a.bg===0)?'none':(a.bg?(a.bgc||''):'');
      if(mine!==(p.bg||'')) o.bg=mine;
    }
    if(take('bdc')){
      var mb=a.bdc||'';
      if(mb!==(p.bdc||'')) o.bdc=mb;
    }
    if(take('bw')&&(a.bw||0)!==(p.bw||0)) o.bw=a.bw||0;
    STYLE_MORE.forEach(function(k){   /* held by value */
      if(!take(k)) return;
      var v=a[k]||0;
      if(JSON.stringify(v)!==JSON.stringify(p[k]||0))
        o[k]=(v&&typeof v==='object')?deep(v):v;});
    return o;
  }
  /* deleting a type must not MOVE anything. applyStyleTo has already
     written every one of its properties onto each box, so dropping the
     NAME leaves the slides looking exactly as they did - the boxes just
     stop being a group. Re-stamping them to Body instead would resize
     half the deck as a punishment for tidying up.
     Guarded on a.k==='text' because a.style on a line or an arrow is the
     dash style (lineStyle, above) and shares nothing with this but the
     word. */
  function deleteCustomType(id){
    if(BUILTIN_STYLE_IDS.indexOf(id)>=0) return 0;
    var n=0;
    slidesOwn().forEach(function(sl){
      (sl.annots||[]).forEach(function(a){
        if(a&&a.k==='text'&&a.style===id){delete a.style;n++;}
      });
    });
    var list=customTypes();
    for(var i=list.length-1;i>=0;i--)
      if(list[i]&&list[i].id===id) list.splice(i,1);
    if(pres.styles) delete pres.styles[id];
    syncCustomTypes();
    return n;
  }
  function deckStyles(){
    if(!pres.styles) pres.styles={};
    return pres.styles;
  }
  /* ---- Word and paragraph styles as live references ----
     Words wear a name, <span data-cs="term">, and a paragraph its data-st,
     never the look itself. What each name looks like belongs to the deck,
     on pres.tstyles, and is drawn by one stylesheet made from it, so
     changing Term once changes every term in the deck, as a colour token
     does. A deck that says nothing has the defaults below (and deck.css's,
     for paragraphs). Fields: b, i, u (1 on, 0 off), color and bg (a colour
     or an @token), font (the font list's id), size (em of the box's
     size). */
  var TSTYLE_WORD={
    em:{label:'Emphasis',i:1,color:'@accent'},
    term:{label:'Term',b:1},
    code:{label:'Code',font:'mono',bg:'@surface'}
  };
  var TSTYLE_PARA={
    title:{label:'Title',size:2.3,b:1},
    subtitle:{label:'Subtitle',size:1.35},
    h1:{label:'Heading 1',size:1.7,b:1},
    h2:{label:'Heading 2',size:1.35,b:1},
    h3:{label:'Heading 3',size:1.12,b:1},
    quote:{label:'Quote',i:1},
    pre:{label:'Code block',font:'mono',size:0.88}
  };
  var TSTYLE_FIELDS=['b','i','u','color','bg','font','size'];
  var TSTYLE_ID=/^(em|term|code)$/;
  function tstyleBase(id){return TSTYLE_WORD[id]||TSTYLE_PARA[id]||null;}
  /* what a word or paragraph style looks like in this deck */
  function tstyleDef(id){
    var base=tstyleBase(id);
    if(!base) return null;
    var own=(pres&&pres.tstyles&&pres.tstyles[id])||{},out={};
    Object.keys(base).forEach(function(k){out[k]=base[k];});
    TSTYLE_FIELDS.forEach(function(k){if(own[k]!==undefined) out[k]=own[k];});
    return out;
  }
  /* one field of one style changed (undefined: back to the default) */
  function tstyleSet(id,k,v){
    if(!tstyleBase(id)||TSTYLE_FIELDS.indexOf(k)<0) return;
    if(!pres.tstyles) pres.tstyles={};
    var o=pres.tstyles[id]||(pres.tstyles[id]={});
    if(v===undefined||v===tstyleBase(id)[k]) delete o[k]; else o[k]=v;
    if(!Object.keys(o).length) delete pres.tstyles[id];
    if(!Object.keys(pres.tstyles).length) delete pres.tstyles;
  }
  function tstyleReset(id){
    if(!pres.tstyles) return;
    delete pres.tstyles[id];
    if(!Object.keys(pres.tstyles).length) delete pres.tstyles;
  }
  /* a style's CSS declarations. `all`: every field, or only those the
     deck changed (a paragraph's defaults are deck.css's) */
  function tstyleDecl(d,own,all){
    var out=[];
    function has(k){return all?d[k]!==undefined:own[k]!==undefined;}
    if(has('b')) out.push('font-weight:'+(d.b?700:400));
    if(has('i')) out.push('font-style:'+(d.i?'italic':'normal'));
    if(has('u')) out.push('text-decoration:'+(d.u?'underline':'none'));
    if(has('color')) out.push('color:'+(d.color?tokVal(d.color):'inherit'));
    if(has('bg')) out.push('background-color:'
      +(d.bg?tokVal(d.bg):'transparent'));
    if(has('font')) out.push('font-family:'+(d.font?fontCss(d.font):'inherit'));
    if(has('size')&&d.size>0) out.push('font-size:'+d.size+'em');
    return out.join(';');
  }
  /* the deck's stylesheet for its word and paragraph styles. Pure but
     for reading pres and the tokens. */
  function tstylesCss(){
    var own=(pres&&pres.tstyles)||{},css='';
    Object.keys(TSTYLE_WORD).forEach(function(id){
      var d=tstyleDef(id);
      css+='html [data-cs="'+id+'"]{'+tstyleDecl(d,own[id]||{},true)
        +(d.bg?';padding:0 .15em;border-radius:.2em':'')+'}\n';
    });
    Object.keys(TSTYLE_PARA).forEach(function(id){
      if(!own[id]) return;
      var dec=tstyleDecl(tstyleDef(id),own[id],false);
      if(dec) css+='html .an-p[data-st="'+id+'"]{'+dec+'}\n';
    });
    return css;
  }
  /* written into the page whenever it may have changed (each render) */
  function tstylesApply(){
    var css=tstylesCss(),el=document.getElementById('jv-tstyles');
    if(!el){
      el=document.createElement('style');el.id='jv-tstyles';
      document.head.appendChild(el);
    }
    if(el.textContent!==css) el.textContent=css;
  }
  /* how many words or paragraphs in the deck wear `id` */
  function tstyleWearers(id){
    var sel=TSTYLE_WORD[id]?'[data-cs="'+id+'"]':'p[data-st="'+id+'"]';
    var n=0,tpl=document.createElement('template');
    function count(h){
      if(!h||String(h).indexOf(id)<0) return;
      tpl.innerHTML=String(h);
      n+=tpl.content.querySelectorAll(sel).length;
    }
    ((pres&&pres.slides)||[]).forEach(function(s){
      (s.annots||[]).forEach(function(a){if(a&&a.k==='text') count(a.html);});
    });
    if(pres&&pres.flow) count(pres.flow.html);
    return n;
  }
  /* the type this one is a variation of, or '' */
  function parentOf(id){
    var d=STYLE_DEFAULTS[id];
    var p=d&&typeof d.of==='string'?d.of:'';
    return (p&&p!==id&&STYLE_DEFAULTS[p])?p:'';
  }
  /* every id from the root of the family down to this one. Guarded: a
     deck file can name any parent it likes -- normPres deep-copies a
     types entry without looking inside it, so {of:'a'} and {of:'b'}
     pointing at each other both survive a load -- and styleDef runs on
     the order of forty times per render, which makes an unguarded walk
     an infinite loop in the hottest function in the registry. */
  function styleChain(id){
    var out=[],seen={},cur=id,guard=0;
    while(cur&&STYLE_DEFAULTS[cur]&&!seen[cur]&&guard++<8){
      seen[cur]=1;out.unshift(cur);cur=parentOf(cur);
    }
    return out;
  }
  /* A variation inherits. The chain resolves root first and the child last,
     and each link contributes its base then its per-deck override, so
     "Heading 1, but navy" stores only the colour, and changing Heading 1's
     size moves every variation of it. A type with no parent resolves to a
     one-link chain: base then override. */
  function styleDef(id){
    if(!STYLE_DEFAULTS[id]) return null;
    var out={};
    styleChain(id).forEach(function(k){
      var base=STYLE_DEFAULTS[k],over=deckStyles()[k];
      if(base) Object.keys(base).forEach(function(p){out[p]=base[p];});
      /* The page's scale, between the built-in and the override. A poster's
         type is sized to the sheet (1.9% of an A0 is a section heading
         where Heading 2 is 3.8), so the template that made the page seeds
         pres.scale with one size per type. It sits under the deck's own
         overrides: a size set by hand still wins, and "back to the built-in
         sizes" lands here rather than on the 16:9 ladder. Sizes only, never
         a look. */
      var sc=pres&&pres.scale&&pres.scale[k];
      if(sc>0) out.size=sc;
      /* a caption is not larger than a logbook's own words */
      else if(k==='caption'&&typeof isLogbook==='function'&&isLogbook()){
        var fb=lbBodyOf(pres.slides[0]);
        out.size=Math.min(lbPt(1.2),
          Math.round((fb&&fb.size||LB_SIZE)*0.916*1000)/1000);
      }
      if(over) Object.keys(over).forEach(function(p){out[p]=over[p];});
    });
    /* the family's own bookkeeping, never the parent's: a variation is
       named for itself and parented to one thing */
    var mine=STYLE_DEFAULTS[id];
    out.label=(deckStyles()[id]||{}).label||mine.label;
    if(mine.of) out.of=mine.of; else delete out.of;
    return out;
  }
  /* is this id a variation of that one, however deep */
  function isVariantOf(id,parent){
    return id!==parent&&styleChain(id).indexOf(parent)>=0;
  }
  /* every id in the family below an id, nearest first */
  function variantsOf(parent){
    return styleOrder().filter(function(id){
      return isVariantOf(id,parent);});
  }
  /* the root of the family: what a variation is a variation of */
  function styleRoot(id){
    var c=styleChain(id);
    return c.length?c[0]:id;
  }
  /* stamp a style's properties onto an item. This WRITES them rather than
     resolving at render time, deliberately: every export, the pptx
     converter and the thumbnails already read a.size / a.b / a.color, and
     teaching all five of them about styles would be five places to get it
     wrong. a.style is kept so "apply to all headings" can find them. */
  function applyStyleTo(a,id){
    var d=styleDef(id); if(!a||!d) return;
    var was=(a.style&&a.style!==id&&styleDef(a.style))||{};
    /* a shape with words: its fill, its edge, its shadow and where its words
       sit are the shape's own, and a style changes one only by naming it */
    var shp=!!a.shape;
    a.style=id;
    a.size=d.size;
    /* (lifted alone into Node by the style tests, without the page) */
    if(typeof runSizesOff==='function') runSizesOff(a);
    if(d.b) a.b=1; else delete a.b;
    if(d.i) a.i=1; else delete a.i;
    if(d.font) a.font=d.font; else delete a.font;
    if(d.color) a.color=d.color; else delete a.color;
    if(d.align) a.align=d.align;
    /* a side the style before this one put the words on goes with it (a
       Title is centred, a Body is not); one chosen by hand stays */
    else if(was.align&&a.align===was.align&&!shp) delete a.align;
    if(d.lh) a.lh=d.lh; else delete a.lh;
    if(d.pspace) a.pspace=d.pspace; else delete a.pspace;
    /* the colour behind the words. 'none' is transparent, which is a.bg=0,
       the same shape the format bar's swatch writes */
    if(d.bg==='none'){a.bg=0;delete a.bgc;}
    else if(d.bg){a.bg=1;a.bgc=d.bg;}
    /* a style that says nothing about a fill means none. A box with nothing
       said itself keeps the page's tile, as it was drawn with */
    else if(!shp){
      if((a.bg!==undefined||a.bgc)&&!a.fp) a.bg=0; else delete a.bg;
      delete a.bgc;
    }
    /* ...and the colour of its edge */
    if(d.bdc&&d.bdc!=='none') a.bdc=d.bdc;
    else if(d.bdc==='none') a.bdc='none';
    else if(!shp) delete a.bdc;
    /* ...and its weight */
    if(d.bw>0&&a.bdc&&a.bdc!=='none') a.bw=d.bw;
    else if(!shp) delete a.bw;
    /* ...and underline, strike, spacing after, indent, opacity and shadow,
       the rest of what Apply style hands round */
    STYLE_MORE.forEach(function(k){
      if(d[k]) a[k]=(typeof d[k]==='object')?deep(d[k]):d[k];
      else if(!shp||(k!=='op'&&k!=='shadow')) delete a[k];});
  }
  /* words given a size of their own inside a box lose it, so the box's
     size is the size of all its words */
  function runSizesOff(a){
    if(!a||a.k!=='text'||a.md) return false;
    if(!textPages(a).some(function(pg){return /font-size/i.test(pg.h);}))
      return false;
    var tmp=document.createElement('div');
    return parasEdit(a,function(p){
      if(!/font-size/i.test(p.h||'')) return;
      tmp.innerHTML=p.h;
      [].slice.call(tmp.querySelectorAll('[style]')).forEach(function(e){
        e.style.fontSize='';
        if(!(e.getAttribute('style')||'').trim()) e.removeAttribute('style');
        if(e.tagName==='SPAN'&&!e.attributes.length){
          while(e.firstChild) e.parentNode.insertBefore(e.firstChild,e);
          e.parentNode.removeChild(e);
        }
      });
      p.h=tmp.innerHTML;
    });
  }
  /* ---- A style change keeps what you set by hand ----
     applyStyleTo writes the whole style onto a box, so running it over
     every box wearing a style on each change would wipe hand changes such
     as a heading made red. A change instead reaches only the parts of a box
     that followed the style before it, and only the parts the change moved.
     What differed stays, and is listed on the Style system, where Reset
     puts the style back. */
  function styleParts(){
    return [['size',['size']],['b',['b']],['i',['i']],['font',['font']],
      ['color',['color']],['align',['align']],['lh',['lh']],
      ['pspace',['pspace']],['bg',['bg','bgc','fp']],['bdc',['bdc','bw']]]
      .concat(STYLE_MORE.map(function(k){return [k,[k]];}));
  }
  /* a style's definition, and what it writes onto a box */
  function styleStamp(id){
    var d=styleDef(id); if(!d) return null;
    var s={};applyStyleTo(s,id);
    return {d:d,s:s};
  }
  /* `diffs` is stdDiffs(a,st.d); the parts it does not judge are compared
     as they are */
  function styleFollows(a,part,st,diffs){
    var k=part[0];
    if(STYLE_MORE.indexOf(k)<0) return diffs.indexOf(k)<0;
    return JSON.stringify(a[k]||0)===JSON.stringify(st.s[k]||0);
  }
  function stylePut(a,part,st){
    part[1].forEach(function(f){
      if(st.s[f]===undefined) delete a[f]; else a[f]=deep(st.s[f]);
    });
    /* a style that says nothing about a fill means none, not the tile a box
       with nothing said is drawn with */
    if(part[0]==='bg'&&a.bg===undefined) a.bg=0;
  }
  /* whether a change moved this part. A fill's None is a change from saying
     nothing: boxes drawn on the slide have the page's tile until then.
     Taking None off again leaves them without one */
  function styleMoved(part,old,now){
    if(part[0]==='bg'&&old.d.bg==='none'&&!now.d.bg) return false;
    return part[1].some(function(f){
      return JSON.stringify(old.s[f])!==JSON.stringify(now.s[f]);});
  }
  /* put the style back on a box: the parts that differ, and no others */
  function styleReset(a,id){
    var st=styleStamp(id); if(!a||!st) return;
    var diffs=stdDiffs(a,st.d);
    styleParts().forEach(function(p){
      if(!styleFollows(a,p,st,diffs)) stylePut(a,p,st);
    });
    a.style=id;
  }
  /* The boxes wearing `ids` (or any style) as they are before a change to
     it. apply() may be called repeatedly as the change moves (a colour being
     dragged in the picker) and always works from here, so passing over a
     box's own colour on the way does not take it. */
  function styleHold(ids){
    var want=null;
    if(ids){
      want={};
      ids.forEach(function(id){
        want[id]=1;
        if(typeof variantsOf==='function')
          variantsOf(id).forEach(function(v){want[v]=1;});
      });
    }
    var was={},list=[];
    slidesOwn().forEach(function(sl){
      (sl.annots||[]).forEach(function(a){
        if(!a||a.k!=='text'||!a.style||(want&&!want[a.style])) return;
        if(!(a.style in was)) was[a.style]=styleStamp(a.style);
        if(!was[a.style]) return;
        var orig={};
        styleParts().forEach(function(p){p[1].forEach(function(f){
          if(a[f]!==undefined) orig[f]=deep(a[f]);});});
        list.push({a:a,orig:orig});
      });
    });
    return {apply:function(){
      var kept=[];
      list.forEach(function(x){
        var a=x.a,old=was[a.style],now=styleStamp(a.style);
        if(!now) return;
        styleParts().forEach(function(p){p[1].forEach(function(f){
          if(x.orig[f]===undefined) delete a[f]; else a[f]=deep(x.orig[f]);
        });});
        var diffs=stdDiffs(a,old.d);
        styleParts().forEach(function(p){
          if(!styleMoved(p,old,now)) return;
          if(styleFollows(a,p,old,diffs)) stylePut(a,p,now);
          else kept.push({a:a,part:p[0]});
        });
      });
      return {n:list.length,kept:kept};
    }};
  }
  /* ---- Speaker notes and timing ----
     Notes are per slide and never drawn on the page: they are for the
     presenter view and for the author. The per-slide goal is in minutes,
     and the pane adds them up so a talk that cannot fit its slot says so
     in advance. */
  function slideGoal(sl){
    return (sl&&typeof sl.goal==='number'&&sl.goal>0)?sl.goal:0;
  }
  function goalTotal(){
    var t=0;
    (pres.slides||[]).forEach(function(sl){t+=slideGoal(sl);});
    return t;
  }
  function fmtMins(m){
    var sec=Math.round(m*60);
    var mm=Math.floor(sec/60),ss=sec%60;
    return mm+':'+(ss<10?'0':'')+ss;
  }
  /* ---- What a note is allowed to be ----
     Notes are a small markdown subset. There is no build step here, so a
     markdown library would be the first vendored dependency in the
     frontend, carried on every page for the notes pane. Speaker notes need
     only emphasis, a bullet, a number, a bit of code and a link, which fits
     in fifty lines that cannot be surprised by the rest of CommonMark.

     Escape first, then mark up. Every character goes through esc() before a
     tag is added, so a note containing <script> becomes text. This is the
     same rule render/sanitize.py enforces on the Python side, applied where
     the frontend builds HTML from typed text. It matters because a deck
     file arrives from other people.

     Links are whitelisted by scheme. [text](url) accepts http, https,
     mailto and a bare #N; anything else renders as its own label, so a
     javascript: URL in someone else's deck is text, not a handler.

     References reuse what the deck knows. `{fig:id}` is the figure-numbering
     syntax, so "as {fig:trend} shows" stays right when figures are
     renumbered. `[the method](#7)` jumps to slide 7, live in the presenter
     view, where `goto` already exists for the strip.

     A line break is meaningful. Two plain lines make two paragraphs rather
     than one, because speaker notes are a script read at speed, with a
     thought on each line. */
  var MD_URL=/^(?:https?:\/\/|mailto:)[^\s<>"']+$/i;
  /* An object that is a link.
     Notes can jump to a slide (`[the method](#7)`) and markdown text has
     scheme-checked links. This lets an object, such as a picture, say where
     it goes.

     An action is a documented field with an allow-listed type, never
     arbitrary script: a deck travels, and a deck that can run code is not
     safe to open. There are two kinds: an external URL held to the same
     MD_URL allowlist the markdown links use, and an internal jump held by
     `sid` rather than slide number, so reordering the deck cannot silently
     repoint it. A third kind, a script, is handled below. */
  function linkOf(a){
    var l=a&&a.link;
    if(!l||typeof l!=='object') return null;
    if(l.to==='url'){
      var h=mdHref(l.href);
      /* mdHref also passes "#7", which is a NOTE's form and not this
         one -- an object link says where it goes by sid */
      return (h&&h.charAt(0)!=='#')?{to:'url',href:h}:null;
    }
    if(l.to==='slide'&&typeof l.sid==='string'&&l.sid) {
      return {to:'slide',sid:l.sid};
    }
    /* A third kind: run one of the presentation's own scripts (Code >
       Scripts > Add button). There is still no script in the link: it names
       a script by id, and the script runs where every code box runs, in the
       sandboxed frame, only on the click. */
    if(l.to==='script'&&typeof l.id==='string'&&l.id)
      return {to:'script',id:l.id};
    return null;
  }
  function linkSlideIdx(sid){
    var out=-1;
    (pres.slides||[]).forEach(function(sl,i){
      if(sl&&sl.sid===sid&&out<0) out=i;});
    return out;
  }
  /* What to call the destination, for a tooltip and for the review. */
  function linkLabel(l){
    if(!l) return '';
    if(l.to==='url') return l.href;
    if(l.to==='script'){
      var sc=(typeof scrById==='function')?scrById(l.id):null;
      return sc?'the script '+sc.name
        :'a script that is no longer in this presentation';
    }
    var i=linkSlideIdx(l.sid);
    return i<0?'a slide that is no longer here'
      :('slide '+slideNo(i)+', '+(slideTitle(pres.slides[i])||'untitled'));
  }
  /* ---- Links to slides, in what is copied ----
     A link goes to its slide by the slide's name (sid), and the names of
     one presentation mean nothing in another.
     PURE. Every link to a slide in `list` (objects, whole slides or
     paragraphs), an object's own or on some of its words, goes to the name
     `fn` gives for the one it has, or, given none, is taken off: the words
     stay. */
  function linksEach(list,fn){
    function words(t){
      return t.replace(/<a\b((?:[^>"]|"[^"]*")*)>([\s\S]*?)<\/a>/g,
        function(all,at,w){
          var m=/\bdata-sid="([^"]*)"/.exec(at),to=m&&fn(m[1]);
          return !m||to===m[1]?all:!to?w
            :all.replace(m[0],'data-sid="'+to+'"');});
    }
    (function walk(o){
      Object.keys(o).forEach(function(k){
        var v=o[k],to;
        if(k==='src'||k==='emb'||!v) return;
        if(typeof v==='string'){
          if(v.indexOf('data-sid="')>=0) o[k]=words(v);
        } else if(k==='link'&&v.to==='slide'){
          to=fn(v.sid);
          if(to) v.sid=to; else delete o[k];
        } else if(typeof v==='object') walk(v);
      });
    })(list);
  }
  /* PURE. The same for what came from another presentation: a link goes to
     the slide that came with it (`map`: the names those have here, by the
     ones they had) or to one of `slides` that has its name. Returns how
     many had neither, and are gone. */
  function linksHere(list,map,slides){
    var lost=0;
    linksEach(list,function(sid){
      var to=map&&map[sid]||(slides.some(function(s){
        return s&&s.sid===sid;})?sid:'');
      if(!to) lost++;
      return to;
    });
    return lost;
  }
  /* ...said last, over whatever is said of the paste itself */
  function linksLost(n){
    if(n) setTimeout(function(){
      toast(n===1?'A link was left out. The slide it goes to is not in this '
          +'file'
        :n+' links were left out. The slides they go to are not in this file',
        7000);},0);
  }
  /* Whole slides on their way in from another presentation, each given a
     name of its own here */
  function linksOfSlides(list){
    var map=Object.create(null);
    list.forEach(function(s){
      var was=s.sid;
      s.sid='s'+Math.random().toString(36).slice(2,8);
      if(was) map[was]=s.sid;
    });
    linksLost(linksHere(list,map,pres.slides));
  }
  /* ---- Following a link ----
     The URL half opens in a new tab with `noopener`,
     because a presentation is a window you do not want a linked page
     able to navigate. The slide half reuses `go`, which is the same
     command the presenter console's own jumps send -- so a link and a
     note's [the method](#7) end up in one code path. */
  function linkKey(e){
    if(e.key!=='Enter'&&e.key!==' ') return;
    var el=e.target&&e.target.closest&&e.target.closest('.an-linked');
    if(!el||mode==='edit') return;
    /* role="link" and tabindex="0" promise the keyboard works; without
       this they would be a promise the page does not keep */
    if(followLink(el)){e.preventDefault();e.stopPropagation();}
  }
  function followLink(el){
    if(!el) return false;
    /* words carry their target on the anchor itself: a slide by sid (the
       editor's), by number (a Markdown box's [words](#7)), or a web
       address */
    if(el.tagName==='A'){
      /* a note, by its id, opened over the slide (59e) */
      var wjn=el.getAttribute('data-jn');
      /* (at the heading it goes to) */
      if(wjn&&typeof jnFollowNote==='function')
        return jnFollowNote(wjn,null,el.getAttribute('data-hd')||'');
      var wsid=el.getAttribute('data-sid'),wnum=el.getAttribute('data-slide');
      if(wsid){
        var wi=linkSlideIdx(wsid);
        if(wi<0) toast('That link points at a slide that is no longer here');
        else goFresh(wi);
        return true;
      }
      if(wnum&&/^\d+$/.test(wnum)){
        var wat=slideAtNumber(+wnum);
        if(wat>=0) goFresh(wat);
        else toast('There is no slide '+wnum+' in this presentation');
        return true;
      }
      var wh=mdHref(el.getAttribute('href')||'');
      if(!wh||wh.charAt(0)==='#') return false;
      if(!learnFollow(wh)) window.open(wh,'_blank','noopener,noreferrer');
      return true;
    }
    /* a button that runs one of the presentation's scripts */
    if(el.getAttribute('data-link')==='script'){
      if(typeof scrRunById==='function')
        scrRunById(el.getAttribute('data-script')||'');
      return true;
    }
    if(el.getAttribute('data-link')==='url'){
      var h=el.getAttribute('data-href');
      if(!h) return false;
      if(!learnFollow(h)) window.open(h,'_blank','noopener,noreferrer');
      return true;
    }
    var i=linkSlideIdx(el.getAttribute('data-sid')||'');
    if(i<0){
      toast('That link points at a slide that is no longer here');
      return true;      /* handled: it must not fall through and advance */
    }
    goFresh(i);
    return true;
  }
  function mdHref(u){
    u=String(u||'').trim();
    if(/^#\d+$/.test(u)) return u;          /* a slide in this deck */
    return MD_URL.test(u)?u:'';
  }
  /* ---- Which dollars are maths ----
     One rule, asked by everything that sets or writes out maths: the
     screen, the show, thumbnails, print and pictures (MathJax, told the
     same by mathjax.html's jvTexInline), Markdown boxes (mdInline), the
     .pptx and Word files (omFind, mathsPlain), what is typeset at all
     (hasMathsStr), and Change case. So "$5 and $10" is money everywhere,
     not maths on a slide and money in an export.
     Formulas are found as MathJax finds them: $$..$$, \[..\], \(..\), $..$
     and \begin{..}..\end{..}. A $ inside {braces} or written \$ closes
     nothing, and \$ is a dollar sign. An inline $..$ is maths when its
     dollars touch the formula ($x$, $5x$) or what is between them reads as
     TeX (a command, a power or a subscript: "$ \alpha $"), and never when a
     digit follows its closing $. `sure`: the box the Equation editor made
     is a formula whole. */
  function texIsh(b){return /\\[A-Za-z]|[\^_]/.test(b||'');}
  function texInline(body,after){
    return !/[0-9]/.test(after||'')&&(!/^\s|\s$/.test(body)||texIsh(body));
  }
  /* where `close` closes what opened before `from`, at no depth of braces
     ('\u0000': a stash of mdInline's -- code -- which MathJax never reads
     through) */
  function texEnd(s,from,close,pat){
    var re=new RegExp(pat+'|\\\\(?:[a-zA-Z]|.)|[{}\\u0000]','g'),b=0,m;
    re.lastIndex=from;
    while((m=re.exec(s))){
      if((m[1]||m[0])===close&&!b) return {at:m.index,end:m.index+m[0].length};
      if(m[0]==='\u0000') return null;
      if(m[0]==='{') b++; else if(m[0]==='}'&&b) b--;
    }
    return null;
  }
  /* what starts at i: a formula {at, end, tex, d}, or {skip} -- where to
     look on from (an escape, a reference, an opener that closes nothing)
     -- or null, nothing opens here */
  function texFrom(s,i,sure){
    var re=/\$\$|\\\(|\\\[|\$|\\begin\s*\x7b([^\x7d]*)\x7d|\\([\\$])|(\\(?:eq)?ref\s*\x7b[^\x7d]*\x7d)/y;
    re.lastIndex=i;
    var m=re.exec(s);
    if(!m) return null;
    var o=m[0],from=i+o.length,e,q=function(t){
      return t.replace(/[\^$(){}+*?\-|[\]:\\]/g,'\\$&');};
    if(m[2]!==undefined||m[3]!==undefined) return {skip:from};
    if(m[1]!==undefined){
      e=texEnd(s,from,'{'+m[1]+'}','\\\\end\\s*(\\{'+q(m[1])+'\\})');
      return e?{at:i,end:e.end,tex:s.slice(i,e.end),d:true}:{skip:from};
    }
    var c={'$$':'$$','\\(':'\\)','\\[':'\\]','$':'$'}[o];
    e=texEnd(s,from,c,q(c));
    if(!e) return {skip:from};
    var body=s.slice(from,e.at);
    if(o==='$'&&!sure&&!texInline(body,s.charAt(e.end))) return {skip:from};
    return {at:i,end:e.end,tex:body,d:o==='$$'||o==='\\['};
  }
  /* every formula in `src`, in order */
  function texFind(src,sure){
    var s=String(src==null?'':src),out=[],m,f;
    if(s.indexOf('$')<0&&s.indexOf('\\')<0) return out;
    var re=/\$|\\[([\\$]|\\begin\s*\x7b|\\(?:eq)?ref\s*\x7b/g;
    while((m=re.exec(s))){
      f=texFrom(s,m.index,sure);
      if(!f) continue;
      if(f.tex==null){re.lastIndex=f.skip;continue;}
      re.lastIndex=f.end;
      if(f.tex.trim()) out.push(f);
    }
    return out;
  }
  /* is place i of `s` inside a formula? */
  function texInside(s,i){
    return texFind(s).some(function(f){return i>=f.at&&i<f.end;});
  }
  /* the inline pass runs over already-escaped text. Anything that turns
     into a tag is stashed behind a sentinel first, so a later rule can
     never reach inside markup an earlier rule produced.
     As in render/markdown.py _inline: code first, as typed; then links,
     maths and pasted addresses, whichever starts first ($a * b * c$ must
     not get an <i> inside it); then bold and italic over what is left. A
     link's words are words: its code and **bold** are read too, an address
     in them is not. */
  function mdInline(t){
    var keep=[];
    function stash(html){
      keep.push(html);return '\u0000'+(keep.length-1)+'\u0000';
    }
    function back(s){
      return s.replace(/\u0000(\d+)\u0000/g,function(_,i){
        return back(keep[+i]);});
    }
    function spans(s,inLink){
      /* [words](address), maths (texFrom, the one rule, so prices are text)
         and a pasted address, whichever starts first */
      var re=/\[([^\]]+)\]\(([^)\s\u0000]+)\)|(^|[\s(])(https?:\/\/[^\s<)\u0000]+)|\$|\\[([\\$]|\\begin\s*\x7b|\\(?:eq)?ref\s*\x7b/g;
      var out='',at=0,m,h,lab,put,end;
      while((m=re.exec(s))){
        end=re.lastIndex;
        if(m[1]!==undefined){
          h=mdHref(m[2]);
          lab=spans(m[1],1);
          /* not a scheme we allow: it is just words */
          put=!h?stash(lab):h.charAt(0)==='#'
            ?stash('<a href="'+h+'" class="jvn-goto" data-slide="'
              +h.slice(1)+'">'+lab+'</a>')
            :stash('<a href="'+h+'" target="_blank" '
              +'rel="noopener noreferrer">'+lab+'</a>');
        } else if(m[4]!==undefined){
          /* a pasted URL is a link too — people paste them */
          h=mdHref(m[4]);
          if(!h) continue;
          put=m[3]+stash(inLink?m[4]:'<a href="'+h
            +'" target="_blank" rel="noopener noreferrer">'+m[4]+'</a>');
        } else {
          var f=texFrom(s,m.index,false);
          if(!f) continue;
          if(f.tex==null){re.lastIndex=f.skip;continue;}
          put=stash(s.slice(f.at,f.end));end=f.end;
        }
        out+=s.slice(at,m.index)+put;at=end;re.lastIndex=end;
      }
      s=out+s.slice(at);
      return s.replace(/\*\*([^*]+)\*\*/g,'<b>$1</b>')
        .replace(/\*([^*\n]+)\*/g,'<i>$1</i>');
    }
    /* code opens and closes with the same run of backticks */
    t=t.replace(/(`+)([^`]|[^`][\s\S]*?[^`])\1(?!`)/g,function(_,f,c){
      return stash('<code>'+c+'</code>');});
    return back(spans(t,0));
  }
  function notesHtml(txt){
    var src=figSubst(String(txt==null?'':txt).replace(/[\0\u0000]/g,''),
      null);
    var lines=esc(src).split('\n'),out=[],list=null;
    function closeList(){if(list){out.push('</'+list+'>');list=null;}}
    /* a fenced code block. The lines between the fences are kept whole,
       already escaped by esc(). */
    var code=null,lang='',run=0;
    /* a fence that names a language (```python) is coloured as it, the way
       Jupyter's Markdown colours one; an unnamed fence keeps its plain
       look. A language is the first word of what the fence says
       (```{python}, ```python title="x") unless the whole is one */
    function fence(){
      if(!cbLangId(lang))
        lang=(/^[\s{},.]*([^\s{},]+)/.exec(lang)||[])[1]||'';
      var raw=code.join('\n');
      out.push(cbFenceHtml(cbUnesc(raw),lang)
        ||('<pre><code>'+raw+'</code></pre>'));
      code=null;
    }
    lines.forEach(function(ln){
      var m=/^\s*(`{3,})([^`]*)$/.exec(ln);
      /* closed by a run as long as the one that opened it, or longer, with
         nothing after it; any other line is code (sources.py
         _md_fence_closes). While open, a ` in what it says is ```inline
         code``` and no fence. */
      if(code!==null){
        if(m&&m[1].length>=run&&!m[2].trim()) fence(); else code.push(ln);
        return;
      }
      if(m){closeList();code=[];run=m[1].length;lang=m[2].trim();return;}
      if(/^\s*$/.test(ln)){closeList();return;}
      if((m=/^(#{1,4})\s+(.*)$/.exec(ln))){
        closeList();
        /* # is an h3: a note never outranks the page it sits beside */
        out.push('<h'+(m[1].length+2)+'>'+mdInline(m[2])
          +'</h'+(m[1].length+2)+'>');return;}
      if(/^\s*(?:---+|\*\*\*+)\s*$/.test(ln)){
        closeList();out.push('<hr>');return;}
      /* > was turned into &gt; by esc, which runs first on purpose */
      if((m=/^\s*&gt;\s?(.*)$/.exec(ln))){
        closeList();
        out.push('<blockquote>'+mdInline(m[1])+'</blockquote>');return;}
      if((m=/^\s*[-*]\s+(.*)$/.exec(ln))){
        if(list!=='ul'){closeList();out.push('<ul>');list='ul';}
        out.push('<li>'+mdInline(m[1])+'</li>');return;}
      if((m=/^\s*\d+[.)]\s+(.*)$/.exec(ln))){
        if(list!=='ol'){closeList();out.push('<ol>');list='ol';}
        out.push('<li>'+mdInline(m[1])+'</li>');return;}
      closeList();
      out.push('<p>'+mdInline(ln)+'</p>');
    });
    closeList();
    if(code!==null) fence();
    return out.join('');
  }
  /* The same notes as plain words, for a surface that takes no HTML (the
     phone's page, 66b-phone-remote.js): the lines as typed, a list with its
     bullets or numbers, a formula as it reads, and none of the marks. */
  function notesWords(txt){
    var run=0,src=figSubst(
      String(txt==null?'':txt).replace(/\u0000/g,''),null);
    return src.split('\n').map(function(ln){
      var m=/^\s*(`{3,})([^`]*)$/.exec(ln),mark='';
      if(run){
        if(!m||m[1].length<run||m[2].trim()) return ln;
        run=0;return null;
      }
      if(m){run=m[1].length;return null;}
      if(/^\s*(?:---+|\*\*\*+)\s*$/.test(ln)) return '';
      if((m=/^(?:#{1,4}\s+|\s*>\s?)(.*)$/.exec(ln))) ln=m[1];
      else if((m=/^(\s*)[-*]\s+(.*)$/.exec(ln))){mark=m[1]+'• ';ln=m[2];}
      else if((m=/^(\s*\d+[.)]\s+)(.*)$/.exec(ln))){mark=m[1];ln=m[2];}
      return mark+mathsPlain(plainOf(mdInline(esc(ln))),false).text;
    }).filter(function(ln){return ln!==null;}).join('\n').trim();
  }
  /* ---- The room to write notes in ----
     The pane is a column beside the stage, which suits checking a note but
     not writing one. So this is an overlay, the same shape as the
     spotlight, the presenter view and the overview map, taking all the room
     while in use and none afterwards. The slide is beside the text, because
     a note is about that slide. The preview is live and beside the source,
     so you can see whether the markdown came out right.

     It writes to the same `sl.notes` on the same input event as the pane,
     so there is one field, one autosave and nothing to reconcile. */
  var notesEdIdx=-1;
  function notesEdClose(){
    var ov=$('#deck-notesed');
    /* the one undo entry for everything typed in this sitting */
    if(ov&&typeof histPush==='function') histPush();
    if(ov) ov.remove();
    document.removeEventListener('keydown',notesEdKey,true);
    notesEdIdx=-1;
    renderNotesPane();
  }
  function notesEdKey(e){
    if(!$('#deck-notesed')) return;
    if(e.key==='Escape'){
      /* let a textarea keep Escape for its own IME/autocomplete first */
      e.preventDefault();e.stopPropagation();notesEdClose();
    }
  }
  function notesEdFill(){
    var ov=$('#deck-notesed'); if(!ov) return;
    var sl=(pres.slides||[])[notesEdIdx];
    var n=slideCount();
    var ttl=ov.querySelector('.nse-t');
    if(ttl) ttl.textContent='Slide '+slideNo(notesEdIdx)+' of '+n
      +(filmText(sl)?(': '+filmText(sl)):'');
    var ta=ov.querySelector('#nse-ta');
    if(ta&&document.activeElement!==ta) ta.value=(sl&&sl.notes)||'';
    var pv=ov.querySelector('#nse-prev');
    if(pv) pv.innerHTML=notesHtml((sl&&sl.notes)||'')
      ||'<p class="nse-none">Nothing yet.</p>';
    var box=ov.querySelector('#nse-slide');
    if(box){
      box.innerHTML='';
      var node=buildSlideNode(notesEdIdx,true);
      if(node){
        box.appendChild(node);
        var k=slideNodeK(node,box.clientWidth||420,box.clientHeight||240);
        node.style.transform='scale('+(k||0.4).toFixed(4)+')';
        node.style.flex='none';
      }
    }
  }
  function notesEdGo(d){
    var n=(pres.slides||[]).length;
    var to=Math.max(0,Math.min(n-1,notesEdIdx+d));
    if(to===notesEdIdx) return;
    /* leaving a slide ends its paragraph, the same way closing does */
    if(typeof histPush==='function') histPush();
    notesEdIdx=to;
    /* the deck follows the editor: you are looking at this slide now */
    if(cur!==to){cur=to;selAnnot=null;selSet=[];refresh();}
    notesEdFill();
  }
  function openNotesEditor(i){
    notesEdClose();
    notesEdIdx=(typeof i==='number')?i:cur;
    if(!(pres.slides||[])[notesEdIdx]) return;
    var ov=document.createElement('div');
    ov.className='deck-notesed';ov.id='deck-notesed';
    ov.setAttribute('role','dialog');
    ov.setAttribute('aria-label','Speaker notes');
    ov.innerHTML='<div class="nse-head">'
      +'<span class="nse-t"></span><span class="deck-spring"></span>'
      +'<button class="dbtn" id="nse-prevs">'+bic('prev')
      +' Previous</button>'
      +'<button class="dbtn" id="nse-nexts">'+bic('next')
      +' Next</button>'
      +'<button class="dbtn" id="nse-done">'+bic('exit')+' Done</button>'
      +'</div>'
      +'<div class="nse-body">'
      +'<div class="nse-left">'
      +'<span class="nse-lab">this slide</span>'
      +'<div class="nse-slide" id="nse-slide"></div>'
      +'<span class="nse-lab">formatting you can use</span>'
      +'<div class="nse-help">'
      +'<code>**bold**</code> <code>*italic*</code> <code>`code`</code>'
      +' <code># heading</code> <code>- bullet</code> <code>1. step</code>'
      +' <code>&gt; quote</code><br>'
      +'<code>[the paper](https://…)</code> links out, '
      +'<code>[the method](#7)</code> jumps to slide 7 in the presenter '
      +'view, and <code>{fig:id}</code> prints that figure’s number '
      +'so it stays right when they are renumbered.'
      +'</div></div>'
      +'<div class="nse-write">'
      +'<span class="nse-lab">notes, seen only by you</span>'
      +'<textarea id="nse-ta" class="nse-ta" spellcheck="true"'
      +' placeholder="What you want to say here."></textarea></div>'
      +'<div class="nse-read">'
      +'<span class="nse-lab">how it will read</span>'
      +'<div class="nse-prev jvn-md" id="nse-prev"></div></div>'
      +'</div>';
    document.body.appendChild(ov);
    ov.querySelector('#nse-done').addEventListener('click',notesEdClose);
    ov.querySelector('#nse-prevs').addEventListener('click',function(){
      notesEdGo(-1);});
    ov.querySelector('#nse-nexts').addEventListener('click',function(){
      notesEdGo(1);});
    var ta=ov.querySelector('#nse-ta');
    ta.addEventListener('input',function(){
      var sl=(pres.slides||[])[notesEdIdx]; if(!sl) return;
      if(ta.value.trim()) sl.notes=ta.value; else delete sl.notes;
      /* Quiet. Per-slide notes ride inside `slides`, so a non-quiet
         markDirty would stringify every slide in the deck and push an undo
         entry per keystroke, filling the stack with single characters. The
         entry is taken once, when you leave the box. */
      markDirty(true);
      var pv=ov.querySelector('#nse-prev');
      if(pv) pv.innerHTML=notesHtml(sl.notes||'')
        ||'<p class="nse-none">Nothing yet.</p>';
      presenterSync&&presenterSync();
    });
    /* a slide reference works in the preview too, so you can check it */
    ov.querySelector('#nse-prev').addEventListener('click',function(e){
      var a=e.target.closest&&e.target.closest('.jvn-goto');
      if(!a) return;
      e.preventDefault();
      var to=slideAtNumber(+a.dataset.slide);
      if(to>=0){notesEdIdx=to;cur=to;refresh();
        notesEdFill();}
    });
    notesEdFill();
    ta.focus();
    document.addEventListener('keydown',notesEdKey,true);
  }
  /* ---- What a rehearsal leaves behind ----
     Per-slide and per-section times are recorded across rehearsal runs.

     1. Slides need names. A slide has only been an index, which is useless
        for comparing runs made days apart with slides inserted, deleted
        and reordered between them, so slides get `sid`, minted lazily the
        first time you rehearse. Unlike oid, `ensureSids` de-duplicates
        across the whole deck, so a duplicated slide gets a fresh sid: a
        copy is a different slide with its own timings.

     2. The history is not in the deck file. Sending a deck must not send
        how long you were stuck on a slide, the history grows every run
        against localStorage's quota, and how you use a deck is not a
        property of the document. It lives beside the deck under the same
        key, so renaming a deck starts its history over.

     3. A run is kept only when it reached a second slide and lasted half a
        minute, so opening present mode to check a colour is not averaged
        in. A shorter run is dropped, and the pane says so.

     4. The last REH_KEEP runs are kept and the pane names that number. */
  var REH_KEEP=12, REH_MIN_SEC=30;
  function rehKey(nm){
    return 'jvreh:'+SCOPE+':'+((nm===undefined?pres.name:nm)||'untitled');}
  /* A rename takes its rehearsals along. The history is kept under the
     presentation's name, so renamePresentation and renamePresByName move it
     as they move the draft and the file. */
  function rehRenamed(old,nm){
    if(!old||!nm||old===nm) return;
    var v=lsGet(rehKey(old));
    if(v==null||lsGet(rehKey(nm))!=null) return;
    if(lsSet(rehKey(nm),v,true))
      try{localStorage.removeItem(rehKey(old));}catch(e){}
  }
  /* the custom show a run played ('' = the whole talk), so a 5-minute cut
     and the 45-minute talk are never averaged together. A project's custom
     show is one of its own, whichever of theirs its files have on. */
  function rehShow(){
    if(typeof folderPicks==='function'&&folderPicks())
      return 'project:'+folderPlay.show;
    return (typeof activeCut==='function'&&activeCut())||'';
  }
  /* (of the file `nm`, else the open one) */
  function rehRuns(nm){
    try{
      var v=JSON.parse(lsGet(rehKey(nm))||'[]');
      return Array.isArray(v)?v:[];
    }catch(e){return [];}
  }
  function rehSave(runs,nm){
    try{lsSet(rehKey(nm),JSON.stringify(runs.slice(-REH_KEEP)));}
    catch(e){}
  }
  /* A stored file may only be looked at (`look`: the version taken as it
     opens). A slide in it with no name is then given one made from what is
     on it, the same at every opening, and that is no change to save. It is
     written with the first change there is, or when something asks for the
     names to keep them. */
  var sidsOwed=null;       /* the file last named that way */
  function sidLooked(sl,i){      /* PURE */
    return 's'+chcHash(i+JSON.stringify(sl,function(k,v){
      return k==='sid'||k==='oid'?undefined
        :typeof v==='string'&&v.length>999?v.length+v.slice(-99):v;}));
  }
  /* deck-wide de-duplication, which makes a duplicated slide a new slide
     here, whereas oids make a duplicated object the same object */
  function ensureSids(look){
    var seen={},minted=[];
    look=!!look&&source==='saved'&&!deckEdited();
    (pres.slides||[]).forEach(function(sl,i){
      if(!sl) return;
      if(!sl.sid||seen[sl.sid]){
        var was=sl.sid;
        sl.sid=look?sidLooked(sl,i):'s'+Math.random().toString(36).slice(2,8);
        minted.push({i:i,was:was,sid:sl.sid});
      }
      seen[sl.sid]=1;
    });
    /* Minting is a change to the deck: a name that is not written down is
       minted again next session, orphaning every run recorded against the
       old one. It is not an edit, though. It must not go through
       markDirty's histPush, which would put a no-op undo step on the stack
       at the first Save of a blank deck and empty Redo after an undo. The
       names go into the undo baseline instead (histAdoptSids, 10-decks.js),
       and the deck is marked changed quietly: written by the next save,
       with no step and not counted as an edit toward "save after every n
       edits". */
    if(minted.length) histAdoptSids(minted);
    if(look){
      if(minted.length){sidsOwed=pres;markDirty('laid');}
    } else if(minted.length||sidsOwed===pres&&!deckEdited()){
      sidsOwed=null;markDirty(true);}
  }
  var rehOn=false,rehAt=0,rehSpent=null,rehSid='',rehCut='';
  /* A project's show goes from file to file, and each file's part of it is
     a rehearsal of that file: [{nm, cut, s: {sid: seconds}}], one for each
     time the show was on a file. */
  var rehLeft=[];
  function rehMark(){
    if(!rehOn||!rehAt) return;
    var dt=Math.max(0,Math.round((Date.now()-rehAt)/1000));
    if(rehSid) rehSpent[rehSid]=(rehSpent[rehSid]||0)+dt;
    rehAt=Date.now();
  }
  /* the slide changed: the time so far belongs to the one you are
     leaving. Called from go(), which is the one place a slide changes. */
  function rehSlideChanged(){
    if(!rehOn) return;
    rehMark();
    var sl=(pres.slides||[])[cur];
    rehSid=(sl&&sl.sid)||'';
  }
  function rehStart(){
    if(rehOn) return;
    rehOn=true;rehLeft=[];rehAt=Date.now();
    rehFileOn();
  }
  /* the file on screen is the one timed... */
  function rehFileOn(){
    if(!rehOn) return;
    ensureSids();          /* lazily, so a deck that never rehearses
                              never grows the field */
    rehSpent={};rehCut=rehShow();
    var sl=(pres.slides||[])[cur];
    rehSid=(sl&&sl.sid)||'';
  }
  /* ...until the show leaves it, or ends */
  function rehFileOff(){
    if(!rehOn) return;
    rehMark();
    rehLeft.push({nm:pres.name,cut:rehCut,s:rehSpent});
    rehSpent={};rehSid='';
  }
  function rehPause(){rehMark();rehAt=0;}
  function rehResume(){if(rehOn) rehAt=Date.now();}
  function rehStop(){
    if(!rehOn) return;
    rehFileOff();
    rehOn=false;rehSpent=null;rehAt=0;
    var files=[],secs=0,seen=0;
    rehLeft.forEach(function(p){
      /* a file the show came back to is one run */
      var f=files.filter(function(x){
        return x.nm===p.nm&&x.cut===p.cut;})[0];
      if(!f) files.push(f={nm:p.nm,cut:p.cut,s:{}});
      Object.keys(p.s).forEach(function(k){f.s[k]=(f.s[k]||0)+p.s[k];});
    });
    rehLeft=[];
    files.forEach(function(f){
      var ids=Object.keys(f.s),total=0;
      ids.forEach(function(k){total+=f.s[k];});
      /* a run that never left the first slide, or lasted under half a
         minute, is a look at the slides, not a rehearsal, and is dropped
         unsaid */
      if(ids.length<2||total<REH_MIN_SEC) return;
      var runs=rehRuns(f.nm),run={at:Date.now(),total:total,s:f.s};
      if(f.cut) run.cut=f.cut;
      runs.push(run);
      rehSave(runs,f.nm);
      secs+=total;seen+=ids.length;
    });
    if(!seen) return;
    toast('Rehearsal: '+fmtMins(secs/60)+', '+seen+' slides');
    /* renderNotesPane deliberately does not own tab bodies. Refresh the
       history itself so that an open Timing tab lists this run as soon
       as it lands. */
    renderReh();
    renderNotesPane();
  }
  /* mean seconds per slide, by sid, across every kept run */
  function rehStats(){
    /* the runs of the show being given now; runs of other custom shows are
       kept and counted apart (rehOther) */
    var sc=rehShow(),acc={},runs=rehRuns().filter(function(r){
      return (r.cut||'')===sc;});
    runs.forEach(function(r){
      Object.keys(r.s||{}).forEach(function(sid){
        var a=acc[sid]||(acc[sid]={n:0,sum:0,last:0});
        a.n++;a.sum+=r.s[sid];a.last=r.s[sid];
      });
    });
    Object.keys(acc).forEach(function(k){
      acc[k].mean=acc[k].sum/acc[k].n;});
    return {runs:runs,by:acc,other:rehRuns().length-runs.length,show:sc};
  }
  function rehFor(sl){
    if(!sl||!sl.sid) return null;
    var a=rehStats().by[sl.sid];
    return (a&&a.n)?a:null;
  }
